#!/usr/bin/env python3
"""Author enemy and boss health bars in 32x8 GBA 4bpp tiles."""

def generate():
    lines = ["/* Authored geometry from tools/generate_healthbar_tiles.py. */",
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


def generate_boss():
    lines = [
        "/* Authored geometry from tools/generate_healthbar_tiles.py. */",
        "#ifndef BOSS_HEALTHBAR_TILES_H",
        "#define BOSS_HEALTHBAR_TILES_H",
        "static const unsigned char boss_healthbar_tiles[3][33][128] __attribute__((aligned(4))) = {",
    ]
    for left, right, name in ((2, 32, "left"), (0, 32, "middle"), (0, 30, "right")):
        lines.append(f"    {{ /* {name} segment */")
        for width in range(33):
            data = []
            for tile in range(4):
                for y in range(8):
                    pixels = []
                    for x in range(tile * 8, tile * 8 + 8):
                        if y in (0, 7):
                            color = 7
                        elif y in (1, 6) or x < left or x >= right:
                            color = 6
                        elif x < left + width:
                            color = 9 if y < 4 else 10
                        else:
                            color = 7
                        pixels.append(color)
                    data.extend(a | (b << 4) for a, b in zip(pixels[::2], pixels[1::2]))
            lines.append(f"        {{ /* Filled width: {width}. */")
            for start in range(0, 128, 16):
                lines.append("            " + ", ".join(
                    f"0x{n:02x}" for n in data[start:start + 16]) + ",")
            lines.append("        },")
        lines.append("    },")
    lines.extend(["};", "#endif", ""])
    return "\n".join(lines)
