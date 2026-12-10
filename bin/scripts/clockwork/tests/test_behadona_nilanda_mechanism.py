"""Kiểm định đặc tả cơ cấu thẩm mỹ Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda
(A3 Chế độ C — `behadona-nilanda.mechanism.json`).

Chạy: py -3.13 -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_behadona_nilanda_mechanism.py"
"""

import json
import math
import unittest
from pathlib import Path

SPEC = Path(r"E:\Akunarch\projects\behadona-nilanda\clockwork\behadona-nilanda.mechanism.json")


class BehadonaNilandaMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw["gears"]}
        cls.osc = {o["part"]: o for o in cls.raw["oscillations"]}

    def test_horological_idle_mode_and_timing(self):
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "behadona-nilanda")
        self.assertIn(self.raw.get("idle_duration_sec"), (4.0, 8.0, 16.0, 20.0, 24.0))
        self.assertGreaterEqual(float(self.raw.get("idle_duration_sec", 0.0)), 16.0, "Chu kỳ idle cần đủ chậm rãi thư thái (>= 16s)")
        self.assertEqual(self.raw.get("fps"), 24)

    def test_six_gear_zones_populated(self):
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g["zone"], []).append(g)
        self.assertGreaterEqual(len(by_zone.get("river_drive", [])), 6, "Dòng Đại Giang thiếu cụm bánh răng truyền động & bánh nước")
        self.assertGreaterEqual(len(by_zone.get("arch_bridge", [])), 6, "Cầu Vòm thép-đồng cần bánh răng truyền động ở cả 2 bên hông vòm")
        self.assertGreaterEqual(len(by_zone.get("terrace_chassis", [])), 6, "Thềm hộp bệ thép thiếu cụm bánh răng hố đồng hồ & bánh thoát")
        self.assertGreaterEqual(len(by_zone.get("pagoda_galleries", [])), 8, "Lầu 2 & Lầu 3 Bảo Lầu phải lộ đầy đủ dàn bánh răng 4 mặt")
        self.assertGreaterEqual(len(by_zone.get("pagoda_planetary", [])), 2, "Bảo Lầu cần các vành bánh răng hành tinh lớn dưới gầm lầu")
        self.assertGreaterEqual(len(by_zone.get("pavilion_and_wings", [])), 4, "Đình Thủy Tạ & các đầu hồi Dực Lầu cần bánh răng cơ khí")

    def test_all_gears_rotate_seamlessly_with_integer_turns(self):
        for gid, g in self.gears.items():
            turns = g["turns_per_idle"]
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khít vòng lặp idle")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng yên trong vòng lặp idle")
            self.assertGreaterEqual(g["teeth"], 18)
            self.assertGreater(g["module"], 20.0)

    def test_paired_adjacent_gears_counter_rotate(self):
        pairs = [
            ("g_river_drive_head", "g_river_drive_tail"),
            ("g_cove_water_0", "g_east_dock_water"),
            ("g_bridge_east_s1", "g_bridge_east_s2"),
            ("g_bridge_east_n1", "g_bridge_east_n2"),
            ("g_bridge_west_s1", "g_bridge_west_s2"),
            ("g_bridge_west_n1", "g_bridge_west_n2"),
            ("g_nw_pit_main", "g_nw_pit_idler"),
            ("g_rear_pit_main", "g_rear_pit_pinion"),
            ("g_pagoda_l2_front_a", "g_pagoda_l2_front_b"),
            ("g_pagoda_l3_front", "g_pagoda_l3_east"),
            ("g_pagoda_ring_l2", "g_pagoda_ring_l3"),
            ("g_pavilion_under_a", "g_pavilion_under_b"),
            ("g_east_dock_under_a", "g_east_dock_under_b"),
        ]
        for a, b in pairs:
            self.assertLess(
                self.gears[a]["turns_per_idle"] * self.gears[b]["turns_per_idle"],
                0,
                f"Cặp bánh cạnh nhau {a} – {b} phải quay ngược chiều tự nhiên",
            )

    def test_pendulum_waves_boat_and_oars_seamless_periodic(self):
        required_osc = (
            "CW_pendulum",
            "CW_wave_layer_0",
            "CW_wave_layer_1",
            "CW_wave_layer_2",
            "CW_wave_layer_3",
            "CW_dragon_canopy_boat",
            "CW_boat_oar_0",
            "CW_boat_oar_1",
            "CW_boat_oar_2",
            "CW_boat_oar_3",
        )
        for part in required_osc:
            self.assertIn(part, self.osc, f"Thiếu chuyển động cho {part}")
            cyc = self.osc[part]["cycles_per_idle"]
            self.assertIsInstance(cyc, int)
            self.assertGreaterEqual(cyc, 1)

        w0 = self.osc["CW_wave_layer_0"]
        w1 = self.osc["CW_wave_layer_1"]
        self.assertNotAlmostEqual(
            w0["amp_x_m"] * math.cos(w0["phase_rad"]),
            w1["amp_x_m"] * math.cos(w1["phase_rad"]),
            places=3,
        )

    def test_gear_budget(self):
        self.assertGreaterEqual(len(self.gears), 30)
        self.assertLessEqual(len(self.gears), 60)


if __name__ == "__main__":
    unittest.main()
