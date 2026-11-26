"""Kiểm định đặc tả cơ khí Buồng Lõi Laser Cận Cảnh Khu 9 (E8-C).

Chạy: python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_khu9_futuristic_laser_lab_mechanism.py"
"""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from mechanism import idle_seam_errors, load_mechanism, motion_value, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\khu9-futuristic-laser-lab\clockwork\khu9-futuristic-laser-lab.mechanism.json")


class Khu9FuturisticLaserLabMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_mechanism(SPEC)
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))

    def test_valid_no_decorative_gear(self):
        self.assertEqual(validate(self.m), [])

    def test_timeline_48_beats(self):
        self.assertEqual(self.m.beats_total, 48)

    def test_idle_loop_seamless(self):
        self.assertEqual(idle_seam_errors(self.m), [])

    def test_heart_block_matches_p0(self):
        self.assertEqual(self.m.amplitude_deg, 8.0)
        self.assertEqual(self.m.escape_gear, "g_esc")
        self.assertEqual(self.m.gears["g_esc"].teeth, 20)
        self.assertEqual(self.m.gears["g_e2"].teeth, 40)
        self.assertEqual(self.m.gears["g_t1"].teeth, 20)
        self.assertEqual(self.m.gears["g_t1b"].teeth, 16)
        self.assertEqual(self.m.gears["g_t1b"].clutch, (0.0, 48.0))
        self.assertEqual(self.m.gears["g_main"].teeth, 32)

    def test_three_bays_tank_planetaries_glove_discs_and_orrery(self):
        # 3 khoang gầm: 60/40 · 56/36 · 48/30
        self.assertEqual(self.m.gears["g_b1"].teeth, 60)
        self.assertEqual(self.m.gears["g_b2"].teeth, 40)
        self.assertEqual(self.m.gears["g_b3"].teeth, 56)
        self.assertEqual(self.m.gears["g_b4"].teeth, 36)
        self.assertEqual(self.m.gears["g_b5"].teeth, 48)
        self.assertEqual(self.m.gears["g_b6"].teeth, 30)

        # Vành nắp bồn 120T + 4 bánh hành tinh 20T
        self.assertEqual(self.m.gears["g_cap"].teeth, 120)
        for k in range(1, 5):
            self.assertEqual(self.m.gears[f"g_pl{k}"].teeth, 20)

        # 2 đĩa găng 72T quay ngược chiều nhau trong [10, 40]
        self.assertEqual(self.m.gears["g_gl1"].teeth, 72)
        self.assertEqual(self.m.gears["g_gl2"].teeth, 72)
        k30 = solve_kinematics(self.m, 30.0)
        self.assertGreater(k30["g_gl1"] * k30["g_gl2"], -1e9)
        self.assertLess(k30["g_gl1"] * k30["g_gl2"], 0.0)

        # Hỗn thiên nghi mini + 4 kim đồng hồ áp suất dừng ở nhịp 46
        for gi in range(4):
            mo = next(m for m in self.raw["motions"] if m["part"] == f"gauge_ptr_{gi}")
            self.assertAlmostEqual(motion_value(self.m, mo, solve_kinematics(self.m, 46.0)), 0.0, places=4)
            self.assertAlmostEqual(motion_value(self.m, mo, solve_kinematics(self.m, 48.0)), 0.0, places=4)

    def test_three_plotter_arms_oscillate_with_pendulum(self):
        k_quarter = solve_kinematics(self.m, 0.5)  # sin(pi * 0.5) = +1 -> pendulum = +8°
        vals = []
        for pi in range(3):
            mo = next(m for m in self.raw["motions"] if m["part"] == f"plotter_arm_{pi}")
            self.assertEqual(mo["by"], "pendulum")
            v = motion_value(self.m, mo, k_quarter)
            self.assertLessEqual(abs(v), 10.5)
            self.assertGreaterEqual(abs(v), 7.5)
            vals.append(v)
        # Lệch pha (có tay dương, có tay âm)
        self.assertLess(vals[0] * vals[1], 0.0)

    def test_only_heart_beats_in_idle(self):
        a, b = solve_kinematics(self.m, 48), solve_kinematics(self.m, 56)
        moving = {g for g in self.m.gears if abs(b[g] - a[g]) > 1e-9}
        self.assertEqual(moving, {"g_esc", "g_e2", "g_t1"})


if __name__ == "__main__":
    unittest.main()
