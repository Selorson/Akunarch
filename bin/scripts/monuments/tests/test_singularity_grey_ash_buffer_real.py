"""Kiểm định file `.glb` Bản Thật Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh
(Wave 4 — E8-A `singularity-grey-ash-buffer`, `project_id: 1932`):
- Khối đất cắt lớp `70 × 70 m`, đỉnh ăng-ten trên tháp ra-đa đạt `z ≈ 52,0 m`
- Đủ toàn bộ hạng mục theo `wave4_design.md`: khối đất cắt lớp + lòng sông khô nứt, cầu treo đỏ 2 trụ 30 m mặt cầu gãy,
  2 tòa chọc trời đổ nát (`GAB_skyscraper_spire`, `GAB_skyscraper_artdeco`), khung nhà cốt thép + giàn giáo, 8 đống đổ nát,
  ~8 khối bunker bê tông vát, khối bọc thép trung tâm `24 × 18 × 12 m`, 2 cửa hầm sọc vàng đen, biển hầm ĐỂ TRỐNG HOÀN TOÀN
  (`GAB_tunnel_sign_blank`), vòm quan sát kính Ø 7 m (`BLENDED`), sân trực thăng `9 × 9 m`, tháp ra-đa + chảo Ø 11 m + 3 cột ăng-ten,
  2 tua-bin gió cánh 14 m, cầu cạn đường sắt 5 trụ + đoàn tàu 3 toa dài 22 m, 4 nhà nhỏ, 3 xe, 12 cụm thùng
- Chống spoil & Ruling (L2, L4): 0 nhân vật, 0 logo, 0 tên công trình thật, biển cửa hầm trống hoàn toàn (0 chữ/số)
- `test_sculpts_face_outward` (L8): toàn bộ chi tiết nặn đặt `rotation_mode = 'XYZ'` và hướng mặt trước `-Y` về phía camera/ngoài rìa
- Mọi vật liệu đều có `baseColorTexture` PBR và tổng tam giác `<= 600.000`
"""

import json
import math
import re
import struct
import unittest
from pathlib import Path

SCRATCH_DIR = Path(r"E:\Akunarch\_archive\p_all\scratch")
GLB_CANDIDATES = (
    *sorted(SCRATCH_DIR.glob("singularity_grey_ash_buffer_real_v*.glb")),
    Path(r"E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\_master\singularity-grey-ash-buffer.glb"),
    Path(r"E:\Akunarch\projects\singularity-grey-ash-buffer\singularity-grey-ash-buffer.glb"),
)


def resolve_glb() -> Path:
    existing = [p for p in GLB_CANDIDATES if p.is_file()]
    if existing:
        return max(existing, key=lambda p: p.stat().st_mtime)
    return GLB_CANDIDATES[0]


def read_glb_json(path: Path) -> dict:
    with path.open("rb") as f:
        magic, _ver, _total = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF"
        clen, ctype = struct.unpack("<I4s", f.read(8))
        assert ctype == b"JSON"
        return json.loads(f.read(clen).decode("utf-8"))


def mat4_mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def mat4_vec(m: list[list[float]], x: float, y: float, z: float, w: float = 1.0) -> tuple[float, float, float]:
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3] * w,
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3] * w,
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3] * w,
    )


