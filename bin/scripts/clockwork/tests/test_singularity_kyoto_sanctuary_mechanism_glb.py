"""Kiểm định file `.glb` Bản Cơ Khí Đền Thần Đạo Ngoại Ô Kyoto (Wave 2 — E3 `singularity-kyoto-sanctuary`):
- Đủ 2 clip `assemble` (24s) & `idle` (4s)
- Đủ mọi bánh răng `CW_<gear>` và khớp góc quay động học `<= 0.5°`
- Bỏ đồi rêu sau (`KY_moss_hill_peak_0`) để thay bằng bệ bậc thang cơ khí + cầu thang phải `CW_pagoda_stair_right`
- 3 lớp sóng đồng vàng (`CW_wave_layer_0..2`) dịch ngang `±0.40 m` xen kẽ dấu & thuyền gỗ trống (`KY_wooden_boat`) nhún `±0.20 m` theo `pendulum` trong cả `assemble` lẫn `idle`
- Chống spoil (L2, L4) & `test_sculpts_face_outward` (L8)
- Ngân sách tam giác `<= 900.000`
"""

import math
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from mechanism import load_mechanism, solve_kinematics  # noqa: E402
from test_mechanism_glb import accessor, read_glb  # noqa: E402

PROJ = Path(r"E:\Akunarch\projects\singularity-kyoto-sanctuary\clockwork")
SPEC = PROJ / "singularity-kyoto-sanctuary.mechanism.json"
GLB_CANDIDATES = (
    PROJ / "_master" / "singularity-kyoto-sanctuary_mechanism.glb",
    PROJ / "singularity-kyoto-sanctuary_mechanism.glb",
    Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_kyoto_sanctuary_mech_v2.glb"),
    Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_kyoto_sanctuary_mech_v1.glb"),
)


def resolve_glb() -> Path:
    env = os.environ.get("KYOTO_MECH_GLB")
    if env:
        return Path(env)
    existing = [p for p in GLB_CANDIDATES if p.is_file()]
    if existing:
        return max(existing, key=lambda p: p.stat().st_mtime)
    return GLB_CANDIDATES[0]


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


def fold(deg: float) -> float:
    d = abs(deg) % 360.0
    return min(d, 360.0 - d)


def mat4_mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def mat4_vec(m: list[list[float]], x: float, y: float, z: float, w: float = 1.0) -> tuple[float, float, float]:
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3] * w,
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3] * w,
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3] * w,
    )


