r"""Kiểm bản thật A2 `eldarin-sanctuary-village` (cập nhật tinh chỉnh cục bộ v2 2026-12-05) qua chunk JSON của .glb + `<stem>.qa.json`.

Thiết kế: `docs/redo/a2_eldarin_sanctuary/design.md` + `ledger.md`. Bố cục + camera hero: `eldarin_real_layout.py`.
- Bảo toàn 100%: Đại Cổ Thụ Ánh Sáng, khối cao nguyên đá rêu 40×40 m, suối + 2 tầng thác + hồ ngọc lam,
  bến đậu thuyền 6 cọc gỗ (bỏ chiếc thuyền lẻ theo chỉ đạo tác giả), cầu vòm đá 4 trụ cầu và cổng vòm đá rêu.
- Khóa chất lượng theo phản hồi trực quan của tác giả:
  (1) Bộ rễ Đại Cổ Thụ liền mạch 360° cả trước lẫn sau (`detached_low_islands == 0`, `max_360_gap_m <= 0.02`),
      ôm chặt quần thể đá rêu gốc cây (`A2R_tree_base_boulders`) và rễ phụ uốn bám vách/núi trước + sau;
  (2) Đúng 2 căn nhà khung gỗ mái đá cân đối (`A2R_house_N1`, `A2R_house_N2`);
  (3) Đường lát đá cuội suối khít mạch tự nhiên uốn mượt (`max_turn_deg <= 16°`), gờ đá cuội viền tự nhiên (`A2R_path_curbs`),
      1 nhịp cầu thang đá sườn đồi tự nhiên (`A2R_stone_stairs`) + bậc xuống bến (`A2R_dock_stairs`) không trụ bê tông thô,
      dẫn lên ngã ba bo tròn mượt mà trên thềm trên (bỏ thang hộp phụ `A2R_arch_stairs` gây rối);
  (4) Cổng vòm đá rêu có ĐÚNG 1 đèn lồng treo chính giữa đỉnh vòm thả xuống (`arch_hanging_lanterns == 1`, `lanterns == 1`,
      xóa sạch toàn bộ đèn trụ/đèn vườn lẻ ngoài trời);
  (5) Khuôn viên thềm làng thoáng đẹp, chừa thông thoáng 100% lối đi (`decor_path_overlaps == []`).
"""

from __future__ import annotations

import json
import math
import os
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import eldarin_real_layout as lay  # noqa: E402

PROJ_GLB = Path(r"E:\Akunarch\projects\eldarin-sanctuary-village\clockwork\eldarin-sanctuary-village.glb")


def glb_path() -> Path:
    return Path(os.environ.get("ELDARIN_GLB", str(PROJ_GLB)))


def load_gltf(p: Path) -> dict:
    with p.open("rb") as f:
        magic, _v, _n = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF"
        clen, _t = struct.unpack("<I4s", f.read(8))
        return json.loads(f.read(clen))


