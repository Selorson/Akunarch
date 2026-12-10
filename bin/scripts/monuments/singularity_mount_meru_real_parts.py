"""
E4b `singularity-mount-meru` — BẢN THẬT v2, làm lại từ đầu (Claude, 2026-12-03). Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà.

Khớp góc hero `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e4b_meru_sanctuary_real_hero.jpg`.
Thiết kế + kiểm kê: `E:\\Akunarch\\docs\\redo\\e4b_meru_sanctuary\\design.md`; bố cục + camera: `singularity_mount_meru_real_layout.py`.
Module cũ `singularity_mount_meru_parts.py` (bản cơ khí còn dùng) KHÔNG đụng.

Toạ độ Blender Z-up, mét. Sa bàn 56×56, đáy 0; sân miếu thấp 13,5 · cụm đền trái 23 · cung điện 34/37 (bệ hậu cung 40).
- Núi: lưới KÍN dựng từ MẠNG SỐNG NÚI (layout) — sống sắc, khe tuyết giữa các gân; mép cắt 3–8 m.
- Đá granite: KHỐI góc cạnh riêng (icosphere → siêu elip → mặt cắt phẳng + khe nứt dọc), 3 dáng theo độ dốc:
  cột đứng (vách dưới cung điện, cụm đền trái), gân xuôi dốc (sườn tuyết, 2 đỉnh), phiến tầng (quanh miếu thấp, mép sa bàn).
  Chỗ đặt = bản đồ đá chiếu ngược concept (mặt khuất: theo độ dốc). Tuyết bám mặt hướng lên + vệt tuyết trên mặt đứng.
- Mặt cắt sa bàn: vỉa đá xám xanh phân lớp, gờ tuyết rủ, nhũ băng.
- Kiến trúc sa thạch vàng: code + texture Poly Haven; chóp shikhara/miếu: TRELLIS.2 #10/#11 đã cắt, vá kín.
- Chống spoil (L2, L4, E4-B): không thần Deva, không ngai sen, không Diệt Thần Tiễn, không Đá Vàng, không mây sấm, không người.
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as _mb  # noqa: E402,F401  (đưa thư viện kit vào sys.path)
import _aaa_monument_kit as kit  # noqa: E402
import singularity_mount_meru_real_layout as lay  # noqa: E402
from singularity_kyoto_sanctuary_real_parts import Geo  # noqa: E402

SLUG = "singularity-mount-meru"
SCULPT_DIR = Path(r"E:\Akunarch\projects") / SLUG / "parts"
HALF = lay.HALF
P = "MM"
GRID = 0.25                      # bước lưới địa hình (m) — tấm đá Voronoi cần lưới mịn
SNOW_MATS = ("snow", "snow_lip")


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    allow_missing_sculpts: bool = False
    rng: random.Random = field(default_factory=lambda: random.Random(7))
    bvh: object = None
    zgrid: object = None
    zbuf: object = None
    blocked: list = field(default_factory=list)       # (x0, y0, x1, y1) vùng không đặt đá
    counts: dict = field(default_factory=dict)
    sculpts: dict = field(default_factory=dict)


# ---------------- vật liệu ----------------

def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "snow": ph(f"{P}R_snow", "aerial_sand", base_override_linear=(0.90, 0.93, 0.97), contrast=0.35, rough_scale=0.9, normal_strength=0.5, res=1024),
        "snow_lip": ph(f"{P}R_snow_lip", "aerial_sand", base_override_linear=(0.92, 0.95, 0.98), contrast=0.4, rough_scale=0.9, normal_strength=0.4, res=512),
        "rock": ph(f"{P}R_granite", "rock_face_03", base_override_linear=(0.34, 0.35, 0.37), contrast=1.7, ao_strength=0.8, normal_strength=2.0, res=1024),
        "rock_light": ph(f"{P}R_granite_light", "cliff_side", base_override_linear=(0.48, 0.49, 0.51), contrast=1.7, normal_strength=1.8, res=1024),
        "cut": ph(f"{P}R_ice_cut", "cliff_side", base_override_linear=(0.44, 0.50, 0.57), contrast=1.6, normal_strength=1.6, res=1024),
        "cut_frost": ph(f"{P}R_frost_cut", "rock_face_03", base_override_linear=(0.66, 0.72, 0.79), contrast=1.2, normal_strength=1.2, res=512),
        "ice": ph(f"{P}R_icicle", "painted_plaster_wall", base_override_linear=(0.72, 0.82, 0.90), contrast=0.4, rough_scale=0.35, res=256),
        "sand": ph(f"{P}R_sandstone", "large_sandstone_blocks_01", base_override_linear=(0.62, 0.44, 0.22), contrast=1.5, normal_strength=1.3, res=1024),
        "carve": ph(f"{P}R_sandstone_carved", "red_sandstone_wall", base_override_linear=(0.60, 0.42, 0.20), contrast=1.7, normal_strength=1.8, res=1024),
        "sand_light": ph(f"{P}R_sandstone_light", "large_sandstone_blocks_01", base_override_linear=(0.74, 0.58, 0.34), contrast=1.2, res=512),
        "paving": ph(f"{P}R_paving", "large_sandstone_blocks_01", base_override_linear=(0.70, 0.62, 0.50), contrast=1.0, res=1024),
        "step": ph(f"{P}R_step_stone", "rock_face_03", base_override_linear=(0.33, 0.34, 0.36), contrast=1.4, res=512),
        "gold": ph(f"{P}R_gold", "metal_plate_02", base_override_linear=(0.80, 0.58, 0.20), metallic=0.85, rough_scale=0.4, contrast=1.1, res=256),
        "dark": ph(f"{P}R_shadow_opening", "fine_grained_wood", base_override_linear=(0.035, 0.025, 0.018), contrast=1.0, res=256),
    }


# ---------------- tiện ích ----------------

def zf(ctx, x, y):
    """Cao độ mặt địa hình đã dựng (raycast lưới)."""
    hit = ctx.bvh.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else 0.0


def zmin_rect(ctx, x0, y0, x1, y1, n=6):
    return min(zf(ctx, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n) for i in range(n + 1) for j in range(n + 1))


def rot2(x, y, a):
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def Mloc(x, y, z, rz=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z")


def link_copy(ctx, src, name, parent, loc, rz, scale):
    o = src.copy()
    o.name = name
    o.rotation_mode = "XYZ"
    o.location, o.rotation_euler, o.scale = loc, (0, 0, rz), scale
    o.parent = parent
    ctx.scene.collection.objects.link(o)
    return o


def _in_blocked(ctx, x, y, r):
    return any(a - r <= x <= c + r and b - r <= y <= d + r for a, b, c, d in ctx.blocked)


# ---------------- 1. núi (khối kín) ----------------

def build_massif(ctx, parent):
    """Lưới KÍN (mặt trên + váy 4 phía + đáy) từ `lay.terrain_grid` (v3): mặt trơn mạng sống núi + TẤM ĐÁ Voronoi.
    Vật liệu ô theo pháp tuyến (`lay.rock_faces`): bậc/khe giữa các tấm và mặt rất dốc → đá, mặt tấm → tuyết (+ vệt tuyết trên đá)."""
    T = lay.terrain_grid(GRID)
    xs, Z, Zb = T["xs"], T["Z"], T["Zb"]
    n = len(xs) - 1
    ctx.zgrid = (xs, Z)
    ctx.terrain = T
    ROCK = lay.rock_faces(Z, Zb, GRID, T["X"], T["Y"]).astype(float)
    cell_rock = (ROCK[:-1, :-1] + ROCK[1:, :-1] + ROCK[:-1, 1:] + ROCK[1:, 1:]) >= 2
    cxs = (xs[:-1] + xs[1:]) / 2
    CX, CY = np.meshgrid(cxs, cxs)
    CZb = (Zb[:-1, :-1] + Zb[1:, 1:] + Zb[:-1, 1:] + Zb[1:, :-1]) / 4
    gx = (Zb[:-1, 1:] + Zb[1:, 1:] - Zb[:-1, :-1] - Zb[1:, :-1]) / (2 * GRID)
    gy = (Zb[1:, :-1] + Zb[1:, 1:] - Zb[:-1, :-1] - Zb[:-1, 1:]) / (2 * GRID)
    Sb = np.hypot(gx, gy)
    court = np.zeros_like(CX, bool)
    near_court = np.zeros_like(CX, bool)
    for poly, *_r in lay.COURTS:
        court |= lay._in_poly(CX, CY, lay._grow(poly, 0.6))
        near_court |= lay._in_poly(CX, CY, lay._grow(poly, 2.0))
    cell_rock &= ~court
    # Ruling R6: vách BẮT BUỘC (cao hơn mặt cắt mép 8 m quá 2,4 m mỗi mét tới mép) không tính vào wall_frac
    de = np.minimum(np.minimum(CX + HALF, HALF - CX), np.minimum(CY + HALF, HALF - CY))
    forced = ((CZb - 8.0) / np.maximum(de, 0.5) > 2.4) | lay.edge_forced(CX, CY)
    area = np.sqrt(1.0 + Sb * Sb)
    # Ruling R7: wall_frac đo trên MẶT TRƠN (dáng khối núi) — bậc đá 1–3 m giữa các tấm là chi tiết vách, không phải vách tấm
    ctx.counts["wall_frac"] = round(float((area * ((Sb > 2.75) & ~near_court & ~forced)).sum() / area.sum()), 3)
    ctx.counts["rock_face_frac"] = round(float(cell_rock[~court].mean()), 3)
    ctx.counts["facet_cells"] = int(len(np.unique(T["cell"][T["amp"] > 0.3])))

    G = Geo()
    bm = G.bm
    V = [[bm.verts.new((xs[i], xs[j], float(Z[j, i]))) for i in range(n + 1)] for j in range(n + 1)]
    for j in range(n):
        for i in range(n):
            G.face([V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]], "rock" if cell_rock[j, i] else "snow")
    border = [V[0][i] for i in range(n + 1)] + [V[j][n] for j in range(1, n + 1)] +              [V[n][i] for i in range(n - 1, -1, -1)] + [V[j][0] for j in range(n - 1, 0, -1)]
    ez = [v.co.z for v in border]
    ctx.counts["edge_z_min"], ctx.counts["edge_z_max"] = round(min(ez), 2), round(max(ez), 2)
    low = [bm.verts.new((v.co.x, v.co.y, lay.Z_BOTTOM)) for v in border]
    for k in range(len(border)):
        kn = (k + 1) % len(border)
        G.face([border[k], low[k], low[kn], border[kn]], "cut")
    G.face(low, "cut")
    ob = G.build(ctx, f"{P}_meru_massif", parent, uv=0.18)
    bpy.context.view_layer.update()
    bm2 = bmesh.new()
    bm2.from_mesh(ob.data)
    bm2.transform(ob.matrix_world)
    ctx.bvh = BVHTree.FromBMesh(bm2)
    bm2.free()
    return ob


# ---------------- 2. khối đá granite góc cạnh ----------------

def crag_mesh(G, M, seed, sub=2, boxy=0.7, rough=1.0, facets=4, top_cut=None, crack=0.08, rock_mat="rock", snow_bias=0.0):
    """Đá granite KÍN: icosphere → siêu elip (boxy) → nhiễu + khe nứt dọc → `facets` mặt cắt phẳng (góc cạnh),
    `top_cut` (0..1) cắt bằng đỉnh hơi nghiêng → gờ đọng tuyết. Mặt hướng lên = tuyết; mặt đứng có vệt tuyết theo nhiễu."""
    r = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    ph = [r.uniform(0, 6.3) for _ in range(6)]
    e = 2.0 / (1.0 + 2.5 * boxy)
    nk = r.choice((5, 7, 9))
    for v in bm.verts:
        d = v.co.normalized()
        s = Vector((math.copysign(abs(d.x) ** e, d.x), math.copysign(abs(d.y) ** e, d.y), math.copysign(abs(d.z) ** e, d.z)))
        s = d.lerp(s / max(1e-6, s.length), 0.85)
        k = 1.0 + rough * (0.14 * math.sin(3.1 * d.x + ph[0]) * math.cos(2.7 * d.y + ph[1]) + 0.07 * math.sin(6.3 * d.z + 5.1 * d.x + ph[2])
                           + 0.04 * math.sin(11.0 * d.y + 9.0 * d.z + ph[3]))
        k -= crack * max(0.0, math.cos(nk * math.atan2(d.y, d.x) + ph[4])) ** 10 * (1.0 - abs(d.z))      # khe nứt dọc
        v.co = s * k
    cuts = []
    for _ in range(facets):
        a = r.uniform(0, 2 * math.pi)
        cuts.append((Vector((math.cos(a), math.sin(a), r.uniform(-0.35, 0.6))).normalized(), r.uniform(0.6, 0.85)))
    if top_cut is not None:
        cuts.append((Vector((r.uniform(-0.18, 0.18), r.uniform(-0.18, 0.18), 1.0)).normalized(), top_cut))
    for nrm, dcut in cuts:
        for v in bm.verts:
            h = v.co.dot(nrm)
            if h > dcut:
                v.co -= nrm * (h - dcut)
    Mn = M.to_3x3().inverted().transposed()
    faces = list(bm.faces)
    cen = np.array([tuple(M @ f.calc_center_median()) for f in faces])
    up = np.array([(Mn @ f.normal).normalized().z for f in faces])
    nz = lay.fbm(cen[:, 0] * 1.5 + cen[:, 2] * 0.45, cen[:, 1] * 1.5 - cen[:, 2] * 0.6, 4.4 + seed % 7, 3, 0.22)
    snow = (up > 0.52 - 0.22 * nz - snow_bias) | ((up > -0.15) & (nz > 0.42 - snow_bias))
    vmap = {v: G.bm.verts.new(M @ v.co) for v in bm.verts}
    nsnow = 0
    for f, sn in zip(faces, snow):
        G.face([vmap[v] for v in f.verts], "snow" if sn else rock_mat)
        nsnow += bool(sn)
    bm.free()
    return nsnow, len(faces)


def _rock_at(ctx, x, y):
    T = ctx.terrain
    n = len(T["xs"])
    i = int(np.clip(round((x + HALF) / GRID), 0, n - 1))
    j = int(np.clip(round((y + HALF) / GRID), 0, n - 1))
    return float(T["R"][j, i]), float(T["S"][j, i])


def build_crags(ctx, parent):
    """Cột granite đứng đội tuyết ở vách dốc (sườn trơn ≥ 2,1 m/m) nơi concept là đá (lưới rung 2,3 m) — vách cột dưới 2 cụm đền,
    vách phải cung điện. (v2 rải cả gân/phiến khắp sườn → như bia mộ; v3 dáng đá chính do tấm Voronoi của lưới núi.)
    Tránh nhà, thang, sân; không lòi khỏi sa bàn."""
    rng = random.Random(33)
    Gs = [Geo() for _ in range(6)]
    kinds = {"column": 0, "rib": 0, "slab": 0}
    n = 0
    snow_f = tot_f = 0
    sp = 2.3
    for gyv in np.arange(-HALF + 0.9, HALF - 0.6, sp):
        for gxv in np.arange(-HALF + 0.9, HALF - 0.6, sp):
            x = gxv + rng.uniform(-0.55, 0.55)
            y = gyv + rng.uniform(-0.55, 0.55)
            rk, sb = _rock_at(ctx, x, y)
            if sb < 2.1 or rk < 0.4 + 0.15 * rng.random():          # v3: dáng đá chính do tấm Voronoi; khối rời chỉ là CỘT ở vách dốc
                continue
            e = 0.7
            gx = (zf(ctx, x + e, y) - zf(ctx, x - e, y)) / (2 * e)
            gy = (zf(ctx, x, y + e) - zf(ctx, x, y - e)) / (2 * e)
            down = math.atan2(-gy, -gx) if math.hypot(gx, gy) > 1e-3 else rng.uniform(0, 6.28)
            s = sb
            z = zf(ctx, x, y)
            big = rng.random() < 0.25
            if s >= 2.1:
                kind = "column"
                w = rng.uniform(1.0, 1.7) * (1.25 if big else 1.0)          # nửa bề ngang (v2a 0,75–1,25: lún mất, không thấy)
                dpt = rng.uniform(1.0, 1.5)                                  # nửa bề sâu (xuôi dốc)
                h = rng.uniform(4.0, 7.5) * (1.3 if big else 1.0)
                cx, cy = x + math.cos(down) * 0.35, y + math.sin(down) * 0.35
                zc = z + h * 0.5 - min(h * 0.55, dpt * s * 0.9)
                M = Mloc(cx, cy, zc, down - math.pi / 2) @ Matrix.Rotation(rng.uniform(-0.08, 0.08), 4, "X") @ Matrix.Diagonal((w, dpt, h / 2, 1.0))
                args = dict(sub=2, boxy=0.62, rough=1.3, facets=4, top_cut=rng.uniform(0.62, 0.82), crack=0.12, snow_bias=0.3)
                rad = max(w, dpt)
            elif s >= 0.75:
                kind = "rib"
                w = rng.uniform(0.8, 1.4)
                L = rng.uniform(2.0, 3.8) * (1.35 if big else 1.0)
                t = rng.uniform(0.8, 1.3)
                pitch = math.atan(s) * 0.85
                M = Mloc(x, y, z + t * 0.35, down - math.pi / 2) @ Matrix.Rotation(-pitch, 4, "X") @ Matrix.Diagonal((w, L, t, 1.0))
                args = dict(sub=2, boxy=0.6, rough=1.2, facets=4, top_cut=None, crack=0.06, snow_bias=0.25)
                rad = L
            else:
                kind = "slab"
                w = rng.uniform(1.4, 2.4) * (1.3 if big else 1.0)
                dpt = rng.uniform(1.1, 1.8)
                t = rng.uniform(0.6, 1.1)
                M = Mloc(x, y, z + t * 0.3, rng.uniform(0, math.pi)) @ Matrix.Diagonal((w, dpt, t, 1.0))
                args = dict(sub=2, boxy=0.85, rough=0.7, facets=3, top_cut=rng.uniform(0.55, 0.75), crack=0.05, snow_bias=0.25)
                rad = max(w, dpt)
            if max(abs(x), abs(y)) > HALF - rad - 0.35 or _in_blocked(ctx, x, y, rad + 0.25):
                continue
            G = Gs[n % len(Gs)]
            a, b = crag_mesh(G, M, rng.randint(0, 10 ** 6), rock_mat="rock" if rng.random() < 0.45 else "rock_light", **args)
            snow_f += a
            tot_f += b
            kinds[kind] += 1
            n += 1
    ctx.counts["crags"] = n
    ctx.counts.update({f"crag_{k}": v for k, v in kinds.items()})
    ctx.counts["crag_snow_face_frac"] = round(snow_f / max(1, tot_f), 3)
    return [G.build(ctx, f"{P}_crag_rocks_{k}", parent, uv=0.32, smooth=False) for k, G in enumerate(Gs)]


def build_court_cliffs(ctx, parent):
    """Vách CỘT granite dưới mép bệ có vực (concept: dưới cụm đền trái, mặt trước + mặt phải cung điện, quanh miếu thấp):
    hàng cột đứng sát chân bệ (cách mặt bệ 1,0 m), đỉnh dưới gờ bệ 0,9 m, chân cắm xuống sườn; cột cao thấp so le, đội tuyết."""
    rng = random.Random(77)
    G = Geo()
    n = 0
    sides = []
    X0, X1, Y0, _YF, Y1 = lay.PALACE_RECT
    sides += [((X0, Y0), (X1, Y0), (0, -1), lay.Z_FORE), ((X1, Y0), (X1, Y1), (1, 0), lay.Z_FORE)]
    a0, b0, a1, b1 = lay.LEFT_RECT
    sides += [((a0, b0), (a1, b0), (0, -1), lay.Z_LEFT), ((a0, b0), (a0, b1), (-1, 0), lay.Z_LEFT)]
    a0, b0, a1, b1 = lay.LOWER_RECT
    sides += [((a0 + 3.5, b0), (a1, b0), (0, -1), lay.Z_LOWER), ((a1, b0), (a1, b1), (1, 0), lay.Z_LOWER)]
    for (ax, ay), (bx, by), (nx, ny), zc in sides:
        L = math.hypot(bx - ax, by - ay)
        t = 0.6
        while t < L - 0.6:
            w = rng.uniform(0.7, 1.15)
            px, py = ax + (bx - ax) * t / L, ay + (by - ay) * t / L
            t += 2 * w + rng.uniform(0.05, 0.35)
            dpt = rng.uniform(0.8, 1.2)
            cx, cy = px + nx * (1.0 + dpt), py + ny * (1.0 + dpt)
            if max(abs(cx), abs(cy)) > HALF - dpt - 0.4 or not _near_court_only(ctx, cx, cy, max(w, dpt) + 0.4):
                continue
            rr = max(w, dpt) + 0.6                         # không cắm xuống SÂN KHÁC (vách trước cung điện cách sân miếu thấp 2 m)
            if any(a - rr <= cx <= c + rr and b - rr <= cy <= d + rr and not (a <= px <= c and b <= py <= d)
                   for a, b, c, d in (lay._rect_of(p_) for p_, *_r in lay.COURTS)):
                continue
            zg = zf(ctx, cx + nx * dpt, cy + ny * dpt)
            ztop = zc - 0.9 - rng.uniform(0.0, 1.6)
            if ztop - zg < 1.5:
                continue
            h = ztop - zg + 1.0
            M = Mloc(cx, cy, zg - 1.0 + h / 2, math.atan2(ny, nx) - math.pi / 2) @ Matrix.Rotation(rng.uniform(-0.04, 0.0), 4, "X") @ Matrix.Diagonal((w, dpt, h / 2, 1.0))   # chỉ ngả ra ngoài (cột 12 m ngả vào chạm bệ)
            crag_mesh(G, M, rng.randint(0, 10 ** 6), sub=2, boxy=0.68, rough=1.1, facets=3, top_cut=rng.uniform(0.7, 0.85), crack=0.14,
                      rock_mat="rock" if rng.random() < 0.5 else "rock_light", snow_bias=0.3)
            n += 1
    ctx.counts["cliff_columns"] = n
    return G.build(ctx, f"{P}_crag_rocks_cliffcols", parent, uv=0.32)


def _near_court_only(ctx, x, y, r):
    """True nếu điểm (bán kính r) không chạm vùng cấm NGOÀI sân (thang, chiếu nghỉ, tháp trước, sân chân thang) — vách cột sát
    bệ được phép dù nằm trong vùng nở 0,8 m của sân."""
    return not any(a - r <= x <= c + r and b - r <= y <= d + r for a, b, c, d in ctx.blocked[3:])


# ---------------- 3. mặt cắt sa bàn ----------------

def _edge_point(side, s):
    """Điểm trên mép sa bàn (s chạy dọc cạnh) + pháp tuyến ra ngoài. 0: y=−H, 1: x=+H, 2: y=+H, 3: x=−H."""
    H = HALF
    if side == 0:
        return -H + s, -H, 0.0, -1.0
    if side == 1:
        return H, -H + s, 1.0, 0.0
    if side == 2:
        return H - s, H, 0.0, 1.0
    return -H, H - s, -1.0, 0.0


def _edge_z(ctx, x, y):
    xs, Z = ctx.zgrid
    i = int(np.clip(round((x + HALF) / GRID), 0, len(xs) - 1))
    j = int(np.clip(round((y + HALF) / GRID), 0, len(xs) - 1))
    return float(Z[j, i])


def build_subbase(ctx, parent):
    """Mặt cắt sa bàn như concept: vỉa đá xám xanh phân lớp nhô gồ ghề dưới, lớp băng sương trên, gờ tuyết rủ dọc mép trên,
    nhũ băng treo dưới gờ tuyết. Mọi khối kín."""
    rng = random.Random(21)
    G, Gl, Gi = Geo(), Geo(), Geo()
    n_ice = 0
    L = 2 * HALF
    for side in range(4):
        s = 0.0
        while s < L - 0.3:
            w = rng.uniform(1.2, 3.0)
            s1 = min(L, s + w)
            x, y, nx, ny = _edge_point(side, (s + s1) / 2)
            ztop = min(_edge_z(ctx, *_edge_point(side, t)[:2]) for t in (s + 0.05, (s + s1) / 2, s1 - 0.05))
            tx, ty = -ny, nx
            z = lay.Z_BOTTOM + rng.uniform(0.0, 0.3)
            layers = rng.randint(2, 4)
            for k in range(layers):
                zt = z + (ztop - 0.5 - z) / (layers - k) * rng.uniform(0.8, 1.15) if k < layers - 1 else ztop - 0.45
                if zt - z < 0.35:
                    break
                d = rng.uniform(0.08, 0.34)
                cx, cy = x + nx * d / 2, y + ny * d / 2
                M = Matrix(((tx, nx, 0, cx), (ty, ny, 0, cy), (0, 0, 1, (z + zt) / 2), (0, 0, 0, 1)))
                G.chamfer_box(M, (s1 - s) / 2 - 0.04, d / 2 + 0.02, (zt - z) / 2, 0.1, "cut" if zt < ztop - 1.6 else "cut_frost",
                              jit=lambda c, r=rng: Vector((r.uniform(-0.08, 0.08), r.uniform(-0.04, 0.04), r.uniform(-0.1, 0.1))))
                z = zt
            # gờ tuyết rủ qua mép trên (nhô 0,22–0,4 m, dày 0,35–0,6 m) — lượn theo cao độ mép
            ov = rng.uniform(0.22, 0.4)
            th = rng.uniform(0.35, 0.6)
            M = Matrix(((tx, nx, 0, x + nx * (ov / 2 - 0.12)), (ty, ny, 0, y + ny * (ov / 2 - 0.12)), (0, 0, 1, ztop - th / 2 + 0.08), (0, 0, 0, 1)))
            Gl.chamfer_box(M, (s1 - s) / 2 + 0.05, ov / 2 + 0.12, th / 2, 0.12, "snow_lip",
                           jit=lambda c, r=rng: Vector((r.uniform(-0.05, 0.05), r.uniform(-0.06, 0.06), r.uniform(-0.06, 0.06))))
            # nhũ băng dưới gờ tuyết
            for _ in range(rng.randint(1, 4)):
                t = rng.uniform(s + 0.15, s1 - 0.15)
                ix, iy, _nx, _ny = _edge_point(side, t)
                zt = ztop - th + 0.12
                ln = rng.uniform(0.5, 2.4) if rng.random() < 0.8 else rng.uniform(2.4, 4.0)
                ln = min(ln, zt - lay.Z_BOTTOM - 0.3)
                if ln < 0.3:
                    continue
                r0 = rng.uniform(0.07, 0.17)
                Gi.lathe(Matrix.Translation((ix + _nx * (ov - 0.1), iy + _ny * (ov - 0.1), zt - ln)),
                         [(0.0, 0.0), (r0 * 0.3, ln * 0.45), (r0, ln)], 5, "ice")
                n_ice += 1
            s = s1
    ctx.counts["icicles"] = n_ice
    o1 = G.build(ctx, f"{P}_SubBase", parent, uv=0.3)
    o2 = Gl.build(ctx, f"{P}_SubBase_snow_lip", parent, uv=0.4)
    o3 = Gi.build(ctx, f"{P}_SubBase_icicles", parent, uv=0.5)
    return o1, o2, o3


# ---------------- 4. chi tiết kiến trúc sa thạch (giữ từ bản r4: bố cục/OVL đã khớp concept) ----------------

def molded_plinth(G, x0, y0, x1, y1, zb, zt, cornice=True, top="paving", wall="sand"):
    """Bệ đá xây: thân tường + gờ chân + gờ đỉnh (kapota) nhô; mặt trên lát."""
    G.box(((x0 + x1) / 2, (y0 + y1) / 2, (zb + zt) / 2), (x1 - x0, y1 - y0, zt - zb), wall)
    if cornice:
        G.box(((x0 + x1) / 2, (y0 + y1) / 2, zt - 0.28), (x1 - x0 + 0.5, y1 - y0 + 0.5, 0.36), "carve", c=0.08)
        G.box(((x0 + x1) / 2, (y0 + y1) / 2, zt - 0.75), (x1 - x0 + 0.22, y1 - y0 + 0.22, 0.3), "carve", c=0.05)
    G.box(((x0 + x1) / 2, (y0 + y1) / 2, zt + 0.02), (x1 - x0 - 0.1, y1 - y0 - 0.1, 0.04), top)


def balustrade(G, pts, z, h=1.05, step=0.62, closed=False, kalasha_every=6):
    """Lan can vedika: gờ trên + gờ dưới + trụ con; trụ lớn có búp (kalasha) mỗi `kalasha_every` nhịp."""
    seq = list(pts) + ([pts[0]] if closed else [])
    for (ax, ay), (bx, by) in zip(seq, seq[1:]):
        L = math.hypot(bx - ax, by - ay)
        if L < 0.3:
            continue
        G.beam((ax, ay, z + h - 0.08), (bx, by, z + h - 0.08), 0.32, 0.16, "carve")
        G.beam((ax, ay, z + 0.12), (bx, by, z + 0.12), 0.34, 0.24, "sand")
        k = max(1, int(L / step))
        rz = math.atan2(by - ay, bx - ax)
        for i in range(k + 1):
            t = i / k
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            big = i % kalasha_every == 0
            w = 0.34 if big else 0.16
            G.box((x, y, z + h / 2), (w, w, h - 0.1), "sand" if big else "carve", rz=rz)
            if big:
                G.lathe(Mloc(x, y, z + h - 0.02), [(0.17, 0), (0.2, 0.12), (0.1, 0.3), (0.13, 0.42), (0.0, 0.62)], 8, "carve")


def ribbed_dome(G, x, y, z, r, h, ribs=16, mat="carve", finial=True):
    """Vòm khía múi (amalaka / dưa): bán kính dao động theo múi, cổ thắt, búp đồng vàng."""
    seg = ribs * 2
    rows = 9
    rings = []
    for k in range(rows + 1):
        t = k / rows
        prof = math.sin(math.acos(min(1.0, t)))                  # bán cầu
        rr = r * (0.92 * prof + 0.08) if k < rows else 0.0
        zz = z + h * t
        ring = []
        for m in range(seg):
            th = 2 * math.pi * m / seg
            rib = 1.0 + (0.06 if m % 2 == 0 else -0.02) * (1 - t)
            ring.append(G.bm.verts.new((x + rr * rib * math.cos(th), y + rr * rib * math.sin(th), zz)))
        rings.append(ring)
    for ra, rb in zip(rings, rings[1:]):
        for m in range(seg):
            mn = (m + 1) % seg
            G.face([ra[m], ra[mn], rb[mn], rb[m]], mat)
    G.face(list(reversed(rings[0])), mat)
    G.lathe(Mloc(x, y, z - 0.25), [(r * 1.05, 0), (r * 1.08, 0.12), (r * 0.98, 0.25)], seg // 2, "sand")   # gờ chân vòm
    if finial:
        G.lathe(Mloc(x, y, z + h * 0.97), [(0.0, 0.0), (r * 0.2, 0.05), (r * 0.12, 0.25), (r * 0.2, 0.4),
                                           (r * 0.08, 0.6), (0.0, 0.6 + r * 0.6)], 10, "gold")


def column(G, x, y, z0, z1, r=0.22, mat="carve"):
    G.box((x, y, z0 + 0.15), (r * 2.4, r * 2.4, 0.3), "sand")
    G.cyl(Mloc(x, y, 0), r, r * 0.9, z0 + 0.3, z1 - 0.3, 8, mat)
    G.box((x, y, z1 - 0.15), (r * 2.6, r * 2.6, 0.3), "sand")


def chhajja(G, x0, y0, x1, y1, z, over=0.6, rz=0.0, cx=0.0, cy=0.0):
    """Mái hắt mỏng nhô rộng (chhajja) — tấm vát."""
    G.box(((x0 + x1) / 2, (y0 + y1) / 2, z), (x1 - x0 + 2 * over, y1 - y0 + 2 * over, 0.18), "carve", c=0.07)
    G.box(((x0 + x1) / 2, (y0 + y1) / 2, z + 0.16), (x1 - x0 + over, y1 - y0 + over, 0.14), "sand")


def chhatri(G, x, y, z, w, col_h, roof="dome", rz=0.0, Gd=None):
    """Chòi cột (chhatri): bệ nhỏ, 4 cột góc (+2 giữa nếu rộng), mái hắt, mái vòm khía / tháp bậc / chóp nhỏ."""
    hw = w / 2
    G.box((x, y, z + 0.2), (w + 0.3, w + 0.3, 0.4), "sand", rz=rz, c=0.05)
    cols = [(-1, -1), (1, -1), (1, 1), (-1, 1)] + ([(0, -1), (0, 1), (-1, 0), (1, 0)] if w > 2.6 else [])
    for i, j in cols:
        cx, cy = rot2(i * (hw - 0.2), j * (hw - 0.2), rz)
        column(G, x + cx, y + cy, z + 0.4, z + 0.4 + col_h, r=0.13 + 0.03 * w / 3)
    zt = z + 0.4 + col_h
    G.box((x, y, zt + 0.15), (w, w, 0.3), "carve", rz=rz)
    G.box((x, y, zt + 0.3), (w + 1.0, w + 1.0, 0.14), "carve", rz=rz, c=0.06)
    if roof == "dome":
        ribbed_dome(Gd or G, x, y, zt + 0.62, hw * 0.92, hw * 1.15)
    elif roof == "pyramid":
        phamsana(G, x, y, zt + 0.37, w * 0.95, tiers=4, tier_h=0.45, rz=rz)
    else:
        G.lathe(Mloc(x, y, zt + 0.37), [(hw * 0.8, 0), (hw * 0.75, hw * 0.6), (hw * 0.5, hw * 1.4), (hw * 0.2, hw * 2.0), (0, hw * 2.2)], 8, "carve")
        G.lathe(Mloc(x, y, zt + 0.37 + hw * 2.1), [(0, 0), (0.12, 0.1), (0.06, 0.35), (0, 0.6)], 6, "gold")
    return zt


def phamsana(G, x, y, z, w, tiers=6, tier_h=0.6, rz=0.0):
    """Mái tháp bậc (phamsana): các tầng tấm vát thu nhỏ dần, cổ lõm, đỉnh vòm amalaka + búp vàng."""
    zz = z
    for k in range(tiers):
        f = 1 - k / (tiers + 0.6)
        ww = w * f
        G.box((x, y, zz + tier_h * 0.35), (ww, ww, tier_h * 0.7), "carve", rz=rz, c=tier_h * 0.18)
        G.box((x, y, zz + tier_h * 0.85), (ww * 0.86, ww * 0.86, tier_h * 0.3), "sand", rz=rz)
        zz += tier_h
    r = w * (1 - tiers / (tiers + 0.6)) * 0.55 + 0.25
    ribbed_dome(G, x, y, zz + 0.1, r, r * 0.8, ribs=12)
    return zz


def sanctum(G, x, y, z0, z1, w, rz):
    """Thân điện vuông (garbhagriha) có gờ chân 3 lớp, mặt giữa nhô (ratha), khám tối ở giữa mặt, gờ đỉnh."""
    G.box((x, y, z0 + 0.25), (w + 0.6, w + 0.6, 0.5), "sand", rz=rz, c=0.06)
    G.box((x, y, z0 + 0.7), (w + 0.35, w + 0.35, 0.4), "carve", rz=rz, c=0.05)
    G.box((x, y, (z0 + 0.9 + z1) / 2), (w, w, z1 - z0 - 0.9), "carve", rz=rz)
    for k in range(4):                                              # ratha giữa mỗi mặt + khám tối
        a = rz + k * math.pi / 2
        ox, oy = rot2(0, -(w / 2 + 0.12), a)
        G.box((x + ox, y + oy, (z0 + 0.9 + z1) / 2), (w * 0.42, 0.26, z1 - z0 - 0.9), "sand", rz=a)
        dx, dy = rot2(0, -(w / 2 + 0.26), a)
        G.box((x + dx, y + dy, z0 + 0.9 + (z1 - z0) * 0.32), (w * 0.2, 0.06, (z1 - z0) * 0.38), "dark", rz=a)
    G.box((x, y, z1 - 0.15), (w + 0.4, w + 0.4, 0.3), "carve", rz=rz, c=0.06)


def pillared_hall(G, x0, y0, x1, y1, z0, h, front="-y", roof="flat", nx=None, ny=None, roof_w=0.95):
    """Sảnh cột (mandapa): nền bậc, hàng cột quanh, tường hậu tối, xà, mái hắt, mái bằng có lan can hoặc mái tháp bậc."""
    G.box(((x0 + x1) / 2, (y0 + y1) / 2, z0 + 0.3), (x1 - x0 + 0.6, y1 - y0 + 0.6, 0.6), "sand", c=0.06)
    zc = z0 + 0.6
    nx = nx or max(2, int((x1 - x0) / 1.6))
    ny = ny or max(2, int((y1 - y0) / 1.6))
    for i in range(nx + 1):
        for j in range(ny + 1):
            if 0 < i < nx and 0 < j < ny:
                continue
            column(G, x0 + 0.3 + (x1 - x0 - 0.6) * i / nx, y0 + 0.3 + (y1 - y0 - 0.6) * j / ny, zc, zc + h)
    # lõi tối bên trong (thấy qua hàng cột) + tường hậu
    G.box(((x0 + x1) / 2, (y0 + y1) / 2, zc + h / 2), (x1 - x0 - 1.6, y1 - y0 - 1.6, h), "dark")
    zt = zc + h
    G.box(((x0 + x1) / 2, (y0 + y1) / 2, zt + 0.25), (x1 - x0, y1 - y0, 0.5), "carve")
    chhajja(G, x0, y0, x1, y1, zt + 0.55, over=0.55)
    if roof == "flat":
        G.box(((x0 + x1) / 2, (y0 + y1) / 2, zt + 0.95), (x1 - x0 - 0.2, y1 - y0 - 0.2, 0.5), "sand")
        return zt + 1.2
    return phamsana(G, (x0 + x1) / 2, (y0 + y1) / 2, zt + 0.7, min(x1 - x0, y1 - y0) * roof_w, tiers=6, tier_h=0.62)


# ---------------- 5. TRELLIS ----------------

def _box(a, r):
    """Trung bình hộp (2r+1)² bằng ảnh tích phân, biên kẹp."""
    c = np.pad(a.astype(np.float64), ((r + 1, r), (r + 1, r)), mode="edge").cumsum(0).cumsum(1)
    k = 2 * r + 1
    return ((c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)).astype(np.float32)


def _clean_dark_blotches(img, r=48, th=0.75, floor=0.8):
    """Vết tối loang trên texture nướng TRELLIS (8 % điểm < nửa trung vị, có khi cả mảng UV đen) hiện thành 'lỗ thủng' đen trong
    app (anh bắt 2026-12-04; lưới kín, pháp tuyến đúng) → điểm tối hơn th × max(trung bình vùng, floor × trung vị) được thay bằng
    màu trung bình các điểm sáng quanh nó (đo offline: còn 0 % điểm < nửa trung vị)."""
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    lum = px[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    med = float(np.median(lum[lum > 0.03]))
    ref = np.maximum(_box(lum, r), floor * med)
    wgt = np.clip((th * ref - lum) / (0.3 * ref + 1e-4), 0.0, 1.0)      # 0 = giữ, 1 = thay hẳn
    keep = (wgt < 0.05).astype(np.float32)
    den = _box(keep, r) + 1e-4
    for ch in range(3):
        fill = _box(px[..., ch] * keep, r) / den
        px[..., ch] += (fill - px[..., ch]) * wgt
    img.pixels.foreach_set(px.ravel())
    img.update()
    img.pack()


def load_sculpt(ctx, stem):
    """Nạp 1 lần mảnh TRELLIS đã chuẩn bị (scratch/redo/e4b_meru_sanctuary/sculpt/prep_sculpts.py), ẩn khỏi cảnh."""
    if stem in ctx.sculpts:
        return ctx.sculpts[stem]
    path = SCULPT_DIR / f"{stem}.glb"
    if not path.is_file():
        if not ctx.allow_missing_sculpts:
            raise FileNotFoundError(f"Thiếu chi tiết nặn TRELLIS: {path}")
        G = Geo()
        G.lathe(Matrix(), [(0.31, 0.0), (0.28, 0.5), (0.12, 0.85), (0.0, 1.0)], 8, "carve")
        ob = G.build(ctx, f"_src_{stem}", None)
    else:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        new = [o for o in bpy.data.objects if o not in before]
        ob = next(o for o in new if o.type == "MESH")
        ob.data.transform(ob.matrix_world)
        ob.parent = None
        ob.matrix_world = Matrix()
        for o in new:
            if o is not ob:
                bpy.data.objects.remove(o, do_unlink=True)
        ob.name = f"_src_{stem}"
        for m in ob.data.materials:
            if m is not None:
                m.name = f"{P}R_{stem}_baked"
                for n in m.node_tree.nodes:
                    if n.type == "TEX_IMAGE" and n.image is not None:
                        _clean_dark_blotches(n.image)
    ob.data.name = f"{P}R_{stem}_mesh"
    ctx.scene.collection.objects.unlink(ob) if ob.name in ctx.scene.collection.objects else None
    ctx.sculpts[stem] = ob
    return ob


def place_spire(ctx, idx, parent, x, y, zc, h, w, hi=False):
    """Mảnh chóp đã xoay +45° khi chuẩn bị (mặt chạm hướng camera); quay thêm +45° để 4 mặt chóp thẳng trục thân điện."""
    src = load_sculpt(ctx, "e4br_spire_hi" if hi else "e4br_spire_lo")
    sxy = w / lay.SPIRE_ASPECT
    return link_copy(ctx, src, f"{P}_shikhara_{idx}", parent, (x, y, zc - 0.03 * h), SPIRE_RZ, (sxy, sxy, h))


# ---------------- 6. cụm công trình ----------------

SPIRE_RZ = math.pi / 4          # quay nút chóp: 4 mặt chóp song song trục sa bàn, mặt trước nhìn +x (về phía camera)


def spire_temple(ctx, G, idx, parent, entry, hi=False):
    x, y, zfl, zc, h, w = lay.spire_xy(entry)
    sanctum(G, x, y, zfl, zc, w * 0.92, 0.0)
    G.box((x, y, zc + 0.02), (w * 0.95, w * 0.95, 0.12), "carve")
    place_spire(ctx, idx, parent, x, y, zc, h, w, hi=hi)
    return x, y, zfl, zc, h, w


def bp(u, v, z):
    return lay.bp(u, v, z)


def build_summit(ctx, base_parent, crown_parent):
    """Cung điện đỉnh: bệ (sân trước 34, sân trong 37), hậu cung 40 + đại tháp S1, 5 tháp phụ, 2 sảnh cột, 7 chòi, tháp trước."""
    X0, X1, Y0, YF, Y1 = lay.PALACE_RECT
    G = Geo()
    zb = zmin_rect(ctx, X0, Y0, X1, Y1) - 1.5
    # bệ: sân trước (dải y < YF) thấp hơn sân trong 3 m
    molded_plinth(G, X0, Y0, X1, YF, zb, lay.Z_FORE)
    # sân trong: thang trong xẻ LÕM vào bệ (sửa thang 2026-12-04 — thang cũ chiếm 2,6/3 m sân trước, chắn lối đi)
    run, nh = lay.INNER_STAIR_RUN, lay.INNER_STAIR_W / 2
    molded_plinth(G, X0, YF + run, X1, Y1, zb, lay.Z_SUMMIT)
    xs = [X0] + [v for sx in lay.INNER_STAIR_X for v in (sx - nh, sx + nh)] + [X1]
    for xa, xb in zip(xs[::2], xs[1::2]):
        molded_plinth(G, xa, YF, xb, YF + run, zb, lay.Z_SUMMIT)
    for pts, z, court in lay.court_rails():
        if court == "summit":
            balustrade(G, pts, z)
    for sx in lay.INNER_STAIR_X:                                   # 10 bậc 0,3 × 0,3 m lấp kín khe
        n = 10
        for i in range(n):
            top = lay.Z_FORE + (lay.Z_SUMMIT - lay.Z_FORE) * (i + 1) / n
            G.box((sx, YF + run * (i + 0.5) / n, (zb + top) / 2), (2 * nh, run / n + 0.02, top - zb), "step")
    plinth = G.build(ctx, f"{P}_palace_plinth_core", base_parent, uv=0.3)

    # hậu cung + đại tháp
    s1 = lay.SPIRES[0]
    x1, y1, *_ = lay.spire_xy(s1)
    ph = lay.PODIUM_HALF
    Gp = Geo()
    molded_plinth(Gp, x1 - ph, y1 - ph, x1 + ph, y1 + ph, lay.Z_SUMMIT - 0.2, lay.Z_PODIUM)
    balustrade(Gp, [(x1 - ph + 0.3, y1 - ph + 0.3), (x1 + ph - 0.3, y1 - ph + 0.3), (x1 + ph - 0.3, y1 + ph - 0.3), (x1 - ph + 0.3, y1 + ph - 0.3)],
               lay.Z_PODIUM, closed=True, kalasha_every=4)
    Gp.build(ctx, f"{P}_main_sanctum_podium", crown_parent, uv=0.3)

    Gc = Geo()
    for k, e in enumerate(lay.SPIRES[:6]):
        spire_temple(ctx, Gc, k, crown_parent, e, hi=(k == 0))
    # S4 đứng trên điện nhỏ có cửa (concept): thân điện cao hơn → đã gồm trong sanctum (WALL_FRAC)
    Gc.build(ctx, f"{P}_summit_sanctums", crown_parent, uv=0.3)

    # sảnh cột trung tâm (mái tháp bậc) trước đại tháp + sảnh cánh phải (2 tầng, mái bằng)
    Gm = Geo()
    mx, my = lay.MANDAPA_C
    # A6 vòng 1: mái tháp bậc thu 0,95 → 0,78 (không che chân đại tháp) + 4 chóp con (urushringa) ở góc như concept
    pillared_hall(Gm, mx - 3.4, my - 3.4, mx + 3.4, my + 3.4, lay.Z_SUMMIT, 3.6, roof="pyramid", roof_w=0.78)
    zr = lay.Z_SUMMIT + 0.6 + 3.6 + 0.7
    for sx in (-1, 1):
        for sy in (-1, 1):
            ux, uy = mx + sx * 2.75, my + sy * 2.75
            Gm.box((ux, uy, zr + 0.3), (1.3, 1.3, 0.6), "carve", c=0.05)
            Gm.lathe(Mloc(ux, uy, zr + 0.6), [(0.6, 0), (0.58, 0.5), (0.42, 1.2), (0.2, 1.75), (0, 1.95)], 8, "carve")
            Gm.lathe(Mloc(ux, uy, zr + 2.45), [(0, 0), (0.12, 0.1), (0.06, 0.35), (0, 0.6)], 6, "gold")
    m0 = Gm.build(ctx, f"{P}_mandapa_0", base_parent, uv=0.3)
    Gw = Geo()
    wx0, wy0, wx1, wy1 = lay.WING_RECT
    # 2026-12-04: sảnh cánh đứng trên sân trong 37 (cũ 33,4 → chìm 3,6 m vào bệ, lòi mái lơ lửng, chòi D1/D2 treo)
    zt = pillared_hall(Gw, wx0 + 0.4, wy0 + 0.4, wx1 - 0.4, wy1 - 0.4, lay.Z_SUMMIT, 3.4)
    pillared_hall(Gw, wx0 + 1.0, wy0 + 1.0, wx1 - 1.0, wy1 - 1.0, zt - 0.6, 2.6)
    m1 = Gw.build(ctx, f"{P}_mandapa_1", base_parent, uv=0.3)

    # tháp trước (góc trước bệ, xuống tận vách) + chòi vòm D4 trên đỉnh
    tx, ty, tzb = lay.FRONT_TOWER
    Gt = Geo()
    tb = min(tzb, zmin_rect(ctx, tx - 2.5, ty - 2.5, tx + 2.5, ty + 2.5)) - 0.8
    Gt.box((tx, ty, (tb + lay.Z_FORE + 2.5) / 2), (4.6, 4.6, lay.Z_FORE + 2.5 - tb), "sand")
    for zz in np.arange(tb + 3.0, lay.Z_FORE + 2.5, 3.2):            # gờ tầng + cửa sổ tối 2 mặt trước
        Gt.box((tx, ty, zz), (5.0, 5.0, 0.3), "carve", c=0.06)
        if zz + 2.2 + 0.3 <= lay.Z_FORE + 2.5:                      # 2026-12-04: cửa tầng trên cùng từng lòi lên lơ lửng trong chòi D4
            Gt.box((tx + 2.32, ty, zz + 1.4), (0.08, 1.0, 1.6), "dark")
            Gt.box((tx, ty - 2.32, zz + 1.4), (1.0, 0.08, 1.6), "dark")
    Gt.build(ctx, f"{P}_front_tower", base_parent, uv=0.3)

    # chòi (chhatri) đỉnh; 5 vòm amalaka khía múi D1–D5 là nút riêng
    nd = 0
    for k, (name, (cx, cy), zc, w, ch, roof) in enumerate(lay.chhatri_places()):
        Gh, Gd = Geo(), Geo()
        chhatri(Gh, cx, cy, zc, w, ch, roof=roof, Gd=Gd)
        ob = Gh.build(ctx, f"{P}_chhatri_{k}", base_parent, uv=0.3)
        ob["concept"] = name
        if roof == "dome":
            Gd.build(ctx, f"{P}_amalaka_dome_{nd}", ob, uv=0.3)
            nd += 1
        else:
            Gd.bm.free()
    ctx.counts["domes"] = nd
    return plinth


def build_left_cluster(ctx, parent):
    X0, Y0, X1, Y1 = lay.LEFT_RECT
    G = Geo()
    zb = zmin_rect(ctx, X0, Y0, X1, Y1) - 1.2
    molded_plinth(G, X0, Y0, X1, Y1, zb, lay.Z_LEFT)
    for pts, z, court in lay.court_rails():                        # khe lan can ở đầu F4 (2026-12-04)
        if court == "left":
            balustrade(G, pts, z)
    G.build(ctx, f"{P}_left_cluster_plinth_core", parent, uv=0.3)
    Gs = Geo()
    for k, e in enumerate(lay.SPIRES[6:9]):
        spire_temple(ctx, Gs, 6 + k, parent, e)
    Gs.build(ctx, f"{P}_left_sanctums", parent, uv=0.3)
    # 2 điện mái tháp bậc (phamsana) — shikhara 9, 10
    for k, (x, y) in enumerate(lay.LEFT_PHAMSANA):
        Gp = Geo()
        w = 3.0
        sanctum(Gp, x, y, lay.Z_LEFT, lay.Z_LEFT + 2.6, w, 0.0)
        phamsana(Gp, x, y, lay.Z_LEFT + 2.6, w * 1.15, tiers=5, tier_h=0.55)
        Gp.build(ctx, f"{P}_shikhara_{9 + k}", parent, uv=0.3)
    # 2 sảnh cột: sảnh dài cửa sổ (trái-trước) + sảnh mái chạm (trước)
    for k, (rect, roof) in enumerate(lay.LEFT_HALLS):
        Gh = Geo()
        pillared_hall(Gh, *rect, lay.Z_LEFT, 2.8, roof=roof)
        Gh.build(ctx, f"{P}_mandapa_{2 + k}", parent, uv=0.3)
    # 1 chòi góc lan can
    cx, cy = lay.LEFT_KIOSK
    Gk = Geo()
    chhatri(Gk, cx, cy, lay.Z_LEFT, 1.6, 1.4, roof="spire")
    Gk.build(ctx, f"{P}_chhatri_7", parent, uv=0.3)


def build_lower_shrine(ctx, parent):
    X0, Y0, X1, Y1 = lay.LOWER_RECT
    G = Geo()
    zb = zmin_rect(ctx, X0, Y0, X1, Y1) - 1.0
    molded_plinth(G, X0, Y0, X1, Y1, zb, lay.Z_LOWER)
    for pts, z, court in lay.court_rails():                        # khe lan can ở đầu F2 (2026-12-04)
        if court == "lower":
            balustrade(G, pts, z)
    G.build(ctx, f"{P}_lower_shrine_plinth_core", parent, uv=0.3)
    (tu, tv), (fu, fv), w_px = lay.LOWER_SHRINE
    x, y = lay.LOWER_SHRINE_C                                      # chiếu ngược pixel chân bệ ra (21,0; −10,8): dời vào giữa sân
    k = lay.px_per_m(x, y, lay.Z_LOWER)
    h = (fv - tv) / k
    src = load_sculpt(ctx, "e4br_shrine")
    link_copy(ctx, src, f"{P}_shikhara_11", parent, (x, y, lay.Z_LOWER - 0.1), 0.0, (h, h, h))


# ---------------- 7. thang zíc zắc (bám sống đá: lòng thang xẻ/đắp trong layout.stair_bed) ----------------

def flight(G, ctx, a, za, b, zb, width=2.4, step_h=0.3):
    """Một đoạn thang thẳng a→b (mặt bằng), bậc đá xám + 2 má lan can sa thạch có trụ búp; khối đỡ xuống tận địa hình."""
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    rz = math.atan2(by - ay, bx - ax)
    n = max(3, int(round((zb - za) / step_h)))
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = -uy, ux
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        cx, cy = ax + (bx - ax) * (t0 + t1) / 2, ay + (by - ay) * (t0 + t1) / 2
        ztop = za + (zb - za) * (i + 1) / n
        zg = min(zf(ctx, cx + nx * s, cy + ny * s) for s in (-width / 2, 0, width / 2)) - 0.6
        zbot = min(ztop - 0.35, zg)
        G.box((cx, cy, ztop - 0.15), (L / n + 0.03, width, 0.3), "step", rz=rz)
        on_court = any(lay._in_poly(np.array(cx), np.array(cy), lay._grow(poly, 1.0)) for poly in (lay.SUMMIT_POLY, lay.LEFT_POLY, lay.LOWER_POLY))
        # trên sân: khối xây sa thạch (concept: F5 mọc từ sân cụm trái); trên núi: lòng thang đá xám, chỉ hở ≤ 2 m (A4)
        G.box((cx, cy, (ztop - 0.3 + zbot) / 2), (L / n + 0.03, width + 0.3, max(0.05, ztop - 0.3 - zbot)), "sand" if on_court else "step", rz=rz)
        if not on_court:
            ctx.counts["stair_max_support"] = round(max(ctx.counts.get("stair_max_support", 0.0), ztop - zf(ctx, cx, cy)), 2)
    for side in (-1, 1):
        ox, oy = nx * side * (width / 2 + 0.2), ny * side * (width / 2 + 0.2)
        G.beam((ax + ox, ay + oy, za + 0.55), (bx + ox, by + oy, zb + 0.55), 0.34, 1.05, "sand")
        G.beam((ax + ox, ay + oy, za + 1.12), (bx + ox, by + oy, zb + 1.12), 0.42, 0.14, "carve")
        for t in (0.0, 0.5, 1.0):
            x, y, z = ax + ox + (bx - ax) * t, ay + oy + (by - ay) * t, za + (zb - za) * t
            G.box((x, y, z + 0.75), (0.48, 0.48, 1.4), "carve", rz=rz)
            G.lathe(Mloc(x, y, z + 1.45), [(0.2, 0), (0.23, 0.12), (0.12, 0.35), (0.15, 0.5), (0.0, 0.75)], 8, "sand")
    return n


def landing(G, ctx, c, z, size=3.4, open_sides=()):
    x, y = c
    zb = zmin_rect(ctx, x - size / 2, y - size / 2, x + size / 2, y + size / 2, n=3) - 0.8
    molded_plinth(G, x - size / 2, y - size / 2, x + size / 2, y + size / 2, zb, z, top="paving")


def build_stairs(ctx, parent):
    n_steps = 0
    for k, (a, za, b, zb) in enumerate(lay.flights()):
        G = Geo()
        n_steps += flight(G, ctx, a, za, b, zb)
        G.build(ctx, f"{P}_stair_flight_{k}_steps", parent, uv=0.4)
    for k, (c, z) in enumerate(lay.landings()):
        G = Geo()
        landing(G, ctx, c, z)
        G.build(ctx, f"{P}_stair_landing_{k}", parent, uv=0.4)
    # sân lát chân thang ở nền tuyết trước (trong mép sa bàn)
    x0, y0, x1, y1 = lay.STAIR_FOOT
    G = Geo()
    za = lay.flights()[0][1]
    molded_plinth(G, x0, y0, x1, y1, zmin_rect(ctx, x0, y0, x1, y1, n=3) - 0.6, za, cornice=False)
    G.build(ctx, f"{P}_stair_foot_court", parent, uv=0.4)
    ctx.counts["stair_steps"] = n_steps
