"""Kiểm bản thật Cao Nguyên Ánh Sáng & Thánh Thôn Cổ Thụ Eldarin (A2 `eldarin-sanctuary-village`) qua chunk JSON của .glb.

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_eldarin_sanctuary_village_real.py"
Biến môi trường ELDARIN_GLB để kiểm file khác (mặc định: bản mới nhất giữa _master, runtime và nháp scratch).
"""

from __future__ import annotations

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\eldarin-sanctuary-village\clockwork")
SLUG = "eldarin-sanctuary-village"
SCRATCH_GLB = Path(r"E:\Akunarch\_archive\p_all\scratch\eldarin_sanctuary_village_real_v1.glb")
SCRATCH_GLB_V2 = Path(r"E:\Akunarch\_archive\p_all\scratch\eldarin_sanctuary_village_real_v2.glb")
SCRATCH_GLB_V3 = Path(r"E:\Akunarch\_archive\p_all\scratch\eldarin_sanctuary_village_real_v3.glb")
TREE_CENTER_BLENDER = (1.6, 9.6)  # (X, Y) Blender -> (X, -Z) glTF


def glb_path() -> Path:
    if os.environ.get("ELDARIN_GLB"):
        return Path(os.environ["ELDARIN_GLB"])
    master = PROJ / "_master" / f"{SLUG}.glb"
    runtime = PROJ / f"{SLUG}.glb"
    proj_root = Path(r"E:\Akunarch\projects\eldarin-sanctuary-village") / f"{SLUG}.glb"
    found = [p for p in (master, runtime, proj_root, SCRATCH_GLB_V3, SCRATCH_GLB_V2, SCRATCH_GLB) if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else SCRATCH_GLB_V3


def load_gltf(p: Path) -> dict:
    b = p.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20 : 20 + n].decode("utf-8"))


def _mat(nd):
    if "matrix" in nd:
        m = nd["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    tx, ty, tz = nd.get("translation", [0, 0, 0])
    qx, qy, qz, qw = nd.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = nd.get("scale", [1, 1, 1])
    r = [
        [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
        [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
        [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)],
    ]
    return [
        [r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, tx],
        [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, ty],
        [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, tz],
        [0, 0, 0, 1],
    ]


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


class EldarinSanctuaryVillageRealTest(unittest.TestCase):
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

    def count(self, prefix: str) -> int:
        pat = re.compile(re.escape(prefix) + r"\d+$")
        return len({n for n in self.names if pat.match(n)})

    def test_required_parts_present(self):
        required = [
            "part_cliff_water",
            "part_paths_bridge",
            "part_village",
            "part_portal",
            "part_sacred_tree",
            "ESV_cliff_terrain",
            "ESV_lake_water",
            "ESV_waterfall_0",
            "ESV_waterfall_1",
            "ESV_cobble_path",
            "ESV_curved_stair_grp",
            "ESV_stone_bridge",
            "ESV_wooden_dock",
            "ESV_wooden_boat",
            "ESV_stone_arch",
            "ESV_tree_trunk",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu bộ phận bắt buộc: {n}")

    def test_anti_spoil_and_forbidden_elements(self):
        # L2 & L4: không tượng Eldarin, không Eryndra Lumielle, không Thất Diệp Nhất Chi Hoa
        forbidden = [
            n
            for n in self.names
            if any(k in n.lower() for k in ("statue", "lumielle", "eryndra", "seven_leaf", "that_diep"))
        ]
        self.assertEqual(forbidden, [], f"Vi phạm chống spoil L4: {forbidden}")

    def test_monument_dimensions(self):
        # Ngọn cổ thụ đạt z ≈ 50 m (±2.5 m), khối nền ~40×40 m
        self.assertGreaterEqual(self.ymax, 47.5)
        self.assertLessEqual(self.ymax, 52.5)
        self.assertLess(self.ymin, -1.0, "Đáy vách đá phải xuống dưới z=0")
        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        self.assertGreaterEqual(width_x, 36.0)
        self.assertLessEqual(width_x, 44.0)
        self.assertGreaterEqual(depth_z, 36.0)
        self.assertLessEqual(depth_z, 44.0)

    def test_counts_match_concept_inventory(self):
        self.assertEqual(self.count("ESV_house_"), 4)
        self.assertEqual(self.count("ESV_canopy_cluster_"), 9)
        self.assertEqual(self.count("ESV_waterfall_"), 2)
        self.assertEqual(self.count("ESV_stair_step_"), 12)
        self.assertEqual(self.count("ESV_fence_"), 2)
        self.assertEqual(self.count("ESV_barrel_"), 6)
        self.assertEqual(self.count("ESV_pine_"), 4)
        self.assertEqual(self.count("ESV_lantern_"), 6)

    def test_sculpts_face_outward(self):
        # Mặt trước lúc nặn (-Y Blender) chuyển sang glTF Y-up là trục +Z cục bộ (cột 2 của ma trận 4x4)
        # 1. Cổng vòm đá rêu và thân cổ thụ phải hướng mặt trước về phía góc camera trước-phải (+X, +Z glTF)
        cam_dir_x, cam_dir_z = math.sin(math.radians(45.0)), math.cos(math.radians(45.0))
        for nm in ("ESV_stone_arch", "ESV_tree_trunk", "ESV_canopy_cluster_0"):
            self.assertIn(nm, self.node_mats, f"Thiếu sculpt {nm}")
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater(fl, 1e-5, f"{nm} suy biến hướng")
            dot = (fx * cam_dir_x + fz * cam_dir_z) / fl
            self.assertGreater(dot, 0.95, f"{nm} không quay mặt trước về hướng camera: dot={dot:.3f}")

        # 2. 8 cụm tán cầu xung quanh (ESV_canopy_cluster_1..8) phải hướng mặt trước ra ngoài tâm cổ thụ
        tcx, tcz = TREE_CENTER_BLENDER[0], -TREE_CENTER_BLENDER[1]
        for i in range(1, 9):
            nm = f"ESV_canopy_cluster_{i}"
            self.assertIn(nm, self.node_mats, f"Thiếu sculpt {nm}")
            m = self.node_mats[nm]
            dx, dz = m[0][3] - tcx, m[2][3] - tcz
            fx, fz = m[0][2], m[2][2]
            d = math.hypot(dx, dz)
            fl = math.hypot(fx, fz)
            self.assertGreater(d, 0.5, f"{nm} đặt trùng tâm cổ thụ")
            self.assertGreater(fl, 1e-5, f"{nm} suy biến hướng")
            dot = (dx * fx + dz * fz) / (d * fl)
            self.assertGreater(dot, 0.95, f"{nm} không quay mặt ra ngoài tán cây: dot={dot:.3f}")

    def test_triangle_budget(self):
        tris = 0
        for m in self.g["meshes"]:
            for p in m["primitives"]:
                if "indices" in p:
                    tris += self.g["accessors"][p["indices"]]["count"] // 3
        self.assertLessEqual(tris, 600_000, f"Vượt ngân sách 600.000 tam giác: {tris}")
        self.assertGreaterEqual(tris, 15_000, f"Số tam giác quá ít ({tris})")

    def test_every_material_textured(self):
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material trơn thiếu baseColorTexture: {mat.get('name')}")


if __name__ == "__main__":
    unittest.main()
