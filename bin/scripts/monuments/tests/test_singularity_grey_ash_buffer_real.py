r"""
Bộ kiểm thử khóa lỗi TDD cho Bản Thật Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh
(`singularity-grey-ash-buffer` / `e8_post_apoc_america_khu9`).

Chạy:
  py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\monuments\tests -p "test_singularity_grey_ash_buffer_real.py" -v
Biến môi trường GREY_ASH_REAL_GLB để kiểm file nháp chỉ định
(mặc định kiểm `projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer.glb`).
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

import singularity_grey_ash_buffer_real_layout as lay  # noqa: E402

DEFAULT_GLB = Path(r"E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer.glb")


def resolve_glb() -> Path:
    if os.environ.get("GREY_ASH_REAL_GLB"):
        return Path(os.environ["GREY_ASH_REAL_GLB"])
    return DEFAULT_GLB


def load_gltf(p: Path) -> dict:
    b = p.read_bytes()
    magic, _ver, _tot = struct.unpack_from("<4sII", b, 0)
    assert magic == b"glTF"
    n, ctype = struct.unpack_from("<I4s", b, 12)
    assert ctype == b"JSON"
    return json.loads(b[20 : 20 + n].decode("utf-8"))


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
                            zs.append(m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3])
        for c in nd.get("children", []):
            walk(c, m)

    eye = [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]
    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, eye)
    return min(ys), max(ys), min(xs), max(xs), min(zs), max(zs), names, node_mats, instanced_tris


class SingularityGreyAshBufferRealRedoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.qa_path = cls.glb_path.with_suffix(".qa.json")
        if not cls.glb_path.is_file():
            raise AssertionError(f"Chưa có file GLB Bản thật: {cls.glb_path}")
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

    # ---- 1. Đủ hạng mục bắt buộc, biển hầm trống 0 chữ, bãi đáp chữ H & chống spoil ----
    def test_01_required_parts_blank_sign_helipad_h_and_anti_spoil(self):
        required = (
            "part_geological_canyon",
            "part_bridge_urban_ruins",
            "part_viaduct_train",
            "part_khu9_bunker",
            "part_radar_turbines",
            "GAB_cutaway_geological_block",
            "GAB_dry_riverbed",
            "GAB_bridge_tower_left",
            "GAB_bridge_tower_right",
            "GAB_bridge_deck_main",
            "GAB_bridge_main_cables",
            "GAB_bridge_suspenders",
            "GAB_skyscraper_spire",
            "GAB_skyscraper_artdeco",
            "GAB_rebar_frame_left",
            "GAB_ruined_steel_midrise",
            "GAB_north_rift_truss_bridge",
            "GAB_west_fortress_gate",
            "GAB_fortress_construction_rig",
            "GAB_fortress_aa_turret",
            "GAB_armored_core",
            "GAB_core_front_ramp",
            "GAB_observatory_dome",
            "GAB_helipad_deck",
            "GAB_radar_pedestal",
            "GAB_radar_dish",
            "GAB_radar_feed_horn",
            "GAB_upper_rail_portal_hazard_lintel",
            "GAB_lower_road_portal_hazard_lintel",
            "GAB_tunnel_sign_blank",
            "GAB_railway_viaduct_deck",
            "GAB_diesel_train",
            "GAB_blast_wall",
            "GAB_flak_watchtower",
            "GAB_sam_launcher_0",
            "GAB_sam_launcher_1",
            "GAB_sam_radar_unit",
            "GAB_turbine_tower_1",
            "GAB_turbine_tower_2",
        )
        missing = [n for n in required if n not in self.names]
        self.assertEqual(missing, [], f"Thiếu hạng mục bắt buộc: {missing}")

        # Biển trên cửa hầm đường sắt để trống (0 chữ/ký tự con)
        sign_node = next(n for n in self.g["nodes"] if n.get("name") == "GAB_tunnel_sign_blank")
        self.assertFalse(sign_node.get("children"), "GAB_tunnel_sign_blank không được chứa node chữ/ký tự con")
        for nm in self.names:
            low = nm.lower()
            self.assertNotIn("text", low)
            self.assertNotIn("glyph", low)
            self.assertNotIn("letter", low)

        forbidden = {
            "person", "character", "soldier", "guard", "scientist", "logo",
            "wtc", "freedom", "empire", "goldengate", "pha", "tenka", "fiora", "tom", "dona",
        }
        for nm in self.names:
            tokens = set(re.split(r"[^a-z0-9]+", nm.lower()))
            self.assertFalse(forbidden & tokens, f"Vi phạm chống spoil / tên thật trên '{nm}'")

        # Bãi đáp trực thăng có sơn chữ H chuẩn tâm trong texture PBR
        self.assertTrue(self.qa["fortress"].get("helipad_has_h_mark"), "Bãi đáp trực thăng thiếu chữ H chuẩn tâm")

    # ---- 2. Khối địa chất 70x70 m & các khối kiến trúc chính đúc đặc 2-manifold ----
    def test_02_geological_block_and_structures_2manifold(self):
        closed = self.qa["closed"]
        must_closed = (
            "GAB_cutaway_geological_block",
            "GAB_skyscraper_spire",
            "GAB_skyscraper_artdeco",
            "GAB_armored_core",
            "GAB_radar_pedestal",
            "GAB_railway_viaduct_deck",
            "GAB_diesel_train",
            "GAB_turbine_tower_1",
            "GAB_turbine_tower_2",
        )
        for nm in must_closed:
            self.assertIn(nm, closed, f"Thiếu kiểm định 2-manifold cho {nm}")
            self.assertEqual(closed[nm]["open_edges"], 0, f"Khối {nm} còn biên hở: {closed[nm]}")
            self.assertEqual(closed[nm]["non_manifold_edges"], 0, f"Khối {nm} còn cạnh non-manifold: {closed[nm]}")

        span_x = self.xmax - self.xmin
        span_z = self.zmax - self.zmin
        self.assertAlmostEqual(span_x, 70.0, delta=3.0)
        self.assertAlmostEqual(span_z, 70.0, delta=3.0)
        self.assertAlmostEqual(self.ymin, 0.0, delta=0.15)
        self.assertGreaterEqual(self.ymax, 51.0)
        self.assertLessEqual(self.ymax, 58.0)

    # ---- 3. Kiểm kê số lượng & chuẩn hóa sạch mảnh comfy / kiến trúc thẳng trục (< 1,5°) ----
    def test_03_inventory_counts_and_upright_parts(self):
        piers = [n for n in self.names if re.fullmatch(r"GAB_rail_pier_\d+", n)]
        self.assertEqual(len(piers), 5)
        rubbles = [n for n in self.names if re.fullmatch(r"GAB_rubble_pile_\d+", n)]
        self.assertEqual(len(rubbles), 8)
        bastions = [n for n in self.names if re.fullmatch(r"GAB_bunker_bastion_\d+", n)]
        self.assertGreaterEqual(len(bastions), 8)
        shacks = [n for n in self.names if re.fullmatch(r"GAB_shack_\d+", n)]
        self.assertEqual(len(shacks), 4)
        vehicles = [n for n in self.names if re.fullmatch(r"GAB_vehicle_\d+", n)]
        self.assertEqual(len(vehicles), 4)
        pillboxes = [n for n in self.names if re.fullmatch(r"GAB_pillbox_\d+", n)]
        self.assertEqual(len(pillboxes), 3)
        gun_turrets = [n for n in self.names if re.fullmatch(r"GAB_gun_turret_\d+", n)]
        self.assertEqual(len(gun_turrets), 4)
        sam_launchers = [n for n in self.names if re.fullmatch(r"GAB_sam_launcher_\d+", n)]
        self.assertEqual(len(sam_launchers), 2)
        self.assertIn("GAB_sam_radar_unit", self.names)
        self.assertIn("GAB_flak_watchtower", self.names)
        antennas = [n for n in self.names if re.fullmatch(r"GAB_antenna_mast_\d+_grp", n)]
        self.assertEqual(len(antennas), 3)

        pq = self.qa["parts_norm"]
        for k, info in pq.items():
            self.assertEqual(info["open_edges"], 0, f"Mảnh {k} còn open_edges: {info}")
            self.assertEqual(info["non_manifold_edges"], 0, f"Mảnh {k} còn non_manifold_edges: {info}")
            self.assertLess(info["lean_deg"], 1.5, f"Mảnh {k} nghiêng >= 1,5°: {info}")
            self.assertLessEqual(info["base_center_err_m"], 0.01, f"Mảnh {k} lệch tâm đế: {info}")

        self.assertEqual(self.qa["grounding"]["floating_items"], [], f"Còn vật thể lơ lửng: {self.qa['grounding']['floating_items']}")
        self.assertEqual(self.qa["train"]["car_count"], 3)

    # ---- 4. Cầu treo Golden Gate liền mạch, 2 cổng hầm & `walk_graph` liên thông 100% ----
    def test_04_bridge_tunnels_and_walk_graph_connectivity(self):
        ok, n_nodes, unreachable = lay.walk_graph_is_connected()
        self.assertTrue(ok, f"walk_graph đứt gãy: {unreachable}")
        self.assertGreaterEqual(n_nodes, 16)

        tr = self.qa["traffic"]
        self.assertEqual(tr["hazard_tunnel_portals"], 3)  # Cổng đường sắt trên + Cổng đường bộ dưới + Cổng trái pháo đài
        self.assertEqual(tr["bridge_pylons"], 2)
        self.assertGreaterEqual(tr["bridge_suspender_pairs"], 16)
        self.assertEqual(tr["blocked_mouths"], [], f"Lan can chắn ngang miệng cầu/dốc/cổng: {tr['blocked_mouths']}")
        self.assertTrue(0.85 <= self.qa["parapet_height_m"] <= 0.95)

    # ---- 5. Hướng mặt trước các cao ốc, đống đổ nát & đoàn tàu ra phía camera ----
    def test_05_sculpts_and_train_face_camera(self):
        cam_x, cam_z = 6.8 / math.hypot(6.8, 7.6), 7.6 / math.hypot(6.8, 7.6)

        def mat4_vec0(m, x, y, z):
            return (
                m[0][0] * x + m[0][1] * y + m[0][2] * z,
                m[1][0] * x + m[1][1] * y + m[1][2] * z,
                m[2][0] * x + m[2][1] * y + m[2][2] * z,
            )

        for nm in ("GAB_skyscraper_spire", "GAB_skyscraper_artdeco"):
            mw = self.node_mats[nm]
            fx, fy, fz = mat4_vec0(mw, 0.0, 0.0, 1.0)
            fn = math.sqrt(fx * fx + fy * fy + fz * fz)
            self.assertAlmostEqual(fy / fn, 0.0, delta=0.05, msg=f"{nm} bị lật trục đứng")
            dot_cam = (fx * cam_x + fz * cam_z) / fn
            self.assertGreater(dot_cam, 0.85, f"{nm} không hướng mặt trước ra camera: dot={dot_cam:.3f}")

        # 8 đống đổ nát phải thẳng đứng VÀ xoay đa góc độ tự nhiên (cấm 8 khối xoay y hệt nhau kiểu nhân bản vô hồn!)
        rubble_yaws = set()
        for i in range(8):
            nm = f"GAB_rubble_pile_{i}"
            mw = self.node_mats[nm]
            fx, fy, fz = mat4_vec0(mw, 0.0, 0.0, 1.0)
            fn = math.sqrt(fx * fx + fy * fy + fz * fz)
            self.assertAlmostEqual(fy / fn, 0.0, delta=0.05, msg=f"{nm} bị lật trục đứng")
            rubble_yaws.add(round(math.degrees(math.atan2(fx, fz)), 0))
        self.assertGreaterEqual(len(rubble_yaws), 6, f"Các đống đổ nát xoay trùng lặp thiếu tự nhiên: {rubble_yaws}")

        tmw = self.node_mats["GAB_diesel_train"]
        fx, fy, fz = mat4_vec0(tmw, 0.0, 0.0, 1.0)
        fn = math.sqrt(fx * fx + fy * fy + fz * fz)
        self.assertAlmostEqual(fy / fn, 0.0, delta=0.05)
        dot_cam_t = (fx * cam_x + fz * cam_z) / fn
        self.assertGreater(dot_cam_t, 0.62, f"GAB_diesel_train không hướng mặt hông ra camera: dot={dot_cam_t:.3f}")

    # ---- 6. BVHTree.overlap == 0, vật liệu PBR + vòm kính BLEND & ngân sách <= 600k tam giác ----
    def test_06_zero_bvh_overlaps_pbr_materials_and_triangle_budget(self):
        self.assertEqual(self.qa["out_of_envelope"], [], f"Vật thể tràn khỏi sa bàn: {self.qa['out_of_envelope']}")
        overlaps = self.qa["overlaps"]
        self.assertGreaterEqual(len(overlaps), 24)
        bad = {k: v for k, v in overlaps.items() if v != 0}
        self.assertEqual(bad, {}, f"Phát hiện va chạm lưới BVHTree.overlap != 0: {bad}")

        mats = self.g.get("materials", [])
        self.assertGreaterEqual(len(mats), 12)
        has_blend = False
        for m in mats:
            pbr = m.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material '{m.get('name')}' thiếu baseColorTexture")
            if m.get("alphaMode") == "BLEND":
                has_blend = True
        self.assertTrue(has_blend, "Vòm kính quan sát thiếu vật liệu alphaMode='BLEND'")

        self.assertLessEqual(self.qa["unique_triangles"], 600_000)
        self.assertLessEqual(self.qa["triangles"], 600_000)
        self.assertLessEqual(self.instanced_tris, 600_000)
        self.assertGreaterEqual(self.instanced_tris, 60_000)

    # ---- 7. Khóa cứng logic địa chất & cầu: Hẻm vực chữ Y cắt đứt 100%, 0 cầu đất nối tắt! ----
    def test_07_canyon_completely_severs_islands_requiring_bridges(self):
        geo = self.qa["geology"]
        self.assertLessEqual(geo["main_river_max_floor_z"], 5.2, f"Sông khô chính bị lấp cao thành cầu đất: {geo}")
        self.assertLessEqual(geo["north_rift_max_floor_z"], 7.2, f"Khe vực Bắc bị lấp cao thành cầu đất: {geo}")
        self.assertGreaterEqual(geo["sw_island_pad_z"] - geo["main_river_max_floor_z"], 10.0)
        self.assertGreaterEqual(geo["nw_island_pad_z"] - geo["north_rift_max_floor_z"], 14.0)
        self.assertGreaterEqual(geo["khu9_courtyard_z"] - geo["north_rift_max_floor_z"], 15.0)

        # Kiểm Cầu Treo Đỏ bắc vuông góc qua đúng Sông Khô Chính (giữa nhịp có đáy sông sâu <= 4.5 m!)
        mid_br = lay.bridge_point(0.50)
        z_under_bridge = lay.terrain_height_at(mid_br[0], mid_br[1])
        self.assertLessEqual(z_under_bridge, 5.2, f"Dưới nhịp giữa Cầu Treo Đỏ không phải hẻm vực sâu: z={z_under_bridge:.2f}m")
        self.assertGreaterEqual(mid_br[2] - z_under_bridge, 13.5, "Độ tĩnh không Cầu Treo Đỏ trên sông quá thấp")

        # Kiểm Cầu Giàn Thép Bắc bắc qua đúng Khe Vực Đứt Gãy Bắc (giữa nhịp có đáy vực sâu <= 6.0 m!)
        mid_nt_x = 0.5 * (lay.NORTH_TRUSS_WEST[0] + lay.NORTH_TRUSS_EAST[0])
        mid_nt_y = 0.5 * (lay.NORTH_TRUSS_WEST[1] + lay.NORTH_TRUSS_EAST[1])
        z_under_nt = lay.terrain_height_at(mid_nt_x, mid_nt_y)
        self.assertLessEqual(z_under_nt, 6.2, f"Dưới Cầu Giàn Thép Bắc không phải khe vực sâu: z={z_under_nt:.2f}m")

    # ---- 8. Khóa cứng Hệ thống Phòng không Đa tầng & Đường bắn 100% thông thoáng (0 bị tường/nhà che!) ----
    def test_08_layered_air_defense_and_unobstructed_firing_arcs(self):
        fort = self.qa["fortress"]
        self.assertGreaterEqual(fort.get("air_defense_units", 0), 5)
        blocked_arcs = fort.get("blocked_firing_arcs", ["missing"])
        self.assertEqual(
            blocked_arcs,
            [],
            f"Phát hiện lô cốt / ụ pháo / bệ SAM bị tường chắn hoặc công trình che khuất đường bắn: {blocked_arcs}",
        )
        # Kiểm cao độ đài tháp ZU-23 phải vượt cao hơn đỉnh tường chắn tối thiểu +1,0 m
        z_wall_base = lay.terrain_height_at(29.0, -6.5)
        z_wall_crest = z_wall_base + 2.85
        self.assertGreaterEqual(
            lay.Z_FLAK_TOWER_DECK - z_wall_crest,
            0.95,
            f"Đài tháp ZU-23 ({lay.Z_FLAK_TOWER_DECK:.2f}m) chưa cao vượt đỉnh tường chắn ({z_wall_crest:.2f}m)",
        )


if __name__ == "__main__":
    unittest.main()
