r"""Kiểm định đặc tả cơ cấu thẩm mỹ Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà (E4-B Chế độ C — `singularity-mount-meru.mechanism.json`).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\clockwork\tests -p "test_singularity_mount_meru_mechanism.py"
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

SPEC = Path(r"E:\Akunarch\projects\singularity-mount-meru\clockwork\singularity-mount-meru.mechanism.json")


class SingularityMountMeruMechanismTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw.get("gears", [])}
        cls.osc = {o["part"]: o for o in cls.raw.get("oscillations", [])}

    def test_01_horological_idle_mode_and_timing(self):
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "singularity-mount-meru")
        dur = float(self.raw.get("idle_duration_sec", 0.0))
        self.assertIn(dur, (4.0, 8.0, 12.0, 16.0), "Chu kỳ idle phải là bội số chẵn 4,0s / 8,0s")
        self.assertEqual(self.raw.get("fps"), 24)

    def test_02_five_horological_gear_zones_populated(self):
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g.get("zone", ""), []).append(g)
        self.assertGreaterEqual(len(by_zone.get("chassis_bays", [])), 18, "Hộp bệ thép 2 khoang + hốc mũi cần >= 18 đại bánh răng")
        self.assertGreaterEqual(len(by_zone.get("scissor_lift", [])), 6, "Giàn cắt kéo & vít me Cụm đền trái cần >= 6 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("lower_shrine_turntable", [])), 7, "Hệ bàn xoay 2 trụ Miếu thấp cần >= 7 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("cliff_gorge_train", [])), 15, "Hệ bánh răng cầu thang zíc zắc dày đặc cần >= 15 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("vedic_palace_shikharas", [])), 12, "Quần tháp Shikhara Cung Điện Đỉnh cần >= 12 vành bánh răng hành tinh")

        # Kiểm định bánh răng gầm bệ TO HƠN (đường kính ngoài >= 13,5 m, dày >= 880 mm) & bánh răng cầu thang DÀY HƠN (>= 560 mm)
        for t_idx in range(4):
            for side in ("L", "R"):
                gb = self.gears[f"g_bay{side}_tier{t_idx}"]
                d_out_m = float(gb["module"]) * (int(gb["teeth"]) + 2) * 0.001
                self.assertGreaterEqual(d_out_m, 13.4, f"{gb['id']}: bánh răng dưới bệ chưa đủ to ({d_out_m:.2f} m < 13,4 m)")
                self.assertGreaterEqual(float(gb["thickness_mm"]), 880.0, f"{gb['id']}: bánh răng dưới bệ chưa đủ dày")
        pfw = self.gears["g_prow_flywheel"]
        self.assertGreaterEqual(float(pfw["module"]) * (int(pfw["teeth"]) + 2) * 0.001, 8.6, "Bánh đà mũi trước dưới bệ chưa đủ to")

        for gs in by_zone.get("cliff_gorge_train", []):
            self.assertGreaterEqual(
                float(gs["thickness_mm"]), 560.0,
                f"Bánh răng cầu thang {gs['id']} chưa đủ dày ({gs['thickness_mm']} mm < 560 mm)",
            )

        bob = self.raw.get("scissor_bobbing", {})
        self.assertGreaterEqual(float(bob.get("amp_m", 0.0)), 1.05, "Biên độ nhấp nhô Cụm Đền Giàn Cắt Kéo phải >= ±1,05 m (>= 2,1 m hành trình)")
        self.assertIsInstance(bob.get("cycles_per_idle"), int)
        self.assertGreaterEqual(int(bob.get("cycles_per_idle", 0)), 1)

    def test_03_all_gears_rotate_seamlessly_with_integer_turns(self):
        for gid, g in self.gears.items():
            turns = g.get("turns_per_idle")
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khít vòng lặp idle 0 giật")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng yên trong vòng lặp idle")
            self.assertGreaterEqual(int(g["teeth"]), 16)
            self.assertGreater(float(g["module"]), 14.0)

    def test_04_planetary_rings_and_stacked_gears_counter_rotate(self):
        pairs = [
            # Chồng đại bánh răng 4 tầng khoang trái & khoang phải hộp bệ thép:
            ("g_bayL_tier0", "g_bayL_tier1"),
            ("g_bayL_tier1", "g_bayL_tier2"),
            ("g_bayL_tier2", "g_bayL_tier3"),
            ("g_bayR_tier0", "g_bayR_tier1"),
            ("g_bayR_tier1", "g_bayR_tier2"),
            ("g_bayR_tier2", "g_bayR_tier3"),
            # Hệ bánh răng bàn xoay 2 trụ dưới Miếu Thấp Trước-Phải (ăn khớp trực tiếp cùng tầng & đan chiều giữa các tầng):
            ("g_lowshrine_front_0", "g_lowshrine_rear_0"),
            ("g_lowshrine_front_0", "g_lowshrine_front_1"),
            ("g_lowshrine_front_1", "g_lowshrine_front_2"),
            ("g_lowshrine_front_1", "g_lowshrine_rear_1"),
            # Chuỗi đại bánh răng truyền động liền mạch hẻm núi & thang cuốn:
            ("g_gorge_chain_0", "g_gorge_chain_1"),
            ("g_gorge_chain_2", "g_gorge_chain_3"),
            ("g_e3_0", "g_e3_1"),
            # 3 tầng vành bánh răng hành tinh đồng vàng trên Đại Tháp Shikhara S1:
            ("g_s1_podium_ring", "g_s1_waist_ring"),
            ("g_s1_waist_ring", "g_s1_neck_ring"),
        ]
        for a, b in pairs:
            self.assertIn(a, self.gears, f"Thiếu bánh răng {a}")
            self.assertIn(b, self.gears, f"Thiếu bánh răng {b}")
            self.assertLess(
                self.gears[a]["turns_per_idle"] * self.gears[b]["turns_per_idle"],
                0,
                f"Cặp vành/bánh răng {a} – {b} phải quay ngược chiều nhau",
            )

    def test_05_kalasha_astronomical_augers_lead_screws_and_pendulum_spec(self):
        self.assertIn("CW_pendulum", self.osc)
        self.assertGreaterEqual(int(self.osc["CW_pendulum"]["cycles_per_idle"]), 2)

        augers = self.raw.get("kalasha_augers", [])
        self.assertGreaterEqual(len(augers), 11, "Cần >= 11 chóp Kalasha mũi khoan thiên văn trên các tháp Shikhara & Mandapa")
        auger_by_id = {a["id"]: a for a in augers}
        for sp_id, ring_id in [
            ("S1", "g_s1_neck_ring"),
            ("S2", "g_spire_ring_S2"),
            ("S3", "g_spire_ring_S3"),
            ("S4", "g_spire_ring_S4"),
            ("S5", "g_spire_ring_S5"),
            ("S6", "g_spire_ring_S6"),
            ("L1", "g_spire_ring_L1"),
            ("L2", "g_spire_ring_L2"),
            ("L3", "g_spire_ring_L3"),
            ("LS", "g_spire_ring_LS"),
        ]:
            aid = f"CW_kalasha_auger_{sp_id}"
            self.assertIn(aid, auger_by_id, f"Thiếu chóp Kalasha mũi khoan {aid}")
            self.assertIn(ring_id, self.gears, f"Thiếu vành bánh răng hành tinh {ring_id}")
            t_aug = auger_by_id[aid]["turns_per_idle"]
            t_rng = self.gears[ring_id]["turns_per_idle"]
            self.assertIsInstance(t_aug, int)
            self.assertNotEqual(t_aug, 0)
            self.assertLess(t_aug * t_rng, 0, f"Chóp Kalasha {aid} và vành hành tinh {ring_id} phải xoay ngược chiều nhau")

        screws = self.raw.get("lead_screws", [])
        self.assertEqual(len(screws), 4, "Giàn cắt kéo Cụm Đền Trái phải có đủ 4 trục vít me thẳng đứng tự xoay")
        for sc in screws:
            self.assertIsInstance(sc["turns_per_idle"], int)
            self.assertNotEqual(sc["turns_per_idle"], 0)

    def test_06_closed_shikhara_discipline_and_anti_spoil(self):
        arch = self.raw.get("vedic_superstructure", {})
        self.assertTrue(arch.get("closed_shikhara_form", False), "Phải giữ nguyên phom tháp Shikhara đóng kín")
        self.assertTrue(arch.get("zero_blooming_petals", False), "Cấm xẻ mái cánh hoa")
        self.assertTrue(arch.get("zero_forced_crystals", False), "Cấm nhét tinh thể/quả cầu phát sáng khiên cưỡng")


if __name__ == "__main__":
    unittest.main()
