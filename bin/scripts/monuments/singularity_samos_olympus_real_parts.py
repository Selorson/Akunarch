"""
E5 `singularity-samos-olympus` — BẢN THẬT làm lại từ đầu (Claude, 2026-12-04). Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus.

Khớp góc hero `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e5_olympus_samos_real_hero.jpg`.
Bố cục + địa hình: `singularity_samos_olympus_real_layout.py`. Module cũ `singularity_samos_olympus_parts.py` (bản cơ khí còn dùng) KHÔNG đụng.

Toạ độ Blender Z-up, mét. X phải, Y vào sâu (trục điện), y = 0 = mép trước sa bàn, mặt biển z = 0.
- Khay bát giác 46×70 m: khối nước kín + viền khắc diềm Hy Lạp; núi đá cẩm thạch = lưới cao độ KÍN dựng từ vùng cao độ + tấm đá Voronoi.
- Kiến trúc dựng bằng code (cột rãnh, vòng cột exedra, rotunda 2 tầng, đại điện 6×10 cột + vòm vàng, thang, lan can),
  chi tiết hữu cơ bằng TRELLIS.2 (cổ thụ hoa tím trên bệ đá, tượng thần vàng — chuẩn bị ở `scratch\\redo\\e5_olympus_samos\\sculpt\\prep_sculpts.py`).
- Phù điêu trán tường: chính ảnh cắt từ concept (nắn phẳng) làm texture.
- Chống spoil (L2, L4): không Fiora, Tom, Zeus, Apollo, Pha, Diệt Thần Tiễn, cung tên, thuỷ thủ; tượng chỉ là tượng thần vô danh; thuyền trống.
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
import singularity_samos_olympus_real_layout as lay  # noqa: E402
from singularity_kyoto_sanctuary_real_parts import Geo, glassy, uv_box  # noqa: E402
from eldarin_sanctuary_village_real_parts import falls_curtain, falls_streak_material, emissive  # noqa: E402

SLUG = "singularity-samos-olympus"
SCULPT_DIR = Path(r"E:\Akunarch\projects") / SLUG / "parts"
P = "E5R"
GRID = 0.3


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    allow_missing_sculpts: bool = False
    rng: random.Random = field(default_factory=lambda: random.Random(9))
    bvh: object = None
    terrain: dict = field(default_factory=dict)
    counts: dict = field(default_factory=dict)
    landmarks: dict = field(default_factory=dict)
    sculpts: dict = field(default_factory=dict)
    tex_cache: dict = field(default_factory=dict)


# ---------------- vật liệu ----------------

def _tex_material(name, col, orm=None, normal=None, normal_strength=0.0, emit=None, emit_strength=0.0):
    """Vật liệu glTF từ mảng numpy (H, W, 3) tuyến tính."""
    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_basecolor.jpg")
    if orm is None:
        orm = np.stack([np.ones(col.shape[:2], np.float32), np.full(col.shape[:2], 0.5, np.float32), np.zeros(col.shape[:2], np.float32)], -1)
    if normal is None:
        normal = np.zeros_like(col)
        normal[..., 0], normal[..., 1], normal[..., 2] = 0.5, 0.5, 1.0
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(normal, kit.BAKED_DIR / f"{name}_normal.jpg", is_data=True)
    ei = kit.save_np_img(emit, kit.BAKED_DIR / f"{name}_emit.jpg") if emit is not None else None
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=normal_strength, emit_img=ei, emit_strength=emit_strength)


def load_png(name):
    """Texture dựng sẵn bởi `scratch\redo\e5_olympus_samos\make_tex.py` (PIL không có trong Blender) → mảng tuyến tính (H, W, 3)."""
    path = SCULPT_DIR / f"{name}.png"
    if not path.is_file():
        raise FileNotFoundError(f"Thiếu texture dựng sẵn: {path}")
    img = bpy.data.images.load(str(path), check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[..., :3].copy()


def falls_blue_material(name):
    """Nước thác xanh ngọc đậm (như concept): sọc dọc xanh azure + trắng sủi ở đỉnh sọc."""
    res = 512
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / res
    tau = 2 * math.pi
    rng = np.random.default_rng(11)
    streak = np.zeros_like(x)
    for k in range(1, 18):
        ph, ph2 = rng.uniform(0, tau, 2)
        streak += (1.0 / k ** 0.7) * np.sin(tau * k * x + ph + 0.35 * np.sin(tau * y + ph2))
    streak = (streak - streak.min()) / (np.ptp(streak) + 1e-6)
    deep = np.array((0.03, 0.30, 0.70), np.float32)
    light = np.array((0.22, 0.72, 0.95), np.float32)
    white = np.array((0.90, 0.97, 1.0), np.float32)
    mid = np.clip(streak / 0.6, 0, 1)[..., None]
    foam = np.clip((streak - 0.55) / 0.35, 0, 1) ** 1.2
    col = (deep[None, None] * (1 - mid) + light[None, None] * mid) * (1 - 0.7 * foam[..., None]) + white[None, None] * (0.7 * foam[..., None])
    orm = np.stack([np.ones_like(x), 0.18 + 0.25 * foam, np.zeros_like(x)], -1)
    gx = (np.roll(streak, -1, 1) - np.roll(streak, 1, 1)) * 2.5
    n = np.stack([-gx, np.zeros_like(gx), np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_basecolor.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * n, kit.BAKED_DIR / f"{name}_normal.jpg", is_data=True)
    ei = kit.save_np_img(light[None, None] * (0.18 + 0.4 * foam[..., None]), kit.BAKED_DIR / f"{name}_emit.jpg")
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.8, emit_img=ei, emit_strength=0.5)


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    m = {
        # đá núi cẩm thạch: kem ấm, trắng, xám lam, xám đậm (mảng chen nhau như concept)
        "rock_cream": ph(f"{P}_rock_cream", "cliff_side", base_override_linear=(0.80, 0.73, 0.60), contrast=1.3, ao_strength=0.55, normal_strength=1.7, res=1024),
        "rock_white": ph(f"{P}_rock_white", "rock_face_03", base_override_linear=(0.80, 0.79, 0.76), contrast=1.3, ao_strength=0.6, normal_strength=1.6, res=1024),
        "rock_gray": ph(f"{P}_rock_gray", "cliff_side", base_override_linear=(0.52, 0.53, 0.57), contrast=1.5, ao_strength=0.7, normal_strength=1.8, res=1024),
        "rock_dark": ph(f"{P}_rock_dark", "rock_face_03", base_override_linear=(0.26, 0.26, 0.29), contrast=1.4, ao_strength=0.75, normal_strength=1.6, res=512),
        # kiến trúc cẩm thạch
        "marble": ph(f"{P}_marble", "marble_01", base_override_linear=(0.80, 0.79, 0.76), contrast=0.9, ao_strength=0.4, normal_strength=0.5, res=1024),
        "marble_warm": ph(f"{P}_marble_warm", "marble_01", base_override_linear=(0.84, 0.80, 0.72), contrast=0.9, ao_strength=0.4, normal_strength=0.5, res=512),
        "marble_shadow": ph(f"{P}_marble_shadow", "marble_01", base_override_linear=(0.52, 0.52, 0.52), contrast=0.9, ao_strength=0.5, res=512),
        "paving": ph(f"{P}_paving", "large_sandstone_blocks_01", base_override_linear=(0.80, 0.78, 0.72), contrast=0.8, ao_strength=0.4, normal_strength=0.8, res=1024),
        "step": ph(f"{P}_step", "marble_01", base_override_linear=(0.74, 0.74, 0.72), contrast=1.0, ao_strength=0.5, normal_strength=0.6, res=512),
        "roof": ph(f"{P}_roof_panel", "grey_roof_tiles_02", base_override_linear=(0.66, 0.67, 0.70), contrast=0.9, rough_scale=0.7, normal_strength=0.8, res=1024),
        "roof_band": ph(f"{P}_roof_band", "old_stone_wall_02", base_override_linear=(0.70, 0.70, 0.70), contrast=0.7, normal_strength=0.9, res=1024),
        "silver_dome": ph(f"{P}_silver_dome", "marble_01", base_override_linear=(0.62, 0.64, 0.68), contrast=0.8, rough_scale=0.7, res=1024),
        "gold": ph(f"{P}_gold", "metal_plate_02", base_override_linear=(0.82, 0.58, 0.20), metallic=0.9, rough_scale=0.4, contrast=1.1, res=512),
        "gold_dome": ph(f"{P}_gold_dome", "metal_plate_02", base_override_linear=(0.90, 0.66, 0.24), metallic=0.92, rough_scale=0.34, contrast=1.5, normal_strength=1.2, res=1024),
        "bronze": ph(f"{P}_bronze", "rusty_metal_03", base_override_linear=(0.50, 0.30, 0.09), metallic=0.6, rough_scale=0.9, contrast=1.3, res=512),
        "iron_dark": ph(f"{P}_dark_opening", "fine_grained_wood", base_override_linear=(0.05, 0.04, 0.035), contrast=1.0, res=256),
        "lattice": ph(f"{P}_gold_lattice", "metal_plate_02", base_override_linear=(0.52, 0.36, 0.13), metallic=0.7, rough_scale=0.5, res=256),
        "wood": ph(f"{P}_hull_wood", "brown_planks_03", base_override_linear=(0.34, 0.18, 0.08), contrast=1.2, res=512),
        "wood_light": ph(f"{P}_deck_wood", "brown_planks_03", base_override_linear=(0.52, 0.34, 0.17), contrast=1.2, res=512),
        "sail": ph(f"{P}_sail", "painted_plaster_wall", base_override_linear=(0.80, 0.77, 0.68), contrast=0.5, res=256),
        "flame": emissive(ph(f"{P}_flame", "painted_plaster_wall", base_override_linear=(0.8, 0.22, 0.02), contrast=0.4, res=256), (1.0, 0.22, 0.0), 1.6),
        "water": kit.build_rippled_water_material(f"{P}_water", deep_rgb=(0.0, 0.26, 0.46), shallow_rgb=(0.02, 0.58, 0.78),
                                                  caustic_rgb=(0.25, 0.80, 0.95), roughness=0.04, emit_strength=0.34),
        "water_cut": glassy(kit.build_rippled_water_material(f"{P}_water_cut", deep_rgb=(0.03, 0.42, 0.58), shallow_rgb=(0.10, 0.66, 0.78),
                                                             caustic_rgb=(0.45, 0.90, 0.96), roughness=0.04, emit_strength=0.10), 0.85),
        "pool": kit.build_rippled_water_material(f"{P}_pool", deep_rgb=(0.05, 0.42, 0.55), shallow_rgb=(0.18, 0.70, 0.78),
                                                 caustic_rgb=(0.55, 0.93, 0.95), roughness=0.05, emit_strength=0.2),
        "falls_streak": falls_blue_material(f"{P}_falls_blue"),
        "foam": kit.build_rippled_water_material(f"{P}_foam", deep_rgb=(0.78, 0.92, 0.95), shallow_rgb=(0.95, 0.99, 1.0),
                                                 caustic_rgb=(1.0, 1.0, 1.0), roughness=0.4, emit_strength=0.2),
        "meander_rim": _tex_material(f"{P}_meander_rim", load_png("e5r_meander_rim")),
        "meander_gold": _tex_material(f"{P}_meander_gold", load_png("e5r_meander_gold")),
        "mosaic": _tex_material(f"{P}_mosaic", load_png("e5r_mosaic")),
        "pediment": _tex_material(f"{P}_pediment", load_png("e5r_pediment")),
    }
    return m


# ---------------- tiện ích ----------------

def zf(ctx, x, y, default=0.0):
    """Cao độ mặt núi (raycast lưới địa hình)."""
    hit = ctx.bvh.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else default


def Mloc(x, y, z, rz=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z")


def group(ctx, name, parent=None):
    e = kit.create_part_empty(ctx.scene, name)
    e.rotation_mode = "XYZ"
    if parent is not None:
        e.parent = parent
    return e


def link_copy(ctx, src, name, parent, loc, rz, scale):
    o = src.copy()
    o.name = name
    o.rotation_mode = "XYZ"
    o.location, o.rotation_euler, o.scale = loc, (0, 0, rz), scale
    o.parent = parent
    ctx.scene.collection.objects.link(o)
    return o


def poly_area(pts):
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))


def offset_poly(pts, d):
    """Dời đa giác (CCW) ra ngoài d mét (miter)."""
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        e1, e2 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n1, n2 = Vector((e1.y, -e1.x)), Vector((e2.y, -e2.x))
        m = (n1 + n2).normalized()
        out.append((p1 + m * (d / max(0.3, m.dot(n1)))))
    return [(v.x, v.y) for v in out]


def band_object(ctx, name, parent, pts, z0, z1, mat, tile_len, thick=0.18, closed=True, lift_out=0.0, top_mat=None, uvflip=False):
    """Dải tường thẳng đứng dọc đường gấp `pts` (XY) từ z0 đến z1, dày `thick` (mặt ngoài + mặt trên + mặt trong), UV theo chiều dài
    (u = s / tile_len, v = (z − z0)/(z1 − z0)) để diềm chìa khoá chạy đúng. Hướng ngoài = bên phải khi đi dọc tuyến (CCW → ra ngoài)."""
    top_mat = top_mat or mat
    G = Geo()
    n = len(pts)
    seg = n if closed else n - 1
    out_pts = []
    for i in range(n):
        p0 = Vector(pts[i - 1] if (closed or i > 0) else pts[i])
        p1 = Vector(pts[i])
        p2 = Vector(pts[(i + 1) % n] if (closed or i < n - 1) else pts[i])
        e1, e2 = (p1 - p0), (p2 - p1)
        e1 = e1.normalized() if e1.length > 1e-9 else e2.normalized()
        e2 = e2.normalized() if e2.length > 1e-9 else e1
        n1, n2 = Vector((e1.y, -e1.x)), Vector((e2.y, -e2.x))
        m = (n1 + n2)
        m = m.normalized() if m.length > 1e-6 else n1
        k = 1.0 / max(0.35, m.dot(n1))
        out_pts.append((p1 + m * (lift_out * k), p1 + m * ((lift_out - thick) * k)))
    ring_o = [(Vector((a.x, a.y, z0)), Vector((a.x, a.y, z1))) for a, _ in out_pts]
    ring_i = [(Vector((b.x, b.y, z0)), Vector((b.x, b.y, z1))) for _, b in out_pts]
    vo = [(G.bm.verts.new(a), G.bm.verts.new(b)) for a, b in ring_o]
    vi = [(G.bm.verts.new(a), G.bm.verts.new(b)) for a, b in ring_i]
    lens = [0.0]
    for i in range(seg):
        a, b = out_pts[i][0], out_pts[(i + 1) % n][0]
        lens.append(lens[-1] + math.hypot(b.x - a.x, b.y - a.y))
    for i in range(seg):
        j = (i + 1) % n
        G.face([vo[i][0], vo[j][0], vo[j][1], vo[i][1]], mat)                      # ngoài
        G.face([vi[i][1], vi[j][1], vi[j][0], vi[i][0]], mat)                      # trong
        G.face([vo[i][1], vo[j][1], vi[j][1], vi[i][1]], top_mat)                  # trên
        G.face([vi[i][0], vi[j][0], vo[j][0], vo[i][0]], mat)                      # dưới
    if not closed:
        G.face([vi[0][0], vo[0][0], vo[0][1], vi[0][1]], mat)
        G.face([vo[-1][0], vi[-1][0], vi[-1][1], vo[-1][1]], mat)
    ob = G.build(ctx, name, parent, uv=0.3)
    # UV: mặt ngoài/trong theo (chiều dài, cao)
    me = ob.data
    uv = me.uv_layers.active.data
    H = max(z1 - z0, 1e-6)
    mats_ix = {m_.name: i for i, m_ in enumerate(me.materials)}
    for poly in me.polygons:
        if abs(poly.normal.z) > 0.5:
            continue
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            # tìm chỉ số đoạn gần nhất (theo điểm tuyến)
            best, bi = 1e9, 0
            for i, (a, _) in enumerate(out_pts):
                d = (a.x - co.x) ** 2 + (a.y - co.y) ** 2
                if d < best:
                    best, bi = d, i
            sloc = lens[bi % len(lens)] if bi < len(lens) else lens[-1]
            uv[li].uv = (sloc / tile_len, (co.z - z0) / H)
    return ob


def prism_poly(G, poly, z0, z1, mat, top_mat=None, side_mat=None):
    """Lăng trụ đứng KÍN trên đa giác lồi/lõm (CCW) — dùng bmesh.triangulate cho nắp."""
    n = len(poly)
    lo = [G.bm.verts.new((x, y, z0)) for x, y in poly]
    hi = [G.bm.verts.new((x, y, z1)) for x, y in poly]
    G.face(list(reversed(lo)), mat)
    G.face(hi, top_mat or mat)
    for i in range(n):
        j = (i + 1) % n
        G.face([lo[i], lo[j], hi[j], hi[i]], side_mat or mat)


# ---------------- 1. khay + biển ----------------

def build_sea(ctx, parent):
    """Khay bát giác: khối nước kín (mặt trên sóng nhẹ, mặt cắt trong như kính) + viền chìa khoá Hy Lạp dưới đáy."""
    G = Geo()
    prism_poly(G, lay.TRAY, lay.Z_WATER_BOT, lay.Z_SEA, "water", top_mat="water", side_mat="water_cut")
    sea = G.build(ctx, f"{P}_sea_water", parent, uv=0.12)
    # viền khắc diềm (dải kín dưới khối nước)
    rim_pts = offset_poly(lay.TRAY, 0.10)
    Gr = Geo()
    prism_poly(Gr, rim_pts, lay.Z_TRAY_BOT, lay.Z_WATER_BOT, "marble_shadow")
    Gr.build(ctx, f"{P}_tray_base", parent, uv=0.3)
    band_object(ctx, f"{P}_tray_rim_band", parent, rim_pts, lay.Z_TRAY_BOT + 0.05, lay.Z_WATER_BOT - 0.05, "meander_rim", tile_len=4.0 * 0.95, thick=0.05,
                lift_out=0.06)
    return sea


# ---------------- 2. núi (khối KÍN theo lưới cao độ) ----------------

def _hash01(a):
    s = math.sin(a * 12.9898 + 78.233) * 43758.5453
    return s - math.floor(s)


def build_mountain(ctx, parent):
    """Lưới KÍN: mặt trên theo `lay.terrain_grid` + váy xuống đáy khay ở mọi mép (ô Z > 0). Vật liệu theo ô: sàn → cẩm thạch lát,
    vách → đá kem / trắng / xám theo tấm Voronoi và độ dốc."""
    T = lay.terrain_grid(GRID)
    ctx.terrain = T
    xs, ys, Z, floor, plate, slope = T["xs"], T["ys"], T["Z"], T["floor"], T["plate"], T["slope"]
    ny, nx = Z.shape[0] - 1, Z.shape[1] - 1
    inc = np.zeros((ny, nx), bool)
    for dj in (0, 1):
        for di in (0, 1):
            inc |= Z[dj:dj + ny, di:di + nx] > 0.03
    G = Geo()
    bm = G.bm
    vid = {}

    def V(i, j):
        k = (i, j)
        if k not in vid:
            vid[k] = bm.verts.new((xs[i], ys[j], float(Z[j, i])))
        return vid[k]

    n_rock = 0
    for j in range(ny):
        for i in range(nx):
            if not inc[j, i]:
                continue
            fl = floor[j, i] and floor[j + 1, i] and floor[j, i + 1] and floor[j + 1, i + 1]
            if fl:
                mat = "paving"
            else:
                pid = int(plate[j, i])
                r = _hash01(pid)
                sl = float(slope[j, i])
                tone = float(T["tone"][j, i])
                if float(T["groove"][j, i]) > 0.5:
                    mat = "rock_gray"               # đường nứt giữa các tấm (bóng)
                elif sl > 1.5 and r > 0.93:
                    mat = "rock_dark"
                elif tone > 0.42:
                    mat = "rock_cream"
                else:
                    mat = "rock_white"
                n_rock += 1
            G.face([V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)], mat)
    # váy: cạnh ô nằm ở biên vùng núi → xuống đáy khay
    zb = lay.Z_WATER_BOT
    for j in range(ny):
        for i in range(nx):
            if not inc[j, i]:
                continue
            for (di, dj, a, b) in ((0, -1, (i, j), (i + 1, j)), (1, 0, (i + 1, j), (i + 1, j + 1)), (0, 1, (i + 1, j + 1), (i, j + 1)), (-1, 0, (i, j + 1), (i, j))):
                ni_, nj_ = i + di, j + dj
                outside = ni_ < 0 or nj_ < 0 or ni_ >= nx or nj_ >= ny or not inc[nj_, ni_]
                if not outside:
                    continue
                va, vb = V(*a), V(*b)
                la = bm.verts.new((va.co.x, va.co.y, zb))
                lb = bm.verts.new((vb.co.x, vb.co.y, zb))
                G.face([va, la, lb, vb], "rock_gray")
    ob = G.build(ctx, f"{P}_mountain", parent, uv=0.16)
    bpy.context.view_layer.update()
    bm2 = bmesh.new()
    bm2.from_mesh(ob.data)
    bm2.transform(ob.matrix_world)
    ctx.bvh = BVHTree.FromBMesh(bm2)
    bm2.free()
    ctx.counts["rock_cells"] = n_rock
    ctx.counts["z_max"] = round(float(Z.max()), 2)
    return ob


# ---------------- 3. cột, vòm, vòm sườn (dùng chung) ----------------

def fluted_column(G, cx, cy, z0, h, r, mat="marble", cap_mat=None, flutes=12, seg=12):
    """Cột rãnh Hy Lạp: chân bậc, thân 2×flutes mặt (rãnh/gờ xen kẽ, thon nhẹ), đầu cột loe + bàn đỉnh vuông."""
    cap_mat = cap_mat or mat
    M = Matrix.Translation((cx, cy, z0))
    G.lathe(M, [(1.28 * r, 0.0), (1.28 * r, 0.045 * h), (1.12 * r, 0.06 * h), (1.04 * r, 0.085 * h)], seg, mat)
    n = flutes * 2
    k_rings = 6
    rings = []
    for q in range(k_rings + 1):
        t = q / k_rings
        zz = 0.085 * h + 0.775 * h * t
        rs = r * (1.0 - 0.12 * t + 0.035 * math.sin(math.pi * t))
        rings.append([G.bm.verts.new(M @ Vector((rs * (1.0 if k % 2 == 0 else 0.9) * math.cos(2 * math.pi * k / n),
                                                 rs * (1.0 if k % 2 == 0 else 0.9) * math.sin(2 * math.pi * k / n), zz))) for k in range(n)])
    for ra, rb in zip(rings, rings[1:]):
        for k in range(n):
            kn = (k + 1) % n
            G.face([ra[k], ra[kn], rb[kn], rb[k]], mat)
    G.lathe(M, [(0.9 * r, 0.86 * h), (1.1 * r, 0.9 * h), (1.3 * r, 0.935 * h), (1.38 * r, 0.955 * h)], seg, cap_mat)
    G.box((cx, cy, z0 + 0.975 * h), (2.9 * r, 2.9 * r, 0.05 * h), cap_mat)


def ribbed_dome(G, M, R, H, mat, rib_mat, n_ribs=16, rib_w=0.3, rib_lift=0.09, rings=14, seg=64, top_cap=True):
    """Vòm bán elip KÍN + n sườn nổi (dải gờ bám mặt vòm, hẹp dần lên đỉnh)."""
    angs = np.linspace(0.0, math.pi / 2 * (0.985 if top_cap else 1.0), rings)
    prof = [(R * math.cos(a), H * math.sin(a)) for a in angs]
    G.lathe(M, prof, seg, mat)
    for k in range(n_ribs):
        ak = 2 * math.pi * k / n_ribs
        ca, sa = math.cos(ak), math.sin(ak)
        pts = []
        for (r_, z_) in prof[1:]:
            nrm = Vector((r_ * ca / R ** 2, r_ * sa / R ** 2, z_ / H ** 2)).normalized()
            w = rib_w * max(0.18, r_ / R) / 2
            tang = Vector((-sa, ca, 0))
            c = Vector((r_ * ca, r_ * sa, z_))
            pts.append((c - tang * w, c + tang * w, nrm))
        for (bl, br, nrm), (bl2, br2, nrm2) in zip(pts, pts[1:]):
            tl, tr, tl2, tr2 = bl + nrm * rib_lift, br + nrm * rib_lift, bl2 + nrm2 * rib_lift, br2 + nrm2 * rib_lift
            v = [G.bm.verts.new(M @ p) for p in (bl, br, br2, bl2, tl, tr, tr2, tl2)]
            G.face([v[4], v[5], v[6], v[7]], rib_mat)
            G.face([v[0], v[4], v[7], v[3]], rib_mat)
            G.face([v[5], v[1], v[2], v[6]], rib_mat)


def radial_box(G, c, r, ang, z, w_tan, w_rad, h, mat, cut=0.0):
    x, y = c[0] + r * math.cos(ang), c[1] + r * math.sin(ang)
    G.box((x, y, z + h / 2), (w_tan, w_rad, h), mat, rz=ang - math.pi / 2, c=cut)


def arch_panel(G, c, r, ang, z0, w, h, frame, inner, depth=0.1, frame_w=0.16, n_arc=8):
    """Cửa/cửa sổ vòm cuốn áp mặt trụ: khung (mat `frame`) + mặt trong (mat `inner`), đặt tại bán kính r theo hướng ang."""
    rad = Vector((math.cos(ang), math.sin(ang), 0))
    tan = Vector((-math.sin(ang), math.cos(ang), 0))
    origin = Vector((c[0], c[1], 0)) + rad * r

    def outline(hw, hh):
        pts = [(-hw, 0.0), (hw, 0.0), (hw, hh - hw)]
        pts += [(hw * math.cos(math.pi * i / n_arc), hh - hw + hw * math.sin(math.pi * i / n_arc)) for i in range(1, n_arc)]
        pts += [(-hw, hh - hw)]
        return [origin + tan * u + Vector((0, 0, z0 + v)) for u, v in pts]

    for hw, hh, dd, mt in ((w / 2 + frame_w, h + frame_w, depth * 0.5, frame), (w / 2, h, depth, inner)):
        poly = outline(hw, hh)
        verts = [G.bm.verts.new(p + rad * dd) for p in poly]
        G.face(verts, mt)


def union_boundary(discs, step=0.25):
    """Đường biên (CCW) của hợp các đĩa [(tâm, r)]: lấy điểm trên mỗi vòng không nằm trong đĩa khác rồi nối láng giềng gần nhất."""
    pts = []
    for c, r in discs:
        n = max(24, int(2 * math.pi * r / step))
        for k in range(n):
            a = 2 * math.pi * k / n
            p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
            if all(math.hypot(p[0] - c2[0], p[1] - c2[1]) >= r2 - 1e-6 for c2, r2 in discs if (c2, r2) != (c, r)):
                pts.append(p)
    order = [pts.pop(0)]
    while pts:
        lx, ly = order[-1]
        j = min(range(len(pts)), key=lambda i: (pts[i][0] - lx) ** 2 + (pts[i][1] - ly) ** 2)
        order.append(pts.pop(j))
    if poly_area(order) < 0:
        order.reverse()
    return order


def _split_gaps(pts, gaps):
    """Cắt tuyến kín `pts` thành các đoạn hở, bỏ các điểm nằm trong vòng khoét (x, y, r)."""
    keep = [not any(math.hypot(x - gx, y - gy) <= gr for gx, gy, gr in gaps) for x, y in pts]
    if all(keep):
        return [pts], True
    n = len(pts)
    start = next(i for i in range(n) if not keep[i])           # điểm bị bỏ đầu tiên
    runs, cur = [], []
    for k in range(1, n + 1):
        i = (start + k) % n
        if keep[i]:
            cur.append(pts[i])
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return [r for r in runs if len(r) >= 2], False


def cornice(ctx, name, parent, pts, z, tile_h=1.05, gaps=()):
    """Cornice sân: dải chìa khoá vàng (ôm vách) + gờ vàng + mặt bậc cẩm thạch trên; `gaps` khoét lối cho thang cắt qua mép."""
    segs, closed = _split_gaps(pts, gaps) if gaps else ([pts], True)
    for k, seg in enumerate(segs):
        sfx = "" if closed else f"_{k}"
        band_object(ctx, f"{name}_meander{sfx}", parent, seg, z - 1.0, z + 0.05, "meander_gold", tile_len=4.0 * tile_h, thick=0.5, lift_out=0.30, closed=closed)
        band_object(ctx, f"{name}_gold_lip{sfx}", parent, seg, z + 0.05, z + 0.20, "gold", tile_len=3.0, thick=0.5, lift_out=0.36, top_mat="gold", closed=closed)
        band_object(ctx, f"{name}_coping{sfx}", parent, seg, z + 0.20, z + 0.40, "marble", tile_len=3.0, thick=0.4, lift_out=0.25, top_mat="marble", closed=closed)


def disc_uv_object(ctx, name, parent, c, R, z, mat, n=96):
    G = Geo()
    ctr = G.bm.verts.new((c[0], c[1], z))
    ring = [G.bm.verts.new((c[0] + R * math.cos(2 * math.pi * k / n), c[1] + R * math.sin(2 * math.pi * k / n), z)) for k in range(n)]
    for k in range(n):
        G.face([ctr, ring[k], ring[(k + 1) % n]], mat)
    ob = G.build(ctx, name, parent, uv=0.1)
    uv = ob.data.uv_layers.active.data
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            co = ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv[li].uv = (0.5 + (co.x - c[0]) / (2 * R), 0.5 + (co.y - c[1]) / (2 * R))
    return ob


def load_sculpt(ctx, stem):
    """Nạp 1 lần mảnh TRELLIS đã chuẩn bị (cao 1, gốc giữa đáy), ẩn khỏi cảnh."""
    if stem in ctx.sculpts:
        return ctx.sculpts[stem]
    path = SCULPT_DIR / f"{stem}.glb"
    if not path.is_file():
        if not ctx.allow_missing_sculpts:
            raise FileNotFoundError(f"Thiếu chi tiết nặn TRELLIS: {path}")
        G = Geo()
        G.lathe(Matrix(), [(0.2, 0.0), (0.12, 0.6), (0.2, 0.8), (0.0, 1.0)], 8, "gold")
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
                m.name = f"{P}_{stem}_baked"
    ob.data.name = f"{P}_{stem}_mesh"
    if ob.name in ctx.scene.collection.objects:
        ctx.scene.collection.objects.unlink(ob)
    ctx.sculpts[stem] = ob
    return ob


def pick_stem(wanted, fallback="e5r_statue"):
    """Mẫu TRELLIS mong muốn nếu đã có trong `parts\\`, chưa có thì dùng mẫu tượng thần cũ (anh 2026-12-04: nữ thần + nhóm đài phun chờ ảnh Antigravity)."""
    return wanted if (SCULPT_DIR / f"{wanted}.glb").is_file() else fallback


def place_statue(ctx, name, parent, x, y, z, h, rz, stem="e5r_statue", center_base=False):
    """Tượng vàng (mẫu cao 1 → h m), mặt trước −Y cục bộ quay theo rz; `center_base` dịch bù để tâm đế vuông trùng khít tâm bệ đá."""
    src = load_sculpt(ctx, stem)
    dx = dy = 0.0
    if center_base:
        me = src.data
        a = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", a)
        V = a.reshape(-1, 3)
        base = V[V[:, 2] < 0.06][:, :2]
        if len(base):
            c_, s_ = math.cos(rz), math.sin(rz)
            rx = base[:, 0] * c_ - base[:, 1] * s_
            ry = base[:, 0] * s_ + base[:, 1] * c_
            dx = -0.5 * float(rx.min() + rx.max()) * h
            dy = -0.5 * float(ry.min() + ry.max()) * h
    ob = link_copy(ctx, src, name, parent, (x + dx, y + dy, z), rz, (h, h, h))
    ctx.counts.setdefault("statue_stems", {})[name] = stem
    return ob


# ---------------- 4. sân exedra, đài phun ----------------

def build_plaza(ctx, parent):
    """Sân tròn exedra R 11,6 + thùy đài phun + cornice vàng ôm hợp (sân, thùy, thềm rotunda); khảm Mặt Trời; vòng cột hình C có mái;
    đài phun nhiều bậc vàng + tượng thần vàng."""
    E = lay.PLAZA_C
    zP = lay.Z_PLAZA
    bnd = union_boundary([(lay.PLAZA_C, lay.PLAZA_R), (lay.LOBE_C, lay.LOBE_R), (lay.ROT_C, lay.ROT_TERRACE_R), (lay.EXIT_C, lay.EXIT_R)])
    cornice(ctx, f"{P}_plaza_cornice", parent, bnd, zP, gaps=[(lay.STAIR_LEFT["x"], 27.4, 2.7), (lay.STAIR_RIGHT["x"], 20.3, 2.7)])
    disc_uv_object(ctx, f"{P}_mosaic", parent, E, 8.8, zP + 0.04, "mosaic")
    # ---- vòng cột hình C ----
    a0, a1 = lay.EX_A0, lay.EX_A1
    na = 72
    A = lambda r, k, rev=False: (E[0] + r * math.cos(a0 + (a1 - a0) * ((na - k) if rev else k) / na), E[1] + r * math.sin(a0 + (a1 - a0) * ((na - k) if rev else k) / na))  # noqa: E731
    outer = [A(lay.EX_R_OUT, k) for k in range(na + 1)]
    inner = [A(lay.EX_R_IN, k) for k in range(na + 1)]
    z_roof = lay.EX_ROOF_Z
    z_arch = zP + lay.EX_COL_H + 0.15
    G = Geo()
    arc_band_solid(G, outer, inner, z_arch, z_roof, "roof_band", "marble")
    arc_band_solid(G, [A(lay.EX_R_OUT + 0.12, k) for k in range(na + 1)], [A(lay.EX_R_IN - 0.12, k) for k in range(na + 1)], z_arch - 0.35, z_arch, "gold", "gold")
    G.build(ctx, f"{P}_exedra_roof", parent, uv=0.35)
    Gc = Geo()
    n = lay.N_EX_COLS
    for k in range(n):
        a = a0 + (a1 - a0) * k / (n - 1)
        x, y = E[0] + lay.EX_R_COL * math.cos(a), E[1] + lay.EX_R_COL * math.sin(a)
        fluted_column(Gc, x, y, zP, lay.EX_COL_H, 0.26, "marble", flutes=8, seg=10)
    for a in (a0, a1):
        radial_box(Gc, E, lay.EX_R_COL, a, zP, 1.0, 1.0, lay.EX_COL_H + 0.15, "marble", cut=0.05)
    Gc.build(ctx, f"{P}_exedra_columns", parent, uv=0.4)
    ctx.counts["exedra_columns"] = n
    # ---- đài phun ----
    L = lay.LOBE_C
    Gf = Geo()
    Gf.lathe(Matrix.Translation((L[0], L[1], zP)), [(3.55, 0.0), (3.55, 0.75), (3.2, 0.8), (3.2, 0.72)], 40, "marble", cap=False)
    Gf.lathe(Matrix.Translation((L[0], L[1], zP)), [(3.2, 0.72), (3.2, 0.5), (0.0, 0.5)], 40, "pool")
    Gf.lathe(Matrix.Translation((L[0], L[1], zP)), [(3.55, 0.78), (3.7, 0.82), (3.7, 0.92), (3.35, 0.95)], 40, "gold", cap=False)
    Gf.lathe(Matrix.Translation((L[0], L[1], zP + 0.5)), [(1.85, 0.0), (1.85, 0.28), (1.68, 0.34), (1.68, 0.45), (0.0, 0.45)], 36, "marble_warm")
    Gf.lathe(Matrix.Translation((L[0], L[1], zP + 0.90)), [(1.68, 0.0), (1.74, 0.03), (1.74, 0.08), (1.60, 0.10), (0.0, 0.10)], 36, "gold")
    Gf.build(ctx, f"{P}_fountain", parent, uv=0.3, smooth=True)
    place_statue(ctx, f"{P}_statue_fountain", parent, L[0], L[1], zP + 1.0, 4.3, math.radians(-148), stem=pick_stem("e5r_fountain_group"))
    ctx.landmarks["plaza_center_floor"] = (E[0], E[1], zP)
    ctx.landmarks["fountain_top"] = (L[0], L[1], zP + 5.3)
    ctx.landmarks["exedra_roof_back"] = (E[0] + lay.EX_R_OUT * math.cos(math.radians(127)), E[1] + lay.EX_R_OUT * math.sin(math.radians(127)), z_roof)
    ctx.counts["plaza_cornice_pts"] = len(bnd)


# ---------------- 5. rotunda trái ----------------

def build_rotunda(ctx, parent):
    c = lay.ROT_C
    z0 = lay.ROT_Z0
    R = lay.ROT_DRUM_R
    G = Geo()
    n_bay = 10
    z1 = z0 + lay.ROT_LOWER_H
    M = Matrix.Translation((c[0], c[1], 0))
    G.cyl(M, R + 0.4, R + 0.4, z0, z0 + 0.5, 48, "marble")
    G.cyl(M, R, R, z0 + 0.5, z1, 48, "marble_warm")
    for k in range(n_bay):
        ang = 2 * math.pi * (k + 0.5) / n_bay
        arch_panel(G, c, R + 0.02, ang, z0 + 0.7, 1.55, lay.ROT_LOWER_H - 1.9, "marble", "lattice", depth=0.12)
        radial_box(G, c, R + 0.04, 2 * math.pi * k / n_bay, z0 + 0.5, 0.55, 0.42, lay.ROT_LOWER_H - 0.5, "marble", cut=0.04)
    G.lathe(M, [(R + 0.45, z1), (R + 0.45, z1 + 0.35), (R + 0.2, z1 + 0.45), (R, z1 + 0.5)], 48, "marble", cap=False)
    z2 = z1 + 0.7
    G.cyl(M, lay.ROT_LEDGE_R + 0.25, lay.ROT_LEDGE_R + 0.25, z1 + 0.5, z2, 48, "marble")
    Ru = lay.ROT_DRUM_R - 0.5
    z3 = z2 + lay.ROT_UPPER_H
    G.cyl(M, Ru, Ru, z2, z3, 48, "marble_warm")
    n_up = 14
    for k in range(n_up):
        ang = 2 * math.pi * (k + 0.5) / n_up
        arch_panel(G, c, Ru + 0.02, ang, z2 + 0.45, 0.85, lay.ROT_UPPER_H - 0.95, "marble", "lattice", depth=0.1, frame_w=0.1)
        radial_box(G, c, Ru + 0.03, 2 * math.pi * k / n_up, z2, 0.4, 0.3, lay.ROT_UPPER_H - 0.3, "marble", cut=0.03)
    G.lathe(M, [(Ru + 0.4, z3 - 0.25), (Ru + 0.4, z3 + 0.15), (Ru + 0.1, z3 + 0.25), (Ru - 0.2, z3 + 0.3)], 48, "marble", cap=False)
    G.build(ctx, f"{P}_rotunda_body", parent, uv=0.4)
    band_pts = [(c[0] + (R + 0.45) * math.cos(2 * math.pi * k / 64), c[1] + (R + 0.45) * math.sin(2 * math.pi * k / 64)) for k in range(64)]
    band_object(ctx, f"{P}_rotunda_band", parent, band_pts, z1 - 0.9, z1 - 0.05, "meander_gold", tile_len=4.0 * 0.85, thick=0.3, lift_out=0.05)
    Gd = Geo()
    Md = Matrix.Translation((c[0], c[1], z3 + 0.3))
    ribbed_dome(Gd, Md, lay.ROT_DOME_R - 0.1, lay.ROT_DOME_R * 0.9, "silver_dome", "marble", n_ribs=16, rib_w=0.4, rib_lift=0.12)
    zt = z3 + 0.3 + lay.ROT_DOME_R * 0.9
    Gd.lathe(Matrix.Translation((c[0], c[1], zt - 0.1)), [(1.05, 0.0), (1.05, 0.35), (0.85, 0.45)], 16, "marble")
    for k in range(8):
        a = 2 * math.pi * k / 8
        fluted_column(Gd, c[0] + 0.8 * math.cos(a), c[1] + 0.8 * math.sin(a), zt + 0.3, 1.25, 0.075, "marble", flutes=4, seg=6)
    Gd.lathe(Matrix.Translation((c[0], c[1], zt + 1.55)), [(1.0, 0.0), (1.0, 0.12), (0.8, 0.2), (0.7, 0.35), (0.3, 0.9), (0.0, 1.0)], 16, "silver_dome")
    Gd.lathe(Matrix.Translation((c[0], c[1], zt + 2.5)), [(0.07, 0.0), (0.05, 0.6)], 6, "gold")
    Gd.build(ctx, f"{P}_rotunda_dome", parent, uv=0.3)
    ctx.landmarks["rotunda_dome_top"] = (c[0], c[1], zt + 3.1)


def arc_band_solid(G, outer, inner, z0, z1, top_mat, side_mat):
    """Khối cung KÍN giữa 2 đường cung cùng số điểm (outer/inner theo cùng thứ tự góc): mặt trên, đáy, thành ngoài/trong, 2 mặt đầu."""
    n = len(outer) - 1
    vo0 = [G.bm.verts.new((x, y, z0)) for x, y in outer]
    vo1 = [G.bm.verts.new((x, y, z1)) for x, y in outer]
    vi0 = [G.bm.verts.new((x, y, z0)) for x, y in inner]
    vi1 = [G.bm.verts.new((x, y, z1)) for x, y in inner]
    for k in range(n):
        G.face([vo0[k], vo0[k + 1], vo1[k + 1], vo1[k]], side_mat)
        G.face([vi0[k + 1], vi0[k], vi1[k], vi1[k + 1]], side_mat)
        G.face([vo1[k], vo1[k + 1], vi1[k + 1], vi1[k]], top_mat)
        G.face([vo0[k + 1], vo0[k], vi0[k], vi0[k + 1]], side_mat)
    G.face([vo0[0], vo1[0], vi1[0], vi0[0]], side_mat)
    G.face([vo0[n], vi0[n], vi1[n], vo1[n]], side_mat)


# ---------------- 6. thang, lư lửa, tượng ----------------

def yz_prism(G, x0, x1, pts_yz, mat):
    """Lăng trụ: đa giác lồi trong mặt phẳng (y, z) đùn theo x từ x0 tới x1."""
    n = len(pts_yz)
    a = [G.bm.verts.new((x0, y, z)) for y, z in pts_yz]
    b = [G.bm.verts.new((x1, y, z)) for y, z in pts_yz]
    G.face(list(reversed(a)), mat)
    G.face(b, mat)
    for i in range(n):
        G.face([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]], mat)


def xz_prism(G, y0, y1, pts_xz, mat):
    """Lăng trụ: đa giác lồi trong mặt phẳng (x, z) đùn theo y từ y0 tới y1."""
    n = len(pts_xz)
    a = [G.bm.verts.new((x, y0, z)) for x, z in pts_xz]
    b = [G.bm.verts.new((x, y1, z)) for x, z in pts_xz]
    G.face(a, mat)
    G.face(list(reversed(b)), mat)
    for i in range(n):
        G.face([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]], mat)


def stair_z(sp, y):
    return sp["z0"] + (y - sp["y0"]) * (sp["z1"] - sp["z0"]) / (sp["y1"] - sp["y0"])


def build_one_stair(ctx, name, parent, sp, cheek=0.55, riser=0.29, top_pier=0.56, bot_pier=0.46, h_rail=0.88, solid_base=False):
    """Thang chạy dọc +Y: hai má thang kết thúc mượt vào trụ vuông ngang (top_pier / bot_pier), tuyệt đối không để mấu xiên lòi gây vấp."""
    x, y0, z0, y1, z1, w = sp["x"], sp["y0"], sp["z0"], sp["y1"], sp["z1"], sp["w"]
    n = max(4, round((z1 - z0) / riser))
    rise, run = (z1 - z0) / n, (y1 - y0) / n
    zb = z0 - 1.6
    zb_end = zb if solid_base else z1 - 1.6
    G = Geo()
    for i in range(n):
        ya = y0 + i * run
        top = z0 + (i + 1) * rise
        G.box((x, (ya + y1) / 2, (zb + top) / 2), (w, y1 - ya, top - zb), "step")
    for sgn in (-1, 1):
        xc = x + sgn * (w / 2 + cheek / 2)
        xa, xb = xc - cheek / 2, xc + cheek / 2
        pts = [(y0, zb), (y1, zb_end), (y1, z1 + h_rail - 0.12), (y0, z0 + h_rail - 0.12)]
        yz_prism(G, xa, xb, pts, "marble")
        pts2 = [(y0, z0 + h_rail - 0.12), (y1, z1 + h_rail - 0.12), (y1, z1 + h_rail), (y0, z0 + h_rail)]
        yz_prism(G, xa - 0.06, xb + 0.06, pts2, "marble_warm")
        if bot_pier > 0:
            pw = cheek + 0.12
            G.box((xc, y0 - bot_pier / 2, (zb + z0 + h_rail - 0.12) / 2), (pw, bot_pier, z0 + h_rail - 0.12 - zb), "marble")
            G.box((xc, y0 - bot_pier / 2, z0 + h_rail - 0.06), (pw + 0.10, bot_pier + 0.10, 0.12), "marble_warm")
        if top_pier > 0:
            pw = cheek + 0.20
            zb_t = z1 - 1.2
            G.box((xc, y1 + top_pier / 2, (zb_t + z1 + h_rail - 0.12) / 2), (pw, top_pier, z1 + h_rail - 0.12 - zb_t), "marble")
            G.box((xc, y1 + top_pier / 2, z1 + h_rail - 0.06), (pw + 0.12, top_pier + 0.12, 0.12), "marble_warm")
    ob = G.build(ctx, name, parent, uv=0.35)
    ctx.counts[f"{name}_steps"] = n
    return ob


def build_x_stair_down(ctx, name, parent, sp, cheek=0.55, riser=0.28, h_rail=0.88):
    """Thang chạy dọc +X đi XUỐNG từ x0 (cao z0) xuống x1 (thấp z1), dùng cho thang hông phải đại điện xuống sân cây thần."""
    y, x0, z0, x1, z1, w = sp["y"], sp["x0"], sp["z0"], sp["x1"], sp["z1"], sp["w"]
    n = max(4, round((z0 - z1) / riser))
    rise, run = (z0 - z1) / n, (x1 - x0) / n
    zb = z1 - 1.2
    G = Geo()
    for i in range(n):
        xb = x1 - i * run
        top = z1 + (i + 1) * rise
        G.box(((x0 + xb) / 2, y, (zb + top) / 2), (xb - x0, w, top - zb), "step")
    for sgn in (-1, 1):
        yc = y + sgn * (w / 2 + cheek / 2)
        ya, yb = yc - cheek / 2, yc + cheek / 2
        pts = [(x0, zb), (x1, zb), (x1, z1 + h_rail - 0.12), (x0, z0 + h_rail - 0.12)]
        xz_prism(G, ya, yb, pts, "marble")
        pts2 = [(x0, z0 + h_rail - 0.12), (x1, z1 + h_rail - 0.12), (x1, z1 + h_rail), (x0, z0 + h_rail)]
        xz_prism(G, ya - 0.06, yb + 0.06, pts2, "marble_warm")
        # trụ vuông phẳng đầu trên & chân dưới
        pw = cheek + 0.14
        G.box((x0 - 0.22, yc, (zb + z0 + h_rail - 0.12) / 2), (0.44, pw, z0 + h_rail - 0.12 - zb), "marble")
        G.box((x0 - 0.22, yc, z0 + h_rail - 0.06), (0.54, pw + 0.10, 0.12), "marble_warm")
        G.box((x1 + 0.28, yc, (zb + z1 + h_rail - 0.12) / 2), (0.56, pw, z1 + h_rail - 0.12 - zb), "marble")
        G.box((x1 + 0.28, yc, z1 + h_rail - 0.06), (0.66, pw + 0.10, 0.12), "marble_warm")
    ob = G.build(ctx, name, parent, uv=0.35)
    ctx.counts[f"{name}_steps"] = n
    return ob


def build_stairs(ctx, parent):
    build_one_stair(ctx, f"{P}_stair_central", parent, lay.STAIR_CENTRAL, cheek=0.70, top_pier=0.36, bot_pier=0.45)
    build_one_stair(ctx, f"{P}_stair_left", parent, lay.STAIR_LEFT, cheek=0.62, top_pier=0.56, bot_pier=0.45)
    build_one_stair(ctx, f"{P}_stair_right", parent, lay.STAIR_RIGHT, cheek=0.62, top_pier=0.72, bot_pier=0.45)
    build_x_stair_down(ctx, f"{P}_stair_tree_side", parent, lay.STAIR_TREE_SIDE, cheek=0.52)
    ctx.counts["stairs"] = 3
    ctx.counts["side_stairs"] = 1


def brazier(G, x, y, z, ped_h=0.5, size=1.0):
    """Lư lửa đồng: bệ vuông cẩm thạch + chậu đồng ba chân + lửa (mặt phát sáng)."""
    if ped_h > 0:
        G.box((x, y, z + ped_h / 2), (0.85 * size, 0.85 * size, ped_h), "marble", c=0.03)
    zb = z + ped_h
    M = Matrix.Translation((x, y, zb))
    G.lathe(M, [(0.0, 0.0), (0.26 * size, 0.0), (0.42 * size, 0.18 * size), (0.78 * size, 0.58 * size), (0.70 * size, 0.64 * size), (0.0, 0.42 * size)], 14, "bronze")
    G.lathe(M, [(0.70 * size, 0.58 * size), (0.62 * size, 0.95 * size), (0.38 * size, 1.5 * size), (0.0, 2.2 * size)], 10, "flame")


def tall_stand(G, x, y, z, h=3.0, size=1.0):
    """Giá lư cao: 3 chân đồng loe + vành + chậu lửa."""
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        G.beam((x + 0.55 * math.cos(a), y + 0.55 * math.sin(a), z), (x + 0.22 * math.cos(a), y + 0.22 * math.sin(a), z + h), 0.11, 0.11, "bronze")
    G.lathe(Matrix.Translation((x, y, z + h * 0.45)), [(0.5, 0.0), (0.5, 0.06), (0.2, 0.1)], 12, "bronze")
    brazier(G, x, y, z + h - 0.05, ped_h=0.0, size=size)


def statue_pedestal(G, x, y, z0, z1, w=1.7):
    G.box((x, y, (z0 + z1) / 2), (w, w, z1 - z0), "marble", c=0.04)
    G.box((x, y, z1 + 0.06), (w + 0.28, w + 0.28, 0.12), "gold")
    G.box((x, y, z0 + 0.12), (w + 0.2, w + 0.2, 0.24), "marble_warm")


def build_braziers_statues(ctx, parent):
    G = Geo()
    n_b = 0
    # anh 2026-12-04: xoá các đèn giữa thân thang trái & thang phải; chỉ giữ 1 cặp chân thang giữa + 2 lư đỉnh cột cổng đầu thang phải
    sc = lay.STAIR_CENTRAL
    for sgn in (-1, 1):
        x = sc["x"] + sgn * (sc["w"] / 2 + 0.35)
        brazier(G, x, 31.2, stair_z(sc, 31.2) + 0.78, ped_h=0.35)
        n_b += 1
    ctx.counts["braziers"] = n_b + len(lay.GATE_COLS)
    # 2 tượng cân xứng chính giữa hai cánh ban công trước điện, căn đế vuông phẳng tuyệt đối (0° lệch trục) và trùng khít tâm bệ đá
    S = [("S1", 4.85, math.radians(33.5), pick_stem("e5r_goddess")), ("S2", 4.85, math.radians(34.0), "e5r_statue")]
    for nm, h, rz, stem in S:
        x, y = lay.STATUE_POS[nm]
        statue_pedestal(G, x, y, lay.Z_TERRACE, lay.Z_TERRACE + 1.3, w=lay.STATUE_PED)
    G.build(ctx, f"{P}_braziers_pedestals", parent, uv=0.35)
    for nm, h, rz, stem in S:
        x, y = lay.STATUE_POS[nm]
        place_statue(ctx, f"{P}_statue_{nm}", parent, x, y, lay.Z_TERRACE + 1.3 + 0.13, h, rz, stem=stem, center_base=True)
        ctx.landmarks[f"statue_{nm}"] = (x, y, lay.Z_TERRACE + 1.3 + h)
    ctx.counts["statues_gold"] = len(S) + 1      # + đài phun
    # 2 trụ cột thắp lửa thu gọn (h=2,85 m, r=0,31 m) đặt ngay trên trụ kết thúc má thang phải (z = Z_TREE + 0,885)
    Gg = Geo()
    z_col0 = lay.Z_TREE + 0.885
    for x, y in lay.GATE_COLS:
        fluted_column(Gg, x, y, z_col0, lay.GATE_COL_H, lay.GATE_COL_R, "marble", flutes=10, seg=12)
        brazier(Gg, x, y, z_col0 + lay.GATE_COL_H, ped_h=0.0, size=0.66)
    Gg.build(ctx, f"{P}_gate_columns", parent, uv=0.4)
    ctx.counts["gate_columns"] = len(lay.GATE_COLS)


# ---------------- 7. bệ cổ thụ ----------------

TREE_H = 13.55


def _tree_metrics(src):
    """Hệ chuẩn hoá của mảnh (gốc = tâm gò đá gốc, cao 1): bán kính gò đá gốc (z < 0,20) + độ nghiêng thân→tán (từ phương đứng)."""
    me = src.data
    a = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", a)
    V = a.reshape(-1, 3)
    low = V[V[:, 2] < 0.20]
    r_rock = float(np.hypot(low[:, 0], low[:, 1]).max())
    can = V[V[:, 2] > 0.50]
    c = can[:, :2].mean(0)
    zc = float(can[:, 2].mean())
    lean = math.degrees(math.atan2(float(np.hypot(*c)), zc))
    return r_rock, lean


def add_balustrade(G, pts, z0, h=0.88, spacing=0.58, start_pier=True, end_pier=True):
    """Lan can đá cẩm thạch cổ điển dọc tuyến gấp khúc `pts` ở cao độ sàn `z0`: bệ chân + con tiện tiện tròn + tay vịn chỉ vàng + trụ góc."""
    n_bal = 0
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        L = math.hypot(bx - ax, by - ay)
        if L < 0.20:
            continue
        ang = math.atan2(by - ay, bx - ax)
        mx, my = (ax + bx) / 2, (ay + by) / 2
        # bệ chân & tay vịn
        G.box((mx, my, z0 + 0.08), (L, 0.26, 0.16), "marble_warm", rz=ang)
        G.box((mx, my, z0 + h - 0.09), (L, 0.28, 0.12), "marble", rz=ang)
        G.box((mx, my, z0 + h - 0.015), (L, 0.20, 0.03), "gold", rz=ang)
        # chia nhịp trụ phụ nếu đoạn dài > 6,5 m
        n_sub = max(1, round(L / 6.2))
        for s in range(1, n_sub):
            t_p = s / n_sub
            px, py = ax + (bx - ax) * t_p, ay + (by - ay) * t_p
            G.box((px, py, z0 + h / 2), (0.34, 0.34, h), "marble", rz=ang)
            G.box((px, py, z0 + h + 0.025), (0.40, 0.40, 0.05), "marble_warm", rz=ang)
        # con tiện tròn
        cnt = max(1, int((L - 0.36) / spacing))
        for k in range(cnt):
            t = (k + 0.5) / cnt
            if any(abs(t - s / n_sub) * L < 0.30 for s in range(1, n_sub)):
                continue
            bx_, by_ = ax + (bx - ax) * t, ay + (by - ay) * t
            M = Matrix.Translation((bx_, by_, z0 + 0.16))
            G.lathe(M, [(0.085, 0.0), (0.06, 0.08), (0.098, 0.26), (0.055, 0.46), (0.08, h - 0.31)], 8, "marble", cap=False)
            n_bal += 1
    for idx, (px, py) in enumerate(pts):
        if (idx == 0 and not start_pier) or (idx == len(pts) - 1 and not end_pier):
            continue
        G.box((px, py, z0 + h / 2), (0.38, 0.38, h), "marble")
        G.box((px, py, z0 + h + 0.03), (0.44, 0.44, 0.06), "gold")
    return n_bal


def build_tree_pedestal(ctx, parent):
    c, R = lay.TREE_C, lay.TREE_R
    z_top = lay.Z_TREE + lay.TREE_DRUM_H
    # Diềm chìa khoá chạy quanh cung vách ngoài của sân tròn (không lồi gờ cắt ngang sàn đi bộ chiếu nghỉ/thềm phải)
    raw_ring = [
        (c[0] + R * math.cos(math.radians(deg)), c[1] + R * math.sin(math.radians(deg)))
        for deg in range(-66, 130, 4)
    ]
    band_object(ctx, f"{P}_tree_drum_meander", parent, raw_ring, z_top - 1.05, z_top - 0.05, "meander_gold", tile_len=4.0, thick=0.45, lift_out=0.25, closed=False)
    band_object(ctx, f"{P}_tree_drum_gold_lip", parent, raw_ring, z_top - 0.05, z_top + 0.01, "gold", tile_len=3.0, thick=0.48, lift_out=0.28, top_mat="gold", closed=False)

    G = Geo()
    prism_poly(G, lay.disc_poly(c, R - 0.02, 64), lay.Z_TREE - 0.9, z_top, "marble", top_mat="paving")
    ar = lay.APRON_R
    lr = lay.LANDING_R
    prism_poly(G, lay.rect_poly(ar[0], ar[1], ar[2], ar[3]), lay.Z_TREE - 0.9, z_top, "marble", top_mat="paving")
    prism_poly(G, lay.rect_poly(lr[0], lr[1], lr[2], lr[3]), lay.Z_TREE - 0.9, z_top, "marble", top_mat="paving")

    # Bệ đá thờ Cây Thần 2 tầng đặt CAO (h = 1,86 m) và ĐÚNG CHÍNH GIỮA sân tròn bc = (14,8; 43,0) theo đúng ảnh gốc:
    # - Tầng 1 (z_top → z_top + 0,86 m): bệ bát giác đá cẩm thạch có 8 trụ đá góc + dải phù điêu vàng + gờ cornice viền vàng
    # - Tầng 2 (z_top + 0,86 → z_top + 1,86 m): đài trụ 16 cạnh cẩm thạch bọc hoa văn vàng + vành mũ vàng đỡ trọn gò đá & bộ rễ bạc (không đắp đá che lấp gốc cây!)
    bc = lay.TREE_BASE_C
    oct_0 = [(bc[0] + 4.38 * math.cos(math.radians(22.5 + 45 * k)), bc[1] + 4.38 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    oct_1 = [(bc[0] + 4.16 * math.cos(math.radians(22.5 + 45 * k)), bc[1] + 4.16 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    oct_cap = [(bc[0] + 4.28 * math.cos(math.radians(22.5 + 45 * k)), bc[1] + 4.28 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    prism_poly(G, oct_0, z_top - 0.20, z_top + 0.18, "marble_warm", top_mat="marble_warm")
    prism_poly(G, oct_1, z_top + 0.18, z_top + 0.74, "marble", top_mat="marble")
    prism_poly(G, oct_cap, z_top + 0.74, z_top + 0.86, "marble_warm", top_mat="marble_warm")
    band_object(ctx, f"{P}_tree_ped_frieze1", parent, oct_1, z_top + 0.22, z_top + 0.70, "meander_gold", tile_len=3.2, thick=0.16, lift_out=0.05, top_mat="gold", closed=True)
    # 8 trụ đá vuông chạm ở 8 góc bát giác (như concept)
    for k in range(8):
        ang = math.radians(22.5 + 45 * k)
        px, py = bc[0] + 4.18 * math.cos(ang), bc[1] + 4.18 * math.sin(ang)
        G.box((px, py, z_top + 0.44), (0.50, 0.60, 0.84), "marble", rz=ang, c=0.03)
        G.box((px, py, z_top + 0.88), (0.56, 0.66, 0.07), "gold", rz=ang)

    # Tầng 2: đài trụ 16 cạnh nâng cao gốc cây lên z_top + 1,86 m, miệng đài (r = 3,86 m) vừa khít ôm chân gò rễ (r ≈ 3,68 m)
    drum_16 = lay.disc_poly(bc, 3.74, 16)
    M_ped = Matrix.Translation((bc[0], bc[1], z_top + 0.86))
    G.lathe(M_ped, [
        (3.92, 0.00), (3.92, 0.10), (3.78, 0.20),
        (3.72, 0.20), (3.70, 0.82),
        (3.84, 0.90), (3.88, 0.96), (3.82, 1.00), (0.0, 1.00),
    ], 32, "marble")
    G.lathe(M_ped, [(3.89, 0.89), (3.91, 0.95), (3.84, 0.97)], 32, "gold", cap=False)
    band_object(ctx, f"{P}_tree_ped_frieze2", parent, drum_16, z_top + 1.12, z_top + 1.64, "meander_gold", tile_len=2.9, thick=0.14, lift_out=0.04, top_mat="gold", closed=True)
    G.lathe(Matrix.Translation((bc[0], bc[1], z_top + 1.84)), [(3.48, 0.0), (3.25, 0.10), (2.60, 0.15), (0.0, 0.16)], 24, "rock_cream")
    G.build(ctx, f"{P}_tree_plinth", parent, uv=0.3)

    # Đặt cổ thụ thẳng đứng (lean ≈ 1,0°, open_edges = 0) & đúng tâm gốc (0, 0) lên đỉnh đài cao (z_tree0 = z_top + 1,80 m), quay mặt chính diện camera hero (rz = 29,2°)
    src = load_sculpt(ctx, "e5r_tree")
    r_rock, lean = _tree_metrics(src)
    H = min(TREE_H, (lay.TREE_ROCK_R - 0.05) / max(r_rock, 1e-3))
    rz = math.radians(29.2)
    z_tree0 = z_top + 1.80
    tree = link_copy(ctx, src, f"{P}_tree_sculpt", parent, (bc[0], bc[1], z_tree0), rz, (H, H, H))
    ctx.landmarks["tree_top"] = (bc[0], bc[1], z_tree0 + H)
    ctx.counts["tree_tris"] = len(src.data.polygons)
    ctx.counts["tree_height"] = round(H, 2)
    ctx.counts["tree_base_radius"] = round(r_rock * H, 2)
    ctx.counts["tree_base_offset"] = round(math.hypot(bc[0] - c[0], bc[1] - c[1]), 2)
    ctx.counts["tree_lean_deg"] = round(lean, 1)
    return tree


def build_upper_terraces_and_balustrades(ctx, parent):
    """Ban công đối xứng nhìn xuống quảng trường + hành lang phẳng bên hông trái đón thẳng thang trái (z=26,5, không dùng thang phụ) + hệ lan can đá."""
    zT = lay.Z_TERRACE      # 22,75
    zP = lay.Z_TEMPLE       # 26,50
    zR = lay.Z_TREE         # 24,00
    px0, py0, px1, py1 = lay.PODIUM

    # 1. Ban công đối xứng trước đại điện (x = X_AX ∓ 7,8 = -10,1 .. +5,5, y = 28,75 .. 35,0, đỡ bằng con-sơn đá)
    Gb = Geo()
    bx0, bx1, by0, by1 = lay.TERRACE_24[0], lay.TERRACE_24[2], lay.TERRACE_BALCONY_Y0, 35.0
    prism_poly(Gb, lay.rect_poly(bx0, by0, bx1, by1), zT - 0.95, zT, "marble", top_mat="paving")
    for x_c in np.linspace(bx0 + 1.0, bx1 - 1.0, 9):
        Gb.box((float(x_c), by0 + 0.22, zT - 1.25), (0.36, 0.44, 0.60), "marble_warm")
    Gb.build(ctx, f"{P}_terrace_balcony", parent, uv=0.3)
    bal_rim = [(bx1, 34.55), (bx1, by0), (bx0, by0), (bx0, 34.55)]
    band_object(ctx, f"{P}_terrace_balcony_meander", parent, bal_rim, zT - 0.84, zT - 0.08, "meander_gold", tile_len=3.2, thick=0.22, lift_out=0.04, closed=False)

    # 2. Hành lang phẳng bên hông trái đại điện (z = 26,5): đoạn rộng phía sau đón thẳng đỉnh thang trái + dải hành lang dọc hàng cột trái
    lg0, lgy0, lg1, lgy1 = lay.LEFT_GALLERY
    sl = lay.STAIR_LEFT
    sl_rx = sl["x"] + sl["w"] / 2 + 0.62     # mép ngoài má phải thang trái (-11,98)
    sl_lx = sl["x"] - (sl["w"] / 2 + 0.62)   # mép ngoài má trái thang trái (-16,42)
    fg0 = sl_rx + 0.14                        # hành lang hẹp phía trước-trái (-11,84 .. -9,70) chạy dọc cột trái mà không đụng thang trái
    Gl = Geo()
    prism_poly(Gl, lay.rect_poly(lg0, lgy0, lg1 + 0.05, lgy1), zT - 2.2, zP, "marble", top_mat="paving")
    prism_poly(Gl, lay.rect_poly(fg0, py0, lg1 + 0.05, lgy0 + 0.2), zT - 1.0, zP, "marble", top_mat="paving")
    Gl.build(ctx, f"{P}_left_gallery", parent, uv=0.3)
    lg_rim = [(fg0, py0), (fg0, lgy0), (lg0, lgy0), (lg0, lgy1), (px1, lgy1)]
    band_object(ctx, f"{P}_left_gallery_meander", parent, lg_rim, zP - 1.0, zP - 0.12, "meander_gold", tile_len=3.6, thick=0.24, lift_out=0.05, closed=False)

    # 3. Hệ thống lan can đá cẩm thạch (E5R_balustrades) bảo vệ mọi mép cao
    Gr = Geo()
    n_bal = 0
    # (a) Mép ban công đối xứng trước đại điện (bọc kín 3 mặt phải - trước - trái, kết vào bậc chân bệ đại điện)
    n_bal += add_balustrade(Gr, [(bx1 - 0.15, 34.45), (bx1 - 0.15, by0 + 0.15), (bx0 + 0.15, by0 + 0.15), (bx0 + 0.15, 34.45)], zT)
    # (b) Hành lang hông trái đại điện z = 26,5: từ mặt tiền điện dọc hàng cột trái tới trụ phải đỉnh thang trái; từ trụ trái đỉnh thang trái vòng ra sau điện & sang hông phải
    ts = lay.STAIR_TREE_SIDE
    y_sl_top = sl["y1"] + 0.56
    sl_rc = sl["x"] + sl["w"] / 2 + 0.31
    sl_lc = sl["x"] - (sl["w"] / 2 + 0.31)
    n_bal += add_balustrade(Gr, [(px0 - 0.35, py0 + 0.15), (fg0 + 0.15, py0 + 0.15), (fg0 + 0.15, y_sl_top), (sl_rc + 0.36, y_sl_top)], zP, end_pier=False)
    n_bal += add_balustrade(Gr, [(sl_lc - 0.36, y_sl_top), (lg0 + 0.15, y_sl_top), (lg0 + 0.15, py1 - 0.15), (px1 - 0.15, py1 - 0.15),
                                 (px1 - 0.15, ts["y"] + ts["w"] / 2 + 0.45)], zP, start_pier=False)
    n_bal += add_balustrade(Gr, [(px1 - 0.15, ts["y"] - ts["w"] / 2 - 0.45), (px1 - 0.15, py0 + 0.15)], zP)
    # (c) Mép vực sân cây thần & chiếu nghỉ thang phải (nối trực tiếp từ 2 trụ đầu thang phải chạy ôm mượt cung vách tới bệ đại điện)
    gx_l, gy_g = lay.GATE_COLS[0]
    gx_r, _ = lay.GATE_COLS[1]
    n_bal += add_balustrade(Gr, [(gx_l - 0.42, gy_g), (lay.LANDING_R[0] + 0.15, gy_g), (lay.LANDING_R[0] + 0.15, 34.75), (px1 + 0.55, 34.75)], zR, start_pier=False)
    c, R_bal = lay.TREE_C, lay.TREE_R - 0.18
    tree_arc = [(gx_r + 0.42, gy_g), (lay.LANDING_R[2] - 0.15, gy_g), (lay.LANDING_R[2] - 0.15, 35.45)]
    tree_arc += [(c[0] + R_bal * math.cos(math.radians(deg)), c[1] + R_bal * math.sin(math.radians(deg))) for deg in range(-66, 126, 8)]
    end_x = tree_arc[-1][0]
    tree_arc += [(end_x, lay.APRON_R[3] - 0.15), (px1 + 0.55, lay.APRON_R[3] - 0.15)]
    n_bal += add_balustrade(Gr, tree_arc, zR, start_pier=False)
    Gr.build(ctx, f"{P}_balustrades", parent, uv=0.35)
    ctx.counts["balusters"] = n_bal


# ---------------- 8. thác ----------------

def cliff_fall(ctx, name, parent, x, y, width=2.0, step=0.1, lift=0.16, max_drop=14.0):
    """Dòng thác bám mặt vách: từ (x, y) trượt xuống dốc nhất của lưới núi tới mặt nước, dải liền (UV sọc dọc) + bọt chân thác."""
    p = Vector((x, y))
    path = []
    z_start = zf(ctx, x, y)
    for _ in range(1200):
        z = zf(ctx, p.x, p.y)
        gx = (zf(ctx, p.x + 0.3, p.y) - zf(ctx, p.x - 0.3, p.y)) / 0.6
        gy = (zf(ctx, p.x, p.y + 0.3) - zf(ctx, p.x, p.y - 0.3)) / 0.6
        g = Vector((gx, gy))
        path.append((p.x, p.y, z, g))
        if z < 0.35 or g.length < 0.04 or z_start - z >= max_drop:
            break
        p = p - g.normalized() * step
    kept = [path[0]]
    for pt in path[1:-1]:
        a_, b_ = kept[-1], pt
        if math.sqrt((a_[0] - b_[0]) ** 2 + (a_[1] - b_[1]) ** 2 + (a_[2] - b_[2]) ** 2) >= 0.45:
            kept.append(pt)
    if len(path) > 1:
        kept.append(path[-1])
    path = kept
    if len(path) < 4:
        return None
    if not hasattr(ctx, "fall_pts"):
        ctx.fall_pts = []
    ctx.fall_pts += [(a[0], a[1]) for a in path]
    G = Geo()
    rows = []
    for i, (px, py, pz, g) in enumerate(path):
        nrm = Vector((-g.x, -g.y, 1.0)).normalized()
        d = g.normalized() if g.length > 1e-6 else Vector((0, -1))
        side = Vector((-d.y, d.x, 0.0))
        w = width * (0.75 + 0.35 * min(1.0, i / 6.0)) / 2
        c = Vector((px, py, pz)) + nrm * lift
        rows.append((c - side * w, c + side * w))
    V = [(G.bm.verts.new(a), G.bm.verts.new(b)) for a, b in rows]
    for i in range(len(V) - 1):
        G.face([V[i][0], V[i][1], V[i + 1][1], V[i + 1][0]], "falls_streak")
    ob = G.build(ctx, name, parent, uv=1.0, smooth=True)
    uv = ob.data.uv_layers.active.data
    acc = [0.0]
    for a, b in zip(path, path[1:]):
        acc.append(acc[-1] + (Vector((a[0], a[1], a[2])) - Vector((b[0], b[1], b[2]))).length)
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            co = ob.data.vertices[ob.data.loops[li].vertex_index].co
            best = min(range(len(path)), key=lambda k: (path[k][0] - co.x) ** 2 + (path[k][1] - co.y) ** 2)
            side_t = 0.0 if (co - Vector((rows[best][0].x, rows[best][0].y, rows[best][0].z))).length < (co - Vector((rows[best][1].x, rows[best][1].y, rows[best][1].z))).length else 1.0
            uv[li].uv = (side_t * 0.9, acc[best] * 0.05)
    # bọt chân thác
    end = path[-1]
    if True:
        Gf = Geo()
        r = random.Random(int(abs(x * 31 + y * 17)))
        from eldarin_sanctuary_village_real_parts import rock_mesh
        for _ in range(8):
            a, dd = r.uniform(0, 2 * math.pi), r.uniform(0.0, 1.1)
            s = r.uniform(0.35, 0.8)
            M = Matrix.Translation((end[0] + dd * math.cos(a), end[1] + dd * math.sin(a), max(end[2], 0.0) + 0.02 + r.uniform(0, 0.18))) @ Matrix.Diagonal((s, s * 0.8, s * 0.45, 1.0))
            rock_mesh(Gf, M, r.randint(0, 10 ** 6), sub=2, boxy=0.0, moss=-1.0, mats=("foam", "foam"))
        Gf.build(ctx, f"{name}_foam", parent, uv=0.5, smooth=True)
    return ob


FALLS = [   # (tên, x, y, bề rộng, độ rơi tối đa): điểm xuất phát gần chỗ concept có thác, tự nhích tới khe đá dốc nhất lân cận
    ("W1_left", -19.5, 15.6, 2.2, 16.0),
    ("W2_front", -0.9, 4.2, 1.8, 14.0),
    ("W3_right", 17.9, 16.8, 2.4, 14.0),
    ("W4_far_right", 18.2, 29.0, 2.0, 12.0),
    ("W5_mid", 8.4, 28.0, 1.6, 5.0),
    ("W6_pedestal", 8.0, 33.0, 1.8, 9.0),
]


def find_source(ctx, x, y, r=1.6):
    """Ô dốc nhất quanh (x, y) bán kính r (z > 3): chỗ khe đá để thác bắt đầu."""
    T = ctx.terrain
    X, Y, Z, S = T["X"], T["Y"], T["Z"], T["slope"]
    m = (np.hypot(X - x, Y - y) <= r) & (Z > 3.0) & (~T["floor"])
    if not m.any():
        return x, y
    j, i = np.unravel_index(np.argmax(np.where(m, S, -1.0)), S.shape)
    return float(X[j, i]), float(Y[j, i])


def crevice(ctx, parent, name, px, py, width):
    """Khe đá nơi thác chảy ra: mảng tối lõm vào vách + 2 tảng đá kẹp hai bên + môi đá phía trên."""
    from eldarin_sanctuary_village_real_parts import rock_mesh
    z = zf(ctx, px, py)
    gx = (zf(ctx, px + 0.3, py) - zf(ctx, px - 0.3, py)) / 0.6
    gy = (zf(ctx, px, py + 0.3) - zf(ctx, px, py - 0.3)) / 0.6
    g = Vector((gx, gy))
    if g.length < 1e-6:
        return
    d2 = g.normalized()                                  # hướng LÊN dốc (vào núi)
    nrm = Vector((-gx, -gy, 1.0)).normalized()
    side = Vector((-d2.y, d2.x, 0.0))
    down = nrm.cross(side).normalized()
    if down.z > 0:
        down = -down
    Rm = Matrix(((side.x, down.x, nrm.x, 0), (side.y, down.y, nrm.y, 0), (side.z, down.z, nrm.z, 0), (0, 0, 0, 1)))
    P0 = Vector((px, py, z))
    G = Geo()
    G.box((0, 0, 0), (width * 0.95, 1.7, 0.3), "iron_dark", M=Matrix.Translation(P0 + nrm * 0.02 - down * 0.2) @ Rm)
    rng = random.Random(int(abs(px * 13 + py * 7)))
    for sgn in (-1, 1):
        c = P0 + side * (sgn * (width / 2 + 0.55)) + nrm * 0.15 - down * 0.5
        M = Matrix.Translation(c) @ Rm @ Matrix.Diagonal((0.75, 1.5, 0.9, 1.0))
        rock_mesh(G, M, rng.randint(0, 10 ** 6), sub=1, boxy=0.8, moss=-1.0, mats=("rock_white", "rock_white"), facets=3, rough=1.2)
    c = P0 + nrm * 0.45 + down * 0.1 - side * 0.0
    M = Matrix.Translation(P0 + nrm * 0.2 + (-down) * 1.0) @ Rm @ Matrix.Diagonal((width * 0.7, 0.9, 0.7, 1.0))
    rock_mesh(G, M, rng.randint(0, 10 ** 6), sub=1, boxy=0.8, moss=-1.0, mats=("rock_cream", "rock_cream"), facets=3, rough=1.1)
    G.build(ctx, f"{name}_crevice", parent, uv=0.3)


def build_falls(ctx, parent):
    n = 0
    for nm, x, y, w, drop in FALLS:
        sx, sy = find_source(ctx, x, y)
        if cliff_fall(ctx, f"{P}_fall_{nm}", parent, sx, sy, width=w, max_drop=drop):
            crevice(ctx, parent, f"{P}_fall_{nm}", sx, sy, w)
            n += 1
    ctx.counts["waterfalls"] = n
    ctx.counts["fall_crevices"] = n


# ---------------- 9. thuyền Trireme ----------------

def build_ship(ctx, parent):
    """Thuyền chiến Trireme gỗ (trống): thân loft KÍN, mũi + đuôi cong vút, mạn có gờ, boong, 2 hàng chèo, cột + buồm cuộn, mũi húc đồng.
    Trục thuyền theo concept (mũi → đuôi)."""
    bx, by = lay.SHIP_BOW
    sx, sy = lay.SHIP_STERN
    L = math.hypot(sx - bx, sy - by)
    ang = math.atan2(sy - by, sx - bx)
    B = 3.0
    n_st, n_pt = 21, 9
    G = Geo()
    ring = []
    for i in range(n_st):
        s = i / (n_st - 1)
        hb = B / 2 * max(0.04, (1 - (2 * s - 1) ** 6)) ** 0.5
        ends = (1 - math.sin(math.pi * s)) ** 2.6
        sheer = 1.0 + 1.7 * ends * (1.25 if s < 0.5 else 1.0)          # mũi cong cao hơn đuôi
        keel = -0.75 + 0.55 * (1 - math.sin(math.pi * s)) ** 1.2
        sec = []
        for q in range(n_pt):
            u = 2 * q / (n_pt - 1) - 1
            x_ = u * hb
            z_ = keel + (sheer - keel) * (abs(u) ** 1.5)
            sec.append(Vector((s * L, x_, z_)))
        ring.append(sec)
    V = [[G.bm.verts.new(p) for p in sec] for sec in ring]
    for i in range(n_st - 1):
        for q in range(n_pt - 1):
            G.face([V[i][q], V[i + 1][q], V[i + 1][q + 1], V[i][q + 1]], "wood")
        G.face([V[i][0], V[i + 1][0], V[i + 1][-1], V[i][-1]], "wood_light")
    G.face([V[0][q] for q in range(n_pt)], "wood")
    G.face(list(reversed([V[-1][q] for q in range(n_pt)])), "wood")
    ob_hull = G.build(ctx, f"{P}_trireme_hull", parent, uv=0.4, smooth=False)
    Gs = Geo()
    # gờ mạn (2 bên) + mũi húc đồng + cong mũi
    for sgn in (-1, 1):
        for i in range(n_st - 1):
            a_, b_ = ring[i][0 if sgn < 0 else -1], ring[i + 1][0 if sgn < 0 else -1]
            Gs.beam((a_.x, a_.y, a_.z + 0.06), (b_.x, b_.y, b_.z + 0.06), 0.14, 0.16, "wood")
    Gs.beam((-0.3, 0.0, -0.35), (0.9, 0.0, -0.45), 0.25, 0.22, "bronze")
    Gs.beam((0.1, 0.0, ring[0][0].z), (-0.5, 0.0, ring[0][0].z + 1.3), 0.18, 0.18, "wood")
    Gs.beam((L - 0.05, 0.0, ring[-1][0].z), (L + 0.7, 0.0, ring[-1][0].z + 0.9), 0.2, 0.2, "wood")
    n_oars = 0
    for i in range(2, n_st - 2):
        s = i / (n_st - 1)
        if not (0.2 < s < 0.8):
            continue
        for sgn in (-1, 1):
            hb = abs(ring[i][-1].y)
            z = ring[i][-1].z - 0.45
            Gs.beam((s * L, sgn * hb * 1.0, z), (s * L + 1.0, sgn * (hb + 2.1), -0.3), 0.06, 0.06, "wood_light")
            n_oars += 1
    mx = 0.5 * L
    Gs.beam((mx, 0.0, 0.9), (mx, 0.0, 6.4), 0.17, 0.17, "wood")
    Gs.beam((mx, -2.0, 4.6), (mx, 2.0, 4.6), 0.11, 0.11, "wood")
    Gs.lathe(Matrix.Translation((mx, 0, 3.9)), [(0.34, 0.0), (0.4, 0.5), (0.32, 0.95)], 10, "sail")
    ob_s = Gs.build(ctx, f"{P}_trireme_rig", parent, uv=0.4)
    for ob in (ob_hull, ob_s):
        ob.rotation_mode = "XYZ"
        ob.location = (bx, by, 0.0)
        ob.rotation_euler = (0, 0, ang)
    ctx.landmarks["ship_mid"] = ((bx + sx) / 2, (by + sy) / 2, 1.0)
    ctx.counts["ship_oars"] = n_oars


# ---------------- 10. đại điện đỉnh núi ----------------

def build_temple(ctx, parent):
    """Đại điện peristyle 6×10 cột trên bệ 3 bậc, cella + cửa, đòn mái 3 lớp có khung vàng, mái ngói cẩm thạch (nóc dọc trục Y),
    trán tường phù điêu (ảnh cắt từ concept), tang trống + vòm vàng 20 sườn + chòi đỉnh; tượng thần vàng trong tiền sảnh."""
    ax, z0 = lay.X_AX, lay.Z_TEMPLE
    x0, y0, x1, y1 = lay.PODIUM
    ch, rc = lay.TEMPLE_COL_H, 0.56
    yf = lay.TEMPLE_FRONT_Y
    nf, ns = lay.TEMPLE_NCOL_FRONT, lay.TEMPLE_NCOL_SIDE
    xs = [ax + (i - (nf - 1) / 2) * lay.TEMPLE_COL_DX for i in range(nf)]
    ys = [yf + j * lay.TEMPLE_COL_DY for j in range(ns)]
    xl, xr, yb = xs[0], xs[-1], ys[-1]

    def rect(e, xa=x0, ya=y0, xb=x1, yb_=y1):
        return [(xa - e, ya - e), (xb + e, ya - e), (xb + e, yb_ + e), (xa - e, yb_ + e)]

    # --- bệ 3 bậc (bậc hông gọn PLINTH_SIDE để nhường chỗ cho cầu thang xuống cây thần & hành lang hông trái) ---
    G = Geo()
    zb = lay.Z_TERRACE - 1.0
    def rect_f(es, ef):
        return [(x0 - es, y0 - ef), (x1 + es, y0 - ef), (x1 + es, y1 + es), (x0 - es, y1 + es)]

    prism_poly(G, rect_f(lay.PLINTH_SIDE[0], lay.PLINTH_FRONT[0]), zb, z0 - 1.9, "marble", top_mat="step")
    prism_poly(G, rect_f(lay.PLINTH_SIDE[1], lay.PLINTH_FRONT[1]), zb, z0 - 0.95, "marble_warm", top_mat="step")
    prism_poly(G, rect_f(0.0, 0.0), zb, z0, "marble", top_mat="paving")
    G.build(ctx, f"{P}_temple_podium", parent, uv=0.3)
    # diềm chìa khoá vàng trang trí dọc vách hông phải của bệ đại điện (hông trái đã có left_gallery_meander)
    band_object(ctx, f"{P}_podium_right_meander", parent, [(x1, y0), (x1, y1)], z0 - 1.05, z0 - 0.15, "meander_gold", tile_len=3.6, thick=0.22, lift_out=0.04, closed=False)
    # --- cột ---
    Gc = Geo()
    n_cols = 0
    for x in xs:
        for y in (yf, yb):
            fluted_column(Gc, x, y, z0, ch, rc, "marble", flutes=10, seg=12)
            n_cols += 1
    for y in ys[1:-1]:
        for x in (xl, xr):
            fluted_column(Gc, x, y, z0, ch, rc, "marble", flutes=10, seg=12)
            n_cols += 1
    Gc.build(ctx, f"{P}_temple_columns", parent, uv=0.4)
    ctx.counts["temple_columns"] = n_cols
    # --- cella + cửa ---
    Gw = Geo()
    cx0, cx1, cy0, cy1 = ax - 3.9, ax + 3.9, yf + 2.6, yb - 2.6
    Gw.box(((cx0 + cx1) / 2, (cy0 + cy1) / 2, z0 + (ch + 0.4) / 2), (cx1 - cx0, cy1 - cy0, ch + 0.4), "marble_warm", c=0.03)
    Gw.box((ax, cy0 - 0.03, z0 + 2.45), (2.6, 0.08, 4.5), "iron_dark")
    Gw.box((ax, cy0 - 0.06, z0 + 4.85), (3.0, 0.1, 0.22), "gold")
    for sgn in (-1, 1):
        Gw.box((ax + sgn * 1.4, cy0 - 0.06, z0 + 2.35), (0.2, 0.1, 4.7), "gold")
    # pilastre (anta) hai góc cella
    for sx in (cx0, cx1):
        Gw.box((sx, cy0 - 0.1, z0 + (ch) / 2), (0.7, 0.4, ch), "marble", c=0.03)
    Gw.build(ctx, f"{P}_temple_cella", parent, uv=0.4)
    # --- đòn mái: architrave / frieze (ô vàng) / cornice ---
    zE = z0 + ch
    ex0, ex1 = xl - 0.85, xr + 0.85
    ey0, ey1 = yf - 0.85, yb + 0.85
    Ge = Geo()
    prism_poly(Ge, [(ex0, ey0), (ex1, ey0), (ex1, ey1), (ex0, ey1)], zE, zE + 0.75, "marble")
    prism_poly(Ge, [(ex0 + 0.04, ey0 + 0.04), (ex1 - 0.04, ey0 + 0.04), (ex1 - 0.04, ey1 - 0.04), (ex0 + 0.04, ey1 - 0.04)], zE + 0.75, zE + 1.55, "marble_warm")
    prism_poly(Ge, [(ex0 - 0.45, ey0 - 0.45), (ex1 + 0.45, ey0 - 0.45), (ex1 + 0.45, ey1 + 0.45), (ex0 - 0.45, ey1 + 0.45)], zE + 1.55, zE + 1.95, "marble")
    prism_poly(Ge, [(ex0 - 0.5, ey0 - 0.5), (ex1 + 0.5, ey0 - 0.5), (ex1 + 0.5, ey1 + 0.5), (ex0 - 0.5, ey1 + 0.5)], zE + 1.95, zE + 2.05, "gold")
    zf_mid = zE + 1.15
    n_orn = 0
    step = 0.95
    for k in range(int((ex1 - ex0) / step)):
        x = ex0 + 0.5 + k * step
        for y in (ey0 + 0.03, ey1 - 0.03):
            Ge.box((x, y, zf_mid), (0.55, 0.12, 0.5), "gold")
            n_orn += 1
    for k in range(int((ey1 - ey0) / step)):
        y = ey0 + 0.5 + k * step
        for x in (ex0 + 0.03, ex1 - 0.03):
            Ge.box((x, y, zf_mid), (0.12, 0.55, 0.5), "gold")
            n_orn += 1
    ctx.counts["frieze_ornaments"] = n_orn
    Ge.build(ctx, f"{P}_temple_entablature", parent, uv=0.4)
    # --- mái nóc dọc Y ---
    zR0 = zE + 2.05
    zR1 = lay.TEMPLE_RIDGE_Z + (z0 + ch + 2.05 - lay.TEMPLE_ROOF_Z0)
    half = (ex1 - ex0) / 2 + 0.95
    ya, yb2 = ey0 - 0.0, ey1 + 0.45
    Gr = Geo()
    vv = lambda x, y, z: Gr.bm.verts.new((x, y, z))  # noqa: E731
    A0, B0, T0 = vv(ax - half, ya, zR0), vv(ax + half, ya, zR0), vv(ax, ya, zR1)
    A1, B1, T1 = vv(ax - half, yb2, zR0), vv(ax + half, yb2, zR0), vv(ax, yb2, zR1)
    Gr.face([A0, T0, T1, A1], "roof")
    Gr.face([B0, B1, T1, T0], "roof")
    Gr.face([A0, A1, B1, B0], "marble_shadow")
    Gr.face([A0, B0, T0], "marble")
    Gr.face([A1, T1, B1], "marble")
    Gr.build(ctx, f"{P}_temple_roof", parent, uv=0.3)
    Gb = Geo()
    # gờ cornice nghiêng (khung trán tường) + gờ nóc + gờ chân
    Gb.beam((ax - half, ya - 0.1, zR0 + 0.12), (ax, ya - 0.1, zR1 + 0.1), 0.6, 0.5, "marble")
    Gb.beam((ax + half, ya - 0.1, zR0 + 0.12), (ax, ya - 0.1, zR1 + 0.1), 0.6, 0.5, "marble")
    Gb.beam((ax - half - 0.05, ya - 0.1, zR0 + 0.12), (ax + half + 0.05, ya - 0.1, zR0 + 0.12), 0.6, 0.42, "marble")
    Gb.beam((ax, ya, zR1 + 0.1), (ax, yb2, zR1 + 0.1), 0.55, 0.45, "marble")
    n_ante = 0
    ln = yb2 - ya
    for k in range(int(ln / 0.8)):
        y = ya + 0.4 + k * 0.8
        for sgn in (-1, 1):
            Gb.box((ax + sgn * (half - 0.05), y, zR0 + 0.3), (0.2, 0.2, 0.36), "marble_warm", c=0.03)
            n_ante += 1
    for sgn in (-1, 1):                                              # acroteria góc + nóc trước
        Gb.box((ax + sgn * half, ya - 0.1, zR0 + 0.7), (0.55, 0.55, 1.0), "marble_warm", c=0.05)
    Gb.box((ax, ya - 0.1, zR1 + 0.7), (0.7, 0.55, 1.2), "gold", c=0.06)
    ctx.counts["antefix"] = n_ante
    Gb.build(ctx, f"{P}_temple_roof_trim", parent, uv=0.4)
    # --- trán tường phù điêu: lăng trụ tam giác mỏng, mặt trước = ảnh cắt concept nắn phẳng ---
    Gt = Geo()
    zl, zt_ = zR0 + 0.45, zR1 - 0.3
    xl_, xr_ = ax - half + 0.9, ax + half - 0.9
    yfr = ya - 0.14
    f = [Gt.bm.verts.new(p) for p in ((xl_, yfr, zl), (xr_, yfr, zl), (ax, yfr, zt_))]
    bk = [Gt.bm.verts.new((p[0], yfr + 0.16, p[2])) for p in ((xl_, 0, zl), (xr_, 0, zl), (ax, 0, zt_))]
    Gt.face(f, "pediment")
    Gt.face(list(reversed(bk)), "marble")
    for i in range(3):
        j = (i + 1) % 3
        Gt.face([f[j], f[i], bk[i], bk[j]], "marble")
    ob_t = Gt.build(ctx, f"{P}_temple_pediment", parent, uv=0.4)
    me = ob_t.data
    uvl = me.uv_layers.active.data
    pm = [i for i, m in enumerate(me.materials) if m.name.endswith("pediment")]
    for poly in me.polygons:
        if poly.material_index in pm:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uvl[li].uv = (0.05 + 0.9 * (co.x - xl_) / (xr_ - xl_), 0.05 + 0.83 * (co.z - zl) / (zt_ - zl))
    # --- tang trống + vòm vàng ---
    yc = (yf + yb) / 2
    Gd = Geo()
    M = Matrix.Translation((ax, yc, 0))
    Rd = 5.2
    zD0, zD1 = zR0 - 0.6, zR1 + 0.0
    Gd.cyl(M, Rd, Rd, zD0, zD1, 48, "marble_warm")
    n_win = 0
    for ang in (-0.6, 0.0, 0.6, math.pi - 0.6, math.pi, math.pi + 0.6):
        arch_panel(Gd, (ax, yc), Rd + 0.02, ang, zD1 - 1.45, 0.75, 1.2, "gold", "iron_dark", depth=0.1, frame_w=0.1)
        n_win += 1
    for k in range(16):
        radial_box(Gd, (ax, yc), Rd + 0.04, 2 * math.pi * (k + 0.5) / 16, zR0 - 0.2, 0.35, 0.3, zD1 - zR0 + 0.1, "marble", cut=0.03)
    Gd.lathe(M, [(Rd + 0.75, zD1), (Rd + 0.75, zD1 + 0.28), (Rd + 0.4, zD1 + 0.45), (Rd + 0.15, zD1 + 0.55)], 48, "marble", cap=False)
    Gd.lathe(M, [(Rd + 0.55, zD1 + 0.28), (Rd + 0.55, zD1 + 0.4), (Rd + 0.15, zD1 + 0.5)], 48, "gold", cap=False)
    Gd.build(ctx, f"{P}_temple_drum", parent, uv=0.4)
    ctx.counts["drum_windows"] = n_win
    Gv = Geo()
    zs = zD1 + 0.55
    Rv, Hv = 5.45, 3.7
    ribbed_dome(Gv, Matrix.Translation((ax, yc, zs)), Rv, Hv, "gold_dome", "gold", n_ribs=20, rib_w=0.34, rib_lift=0.1, rings=16, seg=80)
    ztop = zs + Hv
    Gv.lathe(Matrix.Translation((ax, yc, ztop - 0.15)), [(1.0, 0.0), (1.0, 0.35), (0.82, 0.42), (0.82, 0.55), (0.0, 0.7)], 20, "gold")
    Gv.lathe(Matrix.Translation((ax, yc, ztop + 0.45)), [(0.62, 0.0), (0.7, 0.25), (0.4, 0.62), (0.0, 0.7)], 20, "gold")
    Gv.lathe(Matrix.Translation((ax, yc, ztop + 1.1)), [(0.12, 0.0), (0.18, 0.2), (0.06, 0.9)], 10, "gold")
    Gv.build(ctx, f"{P}_temple_dome", parent, uv=0.35)
    ctx.landmarks["dome_apex"] = (ax, yc, ztop + 2.0)
    ctx.landmarks["temple_col_fl"] = (xl, yf, z0)
    ctx.landmarks["temple_col_fr"] = (xr, yf, z0)
    ctx.landmarks["temple_far_col"] = (xr, ys[4], z0)
    # --- tượng thần vàng trong tiền sảnh ---
    ctx.counts["temple_roof_z"] = round(zR1, 2)


# ---------------- 11. đá tảng góc cạnh (crag) + bọt chân vách ----------------

def _dilate(mask, r):
    out = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out |= np.roll(mask, (dy, dx), (0, 1))
    return out


def build_crags(ctx, parent):
    """Đá tảng cẩm thạch góc cạnh (icosphere siêu elip + mặt cắt phẳng, KÍN) rải trên mọi vách dốc để phá mặt núi trơn + bọt trắng quanh chân vách.
    Tránh: sàn/kiến trúc, lòng thang, dòng thác."""
    from eldarin_sanctuary_village_real_parts import rock_mesh
    T = ctx.terrain
    X, Y, Z, slope, floor = T["X"], T["Y"], T["Z"], T["slope"], T["floor"]
    ny, nx = Z.shape
    block = floor.copy()
    px0, py0, px1, py1 = lay.PODIUM
    ts = lay.STAIR_TREE_SIDE
    block |= (X >= px0 - 1.2) & (X <= px1 + 1.2) & (Y >= py0 - 0.8) & (Y <= py1 + 0.8)
    block |= (X >= ts["x0"] - 0.5) & (X <= ts["x1"] + 0.8) & (Y >= ts["y"] - ts["w"] / 2 - 0.8) & (Y <= ts["y"] + ts["w"] / 2 + 0.8)
    for name, x, ya, za, yb, zb, hw in lay.STRIPS:
        block |= (np.abs(X - x) <= hw + 1.0) & (Y >= ya - 1.0) & (Y <= yb + 1.0)
    for (fx, fy) in getattr(ctx, "fall_pts", []):
        block |= (np.hypot(X - fx, Y - fy) < 1.7)
    bx, by = lay.SHIP_BOW
    sx, sy = lay.SHIP_STERN
    t = np.clip(((X - bx) * (sx - bx) + (Y - by) * (sy - by)) / ((sx - bx) ** 2 + (sy - by) ** 2), 0, 1)
    block |= np.hypot(X - (bx + t * (sx - bx)), Y - (by + t * (sy - by))) < 3.2
    block = _dilate(block, 4)
    rng = random.Random(21)
    gx = np.gradient(Z, GRID, axis=1)
    gy = np.gradient(Z, GRID, axis=0)
    mats = ("rock_cream", "rock_white", "rock_white", "rock_white", "rock_cream", "rock_gray")
    objs, G, count, n_obj = [], Geo(), 0, 0
    stride = 2
    edge_d = lay._edge_dist(X, Y)
    for j in range(3, ny - 3, stride):
        for i in range(3, nx - 3, stride):
            z = float(Z[j, i])
            s = float(slope[j, i])
            if z < 1.0 or s < 0.55 or block[j, i] or edge_d[j, i] < 1.6:
                continue
            if rng.random() > (0.74 if s > 1.6 else 0.44):
                continue
            x = float(X[j, i]) + rng.uniform(-0.6, 0.6)
            y = float(Y[j, i]) + rng.uniform(-0.6, 0.6)
            zz = zf(ctx, x, y)
            if zz < 1.0:
                continue
            nrm = Vector((-float(gx[j, i]), -float(gy[j, i]), 1.0)).normalized()
            size = rng.uniform(0.85, 1.7) * (1.0 + 0.22 * min(s, 3.0))
            if edge_d[j, i] < 0.9 + 1.75 * size:
                continue
            ctr = Vector((x, y, zz)) - nrm * (0.30 * size)
            R = nrm.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z")
            M = Matrix.Translation(ctr) @ R @ Matrix.Diagonal((size * rng.uniform(0.9, 1.4), size * rng.uniform(0.8, 1.2), size * rng.uniform(0.7, 1.0), 1.0))
            m = mats[int(_hash01(i * 7.1 + j * 3.3) * 6) % 6]
            rock_mesh(G, M, rng.randint(0, 10 ** 6), sub=1, boxy=0.8, moss=-1.0, mats=(m, m), facets=3, rough=1.3)
            count += 1
            if count % 150 == 0:
                objs.append(G.build(ctx, f"{P}_crags_{n_obj}", parent, uv=0.3, smooth=False))
                n_obj += 1
                G = Geo()
    if G.bm.faces:
        objs.append(G.build(ctx, f"{P}_crags_{n_obj}", parent, uv=0.3, smooth=False))
    ctx.counts["crags"] = count
    # bọt chân vách: mảng dẹt trắng ngọc rải dọc đường chạm nước
    Gf = Geo()
    nf = 0
    foot = (Z > 0.03) & (Z < 1.6)
    water_adj = np.zeros_like(foot)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        water_adj |= np.roll(Z <= 0.03, (dy, dx), (0, 1))
    cand = np.argwhere(foot & water_adj)
    for k, (j, i) in enumerate(cand):
        if k % 2:
            continue
        x, y = float(X[j, i]), float(Y[j, i])
        if lay._edge_dist(np.array([x]), np.array([y]))[0] < 1.4:
            continue
        tt = min(max(((x - lay.SHIP_BOW[0]) * (lay.SHIP_STERN[0] - lay.SHIP_BOW[0]) + (y - lay.SHIP_BOW[1]) * (lay.SHIP_STERN[1] - lay.SHIP_BOW[1])) / lay.SHIP_LEN ** 2, 0.0), 1.0)
        if math.hypot(x - (lay.SHIP_BOW[0] + tt * (lay.SHIP_STERN[0] - lay.SHIP_BOW[0])), y - (lay.SHIP_BOW[1] + tt * (lay.SHIP_STERN[1] - lay.SHIP_BOW[1]))) < 3.2:
            continue
        s = rng.uniform(0.35, 0.8)
        M = Matrix.Translation((x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.3, 0.3), 0.04)) @ Matrix.Diagonal((s * 1.3, s, s * 0.22, 1.0))
        rock_mesh(Gf, M, rng.randint(0, 10 ** 6), sub=1, boxy=0.0, moss=-1.0, mats=("foam", "foam"))
        nf += 1
    if Gf.bm.faces:
        Gf.build(ctx, f"{P}_cliff_foam", parent, uv=0.5, smooth=True)
    ctx.counts["foam_patches"] = nf
