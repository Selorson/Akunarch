"""Kiểm bản thật Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda (A3) qua chunk JSON của .glb.

Chạy: python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_behadona_nilanda_real.py"
Biến môi trường BEHADONA_GLB để kiểm file khác (mặc định: bản _master, runtime hoặc nháp scratch).
"""

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\behadona-nilanda\clockwork")
SLUG = "behadona-nilanda"
SCRATCH_GLB = Path(r"E:\Akunarch\_archive\p_all\scratch\behadona_nilanda_real_v1.glb")


def glb_path() -> Path:
    if os.environ.get("BEHADONA_GLB"):
        return Path(os.environ["BEHADONA_GLB"])
    master, runtime = PROJ / "_master" / f"{SLUG}.glb", PROJ / f"{SLUG}.glb"
    found = [p for p in (master, runtime, SCRATCH_GLB) if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else runtime


def load_gltf(p: Path) -> dict:
    b = p.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20:20 + n].decode("utf-8"))


def _mat(nd):
    if "matrix" in nd:
        m = nd["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    tx, ty, tz = nd.get("translation", [0, 0, 0])
    qx, qy, qz, qw = nd.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = nd.get("scale", [1, 1, 1])
    r = [[1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
         [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
         [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]]
    return [[r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, tx],
            [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, ty],
            [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, tz],
            [0, 0, 0, 1]]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def world_data(g: dict):
    """(minY, maxY, minX, maxX, minZ, maxZ, names, node_mats) — glTF Y-up."""
    xs, ys, zs, names = [], [], [], set()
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

    eye = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, eye)
    return min(ys), max(ys), min(xs), max(xs), min(zs), max(zs), names, node_mats


class BehadonaNilandaRealTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = glb_path()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa có {cls.path}")
        cls.g = load_gltf(cls.path)
        (
            cls.ymin,
            cls.ymax,
            cls.xmin,
            cls.xmax,
            cls.zmin,
            cls.zmax,
            cls.names,
            cls.node_mats,
        ) = world_data(cls.g)

    def count(self, prefix):
        pat = re.compile(re.escape(prefix) + r"\d+$")
        return len({n for n in self.names if pat.match(n)})

    def test_required_parts_present(self):
        required = [
            "part_base",
            "part_bridge_docks",
            "part_foliage_boat",
            "part_plinth",
            "part_pagoda_lower",
            "part_pagoda_crown",
            "BN_SubBase",
            "BN_plinth_t1",
            "BN_plinth_t2",
            "BN_stair_front_grp",
            "BN_stair_right_grp",
            "BN_ground_core",
            "BN_floor1_core",
            "BN_floor2_core",
            "BN_spire_finial",
            "BN_arch_bridge",
            "BN_ferry_pavilion",
            "BN_pavilion_roof",
            "BN_dock_left",
            "BN_dock_right",
            "BN_river_main",
            "BN_dragon_boat",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu chi tiết bắt buộc: {n}")

    def test_anti_spoil_no_characters(self):
        forbidden = [n for n in self.names if any(k in n.lower() for k in ("gorm", "rower", "person", "human", "character"))]
        self.assertEqual(forbidden, [], f"Vi phạm L2 chống spoil nhân vật: {forbidden}")

    def test_monument_dimensions(self):
        # Đỉnh chóp hồ lô đạt 30 m (±1.5 m), đế sa bàn ~36x36 m
        self.assertGreaterEqual(self.ymax, 28.5)
        self.assertLessEqual(self.ymax, 31.5)
        self.assertLess(self.ymin, -1.2, "Đế sa bàn phải xuống dưới z=0")
        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        self.assertGreaterEqual(width_x, 34.0)
        self.assertLessEqual(width_x, 40.0)
        self.assertGreaterEqual(depth_z, 34.0)
        self.assertLessEqual(depth_z, 40.0)

    def test_counts_match_concept_inventory(self):
        self.assertEqual(self.count("BN_hex_pillar_"), 40)
        self.assertEqual(self.count("BN_roof_tier_"), 4)
        self.assertEqual(self.count("BN_eave_lantern_"), 12)
        self.assertEqual(self.count("BN_floor1_win_"), 4)
        self.assertEqual(self.count("BN_floor2_win_"), 4)
        self.assertEqual(self.count("BN_plinth_medallion_"), 8)
        self.assertEqual(self.count("BN_stone_lantern_"), 8)
        self.assertEqual(self.count("BN_maple_tree_"), 15)
        self.assertEqual(self.count("BN_cliff_rock_"), 10)

    def test_sculpts_face_outward(self):
        # 1. Các sculpt đặt theo chu vi (15 cây phong + 8 đèn đá cổ) phải hướng mặt trước (-Y Blender -> +Z glTF) ra ngoài tâm (0, 0)
        radial_names = [f"BN_maple_tree_{i}" for i in range(15)] + [f"BN_stone_lantern_{i}" for i in range(8)]
        for nm in radial_names:
            self.assertIn(nm, self.node_mats, f"Thiếu node {nm}")
            m = self.node_mats[nm]
            wx, wz = m[0][3], m[2][3]
            fx, fz = m[0][2], m[2][2]
            d = math.hypot(wx, wz)
            fl = math.hypot(fx, fz)
            self.assertGreater(d, 0.5, f"{nm} đặt trùng tâm")
            self.assertGreater(fl, 1e-5, f"{nm} suy biến hướng")
            dot = (wx * fx + wz * fz) / (d * fl)
            self.assertGreater(dot, 0.90, f"{nm} quay lưng vào trong hoặc lệch hướng: dot={dot:.3f}")

        # 2. Các sculpt kiến trúc chính diện (4 tầng mái chùa, mái thủy tạ, thuyền rồng) hướng mặt trước về +Z glTF (-Y Blender)
        front_names = [f"BN_roof_tier_{i}" for i in range(4)] + ["BN_pavilion_roof", "BN_dragon_boat"]
        for nm in front_names:
            self.assertIn(nm, self.node_mats, f"Thiếu node {nm}")
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater(fl, 1e-5, f"{nm} suy biến hướng")
            self.assertGreater(fz / fl, 0.95, f"{nm} không hướng mặt trước về -Y: fz/fl={fz / fl:.3f}")

    def test_triangle_budget(self):
        tris = 0
        for m in self.g["meshes"]:
            for p in m["primitives"]:
                if "indices" in p:
                    tris += self.g["accessors"][p["indices"]]["count"] // 3
        self.assertLessEqual(tris, 600_000, f"Vượt ngân sách 600.000 tam giác: {tris}")
        self.assertGreaterEqual(tris, 25_000, f"Số tam giác quá ít ({tris}), nghi thiếu hình học")

    def test_every_material_textured(self):
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material trơn không có texture: {mat.get('name')}")


if __name__ == "__main__":
    unittest.main()
