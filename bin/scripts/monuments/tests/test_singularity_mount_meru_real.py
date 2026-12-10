"""Kiểm bản thật Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà (E4-B) qua chunk JSON của .glb.

Chạy: python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\monuments\\tests -p "test_singularity_mount_meru_real.py"
Biến môi trường MOUNT_MERU_GLB để kiểm file khác (mặc định: bản _master, runtime hoặc nháp scratch).
Bản làm lại 2026-12-03 (Claude, `docs/redo/e4b_meru_sanctuary/`): thêm test khối kín, giao nhau, mảnh TRELLIS, thang, khớp pixel concept
(đọc `<stem>.qa.json` do assemble ghi). Ruling R1: búp đại tháp ≈ 58,7 m (concept đo được), không phải 72 m của thiết kế cũ.
"""

import json
import math
import os
import re
import struct
import unittest
from pathlib import Path

PROJ = Path(r"E:\Akunarch\projects\singularity-mount-meru\clockwork")  # assemble_glb ghi clockwork\<slug>.glb (tên thư mục cũ = bản hero)
SLUG = "singularity-mount-meru"
SCRATCH_V2 = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_mount_meru_real_v2.glb")
SCRATCH_GLB = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_mount_meru_real_v1.glb")


def glb_path() -> Path:
    if os.environ.get("MOUNT_MERU_GLB"):
        return Path(os.environ["MOUNT_MERU_GLB"])
    master, runtime = PROJ / "_master" / f"{SLUG}.glb", PROJ / f"{SLUG}.glb"
    found = [p for p in (master, runtime, SCRATCH_V2, SCRATCH_GLB) if p.is_file()]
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


class SingularityMountMeruRealTest(unittest.TestCase):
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

    def test_required_parts_present(self):
        required = [
            "part_mountain",
            "part_zigzag_stairs",
            "part_lower_shrine",
            "part_left_cluster",
            "part_summit_palace_base",
            "part_summit_palace_crown",
            "MM_meru_massif",
            "MM_SubBase",
            "MM_palace_plinth_core",
            "MM_main_sanctum_podium",
            "MM_left_cluster_plinth_core",
            "MM_lower_shrine_plinth_core",
            "MM_stair_flight_0_steps",
            "MM_stair_flight_1_steps",
            "MM_stair_flight_2_steps",
            "MM_stair_flight_3_steps",
            "MM_stair_landing_0",
            "MM_stair_landing_1",
            "MM_stair_landing_2",
        ]
        for n in required:
            self.assertIn(n, self.names, f"Thiếu chi tiết bắt buộc: {n}")

    def test_strict_anti_spoil(self):
        # Luật L2, L4 & E4-B: cấm tuyệt đối Deva, ngai sen đá, Diệt Thần Tiễn, Đá Vàng, mây sấm sét, nhân vật/binh khí
        forbidden_tokens = (
            "deva", "throne", "lotus_throne", "arrow", "diet_than",
            "golden_stone", "lightning", "thunder", "spear", "gae_bulg", "dona",
        )
        forbidden = [n for n in self.names if any(k in n.lower() for k in forbidden_tokens)]
        self.assertEqual(forbidden, [], f"Vi phạm chống spoil E4-B: {forbidden}")

    def test_monument_dimensions(self):
        # Ruling R1 (ledger e4b): búp đại tháp z ≈ 58,7 m — camera giải từ 3 góc đáy sa bàn 56 m cho tỉ lệ cao/rộng của concept;
        # 72 m (thiết kế cũ, chưa đo) đặt búp ra ngoài mép trước sa bàn. Khối núi vuông 56×56 m giữ nguyên.
        self.assertGreaterEqual(self.ymax, 57.0)
        self.assertLessEqual(self.ymax, 61.0)
        self.assertGreaterEqual(self.ymin, -1.0)
        self.assertLessEqual(self.ymin, 0.2)
        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        self.assertGreaterEqual(width_x, 55.5)
        self.assertLessEqual(width_x, 57.5)
        self.assertGreaterEqual(depth_z, 55.5)
        self.assertLessEqual(depth_z, 57.5)

    def test_counts_match_concept_inventory(self):
        self.assertEqual(self.count("MM_shikhara_"), 12)
        self.assertEqual(self.count("MM_chhatri_"), 8)
        self.assertEqual(self.count("MM_mandapa_"), 4)
        self.assertEqual(self.count("MM_amalaka_dome_"), 5)
        self.assertEqual(self.count("MM_stair_landing_"), 3)
        for k in range(4):
            self.assertIn(f"MM_stair_flight_{k}_steps", self.names)

    def test_sculpts_face_outward(self):
        # Toàn bộ 24 sculpt (12 Shikhara + 8 Chhatri + 4 Mandapa) quay mặt trước (-Y Blender -> +Z glTF)
        # hướng ra góc camera tiền cảnh (+X, +Z trong glTF Y-up, vector chuẩn hoá ~(0.667, 0.745))
        cam_x, cam_z = 6.8 / math.hypot(6.8, 7.6), 7.6 / math.hypot(6.8, 7.6)
        sculpt_names = (
            [f"MM_shikhara_{i}" for i in range(12)]
            + [f"MM_chhatri_{i}" for i in range(8)]
            + [f"MM_mandapa_{i}" for i in range(4)]
        )
        for nm in sculpt_names:
            self.assertIn(nm, self.node_mats, f"Thiếu node sculpt {nm}")
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater(fl, 1e-5, f"{nm} suy biến ma trận hướng")
            dot = (fx * cam_x + fz * cam_z) / fl
            self.assertGreater(dot, 0.60, f"{nm} quay lưng khỏi góc nhìn tiền cảnh: dot={dot:.3f}")

    def test_triangle_budget(self):
        self.assertLessEqual(self.instanced_tris, 600_000, f"Vượt ngân sách 600.000 tam giác: {self.instanced_tris}")
        self.assertGreaterEqual(self.instanced_tris, 20_000, f"Số tam giác quá ít ({self.instanced_tris})")

    def test_every_material_textured_and_emission_bounded(self):
        for mat in self.g.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material trơn không có texture: {mat.get('name')}")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(ext["emissiveStrength"], 0.55, f"Emission vượt ngưỡng cho phép: {mat.get('name')}")


