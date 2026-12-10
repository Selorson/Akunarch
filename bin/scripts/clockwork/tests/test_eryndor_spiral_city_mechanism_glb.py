r"""Kiểm định trực tiếp file `.glb` & `.qa.json` Bản Cơ Khí Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (E1-B Chế độ C — `eryndor-spiral-city`):
- Có clip `idle` hoạt động thật (chu kỳ chẵn 8,0s @ 24fps), toàn bộ bánh răng 5 vùng + 3 vòng hào sóng đồng + con lắc + ống khói mũi khoan nhà phố + chóp mũi khoan thiên văn & Hỗn Thiên Nghi Tháp Đỉnh đều chuyển động mượt
- Khóa khít khớp nối vòng lặp `idle` đầu–cuối (`<= 0,05°` cho góc quay, `<= 0,5 mm` cho dịch chuyển — `0` giật)
- Các vành bánh răng hành tinh lớn ôm quanh các tầng xoáy ốc & thành cổ đỉnh núi xoay ngược chiều nhau thật trên node glTF
- Toàn bộ các ngôi nhà phố cổ được cơ khí hóa sâu (mái giáp thép tôi xanh – nẹp đồng thau đinh tán, gắn bánh răng hoa thị đầu hồi xoay & ống khói trục vít mũi khoan xoay, `0` nhà đất sét/tuyết tĩnh)
- Khối hộp bệ thép, tường vòm mù, máng hào, 3 vành sóng đồng, núi giáp kim khí, đường răng cưa xoắn ốc, sân đỉnh, bánh răng & mũi khoan kín `2-manifold` (`open_edges == 0, non_manifold_edges == 0`), `gear_wall_overlaps == []`
- Vật liệu PBR đủ `baseColorTexture` (`metallic <= 0,90`, `emissiveStrength <= 0,55`), `<= 900.000` tam giác, `0` tuyết, `0` spoil, và bảo toàn tuyệt đối Bản thật!
"""
from __future__ import annotations

