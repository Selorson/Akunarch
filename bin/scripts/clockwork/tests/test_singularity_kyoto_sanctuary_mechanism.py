"""Kiểm định đặc tả cơ cấu Đền Thần Đạo Ngoại Ô Kyoto (Wave 2 — E3 `singularity-kyoto-sanctuary.mechanism.json`)."""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mechanism import idle_seam_errors, load_mechanism, motion_value, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\singularity-kyoto-sanctuary\clockwork\singularity-kyoto-sanctuary.mechanism.json")


class SingularityKyotoSanctuaryMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_mechanism(SPEC)
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))

    def motion(self, part: str) -> dict:
        return next(mo for mo in self.raw["motions"] if mo["part"] == part)

    def test_valid_no_decorative_gear(self):
        self.assertEqual(validate(self.m), [])

    def test_timeline_48_beats(self):
        self.assertEqual(self.m.beats_total, 48)

    def test_idle_loop_seamless(self):
        self.assertEqual(idle_seam_errors(self.m), [])

    def test_heart_h_standard(self):
        self.assertEqual(self.m.escape_gear, "g_esc")
        self.assertAlmostEqual(self.m.amplitude_deg, 8.0)
        self.assertEqual(self.m.gears["g_esc"].teeth, 20)
        self.assertEqual(self.m.gears["g_e2"].teeth, 40)
        self.assertEqual(self.m.gears["g_t1"].teeth, 20)
        self.assertEqual(self.m.gears["g_t1b"].teeth, 16)
        self.assertEqual(self.m.gears["g_t1b"].clutch, (0.0, 48.0))
        a, b = solve_kinematics(self.m, 48), solve_kinematics(self.m, 56)
        moving = {g for g in self.m.gears if abs(b[g] - a[g]) > 1e-9}
        self.assertEqual(moving, {"g_esc", "g_e2", "g_t1"})

    def test_three_gear_clusters_and_windows(self):
        # Cụm trái 72T-40T-56T (4-40), 2 hoa thị bái điện 30T (10-42), cụm phải 48T-32T-40T-24T (8-44)
        self.assertEqual([self.m.gears[g].teeth for g in ("g_l1", "g_l2", "g_l3")], [72, 40, 56])
        self.assertEqual([self.m.gears[g].teeth for g in ("g_h1", "g_h2")], [30, 30])
        self.assertEqual([self.m.gears[g].teeth for g in ("g_r1", "g_r2", "g_r3", "g_r4")], [48, 32, 40, 24])
        out_gears = {e.gear for e in self.m.elements.values() if e.kind == "output"}
        for req in ("g_l1", "g_l2", "g_l3", "g_h1", "g_h2", "g_r1", "g_r2", "g_r3", "g_r4"):
            self.assertIn(req, out_gears)

    def test_waves_and_boat_driven_by_pendulum(self):
        # 3 lớp sóng đồng dịch ngang ±400 mm (±0,4 m) xen kẽ dấu, thuyền nhún ±200 mm (±0,2 m) theo con lắc
        k_peak = solve_kinematics(self.m, 0.5)   # sin(0.5*pi) = +1 -> pendulum = +8°
        w0 = motion_value(self.m, self.motion("wave_layer_0"), k_peak)
        w1 = motion_value(self.m, self.motion("wave_layer_1"), k_peak)
        w2 = motion_value(self.m, self.motion("wave_layer_2"), k_peak)
        boat = motion_value(self.m, self.motion("wooden_boat"), k_peak)
        self.assertAlmostEqual(w0, 400.0, places=5)
        self.assertAlmostEqual(w1, -400.0, places=5)
        self.assertAlmostEqual(w2, 400.0, places=5)
        self.assertAlmostEqual(boat, 200.0, places=5)

    def test_gear_budget(self):
        self.assertLessEqual(len(self.m.gears), 60)


if __name__ == "__main__":
    unittest.main()
