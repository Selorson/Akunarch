"""Kiểm định đặc tả cơ cấu đồng hồ Vịnh Biển Bão & Pháo Đài Dún Scáith
(`singularity-dun-scaith.mechanism.json`, Wave 3 E6).
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

CLOCKWORK_DIR = Path(r"E:\Akunarch\bin\scripts\clockwork")
if str(CLOCKWORK_DIR) not in sys.path:
    sys.path.insert(0, str(CLOCKWORK_DIR))

from mechanism import idle_seam_errors, load_mechanism, solve_kinematics, validate  # noqa: E402

MECH_JSON = Path(r"E:\Akunarch\projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.mechanism.json")


class SingularityDunScaithMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_mechanism(MECH_JSON)

    def test_validate_zero_errors(self):
        self.assertEqual(validate(self.m), [])

    def test_idle_seam_zero_errors(self):
        self.assertEqual(idle_seam_errors(self.m), [])

    def test_heart_matches_p0_standard(self):
        self.assertEqual(self.m.escape_gear, "g_esc")
        self.assertAlmostEqual(self.m.amplitude_deg, 8.0)
        self.assertEqual(self.m.gears["g_esc"].teeth, 20)
        self.assertEqual(self.m.gears["g_e2"].teeth, 40)
        self.assertEqual(self.m.gears["g_t1"].teeth, 20)
        self.assertEqual(self.m.gears["g_t1b"].teeth, 16)
        self.assertEqual(self.m.gears["g_t1b"].clutch, (0.0, 48.0))
        self.assertEqual(self.m.gears["g_main"].teeth, 32)

    def test_three_concentric_courtyard_rings_counter_rotate(self):
        k = solve_kinematics(self.m, 48.0)
        self.assertEqual(self.m.gears["g_ad1"].style, "ring")
        self.assertEqual(self.m.gears["g_ad2"].style, "ring")
        self.assertEqual(self.m.gears["g_ad3"].style, "ring")
        self.assertEqual(self.m.gears["g_ad1"].teeth, 200)
        self.assertEqual(self.m.gears["g_ad2"].teeth, 150)
        self.assertEqual(self.m.gears["g_ad3"].teeth, 100)
        # g_ad1 (+) và g_ad3 (+) cùng chiều dương, g_ad2 (-) ngược chiều âm qua bánh trung gian g_idl
        self.assertGreater(k["g_ad1"], 0.0)
        self.assertLess(k["g_ad2"], 0.0)
        self.assertGreater(k["g_ad3"], 0.0)

    def test_drawbridge_hinge_lowers_75_deg_and_holds_in_idle(self):
        k0 = solve_kinematics(self.m, 0.0)
        k8 = solve_kinematics(self.m, 8.0)
        k18 = solve_kinematics(self.m, 18.0)
        k48 = solve_kinematics(self.m, 48.0)
        k56 = solve_kinematics(self.m, 56.0)
        self.assertAlmostEqual(k0["h_draw"], 0.0, places=4)
        self.assertAlmostEqual(k8["h_draw"], 0.0, places=4)
        self.assertAlmostEqual(k18["h_draw"], 75.0, delta=0.5)
        self.assertAlmostEqual(k48["h_draw"], 75.0, delta=0.5)
        self.assertAlmostEqual(k56["h_draw"], k48["h_draw"], places=6)

    def test_all_wave3_trains_present_and_turning(self):
        k = solve_kinematics(self.m, 48.0)
        expected = [
            "g_wr1", "g_wr2", "g_wr3", "g_wr4",
            "g_wl1", "g_wl2", "g_wl3", "g_wl4", "g_wl5", "g_wl6",
            "g_br1", "g_br2", "g_br3",
            "g_rose", "g_twr", "g_winch",
            "g_sea1", "g_sea2", "g_sea3", "g_sea4", "g_sea5", "g_sea6",
        ]
        for gid in expected:
            self.assertIn(gid, k)
            self.assertGreater(abs(k[gid]), 10.0, f"{gid} không quay đủ góc")


if __name__ == "__main__":
    unittest.main()