def _local(nd):
    if "matrix" in nd:
        m = nd["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    tx, ty, tz = nd.get("translation", [0, 0, 0])
    qx, qy, qz, qw = nd.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = nd.get("scale", [1, 1, 1])
    return [
        [(1 - 2 * (qy * qy + qz * qz)) * sx, 2 * (qx * qy - qz * qw) * sy, 2 * (qx * qz + qy * qw) * sz, tx],
        [2 * (qx * qy + qz * qw) * sx, (1 - 2 * (qx * qx + qz * qz)) * sy, 2 * (qy * qz - qx * qw) * sz, ty],
        [2 * (qx * qz - qy * qw) * sx, 2 * (qy * qz + qx * qw) * sy, (1 - 2 * (qx * qx + qy * qy)) * sz, tz],
        [0, 0, 0, 1],
    ]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def _apply(m, x, y, z, w=1.0):
    return tuple(m[i][0] * x + m[i][1] * y + m[i][2] * z + m[i][3] * w for i in range(3))


def to_blender(p):
    return (p[0], -p[2], p[1])


@unittest.skipUnless(glb_path().is_file(), "Chưa dựng bản thật eldarin-sanctuary-village")
class EldarinRealRedoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = glb_path()
        cls.g = load_gltf(cls.path)
        qa = cls.path.with_suffix(".qa.json")
        cls.qa = json.loads(qa.read_text(encoding="utf-8")) if qa.is_file() else {}
        nodes = cls.g["nodes"]
        cls.names = [n.get("name", "") for n in nodes]
        parent = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
        cls.world = {}

        def w(i):
            if i not in cls.world:
                cls.world[i] = _mul(w(parent[i]), _local(nodes[i])) if i in parent else _local(nodes[i])
            return cls.world[i]
        for i in range(len(nodes)):
            w(i)

    def idx(self, name):
        self.assertTrue(name in self.names, f"thiếu node {name}")
        return self.names.index(name)

    def corners(self, i):
        nd = self.g["nodes"][i]
        for pr in self.g["meshes"][nd["mesh"]]["primitives"]:
            a = self.g["accessors"][pr["attributes"]["POSITION"]]
            for x in (a["min"][0], a["max"][0]):
                for y in (a["min"][1], a["max"][1]):
                    for z in (a["min"][2], a["max"][2]):
                        yield to_blender(_apply(self.world[i], x, y, z))

    def aabb(self, prefix, exact=False):
        lo, hi = [1e9] * 3, [-1e9] * 3
        found = False
        for i, n in enumerate(self.names):
            if (n == prefix if exact else n.startswith(prefix)) and "mesh" in self.g["nodes"][i]:
                found = True
                for p in self.corners(i):
                    lo = [min(a, b) for a, b in zip(lo, p)]
                    hi = [max(a, b) for a, b in zip(hi, p)]
        self.assertTrue(found, f"không có lưới nào tên {prefix}*")
        return lo, hi

    def origin(self, name):
        return to_blender(_apply(self.world[self.idx(name)], 0, 0, 0))

    def test_required_parts_present(self):
        for name in ("A2R_terrain", "A2R_lake_water", "A2R_stream_water", "A2R_lower_falls", "A2R_upper_falls", "A2R_falls_splash",
                     "A2R_stone_bridge", "A2R_bridge_body", "A2R_bridge_parapets", "A2R_arch_gate", "A2R_arch_stones",
                     "A2R_arch_hanging_lanterns", "A2R_stone_stairs", "A2R_dock_stairs",
                     "A2R_cobble_paths", "A2R_path_curbs", "A2R_timber_dock",
                     "A2R_wooden_fence", "A2R_wooden_crates", "A2R_barrels", "A2R_pines", "A2R_village_trees",
                     "A2R_garden_moss_rocks", "A2R_flower_bushes", "A2R_rear_peaks",
                     "A2R_sacred_tree", "A2R_tree_roots_cliff", "A2R_tree_base_boulders", "A2R_house_N1", "A2R_house_N2",
                     "A2R_upper_falls_rocks", "A2R_lower_falls_rocks", "A2R_upper_spring_stream"):
            self.idx(name)
        for removed in ("A2R_house_N3", "A2R_house_N4", "A2R_arch_stairs", "A2R_rowboat", "A2R_rowboat_hull",
                        "A2R_village_lanterns", "A2R_standing_lanterns"):
            self.assertNotIn(removed, self.names, f"còn phần tử cũ {removed} chưa dọn")

    def test_counts_and_single_center_arch_lantern(self):
        house_roots = [n for n in self.names if n.startswith("A2R_house_N") and n.count("_") == 2]
        self.assertEqual(house_roots, ["A2R_house_N1", "A2R_house_N2"], f"phải có đúng 2 căn nhà N1, N2: {house_roots}")
        self.assertEqual(sum(n.startswith("A2R_house_") and "chimney" in n for n in self.names), 2, "2 ống khói (1 mỗi nhà)")
        self.assertEqual(sum(n.startswith("A2R_lantern_standing_") for n in self.names), 0, "đã bỏ toàn bộ đèn đứng lẻ ngoài trời")
        c = self.qa.get("counts", {})
        self.assertEqual(c.get("houses"), 2)
        self.assertEqual(c.get("chimneys"), 2)
        self.assertEqual(c.get("arch_hanging_lanterns"), 1, "đúng 1 đèn lồng treo chính giữa cổng vòm")
        self.assertEqual(c.get("lanterns"), 1, "toàn cảnh chỉ giữ duy nhất 1 chiếc đèn treo ở giữa cổng vòm")
        self.assertEqual(c.get("village_lanterns"), 0, "đã xóa sạch đèn trụ dọc đường đi")
        self.assertEqual(c.get("dock_posts"), 6)
        self.assertEqual(c.get("rowboats", 0), 0, "đã bỏ thuyền, chỉ giữ bến gỗ đậu thuyền")
        self.assertEqual(c.get("bridge_ball_posts"), 4)
        self.assertEqual(c.get("arch_steps"), 3)
        self.assertEqual(c.get("falls"), 2)
        # Kiểm đèn treo nằm đúng chính giữa lòng cổng vòm
        ax, ay, az = self.origin("A2R_arch_gate")
        llo, lhi = self.aabb("A2R_arch_hanging_lanterns", exact=True)
        lx, ly = (llo[0] + lhi[0]) / 2, (llo[1] + lhi[1]) / 2
        self.assertLessEqual(math.hypot(lx - ax, ly - ay), 0.25, f"đèn treo lệch khỏi tâm cổng ({lx:.2f},{ly:.2f}) vs ({ax:.2f},{ay:.2f})")
        self.assertLessEqual(lhi[0] - llo[0], 1.3, "chỉ được có 1 cụm đèn nhỏ gọn ở giữa cổng (không treo 2 bên trụ)")
        self.assertLessEqual(lhi[1] - llo[1], 1.3, "chỉ được có 1 cụm đèn nhỏ gọn ở giữa cổng (không treo 2 bên trụ)")

    def test_sacred_tree_roots_grounded_360_and_clean(self):
        tm = self.qa.get("tree_root_metrics", {})
        self.assertTrue(tm, "thiếu tree_root_metrics trong .qa.json")
        self.assertEqual(tm.get("detached_low_islands"), 0, "còn mảnh rễ/đá rời lơ lửng quanh gốc cây")
        self.assertEqual(tm.get("back_shard_verts"), 0, "còn lưỡi đá thừa tách rời phía sau gốc cây")
        self.assertLessEqual(tm.get("max_360_gap_m", 9.9), 0.02, f"chân rễ cây còn bị hở cắt ngang khỏi mặt đất/đá ({tm.get('max_360_gap_m')} m)")
        self.assertGreaterEqual(tm.get("front_cliff_roots", 0), 12, "thiếu rễ phụ bám vách mặt trước")
        self.assertGreaterEqual(tm.get("back_roots", 0), 8, "thiếu rễ phụ bám đá mặt sau")
        self.assertGreaterEqual(tm.get("base_boulders", 0), 24, "thiếu quần thể đá rêu ôm gốc cây 360°")

    def test_two_balanced_houses_proportions_and_grounding(self):
        props = self.qa.get("house_metrics", {})
        self.assertEqual(set(props.keys()), {"N1", "N2"})
        for k in ("N1", "N2"):
            lo, hi = self.aabb(f"A2R_house_{k}_body")
            self.assertGreater(lo[0], -20.1)
            self.assertLess(hi[0], 20.1)
            self.assertGreater(lo[1], -20.1)
            self.assertLess(hi[1], 20.1)
            ratio = props[k]["rise_over_w"]
            self.assertGreaterEqual(ratio, 0.45)
            self.assertLessEqual(ratio, 0.72)
            self.assertLessEqual(props[k]["ground_gap_m"], 0.02)
        self.assertLess(self.origin("A2R_house_N1")[2], 5.5)
        self.assertGreater(self.origin("A2R_house_N2")[2], 10.0)

    def test_smooth_curbed_paths_and_natural_stairs(self):
        pm = self.qa.get("path_metrics", {})
        self.assertTrue(pm, "thiếu path_metrics trong .qa.json")
        self.assertLessEqual(pm["max_turn_deg"], 16.0, f"đường còn gãy khúc ({pm['max_turn_deg']:.1f}°)")
        self.assertGreaterEqual(pm["curb_stones"], 85, f"thiếu gờ đá viền ({pm['curb_stones']})")
        self.assertLessEqual(pm["max_curb_gap_m"], 0.03)
        self.assertLessEqual(pm["cobble_mean_luma"], 0.58)
        self.assertGreaterEqual(pm["cobble_mean_luma"], 0.24)
        self.assertEqual(pm.get("blocked_mouths", []), [], f"gờ đá chắn miệng lối rẽ/cầu thang: {pm.get('blocked_mouths')}")
        self.assertLess(self.aabb("A2R_cobble_paths")[1][2], 11.5)
        self.assertLess(self.aabb("A2R_path_curbs")[1][2], 11.5)

        sm = self.qa.get("stair_metrics", {})
        self.assertEqual(set(sm.keys()), {"main", "dock"}, "chỉ giữ 1 nhịp thang sườn đồi chính + 1 nhịp thang xuống bến thuyền")
        for flight_name, fl in sm.items():
            self.assertLessEqual(fl["slope_deg"], 31.8, f"nhịp thang {flight_name} quá dốc ({fl['slope_deg']:.1f}°)")
            self.assertGreaterEqual(fl["riser_m"], 0.15)
            self.assertLessEqual(fl["riser_m"], 0.25)
            self.assertGreaterEqual(fl["tread_m"], 0.36)
            self.assertEqual(fl["exposed_steps"], fl["total_steps"], f"nhịp {flight_name} có bậc bị chìm đất")
            self.assertLessEqual(fl["end_gap_z_m"], 0.06)
            self.assertLessEqual(fl["end_gap_xy_m"], 0.35)

        wg = self.qa.get("walk_graph", {})
        self.assertTrue(wg.get("connected"), f"mạng đi bộ bị đứt đoạn: {wg}")
        for dest in ("dock", "fence_gate", "house_N1", "stairs_top_fork", "arch_gate", "bridge_west", "bridge_east", "house_N2"):
            self.assertIn(dest, wg.get("reachable", []), f"điểm {dest} chưa nối thông vào mạng đường/thang")

    def test_village_courtyard_decor_clear_of_walkways(self):
        self.assertEqual(self.qa.get("decor_path_overlaps"), [], f"tiểu cảnh lấn vào lòng đường/cầu thang: {self.qa.get('decor_path_overlaps')}")

    def test_anti_spoil(self):
        for n in self.names:
            low = n.lower()
            for bad in ("person", "human", "character", "statue", "villager", "sword", "elf"):
                self.assertNotIn(bad, low, f"chống spoil: {n}")

    def test_dimensions(self):
        lo, hi = self.aabb("A2R_terrain")
        self.assertAlmostEqual(hi[0] - lo[0], 40.0, delta=0.5)
        self.assertAlmostEqual(hi[1] - lo[1], 40.0, delta=0.5)
        self.assertAlmostEqual(lo[2], lay.Z_BOTTOM, delta=0.05)
        tlo, thi = self.aabb("A2R_sacred_tree")
        self.assertAlmostEqual(thi[2], 43.6, delta=2.2)

    def test_closed_solids(self):
        closed = self.qa.get("closed", {})
        self.assertTrue(closed)
        for k in ("A2R_terrain", "A2R_lake_water", "A2R_stream_water", "A2R_rear_peaks", "A2R_bridge_body", "A2R_tree_base_boulders"):
            self.assertIn(k, closed)
        bad = [k for k, ok in closed.items() if not ok]
        self.assertFalse(bad, f"lưới hở: {bad}")

    def test_buildings_do_not_intersect_nature(self):
        self.assertEqual(self.qa.get("overlaps"), [], f"công trình giao đá/núi/cây: {self.qa.get('overlaps', [])[:5]}")

    def test_paths_avoid_houses_and_meet_bridge(self):
        self.assertEqual(self.qa.get("path_house_overlaps"), [])
        ends = [tuple(p) for pts in self.qa["paths"] for p in (pts[0], pts[-1])]
        for bx, by in self.qa["bridge_ends"]:
            d = min(math.hypot(x - bx, y - by) for x, y in ends)
            self.assertLess(d, 0.55)

    def test_falls_attached_to_rock(self):
        for falls, rocks in (("A2R_upper_falls", "A2R_upper_falls_rocks"), ("A2R_lower_falls", "A2R_lower_falls_rocks")):
            flo, fhi = self.aabb(falls, exact=True)
            rlo, rhi = self.aabb(rocks)
            self.assertGreaterEqual(rhi[2], fhi[2] - 0.3)
            self.assertLessEqual(rlo[0], flo[0] + 0.2)
            self.assertGreaterEqual(rhi[0], fhi[0] - 0.2)

    def test_upper_falls_fed_from_behind_tree(self):
        flo, fhi = self.aabb("A2R_upper_falls", exact=True)
        slo, shi = self.aabb("A2R_upper_spring_stream")
        self.assertGreaterEqual(shi[2], fhi[2] - 0.2)
        self.assertLessEqual(slo[0], flo[0] - 4.0)
        tx = self.origin("A2R_sacred_tree")[0]
        self.assertLessEqual(slo[0], tx + 4.0)

    def test_upper_falls_faces_hero_camera(self):
        self.assertGreaterEqual(self.qa["upper_falls_facing"], 2.0)

    def test_both_falls_use_streak_material(self):
        for name in ("A2R_upper_falls", "A2R_lower_falls"):
            mesh = self.g["meshes"][self.g["nodes"][self.idx(name)]["mesh"]]
            mats = {self.g["materials"][p["material"]]["name"] for p in mesh["primitives"]}
            self.assertEqual(mats, {"A2R_falls_streak"})
        self.assertFalse(any(m.get("name") == "A2R_falls" for m in self.g["materials"]))

    def test_stream_water_stops_at_falls_lip(self):
        self.assertLessEqual(self.qa["stream_past_lip_m"], 0.05)

    def test_lower_falls_covers_gorge_mouth(self):
        x0, x1 = self.qa["lower_falls_mouth"]
        flo, fhi = self.aabb("A2R_lower_falls", exact=True)
        self.assertLessEqual(flo[0], x0 + 0.05)
        self.assertGreaterEqual(fhi[0], x1 - 0.05)
        slo, shi = self.aabb("A2R_stream_water", exact=True)
        self.assertGreaterEqual(fhi[2], shi[2])

    def test_lake_cutaway_at_front_corner(self):
        lo, hi = self.aabb("A2R_lake_water")
        self.assertGreaterEqual(hi[0], 19.95)
        self.assertLessEqual(lo[1], -19.95)
        self.assertAlmostEqual(hi[2], lay.Z_WATER, delta=0.05)
        mesh = self.g["meshes"][self.g["nodes"][self.idx("A2R_lake_water")]["mesh"]]
        mats = {self.g["materials"][p["material"]]["name"] for p in mesh["primitives"]}
        self.assertTrue(any("water_cut" in m for m in mats))

    def test_hero_layout_matches_concept(self):
        checks = [
            ("A2R_house_N1", (235, 675), 75),
            ("A2R_house_N2", (865, 575), 45),
            ("A2R_stone_bridge", (715, 595), 40),
            ("A2R_arch_gate", (380, 515), 45),
            ("A2R_timber_dock", (545, 830), 40),
        ]
        for name, uv, tol in checks:
            p = lay.project(self.origin(name))
            d = math.hypot(p[0] - uv[0], p[1] - uv[1])
            self.assertLess(d, tol, f"{name} chiếu ra ({p[0]:.0f}, {p[1]:.0f}), concept ({uv[0]}, {uv[1]}), lệch {d:.0f} px")
        lo, hi = self.aabb("A2R_sacred_tree")
        top = lay.project(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2]))
        self.assertLess(abs(top[1] - 30), 45)

    def test_tree_faces_hero_camera(self):
        i = self.idx("A2R_sacred_tree")
        ext = self.g["nodes"][i].get("extras", {})
        self.assertIn("face_rz", ext)
        x, y, _ = self.origin("A2R_sacred_tree")
        want = math.atan2(lay.CAM_LOC[0] - x, -(lay.CAM_LOC[1] - y))
        self.assertLess(abs(math.remainder(ext["face_rz"] - want, 2 * math.pi)), 0.05)

    def test_every_material_textured(self):
        for m in self.g.get("materials", []):
            self.assertIn("baseColorTexture", m.get("pbrMetallicRoughness", {}))

    def test_triangle_budget(self):
        tri = []
        for mesh in self.g["meshes"]:
            tri.append(sum(self.g["accessors"][p["indices"]]["count"] // 3 for p in mesh["primitives"] if "indices" in p))
        total = sum(tri[n["mesh"]] for n in self.g["nodes"] if "mesh" in n)
        self.assertGreater(total, 100_000)
        self.assertLessEqual(total, 600_000)


if __name__ == "__main__":
    unittest.main()
