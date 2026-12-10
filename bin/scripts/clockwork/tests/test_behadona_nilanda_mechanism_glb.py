"""Kiểm định file `.glb` & `.qa.json` Bản Cơ Khí Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda
(A3 Chế độ C — `behadona-nilanda`):
- Có clip `idle` hoạt động thật (chu kỳ chẵn 8,0s @ 24fps), toàn bộ 33 bánh răng + 4 lớp sóng đồng–ngọc lam + thuyền đò mui đồng lồng ngọc
  + cặp mái chèo cơ khí + con lắc + các trụ mũi khoan/thượng tầng đều chuyển động mượt
- Khóa khít vòng lặp `idle` đầu–cuối (`<= 0,05°` cho góc quay, `<= 0,5 mm` cho dịch chuyển — `0` giật)
- Cơ khí hóa đồng bộ hộp bệ thép giác cạnh tán đinh + thanh răng đôi Đại Giang + Cầu Vòm thép xanh–đồng + Đình Thủy Tạ + 2 bến thép
  + Bảo Lầu 3 tầng lộ máy đồng hồ & mái giáp kim loại + 18+ cây phong tán tròn `360°` tự nhiên (`0` dẹt chéo, `0` rễ lơ lửng)
- Khối vỏ hộp, bậc thang, sóng đồng, bánh răng kín `2-manifold` (`open_edges == 0`, `non_manifold_edges == 0`), `BVHTree.overlap == 0`
- Bảo toàn tuyệt đối Bản thật (`behadona-nilanda.glb` & `behadona-nilanda_preview_1080p.png` trong `project.akun.json`),
  đủ `baseColorTexture` PBR (`metallic <= 0,90`), chống spoil và `<= 900.000` tam giác.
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

PROJ_DIR = Path(r"E:\Akunarch\projects\behadona-nilanda")
CW_DIR = PROJ_DIR / "clockwork"
SPEC = CW_DIR / "behadona-nilanda.mechanism.json"
AKUN_JSON = PROJ_DIR / "project.akun.json"
REAL_GLB = CW_DIR / "behadona-nilanda.glb"
REAL_PREVIEW = CW_DIR / "behadona-nilanda_preview_1080p.png"
GLB_CANDIDATES = (
    CW_DIR / "_master" / "behadona-nilanda_mechanism.glb",
    CW_DIR / "behadona-nilanda_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("BEHADONA_MECH_GLB")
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí behadona-nilanda")
class BehadonaNilandaMechanismGlbTest(unittest.TestCase):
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

    def test_real_monument_strictly_preserved(self):
        self.assertTrue(REAL_GLB.is_file(), f"Mất file Bản thật: {REAL_GLB}")
        self.assertTrue(REAL_PREVIEW.is_file(), f"Mất ảnh preview Bản thật: {REAL_PREVIEW}")
        akun = json.loads(AKUN_JSON.read_text(encoding="utf-8"))
        self.assertEqual(Path(akun["clockwork"]["glb_path"]).resolve(), REAL_GLB.resolve())
        self.assertEqual(Path(akun["clockwork"]["preview_render_path"]).resolve(), REAL_PREVIEW.resolve())

    def test_idle_clip_present_and_even_duration(self):
        self.assertEqual(self.anim_names, ["idle"])
        t0, _ = self.track("CW_g_river_drive_head", "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_all_gears_built_and_actively_rotating_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 48, f"{nm}: quá ít mẫu keyframe trong idle")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: bánh răng hầu như đứng yên (max_ang={max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị lệch {seam_deg:.4f}° > 0.05°")

    def test_waves_boat_oars_pendulum_and_spinners_animate_seamlessly(self):
        # 1) Con lắc đung đưa 0 giật
        _, p_quats = self.track("CW_pendulum", "rotation")
        self.assertGreater(max(rel_angle_deg(p_quats[0], q) for q in p_quats), 6.0)
        self.assertLessEqual(rel_angle_deg(p_quats[0], p_quats[-1]), 0.05)

        # 2) 4 dải sóng đồng–ngọc lam trượt dọc trục sông X (glTF X = +Blender X) xen kẽ lệch pha, khép vòng <= 0,5 mm
        wave_peaks = []
        for wi in range(4):
            _, w_pos = self.track(f"CW_wave_layer_{wi}", "translation")
            p0, p_end = w_pos[0], w_pos[-1]
            seam_mm = math.dist(p0, p_end) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"CW_wave_layer_{wi}: lệch điểm nối {seam_mm:.3f} mm > 0.5 mm")
            span_x = max(p[0] for p in w_pos) - min(p[0] for p in w_pos)
            self.assertGreaterEqual(span_x, 0.45, f"CW_wave_layer_{wi}: biên độ trượt sóng quá nhỏ ({span_x:.3f} m)")
            quarter_idx = len(w_pos) // 8
            wave_peaks.append(w_pos[quarter_idx][0] - p0[0])
        self.assertGreater(max(wave_peaks) - min(wave_peaks), 0.20, f"4 lớp sóng chưa trượt lệch pha: {wave_peaks}")

        # 3) Thuyền đò cơ khí đặt CHÍNH TÂM 100% trên cơ cấu giữa sông (`glTF Z = +12.40 m`), chạy từ đầu tới cuối sông rồi lặp lại + 4 mái chèo đều 2 bên
        _, b_pos = self.track("CW_dragon_canopy_boat", "translation")
        self.assertLessEqual(math.dist(b_pos[0], b_pos[-1]) * 1000.0, 0.5)
        rack_y_blender = float(next(g["center_m"][1] for g in self.spec["gears"] if g["id"] == "g_river_drive_head"))
        expected_gltf_z = -rack_y_blender
        for p in b_pos:
            self.assertAlmostEqual(
                p[2], expected_gltf_z, delta=0.05,
                msg=f"Thuyền bị lệch ngang khỏi cơ cấu giữa sông (glTF Z={p[2]:.3f} != {expected_gltf_z:.3f})",
            )
        span_boat_x = max(p[0] for p in b_pos) - min(p[0] for p in b_pos)
        self.assertGreaterEqual(span_boat_x, 34.0, f"Thuyền phải chạy xuyên suốt từ đầu tới cuối sông ({span_boat_x:.2f} m)")
        _, b_rot = self.track("CW_dragon_canopy_boat", "rotation")
        self.assertLessEqual(rel_angle_deg(b_rot[0], b_rot[-1]), 0.05)

        for oar_nm in ("CW_boat_oar_0", "CW_boat_oar_1", "CW_boat_oar_2", "CW_boat_oar_3"):
            _, o_rot = self.track(oar_nm, "rotation")
            self.assertGreater(max(rel_angle_deg(o_rot[0], q) for q in o_rot), 8.0)
            self.assertLessEqual(rel_angle_deg(o_rot[0], o_rot[-1]), 0.05)

        # 4) Trục trung tâm Bảo Lầu, chóp Tướng Luân Sorin & lõi tinh thể ngọc lồng đèn thuyền xoay mượt 0 giật
        spinners = (
            "CW_pagoda_spire_auger",
            "CW_pagoda_central_auger",
            "CW_boat_lantern_core",
        )
        for sp in spinners:
            _, s_quats = self.track(sp, "rotation")
            max_ang = max(rel_angle_deg(s_quats[0], q) for q in s_quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{sp}: không quay trong vòng lặp idle")
            self.assertLessEqual(rel_angle_deg(s_quats[0], s_quats[-1]), 0.05, f"{sp}: giật ở điểm nối idle")

    def test_unified_moving_walkway_escalator_and_river_chain_loop_seamlessly(self):
        # 1) Bỏ hẳn miếng trượt vàng lẻ `CW_promenade_runner_*`; toàn bộ mặt đường đi bộ & Cầu Vòm chạy liền 1 vòng khép kín
        #    gồm `148` tấm bậc đồng bộ `CW_belt_tread_0..147` (phẳng sân bay trên hai bờ, tự động lên bậc ngang thang cuốn trên Cầu Vòm)!
        self.assertEqual([n for n in self.names if n.startswith("CW_promenade_runner_")], [])
        belt_treads = [n for n in self.names if n.startswith("CW_belt_tread_")]
        self.assertEqual(len(belt_treads), 148, f"Hệ băng chuyền đi bộ & thang cuốn cầu cần đủ 148 tấm bậc đồng bộ: {len(belt_treads)}")
        for nm in belt_treads:
            _, pos = self.track(nm, "translation")
            _, rot = self.track(nm, "rotation")
            self.assertLessEqual(math.dist(pos[0], pos[-1]) * 1000.0, 0.5, f"{nm}: giật dịch chuyển điểm nối băng chuyền")
            self.assertLessEqual(rel_angle_deg(rot[0], rot[-1]), 0.05, f"{nm}: giật góc quay điểm nối băng chuyền")
            self.assertGreaterEqual(max(p[1] for p in pos), 6.10, f"{nm}: bậc thang cuốn không leo qua đỉnh Cầu Vòm")
            span_ns = max(p[2] for p in pos) - min(p[2] for p in pos)
            self.assertGreaterEqual(span_ns, 35.0, f"{nm}: băng chuyền chưa chạy thông từ bờ Nam vòng quanh Bảo Lầu ({span_ns:.2f} m)")

        # 2) Dây Xích Con Lăn Đồng Trung Tâm Giữa Sông: 1 vòng nguyên 48 cụm chạy chính tâm `glTF Z = +12.40 m`
        rack_y_blender = float(next(g["center_m"][1] for g in self.spec["gears"] if g["id"] == "g_river_drive_head"))
        expected_gltf_z = -rack_y_blender
        chain_links = [n for n in self.names if n.startswith("CW_river_chain_")]
        self.assertEqual(len(chain_links), 48, f"Cơ cấu sông cần đủ 48 cụm mắt xích 1 vòng nguyên: {len(chain_links)}")
        for nm in chain_links:
            _, pos = self.track(nm, "translation")
            self.assertLessEqual(math.dist(pos[0], pos[-1]) * 1000.0, 0.5, f"{nm}: giật dịch chuyển xích sông")
            span_x = max(p[0] for p in pos) - min(p[0] for p in pos)
            self.assertGreaterEqual(span_x, 40.0, f"{nm}: mắt xích sông không chạy suốt chiều dài sông ({span_x:.2f} m)")
            self.assertAlmostEqual(pos[0][2], expected_gltf_z, delta=0.05)
            node_idx = self.names.index(nm)
            has_rot = any(
                c["target"].get("node") == node_idx and c["target"].get("path") == "rotation"
                for c in self.idle_anim["channels"]
            )
            if has_rot:
                _, rot = self.track(nm, "rotation")
                self.assertLessEqual(rel_angle_deg(rot[0], rot[-1]), 0.05, f"{nm}: giật góc quay xích sông")

    def test_horological_architecture_and_360_maple_forest_present(self):
        for natural_dropped in (
            "A3R_tray_base",
            "A3R_river_water",
            "A3R_south_terrain",
            "A3R_north_east_terrain",
            "A3R_mountain_crags",
        ):
            self.assertNotIn(natural_dropped, self.names, f"Còn sót địa hình đất/nước tự nhiên '{natural_dropped}'")

        required = (
            "CW_chassis_body",
            "CW_faceted_buttresses",
            "CW_river_rack_beam",
            "CW_boat_cam_linkage",
            "CW_wave_layer_0",
            "CW_wave_layer_1",
            "CW_wave_layer_2",
            "CW_wave_layer_3",
            "CW_dragon_canopy_boat",
            "CW_boat_lantern_core",
            "CW_arch_bridge",
            "CW_ferry_pavilion",
            "CW_ferry_pavilion_roof",
            "CW_south_dock",
            "CW_east_dock",
            "CW_bastion_t1",
            "CW_bastion_t2",
            "CW_walkways_and_rails",
            "CW_pagoda_l1",
            "CW_pagoda_l2",
            "CW_pagoda_l3",
            "CW_pagoda_roof_l1",
            "CW_pagoda_roof_l2",
            "CW_pagoda_roof_l3",
            "CW_pagoda_spire_auger",
            "CW_pagoda_central_auger",
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục cơ khí bắt buộc: {req}")

        maple_nodes = [n for n in self.names if n.startswith("CW_maple_")]
        self.assertGreaterEqual(len(maple_nodes), 18, f"Quần thể rừng phong cần >= 18 cây: {len(maple_nodes)}")
        lantern_nodes = [n for n in self.names if n.startswith("CW_lantern_")]
        self.assertGreaterEqual(len(lantern_nodes), 9, f"Cần đủ >= 9 đèn trụ đồng-thép: {len(lantern_nodes)}")

    def test_anti_spoiler_materials_and_triangle_budget(self):
        forbidden = ("tenka", "fiora", "pha_", "scathach", "okita", "person", "human", "character", "forced_crystal")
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
        self.assertGreater(total, 120_000)
        self.assertLessEqual(total, 900_000, f"Vượt ngân sách 900k tam giác: {total}")

    def test_qa_sidecar_2manifold_zero_overlaps_and_360_canopies(self):
        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))

        for solid in (
            "CW_chassis_body",
            "CW_faceted_buttresses",
            "CW_river_rack_beam",
            "CW_bastion_t1",
            "CW_bastion_t2",
            "CW_wave_layer_0",
            "CW_wave_layer_1",
            "CW_wave_layer_2",
            "CW_wave_layer_3",
        ):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng va chạm vách/sàn hộp thép: {qa.get('gear_wall_overlaps')}")
        self.assertEqual(qa.get("out_of_chassis_trees"), [], f"Có gốc cây lòi ra ngoài thềm hộp thép: {qa.get('out_of_chassis_trees')}")
        self.assertGreaterEqual(qa.get("maple_min_xy_aspect", 0.0), 0.78, "Tán cây phong bị dẹt chéo trên mặt bằng OVERHEAD")


if __name__ == "__main__":
    unittest.main()
