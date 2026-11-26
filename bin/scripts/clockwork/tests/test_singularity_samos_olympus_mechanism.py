"""Unit test động học cho đặc tả cơ cấu `singularity-samos-olympus.mechanism.json` (Wave 3 — E5):
- Khối tim H chuẩn P0 (`pendulum` 8° -> `g_esc` 20T -> `g_e2` 40T -> `g_t1` 20T -> `g_t1b` 16T `[clutch 0, 48]`)
- `validate == []` & `idle_seam_errors == []`
- 3 trục vít me `ls_ex1..ls_ex3` nâng giàn cắt kéo Exedra đúng `2000 mm` (`2 m`) trong nhịp `4–16`
- 4 bánh xe nước `g_ww1..g_ww4` 60T khai báo `outputs` (`[6, 44]`)
- 3 bánh trán tường `g_ped1..g_ped3` (`36T/24T/36T`, `[10, 42]`) & bánh thang phải `g_st1, g_st2` (`30T`, `[8, 40]`)
- Mái chèo thuyền Trireme chuyển động theo `motions` với `by == "pendulum"` (`±12°`)
"""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mechanism import idle_seam_errors, load_mechanism, motion_value, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.mechanism.json")


class SingularitySamosOlympusMechanismSpecTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mech = load_mechanism(SPEC)
        cls.raw = __import__("json").loads(SPEC.read_text(encoding="utf-8"))

    def test_validate_zero_errors(self):
        self.assertEqual(validate(self.mech), [])

    def test_idle_seam_zero_errors(self):
        self.assertEqual(idle_seam_errors(self.mech), [])

    def test_heart_core_matches_p0(self):
        self.assertEqual(self.mech.amplitude_deg, 8.0)
        self.assertEqual(self.mech.escape_gear, "g_esc")
        self.assertEqual(self.mech.gears["g_esc"].teeth, 20)
        self.assertEqual(self.mech.gears["g_e2"].teeth, 40)
        self.assertEqual(self.mech.gears["g_t1"].teeth, 20)
        self.assertEqual(self.mech.gears["g_t1b"].teeth, 16)
        self.assertEqual(self.mech.gears["g_t1b"].clutch, (0.0, 48.0))

    def test_exedra_three_leadscrews_lift_2000mm_on_4_16(self):
        k4 = solve_kinematics(self.mech, 4.0)
        k10 = solve_kinematics(self.mech, 10.0)
        k16 = solve_kinematics(self.mech, 16.0)
        k48 = solve_kinematics(self.mech, 48.0)
        for ls_id in ("ls_ex1", "ls_ex2", "ls_ex3"):
            self.assertAlmostEqual(k4[ls_id], 0.0, places=4)
            self.assertAlmostEqual(abs(k10[ls_id]), 1000.0, places=3)
            self.assertAlmostEqual(abs(k16[ls_id]), 2000.0, places=3)
            self.assertAlmostEqual(abs(k48[ls_id]), 2000.0, places=3)

    def test_four_waterwheels_declared_as_outputs(self):
        outs = {o["gear"]: o["drives"] for o in self.raw["outputs"]}
        for i in range(1, 5):
            gid = f"g_ww{i}"
            self.assertIn(gid, outs)
            self.assertEqual(self.mech.gears[gid].teeth, 60)
            k6 = solve_kinematics(self.mech, 6.0)[gid]
            k44 = solve_kinematics(self.mech, 44.0)[gid]
            self.assertAlmostEqual(k6, 0.0, places=4)
            self.assertGreater(abs(k44), 360.0)

    def test_pediment_and_stair_outputs(self):
        outs = {o["gear"] for o in self.raw["outputs"]}
        for gid in ("g_ped1", "g_ped2", "g_ped3", "g_st1", "g_st2"):
            self.assertIn(gid, outs)
        self.assertEqual(self.mech.gears["g_ped1"].teeth, 36)
        self.assertEqual(self.mech.gears["g_ped2"].teeth, 24)
        self.assertEqual(self.mech.gears["g_ped3"].teeth, 36)
        self.assertEqual(self.mech.gears["g_st1"].teeth, 30)
        self.assertEqual(self.mech.gears["g_st2"].teeth, 30)

    def test_trireme_oars_driven_by_pendulum(self):
        motions = {m["part"]: m for m in self.raw["motions"]}
        for oar_part, expected_sign in (("trireme_oars_port", 1.0), ("trireme_oars_starboard", -1.0)):
            self.assertIn(oar_part, motions)
            mo = motions[oar_part]
            self.assertEqual(mo["by"], "pendulum")
            k_peak = solve_kinematics(self.mech, 0.5)
            val = motion_value(self.mech, mo, k_peak)
            self.assertAlmostEqual(val, expected_sign * 12.0, places=4)


if __name__ == "__main__":
    unittest.main()
