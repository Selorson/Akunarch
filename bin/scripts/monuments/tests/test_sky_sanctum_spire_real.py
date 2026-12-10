r"""
Bộ kiểm thử khóa lỗi TDD cho Bản Thật A5 (`sky-sanctum-spire` / `a5_sky_archipelago`):
Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi.

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\monuments\tests -p "test_sky_sanctum_spire_real.py"
Biến môi trường SSS_GLB để kiểm file nháp chỉ định (mặc định kiểm `projects\sky-sanctum-spire\clockwork\sky-sanctum-spire.glb`).
"""
from __future__ import annotations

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

import sky_sanctum_spire_real_layout as lay  # noqa: E402

DEFAULT_GLB = Path(r"E:\Akunarch\projects\sky-sanctum-spire\clockwork\sky-sanctum-spire.glb")
PARTS_DIR = Path(r"E:\Akunarch\projects\sky-sanctum-spire\parts")


def resolve_glb() -> Path:
    if os.environ.get("SSS_GLB"):
        return Path(os.environ["SSS_GLB"])
    return DEFAULT_GLB


def load_gltf(p: Path) -> dict:
    b = p.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20:20 + n].decode("utf-8"))


class SkySanctumSpireRealRedoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.qa_path = cls.glb_path.with_suffix(".qa.json")
        if not cls.glb_path.is_file():
            raise AssertionError(f"Chưa có file GLB: {cls.glb_path}")
        if not cls.qa_path.is_file():
            raise AssertionError(f"Chưa có file QA sidecar (.qa.json): {cls.qa_path}")
        cls.g = load_gltf(cls.glb_path)
        cls.names = {nd.get("name", "") for nd in cls.g.get("nodes", [])}
        cls.qa = json.loads(cls.qa_path.read_text(encoding="utf-8"))

    # ---- 1. Kiểm kê đủ bộ phận bắt buộc & loại sạch chi tiết rác / spoil ----
    def test_01_required_parts_and_zero_clutter_or_spoilers(self):
        required = [
            "part_main_island",
            "part_satellites",
            "part_bridges",
            "part_airship",
            "part_tower",
            "part_armillary",
            "A5R_island_main",
            "A5R_island_main_crags",
            "A5R_plaza_flagstones",
            "A5R_plaza_parapet",
            "A5R_tower_dais",
            "A5R_obelisk_N",
            "A5R_obelisk_S",
            "A5R_obelisk_E",
            "A5R_obelisk_W",
            "A5R_island_nw",
            "A5R_island_ne",
            "A5R_island_se",
            "A5R_sat_peak_nw",
            "A5R_sat_peak_ne",
            "A5R_sat_peak_se",
            "A5R_bonsai_nw",
            "A5R_bonsai_ne",
            "A5R_bonsai_se",
            "A5R_bridge_nw",
            "A5R_bridge_ne",
            "A5R_bridge_se",
            "A5R_chains_nw",
            "A5R_chains_ne",
            "A5R_chains_se",
            "A5R_stair_sw",
            "A5R_pier_viaduct_sw",
            "A5R_guardrails",
            "A5R_winged_airship",
            "A5R_tower_core",
            "A5R_tower_columns_trim",
            "A5R_portal_sw",
            "A5R_lancet_windows",
            "A5R_armillary_cradle",
            "A5R_armillary_horizon",
            "A5R_armillary_rings",
            "A5R_armillary_polar_arrow",
            "A5R_rainbow_star_crystal",
            "A5R_clouds_soft",
        ]
        missing = [n for n in required if n not in self.names]
        self.assertEqual(missing, [], f"Thiếu bộ phận bắt buộc: {missing}")

        forbidden = ("character", "crew", "pilot", "person", "tenka", "fiora", "pha_", "scathach", "mushroom_cap")
        bad = [n for n in self.names if any(w in n.lower() for w in forbidden)]
        self.assertEqual(bad, [], f"Còn chi tiết cấm / spoil: {bad}")

    # ---- 2. Phi Thuyền TRELLIS chuẩn hóa & 3 Cây Bonsai Trắng Ngà 2-manifold sạch ----
    def test_02_trellis_airship_and_ivory_bonsais_clean_and_clear(self):
        airship_glb = PARTS_DIR / "a5r_winged_airship.glb"
        self.assertTrue(airship_glb.is_file(), f"Thiếu mảnh Phi Thuyền chuẩn hóa: {airship_glb}")

        air = self.qa["airship"]
        self.assertEqual(air["open_edges"], 0, f"Phi thuyền còn biên hở: {air}")
        self.assertEqual(air["non_manifold_edges"], 0, f"Phi thuyền còn cạnh non-manifold: {air}")
        self.assertLess(air["lean_deg"], 1.5, f"Phi thuyền nghiêng cột buồm >= 1,5°: {air}")
        self.assertLessEqual(air["base_offset_m"], 0.015, f"Phi thuyền lệch tâm đế: {air}")
        self.assertGreaterEqual(air["facing_sw_dot"], 0.995, f"Phi thuyền không hướng mũi về Tây Nam (-135°): {air}")
        self.assertGreaterEqual(air["min_clearance_m"], 0.40, f"Phi thuyền quá sát trụ cầu/đảo: {air}")
        self.assertLessEqual(air["min_clearance_m"], 2.80, f"Phi thuyền đậu quá xa cầu cảng: {air}")

        bon = self.qa["bonsais"]
        self.assertEqual(bon["count"], 3)
        self.assertEqual(bon["smooth_mushroom_caps"], 0, "Cấm đội chỏm cầu/nấm trơn lên cây bonsai")
        for sk in ("nw", "ne", "se"):
            self.assertIn(sk, bon["instances"], f"Thiếu bonsai trên đảo {sk}")
            bi = bon["instances"][sk]
            self.assertEqual(bi["open_edges"], 0, f"Bonsai {sk} còn biên hở: {bi}")
            self.assertEqual(bi["non_manifold_edges"], 0, f"Bonsai {sk} còn non-manifold: {bi}")
            self.assertGreaterEqual(bi["leaf_floret_clusters"], 75, f"Bonsai {sk} tán thưa thiếu chùm lá nhỏ: {bi}")
            self.assertLessEqual(bi["support_gap_m"], 0.02, f"Bonsai {sk} bị hẫng lơ lửng: {bi}")
            self.assertGreaterEqual(bi["support_gap_m"], -0.22, f"Bonsai {sk} chìm quá sâu: {bi}")
            self.assertTrue(bi["has_mossy_backing_peak"], f"Đảo {sk} thiếu mỏm đá rêu tựa lưng sau bonsai")

    # ---- 3. Bốn Đảo Bay đúc đặc 2-manifold 360° địa tầng nâu đỏ - rêu & Mây trắng biên mờ ----
    def test_03_four_floating_islands_2manifold_360_geology_and_soft_clouds(self):
        closed = self.qa["closed"]
        must_be_2manifold = (
            "A5R_island_main",
            "A5R_island_nw",
            "A5R_island_ne",
            "A5R_island_se",
            "A5R_tower_dais",
            "A5R_tower_core",
            "A5R_pier_viaduct_sw",
        )
        for nm in must_be_2manifold:
            self.assertIn(nm, closed, f"Thiếu kiểm định khối đặc cho {nm}")
            self.assertEqual(closed[nm]["non_manifold_edges"], 0, f"Khối {nm} không kín 2-manifold: {closed[nm]}")
            self.assertEqual(closed[nm]["open_edges"], 0, f"Khối {nm} còn biên hở: {closed[nm]}")

        isl = self.qa["islands"]
        self.assertEqual(isl["smooth_cone_or_flat_brick_faces"], 0, "Cấm làm khối nón trơn hoặc tường gạch phẳng dưới đảo")
        self.assertGreaterEqual(isl["geological_strata_bands"], 3, "Thiếu phân tầng địa chất rêu oliu -> nâu đỏ -> đá xám sẫm")
        self.assertGreaterEqual(isl["eroded_crag_ribs_360"], 96, f"Thiếu khối đá nứt xói mòn 360° quanh bụng 4 đảo: {isl}")
        self.assertLessEqual(closed["A5R_island_main"]["z_min"], -24.0, "Chóp đáy đảo chính chưa vươn sâu tự nhiên")
        self.assertTrue(isl["paved_stone_with_moss_turf"], "Mặt đảo phải lát phiến đá sáng xen thảm cỏ rêu tự nhiên")
        self.assertEqual(self.qa["floating_rocks"], [], f"Còn đá trôi lơ lửng ngoài đảo: {self.qa['floating_rocks']}")

        cld = self.qa["clouds"]
        self.assertGreaterEqual(cld["bank_count"], 5)
        self.assertEqual(cld["alpha_mode"], "BLEND", "Mây phải dùng vật liệu bán trong suốt BLEND")
        self.assertEqual(cld["hard_opaque_cloud_meshes"], 0, "Cấm làm cục mây đa giác xám cứng OPAQUE")
        self.assertLessEqual(cld["outer_border_alpha_max"], 0.02, "Biên texture mây chưa tan mờ mịn về 0.0")

    # ---- 4. Tháp Bát Giác 2 Tầng, Cổng Gỗ TN, 15 Cửa Sổ Gothic, 4 Tháp Bút & Hỗn Thiên Nghi Cầu Vồng ----
    def test_04_octagonal_tower_gothic_lancets_obelisks_and_rainbow_armillary(self):
        tw = self.qa["tower"]
        self.assertLessEqual(tw["concentric_offset_m"], 0.005, "Tháp Bát Giác lệch tâm so với thềm tròn")
        self.assertEqual(tw["tiers"], 2)
        self.assertEqual(tw["fluted_corner_columns"], 16, "Phải có đủ 8 × 2 cột góc soi rãnh trên 2 tầng")
        self.assertEqual(tw["gilded_cornice_bands"], 3)
        self.assertTrue(tw["has_octagonal_rooftop_parapet"])
        self.assertGreaterEqual(tw["portal_facing_sw_dot"], 0.998, "Cửa vòm đôi gỗ không hướng thẳng trục Tây Nam (-135°)")
        self.assertEqual(tw["portal_wooden_leaves"], 2, "Cổng chính phải là cửa vòm đôi 2 cánh gỗ")
        self.assertEqual(tw["gothic_lancet_windows"], 15, "Phải có đúng 7 cửa sổ Tầng 1 + 8 cửa sổ Tầng 2 = 15 ô")
        self.assertTrue(tw["lancet_has_tracery_rosette"], "Cửa sổ vòm nhọn phải có đố chia & hoa văn đỉnh vòm")

        ob = self.qa["obelisks"]
        self.assertEqual(ob["count"], 4)
        self.assertLessEqual(ob["symmetry_err_m"], 0.005)
        self.assertGreaterEqual(ob["carved_relief_panels"], 16, "4 Trụ Tháp Bút phải có chạm nổi trên cả 4 mặt")

        arm = self.qa["armillary"]
        self.assertTrue(arm["double_horizon_ring"], "Thiếu vành chân trời ngang kép khắc độ")
        self.assertGreaterEqual(arm["crossed_rings_count"], 5)
        self.assertTrue(arm["has_diagonal_polar_arrow"])
        self.assertGreaterEqual(arm["crystal_polyhedral_points"], 8)
        self.assertGreaterEqual(arm["crystal_rainbow_hues"], 7)
        self.assertLessEqual(arm["crystal_emission_strength"], 0.6001)

    # ---- 5. Mạng Cầu Chữ Thập, Xích Sắt Catenary, Cầu Cảng 3 Nhịp Vòm & `walk_graph` ----
    def test_05_cross_bridges_catenary_chains_3arch_pier_and_walk_graph(self):
        ok, n_nodes, unreachable = lay.walk_graph_is_connected()
        self.assertTrue(ok, f"walk_graph đứt gãy, không đi bộ tới được: {unreachable}")
        self.assertEqual(n_nodes, 14)

        br = self.qa["bridges_and_pier"]
        self.assertEqual(br["stepped_arch_bridges"], 3)
        self.assertEqual(br["catenary_chain_assemblies"], 6, "Mỗi cầu vòm phải có xích võng catenary + dây xích thả")
        self.assertGreaterEqual(br["total_3d_chain_links"], 150, "Xích treo phải là mắt xích 3D thật, không phải dải phẳng")
        self.assertEqual(br["sw_viaduct_arch_spans"], 3, "Cầu Cảng Tây Nam bắt buộc đúng 3 nhịp vòm đá như concept!")
        self.assertEqual(br["stair_mid_clutter"], 0)
        self.assertEqual(br.get("blocked_mouths", []), [], f"Tường lan can chắn ngang miệng cầu/thang: {br.get('blocked_mouths')}")

        for k, st_qa in br["flights"].items():
            self.assertEqual(st_qa["end_piers"], 4, f"Cầu/thang {k} thiếu 4 trụ vuông khóa má thang")
            self.assertEqual(st_qa["cheek_overhang_m"], 0.0, f"Má thang {k} lòi mấu gây vấp: {st_qa}")
            self.assertLessEqual(st_qa["slope_deg"], 38.0, f"Độ dốc cầu/thang {k} quá gắt: {st_qa}")

        bh = self.qa["balustrade_height_m"]
        self.assertTrue(0.85 <= bh <= 0.95, f"Chiều cao lan can sai chuẩn: {bh}")

    # ---- 6. BVHTree.overlap == 0, vật liệu PBR đầy đủ & ngân sách <= 600k tam giác ----
    def test_06_zero_bvh_overlaps_pbr_materials_and_triangle_budget(self):
        self.assertEqual(self.qa["out_of_envelope"], [], f"Vật thể tràn khỏi sa bàn: {self.qa['out_of_envelope']}")
        overlaps = self.qa["overlaps"]
        self.assertGreaterEqual(len(overlaps), 24)
        bad = {k: v for k, v in overlaps.items() if v != 0}
        self.assertEqual(bad, {}, f"Phát hiện va chạm lưới BVHTree.overlap != 0: {bad}")

        for mat in self.g.get("materials", []):
            nm = mat.get("name", "")
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{nm}' thiếu texture PBR")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(float(ext["emissiveStrength"]), 0.6001, f"Vật liệu '{nm}' vượt trần emission 0.6")

        self.assertLessEqual(self.qa["unique_triangles"], 600_000)
        self.assertLessEqual(self.qa["triangles"], 600_000)
        self.assertGreaterEqual(self.qa["triangles"], 110_000)


if __name__ == "__main__":
    unittest.main()
