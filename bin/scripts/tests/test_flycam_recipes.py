"""Flycam 1.6 + 1.8: 10 công thức quay (thế giới + dự án lẻ), bản đặt hàng (khuôn JSON chung) + điểm ghim."""

from __future__ import annotations

import json
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "world"))
import flycam as FC  # noqa: E402
import flycam_recipes as R  # noqa: E402
import flycam_scene as SC  # noqa: E402
import world_heightmap as WH  # noqa: E402
import world_layout as L  # noqa: E402

HM = WH.load(L.WORLD_DIR / "data" / "heightmap_2m.npz")
HOUSES = L.attach_bounds()
WORLD = SC.world_scene(HM, HOUSES, db_path=Path("khong_co.db"))
WCTX = FC.Ctx.from_scene(WORLD, hm=HM)
PROJ = SC.load_scene("project:eryndor-clocktower-concept")
PCTX = FC.Ctx.from_scene(PROJ)

WORLD_SUBJECT = {rid: "e1a" for rid in R.RECIPES}
WORLD_SUBJECT["long_take"] = ["e1a", "e1b"]


def hard(res):
    return [v["msg"] for v in res["violations"] if v["hard"]]


class RecipeLibraryTest(unittest.TestCase):
    def test_ten_recipes_with_vietnamese_meta(self):
        self.assertEqual(len(R.RECIPES), 10)
        for rid, r in R.RECIPES.items():
            self.assertTrue(r.name_vi and r.feel_vi and r.inspiration, rid)
            for p, spec in r.params.items():
                self.assertEqual(set(spec), {"default", "min", "max", "vi"}, f"{rid}.{p}")
                self.assertLessEqual(spec["min"], spec["default"])
                self.assertLessEqual(spec["default"], spec["max"])

    def test_library_json_for_prompt(self):
        lib = R.library()
        self.assertEqual(len(lib["recipes"]), 10)
        self.assertTrue(any("chân trời" in x.lower() for x in lib["rules"]))
        json.dumps(lib, ensure_ascii=False)


class RecipeWorldTest(unittest.TestCase):
    """Mỗi công thức trên Eryndor (thế giới): đúng số giây, 0 xuyên khối, 0 bị che, chủ thể trong khung 100 %."""

    def check(self, rid, dur=8.0, subject=None, **params):
        order = {"recipe": rid, "subject": subject or WORLD_SUBJECT[rid], "duration_sec": dur, "params": params}
        t0 = time.perf_counter()
        res = R.solve_order(order, WORLD, WCTX)
        dt = time.perf_counter() - t0
        rep = res["report"]
        self.assertEqual(rep["frames"], round(dur * 24), rid)
        self.assertEqual(rep["penetrating_frames"], 0, f"{rid}: {hard(res)}")
        self.assertEqual(rep["occluded_frames"], 0, f"{rid}: {hard(res)}")
        self.assertEqual(rep["subject_in_frame_pct"], 100.0, f"{rid}: {hard(res)}")
        self.assertEqual(hard(res), [], rid)
        self.assertLess(dt, 8.0, f"{rid} giải {dt:.1f} s")
        return res

    def test_orbit(self):
        res = self.check("orbit", 10)
        self.assertLess(res["report"]["framing_err_pct"], 3.0)

    def test_orbit_360(self):
        self.check("orbit", 16, arc_deg=360)

    def test_hero_reveal(self):
        self.check("hero_reveal", 8)

    def test_symmetric_push(self):
        self.check("symmetric_push", 8)

    def test_low_giant(self):
        res = self.check("low_giant", 8)
        self.assertLess(res["frames"][0]["pos"][2] - WH.sample(HM, *res["frames"][0]["pos"][:2]), 12.0, "máy phải thấp")

    def test_skim_rise(self):
        self.check("skim_rise", 8)

    def test_pull_back_reveal(self):
        self.check("pull_back_reveal", 10)

    def test_dolly_zoom(self):
        res = self.check("dolly_zoom", 6)
        lr = res["report"]["lens_mm_range"]
        self.assertGreater(lr[1] / lr[0], 1.6)

    def test_top_down_spin(self):
        res = self.check("top_down_spin", 10)
        self.assertGreater(res["report"]["max_horizon_roll_deg"], 20)
        self.assertFalse(any(v["rule"] == "horizon" for v in res["violations"]), "roll có chủ ý không bị phạt")

    def test_long_take_two_places(self):
        self.check("long_take", 24)

    def test_long_take_through_tunnel(self):
        res = self.check("long_take", 30, subject=["e8a", "ham_khu9"])
        self.assertGreater(res["report"]["tunnel_frames"], 100)
        self.assertEqual(res["report"]["tunnel_violations"], 0)

    def test_parallax_truck(self):
        self.check("parallax_truck", 8)


