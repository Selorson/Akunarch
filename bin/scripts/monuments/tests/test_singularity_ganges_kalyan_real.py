"""Kiểm bản thật Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan`) qua chunk JSON của .glb.

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_singularity_ganges_kalyan_real.py" -v
"""

from __future__ import annotations

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\singularity-ganges-kalyan\clockwork")
SLUG = "singularity-ganges-kalyan"
SCRATCH_GLB = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_ganges_kalyan_real_v1.glb")
SCRATCH_GLB_V2 = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_ganges_kalyan_real_v2.glb")


def glb_path() -> Path:
    if os.environ.get("GANGES_KALYAN_GLB"):
        return Path(os.environ["GANGES_KALYAN_GLB"])
    master = PROJ / "_master" / f"{SLUG}.glb"
    runtime = PROJ / f"{SLUG}.glb"
    proj_root = Path(r"E:\Akunarch\projects\singularity-ganges-kalyan") / f"{SLUG}.glb"
    found = [p for p in (master, runtime, proj_root, SCRATCH_GLB_V2, SCRATCH_GLB) if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else SCRATCH_GLB_V2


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


class SingularityGangesKalyanRealTest(unittest.TestCase):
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
            "part_embankment",
            "part_boat_trough",
            "part_sheds",
            "part_forge_props",
            "part_tamarind_tree",
            "SGK_courtyard_paving",
            "SGK_river_water",
            "SGK_wooden_boat",
            "SGK_mooring_rope",
            "SGK_quench_trough",
            "SGK_shed_left",
            "SGK_shed_right",
            "SGK_thatch_roof",
            "SGK_anvil_stump",
            "SGK_ukku_furnace",
            "SGK_tamarind_tree",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu bộ phận bắt buộc: {n}")

    def test_anti_spoil_and_no_iron_box_under_anvil(self):
        # L2/L3: cấm nhân vật Kalyan/Dona, cấm hộp sắt dưới chân đe, cấm chuông đeo hông / Đá Vàng
        forbidden = [
            n
            for n in self.names
            if any(
                k in n.lower()
                for k in ("kalyan", "dona", "iron_box", "secret_box", "chest", "meteor", "gold_stone", "hip_bell")
            )
        ]
        self.assertEqual(forbidden, [], f"Vi phạm chống spoil L2/L3: {forbidden}")
        # Đáy gốc đe phải đứng ngay trên mặt sân z = 1.80 m (glTF Y = 1.80 m), không kê hộp sắt bên dưới
        anvil_m = self.node_mats["SGK_anvil_stump"]
        self.assertAlmostEqual(anvil_m[1][3], 1.80, delta=0.05)

    def test_monument_dimensions(self):
        # Nền ~17×13 m; tán cây me Ø ~16 m xoay 45° nên hộp bao AABB (16 * sqrt(2) ≈ 22.6 m) <= 23.5 m
        self.assertGreaterEqual(self.ymax, 14.2)
        self.assertLessEqual(self.ymax, 17.5)
        self.assertLess(self.ymin, -0.3)
        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        self.assertGreaterEqual(width_x, 16.5)
        self.assertLessEqual(width_x, 23.5)
        self.assertGreaterEqual(depth_z, 13.0)
        self.assertLessEqual(depth_z, 23.5)

    def test_counts_match_concept_inventory(self):
        self.assertEqual(self.count("SGK_stair_left_"), 8)
        self.assertEqual(self.count("SGK_stair_right_"), 6)
        self.assertEqual(self.count("SGK_weapon_rack_"), 4)
        self.assertEqual(self.count("SGK_wall_tool_"), 10)
        self.assertEqual(self.count("SGK_pot_"), 14)
        self.assertEqual(self.count("SGK_log_stool_"), 3)

    def test_sculpts_face_outward(self):
        # Mặt trước lúc nặn (-Y Blender) chuyển sang glTF Y-up là trục +Z cục bộ (cột 2 ma trận 4x4)
        cam_dir_x, cam_dir_z = math.sin(math.radians(45.0)), math.cos(math.radians(45.0))
        for nm in ("SGK_tamarind_tree", "SGK_thatch_roof", "SGK_anvil_stump"):
            self.assertIn(nm, self.node_mats, f"Thiếu sculpt {nm}")
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater(fl, 1e-5, f"{nm} suy biến hướng")
            dot = (fx * cam_dir_x + fz * cam_dir_z) / fl
            self.assertGreater(dot, 0.95, f"{nm} không quay mặt trước về camera: dot={dot:.3f}")

        # 2 giá binh khí ở lán trái hướng +X glTF, 2 giá ở lán phải hướng +Z glTF (-Y Blender) -> đều quay ra sân trước
        expected_rack_dirs = (
            ("SGK_weapon_rack_0", (1.0, 0.0)),
            ("SGK_weapon_rack_1", (1.0, 0.0)),
            ("SGK_weapon_rack_2", (0.0, 1.0)),
            ("SGK_weapon_rack_3", (0.0, 1.0)),
        )
        for nm, (ex, ez) in expected_rack_dirs:
            self.assertIn(nm, self.node_mats, f"Thiếu {nm}")
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater(fl, 1e-5)
            dot = (fx * ex + fz * ez) / fl
            self.assertGreater(dot, 0.95, f"{nm} quay ngược vào tường: dot={dot:.3f}")

    def test_triangle_budget(self):
        tris = 0
        for m in self.g["meshes"]:
            for p in m["primitives"]:
                if "indices" in p:
                    tris += self.g["accessors"][p["indices"]]["count"] // 3
                else:
                    tris += self.g["accessors"][p["attributes"]["POSITION"]]["count"] // 3
        self.assertGreater(tris, 3_000)
        self.assertLessEqual(tris, 600_000, f"Vượt ngân sách 600k tam giác: {tris}")

    def test_every_material_textured(self):
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu {mat.get('name')} thiếu baseColorTexture")


if __name__ == "__main__":
    unittest.main()
