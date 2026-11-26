"""
Bộ phận riêng của Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới (A4 `crescent-ward-altar`) BẢN CƠ KHÍ v3 —
động cơ chung `assemble_mechanism_glb.py` tự gọi `build(scene, root, mech, raw)`.

Đối chiếu 1:1 với `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_a4_crescent_moon_sea_clockwork_hero.jpg`
và phản hồi CMP v2 chốt v3 (#53):
  - Hạ chiều cao vách lưỡi liềm cơ khí (`z_peak = 9.6 m` cánh chính −134°..+52°, `z_peak = 7.2 m` cánh phải −36°..+42°) để Bia Nguyệt Thần
    trung tâm (`z ≈ 17.35 m`) là đỉnh cao nhất toàn cảnh; bỏ hoàn toàn các hộp gân chữ nhật dựng đứng (`_rib_`) và vách đá thô,
    chỉ giữ 18 đốt giáp thép xám-đồng vát cạnh uốn cong mượt liên tục dọc hai cánh lưỡi liềm.
  - Sửa vật liệu kính nước ngọc (`CW_jade_water_glass`) trong suốt thật sự trong cả Cycles & glTF (`Principled BSDF` nối thẳng ra `Material Output`,
    `alpha = 0.22`, `Transmission Weight = 0.85`, `surface_render_method = "BLENDED"`), nâng 6 bánh răng nan hoa đồng sáng `CW_g_uw1..6` (56T, Ø 2,9 m)
    lên `z = -0.28 m` tại cung vịnh mở `r = 17.5 m` (ngoài Vòng 1) để nhìn xuyên thấy trọn 100% 6 bánh răng.
  - Mở cao hành lang 16 ô cột đồng vàng quanh đế (`z = -3.00 .. -0.16 m`) và lộ rõ 6 cặp bánh răng chu vi đồng vàng sáng (`CW_g_h1..6_in/out`)
    tại tâm 6 ô cột mặt tiền (`r = 19.84 .. 20.56 m`, `z = -1.55 m`).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import crescent_ward_altar_parts as cwa  # noqa: E402

MM = 0.001
CW_Z_BOT = -3.00

DROP = [
    "CWA_seabed",
    "CWA_sand_shoal_front",
    "CWA_seabed_rim",
    "CWA_water_cutaway",
    "CWA_water_surface",
    "CWA_crescent_cliff_main",
    "CWA_crescent_cliff_right",
    "CWA_cliff_crags_grp",
    "CWA_cliff_rock_blocks",
    "CWA_vortex_water",
    "CWA_boat_canopy",
] + [f"CWA_reef_rock_{i}" for i in range(6)]


def materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    gunmetal_steel = ph(
        "CWA_cw_gunmetal_steel",
        "metal_plate_02",
        base_override_linear=(0.28, 0.30, 0.35),
        metallic=0.76,
        rough_scale=0.44,
        rough_bias=0.04,
        contrast=1.30,
        ao_strength=0.52,
    )
    armor_slate = ph(
        "CWA_cw_armor_slate",
        "metal_plate_02",
        base_override_linear=(0.36, 0.39, 0.43),
        metallic=0.76,
        rough_scale=0.40,
        rough_bias=0.03,
        contrast=1.25,
        ao_strength=0.48,
    )
    bronze_warm = ph(
        "CWA_cw_bronze_plate",
        "metal_plate_02",
        base_override_linear=(0.52, 0.38, 0.18),
        metallic=0.76,
        rough_scale=0.43,
        rough_bias=0.03,
        contrast=1.30,
        ao_strength=0.52,
    )
    gold_brass = ph(
        "CWA_cw_brass_trim",
        "metal_plate_02",
        base_override_linear=(0.80, 0.58, 0.22),
        metallic=0.76,
        rough_scale=0.36,
        rough_bias=0.03,
        contrast=1.22,
        ao_strength=0.48,
    )
    iris_copper = ph(
        "CWA_cw_iris_copper",
        "rusty_metal_03",
        base_override_linear=(0.68, 0.45, 0.16),
        metallic=0.76,
        rough_scale=0.38,
        contrast=1.22,
    )
    jade_bronze = ph(
        "CWA_cw_jade_bronze",
        "green_metal_rust",
        base_override_linear=(0.18, 0.36, 0.30),
        metallic=0.72,
        rough_scale=0.48,
        contrast=1.30,
    )
    iron_dark = ph(
        "CWA_cw_iron",
        "metal_plate_02",
        base_override_linear=(0.14, 0.16, 0.19),
        metallic=0.74,
        rough_scale=0.54,
    )
    # Kính nước ngọc trong suốt thật sự: 1 Principled BSDF nối thẳng ra Material Output (alpha = 0.22, transmission = 0.85)
    water_glass = cwa._build_clear_turquoise_water_mat(
        "CWA_cw_water_glass",
        deep_rgb=(0.06, 0.44, 0.46),
        shallow_rgb=(0.22, 0.80, 0.74),
        alpha=0.22,
        emit_strength=0.14,
    )
    silver_cascade = kit.build_rippled_water_material(
        "CWA_cw_silver_cascade",
        deep_rgb=(0.34, 0.66, 0.66),
        shallow_rgb=(0.68, 0.90, 0.88),
        caustic_rgb=(0.88, 0.99, 0.97),
        roughness=0.20,
        emit_strength=0.32,
    )
    rune_bronze = kit.build_masked_rune_stone_material(
        "CWA_cw_rune_bronze",
        "metal_plate_02",
        stone_linear_rgb=(0.28, 0.22, 0.12),
        rune_core_rgb=(0.14, 0.96, 0.74),
        rune_edge_rgb=(0.52, 1.0, 0.88),
        emit_strength=0.46,
        metallic=0.72,
    )
    rune_glow = kit.build_emissive_vein_material(
        "CWA_cw_rune_glow",
        core_rgb=(0.14, 0.96, 0.74),
        edge_rgb=(0.52, 1.0, 0.88),
        dark_rib_rgb=(0.18, 0.13, 0.07),
        strength=0.46,
        roughness=0.22,
        metallic=0.68,
    )
    pine_gold = ph(
        "CWA_cw_pine_gold",
        "rusty_metal_03",
        base_override_linear=(0.76, 0.55, 0.19),
        metallic=0.76,
        rough_scale=0.38,
        contrast=1.25,
    )
    ruby = ph(
        "CWA_cw_ruby",
        "metal_plate_02",
        base_override_linear=(0.55, 0.04, 0.08),
        metallic=0.25,
        rough_scale=0.24,
    )
    return {
        "basalt": gunmetal_steel,
        "armor_slate": armor_slate,
        "moss_rock": bronze_warm,
        "moss_wall": bronze_warm,
        "stone_trim": gold_brass,
        "iris_copper": iris_copper,
        "cobble": bronze_warm,
        "sand": iron_dark,
        "water": water_glass,
        "vortex_water": water_glass,
        "foam": silver_cascade,
        "rune_stone": rune_bronze,
        "rune_glow": rune_glow,
        "jade_bronze": jade_bronze,
        "wood_dark": bronze_warm,
        "wood_canopy": gold_brass,
        "bark": bronze_warm,
        "pine": pine_gold,
        "iron": iron_dark,
        "ruby": ruby,
    }


def _drop(name: str):
    ob = bpy.data.objects.get(name)
    if ob is None:
        return
    for ch in list(ob.children_recursive):
        if ch.name in bpy.data.objects:
            bpy.data.objects.remove(ch, do_unlink=True)
    if ob.name in bpy.data.objects:
        bpy.data.objects.remove(ob, do_unlink=True)


def _mm(v) -> Vector:
    return Vector(v) * MM


def build_rivets(ctx: cwa.Ctx, name: str, points: list[tuple[float, float, float]], parent, r: float = 0.055):
    bm = bmesh.new()
    for p in points:
        res = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=4, radius=r)
        bmesh.ops.translate(bm, vec=Vector(p), verts=res["verts"])
    return cwa._finish(ctx, bm, name, "stone_trim", parent, uv_scale=1.8, smooth=True)


def build_base_colonnade(ctx: cwa.Ctx, parent) -> bpy.types.Object:
    """Hành lang 16 ô cột đồng mở cao (`z = -3.00 .. -0.16 m`) + mặt kính ngọc trong suốt lộ trọn 6 bánh nan CW_g_uw1..6."""
    g = cwa.group(ctx, "CW_base_colonnade", parent)
    # Vành đế dưới cùng ở z = -3.00..-2.62 m để mở cao 16 ô cửa hành lang nhìn rõ 6 cặp bánh răng chu vi CW_g_h1..6
    cwa.prism(ctx, "CW_base_bottom_ring", 64, cwa.DISC_R + 0.30, CW_Z_BOT, CW_Z_BOT + 0.38,
              "moss_wall", g, r_in=9.6, bevel=0.03)
    cwa.prism(ctx, "CW_base_bottom_brass_lip", 64, cwa.DISC_R + 0.44, CW_Z_BOT, CW_Z_BOT + 0.20,
              "stone_trim", g, r_in=cwa.DISC_R - 0.35, bevel=0.02)
    cwa.prism(ctx, "CW_base_top_cornice", 64, cwa.DISC_R + 0.32, -0.18, 0.06,
              "stone_trim", g, r_in=19.80, bevel=0.025)

    # Sàn khoang đáy ngọc đồng tối ở z = -1.18..-1.04 m (r = 3.2..19.25 m) làm nền tôn sáng 6 bánh nan CW_g_uw1..6 (z = -0.28 m)
    cwa.prism(ctx, "CW_underwater_chamber_floor", 64, 19.25, -1.18, -1.04, "jade_bronze", g, r_in=3.20, bevel=0.02)
    cwa.prism(ctx, "CW_colonnade_inner_drum", 64, 19.25, CW_Z_BOT + 0.36, -1.04, "iron", g, r_in=18.85, bevel=0.02)

    # Mặt kính ngọc bích trong suốt thật sự (alpha = 0.22) ở z = -0.04..+0.01 m
    cwa.prism(ctx, "CW_jade_water_glass", 64, 19.92, -0.04, 0.01, "water", g, r_in=cwa.OCT_RI, bevel=0.004, uv=0.14)

    # 16 trụ đồng vàng sáng cao thoáng (z = -2.62..-0.18 m) quanh chu vi đế (r = 21.18 m)
    n_col = 16
    r_col = 21.18
    rivet_pts = []
    for k in range(n_col):
        a = 2.0 * math.pi * k / n_col
        cx, cy = r_col * math.cos(a), r_col * math.sin(a)
        cwa.prism(ctx, f"CW_base_col_plinth_{k}", 16, 0.76, CW_Z_BOT + 0.36, CW_Z_BOT + 0.72,
                  "stone_trim", g, rot=a, bevel=0.02).location = (cx, cy, 0.0)
        col = cwa.prism(ctx, f"CW_base_col_{k}", 12, 0.45, CW_Z_BOT + 0.70, -0.18,
                        "stone_trim", g, rot=a, bevel=0.015)
        col.location = (cx, cy, 0.0)
        cwa.box(ctx, f"CW_base_col_cap_{k}", (cx, cy, -0.22), (1.10, 1.10, 0.22),
                "stone_trim", g, rot=(0.0, 0.0, a))
        for iz in (-2.15, -1.45, -0.75):
            rivet_pts.append(((r_col + 0.48) * math.cos(a), (r_col + 0.48) * math.sin(a), iz))

    # 6 vành bezel đồng vàng sáng ôm quanh đúng toạ độ mới của 6 bánh răng nan hoa dưới mặt kính (s_uw1..6 ở r ≈ 17.5 m, z = -0.28 m)
    uw_coords = [
        (-10.774, -13.790),
        (-3.074, -17.431),
        (4.234, -16.980),
        (10.286, -14.158),
        (14.508, -9.786),
        (16.918, -4.851),
    ]
    for ui, (ux, uy) in enumerate(uw_coords):
        ring_b = cwa.prism(ctx, f"CW_uw_bezel_{ui}", 32, 1.66, -0.38, -0.22, "stone_trim", g, r_in=1.48, bevel=0.015)
        ring_b.location = (ux, uy, 0.0)

    build_rivets(ctx, "CW_base_rivets", rivet_pts, g, r=0.055)
    return g


def _armor_section(
    u: float,
    a0: float,
    a1: float,
    r_mid: float,
    half_w_max: float,
    z_peak: float,
    tip_overhang_r: float,
    tip_z: float,
    scale_w: float = 1.0,
    z_pad: float = 0.0,
) -> tuple[float, list[tuple[float, float]]]:
    """Tính góc & tiết diện 6 cạnh vát sắc theo đường cong trăng lưỡi liềm uốn mượt (không dựng hộp chữ nhật)."""
    ang = a0 + (a1 - a0) * u
    env = math.sin(u * math.pi) ** 0.58
    hw = max(0.08, half_w_max * scale_w * env * (1.0 - 0.52 * (u ** 1.8)))
    rc = r_mid - (r_mid - tip_overhang_r) * (u ** 2.1)
    z_bot = -0.12 if u < 0.64 else -0.12 + (tip_z - 0.32 + 0.12) * (((u - 0.64) / 0.36) ** 1.35)
    peak_curve = math.sin(min(1.0, u * 1.12) * math.pi * 0.86) ** 0.65
    z_top = 2.1 + (z_peak - 2.1) * peak_curve
    if u > 0.64:
        t_tip = (u - 0.64) / 0.36
        z_top = z_top * (1.0 - t_tip) + (tip_z + 0.24 * (1.0 - t_tip)) * t_tip
    z_top = max(z_bot + 0.20, z_top) + z_pad
    z_bot = z_bot - 0.5 * z_pad
    pts_sec = [
        (rc - hw * 1.02, z_bot),
        (rc - hw * 0.88, z_bot + 0.52 * (z_top - z_bot)),
        (rc - hw * 0.40, z_top),
        (rc + hw * 0.40, z_top),
        (rc + hw * 0.90, z_bot + 0.50 * (z_top - z_bot)),
        (rc + hw * 1.04, z_bot),
    ]
    return ang, pts_sec


def _build_lofted_ring_segment(
    ctx: cwa.Ctx,
    name: str,
    slices: list[tuple[float, list[tuple[float, float]]]],
    mat_name: str,
    parent,
) -> bpy.types.Object:
    bm = bmesh.new()
    sub_rings = []
    for ang, pts_sec in slices:
        sub_rings.append([bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), zz)) for rr, zz in pts_sec])
    for iu in range(len(sub_rings) - 1):
        for iv in range(6):
            ivn = (iv + 1) % 6
            bm.faces.new([sub_rings[iu][iv], sub_rings[iu + 1][iv], sub_rings[iu + 1][ivn], sub_rings[iu][ivn]])
    bm.faces.new(list(reversed(sub_rings[0])))
    bm.faces.new(sub_rings[-1])
    return cwa._finish(ctx, bm, name, mat_name, parent, uv_scale=0.28, smooth=False)


def _build_segmented_armor_arm(
    ctx: cwa.Ctx,
    parent,
    prefix: str,
    ang_start_deg: float,
    ang_end_deg: float,
    n_segs: int,
    r_mid: float,
    half_w_max: float,
    z_peak: float,
    tip_overhang_r: float,
    tip_z: float,
    rivet_pts: list[tuple[float, float, float]],
) -> None:
    """Dựng các đốt giáp thép-đồng vát cạnh ôm cong mượt theo thân lưỡi liềm, kèm viền đồng ôm sát tiết diện (0 hộp chữ nhật đứng)."""
    a0, a1 = math.radians(ang_start_deg), math.radians(ang_end_deg)
    for s_i in range(n_segs):
        u0 = (s_i + 0.03) / n_segs
        u1 = (s_i + 0.95) / n_segs
        us = [u0 + (u1 - u0) * (k / 3.0) for k in range(4)]
        slices = [
            _armor_section(u, a0, a1, r_mid, half_w_max, z_peak, tip_overhang_r, tip_z)
            for u in us
        ]
        mat_name = "armor_slate" if s_i % 2 == 0 else ("moss_wall" if s_i % 3 == 1 else "basalt")
        _build_lofted_ring_segment(ctx, f"{prefix}_seg_{s_i}", slices, mat_name, parent)

        # Đai viền đồng mảnh ôm đúng biên dạng vát của từng đốt giáp (không dùng hộp chữ nhật dựng đứng)
        if 0 < s_i < n_segs:
            ub0 = max(0.01, (s_i - 0.015) / n_segs)
            ub1 = min(0.99, (s_i + 0.015) / n_segs)
            band_slices = [
                _armor_section(ub0, a0, a1, r_mid, half_w_max, z_peak, tip_overhang_r, tip_z, scale_w=1.04, z_pad=0.06),
                _armor_section(ub1, a0, a1, r_mid, half_w_max, z_peak, tip_overhang_r, tip_z, scale_w=1.04, z_pad=0.06),
            ]
            _build_lofted_ring_segment(ctx, f"{prefix}_seam_{s_i}", band_slices, "stone_trim", parent)
            ang_m, sec_m = band_slices[0]
            for pt_idx in (1, 2, 3, 4):
                rr_p, zz_p = sec_m[pt_idx]
                rivet_pts.append((rr_p * math.cos(ang_m), rr_p * math.sin(ang_m), zz_p))


def build_cliff_armor_plates(ctx: cwa.Ctx, parent) -> bpy.types.Object:
    """18 đốt giáp thép-đồng vát cạnh ôm tròn liên tục dọc hai cánh lưỡi liềm thấp vừa phải, tôn Bia Nguyệt Thần cao nhất."""
    g = cwa.group(ctx, "CW_cliff_armor", parent)
    rivet_pts: list[tuple[float, float, float]] = []
    # Cánh chính trái -> hậu -> mũi sừng trăng sau bia đá (−134° -> −308° tức +52°): 12 đốt giáp mượt, z_peak = 9.6 m -> tip 6.4 m
    _build_segmented_armor_arm(
        ctx, g, "CW_cliff_main", -134.0, -308.0, n_segs=12,
        r_mid=20.0, half_w_max=2.45, z_peak=9.6, tip_overhang_r=17.4, tip_z=6.4, rivet_pts=rivet_pts,
    )
    # Cánh phải (−36° -> +42°): 6 đốt giáp mượt liên tục dọc vành phải, z_peak = 7.2 m -> tip 4.6 m
    _build_segmented_armor_arm(
        ctx, g, "CW_cliff_right", -36.0, 42.0, n_segs=6,
        r_mid=20.1, half_w_max=2.05, z_peak=7.2, tip_overhang_r=18.4, tip_z=4.6, rivet_pts=rivet_pts,
    )
    build_rivets(ctx, "CW_cliff_rivets", rivet_pts, g, r=0.06)
    return g


def build_boat_pavilion(ctx: cwa.Ctx) -> bpy.types.Object:
    """Thay mui gỗ bằng 4 cột đồng thau + mái đình đồng vàng sáng 2 tầng vểnh góc trên thuyền (`CW_boat_pavilion`)."""
    boat = bpy.data.objects["CWA_boat"]
    g = cwa.group(ctx, "CW_boat_pavilion", boat)
    for sx, sy in ((-1.15, -0.68), (-1.15, 0.68), (1.15, -0.68), (1.15, 0.68)):
        col = cwa.prism(ctx, f"CW_boat_post_{sx > 0}_{sy > 0}", 8, 0.07, 0.18, 1.24, "stone_trim", g, bevel=0.008)
        col.location = (sx, sy, 0.0)

    bm = bmesh.new()
    for lx, ly, z0, z1 in ((1.75, 1.16, 1.16, 1.56), (1.22, 0.84, 1.50, 1.96)):
        b0 = [
            bm.verts.new((-lx, -ly, z0)),
            bm.verts.new((lx, -ly, z0)),
            bm.verts.new((lx, ly, z0)),
            bm.verts.new((-lx, ly, z0)),
        ]
        b1 = [
            bm.verts.new((-lx * 0.52, -ly * 0.24, z1)),
            bm.verts.new((lx * 0.52, -ly * 0.24, z1)),
            bm.verts.new((lx * 0.52, ly * 0.24, z1)),
            bm.verts.new((-lx * 0.52, ly * 0.24, z1)),
        ]
        bm.faces.new(list(reversed(b0)))
        bm.faces.new(b1)
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([b0[k], b0[kn], b1[kn], b1[k]])
    cwa.prism(ctx, "CW_boat_finial", 10, 0.14, 1.94, 2.28, "stone_trim", g, r_top=0.02, bevel=0.01)
    return cwa._finish(ctx, bm, "CW_boat_pavilion_roof", "stone_trim", g, uv_scale=0.5, smooth=True)


def build_vortex_disc(ctx: cwa.Ctx, parent) -> bpy.types.Object:
    """Đĩa xoắn ốc 16 lá đồng vàng sáng như mống mắt (`CW_vortex_disc`, cao độ cố định z = 3.45 m, quay tại chỗ theo Luật L3)."""
    g = cwa.group(ctx, "CW_vortex_disc", parent)
    z_disc = 3.45
    cwa.prism(ctx, "CW_vortex_outer_rim", 32, 3.36, z_disc - 0.12, z_disc + 0.12,
              "stone_trim", g, r_in=2.96, bevel=0.02)
    cwa.prism(ctx, "CW_vortex_center_hub", 24, 0.76, z_disc - 0.24, z_disc + 0.18,
              "iris_copper", g, r_in=0.22, bevel=0.02)
    cwa.prism(ctx, "CW_vortex_rune_ring", 32, 2.95, z_disc + 0.06, z_disc + 0.11,
              "rune_glow", g, r_in=2.70, bevel=0.01)

    n_blades = 16
    for i in range(n_blades):
        a0 = 2.0 * math.pi * i / n_blades
        bm = bmesh.new()
        n_s = 10
        v_in, v_out, v_in_b, v_out_b = [], [], [], []
        for k in range(n_s + 1):
            f = k / n_s
            r = 0.72 + (2.98 - 0.72) * f
            ang = a0 + 1.25 * f
            w_ang = 0.24 * (1.0 - 0.22 * f)
            z_top = z_disc + 0.05 - 0.09 * f
            z_bot = z_top - 0.07
            v_in.append(bm.verts.new((r * math.cos(ang - w_ang), r * math.sin(ang - w_ang), z_top)))
            v_out.append(bm.verts.new((r * math.cos(ang + w_ang), r * math.sin(ang + w_ang), z_top - 0.025)))
            v_in_b.append(bm.verts.new((r * math.cos(ang - w_ang), r * math.sin(ang - w_ang), z_bot)))
            v_out_b.append(bm.verts.new((r * math.cos(ang + w_ang), r * math.sin(ang + w_ang), z_bot - 0.025)))
        for k in range(n_s):
            bm.faces.new([v_in[k], v_out[k], v_out[k + 1], v_in[k + 1]])
            bm.faces.new([v_out_b[k], v_in_b[k], v_in_b[k + 1], v_out_b[k + 1]])
            bm.faces.new([v_in_b[k], v_in[k], v_in[k + 1], v_in_b[k + 1]])
            bm.faces.new([v_out[k], v_out_b[k], v_out_b[k + 1], v_out[k + 1]])
        bm.faces.new([v_in_b[0], v_out_b[0], v_out[0], v_in[0]])
        bm.faces.new([v_in[-1], v_out[-1], v_out_b[-1], v_in_b[-1]])
        mat_name = "stone_trim" if i % 2 == 0 else "iris_copper"
        cwa._finish(ctx, bm, f"CW_vortex_blade_{i}", mat_name, g, uv_scale=0.5, smooth=True)
    return g


def build_pendulum(ctx: cwa.Ctx, parent, pivot: Vector) -> bpy.types.Object:
    """Con lắc neo 1,8 m dưới gầm đài (`CW_pendulum`), lắc quanh trục +Y đi qua `pivot`."""
    g = cwa.group(ctx, "CW_pendulum", parent)
    L = 1.80
    cwa.box(ctx, "CW_pendulum_rod", (pivot.x, pivot.y, pivot.z - L / 2), (0.06, 0.06, L), "iron", g, bevel=0.01)
    bob = cwa.prism(ctx, "CW_pendulum_bob", 24, 0.36, -0.08, 0.08, "stone_trim", g, bevel=0.02)
    bob.location = (pivot.x, pivot.y, pivot.z - L)
    bob.rotation_euler = (math.pi / 2, 0.0, 0.0)
    for sgn in (-1, 1):
        cwa.box(ctx, f"CW_anchor_arm_{'LR'[sgn > 0]}", (pivot.x + sgn * 0.18, pivot.y + 0.15, pivot.z - 0.18),
                (0.42, 0.05, 0.06), "iron", g, rot=(0.0, sgn * math.radians(28.0), 0.0))
    return g


def build_movement_frame(ctx: cwa.Ctx, parent, raw: dict) -> bpy.types.Object:
    """Khung dầm đồng đỡ cụm Khối tim H và trục đứng trung tâm kèm chân kính hồng ngọc."""
    g = cwa.group(ctx, "CW_movement_frame", parent)
    cwa.box(ctx, "CW_frame_beam_top", (-0.45, -1.80, 1.95), (2.4, 0.16, 0.16), "stone_trim", g)
    cwa.box(ctx, "CW_frame_beam_bot", (-0.45, -1.80, 0.35), (2.4, 0.16, 0.16), "stone_trim", g)
    for idx, x in enumerate((-1.55, 0.65)):
        cwa.box(ctx, f"CW_frame_post_{idx}", (x, -1.80, 1.15), (0.16, 0.16, 1.75), "stone_trim", g)
    for sid in ("s_esc", "s_t1", "s_tr", "s_main"):
        s = next(x for x in raw["shafts"] if x["id"] == sid)
        p = _mm(s["origin"])
        jw = cwa.prism(ctx, f"CW_jewel_{sid}", 16, 0.09, -0.05, 0.05, "ruby", g, bevel=0.01)
        jw.location = (p.x, p.y, p.z)
    return g


def _upgrade_gear_brass_visibility(ctx: cwa.Ctx) -> None:
    """Chuyển toàn bộ bánh răng đồng `CW_g_*` sang vật liệu đồng vàng sáng ấm (`metallic = 0.76`) để bắt sáng rõ trong Cycles."""
    bright_brass = ctx.mats["stone_trim"]
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name.startswith("CW_g_"):
            for i, slot in enumerate(ob.data.materials):
                if slot is not None and slot.name == "CW_brass":
                    ob.data.materials[i] = bright_brass


def build(scene, root, mech, raw) -> dict[str, bpy.types.Object]:
    ctx = cwa.Ctx(scene, materials())
    monument = cwa.group(ctx, "CW_monument", root)

    cwa.build_seabed_and_water(ctx, monument)
    cwa.build_crescent_cliff(ctx, monument)
    cwa.build_ward_rings(ctx, monument)
    cwa.build_stairs_and_bridges(ctx, monument)
    cwa.build_boat(ctx, monument)
    cwa.build_vortex_basin(ctx, monument)
    cwa.build_obelisks_horns_and_stele(
        ctx, monument, stele_mat_override="jade_bronze", horn_mat_override="moss_wall"
    )
    cwa.build_pines(ctx, monument, foliage_mat_override="pine")

    for name in DROP:
        _drop(name)

    build_base_colonnade(ctx, monument)
    build_cliff_armor_plates(ctx, monument)
    build_boat_pavilion(ctx)
    build_movement_frame(ctx, monument, raw)
    _upgrade_gear_brass_visibility(ctx)

    ring_map = {
        "ward_ring_1": "CWA_ward_ring_1",
        "ward_ring_2": "CWA_ward_ring_2",
        "ward_ring_3": "CWA_ward_ring_3",
        "ward_ring_4": "CWA_vortex_basin",
    }
    bpy.context.view_layer.update()
    parts: dict[str, bpy.types.Object] = {}
    for pid, ob_name in ring_map.items():
        ob = bpy.data.objects[ob_name]
        mw = ob.matrix_world.copy()
        ob.parent = root
        ob.matrix_world = mw
        parts[pid] = ob

    motion_by_part = {m["part"]: m for m in raw.get("motions", [])}
    parts["pendulum"] = build_pendulum(ctx, root, _mm(motion_by_part["pendulum"]["pivot_mm"]))
    parts["vortex_disc"] = build_vortex_disc(ctx, root)
    return parts
