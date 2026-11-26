"""Kiểm định file `.glb` Bản Cơ Khí Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh
(Wave 4 — E8-A `singularity-grey-ash-buffer`, `project_id: 1932`):
- Đủ 2 clip `assemble` (24s) & `idle` (4s)
- Đủ mọi bánh răng `CW_<gear>` + thanh răng `CW_r_train` và sai số góc quay động học `<= 0.5°`
- Bỏ khối đất đá địa chất (`GAB_cutaway_geological_block`), lòng sông bùn (`GAB_dry_riverbed`) & vỏ kính tòa chọc trời trái (`GAB_skyscraper_spire`);
  thay bằng khung bệ thép tán đinh + 3 ống đồng đỏ, lòng sông thép (`CW_steel_river_channel`), giàn thép hở (`CW_skyscraper_spire_frame`)
  và vành răng quanh chảo ra-đa (`CW_radar_toothed_rim`)
- Đoàn tàu 3 toa (`GAB_diesel_train`) tịnh tiến đúng `12,0 m` (`± 0,15 m`) dọc cầu cạn vào hầm trong nhịp `10–34`
- 2 rô-to tua-bin gió (`GAB_turbine_rotor_1`, `GAB_turbine_rotor_2`) và mâm chảo ra-đa (`GAB_radar_dish_assembly`) quay đúng động học
- Biển trên cửa hầm đường sắt (`GAB_tunnel_sign_blank`) để trống 100%, chống spoil L2/L4, `test_sculpts_face_outward` (L8) & tam giác `<= 900.000`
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

PROJ = Path(r"E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork")
SPEC = PROJ / "singularity-grey-ash-buffer.mechanism.json"
SCRATCH_DIR = Path(r"E:\Akunarch\_archive\p_all\scratch")
GLB_CANDIDATES = (
    *sorted(SCRATCH_DIR.glob("singularity_grey_ash_buffer_mech_v*.glb")),
    PROJ / "singularity-grey-ash-buffer_mechanism.glb",
)


def resolve_glb() -> Path:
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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí singularity-grey-ash-buffer")
class SingularityGreyAshBufferMechanismGlbTest(unittest.TestCase):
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

    def test_two_clips_duration(self):
        self.assertEqual(sorted(a["name"] for a in self.gltf["animations"]), ["assemble", "idle"])
        t_asm, _ = self.track("CW_g_esc", "rotation", self.anim)
        t_idl, _ = self.track("CW_g_esc", "rotation", self.idle_anim)
        self.assertAlmostEqual(max(t_asm), 24.0, delta=0.1)
        self.assertAlmostEqual(max(t_idl), 4.0, delta=0.1)

    def test_every_gear_and_rack_built(self):
        missing = [g for g in self.mech.gears if f"CW_{g}" not in self.names]
        self.assertEqual(missing, [])
        self.assertIn("CW_r_train", self.names)
        self.assertIn("GAB_tunnel_sign_blank", self.names)

    def test_gear_angles_match_kinematics(self):
        for gid in self.mech.gears:
            times, quats = self.track(f"CW_{gid}", "rotation")
            q0 = self.at(times, quats, 0)
            for beat in (6, 16, 28, 44):
                got = rel_angle_deg(q0, self.at(times, quats, beat))
                want = fold(solve_kinematics(self.mech, beat)[gid])
                self.assertLess(abs(got - want), 0.5, f"{gid} nhịp {beat}: glTF {got:.2f}° ≠ động học {want:.2f}°")

    def test_train_translates_12m_on_beats_10_to_34(self):
        times, locs = self.track("GAB_diesel_train", "translation", self.anim)
        p0 = self.at(times, locs, 0)
        p10 = self.at(times, locs, 10)
        p22 = self.at(times, locs, 22)
        p34 = self.at(times, locs, 34)
        p48 = self.at(times, locs, 48)
        d0_10 = math.dist(p0, p10)
        d10_22 = math.dist(p10, p22)
        d10_34 = math.dist(p10, p34)
        d34_48 = math.dist(p34, p48)
        self.assertLess(d0_10, 0.05)
        self.assertAlmostEqual(d10_22, 6.0, delta=0.12)
        self.assertAlmostEqual(d10_34, 12.0, delta=0.12)
        self.assertLess(d34_48, 0.05)

    def test_turbines_and_radar_animated(self):
        for r_node in ("GAB_turbine_rotor_1", "GAB_turbine_rotor_2", "GAB_radar_dish_assembly"):
            times, quats = self.track(r_node, "rotation", self.anim)
            q4 = self.at(times, quats, 4)
            q25 = self.at(times, quats, 25)
            self.assertGreater(rel_angle_deg(q4, q25), 15.0, f"{r_node} không quay trong clip assemble")

    def test_real_dirt_dropped_and_clockwork_replacements_present(self):
        for dropped in ("GAB_cutaway_geological_block", "GAB_dry_riverbed", "GAB_skyscraper_spire"):
            self.assertNotIn(dropped, self.names)
        for added in (
            "CW_steel_chassis",
            "CW_steel_river_channel",
            "CW_skyscraper_spire_frame",
            "CW_radar_toothed_rim",
            "CW_copper_pipe_0",
            "CW_copper_pipe_1",
            "CW_copper_pipe_2",
            "CW_pendulum_bob",
        ):
            self.assertIn(added, self.names)

    def test_sculpts_face_outward_and_anti_spoiler(self):
        forbidden = {
            "person", "character", "soldier", "guard", "scientist", "logo",
            "wtc", "freedom", "empire", "goldengate", "pha", "tenka", "fiora", "tom", "dona",
        }
        for name in self.names:
            tokens = set(re.split(r"[^a-z0-9]+", name.lower()))
            self.assertFalse(forbidden & tokens, f"Vi phạm chống spoil trên '{name}'")

        cam_x, cam_z = 6.8 / math.hypot(6.8, 7.6), 7.6 / math.hypot(6.8, 7.6)
        for sc_name in ("CW_skyscraper_spire_frame", "GAB_skyscraper_artdeco", *[f"GAB_rubble_pile_{i}" for i in range(8)]):
            idx = self.names.index(sc_name)
            mw = self.world_mats[idx]
            fx, fy, fz = mat4_vec(mw, 0.0, 0.0, 1.0, 0.0)
            fn = math.sqrt(fx * fx + fy * fy + fz * fz)
            self.assertAlmostEqual(fy / fn, 0.0, delta=0.05)
            dot_cam = (fx * cam_x + fz * cam_z) / fn
            self.assertGreater(dot_cam, 0.85, f"{sc_name} không hướng mặt trước ra camera: {dot_cam:.3f}")

        t_idx = self.names.index("GAB_diesel_train")
        tmw = self.world_mats[t_idx]
        fx, fy, fz = mat4_vec(tmw, 0.0, 0.0, 1.0, 0.0)
        fn = math.sqrt(fx * fx + fy * fy + fz * fz)
        self.assertAlmostEqual(fy / fn, 0.0, delta=0.05)
        dot_cam_t = (fx * cam_x + fz * cam_z) / fn
        self.assertGreater(dot_cam_t, 0.62, f"GAB_diesel_train không hướng mặt hông ra camera: {dot_cam_t:.3f}")

    def test_triangle_budget(self):
        accs = self.gltf["accessors"]
        meshes = self.gltf["meshes"]
        total_tris = 0
        for n in self.nodes:
            if "mesh" not in n:
                continue
            for prim in meshes[n["mesh"]]["primitives"]:
                if "indices" in prim:
                    total_tris += accs[prim["indices"]]["count"] // 3
                else:
                    total_tris += accs[prim["attributes"]["POSITION"]]["count"] // 3
        self.assertGreater(total_tris, 30_000)
        self.assertLessEqual(total_tris, 900_000)


if __name__ == "__main__":
    unittest.main()
