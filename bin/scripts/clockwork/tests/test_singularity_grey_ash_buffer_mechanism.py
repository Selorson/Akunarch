r"""Kiểm định đặc tả cơ cấu thẩm mỹ công nghiệp hạng nặng Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh
(E8-A Chế độ C — `singularity-grey-ash-buffer.mechanism.json`).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\clockwork\tests -p "test_singularity_grey_ash_buffer_mechanism.py" -v
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

SPEC = Path(r"E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer.mechanism.json")


class SingularityGreyAshBufferMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw.get("gears", [])}
        cls.augers = {a["id"]: a for a in cls.raw.get("engineering_augers", [])}
        cls.scanners = {s["id"]: s for s in cls.raw.get("scanning_turrets", [])}
        cls.rotors = {r["id"]: r for r in cls.raw.get("continuous_rotors", [])}
        cls.osc = {o["part"]: o for o in cls.raw.get("oscillations", [])}

    def test_01_horological_idle_mode_and_timing(self):
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "singularity-grey-ash-buffer")
        dur = float(self.raw.get("idle_duration_sec", 0.0))
        self.assertIn(dur, (4.0, 8.0, 12.0, 16.0), "Chu kỳ idle phải là bội số chẵn 4,0s / 8,0s")
        self.assertEqual(self.raw.get("fps"), 24)

    def test_02_five_industrial_gear_zones_populated(self):
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g.get("zone", ""), []).append(g)
        self.assertGreaterEqual(len(by_zone.get("chassis_bays", [])), 16, "Hộp bệ thép 4 khoang cần >= 16 bánh răng truyền động")
        self.assertGreaterEqual(len(by_zone.get("urban_and_bridges", [])), 5, "Cầu treo & cao ốc khung cơ khí cần >= 5 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("viaduct_and_defenses", [])), 5, "Cầu cạn tàu hỏa & đài pháo ZU-23 cần >= 5 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("khu9_core_and_air_defense", [])), 9, "Lõi Khu 9 & lưới phòng không cần >= 9 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("radar_and_turbines", [])), 6, "Tháp Rada Ø 14m & 2 Tua-bin gió cần >= 6 bánh răng")

        # Kiểm tra các đại bánh răng trưng bày ở khoang trái, khoang mũi trước & khoang phải đủ lớn và bản dày công nghiệp
        for gid, min_diam_m in [
            ("g_bayL_main_0", 9.8),
            ("g_bayL_main_1", 9.2),
            ("g_front_tier0", 8.0),
            ("g_bayR_giant", 11.2),
        ]:
            self.assertIn(gid, self.gears, f"Thiếu đại bánh răng gầm bệ {gid}")
            gb = self.gears[gid]
            d_out_m = float(gb["module"]) * (int(gb["teeth"]) + 2) * 0.001
            self.assertGreaterEqual(d_out_m, min_diam_m, f"{gid}: đường kính ngoài {d_out_m:.2f} m < {min_diam_m} m")
            self.assertGreaterEqual(float(gb["thickness_mm"]), 420.0, f"{gid}: bề dày bánh răng gầm chưa đủ hầm hố")

    def test_03_all_gears_rotate_seamlessly_with_integer_turns(self):
        for gid, g in self.gears.items():
            turns = g.get("turns_per_idle")
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khít vòng lặp idle 0 giật")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng yên")
            self.assertGreaterEqual(int(g["teeth"]), 14)
            self.assertGreater(float(g["module"]), 18.0)

    def test_04_meshed_and_stacked_gears_counter_rotate(self):
        pairs = [
            ("g_bayL_main_0", "g_bayL_main_1"),
            ("g_bayL_main_1", "g_bayL_pinion"),
            ("g_front_tier0", "g_front_tier1"),
            ("g_front_tier1", "g_front_tier2"),
            ("g_midR_tier0", "g_midR_tier1"),
            ("g_midR_tier1", "g_midR_tier2"),
            ("g_bayR_giant", "g_bayR_mid"),
            ("g_bayR_mid", "g_bayR_low"),
            ("g_spire_0", "g_spire_1"),
            ("g_spire_1", "g_spire_2"),
        ]
        for a, b in pairs:
            self.assertIn(a, self.gears, f"Thiếu bánh răng {a}")
            self.assertIn(b, self.gears, f"Thiếu bánh răng {b}")
            self.assertLess(
                self.gears[a]["turns_per_idle"] * self.gears[b]["turns_per_idle"],
                0,
                f"Cặp bánh răng {a} – {b} phải quay ngược chiều nhau",
            )

    def test_05_under_chassis_engineering_augers_and_pendulum(self):
        # Tối thiểu 8 mũi khoan công binh 2-flute auger (dưới hộp bệ thép 4 khoang + lõi tháp khung cơ khí)
        self.assertGreaterEqual(len(self.augers), 8, "Cần >= 8 mũi khoan công binh 2-flute auger dưới hộp bệ thép & lõi tháp")
        chassis_augers = [a for a in self.augers.values() if a.get("zone") == "chassis_bays"]
        self.assertGreaterEqual(len(chassis_augers), 7, "Cần >= 7 mũi khoan công binh dưới 4 khoang hộp bệ thép")
        for aid, aug in self.augers.items():
            self.assertIsInstance(aug.get("turns_per_idle"), int, f"{aid}: turns_per_idle phải nguyên")
            self.assertNotEqual(aug.get("turns_per_idle"), 0, f"{aid}: mũi khoan không được đứng yên")

        self.assertIn("CW_pendulum", self.osc)
        self.assertGreaterEqual(int(self.osc["CW_pendulum"]["cycles_per_idle"]), 2)

    def test_06_phased_array_radar_turrets_and_core_turbines_spec(self):
        # 1. Các cơ cấu quay tròn liên tục 360°: Đài Rada mảng pha AN/MPQ-65, Tuabin lõi Khu 9, 2 Tuabin thông gió nóc,
        #    Rada sục sạo Pantsir, bó nòng Gatling CIWS Phalanx, vành răng lòng Chảo Rada & 2 Tua-bin điện gió!
        required_rotors = (
            "CW_sam_radar_turret",
            "CW_core_power_turbine",
            "CW_core_vent_turbine_0",
            "CW_core_vent_turbine_1",
            "CW_pantsir_search_radar",
            "CW_ciws_gatling_barrels",
            "CW_radar_inner_gear_ring",
            "CW_turbine_rotor_1",
            "CW_turbine_rotor_2",
        )
        for rid in required_rotors:
            self.assertIn(rid, self.rotors, f"Thiếu cơ cấu quay liên tục 360° '{rid}'")
            self.assertIsInstance(self.rotors[rid]["turns_per_idle"], int)
            self.assertNotEqual(self.rotors[rid]["turns_per_idle"], 0)

        # Tuabin năng lượng lõi Pháo Đài Khu 9 phải quay ngược chiều với vành bánh răng hành tinh lõi
        self.assertIn("g_core_planetary_ring", self.gears)
        self.assertLess(
            self.rotors["CW_core_power_turbine"]["turns_per_idle"] * self.gears["g_core_planetary_ring"]["turns_per_idle"],
            0,
            "Tuabin lõi Khu 9 và vành bánh răng hành tinh lõi phải xoay ngược chiều nhau",
        )

        # 2. Các tháp pháo & đài chảo Rada quay quét tuần hoàn mượt mà (0 giật ở biên chu kỳ):
        required_scanners = (
            "CW_radar_azimuth_yoke",
            "CW_aa_pantsir_turret",
            "CW_ciws_phalanx_turret",
            "CW_zu23_flak_turret",
            "CW_cannon_105_turret",
            "CW_twin_mg_turret",
            "CW_sam_launcher_0",
            "CW_sam_launcher_1",
            "CW_train_roof_turret",
        )
        for sid in required_scanners:
            self.assertIn(sid, self.scanners, f"Thiếu tháp pháo / đài rada quay quét '{sid}'")
            sc = self.scanners[sid]
            self.assertGreaterEqual(float(sc["amp_deg"]), 8.0, f"{sid}: biên độ quay quét quá nhỏ")
            self.assertIsInstance(sc["cycles_per_idle"], int)
            self.assertGreaterEqual(int(sc["cycles_per_idle"]), 1)


if __name__ == "__main__":
    unittest.main()
