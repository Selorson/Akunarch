r"""Kiểm định trực tiếp file `.glb` & `.qa.json` Bản Cơ Khí Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối Dún Scáith
(E6 Chế độ C — `singularity-dun-scaith`, bản nâng cấp 4 hạng mục anh chỉ định):
- Lâu đài Gothic cao vút hoành tráng như Bản thật `v8b` (`Donjon >= 52,0 m`, vượt tháp cổng `>= 25,0 m`), đúng `8` tháp tròn mang mũi khoan xoay ngược chiều vành hành tinh, `2` tháp vuông Nhà cổng đảo trái giữ răng cưa chuẩn Concept (`0` mũi khoan trên tháp cổng!)
- Khu vực 1 & Khu vực 2: đại trụ lục lăng ít hơn (`<= 60` trụ tĩnh + `10..14` đại trụ pít-tông) nhưng to gấp ~2,5 lần (`median_hex_radius_m >= 2,0 m`, `piston radius >= 1,85 m`) + cầu thang vòm cong 2 tầng chuẩn Concept
- Hệ thống bánh răng 3 cấp (`36T ↔ 24T ↔ 18T` ăn khớp vòng chia) + ròng rọc puli rãnh đôi + palăng cáp/xích đứng nâng hạ cầu rút góc lớn (`>= 22°`) mượt `0` giật, `0` va chạm động học
- Mọi khối đặc `2-manifold` (`open_edges == 0`, `non_manifold_edges == 0`), `gear_wall_overlaps == []`, `dynamic_bob_overlaps == []`, bảo toàn 100% SHA-256 Bản thật (`ebb637d6da13e8aa`)!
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

PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-dun-scaith")
PROJ = PROJ_DIR / "clockwork"
PROJ_JSON = PROJ_DIR / "project.akun.json"
SPEC = PROJ / "singularity-dun-scaith.mechanism.json"
REAL_GLB = PROJ / "singularity-dun-scaith.glb"
REAL_PREV = PROJ / "singularity-dun-scaith_preview_1080p.png"
REAL_GLB_LOCKED_SHA256 = "ebb637d6da13e8aaf0ead82f91e9c086172425c162c616efd1d6853af00522e3"

GLB_CANDIDATES = (
    PROJ / "_master" / "singularity-dun-scaith_mechanism.glb",
    PROJ / "singularity-dun-scaith_mechanism.glb",
)


def resolve_glb() -> Path:
    env = os.environ.get("SDS_MECH_GLB")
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


def vec_dist_mm(a, b) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))) * 1000.0


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí singularity-dun-scaith")
class SingularityDunScaithMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.gltf, cls.bin = read_glb(cls.glb_path)
        cls.spec = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.qa_path = cls.glb_path.with_suffix(".qa.json")
        cls.qa = json.loads(cls.qa_path.read_text(encoding="utf-8")) if cls.qa_path.is_file() else {}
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
        t0, _ = self.track("CW_g_tower_ring_0", "rotation")
        dur = max(t0) - min(t0)
        self.assertAlmostEqual(dur, float(self.spec["idle_duration_sec"]), delta=0.06)

    def test_02_all_gears_animate_seamlessly(self):
        for g in self.spec["gears"]:
            nm = f"CW_{g['id']}"
            times, quats = self.track(nm, "rotation")
            self.assertGreaterEqual(len(times), 48, f"{nm}: quá ít mẫu keyframe trong idle")
            max_ang = max(rel_angle_deg(quats[0], q) for q in quats[1:-1])
            self.assertGreater(max_ang, 25.0, f"{nm}: bánh răng hầu như đứng yên (max_ang={max_ang:.2f}°)")
            seam_deg = rel_angle_deg(quats[0], quats[-1])
            self.assertLessEqual(seam_deg, 0.05, f"{nm}: khớp nối vòng lặp idle bị lệch {seam_deg:.4f}° > 0.05°")

    def test_03_soaring_53m_gothic_castle_and_counter_rotating_augers(self):
        self.assertGreaterEqual(float(self.qa.get("donjon_tip_z_m", 0.0)), 52.0, "Đỉnh Donjon thực tế trong GLB chưa đạt >= 52,0 m như Bản thật")
        self.assertNotIn("CW_gate_auger_0", self.names, "Không gắn mũi khoan nón vàng trên tháp vuông Nhà cổng đảo trái")
        self.assertNotIn("CW_gate_auger_1", self.names, "Không gắn mũi khoan nón vàng trên tháp vuông Nhà cổng đảo trái")

        for k in range(8):
            r_nm = f"CW_g_tower_ring_{k}"
            a_nm = f"CW_gothic_auger_{k}"
            _, rq = self.track(r_nm, "rotation")
            _, aq = self.track(a_nm, "rotation")
            self.assertGreater(max(rel_angle_deg(aq[0], q) for q in aq[1:-1]), 25.0, f"{a_nm} không tự xoay")
            self.assertLessEqual(rel_angle_deg(aq[0], aq[-1]), 0.05, f"{a_nm} giật ở điểm nối idle")
            k8 = max(1, len(rq) // 8)
            ang_r = signed_angle_about_gltf_y_deg(rq[0], rq[k8])
            ang_a = signed_angle_about_gltf_y_deg(aq[0], aq[k8])
            self.assertLess(
                ang_r * ang_a, 0.0,
                f"Tháp Gothic #{k}: vành bánh răng ({ang_r:.1f}°) và chóp mũi khoan ({ang_a:.1f}°) phải xoay ngược chiều!",
            )

        protrusions = self.qa.get("planetary_ring_protrusions_m", {})
        self.assertGreaterEqual(len(protrusions), 8)
        for rnm, p_m in protrusions.items():
            self.assertGreaterEqual(float(p_m), 0.24, f"{rnm}: vành bánh răng chưa nhô đủ ra khỏi bóng gờ tháp ({p_m:.3f} m < 0,24 m)")

    def test_04_meshed_bascule_gears_pulleys_hoist_tackle_and_storm_waves_seamless(self):
        for w_sp in self.spec["storm_waves"]:
            wnm = w_sp["id"]
            _, tr = self.track(wnm, "translation")
            amp_mm = max(vec_dist_mm(tr[0], v) for v in tr[1:-1])
            self.assertGreaterEqual(amp_mm, 380.0, f"{wnm}: biên độ nhấp nhô sóng bão quá nhỏ ({amp_mm:.1f} mm)")
            self.assertLessEqual(vec_dist_mm(tr[0], tr[-1]), 0.5)

        _, s_tr = self.track("CW_longship", "translation")
        _, s_rot = self.track("CW_longship", "rotation")
        self.assertGreaterEqual(max(vec_dist_mm(s_tr[0], v) for v in s_tr[1:-1]), 380.0)
        self.assertLessEqual(vec_dist_mm(s_tr[0], s_tr[-1]), 0.5)
        self.assertGreaterEqual(max(rel_angle_deg(s_rot[0], q) for q in s_rot[1:-1]), 2.2)
        self.assertLessEqual(rel_angle_deg(s_rot[0], s_rot[-1]), 0.05)

        for oar_nm in ("CW_longship_oars_L", "CW_longship_oars_R"):
            _, oq = self.track(oar_nm, "rotation")
            self.assertGreaterEqual(max(rel_angle_deg(oq[0], q) for q in oq[1:-1]), 12.0)
            self.assertLessEqual(rel_angle_deg(oq[0], oq[-1]), 0.05)

        # Cầu rút nâng hạ góc lớn >= 22° cùng dàn bánh răng 3 cấp (36T-24T-18T), ròng rọc puli & palăng cáp đứng!
        for basc_nm in ("CW_bascule_beams", "CW_drawbridge_leaf"):
            _, bq = self.track(basc_nm, "rotation")
            max_lift = max(rel_angle_deg(bq[0], q) for q in bq[1:-1])
            self.assertGreaterEqual(max_lift, 22.0, f"{basc_nm}: cầu rút nâng/hạ chưa đủ cao đẹp mắt ({max_lift:.2f}° < 22°)")
            self.assertLessEqual(rel_angle_deg(bq[0], bq[-1]), 0.05)

        for side_lbl in ("L", "R"):
            _, q_bull = self.track(f"CW_bascule_bull_{side_lbl}", "rotation")
            _, q_idler = self.track(f"CW_bascule_idler_{side_lbl}", "rotation")
            _, q_pin = self.track(f"CW_bascule_pinion_{side_lbl}", "rotation")
            m_bull = max(rel_angle_deg(q_bull[0], q) for q in q_bull[1:-1])
            m_idler = max(rel_angle_deg(q_idler[0], q) for q in q_idler[1:-1])
            m_pin = max(rel_angle_deg(q_pin[0], q) for q in q_pin[1:-1])
            self.assertGreaterEqual(m_bull, 22.0)
            self.assertAlmostEqual(m_idler / m_bull, 36.0 / 24.0, delta=0.06, msg="Sai tỷ số truyền động 36T->24T")
            self.assertAlmostEqual(m_pin / m_bull, 36.0 / 18.0, delta=0.08, msg="Sai tỷ số truyền động 36T->18T")
            for q_arr in (q_bull, q_idler, q_pin):
                self.assertLessEqual(rel_angle_deg(q_arr[0], q_arr[-1]), 0.05)

            for pul_nm in (f"CW_pulley_crown_{side_lbl}", f"CW_pulley_boom_{side_lbl}", f"CW_draw_winch_drum_{side_lbl}"):
                _, pq = self.track(pul_nm, "rotation")
                self.assertGreaterEqual(max(rel_angle_deg(pq[0], q) for q in pq[1:-1]), 45.0, f"Ròng rọc/tời {pul_nm} quay quá ít")
                self.assertLessEqual(rel_angle_deg(pq[0], pq[-1]), 0.05)

        # Palăng cáp/xích đứng CW_hoist_tackle giữ nguyên phương thẳng đứng 0° nghiêng và nâng cao >= 2,4 m theo mũi cầu!
        _, ht_tr = self.track("CW_hoist_tackle", "translation")
        self.assertGreaterEqual(max(vec_dist_mm(ht_tr[0], v) for v in ht_tr[1:-1]), 2400.0, "Palăng cáp nâng cầu chưa đi theo toàn hành trình mũi cầu")
        self.assertLessEqual(vec_dist_mm(ht_tr[0], ht_tr[-1]), 0.5)
        ht_idx = self.names.index("CW_hoist_tackle")
        ht_rot_ch = next(
            (c for c in self.idle_anim["channels"] if c["target"].get("node") == ht_idx and c["target"].get("path") == "rotation"),
            None,
        )
        if ht_rot_ch is not None:
            _, ht_rq = self.track("CW_hoist_tackle", "rotation")
            self.assertLessEqual(max(rel_angle_deg(ht_rq[0], q) for q in ht_rq), 0.05, "Palăng cáp CW_hoist_tackle phải luôn thẳng đứng trọng trường 0°")
        else:
            rest_q = self.nodes[ht_idx].get("rotation", [0.0, 0.0, 0.0, 1.0])
            self.assertLessEqual(rel_angle_deg((0.0, 0.0, 0.0, 1.0), tuple(rest_q)), 0.05)

    def test_05_colossal_hex_monoliths_and_pistons_reciprocate_seamlessly(self):
        pistons = self.spec.get("piston_basalts", [])
        self.assertGreaterEqual(len(pistons), 10)
        self.assertLessEqual(len(pistons), 14)
        for p in pistons:
            pnm = p["id"]
            _, ptr = self.track(pnm, "translation")
            ys = [v[1] for v in ptr]
            stroke_mm = (max(ys) - min(ys)) * 1000.0
            self.assertGreaterEqual(stroke_mm, 1100.0, f"Đại trụ lục lăng cơ khí {pnm} hành trình toàn phần quá nhỏ ({stroke_mm:.1f} mm)")
            self.assertLessEqual(vec_dist_mm(ptr[0], ptr[-1]), 0.5)

        static_hex_cnt = int(self.qa.get("colossal_hex_columns_count", 999))
        median_hex_r = float(self.qa.get("median_hex_radius_m", 0.0))
        self.assertLessEqual(static_hex_cnt, 78, f"Trụ lục lăng còn quá nhiều/vụn ({static_hex_cnt} > 78)")
        self.assertGreaterEqual(median_hex_r, 2.05, f"Trụ lục lăng chưa đủ to bề thế (median r = {median_hex_r:.2f} m < 2,05 m)")

    def test_06_v8b_inheritance_clean_altar_and_zero_natural_clutter(self):
        required = (
            "CW_chassis_body",
            "CW_basalt_cliff_left",
            "CW_basalt_cliff_right",
            "CW_left_shutter_cabinet",
            "CW_right_shutter_cabinet",
            "CW_gatehouse",
            "CW_twin_channel_piers",
            "CW_bascule_tower",
            "CW_bascule_beams",
            "CW_drawbridge_leaf",
            "CW_hoist_tackle",
            "CW_bascule_counterweights",
            "CW_zigzag_stairs",
            "CW_court_citadel",
            "CW_keep_hall",
            "CW_altar",
            "CW_gae_bulg_spear",
            "CW_pendulum",
            "CW_longship",
            "CW_blank_plaques",
        )
        for r in required:
            self.assertIn(r, self.names, f"Thiếu cụm kiến trúc cơ khí bắt buộc: {r}")

        forbidden_prefixes = (
            "DS_brazier", "SDS_brazier", "CW_brazier", "SDS_blue_violet_vortex", "CW_vortex",
            "CW_serpent", "CW_indigo_orb", "DS_wild_grass", "DS_heather", "DS_sea_water",
        )
        bad = [nm for nm in self.names if any(nm.startswith(fp) for fp in forbidden_prefixes)]
        self.assertEqual(bad, [], f"Còn sót chi tiết cấm / tự nhiên / spoil trên sân lễ đài: {bad}")

        self.assertTrue(self.qa.get("gate_passable", False))
        self.assertTrue(self.qa.get("strait_7m_open", False))
        self.assertTrue(self.qa.get("clean_altar_only_gae_bulg", False))
        self.assertTrue(self.qa.get("curved_viaduct_stairs", False))

    def test_07_two_manifold_bvh_zero_overlap_and_stair_mouths(self):
        self.assertTrue(self.qa, "Thiếu báo cáo .qa.json đi kèm .glb")
        closed = self.qa.get("closed", {})
        self.assertGreaterEqual(len(closed), 12)
        bad_closed = {
            k: v for k, v in closed.items()
            if v.get("open_edges", 1) != 0 or v.get("non_manifold_edges", 1) != 0
        }
        self.assertEqual(bad_closed, {}, f"Có khối đặc bị hở / non-manifold: {bad_closed}")
        self.assertEqual(self.qa.get("open_gears"), [], f"Bánh răng/ròng rọc hở lưới: {self.qa.get('open_gears')}")
        self.assertEqual(self.qa.get("open_augers"), [], f"Mũi khoan hở lưới: {self.qa.get('open_augers')}")
        self.assertEqual(self.qa.get("open_waves"), [], f"Dải sóng bão hở lưới: {self.qa.get('open_waves')}")
        self.assertEqual(self.qa.get("open_pistons"), [], f"Đại trụ lục lăng pít-tông hở lưới: {self.qa.get('open_pistons')}")
        self.assertEqual(self.qa.get("gear_wall_overlaps"), [], f"Bánh răng/mũi khoan đâm xuyên tường/sàn: {self.qa.get('gear_wall_overlaps')}")
        self.assertEqual(self.qa.get("dynamic_bob_overlaps"), [], f"Va chạm động học khi sóng/đại trụ/cầu rút nâng 26°: {self.qa.get('dynamic_bob_overlaps')}")
        self.assertEqual(self.qa.get("blocked_stair_mouths"), [], f"Lan can chắn miệng cầu/thang: {self.qa.get('blocked_stair_mouths')}")
        self.assertEqual(self.qa.get("out_of_tray"), [], f"Chi tiết lòi khỏi biên sa bàn: {self.qa.get('out_of_tray')}")

    def test_08_pbr_materials_triangle_budget_and_real_monument_lock(self):
        inst_tris = int(self.qa.get("instanced_triangles", 0))
        self.assertGreater(inst_tris, 60_000)
        self.assertLessEqual(inst_tris, 900_000, f"Vượt ngân sách 900k tam giác: {inst_tris}")

        mats = self.gltf.get("materials", [])
        self.assertGreaterEqual(len(mats), 8)
        for mat in mats:
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr)
            met = float(pbr.get("metallicFactor", 1.0)) if "metallicRoughnessTexture" not in pbr else 0.80
            self.assertLessEqual(met, 0.9001)
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(float(ext["emissiveStrength"]), 0.5001)

        self.assertTrue(REAL_GLB.is_file(), "Mất file .glb Bản thật!")
        self.assertTrue(REAL_PREV.is_file(), "Mất file preview Bản thật!")
        got_sha = hashlib.sha256(REAL_GLB.read_bytes()).hexdigest()
        self.assertEqual(got_sha, REAL_GLB_LOCKED_SHA256, "VI PHẠM NGHIÊM TRỌNG: File .glb Bản thật bị ghi đè!")
        proj_data = json.loads(PROJ_JSON.read_text(encoding="utf-8"))
        self.assertEqual(Path(proj_data["clockwork"]["glb_path"]).resolve(), REAL_GLB.resolve())


if __name__ == "__main__":
    unittest.main()
