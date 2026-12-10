"""Kiểm định file `.glb` & `.qa.json` Bản Cơ Khí Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới
(A4 Chế độ C `v4` — khóa cứng 4 hạng mục tinh chỉnh của tác giả):
1. Điểm (1): 3 cầu thang hướng tâm + thang bến chuyển thành Thang Cuốn Cơ Khí Vòm Cao (`CW_escalator_*` + các bậc `CW_esc_tread_*` trượt đi lên
   mượt mà khép chu kỳ `0` giật) vọt cao hoàn toàn bên trên các vành bánh răng hành tinh (`escalator_gear_overlaps == []`, `0` giao cắt!).
2. Điểm (2): Xóa triệt để cầu phụ số 2 phía Đông Nam (`CW_bridge_armor_se` cấm xuất hiện), khép liền mạch lan can Vành Hành Lang y như Bản thật.
3. Điểm (3): Xóa bỏ hoàn toàn 2 trụ thẳng Bắc/Nam (`CW_pillar_housing_*`) và 4 cây trục thẳng phụ (`CW_seal_auger_*`); cả 4 hướng `N, S, W, E`
   đều là **Sừng Mũi Khoan Vít Xoắn Cong Hướng Tâm** đối xứng bậc 4 tuyệt đối (`all_four_horns_curved_augers == True`, `horns_4fold_err_m <= 0.005 m`)
   với 20 đốt mũi khoan `CW_horn_{N,S,W,E}_sec_{0..4}` tự xoay quanh tiếp tuyến đường cong!
4. Điểm (4): Vách giáp lưỡi liềm bên ngoài (`CW_crescent_armor_main`, `CW_crescent_armor_right`) bám đúng biên dạng & độ cao vừa vặn của Bản thật
   (`armor_max_z <= 10.2 m`, `armor_max_r_bay <= 22.8 m`, không còn mũi nhọn hoắt chọc dài ra ngoài).
"""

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

