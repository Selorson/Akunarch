"""Kiểm tra file `.glb` Bản Cơ Khí Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge
(E7 `singularity-stonehenge-avalon`, v2 CMP).

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_singularity_stonehenge_avalon_mechanism_glb.py" -v
"""

from __future__ import annotations

import json
import math
import os
import struct
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from mechanism import load_mechanism, solve_kinematics  # noqa: E402

PROJ = Path(r"E:\Akunarch\projects\singularity-stonehenge-avalon\clockwork")
SPEC = PROJ / "singularity-stonehenge-avalon.mechanism.json"
SCRATCH_GLB = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_stonehenge_avalon_mech_v2.glb")


def glb_path() -> Path:
    if os.environ.get("STONEHENGE_AVALON_MECH_GLB"):
        return Path(os.environ["STONEHENGE_AVALON_MECH_GLB"])
    master = PROJ / "_master" / "singularity-stonehenge-avalon_mechanism.glb"
    runtime = PROJ / "singularity-stonehenge-avalon_mechanism.glb"
    found = [p for p in (master, runtime, SCRATCH_GLB) if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else SCRATCH_GLB


def read_glb(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    magic, ver, _ = struct.unpack_from("<4sII", raw, 0)
    assert magic == b"glTF" and ver == 2
    j_len, j_type = struct.unpack_from("<II", raw, 12)
    assert j_type == 0x4E4F534A
    gltf = json.loads(raw[20 : 20 + j_len].decode("utf-8"))
    b_off = 20 + j_len
    b_len, b_type = struct.unpack_from("<II", raw, b_off)
    assert b_type == 0x004E4942
    return gltf, raw[b_off + 8 : b_off + 8 + b_len]


def accessor_floats(gltf: dict, blob: bytes, acc_idx: int) -> list[tuple[float, ...]]:
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    n = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[acc["type"]]
    fmt = "<" + "f" * n
    stride = bv.get("byteStride", 4 * n)
    return [struct.unpack_from(fmt, blob, off + i * stride) for i in range(acc["count"])]


def quat_angle_deg(q0: tuple[float, ...], q1: tuple[float, ...]) -> float:
    dot = abs(sum(a * b for a, b in zip(q0, q1)))
    return math.degrees(2.0 * math.acos(min(1.0, dot)))


def material_emission_strength(mat_dict: dict) -> float:
    ef = mat_dict.get("emissiveFactor", [0.0, 0.0, 0.0])
    base_e = max(float(c) for c in ef) if ef else 0.0
    ext = (mat_dict.get("extensions") or {}).get("KHR_materials_emissive_strength") or {}
    mult = float(ext.get("emissiveStrength", 1.0))
    return base_e * mult


def _trs_mat(tx: float, ty: float, tz: float, qx: float, qy: float, qz: float, qw: float, sx: float, sy: float, sz: float):
    r = [
        [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
        [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
        [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)],
    ]
    return [
        [r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, tx],
        [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, ty],
        [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, tz],
        [0.0, 0.0, 0.0, 1.0],
    ]


def _node_local_mat(nd: dict, ovr: dict | None = None):
    if "matrix" in nd and not ovr:
        m = nd["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    tx, ty, tz = (ovr or {}).get("translation") or nd.get("translation", [0.0, 0.0, 0.0])
    qx, qy, qz, qw = (ovr or {}).get("rotation") or nd.get("rotation", [0.0, 0.0, 0.0, 1.0])
    sx, sy, sz = (ovr or {}).get("scale") or nd.get("scale", [1.0, 1.0, 1.0])
    return _trs_mat(tx, ty, tz, qx, qy, qz, qw, sx, sy, sz)


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def compute_world_bbox(gltf: dict, blob: bytes, anim_name: str | None = None, sample_last: bool = True):
    overrides: dict[int, dict] = {}
    if anim_name is not None:
        anim = next(a for a in gltf.get("animations", []) if a.get("name") == anim_name)
        for ch in anim.get("channels", []):
            ni = ch["target"]["node"]
            path = ch["target"]["path"]
            if path not in ("translation", "rotation", "scale"):
                continue
            sp_s = anim["samplers"][ch["sampler"]]
            vals = accessor_floats(gltf, blob, sp_s["output"])
            overrides.setdefault(ni, {})[path] = vals[-1 if sample_last else 0]

    xs, ys, zs = [], [], []
    per_node_bbox: dict[str, tuple[float, float, float, float, float, float]] = {}

    def walk(ni: int, pm):
        nd = gltf["nodes"][ni]
        m = _mul(pm, _node_local_mat(nd, overrides.get(ni)))
        nm = nd.get("name", "")
        nxs, nys, nzs = [], [], []
        if "mesh" in nd:
            for prim in gltf["meshes"][nd["mesh"]]["primitives"]:
                acc = gltf["accessors"][prim["attributes"]["POSITION"]]
                for x in (acc["min"][0], acc["max"][0]):
                    for y in (acc["min"][1], acc["max"][1]):
                        for z in (acc["min"][2], acc["max"][2]):
                            wx = m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3]
                            wy = m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3]
                            wz = m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3]
                            xs.append(wx)
                            ys.append(wy)
                            zs.append(wz)
                            nxs.append(wx)
                            nys.append(wy)
                            nzs.append(wz)
            if nm and nxs:
                per_node_bbox[nm] = (min(nxs), max(nxs), min(nys), max(nys), min(nzs), max(nzs))
        for c in nd.get("children", []):
            walk(c, m)

    eye = [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]
    for r in gltf["scenes"][gltf.get("scene", 0)]["nodes"]:
        walk(r, eye)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), per_node_bbox


class SingularityStonehengeAvalonMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = glb_path()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa có {cls.path}")
        cls.gltf, cls.blob = read_glb(cls.path)
        cls.mech = load_mechanism(SPEC)
        cls.nodes = {n["name"]: i for i, n in enumerate(cls.gltf["nodes"]) if "name" in n}
        cls.anims = {a["name"]: a for a in cls.gltf.get("animations", [])}

    def rot_track(self, anim_name: str, node_name: str) -> list[tuple[float, tuple[float, ...]]] | None:
        anim = self.anims[anim_name]
        ni = self.nodes[node_name]
        ch = next((c for c in anim["channels"] if c["target"]["node"] == ni and c["target"]["path"] == "rotation"), None)
        if ch is None:
            return None
        sp_s = anim["samplers"][ch["sampler"]]
        ts = [t[0] for t in accessor_floats(self.gltf, self.blob, sp_s["input"])]
        qs = accessor_floats(self.gltf, self.blob, sp_s["output"])
        return list(zip(ts, qs))

    def test_two_clips_and_durations(self):
        self.assertEqual(set(self.anims.keys()), {"assemble", "idle"})
        t_ass = [t for t, _ in self.rot_track("assemble", "CW_g_esc")]
        t_idl = [t for t, _ in self.rot_track("idle", "CW_g_esc")]
        self.assertAlmostEqual(t_ass[-1] - t_ass[0], 24.0, places=2)
        self.assertAlmostEqual(t_idl[-1] - t_idl[0], 4.0, places=2)

    def test_all_gears_and_clockwork_parts_present(self):
        for gid in self.mech.gears:
            self.assertIn(f"CW_{gid}", self.nodes, f"Thiếu bánh răng CW_{gid}")
        for nm in (
            "CW_base_tier_0",
            "CW_base_tier_1",
            "CW_base_tier_2",
            "CW_rune_ring_inner",
            "CW_rune_ring_outer",
            "CW_chest_lid",
            "CW_pendulum",
            "CW_copper_scale_roof_0",
            "CW_copper_scale_roof_1",
            "CW_copper_scale_roof_2",
            "SSA_avalon_oak",
            "SSA_octagon_chest",
            "SSA_chest_blue_crystal",
            "SSA_glass_dome",
        ):
            self.assertIn(nm, self.nodes, f"Thiếu bộ phận cơ khí: {nm}")

    def test_l3_roundhouse_copper_roofs_strictly_static(self):
        animated_node_indices = set()
        for anim in self.anims.values():
            for ch in anim.get("channels", []):
                animated_node_indices.add(ch["target"]["node"])
        for nm, idx in self.nodes.items():
            if "roundhouse" in nm.lower() or "copper_scale_roof" in nm.lower() or "scale_roof" in nm.lower():
                self.assertNotIn(idx, animated_node_indices, f"Vi phạm L3 — mái/nhà tròn {nm} không được có animation!")

    def test_world_bounding_box_within_diorama_envelope(self):
        """Kiểm cứng world-bbox toàn cảnh (`width <= 75 m, depth <= 75 m, height <= 36 m`) cả ở tư thế nghỉ & cuối `assemble`,
        đồng thời khoá chặt kích thước từng mái ngói đồng `CW_copper_scale_roof_0..2` không bao giờ nổ scale cha-con!
        """
        for label, anim_nm, last_flag in (
            ("rest_pose", None, True),
            ("assemble_start", "assemble", False),
            ("assemble_end", "assemble", True),
        ):
            xmin, xmax, ymin, ymax, zmin, zmax, per_node = compute_world_bbox(self.gltf, self.blob, anim_nm, last_flag)
            width = xmax - xmin
            height = ymax - ymin
            depth = zmax - zmin
            self.assertLessEqual(width, 75.0, f"[{label}] width={width:.2f} m vượt ngưỡng 75 m!")
            self.assertLessEqual(depth, 75.0, f"[{label}] depth={depth:.2f} m vượt ngưỡng 75 m!")
            self.assertLessEqual(height, 36.0, f"[{label}] height={height:.2f} m vượt ngưỡng 36 m (ymin={ymin:.2f}, ymax={ymax:.2f})!")
            self.assertGreaterEqual(width, 70.0, f"[{label}] width={width:.2f} m quá nhỏ so với đế Ø 72 m!")
            self.assertGreaterEqual(depth, 70.0, f"[{label}] depth={depth:.2f} m quá nhỏ so với đế Ø 72 m!")

            for idx in range(3):
                r_nm = f"CW_copper_scale_roof_{idx}"
                self.assertIn(r_nm, per_node, f"Thiếu mesh bbox cho {r_nm}")
                rx0, rx1, ry0, ry1, rz0, rz1 = per_node[r_nm]
                self.assertLessEqual(rx1 - rx0, 18.0, f"{r_nm} bị nổ scale ngang X: {rx1 - rx0:.2f} m")
                self.assertLessEqual(rz1 - rz0, 18.0, f"{r_nm} bị nổ scale sâu Z: {rz1 - rz0:.2f} m")
                self.assertLessEqual(ry1, 13.0, f"{r_nm} vọt đỉnh Y={ry1:.2f} m")

    def test_chest_lid_opens_100_deg_and_idle_loop_seamless(self):
        lid_ass = self.rot_track("assemble", "CW_chest_lid")
        self.assertIsNotNone(lid_ass)
        opened_deg = quat_angle_deg(lid_ass[0][1], lid_ass[-1][1])
        self.assertAlmostEqual(opened_deg, 100.0, delta=0.5)

        esc_idle = self.rot_track("idle", "CW_g_esc")
        self.assertAlmostEqual(quat_angle_deg(esc_idle[0][1], esc_idle[-1][1]), 72.0, delta=0.5)

        pend_idle = self.rot_track("idle", "CW_pendulum")
        self.assertLessEqual(quat_angle_deg(pend_idle[0][1], pend_idle[-1][1]), 0.5)

    def test_emission_limits_and_anti_spoil(self):
        forbidden = [
            n
            for n in self.nodes
            if any(k in n.lower() for k in ("arya", "fenrys", "portal", "teleport", "light_beam", "laser_beam"))
        ]
        self.assertEqual(forbidden, [])

        mats = {m.get("name", ""): m for m in self.gltf.get("materials", [])}
        self.assertEqual(mats["SSA_glass_dome"].get("alphaMode"), "BLEND")
        for mname, mdict in mats.items():
            strength = material_emission_strength(mdict)
            if "blue_crystal" in mname.lower():
                self.assertLessEqual(strength, 0.601, f"{mname} vượt trần 0.6: {strength}")
            else:
                self.assertLessEqual(strength, 0.401, f"{mname} vượt trần 0.4: {strength}")

    def test_triangle_budget_under_900k(self):
        tris = 0
        for mesh in self.gltf.get("meshes", []):
            for prim in mesh.get("primitives", []):
                if "indices" in prim:
                    tris += self.gltf["accessors"][prim["indices"]]["count"] // 3
                else:
                    tris += self.gltf["accessors"][prim["attributes"]["POSITION"]]["count"] // 3
        self.assertGreater(tris, 40_000)
        self.assertLessEqual(tris, 900_000)


if __name__ == "__main__":
    unittest.main()
