"""Kiểm định bản thật Đại Thụ Dầu Rái, Lòng Hang Vách Đá & Suối 7 Phiến Đá Sừng Nam Bộ
(E2 `singularity-nam-bo-forest`) bằng cách đọc thẳng chunk JSON của .glb (không cần mở Blender).

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_singularity_nam_bo_forest_real.py"
"""

from __future__ import annotations

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\singularity-nam-bo-forest\clockwork")
SCRATCH = Path(r"E:\Akunarch\_archive\p_all\scratch")
SLUG = "singularity-nam-bo-forest"


def glb_path() -> Path:
    if os.environ.get("SNBF_GLB"):
        return Path(os.environ["SNBF_GLB"])
    candidates = [
        PROJ / "_master" / f"{SLUG}.glb",
        PROJ / f"{SLUG}.glb",
        SCRATCH / "singularity_nam_bo_forest_real_v2.glb",
        SCRATCH / "singularity_nam_bo_forest_real_v1.glb",
    ]
    found = [p for p in candidates if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else candidates[-1]


def load_gltf(p: Path) -> dict:
    b = p.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20 : 20 + n].decode("utf-8"))


def _mat(nd):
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


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def world_data(g: dict):
    xs, ys, zs = [], [], []
    names = set()
    node_mats = {}

    def walk(i, pm):
        nd = g["nodes"][i]
        m = _mul(pm, _mat(nd))
        nm = nd.get("name", "")
        names.add(nm)
        if nm:
            node_mats[nm] = m
        if "mesh" in nd:
            for prim in g["meshes"][nd["mesh"]]["primitives"]:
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
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs)), names, node_mats


class SingularityNamBoForestRealTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = glb_path()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa có {cls.path}")
        cls.g = load_gltf(cls.path)
        cls.xspan, cls.yspan, cls.zspan, cls.names, cls.node_mats = world_data(cls.g)

    def count(self, prefix: str) -> int:
        pat = re.compile(re.escape(prefix) + r"\d+$")
        return len({n for n in self.names if pat.match(n)})

    def test_required_parts_present_and_no_extra_house(self):
        required = [
            "part_geology_base",
            "part_stream_horn_stones",
            "part_cavern_cliffs",
            "part_dau_rai_tree",
            "part_tropical_flora",
            "SNBF_soil_cutaway",
            "SNBF_forest_banks",
            "SNBF_karst_cliffs",
            "SNBF_cave_interior",
            "SNBF_cave_floor",
            "SNBF_cave_step_0",
            "SNBF_cave_step_1",
            "SNBF_cave_step_2",
            "SNBF_stalactites",
            "SNBF_karst_peaks",
            "SNBF_stream_water",
            "SNBF_waterfall",
            "SNBF_pebbles",
            "SNBF_horn_stones",
            "SNBF_dau_rai_tree",
            "SNBF_fern_orchids",
            "SNBF_canopy_trees",
            "SNBF_vines",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu bộ phận bắt buộc: {n}")

    def test_dimensions_and_vertical_span(self):
        # Sa bàn 44 × 34 m, đáy cắt lớp đất z ≈ -4 m, đỉnh núi đá vôi & cây dầu rái cao ~30-32 m
        wx = self.xspan[1] - self.xspan[0]
        wz = self.zspan[1] - self.zspan[0]
        wy = self.yspan[1] - self.yspan[0]
        self.assertGreaterEqual(wx, 42.0)
        self.assertLessEqual(wx, 52.0)
        self.assertGreaterEqual(wz, 32.0)
        self.assertLessEqual(wz, 44.0)
        self.assertLessEqual(self.yspan[0], -3.6, "Đáy khối đất cắt lớp phải xuống tới ~ -4 m")
        self.assertGreaterEqual(self.yspan[1], 29.5, "Đỉnh cây dầu rái & núi đá vôi nền phải đạt ~30–32 m")
        self.assertGreaterEqual(wy, 33.5)
        self.assertLessEqual(wy, 40.0)

    def test_counts_match_concept_inventory(self):
        self.assertEqual(self.count("SNBF_horn_stone_"), 7, "Phải có đúng 7 phiến đá sừng")
        self.assertEqual(self.count("SNBF_stalactite_"), 14, "Phải có ~14 nhũ đá trần hang")
        self.assertEqual(self.count("SNBF_karst_peak_"), 4, "Phải có đúng 4 đỉnh núi đá vôi nền")
        self.assertGreaterEqual(self.count("SNBF_fern_orchid_"), 25, "Phải có ~30 bụi ráy/dương xỉ/lan tím")
        self.assertGreaterEqual(self.count("SNBF_canopy_tree_"), 10, "Phải có ~10-12 cây rừng nền")
        self.assertGreaterEqual(self.count("SNBF_vine_"), 18, "Phải có ~20 dây leo rủ")

    def test_triangle_budget(self):
        tris = 0
        for m in self.g["meshes"]:
            for p in m["primitives"]:
                if "indices" in p:
                    tris += self.g["accessors"][p["indices"]]["count"] // 3
        self.assertLessEqual(tris, 600_000, f"Vượt ngân sách tam giác 600k: {tris}")

    def test_no_spoilers_no_house_and_materials_valid(self):
        forbidden = (
            "hokabe",
            "pha",
            "fox",
            "cao_me",
            "ong_chi",
            "meteor",
            "thien_thach",
            "house",
            "cabin",
            "hut",
            "cottage",
            "roof",
        )
        for nm in self.names:
            low = nm.lower()
            for kw in forbidden:
                self.assertNotIn(kw, low, f"Vi phạm chống spoil L4 / tự dựng nhà trong tên node: {nm}")
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material trơn không có texture: {mat.get('name')}")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(
                    float(ext["emissiveStrength"]),
                    0.5001,
                    f"Material {mat.get('name')} vượt giới hạn emission <= 0.5 (Luật L2/L4)",
                )

    def test_sculpts_face_outward(self):
        """Luật L8: Cả 4 nhóm sculpt (cây dầu rái, 7 phiến đá sừng, ráy/dương xỉ/lan tím, cây rừng nền)
        đều quay mặt trước (-Y Blender = +Z glTF) ra hướng camera tiền cảnh (+6.8, +7.6 trong mặt phẳng XZ glTF)."""
        cam_len = math.hypot(6.8, 7.6)
        cam_x, cam_z = 6.8 / cam_len, 7.6 / cam_len
        sculpt_nodes = (
            ["SNBF_dau_rai_tree"]
            + [f"SNBF_horn_stone_{i}" for i in range(7)]
            + [f"SNBF_fern_orchid_{i}" for i in range(30)]
            + [f"SNBF_canopy_tree_{i}" for i in range(12)]
        )
        for nm in sculpt_nodes:
            self.assertIn(nm, self.node_mats, f"Thiếu sculpt node {nm}")
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            f_len = math.hypot(fx, fz)
            self.assertGreater(f_len, 1e-4, f"Sculpt {nm} suy biến trục Z glTF")
            dot = (fx / f_len) * cam_x + (fz / f_len) * cam_z
            self.assertGreater(dot, 0.90, f"Sculpt {nm} xoay ngược/sai hướng mặt trước (dot={dot:.3f})")


if __name__ == "__main__":
    unittest.main()
