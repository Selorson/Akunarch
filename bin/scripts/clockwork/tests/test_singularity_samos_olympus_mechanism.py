r"""Kiểm định đặc tả cơ cấu thẩm mỹ Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus
(E5 Chế độ C — `singularity-samos-olympus.mechanism.json`).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\clockwork\tests -p "test_singularity_samos_olympus_mechanism.py"
"""
from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

SPEC = Path(r"E:\Akunarch\projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.mechanism.json")


class SingularitySamosOlympusMechanismSpecTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw.get("gears", [])}
        cls.osc = {o["part"]: o for o in cls.raw.get("oscillations", [])}

    def test_01_horological_idle_mode_and_timing(self):
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "singularity-samos-olympus")
        dur = float(self.raw.get("idle_duration_sec", 0.0))
        self.assertIn(dur, (4.0, 8.0, 12.0, 16.0), "Chu kỳ idle phải là bội số chẵn 4,0s / 8,0s")
        self.assertEqual(self.raw.get("fps"), 24)

    def test_02_five_horological_gear_zones_populated(self):
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g.get("zone", ""), []).append(g)

        self.assertGreaterEqual(len(by_zone.get("samos_bronze_sea", [])), 8, "Biển sóng đồng Samos & 4 guồng thác cần >= 8 bánh răng/guồng")
        self.assertGreaterEqual(len(by_zone.get("chassis_mountain_lift", [])), 10, "Hộp bệ thép & hệ trục vít nâng núi cần >= 10 bánh răng dẫn động")
        self.assertGreaterEqual(len(by_zone.get("pythagoras_academy", [])), 14, "Học viện Pythagoras, cầu thang phải & Rotunda cần >= 14 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("samos_tree_drum", [])), 5, "Trống cơ khí & tán cổ thụ hoa tím cần >= 5 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("olympus_pantheon", [])), 18, "Đại điện Vòm Vàng Olympus cần >= 18 bánh răng (trán tường, chân cột vít, vành vòm vàng)")

        # Kiểm tra dàn 7 bánh răng truyền động Thang Cuốn Phải (#3: dày >= 580 mm, 4 bánh hàng trên quay chiều kéo bậc thang cuốn đi lên `turns < 0`, 3 bánh trung gian hàng dưới đảo chiều `turns > 0`)
        rstair_gears = [g for gid, g in self.gears.items() if gid.startswith("g_rstair_")]
        self.assertGreaterEqual(len(rstair_gears), 7)
        for rg in rstair_gears:
            self.assertGreaterEqual(float(rg["thickness_mm"]), 580.0, f"{rg['id']} dưới thang cuốn phải chưa đủ dày")
        for upper_id in ("g_rstair_0", "g_rstair_2", "g_rstair_4", "g_rstair_6"):
            self.assertIn(upper_id, self.gears)
            self.assertLess(int(self.gears[upper_id]["turns_per_idle"]), 0, f"{upper_id} phải quay chiều âm quanh +X để đỉnh răng đẩy thang cuốn đi lên (+Y, +Z)!")

    def test_03_all_gears_rotate_seamlessly_with_integer_turns(self):
        for gid, g in self.gears.items():
            turns = g.get("turns_per_idle")
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khít vòng lặp idle 0 giật")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng yên trong vòng lặp idle")
            self.assertGreaterEqual(int(g["teeth"]), 14)
            self.assertGreater(float(g["module"]), 12.0)

    def test_04_meshing_pairs_and_planetary_rings_counter_rotate(self):
        counter_pairs = [
            # Vành bánh răng thiên văn kép quanh chân Vòm Vàng Đại Điện Olympus:
            ("g_dome_astro_lower", "g_dome_astro_upper"),
            # Đoàn 5 bánh răng trán tường mặt tiền Đại Điện Olympus ăn khớp đối xứng:
            ("g_ped_center", "g_ped_L1"),
            ("g_ped_L1", "g_ped_L2"),
            ("g_ped_center", "g_ped_R1"),
            ("g_ped_R1", "g_ped_R2"),
            # Đoàn 3 bánh răng trán tường hậu Đại Điện:
            ("g_ped_rear_center", "g_ped_rear_L"),
            ("g_ped_rear_center", "g_ped_rear_R"),
            # Vành bánh răng Rotunda vòm bạc:
            ("g_rotunda_waist_ring", "g_rotunda_dome_ring"),
            # Dàn 7 bánh răng dẫn động Thang Cuốn Phải ăn khớp 2 tầng so le:
            ("g_rstair_0", "g_rstair_1"),
            ("g_rstair_1", "g_rstair_2"),
            ("g_rstair_2", "g_rstair_3"),
            ("g_rstair_3", "g_rstair_4"),
            ("g_rstair_4", "g_rstair_5"),
            ("g_rstair_5", "g_rstair_6"),
        ]
        for a, b in counter_pairs:
            self.assertIn(a, self.gears, f"Thiếu bánh răng {a}")
            self.assertIn(b, self.gears, f"Thiếu bánh răng {b}")
            self.assertLess(
                int(self.gears[a]["turns_per_idle"]) * int(self.gears[b]["turns_per_idle"]),
                0,
                f"Cặp bánh răng {a} – {b} phải quay ngược chiều nhau",
            )

        # Kiểm tra ăn khớp đúng vòng chia (pitch circle) cho 5 bánh răng trán tường mặt tiền & chuỗi cầu thang phải:
        strict_pitch_pairs = [
            ("g_ped_center", "g_ped_L1"),
            ("g_ped_L1", "g_ped_L2"),
            ("g_ped_center", "g_ped_R1"),
            ("g_ped_R1", "g_ped_R2"),
            ("g_rstair_0", "g_rstair_1"),
            ("g_rstair_1", "g_rstair_2"),
            ("g_rstair_2", "g_rstair_3"),
            ("g_rstair_3", "g_rstair_4"),
            ("g_rstair_4", "g_rstair_5"),
            ("g_rstair_5", "g_rstair_6"),
        ]
        for ga_id, gb_id in strict_pitch_pairs:
            ga, gb = self.gears[ga_id], self.gears[gb_id]
            d_act = math.dist(ga["center_m"], gb["center_m"])
            d_pitch = 0.5 * (float(ga["module"]) * int(ga["teeth"]) + float(gb["module"]) * int(gb["teeth"])) * 0.001
            self.assertAlmostEqual(
                d_act, d_pitch, delta=0.035,
                msg=f"Cặp bánh răng {ga_id} ↔ {gb_id} lệch vòng chia (D={d_act:.3f} m vs pitch={d_pitch:.3f} m)",
            )
            self.assertEqual(
                int(ga["teeth"]) * int(ga["turns_per_idle"]) + int(gb["teeth"]) * int(gb["turns_per_idle"]),
                0,
                f"Cặp bánh răng {ga_id} ↔ {gb_id} sai tỷ số vận tốc răng!",
            )

    def test_05_mountain_lift_screws_pantheon_screw_columns_augers_and_waves(self):
        screws = self.raw.get("lead_screws", [])
        self.assertGreaterEqual(len(screws), 7, "Cần >= 7 trục vít me (trục vít ngang gầm máy + 4 trục vít thẳng đứng nâng núi)")
        vert_lift = [s for s in screws if s.get("role") == "mountain_lift"]
        self.assertGreaterEqual(len(vert_lift), 4, "Cần >= 4 trục vít thẳng đứng nâng núi")
        for sc in screws:
            self.assertIsInstance(sc.get("turns_per_idle"), int)
            self.assertNotEqual(sc.get("turns_per_idle"), 0)

        col_screws = self.raw.get("screw_columns", [])
        self.assertGreaterEqual(len(col_screws), 8, "Đại Điện Olympus cần >= 8 trụ cột trục vít xoắn đôi tự xoay")
        for cs in col_screws:
            self.assertIsInstance(cs.get("turns_per_idle"), int)
            self.assertNotEqual(cs.get("turns_per_idle"), 0)

        finials = {f["id"]: f for f in self.raw.get("finial_augers", [])}
        self.assertIn("CW_olympus_dome_finial_auger", finials)
        self.assertIn("CW_rotunda_finial_auger", finials)
        self.assertLess(
            int(finials["CW_olympus_dome_finial_auger"]["turns_per_idle"]) * int(self.gears["g_dome_astro_upper"]["turns_per_idle"]),
            0,
            "Chóp cơ khí đỉnh Vòm Vàng Olympus phải xoay ngược chiều với vành bánh răng thiên văn trên",
        )

        waves = self.raw.get("bronze_waves", [])
        self.assertGreaterEqual(len(waves), 6, "Biển sóng đồng Samos cần >= 6 dải sóng đồng 2-manifold chuyển động")

        self.assertIn("CW_pendulum", self.osc)
        self.assertIn("CW_trireme_oars_port", self.osc)
        self.assertIn("CW_trireme_oars_starboard", self.osc)

    def test_06_closed_golden_dome_discipline_and_anti_spoil(self):
        arch = self.raw.get("olympus_superstructure", {})
        self.assertTrue(arch.get("closed_golden_dome", False), "Phải giữ nguyên phom Mái Vòm Vàng đóng kín")
        self.assertTrue(arch.get("closed_rotunda_dome", False), "Phải giữ nguyên phom Vòm Bạc Rotunda đóng kín")
        self.assertTrue(arch.get("zero_blooming_petals", False), "Cấm xẻ mái cánh hoa")
        self.assertTrue(arch.get("zero_forced_crystals", False), "Cấm nhét tinh thể/quả cầu phát sáng khiên cưỡng")


if __name__ == "__main__":
    unittest.main()
