"""Reader/measurement rejection checks independent of generated healthbar tiles."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import check_healthbar_replay as replay


class ReplayCheckerTests(unittest.TestCase):
    def test_ppm_keeps_whitespace_valued_first_pixel(self):
        raster = b"\x0a\x20\x0d"
        self.assertEqual(replay.ppm(b"P6\n# comment\n1 1\n255\n" + raster), (1, 1, raster))

    def test_ppm_rejects_truncated_raster(self):
        with self.assertRaisesRegex(ValueError, "raster size"):
            replay.ppm(b"P6\n2 1\n255\nabc")

    def test_visible_width_requires_contiguous_aligned_rows(self):
        color = (33, 222, 57)
        pixels = bytearray(240 * 160 * 3)
        for y in range(21, 24):
            for x in range(12, 32):
                start = (y * 240 + x) * 3
                pixels[start:start + 3] = bytes(color)
        frame = {"name": "synthetic-frame", "bars": [{"x": 10, "y": 20}], "fill_rgb": color,
                 "fill_palette_word": 0x1f64, "raster": bytes(pixels)}
        self.assertEqual([row["width"] for row in replay.rendered_fill(frame, 20)["rows"]], [20, 20, 20])
        with self.assertRaisesRegex(ValueError, "24-pixel"):
            replay.rendered_fill(frame, 24)
        offset = (22 * 240 + 18) * 3
        pixels[offset:offset + 3] = b"\0\0\0"
        frame["raster"] = bytes(pixels)
        with self.assertRaisesRegex(ValueError, "contiguous"):
            replay.rendered_fill(frame, 20)

    def test_soul_hud_mask_never_hides_hp_sp_or_adjacent_pixels(self):
        self.assertTrue(replay.ignored_soul_hud_pixel(128, 0, True))
        self.assertTrue(replay.ignored_soul_hud_pixel(175, 7, True))
        for x, y in ((127, 0), (176, 0), (128, 8), (0, 0)):
            self.assertFalse(replay.ignored_soul_hud_pixel(x, y, True))
        self.assertFalse(replay.ignored_soul_hud_pixel(128, 0, False))

    def test_multiple_oam_bars_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "one hardware"):
            replay.rendered_fill({"name": "synthetic", "bars": [{}, {}]}, 20)


if __name__ == "__main__":
    unittest.main()
