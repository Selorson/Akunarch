"""Kiểm bản thật Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà (E4-B) qua chunk JSON của .glb.

Chạy: python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_singularity_mount_meru_real.py"
Biến môi trường MOUNT_MERU_GLB để kiểm file khác (mặc định: bản _master, runtime hoặc nháp scratch).
"""

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\singularity-mount-meru\clockwork")
SLUG = "singularity-mount-meru"
SCRATCH_V2 = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_mount_meru_real_v2.glb")
SCRATCH_GLB = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_mount_meru_real_v1.glb")


def glb_path() -> Path:
    if os.environ.get("MOUNT_MERU_GLB"):
        return Path(os.environ["MOUNT_MERU_GLB"])
    master, runtime = PROJ / "_master" / f"{SLUG}.glb", PROJ / f"{SLUG}.glb"
    found = [p for p in (master, runtime, SCRATCH_V2, SCRATCH_GLB) if p.is_file()]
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
    """(minY, maxY, minX, maxX, minZ, maxZ, names, node_mats, instanced_tris) — glTF Y-up."""
    xs, ys, zs, names = [], [], [], set()
    node_mats = {}
    instanced_tris = 0

    def walk(i, pm):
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

    eye = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, eye)
    return min(ys), max(ys), min(xs), max(xs), min(zs), max(zs), names, node_mats, instanced_tris


class SingularityMountMeruRealTest(unittest.TestCase):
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
            cls.instanced_tris,
        ) = world_data(cls.g)

    def count(self, prefix):
        pat = re.compile(re.escape(prefix) + r"\d+$")
        return len({n for n in self.names if pat.match(n)})

    def test_required_parts_present(self):
        required = [
            "part_mountain",
            "part_zigzag_stairs",
            "part_lower_shrine",
            "part_left_cluster",
            "part_summit_palace_base",
            "part_summit_palace_crown",
            "MM_meru_massif",
            "MM_SubBase",
            "MM_palace_plinth_core",
            "MM_main_sanctum_podium",
            "MM_left_cluster_plinth_core",
            "MM_lower_shrine_plinth_core",
            "MM_stair_flight_0_steps",
            "MM_stair_flight_1_steps",
            "MM_stair_flight_2_steps",
            "MM_stair_flight_3_steps",
            "MM_stair_landing_0",
            "MM_stair_landing_1",
            "MM_stair_landing_2",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu chi tiết bắt buộc: {n}")

    def test_strict_anti_spoil(self):
        # Luật L2, L4 & E4-B: cấm tuyệt đối Deva, ngai sen đá, Diệt Thần Tiễn, Đá Vàng, mây sấm sét, nhân vật/binh khí
        forbidden_tokens = (
            "deva", "throne", "lotus_throne", "arrow", "diet_than",
            "golden_stone", "lightning", "thunder", "spear", "gae_bulg", "dona",
        )
        forbidden = [n for n in self.names if any(k in n.lower() for k in forbidden_tokens)]
        self.assertEqual(forbidden, [], f"Vi phạm chống spoil E4-B: {forbidden}")

    def test_monument_dimensions(self):
        # Đỉnh đại tháp Shikhara chính đạt z ≈ 72,0 m, khối núi vuông 56×56 m
        self.assertGreaterEqual(self.ymax, 70.8)
        self.assertLessEqual(self.ymax, 73.5)
        self.assertGreaterEqual(self.ymin, -1.0)
        self.assertLessEqual(self.ymin, 0.2)
        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        self.assertGreaterEqual(width_x, 55.5)
        self.assertLessEqual(width_x, 57.5)
        self.assertGreaterEqual(depth_z, 55.5)
        self.assertLessEqual(depth_z, 57.5)

    def test_counts_match_concept_inventory(self):
        self.assertEqual(self.count("MM_shikhara_"), 12)
        self.assertEqual(self.count("MM_chhatri_"), 8)
        self.assertEqual(self.count("MM_mandapa_"), 4)
        self.assertEqual(self.count("MM_amalaka_dome_"), 5)
        self.assertEqual(self.count("MM_stair_landing_"), 3)
        for k in range(4):
            self.assertIn(f"MM_stair_flight_{k}_steps", self.names)

    def test_sculpts_face_outward(self):
        # Toàn bộ 24 sculpt (12 Shikhara + 8 Chhatri + 4 Mandapa) quay mặt trước (-Y Blender -> +Z glTF)
        # hướng ra góc camera tiền cảnh (+X, +Z trong glTF Y-up, vector chuẩn hoá ~(0.667, 0.745))
        cam_x, cam_z = 6.8 / math.hypot(6.8, 7.6), 7.6 / math.hypot(6.8, 7.6)
        sculpt_names = (
            [f"MM_shikhara_{i}" for i in range(12)]
            + [f"MM_chhatri_{i}" for i in range(8)]
            + [f"MM_mandapa_{i}" for i in range(4)]
        )
        for nm in sculpt_names:
            self.assertIn(nm, self.node_mats, f"Thiếu node sculpt {nm}")
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater(fl, 1e-5, f"{nm} suy biến ma trận hướng")
            dot = (fx * cam_x + fz * cam_z) / fl
            self.assertGreater(dot, 0.60, f"{nm} quay lưng khỏi góc nhìn tiền cảnh: dot={dot:.3f}")

    def test_triangle_budget(self):
        self.assertLessEqual(self.instanced_tris, 600_000, f"Vượt ngân sách 600.000 tam giác: {self.instanced_tris}")
        self.assertGreaterEqual(self.instanced_tris, 20_000, f"Số tam giác quá ít ({self.instanced_tris})")

    def test_every_material_textured_and_emission_bounded(self):
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material trơn không có texture: {mat.get('name')}")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(ext["emissiveStrength"], 0.55, f"Emission vượt ngưỡng cho phép: {mat.get('name')}")


if __name__ == "__main__":
    unittest.main()
