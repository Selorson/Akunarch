"""
E3 `singularity-kyoto-sanctuary` — BẢN THẬT v3 (Claude, thí điểm 2026-11-16).

Bố cục, camera, cao độ: `E:\\Akunarch\\docs\\e3_pilot\\kyoto_v3_design.md` (khối dáng v4 anh đã duyệt).
Module riêng cho bản thật: KHÔNG dùng `singularity_kyoto_sanctuary_parts.py` (bản cơ khí dùng chung module đó).

Toạ độ Blender Z-up, mét. Sa bàn 28×28, đáy lớp đất cắt z −3,2, mặt đất 0, nước 0,45, sân dưới 2, sân trên 5.
- Đá xếp, lát đá, gỗ, mái ngói, trúc, cầu, thuyền, torii, đèn: dựng bằng code (bmesh) + texture Poly Haven có normal.
- Hữu cơ (phong trên mỏm đá, cụm đá rêu): TRELLIS.2 / Pixal3D từ ảnh cắt concept, file `projects/<slug>/parts/e3v3_*.glb`.
- Vòng sửa v2 (phản hồi mốc b, A1–A10): đồi sau là gò kín dựng bằng code + mỏm đá TRELLIS kín, tháp trên gò (bỏ thềm
  xây + thang), sông một khối nước tới mép sa bàn có mặt cắt riêng, ghềnh = vệt nước trắng, sỏi cào, phong đỏ thẫm.
- Chống spoil: không nhân vật, không kiếm, không thúng hồng; thuyền trống.
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as _mb  # noqa: E402,F401  (đưa thư viện kit vào sys.path)
import _aaa_monument_kit as kit  # noqa: E402
import _jp_roof_kit as rk  # noqa: E402

SLUG = "singularity-kyoto-sanctuary"
SCULPT_DIR = Path(r"E:\Akunarch\projects") / SLUG / "parts"

# ---------------- cao độ & bố cục (kyoto_v3_design.md §2–3) ----------------
Z_BOT, Z_EARTH, Z_BED, Z_WATER, Z_LOWER, Z_COURT = -3.2, 0.0, -0.7, 0.45, 2.0, 5.0
Z_DECK, Z_EAVE, Z_RIDGE = 6.95, 11.7, 18.2
HALF = 14.0
HERO_CAM = Vector((59.2388, -62.1117, 37.2294))

HAIDEN_L, HAIDEN_F, HAIDEN_R = (-12.29, -6.27), (-2.68, -5.72), (-2.13, 7.17)
TORII_LEGS = ((5.55, -12.9), (5.35, -7.5))
STAIR_X0, STAIR_X1, STAIR_Y0, STAIR_Y1 = 1.2, -4.6, -11.8, -8.8
CHOZUYA_C = (6.52, -1.85)
BELFRY_C = (-1.87, 9.56)
MAPLE_ROOT = (5.5, 10.1)
TOROS = ((-12.15, -9.02), (7.37, -12.84), (7.0, -6.16))
# v2 (phản hồi A2): tháp trên gò đồi sau, sát góc sau; cùng tia nhìn hero với thềm cũ (−5,8; 10,9; 12), lệch ~15 px trái
PAGODA_C, Z_PAGODA = (-7.3, 11.71), 11.64
HILL_Y0 = 9.4                                 # mép nam đồi sau: sau hộp bao mái bái điện (y ≤ 9,18), Ruling R10
BRIDGE_Y, BRIDGE_X0, BRIDGE_X1 = -7.4, 8.6, 14.0
BOAT_C = (11.75, 5.0)
# đá ghềnh (x, y, cỡ): sát chân cầu phía bờ trong + góc trước, vệt nước trắng kéo theo dòng −Y (A5)
RAPIDS = ((9.75, -8.6, 0.75), (10.4, -6.1, 0.6), (9.9, -10.7, 0.8), (10.9, -12.3, 0.7), (12.4, -12.7, 0.6), (11.4, -9.9, 0.5))

# tường kè (đường chân ngoài): W1 trước-trái, W2 má thang, W3 sau sân dưới (lệch chéo, Ruling R6), W4 bờ sông
W1 = ((-14.0, -14.0), (-4.6, -14.0))
W2 = ((-4.6, -14.0), (-4.6, -7.0))
W3 = ((-4.6, -7.0), (9.5, -4.5))
W4 = ((9.5, -4.5), (10.8, 14.0))
W5 = ((9.0, -13.3), (9.0, -4.59))
BATTER = 0.10
COURT_CORE = [(-14.0, -13.5), (-4.9, -13.5), (-4.9, -6.7), (9.2, -4.2), (10.27, 14.0), (-14.0, 14.0)]
LOWER_POLY = [(-4.6, -13.3), (9.0, -13.3), (9.0, -4.59), (-4.6, -7.0)]
# v2 (phản hồi A3): sông là MỘT khối nước chạy tới mép phải + trước + sau sa bàn (bỏ bờ cỏ ngoài sông)
RIVER_POLY = [(9.0, -14.0), (14.0, -14.0), (14.0, 14.0), (10.8, 14.0), (9.5, -4.5), (9.0, -4.59)]
LAND_POLY = [(-14.0, -14.0), (9.0, -14.0), (9.0, -4.59), (9.5, -4.5), (10.8, 14.0), (-14.0, 14.0)]


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    rng: random.Random = field(default_factory=lambda: random.Random(3))
    ground: list = field(default_factory=list)
    _bvh: object = None
    allow_missing_sculpts: bool = False


# ---------------- vật liệu ----------------

def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "soil_top": ph("KY3_soil_top", "brown_mud_leaves_01", base_override_linear=(0.10, 0.07, 0.045), contrast=1.4, res=1024),
        "soil_clay": ph("KY3_soil_clay", "red_laterite_soil_stones", base_override_linear=(0.36, 0.24, 0.13), contrast=1.35, res=1024),
        "soil_gravel": ph("KY3_soil_gravel", "rock_face_03", base_override_linear=(0.30, 0.27, 0.23), contrast=1.5, res=1024),
        "stone": ph("KY3_stone_jp", "rock_face_03", base_override_linear=(0.34, 0.34, 0.31), contrast=1.4, ao_strength=0.6, normal_strength=1.4, res=1024),
        "stone_moss": ph("KY3_stone_moss", "mossy_stone_wall", tint_rgb=(0.8, 0.88, 0.72), contrast=1.2, normal_strength=1.4, res=1024),
        "stone_wall_tex": ph("KY3_stone_wall_tex", "japanese_stone_wall", tint_rgb=(0.9, 0.9, 0.86), contrast=1.1, normal_strength=1.4, res=1024),
        "flag": ph("KY3_flagstone", "rock_face_03", base_override_linear=(0.46, 0.45, 0.41), contrast=1.35, res=1024),
        "cobble": ph("KY3_mossy_cobble", "mossy_cobblestone", tint_rgb=(0.95, 1.0, 0.9), contrast=1.1, res=1024),
        "gravel": ph("KY3_gravel", "aerial_sand", base_override_linear=(0.80, 0.72, 0.56), contrast=1.25, rough_scale=0.95, res=1024),
        "riverbed": ph("KY3_riverbed", "aerial_sand", base_override_linear=(0.44, 0.39, 0.30), contrast=1.6, res=512),
        "moss": ph("KY3_moss", "mossy_rock", tint_rgb=(0.72, 0.85, 0.55), contrast=1.3, res=1024),
        "wood_black": ph("KY3_wood_black", "fine_grained_wood", base_override_linear=(0.030, 0.024, 0.020), contrast=1.2, rough_scale=0.7, res=512),
        "wood_brown": ph("KY3_wood_brown", "brown_planks_03", tint_rgb=(0.75, 0.62, 0.50), contrast=1.1, res=1024),
        "wood_warm": ph("KY3_wood_warm", "fine_grained_wood", base_override_linear=(0.42, 0.27, 0.14), contrast=1.2, res=512),
        "tatami": ph("KY3_tatami", "fine_grained_wood", base_override_linear=(0.60, 0.53, 0.28), contrast=0.9, rough_scale=0.9, res=512),
        "paper": ph("KY3_shoji_paper", "painted_plaster_wall", base_override_linear=(0.86, 0.83, 0.74), contrast=0.6, rough_scale=0.9, res=512),
        "plaster": ph("KY3_plaster", "painted_plaster_wall", base_override_linear=(0.80, 0.78, 0.72), contrast=0.9, res=512),
        "roof_tile": ph("KY3_roof_tile", "grey_roof_tiles_02", base_override_linear=(0.23, 0.24, 0.26), metallic=0.1, rough_scale=0.75, contrast=1.3, res=1024),
        "roof_trim": ph("KY3_roof_trim", "castle_wall_slates", base_override_linear=(0.05, 0.05, 0.055), metallic=0.2, rough_scale=0.7, res=512),
        "gold": ph("KY3_gold", "metal_plate_02", base_override_linear=(0.80, 0.56, 0.18), metallic=0.9, rough_scale=0.35, contrast=1.2, res=512),
        "vermilion": ph("KY3_vermilion", "painted_plaster_wall", base_override_linear=(0.62, 0.075, 0.035), contrast=1.0, rough_scale=0.55, res=512),
        "lacquer": ph("KY3_black_lacquer", "metal_plate", base_override_linear=(0.025, 0.025, 0.025), rough_scale=0.45, res=512),
        "bronze": ph("KY3_bronze", "rusty_metal_03", base_override_linear=(0.28, 0.20, 0.11), metallic=0.85, rough_scale=0.55, contrast=1.3, res=512),
        "bamboo_green": ph("KY3_bamboo_green", "bark_willow_02", base_override_linear=(0.20, 0.36, 0.09), contrast=0.9, rough_scale=0.55, res=512),
        "bamboo_yellow": ph("KY3_bamboo_yellow", "fine_grained_wood", base_override_linear=(0.66, 0.53, 0.22), contrast=0.9, rough_scale=0.6, res=512),
        "bamboo_leaf": ph("KY3_bamboo_leaf", "aerial_grass_rock", base_override_linear=(0.24, 0.46, 0.10), contrast=1.4, res=512),
        "straw": ph("KY3_straw", "thatch_roof_angled", base_override_linear=(0.66, 0.53, 0.26), contrast=1.3, res=512),
        "shide": ph("KY3_shide_paper", "painted_plaster_wall", base_override_linear=(0.95, 0.95, 0.93), contrast=0.4, res=512),
        "water": kit.build_rippled_water_material("KY3_water", deep_rgb=(0.04, 0.26, 0.36), shallow_rgb=(0.13, 0.52, 0.60),
                                                  caustic_rgb=(0.45, 0.85, 0.88), roughness=0.12, emit_strength=0.12),
        "water_cut": glassy(kit.build_rippled_water_material("KY3_water_cut", deep_rgb=(0.12, 0.48, 0.40), shallow_rgb=(0.35, 0.75, 0.62),
                                                            caustic_rgb=(0.55, 0.92, 0.78), roughness=0.05, emit_strength=0.08), 0.85),
        "cliff": ph("KY3_cliff_moss", "cliff_side", tint_rgb=(0.55, 0.62, 0.48), contrast=1.2, normal_strength=1.3, res=1024),
        "bark": ph("KY3_bark", "bark_brown_02", base_override_linear=(0.09, 0.065, 0.05), contrast=1.3, res=512),
        "maple_leaf": ph("KY3_maple_leaf", "aerial_grass_rock", base_override_linear=(0.55, 0.06, 0.035), contrast=1.5, res=512),
        "foam": kit.build_rippled_water_material("KY3_foam", deep_rgb=(0.62, 0.80, 0.80), shallow_rgb=(0.86, 0.95, 0.95),
                                                 caustic_rgb=(0.97, 1.0, 1.0), roughness=0.3, emit_strength=0.15),
    }


def glassy(m, weight):
    """Mặt cắt nước trong như kính: bật transmission (glTF KHR_materials_transmission + ior 1,33)."""
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Transmission Weight"].default_value = weight
    bsdf.inputs["IOR"].default_value = 1.33
    return m


# ---------------- tiện ích hình học ----------------

def nz(x, y, s=0.0):
    """Nhiễu mượt [-1, 1] rẻ tiền (tổng sin) cho mép cắt, gò, mép rêu."""
    return (math.sin(x * 1.7 + s) * math.cos(y * 1.3 - s * 0.7) + 0.5 * math.sin(x * 3.9 - y * 2.7 + s * 2.1)
            + 0.25 * math.sin(x * 7.3 + y * 6.1 + s)) / 1.75


class Geo:
    """Gom nhiều khối vào một bmesh, mỗi mặt mang chỉ số vật liệu theo tên."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats: list[str] = []

    def mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def face(self, verts, mat):
        f = self.bm.faces.new(verts)
        f.material_index = self.mi(mat)
        return f

    def chamfer_box(self, M, a, b, h, c, mat, skew=0.0, jit=None):
        """Hộp vát cạnh nửa kích thước (a, b, h), vát c; skew trượt đỉnh theo X (đá đa giác); jit lệch góc."""
        c = min(c, a * 0.45, b * 0.45, h * 0.45)
        V = {}
        for i in (-1, 1):
            for j in (-1, 1):
                for k in (-1, 1):
                    d = jit((i, j, k)) if jit else Vector((0, 0, 0))
                    sh = skew * k
                    for ax, p in (("x", (i * a, j * (b - c), k * (h - c))), ("y", (i * (a - c), j * b, k * (h - c))),
                                  ("z", (i * (a - c), j * (b - c), k * h))):
                        V[(i, j, k, ax)] = self.bm.verts.new(M @ (Vector(p) + d + Vector((sh, 0, 0))))
        q = lambda *ks: self.face([V[k] for k in ks], mat)  # noqa: E731
        for i in (-1, 1):
            q((i, -1, -1, "x"), (i, 1, -1, "x"), (i, 1, 1, "x"), (i, -1, 1, "x"))
        for j in (-1, 1):
            q((-1, j, -1, "y"), (1, j, -1, "y"), (1, j, 1, "y"), (-1, j, 1, "y"))
        for k in (-1, 1):
            q((-1, -1, k, "z"), (1, -1, k, "z"), (1, 1, k, "z"), (-1, 1, k, "z"))
        if c > 1e-4:
            for j in (-1, 1):
                for k in (-1, 1):
                    q((-1, j, k, "y"), (1, j, k, "y"), (1, j, k, "z"), (-1, j, k, "z"))
            for i in (-1, 1):
                for k in (-1, 1):
                    q((i, -1, k, "x"), (i, 1, k, "x"), (i, 1, k, "z"), (i, -1, k, "z"))
            for i in (-1, 1):
                for j in (-1, 1):
                    q((i, j, -1, "x"), (i, j, 1, "x"), (i, j, 1, "y"), (i, j, -1, "y"))
            for i in (-1, 1):
                for j in (-1, 1):
                    for k in (-1, 1):
                        q((i, j, k, "x"), (i, j, k, "y"), (i, j, k, "z"))

    def box(self, center, size, mat, rz=0.0, c=0.0, M=None):
        T = (M or Matrix()) @ Matrix.Translation(Vector(center)) @ Matrix.Rotation(rz, 4, "Z")
        if c > 0:
            self.chamfer_box(T, size[0] / 2, size[1] / 2, size[2] / 2, c, mat)
            return
        vs = [self.bm.verts.new(T @ Vector((sx * size[0] / 2, sy * size[1] / 2, sz * size[2] / 2)))
              for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.face([vs[i] for i in f], mat)

    def beam(self, a, b, w, h, mat, up=None):
        """Dầm tiết diện w×h từ a tới b (tâm tiết diện trên đường a→b)."""
        a, b = Vector(a), Vector(b)
        t = (b - a)
        if t.length < 1e-6:
            return
        t.normalize()
        up = Vector(up) if up is not None else Vector((0, 0, 1))
        s = t.cross(up)
        if s.length < 1e-6:
            s = t.cross(Vector((1, 0, 0)))
        s.normalize()
        u = s.cross(t).normalized()
        cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ra = [self.bm.verts.new(a + s * (x * w / 2) + u * (y * h / 2)) for x, y in cs]
        rb = [self.bm.verts.new(b + s * (x * w / 2) + u * (y * h / 2)) for x, y in cs]
        self.face(list(reversed(ra)), mat)
        self.face(rb, mat)
        for k in range(4):
            self.face([ra[k], ra[(k + 1) % 4], rb[(k + 1) % 4], rb[k]], mat)

    def lathe(self, M, profile, seg, mat, cap=True):
        rings = []
        for r, z in profile:
            rings.append([self.bm.verts.new(M @ Vector((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)))
                          for k in range(seg)])
        for ra, rb in zip(rings, rings[1:]):
            for k in range(seg):
                kn = (k + 1) % seg
                self.face([ra[k], ra[kn], rb[kn], rb[k]], mat)
        if cap:
            self.face(list(reversed(rings[0])), mat)
            self.face(rings[-1], mat)

    def cyl(self, M, r0, r1, z0, z1, seg, mat):
        self.lathe(M, [(r0, z0), (r1, z1)], seg, mat)

    def tube(self, pts, radii, seg, mat, cap=True):
        pts = [Vector(p) for p in pts]
        rings = []
        prev_a = None
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = t.cross(Vector((0, 0, 1)))
            if a.length < 1e-4:
                a = prev_a if prev_a is not None else Vector((1, 0, 0))
            a.normalize()
            prev_a = a
            b = t.cross(a).normalized()
            r = radii[i] if isinstance(radii, (list, tuple)) else radii
            rings.append([self.bm.verts.new(p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * r)
                          for k in range(seg)])
        for ra, rb in zip(rings, rings[1:]):
            for k in range(seg):
                kn = (k + 1) % seg
                self.face([ra[k], ra[kn], rb[kn], rb[k]], mat)
        if cap:
            self.face(list(reversed(rings[0])), mat)
            self.face(rings[-1], mat)

    def prism(self, poly, z0, z1, mat, top_mat=None, side_mat=None, step=0.0, rough=None, cut_mat=None):
        """Lăng trụ đứng trên đa giác XY (CCW). z0/z1 là số hoặc hàm (x, y) → z.
        step > 0: chia cạnh mỗi `step` m; rough(x, y, nx, ny) → độ lệch ngang mép cắt (chỉ cạnh nằm trên mép sa bàn);
        cut_mat: vật liệu riêng cho mặt bên nằm trên mép sa bàn."""
        f0 = z0 if callable(z0) else (lambda x, y, z=z0: z)
        f1 = z1 if callable(z1) else (lambda x, y, z=z1: z)
        pts = []
        n = len(poly)
        for i in range(n):
            ax, ay = poly[i]
            bx, by = poly[(i + 1) % n]
            L = math.hypot(bx - ax, by - ay)
            k = max(1, int(L / step)) if step > 0 else 1
            edge = abs(ax - bx) < 1e-6 and abs(abs(ax) - HALF) < 1e-6 or abs(ay - by) < 1e-6 and abs(abs(ay) - HALF) < 1e-6
            nx, ny = (by - ay) / L, -(bx - ax) / L
            for j in range(k):
                t = j / k
                pts.append((ax + (bx - ax) * t, ay + (by - ay) * t, nx, ny, edge))
        rows = 3 if rough else 1
        rings = []
        for r in range(rows + 1):
            ring = []
            for x, y, nx, ny, edge in pts:
                za, zb = f0(x, y), f1(x, y)
                z = za + (zb - za) * r / rows
                off = rough(x, y + z * 0.37, nx, ny) if (rough and edge) else 0.0
                ring.append(self.bm.verts.new((x + nx * off, y + ny * off, z)))
            rings.append(ring)
        self.face(list(reversed(rings[0])), mat)
        self.face(rings[-1], top_mat or mat)
        for ra, rb in zip(rings, rings[1:]):
            for i in range(len(pts)):
                j = (i + 1) % len(pts)
                self.face([ra[i], ra[j], rb[j], rb[i]], cut_mat if (cut_mat and pts[i][4]) else (side_mat or mat))

    def heightfield(self, x0, y0, x1, y1, nx, ny, zf, mat, skirt_z=None):
        """Lưới cao độ z = zf(x, y) trên chữ nhật, kèm váy xuống skirt_z (đóng kín 4 cạnh)."""
        g = [[self.bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, zf(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)))
              for i in range(nx + 1)] for j in range(ny + 1)]
        for j in range(ny):
            for i in range(nx):
                self.face([g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]], mat)
        if skirt_z is not None:
            border = [g[0][i] for i in range(nx + 1)] + [g[j][nx] for j in range(1, ny + 1)] + \
                     [g[ny][i] for i in range(nx - 1, -1, -1)] + [g[j][0] for j in range(ny - 1, 0, -1)]
            low = [self.bm.verts.new((v.co.x, v.co.y, skirt_z)) for v in border]
            for k in range(len(border)):
                kn = (k + 1) % len(border)
                self.face([border[k], low[k], low[kn], border[kn]], mat)
            self.face(low, mat)

    def build(self, ctx, name, parent, uv=0.45, smooth=False, location=(0, 0, 0), rz=0.0):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(ctx.mats[m])
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        uv_box(me, uv)
        ob = bpy.data.objects.new(name, me)
        ob.rotation_mode = "XYZ"
        ob.location = location
        ob.rotation_euler = (0, 0, rz)
        ctx.scene.collection.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        return ob


