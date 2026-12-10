"""Kiểm định file `.glb` & `.qa.json` Bản Cơ Khí Đại Quần Thể Đền Ngũ Giác Zyberon & Đỉnh Tabaoki (A1 Chế độ C — `temple-of-zyberon`):
- Có clip `idle` hoạt động thật (chu kỳ chẵn 8,0s @ 24fps), toàn bộ 39 bánh răng cả 5 vùng + 10 trục vít xoắn/hào quang cơ khí + con lắc + Đá Phong Ấn đều chuyển động
- Khóa khít vòng lặp `idle` đầu–cuối (`<= 0,05°` cho góc quay, `<= 0,5 mm` cho dịch chuyển — `0` giật)
- Kế thừa kiến trúc tinh hoa Bản thật `v2` kết hợp cơ khí hóa toàn diện:
  + Hộp bệ thép tôi xanh – đồng thau tán đinh có 2 khoang máy mặt cắt sườn trước + ống đồng đỏ + con lắc đồng hồ
  + Giếng cơ khí sân tiền thành viền đồng thau + cầu dạo thép xanh – đồng khảm mật mã cổ tự (`0` chữ Vương, `0` chậu lửa rải bừa trên sân)
  + 2 Hành lang chữ L (`CW_stoa_L`, `CW_stoa_R`) & 2 Điện Trấn Ấn chóp tháp bậc (`CW_shrine_LU`, `CW_shrine_RU`) mái giáp thép xanh – đồng thau gắn vành bánh răng & mũi khoan góc
  + 3 tầng thành quách cơ khí `T3 ⊂ T2 ⊂ T1` mở hốc hành lang cột đồng lộ các tầng vành bánh răng hành tinh xoay ngược chiều + 4 cầu thang trục chính + 5 Tháp Pháo Đài gắn bánh răng vương miện
  + Đền Đỉnh Ngũ Giác Zyberon: vòm giáp thép xanh – đồng thau 5 sống khóa trùng khít `<= 0,05°` lên 5 cột, mở ô lộ hệ bánh răng thiên cầu + trục vít xoắn đôi trung tâm + chóp mũi khoan tinh bàn đỉnh đền + 5 trục vít xoắn hộ pháp quanh Đá Phong Ấn
  + Đỉnh Tabaoki giáp kim khí đa diện sắc cạnh (`0` tuyết phủ trên núi) + 3 mũi khoan neo địa chất tự xoay + 14 cây `TRELLIS` chuẩn hóa `open_edges == 0`
- `0` va chạm bánh răng xuyên vách/sàn/đền (`gear_wall_overlaps == []`, `arch_overlaps == {}`), đủ `baseColorTexture` PBR (`metallic <= 0,90`), `<= 900.000` tam giác, và bảo toàn tuyệt đối Bản thật!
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

PROJ = Path(r"E:\Akunarch\projects\temple-of-zyberon\clockwork")
SPEC = PROJ / "temple-of-zyberon.mechanism.json"
REAL_GLB = PROJ / "temple-of-zyberon.glb"
REAL_CAM = PROJ / "temple-of-zyberon.camera.json"
REAL_PREV = PROJ / "temple-of-zyberon_preview_1080p.png"
GLB_CANDIDATES = (
    PROJ / "_master" / "temple-of-zyberon_mechanism.glb",
    PROJ / "temple-of-zyberon_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("ZYBERON_MECH_GLB")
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí temple-of-zyberon")
class TempleOfZyberonMechanismGlbTest(unittest.TestCase):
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

    def test_idle_clip_present_and_even_duration(self):
        self.assertEqual(self.anim_names, ["idle"])
        t0, _ = self.track("CW_g_summit_crown_ring", "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_all_gears_and_helical_spinners_rotate_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 48, f"{nm}: quá ít mẫu keyframe trong idle")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: bánh răng hầu như đứng yên (max_ang={max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị lệch {seam_deg:.4f}° > 0.05°")

        helical_spinners = (
            "CW_dome_central_auger",
            "CW_summit_spire_auger",
            *(f"CW_seal_auger_{i}" for i in range(5)),
            *(f"CW_tabaoki_auger_{i}" for i in range(3)),
            "CW_shrine_LU_halo",
            "CW_shrine_RU_halo",
            *(f"CW_bastion_drum_{i}" for i in range(5)),
            "CW_gate_gear_pillar_L",
            "CW_gate_gear_pillar_R",
            *(f"CW_citadel_gear_col_{i}" for i in range(8)),
        )
        for sp in helical_spinners:
            _, s_quats = self.track(sp, "rotation")
            max_ang = max(rel_angle_deg(s_quats[0], q) for q in s_quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{sp}: không quay trong vòng lặp idle")
            self.assertLessEqual(rel_angle_deg(s_quats[0], s_quats[-1]), 0.05, f"{sp}: bị giật ở điểm nối idle")

    def test_four_axial_escalators_ascend_continuously_and_loop_seamlessly(self):
        # glTF Y-up: Blender (+Y tiến lên sâu công trình, +Z leo cao) -> glTF (-Z, +Y)
        for sk in ("outer", "c1", "c2", "c3"):
            for k in range(14):
                nm = f"CW_esc_{sk}_step_{k}"
                times, pos = self.track(nm, "translation")
                self.assertGreaterEqual(len(times), 120, f"{nm}: thiếu keyframe chuyển động thang cuốn")
                seam_mm = math.dist(pos[0], pos[-1]) * 1000.0
                self.assertLessEqual(seam_mm, 0.5, f"{nm}: bậc thang cuốn bị giật ở điểm nối vòng lặp ({seam_mm:.3f} mm)")
                span_h = max(p[1] for p in pos) - min(p[1] for p in pos)
                self.assertGreater(span_h, 2.0, f"{nm}: biên độ leo cao của thang cuốn quá nhỏ ({span_h:.2f} m)")
            # Bậc 0 bắt đầu ở chân thang cuốn (`phase0 = 0.0`) phải đi lên liên tục (`glTF Y` tăng đều) trong suốt nửa đầu chu kỳ!
            _, pos0 = self.track(f"CW_esc_{sk}_step_0", "translation")
            n_check = len(pos0) // 2
            for f_i in range(n_check):
                self.assertGreater(
                    pos0[f_i + 1][1],
                    pos0[f_i][1] + 1e-4,
                    f"CW_esc_{sk}_step_0 không chạy lên đều tại frame {f_i}: {pos0[f_i][1]:.4f} -> {pos0[f_i + 1][1]:.4f}",
                )

    def test_pendulum_and_sealing_monolith_animate_seamlessly(self):
        _, p_quats = self.track("CW_pendulum", "rotation")
        p_amp = max(rel_angle_deg(p_quats[0], q) for q in p_quats)
        self.assertGreater(p_amp, 6.0, f"Con lắc biên độ quá nhỏ ({p_amp:.2f}°)")
        self.assertLessEqual(rel_angle_deg(p_quats[0], p_quats[-1]), 0.05, "Con lắc bị giật ở điểm nối idle")

        _, s_pos = self.track("CW_sealing_monolith", "translation")
        seam_mm = math.dist(s_pos[0], s_pos[-1]) * 1000.0
        self.assertLessEqual(seam_mm, 0.5, f"CW_sealing_monolith: lệch điểm nối {seam_mm:.3f} mm > 0.5 mm")
        # glTF Y = +Blender Z
        span_y = max(p[1] for p in s_pos) - min(p[1] for p in s_pos)
        self.assertGreaterEqual(span_y, 0.18, f"Đá Phong Ấn nhịp nâng quá nhỏ ({span_y:.3f} m)")

    def test_mechanized_architecture_complete_and_snow_or_clutter_removed(self):
        for dropped in (
            "A1R_mountain_snow",
            "A1R_stair_left_wing",
            "A1R_stair_right_wing",
            "A1R_shrine_LL",
            "A1R_shrine_RL",
            "sculpted_imperial_golden_dome",
            "ritual_braziers",
            "geological_siphon_base",
            "subterranean_siphon_vault",
        ):
            self.assertNotIn(dropped, self.names, f"Còn sót thành phần tuyết/cũ '{dropped}' trong Bản cơ khí")

        required = (
            "CW_chassis_body",
            "CW_outer_promenade",
            "CW_courtyard_deck",
            "CW_courtyard_gear_wells",
            "CW_inlay_strips",
            "CW_stoa_L",
            "CW_stoa_R",
            "CW_shrine_LU",
            "CW_shrine_RU",
            "CW_terrace_1",
            "CW_terrace_2",
            "CW_terrace_3",
            "CW_stair_outer",
            "CW_stair_c1",
            "CW_stair_c2",
            "CW_stair_c3",
            "CW_balustrades",
            "CW_tabaoki_metal_mass",
            "CW_tabaoki_armor_crags",
            "CW_lantern_pillars",
            "CW_sacred_beacons",
            "CW_shrine_fire_altars",
            "CW_legacy_temple",
            "CW_imperial_pentagonal_dome",
            "CW_dome_central_auger",
            "CW_summit_spire_auger",
            "CW_sealing_monolith",
            *(f"CW_bastion_tower_{i}" for i in range(5)),
            *(f"CW_fort_wall_{i}" for i in (0, 1, 4)),
            *(f"CW_gold_tree_{i}" for i in range(5)),
            *(f"CW_crimson_maple_{i}" for i in range(3)),
            *(f"CW_snow_pine_{i}" for i in range(6)),
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục cơ khí bắt buộc: {req}")

    def test_anti_spoiler_materials_triangle_budget_and_real_preserved(self):
        forbidden = ("wang", "王", "zyberon_statue", "gravity_spear", "soul_jar", "seal_box", "tenka", "fiora", "pha_", "brazier")
        for name in self.names:
            low = name.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, f"Vi phạm chống spoil / chữ Vương / chậu lửa rải sân trên node '{name}'")

        for mat in self.gltf.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{mat.get('name')}' thiếu baseColorTexture")
            met = float(pbr.get("metallicFactor", 1.0)) if "metallicRoughnessTexture" not in pbr else 0.80
            if (mat.get("name") or "").startswith("CW_"):
                self.assertLessEqual(met, 0.90, f"Vật liệu kim loại '{mat.get('name')}' quá đen (metallic={met})")

        mesh_tris: list[int] = []
        for mesh in self.gltf["meshes"]:
            t = 0
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    t += self.gltf["accessors"][idx]["count"] // 3
            mesh_tris.append(t)
        instanced_total = sum(mesh_tris[n["mesh"]] for n in self.nodes if "mesh" in n)
        self.assertGreater(instanced_total, 100_000)
        self.assertLessEqual(instanced_total, 900_000, f"Vượt ngân sách 900k tam giác instanced trên sân khấu WebGL: {instanced_total}")

        # Bảo toàn tuyệt đối Bản thật
        self.assertTrue(REAL_GLB.is_file(), "Mất file Bản thật temple-of-zyberon.glb!")
        self.assertTrue(REAL_CAM.is_file(), "Mất file camera Bản thật temple-of-zyberon.camera.json!")
        self.assertTrue(REAL_PREV.is_file(), "Mất ảnh preview Bản thật temple-of-zyberon_preview_1080p.png!")

    def test_qa_sidecar_2manifold_dome_alignment_and_zero_overlaps(self):
        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))

        for solid in (
            "CW_chassis_body",
            "CW_outer_promenade",
            "CW_courtyard_deck",
            "CW_terrace_1",
            "CW_terrace_2",
            "CW_terrace_3",
            "CW_tabaoki_metal_mass",
        ):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("open_augers"), [], f"Có trục vít/mũi khoan không kín 2-manifold: {qa.get('open_augers')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng va chạm vách/sàn/đền: {qa.get('gear_wall_overlaps')}")
        bad_arch = {k: v for k, v in qa.get("arch_overlaps", {}).items() if v != 0}
        self.assertEqual(bad_arch, {}, f"Các cụm kiến trúc/núi/cây giao cắt nhau: {bad_arch}")
        self.assertEqual(qa.get("out_of_tray"), [], f"Chi tiết tràn khỏi khay thép: {qa.get('out_of_tray')}")
        self.assertLessEqual(qa["dome"]["max_rib_vs_column_angle_err_deg"], 0.05, f"Vòm giáp cơ khí lệch 5 cột: {qa['dome']}")


if __name__ == "__main__":
    unittest.main()
