#!/usr/bin/env python3
"""Author a 26x5 health bar in 32x8 GBA 4bpp tiles; no game asset input."""

from pathlib import Path
import argparse

DESTINATION = Path(__file__).resolve().parents[1] / "engine/include/healthbar_tiles.h"


def generate():
    lines = ["/* Authored geometry. Regenerate with tools/generate_healthbar_tiles.py. */",
             "#ifndef HEALTHBAR_TILES_H", "#define HEALTHBAR_TILES_H",
             'static const unsigned char healthbar_tiles[25][128] __attribute__((aligned(4))) = {']
    for width in range(25):
        pixels = [[0] * 32 for _ in range(8)]
        for y in range(1, 6):
            for x in range(3, 29):
                pixels[y][x] = 7
        for y in range(2, 5):
            for x in range(4, 4 + width):
                pixels[y][x] = 3
        data = []
        for tile in range(4):
            for y in range(8):
                for x in range(tile * 8, tile * 8 + 8, 2):
                    data.append(pixels[y][x] | (pixels[y][x + 1] << 4))
        lines.append(f"    {{ /* Filled width: {width}. */")
        for start in range(0, 128, 16):
            lines.append("        " + ", ".join(f"0x{n:02x}" for n in data[start:start + 16]) + ",")
        lines.append("    },")
    lines.extend(["};", "#endif", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = generate()
    if args.check:
        if not DESTINATION.exists() or DESTINATION.read_text() != expected:
            parser.exit(1, "Health bar tile source differs from generator\n")
    else:
        DESTINATION.write_text(expected)


if __name__ == "__main__":
    main()