def uv_box(me, scale):
    """UV chiếu hộp theo pháp tuyến, giữ nguyên chỉ số vật liệu."""
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                uv[li].uv = (v.x * scale, v.y * scale)
            elif ax >= ay:
                uv[li].uv = (v.y * scale, v.z * scale)
            else:
                uv[li].uv = (v.x * scale, v.z * scale)


def group(ctx, name, parent=None, location=(0, 0, 0), rz=0.0):
    e = kit.create_part_empty(ctx.scene, name)
    e.rotation_mode = "XYZ"
    e.location = location
    e.rotation_euler = (0, 0, rz)
    if parent is not None:
        e.parent = parent
    return e


def face_camera_rz(x, y):
    """Góc quay Z để mặt trước (−Y cục bộ) nhìn về camera hero."""
    d = HERO_CAM - Vector((x, y, 0))
    return math.atan2(d.x, -d.y)


def ground_z(ctx, x, y, default=Z_COURT):
    if ctx._bvh is None:
        verts, polys = [], []
        for ob in ctx.ground:
            me = ob.data
            mw = ob.matrix_world
            base = len(verts)
            verts += [mw @ v.co for v in me.vertices]
            polys += [[base + i for i in p.vertices] for p in me.polygons]
        ctx._bvh = BVHTree.FromPolygons(verts, polys) if verts else None
    if ctx._bvh is None:
        return default
    hit = ctx._bvh.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else default


def add_ground(ctx, *objs):
    bpy.context.view_layer.update()
    ctx.ground += list(objs)
    ctx._bvh = None


# ---------------- tường đá xếp ----------------

def stone_wall(G, rng, p0, p1, zb, zt, style="poly", out=+1, batter=BATTER, thick=0.7, moss=0.35, mat=("stone", "stone_moss")):
    """Đá xếp dọc đường chân p0→p1. zb/zt: hàm s (m dọc tường) → cao độ chân/đỉnh. out=+1: mặt ngoài bên phải hướng đi.
    style 'poly' = đá đa giác (uchikomi/nozura), 'rect' = khối chữ nhật (kirikomi-hagi)."""
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0))
    u = (p1 - p0)
    L = u.length
    u.normalize()
    n_out = Vector((u.y, -u.x, 0)) * out
    n_in = -n_out
    upv = (Vector((0, 0, 1)) + n_in * batter).normalized()
    dep = (n_in - Vector((0, 0, 1)) * batter).normalized()
    samples = [i * L / 20 for i in range(21)]
    z = min(zb(s) for s in samples)
    zmax = max(zt(s) for s in samples)
    while z < zmax - 0.05:
        hrow = rng.uniform(0.36, 0.62) if style == "poly" else rng.uniform(0.46, 0.56)
        s = -rng.uniform(0.0, 0.6)
        while s < L:
            w = rng.uniform(0.45, 1.05) if style == "poly" else rng.uniform(0.9, 1.45)
            s0, s1 = max(s, 0.0), min(s + w, L)
            s += w
            if s1 - s0 < 0.18:
                continue
            sm = (s0 + s1) / 2
            zb_, zt_ = zb(sm), zt(sm)
            z0, z1 = max(z, zb_ - 0.25), min(z + hrow, zt_)
            if z1 - z0 < 0.14 or z1 <= zb_:
                continue
            zc = (z0 + z1) / 2
            gap = 0.06 if style == "poly" else 0.045
            a, h, b = (s1 - s0 - gap) / 2, (z1 - z0 - gap) / 2, thick / 2
            proud = rng.uniform(0.0, 0.07 if style == "poly" else 0.03)
            c = p0 + u * sm + n_in * (batter * (zc - zb_) + b - proud) + Vector((0, 0, zc))
            M = Matrix(((u.x, dep.x, upv.x, c.x), (u.y, dep.y, upv.y, c.y), (u.z, dep.z, upv.z, c.z), (0, 0, 0, 1)))
            m = mat[1] if rng.random() < moss + (1 - moss) * max(0.0, (zc - (zt_ - 1.3)) / 1.3) * 0.8 else mat[0]
            if style == "poly":
                jit = lambda key, r=rng: Vector((r.uniform(-0.04, 0.04), r.uniform(-0.03, 0.03), r.uniform(-0.03, 0.03)))  # noqa: E731
                G.chamfer_box(M, a, b, h, rng.uniform(0.05, 0.09), m, skew=rng.uniform(-0.09, 0.09), jit=jit)
            else:
                G.chamfer_box(M, a, b, h, 0.035, m)
        z += hrow


