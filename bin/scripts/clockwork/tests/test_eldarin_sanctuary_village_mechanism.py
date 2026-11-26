"""Unit test cho đặc tả cơ khí Cao Nguyên Ánh Sáng & Thánh Thôn Cổ Thụ Eldarin (A2 `eldarin-sanctuary-village`).

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_eldarin_sanctuary_village_mechanism.py" -v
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
    r"E:\Akunarch\projects\eldarin-sanctuary-village\clockwork\eldarin-sanctuary-village.mechanism.json"
)


class TestEldarinSanctuaryVillageMechanism(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.m = load_mechanism(MECH_PATH)
        cls.raw = json.loads(MECH_PATH.read_text(encoding="utf-8"))

    def test_validate_clean(self) -> None:
        self.assertEqual(validate(self.m), [])

    def test_idle_seam_clean(self) -> None:
        self.assertEqual(idle_seam_errors(self.m), [])

    def test_timeline_and_standard_heart(self) -> None:
        self.assertEqual(self.m.beats_total, 48)
        self.assertAlmostEqual(self.m.amplitude_deg, 8.0, places=3)
        self.assertEqual(self.m.escape_gear, "g_esc")
        self.assertEqual(self.m.gears["g_esc"].teeth, 20)
        self.assertEqual(self.m.gears["g_e2"].teeth, 40)
        self.assertEqual(self.m.gears["g_t1"].teeth, 20)
        self.assertEqual(self.m.gears["g_t1b"].teeth, 16)
        self.assertEqual(self.m.gears["g_t1b"].clutch, (0.0, 48.0))
        self.assertEqual(self.m.gears["g_main"].teeth, 40)

    def test_required_branches_and_outputs(self) -> None:
        out_gears = {e.gear for e in self.m.elements.values() if e.kind == "output"}
        # 12 bánh tán cổ thụ (4 bánh nhánh g_cr1..4 + 8 bánh tán con g_cs1..8)
        canopy_gears = {f"g_cr{i}" for i in range(1, 5)} | {f"g_cs{i}" for i in range(1, 9)}
        self.assertEqual(len(canopy_gears), 12)
        self.assertTrue(canopy_gears.issubset(out_gears), f"Thiếu bánh tán trong outputs: {canopy_gears - out_gears}")

        # 12 bánh răng bậc cầu thang (g_st1..g_st12)
        stair_gears = {f"g_st{i}" for i in range(1, 13)}
        self.assertEqual(len(stair_gears), 12)
        self.assertTrue(stair_gears.issubset(out_gears), f"Thiếu bánh bậc thang trong outputs: {stair_gears - out_gears}")

        # 3 rulô guồng ngang chân thác lớn + 2 bánh đứng sau thác nhỏ
        waterfall_gears = {"g_wh1", "g_wh2", "g_wh3", "g_bw1", "g_bw2"}
        self.assertTrue(waterfall_gears.issubset(out_gears), f"Thiếu bánh thác nước trong outputs: {waterfall_gears - out_gears}")

        # Vành trống 2 tầng (140T) + Vành răng mép bệ thép chữ D (300T)
        self.assertIn("g_drum_ring", out_gears)
        self.assertIn("g_rim_ring", out_gears)
        self.assertEqual(self.m.gears["g_drum_ring"].teeth, 140)
        self.assertEqual(self.m.gears["g_rim_ring"].teeth, 300)
        self.assertEqual(self.m.gears["g_drum_ring"].style, "ring")
        self.assertEqual(self.m.gears["g_rim_ring"].style, "ring")

        # Trống cam gõ chuông cổng vòm ở nhịp 40, 42, 44
        self.assertIn("cd_bell", self.m.elements)
        self.assertEqual(self.m.elements["cd_bell"].kind, "cam_drum")
        self.assertEqual(self.m.elements["cd_bell"].pins_beats, [40.0, 42.0, 44.0])

    def test_idle_only_heart_moves(self) -> None:
        a48 = solve_kinematics(self.m, 48.0)
        a52 = solve_kinematics(self.m, 52.0)
        a56 = solve_kinematics(self.m, 56.0)
        moving_idle = {
            gid for gid in self.m.gears if abs(a52[gid] - a48[gid]) > 1e-6 or abs(a56[gid] - a48[gid]) > 1e-6
        }
        self.assertEqual(moving_idle, {"g_esc", "g_e2", "g_t1"})

    def test_all_gears_move_and_bell_strikes(self) -> None:
        k0 = solve_kinematics(self.m, 0.0)
        k48 = solve_kinematics(self.m, 48.0)
        for gid in self.m.gears:
            self.assertGreater(abs(k48[gid] - k0[gid]), 1.0, f"{gid} không quay trong suốt 48 nhịp")
        # Búa chuông phải nhấc trước nhịp 40, 42, 44 và rơi về 0 đúng nhịp gõ
        hm_mo = next(mo for mo in self.raw["motions"] if mo["part"] == "hammer")
        for beat_pin in (40.0, 42.0, 44.0):
            lift_before = motion_value(self.m, hm_mo, solve_kinematics(self.m, beat_pin - 0.1))
            at_pin = motion_value(self.m, hm_mo, solve_kinematics(self.m, beat_pin))
            self.assertGreater(abs(lift_before), 5.0)
            self.assertAlmostEqual(at_pin, 0.0, places=5)


if __name__ == "__main__":
    unittest.main()
