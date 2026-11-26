"""Kiểm định bản thật Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối Dún Scáith
(E6 `singularity-dun-scaith`) bằng cách đọc thẳng chunk JSON của .glb (không cần mở Blender).

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_singularity_dun_scaith_real.py"
"""

from __future__ import annotations

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\singularity-dun-scaith\clockwork")
SCRATCH = Path(r"E:\Akunarch\_archive\p_all\scratch")
SLUG = "singularity-dun-scaith"


def glb_path() -> Path:
    if os.environ.get("SDS_GLB"):
        return Path(os.environ["SDS_GLB"])
    candidates = [
        PROJ / "_master" / f"{SLUG}.glb",
        PROJ / f"{SLUG}.glb",
        SCRATCH / "singularity_dun_scaith_real_v2.glb",
        SCRATCH / "singularity_dun_scaith_real_v1.glb",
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


class SingularityDunScaithRealTest(unittest.TestCase):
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

    def test_required_parts_and_author_spear_vortex_present(self):
        required = [
            "part_sea_and_ship",
            "part_basalt_cliffs",
            "part_gate_and_bridge",
            "part_courtyard_and_spear",
            "part_gothic_keep",
            "SDS_storm_sea",
            "SDS_celtic_longship",
            "SDS_basalt_columns",
            "SDS_heather_turf",
            "SDS_cliff_stairs",
            "SDS_gatehouse",
            "SDS_arch_bridge",
            "SDS_drawbridge",
            "SDS_drawbridge_gantry",
            "SDS_fortress_courtyard",
            "SDS_ritual_altar",
            "SDS_spear_and_vortex",
            "SDS_red_spear_shaft",
            "SDS_red_spear_head",
            "SDS_blue_violet_vortex",
            "SDS_gothic_keep",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu bộ phận bắt buộc: {n}")

    def test_dimensions_and_vertical_span(self):
        # Sa bàn 68 × 46 m, đáy biển z ≈ -3 m, đỉnh lâu đài chính z ≈ +44 m
        wx = self.xspan[1] - self.xspan[0]
        wz = self.zspan[1] - self.zspan[0]
        wy = self.yspan[1] - self.yspan[0]
        self.assertGreaterEqual(wx, 64.0)
        self.assertLessEqual(wx, 74.0)
        self.assertGreaterEqual(wz, 44.0)
        self.assertLessEqual(wz, 52.0)
        self.assertLessEqual(self.yspan[0], -2.6)
        self.assertGreaterEqual(self.yspan[1], 42.5, "Đỉnh lâu đài Gothic phải đạt ~44 m")
        self.assertGreaterEqual(wy, 45.0)
        self.assertLessEqual(wy, 52.0)

    def test_counts_match_concept_inventory(self):
        self.assertGreaterEqual(self.count("SDS_hex_col_"), 380, "Phải có hàng trăm cột bazan lục giác ở 2 khối đảo")
        self.assertEqual(self.count("SDS_round_tower_"), 3, "Phải có đúng 3 tháp tròn mái nón")
        self.assertEqual(self.count("SDS_brazier_"), 6, "Phải có đúng 6 lư lửa đồng")
        self.assertEqual(self.count("SDS_banner_"), 4, "Phải có đúng 4 cờ đuôi nheo")
        self.assertEqual(self.count("SDS_drawbridge_chain_"), 2, "Phải có 2 dây xích cầu rút")

    def test_triangle_budget(self):
        tris = 0
        for m in self.g["meshes"]:
            for p in m["primitives"]:
                if "indices" in p:
                    tris += self.g["accessors"][p["indices"]]["count"] // 3
        self.assertLessEqual(tris, 600_000, f"Vượt ngân sách tam giác 600k: {tris}")

    def test_no_characters_and_emission_bounded(self):
        forbidden = ("scathach", "cuchulainn", "ferdiad", "morghan", "crew", "soldier", "person", "statue")
        for nm in self.names:
            low = nm.lower()
            for kw in forbidden:
                self.assertNotIn(kw, low, f"Vi phạm chống spoil nhân vật L4 trong tên node: {nm}")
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
        """Luật L8: Cả 3 sculpt (lâu đài Gothic, nhà cổng 2 tháp, thuyền dài Celtic) quay mặt trước (-Y Blender = +Z glTF) về phía camera tiền cảnh."""
        cam_len = math.hypot(6.8, 7.6)
        cam_x, cam_z = 6.8 / cam_len, 7.6 / cam_len
        for nm in ("SDS_gothic_keep", "SDS_gatehouse", "SDS_celtic_longship"):
            self.assertIn(nm, self.node_mats, f"Thiếu sculpt node {nm}")
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            f_len = math.hypot(fx, fz)
            self.assertGreater(f_len, 1e-4)
            dot = (fx / f_len) * cam_x + (fz / f_len) * cam_z
            self.assertGreater(dot, 0.88, f"Sculpt {nm} xoay sai hướng mặt trước (dot={dot:.3f})")


if __name__ == "__main__":
    unittest.main()
