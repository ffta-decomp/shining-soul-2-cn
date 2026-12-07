"""Synthetic safety checks and a real ARM toolchain/BPS integration check."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import random
import shutil
import struct
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import bps_patch
import build
from common import external_output, sha256


def seal(header_actions: bytes, source: bytes, target: bytes) -> bytes:
    patch = header_actions + struct.pack("<II", zlib.crc32(source), zlib.crc32(target))
    return patch + struct.pack("<I", zlib.crc32(patch))


class BpsTests(unittest.TestCase):
    def test_deterministic_round_trips(self):
        rng = random.Random(6317)
        for size in (0, 1, 127, 128, 129, 16384):
            source = rng.randbytes(size)
            for target in (source, b"new" + source, source[:size // 2], rng.randbytes(size)):
                patch = bps_patch.create(source, target, b"synthetic fixture")
                self.assertEqual(patch, bps_patch.create(source, target, b"synthetic fixture"))
                self.assertEqual(bps_patch.apply(source, patch), target)

    def test_fixed_vectors_copy_actions(self):
        # Hand-encoded BPS varints, independent of the writer: 0x80 | n.
        source, target = b"abc", b"abcbc"
        patch = seal(b"BPS1\x83\x85\x80\x88\x86\x82", source, target)
        self.assertEqual(bps_patch.apply(source, patch), target)
        target = b"aaaaa"
        patch = seal(b"BPS1\x80\x85\x80\x81a\x8f\x80", b"", target)
        self.assertEqual(bps_patch.apply(b"", patch), target)

    def test_reject_corruption_wrong_source_and_truncation(self):
        source, target = b"abcdefgh", b"abXdefgh!"
        patch = bps_patch.create(source, target)
        for invalid in (patch[:-1], patch[:8], patch[:10] + bytes([patch[10] ^ 1]) + patch[11:]):
            with self.assertRaises(ValueError):
                bps_patch.apply(source, invalid)
        with self.assertRaisesRegex(ValueError, "source CRC32"):
            bps_patch.apply(b"bad input", patch)

    def test_reject_action_outside_target(self):
        patch = seal(b"BPS1\x80\x81\x80\x85ab", b"", b"a")
        with self.assertRaisesRegex(ValueError, "target bounds"):
            bps_patch.apply(b"", patch)

    def test_reject_unavailable_copy(self):
        patch = seal(b"BPS1\x80\x81\x80\x83\x80", b"", b"a")
        with self.assertRaisesRegex(ValueError, "available target"):
            bps_patch.apply(b"", patch)

    def test_high_rom_offset(self):
        source = b"\0" * (0x1000000 + 128)
        target = source[:-4] + b"HIGH"
        patch = bps_patch.create(source, target)
        self.assertLess(len(patch), 64)
        self.assertEqual(bps_patch.apply(source, patch), target)


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.baseline = b"\xff" * 0x1000
        self.profile = {"schema": 1, "id": "synthetic", "rom": {"sha256": sha256(self.baseline), "size": len(self.baseline)},
                        "payload": {"offset": "0x200", "size": "0x100", "expected_fill": 255,
                                    "evidence": "Synthetic fixture reservation; no game claim"},
                        "hooks": [{"kind": "bytes", "offset": "0x100", "expected": "ffff", "data": "1122",
                                   "purpose": "synthetic instruction", "state": "thumb"}]}

    def test_profile_authentication(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "profile.json"
            path.write_text(json.dumps(self.profile))
            self.assertEqual(build.load_profile(path, self.baseline)["id"], "synthetic")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                build.load_profile(path, b"\0" + self.baseline[1:])

    def test_original_fill_and_hook_rejections(self):
        build.validate_install(self.profile, self.baseline)
        for mutate, expected in (
            (lambda p: p["payload"].update(offset=0xffc), "bounds"),
            (lambda p: p["payload"].update(expected_fill=0), "fill mismatch"),
            (lambda p: p["payload"].update(evidence=""), "evidence"),
            (lambda p: p["hooks"][0].update(offset=0x200), "Overlapping"),
            (lambda p: p["hooks"][0].update(expected="0000"), "original bytes"),
            (lambda p: p["hooks"][0].update(data="11223344"), "ROM size"),
            (lambda p: p["hooks"][0].update(offset=0x101), "alignment"),
            (lambda p: p["hooks"][0].update(offset=0x80), "Header"),
        ):
            profile = json.loads(json.dumps(self.profile))
            mutate(profile)
            with self.assertRaisesRegex(ValueError, expected):
                build.validate_install(profile, self.baseline)

    def test_write_guards_and_gaps(self):
        writes = [{"offset": 0x100, "expected": b"\xff\xff", "data": b"ab", "purpose": "one"},
                  {"offset": 0x104, "expected": b"\xff\xff", "data": b"cd", "purpose": "two"}]
        target = build.apply_writes(self.baseline, writes)
        self.assertEqual(target[0x100:0x106], b"ab\xff\xffcd")
        writes[1]["offset"] = 0x101
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            build.apply_writes(self.baseline, writes)
        with self.assertRaisesRegex(ValueError, "bounds"):
            build.apply_writes(self.baseline, [{"offset": len(self.baseline), "expected": b"x", "data": b"y", "purpose": "bad"}])

    def test_output_safety(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            external_output(ROOT / "local" / "should-not-exist")
        with tempfile.TemporaryDirectory() as folder:
            parent = Path(folder)
            source = parent / "rom.gba"
            source.write_bytes(self.baseline)
            with self.assertRaisesRegex(ValueError, "contain an input"):
                external_output(parent, (source,))
            with self.assertRaises(FileExistsError):
                external_output(parent)

    def test_feature_off_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            parent = Path(folder)
            rom, profile, output = parent / "input.gba", parent / "profile.json", parent / "baseline"
            rom.write_bytes(self.baseline)
            profile.write_text(json.dumps(self.profile))
            with contextlib.redirect_stdout(io.StringIO()):
                report = build.main(["--mode", "baseline", "--rom", str(rom), "--profile", str(profile), "--output-dir", str(output)])
            self.assertEqual((output / "shining-soul-2.gba").read_bytes(), self.baseline)
            self.assertEqual(report["changed_bytes"], 0)
            self.assertFalse(report["feature_enabled"])
            with self.assertRaises(FileExistsError):
                build.main(["--mode", "baseline", "--rom", str(rom), "--profile", str(profile), "--output-dir", str(output)])

    def test_reject_odd_absolute_rom_function_binding_before_tools(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            profile = {"bindings": {"NativeQueueCopy": "0x08001349"}}
            # Nonexistent tool names prove the dangerous binding is rejected
            # before any compilation or linker veneer can be generated.
            with self.assertRaisesRegex(ValueError, "DATA symbols only.*typed Thumb ASM.*BX shim"):
                build.compile_payload(profile, output, 0x09000100, 0x100,
                                      clang="this-compiler-must-not-run", prefix="missing-arm-")
            self.assertEqual(list(output.iterdir()), [])

    @unittest.skipUnless(shutil.which("clang") and shutil.which("arm-none-eabi-ld"), "ARM toolchain unavailable")
    def test_arm_compile_determinism_and_patch_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            parent = Path(folder)
            profile = json.loads(json.dumps(self.profile))
            profile["hooks"] = [{"kind": "pointer32", "offset": "0x100", "expected": "ffffffff",
                                 "symbol": "PatchIdentity", "thumb": True, "purpose": "synthetic function pointer"}]
            rom, config = parent / "input.gba", parent / "profile.json"
            rom.write_bytes(self.baseline)
            config.write_text(json.dumps(profile))
            reports = []
            with contextlib.redirect_stdout(io.StringIO()):
                for index in range(2):
                    reports.append(build.main(["--mode", "patch", "--rom", str(rom), "--profile", str(config),
                                               "--output-dir", str(parent / f"run{index}")]))
            one, two = parent / "run0", parent / "run1"
            self.assertEqual((one / "payload.bin").read_bytes(), (two / "payload.bin").read_bytes())
            self.assertEqual((one / "patch.bps").read_bytes(), (two / "patch.bps").read_bytes())
            target = (one / "shining-soul-2.gba").read_bytes()
            self.assertEqual(bps_patch.apply(self.baseline, (one / "patch.bps").read_bytes()), target)
            address = struct.unpack_from("<I", target, 0x100)[0]
            self.assertEqual(address, 0x08000201)
            self.assertTrue(reports[0]["bps_replay_verified"])
            self.assertEqual(target[:0xc0], self.baseline[:0xc0])
            self.assertEqual(rom.read_bytes(), self.baseline)

    @unittest.skipUnless(shutil.which("clang") and shutil.which("arm-none-eabi-ld"), "ARM toolchain unavailable")
    def test_actual_assembly_source_and_preprocessor_defines(self):
        # The fixture is authored inside a private, temporary engine directory
        # to exercise the same source allowlist as real game patches.
        with tempfile.TemporaryDirectory(prefix=".asm-test-", dir=ROOT / "engine") as sources:
            source = Path(sources) / "bridge.s"
            source.write_text(""".syntax unified
.cpu arm7tdmi
.thumb
.section .text.test_bridge, "ax", %progbits
.global TestBridge
.type TestBridge, %function
.thumb_func
TestBridge:
    movs r0, #TEST_VALUE
    bx lr
.size TestBridge, . - TestBridge
""")
            with tempfile.TemporaryDirectory() as folder:
                output = Path(folder) / "compile"
                output.mkdir()
                profile = {"sources": [str(source.relative_to(ROOT))], "defines": {"TEST_VALUE": 7}}
                report = build.compile_payload(profile, output, 0x09000100, 0x100)
                self.assertEqual((output / "payload.bin").read_bytes(), b"\x07\x20\x70\x47")
                self.assertEqual(report["symbols"]["TestBridge"], 0x09000100)
                self.assertIn("TestBridge", (output / "patch.asm").read_text())


if __name__ == "__main__":
    unittest.main()
