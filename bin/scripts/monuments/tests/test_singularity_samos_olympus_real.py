"""Kiểm định file `.glb` Bản Thật Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus (Wave 3 — E5 `singularity-samos-olympus`):
- Bệ nước lục giác Ø 60 m (đỉnh-đỉnh), đỉnh vòm vàng Đại điện `z ≈ 64 m`
- Đủ toàn bộ hạng mục kiến trúc & cảnh quan (Bệ lục giác, Vách cẩm thạch 40 m, Đại điện 18×28 m + Vòm vàng Ø 10 m + Phù điêu trán tường, Rotunda trái Ø 9 m vòm bạc, Exedra vòng 26 cột + khảm Mặt Trời 16 tia + Đài phun Ø 4 m, 2 cầu thang lớn + thang phụ trái, 10 lư lửa đồng, 4 tượng thần vàng vô danh, Cây ô liu hoa tím trên bệ Ø 6 m, 6 thác nước, Thuyền Trireme 14 m trống)
- Chống spoil (L2, L4): tuyệt đối không Fiora, Tom, Zeus, Apollo, Pha, Diệt Thần Tiễn, cung tên, thuỷ thủ
- `test_sculpts_face_outward` (L8): toàn bộ chi tiết nặn đặt `rotation_mode = 'XYZ'` và hướng đúng mặt trước `-Y` ra tiền cảnh / xuyên tâm ra ngoài
- Mọi vật liệu đều có `baseColorTexture` PBR và tổng tam giác `<= 600.000`
"""

import json
import math
import re
import struct
import unittest
from pathlib import Path

SCRATCH_DIR = Path(r"E:\Akunarch\_archive\p_all\scratch")
GLB_CANDIDATES = (
    Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_samos_olympus_real_v2.glb"),
    Path(r"E:\Akunarch\_archive\p_all\scratch\singularity_samos_olympus_real_v1.glb"),
    Path(r"E:\Akunarch\projects\singularity-samos-olympus\clockwork\_master\singularity-samos-olympus.glb"),
    Path(r"E:\Akunarch\projects\singularity-samos-olympus\singularity-samos-olympus.glb"),
)


def resolve_glb() -> Path:
    scratch_versions = sorted(SCRATCH_DIR.glob("singularity_samos_olympus_real_v*.glb")) if SCRATCH_DIR.is_dir() else []
    existing = [p for p in (*scratch_versions, *GLB_CANDIDATES) if p.is_file()]
    if existing:
        return max(existing, key=lambda p: p.stat().st_mtime)
    return GLB_CANDIDATES[0]


def read_glb_json(path: Path) -> dict:
    with path.open("rb") as f:
        magic, _ver, _total = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF"
        clen, ctype = struct.unpack("<I4s", f.read(8))
        assert ctype == b"JSON"
        return json.loads(f.read(clen).decode("utf-8"))


def mat4_mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def mat4_vec(m: list[list[float]], x: float, y: float, z: float, w: float = 1.0) -> tuple[float, float, float]:
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3] * w,
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3] * w,
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3] * w,
    )


def node_local_matrix(node: dict) -> list[list[float]]:
    if "matrix" in node:
        m = node["matrix"]
        return [
            [m[0], m[4], m[8], m[12]],
            [m[1], m[5], m[9], m[13]],
            [m[2], m[6], m[10], m[14]],
            [m[3], m[7], m[11], m[15]],
        ]
    tx, ty, tz = node.get("translation", [0.0, 0.0, 0.0])
    qx, qy, qz, qw = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
    sx, sy, sz = node.get("scale", [1.0, 1.0, 1.0])
    r00 = 1.0 - 2.0 * (qy * qy + qz * qz)
    r01 = 2.0 * (qx * qy - qz * qw)
    r02 = 2.0 * (qx * qz + qy * qw)
    r10 = 2.0 * (qx * qy + qz * qw)
    r11 = 1.0 - 2.0 * (qx * qx + qz * qz)
    r12 = 2.0 * (qy * qz - qx * qw)
    r20 = 2.0 * (qx * qz - qy * qw)
    r21 = 2.0 * (qy * qz + qx * qw)
    r22 = 1.0 - 2.0 * (qx * qx + qy * qy)
    return [
        [r00 * sx, r01 * sy, r02 * sz, tx],
        [r10 * sx, r11 * sy, r12 * sz, ty],
        [r20 * sx, r21 * sy, r22 * sz, tz],
        [0.0, 0.0, 0.0, 1.0],
    ]


