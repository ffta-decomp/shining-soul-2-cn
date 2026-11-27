#!/usr/bin/env python3
"""Read-only GBA structure inventory; all resource classifications are candidates."""

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
ROM_BASE = 0x08000000


def analyze(data):
    if not 0xC0 <= len(data) <= 0x02000000:
        raise ValueError("Expected a GBA-sized input between 192 bytes and 32 MiB")
    entry = struct.unpack_from("<I", data)[0]
    displacement = entry & 0xFFFFFF
    if displacement & 0x800000:
        displacement -= 0x1000000
    checksum = (-sum(data[0xA0:0xBD]) - 0x19) & 0xFF
    header = {
        "title": data[0xA0:0xAC].decode("ascii", "replace").rstrip("\0"),
        "game_code": data[0xAC:0xB0].decode("ascii", "replace"),
        "maker_code": data[0xB0:0xB2].decode("ascii", "replace"),
        "fixed_byte": data[0xB2],
        "fixed_byte_valid": data[0xB2] == 0x96,
        "unit_code": data[0xB3],
        "revision": data[0xBC],
        "checksum": data[0xBD],
        "computed_checksum": checksum,
        "checksum_valid": data[0xBD] == checksum,
        "entry_word": f"0x{entry:08x}",
        "arm_branch_target": f"0x{ROM_BASE + 8 + 4 * displacement:08x}"
        if entry >> 24 == 0xEA else None,
        "logo_sha256": hashlib.sha256(data[4:0xA0]).hexdigest(),
        "logo_authenticated_against_external_reference": False,
    }
    markers = []
    for match in re.finditer(rb"(?:EEPROM|SRAM|FLASH|FLASH512|FLASH1M)_V[0-9]{3}", data):
        markers.append({"offset": match.start(), "marker": match[0].decode("ascii")})
    padding = []
    for byte in (0, 255):
        pattern = re.compile(re.escape(bytes([byte])) + b"{4096,}")
        for match in pattern.finditer(data):
            padding.append({"offset": match.start(), "size": match.end() - match.start(),
                            "value": byte, "available_for_injection": False})
    pointers = []
    run = []

    def finish_run():
        if len(run) >= 16:
            values = [value for _, value in run]
            pointers.append({"offset": run[0][0], "count": len(run),
                             "min_target": min(values), "max_target": max(values),
                             "distinct_targets": len(set(values)),
                             "nondecreasing": all(x <= y for x, y in zip(values, values[1:])),
                             "verified_table": False})
        run.clear()

    aligned_size = len(data) & ~3
    for index, (value,) in enumerate(struct.iter_unpack("<I", memoryview(data)[:aligned_size])):
        if ROM_BASE <= value < ROM_BASE + len(data):
            run.append((index * 4, value))
        else:
            finish_run()
    finish_run()
    blocks = []
    for offset in range(0, len(data), 0x10000):
        block = data[offset:offset + 0x10000]
        counts = Counter(block)
        entropy = -sum((n / len(block)) * math.log2(n / len(block)) for n in counts.values())
        blocks.append({"offset": offset, "size": len(block), "entropy_bits_per_byte":
                       round(entropy, 6), "zero_bytes": counts[0], "ff_bytes": counts[255]})
    return {
        "schema": 1, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
        "sha1": hashlib.sha1(data).hexdigest(), "crc32": f"{zlib.crc32(data):08x}",
        "header": header, "save_signature_candidates": markers,
        "constant_run_candidates": sorted(padding, key=lambda row: row["offset"]),
        "pointer_run_candidates": sorted(pointers, key=lambda row: -row["count"]),
        "distribution_blocks": blocks,
        "limitations": ["Pointer-like words may be instructions or graphics.",
                        "Constant runs do not establish unused space.",
                        "Save signatures do not establish save capacity or successful reload.",
                        "No text encoding, font, compression or emulator behavior is inferred."],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    try:
        source = args.rom.resolve(strict=True)
        output = args.output_dir.resolve()
        if output.is_relative_to(ROOT) or source == output or output in source.parents:
            raise ValueError("Output must be external and must not contain the input")
        data = source.read_bytes()
        report = analyze(data)
        report["input_path"] = str(source)
        report["analyzer_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        output.mkdir(parents=True, exist_ok=False)
        (output / "structure.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({"report": str(output / "structure.json"), "sha256": report["sha256"],
                          "size": len(data), "header": report["header"]}, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Analysis failed: {error}\n")


if __name__ == "__main__":
    main()
