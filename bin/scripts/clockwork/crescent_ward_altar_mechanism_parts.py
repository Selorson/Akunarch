r"""
Akunarch A4 — Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới:
BẢN SIÊU CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ `v4` (Chế độ C — `crescent_ward_altar_mechanism_parts.py`).

Nguồn đối chiếu:
  `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a4_crescent_moon_sea_clockwork_hero.jpg`
  cùng 4 hạng mục tinh chỉnh trực tiếp của tác giả trên sân khấu 3D `akunarch.exe`:
  1. Cầu thang hướng tâm & thang bến chuyển thành **Thang Cuốn Cơ Khí Vòm Cao (`CW_escalator_*` + băng bậc `CW_esc_*_tread_*` đi lên liên tục)**
     vọt cao hoàn toàn bên trên các vành bánh răng hành tinh & thềm xoay (`escalator_gear_overlaps == []`, `0` giao cắt!).
  2. Xóa bỏ cầu phụ số 2 phía Đông Nam (`CW_bridge_armor_se`), khép liền mạch lan can ngoài Vành Hành Lang `Ring 1` y như Bản thật.
  3. Xóa bỏ 2 trụ thẳng Bắc/Nam và các trục thẳng phụ; cả 4 hướng `N, S, W, E` đều là **Sừng Mũi Khoan Vít Xoắn Cong Hướng Tâm**
     đối xứng bậc 4 tuyệt đối (`CW_horn_{N,S,W,E}_sec_{0..4}` tự xoay ngược chiều quanh tiếp tuyến đường cong).
  4. Hai cánh vách giáp lưỡi liềm bên ngoài (`CW_crescent_armor_main` & `CW_crescent_armor_right`) hạ chân vững trên thềm bệ và bám sát
     cung góc, độ dày mỏm đá & chiều cao hài hòa của Bản thật (`CLIFF_MAIN_ARC_DEG = (29.5°, 210.5°)`, `CLIFF_RIGHT_ARC_DEG = (-67.0°, 21.5°)`).
"""
from __future__ import annotations

import json
import math
import shutil
import sys
import tempfile
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(HERE), str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import gear_kit_blender as gk  # noqa: E402
from gear_math import root_radius  # noqa: E402
import crescent_ward_altar_real_layout as lay  # noqa: E402
import crescent_ward_altar_real_parts as rp  # noqa: E402
import _crescent_clockwork_superstructures as cws  # noqa: E402

MM = 0.001
PARTS_DIR = Path(r"E:\Akunarch\projects\crescent-ward-altar\parts")

Z_CHASSIS_BOT = -3.02
Z_PLINTH_TOP = -2.58
Z_FLOOR_CHAMBER = -1.32
Z_CHASSIS_DECK = +0.58


def build_horological_materials() -> dict[str, bpy.types.Material]:
    """Bảng vật liệu PBR chế tác đồng hồ sáng rõ (`metallic = 0,72..0,82`), kính nước ngọc lam trong vắt & cổ tự ngọc lục bảo."""
    ph = kit.build_polyhaven_gltf_material

    gunmetal = ph(
        "CW_gunmetal_steel", "metal_plate_02",
        base_override_linear=(0.22, 0.24, 0.27), metallic=0.75,
        rough_scale=0.38, rough_bias=0.04, contrast=1.22, ao_strength=0.56, res=1024,
    )
    armor_slate = ph(
        "CW_armor_slate", "metal_plate_02",
        base_override_linear=(0.25, 0.27, 0.30), metallic=0.74,
        rough_scale=0.36, rough_bias=0.03, contrast=1.20, ao_strength=0.52, res=1024,
    )
    steel_deck = ph(
        "CW_steel_deck", "metal_plate_02",
        base_override_linear=(0.27, 0.28, 0.30), metallic=0.72,
        rough_scale=0.40, rough_bias=0.04, contrast=1.18, ao_strength=0.52, res=1024,
    )
    steel_bright = ph(
        "CW_steel_bright", "metal_plate_02",
        base_override_linear=(0.55, 0.58, 0.62), metallic=0.78,
        rough_scale=0.28, rough_bias=0.03, contrast=1.12, ao_strength=0.48, res=512,
    )
    blued_linkage = ph(
        "CW_blued_linkage", "metal_plate_02",
        base_override_linear=(0.14, 0.32, 0.44), metallic=0.76,
        rough_scale=0.32, rough_bias=0.03, contrast=1.20, ao_strength=0.50, res=512,
    )
    brass_gold = ph(
        "CW_brass_gold", "metal_plate_02",
        base_override_linear=(0.86, 0.63, 0.22), metallic=0.80,
        rough_scale=0.28, rough_bias=0.03, contrast=1.16, ao_strength=0.50, res=1024,
    )
    brass_warm = ph(
        "CW_brass_warm", "rusty_metal_04",
        base_override_linear=(0.46, 0.35, 0.19), metallic=0.76,
        rough_scale=0.38, rough_bias=0.04, contrast=1.20, ao_strength=0.56, res=1024,
    )
    wave_brass = ph(
        "CW_wave_brass", "metal_plate_02",
        base_override_linear=(0.82, 0.64, 0.26), metallic=0.76,
        rough_scale=0.24, rough_bias=0.03, contrast=1.10, ao_strength=0.42, res=1024,
    )
    wave_teal_metal = ph(
        "CW_wave_teal_metal", "metal_plate_02",
        base_override_linear=(0.14, 0.68, 0.66), metallic=0.70,
        rough_scale=0.22, rough_bias=0.02, contrast=1.16, ao_strength=0.40, res=512,
    )
    copper_pipe = ph(
        "CW_copper_pipe", "rusty_metal_sheet",
        base_override_linear=(0.76, 0.37, 0.18), metallic=0.78,
        rough_scale=0.30, rough_bias=0.03, contrast=1.18, ao_strength=0.52, res=512,
    )
    aged_bronze = ph(
        "CW_aged_bronze", "rusty_metal_04",
        base_override_linear=(0.30, 0.24, 0.15), metallic=0.74,
        rough_scale=0.42, rough_bias=0.04, contrast=1.22, ao_strength=0.58, res=512,
    )
    pine_bronze = ph(
        "CW_pine_bronze", "rusty_metal_03",
        base_override_linear=(0.42, 0.34, 0.15), metallic=0.72,
        rough_scale=0.38, rough_bias=0.03, contrast=1.24, ao_strength=0.54, res=512,
    )
    jade_chamber_floor = ph(
        "CW_jade_chamber_floor", "green_metal_rust",
        base_override_linear=(0.06, 0.24, 0.23), metallic=0.68,
        rough_scale=0.44, contrast=1.28, res=512,
    )
    dark_recess = ph(
        "CW_dark_recess", "metal_plate_02",
        base_override_linear=(0.07, 0.08, 0.09), metallic=0.65,
        rough_scale=0.55, contrast=1.20, res=512,
    )
    ruby = ph(
        "CW_ruby_jewel", "metal_plate_02",
        base_override_linear=(0.56, 0.04, 0.08), metallic=0.22,
        rough_scale=0.22, rough_bias=0.02, contrast=1.10, res=512,
    )
    jade_rune_channel = ph(
        "CW_jade_rune_channel", "metal_plate_02",
        base_override_linear=(0.05, 0.20, 0.18), metallic=0.58,
        rough_scale=0.38, contrast=1.22, res=512,
    )
    emerald_rune_glow = kit.build_emissive_vein_material(
        "CW_emerald_rune_glow",
        core_rgb=(0.24, 0.98, 0.74),
        edge_rgb=(0.56, 1.00, 0.88),
        dark_rib_rgb=(0.08, 0.28, 0.22),
        strength=0.46,
        roughness=0.24,
        metallic=0.35,
    )
    warm_core_glow = kit.build_emissive_vein_material(
        "CW_warm_core_glow",
        core_rgb=(1.00, 0.84, 0.48),
        edge_rgb=(0.92, 0.68, 0.30),
        dark_rib_rgb=(0.45, 0.30, 0.14),
        strength=0.42,
        roughness=0.42,
        metallic=0.25,
    )
    water_glass = rp._build_glass_water_material(
        "CW_jade_water_glass_mat",
        deep_rgb=(0.035, 0.52, 0.56),
        shallow_rgb=(0.18, 0.88, 0.84),
        caustic_rgb=(0.76, 1.00, 0.96),
        alpha=0.24,
        transmission=0.88,
        roughness=0.04,
        emit_strength=0.22,
    )
    falls_streak = rp._build_falls_streak_material("CW_silver_falls_mat")
    waterfall_foam = rp._build_feathered_foam_material("CW_silver_foam_mat")

    return {
        "gunmetal": gunmetal,
        "armor_slate": armor_slate,
        "steel_deck": steel_deck,
        "steel_bright": steel_bright,
        "blued_linkage": blued_linkage,
        "brass_gold": brass_gold,
        "brass_warm": brass_warm,
        "wave_brass": wave_brass,
        "wave_teal_metal": wave_teal_metal,
        "copper_pipe": copper_pipe,
        "aged_bronze": aged_bronze,
        "pine_bronze": pine_bronze,
        "jade_chamber_floor": jade_chamber_floor,
        "dark_recess": dark_recess,
        "ruby": ruby,
        "jade_rune_channel": jade_rune_channel,
        "emerald_rune_glow": emerald_rune_glow,
        "warm_core_glow": warm_core_glow,
        "water_glass": water_glass,
        "falls_streak": falls_streak,
        "waterfall_foam": waterfall_foam,
    }


# ---------------- 1. Động Cơ Đúc Bánh Răng & Vành Bánh Răng Hành Tinh `2-manifold` ----------------

