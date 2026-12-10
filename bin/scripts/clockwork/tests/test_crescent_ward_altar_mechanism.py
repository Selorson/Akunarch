"""Kiểm định đặc tả cơ cấu thẩm mỹ Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới
(A4 Chế độ C `v4` — theo 4 hạng mục tinh chỉnh của tác giả trên `crescent-ward-altar.mechanism.json`)."""

import json
import math
import unittest
from pathlib import Path

SPEC = Path(r"E:\Akunarch\projects\crescent-ward-altar\clockwork\crescent-ward-altar.mechanism.json")


class CrescentWardAltarMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw["gears"]}
        cls.spinners = {s["part"]: s for s in cls.raw["spinners"]}
        cls.escalators = {e["id"]: e for e in cls.raw["escalators"]}
        cls.osc = {o["part"]: o for o in cls.raw["oscillations"]}

    def test_horological_idle_mode_and_timing(self):
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "crescent-ward-altar")
        self.assertIn(self.raw.get("idle_duration_sec"), (4.0, 8.0))
        self.assertEqual(self.raw.get("fps"), 24)

    def test_four_gear_zones_populated(self):
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g["zone"], []).append(g)
        self.assertEqual(len(by_zone.get("altar_planetary", [])), 4, "Đài 4 tầng phải có đủ 4 vành bánh răng hành tinh đồng vàng lớn")
        self.assertGreaterEqual(len(by_zone.get("underwater_bay", [])), 10, "Lòng Hồ Bán Nguyệt cần dàn >= 10 bánh răng lớn lộ rõ dưới mặt kính")
        self.assertGreaterEqual(len(by_zone.get("chassis_colonnade", [])), 14, "Hộp bệ hành lang cột đồng cần >= 14 bánh răng trụ & khoang máy")
        self.assertGreaterEqual(len(by_zone.get("superstructure_mech", [])), 5, "Thang cuốn & Cầu vòm cần đủ bánh răng truyền động")

    def test_all_gears_rotate_seamlessly_with_integer_turns(self):
        for gid, g in self.gears.items():
            turns = g["turns_per_idle"]
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khít vòng lặp idle")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng yên trong vòng lặp idle")
            self.assertGreaterEqual(g["teeth"], 18)
            self.assertGreater(g["module"], 20.0)

    def test_planetary_rings_and_adjacent_gears_counter_rotate(self):
        pairs = [
            ("g_plan_ring_0", "g_plan_ring_1"),
            ("g_plan_ring_1", "g_plan_ring_2"),
            ("g_plan_ring_2", "g_plan_ring_3"),
            ("g_uw_front_L", "g_uw_front_R"),
            ("g_uw_front_L", "g_uw_front_L_sub"),
            ("g_uw_front_R", "g_uw_front_R_sub"),
            ("g_uw_west_S", "g_uw_west_M"),
            ("g_uw_west_M", "g_uw_nw_falls"),
            ("g_uw_east_S", "g_uw_east_N"),
            ("g_bay_L1_top", "g_bay_L1_bot"),
            ("g_bay_L2_top", "g_bay_L2_bot"),
            ("g_bay_R1_top", "g_bay_R1_bot"),
            ("g_bay_R2_top", "g_bay_R2_bot"),
        ]
        for a, b in pairs:
            self.assertLess(
                self.gears[a]["turns_per_idle"] * self.gears[b]["turns_per_idle"],
                0,
                f"Cặp bánh/vành hành tinh {a} – {b} phải quay ngược chiều tự nhiên",
            )

    def test_four_altar_tiers_four_curved_auger_horns_and_escalators(self):
        for tier_idx in range(4):
            nm = f"CW_altar_tier_{tier_idx}"
            self.assertIn(nm, self.spinners, f"Thiếu tầng đài xoay {nm}")
            sp = self.spinners[nm]
            active = (sp.get("turns_per_idle", 0) != 0) or (abs(sp.get("osc_deg", 0.0)) >= 2.0)
            self.assertTrue(active, f"{nm} không chuyển động")

        # Khóa cứng Điểm (3): Cấm trụ thẳng cũ CW_seal_auger_*, cả 4 hướng N, S, W, E đều là Sừng Mũi Khoan Cong 5 đốt xoay!
        for old_straight in ("CW_seal_auger_N", "CW_seal_auger_S", "CW_seal_auger_W", "CW_seal_auger_E"):
            self.assertNotIn(old_straight, self.spinners, f"Còn sót trục thẳng cũ {old_straight}")
        for hk in ("N", "S", "W", "E"):
            for si in range(5):
                sec_nm = f"CW_horn_{hk}_sec_{si}"
                self.assertIn(sec_nm, self.spinners, f"Thiếu đốt mũi khoan cong {sec_nm}")
                self.assertNotEqual(self.spinners[sec_nm]["turns_per_idle"], 0)
            # Hai đốt kế tiếp trên cùng một Sừng Mũi Khoan Cong xoay ngược chiều nhau tạo hiệu ứng mũi khoan đa tầng sống động
            self.assertLess(
                self.spinners[f"CW_horn_{hk}_sec_0"]["turns_per_idle"] * self.spinners[f"CW_horn_{hk}_sec_1"]["turns_per_idle"],
                0,
            )

        # Khóa cứng Điểm (1): Đủ 4 tuyến Thang Cuốn Cơ Khí Vòm Cao đi lên mượt mà!
        for esc_id in ("radial_sw", "radial_nw", "radial_se", "dock_sw"):
            self.assertIn(esc_id, self.escalators, f"Thiếu tuyến thang cuốn {esc_id}")
            self.assertGreaterEqual(self.escalators[esc_id]["n_treads"], 10)
            self.assertGreaterEqual(self.escalators[esc_id]["steps_per_idle"], 2)

    def test_waves_pendulum_and_boat_seamless_periodic(self):
        for part in ("CW_pendulum", "CW_wave_band_0", "CW_wave_band_1", "CW_wave_band_2", "CW_pavilion_boat"):
            self.assertIn(part, self.osc, f"Thiếu chuyển động tuần hoàn cho {part}")
            cyc = self.osc[part]["cycles_per_idle"]
            self.assertIsInstance(cyc, int)
            self.assertGreaterEqual(cyc, 1)
        w0, w1 = self.osc["CW_wave_band_0"], self.osc["CW_wave_band_1"]
        self.assertNotAlmostEqual(
            w0["amp_deg"] * math.cos(w0["phase_rad"]),
            w1["amp_deg"] * math.cos(w1["phase_rad"]),
            places=3,
        )


if __name__ == "__main__":
    unittest.main()
