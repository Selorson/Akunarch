r"""
Bộ kiểm thử khóa lỗi TDD cho Bản Thật Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (`eryndor-spiral-city` / `e1_eryndor_spiral_city`).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\monuments\tests -p "test_eryndor_spiral_city_real.py"
Biến môi trường ERYNDOR_CITY_GLB để kiểm file nháp chỉ định (mặc định kiểm `projects\eryndor-spiral-city\clockwork\eryndor-spiral-city.glb`).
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

MONUMENTS_DIR = Path(__file__).resolve().parents[1]
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import eryndor_spiral_city_real_layout as lay  # noqa: E402

DEFAULT_GLB = Path(r"E:\Akunarch\projects\eryndor-spiral-city\clockwork\eryndor-spiral-city.glb")


def resolve_glb() -> Path:
    if os.environ.get("ERYNDOR_CITY_GLB"):
        return Path(os.environ["ERYNDOR_CITY_GLB"])
    return DEFAULT_GLB


def load_gltf(p: Path) -> dict:
    b = p.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20:20 + n].decode("utf-8"))


def _mat(nd: dict) -> list[list[float]]:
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


def _mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def world_data(g: dict):
    """Trả (ymin, ymax, xmin, xmax, zmin, zmax, names, node_mats, instanced_tris) theo không gian glTF Y-up."""
    xs, ys, zs, names = [], [], [], set()
    node_mats = {}
    instanced_tris = 0

    def walk(i: int, pm: list[list[float]]):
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
                            zs.append(m[2][0] * x + m[2][1] * sy_z + m[2][2] * z + m[2][3] if False else (m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3]))
        for c in nd.get("children", []):
            walk(c, m)

    eye = [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]
    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, eye)
    return min(ys), max(ys), min(xs), max(xs), min(zs), max(zs), names, node_mats, instanced_tris


class EryndorSpiralCityRealRedoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.qa_path = cls.glb_path.with_suffix(".qa.json")
        if not cls.glb_path.is_file():
            raise AssertionError(f"Chưa có file GLB: {cls.glb_path}")
        if not cls.qa_path.is_file():
            raise AssertionError(f"Chưa có file QA sidecar (.qa.json): {cls.qa_path}")
        cls.g = load_gltf(cls.glb_path)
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
        cls.qa = json.loads(cls.qa_path.read_text(encoding="utf-8"))

    def count_prefix(self, prefix: str) -> int:
        pat = re.compile(re.escape(prefix) + r"\d+$")
        return len({n for n in self.names if pat.match(n)})

    # ---- 1. Đủ bộ phận bắt buộc, tái sử dụng Tháp P0 sạch & không spoil ----
    def test_01_required_parts_and_anti_spoil_and_p0_reuse(self):
        required = [
            "part_base",
            "part_tier1",
            "part_tier2",
            "part_tier3",
            "part_summit_hill",
            "part_clocktower",
            "ESR_plinth_solid",
            "ESR_plinth_snow",
            "ESR_outer_curtain_wall",
            "ESR_outer_balustrade",
            "ESR_frozen_canal",
            "ESR_ice_floes",
            "ESR_bridge_south",
            "ESR_bridge_east",
            "ESR_bridge_north",
            "ESR_bridge_west",
            "ESR_outer_stair_south",
            "ESR_outer_stair_east",
            "ESR_outer_stair_north",
            "ESR_outer_stair_west",
            "ESR_lower_terrace_wall",
            "ESR_gate_south",
            "ESR_gate_east",
            "ESR_gate_north",
            "ESR_gate_west",
            "ESR_guardhouse_0",
            "ESR_guardhouse_1",
            "ESR_guardhouse_2",
            "ESR_guardhouse_3",
            "ESR_foothill_snow_meadows",
            "ESR_mountain_trail",
            "ESR_mountain_trail_steps",
            "ESR_mountain_trail_curbs",
            "ESR_mountain_trail_rail_posts",
            "ESR_mountain_trail_railing",
            "ESR_mountain_trail_rail_snow",
            "ESR_trailhead_rock_outcrops",
            "ESR_house_ladder_5",
            "ESR_house_ladder_6",
            "ESR_house_ladder_7",
            "ESR_house_ladder_8",
            "ESR_house_ladder_9",
            "ESR_dark_rock_crags",
            "ESR_cliff_foundations",
            "ESR_summit_mountain",
            "ESR_summit_plaza",
            "ESR_summit_balustrade",
            "ES_p0_tower_root",
            "ER_base_wall",
            "ER_upper_wall",
            "ER_clock_face",
            "ER_clock_face_zodiac_ring",
            "ER_bell",
            "ER_spire_core",
            "ER_armillary",
        ]
        missing = [n for n in required if n not in self.names]
        self.assertEqual(missing, [], f"Thiếu chi tiết bắt buộc: {missing}")

        forbidden = (
            "tenka", "meteor", "mage", "wizard", "character",
            "er_sanct", "er_cliff", "er_spiral_stair", "er_pendulum",
            "es_base_pilaster", "esr_flank_terraces", "esr_mid_retaining_wall",
            "esr_house_stair_",
        )
        bad = [n for n in self.names if any(k in n.lower() for k in forbidden)]
        self.assertEqual(bad, [], f"Còn chi tiết cấm / spoil / trụ giả cũ: {bad}")

    # ---- 2. Bệ sa bàn, tường vòm mù, hào băng, thềm phố & núi tuyết kín 2-manifold ----
    def test_02_plinth_and_terrain_2manifold_and_blind_arches(self):
        closed = self.qa["closed"]
        solids = (
            "ESR_plinth_solid",
            "ESR_plinth_snow",
            "ESR_outer_curtain_wall",
            "ESR_frozen_canal",
            "ESR_lower_terrace_wall",
            "ESR_mountain_trail",
            "ESR_summit_mountain",
            "ESR_summit_plaza",
        )
        for nm in solids:
            self.assertIn(nm, closed, f"Thiếu kiểm định khối đặc 2-manifold cho {nm}")
            self.assertEqual(closed[nm]["open_edges"], 0, f"Khối {nm} còn biên hở: {closed[nm]}")
            self.assertEqual(closed[nm]["non_manifold_edges"], 0, f"Khối {nm} còn cạnh non-manifold: {closed[nm]}")
        self.assertLessEqual(closed["ESR_mountain_trail"]["z_min"], 12.18, "Đầu đường lên đỉnh chưa đắp đặc đá xuống sát đất!")

        walls = self.qa["walls_and_canal"]
        self.assertEqual(walls["outer_blind_arches"], 36)
        self.assertGreaterEqual(walls["dark_rock_crags_count"], 18)
        self.assertEqual(walls["ice_floes_count"], 36)
        self.assertEqual(walls["ice_floes_non_manifold"], 0)

        width_x = self.xmax - self.xmin
        depth_z = self.zmax - self.zmin
        self.assertGreaterEqual(width_x, 64.5)
        self.assertLessEqual(width_x, 67.5)
        self.assertGreaterEqual(depth_z, 64.5)
        self.assertLessEqual(depth_z, 67.5)
        self.assertGreaterEqual(self.ymin, -0.2)
        self.assertLessEqual(self.ymin, 0.2)
        self.assertGreaterEqual(self.ymax, 48.0)
        self.assertLessEqual(self.ymax, 53.5)

    # ---- 3. Cụm Làng Tự Nhiên Thưa Thoáng (`4` Nhà Canh Gác + `10` Nhà Tudor = `14` tòa) & Thông Tuyết sạch ----
    def test_03_tudor_houses_and_snow_pines_clean_grounded_upright(self):
        self.assertEqual(self.count_prefix("ESR_guardhouse_"), 4)
        self.assertEqual(self.count_prefix("ESR_tudor_house_"), 10)
        self.assertGreaterEqual(self.count_prefix("ESR_snow_pine_"), 45)
        self.assertEqual(self.count_prefix("ESR_street_lamp_"), 24)

        hq = self.qa["houses"]
        self.assertEqual(hq["guardhouse_count"], 4)
        self.assertEqual(hq["total_buildings"], 14)
        self.assertLessEqual(hq["max_building_center_r"], 22.0, f"Còn nhà nằm ra ngoài bờ hào: {hq}")
        self.assertGreaterEqual(hq["variant_count"], 6)
        self.assertGreaterEqual(hq["stone_chimney_count"], 14)
        self.assertEqual(hq["total_open_edges"], 0)
        self.assertEqual(hq["total_non_manifold_edges"], 0)
        self.assertLess(hq["max_lean_deg"], 1.5)
        self.assertLessEqual(hq["max_base_offset_m"], 0.01)
        self.assertEqual(hq["floating_houses"], [], f"Có nhà bị lơ lửng: {hq['floating_houses']}")
        self.assertTrue(0.35 <= hq["window_emission_strength"] <= 0.50)

        pq = self.qa["pines"]
        self.assertGreaterEqual(pq["variant_count"], 3)
        self.assertEqual(pq["total_open_edges"], 0)
        self.assertEqual(pq["total_non_manifold_edges"], 0)
        self.assertLess(pq["max_lean_deg"], 1.5)
        self.assertLessEqual(pq["max_base_offset_m"], 0.01)
        self.assertEqual(pq["floating_pines"], [], f"Có cây thông bị lơ lửng: {pq['floating_pines']}")

    # ---- 4. Tháp Đồng Hồ Thiên Văn Eryndor P0 & Sửa Đồng Tâm Tuyệt Đối Vòng Hoàng Đạo (< 2 mm) ----
    def test_04_clocktower_concentric_zodiac_ring_and_southeast_dial(self):
        tq = self.qa["clocktower"]
        self.assertLessEqual(tq["concentric_plaza_offset_m"], 0.005)
        self.assertLessEqual(tq["zodiac_eccentricity_m"], 0.002, f"Vòng hoàng đạo còn lệch tâm: {tq}")
        self.assertLessEqual(tq["zodiac_medallions_radial_std_m"], 0.002, f"12 huy hiệu hoàng đạo lệch bán kính: {tq}")
        self.assertGreaterEqual(tq["clock_facing_pos_x_dot"], 0.995)

        # Kiểm chéo trực tiếp trên ma trận thế giới trong .glb (glTF Y-up: mặt số nằm trong mặt phẳng Y-Z, pháp tuyến +X)
        m_dial = self.node_mats["ER_clock_face"]
        m_zring = self.node_mats["ER_clock_face_zodiac_ring"]
        dy_dial = m_zring[1][3] - m_dial[1][3]
        dz_dial = m_zring[2][3] - m_dial[2][3]
        ecc = math.hypot(dy_dial, dz_dial)
        self.assertLessEqual(
            ecc, 0.002,
            f"Vòng hoàng đạo ER_clock_face_zodiac_ring trong .glb vẫn bị lệch tâm {ecc*1000:.2f} mm (dy={dy_dial:.4f}, dz={dz_dial:.4f})!",
        )

        radii = []
        for k in range(12):
            mk = self.node_mats[f"ER_zodiac_{k}"]
            rk = math.hypot(mk[1][3] - m_dial[1][3], mk[2][3] - m_dial[2][3])
            radii.append(rk)
        mean_r = sum(radii) / 12.0
        max_dev = max(abs(r - mean_r) for r in radii)
        self.assertLessEqual(max_dev, 0.003, f"12 huy hiệu ER_zodiac_0..11 không đồng tâm quanh tâm đồng hồ (max_dev={max_dev:.4f} m)")

    # ---- 5. Bốn Cầu – Bốn Cổng Sát Núi – Đường Bậc Đá Xoắn Ốc Tự Nhiên & `walk_graph` liên thông 100% ----
    def test_05_bridges_portals_spiral_road_and_walk_graph(self):
        ok, n_nodes, unreachable = lay.walk_graph_is_connected()
        self.assertTrue(ok, f"walk_graph đứt gãy, không đi bộ tới được: {unreachable}")
        self.assertEqual(n_nodes, 32)

        # Kiểm chứng toán học: đường bậc đá tự nhiên trail_pose(u) tăng cao ĐƠN ĐIỆU NGHIÊM NGẶT từ z=12.18 m tới z=29.52 m!
        z_prev = lay.Z_LOWER_QUAY
        for k_s in range(81):
            _, _, z_cur = lay.trail_pose(k_s / 80)
            self.assertGreater(z_cur, z_prev, f"Đường bậc đá sườn núi không tăng đơn điệu tại k={k_s}: {z_cur} <= {z_prev}")
            z_prev = z_cur
        self.assertAlmostEqual(z_prev, lay.Z_SUMMIT_PLAZA, places=3)

        tr = self.qa["traffic"]
        self.assertEqual(tr["stone_bridges"], 4)
        self.assertEqual(tr["arched_portals"], 4)
        self.assertEqual(tr["guardhouses"], 4)
        self.assertGreaterEqual(tr["trail_railing_posts"], 44)
        self.assertLessEqual(tr["lamp_railing_max_offset_m"], 0.01, f"Cột đèn chưa nằm trùng trục với lan can: {tr}")
        self.assertLessEqual(tr["summit_railing_join_gap_m"], 0.05, f"Lan can đường lên chưa nối khít vào lan can Sân Đỉnh: {tr}")
        self.assertEqual(tr["inner_cliff_gap_samples"], [], f"Còn khoảng hở giữa đường lên đỉnh và vách núi phía trong: {tr['inner_cliff_gap_samples']}")
        self.assertEqual(tr["outer_under_gap_samples"], [], f"Còn khoảng hở dưới mép ngoài đường lên đỉnh: {tr['outer_under_gap_samples']}")
        self.assertEqual(tr["house_climbing_ladders"], 5)
        self.assertGreaterEqual(tr["min_road_pass_width_m"], 1.15, f"Thang leo lấn chắn đường đi trên núi: {tr}")
        self.assertEqual(self.count_prefix("ESR_house_ladder_"), 5)
        self.assertEqual(tr["blocked_mouths"], [], f"Lan can chắn ngang miệng cầu/cổng/dốc: {tr['blocked_mouths']}")
        for bname, binfo in tr["flights"].items():
            self.assertEqual(binfo["end_piers"], 4, f"{bname} thiếu 4 trụ vuông kết thúc má cầu/thang")
            self.assertEqual(binfo["cheek_overhang_m"], 0.0, f"{bname} lòi mấu má cầu/thang")
            if bname.startswith("bridge_"):
                self.assertLessEqual(binfo["slope_deg"], 12.0, f"Cầu {bname} còn quá dốc khó đi: {binfo}")
            else:
                self.assertLessEqual(binfo["slope_deg"], 38.5, f"{bname} quá dốc: {binfo}")

        bh = self.qa["balustrade_height_m"]
        self.assertTrue(0.85 <= bh <= 0.95, f"Chiều cao lan can ngoài dải [0.85, 0.95]: {bh}")

    # ---- 6. BVHTree.overlap == 0, vật liệu PBR có texture đầy đủ & ngân sách <= 600k tam giác ----
    def test_06_zero_bvh_overlaps_pbr_materials_and_triangle_budget(self):
        self.assertEqual(self.qa["out_of_envelope"], [], f"Vật thể tràn khỏi sa bàn: {self.qa['out_of_envelope']}")
        overlaps = self.qa["overlaps"]
        self.assertGreaterEqual(len(overlaps), 22)
        bad = {k: v for k, v in overlaps.items() if v != 0}
        self.assertEqual(bad, {}, f"Phát hiện va chạm lưới BVHTree.overlap != 0: {bad}")

        for mat in self.g.get("materials", []):
            nm = mat.get("name", "")
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{nm}' thiếu texture PBR")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(float(ext["emissiveStrength"]), 0.55, f"Vật liệu '{nm}' vượt trần emission: {ext}")

        self.assertLessEqual(self.qa["unique_triangles"], 600_000)
        self.assertLessEqual(self.qa["triangles"], 600_000)
        self.assertLessEqual(self.instanced_tris, 600_000)
        self.assertGreaterEqual(self.instanced_tris, 100_000)


if __name__ == "__main__":
    unittest.main()
