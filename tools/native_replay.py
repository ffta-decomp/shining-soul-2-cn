#!/usr/bin/env python3
"""Run explicit bounded inputs on a selected mGBA command probe and ROM."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import zlib

ROOT = Path(__file__).resolve().parents[1]


def pin(path):
    return {"path": str(path.resolve()), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def to_png(ppm):
    header, width, maximum, rgb = ppm.read_bytes().split(b"\n", 3)
    if (header, width, maximum, len(rgb)) != (b"P6", b"240 160", b"255", 240 * 160 * 3):
        raise ValueError("Unexpected native framebuffer")

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    raw = b"".join(b"\0" + rgb[y * 720:(y + 1) * 720] for y in range(160))
    ppm.with_suffix(".png").write_bytes(
        b"\x89PNG\r\n\x1a\n" +
        chunk(b"IHDR", struct.pack(">2I5B", 240, 160, 8, 2, 0, 0, 0)) +
        chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", required=True, type=Path)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--route", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--state-in", type=Path)
    parser.add_argument("--save-in", type=Path)
    parser.add_argument("--core-library", type=Path)
    args = parser.parse_args()
    out = args.output_dir.resolve()
    if out.is_relative_to(ROOT) or any(c.isspace() for c in str(out)):
        parser.error("Output must be external and contain no whitespace")
    route = json.loads(args.route.read_text())
    if route.get("schema") != "ss2-native-replay-v1" or not route.get("stages"):
        parser.error("Expected a nonempty ss2-native-replay-v1 route")
    commands = []
    if args.state_in:
        if any(c.isspace() for c in str(args.state_in.resolve())):
            parser.error("State path contains unsupported whitespace")
        commands.append(f"loadstate {args.state_in.resolve()}")
    names = set()
    frames = 0
    for stage in route["stages"]:
        name = stage["name"]
        if not re.fullmatch(r"[a-z0-9-]+", name) or name in names:
            parser.error("Stage names must be unique ASCII slugs")
        names.add(name)
        for step in stage["steps"]:
            n, keys, repeat = step["frames"], step["keys"], step.get("repeat", 1)
            if any(type(v) is not int for v in (n, keys, repeat)) or not (
                    1 <= n <= 36000 and 0 <= keys <= 0x3ff and 1 <= repeat <= 100):
                parser.error("Invalid bounded input step")
            frames += n * repeat
            commands.extend([f"run {n} {keys:x}"] * repeat)
        # A sequence represents repeated groups, e.g. alternating A and release.
        for group in stage.get("groups", []):
            repeat = group["repeat"]
            if type(repeat) is not int or not 1 <= repeat <= 100:
                parser.error("Invalid input group repetition")
            for _ in range(repeat):
                for n, keys in group["input"]:
                    if type(n) is not int or type(keys) is not int or not (
                            1 <= n <= 36000 and 0 <= keys <= 0x3ff):
                        parser.error("Invalid input group step")
                    frames += n
                    commands.append(f"run {n} {keys:x}")
        commands += [f"shot {out}/{name}.ppm", f"savestate {out}/{name}.ss1",
                     f"dump 02000000 40000 {out}/{name}.ewram",
                     f"dump 03000000 8000 {out}/{name}.iwram",
                     f"dump 07000000 400 {out}/{name}.oam",
                     f"dump 04000000 60 {out}/{name}.io",
                     f"dump 05000200 200 {out}/{name}.objpal",
                     f"dump 06010000 8000 {out}/{name}.objvram", "regs"]
    if frames > 60000:
        parser.error("Route exceeds 60000 frames")
    out.mkdir(parents=True, exist_ok=False)
    command_text = "\n".join(commands + ["quit"]) + "\n"
    (out / "replay.commands").write_text(command_text)
    command = [str(args.probe.resolve()), str(args.rom.resolve())]
    if args.save_in:
        command += ["--save-in", str(args.save_in.resolve())]
    result = subprocess.run(command, input=command_text, text=True, capture_output=True, timeout=120)
    (out / "stdout.log").write_text(result.stdout)
    (out / "stderr.log").write_text(result.stderr)
    report = {"schema": "ss2-native-replay-result-v1", "rom": pin(args.rom),
              "probe": pin(args.probe), "probe_source": pin(ROOT / "tools/native_probe.c"),
              "replay_source": pin(Path(__file__)),
              "route": pin(args.route), "commands": pin(out / "replay.commands"),
              "command": command, "frames": frames, "returncode": result.returncode,
              "input_state": pin(args.state_in) if args.state_in else None,
              "input_battery": pin(args.save_in) if args.save_in else None,
              "core_library": pin(args.core_library) if args.core_library else None,
              "scope": "Native frame and memory capture; no hardware or battery reload claim"}
    report["status"] = "captured" if result.returncode == 0 else "failed"
    if not result.returncode:
        captures = {}
        for name in sorted(names):
            to_png(out / (name + ".ppm"))
            captures[name] = {suffix: pin(out / (name + suffix)) for suffix in (
                ".png", ".ss1", ".ewram", ".iwram", ".oam", ".io", ".objpal", ".objvram")}
        report["captures"] = captures
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "frames": frames, "report": str(out / "report.json")}))
    result.check_returncode()


if __name__ == "__main__":
    main()
