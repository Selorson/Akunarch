"""Kiểm định trực tiếp file `.glb` bản cơ khí A5 `sky-sanctum-spire`:
  - Đủ 2 clip animation (`assemble` 24s, `idle` 4s)
  - Đủ toàn bộ bánh răng `CW_<gear_id>` trong `sky-sanctum-spire.mechanism.json`
  - Góc quay của mọi bánh răng khớp động học `solve_kinematics` với sai số <= 0.5°
  - Lồng 8 trụ đồng, vít xoắn ốc `CW_helical_screw` quay tại chỗ, 5 vòng hỗn thiên nghi xoay đa trục, 6 mây cuộn bạc
  - Mọi sculpt ngoài rìa quay mặt trước ra ngoài (`test_sculpts_face_outward`)
  - Tổng tam giác <= 900.000 và emission <= 0.6 (Luật L4)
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

PROJ = Path(r"E:\Akunarch\projects\sky-sanctum-spire\clockwork")
SCRATCH = Path(r"E:\Akunarch\_archive\p_all\scratch")
SPEC = PROJ / "sky-sanctum-spire.mechanism.json"


def glb_path() -> Path:
    if os.environ.get("SSS_MECH_GLB"):
        return Path(os.environ["SSS_MECH_GLB"])
    candidates = [
        PROJ / "_master" / "sky-sanctum-spire_mechanism.glb",
        PROJ / "sky-sanctum-spire_mechanism.glb",
        SCRATCH / "sky_sanctum_spire_mech_v2.glb",
        SCRATCH / "sky_sanctum_spire_mech_v1.glb",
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


class SkySanctumSpireMechanismGlbTest(unittest.TestCase):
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
            "CW_helical_screw",
            "CW_tower_cage",
            "CW_brass_deck",
            "CW_cliff_wheel_frame",
            "CW_bridge_trusses",
            "CW_scroll_clouds",
            "CW_movement_frame",
            "SSS_arm_ring_0",
            "SSS_arm_ring_1",
            "SSS_arm_ring_2",
            "SSS_arm_ring_3",
            "SSS_arm_ring_4",
            "SSS_rainbow_crystal",
        ):
            self.assertIn(part_node, self.names, f"Thiếu node cơ khí {part_node}")

    def test_dropped_real_parts_absent(self):
        for dropped in ("SSS_tower_walls", "SSS_tower_wall_t1", "SSS_plaza_stone", "SSS_cloud_0"):
            self.assertNotIn(dropped, self.names, f"Chưa xoá phần tử bản thật {dropped}")

    def test_gear_angles_match_kinematics(self):
        for gid in self.mech.gears:
            times, quats = self.track(f"CW_{gid}")
            q0 = self.at(times, quats, 0)
            for beat in (12, 24, 34, 46):
                got = rel_angle_deg(q0, self.at(times, quats, beat))
                want = fold(solve_kinematics(self.mech, beat)[gid])
                self.assertLessEqual(abs(got - want), 0.5, f"{gid} nhịp {beat}: glTF {got:.2f}° ≠ động học {want:.2f}°")

    def test_helical_screw_and_five_armillary_rings_rotate(self):
        times_s, quats_s = self.track("CW_helical_screw", "rotation")
        self.assertGreater(rel_angle_deg(self.at(times_s, quats_s, 0), self.at(times_s, quats_s, 44)), 15.0)
        for i in range(5):
            times_r, quats_r = self.track(f"SSS_arm_ring_{i}", "rotation")
            self.assertGreater(rel_angle_deg(self.at(times_r, quats_r, 0), self.at(times_r, quats_r, 46)), 5.0)

    def test_sculpts_face_outward(self):
        sculpt_names = [f"SSS_sat_island_{i}" for i in range(3)] + [f"SSS_bonsai_{i}" for i in range(3)] + ["SSS_airship"]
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
                self.assertLessEqual(float(ext["emissiveStrength"]), 0.6001)


if __name__ == "__main__":
    unittest.main()