def moss_cap(G, p0, p1, z_fn, out=+1, width=0.9, seed=0.0, inset0=0.0):
    """Dải rêu phủ mép đỉnh tường, mép ngoài lượn sóng."""
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0))
    u = p1 - p0
    L = u.length
    u.normalize()
    n_in = -Vector((u.y, -u.x, 0)) * out
    k = max(2, int(L / 0.4))
    outer, inner = [], []
    for i in range(k + 1):
        s = L * i / k
        z = z_fn(s) + 0.04
        o = inset0 - 0.05 - 0.12 * (0.5 + 0.5 * nz(s, seed, seed))
        outer.append(G.bm.verts.new(p0 + u * s + n_in * o + Vector((0, 0, z - 0.08))))
        inner.append(G.bm.verts.new(p0 + u * s + n_in * (inset0 + width) + Vector((0, 0, z))))
    for i in range(k):
        G.face([outer[i], outer[i + 1], inner[i + 1], inner[i]], "moss")


# ---------------- 1. nền: lớp đất cắt, sân, tường kè, cầu thang, lát đá ----------------

def strata_noise(k):
    return lambda x, y: 0.38 * nz(x * 0.45, y * 0.45, k * 1.9)


def rake_gravel(ctx, parent):
    """A7: vân cào trên sỏi sân trên — gờ tam giác thấp song song trục X, 3 vòng đồng tâm quanh chōzuya và mỏm đá phong."""
    rings = ((CHOZUYA_C, 2.2), (MAPLE_ROOT, 3.4))
    other = [(BELFRY_C, 2.4), ((4.6, 12.6), 2.0)]

    def free(x, y, holes):
        if y < -7.0 + (x + 4.6) * 2.5 / 14.1 + 0.7 or x > 9.5 + (y + 4.5) * 1.3 / 18.5 - 0.8 or y > 13.5:
            return False                                                    # chân tường W3 / W4, mép sau
        if x < (1.2 if -2.4 < y < 4.0 else -0.6) or abs(y - 0.7) < 0.95 or (y > HILL_Y0 - 0.3 and x < 1.8):
            return False                                                    # hiên bái điện, lối đá, chân đồi sau
        return all(math.hypot(x - c[0], y - c[1]) > r for c, r in holes)

    G = Geo()

    def ridge(pts):
        rows = []
        for x, y, tx, ty in pts:
            nx, ny = -ty * 0.06, tx * 0.06
            rows.append([G.bm.verts.new((x + nx, y + ny, Z_COURT - 0.005)), G.bm.verts.new((x, y, Z_COURT + 0.035)),
                         G.bm.verts.new((x - nx, y - ny, Z_COURT - 0.005))])
        for a, b in zip(rows, rows[1:]):
            G.face([a[0], b[0], b[1], a[1]], "gravel")
            G.face([a[1], b[1], b[2], a[2]], "gravel")

    def runs(pts, ok):
        cur = []
        for p, k in zip(pts + [None], ok + [False]):
            if k:
                cur.append(p)
                continue
            if len(cur) >= 3:
                ridge(cur)
            cur = []

    line_holes = [(c, r + 1.05) for c, r in rings] + other
    y = -4.6
    while y < 13.5:
        pts = [(-0.6 + 0.25 * i, y, 1.0, 0.0) for i in range(47)]
        runs(pts, [free(p[0], p[1], line_holes) for p in pts])
        y += 0.3
    for c, r0 in rings:
        for k in range(3):
            R = r0 + 0.3 + 0.3 * k
            n = int(2 * math.pi * R / 0.25)
            pts = [(c[0] + R * math.cos(2 * math.pi * i / n), c[1] + R * math.sin(2 * math.pi * i / n),
                    -math.sin(2 * math.pi * i / n), math.cos(2 * math.pi * i / n)) for i in range(n + 1)]
            runs(pts, [free(p[0], p[1], other) for p in pts])
    return G.build(ctx, "KY_gravel_rake", parent, uv=0.33)


def build_base(ctx, parent):
    g = group(ctx, "KY_base_grp", parent)
    rng = ctx.rng
    rough = lambda x, y, nx, ny: 0.22 * nz(x * 1.3, y * 1.3, 4.0) + 0.08 * nz(x * 4.1, y * 3.7, 9.0)  # noqa: E731
    sq = [(-HALF, -HALF), (HALF, -HALF), (HALF, HALF), (-HALF, HALF)]
    n1, n2 = strata_noise(1), strata_noise(2)


    def mid_top(x, y):
        """Đỉnh vỉa sét; dưới lòng sông hạ xuống dưới đáy cát (A4: nước → cát sỏi → vỉa đất, không dải cỏ chen giữa)."""
        if abs(x - HALF) < 1e-6:
            d = -1.0
        elif abs(y + HALF) < 1e-6:
            d = 9.0 - x
        elif abs(y - HALF) < 1e-6:
            d = 10.8 - x
        else:
            d = -1.0 if x >= 9.0 - 1e-6 else 99.0
        return min(-0.8 + n2(x, y), Z_BED - 0.45 + 2.0 * max(0.0, d))

    G = Geo()  # vỉa đá sỏi đáy
    G.prism(sq, Z_BOT, lambda x, y: -2.0 + n1(x, y), "soil_gravel", step=0.5, rough=rough)
    G.build(ctx, "KY_geo_soil_base", g, uv=0.35)
    G = Geo()  # vỉa sét giữa
    G.prism(sq, lambda x, y: -2.0 + n1(x, y), mid_top, "soil_clay", step=0.5, rough=rough)
    G.build(ctx, "KY_geo_strata_mid", g, uv=0.35)
    G = Geo()  # vỉa đất đen trên (đất liền) + dưới sông: đất đen mỏng rồi lớp cát sỏi đáy
    G.prism(LAND_POLY, mid_top, Z_EARTH, "soil_top", top_mat="moss", step=0.5, rough=rough)
    G.prism(RIVER_POLY, mid_top, Z_BED - 0.18, "soil_top", step=0.5, rough=rough)
    G.prism(RIVER_POLY, Z_BED - 0.18, Z_BED, "riverbed", step=0.5, rough=rough)
    G.build(ctx, "KY_geo_strata_top", g, uv=0.35)
    G = Geo()  # đá cuội lộ ra ở mặt cắt (vỉa sỏi + sét), 2 mặt nhìn thấy từ hero: −Y và +X
    for _ in range(40):
        side = rng.choice(((0, -1), (1, 0)))
        t = rng.uniform(-13.6, 13.6)
        x, y = (t, -HALF) if side == (0, -1) else (HALF, t)
        z = rng.uniform(Z_BOT + 0.25, -1.0)
        r = rng.uniform(0.18, 0.42) * (1.4 if z < -2.0 else 0.8)
        M = Matrix.Translation((x - side[0] * r * 0.35, y - side[1] * r * 0.35, z)) @ Matrix.Rotation(rng.uniform(0, 3), 4, "Z")
        G.chamfer_box(M, r, r * rng.uniform(0.6, 0.9), r * rng.uniform(0.5, 0.8), r * 0.35, "stone")
    G.build(ctx, "KY_geo_cut_pebbles", g, uv=0.8)

    # khối lõi sân trên (mặt cắt sau = đất sét, nối liền vỉa đất và mặt cắt đồi sau) + sân dưới + bờ dốc trước
    G = Geo()
    G.prism(COURT_CORE, Z_EARTH, Z_COURT, "stone_wall_tex", top_mat="gravel", step=0.0, cut_mat="soil_clay")
    court = G.build(ctx, "KY_upper_court", g, uv=0.33)
    rake_gravel(ctx, g)
    G = Geo()
    G.prism(LOWER_POLY, Z_EARTH, Z_LOWER, "stone_wall_tex", top_mat="moss")
    G.prism([(-4.6, -14.0), (9.0, -14.0), (9.0, -13.3), (-4.6, -13.3)], Z_EARTH,
            lambda x, y: 0.5 + (Z_LOWER - 0.5) * (y + 14.0) / 0.7 + 0.12 * nz(x, y, 2.0), "moss", step=0.4)
    lower = G.build(ctx, "KY_lower_plaza", g, uv=0.4)

    # gò rêu góc trái (dưới trúc) lên 6,8
    def mound(x, y):
        u, v = (x + 14.0) / 4.5, (y + 14.0) / 7.5
        base = Z_COURT + (1.8 * (1 - u) * (1 - v) + 0.6 * u * (1 - v) + 0.1 * u * v + 1.4 * (1 - u) * v)
        edge = min(u, 1 - u, v, 1 - v)
        return base * min(1.0, edge * 6) + Z_COURT * (1 - min(1.0, edge * 6)) + 0.15 * nz(x * 1.5, y * 1.5, 7.0)
    G = Geo()
    G.heightfield(-14.0, -14.0, -9.5, -6.5, 16, 24, mound, "moss", skirt_z=Z_COURT - 0.3)
    left_mound = G.build(ctx, "KY_left_moss_mound", g, uv=0.4, smooth=True)

    # tường kè: W1 đa giác, W2 đa giác, W3 chữ nhật, W4 chữ nhật nhiều rêu, W5 bờ sân dưới
    mz = lambda s: Z_COURT + max(0.0, 1.8 * (1 - s / 5.0))  # noqa: E731  (đỉnh W1 theo gò trái)
    G = Geo()
    stone_wall(G, rng, *W1, lambda s: Z_EARTH, mz, "poly", out=+1, moss=0.42)
    stone_wall(G, rng, *W2, lambda s: 0.5 + 1.5 * min(1.0, s / 0.7), lambda s: Z_COURT, "poly", out=+1, batter=0.08)
    stone_wall(G, rng, *W3, lambda s: Z_LOWER, lambda s: Z_COURT, "rect", out=+1, batter=0.06, moss=0.45)
    stone_wall(G, rng, *W4, lambda s: Z_BED, lambda s: Z_COURT, "rect", out=+1, batter=0.08, moss=0.65)
    stone_wall(G, rng, *W5, lambda s: Z_BED, lambda s: Z_LOWER, "rect", out=+1, batter=0.05, moss=0.5, thick=0.5)
    G.build(ctx, "KY_ashlar_retaining_stones", g, uv=0.5)
    G = Geo()
    moss_cap(G, *W1, mz, out=+1, width=1.0, seed=1.0, inset0=0.5)
    moss_cap(G, *W2, lambda s: Z_COURT, out=+1, width=0.7, seed=2.0, inset0=0.3)
    moss_cap(G, *W3, lambda s: Z_COURT, out=+1, width=0.8, seed=3.0, inset0=0.3)
    moss_cap(G, *W4, lambda s: Z_COURT, out=+1, width=1.1, seed=4.0, inset0=0.45)
    G.build(ctx, "KY_moss_wall_caps", g, uv=0.5)

    # cầu thang 15 bậc đá + 2 má đá (sode-ishigaki) + đá ốp đỉnh má
    G = Geo()
    n = 15
    run = STAIR_X0 - STAIR_X1
    for i in range(n):
        xa = STAIR_X0 - run * i / n
        xb = STAIR_X0 - run * (i + 1) / n - 0.06
        ztop = Z_LOWER + (Z_COURT - Z_LOWER) * (i + 1) / n
        k = rng.choice((2, 3))
        ys = sorted([STAIR_Y0] + [STAIR_Y0 + (STAIR_Y1 - STAIR_Y0) * (j + rng.uniform(-0.15, 0.15)) / k for j in range(1, k)] + [STAIR_Y1])
        for ya, yb in zip(ys, ys[1:]):
            G.box(((xa + xb) / 2, (ya + yb) / 2, (Z_LOWER - 0.2 + ztop) / 2), (abs(xa - xb), yb - ya - 0.03, ztop - Z_LOWER + 0.2),
                  rng.choice(("flag", "flag", "stone")), c=0.04)
    slope = lambda s: Z_LOWER + 3.0 * s / run + 0.45  # noqa: E731
    stone_wall(G, rng, (STAIR_X0 + 0.3, STAIR_Y0 - 0.55), (STAIR_X1, STAIR_Y0 - 0.55), lambda s: Z_LOWER, slope, "poly", out=-1,
               batter=0.0, thick=0.55, moss=0.35)
    stone_wall(G, rng, (STAIR_X1, STAIR_Y1 + 0.55), (STAIR_X0 + 0.3, STAIR_Y1 + 0.55), lambda s: Z_LOWER,
               lambda s: slope(run + 0.3 - s), "poly", out=-1, batter=0.0, thick=0.55, moss=0.35)
    for yc in (STAIR_Y0 - 0.28, STAIR_Y1 + 0.28):
        a, b = Vector((STAIR_X0 + 0.3, yc, Z_LOWER + 0.55)), Vector((STAIR_X1, yc, Z_COURT + 0.5))
        G.beam(a, b, 0.62, 0.22, "stone")
    G.build(ctx, "KY_left_stair_steps", g, uv=0.5)

    # lát đá phiến không đều sân dưới (ishidatami)
    G = Geo()
    y = -13.1
    while y < -5.2:
        hy = rng.uniform(0.42, 0.75)
        x = -4.3 + rng.uniform(0, 0.3)
        while x < 8.7:
            wx = rng.uniform(0.45, 1.0)
            cx, cy = x + wx / 2, y + hy / 2
            x += wx
            if cy > -7.0 + (cx + 4.6) * 2.5 / 14.1 - 0.3:   # sau W3
                continue
            if cx < STAIR_X0 + 0.4 and STAIR_Y0 - 0.7 < cy < STAIR_Y1 + 0.7:
                continue
            if any(math.hypot(cx - tx, cy - ty) < 0.6 for tx, ty in TORII_LEGS):
                continue
            edge = min(cy + 13.1, 8.7 - cx, cx + 4.3)
            if rng.random() < (0.35 if edge < 0.8 else 0.06):
                continue
            G.box((cx, cy, Z_LOWER + 0.03), (wx - 0.07, hy - 0.07, 0.14), rng.choice(("flag", "flag", "stone")),
                  rz=rng.uniform(-0.06, 0.06), c=0.035)
        y += hy
    # lối đá phiến chữ nhật sân trên: đầu thang → hiên bái điện → chōzuya
    path = [(-5.2, -10.3), (-5.2, -7.1), (-1.5, -6.35), (-1.5, 0.7), (8.6, 0.7)]
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        L = math.hypot(bx - ax, by - ay)
        ang = math.atan2(by - ay, bx - ax)
        k = int(L / 0.62)
        for i in range(k + 1):
            t = i / max(1, k)
            px, py = ax + (bx - ax) * t, ay + (by - ay) * t
            for side in (-0.42, 0.42):
                ox, oy = -math.sin(ang) * side, math.cos(ang) * side
                G.box((px + ox, py + oy, Z_COURT + 0.04), (0.58, 0.8, 0.12), "flag", rz=ang + rng.uniform(-0.03, 0.03), c=0.03)
    G.build(ctx, "KY_stepping_stones", g, uv=0.6)
    add_ground(ctx, court, lower, left_mound)
    return g


