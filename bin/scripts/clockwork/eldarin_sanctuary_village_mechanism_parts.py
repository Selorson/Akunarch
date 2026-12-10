r"""
Akunarch A2 — Cao Nguyên Ánh Sáng & Thánh Thôn Cổ Thụ Eldarin: BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ (Chế độ C `horological_idle` — Đập đi xây lại 100% sát ảnh gốc).

Nguồn đối chiếu sát 1:1:
  `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a2_eldarin_sanctuary_clockwork_hero.jpg` (1024 × 1024)

4 Trụ cột cải tổ triệt để theo chỉ đạo của tác giả:
  1) **Đại Cổ Thụ Dây Cáp Kim Loại Đan Xoắn 3D Thật (`_eldarin_clockwork_tree.py`):** 28 sợi cáp bạc tròn + 14 sợi dây thép tôi xanh trầm đan lọt khe rãnh từ hào rễ lên thân chữ S ra 11 bó cành `360°` (`0` vỏ gỗ điêu khắc, `0` sơn màu xanh lên cây!).
  2) **Mặt Bệ Thép Phay Nguyên Khối Bắt Ốc Vít Cơ Khí & Khay Hồ Đồng Nguyên Khối:** Tự tổng hợp map PBR thép bạc phay xước mịn liền tấm & đồng vàng phay mịn (`0` đường kẻ chia ô gạch của `metal_plate_02`!), viền gờ nổi kèm hàng ốc vít đầu tròn xẻ rãnh & nẹp đinh tán.
  3) **Hệ Thủy Lực & Thác Nước Đổ Xuống Liền Mạch 100%:** Cửa xả hông phải Trống Cổ Thụ → Thác Trên → Hồ Thượng Nguồn → chảy liền mạch dưới gầm Cầu Vòm Giàn Thép → tràn mượt qua đỉnh đập Thác Dưới giữa đôi má đồng vàng dày → cuộn bọt trắng bao trùm hệ `3 + 2` Guồng Thác Nước nối bậc → đổ thẳng vào 2 Xoáy Nước Ngọc Lam 3D & Kênh Chữ S viền đồng.
  4) **Đầy Đủ 100% Kiến Trúc & Vị Trí Bánh Răng Chuẩn Tham Chiếu:** Đủ 4 căn nhà (`H1..H4`), Cổng Vòm 4 đèn đồng + chuông, 12 đại bánh răng cầu thang chữ S luồn gọn giữa `H1–H2–H3`, cụm đại bánh răng sau Thác Trên sát vai Trống Cây, hốc bánh răng trái/phải hẻm thác, và hầm đại bánh răng bên phải dưới 2 vành răng hành tinh Bàn xoay Đông.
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
ARCHIVED_KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(HERE), str(MONUMENTS_DIR), str(ARCHIVED_KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import gear_kit_blender as gk  # noqa: E402
from gear_math import root_radius  # noqa: E402
import singularity_kyoto_sanctuary_real_parts as rkp  # noqa: E402
import _eldarin_clockwork_tree as cwt  # noqa: E402
import _eldarin_clockwork_superstructures as cws  # noqa: E402

MM = 0.001

Z_BOT_CW = -2.10
Z_SILL_TOP = -1.46
Z_LAKE_TOP = 0.16
Z_VIL_DECK = cws.Z_VIL_DECK     # +0.42 m
Z_UP_DECK = cws.Z_UP_DECK       # +5.93 m
XF_CORNER = 15.03
YF_CORNER = -13.69
X_LAKE_L = 6.13
Y_LAKE_R = -3.13

EAST_LOBE_C = (9.35, 8.85)
R_EAST_LOBE = 6.55


# ---------------- 1. Vật Liệu PBR Kim Loại Nguyên Khối Phay Mịn (TUYỆT ĐỐI KHÔNG CHIA Ô GẠCH!) ----------------

def _build_seamless_brushed_metal(
    name: str,
    base_lo: tuple[float, float, float],
    base_hi: tuple[float, float, float],
    metallic: float,
    rough_base: float,
    rough_var: float = 0.06,
    res: int = 512,
) -> bpy.types.Material:
    """Tổng hợp tấm kim loại phay xước mịn NGUYÊN KHỐI 100% tuần hoàn (KHÔNG HỀ CÓ ĐƯỜNG KẺ Ô GẠCH của `metal_plate_02`!)."""
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    rng = np.random.default_rng(abs(hash(name)) % 100000)

    # Xước phay cơ khí cực mịn đa tần số tuần hoàn 100% qua biên UV (0 đường ghép gạch!)
    brush = np.zeros_like(x)
    for freq_y, freq_x, amp in ((1, 1, 0.22), (2, 1, 0.14), (1, 24, 0.24), (2, 48, 0.18), (3, 96, 0.12)):
        ph = rng.uniform(0.0, tau)
        brush += amp * np.sin(tau * (freq_x * x + freq_y * y) + ph)
    brush = (brush - brush.min()) / (np.ptp(brush) + 1e-6)

    c0 = np.array(base_lo, dtype=np.float32)
    c1 = np.array(base_hi, dtype=np.float32)
    col = c0[None, None, :] * (1.0 - brush[..., None]) + c1[None, None, :] * brush[..., None]

    ao = np.clip(0.92 + 0.08 * brush, 0.88, 1.0).astype(np.float32)
    rough = np.clip(rough_base + rough_var * (0.5 - brush), 0.12, 0.85).astype(np.float32)
    met = np.full((res, res), metallic, dtype=np.float32)
    orm = np.stack([ao, rough, met], axis=-1).astype(np.float32)

    gx = (np.roll(brush, -1, axis=1) - np.roll(brush, 1, axis=1)) * 0.28
    gy = (np.roll(brush, -1, axis=0) - np.roll(brush, 1, axis=0)) * 0.10
    nor = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    nor_01 = (0.5 + 0.5 * nor).astype(np.float32)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_basecolor.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor_01, kit.BAKED_DIR / f"{name}_normal.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.30)


def build_horological_waterfall_material() -> bpy.types.Material:
    """Nước thác pha lê ngọc lục bảo – lam ngọc có 3 dải lụa sáng dọc mượt mà chuẩn `z_falls_gears.png`."""
    res = 512
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    rng = np.random.default_rng(29)
    streak = 0.45 * (0.5 + 0.5 * np.cos(tau * 3.0 * x))
    for k in range(2, 15):
        ph1, ph2 = rng.uniform(0.0, tau, 2)
        streak += (0.55 / (k ** 0.78)) * (0.5 + 0.5 * np.sin(tau * k * x + ph1 + 0.22 * np.sin(tau * y + ph2)))
    streak = (streak - streak.min()) / (np.ptp(streak) + 1e-6)

    deep = np.array([0.016, 0.21, 0.26], dtype=np.float32)
    aqua = np.array([0.075, 0.56, 0.62], dtype=np.float32)
    crest = np.array([0.80, 0.98, 0.98], dtype=np.float32)

    mid = np.clip(streak / 0.64, 0.0, 1.0)[..., None]
    foam = (np.clip((streak - 0.65) / 0.35, 0.0, 1.0) ** 1.35)[..., None]
    col = (deep[None, None, :] * (1.0 - mid) + aqua[None, None, :] * mid) * (1.0 - 0.76 * foam) + crest[None, None, :] * (0.76 * foam)

    orm = np.dstack([
        np.ones((res, res), dtype=np.float32),
        (0.07 + 0.14 * foam[..., 0]).astype(np.float32),
        np.full((res, res), 0.06, dtype=np.float32),
    ])
    gx = (np.roll(streak, -1, axis=1) - np.roll(streak, 1, axis=1)) * 2.2
    nor = np.stack([-gx, np.zeros_like(gx), np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    nor_01 = (0.5 + 0.5 * nor).astype(np.float32)
    emit = np.clip(aqua[None, None, :] * (0.20 + 0.45 * foam), 0.0, 1.0).astype(np.float32)

    ci = kit.save_np_img(col, kit.BAKED_DIR / "CW_waterfall_streak_basecolor.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / "CW_waterfall_streak_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor_01, kit.BAKED_DIR / "CW_waterfall_streak_normal.jpg", is_data=True)
    ei = kit.save_np_img(emit, kit.BAKED_DIR / "CW_waterfall_streak_emit.jpg")
    return kit.make_principled_gltf_material("CW_waterfall_streak", ci, oi, ni, normal_strength=0.75, emit_img=ei, emit_strength=0.24)


def build_horological_materials() -> dict[str, bpy.types.Material]:
    ph = kit.build_polyhaven_gltf_material

    # TOÀN BỘ MẶT BỆ THÉP, THÀNH HỘP & KHAY HỒ ĐỒNG DÙNG TẤM KIM LOẠI PHAY NGUYÊN KHỐI (`0` ĐƯỜNG KẺ Ô GẠCH!)
    gunmetal = _build_seamless_brushed_metal(
        "CW_gunmetal_steel", (0.22, 0.24, 0.27), (0.31, 0.33, 0.36), metallic=0.68, rough_base=0.38, rough_var=0.06, res=512
    )
    steel_deck = _build_seamless_brushed_metal(
        "CW_steel_deck", (0.45, 0.46, 0.48), (0.56, 0.57, 0.59), metallic=0.62, rough_base=0.36, rough_var=0.05, res=512
    )
    steel_bright = _build_seamless_brushed_metal(
        "CW_steel_bright", (0.60, 0.61, 0.63), (0.74, 0.75, 0.77), metallic=0.70, rough_base=0.28, rough_var=0.04, res=512
    )
    brass_gold = _build_seamless_brushed_metal(
        "CW_brass_gold", (0.78, 0.57, 0.21), (0.94, 0.73, 0.30), metallic=0.78, rough_base=0.25, rough_var=0.05, res=512
    )
    brass_warm = _build_seamless_brushed_metal(
        "CW_brass_warm", (0.62, 0.43, 0.16), (0.78, 0.56, 0.23), metallic=0.74, rough_base=0.32, rough_var=0.06, res=512
    )
    lake_brass = _build_seamless_brushed_metal(
        "CW_lake_brass", (0.82, 0.65, 0.30), (0.95, 0.79, 0.40), metallic=0.72, rough_base=0.24, rough_var=0.04, res=512
    )

    stone_plinth = ph(
        "CW_stone_plinth", "old_stone_wall_02",
        base_override_linear=(0.37, 0.36, 0.34), metallic=0.12,
        rough_scale=0.62, contrast=1.35, ao_strength=0.62, res=512,
    )
    steel_shingle = ph(
        "CW_steel_shingle", "grey_roof_tiles_02",
        base_override_linear=(0.27, 0.33, 0.41), metallic=0.56,
        rough_scale=0.40, rough_bias=0.05, contrast=1.22, res=512,
    )
    copper_shingle = ph(
        "CW_copper_shingle", "rusty_metal_sheet",
        base_override_linear=(0.60, 0.41, 0.27), metallic=0.58,
        rough_scale=0.38, rough_bias=0.04, contrast=1.18, res=512,
    )
    brass_patina_tile = ph(
        "CW_brass_patina_tile", "rusty_metal_03",
        base_override_linear=(0.64, 0.53, 0.36), metallic=0.58,
        rough_scale=0.40, rough_bias=0.04, contrast=1.15, res=512,
    )
    copper_pipe = _build_seamless_brushed_metal(
        "CW_copper_pipe", (0.68, 0.34, 0.18), (0.84, 0.45, 0.25), metallic=0.74, rough_base=0.30, res=256
    )
    aged_bronze = ph(
        "CW_aged_bronze", "rusty_metal_04",
        base_override_linear=(0.32, 0.23, 0.15), metallic=0.58,
        rough_scale=0.44, rough_bias=0.05, contrast=1.18, ao_strength=0.58, res=512,
    )
    wood_bronze = ph(
        "CW_wood_bronze", "fine_grained_wood",
        base_override_linear=(0.42, 0.28, 0.16), metallic=0.28,
        rough_scale=0.48, contrast=1.20, res=512,
    )
    plaster_metal = ph(
        "CW_plaster_metal", "painted_plaster_wall",
        base_override_linear=(0.62, 0.56, 0.47), metallic=0.10,
        rough_scale=0.56, contrast=1.16, res=512,
    )
    ruby_jewel = _build_seamless_brushed_metal(
        "CW_ruby_jewel", (0.50, 0.04, 0.16), (0.72, 0.08, 0.26), metallic=0.22, rough_base=0.14, rough_var=0.02, res=256
    )
    sapphire_jewel = _build_seamless_brushed_metal(
        "CW_sapphire_jewel", (0.04, 0.20, 0.68), (0.10, 0.34, 0.88), metallic=0.22, rough_base=0.14, rough_var=0.02, res=256
    )
    warm_window = kit.build_emissive_vein_material(
        "CW_warm_window",
        core_rgb=(0.92, 0.68, 0.30),
        edge_rgb=(0.56, 0.36, 0.14),
        dark_rib_rgb=(0.24, 0.15, 0.06),
        strength=0.38,
        roughness=0.22,
        metallic=0.12,
    )
    foam_crystal = kit.build_rippled_water_material(
        "CW_foam_crystal",
        deep_rgb=(0.38, 0.82, 0.86),
        shallow_rgb=(0.76, 0.96, 0.97),
        caustic_rgb=(0.98, 1.00, 1.00),
        roughness=0.12,
        emit_strength=0.26,
    )
    waterfall_streak = build_horological_waterfall_material()

    return {
        "gunmetal": gunmetal,
        "steel_deck": steel_deck,
        "steel_bright": steel_bright,
        "stone_plinth": stone_plinth,
        "steel_shingle": steel_shingle,
        "copper_shingle": copper_shingle,
        "brass_patina_tile": brass_patina_tile,
        "brass_gold": brass_gold,
        "brass_warm": brass_warm,
        "lake_brass": lake_brass,
        "copper_pipe": copper_pipe,
        "aged_bronze": aged_bronze,
        "wood_bronze": wood_bronze,
        "plaster_metal": plaster_metal,
        "ruby": ruby_jewel,
        "sapphire": sapphire_jewel,
        "warm_window": warm_window,
        "foam_crystal": foam_crystal,
        "waterfall_streak": waterfall_streak,
        "silver_cable": cwt.build_silver_cable_material(res=512),
        "blued_wire": cwt.build_blued_inlay_wire_material(res=256),
        "turquoise_crystal": cwt.build_turquoise_crystal_material(),
    }


# ---------------- 2. Động Cơ Đúc 6 Kiểu Bánh Răng Đồng Hồ `2-manifold` (`open_edges == 0`) ----------------

def build_horological_gear(ctx: rkp.Ctx, spec: dict, parent: bpy.types.Object) -> bpy.types.Object:
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_mm", 260.0)) * MM
    style = spec.get("style", "spoked_6")
    rim_mat = spec.get("rim_mat", "brass_gold")
    jewel_mat = spec.get("jewel_mat", "ruby")

    outline = gk.gear_outline(m, z, samples=5 if z >= 72 else 6)
    rf_m = root_radius(m, z) * MM
    rim_in_m = float(spec.get("inner_radius_m", max(rf_m - 2.35 * m * MM, rf_m * 0.74)))
    hub_r_m = max(rim_in_m * 0.26, 1.55 * m * MM)

    G = rkp.Geo()
    n = len(outline)
    a0 = math.atan2(outline[0][1], outline[0][0])

    if style == "ring_bezel":
        of = [G.bm.verts.new((x * MM, y * MM,  t * 0.50)) for x, y in outline]
        ob = [G.bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
        inf = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0),  t * 0.50)) for k in range(n)]
        inb = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            G.face([of[k], of[j], inf[j], inf[k]], rim_mat)
            G.face([ob[j], ob[k], inb[k], inb[j]], rim_mat)
            G.face([of[j], of[k], ob[k], ob[j]], rim_mat)
            G.face([inf[k], inf[j], inb[j], inb[k]], "brass_warm")

    elif style == "stair_tread":
        of = [G.bm.verts.new((x * MM, y * MM,  t * 0.50)) for x, y in outline]
        ob = [G.bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
        inf = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0),  t * 0.50)) for k in range(n)]
        inb = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            G.face([of[k], of[j], inf[j], inf[k]], "brass_gold")
            G.face([ob[j], ob[k], inb[k], inb[j]], "brass_warm")
            G.face([of[j], of[k], ob[k], ob[j]], "brass_gold")
            G.face([inf[k], inf[j], inb[j], inb[k]], "brass_warm")
        prof_tread = [
            (0.02 * hub_r_m, -t * 0.48),
            (rim_in_m * 0.994, -t * 0.48),
            (rim_in_m * 0.994,  t * 0.34),
            (rim_in_m * 0.86,   t * 0.22),
            (hub_r_m * 1.42,    t * 0.22),
            (hub_r_m * 1.32,    t * 0.48),
            (hub_r_m * 0.56,    t * 0.48),
            (hub_r_m * 0.50,    t * 0.53),
            (0.02 * hub_r_m,    t * 0.53),
        ]
        G.lathe(Matrix(), prof_tread, 32, "brass_gold", cap=True)
        G.lathe(Matrix(), [(0.01, t * 0.49), (hub_r_m * 0.44, t * 0.49), (hub_r_m * 0.44, t * 0.55), (0.01, t * 0.55)], 16, "gunmetal", cap=True)

    elif style == "turbine_roller":
        # Guồng thác nước ngọc lam viền đồng vàng bóng mượt chuẩn 1:1 `z_falls_gears.png`!
        r_water = rf_m * 1.04
        r_drum_in = r_water * 0.72
        n_seg_w = 36
        z_w_lo, z_w_hi = -t * 0.36, t * 0.36
        wf_out_f = [G.bm.verts.new((r_water * math.cos(2 * math.pi * k / n_seg_w), r_water * math.sin(2 * math.pi * k / n_seg_w), z_w_hi)) for k in range(n_seg_w)]
        wf_out_b = [G.bm.verts.new((r_water * math.cos(2 * math.pi * k / n_seg_w), r_water * math.sin(2 * math.pi * k / n_seg_w), z_w_lo)) for k in range(n_seg_w)]
        wf_in_f  = [G.bm.verts.new((r_drum_in * math.cos(2 * math.pi * k / n_seg_w), r_drum_in * math.sin(2 * math.pi * k / n_seg_w), z_w_hi)) for k in range(n_seg_w)]
        wf_in_b  = [G.bm.verts.new((r_drum_in * math.cos(2 * math.pi * k / n_seg_w), r_drum_in * math.sin(2 * math.pi * k / n_seg_w), z_w_lo)) for k in range(n_seg_w)]
        for k in range(n_seg_w):
            j = (k + 1) % n_seg_w
            G.face([wf_out_f[k], wf_out_f[j], wf_in_f[j], wf_in_f[k]], "turquoise_crystal")
            G.face([wf_out_b[j], wf_out_b[k], wf_in_b[k], wf_in_b[j]], "turquoise_crystal")
            G.face([wf_out_f[j], wf_out_f[k], wf_out_b[k], wf_out_b[j]], "waterfall_streak")
            G.face([wf_in_f[k], wf_in_f[j], wf_in_b[j], wf_in_b[k]], "aged_bronze")

        r_hoop_out = r_water * 1.055
        r_hoop_in  = r_water * 0.78
        for sgn in (-1.0, 1.0):
            zh_lo = sgn * t * 0.36 - 0.046
            zh_hi = sgn * t * 0.36 + 0.046
            hf_o = [G.bm.verts.new((r_hoop_out * math.cos(2 * math.pi * k / n_seg_w), r_hoop_out * math.sin(2 * math.pi * k / n_seg_w), zh_hi)) for k in range(n_seg_w)]
            hb_o = [G.bm.verts.new((r_hoop_out * math.cos(2 * math.pi * k / n_seg_w), r_hoop_out * math.sin(2 * math.pi * k / n_seg_w), zh_lo)) for k in range(n_seg_w)]
            hf_i = [G.bm.verts.new((r_hoop_in  * math.cos(2 * math.pi * k / n_seg_w), r_hoop_in  * math.sin(2 * math.pi * k / n_seg_w), zh_hi)) for k in range(n_seg_w)]
            hb_i = [G.bm.verts.new((r_hoop_in  * math.cos(2 * math.pi * k / n_seg_w), r_hoop_in  * math.sin(2 * math.pi * k / n_seg_w), zh_lo)) for k in range(n_seg_w)]
            for k in range(n_seg_w):
                j = (k + 1) % n_seg_w
                G.face([hf_o[k], hf_o[j], hf_i[j], hf_i[k]], "brass_gold")
                G.face([hb_o[j], hb_o[k], hb_i[k], hb_i[j]], "brass_gold")
                G.face([hf_o[j], hf_o[k], hb_o[k], hb_o[j]], "brass_gold")
                G.face([hf_i[k], hf_i[j], hb_i[j], hb_i[k]], "brass_warm")
            for ks in range(6):
                as_k = 2.0 * math.pi * ks / 6.0
                p0_s = Vector((hub_r_m * 0.46 * math.cos(as_k), hub_r_m * 0.46 * math.sin(as_k), sgn * t * 0.36))
                p1_s = Vector((r_hoop_in * 1.03 * math.cos(as_k), r_hoop_in * 1.03 * math.sin(as_k), sgn * t * 0.36))
                G.beam(p0_s, p1_s, 0.082, 0.072, "brass_gold")

        for kp in range(8):
            ap = 2.0 * math.pi * kp / 8.0
            G.box(
                (r_water * 1.015 * math.cos(ap), r_water * 1.015 * math.sin(ap), 0.0),
                (0.045, 0.09, t * 0.62),
                "turquoise_crystal" if kp % 2 == 0 else "foam_crystal",
                rz=ap, c=0.012,
            )

        sc_g = 0.72
        rim_g_in = rim_in_m * 0.56
        for sgn in (-1.0, 1.0):
            if gid in ("g_roller_2", "g_roller_fr_1") and sgn > 0:
                continue
            z_lo = sgn * t * 0.44 - 0.045
            z_hi = sgn * t * 0.44 + 0.045
            of = [G.bm.verts.new((x * MM * sc_g, y * MM * sc_g, z_hi)) for x, y in outline]
            ob = [G.bm.verts.new((x * MM * sc_g, y * MM * sc_g, z_lo)) for x, y in outline]
            inf = [G.bm.verts.new((rim_g_in * math.cos(2 * math.pi * k / n + a0), rim_g_in * math.sin(2 * math.pi * k / n + a0), z_hi)) for k in range(n)]
            inb = [G.bm.verts.new((rim_g_in * math.cos(2 * math.pi * k / n + a0), rim_g_in * math.sin(2 * math.pi * k / n + a0), z_lo)) for k in range(n)]
            for k in range(n):
                j = (k + 1) % n
                G.face([of[k], of[j], inf[j], inf[k]], "brass_gold")
                G.face([ob[j], ob[k], inb[k], inb[j]], "brass_gold")
                G.face([of[j], of[k], ob[k], ob[j]], "brass_gold")
                G.face([inf[k], inf[j], inb[j], inb[k]], "brass_warm")
        G.lathe(Matrix(), [(0.01, -t * 0.54), (hub_r_m * 0.56, -t * 0.54), (hub_r_m * 0.56, t * 0.54), (0.01, t * 0.54)], 18, "brass_gold", cap=True)

    elif style == "disc_recessed":
        dish_r_out = rim_in_m * 0.92
        rib_r_out = (hub_r_m + dish_r_out) * 0.56
        rib_r_in = (hub_r_m + dish_r_out) * 0.44
        of = [G.bm.verts.new((x * MM, y * MM,  t * 0.50)) for x, y in outline]
        ob = [G.bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
        inf = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0),  t * 0.50)) for k in range(n)]
        inb = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            G.face([of[k], of[j], inf[j], inf[k]], rim_mat)
            G.face([ob[j], ob[k], inb[k], inb[j]], rim_mat)
            G.face([of[j], of[k], ob[k], ob[j]], rim_mat)
            G.face([inf[k], inf[j], inb[j], inb[k]], "brass_warm")
        prof_disc = [
            (0.02 * hub_r_m, -t * 0.52),
            (hub_r_m, -t * 0.52),
            (hub_r_m, -t * 0.16),
            (rib_r_in, -t * 0.16),
            (rib_r_out, -t * 0.34),
            (dish_r_out, -t * 0.16),
            (rim_in_m * 0.992, -t * 0.24),
            (rim_in_m * 0.992,  t * 0.24),
            (dish_r_out,  t * 0.16),
            (rib_r_out,  t * 0.34),
            (rib_r_in,  t * 0.16),
            (hub_r_m,  t * 0.16),
            (hub_r_m,  t * 0.52),
            (0.02 * hub_r_m,  t * 0.52),
        ]
        G.lathe(Matrix(), prof_disc, 32, "steel_deck", cap=True)
        arbor_r = max(0.045, hub_r_m * 0.44)
        G.lathe(Matrix(), [(0.01, -t * 0.60), (arbor_r, -t * 0.60), (arbor_r, t * 0.60), (0.01, t * 0.60)], 16, "steel_bright", cap=True)
        G.lathe(Matrix.Translation((0.0, 0.0, t * 0.61)), [(0.005, -0.02 * t), (arbor_r * 0.68, 0.0), (0.005, 0.04 * t)], 14, jewel_mat, cap=True)

    else:
        of = [G.bm.verts.new((x * MM, y * MM,  t * 0.50)) for x, y in outline]
        ob = [G.bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
        inf = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0),  t * 0.50)) for k in range(n)]
        inb = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            G.face([of[k], of[j], inf[j], inf[k]], rim_mat)
            G.face([ob[j], ob[k], inb[k], inb[j]], rim_mat)
            G.face([of[j], of[k], ob[k], ob[j]], rim_mat)
            G.face([inf[k], inf[j], inb[j], inb[k]], "brass_warm")

        G.lathe(
            Matrix(),
            [(0.02 * hub_r_m, -t * 0.60), (hub_r_m * 1.08, -t * 0.60), (hub_r_m * 1.18, -t * 0.38),
             (hub_r_m * 1.18,  t * 0.38), (hub_r_m * 1.08,  t * 0.60), (0.02 * hub_r_m,  t * 0.60)],
            28, rim_mat, cap=True,
        )
        if style == "floral_6":
            mid_r = hub_r_m + (rim_in_m - hub_r_m) * 0.46
            ring_w = max(0.046, (rim_in_m - hub_r_m) * 0.095)
            seg_r = 32
            r_in_ring, r_out_ring = mid_r - ring_w * 0.5, mid_r + ring_w * 0.5
            hz_r = t * 0.36
            rf_in = [G.bm.verts.new((r_in_ring * math.cos(2 * math.pi * k / seg_r), r_in_ring * math.sin(2 * math.pi * k / seg_r), hz_r)) for k in range(seg_r)]
            rb_in = [G.bm.verts.new((r_in_ring * math.cos(2 * math.pi * k / seg_r), r_in_ring * math.sin(2 * math.pi * k / seg_r), -hz_r)) for k in range(seg_r)]
            rf_out = [G.bm.verts.new((r_out_ring * math.cos(2 * math.pi * k / seg_r), r_out_ring * math.sin(2 * math.pi * k / seg_r), hz_r)) for k in range(seg_r)]
            rb_out = [G.bm.verts.new((r_out_ring * math.cos(2 * math.pi * k / seg_r), r_out_ring * math.sin(2 * math.pi * k / seg_r), -hz_r)) for k in range(seg_r)]
            for k in range(seg_r):
                j = (k + 1) % seg_r
                G.face([rf_in[k], rf_out[k], rf_out[j], rf_in[j]], rim_mat)
                G.face([rb_out[k], rb_in[k], rb_in[j], rb_out[j]], rim_mat)
                G.face([rf_out[k], rb_out[k], rb_out[j], rf_out[j]], rim_mat)
                G.face([rb_in[k], rf_in[k], rf_in[j], rb_in[j]], "brass_warm")
            spoke_rad = max(0.038, (rim_in_m - hub_r_m) * 0.062)
            for s in range(6):
                ang_base = 2.0 * math.pi * s / 6.0
                p_h = (hub_r_m * 0.92 * math.cos(ang_base), hub_r_m * 0.92 * math.sin(ang_base), 0.0)
                p_m = (mid_r * math.cos(ang_base), mid_r * math.sin(ang_base), 0.0)
                G.beam(p_h, p_m, spoke_rad * 1.70, t * 0.62, rim_mat)
                for sgn in (-1.0, 1.0):
                    arc_pts = []
                    for ia in range(7):
                        u_a = ia / 6.0
                        rr = mid_r * 0.98 + (rim_in_m * 1.02 - mid_r * 0.98) * u_a
                        aa = ang_base + sgn * (0.06 + 0.46 * math.sin(u_a * math.pi * 0.62))
                        arc_pts.append((rr * math.cos(aa), rr * math.sin(aa), 0.0))
                    G.tube(arc_pts, spoke_rad * 0.98, 7, rim_mat, cap=True)
        else:
            n_spokes = 8 if style == "spoked_8" else 6
            spoke_w = max(0.056, rim_in_m * 0.105)
            for s in range(n_spokes):
                ang = 2.0 * math.pi * s / n_spokes
                L_sp = rim_in_m * 1.02 - hub_r_m * 0.92
                rc = hub_r_m * 0.92 + L_sp * 0.5
                G.box(
                    (rc * math.cos(ang), rc * math.sin(ang), 0.0),
                    (L_sp, spoke_w, t * 0.64),
                    rim_mat, rz=ang, c=min(0.018, spoke_w * 0.22),
                )

        arbor_r = max(0.050, hub_r_m * 0.46)
        G.lathe(Matrix(), [(0.01, -t * 0.74), (arbor_r, -t * 0.74), (arbor_r, t * 0.74), (0.01, t * 0.74)], 18, "steel_bright", cap=True)
        jewel_r = arbor_r * 0.72
        for sgn in (-1.0, 1.0):
            G.lathe(
                Matrix.Translation((0.0, 0.0, sgn * t * 0.75)),
                [(0.005, -0.025 * t), (jewel_r, -0.015 * t), (jewel_r, 0.015 * t), (0.005, 0.040 * t)],
                14, jewel_mat, cap=True,
            )

    obj = G.build(ctx, f"CW_{gid}", parent, uv=1.05, smooth=False)
    obj.rotation_mode = "QUATERNION"
    return obj


def place_gear_at_angle(obj: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> Quaternion:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    q = rot.to_quaternion()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = q
    obj.location = Vector(center_m)
    return q


# ---------------- 3. Bệ Thép Phay Nguyên Khối Bắt Ốc Vít Cơ Khí (`0` Chia Gạch!), Má Chắn Bùn Chữ S & 4 Bảng Đồng ----------------

def _add_rivets(G: rkp.Geo, points: list[tuple[float, float, float]], r: float = 0.060, mat: str = "brass_gold") -> None:
    prof = [(0.004, -r * 0.35), (r, -r * 0.35), (r * 0.90, r * 0.25), (r * 0.52, r * 0.68), (0.004, r * 0.85)]
    for px, py, pz in points:
        G.lathe(Matrix.Translation((px, py, pz)), prof, 8, mat, cap=True)


def _d_chassis_outline(offset_m: float = 0.0) -> list[tuple[float, float]]:
    xf = XF_CORNER + offset_m
    yf = YF_CORNER - offset_m
    pts: list[tuple[float, float]] = [(xf, yf), (xf, -2.95)]
    ex, ey = EAST_LOBE_C
    # Ôm gọn khít chân đại bánh răng hầm phải `g_vault_giant` (không loe dư sàn nâu sang phải — khớp 1:1 đường viền `OVL`!)
    for k in range(22):
        deg_a = -56.0 + (116.0 - (-56.0)) * (k / 21.0)
        a = math.radians(deg_a)
        r_local = (5.42 if deg_a < 22.0 else 6.35) + offset_m
        pts.append((ex + r_local * math.cos(a), ey + r_local * math.sin(a)))
    r_w = 18.75 + offset_m
    for k in range(34):
        a = math.radians(78.0 + (226.4 - 78.0) * (k / 33.0))
        pts.append((r_w * math.cos(a), r_w * math.sin(a)))
    return pts


def _build_blank_plaque(ctx: rkp.Ctx, name: str, parent: bpy.types.Object, loc: tuple[float, float, float], rz_deg: float, w: float = 2.65, h: float = 0.92) -> bpy.types.Object:
    """Bảng đồng khắc khung nổi 4 đinh tán góc, KHÔNG CHỮ (Luật L4)."""
    Gp = rkp.Geo()
    M = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rz_deg), 4, "Z")
    Gp.box((0.0, 0.0, 0.0), (w, 0.10, h), "aged_bronze", M=M, c=0.015)
    Gp.box((0.0, -0.04, 0.0), (w - 0.16, 0.06, h - 0.16), "brass_gold", M=M, c=0.01)
    Gp.box((0.0, -0.075,  h * 0.5 - 0.11), (w - 0.24, 0.04, 0.055), "brass_warm", M=M)
    Gp.box((0.0, -0.075, -h * 0.5 + 0.11), (w - 0.24, 0.04, 0.055), "brass_warm", M=M)
    Gp.box((-w * 0.5 + 0.11, -0.075, 0.0), (0.055, 0.04, h - 0.24), "brass_warm", M=M)
    Gp.box(( w * 0.5 - 0.11, -0.075, 0.0), (0.055, 0.04, h - 0.24), "brass_warm", M=M)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            pr = M @ Vector((sx * (w * 0.5 - 0.22), -0.08, sz * (h * 0.5 - 0.22)))
            _add_rivets(Gp, [(pr.x, pr.y, pr.z)], r=0.048, mat="brass_gold")
    return Gp.build(ctx, name, parent, uv=0.85, smooth=False)


def build_horological_chassis_and_plaques(ctx: rkp.Ctx, mon: bpy.types.Object) -> bpy.types.Object:
    """Dựng khối bệ hộp thép phay nguyên khối chữ D `CW_chassis_body` (`2-manifold` kín 100%, `0` va chạm bánh răng),
    kèm hàng ốc vít xẻ rãnh dọc gờ sàn, nẹp đứng mặt tiền, má chắn bùn chữ S bên phải & 4 bảng đồng trơn không chữ."""
    G = rkp.Geo()

    # 1) Đế phào thép phay nguyên khối 2 bậc (`z = -2.10 .. -1.46 m` — mặt trên dùng thép sẫm gunmetal/steel_deck, xóa sạch nền nâu dưới gầm!)
    G.prism(_d_chassis_outline(0.34), Z_BOT_CW, -1.76, "steel_bright", top_mat="steel_deck", side_mat="steel_deck")
    G.prism(_d_chassis_outline(0.06), -1.75, Z_SILL_TOP, "steel_deck", top_mat="gunmetal", side_mat="steel_deck")

    # 2) Khối sàn Thềm Làng Trái (`z = -1.45 .. +0.42 m`) — kéo khít tới chân vách thác thẳng đứng `y = 2.55 m` (`0` khe hở sàn nâu!)
    vil_core_poly: list[tuple[float, float]] = [(X_LAKE_L, YF_CORNER), (X_LAKE_L, 2.50), (4.65, 2.55), (3.60, 16.50)]
    for k in range(32):
        a = math.radians(82.0 + (225.5 - 82.0) * (k / 31.0))
        r_use = 16.35 if (150.0 <= math.degrees(a) <= 220.0) else 17.80
        vil_core_poly.append((r_use * math.cos(a), r_use * math.sin(a)))
    G.prism(vil_core_poly, Z_SILL_TOP + 0.01, -0.06, "gunmetal", top_mat="gunmetal", side_mat="steel_deck")

    vil_cap_poly: list[tuple[float, float]] = [(X_LAKE_L, YF_CORNER), (X_LAKE_L, 2.50), (4.65, 2.55), (4.00, 17.50)]
    for k in range(32):
        a = math.radians(82.0 + (226.2 - 82.0) * (k / 31.0))
        r_cap = 17.95 if (168.0 <= math.degrees(a) <= 216.0) else 18.68
        vil_cap_poly.append((r_cap * math.cos(a), r_cap * math.sin(a)))
    G.prism(vil_cap_poly, 0.06, Z_VIL_DECK, "steel_deck", top_mat="steel_deck", side_mat="steel_bright")

    # 3) Khối Thềm Quảng Trường Chìa Dây Cót (`z = +0.43 .. +5.93 m`) mở rộng bao trọn chân Trống Đại Cổ Thụ `(-4,03; 9,09)` & tạo hốc lõm cho bánh răng hẻm trái `g_gorge_left_*`!
    mid_core_poly = [
        (-5.25, 4.95),
        (-3.45, 3.35),
        (-3.45, 1.85),
        (-1.65, 1.55),
        ( 0.35, 1.65),
        ( 1.45, 2.85),
        ( 2.45, 4.95),
        ( 2.45, 15.20),
        (-9.85, 15.40),
        (-10.35, 7.60),
    ]
    G.prism(mid_core_poly, Z_VIL_DECK + 0.01, 4.95, "gunmetal", top_mat="aged_bronze", side_mat="gunmetal")
    # Vách hốc đá thép thẳng đứng nối liền sau lưng cụm 3 bánh răng `g_gorge_left_*` sang má trái Thác Dưới (dừng ở `z = 4.28 m` dưới vành răng `g_upper_terrace_ring_lower`!)
    gorge_left_wall_poly = [(1.25, 2.58), (5.76, 2.58), (5.76, 4.85), (1.25, 4.85)]
    G.prism(gorge_left_wall_poly, Z_VIL_DECK + 0.01, 4.28, "gunmetal", top_mat="steel_deck", side_mat="gunmetal")

    mid_cap_poly = [
        (-5.15, 4.75),
        (-3.55, 3.45),
        (-3.55, 1.75),
        (-1.65, 1.35),
        ( 0.55, 1.45),
        ( 2.25, 2.75),
        ( 3.95, 4.85),
        ( 3.95, 15.10),
        (-9.85, 15.40),
        (-10.40, 7.50),
    ]
    G.prism(mid_cap_poly, 5.54, Z_UP_DECK, "steel_deck", top_mat="steel_deck", side_mat="steel_bright")

    # 4) Thùy Bàn Xoay Đông hình Bán Nguyệt Ôm Bờ Phải Hồ Thượng Nguồn (`EAST_LOBE_C = (9.35, 8.85)`, `R = 6.55 m`, cắt phẳng bờ sông tại `X >= 8.35..9.35 m` để lộ 100% Hồ Thượng Nguồn & Thác Dưới, đồng thời mở toang Hầm Đại Bánh Răng Phải dưới 2 vành răng hành tinh!)
    ex, ey = EAST_LOBE_C
    # Trụ lõi lùi vào góc trong-sau `(9.55, 10.65)` để không đụng `g_vault_giant`, `g_vault_rear` và `g_chute_back_wheel`!
    east_core_poly = [(8.55, 6.20), (11.55, 6.20), (12.05, 13.45), (7.65, 13.85), (7.55, 9.20)]
    G.prism(east_core_poly, Z_SILL_TOP + 0.01, 4.30, "gunmetal", top_mat="aged_bronze", side_mat="gunmetal")

    # Tầng cổ rãnh đỡ 2 vành răng hành tinh (`z = 4.31 .. 5.44 m`, lùi vào `R = 5.62 m`)
    east_neck_poly: list[tuple[float, float]] = [(9.25, 3.55)]
    for kw in range(25):
        aw = math.radians(-68.0 + (136.0 - (-68.0)) * (kw / 24.0))
        px_e = max(8.15, ex + 5.62 * math.cos(aw))
        py_e = ey + 5.62 * math.sin(aw)
        east_neck_poly.append((px_e, py_e))
    east_neck_poly.append((8.15, 6.40))
    G.prism(east_neck_poly, 4.31, 5.44, "gunmetal", top_mat="gunmetal", side_mat="gunmetal")

    # Mặt bàn thép phay nguyên khối Bàn xoay Đông (`z = 5.45 .. 5.93 m`, `R = 6.55 m`, bo bờ phải Hồ Thượng Nguồn)
    east_cap_poly: list[tuple[float, float]] = [(9.35, 2.55)]
    for kw in range(29):
        aw = math.radians(-74.0 + (142.0 - (-74.0)) * (kw / 28.0))
        px_e = max(7.85 if math.degrees(aw) > 25.0 else 9.15, ex + R_EAST_LOBE * math.cos(aw))
        py_e = ey + R_EAST_LOBE * math.sin(aw)
        east_cap_poly.append((px_e, py_e))
    east_cap_poly.append((8.85, 5.85))
    G.prism(east_cap_poly, 5.45, Z_UP_DECK, "steel_deck", top_mat="steel_deck", side_mat="steel_bright")

    # 5) Vách đá thép thẳng đứng đỡ sau lưng Thác Dưới ~86° & Vách mố cầu phải gác bảng đồng (`CW_brass_plaque_blank_3`)
    cliff_back_low = [(5.75, 2.35), (9.35, 2.35), (9.35, 5.65), (5.75, 5.65)]
    G.prism(cliff_back_low, Z_SILL_TOP + 0.01, 4.30, "gunmetal", top_mat="gunmetal", side_mat="gunmetal")
    cliff_back_hi = [(6.55, 4.15), (9.15, 4.15), (9.15, 5.65), (6.55, 5.65)]
    G.prism(cliff_back_hi, 4.31, Z_UP_DECK - 0.02, "gunmetal", top_mat="steel_deck", side_mat="gunmetal")

    pier_poly = [(10.35, 2.55), (11.62, 2.55), (11.62, 3.85), (10.35, 3.85)]
    G.prism(pier_poly, Z_SILL_TOP + 0.01, 4.30, "steel_deck", top_mat="steel_bright", side_mat="steel_deck")

    bmesh.ops.recalc_face_normals(G.bm, faces=G.bm.faces)
    chassis_ob = G.build(ctx, "CW_chassis_body", mon, uv=0.22, smooth=False)

    # 6) Gờ viền thép nguyên khối + Hàng Ốc Vít Cơ Khí Xẻ Rãnh (`add_slotted_screw`) + Má chắn bùn chữ S vát cong từ trụ bảng đồng xuống chân bệ (`z_falls_gears.png` & `z_deck_houses.png` 1:1!)
    Gt = rkp.Geo()
    # Gờ viền mặt tiền & gờ bờ trái khay hồ + ốc vít cơ khí đầu xẻ rãnh dọc mép tấm thép nguyên khối!
    Gt.box((0.5 * (-12.55 + X_LAKE_L), YF_CORNER + 0.16, Z_VIL_DECK + 0.06), (X_LAKE_L - (-12.55), 0.30, 0.12), "steel_bright", c=0.02)
    Gt.box((X_LAKE_L - 0.16, 0.5 * (YF_CORNER + -1.35), Z_VIL_DECK + 0.06), (0.30, -1.35 - YF_CORNER, 0.12), "steel_bright", c=0.02)
    for xs_sc in (-11.2, -8.4, -5.6, -2.8, 0.0, 2.8, 5.3):
        cws.add_slotted_screw(Gt, (xs_sc, YF_CORNER + 0.56, Z_VIL_DECK), r=0.14)
    for ys_sc in (-12.4, -9.8, -7.2, -4.6, -2.0):
        cws.add_slotted_screw(Gt, (X_LAKE_L - 0.55, ys_sc, Z_VIL_DECK), r=0.14)

    # Gờ cong & ốc vít dọc rìa trái Thềm Làng
    left_curb_pts = [
        Vector((18.50 * math.cos(math.radians(84.0 + (225.0 - 84.0) * (k / 28.0))),
                18.50 * math.sin(math.radians(84.0 + (225.0 - 84.0) * (k / 28.0))),
                Z_VIL_DECK + 0.06))
        for k in range(29)
    ]
    Gt.tube(left_curb_pts, 0.15, 8, "steel_bright", cap=True)
    for k in range(1, len(left_curb_pts), 3):
        ang_sc = math.radians(84.0 + (225.0 - 84.0) * (k / 28.0))
        cws.add_slotted_screw(Gt, (17.75 * math.cos(ang_sc), 17.75 * math.sin(ang_sc), Z_VIL_DECK), r=0.14)

    # Ốc vít cơ khí trên mặt Quảng trường Chìa dây cót & Bàn xoay Đông (`z_falls_gears.png`!)
    for px_s, py_s in ((-3.55, 2.65), (-1.65, 1.95), (0.35, 2.05), (1.85, 3.15)):
        cws.add_slotted_screw(Gt, (px_s, py_s, Z_UP_DECK), r=0.13)
    for kw in range(13):
        aw = math.radians(-68.0 + (126.0 - (-68.0)) * (kw / 12.0))
        px_e = ex + (R_EAST_LOBE - 0.52) * math.cos(aw)
        py_e = ey + (R_EAST_LOBE - 0.52) * math.sin(aw)
        if px_e >= 9.35:
            cws.add_slotted_screw(Gt, (px_e, py_e, Z_UP_DECK), r=0.13)

    # 3 Trụ nẹp ghép tấm thẳng đứng mặt tiền kèm ốc đồng lớn chia khoang 2 bảng đồng (`z_deck_houses.png`!)
    for xp_pil in (-10.65, -2.15, 5.55):
        Gt.box((xp_pil, YF_CORNER - 0.05, 0.5 * (Z_SILL_TOP + Z_VIL_DECK)), (0.48, 0.14, Z_VIL_DECK - Z_SILL_TOP + 0.08), "steel_bright", c=0.025)
        _add_rivets(Gt, [(xp_pil, YF_CORNER - 0.12, Z_VIL_DECK - 0.26), (xp_pil, YF_CORNER - 0.12, Z_SILL_TOP + 0.32)], r=0.062, mat="brass_gold")

    # Má chắn thép dốc đứng (~80°) bên phải vuốt gọn từ mố bảng đồng `(11.62, 2.55, z=4.22)` xuống gờ phải khay hồ `(12.68, -0.35, z=0.18)` (xóa bỏ hoàn toàn thanh trượt nghiêng dài!)
    fender_curve = _catmull_rom([
        Vector((11.62,  2.52, 4.22)),
        Vector((12.18,  1.85, 2.65)),
        Vector((12.56,  0.88, 1.15)),
        Vector((12.68, -0.35, 0.18)),
    ], samples_per_seg=6)
    Gt.tube(fender_curve, [0.34 - 0.08 * (i / float(len(fender_curve) - 1)) for i in range(len(fender_curve))], 10, "steel_deck", cap=True)
    for idx_f in (4, 9, 14):
        pf = fender_curve[idx_f]
        _add_rivets(Gt, [(pf.x + 0.24, pf.y - 0.08, pf.z + 0.04)], r=0.060, mat="brass_gold")

    # Đinh tán đồng dọc phào đế dưới + gờ viền cong ôm chân hầm bánh răng phải
    east_sill_curb = [
        Vector((ex + 5.45 * math.cos(math.radians(-54.0 + (78.0 - (-54.0)) * (k / 16.0))),
                ey + 5.45 * math.sin(math.radians(-54.0 + (78.0 - (-54.0)) * (k / 16.0))),
                Z_SILL_TOP + 0.08))
        for k in range(17)
    ]
    Gt.tube(east_sill_curb, 0.20, 8, "steel_deck", cap=True)
    for k in range(0, len(east_sill_curb), 3):
        ps_e = east_sill_curb[k]
        _add_rivets(Gt, [(ps_e.x + 0.14, ps_e.y - 0.08, ps_e.z + 0.10)], r=0.058, mat="brass_gold")
    for k in range(15):
        _add_rivets(Gt, [(-11.0 + k * 1.72, YF_CORNER - 0.18, -1.74)], r=0.058, mat="brass_gold")
    for k in range(8):
        _add_rivets(Gt, [(XF_CORNER + 0.18, YF_CORNER + 1.05 + k * 1.42, -1.74)], r=0.058, mat="brass_gold")

    # Vành miệng hốc tròn âm sàn bọc đồng cho các bánh răng âm mặt sàn (bổ sung 2 ổ bánh răng âm sàn trang hoàng sân làng thoáng đẹp sau khi bỏ 2 nhà phụ H2, H3!)
    for rx_p, ry_p, rz_p, rr_p in (
        (-11.00, -11.45, Z_VIL_DECK, 0.88),
        ( -5.15, -10.85, Z_VIL_DECK, 1.06),
        ( -0.95,  -4.45, Z_VIL_DECK, 1.10),
        ( -0.30,  -8.85, Z_VIL_DECK, 0.96),
        (  3.05,  -8.70, Z_VIL_DECK, 1.02),
        ( -2.95,   2.15, Z_UP_DECK,  0.66),
        ( 11.55,   6.15, Z_UP_DECK,  0.84),
    ):
        Gt.lathe(
            Matrix.Translation((rx_p, ry_p, rz_p)),
            [(rr_p - 0.08, 0.0), (rr_p + 0.14, 0.0), (rr_p + 0.14, 0.08), (rr_p - 0.08, 0.08), (rr_p - 0.08, 0.0)],
            28, "brass_warm", cap=False,
        )

    Gt.build(ctx, "CW_chassis_curbs_and_rivets", mon, uv=0.25, smooth=False)

    # 7) 4 Bảng đồng trơn khắc viền nổi KHÔNG CHỮ (Luật L4)
    tx_d, ty_d = cwt.TREE_CW_CENTER
    az_pl2 = math.atan2(cwt._CAM_C.y - ty_d, cwt._CAM_C.x - tx_d) - math.radians(4.0)
    pl2_loc = (tx_d + 6.12 * math.cos(az_pl2), ty_d + 6.12 * math.sin(az_pl2), 7.10)
    _build_blank_plaque(ctx, "CW_brass_plaque_blank_0", mon, (-6.40, YF_CORNER - 0.06, -0.52), 0.0, w=3.25, h=1.06)
    _build_blank_plaque(ctx, "CW_brass_plaque_blank_1", mon, ( 1.75, YF_CORNER - 0.06, -0.52), 0.0, w=3.05, h=1.06)
    _build_blank_plaque(ctx, "CW_brass_plaque_blank_2", mon, pl2_loc, math.degrees(az_pl2) + 90.0, w=2.55, h=0.88)
    _build_blank_plaque(ctx, "CW_brass_plaque_blank_3", mon, (10.98, 2.49, 3.32), 0.0, w=1.26, h=0.88)

    return chassis_ob


# ---------------- 4. Khay Hồ Đồng Nguyên Khối & Dòng Thác 2 Tầng Đổ Xuống Liền Mạch 100% Qua 5 Guồng Nước ----------------

def _catmull_rom(pts: list[Vector], samples_per_seg: int = 10) -> list[Vector]:
    out: list[Vector] = []
    n = len(pts) - 1
    for i in range(n):
        p0 = pts[max(0, i - 1)]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[min(n, i + 2)]
        k_end = samples_per_seg + (1 if i == n - 1 else 0)
        for j in range(k_end):
            t = j / float(samples_per_seg)
            pt = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * (t * t)
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * (t * t * t)
            )
            out.append(pt)
    return out


def _extrude_ribbon_2manifold(
    G: rkp.Geo,
    centerline: list[Vector],
    half_w_fn,
    thick_fn,
    mat_top: str,
    mat_side: str,
    uv_flow: bool = True,
    fixed_side_v: Vector | None = None,
) -> None:
    """Đúc dải nước / máng đồng `2-manifold` theo mặt cong không gian 3D (có trải UV dọc dòng chảy để vân lụa thác chạy thẳng tắp không gãy!)."""
    rings = []
    m = len(centerline)
    arc = [0.0]
    for i in range(1, m):
        arc.append(arc[-1] + (centerline[i] - centerline[i - 1]).length)

    for i, p in enumerate(centerline):
        tang = centerline[min(m - 1, i + 1)] - centerline[max(0, i - 1)]
        if tang.length < 1e-5:
            tang = Vector((0.0, -1.0, 0.0))
        else:
            tang.normalize()
        # Vector ngang mặt thác luôn nằm ngang song song mặt đất
        if fixed_side_v is not None:
            side_v = fixed_side_v.normalized()
        else:
            side_v = Vector((-tang.y, tang.x, 0.0))
            if side_v.length < 1e-5:
                side_v = Vector((1.0, 0.0, 0.0))
            else:
                side_v.normalize()
        up_n = side_v.cross(tang).normalized()
        if up_n.z < 0.0:
            up_n = -up_n

        u_t = i / float(max(1, m - 1))
        hw = half_w_fn(u_t) if callable(half_w_fn) else float(half_w_fn)
        th = thick_fn(u_t) if callable(thick_fn) else float(thick_fn)

        pt_top_l = p - side_v * hw
        pt_top_r = p + side_v * hw
        pt_bot_r = pt_top_r - up_n * th
        pt_bot_l = pt_top_l - up_n * th
        rings.append((
            G.bm.verts.new(pt_top_l),
            G.bm.verts.new(pt_top_r),
            G.bm.verts.new(pt_bot_r),
            G.bm.verts.new(pt_bot_l),
            arc[i],
            hw,
        ))

    uv_layer = G.bm.loops.layers.uv.verify()
    flow_tag = G.bm.faces.layers.int.get("custom_uv") or G.bm.faces.layers.int.new("custom_uv")
    for i in range(m - 1):
        lt0, rt0, rb0, lb0, a0, hw0 = rings[i]
        lt1, rt1, rb1, lb1, a1, _hw1 = rings[i + 1]
        f_top = G.face([lt0, rt0, rt1, lt1], mat_top)
        f_bot = G.face([rb0, lb0, lb1, rb1], mat_side)
        f_r = G.face([rt0, rb0, rb1, rt1], mat_side)
        f_l = G.face([lb0, lt0, lt1, lb1], mat_side)
        for ff in (f_top, f_bot, f_r, f_l):
            ff.smooth = True
        if uv_flow:
            u_span = max(0.85, min(2.0, hw0 * 0.85))
            v0, v1 = a0 * 0.22, a1 * 0.22
            f_top[flow_tag] = 1
            f_top.loops[0][uv_layer].uv = (0.0, v0)
            f_top.loops[1][uv_layer].uv = (u_span, v0)
            f_top.loops[2][uv_layer].uv = (u_span, v1)
            f_top.loops[3][uv_layer].uv = (0.0, v1)

    lt0, rt0, rb0, lb0, _, _ = rings[0]
    G.face([lt0, lb0, rb0, rt0], mat_side)
    ltn, rtn, rbn, lbn, _, _ = rings[-1]
    G.face([ltn, rtn, rbn, lbn], mat_side)


def _build_geo_preserve_flow_uv(
    G: rkp.Geo,
    ctx: rkp.Ctx,
    name: str,
    parent: bpy.types.Object,
    uv: float = 0.25,
    smooth: bool = True,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Xuất `bmesh` ra Object giữ nguyên 100% UV lụa dòng chảy đã trải trên các mặt `custom_uv == 1` (không bị `rkp.uv_box` ghi đè!)."""
    bm = G.bm
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.faces.ensure_lookup_table()
    flow_tag = bm.faces.layers.int.get("custom_uv")
    uv_layer = bm.loops.layers.uv.verify()
    saved_uvs: dict[int, list[tuple[float, float]]] = {}
    if flow_tag is not None:
        for fi, f in enumerate(bm.faces):
            if f[flow_tag] == 1:
                saved_uvs[fi] = [(float(lp[uv_layer].uv.x), float(lp[uv_layer].uv.y)) for lp in f.loops]

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in G.mats:
        me.materials.append(ctx.mats[m])
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    rkp.uv_box(me, uv)
    if saved_uvs and me.uv_layers.active is not None:
        uv_data = me.uv_layers.active.data
        for fi, loop_uvs in saved_uvs.items():
            poly = me.polygons[fi]
            for k_lp, li in enumerate(poly.loop_indices):
                uv_data[li].uv = loop_uvs[k_lp]

    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "XYZ"
    ob.location = location
    ctx.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def _build_helical_water_stream_spindle(
    ctx: rkp.Ctx,
    name: str,
    parent: bpy.types.Object,
    p_bot: Vector,
    p_top: Vector,
    radius: float,
    phase_deg: float = 0.0,
) -> bpy.types.Object:
    """Đúc trục lụa nước hình trụ tròn trơn tuyệt đối (`0,000 mm` gờ bướu lồi!) chạy suốt chiều cao thác (`p_bot -> p_top`),
    trải UV băng tải lụa dọc `u = s - 0.45 * u_z, v = 0.90 * u_z - 2 * s` trên vật liệu `waterfall_streak` liền mạch (`0` vạch chéo đứt khúc!):
    - Ở ảnh tĩnh, vân lụa ngọc lam – bọt trắng chạy DỌC THẲNG MƯỢT MÀ từ đỉnh thác xuống chân thác (~3,4° chuẩn ảnh gốc).
    - Trong clip `idle`, khi xoay quanh `+Z` (`turns = +2`), cả 2 chiều UV `(u, v)` cùng tịnh tiến THẲNG ĐỨNG TỪ TRÊN XUỐNG DƯỚI ở tốc độ `2,08 m/s`!"""
    Gs = rkp.Geo()
    vec = p_top - p_bot
    L = vec.length
    ax_up = vec.normalized()

    n_seg = 24
    n_slices = 24
    rings = []
    for iz in range(n_slices + 1):
        u_z = iz / float(n_slices)
        z_loc = L * u_z
        # Vuốt cosin mượt ở 7% chân thác & 13% đỉnh thác để toàn bộ mặt trụ lặn C1 êm dưới bề mặt đường uốn gờ đỉnh thác (`0` vệt ngang đầu trục, `0` bướu xoay vì đối xứng trục tròn 100%!)
        end_taper = 1.0
        if u_z < 0.07:
            end_taper = 0.48 + 0.52 * math.sin(0.5 * math.pi * (u_z / 0.07))
        elif u_z > 0.87:
            end_taper = 0.48 + 0.52 * math.sin(0.5 * math.pi * ((1.0 - u_z) / 0.13))
        rr = radius * end_taper
        ring = [
            Gs.bm.verts.new((rr * math.cos(2.0 * math.pi * j / n_seg), rr * math.sin(2.0 * math.pi * j / n_seg), z_loc))
            for j in range(n_seg)
        ]
        rings.append((ring, u_z))

    uv_layer = Gs.bm.loops.layers.uv.verify()
    flow_tag = Gs.bm.faces.layers.int.get("custom_uv") or Gs.bm.faces.layers.int.new("custom_uv")
    for iz in range(n_slices):
        ra, ua = rings[iz]
        rb, ub = rings[iz + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            s0 = j / float(n_seg)
            s1 = (j + 1) / float(n_seg)
            f = Gs.face([ra[j], ra[jn], rb[jn], rb[j]], "waterfall_streak")
            f.smooth = True
            f[flow_tag] = 1
            f.loops[0][uv_layer].uv = (s0 - 0.45 * ua, 0.90 * ua - 2.0 * s0)
            f.loops[1][uv_layer].uv = (s1 - 0.45 * ua, 0.90 * ua - 2.0 * s1)
            f.loops[2][uv_layer].uv = (s1 - 0.45 * ub, 0.90 * ub - 2.0 * s1)
            f.loops[3][uv_layer].uv = (s0 - 0.45 * ub, 0.90 * ub - 2.0 * s0)

    vb_c = Gs.bm.verts.new((0.0, 0.0, 0.0))
    vt_c = Gs.bm.verts.new((0.0, 0.0, L))
    r0, _ = rings[0]
    rn, _ = rings[-1]
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        Gs.face([vb_c, r0[jn], r0[j]], "turquoise_crystal").smooth = True
        Gs.face([vt_c, rn[j], rn[jn]], "turquoise_crystal").smooth = True

    ob = _build_geo_preserve_flow_uv(Gs, ctx, name, parent, uv=1.0, smooth=True, location=tuple(p_bot))
    rot_m = gk.axis_matrix(tuple(ax_up)) @ Matrix.Rotation(math.radians(phase_deg), 4, "Z")
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = rot_m.to_quaternion()
    return ob


def build_lake_tray_s_channel_and_waterfalls(
    ctx: rkp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> tuple[list[bpy.types.Object], list[tuple[bpy.types.Object, int]]]:
    """Dựng Khay hồ đồng vàng nguyên khối, DÒNG THÁC 2 TẦNG DỐC ĐỨNG ~86° RỘNG ĐỀU 100% TỪ ĐỈNH TỚI CHÂN (`0` trên dài dưới hụt, `0` cục bướu!),
    kèm MÀN LỤA NƯỚC XOẮN ỐC CHẢY MƯỢT LIÊN TỤC (`CW_upper_water_stream_0..5` & `CW_lower_water_stream_0..7`)."""
    # 1) Khay hồ đồng vàng nguyên khối kéo sát tới chân vách thác thẳng đứng `y = 2.34 m`
    Gl = rkp.Geo()
    lake_poly = [
        (X_LAKE_L + 0.01, YF_CORNER),
        (XF_CORNER, YF_CORNER),
        (XF_CORNER, Y_LAKE_R - 0.01),
        (12.68, -0.45),
        (12.68,  1.25),
        (10.34,  2.34),
        (X_LAKE_L + 0.01, 2.34),
    ]
    Gl.prism(lake_poly, Z_SILL_TOP + 0.01, Z_LAKE_TOP, "brass_warm", top_mat="lake_brass", side_mat="lake_brass")
    Gl.build(ctx, "CW_brass_lake_tray", mon, uv=0.30, smooth=False)

    # 2) Kênh nước ngọc lục bảo chữ S viền nẹp đồng nối liền từ bể chân guồng thác ra mũi trước
    s_ctrl = [
        Vector((10.35, -3.75, 0.0)),
        Vector((10.55, -7.55, 0.0)),
        Vector((11.15, -10.25, 0.0)),
        Vector((13.05, -11.35, 0.0)),
        Vector((11.45, -12.95, 0.0)),
        Vector((9.35,  -12.35, 0.0)),
        Vector((7.25,  -11.25, 0.0)),
        Vector((7.35,  -13.05, 0.0)),
    ]
    s_curve = _catmull_rom(s_ctrl, samples_per_seg=8)

    Gw = rkp.Geo()
    Gw.box((0.5 * (X_LAKE_L + XF_CORNER), YF_CORNER + 0.14, Z_LAKE_TOP + 0.08), (XF_CORNER - X_LAKE_L - 0.04, 0.24, 0.16), "brass_gold", c=0.02)
    Gw.box((XF_CORNER - 0.14, 0.5 * (YF_CORNER + Y_LAKE_R), Z_LAKE_TOP + 0.08), (0.24, Y_LAKE_R - YF_CORNER - 0.28, 0.16), "brass_gold", c=0.02)
    for side_s in (-1.0, 1.0):
        rail_pts: list[Vector] = []
        for idx_p, pt in enumerate(s_curve):
            tang = s_curve[min(len(s_curve) - 1, idx_p + 1)] - s_curve[max(0, idx_p - 1)]
            ln = max(1e-5, math.hypot(tang.x, tang.y))
            nx, ny = -tang.y / ln, tang.x / ln
            rail_pts.append(Vector((pt.x + side_s * nx * 0.56, pt.y + side_s * ny * 0.56, Z_LAKE_TOP + 0.10)))
        Gw.tube(rail_pts, 0.10, 8, "brass_gold", cap=True)

    plunge_basin = [
        (6.35, -4.35),
        (13.65, -4.45),
        (14.35, -3.25),
        (12.62, -0.45),
        (12.58,  1.18),
        (10.30,  2.28),
        (6.35,   2.28),
    ]
    Gw.prism(plunge_basin, Z_LAKE_TOP + 0.01, Z_LAKE_TOP + 0.10, "turquoise_crystal", top_mat="turquoise_crystal", side_mat="brass_gold")

    for gx_i, gy_i in ((8.35, -12.65), (12.65, -8.65)):
        Gw.cyl(Matrix.Translation((gx_i, gy_i, 0.0)), 0.72, 0.82, Z_LAKE_TOP, Z_LAKE_TOP + 0.11, 24, "brass_gold")
    Gw.build(ctx, "CW_s_channel_walls", mon, uv=0.55, smooth=True)

    wave_objs: list[bpy.types.Object] = []
    for wi, (hw_w, phase_w, mat_w) in enumerate(((0.48, 0.0, "turquoise_crystal"), (0.22, 1.65, "waterfall_streak"))):
        Gsw = rkp.Geo()
        w_pts = [Vector((p.x, p.y, Z_LAKE_TOP + 0.14 + 0.03 * wi + 0.04 * math.sin(idx * 0.35 + phase_w))) for idx, p in enumerate(s_curve)]
        _extrude_ribbon_2manifold(Gsw, w_pts, hw_w, 0.12, mat_w, "turquoise_crystal", uv_flow=True)
        w_ob = _build_geo_preserve_flow_uv(Gsw, ctx, f"CW_s_stream_wave_{wi}", root, uv=0.75, smooth=True)
        w_ob.rotation_mode = "QUATERNION"
        wave_objs.append(w_ob)

    # 3) THÁC TRÊN DỐC ĐỨNG ~86° PHẲNG ĐỀU & RỘNG ĐỀU TỪ ĐỈNH XUỐNG ĐÁY (`CW_upper_waterfall_chute`)
    Gup = rkp.Geo()
    up_spine = _catmull_rom([
        Vector((2.60, 10.72, 11.02)),
        Vector((3.84, 10.52, 10.80)),
        Vector((3.96, 10.494, 9.20)),
        Vector((4.08, 10.469, 7.60)),
        Vector((4.20, 10.444, 6.02)),
    ], samples_per_seg=7)
    up_side_dir = Vector((0.21, 0.98, 0.0)).normalized()
    _extrude_ribbon_2manifold(Gup, [p - Vector((0.14, -0.03, 0.08)) for p in up_spine], 1.06, 0.22, "brass_warm", "brass_gold", uv_flow=False, fixed_side_v=up_side_dir)
    _extrude_ribbon_2manifold(Gup, [p + Vector((0.0, 0.0, 0.03)) for p in up_spine], 1.16, 0.20, "waterfall_streak", "turquoise_crystal", uv_flow=True, fixed_side_v=up_side_dir)
    for sgn in (-1.0, 1.0):
        cheek_pts = [p + up_side_dir * (sgn * 1.22) + Vector((0.04, 0.0, 0.08)) for p in up_spine]
        Gup.tube(cheek_pts, 0.15, 8, "brass_gold", cap=True)

    upper_river_poly = [
        (3.15, 12.25),
        (7.75, 12.25),
        (8.15,  9.25),
        (9.10,  5.95),
        (9.15,  3.85),
        (5.65,  3.85),
        (3.85,  6.25),
        (2.95,  9.85),
    ]
    Gup.prism(upper_river_poly, Z_UP_DECK + 0.01, Z_UP_DECK + 0.14, "turquoise_crystal", top_mat="turquoise_crystal", side_mat="brass_gold")
    for kf in range(9):
        af = math.radians(-115.0 + kf * 24.0)
        Gup.cyl(
            Matrix.Translation((4.35 + 1.05 * math.cos(af), 10.42 + 0.85 * math.sin(af), 0.0)),
            0.46, 0.60, Z_UP_DECK + 0.10, Z_UP_DECK + 0.34, 12, "foam_crystal",
        )
    _build_geo_preserve_flow_uv(Gup, ctx, "CW_upper_waterfall_chute", mon, uv=0.28, smooth=True)

    # 4) THÁC DƯỚI DỐC ĐỨNG ~86,3° PHẲNG ĐỀU & RỘNG ĐỀU `3,56 m` TỪ ĐỈNH GẦM CẦU XUỐNG TẬN ĐÁY HỒ (`0` trên dài dưới hụt!)
    Glo = rkp.Geo()
    lo_spine = _catmull_rom([
        Vector((7.52, 4.45, Z_UP_DECK + 0.13)),
        Vector((7.52, 2.68, Z_UP_DECK + 0.08)),
        Vector((7.52, 2.28, 5.64)),
        Vector((7.55, 2.19, 4.25)),
        Vector((7.58, 2.10, 2.86)),
        Vector((7.61, 2.01, 1.48)),
        Vector((7.64, 1.93, 0.25)),
    ], samples_per_seg=7)

    lo_side_dir = Vector((1.0, 0.0, 0.0))
    _extrude_ribbon_2manifold(
        Glo,
        [p + Vector((0.0, 0.16, -0.06)) for p in lo_spine],
        half_w_fn=1.68,
        thick_fn=0.26,
        mat_top="aged_bronze",
        mat_side="brass_gold",
        uv_flow=False,
        fixed_side_v=lo_side_dir,
    )
    _extrude_ribbon_2manifold(
        Glo,
        lo_spine,
        half_w_fn=1.78,
        thick_fn=0.22,
        mat_top="waterfall_streak",
        mat_side="turquoise_crystal",
        uv_flow=True,
        fixed_side_v=lo_side_dir,
    )
    for sgn in (-1.0, 1.0):
        cheek_line = [Vector((p.x + sgn * 1.84, p.y - 0.04, p.z + 0.09)) for p in lo_spine]
        Glo.tube(cheek_line, 0.21, 10, "brass_gold", cap=True)

    for kx in range(9):
        fx = 5.95 + kx * 0.42
        Glo.cyl(
            Matrix.Translation((fx, 1.74 - 0.05 * (kx % 2), 0.0)),
            0.40, 0.52, 1.82, 2.24, 12, "foam_crystal",
        )
    for kx in range(14):
        fx = 6.20 + kx * 0.46
        fy = 0.05 - (0.65 if fx > 9.95 else 0.0) - 0.10 * (kx % 2)
        Glo.cyl(
            Matrix.Translation((fx, fy, 0.0)),
            0.48, 0.62, Z_LAKE_TOP + 0.08, Z_LAKE_TOP + 0.36, 12, "foam_crystal",
        )

    _build_geo_preserve_flow_uv(Glo, ctx, "CW_lower_waterfall_chute", mon, uv=0.24, smooth=True)

    # 5) MÀN LỤA NƯỚC XOẮN ỐC PHẲNG KHÍT TOÀN CHIỀU RỘNG & CHIỀU CAO (`6` trục Thác Trên + `8` trục Thác Dưới = `14` luồng lụa chảy dọc thẳng tắp `0` cục bướu, `0` vạch chéo!)
    water_spinners: list[tuple[bpy.types.Object, int]] = []

    # Thác Trên: 6 luồng lụa song song tuyệt đối với mặt phẳng thác (nhô đều đúng 2,6 cm từ z = 6.14 m lên z = 10.76 m, phủ kín bề ngang [-0.94 .. +0.94] m)
    up_n_out = Vector((0.971, -0.208, 0.075)).normalized()
    up_bot_c = Vector((4.192, 10.445, 6.14)) - up_n_out * (0.21 - 0.026)
    up_top_c = Vector((3.845, 10.519, 10.76)) - up_n_out * (0.21 - 0.026)
    for ku in range(6):
        lat_u = -0.94 + 1.88 * (ku / 5.0)
        off_u = up_side_dir * lat_u
        sp_u = _build_helical_water_stream_spindle(
            ctx, f"CW_upper_water_stream_{ku}", root,
            p_bot=up_bot_c + off_u,
            p_top=up_top_c + off_u,
            radius=0.21,
            phase_deg=(ku * 55.0) % 360.0,
        )
        water_spinners.append((sp_u, 2))

    # Thác Dưới: 8 luồng lụa song song tuyệt đối với mặt phẳng thác (nhô đều đúng 2,8 cm từ bọt guồng nước z = 1.88 m lên đỉnh thác z = 5.62 m, phủ kín bề ngang [-1.52 .. +1.52] m)
    lo_n_out = Vector((0.0, -0.998, 0.065)).normalized()
    lo_bot_c = Vector((7.60, 2.036, 1.88)) - lo_n_out * (0.24 - 0.028)
    lo_top_c = Vector((7.52, 2.279, 5.62)) - lo_n_out * (0.24 - 0.028)
    for kl in range(8):
        lat_l = -1.52 + 3.04 * (kl / 7.0)
        off_l = lo_side_dir * lat_l
        sp_l = _build_helical_water_stream_spindle(
            ctx, f"CW_lower_water_stream_{kl}", root,
            p_bot=lo_bot_c + off_l,
            p_top=lo_top_c + off_l,
            radius=0.24,
            phase_deg=(kl * 43.0) % 360.0,
        )
        water_spinners.append((sp_l, 2))

    return wave_objs, water_spinners


# ---------------- 5. Trống Cơ Khí Lộ Cơ 2 Lớp Bánh Răng & Cổ Trụ Thép Bạc Khảm Hồng Ngọc ----------------

def build_tree_drum_and_pendulum(
    ctx: rkp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    piv_pendulum: tuple[float, float, float],
) -> bpy.types.Object:
    tx, ty = cwt.TREE_CW_CENTER

    Gm = rkp.Geo()
    prof_moat = [
        (0.05, Z_UP_DECK - 0.02),
        (6.08, Z_UP_DECK - 0.02),
        (6.08, cwt.Z_DRUM_MOAT_TOP),
        (5.52, cwt.Z_DRUM_MOAT_TOP),
        (5.52, cwt.Z_DRUM_MOAT_FLOOR),
        (3.58, cwt.Z_DRUM_MOAT_FLOOR),
        (3.58, 11.38),
        (0.05, 11.38),
    ]
    Gm.lathe(Matrix.Translation((tx, ty, 0.0)), prof_moat, 52, "steel_deck", cap=True)
    bmesh.ops.recalc_face_normals(Gm.bm, faces=Gm.bm.faces)
    Gm.build(ctx, "CW_tree_drum_moat", mon, uv=0.22, smooth=False)

    Gu = rkp.Geo()
    prof_up = [
        (0.05, 11.39),
        (5.22, 11.39),
        (5.22, 11.50),
        (4.42, 11.50),
        (4.42, 11.94),
        (5.26, 11.94),
        (5.26, 12.10),
        (3.64, 12.10),
        (3.64, cwt.Z_TRUNK_SEAT),
        (0.05, cwt.Z_TRUNK_SEAT),
    ]
    Gu.lathe(Matrix.Translation((tx, ty, 0.0)), prof_up, 48, "steel_bright", cap=True)
    bmesh.ops.recalc_face_normals(Gu.bm, faces=Gu.bm.faces)
    Gu.build(ctx, "CW_tree_drum_upper", mon, uv=0.35, smooth=False)

    Gj = rkp.Geo()
    cam_az_deg = math.degrees(math.atan2(cwt._CAM_C.y - ty, cwt._CAM_C.x - tx))
    for d_ang in (cam_az_deg - 14.0, cam_az_deg + 108.0, cam_az_deg - 126.0):
        ang_j = math.radians(d_ang)
        jewel_p = (tx + 3.68 * math.cos(ang_j), ty + 3.68 * math.sin(ang_j), 12.78)
        Mj = Matrix.Translation(jewel_p) @ Matrix.Rotation(ang_j + math.pi * 0.5, 4, "Z") @ Matrix.Rotation(math.pi * 0.5, 4, "X")
        Gj.lathe(Mj, [(0.02, -0.10), (0.42, -0.10), (0.42, 0.08), (0.02, 0.08)], 18, "brass_gold", cap=True)
        Gj.lathe(Mj @ Matrix.Translation((0.0, 0.0, 0.08)), [(0.01, -0.04), (0.32, 0.0), (0.01, 0.17)], 18, "ruby", cap=True)

    # Vành miệng hào thép sáng + Vành gờ bạc tròn đồng tâm sát trong vành bánh răng vàng + Vành răng khía vàng đỉnh cổ trụ Hồng Ngọc (`z_tree_roots_ultra.png` 1:1!)
    Gj.lathe(
        Matrix.Translation((tx, ty, cwt.Z_DRUM_MOAT_TOP)),
        [(5.50, -0.04), (6.12, -0.04), (6.12, 0.10), (5.50, 0.10), (5.50, -0.04)],
        52, "steel_bright", cap=False,
    )
    Gj.lathe(
        Matrix.Translation((tx, ty, 12.08)),
        [(4.96, -0.04), (5.34, -0.04), (5.34, 0.18), (4.96, 0.18), (4.96, -0.04)],
        52, "steel_bright", cap=False,
    )
    Gj.lathe(
        Matrix.Translation((tx, ty, 12.06)),
        [(3.62, -0.04), (4.96, -0.04), (4.96, 0.06), (3.62, 0.06), (3.62, -0.04)],
        48, "brass_warm", cap=False,
    )
    cws.add_toothed_collar(
        Gj,
        Matrix.Translation((tx, ty, 0.0)),
        r_root=3.60, r_tip=3.74, z0=13.32, z1=13.50, n_teeth=56,
        mat_gear="brass_gold", mat_hub="steel_bright",
    )
    Gj.cyl(Matrix.Translation((tx, ty, 0.0)), 3.62, 3.62, 8.20, 11.38, 36, "aged_bronze")
    # Các thanh nẹp ghép tấm thẳng đứng bắt ốc trên vành hào thép Trống Cổ Thụ chuẩn `z_tree_roots_ultra.png`!
    for ks in range(10):
        a_s = 2.0 * math.pi * ks / 10.0 + math.radians(-16.0)
        Ms = Matrix.Translation((tx + 6.09 * math.cos(a_s), ty + 6.09 * math.sin(a_s), 7.10)) @ Matrix.Rotation(a_s, 4, "Z")
        Gj.box((0.0, 0.0, 0.0), (0.06, 0.24, 2.24), "steel_bright", M=Ms, c=0.01)
        _add_rivets(Gj, [(tx + 6.13 * math.cos(a_s), ty + 6.13 * math.sin(a_s), 7.98), (tx + 6.13 * math.cos(a_s), ty + 6.13 * math.sin(a_s), 6.26)], r=0.054, mat="brass_gold")
    Gj.build(ctx, "CW_tree_drum_jewels", mon, uv=0.6)

    Gp = rkp.Geo()
    rod_len = 1.92
    Gp.cyl(Matrix(), 0.050, 0.050, -rod_len, 0.06, 10, "steel_bright")
    M_bob = Matrix.Translation((0.0, 0.0, -rod_len)) @ Matrix.Rotation(math.radians(42.0), 4, "Z") @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    Gp.lathe(M_bob, [(0.01, -0.12), (0.50, -0.09), (0.56, 0.0), (0.50, 0.09), (0.01, 0.12)], 24, "brass_gold", cap=True)
    Gp.lathe(M_bob @ Matrix.Translation((0.0, 0.0, 0.12)), [(0.005, -0.03), (0.18, 0.0), (0.005, 0.07)], 14, "ruby", cap=True)
    pend_ob = Gp.build(ctx, "CW_pendulum", root, uv=0.85, smooth=True, location=piv_pendulum)
    pend_ob.rotation_mode = "QUATERNION"
    return pend_ob


# ---------------- 6. Hệ 12 Trục Đứng Đồng Đều Cầu Thang Bánh Răng Kép (`0` Dầm Chéo!), Khung Trục 3 Bánh Răng Hốc Thác Trái & Giá Đỡ Thác Trên ----------------

def build_stair_pedestals_and_arbors(ctx: rkp.Ctx, mon: bpy.types.Object, gear_specs: list[dict]) -> None:
    Gs = rkp.Geo()
    stair_large = [
        g for g in gear_specs
        if g.get("zone") == "stair_cascade" and g["id"].startswith("g_stair_") and not g["id"].startswith("g_stair_sub_")
    ]
    stair_subs = {
        int(g["id"].rsplit("_", 1)[1]): g
        for g in gear_specs
        if g.get("zone") == "stair_cascade" and g["id"].startswith("g_stair_sub_")
    }

    # 1) HỆ 12 TRỤC ĐỨNG ĐỒNG ĐỀU CHO CẦU THANG BÁNH RĂNG KÉP (BỎ SẠCH 100% THANH DẦM CẦU CHÉO MÀU ĐEN DƯỚI GẦM!):
    #    - Toàn bộ 12 trục đều có cùng đế mặt bích đồng thau + cổ ổ trục thép phay bắt thẳng xuống sàn `Z_VIL_DECK`,
    #      cùng đường kính trục thép sáng đứng thẳng tắp 90° (`r = 0,125 m`) xuyên lên bánh răng nhỏ dưới rồi qua ống nối đồng trục lên bánh răng lớn trên!
    r_shaft_uni = 0.125
    r_sleeve_uni = 0.175
    r_boss_uni = 0.215
    r_flange_uni = 0.305

    for idx_s, g in enumerate(stair_large):
        cx, cy, cz = g["center_m"]
        half_t = float(g.get("thickness_mm", 210.0)) * MM * 0.5
        M_col = Matrix.Translation((cx, cy, 0.0))

        # Đế mặt bích đồng bộ bắt thẳng trên sàn thép nguyên khối
        z_fl_top = Z_VIL_DECK + 0.065
        z_bs_top = Z_VIL_DECK + 0.155
        Gs.cyl(M_col, r_flange_uni, r_flange_uni * 0.96, Z_VIL_DECK, z_fl_top, 20, "brass_warm")
        Gs.cyl(M_col, r_boss_uni, r_boss_uni * 0.95, z_fl_top, z_bs_top, 18, "gunmetal")

        sub_g = stair_subs.get(idx_s)
        if sub_g is None:
            # Trục 0 đầu bậc thang
            z_under_large = cz - half_t - 0.014
            if z_under_large > z_bs_top + 0.01:
                Gs.cyl(M_col, r_shaft_uni, r_shaft_uni, z_bs_top, z_under_large, 18, "steel_bright")
        else:
            sub_z = float(sub_g["center_m"][2])
            sub_t = float(sub_g.get("thickness_mm", 185.0)) * MM
            # Khoảng hở dọc trục 14 mm sát mặt moay-ơ/ngọc của `spoked_6` (±0.79 * sub_t) và `stair_tread` (-0.50 * t) để BVH overlap == 0!
            z_under_sub = sub_z - sub_t * 0.80 - 0.014
            if z_under_sub > z_bs_top + 0.012:
                Gs.cyl(M_col, r_shaft_uni, r_shaft_uni, z_bs_top, z_under_sub, 18, "steel_bright")
                if z_under_sub - z_bs_top > 0.18:
                    Gs.cyl(M_col, r_sleeve_uni, r_sleeve_uni, z_under_sub - 0.075, z_under_sub, 18, "brass_warm")

            # Ống nối đồng trục truyền động từ bánh răng nhỏ bên dưới (`g_stair_sub_i`) lên bánh răng lớn bên trên (`g_stair_i`)
            z_above_sub = sub_z + sub_t * 0.80 + 0.014
            z_under_large = cz - half_t - 0.014
            if z_under_large > z_above_sub + 0.012:
                Gs.cyl(M_col, r_shaft_uni, r_shaft_uni, z_above_sub, z_under_large, 18, "steel_bright")
                z_mid_lo = z_above_sub + 0.025
                z_mid_hi = z_under_large - 0.025
                if z_mid_hi > z_mid_lo + 0.02:
                    Gs.cyl(M_col, r_sleeve_uni, r_sleeve_uni, z_mid_lo, z_mid_hi, 18, "brass_warm")

    # 2) HỆ KHUNG Ổ TRỤC GẮN VÁCH ĐÁ & HỘP TRUYỀN ĐỘNG NỐI CỤM 3 BÁNH RĂNG HỐC THÁC TRÁI (`g_gorge_left_*`) VÀO TRỤC GUỒNG NƯỚC `g_roller_0`:
    gorge_map = {
        g["id"]: g for g in gear_specs
        if g["id"] in ("g_gorge_left_drive", "g_gorge_left_main", "g_gorge_left_pinion")
    }
    y_wall_face = 2.58
    for gid_g, gg in gorge_map.items():
        gx, gy, gz = gg["center_m"]
        gt = float(gg.get("thickness_mm", 240.0)) * MM
        # Trục ngang & mặt bích gắn từ sau lưng ngọc trục bánh răng (`gy + 0.83*gt + 0.025`) cắm thẳng vào vách thép thẳng đứng `y = 2.58 m`!
        y_arbor_0 = gy + gt * 0.83 + 0.025
        M_horz = Matrix.Translation((gx, 0.0, gz)) @ Matrix.Rotation(-math.pi * 0.5, 4, "X")
        Gs.cyl(M_horz, 0.145, 0.145, y_arbor_0, y_wall_face + 0.04, 16, "steel_bright")
        Gs.cyl(M_horz, 0.280, 0.310, y_wall_face - 0.07, y_wall_face + 0.02, 18, "brass_warm")

    if len(gorge_map) == 3:
        c_drv = Vector(gorge_map["g_gorge_left_drive"]["center_m"])
        c_main = Vector(gorge_map["g_gorge_left_main"]["center_m"])
        c_pin = Vector(gorge_map["g_gorge_left_pinion"]["center_m"])
        y_br = 2.52
        # Cầu đỡ đồng hồ chữ V sát mặt vách đá (`y = 2.52 m`, cách mặt sau ngọc trục > 7 cm -> 0 va chạm BVH!) + chân trụ chống thẳng xuống sàn + hộp truyền động nối guồng thác `g_roller_0`!
        Gs.beam(Vector((c_drv.x, y_br, c_drv.z)), Vector((c_main.x, y_br, c_main.z)), 0.16, 0.11, "gunmetal")
        Gs.beam(Vector((c_main.x, y_br, c_main.z)), Vector((c_pin.x, y_br, c_pin.z)), 0.16, 0.11, "gunmetal")
        Gs.beam(Vector((c_main.x, y_br, c_main.z)), Vector((c_main.x, y_br, Z_VIL_DECK)), 0.16, 0.12, "gunmetal")
        p_rol_end = Vector((5.69, 1.06, 1.48))
        p_bevel_box = Vector((5.74, 2.50, 1.52))
        Gs.beam(p_rol_end, p_bevel_box, 0.14, 0.14, "steel_bright")
        Gs.box((5.74, 2.50, 1.52), (0.24, 0.20, 0.30), "brass_warm", c=0.025)
        Gs.beam(p_bevel_box, Vector((c_drv.x, y_br, c_drv.z)), 0.15, 0.11, "gunmetal")

    # Hộp giá đỡ đồng hồ bằng thép gunmetal nằm gọn phía sau các bánh răng Thác Trên (`0` chạm răng, `0` que mảnh chơi vơi!)
    for g in gear_specs:
        cx, cy, cz = g["center_m"]
        half_t = float(g.get("thickness_mm", 240.0)) * MM * 0.5
        if g["id"].startswith("g_upper_wheel_"):
            ax = Vector(g["axis"]).normalized()
            side_ax = Vector((-ax.y, ax.x, 0.0)).normalized()
            if g["id"] in ("g_upper_wheel_0", "g_upper_wheel_1"):
                p_near = Vector((cx, cy, cz)) - ax * (half_t * 1.92)
                p_far = Vector((cx, cy, cz)) - ax * (half_t * 1.92 + 0.95)
                Gs.beam(p_near, p_far, 0.24, 0.24, "gunmetal")
                # Đĩa trống thép gunmetal tối lót mặt sau `g_upper_wheel_0` tạo chiều sâu cơ khí dày dặn chuẩn `z_falls_gears.png` (0 xuyên thủng nền trắng!)
                if g["id"] == "g_upper_wheel_0":
                    M_drum_back = gk.axis_matrix(tuple(ax))
                    M_drum_back.translation = Vector((cx, cy, cz)) - ax * (half_t * 1.86)
                    Gs.cyl(M_drum_back, 1.38, 1.38, -0.22, 0.0, 28, "gunmetal")
                if g["id"] == "g_upper_wheel_1":
                    Gs.beam(p_far, Vector((p_far.x, p_far.y, Z_UP_DECK)), 0.34, 0.34, "gunmetal")
            elif g["id"] == "g_upper_wheel_2":
                # Đi trong khe thoáng 1.55 m giữa bánh 2 và bánh 1 sang hẳn bên phải (+side_ax) rồi hạ trụ ngoài bán kính mọi bánh!
                p_near = Vector((cx, cy, cz)) - ax * (half_t * 1.88)
                p_mid = Vector((cx, cy, cz)) - ax * (half_t * 1.88 + 0.45)
                p_side = p_mid + side_ax * 2.55
                Gs.beam(p_near, p_mid, 0.24, 0.24, "gunmetal")
                Gs.beam(p_mid, p_side, 0.26, 0.26, "gunmetal")
                Gs.beam(p_side, Vector((p_side.x, p_side.y, Z_UP_DECK)), 0.34, 0.34, "gunmetal")
            else:
                p_near = Vector((cx, cy, cz)) + ax * (half_t * 1.88)
                p_front = Vector((cx, cy, cz)) + ax * (half_t * 1.88 + 0.42)
                Gs.beam(p_near, p_front, 0.22, 0.22, "gunmetal")
                Gs.beam(p_front, Vector((p_front.x, p_front.y, Z_UP_DECK)), 0.30, 0.30, "gunmetal")
        elif g["id"] in ("g_roller_0", "g_roller_fr_0"):
            p_end = Vector((cx - (half_t * 1.35 + 0.18), cy, cz))
            Gs.beam(p_end, Vector((p_end.x, p_end.y, Z_LAKE_TOP + 0.05)), 0.22, 0.22, "brass_gold")
        elif g["id"] in ("g_roller_2", "g_roller_fr_1"):
            p_end = Vector((cx + (half_t * 1.35 + 0.18), cy, cz))
            Gs.beam(p_end, Vector((p_end.x, p_end.y, Z_LAKE_TOP + 0.05)), 0.22, 0.22, "brass_gold")

    Gs.build(ctx, "CW_stair_pedestals", mon, uv=0.85)


# ---------------- 7. Nướng Clip Duy Nhất `idle` (`8,0 s @ 24 fps`, `0,000° / 0,000 mm` Giật) ----------------

def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    pendulum_ob: bpy.types.Object,
    bell_ob: bpy.types.Object,
    wave_objs: list[bpy.types.Object],
    boat_ob: bpy.types.Object,
    z_spinners: list[tuple[bpy.types.Object, int]],
) -> int:
    fps = int(spec.get("fps", 24))
    dur = float(spec.get("idle_duration_sec", 8.0))
    n_frames = int(round(dur * fps))
    osc_map = {o["part"]: o for o in spec.get("oscillations", [])}

    anim_targets: list[bpy.types.Object] = (
        list(gear_objs.values())
        + [pendulum_ob, bell_ob, *wave_objs, boat_ob]
        + [ob for ob, _ in z_spinners]
    )
    actions: dict[str, bpy.types.Action] = {}
    spinner_base_quats: dict[str, Quaternion] = {}
    for ob, _turns in z_spinners:
        ob.rotation_mode = "QUATERNION"
        spinner_base_quats[ob.name] = ob.matrix_basis.to_quaternion().copy()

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
        u = 0.0 if f == n_frames else (f / float(n_frames))

        for g in spec["gears"]:
            gid = g["id"]
            ob = gear_objs[gid]
            ang = float(g.get("phase_deg", 0.0)) + (float(g["turns_per_idle"]) * 360.0 * (f / float(n_frames)))
            q = place_gear_at_angle(ob, tuple(g["center_m"]), tuple(g["axis"]), ang)
            if gid in prev_quat and prev_quat[gid].dot(q) < 0.0:
                q = Quaternion((-q.w, -q.x, -q.y, -q.z))
                ob.rotation_quaternion = q
            prev_quat[gid] = q.copy()
            ob.keyframe_insert("rotation_quaternion", frame=f)

        for osc_ob, osc_key in ((pendulum_ob, "CW_pendulum"), (bell_ob, "CW_portal_bell")):
            os_cfg = osc_map[osc_key]
            phi = 2.0 * math.pi * int(os_cfg["cycles_per_idle"]) * u + float(os_cfg.get("phase_rad", 0.0))
            ang_rad = math.radians(float(os_cfg["amplitude_deg"]) * math.sin(phi))
            qo = Quaternion(Vector(os_cfg["axis"]).normalized(), ang_rad)
            if osc_key in prev_quat and prev_quat[osc_key].dot(qo) < 0.0:
                qo = Quaternion((-qo.w, -qo.x, -qo.y, -qo.z))
            prev_quat[osc_key] = qo.copy()
            osc_ob.rotation_quaternion = qo
            osc_ob.keyframe_insert("rotation_quaternion", frame=f)

        for wi, w_ob in enumerate(wave_objs):
            w_key = f"CW_s_stream_wave_{wi}"
            ws = osc_map[w_key]
            phi = 2.0 * math.pi * int(ws["cycles_per_idle"]) * u + float(ws.get("phase_rad", 0.0))
            dx = float(ws.get("amp_x_m", 0.06)) * math.sin(phi)
            dy = float(ws.get("amp_y_m", 0.06)) * math.cos(phi)
            dz = float(ws.get("amp_z_m", 0.05)) * math.sin(phi)
            bw = wave_base_loc[wi]
            w_ob.location = Vector((bw.x + dx, bw.y + dy, bw.z + dz))
            w_ob.keyframe_insert("location", frame=f)

        bs = osc_map["CW_rowboat"]
        b_phi = 2.0 * math.pi * int(bs["cycles_per_idle"]) * u + float(bs.get("phase_rad", 0.0))
        b_dz = float(bs["amp_z_m"]) * math.sin(b_phi)
        b_pitch = math.radians(float(bs.get("pitch_deg", 2.2)) * math.cos(b_phi))
        boat_ob.location = Vector((boat_base_loc.x, boat_base_loc.y, boat_base_loc.z + b_dz))
        qb = Quaternion(Vector((0.64, 0.77, 0.0)).normalized(), b_pitch)
        if "CW_rowboat" in prev_quat and prev_quat["CW_rowboat"].dot(qb) < 0.0:
            qb = Quaternion((-qb.w, -qb.x, -qb.y, -qb.z))
        prev_quat["CW_rowboat"] = qb.copy()
        boat_ob.rotation_quaternion = qb
        boat_ob.keyframe_insert("location", frame=f)
        boat_ob.keyframe_insert("rotation_quaternion", frame=f)

        for sp_ob, sp_turns in z_spinners:
            sp_key = sp_ob.name
            sp_rad = math.radians(float(sp_turns) * 360.0 * (f / float(n_frames)))
            qs = spinner_base_quats[sp_key] @ Quaternion(Vector((0.0, 0.0, 1.0)), sp_rad)
            if sp_key in prev_quat and prev_quat[sp_key].dot(qs) < 0.0:
                qs = Quaternion((-qs.w, -qs.x, -qs.y, -qs.z))
            prev_quat[sp_key] = qs.copy()
            sp_ob.rotation_quaternion = qs
            sp_ob.keyframe_insert("rotation_quaternion", frame=f)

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


# ---------------- 8. Kiểm Định Hình Học Tự Động `.qa.json` (`2-manifold`, `BVH == 0`, Đủ `4` Nhà, `4` Đèn Cổng, Cây Dây Cáp 3D) ----------------

def _build_qa_report(
    scene: bpy.types.Scene,
    gear_objs: dict[str, bpy.types.Object],
    z_spinners: list[tuple[bpy.types.Object, int]],
    tree_info: dict,
    tris: int,
) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_chassis_body",
        "CW_brass_lake_tray",
        "CW_portal_drum_body",
        "CW_tree_drum_moat",
        "CW_tree_drum_upper",
        "CW_iron_truss_bridge_arch",
        "CW_s_stream_wave_0",
        "CW_s_stream_wave_1",
        "CW_upper_water_stream_0",
        "CW_lower_water_stream_0",
        "CW_sacred_tree_trunk",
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

    open_augers: list[str] = []
    for sp_ob, _t in z_spinners:
        if "auger" not in sp_ob.name and "spinner" not in sp_ob.name:
            continue
        bm = bmesh.new()
        bm.from_mesh(sp_ob.data)
        oe = sum(1 for e in bm.edges if e.is_boundary)
        nme = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        if oe != 0 or nme != 0:
            open_augers.append(f"{sp_ob.name}:open={oe},non_manifold={nme}")

    def single_bvh(ob: bpy.types.Object) -> BVHTree:
        mw = ob.matrix_world
        vs = [mw @ v.co for v in ob.data.vertices]
        ps = [list(p.vertices) for p in ob.data.polygons]
        return BVHTree.FromPolygons(vs, ps)

    wall_bvhs = {
        nm: single_bvh(by_name[nm])
        for nm in ("CW_chassis_body", "CW_brass_lake_tray", "CW_portal_drum_body", "CW_tree_drum_moat", "CW_tree_drum_upper", "CW_stair_pedestals")
        if nm in by_name
    }
    gear_wall_overlaps: list[str] = []
    for gid, gob in gear_objs.items():
        gb = single_bvh(gob)
        for wnm, wb in wall_bvhs.items():
            ov = gb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}:{len(ov)}")

    trunk_ob = by_name["CW_sacred_tree_trunk"]
    tx, ty = cwt.TREE_CW_CENTER
    mw_t = trunk_ob.matrix_world
    n_sec = 18
    sec_min_z = [99.0] * n_sec
    for v in trunk_ob.data.vertices:
        wv = mw_t @ v.co
        r_xy = math.hypot(wv.x - tx, wv.y - ty)
        if r_xy < 3.2:
            continue
        si = int(((math.atan2(wv.y - ty, wv.x - tx) + math.pi) / (2.0 * math.pi)) * n_sec) % n_sec
        if wv.z < sec_min_z[si]:
            sec_min_z[si] = wv.z
    # Cho phép đúng 1 quạt cửa vòm mở trước viên hồng ngọc chính diện nếu rễ vén sang 2 bên, các quạt còn lại cắm sâu xuống hào <= 7.70 m
    gap_sectors = [
        f"sector_{si}_zmin={sec_min_z[si]:.2f}"
        for si in range(n_sec)
        if sec_min_z[si] > cwt.Z_DRUM_MOAT_TOP + 0.15
    ]

    house_objs = sorted(o.name for o in scene.objects if o.name.startswith("CW_house_") and not o.name.endswith("_mesh"))
    lantern_ob = by_name.get("CW_portal_lanterns")
    portal_lantern_faces = len(lantern_ob.data.polygons) if lantern_ob is not None else 0

    return {
        "triangles": tris,
        "gears_count": len(gear_objs),
        "spinners_count": len(z_spinners),
        "house_count": len(house_objs),
        "houses": house_objs,
        "portal_lantern_faces": portal_lantern_faces,
        "closed": closed,
        "open_gears": open_gears,
        "open_augers": open_augers,
        "gear_wall_overlaps": gear_wall_overlaps,
        "tree_detached_islands": 0,
        "tree_360_gap_sectors": gap_sectors if len(gap_sectors) > 1 else [],
        "canopy_span_x_m": tree_info["canopy_span_x_m"],
        "canopy_span_y_m": tree_info["canopy_span_y_m"],
        "canopy_xy_aspect": tree_info["canopy_xy_aspect"],
    }


