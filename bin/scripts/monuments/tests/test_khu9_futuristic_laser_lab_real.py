"""Kiểm bản thật Buồng Lõi Laser Cận Cảnh Khu 9 (E8-C) qua chunk JSON của .glb
và xác thực chữ ký hàm dùng chung `build_laser_console(ctx, parent, scale=1.0, variant="real"|"mech")` cho E8-B.

Chạy: python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_khu9_futuristic_laser_lab_real.py"
"""

import ast
import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\khu9-futuristic-laser-lab\clockwork")
SLUG = "khu9-futuristic-laser-lab"
SCRATCH_DIR = Path(r"E:\Akunarch\_archive\p_all\scratch")
PARTS_PY = Path(r"E:\Akunarch\bin\scripts\monuments\khu9_futuristic_laser_lab_parts.py")


def glb_path() -> Path:
    if os.environ.get("KHU9_LASER_GLB"):
        return Path(os.environ["KHU9_LASER_GLB"])
    master, runtime = PROJ / "_master" / f"{SLUG}.glb", PROJ / f"{SLUG}.glb"
    scratch = list(SCRATCH_DIR.glob("khu9_futuristic_laser_lab_real_v*.glb")) if SCRATCH_DIR.is_dir() else []
    found = [p for p in (master, runtime, *scratch) if p.is_file()]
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


class Khu9FuturisticLaserLabRealTest(unittest.TestCase):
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

    def test_shared_build_laser_console_api_exported(self):
        tree = ast.parse(PARTS_PY.read_text(encoding="utf-8"))
        funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
        self.assertIn("build_laser_console", funcs, "Thiếu hàm dùng chung build_laser_console cho E8-B")
        arg_names = [a.arg for a in funcs["build_laser_console"].args.args]
        self.assertEqual(arg_names[:4], ["ctx", "parent", "scale", "variant"])

    def test_required_parts_present(self):
        required = [
            "part_desk_hull",
            "part_laser_chamber",
            "part_screens_controls",
            "part_props",
            "KL_tabletop_slab",
            "KL_pedestal_closed_body",
            "KL_tank_glass_cyl",
            "KL_tank_top_cap",
            "KL_horiz_glass_tube",
            "KL_front_viewport_arch",
            "KL_curved_screen_upper",
            "KL_curved_screen_lower",
            "KL_holo_screen",
            "KL_mixer_deck_plate",
            "KL_glove_pad_base",
            "KL_mech_gloves_0",
            "KL_orange_headphones_0",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu chi tiết bắt buộc: {n}")
        self.assertEqual(self.count("KL_laser_beam_"), 10)
        self.assertEqual(self.count("KL_tube_collar_ring_"), 3)

    def test_strict_anti_spoil(self):
        # Đôi găng tay là đạo cụ vô danh, không gắn tên nhân vật hay thực thể spoil
        forbidden_tokens = ("pha", "tenka", "fiora", "tom", "dona", "arya", "owner", "logo")
        forbidden = [n for n in self.names if any(k in n.lower() for k in forbidden_tokens)]
        self.assertEqual(forbidden, [], f"Vi phạm chống spoil E8-C: {forbidden}")

    def test_console_exact_bbox_dimensions(self):
        # Bàn cong hình hạt đậu 3,20 × 1,90 m, đỉnh bồn kính cao 2,50 m
        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        self.assertAlmostEqual(width_x, 3.20, delta=0.08)
        self.assertAlmostEqual(depth_z, 1.90, delta=0.08)
        self.assertAlmostEqual(self.ymax, 2.50, delta=0.06)
        self.assertAlmostEqual(self.ymin, 0.00, delta=0.03)

    def test_sculpts_face_outward(self):
        # Cả đôi găng tay cơ khí và tai nghe đệm cam đều quay mặt trước (-Y Blender -> +Z glTF) về camera tiền cảnh (+X, +Z)
        cam_x, cam_z = 6.8 / math.hypot(6.8, 7.6), 7.6 / math.hypot(6.8, 7.6)
        for nm in ("KL_mech_gloves_0", "KL_orange_headphones_0"):
            self.assertIn(nm, self.node_mats, f"Thiếu node sculpt {nm}")
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater(fl, 1e-5)
            dot = (fx * cam_x + fz * cam_z) / fl
            self.assertGreater(dot, 0.80, f"{nm} quay lưng khỏi góc nhìn tiền cảnh: dot={dot:.3f}")

    def test_triangle_budget(self):
        self.assertLessEqual(self.instanced_tris, 600_000)
        self.assertGreaterEqual(self.instanced_tris, 3_000)

    def test_every_material_textured_and_emission_bounded(self):
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material trơn không có texture: {mat.get('name')}")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(ext["emissiveStrength"], 0.52, f"Emission vượt ngưỡng cho phép: {mat.get('name')}")


if __name__ == "__main__":
    unittest.main()
