"""Kiểm định file `.glb` & `.qa.json` Bản Cơ Khí Đền Thần Đạo Ngoại Ô Kyoto (E3 Chế độ C — `singularity-kyoto-sanctuary`):
- Có clip `idle` hoạt động thật (chu kỳ chẵn 8,0s @ 24fps), toàn bộ bánh răng cả 3 khoang + con lắc + 3 lớp sóng đồng + thuyền gỗ đều chuyển động
- Khóa khít vòng lặp `idle` đầu–cuối (`<= 0,05°` cho góc quay, `<= 0,5 mm` cho dịch chuyển — `0` giật)
- Kế thừa kiến trúc tinh xảo từ Bản thật (`KY_haiden`, `KY_haiden_roof`, `KY_haiden_karahafu`, `KY_pagoda`, `KY_belfry_roof`,
  `KY_chozuya_frame`, `KY_torii_frame`, `KY_bridge_frame`, `KY_boat_hull`, `KY_maple_trunk_solid`, `KY_maple_on_rock_mesh`, `KY_bamboo_grove_left`, 3 `KY_toro_lantern_*`)
- Bỏ đất cắt / tường đá / nước tự nhiên / đồi rêu sau, thay bằng hộp bệ thép xám đen tán đinh viền đồng `2-manifold` (`metallic <= 0,90` sáng rõ),
  3 ống đồng đỏ uốn bậc + đai kẹp, cầu thang 14 bậc trước, bệ bậc thang cơ khí + cầu thang phải lên Bảo tháp 5 tầng, 3 lớp sóng đồng & cơ cấu đòn/cam thuyền
- `0` va chạm bánh răng xuyên sàn/vách đặc, gốc cây phong kín `360°`, chống spoil, đủ `baseColorTexture` PBR và `<= 900.000` tam giác.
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

PROJ = Path(r"E:\Akunarch\projects\singularity-kyoto-sanctuary\clockwork")
SPEC = PROJ / "singularity-kyoto-sanctuary.mechanism.json"
GLB_CANDIDATES = (
    PROJ / "_master" / "singularity-kyoto-sanctuary_mechanism.glb",
    PROJ / "singularity-kyoto-sanctuary_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("KYOTO_MECH_GLB")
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí singularity-kyoto-sanctuary")
class SingularityKyotoSanctuaryMechanismGlbTest(unittest.TestCase):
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
        self.assertIn("idle", self.anim_names)
        # Không cần clip assemble phức tạp; nếu chỉ có ['idle'] thì sân khấu lặp vô tận ngay lập tức
        self.assertEqual(self.anim_names, ["idle"])
        t0, _ = self.track("CW_g_left_big_back", "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_all_gears_built_and_actively_rotating_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 48, f"{nm}: quá ít mẫu keyframe trong idle")
            # Biên độ quay giữa chu kỳ phải > 25° (chắc chắn bánh thực sự quay chứ không đứng im)
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: bánh răng hầu như đứng yên (max_ang={max_ang:.2f}°)")
            # Khớp nối đầu–cuối 0 giật (sai số <= 0,05°)
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị lệch {seam_deg:.4f}° > 0.05°")

    def test_pendulum_three_waves_and_boat_animate_seamlessly(self):
        # 1) Con lắc đung đưa & khép vòng 0 giật
        _, p_quats = self.track("CW_pendulum", "rotation")
        p_amp = max(rel_angle_deg(p_quats[0], q) for q in p_quats)
        self.assertGreater(p_amp, 6.0, f"Con lắc biên độ quá nhỏ ({p_amp:.2f}°)")
        self.assertLessEqual(rel_angle_deg(p_quats[0], p_quats[-1]), 0.05, "Con lắc bị giật ở điểm nối idle")

        # 2) 3 dải sóng đồng trượt nhịp nhàng xen kẽ (glTF Z = -Blender Y) & khép vòng <= 0,5 mm
        wave_peaks = []
        for wi in range(3):
            _, w_pos = self.track(f"CW_wave_layer_{wi}", "translation")
            p0, p_end = w_pos[0], w_pos[-1]
            seam_mm = math.dist(p0, p_end) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"CW_wave_layer_{wi}: lệch điểm nối {seam_mm:.3f} mm > 0.5 mm")
            span_z = max(p[2] for p in w_pos) - min(p[2] for p in w_pos)
            self.assertGreaterEqual(span_z, 0.40, f"CW_wave_layer_{wi}: biên độ trượt sóng quá nhỏ ({span_z:.3f} m)")
            quarter_idx = len(w_pos) // 8
            wave_peaks.append(w_pos[quarter_idx][2] - p0[2])
        # Các lớp sóng không trượt đồng pha cứng nhắc như 1 khối
        self.assertGreater(max(wave_peaks) - min(wave_peaks), 0.15, f"3 lớp sóng chưa trượt xen kẽ lệch pha: {wave_peaks}")

        # 3) Thuyền gỗ nhún nhẹ theo sóng (glTF Y = +Blender Z) & khép vòng <= 0,5 mm
        _, b_pos = self.track("KY_wooden_boat", "translation")
        b_seam_mm = math.dist(b_pos[0], b_pos[-1]) * 1000.0
        self.assertLessEqual(b_seam_mm, 0.5, f"KY_wooden_boat: lệch dịch chuyển đầu-cuối {b_seam_mm:.3f} mm")
        span_y = max(p[1] for p in b_pos) - min(p[1] for p in b_pos)
        self.assertGreaterEqual(span_y, 0.16, f"Thuyền nhún quá yếu ({span_y:.3f} m)")
        _, b_rot = self.track("KY_wooden_boat", "rotation")
        self.assertLessEqual(rel_angle_deg(b_rot[0], b_rot[-1]), 0.05, "Góc chao thuyền bị giật ở điểm nối idle")

    def test_real_architecture_inherited_and_natural_terrain_replaced(self):
        for dropped in (
            "KY_geo_soil_base",
            "KY_geo_strata_mid",
            "KY_ashlar_retaining_stones",
            "KY_river_water",
            "KY_rear_hill",
            "KY_moss_hill_peak_0",
            "KY_left_moss_mound",
            "KY_maple_aux_boughs",
        ):
            self.assertNotIn(dropped, self.names, f"Còn sót địa hình tự nhiên '{dropped}' trong bản cơ khí")

        required = (
            "CW_chassis_body",
            "CW_front_stair_14",
            "CW_copper_pipe_0",
            "CW_copper_pipe_1",
            "CW_copper_pipe_2",
            "CW_pipe_clamp_0",
            "CW_pagoda_podium",
            "CW_pagoda_stair_right",
            "CW_boat_cam_linkage",
            "CW_wave_layer_0",
            "CW_wave_layer_1",
            "CW_wave_layer_2",
            "KY_haiden",
            "KY_haiden_roof",
            "KY_haiden_karahafu",
            "KY_haiden_chidori",
            "KY_pagoda",
            "KY_pagoda_sorin",
            "KY_belfry_roof",
            "KY_belfry_bell",
            "KY_chozuya_frame",
            "KY_chozuya_basin",
            "KY_torii_frame",
            "KY_torii_shimenawa",
            "KY_bridge_frame",
            "KY_bridge_planks",
            "KY_boat_hull",
            "KY_maple_trunk_solid",
            "KY_maple_root_core",
            "KY_maple_boulder_cluster",
            "KY_maple_on_rock_mesh",
            "KY_bamboo_grove_left",
            "KY_toro_lantern_0",
            "KY_toro_lantern_1",
            "KY_toro_lantern_2",
            "CW_haiden_roof_drills",
            "CW_pagoda_sorin_auger",
            "CW_bamboo_auger_0",
            "CW_pagoda_turret_0",
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục bắt buộc: {req}")

        # Kiểm định cả 7 cây trúc mũi khoan vít xoắn, 5 tầng Bảo tháp & chóp Sorin mũi khoan đều quay mượt 0 giật trong idle
        for spinner in (
            *[f"CW_bamboo_auger_{i}" for i in range(7)],
            *[f"CW_pagoda_turret_{i}" for i in range(5)],
            "CW_pagoda_sorin_auger",
        ):
            _, s_quats = self.track(spinner, "rotation")
            max_ang = max(rel_angle_deg(s_quats[0], q) for q in s_quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{spinner}: không quay trong vòng lặp idle")
            self.assertLessEqual(rel_angle_deg(s_quats[0], s_quats[-1]), 0.05, f"{spinner}: bị giật ở điểm nối idle")

    def test_anti_spoiler_materials_and_triangle_budget(self):
        forbidden = ("okita", "souji", "kaito", "sword", "katana", "basket", "thung", "person", "human", "character", "statue")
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

    def test_qa_sidecar_2manifold_and_zero_overlaps(self):
        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))

        for solid in (
            "CW_chassis_body",
            "CW_front_stair_14",
            "CW_pagoda_podium",
            "CW_pagoda_stair_right",
            "CW_wave_layer_0",
            "CW_wave_layer_1",
            "CW_wave_layer_2",
            "KY_maple_root_core",
            "KY_maple_trunk_solid",
            "KY_maple_boulder_cluster",
        ):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng va chạm vách/sàn hộp thép: {qa.get('gear_wall_overlaps')}")
        self.assertEqual(qa.get("maple_360_gap_sectors"), [], f"Gốc cây phong còn khe hở gầm: {qa.get('maple_360_gap_sectors')}")


if __name__ == "__main__":
    unittest.main()
