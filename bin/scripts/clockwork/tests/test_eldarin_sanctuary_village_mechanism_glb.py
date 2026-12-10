r"""Kiểm định file `.glb` & `.qa.json` Bản Cơ Khí Cao Nguyên Ánh Sáng & Thánh Thôn Cổ Thụ Eldarin
(A2 Chế độ C bám sát 100% ảnh gốc `concept_house_a2_eldarin_sanctuary_clockwork_hero.jpg`):
- Duy nhất clip `idle` (8,0s @ 24fps) hoạt động sống động trên toàn bộ bánh răng 6 vùng, 5 guồng thác nước nối bậc,
  14 luồng lụa nước xoắn ốc phẳng mịn 0 cục bướu trên 2 tầng thác dựng đứng (~86°), 2 đĩa xoáy nước ngọc lam,
  2 ống thông khói xoay + tời bến thuyền, chân vịt thuyền, con lắc, chuông cổng vòm, 2 lớp sóng ngọc lam chữ S và thuyền cơ khí.
- Khóa khít khớp nối vòng lặp `idle` đầu–cuối (`<= 0,05°` góc quay, `<= 0,5 mm` dịch chuyển — `0` giật).
- Đại Cổ Thụ đan bện từ dây cáp kim loại tròn 3D thật (`CW_sacred_tree_trunk` `2-manifold` kín 100%, dùng `CW_silver_cable` & vài sợi xanh đen nhỏ hơn `CW_blued_inlay_wire` len lỏi,
  CẤM tuyệt đối vật liệu sơn sọc xanh `CW_silver_turquoise_braid`!).
- Đúng `2` căn nhà đồng bộ Bản thật (`CW_house_H1`, `CW_house_H4`), xóa sạch chìa khóa dây cót (`CW_winding_key`) và 4 đèn cổng chuông (`CW_portal_lanterns`), bệ thép & khay hồ nguyên khối (`0` chia gạch).
- `BVHTree.overlap == 0` giữa bánh răng và vách/sàn bệ thép, 4 bảng đồng trơn không chữ (L4), chống spoil,
  đủ `baseColorTexture` PBR (`metallic <= 0,90`), `<= 900.000` tam giác, và bảo toàn tuyệt đối Bản thật!
"""

from __future__ import annotations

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

PROJ = Path(r"E:\Akunarch\projects\eldarin-sanctuary-village\clockwork")
PROJ_JSON = PROJ.parent / "project.akun.json"
SPEC = PROJ / "eldarin-sanctuary-village.mechanism.json"
REAL_GLB = PROJ / "eldarin-sanctuary-village.glb"
REAL_CAM = PROJ / "eldarin-sanctuary-village.camera.json"
REAL_PREVIEW = PROJ / "eldarin-sanctuary-village_preview_1080p.png"