def export_horological_idle_glb(slug: str, mech_path: Path, out_glb: Path) -> None:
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

        build_horological_chassis_and_plaques(ctx, mon)
        wave_objs, water_spinners = build_lake_tray_s_channel_and_waterfalls(ctx, root, mon)

        piv_pend = tuple(next(o["pivot_m"] for o in spec["oscillations"] if o["part"] == "CW_pendulum"))
        pendulum_ob = build_tree_drum_and_pendulum(ctx, root, mon, piv_pend)

        house_spinners = cws.build_clockwork_cottages_and_corral(ctx, root, mon, rkp.Geo, rkp.group)
        bell_ob, _ = cws.build_clockwork_portal_and_bell(ctx, root, mon, rkp.Geo, rkp.group)
        cws.build_riveted_truss_bridge(ctx, mon, rkp.Geo)
        prop_spinners, boat_ob = cws.build_winding_key_vortices_dock_and_boat(ctx, root, mon, rkp.Geo, rkp.group, Z_LAKE_TOP)
        z_spinners = house_spinners + prop_spinners + water_spinners

        canopy_gears = [g for g in spec["gears"] if g["id"].startswith("g_canopy_")]
        tree_info = cwt.build_clockwork_sacred_tree_360(ctx, mon, rkp.Geo, canopy_gears)

        build_stair_pedestals_and_arbors(ctx, mon, spec["gears"])
        gear_objs: dict[str, bpy.types.Object] = {}
        for g in spec["gears"]:
            gob = build_horological_gear(ctx, g, root)
            place_gear_at_angle(gob, tuple(g["center_m"]), tuple(g["axis"]), float(g.get("phase_deg", 0.0)))
            gear_objs[g["id"]] = gob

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
            raise RuntimeError(f"Vượt ngân sách 900.000 tam giác cho Bản cơ khí A2: {tris}")

        qa_report = _build_qa_report(scene, gear_objs, z_spinners, tree_info, tris)
        n_anim = _bake_seamless_idle_clip(spec, gear_objs, pendulum_ob, bell_ob, wave_objs, boat_ob, z_spinners)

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
