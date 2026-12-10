r"""Kiểm định TDD file `.glb` & `.qa.json` BẢN CƠ KHÍ Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan`, Chế độ C bám sát `concept_house_e4a_kalyan_forge_clockwork_hero.jpg` & kế thừa tinh hoa Bản thật):

1. Bảo toàn tuyệt đối 100% Bản thật (`singularity-ganges-kalyan.glb` SHA-256 `deaf08833a8e37b7...`, `preview_render_path`, `glb_path`).
2. Clip `idle` (8,0s @ 24fps) mượt mà trên toàn bộ bánh răng 5 vùng, vít me đe, trục cam búa máy + bánh đà, chồng nồi nấu Ukku,
   2 tuabin ống thông khói mái giáp, đôi ống bễ thổi lò, con lắc, 3 lớp sóng đồng sông Hằng trượt mượt & thuyền cơ khí (`seam <= 0,05° / <= 0,5 mm`).
3. Kế thừa tinh hoa Bản thật + Cơ khí hóa sâu:
   - Ngôi nhà chữ L nối liền 1 khối (`CW_l_workshop_plinth`, `CW_straw_sleeping_bunk`), mái giáp đồng–thép gân nổi (`CW_armored_gable_roof`, `CW_roof_standing_ribs`).
   - Cửa lò Wootz vòm đồng tán đinh quay đúng hướng sang trái về phía đe (`furnace_mouth_to_anvil_dot >= 0,90`) + dàn bánh răng dẫn động đôi ống bễ thổi lò.
   - Đe rèn 292 TCN dáng dẹp (`CW_anvil_292bce`) trên bệ rễ đồng khoét hở mặt trước (`CW_anvil_bronze_pedestal`, cấm hộp sắt kín) + trục cam búa máy & bánh đà + đúng 1 búa rèn tay thủ công.
   - Cây Me cổ thụ đồng tán đinh tròn đầy `360°` (`canopy_xy_aspect >= 0,82`, `tree_detached_islands == 0`, `0` cành ống phụ rời lơ lửng!).
   - Chống spoil 100%: `0` vũ khí (`talwar/spear/sword/weapon`), `0` nhân vật, `4` bảng đồng trơn không chữ (`CW_brass_plaque_blank_0..3`), đủ nông cụ & dao rựa thép Wootz.
4. Kín `2-manifold` (`open_edges == 0, non_manifold_edges == 0`), `gear_wall_overlaps == []`, `<= 900.000` tam giác, đủ `baseColorTexture` PBR (`metallic <= 0,90`).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from test_mechanism_glb import accessor, read_glb  # noqa: E402

PROJ = Path(r"E:\Akunarch\projects\singularity-ganges-kalyan\clockwork")
PROJ_JSON = PROJ.parent / "project.akun.json"
SPEC = PROJ / "singularity-ganges-kalyan.mechanism.json"
REAL_GLB = PROJ / "singularity-ganges-kalyan.glb"
REAL_PREVIEW = PROJ / "singularity-ganges-kalyan_preview_1080p.png"
EXPECTED_REAL_GLB_SHA256 = "deaf08833a8e37b75ee08662b7604af4bd37df633790554bb68223df96296dd9"
EXPECTED_REAL_PREVIEW_SHA256 = "4bec2bec96b5af585901408594f2a7e73a5c0fbf33814813c1b130b0994eaf6c"

GLB_CANDIDATES = (
    PROJ / "_master" / "singularity-ganges-kalyan_mechanism.glb",
    PROJ / "singularity-ganges-kalyan_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("GANGES_KALYAN_MECH_GLB")
    if env:
        return Path(env)
    existing = [p for p in GLB_CANDIDATES if p.is_file()]
    if existing:
        return max(existing, key=lambda p: p.stat().st_mtime)
    return GLB_CANDIDATES[1]


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def rel_angle_deg(q0, q1) -> float:
    x, y, z, w = qmul(q1, (-q0[0], -q0[1], -q0[2], q0[3]))
    return math.degrees(2.0 * math.atan2(math.sqrt(x * x + y * y + z * z), abs(w)))


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí singularity-ganges-kalyan")
class SingularityGangesKalyanMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.gltf, cls.bin = read_glb(cls.glb_path)
        cls.spec = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.nodes = cls.gltf["nodes"]
        cls.names = [n.get("name") or "" for n in cls.nodes]
        cls.mat_names = [m.get("name") or "" for m in cls.gltf.get("materials", [])]
        anims = cls.gltf.get("animations", [])
        cls.anim_names = [a.get("name") for a in anims]
        cls.idle_anim = next((a for a in anims if a.get("name") == "idle"), None)

    def track(self, node_name: str, path: str = "rotation"):
        self.assertIsNotNone(self.idle_anim, "Thiếu clip 'idle' trong .glb")
        self.assertIn(node_name, self.names, f"Thiếu node '{node_name}' trong .glb")
        node_idx = self.names.index(node_name)
        ch = next(
            (c for c in self.idle_anim["channels"] if c["target"].get("node") == node_idx and c["target"].get("path") == path),
            None,
        )
        self.assertIsNotNone(ch, f"Node '{node_name}' thiếu kênh animation '{path}' trong clip idle")
        smp = self.idle_anim["samplers"][ch["sampler"]]
        times = [t[0] for t in accessor(self.gltf, self.bin, smp["input"])]
        vals = accessor(self.gltf, self.bin, smp["output"])
        return times, vals

    def test_01_real_monument_strictly_preserved(self):
        self.assertTrue(REAL_GLB.is_file(), "Mất file .glb của Bản thật!")
        self.assertTrue(REAL_PREVIEW.is_file(), "Mất ảnh preview_1080p của Bản thật!")
        real_sha = hashlib.sha256(REAL_GLB.read_bytes()).hexdigest()
        prev_sha = hashlib.sha256(REAL_PREVIEW.read_bytes()).hexdigest()
        self.assertEqual(real_sha, EXPECTED_REAL_GLB_SHA256, "File .glb Bản thật bị thay đổi SHA-256!")
        self.assertEqual(prev_sha, EXPECTED_REAL_PREVIEW_SHA256, "Ảnh preview Bản thật bị thay đổi SHA-256!")

        manifest = json.loads(PROJ_JSON.read_text(encoding="utf-8"))
        cw = manifest.get("clockwork", {})
        self.assertEqual(Path(cw.get("glb_path", "")), REAL_GLB, "clockwork.glb_path của Bản thật bị ghi đè!")
        self.assertEqual(Path(cw.get("preview_render_path", "")), REAL_PREVIEW, "preview_render_path của Bản thật bị ghi đè!")

    def test_02_idle_clip_present_and_even_duration(self):
        self.assertEqual(self.anim_names, ["idle"], f"Chỉ xuất duy nhất clip ['idle'] theo chuẩn Chế độ C: {self.anim_names}")
        first_gear = f"CW_{self.spec['gears'][0]['id']}"
        t0, _ = self.track(first_gear, "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_03_all_gears_and_spinners_rotate_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 96, f"{nm}: quá ít mẫu keyframe")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 30.0, f"{nm}: bánh răng đứng im ({max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: giật điểm nối idle {seam_deg:.4f}° > 0.05°")

        for sp in self.spec["spinners"]:
            nm = sp["part"]
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 96)
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 30.0, f"{nm}: trục xoay đứng im ({max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: giật điểm nối idle {seam_deg:.4f}° > 0.05°")

    def test_04_bellows_hammer_pendulum_ganges_waves_and_boat_animate_seamlessly(self):
        for osc_part, min_deg in (
            ("CW_pendulum", 6.0),
            ("CW_trip_hammer_arm", 10.0),
            ("CW_anvil_rocker_link", 8.0),
            ("CW_forge_bellows_top_L", 5.5),
            ("CW_forge_bellows_top_R", 5.5),
        ):
            _, quats = self.track(osc_part, "rotation")
            amp = max(rel_angle_deg(quats[0], q) for q in quats)
            self.assertGreater(amp, min_deg, f"{osc_part}: biên độ dao động quá nhỏ ({amp:.2f}°)")
            self.assertLessEqual(rel_angle_deg(quats[0], quats[-1]), 0.05, f"{osc_part}: giật góc nối đầu-cuối")

        for wi in range(3):
            nm = f"CW_ganges_wave_{wi}"
            _, w_pos = self.track(nm, "translation")
            seam_mm = math.dist(w_pos[0], w_pos[-1]) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"{nm}: lệch điểm nối sóng đồng {seam_mm:.3f} mm")
            span = max(math.dist(w_pos[0], p) for p in w_pos)
            self.assertGreaterEqual(span, 0.18, f"{nm}: sóng đồng sông Hằng trượt quá yếu ({span:.3f} m)")

        _, b_pos = self.track("CW_river_boat", "translation")
        self.assertLessEqual(math.dist(b_pos[0], b_pos[-1]) * 1000.0, 0.5, "CW_river_boat bị giật dịch chuyển")
        span_y = max(p[1] for p in b_pos) - min(p[1] for p in b_pos)
        self.assertGreaterEqual(span_y, 0.06, f"Thuyền nhún quá yếu ({span_y:.3f} m)")
        _, b_rot = self.track("CW_river_boat", "rotation")
        self.assertLessEqual(rel_angle_deg(b_rot[0], b_rot[-1]), 0.05, "CW_river_boat bị giật góc nghiêng")

    def test_05_wootz_forge_architecture_l_house_292bce_anvil_and_zero_aux_tubes(self):
        required = (
            "CW_chassis_body",
            "CW_stair_left_solid",
            "CW_stair_right_solid",
            "CW_quench_trough",
            "CW_ganges_wave_0",
            "CW_ganges_wave_1",
            "CW_ganges_wave_2",
            "CW_river_boat",
            "CW_river_boat_hull",
            "CW_l_workshop_plinth",
            "CW_armored_gable_roof",
            "CW_roof_standing_ribs",
            "CW_louver_walls",
            "CW_straw_sleeping_bunk",
            "CW_anvil_bronze_pedestal",
            "CW_anvil_292bce",
            "CW_master_hand_hammer",
            "CW_anvil_lead_screw_spinner",
            "CW_hammer_cam_spinner",
            "CW_trip_hammer_arm",
            "CW_anvil_rocker_link",
            "CW_g_forge_flywheel",
            "CW_wootz_furnace_dome",
            "CW_furnace_hearth",
            "CW_crucible_stack_spinner",
            "CW_forge_bellows_top_L",
            "CW_forge_bellows_top_R",
            "CW_bellows_blast_pipes",
            "CW_tamarind_tree",
            "CW_tree_riveted_collars",
            "CW_farm_hoe_0",
            "CW_farm_spade_0",
            "CW_farm_sickle_0",
            "CW_billhook_0",
            "CW_wootz_plow",
            "CW_brass_plaque_blank_0",
            "CW_brass_plaque_blank_1",
            "CW_brass_plaque_blank_2",
            "CW_brass_plaque_blank_3",
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu bộ phận cơ khí bắt buộc: '{req}'")

        # Cấm tuyệt đối cành ống phụ rời lơ lửng trên cây cổ thụ!
        self.assertFalse(
            any("aux_tube" in n.lower() or "aux_bough" in n.lower() for n in self.names),
            "Cấm gắn cành ống phụ giả (aux_tube/aux_bough) vào Cây Me cổ thụ!",
        )

    def test_06_anti_spoil_no_weapons_blank_plaques_materials_and_triangle_budget(self):
        forbidden = (
            "kalyan", "dona", "iron_box", "secret_box", "chest", "meteor", "gold_stone", "hip_bell",
            "talwar", "spear", "sword", "weapon", "text", "glyph", "person", "human", "character",
        )
        for name in self.names:
            low = name.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, f"Vi phạm chống spoil / vũ khí / chữ khắc trên node '{name}'")

        has_fire_emit = False
        for mat in self.gltf.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{mat.get('name')}' thiếu baseColorTexture")
            if mat.get("emissiveTexture") or sum(mat.get("emissiveFactor", [0, 0, 0])) > 0.15:
                has_fire_emit = True
            met = float(pbr.get("metallicFactor", 1.0)) if "metallicRoughnessTexture" not in pbr else 0.80
            if "CW_" in (mat.get("name") or "") and "WootzBlade" not in (mat.get("name") or ""):
                self.assertLessEqual(met, 0.90, f"Vật liệu kim loại '{mat.get('name')}' quá đen (metallic={met})")
        self.assertTrue(has_fire_emit, "Thiếu vật liệu lửa lò Wootz phát sáng ấm trong miệng lò")

        mesh_tris: list[int] = []
        for mesh in self.gltf["meshes"]:
            t = 0
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    t += self.gltf["accessors"][idx]["count"] // 3
            mesh_tris.append(t)
        total = sum(mesh_tris[n["mesh"]] for n in self.nodes if "mesh" in n)
        self.assertGreater(total, 150_000)
        self.assertLessEqual(total, 900_000, f"Vượt ngân sách 900k tam giác: {total}")

    def test_07_qa_sidecar_2manifold_360_canopy_furnace_facing_and_zero_overlaps(self):
        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))

        for solid in (
            "CW_chassis_body",
            "CW_stair_left_solid",
            "CW_stair_right_solid",
            "CW_quench_trough",
            "CW_river_boat_hull",
            "CW_ganges_wave_0",
            "CW_ganges_wave_1",
            "CW_ganges_wave_2",
            "CW_l_workshop_plinth",
            "CW_armored_gable_roof",
            "CW_anvil_bronze_pedestal",
            "CW_anvil_292bce",
            "CW_wootz_furnace_dome",
            "CW_furnace_hearth",
        ):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("open_augers"), [], f"Có trục/tuabin xoay không kín 2-manifold: {qa.get('open_augers')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng va chạm vách/sàn bệ thép: {qa.get('gear_wall_overlaps')}")
        self.assertEqual(qa.get("tree_open_edges", -1), 0, "Cây Me cổ thụ còn cạnh biên hở!")
        self.assertEqual(qa.get("tree_detached_islands", -1), 0, "Cây Me cổ thụ còn nhánh/mảnh rời lơ lửng!")
        self.assertTrue(qa.get("l_house_unified", False), "Nhà xưởng chưa nối liền 1 khối chữ L thống nhất!")
        self.assertGreaterEqual(
            float(qa.get("furnace_mouth_to_anvil_dot", 0.0)),
            0.90,
            f"Cửa lò Wootz chưa quay đúng hướng về phía đe rèn: dot={qa.get('furnace_mouth_to_anvil_dot')}",
        )

        aspect = float(qa.get("canopy_xy_aspect", 0.0))
        self.assertGreaterEqual(aspect, 0.82, f"Tán Cây Me cổ thụ bị dẹt mặt bằng (aspect={aspect:.3f} < 0.82)")
        self.assertLessEqual(aspect, 1.22, f"Tán Cây Me cổ thụ bị dẹt mặt bằng (aspect={aspect:.3f} > 1.22)")
        self.assertGreaterEqual(float(qa.get("canopy_span_x_m", 0.0)), 11.5)
        self.assertGreaterEqual(float(qa.get("canopy_span_y_m", 0.0)), 11.5)

    def test_08_trip_hammer_strikes_flush_on_292bce_anvil_surface(self):
        """Khóa cứng yêu cầu của anh: đầu búa máy CW_trip_hammer_arm phải gõ xuống đúng bề mặt phẳng trên của đe CW_anvil_292bce
        (không hụt ra rìa sau đe, không đâm xuyên qua mặt đe, khoảng chạm khít 1..12 mm ngay tâm bàn đe)."""

        def quat_rot(q, v):
            qx, qy, qz, qw = q
            vx, vy, vz = v
            tx = 2.0 * (qy * vz - qz * vy)
            ty = 2.0 * (qz * vx - qx * vz)
            tz = 2.0 * (qx * vy - qy * vx)
            return (
                vx + qw * tx + (qy * tz - qz * ty),
                vy + qw * ty + (qz * tx - qx * tz),
                vz + qw * tz + (qx * ty - qy * tx),
            )

        def prim_aabb_corners(prim):
            acc = self.gltf["accessors"][prim["attributes"]["POSITION"]]
            mn, mx = acc["min"], acc["max"]
            return [
                (x, y, z)
                for x in (mn[0], mx[0])
                for y in (mn[1], mx[1])
                for z in (mn[2], mx[2])
            ], mn, mx

        def node_static_tf(node_name: str):
            idx = self.names.index(node_name)
            parent_of = {}
            for p_i, nd in enumerate(self.nodes):
                for c_i in nd.get("children", []):
                    parent_of[c_i] = p_i
            chain = []
            cur = idx
            while cur is not None:
                chain.append(cur)
                cur = parent_of.get(cur)
            chain.reverse()

            def apply_tf(pt):
                p = tuple(pt)
                for n_i in reversed(chain):
                    nd = self.nodes[n_i]
                    sc = nd.get("scale", [1.0, 1.0, 1.0])
                    p = (p[0] * sc[0], p[1] * sc[1], p[2] * sc[2])
                    rot = nd.get("rotation", [0.0, 0.0, 0.0, 1.0])
                    p = quat_rot(rot, p)
                    tr = nd.get("translation", [0.0, 0.0, 0.0])
                    p = (p[0] + tr[0], p[1] + tr[1], p[2] + tr[2])
                return p

            return idx, apply_tf

        # glTF dùng Y-up: (X_gltf, Y_gltf, Z_gltf) = (X_blender, Z_blender, -Y_blender)
        anv_idx, anv_tf = node_static_tf("CW_anvil_292bce")
        anv_prims = self.gltf["meshes"][self.nodes[anv_idx]["mesh"]]["primitives"]
        anv_world_pts = []
        top_plate_pts = []
        for prim in anv_prims:
            corners, mn, mx = prim_aabb_corners(prim)
            w_corners = [anv_tf(c) for c in corners]
            anv_world_pts.extend(w_corners)
            if abs(mx[1] - mn[1]) < 0.02:
                top_plate_pts.extend(w_corners)
        anvil_top_y = max(p[1] for p in anv_world_pts)
        if not top_plate_pts:
            top_plate_pts = [p for p in anv_world_pts if p[1] >= anvil_top_y - 0.02]
        anvil_cx = 0.5 * (min(p[0] for p in top_plate_pts) + max(p[0] for p in top_plate_pts))
        anvil_cz = 0.5 * (min(p[2] for p in top_plate_pts) + max(p[2] for p in top_plate_pts))

        hm_idx = self.names.index("CW_trip_hammer_arm")
        hm_node = self.nodes[hm_idx]
        hm_piv = hm_node.get("translation", [0.0, 0.0, 0.0])
        hm_prims = self.gltf["meshes"][hm_node["mesh"]]["primitives"]

        # Gom toàn bộ primitive thuộc cụm đầu búa ở đầu xa chốt trục (cả thân búa sắt rèn lẫn mặt đập thép sáng ở đáy)
        head_corners = []
        for prim in hm_prims:
            corners, mn, mx = prim_aabb_corners(prim)
            cx_l = 0.5 * (mn[0] + mx[0])
            cz_l = 0.5 * (mn[2] + mx[2])
            if max(mx[0] - mn[0], mx[2] - mn[2]) < 0.65 and math.hypot(cx_l, cz_l) > 1.0:
                head_corners.extend(corners)
        self.assertGreaterEqual(len(head_corners), 8, "Không tìm thấy primitive đầu búa trên CW_trip_hammer_arm")

        _, quats = self.track("CW_trip_hammer_arm", "rotation")
        frame_min_ys = []
        strike_frames = []
        for fi, q in enumerate(quats):
            w_pts = []
            for v in head_corners:
                rv = quat_rot(q, v)
                w_pts.append((rv[0] + hm_piv[0], rv[1] + hm_piv[1], rv[2] + hm_piv[2]))
            min_y = min(p[1] for p in w_pts)
            frame_min_ys.append(min_y)
            strike_frames.append((min_y, fi, w_pts))

        global_min_y = min(frame_min_ys)
        global_max_min_y = max(frame_min_ys)

        # 1) Không bao giờ đâm xuyên hoặc hụt xuống dưới cao độ mặt bàn đe (dung sai 1.5 mm cho góc hộp xoay)
        self.assertGreaterEqual(
            global_min_y,
            anvil_top_y - 0.0015,
            f"Đầu búa đâm xuyên/hụt xuống dưới cao độ mặt đe ({global_min_y:.4f} < {anvil_top_y:.4f})",
        )
        # 2) Điểm thấp nhất khi gõ phải chạm sát mặt bàn đe trong khoảng [0..12 mm]
        self.assertLessEqual(
            global_min_y,
            anvil_top_y + 0.012,
            f"Đầu búa khi gõ xuống vẫn treo lơ lửng quá cao trên mặt đe ({global_min_y:.4f} vs {anvil_top_y:.4f})",
        )
        # 3) Khi nhấc búa lên đỉnh hành trình, đáy đầu búa phải nhấc cao >= 0.45 m trên mặt đe
        self.assertGreaterEqual(
            global_max_min_y - anvil_top_y,
            0.45,
            f"Hành trình nhấc búa quá thấp ({global_max_min_y - anvil_top_y:.3f} m)",
        )
        # 4) Tại thời điểm chạm đe (min_y), tâm mặt đáy đầu búa phải rơi đúng vùng giữa bàn đe phẳng (sai lệch ngang <= 0.22 m)
        best_min_y, _, best_pts = min(strike_frames, key=lambda t: t[0])
        sole_pts = sorted(best_pts, key=lambda p: p[1])[:4]
        strike_x = sum(p[0] for p in sole_pts) / len(sole_pts)
        strike_z = sum(p[2] for p in sole_pts) / len(sole_pts)
        horiz_offset = math.hypot(strike_x - anvil_cx, strike_z - anvil_cz)
        self.assertLessEqual(
            horiz_offset,
            0.22,
            f"Đầu búa gõ lệch khỏi tâm bề mặt cái đe {horiz_offset:.3f} m (strike=({strike_x:.3f}, {strike_z:.3f}) vs anvil=({anvil_cx:.3f}, {anvil_cz:.3f}))",
        )


if __name__ == "__main__":
    unittest.main()
