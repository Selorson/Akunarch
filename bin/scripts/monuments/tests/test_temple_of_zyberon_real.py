"""Kiểm bản thật Đại Quần Thể Đền Ngũ Giác Zyberon & Đỉnh Tuyết Đen Tabaoki (`temple-of-zyberon`) bằng cách đọc thẳng chunk JSON của .glb.

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_temple_of_zyberon_real.py"
"""

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\temple-of-zyberon")
SLUG = "temple-of-zyberon"
SCRATCH_V2 = Path(r"E:\Akunarch\_archive\p_all\scratch\temple_of_zyberon_real_v3.glb")
SCRATCH = Path(r"E:\Akunarch\_archive\p_all\scratch\temple_of_zyberon_real_v1.glb")


def glb_path() -> Path:
    if os.environ.get("TEMPLE_OF_ZYBERON_GLB"):
        return Path(os.environ["TEMPLE_OF_ZYBERON_GLB"])
    candidates = [
        PROJ / "clockwork" / "_master" / f"{SLUG}.glb",
        PROJ / "clockwork" / f"{SLUG}.glb",
        PROJ / f"{SLUG}.glb",
        SCRATCH_V2,
        SCRATCH,
    ]
    found = [p for p in candidates if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else SCRATCH_V2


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


def world_bounds(g: dict):
    """Trả ((xmin, xmax), (ymin, ymax), (zmin, zmax), tập tên node) — glTF Y-up."""
    xs, ys, zs, names = [], [], [], set()

    def walk(i, pm):
        nd = g["nodes"][i]
        m = _mul(pm, _mat(nd))
        names.add(nd.get("name", ""))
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
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs)), names


def subtree_bounds(g: dict, root_name: str):
    """Hộp bao world của mọi mesh thuộc cây con `root_name` — glTF Y-up."""
    parent = {c: i for i, nd in enumerate(g["nodes"]) for c in nd.get("children", [])}

    def world(i):
        m = _mat(g["nodes"][i])
        while i in parent:
            i = parent[i]
            m = _mul(_mat(g["nodes"][i]), m)
        return m

    root = next(i for i, nd in enumerate(g["nodes"]) if nd.get("name") == root_name)
    pts = []
    stack = [root]
    while stack:
        i = stack.pop()
        nd = g["nodes"][i]
        stack.extend(nd.get("children", []))
        if "mesh" not in nd:
            continue
        m = world(i)
        for prim in g["meshes"][nd["mesh"]]["primitives"]:
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            for x in (acc["min"][0], acc["max"][0]):
                for y in (acc["min"][1], acc["max"][1]):
                    for z in (acc["min"][2], acc["max"][2]):
                        pts.append([sum(m[r][k] * v for k, v in enumerate((x, y, z, 1))) for r in range(3)])
    return tuple((min(p[a] for p in pts), max(p[a] for p in pts)) for a in range(3))


class TempleOfZyberonRealTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = glb_path()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa có {cls.path}")
        cls.g = load_gltf(cls.path)
        cls.xb, cls.yb, cls.zb, cls.names = world_bounds(cls.g)

    def count(self, prefix: str) -> int:
        pat = re.compile(re.escape(prefix) + r"\d+$")
        return len({n for n in self.names if pat.match(n)})

    def test_required_parts_present(self):
        for n in [
            "ZY_base_plinth",
            "ZY_outer_snow_apron",
            "ZY_courtyard_paving",
            "ZY_outer_stair",
            "ZY_colonnade_L",
            "ZY_colonnade_R",
            "ZY_terrace_1",
            "ZY_terrace_2",
            "ZY_terrace_3",
            "ZY_legacy_temple",
            "pentagonal_terrace",
            "sanctum_colonnade",
            "imperial_golden_dome",
            "sealing_stone_core",
            "ZY_mountain_mass",
            "ZY_mountain_snow_drifts",
        ]:
            self.assertIn(n, self.names, n)

    def test_no_wang_glyph_or_spoilers(self):
        # Quyết định khoá của Tác giả: KHÔNG khắc chữ 王 (Vương); L4 chống spoil: không tượng Zyberon, không 5 cây thương, không hộp phong ấn
        forbidden = ("wang", "王", "zyberon_statue", "gravity_spear", "soul_jar", "seal_box")
        for n in self.names:
            low = n.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, f"Vi phạm chống spoil / chữ Vương: {n}")

    def test_legacy_temple_replaces_new_tholos(self):
        # Anh chốt 2026-11-16: tháo tholos mới, lắp đền Zyberon cũ (11/11) lên đỉnh T3; bỏ khối đá đế & hầm ngầm của đền cũ
        for gone in ("geological_siphon_base", "subterranean_siphon_vault", "cutaway_bedrock"):
            self.assertNotIn(gone, self.names, gone)
        self.assertEqual({n for n in self.names if n.startswith("ZY_tholos_") or n.startswith("ZY_sealing_")}, set())

    def test_legacy_temple_sits_on_t3(self):
        # T3: tâm (1.2, 7.6) Blender = (x, z=-y) glTF, mặt trên y = 11.0, bán kính 5.5 m (lan can trong 5.22 m)
        (x0, x1), (y0, y1), (z0, z1) = subtree_bounds(self.g, "ZY_legacy_temple")
        self.assertAlmostEqual(y0, 11.0, delta=0.05)
        self.assertGreaterEqual(y1, 19.0)
        for vx, vz in ((x0, z0), (x0, z1), (x1, z0), (x1, z1)):
            self.assertLessEqual(max(abs(vx - 1.2), abs(vz + 7.6)), 5.22, "đền cũ tràn mép T3")

    def test_dimensions_and_height(self):
        # Kích thước bao: 42×42 m, đỉnh đền cũ trên T3 z ≈ 19–22 m, đáy bệ -1.2 m (núi Tabaoki 20 m)
        self.assertGreaterEqual(self.yb[1], 19.0)
        self.assertLessEqual(self.yb[1], 25.2)
        self.assertLessEqual(self.yb[0], -1.0)
        span_x = self.xb[1] - self.xb[0]
        span_z = self.zb[1] - self.zb[0]
        self.assertAlmostEqual(span_x, 42.5, delta=1.5)
        self.assertAlmostEqual(span_z, 42.5, delta=1.5)

    def test_counts_match_concept_inventory(self):
        self.assertEqual(self.count("ZY_corner_tower_"), 5)
        self.assertEqual(self.count("ZY_pentagon_wall_"), 5)
        self.assertEqual(self.count("ZY_colonnade_col_"), 20)
        self.assertEqual(self.count("ZY_fire_shrine_"), 4)
        self.assertEqual(self.count("ZY_stair_"), 5)
        self.assertEqual(self.count("column_obsidian_plinth_"), 5)
        # Anh chốt 2026-11-16: bỏ hết mọi lư (xem test_no_braziers)
        self.assertEqual(self.count("ZY_brazier_"), 0)
        self.assertEqual(self.count("brazier_pedestal_base_"), 0)
        self.assertEqual(self.count("ZY_lamp_post_"), 6)
        self.assertEqual(self.count("ZY_snow_pine_"), 6)
        self.assertEqual(self.count("ZY_gold_tree_"), 3)
        self.assertEqual(self.count("ZY_crimson_tree_"), 3)
        self.assertEqual(self.count("ZY_gold_path_"), 4)

    def test_no_braziers(self):
        # Anh chốt 2026-11-16: bỏ hết mọi lư — 20 lư ZY, 5 lư đền cũ (ritual_braziers), lư lửa trên nóc 4 điện vuông
        left = sorted(n for n in self.names if "brazier" in n.lower() or re.match(r"^ZY_fire_shrine_\d+_(altar|flame)$", n))
        self.assertEqual(left, [])

    def test_sculpts_face_outward(self):
        # Chi tiết nặn (mặt trước lúc nặn = -Y Blender = +Z glTF) phải quay mặt ra ngoài tâm công trình
        pat = re.compile(r"^ZY_(snow_pine|gold_tree|crimson_tree|lamp_post)_\d+$")
        checked = 0
        for node in self.g["nodes"]:
            name = node.get("name") or ""
            if not pat.match(name):
                continue
            x, _, z = node.get("translation", [0, 0, 0])
            qx, qy, qz, qw = node.get("rotation", [0, 0, 0, 1])
            fx = 2 * (qx * qz + qw * qy)
            fz = 1 - 2 * (qx * qx + qy * qy)
            d = math.hypot(x, z) * math.hypot(fx, fz)
            self.assertGreater(d, 1e-4, f"{name} đặt trùng tâm")
            self.assertGreater((x * fx + z * fz) / d, 0.95, f"{name} không quay mặt ra ngoài")
            checked += 1
        self.assertEqual(checked, 6 + 3 + 3 + 6)

    def test_triangle_budget(self):
        tris = 0
        for m in self.g["meshes"]:
            for p in m["primitives"]:
                if "indices" in p:
                    tris += self.g["accessors"][p["indices"]]["count"] // 3
        self.assertLessEqual(tris, 600_000, tris)

    def test_every_material_textured(self):
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"material trơn: {mat.get('name')}")


if __name__ == "__main__":
    unittest.main()
