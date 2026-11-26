"""Kiểm định đặc tả cơ khí Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (E1-B).

Chạy: python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_eryndor_spiral_city_mechanism.py"
"""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from mechanism import idle_seam_errors, load_mechanism, motion_value, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\eryndor-spiral-city\clockwork\eryndor-spiral-city.mechanism.json")


class EryndorSpiralCityMechanismTest(unittest.TestCase):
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
        self.assertEqual(self.m.gears["g_main"].teeth, 40)

    def test_three_coaxial_sleeves_counter_rotate(self):
        # Mỗi vành đứng trên ống lồng riêng s_v1..s_v3 đồng trục X=0, Y=0 với s_main
        for sid in ("s_v1", "s_v2", "s_v3"):
            sh = self.m.shafts[sid]
            self.assertEqual(tuple(sh.axis), (0.0, 0.0, 1.0))
            self.assertAlmostEqual(sh.origin[0], 0.0, places=3)
            self.assertAlmostEqual(sh.origin[1], 0.0, places=3)

        self.assertEqual(self.m.gears["g_ring1"].teeth, 300)
        self.assertEqual(self.m.gears["g_ring2"].teeth, 220)
        self.assertEqual(self.m.gears["g_ring3"].teeth, 140)

        k40 = solve_kinematics(self.m, 40)
        # Vành 1 (+, 8-40), Vành 2 (-, 12-40 qua g_idl đảo chiều), Vành 3 (+, 16-40)
        self.assertGreater(k40["g_ring1"], 5.0)
        self.assertLess(k40["g_ring2"], -5.0)
        self.assertGreater(k40["g_ring3"], 5.0)

        # Kiểm tra cửa sổ ly hợp riêng của 3 vành
        self.assertAlmostEqual(solve_kinematics(self.m, 8)["g_ring1"], 0.0, places=4)
        self.assertAlmostEqual(solve_kinematics(self.m, 12)["g_ring2"], 0.0, places=4)
        self.assertAlmostEqual(solve_kinematics(self.m, 16)["g_ring3"], 0.0, places=4)

    def test_hill_three_gears_and_eight_base_clusters(self):
        self.assertEqual(self.m.gears["g_hill1"].teeth, 96)
        self.assertEqual(self.m.gears["g_hill2"].teeth, 80)
        self.assertEqual(self.m.gears["g_hill3"].teeth, 64)
        for k in range(1, 9):
            self.assertEqual(self.m.gears[f"g_c{k}_56"].teeth, 56)
            self.assertEqual(self.m.gears[f"g_c{k}_32"].teeth, 32)

    def test_clock_hand_touches_xii_at_beat_46_and_stops(self):
        mo = next(m for m in self.raw["motions"] if m["part"] == "dial_hands")
        at = lambda b: motion_value(self.m, mo, solve_kinematics(self.m, b))  # noqa: E731
        # Tại nhịp 0 kim ở trước XII (> 0°), chạy theo chiều kim đồng hồ (giảm góc quanh +X) về đúng 0° (XII) ở nhịp 46
        self.assertGreater(at(0), 60.0)
        self.assertGreater(at(0), at(23))
        self.assertGreater(at(23), at(45))
        self.assertAlmostEqual(at(46), 0.0, places=5)
        self.assertAlmostEqual(at(48), 0.0, places=5)
        self.assertAlmostEqual(at(56), 0.0, places=5)

    def test_only_heart_beats_in_idle(self):
        a, b = solve_kinematics(self.m, 48), solve_kinematics(self.m, 56)
        moving = {g for g in self.m.gears if abs(b[g] - a[g]) > 1e-9}
        self.assertEqual(moving, {"g_esc", "g_e2", "g_t1"})


if __name__ == "__main__":
    unittest.main()
