"""Kiểm định đặc tả cơ khí Tổ Hợp Phòng Thí Nghiệm Ngầm Khu 9 (Wave 4 E8-B `khu9-underground-lab`).

Chạy: python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_khu9_underground_lab_mechanism.py"
"""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from mechanism import idle_seam_errors, load_mechanism, motion_value, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\khu9-underground-lab\clockwork\khu9-underground-lab.mechanism.json")


class Khu9UndergroundLabMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_mechanism(SPEC)
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))

    def test_valid_no_decorative_gear(self):
        self.assertEqual(validate(self.m), [])

    def test_timeline_48_beats_and_seamless_idle(self):
        self.assertEqual(self.m.beats_total, 48)
        self.assertEqual(idle_seam_errors(self.m), [])

    def test_single_heart_block_p0_and_s_console_branch(self):
        # Duy nhất 1 khối tim H chuẩn P0 cấp nguồn cho cả phòng VÀ bàn điều khiển E8-C qua `s_console`
        self.assertEqual(self.m.amplitude_deg, 8.0)
        self.assertEqual(self.m.escape_gear, "g_esc")
        self.assertEqual(self.m.gears["g_esc"].teeth, 20)
        self.assertEqual(self.m.gears["g_e2"].teeth, 40)
        self.assertEqual(self.m.gears["g_t1"].teeth, 20)
        self.assertEqual(self.m.gears["g_t1b"].teeth, 16)
        self.assertEqual(self.m.gears["g_t1b"].clutch, (0.0, 48.0))
        self.assertEqual(self.m.gears["g_main"].teeth, 32)
        self.assertIn("s_console", self.m.shafts, "Thiếu trục nối `s_console` truyền động sang bàn E8-C")

    def test_twenty_floor_gears_staggered_clutches(self):
        # 4 ô sàn × (1 bánh mặt trời 48T + 4 bánh hành tinh 24T) = 20 bánh đầu ra, ly hợp so le 4-28, 8-32, 12-36, 16-40
        expected_windows = {1: (4.0, 28.0), 2: (8.0, 32.0), 3: (12.0, 36.0), 4: (16.0, 40.0)}
        for bay_idx, win in expected_windows.items():
            sun = self.m.gears[f"g_sun{bay_idx}"]
            self.assertEqual(sun.teeth, 48)
            self.assertEqual(sun.clutch, win)
            for pl_idx in range(1, 5):
                pl = self.m.gears[f"g_fb{bay_idx}_pl{pl_idx}"]
                self.assertEqual(pl.teeth, 24)

    def test_gauntlet_cradle_tilts_15_deg_beats_20_to_28(self):
        self.assertIn("h_cradle", self.m.elements)
        self.assertEqual(self.m.gears["g_tilt"].teeth, 30)
        k20 = solve_kinematics(self.m, 20.0)
        k24 = solve_kinematics(self.m, 24.0)
        k28 = solve_kinematics(self.m, 28.0)
        k48 = solve_kinematics(self.m, 48.0)
        self.assertAlmostEqual(k20["h_cradle"], 0.0, places=4)
        self.assertAlmostEqual(k24["h_cradle"], 7.5, places=3)
        self.assertAlmostEqual(k28["h_cradle"], 15.0, places=3)
        self.assertAlmostEqual(k48["h_cradle"], 15.0, places=3)

    def test_overhead_emitter_lowers_600_mm_beats_30_to_38(self):
        self.assertIn("ls_emitter", self.m.elements)
        self.assertEqual(self.m.gears["g_em"].teeth, 20)
        k30 = solve_kinematics(self.m, 30.0)
        k34 = solve_kinematics(self.m, 34.0)
        k38 = solve_kinematics(self.m, 38.0)
        k48 = solve_kinematics(self.m, 48.0)
        self.assertAlmostEqual(abs(k30["ls_emitter"]), 0.0, places=3)
        self.assertAlmostEqual(abs(k34["ls_emitter"]), 300.0, places=2)
        self.assertAlmostEqual(abs(k38["ls_emitter"]), 600.0, places=2)
        self.assertAlmostEqual(abs(k48["ls_emitter"]), 600.0, places=2)

        mo = next(m for m in self.raw["motions"] if m["part"] == "overhead_emitter")
        self.assertAlmostEqual(abs(motion_value(self.m, mo, k38)), 600.0, places=2)

    def test_beam_vault_workbench_and_console_outputs(self):
        self.assertEqual(self.m.gears["g_bm1"].teeth, 40)
        self.assertEqual(self.m.gears["g_bm2"].teeth, 40)
        self.assertEqual(self.m.gears["g_vault"].teeth, 60)
        self.assertEqual(self.m.gears["g_wb1"].teeth, 48)
        self.assertEqual(self.m.gears["g_wb2"].teeth, 32)
        self.assertEqual(self.m.gears["g_wb3"].teeth, 40)
        self.assertEqual(self.m.gears["g_cap"].teeth, 120)
        self.assertEqual(self.m.gears["g_gl1"].teeth, 72)
        self.assertEqual(self.m.gears["g_gl2"].teeth, 72)

    def test_only_heart_beats_in_idle(self):
        a, b = solve_kinematics(self.m, 48.0), solve_kinematics(self.m, 56.0)
        moving = {g for g in self.m.gears if abs(b[g] - a[g]) > 1e-9}
        self.assertEqual(moving, {"g_esc", "g_e2", "g_t1"})


if __name__ == "__main__":
    unittest.main()