import json
import math
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _p in (str(HERE.parent), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from test_mechanism_glb import accessor, read_glb  # noqa: E402

PROJ = Path(r"E:\Akunarch\projects\eryndor-spiral-city\clockwork")
SPEC = PROJ / "eryndor-spiral-city.mechanism.json"
REAL_GLB = PROJ / "eryndor-spiral-city.glb"
REAL_CAM = PROJ / "eryndor-spiral-city.camera.json"
REAL_PREV = PROJ / "eryndor-spiral-city_preview_1080p.png"
GLB_CANDIDATES = (
    PROJ / "_master" / "eryndor-spiral-city_mechanism.glb",
    PROJ / "eryndor-spiral-city_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("ERYNDOR_CITY_MECH_GLB")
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí eryndor-spiral-city")
class EryndorSpiralCityMechanismGlbTest(unittest.TestCase):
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
        t0, _ = self.track("CW_g_tier1_planetary_ring", "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_02_all_gears_and_counter_rotating_planetary_rings_seamless(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 48, f"{nm}: quá ít mẫu keyframe trong idle")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: bánh răng hầu như đứng yên (max_ang={max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị lệch {seam_deg:.4f}° > 0.05°")

        # Kiểm chứng các vành bánh răng hành tinh lớn quay ngược chiều nhau thật ở 1/8 chu kỳ trên glTF (+Y = +Z Blender)
        ring_ids = (
            "CW_g_tier1_planetary_ring",
            "CW_g_tier2_planetary_ring",
            "CW_g_tier3_planetary_ring",
            "CW_g_summit_ring_low",
            "CW_g_summit_ring_high",
        )
        ring_step_signs = []
        for rnm in ring_ids:
            _, rq = self.track(rnm, "rotation")
            idx_q = max(1, len(rq) // 8)
            ang_step = signed_angle_about_gltf_y_deg(rq[0], rq[idx_q])
            self.assertGreater(abs(ang_step), 15.0, f"{rnm}: góc quay quá nhỏ ({ang_step:.2f}°)")
            ring_step_signs.append(1 if ang_step > 0 else -1)
        for i in range(len(ring_step_signs) - 1):
            self.assertEqual(
                ring_step_signs[i] * ring_step_signs[i + 1],
                -1,
                f"Hai vành hành tinh liền kề {ring_ids[i]} và {ring_ids[i + 1]} không quay ngược chiều nhau!",
            )

    def test_03_tower_astronomical_auger_armillary_and_clock_hands_rotate_seamlessly(self):
        self.assertNotIn("CW_g_tower_belfry_ring", self.names, "Còn sót bánh răng ngay mặt đồng hồ CW_g_tower_belfry_ring!")
        tower_rotors = (
            "CW_tower_astronomical_auger",
            "CW_armillary_outer",
            "CW_armillary_inner",
            "CW_clock_sun_hand",
            "CW_clock_zodiac_ring",
        )
        for nm in tower_rotors:
            _, quats = self.track(nm, "rotation")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: cơ cấu thiên văn Tháp Đỉnh không xoay ({max_ang:.2f}°)")
            self.assertLessEqual(rel_angle_deg(quats[0], quats[-1]), 0.05, f"{nm}: bị giật tại điểm nối idle")

    def test_04_mechanized_houses_and_spiral_escalator_animate_seamlessly(self):
        house_nodes = sorted(n for n in self.names if n.startswith("CW_mech_house_"))
        auger_nodes = sorted(n for n in self.names if n.startswith("CW_house_auger_"))
        gable_gears = sorted(n for n in self.names if n.startswith("CW_g_house_gable_"))
        self.assertEqual(len(house_nodes), 14, f"Số lượng nhà cơ khí phải đúng 14 như Bản thật (bỏ nhà vòng ngoài): {len(house_nodes)}")
        self.assertEqual(len(auger_nodes), 14, f"Số ống khói mũi khoan xoay phải đúng 14: {len(auger_nodes)}")
        self.assertEqual(len(gable_gears), 14, f"Số bánh răng đầu hồi phải đúng 14: {len(gable_gears)}")

        for anm in auger_nodes:
            _, aquats = self.track(anm, "rotation")
            max_ang = max(rel_angle_deg(aquats[0], q) for q in aquats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{anm}: ống khói mũi khoan nhà phố không tự xoay")
            self.assertLessEqual(rel_angle_deg(aquats[0], aquats[-1]), 0.05, f"{anm}: bị giật tại điểm nối idle")

        # Kiểm chứng Thang Cuốn Xoắn Ốc Đưa Lên Đỉnh Tháp (`CW_spiral_esc_step_0..N-1`) chạy mượt khép vòng 0 giật
        esc_steps = sorted(n for n in self.names if n.startswith("CW_spiral_esc_step_"))
        self.assertGreaterEqual(len(esc_steps), 160, f"Thang cuốn xoắn ốc thiếu bậc: {len(esc_steps)}")
        for sample_nm in (esc_steps[0], esc_steps[len(esc_steps) // 3], esc_steps[(2 * len(esc_steps)) // 3], esc_steps[-1]):
            _, spos = self.track(sample_nm, "translation")
            _, squat = self.track(sample_nm, "rotation")
            seam_mm = math.dist(spos[0], spos[-1]) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"{sample_nm}: bậc thang cuốn giật vị trí ở điểm nối idle ({seam_mm:.3f} mm)")
            self.assertLessEqual(rel_angle_deg(squat[0], squat[-1]), 0.05, f"{sample_nm}: bậc thang cuốn giật góc quay ở điểm nối idle")
            ys_gltf = [p[1] for p in spos]
            self.assertGreater(max(ys_gltf) - min(ys_gltf), 14.0, f"{sample_nm}: bậc thang cuốn không đi lên trọn chiều cao núi")

    def test_05_brass_wave_canal_and_pendulum_animate_seamlessly(self):
        _, p_quats = self.track("CW_pendulum", "rotation")
        p_amp = max(rel_angle_deg(p_quats[0], q) for q in p_quats)
        self.assertGreater(p_amp, 6.0, f"Con lắc biên độ quá nhỏ ({p_amp:.2f}°)")
        self.assertLessEqual(rel_angle_deg(p_quats[0], p_quats[-1]), 0.05, "Con lắc bị giật ở điểm nối idle")

        for wi in range(3):
            wnm = f"CW_canal_wave_ring_{wi}"
            _, w_quats = self.track(wnm, "rotation")
            _, w_pos = self.track(wnm, "translation")
            self.assertGreater(max(rel_angle_deg(w_quats[0], q) for q in w_quats[1:-1]), 25.0, f"{wnm} không xoay cuộn sóng")
            self.assertLessEqual(rel_angle_deg(w_quats[0], w_quats[-1]), 0.05, f"{wnm} giật góc quay ở điểm nối idle")
            seam_mm = math.dist(w_pos[0], w_pos[-1]) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"{wnm} giật cao độ sóng ở điểm nối idle ({seam_mm:.3f} mm)")
            span_y = max(p[1] for p in w_pos) - min(p[1] for p in w_pos)
            self.assertGreaterEqual(span_y, 0.08, f"{wnm} biên độ nhấp nhô sóng đồng quá nhỏ ({span_y:.3f} m)")

    def test_06_complete_architecture_and_zero_snow_or_old_static_clutter(self):
        for dropped in (
            "ESR_plinth_snow",
            "ESR_frozen_canal",
            "ESR_ice_floes",
            "ESR_foothill_snow_meadows",
            "ESR_mountain_trail_rail_snow",
            "ES_base_core",
            "ES_summit_snow_hill",
            "ES_ice_canal",
        ):
            self.assertNotIn(dropped, self.names, f"Còn sót thành phần băng tuyết tĩnh '{dropped}' trong Bản cơ khí")

        required = (
            "CW_chassis_body",
            "CW_copper_conduits",
            "CW_blank_plaques",
            "CW_outer_curtain_wall",
            "CW_outer_balustrade",
            "CW_canal_trough",
            "CW_canal_wave_ring_0",
            "CW_canal_wave_ring_1",
            "CW_canal_wave_ring_2",
            "CW_bridge_south",
            "CW_bridge_east",
            "CW_bridge_north",
            "CW_bridge_west",
            "CW_gate_south",
            "CW_gate_east",
            "CW_gate_north",
            "CW_gate_west",
            "CW_spiral_metal_mountain",
            "CW_spiral_tier_walls",
            "CW_spiral_rack_road",
            "CW_spiral_railing",
            "CW_summit_gear_gallery",
            "CW_summit_plaza",
            "CW_summit_balustrade",
            "CW_clocktower_root",
            "CW_tower_astronomical_auger",
            "CW_armillary_outer",
            "CW_armillary_inner",
            "CW_pendulum",
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục cơ khí bắt buộc: {req}")

    def test_07_anti_spoiler_pbr_materials_triangle_budget_and_real_preserved(self):
        forbidden = (
            "tenka", "meteor", "mage", "wizard", "character",
            "er_sanct", "er_cliff", "er_spiral_stair",
            "wang", "王", "fiora", "pha_",
        )
        for name in self.names:
            low = name.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, f"Vi phạm chống spoil trên node '{name}'")

        for mat in self.gltf.get("materials", []):
            mnm = mat.get("name") or ""
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{mnm}' thiếu baseColorTexture")
            met = float(pbr.get("metallicFactor", 1.0)) if "metallicRoughnessTexture" not in pbr else 0.80
            if mnm.startswith("CW_"):
                self.assertLessEqual(met, 0.90, f"Vật liệu kim loại '{mnm}' quá tối (metallic={met})")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(float(ext["emissiveStrength"]), 0.55, f"Vật liệu '{mnm}' vượt trần emission: {ext}")

        mesh_tris: list[int] = []
        for mesh in self.gltf["meshes"]:
            t = 0
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    t += self.gltf["accessors"][idx]["count"] // 3
            mesh_tris.append(t)
        instanced_total = sum(mesh_tris[n["mesh"]] for n in self.nodes if "mesh" in n)
        self.assertGreater(instanced_total, 120_000)
        self.assertLessEqual(instanced_total, 900_000, f"Vượt ngân sách 900k tam giác instanced: {instanced_total}")

        # Bảo toàn tuyệt đối Bản thật
        self.assertTrue(REAL_GLB.is_file(), "Mất file Bản thật eryndor-spiral-city.glb!")
        self.assertTrue(REAL_CAM.is_file(), "Mất file camera Bản thật eryndor-spiral-city.camera.json!")
        self.assertTrue(REAL_PREV.is_file(), "Mất ảnh preview Bản thật eryndor-spiral-city_preview_1080p.png!")

    def test_08_qa_sidecar_2manifold_houses_pines_and_zero_overlaps(self):
        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))

        for solid in (
            "CW_chassis_body",
            "CW_outer_curtain_wall",
            "CW_canal_trough",
            "CW_canal_wave_ring_0",
            "CW_canal_wave_ring_1",
            "CW_canal_wave_ring_2",
            "CW_spiral_metal_mountain",
            "CW_spiral_rack_road",
            "CW_summit_plaza",
        ):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("open_augers"), [], f"Có mũi khoan không kín 2-manifold: {qa.get('open_augers')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng va chạm vách/sàn/núi/nhà: {qa.get('gear_wall_overlaps')}")
        self.assertEqual(qa.get("out_of_tray"), [], f"Chi tiết tràn khỏi khay thép: {qa.get('out_of_tray')}")
        self.assertLessEqual(qa["clocktower"]["zodiac_eccentricity_m"], 0.002, f"Vòng hoàng đạo lệch tâm: {qa['clocktower']}")
        self.assertEqual(qa["houses"]["mechanized_house_count"], 14)
        self.assertEqual(qa["houses"]["open_edges"], 0)
        self.assertEqual(qa.get("escalator", {}).get("step_open_edges", -1), 0, "Mesh bậc thang cuốn xoắn ốc còn cạnh hở")
        self.assertGreaterEqual(qa.get("escalator", {}).get("step_count", 0), 160)
        self.assertGreaterEqual(qa["pines"]["min_xy_aspect"], 0.88, f"Tán thông đồng bị dẹt mặt bằng: {qa['pines']}")


if __name__ == "__main__":
    unittest.main()
