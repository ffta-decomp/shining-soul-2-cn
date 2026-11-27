#!/usr/bin/env python3
"""Read-only JP native heap measurements from explicit emulator RAM captures."""

import argparse
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
SENTINEL = 0x03002410


def inspect(ewram, iwram):
    if len(ewram) != 0x40000 or len(iwram) != 0x8000:
        raise ValueError("Expected complete 256 KiB EWRAM and 32 KiB IWRAM")

    def word(address):
        if 0x02000000 <= address <= 0x0203FFFC:
            return struct.unpack_from("<I", ewram, address - 0x02000000)[0]
        if 0x03000000 <= address <= 0x03007FFC:
            return struct.unpack_from("<I", iwram, address - 0x03000000)[0]
        raise ValueError(f"Heap pointer outside captured RAM: {address:#x}")

    def allocation(payload):
        if payload & 3 or not 0x02000010 <= payload <= 0x0203FFF0:
            raise ValueError("Invalid native payload pointer")
        previous = word(payload - 16)
        following = word(payload - 12)
        if not previous & 0x80000000:
            raise ValueError("Character block is not allocated")
        if following & 3 or not payload <= following <= 0x0203FFF0:
            raise ValueError("Invalid following physical heap block")
        if word(following) & 0x7FFFFFFF != payload - 16:
            raise ValueError("Physical heap links are not reciprocal")
        return following - payload

    blocks = []
    anomalies = []
    seen = set()
    node = word(SENTINEL + 12)
    previous = SENTINEL
    while node != SENTINEL:
        if node in seen or len(seen) >= 0x4000:
            raise ValueError("Cyclic native free list")
        if node & 3 or not 0x02000000 <= node <= 0x0203FFF0:
            raise ValueError("Invalid free-block address")
        seen.add(node)
        following = word(node + 4)
        if word(node) & 0x80000000 or not node + 16 <= following <= 0x0203FFF0:
            raise ValueError("Invalid free-block physical extent")
        if following & 3:
            # Native 01494/016C8 subtract this field without masking. Some
            # baseline captures contain an odd trailing boundary; retain the
            # native-comparable span while explicitly flagging the anomaly.
            anomalies.append({"kind": "unaligned_free_physical_boundary",
                              "header": node, "following_raw": following,
                              "interpretation": "Raw native subtraction retained; no pointer masking or repair"})
        if word(node + 8) != previous:
            raise ValueError("Free-list links are not reciprocal")
        blocks.append({"header": node, "raw_span": following - node,
                       "payload_bytes": following - node - 16,
                       "largest_aligned_request_bytes": max(0, (following - node - 16) & ~3)
                       if following - node - 16 >= 16 else 0})
        previous, node = node, word(node + 12)
    if word(SENTINEL + 8) != previous:
        raise ValueError("Free-list tail does not match sentinel")
    character = word(0x03003580)
    return {"schema": 1, "free_blocks": blocks, "anomalies": anomalies,
            "free_list_links_validated": True, "physical_heap_chain_validated": False,
            "native_free_metrics_include_anomalous_raw_spans": bool(anomalies),
            "free_payload_bytes": sum(row["payload_bytes"] for row in blocks),
            "largest_free_payload_bytes": max((row["payload_bytes"] for row in blocks), default=0),
            "largest_allocatable_request_bytes": max((row["largest_aligned_request_bytes"] for row in blocks), default=0),
            "character_payload_pointer": character,
            "character_allocation_bytes": allocation(character) if character else None,
            "scope": "Snapshot of native raw free-list spans; not proof of a clean physical heap or continuous peak-memory measurement"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ewram", required=True, type=Path)
    parser.add_argument("--iwram", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = inspect(args.ewram.read_bytes(), args.iwram.read_bytes())
    text = json.dumps(report, indent=2) + "\n"
    if args.output:
        path = args.output.resolve()
        if path.is_relative_to(ROOT):
            parser.error("Generated heap reports must be external")
        with path.open("x") as stream:
            stream.write(text)
    print(text, end="")


if __name__ == "__main__":
    main()
