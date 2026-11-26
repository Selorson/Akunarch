"""Kiểm định trực tiếp file `.glb` bản cơ khí E2 `singularity-nam-bo-forest`:
  - Đủ 2 clip animation (`assemble` 24s, `idle` 4s)
  - Đủ toàn bộ 49 bánh răng `CW_<gear_id>` trong `singularity-nam-bo-forest.mechanism.json`
  - Góc quay của mọi bánh răng khớp động học `solve_kinematics` với sai số <= 0.5°
  - 6 mũi khoan nhũ đá xoắn `CW_drill_bit_0..5` trên trần hang quay đồng bộ
  - Khung thép đáy `CW_base_steel_frame`, ống đồng `CW_copper_pipes`, đai kim loại thân cây `CW_tree_metal_bands`,
    2 cột đồng lòng hang `CW_cave_pillars`, 8 nón tĩnh `CW_static_stalactites` có mặt đầy đủ; đã bỏ `SNBF_soil_cutaway` & `SNBF_stalactites`
  - Không dựng thêm nhà / chống spoil L4, mọi sculpt quay mặt trước ra hướng camera (`test_sculpts_face_outward`)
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

PROJ = Path(r"E:\Akunarch\projects\singularity-nam-bo-forest\clockwork")
SCRATCH = Path(r"E:\Akunarch\_archive\p_all\scratch")
SPEC = PROJ / "singularity-nam-bo-forest.mechanism.json"


def glb_path() -> Path:
    if os.environ.get("SNBF_MECH_GLB"):
        return Path(os.environ["SNBF_MECH_GLB"])
    candidates = [
        PROJ / "_master" / "singularity-nam-bo-forest_mechanism.glb",
        PROJ / "singularity-nam-bo-forest_mechanism.glb",
        SCRATCH / "singularity_nam_bo_forest_mech_v2.glb",
        SCRATCH / "singularity_nam_bo_forest_mech_v1.glb",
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


class SingularityNamBoForestMechanismGlbTest(unittest.TestCase):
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
            "CW_base_steel_frame",
            "CW_copper_pipes",
            "CW_tree_metal_bands",
            "CW_cliff_wheel_frame",
            "CW_cave_pillars",
            "CW_static_stalactites",
            "CW_movement_frame",
            "CW_drill_bit_0",
            "CW_drill_bit_1",
            "CW_drill_bit_2",
            "CW_drill_bit_3",
            "CW_drill_bit_4",
            "CW_drill_bit_5",
            "SNBF_cave_floor",
            "SNBF_dau_rai_tree",
        ):
            self.assertIn(part_node, self.names, f"Thiếu node cơ khí {part_node}")

    def test_dropped_real_parts_and_no_house_absent(self):
        for dropped in ("SNBF_soil_cutaway", "SNBF_soil_block", "SNBF_stalactites", "SNBF_stalactite_0"):
            self.assertNotIn(dropped, self.names, f"Chưa xoá phần tử bản thật {dropped}")
        for nm in self.names:
            if not nm:
                continue
            low = nm.lower()
            for kw in ("house", "cabin", "hut", "cottage", "hokabe", "meteor"):
                self.assertNotIn(kw, low, f"Vi phạm chống spoil / dựng nhà trong bản cơ khí: {nm}")

    def test_gear_angles_match_kinematics(self):
        for gid in self.mech.gears:
            times, quats = self.track(f"CW_{gid}")
            q0 = self.at(times, quats, 0)
            for beat in (12, 24, 34, 46):
                got = rel_angle_deg(q0, self.at(times, quats, beat))
                want = fold(solve_kinematics(self.mech, beat)[gid])
                self.assertLessEqual(abs(got - want), 0.5, f"{gid} nhịp {beat}: glTF {got:.2f}° ≠ động học {want:.2f}°")

    def test_six_ceiling_drills_rotate_synchronously(self):
        angles_at_30 = []
        for i in range(6):
            times_d, quats_d = self.track(f"CW_drill_bit_{i}", "rotation")
            ang30 = rel_angle_deg(self.at(times_d, quats_d, 16), self.at(times_d, quats_d, 30))
            self.assertGreater(ang30, 15.0, f"CW_drill_bit_{i} không quay trong [16, 30]")
            angles_at_30.append(ang30)
        for ang in angles_at_30[1:]:
            self.assertLessEqual(abs(ang - angles_at_30[0]), 0.5, "6 mũi khoan trần hang quay không đồng bộ!")

    def test_sculpts_face_outward(self):
        cam_len = math.hypot(6.8, 7.6)
        cam_x, cam_z = 6.8 / cam_len, 7.6 / cam_len
        sculpt_names = (
            ["SNBF_dau_rai_tree"]
            + [f"SNBF_horn_stone_{i}" for i in range(7)]
            + [f"SNBF_fern_orchid_{i}" for i in range(30)]
            + [f"SNBF_canopy_tree_{i}" for i in range(12)]
        )
        for nm in sculpt_names:
            self.assertIn(nm, self.names, f"Thiếu sculpt {nm}")
            node = self.gltf["nodes"][self.names.index(nm)]
            qx, qy, qz, qw = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
            fx = 2.0 * (qx * qz + qw * qy)
            fz = 1.0 - 2.0 * (qx * qx + qy * qy)
            f_len = math.hypot(fx, fz)
            self.assertGreater(f_len, 1e-4)
            dot = (fx / f_len) * cam_x + (fz / f_len) * cam_z
            self.assertGreater(dot, 0.90, f"{nm} không quay mặt trước về camera (dot={dot:.3f})")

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
