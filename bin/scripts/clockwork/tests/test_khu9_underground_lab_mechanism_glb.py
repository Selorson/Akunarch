"""Kiểm thẳng file `.glb` bản cơ khí Tổ Hợp Phòng Thí Nghiệm Ngầm Khu 9 (Wave 4 E8-B `khu9-underground-lab`):
  - Đủ 2 clip (`assemble` 24s, `idle` 4s).
  - Đủ 100% bánh răng `CW_<gear>`, vít me `CW_ls_emitter`, trục nối `CW_s_console`, khung ô sàn hở `CW_brass_floor_grid`,
    và bàn điều khiển laser E8-C `KL_laser_console_mech` (0 con lắc thứ 2).
  - Sai số góc quay mọi bánh răng so với `solve_kinematics` <= 0,5°.
  - Giá găng giáp `UL_gauntlet_cradle` nghiêng đúng 15,0° (±0,5°) trong nhịp 20–28.
  - Đầu phát trần `UL_overhead_emitter` hạ xuống đúng 0,60 m (±0,01 m) trong nhịp 30–38.
  - Toàn bộ sculpt quay mặt trước -Y ra cửa cắt lớp, và tổng tam giác <= 900.000.
"""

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

PROJ = Path(r"E:\Akunarch\projects\khu9-underground-lab\clockwork")
SPEC = PROJ / "khu9-underground-lab.mechanism.json"
SCRATCH_DIR = Path(r"E:\Akunarch\_archive\p_all\scratch")


def resolve_glb() -> Path:
    if os.environ.get("KHU9_UNDERGROUND_MECH_GLB"):
        return Path(os.environ["KHU9_UNDERGROUND_MECH_GLB"])
    master = PROJ / "_master" / "khu9-underground-lab_mechanism.glb"
    runtime = PROJ / "khu9-underground-lab_mechanism.glb"
    scratches = list(SCRATCH_DIR.glob("khu9_underground_lab_mech_v*.glb")) if SCRATCH_DIR.is_dir() else []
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


def fold(deg: float) -> float:
    d = abs(deg) % 360.0
    return min(d, 360.0 - d)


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


class Khu9UndergroundLabMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = resolve_glb()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa dựng bản cơ khí E8-B ({cls.path})")
        cls.gltf, cls.bin = read_glb(cls.path)
        cls.mech = load_mechanism(SPEC)
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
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

    def test_two_clips_and_durations(self):
        self.assertEqual(sorted(a["name"] for a in self.gltf["animations"]), ["assemble", "idle"])
        t_ass, _ = self.track("CW_g_esc", "rotation", self.anim_assemble)
        t_idl, _ = self.track("CW_g_esc", "rotation", self.anim_idle)
        self.assertAlmostEqual(max(t_ass), 24.0, places=2)
        self.assertAlmostEqual(max(t_idl), 4.0, places=2)

    def test_every_gear_open_floor_and_single_pendulum(self):
        missing = [g for g in self.mech.gears if f"CW_{g}" not in self.names]
        self.assertEqual(missing, [])
        self.assertIn("CW_ls_emitter", self.names)
        self.assertIn("CW_s_console", self.names)
        self.assertIn("CW_brass_floor_grid", self.names)
        self.assertIn("KL_laser_console_mech", self.names)
        # 4 tấm sàn lưới đặc phải được tháo để lộ 20 bánh răng đồng
        for bi in range(4):
            self.assertNotIn(f"UL_floor_grate_bay_{bi}", self.names)
        # Đúng Ruling E8-B.7: toàn cảnh chỉ có duy nhất 1 cụm con lắc CW_pendulum
        pendulums = [n for n in self.names if n and "pendulum" in n.lower() and "rod" not in n.lower() and "bob" not in n.lower() and "hub" not in n.lower()]
        self.assertEqual(pendulums, ["CW_pendulum"])

    def test_gear_angles_match_kinematics(self):
        for gid in self.mech.gears:
            times, quats = self.track(f"CW_{gid}", "rotation")
            q0 = self.at(times, quats, 0)
            for beat in (12, 24, 34, 46):
                got = rel_angle_deg(q0, self.at(times, quats, beat))
                want = fold(solve_kinematics(self.mech, beat)[gid])
                self.assertLess(abs(got - want), 0.5, f"{gid} nhịp {beat}: glTF {got:.2f}° ≠ động học {want:.2f}°")

    def test_gauntlet_cradle_tilts_15_deg_and_emitter_lowers_600_mm(self):
        # 1. Giá găng `UL_gauntlet_cradle` nghiêng 15,0° trong nhịp 20–28 rồi đứng yên
        ct, cq = self.track("UL_gauntlet_cradle", "rotation", self.anim_assemble)
        q0 = self.at(ct, cq, 0)
        q20 = self.at(ct, cq, 20)
        q24 = self.at(ct, cq, 24)
        q28 = self.at(ct, cq, 28)
        q48 = self.at(ct, cq, 48)
        self.assertLess(rel_angle_deg(q0, q20), 0.1)
        self.assertAlmostEqual(rel_angle_deg(q20, q24), 7.5, delta=0.4)
        self.assertAlmostEqual(rel_angle_deg(q20, q28), 15.0, delta=0.4)
        self.assertLess(rel_angle_deg(q28, q48), 0.1)

        # 2. Đầu phát trần `UL_overhead_emitter` hạ xuống 0,60 m dọc trục đứng (-Y trong glTF Y-up!) trong nhịp 30–38
        et, ep = self.track("UL_overhead_emitter", "translation", self.anim_assemble)
        p0 = self.at(et, ep, 0)
        p30 = self.at(et, ep, 30)
        p34 = self.at(et, ep, 34)
        p38 = self.at(et, ep, 38)
        p48 = self.at(et, ep, 48)
        self.assertAlmostEqual(p30[1] - p0[1], 0.0, places=3)
        self.assertAlmostEqual(p34[1] - p30[1], -0.30, delta=0.01)
        self.assertAlmostEqual(p38[1] - p30[1], -0.60, delta=0.01)
        self.assertAlmostEqual(p48[1] - p38[1], 0.0, places=3)

    def test_sculpts_face_outward(self):
        node_mats = {}

        def walk(i, pm):
            nd = self.gltf["nodes"][i]
            m = _mul(pm, _mat(nd))
            nm = nd.get("name")
            if nm:
                node_mats[nm] = m
            for c in nd.get("children", []):
                walk(c, m)

        eye = [[1 if r == c else 0 for c in range(4)] for r in range(4)]
        for r_idx in self.gltf["scenes"][self.gltf.get("scene", 0)]["nodes"]:
            walk(r_idx, eye)

        inv_sqrt2 = 1.0 / math.sqrt(2.0)
        for nm in ("UL_armor_gauntlet_0", "UL_flame_bell_jar_0", "KL_mech_gloves_0"):
            self.assertIn(nm, node_mats, f"Thiếu sculpt {nm}")
            m = node_mats[nm]
            fx, fy, fz = m[0][2], m[1][2], m[2][2]
            fl = math.sqrt(fx * fx + fy * fy + fz * fz)
            dot_cutaway = (fx + fz) * inv_sqrt2 / fl
            self.assertGreater(dot_cutaway, 0.65, f"{nm} quay mặt lệch khỏi hướng cắt lớp tiền cảnh (+X, +Z glTF): dot={dot_cutaway:.3f}")

    def test_triangle_budget(self):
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
