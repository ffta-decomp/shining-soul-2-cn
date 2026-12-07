from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build import apply_bps, create_expansion_bps, read_retail


class BuildTest(unittest.TestCase):
    def test_bps_repeats_erase_bytes_around_payload(self):
        source = b"source" * 32
        target = b"target" * 32 + b"\xff" * 4096 + b"payload" + b"\xff" * 2048
        patch = create_expansion_bps(source, target, b"gameplay")
        self.assertLess(len(patch), 512)
        self.assertEqual(apply_bps(source, patch), target)
        self.assertEqual(create_expansion_bps(source, target, b"gameplay"), patch)

    def test_wrong_rom_revision_or_fingerprint_is_rejected(self):
        from hashlib import sha256
        baseline = bytearray(256)
        baseline[0xAC:0xB0] = b"AU2P"
        profile = {
            "size": len(baseline), "game_code": "AU2P", "revision": 0,
            "sha256": sha256(baseline).hexdigest(),
        }
        with TemporaryDirectory() as directory:
            path = Path(directory) / "retail.gba"
            path.write_bytes(baseline)
            self.assertEqual(read_retail(path, profile), baseline)
            baseline[0xBC] = 1
            path.write_bytes(baseline)
            with self.assertRaisesRegex(ValueError, "revision 0"):
                read_retail(path, profile)
            baseline[0xBC] = 0
            baseline[-1] = 1
            path.write_bytes(baseline)
            with self.assertRaisesRegex(ValueError, "revision 0"):
                read_retail(path, profile)

    def test_two_roms_in_zip_are_rejected(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "mixed.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("first.gba", b"\x00")
                archive.writestr("second.gba", b"\x00")
            with self.assertRaisesRegex(ValueError, "exactly one"):
                read_retail(path, {"size": 1})


if __name__ == "__main__":
    unittest.main()