class SingularityMountMeruRedoTest(unittest.TestCase):
    """Bản làm lại: khối kín, không giao nhau, mảnh TRELLIS, thang, khớp vị trí pixel concept ở góc hero."""

    CAM = (285.1578, -284.7968, 224.892)
    TARGET = (-29.1736, 29.2094, 0.0)
    LENS = 200.0

    @classmethod
    def setUpClass(cls):
        cls.path = glb_path()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa có {cls.path}")
        cls.g = load_gltf(cls.path)
        cls.names = world_data(cls.g)[6]
        cls.node_mats = world_data(cls.g)[7]
        qa = cls.path.with_suffix(".qa.json")
        cls.qa = json.loads(qa.read_text(encoding="utf-8")) if qa.is_file() else None

    def need_qa(self):
        if self.qa is None:
            self.skipTest("thiếu .qa.json (chỉ có khi dựng bằng assemble mới)")
        return self.qa

    def project(self, x, y, z):
        """Điểm Blender Z-up → pixel ảnh hero 1024² (camera giải từ concept)."""
        C = self.CAM
        f = [t - c for t, c in zip(self.TARGET, C)]
        n = math.sqrt(sum(v * v for v in f))
        f = [v / n for v in f]
        r = [f[1], -f[0], 0.0]
        rn = math.hypot(r[0], r[1])
        r = [r[0] / rn, r[1] / rn, 0.0]
        u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
        v = [x - C[0], y - C[1], z - C[2]]
        d = sum(a * b for a, b in zip(v, f))
        F = self.LENS / 36.0 * 1024
        return 512 + F * sum(a * b for a, b in zip(v, r)) / d, 512 - F * sum(a * b for a, b in zip(v, u)) / d

    def test_solids_closed(self):
        qa = self.need_qa()
        for name in ("MM_meru_massif", "MM_crag_rocks_0", "MM_SubBase", "MM_SubBase_snow_lip", "MM_SubBase_icicles"):
            self.assertIn(name, qa["closed"], f"không kiểm được {name}")
        for name, info in qa["closed"].items():
            self.assertEqual(info["non_manifold_edges"], 0, f"{name} hở lưới: {info}")

    def test_crags_do_not_pierce_buildings(self):
        self.assertEqual(self.need_qa()["overlaps"], [], "trụ đá đâm xuyên công trình/thang")

    # vòng 1 tự soi (ledger A1–A5): núi phải phủ tuyết như concept, không vách đứng phẳng, thang nằm trên nền, không lòi khỏi sa bàn
    def test_snow_cover_matches_concept(self):
        # Ruling R5 (v2): đá là khối riêng phủ trên lưới núi → đo tuyết theo mặt NHÌN TỪ TRÊN (tia đứng qua núi + khối đá,
        # bỏ sân), không còn đếm ô lưới như r1–r4. Concept nhìn từ trên: tuyết phủ phần lớn, đá là gân/vách.
        self.assertGreaterEqual(self.need_qa().get("snow_plan_frac", 0.0), 0.55, "núi thiếu tuyết so với concept (A2)")

    def test_two_peaks_kept(self):
        # anh chốt: giữ 2 đỉnh — đỉnh sau ≈ 49,8 m, đỉnh trái ≈ 38,8 m (bản r2/r3 từng cụt còn 35/26 m)
        qa = self.need_qa()
        self.assertAlmostEqual(qa.get("peak_rear_z", 0.0), 49.8, delta=1.5, msg="đỉnh sau sai cao độ")
        self.assertAlmostEqual(qa.get("peak_left_z", 0.0), 38.8, delta=1.5, msg="đỉnh trái sai cao độ")

    def test_tray_cut_low(self):
        # mặt cắt sa bàn thấp 3–8 m như concept (r2 từng cao 19–26 m ở mép trước)
        c = self.need_qa()["counts"]
        self.assertGreaterEqual(c.get("edge_z_min", 0.0), 3.0)
        self.assertLessEqual(c.get("edge_z_max", 99.0), 8.5)

    def test_granite_rock_is_shaped(self):
        # Ruling R7 (v3, anh chốt phương án 1): mặt núi ghép TẤM ĐÁ Voronoi — gờ/bậc/khe là hình học của chính lưới núi;
        # khối rời chỉ là cột granite ở vách dốc. Đá lộ (bậc + mặt rất dốc) chiếm 1 phần, còn lại tuyết đọng trên mặt tấm.
        c = self.need_qa()["counts"]
        self.assertGreaterEqual(c.get("facet_cells", 0), 150, "mặt núi thiếu tấm đá")
        f = c.get("rock_face_frac", 0.0)
        self.assertTrue(0.2 <= f <= 0.55, f"đá lộ {f}: phải có cả bậc đá và mặt tuyết")
        self.assertGreaterEqual(c.get("crag_column", 0), 25, "thiếu cột đá vách")
        f = c.get("crag_snow_face_frac", 0.0)
        self.assertTrue(0.2 <= f <= 0.65, f"tuyết bám cột đá {f}: phải có cả đá lộ và tuyết đọng gờ/vệt")

    def test_icicles_on_cut_face(self):
        self.assertGreaterEqual(self.need_qa()["counts"].get("icicles", 0), 60, "mặt cắt thiếu nhũ băng")

    def test_no_sheer_curtain_walls(self):
        # Ruling R6 (anh chốt 2026-12-03): không tính vách BẮT BUỘC do ràng buộc "đỉnh 49,8 m + mép cắt 3–8 m" — ô cao hơn mặt cắt
        # mép quá 2,4 m mỗi mét tới mép, hoặc ô bị vuốt/kẹp mép hạ > 0,5 m (`layout.edge_forced`). Ruling R7: đo trên mặt trơn
        # (bậc 1–3 m giữa các tấm đá là chi tiết vách, không phải vách tấm phẳng).
        self.assertLessEqual(self.need_qa()["counts"].get("wall_frac", 1.0), 0.06, "mặt núi có quá nhiều vách đứng > 70° ngoài lưng sân (A1, R4)")

    def test_stairs_sit_on_ground(self):
        self.assertLessEqual(self.need_qa()["counts"].get("stair_max_support", 99.0), 2.0, "thang treo cao trên khối đỡ sa thạch (A4)")

    def test_buildings_inside_tray_edge(self):
        self.assertEqual(self.need_qa().get("out_of_tray", ["chưa kiểm"]), [], "công trình lòi khỏi mép sa bàn (A5)")

    def test_trellis_parts_used(self):
        meshes = {m.get("name", "") for m in self.g["meshes"]}
        for stem in ("e4br_spire_hi", "e4br_spire_lo", "e4br_shrine"):
            self.assertTrue(any(stem in m for m in meshes), f"thiếu lưới TRELLIS {stem}: {sorted(meshes)[:8]}")

    def test_stairs_six_flights(self):
        for k in range(6):
            self.assertIn(f"MM_stair_flight_{k}_steps", self.names)
        self.assertGreaterEqual(self.need_qa()["counts"].get("stair_steps", 0), 60)

    def test_hero_landmarks_match_concept(self):
        # gốc nút chóp (Blender: glTF x, −z, y) chiếu về pixel gờ chân chóp trên concept, lệch ≤ 30 px
        # (gờ diềm chân chóp đo trên concept phóng to: S1, S5, S6 cung điện; L1, L2 cụm đền trái)
        marks = {"MM_shikhara_0": (650, 200), "MM_shikhara_4": (707, 254), "MM_shikhara_5": (767, 281), "MM_shikhara_6": (181, 488),
                 "MM_shikhara_7": (225, 462)}
        for nm, (pu, pv) in marks.items():
            m = self.node_mats[nm]
            u, v = self.project(m[0][3], -m[2][3], m[1][3])
            self.assertLess(math.hypot(u - pu, v - pv), 30.0, f"{nm} lệch concept: ({u:.0f}, {v:.0f}) vs ({pu}, {pv})")

    def zrange(self, name):
        """(z đáy, z đỉnh) hệ Blender của nút `name` (glTF y-up) từ min/max POSITION × ma trận thế giới."""
        node = next(n for n in self.g["nodes"] if n.get("name") == name)
        m = self.node_mats[name]
        zs = []
        for prim in self.g["meshes"][node["mesh"]]["primitives"]:
            acc = self.g["accessors"][prim["attributes"]["POSITION"]]
            for x in (acc["min"][0], acc["max"][0]):
                for y in (acc["min"][1], acc["max"][1]):
                    for z in (acc["min"][2], acc["max"][2]):
                        zs.append(m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3])
        return min(zs), max(zs)

    def test_wing_hall_and_roof_kiosks_not_floating(self):
        # anh bắt 2026-12-04: sảnh cánh đặt 33,4 (chìm vào bệ sân trong 37) → mái lơ lửng, chòi D1/D2 treo 3,6 m trên mái
        z0, z1 = self.zrange("MM_mandapa_1")
        self.assertGreaterEqual(z0, 36.9, f"sảnh cánh chìm dưới sân trong: đáy {z0:.2f}")
        for nm in ("MM_chhatri_2", "MM_chhatri_3"):
            c0, _ = self.zrange(nm)
            self.assertLess(abs(c0 - z1), 0.15, f"{nm} không đứng trên mái sảnh cánh: đáy {c0:.2f} vs mái {z1:.2f}")

    def test_front_tower_windows_inside_body(self):
        # anh bắt 2026-12-04: cửa tối tầng trên lòi khỏi đỉnh tháp (36,5) → tấm đen lơ lửng giữa cột chòi D4
        node = next(n for n in self.g["nodes"] if n.get("name") == "MM_front_tower")
        for prim in self.g["meshes"][node["mesh"]]["primitives"]:
            if "shadow_opening" in self.g["materials"][prim["material"]]["name"]:
                top = self.g["accessors"][prim["attributes"]["POSITION"]]["max"][1] + self.node_mats["MM_front_tower"][1][3]
                self.assertLessEqual(top, 36.3, f"cửa tối tháp trước lòi lên {top:.2f} m (đỉnh tháp 36,5)")

    def test_everything_inside_tray(self):
        _ymin, _ymax, xmin, xmax, zmin, zmax = world_data(self.g)[:6]
        self.assertGreaterEqual(xmin, -28.8)
        self.assertLessEqual(xmax, 28.8)
        self.assertGreaterEqual(zmin, -28.8)
        self.assertLessEqual(zmax, 28.8)