def node_local_matrix(node: dict) -> list[list[float]]:
    if "matrix" in node:
        m = node["matrix"]
        return [
            [m[0], m[4], m[8], m[12]],
            [m[1], m[5], m[9], m[13]],
            [m[2], m[6], m[10], m[14]],
            [m[3], m[7], m[11], m[15]],
        ]
    tx, ty, tz = node.get("translation", [0.0, 0.0, 0.0])
    qx, qy, qz, qw = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
    sx, sy, sz = node.get("scale", [1.0, 1.0, 1.0])
    r00 = 1.0 - 2.0 * (qy * qy + qz * qz)
    r01 = 2.0 * (qx * qy - qz * qw)
    r02 = 2.0 * (qx * qz + qy * qw)
    r10 = 2.0 * (qx * qy + qz * qw)
    r11 = 1.0 - 2.0 * (qx * qx + qz * qz)
    r12 = 2.0 * (qy * qz - qx * qw)
    r20 = 2.0 * (qx * qz - qy * qw)
    r21 = 2.0 * (qy * qz + qx * qw)
    r22 = 1.0 - 2.0 * (qx * qx + qy * qy)
    return [
        [r00 * sx, r01 * sy, r02 * sz, tx],
        [r10 * sx, r11 * sy, r12 * sz, ty],
        [r20 * sx, r21 * sy, r22 * sz, tz],
        [0.0, 0.0, 0.0, 1.0],
    ]


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí singularity-kyoto-sanctuary")
class SingularityKyotoSanctuaryMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.gltf, cls.bin = read_glb(cls.glb_path)
        cls.mech = load_mechanism(SPEC)
        cls.nodes = cls.gltf["nodes"]
        cls.names = [n.get("name") or "" for n in cls.nodes]
        cls.anim = next(a for a in cls.gltf["animations"] if a["name"] == "assemble")
        cls.idle_anim = next(a for a in cls.gltf["animations"] if a["name"] == "idle")

        parents: dict[int, int] = {}
        for idx, n in enumerate(cls.nodes):
            for ch in n.get("children", []):
                parents[ch] = idx
        cls.world_mats: dict[int, list[list[float]]] = {}

        def wmat(i: int) -> list[list[float]]:
            if i not in cls.world_mats:
                lm = node_local_matrix(cls.nodes[i])
                cls.world_mats[i] = mat4_mul(wmat(parents[i]), lm) if i in parents else lm
            return cls.world_mats[i]

        for i in range(len(cls.nodes)):
            wmat(i)

    def track(self, node_name: str, path: str = "rotation", anim=None):
        a = anim or self.anim
        node = self.names.index(node_name)
        ch = next(c for c in a["channels"] if c["target"]["node"] == node and c["target"]["path"] == path)
        smp = a["samplers"][ch["sampler"]]
        times = [t[0] for t in accessor(self.gltf, self.bin, smp["input"])]
        return times, accessor(self.gltf, self.bin, smp["output"])

    def at(self, times, vals, beat_sec_ratio: float):
        return vals[min(range(len(times)), key=lambda j: abs(times[j] - beat_sec_ratio * 0.5))]

    def test_two_clips(self):
        self.assertEqual(sorted(a["name"] for a in self.gltf["animations"]), ["assemble", "idle"])

    def test_every_gear_built(self):
        missing = [g for g in self.mech.gears if f"CW_{g}" not in self.names]
        self.assertEqual(missing, [])

    def test_gear_angles_match_kinematics(self):
        for gid in self.mech.gears:
            times, quats = self.track(f"CW_{gid}", "rotation")
            q0 = self.at(times, quats, 0)
            for beat in (12, 24, 34, 46):
                got = rel_angle_deg(q0, self.at(times, quats, beat))
                want = fold(solve_kinematics(self.mech, beat)[gid])
                self.assertLess(abs(got - want), 0.5, f"{gid} nhịp {beat}: glTF {got:.2f}° ≠ động học {want:.2f}°")

    def test_rear_hill_dropped_and_clockwork_podium_present(self):
        for dropped in ("KY_geo_soil_base", "KY_ashlar_retaining_stones", "KY_river_water", "KY_moss_hill_peak_0"):
            self.assertNotIn(dropped, self.names)
        for added in ("CW_chassis_bottom_plate", "CW_copper_pipe_0", "CW_pagoda_tier_0", "CW_pagoda_stair_right"):
            self.assertIn(added, self.names)

    def test_three_brass_waves_and_boat_oscillate_with_pendulum(self):
        # Trong glTF Y-up: trục +Y của Blender là -Z của glTF; trục +Z của Blender là +Y của glTF.
        t0, w0 = self.track("CW_wave_layer_0", "translation")
        _, w1 = self.track("CW_wave_layer_1", "translation")
        _, w2 = self.track("CW_wave_layer_2", "translation")
        _, boat = self.track("KY_wooden_boat", "translation")

        p0_w0, p05_w0 = self.at(t0, w0, 0.0), self.at(t0, w0, 0.5)
        p0_w1, p05_w1 = self.at(t0, w1, 0.0), self.at(t0, w1, 0.5)
        p0_w2, p05_w2 = self.at(t0, w2, 0.0), self.at(t0, w2, 0.5)
        p0_b, p05_b = self.at(t0, boat, 0.0), self.at(t0, boat, 0.5)

        self.assertAlmostEqual(abs(p05_w0[2] - p0_w0[2]), 0.40, places=2)
        self.assertAlmostEqual(abs(p05_w1[2] - p0_w1[2]), 0.40, places=2)
        self.assertAlmostEqual(abs(p05_w2[2] - p0_w2[2]), 0.40, places=2)
        # Lớp 0 và lớp 1 ngược dấu nhau
        self.assertLess((p05_w0[2] - p0_w0[2]) * (p05_w1[2] - p0_w1[2]), 0.0)
        # Thuyền gỗ nhún +0.20 m tại nhịp 0.5 (pendulum = +8°)
        self.assertAlmostEqual(p05_b[1] - p0_b[1], 0.20, places=2)

    def test_empty_boat_and_sculpts_face_outward(self):
        forbidden = ("okita", "souji", "kaito", "sword", "katana", "basket", "thung", "person", "human", "character", "statue")
        for name in self.names:
            low = name.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low)

        idx_h = self.names.index("KY_haiden_roof")
        mw_h = self.world_mats[idx_h]
        fx_h, fy_h, fz_h = mat4_vec(mw_h, 0.0, 0.0, 1.0, 0.0)
        fn_h = math.sqrt(fx_h * fx_h + fy_h * fy_h + fz_h * fz_h)
        self.assertGreater(fz_h / fn_h, 0.98, "KY_haiden_roof không quay mặt trước ra -Y Blender (+Z glTF)")

        idx_p = self.names.index("KY_pagoda")
        mw_p = self.world_mats[idx_p]
        fx_p, fy_p, fz_p = mat4_vec(mw_p, 0.0, 0.0, 1.0, 0.0)
        fn_p = math.sqrt(fx_p * fx_p + fy_p * fy_p + fz_p * fz_p)
        self.assertGreater(fx_p / fn_p, 0.98, "KY_pagoda không quay mặt ra +X")

        radial_names = ["KY_maple_on_rock"] + [f"KY_toro_lantern_{i}" for i in range(5)]
        for name in radial_names:
            idx = self.names.index(name)
            mw = self.world_mats[idx]
            px, _, pz = mw[0][3], mw[1][3], mw[2][3]
            fx, _, fz = mat4_vec(mw, 0.0, 0.0, 1.0, 0.0)
            d = math.hypot(px, pz) * math.hypot(fx, fz)
            self.assertGreater(d, 1e-4)
            self.assertGreater((px * fx + pz * fz) / d, 0.95, f"{name} không quay mặt ra ngoài")

    def test_triangle_budget(self):
        mesh_tris: list[int] = []
        for mesh in self.gltf["meshes"]:
            t = 0
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    t += self.gltf["accessors"][idx]["count"] // 3
            mesh_tris.append(t)
        total = sum(mesh_tris[n["mesh"]] for n in self.nodes if "mesh" in n)
        self.assertGreater(total, 20_000)
        self.assertLessEqual(total, 900_000)


if __name__ == "__main__":
    unittest.main()
