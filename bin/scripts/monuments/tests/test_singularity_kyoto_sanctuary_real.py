"""Kiểm định file `.glb` Bản Thật Đền Thần Đạo Ngoại Ô Kyoto (E3 `singularity-kyoto-sanctuary`, bản v3 Claude).
Thiết kế: `docs/e3_pilot/kyoto_v3_design.md`.
- Kích thước bao ~28×28 m, đỉnh chóp tháp 5 tầng `z ≈ 24 m`, đáy lớp đất cắt `z = −3,2 m` (Ruling R5)
- Đủ hạng mục: bái điện + karahafu, tháp 5 tầng, torii + shimenawa 4 shide + 1 tua rơm, chōzuya, lầu chuông,
  cầu đỏ, thuyền trống, **3** đèn đá tōrō (Ruling R2), cây phong, 3 khóm trúc, 2 mỏm đồi rêu
- Bái điện quay mặt chính **+X** (Ruling R1); chi tiết nặn (phong, đèn) quay mặt về camera hero
- Vòng sửa v2 (phản hồi mốc b): đồi sau là gò code kín không giao hộp mái bái điện; tháp trên gò sát góc sau,
  bỏ bệ đá + thang; sông một khối nước chạy tới mép sa bàn với vật liệu mặt cắt riêng, bỏ bờ cỏ ngoài sông
- Chống spoil (L2, L4): thuyền trống, không nhân vật, không kiếm, không thúng hồng
- Mọi vật liệu có `baseColorTexture` PBR và tổng tam giác `<= 600.000`
"""

import json
import math
import os
import struct
import unittest
from pathlib import Path

GLB_CANDIDATES = (
    Path(r"E:\Akunarch\projects\singularity-kyoto-sanctuary\clockwork\_master\singularity-kyoto-sanctuary.glb"),
    Path(r"E:\Akunarch\projects\singularity-kyoto-sanctuary\clockwork\singularity-kyoto-sanctuary.glb"),
    Path(r"E:\Akunarch\_archive\p_all\scratch\e3\kyoto_real_detail.glb"),
)
# Camera hero giải từ concept (Blender Z-up) → glTF Y-up: (x, z, −y)
HERO_CAM_GLTF = (59.2388, 37.2294, 62.1117)


