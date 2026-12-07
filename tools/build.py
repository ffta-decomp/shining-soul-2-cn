#!/usr/bin/env python3
"""Build the gameplay patch for a verified European Shining Soul II ROM."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile
import zlib

from generate_healthbar_tiles import generate, generate_boss
from item_stack_hooks import install as install_stacks

ROOT = Path(__file__).resolve().parents[1]
ROM_BASE = 0x08000000

# Use the same host-side format encoder and authored font as the JP project.
sys.path.insert(0, str(ROOT / "jpcn/tools"))
from bps_patch import _number, apply as apply_bps, create as create_bps
from build_info import FONT, generate as generate_info


def read_retail(path, profile):
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive:
            entries = [entry for entry in archive.infolist()
                       if not entry.is_dir() and Path(entry.filename).suffix.lower() == ".gba"]
            if len(entries) != 1 or entries[0].file_size != profile["size"]:
                raise ValueError("ZIP must contain exactly one 16 MiB .gba file")
            raw = archive.read(entries[0])
    else:
        if path.stat().st_size != profile["size"]:
            raise ValueError("Input ROM must be 16 MiB")
        raw = path.read_bytes()
    if (raw[0xAC:0xB0] != profile["game_code"].encode("ascii")
            or raw[0xBC] != profile["revision"]
            or hashlib.sha256(raw).hexdigest() != profile["sha256"]):
        raise ValueError("Expected the exact AU2P revision 0 retail ROM")
    return raw


def write_boss_caption(work):
    """Render the English label into two transparent 32x16 OBJ sprites."""
    pixels = [[0] * 64 for _ in range(16)]
    x = 1
    face = set()
    for character in "GOBLIN KING":
        if character == " ":
            x += 3
            continue
        for y, row in enumerate(FONT[character], start=2):
            for dx in range(5):
                if row & (16 >> dx):
                    face.add((x + dx, y))
        x += 6
    for x, y in face:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                pixels[y + dy][x + dx] = 7
    for x, y in face:
        pixels[y][x] = 1
    tiles = bytearray()
    for left in (0, 32):
        for top in (0, 8):
            for tile_x in range(left, left + 32, 8):
                for y in range(top, top + 8):
                    for x in range(tile_x, tile_x + 8, 2):
                        tiles.append(pixels[y][x] | (pixels[y][x + 1] << 4))
    source = ["const unsigned char boss_caption_tiles[512] __attribute__((aligned(4))) = {"]
    for start in range(0, len(tiles), 16):
        source.append("    " + ", ".join(f"0x{byte:02x}" for byte in tiles[start:start + 16]) + ",")
    (work / "boss_caption.c").write_text("\n".join([*source, "};", ""]))


def compile_patch(work, args, profile):
    engine = ROOT / "engine"
    stack_defines = ["-DSS2_ITEM_STACKS"] if args.item_stacks else []

    def run(*command):
        return subprocess.check_output(command, cwd=work, text=True)

    objects = []

    def compile_c(path, *defines):
        obj = path.stem + ".o"
        run(args.clang, "--target=arm-none-eabi", "-mcpu=arm7tdmi", "-mthumb", "-Oz",
            "-ffreestanding", "-fno-builtin", "-fstack-usage", "-Wall", "-Wextra", "-Werror",
            "-I", str(engine / "include"), "-I", str(work), *defines, "-c", str(path), "-o", obj)
        objects.append(obj)

    def assemble(path, *defines):
        obj = path.stem + "_asm.o"
        switches = [f"-Wa,-defsym,{define}=1" for define in defines]
        run(args.clang, "--target=arm-none-eabi", "-mcpu=arm7tdmi", "-mthumb",
            "-x", "assembler-with-cpp", *switches, *stack_defines, "-DSOUL_ACCESSORY_ENABLED",
            "-c", str(path), "-o", obj)
        objects.append(obj)

    (work / "healthbar_tiles.h").write_text(generate())
    (work / "boss_healthbar_tiles.h").write_text(generate_boss())
    write_boss_caption(work)
    compile_c(work / "boss_caption.c")
    compile_c(engine / "healthbar_draw.c", "-DSS2_AU2P_HEALTHBAR",
              "-DBOSS_HEALTHBAR_ENABLED", "-DSS2_AU2P_BOSS_CAPTION", "-DSOUL_ACCESSORY_ENABLED")
    compile_c(engine / "soul_forge.c", "-DSS2_AU2P_SOUL_FORGE")
    assemble(engine / "soul_forge_bridge.s", "SS2_AU2P_SOUL_FORGE")
    compile_c(engine / "soul_accessory.c", "-DSS2_AU2P_SOUL_ACCESSORY")
    assemble(engine / "soul_accessory.s", "SS2_AU2P_SOUL_ACCESSORY")
    if args.item_stacks:
        compile_c(engine / "eu/item_stack.c")
        assemble(engine / "eu/item_stack.s")

    frame_defines = ["SS2_AU2P_HEALTHBAR"]
    if args.info:
        generate_info(ROOT, work, {
            "info": "config/info-au2p.json",
            "info_version": "EU GAMEPLAY 1",
            "info_features": ["ENEMY HEALTH BARS", "SOUL FORGE + DUAL ACC"]
            + (["CONSUMABLE STACKS"] if args.item_stacks else []),
            "rom": profile["rom"],
        }, [path for path in engine.rglob("*") if path.is_file() and path.suffix in (".c", ".s", ".h")]
           + [Path(__file__), ROOT / "config/au2p.json",
              ROOT / "tools/generate_healthbar_tiles.py", ROOT / "tools/item_stack_hooks.py"])
        compile_c(engine / "info_title.c", "-DSS2_AU2P_TITLE_INFO")
        assemble(engine / "info_title.s", "SS2_AU2P_TITLE_INFO")
        frame_defines.append("SS2_AU2P_TITLE_INFO")
    assemble(engine / "enemy_hp_bridge.s", *frame_defines)

    (work / "patch.ld").write_text(
        "SECTIONS {\n"
        f"  . = {ROM_BASE + profile['patch']['offset']:#x};\n"
        "  .patch : { *(.text*) *(.rodata*) }\n"
        "  .data : { *(.data*) }\n"
        "  .bss (NOLOAD) : { *(.bss*) *(COMMON) }\n"
        "  ASSERT(SIZEOF(.data) == 0 && SIZEOF(.bss) == 0, \"Writable payload sections\")\n"
        f"  ASSERT(SIZEOF(.patch) <= {profile['patch']['capacity']:#x}, \"Payload exceeds reservation\")\n"
        "  /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) *(.note*) }\n"
        "}\n"
    )
    run(args.tool_prefix + "ld", "-T", "patch.ld", "-Map", "patch.map", "-o", "patch.elf", *objects)
    run(args.tool_prefix + "objcopy", "-O", "binary", "-j", ".patch", "patch.elf", "patch.bin")
    symbols = {}
    for line in run(args.tool_prefix + "nm", "--defined-only", "patch.elf").splitlines():
        fields = line.split()
        if len(fields) == 3:
            symbols[fields[2]] = int(fields[0], 16)
    return (work / "patch.bin").read_bytes(), symbols


def install_hooks(baseline, payload, symbols, profile, args):
    layout = profile["patch"]
    offset = layout["offset"]
    if not payload or len(payload) > layout["capacity"] or not (
            len(baseline) <= offset <= layout["output_size"] - layout["capacity"]):
        raise ValueError("Payload layout is outside the erased expansion region")
    rom = bytearray(baseline)
    rom.extend(b"\xff" * (layout["output_size"] - len(rom)))

    def patch(at, original, replacement):
        expected = bytes.fromhex(original)
        if len(expected) != len(replacement) or rom[at:at + len(expected)] != expected:
            raise ValueError(f"AU2P hook mismatch at ROM offset {at:#08x}")
        rom[at:at + len(expected)] = replacement

    def jump(at, original, name, register):
        if at % 4:
            raise ValueError(f"Unaligned Thumb veneer at ROM offset {at:#08x}")
        patch(at, original, struct.pack("<HHI", 0x4800 | (register << 8),
                                        0x4700 | (register << 3), symbols[name] | 1))

    jump(0x9014, "10b506480468002c", "EnemyHpFrameBridge", 0)
    jump(0x7C29C, "f0b557464e464546", "SoulForgeInputBridge", 0)
    jump(0x7C324, "08688069152801d9", "SoulForgeFilteredInput", 3)
    if args.item_stacks:
        install_stacks(rom, symbols)
    patch(0x1BBFE, "5246002a02d0", bytes.fromhex("00200d901ee0"))
    patch(0x1BEC0, "099a002a05d0101ca0304146",
          struct.pack("<HHHHI", 0x9809, 0x4B01, 0x4718, 0x46C0, symbols["SoulAccessoryStatsBridge"] | 1))
    jump(0x5D190, "10b5074c22689823", "SoulAccessoryActivationBridge", 0)
    patch(0x1459C, "3b9e", struct.pack("<H", 0xE000 | ((0x147CC - 0x145A0) >> 1)))
    # Erase the old Soul separator while keeping the neighboring SP cap.
    separator = "0000000003000030310000333100003331000033310000330300003000000000"
    tile = bytearray.fromhex(separator)
    for row in range(1, 7):
        tile[row * 4 + 3] = 0
    patch(0x54C72C, separator, tile)
    if args.info:
        patch(0x2A56, "8020", bytes.fromhex("8220"))
        jump(0x2A60, "08480949c160fe23", "TitleInfoInitBridge", 3)
        jump(0x2878, "002e33d006480188", "TitleInfoInputBridge", 3)
    rom[offset:offset + len(payload)] = payload
    return rom


def create_expansion_bps(source, target, metadata):
    """Encode the 16 MiB prefix normally and compress erased expansion runs."""
    prefix = create_bps(source, target[:len(source)], metadata)
    sizes = _number(len(source))
    metadata_size = _number(len(metadata))
    start = 4 + len(sizes) * 2 + len(metadata_size) + len(metadata)
    patch = bytearray(b"BPS1" + sizes + _number(len(target)) + metadata_size + metadata)
    patch.extend(prefix[start:-12])

    def literal(first, last):
        if last > first:
            patch.extend(_number(((last - first - 1) << 2) | 1))
            patch.extend(target[first:last])

    cursor = len(source)
    target_relative = 0
    for erased in re.compile(rb"\xff{32,}").finditer(target, cursor):
        first, last = erased.span()
        literal(cursor, first + 1)
        # The first FF is a literal. An overlapping TargetCopy repeats it.
        patch.extend(_number(((last - first - 2) << 2) | 3))
        delta = first - target_relative
        patch.extend(_number((abs(delta) << 1) | (delta < 0)))
        target_relative = last - 1
        cursor = last
    literal(cursor, len(target))
    patch.extend(struct.pack("<II", zlib.crc32(source), zlib.crc32(target)))
    patch.extend(struct.pack("<I", zlib.crc32(patch)))
    return bytes(patch)


def build(args):
    profile = json.loads((ROOT / "config/au2p.json").read_text())
    baseline = read_retail(args.rom, profile["rom"])
    output = args.output_dir.resolve()
    if output.exists():
        raise ValueError("Choose a new output directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".au2p-", dir=output.parent) as temporary:
        work = Path(temporary)
        payload, symbols = compile_patch(work, args, profile)
        target = install_hooks(baseline, payload, symbols, profile, args)
        patch = create_expansion_bps(baseline, target, b"Shining Soul II AU2P gameplay")
        if apply_bps(baseline, patch) != target:
            raise ValueError("BPS round trip differs from the built ROM")
        features = {
            "enemy_healthbars": True,
            "soul_forge_and_dual_accessories": True,
            "item_stacks": args.item_stacks,
            "title_info": args.info,
        }
        report = {
            "features": features,
            "source_sha256": profile["rom"]["sha256"],
            "target_sha256": hashlib.sha256(target).hexdigest(),
            "bps_sha256": hashlib.sha256(patch).hexdigest(),
            "rom_payload_bytes": len(payload),
        }
        (work / "shining-soul-2-au2p-gameplay.bps").write_bytes(patch)
        (work / "shining-soul-2-au2p-gameplay.gba").write_bytes(target)
        summary = json.dumps(report, indent=2) + "\n"
        (work / "build.json").write_text(summary)
        work.rename(output)
    print(summary, end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--item-stacks", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--info", action="store_true", help="Enable Select on the title screen")
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--tool-prefix", default="arm-none-eabi-")
    args = parser.parse_args()
    try:
        build(args)
    except (BadZipFile, OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
