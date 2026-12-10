r"""
Bộ test TDD bản thật v2 A1 Đại Quần Thể Đền Ngũ Giác Zyberon & Đỉnh Tuyết Đen Tabaoki (`temple-of-zyberon`, 2026-12-04).
Khóa chặt cả 4 yêu cầu nâng cấp của Tác giả:
  1. Vòm đỉnh 5 sống gân vàng thẳng tâm `[0, 0]` và trùng khít `< 0,05°` với 5 đầu cột ngũ giác.
  2. Xóa hẳn 2 cầu thang phụ nhỏ hai cánh (chỉ giữ 4 cầu thang nghi lễ trung tâm liền mạch, mạng `walk_graph` vẫn liên thông 100 %).
  3. Giảm còn đúng 2 Điện Trấn Ấn chóp tháp bậc (`LU`, `RU`) + 2 Đài Tinh Bàn Cổ Tự + Đại Trận Đồ Mật Mã Cổ Tự (`>= 25` cụm cổ tự, 0 chữ Vương).
  4. Thành quách 3 tầng `T3 ⊂ T2 ⊂ T1` đúc đặc từ cốt nền `z = 0,04 m` kín 360° không hẫng gầm phía sau, có Tháp Hậu Chẩm `10,65 m`, trụ chống vát & `>= 28` bia văn tự cổ trên tường, `22/22` cặp `BVHTree.overlap == 0`.
"""

import json
import math
import os
import struct
import sys
import unittest
from pathlib import Path

MONUMENTS_DIR = Path(__file__).resolve().parents[1]
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import temple_of_zyberon_real_layout as lay  # noqa: E402

DEFAULT_GLB = Path(r"E:\Akunarch\projects\temple-of-zyberon\clockwork\temple-of-zyberon.glb")
PARTS_DIR = Path(r"E:\Akunarch\projects\temple-of-zyberon\parts")


def resolve_glb() -> Path:
    if os.environ.get("TEMPLE_OF_ZYBERON_GLB"):
        return Path(os.environ["TEMPLE_OF_ZYBERON_GLB"])
    return DEFAULT_GLB


def load_gltf(p: Path) -> dict:
    b = p.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20:20 + n].decode("utf-8"))