# ---------------- 2. sông, cầu đỏ, thuyền ----------------

def build_river(ctx, parent):
    g = group(ctx, "KY_river_grp", parent)
    rng = ctx.rng
    wg = group(ctx, "KY_natural_river_grp", g)
    G = Geo()  # MỘT khối nước: mặt trên xanh lam ngọc, mặt cắt ở mép sa bàn xanh lục ngọc trong như kính (A3)
    G.prism(RIVER_POLY, Z_BED, Z_WATER, "water_cut", top_mat="water")
    G.build(ctx, "KY_river_water", wg, uv=0.12)

    # A5: ghềnh = vệt nước trắng kéo dài theo dòng (−Y) sau mỗi đá ghềnh, không còn đĩa bọt
    def streak(G, x, y, w0, L, drift, seed):
        n = 14
        L = min(L, y + HALF - 0.05)                      # không vượt mép cắt trước
        left, right = [], []
        for i in range(n + 1):
            t = i / n
            cx = x + drift * t + 0.12 * math.sin(t * 5.0 + seed) * t
            cy = y - L * t
            w = w0 * min(1.0, t * 6.0 + 0.35) * (1.0 - t) ** 0.7 * (0.7 + 0.3 * math.sin(t * 9.0 + seed * 2.0)) + 0.01
            left.append(G.bm.verts.new((cx - w, cy, Z_WATER + 0.012)))
            right.append(G.bm.verts.new((cx + w, cy, Z_WATER + 0.012)))
        for i in range(n):
            G.face([left[i], left[i + 1], right[i + 1], right[i]], "foam")

    G = Geo()
    for i, (rx, ry, rs) in enumerate(RAPIDS):
        y0 = ry - rs * 0.55
        streak(G, rx, y0, rs * 0.55, rng.uniform(2.0, 3.2), 0.0, i)
        for side in (-1, 1):
            for k in (1, 2):
                streak(G, rx + side * rs * 0.4 * k, y0 + 0.2 * k, rs * 0.3 / k, rng.uniform(1.4, 2.6), side * rng.uniform(0.2, 0.5) * k,
                       i + side * k)
    for i, (sx, sy, L) in enumerate(((11.6, 3.2, 4.2), (12.7, -1.0, 4.8), (10.6, -2.3, 3.4), (12.2, -9.6, 3.0),
                                     (13.2, 8.5, 4.0), (11.0, -12.4, 1.5), (12.8, -12.6, 1.3))):
        streak(G, sx, sy, rng.uniform(0.06, 0.11), L, rng.uniform(-0.2, 0.2), 10 + i)     # vệt dòng chảy mảnh
    G.build(ctx, "KY_river_foam_streaks", wg, uv=0.3)

    # cầu cong đỏ (taiko-bashi) dọc X, y = −7,4
    bg = group(ctx, "KY_red_bridge_grp", g)
    L = BRIDGE_X1 - BRIDGE_X0
    zf = lambda t: Z_LOWER + (1.35 - Z_LOWER) * t + 0.95 * math.sin(math.pi * t)  # noqa: E731
    xf = lambda t: BRIDGE_X0 + L * t  # noqa: E731
    G = Geo()
    nb = 26
    for i in range(nb):
        t0, t1 = i / nb, (i + 0.86) / nb
        a, b = Vector((xf(t0), BRIDGE_Y, zf(t0))), Vector((xf(t1), BRIDGE_Y, zf(t1)))
        c = (a + b) / 2
        ang = math.atan2(b.z - a.z, b.x - a.x)
        G.box((0, 0, 0), ((b - a).length, 1.7, 0.08), "wood_brown", M=Matrix.Translation(c) @ Matrix.Rotation(-ang, 4, "Y"))
    G.build(ctx, "KY_bridge_planks", bg, uv=0.8)
    G = Geo()
    ts = [i / 40 for i in range(41)]
    for side in (-0.88, 0.88):
        G.tube([(xf(t), BRIDGE_Y + side, zf(t) - 0.14) for t in ts], 0.11, 6, "vermilion")          # dầm biên
        G.tube([(xf(t), BRIDGE_Y + side, zf(t) + 0.92) for t in ts], 0.06, 8, "vermilion")          # tay vịn trên
        G.tube([(xf(t), BRIDGE_Y + side, zf(t) + 0.45) for t in ts], 0.035, 6, "vermilion")         # tay vịn giữa
        for k in range(9):
            t = k / 8
            p = Vector((xf(t), BRIDGE_Y + side, zf(t)))
            G.box((p.x, p.y, p.z + 0.48), (0.12, 0.12, 1.0), "vermilion", c=0.015)
            if k in (0, 8):
                G.lathe(Matrix.Translation((p.x, p.y, p.z + 0.98)), [(0.09, 0.0), (0.11, 0.08), (0.07, 0.18), (0.10, 0.26),
                                                                     (0.05, 0.38), (0.0, 0.46)], 10, "bronze")
    for t in (0.3, 0.7):                                                                           # trụ cầu xuống lòng sông
        for side in (-0.65, 0.65):
            G.cyl(Matrix.Translation((xf(t), BRIDGE_Y + side, 0)), 0.11, 0.11, Z_BED, zf(t) - 0.1, 8, "wood_black")
        G.box((xf(t), BRIDGE_Y, zf(t) - 0.28), (0.18, 1.7, 0.16), "vermilion")
    G.build(ctx, "KY_bridge_frame", bg, uv=0.8)

    # thuyền đáy bằng mui gỗ, TRỐNG (dọc tường W4)
    rz = math.atan2(W4[1][0] - W4[0][0], W4[1][1] - W4[0][1])
    tg = group(ctx, "KY_wooden_boat", g, location=(BOAT_C[0], BOAT_C[1], Z_WATER - 0.12), rz=-rz)
    G = Geo()
    secs = []
    for i in range(13):
        t = i / 12
        y = -3.5 + 7.0 * t
        w = 0.8 * (1 - (2 * t - 1) ** 6) + 0.12
        lift = 0.45 * max(0.0, (abs(2 * t - 1) - 0.6) / 0.4) ** 2
        secs.append([(-w * 0.75, y, 0.0 + lift), (-w, y, 0.55 + lift * 1.2), (w, y, 0.55 + lift * 1.2), (w * 0.75, y, 0.0 + lift)])
    rings = [[G.bm.verts.new(p) for p in s] for s in secs]
    for ra, rb in zip(rings, rings[1:]):
        for k in (0, 2, 3):                                     # mạn trái, mạn phải, đáy (để hở mặt trên)
            kn = (k + 1) % 4
            G.face([ra[k], ra[kn], rb[kn], rb[k]], "wood_brown")
    G.face([rings[0][k] for k in (0, 1, 2, 3)], "wood_brown")
    G.face([rings[-1][k] for k in (3, 2, 1, 0)], "wood_brown")
    for side in (-1, 1):                                                                           # mạn thuyền (gunwale)
        G.tube([(side * (0.8 * (1 - (2 * (i / 12) - 1) ** 6) + 0.12), -3.5 + 7.0 * i / 12,
                 0.58 + 0.54 * max(0.0, (abs(2 * i / 12 - 1) - 0.6) / 0.4) ** 2) for i in range(13)], 0.05, 6, "wood_warm")
    for y in (-1.6, 0.0, 1.6):
        G.box((0, y, 0.42), (1.7, 0.22, 0.05), "wood_warm")                                       # đà ngang
    G.box((0, 0, 0.06), (1.2, 6.0, 0.04), "wood_warm")                                              # sàn
    for x in (-0.72, 0.72):                                                                         # mui (yakata) 4 cột + mái ván
        for y in (-1.3, 1.3):
            G.box((x, y, 1.05), (0.07, 0.07, 1.0), "wood_black")
    for side in (-1, 1):
        G.beam((side * 0.95, -1.55, 1.48), (0.0, -1.55, 1.78), 0.05, 0.05, "wood_black")
        for y in [-1.5 + 0.12 * k for k in range(26)]:
            G.beam((side * 0.98, y, 1.46), (0.0, y, 1.80), 0.11, 0.04, "wood_brown")
    G.box((0, 0, 1.82), (0.12, 3.15, 0.08), "wood_black")
    G.tube([(0, 3.5, 0.95), (0.2, 4.4, 0.8), (-0.4, 5.0, 0.6)], 0.025, 5, "straw")                   # dây neo
    G.build(ctx, "KY_boat_hull", tg, uv=0.8)
    G = Geo()
    G.cyl(Matrix.Translation((BOAT_C[0] - 0.6, BOAT_C[1] + 5.6, 0)), 0.05, 0.04, Z_BED, 2.2, 6, "bamboo_yellow")   # cọc neo
    G.build(ctx, "KY_boat_mooring_pole", g, uv=0.8)
    return g


# ---------------- 3. torii myōjin + shimenawa + 3 tōrō ----------------

def curved_beam(G, half, z0, h, d, sori, mat, top_mat=None, cut=0.0, n=24):
    """Dầm cong vểnh 2 đầu (kasagi/shimaki) dọc X: đáy z0 + sori·|x/half|^2,4, cao h, dày d; cut vát đầu."""
    rings = []
    for i in range(n + 1):
        x = -half + 2 * half * i / n
        lift = sori * (abs(x) / half) ** 2.4
        zb, zt = z0 + lift, z0 + h + lift
        xb = x - math.copysign(cut, x) * (1.0 if i in (0, n) else 0.0)
        rings.append([G.bm.verts.new(p) for p in ((xb, -d / 2, zb), (xb, d / 2, zb), (x, d / 2, zt), (x, -d / 2, zt))])
    for ra, rb in zip(rings, rings[1:]):
        for k in range(4):
            G.face([ra[k], ra[(k + 1) % 4], rb[(k + 1) % 4], rb[k]], top_mat if (top_mat and k == 2) else mat)
    G.face(list(reversed(rings[0])), mat)
    G.face(rings[-1], mat)


