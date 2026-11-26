"""Kiểm định bản thật Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi (A5 `sky-sanctum-spire`)
bằng cách đọc thẳng chunk JSON của .glb (không cần mở Blender).

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_sky_sanctum_spire_real.py"
"""

from __future__ import annotations

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\sky-sanctum-spire\clockwork")
SCRATCH = Path(r"E:\Akunarch\_archive\p_all\scratch")
SLUG = "sky-sanctum-spire"


def glb_path() -> Path:
    if os.environ.get("SSS_GLB"):
        return Path(os.environ["SSS_GLB"])
    candidates = [
        PROJ / "_master" / f"{SLUG}.glb",
        PROJ / f"{SLUG}.glb",
        SCRATCH / "sky_sanctum_spire_real_v2.glb",
        SCRATCH / "sky_sanctum_spire_real_v1.glb",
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


class SkySanctumSpireRealTest(unittest.TestCase):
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
            "part_main_island",
            "part_satellites",
            "part_bridges",
            "part_airship",
            "part_tower",
            "part_armillary",
            "SSS_main_island",
            "SSS_plaza_stone",
            "SSS_tower_dais",
            "SSS_tower_walls",
            "SSS_entrance",
            "SSS_tower_crown",
            "SSS_arm_horizon_band",
            "SSS_arm_arrow_shaft",
            "SSS_rainbow_crystal",
            "SSS_dock_viaduct",
            "SSS_airship",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu bộ phận bắt buộc: {n}")

    def test_dimensions_and_vertical_span(self):
        # Đảo vệ tinh trải ngang ~41-46 m, chiều cao ~44 m (đáy chóp đá z ≈ -17 m → đỉnh hỗn thiên nghi/mũi tên z ≈ +27 m)
        wx = self.xspan[1] - self.xspan[0]
        wz = self.zspan[1] - self.zspan[0]
        wy = self.yspan[1] - self.yspan[0]
        self.assertGreaterEqual(wx, 38.0)
        self.assertLessEqual(wx, 50.0)
        self.assertGreaterEqual(wz, 36.0)
        self.assertLessEqual(wz, 50.0)
        self.assertLessEqual(self.yspan[0], -15.5, "Đáy đảo chính phải sâu tới ~ -17 m")
        self.assertGreaterEqual(self.yspan[1], 25.5, "Đỉnh hỗn thiên nghi / mũi tên phải đạt ~ +27 m")
        self.assertGreaterEqual(wy, 41.5)
        self.assertLessEqual(wy, 48.0)

    def test_counts_match_concept_inventory(self):
        self.assertEqual(self.count("SSS_sat_island_"), 3)
        self.assertEqual(self.count("SSS_bonsai_"), 3)
        self.assertEqual(self.count("SSS_cloud_"), 6)
        self.assertEqual(self.count("SSS_obelisk_"), 4)
        self.assertEqual(self.count("SSS_lancet_"), 16)
        self.assertEqual(self.count("SSS_arm_ring_"), 5)
        self.assertEqual(self.count("SSS_bridge_"), 3)
        self.assertEqual(self.count("SSS_chain_"), 6)
        self.assertEqual(self.count("SSS_viaduct_span_"), 4)

    def test_triangle_budget(self):
        tris = 0
        for m in self.g["meshes"]:
            for p in m["primitives"]:
                if "indices" in p:
                    tris += self.g["accessors"][p["indices"]]["count"] // 3
        self.assertLessEqual(tris, 600_000, f"Vượt ngân sách tam giác 600k: {tris}")

    def test_no_spoilers_and_every_material_textured_and_emission_bounded(self):
        forbidden = ("character", "crew", "pilot", "person", "statue", "that_diep", "lang_kinh")
        for nm in self.names:
            low = nm.lower()
            for kw in forbidden:
                self.assertNotIn(kw, low, f"Vi phạm chống spoil L4 trong tên node: {nm}")
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material trơn không có texture: {mat.get('name')}")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(
                    float(ext["emissiveStrength"]),
                    0.6001,
                    f"Material {mat.get('name')} vượt giới hạn emission <= 0.6 (Luật L4)",
                )

    def test_sculpts_face_outward(self):
        """Luật L8: Các sculpt ngoài rìa (3 đảo vệ tinh, 3 bonsai, phi thuyền) có mặt trước (-Y Blender = +Z glTF)
        quay ra ngoài theo bán kính; đảo chính ở gốc quay mặt trước về camera (-45°, tức (+X, +Z) trong glTF)."""
        radial_sculpts = (
            [f"SSS_sat_island_{i}" for i in range(3)]
            + [f"SSS_bonsai_{i}" for i in range(3)]
            + ["SSS_airship"]
        )
        for nm in radial_sculpts:
            self.assertIn(nm, self.node_mats, f"Thiếu sculpt {nm}")
            m = self.node_mats[nm]
            px, pz = m[0][3], m[2][3]
            r_len = math.hypot(px, pz)
            self.assertGreater(r_len, 2.0)
            rx, rz = px / r_len, pz / r_len
            fx, fz = m[0][2], m[2][2]
            f_len = math.hypot(fx, fz)
            self.assertGreater(f_len, 1e-4)
            dot = (fx / f_len) * rx + (fz / f_len) * rz
            self.assertGreater(dot, 0.90, f"Sculpt {nm} xoay sai hướng (dot={dot:.3f})")

        # Kiểm SSS_main_island tại (0,0) hướng mặt trước ra góc camera (+X, -Y Blender = +X, +Z glTF)
        m0 = self.node_mats["SSS_main_island"]
        fx0, fz0 = m0[0][2], m0[2][2]
        f0_len = math.hypot(fx0, fz0)
        cam_x, cam_z = math.sqrt(0.5), math.sqrt(0.5)
        self.assertGreater((fx0 / f0_len) * cam_x + (fz0 / f0_len) * cam_z, 0.95)


if __name__ == "__main__":
    unittest.main()
