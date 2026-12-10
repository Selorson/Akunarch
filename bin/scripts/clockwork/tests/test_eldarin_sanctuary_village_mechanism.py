r"""Kiểm định đặc tả cơ cấu thẩm mỹ Cao Nguyên Ánh Sáng & Thánh Thôn Cổ Thụ Eldarin
(A2 Chế độ C 1:1 ảnh gốc — `eldarin-sanctuary-village.mechanism.json`).

Chạy:
  python -m unittest discover -s E:\Akunarch\bin\scripts\clockwork\tests -p "test_eldarin_sanctuary_village_mechanism.py" -v
"""

from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

SPEC = Path(
    r"E:\Akunarch\projects\eldarin-sanctuary-village\clockwork\eldarin-sanctuary-village.mechanism.json"
)


class TestEldarinSanctuaryVillageMechanism(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw.get("gears", [])}
        cls.osc = {o["part"]: o for o in cls.raw.get("oscillations", [])}
        cls.spinners = {s["part"]: s for s in cls.raw.get("spinners", [])}

    def test_horological_idle_mode_and_timing(self) -> None:
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "eldarin-sanctuary-village")
        self.assertIn(self.raw.get("idle_duration_sec"), (4.0, 8.0))
        self.assertEqual(self.raw.get("fps"), 24)

    def test_all_six_horological_zones_populated(self) -> None:
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g.get("zone", ""), []).append(g)
        self.assertGreaterEqual(len(by_zone.get("chassis_deck", [])), 10, "Thiếu vành răng đế chữ D & bánh răng âm mặt sàn")
        self.assertGreaterEqual(len(by_zone.get("stair_cascade", [])), 14, "Cầu thang bánh răng chữ S + hốc gầm cổng cần >= 14 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("portal_turntable", [])), 3, "Bệ Cổng vòm cần cặp vành bánh răng hành tinh & mặt số thiên văn")
        self.assertGreaterEqual(len(by_zone.get("tree_drum", [])), 24, "Trống cơ khí gốc cây cần vành răng vương miện + 20 bánh lồng 2 lớp + 4 bánh đại thác trên")
        self.assertGreaterEqual(len(by_zone.get("gorge_vault", [])), 11, "Hẻm thác dưới cần đủ 5 guồng thác nước nối bậc + bánh hốc trái/phải + 3 đại bánh hầm phải")
        self.assertGreaterEqual(len(by_zone.get("canopy_superstructure", [])), 18, "Tán cây cổ thụ 360° & thượng tầng cần >= 18 bánh răng")

    def test_all_five_stepped_waterwheel_rollers_present(self) -> None:
        for wid in ("g_roller_0", "g_roller_1", "g_roller_2", "g_roller_fr_0", "g_roller_fr_1"):
            self.assertIn(wid, self.gears, f"Thiếu guồng thác nước nối bậc '{wid}'")
            self.assertEqual(self.gears[wid]["style"], "turbine_roller")

    def test_all_gears_and_spinners_use_nonzero_integer_turns(self) -> None:
        for gid, g in self.gears.items():
            turns = g.get("turns_per_idle")
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khép vòng idle 0 giật")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng im trong idle")
            self.assertGreaterEqual(g.get("teeth", 0), 14)
            self.assertGreater(g.get("module", 0.0), 18.0)
        self.assertGreaterEqual(len(self.spinners), 6, "Thiếu các trục cơ cấu xoay thượng tầng")
        self.assertNotIn("CW_winding_key", self.spinners, "Đã xóa chìa khóa dây cót theo yêu cầu để không khuất gốc cây khi xoay 360°")
        for sp_name, sp in self.spinners.items():
            t = sp.get("turns_per_idle")
            self.assertIsInstance(t, int, f"{sp_name}: turns_per_idle phải nguyên")
            self.assertNotEqual(t, 0, f"{sp_name}: cơ cấu xoay không được đứng im")

    def test_adjacent_gears_counter_rotate(self) -> None:
        pairs = [
            ("g_stair_0", "g_stair_1"),
            ("g_stair_1", "g_stair_2"),
            ("g_stair_5", "g_stair_6"),
            ("g_stair_10", "g_stair_11"),
            ("g_portal_ring_lower", "g_portal_ring_upper"),
            ("g_upper_terrace_ring", "g_upper_terrace_ring_lower"),
            ("g_drum_cage_0", "g_drum_cage_1"),
            ("g_drum_cage_1", "g_drum_cage_2"),
            ("g_upper_wheel_0", "g_upper_wheel_1"),
            ("g_upper_wheel_1", "g_upper_wheel_2"),
            ("g_gorge_left_main", "g_gorge_left_pinion"),
            ("g_vault_giant", "g_vault_front_pinion"),
            ("g_deck_front_left", "g_deck_front_right"),
        ]
        for a, b in pairs:
            self.assertIn(a, self.gears)
            self.assertIn(b, self.gears)
            self.assertLess(
                self.gears[a]["turns_per_idle"] * self.gears[b]["turns_per_idle"],
                0,
                f"Cặp bánh răng ăn khớp/kề nhau {a} – {b} phải quay ngược chiều tự nhiên",
            )

    def test_periodic_oscillations_seamless(self) -> None:
        for part in ("CW_pendulum", "CW_portal_bell", "CW_s_stream_wave_0", "CW_s_stream_wave_1", "CW_rowboat"):
            self.assertIn(part, self.osc, f"Thiếu dao động tuần hoàn cho {part}")
            cyc = self.osc[part]["cycles_per_idle"]
            self.assertIsInstance(cyc, int)
            self.assertGreaterEqual(cyc, 1)
        w0 = self.osc["CW_s_stream_wave_0"]
        w1 = self.osc["CW_s_stream_wave_1"]
        self.assertNotAlmostEqual(
            w0["amp_z_m"] * math.cos(w0.get("phase_rad", 0.0)),
            w1["amp_z_m"] * math.cos(w1.get("phase_rad", 0.0)),
            places=3,
        )

    def test_compound_staircase_and_gorge_gear_meshing_kinematics(self) -> None:
        # 1) Kiểm định 11 cặp truyền động cầu thang bánh răng kép: bánh lớn bậc dưới (32 răng) ăn khớp chính xác với bánh nhỏ bên dưới bánh lớn bậc trên (16 răng)!
        for i in range(1, 12):
            g_prev_large = self.gears[f"g_stair_{i - 1}"]
            g_sub = self.gears[f"g_stair_sub_{i}"]
            g_cur_large = self.gears[f"g_stair_{i}"]

            self.assertEqual(g_prev_large["module"], g_sub["module"])
            self.assertGreater(g_cur_large["teeth"], g_sub["teeth"], "Bánh răng dưới phải nhỏ hơn bánh răng mặt bậc trên")
            # Cùng cao độ Z ở mặt phẳng ăn khớp và bánh nhỏ nằm ngay bên dưới bánh lớn cùng trục XY
            self.assertAlmostEqual(g_prev_large["center_m"][2], g_sub["center_m"][2], places=4)
            self.assertAlmostEqual(g_sub["center_m"][0], g_cur_large["center_m"][0], places=5)
            self.assertAlmostEqual(g_sub["center_m"][1], g_cur_large["center_m"][1], places=5)
            self.assertLess(g_sub["center_m"][2], g_cur_large["center_m"][2] - 0.30)

            d_xy = math.hypot(
                g_sub["center_m"][0] - g_prev_large["center_m"][0],
                g_sub["center_m"][1] - g_prev_large["center_m"][1],
            )
            expected_d = 0.001 * g_sub["module"] * 0.5 * (g_prev_large["teeth"] + g_sub["teeth"])
            self.assertAlmostEqual(d_xy, expected_d, delta=0.001, msg=f"Lệch khoảng cách ăn khớp bậc {i - 1} -> {i}")

            # Khóa đúng chiều quay ăn khớp ngoài (Z_A * turns_A + Z_B * turns_B == 0) và 2 bánh cùng trục đứng quay cùng chiều!
            self.assertEqual(
                g_prev_large["teeth"] * g_prev_large["turns_per_idle"] + g_sub["teeth"] * g_sub["turns_per_idle"],
                0,
                f"Sai tỷ số / chiều quay ăn khớp tại bậc thang {i - 1} -> g_stair_sub_{i}",
            )
            self.assertGreater(
                g_sub["turns_per_idle"] * g_cur_large["turns_per_idle"],
                0,
                f"Hai bánh răng cùng trục đứng thứ {i} phải quay cùng chiều!",
            )

        # 2) Kiểm định cụm 3 bánh răng truyền động hốc vách trái thác dưới ăn khớp thật 100%
        for a_id, b_id in (("g_gorge_left_drive", "g_gorge_left_main"), ("g_gorge_left_main", "g_gorge_left_pinion")):
            ga, gb = self.gears[a_id], self.gears[b_id]
            self.assertEqual(ga["module"], gb["module"])
            dist_3d = math.dist(ga["center_m"], gb["center_m"])
            exp_d = 0.001 * ga["module"] * 0.5 * (ga["teeth"] + gb["teeth"])
            self.assertAlmostEqual(dist_3d, exp_d, delta=0.001, msg=f"Cặp bánh hốc thác {a_id} - {b_id} chưa ăn khớp sát răng")
            self.assertEqual(ga["teeth"] * ga["turns_per_idle"] + gb["teeth"] * gb["turns_per_idle"], 0)

    def test_gear_budget(self) -> None:
        self.assertGreaterEqual(len(self.gears), 70)
        self.assertLessEqual(len(self.gears), 115)


if __name__ == "__main__":
    unittest.main()
