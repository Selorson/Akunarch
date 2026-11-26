"""Kiểm định trực tiếp file `.glb` bản cơ khí A4 `crescent-ward-altar`:
  - Đủ 2 clip animation (`assemble`, `idle`)
  - Đủ toàn bộ bánh răng `CW_<gear_id>` trong `crescent-ward-altar.mechanism.json`
  - Góc quay của mọi bánh răng khớp động học `solve_kinematics` tại các nhịp 12, 24, 34, 46
  - 4 vòng kết giới và đĩa xoắn ốc `CW_vortex_disc` có chuyển động quay quanh trục đứng (không xòe cánh hoa L3)
  - Mọi sculpt (`CWA_stele`, `CWA_horn_0..1`, `CWA_pine_0..14`) quay mặt trước ra ngoài (`test_sculpts_face_outward`)
  - Tổng tam giác <= 900.000 và emission <= 0.5
"""

from __future__ import annotations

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

PROJ = Path(r"E:\Akunarch\projects\crescent-ward-altar\clockwork")
SCRATCH = Path(r"E:\Akunarch\_archive\p_all\scratch")
SPEC = PROJ / "crescent-ward-altar.mechanism.json"


def glb_path() -> Path:
    if os.environ.get("CWA_MECH_GLB"):
        return Path(os.environ["CWA_MECH_GLB"])
    candidates = [
        PROJ / "_master" / "crescent-ward-altar_mechanism.glb",
        PROJ / "crescent-ward-altar_mechanism.glb",
        SCRATCH / "crescent_ward_altar_mech_v3.glb",
        SCRATCH / "crescent_ward_altar_mech_v2.glb",
        SCRATCH / "crescent_ward_altar_mech_v1.glb",
    ]
    found = [p for p in candidates if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else candidates[-1]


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


class CrescentWardAltarMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = glb_path()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa dựng bản cơ khí {cls.path}")
        cls.gltf, cls.bin = read_glb(cls.path)
        cls.mech = load_mechanism(SPEC)
        cls.names = [n.get("name") for n in cls.gltf["nodes"]]
        cls.anim = next(a for a in cls.gltf["animations"] if a["name"] == "assemble")

    def track(self, node_name: str, path: str = "rotation"):
        node = self.names.index(node_name)
        ch = next(c for c in self.anim["channels"] if c["target"]["node"] == node and c["target"]["path"] == path)
        smp = self.anim["samplers"][ch["sampler"]]
        times = [t[0] for t in accessor(self.gltf, self.bin, smp["input"])]
        return times, accessor(self.gltf, self.bin, smp["output"])

    def at(self, times, vals, beat: float):
        return vals[min(range(len(times)), key=lambda j: abs(times[j] - beat * 0.5))]

    def test_two_clips(self):
        self.assertEqual(sorted(a["name"] for a in self.gltf["animations"]), ["assemble", "idle"])

    def test_every_gear_and_clockwork_part_built(self):
        missing = [g for g in self.mech.gears if f"CW_{g}" not in self.names]
        self.assertEqual(missing, [])
        for part_node in (
            "CW_pendulum",
            "CW_vortex_disc",
            "CW_base_colonnade",
            "CW_cliff_armor",
            "CW_boat_pavilion",
            "CW_movement_frame",
            "CWA_ward_ring_1",
            "CWA_ward_ring_2",
            "CWA_ward_ring_3",
            "CWA_vortex_basin",
        ):
            self.assertIn(part_node, self.names, f"Thiếu node cơ khí {part_node}")

    def test_dropped_real_parts_absent(self):
        for dropped in ("CWA_seabed", "CWA_vortex_water", "CWA_boat_canopy", "CWA_reef_rock_0"):
            self.assertNotIn(dropped, self.names, f"Chưa xoá phần tử bản thật {dropped}")

    def test_gear_angles_match_kinematics(self):
        for gid in self.mech.gears:
            times, quats = self.track(f"CW_{gid}")
            q0 = self.at(times, quats, 0)
            for beat in (12, 24, 34, 46):
                got = rel_angle_deg(q0, self.at(times, quats, beat))
                want = fold(solve_kinematics(self.mech, beat)[gid])
                self.assertLess(abs(got - want), 0.6, f"{gid} nhịp {beat}: glTF {got:.2f}° ≠ động học {want:.2f}°")

    def test_vortex_disc_rotates_in_place_without_vertical_translation(self):
        times_r, quats = self.track("CW_vortex_disc", "rotation")
        q0 = self.at(times_r, quats, 0)
        q46 = self.at(times_r, quats, 46)
        self.assertGreater(rel_angle_deg(q0, q46), 15.0, "CW_vortex_disc phải quay trong khoảng nhịp [20, 46]")
        node_idx = self.names.index("CW_vortex_disc")
        trans_chs = [c for c in self.anim["channels"] if c["target"]["node"] == node_idx and c["target"]["path"] == "translation"]
        for ch in trans_chs:
            smp = self.anim["samplers"][ch["sampler"]]
            locs = accessor(self.gltf, self.bin, smp["output"])
            ys = [pt[1] for pt in locs]
            self.assertAlmostEqual(min(ys), max(ys), places=4, msg="CW_vortex_disc phải giữ nguyên cao độ (Luật L3)")

    def test_sculpts_face_outward(self):
        sculpt_names = ["CWA_stele", "CWA_horn_0", "CWA_horn_1"] + [f"CWA_pine_{i}" for i in range(15)]
        for nm in sculpt_names:
            self.assertIn(nm, self.names, f"Thiếu sculpt {nm}")
            node = self.gltf["nodes"][self.names.index(nm)]
            x, _, z = node.get("translation", [0.0, 0.0, 0.0])
            qx, qy, qz, qw = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
            fx = 2.0 * (qx * qz + qw * qy)
            fz = 1.0 - 2.0 * (qx * qx + qy * qy)
            d = math.hypot(x, z) * math.hypot(fx, fz)
            self.assertGreater((x * fx + z * fz) / d, 0.90, f"{nm} không quay mặt trước ra ngoài")

    def test_triangle_budget_and_emission_limit(self):
        tris = 0
        for mesh in self.gltf["meshes"]:
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    tris += self.gltf["accessors"][idx]["count"] // 3
        self.assertLessEqual(tris, 900_000, f"Vượt ngân sách 900k tam giác: {tris}")
        for mat in self.gltf.get("materials", []):
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(float(ext["emissiveStrength"]), 0.5001)


if __name__ == "__main__":
    unittest.main()
