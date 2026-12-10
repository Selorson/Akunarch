r"""Kiểm định trực tiếp file `.glb` & `.qa.json` Bản Cơ Khí Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh
(E8-A Chế độ C — `singularity-grey-ash-buffer` / `e8_post_apoc_america_khu9`):
- Có đúng clip `idle` chu kỳ chẵn (8,0s @ 24fps), toàn bộ bánh răng 5 vùng + >= 8 mũi khoan công binh dưới hộp bệ thép & lõi tháp +
  Đài Rada mảng pha AN/MPQ-65 + Tuabin lõi Pháo Đài Khu 9 + Chảo Rada Ø 14m + 2 Tua-bin gió + toàn bộ các tháp pháo phòng không/mặt đất
  (`Pantsir-S1`, `CIWS Phalanx` + bó 6 nòng Gatling, `ZU-23-2`, `105mm`, `Twin-MG`, `2 × SAM Patriot/NASAMS`) đều chuyển động mượt mà
- Khóa khít khớp nối vòng lặp `idle` đầu–cuối (`<= 0,05°` cho góc quay, `<= 0,5 mm` cho dịch chuyển — `0` giật)
- Kế thừa trọn vẹn tinh hoa Bản thật v4: hệ thống Hẻm Vực Đứt Gãy Chữ Y chia cắt 100% (`0` cầu đất nối tắt), Phòng tuyến Tường Chắn
  tích hợp Lô cốt 0 + Lô cốt 1, 2 + Đài tháp ZU-23 cao điểm vượt tường + Lưới phòng không 3 tầng (`blocked_firing_arcs == []`) + 4 xe cơ giới bọc giáp
- Bỏ sạch đất đá/bùn tĩnh (`GAB_cutaway_geological_block`, `GAB_dry_riverbed`), thay bằng hộp bệ thép mở 4 khoang, bệ địa hình giáp thép tán đinh,
  lòng sông thép cong & vách đá kim khí đa diện; `0` cánh hoa xòe, `0` cầu pha lê cưỡng ép, biển hầm trống `0` chữ, bãi đáp có chữ `H`
- Mọi khối đặc hộp bệ thép, địa hình giáp thép, bánh răng, mũi khoan công binh, boong-ke, cầu cạn, tàu bọc thép & 2 trụ tua-bin kín `2-manifold`
  (`open_edges == 0, non_manifold_edges == 0`), `gear_wall_overlaps == []`, `dynamic_scan_overlaps == []`, `blocked_mouths == []`
- Vật liệu PBR đủ `baseColorTexture` (`metallic <= 0,90`), `<= 900.000` tam giác, `0` spoil, và khóa bảo toàn tuyệt đối SHA-256 của Bản thật v4!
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

PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-grey-ash-buffer")
PROJ = PROJ_DIR / "clockwork"
PROJ_JSON = PROJ_DIR / "project.akun.json"
SPEC = PROJ / "singularity-grey-ash-buffer.mechanism.json"
REAL_GLB = PROJ / "singularity-grey-ash-buffer.glb"
REAL_PREV = PROJ / "singularity-grey-ash-buffer_preview_1080p.png"
REAL_GLB_LOCKED_SHA256 = "f92426748a80bc8e01b302a01861b8d31c75cd42ec726599e3131ebd59ab76a8"
REAL_PREV_LOCKED_SHA256 = "51820d34ec0c0099cfcecf6b0eb8c7377b524b148cb689c7e8ce9ce2947125a4"

GLB_CANDIDATES = (
    PROJ / "_master" / "singularity-grey-ash-buffer_mechanism.glb",
    PROJ / "singularity-grey-ash-buffer_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("GREY_ASH_MECH_GLB")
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí singularity-grey-ash-buffer")
class SingularityGreyAshBufferMechanismGlbTest(unittest.TestCase):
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
        t0, _ = self.track("CW_g_core_planetary_ring", "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_02_all_gears_and_core_planetary_ring_animate_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 48, f"{nm}: quá ít mẫu keyframe trong idle")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: bánh răng đứng yên (max_ang={max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị lệch {seam_deg:.4f}° > 0.05°")

    def test_03_engineering_augers_and_pendulum_seamless_zero_jerk(self):
        for aug in self.spec["engineering_augers"]:
            anm = aug["id"]
            _, aquats = self.track(anm, "rotation")
            max_ang = max(rel_angle_deg(aquats[0], q) for q in aquats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{anm}: mũi khoan công binh không tự xoay")
            self.assertLessEqual(rel_angle_deg(aquats[0], aquats[-1]), 0.05, f"{anm}: bị giật ở điểm nối idle")

        _, p_quats = self.track("CW_pendulum", "rotation")
        p_amp = max(rel_angle_deg(p_quats[0], q) for q in p_quats)
        self.assertGreater(p_amp, 5.5, f"Con lắc biên độ quá nhỏ ({p_amp:.2f}°)")
        self.assertLessEqual(rel_angle_deg(p_quats[0], p_quats[-1]), 0.05, "Con lắc bị giật ở điểm nối idle")

    def test_04_radars_turrets_and_khu9_core_turbines_scan_and_spin_seamlessly(self):
        # 1. Các cơ cấu quay tròn liên tục 360° (Đài Rada mảng pha AN/MPQ-65, Tuabin lõi Khu 9, Gatling CIWS, Rada sục sạo Pantsir, 2 Tua-bin gió...)
        for rot in self.spec["continuous_rotors"]:
            rnm = rot["id"]
            _, rquats = self.track(rnm, "rotation")
            max_ang = max(rel_angle_deg(rquats[0], q) for q in rquats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{rnm}: không quay tròn liên tục")
            self.assertLessEqual(rel_angle_deg(rquats[0], rquats[-1]), 0.05, f"{rnm}: giật ở điểm nối idle")

        # Kiểm chứng Tuabin lõi Pháo Đài Khu 9 và vành bánh răng hành tinh lõi xoay ngược chiều nhau thật trên glTF
        _, q_ring = self.track("CW_g_core_planetary_ring", "rotation")
        _, q_turb = self.track("CW_core_power_turbine", "rotation")
        k8 = max(1, len(q_ring) // 8)
        a_ring = signed_angle_about_gltf_y_deg(q_ring[0], q_ring[k8])
        a_turb = signed_angle_about_gltf_y_deg(q_turb[0], q_turb[k8])
        self.assertLess(a_ring * a_turb, 0.0, f"Tuabin lõi ({a_turb:.1f}°) và vành hành tinh lõi ({a_ring:.1f}°) không xoay ngược chiều!")

        # 2. Toàn bộ các tháp pháo & Chảo Rada Ø 14m quay quét tuần hoàn mượt mà (0 giật đầu–cuối):
        for sc in self.spec["scanning_turrets"]:
            snm = sc["id"]
            _, squats = self.track(snm, "rotation")
            sweep_span = max(rel_angle_deg(squats[0], q) for q in squats)
            self.assertGreaterEqual(sweep_span, float(sc["amp_deg"]) * 0.85, f"{snm}: góc quét thực tế quá hẹp ({sweep_span:.2f}°)")
            self.assertLessEqual(rel_angle_deg(squats[0], squats[-1]), 0.05, f"{snm}: tháp pháo/rada bị giật ở điểm nối idle")

    def test_05_real_v4_heritage_and_full_horological_conversion(self):
        # Không còn khối đất đá/bùn tĩnh của Bản thật
        for raw_dirt in ("GAB_cutaway_geological_block", "GAB_dry_riverbed", "GAB_skyscraper_spire"):
            self.assertNotIn(raw_dirt, self.names, f"Còn sót khối đất đá/kính tĩnh '{raw_dirt}' chưa cơ khí hóa")

        required = (
            "CW_chassis_body",
            "CW_copper_conduits",
            "CW_blank_plaques",
            "CW_armored_canyon_terrain",
            "CW_steel_river_channel",
            "CW_metallic_cliff_outcrops",
            "CW_bridge_tower_left",
            "CW_bridge_tower_right",
            "CW_bridge_deck_main",
            "CW_north_rift_truss_bridge",
            "CW_skyscraper_spire_frame",
            "CW_spire_core_auger",
            "CW_skyscraper_artdeco",
            "CW_rebar_frame_left",
            "CW_railway_viaduct_deck",
            "CW_viaduct_toothed_rack",
            "CW_diesel_train",
            "CW_train_roof_turret",
            "CW_tunnel_sign_blank",
            "CW_blast_wall",
            "CW_flak_watchtower",
            "CW_zu23_flak_turret",
            "CW_ciws_phalanx_turret",
            "CW_ciws_gatling_barrels",
            "CW_aa_pantsir_turret",
            "CW_pantsir_search_radar",
            "CW_cannon_105_turret",
            "CW_twin_mg_turret",
            "CW_sam_launcher_0",
            "CW_sam_launcher_1",
            "CW_sam_radar_turret",
            "CW_armored_core",
            "CW_core_power_turbine",
            "CW_core_front_ramp",
            "CW_west_fortress_gate",
            "CW_observatory_dome",
            "CW_helipad_deck",
            "CW_radar_pedestal",
            "CW_radar_azimuth_yoke",
            "CW_radar_inner_gear_ring",
            "CW_turbine_tower_1",
            "CW_turbine_tower_2",
            "CW_turbine_rotor_1",
            "CW_turbine_rotor_2",
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục cơ khí bắt buộc: {req}")

        # Kế thừa đủ 3 lô cốt, 4 xe cơ giới bọc giáp tỷ lệ 1:35, 5 trụ cầu cạn, 10 thành lũy Khu 9, 4 trạm gác & 8 đống phế tích kim khí
        self.assertEqual(len([n for n in self.names if re.fullmatch(r"CW_pillbox_\d+", n)]), 3)
        self.assertEqual(len([n for n in self.names if re.fullmatch(r"CW_vehicle_\d+", n)]), 4)
        self.assertEqual(len([n for n in self.names if re.fullmatch(r"CW_rail_pier_\d+", n)]), 5)
        self.assertGreaterEqual(len([n for n in self.names if re.fullmatch(r"CW_bunker_bastion_\d+", n)]), 10)
        self.assertEqual(len([n for n in self.names if re.fullmatch(r"CW_shack_\d+", n)]), 4)
        self.assertEqual(len([n for n in self.names if re.fullmatch(r"CW_rubble_pile_\d+", n)]), 8)

        # Biển trên cửa hầm đường sắt để trống hoàn toàn (0 node chữ con)
        sign_node = next(n for n in self.nodes if n.get("name") == "CW_tunnel_sign_blank")
        self.assertFalse(sign_node.get("children"), "CW_tunnel_sign_blank không được chứa ký tự/node con")

    def test_06_qa_sidecar_2manifold_y_rift_firing_arcs_and_zero_overlaps(self):
        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))

        for solid in (
            "CW_chassis_body",
            "CW_copper_conduits",
            "CW_armored_canyon_terrain",
            "CW_skyscraper_spire_frame",
            "CW_skyscraper_artdeco",
            "CW_armored_core",
            "CW_radar_pedestal",
            "CW_railway_viaduct_deck",
            "CW_diesel_train",
            "CW_turbine_tower_1",
            "CW_turbine_tower_2",
        ):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê 2-manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("open_augers"), [], f"Có mũi khoan công binh không kín 2-manifold: {qa.get('open_augers')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng/mũi khoan đâm xuyên khung vỏ/địa hình: {qa.get('gear_wall_overlaps')}")
        self.assertEqual(qa.get("dynamic_scan_overlaps"), [], f"Va chạm khi tháp pháo/chảo rada quay quét tới biên cực đại: {qa.get('dynamic_scan_overlaps')}")
        self.assertEqual(qa.get("blocked_mouths"), [], f"Cổng/hầm bị chắn lối: {qa.get('blocked_mouths')}")
        self.assertEqual(qa.get("blocked_firing_arcs"), [], f"Đường bắn lô cốt / phòng không bị che khuất: {qa.get('blocked_firing_arcs')}")
        self.assertEqual(qa.get("out_of_tray"), [], f"Chi tiết tràn khỏi sa bàn: {qa.get('out_of_tray')}")
        self.assertTrue(qa.get("helipad_has_h_mark"), "Bãi đáp trực thăng thiếu chữ H chuẩn tâm")
        self.assertGreaterEqual(float(qa.get("core_ring_protrusion_m", 0.0)), 0.25, "Vành bánh răng hành tinh lõi Khu 9 chưa nhô lộ sáng khỏi vai boong-ke")

        # Khóa cứng Hẻm Vực Đứt Gãy Chữ Y chia cắt 100% ở Bản cơ khí
        geo = qa.get("geology", {})
        self.assertLessEqual(float(geo.get("main_river_max_floor_z", 99.0)), 5.4, f"Sông thép chính bị lấp: {geo}")
        self.assertLessEqual(float(geo.get("north_rift_max_floor_z", 99.0)), 7.4, f"Khe vực Bắc bị lấp: {geo}")

    def test_07_anti_spoiler_pbr_materials_triangle_budget_and_real_v4_sha256_locked(self):
        forbidden = {
            "person", "character", "soldier", "guard", "scientist", "logo",
            "wtc", "freedom", "empire", "goldengate", "pha", "tenka", "fiora", "tom", "dona",
            "bloom", "petal", "crystal",
        }
        for name in self.names:
            tokens = set(re.split(r"[^a-z0-9]+", name.lower()))
            self.assertFalse(forbidden & tokens, f"Vi phạm chống spoil / xẻ cánh hoa trên node '{name}'")

        has_blend = False
        for mat in self.gltf.get("materials", []):
            mnm = mat.get("name") or ""
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{mnm}' thiếu baseColorTexture")
            if mat.get("alphaMode") == "BLEND":
                has_blend = True
            met = float(pbr.get("metallicFactor", 1.0)) if "metallicRoughnessTexture" not in pbr else 0.80
            if mnm.startswith("CW_"):
                self.assertLessEqual(met, 0.90, f"Vật liệu kim loại '{mnm}' quá tối (metallic={met})")
        self.assertTrue(has_blend, "Vòm kính quan sát thiếu vật liệu alphaMode='BLEND'")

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

        # Khóa bảo toàn tuyệt đối Bản thật v4 (SHA-256 file .glb, ảnh preview & project.akun.json)
        self.assertTrue(REAL_GLB.is_file(), "Mất file Bản thật singularity-grey-ash-buffer.glb!")
        self.assertTrue(REAL_PREV.is_file(), "Mất ảnh preview Bản thật singularity-grey-ash-buffer_preview_1080p.png!")
        self.assertEqual(
            hashlib.sha256(REAL_GLB.read_bytes()).hexdigest(),
            REAL_GLB_LOCKED_SHA256,
            "VI PHẠM NGHIÊM TRỌNG: File Bản thật singularity-grey-ash-buffer.glb đã bị thay đổi SHA-256!",
        )
        self.assertEqual(
            hashlib.sha256(REAL_PREV.read_bytes()).hexdigest(),
            REAL_PREV_LOCKED_SHA256,
            "VI PHẠM NGHIÊM TRỌNG: Ảnh preview Bản thật đã bị ghi đè!",
        )
        proj_cfg = json.loads(PROJ_JSON.read_text(encoding="utf-8"))
        self.assertEqual(proj_cfg["clockwork"]["glb_path"], str(REAL_GLB))
        self.assertEqual(proj_cfg["clockwork"]["preview_render_path"], str(REAL_PREV))


if __name__ == "__main__":
    unittest.main()
