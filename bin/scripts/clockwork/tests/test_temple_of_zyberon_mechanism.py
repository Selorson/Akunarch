"""Kiểm định đặc tả cơ cấu Đại Quần Thể Đền Ngũ Giác Zyberon (A1 `temple-of-zyberon.mechanism.json`)."""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mechanism import idle_seam_errors, load_mechanism, motion_value, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\temple-of-zyberon\clockwork\temple-of-zyberon.mechanism.json")


class TempleOfZyberonMechanismTest(unittest.TestCase):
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

    def test_seal_stone_lead_screw_lifts_600mm_on_30_40(self):
        ls = self.m.elements["ls_seal"]
        self.assertEqual(ls.kind, "lead_screw")
        self.assertAlmostEqual(ls.pitch_mm, 90.0)   # v3: g_vs2 120T ↔ g_ls 36T, 6,667 vòng × 90 = 600 mm
        self.assertAlmostEqual(ls.lift_mm, 600.0)
        mo = self.motion("seal_stone")
        at = lambda b: motion_value(self.m, mo, solve_kinematics(self.m, b))  # noqa: E731
        self.assertAlmostEqual(at(0), 0.0, places=5)
        self.assertAlmostEqual(at(30), 0.0, places=5)
        self.assertGreater(at(35), 250.0)
        self.assertAlmostEqual(at(40), 600.0, places=5)
        self.assertAlmostEqual(at(48), 600.0, places=5)

    def test_nine_courtyard_gears_staggered_windows(self):
        for idx in range(1, 10):
            gid = f"g_c{idx}"
            self.assertIn(gid, self.m.gears)
            self.assertEqual(self.m.gears[gid].module, 60.0)
            self.assertIn(self.m.gears[gid].teeth, (64, 56, 48))
        k = lambda b, g: abs(solve_kinematics(self.m, b)[g])  # noqa: E731
        # Chain 1: 10-30, Chain 2: 12-32, Chain 3: 14-34
        self.assertAlmostEqual(k(10, "g_c1"), 0.0, places=6)
        self.assertGreater(k(11, "g_c1"), 0.0)
        self.assertAlmostEqual(k(11, "g_c4"), 0.0, places=6)
        self.assertGreater(k(13, "g_c4"), 0.0)
        self.assertAlmostEqual(k(13, "g_c7"), 0.0, places=6)
        self.assertGreater(k(15, "g_c7"), 0.0)
        for idx in range(1, 10):
            self.assertAlmostEqual(k(34, f"g_c{idx}"), k(48, f"g_c{idx}"), places=6)

    def test_crown_ring_output(self):
        # v3 (2026-11-16): vành răng 180T m60 thay lan can T3 quanh đền cũ; vòm đền cũ đóng kín nên bỏ g_dome1/2
        ring = self.m.gears["g_ring"]
        self.assertEqual((ring.module, ring.teeth, ring.style), (60.0, 180, "ring"))
        for gone in ("g_dome1", "g_dome2", "g_tr0b"):
            self.assertNotIn(gone, self.m.gears)
        out_gears = {e.gear for e in self.m.elements.values() if e.kind == "output"}
        for req in ("g_ring",
                    "g_c1", "g_c2", "g_c3", "g_c4", "g_c5", "g_c6", "g_c7", "g_c8", "g_c9",
                    "g_w1a", "g_w1b", "g_w1c", "g_w2a", "g_w2b", "g_w2c"):
            self.assertIn(req, out_gears)
        k = lambda b: solve_kinematics(self.m, b)["g_ring"]  # noqa: E731
        self.assertAlmostEqual(k(4), 0.0, places=6)
        self.assertAlmostEqual(k(44), 25.6, places=4)
        self.assertAlmostEqual(k(48), 25.6, places=4)

    def test_no_ignite_step(self):
        # Anh bỏ hết mọi lư 2026-11-16
        self.assertNotIn("step_ignite", {s.id for s in self.m.steps})

    def test_gear_budget(self):
        self.assertLessEqual(len(self.m.gears), 60)


if __name__ == "__main__":
    unittest.main()
