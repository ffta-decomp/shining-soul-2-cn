#!/usr/bin/env python3
"""Compile explicit ARM7TDMI sources and apply a pinned Shining Soul II profile.

Profile bindings describe absolute DATA addresses only. Native function imports
must use correctly typed ARM/Thumb assembly exports with explicit interworking;
an absolute linker assignment does not declare a function's instruction state.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

import bps_patch
import build_info
from common import MAX_ROM_SIZE, ROM_BASE, ROOT, external_output, integer, pin, sha256, write_json


def hex_bytes(value: object, label: str) -> bytes:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be hexadecimal bytes")
    try:
        result = bytes.fromhex(value)
    except ValueError as error:
        raise ValueError(f"Invalid {label}") from error
    if not result:
        raise ValueError(f"{label} must not be empty")
    return result


def checked_range(offset: int, size: int, limit: int, label: str) -> tuple[int, int]:
    if offset < 0 or size <= 0 or offset > limit or size > limit - offset:
        raise ValueError(f"{label} exceeds ROM bounds")
    return offset, offset + size


def without_info(profile: dict) -> dict:
    """Remove the optional adapter before validating/installing its hooks."""
    profile = json.loads(json.dumps(profile))
    if profile.get("info"):
        profile["sources"] = [s for s in profile["sources"] if s not in ("engine/info_title.c", "engine/info_title.s")]
        profile["hooks"] = [h for h in profile.get("hooks", []) if h.get("feature") != "info"]
        profile["defines"].pop("TITLE_INFO_ENABLED", None)
        for name in ("info", "info_features", "info_version"):
            profile.pop(name, None)
    return profile


def nonoverlap(ranges: list[tuple[int, int, str]]) -> None:
    previous = None
    for start, end, name in sorted(ranges):
        if previous and start < previous[1]:
            raise ValueError(f"Overlapping reservations/writes: {previous[2]} and {name}")
        previous = (start, end, name)


def load_profile(path: Path, baseline: bytes) -> dict:
    profile = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(profile, dict) or profile.get("schema") != 1:
        raise ValueError("Expected profile schema 1")
    if not isinstance(profile.get("id"), str) or not profile["id"]:
        raise ValueError("Profile requires a nonempty id")
    rom = profile.get("rom", {})
    if integer(rom.get("size"), "ROM size") != len(baseline):
        raise ValueError("Profile ROM size mismatch")
    expected = rom.get("sha256")
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Profile requires a lowercase SHA-256")
    if sha256(baseline) != expected:
        raise ValueError("Profile ROM SHA-256 mismatch")
    return profile


def validate_install(profile: dict, baseline: bytes) -> tuple[dict, list[dict]]:
    payload = profile.get("payload")
    if not isinstance(payload, dict):
        raise ValueError("Patch mode requires a reviewed payload reservation")
    offset = integer(payload.get("offset"), "payload offset")
    capacity = integer(payload.get("size"), "payload size")
    start, end = checked_range(offset, capacity, len(baseline), "Payload reservation")
    if start < 0xc0 or (ROM_BASE + start) % 4:
        raise ValueError("Payload reservation must be word aligned and outside the header")
    fill = integer(payload.get("expected_fill"), "payload fill")
    if not 0 <= fill <= 255:
        raise ValueError("Payload fill must fit a byte")
    if not isinstance(payload.get("evidence"), str) or not payload["evidence"].strip():
        raise ValueError("Payload reservation requires review evidence")
    if baseline[start:end] != bytes([fill]) * capacity:
        raise ValueError("Payload reservation original fill mismatch")
    hooks = profile.get("hooks", [])
    if not isinstance(hooks, list):
        raise ValueError("hooks must be an array")
    ranges = [(start, end, "payload reservation")]
    checked_hooks = []
    for index, hook in enumerate(hooks):
        if not isinstance(hook, dict):
            raise ValueError("Hook must be an object")
        kind = hook.get("kind")
        if kind not in ("bytes", "pointer32"):
            raise ValueError(f"Unsupported hook kind {kind!r}")
        label = f"hook {index}"
        at = integer(hook.get("offset"), f"{label} offset")
        original = hex_bytes(hook.get("expected"), f"{label} original bytes")
        left, right = checked_range(at, len(original), len(baseline), label)
        if left < 0xc0:
            raise ValueError("Header hooks are not supported")
        if not isinstance(hook.get("purpose"), str) or not hook["purpose"].strip():
            raise ValueError("Every hook requires a purpose")
        if baseline[left:right] != original:
            raise ValueError(f"{label} original bytes mismatch")
        state = hook.get("state")
        if state is not None:
            alignment = {"thumb": 2, "arm": 4}.get(state)
            if not alignment or at % alignment or len(original) % alignment:
                raise ValueError(f"Invalid {label} instruction state/alignment")
        if kind == "bytes":
            replacement = hex_bytes(hook.get("data"), f"{label} replacement")
            if len(replacement) != len(original):
                raise ValueError(f"{label} changes ROM size")
        else:
            if at % 4 or len(original) != 4:
                raise ValueError("pointer32 hooks must replace an aligned word")
            if not isinstance(hook.get("symbol"), str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", hook["symbol"]):
                raise ValueError("pointer32 requires a symbol name")
            if not isinstance(hook.get("thumb"), bool):
                raise ValueError("pointer32 requires explicit Thumb state")
        ranges.append((left, right, label))
        checked_hooks.append(dict(hook, offset=at, expected=original))
    nonoverlap(ranges)
    return dict(payload, offset=offset, size=capacity, expected_fill=fill), checked_hooks


def _elf_sections(path: Path) -> list[dict]:
    data = path.read_bytes()
    if len(data) < 52 or data[:6] != b"\x7fELF\x01\x01":
        raise ValueError("Expected a little-endian ELF32 image")
    header = struct.unpack_from("<16sHHIIIIIHHHHHH", data)
    if header[2] != 40 or header[1] != 2:
        raise ValueError("Expected a linked ARM executable")
    offset, entry_size, count, names_index = header[6], header[11], header[12], header[13]
    if entry_size != 40 or count == 0 or names_index >= count or offset + count * 40 > len(data):
        raise ValueError("Invalid ELF section table")
    raw = [struct.unpack_from("<10I", data, offset + index * 40) for index in range(count)]
    names = raw[names_index]
    strings = data[names[4]:names[4] + names[5]]
    result = []
    for fields in raw:
        if fields[0] >= len(strings):
            raise ValueError("Invalid ELF section name")
        end = strings.find(b"\0", fields[0])
        if end < 0:
            raise ValueError("Unterminated ELF section name")
        result.append({"name": strings[fields[0]:end].decode("ascii"), "type": fields[1],
                       "flags": fields[2], "address": fields[3], "size": fields[5]})
    return result


def compile_payload(profile: dict, output: Path, origin: int, capacity: int,
                    clang: str = "clang", prefix: str = "arm-none-eabi-") -> dict:
    if origin < ROM_BASE + 0xc0 or origin % 4 or capacity <= 0 or origin + capacity > ROM_BASE + MAX_ROM_SIZE:
        raise ValueError("Invalid compile/link ROM address or capacity")
    sources = profile.get("sources", ["engine/patch.c"])
    if not isinstance(sources, list) or not sources:
        raise ValueError("sources must be a nonempty explicit array")
    source_paths = []
    for name in sources:
        if not isinstance(name, str):
            raise ValueError("Source path must be a string")
        path = (ROOT / name).resolve()
        if ROOT / "engine" not in path.parents or path.suffix not in (".c", ".s", ".S") or not path.is_file():
            raise ValueError(f"Source must be a C/ASM file under engine/: {name}")
        if path in source_paths:
            raise ValueError("Duplicate source")
        source_paths.append(path)
    headers = sorted((ROOT / "engine").rglob("*.h"))
    source_pins = [pin(path) for path in source_paths + headers]
    info = build_info.generate(ROOT, output, profile, source_paths + headers) if profile.get("info") else None
    bindings = profile.get("bindings", {})
    if not isinstance(bindings, dict):
        raise ValueError("bindings must be an object")
    binding_lines = []
    for name, value in sorted(bindings.items()):
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise ValueError("Invalid native symbol name")
        address = integer(value, f"binding {name}")
        if not 0 <= address <= 0xffffffff:
            raise ValueError("Native symbol does not fit 32 bits")
        if ROM_BASE <= address < ROM_BASE + MAX_ROM_SIZE and address & 1:
            raise ValueError(
                f"Odd ROM binding {name}: bindings are DATA symbols only; "
                "use a typed Thumb ASM export with an explicit BX shim for native function calls")
        binding_lines.append(f"{name} = 0x{address:08x};")
    defines = profile.get("defines", {})
    if not isinstance(defines, dict):
        raise ValueError("defines must be an object of integer values")
    define_flags = []
    for name, value in sorted(defines.items()):
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise ValueError("Invalid preprocessor symbol")
        define_flags.append(f"-D{name}={integer(value, name)}")
    tools = {"clang": clang, "ld": prefix + "ld", "objcopy": prefix + "objcopy",
             "nm": prefix + "nm", "objdump": prefix + "objdump", "readelf": prefix + "readelf"}
    tool_pins = {}
    for name, command in tools.items():
        executable = shutil.which(command)
        if not executable:
            raise ValueError(f"Required tool not found: {command}")
        version = subprocess.check_output([executable, "--version"], text=True).splitlines()[0]
        tool_pins[name] = dict(pin(Path(executable)), version=version)
        tools[name] = executable
    commands = []
    env = dict(os.environ, LC_ALL="C", SOURCE_DATE_EPOCH="0")

    def run(command: list[str]) -> str:
        commands.append(command)
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, env=env)
        if result.returncode:
            (output / "failed-command.txt").write_text(result.stdout, encoding="utf-8")
            raise ValueError(f"Tool failed: {command[0]}\n{result.stdout}")
        return result.stdout

    objects = []
    architecture_flags = ["--target=arm-none-eabi", "-mcpu=arm7tdmi", "-mthumb"]
    preprocessor_flags = ["-I", str(ROOT / "engine/include"), *define_flags]
    if info:
        preprocessor_flags += ["-I", str(output)]
    c_flags = ["-Os", "-ffreestanding", "-fno-builtin", "-fno-unwind-tables",
               "-fno-asynchronous-unwind-tables", "-fno-ident", "-Wall", "-Wextra",
               "-Werror", "-Werror=date-time", f"-ffile-prefix-map={ROOT}=.",
               "-std=c11", "-fstack-usage"]
    for index, source in enumerate(source_paths):
        obj = output / f"{index:02d}-{source.stem}.o"
        command = [tools["clang"], *architecture_flags, *preprocessor_flags]
        if source.suffix == ".c":
            command += c_flags
        else:
            # .s and .S share an explicit preprocessing mode so reviewed defines
            # work consistently. C-only driver flags are invalid for assembly.
            command += ["-x", "assembler-with-cpp", "-Werror"]
        command += ["-c", str(source), "-o", str(obj)]
        run(command)
        objects.append(obj)
    linker = output / "patch.ld"
    linker.write_text("\n".join(binding_lines) + f"""
