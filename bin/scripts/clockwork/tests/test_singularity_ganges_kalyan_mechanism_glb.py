"""Kiểm tra file `.glb` bản cơ khí Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan`).

Chạy:
  python -m unittest discover -s E:\\Akunarch\\bin\\scripts\\clockwork\\tests -p "test_singularity_ganges_kalyan_mechanism_glb.py" -v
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

PROJ = Path(r"E:\Akunarch\projects\singularity-ganges-kalyan\clockwork")
SPEC = PROJ / "singularity-ganges-kalyan.mechanism.json"
SCRATCH_GLB = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_ganges_kalyan_mech_v1.glb")
SCRATCH_GLB_V2 = Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_ganges_kalyan_mech_v2.glb")


def glb_path() -> Path:
    if os.environ.get("GANGES_KALYAN_MECH_GLB"):
        return Path(os.environ["GANGES_KALYAN_MECH_GLB"])
    master = PROJ / "_master" / "singularity-ganges-kalyan_mechanism.glb"
    runtime = PROJ / "singularity-ganges-kalyan_mechanism.glb"
    found = [p for p in (master, runtime, SCRATCH_GLB_V2, SCRATCH_GLB) if p.is_file()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else SCRATCH_GLB_V2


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


class SingularityGangesKalyanMechanismGlbTest(unittest.TestCase):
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
        for nm in (
            "CW_steel_base",
            "CW_trip_hammer",
            "CW_crucible_stack",
            "CW_pendulum",
            "CW_cd_hammer_drum",
            "SGK_wooden_boat",
            "SGK_quench_trough",
            "SGK_anvil_stump",
            "SGK_ukku_furnace",
            "SGK_tamarind_tree",
            "SGK_thatch_roof",
        ):
            self.assertIn(nm, self.nodes, f"Thiếu bộ phận cơ khí: {nm}")

    def test_anti_spoil_and_no_iron_box_under_anvil(self):
        forbidden = [
            n
            for n in self.nodes
            if any(k in n.lower() for k in ("kalyan", "dona", "iron_box", "secret_box", "chest", "meteor", "gold_stone"))
        ]
        self.assertEqual(forbidden, [], f"Vi phạm chống spoil L2/L3: {forbidden}")

    def test_gear_angles_match_kinematics(self):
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

    def test_hammer_and_crucible_stack_animated(self):
        hm_tr = self.rot_track("assemble", "CW_trip_hammer")
        cr_tr = self.rot_track("assemble", "CW_crucible_stack")
        self.assertIsNotNone(hm_tr)
        self.assertIsNotNone(cr_tr)
        hm_span = max(quat_angle_deg(hm_tr[0][1], q) for _, q in hm_tr)
        cr_span = max(quat_angle_deg(cr_tr[0][1], q) for _, q in cr_tr)
        self.assertGreater(hm_span, 18.0, "Búa máy tay đòn phải nhấc rõ góc gõ đe")
        self.assertGreater(cr_span, 20.0, "Chồng nồi nấu kim loại phải quay trong lò")

    def test_idle_freezes_clutched_and_moves_heart(self):
        for gid in ("g_t1b", "g_main", "g_k1", "g_p1", "g_av", "g_pot"):
            tr = self.rot_track("idle", f"CW_{gid}")
            span = 0.0 if tr is None else max(quat_angle_deg(tr[0][1], q) for _, q in tr)
            self.assertLess(span, 0.01, f"{gid} phải đứng yên trong idle")
        tr_esc = self.rot_track("idle", "CW_g_esc")
        self.assertIsNotNone(tr_esc)
        self.assertGreater(quat_angle_deg(tr_esc[0][1], tr_esc[-1][1]), 50.0)

    def test_sculpts_face_outward(self):
        cam_dir_x, cam_dir_z = math.sin(math.radians(45.0)), math.cos(math.radians(45.0))
        for nm in ("SGK_tamarind_tree", "SGK_thatch_roof", "SGK_anvil_stump"):
            self.assertIn(nm, self.node_mats)
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater(fl, 1e-5)
            dot = (fx * cam_dir_x + fz * cam_dir_z) / fl
            self.assertGreater(dot, 0.95, f"{nm} không hướng mặt trước về camera: dot={dot:.3f}")

        for nm, (ex, ez) in (
            ("SGK_weapon_rack_0", (1.0, 0.0)),
            ("SGK_weapon_rack_1", (1.0, 0.0)),
            ("SGK_weapon_rack_2", (0.0, 1.0)),
            ("SGK_weapon_rack_3", (0.0, 1.0)),
        ):
            m = self.node_mats[nm]
            fx, fz = m[0][2], m[2][2]
            fl = math.hypot(fx, fz)
            self.assertGreater((fx * ex + fz * ez) / fl, 0.95)

    def test_triangle_budget(self):
        tris = 0
        for m in self.gltf["meshes"]:
            for p in m["primitives"]:
                if "indices" in p:
                    tris += self.gltf["accessors"][p["indices"]]["count"] // 3
                else:
                    tris += self.gltf["accessors"][p["attributes"]["POSITION"]]["count"] // 3
        self.assertGreater(tris, 8_000)
        self.assertLessEqual(tris, 900_000, f"Vượt ngân sách 900k tam giác: {tris}")


if __name__ == "__main__":
    unittest.main()
