"""Unit test cho đặc tả cơ khí Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan`).

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_singularity_ganges_kalyan_mechanism.py" -v
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mechanism import (  # noqa: E402
    idle_seam_errors,
    load_mechanism,
    motion_value,
    solve_kinematics,
    validate,
)

MECH_PATH = Path(
    r"E:\Akunarch\projects\singularity-ganges-kalyan\clockwork\singularity-ganges-kalyan.mechanism.json"
)


class TestSingularityGangesKalyanMechanism(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.m = load_mechanism(MECH_PATH)
        cls.raw = json.loads(MECH_PATH.read_text(encoding="utf-8"))

    def test_validate_clean(self) -> None:
        self.assertEqual(validate(self.m), [])

    def test_idle_seam_clean(self) -> None:
        self.assertEqual(idle_seam_errors(self.m), [])

    def test_timeline_and_heart(self) -> None:
        self.assertEqual(self.m.beats_total, 48)
        self.assertAlmostEqual(self.m.amplitude_deg, 8.0, places=3)
        self.assertEqual(self.m.escape_gear, "g_esc")
        self.assertEqual(self.m.gears["g_esc"].teeth, 20)
        self.assertEqual(self.m.gears["g_e2"].teeth, 40)
        self.assertEqual(self.m.gears["g_t1"].teeth, 20)
        self.assertEqual(self.m.gears["g_t1b"].teeth, 16)
        self.assertEqual(self.m.gears["g_t1b"].clutch, (0.0, 48.0))
        self.assertEqual(self.m.gears["g_main"].teeth, 32)

    def test_left_and_right_bay_trains_and_crucible_stack(self) -> None:
        out_gears = {e.gear for e in self.m.elements.values() if e.kind == "output"}
        # Khoang trái 3 bánh: g_k1 60T, g_k2 44T, g_k3 52T
        self.assertEqual(self.m.gears["g_k1"].teeth, 60)
        self.assertEqual(self.m.gears["g_k2"].teeth, 44)
        self.assertEqual(self.m.gears["g_k3"].teeth, 52)
        self.assertTrue({"g_k1", "g_k2", "g_k3"}.issubset(out_gears))

        # Khoang phải 4 bánh: g_p1 56T, g_p2 36T, g_p3 48T, g_p4 30T
        self.assertEqual(self.m.gears["g_p1"].teeth, 56)
        self.assertEqual(self.m.gears["g_p2"].teeth, 36)
        self.assertEqual(self.m.gears["g_p3"].teeth, 48)
        self.assertEqual(self.m.gears["g_p4"].teeth, 30)
        self.assertTrue({"g_p1", "g_p2", "g_p3", "g_p4"}.issubset(out_gears))

        # Chồng nồi nấu kim loại quay trong lò từ nhịp 10 đến 44
        self.assertIn("g_pot", out_gears)
        k8 = solve_kinematics(self.m, 8.0)["g_pot"]
        k44 = solve_kinematics(self.m, 44.0)["g_pot"]
        k48 = solve_kinematics(self.m, 48.0)["g_pot"]
        self.assertAlmostEqual(k8, 0.0, places=5)
        self.assertGreater(abs(k44), 30.0)
        self.assertAlmostEqual(k44, k48, places=5)

    def test_twelve_hammer_strikes_beats_18_to_40(self) -> None:
        self.assertIn("cd_hammer", self.m.elements)
        cd = self.m.elements["cd_hammer"]
        self.assertEqual(cd.kind, "cam_drum")
        want_pins = [float(b) for b in range(18, 42, 2)]
        self.assertEqual(len(want_pins), 12)
        self.assertEqual(cd.pins_beats, want_pins)

        hm_mo = next(mo for mo in self.raw["motions"] if mo["part"] == "trip_hammer")
        for p in want_pins:
            before = motion_value(self.m, hm_mo, solve_kinematics(self.m, p - 0.06))
            at_strike = motion_value(self.m, hm_mo, solve_kinematics(self.m, p))
            self.assertGreater(abs(before), 15.0)
            self.assertAlmostEqual(at_strike, 0.0, places=5)

    def test_idle_only_heart_moves(self) -> None:
        a48 = solve_kinematics(self.m, 48.0)
        a52 = solve_kinematics(self.m, 52.0)
        a56 = solve_kinematics(self.m, 56.0)
        moving_idle = {
            gid for gid in self.m.gears if abs(a52[gid] - a48[gid]) > 1e-6 or abs(a56[gid] - a48[gid]) > 1e-6
        }
        self.assertEqual(moving_idle, {"g_esc", "g_e2", "g_t1"})


if __name__ == "__main__":
    unittest.main()