def build_torii_and_toro(ctx, parent):
    g = group(ctx, "KY_torii_grp", parent)
    (ax, ay), (bx, by) = TORII_LEGS
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    span = math.hypot(bx - ax, by - ay)
    rz = math.atan2(by - ay, bx - ax)                    # X cục bộ dọc xà; mặt trước (−Y) quay +X
    tg = group(ctx, "KY_torii", g, location=(cx, cy, Z_LOWER), rz=rz)
    hp = span / 2
    G = Geo()
    for s in (-1, 1):
        x = s * hp
        lean = -s * 0.10
        G.lathe(Matrix.Translation((x, 0, 0)), [(0.40, 0.0), (0.42, 0.10), (0.40, 0.55), (0.33, 0.62)], 18, "lacquer")    # nemaki
        G.tube([(x, 0, 0.5), (x + lean, 0, 6.3)], [0.30, 0.26], 18, "vermilion")                                     # cột
        G.lathe(Matrix.Translation((x + lean, 0, 0)), [(0.30, 6.20), (0.33, 6.25), (0.33, 6.36), (0.27, 6.40)], 18, "lacquer")  # daiwa
        G.box((x + lean * 0.8, 0, 5.18), (0.08, 0.30, 0.46), "vermilion")                                            # chêm (kusabi)
    G.box((0, 0, 5.2), (2 * hp + 1.5, 0.26, 0.42), "vermilion", c=0.02)                                              # nuki
    G.box((0, 0, 5.85), (0.30, 0.24, 0.95), "vermilion", c=0.02)                                                     # gakuzuka
    G.box((0, -0.14, 5.85), (0.62, 0.06, 0.78), "lacquer", c=0.01)                                                   # biển ngạch
    G.box((0, -0.18, 5.85), (0.48, 0.03, 0.62), "gold")
    curved_beam(G, hp + 1.05, 6.36, 0.36, 0.34, 0.18, "vermilion")                                                    # shimaki
    curved_beam(G, hp + 1.55, 6.72, 0.36, 0.42, 0.30, "vermilion", cut=0.22)                                         # kasagi
    curved_beam(G, hp + 1.62, 7.08, 0.12, 0.46, 0.30, "lacquer", cut=0.24)                                           # mũ đen
    G.build(ctx, "KY_torii_frame", tg, uv=0.6)

    # shimenawa xoắn 2 tao, võng dưới nuki, dày giữa
    G = Geo()
    n = 40
    base = []
    for i in range(n + 1):
        t = i / n
        x = -hp + 0.25 + (2 * hp - 0.5) * t
        z = 4.72 - 0.55 * math.sin(math.pi * t) ** 1.3
        base.append((Vector((x, -0.02, z)), 0.07 + 0.11 * math.sin(math.pi * t)))
    for strand in (0, 1):
        pts, rad = [], []
        for i, (p, r) in enumerate(base):
            ph = 2 * math.pi * i / 3.2 + strand * math.pi
            pts.append(p + Vector((0, math.cos(ph) * r * 0.5, math.sin(ph) * r * 0.5)))
            rad.append(r * 0.62)
        G.tube(pts, rad, 8, "straw")
    G.build(ctx, "KY_torii_shimenawa", tg, uv=1.2)
    for i, x in enumerate((-1.75, -0.7, 0.7, 1.75)):                                                                # 4 shide zíc zắc
        t = (x + hp - 0.25) / (2 * hp - 0.5)
        z = 4.72 - 0.55 * math.sin(math.pi * t) ** 1.3 - 0.12
        G = Geo()
        zig = [(0.0, 0.0), (0.09, -0.2), (-0.02, -0.22), (0.09, -0.42), (-0.02, -0.44), (0.09, -0.64), (0.0, -0.7)]
        prev = None
        for k, (dx, dz) in enumerate(zig):
            l = G.bm.verts.new((x + dx - 0.07, -0.03, z + dz))
            r = G.bm.verts.new((x + dx + 0.07, -0.03, z + dz))
            if prev:
                G.face([prev[0], prev[1], r, l], "shide")
            prev = (l, r)
        G.build(ctx, f"KY_torii_shide_{i}_0", tg, uv=1.0)
    G = Geo()                                                                                                       # 1 tua rơm giữa
    zc = 4.72 - 0.55 - 0.05
    G.lathe(Matrix.Translation((0, -0.02, zc)), [(0.0, 0.0), (0.12, -0.06), (0.13, -0.18), (0.10, -0.24)], 10, "straw", cap=False)
    for k in range(14):
        a = 2 * math.pi * k / 14
        G.tube([(0.09 * math.cos(a), -0.02 + 0.09 * math.sin(a), zc - 0.2), (0.13 * math.cos(a), -0.02 + 0.13 * math.sin(a), zc - 0.75)],
               [0.03, 0.012], 4, "straw")
    G.build(ctx, "KY_torii_tassel", tg, uv=1.0)

    # 3 đèn đá kasuga tōrō, mặt trước quay về camera hero
    for i, (x, y) in enumerate(TOROS):
        z = ground_z(ctx, x, y, Z_LOWER)
        lg = group(ctx, f"KY_toro_lantern_{i}", g, location=(x, y, z - 0.05), rz=face_camera_rz(x, y))
        G = Geo()
        hexp = lambda r, z0, z1, M=Matrix(): G.cyl(M, r, r, z0, z1, 6, "stone")  # noqa: E731
        G.lathe(Matrix(), [(0.45, 0.0), (0.45, 0.16), (0.36, 0.22), (0.24, 0.30)], 6, "stone")                      # kiso
        G.lathe(Matrix(), [(0.12, 0.28), (0.11, 0.70), (0.15, 0.74), (0.15, 0.80), (0.11, 0.84), (0.12, 1.10)], 12, "stone")  # sao
        G.lathe(Matrix(), [(0.18, 1.08), (0.36, 1.18), (0.36, 1.28)], 6, "stone")                                    # chudai
        hexp(0.27, 1.28, 1.68)                                                                                    # hibukuro
        for k in (0, 3):                                                                                            # ô lửa trước/sau
            a = math.pi / 6 + k * math.pi / 3 - math.pi / 2
            G.box((0.27 * math.cos(a), 0.27 * math.sin(a), 1.49), (0.20, 0.03, 0.22), "lacquer", rz=a + math.pi / 2)
        G.lathe(Matrix(), [(0.30, 1.68), (0.56, 1.80), (0.50, 1.88), (0.20, 2.02), (0.08, 2.06)], 6, "stone")       # kasa
        for k in range(6):                                                                                          # warabite cuộn góc
            a = 2 * math.pi * k / 6
            G.lathe(Matrix.Translation((0.55 * math.cos(a), 0.55 * math.sin(a), 1.84)), [(0.0, 0.0), (0.05, 0.03), (0.0, 0.10)], 5, "stone")
        G.lathe(Matrix(), [(0.08, 2.04), (0.10, 2.10), (0.0, 2.24)], 10, "stone")                                     # hōju
        G.build(ctx, f"KY_toro{i}_stone", lg, uv=1.2)
    return g


# ---------------- 4. bái điện, chōzuya, lầu chuông ----------------

def shoji_panel(G, x0, x1, y, z0, z1, frame="wood_black", n_v=3, n_h=6):
    """Cửa giấy shoji trong mặt phẳng y: khung + giấy + song mắt cáo (kumiko)."""
    G.box(((x0 + x1) / 2, y, (z0 + z1) / 2), (x1 - x0, 0.02, z1 - z0), "paper")
    for x in (x0 + 0.03, x1 - 0.03):
        G.box((x, y, (z0 + z1) / 2), (0.06, 0.07, z1 - z0), frame)
    for z in (z0 + 0.03, z1 - 0.03):
        G.box(((x0 + x1) / 2, y, z), (x1 - x0, 0.07, 0.06), frame)
    for k in range(1, n_v):
        G.box((x0 + (x1 - x0) * k / n_v, y, (z0 + z1) / 2), (0.022, 0.045, z1 - z0), frame)
    for k in range(1, n_h):
        G.box(((x0 + x1) / 2, y, z0 + (z1 - z0) * k / n_h), (x1 - x0, 0.045, 0.022), frame)


