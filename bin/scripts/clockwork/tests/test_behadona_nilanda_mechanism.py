"""Kiểm định đặc tả cơ khí Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda (A3).

Chạy: python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_behadona_nilanda_mechanism.py"
"""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from mechanism import idle_seam_errors, load_mechanism, motion_value, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\behadona-nilanda\clockwork\behadona-nilanda.mechanism.json")


class BehadonaNilandaMechanismTest(unittest.TestCase):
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

    def test_outputs_match_design(self):
        out_gears = {e.gear for e in self.m.elements.values() if e.kind == "output"}
        want_outputs = {
            "g_win1", "g_win2", "g_win3", "g_win4",
            "g_win5", "g_win6", "g_win7", "g_win8",
            "g_br1", "g_br2", "g_br3",
            "g_head", "g_pond",
        }
        self.assertEqual(out_gears, want_outputs)
        self.assertEqual(self.m.gears["g_head"].teeth, 72)
        self.assertEqual(self.m.gears["g_pond"].teeth, 40)
        self.assertEqual(self.m.gears["g_br1"].teeth, 30)
        self.assertEqual(self.m.gears["g_br2"].teeth, 24)
        self.assertEqual(self.m.gears["g_br3"].teeth, 18)

    def test_boat_rack_travel_and_dock_stop(self):
        self.assertIn("r_boat", self.m.racks)
        rk = self.m.racks["r_boat"]
        self.assertEqual(rk.drives, "dragon_boat")
        self.assertAlmostEqual(rk.travel_mm, 12000.0, places=2)

        mo = next(m for m in self.raw["motions"] if m["part"] == "dragon_boat")
        at = lambda b: motion_value(self.m, mo, solve_kinematics(self.m, b))  # noqa: E731
        self.assertAlmostEqual(at(0), 0.0, places=3)
        self.assertAlmostEqual(at(8), 0.0, places=3)
        self.assertGreater(at(24), 5000.0)
        self.assertAlmostEqual(at(40), 12000.0, places=2)
        self.assertAlmostEqual(at(46), 12000.0, places=2)
        self.assertAlmostEqual(at(48), 12000.0, places=2)
        self.assertAlmostEqual(at(56), 12000.0, places=2)

    def test_only_heart_beats_in_idle(self):
        a, b = solve_kinematics(self.m, 48), solve_kinematics(self.m, 56)
        moving = {g for g in self.m.gears if abs(b[g] - a[g]) > 1e-9}
        self.assertEqual(moving, {"g_esc", "g_e2", "g_t1"})


if __name__ == "__main__":
    unittest.main()
