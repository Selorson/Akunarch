"""Kiểm định đặc tả cơ cấu A5 `sky-sanctum-spire` bản cơ khí
(theo `concept_house_a5_sky_archipelago_clockwork_hero.jpg` & `docs/p_all/wave2_design.md`)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mechanism import idle_seam_errors, load_mechanism, motion_value, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\sky-sanctum-spire\clockwork\sky-sanctum-spire.mechanism.json")


class SkySanctumSpireMechanismTest(unittest.TestCase):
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

    def test_standard_heart_block_h(self):
        self.assertEqual(self.m.escape_gear, "g_esc")
        self.assertAlmostEqual(self.m.amplitude_deg, 8.0)
        self.assertEqual(self.m.gears["g_esc"].teeth, 20)
        self.assertEqual(self.m.gears["g_e2"].teeth, 40)
        self.assertEqual(self.m.gears["g_t1"].teeth, 20)
        self.assertEqual(self.m.gears["g_t1b"].teeth, 16)
        self.assertEqual(self.m.gears["g_t1b"].clutch, (0.0, 48.0))

    def test_armillary_five_rings_and_helical_screw(self):
        k46 = solve_kinematics(self.m, 46.0)
        self.assertGreater(abs(k46["g_arm"]), 30.0)
        self.assertGreater(abs(k46["g_screw"]), 30.0)
        motions = {mo["part"]: mo for mo in self.raw["motions"]}
        for i in range(5):
            pid = f"arm_ring_{i}"
            self.assertIn(pid, motions)
            val = motion_value(self.m, motions[pid], k46)
            self.assertGreater(abs(val), 5.0)

    def test_satellite_bridge_shafts_and_cliff_wheel_and_obelisk_gears(self):
        k44 = solve_kinematics(self.m, 44.0)
        for gid in ("g_tr", "g_ob1", "g_ob2", "g_ob3", "g_ob4", "g_isl1", "g_isl1b", "g_isl2", "g_isl3", "g_face"):
            self.assertIn(gid, self.m.gears)
            self.assertGreater(abs(k44[gid]), 5.0, f"{gid} không quay")
        self.assertEqual(self.m.gears["g_face"].teeth, 72)
        self.assertEqual(self.m.gears["g_tr"].teeth, 160)

    def test_only_heart_beats_in_idle(self):
        a, b = solve_kinematics(self.m, 48), solve_kinematics(self.m, 56)
        moving = {g for g in self.m.gears if abs(b[g] - a[g]) > 1e-9}
        self.assertEqual(moving, {"g_esc", "g_e2", "g_t1"})


if __name__ == "__main__":
    unittest.main()