def resolve_glb() -> Path:
    env = os.environ.get("KYOTO_GLB")
    if env:
        return Path(env)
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản thật singularity-kyoto-sanctuary")
class SingularityKyotoSanctuaryRealTest(unittest.TestCase):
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
        self.assertAlmostEqual(span_x, 28.0, delta=2.5)
        self.assertAlmostEqual(span_z, 32.0, delta=3.2)   # mở rộng khu đất phía sau (+4,0 m, Y_BACK=18,0) cho khuôn viên Tháp 5 tầng chính trục & rừng trúc sau núi
        self.assertAlmostEqual(top_y, 24.0, delta=2.5)

    def test_required_parts_present(self):
        required = (
            "KY_geo_soil_base",
            "KY_ashlar_retaining_stones",
            "KY_left_stair_steps",
            "KY_river_water",
            "KY_bridge_planks",
            "KY_boat_hull",
            "KY_torii_shimenawa",
            "KY_haiden_roof",
            "KY_chozuya_basin",
            "KY_moss_hill_peak_0",
            "KY_pagoda",
            "KY_maple_on_rock",
            "KY_bamboo_grove_left",
            "KY_bamboo_grove_hill_mid",
            "KY_bamboo_grove_hill_right",
            "KY_haiden",
            "KY_haiden_karahafu",
            "KY_haiden_chidori",
            "KY_torii_tassel",
            "KY_moss_hill_peak_1",
            "KY_pagoda_sorin",
            "KY_red_bridge_grp",
            "KY_rear_hill",
        )
        for name in required:
            self.assertIn(name, self.names, f"Thiếu bộ phận bắt buộc: {name}")

    def test_counts_match_concept_inventory(self):
        toros = [n for n in self.names if n.startswith("KY_toro_lantern_") and n.rsplit("_", 1)[-1].isdigit()]
        self.assertEqual(len(toros), 3, "concept chỉ có 3 đèn đá tōrō (Ruling R2)")
        shide_groups = {n.split("_")[3] for n in self.names if n.startswith("KY_torii_shide_")}
        self.assertEqual(len(shide_groups), 4)
        self.assertEqual(sum(1 for n in self.names if n.startswith("KY_torii_tassel")), 1, "1 tua rơm giữa shimenawa")
        bamboos = [n for n in self.names if n.startswith("KY_bamboo_grove_")]
        self.assertEqual(len(bamboos), 3)

    def test_empty_boat_and_anti_spoiler(self):
        forbidden = ("okita", "souji", "kaito", "sword", "katana", "basket", "thung", "person", "human", "character", "statue")
        for name in self.names:
            low = name.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, f"Vi phạm chống spoil L2/L4 trên node '{name}'")

    def _front(self, name: str) -> tuple[float, float, float, float, float]:
        """(px, pz, fx, fz) trên mặt XZ glTF: mặt trước lúc dựng = -Y Blender = +Z glTF `(0, 0, 1)`."""
        mw = self.world_mats[self.names.index(name)]
        fx, _, fz = mat4_vec(mw, 0.0, 0.0, 1.0, 0.0)
        n = math.hypot(fx, fz)
        self.assertGreater(n, 1e-6, f"{name}: hướng trước suy biến")
        return mw[0][3], mw[2][3], fx / n, fz / n

    def test_haiden_faces_plus_x(self):
        # Ruling R1: karahafu + bậc ở cạnh F→R của sàn → mặt chính bái điện quay +X (Blender = +X glTF)
        _, _, fx, _ = self._front("KY_haiden")
        self.assertGreater(fx, 0.98, "KY_haiden không quay mặt chính ra +X")

    def test_pagoda_faces_plus_x(self):
        _, _, fx, _ = self._front("KY_pagoda")
        self.assertGreater(fx, 0.98, "KY_pagoda không quay mặt ra +X (quên rotation_mode='XYZ'?)")

    def test_sculpts_face_hero_camera(self):
        # Ảnh nền trắng cho TRELLIS cắt từ concept → mặt trước chi tiết nặn phải nhìn về camera hero
        names = ["KY_maple_on_rock"] + [f"KY_toro_lantern_{i}" for i in range(3)]
        for name in names:
            px, pz, fx, fz = self._front(name)
            dx, dz = HERO_CAM_GLTF[0] - px, HERO_CAM_GLTF[2] - pz
            d = math.hypot(dx, dz)
            dot = (dx * fx + dz * fz) / d
            self.assertGreater(dot, 0.95, f"{name} không quay về camera hero (dot={dot:.3f})")

    def _world_corners(self, idx: int):
        n = self.nodes[idx]
        mw = self.world_mats[idx]
        for prim in self.gltf["meshes"][n["mesh"]]["primitives"]:
            acc = self.gltf["accessors"][prim["attributes"]["POSITION"]]
            for x in (acc["min"][0], acc["max"][0]):
                for y in (acc["min"][1], acc["max"][1]):
                    for z in (acc["min"][2], acc["max"][2]):
                        yield mat4_vec(mw, x, y, z, 1.0)

    def test_hills_inside_diorama(self):
        # Ruling R7: 2 mỏm đồi TRELLIS xoay dọc mép sa bàn (quay về camera thì chân đồi tràn ra ngoài 28×28)
        for name in ("KY_moss_hill_peak_0", "KY_moss_hill_peak_1"):
            for x, y, z in self._world_corners(self.names.index(name)):
                self.assertLessEqual(abs(x), 14.3, f"{name} tràn khỏi sa bàn theo X ({x:.2f})")
                self.assertLessEqual(abs(z), 14.3, f"{name} tràn khỏi sa bàn theo Y Blender ({-z:.2f})")
                self.assertGreaterEqual(y, 4.0, f"{name} chìm dưới sân trên")

    def _aabb_blender(self, name: str) -> tuple[list[float], list[float]]:
        """Hộp bao thế giới của node `name` theo trục Blender (x, y, z) = glTF (x, −z, y)."""
        lo, hi = [1e9] * 3, [-1e9] * 3
        for x, y, z in self._world_corners(self.names.index(name)):
            b = (x, -z, y)
            lo = [min(a, c) for a, c in zip(lo, b)]
            hi = [max(a, c) for a, c in zip(hi, b)]
        return lo, hi

    def test_rear_hill_closed_behind_haiden_roof(self):
        # Phản hồi A1 (mốc b): đồi sau là gò code kín, mặt cắt nối lớp đất ở mép sau sa bàn, không xuyên mái bái điện
        self.assertTrue("KY_rear_hill" in self.names, "Thiếu đồi sau dựng bằng code (gò kín)")
        lo, hi = self._aabb_blender("KY_rear_hill")
        self.assertLessEqual(lo[0], -13.9, "đồi sau không chạm mép sau-trái (x −14)")
        self.assertGreaterEqual(hi[1], 13.9, "đồi sau không chạm mép sau-phải (y +14)")
        self.assertLessEqual(lo[2], 0.1, "đáy đồi sau không xuống tới mặt lớp đất (z 0)")
        rlo, rhi = self._aabb_blender("KY_haiden_roof")
        hill_nodes = [n for n in self.names if n == "KY_rear_hill" or n.startswith("KY_moss_hill_peak_")]
        for name in hill_nodes:
            if "mesh" not in self.nodes[self.names.index(name)]:
                continue
            lo, hi = self._aabb_blender(name)
            overlap = all(lo[k] < rhi[k] - 0.05 and hi[k] > rlo[k] + 0.05 for k in range(3))
            self.assertFalse(overlap, f"{name} giao hộp bao mái bái điện ({lo} – {hi} vs {rlo} – {rhi})")

    def test_pagoda_on_mound_near_back_corner(self):
        # Phản hồi A2: bỏ bệ đá xây + thang 20 bậc; tháp dời ra sau, sát góc sau (−14, 14), đứng trên gò đất
        self.assertFalse("KY_pagoda_hill_terrace" in self.names, "còn bệ đá xây + thang 20 bậc của tháp")
        mw = self.world_mats[self.names.index("KY_pagoda")]
        px, py, pz = mw[0][3], -mw[2][3], mw[1][3]
        self.assertLess(math.hypot(px + 14.0, py - 14.0), 8.0, f"tháp chưa sát góc sau ({px:.2f}; {py:.2f})")
        lo, hi = self._aabb_blender("KY_rear_hill")
        self.assertTrue(lo[0] <= px <= hi[0] and lo[1] <= py <= hi[1], "chân tháp không nằm trên gò đồi sau")
        self.assertGreaterEqual(hi[2], pz - 0.3, "gò thấp hơn chân tháp (tháp lơ lửng)")
        self.assertGreater(pz, 10.5, "chân tháp tụt khỏi cao độ khớp ảnh hero (~11,6)")

    def test_river_single_body_to_edge_with_cut_material(self):
        # Phản hồi A3–A4: dải xanh ngoài sông là mặt cắt của khối nước → không còn bờ cỏ, nước chạy tới mép sa bàn
        self.assertFalse("KY_river_outer_bank" in self.names, "còn bờ đất cỏ ngoài sông")
        lo, hi = self._aabb_blender("KY_river_water")
        self.assertGreaterEqual(hi[0], 13.95, "khối nước không chạm mép phải sa bàn (x +14)")
        self.assertLessEqual(lo[1], -13.95, "khối nước không chạm mép trước sa bàn")
        self.assertGreaterEqual(hi[1], 13.95, "khối nước không chạy hết chiều dài sa bàn")
        mesh = self.gltf["meshes"][self.nodes[self.names.index("KY_river_water")]["mesh"]]
        mats = {self.gltf["materials"][p["material"]]["name"] for p in mesh["primitives"] if "material" in p}
        self.assertTrue(any("water_cut" in m for m in mats), f"khối nước thiếu vật liệu mặt cắt riêng: {mats}")
        self.assertTrue(any("water_cut" not in m for m in mats), f"khối nước thiếu vật liệu mặt trên: {mats}")
        for i, n in enumerate(self.names):
            if n.startswith("KY_moss_boulder_") and n.rsplit("_", 1)[-1].isdigit():
                x, y = self.world_mats[i][0][3], -self.world_mats[i][2][3]
                self.assertFalse(x > 12.5 and y > -9.0, f"{n} còn nằm ngoài sông ({x:.2f}; {y:.2f})")

    def test_earth_cut_bottom(self):
        # Ruling R5: đáy lớp đất cắt z = −3,2 m (Blender) = y glTF
        lo = 1e9
        meshes, accs = self.gltf["meshes"], self.gltf["accessors"]
        for idx, n in enumerate(self.nodes):
            if "mesh" not in n:
                continue
            mw = self.world_mats[idx]
            for prim in meshes[n["mesh"]]["primitives"]:
                pmin, pmax = accs[prim["attributes"]["POSITION"]]["min"], accs[prim["attributes"]["POSITION"]]["max"]
                for x in (pmin[0], pmax[0]):
                    for y in (pmin[1], pmax[1]):
                        for z in (pmin[2], pmax[2]):
                            lo = min(lo, mat4_vec(mw, x, y, z, 1.0)[1])
        self.assertAlmostEqual(lo, -3.2, delta=0.15)

    def test_every_material_textured(self):
        for mat in self.gltf.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{mat.get('name')}' thiếu baseColorTexture")

    def test_triangle_budget(self):
        mesh_tris: list[int] = []
        for mesh in self.gltf["meshes"]:
            t = 0
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    t += self.gltf["accessors"][idx]["count"] // 3
            mesh_tris.append(t)
        total = sum(mesh_tris[n["mesh"]] for n in self.nodes if "mesh" in n)
        self.assertGreater(total, 5_000)
        self.assertLessEqual(total, 600_000)

    def test_maple_base_solid_360_boulders_roots_and_riverbank(self):
        # Tinh chỉnh cục bộ chân gốc Cây Phong Đỏ & bờ sông khớp concept_house_e3_kyoto_shrine_real_hero.jpg:
        # 1) Đủ các cụm khối đặc 2-manifold: lõi đế âm sân, cụm đá núi – đá cuội rêu trầm, mạch rễ ôm đá lan xuống sân & bờ sông
        new_required = (
            "KY_maple_root_core",
            "KY_maple_trunk_solid",
            "KY_maple_boulder_cluster",
            "KY_maple_surface_roots",
            "KY_riverbank_boulders",
            "KY_riverbank_roots",
            "KY_boat_landing_dock",
        )
        for name in new_required:
            self.assertIn(name, self.names, f"Thiếu chi tiết chân gốc phong / thân cành đặc / bờ sông / bến thuyền: {name}")

        # Kiểm thân gỗ vỏ cây điền đặc ruột từ lòng đế đá (z <= 5,05) và có vài cành tự nhiên nối đỡ các tầng tán đỏ (z >= 12,2 m, x >= 8,5 m)
        trunk_lo, trunk_hi = self._aabb_blender("KY_maple_trunk_solid")
        self.assertLessEqual(trunk_lo[2], 5.05, f"Thân gỗ đặc chưa ăn ngập xuống lòng đế đá gốc cây ({trunk_lo[2]:.2f})")
        self.assertGreaterEqual(trunk_hi[2], 12.20, f"Cành nối từ thân cụt chưa vươn đỡ vòm tán trên ({trunk_hi[2]:.2f})")
        self.assertGreaterEqual(trunk_hi[0], 8.50, f"Cành nối chưa vươn sang phải đỡ tầng tán phải ({trunk_hi[0]:.2f})")

        # Kiểm bến thuyền & bậc đá bờ sông rộng rãi (>= 1,40 m bề rộng thông thủy, dock_hi[0] >= 11,15 m) nối liền từ sân dưới xuống sát mạn mũi thuyền
        dock_lo, dock_hi = self._aabb_blender("KY_boat_landing_dock")
        boat_lo, boat_hi = self._aabb_blender("KY_boat_hull")
        pole_lo, pole_hi = self._aabb_blender("KY_boat_mooring_pole")
        self.assertGreaterEqual(dock_hi[2], 1.95, f"Bậc đá bến thuyền chưa nối tới cao độ sân dưới z=2,0 ({dock_hi[2]:.2f})")
        self.assertLessEqual(dock_lo[1], -4.60, f"Đầu bậc đá bến thuyền chưa chạm mép sân dưới y≈-4,6 ({dock_lo[1]:.2f})")
        self.assertGreaterEqual(dock_hi[0], 11.15, f"Bậc cầu thang đá & cầu bến gỗ bờ sông còn hẹp ({dock_hi[0]:.2f})")
        self.assertGreaterEqual(dock_hi[1], boat_lo[1] + 0.6, f"Cầu bến gỗ chưa vươn tới mạn mũi thuyền ({dock_hi[1]:.2f} vs {boat_lo[1]:.2f})")
        self.assertLessEqual(abs(dock_hi[0] - boat_lo[0]), 0.38, f"Khoảng bước từ bến gỗ sang mạn thuyền quá xa ({dock_hi[0]:.2f} vs {boat_lo[0]:.2f})")
        self.assertLess(pole_hi[1], (boat_lo[1] + boat_hi[1]) * 0.5, "Cọc neo thuyền phải nằm ở phía mũi/bến gỗ thay vì kẹt phía lái vách đá")

        # Kiểm hộp bao thế giới của lõi đế & cụm đá phong ăn ngập xuống dưới mặt sân trên (z = 5,0 m)
        core_lo, core_hi = self._aabb_blender("KY_maple_root_core")
        self.assertLessEqual(core_lo[2], 4.75, f"Lõi đế gốc phong chưa chôn âm sâu dưới mặt sân z=5,0 ({core_lo[2]:.3f})")
        self.assertGreaterEqual(core_hi[2], 6.35, f"Lõi đế gốc phong chưa điền cao kín lòng gầm cổ rễ ({core_hi[2]:.3f})")

        boulder_lo, boulder_hi = self._aabb_blender("KY_maple_boulder_cluster")
        self.assertLessEqual(boulder_lo[2], 4.85, f"Cụm đá núi gốc phong chưa ăn ngập xuống sân z=5,0 ({boulder_lo[2]:.3f})")
        self.assertGreaterEqual(boulder_hi[2], 6.05, f"Cụm đá núi gốc phong quá thấp so với cổ rễ ({boulder_hi[2]:.3f})")
        self.assertLessEqual(boulder_hi[1], 11.35, f"Cụm đá sân trên kéo dài quá xa khỏi gốc cây phong theo +Y ({boulder_hi[1]:.2f})")
        self.assertLessEqual(core_hi[1], 11.35, f"Lõi gò sân trên kéo dài quá xa khỏi gốc cây phong theo +Y ({core_hi[1]:.2f})")

        roots_lo, roots_hi = self._aabb_blender("KY_maple_surface_roots")
        self.assertLessEqual(roots_lo[2], 4.96, f"Mạch rễ cây phong chưa lan chạm xuống mặt sân z=5,0 ({roots_lo[2]:.3f})")
        self.assertLessEqual(roots_hi[1], 11.35, f"Mạch rễ sân trên kéo dài quá xa khỏi gốc cây phong ({roots_hi[1]:.2f})")

        # Kiểm sidecar hình học .qa.json (2-manifold kín 100%, raycast 360° 0 khe hở gầm, 0 tam giác kéo dãn lòi lên, 0 va chạm)
        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu file kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))

        for solid_name in new_required:
            st = qa["closed"].get(solid_name)
            self.assertIsNotNone(st, f"Thiếu thống kê manifold cho {solid_name}")
            self.assertEqual(st["open_edges"], 0, f"{solid_name} còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"{solid_name} còn cạnh non-manifold: {st}")

        self.assertGreaterEqual(qa.get("maple_boulder_count", 0), 20, "Cụm đá núi + đá cuội gốc phong quá ít")
        self.assertGreaterEqual(qa.get("maple_root_vein_count", 0), 6, "Số mạch rễ chân đá gốc phong quá ít")
        self.assertGreaterEqual(qa.get("riverbank_stone_count", 0), 28, "Số tảng đá núi + đá cuội bờ sông quá ít")
        self.assertEqual(qa.get("maple_stretched_poly_count", -1), 0, f"Còn mảng tam giác Pixal3D kéo dãn lòi lên sau gốc: {qa.get('maple_stretched_poly_count')}")
        self.assertEqual(qa.get("boat_water_inside_hull", -1), 0, f"Mặt nước sông còn cắt xuyên làm thuyền như lủng đáy: {qa.get('boat_water_inside_hull')}")
        self.assertEqual(qa.get("maple_360_gap_sectors", ["missing"]), [], f"Còn hướng góc bị hở gầm gốc phong: {qa.get('maple_360_gap_sectors')}")
        self.assertLessEqual(qa.get("maple_max_foot_z", 99.0), 4.92, f"Chân đế gốc phong chưa ngập âm mặt sân đủ 360° ({qa.get('maple_max_foot_z')})")
        self.assertEqual(qa.get("prop_bvh_overlaps", ["missing"]), [], f"Đá/rễ mới va chạm thuyền/cầu/chōzuya/lầu chuông: {qa.get('prop_bvh_overlaps')}")


if __name__ == "__main__":
    unittest.main()
