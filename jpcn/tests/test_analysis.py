"""Header and bounded candidate-scan checks using synthetic bytes only."""

import importlib.util
from pathlib import Path
import struct
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "tools/analyze_rom.py"
SPEC = importlib.util.spec_from_file_location("analyze_rom", SOURCE)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class AnalysisTests(unittest.TestCase):
    def test_header_checksum_and_branch(self):
        image = bytearray(0xC0)
        struct.pack_into("<I", image, 0, 0xEA00002E)
        image[0xA0:0xAC] = b"SHININGSOUL2"
        image[0xAC:0xB0] = b"AU2J"
        image[0xB2] = 0x96
        image[0xBD] = (-sum(image[0xA0:0xBD]) - 0x19) & 255
        header = MODULE.analyze(bytes(image))["header"]
        self.assertTrue(header["checksum_valid"])
        self.assertEqual(header["arm_branch_target"], "0x080000c0")
        image[0xA0] ^= 1
        self.assertFalse(MODULE.analyze(bytes(image))["header"]["checksum_valid"])

    def test_trailing_pointer_run_is_reported_as_unverified(self):
        image = bytearray(0x100)
        image.extend(struct.pack("<16I", *[0x080000C0 + i * 2 for i in range(16)]))
        pointers = MODULE.analyze(bytes(image))["pointer_run_candidates"]
        self.assertEqual(len(pointers), 1)
        self.assertEqual(pointers[0]["count"], 16)
        self.assertFalse(pointers[0]["verified_table"])

    def test_padding_does_not_authorize_injection(self):
        report = MODULE.analyze(bytes(8192))
        self.assertFalse(report["constant_run_candidates"][0]["available_for_injection"])

    def test_short_input_rejected(self):
        with self.assertRaises(ValueError):
            MODULE.analyze(bytes(191))


if __name__ == "__main__":
    unittest.main()
