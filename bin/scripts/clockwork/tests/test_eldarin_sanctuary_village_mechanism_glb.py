"""Kiểm tra file `.glb` bản cơ khí Cao Nguyên Ánh Sáng & Thánh Thôn Cổ Thụ Eldarin (A2 `eldarin-sanctuary-village`).

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_eldarin_sanctuary_village_mechanism_glb.py" -v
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
sys.path.insert(0, str(HERE.parent))
from mechanism import load_mechanism, solve_kinematics  # noqa: E402

PROJ = Path(r"E:\Akunarch\projects\eldarin-sanctuary-village\clockwork")
SPEC = PROJ / "eldarin-sanctuary-village.mechanism.json"
SCRATCH_GLB = Path(r"E:\Akunarch\_archive\p_all\scratch\eldarin_sanctuary_village_mech_v1.glb")
SCRATCH_GLB_V2 = Path(r"E:\Akunarch\_archive\p_all\scratch\eldarin_sanctuary_village_mech_v2.glb")
SCRATCH_GLB_V3 = Path(r"E:\Akunarch\_archive\p_all\scratch\eldarin_sanctuary_village_mech_v3.glb")
TREE_CENTER_BLENDER = (1.6, 9.6)


def glb_path() -> Path:
    if os.environ.get("ELDARIN_MECH_GLB"):
        return Path(os.environ["ELDARIN_MECH_GLB"])
    master = PROJ / "_master" / "eldarin-sanctuary-village_mechanism.glb"
    runtime = PROJ / "eldarin-sanctuary-village_mechanism.glb"
    found = [p for p in (master, runtime, SCRATCH_GLB_V3, SCRATCH_GLB_V2, SCRATCH_GLB) if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else SCRATCH_GLB_V3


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


def _mat(nd):
    if "matrix" in nd:
        m = nd["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    tx, ty, tz = nd.get("translation", [0, 0, 0])
    qx, qy, qz, qw = nd.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = nd.get("scale", [1, 1, 1])
    r = [
        [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
        [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
        [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)],
    ]
    return [
        [r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, tx],
        [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, ty],
        [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, tz],
        [0, 0, 0, 1],
    ]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def world_node_mats(g: dict) -> dict[str, list[list[float]]]:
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


class EldarinSanctuaryVillageMechanismGlbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = glb_path()
        if not cls.path.is_file():
            raise unittest.SkipTest(f"Chưa có {cls.path}")
        cls.gltf, cls.blob = read_glb(cls.path)
        cls.mech = load_mechanism(SPEC)
        cls.nodes = {n["name"]: i for i, n in enumerate(cls.gltf["nodes"]) if "name" in n}
        cls.anims = {a["name"]: a for a in cls.gltf.get("animations", [])}
        cls.node_mats = world_node_mats(cls.gltf)

    def rot_track(self, anim_name: str, node_name: str) -> list[tuple[float, tuple[float, ...]]] | None:
        anim = self.anims[anim_name]
        ni = self.nodes[node_name]
        ch = next((c for c in anim["channels"] if c["target"]["node"] == ni and c["target"]["path"] == "rotation"), None)
        if ch is None:
            return None
        sp = anim["samplers"][ch["sampler"]]
        ts = [t[0] for t in accessor_floats(self.gltf, self.blob, sp["input"])]
        qs = accessor_floats(self.gltf, self.blob, sp["output"])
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
        required_arch = [
            "CW_d_steel_base",
            "CW_brass_plaque_blank_0",
            "CW_brass_plaque_blank_1",
            "CW_brass_lake_tray",
            "CW_glass_stream",
            "CW_tree_drum_grp",
            "CW_iron_truss_bridge_parapet_L",
            "CW_iron_truss_bridge_voussoir_0",
            "CW_waterfall_chute_0",
            "CW_waterfall_glass_0",
            "CW_waterfall_chute_1",
            "CW_waterfall_glass_1",
            "CW_portal_bell",
            "CW_portal_dial_ring",
            "CW_portal_hammer",
            "CW_pendulum",
            "CW_cd_bell_drum",
            "ESV_stone_arch",
            "ESV_tree_trunk",
            "ESV_wooden_dock",
            "ESV_wooden_boat",
        ]
        for nm in required_arch:
            self.assertIn(nm, self.nodes, f"Thiếu bộ phận cơ khí: {nm}")
        for i in range(4):
            self.assertIn(f"ESV_house_{i}", self.nodes)
        for i in range(9):
            self.assertIn(f"ESV_canopy_cluster_{i}", self.nodes)

    def test_anti_spoil_and_no_text_on_plaques(self):
        forbidden = [
            n
            for n in self.nodes
            if any(k in n.lower() for k in ("statue", "lumielle", "eryndra", "seven_leaf", "that_diep", "text", "glyph"))
        ]
        self.assertEqual(forbidden, [], f"Vi phạm chống spoil / không chữ L4: {forbidden}")

    def test_sampled_angles_match_kinematics(self):
        for gid in self.mech.gears:
            track = self.rot_track("assemble", f"CW_{gid}")
            self.assertIsNotNone(track, f"Thiếu track assemble cho {gid}")
            q0 = track[0][1]
            for beat in (12, 24, 34, 46):
                _, qb = min(track, key=lambda tq: abs(tq[0] - beat * 0.5))
                got = quat_angle_deg(q0, qb)
                d = abs(solve_kinematics(self.mech, beat)[gid]) % 360.0
                want = min(d, 360.0 - d)
                self.assertLess(abs(got - want), 0.5, f"{gid} nhịp {beat}: glTF {got:.2f}° != động học {want:.2f}°")

    def test_idle_freezes_clutched_and_moves_heart(self):
        for gid in ("g_t1b", "g_main", "g_sun", "g_cr1", "g_st1", "g_drum_ring", "g_rim_ring"):
            tr = self.rot_track("idle", f"CW_{gid}")
            span = 0.0 if tr is None else max(quat_angle_deg(tr[0][1], q) for _, q in tr)
            self.assertLess(span, 0.01, f"{gid} phải đứng yên trong idle")
        tr_esc = self.rot_track("idle", "CW_g_esc")
        self.assertIsNotNone(tr_esc)
        self.assertGreater(quat_angle_deg(tr_esc[0][1], tr_esc[-1][1]), 50.0)

    def test_sculpts_face_outward(self):
        cam_dir_x, cam_dir_z = math.sin(math.radians(45.0)), math.cos(math.radians(45.0))
        for nm in ("ESV_stone_arch", "ESV_tree_trunk", "ESV_canopy_cluster_0"):
            self.assertIn(nm, self.node_mats)
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater(fl, 1e-5)
            dot = (fx * cam_dir_x + fz * cam_dir_z) / fl
            self.assertGreater(dot, 0.95, f"{nm} không hướng mặt trước về camera: dot={dot:.3f}")

        tcx, tcz = TREE_CENTER_BLENDER[0], -TREE_CENTER_BLENDER[1]
        for i in range(1, 9):
            nm = f"ESV_canopy_cluster_{i}"
            self.assertIn(nm, self.node_mats)
            m = self.node_mats[nm]
            dx, dz = m[0][3] - tcx, m[2][3] - tcz
            fx, fz = m[0][2], m[2][2]
            d = math.hypot(dx, dz)
            fl = math.hypot(fx, fz)
            self.assertGreater(d, 0.5)
            self.assertGreater(fl, 1e-5)
            dot = (dx * fx + dz * fz) / (d * fl)
            self.assertGreater(dot, 0.95, f"{nm} không quay mặt ra ngoài tán cây: dot={dot:.3f}")

    def test_triangle_budget(self):
        tris = 0
        for m in self.gltf["meshes"]:
            for p in m["primitives"]:
                if "indices" in p:
                    tris += self.gltf["accessors"][p["indices"]]["count"] // 3
                else:
                    tris += self.gltf["accessors"][p["attributes"]["POSITION"]]["count"] // 3
        self.assertGreater(tris, 15_000)
        self.assertLessEqual(tris, 900_000, f"Vượt ngân sách 900k tam giác: {tris}")


if __name__ == "__main__":
    unittest.main()
