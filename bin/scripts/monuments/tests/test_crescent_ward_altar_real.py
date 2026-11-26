"""Kiểm định bản thật Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới (A4 `crescent-ward-altar`)
bằng cách đọc thẳng chunk JSON của .glb (không cần mở Blender).

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_crescent_ward_altar_real.py"
Biến môi trường CWA_GLB để kiểm file chỉ định (mặc định tự tìm file mới nhất trong _master, runtime hoặc scratch).
"""

from __future__ import annotations

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\crescent-ward-altar\clockwork")
SCRATCH = Path(r"E:\Akunarch\_archive\p_all\scratch")
SLUG = "crescent-ward-altar"


def glb_path() -> Path:
    if os.environ.get("CWA_GLB"):
        return Path(os.environ["CWA_GLB"])
    candidates = [
        PROJ / "_master" / f"{SLUG}.glb",
        PROJ / f"{SLUG}.glb",
        SCRATCH / "crescent_ward_altar_real_v3.glb",
        SCRATCH / "crescent_ward_altar_real_v2.glb",
        SCRATCH / "crescent_ward_altar_real_v1.glb",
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
    """Trả về (xs, ys, zs, names, node_world_mats) trong hệ trục glTF Y-up."""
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


class CrescentWardAltarRealTest(unittest.TestCase):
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

    def test_required_parts_present(self):
        required = [
            "part_seabed",
            "part_cliff",
            "part_rings",
            "part_vortex",
            "part_obelisks",
            "part_pines",
            "CWA_seabed",
            "CWA_seabed_rim",
            "CWA_water_surface",
            "CWA_water_cutaway",
            "CWA_crescent_cliff_main",
            "CWA_crescent_cliff_right",
            "CWA_cave_hollow",
            "CWA_cliff_stair",
            "CWA_ward_ring_1",
            "CWA_ward_ring_2",
            "CWA_ward_ring_3",
            "CWA_diag_stair_0",
            "CWA_diag_stair_1",
            "CWA_dock_stair",
            "CWA_arch_bridge_0",
            "CWA_arch_bridge_1",
            "CWA_boat",
            "CWA_boat_hull",
            "CWA_boat_canopy",
            "CWA_vortex_basin",
            "CWA_octagon_wall",
            "CWA_vortex_water",
            "CWA_stele",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu bộ phận bắt buộc: {n}")

    def test_dimensions_and_vertical_span(self):
        # Đĩa đáy Ø 44 m (±2.5 m cho tán thông/đá nhô), chiều cao tổng ~20 m (đáy -2 m tới ngọn thông trên đỉnh vách ~18-21 m)
        wx = self.xspan[1] - self.xspan[0]
        wz = self.zspan[1] - self.zspan[0]
        wy = self.yspan[1] - self.yspan[0]
        self.assertGreaterEqual(wx, 41.0)
        self.assertLessEqual(wx, 48.0)
        self.assertGreaterEqual(wz, 41.0)
        self.assertLessEqual(wz, 48.0)
        self.assertLessEqual(self.yspan[0], -1.8, "Đáy đĩa phải xuống tới -2 m")
        self.assertGreaterEqual(self.yspan[1], 16.0, "Đỉnh vách + thông phải đạt >= 16 m")
        self.assertLessEqual(wy, 25.0)

    def test_counts_match_concept_inventory(self):
        self.assertEqual(self.count("CWA_reef_rock_"), 6)
        self.assertEqual(self.count("CWA_waterfall_"), 4)
        self.assertEqual(self.count("CWA_ring1_arc_"), 4)
        self.assertEqual(self.count("CWA_diag_stair_"), 2)
        self.assertEqual(self.count("CWA_pillar_"), 2)
        self.assertEqual(self.count("CWA_horn_"), 2)
        self.assertEqual(self.count("CWA_pine_"), 15)

    def test_triangle_budget(self):
        tris = 0
        for m in self.g["meshes"]:
            for p in m["primitives"]:
                if "indices" in p:
                    tris += self.g["accessors"][p["indices"]]["count"] // 3
        self.assertLessEqual(tris, 600_000, f"Vượt ngân sách tam giác 600k: {tris}")

    def test_every_material_textured_and_emission_bounded(self):
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material trơn không có texture: {mat.get('name')}")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(
                    float(ext["emissiveStrength"]),
                    0.5001,
                    f"Material {mat.get('name')} vượt giới hạn emission <= 0.5",
                )

    def test_sculpts_face_outward(self):
        """Luật L8: Mọi mesh sculpt (bia đá, 2 sừng đá, 15 cây thông) có mặt trước local (-Y Blender = +Z glTF)
        phải hướng ra ngoài theo vector bán kính từ tâm công trình."""
        sculpt_names = ["CWA_stele", "CWA_horn_0", "CWA_horn_1"] + [f"CWA_pine_{i}" for i in range(15)]
        for nm in sculpt_names:
            self.assertIn(nm, self.node_mats, f"Không tìm thấy node sculpt {nm}")
            m = self.node_mats[nm]
            # Vị trí node trong mặt phẳng ngang glTF (X, Z)
            px, pz = m[0][3], m[2][3]
            r_len = math.hypot(px, pz)
            self.assertGreater(r_len, 1.0, f"Node {nm} đặt quá sát tâm (0,0)")
            rx, rz = px / r_len, pz / r_len
            # Mặt trước local trong Blender Z-up là (0, -1, 0) -> sang glTF Y-up là (0, 0, +1) (cột thứ 3 của ma trận)
            fx, fz = m[0][2], m[2][2]
            f_len = math.hypot(fx, fz)
            self.assertGreater(f_len, 1e-4, f"Vector mặt trước của {nm} bị suy biến theo phương đứng")
            fx, fz = fx / f_len, fz / f_len
            dot = fx * rx + fz * rz
            self.assertGreater(
                dot,
                0.90,
                f"Sculpt {nm} bị xoay sai hướng (dot={dot:.3f} <= 0.90 so với pháp tuyến hướng ra ngoài)",
            )


if __name__ == "__main__":
    unittest.main()