def build_haiden(ctx, parent):
    L, F, R = (Vector((*p, 0)) for p in (HAIDEN_L, HAIDEN_F, HAIDEN_R))
    B = L + R - F
    c = (L + F + R + B) / 4
    ux = (F - L).normalized()                         # mặt chính quay theo ux (+X thế giới)
    W, D = (R - F).length, (F - L).length            # 12,9 × 9,6
    rz = math.atan2(ux.x, -ux.y)
    hg = group(ctx, "KY_haiden", parent, location=(c.x, c.y, 0.0), rz=rz)
    hw, hd = W / 2, D / 2                             # mép sàn
    bx, by = hw - 1.3, hd - 1.3                       # thân nhà (hàng cột)
    rng = ctx.rng

    # bệ đá + sàn gỗ engawa + dầm biên
    G = Geo()
    G.prism([(-hw + 0.25, -hd + 0.25), (hw - 0.25, -hd + 0.25), (hw - 0.25, hd - 0.25), (-hw + 0.25, hd - 0.25)],
            Z_COURT - 0.3, 6.45, "stone_wall_tex", top_mat="stone")
    for (p0, p1) in (((-hw + 0.2, -hd + 0.2), (hw - 0.2, -hd + 0.2)), ((-hw + 0.2, hd - 0.2), (-hw + 0.2, -hd + 0.2)),
                     ((hw - 0.2, -hd + 0.2), (hw - 0.2, hd - 0.2)), ((hw - 0.2, hd - 0.2), (-hw + 0.2, hd - 0.2))):
        stone_wall(G, rng, p0, p1, lambda s: Z_COURT - 0.2, lambda s: 6.45, "rect", out=+1, batter=0.0, thick=0.45, moss=0.12)
    G.build(ctx, "KY_haiden_stone_podium", hg, uv=0.5)
    G = Geo()
    nboard = int(D / 0.3)
    for k in range(nboard):
        y = -hd + (k + 0.5) * D / nboard
        G.box((0, y, 6.86), (W, D / nboard - 0.018, 0.12), "wood_brown")
    G.box((0, 0, 6.6), (W - 0.3, D - 0.3, 0.42), "wood_black")
    for s in (-1, 1):
        G.box((0, s * (hd - 0.06), 6.72), (W, 0.12, 0.3), "wood_black")
        G.box((s * (hw - 0.06), 0, 6.72), (0.12, D, 0.3), "wood_black")
    G.build(ctx, "KY_haiden_veranda_floor", hg, uv=0.7)

    # chiếu tatami trong nhà (viền đen)
    G = Geo()
    tx, ty = 1.8, 0.9
    y = -by + 0.15
    row = 0
    while y + ty <= by - 0.1:
        x = -bx + 0.15 + (0.9 if row % 2 else 0.0)
        while x + tx <= bx - 0.1:
            G.box((x + tx / 2, y + ty / 2, Z_DECK + 0.03), (tx - 0.05, ty - 0.05, 0.05), "tatami")
            G.box((x + tx / 2, y + 0.03, Z_DECK + 0.035), (tx - 0.05, 0.05, 0.05), "wood_black")
            G.box((x + tx / 2, y + ty - 0.03, Z_DECK + 0.035), (tx - 0.05, 0.05, 0.05), "wood_black")
            x += tx
        y += ty
        row += 1
    G.box((0, 0, 10.75), (2 * bx, 2 * by, 0.08), "wood_brown")                                          # trần
    G.build(ctx, "KY_haiden_tatami_floor", hg, uv=0.8)

    # cột đen đai vàng, dầm, vách vôi, khung đầu cột
    xs = [-bx + 2 * bx * k / 5 for k in range(6)]
    ys = [-by + 2 * by * k / 4 for k in range(5)]
    cols = [(x, -by) for x in xs] + [(x, by) for x in xs] + [(-bx, y) for y in ys[1:-1]] + [(bx, y) for y in ys[1:-1]]
    G = Geo()
    for (x, y) in cols:
        M = Matrix.Translation((x, y, 0))
        G.cyl(M, 0.17, 0.17, Z_DECK, 11.0, 12, "wood_black")
        for z0, z1 in ((Z_DECK, Z_DECK + 0.22), (9.48, 9.62), (10.62, 10.78)):
            G.cyl(M, 0.195, 0.195, z0, z1, 12, "gold")
        G.box((x, y, 11.1), (0.5, 0.5, 0.2), "wood_black", c=0.02)                                     # đấu (masu)
        G.box((x, y, 11.32), (0.8, 0.8, 0.22), "wood_black", c=0.02)
    for (p, q) in (((-bx, -by), (bx, -by)), ((-bx, by), (bx, by)), ((-bx, -by), (-bx, by)), ((bx, -by), (bx, by))):
        for z, h in ((9.55, 0.24), (10.85, 0.26)):
            G.beam((p[0], p[1], z), (q[0], q[1], z), 0.2, h, "wood_black")
        G.beam((p[0], p[1], 7.05), (q[0], q[1], 7.05), 0.18, 0.16, "wood_black")
        # vách vôi trắng giữa 2 dầm
        d = Vector((q[0] - p[0], q[1] - p[1], 0))
        n_ = Vector((d.y, -d.x, 0)).normalized()
        mid = Vector(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 10.2))
        G.box(mid, (d.length if abs(d.x) > abs(d.y) else 0.06, 0.06 if abs(d.x) > abs(d.y) else d.length, 1.05), "plaster")
        for x_or_y in [k / 5 for k in range(1, 5)] if abs(d.x) > abs(d.y) else [k / 4 for k in range(1, 4)]:
            pt = Vector((p[0], p[1], 0)) + d * x_or_y
            G.box((pt.x, pt.y, 10.2), (0.12, 0.12, 1.05), "wood_black")
            G.box((pt.x, pt.y, 11.15), (0.4, 0.4, 0.22), "gold")                                       # đầu kèo vàng giữa cột
    # vì kèo dưới mái (taruki) 4 phía
    for k in range(int(2 * (hw + 1.5) / 0.32)):
        x = -hw - 1.5 + k * 0.32
        for s in (-1, 1):
            G.beam((x, s * (by + 0.2), 11.3), (x, s * (hd + 1.55), 11.55), 0.08, 0.1, "wood_brown")
    for k in range(int(2 * (hd + 1.5) / 0.32)):
        y = -hd - 1.5 + k * 0.32
        for s in (-1, 1):
            G.beam((s * (bx + 0.2), y, 11.3), (s * (hw + 1.55), y, 11.55), 0.08, 0.1, "wood_brown")
    G.build(ctx, "KY_haiden_frame", hg, uv=0.8)

    # cửa shoji: mặt chính (−Y cục bộ) mở 3 gian giữa, mặt hồi trái (−X cục bộ, hướng −Y thế giới) mở 2 gian giữa
    G = Geo()
    def bay(x0, x1, y, open_):
        if not open_:
            m = (x0 + x1) / 2
            shoji_panel(G, x0 + 0.18, m + 0.02, y, Z_DECK + 0.1, 9.42)
            shoji_panel(G, m - 0.02, x1 - 0.18, y + 0.05, Z_DECK + 0.1, 9.42)
    for k in range(5):
        bay(xs[k], xs[k + 1], -by, k in (0, 4))
        bay(xs[k], xs[k + 1], by, False)
    G.build(ctx, "KY_haiden_shoji_long", hg, uv=0.8)
    G = Geo()
    for k in range(4):
        bay(ys[k], ys[k + 1], 0.0, k in (0, 3))
    G.build(ctx, "KY_haiden_shoji_left", hg, uv=0.8, location=(-bx, 0, 0), rz=-math.pi / 2)
    G = Geo()
    for k in range(4):
        bay(ys[k], ys[k + 1], 0.0, False)
    G.build(ctx, "KY_haiden_shoji_right", hg, uv=0.8, location=(bx, 0, 0), rz=math.pi / 2)

    # lan can engawa (chừa lối bậc giữa mặt chính)
    G = Geo()
    rail = [((-hw + 0.12, -hd + 0.12), (-1.7, -hd + 0.12)), ((1.7, -hd + 0.12), (hw - 0.12, -hd + 0.12)),
            ((hw - 0.12, -hd + 0.12), (hw - 0.12, hd - 0.12)), ((hw - 0.12, hd - 0.12), (-hw + 0.12, hd - 0.12)),
            ((-hw + 0.12, hd - 0.12), (-hw + 0.12, -hd + 0.12))]
    for (p, q) in rail:
        d = Vector((q[0] - p[0], q[1] - p[1], 0))
        k = max(1, int(d.length / 1.0))
        for i in range(k + 1):
            pt = Vector((p[0], p[1], 0)) + d * (i / k)
            G.box((pt.x, pt.y, Z_DECK + 0.45), (0.1, 0.1, 0.9), "wood_black")
        for z, w in ((Z_DECK + 0.86, 0.1), (Z_DECK + 0.45, 0.06)):
            G.beam((p[0], p[1], z), (q[0], q[1], z), w, w, "wood_black")
        for pt in (p, q):
            G.lathe(Matrix.Translation((pt[0], pt[1], Z_DECK + 0.9)), [(0.07, 0), (0.09, 0.06), (0.05, 0.14), (0.0, 0.2)], 8, "gold")
    # bậc gỗ trước + 2 cột hiên karahafu + dầm cong (koryo) viền vàng
    nst = 6
    for i in range(nst):
        z = Z_DECK - (Z_DECK - Z_COURT) * (i + 1) / (nst + 0.0)
        y = -hd - 0.35 * (i + 0.5)
        G.box((0, y, z + 0.08), (3.2, 0.38, 0.12), "wood_brown")
    for s in (-1, 1):
        G.beam((s * 1.62, -hd, Z_DECK), (s * 1.62, -hd - 2.1, Z_COURT), 0.12, 0.35, "wood_black")
        M = Matrix.Translation((s * 1.75, -6.75, 0))
        G.cyl(M, 0.16, 0.16, Z_COURT, 10.25, 12, "wood_black")
        for z0, z1 in ((Z_COURT, Z_COURT + 0.2), (9.4, 9.55), (10.1, 10.25)):
            G.cyl(M, 0.18, 0.18, z0, z1, 12, "gold")
        G.box((s * 1.75, -6.75, 5.1), (0.5, 0.5, 0.2), "stone", c=0.03)
        G.beam((s * 1.75, -6.75, 9.9), (s * 1.75, -by, 9.9), 0.16, 0.22, "wood_black")
    G.tube([(x, -6.75, 9.95 + 0.25 * math.cos(math.pi * x / 4.4)) for x in [-2.0 + 4.0 * k / 12 for k in range(13)]], 0.13, 8, "wood_black")
    G.tube([(x, -6.86, 9.95 + 0.25 * math.cos(math.pi * x / 4.4) - 0.1) for x in [-2.0 + 4.0 * k / 12 for k in range(13)]], 0.035, 6, "gold")
    G.build(ctx, "KY_haiden_rails_steps", hg, uv=0.8)

    # mái chính irimoya + chidori-hafu + karahafu (module dùng chung _jp_roof_kit)
    rm = [ctx.mats["roof_tile"], ctx.mats["roof_trim"], ctx.mats["gold"]]
    roof = rk.build_irimoya_roof("KY_haiden_roof", width=W, depth=D, eave_z=Z_EAVE, ridge_z=Z_RIDGE, overhang=1.7,
                                 gable_frac=0.60, tile_pitch=0.40, onigawara_h=1.15, mats=rm, scene=ctx.scene)
    roof.parent = hg
    chid = rk.build_irimoya_roof("KY_haiden_chidori", width=6.4, depth=4.6, eave_z=13.6, ridge_z=17.2, overhang=0.4,
                                 gable_frac=0.95, break_frac=0.25, tile_pitch=0.40, onigawara_h=0.8, mats=rm,
                                 gables=(1,), scene=ctx.scene)
    chid.location = (0.0, -(hd - 0.2), 0.0)
    chid.rotation_euler = (0, 0, -math.pi / 2)
    chid.parent = hg
    kara = rk.build_karahafu("KY_haiden_karahafu", width=4.4, depth=3.4, eave_z=10.15, crest_z=12.35, overhang=0.35,
                             tile_pitch=0.24, mats=rm, scene=ctx.scene)
    kara.location = (0.0, -5.45, 0.0)
    kara.parent = hg
    for ob in (roof, chid, kara):
        uv_box(ob.data, 0.6)
    return hg


def build_chozuya(ctx, parent):
    cg = group(ctx, "KY_chozuya_grp", parent, location=(CHOZUYA_C[0], CHOZUYA_C[1], Z_COURT), rz=0.0)
    G = Geo()
    G.box((0, 0, 0.08), (3.0, 2.4, 0.16), "flag", c=0.03)
    for x in (-1.25, 1.25):
        for y in (-0.95, 0.95):
            G.cyl(Matrix.Translation((x, y, 0)), 0.09, 0.085, 0.16, 2.95, 8, "bamboo_yellow")
            for z in (0.7, 1.3, 1.9, 2.5):
                G.cyl(Matrix.Translation((x, y, 0)), 0.1, 0.1, z, z + 0.05, 8, "bamboo_yellow")
    for y in (-0.95, 0.95):
        G.tube([(-1.45, y, 2.85), (1.45, y, 2.85)], 0.07, 8, "bamboo_yellow")
    for x in (-1.25, 1.25):
        G.tube([(x, -1.1, 2.85), (x, 1.1, 2.85)], 0.06, 8, "bamboo_yellow")
    # mái tre 2 dốc: cây tre xếp sát chạy xuôi dốc
    for s in (-1, 1):
        k = 0
        x = -1.7
        while x <= 1.7:
            G.tube([(x, s * 1.5, 2.72), (x, 0.0, 3.55)], 0.046, 6, "bamboo_yellow", cap=True)
            x += 0.094
            k += 1
        G.tube([(-1.75, s * 1.3, 2.83), (1.75, s * 1.3, 2.83)], 0.045, 6, "bamboo_green")
    G.tube([(-1.8, 0, 3.6), (1.8, 0, 3.6)], 0.09, 10, "bamboo_yellow")
    # rào tre thấp 3 phía
    for (p, q) in (((-1.3, 1.05), (1.3, 1.05)), ((-1.3, -1.05), (-1.3, 1.05)), ((1.3, -1.05), (1.3, 1.05))):
        d = Vector((q[0] - p[0], q[1] - p[1], 0))
        k = int(d.length / 0.075)
        for i in range(k + 1):
            pt = Vector((p[0], p[1], 0)) + d * (i / k)
            G.cyl(Matrix.Translation((pt.x, pt.y, 0)), 0.026, 0.026, 0.16, 1.0 + 0.04 * ((i % 3) - 1), 5, "bamboo_yellow")
        for z in (0.45, 0.85):
            G.tube([(p[0], p[1], z), (q[0], q[1], z)], 0.03, 6, "bamboo_green")
    G.build(ctx, "KY_chozuya_frame", cg, uv=1.2)
    G = Geo()
    G.box((0, 0, 0.3), (1.0, 0.5, 0.3), "stone", c=0.04)
    G.chamfer_box(Matrix.Translation((0, 0, 0.75)), 0.75, 0.38, 0.26, 0.05, "stone")
    G.box((0, 0, 1.0), (1.3, 0.56, 0.02), "water")
    G.tube([(0.0, 0.9, 1.15), (0.0, 0.5, 1.12), (0.0, 0.2, 1.05)], 0.04, 6, "bamboo_green")      # máng tre (kakehi)
    G.build(ctx, "KY_chozuya_basin", cg, uv=1.0)
    return cg


def build_belfry(ctx, parent):
    bg = group(ctx, "KY_belfry_grp", parent, location=(BELFRY_C[0], BELFRY_C[1], Z_COURT), rz=0.0)
    G = Geo()
    G.box((0, 0, 0.15), (3.1, 3.1, 0.3), "stone", c=0.04)
    # hakama: váy gỗ loe, ván dọc
    lo, hi, z0, z1 = 1.38, 1.08, 0.3, 1.95
    for k in range(4):
        a = k * math.pi / 2
        Rm = Matrix.Rotation(a, 4, "Z")
        n = 14
        for i in range(n):
            t0, t1 = i / n, (i + 0.94) / n
            p = [(-lo + 2 * lo * t0, -lo, z0), (-lo + 2 * lo * t1, -lo, z0), (-hi + 2 * hi * t1, -hi, z1), (-hi + 2 * hi * t0, -hi, z1)]
            vs = [G.bm.verts.new(Rm @ Vector(q)) for q in p]
            G.face(vs, "wood_brown")
        for z, r in ((z0 + 0.05, lo - 0.02), (z1 - 0.05, hi + 0.01)):
            G.beam(Rm @ Vector((-r, -r, z)), Rm @ Vector((r, -r, z)), 0.1, 0.1, "wood_black")
    G.box((0, 0, z1 + 0.05), (2.5, 2.5, 0.1), "wood_brown")
    for x in (-0.95, 0.95):
        for y in (-0.95, 0.95):
            G.cyl(Matrix.Translation((x, y, 0)), 0.11, 0.11, z1, 3.55, 10, "wood_black")
    for (p, q) in (((-1.2, -1.2), (1.2, -1.2)), ((1.2, -1.2), (1.2, 1.2)), ((1.2, 1.2), (-1.2, 1.2)), ((-1.2, 1.2), (-1.2, -1.2))):
        G.beam((p[0], p[1], z1 + 0.55), (q[0], q[1], z1 + 0.55), 0.07, 0.07, "wood_black")
        G.beam((p[0], p[1], 3.45), (q[0], q[1], 3.45), 0.16, 0.18, "wood_black")
    G.beam((-1.0, 0, 3.3), (1.0, 0, 3.3), 0.14, 0.14, "wood_black")
    G.build(ctx, "KY_belfry_frame", bg, uv=0.9)
    G = Geo()
    G.lathe(Matrix.Translation((0, 0, 2.15)), [(0.0, 0.95), (0.18, 0.95), (0.32, 0.88), (0.38, 0.6), (0.42, 0.2), (0.48, 0.02),
                                               (0.44, 0.0)], 16, "bronze")
    G.tube([(0, -0.08, 3.12), (0, 0, 3.3), (0, 0.08, 3.12)], 0.04, 6, "bronze")
    G.build(ctx, "KY_belfry_bell", bg, uv=1.0, smooth=True)
    rm = [ctx.mats["roof_tile"], ctx.mats["roof_trim"], ctx.mats["gold"]]
    roof = rk.build_irimoya_roof("KY_belfry_roof", width=2.3, depth=2.3, eave_z=Z_COURT + 3.55, ridge_z=Z_COURT + 4.8,
                                 overhang=0.75, gable_frac=0.55, tile_pitch=0.26, fascia_h=0.22, onigawara_h=0.42,
                                 mats=rm, scene=ctx.scene)
    roof.location = (0, 0, -Z_COURT)
    roof.parent = bg
    uv_box(roof.data, 0.7)
    return bg


