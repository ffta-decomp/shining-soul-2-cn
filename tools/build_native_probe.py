#!/usr/bin/env python3
"""Build the small native probe against an explicit, prebuilt mGBA library."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def pin(path):
    return {"path": str(path.resolve()), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mgba-include", required=True, type=Path)
    parser.add_argument("--mgba-generated-include", required=True, type=Path)
    parser.add_argument("--mgba-library", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--cc", default="clang")
    args = parser.parse_args()
    out = args.output_dir.resolve()
    if out.is_relative_to(ROOT):
        parser.error("Probe binaries must be external")
    cc = shutil.which(args.cc)
    if not cc:
        parser.error("Compiler not found")
    for include in (args.mgba_include, args.mgba_generated_include):
        if not include.is_dir():
            parser.error("Expected explicit existing mGBA include directories")
    args.mgba_library.resolve(strict=True)
    out.mkdir(parents=True, exist_ok=False)
    source = ROOT / "tools/native_probe.c"
    command = [cc, "-O2", "-Wall", "-Wextra", "-Werror", "-I", str(args.mgba_include.resolve()),
               "-I", str(args.mgba_generated_include.resolve()), str(source),
               str(args.mgba_library.resolve()), "-lz"]
    if sys.platform == "darwin":
        command += ["-framework", "CoreFoundation"]
    command += ["-o", str(out / "native-probe")]
    subprocess.run(command, check=True)
    headers = []
    for include in (args.mgba_include, args.mgba_generated_include):
        headers.extend(pin(p) for p in sorted(include.rglob("*.h")))
    report = {"schema": "ss2-native-probe-build-v1", "source": pin(source),
              "library": pin(args.mgba_library), "headers": headers,
              "compiler": pin(Path(cc)),
              "compiler_version": subprocess.check_output([cc, "--version"], text=True),
              "command": command, "probe": pin(out / "native-probe")}
    (out / "build-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"probe": report["probe"], "build_report": str(out / "build-report.json")}))


if __name__ == "__main__":
    main()
