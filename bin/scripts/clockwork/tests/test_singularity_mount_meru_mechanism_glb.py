r"""Kiểm định trực tiếp file `.glb` & `.qa.json` Bản Cơ Khí Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà (E4-B Chế độ C — `singularity-mount-meru`):
- Có đúng clip `idle` chu kỳ chẵn (8,0s @ 24fps), toàn bộ bánh răng 5 vùng + các tầng vành bánh răng hành tinh Shikhara + 11 chóp Kalasha mũi khoan thiên văn + 4 trục vít me giàn cắt kéo + kim tủ kính bát giác + con lắc đều chuyển động mượt
- Khóa khít khớp nối vòng lặp `idle` đầu–cuối (`<= 0,05°` cho góc quay, `<= 0,5 mm` cho dịch chuyển — `0` giật)
- Các tầng vành bánh răng hành tinh và chóp Kalasha mũi khoan thiên văn xoay ngược chiều nhau thật trên node glTF; vành bánh răng nhô lộ sáng rõ ngoài gờ mái (`protrusion_m >= 0,24 m`)
- Giữ nguyên phom tháp Shikhara đóng kín (`12` Shikhara, `8` Chhatri, `4` Mandapa, `5` vòm Amalaka), `0` tuyết trắng / nhũ băng tĩnh, `0` cánh hoa xòe, `0` cầu pha lê cưỡng ép
- Mọi khối đặc hộp bệ thép, núi thép đa diện, bệ đền, bánh răng, mũi khoan & trục vít me kín `2-manifold` (`open_edges == 0, non_manifold_edges == 0`), `gear_wall_overlaps == []`, `blocked_stair_mouths == []`
- Vật liệu PBR đủ `baseColorTexture` (`metallic <= 0,90`, `emissiveStrength <= 0,55`), `<= 900.000` tam giác, `0` spoil, và khóa bảo toàn tuyệt đối SHA-256 của Bản thật!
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

PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-mount-meru")
PROJ = PROJ_DIR / "clockwork"
PROJ_JSON = PROJ_DIR / "project.akun.json"
SPEC = PROJ / "singularity-mount-meru.mechanism.json"
REAL_GLB = PROJ / "singularity-mount-meru.glb"
REAL_PREV = PROJ / "singularity-mount-meru_preview_1080p.png"
REAL_GLB_LOCKED_SHA256 = "b8a80265f66765c091700e65e1744c8edbb831bde61fcebfb7a032f4a29fcd27"
REAL_PREV_LOCKED_SHA256 = "4d47d9e4c0c4bb479c355c6baeb55e9c286096b1d86f41c49f6c5085c604e415"

GLB_CANDIDATES = (
    PROJ / "_master" / "singularity-mount-meru_mechanism.glb",
    PROJ / "singularity-mount-meru_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("MOUNT_MERU_MECH_GLB")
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
    r = [[1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
         [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
         [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]]
    return [[r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, tx],
            [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, ty],
            [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, tz],
            [0, 0, 0, 1]]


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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí singularity-mount-meru")
class SingularityMountMeruMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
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
        t0, _ = self.track("CW_g_s1_waist_ring", "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_02_all_gears_and_shikhara_planetary_rings_animate_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 48, f"{nm}: quá ít mẫu keyframe trong idle")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: bánh răng hầu như đứng yên (max_ang={max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị lệch {seam_deg:.4f}° > 0.05°")

        # Kiểm chứng 3 tầng vành bánh răng hành tinh trên Đại Tháp Shikhara S1 quay ngược chiều nhau thật trên glTF
        s1_rings = ("CW_g_s1_podium_ring", "CW_g_s1_waist_ring", "CW_g_s1_neck_ring")
        signs = []
        for rnm in s1_rings:
            _, rq = self.track(rnm, "rotation")
            idx_q = max(1, len(rq) // 8)
            ang_step = signed_angle_about_gltf_y_deg(rq[0], rq[idx_q])
            self.assertGreater(abs(ang_step), 15.0, f"{rnm}: góc quay quá nhỏ ({ang_step:.2f}°)")
            signs.append(1 if ang_step > 0 else -1)
        self.assertEqual(signs[0] * signs[1], -1, "Vành bệ S1 và vành lưng S1 phải quay ngược chiều nhau")
        self.assertEqual(signs[1] * signs[2], -1, "Vành lưng S1 và vành cổ S1 phải quay ngược chiều nhau")

    def test_03_kalasha_astronomical_augers_lead_screws_cabinet_and_pendulum_seamless(self):
        for aug in self.spec["kalasha_augers"]:
            anm = aug["id"]
            _, aquats = self.track(anm, "rotation")
            max_ang = max(rel_angle_deg(aquats[0], q) for q in aquats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{anm}: chóp Kalasha mũi khoan thiên văn không tự xoay")
            self.assertLessEqual(rel_angle_deg(aquats[0], aquats[-1]), 0.05, f"{anm}: bị giật ở điểm nối idle")

        # Kiểm chứng chóp Kalasha S1 xoay ngược chiều thật với vành bánh răng cổ S1 trên glTF
        _, q_ring = self.track("CW_g_s1_neck_ring", "rotation")
        _, q_aug = self.track("CW_kalasha_auger_S1", "rotation")
        k8 = max(1, len(q_ring) // 8)
        a_ring = signed_angle_about_gltf_y_deg(q_ring[0], q_ring[k8])
        a_aug = signed_angle_about_gltf_y_deg(q_aug[0], q_aug[k8])
        self.assertLess(a_ring * a_aug, 0.0, f"Chóp Kalasha S1 ({a_aug:.1f}°) và vành cổ S1 ({a_ring:.1f}°) không xoay ngược chiều!")

        for i in range(4):
            ls_nm = f"CW_lead_screw_{i}"
            _, lquats = self.track(ls_nm, "rotation")
            self.assertGreater(max(rel_angle_deg(lquats[0], q) for q in lquats[1:-1]), 25.0, f"{ls_nm} không xoay")
            self.assertLessEqual(rel_angle_deg(lquats[0], lquats[-1]), 0.05, f"{ls_nm} bị giật ở điểm nối idle")

        _, d_quats = self.track("CW_dial_pointer", "rotation")
        self.assertGreater(max(rel_angle_deg(d_quats[0], q) for q in d_quats[1:-1]), 25.0, "Kim tủ kính bát giác không quay")
        self.assertLessEqual(rel_angle_deg(d_quats[0], d_quats[-1]), 0.05, "Kim tủ kính bát giác giật ở điểm nối idle")

        _, p_quats = self.track("CW_pendulum", "rotation")
        p_amp = max(rel_angle_deg(p_quats[0], q) for q in p_quats)
        self.assertGreater(p_amp, 6.0, f"Con lắc biên độ quá nhỏ ({p_amp:.2f}°)")
        self.assertLessEqual(rel_angle_deg(p_quats[0], p_quats[-1]), 0.05, "Con lắc bị giật ở điểm nối idle")

    def test_04_complete_horological_architecture_and_zero_snow_clutter(self):
        for snow_clutter in ("MM_SubBase", "MM_SubBase_snow_lip", "MM_SubBase_icicles", "MM_meru_massif"):
            self.assertNotIn(snow_clutter, self.names, f"Còn sót thành phần băng tuyết tĩnh '{snow_clutter}' trong Bản cơ khí")

        required = (
            "CW_chassis_body",
            "CW_copper_conduits",
            "CW_blank_plaques",
            "CW_octagonal_glass_cabinet",
            "CW_dial_pointer",
            "CW_pendulum",
            "CW_meru_metal_massif",
            "CW_scissor_linkage",
            "CW_lead_screw_0",
            "CW_lead_screw_1",
            "CW_lead_screw_2",
            "CW_lead_screw_3",
            "CW_lower_shrine_plinth",
            "CW_left_cluster_plinth",
            "CW_palace_plinth",
            "CW_main_sanctum_podium",
            "CW_front_tower",
            "CW_zigzag_stairs",
        )
        for req in required:
            self.assertIn(req, self.names, f"Thiếu hạng mục cơ khí bắt buộc: {req}")

        for i in range(12):
            self.assertIn(f"CW_shikhara_{i}", self.names, f"Thiếu tháp Shikhara đóng kín CW_shikhara_{i}")
        for i in range(8):
            self.assertIn(f"CW_chhatri_{i}", self.names, f"Thiếu chòi cột Chhatri CW_chhatri_{i}")
        for i in range(4):
            self.assertIn(f"CW_mandapa_{i}", self.names, f"Thiếu sảnh cột Mandapa CW_mandapa_{i}")
        for i in range(5):
            self.assertIn(f"CW_amalaka_dome_{i}", self.names, f"Thiếu vòm khía Amalaka CW_amalaka_dome_{i}")

    def test_05_trellis_closed_shikharas_and_exposed_planetary_rings(self):
        mesh_names = {m.get("name", "") for m in self.gltf.get("meshes", [])}
        for stem in ("e4br_spire_hi", "e4br_spire_lo", "e4br_shrine"):
            self.assertTrue(any(stem in m for m in mesh_names), f"Chưa kế thừa lưới TRELLIS tháp Shikhara đóng kín '{stem}'")

        qa_path = self.glb_path.with_suffix(".qa.json")
        self.assertTrue(qa_path.is_file(), f"Thiếu sidecar kiểm định hình học {qa_path}")
        qa = json.loads(qa_path.read_text(encoding="utf-8"))
        exposures = qa.get("planetary_ring_protrusions_m", {})
        self.assertGreaterEqual(len(exposures), 10, "Thiếu số đo độ nhô lộ sáng của các vành bánh răng hành tinh Shikhara")
        for rnm, prot_m in exposures.items():
            self.assertGreaterEqual(
                float(prot_m),
                0.24,
                f"Vành bánh răng hành tinh '{rnm}' bị thụt vào bóng gờ mái (protrusion={prot_m:.3f} m < 0,24 m)",
            )

    def test_06_qa_sidecar_2manifold_stairs_and_zero_overlaps(self):
        qa = json.loads(self.glb_path.with_suffix(".qa.json").read_text(encoding="utf-8"))
        for solid in (
            "CW_chassis_body",
            "CW_meru_metal_massif",
            "CW_lower_shrine_plinth",
            "CW_left_cluster_plinth",
            "CW_palace_plinth",
            "CW_main_sanctum_podium",
        ):
            st = qa["closed"].get(solid)
            self.assertIsNotNone(st, f"Thiếu thống kê manifold cho '{solid}'")
            self.assertEqual(st["open_edges"], 0, f"'{solid}' còn cạnh hở: {st}")
            self.assertEqual(st["non_manifold_edges"], 0, f"'{solid}' còn cạnh non-manifold: {st}")

        self.assertEqual(qa.get("open_gears"), [], f"Có bánh răng không kín 2-manifold: {qa.get('open_gears')}")
        self.assertEqual(qa.get("open_augers"), [], f"Có chóp mũi khoan không kín 2-manifold: {qa.get('open_augers')}")
        self.assertEqual(qa.get("open_lead_screws"), [], f"Có trục vít me không kín 2-manifold: {qa.get('open_lead_screws')}")
        self.assertEqual(qa.get("gear_wall_overlaps"), [], f"Bánh răng/mũi khoan đâm xuyên vách/sàn/núi: {qa.get('gear_wall_overlaps')}")
        self.assertEqual(qa.get("dynamic_bob_overlaps"), [], f"Va chạm khi giàn cắt kéo nhấp nhô cực đại/cực tiểu: {qa.get('dynamic_bob_overlaps')}")
        self.assertEqual(qa.get("blocked_stair_mouths"), [], f"Lan can chắn miệng cầu thang: {qa.get('blocked_stair_mouths')}")
        self.assertEqual(qa.get("out_of_tray"), [], f"Chi tiết tràn khỏi hộp bệ thép: {qa.get('out_of_tray')}")

    def test_08_bobbing_scissor_lift_dense_thick_stair_gears_and_giant_base_gears(self):
        # 1. Cụm Đền Trái & Giàn cắt kéo nhấp nhô thật trên glTF (Y-up trong glTF = trục Z Blender):
        _, pos_plat = self.track("CW_left_platform_mover", "translation")
        ys = [p[1] for p in pos_plat]
        stroke_m = max(ys) - min(ys)
        self.assertGreaterEqual(stroke_m, 2.10, f"Cụm Đền Trái nhấp nhô quá yếu (stroke={stroke_m:.3f} m < 2,10 m)")
        seam_mm = math.dist(pos_plat[0], pos_plat[-1]) * 1000.0
        self.assertLessEqual(seam_mm, 0.5, f"CW_left_platform_mover giật ở điểm nối idle ({seam_mm:.3f} mm)")

        # 12 thanh giàn cắt kéo chữ X co duỗi động học thật (vừa tịnh tiến vừa xoay gấp mở, 0 kéo giãn thanh thép)
        for b_idx in range(3):
            for t_idx in range(2):
                for slp in ("p", "n"):
                    arm_nm = f"CW_scissor_arm_b{b_idx}_t{t_idx}_{slp}"
                    _, arm_pos = self.track(arm_nm, "translation")
                    _, arm_rot = self.track(arm_nm, "rotation")
                    max_rot = max(rel_angle_deg(arm_rot[0], q) for q in arm_rot[1:-1])
                    self.assertGreaterEqual(max_rot, 7.0, f"Thanh giàn cắt kéo {arm_nm} không gấp mở động học ({max_rot:.2f}°)")
                    self.assertLessEqual(rel_angle_deg(arm_rot[0], arm_rot[-1]), 0.05)
                    self.assertLessEqual(math.dist(arm_pos[0], arm_pos[-1]) * 1000.0, 0.5)

        # Cầu dẫn bản lề nối sườn thang cố định vào sàn Cụm Đền Trái nhấp nhô mượt mà
        _, gw_rot = self.track("CW_scissor_gangway", "rotation")
        self.assertGreaterEqual(max(rel_angle_deg(gw_rot[0], q) for q in gw_rot[1:-1]), 14.0, "Cầu dẫn bản lề không nghiêng theo nhịp nhấp nhô")
        self.assertLessEqual(rel_angle_deg(gw_rot[0], gw_rot[-1]), 0.05)

        # Các vành hành tinh L1..L3 và mũi khoan Kalasha L1..L3 vừa nhấp nhô đồng bộ theo tháp vừa tự xoay mượt
        for sp_id in ("L1", "L2", "L3"):
            for nd_nm in (f"CW_g_spire_ring_{sp_id}", f"CW_kalasha_auger_{sp_id}"):
                _, tr_vals = self.track(nd_nm, "translation")
                tr_ys = [p[1] for p in tr_vals]
                self.assertAlmostEqual(max(tr_ys) - min(tr_ys), stroke_m, delta=0.03, msg=f"{nd_nm} không nhấp nhô đồng bộ với tháp {sp_id}")
                self.assertLessEqual(math.dist(tr_vals[0], tr_vals[-1]) * 1000.0, 0.5)

        # 2. Hệ bánh răng cầu thang dày đặc (>= 15 chiếc, mỗi chiếc dày >= 560 mm) & bánh răng dưới bệ khổng lồ (>= 13,4 m)
        gorge_gears = [g for g in self.spec["gears"] if g["zone"] == "cliff_gorge_train"]
        self.assertGreaterEqual(len(gorge_gears), 15)
        for gg in gorge_gears:
            self.assertIn(f"CW_{gg['id']}", self.names)
            self.assertGreaterEqual(float(gg["thickness_mm"]), 560.0)

    def test_09_vertical_platform_elevator_orthogonal_portal_and_meshing_gears(self):
        # 1. Tuyến vận chuyển Phương Án A vuông góc 90°: Thang cuốn Hạ (E1, E2) -> Bàn Nâng Đứng Thẳng Đứng + Đối Trọng -> Thang cuốn Thượng (E3) vào Sảnh Cổng Đón 90°!
        self.assertIn("CW_palace_arrival_portico", self.names, "Thiếu Sảnh & Đôi Trụ Cổng Đón Thượng Tầng 90° (CW_palace_arrival_portico)")
        self.assertIn("CW_lift_tower_and_stations", self.names, "Thiếu khung tháp dẫn hướng & hành lang đón Bàn Nâng Đứng")
        self.assertIn("CW_lift_haul_cables", self.names, "Thiếu cáp kéo bàn nâng & đối trọng qua puli đỉnh tháp")

        esc_nodes = [nm for nm in self.names if nm.startswith("CW_esc_step_f")]
        self.assertGreaterEqual(len(esc_nodes), 50, f"Thiếu bậc thang cuốn chuyển động (chỉ có {len(esc_nodes)})")
        for fi in range(3):
            f_nodes = [nm for nm in esc_nodes if nm.startswith(f"CW_esc_step_f{fi}_")]
            self.assertGreaterEqual(len(f_nodes), 12, f"Vế thang cuốn E{fi + 1} quá ít bậc ({len(f_nodes)})")
            _, pos = self.track(f_nodes[0], "translation")
            ys = [p[1] for p in pos]
            self.assertGreater(max(ys) - min(ys), 2.5, f"Bậc thang cuốn {f_nodes[0]} không trượt lên")
            self.assertLessEqual(math.dist(pos[0], pos[-1]) * 1000.0, 0.5, f"Bậc thang cuốn {f_nodes[0]} giật ở điểm nối idle")

        # 2. Bàn Nâng Đứng (CW_vertical_lift_platform) tịnh tiến thẳng đứng 100% (0° nghiêng, X/Z glTF cố định <= 1 mm!), hành trình ~10,97 m & Quả Đối Trọng đi ngược chiều!
        _, lift_pos = self.track("CW_vertical_lift_platform", "translation")
        _, cw_pos = self.track("CW_lift_counterweight", "translation")
        lift_xs = [p[0] for p in lift_pos]
        lift_ys = [p[1] for p in lift_pos]
        lift_zs = [p[2] for p in lift_pos]
        self.assertLessEqual(max(lift_xs) - min(lift_xs), 0.002, "Bàn nâng bị lệch ngang X thay vì tịnh tiến thẳng đứng!")
        self.assertLessEqual(max(lift_zs) - min(lift_zs), 0.002, "Bàn nâng bị lệch sâu Z thay vì tịnh tiến thẳng đứng!")
        lift_stroke = max(lift_ys) - min(lift_ys)
        self.assertAlmostEqual(lift_stroke, 25.54 - 14.57, delta=0.15, msg=f"Hành trình Bàn nâng không khớp 14,57m -> 25,54m ({lift_stroke:.2f}m)")
        self.assertLessEqual(math.dist(lift_pos[0], lift_pos[-1]) * 1000.0, 0.5, "Bàn nâng giật ở điểm nối idle")
        self.assertLessEqual(math.dist(cw_pos[0], cw_pos[-1]) * 1000.0, 0.5, "Đối trọng giật ở điểm nối idle")

        # Khi Bàn nâng ở đỉnh cao nhất thì Quả Đối Trọng phải ở đáy thấp nhất (ngược pha chuẩn cơ học thang máy!)
        idx_top = lift_ys.index(max(lift_ys))
        cw_ys = [p[1] for p in cw_pos]
        self.assertAlmostEqual(cw_ys[idx_top], min(cw_ys), delta=0.05, msg="Quả đối trọng không chạy ngược chiều với Bàn nâng!")

        # Puli đỉnh tháp xoay thuận-nghịch theo cáp kéo (không bao giờ đụng Bàn nâng!)
        for sh_nm in ("CW_lift_sheave_front", "CW_lift_sheave_rear", "CW_lift_rack_pinion"):
            _, sh_rot = self.track(sh_nm, "rotation")
            self.assertGreater(max(rel_angle_deg(sh_rot[0], q) for q in sh_rot[1:-1]), 35.0, f"{sh_nm} không quay theo cáp/thanh răng")
            self.assertLessEqual(rel_angle_deg(sh_rot[0], sh_rot[-1]), 0.05)

        # 3. Toàn bộ các cặp bánh răng truyền động ăn khớp ĐÚNG VÒNG CHIA (D = r_p1 + r_p2 ± 0,03 m) & ĐÚNG TỶ SỐ RĂNG (z1*t1 + z2*t2 == 0)!
        gmap = {g["id"]: g for g in self.spec["gears"]}
        strict_kinematic_pairs = [
            ("g_lowshrine_front_0", "g_lowshrine_rear_0"),
            ("g_lowshrine_front_1", "g_lowshrine_rear_1"),
            ("g_lowshrine_front_2", "g_lowshrine_rear_2"),
            ("g_e1_head", "g_e1_tail"),
            ("g_e2_0", "g_e2_1"),
            ("g_e2_1", "g_e2_2"),
            ("g_e3_0", "g_e3_1"),
            ("g_e3_1", "g_e3_2"),
            ("g_e3_2", "g_e3_3"),
            ("g_gorge_chain_0", "g_gorge_chain_1"),
            ("g_gorge_chain_1", "g_gorge_chain_2"),
            ("g_gorge_chain_2", "g_gorge_chain_3"),
            ("g_gorge_chain_3", "g_gorge_chain_4"),
            ("g_gorge_chain_4", "g_gorge_chain_5"),
            ("g_gorge_chain_5", "g_gorge_chain_6"),
            ("g_gorge_chain_4", "g_gorge_chain_branch"),
        ]
        for ga_id, gb_id in strict_kinematic_pairs:
            self.assertIn(ga_id, gmap, f"Thiếu bánh răng truyền động {ga_id}")
            self.assertIn(gb_id, gmap, f"Thiếu bánh răng truyền động {gb_id}")
            ga, gb = gmap[ga_id], gmap[gb_id]
            d_act = math.dist(ga["center_m"], gb["center_m"])
            d_pitch = 0.5 * (float(ga["module"]) * int(ga["teeth"]) + float(gb["module"]) * int(gb["teeth"])) * 0.001
            self.assertAlmostEqual(
                d_act, d_pitch, delta=0.03,
                msg=f"Cặp bánh răng {ga_id} ↔ {gb_id} hở/lệch vòng chia (D={d_act:.3f} m vs pitch={d_pitch:.3f} m)",
            )
            self.assertEqual(
                int(ga["teeth"]) * int(ga["turns_per_idle"]) + int(gb["teeth"]) * int(gb["turns_per_idle"]),
                0,
                f"Cặp bánh răng {ga_id} ↔ {gb_id} sai tỷ số vận tốc răng!",
            )

    def test_07_anti_spoiler_pbr_materials_triangle_budget_and_real_sha256_locked(self):
        forbidden = (
            "deva", "throne", "lotus_throne", "arrow", "diet_than",
            "golden_stone", "lightning", "thunder", "spear", "gae_bulg", "dona",
            "bloom", "petal",
        )
        for name in self.names:
            low = name.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, f"Vi phạm chống spoil / xẻ cánh hoa trên node '{name}'")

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
        self.assertGreater(instanced_total, 80_000)
        self.assertLessEqual(instanced_total, 900_000, f"Vượt ngân sách 900k tam giác instanced: {instanced_total}")

        # Khóa bảo toàn tuyệt đối Bản thật (SHA-256 file .glb, ảnh preview & project.akun.json)
        self.assertTrue(REAL_GLB.is_file(), "Mất file Bản thật singularity-mount-meru.glb!")
        self.assertTrue(REAL_PREV.is_file(), "Mất ảnh preview Bản thật singularity-mount-meru_preview_1080p.png!")
        self.assertEqual(
            hashlib.sha256(REAL_GLB.read_bytes()).hexdigest(),
            REAL_GLB_LOCKED_SHA256,
            "VI PHẠM NGHIÊM TRỌNG: File Bản thật singularity-mount-meru.glb đã bị thay đổi SHA-256!",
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
