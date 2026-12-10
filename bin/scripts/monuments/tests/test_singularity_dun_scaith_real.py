"""
Test bản thật E6 `singularity-dun-scaith` (Claude, 2026-12-04) — đọc glb + `<stem>.qa.json` do assemble ghi.
Glb: biến môi trường DUN_SCAITH_GLB, mặc định `projects\\singularity-dun-scaith\\clockwork\\singularity-dun-scaith.glb`.
Mốc hero: chiếu toạ độ thế giới (qa.landmarks) bằng camera giải từ concept, so pixel đo trên concept 1376×768.
(Test AGY cũ: `scratch\\redo\\e6_dun_scaith\\test_singularity_dun_scaith_real.OLD.py`.)
"""

import json
import math
import os
import struct
import unittest
from pathlib import Path

GLB = Path(os.environ.get("DUN_SCAITH_GLB", r"E:\Akunarch\projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.glb"))
CAM = {"loc": (201.9368, -460.4937, 189.6662), "target": (-9.3909, 13.031, 6.0), "lens": 188.163, "w": 1376, "h": 768}


def project(p):
    C, T = CAM["loc"], CAM["target"]
    fwd = [T[i] - C[i] for i in range(3)]
    n = math.sqrt(sum(c * c for c in fwd))
    fwd = [c / n for c in fwd]
    r = [fwd[1], -fwd[0], 0.0]
    n = math.hypot(r[0], r[1])
    r = [c / n for c in r]
    u = [r[1] * fwd[2] - r[2] * fwd[1], r[2] * fwd[0] - r[0] * fwd[2], r[0] * fwd[1] - r[1] * fwd[0]]
    v = [p[i] - C[i] for i in range(3)]
    z = sum(a * b for a, b in zip(v, fwd))
    f = CAM["lens"] / 36.0 * CAM["w"]
    return CAM["w"] / 2 + f * sum(a * b for a, b in zip(v, r)) / z, CAM["h"] / 2 - f * sum(a * b for a, b in zip(v, u)) / z


Need_nodes = [
    "DS_basalt_left", "DS_basalt_right", "DS_basalt_stumps", "DS_cliff_core_left", "DS_cliff_core_right",
    "DS_black_crags_right", "DS_grass_cap", "DS_wild_grass", "DS_heather", "DS_sea_water", "DS_seabed",
    "DS_gate_tower_0", "DS_gate_tower_1", "DS_gate_block", "DS_bridge", "DS_bridge_trim", "DS_drawbridge",
    "DS_court_citadel", "DS_keep_hall", "DS_stairs", "DS_altar", "DS_longship",
]


class DunScaithRealTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not GLB.is_file():
            raise unittest.SkipTest(f"Chưa có {GLB}")
        b = GLB.read_bytes()
        n = struct.unpack("<I", b[12:16])[0]
        cls.g = json.loads(b[20:20 + n].decode("utf-8"))
        cls.names = {nd.get("name", "") for nd in cls.g["nodes"]}
        cls.qa = json.loads(GLB.with_suffix(".qa.json").read_text(encoding="utf-8"))

    def test_required_parts_present(self):
        need = list(Need_nodes)
        need += [f"DS_banner_{k}" for k in range(3)] + [f"DS_cone_{k}" for k in range(7)]
        missing = [n for n in need if n not in self.names]
        self.assertEqual(missing, [], f"thiếu bộ phận: {missing}")
        # anh 2026-12-05: xóa sạch 5 đèn chậu lửa vô nghĩa và cục đá màu chàm cạnh cây thương đỏ
        for k in range(5):
            self.assertNotIn(f"DS_brazier_{k}", self.names, f"còn sót đèn chậu lửa DS_brazier_{k}")
        self.assertTrue(self.qa.get("no_braziers_or_indigo_orb", False), "còn sót đèn hoặc cục đá màu chàm cạnh thương đỏ")

    def test_counts_match_concept(self):
        c = self.qa["counts"]
        self.assertGreaterEqual(c["cones"], 8, "5 chóp trên điện + 2 tháp tròn lớn + tháp góc thượng thành (R2)")
        self.assertGreaterEqual(c["columns_left"] + c["columns_right"], 550, "thớ đá bazan đa giác to nhỏ trên hai đảo")
        self.assertGreaterEqual(c["columns_stumps"], 40, "mỏm đá bazan cụt lô nhô quanh chân đảo")
        self.assertGreaterEqual(c["stair_steps"], 50)

    def test_natural_rock_sea_and_castle_detail(self):
        # anh 2026-12-04: đá tự nhiên có mảng bể, sóng biển, lâu đài thêm chi tiết
        c = self.qa["counts"]
        self.assertGreaterEqual(c["fractured_columns"], 150, "thớ bazan sứt bậc / gãy nứt")
        self.assertGreaterEqual(c["rubble"], 140, "mảnh đá bể gãy góc sát mép sóng")
        self.assertGreaterEqual(c["fallen_columns"], 15, "khối đá bazan gãy đổ dưới mảng vách bể")
        self.assertGreaterEqual(c["surf"], 200, "bọt sóng vỗ bờ")
        self.assertGreaterEqual(c["whitecaps"], 40, "vệt sóng bạc đầu")
        self.assertGreaterEqual(c["corbels"], 150, "con-sơn đỡ lan can tháp")
        for nm in ("DS_rubble", "DS_surf"):
            self.assertIn(nm, self.names)

    def test_irregular_basalt_and_right_toe_black_crags(self):
        # anh 2026-12-05 (1): bỏ trụ lục lăng bằng đầu đều tăm tắp, thay bằng vách đá tự nhiên + thớ bazan đa giác to nhỏ
        # gãy vát nghiêng/sứt bậc + khối đá đen gãy góc đa diện lớn ở mũi chân dốc phải + mảnh đá bể sát mép sóng
        bq = self.qa.get("basalt_qa", {})
        self.assertEqual(bq.get("flat_top_columns", -1), 0, "còn cột bazan bằng đầu giả tạo")
        self.assertGreaterEqual(bq.get("polygon_side_kinds", 0), 4, "thớ bazan phải đa dạng số cạnh (4..8 cạnh)")
        self.assertGreaterEqual(bq.get("radius_cv", 0.0), 0.22, "thớ bazan còn đều kích thước như bó đũa")
        self.assertGreaterEqual(bq.get("stepped_or_slanted_columns", 0), 500, "thiếu thớ bazan gãy vát nghiêng / sứt bậc")
        self.assertGreaterEqual(bq.get("right_toe_black_crags", 0), 18, "thiếu khối đá đen gãy góc đa diện ở mũi chân dốc phải")
        self.assertGreaterEqual(bq.get("right_toe_max_span_m", 0.0), 2.6, "khối đá đen mũi chân dốc phải chưa đủ lớn")
        self.assertGreaterEqual(bq.get("surf_shards", 0), 140, "thiếu mảnh đá bể gãy góc sát mép sóng")
        self.assertTrue(self.qa.get("stair_clear", False), "đá vách / thớ bazan lấn vào lòng bậc thang zíc-zắc")

    def test_nordic_wild_turf_ochre_rim_and_heather_drifts(self):
        # anh 2026-12-05 (2): bỏ mặt cỏ phẳng xanh mướt kiểu sân banh trên đảo trái, tạo gờ đất đá vàng nâu phong hóa sát mép vực
        # + cỏ hoang Bắc Âu xanh rêu trầm pha vàng úa loang lổ + các vạt hoa thạch nam tím trầm mọc tự nhiên
        lq = self.qa.get("left_island_qa", {})
        self.assertGreaterEqual(lq.get("interior_undulation_m", 0.0), 0.55, "mặt đảo trái còn phẳng như sân banh")
        self.assertGreaterEqual(lq.get("rim_drop_m", 0.0), 1.4, "thiếu độ sụt gờ đất đá phong hóa sát mép vực")
        self.assertGreaterEqual(lq.get("ochre_rim_faces", 0), 250, "thiếu gờ đất đá vàng nâu phong hóa sát mép vực")
        self.assertGreaterEqual(lq.get("turf_material_zones", 0), 4, "thiếu pha trộn loang lổ xanh rêu trầm - vàng úa - đất đá")
        self.assertGreaterEqual(lq.get("wild_grass_tufts", 0), 900, "thiếu bụi cỏ hoang 3D vùng biển Bắc Âu")
        self.assertGreaterEqual(lq.get("heather_clumps", 0), 280, "thiếu vạt hoa thạch nam tím trầm")
        self.assertEqual(lq.get("heather_floating", -1), 0, "hoa thạch nam bị lơ lửng khỏi mặt đất")
        self.assertTrue(lq.get("gate_road_clear", False), "đất cỏ trùm lấp lối đường đá qua cổng đảo trái")

    def test_drawbridge_real_military_mechanics(self):
        # anh 2026-12-05: cầu rút phải đúng logic công sự thật (có khe vực cắt đứt cầu đá, khung + tời đặt bên pháo đài, thông thủy đi lọt)
        dq = self.qa.get("drawbridge_qa", {})
        self.assertTrue(dq.get("chasm_open", False), "dưới cầu rút chưa xẻ khe vực sâu cắt đứt cầu đá")
        self.assertTrue(dq.get("headroom_clear", False), "lòng đường qua khung cầu rút bị vướng tời/xà")
        self.assertTrue(dq.get("gallows_fortress_side", False), "khung giá kéo cầu rút đặt sai phía (phải ở mép pháo đài x > 4,2 m)")
        self.assertTrue(dq.get("leaf_spans_chasm", False), "sàn cầu gỗ chưa bắc đủ từ mố cầu đá sang mép pháo đài")

    def test_gate_passable_and_castle_dominant(self):
        # anh 2026-12-04: cổng bịt 2 đầu, lỗ cổng nhỏ; cổng to mà lâu đài nhỏ
        self.assertTrue(self.qa["gate_passable"], "lối qua cổng bị bịt")
        lm = self.qa["landmarks"]
        gate_top = max(lm["gate_tower_0"][2], lm["gate_tower_1"][2])
        self.assertGreaterEqual(lm["cone_0"][2] - gate_top, 20.0, "tháp chính phải cao hơn hẳn tháp cổng")
        self.assertLessEqual(gate_top - 16.6, 10.5, "tháp cổng cao quá so với mặt đảo")

    def test_triangle_budget(self):
        self.assertLessEqual(self.qa["triangles"], 600_000)

    def test_solids_closed(self):
        bad = {k: v for k, v in self.qa["closed"].items() if v["non_manifold_edges"]}
        self.assertEqual(bad, {}, "khối hở")

    def test_nothing_floating(self):
        self.assertEqual(self.qa["floating"], [], "vật lơ lửng (đáy không chạm mặt đỡ ≤ 0,9 m)")

    def test_inside_tray(self):
        self.assertEqual(self.qa["out_of_tray"], [], "lòi khỏi mép sa bàn 68×46")

    def test_architecture_square_to_tray(self):
        # anh bắt 2026-12-04: bản xoay 24° nhìn méo xẹo → tường/cầu/thang phải song song mép khay
        bad = {k: v for k, v in self.qa["axis_aligned"].items() if v < 0.9}
        self.assertEqual(bad, {}, "kiến trúc lệch trục khay")

    def test_hero_landmarks_match_concept(self):
        # pixel đo trên concept (grid.png): đỉnh chóp giữa, 2 tháp tròn phải, đỉnh 2 tháp cổng, đỉnh vòm cầu, thân thuyền
        # Ruling R2 (anh 2026-12-04): cổng thu nhỏ, lâu đài cao hơn concept → chỉ giữ mốc vòm cầu + thuyền
        marks = {"arch_crown": (655, 330), "ship": (596, 556)}
        lm = self.qa["landmarks"]
        errs = {k: round(math.hypot(project(lm[k])[0] - u, project(lm[k])[1] - v), 1) for k, (u, v) in marks.items()}
        bad = {k: e for k, e in errs.items() if e > 40}
        self.assertEqual(bad, {}, f"lệch concept > 40 px: {errs}")


if __name__ == "__main__":
    unittest.main()