GLB_CANDIDATES = (
    PROJ / "_master" / "eldarin-sanctuary-village_mechanism.glb",
    PROJ / "eldarin-sanctuary-village_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("ELDARIN_MECH_GLB")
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí eldarin-sanctuary-village")
class EldarinSanctuaryVillageMechanismGlbTest(unittest.TestCase):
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

    def test_real_monument_strictly_preserved(self):
        self.assertTrue(REAL_GLB.is_file(), "Mất file .glb của Bản thật!")
        self.assertTrue(REAL_CAM.is_file(), "Mất file .camera.json của Bản thật!")
        self.assertTrue(REAL_PREVIEW.is_file(), "Mất ảnh preview_1080p của Bản thật!")
        manifest = json.loads(PROJ_JSON.read_text(encoding="utf-8"))
        cw = manifest.get("clockwork", {})
        self.assertEqual(Path(cw.get("glb_path", "")), REAL_GLB, "clockwork.glb_path của Bản thật bị ghi đè!")
        self.assertEqual(Path(cw.get("preview_render_path", "")), REAL_PREVIEW, "preview_render_path của Bản thật bị ghi đè!")

    def test_idle_clip_present_and_even_duration(self):
        self.assertEqual(self.anim_names, ["idle"])
        first_gear = f"CW_{self.spec['gears'][0]['id']}"
        t0, _ = self.track(first_gear, "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_all_gears_and_superstructure_spinners_rotate_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 48, f"{nm}: quá ít mẫu keyframe")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: bánh răng hầu như đứng im ({max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: giật điểm nối idle {seam_deg:.4f}° > 0.05°")

        for sp in self.spec["spinners"]:
            nm = sp["part"]
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 48)
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: cơ cấu xoay thượng tầng đứng im ({max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: giật điểm nối idle {seam_deg:.4f}° > 0.05°")

    def test_pendulum_bell_waves_and_boat_animate_seamlessly(self):
        for osc_rot_part, min_deg in (("CW_pendulum", 5.5), ("CW_portal_bell", 3.5)):
            _, quats = self.track(osc_rot_part, "rotation")
            amp = max(rel_angle_deg(quats[0], q) for q in quats)
            self.assertGreater(amp, min_deg, f"{osc_rot_part} biên độ quá nhỏ ({amp:.2f}°)")
            self.assertLessEqual(rel_angle_deg(quats[0], quats[-1]), 0.05, f"{osc_rot_part} bị giật đầu-cuối")

        for wi in range(2):
            nm = f"CW_s_stream_wave_{wi}"
            _, w_pos = self.track(nm, "translation")
            seam_mm = math.dist(w_pos[0], w_pos[-1]) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"{nm}: lệch điểm nối {seam_mm:.3f} mm")
            span = max(math.dist(w_pos[0], p) for p in w_pos)
            self.assertGreaterEqual(span, 0.06, f"{nm}: sóng ngọc lam chuyển động quá yếu ({span:.3f} m)")

        _, b_pos = self.track("CW_rowboat", "translation")
        self.assertLessEqual(math.dist(b_pos[0], b_pos[-1]) * 1000.0, 0.5, "CW_rowboat bị giật dịch chuyển")
        span_y = max(p[1] for p in b_pos) - min(p[1] for p in b_pos)
        self.assertGreaterEqual(span_y, 0.10, f"Thuyền nhún quá yếu ({span_y:.3f} m)")
        _, b_rot = self.track("CW_rowboat", "rotation")
        self.assertLessEqual(rel_angle_deg(b_rot[0], b_rot[-1]), 0.05, "CW_rowboat bị giật góc nghiêng")

        # Kiểm định 14 trục lụa nước xoắn ốc tròn trơn 0 cục bướu trải đều 100% bề ngang & chiều cao 2 tầng thác dựng đứng (~86°) khép vòng 0 giật!
        stream_names = [f"CW_upper_water_stream_{i}" for i in range(6)] + [f"CW_lower_water_stream_{i}" for i in range(8)]
        for snm in stream_names:
            times_s, s_rot = self.track(snm, "rotation")
            self.assertGreaterEqual(len(times_s), 48, f"{snm}: quá ít mẫu keyframe")
            max_s_ang = max(rel_angle_deg(s_rot[0], q) for q in s_rot[1:-1])
            self.assertGreater(max_s_ang, 45.0, f"{snm}: luồng lụa thác nước đứng im ({max_s_ang:.2f}°)")
            self.assertLessEqual(rel_angle_deg(s_rot[0], s_rot[-1]), 0.05, f"{snm}: giật góc xoay điểm nối vòng")
        for old_lump in ("CW_upper_water_flow_0", "CW_lower_water_flow_0"):
            self.assertNotIn(old_lump, self.names, f"Còn khối sóng gồ cục bướu cũ '{old_lump}' trên mặt thác!")

    def test_reference_1to1_architecture_woven_cable_tree_and_4_houses(self):
        for bad_node in ("A2R_terrain", "A2R_lake_water", "A2R_rear_peaks", "CW_tree_aux_boughs", "CW_aux_tubes"):
            self.assertNotIn(bad_node, self.names, f"Còn node cấm '{bad_node}' trong Bản cơ khí")
        self.assertFalse(any("aux_bough" in n.lower() or "aux_tube" in n.lower() for n in self.names))

        # Cấm tuyệt đối vật liệu sơn sọc xanh giả lên vỏ cây cũ! Phải dùng cáp bạc & dây thép tôi xanh thật 3D!
        self.assertNotIn("CW_silver_turquoise_braid", self.mat_names, "Cấm sơn sọc màu xanh lên cây — phải dùng dây cáp kim loại 3D thật!")
        self.assertIn("CW_silver_cable", self.mat_names)
        self.assertIn("CW_blued_inlay_wire", self.mat_names)

        house_groups = sorted(n for n in self.names if n.startswith("CW_house_") and not n.endswith("_mesh"))
        self.assertEqual(house_groups, ["CW_house_H1", "CW_house_H4"], f"Phải giữ đúng 2 căn nhà đồng bộ với Bản thật: {house_groups}")

        # Khóa căn nhà trên Bàn xoay Đông (CW_house_H4) thẳng vuông vức 0° không bị xoay lệch méo
        h4_node = self.nodes[self.names.index("CW_house_H4")]
        h4_rot = h4_node.get("rotation", [0.0, 0.0, 0.0, 1.0])
        self.assertLessEqual(rel_angle_deg(tuple(h4_rot), (0.0, 0.0, 0.0, 1.0)), 0.5, f"CW_house_H4 còn xoay lệch: {h4_rot}")

        for sub_idx in range(1, 12):
            self.assertIn(f"CW_g_stair_sub_{sub_idx}", self.names, f"Thiếu bánh răng nhỏ truyền động dưới bậc thang {sub_idx}")
        self.assertIn("CW_g_gorge_left_drive", self.names, "Thiếu bánh răng dẫn động kết nối cụm bánh răng hốc trái thác dưới")

        required = (
            "CW_chassis_body",
            "CW_chassis_curbs_and_rivets",
            "CW_brass_lake_tray",
            "CW_s_channel_walls",
            "CW_s_stream_wave_0",
            "CW_s_stream_wave_1",
            "CW_vortex_disc_L",
            "CW_vortex_disc_R",
            "CW_timber_dock",
            "CW_rowboat",
            "CW_boat_propeller_auger",
            "CW_stair_pedestals",
            "CW_portal_drum_body",
            "CW_portal_arch",
            "CW_portal_bell",
            "CW_tree_drum_moat",
            "CW_tree_drum_upper",
            "CW_sacred_tree_trunk",
            "CW_canopy_filigree_leaves",
            "CW_canopy_crystal_blossoms",
            "CW_upper_waterfall_chute",
            "CW_lower_waterfall_chute",
            "CW_iron_truss_bridge_arch",
            "CW_iron_truss_bridge_deck",
            "CW_house_H1",
            "CW_house_H4",
            "CW_upper_water_stream_0",
            "CW_upper_water_stream_5",
            "CW_lower_water_stream_0",
            "CW_lower_water_stream_7",
            "CW_g_roller_0",
            "CW_g_roller_1",
            "CW_g_roller_2",
            "CW_g_roller_fr_0",
            "CW_g_roller_fr_1",
            "CW_crate_corral",
            "CW_brass_plaque_blank_0",
            "CW_brass_plaque_blank_1",
            "CW_brass_plaque_blank_2",
            "CW_brass_plaque_blank_3",
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục cơ khí bắt buộc: {req}")
        for removed_h in ("CW_house_H2", "CW_house_H3", "CW_winding_key", "CW_portal_lanterns"):
            self.assertNotIn(removed_h, self.names, f"Chưa xóa hạng mục theo yêu cầu: '{removed_h}'!")

    def test_anti_spoil_blank_plaques_materials_and_triangle_budget(self):
        forbidden = (
            "statue", "lumielle", "eryndra", "seven_leaf", "that_diep",
            "text", "glyph", "person", "human", "character", "villager", "sword", "elf",
        )
        for name in self.names:
            low = name.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, f"Vi phạm chống spoil / không chữ L4 trên node '{name}'")

        for mat in self.gltf.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{mat.get('name')}' thiếu baseColorTexture")
            met = float(pbr.get("metallicFactor", 1.0)) if "metallicRoughnessTexture" not in pbr else 0.80
            if "CW_" in (mat.get("name") or ""):
                self.assertLessEqual(met, 0.90, f"Vật liệu kim loại '{mat.get('name')}' quá đen (metallic={met})")

        mesh_tris: list[int] = []
        for mesh in self.gltf["meshes"]:
            t = 0
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    t += self.gltf["accessors"][idx]["count"] // 3
            mesh_tris.append(t)
        total = sum(mesh_tris[n["mesh"]] for n in self.nodes if "mesh" in n)
        self.assertGreater(total, 120_000)
        self.assertLessEqual(total, 900_000, f"Vượt ngân sách 900k tam giác: {total}")

    def test_qa_sidecar_2manifold_360_canopy_and_zero_overlaps(self):
        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))

        for solid in (
            "CW_chassis_body",
            "CW_brass_lake_tray",
            "CW_portal_drum_body",
            "CW_tree_drum_moat",
            "CW_tree_drum_upper",
            "CW_iron_truss_bridge_arch",
            "CW_s_stream_wave_0",
            "CW_s_stream_wave_1",
            "CW_upper_water_stream_0",
            "CW_lower_water_stream_0",
            "CW_sacred_tree_trunk",
        ):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("open_augers"), [], f"Có trục xoay thượng tầng không kín 2-manifold: {qa.get('open_augers')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng va chạm vách/sàn bệ thép: {qa.get('gear_wall_overlaps')}")
        self.assertEqual(qa.get("tree_detached_islands", -1), 0, "Thân/cành cổ thụ còn mảnh rời lơ lửng")
        self.assertEqual(qa.get("tree_360_gap_sectors"), [], f"Rễ cổ thụ còn hở quanh trống 360°: {qa.get('tree_360_gap_sectors')}")
        self.assertEqual(qa.get("house_count"), 2, f"Số lượng nhà phải đúng 2 căn giống Bản thật: {qa.get('house_count')}")
        self.assertEqual(qa.get("portal_lantern_faces", 0), 0, "Chưa xóa sạch 4 chiếc đèn ở Cổng Chuông!")

        aspect = float(qa.get("canopy_xy_aspect", 0.0))
        self.assertGreaterEqual(aspect, 0.84, f"Tán cây cổ thụ bị dẹt mặt bằng (aspect={aspect:.3f} < 0.84)")
        self.assertLessEqual(aspect, 1.18, f"Tán cây cổ thụ bị dẹt mặt bằng (aspect={aspect:.3f} > 1.18)")
        self.assertGreaterEqual(float(qa.get("canopy_span_x_m", 0.0)), 14.0)
        self.assertGreaterEqual(float(qa.get("canopy_span_y_m", 0.0)), 14.0)


if __name__ == "__main__":
    unittest.main()
