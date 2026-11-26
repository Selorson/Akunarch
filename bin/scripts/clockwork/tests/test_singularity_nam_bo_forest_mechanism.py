"""Kiểm định đặc tả cơ cấu E2 `singularity-nam-bo-forest` bản cơ khí
(theo `concept_house_e2_nambo_wild_cavern_clockwork_hero.jpg` & `docs/p_all/wave2_design.md`)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mechanism import idle_seam_errors, load_mechanism, motion_value, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\singularity-nam-bo-forest\clockwork\singularity-nam-bo-forest.mechanism.json")


class SingularityNamBoForestMechanismTest(unittest.TestCase):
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
        self.assertEqual(self.m.gears["g_main"].teeth, 32)

    def test_six_synchronized_ceiling_drills(self):
        k44 = solve_kinematics(self.m, 44.0)
        self.assertEqual(self.m.gears["g_dsun"].teeth, 36)
        self.assertGreater(abs(k44["g_dsun"]), 30.0)
        motions = {mo["part"]: mo for mo in self.raw["motions"]}
        drill_angles = []
        for i in range(6):
            gid = f"g_drill{i + 1}"
            pid = f"drill_bit_{i}"
            self.assertEqual(self.m.gears[gid].teeth, 12)
            self.assertGreater(abs(k44[gid]), 90.0, f"{gid} không quay đủ tốc độ 3x g_dsun")
            self.assertIn(pid, motions)
            val = motion_value(self.m, motions[pid], k44)
            drill_angles.append(val)
        # Cả 6 mũi khoan nhũ đá trên trần động phải quay đồng bộ cùng góc độ
        for ang in drill_angles[1:]:
            self.assertAlmostEqual(ang, drill_angles[0], places=4)

    def test_base_trains_cave_wheels_and_left_cliff_wheel(self):
        k40 = solve_kinematics(self.m, 40.0)
        for gid, teeth in (
            ("g_a1", 48), ("g_a2", 30), ("g_a3", 40),
            ("g_b1", 48), ("g_b2", 24), ("g_b3", 36),
            ("g_cv1", 40), ("g_cv2", 40), ("g_cliff", 80),
        ):
            self.assertIn(gid, self.m.gears)
            self.assertEqual(self.m.gears[gid].teeth, teeth)
            self.assertGreater(abs(k40[gid]), 5.0, f"{gid} không quay")

    def test_only_heart_beats_in_idle(self):
        a, b = solve_kinematics(self.m, 48), solve_kinematics(self.m, 56)
        moving = {g for g in self.m.gears if abs(b[g] - a[g]) > 1e-9}
        self.assertEqual(moving, {"g_esc", "g_e2", "g_t1"})


if __name__ == "__main__":
    unittest.main()
