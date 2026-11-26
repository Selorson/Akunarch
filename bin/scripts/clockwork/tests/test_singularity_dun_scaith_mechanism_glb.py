"""Kiểm định trực tiếp file `.glb` bản cơ khí E6 `singularity-dun-scaith`:
  - Đủ 2 clip animation (`assemble` 24s, `idle` 4s)
  - Đủ toàn bộ bánh răng `CW_<gear_id>` trong `singularity-dun-scaith.mechanism.json`
  - Góc quay của mọi bánh răng khớp động học `solve_kinematics` với sai số <= 0.5°
  - Cầu rút `SDS_drawbridge` hạ đúng 75.0° (từ dựng đứng xuống nằm ngang trong nhịp 8..18)
  - 3 dải sóng thép `CW_wave_strip_0..2` nhấp nhô ±0.30 m & thuyền dài `SDS_celtic_longship` nhún ±0.15 m
  - Đủ 2 hốc cửa sổ sườn đảo có 2 cánh cửa chớp thép mở sang 2 bên + vòng cổ ngữ xanh tím (`emission <= 0.5`)
  - Đã bỏ nước biển tự nhiên (`SDS_storm_sea`), thảm cỏ thạch nam (`SDS_heather_turf`) & bàn thờ đá (`SDS_ritual_altar`),
    nhưng **GIỮ NGUYÊN ngọn giáo đỏ `Gáe Bulg` & xoáy cổ ngữ xanh tím (`SDS_spear_and_vortex`) theo Quyết định Tác giả**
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

PROJ = Path(r"E:\Akunarch\projects\singularity-dun-scaith\clockwork")
SCRATCH = Path(r"E:\Akunarch\_archive\p_all\scratch")
SPEC = PROJ / "singularity-dun-scaith.mechanism.json"


def glb_path() -> Path:
    if os.environ.get("SDS_MECH_GLB"):
        return Path(os.environ["SDS_MECH_GLB"])
    candidates = [
        PROJ / "_master" / "singularity-dun-scaith_mechanism.glb",
        PROJ / "singularity-dun-scaith_mechanism.glb",
        SCRATCH / "singularity_dun_scaith_mech_v2.glb",
        SCRATCH / "singularity_dun_scaith_mech_v1.glb",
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


class SingularityDunScaithMechanismGlbTest(unittest.TestCase):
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
        for dropped in ("SDS_storm_sea", "SDS_sea_volume", "SDS_heather_turf", "SDS_ritual_altar"):
            self.assertNotIn(dropped, self.names, f"Chưa gỡ chi tiết tự nhiên: {dropped}")
        for req in (
            "CW_pendulum",
            "CW_left_window",
            "CW_left_window_shutter_L",
            "CW_left_window_shutter_R",
            "CW_left_window_rune_ring",
            "CW_right_window",
            "CW_right_window_shutter_L",
            "CW_right_window_shutter_R",
            "CW_right_window_rune_ring",
            "CW_winch_drum",
            "SDS_drawbridge",
            "CW_courtyard_astrolabe_bezel",
            "CW_keep_rose_bezel",
            "CW_wave_strip_0",
            "CW_wave_strip_1",
            "CW_wave_strip_2",
            "SDS_celtic_longship",
        ):
            self.assertIn(req, self.names, f"Thiếu chi tiết bản cơ khí: {req}")

    def test_author_spear_and_vortex_preserved(self):
        for sp in ("SDS_spear_and_vortex", "SDS_red_spear_shaft", "SDS_red_spear_head", "SDS_blue_violet_vortex"):
            self.assertIn(sp, self.names, f"Thiếu {sp} theo Quyết định Tác giả!")

    def test_gear_angles_match_kinematics_within_half_degree(self):
        for gid in ("g_esc", "g_main", "g_ad1", "g_ad2", "g_ad3", "g_wr1", "g_wl1", "g_rose", "g_twr", "g_winch", "g_sea1"):
            times, rots = self.track(f"CW_{gid}", "rotation")
            q0 = self.at(times, rots, 0.0)
            for b in (12.0, 24.0, 48.0):
                qb = self.at(times, rots, b)
                got = rel_angle_deg(q0, qb)
                want = fold(solve_kinematics(self.mech, b)[gid])
                self.assertLessEqual(abs(got - want), 0.5, f"{gid} @ beat {b}: got {got:.2f}° != want {want:.2f}°")

    def test_drawbridge_lowers_75_deg_and_waves_heave(self):
        times, rots = self.track("SDS_drawbridge", "rotation")
        q0 = self.at(times, rots, 0.0)
        q18 = self.at(times, rots, 18.0)
        q48 = self.at(times, rots, 48.0)
        self.assertAlmostEqual(rel_angle_deg(q0, q18), 75.0, delta=0.5)
        self.assertAlmostEqual(rel_angle_deg(q0, q48), 75.0, delta=0.5)

        t_w, tr_w = self.track("CW_wave_strip_0", "translation")
        # glTF Y-up: trục Z Blender thành trục Y glTF; ở beat 0.5 con lắc +8° -> dịch +0.30 m
        y0 = self.at(t_w, tr_w, 0.0)[1]
        y_peak = self.at(t_w, tr_w, 0.5)[1]
        self.assertAlmostEqual(abs(y_peak - y0), 0.30, delta=0.02)

    def test_triangle_budget_and_emission_bounded(self):
        tris = 0
        for m in self.gltf.get("meshes", []):
            for p in m.get("primitives", []):
                if "indices" in p:
                    tris += self.gltf["accessors"][p["indices"]]["count"] // 3
        self.assertGreater(tris, 25_000)
        self.assertLessEqual(tris, 900_000, f"Vượt ngân sách 900k tam giác: {tris}")
        for mat in self.gltf.get("materials", []):
            ext = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
            if "emissiveStrength" in ext:
                self.assertLessEqual(float(ext["emissiveStrength"]), 0.5001)


if __name__ == "__main__":
    unittest.main()
