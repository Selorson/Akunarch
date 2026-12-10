"""
Akunarch E3 — Đền Thần Đạo Ngoại Ô Kyoto Của Miyamoto Okita: BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ (Chế độ C).

Nguồn đối chiếu 1:1:
  `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e3_kyoto_shrine_clockwork_hero.jpg`

Kế thừa tinh hoa kiến trúc từ `monuments/singularity_kyoto_sanctuary_real_parts.py` (tuyệt đối KHÔNG sửa file Bản thật):
- Hệ mái ngói Nhật Irimoya / Chidori / Karahafu (`_jp_roof_kit`) của Bái điện, Bảo tháp 5 tầng + chóp đồng Sorin, Lầu chuông + đại hồng chung,
  Nhà rửa tay Chozuya ánh đồng, Cổng Torii sơn son + dây Shimenawa, Cầu gỗ cong sơn son, 3 Đèn đá Kasuga Toro, Thuyền mui gỗ trống,
  Cây Phong Đỏ Kyoto cổ thụ (thân Moyogi chữ S ánh gỗ-đồng + bệ đá granite xám kín 360° + tán mây lá đỏ Momiji 7 thùy) và rặng trúc đồng thanh thoát.
- Thay toàn bộ đất cắt / tường đá / nước tự nhiên / đồi rêu sau bằng Hộp bệ thép xám đen tán đinh viền đồng `2-manifold` (`metallic 0.72..0.82` sáng rõ):
  + Khoang máy sườn trước-trái dưới rặng trúc: cụm bánh răng đồng vàng lớn-nhỏ nhiều lớp + con lắc đồng hồ + 3 đường ống đồng đỏ uốn bậc chạy nổi
    dọc chân cầu thang 14 bậc kèm đai kẹp đồng + bánh răng lấp ló dưới sân dưới.
  + Lòng Bái điện ấm sáng mở cửa Shoji lộ rõ bánh răng hoa thị đồng vàng lớn quay nổi bật.
  + Khoang máy sườn phải dưới Chozuya & Cây Phong Đỏ: dàn 8 bánh răng đồng nhiều tầng lấp đầy hốc máy sâu + 2 cột đồng chia khoang,
    phía trên là bệ bậc thang cơ khí & cầu thang phải dẫn lên Bảo tháp 5 tầng.
  + Dòng sông cơ khí gồm 3 dải sóng đồng vàng đánh bóng `2-manifold` trượt nhịp nhàng xen kẽ và thuyền gỗ trống đặt trên cơ cấu đòn/cam đồng.
- Chuyển động vòng lặp `idle` (`8,0 s @ 24 fps`, `192` khung): khóa khít tuyệt đối frame đầu = frame cuối (`0,000°` / `0,000 mm` giật).
"""

from __future__ import annotations