def _add_lathe_solid(g: rp.Geo, M: Matrix, prof: list[tuple[float, float]], seg: int, mat_key: str) -> None:
    rings = []
    for rr, zz in prof:
        rings.append([
            g.bm.verts.new(M @ Vector((rr * math.cos(2.0 * math.pi * k / seg), rr * math.sin(2.0 * math.pi * k / seg), zz)))
            for k in range(seg)
        ])
    vb = g.bm.verts.new(M @ Vector((0.0, 0.0, prof[0][1])))
    vt = g.bm.verts.new(M @ Vector((0.0, 0.0, prof[-1][1])))
    for k in range(seg):
        kn = (k + 1) % seg
        g.face([vb, rings[0][kn], rings[0][k]], mat_key)
        g.face([vt, rings[-1][k], rings[-1][kn]], mat_key)
    for ir in range(len(rings) - 1):
        for k in range(seg):
            kn = (k + 1) % seg
            g.face([rings[ir][k], rings[ir][kn], rings[ir + 1][kn], rings[ir + 1][k]], mat_key)


def build_horological_gear(ctx: rp.Ctx, spec: dict, parent: bpy.types.Object) -> bpy.types.Object:
    """Đúc 1 bánh răng đồng hồ / vành bánh răng hành tinh lớn `2-manifold` kín 100% (`open_edges == 0`, `non_manifold_edges == 0`)."""
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_mm", 280.0)) * MM
    style = spec.get("style", "spoked_6")

    samples_per_tooth = 3 if z >= 120 else 5
    outline = gk.gear_outline(m, z, samples=samples_per_tooth)
    rf_m = root_radius(m, z) * MM
    g = rp.Geo(ctx.mats)
    n = len(outline)
    a0 = math.atan2(outline[0][1], outline[0][0])

    if style.startswith("ring_spoked_"):
        n_spokes = int(style.split("_")[-1])
        rim_in_m = max(rf_m - 0.52, rf_m * 0.90)
        # Riêng g_plan_ring_0 (R_out = 13.37 m) dùng vành ổ trong r = 10.14..10.58 m để chừa Vành Hào Tĩnh r = 9.40..10.05 m
        # cho hệ trụ chống Thang Cuốn, Bệ Sừng Cong & Bệ Bia Trăng đứng xuyên suốt mà 0% va chạm nan bánh răng!
        if gid == "g_plan_ring_0":
            hub_in_m = 10.14
            hub_out_m = 10.58
        else:
            hub_in_m = 3.16
            hub_out_m = min(3.75, rim_in_m * 0.85)

        of = [g.bm.verts.new((x * MM, y * MM, t * 0.50)) for x, y in outline]
        ob = [g.bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
        inf = [g.bm.verts.new((rim_in_m * math.cos(2.0 * math.pi * k / n + a0), rim_in_m * math.sin(2.0 * math.pi * k / n + a0), t * 0.50)) for k in range(n)]
        inb = [g.bm.verts.new((rim_in_m * math.cos(2.0 * math.pi * k / n + a0), rim_in_m * math.sin(2.0 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            g.face([of[k], of[j], inf[j], inf[k]], "brass_gold")
            g.face([ob[j], ob[k], inb[k], inb[j]], "brass_gold")
            g.face([of[j], of[k], ob[k], ob[j]], "brass_gold")
            g.face([inf[k], inf[j], inb[j], inb[k]], "brass_warm")

        seg_h = 48 if gid == "g_plan_ring_0" else 36
        hf_in = [g.bm.verts.new((hub_in_m * math.cos(2 * math.pi * k / seg_h), hub_in_m * math.sin(2 * math.pi * k / seg_h), t * 0.46)) for k in range(seg_h)]
        hb_in = [g.bm.verts.new((hub_in_m * math.cos(2 * math.pi * k / seg_h), hub_in_m * math.sin(2 * math.pi * k / seg_h), -t * 0.46)) for k in range(seg_h)]
        hf_out = [g.bm.verts.new((hub_out_m * math.cos(2 * math.pi * k / seg_h), hub_out_m * math.sin(2 * math.pi * k / seg_h), t * 0.46)) for k in range(seg_h)]
        hb_out = [g.bm.verts.new((hub_out_m * math.cos(2 * math.pi * k / seg_h), hub_out_m * math.sin(2 * math.pi * k / seg_h), -t * 0.46)) for k in range(seg_h)]
        for k in range(seg_h):
            j = (k + 1) % seg_h
            g.face([hf_in[k], hf_out[k], hf_out[j], hf_in[j]], "brass_gold")
            g.face([hb_out[k], hb_in[k], hb_in[j], hb_out[j]], "brass_gold")
            g.face([hf_out[k], hb_out[k], hb_out[j], hf_out[j]], "brass_gold")
            g.face([hb_in[k], hf_in[k], hf_in[j], hb_in[j]], "brass_warm")

        r_sp0 = hub_out_m - 0.08
        for s in range(n_spokes):
            ang = 2.0 * math.pi * s / n_spokes
            pa = Vector((r_sp0 * math.cos(ang), r_sp0 * math.sin(ang), 0.0))
            pb = Vector((rim_in_m * 1.015 * math.cos(ang), rim_in_m * 1.015 * math.sin(ang), 0.0))
            g.beam(pa, pb, 0.24, t * 0.58, "brass_gold")
    else:
        rim_in_m = max(rf_m - 2.35 * m * MM, rf_m * 0.72)
        hub_r_m = max(rim_in_m * 0.26, 1.5 * m * MM)

        of = [g.bm.verts.new((x * MM, y * MM, t * 0.50)) for x, y in outline]
        ob = [g.bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
        inf = [g.bm.verts.new((rim_in_m * math.cos(2.0 * math.pi * k / n + a0), rim_in_m * math.sin(2.0 * math.pi * k / n + a0), t * 0.50)) for k in range(n)]
        inb = [g.bm.verts.new((rim_in_m * math.cos(2.0 * math.pi * k / n + a0), rim_in_m * math.sin(2.0 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            g.face([of[k], of[j], inf[j], inf[k]], "brass_gold")
            g.face([ob[j], ob[k], inb[k], inb[j]], "brass_gold")
            g.face([of[j], of[k], ob[k], ob[j]], "brass_gold")
            g.face([inf[k], inf[j], inb[j], inb[k]], "brass_warm")

        if style == "disc_recessed":
            dish_r = rim_in_m * 0.985
            _add_lathe_solid(
                g, Matrix(),
                [(hub_r_m, -t * 0.58), (dish_r, -t * 0.30), (dish_r, t * 0.30), (hub_r_m, t * 0.58)],
                32, "aged_bronze",
            )
        elif style == "floral_6":
            _add_lathe_solid(g, Matrix(), [(hub_r_m * 1.08, -t * 0.62), (hub_r_m * 1.08, t * 0.62)], 24, "brass_gold")
            mid_r = hub_r_m + (rim_in_m - hub_r_m) * 0.48
            seg_r = 36
            rw = max(0.05, (rim_in_m - hub_r_m) * 0.09)
            r_in_rg, r_out_rg = mid_r - rw * 0.5, mid_r + rw * 0.5
            rf_i = [g.bm.verts.new((r_in_rg * math.cos(2 * math.pi * k / seg_r), r_in_rg * math.sin(2 * math.pi * k / seg_r), t * 0.34)) for k in range(seg_r)]
            rb_i = [g.bm.verts.new((r_in_rg * math.cos(2 * math.pi * k / seg_r), r_in_rg * math.sin(2 * math.pi * k / seg_r), -t * 0.34)) for k in range(seg_r)]
            rf_o = [g.bm.verts.new((r_out_rg * math.cos(2 * math.pi * k / seg_r), r_out_rg * math.sin(2 * math.pi * k / seg_r), t * 0.34)) for k in range(seg_r)]
            rb_o = [g.bm.verts.new((r_out_rg * math.cos(2 * math.pi * k / seg_r), r_out_rg * math.sin(2 * math.pi * k / seg_r), -t * 0.34)) for k in range(seg_r)]
            for k in range(seg_r):
                j = (k + 1) % seg_r
                g.face([rf_i[k], rf_o[k], rf_o[j], rf_i[j]], "brass_gold")
                g.face([rb_o[k], rb_i[k], rb_i[j], rb_o[j]], "brass_gold")
                g.face([rf_o[k], rb_o[k], rb_o[j], rf_o[j]], "brass_gold")
                g.face([rb_i[k], rf_i[k], rf_i[j], rb_i[j]], "brass_warm")
            sp_w = max(0.08, (rim_in_m - hub_r_m) * 0.11)
            for s in range(6):
                ab = 2.0 * math.pi * s / 6.0
                g.beam((hub_r_m * 0.9 * math.cos(ab), hub_r_m * 0.9 * math.sin(ab), 0.0), (mid_r * math.cos(ab), mid_r * math.sin(ab), 0.0), sp_w, t * 0.56, "brass_gold")
                for sgn in (-1.0, 1.0):
                    a_out = ab + sgn * 0.42
                    g.beam((mid_r * math.cos(ab), mid_r * math.sin(ab), 0.0), (rim_in_m * 1.02 * math.cos(a_out), rim_in_m * 1.02 * math.sin(a_out), 0.0), sp_w * 0.85, t * 0.52, "brass_gold")
        else:
            _add_lathe_solid(g, Matrix(), [(hub_r_m * 1.08, -t * 0.62), (hub_r_m * 1.08, t * 0.62)], 24, "brass_gold")
            n_sp = 8 if style == "spoked_8" else 6
            sp_w = max(0.08, rim_in_m * 0.10)
            for s in range(n_sp):
                ang = 2.0 * math.pi * s / n_sp
                g.beam((hub_r_m * 0.9 * math.cos(ang), hub_r_m * 0.9 * math.sin(ang), 0.0), (rim_in_m * 1.02 * math.cos(ang), rim_in_m * 1.02 * math.sin(ang), 0.0), sp_w, t * 0.58, "brass_gold")

        arbor_r = max(0.055, hub_r_m * 0.44)
        _add_lathe_solid(g, Matrix(), [(arbor_r, -t * 0.78), (arbor_r, t * 0.78)], 18, "steel_bright")
        _add_lathe_solid(g, Matrix(), [(arbor_r * 0.66, -t * 0.84), (arbor_r * 0.66, t * 0.84)], 14, "ruby")

    obj = g.to_object(f"CW_{gid}", ctx.scene, parent=parent, uv_scale=0.85, smooth=False)
    obj.rotation_mode = "QUATERNION"
    return obj


def place_gear_at_angle(obj: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> Quaternion:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    q = rot.to_quaternion()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = q
    obj.location = Vector(center_m)
    return q


# ---------------- 2. Hộp Bệ Hành Lang Cột Đồng & Vách Giáp Lưỡi Liềm Tỷ Lệ Bản Thật (Điểm 4!) ----------------

PILLAR_BAY_ANGLES_DEG = (-113.0, -138.0, -163.0, +172.0, -76.0, -51.0, -26.0, +0.0)


def armor_center_r_at_bay_deg(deg_bay: float) -> float:
    """Bán kính đường sống trung tâm của 2 cánh vách giáp lưỡi liềm (nằm gọn trong `20,28..20,60 m` trên mặt thềm bệ)."""
    d_main = ((deg_bay - 29.5) % 360.0) + 29.5
    if 27.5 <= d_main <= 251.5:
        u = max(0.0, min(1.0, (d_main - 29.5) / (249.5 - 29.5)))
        return 20.30 + 0.28 * math.sin(math.pi * u)
    d_right = ((deg_bay - (-77.5)) % 360.0) - 77.5
    u_r = max(0.0, min(1.0, (d_right - (-77.5)) / (21.5 - (-77.5))))
    return 20.28 + 0.26 * math.sin(math.pi * u_r)


def _chassis_outer_r_at_bay_deg(deg_bay: float) -> float:
    """Biên ngoài của đế hộp thép ôm liền lạc chân 2 cánh vách lưỡi liềm và khuyết nhẹ duyên dáng ở khe Đông Bắc (`21.5°..29.5°`) y như Bản thật!"""
    d_norm = ((deg_bay + 180.0) % 360.0) - 180.0
    if 20.5 <= d_norm <= 30.5:
        w_ne = math.sin(math.pi * (d_norm - 20.5) / 10.0) ** 0.80
        return 21.85 - 1.55 * w_ne
    if -106.5 <= d_norm <= -82.5:
        return 21.15
    best_bump = 0.0
    for pd in PILLAR_BAY_ANGLES_DEG:
        ad = abs(((d_norm - pd + 180.0) % 360.0) - 180.0)
        if ad < 5.6:
            best_bump = max(best_bump, 0.92 * (1.0 if ad <= 3.6 else (5.6 - ad) / 2.0))
    return 22.42 + best_bump


def build_horological_chassis_and_crescent_armor(
    ctx: rp.Ctx,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Dựng Hộp Bệ Hành Lang Cột Đồng `CW_chassis_body` (`2-manifold` kín 100%, `0` giao cắt với toàn bộ 35 bánh răng!)
    và 2 Cánh Vách Giáp Lưỡi Liềm `CW_crescent_armor_main` & `CW_crescent_armor_right` theo đúng tỷ lệ, độ cao & mỏm đá
    hài hòa của Bản thật (`CLIFF_MAIN_ARC_DEG = (29.5, 210.5)`, `CLIFF_RIGHT_ARC_DEG = (-67.0, 21.5)` — Điểm 4!)."""
    gc = rp.Geo(ctx.mats)

    # 1A. Đĩa Đáy Thép–Đồng Toàn Khối Kín `2-manifold`
    n_tb = 192
    rs_b = [0.65, 6.0, 12.0, 17.45, 17.75, 20.80, 1.0]
    ths_b = np.linspace(0.0, 2.0 * math.pi, n_tb, endpoint=False)

    vc_bot = gc.bm.verts.new((lay.BAY_CX, lay.BAY_CY, Z_CHASSIS_BOT))
    vc_top = gc.bm.verts.new((lay.BAY_CX, lay.BAY_CY, Z_FLOOR_CHAMBER))
    rings_bot, rings_top = [], []
    for ir, rr in enumerate(rs_b):
        rb_l, rt_l = [], []
        for it, th in enumerate(ths_b):
            deg = ((math.degrees(float(th)) + 180.0) % 360.0) - 180.0
            r_eff = _chassis_outer_r_at_bay_deg(deg) if ir == len(rs_b) - 1 else rr
            if ir == len(rs_b) - 2:
                r_eff = min(rr, _chassis_outer_r_at_bay_deg(deg) - 0.42)
            px = lay.BAY_CX + r_eff * math.cos(float(th))
            py = lay.BAY_CY + r_eff * math.sin(float(th))
            zt = Z_FLOOR_CHAMBER if ir <= 3 else Z_PLINTH_TOP
            rb_l.append(gc.bm.verts.new((px, py, Z_CHASSIS_BOT)))
            rt_l.append(gc.bm.verts.new((px, py, zt)))
        rings_bot.append(rb_l)
        rings_top.append(rt_l)

    for it in range(n_tb):
        it1 = (it + 1) % n_tb
        gc.face([vc_top, rings_top[0][it], rings_top[0][it1]], "jade_chamber_floor")
        gc.face([vc_bot, rings_bot[0][it1], rings_bot[0][it]], "gunmetal")

    for ir in range(len(rs_b) - 1):
        for it in range(n_tb):
            it1 = (it + 1) % n_tb
            v00, v10, v11, v01 = rings_top[ir][it], rings_top[ir + 1][it], rings_top[ir + 1][it1], rings_top[ir][it1]
            b00, b10, b11, b01 = rings_bot[ir][it], rings_bot[ir + 1][it], rings_bot[ir + 1][it1], rings_bot[ir][it1]
            tmat = "jade_chamber_floor" if ir <= 2 else ("gunmetal" if ir == 3 else "aged_bronze")
            gc.face([v00, v10, v11, v01], tmat)
            gc.face([b00, b01, b11, b10], "gunmetal")
            if ir == len(rs_b) - 2:
                gc.face([b10, b11, v11, v10], "brass_warm")

    # 1B. Hai Vành Mái Hành Lang Đế Đồng Cổ Tán Đinh (`z = -0.34 .. +0.58 m`):
    # Ở đầu mũi thềm tiền cảnh (`< -70°` hoặc `> 230°`, nơi không có vách giáp bên trên) thu `r_in = 19.15 m` để chừa trống 100% cho `g_uw_front_R` (`19.05 m`),
    # còn dưới chân 2 vách giáp lưỡi liềm mở rộng `r_in = 18.76 m` để đỡ kín 100% đế vách giáp!
    def _deck_r_in(dg_val: float, _th_val: float) -> float:
        d_n = ((dg_val + 180.0) % 360.0) - 180.0
        if d_n < -69.5 or (-130.0 < d_n < -105.0):
            return 19.16
        if -69.5 <= d_n < -66.5:
            u_t = (d_n - (-69.5)) / 3.0
            return 19.16 + (18.76 - 19.16) * u_t
        return 18.76

    for d0_c, d1_c, n_c in ((28.8, 252.0, 96), (-78.5, 22.2, 48)):
        rp._append_annular_arc_prism(
            gc,
            lay.BAY_CX,
            lay.BAY_CY,
            d0_c,
            d1_c,
            n_c,
            r_in_fn=_deck_r_in,
            r_out_fn=lambda dg, _t: _chassis_outer_r_at_bay_deg(dg) - 0.08,
            z_bot_val=-0.34,
            z_top_fn=lambda *_a: Z_CHASSIS_DECK,
            top_mat_fn=lambda *_a: "aged_bronze",
            in_mat_key="gunmetal",
            out_mat_key="brass_warm",
            cap_mat_key="brass_warm",
            bot_mat_key="gunmetal",
            n_rad=2,
        )

    # 1C. 8 Cột Trụ Đồng Tiện Bậc Tại Tâm Các Bánh Răng Trụ `g_pil_*` (`z >= -2.02 m` trên chốt hồng ngọc `-2.065 m`)
    for p_deg in PILLAR_BAY_ANGLES_DEG:
        pr = math.radians(p_deg)
        px = lay.BAY_CX + 21.30 * math.cos(pr)
        py = lay.BAY_CY + 21.30 * math.sin(pr)
        Mp = Matrix.Translation((px, py, 0.0))
        _add_lathe_solid(
            gc, Mp,
            [(0.52, -2.02), (0.52, -1.82), (0.38, -1.76), (0.38, -0.78), (0.56, -0.72), (0.64, -0.35)],
            16, "brass_gold",
        )

    for wall_deg in (-121.0, -130.0, -146.0, -154.0, -68.0, -59.0, -43.0, -34.0, +183.0, +210.0, +9.0):
        wr = math.radians(wall_deg)
        er = Vector((math.cos(wr), math.sin(wr), 0.0))
        pw = Vector((lay.BAY_CX, lay.BAY_CY, 0.0)) + er * 21.95
        gc.box((pw.x, pw.y, -1.45), (0.72, 0.24, 2.18), "brass_warm", rz=wr)

    rp._append_annular_arc_prism(
        gc, lay.BAY_CX, lay.BAY_CY, 30.5, 161.0, 56,
        r_in_fn=lambda _d, _t: 20.65,
        r_out_fn=lambda _d, _t: 22.15,
        z_bot_val=Z_PLINTH_TOP + 0.01,
        z_top_fn=lambda *_a: -0.35,
        top_mat_fn=lambda *_a: "gunmetal",
        in_mat_key="dark_recess",
        out_mat_key="aged_bronze",
        cap_mat_key="brass_warm",
        bot_mat_key="gunmetal",
        n_rad=1,
    )

    for pipe_d0, pipe_d1 in ((-158.0, -120.0), (-68.0, -30.0)):
        pts_p = [
            Vector((lay.BAY_CX + 17.92 * math.cos(math.radians(dg)), lay.BAY_CY + 17.92 * math.sin(math.radians(dg)), -2.44))
            for dg in np.linspace(pipe_d0, pipe_d1, 10)
        ]
        for ip in range(len(pts_p) - 1):
            gc.beam(pts_p[ip], pts_p[ip + 1], 0.14, 0.14, "copper_pipe")

    gc.to_object("CW_chassis_body", ctx.scene, parent=mon, uv_scale=0.28)

    # ---------------- 2B. Hai Cánh Vách Giáp Lưỡi Liềm Theo Đúng Tỷ Lệ & Độ Cao Bản Thật (Điểm 4!) ----------------
    def _build_real_proportioned_crescent_armor(
        obj_name: str,
        arc_deg: tuple[float, float],
        profile_fn,
        n_plates: int,
        half_w_max: float,
        ne_at_start: bool,
        cave_cut: bool = False,
    ) -> bpy.types.Object:
        """Đúc vỏ giáp lưỡi liềm `2-manifold` bám đúng cung góc & đường sống `cliff_*_profile` của Bản thật:
        - Chân vách hạ vững 100% trên mặt thềm bệ `zb = Z_CHASSIS_DECK + 0.01 = 0.59 m` (xóa sạch kiểu mũi giáo nhọn hoắt bay lơ lửng!).
        - Hai đầu mỏm vách vuốt đầm chắc tự nhiên (`half_w >= 0.24 m`), cao độ đỉnh `armor_max_z <= 9.55 m` & `armor_max_r_bay <= 22.30 m`."""
        ga = rp.Geo(ctx.mats)
        deg_start, deg_end = arc_deg
        steps_per_plate = 6
        n_tot = n_plates * steps_per_plate
        rings = []
        plate_idx_list = []
        is_seam_list = []

        for isu in range(n_tot + 1):
            u_s = isu / float(n_tot)
            dg = deg_start + (deg_end - deg_start) * u_s
            rad = math.radians(dg)
            is_seam = (0 < isu < n_tot) and (isu % steps_per_plate == 0)
            seam_indent = 0.95 if is_seam else 1.0

            # Độ dày mỏm đá đầm chắc hài hòa theo Bản thật (không vuốt nhọn thành kim!)
            if ne_at_start:
                taper_ne = math.sin(min(1.0, u_s / 0.34) * math.pi * 0.5) ** 1.15
                taper_front = 0.48 + 0.52 * math.sin(min(1.0, (1.0 - u_s) / 0.18) * math.pi * 0.5)
            else:
                taper_ne = math.sin(min(1.0, (1.0 - u_s) / 0.34) * math.pi * 0.5) ** 1.15
                taper_front = 0.48 + 0.52 * math.sin(min(1.0, u_s / 0.18) * math.pi * 0.5)
            hw = (0.24 + half_w_max * taper_ne * taper_front) * seam_indent

            r_c = armor_center_r_at_bay_deg(dg)
            zb = Z_CHASSIS_DECK + 0.01
            dg_clamped = min(lay.CLIFF_MAIN_ARC_DEG[1], max(lay.CLIFF_MAIN_ARC_DEG[0], dg)) if ne_at_start else min(lay.CLIFF_RIGHT_ARC_DEG[1], max(lay.CLIFF_RIGHT_ARC_DEG[0], dg))
            _, _, z_ridge = profile_fn(dg_clamped)
            # Hạ êm đều mỏm vách về sát mặt thềm bệ ở cả mũi hậu Đông Bắc lẫn mũi tiền cảnh (không còn bệ trống hay gai nhọn!)
            end_env = math.sin(math.pi * min(0.995, max(0.005, u_s))) ** 0.55
            zt = max(zb + 0.42, zb + (z_ridge - Z_CHASSIS_DECK) * (0.14 + 0.86 * end_env))
            if is_seam:
                zt -= 0.05

            if cave_cut:
                px_m = lay.BAY_CX + r_c * math.cos(rad)
                py_m = lay.BAY_CY + r_c * math.sin(rad)
                deg_o = math.degrees(math.atan2(py_m, px_m))
                ad_cv = abs(((deg_o - 135.0 + 180.0) % 360.0) - 180.0)
                if ad_cv < 6.5:
                    zt = max(zb + 0.35, min(zt, lay.Z_CAVE_FLOOR + 0.25))

            zm_in = zb + 0.56 * (zt - zb)
            zm_out = zb + 0.52 * (zt - zb)
            sec6 = [
                (r_c - hw * 1.00, zb),
                (r_c - hw * 0.86, zm_in),
                (r_c - hw * 0.40, zt),
                (r_c + hw * 0.40, zt),
                (r_c + hw * 0.88, zm_out),
                (r_c + hw * 1.02, zb),
            ]
            rings.append([ga.bm.verts.new((lay.BAY_CX + rr * math.cos(rad), lay.BAY_CY + rr * math.sin(rad), zz)) for rr, zz in sec6])
            plate_idx_list.append(min(n_plates - 1, isu // steps_per_plate))
            is_seam_list.append(is_seam)

        ga.face(list(reversed(rings[0])), "gunmetal")
        for iu in range(len(rings) - 1):
            p_i = plate_idx_list[iu]
            near_seam = is_seam_list[iu] or is_seam_list[iu + 1]
            mk_plate = "armor_slate" if (p_i % 2 == 0) else "gunmetal"
            for iv in range(6):
                ivn = (iv + 1) % 6
                f_mat = "dark_recess" if near_seam else mk_plate
                ga.face([rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][ivn], rings[iu][ivn]], f_mat)
        ga.face(rings[-1], "gunmetal")

        for pi in range(2, n_plates - 2):
            for offset_step in (-1, +1):
                isu_rv = pi * steps_per_plate + offset_step
                if isu_rv <= 0 or isu_rv >= len(rings):
                    continue
                ring_v = rings[isu_rv]
                p_sample_mid = ring_v[2].co
                deg_o_rv = math.degrees(math.atan2(p_sample_mid.y, p_sample_mid.x))
                if cave_cut and abs(((deg_o_rv - 135.0 + 180.0) % 360.0) - 180.0) < 12.5:
                    continue
                if (ring_v[2].co.z - ring_v[0].co.z) < 1.8:
                    continue
                rad_rv = math.atan2(p_sample_mid.y - lay.BAY_CY, p_sample_mid.x - lay.BAY_CX)
                for va, vb, t_lerp in ((ring_v[1], ring_v[2], 0.72), (ring_v[4], ring_v[3], 0.72)):
                    pr_v = va.co.lerp(vb.co, t_lerp)
                    ga.box((pr_v.x, pr_v.y, pr_v.z), (0.12, 0.12, 0.10), "brass_warm", rz=rad_rv)

        return ga.to_object(obj_name, ctx.scene, parent=mon, uv_scale=0.28, smooth=False)

    armor_main = _build_real_proportioned_crescent_armor(
        "CW_crescent_armor_main",
        (29.5, 249.5),
        lay.cliff_main_profile,
        n_plates=18,
        half_w_max=1.22,
        ne_at_start=True,
        cave_cut=True,
    )
    armor_right = _build_real_proportioned_crescent_armor(
        "CW_crescent_armor_right",
        (-77.5, 21.5),
        lay.cliff_right_profile,
        n_plates=12,
        half_w_max=1.16,
        ne_at_start=False,
        cave_cut=False,
    )

    # 2C. Cổng Vòm Hang Thép–Đồng Tán Đinh (`CW_cave_portal_armor`) & 4 Dòng Thác Bạc Máng Đồng (`CW_silver_cascades`)
    g_cv = rp.Geo(ctx.mats)
    th_c = math.radians(lay.CAVE_PORTAL["theta_deg"])
    er_c = Vector((math.cos(th_c), math.sin(th_c), 0.0))
    et_c = Vector((-er_c.y, er_c.x, 0.0))
    r_m = lay.CAVE_PORTAL["r_mouth"]
    zf = lay.CAVE_PORTAL["z_floor"]
    hw_c = lay.CAVE_PORTAL["clear_w"] * 0.5
    wall_h = 1.90
    p_mid = er_c * (r_m + 1.15)
    g_cv.box((p_mid.x, p_mid.y, zf - 0.18), (2.30, hw_c * 2.0 + 1.30, 0.36), "gunmetal", rz=th_c)
    p_back = er_c * (r_m + 2.05)
    g_cv.box((p_back.x, p_back.y, zf + 1.45), (0.42, hw_c * 2.0 + 0.16, 3.00), "dark_recess", rz=th_c)
    for sgn in (-1.0, +1.0):
        pw = er_c * (r_m + 1.10) + et_c * (sgn * (hw_c + 0.32))
        g_cv.box((pw.x, pw.y, zf + wall_h * 0.5), (2.25, 0.64, wall_h), "gunmetal", rz=th_c)
        g_cv.box((pw.x, pw.y, zf + wall_h + 0.06), (2.35, 0.72, 0.12), "brass_gold", rz=th_c)
    for k in range(12):
        a0, a1 = math.pi * k / 12.0, math.pi * (k + 1) / 12.0
        pa = er_c * (r_m + 0.45) + et_c * (math.cos(a0) * (hw_c + 0.30)) + Vector((0.0, 0.0, zf + wall_h + math.sin(a0) * (hw_c + 0.30)))
        pb = er_c * (r_m + 0.45) + et_c * (math.cos(a1) * (hw_c + 0.30)) + Vector((0.0, 0.0, zf + wall_h + math.sin(a1) * (hw_c + 0.30)))
        g_cv.beam(pa, pb, 0.85, 0.56, "brass_gold" if k % 2 == 0 else "gunmetal")
    p_cap = er_c * (r_m + 1.15) + Vector((0.0, 0.0, zf + wall_h + hw_c + 0.95))
    g_cv.box((p_cap.x, p_cap.y, p_cap.z), (2.20, hw_c * 2.0 + 2.40, 1.35), "armor_slate", rz=th_c)
    g_cv.to_object("CW_cave_portal_armor", ctx.scene, parent=mon, uv_scale=0.34)

    g_wf = rp.Geo(ctx.mats)
    uv_wf = g_wf.bm.loops.layers.uv.verify()
    g_spouts = rp.Geo(ctx.mats)
    for idx, (wf_id, th_o_deg, z_src, wf_w) in enumerate(lay.WATERFALLS):
        th_o = math.radians(th_o_deg)
        p_pr = Vector((17.5 * math.cos(th_o), 17.5 * math.sin(th_o), 0.0))
        th_b_deg = ((math.degrees(math.atan2(p_pr.y - lay.BAY_CY, p_pr.x - lay.BAY_CX)) - 29.5) % 360.0) + 29.5
        th_b = math.radians(th_b_deg)
        r_lip_b = armor_center_r_at_bay_deg(th_b_deg) - 1.38
        lip_xy = Vector((lay.BAY_CX + r_lip_b * math.cos(th_b), lay.BAY_CY + r_lip_b * math.sin(th_b), 0.0))
        inward = Vector((-math.cos(th_b), -math.sin(th_b), 0.0)).normalized()
        tang = Vector((-inward.y, inward.x, 0.0)).normalized()
        rz_b = math.atan2(inward.y, inward.x)

        p_sp = lip_xy - inward * 0.25 + Vector((0.0, 0.0, z_src))
        g_spouts.box((p_sp.x, p_sp.y, p_sp.z), (0.85, wf_w + 0.42, 0.46), "gunmetal", rz=rz_b)
        g_spouts.box((p_sp.x, p_sp.y, p_sp.z + 0.25), (0.92, wf_w + 0.50, 0.09), "brass_gold", rz=rz_b)

        n_rows, n_cols = 16, 7
        front_rows, back_rows = [], []
        drop_h = z_src - (lay.Z_WATER + 0.02)
        out_reach = 1.25 + 0.06 * idx
        for ir in range(n_rows + 1):
            t = ir / float(n_rows)
            zz = z_src - drop_h * (t ** 1.32)
            fwd = 0.06 + (out_reach - 0.06) * (t ** 0.68)
            w_cur = wf_w * (0.86 + 0.30 * t)
            rf, rb = [], []
            for ic in range(n_cols + 1):
                u_c = ic / float(n_cols) - 0.5
                pf = lip_xy + inward * fwd + tang * (u_c * w_cur) + Vector((0.0, 0.0, zz))
                pb = pf - inward * 0.06
                rf.append((g_wf.bm.verts.new(pf), ic / float(n_cols), t * 2.2))
                rb.append((g_wf.bm.verts.new(pb), ic / float(n_cols), t * 2.2))
            front_rows.append(rf)
            back_rows.append(rb)
        for ir in range(n_rows):
            for ic in range(n_cols):
                (vf00, u00, v00), (vf10, u10, v10) = front_rows[ir][ic], front_rows[ir][ic + 1]
                (vf11, u11, v11), (vf01, u01, v01) = front_rows[ir + 1][ic + 1], front_rows[ir + 1][ic]
                f1 = g_wf.face([vf00, vf10, vf11, vf01], "falls_streak")
                if f1 is not None:
                    for lp, uv_c in zip(f1.loops, ((u00, v00), (u10, v10), (u11, v11), (u01, v01))):
                        lp[uv_wf].uv = uv_c
                vb00, vb10 = back_rows[ir][ic][0], back_rows[ir][ic + 1][0]
                vb11, vb01 = back_rows[ir + 1][ic + 1][0], back_rows[ir + 1][ic][0]
                f2 = g_wf.face([vb00, vb01, vb11, vb10], "falls_streak")
                if f2 is not None:
                    for lp, uv_c in zip(f2.loops, ((u00, v00), (u01, v01), (u11, v11), (u10, v10))):
                        lp[uv_wf].uv = uv_c

        splash_c = lip_xy + inward * (out_reach + 0.06) + Vector((0.0, 0.0, lay.Z_WATER + 0.03))
        vc_m = g_wf.bm.verts.new(splash_c)
        rv_m = []
        for mi in range(12):
            am = 2.0 * math.pi * mi / 12.0
            pm = splash_c + inward * (wf_w * 0.90 * math.cos(am)) + tang * (wf_w * 1.10 * math.sin(am)) - Vector((0.0, 0.0, 0.015))
            rv_m.append((g_wf.bm.verts.new(pm), 0.5 + 0.49 * math.cos(am), 0.5 + 0.49 * math.sin(am)))
        for mi in range(12):
            (va_m, uam, vam), (vb_m, ubm, vbm) = rv_m[mi], rv_m[(mi + 1) % 12]
            fm = g_wf.face([vc_m, va_m, vb_m], "waterfall_foam")
            if fm is not None:
                for lp, uv_c in zip(fm.loops, ((0.5, 0.5), (uam, vam), (ubm, vbm))):
                    lp[uv_wf].uv = uv_c

    g_spouts.to_object("CW_cascade_spouts", ctx.scene, parent=mon, uv_scale=0.45)
    g_wf.to_object("CW_silver_cascades", ctx.scene, parent=mon, custom_uv=True, smooth=True)
    return armor_main, armor_right


def build_jade_lake_waves_and_linkage(
    ctx: rp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> list[bpy.types.Object]:
    """Dựng hệ đòn truyền động lòng hồ `CW_underwater_linkage`, khối kính nước ngọc lam `CW_jade_lake_glass` (`2-manifold`)
    và 3 dải sóng đồng/kính cơ khí trượt mượt `CW_wave_band_0..2` (`2-manifold`)."""
    gl = rp.Geo(ctx.mats)
    uw_gears = {g["id"]: g for g in spec["gears"] if g["zone"] == "underwater_bay"}
    for gid, gs in uw_gears.items():
        cx_g, cy_g, cz_g = gs["center_m"]
        cws.add_cyl_solid(gl, Matrix.Translation((cx_g, cy_g, 0.0)), 0.42, 0.34, Z_FLOOR_CHAMBER + 0.01, cz_g - 0.18, 12, "brass_warm")

    link_pairs = [
        ("g_uw_front_L", "g_uw_front_R", +0.02),
        ("g_uw_front_L", "g_uw_west_S", +0.04),
        ("g_uw_west_S", "g_uw_west_M", +0.03),
        ("g_uw_west_M", "g_uw_nw_falls", +0.04),
        ("g_uw_front_R", "g_uw_east_S", +0.02),
        ("g_uw_east_S", "g_uw_east_N", +0.03),
    ]
    for ga_id, gb_id, z_bar in link_pairs:
        ca = uw_gears[ga_id]["center_m"]
        cb = uw_gears[gb_id]["center_m"]
        pa = Vector((ca[0], ca[1], z_bar))
        pb = Vector((cb[0], cb[1], z_bar))
        pm = 0.5 * (pa + pb) + Vector((-pa.y + pb.y, pa.x - pb.x, 0.0)).normalized() * 0.65
        gl.beam(pa, pm, 0.30, 0.09, "blued_linkage")
        gl.beam(pm, pb, 0.30, 0.09, "blued_linkage")
        cws.add_cyl_solid(gl, Matrix.Translation(pa), 0.30, 0.30, -0.06, 0.07, 12, "steel_bright")
        cws.add_cyl_solid(gl, Matrix.Translation(pb), 0.30, 0.30, -0.06, 0.07, 12, "steel_bright")
    gl.to_object("CW_underwater_linkage", ctx.scene, parent=mon, uv_scale=0.50)

    # Khối Kính Nước Ngọc Lam Vòng Cung Tròn Mượt (`CW_jade_lake_glass` `2-manifold` kín 100%, đồng bộ khe Đông Bắc 21.5°..29.5°!)
    gw = rp.Geo(ctx.mats)
    n_wb = 192
    ths_wb = np.linspace(0.0, 2.0 * math.pi, n_wb, endpoint=False)
    us_wb = [0.0, 0.5, 1.0]
    vw_b, vw_t = {}, {}
    for ir, ur in enumerate(us_wb):
        for it, th in enumerate(ths_wb):
            deg = ((math.degrees(float(th)) + 180.0) % 360.0) - 180.0
            ri_b = 13.35
            if 20.5 <= deg <= 30.5:
                w_ne = math.sin(math.pi * (deg - 20.5) / 10.0) ** 0.78
                ro_b = 18.72 - 0.95 * w_ne
            elif -107.5 <= deg <= -79.5:
                ro_b = 20.55
            else:
                ro_b = 18.72
            rr = ri_b + max(0.45, ro_b - ri_b) * ur
            px = lay.BAY_CX + rr * math.cos(float(th))
            py = lay.BAY_CY + rr * math.sin(float(th))
            vw_b[(ir, it)] = gw.bm.verts.new((px, py, -1.26))
            vw_t[(ir, it)] = gw.bm.verts.new((px, py, lay.Z_WATER))

    for ir in range(len(us_wb) - 1):
        for it in range(n_wb):
            it1 = (it + 1) % n_wb
            k00, k10, k11, k01 = (ir, it), (ir + 1, it), (ir + 1, it1), (ir, it1)
            gw.face([vw_t[k00], vw_t[k10], vw_t[k11], vw_t[k01]], "water_glass")
            gw.face([vw_b[k00], vw_b[k01], vw_b[k11], vw_b[k10]], "water_glass")
            if ir == 0:
                gw.face([vw_b[k01], vw_b[k00], vw_t[k00], vw_t[k01]], "water_glass")
            if ir == len(us_wb) - 2:
                gw.face([vw_b[k10], vw_b[k11], vw_t[k11], vw_t[k10]], "water_glass")
    gw.to_object("CW_jade_lake_glass", ctx.scene, parent=mon, uv_scale=0.14, smooth=True)

    # 3 Dải Sóng Đồng / Kính Ngọc Cơ Khí (`CW_wave_band_0..2` `2-manifold` kín 100%, giữ khe góc >= 6° giữa các cung!)
    wave_configs = [
        ("CW_wave_band_0", 0.016, [
            (-168.0, -118.0, 14.35, 14.68, "wave_teal_metal"),
            (-104.0,  -78.0, 13.75, 14.02, "wave_brass"),
            ( -64.0,  +10.0, 14.30, 14.62, "wave_teal_metal"),
            (+142.0, +188.0, 14.30, 14.65, "wave_brass"),
        ]),
        ("CW_wave_band_1", 0.028, [
            (-172.0, -126.0, 15.65, 16.00, "wave_brass"),
            (-102.0,  -80.0, 19.85, 20.12, "wave_teal_metal"),
            ( -62.0,   +8.0, 15.65, 15.98, "wave_brass"),
            (+138.0, +182.0, 15.65, 16.00, "wave_teal_metal"),
        ]),
        ("CW_wave_band_2", 0.038, [
            (-168.0, -134.0, 17.05, 17.38, "wave_teal_metal"),
            ( -60.0,   +6.0, 17.00, 17.34, "wave_teal_metal"),
            (+146.0, +186.0, 17.00, 17.34, "wave_brass"),
        ]),
    ]

    wave_objs: list[bpy.types.Object] = []
    for w_name, z_off, seg_list in wave_configs:
        gwb = rp.Geo(ctx.mats)
        for d0, d1, r_i, r_o, m_top in seg_list:
            n_s = 28
            ths = np.radians(np.linspace(d0, d1, n_s + 1))
            vb_in, vb_out, vt_in, vt_out = [], [], [], []
            for idx_t, th in enumerate(ths):
                u_s = idx_t / float(n_s)
                env = 0.22 + 0.78 * math.sin(math.pi * u_s)
                rm = 0.5 * (r_i + r_o)
                hw = 0.5 * (r_o - r_i) * env
                crest = 0.048 * (0.55 + 0.45 * math.sin(u_s * 5.0 * math.pi)) * math.sin(math.pi * u_s)
                ri_c, ro_c = rm - hw, rm + hw
                vb_in.append(gwb.bm.verts.new((ri_c * math.cos(float(th)), ri_c * math.sin(float(th)), -0.025)))
                vb_out.append(gwb.bm.verts.new((ro_c * math.cos(float(th)), ro_c * math.sin(float(th)), -0.025)))
                vt_in.append(gwb.bm.verts.new((ri_c * math.cos(float(th)), ri_c * math.sin(float(th)), 0.018 + crest)))
                vt_out.append(gwb.bm.verts.new((ro_c * math.cos(float(th)), ro_c * math.sin(float(th)), 0.012 + crest * 0.7)))

            gwb.face([vb_in[0], vb_out[0], vt_out[0], vt_in[0]], "brass_gold")
            for idx_t in range(n_s):
                gwb.face([vt_in[idx_t], vt_out[idx_t], vt_out[idx_t + 1], vt_in[idx_t + 1]], m_top)
                gwb.face([vb_out[idx_t], vb_in[idx_t], vb_in[idx_t + 1], vb_out[idx_t + 1]], "aged_bronze")
                gwb.face([vb_in[idx_t + 1], vb_in[idx_t], vt_in[idx_t], vt_in[idx_t + 1]], "brass_gold")
                gwb.face([vb_out[idx_t], vb_out[idx_t + 1], vt_out[idx_t + 1], vt_out[idx_t]], "brass_gold")
            gwb.face([vb_out[-1], vb_in[-1], vt_in[-1], vt_out[-1]], "brass_gold")

        w_ob = gwb.to_object(w_name, ctx.scene, parent=root, uv_scale=0.45, smooth=True)
        w_ob.location = (lay.BAY_CX, lay.BAY_CY, lay.Z_WATER + z_off)
        w_ob.rotation_mode = "QUATERNION"
        wave_objs.append(w_ob)

    return wave_objs


def build_pendulum(ctx: rp.Ctx, root: bpy.types.Object, pivot_m: tuple[float, float, float]) -> bpy.types.Object:
    gp = rp.Geo(ctx.mats)
    L = 2.05
    gp.box((0.0, 0.0, -L * 0.5), (0.09, 0.07, L), "steel_bright")
    Mr = Matrix.Translation((0.0, 0.0, -L)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    _add_lathe_solid(gp, Mr, [(0.44, -0.09), (0.44, 0.09)], 24, "brass_gold")
    for sgn in (-1.0, +1.0):
        gp.beam((0.0, 0.0, -0.08), (sgn * 0.36, 0.0, -0.28), 0.07, 0.07, "gunmetal")
    ob = gp.to_object("CW_pendulum", ctx.scene, parent=root, uv_scale=0.80)
    ob.location = pivot_m
    ob.rotation_mode = "QUATERNION"
    return ob


# ---------------- 3. Nướng Vòng Lặp `idle` Khóa Khít `0` Giật & Báo Cáo Kiểm Định `.qa.json` ----------------

def _bake_seamless_idle_clip(
    spec: dict,
    scene: bpy.types.Scene,
    gear_objs: dict[str, bpy.types.Object],
    pendulum_ob: bpy.types.Object,
    wave_objs: list[bpy.types.Object],
    boat_ob: bpy.types.Object,
    tread_items: list[tuple[bpy.types.Object, dict, int]],
) -> int:
    fps = int(spec.get("fps", 24))
    dur = float(spec.get("idle_duration_sec", 8.0))
    n_frames = int(round(dur * fps))
    osc_map = {o["part"]: o for o in spec.get("oscillations", [])}
    spinner_specs = spec.get("spinners", [])
    by_name = {o.name: o for o in scene.objects}

    spinner_objs: list[tuple[bpy.types.Object, dict, Quaternion]] = []
    for sp in spinner_specs:
        ob = by_name[sp["part"]]
        ob.rotation_mode = "QUATERNION"
        spinner_objs.append((ob, sp, ob.rotation_quaternion.copy()))

    anim_targets: list[bpy.types.Object] = (
        list(gear_objs.values())
        + [pendulum_ob, *wave_objs, boat_ob]
        + [ob for ob, _, _ in spinner_objs]
        + [ob for ob, _, _ in tread_items]
    )
    actions: dict[str, bpy.types.Action] = {}
    for ob in anim_targets:
        ob.rotation_mode = "QUATERNION"
        ob.animation_data_create()
        act = bpy.data.actions.new(f"{ob.name}|idle")
        ob.animation_data.action = act
        actions[ob.name] = act

    prev_quat: dict[str, Quaternion] = {}
    wave_base_loc = [w.location.copy() for w in wave_objs]
    boat_base_loc = boat_ob.location.copy()
    boat_base_q = boat_ob.rotation_quaternion.copy()

    for f in range(n_frames + 1):
        u = 0.0 if f == n_frames else (f / float(n_frames))

        # 1) 35 bánh răng & vành bánh răng hành tinh quay số vòng nguyên
        for g in spec["gears"]:
            gid = g["id"]
            ob = gear_objs[gid]
            ang_u = float(g.get("phase_deg", 0.0)) + float(g["turns_per_idle"]) * 360.0 * (f / float(n_frames))
            q = place_gear_at_angle(ob, tuple(g["center_m"]), tuple(g["axis"]), ang_u)
            if gid in prev_quat and prev_quat[gid].dot(q) < 0.0:
                q = Quaternion((-q.w, -q.x, -q.y, -q.z))
                ob.rotation_quaternion = q
            prev_quat[gid] = q.copy()
            ob.keyframe_insert("rotation_quaternion", frame=f)

        # 2) Spinners: 4 tầng Đài + Trục vít trung tâm + Mống mắt kép + 20 đốt của 4 Sừng Mũi Khoan Cong + 2 Guồng chèo + 14 Thông
        for sp_ob, sp_s, q_base in spinner_objs:
            key = sp_ob.name
            ax = Vector(sp_s.get("axis", [0.0, 0.0, 1.0])).normalized()
            turns = int(sp_s.get("turns_per_idle", 0))
            if turns != 0:
                ang_rad = math.radians(float(turns) * 360.0 * (f / float(n_frames)))
            else:
                phi = 2.0 * math.pi * int(sp_s.get("cycles_per_idle", 1)) * u + float(sp_s.get("phase_rad", 0.0))
                ang_rad = math.radians(float(sp_s.get("osc_deg", 3.5)) * math.sin(phi))
            qs = q_base @ Quaternion(ax, ang_rad)
            if key in prev_quat and prev_quat[key].dot(qs) < 0.0:
                qs = Quaternion((-qs.w, -qs.x, -qs.y, -qs.z))
            prev_quat[key] = qs.copy()
            sp_ob.rotation_quaternion = qs
            sp_ob.keyframe_insert("rotation_quaternion", frame=f)

        # 3) 59 Bậc thang cuốn cơ khí trượt đi lên trên 4 tuyến thang cuốn vòm cao (`0.000 mm` seam tại f == n_frames!)
        for tr_ob, esc_s, tr_idx in tread_items:
            t_loc, t_rot = cws.eval_escalator_tread_pose(esc_s, tr_idx, u)
            t_key = tr_ob.name
            if t_key in prev_quat and prev_quat[t_key].dot(t_rot) < 0.0:
                t_rot = Quaternion((-t_rot.w, -t_rot.x, -t_rot.y, -t_rot.z))
            prev_quat[t_key] = t_rot.copy()
            tr_ob.location = t_loc
            tr_ob.rotation_quaternion = t_rot
            tr_ob.keyframe_insert("location", frame=f)
            tr_ob.keyframe_insert("rotation_quaternion", frame=f)

        # 4) Con lắc đồng hồ
        ps = osc_map["CW_pendulum"]
        p_phi = 2.0 * math.pi * int(ps["cycles_per_idle"]) * u + float(ps.get("phase_rad", 0.0))
        qp = Quaternion(Vector(ps["axis"]).normalized(), math.radians(float(ps["amplitude_deg"]) * math.sin(p_phi)))
        if "CW_pendulum" in prev_quat and prev_quat["CW_pendulum"].dot(qp) < 0.0:
            qp = Quaternion((-qp.w, -qp.x, -qp.y, -qp.z))
        prev_quat["CW_pendulum"] = qp.copy()
        pendulum_ob.rotation_quaternion = qp
        pendulum_ob.keyframe_insert("rotation_quaternion", frame=f)

        # 5) 3 Dải sóng đồng/kính Hồ Bán Nguyệt
        for wi, w_ob in enumerate(wave_objs):
            wnm = f"CW_wave_band_{wi}"
            ws = osc_map[wnm]
            w_phi = 2.0 * math.pi * int(ws["cycles_per_idle"]) * u + float(ws.get("phase_rad", 0.0))
            d_deg = float(ws["amp_deg"]) * math.sin(w_phi)
            dz = float(ws.get("amp_z_m", 0.04)) * math.cos(w_phi)
            qw = Quaternion(Vector((0.0, 0.0, 1.0)), math.radians(d_deg))
            if wnm in prev_quat and prev_quat[wnm].dot(qw) < 0.0:
                qw = Quaternion((-qw.w, -qw.x, -qw.y, -qw.z))
            prev_quat[wnm] = qw.copy()
            bw_loc = wave_base_loc[wi]
            w_ob.location = Vector((bw_loc.x, bw_loc.y, bw_loc.z + dz))
            w_ob.rotation_quaternion = qw
            w_ob.keyframe_insert("location", frame=f)
            w_ob.keyframe_insert("rotation_quaternion", frame=f)

        # 6) Thuyền đình đồng nhún & chao mũi theo sóng
        bs = osc_map["CW_pavilion_boat"]
        b_phi = 2.0 * math.pi * int(bs["cycles_per_idle"]) * u + float(bs.get("phase_rad", 0.0))
        b_dz = float(bs["amp_z_m"]) * math.sin(b_phi)
        b_pitch = math.radians(float(bs.get("pitch_deg", 1.8)) * math.cos(b_phi))
        boat_ob.location = Vector((boat_base_loc.x, boat_base_loc.y, boat_base_loc.z + b_dz))
        qb = boat_base_q @ Quaternion(Vector((0.0, 1.0, 0.0)), b_pitch)
        if "CW_pavilion_boat" in prev_quat and prev_quat["CW_pavilion_boat"].dot(qb) < 0.0:
            qb = Quaternion((-qb.w, -qb.x, -qb.y, -qb.z))
        prev_quat["CW_pavilion_boat"] = qb.copy()
        boat_ob.rotation_quaternion = qb
        boat_ob.keyframe_insert("location", frame=f)
        boat_ob.keyframe_insert("rotation_quaternion", frame=f)

    def _iter_action_fcurves(act_obj):
        if hasattr(act_obj, "fcurves"):
            yield from act_obj.fcurves
        if hasattr(act_obj, "layers"):
            for layer in act_obj.layers:
                for strip in getattr(layer, "strips", []):
                    for cbag in getattr(strip, "channelbags", []):
                        yield from getattr(cbag, "fcurves", [])

    for ob in anim_targets:
        act = actions[ob.name]
        for fc in _iter_action_fcurves(act):
            for kp_pt in fc.keyframe_points:
                kp_pt.interpolation = "LINEAR"
        track = ob.animation_data.nla_tracks.new()
        track.name = "idle"
        track.strips.new("idle", 0, act)
        ob.animation_data.action = None

    scene.frame_start = 0
    scene.frame_end = n_frames
    scene.render.fps = fps
    scene.frame_set(0)
    return len(anim_targets)


def _make_bvh_from_objects(objs: list[bpy.types.Object]) -> BVHTree:
    verts_all: list[Vector] = []
    polys_all: list[list[int]] = []
    off = 0
    for ob in objs:
        mw = ob.matrix_world
        for v in ob.data.vertices:
            verts_all.append(mw @ v.co)
        for p in ob.data.polygons:
            polys_all.append([off + idx for idx in p.vertices])
        off += len(ob.data.vertices)
    return BVHTree.FromPolygons(verts_all, polys_all)


def _build_qa_report(scene: bpy.types.Scene, gear_objs: dict[str, bpy.types.Object], tris: int, stele_info: dict) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}
    all_objs = {o.name: o for o in scene.objects}

    solids_check = (
        "CW_chassis_body",
        "CW_crescent_armor_main",
        "CW_crescent_armor_right",
        "CW_jade_lake_glass",
        "CW_wave_band_0",
        "CW_wave_band_1",
        "CW_wave_band_2",
        "CW_crescent_stele",
        "CW_center_worm_shaft",
    )
    closed: dict[str, dict] = {}
    for nm in solids_check:
        ob = by_name.get(nm)
        if ob is None:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        closed[nm] = {
            "verts": len(bm.verts),
            "faces": len(bm.faces),
            "open_edges": sum(1 for e in bm.edges if len(e.link_faces) == 1),
            "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
        }
        bm.free()

    open_gears: list[str] = []
    for gid, gob in gear_objs.items():
        bm = bmesh.new()
        bm.from_mesh(gob.data)
        oe = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        nme = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        if oe != 0 or nme != 0:
            open_gears.append(f"CW_{gid}:open={oe},non_manifold={nme}")

    # Kiểm định 20 đốt của 4 Sừng Mũi Khoan Cong (`2-manifold` kín + đối xứng bậc 4 tuyệt đối!)
    open_horn_sections: list[str] = []
    horn_tip_rz: dict[str, tuple[float, float]] = {}
    horn_curved_flags: list[bool] = []
    for hk in ("N", "S", "W", "E"):
        for si in range(5):
            snm = f"CW_horn_{hk}_sec_{si}"
            sob = by_name.get(snm)
            if sob is None:
                open_horn_sections.append(f"{snm}:missing")
                continue
            bm = bmesh.new()
            bm.from_mesh(sob.data)
            oe = sum(1 for e in bm.edges if len(e.link_faces) == 1)
            nme = sum(1 for e in bm.edges if not e.is_manifold)
            bm.free()
            if oe != 0 or nme != 0:
                open_horn_sections.append(f"{snm}:open={oe},non_manifold={nme}")
        s0 = by_name.get(f"CW_horn_{hk}_sec_0")
        s4 = by_name.get(f"CW_horn_{hk}_sec_4")
        if s0 is not None and s4 is not None:
            r_base_pts = [math.hypot((s0.matrix_world @ v.co).x, (s0.matrix_world @ v.co).y) for v in s0.data.vertices]
            w4 = [s4.matrix_world @ v.co for v in s4.data.vertices]
            z_max4 = max(p.z for p in w4)
            tip_pts = [p for p in w4 if p.z >= z_max4 - 0.04]
            cx_t = sum(p.x for p in tip_pts) / len(tip_pts)
            cy_t = sum(p.y for p in tip_pts) / len(tip_pts)
            cz_t = sum(p.z for p in tip_pts) / len(tip_pts)
            r_tip_actual = math.hypot(cx_t, cy_t)
            r_base_mean = sum(r_base_pts) / len(r_base_pts)
            horn_tip_rz[hk] = (r_tip_actual, cz_t)
            horn_curved_flags.append(r_tip_actual < r_base_mean - 1.20)

    all_four_horns_curved = (len(horn_curved_flags) == 4) and all(horn_curved_flags)
    if len(horn_tip_rz) == 4:
        rm_mean = sum(v[0] for v in horn_tip_rz.values()) / 4.0
        zm_mean = sum(v[1] for v in horn_tip_rz.values()) / 4.0
        horns_4fold_err_m = max(math.hypot(r_v - rm_mean, z_v - zm_mean) for r_v, z_v in horn_tip_rz.values())
    else:
        horns_4fold_err_m = 9.99

    # Kiểm định kích thước bao 2 cánh vách giáp lưỡi liềm theo tỷ lệ Bản thật
    armor_max_z = 0.0
    armor_max_r_bay = 0.0
    for anm in ("CW_crescent_armor_main", "CW_crescent_armor_right"):
        aob = by_name.get(anm)
        if aob is not None:
            mw = aob.matrix_world
            for v in aob.data.vertices:
                pw = mw @ v.co
                armor_max_z = max(armor_max_z, float(pw.z))
                armor_max_r_bay = max(armor_max_r_bay, math.hypot(float(pw.x) - lay.BAY_CX, float(pw.y) - lay.BAY_CY))

    wall_bvhs = {
        nm: _make_bvh_from_objects([by_name[nm]])
        for nm in ("CW_chassis_body", "CW_crescent_armor_main", "CW_crescent_armor_right")
        if nm in by_name
    }
    gear_wall_overlaps: list[str] = []
    gear_bvhs: dict[str, BVHTree] = {}
    for gid, gob in gear_objs.items():
        gb = _make_bvh_from_objects([gob])
        gear_bvhs[f"CW_{gid}"] = gb
        for wnm, wb in wall_bvhs.items():
            ov = gb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}:{len(ov)}")

    # Kiểm định Điểm (1): Thang cuốn + toàn bộ 59 bậc thang cuốn + bệ sừng + bệ bia + cầu hang KHÔNG BAO GIỜ giao cắt với bất kỳ bánh răng hay tầng xoay nào!
    tier_bvhs: dict[str, BVHTree] = {}
    for ti in range(4):
        t_parent = all_objs.get(f"CW_altar_tier_{ti}")
        if t_parent is not None:
            t_meshes = [o for o in scene.objects if o.type == "MESH" and o.parent == t_parent]
            if t_meshes:
                tier_bvhs[f"CW_altar_tier_{ti}"] = _make_bvh_from_objects(t_meshes)

    static_super_names = [
        nm for nm in by_name
        if nm.startswith("CW_escalator_")
        or nm.startswith("CW_esc_")
        or nm.startswith("CW_horn_pedestal_")
        or nm in ("CW_stele_sanctuary_pedestal", "CW_bridge_cave_nw", "CW_altar_static_core")
    ]
    escalator_gear_overlaps: list[str] = []
    for snm in sorted(static_super_names):
        sb = _make_bvh_from_objects([by_name[snm]])
        for gnm, gb in gear_bvhs.items():
            ov = sb.overlap(gb)
            if ov:
                escalator_gear_overlaps.append(f"{snm}<->{gnm}:{len(ov)}")
        for tnm, tb in tier_bvhs.items():
            ov = sb.overlap(tb)
            if ov:
                escalator_gear_overlaps.append(f"{snm}<->{tnm}:{len(ov)}")

    # Kiểm tra cả 4 tầng xoay không giao cắt với 4 vành bánh răng hành tinh!
    for tnm, tb in tier_bvhs.items():
        for p_idx in range(4):
            gnm = f"CW_g_plan_ring_{p_idx}"
            if gnm in gear_bvhs:
                ov = tb.overlap(gear_bvhs[gnm])
                if ov:
                    escalator_gear_overlaps.append(f"{tnm}<->{gnm}:{len(ov)}")

    return {
        "triangles": tris,
        "gears_count": len(gear_objs),
        "closed": closed,
        "open_gears": open_gears,
        "gear_wall_overlaps": gear_wall_overlaps,
        "escalator_gear_overlaps": escalator_gear_overlaps,
        "all_four_horns_curved_augers": all_four_horns_curved,
        "horns_4fold_err_m": round(float(horns_4fold_err_m), 5),
        "open_horn_sections": open_horn_sections,
        "armor_max_z": round(float(armor_max_z), 3),
        "armor_max_r_bay": round(float(armor_max_r_bay), 3),
        **stele_info,
    }


def export_horological_idle_glb(slug: str, mech_path: Path, out_glb: Path) -> None:
    """Điểm vào chính từ `assemble_mechanism_glb.py`: dựng trọn cảnh Bản cơ khí A4 `v4` + nướng clip `idle` + xuất `.glb` & `.qa.json`."""
    spec = json.loads(mech_path.read_text(encoding="utf-8"))
    out_glb = out_glb.resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    own_tmp_baked = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(out_glb.parent)))
    kit.MODELS_OUT_DIR = out_glb.parent
    kit.BAKED_DIR = own_tmp_baked
    try:
        scene, t0 = kit.init_blender_optix_scene(f"CLOCKWORK HOROLOGICAL IDLE — {slug}")
        ctx = rp.Ctx(scene=scene, mats=build_horological_materials())
        root = kit.create_part_empty(scene, "CW_root")
        mon = bpy.data.objects.new("CW_monument", None)
        mon.rotation_mode = "XYZ"
        mon.parent = root
        scene.collection.objects.link(mon)

        # 1. Hộp bệ hành lang cột đồng + 2 cánh vách giáp lưỡi liềm tỷ lệ Bản thật + Cổng hang giáp + 4 thác bạc
        armor_main, armor_right = build_horological_chassis_and_crescent_armor(ctx, mon, spec)
        bpy.context.view_layer.update()
        armor_bvh = _make_bvh_from_objects([armor_main, armor_right])

        # 2. Lòng hồ kính nước ngọc + đòn thanh truyền thép xanh + 3 dải sóng đồng/kính cơ khí trượt mượt
        wave_objs = build_jade_lake_waves_and_linkage(ctx, root, mon, spec)

        # 3. Đài Phong Ấn 4 tầng kết giới xoay + Trục vít trung tâm + Mống mắt kép + Duy nhất Cầu vòm hang Tây Bắc
        cws.build_four_tier_rotating_ward_altar(ctx, root, mon)

        # 4. Bốn tuyến Thang Cuốn Cơ Khí Vòm Cao + 59 bậc thang cuốn đi lên mượt mà (Điểm 1: 0 giao cắt bánh răng!)
        tread_items = cws.build_mechanical_escalators(ctx, root, mon, spec)

        # 5. Bốn Sừng Mũi Khoan Vít Xoắn Cong Hướng Tâm đối xứng bậc 4 (Điểm 3!) + Bệ Đông Bắc & Đại Bia Trăng Khuyết
        stele_info = cws.build_four_curved_auger_horns_and_stele(ctx, root, mon, PARTS_DIR, spec)

        # 6. 14 Cây thông đồng trên ổ bánh răng tự xoay + Thuyền đình đồng 2 tầng mái đao gắn đôi guồng chèo quay
        boat_ob = cws.build_clockwork_pines_and_pavilion_boat(ctx, root, mon, armor_bvh, armor_center_r_at_bay_deg)

        # 7. Đúc toàn bộ 35 bánh răng đồng vàng & 4 vành bánh răng hành tinh lớn + Con lắc đồng hồ
        gear_objs: dict[str, bpy.types.Object] = {}
        for g in spec["gears"]:
            gob = build_horological_gear(ctx, g, root)
            place_gear_at_angle(gob, tuple(g["center_m"]), tuple(g["axis"]), float(g.get("phase_deg", 0.0)))
            gear_objs[g["id"]] = gob

        piv_pend = tuple(next(o["pivot_m"] for o in spec["oscillations"] if o["part"] == "CW_pendulum"))
        pendulum_ob = build_pendulum(ctx, root, piv_pend)

        # 8. Kiểm tra vật liệu PBR + ngân sách tam giác + xuất báo cáo .qa.json tại frame 0
        bpy.context.view_layer.update()
        tris = 0
        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            slots = list(ob.data.materials)
            if not slots or any(s is None for s in slots):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
            ob.data.calc_loop_triangles()
            tris += len(ob.data.loop_triangles)
        if tris > 900_000:
            raise RuntimeError(f"Vượt ngân sách 900.000 tam giác cho Bản cơ khí A4: {tris}")

        qa_report = _build_qa_report(scene, gear_objs, tris, stele_info)

        # 9. Nướng clip `idle` 8,0s @ 24fps mượt mà khóa khít đầu–cuối
        n_anim = _bake_seamless_idle_clip(spec, scene, gear_objs, pendulum_ob, wave_objs, boat_ob, tread_items)

        # 10. Xuất .glb (JPEG + Draco, NLA_TRACKS) + lưu .qa.json
        bpy.ops.export_scene.gltf(
            filepath=str(out_glb),
            export_format="GLB",
            use_visible=True,
            export_yup=True,
            export_apply=False,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
            export_image_format="AUTO",
            export_jpeg_quality=92,
            export_animations=True,
            export_animation_mode="NLA_TRACKS",
            export_force_sampling=True,
            export_frame_step=1,
            export_optimize_animation_size=False,
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
        )
        out_glb.with_suffix(".qa.json").write_text(json.dumps(qa_report, ensure_ascii=False, indent=2), encoding="utf-8")

        if out_glb.is_file() and out_glb.parent.name.lower() != "_master":
            stale_master = out_glb.parent / "_master" / out_glb.name
            if stale_master.is_file():
                hist_dir = out_glb.parent / "_master" / "history"
                hist_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(stale_master), str(hist_dir / f"{out_glb.stem}.{int(time.time() * 1000)}.glb"))

        print(
            f"=== [HOROLOGICAL IDLE v4] {slug}: {len(gear_objs)} bánh răng, {n_anim} node chuyển động, "
            f"{tris} tam giác → {out_glb} ({out_glb.stat().st_size / 1048576:.2f} MB) trong {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(own_tmp_baked, ignore_errors=True)