OUTPUT_FORMAT(elf32-littlearm)
OUTPUT_ARCH(arm)
SECTIONS {{
 .patch 0x{origin:08x} : {{ *(.text*) *(.rodata*) *(.glue_7*) *(.v4_bx*) }}
 .data : {{ *(.data*) }}
 .bss (NOLOAD) : {{ *(.bss*) *(COMMON) }}
 .forbidden 0 : {{ *(.vfp11_veneer) *(.iplt) *(.igot.plt) }}
 .rel.iplt 0 : {{ *(.rel.iplt) }}
 .ARM.attributes 0 : {{ *(.ARM.attributes) }}
 /DISCARD/ : {{ *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) *(.note*) }}
}}
ASSERT(SIZEOF(.data) == 0 && SIZEOF(.bss) == 0, "Unapproved static RAM")
ASSERT(SIZEOF(.forbidden) == 0 && SIZEOF(.rel.iplt) == 0, "Unsupported runtime section")
ASSERT(SIZEOF(.patch) > 0 && SIZEOF(.patch) <= 0x{capacity:x}, "Payload reservation overflow")
""", encoding="utf-8")
    elf = output / "patch.elf"
    run([tools["ld"], "--no-undefined", "--orphan-handling=error", "-T", str(linker),
         "-Map", str(output / "patch.map"), *map(str, objects), "-o", str(elf)])
    sections = _elf_sections(elf)
    allocated = [row for row in sections if row["flags"] & 2 and row["size"]]
    if len(allocated) != 1 or allocated[0]["name"] != ".patch" or allocated[0]["flags"] & 1:
        raise ValueError("Unexpected allocated or writable ELF section")
    section = allocated[0]
    if section["address"] != origin or section["size"] > capacity:
        raise ValueError("ELF payload exceeds approved placement")
    binary = output / "payload.bin"
    run([tools["objcopy"], "-O", "binary", "-j", ".patch", str(elf), str(binary)])
    if binary.stat().st_size != section["size"]:
        raise ValueError("ELF/binary size mismatch")
    symbols_text = run([tools["nm"], "-n", str(elf)])
    (output / "symbols.txt").write_text(symbols_text, encoding="utf-8")
    symbols = {}
    for line in symbols_text.splitlines():
        words = line.split()
        if len(words) == 3 and re.fullmatch(r"[0-9a-fA-F]+", words[0]):
            symbols[words[2]] = int(words[0], 16)
    assembly = run([tools["objdump"], "-d", str(elf)])
    (output / "patch.asm").write_text(assembly, encoding="utf-8")
    attributes = run([tools["readelf"], "-A", str(elf)])
    (output / "attributes.txt").write_text(attributes, encoding="utf-8")
    write_json(output / "commands.json", commands)
    if source_pins != [pin(path) for path in source_paths + headers]:
        raise ValueError("Source/header changed during compilation")
    if info and any(sha256((ROOT / row["path"]).read_bytes()) != row["sha256"] for row in info["inputs"]):
        raise ValueError("Info input changed during compilation")
    return {"payload": pin(binary), "origin": origin, "capacity": capacity, "sections": sections,
            "symbols": symbols, "sources": source_pins,
            "tools": tool_pins, "commands": commands, **({"info": info} if info else {})}


def apply_writes(baseline: bytes, writes: list[dict]) -> bytes:
    ranges = []
    for write in writes:
        offset, data, expected = write["offset"], write["data"], write["expected"]
        start, end = checked_range(offset, len(data), len(baseline), write["purpose"])
        if len(expected) != len(data) or baseline[start:end] != expected:
            raise ValueError("Write original bytes mismatch")
        ranges.append((start, end, write["purpose"]))
    nonoverlap(ranges)
    image = bytearray(baseline)
    for write in writes:
        image[write["offset"]:write["offset"] + len(write["data"])] = write["data"]
    # Gap comparisons prove no mutation escaped the approved disjoint ranges.
    previous = 0
    for start, end, _ in sorted(ranges):
        if image[previous:start] != baseline[previous:start]:
            raise ValueError("Unexpected mutation outside approved writes")
        previous = end
    if image[previous:] != baseline[previous:] or len(image) != len(baseline):
        raise ValueError("Unexpected ROM size or trailing mutation")
    if image[:0xc0] != baseline[:0xc0]:
        raise ValueError("ROM header changed")
    return bytes(image)


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("baseline", "compile-only", "patch"), required=True)
    parser.add_argument("--rom", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--origin", type=lambda v: int(v, 0))
    parser.add_argument("--capacity", type=lambda v: int(v, 0), default=0x1000)
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--tool-prefix", default="arm-none-eabi-")
    parser.add_argument("--disable-info", action="store_true", help="Omit optional title Info code, data and hooks")
    args = parser.parse_args(argv)
    profile = {}
    baseline = None
    inputs = []
    if args.mode == "compile-only":
        if args.rom or args.profile or args.origin is None:
            parser.error("compile-only requires --origin and accepts no ROM/profile")
        origin, capacity = args.origin, args.capacity
    else:
        if not args.rom or not args.profile or args.origin is not None:
            parser.error("baseline/patch require --rom and --profile; placement belongs in profile")
        inputs = [args.rom, args.profile]
        baseline = args.rom.read_bytes()
        if not 0xc0 <= len(baseline) <= MAX_ROM_SIZE:
            raise ValueError("Input is not a supported-size GBA ROM")
        profile = load_profile(args.profile, baseline)
        if args.disable_info:
            profile = without_info(profile)
        if args.mode == "patch":
            payload, hooks = validate_install(profile, baseline)
            origin, capacity = ROM_BASE + payload["offset"], payload["size"]
    output = external_output(args.output_dir, tuple(inputs))
    report = {"schema": 1, "mode": args.mode, "profile_id": profile.get("id"),
              "python": sys.version.split()[0], "gameplay_validated": False,
              "builder_sources": [pin(Path(__file__)), pin(ROOT / "tools/bps_patch.py"), pin(ROOT / "tools/common.py")]}
    if baseline is not None:
        report.update(input=pin(args.rom), profile=pin(args.profile))
    if args.mode == "baseline":
        image = baseline
        report.update(feature_enabled=False, changed_bytes=0, byte_identical=True, writes=[])
    else:
        compiled = compile_payload(profile, output, origin, capacity, args.clang, args.tool_prefix)
        report["compilation"] = compiled
        if args.mode == "compile-only":
            report.update(feature_enabled=False, rom_written=False)
            write_json(output / "build-report.json", report)
            print(json.dumps({"mode": args.mode, "output_dir": str(output), "payload_bytes": compiled["payload"]["bytes"]}))
            return report
        data = (output / "payload.bin").read_bytes()
        writes = [{"offset": payload["offset"], "data": data,
                   "expected": baseline[payload["offset"]:payload["offset"] + len(data)], "purpose": "compiled payload"}]
        for hook in hooks:
            if hook["kind"] == "bytes":
                replacement = hex_bytes(hook["data"], "hook replacement")
            else:
                if hook["symbol"] not in compiled["symbols"]:
                    raise ValueError(f"Unknown hook symbol {hook['symbol']}")
                address = compiled["symbols"][hook["symbol"]]
                if not origin <= (address & ~1) < origin + len(data):
                    raise ValueError("Hook symbol is outside compiled payload")
                address = address | 1 if hook["thumb"] else address & ~1
                if not hook["thumb"] and address % 4:
                    raise ValueError("ARM pointer target is not word aligned")
                replacement = struct.pack("<I", address)
            writes.append({"offset": hook["offset"], "data": replacement,
                           "expected": hook["expected"], "purpose": hook["purpose"]})
        image = apply_writes(baseline, writes)
        patch = bps_patch.create(baseline, image)
        if bps_patch.apply(baseline, patch) != image:
            raise ValueError("BPS replay does not reproduce patched ROM")
        (output / "patch.bps").write_bytes(patch)
        report.update(feature_enabled=bool(hooks), payload_installed=True, bps=pin(output / "patch.bps"),
                      bps_replay_verified=True, byte_identical=image == baseline,
                      changed_bytes=sum(u != v for write in writes for u, v in zip(write["expected"], write["data"])),
                      writes=[{"offset": row["offset"], "size": len(row["data"]), "purpose": row["purpose"],
                               "before_sha256": sha256(row["expected"]), "after_sha256": sha256(row["data"])} for row in writes])
    rom_path = output / "shining-soul-2.gba"
    rom_path.write_bytes(image)
    report["output"] = pin(rom_path)
    report["rom_written"] = True
    write_json(output / "build-report.json", report)
    print(json.dumps({"mode": args.mode, "output_dir": str(output), "output_sha256": sha256(image),
                      "changed_bytes": report["changed_bytes"]}))
    return report


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2)