class MeruStairLayoutTest(unittest.TestCase):
    """Sửa thang 2026-12-04 (anh chỉ 3 lỗi): khe lan can ở miệng thang, đầu/chân chạm sân/chiếu nghỉ, lối đi sân trước ≥ 2 m."""

    @classmethod
    def setUpClass(cls):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import singularity_mount_meru_real_layout as lay
        cls.lay = lay

    def all_flights(self):
        return list(self.lay.flights()) + list(self.lay.inner_stairs())

    @staticmethod
    def _seg_hits_rect(a, b, r):
        (ax, ay), (bx, by) = a, b
        t0, t1 = 0.0, 1.0
        for p0, d, lo, hi in ((ax, bx - ax, r[0], r[2]), (ay, by - ay, r[1], r[3])):
            if abs(d) < 1e-9:
                if not lo <= p0 <= hi:
                    return False
            else:
                ta, tb = sorted(((lo - p0) / d, (hi - p0) / d))
                t0, t1 = max(t0, ta), min(t1, tb)
        return t1 > t0

    def _support_at(self, p, z, beyond):
        tol = 0.15
        for s in self.lay.supports():
            x0, y0, x1, y1, zs = s
            if abs(zs - z) > tol:
                continue
            inside = lambda q: x0 - tol <= q[0] <= x1 + tol and y0 - tol <= q[1] <= y1 + tol
            if inside(p) and inside(beyond):
                return s
        return None

    def test_rail_gap_at_every_flight_mouth(self):
        for pts, z, court in self.lay.court_rails():
            for a, b in zip(pts, pts[1:]):
                for k, m in enumerate(self.lay.stair_mouths()):
                    self.assertFalse(self._seg_hits_rect(a, b, m), f"lan can {court} ({a}→{b}, z {z}) chắn miệng thang #{k} {m}")

    def test_flight_ends_touch_supports(self):
        prev_head = None
        for k, (a, za, b, zb) in enumerate(self.all_flights()):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            foot = self._support_at(a, za, (a[0] - 0.3 * ux, a[1] - 0.3 * uy))
            head = self._support_at(b, zb, (b[0] + 0.3 * ux, b[1] + 0.3 * uy))
            self.assertIsNotNone(foot, f"chân thang #{k} {a} z {za} không chạm sân/chiếu nghỉ ±0,15 m")
            self.assertIsNotNone(head, f"đầu thang #{k} {b} z {zb} không chạm sân/chiếu nghỉ ±0,15 m")
            if prev_head is not None and k < len(self.lay.flights()):
                self.assertEqual(prev_head, foot, f"thang #{k - 1} → #{k} không nối liền cùng 1 chiếu nghỉ/sân")
            prev_head = head

    def test_left_court_turn_from_f4_to_f5(self):
        # đầu F4 vào sân cụm trái phải có lối ≥ 2 m bên hông F5 để vòng xuống chân F5 (không đâm vào má thang)
        f4, f5 = self.lay.flights()[4], self.lay.flights()[5]
        gap = (f4[2][0] - 0.3 - 0.17) - (f5[0][0] + self.lay.RAIL_OUT)
        self.assertGreaterEqual(gap, 2.0, f"đầu F4 cách má thang F5 chỉ {gap:.2f} m")

    def test_front_court_walkway_2m(self):
        X0, X1, Y0, YF, _Y1 = self.lay.PALACE_RECT
        f5 = self.lay.flights()[-1]
        xa = f5[2][0] - self.lay.RAIL_OUT
        xb = max(self.lay.INNER_STAIR_X) + self.lay.INNER_STAIR_W / 2 + 0.2
        lo, hi, mid = Y0, YF, (Y0 + YF) / 2
        for x0, y0, x1, y1 in self.lay.front_court_obstacles():
            if x1 <= xa or x0 >= xb or y1 <= Y0 or y0 >= YF:
                continue
            if (y0 + y1) / 2 < mid:
                lo = max(lo, y1)
            else:
                hi = min(hi, y0)
        self.assertGreaterEqual(hi - lo, 2.0, f"lối đi sân trước từ đầu thang F5 tới thang trong chỉ còn {hi - lo:.2f} m")


if __name__ == "__main__":
    unittest.main()
