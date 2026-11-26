"""Kiểm định đặc tả cơ cấu A4 `crescent-ward-altar` bản cơ khí
(theo `concept_house_a4_crescent_moon_sea_clockwork_hero.jpg` & `docs/p_all/wave1_design.md`)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mechanism import idle_seam_errors, load_mechanism, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\crescent-ward-altar\clockwork\crescent-ward-altar.mechanism.json")


class CrescentWardAltarMechanismTest(unittest.TestCase):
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

    def test_four_concentric_rings_alternate_directions_and_staggered_windows(self):
        rings = ["g_r1", "g_r2", "g_r3", "g_r4"]
        expected_teeth = [360, 288, 216, 144]
        expected_shafts = ["s_r1", "s_r2", "s_r3", "s_r4"]
        for gid, z_exp, sh_exp in zip(rings, expected_teeth, expected_shafts):
            g = self.m.gears[gid]
            self.assertEqual(g.style, "ring")
            self.assertEqual(g.teeth, z_exp)
            self.assertEqual(g.shaft, sh_exp)

        k48 = solve_kinematics(self.m, 48.0)
        # g_r1 và g_r3 cùng chiều, g_r2 và g_r4 ngược chiều (xen chiều + / - / + / -)
        self.assertGreater(abs(k48["g_r1"]), 2.0)
        self.assertGreater(abs(k48["g_r2"]), 2.0)
        self.assertGreater(abs(k48["g_r3"]), 2.0)
        self.assertGreater(abs(k48["g_r4"]), 2.0)
        self.assertLess(k48["g_r1"] * k48["g_r2"], 0.0, "Vành 1 và Vành 2 phải quay ngược chiều nhau")
        self.assertLess(k48["g_r2"] * k48["g_r3"], 0.0, "Vành 2 và Vành 3 phải quay ngược chiều nhau")
        self.assertLess(k48["g_r3"] * k48["g_r4"], 0.0, "Vành 3 và Vành 4 phải quay ngược chiều nhau")

        # Kiểm cửa sổ ly hợp lệch nhau: [4,28], [8,32], [12,36], [16,40]
        k3 = solve_kinematics(self.m, 3.0)
        k6 = solve_kinematics(self.m, 6.0)
        k10 = solve_kinematics(self.m, 10.0)
        k14 = solve_kinematics(self.m, 14.0)
        self.assertAlmostEqual(k3["g_r1"], 0.0)
        self.assertNotAlmostEqual(k6["g_r1"], 0.0)
        self.assertAlmostEqual(k6["g_r2"], 0.0)
        self.assertNotAlmostEqual(k10["g_r2"], 0.0)
        self.assertAlmostEqual(k10["g_r3"], 0.0)
        self.assertNotAlmostEqual(k14["g_r3"], 0.0)
        self.assertAlmostEqual(k14["g_r4"], 0.0)

    def test_vortex_disc_and_underwater_and_colonnade_outputs(self):
        self.assertEqual(self.m.gears["g_vortex"].teeth, 48)
        self.assertEqual(self.m.gears["g_vortex"].clutch, (20.0, 46.0))
        k18 = solve_kinematics(self.m, 18.0)
        k48 = solve_kinematics(self.m, 48.0)
        self.assertAlmostEqual(k18["g_vortex"], 0.0)
        self.assertGreater(abs(k48["g_vortex"]), 20.0)

        for i in range(1, 7):
            uw = f"g_uw{i}"
            self.assertEqual(self.m.gears[uw].teeth, 56)
            self.assertGreater(abs(k48[uw]), 15.0)
            hi = f"g_h{i}_in"
            ho = f"g_h{i}_out"
            self.assertEqual(self.m.gears[hi].teeth, 30)
            self.assertEqual(self.m.gears[ho].teeth, 20)
            self.assertGreater(abs(k48[ho]), 15.0)

    def test_only_heart_beats_in_idle(self):
        a, b = solve_kinematics(self.m, 48), solve_kinematics(self.m, 56)
        moving = {g for g in self.m.gears if abs(b[g] - a[g]) > 1e-9}
        self.assertEqual(moving, {"g_esc", "g_e2", "g_t1"})


if __name__ == "__main__":
    unittest.main()
