"""Flycam 1.3–1.5, 1.7: va chạm tổng quát (lọc lưới), tiêu cự + roll từng khung, giữ khung chủ thể, chấm luật quay."""

from __future__ import annotations

import math
import sys
import time
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "world"))
import flycam as FC  # noqa: E402
import flycam_scene as SC  # noqa: E402
import world_heightmap as WH  # noqa: E402
import world_layout as L  # noqa: E402

HM = WH.load(L.WORLD_DIR / "data" / "heightmap_2m.npz")
HOUSES = L.attach_bounds()


def world_ctx(extra=()):
    scene = SC.world_scene(HM, HOUSES, db_path=Path("khong_co.db"))
    scene["items"].extend(extra)
    return FC.Ctx.from_scene(scene, hm=HM), scene


class FlycamCollisionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx, cls.scene = world_ctx()

    def test_user_item_on_path_lifts_camera(self):
        # khối 30x30x40 m giữa đồng (gần làng Eryndor), đường bay ngang qua ở 20 m trên mặt đất
        x, y = 470.0, -330.0
        g = WH.sample(HM, x, y)
        it = SC.make_item("user:khoi", "Khối anh đặt", "user", x, y, 15, 15, g, g + 40)
        ctx, _ = world_ctx([it])
        spec = {"duration_sec": 4, "fps": 24, "min_agl": 8, "min_house_gap": 5,
                "waypoints": [{"pos": [x - 150, y, g + 20], "look": [x + 300, y, g + 20]}, {"pos": [x + 150, y, g + 20], "look": [x + 300, y, g + 20]}]}
        res = FC.solve_spec(spec, ctx)
        self.assertGreater(res["report"]["lift_passes"], 0)
        gaps = [ctx.min_gap(np.array(f["pos"]))[0] for f in res["frames"]]
        self.assertGreaterEqual(min(gaps), 4.99)
        self.assertEqual(res["report"]["penetrating_frames"], 0)

    def test_500_fake_boxes_eryndor_under_5s(self):
        rng = np.random.default_rng(7)
        extra = []
        for k in range(500):
            x, y = rng.uniform(-1300, 1300, 2)
            g = WH.sample(HM, x, y)
            extra.append(SC.make_item(f"user:gia{k}", "hộp giả", "user", x, y, 3, 3, g, g + 6, rot_deg=float(rng.uniform(0, 90))))
        ctx, _ = world_ctx(extra)
        import json

        spec = json.loads((L.WORLD_DIR / "flycam" / "eryndor_test.json").read_text(encoding="utf-8"))
        t0 = time.perf_counter()
        res = FC.solve_spec(spec, ctx)
        dt = time.perf_counter() - t0
        self.assertLess(dt, 5.0, f"giải mất {dt:.2f} s")
        self.assertEqual(res["report"]["frames"], 384)

    def test_old_solve_signature_unchanged(self):
        import json

        spec = json.loads((L.WORLD_DIR / "flycam" / "eryndor_test.json").read_text(encoding="utf-8"))
        res = FC.solve(spec, HM, HOUSES)
        self.assertEqual(res["report"]["lift_passes"], 0)
        self.assertEqual(res["report"]["occluded_frames"], 0)
        self.assertAlmostEqual(res["frames"][0]["lens_mm"], 38.6, delta=0.05)
        self.assertEqual(res["frames"][0]["fov_deg"], 50.0)
        self.assertEqual(res["frames"][0]["roll_deg"], 0.0)


class FlycamLensRollFramingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx, cls.scene = world_ctx()
        cls.tower = SC.find_item(cls.scene, "e1a")

    def test_per_waypoint_lens_and_roll_interpolate(self):
        c = np.array(self.tower["center"])
        spec = {"duration_sec": 4, "fps": 24, "min_agl": 8, "min_house_gap": 5, "roll_intent": True,
                "waypoints": [{"pos": [c[0], c[1] - 200, c[2] + 60], "look": list(c), "lens_mm": 24, "roll_deg": 0},
                              {"pos": [c[0] + 100, c[1] - 180, c[2] + 60], "look": list(c), "lens_mm": 50, "roll_deg": 20}]}
        res = FC.solve_spec(spec, self.ctx)
        f = res["frames"]
        self.assertAlmostEqual(f[0]["lens_mm"], 24, delta=0.01)
        self.assertAlmostEqual(f[-1]["lens_mm"], 50, delta=0.01)
        self.assertAlmostEqual(f[-1]["roll_deg"], 20, delta=0.01)
        lens = [x["lens_mm"] for x in f]
        self.assertTrue(all(b >= a - 1e-9 for a, b in zip(lens, lens[1:])), "tiêu cự đi một chiều, không nảy")
        t = res["three_frames"][len(f) // 2]
        self.assertIn("lens_mm", t)
        self.assertIn("roll_deg", t)
        # fov_deg vẫn là góc NGANG của tiêu cự khung đó (tương thích Blender cũ)
        self.assertAlmostEqual(f[0]["fov_deg"], 73.74, delta=0.05)

    def test_dolly_zoom_keeps_subject_size_within_5pct(self):
        c = np.array(self.tower["center"])
        fr = np.array(self.tower["front"] + [0.0])
        p0 = c + fr * 120 + [0, 0, 10]
        p1 = c + fr * 260 + [0, 0, 22]
        spec = {"duration_sec": 6, "fps": 24, "min_agl": 8, "min_house_gap": 5, "lens_keep_size": True,
                "waypoints": [{"pos": list(p0), "lens_mm": 24}, {"pos": list(p1)}],
                "aim": [{"w": 0, "point": list(c), "screen": [0, 0], "id": "e1a", "name": "Tháp", "radius": 20}]}
        res = FC.solve_spec(spec, self.ctx)
        sizes = []
        for f in res["frames"]:
            d = math.dist(f["pos"], c)
            sizes.append(f["lens_mm"] / d)  # cỡ trên màn hình ∝ tiêu cự / khoảng cách
        self.assertLess((max(sizes) - min(sizes)) / min(sizes), 0.05)
        self.assertGreater(res["frames"][-1]["lens_mm"], 1.8 * 24)

    def test_orbit_360_keeps_subject_on_third_line(self):
        c = np.array(self.tower["center"])
        r = 150.0
        wps = [{"pos": [c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + 70]} for a in np.linspace(0, 2 * math.pi, 13)]
        spec = {"duration_sec": 16, "fps": 24, "min_agl": 8, "min_house_gap": 5, "lens_mm": 35,
                "waypoints": wps, "aim": [{"w": 0, "point": list(c), "screen": [-1 / 3, 0], "id": "e1a", "name": "Tháp", "radius": 20}]}
        res = FC.solve_spec(spec, self.ctx)
        rep = res["report"]
        self.assertEqual(rep["subject_in_frame_pct"], 100.0)
        self.assertLess(rep["framing_err_pct"], 3.0)
        self.assertLess(rep["max_horizon_roll_deg"], 0.01)
        for key in ("max_screen_speed_degps", "hold_start_s", "hold_end_s"):
            self.assertIn(key, rep)
        # kiểm độc lập: chiếu tâm tháp bằng phép chiếu Blender
        for f in res["frames"][::37]:
            x, _y = FC.project_point(f, c)
            self.assertAlmostEqual(x, -1 / 3, delta=0.06)

    def test_hold_timing_static_start_and_end(self):
        c = np.array(self.tower["center"])
        spec = {"duration_sec": 8, "fps": 24, "min_agl": 8, "min_house_gap": 5, "timing": {"hold": [0.5, 0.5], "curve": "smooth"},
                "waypoints": [{"pos": [c[0] - 50, c[1] - 200, c[2] + 80]}, {"pos": [c[0] + 50, c[1] - 200, c[2] + 80]}],
                "aim": [{"w": 0, "point": list(c), "screen": [0, 0], "id": "e1a", "name": "Tháp", "radius": 20}]}
        res = FC.solve_spec(spec, self.ctx)
        rep = res["report"]
        self.assertEqual(rep["frames"], 192)
        self.assertGreaterEqual(rep["hold_start_s"], 0.45)
        self.assertGreaterEqual(rep["hold_end_s"], 0.45)
        self.assertLessEqual(rep["max_accel_mps2"], 15.0)


class FlycamRulesTest(unittest.TestCase):
    """1.7 tự phá từng luật -> bắt đúng loại (cứng / mềm) + lời tiếng Việt có khoảng giây."""

    @classmethod
    def setUpClass(cls):
        cls.ctx, cls.scene = world_ctx()
        cls.tower = SC.find_item(cls.scene, "e1a")
        cls.c = np.array(cls.tower["center"])

    def aim(self, screen=(0, 0)):
        return [{"w": 0, "point": list(self.c), "screen": list(screen), "id": "e1a", "name": "Tháp Đồng Hồ Eryndor", "radius": 20}]

    def rules(self, res):
        return {v["rule"]: v for v in res["violations"]}

    def test_clean_shot_has_no_hard_violation(self):
        c = self.c
        spec = {"duration_sec": 8, "fps": 24, "timing": {"hold": [0.5, 0.5]}, "lens_mm": 35,
                "waypoints": [{"pos": [c[0] - 150, c[1] - 220, c[2] + 70]}, {"pos": [c[0] + 150, c[1] - 220, c[2] + 70]}], "aim": self.aim()}
        res = FC.solve_spec(spec, self.ctx)
        self.assertEqual([v for v in res["violations"] if v["hard"]], [])

    def test_occluded_by_hill_is_hard(self):
        # máy sau lưng đồi phía tây bắc tháp, thấp: đất chắn tầm nhìn
        best = None
        for a in np.linspace(0, 2 * math.pi, 72, endpoint=False):
            for d in (250, 350, 450, 600):
                p = self.c + np.array([math.cos(a) * d, math.sin(a) * d, 0])
                p[2] = WH.sample(HM, p[0], p[1]) + 9
                if FC.los_blocked(HM, p, self.c):
                    best = p
                    break
            if best is not None:
                break
        self.assertIsNotNone(best, "không tìm được chỗ đồi che để tự phá")
        spec = {"duration_sec": 3, "fps": 24, "timing": {"hold": [0.5, 0.5]},
                "waypoints": [{"pos": list(best)}, {"pos": list(best + [1, 1, 0])}], "aim": self.aim()}
        r = self.rules(FC.solve_spec(spec, self.ctx))
        self.assertIn("occluded", r)
        self.assertTrue(r["occluded"]["hard"])
        self.assertRegex(r["occluded"]["msg"], r"^giây \d+,\d–\d+,\d: .*che")

    def test_subject_out_of_frame_is_hard(self):
        c = self.c
        spec = {"duration_sec": 4, "fps": 24, "lens_mm": 85,
                "waypoints": [{"pos": [c[0], c[1] - 300, c[2] + 60], "look": [c[0] + 400, c[1] - 300, c[2] + 60]},
                              {"pos": [c[0] + 10, c[1] - 300, c[2] + 60], "look": [c[0] + 400, c[1] - 300, c[2] + 60]}],
                "subject_check": self.aim()}
        r = self.rules(FC.solve_spec(spec, self.ctx))
        self.assertTrue(r["out_of_frame"]["hard"])

    def test_penetration_is_hard_when_lift_disabled(self):
        c = self.c
        spec = {"duration_sec": 3, "fps": 24, "no_lift": True,
                "waypoints": [{"pos": [c[0] - 40, c[1], c[2]]}, {"pos": [c[0] + 40, c[1], c[2]]}],
                "aim": [{"w": 0, "point": [c[0] + 300, c[1], c[2]], "screen": [0, 0], "id": "x", "name": "xa", "radius": 5}]}
        col = [v for v in FC.solve_spec(spec, self.ctx)["violations"] if v["rule"] == "collision"]
        self.assertTrue(col and all(v["hard"] for v in col))
        self.assertTrue(any("Tháp Đồng Hồ Eryndor" in v["msg"] for v in col), [v["msg"] for v in col])

    def test_soft_rules_horizon_speed_hold(self):
        c = self.c
        spec = {"duration_sec": 3, "fps": 24, "lens_mm": 35,
                "waypoints": [{"pos": [c[0] - 60, c[1] - 120, c[2] + 40], "roll_deg": 8}, {"pos": [c[0] + 260, c[1] + 20, c[2] + 40], "roll_deg": 8}],
                "aim": self.aim()}
        r = self.rules(FC.solve_spec(spec, self.ctx))
        for k in ("horizon", "too_fast", "no_hold"):
            self.assertIn(k, r)
            self.assertFalse(r[k]["hard"], k)

    def test_pin_named_in_violation(self):
        c = self.c
        spec = {"duration_sec": 4, "fps": 24, "no_lift": True, "timing": {"hold": [0.5, 0.5]},
                "waypoints": [{"pos": [c[0] - 300, c[1] - 200, c[2] + 80]}, {"pos": list(c), "pin": 1}, {"pos": [c[0] + 300, c[1] - 200, c[2] + 80]}],
                "aim": [{"w": 0, "point": [c[0], c[1] + 500, c[2]], "screen": [0, 0], "id": "x", "name": "xa", "radius": 5}]}
        col = [v for v in FC.solve_spec(spec, self.ctx)["violations"] if v["rule"] == "collision"]
        self.assertTrue(any("do điểm ghim số 1" in v["msg"] and v["pin"] == 1 for v in col), [v["msg"] for v in col])


if __name__ == "__main__":
    unittest.main()
