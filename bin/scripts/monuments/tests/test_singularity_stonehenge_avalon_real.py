"""Kiểm bản thật Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge
(E7 `singularity-stonehenge-avalon`) qua chunk JSON của `.glb`.

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_singularity_stonehenge_avalon_real.py" -v
"""

from __future__ import annotations

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\singularity-stonehenge-avalon\clockwork")
SLUG = "singularity-stonehenge-avalon"
SCRATCH_GLB = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_stonehenge_avalon_real_v2.glb")


def glb_path() -> Path:
    if os.environ.get("STONEHENGE_AVALON_GLB"):
        return Path(os.environ["STONEHENGE_AVALON_GLB"])
    master = PROJ / "_master" / f"{SLUG}.glb"
    runtime = PROJ / f"{SLUG}.glb"
    proj_root = Path(r"E:\Akunarch\projects\singularity-stonehenge-avalon") / f"{SLUG}.glb"
    found = [p for p in (master, runtime, proj_root, SCRATCH_GLB) if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else SCRATCH_GLB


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


def material_emission_strength(mat_dict: dict) -> float:
    ef = mat_dict.get("emissiveFactor", [0.0, 0.0, 0.0])
    base_e = max(float(c) for c in ef) if ef else 0.0
    ext = (mat_dict.get("extensions") or {}).get("KHR_materials_emissive_strength") or {}
    mult = float(ext.get("emissiveStrength", 1.0))
    return base_e * mult


class SingularityStonehengeAvalonRealTest(unittest.TestCase):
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

    def test_required_parts_and_counts(self):
        required = [
            "part_base_and_runes",
            "part_stonehenge_circle",
            "part_avalon_oak_and_chest",
            "part_celtic_village",
            "part_glass_dome",
            "SSA_base_disc",
            "SSA_rune_ring_outer",
            "SSA_rune_ring_inner",
            "SSA_ground_turf",
            "SSA_avalon_oak",
            "SSA_octagon_chest",
            "SSA_glass_dome",
            "SSA_small_shed",
            "SSA_stone_well",
            "SSA_wooden_cart",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu bộ phận bắt buộc: {n}")

        self.assertEqual(self.count("SSA_sarsen_pillar_"), 14)
        self.assertEqual(self.count("SSA_sarsen_lintel_"), 6)
        self.assertEqual(self.count("SSA_roundhouse_"), 3)
        self.assertEqual(self.count("SSA_rect_house_"), 2)
        self.assertEqual(self.count("SSA_fence_"), 4)
        self.assertEqual(self.count("SSA_flank_tree_"), 3)

    def test_anti_spoil_no_characters_no_portal_no_beams(self):
        forbidden = [
            n
            for n in self.names
            if any(
                k in n.lower()
                for k in ("arya", "fenrys", "portal", "teleport", "light_beam", "laser_beam", "character", "statue")
            )
        ]
        self.assertEqual(forbidden, [], f"Vi phạm chống spoil L2/L3: {forbidden}")

    def test_emission_limits_and_glass_dome_blend(self):
        mats = {m.get("name", ""): m for m in self.g.get("materials", [])}
        self.assertIn("SSA_glass_dome", mats)
        self.assertEqual(mats["SSA_glass_dome"].get("alphaMode"), "BLEND")

        for mname, mdict in mats.items():
            strength = material_emission_strength(mdict)
            if "blue_crystal" in mname.lower():
                self.assertLessEqual(strength, 0.601, f"{mname} vượt trần emission 0.6: {strength}")
            else:
                self.assertLessEqual(strength, 0.401, f"{mname} vượt trần emission 0.4: {strength}")

    def test_monument_dimensions(self):
        # Đĩa đế Ø 72 m, vòm kính cao tới z = 34 m (trong glTF Y-up: ymax ≈ 34.0 m)
        self.assertGreaterEqual(self.ymax, 33.0)
        self.assertLessEqual(self.ymax, 35.5)
        self.assertGreaterEqual(self.ymin, -0.5)
        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        self.assertGreaterEqual(width_x, 70.5)
        self.assertLessEqual(width_x, 74.5)
        self.assertGreaterEqual(depth_z, 70.5)
        self.assertLessEqual(depth_z, 74.5)

    def test_sculpts_face_outward(self):
        # Trong glTF Y-up (Blender X -> +X, Blender Y -> -Z, Blender Z -> +Y):
        # Vector mặt trước cục bộ -Y của Blender tương ứng +Z cục bộ trong glTF (cột 2 của ma trận 4x4).
        # Hướng camera tiền cảnh (+X, -Y) trong Blender -> (+0.7071, 0, +0.7071) trong glTF.
        cam_x, cam_z = math.sqrt(0.5), math.sqrt(0.5)
        for nm in ("SSA_avalon_oak", "SSA_octagon_chest", "SSA_roundhouse_0", "SSA_roundhouse_1", "SSA_roundhouse_2"):
            self.assertIn(nm, self.node_mats, f"Không tìm thấy node sculpt {nm}")
            m = self.node_mats[nm]
            fx, fy, fz = m[0][2], m[1][2], m[2][2]
            nrm = math.sqrt(fx * fx + fy * fy + fz * fz)
            self.assertGreater(nrm, 1e-5)
            fx, fz = fx / nrm, fz / nrm
            dot_cam = fx * cam_x + fz * cam_z
            self.assertGreater(dot_cam, 0.55, f"Sculpt {nm} bị quay lưng khỏi mặt tiền (dot={dot_cam:.3f})")

    def test_textured_pbr_and_triangle_budget(self):
        self.assertGreaterEqual(len(self.g.get("images", [])), 6)
        self.assertGreaterEqual(len(self.g.get("materials", [])), 10)
        tris = 0
        for mesh in self.g.get("meshes", []):
            for prim in mesh.get("primitives", []):
                if "indices" in prim:
                    tris += self.g["accessors"][prim["indices"]]["count"] // 3
                else:
                    tris += self.g["accessors"][prim["attributes"]["POSITION"]]["count"] // 3
        self.assertGreater(tris, 8_000)
        self.assertLessEqual(tris, 600_000)


if __name__ == "__main__":
    unittest.main()
