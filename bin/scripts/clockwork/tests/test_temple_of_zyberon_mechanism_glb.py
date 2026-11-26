"""Kiểm định file `.glb` Bản Cơ Khí Đại Quần Thể Đền Ngũ Giác Zyberon (A1 `temple-of-zyberon`):
- Đủ 2 clip `assemble` & `idle`
- Đủ mọi bánh răng `CW_<gear>` và khớp góc quay động học `<= 0.5°`
- Khối đá phong ấn `CW_seal_stone` nâng đúng `0.60 m` (`600 mm`) trong nhịp `30–40`
- Đã bỏ mặt sân cẩm thạch, tường đặc trước T1/T2 và lan can T3 (vành răng thay chỗ); đền cũ có mặt, vòm đóng kín (L3)
- Không còn lư; rãnh vành đã khoét xong (không còn cutter)
- `test_sculpts_face_outward`: toàn bộ 18 chi tiết nặn quay mặt ra ngoài
- Ngân sách tam giác `<= 900.000`
"""

import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from mechanism import load_mechanism, solve_kinematics  # noqa: E402
from test_mechanism_glb import accessor, read_glb  # noqa: E402

PROJ = Path(r"E:\Akunarch\projects\temple-of-zyberon\clockwork")
SPEC = PROJ / "temple-of-zyberon.mechanism.json"
GLB_CANDIDATES = (
    PROJ / "temple-of-zyberon_mechanism.glb",
    Path(r"E:\Akunarch\_archive\p_all\scratch\temple_of_zyberon_mech_v2.glb"),
    Path(r"E:\Akunarch\_archive\p_all\scratch\temple_of_zyberon_mech_v1.glb"),
)


def resolve_glb() -> Path:
    found = [p for p in GLB_CANDIDATES if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else GLB_CANDIDATES[1]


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


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản cơ khí temple-of-zyberon")
class TempleOfZyberonMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.gltf, cls.bin = read_glb(cls.glb_path)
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

    def test_seal_stone_lifts_600mm(self):
        times, locs = self.track("CW_seal_stone", "translation")
        p0 = self.at(times, locs, 0)
        p30 = self.at(times, locs, 30)
        p40 = self.at(times, locs, 40)
        p48 = self.at(times, locs, 48)
        # glTF Y là trục đứng (+Z của Blender)
        self.assertAlmostEqual(p30[1] - p0[1], 0.0, places=2)
        self.assertAlmostEqual(p40[1] - p0[1], 0.60, places=2)
        self.assertAlmostEqual(p48[1] - p0[1], 0.60, places=2)

    def test_dropped_real_parts_absent_and_fixed_ribs_present(self):
        for dropped in (
            "ZY_outer_snow_apron",
            "ZY_courtyard_paving",
            "ZY_gold_path_0",
            "ZY_gold_path_1",
            "ZY_gold_path_2",
            "ZY_gold_path_3",
            "ZY_mountain_snow_drifts",
            "ZY_t1_front_wall",
            "ZY_t2_front_wall",
            "ZY_t3_parapet",
            "ZY_tholos_dome_shell",
            "CW_ring_channel_cutter",
            "CW_dome_gear_bridge",
        ):
            self.assertNotIn(dropped, self.names)
        for req_cw in ("CW_courtyard_well_stone", "CW_courtyard_well_gold_bezels", "CW_outer_slate_slab"):
            self.assertIn(req_cw, self.names)
        # v3: đền cũ (vòm vàng kín, 5 cột hộ pháp) thay tholos; vành 180T có con lăn đỡ
        for req in ("ZY_legacy_temple", "sculpted_imperial_golden_dome", "sculpted_sealing_stone_monolith",
                    *(f"sculpted_guardian_pillar_{i}" for i in range(5))):
            self.assertIn(req, self.names)
        self.assertEqual(sum(1 for n in self.names if n and n.startswith("CW_crown_roller_")), 8)
        self.assertEqual([n for n in self.names if n and (n.startswith("ZY_tholos_") or n.startswith("ZY_sealing_"))], [])

    def test_no_braziers(self):
        left = [n for n in self.names if n and ("brazier" in n.lower() and not n.startswith("CW_brazier_platter"))]
        self.assertEqual(left, [])
        self.assertEqual([n for n in self.names if n and n.startswith("ZY_fire_shrine_") and n.endswith(("_altar", "_flame"))], [])

    def test_seal_stone_is_legacy_monolith(self):
        node = self.gltf["nodes"][self.names.index("CW_seal_stone")]
        kids = {self.names[c] for c in node.get("children", [])}
        self.assertIn("sculpted_sealing_stone_monolith", kids)

    def test_sculpts_face_outward(self):
        prefixes = ("ZY_snow_pine_", "ZY_gold_tree_", "ZY_crimson_tree_", "ZY_lamp_post_")
        checked = 0
        for node in self.gltf["nodes"]:
            name = node.get("name") or ""
            if not name.startswith(prefixes):
                continue
            if not all(ch.isdigit() for ch in name.rsplit("_", 1)[-1]):
                continue
            x, _, z = node.get("translation", [0.0, 0.0, 0.0])
            qx, qy, qz, qw = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
            fx = 2.0 * (qx * qz + qw * qy)
            fz = 1.0 - 2.0 * (qx * qx + qy * qy)
            d = math.hypot(x, z) * math.hypot(fx, fz)
            self.assertGreater(d, 1e-5, f"{name} đặt trùng tâm gốc")
            self.assertGreater((x * fx + z * fz) / d, 0.95, f"{name} không quay mặt ra ngoài")
            checked += 1
        self.assertEqual(checked, 6 + 3 + 3 + 6)

    def test_triangle_budget(self):
        tris = 0
        for mesh in self.gltf["meshes"]:
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    tris += self.gltf["accessors"][idx]["count"] // 3
        self.assertGreater(tris, 20_000)
        self.assertLessEqual(tris, 900_000)


if __name__ == "__main__":
    unittest.main()