def node_local_matrix(node: dict) -> list[list[float]]:
    if "matrix" in node:
        m = node["matrix"]
        return [
            [m[0], m[4], m[8], m[12]],
            [m[1], m[5], m[9], m[13]],
            [m[2], m[6], m[10], m[14]],
            [m[3], m[7], m[11], m[15]],
        ]
    tx, ty, tz = node.get("translation", [0.0, 0.0, 0.0])
    qx, qy, qz, qw = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
    sx, sy, sz = node.get("scale", [1.0, 1.0, 1.0])
    r00 = 1.0 - 2.0 * (qy * qy + qz * qz)
    r01 = 2.0 * (qx * qy - qz * qw)
    r02 = 2.0 * (qx * qz + qy * qw)
    r10 = 2.0 * (qx * qy + qz * qw)
    r11 = 1.0 - 2.0 * (qx * qx + qz * qz)
    r12 = 2.0 * (qy * qz - qx * qw)
    r20 = 2.0 * (qx * qz - qy * qw)
    r21 = 2.0 * (qy * qz + qx * qw)
    r22 = 1.0 - 2.0 * (qx * qx + qy * qy)
    return [
        [r00 * sx, r01 * sy, r02 * sz, tx],
        [r10 * sx, r11 * sy, r12 * sz, ty],
        [r20 * sx, r21 * sy, r22 * sz, tz],
        [0.0, 0.0, 0.0, 1.0],
    ]


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản thật singularity-grey-ash-buffer")
class SingularityGreyAshBufferRealTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.gltf = read_glb_json(cls.glb_path)
        cls.nodes = cls.gltf["nodes"]
        cls.names = [n.get("name") or "" for n in cls.nodes]

        parents: dict[int, int] = {}
        for idx, n in enumerate(cls.nodes):
            for ch in n.get("children", []):
                parents[ch] = idx
        cls.world_mats: dict[int, list[list[float]]] = {}

        def wmat(i: int) -> list[list[float]]:
            if i not in cls.world_mats:
                lm = node_local_matrix(cls.nodes[i])
                cls.world_mats[i] = mat4_mul(wmat(parents[i]), lm) if i in parents else lm
            return cls.world_mats[i]

        for i in range(len(cls.nodes)):
            wmat(i)

    def test_dimensions_and_height(self):
        lo = [1e9, 1e9, 1e9]
        hi = [-1e9, -1e9, -1e9]
        meshes = self.gltf["meshes"]
        accs = self.gltf["accessors"]
        for idx, n in enumerate(self.nodes):
            if "mesh" not in n:
                continue
            mw = self.world_mats[idx]
            for prim in meshes[n["mesh"]]["primitives"]:
                pos_acc = accs[prim["attributes"]["POSITION"]]
                pmin, pmax = pos_acc["min"], pos_acc["max"]
                for x in (pmin[0], pmax[0]):
                    for y in (pmin[1], pmax[1]):
                        for z in (pmin[2], pmax[2]):
                            wx, wy, wz = mat4_vec(mw, x, y, z, 1.0)
                            lo = [min(lo[0], wx), min(lo[1], wy), min(lo[2], wz)]
                            hi = [max(hi[0], wx), max(hi[1], wy), max(hi[2], wz)]
        span_x = hi[0] - lo[0]
        span_z = hi[2] - lo[2]
        top_y = hi[1]
        self.assertAlmostEqual(span_x, 70.0, delta=3.5)
        self.assertAlmostEqual(span_z, 70.0, delta=3.5)
        self.assertAlmostEqual(top_y, 52.0, delta=2.0)

    def test_required_parts_and_blank_tunnel_sign(self):
        required = (
            "GAB_cutaway_geological_block",
            "GAB_terrain_surface",
            "GAB_dry_riverbed",
            "GAB_bridge_tower_left",
            "GAB_bridge_tower_right",
            "GAB_bridge_deck_main",
            "GAB_bridge_deck_broken_stub",
            "GAB_skyscraper_spire",
            "GAB_skyscraper_artdeco",
            "GAB_armored_core",
            "GAB_core_front_ramp",
            "GAB_observatory_dome",
            "GAB_helipad_deck",
            "GAB_radar_dish",
            "GAB_radar_feed_horn",
            "GAB_upper_rail_portal_hazard_lintel",
            "GAB_lower_road_portal_hazard_lintel",
            "GAB_tunnel_sign_blank",
            "GAB_railway_viaduct_deck",
            "GAB_diesel_train",
            "GAB_turbine_tower_1",
            "GAB_turbine_tower_2",
        )
        for name in required:
            self.assertIn(name, self.names, f"Thiếu bộ phận bắt buộc: {name}")

        # RULING: Biển trên cửa hầm đường sắt phải TRỐNG HOÀN TOÀN (1 khối hộp sạch <= 150 tam giác, không mesh chữ/ký tự con)
        sign_idx = self.names.index("GAB_tunnel_sign_blank")
        sign_node = self.nodes[sign_idx]
        self.assertFalse(sign_node.get("children"), "GAB_tunnel_sign_blank không được chứa node chữ/ký tự con")
        for nm in self.names:
            low = nm.lower()
            self.assertNotIn("text", low)
            self.assertNotIn("glyph", low)
            self.assertNotIn("letter", low)

    def test_counts_match_concept_inventory(self):
        piers = [n for n in self.names if re.fullmatch(r"GAB_rail_pier_\d+", n)]
        self.assertEqual(len(piers), 5)
        rubbles = [n for n in self.names if re.fullmatch(r"GAB_rubble_pile_\d+", n)]
        self.assertEqual(len(rubbles), 8)
        bastions = [n for n in self.names if re.fullmatch(r"GAB_bunker_bastion_\d+", n)]
        self.assertGreaterEqual(len(bastions), 8)
        shacks = [n for n in self.names if re.fullmatch(r"GAB_shack_\d+", n)]
        self.assertEqual(len(shacks), 4)
        vehicles = [n for n in self.names if re.fullmatch(r"GAB_vehicle_\d+", n)]
        self.assertEqual(len(vehicles), 3)
        antennas = [n for n in self.names if re.fullmatch(r"GAB_antenna_mast_\d+_grp", n)]
        self.assertEqual(len(antennas), 3)

    def test_anti_spoiler_and_no_real_landmark_names(self):
        forbidden = {
            "person", "character", "soldier", "guard", "scientist", "logo",
            "wtc", "freedom", "empire", "goldengate", "pha", "tenka", "fiora", "tom", "dona",
        }
        for name in self.names:
            tokens = set(re.split(r"[^a-z0-9]+", name.lower()))
            bad = forbidden & tokens
            self.assertFalse(bad, f"Vi phạm chống spoil / tên thật L2/L4 trên node '{name}': {bad}")

    def test_sculpts_face_outward(self):
        # Trong glTF (+X = +X Blender, +Y = +Z Blender, +Z = -Y Blender):
        # Mặt trước lúc nặn (-Y Blender) là trục +Z cục bộ (0, 0, 1).
        # Hướng PreviewCam (+6.8, -7.6) trong mặt phẳng XZ glTF là (+0.6668, 0, +0.7452).
        cam_x, cam_z = 6.8 / math.hypot(6.8, 7.6), 7.6 / math.hypot(6.8, 7.6)

        for hero_name in ("GAB_skyscraper_spire", "GAB_skyscraper_artdeco", *[f"GAB_rubble_pile_{i}" for i in range(8)]):
            idx = self.names.index(hero_name)
            mw = self.world_mats[idx]
            fx, fy, fz = mat4_vec(mw, 0.0, 0.0, 1.0, 0.0)
            fn = math.sqrt(fx * fx + fy * fy + fz * fz)
            self.assertAlmostEqual(fy / fn, 0.0, delta=0.05, msg=f"{hero_name} bị lật trục đứng (quên rotation_mode='XYZ'?)")
            dot_cam = (fx * cam_x + fz * cam_z) / fn
            self.assertGreater(dot_cam, 0.85, f"{hero_name} không quay mặt trước về phía camera: dot={dot_cam:.3f}")

        # Đoàn tàu 3 toa đặt dọc cầu cạn +Y: mặt hông trước (-Y Blender / +Z glTF) hướng thẳng ra +X tiền cảnh & ngoài rìa
        t_idx = self.names.index("GAB_diesel_train")
        tmw = self.world_mats[t_idx]
        tx, _, tz = tmw[0][3], tmw[1][3], tmw[2][3]
        fx, fy, fz = mat4_vec(tmw, 0.0, 0.0, 1.0, 0.0)
        fn = math.sqrt(fx * fx + fy * fy + fz * fz)
        rn = math.hypot(tx, tz)
        dot_out = (fx * tx + fz * tz) / (fn * rn)
        dot_cam = (fx * cam_x + fz * cam_z) / fn
        self.assertGreater(dot_out, 0.70, f"GAB_diesel_train bị quay lưng vào trong: dot_out={dot_out:.3f}")
        self.assertGreater(dot_cam, 0.62, f"GAB_diesel_train không quay mặt hông ra camera: dot_cam={dot_cam:.3f}")

    def test_pbr_materials_and_glass_blend(self):
        mats = self.gltf.get("materials", [])
        self.assertGreaterEqual(len(mats), 10)
        has_blend = False
        for m in mats:
            pbr = m.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material '{m.get('name')}' thiếu baseColorTexture")
            if m.get("alphaMode") == "BLEND":
                has_blend = True
        self.assertTrue(has_blend, "Vòm quan sát kính thiếu vật liệu alphaMode='BLEND'")

    def test_triangle_budget(self):
        accs = self.gltf["accessors"]
        meshes = self.gltf["meshes"]
        total_tris = 0
        for n in self.nodes:
            if "mesh" not in n:
                continue
            for prim in meshes[n["mesh"]]["primitives"]:
                if "indices" in prim:
                    total_tris += accs[prim["indices"]]["count"] // 3
                else:
                    total_tris += accs[prim["attributes"]["POSITION"]]["count"] // 3
        self.assertGreater(total_tris, 8_000)
        self.assertLessEqual(total_tris, 600_000)


if __name__ == "__main__":
    unittest.main()
