"""Kiểm định đặc tả cơ cấu thẩm mỹ Đại Quần Thể Đền Ngũ Giác Zyberon & Đỉnh Tabaoki (A1 Chế độ C — `temple-of-zyberon.mechanism.json`)."""

import json
import unittest
from pathlib import Path

SPEC = Path(r"E:\Akunarch\projects\temple-of-zyberon\clockwork\temple-of-zyberon.mechanism.json")


class TempleOfZyberonMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw["gears"]}
        cls.osc = {o["part"]: o for o in cls.raw["oscillations"]}

    def test_horological_idle_mode_and_timing(self):
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "temple-of-zyberon")
        self.assertIn(self.raw.get("idle_duration_sec"), (4.0, 8.0))
        self.assertEqual(self.raw.get("fps"), 24)

    def test_five_horological_gear_zones_populated(self):
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g["zone"], []).append(g)
        self.assertGreaterEqual(len(by_zone.get("chassis_front", [])), 6, "Hốc máy mặt tiền hộp bệ thép cần >= 6 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("courtyard_wells", [])), 9, "Giếng cơ khí sân tiền thành cần >= 9 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("citadel_planetary", [])), 10, "Các tầng hành tinh T1/T2/T3 cần >= 10 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("summit_temple", [])), 7, "Đền Đỉnh Ngũ Giác Zyberon cần >= 7 vành/bánh răng hành tinh")
        self.assertGreaterEqual(len(by_zone.get("superstructure_turrets", [])), 7, "Điện Trấn Ấn & 5 Tháp Pháo Đài cần >= 7 bánh răng vương miện")

    def test_all_gears_rotate_seamlessly_with_integer_turns(self):
        for gid, g in self.gears.items():
            turns = g["turns_per_idle"]
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khít vòng lặp idle")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng yên trong vòng lặp idle")
            self.assertGreaterEqual(g["teeth"], 24)
            self.assertGreater(g["module"], 20.0)

    def test_paired_adjacent_and_stacked_gears_counter_rotate(self):
        pairs = [
            ("g_chassis_L1", "g_chassis_L2"),
            ("g_chassis_L2", "g_chassis_L3"),
            ("g_chassis_R1", "g_chassis_R2"),
            ("g_chassis_R2", "g_chassis_R3"),
            ("g_court_L_giant", "g_court_L_front"),
            ("g_court_L_front", "g_court_L_mid"),
            ("g_court_center_array", "g_court_center_sub"),
            ("g_court_CR_main", "g_court_CR_front"),
            ("g_court_FR_astrolabe", "g_court_FR_inner"),
            ("g_t1_left_well", "g_t1_astrolabe_L"),
            ("g_t2_planetary_L_low", "g_t2_planetary_L_high"),
            ("g_t2_planetary_R_low", "g_t2_planetary_R_high"),
            ("g_t3_planetary_L_low", "g_t3_planetary_L_high"),
            ("g_t3_planetary_R_low", "g_t3_planetary_R_high"),
            ("g_summit_crown_ring", "g_t3_capstan_L"),
            ("g_summit_crown_ring", "g_t3_capstan_R"),
            ("g_dome_pentagonal_ring", "g_dome_orrery_lower"),
            ("g_dome_orrery_lower", "g_dome_orrery_upper"),
            ("g_shrine_LU_crown", "g_shrine_RU_crown"),
            ("g_bastion_FL_low", "g_bastion_FL_mid"),
            ("g_bastion_FL_mid", "g_bastion_FL"),
            ("g_bastion_FB_low", "g_bastion_FB_mid"),
            ("g_bastion_FB_mid", "g_bastion_FB"),
            ("g_bastion_BL_low", "g_bastion_BL_mid"),
            ("g_bastion_BL_mid", "g_bastion_BL"),
            ("g_bastion_FR_low", "g_bastion_FR_mid"),
            ("g_bastion_FR_mid", "g_bastion_FR"),
            ("g_rear_keep_low", "g_rear_keep_mid"),
            ("g_rear_keep_mid", "g_rear_keep_crown"),
            ("g_esc_outer_L", "g_esc_outer_R"),
            ("g_esc_c1_L", "g_esc_c1_R"),
            ("g_esc_c2_L", "g_esc_c2_R"),
            ("g_esc_c3_L", "g_esc_c3_R"),
        ]
        for a, b in pairs:
            self.assertLess(
                self.gears[a]["turns_per_idle"] * self.gears[b]["turns_per_idle"],
                0,
                f"Cặp bánh cạnh/đồng trục {a} – {b} phải quay ngược chiều tự nhiên",
            )

    def test_escalator_spec_and_citadel_tower_gear_stacks(self):
        esc = self.raw.get("escalators", {})
        self.assertEqual(esc.get("steps_per_flight"), 14)
        self.assertEqual(esc.get("flights"), ["outer", "c1", "c2", "c3"])
        self.assertGreaterEqual(int(esc.get("cycles_per_idle", 0)), 1)
        for tw in ("g_bastion_FL", "g_bastion_FB", "g_bastion_BL", "g_bastion_FR"):
            for sfx in ("_low", "_mid", ""):
                self.assertIn(f"{tw}{sfx}", self.gears, f"Trụ tháp thành thiếu tầng bánh răng {tw}{sfx}")
        for sfx in ("low", "mid", "crown"):
            self.assertIn(f"g_rear_keep_{sfx}", self.gears, f"Trụ Tháp Hậu Chẩm thiếu tầng bánh răng g_rear_keep_{sfx}")

    def test_pendulum_and_sealing_monolith_periodic(self):
        for part in ("CW_pendulum", "CW_sealing_monolith"):
            self.assertIn(part, self.osc, f"Thiếu dao động tuần hoàn cho {part}")
            cyc = self.osc[part]["cycles_per_idle"]
            self.assertIsInstance(cyc, int)
            self.assertGreaterEqual(cyc, 1)
        sm = self.osc["CW_sealing_monolith"]
        self.assertGreaterEqual(sm["base_offset_z_m"] - sm["amp_z_m"], 0.0, "Đá Phong Ấn không được chúc xuống xuyên bệ thờ")

    def test_gear_budget(self):
        self.assertLessEqual(len(self.gears), 60)


if __name__ == "__main__":
    unittest.main()
