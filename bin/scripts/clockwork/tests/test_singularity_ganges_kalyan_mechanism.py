r"""Unit test TDD cho đặc tả cơ cấu thẩm mỹ Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan`, Chế độ C `horological_idle`).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\clockwork\tests -p "test_singularity_ganges_kalyan_mechanism.py" -v
"""

from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

SPEC = Path(
    r"E:\Akunarch\projects\singularity-ganges-kalyan\clockwork\singularity-ganges-kalyan.mechanism.json"
)


class TestSingularityGangesKalyanMechanism(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw.get("gears", [])}
        cls.osc = {o["part"]: o for o in cls.raw.get("oscillations", [])}
        cls.spinners = {s["part"]: s for s in cls.raw.get("spinners", [])}

    def test_horological_idle_mode_and_timing(self) -> None:
        self.assertEqual(self.raw.get("mode"), "horological_idle")
        self.assertEqual(self.raw.get("slug"), "singularity-ganges-kalyan")
        self.assertIn(self.raw.get("idle_duration_sec"), (4.0, 8.0))
        self.assertEqual(self.raw.get("fps"), 24)

    def test_all_five_forge_horological_zones_populated(self) -> None:
        by_zone: dict[str, list[dict]] = {}
        for g in self.gears.values():
            by_zone.setdefault(g.get("zone", ""), []).append(g)
        self.assertGreaterEqual(len(by_zone.get("left_chassis_bay", [])), 4, "Khoang bánh răng gầm trái cần >= 4 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("right_chassis_bay", [])), 6, "Khoang bánh răng gầm phải cần >= 6 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("anvil_cam_hammer", [])), 7, "Cụm đe 292 TCN + trục cam búa máy & bánh đà cần >= 7 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("furnace_bellows_drive", [])), 5, "Dàn bánh răng dẫn động ống bễ thổi lò Wootz cần >= 5 bánh răng")
        self.assertGreaterEqual(len(by_zone.get("workshop_superstructure", [])), 10, "Thượng tầng nhà chữ L mái giáp & cổ thụ cần >= 10 bánh răng")

    def test_all_gears_and_spinners_use_nonzero_integer_turns(self) -> None:
        for gid, g in self.gears.items():
            turns = g.get("turns_per_idle")
            self.assertIsInstance(turns, int, f"{gid}: turns_per_idle phải nguyên để khép vòng idle 0 giật")
            self.assertNotEqual(turns, 0, f"{gid}: bánh răng không được đứng im trong idle")
            self.assertGreaterEqual(g.get("teeth", 0), 16)
            self.assertGreaterEqual(g.get("module", 0.0), 16.0)
        for req_sp in (
            "CW_anvil_lead_screw_spinner",
            "CW_hammer_cam_spinner",
            "CW_crucible_stack_spinner",
            "CW_roof_exhaust_auger_0",
            "CW_roof_exhaust_auger_1",
        ):
            self.assertIn(req_sp, self.spinners, f"Thiếu cơ cấu xoay bắt buộc '{req_sp}'")
        for sp_name, sp in self.spinners.items():
            t = sp.get("turns_per_idle")
            self.assertIsInstance(t, int, f"{sp_name}: turns_per_idle phải nguyên")
            self.assertNotEqual(t, 0, f"{sp_name}: cơ cấu xoay không được đứng im")

    def test_adjacent_gears_counter_rotate(self) -> None:
        pairs = [
            ("g_left_0", "g_left_1"),
            ("g_left_1", "g_left_2"),
            ("g_right_0", "g_right_1"),
            ("g_right_1", "g_right_2"),
            ("g_right_2", "g_right_3"),
            ("g_right_3", "g_right_4"),
            ("g_anvil_upper", "g_anvil_mid"),
            ("g_anvil_front_main", "g_anvil_front_pinion"),
            ("g_camshaft_drive", "g_camshaft_idler"),
            ("g_bellows_main", "g_bellows_idler"),
            ("g_bellows_crank_L", "g_bellows_crank_R"),
            ("g_gable_L_main", "g_gable_L_pinion"),
            ("g_gable_R_main", "g_gable_R_pinion"),
            ("g_tree_crotch_0", "g_tree_crotch_1"),
        ]
        for a, b in pairs:
            self.assertIn(a, self.gears)
            self.assertIn(b, self.gears)
            self.assertLess(
                self.gears[a]["turns_per_idle"] * self.gears[b]["turns_per_idle"],
                0,
                f"Cặp bánh răng kề nhau {a} – {b} phải quay ngược chiều tự nhiên",
            )

    def test_periodic_oscillations_bellows_hammer_waves_and_boat(self) -> None:
        required_osc = (
            "CW_pendulum",
            "CW_trip_hammer_arm",
            "CW_anvil_rocker_link",
            "CW_forge_bellows_top_L",
            "CW_forge_bellows_top_R",
            "CW_ganges_wave_0",
            "CW_ganges_wave_1",
            "CW_ganges_wave_2",
            "CW_river_boat",
        )
        for part in required_osc:
            self.assertIn(part, self.osc, f"Thiếu dao động tuần hoàn cho '{part}'")
            cyc = self.osc[part]["cycles_per_idle"]
            self.assertIsInstance(cyc, int)
            self.assertGreaterEqual(cyc, 1)

        # Hai ống bễ thổi lò phải ép-nâng lệch pha nhau ~180° để thổi gió liên tục cho lò thép Wootz
        b_l = self.osc["CW_forge_bellows_top_L"]
        b_r = self.osc["CW_forge_bellows_top_R"]
        d_phase = abs(float(b_r["phase_rad"]) - float(b_l["phase_rad"]))
        self.assertAlmostEqual(d_phase, math.pi, delta=0.15, msg="Đôi ống bễ thổi lò phải lệch pha ~180°")

        # 3 lớp sóng đồng sông Hằng phải trượt lệch pha 120° mượt mà
        p0 = float(self.osc["CW_ganges_wave_0"]["phase_rad"])
        p1 = float(self.osc["CW_ganges_wave_1"]["phase_rad"])
        p2 = float(self.osc["CW_ganges_wave_2"]["phase_rad"])
        self.assertGreater(abs(p1 - p0), 1.5)
        self.assertGreater(abs(p2 - p1), 1.5)


if __name__ == "__main__":
    unittest.main()
