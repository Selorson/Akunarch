"""
Bộ phận riêng của Đền Thần Đạo Ngoại Ô Kyoto BẢN CƠ KHÍ (Wave 2 — E3 `singularity-kyoto-sanctuary`).
Động cơ chung `assemble_mechanism_glb.py` tự động nạp module này và gọi `build(scene, root, mech, raw)`.

Nguồn:
- Concept: `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e3_kyoto_shrine_clockwork_hero.jpg`
- Thiết kế: `E:\\Akunarch\\docs\\p_all\\wave2_design.md` (mục E3.4–E3.7)
- Dùng lại `monuments/singularity_kyoto_sanctuary_parts.py` (kích thước 1:1), mở 2 ô vách trước Bái điện (-Y) lộ 2 hoa thị đồng (`g_h1, g_h2`),
  bỏ lớp đất cắt + tường đá xếp để thay bằng hộp thép xám-đồng tán đinh lộ cụm 3 bánh trái (`g_l1..3`) + 3 ống đồng đỏ và cụm 4 bánh phải (`g_r1..4`),
  bỏ nước sông tự nhiên để thay bằng 3 lớp sóng đồng vàng dịch ngang `±0,4 m` theo nhịp con lắc,
  bỏ đồi rêu sau (`KY_rear_hill_grp`) để thay bằng bệ bậc thang cơ khí + cầu thang thứ 2 bên phải lên Tháp 5 tầng (Ruling E3.7),
  thuyền gỗ trống hoàn toàn (L2/L4) nhún `±0,2 m` theo nhịp con lắc.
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
for _p in (str(HERE), str(MONUMENTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import singularity_kyoto_sanctuary_parts as kp  # noqa: E402
import _aaa_monument_kit as kit  # noqa: E402

MM = 0.001

DROP = [
    "KY_earth_cutaway_grp",
    "KY_retaining_wall_grp",
    "KY_natural_river_grp",
    "KY_rear_hill_grp",
]


def materials() -> dict:
    """Bộ vật liệu PBR Bản Cơ Khí E3: thép tán đinh xám ấm bắt sáng, bánh răng đồng vàng rực, ống đồng đỏ ấm, sóng đồng vàng & lá phong đỏ."""
    ph = kit.build_polyhaven_gltf_material
    lantern_glow = kit.build_emissive_vein_material(
        "KY_cw_lantern_glow",
        core_rgb=(1.0, 0.80, 0.42),
        edge_rgb=(0.95, 0.62, 0.22),
        dark_rib_rgb=(0.20, 0.14, 0.07),
        strength=0.28,
        roughness=0.45,
        metallic=0.05,
    )
    dark_steel = ph(
        "KY_cw_dark_steel", "metal_plate_02",
        base_override_linear=(0.23, 0.21, 0.18), metallic=0.72,
        rough_scale=0.44, rough_bias=0.04, contrast=1.22, ao_strength=0.68, res=512,
    )
    steel_deck = ph(
        "KY_cw_steel_deck", "rusty_metal_04",
        base_override_linear=(0.28, 0.26, 0.22), metallic=0.68,
        rough_scale=0.46, rough_bias=0.04, contrast=1.20, ao_strength=0.68, res=512,
    )
    steel_bright = ph(
        "KY_cw_steel_bright", "metal_plate_02",
        base_override_linear=(0.42, 0.45, 0.50), metallic=0.72,
        rough_scale=0.36, rough_bias=0.04, contrast=1.15, ao_strength=0.60, res=512,
    )
    brass_gold = ph(
        "KY_cw_brass_gold", "rusty_metal_03",
        base_override_linear=(0.88, 0.66, 0.24), metallic=0.76,
        rough_scale=0.30, rough_bias=0.04, contrast=1.18, ao_strength=0.62, res=512,
    )
    bamboo_brass = ph(
        "KY_cw_bamboo_brass", "rusty_metal_03",
        base_override_linear=(0.80, 0.60, 0.22), metallic=0.66,
        rough_scale=0.40, rough_bias=0.05, contrast=1.15, ao_strength=0.60, res=512,
    )
    wave_brass = ph(
        "KY_cw_wave_brass", "metal_plate_02",
        base_override_linear=(0.86, 0.66, 0.26), metallic=0.76,
        rough_scale=0.28, rough_bias=0.04, contrast=1.14, ao_strength=0.62, res=512,
    )
    copper_pipe = ph(
        "KY_cw_copper_pipe", "rusty_metal_sheet",
        base_override_linear=(0.82, 0.40, 0.20), metallic=0.74,
        rough_scale=0.32, rough_bias=0.04, contrast=1.22, res=512,
    )
    aged_bronze = ph(
        "KY_cw_aged_bronze", "rusty_metal_04",
        base_override_linear=(0.40, 0.30, 0.17), metallic=0.70,
        rough_scale=0.44, rough_bias=0.04, contrast=1.25, res=512,
    )
    ruby = ph(
        "KY_cw_ruby", "metal_plate_02",
        base_override_linear=(0.55, 0.04, 0.07), metallic=0.2, rough_scale=0.24, res=512,
    )
    return {
        "soil_dark": dark_steel,
        "soil_mid": aged_bronze,
        "stone_wall": dark_steel,
        "granite": steel_deck,
        "gravel": steel_deck,
        "moss_grass": aged_bronze,
        "hill_rock": ph("KY_cw_rock", "rock_face_03", base_override_linear=(0.24, 0.24, 0.22), contrast=1.30, res=512),
        "hinoki_dark": ph("KY_cw_hinoki", "bark_brown_02", base_override_linear=(0.15, 0.10, 0.06), contrast=1.22, res=512),
        "cedar_warm": ph("KY_cw_cedar", "bark_brown_02", base_override_linear=(0.34, 0.21, 0.11), contrast=1.20, res=512),
        "bamboo_green": bamboo_brass,
        "bamboo_leaf": bamboo_brass,
        "bamboo_gold": bamboo_brass,
        "shoji_cream": ph("KY_cw_shoji", "marble_01", base_override_linear=(0.86, 0.79, 0.66), contrast=1.05, res=512),
        "tatami": ph("KY_cw_tatami", "large_sandstone_blocks_01", base_override_linear=(0.60, 0.52, 0.30), contrast=1.12, res=512),
        "roof_tile": ph("KY_cw_roof_tile", "castle_wall_slates", base_override_linear=(0.15, 0.17, 0.20), metallic=0.28, rough_scale=0.46, contrast=1.35, res=512),
        "vermilion": ph("KY_cw_vermilion", "rusty_metal_sheet", base_override_linear=(0.64, 0.12, 0.06), metallic=0.14, rough_scale=0.46, contrast=1.22, res=512),
        "gold": brass_gold,
        "bronze": aged_bronze,
        "maple_red": ph("KY_cw_maple_red", "mossy_rock", base_override_linear=(0.68, 0.11, 0.04), contrast=1.32, res=512),
        "water": wave_brass,
        "water_foam": wave_brass,
        "shimenawa": brass_gold,
        "white_paper": ph("KY_cw_paper", "marble_01", base_override_linear=(0.90, 0.88, 0.84), contrast=1.02, res=512),
        "lantern_glow": lantern_glow,
        "dark_steel": dark_steel,
        "steel_bright": steel_bright,
        "wave_brass": wave_brass,
        "copper_pipe": copper_pipe,
        "ruby": ruby,
    }


def _reskin_gears_and_shafts(scene, mats: dict):
    """Đổi toàn bộ bánh răng `CW_g_*` & trục `CW_s_*` từ metallic=1.0 mặc định sang đồng vàng sáng & thép phay sáng để không bị tối đen dưới mái/hốc."""
    for ob in scene.objects:
        if ob.type != "MESH" or ob.data is None:
            continue
        if ob.name.startswith("CW_g_"):
            ob.data.materials.clear()
            ob.data.materials.append(mats["gold"])
        elif ob.name.startswith("CW_s_"):
            ob.data.materials.clear()
            ob.data.materials.append(mats["steel_bright"])


def _drop(name: str):
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise KeyError(f"Không tìm thấy '{name}' để bỏ — kiểm tra lại singularity_kyoto_sanctuary_parts.py và DROP.")
    for ch in list(ob.children_recursive):
        bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(ob, do_unlink=True)


def _mm(v) -> Vector:
    return Vector(v) * MM


def build_rivets(ctx: kp.Ctx, name: str, points: list[tuple[float, float, float]], parent, r: float = 0.052):
    bm = bmesh.new()
    for p in points:
        res = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=4, radius=r)
        bmesh.ops.translate(bm, vec=Vector(p), verts=res["verts"])
    return kp._finish(ctx, bm, name, "gold", parent, uv_scale=2.0, smooth=True)


def build_steel_chassis_and_pipes(ctx: kp.Ctx, parent, raw: dict):
    """Hộp thép tán đinh 28×28 m thay tường đá xếp: lộ rõ 3 khoang bánh răng đồng vàng + 3 ống đồng đỏ chạy nổi mặt trước-trái."""
    g = kp.group(ctx, "CW_steel_box_grp", parent)
    # Đế hộp thép toàn khối ở đáy z = -2.0 -> -1.45 m
    kp.box(ctx, "CW_chassis_bottom_plate", (0.0, 0.0, -1.72), (kp.BASE_SIZE + 0.3, kp.BASE_SIZE + 0.3, 0.56), "dark_steel", g, bevel=0.03)
    kp.box(ctx, "CW_chassis_subfloor", (-2.8, 0.0, -1.15), (22.4, kp.BASE_SIZE - 0.3, 0.58), "bronze", g, bevel=0.02)

    # Tường hậu hộp máy trái (y = -12.45) tạo hốc sâu ấm màu đồng cổ tôn bật g_l1..g_l3, g_esc..g_t1 & con lắc
    kp.box(ctx, "CW_left_bay_backwall", (-9.8, -12.45, 2.2), (7.8, 0.32, 7.2), "bronze", g, bevel=0.02)
    # Cột khung thép mặt trái-trước (y = -13.78) + dầm viền đồng chừa hốc hở lớn từ x = -13.3 tới x = -6.8
    kp.box(ctx, "CW_left_frame_post_L", (-13.68, -13.78, 2.2), (0.54, 0.40, 7.6), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_left_frame_post_M", (-6.65, -13.78, 2.2), (0.54, 0.40, 7.6), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_left_frame_top", (-10.15, -13.78, 5.76), (7.6, 0.42, 0.44), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_left_frame_brass_trim", (-10.15, -13.98, 5.56), (7.5, 0.08, 0.12), "gold", g, bevel=0.01)
    # Thanh đồng giữ ổ trục ngang mảnh giữa hốc trái
    kp.box(ctx, "CW_left_bearing_bar", (-9.7, -13.66, 2.55), (6.4, 0.16, 0.24), "gold", g, bevel=0.012)

    # Mảng vách thép dưới cầu thang 14 bậc + 3 đường ống đồng đỏ chạy NỔI PHÍA TRƯỚC mặt vách (y = -14.08) kèm đai kẹp đồng!
    kp.box(ctx, "CW_stair_bulkhead", (-2.8, -13.74, 0.8), (8.2, 0.36, 4.4), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_lower_front_wall", (4.8, -13.78, 0.25), (7.4, 0.38, 3.5), "dark_steel", g, bevel=0.02)

    for pi, z_off in enumerate((0.0, -0.46, -0.92)):
        pipe_pts = [
            (-13.1, -14.08, 5.25 + z_off * 0.42),
            (-10.2, -14.08, 5.25 + z_off * 0.42),
            (-6.6, -14.08, 2.75 + z_off),
            (-4.2, -14.08, 1.15 + z_off * 0.72),
            (1.2, -14.08, 0.25 + z_off * 0.58),
            (6.2, -14.08, 0.25 + z_off * 0.58),
        ]
        kit.add_curved_vein_polyline(ctx.scene, f"CW_copper_pipe_{pi}", pipe_pts, 0.15, 0.15, ctx.mats["copper_pipe"], g, sides=12)

    for ci, (cx_p, cz_p, ch_p) in enumerate(((-11.6, 4.86, 1.15), (-6.6, 2.28, 1.25), (-1.4, 0.72, 1.10), (3.8, -0.02, 0.95))):
        kp.box(ctx, f"CW_pipe_clamp_{ci}", (cx_p, -14.02, cz_p), (0.18, 0.34, ch_p), "gold", g, bevel=0.01)

    # Tường ngăn sau Torii (y = -5.3, x = 0.8..8.2) & Hốc máy phải sau sông (x = 7.3..8.1, y = -2.1..6.8) lộ trọn 4 bánh đồng g_r1..4
    kp.box(ctx, "CW_torii_back_wall", (4.5, -5.32, 4.0), (7.4, 0.38, 4.0), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_right_bay_backwall", (7.32, 2.3, 3.6), (0.30, 9.6, 4.8), "bronze", g, bevel=0.02)
    kp.box(ctx, "CW_right_bay_top_beam", (8.05, 4.2, 5.76), (0.44, 19.2, 0.44), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_right_bay_brass_trim", (8.26, 2.4, 5.56), (0.08, 9.2, 0.12), "gold", g, bevel=0.01)
    kp.box(ctx, "CW_right_bay_end_wall", (8.05, 10.4, 3.2), (0.44, 6.8, 5.2), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_right_bay_front_post", (8.05, -2.1, 3.6), (0.44, 0.48, 4.6), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_right_bay_bearing_bar", (8.16, 2.3, 3.60), (0.14, 7.2, 0.22), "gold", g, bevel=0.012)

    # Vách thép bọc hai mặt lưng (-X và +Y) & Mép ngoài kênh sông (+X)
    kp.box(ctx, "CW_back_wall_neg_x", (-13.82, 0.4, 2.2), (0.38, 27.2, 7.6), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_back_wall_pos_y", (-2.8, 13.82, 2.2), (22.2, 0.38, 7.6), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_river_outer_steel_wall", (13.82, 0.0, 0.05), (0.42, kp.BASE_SIZE + 0.1, 3.1), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_river_front_steel_wall", (11.1, -13.82, 0.05), (5.8, 0.42, 3.1), "dark_steel", g, bevel=0.02)
    kp.box(ctx, "CW_river_back_steel_wall", (11.1, 13.82, 0.05), (5.8, 0.42, 3.1), "dark_steel", g, bevel=0.02)

    # Màn hậu sáng ngà + Thanh giá ổ trục đồng cho 2 đại bánh hoa thị mặt tiền Bái điện (g_h1, g_h2 hướng thẳng ra -Y!)
    kp.box(ctx, "CW_haiden_warm_backdrop", (-4.0, -0.82, 8.55), (6.0, 0.12, 3.0), "shoji_cream", g, bevel=0.01)
    for idx, sid in enumerate(("s_h1", "s_h2")):
        sh = next(x for x in raw["shafts"] if x["id"] == sid)
        p = _mm(sh["origin"])
        kp.box(ctx, f"CW_haiden_gear_cross_{idx}", (p.x, p.y - 0.06, p.z), (2.55, 0.10, 0.16), "gold", g, bevel=0.01)

    # Chân kính hồng ngọc tại các đầu trục lộ diện (gồm cả 2 trục g_h1, g_h2 mặt tiền Bái điện)
    for sid in ("s_l1", "s_l2", "s_l3", "s_h1", "s_h2", "s_r1", "s_r2", "s_r3", "s_r4"):
        sh = next(x for x in raw["shafts"] if x["id"] == sid)
        p = _mm(sh["origin"])
        ax = sh["axis"]
        if ax == [0, 1, 0]:
            y_jewel = p.y - 0.14 if sid in ("s_h1", "s_h2") else p.y - 0.28
            kp.lathe(ctx, f"CW_jewel_{sid}", [(0.0, -0.07), (0.09, -0.05), (0.09, 0.05), (0.0, 0.07)],
                     "ruby", g, segments=14, location=(p.x, y_jewel, p.z), rotation=(math.pi / 2.0, 0.0, 0.0))
        else:
            kp.lathe(ctx, f"CW_jewel_{sid}", [(0.0, -0.07), (0.09, -0.05), (0.09, 0.05), (0.0, 0.07)],
                     "ruby", g, segments=14, location=(p.x + 0.22, p.y, p.z), rotation=(0.0, math.pi / 2.0, 0.0))

    # Hàng đinh tán vàng dọc viền hộp thép
    rivet_pts: list[tuple[float, float, float]] = []
    for k in range(26):
        u = -13.4 + k * (26.8 / 25.0)
        rivet_pts.append((u, -14.02, -1.65))
        rivet_pts.append((14.05, u, -1.65))
        rivet_pts.append((14.05, u, 1.35))
    for k in range(12):
        rivet_pts.append((-13.5 + k * 0.62, -14.02, 5.76))
    for k in range(14):
        rivet_pts.append((8.28, -2.0 + k * 0.90, 5.76))
    build_rivets(ctx, "CW_chassis_rivets", rivet_pts, g, r=0.054)
    return g


def build_pagoda_stepped_podium(ctx: kp.Ctx, parent):
    """Bệ bậc thang thép-đồng thay đồi rêu sau + Cầu thang thứ 2 bên phải lên Tháp 5 tầng (Ruling E3.7)."""
    g = kp.group(ctx, "CW_pagoda_podium_grp", parent)
    px, py, _ = kp.PAGODA_POS
    tiers = [
        (8.6, 7.6, 6.0, 7.35),
        (7.2, 6.6, 7.35, 8.70),
        (5.8, 5.6, 8.70, kp.Z_PAGODA_TERRACE),
    ]
    for i, (tw, td, z0, z1) in enumerate(tiers):
        kp.box(ctx, f"CW_pagoda_tier_{i}", (px, py, (z0 + z1) / 2.0), (tw, td, z1 - z0), "dark_steel", g, bevel=0.025)
        kp.box(ctx, f"CW_pagoda_tier_trim_{i}", (px, py, z1 - 0.05), (tw + 0.16, td + 0.16, 0.10), "gold", g, bevel=0.012)

    # Cầu thang trái lên bệ tháp (hướng từ sân sau Bái điện lên)
    bm_st1 = bmesh.new()
    for si in range(10):
        sy = 5.8 + si * 0.30
        zb = 6.0 + (si + 1) * 0.40
        res = bmesh.ops.create_cube(bm_st1, size=1.0)
        bmesh.ops.scale(bm_st1, vec=(2.1, 0.34, zb - 6.0), verts=res["verts"])
        bmesh.ops.translate(bm_st1, vec=(-0.6, sy, (6.0 + zb) / 2.0), verts=res["verts"])
    kp._finish(ctx, bm_st1, "CW_pagoda_stair_left", "granite", g, uv_scale=0.38)

    # Cầu thang thứ 2 bên phải lên bệ tháp (giữa Lầu chuông và Cây phong đỏ, đúng concept cơ khí!)
    bm_st2 = bmesh.new()
    for si in range(12):
        sx = 3.2 - si * 0.26
        zb = 6.0 + (si + 1) * (4.0 / 12.0)
        res = bmesh.ops.create_cube(bm_st2, size=1.0)
        bmesh.ops.scale(bm_st2, vec=(0.30, 2.2, zb - 6.0), verts=res["verts"])
        bmesh.ops.translate(bm_st2, vec=(sx, 9.6, (6.0 + zb) / 2.0), verts=res["verts"])
    kp._finish(ctx, bm_st2, "CW_pagoda_stair_right", "granite", g, uv_scale=0.38)
    kp.box(ctx, "CW_pagoda_stair_right_cheek_F", (1.8, 8.45, 8.1), (3.6, 0.18, 0.55),
           "gold", g, rot=(0.0, -0.78, 0.0), bevel=0.012)
    kp.box(ctx, "CW_pagoda_stair_right_cheek_B", (1.8, 10.75, 8.1), (3.6, 0.18, 0.55),
           "gold", g, rot=(0.0, -0.78, 0.0), bevel=0.012)
    return g


def build_brass_wave_layer(ctx: kp.Ctx, idx: int, parent) -> bpy.types.Object:
    """Một dải sóng đồng vàng đánh bóng chạy dọc lòng sông (3 lớp dịch ngang xen kẽ ±0,4 m theo nhịp con lắc)."""
    x_centers = (9.15, 10.85, 12.55)
    xc = x_centers[idx]
    w_strip = 1.62
    y0, y1 = -13.05, 13.05
    n_y = 64
    bm = bmesh.new()
    phase = idx * 2.1
    top_l, top_r, bot_l, bot_r = [], [], [], []
    for iy in range(n_y + 1):
        u = iy / n_y
        py = y0 + u * (y1 - y0)
        wave = 0.22 * math.sin(u * math.pi * 10.0 + phase) + 0.08 * math.cos(u * math.pi * 6.0 - phase)
        pz = 1.32 + wave
        top_l.append(bm.verts.new((xc - w_strip / 2.0, py, pz)))
        top_r.append(bm.verts.new((xc + w_strip / 2.0, py, pz + 0.05 * math.sin(u * math.pi * 8.0))))
        bot_l.append(bm.verts.new((xc - w_strip / 2.0, py, 0.35)))
        bot_r.append(bm.verts.new((xc + w_strip / 2.0, py, 0.35)))
    for iy in range(n_y):
        bm.faces.new([top_l[iy], top_r[iy], top_r[iy + 1], top_l[iy + 1]])
        bm.faces.new([bot_r[iy], bot_l[iy], bot_l[iy + 1], bot_r[iy + 1]])
        bm.faces.new([bot_l[iy], top_l[iy], top_l[iy + 1], bot_l[iy + 1]])
        bm.faces.new([top_r[iy], bot_r[iy], bot_r[iy + 1], top_r[iy + 1]])
    bm.faces.new([bot_l[0], bot_r[0], top_r[0], top_l[0]])
    bm.faces.new([top_l[-1], top_r[-1], bot_r[-1], bot_l[-1]])
    return kp._finish(ctx, bm, f"CW_wave_layer_{idx}", "wave_brass", parent, uv_scale=0.28, smooth=True)


def build_pendulum(ctx: kp.Ctx, parent, pivot: Vector) -> bpy.types.Object:
    """Con lắc neo 2,4 m treo trong khoang máy trái, ăn khớp bánh thoát `g_esc`."""
    g = kp.group(ctx, "CW_pendulum", parent)
    length = 2.4
    kp.box(ctx, "CW_pendulum_rod", (pivot.x, pivot.y, pivot.z - length / 2.0), (0.06, 0.06, length),
           "steel_bright", g, bevel=0.008)
    kp.lathe(ctx, "CW_pendulum_bob",
             [(0.0, -0.11), (0.28, -0.09), (0.40, 0.0), (0.28, 0.09), (0.0, 0.11)],
             "gold", g, segments=24, location=(pivot.x, pivot.y, pivot.z - length),
             rotation=(math.pi / 2.0, 0.0, 0.0))
    kp.lathe(ctx, "CW_pendulum_hub",
             [(0.0, -0.08), (0.12, -0.08), (0.12, 0.08), (0.0, 0.08)],
             "gold", g, segments=18, location=tuple(pivot),
             rotation=(math.pi / 2.0, 0.0, 0.0))
    for sgn in (-1, 1):
        tag = "R" if sgn > 0 else "L"
        arm = kp.box(ctx, f"CW_anchor_arm_{tag}", (0.0, 0.0, 0.0), (0.40, 0.05, 0.07), "steel_bright", g, bevel=0.008)
        arm.location = (pivot.x + sgn * 0.18, pivot.y, pivot.z - 0.14)
        arm.rotation_euler = (0.0, sgn * math.radians(30.0), 0.0)
        pal = kp.box(ctx, f"CW_anchor_pallet_{tag}", (0.0, 0.0, 0.0), (0.06, 0.06, 0.14), "ruby", g, bevel=0.008)
        pal.location = (pivot.x + sgn * 0.34, pivot.y, pivot.z - 0.28)
    return g


def build(scene, root, mech, raw) -> dict[str, bpy.types.Object]:
    ctx = kp.Ctx(scene, materials())
    _reskin_gears_and_shafts(scene, ctx.mats)
    mon = kp.group(ctx, "CW_monument", root)

    # 1. Dựng kiến trúc 1:1 từ singularity_kyoto_sanctuary_parts.py (mở 2 ô trước Bái điện + tre đồng)
    kp.build_base_and_terraces(ctx, mon)
    kp.build_river_bridge_and_boat(ctx, mon)
    kp.build_torii(ctx, mon)
    kp.build_haiden_chozuya_belfry(ctx, mon, clockwork_front_open=True)
    kp.build_hill_pagoda_and_flora(ctx, mon, bamboo_metallic=True)

    # 2. Bỏ đất cắt, tường đá xếp, nước sông tự nhiên và đồi rêu sau theo bảng Giữ / Bỏ / Thêm (E3.4)
    for name in DROP:
        _drop(name)

    # 3. Dựng hộp thép tán đinh + ống đồng đỏ chạy nổi + bệ bậc thang tháp 5 tầng
    build_steel_chassis_and_pipes(ctx, mon, raw)
    build_pagoda_stepped_podium(ctx, mon)

    # 4. Gắn bệ đỡ cam lệch tâm dưới đáy thuyền gỗ trống và đưa thuyền về dưới `root` để nhún theo con lắc
    boat_ob = bpy.data.objects["KY_wooden_boat"]
    bpy.context.view_layer.update()
    mw_boat = boat_ob.matrix_world.copy()
    boat_ob.parent = root
    boat_ob.matrix_world = mw_boat
    bx, by_b, bz = kp.BOAT_POS
    kp.box(ctx, "CW_boat_eccentric_cradle", (bx - 0.9, by_b, bz - 0.18), (2.2, 0.26, 0.16), "gold", boat_ob, bevel=0.01)

    # 5. Dựng con lắc & 3 lớp sóng đồng vàng dịch ngang xen kẽ
    motion_by_part = {m["part"]: m for m in raw.get("motions", [])}
    piv_pend = _mm(motion_by_part["pendulum"]["pivot_mm"])

    parts: dict[str, bpy.types.Object] = {
        "pendulum": build_pendulum(ctx, root, piv_pend),
        "wave_layer_0": build_brass_wave_layer(ctx, 0, root),
        "wave_layer_1": build_brass_wave_layer(ctx, 1, root),
        "wave_layer_2": build_brass_wave_layer(ctx, 2, root),
        "wooden_boat": boat_ob,
    }
    return parts
