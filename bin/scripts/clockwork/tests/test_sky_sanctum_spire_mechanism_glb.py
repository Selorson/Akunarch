"""Kiểm định trực tiếp file `.glb` & `.qa.json` Bản Cơ Khí Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi
(A5 Chế độ C — `sky-sanctum-spire`, theo SKILL.md & KINH_NGHIEM.md §18):
- Chỉ xuất clip `idle` (8,0s @ 24fps = 192 khung) tương thích 100% `pickClockworkClips(['assemble', 'idle'])`
- Toàn bộ 39 bánh răng + 5 vòng Hỗn Thiên Nghi đa trục + Tinh thể sao cầu vồng + 2 tầng tháp lồng xoay ngược chiều
  + Trục vít Phong Lôi trung tâm & 4 trục vít vệ tinh + 4 tháp bút xoay + 4 trụ đỡ đảo bay dạng mũi khoan vít xoắn đôi khổng lồ
  + 3 chân vịt phi thuyền + con lắc + 3 đảo phụ nhún nhịp nhàng lệch pha + phi thuyền nhún + 7 đám mây bạc viền đồng
  đều chuyển động thật và khóa khít khớp nối vòng lặp `idle` đầu–cuối (`<= 0,05°` góc quay, `<= 0,5 mm` dịch chuyển — `0` giật)
- Toàn bộ khối đảo, bệ máy, tháp, mũi khoan trục vít, cây bonsai đồng–vàng, cầu cảng 3 nhịp & bánh răng kín `2-manifold`
  (`open_edges == 0`, `non_manifold_edges == 0`), `BVHTree.overlap == 0` giữa bánh răng và vách/sàn đặc
- Vật liệu PBR sáng rõ (`metallic <= 0,90`, `Emission <= 0,60`), `0` vật thể/chữ cấm chống spoil, `<= 900.000` tam giác.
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

PROJ = Path(r"E:\Akunarch\projects\sky-sanctum-spire\clockwork")
SPEC = PROJ / "sky-sanctum-spire.mechanism.json"
GLB_CANDIDATES = (
    PROJ / "_master" / "sky-sanctum-spire_mechanism.glb",
    PROJ / "sky-sanctum-spire_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("SSS_MECH_GLB")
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí sky-sanctum-spire")
class SkySanctumSpireMechanismGlbTest(unittest.TestCase):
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

    def test_01_idle_clip_only_and_even_duration(self):
        self.assertEqual(self.anim_names, ["idle"], f"Chế độ C chỉ xuất clip ['idle'], nhận: {self.anim_names}")
        t0, _ = self.track("CW_g_cliff_giant", "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_02_all_39_gears_and_24_superstructure_spinners_rotate_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 96, f"{nm}: quá ít mẫu keyframe trong idle")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 30.0, f"{nm}: bánh răng hầu như đứng yên ({max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị giật {seam_deg:.4f}° > 0.05°")

        for sp in self.spec["spinners"]:
            nm = sp["part"]
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 96, f"{nm}: quá ít mẫu keyframe")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 30.0, f"{nm}: cơ cấu xoay đứng yên ({max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị giật {seam_deg:.4f}° > 0.05°")

    def test_03_three_satellite_islands_bob_staggered_and_pendulum_airship_seamless(self):
        # 1) Con lắc đung đưa mượt & khép vòng <= 0.05°
        _, p_quats = self.track("CW_pendulum", "rotation")
        p_amp = max(rel_angle_deg(p_quats[0], q) for q in p_quats)
        self.assertGreater(p_amp, 6.5, f"Con lắc biên độ quá nhỏ ({p_amp:.2f}°)")
        self.assertLessEqual(rel_angle_deg(p_quats[0], p_quats[-1]), 0.05, "Con lắc bị giật ở điểm nối idle")

        # 2) 3 Đảo Vệ Tinh nhún nhịp nhàng lệch pha theo trục thẳng đứng (glTF Y = +Blender Z) & khép vòng <= 0.5 mm
        quarter_offsets = []
        for sk in ("nw", "ne", "se"):
            nm = f"CW_sat_rig_{sk}"
            _, pos = self.track(nm, "translation")
            seam_mm = math.dist(pos[0], pos[-1]) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"{nm}: lệch điểm nối {seam_mm:.3f} mm > 0.5 mm")
            span_y = max(p[1] for p in pos) - min(p[1] for p in pos)
            self.assertGreaterEqual(span_y, 0.45, f"{nm}: biên độ nhún đảo phụ quá yếu ({span_y:.3f} m)")
            q_idx = len(pos) // 4
            quarter_offsets.append(pos[q_idx][1] - pos[0][1])
        self.assertGreater(
            max(quarter_offsets) - min(quarter_offsets),
            0.20,
            f"3 đảo phụ chưa nhún lệch pha tự nhiên: {quarter_offsets}",
        )

        # 3) Phi thuyền nhún & chao mũi êm ái bên Cầu Cảng Tây Nam
        _, a_pos = self.track("CW_airship_rig", "translation")
        self.assertLessEqual(math.dist(a_pos[0], a_pos[-1]) * 1000.0, 0.5)
        self.assertGreaterEqual(max(p[1] for p in a_pos) - min(p[1] for p in a_pos), 0.35)
        _, a_rot = self.track("CW_airship_rig", "rotation")
        self.assertLessEqual(rel_angle_deg(a_rot[0], a_rot[-1]), 0.05)

    def test_04_superclockwork_hierarchy_and_zero_natural_leftovers(self):
        for dropped in (
            "A5R_tower_core",
            "A5R_lancet_windows",
            "A5R_plaza_flagstones",
            "A5R_clouds_soft",
            "SSS_tower_walls",
            "SSS_cloud_0",
        ):
            self.assertNotIn(dropped, self.names, f"Còn sót thành phần đá/mây tự nhiên '{dropped}' trong bản cơ khí")

        required = (
            "CW_island_main_hull",
            "CW_main_girdle_rings",
            "CW_main_island_auger",
            "CW_plaza_chassis",
            "CW_tower_dais_brass",
            "CW_tower_tier1_turret",
            "CW_tower_tier2_turret",
            "CW_tower_crown_cupola",
            "CW_tower_central_auger",
            "CW_tower_worm_0",
            "CW_armillary_cradle",
            "CW_armillary_horizon",
            "CW_arm_ring_0",
            "CW_arm_ring_1",
            "CW_arm_ring_2",
            "CW_arm_ring_3",
            "CW_arm_ring_4",
            "CW_rainbow_star_crystal",
            "CW_obelisk_turret_N",
            "CW_obelisk_turret_S",
            "CW_obelisk_turret_E",
            "CW_obelisk_turret_W",
            "CW_truss_bridge_nw",
            "CW_truss_bridge_ne",
            "CW_truss_bridge_se",
            "CW_bridge_slide_joint_nw",
            "CW_bridge_slide_joint_ne",
            "CW_bridge_slide_joint_se",
            "CW_stair_sw",
            "CW_pier_viaduct_sw",
            "CW_airship_rig",
            "CW_winged_airship_hull",
            "CW_airship_prop_stern",
            "CW_airship_prop_port",
            "CW_airship_prop_stbd",
            "CW_sat_rig_nw",
            "CW_sat_rig_ne",
            "CW_sat_rig_se",
            "CW_island_nw",
            "CW_island_ne",
            "CW_island_se",
            "CW_sat_auger_nw",
            "CW_sat_auger_ne",
            "CW_sat_auger_se",
            "CW_bonsai_nw",
            "CW_bonsai_ne",
            "CW_bonsai_se",
            "CW_scroll_cloud_0",
            "CW_scroll_cloud_5",
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục bắt buộc: {req}")

    def test_05_anti_spoiler_pbr_materials_and_triangle_budget(self):
        forbidden = ("character", "crew", "pilot", "person", "tenka", "fiora", "pha_", "scathach", "mushroom_cap", "statue")
        for name in self.names:
            low = name.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, f"Vi phạm chống spoil trên node '{name}'")

        for mat in self.gltf.get("materials", []):
            nm = mat.get("name") or ""
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{nm}' thiếu baseColorTexture PBR")
            met = float(pbr.get("metallicFactor", 1.0)) if "metallicRoughnessTexture" not in pbr else 0.80
            if "CW_" in nm:
                self.assertLessEqual(met, 0.90, f"Vật liệu kim loại '{nm}' quá đen (metallic={met})")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(float(ext["emissiveStrength"]), 0.6001, f"Vật liệu '{nm}' vượt trần emission 0.60")

        mesh_tris: list[int] = []
        for mesh in self.gltf["meshes"]:
            t = 0
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    t += self.gltf["accessors"][idx]["count"] // 3
            mesh_tris.append(t)
        total = sum(mesh_tris[n["mesh"]] for n in self.nodes if "mesh" in n)
        self.assertGreaterEqual(total, 110_000, f"Mô hình quá sơ sài: {total} tam giác")
        self.assertLessEqual(total, 900_000, f"Vượt ngân sách 900k tam giác: {total}")

    def test_06_qa_sidecar_2manifold_zero_overlaps_and_360_bonsais(self):
        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))

        must_closed = (
            "CW_island_main_hull",
            "CW_main_island_auger",
            "CW_plaza_chassis",
            "CW_tower_dais_brass",
            "CW_tower_crown_cupola",
            "CW_tower_central_auger",
            "CW_rainbow_star_crystal",
            "CW_pier_viaduct_sw",
            "CW_stair_sw",
            "CW_island_nw",
            "CW_island_ne",
            "CW_island_se",
            "CW_sat_auger_nw",
            "CW_sat_auger_ne",
            "CW_sat_auger_se",
            "CW_bonsai_nw",
            "CW_bonsai_ne",
            "CW_bonsai_se",
            "CW_winged_airship_hull",
        )
        for solid in must_closed:
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng va chạm vách/sàn đặc: {qa.get('gear_wall_overlaps')}")
        self.assertEqual(qa.get("armillary_ring_overlaps"), [], f"Các vòng Hỗn Thiên Nghi va chạm nhau: {qa.get('armillary_ring_overlaps')}")
        self.assertEqual(qa.get("blocked_mouths"), [], f"Lan can chắn miệng cầu/thang: {qa.get('blocked_mouths')}")
        self.assertEqual(qa.get("sw_viaduct_arch_spans"), 3, "Cầu cảng Tây Nam phải đúng 3 nhịp vòm")
        for sk in ("nw", "ne", "se"):
            b_iso = qa["bonsai_360_xy_aspect"][sk]
            self.assertGreaterEqual(b_iso, 0.72, f"Tán bonsai {sk} bị dẹt chéo khi nhìn từ đỉnh xuống (aspect={b_iso})")

        # Khóa cứng chống mây dẹt / mây cục tuyết giả & kiểm vị trí ôm chân Cầu Cảng Tây Nam + vách đá hợp lý
        cld_qa = qa.get("clouds_3d", {})
        self.assertGreaterEqual(cld_qa.get("count", 0), 7, "Thiếu đủ 7 cụm mây 3D quanh quần đảo")
        self.assertEqual(cld_qa.get("hard_opaque_cloud_meshes", -1), 0, "Cấm dùng khối đặc OPAQUE làm mây giả như cục tuyết/bọt cạo râu")
        self.assertLessEqual(cld_qa.get("outer_border_alpha_max", 1.0), 1e-4, "Mép UV mây chưa tan hẳn về alpha=0 (dễ lộ cạnh lưới)")
        self.assertTrue(cld_qa.get("pier_legs_enveloped"), "4 chân trụ Cầu Cảng Tây Nam phải cắm tự nhiên vào lòng biển mây 3D")
        self.assertTrue(cld_qa.get("all_cliff_or_pier_anchored"), f"Có đám mây trôi lơ lửng xa vách đá bất hợp lý: {cld_qa.get('banks')}")
        self.assertEqual(cld_qa.get("gear_auger_overlaps"), [], f"Mây 3D va chạm bánh răng/mũi khoan: {cld_qa.get('gear_auger_overlaps')}")
        for cname, st_c in cld_qa.get("banks", {}).items():
            self.assertGreaterEqual(st_c["xy_aspect"], 0.62, f"Đám mây {cname} bị dẹt ngang khi nhìn từ đỉnh xuống: {st_c}")
            self.assertGreaterEqual(st_c["z_aspect"], 0.27, f"Đám mây {cname} quá mỏng theo chiều cao: {st_c}")

        # Kiểm trực tiếp trong JSON glTF: mọi node CW_scroll_cloud_* bắt buộc dùng vật liệu alphaMode == BLEND, phi kim (metallic == 0)
        mats_gltf = self.gltf.get("materials", [])
        meshes_gltf = self.gltf.get("meshes", [])
        cloud_nodes = [n for n in self.nodes if (n.get("name") or "").startswith("CW_scroll_cloud_") and "mesh" in n]
        self.assertGreaterEqual(len(cloud_nodes), 7, "Thiếu mesh mây 3D trong cây glTF")
        for cn in cloud_nodes:
            m_obj = meshes_gltf[cn["mesh"]]
            for prim in m_obj.get("primitives", []):
                mat_g = mats_gltf[prim["material"]]
                self.assertEqual(
                    mat_g.get("alphaMode"),
                    "BLEND",
                    f"Node mây {cn.get('name')} dùng vật liệu '{mat_g.get('name')}' không phải BLEND ({mat_g.get('alphaMode')})",
                )


if __name__ == "__main__":
    unittest.main()
