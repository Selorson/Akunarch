r"""Kiểm định đặc tả cơ cấu thẩm mỹ Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối Dún Scáith
(E6 Chế độ C — `singularity-dun-scaith.mechanism.json`, bản nâng cấp Lâu đài 53m + Đại trụ lục lăng Khu 1/Khu 2 + Cầu rút bánh răng & ròng rọc ăn khớp).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\clockwork\tests -p "test_singularity_dun_scaith_mechanism.py"
"""
from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

SPEC = Path(r"E:\Akunarch\projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.mechanism.json")
MM = 0.001


class SingularityDunScaithMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw.get("gears", [])}
        cls.osc = {o["part"]: o for o in cls.raw.get("oscillations", [])}

    def test_01_horological_idle_mode_and_timing(self):
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "singularity-dun-scaith")
        dur = float(self.raw.get("idle_duration_sec", 0.0))
        self.assertIn(dur, (4.0, 8.0, 12.0, 16.0), "Chu kỳ idle phải là bội số chẵn 4,0s / 8,0s")
        self.assertEqual(self.raw.get("fps"), 24)

    def test_02_five_horological_gear_zones_populated(self):
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g.get("zone", ""), []).append(g)
        self.assertGreaterEqual(len(by_zone.get("storm_bay_wave_cams", [])), 12, "Dàn cam sóng bão & đáy kênh cần >= 12 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("shutter_cabinets", [])), 10, "Hai hốc tủ cửa chớp sườn đảo cần >= 10 đại bánh răng ăn khớp")
        self.assertGreaterEqual(len(by_zone.get("twin_piers_drawbridge_winch", [])), 12, "Hai trụ cầu kênh biển, tời cổng & dẫn động pít-tông cần >= 12 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("courtyard_vault_astrolabe", [])), 9, "Hầm bánh răng gầm sân & 3 vành thiên văn cần >= 9 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("gothic_keep_planetary", [])), 14, "Quần tháp Pháo đài Gothic cần >= 14 vành hành tinh & bánh răng tháp")

    def test_03_all_gears_rotate_seamlessly_with_integer_turns(self):
        for gid, g in self.gears.items():
            turns = g.get("turns_per_idle")
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khít vòng lặp idle 0 giật")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng yên trong vòng lặp idle")
            self.assertGreaterEqual(int(g["teeth"]), 14)
            self.assertGreater(float(g["module"]), 12.0)

    def test_04_pitch_circle_meshed_trains_and_courtyard_rings(self):
        meshed_pairs = self.raw.get("meshed_gear_pairs", [])
        self.assertGreaterEqual(len(meshed_pairs), 16, "Cần >= 16 cặp bánh răng truyền động ăn khớp đúng vòng chia và tỷ số răng")
        for a, b in meshed_pairs:
            self.assertIn(a, self.gears, f"Thiếu bánh răng {a}")
            self.assertIn(b, self.gears, f"Thiếu bánh răng {b}")
            ga, gb = self.gears[a], self.gears[b]
            self.assertAlmostEqual(float(ga["module"]), float(gb["module"]), places=3, msg=f"{a}-{b} khác module")
            za, zb = int(ga["teeth"]), int(gb["teeth"])
            ta, tb = int(ga["turns_per_idle"]), int(gb["turns_per_idle"])
            self.assertEqual(
                za * ta + zb * tb, 0,
                f"Cặp bánh răng ăn khớp {a} ({za}T, {ta}) ↔ {b} ({zb}T, {tb}) sai tỷ số truyền động z1*t1 + z2*t2 != 0",
            )
            ca, cb = ga["center_m"], gb["center_m"]
            dist = math.sqrt(sum((x - y) ** 2 for x, y in zip(ca, cb)))
            expected_d = 0.5 * float(ga["module"]) * MM * (za + zb)
            self.assertLessEqual(
                abs(dist - expected_d), 0.030,
                f"Cặp bánh răng {a} ↔ {b} lệch khoảng cách trục vòng chia: D={dist:.4f}m vs {expected_d:.4f}m",
            )

        for a, b in (("g_court_ring_outer", "g_court_ring_mid"), ("g_court_ring_mid", "g_court_ring_inner"), ("g_donjon_waist_ring", "g_tower_ring_0")):
            self.assertLess(self.gears[a]["turns_per_idle"] * self.gears[b]["turns_per_idle"], 0)

    def test_05_soaring_53m_gothic_castle_hierarchy_and_gatehouse_no_drills(self):
        augers = {a["id"]: a for a in self.raw.get("gothic_augers", [])}
        self.assertEqual(len(augers), 8, "Chỉ đúng 8 tháp tròn Pháo đài Gothic mang chóp mũi khoan (2 tháp vuông Nhà cổng đảo trái giữ đỉnh răng cưa chuẩn Concept)")
        donjon_tip = float(augers["CW_gothic_auger_0"]["z_tip_m"])
        gate_top = float(self.raw.get("dun_scaith_superstructure", {}).get("gate_tower_max_z_m", 99.0))
        self.assertGreaterEqual(donjon_tip, 52.0, f"Đại tháp Donjon phải cao vút hoành tráng >= 52,0 m như Bản thật v8b (nhận {donjon_tip:.2f} m)")
        self.assertGreaterEqual(donjon_tip - gate_top, 25.0, "Đỉnh Donjon phải cao vượt tháp cổng >= 25,0 m đúng tỷ lệ Bản thật Ruling R2")

        for k in range(8):
            aid = f"CW_gothic_auger_{k}"
            rid = f"g_tower_ring_{k}"
            self.assertIn(aid, augers)
            self.assertIn(rid, self.gears)
            self.assertLess(augers[aid]["turns_per_idle"] * self.gears[rid]["turns_per_idle"], 0)

    def test_06_colossal_hex_pistons_waves_longship_and_meshed_bascule_hoist(self):
        waves = self.raw.get("storm_waves", [])
        self.assertGreaterEqual(len(waves), 12)
        for w in waves:
            self.assertGreaterEqual(float(w["heave_amp_m"]), 0.25)

        pistons = self.raw.get("piston_basalts", [])
        self.assertGreaterEqual(len(pistons), 10, "Cần >= 10 đại trụ lục lăng cơ khí pít-tông cỡ lớn")
        self.assertLessEqual(len(pistons), 14, "Trụ lục lăng pít-tông phải ít hơn nhưng to và ngầu hơn (<= 14 đại trụ)")
        for p in pistons:
            self.assertGreaterEqual(float(p["radius_m"]), 1.85, f"{p['id']}: trụ lục lăng phải to bề thế r >= 1,85 m (đường kính >= 3,7 m)")
            self.assertGreaterEqual(float(p["amp_m"]), 0.55, f"{p['id']}: hành trình nhấp nhô đại trụ cần rõ nét >= ±0,55 m")
            self.assertEqual(int(p["sides"]), 6)

        basc = self.raw.get("bascule_motion", {})
        self.assertGreaterEqual(float(basc.get("lift_deg", 0.0)), 22.0, "Cầu rút phải nâng/hạ góc lớn >= 22° đẹp mắt rõ ràng")
        self.assertEqual(float(basc.get("strait_width_m", 0.0)), 7.0)
        bgp = self.raw.get("bascule_gears_and_pulleys", {})
        self.assertEqual(len(bgp.get("meshed_tower_gears", [])), 6, "Cần đủ 6 bánh răng tời 3 cấp (36T-24T-18T × 2 bên) ăn khớp nâng hạ cầu")
        self.assertGreaterEqual(len(bgp.get("pulley_sheaves", [])), 4, "Cần >= 4 bánh ròng rọc rãnh cáp (puli đỉnh tháp & mũi cần vọt)")

    def test_07_v8b_clean_altar_curved_stairs_and_anti_spoil_discipline(self):
        arch = self.raw.get("dun_scaith_superstructure", {})
        self.assertTrue(arch.get("clean_altar_only_gae_bulg", False))
        self.assertTrue(arch.get("no_braziers", False))
        self.assertTrue(arch.get("no_serpent_or_indigo_orb", False))
        self.assertTrue(arch.get("twin_pier_bascule_v8b", False))
        self.assertTrue(arch.get("curved_viaduct_stairs_zone2", False), "Khu vực 2 phải dùng cầu thang vòm cong 2 tầng bám sát Concept gốc")
        self.assertTrue(arch.get("colossal_stepped_hex_zone1_zone2", False), "Khu vực 1 & 2 phải dùng đại trụ lục lăng giật cấp cỡ lớn")
        self.assertTrue(arch.get("zero_blooming_petals", False))
        self.assertTrue(arch.get("blank_plaques_only", False))


if __name__ == "__main__":
    unittest.main()
