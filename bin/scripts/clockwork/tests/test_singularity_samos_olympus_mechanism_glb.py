r"""Kiểm định trực tiếp file `.glb` & `.qa.json` Bản Cơ Khí Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus
(E5 Chế độ C — `singularity-samos-olympus`):
- Có đúng clip `idle` chu kỳ chẵn (`8,0 s @ 24 fps`), toàn bộ bánh răng 5 vùng + 2 vành bánh răng thiên văn chân Vòm Vàng Olympus
  + 8 trụ cột trục vít Đại Điện + 2 chóp cơ khí mũi khoan (Olympus & Rotunda) + 7 trục vít me nâng núi/gầm máy + đĩa Sao Mặt Trời Pythagoras
  + 6 dải sóng đồng Samos + thuyền chiến đồng Trireme & 2 hàng mái chèo + con lắc đều chuyển động mượt.
- Khóa khít khớp nối vòng lặp `idle` đầu–cuối (`<= 0,05°` cho góc quay, `<= 0,5 mm` cho dịch chuyển — `0` giật).
- Vành bánh răng thiên văn chân Vòm Vàng, vành Rotunda & vành Trống Cổ Thụ nhô lộ sáng rõ ngoài bóng gờ mái (`protrusion_m >= 0,26 m`).
- Cổ thụ hoa tím dây bạc tròn đầy `360°` nhìn từ đỉnh xuống (`canopy_xy_aspect >= 0,88`, `tree_base_offset == 0,0`, `0` ống cành phụ giả).
- Mọi khối đặc hộp bệ thép, bể biển kính & khung đồng, sóng đồng, núi thép bạc đa diện, thân thuyền đồng, bánh răng, cột trục vít,
  vít me & chóp mũi khoan kín `2-manifold` (`open_edges == 0, non_manifold_edges == 0`), `gear_wall_overlaps == []`, `blocked_stair_mouths == []`.
- Vật liệu PBR đủ `baseColorTexture` (`metallic <= 0,90`), `<= 900.000` tam giác, `0` spoil, và khóa bảo toàn tuyệt đối SHA-256 của Bản thật!
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _p in (str(HERE.parent), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from test_mechanism_glb import accessor, read_glb  # noqa: E402

PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-samos-olympus")
PROJ = PROJ_DIR / "clockwork"
PROJ_JSON = PROJ_DIR / "project.akun.json"
SPEC = PROJ / "singularity-samos-olympus.mechanism.json"
REAL_GLB = PROJ / "singularity-samos-olympus.glb"
REAL_PREV = PROJ / "singularity-samos-olympus_preview_1080p.png"
REAL_GLB_LOCKED_SHA256 = "7c6bfb0e2f034fb4a69ac773d874cef9a9a7f123bdd56245219ff4eeec63cf3d"
REAL_PREV_LOCKED_SHA256 = "d46493f51de54611280c7cfe303db47a6964711120f6e2f4b8389bcf83781447"

GLB_CANDIDATES = (
    PROJ / "_master" / "singularity-samos-olympus_mechanism.glb",
    PROJ / "singularity-samos-olympus_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("SAMOS_OLYMPUS_MECH_GLB")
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


def signed_angle_about_gltf_y_deg(q0, q1) -> float:
    x, y, z, w = qmul(q1, (-q0[0], -q0[1], -q0[2], q0[3]))
    if w < 0:
        x, y, z, w = -x, -y, -z, -w
    ang = math.degrees(2.0 * math.atan2(math.sqrt(x * x + y * y + z * z), w))
    return ang if y >= 0 else -ang


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí singularity-samos-olympus")
class SingularitySamosOlympusMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.gltf, cls.bin = read_glb(cls.glb_path)
        cls.spec = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.nodes = cls.gltf["nodes"]
        cls.names = [n.get("name") or "" for n in cls.nodes]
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

    def test_01_idle_clip_present_and_even_duration(self):
        self.assertEqual(self.anim_names, ["idle"])
        t0, _ = self.track("CW_g_dome_astro_lower", "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_02_all_gears_and_olympus_astronomical_rings_animate_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 40, f"{nm}: quá ít mẫu keyframe trong idle")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: bánh răng hầu như đứng yên (max_ang={max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị lệch {seam_deg:.4f}° > 0,05°")

        # Hai vành bánh răng thiên văn quanh chân Vòm Vàng Đại Điện Olympus phải quay ngược chiều nhau thật trên glTF
        _, q_lo = self.track("CW_g_dome_astro_lower", "rotation")
        _, q_hi = self.track("CW_g_dome_astro_upper", "rotation")
        k8 = max(1, len(q_lo) // 8)
        a_lo = signed_angle_about_gltf_y_deg(q_lo[0], q_lo[k8])
        a_hi = signed_angle_about_gltf_y_deg(q_hi[0], q_hi[k8])
        self.assertGreater(abs(a_lo), 15.0)
        self.assertGreater(abs(a_hi), 15.0)
        self.assertLess(a_lo * a_hi, 0.0, "Hai vành bánh răng thiên văn chân Vòm Vàng Olympus phải xoay ngược chiều nhau!")

    def test_03_screw_columns_mountain_lift_screws_finials_and_pythagoras_sunburst(self):
        for cs in self.spec["screw_columns"]:
            cnm = cs["id"]
            _, cquats = self.track(cnm, "rotation")
            self.assertGreater(max(rel_angle_deg(cquats[0], q) for q in cquats[1:-1]), 25.0, f"Trụ cột trục vít {cnm} không xoay")
            self.assertLessEqual(rel_angle_deg(cquats[0], cquats[-1]), 0.05, f"Trụ cột trục vít {cnm} giật ở điểm nối idle")

        for sc in self.spec["lead_screws"]:
            snm = sc["id"]
            _, squats = self.track(snm, "rotation")
            self.assertGreater(max(rel_angle_deg(squats[0], q) for q in squats[1:-1]), 25.0, f"Trục vít nâng núi/gầm máy {snm} không xoay")
            self.assertLessEqual(rel_angle_deg(squats[0], squats[-1]), 0.05, f"Trục vít {snm} giật ở điểm nối idle")

        for fn in self.spec["finial_augers"]:
            fnm = fn["id"]
            _, fquats = self.track(fnm, "rotation")
            self.assertGreater(max(rel_angle_deg(fquats[0], q) for q in fquats[1:-1]), 25.0, f"Chóp cơ khí {fnm} không xoay")
            self.assertLessEqual(rel_angle_deg(fquats[0], fquats[-1]), 0.05, f"Chóp cơ khí {fnm} giật ở điểm nối idle")

        # Chóp cơ khí đỉnh Vòm Vàng Olympus xoay ngược chiều với vành bánh răng thiên văn trên
        _, q_ring = self.track("CW_g_dome_astro_upper", "rotation")
        _, q_fin = self.track("CW_olympus_dome_finial_auger", "rotation")
        k8 = max(1, len(q_ring) // 8)
        self.assertLess(
            signed_angle_about_gltf_y_deg(q_ring[0], q_ring[k8]) * signed_angle_about_gltf_y_deg(q_fin[0], q_fin[k8]),
            0.0,
            "Chóp cơ khí Vòm Vàng Olympus không xoay ngược chiều với vành thiên văn trên!",
        )

        # Đĩa Sao Mặt Trời 16 tia Học viện Pythagoras quay ngược chiều với vành độ thiên văn
        _, q_sun = self.track("CW_pythagoras_sunburst_rotor", "rotation")
        _, q_pzr = self.track("CW_g_pythagoras_plaza_ring", "rotation")
        self.assertLess(
            signed_angle_about_gltf_y_deg(q_sun[0], q_sun[k8]) * signed_angle_about_gltf_y_deg(q_pzr[0], q_pzr[k8]),
            0.0,
            "Đĩa Sao Mặt Trời Pythagoras và vành bánh răng sân không quay ngược chiều!",
        )
        self.assertLessEqual(rel_angle_deg(q_sun[0], q_sun[-1]), 0.05)

    def test_04_samos_bronze_waves_trireme_rowing_and_pendulum_seamless(self):
        for wcfg in self.spec["bronze_waves"]:
            wnm = wcfg["id"]
            _, wpos = self.track(wnm, "translation")
            disp = max(math.dist(wpos[0], p) for p in wpos[1:-1])
            self.assertGreater(disp, 0.22, f"Dải sóng đồng Samos {wnm} biên độ quá nhỏ ({disp:.3f} m)")
            seam_mm = math.dist(wpos[0], wpos[-1]) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"Dải sóng đồng {wnm} giật ở điểm nối idle ({seam_mm:.3f} mm)")

        _, tpos = self.track("CW_samos_trireme_mover", "translation")
        _, trot = self.track("CW_samos_trireme_mover", "rotation")
        self.assertGreater(max(math.dist(tpos[0], p) for p in tpos[1:-1]), 0.14, "Thuyền đồng Trireme không dập dềnh trên sóng")
        self.assertGreater(max(rel_angle_deg(trot[0], q) for q in trot[1:-1]), 1.2, "Thuyền đồng Trireme không nghiêng cưỡi sóng")
        self.assertLessEqual(math.dist(tpos[0], tpos[-1]) * 1000.0, 0.5)
        self.assertLessEqual(rel_angle_deg(trot[0], trot[-1]), 0.05)

        for oar_nm in ("CW_trireme_oars_port", "CW_trireme_oars_starboard"):
            _, oquats = self.track(oar_nm, "rotation")
            self.assertGreater(max(rel_angle_deg(oquats[0], q) for q in oquats[1:-1]), 10.0, f"Mái chèo {oar_nm} không quạt nước")
            self.assertLessEqual(rel_angle_deg(oquats[0], oquats[-1]), 0.05, f"Mái chèo {oar_nm} giật ở điểm nối idle")

        _, pquats = self.track("CW_pendulum", "rotation")
        self.assertGreater(max(rel_angle_deg(pquats[0], q) for q in pquats[1:-1]), 6.0)
        self.assertLessEqual(rel_angle_deg(pquats[0], pquats[-1]), 0.05)

    def test_05_complete_horological_architecture_and_zero_marble_clutter(self):
        for old_static in ("E5R_sea_water", "E5R_mountain", "SM_hex_marble_rim", "SM_pentelic_cliff_massif"):
            self.assertNotIn(old_static, self.names, f"Còn sót khối đá/nước tĩnh '{old_static}' trong Bản cơ khí")

        required = (
            "CW_chassis_body",
            "CW_blank_plaques",
            "CW_samos_sea_frame",
            "CW_samos_sea_glass",
            "CW_scissor_linkage",
            "CW_olympus_metal_massif",
            "CW_exedra_plaza",
            "CW_exedra_colonnade",
            "CW_pythagoras_sunburst_rotor",
            "CW_fountain_basin",
            "CW_statue_fountain",
            "CW_rotunda_body",
            "CW_rotunda_silver_dome",
            "CW_stair_central",
            "CW_stair_left",
            "CW_stair_right",
            "CW_stair_tree_side",
            "CW_balustrades",
            "CW_statue_S1",
            "CW_statue_S2",
            "CW_tree_meander_drum",
            "CW_samos_sacred_tree",
            "CW_pantheon_podium",
            "CW_pantheon_fluted_columns",
            "CW_pantheon_cella",
            "CW_pantheon_entablature",
            "CW_pantheon_roof",
            "CW_pantheon_drum",
            "CW_pantheon_golden_dome",
            "CW_olympus_dome_finial_auger",
            "CW_trireme_hull",
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục cơ khí bắt buộc: {req}")

        # Không có ống cành phụ giả lơ lửng và KHÔNG đặt tượng trong tiền sảnh Đại Điện (đồng bộ 1:1 Bản thật theo yêu cầu anh)
        self.assertFalse(any("aux_tube" in n.lower() for n in self.names), "Cấm gắn ống cành phụ giả (aux_tube) lên cây!")
        self.assertNotIn("CW_statue_pronaos", self.names, "Đã xóa tượng CW_statue_pronaos trong tiền sảnh Đại Điện để đồng bộ Bản thật!")

    def test_06_qa_sidecar_2manifold_360_tree_and_zero_overlaps(self):
        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))

        for solid in (
            "CW_chassis_body",
            "CW_samos_sea_frame",
            "CW_samos_sea_glass",
            "CW_olympus_metal_massif",
            "CW_pantheon_podium",
            "CW_pantheon_roof",
            "CW_pantheon_golden_dome",
            "CW_rotunda_silver_dome",
            "CW_tree_meander_drum",
            "CW_trireme_hull",
        ):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("open_screw_columns"), [], f"Có trụ cột trục vít không kín 2-manifold: {qa.get('open_screw_columns')}")
        self.assertEqual(qa.get("open_lead_screws"), [], f"Có trục vít me không kín 2-manifold: {qa.get('open_lead_screws')}")
        self.assertEqual(qa.get("open_augers"), [], f"Có chóp mũi khoan không kín 2-manifold: {qa.get('open_augers')}")
        self.assertEqual(qa.get("open_waves"), [], f"Có dải sóng đồng không kín 2-manifold: {qa.get('open_waves')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng/trục vít đâm xuyên vách/sàn/núi: {qa.get('gear_wall_overlaps')}")
        self.assertEqual(qa.get("ship_collisions"), [], f"Thuyền đồng Trireme va chạm thành bể/vách núi: {qa.get('ship_collisions')}")
        self.assertEqual(qa.get("blocked_stair_mouths"), [], f"Lan can chắn miệng cầu thang: {qa.get('blocked_stair_mouths')}")
        self.assertEqual(qa.get("right_escalator_corridor_blockers"), [], f"Vật cản chắn hành lang/đầu thang cuốn lên Cây Thần (#1): {qa.get('right_escalator_corridor_blockers')}")
        self.assertEqual(qa.get("unsupported_support_bases"), [], f"Chân giàn chống/trụ đỡ bị lơ lửng ngoài bệ đế CW_chassis_body: {qa.get('unsupported_support_bases')}")
        self.assertGreaterEqual(int(qa.get("exedra_roof_crown_rise_cm", 0)), 75, "Mái vòm vòng cột Exedra (#5) bị phẳng, phải có sống mái vòm cao >= 75 cm!")
        self.assertGreaterEqual(float(qa.get("exedra_roof_smooth_face_ratio", 0.0)), 0.95, f"Mái vòm vòng cột đôi Exedra phải trơn mượt liền khối (0 chia vạch gân sườn): ratio={qa.get('exedra_roof_smooth_face_ratio')}")
        self.assertGreaterEqual(int(qa.get("tree_drum_meander_relief_faces", 0)), 400, "Chậu đồng cổ thụ (#4) thiếu hoa văn chạm nổi 3D Greek-Key!")
        self.assertIn("CW_tree_solid_root_collar", self.names, "Thiếu khối gốc kim loại đặc quấn thân cây CW_tree_solid_root_collar!")
        self.assertNotIn("CW_tree_braided_roots", self.names, "Cấm để các cọng dây rễ rời rạc CW_tree_braided_roots quanh gốc cây!")
        self.assertNotIn("CW_tree_violet_veins", self.names, "Cấm để các cọng dây rời CW_tree_violet_veins quanh gốc cây!")
        rc_st = qa["closed"].get("CW_tree_solid_root_collar")
        self.assertIsNotNone(rc_st, "Thiếu kiểm định 2-manifold cho CW_tree_solid_root_collar")
        self.assertEqual(rc_st["open_edges"], 0, f"Khối gốc kim loại đặc còn cạnh hở: {rc_st}")
        self.assertEqual(rc_st["non_manifold_edges"], 0, f"Khối gốc kim loại đặc non-manifold: {rc_st}")

        exposures = qa.get("planetary_ring_protrusions_m", {})
        for ring_nm in ("CW_g_dome_astro_lower", "CW_g_dome_astro_upper", "CW_g_rotunda_dome_ring", "CW_g_tree_drum_ring"):
            self.assertIn(ring_nm, exposures, f"Thiếu số đo độ nhô vành hành tinh {ring_nm}")
            self.assertGreaterEqual(float(exposures[ring_nm]), 0.26, f"{ring_nm} chưa nhô đủ rõ khỏi bóng gờ mái ({exposures[ring_nm]} m)")

        # Kiểm định cây cổ thụ hoa tím tròn đầy 360° nhìn từ đỉnh xuống & ngồi gọn giữa trống cơ khí:
        tree_qa = qa.get("tree_360", {})
        self.assertGreaterEqual(float(tree_qa.get("canopy_xy_aspect", 0.0)), 0.88, f"Tán cổ thụ bị dẹt chéo khi nhìn OVERHEAD: {tree_qa}")
        self.assertAlmostEqual(float(tree_qa.get("base_offset_m", 9.0)), 0.0, places=2)
        self.assertLessEqual(float(tree_qa.get("root_radius_m", 99.0)), float(tree_qa.get("drum_inner_radius_m", 0.0)) + 0.05)

    def test_07_anti_spoiler_pbr_materials_triangle_budget_and_real_sha256_locked(self):
        forbidden = {
            "fiora", "tom", "zeus", "apollo", "pha", "arrow", "diet", "bow",
            "crew", "sailor", "person", "character", "bloom", "petal", "crystal_orb",
        }
        for name in self.names:
            tokens = set(re.split(r"[^a-z0-9]+", name.lower()))
            self.assertFalse(forbidden & tokens, f"Vi phạm chống spoil L2/L4 hoặc cánh hoa trên node: {name}")

        for mat in self.gltf.get("materials", []):
            mnm = mat.get("name") or ""
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{mnm}' thiếu baseColorTexture")
            if mnm.startswith("CW_") and "metallicRoughnessTexture" not in pbr:
                met = float(pbr.get("metallicFactor", 1.0))
                self.assertLessEqual(met, 0.90, f"Vật liệu kim loại '{mnm}' quá tối (metallic={met})")

        mesh_tris: list[int] = []
        for mesh in self.gltf["meshes"]:
            t = 0
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    t += self.gltf["accessors"][idx]["count"] // 3
            mesh_tris.append(t)
        instanced_total = sum(mesh_tris[n["mesh"]] for n in self.nodes if "mesh" in n)
        self.assertGreater(instanced_total, 80_000)
        self.assertLessEqual(instanced_total, 900_000, f"Vượt ngân sách 900k tam giác instanced: {instanced_total}")

        # Khóa bảo toàn tuyệt đối Bản thật (SHA-256 file .glb, ảnh preview & project.akun.json)
        self.assertTrue(REAL_GLB.is_file(), "Mất file Bản thật singularity-samos-olympus.glb!")
        self.assertTrue(REAL_PREV.is_file(), "Mất ảnh preview Bản thật singularity-samos-olympus_preview_1080p.png!")
        self.assertEqual(
            hashlib.sha256(REAL_GLB.read_bytes()).hexdigest(),
            REAL_GLB_LOCKED_SHA256,
            "VI PHẠM NGHIÊM TRỌNG: File Bản thật singularity-samos-olympus.glb đã bị thay đổi SHA-256!",
        )
        self.assertEqual(
            hashlib.sha256(REAL_PREV.read_bytes()).hexdigest(),
            REAL_PREV_LOCKED_SHA256,
            "VI PHẠM NGHIÊM TRỌNG: Ảnh preview Bản thật đã bị ghi đè!",
        )
        proj_cfg = json.loads(PROJ_JSON.read_text(encoding="utf-8"))
        self.assertEqual(proj_cfg["clockwork"]["glb_path"], str(REAL_GLB))
        self.assertEqual(proj_cfg["clockwork"]["preview_render_path"], str(REAL_PREV))

    def test_08_two_escalators_run_opposite_up_and_down_Directions(self):
        esc_right = [n for n in self.names if n.startswith("CW_esc_step_right_")]
        esc_left = [n for n in self.names if n.startswith("CW_esc_step_left_")]
        self.assertGreaterEqual(len(esc_right), 24, "Thang cuốn phải dẫn lên Cây Thần cần >= 24 bậc trượt!")
        self.assertGreaterEqual(len(esc_left), 22, "Thang cuốn trái chạy xuống cần >= 22 bậc trượt!")
        for sample_nm in (esc_right[0], esc_right[len(esc_right) // 2], esc_left[0], esc_left[len(esc_left) // 2]):
            _, pos = self.track(sample_nm, "translation")
            travel_m = max(math.dist(pos[0], p) for p in pos[1:-1])
            self.assertGreater(travel_m, 8.0, f"Bậc thang cuốn {sample_nm} không trượt hết hành trình ({travel_m:.2f} m)")
            seam_mm = math.dist(pos[0], pos[-1]) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"Bậc thang cuốn {sample_nm} bị giật ở điểm nối vòng lặp ({seam_mm:.3f} mm)")

        # Thang cuốn phải chạy LÊN (+Y glTF = +Z Blender), thang cuốn trái chạy XUỐNG (-Y glTF = -Z Blender)!
        # Chọn bậc giữa hành trình tại t=0 (`k = n//3`) để đo vận tốc tức thời trên mặt thang lộ sáng:
        _, pr = self.track("CW_esc_step_right_10", "translation")
        _, pl = self.track("CW_esc_step_left_10", "translation")
        dy_gltf_right = pr[4][1] - pr[0][1]
        dy_gltf_left = pl[4][1] - pl[0][1]
        self.assertGreater(dy_gltf_right, 0.40, f"Thang cuốn phải phải chạy LÊN (dy_gltf={dy_gltf_right:.3f} m)!")
        self.assertLess(dy_gltf_left, -0.40, f"Thang cuốn trái phải chạy XUỐNG (dy_gltf={dy_gltf_left:.3f} m)!")


if __name__ == "__main__":
    unittest.main()