def build_shrine(ctx, parent):
    g = group(ctx, "KY_shrine_buildings_grp", parent)
    build_haiden(ctx, g)
    build_chozuya(ctx, g)
    build_belfry(ctx, g)
    return g


# ---------------- 5. đồi, thềm + tháp 5 tầng, phong, trúc, đá rêu ----------------

def tint_material(m, rgb):
    """Nhân màu nền texture (glTF xuất thành baseColorFactor)."""
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or not bsdf.inputs["Base Color"].is_linked:
        return
    src = bsdf.inputs["Base Color"].links[0].from_socket
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(src, mix.inputs["A"])
    mix.inputs["B"].default_value = (*rgb, 1.0)
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])


def crimson_leaves(img):
    """A8: chỉ đẩy điểm ảnh cam/đỏ bão hoà sáng (lá phong) sang đỏ thẫm; thân nâu tối, đá xám, rêu xanh giữ nguyên."""
    import numpy as np
    px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)
    r, g, b = px[:, 0], px[:, 1], px[:, 2]
    mx, mn = px[:, :3].max(1), px[:, :3].min(1)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    f = np.clip((sat - 0.3) / 0.3, 0, 1) * np.clip((mx - 0.3) / 0.2, 0, 1) * ((r >= g) & (g >= b * 0.8))
    px[:, 1] = g * (1.0 - 0.55 * f)
    px[:, 2] = b * (1.0 - 0.45 * f)
    img.pixels[:] = px.ravel()
    img.pack()


def import_sculpt(ctx, file_stem, name, parent, loc, rz, target_tris, height=None, size=None, mat_name=None, tint=None,
                  drop=None, tilt_x_deg=0.0, bake_rot=False, recolor=None):
    """Nhập .glb TRELLIS, gộp, giảm lưới tới target_tris, đặt gốc ở tâm đáy, mặt trước −Y → rz.
    `height`: co đều theo chiều cao; `size` (rộng X, sâu Y, cao Z cục bộ): co từng trục (đồi phải nằm gọn mép sa bàn).
    `drop(co)`: bỏ đỉnh thừa (toạ độ gốc của file); `tilt_x_deg`: xoay bù khung camera của Pixal3D (nhìn xuống ~20°).
    `bake_rot`: `name` là nhóm mang hướng rz, lưới con `<name>_mesh` nướng sẵn phép xoay (hộp bao glTF sát hình thật)."""
    path = SCULPT_DIR / f"{file_stem}.glb"
    if not path.is_file():
        if not ctx.allow_missing_sculpts:
            raise FileNotFoundError(f"Thiếu chi tiết nặn TRELLIS: {path}")
        G = Geo()
        G.lathe(Matrix(), [(0.5, 0.0), (0.4, 0.6), (0.0, 1.0)], 8, "moss")
        ob = G.build(ctx, name, parent)
        ob.scale = size if size else (height, height, height)
        ob.location, ob.rotation_euler = loc, (0, 0, rz)
        return ob
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    for o in meshes:
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix()
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    if drop is not None:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if drop(v.co)], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
    if tilt_x_deg:
        ob.data.transform(Matrix.Rotation(math.radians(tilt_x_deg), 4, "X"))
    ob.data.calc_loop_triangles()
    n = len(ob.data.loop_triangles)
    if n > target_tris:
        mod = ob.modifiers.new("dec", "DECIMATE")
        mod.ratio = target_tris / n
        bpy.ops.object.modifier_apply(modifier=mod.name)
    vs = [v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    d = hi - lo
    sc = (size[0] / d.x, size[1] / d.y, size[2] / d.z) if size else (height / d.z,) * 3
    ob.data.transform(Matrix.Diagonal((*sc, 1.0)) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    for p in ob.data.polygons:
        p.use_smooth = True
    for i, m in enumerate(ob.data.materials):
        if m is not None:
            m.name = f"{mat_name or name}_baked_{i}"
            if tint:
                tint_material(m, tint)
            if recolor:
                for nd in m.node_tree.nodes:
                    if nd.type == "TEX_IMAGE" and nd.image is not None and nd.image.colorspace_settings.name == "sRGB":
                        recolor(nd.image)
    ob.rotation_mode = "XYZ"
    if bake_rot:
        grp = group(ctx, name, parent, location=loc, rz=rz)
        ob.data.transform(Matrix.Rotation(rz, 4, "Z"))
        ob.name = ob.data.name = f"{name}_mesh"
        ob.rotation_euler = (0, 0, -rz)
        ob.parent = grp
        return grp
    ob.name = ob.data.name = name
    ob.location = loc
    ob.rotation_euler = (0, 0, rz)
    ob.parent = parent
    return ob


def bamboo_grove(ctx, name, parent, spots, h_range, rng, top_max=25.5):
    """Khóm trúc: thân có đốt, ngả nhẹ, cụm lá thẻ dày từ 30% thân trở lên (A9). spots: [(x, y)], gốc trên mặt đất (raycast).
    top_max: chặn ngọn (trúc trên đồi cao không vượt chóp tháp)."""
    G = Geo()
    for (x, y) in spots:
        z0 = ground_z(ctx, x, y) - 0.1
        h = min(rng.uniform(*h_range), top_max - z0)
        lean = Vector((rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), 1.0)).normalized()
        bend = Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), 0))
        r = rng.uniform(0.055, 0.085)
        pts = [Vector((x, y, z0)) + lean * (h * t) + bend * (t * t) for t in [k / 10 for k in range(11)]]
        G.tube(pts, [r * (1 - 0.4 * k / 10) for k in range(11)], 6, "bamboo_green")
        for k in range(2, 10):
            p = pts[k]
            G.cyl(Matrix.Translation(p), r * 1.18, r * 1.18, -0.02, 0.02, 6, "bamboo_green")
        for k in range(3, 11):
            p = pts[k]
            for _ in range(4):
                a = rng.uniform(0, 2 * math.pi)
                d = Vector((math.cos(a), math.sin(a), 0.3))
                tip = p + d * rng.uniform(0.5, 1.3)
                for j in range(rng.randint(14, 20)):
                    b = a + rng.uniform(-1.5, 1.5)
                    ld = Vector((math.cos(b), math.sin(b), rng.uniform(-0.9, -0.2))).normalized()
                    side = ld.cross(Vector((0, 0, 1))).normalized() * 0.06
                    q0 = tip.lerp(p, rng.uniform(0.0, 0.6)) + Vector((0, 0, rng.uniform(-0.25, 0.25)))
                    q1 = q0 + ld * rng.uniform(0.4, 0.65)
                    vs = [G.bm.verts.new(v) for v in (q0 + side, q1, q0 - side)]
                    G.face(vs, "bamboo_leaf")
                G.beam(p, tip, 0.015, 0.015, "bamboo_green")
    return G.build(ctx, name, parent, uv=1.5)


def build_pagoda(ctx, parent):
    """Tháp 5 tầng trên gò đồi sau (A2): chỉ bệ móng đá sát chân. A10: tường vôi trắng cao hơn, mái mỏng vươn nhẹ, lan can mảnh."""
    pg = group(ctx, "KY_pagoda", parent, location=(PAGODA_C[0], PAGODA_C[1], Z_PAGODA), rz=math.pi / 2)
    rm = [ctx.mats["roof_tile"], ctx.mats["roof_trim"], ctx.mats["roof_trim"]]          # concept: mái tháp không viền vàng
    step, wall_h = 1.7, 1.05
    G = Geo()
    G.box((0, 0, -0.2), (3.4, 3.4, 1.0), "stone", c=0.06)                                         # bệ móng chìm 0,7 m vào gò
    G.box((0, 0, 0.33), (3.05, 3.05, 0.08), "stone", c=0.02)
    for i in range(5):
        hw = (2.84 - 0.27 * i) / 2
        z = 0.3 + step * i
        zb = z if i == 0 else z - 0.25                                                             # chân tường chìm dưới mái tầng dưới
        G.box((0, 0, (zb + z + wall_h) / 2), (2 * hw, 2 * hw, z + wall_h - zb), "plaster")
        for sx in (-1, 1):
            for sy in (-1, 1):
                G.box((sx * hw, sy * hw, z + wall_h / 2), (0.13, 0.13, wall_h + 0.02), "wood_black")
        for zz in (z + 0.04, z + wall_h - 0.04):
            for s in (-1, 1):
                G.box((0, s * hw, zz), (2 * hw + 0.08, 0.1, 0.08), "wood_black")
                G.box((s * hw, 0, zz), (0.1, 2 * hw + 0.08, 0.08), "wood_black")
        for k in range(4):                                                                         # cửa giữa + 2 cửa sổ mắt cáo mỗi mặt
            Rm = Matrix.Rotation(k * math.pi / 2, 4, "Z")
            G.box((0, 0, 0), (0.5, 0.05, 0.66), "wood_brown", M=Rm @ Matrix.Translation((0, -hw - 0.01, z + 0.48)))
            for sx in (-1, 1):
                G.box((0, 0, 0), (0.05, 0.05, 0.7), "wood_black", M=Rm @ Matrix.Translation((sx * hw * 0.3, -hw - 0.02, z + 0.5)))
                for j in range(3):
                    G.box((0, 0, 0), (0.022, 0.04, 0.34), "wood_black",
                          M=Rm @ Matrix.Translation((sx * hw * 0.64 + (j - 1) * 0.09, -hw - 0.02, z + 0.56)))
        G.box((0, 0, z + wall_h + 0.06), (2 * hw + 0.34, 2 * hw + 0.34, 0.12), "wood_black", c=0.02)   # dải đấu củng mỏng
        if i >= 1:                                                                                  # ban công + lan can mảnh
            bw = hw + 0.32
            G.box((0, 0, z + 0.02), (2 * bw, 2 * bw, 0.07), "wood_brown")
            for (p, q) in (((-bw, -bw), (bw, -bw)), ((bw, -bw), (bw, bw)), ((bw, bw), (-bw, bw)), ((-bw, bw), (-bw, -bw))):
                G.beam((p[0], p[1], z + 0.36), (q[0], q[1], z + 0.36), 0.045, 0.045, "wood_black")
                for t in (0.0, 0.2, 0.4, 0.6, 0.8):
                    G.box((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + 0.2), (0.04, 0.04, 0.34), "wood_black")
        eave = z + wall_h + 0.15
        roof = rk.build_hogyo_roof(f"KY_pagoda_roof_{i}", width=2 * hw + 0.3, eave_z=eave, apex_z=eave + 0.7,
                                   overhang=0.72 - 0.03 * i, tile_pitch=0.34, fascia_h=0.14, mats=rm, scene=ctx.scene)
        roof.parent = pg
        uv_box(roof.data, 0.8)
    G.build(ctx, "KY_pagoda_body", pg, uv=0.9)
    # sorin: roban, fukubachi, ukebana, 9 vòng, suien, ryusha, hōju
    G = Geo()
    zt = 0.3 + step * 4 + wall_h + 0.15 + 0.45
    G.box((0, 0, zt + 0.15), (0.75, 0.75, 0.3), "bronze", c=0.03)
    G.lathe(Matrix.Translation((0, 0, zt + 0.3)), [(0.32, 0.0), (0.36, 0.12), (0.30, 0.26), (0.12, 0.32)], 14, "bronze")
    G.lathe(Matrix.Translation((0, 0, zt + 0.6)), [(0.12, 0.0), (0.32, 0.12), (0.30, 0.2)], 14, "bronze")
    G.cyl(Matrix(), 0.06, 0.05, zt + 0.6, zt + 3.4, 8, "bronze")
    for k in range(9):
        r = 0.32 - 0.012 * k
        G.lathe(Matrix.Translation((0, 0, zt + 0.95 + 0.2 * k)), [(0.05, 0.0), (r, 0.03), (r, 0.08), (0.05, 0.11)], 14, "bronze")
    for k in range(4):
        Rm = Matrix.Rotation(k * math.pi / 2, 4, "Z")
        vs = [G.bm.verts.new(Rm @ Vector(p)) for p in ((0.05, 0, zt + 2.85), (0.32, 0, zt + 2.95), (0.24, 0, zt + 3.2), (0.05, 0, zt + 3.15))]
        G.face(vs, "bronze")
    G.lathe(Matrix.Translation((0, 0, zt + 3.25)), [(0.0, 0.0), (0.1, 0.06), (0.0, 0.18), (0.07, 0.22), (0.0, 0.42)], 12, "gold")
    G.build(ctx, "KY_pagoda_sorin", pg, uv=1.0, smooth=True)
    return pg


