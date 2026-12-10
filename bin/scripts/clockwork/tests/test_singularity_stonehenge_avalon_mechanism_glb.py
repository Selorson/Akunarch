r"""Kiểm định trực tiếp file `.glb` & `.qa.json` Bản Cơ Khí Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge
(E7 Chế độ C — `singularity-stonehenge-avalon`):
- Có đúng clip `idle` chu kỳ chẵn (8,0s @ 24fps), toàn bộ bánh răng 5 vùng + đại vành bánh răng đồng dưới Vòng Cự Thạch + 8 trục vít xoắn & 8 trụ cự thạch nâng hạ nhịp nhàng + 2 vòng cổ tự đối quay + con lắc + tinh thể lam ngọc đều chuyển động mượt
- Khóa khít khớp nối vòng lặp `idle` đầu–cuối (`<= 0,05°` cho góc quay, `<= 0,5 mm` cho dịch chuyển — `0` giật)
- Kế thừa tinh hoa Bản thật v3: cấu trúc cự thạch khảo cổ Salisbury (xà liên hoàn 3–4 trụ, cổng đôi lẻ, trụ nghiêng, trụ cụt, phiến cự thạch đổ nằm), mái chữ A chuẩn (`inverted_roofs == []`), mái vảy đồng nhà tròn tĩnh 100% (`Zero Blooming Petals`, L3) có ô khoét lộ bánh răng xoay
- Đại Thụ Sồi Avalon cơ khí (`e7c_avalon_bronze_oak.glb`) tròn đầy `360°` (`canopy_xy_aspect ∈ [0,86..1,16]`), `0` cành ống phụ lơ lửng (`aux_branch_tubes == 0`), `0` hở gầm rễ, `0` xuyên vòm kính
- Mọi khối đặc kín `2-manifold` (`open_edges == 0, non_manifold_edges == 0`), `gear_wall_overlaps == []`, `dynamic_bob_overlaps == []`
- Bảo toàn tuyệt đối 100% SHA-256 của Bản thật (`singularity-stonehenge-avalon.glb` & ảnh preview Bản thật)!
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
for _p in (str(HERE.parent), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from test_mechanism_glb import accessor, read_glb  # noqa: E402

PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-stonehenge-avalon")
PROJ = PROJ_DIR / "clockwork"
PROJ_JSON = PROJ_DIR / "project.akun.json"
SPEC = PROJ / "singularity-stonehenge-avalon.mechanism.json"
REAL_GLB = PROJ / "singularity-stonehenge-avalon.glb"
REAL_PREV = PROJ / "singularity-stonehenge-avalon_preview_1080p.png"

REAL_GLB_LOCKED_SHA256 = "97e1830373960f164088c0b33ac4a72b760c5582226dcc9fda48b35a46da884c"
REAL_PREV_LOCKED_SHA256 = "dc2f19ad3c9cdfe8547568870f1023c9b8d211ee701489eedad459f33f7e12ed"

GLB_CANDIDATES = (
    PROJ / "_master" / "singularity-stonehenge-avalon_mechanism.glb",
    PROJ / "singularity-stonehenge-avalon_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("STONEHENGE_AVALON_MECH_GLB")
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


def _mat(nd):
    if "matrix" in nd:
        m = nd["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    tx, ty, tz = nd.get("translation", [0, 0, 0])
    qx, qy, qz, qw = nd.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = nd.get("scale", [1, 1, 1])
    r = [
        [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
        [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
        [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)],
    ]
    return [
        [r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, tx],
        [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, ty],
        [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, tz],
        [0, 0, 0, 1],
    ]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def world_node_mats(g: dict) -> dict:
    node_mats = {}

    def walk(i, pm):
        nd = g["nodes"][i]
        m = _mul(pm, _mat(nd))
        nm = nd.get("name", "")
        if nm:
            node_mats[nm] = m
        for c in nd.get("children", []):
            walk(c, m)

    eye = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, eye)
    return node_mats


def material_emission_strength(mat_dict: dict) -> float:
    ef = mat_dict.get("emissiveFactor", [0.0, 0.0, 0.0])
    base_e = max(float(c) for c in ef) if ef else 0.0
    ext = (mat_dict.get("extensions") or {}).get("KHR_materials_emissive_strength") or {}
    mult = float(ext.get("emissiveStrength", 1.0))
    return base_e * mult


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí singularity-stonehenge-avalon")
class SingularityStonehengeAvalonMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.qa_path = cls.glb_path.with_suffix(".qa.json")
        cls.gltf, cls.bin = read_glb(cls.glb_path)
        cls.spec = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.nodes = cls.gltf["nodes"]
        cls.names = [n.get("name") or "" for n in cls.nodes]
        cls.node_mats = world_node_mats(cls.gltf)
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
        t0, _ = self.track("CW_g_henge_giant_ring", "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_02_all_gears_and_giant_under_henge_ring_animate_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 48, f"{nm}: quá ít mẫu keyframe trong idle")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: bánh răng hầu như đứng yên (max_ang={max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị lệch {seam_deg:.4f}° > 0.05°")

        _, q_giant = self.track("CW_g_henge_giant_ring", "rotation")
        _, q_upper = self.track("CW_g_henge_upper_ring", "rotation")
        k8 = max(1, len(q_giant) // 8)
        a_giant = signed_angle_about_gltf_y_deg(q_giant[0], q_giant[k8])
        a_upper = signed_angle_about_gltf_y_deg(q_upper[0], q_upper[k8])
        self.assertGreater(abs(a_giant), 15.0)
        self.assertGreater(abs(a_upper), 15.0)
        self.assertLess(a_giant * a_upper, 0.0, "Đại vành bánh răng đồng và vành trên dưới Vòng Cự Thạch phải quay ngược chiều!")

    def test_03_eight_screw_lifting_monoliths_and_lead_screws_seamless(self):
        screws = self.spec["lead_screws"]
        monoliths = self.spec["screw_monoliths"]
        self.assertGreaterEqual(len(screws), 8)
        mid_ys = []
        for sc, mn in zip(screws, monoliths):
            ls_nm = sc["id"]
            _, lq = self.track(ls_nm, "rotation")
            self.assertGreater(max(rel_angle_deg(lq[0], q) for q in lq[1:-1]), 25.0, f"{ls_nm} không tự xoay")
            self.assertLessEqual(rel_angle_deg(lq[0], lq[-1]), 0.05, f"{ls_nm} giật ở điểm nối idle")

            mn_nm = mn["id"]
            _, tr = self.track(mn_nm, "translation")
            ys = [p[1] for p in tr]
            stroke = max(ys) - min(ys)
            self.assertGreaterEqual(stroke, 0.90, f"Trụ cự thạch trục vít {mn_nm} nâng hạ quá yếu (stroke={stroke:.3f} m < 0,90 m)")
            seam_mm = math.dist(tr[0], tr[-1]) * 1000.0
            self.assertLessEqual(seam_mm, 0.5, f"{mn_nm} bị giật vị trí ở điểm nối idle ({seam_mm:.3f} mm > 0,5 mm)")
            mid_ys.append(ys[len(ys) // 5] - ys[0])

        # Kiểm tra các trụ đá nâng hạ lệch pha nhịp nhàng (không đồng loạt nhấc cùng 1 pha cứng nhắc)
        self.assertGreater(max(mid_ys) - min(mid_ys), 0.35, "Các trụ đá trục vít thiếu độ lệch pha sóng nhịp nhàng!")

    def test_04_counter_rotating_rune_rings_pendulum_and_crystal_seamless(self):
        _, q_ro = self.track("CW_outer_rune_rotor", "rotation")
        _, q_rw = self.track("CW_ward_star_rotor", "rotation")
        _, q_ri = self.track("CW_sanctum_rune_rotor", "rotation")
        k8 = max(1, len(q_ro) // 8)
        a_ro = signed_angle_about_gltf_y_deg(q_ro[0], q_ro[k8])
        a_rw = signed_angle_about_gltf_y_deg(q_rw[0], q_rw[k8])
        a_ri = signed_angle_about_gltf_y_deg(q_ri[0], q_ri[k8])
        self.assertLess(a_ro * a_rw, 0.0, "Vòng cổ tự ngoài và vòng sao kỷ hà đại kết giới phải quay ngược chiều nhau")
        self.assertLess(a_rw * a_ri, 0.0, "Vòng sao kỷ hà 16 đỉnh và vòng sao kỷ hà 12 đỉnh nội đàn phải quay ngược chiều nhau")
        self.assertLessEqual(rel_angle_deg(q_ro[0], q_ro[-1]), 0.05)
        self.assertLessEqual(rel_angle_deg(q_rw[0], q_rw[-1]), 0.05)
        self.assertLessEqual(rel_angle_deg(q_ri[0], q_ri[-1]), 0.05)

        _, p_quats = self.track("CW_pendulum", "rotation")
        self.assertGreater(max(rel_angle_deg(p_quats[0], q) for q in p_quats), 5.5)
        self.assertLessEqual(rel_angle_deg(p_quats[0], p_quats[-1]), 0.05)

        _, cr_quats = self.track("CW_blue_crystal", "rotation")
        _, cr_pos = self.track("CW_blue_crystal", "translation")
        self.assertGreater(max(rel_angle_deg(cr_quats[0], q) for q in cr_quats[1:-1]), 25.0)
        self.assertLessEqual(rel_angle_deg(cr_quats[0], cr_quats[-1]), 0.05)
        self.assertLessEqual(math.dist(cr_pos[0], cr_pos[-1]) * 1000.0, 0.5)

    def test_05_salisbury_archaeological_stonehenge_and_a_frame_village(self):
        self.assertTrue(self.qa_path.is_file(), f"Thiếu file sidecar QA: {self.qa_path}")
        qa = json.loads(self.qa_path.read_text(encoding="utf-8"))

        required = (
            "CW_base_chassis",
            "CW_sanctum_turntable_deck",
            "CW_outer_rune_rotor",
            "CW_ward_star_rotor",
            "CW_sanctum_rune_rotor",
            "CW_chest_dais",
            "CW_copper_pipe_pedestal",
            "CW_octagon_chest",
            "CW_chest_lid",
            "CW_blue_crystal",
            "CW_avalon_oak",
            "CW_oak_bronze_buttresses",
            "CW_roundhouse_0",
            "CW_roundhouse_1",
            "CW_roundhouse_2",
            "CW_village_cottage_front",
            "CW_rect_house_0",
            "CW_rect_house_1",
            "CW_stone_well",
            "CW_small_shed",
            "CW_wooden_cart",
            "CW_fence_0",
            "CW_fence_1",
            "CW_fence_2",
            "CW_fence_3",
            "CW_south_cobble_path",
            "CW_flank_tree_0",
            "CW_flank_tree_1",
            "CW_flank_tree_2",
            "CW_gear_housings_and_arbors",
            "CW_blank_plaques",
            "CW_glass_dome",
            "CW_pendulum",
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục bắt buộc kế thừa từ Bản thật v3: {req}")

        sq = qa["stonehenge"]
        self.assertGreaterEqual(sq["sarsen_pillars"], 16)
        self.assertGreaterEqual(sq["outer_sarsen_pillars"], 20, "Thiếu Đại Vòng Cự Thạch Stonehenge Ngoại Vi 360° (21 trụ Sarsen)")
        self.assertGreaterEqual(sq["outer_lintels"], 10, "Thiếu 10 dầm xà ngang của Đại Vòng Cự Thạch Ngoại Vi 360°")
        self.assertGreaterEqual(sq["linked_lintel_runs_3plus"], 5, "Cần >= 5 dải xà đá liên hoàn >= 3 trụ trên cả 2 vòng Stonehenge")
        self.assertGreaterEqual(sq["fallen_megaliths"], 10, "Cần >= 10 phiến cự thạch đổ nằm khảo cổ Salisbury trên 2 vòng")
        self.assertGreaterEqual(sq["screw_lifting_monoliths"], 10, "Cần >= 10 trụ đá trục vít nâng hạ trên cả vòng trong & vòng ngoài")
        self.assertGreaterEqual(sq["giant_ring_protrusion_m"], 1.05, "Đại vành bánh răng dưới Vòng Cự Thạch bị bóng thềm che khuất!")

        vq = qa["village"]
        self.assertEqual(vq["inverted_roofs"], [], f"Phát hiện mái dốc bị lật chữ V thay vì chữ A (/\\): {vq['inverted_roofs']}")
        self.assertEqual(vq["floating_structures"], [], f"Công trình làng Celtic bị lơ lửng: {vq['floating_structures']}")
        self.assertLess(float(vq["max_village_house_r_m"]), float(sq["outer_henge_r_m"]) - 1.5, "Làng Celtic phải nằm gọn bên trong Đại Vòng Cự Thạch Ngoại Vi 360°!")

        # Luật L3: Mái vảy đồng & thân nhà tròn giữ TĨNH CỐ ĐỊNH 100% (chỉ bánh răng bên trong ô khoét mới quay!)
        animated_node_indices = {ch["target"]["node"] for ch in self.idle_anim.get("channels", [])}
        for nm in ("CW_roundhouse_0", "CW_roundhouse_1", "CW_roundhouse_2", "CW_village_cottage_front"):
            idx = self.names.index(nm)
            self.assertNotIn(idx, animated_node_indices, f"Vi phạm L3 Zero Blooming Petals: {nm} không được xòe/chuyển động!")

    def test_06_avalon_oak_360_full_zero_aux_tubes_and_inside_dome(self):
        qa = json.loads(self.qa_path.read_text(encoding="utf-8"))
        oq = qa["avalon_oak"]
        self.assertEqual(oq["source_glb"], "e7c_avalon_bronze_oak.glb")
        self.assertEqual(oq["open_edges"], 0)
        self.assertEqual(oq["non_manifold_edges"], 0)
        self.assertLess(oq["lean_deg"], 1.5, f"Đại Thụ Sồi Avalon cơ khí nghiêng >= 1,5°: {oq}")
        self.assertEqual(oq["aux_branch_tubes"], 0, "CẤM gắn ống cành phụ giả dễ lơ lửng!")
        self.assertEqual(oq["detached_islands"], 0)
        self.assertTrue(
            0.86 <= float(oq["canopy_xy_aspect"]) <= 1.16,
            f"Tán Đại Thụ Sồi bị dẹt chéo khi nhìn từ OVERHEAD 90°: aspect={oq['canopy_xy_aspect']}",
        )
        self.assertLessEqual(float(oq["max_root_gap_m"]), 0.0, f"Chân rễ Đại Thụ Sồi còn khe hở gầm: {oq}")
        self.assertEqual(oq["dome_penetration_verts"], 0, f"Tán sồi xuyên thủng vòm pha lê: {oq}")
        self.assertGreaterEqual(float(oq["min_dome_clearance_m"]), 0.30)

        cam_x, cam_z = math.sqrt(0.5), math.sqrt(0.5)
        m = self.node_mats["CW_avalon_oak"]
        fx, fy, fz = m[0][2], m[1][2], m[2][2]
        nrm = math.sqrt(fx * fx + fy * fy + fz * fz)
        self.assertGreater(nrm, 1e-5)
        dot_cam = (fx / nrm) * cam_x + (fz / nrm) * cam_z
        self.assertGreater(dot_cam, 0.85, f"Đại Thụ Sồi bị xoay lệch hốc bánh răng khỏi hướng Hero (dot={dot_cam:.3f})")

        self.assertEqual(qa["dome"]["scene_dome_penetration_objects"], [], f"Vật thể xuyên vòm pha lê: {qa['dome']}")

    def test_07_watertight_2manifold_solids_and_zero_static_or_dynamic_overlaps(self):
        qa = json.loads(self.qa_path.read_text(encoding="utf-8"))
        for solid in (
            "CW_base_chassis",
            "CW_sanctum_turntable_deck",
            "CW_chest_dais",
            "CW_copper_pipe_pedestal",
            "CW_octagon_chest",
            "CW_chest_lid",
            "CW_blue_crystal",
            "CW_oak_bronze_buttresses",
            "CW_gear_housings_and_arbors",
            "CW_dome_base_collar",
        ):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê 2-manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn biên hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("open_lead_screws"), [], f"Có trục vít không kín 2-manifold: {qa.get('open_lead_screws')}")
        self.assertEqual(qa.get("open_megaliths"), [], f"Có trụ/xà cự thạch không kín 2-manifold: {qa.get('open_megaliths')}")
        self.assertEqual(qa.get("open_houses"), [], f"Có nhà làng Celtic không kín 2-manifold: {qa.get('open_houses')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng/trục vít đâm xuyên sàn/tường/trụ: {qa.get('gear_wall_overlaps')}")
        self.assertEqual(qa.get("dynamic_bob_overlaps"), [], f"Trụ đá nâng hạ đâm xuyên ở đỉnh/đáy hành trình: {qa.get('dynamic_bob_overlaps')}")
        self.assertEqual(qa.get("out_of_envelope"), [], f"Chi tiết tràn khỏi đế Ø 72,5 m: {qa.get('out_of_envelope')}")

    def test_08_glass_cloche_dome_crystal_clear_blend_and_pbr_caps(self):
        qa = json.loads(self.qa_path.read_text(encoding="utf-8"))
        mats = {m.get("name", ""): m for m in self.gltf.get("materials", [])}
        self.assertIn("CW_glass_dome", mats)
        self.assertEqual(mats["CW_glass_dome"].get("alphaMode"), "BLEND")
        self.assertLessEqual(qa["dome"]["body_mean_alpha"], 0.045)
        self.assertGreaterEqual(qa["dome"].get("crown_rune_peak_alpha", 0.0), 0.14, "Thiếu vòng trận đồ 56 cổ tự & sao 12 cánh đỉnh vòm pha lê từ Bản thật v3!")
        self.assertEqual(qa["dome"]["shell_layers"], 1)

        for mname, mdict in mats.items():
            pbr = mdict.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{mname}' thiếu baseColorTexture PBR")
            if "metallicRoughnessTexture" not in pbr and mname.startswith("CW_"):
                self.assertLessEqual(float(pbr.get("metallicFactor", 0.8)), 0.90, f"{mname} metallic quá cao dễ đen hốc máy")
            strength = material_emission_strength(mdict)
            if "blue_crystal" in mname.lower():
                self.assertGreaterEqual(strength, 0.45)
                self.assertLessEqual(strength, 0.601, f"{mname} vượt trần emission 0.60: {strength}")
            else:
                self.assertLessEqual(strength, 0.421, f"{mname} vượt trần emission 0.42: {strength}")

    def test_09_triangle_budget_and_anti_spoiler(self):
        forbidden = (
            "arya", "fenrys", "portal", "teleport", "light_beam",
            "laser_beam", "scathach", "bloom", "petal",
        )
        for name in self.names:
            low = name.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, f"Vi phạm chống spoil / xẻ cánh hoa trên node '{name}'")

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

    def test_10_real_monument_100_percent_preserved_sha256(self):
        self.assertTrue(REAL_GLB.is_file(), "Mất file Bản thật singularity-stonehenge-avalon.glb!")
        self.assertTrue(REAL_PREV.is_file(), "Mất ảnh preview Bản thật singularity-stonehenge-avalon_preview_1080p.png!")
        self.assertEqual(
            hashlib.sha256(REAL_GLB.read_bytes()).hexdigest(),
            REAL_GLB_LOCKED_SHA256,
            "VI PHẠM NGHIÊM TRỌNG: File Bản thật singularity-stonehenge-avalon.glb đã bị thay đổi SHA-256!",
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