import json
import math
import random
import shutil
import sys
import tempfile
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
for _p in (str(HERE), str(MONUMENTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import _jp_roof_kit as rk  # noqa: E402
import gear_kit_blender as gk  # noqa: E402
from gear_math import outer_radius, root_radius  # noqa: E402
import singularity_kyoto_sanctuary_real_parts as rkp  # noqa: E402
import _kyoto_clockwork_maple as cwm  # noqa: E402
import _kyoto_clockwork_superstructures as cws  # noqa: E402

MM = 0.001
HALF = 14.0
X_MIN = -14.0
X_MAX = 15.40
Y_MIN = -14.0
Y_MAX = 18.20
Z_BOT_CW = -2.10
Z_SILL_TOP = -1.66
Z_LOWER = 2.00
Z_COURT = 5.00
X_RIVER_IN = 9.72

# Bố cục mở rộng không gian sân phải & hậu cảnh (`29,40 × 32,20 m`) để Cây Phong Đỏ bung trọn tán tròn 360° tự nhiên
PAGODA_CW_C = (-7.10, 14.25)
Z_PAGODA_CW = 8.42
BELFRY_CW_C = (-1.15, 7.25)
CHOZUYA_CW_C = (5.55, -1.55)
MAPLE_CW_C = cwm.MAPLE_CW_CENTER
TORII_CW_LEGS = ((5.25, -12.35), (5.08, -7.25))
TOROS_CW = ((-6.95, -12.10), (7.25, -12.48), (7.02, -5.95))
BRIDGE_CW_Y, BRIDGE_CW_X0, BRIDGE_CW_X1 = -9.80, 9.60, 15.18
BOAT_CW_C = (12.62, 4.45)
Z_BOAT_BASE = 1.24


def build_horological_materials() -> dict[str, bpy.types.Material]:
    """Bảng vật liệu PBR chế tác đồng hồ sáng rõ (`metallic = 0.72..0.82`, `0` đen kịt), kế thừa lá Momiji & đá granite sạch từ Bản thật."""
    ph = kit.build_polyhaven_gltf_material

    gunmetal = ph(
        "CW_gunmetal_steel", "metal_plate_02",
        base_override_linear=(0.21, 0.22, 0.23), metallic=0.76,
        rough_scale=0.38, rough_bias=0.04, contrast=1.22, ao_strength=0.62, res=1024,
    )
    steel_deck = ph(
        "CW_steel_deck", "metal_plate_02",
        base_override_linear=(0.27, 0.27, 0.28), metallic=0.72,
        rough_scale=0.42, rough_bias=0.05, contrast=1.16, ao_strength=0.55, res=1024,
    )
    stair_tread = ph(
        "CW_stair_tread", "metal_plate_02",
        base_override_linear=(0.35, 0.33, 0.29), metallic=0.64,
        rough_scale=0.44, rough_bias=0.04, contrast=1.14, res=512,
    )
    steel_bright = ph(
        "CW_steel_bright", "metal_plate_02",
        base_override_linear=(0.54, 0.56, 0.60), metallic=0.78,
        rough_scale=0.30, rough_bias=0.03, contrast=1.12, ao_strength=0.50, res=512,
    )
    brass_gold = ph(
        "CW_brass_gold", "metal_plate_02",
        base_override_linear=(0.90, 0.67, 0.23), metallic=0.80,
        rough_scale=0.28, rough_bias=0.03, contrast=1.15, ao_strength=0.52, res=1024,
    )
    brass_warm = ph(
        "CW_brass_warm", "rusty_metal_03",
        base_override_linear=(0.82, 0.58, 0.20), metallic=0.78,
        rough_scale=0.33, rough_bias=0.04, contrast=1.16, ao_strength=0.55, res=512,
    )
    wave_brass = ph(
        "CW_wave_brass", "metal_plate_02",
        base_override_linear=(0.94, 0.77, 0.34), metallic=0.74,
        rough_scale=0.26, rough_bias=0.03, contrast=1.08, ao_strength=0.40, res=1024,
    )
    copper_pipe = ph(
        "CW_copper_pipe", "rusty_metal_sheet",
        base_override_linear=(0.84, 0.41, 0.20), metallic=0.78,
        rough_scale=0.30, rough_bias=0.03, contrast=1.18, ao_strength=0.52, res=512,
    )
    aged_bronze = ph(
        "CW_aged_bronze", "rusty_metal_04",
        base_override_linear=(0.38, 0.29, 0.17), metallic=0.72,
        rough_scale=0.42, rough_bias=0.04, contrast=1.18, ao_strength=0.58, res=512,
    )
    ruby_jewel = ph(
        "CW_ruby_jewel", "metal_plate_02",
        base_override_linear=(0.58, 0.04, 0.08), metallic=0.22,
        rough_scale=0.22, rough_bias=0.02, contrast=1.10, res=512,
    )
    bamboo_culm_brass = ph(
        "CW_bamboo_culm_brass", "fine_grained_wood",
        base_override_linear=(0.64, 0.55, 0.22), metallic=0.72,
        rough_scale=0.34, rough_bias=0.03, contrast=1.12, res=512,
    )
    bamboo_leaf_brass = ph(
        "CW_bamboo_leaf_brass", "metal_plate_02",
        base_override_linear=(0.24, 0.48, 0.34), metallic=0.78,
        rough_scale=0.30, rough_bias=0.03, contrast=1.24, res=512,
    )
    chozuya_brass = ph(
        "CW_chozuya_brass", "fine_grained_wood",
        base_override_linear=(0.80, 0.64, 0.26), metallic=0.62,
        rough_scale=0.38, contrast=1.10, res=512,
    )
    maple_bronze_bark = cwm.build_cw_bronze_bark_material(res=1024)
    slate_rock = ph(
        "CW_slate_rock", "rock_face_03",
        base_override_linear=(0.30, 0.30, 0.29), metallic=0.18,
        rough_scale=0.68, normal_strength=1.55, contrast=1.55, res=1024,
    )
    slate_rock_dark = ph(
        "CW_slate_rock_dark", "rock_face_03",
        base_override_linear=(0.16, 0.16, 0.16), metallic=0.22,
        rough_scale=0.66, normal_strength=1.55, contrast=1.60, res=1024,
    )
    warm_hall_glow = kit.build_emissive_vein_material(
        "CW_warm_hall_glow",
        core_rgb=(1.00, 0.86, 0.56),
        edge_rgb=(0.94, 0.72, 0.38),
        dark_rib_rgb=(0.55, 0.38, 0.18),
        strength=0.42,
        roughness=0.55,
        metallic=0.08,
    )

    return {
        # Vật liệu cơ khí chủ đạo
        "gunmetal": gunmetal,
        "steel_deck": steel_deck,
        "stair_tread": stair_tread,
        "steel_bright": steel_bright,
        "brass_gold": brass_gold,
        "brass_warm": brass_warm,
        "wave_brass": wave_brass,
        "copper_pipe": copper_pipe,
        "aged_bronze": aged_bronze,
        "ruby": ruby_jewel,
        "warm_hall_glow": warm_hall_glow,
        # Ánh xạ tương thích 100% với các hàm kiến trúc của singularity_kyoto_sanctuary_real_parts
        "stone": ph("CW_stone_jp", "rock_face_03", base_override_linear=(0.38, 0.38, 0.35), contrast=1.32, normal_strength=1.35, res=1024),
        "stone_moss": ph("CW_stone_weathered", "rock_face_03", base_override_linear=(0.33, 0.34, 0.31), contrast=1.35, normal_strength=1.35, res=512),
        "stone_wall_tex": ph("CW_stone_ashlar", "japanese_stone_wall", tint_rgb=(0.88, 0.88, 0.86), contrast=1.12, normal_strength=1.35, res=1024),
        "flag": ph("CW_flagstone", "rock_face_03", base_override_linear=(0.36, 0.37, 0.38), metallic=0.22, rough_scale=0.62, contrast=1.30, res=1024),
        "wood_black": ph("CW_wood_black", "metal_plate_02", base_override_linear=(0.14, 0.16, 0.20), metallic=0.74, contrast=1.22, rough_scale=0.34, res=512),
        "wood_brown": ph("CW_wood_brown", "rusty_metal_04", base_override_linear=(0.44, 0.31, 0.17), metallic=0.64, contrast=1.18, rough_scale=0.36, res=1024),
        "wood_warm": ph("CW_wood_warm", "rusty_metal_sheet", base_override_linear=(0.56, 0.35, 0.17), metallic=0.62, contrast=1.18, rough_scale=0.35, res=512),
        "tatami": ph("CW_tatami", "fine_grained_wood", base_override_linear=(0.68, 0.59, 0.32), contrast=0.90, rough_scale=0.82, res=512),
        "paper": ph("CW_shoji_paper", "painted_plaster_wall", base_override_linear=(0.82, 0.76, 0.64), contrast=0.55, rough_scale=0.85, res=512),
        "plaster": ph("CW_plaster", "metal_plate_02", base_override_linear=(0.66, 0.60, 0.46), metallic=0.58, rough_scale=0.36, contrast=1.14, res=512),
        "roof_tile": ph("CW_roof_tile", "grey_roof_tiles_02", base_override_linear=(0.24, 0.28, 0.33), metallic=0.76, rough_scale=0.33, contrast=1.38, res=1024),
        "roof_trim": ph("CW_roof_trim", "metal_plate_02", base_override_linear=(0.48, 0.27, 0.14), metallic=0.80, rough_scale=0.28, contrast=1.24, res=512),
        "gold": brass_gold,
        "vermilion": ph("CW_vermilion", "painted_plaster_wall", base_override_linear=(0.64, 0.095, 0.045), contrast=1.05, rough_scale=0.50, res=512),
        "lacquer": ph("CW_black_lacquer", "metal_plate", base_override_linear=(0.04, 0.04, 0.045), metallic=0.25, rough_scale=0.40, res=512),
        "bronze": aged_bronze,
        "bamboo_green": bamboo_culm_brass,
        "bamboo_yellow": chozuya_brass,
        "bamboo_leaf": bamboo_leaf_brass,
        "straw": ph("CW_shimenawa_gold", "thatch_roof_angled", base_override_linear=(0.74, 0.59, 0.28), metallic=0.25, contrast=1.25, res=512),
        "shide": ph("CW_shide_paper", "painted_plaster_wall", base_override_linear=(0.95, 0.94, 0.91), contrast=0.40, res=512),
        "water": wave_brass,
        "trunk_bark": maple_bronze_bark,
        "trunk_moss_bark": maple_bronze_bark,
        "stone_lichen": slate_rock,
        "stone_lush_moss": slate_rock_dark,
        "moss_velvet": slate_rock_dark,
        "cw_momiji_sprig": cwm.build_cw_momiji_sprig_material(res=2048),
    }


# ---------------- 1. Động cơ đúc Bánh răng Hoa thị / Nan hoa / Đĩa âm lòng `2-manifold` ----------------

def build_horological_gear(ctx: rkp.Ctx, spec: dict, parent: bpy.types.Object) -> bpy.types.Object:
    """Đúc 1 bánh răng đồng hồ `2-manifold` kín 100% (`open_edges == 0`, `non_manifold_edges == 0`) trong mặt XY cục bộ:
    - `spoked_6` / `spoked_8`: vành răng thân khai + vòng gờ trong + 6/8 nan hoa vát cạnh + moay-ơ tiện bậc + chân kính hồng ngọc.
    - `floral_6`: bánh răng hoa thị 6 cánh cung chạm lọng nghệ thuật + vành răng thân khai + vòng nhụy đồng + chân kính hồng ngọc.
    - `disc_recessed`: bánh đĩa đồng đặc tiện lõm lòng chảo + gân nổi đồng tâm + chân kính hồng ngọc."""
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_mm", 260.0)) * MM
    style = spec.get("style", "spoked_6")

    outline = gk.gear_outline(m, z, samples=6)
    rf_m = root_radius(m, z) * MM
    rim_in_m = max(rf_m - 2.35 * m * MM, rf_m * 0.72)
    hub_r_m = max(rim_in_m * 0.26, 1.5 * m * MM)

    G = rkp.Geo()
    n = len(outline)
    a0 = math.atan2(outline[0][1], outline[0][0])

    if style == "disc_recessed":
        # Vành răng ngoài nối liền mặt đĩa tiện lõm 1 vỏ duy nhất 2-manifold
        dish_r_out = rim_in_m * 0.92
        rib_r_out = (hub_r_m + dish_r_out) * 0.56
        rib_r_in = (hub_r_m + dish_r_out) * 0.44
        of = [G.bm.verts.new((x * MM, y * MM, t * 0.50)) for x, y in outline]
        ob = [G.bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
        inf = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), t * 0.50)) for k in range(n)]
        inb = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            G.face([of[k], of[j], inf[j], inf[k]], "brass_gold")
            G.face([ob[j], ob[k], inb[k], inb[j]], "brass_gold")
            G.face([of[j], of[k], ob[k], ob[j]], "brass_gold")
            G.face([inf[k], inf[j], inb[j], inb[k]], "brass_warm")
        # Đĩa đặc tiện bậc sâu tương phản đồng cổ ở lòng chảo + gân đồng vàng sáng nổi khối
        prof_disc = [
            (0.02 * hub_r_m, -t * 0.64),
            (hub_r_m, -t * 0.64),
            (hub_r_m, -t * 0.16),
            (rib_r_in, -t * 0.16),
            (rib_r_out, -t * 0.38),
            (dish_r_out, -t * 0.16),
            (rim_in_m * 0.992, -t * 0.26),
            (rim_in_m * 0.992, t * 0.26),
            (dish_r_out, t * 0.16),
            (rib_r_out, t * 0.38),
            (rib_r_in, t * 0.16),
            (hub_r_m, t * 0.16),
            (hub_r_m, t * 0.64),
            (0.02 * hub_r_m, t * 0.64),
        ]
        G.lathe(Matrix(), prof_disc, 48, "aged_bronze", cap=True)
        # 6 đinh tán đồng vàng trang trí trên vành đĩa âm
        r_bolt = (rib_r_out + dish_r_out) * 0.52
        for kb in range(6):
            ab = 2.0 * math.pi * kb / 6.0
            G.lathe(
                Matrix.Translation((r_bolt * math.cos(ab), r_bolt * math.sin(ab), 0.0)),
                [(0.005, -t * 0.34), (m * MM * 0.85, -t * 0.34), (m * MM * 0.85, t * 0.34), (0.005, t * 0.34)],
                10, "brass_gold", cap=True,
            )
    else:
        # 1) Vành răng thân khai kín 2-manifold
        of = [G.bm.verts.new((x * MM, y * MM, t * 0.50)) for x, y in outline]
        ob = [G.bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
        inf = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), t * 0.50)) for k in range(n)]
        inb = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            G.face([of[k], of[j], inf[j], inf[k]], "brass_gold")
            G.face([ob[j], ob[k], inb[k], inb[j]], "brass_gold")
            G.face([of[j], of[k], ob[k], ob[j]], "brass_gold")
            G.face([inf[k], inf[j], inb[j], inb[k]], "brass_warm")

        # 2) Moay-ơ trung tâm tiện bậc kín 2-manifold
        G.lathe(
            Matrix(),
            [(0.02 * hub_r_m, -t * 0.66), (hub_r_m * 1.05, -t * 0.66), (hub_r_m * 1.18, -t * 0.42),
             (hub_r_m * 1.18, t * 0.42), (hub_r_m * 1.05, t * 0.66), (0.02 * hub_r_m, t * 0.66)],
            32, "brass_gold", cap=True,
        )

        if style == "floral_6":
            # Bánh răng hoa thị 6 cánh cung lồng + vòng nhụy đồng giữa (đúng mẫu bánh hoa thị trong lòng Bái điện!)
            mid_r = hub_r_m + (rim_in_m - hub_r_m) * 0.46
            ring_w = max(0.045, (rim_in_m - hub_r_m) * 0.085)
            # Vòng nhụy đồng giữa (torus chữ nhật kín 2-manifold)
            seg_r = 48
            r_in_ring, r_out_ring = mid_r - ring_w * 0.5, mid_r + ring_w * 0.5
            hz_r = t * 0.34
            rf_in = [G.bm.verts.new((r_in_ring * math.cos(2 * math.pi * k / seg_r), r_in_ring * math.sin(2 * math.pi * k / seg_r), hz_r)) for k in range(seg_r)]
            rb_in = [G.bm.verts.new((r_in_ring * math.cos(2 * math.pi * k / seg_r), r_in_ring * math.sin(2 * math.pi * k / seg_r), -hz_r)) for k in range(seg_r)]
            rf_out = [G.bm.verts.new((r_out_ring * math.cos(2 * math.pi * k / seg_r), r_out_ring * math.sin(2 * math.pi * k / seg_r), hz_r)) for k in range(seg_r)]
            rb_out = [G.bm.verts.new((r_out_ring * math.cos(2 * math.pi * k / seg_r), r_out_ring * math.sin(2 * math.pi * k / seg_r), -hz_r)) for k in range(seg_r)]
            for k in range(seg_r):
                j = (k + 1) % seg_r
                G.face([rf_in[k], rf_out[k], rf_out[j], rf_in[j]], "brass_gold")
                G.face([rb_out[k], rb_in[k], rb_in[j], rb_out[j]], "brass_gold")
                G.face([rf_out[k], rb_out[k], rb_out[j], rf_out[j]], "brass_gold")
                G.face([rb_in[k], rf_in[k], rf_in[j], rb_in[j]], "brass_warm")

            # 6 cánh hoa thị uốn cong đối xứng + 6 nan nhụy trong
            spoke_rad = max(0.036, (rim_in_m - hub_r_m) * 0.058)
            for s in range(6):
                ang_base = 2.0 * math.pi * s / 6.0
                # Nan nhụy thẳng nối moay-ơ ra vòng giữa
                p_h = (hub_r_m * 0.92 * math.cos(ang_base), hub_r_m * 0.92 * math.sin(ang_base), 0.0)
                p_m = (mid_r * math.cos(ang_base), mid_r * math.sin(ang_base), 0.0)
                G.beam(p_h, p_m, spoke_rad * 1.65, t * 0.62, "brass_gold")
                # Cặp cánh cung hoa thị tỏa từ đỉnh vòng giữa sang 2 bên vành ngoài
                for sgn in (-1.0, 1.0):
                    arc_pts = []
                    for ia in range(9):
                        u = ia / 8.0
                        rr = mid_r * 0.98 + (rim_in_m * 1.02 - mid_r * 0.98) * u
                        aa = ang_base + sgn * (0.06 + 0.46 * math.sin(u * math.pi * 0.62))
                        arc_pts.append((rr * math.cos(aa), rr * math.sin(aa), 0.0))
                    G.tube(arc_pts, spoke_rad * 0.95, 8, "brass_gold", cap=True)
        else:
            n_spokes = 8 if style == "spoked_8" else 6
            spoke_w = max(0.052, rim_in_m * 0.082)
            for s in range(n_spokes):
                ang = 2.0 * math.pi * s / n_spokes
                L_sp = rim_in_m * 1.02 - hub_r_m * 0.92
                rc = hub_r_m * 0.92 + L_sp * 0.5
                G.box(
                    (rc * math.cos(ang), rc * math.sin(ang), 0.0),
                    (L_sp, spoke_w, t * 0.62),
                    "brass_gold",
                    rz=ang,
                    c=min(0.016, spoke_w * 0.22),
                )

    # 3) Cặp chốt trục thép sáng & chân kính hồng ngọc (ruby arbor jewels) ở cả 2 mặt bánh răng
    arbor_r = max(0.045, hub_r_m * 0.44)
    G.lathe(
        Matrix(),
        [(0.01, -t * 0.80), (arbor_r, -t * 0.80), (arbor_r, t * 0.80), (0.01, t * 0.80)],
        20, "steel_bright", cap=True,
    )
    jewel_r = arbor_r * 0.68
    for sgn in (-1.0, 1.0):
        z_j = sgn * t * 0.81
        G.lathe(
            Matrix.Translation((0.0, 0.0, z_j)),
            [(0.005, -0.025 * t), (jewel_r, -0.015 * t), (jewel_r, 0.015 * t), (0.005, 0.035 * t)],
            16, "ruby", cap=True,
        )

    obj = G.build(ctx, f"CW_{gid}", parent, uv=1.1, smooth=False)
    obj.rotation_mode = "QUATERNION"
    return obj


