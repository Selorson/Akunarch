r"""
Bộ kiểm thử khóa lỗi TDD cho Bản Thật Đại Thụ Dầu Rái, Nhà Trong Vách Đá & Suối 7 Phiến Đá Sừng Nam Bộ
(`singularity-nam-bo-forest` / `e2_nambo_wild_cavern`).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\monuments\tests -p "test_singularity_nam_bo_forest_real.py"
Biến môi trường SNBF_GLB để kiểm file nháp chỉ định (mặc định kiểm `projects\singularity-nam-bo-forest\clockwork\singularity-nam-bo-forest.glb`).
"""
from __future__ import annotations

import json
import math
import os
import re
import struct
import sys
import unittest
from pathlib import Path

MONUMENTS_DIR = Path(__file__).resolve().parents[1]
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import singularity_nam_bo_forest_real_layout as lay  # noqa: E402

DEFAULT_GLB = Path(r"E:\Akunarch\projects\singularity-nam-bo-forest\clockwork\singularity-nam-bo-forest.glb")


def resolve_glb() -> Path:
    if os.environ.get("SNBF_GLB"):
        return Path(os.environ["SNBF_GLB"])
    return DEFAULT_GLB


def load_gltf(p: Path) -> dict:
    b = p.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20 : 20 + n].decode("utf-8"))


def _mat(nd: dict) -> list[list[float]]:
    if "matrix" in nd:
        m = nd["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    tx, ty, tz = nd.get("translation", [0.0, 0.0, 0.0])
    qx, qy, qz, qw = nd.get("rotation", [0.0, 0.0, 0.0, 1.0])
    sx, sy, sz = nd.get("scale", [1.0, 1.0, 1.0])
    r = [
        [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
        [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
        [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)],
    ]
    return [
        [r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, tx],
        [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, ty],
        [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, tz],
        [0.0, 0.0, 0.0, 1.0],
    ]


def _mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def world_data(g: dict):
    """Trả (ymin, ymax, xmin, xmax, zmin, zmax, names, node_mats, instanced_tris) theo glTF Y-up."""
    xs, ys, zs, names = [], [], [], set()
    node_mats = {}
    instanced_tris = 0

    def walk(i: int, pm: list[list[float]]):
        nonlocal instanced_tris
        nd = g["nodes"][i]
        m = _mul(pm, _mat(nd))
        nm = nd.get("name", "")
        names.add(nm)
        if nm:
            node_mats[nm] = m
        if "mesh" in nd:
            for prim in g["meshes"][nd["mesh"]]["primitives"]:
                if "indices" in prim:
                    instanced_tris += g["accessors"][prim["indices"]]["count"] // 3
                acc = g["accessors"][prim["attributes"]["POSITION"]]
                for x in (acc["min"][0], acc["max"][0]):
                    for y in (acc["min"][1], acc["max"][1]):
                        for z in (acc["min"][2], acc["max"][2]):
                            xs.append(m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3])
                            ys.append(m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3])
                            zs.append(m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3])
        for c in nd.get("children", []):
            walk(c, m)

    eye = [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]
    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, eye)
    return min(ys), max(ys), min(xs), max(xs), min(zs), max(zs), names, node_mats, instanced_tris


class SingularityNamBoForestRealRedoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.qa_path = cls.glb_path.with_suffix(".qa.json")
        if not cls.glb_path.is_file():
            raise AssertionError(f"Chưa có file GLB: {cls.glb_path}")
        if not cls.qa_path.is_file():
            raise AssertionError(f"Chưa có file QA sidecar (.qa.json): {cls.qa_path}")
        cls.g = load_gltf(cls.glb_path)
        (
            cls.ymin,
            cls.ymax,
            cls.xmin,
            cls.xmax,
            cls.zmin,
            cls.zmax,
            cls.names,
            cls.node_mats,
            cls.instanced_tris,
        ) = world_data(cls.g)
        cls.qa = json.loads(cls.qa_path.read_text(encoding="utf-8"))

    def count_prefix(self, prefix: str) -> int:
        pat = re.compile(re.escape(prefix) + r"\d+$")
        return len({n for n in self.names if pat.match(n)})

    # ---- 1. Đủ 5 cụm tháo lắp & toàn bộ chi tiết đặc trưng Nam Bộ + Chống Spoil L4 ----
    def test_01_required_parts_cavern_features_and_anti_spoil(self):
        required = [
            "part_geology_base",
            "part_stream_horn_stones",
            "part_cavern_cliffs",
            "part_dau_rai_tree",
            "part_tropical_flora",
            "SNBF_soil_cutaway",
            "SNBF_forest_banks",
            "SNBF_karst_cliffs",
            "SNBF_cave_floor",
            "SNBF_cave_shelter_ledge",
            "SNBF_cave_leaf_bed",
            "SNBF_cave_step_0",
            "SNBF_cave_step_1",
            "SNBF_cave_step_2",
            "SNBF_stalactites",
            "SNBF_skylight_crags",
            "SNBF_stalagmites",
            "SNBF_sunbeams",
            "SNBF_karst_peaks",
            "SNBF_stream_water",
            "SNBF_upper_stream",
            "SNBF_waterfall",
            "SNBF_waterfall_foam",
            "SNBF_pebbles",
            "SNBF_horn_stones",
            "SNBF_dau_rai_tree",
            "SNBF_dau_rai_buttress_roots",
            "SNBF_fern_orchids",
            "SNBF_taro_clumps",
            "SNBF_fern_clumps",
            "SNBF_orchid_clusters",
            "SNBF_canopy_trees",
            "SNBF_mountain_shrubs",
            "SNBF_mountain_grass",
            "SNBF_vines",
        ]
        missing = [n for n in required if n not in self.names]
        self.assertEqual(missing, [], f"Thiếu chi tiết bắt buộc của E2 Nam Bộ: {missing}")

        forbidden = (
            "hokabe", "pha", "fox", "cao_me", "ong_chi",
            "meteor", "thien_thach", "house", "cabin", "hut", "cottage", "roof",
        )
        bad = [n for n in self.names if any(k in n.lower() for k in forbidden)]
        self.assertEqual(bad, [], f"Vi phạm chống spoil / dựng nhà nhân tạo trái phép: {bad}")

    # ---- 2. Đế địa chất, bờ rừng, khối núi hang đá, 5 đỉnh karst & dòng suối đúc đặc 2-manifold ----
    def test_02_geology_karst_cavern_and_stream_strictly_2manifold(self):
        closed = self.qa["closed"]
        solids = (
            "SNBF_soil_cutaway",
            "SNBF_karst_cliffs",
            "SNBF_skylight_crags",
            "SNBF_cave_floor",
            "SNBF_cave_shelter_ledge",
            "SNBF_cave_leaf_bed",
            "SNBF_stream_water",
            "SNBF_upper_stream",
        )
        for nm in solids:
            self.assertIn(nm, closed, f"Thiếu kiểm định 2-manifold cho {nm}")
            self.assertEqual(closed[nm]["open_edges"], 0, f"Khối {nm} còn cạnh biên hở: {closed[nm]}")
            self.assertEqual(closed[nm]["non_manifold_edges"], 0, f"Khối {nm} còn cạnh non-manifold: {closed[nm]}")

        # Cả 5 đỉnh núi karst hậu cảnh cũng phải kín 2-manifold
        self.assertEqual(self.count_prefix("SNBF_karst_peak_"), 5)
        for i in range(5):
            pnm = f"SNBF_karst_peak_{i}"
            self.assertIn(pnm, closed, f"Thiếu kiểm định 2-manifold cho {pnm}")
            self.assertEqual(closed[pnm]["open_edges"], 0)
            self.assertEqual(closed[pnm]["non_manifold_edges"], 0)

        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        self.assertGreaterEqual(width_x, 43.5)
        self.assertLessEqual(width_x, 52.0)
        self.assertGreaterEqual(depth_z, 33.5)
        self.assertLessEqual(depth_z, 42.0)
        self.assertLessEqual(self.ymin, -2.5, "Đáy vỉa trầm tích cắt lớp phải xuống sâu ~ -2,85 m")
        self.assertGreaterEqual(self.ymax, 24.0, "Đỉnh Đại thụ Dầu Rái phải vươn cao vượt dãy núi (> 24 m)")
        self.assertGreater(self.qa["dau_rai"]["apex_z_m"], self.qa["cavern"]["max_karst_peak_z_m"] + 1.2,
                           "Ngọn Đại thụ Dầu Rái phải vươn cao vượt đỉnh núi hậu cảnh đúng Concept")

    # ---- 3. Mảnh TRELLIS chuẩn hóa sạch (`open_edges == 0`, `lean < 1,5°`, tâm đế `(0, 0)`) & hướng camera ----
    def test_03_trellis_sculpts_clean_upright_centered_and_facing_hero(self):
        sq = self.qa["sculpts"]
        for key in ("dau_rai_tree", "canopy_tree", "fern_orchid", "horn_stone"):
            self.assertIn(key, sq, f"Thiếu QA sculpt {key}")
            info = sq[key]
            self.assertEqual(info["open_edges"], 0, f"Sculpt {key} còn open_edges: {info}")
            self.assertEqual(info["non_manifold_edges"], 0, f"Sculpt {key} còn non_manifold_edges: {info}")
            self.assertLess(info["lean_deg"], 1.5, f"Sculpt {key} nghiêng >= 1,5°: {info}")
            self.assertLessEqual(math.hypot(*info["base_center_xy"]), 0.005, f"Sculpt {key} lệch tâm đế: {info}")

        # Kiểm hướng mặt trước (+Z glTF = -Y Blender) của Đại thụ hướng về camera tiền cảnh,
        # không có mảng lá/cành gắn phụ bị tách rời, và toàn bộ chân rễ 360° ăn ngập sát mặt đất (`max_root_ground_gap_m <= 0.0`)!
        cam_len = math.hypot(6.8, 7.6)
        cam_x, cam_z = 6.8 / cam_len, 7.6 / cam_len
        self.assertIn("SNBF_dau_rai_tree", self.node_mats)
        m = self.node_mats["SNBF_dau_rai_tree"]
        fx, fz = m[0][2], m[2][2]
        f_len = math.hypot(fx, fz)
        self.assertGreater(f_len, 1e-4)
        dot = (fx / f_len) * cam_x + (fz / f_len) * cam_z
        self.assertGreater(dot, 0.90, f"Đại thụ Dầu Rái xoay sai hướng camera Hero (dot={dot:.3f})")

        detached_addons = [n for n in self.names if n.startswith(("SNBF_dau_rai_bough_", "SNBF_dau_rai_epiphyte"))]
        self.assertEqual(detached_addons, [], f"Còn chi tiết phụ tách rời trên cây: {detached_addons}")
        self.assertLessEqual(
            self.qa["dau_rai"].get("max_root_ground_gap_m", 9.9),
            0.0,
            f"Chân rễ Đại thụ Dầu Rái còn bị hở khỏi mặt đất: {self.qa['dau_rai']}",
        )

    # ---- 4. Lòng Hang Đá Lớn (16 nhũ đá, 7 măng đá, 5 tia nắng xiên) & Thảm Thực Vật Nhiệt Đới ----
    def test_04_cavern_stalactites_stalagmites_sunbeams_and_flora_counts(self):
        self.assertGreaterEqual(self.count_prefix("SNBF_stalactite_"), 14)
        self.assertGreaterEqual(self.count_prefix("SNBF_stalagmite_"), 4)
        self.assertLessEqual(self.count_prefix("SNBF_stalagmite_"), 5, "Phải giữ thoáng nền hang để làm chỗ trú ẩn tự nhiên!")
        self.assertGreaterEqual(self.count_prefix("SNBF_sunbeam_"), 4)
        self.assertGreaterEqual(self.count_prefix("SNBF_taro_clump_"), 8)
        self.assertGreaterEqual(self.count_prefix("SNBF_fern_clump_"), 14)
        self.assertGreaterEqual(self.count_prefix("SNBF_orchid_cluster_"), 6)
        self.assertGreaterEqual(self.count_prefix("SNBF_fern_orchid_"), 25)
        self.assertGreaterEqual(self.count_prefix("SNBF_canopy_tree_"), 12)
        self.assertGreaterEqual(self.count_prefix("SNBF_vine_"), 20)

        cv = self.qa["cavern"]
        self.assertTrue(25.0 <= cv["sunbeam_tilt_deg"] <= 52.0, f"Góc chiếu xiên tia nắng hang không tự nhiên: {cv}")
        self.assertEqual(cv.get("floating_stalactites", ["missing"]), [], f"Còn thạch nhũ lơ lửng không có trần đá bám: {cv}")
        self.assertEqual(cv.get("top_exposed_stalactites", ["missing"]), [], f"Còn thạch nhũ lộ ra ngoài không có vòm trần che trên: {cv}")
        self.assertGreaterEqual(cv.get("skylight_crag_count", 0), 16, f"Giếng trời thiếu mỏm đá lởm chởm tự nhiên: {cv}")
        self.assertTrue(25.0 <= cv.get("skylight_tilt_deg", 0.0) <= 48.0, f"Giếng trời phải xiên theo chiều nắng (~35°), không được thẳng đứng: {cv}")
        self.assertEqual(self.qa["flora"]["floating_trees"], [], f"Có cây rừng bị lơ lửng: {self.qa['flora']['floating_trees']}")

        self.assertGreaterEqual(self.qa["flora"].get("mountain_shrub_count", 0), 600, "Thiếu thảm cây bụi 3D phủ kín các ngọn núi!")
        self.assertGreaterEqual(self.qa["flora"].get("mountain_grass_tuft_count", 0), 900, "Thiếu thảm cỏ núi 3D phủ 360°!")

    # ---- 5. Đúng 7 Phiến Đá Sừng Nam Bộ Độc Bản Nhấp Nhô & `walk_graph` liên thông 100% ----
    def test_05_seven_horn_stones_and_walk_graph_connectivity(self):
        self.assertEqual(self.count_prefix("SNBF_horn_stone_"), 7, "Bắt buộc có chính xác 7 phiến đá sừng Nam Bộ!")

        ok, n_nodes, unreachable, max_hop = lay.walk_graph_is_connected()
        self.assertTrue(ok, f"walk_graph bị đứt gãy: {unreachable}")
        self.assertEqual(n_nodes, 16)
        self.assertLessEqual(max_hop, 3.45, f"Khoảng cách bước nhảy qua 7 phiến đá sừng quá xa: {max_hop} m")

        # Khóa lỗi v3: 7 viên đá đen phải:
        # (a) Xếp liên tiếp từ ngay cửa hang (`z_gltf < 1,5 m`) đi thẳng ra bãi cạn tiền cảnh (`z_gltf > 13,5 m`),
        # (b) Có 7 hình dáng địa chất 2-manifold độc bản khác nhau (`len(shape_kinds) == 7`, `len(stone_mesh_ids) == 7`),
        # (c) Mặt trên phẳng nhấp nhô tự nhiên để chạy nhảy, TUYỆT ĐỐI 0 CÓ MÓC CONG VỂNH LÊN (`max_hook_rise_m <= 0,06 m`)!
        zs_stones = []
        stone_mesh_ids = set()
        name_to_node = {nd.get("name"): nd for nd in self.g.get("nodes", []) if nd.get("name")}
        closed = self.qa["closed"]
        for i in range(7):
            nm = f"SNBF_horn_stone_{i}"
            self.assertIn(nm, closed)
            self.assertEqual(closed[nm]["open_edges"], 0)
            self.assertEqual(closed[nm]["non_manifold_edges"], 0)
            m = self.node_mats[nm]
            ty, tz = m[1][3], m[2][3]
            zs_stones.append(tz)
            self.assertGreaterEqual(ty, -0.35)
            self.assertLessEqual(ty, 0.35)
            if "mesh" in name_to_node[nm]:
                stone_mesh_ids.add(name_to_node[nm]["mesh"])
        self.assertEqual(len(stone_mesh_ids), 7, f"7 viên đá đen phải có 7 mesh độc bản khác nhau, nhận: {len(stone_mesh_ids)}")
        hs_qa = self.qa.get("horn_stones", {})
        self.assertEqual(len(set(hs_qa.get("shape_kinds", []))), 7, f"7 viên đá phải có 7 hình dạng địa chất khác nhau: {hs_qa}")
        self.assertLessEqual(hs_qa.get("max_hook_rise_m", 9.9), 0.06, f"Viên đá vẫn còn đầu móc cong vểnh lên: {hs_qa}")
        z_tops = [sp[2] for sp in lay.HORN_STONES_SPEC]
        self.assertGreaterEqual(max(z_tops) - min(z_tops), 0.12, f"7 viên đá thiếu độ nhấp nhô cao thấp tự nhiên: {z_tops}")
        self.assertEqual(zs_stones, sorted(zs_stones), f"7 viên đá đen không xếp tuần tự từ cửa hang đi ra tiền cảnh: {zs_stones}")
        self.assertLessEqual(zs_stones[0], 1.50, f"Viên đá đầu tiên phải đặt sát cửa hang: z_gltf={zs_stones[0]}")
        self.assertGreaterEqual(zs_stones[-1], 13.50, f"Viên đá cuối phải dẫn ra bãi cạn tiền cảnh: z_gltf={zs_stones[-1]}")

    # ---- 6. BVHTree.overlap == 0, vật liệu PBR chuẩn glTF & ngân sách <= 600k tam giác ----
    def test_06_zero_bvh_overlaps_pbr_materials_and_triangle_budget(self):
        self.assertEqual(self.qa["out_of_envelope"], [], f"Vật thể tràn khỏi bao sa bàn: {self.qa['out_of_envelope']}")
        overlaps = self.qa["overlaps"]
        self.assertGreaterEqual(len(overlaps), 16)
        bad = {k: v for k, v in overlaps.items() if v != 0}
        self.assertEqual(bad, {}, f"Phát hiện giao cắt lưới BVHTree.overlap != 0: {bad}")

        for mat in self.g.get("materials", []):
            nm = mat.get("name", "")
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{nm}' thiếu texture PBR")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(float(ext["emissiveStrength"]), 0.5001, f"Vật liệu '{nm}' vượt trần emission 0.5: {ext}")

        self.assertLessEqual(self.qa["unique_triangles"], 600_000)
        self.assertLessEqual(self.qa["triangles"], 600_000)
        self.assertLessEqual(self.instanced_tris, 600_000)
        self.assertGreaterEqual(self.instanced_tris, 80_000)


if __name__ == "__main__":
    unittest.main()
