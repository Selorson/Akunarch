"""Kiểm bản thật Tổ Hợp Phòng Thí Nghiệm Ngầm Khu 9 (E8-B) qua chunk JSON của .glb.

Chạy: python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_khu9_underground_lab_real.py"
Biến môi trường KHU9_UNDERGROUND_GLB để kiểm file khác (mặc định: bản _master, runtime hoặc nháp scratch mới nhất).
"""

import json
import math
import os
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\khu9-underground-lab\clockwork")
SLUG = "khu9-underground-lab"
SCRATCH_DIR = Path(r"E:\Akunarch\_archive\p_all\scratch")


def glb_path() -> Path:
    if os.environ.get("KHU9_UNDERGROUND_GLB"):
        return Path(os.environ["KHU9_UNDERGROUND_GLB"])
    master, runtime = PROJ / "_master" / f"{SLUG}.glb", PROJ / f"{SLUG}.glb"
    scratches = list(SCRATCH_DIR.glob("khu9_underground_lab_real_v*.glb")) if SCRATCH_DIR.is_dir() else []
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


class Khu9UndergroundLabRealTest(unittest.TestCase):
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

    def test_required_parts_and_e8c_console_reused(self):
        required = [
            "part_shell_and_floor",
            "part_overhead_and_vault",
            "part_mezzanine",
            "part_gauntlet_rig",
            "part_workbench",
            "part_laser_console",
            "UL_wall_back_left",
            "UL_wall_back_right",
            "UL_floor_grate_bay_0",
            "UL_floor_grate_bay_3",
            "UL_ibeam_transverse_0",
            "UL_ibeam_longitudinal_0",
            "UL_hvac_duct_main_X",
            "UL_vault_door_frame",
            "UL_mezz_deck",
            "UL_stair_step_7",
            "UL_gauntlet_cradle",
            "UL_armor_gauntlet_0",
            "UL_overhead_emitter",
            "UL_wb_top_slab",
            "UL_flame_bell_jar_0",
            "UL_wb_oscilloscope_crt",
            # Xác nhận import trực tiếp bàn điều khiển laser E8-C (`build_laser_console`):
            "KL_laser_console_real",
            "KL_desk_hull_grp",
            "KL_tabletop_slab",
            "KL_tank_glass_cyl",
            "KL_laser_chamber_grp",
            "KL_curved_screen_upper",
            "KL_mech_gloves_0",
            "KL_orange_headphones_0",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu chi tiết bắt buộc: {n}")

    def test_anti_spoil_and_no_owner_name(self):
        forbidden_tokens = ("pha", "tenka", "gorm", "dona", "zeus", "arya", "fenrys", "tom", "fiora", "portal")
        forbidden = [n for n in self.names if any(k in n.lower() for k in forbidden_tokens)]
        self.assertEqual(forbidden, [], f"Vi phạm chống spoil (gắn tên chủ hoặc vật cấm): {forbidden}")

    def test_room_bbox_dimensions(self):
        # Phòng ngầm 11,0 × 10,0 m, tường cao 5,0 m (±0,25 m dung sai vát cạnh)
        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        height_y = self.ymax - self.ymin
        self.assertGreaterEqual(width_x, 10.75)
        self.assertLessEqual(width_x, 11.25)
        self.assertGreaterEqual(depth_z, 9.75)
        self.assertLessEqual(depth_z, 10.25)
        self.assertGreaterEqual(height_y, 4.85)
        self.assertLessEqual(height_y, 5.20)
        self.assertAlmostEqual(self.ymin, 0.0, delta=0.05)

    def test_sculpts_face_outward(self):
        # Cả 4 sculpt trong cảnh (2 của E8-B + 2 trong bàn E8-C) phải đặt rotation_mode='XYZ' và
        # mặt trước local -Y (+Z trong glTF Y-up) hướng ra góc cắt lớp tiền cảnh (+X, -Y Blender = +X, +Z glTF),
        # tuyệt đối không quay mặt úp vào 2 bức tường cao phía sau (-X, +Y Blender = -X, -Z glTF)!
        inv_sqrt2 = 1.0 / math.sqrt(2.0)
        for nm in ("UL_armor_gauntlet_0", "UL_flame_bell_jar_0", "KL_mech_gloves_0", "KL_orange_headphones_0"):
            self.assertIn(nm, self.node_mats, f"Thiếu node sculpt {nm}")
            m = self.node_mats[nm]
            fx, fy, fz = m[0][2], m[1][2], m[2][2]
            fl = math.sqrt(fx * fx + fy * fy + fz * fz)
            self.assertGreater(fl, 1e-5, f"{nm} suy biến ma trận hướng")
            dot_cutaway = (fx + fz) * inv_sqrt2 / fl
            self.assertGreater(dot_cutaway, 0.65, f"{nm} quay mặt lệch khỏi hướng cắt lớp tiền cảnh (+X, +Z glTF): dot={dot_cutaway:.3f}")

        # Riêng đại găng giáp ở tâm tiền cảnh kiểm thêm dot bán kính > 0.85
        mg = self.node_mats["UL_armor_gauntlet_0"]
        wx, wz = mg[0][3], mg[2][3]
        fx, fz = mg[0][2], mg[2][2]
        dot_rad = (wx * fx + wz * fz) / (math.hypot(wx, wz) * math.hypot(fx, fz))
        self.assertGreater(dot_rad, 0.85, f"UL_armor_gauntlet_0 lệch hướng tâm ra ngoài: dot={dot_rad:.3f}")

    def test_triangle_budget(self):
        self.assertLessEqual(self.instanced_tris, 600_000, f"Vượt ngân sách 600.000 tam giác: {self.instanced_tris}")
        self.assertGreaterEqual(self.instanced_tris, 8_000, f"Số tam giác quá ít: {self.instanced_tris}")

    def test_materials_textured_and_bell_jar_emission_bounded(self):
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material trơn không có texture: {mat.get('name')}")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                lim = 0.80 if "flame" in mat.get("name", "").lower() else 0.55
                self.assertLessEqual(ext["emissiveStrength"], lim, f"Emission vượt ngưỡng {lim}: {mat.get('name')}")


if __name__ == "__main__":
    unittest.main()
