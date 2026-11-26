"""Kiểm tra đặc tả toán học động học của Bản Cơ Khí E7 `singularity-stonehenge-avalon`.

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_singularity_stonehenge_avalon_mechanism.py" -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from mechanism import idle_seam_errors, load_mechanism, solve_kinematics, validate  # noqa: E402

SPEC = Path(
    r"E:\Akunarch\projects\singularity-stonehenge-avalon\clockwork\singularity-stonehenge-avalon.mechanism.json"
)


class SingularityStonehengeAvalonMechanismSpecTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mech = load_mechanism(SPEC)

    def test_validate_and_idle_seam_zero_errors(self):
        self.assertEqual(validate(self.mech), [])
        self.assertEqual(idle_seam_errors(self.mech), [])

    def test_heart_core_p0_standard(self):
        self.assertEqual(self.mech.beats_total, 48)
        self.assertEqual(self.mech.escape_gear, "g_esc")
        self.assertAlmostEqual(self.mech.amplitude_deg, 8.0)
        self.assertEqual(self.mech.gears["g_esc"].teeth, 20)
        self.assertEqual(self.mech.gears["g_e2"].teeth, 40)
        self.assertEqual(self.mech.gears["g_t1"].teeth, 20)
        self.assertEqual(self.mech.gears["g_t1b"].teeth, 16)
        self.assertEqual(self.mech.gears["g_t1b"].clutch, (0.0, 48.0))
        self.assertEqual(self.mech.gears["g_main"].teeth, 32)

    def test_counter_rotating_rune_rings_and_12_rim_gears(self):
        g_in = self.mech.gears["g_in"]
        g_out = self.mech.gears["g_out"]
        self.assertEqual((g_in.teeth, g_in.style), (160, "ring"))
        self.assertEqual((g_out.teeth, g_out.style), (400, "ring"))
        self.assertIn("g_idl", self.mech.gears)
        self.assertIn("g_in_pin", self.mech.gears)
        self.assertEqual(self.mech.gears["g_in_pin"].teeth, 20)

        for k in range(1, 13):
            gid = f"g_rim{k}"
            self.assertIn(gid, self.mech.gears)
            self.assertEqual(self.mech.gears[gid].teeth, 32)
            self.assertIn(f"out_rim{k}", self.mech.elements)

        k_end = solve_kinematics(self.mech, 48.0)
        self.assertGreater(k_end["g_in"], 10.0)
        self.assertLess(k_end["g_out"], -5.0)

    def test_six_pillar_face_gears_and_chest_lid_hinge(self):
        for k in range(1, 7):
            gid = f"g_st{k}"
            self.assertIn(gid, self.mech.gears)
            self.assertEqual(self.mech.gears[gid].teeth, 24)
            self.assertIn(f"out_st{k}", self.mech.elements)

        self.assertIn("g_lid", self.mech.gears)
        self.assertEqual(self.mech.gears["g_lid"].teeth, 20)
        self.assertIn("h_lid", self.mech.elements)
        self.assertAlmostEqual(self.mech.elements["h_lid"].max_deg, 100.0)

        k34 = solve_kinematics(self.mech, 34.0)
        k42 = solve_kinematics(self.mech, 42.0)
        k48 = solve_kinematics(self.mech, 48.0)
        self.assertAlmostEqual(k34["h_lid"], 0.0, places=4)
        self.assertAlmostEqual(k42["h_lid"], 100.0, delta=0.5)
        self.assertAlmostEqual(k48["h_lid"], 100.0, delta=0.5)


if __name__ == "__main__":
    unittest.main()
