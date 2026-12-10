"""Kiểm định đặc tả cơ cấu thẩm mỹ Đền Thần Đạo Ngoại Ô Kyoto (E3 Chế độ C — `singularity-kyoto-sanctuary.mechanism.json`)."""

import json
import math
import unittest
from pathlib import Path

SPEC = Path(r"E:\Akunarch\projects\singularity-kyoto-sanctuary\clockwork\singularity-kyoto-sanctuary.mechanism.json")


class SingularityKyotoSanctuaryMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw["gears"]}
        cls.osc = {o["part"]: o for o in cls.raw["oscillations"]}

    def test_horological_idle_mode_and_timing(self):
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "singularity-kyoto-sanctuary")
        self.assertIn(self.raw.get("idle_duration_sec"), (4.0, 8.0))
        self.assertEqual(self.raw.get("fps"), 24)

    def test_three_gear_zones_populated(self):
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g["zone"], []).append(g)
        self.assertGreaterEqual(len(by_zone.get("left_bay", [])), 6, "Khoang trái thiếu cụm bánh răng lớn-nhỏ")
        self.assertGreaterEqual(len(by_zone.get("haiden", [])), 2, "Mặt tiền Bái điện phải có ít nhất 2 bánh răng hoa thị lớn")
        self.assertGreaterEqual(len(by_zone.get("right_bay", [])), 7, "Khoang phải dưới Cây Phong & Chozuya cần dàn bánh răng nhiều tầng")
        self.assertGreaterEqual(len(by_zone.get("pagoda", [])), 5, "Bảo tháp 5 tầng phải có đủ 5 tầng bánh răng hành tinh")
        self.assertGreaterEqual(len(by_zone.get("roof_mech", [])), 6, "Hệ mái Bái điện, Lầu chuông & Chozuya cần cụm bánh răng cơ khí")

    def test_all_gears_rotate_seamlessly_with_integer_turns(self):
        for gid, g in self.gears.items():
            turns = g["turns_per_idle"]
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khít vòng lặp idle")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng yên trong vòng lặp idle")
            self.assertGreaterEqual(g["teeth"], 18)
            self.assertGreater(g["module"], 20.0)

    def test_paired_adjacent_gears_counter_rotate(self):
        pairs = [
            ("g_left_big_back", "g_left_big_front"),
            ("g_left_right_high", "g_left_right_low"),
            ("g_haiden_front", "g_haiden_inner"),
            ("g_right_front_upper", "g_right_front_lower"),
            ("g_right_mid_pinion_a", "g_right_mid_pinion_b"),
            ("g_right_deep_idler", "g_right_center_giant"),
            ("g_right_rear_lower", "g_right_rear_upper"),
            ("g_right_ext_lower", "g_right_ext_upper"),
            ("g_pagoda_tier_0", "g_pagoda_tier_1"),
            ("g_pagoda_tier_1", "g_pagoda_tier_2"),
            ("g_pagoda_tier_2", "g_pagoda_tier_3"),
            ("g_pagoda_tier_3", "g_pagoda_tier_4"),
            ("g_haiden_ridge_center", "g_haiden_ridge_fore"),
            ("g_haiden_ridge_center", "g_haiden_ridge_aft"),
        ]
        for a, b in pairs:
            self.assertLess(
                self.gears[a]["turns_per_idle"] * self.gears[b]["turns_per_idle"],
                0,
                f"Cặp bánh cạnh nhau {a} – {b} phải quay ngược chiều tự nhiên",
            )

    def test_pendulum_waves_and_boat_seamless_periodic(self):
        for part in ("CW_pendulum", "CW_wave_layer_0", "CW_wave_layer_1", "CW_wave_layer_2", "KY_wooden_boat"):
            self.assertIn(part, self.osc, f"Thiếu chuyển động cho {part}")
            cyc = self.osc[part]["cycles_per_idle"]
            self.assertIsInstance(cyc, int)
            self.assertGreaterEqual(cyc, 1)
        # Lớp sóng 0 và lớp sóng 1 trượt xen kẽ ngược hướng hoặc lệch pha
        w0 = self.osc["CW_wave_layer_0"]
        w1 = self.osc["CW_wave_layer_1"]
        self.assertNotAlmostEqual(
            w0["amp_y_m"] * math.cos(w0["phase_rad"]),
            w1["amp_y_m"] * math.cos(w1["phase_rad"]),
            places=3,
        )

    def test_gear_budget(self):
        self.assertLessEqual(len(self.gears), 60)


if __name__ == "__main__":
    unittest.main()