class RecipeProjectTest(unittest.TestCase):
    """Dự án lẻ (Tháp Eryndor bản thật): mọi công thức (trừ cú máy dài nhiều nơi) giải sạch."""

    def test_all_recipes_on_project(self):
        for rid in R.RECIPES:
            subj = ["node:ER_base_wall", "model"] if rid == "long_take" else "model"
            res = R.solve_order({"recipe": rid, "subject": subj, "duration_sec": 8}, PROJ, PCTX)
            rep = res["report"]
            with self.subTest(rid=rid):
                self.assertEqual(rep["frames"], 192)
                self.assertEqual(rep["penetrating_frames"], 0, hard(res))
                self.assertEqual(rep["subject_in_frame_pct"], 100.0, hard(res))
                self.assertEqual(hard(res), [])


class OrderAndPinTest(unittest.TestCase):
    def test_schema_file_lists_all_recipes(self):
        sch = json.loads(R.SCHEMA_PATH.read_text(encoding="utf-8"))
        self.assertEqual(set(sch["$defs"]["order"]["properties"]["recipe"]["enum"]), set(R.RECIPES))
        self.assertEqual(sch["properties"]["options"]["maxItems"], 3)

    def test_validate_reports_vietnamese_errors(self):
        errs, _ = R.validate_order({"recipe": "bay_lung_tung", "subject": "không có", "duration_sec": 0.5}, WORLD)
        joined = " | ".join(errs)
        self.assertIn("công thức", joined)
        self.assertIn("chủ thể", joined)
        self.assertIn("số giây", joined)

    def test_params_clamped_with_note(self):
        errs, order = R.validate_order({"recipe": "orbit", "subject": "e1a", "duration_sec": 8, "params": {"radius_k": 99}}, WORLD)
        self.assertEqual(errs, [])
        self.assertEqual(order["params"]["radius_k"], R.RECIPES["orbit"].params["radius_k"]["max"])
        self.assertTrue(order["notes"])

    def test_pin_keeps_absolute_position_when_params_change(self):
        o = {"recipe": "orbit", "subject": "e1a", "duration_sec": 10, "params": {"arc_deg": 90}}
        base = R.solve_order(o, WORLD, WCTX)
        wp = base["waypoints"][2]
        pin_pos = [wp["pos"][0] + 15.0, wp["pos"][1] - 10.0, wp["pos"][2] + 12.0]
        pinned = dict(o, pins=[{"u": wp["u"], "pos": pin_pos}])
        r1 = R.solve_order(pinned, WORLD, WCTX)
        r2 = R.solve_order(dict(pinned, params={"arc_deg": 140, "radius_k": 2.8}), WORLD, WCTX)
        for r in (r1, r2):
            pw = [w for w in r["waypoints"] if w.get("pin") == 1]
            self.assertEqual(len(pw), 1)
            self.assertEqual(pw[0]["pos"], pin_pos)
        others1 = [w["pos"] for w in r1["waypoints"] if not w.get("pin")]
        others2 = [w["pos"] for w in r2["waypoints"] if not w.get("pin")]
        self.assertNotEqual(others1, others2, "điểm không ghim dựng lại theo tham số mới")

    def test_three_orders_solve_fast(self):
        orders = [{"recipe": "orbit", "subject": "e1a", "duration_sec": 8},
                  {"recipe": "hero_reveal", "subject": "e1a", "duration_sec": 8},
                  {"recipe": "skim_rise", "subject": "e1a", "duration_sec": 8}]
        t0 = time.perf_counter()
        out = R.solve_orders(orders, WORLD, WCTX)
        self.assertLess(time.perf_counter() - t0, 15.0)
        self.assertEqual([len(r["frames"]) for r in out], [192, 192, 192])


if __name__ == "__main__":
    unittest.main()
