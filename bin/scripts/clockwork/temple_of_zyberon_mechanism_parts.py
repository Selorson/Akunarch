"""
Bộ phận riêng của Đại Quần Thể Đền Ngũ Giác Zyberon BẢN CƠ KHÍ (A1 `temple-of-zyberon` — v2 CMP).
Động cơ chung `assemble_mechanism_glb.py` tự động nạp module này và gọi `build(scene, root, mech, raw)`.

Nguồn:
- Concept: `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_a1_zyberon_tabaoki_complex_clockwork_hero.jpg`
- Thiết kế: `E:\\Akunarch\\docs\\p_all\\wave1_design.md` (mục A1.4–A1.7) & phản hồi CMP Vòng 1 (#41):
  + Khoét giếng tròn viền đá sáng lộ thiên trọn vẹn 9 đại bánh răng nan hoa vàng đồng sáng rực (`g_c1..g_c9`) trên mặt sân.
  + Nâng `base_color` vàng đồng sáng ấm (`metallic ~ 0.78`, `roughness ~ 0.30`) cho toàn bộ 9 bánh sân,
    2 cụm bánh tường T1/T2 và toàn bộ dải viền đồng kiến trúc.
- v3 (2026-11-16, `docs/p_all/zyberon_top_train_v3_design.md`): lắp đền Zyberon cũ thay tholos; vành `g_ring` 180T m60
  thay lan can T3 (khoét rãnh vào núi + má phải `ZY_stair_4`), kéo bằng `g_trp` trên trục đứng lộ thiên `s_tr` (−135°);
  vít me nâng khối đá của đền cũ; bỏ hết lư (anh chốt).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(HERE), str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import temple_of_zyberon_parts as zp  # noqa: E402

MM = 0.001

# Danh sách mảnh của bản thật bị bỏ trong bản cơ khí để lộ bộ máy.
DROP = [
    "ZY_outer_snow_apron",
    "ZY_courtyard_paving",
    "ZY_gold_path_0",
    "ZY_gold_path_1",
    "ZY_gold_path_2",
    "ZY_gold_path_3",
    "ZY_mountain_snow_drifts",
    "ZY_t1_front_wall",
    "ZY_t2_front_wall",
    "ZY_t3_parapet",       # vành răng g_ring thay lan can T3
]

# Đền cũ sang kim loại (L1): tiền tố tên vật liệu trong legacy_temple_2026-11-11.glb → khoá trong materials()
LEGACY_MATERIAL_MAP = {
    "zyberon_imperial_sandstone": "basalt",
    "zyberon_volcanic_obsidian": "marble_dark",
    "zyberon_antique_gold": "gold",
    "zyberon_solar_clerestory": "gold",
    "zyberon_sanctum_marble": "well_stone",
}

# Rãnh cho vành g_ring (r 5,193–5,46 · z 11,34–11,50) + 12 vấu chỉ góc (đến z 11,60) chạy qua núi và má thang phải
RING_CHANNEL = (5.10, 5.56, 11.29, 11.65)   # r trong, r ngoài, z dưới, z trên
RING_CHANNEL_TARGETS = ("ZY_mountain_mass", "ZY_stair_4_cheek_R", "ZY_stair_4_cheek_gold_R")
CROWN_ROLLER_AZ = (-170, -120, -45, -15, 5, 105, 135, 165)   # tránh núi 24–88°, thang −110…−74°, g_trp −135°
ARBOR_AZ_DEG = -135.0   # phương vị trục đứng s_tr quanh tâm T3
ARBOR_R = 5.88


def materials() -> dict:
    """Bộ vật liệu PBR Bản Cơ Khí (v2): đá phiến xám-xanh cơ khí + viền đá sáng + đồng vàng sáng ấm (`metallic ~ 0.78`, `roughness ~ 0.30`)."""
    ph = kit.build_polyhaven_gltf_material
    basalt_machined = ph(
        "ZY_cw_basalt_machined", "castle_wall_slates",
        base_override_linear=(0.13, 0.145, 0.175), metallic=0.38,
        rough_scale=0.55, rough_bias=0.06, contrast=1.25, ao_strength=0.38, res=512,
    )
    basalt_trim = ph(
        "ZY_cw_bronze_trim", "metal_plate_02",
        base_override_linear=(0.64, 0.48, 0.22), metallic=0.76,
        rough_scale=0.40, rough_bias=0.06, contrast=1.16, ao_strength=0.26, res=512,
    )
    well_stone = ph(
        "ZY_cw_well_light_stone", "marble_01",
        base_override_linear=(0.62, 0.64, 0.69), metallic=0.12,
        rough_scale=0.48, rough_bias=0.08, contrast=1.10, ao_strength=0.20, res=512,
    )
    outer_slate = ph(
        "ZY_cw_outer_slate", "castle_wall_slates",
        base_override_linear=(0.22, 0.25, 0.30), metallic=0.24,
        rough_scale=0.52, rough_bias=0.06, contrast=1.20, ao_strength=0.30, res=512,
    )
    marble_dark = ph(
        "ZY_cw_dark_plate", "metal_plate_02",
        base_override_linear=(0.085, 0.092, 0.11), metallic=0.55,
        rough_scale=0.52, rough_bias=0.06, contrast=1.22, ao_strength=0.35, res=512,
    )
    gold = ph(
        "ZY_cw_brass_gold", "metal_plate_02",
        base_override_linear=(0.92, 0.70, 0.26), metallic=0.78,
        rough_scale=0.38, rough_bias=0.06, contrast=1.12, ao_strength=0.22, res=512,
    )
    gear_brass_bright = ph(
        "ZY_cw_gear_brass_bright", "metal_plate_02",
        base_override_linear=(0.95, 0.74, 0.28), metallic=0.78,
        rough_scale=0.36, rough_bias=0.06, contrast=1.10, ao_strength=0.18, res=512,
    )
    gear_steel_warm = ph(
        "ZY_cw_gear_steel_warm", "metal_plate_02",
        base_override_linear=(0.68, 0.58, 0.38), metallic=0.76,
        rough_scale=0.38, rough_bias=0.06, contrast=1.12, ao_strength=0.20, res=512,
    )
    bronze = ph(
        "ZY_cw_aged_bronze", "metal_plate_02",
        base_override_linear=(0.74, 0.54, 0.24), metallic=0.78,
        rough_scale=0.40, rough_bias=0.06, contrast=1.15, ao_strength=0.24, res=512,
    )
    mountain_rock = ph(
        "ZY_cw_mountain_rock", "rock_face_03",
        base_override_linear=(0.14, 0.165, 0.21), metallic=0.28,
        rough_scale=0.58, contrast=1.42, ao_strength=0.42, res=512,
    )
    snow = ph(
        "ZY_cw_snow", "marble_01",
        base_override_linear=(0.90, 0.93, 0.97), metallic=0.0,
        contrast=1.06, ao_strength=0.15, rough_scale=0.52, rough_bias=0.10, res=512,
    )
    pine_green = ph(
        "ZY_cw_pine_green", "aerial_grass_rock",
        base_override_linear=(0.09, 0.17, 0.13), metallic=0.25, rough_scale=0.68, contrast=1.22, res=512,
    )
    gold_leaf = ph(
        "ZY_cw_gold_leaf", "mossy_rock",
        base_override_linear=(0.84, 0.56, 0.15), metallic=0.42, rough_scale=0.55, contrast=1.28, res=512,
    )
    crimson_leaf = ph(
        "ZY_cw_copper_leaf", "mossy_rock",
        base_override_linear=(0.54, 0.08, 0.12), metallic=0.32, rough_scale=0.60, contrast=1.28, res=512,
    )
    bark = ph(
        "ZY_cw_bark_bronze", "bark_brown_02",
        base_override_linear=(0.22, 0.15, 0.09), metallic=0.55, rough_scale=0.68, contrast=1.25, res=512,
    )
    ruby = ph(
        "ZY_cw_ruby", "metal_plate_02",
        base_override_linear=(0.55, 0.03, 0.07), metallic=0.20, rough_scale=0.25, res=512,
    )
    iron = ph(
        "ZY_cw_iron", "metal_plate_02",
        base_override_linear=(0.18, 0.19, 0.22), metallic=0.78, rough_scale=0.52, res=512,
    )
    return {
        "basalt": basalt_machined,
        "basalt_trim": basalt_trim,
        "well_stone": well_stone,
        "outer_slate": outer_slate,
        "courtyard_marble": well_stone,
        "column_marble": bronze,
        "marble_dark": marble_dark,
        "gold": gold,
        "gear_brass_bright": gear_brass_bright,
        "gear_steel_warm": gear_steel_warm,
        "bronze": bronze,
        "mountain_rock": mountain_rock,
        "snow": snow,
        "pine_green": pine_green,
        "gold_leaf": gold_leaf,
        "crimson_leaf": crimson_leaf,
        "bark": bark,
        "ruby": ruby,
        "iron": iron,
    }


def _drop(name: str):
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise KeyError(f"Không tìm thấy '{name}' để bỏ — kiểm tra lại temple_of_zyberon_parts.py và DROP.")
    for ch in list(ob.children_recursive):
        bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(ob, do_unlink=True)


def _regroup(scene, name: str, members: list[str], parent) -> bpy.types.Object:
    """Gom các mảnh (giữ nguyên ma trận thế giới) vào một empty ở gốc để chuyển động theo motion."""
    bpy.context.view_layer.update()
    g = kit.create_part_empty(scene, name)
    g.parent = parent
    for n in members:
        ob = bpy.data.objects[n]
        mw = ob.matrix_world.copy()
        ob.parent = g
        ob.matrix_world = mw
    return g


def _mm(v) -> Vector:
    return Vector(v) * MM


def build_rivets(ctx: zp.Ctx, name: str, points: list[tuple[float, float, float]], parent, r: float = 0.055):
    """Gộp nhiều đinh tán chỏm cầu vào 1 mesh duy nhất để tiết kiệm số object."""
    bm = bmesh.new()
    for p in points:
        res = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=4, radius=r)
        bmesh.ops.translate(bm, vec=Vector(p), verts=res["verts"])
    return zp._finish(ctx, bm, name, "gold", parent, uv_scale=2.0, smooth=True)


def build_outer_slate_apron(ctx: zp.Ctx, parent):
    """Thềm đá phiến xám-xanh cơ khí nằm BÊN NGOÀI tường ngũ giác (tuyệt đối không lấn vào sân chứa 9 bánh răng)."""
    g = zp.group(ctx, "CW_outer_slate_apron", parent)
    # Chia 5 dải hình thang nối từ 5 cạnh ngoài của PENT_VERTS ra mép bệ vuông 41.4×41.4 m
    outer_pts = [
        (3.2, -20.55),
        (-20.55, -20.55),
        (-20.55, 4.8),
        (-3.2, 20.55),
        (20.55, -5.2),
    ]
    bm = bmesh.new()
    z_b, z_t = -0.50, 0.01
    for k in range(5):
        kn = (k + 1) % 5
        ix0, iy0 = zp.PENT_VERTS[k][0] * 0.99, zp.PENT_VERTS[k][1] * 0.99
        ix1, iy1 = zp.PENT_VERTS[kn][0] * 0.99, zp.PENT_VERTS[kn][1] * 0.99
        ox0, oy0 = outer_pts[k]
        ox1, oy1 = outer_pts[kn]
        quad_xy = [(ix0, iy0), (ox0, oy0), (ox1, oy1), (ix1, iy1)]
        vb = [bm.verts.new((x, y, z_b)) for x, y in quad_xy]
        vt = [bm.verts.new((x, y, z_t)) for x, y in quad_xy]
        bm.faces.new(vt)
        bm.faces.new(list(reversed(vb)))
        for s in range(4):
            sn = (s + 1) % 4
            bm.faces.new([vb[s], vb[sn], vt[sn], vt[s]])
    # Bù thêm góc sau-phải & trước-phải của bệ vuông ngoài tường ngũ giác
    for extra_xy in (
        [(zp.PENT_VERTS[4][0] * 0.99, zp.PENT_VERTS[4][1] * 0.99), (20.55, -20.55), (20.55, -5.2)],
        [(zp.PENT_VERTS[0][0] * 0.99, zp.PENT_VERTS[0][1] * 0.99), (3.2, -20.55), (20.55, -20.55), (zp.PENT_VERTS[4][0] * 0.99, zp.PENT_VERTS[4][1] * 0.99)],
        [(zp.PENT_VERTS[3][0] * 0.99, zp.PENT_VERTS[3][1] * 0.99), (-3.2, 20.55), (20.55, 20.55), (20.55, -5.2), (zp.PENT_VERTS[4][0] * 0.99, zp.PENT_VERTS[4][1] * 0.99)],
        [(zp.PENT_VERTS[2][0] * 0.99, zp.PENT_VERTS[2][1] * 0.99), (-20.55, 4.8), (-20.55, 20.55), (-3.2, 20.55), (zp.PENT_VERTS[3][0] * 0.99, zp.PENT_VERTS[3][1] * 0.99)],
    ):
        vb = [bm.verts.new((x, y, z_b)) for x, y in extra_xy]
        vt = [bm.verts.new((x, y, z_t)) for x, y in extra_xy]
        bm.faces.new(vt)
        bm.faces.new(list(reversed(vb)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for fc in bm.faces:
        if fc.calc_center_median().z > -0.02 and fc.normal.z < 0.0:
            fc.normal_flip()
    zp._finish(ctx, bm, "CW_outer_slate_slab", "outer_slate", g, uv_scale=0.18)

    for idx_t, (tx, ty, tz, _th) in enumerate(zp.GOLD_TREE_PLACEMENTS + zp.CRIMSON_TREE_PLACEMENTS):
        if tz <= 0.1:
            zp.box(ctx, f"CW_tree_planter_{idx_t}", (tx, ty, 0.14), (2.7, 2.7, 0.28), "basalt_trim", g, bevel=0.02)
    return g


def build_courtyard_gear_pit(ctx: zp.Ctx, parent, raw: dict):
    """Hố máy lộ thiên dưới sân ngũ giác: khoét rõ 9 giếng tròn viền đá sáng + đồng vàng cho `g_c1..g_c9`."""
    g = zp.group(ctx, "CW_courtyard_pit", parent)

    # 1. Sàn đáy hố máy ngũ giác tối dưới các bánh răng sân (z = -0.46 m, pháp tuyến +Z hướng lên)
    ccw_pent = list(reversed(zp.PENT_VERTS))
    bm_flr = bmesh.new()
    z_b, z_t = -0.52, -0.36
    vb = [bm_flr.verts.new((x * 0.96, y * 0.96, z_b)) for x, y in ccw_pent]
    vt = [bm_flr.verts.new((x * 0.96, y * 0.96, z_t)) for x, y in ccw_pent]
    cb = bm_flr.verts.new((-0.5, -5.0, z_b))
    ct = bm_flr.verts.new((-0.5, -5.0, z_t))
    for k in range(5):
        kn = (k + 1) % 5
        bm_flr.faces.new([ct, vt[k], vt[kn]])
        bm_flr.faces.new([cb, vb[kn], vb[k]])
        bm_flr.faces.new([vb[k], vb[kn], vt[kn], vt[k]])
    bmesh.ops.recalc_face_normals(bm_flr, faces=bm_flr.faces)
    for fc in bm_flr.faces:
        if fc.calc_center_median().z > -0.38 and fc.normal.z < 0.0:
            fc.normal_flip()
    zp._finish(ctx, bm_flr, "CW_courtyard_pit_floor", "marble_dark", g, uv_scale=0.22)

    # 2. Mảng sàn sân viền đá sáng ở những ô trống NGOÀI bán kính của cả 9 giếng bánh răng (z = -0.35 → +0.02 m)
    # Chia lưới mịn trong sân ngũ giác để tạo tấm cầu cơ khí khoét 9 lỗ tròn sắc nét 0 chồng lấn bánh răng
    def inside_pent(px: float, py: float) -> bool:
        # ccw_pent ngược chiều kim đồng hồ: điểm nằm bên trái mọi cạnh có hướng
        for k in range(5):
            x0, y0 = ccw_pent[k][0] * 0.95, ccw_pent[k][1] * 0.95
            x1, y1 = ccw_pent[(k + 1) % 5][0] * 0.95, ccw_pent[(k + 1) % 5][1] * 0.95
            if (x1 - x0) * (py - y0) - (y1 - y0) * (px - x0) < 0.0:
                return False
        return py < -3.35

    # 3. Vành giếng tròn viền đá sáng (`CW_courtyard_well_stone`) + gờ chỉ vàng đồng sáng (`CW_courtyard_well_gold`)
    # Tự động chừa họng ăn khớp nơi 2 bánh răng kề nhau tiếp xúc (dạng cầu máy đồng hồ Thụy Sĩ hình số 8)
    bm_stone = bmesh.new()
    bm_gold = bmesh.new()
    rivet_pts: list[tuple[float, float, float]] = []
    n_seg = 48

    def add_arc_ring(bm_target: bmesh.types.BMesh, cx: float, cy: float, r0: float, r1: float, z0: float, z1: float, a0: float, a1: float):
        pts = [
            (cx + r0 * math.cos(a0), cy + r0 * math.sin(a0)),
            (cx + r1 * math.cos(a0), cy + r1 * math.sin(a0)),
            (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1)),
            (cx + r0 * math.cos(a1), cy + r0 * math.sin(a1)),
        ]
        v_lo = [bm_target.verts.new((x, y, z0)) for x, y in pts]
        v_hi = [bm_target.verts.new((x, y, z1)) for x, y in pts]
        bm_target.faces.new(v_hi)
        bm_target.faces.new(list(reversed(v_lo)))
        for s in range(4):
            sn = (s + 1) % 4
            bm_target.faces.new([v_lo[s], v_lo[sn], v_hi[sn], v_hi[s]])

    for idx, (cx, cy, r_gear) in enumerate(zp.COURTYARD_GEAR_CENTERS):
        zp.prism(ctx, f"CW_courtyard_bearing_{idx}", 20, 0.44, -0.48, -0.18,
                 "gold", g, bevel=0.015, location=(cx, cy, 0.0))
        for k in range(n_seg):
            a0 = 2.0 * math.pi * k / n_seg
            a1 = 2.0 * math.pi * (k + 1) / n_seg
            amid = 0.5 * (a0 + a1)
            mx = cx + (r_gear + 0.18) * math.cos(amid)
            my = cy + (r_gear + 0.18) * math.sin(amid)
            # Không dựng thành giếng đè vào lòng bánh răng lân cận
            blocked = any(
                j != idx and math.hypot(mx - ox, my - oy) < (orad + 0.07)
                for j, (ox, oy, orad) in enumerate(zp.COURTYARD_GEAR_CENTERS)
            )
            if blocked:
                continue
            add_arc_ring(bm_stone, cx, cy, r_gear + 0.07, r_gear + 0.44, -0.35, 0.02, a0, a1)
            add_arc_ring(bm_gold, cx, cy, r_gear + 0.06, r_gear + 0.19, 0.02, 0.06, a0, a1)
            if k % 4 == 0:
                rivet_pts.append((cx + (r_gear + 0.31) * math.cos(amid), cy + (r_gear + 0.31) * math.sin(amid), 0.03))

    # Lát sàn đá cơ khí ở các mảng tam giác góc sân ngoài phạm vi 9 giếng tròn để nổi bật 9 hốc giếng tròn
    nx_g, ny_g = 38, 28
    x_min, x_max = -15.2, 15.2
    y_min, y_max = -15.0, -3.4
    dx_g = (x_max - x_min) / nx_g
    dy_g = (y_max - y_min) / ny_g
    for ix in range(nx_g):
        for iy in range(ny_g):
            px = x_min + (ix + 0.5) * dx_g
            py = y_min + (iy + 0.5) * dy_g
            if not inside_pent(px, py):
                continue
            if any(math.hypot(px - gx, py - gy) < (gr + 0.36) for gx, gy, gr in zp.COURTYARD_GEAR_CENTERS):
                continue
            pts_cell = [
                (px - 0.51 * dx_g, py - 0.51 * dy_g),
                (px + 0.51 * dx_g, py - 0.51 * dy_g),
                (px + 0.51 * dx_g, py + 0.51 * dy_g),
                (px - 0.51 * dx_g, py + 0.51 * dy_g),
            ]
            v_lo = [bm_stone.verts.new((x, y, -0.35)) for x, y in pts_cell]
            v_hi = [bm_stone.verts.new((x, y, 0.005)) for x, y in pts_cell]
            bm_stone.faces.new(v_hi)
            bm_stone.faces.new(list(reversed(v_lo)))
            for s in range(4):
                sn = (s + 1) % 4
                bm_stone.faces.new([v_lo[s], v_lo[sn], v_hi[sn], v_hi[s]])

    bmesh.ops.recalc_face_normals(bm_stone, faces=bm_stone.faces)
    bmesh.ops.recalc_face_normals(bm_gold, faces=bm_gold.faces)
    zp._finish(ctx, bm_stone, "CW_courtyard_well_stone", "well_stone", g, uv_scale=0.22)
    zp._finish(ctx, bm_gold, "CW_courtyard_well_gold_bezels", "gold", g, uv_scale=0.35)

    # 4. Cầu dạo viền đồng vàng nối cổng ngoài vào cầu thang chính (nằm gọn giữa các giếng bánh răng, không che răng)
    walkways = [
        ("CW_walk_gate_to_stair", (-3.5, -11.4, 0.03), (1.15, 6.2, 0.05), -0.36),
        ("CW_walk_center_landing", (-1.5, -6.4, 0.03), (3.1, 3.2, 0.05), 0.0),
        ("CW_walk_right_aisle", (4.35, -7.8, 0.03), (0.82, 7.6, 0.05), 0.04),
    ]
    for wname, wc, wsz, wrz in walkways:
        zp.box(ctx, wname, wc, wsz, "basalt", g, rot=(0, 0, wrz), bevel=0.01)
        zp.box(ctx, f"{wname}_gold", (wc[0], wc[1], wc[2] + 0.012), (wsz[0] + 0.18, wsz[1] + 0.12, 0.035),
               "gold", g, rot=(0, 0, wrz), bevel=0.006)

    # Dầm đỡ trục ngang s_lay dưới đáy sân
    zp.box(ctx, "CW_layshaft_housing", (1.2, -4.2, -0.46), (0.55, 13.8, 0.18), "gold", g, bevel=0.02)
    build_rivets(ctx, "CW_courtyard_pit_rivets", rivet_pts, g, r=0.048)
    return g


def build_terrace_gear_alcoves(ctx: zp.Ctx, parent, raw: dict):
    """Hốc máy viền vàng đồng sáng lộ rõ cụm bánh răng tường T1 (`g_w1a..c`) và T2 (`g_w2a..c`)."""
    g = zp.group(ctx, "CW_terrace_alcoves", parent)
    t1x, t1y = zp.T1_CENTER
    t1w, t1d = zp.T1_SIZE
    yf1 = t1y - t1d / 2.0
    # Tường hậu lùi sâu 0.55 m sau trục bánh răng T1 (`y = -3.32 m`) + khung đồng vàng sáng bao quanh
    zp.box(ctx, "CW_t1_alcove_back", (t1x, yf1 + 0.62, zp.Z_T1 / 2.0), (t1w - 0.8, 0.24, zp.Z_T1 - 0.3),
           "marble_dark", g, bevel=0.025)
    zp.box(ctx, "CW_t1_alcove_beam_top", (-4.6, yf1 + 0.14, zp.Z_T1 - 0.35), (4.8, 0.44, 0.28),
           "gold", g, bevel=0.02)
    zp.box(ctx, "CW_t1_alcove_beam_bot", (-4.6, yf1 + 0.14, 0.35), (4.8, 0.44, 0.28),
           "gold", g, bevel=0.02)
    for sx, tag in ((-6.9, "L"), (-2.3, "R"), (2.6, "R1"), (6.8, "R2"), (9.6, "R3")):
        zp.box(ctx, f"CW_t1_pilaster_{tag}", (sx, yf1 + 0.12, zp.Z_T1 / 2.0), (0.48, 0.46, zp.Z_T1 - 0.2),
               "gold", g, bevel=0.015)

    t2x, t2y = zp.T2_CENTER
    t2w, t2d = zp.T2_SIZE
    yf2 = t2y - t2d / 2.0
    # Tường hậu lùi sâu sau trục bánh răng T2 (`y = -0.72 m`) + khung đồng vàng sáng bao quanh
    zp.box(ctx, "CW_t2_alcove_back", (t2x, yf2 + 0.58, (zp.Z_T1 + zp.Z_T2) / 2.0), (t2w - 0.8, 0.24, zp.Z_T2 - zp.Z_T1 - 0.3),
           "marble_dark", g, bevel=0.025)
    zp.box(ctx, "CW_t2_alcove_beam_top", (4.4, yf2 + 0.10, zp.Z_T2 - 0.35), (4.6, 0.44, 0.28),
           "gold", g, bevel=0.02)
    zp.box(ctx, "CW_t2_alcove_beam_bot", (4.4, yf2 + 0.10, zp.Z_T1 + 0.35), (4.6, 0.44, 0.28),
           "gold", g, bevel=0.02)
    for sx, tag in ((-5.8, "L1"), (-2.4, "L2"), (2.1, "M"), (6.7, "R")):
        zp.box(ctx, f"CW_t2_pilaster_{tag}", (sx, yf2 + 0.10, (zp.Z_T1 + zp.Z_T2) / 2.0), (0.46, 0.44, zp.Z_T2 - zp.Z_T1 - 0.2),
               "gold", g, bevel=0.015)

    # Mâm viền đá sáng & vàng đồng trên mặt thềm T1 và T2 đúng concept cơ khí
    for idx_d, (dx, dy, dz, dr) in enumerate(((-6.8, -1.6, zp.Z_T1, 1.45), (5.4, -1.6, zp.Z_T1, 1.45), (-3.2, 1.0, zp.Z_T2, 1.20), (4.8, 1.0, zp.Z_T2, 1.20))):
        zp.prism(ctx, f"CW_terrace_well_stone_{idx_d}", 28, dr + 0.24, dz - 0.02, dz + 0.09, "well_stone", g, r_in=dr - 0.12, bevel=0.012, location=(dx, dy, 0.0))
        zp.prism(ctx, f"CW_terrace_well_gold_{idx_d}", 28, dr, dz + 0.01, dz + 0.12, "gold", g, r_in=dr - 0.28, bevel=0.01, location=(dx, dy, 0.0))

    # Chân kính hồng ngọc tại đầu các trục bánh răng tường
    for sid in ("s_w1a", "s_w1b", "s_w1c", "s_w2a", "s_w2b", "s_w2c"):
        s = next(x for x in raw["shafts"] if x["id"] == sid)
        p = _mm(s["origin"])
        zp.lathe(ctx, f"CW_jewel_{sid}", [(0.0, -0.08), (0.12, -0.06), (0.12, 0.06), (0.0, 0.08)],
                 "ruby", g, segments=16, location=(p.x, p.y - 0.18, p.z), rotation=(math.pi / 2.0, 0.0, 0.0))
    return g


def build_tholos_movement_frame(ctx: zp.Ctx, parent, raw: dict):
    """Khung đỡ bộ máy trong lõi T3 + gối đỡ trục đứng lộ thiên `s_tr` (đế trên sàn T2, tay đỡ từ thân T3)."""
    g = zp.group(ctx, "CW_tholos_movement_frame", parent)
    tx, ty = zp.T3_CENTER
    zp.box(ctx, "CW_core_beam_lower", (tx, ty - 0.8, 8.2), (3.4, 0.24, 0.26), "gold", g, bevel=0.02)
    zp.box(ctx, "CW_core_beam_upper", (tx, ty - 0.8, 9.8), (3.4, 0.24, 0.26), "gold", g, bevel=0.02)
    a = math.radians(ARBOR_AZ_DEG)
    ax, ay = tx + ARBOR_R * math.cos(a), ty + ARBOR_R * math.sin(a)
    zp.prism(ctx, "CW_arbor_bearing_base", 16, 0.26, zp.Z_T2, zp.Z_T2 + 0.32, "gold", g, bevel=0.02, location=(ax, ay, 0.0))
    zp.prism(ctx, "CW_arbor_bearing_collar", 16, 0.17, 10.48, 10.72, "gold", g, bevel=0.012, location=(ax, ay, 0.0))
    r0, r1 = zp.T3_R - 0.05, ARBOR_R - 0.15
    rm = 0.5 * (r0 + r1)
    zp.box(ctx, "CW_arbor_bracket", (tx + rm * math.cos(a), ty + rm * math.sin(a), 10.60),
           (r1 - r0, 0.22, 0.18), "gold", g, rot=(0, 0, a), bevel=0.01)
    return g


def build_crown_rollers(ctx: zp.Ctx, parent):
    """8 con lăn đồng cố định trên gờ T3 đỡ vành `g_ring` (r 5,33, z 11,13–11,32)."""
    g = zp.group(ctx, "CW_crown_rollers", parent)
    tx, ty = zp.T3_CENTER
    for k, az in enumerate(CROWN_ROLLER_AZ):
        a = math.radians(az)
        zp.prism(ctx, f"CW_crown_roller_{k}", 16, 0.11, 11.13, 11.32, "iron", g, bevel=0.01,
                 location=(tx + 5.33 * math.cos(a), ty + 5.33 * math.sin(a), 0.0))
    return g


def cut_ring_channel(ctx: zp.Ctx):
    """Khoét rãnh vành khuyên cho `g_ring` vào núi + má thang phải `ZY_stair_4` (Boolean EXACT, rồi xoá dao cắt)."""
    r0, r1, z0, z1 = RING_CHANNEL
    tx, ty = zp.T3_CENTER
    seg = 128
    bm = bmesh.new()
    ib, it, ob, ot = [[bm.verts.new((tx + r * math.cos(2 * math.pi * k / seg), ty + r * math.sin(2 * math.pi * k / seg), z))
                       for k in range(seg)] for r in (r0, r1) for z in (z0, z1)]
    for k in range(seg):
        j = (k + 1) % seg
        bm.faces.new([ob[k], ob[j], ot[j], ot[k]])
        bm.faces.new([ib[j], ib[k], it[k], it[j]])
        bm.faces.new([it[k], ot[k], ot[j], it[j]])
        bm.faces.new([ib[j], ob[j], ob[k], ib[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("CW_ring_channel_cutter")
    bm.to_mesh(me)
    bm.free()
    cutter = bpy.data.objects.new("CW_ring_channel_cutter", me)
    ctx.scene.collection.objects.link(cutter)
    for n in RING_CHANNEL_TARGETS:
        target = bpy.data.objects.get(n)
        if target is None:
            raise KeyError(f"Không thấy '{n}' để khoét rãnh vành")
        mod = target.modifiers.new("ring_channel", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cutter
        with bpy.context.temp_override(object=target, active_object=target, selected_objects=[target]):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    bpy.data.meshes.remove(me)


def reskin_legacy_temple(mats: dict):
    """Gán vật liệu kim loại cho phần dựng của đền cũ; giữ PBR gốc của các chi tiết nặn `mat_hero_*`."""
    for ob in bpy.data.objects["ZY_legacy_temple"].children_recursive:
        if ob.type != "MESH":
            continue
        for slot in ob.material_slots:
            name = slot.material.name if slot.material else ""
            key = next((v for k, v in LEGACY_MATERIAL_MAP.items() if name.startswith(k)), None)
            if key:
                slot.material = mats[key]


def legacy_object(prefix: str) -> str:
    hits = [o.name for o in bpy.data.objects if o.name.startswith(prefix)]
    if len(hits) != 1:
        raise RuntimeError(f"Cần đúng 1 '{prefix}*' trong đền cũ, thấy {hits}")
    return hits[0]


def build_tholos_ring_carrier(ctx: zp.Ctx, parent) -> bpy.types.Object:
    """12 vấu đồng chỉ góc trên mặt vành `g_ring` 180T (r 5,23–5,43, z 11,50–11,60), quay cùng vành."""
    g = zp.group(ctx, "CW_tholos_ring", parent)
    tx, ty = zp.T3_CENTER
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        lug = zp.box(ctx, f"CW_tholos_ring_lug_{k}", (tx + 5.33 * math.cos(ang), ty + 5.33 * math.sin(ang), 11.55),
                     (0.20, 0.16, 0.10), "gear_brass_bright", g, bevel=0.012)
        lug.rotation_euler = (0.0, 0.0, ang)
    return g


def build_pendulum(ctx: zp.Ctx, parent, pivot: Vector) -> bpy.types.Object:
    """Con lắc neo 3,0 m treo trong lõi T3 dưới Tholos, ăn khớp bánh thoát `g_esc`."""
    g = zp.group(ctx, "CW_pendulum", parent)
    length = 3.0
    zp.box(ctx, "CW_pendulum_rod", (pivot.x, pivot.y, pivot.z - length / 2.0), (0.07, 0.07, length),
           "iron", g, bevel=0.01)
    zp.lathe(ctx, "CW_pendulum_bob",
             [(0.0, -0.14), (0.34, -0.12), (0.48, 0.0), (0.34, 0.12), (0.0, 0.14)],
             "gold", g, segments=28, location=(pivot.x, pivot.y, pivot.z - length),
             rotation=(math.pi / 2.0, 0.0, 0.0))
    zp.lathe(ctx, "CW_pendulum_hub",
             [(0.0, -0.10), (0.14, -0.10), (0.14, 0.10), (0.0, 0.10)],
             "gold", g, segments=20, location=tuple(pivot),
             rotation=(math.pi / 2.0, 0.0, 0.0))
    for sgn in (-1, 1):
        tag = "R" if sgn > 0 else "L"
        arm = zp.box(ctx, f"CW_anchor_arm_{tag}", (0.0, 0.0, 0.0), (0.48, 0.06, 0.08), "iron", g, bevel=0.01)
        arm.location = (pivot.x + sgn * 0.22, pivot.y, pivot.z - 0.16)
        arm.rotation_euler = (0.0, sgn * math.radians(30.0), 0.0)
        pal = zp.box(ctx, f"CW_anchor_pallet_{tag}", (0.0, 0.0, 0.0), (0.07, 0.07, 0.16), "ruby", g, bevel=0.01)
        pal.location = (pivot.x + sgn * 0.42, pivot.y, pivot.z - 0.34)
    return g


def build_brazier_platter(ctx: zp.Ctx, idx: int, parent) -> bpy.types.Object:
    """Mâm đồng vàng sáng gọn ở tâm bánh sân `g_c{idx+1}`, để lộ trọn 6 nan hoa & vành răng bánh sân."""
    cx, cy, _r_gear = zp.COURTYARD_GEAR_CENTERS[idx]
    g = zp.group(ctx, f"CW_brazier_platter_{idx}", parent)
    zp.prism(ctx, f"CW_brazier_platter_disc_{idx}", 20, 0.62, -0.04, 0.045, "gear_brass_bright", g,
             bevel=0.015, location=(cx, cy, 0.0))
    return g


def _upgrade_gear_materials(scene: bpy.types.Scene, mats: dict, raw: dict):
    """Gán vật liệu vàng đồng sáng ấm (`metallic ~ 0.78`, `roughness ~ 0.30`) cho toàn bộ hệ bánh răng `CW_g_*`."""
    mat_by_gid = {g["id"]: g.get("material", "brass") for g in raw.get("gears", [])}
    for gid, mkind in mat_by_gid.items():
        ob = scene.objects.get(f"CW_{gid}")
        if ob is None or ob.type != "MESH":
            continue
        target_mat = mats["gear_brass_bright"] if mkind == "brass" else mats["gear_steel_warm"]
        ob.data.materials.clear()
        ob.data.materials.append(target_mat)


def build(scene, root, mech, raw) -> dict[str, bpy.types.Object]:
    mats = materials()
    ctx = zp.Ctx(scene, mats)
    mon = zp.group(ctx, "CW_monument", root)

    # 1. Dựng kiến trúc 1:1 từ temple_of_zyberon_parts.py (giữ cả cây lá vàng & cây lá đỏ thẫm đúng concept cơ khí)
    zp.build_base_plinth(ctx, mon)
    zp.build_pentagon_wall_and_towers(ctx, mon)
    zp.build_outer_stair(ctx, mon)
    zp.build_colonnades(ctx, mon)
    zp.build_fire_shrines(ctx, mon)
    zp.build_terraces_and_stairs(ctx, mon)
    zp.build_mountain(ctx, mon)
    zp.build_sculpt_props(ctx, mon, tree_leaf_override=None)
    zp.build_legacy_temple(ctx, mon)
    reskin_legacy_temple(mats)

    # 2. Bỏ các mảnh che khuất bộ máy theo bảng Giữ / Bỏ / Thêm
    for name in DROP:
        _drop(name)

    # 3. Thêm thềm đá phiến ngoài tường, 9 giếng tròn viền đá sáng trên sân, hốc bánh răng tường T1/T2,
    #    gối trục đứng s_tr, 8 con lăn đỡ vành và rãnh vành trong núi + má thang phải
    cut_ring_channel(ctx)
    build_crown_rollers(ctx, mon)
    build_outer_slate_apron(ctx, mon)
    build_courtyard_gear_pit(ctx, mon, raw)
    build_terrace_gear_alcoves(ctx, mon, raw)
    build_tholos_movement_frame(ctx, mon, raw)

    # 4. Nâng sáng vàng đồng ấm (`metallic ~ 0.78`, `roughness ~ 0.30`) cho toàn bộ bánh răng `CW_g_*`
    _upgrade_gear_materials(scene, mats, raw)

    # 5. Gom nhóm các bộ phận chuyển động trả về cho assemble_mechanism_glb.py
    motion_by_part = {m["part"]: m for m in raw.get("motions", [])}
    parts: dict[str, bpy.types.Object] = {}

    piv_pend = _mm(motion_by_part["pendulum"]["pivot_mm"])
    parts["pendulum"] = build_pendulum(ctx, root, piv_pend)

    parts["seal_stone"] = _regroup(
        scene, "CW_seal_stone",
        [legacy_object("sculpted_sealing_stone_monolith")],
        root,
    )
    parts["tholos_ring"] = build_tholos_ring_carrier(ctx, root)

    for idx in range(9):
        part_name = f"brazier_platter_{idx}"
        parts[part_name] = build_brazier_platter(ctx, idx, root)

    return parts
