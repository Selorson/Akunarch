"""Flycam GĐ5 (kiểm thu "anh khó tính"): hồi quy từ các cảnh thử thật bị chấm lỗi — giật ở chủ thể lớn/ở xa, đồi che đầu cú kéo lùi."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "world"))
import flycam as FC  # noqa: E402
import flycam_recipes as R  # noqa: E402
import flycam_scene as SC  # noqa: E402
import world_heightmap as WH  # noqa: E402
import world_layout as L  # noqa: E402

HM = WH.load(L.WORLD_DIR / "data" / "heightmap_2m.npz")
WORLD = SC.world_scene(HM, L.attach_bounds(), db_path=Path("khong_co.db"))
WCTX = FC.Ctx.from_scene(WORLD, hm=HM)


def rules(res, hard=None):
    return [v["rule"] for v in res["violations"] if hard is None or v["hard"] == hard]


def solve(rid, subject, dur, **params):
    return R.solve_order({"recipe": rid, "subject": subject, "duration_sec": dur, "params": params}, WORLD, WCTX)


class JerkTest(unittest.TestCase):
    def test_push_and_dolly_on_fortress_not_jerky(self):
        # s09: dolly zoom / đẩy máy 6 s vào Pháo Đài Dún Scáith từng chấm "giật 39–51 m/s²" do sườn tốc "steady" quá gắt
        for rid in ("dolly_zoom", "symmetric_push"):
            res = solve(rid, "e6", 6)
            self.assertNotIn("jerky", rules(res), f"{rid}: {[v['msg'] for v in res['violations']]}")
            self.assertEqual(res["report"]["frames"], 144)

    def test_far_orbit_on_village_not_jerky(self):
        # s06: vòng ôm 120° quanh làng đá ở ~416 m — gia tốc lớn theo mét nhưng góc nhìn đổi rất chậm trên màn hình
        res = solve("orbit", "lang_v6", 12, elev_deg=25, arc_deg=120)
        self.assertNotIn("jerky", rules(res), [v["msg"] for v in res["violations"]])

    def test_real_jerk_near_subject_still_caught(self):
        # máy cách tháp ~100 m lao 600 m trong 3 s: phải vẫn bị chấm giật
        tw = SC.find_item(WORLD, "e1a")
        c = np.array(tw["center"])
        spec = {"duration_sec": 3, "fps": 24, "min_agl": 8, "min_house_gap": 5, "timing": {"hold": [0.3, 0.3], "curve": "steady"},
                "waypoints": [{"pos": [c[0] - 300, c[1] - 100, c[2] + 60]}, {"pos": [c[0] + 300, c[1] - 100, c[2] + 60]}],
                "aim": [{"w": 0, "point": list(c), "screen": [0, 0], "id": "e1a", "name": "Tháp", "radius": 20}]}
        self.assertIn("jerky", rules(FC.solve_spec(spec, WCTX)))


class SkimRiseTest(unittest.TestCase):
    def test_skim_rise_ends_with_horizon_not_top_down(self):
        # s01: "lướt mặt hồ rồi ngước lên đỉnh tháp" — bản cũ vút lên ngay sát tháp, cuối cú máy chúc 47° thấy nóc tháp, mất chân trời
        res = solve("skim_rise", "e1a", 8)
        f = res["frames"][-1]
        d = np.subtract(f["look"], f["pos"])
        pitch = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
        self.assertGreater(pitch, -18.5, "cuối cú máy chúc quá dốc")
        self.assertEqual(rules(res, hard=True), [])
        z = [fr["pos"][2] for fr in res["frames"]]
        self.assertGreater(max(z) - min(z), 0.6 * 33.4, "phải vẫn vút lên rõ (>= 0,6 chiều cao tháp)")


class LongTakeTunnelTest(unittest.TestCase):
    def test_lab_after_tunnel_goes_underground(self):
        # s07: "phế tích -> cửa hầm -> phòng thí nghiệm ngầm" — bản cũ không chui hầm, leo lên 548 m chúc thẳng xuống
        for subj in (["e8a", "ham_khu9", "e8b"], ["e8a", "e8b"]):
            res = solve("long_take", subj, 20)
            rep = res["report"]
            self.assertGreater(rep["tunnel_frames"], 100, subj)
            self.assertLess(max(f["pos"][2] for f in res["frames"]), 200.0, subj)
            self.assertEqual(rules(res, hard=True), [], f"{subj}: {[v['msg'] for v in res['violations']]}")

    def test_tunnel_entry_and_lab_corner_not_whip_pans(self):
        # s07 (F13): vượt qua miệng hầm rồi quay đầu chữ U (87°/s), cuối hầm quặt vào phòng thí nghiệm 177°/s.
        # Hết 3 vòng sửa (ledger F35): 20 s còn lia 59°/s lúc lướt sát phế tích (vi phạm mềm, ghi walkthrough); 40 s thì sạch trần 45°/s.
        res = solve("long_take", ["e8a", "ham_khu9", "e8b"], 20)
        self.assertLessEqual(res["report"]["max_screen_speed_degps"], 60.0, [v["msg"] for v in res["violations"]])
        res = solve("long_take", ["e8a", "ham_khu9", "e8b"], 40)
        self.assertLessEqual(res["report"]["max_screen_speed_degps"], 45.0, [v["msg"] for v in res["violations"]])


class PushKeepsTopTest(unittest.TestCase):
    def test_push_end_keeps_top_in_cine_frame(self):
        # đẩy sát vào tháp (cuối cú máy không chứa trọn tháp): bản cũ nhắm tâm, cắt mất đỉnh tháp ngoài khung cine
        sc = SC.load_scene("project:eryndor-clocktower-concept")
        res = R.solve_order({"recipe": "symmetric_push", "subject": "model", "duration_sec": 8}, sc, FC.Ctx.from_scene(sc))
        b = SC.find_item(sc, "model")["box"]
        _x, y = FC.project_point(res["frames"][-1], [b["c"][0], b["c"][1], b["z1"] - 0.03 * (b["z1"] - b["z0"])])
        self.assertLess(abs(y), (16 / 9) / 2.39 * 0.97, "đỉnh tháp phải còn trong khung cine 2,39:1 cuối cú đẩy")


class PullBackWholeModelTest(unittest.TestCase):
    def test_pull_back_from_gear_ends_on_whole_machine(self):
        # s11: "kéo lùi từ bộ bánh răng lõi ra toàn bộ cỗ máy" — bản cũ kết ở khoảng nhìn hợp bánh răng, cắt nửa trên tháp
        sc = SC.load_scene("project:eryndor-clocktower-concept:mechanism")
        res = R.solve_order({"recipe": "pull_back_reveal", "subject": "node:CW_g_tier1", "duration_sec": 10}, sc, FC.Ctx.from_scene(sc))
        b = SC.find_item(sc, "model")["box"]
        f = res["frames"][-1]
        for sx in (-1, 1):
            for sy in (-1, 1):
                for z in (b["z0"], b["z1"]):
                    x, y = FC.project_point(f, [b["c"][0] + sx * b["half"][0], b["c"][1] + sy * b["half"][1], z])
                    self.assertLess(abs(x), 1.0)
                    self.assertLess(abs(y), (16 / 9) / 2.39, "cả cỗ máy phải lọt khung cine cuối cú kéo lùi")
        x0, y0 = FC.project_point(res["frames"][0], SC.find_item(sc, "node:CW_g_tier1")["center"])
        self.assertLess(abs(x0) + abs(y0), 0.3, "đầu cú máy vẫn bắt đầu ở bánh răng lõi")


class OrbitSpeedNoteTest(unittest.TestCase):
    def test_fast_full_orbit_gets_duration_hint(self):
        sc = SC.load_scene("project:eryndor-clocktower-concept")
        res = R.solve_order({"recipe": "orbit", "subject": "model", "duration_sec": 12, "params": {"arc_deg": 360}}, sc, FC.Ctx.from_scene(sc))
        self.assertTrue(any("nên ≥ 16 s" in n for n in res["order"]["notes"]), res["order"]["notes"])
        res = R.solve_order({"recipe": "orbit", "subject": "model", "duration_sec": 12, "params": {"arc_deg": 90}}, sc, FC.Ctx.from_scene(sc))
        self.assertEqual(res["order"]["notes"], [])


class RevealOcclusionTest(unittest.TestCase):
    def test_pull_back_reveal_village_and_waterfall_unblocked(self):
        # s04/s06: cú kéo lùi bắt đầu sát chủ thể ở lưng chừng thân -> đồi che 1,7–2,5 s đầu
        for subj in ("lang_v6", "thac_f3"):
            res = solve("pull_back_reveal", subj, 12)
            self.assertEqual(rules(res, hard=True), [], f"{subj}: {[v['msg'] for v in res['violations']]}")
            self.assertEqual(res["report"]["subject_in_frame_pct"], 100.0)


if __name__ == "__main__":
    unittest.main()
