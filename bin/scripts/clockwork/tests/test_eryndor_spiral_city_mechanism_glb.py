"""Kiểm thẳng file bản cơ khí Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (E1-B):
2 clip (`assemble`, `idle`), đủ 54 bánh răng, góc quay khớp động học (sai số <= 0.5°),
3 vành phố quay ngược chiều nhau (`+ / - / +`), kim mặt đồng hồ chạm đúng XII ở nhịp 46 rồi dừng,
khung bệ thép hở đã tháo khối đá đặc, 71 sculpt quay mặt ra ngoài, và tổng tam giác <= 900.000."""

import math
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (str(HERE.parent), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

from mechanism import load_mechanism, motion_value, solve_kinematics  # noqa: E402
from test_mechanism_glb import accessor, read_glb  # noqa: E402

PROJ = Path(r"E:\Akunarch\projects\eryndor-spiral-city\clockwork")
SPEC = PROJ / "eryndor-spiral-city.mechanism.json"
SCRATCH_DIR = Path(r"E:\Akunarch\_archive\p_all\scratch")


def resolve_glb() -> Path:
    if os.environ.get("ERYNDOR_CITY_MECH_GLB"):
        return Path(os.environ["ERYNDOR_CITY_MECH_GLB"])
    master = PROJ / "_master" / "eryndor-spiral-city_mechanism.glb"
    runtime = PROJ / "eryndor-spiral-city_mechanism.glb"
    scratches = list(SCRATCH_DIR.glob("eryndor_spiral_city_mech_v*.glb")) if SCRATCH_DIR.is_dir() else []
    found = [p for p in (master, runtime, *scratches) if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else runtime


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
    return math.degrees(2 * math.atan2(math.sqrt(x * x + y * y + z * z), abs(w)))


def signed_angle_about_axis_deg(q0, q1, axis_gltf) -> float:
    """Góc quay có dấu (độ) từ q0 sang q1 quanh trục đơn vị `axis_gltf` trong không gian glTF Y-up."""
    x, y, z, w = qmul(q1, (-q0[0], -q0[1], -q0[2], q0[3]))
    if w < 0:
        x, y, z, w = -x, -y, -z, -w
    dot = x * axis_gltf[0] + y * axis_gltf[1] + z * axis_gltf[2]
    ang = math.degrees(2 * math.atan2(math.sqrt(x * x + y * y + z * z), w))
    return ang if dot >= 0 else -ang


def fold(deg: float) -> float:
    d = abs(deg) % 360
    return min(d, 360 - d)


class EryndorSpiralCityMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = resolve_glb()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa dựng bản cơ khí Eryndor-Spiral-City ({cls.path})")
        cls.gltf, cls.bin = read_glb(cls.path)
        cls.mech = load_mechanism(SPEC)
        cls.raw = __import__("json").loads(SPEC.read_text(encoding="utf-8"))
        cls.names = [n.get("name") for n in cls.gltf["nodes"]]
        cls.anim_assemble = next(a for a in cls.gltf["animations"] if a["name"] == "assemble")
        cls.anim_idle = next(a for a in cls.gltf["animations"] if a["name"] == "idle")

    def track(self, node_name: str, path: str = "rotation", anim=None):
        if anim is None:
            anim = self.anim_assemble
        node = self.names.index(node_name)
        ch = next(c for c in anim["channels"] if c["target"]["node"] == node and c["target"]["path"] == path)
        smp = anim["samplers"][ch["sampler"]]
        times = [t[0] for t in accessor(self.gltf, self.bin, smp["input"])]
        return times, accessor(self.gltf, self.bin, smp["output"])

    def at(self, times, vals, beat: float):
        return vals[min(range(len(times)), key=lambda j: abs(times[j] - beat * 0.5))]

    def test_two_clips(self):
        self.assertEqual(sorted(a["name"] for a in self.gltf["animations"]), ["assemble", "idle"])

    def test_every_gear_built_and_open_base_converted(self):
        missing = [g for g in self.mech.gears if f"CW_{g}" not in self.names]
        self.assertEqual(missing, [])
        # Đã tháo khối bệ đá đặc & đồi tuyết, thay bằng khung dầm thép hở + ống đồng
        self.assertNotIn("ES_base_core", self.names)
        self.assertNotIn("ES_summit_snow_hill", self.names)
        self.assertNotIn("ES_ice_canal", self.names)
        self.assertIn("CW_open_base_frame", self.names)
        self.assertIn("ES_canal_trough_ribs", self.names)

    def test_gear_angles_match_kinematics(self):
        for gid in self.mech.gears:
            times, quats = self.track(f"CW_{gid}", "rotation")
            q0 = self.at(times, quats, 0)
            for beat in (12, 24, 34, 46):
                got = rel_angle_deg(q0, self.at(times, quats, beat))
                want = fold(solve_kinematics(self.mech, beat)[gid])
                self.assertLess(abs(got - want), 0.5, f"{gid} nhịp {beat}: glTF {got:.2f}° ≠ động học {want:.2f}°")

    def test_three_city_tiers_counter_rotate(self):
        # Trong glTF Y-up, trục đứng +Z Blender trở thành +Y glTF (0, 1, 0)
        t1_t, t1_q = self.track("CW_tier1_city", "rotation")
        t2_t, t2_q = self.track("CW_tier2_city", "rotation")
        t3_t, t3_q = self.track("CW_tier3_city", "rotation")

        ang1 = signed_angle_about_axis_deg(self.at(t1_t, t1_q, 0), self.at(t1_t, t1_q, 40), (0, 1, 0))
        ang2 = signed_angle_about_axis_deg(self.at(t2_t, t2_q, 0), self.at(t2_t, t2_q, 40), (0, 1, 0))
        ang3 = signed_angle_about_axis_deg(self.at(t3_t, t3_q, 0), self.at(t3_t, t3_q, 40), (0, 1, 0))

        self.assertGreater(ang1, 10.0, f"Vành 1 phải quay chiều dương: {ang1:.2f}°")
        self.assertLess(ang2, -10.0, f"Vành 2 phải quay ngược chiều âm: {ang2:.2f}°")
        self.assertGreater(ang3, 15.0, f"Vành 3 phải quay chiều dương: {ang3:.2f}°")

    def test_dial_hands_touch_xii_at_beat_46_and_stop(self):
        times, quats = self.track("CW_dial_hands", "rotation", self.anim_assemble)
        q0 = self.at(times, quats, 0)
        q46 = self.at(times, quats, 46)
        q48 = self.at(times, quats, 48)

        mo = next(m for m in self.raw["motions"] if m["part"] == "dial_hands")
        want_sweep = abs(motion_value(self.mech, mo, solve_kinematics(self.mech, 0)))
        got_sweep = rel_angle_deg(q0, q46)
        self.assertLess(abs(got_sweep - want_sweep), 0.5, f"Kim đồng hồ chạy lệch góc: {got_sweep:.2f}° vs {want_sweep:.2f}°")

        # Tại nhịp 46 kim đã về đúng tư thế gốc XII (quaternion đơn vị [0, 0, 0, 1]) và đứng yên tới nhịp 48
        self.assertLess(rel_angle_deg((0.0, 0.0, 0.0, 1.0), q46), 0.25, f"Nhịp 46 kim chưa chạm đúng XII: {q46}")
        self.assertLess(rel_angle_deg(q46, q48), 0.05, "Kim không dừng sau nhịp 46")

        node_idx = self.names.index("CW_dial_hands")
        idle_chs = [c for c in self.anim_idle["channels"] if c["target"]["node"] == node_idx and c["target"]["path"] == "rotation"]
        if idle_chs:
            itimes, iquats = self.track("CW_dial_hands", "rotation", self.anim_idle)
            self.assertLess(rel_angle_deg(q48, self.at(itimes, iquats, 0)), 0.05)
            self.assertLess(rel_angle_deg(q48, self.at(itimes, iquats, 8)), 0.05)

    def test_sculpts_face_outward(self):
        node_by_name = {n.get("name"): n for n in self.gltf["nodes"] if n.get("name")}
        sculpt_names = (
            [f"ES_snow_pine_{i}" for i in range(45)]
            + [f"ES_house_a_{i}" for i in range(14)]
            + [f"ES_house_b_{i}" for i in range(12)]
        )
        for nm in sculpt_names:
            self.assertIn(nm, node_by_name, f"Thiếu {nm}")
            node = node_by_name[nm]
            x, _, z = node.get("translation", [0, 0, 0])
            qx, qy, qz, qw = node.get("rotation", [0, 0, 0, 1])
            fx = 2 * (qx * qz + qw * qy)
            fz = 1 - 2 * (qx * qx + qy * qy)
            d = math.hypot(x, z) * math.hypot(fx, fz)
            self.assertGreater((x * fx + z * fz) / d, 0.92, f"{nm} không quay mặt ra ngoài")

    def test_triangle_budget(self):
        # Tính tổng tam giác thực tế trên toàn bộ các node trong scene (kể cả mesh chia sẻ)
        instanced_tris = 0
        for nd in self.gltf["nodes"]:
            if "mesh" in nd:
                for p in self.gltf["meshes"][nd["mesh"]]["primitives"]:
                    idx = p.get("indices")
                    if idx is not None:
                        instanced_tris += self.gltf["accessors"][idx]["count"] // 3
        self.assertLessEqual(instanced_tris, 900_000, f"Vượt ngân sách 900.000 tam giác: {instanced_tris}")


if __name__ == "__main__":
    unittest.main()
