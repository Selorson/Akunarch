"""Kiểm định đặc tả động học `singularity-grey-ash-buffer.mechanism.json` (Wave 4 — E8-A):
- Khối tim chuẩn P0 (`pendulum` 8° -> `g_esc` 20T -> `g_e2` 40T -> `g_t1` 20T -> `g_t1b` 16T `[0, 48]` -> `g_main` 32T)
- `validate(mech) == []` (0 bánh răng trang trí, 100% khoảng cách tâm & trục côn vuông góc chính xác)
- `idle_seam_errors(mech) == []` (khớp nối hoàn hảo sau 8 nhịp `idle`)
- 2 tua-bin gió (`g_tb1`, `g_tb2`) khai báo trong `outputs` (Ruling: tua-bin là đầu ra, không phải nguồn)
- Thanh răng `r_train` trên bánh `g_rk` (24T) đẩy `diesel_train` chạy đúng `12000.0 mm` (`12,0 m`) trong cửa sổ nhịp `10–34`
- Đủ các nhánh bánh răng mặt cắt trái (`g_L1`, `g_L2`), mặt cắt phải (`g_R1`, `g_R2`), mặt trước (`g_F1`, `g_F2`), chảo ra-đa (`g_dish` 120T) và tòa kính trái (`g_tw1`, `g_tw2`)
"""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mechanism import idle_seam_errors, load_mechanism, solve_kinematics, validate  # noqa: E402

SPEC = Path(r"E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer.mechanism.json")


class SingularityGreyAshBufferMechanismSpecTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.mech = load_mechanism(SPEC)

    def test_validate_zero_errors(self):
        self.assertEqual(validate(self.mech), [])

    def test_idle_seam_zero_errors(self):
        self.assertEqual(idle_seam_errors(self.mech), [])

    def test_heart_p0_core(self):
        self.assertEqual(self.mech.escape_gear, "g_esc")
        self.assertAlmostEqual(self.mech.amplitude_deg, 8.0)
        self.assertEqual(self.mech.gears["g_esc"].teeth, 20)
        self.assertEqual(self.mech.gears["g_e2"].teeth, 40)
        self.assertEqual(self.mech.gears["g_t1"].teeth, 20)
        self.assertEqual(self.mech.gears["g_t1b"].teeth, 16)
        self.assertEqual(self.mech.gears["g_t1b"].clutch, (0.0, 48.0))
        self.assertEqual(self.mech.gears["g_main"].teeth, 32)

    def test_turbines_declared_in_outputs(self):
        out_gears = {o["gear"] for o in self.raw.get("outputs", [])}
        self.assertIn("g_tb1", out_gears)
        self.assertIn("g_tb2", out_gears)
        k4 = solve_kinematics(self.mech, 4.0)
        k46 = solve_kinematics(self.mech, 46.0)
        self.assertAlmostEqual(k4["g_tb1"], 0.0, places=4)
        self.assertGreater(abs(k46["g_tb1"]), 1800.0, "Tua-bin phải quay nhanh nhiều vòng trong nhịp 4..46")
        self.assertAlmostEqual(abs(k46["g_tb1"]), abs(k46["g_tb2"]), places=4)

    def test_train_rack_travel_12000mm_on_beats_10_to_34(self):
        self.assertIn("r_train", self.mech.racks)
        rk = self.mech.racks["r_train"]
        self.assertEqual(rk.gear, "g_rk")
        self.assertEqual(rk.drives, "diesel_train")
        self.assertAlmostEqual(rk.travel_mm, 12000.0, places=3)
        self.assertEqual(self.mech.gears["g_rk"].teeth, 24)

        k10 = solve_kinematics(self.mech, 10.0)
        k22 = solve_kinematics(self.mech, 22.0)
        k34 = solve_kinematics(self.mech, 34.0)
        k48 = solve_kinematics(self.mech, 48.0)
        self.assertAlmostEqual(k10["r_train"], 0.0, places=3)
        self.assertAlmostEqual(k22["r_train"], 6000.0, places=2)
        self.assertAlmostEqual(k34["r_train"], 12000.0, places=2)
        self.assertAlmostEqual(k48["r_train"], 12000.0, places=2)

    def test_all_seven_branches_active(self):
        k48 = solve_kinematics(self.mech, 48.0)
        for gid in ("g_L1", "g_L2", "g_R1", "g_R2", "g_F1", "g_F2", "g_dish", "g_tw1", "g_tw2", "g_tb1", "g_tb2", "g_rk"):
            self.assertGreater(abs(k48[gid]), 20.0, f"Bánh răng {gid} không quay đủ hành trình")


if __name__ == "__main__":
    unittest.main()