# ---------------- đồi sau v2: gò kín dựng bằng code (phản hồi A1, Ruling R10) ----------------

def _ss(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3.0 - 2.0 * t)


def hill_h(x, y):
    """Độ cao đồi sau trên mặt sân trên (m). Đỉnh tròn sau-trái + vai + gò phẳng đỡ tháp dốc xuống phía đông.
    Mép nam y = HILL_Y0 (sau hộp bao mái bái điện), chừa lầu chuông."""
    def dome(cx, cy, h, rx, ry):
        d2 = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
        return h * (1.0 - d2) ** 2 if d2 < 1.0 else 0.0
    cheb = max(abs(x - PAGODA_C[0]), abs(y - PAGODA_C[1]))
    h_p = Z_PAGODA - Z_COURT
    flat = 1.0 if cheb <= 1.9 else 0.0
    mound = h_p if flat else h_p * _ss(1.0 - (cheb - 1.9) / (5.6 if x > PAGODA_C[0] else 3.0))
    h = max(dome(-12.9, 11.2, 15.6, 5.8, 4.8), dome(-9.6, 12.6, 11.0, 3.8, 3.2), mound)
    h += (1.0 - flat) * 0.35 * nz(x * 0.8, y * 0.8, 3.0) * min(1.0, h / 2.0)
    h *= _ss((y - HILL_Y0) / 0.7)
    bd = max(abs(x - BELFRY_C[0]), abs(y - BELFRY_C[1])) - 1.65
    return max(0.0, min(h, max(0.0, bd) * 4.5))


def build_rear_hill(ctx, parent):
    """Gò kín: lưới cao độ + váy 4 phía xuống z 0 + đáy phẳng (manifold). Mặt cắt ở mép sau sa bàn chia vỉa
    đất sét → đất đen → mép rêu, nối liền lớp đất cắt; mặt dốc đứng phủ đá rêu."""
    x0, x1, y0, y1, nx, ny = -HALF - 0.02, 1.0, HILL_Y0, HALF + 0.02, 60, 30
    G = Geo()
    zf = lambda x, y: Z_COURT - 0.06 + hill_h(x, y)  # noqa: E731
    g = [[G.bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, zf(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)))
          for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            q = [g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]]
            n = (q[2].co - q[0].co).cross(q[3].co - q[1].co).normalized()
            G.face(q, "cliff" if abs(n.z) < 0.5 else "moss")
    border = [g[0][i] for i in range(nx + 1)] + [g[j][nx] for j in range(1, ny + 1)] + \
             [g[ny][i] for i in range(nx - 1, -1, -1)] + [g[j][0] for j in range(ny - 1, 0, -1)]
    cols = []
    for v in border:
        zt = v.co.z
        cols.append([G.bm.verts.new((v.co.x, v.co.y, z)) for z in (Z_EARTH, zt - 1.2, zt - 0.3)] + [v])
    bands = ("soil_clay", "soil_top", "moss")
    for k in range(len(cols)):
        a, b = cols[k], cols[(k + 1) % len(cols)]
        for lv in range(3):
            G.face([a[lv], b[lv], b[lv + 1], a[lv + 1]], bands[lv])
    G.face([c[0] for c in reversed(cols)], "soil_clay")
    assert all(e.is_manifold for e in G.bm.edges), "đồi sau phải là khối kín"
    ob = G.build(ctx, "KY_rear_hill", parent, uv=0.4, smooth=True)
    for p in ob.data.polygons[nx * ny:]:                                   # váy mặt cắt giữ cạnh sắc
        p.use_smooth = False
    return ob


def build_hill_pagoda_flora(ctx, parent):
    g = group(ctx, "KY_nature_pagoda_grp", parent)
    rng = ctx.rng
    hg = group(ctx, "KY_rear_hill_grp", g)
    hill = build_rear_hill(ctx, hg)
    add_ground(ctx, hill)

    # đá TRELLIS kín (cụm đá rêu) — 2 biến thể màu tối, dùng cho mỏm đồi + đá tảng (A1, A6). Hộp đơn vị, co từng trục khi rải.
    src_a = import_sculpt(ctx, "e3v3_rock_cluster", "KY_rock_src_a", g, loc=(0, 0, -50), rz=0.0, target_tris=3_000,
                          size=(1.0, 1.0, 1.0), mat_name="KY_rock_moss_dark", tint=(0.30, 0.32, 0.27))
    src_b = import_sculpt(ctx, "e3v3_rock_cluster", "KY_rock_src_b", g, loc=(0, 0, -50), rz=0.0, target_tris=2_400,
                          size=(1.0, 1.0, 1.0), mat_name="KY_rock_grey_moss", tint=(0.36, 0.35, 0.31))

    def place(src, name, parent_, loc, size, rz=0.0, tilt=(0.0, 0.0)):
        o = src.copy()
        o.name = name
        o.rotation_mode = "XYZ"
        o.location = loc
        o.rotation_euler = (tilt[0], tilt[1], rz)
        o.scale = size
        o.parent = parent_
        ctx.scene.collection.objects.link(o)
        return o

    # mỏm đồi: đỉnh tròn + 3 mỏm đá che sườn nam dốc đứng (sau mái bái điện, hộp bao y ≥ 9,4)
    sz = Z_COURT + hill_h(-12.2, 11.4)
    place(src_b, "KY_moss_hill_peak_0", hg, (-12.2, 11.4, sz - 1.7), (3.6, 3.0, 3.4))
    place(src_b, "KY_moss_hill_peak_1", hg, (-10.4, 10.15, Z_COURT - 0.3), (3.2, 1.5, 6.0), rz=math.pi)
    place(src_a, "KY_moss_hill_peak_2", hg, (-5.0, 10.3, Z_COURT - 0.3), (2.0, 1.6, 5.4))
    place(src_b, "KY_moss_hill_peak_3", hg, (-13.0, 10.0, Z_COURT - 0.3), (2.0, 1.2, 8.0), rz=math.pi)

    build_pagoda(ctx, g)
    # lối đá nhỏ lẫn trong dốc: từ chân tháp xuống sân trên phía đông (A2)
    G = Geo()
    path = [(-5.35, 12.9), (-4.2, 13.1), (-2.9, 12.75), (-1.6, 13.05), (-0.3, 12.8), (0.9, 12.95)]
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        L = math.hypot(bx - ax, by - ay)
        for k in range(max(1, int(L / 0.42))):
            t = k / max(1, int(L / 0.42))
            px, py = ax + (bx - ax) * t + rng.uniform(-0.08, 0.08), ay + (by - ay) * t + rng.uniform(-0.08, 0.08)
            zs = Z_COURT - 0.06 + hill_h(px, py)
            G.box((px, py, zs - 0.09), (rng.uniform(0.5, 0.7), rng.uniform(0.38, 0.52), 0.32), rng.choice(("flag", "stone")),
                  rz=rng.uniform(-0.5, 0.5), c=0.05)
    G.build(ctx, "KY_pagoda_path_stones", hg, uv=0.6)

    # cây phong trên mỏm đá (Pixal3D), gốc (5,5; 10,1); A8: đỏ thẫm hơn + nhánh rủ trái che bớt lầu chuông
    import_sculpt(ctx, "e3v3_maple", "KY_maple_on_rock", g, loc=(MAPLE_ROOT[0], MAPLE_ROOT[1], Z_COURT - 0.25),
                  rz=face_camera_rz(*MAPLE_ROOT), target_tris=85_000, size=(12.9, 8.0, 12.0), tilt_x_deg=-22.0, bake_rot=True, recolor=crimson_leaves,
                  drop=lambda c: c.y > 0.1 and c.z < -0.4 + 0.5 * c.y + 0.1)   # mảng sân phía sau gốc trong ảnh cắt
    G = Geo()
    branch = [(4.9, 10.0, 10.6), (3.7, 9.6, 11.3), (2.3, 9.3, 11.4), (1.0, 9.1, 10.9), (-0.1, 8.95, 10.2)]
    G.tube(branch, [0.2, 0.15, 0.11, 0.08, 0.05], 7, "bark")
    G.tube([(2.9, 9.4, 11.4), (2.5, 9.0, 10.6), (2.2, 8.9, 9.8)], [0.07, 0.05, 0.03], 5, "bark")
    G.tube([(1.4, 9.2, 11.1), (1.2, 8.8, 10.2), (1.4, 8.7, 9.5)], [0.05, 0.04, 0.025], 5, "bark")
    # cụm lá rủ (tâm chiếu ngược từ concept trên mặt y ≈ 9: (660,350) (700,390) (740,420) (760,370))
    for (cx, cy, cz, r) in ((3.4, 9.3, 10.5, 1.25), (2.1, 9.1, 10.1, 1.3), (0.7, 9.0, 10.3, 1.05), (0.1, 8.9, 10.6, 0.75),
                            (2.7, 9.4, 11.5, 1.1), (2.3, 8.9, 9.4, 0.7), (1.3, 8.8, 9.3, 0.6)):
        for _ in range(int(240 * r)):
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            c = Vector((cx, cy, cz)) + Vector((d.x * r, d.y * r * 0.8, d.z * r * 0.55)) * rng.random() ** 0.35
            a, b = rng.uniform(0, 2 * math.pi), rng.uniform(-0.6, 0.6)
            u = Vector((math.cos(a), math.sin(a), b)).normalized() * 0.17
            w = u.cross(Vector((0, 0, 1))).normalized() * 0.13
            vs = [G.bm.verts.new(v) for v in (c - u, c + w, c + u * 1.1, c - w)]
            G.face(vs, "maple_leaf")
    G.build(ctx, "KY_maple_droop_branch", g, uv=2.0)

    # 3 khóm trúc (A9: dày lá, thêm cây); khóm giữa mọc trên đồi sau
    def spots(cx, cy, rx, ry, n_):
        out = []
        while len(out) < n_:
            x, y = cx + rng.uniform(-rx, rx), cy + rng.uniform(-ry, ry)
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1 and abs(x) < 12.9 and abs(y) < 12.9:
                out.append((x, y))
        return out
    bamboo_grove(ctx, "KY_bamboo_grove_left", g, spots(-12.0, -10.6, 1.9, 3.0, 26), (8.0, 10.5), rng)
    bamboo_grove(ctx, "KY_bamboo_grove_hill_mid", g, spots(-10.4, 12.9, 1.3, 0.7, 12), (4.5, 6.5), rng)
    bamboo_grove(ctx, "KY_bamboo_grove_hill_right", g, spots(4.6, 12.6, 1.8, 0.4, 16), (9.0, 11.5), rng)

    # A6: đá tảng rêu tối, ít hơn, đa dạng (2 biến thể, co/nghiêng khác nhau); bỏ đá ngoài sông; giữ đá ghềnh sát chân cầu
    land = [(-2.5, -13.2, 0.75), (3.6, -13.35, 0.6), (8.4, -13.2, 0.8), (-9.0, -6.9, 0.7), (7.9, -6.0, 0.6)]
    wall_foot = [(10.5, -3.4, 0.75), (11.0, 9.8, 0.85)]
    rg = group(ctx, "KY_moss_boulders", g)
    for i, (x, y, s) in enumerate(land + wall_foot + [tuple(r) for r in RAPIDS]):
        sx, sy, sz_ = s * rng.uniform(1.1, 1.7), s * rng.uniform(0.9, 1.4), s * rng.uniform(0.7, 1.1)
        if (x, y, s) in RAPIDS:
            z = Z_WATER - 0.3 * sz_
        elif (x, y, s) in wall_foot:
            z = Z_BED + 0.6
        else:
            z = ground_z(ctx, x, y, Z_WATER) - 0.15 * sz_
        place(src_a if i % 2 == 0 else src_b, f"KY_moss_boulder_{i}", rg, (x, y, z), (sx, sy, sz_), rz=rng.uniform(0, 2 * math.pi),
              tilt=(rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18)))
    bpy.data.objects.remove(src_a, do_unlink=True)
    bpy.data.objects.remove(src_b, do_unlink=True)
    return g
