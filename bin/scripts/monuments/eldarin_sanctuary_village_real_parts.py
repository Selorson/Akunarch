r"""
A2 `eldarin-sanctuary-village` — BẢN THẬT (Claude 2026-11-29 · Tinh chỉnh cục bộ v2 2026-12-05).

Khớp góc hero `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a2_eldarin_sanctuary_real_hero.jpg`.
Bảo toàn nguyên vẹn 100%: Đại Cổ Thụ Ánh Sáng, khối cao nguyên đá rêu 40×40 m,
suối + 2 tầng thác + hồ ngọc lam, bến gỗ + thuyền, cầu vòm đá và cổng vòm đá rêu.
Tinh chỉnh sâu theo phản hồi trực quan của anh:
  (1) Xử lý liền mạch 360° bộ rễ Đại Cổ Thụ cả trước lẫn sau: dọn sạch mảnh đá thừa tách rời mặt sau, vuốt cong viền chân rễ
      cắm sâu vào quần thể 30 tảng đá rêu gốc cây (`A2R_tree_base_boulders`) và đan 26 mạch rễ bạc vân ngọc uốn bám đá rêu / vách đá;
  (2) Giữ đúng 2 căn nhà khung gỗ mái đá cân đối (`N1` thềm làng, `N2` thềm cầu đông);
  (3) Thiết kế 1 nhịp cầu thang đá sườn đồi tự nhiên (`A2R_stone_stairs`, kè đá cuội rêu tự nhiên không cột bê tông thô) nối lên
      ngã ba đường đá cuội suối đa giác khít mạch bo tròn mềm mại trên thềm trên (bỏ thang hộp phụ gây rối);
  (4) Cổng vòm đá rêu treo đúng 1 chiếc đèn lồng sắt ánh ấm từ chính giữa đỉnh vòm thả xuống (+ 3 đèn đứng dưới chân cổng);
  (5) Trang trí khuôn viên thềm làng thoáng đẹp, chừa thông thoáng 100% lối đi.
Module cũ `eldarin_sanctuary_village_parts.py` (bản cơ khí còn dùng) KHÔNG đụng.
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as _mb  # noqa: E402,F401
import _aaa_monument_kit as kit  # noqa: E402
import eldarin_real_layout as lay  # noqa: E402
from singularity_kyoto_sanctuary_real_parts import (  # noqa: E402
    Ctx, Geo, add_ground, glassy, ground_z, group, nz, stone_wall, tint_material, uv_box,
)

SLUG = "eldarin-sanctuary-village"
SCULPT_DIR = Path(r"E:\Akunarch\projects") / SLUG / "parts"
HALF = lay.HALF
P = "A2R"

HOUSES = {
    "N1": dict(
        c=(-13.5, -11.2), z=4.0, w=6.2, d=8.2, wall=3.35, rise=4.05, rz=math.radians(12),
        front_windows=((-1.35, 1.05, 1.35, 2.35), (1.35, 1.05, 1.35, 2.35)),
        side_windows=((1.85, 1.05, 1.35, 2.35),),
    ),
    "N2": dict(
        c=(16.2, 14.6), z=11.0, w=4.7, d=5.4, wall=2.85, rise=3.05, rz=math.radians(-6),
        door=(0.0, 1.10),
        side_windows=((-1.1, 0.95, 1.30, 2.20), (1.1, 0.95, 1.30, 2.20)),
    ),
}
ARCH_PILLARS = ((-18.2, 3.6), (-19.2, 10.6))
ARCH_Z = 10.5
STAIRS_MAIN = lay.STAIRS_MAIN
STAIRS_DOCK = lay.STAIRS_DOCK
BRIDGE = dict(a=(4.9, 4.5), b=(14.0, 10.9), z=11.0, w=3.0, hump=1.4)
DOCK = dict(a=(5.6, -9.6), b=(14.4, -10.6), w=2.8, z=0.8)
BOAT = dict(c=(11.6, -13.4), rz=math.radians(-75), L=6.0)
UPPER_FALLS_TOP = (7.7, 16.3, 20.4)
SPRING_PATH = [(-0.8, 15.5, 21.15), (1.2, 15.6, 21.0), (3.3, 15.9, 20.85), (5.2, 17.25, 20.7), (6.79, 17.36, 20.58)]
LAKE_ROCKS = [(6.65, -14.87, 0.9), (17.4, -1.8, 1.3)]
PINES = [(-18.6, -16.9, 5.3), (-17.1, -18.4, 4.7), (-18.1, -5.6, 4.9), (-11.9, -5.0, 4.4)]
VILLAGE_TREES = [(-3.7, -15.4, 4.3), (1.6, -5.1, 4.1), (-4.15, -3.25, 3.65), (12.5, 15.3, 3.6)]

rng_global = random.Random(11)


# ---------------- vật liệu ----------------

def emissive(m, rgb, strength):
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return m


def root_bark_material(name):
    """Vỏ rễ bạc vân ngọc hữu cơ đồng bộ sắc độ với Đại Cổ Thụ TRELLIS (vân loang mềm mịn, không sọc vằn xoắn ốc)."""
    res = 512
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / res
    tau = 2 * math.pi
    m1 = 0.5 + 0.5 * np.sin(tau * (2.0 * x + 1.0 * y) + 0.7 * np.sin(tau * (1.0 * x - 2.0 * y)))
    m2 = 0.5 + 0.5 * np.cos(tau * (3.0 * x - 2.0 * y) + 0.6 * np.sin(tau * (2.0 * x + 3.0 * y)))
    ridge = np.clip(0.28 + 0.44 * m1 + 0.28 * m2, 0.0, 1.0)[..., None]
    silver_hi = np.array((0.60, 0.66, 0.64), np.float32)
    jade_groove = np.array((0.26, 0.48, 0.45), np.float32)
    col = jade_groove[None, None] * (1.0 - ridge) + silver_hi[None, None] * ridge
    orm = np.stack([0.82 + 0.18 * ridge[..., 0], 0.62 - 0.10 * ridge[..., 0], np.zeros_like(x)], -1)
    gx = (np.roll(ridge[..., 0], -1, 1) - np.roll(ridge[..., 0], 1, 1)) * 1.4
    gy = (np.roll(ridge[..., 0], -1, 0) - np.roll(ridge[..., 0], 1, 0)) * 1.4
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_basecolor.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * n, kit.BAKED_DIR / f"{name}_normal.jpg", is_data=True)
    ei = kit.save_np_img(jade_groove[None, None] * (1.0 - ridge) * 0.25, kit.BAKED_DIR / f"{name}_emit.jpg")
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.65, emit_img=ei, emit_strength=0.16)


WATER_SHALLOW, WATER_CAUSTIC = (0.22, 0.72, 0.70), (0.62, 0.97, 0.92)


def falls_streak_material(name):
    res = 512
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / res
    tau = 2 * math.pi
    rng = np.random.default_rng(7)
    streak = np.zeros_like(x)
    for k in range(1, 18):
        ph, ph2 = rng.uniform(0, tau, 2)
        streak += (1.0 / k ** 0.7) * np.sin(tau * k * x + ph + 0.35 * np.sin(tau * y + ph2))
    streak = (streak - streak.min()) / (np.ptp(streak) + 1e-6)
    deep = np.array(WATER_SHALLOW, np.float32)
    light = np.array(WATER_CAUSTIC, np.float32)
    white = np.array((0.90, 0.97, 0.96), np.float32)
    mid = np.clip(streak / 0.6, 0, 1)[..., None]
    foam = np.clip((streak - 0.5) / 0.4, 0, 1) ** 1.1
    col = (deep[None, None] * (1 - mid) + light[None, None] * mid) * (1 - 0.8 * foam[..., None]) + white[None, None] * (0.8 * foam[..., None])
    col = col * (0.92 + 0.08 * np.sin(tau * (2 * y + 0.3 * np.sin(tau * x)))[..., None])
    orm = np.stack([np.ones_like(x), 0.22 + 0.25 * foam, np.zeros_like(x)], -1)
    gx = (np.roll(streak, -1, 1) - np.roll(streak, 1, 1)) * 2.5
    n = np.stack([-gx, np.zeros_like(gx), np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_basecolor.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * n, kit.BAKED_DIR / f"{name}_normal.jpg", is_data=True)
    ei = kit.save_np_img(light[None, None] * (0.25 + 0.45 * foam[..., None]), kit.BAKED_DIR / f"{name}_emit.jpg")
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.8, emit_img=ei, emit_strength=0.45)


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "grass": ph(f"{P}_grass", "aerial_grass_rock", base_override_linear=(0.34, 0.45, 0.12), contrast=1.6, res=1024),
        "moss": ph(f"{P}_moss", "mossy_rock", tint_rgb=(0.62, 0.86, 0.42), contrast=1.3, res=1024),
        "rock": ph(f"{P}_granite", "rock_face_03", base_override_linear=(0.31, 0.32, 0.33), contrast=1.8, ao_strength=0.8, normal_strength=1.8, res=1024),
        "rock_dark": ph(f"{P}_granite_dark", "rock_face_03", base_override_linear=(0.25, 0.26, 0.27), contrast=1.5, ao_strength=0.7, normal_strength=1.6, res=1024),
        "rock_moss": ph(f"{P}_rock_moss", "mossy_rock", tint_rgb=(0.62, 0.80, 0.42), contrast=1.3, normal_strength=1.4, res=1024),
        "cliff": ph(f"{P}_cliff", "cliff_side", base_override_linear=(0.33, 0.33, 0.32), contrast=1.4, normal_strength=1.4, res=1024),
        "slab": ph(f"{P}_slab", "rock_face_03", base_override_linear=(0.46, 0.45, 0.42), contrast=1.2, res=512),
        "sand": ph(f"{P}_lakebed", "aerial_sand", base_override_linear=(0.36, 0.40, 0.34), contrast=1.4, res=512),
        # Đường đá cuội suối & phiến đá núi tự nhiên: nền cát sỏi núi ấm dịu + phiến cuội đa cỡ khít mạch
        "mortar": ph(f"{P}_path_bed", "aerial_sand", base_override_linear=(0.36, 0.34, 0.27), contrast=1.35, normal_strength=1.45, res=512),
        "cobble": ph(f"{P}_cobble", "mossy_cobblestone", base_override_linear=(0.43, 0.42, 0.37), contrast=1.32, normal_strength=1.35, res=512),
        "cobble_warm": ph(f"{P}_cobble_warm", "rock_face_03", base_override_linear=(0.48, 0.44, 0.36), contrast=1.28, normal_strength=1.3, res=512),
        "cobble_moss": ph(f"{P}_cobble_moss", "mossy_stone_wall", tint_rgb=(0.80, 0.88, 0.68), contrast=1.25, normal_strength=1.3, res=512),
        "curb": ph(f"{P}_curb_stone", "mossy_stone_wall", tint_rgb=(0.74, 0.78, 0.66), contrast=1.35, normal_strength=1.45, res=512),
        "flag": ph(f"{P}_flagstone", "rock_face_03", base_override_linear=(0.45, 0.44, 0.39), contrast=1.32, normal_strength=1.35, res=512),
        "flag_warm": ph(f"{P}_flagstone_warm", "old_stone_wall_02", base_override_linear=(0.49, 0.45, 0.38), contrast=1.28, normal_strength=1.35, res=512),
        "block": ph(f"{P}_stone_block", "old_stone_wall_02", base_override_linear=(0.34, 0.35, 0.30), contrast=1.6, normal_strength=1.5, res=1024),
        "block_moss": ph(f"{P}_stone_block_moss", "mossy_stone_wall", tint_rgb=(0.82, 0.92, 0.72), contrast=1.25, res=1024),
        "chimney": ph(f"{P}_chimney", "mossy_stone_wall", tint_rgb=(0.75, 0.82, 0.62), contrast=1.4, normal_strength=1.5, res=512),
        "slate": ph(f"{P}_slate", "castle_wall_slates", base_override_linear=(0.26, 0.33, 0.40), contrast=1.55, normal_strength=1.35, res=1024),
        "slate_b": ph(f"{P}_slate_b", "castle_wall_slates", base_override_linear=(0.33, 0.39, 0.44), contrast=1.5, normal_strength=1.3, res=512),
        "timber": ph(f"{P}_timber", "fine_grained_wood", base_override_linear=(0.22, 0.13, 0.065), contrast=1.55, res=512),
        "plank": ph(f"{P}_plank", "brown_planks_03", base_override_linear=(0.32, 0.20, 0.11), contrast=1.25, res=512),
        "plaster": ph(f"{P}_plaster", "painted_plaster_wall", base_override_linear=(0.60, 0.53, 0.41), contrast=1.6, res=512),
        "window": emissive(ph(f"{P}_window_glass", "metal_plate", base_override_linear=(0.05, 0.08, 0.12), rough_scale=0.25, res=256),
                           (1.0, 0.56, 0.16), 1.75),
        "clay": ph(f"{P}_clay_pot", "red_laterite_soil_stones", base_override_linear=(0.45, 0.20, 0.10), contrast=1.0, res=256),
        "iron": ph(f"{P}_iron", "rusty_metal_03", base_override_linear=(0.12, 0.09, 0.07), metallic=0.7, res=256),
        "lamp": emissive(ph(f"{P}_lantern_glow", "painted_plaster_wall", base_override_linear=(0.90, 0.42, 0.08), contrast=0.4, res=256),
                         (1.0, 0.38, 0.04), 5.2),
        "bark": root_bark_material(f"{P}_silver_bark"),
        "bark_vein": root_bark_material(f"{P}_bark_vein"),
        "pine": ph(f"{P}_pine", "aerial_grass_rock", base_override_linear=(0.09, 0.25, 0.09), contrast=1.5, res=512),
        "leaf": ph(f"{P}_bush_leaf", "aerial_grass_rock", base_override_linear=(0.12, 0.31, 0.06), contrast=1.45, res=512),
        "leaf_warm": ph(f"{P}_canopy_leaf", "aerial_grass_rock", base_override_linear=(0.17, 0.37, 0.09), contrast=1.4, res=512),
        "flower": ph(f"{P}_flower", "painted_plaster_wall", base_override_linear=(0.88, 0.90, 0.84), contrast=0.4, res=256),
        "flower_gold": ph(f"{P}_flower_gold", "painted_plaster_wall", base_override_linear=(0.88, 0.68, 0.22), contrast=0.4, res=256),
        "flower_cyan": emissive(ph(f"{P}_flower_cyan", "painted_plaster_wall", base_override_linear=(0.35, 0.82, 0.78), contrast=0.4, res=256),
                                (0.25, 0.75, 0.72), 0.45),
        "water": kit.build_rippled_water_material(f"{P}_water", deep_rgb=(0.06, 0.44, 0.46), shallow_rgb=WATER_SHALLOW,
                                                  caustic_rgb=WATER_CAUSTIC, roughness=0.06, emit_strength=0.18),
        "water_cut": glassy(kit.build_rippled_water_material(f"{P}_water_cut", deep_rgb=(0.10, 0.50, 0.48), shallow_rgb=(0.30, 0.76, 0.70),
                                                             caustic_rgb=(0.55, 0.95, 0.85), roughness=0.05, emit_strength=0.10), 0.8),
        "falls_streak": falls_streak_material(f"{P}_falls_streak"),
        "foam": kit.build_rippled_water_material(f"{P}_foam", deep_rgb=(0.78, 0.90, 0.92), shallow_rgb=(0.95, 0.98, 0.98),
                                                 caustic_rgb=(1.0, 1.0, 1.0), roughness=0.4, emit_strength=0.2),
    }


def zf(ctx, x, y):
    return ground_z(ctx, x, y, default=lay.Z_WATER)


# ---------------- 1. địa hình kín từ lưới cao độ ----------------

def build_terrain(ctx, parent):
    xs, ys, Z, L = lay.heightfield()
    ctx.hf = (xs, ys, Z, L)
    n = len(xs)
    G = Geo()
    names = [r[0] for r in lay.REGIONS] + ["stream"]
    top_mat = {"plateau": "moss", "mid": "grass", "n4": "grass", "arch": "moss", "low": "grass", "lake": "sand", "stream": "sand"}
    V = [[G.bm.verts.new((xs[i], ys[j], Z[j, i])) for i in range(n)] for j in range(n)]
    for j in range(n - 1):
        for i in range(n - 1):
            q = [V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]]
            zs = [Z[j, i], Z[j, i + 1], Z[j + 1, i + 1], Z[j + 1, i]]
            steep = max(zs) - min(zs) > 0.45
            lab = names[max(L[j, i], L[j, i + 1], L[j + 1, i + 1], L[j + 1, i], key=lambda k: -1 if k < 0 else k)]
            G.face(q, "cliff" if steep else top_mat.get(lab, "grass"))
    border = [V[0][i] for i in range(n)] + [V[j][n - 1] for j in range(1, n)] + \
             [V[n - 1][i] for i in range(n - 2, -1, -1)] + [V[j][0] for j in range(n - 2, 0, -1)]
    low = [G.bm.verts.new((v.co.x, v.co.y, lay.Z_BOTTOM)) for v in border]
    for k in range(len(border)):
        kn = (k + 1) % len(border)
        a, b = border[k].co, border[kn].co
        is_lake = max(a.z, b.z) < lay.Z_WATER - 0.5
        G.face([border[k], low[k], low[kn], border[kn]], "slab" if is_lake else "cliff")
    G.face(low, "cliff")
    assert all(e.is_manifold for e in G.bm.edges), "địa hình phải là khối kín"
    ob = G.build(ctx, f"{P}_terrain", parent, uv=0.22)
    add_ground(ctx, ob)
    return ob


def water_cells(ctx, label, z_top, z_bot, mat_top, mat_side, name, parent, cut_mat=None, cut_y=None):
    xs, ys, Z, L = ctx.hf
    n = len(xs)
    lab = (L == label)
    cell = np.zeros((n - 1, n - 1), bool)
    cell |= lab[:-1, :-1] | lab[1:, :-1] | lab[:-1, 1:] | lab[1:, 1:]
    G = Geo()
    vt, vb = {}, {}

    def v(d, i, j, z):
        if (i, j) not in d:
            d[(i, j)] = G.bm.verts.new((xs[i], ys[j], z))
        return d[(i, j)]
    for j in range(n - 1):
        for i in range(n - 1):
            if not cell[j, i]:
                continue
            G.face([v(vt, i, j, z_top), v(vt, i + 1, j, z_top), v(vt, i + 1, j + 1, z_top), v(vt, i, j + 1, z_top)], mat_top)
            G.face([v(vb, i, j + 1, z_bot), v(vb, i + 1, j + 1, z_bot), v(vb, i + 1, j, z_bot), v(vb, i, j, z_bot)], mat_side)
            for (di, dj, a, b) in ((0, -1, (i, j), (i + 1, j)), (1, 0, (i + 1, j), (i + 1, j + 1)),
                                   (0, 1, (i + 1, j + 1), (i, j + 1)), (-1, 0, (i, j + 1), (i, j))):
                ii, jj = i + di, j + dj
                if 0 <= ii < n - 1 and 0 <= jj < n - 1 and cell[jj, ii]:
                    continue
                on_edge = not (0 <= ii < n - 1 and 0 <= jj < n - 1)
                G.face([v(vt, *b, z_top), v(vt, *a, z_top), v(vb, *a, z_bot), v(vb, *b, z_bot)],
                       (cut_mat or mat_side) if on_edge else mat_side)
    bmesh.ops.remove_doubles(G.bm, verts=G.bm.verts, dist=1e-5)
    if cut_y is not None:
        geom = list(G.bm.verts) + list(G.bm.edges) + list(G.bm.faces)
        bmesh.ops.bisect_plane(G.bm, geom=geom, dist=1e-5, plane_co=(0.0, cut_y, 0.0), plane_no=(0.0, 1.0, 0.0), clear_inner=True)
        bmesh.ops.holes_fill(G.bm, edges=[e for e in G.bm.edges if e.is_boundary], sides=0)
    return G.build(ctx, name, parent, uv=0.08)


# ---------------- 2. đá tảng granite (KÍN) ----------------

def rock_mesh(G, M, seed, sub=2, boxy=0.6, moss=0.35, mats=("rock", "rock_moss"), facets=3, rough=1.0):
    r = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    ph = [r.uniform(0, 6.3) for _ in range(6)]
    e = 2.0 / (1.0 + 2.5 * boxy)
    for v in bm.verts:
        d = v.co.normalized()
        s = Vector((math.copysign(abs(d.x) ** e, d.x), math.copysign(abs(d.y) ** e, d.y), math.copysign(abs(d.z) ** e, d.z)))
        s = d.lerp(s / max(1e-6, s.length), 0.8)
        k = 1.0 + rough * (0.16 * math.sin(3.1 * d.x + ph[0]) * math.cos(2.7 * d.y + ph[1]) + 0.08 * math.sin(6.3 * d.z + 5.1 * d.x + ph[2])
                           + 0.05 * math.sin(11.0 * d.y + 9.0 * d.z + ph[3]))
        k -= 0.07 * max(0.0, math.cos(9.0 * math.atan2(d.y, d.x) + ph[4])) ** 8
        v.co = s * k
    for _ in range(facets):
        a = r.uniform(0, 2 * math.pi)
        n = Vector((math.cos(a), math.sin(a), r.uniform(-0.5, 0.9))).normalized()
        dcut = r.uniform(0.62, 0.85)
        for v in bm.verts:
            h = v.co.dot(n)
            if h > dcut:
                v.co -= n * (h - dcut)
    vmap = {}
    for v in bm.verts:
        vmap[v] = G.bm.verts.new(M @ v.co)
    for f in bm.faces:
        up = (M.to_3x3() @ f.normal).normalized().z
        G.face([vmap[v] for v in f.verts], mats[1] if up > 0.62 and r.random() < moss + 0.4 else mats[0])
    bm.free()


def rock_pile(ctx, name, parent, items, sub=2, mats=("rock", "rock_moss"), uv=0.35):
    G = Geo()
    for c, s, rz, tilt, seed, boxy in items:
        M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Diagonal((*s, 1.0))
        rock_mesh(G, M, seed, sub=sub, boxy=boxy, mats=mats)
    return G.build(ctx, name, parent, uv=uv, smooth=True)


def build_cliff_rocks(ctx, parent):
    g = group(ctx, f"{P}_cliff_rocks_grp", parent)
    xs, ys, Z, L = ctx.hf
    rng = random.Random(5)
    n = len(xs)
    step = xs[1] - xs[0]
    items = []

    def zat(x, y):
        i = int(np.clip(round((x + HALF) / step), 0, n - 1))
        j = int(np.clip(round((y + HALF) / step), 0, n - 1))
        return Z[j, i]

    blocked = ctx.rock_blocked
    perim = []
    for t in np.arange(-HALF, HALF, 1.45):
        perim += [((t, -HALF), (0, -1)), ((HALF, t), (1, 0)), ((-t, HALF), (0, 1)), ((-HALF, -t), (-1, 0))]
    for (x, y), (nx, ny) in perim:
        ztop = zat(x, y)
        if ztop < lay.Z_WATER - 0.5:
            continue
        tall = nx > 0.5
        if blocked(x, y, 1.5):
            ztop -= 2.0
        zc = lay.Z_BOTTOM - 0.6
        while zc < ztop - 0.9:
            big = rng.random() < 0.2
            h = rng.uniform(2.0, 3.4) if tall else rng.uniform(1.0, 2.1) * (1.4 if big else 1.0)
            w = rng.uniform(1.0, 1.6) if tall else rng.uniform(1.2, 2.6) * (1.3 if big else 1.0)
            if zc + 2 * h > ztop - 0.25:
                h = (ztop - 0.25 - zc) / 2
            if h < 0.45:
                break
            low = zc < lay.Z_BOTTOM + 1.0
            out = rng.uniform(0.05, 0.4) - (0.35 if low else 0.0)
            cz = zc + h
            px, py = x + rng.uniform(-0.5, 0.5) * abs(ny), y + rng.uniform(-0.5, 0.5) * abs(nx)
            items.append(((px + nx * (out - 0.45), py + ny * (out - 0.45), cz), (w, rng.uniform(0.9, 1.3), h),
                          math.atan2(ny, nx) + math.pi / 2 + rng.uniform(-0.25, 0.25), rng.uniform(-0.1, 0.1), rng.randint(0, 10 ** 6),
                          rng.uniform(0.7, 0.95)))
            zc += h * rng.uniform(1.4, 1.9)
    perim_items = items
    items = []
    feet = {}
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for kk in (1, 2):
            Zs = np.full_like(Z, -1e9)
            js = slice(max(0, -dj * kk), n - max(0, dj * kk))
            is_ = slice(max(0, -di * kk), n - max(0, di * kk))
            jd = slice(max(0, dj * kk), n - max(0, -dj * kk))
            id_ = slice(max(0, di * kk), n - max(0, -di * kk))
            Zs[js, is_] = Z[jd, id_]
            jj, ii = np.nonzero(Zs - Z >= 1.5)
            for j, i in zip(jj, ii):
                key = (int((xs[i] + HALF) / 1.4), int((ys[j] + HALF) / 1.4))
                diff = Zs[j, i] - Z[j, i]
                if key not in feet or diff > feet[key][4]:
                    feet[key] = (i, j, di, dj, diff)
    for (i, j, di, dj, hgt) in feet.values():
        x, y, z0 = xs[i], ys[j], Z[j, i]
        if blocked(x, y):
            continue
        zmax = z0 + hgt
        zc = z0 - 0.4
        while zc < zmax - 0.7:
            h = min(hgt * 0.42, rng.uniform(1.2, 2.5))
            items.append(((x - di * rng.uniform(0.0, 0.4), y - dj * rng.uniform(0.0, 0.4), zc + h * 0.85),
                          (rng.uniform(1.1, 2.1), rng.uniform(0.9, 1.4), h), math.atan2(dj, di) + math.pi / 2 + rng.uniform(-0.4, 0.4),
                          rng.uniform(-0.12, 0.12), rng.randint(0, 10 ** 6), rng.uniform(0.7, 0.95)))
            zc += h * 1.55
    n_before = len(items)
    items = perim_items + [it for it in items if not blocked(it[0][0], it[0][1], max(it[1][0], it[1][1]), it[0][2] + it[1][2])]
    # Lớp đá granite phủ rêu che kín 100% mảng vách thẳng đứng dưới rễ trái-trước (ôm sát mặt vách y ≈ 5.8..6.8, z=11→16.8 m)
    extra_plateau_cliff = [
        ((-12.7, 7.55, 12.3), (1.35, 1.12, 1.65), 0.22, 0.06, 8800, 0.80),
        ((-12.5, 7.75, 14.8), (1.30, 1.08, 1.55), -0.18, -0.05, 8810, 0.78),
        ((-11.3, 6.65, 12.2), (1.48, 1.18, 1.68), 0.15, 0.08, 8801, 0.80),
        ((-11.1, 6.85, 14.8), (1.42, 1.12, 1.60), -0.20, -0.06, 8802, 0.78),
        ((-9.6, 6.22, 12.2), (1.52, 1.18, 1.68), 0.25, 0.05, 8803, 0.82),
        ((-9.5, 6.42, 14.8), (1.45, 1.12, 1.60), -0.15, 0.06, 8804, 0.78),
        ((-7.9, 6.08, 12.2), (1.52, 1.18, 1.70), 0.10, -0.05, 8805, 0.82),
        ((-7.8, 6.28, 14.9), (1.46, 1.12, 1.62), -0.25, 0.08, 8806, 0.80),
        ((-6.2, 6.10, 12.3), (1.45, 1.12, 1.65), 0.18, 0.04, 8807, 0.82),
        ((-6.1, 6.30, 14.9), (1.40, 1.08, 1.58), -0.12, 0.05, 8808, 0.80),
        ((-10.4, 6.40, 13.5), (1.32, 1.08, 1.42), 0.32, -0.04, 8811, 0.76),
        ((-8.7, 6.12, 13.6), (1.35, 1.10, 1.45), -0.28, 0.05, 8812, 0.76),
        ((-7.0, 6.08, 13.6), (1.32, 1.08, 1.45), 0.20, -0.06, 8813, 0.78),
        # Đá sườn đồi phía bắc cầu thang chính — lùi cách tim thang >= 2,40 m để 100% mặt bậc thông thoáng không vướng đá!
        ((-10.65, 0.10, 7.1), (1.05, 0.84, 1.22), 0.35, 0.08, 8821, 0.76),
        ((-9.05, 1.40, 8.3), (1.08, 0.86, 1.28), 0.42, 0.06, 8822, 0.78),
        ((-7.45, 2.60, 9.4), (1.05, 0.84, 1.22), 0.38, -0.05, 8823, 0.78),
    ]
    items.extend(extra_plateau_cliff)
    print(f"[A2R] đá mép {len(perim_items)}, đá vách trong {n_before} → {len(items) - len(perim_items)} sau vùng cấm")
    rocks = []
    for k in range(0, len(items), 60):
        rb = rock_pile(ctx, f"{P}_cliff_rocks_{k // 60}", g, items[k:k + 60], sub=2)
        rocks.append(rb)
    return g, len(items)


# ---------------- 3. nước: hồ, suối, 2 thác (BẢO TOÀN 100%) ----------------

def falls_curtain(ctx, name, parent, top, z_bot, width, er, out, mat="falls_streak"):
    top, er, out = Vector(top), Vector(er).normalized(), Vector(out).normalized()
    H = top.z - z_bot
    nr, nc = 26, 14
    front, back = [], []
    for i in range(nr + 1):
        t = i / nr
        z = top.z - H * t
        arc = 0.35 * math.sin(min(1.0, t * 4.0) * math.pi / 2) - 0.12 * t
        w = width * (0.92 + 0.12 * t) / 2
        rf, rb = [], []
        for j in range(nc + 1):
            c = -1.0 + 2.0 * j / nc
            ripple = 0.03 * math.sin(c * 9.0 + t * 3.0) + 0.015 * math.sin(c * 21.0 - t * 6.0)
            edge = 0.05 * (1 - c * c)
            p_ = top + er * (c * w + 0.04 * math.sin(t * 9.0 + c * 2.0) * abs(c)) + out * (arc + ripple + edge)
            p_.z = z
            rf.append(p_)
            rb.append(p_ - out * (0.03 + 0.06 * (1 - c * c)))
        front.append(rf)
        back.append(rb)
    G = Geo()
    F = [[G.bm.verts.new(p_) for p_ in r] for r in front]
    B = [[G.bm.verts.new(p_) for p_ in r] for r in back]
    for i in range(nr):
        for j in range(nc):
            G.face([F[i][j], F[i + 1][j], F[i + 1][j + 1], F[i][j + 1]], mat)
            G.face([B[i][j + 1], B[i + 1][j + 1], B[i + 1][j], B[i][j]], mat)
        for j, sgn in ((0, 1), (nc, -1)):
            q = [F[i][j], B[i][j], B[i + 1][j], F[i + 1][j]]
            G.face(q if sgn > 0 else list(reversed(q)), mat)
    for i, sgn in ((0, 1), (nr, -1)):
        for j in range(nc):
            q = [F[i][j], F[i][j + 1], B[i][j + 1], B[i][j]]
            G.face(q if sgn > 0 else list(reversed(q)), mat)
    ob = G.build(ctx, name, parent, uv=1.0, smooth=True)
    uv = ob.data.uv_layers.active.data
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            co = ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv[li].uv = (Vector(co).dot(er) * 0.32, co.z * 0.05)
    return ob


def splash(G, c, radius, seed, mat="foam"):
    r = random.Random(seed)
    for _ in range(9):
        a, d = r.uniform(0, 2 * math.pi), r.uniform(0, radius * 0.55)
        cc = Vector((c[0] + d * math.cos(a), c[1] + d * math.sin(a), c[2] + r.uniform(0.0, 0.25)))
        s = r.uniform(0.45, 0.9) * radius * 0.45
        M = Matrix.Translation(cc) @ Matrix.Diagonal((s, s * r.uniform(0.7, 1.0), s * 0.55, 1.0))
        rock_mesh(G, M, r.randint(0, 10 ** 6), sub=2, boxy=0.0, moss=-1.0, mats=(mat, mat))
    for k in range(3):
        R0 = radius * (0.8 + 0.45 * k)
        a0 = r.uniform(0, 2 * math.pi)
        seg = 18
        inner, outer = [], []
        for i in range(seg + 1):
            a = a0 + 1.9 * math.pi * i / seg
            w = 0.07 * (1 - abs(2 * i / seg - 1))
            inner.append(G.bm.verts.new((c[0] + (R0 - w) * math.cos(a), c[1] + (R0 - w) * math.sin(a), lay.Z_WATER + 0.02)))
            outer.append(G.bm.verts.new((c[0] + (R0 + w) * math.cos(a), c[1] + (R0 + w) * math.sin(a), lay.Z_WATER + 0.02)))
        for i in range(seg):
            if i % 5 == 4:
                continue
            G.face([inner[i], outer[i], outer[i + 1], inner[i + 1]], mat)


def lower_falls_mouth(ctx):
    xs, ys, Z, L = ctx.hf
    step = xs[1] - xs[0]
    fy = lay.LOWER_FALLS_Y
    j = int(np.searchsorted(ys, fy)) - 1
    xc = next(ax + (bx - ax) * (fy - ay) / (by - ay)
              for (ax, ay), (bx, by) in zip(lay.STREAM_PATH, lay.STREAM_PATH[1:]) if min(ay, by) <= fy <= max(ay, by))
    low = Z[j] < lay.Z_STREAM_BED - 0.5
    i0 = i1 = int(np.argmin(np.where(low, np.abs(xs - xc), np.inf)))
    while i0 > 0 and low[i0 - 1]:
        i0 -= 1
    while i1 < len(xs) - 1 and low[i1 + 1]:
        i1 += 1
    return float(xs[i0] - step / 2), float(xs[i1] + step / 2)


def build_water(ctx, parent):
    g = group(ctx, f"{P}_water_grp", parent)
    lake_k = lay.region_index("lake")
    water_cells(ctx, lake_k, lay.Z_WATER, lay.Z_BED, "water", "water_cut", f"{P}_lake_water", g, cut_mat="water_cut")
    fy = lay.LOWER_FALLS_Y
    x0, x1 = lower_falls_mouth(ctx)
    ctx.lower_falls_mouth = (x0, x1)
    lip = ((x0 + x1) / 2, fy)
    ctx.lip = lip
    er = Vector((1.0, 0.0, 0.0))
    out = Vector((0.0, -1.0, 0.0))
    ctx.stream_cut = (lip[0], lip[1], out.x, out.y)
    water_cells(ctx, len(lay.REGIONS), lay.Z_STREAM, lay.Z_STREAM_BED, "water", "water", f"{P}_stream_water", g, cut_y=fy)
    width = (x1 - x0) + 0.5
    lp = Vector((lip[0], fy - 0.05, 0))
    falls_curtain(ctx, f"{P}_lower_falls", g, (lp.x, lp.y, lay.Z_STREAM + 0.03), lay.Z_WATER - 0.1, width, er, out)
    G = Geo()
    w2 = width * 0.92 / 2
    rows = []
    for k in range(5):
        t = k / 4
        y = fy + 0.7 * (1 - t) - 0.05 * t
        rows.append([G.bm.verts.new((lip[0] + o, y, lay.Z_STREAM + 0.02 + 0.01 * t)) for o in (-w2, -w2 / 3, w2 / 3, w2)])
    for ra, rb in zip(rows, rows[1:]):
        for j in range(3):
            G.face([ra[j], ra[j + 1], rb[j + 1], rb[j]], "falls_streak")
    lob = G.build(ctx, f"{P}_lower_falls_lip", g, uv=0.9)
    luv = lob.data.uv_layers.active.data
    for poly in lob.data.polygons:
        for li in poly.loop_indices:
            co = lob.data.vertices[lob.data.loops[li].vertex_index].co
            luv[li].uv = (Vector(co).dot(er) * 0.32, (Vector(co).dot(out) - co.z) * 0.05)
    items = []
    rng = random.Random(77)
    for sgn in (-1, 1):
        for k, zc in enumerate((8.6, 5.6, 2.7, 0.2)):
            c = Vector((lip[0], lip[1], 0)) + er * sgn * (width / 2 + 0.85 + rng.uniform(-0.15, 0.25)) + out * (0.2 + 0.25 * k)
            items.append(((c.x, c.y, zc), (rng.uniform(1.0, 1.3), rng.uniform(0.9, 1.2), rng.uniform(1.5, 1.8)),
                          math.atan2(out.y, out.x) + rng.uniform(-0.3, 0.3), rng.uniform(-0.1, 0.1), 500 + 10 * k + sgn, 0.85))
    rock_pile(ctx, f"{P}_lower_falls_rocks", g, items)
    G = Geo()
    ft = Vector(UPPER_FALLS_TOP)
    _fwd, cam_r, _u, _f = lay._basis()
    er = Vector((cam_r[0], cam_r[1], 0)).normalized()
    dv = Vector((-er.y, er.x, 0))
    if dv.dot(Vector(lay.CAM_LOC) - ft) > 0:
        dv = -dv
    notch = Vector(SPRING_PATH[-1][:2] + (0.0,))
    falls_curtain(ctx, f"{P}_upper_falls", g, ft, lay.Z_STREAM - 0.1, 2.1, er, -dv)
    G = Geo()
    rows = []
    for k in range(7):
        t = k / 6
        c = notch.lerp(Vector((ft.x, ft.y, 0)), t) - dv * 0.08 * t
        z = SPRING_PATH[-1][2] + 0.04 - (SPRING_PATH[-1][2] - ft.z + 0.04) * t ** 2
        rows.append([G.bm.verts.new((c.x + er.x * o, c.y + er.y * o, z)) for o in (-1.05, -0.35, 0.35, 1.05)])
    for ra, rb in zip(rows, rows[1:]):
        for j in range(3):
            G.face([ra[j], ra[j + 1], rb[j + 1], rb[j]], "falls_streak")
    G.build(ctx, f"{P}_upper_falls_lip", g, uv=0.9)
    rng = random.Random(78)
    G = Geo()
    for (ax, ay, az), (bx, by, bz) in zip(SPRING_PATH, SPRING_PATH[1:]):
        G.beam((ax, ay, az), (bx, by, bz), 1.5, 0.16, "water")
    sx, sy, sz = SPRING_PATH[0]
    G.cyl(Matrix.Translation((sx - 0.3, sy + 0.1, sz - 0.2)), 1.25, 1.25, 0.0, 0.28, 16, "water")
    G.build(ctx, f"{P}_upper_spring_stream", g, uv=0.4)
    rz_er = math.atan2(er.y, er.x)
    lip = Vector((ft.x, ft.y, 0))
    items = [((*(lip + dv * 1.05)[:2], (lay.Z_STREAM + ft.z) / 2), (2.1, 0.75, (ft.z - lay.Z_STREAM) / 2 + 0.2), rz_er, 0.0, 601, 0.9)]
    for sgn in (-1, 1):
        for k, zc in enumerate((11.0, 13.8, 16.6, 19.4)):
            c = lip + er * sgn * (2.0 + rng.uniform(-0.05, 0.15)) + dv * (0.35 + rng.uniform(-0.15, 0.15))
            items.append(((c.x, c.y, zc), (rng.uniform(0.95, 1.15), rng.uniform(0.9, 1.2), rng.uniform(1.4, 1.65)), rz_er + rng.uniform(-0.3, 0.3),
                          rng.uniform(-0.1, 0.1), 610 + 10 * k + sgn, 0.85))
    for sgn in (-1, 1):
        c = notch + er * sgn * 1.6
        items.append(((c.x, c.y, SPRING_PATH[-1][2] + 0.5), (1.0, 1.3, 0.95), rz_er + 0.2 * sgn, 0.05, 620 + sgn, 0.85))
    c = notch + dv * 1.2
    items.append(((c.x, c.y, SPRING_PATH[-1][2] + 1.4), (2.4, 1.1, 1.1), rz_er, -0.15, 625, 0.85))
    for k, ((x, y, z), (x2, y2, z2)) in enumerate(zip(SPRING_PATH, SPRING_PATH[1:])):
        seg = Vector((x2 - x, y2 - y, 0))
        nrm = Vector((-seg.y, seg.x, 0)).normalized()
        mid = Vector(((x + x2) / 2, (y + y2) / 2, 0))
        zg = zf(ctx, mid.x, mid.y) - 0.5
        hh = max(0.8, (min(z, z2) - 0.12 - zg) / 2)
        items.append(((mid.x, mid.y, min(z, z2) - 0.12 - hh), (seg.length / 2 + 0.6, 1.5, hh), math.atan2(seg.y, seg.x), 0.0, 640 + k, 0.85))
        for sgn in (-1, 1):
            for j in range(2):
                q = Vector((x, y, 0)) + seg * (0.3 + 0.4 * j) + nrm * sgn * 1.05
                items.append(((q.x, q.y, (z + z2) / 2 + 0.15), (rng.uniform(0.55, 0.75), 0.5, rng.uniform(0.45, 0.6)),
                              rng.uniform(0, 3), rng.uniform(-0.15, 0.15), 660 + 10 * k + 2 * j + sgn, 0.8))
    for j in range(7):
        a_ = 2 * math.pi * j / 7 + 0.4
        items.append(((sx - 0.3 + 1.45 * math.cos(a_), sy + 0.1 + 1.45 * math.sin(a_), sz + 0.05),
                      (0.6, 0.55, 0.5), a_, 0.1, 700 + j, 0.8))
    rock_pile(ctx, f"{P}_upper_falls_rocks", g, items)
    rock_pile(ctx, f"{P}_lake_rocks", g, [((x, y, 0.05), (r, r * 0.8, r * 0.6), k * 1.3, 0.05, 900 + k, 0.5)
                                         for k, (x, y, r) in enumerate(LAKE_ROCKS)])
    G = Geo()
    splash(G, (ctx.lip[0] + out.x * 1.3, ctx.lip[1] + out.y * 1.3, lay.Z_WATER), 2.4, 1)
    splash(G, (lay.POOL_C[0] - 0.3, lay.POOL_C[1] + 0.8, lay.Z_STREAM), 1.4, 2)
    G.build(ctx, f"{P}_falls_splash", g, uv=0.3, smooth=True)
    return g


# ---------------- 4. kiến trúc: ĐÚNG 2 CĂN NHÀ KHUNG GỖ MÁI ĐÁ CÂN ĐỐI ----------------

def gable_roof(G, w, d, wall, rise, ov, ov_g, mat="slate", sag=0.22, shingle=True, rng=None):
    rng = rng or random.Random(1)
    half = w / 2 + ov
    zr = wall + rise
    for s in (-1, 1):
        rows = max(4, int(math.hypot(half, rise + ov * rise / (w / 2)) / 0.32))

        def P_(t, y):
            x = s * half * t
            z = zr - (rise + ov * rise / (w / 2)) * t - sag * math.sin(math.pi * t) * (1 - t * 0.3)
            return Vector((x, y, z))

        y0, y1 = -d / 2 - ov_g, d / 2 + ov_g
        ts = [k / 8 for k in range(9)]
        top = [[G.bm.verts.new(P_(t, y)) for t in ts] for y in (y0, y1)]
        bot = [[G.bm.verts.new(P_(t, y) - Vector((0, 0, 0.15))) for t in ts] for y in (y0, y1)]
        for k in range(8):
            q = [top[0][k], top[0][k + 1], top[1][k + 1], top[1][k]]
            G.face(q if s > 0 else list(reversed(q)), "timber")
            q = [bot[1][k], bot[1][k + 1], bot[0][k + 1], bot[0][k]]
            G.face(q if s > 0 else list(reversed(q)), "timber")
            for yi in (0, 1):
                q = [top[yi][k], bot[yi][k], bot[yi][k + 1], top[yi][k + 1]]
                G.face(q if (s > 0) == (yi == 0) else list(reversed(q)), "timber")
        G.face([top[0][8], top[1][8], bot[1][8], bot[0][8]] if s > 0 else [bot[0][8], bot[1][8], top[1][8], top[0][8]], "timber")
        G.face([bot[0][0], bot[1][0], top[1][0], top[0][0]] if s > 0 else [top[0][0], top[1][0], bot[1][0], bot[0][0]], "timber")
        n_raf = max(4, int((y1 - y0) / 0.85))
        for kr in range(n_raf + 1):
            yr = y0 + 0.25 + (y1 - y0 - 0.5) * kr / n_raf
            pe = P_(0.98, yr)
            G.box((pe.x - s * 0.12, yr, pe.z - 0.18), (0.28, 0.10, 0.12), "timber")
        if not shingle:
            continue
        for r_ in range(rows):
            t = (r_ + 0.5) / rows
            y = y0 + (rng.uniform(0, 0.22) if r_ % 2 else 0.22)
            while y < y1 - 0.14:
                sw = rng.uniform(0.34, 0.48)
                ya, yb = y, min(y + sw, y1)
                y += sw
                pa, pb = P_(max(0.0, t - 0.6 / rows), (ya + yb) / 2), P_(min(1.0, t + 0.75 / rows), (ya + yb) / 2)
                c = (pa + pb) / 2 + Vector((0, 0, 0.085 + rng.uniform(0, 0.03)))
                ang = math.atan2(pb.z - pa.z, (pb.x - pa.x)) + s * math.radians(10)
                M = Matrix.Translation(c) @ Matrix.Rotation(-ang, 4, "Y") @ Matrix.Rotation(rng.uniform(-0.04, 0.04), 4, "Z")
                G.box((0, 0, 0), ((pb - pa).length, yb - ya - 0.035, 0.085), "slate_b" if rng.random() < 0.32 else mat, M=M, c=0.015)
    G.beam((0, -d / 2 - ov_g, zr + 0.05), (0, d / 2 + ov_g, zr + 0.05), 0.28, 0.20, "slate")


def bargeboards(G, w, d, wall, rise, ov, ov_g, y, mat="timber", sag=0.22):
    half = w / 2 + ov
    zr = wall + rise
    for s in (-1, 1):
        pts = []
        for k in range(13):
            t = k / 12
            pts.append((s * half * t, y, zr - (rise + ov * rise / (w / 2)) * t - sag * math.sin(math.pi * t) * 0.7 + 0.11))
        pts[-1] = (pts[-1][0] + s * 0.20, y, pts[-1][2] + 0.26)
        for a, b in zip(pts, pts[1:]):
            G.beam(a, b, 0.14, 0.36, mat)
        for k in range(1, 11, 2):
            a = Vector(pts[k])
            G.box((a.x, y + math.copysign(0.08, y), a.z - 0.24), (0.11, 0.06, 0.11), mat)
    G.lathe(Matrix.Translation((0, y, zr - 0.15)), [(0.0, 0.0), (0.09, 0.08), (0.05, 0.42), (0.09, 0.54), (0.0, 0.68)], 8, mat)


def timber_wall(G, x0, x1, y, z0, z1, axis="x", door=None, windows=(), braces=True, out=-1, flower_box=False):
    def put(a, b, z_a, z_b, w=0.18, mat="timber"):
        if axis == "x":
            G.beam((a, y + out * 0.055, z_a), (b, y + out * 0.055, z_b), w, w, mat)
        else:
            G.beam((y + out * 0.055, a, z_a), (y + out * 0.055, b, z_b), w, w, mat)

    L = x1 - x0
    for x in (x0, x1):
        put(x, x, z0, z1, 0.20)
    put(x0, x1, z0 + 0.09, z0 + 0.09, 0.19)
    put(x0, x1, z1 - 0.09, z1 - 0.09, 0.19)
    z_mid = z0 + (z1 - z0) * 0.47
    put(x0, x1, z_mid, z_mid, 0.14)
    nps = max(2, int(L / 1.25))
    for k in range(1, nps):
        x = x0 + L * k / nps
        if door and abs(x - door[0]) < door[1] / 2 + 0.22:
            continue
        if any(abs(x - wx) < ww / 2 + 0.14 for wx, ww, _, _ in windows):
            continue
        put(x, x, z0, z1, 0.16)
    if braces:
        span_b = min(1.25, L * 0.28)
        for xa, xb in ((x0 + 0.12, x0 + span_b), (x1 - 0.12, x1 - span_b)):
            if door and min(xa, xb) - 0.15 < door[0] < max(xa, xb) + 0.15:
                continue
            put(xa, xb, z_mid, z1 - 0.1, 0.14)
            put(xa, xb, z_mid, z0 + 0.1, 0.14)

    def rect(cx, w, za, zb, mat, dep, off=0.0):
        if axis == "x":
            G.box((cx, y + out * (off + dep / 2), (za + zb) / 2), (w, dep, zb - za), mat)
        else:
            G.box((y + out * (off + dep / 2), cx, (za + zb) / 2), (dep, w, zb - za), mat)

    if door:
        cx, dw = door
        rect(cx, dw, z0, z0 + 2.12, "plank", 0.09)
        for dx in (-dw / 2 - 0.08, dw / 2 + 0.08):
            put(cx + dx, cx + dx, z0, z0 + 2.22, 0.16)
        put(cx - dw / 2 - 0.12, cx + dw / 2 + 0.12, z0 + 2.22, z0 + 2.22, 0.18)
        for dz in (0.45, 1.55):
            put(cx - dw / 2, cx + dw / 2, z0 + dz, z0 + dz, 0.07)
    for cx, ww, za, zb in windows:
        rect(cx, ww, za, zb, "window", 0.06)
        put(cx - ww / 2 - 0.07, cx + ww / 2 + 0.07, za - 0.06, za - 0.06, 0.12)
        put(cx - ww / 2 - 0.07, cx + ww / 2 + 0.07, zb + 0.06, zb + 0.06, 0.12)
        for dx in (-ww / 2 - 0.06, 0.0, ww / 2 + 0.06):
            put(cx + dx, cx + dx, za, zb, 0.07 if dx == 0 else 0.11)
        put(cx - ww / 2, cx + ww / 2, (za + zb) / 2, (za + zb) / 2, 0.06)
        if flower_box:
            rect(cx, ww + 0.16, za - 0.28, za - 0.08, "plank", 0.24, off=0.04)
            rect(cx, ww + 0.08, za - 0.08, za + 0.04, "leaf", 0.18, off=0.06)


def chimney(G, x, y, z0, z1, s=1.12, pots=2):
    G.box((x, y, (z0 + z1) / 2), (s, s, z1 - z0), "chimney", c=0.06)
    G.box((x, y, z1 + 0.10), (s + 0.22, s + 0.22, 0.20), "chimney", c=0.04)
    for k in range(pots):
        dx = (k - (pots - 1) / 2) * 0.40
        G.cyl(Matrix.Translation((x + dx, y, z1 + 0.18)), 0.16, 0.13, 0.0, 0.50, 10, "clay")


def house_body(G, w, d, wall, rise, front_door=None, side_windows=(), front_windows=(), back=True, attic_rect=False):
    G.box((0, 0, (0.72 - 1.55) / 2), (w + 0.34, d + 0.34, 0.72 + 1.55), "block", c=0.05)
    G.box((0, 0, 0.72), (w + 0.42, d + 0.42, 0.12), "flag", c=0.03)
    G.box((0, 0, 0.75 + (wall - 0.75) / 2), (w, d, wall - 0.75), "plaster")
    for s in (-1, 1):
        y = s * (d / 2 - 0.01)
        a, b, c = (Vector((-w / 2, y, wall)), Vector((w / 2, y, wall)), Vector((0, y, wall + rise - 0.14)))
        o = Vector((0, -s * 0.4, 0))
        vs = [G.bm.verts.new(p) for p in (a, b, c, a + o, b + o, c + o)]
        G.face([vs[0], vs[1], vs[2]] if s < 0 else [vs[2], vs[1], vs[0]], "plaster")
        G.face([vs[5], vs[4], vs[3]] if s < 0 else [vs[3], vs[4], vs[5]], "plaster")
        for i, j in ((0, 1), (1, 2), (2, 0)):
            q = [vs[i], vs[j], vs[j + 3], vs[i + 3]]
            G.face(q if s > 0 else list(reversed(q)), "plaster")
    zt = wall
    timber_wall(G, -w / 2, w / 2, -d / 2, 0.75, zt, "x", door=front_door, windows=front_windows, out=-1, flower_box=bool(front_windows))
    if back:
        timber_wall(G, -w / 2, w / 2, d / 2, 0.75, zt, "x", out=1)
    for s in (-1, 1):
        timber_wall(G, -d / 2, d / 2, s * w / 2, 0.75, zt, "y", windows=side_windows if s > 0 else (), out=s, flower_box=(s > 0 and bool(side_windows)))
    for s in (-1, 1):
        yh = s * (d / 2 + 0.055)
        zc = zt + rise * 0.48
        G.beam((-w / 2 + 0.18, yh, zt), (w / 2 - 0.18, yh, zt), 0.19, 0.19, "timber")
        G.beam((-w * 0.26, yh, zc), (w * 0.26, yh, zc), 0.14, 0.14, "timber")
        G.beam((0, yh, zc), (0, yh, zt + rise - 0.28), 0.15, 0.15, "timber")
        G.beam((-w * 0.28, yh, zt), (-w * 0.16, yh, zc), 0.13, 0.13, "timber")
        G.beam((w * 0.28, yh, zt), (w * 0.16, yh, zc), 0.13, 0.13, "timber")
        if s < 0 and attic_rect:
            za, zb = zt + rise * 0.16, zt + rise * 0.44
            G.box((0, yh - 0.02, (za + zb) / 2), (0.86, 0.06, zb - za), "window")
            for dx in (-0.46, 0.0, 0.46):
                G.beam((dx, yh, za - 0.05), (dx, yh, zb + 0.05), 0.08, 0.08, "timber")
            for zz in (za - 0.05, (za + zb) / 2, zb + 0.05):
                G.beam((-0.48, yh, zz), (0.48, yh, zz), 0.08, 0.08, "timber")


def build_house(ctx, key, parent, extra=None):
    h = HOUSES[key]
    rng = random.Random(hash(key) % 1000)
    z0 = zf(ctx, *h["c"]) if h["z"] < 10 else h["z"]
    h["z"] = z0
    hg = group(ctx, f"{P}_house_{key}", parent, location=(h["c"][0], h["c"][1], z0), rz=h["rz"])
    w, d, wall, rise = h["w"], h["d"], h["wall"], h["rise"]
    ov, ov_g = 0.52, 0.48
    G = Geo()
    house_body(G, w, d, wall, rise, front_door=h.get("door"), side_windows=h.get("side_windows", ()),
               front_windows=h.get("front_windows", ()), attic_rect=(key == "N1"))
    G.build(ctx, f"{P}_house_{key}_body", hg, uv=0.6)
    G = Geo()
    gable_roof(G, w, d, wall, rise, ov, ov_g, rng=rng)
    bargeboards(G, w, d, wall, rise, ov, ov_g, -d / 2 - ov_g - 0.02)
    bargeboards(G, w, d, wall, rise, ov, ov_g, d / 2 + ov_g + 0.02)
    G.build(ctx, f"{P}_house_{key}_roof", hg, uv=0.9)
    if extra:
        extra(ctx, hg, h, rng)
    return hg


def dormer(G, x, y, zb, w, d, h, rise, rng, window=True):
    G.box((x, y, zb + h / 2), (d, w, h), "plaster")
    M = Matrix.Translation((x, y, zb)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
    sub = Geo()
    gable_roof(sub, w, d, h, rise, 0.28, 0.28, sag=0.10, rng=rng)
    bargeboards(sub, w, d, h, rise, 0.28, 0.28, -d / 2 - 0.30, sag=0.10)
    bm2 = sub.bm
    bmesh.ops.transform(bm2, matrix=M, verts=bm2.verts)
    vmap = {v: G.bm.verts.new(v.co) for v in bm2.verts}
    for f in bm2.faces:
        G.face([vmap[v] for v in f.verts], sub.mats[f.material_index])
    bm2.free()
    if window:
        G.box((x + d / 2 + 0.03, y, zb + h * 0.52), (0.06, w * 0.52, h * 0.56), "window")
        G.box((x + d / 2 + 0.07, y, zb + h * 0.52), (0.05, 0.08, h * 0.62), "timber")
        G.box((x + d / 2 + 0.07, y, zb + h * 0.52), (0.05, w * 0.58, 0.08), "timber")


def n1_extra(ctx, hg, h, rng):
    w, d, wall, rise = h["w"], h["d"], h["wall"], h["rise"]
    G_wing = Geo()
    ww, wd, wh, wr = 2.9, 2.0, 2.75, 1.65
    yw = -1.35
    M = Matrix.Translation((w / 2 + wd / 2 - 0.25, yw, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
    sub = Geo()
    house_body(sub, ww, wd, wh, wr, front_door=(0.0, 1.12), back=False)
    gable_roof(sub, ww, wd, wh, wr, 0.36, 0.34, sag=0.12, rng=rng)
    bargeboards(sub, ww, wd, wh, wr, 0.36, 0.34, -wd / 2 - 0.36, sag=0.12)
    bmesh.ops.transform(sub.bm, matrix=M, verts=sub.bm.verts)
    vmap = {v: G_wing.bm.verts.new(v.co) for v in sub.bm.verts}
    for f in sub.bm.faces:
        G_wing.face([vmap[v] for v in f.verts], sub.mats[f.material_index])
    sub.bm.free()
    x_front = w / 2 + wd - 0.25
    for ks in range(3):
        zt = 0.75 - ks * 0.24
        xs_ = x_front + 0.24 + ks * 0.38
        G_wing.box((xs_, yw, (zt - 1.1) / 2), (0.44, 1.85 + ks * 0.16, zt + 1.1), "flag", c=0.03)
    G_wing.build(ctx, f"{P}_house_N1_porch_wing", hg, uv=0.75)

    G = Geo()
    t = 0.44
    dormer(G, w / 2 * t + 0.15, 1.65, wall + rise * (1 - t) - 0.72, 2.0, 2.1, 1.75, 1.15, rng)
    chimney(G, -w * 0.18, d / 2 - 1.35, wall * 0.6, wall + rise + 1.55, s=1.18, pots=2)
    G.build(ctx, f"{P}_house_N1_chimney_dormer", hg, uv=0.8)


def n2_extra(ctx, hg, h, rng):
    w, d, wall, rise = h["w"], h["d"], h["wall"], h["rise"]
    G_porch = Geo()
    yf = -d / 2
    M_can = Matrix.Translation((0.0, yf - 0.62, 2.95)) @ Matrix.Rotation(math.radians(22), 4, "X")
    G_porch.box((0, 0, 0), (2.25, 1.35, 0.12), "slate", M=M_can, c=0.02)
    for sx in (-0.88, 0.88):
        G_porch.beam((sx, yf - 0.05, 2.25), (sx, yf - 1.05, 2.76), 0.12, 0.12, "timber")
        G_porch.beam((sx, yf - 1.05, 2.76), (sx, yf - 0.05, 2.86), 0.12, 0.12, "timber")
    for ks in range(3):
        zt = 0.75 - ks * 0.24
        ys_ = yf - 0.24 - ks * 0.36
        G_porch.box((0.0, ys_, (zt - 0.9) / 2), (1.75 + ks * 0.14, 0.42, zt + 0.9), "flag", c=0.03)
    G_porch.build(ctx, f"{P}_house_N2_porch", hg, uv=0.75)

    G = Geo()
    chimney(G, w / 2 - 0.15, d / 2 - 1.15, wall * 0.5, wall + rise + 1.25, s=0.98, pots=1)
    zc = wall + rise * 0.34
    G.cyl(Matrix.Translation((0, -d / 2 - 0.07, zc)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.38, 0.38, -0.05, 0.05, 16, "timber")
    G.cyl(Matrix.Translation((0, -d / 2 - 0.10, zc)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.28, 0.28, -0.04, 0.04, 16, "window")
    G.build(ctx, f"{P}_house_N2_chimney", hg, uv=0.8)


# ---------------- 5. cầu vòm đá (BẢO TOÀN 100%) ----------------

def build_bridge(ctx, parent):
    a, b = Vector((*BRIDGE["a"], 0)), Vector((*BRIDGE["b"], 0))
    L = (b - a).length
    ang = math.atan2(b.y - a.y, b.x - a.x)
    c = (a + b) / 2
    bg = group(ctx, f"{P}_stone_bridge", parent, location=(c.x, c.y, BRIDGE["z"]), rz=ang)
    hw = BRIDGE["w"] / 2
    hump = BRIDGE["hump"]
    deck = lambda s: 0.25 + hump * math.cos(math.pi * s / L) ** 2 if abs(s) < L / 2 else 0.25  # noqa: E731
    span = 2.4
    springing = lay.Z_STREAM - BRIDGE["z"] - 0.3
    crown = deck(0) - 0.75
    G = Geo()
    prof = []
    N = 24
    prof.append((-L / 2, springing - 1.2))
    prof.append((-span - 0.01, springing - 1.2))
    for k in range(N + 1):
        th = math.pi * k / N
        prof.append((-span * math.cos(th), springing + (crown - springing) * math.sin(th)))
    prof.append((span + 0.01, springing - 1.2))
    prof.append((L / 2, springing - 1.2))
    for k in range(N, -1, -1):
        s = -L / 2 + L * k / N
        prof.append((s, deck(s)))
    for side_lo, side_hi in ((-hw, hw),):
        lo = [G.bm.verts.new((s, side_lo, z)) for s, z in prof]
        hi = [G.bm.verts.new((s, side_hi, z)) for s, z in prof]
        G.face(list(reversed(lo)), "block")
        G.face(hi, "block")
        for k in range(len(prof)):
            kn = (k + 1) % len(prof)
            G.face([lo[k], lo[kn], hi[kn], hi[k]], "block")
    bmesh.ops.triangulate(G.bm, faces=[f for f in G.bm.faces if len(f.verts) > 4])
    G.build(ctx, f"{P}_bridge_body", bg, uv=0.55)
    G = Geo()
    for side in (-1, 1):
        for k in range(15):
            th = math.pi * (k + 0.5) / 15
            p = Vector((-(span + 0.25) * math.cos(th), side * (hw + 0.04), springing + (crown - springing + 0.25) * math.sin(th)))
            G.box((0, 0, 0), (0.32, 0.18, 0.6), "block_moss" if k % 3 == 0 else "block",
                  M=Matrix.Translation(p) @ Matrix.Rotation(-(th - math.pi / 2), 4, "Y"), c=0.03)
        prev = None
        for k in range(29):
            s = -L / 2 + 0.4 + (L - 0.8) * k / 28
            q = Vector((s, side * (hw - 0.22), deck(s) + 0.45))
            if prev is not None:
                G.beam(prev - Vector((0, 0, 0.0)), q, 0.42, 0.9, "block")
                G.beam(prev + Vector((0, 0, 0.5)), q + Vector((0, 0, 0.5)), 0.56, 0.14, "block_moss")
            prev = q
        for s in (-L / 2 + 0.35, L / 2 - 0.35):
            z = deck(s)
            G.box((s, side * (hw - 0.22), z + 0.75), (0.75, 0.75, 1.5), "block", c=0.05)
            G.box((s, side * (hw - 0.22), z + 1.55), (0.9, 0.9, 0.16), "block", c=0.03)
            G.lathe(Matrix.Translation((s, side * (hw - 0.22), z + 1.62)),
                    [(0.0, 0.0), (0.22, 0.02), (0.3, 0.18), (0.24, 0.36), (0.0, 0.44)], 12, "block")
    for k in range(36):
        s0 = -L / 2 + 0.6 + (L - 1.2) * k / 36
        s1 = s0 + (L - 1.2) / 36 - 0.04
        z0, z1 = deck(s0), deck(s1)
        G.box((0, 0, 0), (s1 - s0, 2 * hw - 0.9, 0.1), "flag",
              M=Matrix.Translation(((s0 + s1) / 2, 0, (z0 + z1) / 2 + 0.03)) @ Matrix.Rotation(-math.atan2(z1 - z0, s1 - s0), 4, "Y"))
    G.build(ctx, f"{P}_bridge_parapets", bg, uv=0.6)
    return bg


# ---------------- 6. cổng vòm nhọn + ĐÚNG 1 ĐÈN TREO GIỮA CỔNG ĐƯA XUỐNG ----------------

def lantern(G, M, hang=False):
    G.box((0, 0, 0.05), (0.42, 0.42, 0.1), "iron", M=M)
    G.box((0, 0, 0.42), (0.34, 0.34, 0.64), "lamp", M=M)
    for sx in (-1, 1):
        for sy in (-1, 1):
            G.box((sx * 0.19, sy * 0.19, 0.42), (0.05, 0.05, 0.7), "iron", M=M)
    G.lathe(M @ Matrix.Translation((0, 0, 0.76)), [(0.32, 0.0), (0.3, 0.05), (0.12, 0.28), (0.04, 0.36), (0.07, 0.42), (0.0, 0.48)], 4, "iron")
    if hang:
        G.beam(M @ Vector((0, 0, 1.22)), M @ Vector((0, 0.0, 1.48)), 0.045, 0.045, "iron")


def build_arch_gate(ctx, parent):
    p0, p1 = Vector((*ARCH_PILLARS[0], 0)), Vector((*ARCH_PILLARS[1], 0))
    c = (p0 + p1) / 2
    span = (p1 - p0).length
    ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
    base = ARCH_Z + 0.9
    ag = group(ctx, f"{P}_arch_gate", parent, location=(c.x, c.y, ARCH_Z), rz=ang)
    rng = random.Random(4)
    G = Geo()
    for k in range(3):
        R = span / 2 + 0.4 - k * 0.5
        z = 0.3 * (k + 1)
        n = 24
        ring = [(R * math.cos(math.pi + math.pi * i / n), R * math.sin(math.pi + math.pi * i / n)) for i in range(n + 1)]
        G.prism(ring + [(R, 0.6), (-R, 0.6)], -0.4, z, "flag")
    hw = span / 2
    pw = 1.5
    h_cap = 5.2
    for s in (-1, 1):
        x = s * hw
        for k in range(9):
            zz = 0.9 + k * (h_cap - 0.9) / 9
            G.box((x, 0, zz + (h_cap - 0.9) / 18), (pw - 0.04 * (k % 2), pw - 0.04 * ((k + 1) % 2), (h_cap - 0.9) / 9 - 0.04),
                  "block_moss" if rng.random() < 0.12 else "block", c=0.04)
        G.box((x, 0, 0.9 + 0.25), (pw + 0.35, pw + 0.35, 0.5), "block", c=0.05)
        G.box((x, 0, h_cap + 0.15), (pw + 0.3, pw + 0.3, 0.3), "block", c=0.05)
    R = hw * 1.75
    cx_apex = -(R - hw)
    z_apex_mid = h_cap + 0.3 + R * math.sin(math.acos((0 - cx_apex) / R))
    for s in (-1, 1):
        cx = -s * (R - hw)
        n = 11
        th0 = math.acos((s * hw - cx) / R)
        th_end_s = math.acos((0 - cx) / R)
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            a0 = th0 + (th_end_s - th0) * t0
            a1 = th0 + (th_end_s - th0) * t1
            pa = Vector((cx + R * math.cos(a0), 0, h_cap + 0.3 + R * math.sin(a0)))
            pb = Vector((cx + R * math.cos(a1), 0, h_cap + 0.3 + R * math.sin(a1)))
            mid = (pa + pb) / 2
            tang = (pb - pa).normalized()
            Mv = Matrix.Translation(mid) @ Matrix.Rotation(-math.atan2(tang.z, tang.x), 4, "Y")
            G.box((0, 0, 0), ((pb - pa).length - 0.04, pw + 0.1, 1.25), "block_moss" if rng.random() < 0.15 else "block", M=Mv, c=0.05)
            if k >= n - 4 and rng.random() < 0.8:
                G.box((0, 0, 0.66), ((pb - pa).length + 0.02, pw * rng.uniform(0.5, 1.0), 0.1), "moss", M=Mv)
    G.build(ctx, f"{P}_arch_stones", ag, uv=0.6)

    # ĐÚNG 1 chiếc đèn lồng sắt lớn ánh cam ấm treo từ chính giữa viên đá khóa đỉnh vòm (0, 0) thả thẳng xuống
    G = Geo()
    z_hook = z_apex_mid - 0.56
    z_lantern_base = 6.75
    G.box((0, 0, z_hook), (0.28, 0.28, 0.14), "iron", c=0.03)
    # dây xích / thanh sắt rèn có đốt trang trí thả từ đỉnh vòm xuống đèn
    z_chain_bot = z_lantern_base + 1.65 * 1.24
    G.beam((0, 0, z_chain_bot), (0, 0, z_hook + 0.05), 0.055, 0.055, "iron")
    for kz in range(4):
        zc_link = z_chain_bot + (z_hook - z_chain_bot) * (kz + 0.5) / 4
        G.box((0, 0, zc_link), (0.11, 0.11, 0.14), "iron", c=0.02)
    lantern(G, Matrix.Translation((0, 0, z_lantern_base)) @ Matrix.Diagonal((1.65, 1.65, 1.65, 1.0)), hang=True)
    G.build(ctx, f"{P}_arch_hanging_lanterns", ag, uv=1.0)
    return ag, span, base


def build_standing_lanterns(ctx, parent, spots):
    if not spots:
        return None
    g = group(ctx, f"{P}_standing_lanterns", parent)
    for k, (x, y) in enumerate(spots):
        z = zf(ctx, x, y)
        G = Geo()
        G.box((0, 0, 0.15), (0.6, 0.6, 0.3), "block", c=0.03)
        lantern(G, Matrix.Translation((0, 0, 0.3)) @ Matrix.Diagonal((1.5, 1.5, 1.5, 1.0)))
        G.build(ctx, f"{P}_lantern_standing_{k}", g, location=(x, y, z - 0.05), uv=1.0)
    return g


# ---------------- 7. CẦU THANG ĐÁ SƯỜN ĐỒI TỰ NHIÊN & ĐƯỜNG ĐÁ CUỘI SUỐI KHÍT MẠCH ----------------

def _natural_stair_flight(G, spec, seed=14, embed=0.85):
    """Nhịp cầu thang đá phiến sườn đồi TỰ NHIÊN (khớp ảnh Concept):
    - Bậc lát phiến đá núi vát cạnh hơi uốn nhẹ tự nhiên, thân đá đặc chìm sâu (`0` hở gầm);
    - Hai bên mép bậc được ôm bởi chuỗi đá cuội tảng & đá núi phủ rêu thấp ăn vào bờ cỏ (tuyệt đối không dựng tường bê tông hay trụ vuông thô!)."""
    rng = random.Random(seed)
    p0, p1 = Vector((*spec["p0"], 0.0)), Vector((*spec["p1"], 0.0))
    z0, z1 = float(spec["z0"]), float(spec["z1"])
    n = int(spec["n"])
    w = float(spec["w"])
    dvec = p1 - p0
    L = dvec.length
    rz = math.atan2(dvec.y, dvec.x)
    M0 = Matrix.Translation((p0.x, p0.y, 0.0)) @ Matrix.Rotation(rz, 4, "Z")

    tread = L / n
    riser = (z1 - z0) / n
    ascending = z1 >= z0

    # Ngưỡng đá tự nhiên đầu dưới & đầu trên hòa êm vào nền đường sỏi (+0.035 m)
    apron = 0.36
    G.box((-apron / 2, 0.0, (z0 + 0.034 + z0 - embed) / 2), (apron + 0.08, w + 0.08, embed + 0.034), "mortar", M=M0, c=0.02)
    G.box((L + apron / 2, 0.0, (z1 + 0.034 + z1 - embed) / 2), (apron + 0.08, w + 0.08, embed + 0.034), "mortar", M=M0, c=0.02)

    for i in range(n):
        if ascending:
            zt = z0 + abs(riser) * (i + 1)
            sa, sb = tread * i - 0.03, tread * (i + 1) + 0.025
        else:
            zt = z0 - abs(riser) * i
            sa, sb = tread * i - 0.025, tread * (i + 1) + 0.03
        zb_step = zt - embed
        sc = (sa + sb) / 2
        sl = sb - sa
        G.box((sc, 0.0, (zt - 0.065 + zb_step) / 2), (sl - 0.02, w - 0.06, zt - 0.065 - zb_step), "block", M=M0, c=0.025)
        # 3–4 phiến đá núi tự nhiên ghép sát mạch trên mặt bậc
        k_slabs = rng.choice((3, 4))
        ys = [-w / 2] + [(-w / 2 + w * (j + rng.uniform(-0.08, 0.08)) / k_slabs) for j in range(1, k_slabs)] + [w / 2]
        for ya, yb in zip(ys, ys[1:]):
            mat_t = "flag_warm" if rng.random() < 0.42 else ("cobble_moss" if rng.random() < 0.22 else "flag")
            ym = (ya + yb) / 2
            Ms = M0 @ Matrix.Translation((sc + rng.uniform(-0.012, 0.012), ym, zt - 0.028)) @ Matrix.Rotation(rng.uniform(-0.03, 0.03), 4, "Z")
            G.box((0, 0, 0), (sl, yb - ya - 0.022, 0.078), mat_t, M=Ms, c=0.022)

    # Chuỗi đá cuội tảng & đá rêu tự nhiên kè thấp dọc 2 BÊN NGOÀI mép bậc thang (100% lòng bậc thông thoáng, không đá nào chồm lên mặt bậc!)
    s_b = 0.22
    while s_b < L - 0.18:
        blen = rng.uniform(0.50, 0.74)
        t_pos = min(1.0, max(0.0, s_b / L))
        zm = z0 + (z1 - z0) * t_pos
        end_fade = math.sin(math.pi * t_pos) ** 0.65
        h_above = 0.05 + 0.11 * end_fade + rng.uniform(0.0, 0.03)
        for side in (-1, 1):
            bw = rng.uniform(0.20, 0.28)
            yc = side * (w / 2 + bw * 0.92 + 0.07)
            bh = rng.uniform(0.36, 0.48)
            Mr = M0 @ Matrix.Translation((s_b + rng.uniform(-0.04, 0.04), yc, zm + h_above - bh * 0.68)) @ \
                Matrix.Rotation(rng.uniform(-0.25, 0.25), 4, "Z") @ Matrix.Diagonal((blen * 0.52, bw, bh, 1.0))
            rock_mesh(G, Mr, rng.randint(0, 10 ** 6), sub=1, boxy=0.45, moss=0.55, mats=("curb", "rock_moss"), facets=3, rough=0.85)
        s_b += blen * 0.90


def build_stairs(ctx, parent):
    """Dựng nhịp cầu thang đá sườn đồi tự nhiên (`A2R_stone_stairs`) và nhịp bậc đá xuống bến thuyền (`A2R_dock_stairs`)."""
    G_main = Geo()
    _natural_stair_flight(G_main, STAIRS_MAIN, seed=14, embed=0.95)
    G_main.build(ctx, f"{P}_stone_stairs", parent, uv=0.65, smooth=False)

    G_dock = Geo()
    _natural_stair_flight(G_dock, STAIRS_DOCK, seed=24, embed=0.75)
    G_dock.build(ctx, f"{P}_dock_stairs", parent, uv=0.65, smooth=False)


def _oriented_stone_matrix(pos, tx, ty, dz_ds, rz_jitter=0.0):
    t3 = Vector((tx, ty, dz_ds)).normalized()
    n3 = Vector((-ty, tx, 0.0)).normalized()
    u3 = n3.cross(t3).normalized()
    if u3.z < 0:
        u3 = -u3
    n3 = t3.cross(u3).normalized()
    R = Matrix(((t3.x, n3.x, u3.x, 0.0),
                (t3.y, n3.y, u3.y, 0.0),
                (t3.z, n3.z, u3.z, 0.0),
                (0.0, 0.0, 0.0, 1.0)))
    if rz_jitter:
        R = R @ Matrix.Rotation(rz_jitter, 4, "Z")
    return Matrix.Translation(pos) @ R


def _river_cobble(G, M, rx, ry, h, seed, mat):
    """Viên đá cuội suối / phiến đá đa giác bo tròn 7–8 cạnh tự nhiên (không vuông cứng như gạch máy)."""
    r = random.Random(seed)
    n_sides = r.choice((6, 7, 8))
    top_v, bot_v = [], []
    for k in range(n_sides):
        ang = 2 * math.pi * k / n_sides + r.uniform(-0.14, 0.14)
        rad_k = 0.88 + 0.18 * r.random()
        x = rx * rad_k * math.cos(ang)
        y = ry * rad_k * math.sin(ang)
        top_v.append(G.bm.verts.new(M @ Vector((x * 0.88, y * 0.88, h))))
        bot_v.append(G.bm.verts.new(M @ Vector((x, y, -h * 0.6))))
    G.face(top_v, mat)
    G.face(list(reversed(bot_v)), mat)
    for k in range(n_sides):
        kn = (k + 1) % n_sides
        G.face([bot_v[k], bot_v[kn], top_v[kn], top_v[k]], mat)


def _roadbed_solid(G, ctx, pts, width, mat="mortar"):
    n_pts = len(pts)
    m_cols = 7
    top_grid, bot_grid = [], []
    for k, (x, y) in enumerate(pts):
        if k == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif k == n_pts - 1:
            dx, dy = x - pts[-2][0], y - pts[-2][1]
        else:
            dx, dy = pts[k + 1][0] - pts[k - 1][0], pts[k + 1][1] - pts[k - 1][1]
        ln = max(1e-6, math.hypot(dx, dy))
        nx, ny = -dy / ln, dx / ln
        zc_line = zf(ctx, x, y)
        hw = width / 2 * (1.0 + 0.04 * nz(x * 0.6, y * 0.6, 1.7))
        t_row, b_row = [], []
        for j in range(m_cols):
            u = -1.0 + 2.0 * j / (m_cols - 1)
            px, py = x + nx * (u * hw), y + ny * (u * hw)
            zg = zf(ctx, px, py)
            if abs(zg - zc_line) > 0.55:
                zg = zc_line
            crown = 0.032 - 0.015 * (u * u)
            t_row.append(G.bm.verts.new((px, py, zg + crown)))
            b_row.append(G.bm.verts.new((px, py, zg - 0.22)))
        top_grid.append(t_row)
        bot_grid.append(b_row)
    for k in range(n_pts - 1):
        for j in range(m_cols - 1):
            G.face([top_grid[k][j], top_grid[k][j + 1], top_grid[k + 1][j + 1], top_grid[k + 1][j]], mat)
            G.face([bot_grid[k][j + 1], bot_grid[k][j], bot_grid[k + 1][j], bot_grid[k + 1][j + 1]], mat)
        G.face([top_grid[k][0], top_grid[k + 1][0], bot_grid[k + 1][0], bot_grid[k][0]], mat)
        G.face([top_grid[k + 1][-1], top_grid[k][-1], bot_grid[k][-1], bot_grid[k + 1][-1]], mat)
    for j in range(m_cols - 1):
        G.face([top_grid[0][j + 1], top_grid[0][j], bot_grid[0][j], bot_grid[0][j + 1]], mat)
        G.face([top_grid[-1][j], top_grid[-1][j + 1], bot_grid[-1][j + 1], bot_grid[-1][j]], mat)


def build_paths(ctx, parent):
    """Đường đá cuội suối đa giác bo tròn khít mạch tự nhiên + Ngã ba bo phễu mượt + Gờ đá cuội rêu viền mềm."""
    rng = random.Random(8)
    g = group(ctx, f"{P}_paths_grp", parent)
    G_path = Geo()
    G_curb = Geo()

    curb_count = 0
    max_curb_gap = 0.0
    mouths = ctx.mouth_openings
    placed_cobbles: list[tuple[float, float, float]] = []

    def in_other_path(idx_self, px, py, pad=0.10):
        for j, (other_pts, other_w) in enumerate(ctx.paths):
            if j == idx_self:
                continue
            if float(lay.dist_to_path(np.array(px), np.array(py), other_pts)) < other_w / 2 + pad:
                return True
        for jx, jy, jr in ctx.junction_plazas:
            if math.hypot(px - jx, py - jy) < jr - 0.08:
                return True
        return False

    def in_mouth(px, py):
        return any(math.hypot(px - mx, py - my) < mr for mx, my, mr in mouths)

    # Đệm nền bo tròn mượt tại các ngã ba để chạc chữ Y mở rộng mềm mại tự nhiên
    for jx, jy, jr in ctx.junction_plazas:
        zc_j = zf(ctx, jx, jy)
        ring_j = []
        for k in range(18):
            a = 2 * math.pi * k / 18
            ring_j.append((jx + jr * math.cos(a), jy + jr * math.sin(a)))
        G_path.prism(ring_j, zc_j - 0.22, zc_j + 0.030, "mortar", top_mat="mortar", side_mat="mortar")

    for idx_p, (pts, w) in enumerate(ctx.paths):
        _roadbed_solid(G_path, ctx, pts, w, mat="mortar")
        zs_c = [zf(ctx, x, y) for x, y in pts]
        arc = [0.0]
        for k in range(1, len(pts)):
            arc.append(arc[-1] + math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]))
        total_L = arc[-1]

        def sample_at(s_val):
            s_val = min(max(0.0, s_val), total_L)
            lo_i = 0
            while lo_i < len(arc) - 2 and arc[lo_i + 1] < s_val:
                lo_i += 1
            ds = max(1e-6, arc[lo_i + 1] - arc[lo_i])
            t = (s_val - arc[lo_i]) / ds
            x = pts[lo_i][0] + (pts[lo_i + 1][0] - pts[lo_i][0]) * t
            y = pts[lo_i][1] + (pts[lo_i + 1][1] - pts[lo_i][1]) * t
            tx = (pts[lo_i + 1][0] - pts[lo_i][0]) / ds
            ty = (pts[lo_i + 1][1] - pts[lo_i][1]) / ds
            dz_ds = (zs_c[lo_i + 1] - zs_c[lo_i]) / ds
            return x, y, tx, ty, dz_ds

        # 1) Lát phiến đá suối đa giác bo tròn to-nhỏ đan khít mạch trên nền sỏi núi ấm (mặt đá nhô dịu 1,6 cm, không chấm bi rời rạc)
        inner_w = w - 0.24
        s_cur = 0.14
        row_idx = 0
        while s_cur < total_L - 0.10:
            x, y, tx, ty, dz_ds = sample_at(s_cur)
            nx, ny = -ty, tx
            n_across = max(4, int(round(inner_w / 0.29)))
            step_across = inner_w / n_across
            for j in range(n_across):
                off = -inner_w / 2 + (j + 0.5) * step_across + rng.uniform(-0.045, 0.045)
                s_j = s_cur + (0.13 if (j + row_idx) % 2 else 0.0) + rng.uniform(-0.04, 0.04)
                xj, yj, txj, tyj, dzj = sample_at(s_j)
                px, py = xj + nx * off, yj + ny * off
                rad_est = rng.uniform(0.16, 0.215)
                if any(math.hypot(px - cx_, py - cy_) < (rad_est + cr_) * 0.68 for cx_, cy_, cr_ in placed_cobbles[-200:]):
                    continue
                zg_c = zf(ctx, xj, yj)
                zg = zf(ctx, px, py)
                if abs(zg - zg_c) > 0.55:
                    zg = zg_c
                crown = 0.032 - 0.014 * ((2 * off / max(0.4, w)) ** 2)
                roll_m = rng.random()
                mat_c = "flag_warm" if roll_m < 0.34 else ("cobble_warm" if roll_m < 0.62 else ("cobble_moss" if roll_m < 0.78 else "cobble"))
                M = _oriented_stone_matrix((px, py, zg + crown + 0.002), txj, tyj, dzj, rz_jitter=rng.uniform(0, 6.28))
                _river_cobble(G_path, M, rad_est * rng.uniform(0.95, 1.18), rad_est * rng.uniform(0.88, 1.10),
                              0.020, rng.randint(0, 10 ** 6), mat_c)
                placed_cobbles.append((px, py, rad_est))
            s_cur += 0.26
            row_idx += 1

        # 2) Gờ đá cuội / đá tảng viền tự nhiên (`A2R_path_curbs`) — bo mềm ôm mép cỏ, tự ngắt ở lòng ngã ba
        s_curb = 0.20
        while s_curb < total_L - 0.16:
            clen = rng.uniform(0.40, 0.58)
            x, y, tx, ty, dz_ds = sample_at(s_curb)
            nx, ny = -ty, tx
            for side in (-1, 1):
                off = side * (w / 2 - 0.02)
                px, py = x + nx * off, y + ny * off
                if in_other_path(idx_p, px, py, pad=0.08) or in_mouth(px, py):
                    continue
                zg_c = zf(ctx, x, y)
                zg = zf(ctx, px, py)
                if abs(zg - zg_c) > 0.55:
                    zg = zg_c
                z_top = zg + rng.uniform(0.055, 0.075)
                z_bot = zg - 0.18
                M = _oriented_stone_matrix((px, py, (z_top + z_bot) / 2), tx, ty, dz_ds, rz_jitter=rng.uniform(-0.08, 0.08))
                mat_k = "cobble_moss" if rng.random() < 0.35 else "curb"
                G_curb.chamfer_box(M, (clen - 0.02) / 2, rng.uniform(0.09, 0.12), (z_top - z_bot) / 2, 0.045, mat_k)
                curb_count += 1
                max_curb_gap = max(max_curb_gap, z_bot - zg)
            s_curb += clen + 0.015

    # Viền bổ sung bo tròn mép ngoài của các ngã ba chữ Y và lấp kín cuội trong lòng ngã ba
    for jx, jy, jr in ctx.junction_plazas:
        zc_j = zf(ctx, jx, jy)
        for ix in range(-5, 6):
            for iy in range(-5, 6):
                px = jx + ix * 0.26 + rng.uniform(-0.04, 0.04)
                py = jy + iy * 0.26 + rng.uniform(-0.04, 0.04)
                if math.hypot(px - jx, py - jy) > jr - 0.16:
                    continue
                rad_est = rng.uniform(0.16, 0.21)
                if any(math.hypot(px - cx_, py - cy_) < (rad_est + cr_) * 0.68 for cx_, cy_, cr_ in placed_cobbles):
                    continue
                zg = zf(ctx, px, py)
                if abs(zg - zc_j) > 0.45:
                    zg = zc_j
                roll_m = rng.random()
                mat_c = "flag_warm" if roll_m < 0.35 else ("cobble_warm" if roll_m < 0.65 else "cobble")
                M = Matrix.Translation((px, py, zg + 0.030)) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z")
                _river_cobble(G_path, M, rad_est * 1.05, rad_est * 0.94, 0.020, rng.randint(0, 10 ** 6), mat_c)
                placed_cobbles.append((px, py, rad_est))

    ctx.curb_count = curb_count
    ctx.max_curb_gap_m = max(0.0, max_curb_gap)
    G_path.build(ctx, f"{P}_cobble_paths", g, uv=0.85)
    G_curb.build(ctx, f"{P}_path_curbs", g, uv=0.75)
    return g


def path_from_image(ctx, uvs, region):
    zv = lay.REGIONS[lay.region_index(region)][2]
    P_ = lay.backproject_pixels(np.array(uvs, float), zv, float(zv(np.zeros(1), np.zeros(1))[0]))
    return [(float(np.clip(p[0], -19.6, 19.6)), float(np.clip(p[1], -19.6, 19.6))) for p in P_]


# ---------------- 8. bến gỗ đậu thuyền (giữ bến, bỏ thuyền theo yêu cầu tác giả) & tiểu cảnh sân làng ----------------

def build_dock_boat(ctx, parent):
    g = group(ctx, f"{P}_dock_grp", parent)
    a, b = Vector((*DOCK["a"], 0)), Vector((*DOCK["b"], 0))
    L = (b - a).length
    ang = math.atan2(b.y - a.y, b.x - a.x)
    c = (a + b) / 2
    dg = group(ctx, f"{P}_timber_dock", g, location=(c.x, c.y, DOCK["z"]), rz=ang)
    G = Geo()
    hw = DOCK["w"] / 2
    n = int(L / 0.42)
    rng = random.Random(9)
    for k in range(n):
        x = -L / 2 + (k + 0.5) * L / n
        G.box((x, rng.uniform(-0.05, 0.05), 0.0), (L / n - 0.06, 2 * hw, 0.09), "plank")
    for side in (-1, 1):
        G.box((0, side * (hw - 0.1), -0.15), (L, 0.16, 0.2), "timber")
    for k, x in enumerate((-L / 2 + 0.3, 0.0, L / 2 - 0.25)):
        for side in (-1, 1):
            G.cyl(Matrix.Translation((x, side * (hw + 0.05), 0)), 0.15, 0.15, lay.Z_BED - DOCK["z"], 0.75 if k else 0.5, 10, "timber")
    G.build(ctx, f"{P}_dock_planks_posts", dg, uv=0.9)
    return g


def _stone_garden_lantern(G, x, y, z, rz=0.0, scale=1.0):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((scale, scale, scale, 1.0))
    G.box((0, 0, -0.12), (0.64, 0.64, 0.48), "block_moss", M=M, c=0.04)
    G.box((0, 0, 0.18), (0.48, 0.48, 0.14), "flag", M=M, c=0.03)
    G.cyl(M @ Matrix.Translation((0, 0, 0.25)), 0.16, 0.13, 0.0, 0.62, 8, "block")
    G.box((0, 0, 0.92), (0.50, 0.50, 0.11), "flag_warm", M=M, c=0.03)
    lantern(G, M @ Matrix.Translation((0, 0, 0.96)) @ Matrix.Diagonal((1.05, 1.05, 1.05, 1.0)))


def _broadleaf_tree(G, x, y, z, h, seed):
    r = random.Random(seed)
    trunk_pts = [(x, y, z - 0.25),
                 (x + r.uniform(-0.14, 0.14), y + r.uniform(-0.14, 0.14), z + h * 0.30),
                 (x + r.uniform(-0.20, 0.20), y + r.uniform(-0.20, 0.20), z + h * 0.56)]
    G.tube(trunk_pts, [0.21, 0.14, 0.09], 8, "timber")
    top = Vector(trunk_pts[-1])
    crowns = [(top + Vector((0, 0, h * 0.22)), h * 0.29, "leaf_warm")]
    for k in range(5):
        ang = 2 * math.pi * k / 5 + r.uniform(-0.25, 0.25)
        rad = h * r.uniform(0.20, 0.30)
        b_end = top + Vector((math.cos(ang) * rad, math.sin(ang) * rad, h * r.uniform(0.05, 0.20)))
        G.tube([tuple(top), tuple(b_end)], [0.085, 0.045], 6, "timber")
        crowns.append((b_end + Vector((0, 0, h * 0.04)), h * r.uniform(0.20, 0.25), "leaf" if k % 2 else "leaf_warm"))
    for cc, cr, cmat in crowns:
        M = Matrix.Translation(cc) @ Matrix.Rotation(r.uniform(0, 3.14), 4, "Z") @ Matrix.Diagonal((cr * 1.08, cr * 0.96, cr * 0.56, 1.0))
        rock_mesh(G, M, r.randint(0, 10 ** 6), sub=2, boxy=0.35, moss=0.55, mats=("leaf", cmat), facets=5, rough=1.35)
        for _ in range(28):
            d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.uniform(-0.3, 0.9))).normalized()
            lp = cc + Vector((d.x * cr * 1.05, d.y * cr * 0.95, d.z * cr * 0.58))
            u = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.35, 0.45))).normalized() * 0.13
            w = u.cross(Vector((0, 0, 1))).normalized() * 0.10
            G.face([G.bm.verts.new(v) for v in (lp - u, lp + w, lp + u, lp - w)], cmat if r.random() < 0.6 else "leaf")


def build_props(ctx, parent):
    g = group(ctx, f"{P}_props_grp", parent)
    rng = random.Random(12)

    G = Geo()
    for fence in ctx.fence_runs:
        for (ax, ay), (bx, by) in zip(fence, fence[1:]):
            za, zb = zf(ctx, ax, ay), zf(ctx, bx, by)
            G.box((ax, ay, za + 0.42), (0.17, 0.17, 1.35), "timber", c=0.025)
            G.box((ax, ay, za + 1.12), (0.21, 0.21, 0.07), "plank", c=0.02)
            for hh in (0.42, 0.86):
                G.beam((ax, ay, za + hh), (bx, by, zb + hh), 0.09, 0.14, "plank")
        bx, by = fence[-1]
        zb = zf(ctx, bx, by)
        G.box((bx, by, zb + 0.42), (0.17, 0.17, 1.35), "timber", c=0.025)
        G.box((bx, by, zb + 1.12), (0.21, 0.21, 0.07), "plank", c=0.02)
    G.build(ctx, f"{P}_wooden_fence", g, uv=1.0)

    G = Geo()
    for (x, y, s, h_off) in ctx.crates:
        z = zf(ctx, x, y)
        G.box((x, y, z + h_off + s / 2 - 0.04), (s, s * 0.86, s), "plank", c=0.03)
        for dz in (0.07, s - 0.07):
            G.box((x, y, z + h_off + dz - 0.04), (s + 0.03, s * 0.86 + 0.03, 0.055), "timber")
    bx, by, brz = ctx.garden_bench
    zb = zf(ctx, bx, by)
    Mb = Matrix.Translation((bx, by, zb)) @ Matrix.Rotation(brz, 4, "Z")
    for sx in (-0.68, 0.68):
        G.box((sx, 0, 0.16), (0.24, 0.46, 0.56), "block_moss", M=Mb, c=0.03)
    G.box((0, 0, 0.47), (1.78, 0.52, 0.08), "plank", M=Mb, c=0.02)
    for sx in (-0.68, 0.68):
        G.beam(Mb @ Vector((sx, 0.20, 0.47)), Mb @ Vector((sx, 0.28, 0.92)), 0.08, 0.08, "timber")
    G.beam(Mb @ Vector((-0.82, 0.26, 0.84)), Mb @ Vector((0.82, 0.26, 0.84)), 0.06, 0.16, "plank")
    G.build(ctx, f"{P}_wooden_crates", g, uv=1.2)

    G = Geo()
    for (x, y) in ctx.barrels:
        z = zf(ctx, x, y)
        G.lathe(Matrix.Translation((x, y, z - 0.06)),
                [(0.0, 0.0), (0.29, 0.0), (0.35, 0.24), (0.37, 0.44), (0.35, 0.64), (0.29, 0.88), (0.0, 0.88)], 12, "plank")
        for hz in (0.16, 0.72):
            G.cyl(Matrix.Translation((x, y, z + hz - 0.06)), 0.36, 0.35, 0.0, 0.055, 12, "iron")
    G.build(ctx, f"{P}_barrels", g, uv=1.3)

    G = Geo()
    for idx_t, (x, y, h) in enumerate(PINES):
        z = zf(ctx, x, y) - 0.18
        G.cyl(Matrix.Translation((x, y, z)), 0.18, 0.08, 0.0, h * 0.45, 8, "timber")
        for t in range(6):
            zt = z + h * (0.26 + 0.125 * t)
            R = h * 0.28 * (1.0 - t / 7.2)
            M = Matrix.Translation((x + rng.uniform(-0.04, 0.04), y + rng.uniform(-0.04, 0.04), zt)) @ \
                Matrix.Rotation(idx_t * 0.9 + t * 0.55, 4, "Z") @ Matrix.Diagonal((R, R, h * 0.13, 1.0))
            rock_mesh(G, M, 2100 + idx_t * 20 + t, sub=2, boxy=0.15, moss=0.25, mats=("pine", "leaf"), facets=2, rough=0.9)
    G.build(ctx, f"{P}_pines", g, uv=1.1, smooth=True)

    G = Geo()
    for idx_v, (x, y, h) in enumerate(VILLAGE_TREES):
        z = zf(ctx, x, y)
        _broadleaf_tree(G, x, y, z, h, 3100 + idx_v)
    G.build(ctx, f"{P}_village_trees", g, uv=1.0, smooth=False)

    rock_items = []
    for k, (x, y, sc) in enumerate(ctx.garden_rocks):
        z = zf(ctx, x, y)
        rock_items.append(((x, y, z + sc * 0.20), (sc * 0.85, sc * 0.68, sc * 0.52), k * 1.1, 0.06, 4100 + k * 3, 0.55))
        a2 = k * 2.1 + 0.8
        x2, y2 = x + math.cos(a2) * sc * 0.72, y + math.sin(a2) * sc * 0.72
        z2 = zf(ctx, x2, y2)
        rock_items.append(((x2, y2, z2 + sc * 0.12), (sc * 0.52, sc * 0.44, sc * 0.34), a2, -0.05, 4101 + k * 3, 0.5))
    rock_pile(ctx, f"{P}_garden_moss_rocks", g, rock_items, sub=2, mats=("rock_dark", "rock_moss"), uv=0.65)

    if ctx.village_lanterns:
        G = Geo()
        for k, (x, y, rz_l) in enumerate(ctx.village_lanterns):
            z = zf(ctx, x, y)
            _stone_garden_lantern(G, x, y, z, rz=rz_l, scale=0.96)
        G.build(ctx, f"{P}_village_lanterns", g, uv=0.95)

    G = Geo()
    for kb, (x, y, r) in enumerate(ctx.bushes):
        z = zf(ctx, x, y)
        Mb = Matrix.Translation((x, y, z + r * 0.18)) @ Matrix.Diagonal((r * 0.78, r * 0.72, r * 0.36, 1.0))
        rock_mesh(G, Mb, 5100 + kb, sub=1, boxy=0.1, moss=0.5, mats=("leaf", "leaf_warm"), facets=1, rough=0.7)
        for _ in range(int(120 * r)):
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), abs(rng.gauss(0, 1)) + 0.25)).normalized()
            c = Vector((x, y, z + 0.03)) + Vector((d.x * r, d.y * r, d.z * r * 0.68)) * (0.45 + 0.55 * rng.random() ** 0.5)
            u = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.5))).normalized() * 0.105
            w = u.cross(Vector((0, 0, 1))).normalized() * 0.085
            roll = rng.random()
            fmat = "flower" if roll < 0.15 else ("flower_gold" if roll < 0.23 else ("flower_cyan" if roll < 0.28 else "leaf"))
            vs = [G.bm.verts.new(v) for v in (c - u, c + w, c + u, c - w)]
            G.face(vs, fmat)
    G.build(ctx, f"{P}_flower_bushes", g, uv=2.0)
    return g


# ---------------- 9. núi đá sau ----------------

def build_peaks(ctx, parent):
    g = group(ctx, f"{P}_rear_peaks_grp", parent)
    rng = random.Random(21)
    G = Geo()

    def tapered(M, seed, taper, sub=3, facets=6):
        before = len(G.bm.verts)
        rock_mesh(G, M, seed, sub=sub, boxy=0.75, moss=0.12, facets=facets, rough=1.5)
        G.bm.verts.ensure_lookup_table()
        c = M.translation
        hz = M.to_3x3().col[2].length
        for v in G.bm.verts[before:]:
            t = max(0.0, (v.co.z - (c.z - hz)) / (2 * hz))
            f = 1.0 - taper * t ** 1.3
            v.co.x = c.x + (v.co.x - c.x) * f
            v.co.y = c.y + (v.co.y - c.y) * f

    for k, (x, y, ztop, rx, ry) in enumerate(ctx.peaks):
        zb = zf(ctx, x, y) - 1.0
        hh = (ztop - zb) / 2
        rz = rng.uniform(-0.4, 0.4)
        tapered(Matrix.Translation((x, y, zb + hh)) @ Matrix.Rotation(rz * 0.3, 4, "Z") @ Matrix.Diagonal((rx, ry, hh, 1.0)), 100 + k, 0.5)
        cx, cy = x + rng.uniform(-0.45, 0.45) * rx, min(19.5 - ry * 0.4, y + rng.uniform(-0.2, 0.2) * ry)
        h2 = hh * rng.uniform(0.55, 0.75)
        tapered(Matrix.Translation((cx, cy, zb + h2)) @ Matrix.Rotation(rz + 0.7, 4, "Z") @ Matrix.Diagonal((rx * 0.6, ry * 0.65, h2, 1.0)),
                150 + k, 0.55, sub=2, facets=5)
        for j in range(3):
            a_ = rng.uniform(0, 2 * math.pi)
            px_, py_ = x + math.cos(a_) * rx * 0.85, min(19.4, y + math.sin(a_) * ry * 0.85)
            s_ = (rx * 0.55, ry * 0.5, hh * rng.uniform(0.3, 0.5))
            if ctx.rock_blocked(px_, py_, max(s_[0], s_[1])):
                continue
            M = Matrix.Translation((px_, py_, zf(ctx, px_, py_) + s_[2] * 0.7)) @ Matrix.Rotation(a_, 4, "Z") @ \
                Matrix.Rotation(0.22, 4, "Y") @ Matrix.Diagonal((*s_, 1.0))
            rock_mesh(G, M, 700 + k * 10 + j, sub=2, boxy=0.8, moss=0.3, facets=4, rough=1.3)
    G.build(ctx, f"{P}_rear_peaks", g, uv=0.3, smooth=True)
    return g


# ---------------- 10. ĐẠI CỔ THỤ BÁM ĐẤT ĐÁ TỰ NHIÊN 360° (TRƯỚC + SAU, 0 VẾT CẮT NGANG, 0 MẢNH RỜI) ----------------

def face_camera_rz(x, y):
    d = Vector(lay.CAM_LOC) - Vector((x, y, 0))
    return math.atan2(d.x, -d.y)


def _build_tree_base_boulders(ctx, parent):
    """Quần thể 34 tảng đá núi granite phủ rêu trầm ôm vòng 360° quanh bệ gốc cây (đỡ kín cả rễ trái/phải trước lẫn hốc lưng núi sau)."""
    rng = random.Random(308)
    specs = [
        # Mặt trước-trái & khe rễ giữa-trái (đỡ trọn vòm rễ trước, không để lọt mảng rễ trắng hẫng)
        (-10.6, 8.2, 1.90, 1.50, 1.75), (-9.4, 7.3, 1.85, 1.45, 1.70), (-11.3, 10.4, 1.70, 1.40, 1.55),
        (-8.0, 6.9, 1.85, 1.45, 1.75), (-6.5, 6.7, 1.75, 1.40, 1.65), (-7.8, 8.2, 1.75, 1.45, 1.95),
        # Mặt trước-giữa & trước-phải
        (-4.6, 6.7, 1.65, 1.35, 1.50), (-2.4, 7.2, 1.65, 1.35, 1.48), (-0.4, 8.6, 1.78, 1.42, 1.55),
        (1.4, 10.4, 1.85, 1.45, 1.58), (2.2, 12.4, 1.78, 1.42, 1.52), (1.8, 14.3, 1.68, 1.38, 1.48),
        # Vòng lưng phía sau & lấp kín hốc lõm giữa 2 bạnh rễ sau (chừa trống suối nguồn SPRING_PATH!)
        (-11.2, 12.8, 1.75, 1.42, 1.55), (-10.4, 14.8, 1.82, 1.46, 1.60), (-8.8, 16.2, 1.88, 1.48, 1.65),
        (-6.8, 16.8, 1.95, 1.52, 1.70), (-4.8, 16.9, 1.98, 1.55, 1.72), (-2.8, 16.6, 1.85, 1.45, 1.62),
        # 4 tảng đá núi cao hơn nép sát hốc lưng gốc cây để triệt tiêu bóng tối hốc rỗng phía sau
        (-6.3, 15.0, 1.75, 1.45, 2.35), (-4.7, 15.2, 1.80, 1.50, 2.45), (-3.1, 14.9, 1.65, 1.35, 2.15),
        (-7.9, 14.4, 1.65, 1.38, 2.10),
        # Cụm đá đệm nhỏ hơn xen kẽ quanh chân gốc
        (-9.8, 9.2, 1.25, 1.02, 1.18), (-7.2, 7.9, 1.30, 1.05, 1.25), (-1.4, 9.6, 1.22, 1.02, 1.15),
        (0.8, 11.8, 1.28, 1.06, 1.18), (-9.4, 13.8, 1.30, 1.08, 1.22), (-7.8, 15.5, 1.35, 1.12, 1.28),
        (-5.8, 15.9, 1.40, 1.15, 1.32), (-3.6, 15.7, 1.32, 1.08, 1.25), (-2.0, 14.8, 1.25, 1.02, 1.18),
        (-11.8, 11.6, 1.28, 1.06, 1.18), (-8.5, 8.9, 1.40, 1.18, 1.35), (0.2, 10.4, 1.38, 1.12, 1.25),
    ]
    items = []
    for k, (x, y, rx, ry, rz_h) in enumerate(specs):
        zg = zf(ctx, x, y)
        items.append(((x, y, zg + rz_h * 0.34), (rx, ry, rz_h), rng.uniform(0, 6.28), rng.uniform(-0.12, 0.12), 9200 + k, rng.uniform(0.65, 0.88)))
    ob = rock_pile(ctx, f"{P}_tree_base_boulders", parent, items, sub=2, mats=("rock", "rock_moss"), uv=0.4)
    add_ground(ctx, ob)
    ctx.n_base_boulders = len(items)
    return ob


def _import_and_conform_sacred_tree(ctx, name, parent, loc, rz, target_tris, height, tilt_x_deg=-20.0):
    """Nhập `a2r_sacred_tree.glb`, lọc sạch 100% đảo vụn & lưỡi đá thừa mặt sau (Ảnh 2 vòng trái),
    và vuốt cong toàn bộ viền chân rễ 360° cắm ngập sâu -0,48 m vào mặt đất + đá rêu (0 vết cắt dao ngang!)."""
    path = SCULPT_DIR / "a2r_sacred_tree.glb"
    if not path.is_file():
        if not ctx.allow_missing_sculpts:
            raise FileNotFoundError(f"Thiếu chi tiết nặn TRELLIS: {path}")
        G = Geo()
        G.lathe(Matrix(), [(0.3, 0.0), (0.2, 0.6), (0.5, 0.75), (0.0, 1.0)], 10, "bark")
        ob = G.build(ctx, name, parent)
        ob.scale = (height, height, height)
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
    # Bỏ khối hộp bao `Cube` 8 đỉnh thừa trong file glb gốc nếu có
    real_meshes = [o for o in meshes if len(o.data.vertices) > 50]
    for o in meshes:
        if o not in real_meshes:
            bpy.data.objects.remove(o, do_unlink=True)
    meshes = real_meshes
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active

    if tilt_x_deg:
        ob.data.transform(Matrix.Rotation(math.radians(tilt_x_deg), 4, "X"))

    # Cắt bỏ lớp đĩa mỏng sát đáy ảnh (3% thay vì 6% để giữ nguyên đầu rễ dài)
    zs_raw = [v.co.z for v in ob.data.vertices]
    zmin_r, zmax_r = min(zs_raw), max(zs_raw)
    zcut = zmin_r + 0.032 * (zmax_r - zmin_r)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < zcut], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()

    ob.data.calc_loop_triangles()
    n = len(ob.data.loop_triangles)
    if n > target_tris:
        mod = ob.modifiers.new("dec", "DECIMATE")
        mod.ratio = target_tris / n
        bpy.ops.object.modifier_apply(modifier=mod.name)

    vs = [v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    sc = height / (hi.z - lo.z)
    ob.data.transform(Matrix.Diagonal((sc, sc, sc, 1.0)) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    ob.data.transform(Matrix.Rotation(rz, 4, "Z"))

    tx, ty, z_place = loc
    # 1) Cắt sạch lưỡi đá nền Pixal3D dính ở mặt hậu (vùng y_world > 15.6 & bán kính > 4.6 m dưới z_world < 23.0 m)
    #    và lọc sạch 100% các mảnh vụn tách rời ở nửa dưới thân cây (z_world < 25.5 m)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    back_shard_verts = [
        v for v in bm.verts
        if (v.co.z + z_place) < 23.2 and (v.co.y + ty) > 15.4 and math.hypot(v.co.x, v.co.y) > 4.55
    ]
    if back_shard_verts:
        bmesh.ops.delete(bm, geom=back_shard_verts, context="VERTS")
        # Bịt kín viền hở mặt sau vừa cắt để không lộ bóng đen hốc rỗng trong lòng thân cây
        bnd_edges = [e for e in bm.edges if e.is_boundary and all((vv.co.z + z_place) < 23.6 for vv in e.verts)]
        if bnd_edges:
            ret_f = bmesh.ops.holes_fill(bm, edges=bnd_edges, sides=0)
            new_faces = [f for f in ret_f.get("faces", []) if f.is_valid]
            if new_faces:
                bmesh.ops.triangulate(bm, faces=new_faces)

    # Tìm thành phần liên thông bằng KDTree 5mm (miễn nhiễm 100% với biên làm tròn lưới và khe UV seam)
    from mathutils.kdtree import KDTree

    def _prune_detached_low_islands(bm_in):
        bm_in.verts.ensure_lookup_table()
        nv = len(bm_in.verts)
        kd = KDTree(nv)
        for idx_v, v in enumerate(bm_in.verts):
            kd.insert(v.co, idx_v)
        kd.balance()
        adj: list[list[int]] = [[] for _ in range(nv)]
        for idx_v, v in enumerate(bm_in.verts):
            for (_co, j_idx, _dist) in kd.find_range(v.co, 6e-3):
                if j_idx != idx_v:
                    adj[idx_v].append(j_idx)
        for e in bm_in.edges:
            ia, ib = e.verts[0].index, e.verts[1].index
            adj[ia].append(ib)
            adj[ib].append(ia)
        visited = [False] * nv
        comps: list[list[int]] = []
        for i in range(nv):
            if visited[i]:
                continue
            stack = [i]
            visited[i] = True
            comp = [i]
            while stack:
                u = stack.pop()
                for w_i in adj[u]:
                    if not visited[w_i]:
                        visited[w_i] = True
                        comp.append(w_i)
                        stack.append(w_i)
            comps.append(comp)
        comps.sort(key=len, reverse=True)
        drop_ids = set()
        for comp in comps[1:]:
            zmax_c = max(bm_in.verts[idx_v].co.z + z_place for idx_v in comp)
            if zmax_c < 25.8:
                drop_ids.update(comp)
        if drop_ids:
            bmesh.ops.delete(bm_in, geom=[bm_in.verts[idx_v] for idx_v in drop_ids], context="VERTS")

    _prune_detached_low_islands(bm)

    # 2) Trước tiên: thu gọn nhẹ mọi mút rễ vươn lố ra ngoài mép vách 16 m vào đúng lòng quần thể đá rêu gốc cây (zg >= 16.05 m),
    #    tuyệt đối không để mút rễ nào thò ra khoảng không 11 m bị cắt ngang hay kéo giãn thành rèm trắng!
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        zw = v.co.z + z_place
        if zw >= 23.8:
            continue
        wx, wy = v.co.x + tx, v.co.y + ty
        zg_raw = zf(ctx, wx, wy)
        if zg_raw < 15.95:
            sc_hit = 0.36
            for step_i in range(1, 22):
                sc_try = 1.0 - 0.03 * step_i
                if zf(ctx, tx + v.co.x * sc_try, ty + v.co.y * sc_try) >= 16.05:
                    sc_hit = sc_try
                    break
            tuck = float(lay._ss((23.8 - zw) / 2.2))
            sc_eff = 1.0 - (1.0 - sc_hit) * tuck
            v.co.x *= sc_eff
            v.co.y *= sc_eff

    # Đo lại đường biên đáy thực tế `z_rim(theta)` trên 72 quạt góc (5°/quạt) quanh 360° sau khi đã ôm gọn vào mặt đá,
    # rồi vuốt toàn bộ viền chân rễ cắm ngập sâu -0,42 m vào lòng đá rêu & đất cao nguyên (max_360_gap_m == 0.0 m!).
    n_bins = 72
    bin_zmin = np.full(n_bins, 23.8, dtype=np.float64)
    for v in bm.verts:
        zw = v.co.z + z_place
        if zw >= 24.2:
            continue
        b_idx = int(((math.degrees(math.atan2(v.co.y, v.co.x)) + 180.0) / 5.0)) % n_bins
        if zw < bin_zmin[b_idx]:
            bin_zmin[b_idx] = zw
    bin_smooth = np.copy(bin_zmin)
    for k_s in range(n_bins):
        bin_smooth[k_s] = float(np.mean([bin_zmin[(k_s + d_k) % n_bins] for d_k in (-2, -1, 0, 1, 2)]))

    for v in bm.verts:
        zw = v.co.z + z_place
        if zw >= 23.6:
            continue
        wx, wy = v.co.x + tx, v.co.y + ty
        zg = zf(ctx, wx, wy)
        ang_d = (math.degrees(math.atan2(v.co.y, v.co.x)) + 180.0) / 5.0
        b0 = int(math.floor(ang_d)) % n_bins
        b1 = (b0 + 1) % n_bins
        frac = ang_d - math.floor(ang_d)
        z_rim = bin_smooth[b0] * (1.0 - frac) + bin_smooth[b1] * frac
        h_above = max(0.0, zw - (z_rim + 0.22))
        w_pull = float(lay._ss((1.75 - h_above) / 1.75))
        if w_pull <= 1e-4:
            continue
        z_target = zg - 0.42
        if zw > z_target:
            zw_new = zw * (1.0 - w_pull) + z_target * w_pull
            v.co.z = zw_new - z_place
            curl = 1.0 - 0.03 * (w_pull ** 2)
            v.co.x *= curl
            v.co.y *= curl

    _prune_detached_low_islands(bm)

    bm.normal_update()
    bm.to_mesh(ob.data)
    bm.free()

    for p in ob.data.polygons:
        p.use_smooth = True
    for i, m in enumerate(ob.data.materials):
        if m is not None:
            m.name = f"{name}_baked_{i}"
    ob.name = ob.data.name = name
    ob.location = loc
    ob.parent = parent
    return ob


def build_tree(ctx, parent):
    """Dựng quần thể đá rêu gốc cây + Đại Cổ Thụ bám đá 360° + 26 mạch rễ phụ hữu cơ cả trước vách lẫn sau lưng núi."""
    g = group(ctx, f"{P}_sacred_tree_grp", parent)
    # 1. Dựng quần thể đá rêu gốc cây trước để raycast mặt đất `zf` nhận diện mặt đá
    _build_tree_base_boulders(ctx, g)

    # 2. Nhập và vuốt liền mạch 360° chân rễ Đại Cổ Thụ ăn sâu vào đá rêu & cao nguyên
    tx, ty, _ = lay.TREE_BASE
    rz = face_camera_rz(tx, ty)
    tree = _import_and_conform_sacred_tree(
        ctx, f"{P}_sacred_tree", g,
        loc=(tx, ty, ctx.tree_z0), rz=rz, target_tris=ctx.tree_tris, height=ctx.tree_h, tilt_x_deg=-20.0,
    )
    tree["face_rz"] = rz

    # 3. Đan các mạch rễ phụ thanh mảnh (bán kính 0,24 -> 0,04 m, đồng màu vỏ bạc vân ngọc) bám sát BVHTree vách đá & đá rêu 360°
    from mathutils.bvhtree import BVHTree as _BVH
    bm_cliff = bmesh.new()
    for o_cl in ctx.scene.objects:
        if o_cl.type == "MESH" and o_cl.name.startswith((f"{P}_terrain", f"{P}_cliff_rocks_", f"{P}_tree_base_boulders")):
            bm_tmp = bmesh.new()
            bm_tmp.from_mesh(o_cl.data)
            bm_tmp.transform(o_cl.matrix_world)
            vmap_c = {v: bm_cliff.verts.new(v.co) for v in bm_tmp.verts}
            for f_c in bm_tmp.faces:
                try:
                    bm_cliff.faces.new([vmap_c[v] for v in f_c.verts])
                except ValueError:
                    pass
            bm_tmp.free()
    cliff_bvh = _BVH.FromBMesh(bm_cliff)
    bm_cliff.free()

    G = Geo()
    front_count = 0
    back_count = 0

    def _gnarled_root(pts_raw, rad_raw, seed_r):
        """Nặn mạch rễ uốn cong mượt (khử gãy góc) có gân rãnh vỏ cây lồi lõm tự nhiên (không ống tròn trơn)."""
        # Làm trơn đường tâm 2 lượt để không bao giờ gãy khúc vuông góc ở mép đá
        pts_sm = list(pts_raw)
        for _ in range(2):
            pts_sm = [pts_sm[0]] + [
                (0.25 * pts_sm[i - 1][0] + 0.50 * pts_sm[i][0] + 0.25 * pts_sm[i + 1][0],
                 0.25 * pts_sm[i - 1][1] + 0.50 * pts_sm[i][1] + 0.25 * pts_sm[i + 1][1],
                 0.25 * pts_sm[i - 1][2] + 0.50 * pts_sm[i][2] + 0.25 * pts_sm[i + 1][2])
                for i in range(1, len(pts_sm) - 1)
            ] + [pts_sm[-1]]
        v_start = len(G.bm.verts)
        G.tube(pts_sm, rad_raw, 12, "bark")
        G.bm.verts.ensure_lookup_table()
        n_ring = 12
        for idx_ring, p_c in enumerate(pts_sm):
            pc = Vector(p_c)
            for j_v in range(n_ring):
                vi = v_start + idx_ring * n_ring + j_v
                if vi >= len(G.bm.verts):
                    break
                vv = G.bm.verts[vi]
                dv = vv.co - pc
                if dv.length > 1e-5:
                    phi = 2 * math.pi * j_v / n_ring
                    flute_k = 1.0 + 0.22 * math.cos(3.0 * phi + idx_ring * 0.45 + seed_r) + 0.10 * math.sin(5.0 * phi - idx_ring * 0.3)
                    vv.co = pc + dv * flute_k

    # A) 13 mạch rễ phụ có gân vỏ lồi lõm tự nhiên mặt trước & hông, luồn thấp sát kẽ đá rêu (không nhô ống trơn)
    for k, (ang_deg, z_end) in enumerate(ctx.front_root_specs):
        ang = math.radians(ang_deg)
        dir_xy = Vector((math.cos(ang), math.sin(ang), 0.0))
        side_xy = Vector((-dir_xy.y, dir_xy.x, 0.0))
        pts, rad = [], []
        prev_z = zf(ctx, tx + dir_xy.x * 2.1, ty + dir_xy.y * 2.1)
        edge = None
        for i in range(20):
            t = i / 19
            dist_r = 2.1 + 6.3 * t
            wiggle = 0.24 * math.sin(t * 4.5 + k * 1.4) * t
            p2 = Vector((tx, ty, 0.0)) + dir_xy * dist_r + side_xy * wiggle
            zg = zf(ctx, p2.x, p2.y)
            if i > 4 and zg < prev_z - 1.35:
                edge = (p2.x - dir_xy.x * 0.12, p2.y - dir_xy.y * 0.12, prev_z)
                break
            prev_z = zg
            r_here = 0.28 * ((1.0 - 0.55 * t) ** 1.2) + 0.055
            z_collar = max(0.0, 18.8 - zg) * ((1.0 - min(1.0, t * 3.8)) ** 2)
            pts.append((p2.x, p2.y, zg + r_here * 0.15 + z_collar))
            rad.append(r_here)
        if edge is not None and len(pts) >= 3:
            x0, y0, ztop = edge
            r_lip = rad[-1]
            z_stop = max(z_end + 1.2, ztop - 2.1)
            for i in range(1, 8):
                t = i / 7
                drop_z = ztop - (ztop - z_stop) * (t ** 1.1)
                lat_wig = 0.16 * math.sin(t * 4.2 + k * 1.7)
                probe = Vector((x0 + dir_xy.x * 0.22 + side_xy.x * lat_wig, y0 + dir_xy.y * 0.22 + side_xy.y * lat_wig, drop_z))
                hit_co, hit_no, _, _ = cliff_bvh.find_nearest(probe)
                r_cur = max(0.04, r_lip * ((1.0 - 0.84 * t) ** 1.15))
                if hit_co is not None:
                    n_out = Vector((hit_no.x, hit_no.y, 0.0))
                    if n_out.length > 1e-4:
                        n_out.normalize()
                    bury = 0.14 - 0.55 * (t ** 2)
                    p_snap = hit_co + n_out * (r_cur * bury)
                    pts.append((p_snap.x, p_snap.y, drop_z))
                else:
                    pts.append((probe.x, probe.y, drop_z))
                rad.append(r_cur)
        elif len(pts) >= 4:
            pts[-1] = (pts[-1][0], pts[-1][1], pts[-1][2] - 0.35)
            rad[-1] = 0.045
        if len(pts) >= 4:
            _gnarled_root(pts, rad, k * 1.3)
            front_count += 1

    # B) 10 mạch rễ mặt sau & hông sau: bò sát mặt đá rêu từ trong chân gốc (0 thanh chống thẳng đơ giữa không trung!)
    for k, (ang_deg, reach_r) in enumerate(ctx.back_root_specs):
        ang = math.radians(ang_deg)
        dir_xy = Vector((math.cos(ang), math.sin(ang), 0.0))
        side_xy = Vector((-dir_xy.y, dir_xy.x, 0.0))
        pts, rad = [], []
        for i in range(16):
            t = i / 15
            dist_r = 2.2 + (reach_r - 2.2) * t
            wiggle = 0.24 * math.sin(t * 4.4 + k * 1.9) * math.sin(math.pi * t)
            px = np.clip(tx + dir_xy.x * dist_r + side_xy.x * wiggle, -19.1, 19.1)
            py = np.clip(ty + dir_xy.y * dist_r + side_xy.y * wiggle, -19.1, 18.8)
            zg = zf(ctx, float(px), float(py))
            r_here = 0.26 * ((1.0 - 0.78 * t) ** 1.2) + 0.045
            plunge = -0.38 * max(0.0, (t - 0.70) / 0.30) ** 1.35 - 0.18 * max(0.0, (0.18 - t) / 0.18)
            pts.append((float(px), float(py), zg + r_here * 0.14 + plunge))
            rad.append(r_here)
        _gnarled_root(pts, rad, 30.0 + k * 1.7)
        back_count += 1

    ctx.front_cliff_roots = front_count
    ctx.back_roots = back_count
    G.build(ctx, f"{P}_tree_roots_cliff", g, uv=0.45, smooth=True)
    return g


# ---------------- 11. bố cục tuyến đường uốn mượt, ngã ba bo tròn & tiểu cảnh ----------------

def make_rock_blocked(ctx):
    discs = [
        (*lay.POOL_C, lay.POOL_R + 0.8),
        (UPPER_FALLS_TOP[0], UPPER_FALLS_TOP[1], 2.2),
        ((ARCH_PILLARS[0][0] + ARCH_PILLARS[1][0]) / 2 + 1.5, (ARCH_PILLARS[0][1] + ARCH_PILLARS[1][1]) / 2, 5.0),
    ]
    for (x, y) in ARCH_PILLARS:
        discs.append((x, y, 2.4))
    for jx, jy, jr in ctx.junction_plazas:
        discs.append((jx, jy, jr + 0.7))

    rects = [(h["c"][0], h["c"][1], h["rz"], h["w"] / 2 + 0.9, h["d"] / 2 + 0.9) for h in HOUSES.values()]
    h1 = HOUSES["N1"]
    c1x = h1["c"][0] + 4.3 * math.cos(h1["rz"]) - (-1.35) * math.sin(h1["rz"])
    c1y = h1["c"][1] + 4.3 * math.sin(h1["rz"]) + (-1.35) * math.cos(h1["rz"])
    rects.append((c1x, c1y, h1["rz"], 1.8, 2.1))

    lines = [
        ([STAIRS_MAIN["p0"], STAIRS_MAIN["p1"]], STAIRS_MAIN["w"] / 2 + 0.80),
        ([STAIRS_DOCK["p0"], STAIRS_DOCK["p1"]], STAIRS_DOCK["w"] / 2 + 0.75),
        ([BRIDGE["a"], BRIDGE["b"]], BRIDGE["w"] / 2 + 1.0),
        (lay.STREAM_PATH, lay.STREAM_HALF_W + 0.3),
        ([DOCK["a"], DOCK["b"]], DOCK["w"] / 2 + 0.65),
        (ctx.arch_wall, 1.25),
    ]
    path_lines = [(pts, w / 2 + 0.55) for pts, w in ctx.paths]

    def blocked(x, y, r=0.0, ztop=None):
        if any(math.hypot(x - cx, y - cy) < rr + r * 0.7 for cx, cy, rr in discs):
            return True
        for cx, cy, rz, hx, hy in rects:
            lx = (x - cx) * math.cos(rz) + (y - cy) * math.sin(rz)
            ly = -(x - cx) * math.sin(rz) + (y - cy) * math.cos(rz)
            if abs(lx) < hx + r * 0.65 and abs(ly) < hy + r * 0.65:
                return True
        if any(float(lay.dist_to_path(np.array(x), np.array(y), pts)) < w + r * 0.7 for pts, w in lines):
            return True
        for pts, w in path_lines:
            if float(lay.dist_to_path(np.array(x), np.array(y), pts)) >= w + r * 0.7:
                continue
            if ztop is None:
                return True
            px, py = min(pts, key=lambda q: math.hypot(q[0] - x, q[1] - y))
            if ztop > min(zf(ctx, px, py), zf(ctx, x + (px - x) * 0.5, y + (py - y) * 0.5)) - 0.3:
                return True
        return False

    return blocked


def layout_items(ctx):
    img = lambda uvs, reg: path_from_image(ctx, uvs, reg)  # noqa: E731
    ba, bb = Vector((*BRIDGE["a"], 0)), Vector((*BRIDGE["b"], 0))
    u_br = (bb - ba).normalized()

    h1 = HOUSES["N1"]
    r1 = h1["rz"]
    n1_step = (
        h1["c"][0] + 6.35 * math.cos(r1) - (-1.35) * math.sin(r1),
        h1["c"][1] + 6.35 * math.sin(r1) + (-1.35) * math.cos(r1),
    )
    h2 = HOUSES["N2"]
    r2 = h2["rz"]
    n2_step = (
        h2["c"][0] - (-4.25) * math.sin(r2),
        h2["c"][1] + (-4.25) * math.cos(r2),
    )

    # Đầu các nhịp cầu thang — để chừa đoạn cổ đường thoáng ở đỉnh STAIRS_MAIN (-3.45, 2.70) rồi mới tách chạc chữ Y mềm mại!
    dk_top = (1.88, -9.17)          # sát ngưỡng trên STAIRS_DOCK (2.10, -9.20)
    st_bot = (-10.04, -2.96)        # thẳng trục đón êm vào chân STAIRS_MAIN (-9.85, -2.80)
    st_top = (-3.25, 2.86)          # thẳng trục bước ra từ đỉnh STAIRS_MAIN (-3.45, 2.70)
    br_west = (float(ba.x + u_br.x * 0.12), float(ba.y + u_br.y * 0.12))
    br_east = (float(bb.x - u_br.x * 0.12), float(bb.y - u_br.y * 0.12))
    fence_gate = (1.85, -17.35)
    arch_apron = (-14.55, 6.55)

    fork_fence = (-2.25, -10.15)
    fork_n1 = (-4.95, -9.75)
    fork_bot = (-10.18, -3.10)      # chiếu nghỉ đá bo tròn tự nhiên dưới chân cầu thang
    fork_upper = (-2.15, 3.82)      # ngã ba chữ Y mở thoáng phía trước đỉnh cầu thang (0 gờ đá cắt ngang bậc trên!)

    ctx.junction_plazas = [
        (*fork_upper, 1.52),
        (*fork_bot, 1.18),
        (*fork_fence, 1.25),
        (*fork_n1, 1.22),
    ]

    ctx.path_controls = [
        # 0: Tuyến chính Thềm Làng uốn chữ S mềm mại rồi vòng ôm mượt vào đúng trục chân cầu thang sườn đồi
        ([dk_top, (0.25, -9.48), fork_fence, fork_n1, (-7.55, -8.45), (-9.85, -6.25), (-10.55, -4.35), st_bot], 2.08),
        # 1: Nhánh đón từ cổng hàng rào gỗ mộc tiền cảnh vào tuyến chính
        ([fence_gate, (1.05, -14.85), (-0.45, -12.35), fork_fence], 1.65),
        # 2: Nhánh rẽ êm vào bậc sảnh hiên Nhà N1
        ([fork_n1, (-5.80, -10.48), (-6.65, -11.02), n1_step], 1.65),
        # 3: Tuyến Thềm Trên từ đầu cầu thang đá lên ngã ba chữ Y rồi uốn sang phải vào miệng tây Cầu Vòm Đá
        ([st_top, fork_upper, (0.45, 3.65), (2.85, 3.85), br_west], 2.12),
        # 4: Nhánh Thềm Trên tách mượt sang trái từ ngã ba (cách xa đầu thang >= 1,4 m, không cắt qua mặt bậc!)
        ([fork_upper, (-4.55, 4.38), (-7.65, 4.58), (-10.75, 4.95), (-12.85, 5.58), arch_apron], 1.72),
        # 5: Tuyến bên kia Cầu Vòm Đá lượn êm dẫn tới bậc hiên Nhà N2
        ([br_east, (14.48, 10.62), (15.12, 10.42), n2_step], 1.55),
    ]
    ctx.paths = [(lay.catmull_rom_chain(ctrl, step=0.26), w) for ctrl, w in ctx.path_controls]

    ctx.mouth_openings = [
        (*dk_top, 1.25), (*STAIRS_DOCK["p0"], 1.20),
        (*st_bot, 1.40), (*STAIRS_MAIN["p0"], 1.38),
        (*st_top, 1.55), (*STAIRS_MAIN["p1"], 1.50),
        (-3.25, 3.65, 1.35),
        (*br_west, 1.65), (*BRIDGE["a"], 1.65),
        (*br_east, 1.55), (*BRIDGE["b"], 1.55),
        (*n1_step, 1.20), (*n2_step, 1.15),
        (*fence_gate, 1.15), (*arch_apron, 1.35),
    ]
    ctx.key_nodes = {
        "dock": STAIRS_DOCK["p1"],
        "fence_gate": fence_gate,
        "house_N1": n1_step,
        "stairs_top_fork": fork_upper,
        "arch_gate": arch_apron,
        "bridge_west": BRIDGE["a"],
        "bridge_east": BRIDGE["b"],
        "house_N2": n2_step,
    }

    ctx.fence_runs = [
        [(-8.9, -18.2), (-5.8, -18.5), (-2.7, -18.6), (0.15, -18.35)],
        [(3.45, -17.85), (5.05, -17.15), (5.85, -15.35)],
    ]
    ctx.garden_bench = (-1.65, -14.55, math.radians(-148))
    ctx.crates = [(-9.9, -15.8, 0.72, 0.0), (-9.0, -16.2, 0.66, 0.0), (-9.55, -15.9, 0.56, 0.68)]
    ctx.barrels = [(-11.35, -7.85), (-11.85, -7.25), (4.55, -16.55)]
    # Bỏ toàn bộ đèn trụ lẻ ngoài trời theo chỉ đạo tác giả — chỉ giữ duy nhất 1 đèn lồng treo ở chính giữa Cổng Vòm!
    ctx.village_lanterns = []
    ctx.garden_rocks = [
        (-5.6, -16.8, 0.85), (-1.4, -17.4, 0.78), (4.4, -14.2, 0.82), (3.8, -6.6, 0.88),
        (-0.8, -6.2, 0.80), (-4.2, -5.8, 0.74), (-6.4, -13.8, 0.76), (-10.8, -17.2, 0.86),
        (12.2, 13.4, 0.72), (18.2, 11.4, 0.75),
    ]

    b_low = [
        (-5.2, -12.6, 0.72), (-3.1, -13.8, 0.76), (0.8, -16.8, 0.74), (3.9, -15.6, 0.72),
        (3.4, -7.2, 0.75), (-0.4, -7.2, 0.72), (-4.6, -6.6, 0.74), (-6.8, -12.8, 0.72),
        (-10.8, -15.4, 0.78), (-16.8, -14.8, 0.76),
    ]
    b_mid = [(x, y, 0.72) for x, y in img([(560, 562), (642, 566)], "mid")]
    b_east = [(13.4, 13.8, 0.70), (18.1, 12.6, 0.72)]
    safe_bushes = []
    for bx, by, br in b_low + b_mid + b_east:
        if any(float(lay.dist_to_path(np.array(bx), np.array(by), pts)) < pw / 2 + br + 0.30 for pts, pw in ctx.paths):
            continue
        if float(lay.dist_to_path(np.array(bx), np.array(by), [STAIRS_MAIN["p0"], STAIRS_MAIN["p1"]])) < STAIRS_MAIN["w"] / 2 + br + 0.45:
            continue
        safe_bushes.append((bx, by, br))
    ctx.bushes = safe_bushes

    # Bỏ 3 đèn đứng lẻ — chỉ giữ đúng 1 chiếc đèn lồng treo chính giữa Cổng Vòm!
    ctx.lantern_spots = []
    ctx.peaks = [
        (4.6, 18.9, 28.7, 4.2, 1.1), (0.35, 18.0, 25.9, 3.0, 1.8), (-3.8, 17.4, 25.2, 2.8, 2.0), (10.5, 18.9, 22.3, 3.0, 1.0),
        (14.6, 19.35, 20.0, 2.6, 0.6), (-11.4, 9.8, 26.0, 3.0, 2.6), (-13.0, 9.9, 23.5, 2.0, 2.0), (-19.0, -1.6, 16.2, 1.0, 1.5),
    ]
    # 13 góc rễ thanh mảnh mặt trước & hông (-118° .. -22°) rủ bám vách đá + 10 góc rễ mặt sau & hông sau (28° .. 196°) bám đá lưng núi
    ctx.front_root_specs = [
        (-118 + k * 8.0, lay.Z_MID + 0.35 + (k % 3) * 0.65)
        for k in range(13)
    ]
    ctx.back_root_specs = [
        (32, 6.2), (52, 6.0), (74, 5.8), (94, 5.9), (112, 6.2),
        (130, 6.5), (146, 6.8), (164, 7.2), (180, 7.4), (-174, 7.2),
    ]

    # Tường kè đá khối thềm cổng vòm: dừng gọn ở sườn tây trước chân cầu thang (-11.4, -0.4) để cầu thang tựa vào đá tự nhiên
    raw_aw = path_from_image(ctx, [(287, 562), (330, 566)], "arch")
    ctx.arch_wall = raw_aw + [(-11.55, -0.65)]
    ctx.rock_blocked = make_rock_blocked(ctx)
    ctx.tree_z0, ctx.tree_h, ctx.tree_tris = 18.0, 25.6, 70_000


def build_arch_wall(ctx, parent):
    from singularity_kyoto_sanctuary_real_parts import moss_cap
    G = Geo()
    rng = random.Random(17)
    pts = ctx.arch_wall
    for a, b in zip(pts, pts[1:]):
        u = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
        n_out = Vector((u.y, -u.x, 0))
        mid = Vector(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0))
        out = 1 if n_out.dot(Vector(lay.CAM_LOC) - mid) > 0 else -1
        n_out *= out
        L = (Vector((*b, 0)) - Vector((*a, 0))).length

        def zb(s_, a=a, u=u, n_out=n_out):
            p = Vector((*a, 0)) + u * s_ + n_out * 1.0
            return zf(ctx, p.x, p.y) - 0.3

        stone_wall(G, rng, a, b, zb, lambda s_: ARCH_Z, "rect", out=out, batter=0.06, thick=1.5, moss=0.35, mat=("block", "block_moss"))
        moss_cap(G, a, b, lambda s_: ARCH_Z, out=out, width=0.9, seed=L, inset0=0.35)
    return G.build(ctx, f"{P}_arch_retaining_wall", parent, uv=0.5)
