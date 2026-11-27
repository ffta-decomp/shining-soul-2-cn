"""Verify the authorized binary fixtures survive source checkout byte-for-byte."""

import hashlib
import json
from pathlib import Path
import unittest
import zlib

FIXTURES = Path(__file__).resolve().parent / "fixtures"


class BatteryFixtureTests(unittest.TestCase):
    def test_manifest_hashes_and_native_slot_checksums(self):
        manifests = sorted(FIXTURES.glob("*/manifest.json"))
        self.assertGreaterEqual(len(manifests), 2)
        for manifest in manifests:
            report = json.loads(manifest.read_text())
            for name in ("before", "after"):
                with self.subTest(fixture=manifest.parent.name, stage=name):
                    path = manifest.parent / (name + ".sav")
                    data = path.read_bytes()
                    self.assertEqual(len(data), 65536)
                    self.assertEqual(hashlib.sha256(data).hexdigest(), report[name]["sha256"])
                    if "crc32" in report[name]:
                        self.assertEqual(f"{zlib.crc32(data):08x}", report[name]["crc32"])
                    valid = []
                    for slot in range(8):
                        primary = data[slot * 4096:(slot + 1) * 4096]
                        associated = data[(slot + 8) * 4096:(slot + 9) * 4096]
                        if (primary[0xCAC] == (~sum(primary[:0xCAC]) & 255) and
                                associated[0x51C] == (~sum(associated[:0x51C]) & 255)):
                            valid.append(slot)
                    self.assertTrue(valid, "Fixture has no native-loadable character pair")


if __name__ == "__main__":
    unittest.main()
