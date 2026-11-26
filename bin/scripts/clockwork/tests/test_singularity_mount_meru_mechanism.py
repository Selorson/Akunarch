"""Kiểm định đặc tả cơ khí Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà (E4-B).

Chạy: python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_singularity_mount_meru_mechanism.py"
"""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from mechanism import idle_seam_errors, load_mechanism, motion_value, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\singularity-mount-meru\clockwork\singularity-mount-meru.mechanism.json")


class SingularityMountMeruMechanismTest(unittest.TestCase):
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
        self.assertEqual(self.m.gears["g_main"].teeth, 32)

    def test_all_wave3_e4b_branches_present(self):
        # Đủ toàn bộ bánh răng chủ đạo theo wave3_design.md mục E4-B.5
        self.assertEqual(self.m.gears["g_dial"].teeth, 40)
        self.assertEqual(self.m.gears["g_fw"].teeth, 20)
        self.assertEqual(self.m.gears["g_fly"].teeth, 80)
        self.assertEqual(self.m.gears["g_sl1"].teeth, 72)
        self.assertEqual(self.m.gears["g_sl2"].teeth, 60)
        self.assertEqual(self.m.gears["g_sr1"].teeth, 72)
        self.assertEqual(self.m.gears["g_sr2"].teeth, 60)
        self.assertEqual(self.m.gears["g_lf"].teeth, 20)
        self.assertEqual(self.m.gears["g_sh"].teeth, 24)
        self.assertEqual(self.m.gears["g_tt"].teeth, 72)
        self.assertEqual(self.m.gears["g_sp1"].teeth, 64)
        self.assertEqual(self.m.gears["g_sp2"].teeth, 48)

    def test_scissor_lift_lead_screw_lifts_4000mm_in_beats_6_to_22(self):
        self.assertIn("ls_lift", self.m.elements)
        ls = self.m.elements["ls_lift"]
        self.assertEqual(ls.kind, "lead_screw")
        self.assertEqual(ls.lift_mm, 4000.0)

        # Trước nhịp 6 đứng yên ở 0 mm; nhịp 6–22 nâng đều lên đúng +4000 mm; sau nhịp 22 giữ nguyên +4000 mm
        self.assertAlmostEqual(solve_kinematics(self.m, 0.0)["ls_lift"], 0.0, places=4)
        self.assertAlmostEqual(solve_kinematics(self.m, 6.0)["ls_lift"], 0.0, places=4)
        self.assertAlmostEqual(solve_kinematics(self.m, 14.0)["ls_lift"], 2000.0, places=4)
        self.assertAlmostEqual(solve_kinematics(self.m, 22.0)["ls_lift"], 4000.0, places=4)
        self.assertAlmostEqual(solve_kinematics(self.m, 48.0)["ls_lift"], 4000.0, places=4)
        self.assertAlmostEqual(solve_kinematics(self.m, 56.0)["ls_lift"], 4000.0, places=4)

        mo_lift = next(m for m in self.raw["motions"] if m["part"] == "left_temple_lift")
        self.assertAlmostEqual(motion_value(self.m, mo_lift, solve_kinematics(self.m, 22.0)), 4000.0, places=4)

    def test_turntable_and_dial_stop_cleanly_before_beat_48(self):
        # Miếu thấp xoay đúng -360° trong nhịp [10, 44] rồi dừng phẳng
        self.assertAlmostEqual(solve_kinematics(self.m, 10.0)["g_tt"], 0.0, places=4)
        self.assertAlmostEqual(solve_kinematics(self.m, 44.0)["g_tt"], -360.0, places=4)
        self.assertAlmostEqual(solve_kinematics(self.m, 48.0)["g_tt"], -360.0, places=4)

        # Kim tủ kính chạm mốc 0° tại nhịp 46 rồi dừng
        mo_dial = next(m for m in self.raw["motions"] if m["part"] == "dial_pointer")
        self.assertAlmostEqual(motion_value(self.m, mo_dial, solve_kinematics(self.m, 46.0)), 0.0, places=4)
        self.assertAlmostEqual(motion_value(self.m, mo_dial, solve_kinematics(self.m, 48.0)), 0.0, places=4)

    def test_only_heart_beats_in_idle(self):
        a, b = solve_kinematics(self.m, 48), solve_kinematics(self.m, 56)
        moving = {g for g in self.m.gears if abs(b[g] - a[g]) > 1e-9}
        self.assertEqual(moving, {"g_esc", "g_e2", "g_t1"})


if __name__ == "__main__":
    unittest.main()
