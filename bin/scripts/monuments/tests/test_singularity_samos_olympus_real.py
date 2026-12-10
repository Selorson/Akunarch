"""
Test bản thật E5 `singularity-samos-olympus` (Claude, 2026-12-04; sửa theo phản hồi anh cùng ngày) — đọc glb + `<stem>.qa.json` do `assemble_samos_olympus.py` ghi.
Glb: biến môi trường SAMOS_GLB, mặc định `projects\\singularity-samos-olympus\\clockwork\\singularity-samos-olympus.glb`.
Mốc hero: chiếu toạ độ thế giới (qa.landmarks) bằng camera giải từ concept 1024², so pixel đo trên concept.
(Test AGY cũ: `scratch\\redo\\e5_olympus_samos\\old\\test_singularity_samos_olympus_real.OLD.py`.)
"""

import json
import math
import os
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import singularity_samos_olympus_real_layout as lay  # noqa: E402

GLB = Path(os.environ.get("SAMOS_GLB", r"E:\Akunarch\projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.glb"))
PARTS_DIR = Path(r"E:\Akunarch\projects\singularity-samos-olympus\parts")


def in_rect(x, y, r, pad=0.0):
    return r[0] - pad <= x <= r[2] + pad and r[1] - pad <= y <= r[3] + pad


def in_disc(x, y, c, r, pad=0.0):
    return math.hypot(x - c[0], y - c[1]) <= r - pad


class SamosOlympusRealTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not GLB.is_file():
            raise unittest.SkipTest(f"Chưa có {GLB}")
        b = GLB.read_bytes()
        n = struct.unpack("<I", b[12:16])[0]
        cls.g = json.loads(b[20:20 + n].decode("utf-8"))
        cls.names = {nd.get("name", "") for nd in cls.g["nodes"]}
        cls.qa = json.loads(GLB.with_suffix(".qa.json").read_text(encoding="utf-8"))

    # ---- bộ phận ----
    def test_required_parts_present(self):
        need = ["E5R_sea_water", "E5R_tray_base", "E5R_tray_rim_band", "E5R_mountain", "E5R_mosaic", "E5R_exedra_roof", "E5R_exedra_columns",
                "E5R_fountain", "E5R_statue_fountain", "E5R_rotunda_body", "E5R_rotunda_dome", "E5R_stair_central", "E5R_stair_left", "E5R_stair_right",
                "E5R_stair_tree_side", "E5R_terrace_balcony", "E5R_left_gallery", "E5R_balustrades",
                "E5R_gate_columns", "E5R_braziers_pedestals", "E5R_tree_plinth", "E5R_tree_sculpt", "E5R_temple_podium", "E5R_temple_columns",
                "E5R_temple_cella", "E5R_temple_entablature", "E5R_temple_roof", "E5R_temple_pediment", "E5R_temple_drum", "E5R_temple_dome",
                "E5R_trireme_hull", "E5R_trireme_rig", "E5R_statue_S1", "E5R_statue_S2"]
        self.assertNotIn("E5R_stair_left_side", self.names, "anh 2026-12-04: không làm cầu thang phụ đi xuống thang trái")
        for k in ("W1_left", "W2_front", "W3_right", "W4_far_right", "W5_mid", "W6_pedestal"):
            need += [f"E5R_fall_{k}", f"E5R_fall_{k}_crevice"]
        missing = [n for n in need if n not in self.names]
        self.assertEqual(missing, [], f"thiếu bộ phận: {missing}")

    def test_counts_match_concept(self):
        c = self.qa["counts"]
        self.assertEqual(c["temple_columns"], 28, "đại điện 6×10 cột (peristyle)")
        self.assertEqual(c["exedra_columns"], 26)
        self.assertEqual(c["waterfalls"], 6)
        self.assertEqual(c["fall_crevices"], 6, "thác chảy ra từ khe đá")
        self.assertEqual(c["stairs"], 3)
        self.assertEqual(c["side_stairs"], 1, "1 thang hông nối hông phải đại điện xuống sân cây thần; thang trái lên thẳng hành lang trái")
        self.assertEqual(lay.TALL_STANDS, [], "bỏ 3 đèn cao thừa bên hông phải")
        self.assertGreaterEqual(c["balusters"], 80, "lan can đá cẩm thạch bảo vệ các mép thềm cao")
        self.assertEqual(c["gate_columns"], 2, "2 cột dựng ở đầu mút thang phải")
        self.assertGreaterEqual(c["E5R_stair_central_steps"], 12)
        self.assertGreaterEqual(c["E5R_stair_left_steps"], 40)
        self.assertGreaterEqual(c["E5R_stair_right_steps"], 36)
        self.assertEqual(c["braziers"], 4, "anh 2026-12-04: xoá các đèn giữa thân thang trái/phải, chỉ giữ 2 lư chân thang giữa + 2 lư đỉnh cột cổng")
        self.assertEqual(c["statues_gold"], 3, "anh 2026-12-04: chỉ 3 tượng (2 cân xứng 2 bên thang giữa + đài phun)")
        self.assertGreaterEqual(c["frieze_ornaments"], 60)
        self.assertGreaterEqual(c["drum_windows"], 4)
        self.assertGreaterEqual(c["crags"], 400, "đá tảng góc cạnh phá mặt vách")
        self.assertGreaterEqual(c["ship_oars"], 16)

    def test_statues_removed_and_symmetric(self):
        self.assertNotIn("E5R_statue_S3", self.names, "bỏ tượng tiền sảnh")
        self.assertNotIn("E5R_statue_S4", self.names, "bỏ tượng cạnh bệ cổ thụ")
        lm = self.qa["landmarks"]
        s1, s2 = lm["statue_S1"], lm["statue_S2"]
        self.assertAlmostEqual(s1[1], s2[1], places=2, msg="2 tượng cùng y")
        self.assertAlmostEqual((s1[0] + s2[0]) / 2, lay.X_AX, places=2, msg="2 tượng đối xứng qua trục thang giữa")
        self.assertAlmostEqual(s1[2], s2[2], places=2)

    def test_three_statues_differ_when_sculpts_exist(self):
        # anh 2026-12-04: 3 tượng khác nhau (nữ thần bán khỏa, thần nam, nhóm đài phun) — mẫu mới chờ ảnh Antigravity
        need = [PARTS_DIR / "e5r_goddess.glb", PARTS_DIR / "e5r_fountain_group.glb"]
        if not all(p.is_file() for p in need):
            self.skipTest("chưa đúc nữ thần / nhóm đài phun (xem agy_statue_prompts.md)")
        stems = set(self.qa["counts"]["statue_stems"].values())
        self.assertEqual(len(stems), 3, f"3 tượng phải dùng 3 mẫu khác nhau: {stems}")

    def test_exedra_is_c_open_to_front(self):
        span = math.degrees(lay.EX_A1 - lay.EX_A0)
        self.assertTrue(215 <= span <= 250, f"vòng cột phải hở phía trước (cung có mái {span:.0f}°)")
        self.assertEqual(lay.N_EX_COLS, 26)

    # ---- liên kết cao độ / thang: mỗi thang có đầu + đuôi hợp lý (anh 2026-12-04) ----
    def test_every_stair_has_logical_start_and_end(self):
        sc, sl, sr = lay.STAIR_CENTRAL, lay.STAIR_LEFT, lay.STAIR_RIGHT
        # thang trái: chân trên thềm rotunda (cùng cao độ sân), đỉnh đáp thẳng lên hành lang hông trái đại điện z = 26,5 (không dùng thang phụ)
        self.assertAlmostEqual(sl["z0"], lay.Z_ROTUNDA, places=2)
        self.assertTrue(in_disc(sl["x"], sl["y0"], lay.ROT_C, lay.ROT_TERRACE_R, 0.4), "chân thang trái phải nằm trên thềm rotunda")
        self.assertAlmostEqual(sl["z1"], lay.Z_TEMPLE, places=2)
        self.assertTrue(in_rect(sl["x"], sl["y1"], lay.LEFT_GALLERY, -0.2), "đỉnh thang trái phải đáp thẳng lên hành lang hông trái đại điện")
        # thang giữa: chân ở thềm trước điện, đỉnh = mặt stylobate
        self.assertAlmostEqual(sc["z0"], lay.Z_TERRACE, places=2)
        self.assertTrue(in_rect(sc["x"], sc["y0"], lay.TERRACE_24, -0.3), "chân thang giữa phải trên thềm trước điện")
        self.assertAlmostEqual(sc["z1"], lay.Z_TEMPLE, places=2)
        self.assertLessEqual(sc["y1"], lay.PODIUM[1] + 1e-6, "thang giữa không lấn vào bệ")
        # thang phải: chân ở thềm lối ra của sân, đỉnh đáp xuống chiếu nghỉ LIỀN mặt bệ cổ thụ (không bậc phụ), 2 cột dựng ở đầu mút
        self.assertAlmostEqual(sr["z0"], lay.Z_PLAZA, places=2)
        self.assertTrue(in_disc(sr["x"], sr["y0"], lay.EXIT_C, lay.EXIT_R, 0.3), "chân thang phải phải ở thềm lối ra của sân")
        self.assertAlmostEqual(sr["z1"], lay.Z_TREE, places=2)
        self.assertTrue(in_rect(sr["x"], sr["y1"], lay.LANDING_R, -0.2), "đỉnh thang phải đáp xuống chiếu nghỉ")
        self.assertEqual(lay.TREE_DRUM_H, 0.0, "mặt bệ cổ thụ liền chiếu nghỉ (anh bỏ bậc phụ)")
        self.assertLessEqual(math.hypot(sr["x"] - lay.TREE_C[0], lay.LANDING_R[3] - lay.TREE_C[1]), lay.TREE_R, "chiếu nghỉ chạm mặt bệ")
        self.assertEqual(len(lay.GATE_COLS), 2)
        self.assertLessEqual(lay.GATE_COL_H, 3.5, "2 trụ đầu thang phải đã hạ thấp vừa tầm mắt")
        self.assertLessEqual(lay.GATE_COL_R, 0.36, "2 trụ đầu thang phải đã thu gọn bán kính")
        for gx, gy in lay.GATE_COLS:
            self.assertGreaterEqual(abs(gx - sr["x"]), sr["w"] / 2 + 0.25, "cột kết thúc ngay trên trục má thang phải, không chắn bậc")
            self.assertTrue(in_rect(gx, gy, lay.LANDING_R, 0.0), "cột đầu thang đứng trên chiếu nghỉ")
        # các thềm nối liền nhau (đi bộ được): sân ↔ thềm rotunda, sân ↔ thềm lối ra
        for c2, r2, nm in ((lay.ROT_C, lay.ROT_TERRACE_R, "rotunda"), (lay.EXIT_C, lay.EXIT_R, "lối ra")):
            d = math.hypot(c2[0] - lay.PLAZA_C[0], c2[1] - lay.PLAZA_C[1])
            a = (d * d + lay.PLAZA_R ** 2 - r2 ** 2) / (2 * d)
            chord = 2 * math.sqrt(max(lay.PLAZA_R ** 2 - a * a, 0.0))
            self.assertGreaterEqual(chord, 3.0, f"sân ↔ thềm {nm} phải thông nhau ≥ 3 m")
        for sp in (sc, sl, sr):
            self.assertLessEqual(math.degrees(math.atan2(sp["z1"] - sp["z0"], sp["y1"] - sp["y0"])), 45.0, "thang quá dốc")

    def test_walkable_network_reaches_everything(self):
        # anh 2026-12-04 (vòng 2): "người ta làm sao dùng cầu thang đó?" → đồ thị đi bộ (chừa 0,45 m quanh vật cản): từ giữa sân phải tới được
        # mọi thềm, cả 3 thang (cả hai đầu), tiền sảnh đại điện, bệ cổ thụ — và đi ngang được giữa đỉnh thang trái và chân thang giữa
        g = lay.walk_graph()
        ca = g["comp_at"]
        start = ca("plaza", lay.PLAZA_C[0], lay.PLAZA_C[1] - 3.0, 1.5)
        self.assertIsNotNone(start, "giữa sân phải đi được")
        reach = lay.reachable(g, start)
        sc, sl, sr = lay.STAIR_CENTRAL, lay.STAIR_LEFT, lay.STAIR_RIGHT
        goals = {
            "thềm rotunda gần chân thang trái": ("rotunda", sl["x"], sl["y0"] - 0.5),
            "đỉnh thang trái (hành lang hông trái đại điện)": ("podium", sl["x"], sl["y1"] + 1.2),
            "chân thang giữa (ban công trước điện)": ("terrace", sc["x"], sc["y0"] - 0.3),
            "tiền sảnh đại điện": ("podium", lay.X_AX, lay.TEMPLE_FRONT_Y + 1.2),
            "hông phải đại điện": ("podium", lay.PODIUM[2] + 0.5, 45.0),
            "thềm lối ra bên phải sân": ("exit", sr["x"], sr["y0"] + 0.5),
            "chiếu nghỉ cuối thang phải": ("apron", sr["x"], sr["y1"] + 0.8),
            "thềm phải điện": ("apron", 9.0, 45.0),
            "mặt sân tròn quanh cây thần (trước)": ("tree", lay.TREE_C[0] - 2.0, lay.TREE_C[1] - 5.2),
            "mặt sân tròn quanh cây thần (phải)": ("tree", lay.TREE_C[0] + 5.2, lay.TREE_C[1]),
            "ban công trước nhìn xuống quảng trường": ("terrace", lay.X_AX, lay.TERRACE_BALCONY_Y0 + 0.8),
            "hành lang hông trái đại điện": ("podium", -13.0, 49.0),
        }
        for name, (reg, x, y) in goals.items():
            c = ca(reg, x, y, 2.0)
            self.assertIsNotNone(c, f"không có chỗ đứng: {name}")
            self.assertIn(c, reach, f"không đi tới được: {name}")
        for key, e in g["ends"].items():
            for part in ("stair_bottom", "stair_top", "region_bottom", "region_top"):
                self.assertIsNotNone(e[part], f"thang {key} thiếu {part}")
                self.assertIn(e[part], reach, f"thang {key}: {part} không nối vào mạng đi bộ")
        # hành lang hông trái nối thông liền 1 mặt phẳng từ tiền sảnh đại điện ra thẳng đỉnh thang trái
        a = ca("podium", sl["x"], sl["y1"] + 1.2, 1.5)
        b = ca("podium", lay.X_AX, lay.TEMPLE_FRONT_Y + 1.2, 1.5)
        self.assertEqual(a, b, "đỉnh thang trái và tiền sảnh đại điện không thông liền một mặt phẳng z=26,5")

    def test_statue_pedestals_do_not_block_the_terrace(self):
        # tượng đối xứng chính giữa hai cánh ban công trước điện, chừa dải đi rộng phía trước ban công
        y_free = lay.STATUE_POS["S1"][1] - lay.STATUE_PED / 2 - lay.TERRACE_BALCONY_Y0
        self.assertGreaterEqual(y_free, 2.0, "dải đi trên ban công trước bệ tượng quá hẹp")

    def test_central_stair_clear_of_colonnade(self):
        # chân thang giữa phải nằm sau mép ngoài vòng cột ≥ 0,8 m (dưới đó là vách đứng, không phải thang đè lên mái)
        sc = lay.STAIR_CENTRAL
        ex, ey = lay.PLAZA_C
        for dx in (-sc["w"] / 2, 0.0, sc["w"] / 2):
            x = sc["x"] + dx
            back = ey + math.sqrt(max(lay.EX_R_OUT ** 2 - (x - ex) ** 2, 0.0))
            self.assertGreaterEqual(sc["y0"] - back, 0.8, f"chân thang giữa lấn lên vòng cột tại x={x:.1f}")

    def test_rotunda_clear_of_colonnade(self):
        # anh 2026-12-04: rotunda và vòng cột đụng nhau → khoảng cách từ bậc thềm rotunda tới mép ngoài cung có mái ≥ 0,4 m
        ex, ey = lay.PLAZA_C
        best = 1e9
        for k in range(361):
            a = lay.EX_A0 + (lay.EX_A1 - lay.EX_A0) * k / 360
            px, py = ex + (lay.EX_R_OUT + 0.12) * math.cos(a), ey + (lay.EX_R_OUT + 0.12) * math.sin(a)
            best = min(best, math.hypot(px - lay.ROT_C[0], py - lay.ROT_C[1]))
        self.assertGreaterEqual(best - (lay.ROT_LEDGE_R + 0.25), 0.4, "rotunda đụng vòng cột")

    def test_no_collisions_between_groups(self):
        # BVH overlap giữa các nhóm (qa.overlaps): rotunda/vòng cột/thang/cây/thuyền/đại điện
        bad = {k: v for k, v in self.qa["overlaps"].items() if v != 0}
        self.assertEqual(bad, {}, f"các nhóm đâm xuyên nhau: {bad}")
        self.assertIn("ship_vs_mountain", self.qa["overlaps"])

    def test_tree_seated_on_pedestal(self):
        # anh 2026-12-04: cây đặt đúng chính giữa tâm sân tròn + đá gốc nằm trọn trong bệ + thân dựng thẳng
        c = self.qa["counts"]
        self.assertEqual(c["tree_base_offset"], 0.0, "cây cổ thụ phải nằm đúng chính giữa tâm sân tròn")
        self.assertLessEqual(c["tree_base_radius"] + c["tree_base_offset"], lay.TREE_R - 2.1, "xung quanh bệ cây phải chừa vành đi bộ ≥ 2,1 m")
        self.assertGreaterEqual(c["tree_height"], 12.0, "cây quá bé so với concept")
        self.assertLessEqual(c["tree_lean_deg"], 15.0, "cây bị nghiêng")

    def test_height_hierarchy_like_concept(self):
        lm = self.qa["landmarks"]
        self.assertGreater(lm["dome_apex"][2], lm["tree_top"][2] + 0.8, "vòm vàng cao hơn ngọn cổ thụ")
        self.assertGreater(lm["tree_top"][2], lm["rotunda_dome_top"][2], "cổ thụ cao hơn rotunda")
        self.assertGreater(lm["rotunda_dome_top"][2], lay.Z_PLAZA + 12.0, "rotunda cao ≥ 12 m trên sân")
        self.assertLess(lm["fountain_top"][2], lm["rotunda_dome_top"][2])
        self.assertAlmostEqual(lm["temple_col_fl"][2], lay.Z_TEMPLE, places=2)
        self.assertGreaterEqual(lm["dome_apex"][2] - lay.Z_TEMPLE, lay.TEMPLE_COL_H + 8.0, "đỉnh vòm ≥ cột + đòn mái + mái + vòm")

    # ---- hình học ----
    def test_triangle_budget(self):
        self.assertLessEqual(self.qa["unique_triangles"], 600_000)

    def test_solids_closed(self):
        bad = {k: v for k, v in self.qa["closed"].items() if v["non_manifold_edges"]}
        self.assertEqual(bad, {}, "khối hở")
        self.assertIn("E5R_trireme_hull", self.qa["closed"])

    def test_nothing_floating(self):
        self.assertEqual(self.qa["floating"], [], "tượng lơ lửng/chìm (đáy cách mặt đỡ > 0,5 m)")
        self.assertGreaterEqual(len(self.qa["statue_bases"]), 3)

    def test_inside_tray(self):
        self.assertEqual(self.qa["out_of_tray"], [], "lòi khỏi mép khay 46×70")

    def test_architecture_square_to_tray(self):
        # bài học "méo xẹo" (2026-12-04): đại điện, thang song song trục khay
        bad = {k: v for k, v in self.qa["axis_aligned"].items() if v < 0.9}
        self.assertEqual(bad, {}, "kiến trúc lệch trục")
        self.assertGreaterEqual(len(self.qa["axis_aligned"]), 6)

    def test_waterfalls_from_crevices_reach_water_or_ledge(self):
        fm = {k: v for k, v in self.qa["falls_min_z"].items() if not k.endswith("_crevice")}
        self.assertEqual(len(fm), 6)
        for k in ("E5R_fall_W1_left", "E5R_fall_W2_front", "E5R_fall_W3_right"):
            self.assertLessEqual(fm[k], 0.6, f"{k} phải rơi tới mặt nước")
        for k, z in fm.items():
            self.assertLessEqual(z, 20.0, f"{k} không được lơ lửng trên cao")

    def test_no_spoil_names(self):
        bad = [n for n in self.names if any(w in n.lower() for w in ("fiora", "tom_", "zeus", "apollo", "pha_", "arrow", "bow_", "sailor"))]
        self.assertEqual(bad, [], "chống spoil L2/L4")

    # ---- mốc hero ----
    def test_hero_landmarks_match_concept(self):
        # pixel đo trên concept 1024²; rotunda (dời 3,5 m) và thuyền (dời ra nước thoáng) là Ruling R8/R9 → dung sai riêng
        marks = {"dome_apex": (630, 70, 45), "temple_col_fl": (463, 308, 45), "temple_col_fr": (608, 347, 45), "tree_top": (830, 160, 45),
                 "plaza_center_floor": (399, 619, 45), "rotunda_dome_top": (240, 345, 70), "ship_mid": (442, 910, 90)}
        lm = self.qa["landmarks"]
        errs = {}
        for k, (u, v, tol) in marks.items():
            pu, pv = lay.project(*lm[k])
            errs[k] = round(math.hypot(pu - u, pv - v), 1)
        bad = {k: e for k, e in errs.items() if e > marks[k][2]}
        self.assertEqual(bad, {}, f"lệch concept quá dung sai: {errs}")


if __name__ == "__main__":
    unittest.main()
