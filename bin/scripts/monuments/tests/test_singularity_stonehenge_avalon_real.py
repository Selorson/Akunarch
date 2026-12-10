r"""
Bộ kiểm thử khóa lỗi TDD cho Bản Thật Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge
(`singularity-stonehenge-avalon` / `e7_stonehenge_avalon`).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\monuments\tests -p "test_singularity_stonehenge_avalon_real.py" -v
Biến môi trường STONEHENGE_AVALON_GLB để kiểm file nháp chỉ định (mặc định kiểm `projects\singularity-stonehenge-avalon\clockwork\singularity-stonehenge-avalon.glb`).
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

import singularity_stonehenge_avalon_real_layout as lay  # noqa: E402

DEFAULT_GLB = Path(r"E:\Akunarch\projects\singularity-stonehenge-avalon\clockwork\singularity-stonehenge-avalon.glb")


def resolve_glb() -> Path:
    if os.environ.get("STONEHENGE_AVALON_GLB"):
        return Path(os.environ["STONEHENGE_AVALON_GLB"])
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
    """Trả (ymin, ymax, xmin, xmax, zmin, zmax, names, node_mats, instanced_tris) theo không gian glTF Y-up."""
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


def material_emission_strength(mat_dict: dict) -> float:
    ef = mat_dict.get("emissiveFactor", [0.0, 0.0, 0.0])
    base_e = max(float(c) for c in ef) if ef else 0.0
    ext = (mat_dict.get("extensions") or {}).get("KHR_materials_emissive_strength") or {}
    mult = float(ext.get("emissiveStrength", 1.0))
    return base_e * mult


class SingularityStonehengeAvalonRealRedoTest(unittest.TestCase):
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

    # ---- 1. Đủ toàn bộ hạng mục thiết kế 1:1 & Chống spoil cốt truyện ----
    def test_01_required_parts_counts_and_anti_spoil(self):
        required = [
            "part_base_and_runes",
            "part_stonehenge_circle",
            "part_avalon_oak_and_chest",
            "part_celtic_village",
            "part_glass_dome",
            "SSA_base_disc",
            "SSA_rune_ring_outer",
            "SSA_ground_turf",
            "SSA_rune_ring_sanctum_outer",
            "SSA_rune_ring_sanctum_mid",
            "SSA_rune_ring_inner",
            "SSA_chest_dais",
            "SSA_root_pedestal",
            "SSA_octagon_chest",
            "SSA_chest_lid",
            "SSA_blue_crystal",
            "SSA_avalon_oak",
            "SSA_oak_root_buttresses",
            "SSA_village_cottage_front",
            "SSA_small_shed",
            "SSA_stone_well",
            "SSA_wooden_cart",
            "SSA_dome_base_collar",
            "SSA_glass_dome",
        ]
        missing = [n for n in required if n not in self.names]
        self.assertEqual(missing, [], f"Thiếu bộ phận bắt buộc: {missing}")

        self.assertEqual(self.count_prefix("SSA_sarsen_pillar_"), 35)
        self.assertEqual(self.count_prefix("SSA_sarsen_lintel_"), 16)
        self.assertEqual(self.count_prefix("SSA_bluestone_"), 15)
        self.assertEqual(self.count_prefix("SSA_fallen_stone_"), 10)
        self.assertEqual(self.count_prefix("SSA_roundhouse_"), 3)
        self.assertEqual(self.count_prefix("SSA_rect_house_"), 2)
        self.assertEqual(self.count_prefix("SSA_fence_"), 4)
        self.assertEqual(self.count_prefix("SSA_flank_tree_"), 3)

        forbidden = ("arya", "fenrys", "portal", "teleport", "light_beam", "laser_beam", "character", "statue", "scathach")
        bad = [n for n in self.names if any(k in n.lower() for k in forbidden)]
        self.assertEqual(bad, [], f"Vi phạm chống spoil L2/L3: {bad}")

    # ---- 2. Các khối đặc 2-manifold (`open_edges == 0`, `non_manifold_edges == 0`) & Kích thước tổng thể ----
    def test_02_watertight_2manifold_solids_and_envelope(self):
        closed = self.qa["closed"]
        solids = (
            "SSA_base_disc",
            "SSA_dome_base_collar",
            "SSA_ground_turf",
            "SSA_chest_dais",
            "SSA_root_pedestal",
            "SSA_octagon_chest",
            "SSA_chest_lid",
            "SSA_blue_crystal",
        )
        for nm in solids:
            self.assertIn(nm, closed, f"Thiếu kiểm định khối đặc 2-manifold cho {nm}")
            self.assertEqual(closed[nm]["open_edges"], 0, f"Khối {nm} còn biên hở: {closed[nm]}")
            self.assertEqual(closed[nm]["non_manifold_edges"], 0, f"Khối {nm} còn cạnh non-manifold: {closed[nm]}")

        vq = self.qa["village"]
        self.assertEqual(vq["houses_open_edges"], 0, f"Nhà Celtic còn biên hở: {vq}")
        self.assertEqual(vq["houses_non_manifold_edges"], 0, f"Nhà Celtic còn cạnh non-manifold: {vq}")
        self.assertEqual(vq["floating_structures"], [], f"Công trình làng Celtic bị lơ lửng: {vq['floating_structures']}")
        self.assertEqual(vq["inverted_roofs"], [], f"Phát hiện mái lán/giếng bị ngược chữ V: {vq['inverted_roofs']}")

        sq = self.qa["stonehenge"]
        self.assertEqual(sq["stones_open_edges"], 0)
        self.assertEqual(sq["stones_non_manifold_edges"], 0)
        self.assertGreaterEqual(sq["fallen_stones"], 8, f"Thiếu các phiến cự thạch đổ nằm tự nhiên: {sq}")
        self.assertEqual(sq["sanctum_rune_rings_count"], 3)
        self.assertLess(
            sq["max_village_house_r_m"] + 1.5,
            sq["outer_henge_r_m"],
            f"Ngôi làng Celtic chưa nằm trọn bên trong Đại Vòng Cự Thạch Stonehenge: {sq}",
        )
        for w_nm, w_off in sq["ward_center_offsets_m"].items():
            self.assertLessEqual(w_off, 0.05, f"Vòng ma pháp bảo vệ {w_nm} bị lệch khỏi chính tâm (0, 0): {w_off}")

        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        self.assertGreaterEqual(width_x, 71.0)
        self.assertLessEqual(width_x, 73.5)
        self.assertGreaterEqual(depth_z, 71.0)
        self.assertLessEqual(depth_z, 73.5)
        self.assertGreaterEqual(self.ymin, -0.2)
        self.assertLessEqual(self.ymin, 0.2)
        self.assertGreaterEqual(self.ymax, 36.5)
        self.assertLessEqual(self.ymax, 40.0)

    # ---- 3. Đại Thụ Sồi Avalon TRELLIS sạch, thẳng đứng `< 1,5°`, quay phù điêu về tiền cảnh & 0 xuyên vòm ----
    def test_03_avalon_oak_upright_clean_facing_front_and_inside_dome(self):
        oq = self.qa["avalon_oak"]
        self.assertEqual(oq["source_glb"], "e7r_avalon_oak.glb")
        self.assertEqual(oq["open_edges"], 0)
        self.assertEqual(oq["non_manifold_edges"], 0)
        self.assertLess(oq["lean_deg"], 1.5, f"Đại thụ sồi nghiêng >= 1.5°: {oq}")
        self.assertLessEqual(oq["base_offset_xy_m"], 0.01, f"Tâm đế sồi lệch (0,0): {oq}")
        self.assertEqual(oq["dome_penetration_verts"], 0, f"Tán sồi xuyên vòm pha lê: {oq}")
        self.assertGreaterEqual(oq["min_dome_clearance_m"], 0.25, f"Tán sồi quá sát vòm pha lê: {oq}")
        self.assertGreaterEqual(oq["root_mound_fill_depth_m"], 2.0, f"Gốc Đại thụ sồi chưa được lấp đầy gầm rễ: {oq}")

        # Kiểm tra hướng mặt trước (-Y Blender -> +Z cục bộ glTF) hướng về Camera Hero (+X, +Z trong glTF Y-up)
        cam_x, cam_z = math.sqrt(0.5), math.sqrt(0.5)
        m = self.node_mats["SSA_avalon_oak"]
        fx, fy, fz = m[0][2], m[1][2], m[2][2]
        nrm = math.sqrt(fx * fx + fy * fy + fz * fz)
        self.assertGreater(nrm, 1e-5)
        dot_cam = (fx / nrm) * cam_x + (fz / nrm) * cam_z
        self.assertGreater(dot_cam, 0.85, f"Đại thụ sồi bị xoay lệch mặt phù điêu khỏi hướng Hero (dot={dot_cam:.3f})")

        # Toàn bộ cảnh 0 đỉnh nào xuyên ra ngoài vòm kính (ngoài phần đế tròn dưới z = 2.4 m)
        dq = self.qa["dome"]
        self.assertEqual(dq["scene_dome_penetration_objects"], [], f"Có vật thể xuyên thủng vòm kính: {dq}")

    # ---- 4. Vòm Bán Cầu Pha Lê Kết Giới BLEND trong suốt, không đục trắng & trần Emission ----
    def test_04_glass_dome_crystal_clear_blend_and_emission_caps(self):
        mats = {m.get("name", ""): m for m in self.g.get("materials", [])}
        self.assertIn("SSA_glass_dome", mats)
        self.assertEqual(mats["SSA_glass_dome"].get("alphaMode"), "BLEND")

        dq = self.qa["dome"]
        self.assertLessEqual(dq["body_mean_alpha"], 0.045, f"Vòm kính quá đục làm mờ cảnh bên trong: {dq}")
        self.assertGreaterEqual(dq["crown_rune_peak_alpha"], 0.14, f"Thiếu vòng trận đồ cổ tự mờ trên đỉnh vòm: {dq}")
        self.assertEqual(dq["crown_tilt_deg"], 0.0, f"Vòng ma pháp đỉnh vòm chưa đặt đúng chính tâm đỉnh: {dq}")
        self.assertLessEqual(dq["shell_layers"], 1, "Vòm kính nhiều lớp dễ gây đen bounce trong Cycles")

        for mname, mdict in mats.items():
            pbr = mdict.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{mname}' thiếu texture PBR")
            strength = material_emission_strength(mdict)
            if "blue_crystal" in mname.lower():
                self.assertGreaterEqual(strength, 0.45, "Tinh thể lam ngọc chưa đủ sáng rực rỡ")
                self.assertLessEqual(strength, 0.601, f"{mname} vượt trần emission 0.6: {strength}")
            else:
                self.assertLessEqual(strength, 0.401, f"{mname} vượt trần emission 0.4: {strength}")

    # ---- 5. Bệ Rương Bát Giác đồng tâm tuyệt đối với 3 vòng cổ tự & `walk_graph` liên thông 100% ----
    def test_05_concentric_sanctum_chest_and_walk_graph_connected(self):
        cq = self.qa["sanctum_chest"]
        self.assertLessEqual(cq["concentric_offset_m"], 0.002, f"Bệ rương lệch tâm 3 vòng cổ tự: {cq}")
        self.assertGreaterEqual(cq["root_strands_count"], 18)
        self.assertTrue(95.0 <= cq["lid_open_deg"] <= 120.0)

        ok, n_nodes, unreachable, max_slope = lay.walk_graph_status()
        self.assertTrue(ok, f"walk_graph bị đứt đoạn: {unreachable}")
        self.assertGreaterEqual(n_nodes, 16)
        self.assertLessEqual(max_slope, 26.0, f"Đường đi bộ quá dốc ({max_slope}°)")

        tr = self.qa["traffic"]
        self.assertEqual(tr["blocked_walk_edges"], [], f"Vật cản chắn ngang lối đi bộ walk_graph: {tr['blocked_walk_edges']}")
        self.assertGreaterEqual(tr["portal_clear_width_m"], 2.4)
        self.assertGreaterEqual(tr["portal_clear_height_m"], 4.5)

    # ---- 6. `BVHTree.overlap == 0` trên toàn bộ các nhóm công trình & Ngân sách `<= 600k` tam giác ----
    def test_06_zero_bvh_overlaps_and_triangle_budget(self):
        self.assertEqual(self.qa["out_of_envelope"], [], f"Vật thể tràn khỏi đế sa bàn: {self.qa['out_of_envelope']}")
        overlaps = self.qa["overlaps"]
        self.assertGreaterEqual(len(overlaps), 20)
        bad = {k: v for k, v in overlaps.items() if v != 0}
        self.assertEqual(bad, {}, f"Phát hiện giao cắt lưới BVHTree.overlap != 0: {bad}")

        self.assertLessEqual(self.qa["unique_triangles"], 600_000)
        self.assertLessEqual(self.qa["triangles"], 600_000)
        self.assertLessEqual(self.instanced_tris, 600_000)
        self.assertGreaterEqual(self.instanced_tris, 95_000)


if __name__ == "__main__":
    unittest.main()
