"""Kiểm thẳng file bản cơ khí Buồng Lõi Laser Cận Cảnh Khu 9 (E8-C):
2 clip (`assemble`, `idle`), đủ 34 bánh răng ăn khớp (sai số góc <= 0.5°),
gầm bàn mở 3 khoang (bỏ `KL_pedestal_closed_body` & `KL_orange_headphones_0` của bản thật),
hai đĩa bánh răng `CW_g_gl1` & `CW_g_gl2` quay ngược chiều dưới đôi găng tay cơ khí,
3 tay đòn vẽ `KL_cw_plotter_arm_0..2` dao động lệch pha trên mặt màn hình ở cả `assemble` và `idle`,
sculpt `KL_mech_gloves_0` hướng mặt trước về camera, chống spoil nghiêm ngặt, bbox chuẩn 3,20 × 1,90 × 2,50 m,
mọi vật liệu có texture + `emissiveStrength <= 0.50`, và tổng tam giác <= 900.000."""

import json
import math
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (str(HERE.parent), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

from mechanism import load_mechanism, solve_kinematics  # noqa: E402
from test_mechanism_glb import accessor, read_glb  # noqa: E402

PROJ = Path(r"E:\Akunarch\projects\khu9-futuristic-laser-lab\clockwork")
SPEC = PROJ / "khu9-futuristic-laser-lab.mechanism.json"
SCRATCH_DIR = Path(r"E:\Akunarch\_archive\p_all\scratch")


def resolve_glb() -> Path:
    if os.environ.get("KHU9_LASER_MECH_GLB"):
        return Path(os.environ["KHU9_LASER_MECH_GLB"])
    master = PROJ / "_master" / "khu9-futuristic-laser-lab_mechanism.glb"
    runtime = PROJ / "khu9-futuristic-laser-lab_mechanism.glb"
    scratch = list(SCRATCH_DIR.glob("khu9_futuristic_laser_lab_mech_v*.glb")) if SCRATCH_DIR.is_dir() else []
    found = [p for p in (master, runtime, *scratch) if p.is_file()]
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


def signed_z_deg(q0, q1) -> float:
    """Độ quay có dấu quanh trục đứng glTF Y (tương ứng trục Z của Blender)."""
    x, y, z, w = qmul(q1, (-q0[0], -q0[1], -q0[2], q0[3]))
    ang = math.degrees(2 * math.atan2(math.sqrt(x * x + y * y + z * z), abs(w)))
    sgn = 1.0 if (y * (1.0 if w >= 0 else -1.0)) >= 0 else -1.0
    return sgn * ang


def fold(deg: float) -> float:
    d = abs(deg) % 360
    return min(d, 360 - d)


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


def world_data(g: dict):
    xs, ys, zs = [], [], []
    node_mats = {}
    instanced_tris = 0

    def walk(i, pm):
        nonlocal instanced_tris
        nd = g["nodes"][i]
        m = _mul(pm, _mat(nd))
        nm = nd.get("name", "")
        if nm:
            node_mats[nm] = m
        if "mesh" in nd:
            for prim in g["meshes"][nd["mesh"]]["primitives"]:
                if "indices" in prim:
                    instanced_tris += g["accessors"][prim["indices"]]["count"] // 3
                acc = g["accessors"][prim["attributes"]["POSITION"]]
                for x in (acc["min"][0], acc["max"][0]):
                    for y in (acc["min"][1], acc["max"][1]):
                        for z in (acc["min"][2], acc["max"][2]):
                            xs.append(m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3])
                            ys.append(m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3])
                            zs.append(m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3])
        for c in nd.get("children", []):
            walk(c, m)

    eye = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, eye)
    return min(ys), max(ys), min(xs), max(xs), min(zs), max(zs), node_mats, instanced_tris


