"""Kiểm định đặc tả cơ cấu thẩm mỹ Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi
(A5 Chế độ C — `sky-sanctum-spire.mechanism.json`, theo SKILL.md & KINH_NGHIEM.md §18)."""

import json
import math
import unittest
from pathlib import Path

SPEC = Path(r"E:\Akunarch\projects\sky-sanctum-spire\clockwork\sky-sanctum-spire.mechanism.json")


class SkySanctumSpireMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw["gears"]}
        cls.spinners = {s["part"]: s for s in cls.raw["spinners"]}
        cls.osc = {o["part"]: o for o in cls.raw["oscillations"]}

    def test_horological_idle_mode_and_timing(self):
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "sky-sanctum-spire")
        self.assertIn(self.raw.get("idle_duration_sec"), (4.0, 8.0))
        self.assertEqual(self.raw.get("fps"), 24)

    def test_six_clockwork_zones_populated(self):
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g["zone"], []).append(g)
        self.assertGreaterEqual(len(by_zone.get("armillary", [])), 1, "Thiếu vành bánh răng chân trời Hỗn Thiên Nghi")
        self.assertGreaterEqual(len(by_zone.get("tower", [])), 7, "Tháp cơ khí 2 tầng cần đủ vành hành tinh + bánh răng đứng")
        self.assertGreaterEqual(len(by_zone.get("plaza", [])), 13, "Mặt sân Đảo Chính cần đại vành răng + 4 bánh Obelisk + 8 bánh hốc sân")
        self.assertGreaterEqual(len(by_zone.get("main_cliff", [])), 6, "Vách Đảo Chính cần đại bánh răng mặt trước + 5 bánh truyền lực 360°")
        self.assertGreaterEqual(len(by_zone.get("bridges", [])), 3, "3 cầu giàn cần bánh răng vòm cầu")
        self.assertGreaterEqual(len(by_zone.get("satellites", [])), 9, "3 Đảo Vệ Tinh cần đủ 3x3 bánh răng mặt đảo & vách đảo")

    def test_all_gears_and_spinners_rotate_seamlessly_with_integer_turns(self):
        for gid, g in self.gears.items():
            turns = g["turns_per_idle"]
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khít vòng lặp idle")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng yên")
            self.assertGreaterEqual(g["teeth"], 18)
            self.assertGreater(g["module"], 40.0)

        required_spinners = (
            *[f"CW_arm_ring_{i}" for i in range(5)],
            "CW_rainbow_star_crystal",
            "CW_tower_tier1_turret",
            "CW_tower_tier2_turret",
            "CW_tower_central_auger",
            *[f"CW_tower_worm_{i}" for i in range(4)],
            "CW_obelisk_turret_S",
            "CW_obelisk_turret_E",
            "CW_obelisk_turret_N",
            "CW_obelisk_turret_W",
            "CW_main_island_auger",
            "CW_sat_auger_nw",
            "CW_sat_auger_ne",
            "CW_sat_auger_se",
            "CW_airship_prop_stern",
            "CW_airship_prop_port",
            "CW_airship_prop_stbd",
        )
        for sp_name in required_spinners:
            self.assertIn(sp_name, self.spinners, f"Thiếu cơ cấu xoay thượng tầng/trục vít {sp_name}")
            t = self.spinners[sp_name]["turns_per_idle"]
            self.assertIsInstance(t, int)
            self.assertNotEqual(t, 0)

    def test_counter_rotation_across_armillary_tower_tiers_and_paired_gears(self):
        # 2 tầng tháp lồng xoay ngược chiều nhau
        self.assertLess(
            self.spinners["CW_tower_tier1_turret"]["turns_per_idle"]
            * self.spinners["CW_tower_tier2_turret"]["turns_per_idle"],
            0,
            "2 tầng Tháp Hỗn Thiên Nghi phải xoay ngược chiều nhau",
        )
        # Các vòng Hỗn Thiên Nghi kế tiếp xoay đa trục ngược chiều nhau
        self.assertLess(
            self.spinners["CW_arm_ring_0"]["turns_per_idle"] * self.spinners["CW_arm_ring_1"]["turns_per_idle"], 0
        )
        self.assertLess(
            self.spinners["CW_arm_ring_2"]["turns_per_idle"] * self.spinners["CW_arm_ring_3"]["turns_per_idle"], 0
        )
        # Các cặp bánh răng ăn khớp/kề nhau quay ngược chiều tự nhiên
        gear_pairs = [
            ("g_tower_t1_ring", "g_tower_t2_ring"),
            ("g_tower_t2_ring", "g_tower_crown_ring"),
            ("g_plaza_master_ring", "g_obelisk_S"),
            ("g_obelisk_S", "g_plaza_idler_0"),
            ("g_cliff_giant", "g_cliff_pinion_se"),
            ("g_cliff_left", "g_cliff_left_sub"),
            ("g_sat_nw_cliff_a", "g_sat_nw_cliff_b"),
            ("g_sat_ne_cliff_a", "g_sat_ne_cliff_b"),
            ("g_sat_se_cliff_a", "g_sat_se_cliff_b"),
        ]
        for a, b in gear_pairs:
            self.assertLess(
                self.gears[a]["turns_per_idle"] * self.gears[b]["turns_per_idle"],
                0,
                f"Cặp bánh cạnh nhau {a} – {b} phải quay ngược chiều tự nhiên",
            )

    def test_bobbing_satellite_islands_pendulum_and_airship_periodic(self):
        for part in ("CW_pendulum", "CW_sat_rig_nw", "CW_sat_rig_ne", "CW_sat_rig_se", "CW_airship_rig"):
            self.assertIn(part, self.osc, f"Thiếu dao động tuần hoàn cho {part}")
            cyc = self.osc[part]["cycles_per_idle"]
            self.assertIsInstance(cyc, int)
            self.assertGreaterEqual(cyc, 1)
        # 3 đảo vệ tinh phải lệch pha nhau để nhún nhịp nhàng tự nhiên (không cứng đờ cùng lúc)
        phases = [self.osc[f"CW_sat_rig_{k}"]["phase_rad"] for k in ("nw", "ne", "se")]
        self.assertGreater(max(phases) - min(phases), 3.0)

    def test_gear_budget(self):
        self.assertLessEqual(len(self.gears), 60)


if __name__ == "__main__":
    unittest.main()
