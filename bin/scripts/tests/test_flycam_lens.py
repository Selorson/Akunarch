"""Flycam 1.1: chuẩn ống kính chung (tiêu cự mm full-frame 36 mm ngang ↔ góc ngang ↔ góc dọc)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "world"))
import flycam_lens as LENS  # noqa: E402
import world_layout as L  # noqa: E402


class FlycamLensTest(unittest.TestCase):
    def test_50deg_horizontal_is_38_6mm(self):
        self.assertAlmostEqual(LENS.hfov_to_mm(50.0), 38.6, delta=0.05)
        self.assertAlmostEqual(LENS.mm_to_hfov(38.6), 50.0, delta=0.05)

    def test_vertical_fov_at_16_9(self):
        self.assertAlmostEqual(LENS.hfov_to_vfov(50.0, 16 / 9), 29.4, delta=0.05)
        self.assertAlmostEqual(LENS.mm_to_vfov(38.6, 16 / 9), 29.4, delta=0.05)

    def test_roundtrip_many(self):
        for mm in (14, 18, 24, 35, 50, 85, 135):
            self.assertAlmostEqual(LENS.hfov_to_mm(LENS.mm_to_hfov(mm)), mm, places=6)

    def test_old_file_reads_fov_as_horizontal(self):
        d = json.loads((L.WORLD_DIR / "flycam" / "eryndor_test.json").read_text(encoding="utf-8"))
        self.assertAlmostEqual(LENS.frame_lens_mm(d["frames"][0]), 38.6, delta=0.05)
        self.assertAlmostEqual(LENS.frame_lens_mm({"lens_mm": 24.0, "fov_deg": 50}), 24.0)
        self.assertAlmostEqual(LENS.frame_lens_mm({}), 38.6, delta=0.05, msg="mặc định 50° ngang")


if __name__ == "__main__":
    unittest.main()
