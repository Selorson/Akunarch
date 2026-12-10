r"""Bộ kiểm thử TDD cho BẢN THẬT Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan` — mô-đun mới `singularity_ganges_kalyan_real_layout.py` & `singularity_ganges_kalyan_real_parts.py`,
giữ nguyên 100% `singularity_ganges_kalyan_parts.py` cho Bản Cơ Khí).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\monuments\tests -p "test_singularity_ganges_kalyan_real.py" -v
"""
from __future__ import annotations

import json
import math
import os
import re
import struct
import sys
import unittest
from pathlib import Path

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import singularity_ganges_kalyan_real_layout as lay  # noqa: E402

PROJ = Path(r"E:\Akunarch\projects\singularity-ganges-kalyan\clockwork")
SLUG = "singularity-ganges-kalyan"


def glb_path() -> Path:
    if os.environ.get("GANGES_KALYAN_GLB"):
        return Path(os.environ["GANGES_KALYAN_GLB"])
    candidates = [
        PROJ / f"{SLUG}.glb",
        PROJ / "_master" / f"{SLUG}.glb",
    ]
    found = [p for p in candidates if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else (PROJ / f"{SLUG}.glb")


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
        qa_file = cls.path.with_suffix(".qa.json")
        cls.qa = json.loads(qa_file.read_text(encoding="utf-8")) if qa_file.is_file() else None

    def count(self, prefix: str) -> int:
        pat = re.compile(re.escape(prefix) + r"\d+$")
        return len({n for n in self.names if pat.match(n)})

    def test_01_layout_module_and_walk_graph_connected(self):
        wg = lay.validate_walk_graph()
        self.assertTrue(wg["connected"], f"Đồ thị đi bộ bị đứt đoạn: {wg}")
        self.assertEqual(wg["unreachable"], [])
        self.assertIn("straw_bed_corner", lay.WALK_NODES)
        self.assertAlmostEqual(lay.SHED_L_Y1, lay.SHED_R_Y1, delta=0.02, msg="Hai cánh nhà phải nối liền thành 1 căn chữ L chung vách hậu")
        # Kiểm hướng cửa lò quay sang trái về phía đe sắt chính
        vx = (lay.ANVIL_POS[0] + 0.35) - lay.FURNACE_POS[0]
        vy = (lay.ANVIL_POS[1] - 0.55) - lay.FURNACE_POS[1]
        vl = math.hypot(vx, vy)
        mx = math.cos(math.radians(lay.FURNACE_MOUTH_DEG))
        my = math.sin(math.radians(lay.FURNACE_MOUTH_DEG))
        self.assertGreater((vx * mx + vy * my) / vl, 0.85, "Cửa lò phải quay sang trái hướng về phía đe sắt")
        for st_name, risers in (("left", lay.left_stair_steps()), ("right", lay.right_stair_steps())):
            self.assertGreaterEqual(len(risers), 6, f"Thang {st_name} thiếu bậc")
            for k in range(1, len(risers)):
                dz = abs(risers[k]["z_top"] - risers[k - 1]["z_top"])
                self.assertGreater(dz, 0.12)
                self.assertLess(dz, 0.30)

    def test_02_required_parts_and_anti_spoil(self):
        required = [
            "part_embankment",
            "part_boat_trough",
            "part_sheds",
            "part_forge_props",
            "part_tamarind_tree",
            "SGK_embankment_solid",
            "SGK_courtyard_paving",
            "SGK_river_water",
            "SGK_wooden_boat",
            "SGK_wooden_boat_hull",
            "SGK_mooring_rope",
            "SGK_quench_trough",
            "SGK_shed_left",
            "SGK_shed_right",
            "SGK_straw_bed",
            "SGK_thatch_roof",
            "SGK_anvil_stump",
            "SGK_ukku_furnace",
            "SGK_ukku_dome",
            "SGK_ukku_hearth",
            "SGK_tamarind_tree",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu bộ phận bắt buộc: {n}")

        forbidden = [
            n
            for n in self.names
            if any(
                k in n.lower()
                for k in (
                    "kalyan", "dona", "iron_box", "secret_box", "chest", "meteor", "gold_stone", "hip_bell",
                    "talwar", "spear", "sword", "weapon", "firebrick",
                )
            )
        ]
        self.assertEqual(forbidden, [], f"Vi phạm chống spoil / còn vũ khí hoặc gạch lò: {forbidden}")

        anvil_m = self.node_mats["SGK_anvil_stump"]
        self.assertAlmostEqual(anvil_m[1][3], lay.Z_COURT, delta=0.04)

    def test_03_trellis_sculpts_normalized_and_upright(self):
        self.assertIsNotNone(self.qa, f"Thiếu file báo cáo hình học {self.path.with_suffix('.qa.json')}")
        sculpts = self.qa.get("sculpts", {})
        for nm in ("SGK_tamarind_tree", "SGK_anvil_stump"):
            self.assertIn(nm, sculpts, f"Thiếu thống kê sculpt {nm}")
            st = sculpts[nm]
            self.assertEqual(st["open_edges"], 0, f"{nm} còn cạnh biên hở: {st}")
            self.assertLess(st["trunk_lean_deg"], 1.5, f"{nm} nghiêng quá 1.5°: {st}")
            self.assertLess(st["floor_tilt_deg"], 1.0, f"{nm} đế nghiêng quá 1.0°: {st}")
            self.assertLessEqual(abs(st["base_offset_m"]), 0.02, f"{nm} không sát mặt sân: {st}")

        # Kiểm hướng mặt trước (+Z glTF = -Y Blender) quay về phía camera hero (+X, -Y Blender -> +X, +Z glTF)
        cam_x = math.cos(math.radians(lay.HERO_AZ_DEG))
        cam_z = -math.sin(math.radians(lay.HERO_AZ_DEG))
        for nm in ("SGK_tamarind_tree", "SGK_anvil_stump"):
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater(fl, 1e-5)
            dot = (fx * cam_x + fz * cam_z) / fl
            self.assertGreater(dot, 0.92, f"{nm} không quay mặt chính diện về camera: dot={dot:.3f}")

    def test_04_watertight_2manifold_solids(self):
        self.assertIsNotNone(self.qa, "Thiếu .qa.json")
        closed = self.qa.get("closed", {})
        expected_solids = (
            "SGK_embankment_solid",
            "SGK_river_water",
            "SGK_wooden_boat_hull",
            "SGK_quench_trough",
            "SGK_courtyard_paving",
            "SGK_ukku_hearth",
            "SGK_ukku_dome",
            "SGK_shed_L_plinth",
            "SGK_shed_R_plinth",
            "SGK_thatch_roof",
        )
        for sname in expected_solids:
            self.assertIn(sname, closed, f"Thiếu kiểm định khối đặc {sname}")
            c = closed[sname]
            self.assertEqual(c["open_edges"], 0, f"{sname} hở lưới: {c}")
            self.assertEqual(c["non_manifold_edges"], 0, f"{sname} vi phạm 2-manifold: {c}")

    def test_05_zero_bvh_overlaps_and_unblocked_walk(self):
        self.assertIsNotNone(self.qa, "Thiếu .qa.json")
        overlaps = self.qa.get("overlaps", {})
        self.assertGreaterEqual(len(overlaps), 14)
        for pair_name, cnt in overlaps.items():
            self.assertEqual(cnt, 0, f"Va chạm lưới BVHTree.overlap != 0 tại '{pair_name}': {cnt}")
        traffic = self.qa.get("traffic", {})
        self.assertEqual(traffic.get("blocked_mouths"), [], f"Lối đi bị chắn ngang: {traffic}")
        self.assertTrue(traffic.get("walk_connected"), f"walk_graph không liên thông: {traffic}")

    def test_06_inventory_materials_and_triangle_budget(self):
        self.assertEqual(self.count("SGK_stair_left_"), 8)
        self.assertEqual(self.count("SGK_stair_right_"), 6)
        self.assertGreaterEqual(self.count("SGK_tool_rack_"), 3)
        self.assertGreaterEqual(self.count("SGK_farm_hoe_"), 2)
        self.assertGreaterEqual(self.count("SGK_farm_sickle_"), 3)
        self.assertGreaterEqual(self.count("SGK_billhook_"), 3)
        self.assertGreaterEqual(self.count("SGK_farm_spade_"), 2)
        self.assertLessEqual(self.count("SGK_side_anvil_grp_"), 1, "Xưởng chỉ giữ tối đa 1 đe phụ nhỏ")
        self.assertEqual(self.count("SGK_side_anvil_top_"), 0, "Đe phụ cũng phải bỏ dáng chữ T hiện đại")
        self.assertLessEqual(self.count("SGK_wall_tool_"), 2, "Không bày bừa nhiều búa kìm")
        self.assertEqual(self.count("SGK_courtyard_hammer_"), 1, "Ngoài sân chỉ đặt ĐÚNG 1 cây búa rèn chất lượng duy nhất")
        self.assertNotIn("SGK_courtyard_hammer_block", self.names, "Bỏ đôn gỗ bày búa dư ngoài sân")
        self.assertNotIn("SGK_furnace_mouth_arch", self.names, "Gờ cửa lò phải vuốt bùn liền khối vào bầu lò, cấm tách ống rời")
        self.assertGreaterEqual(self.count("SGK_straw_tuft_"), 10, "Thiếu ổ rơm ngủ góc nhà chữ L")
        self.assertGreaterEqual(self.count("SGK_roof_mud_patch_"), 6, "Thiếu mảng bùn đất đắp trên mái tranh")
        self.assertGreaterEqual(self.count("SGK_roof_purlin_"), 6, "Thiếu đòn tay / mè tre lộ dưới chỗ mái lủng")
        self.assertGreaterEqual(self.qa.get("roof_holes", 0), 4, "Mái tranh cần có vài chỗ bị lủng xơ xác")
        self.assertGreaterEqual(self.count("SGK_pot_"), 12)
        self.assertEqual(self.count("SGK_exposed_firebrick_"), 0, "Lò phải trét bùn đất hết, bỏ gạch lộ")
        self.assertGreaterEqual(self.count("SGK_river_pebble_"), 12)

        tris = 0
        for m in self.g["meshes"]:
            for p in m["primitives"]:
                if "indices" in p:
                    tris += self.g["accessors"][p["indices"]]["count"] // 3
                else:
                    tris += self.g["accessors"][p["attributes"]["POSITION"]]["count"] // 3
        self.assertGreater(tris, 40_000)
        self.assertLessEqual(tris, 600_000, f"Vượt ngân sách 600k tam giác: {tris}")

        has_fire_emit = False
        has_wootz_steel = False
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu {mat.get('name')} thiếu baseColorTexture")
            if mat.get("emissiveTexture") or sum(mat.get("emissiveFactor", [0, 0, 0])) > 0.2:
                has_fire_emit = True
            # Theo chuẩn glTF 2.0, khi gắn metallicRoughnessTexture (ORM) thì metallicFactor mặc định là 1.0 (lược bỏ khỏi JSON)
            if "WootzSteel" in (mat.get("name") or "") and (
                "metallicRoughnessTexture" in pbr or pbr.get("metallicFactor", 1.0) >= 0.85
            ):
                has_wootz_steel = True
        self.assertTrue(has_fire_emit, "Thiếu vật liệu lửa lò Wootz phát sáng ấm")
        self.assertTrue(has_wootz_steel, "Thiếu vật liệu thép Wootz trên lưỡi nông cụ / dao rựa")


if __name__ == "__main__":
    unittest.main()
