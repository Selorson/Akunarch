r"""Kiểm định đặc tả cơ cấu thẩm mỹ Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge
(E7 Chế độ C — `singularity-stonehenge-avalon.mechanism.json`).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\clockwork\tests -p "test_singularity_stonehenge_avalon_mechanism.py" -v
"""
from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

SPEC = Path(
    r"E:\Akunarch\projects\singularity-stonehenge-avalon\clockwork\singularity-stonehenge-avalon.mechanism.json"
)


class SingularityStonehengeAvalonMechanismSpecTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw.get("gears", [])}
        cls.osc = {o["part"]: o for o in cls.raw.get("oscillations", [])}

    def test_01_horological_idle_mode_and_timing(self):
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "singularity-stonehenge-avalon")
        dur = float(self.raw.get("idle_duration_sec", 0.0))
        self.assertIn(dur, (4.0, 8.0, 12.0, 16.0, 24.0), "Chu kỳ idle phải là bội số chẵn 4,0s / 8,0s / 24,0s")
        self.assertEqual(self.raw.get("fps"), 24)

    def test_02_five_horological_zones_and_giant_under_henge_ring(self):
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g.get("zone", ""), []).append(g)

        self.assertGreaterEqual(len(by_zone.get("outer_rim_gallery", [])), 20, "Khoang chu vi 360° đế 3 tầng cần >= 20 đại bánh răng đồng")
        self.assertGreaterEqual(len(by_zone.get("under_henge_giant_ring", [])), 10, "Hệ đại vành bánh răng đồng xoay dưới Vòng Cự Thạch cần >= 10 bánh/vành")
        self.assertGreaterEqual(len(by_zone.get("megalith_screw_and_face_trains", [])), 20, "Hệ dẫn động trục vít trụ đá & chuỗi bánh răng hốc trụ cần >= 20 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("avalon_oak_heart", [])), 5, "Hốc Phù Điêu Tròn & rễ Đại Thụ Sồi Avalon cần >= 5 bánh răng đồng hồ")
        self.assertGreaterEqual(len(by_zone.get("celtic_village_and_escapement", [])), 8, "Ô khoét mái vảy đồng làng Celtic & giếng con lắc trung tâm cần >= 8 bánh răng")

        self.assertIn("g_henge_giant_ring", self.gears, "Thiếu đại vành bánh răng đồng dưới Vòng Cự Thạch Nội Vi (g_henge_giant_ring)")
        self.assertIn("g_henge_upper_ring", self.gears, "Thiếu vành bánh răng đối quay dưới Vòng Cự Thạch Nội Vi (g_henge_upper_ring)")
        self.assertIn("g_outer_henge_ring", self.gears, "Thiếu đại vành bánh răng đồng Ø > 60 m dưới Đại Vòng Cự Thạch Ngoại Vi 360° (g_outer_henge_ring)")
        giant = self.gears["g_henge_giant_ring"]
        d_giant_m = float(giant["module"]) * (int(giant["teeth"]) + 2) * 0.001
        self.assertGreaterEqual(d_giant_m, 37.5, f"Đại vành bánh răng dưới Vòng Cự Thạch Nội Vi chưa đủ lớn ({d_giant_m:.2f} m < 37,5 m)")
        self.assertGreaterEqual(float(giant["thickness_mm"]), 580.0)
        outer_giant = self.gears["g_outer_henge_ring"]
        d_outer_m = float(outer_giant["module"]) * (int(outer_giant["teeth"]) + 2) * 0.001
        self.assertGreaterEqual(d_outer_m, 60.0, f"Đại vành bánh răng dưới Vòng Cự Thạch Ngoại Vi 360° chưa đủ lớn ({d_outer_m:.2f} m < 60,0 m)")

    def test_03_all_gears_rotate_seamlessly_with_integer_turns(self):
        for gid, g in self.gears.items():
            turns = g.get("turns_per_idle")
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khít vòng lặp idle 0 giật")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng yên trong vòng lặp idle")
            self.assertGreaterEqual(int(g["teeth"]), 14)
            self.assertGreater(float(g["module"]), 12.0)

    def test_04_counter_rotating_rings_and_strict_meshing_pairs(self):
        counter_pairs = [
            ("g_henge_giant_ring", "g_henge_upper_ring"),
            ("g_rim_lo_0", "g_rim_hi_0"),
            ("g_rim_lo_3", "g_rim_hi_3"),
            ("g_oak_heart_main", "g_oak_heart_top"),
            ("g_oak_heart_main", "g_oak_heart_left"),
            ("g_oak_heart_main", "g_oak_heart_right"),
            ("g_roof0_main", "g_roof0_sub_a"),
            ("g_roof2_main", "g_roof2_sub_a"),
        ]
        for a, b in counter_pairs:
            self.assertIn(a, self.gears, f"Thiếu bánh răng {a}")
            self.assertIn(b, self.gears, f"Thiếu bánh răng {b}")
            self.assertLess(
                int(self.gears[a]["turns_per_idle"]) * int(self.gears[b]["turns_per_idle"]),
                0,
                f"Cặp bánh/vành răng {a} – {b} phải quay ngược chiều nhau",
            )

        for ga_id, gb_id in self.raw.get("meshing_pairs", []):
            ga, gb = self.gears[ga_id], self.gears[gb_id]
            d_act = math.dist(ga["center_m"], gb["center_m"])
            d_pitch = 0.5 * (float(ga["module"]) * int(ga["teeth"]) + float(gb["module"]) * int(gb["teeth"])) * 0.001
            self.assertAlmostEqual(
                d_act, d_pitch, delta=0.025,
                msg=f"Cặp ăn khớp {ga_id} ↔ {gb_id} lệch vòng chia (D={d_act:.3f} vs {d_pitch:.3f} m)",
            )
            self.assertEqual(
                int(ga["teeth"]) * int(ga["turns_per_idle"]) + int(gb["teeth"]) * int(gb["turns_per_idle"]),
                0,
                f"Cặp ăn khớp {ga_id} ↔ {gb_id} sai tỷ số vận tốc răng",
            )

    def test_05_eight_screw_lifting_monoliths_and_pendulum_spec(self):
        screws = self.raw.get("lead_screws", [])
        monoliths = self.raw.get("screw_monoliths", [])
        self.assertGreaterEqual(len(screws), 10, "Cần >= 10 trục vít xoắn thẳng đứng dẫn động trụ cự thạch trên cả 2 vòng đá")
        self.assertEqual(len(monoliths), len(screws), "Mỗi trục vít phải gắn tương ứng 1 trụ cự thạch nâng hạ")
        for sc, mn in zip(screws, monoliths):
            self.assertIsInstance(sc["turns_per_idle"], int)
            self.assertNotEqual(sc["turns_per_idle"], 0)
            self.assertGreaterEqual(float(mn["amp_m"]), 0.45, f"{mn['id']}: biên độ nâng hạ quá nhỏ (< ±0,45 m)")
            self.assertIsInstance(mn["cycles_per_idle"], int)
            self.assertGreaterEqual(int(mn["cycles_per_idle"]), 1)

        self.assertIn("CW_pendulum", self.osc)
        self.assertGreaterEqual(int(self.osc["CW_pendulum"]["cycles_per_idle"]), 2)

    def test_06_salisbury_archaeology_a_frame_roofs_and_360_oak_discipline(self):
        arch = self.raw.get("architecture_discipline", {})
        self.assertTrue(arch.get("salisbury_linked_lintels", False), "Phải kế thừa dải xà đá liên hoàn Salisbury từ Bản thật v3")
        self.assertTrue(arch.get("outer_360_stonehenge_ring", False), "Phải kế thừa Đại Vòng Cự Thạch Stonehenge Ngoại Vi 360° bao trọn ngôi làng từ Bản thật v3")
        self.assertTrue(arch.get("sacred_star_ward_rings", False), "Phải kế thừa Sao Kỷ Hà 16 đỉnh & 12 đỉnh đồng tâm từ Bản thật v3")
        self.assertTrue(arch.get("a_frame_pitched_roofs", False), "Phải giữ chuẩn mái chữ A xuôi nước (/\\) từ Bản thật v3")
        self.assertTrue(arch.get("avalon_oak_360_zero_aux_tubes", False), "Đại Thụ Sồi Avalon cơ khí phải tròn 360° & 0 ống cành phụ lơ lửng")
        self.assertTrue(arch.get("zero_blooming_petals", False), "Cấm xẻ mái nhà tròn xòe cánh hoa (L3)")


if __name__ == "__main__":
    unittest.main()