PROJ = Path(r"E:\Akunarch\projects\crescent-ward-altar\clockwork")
SPEC = PROJ / "crescent-ward-altar.mechanism.json"
GLB_CANDIDATES = (
    PROJ / "_master" / "crescent-ward-altar_mechanism.glb",
    PROJ / "crescent-ward-altar_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("CWA_MECH_GLB")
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí crescent-ward-altar")
class CrescentWardAltarMechanismGlbTest(unittest.TestCase):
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
        t0, _ = self.track("CW_g_plan_ring_0", "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_02_all_gears_built_and_actively_rotating_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 48, f"{nm}: quá ít mẫu keyframe trong idle")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: bánh răng hầu như đứng yên (max_ang={max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị lệch {seam_deg:.4f}° > 0.05°")

    def test_03_four_tiers_four_curved_auger_horns_and_escalators_animate_seamlessly(self):
        # 1) 4 tầng đài xoay mượt
        _, q_t0 = self.track("CW_altar_tier_0", "rotation")
        self.assertGreater(max(rel_angle_deg(q_t0[0], q) for q in q_t0[1:-1]), 3.5)
        self.assertLessEqual(rel_angle_deg(q_t0[0], q_t0[-1]), 0.05)

        # 2) Toàn bộ 20 đốt của 4 Sừng Mũi Khoan Cong (N, S, W, E) + trục vít trung tâm + mống mắt + thông đồng đều tự xoay khép vòng <= 0,05°
        horn_sections = [f"CW_horn_{hk}_sec_{si}" for hk in ("N", "S", "W", "E") for si in range(5)]
        for full_rot_node in (
            "CW_altar_tier_1",
            "CW_altar_tier_2",
            "CW_altar_tier_3",
            "CW_vortex_iris_outer",
            "CW_vortex_iris_inner",
            "CW_center_worm_shaft",
            *horn_sections,
            "CW_boat_paddle_L",
            "CW_boat_paddle_R",
            *[f"CW_pine_auger_{i}" for i in range(14)],
        ):
            _, quats = self.track(full_rot_node, "rotation")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{full_rot_node}: không tự xoay trong vòng lặp idle")
            self.assertLessEqual(rel_angle_deg(quats[0], quats[-1]), 0.05, f"{full_rot_node}: bị giật ở điểm nối idle")

        # 3) Băng bậc Thang Cuốn Cơ Khí (Điểm 1) trượt đi lên liên tục (glTF Y = Blender Z tăng dần trong nhịp!)
        for esc in self.spec["escalators"]:
            eid = esc["id"]
            self.assertIn(f"CW_escalator_{eid}", self.names, f"Thiếu dầm vòm thang cuốn CW_escalator_{eid}")
            tread0 = f"CW_esc_{eid}_tread_0"
            _, pos = self.track(tread0, "translation")
            # Bậc thang cuốn phải thực sự đi lên (biên độ cao độ > 0,12 m)
            ys = [p[1] for p in pos]
            self.assertGreater(max(ys) - min(ys), 0.12, f"{tread0}: bậc thang cuốn không chuyển động đi lên")
            # Trong 10 khung đầu, bậc ở nhánh trên đi lên (y tăng)
            self.assertGreater(pos[6][1], pos[0][1], f"{tread0}: thang cuốn phải đi LÊN về phía tâm Đài Phong Ấn!")

    def test_04_crescent_lake_wave_bands_pendulum_and_boat_animate_seamlessly(self):
        _, p_quats = self.track("CW_pendulum", "rotation")
        self.assertGreater(max(rel_angle_deg(p_quats[0], q) for q in p_quats), 6.0)
        self.assertLessEqual(rel_angle_deg(p_quats[0], p_quats[-1]), 0.05)

        wave_angles_q = []
        for wi in range(3):
            nm = f"CW_wave_band_{wi}"
            _, w_rot = self.track(nm, "rotation")
            _, w_pos = self.track(nm, "translation")
            self.assertLessEqual(rel_angle_deg(w_rot[0], w_rot[-1]), 0.05)
            self.assertLessEqual(math.dist(w_pos[0], w_pos[-1]) * 1000.0, 0.5)
            max_arc = max(rel_angle_deg(w_rot[0], q) for q in w_rot)
            self.assertGreaterEqual(max_arc, 3.5)
            wave_angles_q.append(rel_angle_deg(w_rot[0], w_rot[len(w_rot) // 8]))
        self.assertGreater(max(wave_angles_q) - min(wave_angles_q), 1.0)

        _, b_pos = self.track("CW_pavilion_boat", "translation")
        self.assertLessEqual(math.dist(b_pos[0], b_pos[-1]) * 1000.0, 0.5)
        self.assertGreaterEqual(max(p[1] for p in b_pos) - min(p[1] for p in b_pos), 0.14)
        _, b_rot = self.track("CW_pavilion_boat", "rotation")
        self.assertLessEqual(rel_angle_deg(b_rot[0], b_rot[-1]), 0.05)

    def test_05_user_4_refinements_enforced_strictly(self):
        # Cấm tuyệt đối cầu số 2 Đông Nam, trụ thẳng Bắc/Nam, cây khoan thẳng phụ & cầu thang thấp đâm xuyên bánh răng!
        for forbidden_old in (
            "CW_bridge_armor_se",
            "CW_pillar_housing_N",
            "CW_pillar_housing_S",
            "CW_curved_horn_housing_W",
            "CW_curved_horn_housing_E",
            "CW_seal_auger_N",
            "CW_seal_auger_S",
            "CW_seal_auger_W",
            "CW_seal_auger_E",
            "CW_stair_radial_sw",
            "CW_stair_radial_nw",
            "CW_stair_radial_se",
            "CW_stair_dock_sw",
            "A4R_seabed_disc",
            "A4R_cliff_main",
        ):
            self.assertNotIn(forbidden_old, self.names, f"Chưa gỡ bỏ chi tiết cũ bị cấm '{forbidden_old}'")

        required = (
            "CW_chassis_body",
            "CW_crescent_armor_main",
            "CW_crescent_armor_right",
            "CW_jade_lake_glass",
            "CW_underwater_linkage",
            "CW_wave_band_0",
            "CW_wave_band_1",
            "CW_wave_band_2",
            "CW_altar_tier_0",
            "CW_altar_tier_1",
            "CW_altar_tier_2",
            "CW_altar_tier_3",
            "CW_center_worm_shaft",
            "CW_vortex_iris_outer",
            "CW_vortex_iris_inner",
            "CW_stele_sanctuary_pedestal",
            "CW_crescent_stele",
            "CW_horn_pedestal_N",
            "CW_horn_pedestal_S",
            "CW_horn_pedestal_W",
            "CW_horn_pedestal_E",
            "CW_escalator_radial_sw",
            "CW_escalator_radial_nw",
            "CW_escalator_radial_se",
            "CW_escalator_dock_sw",
            "CW_bridge_cave_nw",
            "CW_cave_portal_armor",
            "CW_silver_cascades",
            "CW_pavilion_boat",
            "CW_boat_pavilion_roof",
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục cơ khí bắt buộc: {req}")

    def test_06_zero_escalator_gear_overlaps_curved_horns_and_real_cliff_proportions(self):
        forbidden = ("fried_egg", "tenka", "fiora", "pha_", "scathach", "eldarin_soul", "forced_crystal", "person", "character")
        for name in self.names:
            low = name.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, f"Vi phạm chống spoil trên node '{name}'")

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
        self.assertGreater(total, 80_000)
        self.assertLessEqual(total, 900_000, f"Vượt ngân sách 900k tam giác: {total}")

        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))
        for solid in (
            "CW_chassis_body",
            "CW_crescent_armor_main",
            "CW_crescent_armor_right",
            "CW_jade_lake_glass",
            "CW_wave_band_0",
            "CW_wave_band_1",
            "CW_wave_band_2",
            "CW_crescent_stele",
        ):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng va chạm vách/sàn hộp thép: {qa.get('gear_wall_overlaps')}")
        # Điểm (1): Toàn bộ thang cuốn + bậc thang cuốn KHÔNG BAO GIỜ giao cắt với bất kỳ bánh răng hay tầng xoay nào!
        self.assertEqual(qa.get("escalator_gear_overlaps"), [], f"Thang cuốn còn giao cắt bánh răng/tầng xoay: {qa.get('escalator_gear_overlaps')}")
        # Điểm (3): Cả 4 sừng đều là sừng mũi khoan cong đối xứng bậc 4 tuyệt đối!
        self.assertTrue(qa.get("all_four_horns_curved_augers"), "Cả 4 sừng phải là Sừng Mũi Khoan Cong")
        self.assertLessEqual(qa.get("horns_4fold_err_m", 1.0), 0.005, f"4 Sừng mũi khoan cong lệch đối xứng: {qa}")
        self.assertEqual(qa.get("open_horn_sections"), [], f"Có đốt sừng mũi khoan cong hở lưới: {qa.get('open_horn_sections')}")
        # Điểm (4): Vách giáp lưỡi liềm bám đúng tỷ lệ Bản thật, không cao nhọn chọc lên trời!
        self.assertLessEqual(qa.get("armor_max_z", 99.0), 10.2, f"Vách lưỡi liềm còn nhọn cao quá chuẩn Bản thật: {qa.get('armor_max_z')}")
        self.assertLessEqual(qa.get("armor_max_r_bay", 99.0), 22.8, f"Mũi vách lưỡi liềm chọc ra ngoài phạm vi Bản thật: {qa.get('armor_max_r_bay')}")
        self.assertGreaterEqual(qa.get("stele_front_facing_sw_dot", 0.0), 0.995, "Bia Trăng Khuyết quay sai hướng")


if __name__ == "__main__":
    unittest.main()
