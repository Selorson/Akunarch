r"""Kiểm định file `.glb` & `.qa.json` Bản Cơ Khí Đại Thụ Dầu Rái, Nhà Trong Vách Đá & Suối 7 Phiến Đá Sừng Nam Bộ
(`e2_nambo_wild_cavern` / `singularity-nam-bo-forest`, Chế độ C bám sát 1:1 `concept_house_e2_nambo_wild_cavern_clockwork_hero.jpg`):
- Duy nhất clip `idle` (`8,0s @ 24fps`) hoạt động mượt mà trên toàn bộ 56 bánh răng 6 vùng, 14 mũi khoan vít xoắn đôi thạch nhũ,
  guồng thác cửa hang, 3 luồng lụa thác, 2 xoáy nước, con lắc gầm trái, 3 lớp sóng suối đồng–ngọc và 7 phiến đá sừng cơ cấu cam nhún.
- Khóa khít khớp nối vòng lặp `idle` đầu–cuối (`<= 0,05°` góc quay, `<= 0,5 mm` dịch chuyển — `0` giật).
- Vách hang & 5 đỉnh núi bọc giáp kim khí tán đinh (`CW_armored_karst_cliffs`, `CW_armored_karst_peak_0..4` kín `2-manifold`),
  giữ chuẩn Giếng Trời Xiên `~35°` (`CW_skylight_armor_crags`) + 5 chùm nắng vàng + thềm trú ẩn tự nhiên (`0` nhà gỗ, `0` nhân vật chống spoil L4),
  và toàn bộ 14 mũi khoan/thạch nhũ neo sâu vào vòm trần đặc dày `>= 1,25 m` (`floating_augers == []`, `top_exposed_augers == []`).
- Đại Thụ Dầu Rái bọc giáp đồng tán tròn đầy `360°` (`canopy_xy_aspect ∈ [0,84..1,18]`, `0` cành ống phụ lơ lửng, `0` hở gầm rễ `360°`).
- `BVHTree.overlap == 0` giữa bánh răng và vách/sàn hộp thép, 4 bảng đồng trơn không chữ (L4), đủ `baseColorTexture` PBR (`metallic <= 0,90`),
  `<= 900.000` tam giác, và **bảo toàn tuyệt đối 100% Bản thật (`glb_path`, `preview_render_path` & SHA-256)**!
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

PROJ = Path(r"E:\Akunarch\projects\singularity-nam-bo-forest\clockwork")
PROJ_JSON = PROJ.parent / "project.akun.json"
SPEC = PROJ / "singularity-nam-bo-forest.mechanism.json"
REAL_GLB = PROJ / "singularity-nam-bo-forest.glb"
REAL_CAM = PROJ / "singularity-nam-bo-forest.camera.json"
REAL_PREVIEW = PROJ / "singularity-nam-bo-forest_preview_1080p.png"
EXPECTED_REAL_SHA_PREFIX = "a8253365200d14b0"

GLB_CANDIDATES = (
    PROJ / "_master" / "singularity-nam-bo-forest_mechanism.glb",
    PROJ / "singularity-nam-bo-forest_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("SNBF_MECH_GLB")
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí singularity-nam-bo-forest")
class SingularityNamBoForestMechanismGlbTest(unittest.TestCase):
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
        self.assertTrue(REAL_CAM.is_file(), "Mất file .camera.json của Bản thật!")
        self.assertTrue(REAL_PREVIEW.is_file(), "Mất ảnh preview_1080p của Bản thật!")
        manifest = json.loads(PROJ_JSON.read_text(encoding="utf-8"))
        cw = manifest.get("clockwork", {})
        self.assertEqual(Path(cw.get("glb_path", "")), REAL_GLB, "clockwork.glb_path của Bản thật bị ghi đè!")
        self.assertEqual(Path(cw.get("preview_render_path", "")), REAL_PREVIEW, "preview_render_path của Bản thật bị ghi đè!")
        real_sha = hashlib.sha256(REAL_GLB.read_bytes()).hexdigest().lower()
        self.assertTrue(
            real_sha.startswith(EXPECTED_REAL_SHA_PREFIX),
            f"SHA-256 Bản thật bị thay đổi! Hiện tại={real_sha[:16]} != {EXPECTED_REAL_SHA_PREFIX}",
        )

    def test_02_idle_clip_present_and_even_duration(self):
        self.assertEqual(self.anim_names, ["idle"])
        first_gear = f"CW_{self.spec['gears'][0]['id']}"
        t0, _ = self.track(first_gear, "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_03_all_gears_and_ceiling_augers_rotate_seamlessly(self):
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
            self.assertGreater(max_ang, 25.0, f"{nm}: mũi khoan/trục xoay đứng im ({max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: giật điểm nối idle {seam_deg:.4f}° > 0.05°")

    def test_04_pendulum_stream_waves_and_7_cam_horn_stones_animate_seamlessly(self):
        _, p_quats = self.track("CW_pendulum", "rotation")
        amp_p = max(rel_angle_deg(p_quats[0], q) for q in p_quats)
        self.assertGreater(amp_p, 5.5, f"CW_pendulum biên độ quá nhỏ ({amp_p:.2f}°)")
        self.assertLessEqual(rel_angle_deg(p_quats[0], p_quats[-1]), 0.05, "CW_pendulum bị giật đầu-cuối")

        for wi in range(3):
            nm = f"CW_stream_wave_{wi}"
            _, w_pos = self.track(nm, "translation")
            seam_mm = math.dist(w_pos[0], w_pos[-1]) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"{nm}: lệch điểm nối {seam_mm:.3f} mm")
            span = max(math.dist(w_pos[0], p) for p in w_pos)
            self.assertGreaterEqual(span, 0.06, f"{nm}: sóng đồng–ngọc chuyển động quá yếu ({span:.3f} m)")

        stone_meshes = set()
        stone_z_gltf = []
        for si in range(7):
            nm = f"CW_horn_stone_{si}"
            _, s_pos = self.track(nm, "translation")
            seam_mm = math.dist(s_pos[0], s_pos[-1]) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"{nm}: bị giật dịch chuyển cam ({seam_mm:.3f} mm)")
            span_y = max(p[1] for p in s_pos) - min(p[1] for p in s_pos)
            self.assertGreaterEqual(span_y, 0.06, f"{nm}: biên độ cam nhún quá yếu ({span_y:.3f} m)")
            _, s_rot = self.track(nm, "rotation")
            self.assertLessEqual(rel_angle_deg(s_rot[0], s_rot[-1]), 0.05, f"{nm}: bị giật góc nghiêng cam")
            stone_z_gltf.append(float(s_pos[0][2]))
            nd = self.nodes[self.names.index(nm)]
            if "mesh" in nd:
                stone_meshes.add(nd["mesh"])
        self.assertEqual(len(stone_meshes), 7, "7 phiến đá sừng cơ khí phải có 7 lưới độc bản khác nhau!")
        self.assertLessEqual(stone_z_gltf[0], 1.50, "Phiến đá #0 phải nằm ngay trước thác cửa hang (khớp Bản thật)")
        self.assertGreaterEqual(stone_z_gltf[-1], 13.50, "Phiến đá #6 phải vươn ra vũng suối tiền cảnh (khớp Bản thật)")
        for z0, z1 in zip(stone_z_gltf[:-1], stone_z_gltf[1:]):
            self.assertLess(z0, z1, "7 phiến đá phải xếp tuần tự từ cửa hang đi ra tiền cảnh giống Bản thật")
        self.assertIn("CW_matte_horn_metal", self.mat_names, "7 phiến đá phải dùng vật liệu kim loại phun cát nhám CW_matte_horn_metal")
        self.assertIn("CW_seam_iron", self.mat_names, "Núi & vách giáp phải có gờ đường ghép thép sẫm CW_seam_iron")
        self.assertIn("CW_rivet_bronze", self.mat_names, "Núi & vách giáp phải có hàng đinh tán 3D CW_rivet_bronze")

    def test_05_armored_cavern_dau_rai_360_and_horological_components_present(self):
        for dropped in ("SNBF_soil_cutaway", "SNBF_soil_block", "SNBF_stalactites", "CW_aux_tubes", "CW_tree_aux_boughs"):
            self.assertNotIn(dropped, self.names, f"Còn phần tử cấm '{dropped}' trong Bản cơ khí")
        self.assertFalse(any("aux_bough" in n.lower() or "aux_tube" in n.lower() for n in self.names))

        required = (
            "CW_chassis_body",
            "CW_chassis_frames_and_rivets",
            "CW_copper_hydraulic_pipes",
            "CW_lagoon_tray_and_glass",
            "CW_stream_wave_0",
            "CW_stream_wave_1",
            "CW_stream_wave_2",
            "CW_waterfall_silk_0",
            "CW_waterfall_silk_1",
            "CW_waterfall_silk_2",
            "CW_plunge_vortex_L",
            "CW_plunge_vortex_R",
            "CW_armored_karst_cliffs",
            "CW_armored_cliff_plates",
            "CW_skylight_armor_crags",
            "CW_cave_brass_floor",
            "CW_cave_shelter_ledge",
            "CW_cave_sunbeams",
            "CW_cave_pillars_and_arches",
            "CW_armored_karst_peak_0",
            "CW_armored_karst_peak_4",
            "CW_dau_rai_armored_trunk",
            "CW_dau_rai_canopy_360",
            "CW_taro_clumps",
            "CW_fern_clumps",
            "CW_orchid_clusters",
            "CW_cliff_canopy_trees",
            "CW_brass_plaque_blank_0",
            "CW_brass_plaque_blank_1",
            "CW_brass_plaque_blank_2",
            "CW_brass_plaque_blank_3",
        ) + tuple(f"CW_horn_stone_{i}" for i in range(7)) + tuple(f"CW_ceiling_auger_{i}" for i in range(14))

        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục cơ khí bắt buộc của E2: {req}")

    def test_06_anti_spoil_blank_plaques_pbr_materials_and_triangle_budget(self):
        forbidden = (
            "hokabe", "pha", "fox", "cao_me", "ong_chi",
            "meteor", "thien_thach", "house", "cabin", "hut", "cottage",
            "text", "glyph", "person", "human", "character",
        )
        for name in self.names:
            low = name.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, f"Vi phạm chống spoil / không chữ / không dựng nhà L4 trên node '{name}'")

        for mat in self.gltf.get("materials", []):
            mn = mat.get("name") or ""
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{mn}' thiếu baseColorTexture")
            met = float(pbr.get("metallicFactor", 1.0)) if "metallicRoughnessTexture" not in pbr else 0.80
            if mn.startswith("CW_"):
                self.assertLessEqual(met, 0.90, f"Vật liệu kim loại '{mn}' quá đen (metallic={met})")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(float(ext["emissiveStrength"]), 0.5001, f"Vật liệu '{mn}' vượt trần emission 0.5")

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

    def test_07_qa_sidecar_2manifold_skylight_augers_360_canopy_and_zero_overlaps(self):
        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))

        for solid in (
            "CW_chassis_body",
            "CW_lagoon_tray_and_glass",
            "CW_armored_karst_cliffs",
            "CW_skylight_armor_crags",
            "CW_cave_brass_floor",
            "CW_cave_shelter_ledge",
            "CW_stream_wave_0",
            "CW_stream_wave_1",
            "CW_stream_wave_2",
            "CW_dau_rai_armored_trunk",
            "CW_armored_karst_peak_0",
            "CW_armored_karst_peak_1",
            "CW_armored_karst_peak_2",
            "CW_armored_karst_peak_3",
            "CW_armored_karst_peak_4",
        ) + tuple(f"CW_horn_stone_{i}" for i in range(7)):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê 2-manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("open_augers"), [], f"Có mũi khoan/trục xoay không kín 2-manifold: {qa.get('open_augers')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng va chạm vách/sàn hộp thép: {qa.get('gear_wall_overlaps')}")
        self.assertEqual(qa.get("floating_augers"), [], f"Có mũi khoan thạch nhũ lơ lửng không neo vào trần hang: {qa.get('floating_augers')}")
        self.assertEqual(qa.get("top_exposed_augers"), [], f"Có mũi khoan thạch nhũ thò lộ chân trên mái vòm: {qa.get('top_exposed_augers')}")

        tilt = float(qa.get("skylight_tilt_deg", 0.0))
        self.assertTrue(25.0 <= tilt <= 48.0, f"Giếng trời xiên sai góc chuẩn (~35°): {tilt}")

        self.assertEqual(qa.get("tree_detached_islands", -1), 0, "Thân/cành Đại thụ Dầu Rái còn mảnh rời lơ lửng")
        self.assertLessEqual(float(qa.get("max_root_ground_gap_m", 9.9)), 0.0, "Chân rễ Đại thụ còn hở gầm!")
        aspect = float(qa.get("canopy_xy_aspect", 0.0))
        self.assertGreaterEqual(aspect, 0.84, f"Tán Đại thụ Dầu Rái bị dẹt mặt bằng (aspect={aspect:.3f} < 0.84)")
        self.assertLessEqual(aspect, 1.18, f"Tán Đại thụ Dầu Rái bị dẹt mặt bằng (aspect={aspect:.3f} > 1.18)")
        self.assertGreaterEqual(float(qa.get("canopy_span_x_m", 0.0)), 14.5)
        self.assertGreaterEqual(float(qa.get("canopy_span_y_m", 0.0)), 14.5)

        hqa = qa.get("horn_stones_qa", {})
        self.assertLessEqual(float(hqa.get("max_hook_rise_m", 9.9)), 0.06, "Phiến đá trên suối không được có móc cong vểnh lên!")
        self.assertGreaterEqual(float(hqa.get("matte_roughness_base", 0.0)), 0.60, "7 phiến đá phải dùng vật liệu kim loại nhám (roughness >= 0.60)")
        self.assertEqual(len(set(hqa.get("shape_kinds", []))), 7, "7 phiến đá phải đủ 7 hình thái mặt bằng độc bản từ Bản thật")


if __name__ == "__main__":
    unittest.main()
