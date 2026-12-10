r"""
Bộ kiểm thử khóa lỗi TDD cho Bản Thật A4 (`crescent-ward-altar` / `a4_crescent_moon_sea`):
Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới.

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\monuments\tests -p "test_crescent_ward_altar_real.py"
Biến môi trường CWA_GLB để kiểm file nháp chỉ định (mặc định kiểm `projects\crescent-ward-altar\clockwork\crescent-ward-altar.glb`).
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

import crescent_ward_altar_real_layout as lay  # noqa: E402

DEFAULT_GLB = Path(r"E:\Akunarch\projects\crescent-ward-altar\clockwork\crescent-ward-altar.glb")
PARTS_DIR = Path(r"E:\Akunarch\projects\crescent-ward-altar\parts")


def resolve_glb() -> Path:
    if os.environ.get("CWA_GLB"):
        return Path(os.environ["CWA_GLB"])
    return DEFAULT_GLB


def load_gltf(p: Path) -> dict:
    b = p.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20:20 + n].decode("utf-8"))


class CrescentWardAltarRealRedoTest(unittest.TestCase):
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

    # ---- 1. Kiểm kê đủ bộ phận bắt buộc & loại sạch chi tiết lỗi / spoil ----
    def test_01_required_parts_and_zero_forbidden_clutter(self):
        required = [
            "part_seabed",
            "part_cliff",
            "part_rings",
            "part_vortex",
            "part_obelisks",
            "part_pines",
            "A4R_seabed_disc",
            "A4R_front_rim_outcrop",
            "A4R_bay_water",
            "A4R_submerged_reefs",
            "A4R_cliff_main",
            "A4R_cliff_right",
            "A4R_cliff_basalt_crags",
            "A4R_cave_portal",
            "A4R_waterfalls",
            "A4R_waterfall_foam",
            "A4R_ring1_wnw",
            "A4R_ring1_se",
            "A4R_ring1_trim",
            "A4R_altar_t1",
            "A4R_altar_t2",
            "A4R_altar_t3_octagon",
            "A4R_altar_moss_trim",
            "A4R_octagon_rune_rim",
            "A4R_vortex_water",
            "A4R_vortex_swirl_foam",
            "A4R_stele_pedestal",
            "A4R_crescent_stele",
            "A4R_horn_N",
            "A4R_horn_S",
            "A4R_horn_W",
            "A4R_horn_E",
            "A4R_bridge_cave_nw",
            "A4R_balustrades",
            "A4R_canopy_boat",
        ]
        for sk in lay.STAIRS:
            required.append(f"A4R_stair_{sk}")
        for pid, *_ in lay.PINE_SPECS:
            required.append(f"A4R_pine_{pid}")

        missing = [n for n in required if n not in self.names]
        self.assertEqual(missing, [], f"Thiếu bộ phận bắt buộc: {missing}")

        # Khóa cứng phản hồi tác giả: cấm cầu thừa ĐN (`A4R_bridge_shore_se`), cấm thang thừa sau Bia (`A4R_stair_radial_ne`), cấm sừng thẳng (`A4R_obelisk_*`)
        self.assertNotIn("A4R_bridge_shore_se", self.names, "Chưa xóa mố cầu thừa Đông Nam trong vùng khoanh đỏ")
        self.assertNotIn("A4R_stair_radial_ne", self.names, "Chưa xóa cầu thang thừa phía sau Bia Đá")
        self.assertNotIn("A4R_obelisk_N", self.names, "Còn trụ thẳng Bắc — cả 4 sừng phải cong hết")
        self.assertNotIn("A4R_obelisk_S", self.names, "Còn trụ thẳng Nam — cả 4 sừng phải cong hết")

        forbidden = ("fried_egg", "tenka", "fiora", "pha_", "scathach", "eldarin_soul", "forced_crystal")
        bad = [n for n in self.names if any(w in n.lower() for w in forbidden)]
        self.assertEqual(bad, [], f"Còn chi tiết cấm / spoil: {bad}")

    # ---- 2. Bia Đá Trăng Khuyết chuẩn hóa (< 1,5°, tâm (0,0), open_edges == 0, lộ trọn chân) ----
    def test_02_crescent_stele_normalized_watertight_and_exposed(self):
        stele_glb = PARTS_DIR / "a4r_crescent_stele.glb"
        self.assertTrue(stele_glb.is_file(), f"Thiếu mảnh Bia Trăng chuẩn hóa: {stele_glb}")
        st = self.qa["stele"]
        self.assertEqual(st["open_edges"], 0, f"Bia Trăng còn biên hở: {st}")
        self.assertEqual(st["non_manifold_edges"], 0, f"Bia Trăng chưa kín 2-manifold: {st}")
        self.assertLess(st["lean_deg"], 1.5, f"Bia Trăng nghiêng >= 1,5°: {st}")
        self.assertLessEqual(st["base_offset_m"], 0.015, f"Bia Trăng lệch tâm đế: {st}")
        # Chân đế Bia Trăng phải ăn khít vững chắc xuống mặt bệ đá (-0,10 m <= support_gap_m <= 0,0 m, cấm hở > 0!)
        self.assertLessEqual(st["support_gap_m"], 0.0, f"Bia Trăng bị hở trên mặt bệ: {st}")
        self.assertGreaterEqual(st["support_gap_m"], -0.10, f"Bia Trăng chìm quá sâu vào bệ: {st}")
        self.assertEqual(st["foot_cover_stones"], 0, "Cấm đắp đá thô che lấp chân chạm trổ của Bia Trăng")
        # Mặt trước (-Y local) của Bia Trăng đặt ở Đông Bắc (+45°) phải hướng chính xác về Tây Nam (-135°)
        self.assertGreaterEqual(st["front_facing_sw_dot"], 0.998, f"Bia Trăng quay sai hướng: {st}")
        self.assertGreaterEqual(st["back_lum_after"], 0.22, f"Mặt lưng Bia Trăng còn bị tối đen: {st}")
        self.assertLessEqual(st["back_lum_after"], 0.45, f"Mặt lưng Bia Trăng bị trắng bệch: {st}")

    # ---- 3. Đồng tâm chuẩn xác, T_{k+1} ⊂ T_k đúc đặc 360° & đối xứng gương Sừng/Trụ ----
    def test_03_concentric_terraces_watertight_360_and_mirror_monuments(self):
        for x, y in lay.T3_POLY:
            self.assertTrue(lay.point_in_poly(x, y, lay.T2_POLY), f"Đỉnh T3 ({x}, {y}) nhô ngoài T2")
        for x, y in lay.T2_POLY:
            self.assertTrue(lay.point_in_poly(x, y, lay.T1_POLY), f"Đỉnh T2 ({x}, {y}) nhô ngoài T1")

        closed = self.qa["closed"]
        expected_z_support = {
            "A4R_seabed_disc": lay.Z_BOT,
            "A4R_bay_water": lay.Z_BED,
            "A4R_cliff_main": lay.Z_BED,
            "A4R_cliff_right": lay.Z_BED,
            "A4R_ring1_wnw": lay.Z_BED,
            "A4R_ring1_se": lay.Z_BED,
            "A4R_altar_t1": lay.Z_BED,
            "A4R_altar_t2": lay.Z_T1,
            "A4R_altar_t3_octagon": lay.Z_T2,
        }
        for nm, z_sup in expected_z_support.items():
            self.assertIn(nm, closed, f"Thiếu kiểm định khối đặc cho {nm}")
            info = closed[nm]
            self.assertEqual(info["non_manifold_edges"], 0, f"Khối {nm} bị hở lưới non-manifold: {info}")
            self.assertLessEqual(info["z_min"], z_sup + 0.03, f"Khối {nm} không hạ sát nền đỡ ({z_sup}): {info}")

        sym = self.qa["symmetry"]
        self.assertLessEqual(sym["altar_concentric_offset_m"], 0.005)
        self.assertTrue(sym.get("all_four_horns_curved"), "Cả 4 sừng trên T2 phải là sừng đá cong hướng tâm")
        self.assertEqual(sym.get("curved_horn_count"), 4)
        self.assertLessEqual(sym["horns_mirror_err_m"], 0.005)
        self.assertEqual(sym["ring1_open_breaks"], 2, "Vành hành lang Ring 1 phải khuyết mở đúng hai bên")
        self.assertGreaterEqual(self.qa["altar_detail"]["mossy_cornice_elements"], 24)
        self.assertGreaterEqual(self.qa["altar_detail"]["colonnade_bays"], 26)
        self.assertGreaterEqual(self.qa["altar_detail"]["glowing_rune_glyphs"], 48)

    # ---- 4. Vách đá vòng cung lưỡi liềm xói mòn bazan rêu 360°, hang đá, thác nước & rừng thông ----
    def test_04_eroded_crescent_cliffs_cave_waterfalls_and_pines(self):
        cl = self.qa["cliffs"]
        self.assertEqual(cl["brick_or_flat_wall_faces"], 0, "Cấm tường trụ trơn hoặc gạch xây phẳng trên vách đá")
        self.assertEqual(cl["sharp_crescent_tips"], 2, "Vách đá vòng cung phải có đúng 2 mũi nhọn lưỡi liềm hai đầu")
        self.assertGreaterEqual(cl["basalt_crag_clusters"], 48, f"Vách đá thiếu ghềnh đá bazan xói mòn 360°: {cl}")
        self.assertTrue(cl["cave_recessed_into_cliff"], "Cổng vòm hang đá phải khoét sâu vào vách trái")

        wf = self.qa["waterfalls"]
        self.assertEqual(wf["count"], 4)
        self.assertEqual(wf["with_rock_spring_source"], 4, "Mọi dòng thác phải có hốc nguồn suối đá phía trên")
        self.assertEqual(wf["flat_disc_foam_count"], 0, "Cấm đĩa bọt tròn kiểu 'trứng ốp'")

        pines = self.qa["pines"]
        self.assertEqual(pines["count"], len(lay.PINE_SPECS))
        self.assertEqual(self.qa["floating"], [], f"Có cây thông / chi tiết bị lơ lửng: {self.qa['floating']}")
        for p_inst in pines["instances"]:
            self.assertLess(p_inst["lean_deg"], 2.0)
            self.assertLessEqual(abs(p_inst["support_gap_m"]), 0.12, f"Thông {p_inst['name']} hẫng/chìm: {p_inst}")

    # ---- 5. Mặt cắt kính nước trong suốt, đá ngầm rêu, thuyền mui gỗ thoáng & mạng cầu thang/cầu vòm ----
    def test_05_glass_water_cutaway_boat_stairs_bridges_and_walk_graph(self):
        wt = self.qa["water"]
        self.assertGreaterEqual(wt["cutaway_transmission"], 0.80, "Mặt cắt kính nước chưa đủ trong suốt")
        self.assertLessEqual(wt["cutaway_alpha"], 0.42, "Alpha mặt cắt kính nước quá đục trong glTF/WebGL")
        self.assertEqual(wt["submerged_reef_count"], 11)
        self.assertLessEqual(wt["max_reef_z"], lay.Z_WATER - 0.12, "Đá ngầm không được chọc thủng mặt kính nước")
        self.assertGreaterEqual(wt["vortex_funnel_depth_m"], 3.0, "Hồ Xoáy Bát Giác phải có phễu xoáy sâu thật sự")

        bt = self.qa["boat"]
        self.assertAlmostEqual(bt["waterline_z"], lay.Z_WATER, delta=0.03)
        self.assertGreaterEqual(bt["min_clearance_to_stairs_and_rocks_m"], 1.20, f"Thuyền quá sát bậc/đá: {bt}")

        ok, n_nodes, unreachable = lay.walk_graph_is_connected()
        self.assertTrue(ok, f"walk_graph đứt gãy, không đi bộ tới được: {unreachable}")
        self.assertEqual(n_nodes, 10)

        self.assertEqual(self.qa["counts"]["radial_stairs"], 3)
        self.assertEqual(self.qa["counts"]["dock_stairs"], 1)
        self.assertEqual(self.qa["counts"]["arch_bridges"], 1)
        self.assertEqual(self.qa["counts"]["stair_mid_clutter"], 0)
        for sk, st_qa in self.qa["stairs"].items():
            self.assertTrue(18.0 <= st_qa["slope_deg"] <= 38.0, f"Thang {sk} độ dốc bất hợp lý: {st_qa}")
            self.assertEqual(st_qa["end_piers"], 4, f"Thang {sk} thiếu 4 trụ vuông đầu/cuối má thang")
            self.assertEqual(st_qa["cheek_overhang_m"], 0.0, f"Má thang {sk} lòi mấu gây vấp: {st_qa}")

        bh = self.qa["balustrade_height_m"]
        self.assertTrue(0.85 <= bh <= 0.95, f"Chiều cao lan can sai chuẩn: {bh}")

    # ---- 6. BVHTree.overlap == 0, vật liệu phi kim chuẩn UV & ngân sách <= 600k tam giác ----
    def test_06_zero_bvh_overlaps_nonmetallic_pbr_and_triangle_budget(self):
        self.assertEqual(self.qa["out_of_envelope"], [], f"Vật thể tràn khỏi sa bàn: {self.qa['out_of_envelope']}")
        overlaps = self.qa["overlaps"]
        self.assertGreaterEqual(len(overlaps), 22)
        bad = {k: v for k, v in overlaps.items() if v != 0}
        self.assertEqual(bad, {}, f"Phát hiện va chạm lưới BVHTree.overlap != 0: {bad}")

        for mat in self.g.get("materials", []):
            nm = mat.get("name", "")
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{nm}' thiếu texture PBR")
            met = float(pbr.get("metallicFactor", 1.0))
            self.assertLessEqual(met, 0.05, f"Bản thật A4 không dùng kim loại bóng trên '{nm}': metallic={met}")

        self.assertLessEqual(self.qa["unique_triangles"], 600_000)
        self.assertLessEqual(self.qa["triangles"], 600_000)
        self.assertGreaterEqual(self.qa["triangles"], 95_000)


if __name__ == "__main__":
    unittest.main()
