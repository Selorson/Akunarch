"""Kiểm bản thật Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (E1-B) qua chunk JSON của .glb.

Chạy: python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_eryndor_spiral_city_real.py"
Biến môi trường ERYNDOR_CITY_GLB để kiểm file khác (mặc định: bản _master, runtime hoặc nháp scratch).
"""

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\eryndor-spiral-city\clockwork")
SLUG = "eryndor-spiral-city"
SCRATCH_DIR = Path(r"E:\Akunarch\_archive\p_all\scratch")


def glb_path() -> Path:
    if os.environ.get("ERYNDOR_CITY_GLB"):
        return Path(os.environ["ERYNDOR_CITY_GLB"])
    master, runtime = PROJ / "_master" / f"{SLUG}.glb", PROJ / f"{SLUG}.glb"
    scratches = list(SCRATCH_DIR.glob("eryndor_spiral_city_real_v*.glb")) if SCRATCH_DIR.is_dir() else []
    found = [p for p in (master, runtime, *scratches) if p.is_file()]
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


class EryndorSpiralCityRealTest(unittest.TestCase):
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

    def test_required_parts_and_p0_reuse_present(self):
        required = [
            "part_base",
            "part_tier1",
            "part_tier2",
            "part_tier3",
            "part_summit_hill",
            "part_clocktower",
            "ES_base_core",
            "ES_base_molding_mid",
            "ES_base_cornice_top",
            "ES_base_snow_cap",
            "ES_tier1_wall",
            "ES_tier2_wall",
            "ES_tier3_wall",
            "ES_ice_canal",
            "ES_front_portal",
            "ES_summit_snow_hill",
            "ES_tower_terrace_slab",
            "ES_p0_tower_root",
            # Các thành phần Tháp Eryndor P0 tái sử dụng chỉ-đọc:
            "ER_base_wall",
            "ER_upper_wall",
            "ER_clock_face",
            "ER_bell",
            "ER_spire_core",
            "ER_armillary",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu chi tiết bắt buộc: {n}")

    def test_anti_spoil_and_p0_ruling(self):
        # Cấm Tenka, thiên thạch đen, 12 pháp sư, và cấm đem vách đá / tĩnh thất ngầm P0 vào đô thị E1-B
        forbidden_tokens = ("tenka", "meteor", "mage", "wizard", "er_sanct", "er_cliff", "er_spiral_stair")
        forbidden = [n for n in self.names if any(k in n.lower() for k in forbidden_tokens)]
        self.assertEqual(forbidden, [], f"Vi phạm chống spoil hoặc Ruling bỏ tĩnh thất/vách đá P0: {forbidden}")

    def test_monument_dimensions(self):
        # Đỉnh hồn thiên nghi P0 đạt z ≈ 48 m (±1.8 m), bệ đá vuông 64×64 m (có gờ ~65.4 m)
        self.assertGreaterEqual(self.ymax, 46.5)
        self.assertLessEqual(self.ymax, 49.8)
        self.assertGreaterEqual(self.ymin, -1.0)
        self.assertLessEqual(self.ymin, 0.2)
        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        self.assertGreaterEqual(width_x, 63.5)
        self.assertLessEqual(width_x, 67.5)
        self.assertGreaterEqual(depth_z, 63.5)
        self.assertLessEqual(depth_z, 67.5)

    def test_counts_match_concept_inventory(self):
        self.assertEqual(self.count("ES_canal_bridge_"), 3)
        self.assertEqual(self.count("ES_house_a_"), 14)
        self.assertEqual(self.count("ES_house_b_"), 12)
        self.assertEqual(self.count("ES_snow_pine_"), 45)
        self.assertEqual(self.count("ES_street_lamp_"), 20)

    def test_sculpts_face_outward(self):
        # Toàn bộ 71 sculpt (45 thông tuyết + 14 nhà mẫu A + 12 nhà mẫu B) có mặt trước (-Y Blender -> +Z glTF) hướng tâm ra ngoài
        sculpt_names = (
            [f"ES_snow_pine_{i}" for i in range(45)]
            + [f"ES_house_a_{i}" for i in range(14)]
            + [f"ES_house_b_{i}" for i in range(12)]
        )
        for nm in sculpt_names:
            self.assertIn(nm, self.node_mats, f"Thiếu node sculpt {nm}")
            m = self.node_mats[nm]
            wx, wz = m[0][3], m[2][3]
            fx, fz = m[0][2], m[2][2]
            d = math.hypot(wx, wz)
            fl = math.hypot(fx, fz)
            self.assertGreater(d, 2.0, f"{nm} đặt quá gần tâm (d={d:.2f})")
            self.assertGreater(fl, 1e-5, f"{nm} suy biến ma trận hướng")
            dot = (wx * fx + wz * fz) / (d * fl)
            self.assertGreater(dot, 0.92, f"{nm} quay lưng vào trong hoặc lệch hướng: dot={dot:.3f}")

    def test_triangle_budget(self):
        self.assertLessEqual(self.instanced_tris, 600_000, f"Vượt ngân sách 600.000 tam giác: {self.instanced_tris}")
        self.assertGreaterEqual(self.instanced_tris, 30_000, f"Số tam giác quá ít ({self.instanced_tris})")

    def test_every_material_textured_and_emission_bounded(self):
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material trơn không có texture: {mat.get('name')}")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(ext["emissiveStrength"], 0.55, f"Emission vượt ngưỡng cho phép: {mat.get('name')}")


if __name__ == "__main__":
    unittest.main()