class TempleOfZyberonRealRedoTest(unittest.TestCase):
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

    # ---- 1. Kiểm kê đủ bộ phận v2 & chống spoil ----
    def test_required_parts_present_and_unwanted_removed(self):
        required = [
            "A1R_tray_base",
            "A1R_outer_promenade",
            "A1R_courtyard_floor",
            "A1R_inlay_strips",
            "A1R_courtyard_paths",
            "A1R_stoa_L",
            "A1R_stoa_R",
            "A1R_shrine_LU",
            "A1R_shrine_RU",
            "A1R_terrace_1",
            "A1R_terrace_1_facade",
            "A1R_terrace_2",
            "A1R_terrace_2_facade",
            "A1R_terrace_3",
            "A1R_terrace_3_facade",
            "A1R_stair_outer",
            "A1R_stair_c1",
            "A1R_stair_c2",
            "A1R_stair_c3",
            "A1R_balustrades",
            "A1R_mountain_mass",
            "A1R_mountain_snow",
            "A1R_mountain_crags",
            "A1R_lantern_pillars",
            "A1R_sacred_beacons",
            "A1R_shrine_fire_altars",
            "A1R_legacy_temple",
            "A1R_imperial_pentagonal_dome",
            "pentagonal_terrace",
            "sanctum_colonnade",
            "imperial_golden_dome",
            "sealing_stone_core",
        ]
        for i in range(5):
            required.append(f"A1R_bastion_tower_{i}")
        for i in (0, 1, 4):
            required.append(f"A1R_fort_wall_{i}")
        missing = [n for n in required if n not in self.names]
        self.assertEqual(missing, [], f"Thiếu bộ phận bắt buộc: {missing}")

        # Bắt buộc đã gỡ bỏ: vòm AI méo cũ, 2 cầu thang phụ nhỏ hai cánh & 2 đền hộp vuông dưới
        removed = (
            "sculpted_imperial_golden_dome",
            "A1R_stair_left_wing",
            "A1R_stair_right_wing",
            "A1R_shrine_LL",
            "A1R_shrine_RL",
        )
        for gone in removed:
            self.assertNotIn(gone, self.names, f"Chưa gỡ thành phần cần xóa ở v2: {gone}")

    def test_no_wang_glyph_or_spoilers(self):
        forbidden = ("wang", "王", "zyberon_statue", "gravity_spear", "soul_jar", "seal_box", "tenka", "fiora", "pha_")
        bad = [n for n in self.names if any(w in n.lower() for w in forbidden)]
        self.assertEqual(bad, [], f"Vi phạm chống spoil / chữ Vương: {bad}")

    # ---- 2. Vòm Đỉnh 5 Sống Trùng Khít Tuyệt Đối Với 5 Cây Cột (< 0,05°) ----
    def test_summit_dome_aligned_precisely_over_five_columns(self):
        for gone in ("geological_siphon_base", "subterranean_siphon_vault", "ritual_braziers", "cutaway_bedrock"):
            self.assertNotIn(gone, self.names, f"Chưa gỡ thành phần thừa của đền cũ: {gone}")
        lt = self.qa["legacy_temple"]
        self.assertAlmostEqual(lt["z_min"], lay.Z_T3, delta=0.05)
        self.assertAlmostEqual(lt["center_x"], lay.X_AX, delta=0.15)
        d_qa = self.qa["dome"]
        self.assertEqual(d_qa["apex_local_xy"], [0.0, 0.0], "Đỉnh vòm phải nằm đúng tâm (0, 0)")
        self.assertEqual(len(d_qa.get("measured_column_angles_deg", [])), 5)
        self.assertLessEqual(d_qa["max_rib_vs_column_angle_err_deg"], 0.05, f"Sống vòm lệch góc với 5 cột: {d_qa}")

    # ---- 3. Chuẩn hóa 3 mảnh cây TRELLIS (< 2°, tâm (0,0), open_edges == 0, 0 đá thô che gốc) ----
    def test_trellis_sculpts_normalized_straight_centered_and_watertight(self):
        stems = ("a1r_gold_tree", "a1r_snow_pine", "a1r_crimson_maple")
        for st in stems:
            p = PARTS_DIR / f"{st}.glb"
            self.assertTrue(p.is_file(), f"Thiếu mảnh TRELLIS chuẩn hóa: {p}")
        t_qa = self.qa["trees"]
        for st in stems:
            info = t_qa["stems"][st]
            self.assertEqual(info["open_edges"], 0, f"{st} còn biên hở: {info['open_edges']}")
            self.assertLess(info["lean_deg"], 2.0, f"{st} nghiêng >= 2°: {info['lean_deg']}")
            self.assertLessEqual(info["base_offset_m"], 0.01, f"{st} lệch tâm gốc (0,0): {info['base_offset_m']}")
        self.assertEqual(t_qa["counts"]["gold_trees"], 5)
        self.assertEqual(t_qa["counts"]["crimson_maples"], 3)
        self.assertEqual(t_qa["counts"]["snow_pines"], 6)
        for inst in t_qa["instances"]:
            self.assertLess(inst["world_lean_deg"], 2.0, f"Cây {inst['name']} đặt nghiêng: {inst}")
            self.assertLessEqual(abs(inst["support_gap"]), 0.08, f"Cây {inst['name']} bị hẫng hoặc chìm: {inst}")

    # ---- 4. Kiến trúc thẳng trục khay 0° ----
    def test_architecture_square_to_tray(self):
        ax = self.qa["axis_aligned"]
        self.assertGreaterEqual(len(ax), 10)
        bad = {k: v for k, v in ax.items() if v < 0.96}
        self.assertEqual(bad, {}, f"Kiến trúc bị xoay lệch trục khay: {bad}")

    # ---- 5. Đúng 4 cầu thang nghi lễ trung tâm liền mạch (0 cầu thang nhỏ phụ) & walk_graph liên thông 100 % ----
    def test_only_four_axial_stairs_unbroken_with_square_cheek_piers(self):
        c = self.qa["counts"]
        self.assertEqual(c["stairs"], 4, "Chỉ giữ đúng 4 cầu thang nghi lễ trung tâm (Outer, C1, C2, C3)")
        self.assertEqual(c["small_side_stairs"], 0, "Đã xóa sạch 2 cầu thang phụ nhỏ hai cánh")
        self.assertEqual(c["diagonal_aux_stairs"], 0)
        for sk, sp in lay.STAIRS.items():
            slope_deg = math.degrees(math.atan2(sp["z1"] - sp["z0"], sp["y1"] - sp["y0"]))
            self.assertTrue(20.0 <= slope_deg <= 36.0, f"Thang {sk} độ dốc bất hợp lý: {slope_deg:.1f}°")
            st_qa = self.qa["stairs"][sk]
            self.assertEqual(st_qa["end_piers"], 4)
            self.assertLessEqual(st_qa["cheek_overhang_m"], 0.02)

    def test_walkable_network_reaches_every_platform_sanctum_and_rear_walkway(self):
        g = lay.walk_graph()
        ca = g["comp_at"]
        start = ca("promenade", lay.X_AX, -24.3, 1.0)
        self.assertIsNotNone(start)
        reach = lay.reachable(g, start)

        goals = {
            "sân Đại Trận Đồ Cổ Tự": ("courtyard", lay.X_AX, -17.4),
            "hành lang chữ L bên trái (Stoa_L)": ("courtyard", -10.5, -13.0),
            "hành lang chữ L bên phải (Stoa_R)": ("courtyard", 5.5, -13.0),
            "Đài Tinh Bàn Cổ Tự phải (Astrolabe_R)": ("courtyard", 8.8, -16.2),
            "thềm T1 trục chính": ("t1", lay.X_AX, -8.0),
            "Đài Tinh Bàn Cổ Tự trái trên T1 (Astrolabe_L)": ("t1", -14.8, -5.8),
            "cánh phải T1 trước Điện Trấn Ấn Phải (Shrine_RU)": ("t1", 12.3, -7.8),
            "hành lang tuần phòng hậu thành T1": ("t1", -6.0, 21.8),
            "thềm T2 trục chính": ("t2", lay.X_AX, -1.2),
            "cánh trái T2 trước Điện Trấn Ấn Trái (Shrine_LU)": ("t2", -11.9, -1.5),
            "hành lang tuần phòng hậu thành T2": ("t2", -6.0, 20.3),
            "thềm thượng thành T3 trước Đền Đỉnh": ("t3", lay.X_AX, 5.2),
            "hành lang T3 sau lưng Đền Đỉnh": ("t3", lay.X_AX, 18.8),
        }
        for label, (reg, gx, gy) in goals.items():
            node = ca(reg, gx, gy, 1.4)
            self.assertIsNotNone(node, f"Không có ô đứng hợp lệ tại: {label}")
            self.assertIn(node, reach, f"Mạng đi bộ bị đứt, không tới được: {label}")

        for sk, ends in g["ends"].items():
            for k_end in ("stair_bottom", "stair_top", "region_bottom", "region_top"):
                self.assertIsNotNone(ends[k_end], f"Thang {sk} hở đầu nối {k_end}")
                self.assertIn(ends[k_end], reach, f"Thang {sk} ({k_end}) tách rời mạng đi bộ")

    # ---- 6. Đúng 2 Điện Trấn Ấn, Đại Trận Đồ Cổ Tự & Thành Quách Hậu Chẩm Đúc Đặc Không Rỗng Gầm ----
    def test_two_spire_sanctums_cipher_array_and_solid_enclosed_citadel(self):
        c = self.qa["counts"]
        self.assertEqual(c["side_shrines"], 2, "Giảm từ 4 hộp vuông xuống đúng 2 Điện Trấn Ấn chóp tháp bậc (LU, RU)")
        self.assertEqual(c["shrine_columns"], 24, "2 Điện Trấn Ấn × 12 cột chu vi = 24 cột")
        self.assertEqual(c["shrine_fire_altars"], 2)
        self.assertEqual(c["astrolabe_nodes"], 2, "2 Đài Tinh Bàn Cổ Tự âm sàn thay thế 2 đền dưới")
        self.assertGreaterEqual(c["cipher_glyph_tablets"], 25, "Thiếu hệ thống ký tự mật mã cổ trên trận đồ/lối đi")
        self.assertGreaterEqual(c["wall_rune_stelae"], 28, "Thiếu các ô bia khắc văn tự cổ ma mị trên các bức tường thành")
        self.assertGreaterEqual(c["citadel_buttresses"], 30, "Thiếu hệ trụ chống vát kiên cố quanh thành quách")
        self.assertGreaterEqual(c["balusters"], 200)
        self.assertTrue(0.85 <= self.qa["balustrade_height_m"] <= 0.96)
        self.assertEqual(c["lantern_pillars"], 6)
        self.assertEqual(c["sacred_beacons"], 10)
        self.assertEqual(c["courtyard_clutter_braziers"], 0)

        cit = self.qa["citadel"]
        self.assertLessEqual(cit["t1_z_min"], 0.05, "Tầng T1 phải đúc đặc sát mặt nền (không lơ lửng)")
        self.assertTrue(cit["t3_strictly_supported_by_t2"], "T3 phải nằm trọn trên mặt T2 (0% hẫng gầm phía sau)")
        self.assertTrue(cit["t2_strictly_supported_by_t1"], "T2 phải nằm trọn trên mặt T1 (0% hẫng gầm phía sau)")
        self.assertEqual(cit["rear_cantilever_overhang_m"], 0.0)

    # ---- 7. Khối đặc kín manifold (kể cả T1, T2, T3), trong khay, không lơ lửng, 22 cặp BVH overlap == 0 ----
    def test_closed_solids_no_floating_inside_tray_and_zero_bvh_overlaps(self):
        closed_bad = {k: v for k, v in self.qa["closed"].items() if v["non_manifold_edges"] != 0}
        self.assertEqual(closed_bad, {}, f"Khối địa hình/thành quách bị hở lưới: {closed_bad}")
        for must_closed in ("A1R_tray_base", "A1R_outer_promenade", "A1R_courtyard_floor", "A1R_mountain_mass", "A1R_terrace_1", "A1R_terrace_2", "A1R_terrace_3"):
            self.assertIn(must_closed, self.qa["closed"])
        self.assertEqual(self.qa["out_of_tray"], [], f"Chi tiết tràn khỏi khay: {self.qa['out_of_tray']}")
        self.assertEqual(self.qa["floating"], [], f"Vật thể lơ lửng/chìm: {self.qa['floating']}")

        overlaps = self.qa["overlaps"]
        self.assertGreaterEqual(len(overlaps), 22)
        bad_ov = {k: v for k, v in overlaps.items() if v != 0}
        self.assertEqual(bad_ov, {}, f"Các nhóm công trình/cây/núi đâm xuyên nhau (BVH overlap != 0): {bad_ov}")

    # ---- 8. Ngân sách tam giác, vật liệu PBR có texture & khớp mốc camera hero ----
    def test_hero_landmarks_and_triangle_budget(self):
        self.assertLessEqual(self.qa["unique_triangles"], 600_000)
        self.assertGreaterEqual(self.qa["unique_triangles"], 120_000)
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu thiếu texture PBR: {mat.get('name')}")

        marks = {
            "tray_left_corner": (43.0, 529.0, 12.0),
            "tray_right_corner": (1283.0, 369.0, 12.0),
            "tower_FL_top": (244.0, 439.0, 30.0),
            "tower_FB_top": (690.0, 581.0, 30.0),
            "outer_stair_bot": (416.0, 640.0, 28.0),
            "stair_c1_bot": (516.0, 496.0, 32.0),
            "summit_dome_apex": (810.0, 15.0, 34.0),
            "tabaoki_main_peak": (941.0, 115.0, 58.0),
        }
        lm = self.qa["landmarks"]
        errs = {}
        for k, (u, v, tol) in marks.items():
            pu, pv = lay.project(*lm[k])
            errs[k] = round(math.hypot(pu - u, pv - v), 1)
        bad = {k: e for k, e in errs.items() if e > marks[k][2]}
        self.assertEqual(bad, {}, f"Mốc hình học lệch quá dung sai so với concept: {errs}")


if __name__ == "__main__":
    unittest.main()
