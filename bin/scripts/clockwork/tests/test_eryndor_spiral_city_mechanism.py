r"""Kiểm định đặc tả cơ cấu thẩm mỹ Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (E1-B Chế độ C — `eryndor-spiral-city.mechanism.json`).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\clockwork\tests -p "test_eryndor_spiral_city_mechanism.py"
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

SPEC = Path(r"E:\Akunarch\projects\eryndor-spiral-city\clockwork\eryndor-spiral-city.mechanism.json")


class EryndorSpiralCityMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw.get("gears", [])}
        cls.osc = {o["part"]: o for o in cls.raw.get("oscillations", [])}

    def test_01_horological_idle_mode_and_timing(self):
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "eryndor-spiral-city")
        dur = float(self.raw.get("idle_duration_sec", 0.0))
        self.assertGreaterEqual(dur, 36.0, "Chu kỳ idle cần >= 36s để hào sóng đồng trôi thong thả và thang cuốn chạy êm")
        self.assertEqual(dur % 4.0, 0.0)
        self.assertEqual(self.raw.get("fps"), 24)

    def test_02_five_horological_gear_zones_populated(self):
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g.get("zone", ""), []).append(g)
        self.assertGreaterEqual(len(by_zone.get("chassis_bays", [])), 14, "Hộp bệ thép hở 4 mặt cần >= 14 bánh răng lớn/đứng")
        self.assertGreaterEqual(len(by_zone.get("canal_bridges", [])), 8, "4 Cầu vòm cơ khí bắc qua hào sóng đồng cần >= 8 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("spiral_planetary", [])), 3, "Các tầng xoáy ốc cần >= 3 vành bánh răng hành tinh lớn")
        self.assertGreaterEqual(len(by_zone.get("summit_tower", [])), 9, "Ổ đại bánh răng dưới chân Tháp & Tháp Đỉnh cần >= 9 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("house_gables", [])), 14, "Các ngôi nhà phố cổ cơ khí cần >= 14 bánh răng hoa thị đầu hồi")

    def test_03_all_gears_rotate_seamlessly_with_integer_turns(self):
        for gid, g in self.gears.items():
            turns = g.get("turns_per_idle")
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khít vòng lặp idle")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng yên trong vòng lặp idle")
            self.assertGreaterEqual(int(g["teeth"]), 16)
            self.assertGreater(float(g["module"]), 14.0)

    def test_04_planetary_rings_and_adjacent_pairs_counter_rotate(self):
        pairs = [
            # Vành bánh răng hành tinh lớn ôm quanh các tầng xoáy ốc & thành cổ đỉnh núi xoay ngược chiều nhau:
            ("g_tier1_planetary_ring", "g_tier2_planetary_ring"),
            ("g_tier2_planetary_ring", "g_tier3_planetary_ring"),
            ("g_tier3_planetary_ring", "g_summit_ring_low"),
            ("g_summit_ring_low", "g_summit_ring_high"),
            ("g_summit_carrier_S", "g_summit_carrier_N"),
            # Các cặp bánh răng hai tầng ở 4 góc hộp bệ thép:
            ("g_corner_S_low", "g_corner_S_high"),
            ("g_corner_W_low", "g_corner_W_high"),
            ("g_corner_E_low", "g_corner_E_high"),
            ("g_corner_N_low", "g_corner_N_high"),
            # Bánh răng hai cánh 4 Cầu Vòm hào sóng đồng:
            ("g_bridge_south_L", "g_bridge_south_R"),
            ("g_bridge_east_L", "g_bridge_east_R"),
            ("g_bridge_north_L", "g_bridge_north_R"),
            ("g_bridge_west_L", "g_bridge_west_R"),
        ]
        for a, b in pairs:
            self.assertIn(a, self.gears, f"Thiếu bánh răng {a}")
            self.assertIn(b, self.gears, f"Thiếu bánh răng {b}")
            self.assertLess(
                self.gears[a]["turns_per_idle"] * self.gears[b]["turns_per_idle"],
                0,
                f"Cặp vành/bánh răng {a} – {b} phải quay ngược chiều nhau",
            )

    def test_05_pendulum_and_three_canal_brass_wave_rings_periodic(self):
        self.assertNotIn("g_tower_belfry_ring", self.gears, "Phải bỏ bánh răng ngay mặt đồng hồ theo yêu cầu tác giả")
        dur = float(self.raw["idle_duration_sec"])
        self.assertIn("CW_pendulum", self.osc)
        self.assertGreaterEqual(int(self.osc["CW_pendulum"]["cycles_per_idle"]), 1)
        for wi in range(3):
            wnm = f"CW_canal_wave_ring_{wi}"
            self.assertIn(wnm, self.osc, f"Thiếu cấu hình dao động hào sóng đồng {wnm}")
            wcfg = self.osc[wnm]
            self.assertIsInstance(wcfg["cycles_per_idle"], int)
            self.assertGreaterEqual(wcfg["cycles_per_idle"], 1)
            self.assertIsInstance(wcfg["turns_per_idle"], int)
            self.assertNotEqual(wcfg["turns_per_idle"], 0)
            deg_per_sec = abs(int(wcfg["turns_per_idle"])) * 360.0 / dur
            self.assertLessEqual(deg_per_sec, 10.0, f"{wnm}: tốc độ quay con hào còn nhanh ({deg_per_sec:.2f}°/s > 10°/s)")
        self.assertLess(
            self.osc["CW_canal_wave_ring_0"]["turns_per_idle"] * self.osc["CW_canal_wave_ring_1"]["turns_per_idle"],
            0,
            "Các vòng hào sóng đồng liền kề phải cuộn ngược chiều nhau tạo hiệu ứng sóng giao thoa sống động",
        )

    def test_06_mechanized_houses_escalator_and_astronomical_tower_spec(self):
        hm = self.raw.get("mechanized_houses", {})
        self.assertEqual(int(hm.get("total_houses", 0)), 14, "Giữ đúng 14 công trình bên trong hào như Bản thật, bỏ sạch nhà trên tường thành vòng ngoài")
        self.assertEqual(int(hm.get("chimney_augers_count", 0)), 14)
        self.assertTrue(hm.get("blued_steel_and_brass_armored_roofs", False))
        for h in hm.get("houses", []):
            self.assertLess(float(h["r"]), 24.0, f"Nhà id={h['id']} nằm tràn ra vòng ngoài hào (r={h['r']})")

        esc = self.raw.get("spiral_escalator", {})
        self.assertGreaterEqual(int(esc.get("step_count", 0)), 160, "Thang cuốn xoắn ốc lên đỉnh cần >= 160 bậc nối khít")

        tw = self.raw.get("astronomical_tower", {})
        self.assertNotEqual(int(tw.get("spire_auger_turns", 0)), 0)
        self.assertNotEqual(int(tw.get("armillary_outer_turns", 0)), 0)
        self.assertNotEqual(int(tw.get("armillary_inner_turns", 0)), 0)
        self.assertLess(
            int(tw["armillary_outer_turns"]) * int(tw["armillary_inner_turns"]),
            0,
            "Hai khung vòng Đài Hỗn Thiên Nghi phải xoay ngược chiều nhau",
        )


if __name__ == "__main__":
    unittest.main()
