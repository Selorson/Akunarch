"""Kiểm thẳng file bản cơ khí Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà (E4-B):
2 clip (`assemble`, `idle`), đủ 51 bánh răng + trục vít me `CW_ls_lift`, góc quay khớp động học (sai số <= 0.5°),
giàn cắt kéo nâng Cụm đền trái đúng +4,0 m trong nhịp 6–22 và giữ nguyên tới hết clip,
tủ kính 8 cạnh + hộp bệ thép 2 khoang + núi thép đa diện (đã bỏ đế đá bản thật),
24 sculpt quay mặt về tiền cảnh, chống spoil nghiêm ngặt, và tổng tam giác <= 900.000."""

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

PROJ = Path(r"E:\Akunarch\projects\singularity-mount-meru\clockwork")
SPEC = PROJ / "singularity-mount-meru.mechanism.json"
SCRATCH_V2 = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_mount_meru_mech_v2.glb")
SCRATCH_GLB = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_mount_meru_mech_v1.glb")


def resolve_glb() -> Path:
    if os.environ.get("MOUNT_MERU_MECH_GLB"):
        return Path(os.environ["MOUNT_MERU_MECH_GLB"])
    master = PROJ / "_master" / "singularity-mount-meru_mechanism.glb"
    runtime = PROJ / "singularity-mount-meru_mechanism.glb"
    found = [p for p in (master, runtime, SCRATCH_V2, SCRATCH_GLB) if p.is_file()]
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


class SingularityMountMeruMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = resolve_glb()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa dựng bản cơ khí Singularity-Mount-Meru ({cls.path})")
        cls.gltf, cls.bin = read_glb(cls.path)
        cls.mech = load_mechanism(SPEC)
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.names = [n.get("name") for n in cls.gltf["nodes"]]
        cls.node_mats = world_node_mats(cls.gltf)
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

    def test_every_gear_lead_screw_and_clockwork_conversion_present(self):
        missing = [g for g in self.mech.gears if f"CW_{g}" not in self.names]
        self.assertEqual(missing, [])
        self.assertIn("CW_ls_lift", self.names)
        self.assertIn("CW_ls_lift_thread", self.names)
        self.assertIn("CW_two_bay_base_box", self.names)
        self.assertIn("CW_octagonal_glass_cabinet", self.names)
        self.assertIn("CW_dial_pointer", self.names)
        self.assertIn("CW_left_temple_lift", self.names)
        self.assertIn("CW_scissor_low_a", self.names)
        self.assertIn("CW_scissor_up_a", self.names)
        self.assertIn("CW_lower_shrine_turntable", self.names)
        # Đã bỏ đế đá MM_SubBase của bản thật
        self.assertNotIn("MM_SubBase", self.names)

        # Chống spoil nghiêm ngặt
        forbidden_tokens = ("deva", "throne", "arrow", "diet_than", "golden_stone", "lightning", "spear", "gae_bulg")
        bad = [n for n in self.names if n and any(t in n.lower() for t in forbidden_tokens)]
        self.assertEqual(bad, [])

    def test_gear_angles_match_kinematics(self):
        for gid in self.mech.gears:
            times, quats = self.track(f"CW_{gid}", "rotation")
            q0 = self.at(times, quats, 0)
            for beat in (10, 18, 30, 46):
                got = rel_angle_deg(q0, self.at(times, quats, beat))
                want = fold(solve_kinematics(self.mech, beat)[gid])
                self.assertLess(abs(got - want), 0.5, f"{gid} nhịp {beat}: glTF {got:.2f}° ≠ động học {want:.2f}°")

    def test_scissor_lift_rises_4m_in_beats_6_to_22_and_holds(self):
        # Trong glTF Y-up, trục nâng +Z Blender tương ứng +Y glTF
        times, pos = self.track("CW_left_temple_lift", "translation", self.anim_assemble)
        y0 = self.at(times, pos, 0)[1]
        y6 = self.at(times, pos, 6)[1]
        y14 = self.at(times, pos, 14)[1]
        y22 = self.at(times, pos, 22)[1]
        y48 = self.at(times, pos, 48)[1]

        self.assertAlmostEqual(y6 - y0, 0.0, places=3)
        self.assertAlmostEqual(y14 - y0, 2.0, places=2)
        self.assertAlmostEqual(y22 - y0, 4.0, places=2)
        self.assertAlmostEqual(y48 - y0, 4.0, places=2)

        # Khớp giữa giàn cắt kéo dịch chuyển đúng 1/2 hành trình (+2,0 m) và các tay đòn mở góc
        m_times, m_pos = self.track("CW_scissor_mid_bar", "translation", self.anim_assemble)
        self.assertAlmostEqual(self.at(m_times, m_pos, 22)[1] - self.at(m_times, m_pos, 0)[1], 2.0, places=2)
        a_times, a_quats = self.track("CW_scissor_low_a", "rotation", self.anim_assemble)
        self.assertGreater(rel_angle_deg(self.at(a_times, a_quats, 6), self.at(a_times, a_quats, 22)), 12.0)

    def test_sculpts_face_outward(self):
        cam_x, cam_z = 6.8 / math.hypot(6.8, 7.6), 7.6 / math.hypot(6.8, 7.6)
        sculpt_names = (
            [f"MM_shikhara_{i}" for i in range(12)]
            + [f"MM_chhatri_{i}" for i in range(8)]
            + [f"MM_mandapa_{i}" for i in range(4)]
        )
        for nm in sculpt_names:
            self.assertIn(nm, self.node_mats, f"Thiếu {nm}")
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater(fl, 1e-5)
            dot = (fx * cam_x + fz * cam_z) / fl
            self.assertGreater(dot, 0.60, f"{nm} quay lưng khỏi góc nhìn tiền cảnh: dot={dot:.3f}")

    def test_triangle_budget_and_textured_materials(self):
        instanced_tris = 0
        for nd in self.gltf["nodes"]:
            if "mesh" in nd:
                for p in self.gltf["meshes"][nd["mesh"]]["primitives"]:
                    idx = p.get("indices")
                    if idx is not None:
                        instanced_tris += self.gltf["accessors"][idx]["count"] // 3
        self.assertLessEqual(instanced_tris, 900_000, f"Vượt ngân sách 900.000 tam giác: {instanced_tris}")
        self.assertGreaterEqual(instanced_tris, 40_000)

        for mat in self.gltf.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Material thiếu texture: {mat.get('name')}")
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(ext["emissiveStrength"], 0.55)


if __name__ == "__main__":
    unittest.main()