@unittest.skipUnless(resolve_glb().is_file(), "Chưa dựng bản thật singularity-samos-olympus")
class SingularitySamosOlympusRealTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.glb_path = resolve_glb()
        cls.gltf = read_glb_json(cls.glb_path)
        cls.nodes = cls.gltf["nodes"]
        cls.names = [n.get("name") or "" for n in cls.nodes]

        parents: dict[int, int] = {}
        for idx, n in enumerate(cls.nodes):
            for ch in n.get("children", []):
                parents[ch] = idx
        cls.world_mats: dict[int, list[list[float]]] = {}

        def wmat(i: int) -> list[list[float]]:
            if i not in cls.world_mats:
                lm = node_local_matrix(cls.nodes[i])
                cls.world_mats[i] = mat4_mul(wmat(parents[i]), lm) if i in parents else lm
            return cls.world_mats[i]

        for i in range(len(cls.nodes)):
            wmat(i)

    def test_dimensions_and_height(self):
        lo = [1e9, 1e9, 1e9]
        hi = [-1e9, -1e9, -1e9]
        meshes = self.gltf["meshes"]
        accs = self.gltf["accessors"]
        for idx, n in enumerate(self.nodes):
            if "mesh" not in n:
                continue
            mw = self.world_mats[idx]
            for prim in meshes[n["mesh"]]["primitives"]:
                pos_acc = accs[prim["attributes"]["POSITION"]]
                pmin, pmax = pos_acc["min"], pos_acc["max"]
                for x in (pmin[0], pmax[0]):
                    for y in (pmin[1], pmax[1]):
                        for z in (pmin[2], pmax[2]):
                            wx, wy, wz = mat4_vec(mw, x, y, z, 1.0)
                            lo = [min(lo[0], wx), min(lo[1], wy), min(lo[2], wz)]
                            hi = [max(hi[0], wx), max(hi[1], wy), max(hi[2], wz)]
        span_x = hi[0] - lo[0]
        span_z = hi[2] - lo[2]
        top_y = hi[1]
        self.assertGreaterEqual(max(span_x, span_z), 56.0)
        self.assertLessEqual(max(span_x, span_z), 63.0)
        self.assertAlmostEqual(top_y, 64.0, delta=2.8)

    def test_required_parts_present(self):
        required = (
            "SM_hex_marble_rim",
            "SM_aegean_sea_water",
            "SM_pentelic_cliff_massif",
            "SM_exedra_sunstar_floor",
            "SM_fountain_rim",
            "SM_rotunda_silver_dome",
            "SM_central_grand_stair_steps",
            "SM_right_long_stair_steps",
            "SM_olive_tree",
            "SM_temple_gold_dome",
            "SM_pediment_relief",
            "SM_trireme_ship",
        )
        for name in required:
            self.assertIn(name, self.names, f"Thiếu bộ phận bắt buộc: {name}")

    def test_counts_match_concept_inventory(self):
        exedra_cols = [n for n in self.names if re.fullmatch(r"SM_exedra_col_\d+", n)]
        self.assertEqual(len(exedra_cols), 26)
        braziers = [n for n in self.names if re.fullmatch(r"SM_brazier_\d+", n)]
        self.assertEqual(len(braziers), 10)
        falls = [n for n in self.names if n.startswith("SM_waterfall_") and not n.endswith("_plunge_foam")]
        self.assertEqual(len(falls), 6)
        statues = ("SM_statue_temple_porch", "SM_statue_stair_left", "SM_statue_stair_right", "SM_statue_fountain")
        for st in statues:
            self.assertIn(st, self.names)

    def test_anti_spoiler(self):
        forbidden = {"fiora", "tom", "zeus", "apollo", "pha", "arrow", "bow", "crew", "sailor", "person", "character"}
        for name in self.names:
            tokens = set(re.split(r"[^a-z0-9]+", name.lower()))
            bad = forbidden & tokens
            self.assertFalse(bad, f"Vi phạm chống spoil L2/L4 trên node '{name}': {bad}")

    def test_sculpts_face_outward(self):
        # Mặt trước lúc nặn = -Y Blender = +Z glTF `(0, 0, 1)`.
        # Phù điêu trán tường & 3 tượng mặt tiền Đại điện hướng thẳng về -Y (`+Z` glTF).
        for front_name in ("SM_pediment_relief", "SM_statue_temple_porch", "SM_statue_stair_left", "SM_statue_stair_right"):
            idx = self.names.index(front_name)
            mw = self.world_mats[idx]
            fx, fy, fz = mat4_vec(mw, 0.0, 0.0, 1.0, 0.0)
            fn = math.sqrt(fx * fx + fy * fy + fz * fz)
            self.assertGreater(fz / fn, 0.98, f"{front_name} không quay mặt ra -Y/+Z glTF (quên rotation_mode='XYZ'?)")

        # Tượng đài phun, Cây ô liu & Thuyền Trireme quay mặt trước ra ngoài tâm gốc `(0, 0)` trên mặt phẳng XZ glTF.
        for radial_name in ("SM_statue_fountain", "SM_olive_tree", "SM_trireme_ship"):
            idx = self.names.index(radial_name)
            mw = self.world_mats[idx]
            px, _, pz = mw[0][3], mw[1][3], mw[2][3]
            fx, _, fz = mat4_vec(mw, 0.0, 0.0, 1.0, 0.0)
            d = math.hypot(px, pz) * math.hypot(fx, fz)
            self.assertGreater(d, 1e-4, f"{radial_name} đặt trùng tâm gốc")
            dot = (px * fx + pz * fz) / d
            self.assertGreater(dot, 0.95, f"{radial_name} không quay mặt ra ngoài (dot={dot:.3f})")

    def test_every_material_textured(self):
        for mat in self.gltf.get("materials", []):
            pbr = mat.get("pbrMetallicRoughness", {})
            self.assertIn("baseColorTexture", pbr, f"Vật liệu '{mat.get('name')}' thiếu baseColorTexture")

    def test_triangle_budget(self):
        mesh_tris: list[int] = []
        for mesh in self.gltf["meshes"]:
            t = 0
            for p in mesh["primitives"]:
                idx = p.get("indices")
                if idx is not None:
                    t += self.gltf["accessors"][idx]["count"] // 3
            mesh_tris.append(t)
        total = sum(mesh_tris[n["mesh"]] for n in self.nodes if "mesh" in n)
        self.assertGreater(total, 15_000)
        self.assertLessEqual(total, 600_000)


if __name__ == "__main__":
    unittest.main()
