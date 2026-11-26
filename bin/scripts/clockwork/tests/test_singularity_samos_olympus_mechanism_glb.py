"""Kiểm định file `.glb` Bản Cơ Khí Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus (Wave 3 — E5 `singularity-samos-olympus`):
- Đủ 2 clip `assemble` (24s) & `idle` (4s)
- Đủ mọi bánh răng `CW_<gear>` và sai số góc quay động học `<= 0.5°`
- Bỏ bệ lục giác cẩm thạch (`SM_hex_marble_rim`), vách núi cẩm thạch (`SM_pentelic_cliff_massif`) & phù điêu trán tường (`SM_pediment_relief`); thay bằng bệ kính sóng vàng, núi thép đa diện, vòm lưới vàng kính và 3 bánh răng trán tường `g_ped1..g_ped3`
- Giàn nâng cắt kéo Exedra (`CW_exedra_platform` + `ls_ex1..ls_ex3`) nâng đúng `+2,0 m` trong nhịp `4–16`
- 4 bánh xe nước `g_ww1..g_ww4` + `CW_waterwheel_1..4` quay đúng động học
- 2 hàng mái chèo thuyền Trireme (`CW_trireme_oars_port`, `CW_trireme_oars_starboard`) đung đưa `±12°` theo `pendulum` trong cả `assemble` và `idle`
- Chống spoil (L2, L4), `test_sculpts_face_outward` (L8) và ngân sách tam giác `<= 900.000`
"""

import math
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from mechanism import load_mechanism, solve_kinematics  # noqa: E402
from test_mechanism_glb import accessor, read_glb  # noqa: E402

PROJ = Path(r"E:\Akunarch\projects\singularity-samos-olympus\clockwork")
SPEC = PROJ / "singularity-samos-olympus.mechanism.json"
SCRATCH_DIR = Path(r"E:\Akunarch\_archive\p_all\scratch")
GLB_CANDIDATES = (
    Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_samos_olympus_mech_v2.glb"),
    Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_samos_olympus_mech_v1.glb"),
    PROJ / "singularity-samos-olympus_mechanism.glb",
)


def resolve_glb() -> Path:
    scratch_versions = sorted(SCRATCH_DIR.glob("singularity_samos_olympus_mech_v*.glb")) if SCRATCH_DIR.is_dir() else []
    existing = [p for p in (*scratch_versions, *GLB_CANDIDATES) if p.is_file()]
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí singularity-samos-olympus")
class SingularitySamosOlympusMechanismGlbTest(unittest.TestCase):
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

    def at(self, times, vals, beat_num: float):
        return vals[min(range(len(times)), key=lambda j: abs(times[j] - beat_num * 0.5))]

    def test_two_clips(self):
        self.assertEqual(sorted(a["name"] for a in self.gltf["animations"]), ["assemble", "idle"])

    def test_every_gear_and_leadscrew_built(self):
        missing = [g for g in self.mech.gears if f"CW_{g}" not in self.names]
        self.assertEqual(missing, [])
        for ls_id in ("ls_ex1", "ls_ex2", "ls_ex3"):
            self.assertIn(f"CW_{ls_id}", self.names)

    def test_gear_angles_match_kinematics(self):
        for gid in self.mech.gears:
            times, quats = self.track(f"CW_{gid}", "rotation")
            q0 = self.at(times, quats, 0)
            for beat in (8, 16, 28, 44):
                got = rel_angle_deg(q0, self.at(times, quats, beat))
                want = fold(solve_kinematics(self.mech, beat)[gid])
                self.assertLess(abs(got - want), 0.5, f"{gid} nhịp {beat}: glTF {got:.2f}° ≠ động học {want:.2f}°")

    def test_real_cliff_dropped_and_clockwork_replacements_present(self):
        for dropped in ("SM_hex_marble_rim", "SM_aegean_sea_water", "SM_pentelic_cliff_massif", "SM_pediment_relief"):
            self.assertNotIn(dropped, self.names)
        for added in (
            "CW_basin_left_glass",
            "CW_basin_right_glass",
            "CW_steel_cliff_facet_0",
            "CW_scissor_arm_pos",
            "CW_scissor_arm_neg",
            "CW_stair_golden_rack",
            "SM_temple_gold_dome_lat_ring_0",
        ):
            self.assertIn(added, self.names)

    def test_exedra_scissor_lift_rises_2m_on_4_16(self):
        # glTF Y-up: trục Z của Blender trở thành trục Y (+Y) của glTF
        times, locs = self.track("CW_exedra_platform", "translation", self.anim)
        y4 = self.at(times, locs, 4.0)[1]
        y10 = self.at(times, locs, 10.0)[1]
        y16 = self.at(times, locs, 16.0)[1]
        y46 = self.at(times, locs, 46.0)[1]
        self.assertAlmostEqual(y10 - y4, 1.0, delta=0.05)
        self.assertAlmostEqual(y16 - y4, 2.0, delta=0.05)
        self.assertAlmostEqual(y46 - y4, 2.0, delta=0.05)

    def test_trireme_oars_oscillate_in_assemble_and_idle(self):
        for oar_node in ("CW_trireme_oars_port", "CW_trireme_oars_starboard"):
            for clip in (self.anim, self.idle_anim):
                times, quats = self.track(oar_node, "rotation", clip)
                q0 = self.at(times, quats, 0.0)
                q_peak = self.at(times, quats, 0.5)
                self.assertAlmostEqual(rel_angle_deg(q0, q_peak), 12.0, delta=0.5)

    def test_anti_spoiler_and_sculpts_face_outward(self):
        forbidden = {"fiora", "tom", "zeus", "apollo", "pha", "arrow", "bow", "crew", "sailor", "person", "character"}
        for name in self.names:
            tokens = set(re.split(r"[^a-z0-9]+", name.lower()))
            self.assertFalse(forbidden & tokens, f"Vi phạm chống spoil L2/L4: {name}")

        for front_name in ("SM_statue_temple_porch", "SM_statue_stair_left", "SM_statue_stair_right"):
            idx = self.names.index(front_name)
            mw = self.world_mats[idx]
            fx, fy, fz = mat4_vec(mw, 0.0, 0.0, 1.0, 0.0)
            fn = math.sqrt(fx * fx + fy * fy + fz * fz)
            self.assertGreater(fz / fn, 0.98, f"{front_name} không quay mặt ra -Y/+Z glTF")

        for radial_name in ("SM_statue_fountain", "SM_olive_tree", "SM_trireme_ship"):
            idx = self.names.index(radial_name)
            mw = self.world_mats[idx]
            px, _, pz = mw[0][3], mw[1][3], mw[2][3]
            fx, _, fz = mat4_vec(mw, 0.0, 0.0, 1.0, 0.0)
            d = math.hypot(px, pz) * math.hypot(fx, fz)
            self.assertGreater(d, 1e-4)
            self.assertGreater((px * fx + pz * fz) / d, 0.95, f"{radial_name} không quay mặt ra ngoài")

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
        self.assertGreater(total, 30_000)
        self.assertLessEqual(total, 900_000)


if __name__ == "__main__":
    unittest.main()