def place_gear_at_angle(obj: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> Quaternion:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    q = rot.to_quaternion()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = q
    obj.location = Vector(center_m)
    return q


# ---------------- 2. Hộp Bệ Thép Xám Đen Tán Đinh Viền Đồng `2-manifold` & 3 Đường Ống Đồng Đỏ ----------------

def _add_rivet_spheres(G: rkp.Geo, points: list[tuple[float, float, float]], r: float = 0.052, mat: str = "brass_gold") -> None:
    """Đúc hàng đinh tán lục lăng vòm tròn `2-manifold` sạch nhẹ tam giác."""
    prof = [(0.004, -r * 0.35), (r, -r * 0.35), (r * 0.92, r * 0.25), (r * 0.55, r * 0.68), (0.004, r * 0.85)]
    for px, py, pz in points:
        G.lathe(Matrix.Translation((px, py, pz)), prof, 8, mat, cap=True)


def build_horological_chassis_and_pipes(ctx: rkp.Ctx, parent: bpy.types.Object) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Dựng khối vỏ hộp thép xám đen tán đinh viền đồng `CW_chassis_body` (`2-manifold` kín 100%, `0` giao cắt bánh răng),
    cầu thang 14 bậc mặt trước `CW_front_stair_14` (`2-manifold`), và 3 đường ống đồng đỏ uốn bậc + đai kẹp đồng."""
    G = rkp.Geo()

    # 1) Đế hộp thép toàn khối ở đáy z = -2.10 .. -1.66 m (`29.40 × 32.20 m`) + gờ viền đồng chân đế
    w_tot = X_MAX - X_MIN
    d_tot = Y_MAX - Y_MIN
    xc_mid = 0.5 * (X_MIN + X_MAX)
    yc_mid = 0.5 * (Y_MIN + Y_MAX)
    sq_base = [(X_MIN, Y_MIN), (X_MAX, Y_MIN), (X_MAX, Y_MAX), (X_MIN, Y_MAX)]
    G.prism(sq_base, Z_BOT_CW, Z_SILL_TOP, "gunmetal", top_mat="aged_bronze", side_mat="gunmetal")
    # Nẹp đồng chân đế 4 cạnh (tách 2 mm ngoài mặt hộp để 0 trùng mặt đồng phẳng)
    G.box((xc_mid, Y_MIN - 0.03, -1.86), (w_tot + 0.08, 0.06, 0.10), "brass_gold", c=0.012)
    G.box((X_MAX + 0.03, yc_mid, -1.86), (0.06, d_tot + 0.08, 0.10), "brass_gold", c=0.012)
    G.box((xc_mid, Y_MAX + 0.03, -1.86), (w_tot + 0.08, 0.06, 0.10), "brass_gold", c=0.012)
    G.box((X_MIN - 0.03, yc_mid, -1.86), (0.06, d_tot + 0.08, 0.10), "brass_gold", c=0.012)

    # 2) Mặt sàn Sân trên mở rộng (Upper Court Deck: z = 4.56 .. 5.00 m) — rộng rãi quanh gốc Cây Phong Đỏ & Bảo tháp!
    upper_poly = [
        (X_MIN, Y_MIN),
        (-4.75, Y_MIN),
        (-4.75, -9.55),
        (-0.85, -9.55),
        (-0.85, -6.90),
        (X_RIVER_IN, -4.55),
        (X_RIVER_IN, Y_MAX),
        (X_MIN, Y_MAX),
    ]
    G.prism(upper_poly, 4.56, Z_COURT, "gunmetal", top_mat="steel_deck", side_mat="gunmetal")
    # Dải nẹp đồng viền dưới dầm mặt sàn trên
    G.box((-9.375, Y_MIN - 0.025, 4.58), (9.26, 0.05, 0.09), "brass_gold", c=0.01)
    G.box((X_RIVER_IN + 0.025, 0.5 * (-4.55 + Y_MAX), 4.58), (0.05, Y_MAX - (-4.55) - 0.04, 0.09), "brass_gold", c=0.01)

    # 3) Mặt sàn Sân dưới (Lower Plaza Deck: z = 1.62 .. 2.00 m) — đóng kín hoàn toàn chữ L quanh chân cầu thang 14 bậc
    lower_poly = [
        (0.85, Y_MIN),
        (X_RIVER_IN, Y_MIN),
        (X_RIVER_IN, -4.55),
        (-0.85, -6.90),
        (-0.85, -9.55),
        (0.85, -9.55),
    ]
    G.prism(lower_poly, 1.62, Z_LOWER, "gunmetal", top_mat="steel_deck", side_mat="gunmetal")
    G.box((0.5 * (0.85 + X_RIVER_IN), Y_MIN - 0.025, 1.64), (X_RIVER_IN - 0.85, 0.05, 0.08), "brass_gold", c=0.01)

    # 4) Hệ vách thép đứng tán đinh liên hoàn giữa Sân trên và Sân dưới:
    #    (-4.75, -9.55) → (-0.85, -9.55) → (-0.85, -6.90) → (8.32, -4.55) (z = 2.00..4.56, đúng góc cột thép tán đinh cạnh cầu thang trong concept!)
    G.box((-2.80, -9.33, 3.28), (3.90, 0.44, 2.56), "gunmetal")
    G.box((-1.07, -8.225, 3.28), (0.44, 2.65, 2.56), "gunmetal")
    w3_a, w3_b = Vector((-0.85, -6.90)), Vector((X_RIVER_IN, -4.55))
    w3_u = (w3_b - w3_a).normalized()
    w3_in = Vector((-w3_u.y, w3_u.x))
    w3_poly = [
        (w3_a.x, w3_a.y),
        (w3_b.x, w3_b.y),
        (w3_b.x + w3_in.x * 0.44, w3_b.y + w3_in.y * 0.44),
        (w3_a.x + w3_in.x * 0.44, w3_a.y + w3_in.y * 0.44),
    ]
    G.prism(w3_poly, Z_LOWER, 4.56, "gunmetal")
    # Gân thép đứng tán đinh ở góc vuông (-0.85, -9.55)
    G.box((-0.88, -9.57, 3.50), (0.16, 0.06, 3.00), "gunmetal", c=0.01)
    _add_rivet_spheres(G, [(-0.88, -9.61, 2.35 + k * 0.46) for k in range(6)], r=0.044, mat="brass_gold")

    # 5) Vách hậu & cột khung Khoang máy sườn trước-trái:
    #    - Dưới Sân trên (x = -13.52..-4.75): cao tới trần z = 4.56
    #    - Dưới gầm Cầu thang 14 bậc & Sân dưới (x = -4.75..+5.85): CHỈ cao tới z = 1.62 để tuyệt đối KHÔNG trồi lên cắt ngang bậc cầu thang!
    G.box((-9.135, -11.35, 1.45), (8.77, 0.40, 6.20), "aged_bronze", c=0.015)
    G.box((0.55, -11.35, -0.02), (10.60, 0.40, 3.26), "aged_bronze", c=0.015)
    # Hộp đồng cơ khí treo phía trên bánh lớn bên trái (khớp chi tiết hộp đồng chữ nhật trên bánh răng trái trong concept!)
    G.box((-9.85, -12.35, 3.92), (3.10, 0.72, 1.18), "brass_warm", c=0.02)
    # Cột thép góc trước-trái (-14.0..-13.48) & hai trụ đứng mặt tiền khoang trái (x = -7.65 và x = -0.85)
    G.box((-13.74, -12.78, 1.45), (0.52, 2.44, 6.22), "gunmetal", c=0.02)
    G.box((-7.65, -13.80, 1.45), (0.40, 0.40, 6.22), "gunmetal", c=0.018)
    G.box((-0.85, -13.80, -0.02), (0.40, 0.40, 3.28), "gunmetal", c=0.018)
    # Vách lùi dưới sân dưới (đỡ 3 ống đồng ngang x = -0.65..+7.25, chừa hốc phải x = 7.35..9.35 cho bánh răng g_lower_plaza_peek!)
    G.box((3.30, -13.52, -0.02), (7.88, 0.36, 3.26), "gunmetal", c=0.018)
    G.box((8.48, -12.15, -0.02), (2.44, 0.36, 3.26), "aged_bronze", c=0.015)
    G.box((9.52, -13.10, -0.02), (0.40, 1.80, 3.26), "gunmetal", c=0.018)

    # Đòn giữ ổ trục ngang kiểu đồng hồ cổ mặt tiền khoang trái (từ tâm bánh lớn x = -9.92 sang cụm van ống đồng x = -6.72)
    G.beam((-10.05, -13.58, 1.98), (-6.65, -13.58, 1.05), 0.14, 0.34, "gunmetal")
    G.lathe(
        Matrix.Translation((-9.92, -13.66, 1.98)) @ Matrix.Rotation(math.pi / 2.0, 4, "X"),
        [(0.02, -0.09), (0.34, -0.09), (0.34, 0.09), (0.02, 0.09)],
        20, "brass_gold", cap=True,
    )
    G.lathe(
        Matrix.Translation((-6.72, -13.66, 1.05)) @ Matrix.Rotation(math.pi / 2.0, 4, "X"),
        [(0.02, -0.11), (0.38, -0.11), (0.38, 0.11), (0.02, 0.11)],
        20, "brass_gold", cap=True,
    )

    # 6) Má thép dốc sát mép trước cầu thang 14 bậc (y = -14.00..-13.45, x = -5.30..+0.86) + tấm bảng đồng tán đinh trên mặt dốc
    # Dựng lăng trụ XZ rồi đẩy theo Y để mặt nghiêng phẳng sắc cạnh 2-manifold
    cheek_xz = [(-5.30, 5.00), (-4.75, 5.00), (0.86, 2.00), (0.86, 1.48), (-0.15, 1.48), (-5.30, 4.24)]
    v_f = [G.bm.verts.new((px, -HALF, pz)) for px, pz in cheek_xz]
    v_b = [G.bm.verts.new((px, -13.45, pz)) for px, pz in cheek_xz]
    G.face(list(reversed(v_f)), "gunmetal")
    G.face(v_b, "gunmetal")
    for k in range(len(cheek_xz)):
        kn = (k + 1) % len(cheek_xz)
        G.face([v_f[k], v_f[kn], v_b[kn], v_b[k]], "steel_deck" if k == 1 else "gunmetal")
    # Tấm đồng chữ nhật ốp giữa má dốc cầu thang (đúng chi tiết tấm plaque đồng trơn không chữ trong crop_left_bay_pipes_stairs.png!)
    slope_ang = math.atan2(5.00 - 2.00, 0.86 - (-4.75))
    mid_sx, mid_sz = (-4.75 + 0.86) * 0.5, (5.00 + 2.00) * 0.5
    M_plaque = Matrix.Translation((mid_sx, -13.725, mid_sz + 0.03)) @ Matrix.Rotation(slope_ang, 4, "Y")
    G.box((0.0, 0.0, 0.0), (2.75, 0.42, 0.05), "brass_warm", c=0.008, M=M_plaque)

    # 7) Khoang máy sườn phải mở rộng (Right Gear Bay: x = 7.15..9.72, y = -4.55..+18.20, z = 0.35..4.56)
    rb_len_y = Y_MAX - (-4.55)
    rb_cy = 0.5 * (-4.55 + Y_MAX)
    G.box((8.43, rb_cy, -0.65), (2.56, rb_len_y, 2.00), "gunmetal", c=0.015)        # Sàn đặc dưới khoang phải (z = -1.65..+0.35)
    G.box((7.33, rb_cy - 0.22, 2.45), (0.36, rb_len_y - 0.54, 4.20), "aged_bronze", c=0.015)  # Vách hậu đồng cổ (x = 7.15..7.51)
    G.box((9.54, -4.30, 2.45), (0.38, 0.52, 4.20), "gunmetal", c=0.018)             # Trụ góc trước khoang phải
    G.box((8.44, Y_MAX - 0.40, 2.45), (2.58, 0.80, 4.20), "gunmetal", c=0.018)      # Vách khóa đuôi khoang phải
    # 3 trụ đồng đỏ chia 4 ô khoang máy phải nối dài (x = 9.55, cách mặt bánh răng >= 11 cm!)
    for py_col in (0.58, 7.35, 12.45):
        G.cyl(Matrix.Translation((9.55, py_col, 0.0)), 0.13, 0.13, 0.36, 4.55, 14, "copper_pipe")
        G.cyl(Matrix.Translation((9.55, py_col, 0.0)), 0.17, 0.17, 0.36, 0.54, 14, "brass_gold")
        G.cyl(Matrix.Translation((9.55, py_col, 0.0)), 0.17, 0.17, 4.37, 4.55, 14, "brass_gold")

    # 8) Hai mặt vách thép lưng sa bàn (-X và +Y) có khung pano đồng tán đinh lịch lãm khi xoay 360° QA4
    back_x_len = Y_MAX - (-12.40)
    back_x_cy = 0.5 * (-12.40 + Y_MAX)
    G.box((X_MIN + 0.22, back_x_cy, 1.45), (0.44, back_x_len, 6.22), "gunmetal", c=0.02)
    back_y_len = X_RIVER_IN - X_MIN
    back_y_cx = 0.5 * (X_MIN + X_RIVER_IN)
    G.box((back_y_cx, Y_MAX - 0.22, 1.45), (back_y_len, 0.44, 6.22), "gunmetal", c=0.02)
    for px_pan in (-10.2, -4.6, 1.0, 6.4):
        G.box((px_pan, Y_MAX + 0.02, 1.65), (4.6, 0.05, 3.8), "aged_bronze", c=0.012)
    for py_pan in (-5.5, 1.5, 8.5, 14.8):
        G.box((X_MIN - 0.02, py_pan, 1.65), (0.05, 5.2, 3.8), "aged_bronze", c=0.012)

    # 9) Lòng máng sông cơ khí mở rộng (x = 9.72..15.40, y = -14.00..+18.20):
    riv_w = X_MAX - X_RIVER_IN
    riv_cx = 0.5 * (X_RIVER_IN + X_MAX)
    G.box((riv_cx, yc_mid, -1.05), (riv_w, d_tot, 1.22), "gunmetal", c=0.015)        # Đáy máng z = -1.66..-0.44
    G.box((X_MAX - 0.19, -11.55, -0.26), (0.38, 4.90, 2.80), "gunmetal", c=0.018)    # Thành phải đoạn trước cầu (đỉnh z = 1.14)
    aft_len = Y_MAX - (-9.10)
    aft_cy = 0.5 * (-9.10 + Y_MAX)
    G.box((X_MAX - 0.19, aft_cy, -0.05), (0.38, aft_len, 3.22), "gunmetal", c=0.018) # Thành phải đoạn sau cầu (đỉnh z = 1.56)
    G.box((X_MAX - 0.19, -11.55, 1.16), (0.42, 4.92, 0.06), "brass_gold", c=0.01)
    G.box((X_MAX - 0.19, aft_cy, 1.58), (0.42, aft_len + 0.02, 0.06), "brass_gold", c=0.01)
    G.box((riv_cx - 0.19, Y_MAX - 0.19, 0.56), (riv_w - 0.38, 0.38, 2.00), "gunmetal", c=0.018)  # Thành khóa cuối sông (+Y)
    seam_rivets: list[tuple[float, float, float]] = []
    for y_seam in (-9.15, -4.60, 0.0, 4.60, 9.20, 13.80):
        z_top_s = 1.12 if y_seam < -9.0 else 1.54
        G.box((X_MAX + 0.02, y_seam, (-1.62 + z_top_s) * 0.5), (0.04, 0.22, z_top_s + 1.62), "steel_deck", c=0.008)
        for zr in (-1.20, -0.55, 0.10, 0.75, z_top_s - 0.18):
            if zr < z_top_s - 0.05:
                seam_rivets.append((X_MAX + 0.045, y_seam - 0.06, zr))
                seam_rivets.append((X_MAX + 0.045, y_seam + 0.06, zr))
    _add_rivet_spheres(G, seam_rivets, r=0.040, mat="brass_gold")

    # Cổ thép mặt trước sông khoét võng chữ U mềm mại (y = -14.00..-13.68) ôm trực tiếp lấy đầu mặt cắt sóng đồng
    n_u = 28
    uf_top, ub_top, uf_bot, ub_bot = [], [], [], []
    for iu in range(n_u + 1):
        tu = iu / n_u
        xu = X_RIVER_IN + ((X_MAX - 0.38) - X_RIVER_IN) * tu
        edge_h = 1.66 * (1.0 - tu) + 1.14 * tu
        dip = (1.0 - (2.0 * tu - 1.0) ** 2) ** 1.25
        zu = edge_h - (edge_h - (-0.28)) * dip
        uf_top.append(G.bm.verts.new((xu, Y_MIN, zu)))
        ub_top.append(G.bm.verts.new((xu, -13.68, zu)))
        uf_bot.append(G.bm.verts.new((xu, Y_MIN, -1.66)))
        ub_bot.append(G.bm.verts.new((xu, -13.68, -1.66)))
    for iu in range(n_u):
        G.face([uf_bot[iu], uf_bot[iu + 1], uf_top[iu + 1], uf_top[iu]], "gunmetal")
        G.face([ub_top[iu], ub_top[iu + 1], ub_bot[iu + 1], ub_bot[iu]], "gunmetal")
        G.face([uf_top[iu], ub_top[iu], ub_top[iu + 1], uf_top[iu + 1]], "brass_gold")
        G.face([ub_bot[iu], uf_bot[iu], uf_bot[iu + 1], ub_bot[iu + 1]], "gunmetal")
    G.face([uf_bot[0], uf_top[0], ub_top[0], ub_bot[0]], "gunmetal")
    G.face([ub_bot[-1], ub_top[-1], uf_top[-1], uf_bot[-1]], "gunmetal")
    G.box((riv_cx - 0.19, -13.45, -0.34), (riv_w - 0.42, 0.60, 0.20), "wave_brass", c=0.01)
    G.box((riv_cx - 0.19, Y_MAX - 0.55, -0.34), (riv_w - 0.42, 0.60, 0.20), "wave_brass", c=0.01)

    # 10) Đinh tán đồng vàng dọc toàn bộ các gờ dầm hộp thép
    rivets: list[tuple[float, float, float]] = []
    for k in range(30):
        ux = X_MIN + 0.5 + k * ((w_tot - 1.0) / 29.0)
        rivets.append((ux, Y_MIN - 0.01, -1.52))
        rivets.append((ux, Y_MAX + 0.01, -1.52))
    for k in range(33):
        uy = Y_MIN + 0.5 + k * ((d_tot - 1.0) / 32.0)
        rivets.append((X_MAX + 0.01, uy, -1.52))
        rivets.append((X_MIN - 0.01, uy, -1.52))
    for k in range(11):
        rivets.append((-13.6 + k * 0.82, Y_MIN - 0.01, 4.78))
    for k in range(12):
        rivets.append((1.1 + k * 0.76, Y_MIN - 0.01, 1.82))
    for k in range(27):
        rivets.append((X_RIVER_IN + 0.01, -4.3 + k * 0.84, 4.78))
    for k in range(24):
        yc = -8.8 + k * 1.14
        rivets.append((X_MAX + 0.01, yc, 1.56))
    for k in range(8):
        z_r = -1.35 + k * 0.82
        rivets.append((-13.74, Y_MIN - 0.01, z_r))
        rivets.append((-7.65, Y_MIN - 0.01, z_r))
    _add_rivet_spheres(G, rivets, r=0.048, mat="brass_gold")

    chassis_ob = G.build(ctx, "CW_chassis_body", parent, uv=0.45, smooth=False)

    # 11) Cầu thang chính 14 bậc đúc đặc `2-manifold` (`CW_front_stair_14`) + 2 thanh ray viền đồng dốc hai bên bậc
    Gs = rkp.Geo()
    n_st = 14
    st_x_top, st_x_bot = -4.75, 0.85
    st_y0, st_y1 = -13.42, -9.56
    dx_s = (st_x_bot - st_x_top) / n_st
    dz_s = (Z_COURT - Z_LOWER) / n_st
    for i in range(n_st):
        xa = st_x_top + i * dx_s
        xb = xa + dx_s - 0.012
        zt = Z_COURT - (i + 1) * dz_s + dz_s
        zb = Z_LOWER - 0.16
        Gs.box(((xa + xb) * 0.5, (st_y0 + st_y1) * 0.5, (zb + zt) * 0.5), (xb - xa, st_y1 - st_y0 - 0.18, zt - zb),
               "stair_tread", c=0.016)
    # 2 dầm ray đồng chạy dọc hai mép bậc thang 14 bậc (gọn sắc, không dựng tường nâu nhô cao che lối!)
    for yc_rail in (st_y0 + 0.06, st_y1 - 0.06):
        Gs.beam((st_x_top - 0.06, yc_rail, Z_COURT + 0.08), (st_x_bot + 0.06, yc_rail, Z_LOWER + 0.08), 0.14, 0.18, "brass_gold")
    stair_ob = Gs.build(ctx, "CW_front_stair_14", parent, uv=0.60, smooth=False)

    # 12) Hệ 3 đường ống đồng đỏ uốn bậc chạy nổi mặt trước + 2 ống đồng trên góc trái + đai kẹp đồng
    pipe_specs = [
        # (name, control_points, radius)
        ("CW_copper_pipe_0", [
            (-6.55, -13.62, 1.24), (-5.05, -13.62, 1.18), (-4.42, -13.62, 0.85),
            (-3.75, -13.62, -0.05), (-2.95, -13.62, -0.25), (-0.85, -13.62, -0.35),
            (6.85, -13.62, -0.58), (7.55, -13.30, -0.58),
        ], 0.135),
        ("CW_copper_pipe_1", [
            (-6.55, -13.76, 0.84), (-5.25, -13.76, 0.78), (-4.68, -13.76, 0.44),
            (-4.05, -13.76, -0.45), (-3.15, -13.76, -0.68), (-0.85, -13.76, -0.82),
            (6.75, -13.76, -1.06), (7.55, -13.38, -1.06),
        ], 0.135),
        ("CW_copper_pipe_2", [
            (-5.85, -13.50, 1.56), (-4.52, -13.50, 1.50), (-3.88, -13.50, 1.12),
            (-3.20, -13.50, 0.34), (-2.35, -13.50, 0.12), (-0.85, -13.50, 0.04),
            (6.85, -13.50, -0.14), (7.55, -13.22, -0.14),
        ], 0.125),
        ("CW_copper_pipe_top_0", [(-13.55, -12.95, 4.18), (-11.15, -12.95, 4.18)], 0.125),
        ("CW_copper_pipe_top_1", [(-13.55, -12.95, 3.74), (-11.15, -12.95, 3.74)], 0.125),
    ]
    for p_name, c_pts, p_rad in pipe_specs:
        # Nội suy mượt góc uốn cong bằng chia đoạn Catmull-Rom nhẹ
        Gp = rkp.Geo()
        pts_v = [Vector(p) for p in c_pts]
        smooth_pts: list[Vector] = []
        if len(pts_v) <= 2:
            smooth_pts = pts_v
        else:
            segs = len(pts_v) - 1
            for k in range(33):
                u = (k / 32.0) * segs
                idx = min(segs - 1, int(u))
                lt = u - idx
                p0 = pts_v[max(0, idx - 1)]
                p1, p2 = pts_v[idx], pts_v[idx + 1]
                p3 = pts_v[min(segs, idx + 2)]
                pt = 0.5 * ((2.0 * p1) + (-p0 + p2) * lt + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * lt * lt + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * lt * lt * lt)
                smooth_pts.append(pt)
        Gp.tube(smooth_pts, p_rad, 12, "copper_pipe", cap=True)
        Gp.build(ctx, p_name, parent, uv=1.0, smooth=True)

    # Vòng măng-sông đồng tiện tròn ôm riêng từng ống đồng + chân bắt vào vách thép (thay thanh dọc thô cũ!)
    collar_groups = [
        ((-5.15, -13.62, 1.19), (-5.15, -13.76, 0.79), (-4.62, -13.50, 1.50)),
        ((-2.65, -13.62, -0.27), (-2.85, -13.76, -0.71), (-2.15, -13.50, 0.10)),
        ((-0.35, -13.62, -0.37), (-0.35, -13.76, -0.84), (-0.35, -13.50, 0.02)),
        ((2.65, -13.62, -0.47), (2.65, -13.76, -0.95), (2.65, -13.50, -0.06)),
        ((5.15, -13.62, -0.56), (5.15, -13.76, -1.04), (5.15, -13.50, -0.13)),
    ]
    for ci, trio in enumerate(collar_groups):
        Gc = rkp.Geo()
        for px_c, py_c, pz_c in trio:
            Gc.lathe(
                Matrix.Translation((px_c, py_c, pz_c)) @ Matrix.Rotation(math.pi / 2.0, 4, "Y"),
                [(0.02, -0.10), (0.175, -0.10), (0.175, 0.10), (0.02, 0.10)],
                14, "brass_gold", cap=True,
            )
            Gc.beam((px_c, py_c, pz_c), (px_c, -13.38, pz_c), 0.10, 0.10, "gunmetal")
        Gc.build(ctx, f"CW_pipe_clamp_{ci}", parent, uv=1.0)

    return chassis_ob, stair_ob


# ---------------- 3. Bệ Bậc Thang Cơ Khí & Cầu Thang Phải Lên Bảo Tháp 5 Tầng ----------------

def build_pagoda_podium_and_right_stair(ctx: rkp.Ctx, parent: bpy.types.Object) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Dựng bệ bậc thang cơ khí thép-đồng `CW_pagoda_podium` (`2-manifold`) đỡ Bảo tháp 5 tầng tại `PAGODA_CW_C`
    và cầu thang nghi lễ bên phải `CW_pagoda_stair_right` (`2-manifold`) dẫn từ sân Cây Phong Đỏ lên thềm tháp."""
    px, py = PAGODA_CW_C
    Gp = rkp.Geo()
    # Khối bệ chính 2 tầng thép xám đen ốp pano đồng cổ + nẹp viền vàng đồng
    z_mid_pod = Z_COURT + (Z_PAGODA_CW - Z_COURT) * 0.68
    Gp.box((px + 0.35, py, (Z_COURT + z_mid_pod) * 0.5), (7.60, 4.90, z_mid_pod - Z_COURT), "gunmetal", c=0.03)
    Gp.box((px, py, (z_mid_pod + Z_PAGODA_CW) * 0.5), (6.10, 4.40, Z_PAGODA_CW - z_mid_pod), "aged_bronze", c=0.025)
    # Viền đồng đỉnh từng tầng (tách 2 cm khỏi mép để 0 trùng mặt)
    Gp.box((px + 0.35, py, z_mid_pod - 0.04), (7.72, 5.02, 0.10), "brass_gold", c=0.012)
    Gp.box((px, py, Z_PAGODA_CW - 0.05), (6.22, 4.52, 0.11), "brass_gold", c=0.012)
    podium_ob = Gp.build(ctx, "CW_pagoda_podium", parent, uv=0.55)

    # Cầu thang bên phải (15 bậc leo theo hướng -X từ x = +2.65 ở z = 5.00 lên x = -3.30 ở Z_PAGODA_CW dọc y = 13.08..15.52)
    Gs = rkp.Geo()
    n_steps = 15
    sx_bot, sx_top = 2.65, -3.30
    sy0, sy1 = 13.08, 15.52
    dx = (sx_bot - sx_top) / n_steps
    dz = (Z_PAGODA_CW - Z_COURT) / n_steps
    for i in range(n_steps):
        xb = sx_bot - i * dx
        xa = xb - dx + 0.012
        zt = Z_COURT + (i + 1) * dz
        Gs.box(((xa + xb) * 0.5, (sy0 + sy1) * 0.5, (Z_COURT + zt) * 0.5), (xb - xa, sy1 - sy0 - 0.22, zt - Z_COURT),
               "flag" if i % 2 == 0 else "steel_deck", c=0.018)
    # Vách má tam giác ốp đồng cổ phía trước thang (sau lưng Lầu chuông, đúng mảng tường chéo đồng nâu trong concept!)
    for yc_cheek, thick_y, mat_c in ((sy0 - 0.02, 0.20, "aged_bronze"), (sy1 + 0.02, 0.20, "gunmetal")):
        pts_xz = [(sx_bot + 0.12, Z_COURT), (sx_bot + 0.12, Z_COURT + 0.28), (sx_top, Z_PAGODA_CW + 0.26), (sx_top, Z_COURT)]
        vf = [Gs.bm.verts.new((x, yc_cheek - thick_y * 0.5, z)) for x, z in pts_xz]
        vb = [Gs.bm.verts.new((x, yc_cheek + thick_y * 0.5, z)) for x, z in pts_xz]
        Gs.face(list(reversed(vf)), mat_c)
        Gs.face(vb, mat_c)
        for k in range(4):
            kn = (k + 1) % 4
            Gs.face([vf[k], vf[kn], vb[kn], vb[k]], mat_c)
        Gs.beam((sx_bot + 0.14, yc_cheek, Z_COURT + 0.30), (sx_top - 0.04, yc_cheek, Z_PAGODA_CW + 0.28), 0.24, 0.10, "brass_gold")

    stair_r_ob = Gs.build(ctx, "CW_pagoda_stair_right", parent, uv=0.60)
    return podium_ob, stair_r_ob


# ---------------- 4. Kiến Trúc Đền Đài Kế Thừa Từ Bản Thật (Mở Shoji Lộ Bánh Hoa Thị) ----------------

def build_clockwork_haiden(ctx: rkp.Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """Bái điện Irimoya-Karahafu kế thừa 1:1 từ `real_parts.py`, mở các ô Shoji giữa ở cả mặt hồi `-Y` lẫn mặt chính `+X`
    kèm lõi đèn lồng ấm sáng bên trong để tôn bật các bánh răng hoa thị đồng vàng."""
    L, F, R = (Vector((*p, 0.0)) for p in (rkp.HAIDEN_L, rkp.HAIDEN_F, rkp.HAIDEN_R))
    B = L + R - F
    c = (L + F + R + B) / 4.0
    ux = (F - L).normalized()
    W, D = (R - F).length, (F - L).length
    rz = math.atan2(ux.x, -ux.y)
    DZ_H = -0.86
    hg = rkp.group(ctx, "KY_haiden", parent, location=(c.x, c.y, DZ_H), rz=rz)
    hw, hd = W / 2.0, D / 2.0
    bx, by = hw - 1.3, hd - 1.3
    z_ground_loc = Z_COURT - DZ_H  # 5.86 cục bộ = 5.00 thế giới

    # Bệ đá mỏng thanh thoát (cao 28 cm trên mặt sàn thép) + hàng chân cột kê sàn hiên engawa thoáng gầm đúng concept cơ khí!
    G = rkp.Geo()
    G.prism([(-hw - 0.12, -hd - 0.12), (hw + 0.12, -hd - 0.12), (hw + 0.12, hd + 0.12), (-hw - 0.12, hd + 0.12)],
            z_ground_loc - 0.08, z_ground_loc + 0.26, "stone", top_mat="flag")
    for px_p in [-hw + 0.22 + k * ((2.0 * hw - 0.44) / 6.0) for k in range(7)]:
        for py_p in (-hd + 0.22, -by, by, hd - 0.22):
            G.box((px_p, py_p, (z_ground_loc + 0.26 + 6.72) * 0.5), (0.18, 0.18, 6.72 - (z_ground_loc + 0.26)), "wood_black")
    G.build(ctx, "KY_haiden_stone_podium", hg, uv=0.6)

    G = rkp.Geo()
    nboard = int(D / 0.3)
    for k in range(nboard):
        y = -hd + (k + 0.5) * D / nboard
        G.box((0.0, y, 6.86), (W, D / nboard - 0.018, 0.12), "wood_brown")
    G.box((0.0, 0.0, 6.60), (W - 0.3, D - 0.3, 0.42), "wood_black")
    for s in (-1, 1):
        G.box((0.0, s * (hd - 0.06), 6.72), (W, 0.12, 0.30), "wood_black")
        G.box((s * (hw - 0.06), 0.0, 6.72), (0.12, D, 0.30), "wood_black")
    G.build(ctx, "KY_haiden_veranda_floor", hg, uv=0.7)

    # Sàn chiếu Tatami sáng ấm + trần gỗ + vách lồng đèn ấm sáng ở hậu cung tôn bật bánh răng hoa thị!
    G = rkp.Geo()
    tx, ty = 1.8, 0.9
    y = -by + 0.15
    row = 0
    while y + ty <= by - 0.1:
        x = -bx + 0.15 + (0.9 if row % 2 else 0.0)
        while x + tx <= bx - 0.1:
            G.box((x + tx / 2.0, y + ty / 2.0, rkp.Z_DECK + 0.03), (tx - 0.05, ty - 0.05, 0.05), "tatami")
            G.box((x + tx / 2.0, y + 0.03, rkp.Z_DECK + 0.035), (tx - 0.05, 0.05, 0.05), "wood_black")
            G.box((x + tx / 2.0, y + ty - 0.03, rkp.Z_DECK + 0.035), (tx - 0.05, 0.05, 0.05), "wood_black")
            x += tx
        y += ty
        row += 1
    G.box((0.0, 0.0, 10.75), (2.0 * bx, 2.0 * by, 0.08), "wood_brown")
    # Bình phong giấy sáng ấm phía sau 2 bánh răng hoa thị trong lòng điện (0 che khuất đường nhìn từ 2 mặt mở)
    G.box((0.6, 1.35, 8.45), (5.8, 0.10, 2.75), "warm_hall_glow")
    G.box((-1.35, 1.35, 8.45), (0.10, 3.8, 2.75), "warm_hall_glow")
    G.build(ctx, "KY_haiden_tatami_floor", hg, uv=0.8)

    # Hệ cột đen đai vàng (bỏ 1 cột giữa mặt hồi trái `ys[2]` để mở khung thông suốt khoe trọn bánh răng `CW_g_haiden_left`!)
    xs = [-bx + 2.0 * bx * k / 5.0 for k in range(6)]
    ys = [-by + 2.0 * by * k / 4.0 for k in range(5)]
    cols = [(x, -by) for x in xs] + [(x, by) for x in xs] + [(-bx, ys[1]), (-bx, ys[3])] + [(bx, y) for y in ys[1:-1]]
    G = rkp.Geo()
    for (x, y) in cols:
        M = Matrix.Translation((x, y, 0.0))
        G.cyl(M, 0.17, 0.17, rkp.Z_DECK, 11.0, 12, "wood_black")
        for z0, z1 in ((rkp.Z_DECK, rkp.Z_DECK + 0.22), (9.48, 9.62), (10.62, 10.78)):
            G.cyl(M, 0.195, 0.195, z0, z1, 12, "gold")
        G.box((x, y, 11.10), (0.50, 0.50, 0.20), "wood_black", c=0.02)
        G.box((x, y, 11.32), (0.80, 0.80, 0.22), "wood_black", c=0.02)
    for (p, q) in (((-bx, -by), (bx, -by)), ((-bx, by), (bx, by)), ((-bx, -by), (-bx, by)), ((bx, -by), (bx, by))):
        for z, h in ((9.55, 0.24), (10.85, 0.26)):
            G.beam((p[0], p[1], z), (q[0], q[1], z), 0.20, h, "wood_black")
        G.beam((p[0], p[1], 7.05), (q[0], q[1], 7.05), 0.18, 0.16, "wood_black")
        d = Vector((q[0] - p[0], q[1] - p[1], 0.0))
        mid = Vector(((p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0, 10.20))
        G.box(mid, (d.length if abs(d.x) > abs(d.y) else 0.06, 0.06 if abs(d.x) > abs(d.y) else d.length, 1.05), "plaster")
        for frac in ([k / 5.0 for k in range(1, 5)] if abs(d.x) > abs(d.y) else [k / 4.0 for k in range(1, 4)]):
            pt = Vector((p[0], p[1], 0.0)) + d * frac
            G.box((pt.x, pt.y, 10.20), (0.12, 0.12, 1.05), "wood_black")
            G.box((pt.x, pt.y, 11.15), (0.40, 0.40, 0.22), "gold")
    for k in range(int(2.0 * (hw + 1.5) / 0.32)):
        x = -hw - 1.5 + k * 0.32
        for s in (-1, 1):
            G.beam((x, s * (by + 0.2), 11.30), (x, s * (hd + 1.55), 11.55), 0.08, 0.10, "wood_brown")
    for k in range(int(2.0 * (hd + 1.5) / 0.32)):
        y = -hd - 1.5 + k * 0.32
        for s in (-1, 1):
            G.beam((s * (bx + 0.2), y, 11.30), (s * (hw + 1.55), y, 11.55), 0.08, 0.10, "wood_brown")
    G.build(ctx, "KY_haiden_frame", hg, uv=0.8)

    # Cửa Shoji có ván chân gỗ ấm (`koshita`) chuẩn kiến trúc Nhật trong crop_haiden_gears_torii.png:
    def shoji_with_dado(G_s: rkp.Geo, x0: float, x1: float, y_p: float, z0: float, z1: float) -> None:
        z_dado = z0 + 0.56
        G_s.box(((x0 + x1) * 0.5, y_p, (z0 + z_dado) * 0.5), (x1 - x0, 0.035, z_dado - z0), "wood_warm")
        rkp.shoji_panel(G_s, x0, x1, y_p, z_dado, z1, frame="wood_brown", n_v=3, n_h=5)
        for xp_f in (x0 + 0.03, x1 - 0.03):
            G_s.box((xp_f, y_p, (z0 + z_dado) * 0.5), (0.06, 0.07, z_dado - z0), "wood_brown")
        G_s.box(((x0 + x1) * 0.5, y_p, z0 + 0.03), (x1 - x0, 0.07, 0.06), "wood_brown")

    def add_bay(G_s: rkp.Geo, x0: float, x1: float, y_p: float, is_open: bool) -> None:
        if not is_open:
            mid_x = (x0 + x1) * 0.5
            shoji_with_dado(G_s, x0 + 0.16, mid_x + 0.02, y_p, rkp.Z_DECK + 0.10, 9.42)
            shoji_with_dado(G_s, mid_x - 0.02, x1 - 0.16, y_p + 0.05, rkp.Z_DECK + 0.10, 9.42)

    G = rkp.Geo()
    for k in range(5):
        add_bay(G, xs[k], xs[k + 1], -by, is_open=(k in (1, 2, 4)))
        add_bay(G, xs[k], xs[k + 1], by, is_open=False)
    G.build(ctx, "KY_haiden_shoji_long", hg, uv=0.8)

    G = rkp.Geo()
    for k in range(4):
        add_bay(G, ys[k], ys[k + 1], 0.0, is_open=(k in (1, 2)))
    G.build(ctx, "KY_haiden_shoji_left", hg, uv=0.8, location=(-bx, 0.0, 0.0), rz=-math.pi / 2.0)

    G = rkp.Geo()
    for k in range(4):
        add_bay(G, ys[k], ys[k + 1], 0.0, is_open=False)
    G.build(ctx, "KY_haiden_shoji_right", hg, uv=0.8, location=(bx, 0.0, 0.0), rz=math.pi / 2.0)

    # Lan can engawa + bậc gỗ trước + 2 cột hiên Karahafu (khớp chân xuống z_ground_loc)
    G = rkp.Geo()
    rail = [
        ((-hw + 0.12, -hd + 0.12), (-1.70, -hd + 0.12)),
        ((1.70, -hd + 0.12), (hw - 0.12, -hd + 0.12)),
        ((hw - 0.12, -hd + 0.12), (hw - 0.12, hd - 0.12)),
        ((hw - 0.12, hd - 0.12), (-hw + 0.12, hd - 0.12)),
        ((-hw + 0.12, hd - 0.12), (-hw + 0.12, -hd + 0.12)),
    ]
    for (p, q) in rail:
        d = Vector((q[0] - p[0], q[1] - p[1], 0.0))
        k = max(1, int(d.length / 1.0))
        for i in range(k + 1):
            pt = Vector((p[0], p[1], 0.0)) + d * (i / k)
            G.box((pt.x, pt.y, rkp.Z_DECK + 0.45), (0.10, 0.10, 0.90), "wood_black")
        for z, w in ((rkp.Z_DECK + 0.86, 0.10), (rkp.Z_DECK + 0.45, 0.06)):
            G.beam((p[0], p[1], z), (q[0], q[1], z), w, w, "wood_black")
        for pt in (p, q):
            G.lathe(Matrix.Translation((pt[0], pt[1], rkp.Z_DECK + 0.90)), [(0.07, 0.0), (0.09, 0.06), (0.05, 0.14), (0.0, 0.20)], 8, "gold")
    nst = 4
    for i in range(nst):
        z = rkp.Z_DECK - (rkp.Z_DECK - z_ground_loc) * (i + 1) / float(nst)
        y = -hd - 0.34 * (i + 0.5)
        G.box((0.0, y, z + 0.08), (3.20, 0.36, 0.12), "wood_brown")
    for s in (-1, 1):
        G.beam((s * 1.62, -hd, rkp.Z_DECK), (s * 1.62, -hd - 1.45, z_ground_loc), 0.12, 0.30, "wood_black")
        M = Matrix.Translation((s * 1.75, -6.35, 0.0))
        G.cyl(M, 0.16, 0.16, z_ground_loc, 10.25, 12, "wood_black")
        for z0, z1 in ((z_ground_loc, z_ground_loc + 0.20), (9.40, 9.55), (10.10, 10.25)):
            G.cyl(M, 0.18, 0.18, z0, z1, 12, "gold")
        G.box((s * 1.75, -6.35, z_ground_loc + 0.08), (0.48, 0.48, 0.16), "stone", c=0.03)
        G.beam((s * 1.75, -6.35, 9.90), (s * 1.75, -by, 9.90), 0.16, 0.22, "wood_black")
    G.tube([(x, -6.35, 9.95 + 0.25 * math.cos(math.pi * x / 4.4)) for x in [-2.0 + 4.0 * k / 12.0 for k in range(13)]], 0.13, 8, "wood_black")
    G.tube([(x, -6.46, 9.95 + 0.25 * math.cos(math.pi * x / 4.4) - 0.10) for x in [-2.0 + 4.0 * k / 12.0 for k in range(13)]], 0.035, 6, "gold")
    G.build(ctx, "KY_haiden_rails_steps", hg, uv=0.8)

    # Hệ mái ngói Nhật Irimoya + Chidori + Karahafu sắc nét từ _jp_roof_kit
    rm = [ctx.mats["roof_tile"], ctx.mats["roof_trim"], ctx.mats["gold"]]
    roof = rk.build_irimoya_roof(
        "KY_haiden_roof", width=W, depth=D, eave_z=rkp.Z_EAVE, ridge_z=rkp.Z_RIDGE, overhang=1.70,
        gable_frac=0.60, tile_pitch=0.40, onigawara_h=1.15, mats=rm, scene=ctx.scene,
    )
    roof.parent = hg
    chid = rk.build_irimoya_roof(
        "KY_haiden_chidori", width=6.4, depth=4.6, eave_z=13.6, ridge_z=17.2, overhang=0.40,
        gable_frac=0.95, break_frac=0.25, tile_pitch=0.40, onigawara_h=0.80, mats=rm, gables=(1,), scene=ctx.scene,
    )
    chid.location = (0.0, -(hd - 0.20), 0.0)
    chid.rotation_euler = (0.0, 0.0, -math.pi / 2.0)
    chid.parent = hg
    kara = rk.build_karahafu(
        "KY_haiden_karahafu", width=4.4, depth=3.4, eave_z=10.15, crest_z=12.35, overhang=0.35,
        tile_pitch=0.24, mats=rm, scene=ctx.scene,
    )
    kara.location = (0.0, -5.45, 0.0)
    kara.parent = hg
    for ob in (roof, chid, kara):
        rkp.uv_box(ob.data, 0.6)
    cws.add_haiden_roof_mechanisms(ctx, hg, W, D, rkp.Z_EAVE, rkp.Z_RIDGE, rkp.Geo)
    return hg


def build_clockwork_maple_and_boulders(ctx: rkp.Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """Cây Phong Đỏ Kyoto dựng mới 100% riêng cho Bản cơ khí (`_kyoto_clockwork_maple.py`), bỏ hoàn toàn cây của Bản thật."""
    return cwm.build_bespoke_clockwork_maple(ctx, parent, rkp.Geo, rkp.group)


# ---------------- 5. Sông Sóng Đồng 3 Lớp, Cầu Đỏ, Thuyền Gỗ Trống & Cơ Cấu Đòn/Cam Đồng ----------------

def build_brass_waves_bridge_and_boat(ctx: rkp.Ctx, root: bpy.types.Object, mon: bpy.types.Object) -> tuple[list[bpy.types.Object], bpy.types.Object]:
    """Dựng 3 dải sóng đồng vàng đánh bóng `2-manifold` (`CW_wave_layer_0..2`), Cầu gỗ cong sơn son (`KY_red_bridge_grp`),
    Thuyền gỗ trống (`KY_wooden_boat`) và cơ cấu đòn/cam đồng (`CW_boat_cam_linkage`) nối từ khoang máy phải đỡ thuyền."""
    # 1) 3 dải sóng đồng vàng đánh bóng xếp khít liền mạch dọc lòng sông mở rộng (`6 mm` khe cơ khí tinh xảo, 2-manifold kín 100%, không giao cắt!)
    x_centers = (X_RIVER_IN + 0.90, X_RIVER_IN + 2.65, X_RIVER_IN + 4.40)
    w_strip = 1.744
    y0, y1 = -13.48, Y_MAX - 0.52
    n_y = 112
    waves: list[bpy.types.Object] = []
    for idx, xc in enumerate(x_centers):
        Gw = rkp.Geo()
        xl, xr = xc - w_strip * 0.5, xc + w_strip * 0.5
        top_l, top_r, bot_l, bot_r = [], [], [], []
        for iy in range(n_y + 1):
            u = iy / n_y
            py = y0 + u * (y1 - y0)
            # Mặt sóng đồng lượn ngang mượt mà liền tấm như dải lụa đồng vàng trong `grid_right_bay_waves.png`!
            pz_l = 0.98 + 0.21 * math.sin(py * 1.82 + xl * 0.18) + 0.035 * math.cos(py * 0.85 - xl * 0.12)
            pz_r = 0.98 + 0.21 * math.sin(py * 1.82 + xr * 0.18) + 0.035 * math.cos(py * 0.85 - xr * 0.12)
            top_l.append(Gw.bm.verts.new((xl, py, pz_l)))
            top_r.append(Gw.bm.verts.new((xr, py, pz_r)))
            bot_l.append(Gw.bm.verts.new((xl, py, -0.34)))
            bot_r.append(Gw.bm.verts.new((xr, py, -0.34)))
        for iy in range(n_y):
            Gw.face([top_l[iy], top_r[iy], top_r[iy + 1], top_l[iy + 1]], "wave_brass")
            Gw.face([bot_r[iy], bot_l[iy], bot_l[iy + 1], bot_r[iy + 1]], "wave_brass")
            Gw.face([bot_l[iy], top_l[iy], top_l[iy + 1], bot_l[iy + 1]], "wave_brass")
            Gw.face([top_r[iy], bot_r[iy], bot_r[iy + 1], top_r[iy + 1]], "wave_brass")
        Gw.face([bot_l[0], bot_r[0], top_r[0], top_l[0]], "wave_brass")
        Gw.face([top_l[-1], top_r[-1], bot_r[-1], bot_l[-1]], "wave_brass")
        w_ob = Gw.build(ctx, f"CW_wave_layer_{idx}", root, uv=0.25, smooth=True)
        # Giữ cạnh mặt cắt phẳng sắc nét
        for poly in w_ob.data.polygons[-2:]:
            poly.use_smooth = False
        waves.append(w_ob)

    # 2) Cầu gỗ cong sơn son (taiko-bashi) bắc qua sông sóng đồng chính giữa trục Torii
    bg = rkp.group(ctx, "KY_red_bridge_grp", mon)
    Lb = BRIDGE_CW_X1 - BRIDGE_CW_X0
    zf = lambda t: Z_LOWER + (1.78 - Z_LOWER) * t + 0.96 * math.sin(math.pi * t)  # noqa: E731
    xf = lambda t: BRIDGE_CW_X0 + Lb * t  # noqa: E731
    Gb = rkp.Geo()
    nb = 24
    for i in range(nb):
        t0, t1 = i / nb, (i + 0.88) / nb
        a, b = Vector((xf(t0), BRIDGE_CW_Y, zf(t0))), Vector((xf(t1), BRIDGE_CW_Y, zf(t1)))
        c = (a + b) * 0.5
        ang = math.atan2(b.z - a.z, b.x - a.x)
        Gb.box((0.0, 0.0, 0.0), ((b - a).length, 1.68, 0.08), "wood_brown", M=Matrix.Translation(c) @ Matrix.Rotation(-ang, 4, "Y"))
    Gb.build(ctx, "KY_bridge_planks", bg, uv=0.8)

    Gf = rkp.Geo()
    ts = [i / 36.0 for i in range(37)]
    for side in (-0.86, 0.86):
        Gf.tube([(xf(t), BRIDGE_CW_Y + side, zf(t) - 0.14) for t in ts], 0.11, 6, "vermilion")
        Gf.tube([(xf(t), BRIDGE_CW_Y + side, zf(t) + 0.90) for t in ts], 0.06, 8, "vermilion")
        Gf.tube([(xf(t), BRIDGE_CW_Y + side, zf(t) + 0.45) for t in ts], 0.035, 6, "vermilion")
        for k in range(9):
            t = k / 8.0
            p = Vector((xf(t), BRIDGE_CW_Y + side, zf(t)))
            Gf.box((p.x, p.y, p.z + 0.46), (0.12, 0.12, 0.96), "vermilion", c=0.015)
            if k in (0, 8):
                Gf.lathe(
                    Matrix.Translation((p.x, p.y, p.z + 0.94)),
                    [(0.09, 0.0), (0.11, 0.08), (0.07, 0.18), (0.10, 0.26), (0.05, 0.36), (0.005, 0.44)],
                    10, "brass_gold",
                )
    Gf.build(ctx, "KY_bridge_frame", bg, uv=0.8)

    # 3) Thuyền gỗ mui yakatabune TRỐNG thanh thoát (`7.40 m`) đặt trên khung đòn/cam đồng cơ khí (`CW_boat_cam_linkage`)
    boat_grp = rkp.group(ctx, "KY_wooden_boat", root, location=(BOAT_CW_C[0], BOAT_CW_C[1], Z_BOAT_BASE), rz=0.0)
    Gh = rkp.Geo()
    secs = []
    for i in range(15):
        t = i / 14.0
        y = -3.72 + 7.44 * t
        w = 0.84 * (1.0 - (2.0 * t - 1.0) ** 4) + 0.11
        lift = 0.50 * max(0.0, (abs(2.0 * t - 1.0) - 0.52) / 0.48) ** 1.85
        secs.append([(-w * 0.72, y, lift), (-w, y, 0.56 + lift * 1.18), (w, y, 0.56 + lift * 1.18), (w * 0.72, y, lift)])
    rings = [[Gh.bm.verts.new(p) for p in s] for s in secs]
    for ra, rb in zip(rings, rings[1:]):
        for k in (0, 2, 3):
            kn = (k + 1) % 4
            Gh.face([ra[k], ra[kn], rb[kn], rb[k]], "wood_warm")
    Gh.face([rings[0][k] for k in (0, 1, 2, 3)], "wood_warm")
    Gh.face([rings[-1][k] for k in (3, 2, 1, 0)], "wood_warm")
    for side in (-1, 1):
        Gh.tube(
            [(side * (0.84 * (1.0 - (2.0 * (i / 14.0) - 1.0) ** 4) + 0.11), -3.72 + 7.44 * i / 14.0,
              0.59 + 0.58 * max(0.0, (abs(2.0 * i / 14.0 - 1.0) - 0.52) / 0.48) ** 1.85) for i in range(15)],
            0.052, 6, "brass_warm",
        )
    # Khuyên đồng & dây neo mũi trước (-Y) như `grid_right_bay_waves.png` (`u = 900..930, v = 528..568`)
    Gh.tube([(0.0, -3.70, 1.04), (-0.42, -4.15, 0.52), (-0.82, -4.65, 0.08)], 0.026, 6, "straw")
    Gh.box((0.0, 0.0, 0.20), (1.36, 4.85, 0.06), "wood_brown", c=0.008)
    for yr in (-1.60, 0.0, 1.60):
        Gh.box((0.0, yr, 0.44), (1.64, 0.26, 0.055), "wood_warm", c=0.008)
    for x in (-0.74, 0.74):
        for y in (-1.45, 1.45):
            Gh.box((x, y, 1.05), (0.075, 0.075, 1.02), "wood_black")
    for side in (-1, 1):
        for y_gable in (-1.75, 1.75):
            Gh.beam((side * 0.98, y_gable, 1.48), (0.0, y_gable, 1.80), 0.055, 0.055, "gunmetal")
        for k_rf, y in enumerate([-1.70 + 0.136 * k for k in range(26)]):
            Gh.beam((side * 1.00, y, 1.46), (0.0, y, 1.82), 0.12, 0.045, "gunmetal" if k_rf % 2 == 0 else "copper_pipe")
    Gh.box((0.0, 0.0, 1.84), (0.16, 3.60, 0.10), "brass_gold", c=0.015)
    # Chân vịt mũi khoan đồng vàng gắn sau lái thuyền cơ khí!
    cws.add_helical_auger_drill(
        Gh, Matrix.Translation((0.0, 3.65, 0.52)) @ Matrix.Rotation(-math.pi * 0.5, 4, "X"),
        length=0.95, r_core=0.065, r_flute=0.085, n_turns=4.5, n_slices=28, seg=14,
        mat_flute="brass_gold", mat_core="steel_bright", gear_node_fracs=(0.18,),
    )
    Gh.build(ctx, "KY_boat_hull", boat_grp, uv=0.8)

    # Cơ cấu đòn cam thép-đồng đỡ thuyền (`CW_boat_cam_linkage`: gối đỡ gầm thuyền + 2 đòn cam vươn từ khoang máy phải + trụ dẫn hướng đồng sau lái)
    Gl = rkp.Geo()
    dx_bay = (X_RIVER_IN - 0.17) - BOAT_CW_C[0]
    Gl.box((0.0, 0.0, -0.10), (1.10, 3.60, 0.16), "gunmetal", c=0.015)
    for y_arm in (-1.65, 1.25):
        Gl.beam((dx_bay, y_arm - 1.15, 0.45), (-0.42, y_arm, -0.05), 0.16, 0.20, "gunmetal")
        Gl.beam((dx_bay + 0.35, y_arm - 0.85, 0.62), (-0.25, y_arm, 0.05), 0.10, 0.12, "brass_gold")
        Gl.lathe(
            Matrix.Translation((-0.42, y_arm, -0.05)) @ Matrix.Rotation(math.pi / 2.0, 4, "Y"),
            [(0.01, -0.14), (0.18, -0.14), (0.18, 0.14), (0.01, 0.14)],
            16, "brass_gold", cap=True,
        )
    # Cọc cam đồng trụ đứng sát mũi sau thuyền (đúng chi tiết trụ đồng nhỏ ở mũi/lái thuyền trong crop_right_bay_waves_boat.png!)
    Gl.cyl(Matrix.Translation((0.15, 3.62, 0.0)), 0.13, 0.13, -0.35, 0.95, 14, "brass_gold")
    Gl.beam((-0.10, 3.15, 0.62), (0.15, 3.62, 0.72), 0.10, 0.10, "brass_warm")
    Gl.build(ctx, "CW_boat_cam_linkage", boat_grp, uv=0.9)

    return waves, boat_grp


# ---------------- 6. Con Lắc Đồng Hồ, Cổng Torii, Chozuya, Lầu Chuông, Bảo Tháp & Rặng Trúc Đồng ----------------

def build_pendulum(ctx: rkp.Ctx, parent: bpy.types.Object, pivot_m: tuple[float, float, float]) -> bpy.types.Object:
    """Con lắc đồng hồ treo tại `pivot_m` trong khoang máy trước-trái (gốc toạ độ cục bộ đặt ngay tại `pivot_m` để quay chuẩn!)."""
    p_grp = rkp.group(ctx, "CW_pendulum", parent, location=pivot_m, rz=0.0)
    p_grp.rotation_mode = "QUATERNION"
    G = rkp.Geo()
    length = 2.35
    G.box((0.0, 0.0, -length * 0.5), (0.07, 0.05, length), "steel_bright", c=0.008)
    G.lathe(
        Matrix.Translation((0.0, 0.0, -length)) @ Matrix.Rotation(math.pi / 2.0, 4, "X"),
        [(0.01, -0.11), (0.30, -0.09), (0.44, 0.0), (0.30, 0.09), (0.01, 0.11)],
        24, "brass_gold", cap=True,
    )
    G.lathe(
        Matrix.Rotation(math.pi / 2.0, 4, "X"),
        [(0.01, -0.09), (0.15, -0.09), (0.15, 0.09), (0.01, 0.09)],
        18, "brass_gold", cap=True,
    )
    for sgn in (-1.0, 1.0):
        G.beam((0.0, 0.0, -0.04), (sgn * 0.36, 0.0, -0.26), 0.05, 0.07, "steel_bright")
        G.box((sgn * 0.37, 0.0, -0.32), (0.06, 0.06, 0.14), "ruby", c=0.008)
    G.build(ctx, "CW_pendulum_mesh", p_grp, uv=1.0)
    return p_grp


def build_remaining_precinct(ctx: rkp.Ctx, root: bpy.types.Object, mon: bpy.types.Object) -> list[tuple[bpy.types.Object, int]]:
    """Dựng Cổng Torii + 3 Đèn Toro, Thủy đình Chozuya tuabin đồng, Lầu chuông đỉnh mũi khoan,
    Bảo tháp 5 tầng bánh răng hành tinh xoay ngược chiều, Rặng trúc mũi khoan vít xoắn & Lối đá Sandō."""
    orig = (rkp.TORII_LEGS, rkp.TOROS, rkp.CHOZUYA_C, rkp.BELFRY_C, rkp.PAGODA_C, rkp.Z_PAGODA)
    z_spinners: list[tuple[bpy.types.Object, int]] = []
    try:
        rkp.TORII_LEGS = TORII_CW_LEGS
        rkp.TOROS = TOROS_CW
        rkp.CHOZUYA_C = CHOZUYA_CW_C
        rkp.BELFRY_C = BELFRY_CW_C
        rkp.PAGODA_C = PAGODA_CW_C
        rkp.Z_PAGODA = Z_PAGODA_CW

        Gt_up = rkp.Geo()
        Gt_up.box((-9.5, -10.5, Z_COURT - 0.05), (9.0, 7.0, 0.10), "steel_deck")
        up_tmp = Gt_up.build(ctx, "_tmp_up_gnd", mon)
        Gt_lo = rkp.Geo()
        Gt_lo.box((5.2, -9.5, Z_LOWER - 0.05), (9.4, 9.0, 0.10), "steel_deck")
        lo_tmp = Gt_lo.build(ctx, "_tmp_lo_gnd", mon)
        rkp.add_ground(ctx, up_tmp, lo_tmp)

        rkp.build_torii_and_toro(ctx, mon)
        toro0 = bpy.data.objects.get("KY_toro_lantern_0")
        if toro0 is not None:
            toro0.location = (TOROS_CW[0][0], TOROS_CW[0][1], Z_COURT - 0.04)
            toro0.scale = (1.32, 1.32, 1.32)

        cws.build_clockwork_chozuya(ctx, mon, CHOZUYA_CW_C, Z_COURT, rkp.Geo, rkp.group)
        cws.build_clockwork_belfry(ctx, mon, BELFRY_CW_C, Z_COURT, rkp.Geo, rkp.group, rk, rkp.uv_box)
        z_spinners.extend(cws.build_clockwork_pagoda(ctx, mon, PAGODA_CW_C, Z_PAGODA_CW, rkp.Geo, rkp.group, rk, rkp.uv_box))
        z_spinners.extend(cws.build_clockwork_auger_bamboo_grove(ctx, root, mon, Z_COURT, rkp.Geo, rkp.group))

        bpy.data.objects.remove(up_tmp, do_unlink=True)
        bpy.data.objects.remove(lo_tmp, do_unlink=True)
        ctx.ground.clear()
        ctx._bvh = None
    finally:
        rkp.TORII_LEGS, rkp.TOROS, rkp.CHOZUYA_C, rkp.BELFRY_C, rkp.PAGODA_C, rkp.Z_PAGODA = orig

    # Lối lát đá phiến xám đen chỉnh chu (Sandō) ở sân dưới (qua Torii ra Cầu đỏ) & sân trên (từ bậc Bái điện ra Chozuya và chân thang Tháp)
    Gs = rkp.Geo()
    rng_s = random.Random(42)
    # Lối đá sân dưới từ chân cầu thang 14 bậc qua cổng Torii tới đầu Cầu đỏ
    y_cur = -12.6
    while y_cur < -6.6:
        hy = rng_s.uniform(0.46, 0.72)
        x_cur = 1.25
        while x_cur < X_RIVER_IN - 0.35:
            wx = rng_s.uniform(0.52, 0.92)
            cx, cy = x_cur + wx * 0.5, y_cur + hy * 0.5
            x_cur += wx
            if any(math.hypot(cx - tx, cy - ty) < 0.62 for tx, ty in TORII_CW_LEGS):
                continue
            if any(math.hypot(cx - lx, cy - ly) < 0.60 for lx, ly in TOROS_CW[1:]):
                continue
            if abs(cy - BRIDGE_CW_Y) > 2.35 and cx > 7.4:
                continue
            Gs.box((cx, cy, Z_LOWER + 0.025), (wx - 0.06, hy - 0.06, 0.08), "flag", rz=rng_s.uniform(-0.03, 0.03), c=0.02)
        y_cur += hy

    # Lối đá phiến phẳng sân trên trước bậc Bái điện → Chozuya → chân cầu thang phải lên Bảo tháp (0 đá lơ lửng!)
    upper_paths = [
        [(-0.75, 0.55), (4.05, 0.55)],
        [(2.55, 0.55), (2.55, 12.85)],
    ]
    for path in upper_paths:
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            L_seg = math.hypot(bx - ax, by - ay)
            ang = math.atan2(by - ay, bx - ax)
            steps = max(1, int(L_seg / 0.65))
            for i in range(steps + 1):
                t = i / steps
                px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                for side in (-0.42, 0.42):
                    ox, oy = -math.sin(ang) * side, math.cos(ang) * side
                    Gs.box((px + ox, py + oy, Z_COURT + 0.025), (0.58, 0.76, 0.07), "flag", rz=ang, c=0.02)
    Gs.build(ctx, "KY_stepping_stones", mon, uv=0.65)
    return z_spinners


# ---------------- 7. Diễn Hoạt Vòng Lặp `idle` Khóa Khít 0 Giật & Báo Cáo Kiểm Định `.qa.json` ----------------

def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    pendulum_ob: bpy.types.Object,
    wave_objs: list[bpy.types.Object],
    boat_ob: bpy.types.Object,
    z_spinners: list[tuple[bpy.types.Object, int]] = (),
) -> int:
    """Nướng duy nhất clip `idle` (8,0s @ 24fps = 192 khung, `f = 0..192`) khóa khít tuyệt đối vị trí + góc quay tại `f = 0` và `f = 192`."""
    fps = int(spec.get("fps", 24))
    dur = float(spec.get("idle_duration_sec", 8.0))
    n_frames = int(round(dur * fps))
    osc_map = {o["part"]: o for o in spec.get("oscillations", [])}

    anim_targets: list[bpy.types.Object] = list(gear_objs.values()) + [pendulum_ob, *wave_objs, boat_ob] + [ob for ob, _ in z_spinners]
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

    for f in range(n_frames + 1):
        u = f / float(n_frames)  # u = 0.0 tại f=0, u = 1.0 tại f=n_frames

        # 1) Mọi bánh răng quay tốc độ góc đều với số vòng nguyên `turns_per_idle`
        for g in spec["gears"]:
            gid = g["id"]
            ob = gear_objs[gid]
            ang = float(g.get("phase_deg", 0.0)) + float(g["turns_per_idle"]) * 360.0 * u
            q = place_gear_at_angle(ob, tuple(g["center_m"]), tuple(g["axis"]), ang)
            if gid in prev_quat and prev_quat[gid].dot(q) < 0.0:
                q = Quaternion((-q.w, -q.x, -q.y, -q.z))
                ob.rotation_quaternion = q
            prev_quat[gid] = q.copy()
            ob.keyframe_insert("rotation_quaternion", frame=f)

        # 2) Con lắc đung đưa điều hòa chẵn chu kỳ quanh trục Y cục bộ
        p_spec = osc_map["CW_pendulum"]
        p_phi = 2.0 * math.pi * int(p_spec["cycles_per_idle"]) * u + float(p_spec.get("phase_rad", 0.0))
        p_ang = math.radians(float(p_spec["amplitude_deg"]) * math.sin(p_phi))
        qp = Quaternion(Vector(p_spec["axis"]).normalized(), p_ang)
        if "CW_pendulum" in prev_quat and prev_quat["CW_pendulum"].dot(qp) < 0.0:
            qp = Quaternion((-qp.w, -qp.x, -qp.y, -qp.z))
        prev_quat["CW_pendulum"] = qp.copy()
        pendulum_ob.rotation_quaternion = qp
        pendulum_ob.keyframe_insert("rotation_quaternion", frame=f)

        # 3) 3 lớp sóng đồng trượt dọc Y xen kẽ & nhấp nhô nhẹ theo Z
        for wi, w_ob in enumerate(wave_objs):
            ws = osc_map[f"CW_wave_layer_{wi}"]
            w_phi = 2.0 * math.pi * int(ws["cycles_per_idle"]) * u + float(ws.get("phase_rad", 0.0))
            # Dùng (sin(phi) - sin(phi0)) hoặc sin thuần rồi trừ offset tại u=0?
            # Không! sin(2π·k·0 + phase) == sin(2π·k·1 + phase) CHÍNH XÁC 100% về cả vị trí lẫn vận tốc!
            dy = float(ws["amp_y_m"]) * math.sin(w_phi)
            dz = float(ws.get("amp_z_m", 0.04)) * math.cos(w_phi)
            base_w = wave_base_loc[wi]
            if f == n_frames:
                # Khóa bit-exact bằng f = 0 tránh sai số dấu phẩy động 1e-16 của 2*pi
                phi0 = float(ws.get("phase_rad", 0.0))
                dy = float(ws["amp_y_m"]) * math.sin(phi0)
                dz = float(ws.get("amp_z_m", 0.04)) * math.cos(phi0)
            w_ob.location = Vector((base_w.x, base_w.y + dy, base_w.z + dz))
            w_ob.keyframe_insert("location", frame=f)

        # 4) Thuyền gỗ trống nhún êm & chao mũi nhẹ theo nhịp sóng
        bs = osc_map["KY_wooden_boat"]
        b_phi = 2.0 * math.pi * int(bs["cycles_per_idle"]) * u + float(bs.get("phase_rad", 0.0))
        if f == n_frames:
            b_phi = float(bs.get("phase_rad", 0.0))
        b_dz = float(bs["amp_z_m"]) * math.sin(b_phi)
        b_pitch = math.radians(float(bs.get("pitch_deg", 1.6)) * math.cos(b_phi))
        boat_ob.location = Vector((boat_base_loc.x, boat_base_loc.y, boat_base_loc.z + b_dz))
        qb = Quaternion(Vector((1.0, 0.0, 0.0)), b_pitch)
        if "KY_wooden_boat" in prev_quat and prev_quat["KY_wooden_boat"].dot(qb) < 0.0:
            qb = Quaternion((-qb.w, -qb.x, -qb.y, -qb.z))
        prev_quat["KY_wooden_boat"] = qb.copy()
        boat_ob.rotation_quaternion = qb
        boat_ob.keyframe_insert("location", frame=f)
        boat_ob.keyframe_insert("rotation_quaternion", frame=f)

        # 5) 7 Cây trúc mũi khoan vít xoắn, 5 tầng Bảo tháp Karakuri & Mũi khoan thiên văn Sorin xoay mượt quanh trục Z
        for sp_ob, sp_turns in z_spinners:
            sp_key = sp_ob.name
            sp_rad = math.radians(float(sp_turns) * 360.0 * u)
            qs = Quaternion(Vector((0.0, 0.0, 1.0)), sp_rad)
            if sp_key in prev_quat and prev_quat[sp_key].dot(qs) < 0.0:
                qs = Quaternion((-qs.w, -qs.x, -qs.y, -qs.z))
            prev_quat[sp_key] = qs.copy()
            sp_ob.rotation_quaternion = qs
            sp_ob.keyframe_insert("rotation_quaternion", frame=f)

    # Đặt toàn bộ F-Curve sang nội suy LINEAR để vòng quay tốc độ hằng số mượt tuyệt đối, không chững đầu-cuối!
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

    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = n_frames
    bpy.context.scene.render.fps = fps
    bpy.context.scene.frame_set(0)
    return len(anim_targets)


def _build_qa_report(scene: bpy.types.Scene, gear_objs: dict[str, bpy.types.Object], tris: int) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_chassis_body",
        "CW_front_stair_14",
        "CW_pagoda_podium",
        "CW_pagoda_stair_right",
        "CW_wave_layer_0",
        "CW_wave_layer_1",
        "CW_wave_layer_2",
        "KY_maple_root_core",
        "KY_maple_trunk_solid",
        "KY_maple_boulder_cluster",
    )
    closed: dict[str, dict] = {}
    for nm in solids_check:
        ob = by_name.get(nm)
        if ob is None:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        closed[nm] = {
            "verts": len(bm.verts),
            "faces": len(bm.faces),
            "open_edges": sum(1 for e in bm.edges if e.is_boundary),
            "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
        }
        bm.free()

    open_gears: list[str] = []
    for gid, gob in gear_objs.items():
        bm = bmesh.new()
        bm.from_mesh(gob.data)
        oe = sum(1 for e in bm.edges if e.is_boundary)
        nme = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        if oe != 0 or nme != 0:
            open_gears.append(f"CW_{gid}:open={oe},non_manifold={nme}")

    def single_bvh(ob: bpy.types.Object) -> BVHTree:
        mw = ob.matrix_world
        vs = [mw @ v.co for v in ob.data.vertices]
        ps = [list(p.vertices) for p in ob.data.polygons]
        return BVHTree.FromPolygons(vs, ps)

    wall_bvhs = {
        nm: single_bvh(by_name[nm])
        for nm in ("CW_chassis_body", "CW_front_stair_14", "CW_pagoda_podium")
        if nm in by_name
    }
    gear_wall_overlaps: list[str] = []
    for gid, gob in gear_objs.items():
        gb = single_bvh(gob)
        for wnm, wb in wall_bvhs.items():
            ov = gb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}:{len(ov)}")

    # Kiểm 36 góc phương vị 360° quanh gốc Cây Phong Đỏ trên sàn thép Z_COURT = 5.00 m
    maple_objs = [by_name[k] for k in ("KY_maple_root_core", "KY_maple_boulder_cluster", "KY_maple_trunk_solid") if k in by_name]
    m_bvh = rkp._make_bvh_from_objects(maple_objs)
    cx, cy = MAPLE_CW_C
    gap_sectors: list[str] = []
    sector_min_z = [99.0] * 36
    for k in ("KY_maple_root_core", "KY_maple_boulder_cluster", "KY_maple_trunk_solid"):
        ob = by_name.get(k)
        if ob is None:
            continue
        mw = ob.matrix_world
        for v in ob.data.vertices:
            wv = mw @ v.co
            si = int(((math.atan2(wv.y - cy, wv.x - cx) + math.pi) / (2.0 * math.pi)) * 36) % 36
            sector_min_z[si] = min(sector_min_z[si], wv.z)
    for si in range(36):
        ang = -math.pi + 2.0 * math.pi * (si + 0.5) / 36.0
        dx, dy = math.cos(ang), math.sin(ang)
        if sector_min_z[si] > Z_COURT - 0.06:
            gap_sectors.append(f"foot_high_{round(math.degrees(ang))}_z={sector_min_z[si]:.3f}")
            continue
        orig = Vector((cx + dx * 4.5, cy + dy * 4.5, Z_COURT + 0.04))
        hit, _, _, dist = m_bvh.ray_cast(orig, Vector((-dx, -dy, 0.0)), 4.5)
        if hit is None or dist > 3.6:
            gap_sectors.append(f"ray_miss_{round(math.degrees(ang))}")

    return {
        "triangles": tris,
        "gears_count": len(gear_objs),
        "closed": closed,
        "open_gears": open_gears,
        "gear_wall_overlaps": gear_wall_overlaps,
        "maple_max_foot_z": round(max(sector_min_z), 4),
        "maple_360_gap_sectors": gap_sectors,
    }


def export_horological_idle_glb(slug: str, mech_path: Path, out_glb: Path) -> None:
    """Điểm vào chính từ `assemble_mechanism_glb.py`: dựng trọn cảnh Bản cơ khí E3 + nướng clip `idle` + xuất `.glb` & `.qa.json`."""
    spec = json.loads(mech_path.read_text(encoding="utf-8"))
    out_glb = out_glb.resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    own_tmp_baked = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(out_glb.parent)))
    kit.MODELS_OUT_DIR = out_glb.parent
    kit.BAKED_DIR = own_tmp_baked
    try:
        scene, t0 = kit.init_blender_optix_scene(f"CLOCKWORK HOROLOGICAL IDLE — {slug}")
        ctx = rkp.Ctx(scene, build_horological_materials())
        root = kit.create_part_empty(scene, "CW_root")
        mon = rkp.group(ctx, "CW_monument", root)

        # 1. Hộp bệ thép xám đen tán đinh viền đồng + cầu thang 14 bậc trước + 3 ống đồng đỏ uốn bậc
        build_horological_chassis_and_pipes(ctx, mon)

        # 2. Bệ bậc thang cơ khí + cầu thang phải dẫn lên Bảo tháp 5 tầng
        build_pagoda_podium_and_right_stair(ctx, mon)

        # 3. Kiến trúc đền đài siêu cơ khí (Bái điện mái giáp + hộp số sống nóc + mũi khoan, Chozuya tuabin, Lầu chuông mũi khoan, Bảo tháp 5 tầng xoay, Rặng trúc mũi khoan xoay, Phong Đỏ)
        build_clockwork_haiden(ctx, mon)
        z_spinners = build_remaining_precinct(ctx, root, mon)
        build_clockwork_maple_and_boulders(ctx, mon)

        # 4. Sông sóng đồng 3 lớp + Cầu gỗ cong sơn son + Thuyền cơ khí trên cơ cấu đòn/cam đồng
        wave_objs, boat_ob = build_brass_waves_bridge_and_boat(ctx, root, mon)

        # 5. Đúc 33 bánh răng đồng vàng dày dặn (3 khoang máy + 5 tầng tháp + hệ mái) + trụ trục thép sáng + con lắc đồng hồ
        gear_objs: dict[str, bpy.types.Object] = {}
        G_shafts = rkp.Geo()
        for g in spec["gears"]:
            gob = build_horological_gear(ctx, g, root)
            place_gear_at_angle(gob, tuple(g["center_m"]), tuple(g["axis"]), float(g.get("phase_deg", 0.0)))
            gear_objs[g["id"]] = gob
            # Trục thép ngắn đỡ phía sau bánh răng vào vách hậu (không đâm xuyên vách!)
            c_v = Vector(g["center_m"])
            ax_v = Vector(g["axis"]).normalized()
            half_t = float(g.get("thickness_mm", 260.0)) * MM * 0.5
            if g["zone"] == "left_bay":
                G_shafts.beam(c_v + Vector((0.0, half_t * 0.8, 0.0)), Vector((c_v.x, -11.50, c_v.z)), 0.14, 0.14, "steel_bright")
            elif g["zone"] == "right_bay":
                G_shafts.beam(Vector((7.50, c_v.y, c_v.z)), c_v - Vector((half_t * 0.8, 0.0, 0.0)), 0.14, 0.14, "steel_bright")
            elif g["zone"] in ("haiden", "roof_mech"):
                G_shafts.beam(c_v - ax_v * 0.36, c_v + ax_v * 0.36, 0.12, 0.12, "brass_warm")
        G_shafts.build(ctx, "CW_gear_arbors", mon, uv=1.0)

        piv_pend = tuple(next(o["pivot_m"] for o in spec["oscillations"] if o["part"] == "CW_pendulum"))
        pendulum_ob = build_pendulum(ctx, root, piv_pend)

        # 6. Kiểm vật liệu PBR + ngân sách tam giác + kiểm định hình học .qa.json tại frame 0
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
            raise RuntimeError(f"Vượt ngân sách 900.000 tam giác cho Bản cơ khí: {tris}")

        qa_report = _build_qa_report(scene, gear_objs, tris)

        # 7. Nướng clip `idle` mượt mà khóa khít đầu–cuối
        n_anim = _bake_seamless_idle_clip(spec, gear_objs, pendulum_ob, wave_objs, boat_ob, z_spinners=z_spinners)

        # 8. Xuất .glb (JPEG + Draco, NLA_TRACKS) + lưu .qa.json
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
            f"=== [HOROLOGICAL IDLE] {slug}: {len(gear_objs)} bánh răng, {n_anim} node chuyển động, "
            f"{tris} tam giác → {out_glb} ({out_glb.stat().st_size / 1048576:.2f} MB) trong {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(own_tmp_baked, ignore_errors=True)
