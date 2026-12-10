r"""
Bộ test TDD bản thật A3 (`v2`): Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda (`behadona-nilanda`, 2026-12-04).
Khóa cứng toàn bộ yêu cầu của Tác giả (bao gồm 4 điểm cải thiện v2) và `KINH_NGHIEM.md` §14–§17:
  1. 4 mảnh TRELLIS chuẩn hóa sạch (`a3r_crimson_maple`, `a3r_autumn_maple`, `a3r_dragon_boat`, `a3r_stone_lantern`).
  2. Kiến trúc lầu/đình/bến/cầu thẳng trục khay `0,0°`; mọi sống mái khóa trùng khít `< 0,05°` lên đúng trục cột đỡ bên dưới.
  3. Khối địa hình, bờ đá & bệ đá `T2 ⊂ T1` đúc đặc kín 360° từ cốt nền (`non_manifold == 0`, `cantilever == 0`).
  4. Mạng 8 cầu thang trực giao liền mạch (`walk_graph` 100 %, má thang trụ vuông `overhang == 0`, lan can `0,90 m`, `BVHTree.overlap == 0`).
  5. [v2 #1] Bến đậu thuyền gỗ bờ Nam (`A3R_south_dock`) nhô hẳn `>= 3,5 m` ra mặt sông trên 6 trụ cọc gỗ để khách đứng đón thuyền.
  6. [v2 #2] Đường lát phiến đá cổ uốn mượt vòng quanh tòa tháp (`>= 44 m`, không bẻ góc vuông `90°`, `max_turn <= 14°`).
  7. [v2 #3] Hai bên bờ sông xói mòn tự nhiên (`0` mặt gạch xây trên địa hình, xóa bức tường đứng 7 m góc Tây Bắc, `>= 18 + 18` ghềnh đá 2 bờ).
  8. [v2 #4] Đế Bảo Lầu `T1/T2` cổ kính rêu phong (phào Tu-Di giật cấp phủ rêu `>= 20` dải + hốc vòm đá cổ sát mặt nước `>= 2`).
"""

import json
import os
import struct
import sys
import unittest
from pathlib import Path

MONUMENTS_DIR = Path(__file__).resolve().parents[1]
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import behadona_nilanda_real_layout as lay  # noqa: E402

DEFAULT_GLB = Path(r"E:\Akunarch\projects\behadona-nilanda\clockwork\behadona-nilanda.glb")
PARTS_DIR = Path(r"E:\Akunarch\projects\behadona-nilanda\parts")


def resolve_glb() -> Path:
    if os.environ.get("BEHADONA_NILANDA_GLB"):
        return Path(os.environ["BEHADONA_NILANDA_GLB"])
    return DEFAULT_GLB


def load_gltf(p: Path) -> dict:
    b = p.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20:20 + n].decode("utf-8"))


class BehadonaNilandaRealRedoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.qa_path = cls.glb_path.with_suffix(".qa.json")
        if not cls.glb_path.is_file():
            raise AssertionError(f"Chưa có file GLB: {cls.glb_path}")
        if not cls.qa_path.is_file():
            raise AssertionError(f"Chưa có file QA sidecar: {cls.qa_path}")
        cls.g = load_gltf(cls.glb_path)
        cls.names = {nd.get("name", "") for nd in cls.g.get("nodes", [])}
        cls.qa = json.loads(cls.qa_path.read_text(encoding="utf-8"))

    # ---- 1. Kiểm kê đủ bộ phận & loại sạch chi tiết giả / spoil ----
    def test_required_parts_present_and_legacy_clutter_removed(self):
        required = [
            "A3R_tray_base",
            "A3R_river_water",
            "A3R_river_mist_and_leaves",
            "A3R_fallen_maple_leaves",
            "A3R_wind_maple_leaves",
            "A3R_south_terrain",
            "A3R_north_east_terrain",
            "A3R_mountain_crags",
            "A3R_walkways_flagstone",
            "A3R_bastion_t1",
            "A3R_bastion_t1_trim",
            "A3R_bastion_t2",
            "A3R_bastion_t2_trim",
            "A3R_stone_bridge",
            "A3R_ferry_pavilion",
            "A3R_ferry_pavilion_roof",
            "A3R_south_dock",
            "A3R_east_dock",
            "A3R_balustrades",
            "A3R_pagoda_l1",
            "A3R_pagoda_l2",
            "A3R_pagoda_l3",
            "A3R_pagoda_roof_l1",
            "A3R_pagoda_roof_l2",
            "A3R_pagoda_roof_l3",
            "A3R_pagoda_spire",
            "A3R_hanging_lanterns",
            "A3R_guardian_lions",
            "A3R_dragon_boat",
            "A3R_boat_lantern_glow",
        ]
        for sk in lay.STAIRS:
            required.append(f"A3R_stair_{sk}")
        for lname, *_ in lay.STONE_LANTERNS:
            required.append(f"A3R_lantern_{lname}")
        for mname, *_ in lay.MAPLE_TREES:
            required.append(f"A3R_maple_{mname}")

        missing = [n for n in required if n not in self.names]
        self.assertEqual(missing, [], f"Thiếu bộ phận bắt buộc: {missing}")

        forbidden = ("hex_pillar", "bn_hex", "tenka", "fiora", "pha_", "scathach", "forced_crystal")
        bad = [n for n in self.names if any(w in n.lower() for w in forbidden)]
        self.assertEqual(bad, [], f"Còn chi tiết cấm / spoil: {bad}")

    # ---- 2. Chuẩn hóa 4 mảnh TRELLIS (< 2°, tâm (0,0), open_edges == 0, lộ trọn gốc, thuyền thoáng) ----
    def test_trellis_sculpts_normalized_watertight_and_cleanly_placed(self):
        stems = ("a3r_crimson_maple", "a3r_autumn_maple", "a3r_dragon_boat", "a3r_stone_lantern")
        for st in stems:
            p = PARTS_DIR / f"{st}.glb"
            self.assertTrue(p.is_file(), f"Thiếu mảnh TRELLIS chuẩn hóa: {p}")
            info = self.qa["sculpts"]["stems"][st]
            self.assertEqual(info["open_edges"], 0, f"{st} còn biên hở: {info['open_edges']}")
            self.assertLess(info["lean_deg"], 2.0, f"{st} nghiêng >= 2°: {info['lean_deg']}")
            self.assertLessEqual(info["base_offset_m"], 0.02, f"{st} lệch tâm gốc: {info['base_offset_m']}")

        t_qa = self.qa["sculpts"]
        self.assertEqual(t_qa["counts"]["maple_trees"], 18)
        self.assertEqual(t_qa["counts"]["stone_lanterns"], 9)
        self.assertEqual(t_qa["counts"]["root_cover_stones"], 0, "Cấm đắp đá thô che lấp gốc cây")

        for inst in t_qa["tree_instances"]:
            self.assertLess(inst["world_lean_deg"], 2.0, f"Cây {inst['name']} đặt nghiêng: {inst}")
            self.assertLessEqual(abs(inst["support_gap"]), 0.08, f"Cây {inst['name']} bị hẫng hoặc chìm: {inst}")

        for inst in t_qa["lantern_instances"]:
            self.assertLess(inst["world_lean_deg"], 1.2, f"Đèn đá {inst['name']} nghiêng: {inst}")
            self.assertLessEqual(abs(inst["support_gap"]), 0.08, f"Đèn đá {inst['name']} bị hẫng/chìm: {inst}")

        boat = t_qa["boat"]
        self.assertAlmostEqual(boat["waterline_z"], lay.Z_WATER, delta=0.03)
        self.assertGreaterEqual(boat["min_bank_stair_dock_clearance_m"], 1.10, f"Thuyền quá sát bờ/bậc/bến: {boat}")

    # ---- 3. Kiến trúc thẳng trục khay 0° & sống mái khóa 0,000° lên đúng trục cột đỡ ----
    def test_architecture_square_and_roof_ridges_locked_to_columns(self):
        ax = self.qa["axis_aligned"]
        self.assertGreaterEqual(len(ax), 12)
        bad = {k: v for k, v in ax.items() if v < 0.96}
        self.assertEqual(bad, {}, f"Kiến trúc bị xoay lệch trục khay: {bad}")

        rf = self.qa["roofs"]
        self.assertLessEqual(rf["pagoda_max_hip_vs_col_err_deg"], 0.05, f"Sống mái góc Bảo Lầu lệch cột: {rf}")
        self.assertLessEqual(rf["pagoda_max_gable_axis_err_deg"], 0.05, f"Sống nóc đầu hồi lệch trục: {rf}")
        self.assertLessEqual(rf["pavilion_max_hip_vs_col_err_deg"], 0.05, f"Sống mái Đình Thủy Tạ lệch cột: {rf}")
        self.assertAlmostEqual(rf["spire_apex_xy"][0], lay.X_PAG, delta=0.015)
        self.assertAlmostEqual(rf["spire_apex_xy"][1], lay.Y_PAG, delta=0.015)
        self.assertEqual(rf["ceramic_roof_uv_meshes"], 3, "Mái ngói Bảo Lầu phải có đủ lớp UV ngói gốm cổ")
        self.assertEqual(self.qa["counts"]["hanging_lanterns"], 16)

    # ---- 4. Khối địa hình, bờ đá & bệ đá T2 ⊂ T1 đúc đặc kín 360° từ cốt nền ----
    def test_solid_360_grounded_bastions_and_terrain_watertight(self):
        for x, y in lay.T2_POLY:
            self.assertTrue(lay.point_in_poly(x, y, lay.T1_POLY), f"Đỉnh T2 ({x}, {y}) nhô ra ngoài T1 gây hẫng gầm")

        closed = self.qa["closed"]
        self.assertGreaterEqual(len(closed), 6)
        for name, info in closed.items():
            self.assertEqual(info["non_manifold_edges"], 0, f"Khối {name} bị hở lưới: {info}")
            self.assertLessEqual(info["z_min"], lay.Z_BOT + 0.08, f"Khối {name} không đúc đặc xuống cốt nền Z_BOT: {info}")

        self.assertEqual(self.qa["bastion"]["t2_cantilever_overhang_m"], 0.0)
        self.assertEqual(self.qa["bastion"]["medallions"], 8)
        self.assertEqual(self.qa["floating"], [], f"Có hạng mục lơ lửng: {self.qa['floating']}")

    # ---- 5. Cầu thang liền mạch, má thang trụ vuông mượt, lan can 0,90 m & walk_graph 100 % ----
    def test_unbroken_stairs_walk_graph_and_balustrades(self):
        ok, n_nodes, unreachable = lay.walk_graph_is_connected()
        self.assertTrue(ok, f"walk_graph bị đứt gãy, không tới được: {unreachable}")
        self.assertEqual(n_nodes, 12)

        c = self.qa["counts"]
        self.assertEqual(c["stairs"], 8)
        self.assertEqual(c["diagonal_aux_stairs"], 0, "Cấm bắc cầu thang phụ đâm ngang")
        self.assertEqual(c["stair_mid_clutter"], 0, "Cấm rải đèn/vật cản giữa thân cầu thang")

        for sk, st_qa in self.qa["stairs"].items():
            self.assertTrue(20.0 <= st_qa["slope_deg"] <= 36.5, f"Thang {sk} độ dốc bất hợp lý: {st_qa}")
            self.assertEqual(st_qa["end_piers"], 4, f"Má thang {sk} thiếu 4 trụ vuông đầu/cuối")
            self.assertEqual(st_qa["cheek_overhang_m"], 0.0, f"Má thang {sk} lòi gờ gây vấp: {st_qa}")

        bh = self.qa["balustrade_height_m"]
        self.assertTrue(0.85 <= bh <= 0.95, f"Chiều cao lan can sai chuẩn: {bh}")
        self.assertGreaterEqual(c["balustrade_posts"], 75)

    # ---- 6. BVHTree.overlap == 0, nằm trọn trong khay 45×45m & ngân sách <= 600k tam giác ----
    def test_zero_bvh_overlaps_and_triangle_budget(self):
        self.assertEqual(self.qa["out_of_tray"], [], f"Vật thể tràn khỏi khay sa bàn: {self.qa['out_of_tray']}")
        overlaps = self.qa["overlaps"]
        self.assertGreaterEqual(len(overlaps), 20)
        bad = {k: v for k, v in overlaps.items() if v != 0}
        self.assertEqual(bad, {}, f"Phát hiện lưới đâm xuyên nhau (BVH overlap != 0): {bad}")

        self.assertLessEqual(self.qa["unique_triangles"], 600_000)
        self.assertLessEqual(self.qa["triangles"], 600_000)
        self.assertGreaterEqual(self.qa["triangles"], 120_000)

    # ---- 7. [v2 #1] Bến đậu thuyền gỗ bờ Nam vươn hẳn ra sông đón thuyền ----
    def test_v2_south_river_pier_juts_into_open_water(self):
        dk = self.qa["docks"]
        self.assertGreaterEqual(dk["south_dock_water_protrusion_m"], 3.50, f"Bến Nam chưa nhô đủ ra sông: {dk}")
        self.assertGreaterEqual(dk["south_dock_pilings"], 6)
        self.assertGreaterEqual(dk["east_dock_pilings"], 6)

    # ---- 8. [v2 #2] Đường lát phiến đá cổ uốn vòng mượt quanh tòa tháp (0 góc vuông 90°) ----
    def test_v2_continuous_curved_flagstone_loop_around_pagoda(self):
        wk = self.qa["walkway"]
        self.assertGreaterEqual(wk["pagoda_loop_length_m"], 44.0)
        self.assertLessEqual(wk["pagoda_loop_max_turn_deg"], 14.0, f"Đường vòng quanh tháp bị gãy khúc: {wk}")
        self.assertGreaterEqual(wk["pagoda_loop_waypoint_count"], 50)

    # ---- 9. [v2 #3] Hai bên bờ sông xói mòn tự nhiên (0 tường gạch xây phẳng) ----
    def test_v2_natural_eroded_riverbanks_both_sides_zero_brick_wall(self):
        eb = self.qa["eroded_banks"]
        self.assertEqual(eb["terrain_brick_wall_faces"], 0, "Địa hình bờ sông không được dùng gạch xây phẳng")
        self.assertGreaterEqual(eb["north_bank_rock_clusters"], 18, f"Bờ Bắc thiếu ghềnh đá xói mòn: {eb}")
        self.assertGreaterEqual(eb["south_bank_rock_clusters"], 18, f"Bờ Nam thiếu ghềnh đá xói mòn: {eb}")
        self.assertLessEqual(eb["max_nw_shore_jump_m"], 1.50, f"Còn vách đứng cao sát mặt nước góc Tây Bắc: {eb}")
        self.assertLessEqual(eb["max_south_shore_jump_m"], 1.50, f"Còn vách đứng cao sát mặt nước bờ Nam: {eb}")

    # ---- 10. [v2 #4] Đế Bảo Lầu cổ kính rêu phong & hốc vòm đá sát mặt nước ----
    def test_v2_ancient_moss_draped_pagoda_bastion(self):
        bs = self.qa["bastion"]
        self.assertGreaterEqual(bs["mossy_ledge_elements"], 20, f"Đế Bảo Lầu thiếu phào rêu phong: {bs}")
        self.assertGreaterEqual(bs["water_grotto_arches"], 2, f"Đế Bảo Lầu thiếu hốc vòm đá cổ sát nước: {bs}")

    # ---- 11. [v4] Thảm lá phong Momiji rụng dưới gốc, vệt lá trôi sông & 4 luồng lá chao nghiêng trong gió thu ----
    def test_v4_fallen_momiji_carpet_river_drift_and_wind_breeze(self):
        fl = self.qa["fallen_leaves"]
        self.assertGreaterEqual(fl["ground_leaf_clusters"], 500, f"Thiếu thảm lá phong rụng dưới gốc / rìa đường đá: {fl}")
        self.assertGreaterEqual(fl["river_drift_clusters"], 100, f"Thiếu vệt lá phong 5 thùy trôi sông: {fl}")
        self.assertLessEqual(fl["max_surface_gap_m"], 0.025, f"Lá rụng mặt đất / sông bị kênh: {fl}")
        self.assertTrue(45 <= fl["wind_breeze_leaves"] <= 95, f"Số lá bay trong gió cần vừa phải tinh tế (45..95): {fl}")
        self.assertGreaterEqual(fl["min_wind_obstacle_clearance_m"], 0.42, f"Lá bay trong gió vướng vào mái/cột/thang/thuyền: {fl}")


if __name__ == "__main__":
    unittest.main()
