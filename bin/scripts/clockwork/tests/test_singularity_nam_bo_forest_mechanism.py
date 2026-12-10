r"""Kiểm định đặc tả cơ cấu thẩm mỹ E2 Nam Bộ (`singularity-nam-bo-forest` / `e2_nambo_wild_cavern`,
Chế độ C 1:1 ảnh gốc — `singularity-nam-bo-forest.mechanism.json`).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\clockwork\tests -p "test_singularity_nam_bo_forest_mechanism.py" -v
"""

from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

SPEC = Path(
    r"E:\Akunarch\projects\singularity-nam-bo-forest\clockwork\singularity-nam-bo-forest.mechanism.json"
)


class TestSingularityNamBoForestMechanism(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw.get("gears", [])}
        cls.osc = {o["part"]: o for o in cls.raw.get("oscillations", [])}
        cls.spinners = {s["part"]: s for s in cls.raw.get("spinners", [])}

    def test_horological_idle_mode_and_timing(self) -> None:
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "singularity-nam-bo-forest")
        self.assertIn(self.raw.get("idle_duration_sec"), (4.0, 8.0))
        self.assertEqual(self.raw.get("fps"), 24)

    def test_all_six_horological_zones_populated(self) -> None:
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g.get("zone", ""), []).append(g)
        self.assertGreaterEqual(len(by_zone.get("left_chassis", [])), 10, "Khoang gầm trái cần >= 10 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("prow_stream", [])), 9, "Mũi hộp thép + guồng thác + 7 cam đá suối cần >= 9 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("right_chassis", [])), 6, "Khoang gầm phải 3 hốc cần >= 6 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("cliff_alcove", [])), 3, "Hốc vách đá bên trái Đại thụ cần cụm >= 3 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("cavern_augers", [])), 16, "Lòng hang cần 2 cặp bánh răng vách + >= 12 đốt bánh răng mũi khoan trần")
        self.assertGreaterEqual(len(by_zone.get("dau_rai_tree", [])), 5, "Thân & chạc cành Đại thụ Dầu Rái cần >= 5 bánh răng hoa thị đồng")

    def test_all_gears_and_spinners_use_nonzero_integer_turns(self) -> None:
        for gid, g in self.gears.items():
            turns = g.get("turns_per_idle")
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải là số nguyên để khép vòng idle 0 giật")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng im trong idle")
            self.assertGreaterEqual(g.get("teeth", 0), 14)
            self.assertGreater(g.get("module", 0.0), 18.0)

        self.assertGreaterEqual(len(self.spinners), 16, "Thiếu các mũi khoan thạch nhũ và luồng thác xoay")
        for i in range(14):
            self.assertIn(f"CW_ceiling_auger_{i}", self.spinners, f"Thiếu mũi khoan thạch nhũ CW_ceiling_auger_{i}")
        for sp_name, sp in self.spinners.items():
            t = sp.get("turns_per_idle")
            self.assertIsInstance(t, int, f"{sp_name}: turns_per_idle phải nguyên")
            self.assertNotEqual(t, 0, f"{sp_name}: cơ cấu xoay không được đứng im")

    def test_left_chassis_gear_train_meshing_and_counter_rotation(self) -> None:
        # Kiểm chuỗi bánh răng gầm trước-trái ăn khớp khoảng cách tâm chính xác và quay ngược chiều nhau
        chain = [
            "g_left_train_0",
            "g_left_train_1",
            "g_left_train_2",
            "g_left_train_3",
            "g_left_train_4",
            "g_left_train_big",
        ]
        for a_id, b_id in zip(chain[:-1], chain[1:]):
            ga, gb = self.gears[a_id], self.gears[b_id]
            self.assertEqual(ga["module"], gb["module"])
            dist_3d = math.dist(ga["center_m"], gb["center_m"])
            exp_d = 0.001 * ga["module"] * 0.5 * (ga["teeth"] + gb["teeth"])
            self.assertAlmostEqual(dist_3d, exp_d, delta=0.04, msg=f"Cặp bánh gầm trái {a_id}-{b_id} lệch tâm ăn khớp")
            self.assertLess(
                ga["turns_per_idle"] * gb["turns_per_idle"],
                0,
                f"Cặp bánh gầm trái {a_id}-{b_id} phải quay ngược chiều nhau",
            )

        extra_pairs = [
            ("g_left_bay0_wheel", "g_left_bay0_pinion"),
            ("g_prow_corner_flat", "g_prow_corner_sub"),
            ("g_right_bay1_flat_lo", "g_right_bay1_flat_hi"),
            ("g_right_bay2_flat_lo", "g_right_bay2_flat_hi"),
            ("g_cliff_alcove_main", "g_cliff_alcove_pinion"),
            ("g_cave_wall_left", "g_cave_wall_left_hi"),
            ("g_cave_wall_right", "g_cave_wall_right_hi"),
        ]
        for a_id, b_id in extra_pairs:
            self.assertLess(self.gears[a_id]["turns_per_idle"] * self.gears[b_id]["turns_per_idle"], 0)

    def test_seven_cam_horn_stones_and_three_stream_waves_oscillate_seamlessly(self) -> None:
        self.assertIn("CW_pendulum", self.osc)
        for wi in range(3):
            wk = f"CW_stream_wave_{wi}"
            self.assertIn(wk, self.osc)
            self.assertIsInstance(self.osc[wk]["cycles_per_idle"], int)
            self.assertGreaterEqual(self.osc[wk]["cycles_per_idle"], 1)

        phases = []
        cam_ys = []
        for si in range(7):
            sk = f"CW_horn_stone_{si}"
            self.assertIn(sk, self.osc, f"Thiếu cơ cấu cam nhún cho phiến đá thứ {si}")
            self.assertIn(f"g_stone_cam_{si}", self.gears, f"Thiếu bánh răng cam dưới phiến đá thứ {si}")
            cam_ys.append(float(self.gears[f"g_stone_cam_{si}"]["center_m"][1]))
            cyc = self.osc[sk]["cycles_per_idle"]
            self.assertIsInstance(cyc, int)
            self.assertGreaterEqual(cyc, 1)
            phases.append(round(float(self.osc[sk]["phase_rad"]), 3))
        self.assertEqual(len(set(phases)), 7, "7 phiến đá cơ cấu cam phải lệch pha nhau tạo nhịp sóng chạy tự nhiên")
        self.assertGreaterEqual(cam_ys[0], -1.20, "Viên đá #0 phải bắt đầu ngay trước thác cửa hang như Bản thật")
        self.assertLessEqual(cam_ys[-1], -13.80, "Viên đá #6 phải vươn ra vũng suối tiền cảnh như Bản thật")
        for y_prev, y_next in zip(cam_ys[:-1], cam_ys[1:]):
            self.assertGreater(y_prev, y_next, "7 bánh răng cam & phiến đá phải xếp nối tiếp từ cửa hang đi ra ngoài")

    def test_gear_budget(self) -> None:
        self.assertGreaterEqual(len(self.gears), 48)
        self.assertLessEqual(len(self.gears), 85)


if __name__ == "__main__":
    unittest.main()