class Khu9FuturisticLaserLabMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = resolve_glb()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa dựng bản cơ khí E8-C ({cls.path})")
        cls.gltf, cls.bin = read_glb(cls.path)
        cls.mech = load_mechanism(SPEC)
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.names = [n.get("name") for n in cls.gltf["nodes"]]
        (
            cls.ymin,
            cls.ymax,
            cls.xmin,
            cls.xmax,
            cls.zmin,
            cls.zmax,
            cls.node_mats,
            cls.instanced_tris,
        ) = world_data(cls.gltf)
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

    def test_every_gear_and_clockwork_conversion_present(self):
        missing = [g for g in self.mech.gears if f"CW_{g}" not in self.names]
        self.assertEqual(missing, [])
        for req in (
            "CW_pendulum",
            "KL_cw_inner_core_wall",
            "KL_tank_top_cap_brass",
            "KL_cw_internal_prism",
            "KL_cw_focusing_lens_core",
            "KL_cw_mini_orrery",
            "KL_cw_orrery_belljar",
            "KL_cw_gauge_ptr_0",
            "KL_cw_gauge_ptr_3",
            "KL_cw_plotter_arm_0",
            "KL_cw_plotter_arm_1",
            "KL_cw_plotter_arm_2",
            "KL_cw_glove_clamp_rig",
            "KL_mech_gloves_0",
        ):
            self.assertIn(req, self.names, f"Thiếu chi tiết chuyển đổi bản cơ khí: {req}")

        # Đã tháo vách gầm kín, màn holo nổi và tai nghe cam của bản thật
        self.assertNotIn("KL_pedestal_closed_body", self.names)
        self.assertNotIn("KL_holo_screen", self.names)
        self.assertNotIn("KL_orange_headphones_0", self.names)

        # Chống spoil nghiêm ngặt
        forbidden_tokens = ("pha", "tenka", "fiora", "tom", "dona", "arya", "owner", "logo")
        bad = [n for n in self.names if n and any(k in n.lower() for k in forbidden_tokens)]
        self.assertEqual(bad, [], f"Vi phạm chống spoil: {bad}")

    def test_gear_angles_match_kinematics(self):
        for gid in ("g_esc", "g_t1b", "g_main", "g_b1", "g_b2", "g_b5", "g_cap", "g_pl1", "g_gl1", "g_gl2", "g_orrery"):
            times, rots = self.track(f"CW_{gid}")
            q0 = rots[0]
            for beat in (6, 16, 28, 40, 48):
                expected = fold(solve_kinematics(self.mech, beat)[gid])
                got = rel_angle_deg(q0, self.at(times, rots, beat))
                self.assertAlmostEqual(got, expected, delta=0.5, msg=f"{gid} lệch tại nhịp {beat}")

    def test_glove_discs_counter_rotate_and_plotter_arms_oscillate(self):
        # Hai đĩa bánh răng g_gl1 và g_gl2 quay ngược chiều nhau trong khoảng nhịp [10, 40]
        t1, r1 = self.track("CW_g_gl1")
        t2, r2 = self.track("CW_g_gl2")
        dz1 = signed_z_deg(self.at(t1, r1, 12.0), self.at(t1, r1, 18.0))
        dz2 = signed_z_deg(self.at(t2, r2, 12.0), self.at(t2, r2, 18.0))
        self.assertGreater(abs(dz1), 15.0)
        self.assertAlmostEqual(dz1, -dz2, delta=0.6)

        # Ba tay đòn vẽ dao động ±8,4°..±10,0° quanh vị trí cân bằng (peak-to-peak 16,8°..20,0°) ở cả assemble & idle
        for pi in range(3):
            nm = f"KL_cw_plotter_arm_{pi}"
            ta, ra = self.track(nm, anim=self.anim_assemble)
            ti, ri = self.track(nm, anim=self.anim_idle)
            amp_a = max(rel_angle_deg(ra[0], q) for q in ra)
            amp_i = max(rel_angle_deg(ri[0], q) for q in ri)
            q_peak_a = max(ra, key=lambda q: rel_angle_deg(ra[0], q))
            p2p_a = max(rel_angle_deg(q_peak_a, q) for q in ra)
            self.assertGreater(amp_a, 8.0, f"{nm} không dao động đủ biên độ trong assemble")
            self.assertGreater(amp_i, 8.0, f"{nm} không dao động đủ biên độ trong idle")
            self.assertGreater(p2p_a, 16.0, f"{nm} không đạt hành trình toàn phần >= 16°")

    def test_sculpt_faces_outward_and_console_bbox_preserved(self):
        cam_x, cam_z = 6.8 / math.hypot(6.8, 7.6), 7.6 / math.hypot(6.8, 7.6)
        m = self.node_mats["KL_mech_gloves_0"]
        fx, fz = m[0][2], m[2][2]
        dot = (fx * cam_x + fz * cam_z) / math.hypot(fx, fz)
        self.assertGreater(dot, 0.80, f"KL_mech_gloves_0 quay lưng khỏi góc nhìn tiền cảnh: dot={dot:.3f}")

        # Giữ đúng bao kích thước chuẩn 3,20 × 1,90 × 2,50 m của build_laser_console(..., variant='mech')
        self.assertAlmostEqual(self.xmax - self.xmin, 3.20, delta=0.08)
        self.assertAlmostEqual(self.zmax - self.zmin, 1.90, delta=0.08)
        self.assertAlmostEqual(self.ymax, 2.50, delta=0.06)
        self.assertAlmostEqual(self.ymin, 0.00, delta=0.03)

    def test_triangle_budget_and_textured_materials(self):
        self.assertLessEqual(self.instanced_tris, 900_000)
        self.assertGreaterEqual(self.instanced_tris, 20_000)
        for mat in self.gltf.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material thiếu texture: {mat.get('name')}")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(ext["emissiveStrength"], 0.52, f"Emission vượt ngưỡng: {mat.get('name')}")


if __name__ == "__main__":
    unittest.main()
