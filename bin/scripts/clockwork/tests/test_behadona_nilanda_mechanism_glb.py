"""Kiểm thẳng file bản cơ khí Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda (A3):
2 clip (`assemble`, `idle`), đủ bánh răng, góc quay khớp động học, thuyền rồng chạy đúng 12 m trên thanh răng
từ nhịp 8 đến nhịp 40 rồi dừng tại bến phải ở nhịp 46–48 và đứng yên trong idle, hướng sculpt quay ra ngoài,
và tổng tam giác <= 900.000."""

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

PROJ = Path(r"E:\Akunarch\projects\behadona-nilanda\clockwork")
SPEC = PROJ / "behadona-nilanda.mechanism.json"
SCRATCH_GLB = Path(r"E:\Akunarch\_archive\p_all\scratch\behadona_nilanda_mech_v1.glb")


def resolve_glb() -> Path:
    if os.environ.get("BEHADONA_MECH_GLB"):
        return Path(os.environ["BEHADONA_MECH_GLB"])
    master = PROJ / "_master" / "behadona-nilanda_mechanism.glb"
    runtime = PROJ / "behadona-nilanda_mechanism.glb"
    found = [p for p in (master, runtime, SCRATCH_GLB) if p.is_file()]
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


class BehadonaNilandaMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = resolve_glb()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa dựng bản cơ khí Behadona-Nilanda ({cls.path})")
        cls.gltf, cls.bin = read_glb(cls.path)
        cls.mech = load_mechanism(SPEC)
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

    def test_boat_translation_12m_and_dock_stop(self):
        times, locs = self.track("BN_dragon_boat", "translation", self.anim_assemble)
        p0 = self.at(times, locs, 0)
        p8 = self.at(times, locs, 8)
        p24 = self.at(times, locs, 24)
        p40 = self.at(times, locs, 40)
        p46 = self.at(times, locs, 46)
        p48 = self.at(times, locs, 48)

        # Nhịp 0..8 đứng tại bến trái
        self.assertAlmostEqual(p8[0] - p0[0], 0.0, places=2)
        # Nhịp 24 đi được nửa quãng đường (~6.0 m)
        self.assertAlmostEqual(p24[0] - p0[0], 6.0, places=1)
        # Nhịp 40 cập bến phải (+12.0 m) và dừng nguyên tại nhịp 46..48
        self.assertAlmostEqual(p40[0] - p0[0], 12.0, places=2)
        self.assertAlmostEqual(p46[0] - p0[0], 12.0, places=2)
        self.assertAlmostEqual(p48[0] - p0[0], 12.0, places=2)

        # Trong clip idle: thuyền đứng yên hoàn toàn (không có channel dịch chuyển hoặc giữ nguyên p48)
        node_idx = self.names.index("BN_dragon_boat")
        idle_boat_chs = [
            c for c in self.anim_idle["channels"]
            if c["target"]["node"] == node_idx and c["target"]["path"] == "translation"
        ]
        if idle_boat_chs:
            itimes, ilocs = self.track("BN_dragon_boat", "translation", self.anim_idle)
            self.assertAlmostEqual(self.at(itimes, ilocs, 0)[0], p48[0], places=2)
            self.assertAlmostEqual(self.at(itimes, ilocs, 8)[0], p48[0], places=2)
        else:
            self.assertEqual(idle_boat_chs, [])

    def test_sculpts_face_outward(self):
        node_by_name = {n.get("name"): n for n in self.gltf["nodes"] if n.get("name")}
        radial_names = [f"BN_maple_tree_{i}" for i in range(15)] + [f"BN_stone_lantern_{i}" for i in range(8)]
        for nm in radial_names:
            self.assertIn(nm, node_by_name, f"Thiếu {nm}")
            node = node_by_name[nm]
            x, _, z = node.get("translation", [0, 0, 0])
            qx, qy, qz, qw = node.get("rotation", [0, 0, 0, 1])
            fx = 2 * (qx * qz + qw * qy)
            fz = 1 - 2 * (qx * qx + qy * qy)
            d = math.hypot(x, z) * math.hypot(fx, fz)
            self.assertGreater((x * fx + z * fz) / d, 0.90, f"{nm} không quay mặt ra ngoài")

        front_names = [f"BN_roof_tier_{i}" for i in range(4)] + ["BN_pavilion_roof", "BN_dragon_boat"]
        for nm in front_names:
            self.assertIn(nm, node_by_name, f"Thiếu {nm}")
            node = node_by_name[nm]
            qx, qy, qz, qw = node.get("rotation", [0, 0, 0, 1])
            fx = 2 * (qx * qz + qw * qy)
            fz = 1 - 2 * (qx * qx + qy * qy)
            fl = math.hypot(fx, fz)
            self.assertGreater(fz / fl, 0.95, f"{nm} không hướng mặt trước về -Y")

    def test_triangle_budget(self):
        tris = 0
        for mesh in self.gltf["meshes"]:
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    tris += self.gltf["accessors"][idx]["count"] // 3
        self.assertLessEqual(tris, 900_000, f"Vượt ngân sách 900.000 tam giác: {tris}")


if __name__ == "__main__":
    unittest.main()
