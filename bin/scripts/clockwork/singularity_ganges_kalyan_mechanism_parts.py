r"""
Akunarch E4-A — Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona (`singularity-ganges-kalyan`):
BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ (Chế độ C `horological_idle` theo `SKILL.md` & `KINH_NGHIEM.md §18`).

Nguồn đối chiếu sát 1:1:
  `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e4a_kalyan_forge_clockwork_hero.jpg` (1376 × 768)
  Camera riêng giải từ lưới toạ độ pixel đạt `RMS = 5,81 px <= 6,0 px`.

Kế thừa tinh hoa Bản thật & cơ khí hóa toàn diện chất xưởng rèn thép Wootz:
  1) Hộp bệ thép phay nguyên khối giật cấp 3 tầng tán đinh đồng (`CW_chassis_body` `2-manifold`, `0` chia ô gạch),
     2 khoang bánh răng gầm trái (`4` bánh + con lắc) & gầm phải (`6` bánh chạm lọng 2 lớp), `4` bảng đồng trơn không chữ (L4),
     2 cầu thang thép tán đinh liền mạch (`8` bậc trái, `6` bậc phải) & bể tôi thép 2 tầng (`CW_quench_trough`).
  2) Dòng sông Hằng sóng đồng trượt mượt (`CW_ganges_wave_0..2` `2-manifold`) + guồng nước sông Hằng + thuyền ván nan nẹp đồng (`CW_river_boat`).
  3) Ngôi nhà xưởng chữ L nối liền 1 khối (`CW_l_workshop_plinth`, sạp nghỉ ổ rơm góc Tây-Bắc `CW_straw_sleeping_bunk`),
     mái giáp đồng–thép gân nổi (`CW_armored_gable_roof` + `CW_roof_standing_ribs`), hộp số hoa thị 2 đầu hồi, trục truyền lực trần xưởng,
     2 tuabin ống thông khói xoắn đôi tự xoay & bộ nông cụ/dao rựa thép Wootz 292 TCN (`0` vũ khí spoil!).
  4) Đe rèn tay 292 TCN dáng dẹp (`CW_anvil_292bce`) trên bệ rễ đồng khoét hở mặt trước (`CW_anvil_bronze_pedestal`, `0` hộp sắt kín!)
     lộ vít me & bánh răng + đúng 1 cây búa rèn tay thủ công + cơ cấu trục cam búa máy & bánh đà cơ khí (`CW_g_forge_flywheel`).
  5) Lò nung thép Wootz vòm đồng tán đinh quay cửa sang trái (`-156°`, `dot > 0,96` hướng thẳng về Đe!) + chồng 6 nồi nấu `Ukku` xoay
     + dàn 5 bánh răng dẫn động đôi ống bễ thổi lò ngược pha `180°` & ống đồng đỏ `Tuyere`.
  6) Cây Me cổ thụ giáp đồng tán đinh & tán lá me kép tròn đầy `360°` (`0` cành ống phụ rời lơ lửng, `tree_detached_islands == 0`).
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
import _ganges_kalyan_clockwork_forge as cwf  # noqa: E402

MM = 0.001

# Hằng số hình học hộp bệ khớp `camfit_mech.py` (`RMS = 5.81 px`)
HX = 9.80
HY = 10.05
Z_RIVER_BOT = -1.24
Z_BOT = -0.85
Z_SILL_TOP = -0.70
Z_RIVERBED = -0.46
Z_WATER = 0.00
Z_LANDING = 0.24
Z_BEAM_BOT = 1.38
Z_CHASSIS = 1.54
Z_COURT = cwf.Z_COURT  # +1.70 m

X_PIER_L = -2.32
Y_PIER_R = -6.74
Y_RET = -5.34
Y_RIVER_BACK = -7.35


# ---------------- 1. Vật Liệu PBR Kim Loại Đồng Hồ Phay Nguyên Khối Sáng Rõ (`0` Chia Ô Gạch!) ----------------

def _build_seamless_brushed_metal(
    name: str,
    base_lo: tuple[float, float, float],
    base_hi: tuple[float, float, float],
    metallic: float,
    rough_base: float,
    rough_var: float = 0.06,
    res: int = 512,
) -> bpy.types.Material:
    """Tổng hợp map PBR kim loại phay xước mịn tuần hoàn 100% không đường ghép gạch."""
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    rng = np.random.default_rng(abs(hash(name)) % 100000 + 71)

    brush = np.zeros_like(x)
    for freq_y, freq_x, amp in ((1, 1, 0.22), (2, 1, 0.14), (1, 22, 0.24), (2, 46, 0.18), (3, 92, 0.12)):
        ph = rng.uniform(0.0, tau)
        brush += amp * np.sin(tau * (freq_x * x + freq_y * y) + ph)
    brush = (brush - brush.min()) / (np.ptp(brush) + 1e-6)

    c0 = np.array(base_lo, dtype=np.float32)
    c1 = np.array(base_hi, dtype=np.float32)
    col = c0[None, None, :] * (1.0 - brush[..., None]) + c1[None, None, :] * brush[..., None]

    ao = np.clip(0.91 + 0.09 * brush, 0.86, 1.0).astype(np.float32)
    rough = np.clip(rough_base + rough_var * (0.5 - brush), 0.12, 0.88).astype(np.float32)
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
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.32)


def _build_ganges_bronze_wave_material(name: str, tint_a: tuple[float, float, float], tint_b: tuple[float, float, float]) -> bpy.types.Material:
    """Vật liệu sóng đồng sông Hằng pha sắc ngọc lục bảo – đồng vàng óng ánh kim khí."""
    res = 512
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    ripple = (
        0.45 * np.sin(tau * (5.0 * x + 1.0 * y))
        + 0.32 * np.cos(tau * (9.0 * x - 2.0 * y + 0.22))
        + 0.23 * np.sin(tau * (14.0 * y + 3.0 * x))
    )
    ripple = (ripple - ripple.min()) / (np.ptp(ripple) + 1e-6)
    c0 = np.array(tint_a, dtype=np.float32)
    c1 = np.array(tint_b, dtype=np.float32)
    col = c0[None, None, :] * (1.0 - ripple[..., None]) + c1[None, None, :] * ripple[..., None]

    ao = np.clip(0.86 + 0.14 * ripple, 0.80, 1.0).astype(np.float32)
    rough = np.clip(0.24 - 0.08 * ripple, 0.14, 0.34).astype(np.float32)
    met = np.clip(0.66 + 0.14 * ripple, 0.60, 0.82).astype(np.float32)
    orm = np.stack([ao, rough, met], axis=-1).astype(np.float32)

    gx = (np.roll(ripple, -1, axis=1) - np.roll(ripple, 1, axis=1)) * 0.95
    gy = (np.roll(ripple, -1, axis=0) - np.roll(ripple, 1, axis=0)) * 0.95
    nor = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    nor_01 = (0.5 + 0.5 * nor).astype(np.float32)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor_01, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.68)


def _build_emissive_forge_fire_material(name: str, core_rgb: tuple[float, float, float], edge_rgb: tuple[float, float, float], strength: float) -> bpy.types.Material:
    res = 256
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    glow = 0.5 + 0.30 * np.sin(tau * 3.0 * x) * np.cos(tau * 2.0 * y) + 0.20 * (1.0 - y)
    glow = np.clip(glow, 0.0, 1.0)
    c0 = np.array(edge_rgb, dtype=np.float32)
    c1 = np.array(core_rgb, dtype=np.float32)
    col = c0[None, None, :] * (1.0 - glow[..., None]) + c1[None, None, :] * glow[..., None]
    orm = np.dstack([np.ones((res, res), np.float32), np.full((res, res), 0.55, np.float32), np.zeros((res, res), np.float32)])
    nor = np.dstack([np.full((res, res), 0.5, np.float32), np.full((res, res), 0.5, np.float32), np.ones((res, res), np.float32)])

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_emit.jpg")
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.25, emit_img=ei, emit_strength=strength)


def build_horological_materials() -> dict[str, bpy.types.Material]:
    ph = kit.build_polyhaven_gltf_material

    gunmetal = _build_seamless_brushed_metal(
        "CW_gunmetal_steel", (0.23, 0.24, 0.23), (0.34, 0.35, 0.33), metallic=0.72, rough_base=0.38, rough_var=0.06, res=512
    )
    steel_deck = _build_seamless_brushed_metal(
        "CW_steel_deck", (0.37, 0.35, 0.31), (0.49, 0.46, 0.41), metallic=0.68, rough_base=0.36, rough_var=0.05, res=512
    )
    steel_bright = _build_seamless_brushed_metal(
        "CW_steel_bright", (0.58, 0.60, 0.62), (0.74, 0.76, 0.78), metallic=0.76, rough_base=0.28, rough_var=0.04, res=512
    )
    blued_steel = _build_seamless_brushed_metal(
        "CW_blued_steel", (0.14, 0.21, 0.30), (0.24, 0.33, 0.44), metallic=0.75, rough_base=0.32, rough_var=0.05, res=256
    )
    brass_gold = _build_seamless_brushed_metal(
        "CW_brass_gold", (0.80, 0.58, 0.22), (0.95, 0.74, 0.31), metallic=0.80, rough_base=0.25, rough_var=0.05, res=512
    )
    brass_warm = _build_seamless_brushed_metal(
        "CW_brass_warm", (0.62, 0.44, 0.18), (0.78, 0.57, 0.24), metallic=0.76, rough_base=0.32, rough_var=0.06, res=512
    )
    copper_armor = _build_seamless_brushed_metal(
        "CW_copper_armor", (0.56, 0.35, 0.21), (0.74, 0.47, 0.29), metallic=0.74, rough_base=0.34, rough_var=0.06, res=512
    )
    copper_pipe = _build_seamless_brushed_metal(
        "CW_copper_pipe", (0.68, 0.35, 0.19), (0.86, 0.46, 0.26), metallic=0.78, rough_base=0.28, rough_var=0.04, res=256
    )
    aged_bronze = ph(
        "CW_aged_bronze", "rusty_metal_04",
        base_override_linear=(0.34, 0.25, 0.16), metallic=0.66,
        rough_scale=0.44, rough_bias=0.05, contrast=1.18, ao_strength=0.55, res=512,
    )
    steel_shingle = ph(
        "CW_steel_shingle", "grey_roof_tiles_02",
        base_override_linear=(0.28, 0.31, 0.33), metallic=0.68,
        rough_scale=0.38, rough_bias=0.04, contrast=1.20, res=512,
    )
    brass_patina_tile = ph(
        "CW_brass_patina_tile", "rusty_metal_03",
        base_override_linear=(0.64, 0.50, 0.28), metallic=0.62,
        rough_scale=0.42, rough_bias=0.04, contrast=1.16, res=512,
    )
    wood_bronze = ph(
        "CW_wood_bronze", "fine_grained_wood",
        base_override_linear=(0.40, 0.27, 0.16), metallic=0.32,
        rough_scale=0.46, contrast=1.22, res=512,
    )
    forged_iron = _build_seamless_brushed_metal(
        "CW_forged_iron", (0.19, 0.20, 0.21), (0.30, 0.31, 0.33), metallic=0.78, rough_base=0.38, rough_var=0.07, res=512
    )
    wootz_blade = _build_seamless_brushed_metal(
        "CW_WootzBlade", (0.78, 0.81, 0.85), (0.94, 0.96, 0.98), metallic=0.90, rough_base=0.16, rough_var=0.03, res=256
    )
    recess_dark = _build_seamless_brushed_metal(
        "CW_recess_dark", (0.09, 0.09, 0.095), (0.14, 0.14, 0.15), metallic=0.58, rough_base=0.56, rough_var=0.05, res=256
    )
    hearth_soot = _build_seamless_brushed_metal(
        "CW_hearth_soot", (0.05, 0.04, 0.035), (0.09, 0.07, 0.06), metallic=0.20, rough_base=0.78, rough_var=0.05, res=256
    )
    forge_fire = _build_emissive_forge_fire_material(
        "CW_forge_fire", core_rgb=(1.00, 0.48, 0.08), edge_rgb=(0.92, 0.22, 0.03), strength=0.48
    )
    ember_coal = _build_emissive_forge_fire_material(
        "CW_ember_coal", core_rgb=(0.90, 0.22, 0.03), edge_rgb=(0.45, 0.07, 0.01), strength=0.40
    )
    ganges_wave_brass = _build_ganges_bronze_wave_material(
        "CW_ganges_wave_brass", (0.28, 0.44, 0.40), (0.78, 0.62, 0.30)
    )
    ganges_wave_patina = _build_ganges_bronze_wave_material(
        "CW_ganges_wave_patina", (0.18, 0.38, 0.36), (0.52, 0.64, 0.54)
    )
    ruby = _build_seamless_brushed_metal(
        "CW_ruby_jewel", (0.52, 0.05, 0.14), (0.75, 0.10, 0.24), metallic=0.25, rough_base=0.16, rough_var=0.02, res=128
    )

    return {
        "gunmetal": gunmetal,
        "steel_deck": steel_deck,
        "steel_bright": steel_bright,
        "blued_steel": blued_steel,
        "brass_gold": brass_gold,
        "brass_warm": brass_warm,
        "copper_armor": copper_armor,
        "copper_pipe": copper_pipe,
        "aged_bronze": aged_bronze,
        "steel_shingle": steel_shingle,
        "brass_patina_tile": brass_patina_tile,
        "wood_bronze": wood_bronze,
        "forged_iron": forged_iron,
        "wootz_blade": wootz_blade,
        "recess_dark": recess_dark,
        "hearth_soot": hearth_soot,
        "forge_fire": forge_fire,
        "ember_coal": ember_coal,
        "ganges_wave_brass": ganges_wave_brass,
        "ganges_wave_patina": ganges_wave_patina,
        "ruby": ruby,
    }


# ---------------- 2. Động Cơ Đúc Bánh Răng Đồng Hồ & Bánh Đà Cơ Khí `2-manifold` (`open_edges == 0`) ----------------

def build_horological_gear(ctx: rkp.Ctx, spec: dict, parent: bpy.types.Object) -> bpy.types.Object:
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_m", 0.12))
    style = spec.get("style", "spoked")
    rim_mat = spec.get("material", "brass_gold")

    outline = gk.gear_outline(m, z, samples=5 if z >= 56 else 6)
    rf_m = root_radius(m, z) * MM
    rim_in_m = float(spec.get("inner_radius_m", max(rf_m - 2.35 * m * MM, rf_m * 0.75)))
    hub_r_m = max(rim_in_m * 0.26, 1.55 * m * MM)

    G = rkp.Geo()
    n = len(outline)
    a0 = math.atan2(outline[0][1], outline[0][0])

    # Vành răng ngoài kín `2-manifold`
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

    if style == "ring":
        # Vành bánh răng rỗng lòng có 6 đinh tán đồng trên vành
        for ks in range(6):
            aa = 2.0 * math.pi * ks / 6.0
            rm = 0.5 * (rf_m + rim_in_m)
            G.box((rm * math.cos(aa), rm * math.sin(aa), 0.0), (0.04, 0.04, t * 1.12), "brass_gold", rz=aa, c=0.006)
    else:
        # Moay-ơ trung tâm + chân kính đồng hồ
        G.lathe(
            Matrix(),
            [
                (0.015 * hub_r_m, -t * 0.62),
                (hub_r_m * 1.06, -t * 0.62),
                (hub_r_m * 1.15, -t * 0.36),
                (hub_r_m * 1.15,  t * 0.36),
                (hub_r_m * 1.06,  t * 0.62),
                (0.015 * hub_r_m,  t * 0.62),
            ],
            24,
            rim_mat,
            cap=True,
        )
        arbor_r = max(0.035, hub_r_m * 0.42)
        G.lathe(
            Matrix(),
            [(0.008, -t * 0.72), (arbor_r, -t * 0.72), (arbor_r, t * 0.72), (0.008, t * 0.72)],
            16,
            "steel_bright",
            cap=True,
        )

        if style == "flywheel":
            # Bánh đà cơ khí nặng: có thêm vành quán tính dày nhô hai bên mặt + 6 nan hoa bản rộng đinh tán
            fw_r_in = rim_in_m * 0.84
            fw_r_out = rim_in_m * 0.99
            seg_fw = 36
            hz_fw = t * 0.72
            f_in = [G.bm.verts.new((fw_r_in * math.cos(2 * math.pi * k / seg_fw), fw_r_in * math.sin(2 * math.pi * k / seg_fw), hz_fw)) for k in range(seg_fw)]
            b_in = [G.bm.verts.new((fw_r_in * math.cos(2 * math.pi * k / seg_fw), fw_r_in * math.sin(2 * math.pi * k / seg_fw), -hz_fw)) for k in range(seg_fw)]
            f_out = [G.bm.verts.new((fw_r_out * math.cos(2 * math.pi * k / seg_fw), fw_r_out * math.sin(2 * math.pi * k / seg_fw), hz_fw)) for k in range(seg_fw)]
            b_out = [G.bm.verts.new((fw_r_out * math.cos(2 * math.pi * k / seg_fw), fw_r_out * math.sin(2 * math.pi * k / seg_fw), -hz_fw)) for k in range(seg_fw)]
            for k in range(seg_fw):
                j = (k + 1) % seg_fw
                G.face([f_in[k], f_out[k], f_out[j], f_in[j]], "brass_gold")
                G.face([b_out[k], b_in[k], b_in[j], b_out[j]], "brass_gold")
                G.face([f_out[k], b_out[k], b_out[j], f_out[j]], "brass_warm")
                G.face([b_in[k], f_in[k], f_in[j], b_in[j]], "brass_warm")
            n_sp = int(spec.get("spokes", 6))
            sp_w = max(0.065, rim_in_m * 0.14)
            for s in range(n_sp):
                ang = 2.0 * math.pi * s / n_sp
                L_sp = fw_r_in * 1.03 - hub_r_m * 0.90
                rc = hub_r_m * 0.90 + L_sp * 0.5
                G.box((rc * math.cos(ang), rc * math.sin(ang), 0.0), (L_sp, sp_w, t * 0.68), rim_mat, rz=ang, c=min(0.016, sp_w * 0.2))

        elif style == "perforated":
            # Bánh răng chạm lọng 5–6 cửa sổ tròn nhìn xuyên thấu ra bánh răng lớp sau (giống c4!)
            n_holes = int(spec.get("holes", 6))
            sp_w = max(0.055, rim_in_m * 0.15)
            for s in range(n_holes):
                ang = 2.0 * math.pi * s / n_holes
                L_sp = rim_in_m * 1.02 - hub_r_m * 0.90
                rc = hub_r_m * 0.90 + L_sp * 0.5
                G.box((rc * math.cos(ang), rc * math.sin(ang), 0.0), (L_sp, sp_w, t * 0.62), rim_mat, rz=ang, c=min(0.014, sp_w * 0.2))
                # Cung vòm viền cửa sổ tròn giữa 2 nan hoa tạo 6 lỗ tròn sắc sảo 100% 2-manifold
                ang_mid = ang + math.pi / n_holes
                r_hole_c = 0.5 * (hub_r_m * 1.05 + rim_in_m * 0.95)
                r_ring_h = min((rim_in_m - hub_r_m) * 0.34, r_hole_c * math.sin(math.pi / n_holes) * 0.78)
                pts_ring = [
                    (
                        r_hole_c * math.cos(ang_mid) + r_ring_h * math.cos(2 * math.pi * kk / 14.0),
                        r_hole_c * math.sin(ang_mid) + r_ring_h * math.sin(2 * math.pi * kk / 14.0),
                        0.0,
                    )
                    for kk in range(15)
                ]
                G.tube(pts_ring, max(0.022, sp_w * 0.34), 8, "brass_warm", cap=True)

        elif style == "rosette":
            # Bánh răng hoa thị đầu hồi / chạc cây có vành nhẫn đồng giữa & nan hoa cong
            mid_r = hub_r_m + (rim_in_m - hub_r_m) * 0.48
            sp_rad = max(0.028, (rim_in_m - hub_r_m) * 0.075)
            n_sp = int(spec.get("spokes", 6))
            for s in range(n_sp):
                ang_b = 2.0 * math.pi * s / n_sp
                G.beam(
                    (hub_r_m * 0.90 * math.cos(ang_b), hub_r_m * 0.90 * math.sin(ang_b), 0.0),
                    (mid_r * math.cos(ang_b), mid_r * math.sin(ang_b), 0.0),
                    sp_rad * 1.6,
                    t * 0.60,
                    rim_mat,
                )
                for sgn in (-1.0, 1.0):
                    arc_pts = []
                    for ia in range(6):
                        ua = ia / 5.0
                        rr = mid_r * 0.96 + (rim_in_m * 1.02 - mid_r * 0.96) * ua
                        aa = ang_b + sgn * (0.05 + 0.44 * math.sin(ua * math.pi * 0.62))
                        arc_pts.append((rr * math.cos(aa), rr * math.sin(aa), 0.0))
                    G.tube(arc_pts, sp_rad * 0.92, 8, rim_mat, cap=True)
        else:
            n_sp = int(spec.get("spokes", 6))
            sp_w = max(0.048, rim_in_m * 0.115)
            for s in range(n_sp):
                ang = 2.0 * math.pi * s / n_sp
                L_sp = rim_in_m * 1.02 - hub_r_m * 0.90
                rc = hub_r_m * 0.90 + L_sp * 0.5
                G.box((rc * math.cos(ang), rc * math.sin(ang), 0.0), (L_sp, sp_w, t * 0.62), rim_mat, rz=ang, c=min(0.015, sp_w * 0.22))

    ob_gear = G.build(ctx, f"CW_{gid}", parent, uv=0.52, smooth=False)
    ob_gear.rotation_mode = "QUATERNION"
    return ob_gear


def place_gear_at_angle(
    obj: bpy.types.Object,
    center_m: tuple[float, float, float],
    axis: tuple[float, float, float],
    angle_deg: float,
) -> Quaternion:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    q = rot.to_quaternion()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = q
    obj.location = Vector(center_m)
    return q


# ---------------- 3. Hộp Bệ Thép Giật Cấp 3 Tầng, 2 Cầu Thang, Bể Tôi Thép, Sông Hằng Sóng Đồng & Thuyền ----------------

def build_chassis_stairs_trough_ganges_and_boat(
    ctx: rkp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[bpy.types.Object, list[bpy.types.Object], bpy.types.Object, tuple[bpy.types.Object, int]]:
    base_grp = rkp.group(ctx, "CW_chassis_and_river_grp", mon)

    # 3.1. Hộp Bệ Thép Nguyên Khối Khoét 2 Hốc Bánh Răng & Khay Bến Sông (`CW_chassis_body`, `2-manifold` kín 100%!)
    # Mọi khối con đều vát nhẹ `c = 0.012..0.020 m` tạo đường gờ mối ghép tấm thép phay thật & đảm bảo `non_manifold_edges == 0`!
    Gc = rkp.Geo()

    # (A) Khối lõi hậu-giữa của bệ máy (`x ∈ [-8.50, +8.50], y ∈ [-5.34, +10.05], z ∈ [Z_BOT, Z_CHASSIS]`)
    Gc.box((0.0, 0.5 * (-5.34 + HY), 0.5 * (Z_BOT + Z_CHASSIS)), (17.00, HY - (-5.34), Z_CHASSIS - Z_BOT), "gunmetal", c=0.02)

    # (B) Cánh sườn Tây phía sau hốc bánh răng trái (`x ∈ [-HX, -8.52], y ∈ [-8.65, +HY], z ∈ [Z_BOT, Z_CHASSIS]`)
    Gc.box((0.5 * (-HX - 8.52), 0.5 * (-8.65 + HY), 0.5 * (Z_BOT + Z_CHASSIS)), (-8.52 - (-HX), HY - (-8.65), Z_CHASSIS - Z_BOT), "gunmetal", c=0.02)
    # Khối lõi lấp giữa hốc bánh răng trái và cầu thang trái (`x ∈ [-8.50, X_PIER_L], y ∈ [-8.68, -5.36]`)
    Gc.box((0.5 * (-8.50 + X_PIER_L), 0.5 * (-8.68 - 5.36), 0.5 * (Z_BOT + Z_CHASSIS)), (X_PIER_L - (-8.50), -5.36 - (-8.68), Z_CHASSIS - Z_BOT), "gunmetal", c=0.02)

    # (C) Khung Hốc Bánh Răng Gầm Trái (`x_open ∈ [-9.12, -2.72], z_open ∈ [-0.70, +1.38], y ∈ [-10.05, -8.70]`)
    # Sàn đáy dưới hốc trái (`z ∈ [Z_BOT, -0.71]`)
    Gc.box((0.5 * (-HX + X_PIER_L), 0.5 * (-HY - 8.70), 0.5 * (Z_BOT - 0.71)), (X_PIER_L - (-HX), -8.70 - (-HY), -0.71 - Z_BOT), "gunmetal", c=0.015)
    # Dầm mí trên hốc trái (`z ∈ [+1.39, Z_CHASSIS]`)
    Gc.box((0.5 * (-HX + X_PIER_L), 0.5 * (-HY - 8.70), 0.5 * (1.39 + Z_CHASSIS)), (X_PIER_L - (-HX), -8.70 - (-HY), Z_CHASSIS - 1.39), "gunmetal", c=0.015)
    # Trụ trái ngoài (`x ∈ [-HX, -9.15]`) & Trụ phải bến sông (`x ∈ [-2.70, X_PIER_L]`, hạ bậc móng xuống `Z_RIVER_BOT` như Concept c1!)
    Gc.box((0.5 * (-HX - 9.15), 0.5 * (-HY - 8.70), 0.5 * (-0.70 + 1.38)), (-9.15 - (-HX), -8.70 - (-HY), 2.08), "gunmetal", c=0.015)
    Gc.box((0.5 * (-2.70 + X_PIER_L), 0.5 * (-HY - 8.70), 0.5 * (Z_RIVER_BOT + Z_CHASSIS)), (X_PIER_L - (-2.70), -8.70 - (-HY), Z_CHASSIS - Z_RIVER_BOT), "gunmetal", c=0.015)
    # Vách hậu tối tôn bánh răng đồng trong hốc trái (`y = -8.74`)
    Gc.box((-5.92, -8.74, 0.34), (6.36, 0.08, 2.06), "recess_dark", c=0.01)

    # (D) Khung Hốc Bánh Răng Gầm Phải (`y_open ∈ [-4.75, +5.35], z_open ∈ [-0.70, +1.38], x ∈ [+8.52, +HX]`)
    # Sàn đáy dưới hốc phải (`z ∈ [Z_BOT, -0.71]`)
    Gc.box((0.5 * (8.52 + HX), 0.5 * (Y_PIER_R + HY), 0.5 * (Z_BOT - 0.71)), (HX - 8.52, HY - Y_PIER_R, -0.71 - Z_BOT), "gunmetal", c=0.015)
    # Dầm mí trên hốc phải (`z ∈ [+1.39, Z_CHASSIS]`)
    Gc.box((0.5 * (8.52 + HX), 0.5 * (Y_PIER_R + HY), 0.5 * (1.39 + Z_CHASSIS)), (HX - 8.52, HY - Y_PIER_R, Z_CHASSIS - 1.39), "gunmetal", c=0.015)
    # Khối trụ trước-phải (`x ∈ [+8.42, +HX], y ∈ [Y_PIER_R, -4.77]`) đóng vai trò trụ má phải cầu thang phải đúng `c4`!
    Gc.box((0.5 * (8.42 + HX), 0.5 * (Y_PIER_R - 4.77), 0.5 * (-0.70 + 1.38)), (HX - 8.42, -4.77 - Y_PIER_R, 2.08), "gunmetal", c=0.018)
    # Khối trụ hậu-phải (`x ∈ [+8.52, +HX], y ∈ [+5.37, +HY]`)
    Gc.box((0.5 * (8.52 + HX), 0.5 * (5.37 + HY), 0.5 * (-0.70 + 1.38)), (HX - 8.52, HY - 5.37, 2.08), "gunmetal", c=0.018)
    # Vách hậu tối tôn 6 bánh răng chạm lọng trong hốc phải (`x = +8.54`)
    Gc.box((8.54, 0.30, 0.34), (0.08, 10.06, 2.06), "recess_dark", c=0.01)

    # (E) Thềm Neo Thuyền (`z = Z_LANDING = +0.24 m`) & Khay Lòng Sông Hằng (`z ∈ [Z_RIVER_BOT, Z_RIVERBED]`)
    # Thềm neo thuyền dưới chân 2 cầu thang (`x ∈ [X_PIER_L + 0.02, +9.45], y ∈ [Y_RIVER_BACK, Y_RET - 0.02], z ∈ [Z_RIVER_BOT, Z_LANDING]`)
    Gc.box(
        (0.5 * (X_PIER_L + 0.02 + 9.45), 0.5 * (Y_RIVER_BACK + Y_RET - 0.02), 0.5 * (Z_RIVER_BOT + Z_LANDING)),
        (9.45 - (X_PIER_L + 0.02), (Y_RET - 0.02) - Y_RIVER_BACK, Z_LANDING - Z_RIVER_BOT),
        "gunmetal",
        c=0.018,
    )
    # Đáy khay lòng sông Hằng đúc đặc liền mạch xuống `Z_RIVER_BOT` (`z ∈ [Z_RIVER_BOT, Z_RIVERBED = -0.46]`) không tạo hốc hẫng dưới gầm mà vẫn phơi lộ trọn 100% dòng sóng đồng!
    Gc.box(
        (0.5 * (X_PIER_L + 0.02 + 9.45), 0.5 * (-HY + Y_RIVER_BACK - 0.02), 0.5 * (Z_RIVER_BOT + Z_RIVERBED)),
        (9.45 - (X_PIER_L + 0.02), (Y_RIVER_BACK - 0.02) - (-HY), Z_RIVERBED - Z_RIVER_BOT),
        "gunmetal",
        c=0.016,
    )
    # Gờ môi thép mảnh ở mặt cắt trước (`z ∈ [Z_RIVERBED, -0.35]`) & gờ khóa phải khay sông (`z ∈ [Z_RIVERBED, +0.06]`)
    Gc.box((0.5 * (X_PIER_L + 0.02 + 9.45), -HY + 0.06, 0.5 * (Z_RIVERBED - 0.35)), (9.45 - (X_PIER_L + 0.02), 0.12, -0.35 - Z_RIVERBED), "aged_bronze", c=0.01)
    Gc.box((9.35, 0.5 * (-HY + Y_RIVER_BACK), 0.5 * (Z_RIVERBED + 0.06)), (0.20, Y_RIVER_BACK - (-HY), 0.06 - Z_RIVERBED), "gunmetal", c=0.014)

    # (F) Mặt Sàn Sân Thép Giật Cấp Tầng 2 (`z ∈ [Z_CHASSIS + 0.005, Z_COURT = +1.70 m]`)
    # Sàn chính sân rèn (`x ∈ [-9.46, +9.42], y ∈ [Y_RET, +9.68]`) + Cánh sàn trên hốc bánh răng trái (`x ∈ [-9.46, X_PIER_L - 0.10], y ∈ [-9.68, Y_RET - 0.01]`)
    Gc.box(
        (0.5 * (-9.46 + 9.42), 0.5 * (Y_RET + 9.68), 0.5 * (Z_CHASSIS + 0.005 + Z_COURT)),
        (9.42 - (-9.46), 9.68 - Y_RET, Z_COURT - (Z_CHASSIS + 0.005)),
        "steel_deck",
        c=0.016,
    )
    Gc.box(
        (0.5 * (-9.46 + X_PIER_L - 0.10), 0.5 * (-9.68 + Y_RET - 0.01), 0.5 * (Z_CHASSIS + 0.005 + Z_COURT)),
        ((X_PIER_L - 0.10) - (-9.46), (Y_RET - 0.01) - (-9.68), Z_COURT - (Z_CHASSIS + 0.005)),
        "steel_deck",
        c=0.016,
    )
    Gc.build(ctx, "CW_chassis_body", base_grp, uv=0.34, smooth=False)

    # Nẹp sườn đồng đứng, viền cửa hốc & hàng đinh tán đồng nổi 3D trên vỏ hộp bệ (`CW_chassis_rivets_and_ribs`)
    Grv = rkp.Geo()
    # Nẹp đứng tán đinh dọc tường chắn sân trước `y = Y_RET` và dọc mặt bến neo thuyền `y = Y_RIVER_BACK`
    for x_rib in (-0.45, 0.85, 2.15, 5.95):
        Grv.box((x_rib, Y_RET - 0.03, 0.5 * (Z_LANDING + Z_CHASSIS)), (0.10, 0.05, Z_CHASSIS - Z_LANDING - 0.08), "brass_warm", c=0.008)
    for xr_rv in np.linspace(X_PIER_L + 0.25, 9.20, 26):
        Grv.box((float(xr_rv), Y_RIVER_BACK - 0.02, Z_LANDING - 0.10), (0.048, 0.048, 0.048), "brass_gold", c=0.008)
    for xr_l in np.linspace(-HX + 0.22, X_PIER_L - 0.18, 17):
        Grv.box((float(xr_l), -HY - 0.02, Z_CHASSIS - 0.08), (0.048, 0.048, 0.048), "brass_gold", c=0.008)
    for yr_r in np.linspace(Y_PIER_R + 0.22, HY - 0.22, 34):
        Grv.box((HX + 0.02, float(yr_r), Z_CHASSIS - 0.08), (0.048, 0.048, 0.048), "brass_gold", c=0.008)
    # Cọc bích đồng buộc dây neo thuyền trên thềm phải
    Grv.lathe(
        Matrix.Translation((6.05, Y_RIVER_BACK + 0.28, Z_LANDING)),
        [(0.01, 0.0), (0.11, 0.0), (0.08, 0.16), (0.13, 0.20), (0.01, 0.22)],
        16,
        "brass_gold",
        cap=True,
    )
    Grv.build(ctx, "CW_chassis_rivets_and_ribs", base_grp, uv=0.55, smooth=False)

    # 3.2. Bốn Bảng Đồng Trơn Không Chữ Ở 4 Mặt Hông/Hậu Bệ (`CW_brass_plaque_blank_0..3` — Luật L4 `blank engraved plaques only`)
    plaque_specs = [
        ("CW_brass_plaque_blank_0", (9.12, -5.85, 0.52), (0.04, 0.86, 0.30), 0.0),
        ("CW_brass_plaque_blank_1", (HX + 0.03, 7.65, 0.45), (0.04, 1.05, 0.34), 0.0),
        ("CW_brass_plaque_blank_2", (0.0, HY + 0.03, 0.45), (1.15, 0.04, 0.34), 0.0),
        ("CW_brass_plaque_blank_3", (-HX - 0.03, 0.0, 0.45), (0.04, 1.15, 0.34), 0.0),
    ]
    for pnm, pc, psz, prz in plaque_specs:
        Gplq = rkp.Geo()
        Gplq.box(pc, psz, "brass_gold", rz=prz, c=0.01)
        Gplq.build(ctx, pnm, base_grp, uv=0.6, smooth=False)

    # 3.3. Hai Cầu Thang Thép–Đồng Tán Đinh Liền Mạch (`CW_stair_left_solid` 8 bậc, `CW_stair_right_solid` 6 bậc, `2-manifold` kín 100%)
    def _build_monolithic_stepped_stair(name: str, x0: float, x1: float, y_bot: float, y_top: float, n_steps: int) -> None:
        # Đúc lăng trụ mặt cắt bậc thang dọc Y kéo ngang từ x0 tới x1 -> 1 khối đa diện đơn nguyên khối 100% 2-manifold (`0` khe hở gầm!)
        Gst = rkp.Geo()
        prof_yz = [(y_bot, Z_LANDING - 0.02)]
        for i in range(n_steps):
            ya = y_bot + (y_top - y_bot) * (i / float(n_steps))
            yb = y_bot + (y_top - y_bot) * ((i + 1) / float(n_steps))
            zt = Z_LANDING + (Z_COURT - Z_LANDING) * ((i + 1) / float(n_steps))
            prof_yz.append((ya, zt))
            prof_yz.append((yb, zt))
        prof_yz.append((y_top, Z_LANDING - 0.02))

        vL = [Gst.bm.verts.new((x0, yy, zz)) for yy, zz in prof_yz]
        vR = [Gst.bm.verts.new((x1, yy, zz)) for yy, zz in prof_yz]
        m_len = len(prof_yz)
        for k in range(m_len):
            kn = (k + 1) % m_len
            is_tread = (k >= 1 and k < m_len - 1 and k % 2 == 1)
            Gst.face([vL[k], vR[k], vR[kn], vL[kn]], "steel_deck" if is_tread else "gunmetal")
        Gst.face(list(reversed(vL)), "gunmetal")
        Gst.face(vR, "gunmetal")
        Gst.build(ctx, name, base_grp, uv=0.45, smooth=False)

    _build_monolithic_stepped_stair("CW_stair_left_solid", -2.28, -0.58, Y_RIVER_BACK + 0.16, Y_RET + 0.02, 8)
    _build_monolithic_stepped_stair("CW_stair_right_solid", 6.25, 8.38, Y_RIVER_BACK + 0.18, Y_RET + 0.02, 6)

    # 3.4. Bể Tôi Thép Cơ Khí 2 Tầng Tán Đinh (`CW_quench_trough`, `2-manifold` kín 100%)
    # Đặt giữa 2 cầu thang tựa sát tường chắn sân trước (`x ∈ [2.25, 5.85], y ∈ [-6.95, -5.28]`), lòng bể khoét âm chứa nước tôi thép!
    Gqt = rkp.Geo()
    tx0, tx1 = 2.25, 5.85
    ty0, ty1 = -6.95, -5.28
    tz_bot = Z_LANDING - 0.02
    tz_top = Z_COURT + 0.38
    wall_t = 0.24
    tz_well = Z_COURT - 0.12
    # Đúc bể khoét lòng nguyên khối bằng lưới 3x3 ô XY (8 ô thành bể cao `tz_top`, 1 ô lòng giữa cao `tz_well` -> 100% 2-manifold!)
    xs_q = [tx0, tx0 + wall_t, tx1 - wall_t, tx1]
    ys_q = [ty0, ty0 + wall_t, ty1 - wall_t, ty1]
    # Hộp chân đế đặc từ `tz_bot` lên `tz_well - 0.02`
    Gqt.box((0.5 * (tx0 + tx1), 0.5 * (ty0 + ty1), 0.5 * (tz_bot + tz_well - 0.02)), (tx1 - tx0, ty1 - ty0, (tz_well - 0.02) - tz_bot), "gunmetal", c=0.02)
    # Lòng nước tôi thép đặc từ `tz_well` lên `tz_top - 0.10`
    Gqt.box((0.5 * (xs_q[1] + xs_q[2]), 0.5 * (ys_q[1] + ys_q[2]), 0.5 * (tz_well + tz_top - 0.10)), (xs_q[2] - xs_q[1] - 0.02, ys_q[2] - ys_q[1] - 0.02, (tz_top - 0.10) - tz_well), "ganges_wave_patina", c=0.01)
    # 4 thành bể trên thép–đồng hun cổ đầm chắc từ `tz_well` lên `tz_top` đúng Concept c4
    Gqt.box((0.5 * (tx0 + tx1), 0.5 * (ty0 + ys_q[1]), 0.5 * (tz_well + tz_top)), (tx1 - tx0, wall_t, tz_top - tz_well), "aged_bronze", c=0.015)
    Gqt.box((0.5 * (tx0 + tx1), 0.5 * (ys_q[2] + ty1), 0.5 * (tz_well + tz_top)), (tx1 - tx0, wall_t, tz_top - tz_well), "aged_bronze", c=0.015)
    Gqt.box((0.5 * (tx0 + xs_q[1]), 0.5 * (ys_q[1] + ys_q[2]), 0.5 * (tz_well + tz_top)), (wall_t, (ys_q[2] - ys_q[1]) - 0.01, tz_top - tz_well), "aged_bronze", c=0.015)
    Gqt.box((0.5 * (xs_q[2] + tx1), 0.5 * (ys_q[1] + ys_q[2]), 0.5 * (tz_well + tz_top)), (wall_t, (ys_q[2] - ys_q[1]) - 0.01, tz_top - tz_well), "aged_bronze", c=0.015)
    Gqt.build(ctx, "CW_quench_trough", base_grp, uv=0.45, smooth=False)

    # 3.5. Dòng Sông Hằng Sóng Đồng Trượt Mượt (`CW_ganges_wave_0..2`, `3` dải sóng đúc đặc `2-manifold` 100%)
    wave_objs: list[bpy.types.Object] = []
    wave_bands = [
        ("CW_ganges_wave_0", -9.75, -8.98, 0.0, "ganges_wave_brass"),
        ("CW_ganges_wave_1", -9.05, -8.22, 2.1, "ganges_wave_patina"),
        ("CW_ganges_wave_2", -8.28, -7.46, 4.2, "ganges_wave_brass"),
    ]
    for w_nm, wy0, wy1, w_seed, w_mat in wave_bands:
        Gwv = rkp.Geo()
        wx0, wx1 = -1.92, 8.88
        nx_w, ny_w = 44, 8

        def zf_wave(x: float, y: float, sd: float = w_seed) -> float:
            # Sóng đồng gợn hình sin mượt hai đầu vuốt êm xuống lòng máng để khi trượt ±0.28m không bao giờ thò ra ngoài gờ chắn!
            edge_fade = math.sin(math.pi * max(0.0, min(1.0, (x - wx0) / (wx1 - wx0)))) ** 0.55
            crest = (
                0.075 * math.sin(x * 2.35 + y * 1.4 + sd)
                + 0.038 * math.cos(x * 4.70 - y * 2.2 + sd * 1.7)
            )
            return Z_WATER - 0.02 + crest * edge_fade

        Gwv.heightfield(wx0, wy0, wx1, wy1, nx_w, ny_w, zf_wave, w_mat, skirt_z=Z_RIVERBED + 0.03)
        w_ob = Gwv.build(ctx, w_nm, root, uv=0.42, smooth=True)
        wave_objs.append(w_ob)

    # Đá cuội đồng cổ hai đầu bến sông Hằng + Guồng bánh xe nước đồng ở cửa sông trái (`CW_river_waterwheel_spinner` `2-manifold`)
    Grk = rkp.Geo()
    for rx, ry, rr in ((-1.75, -8.05, 0.28), (-1.25, -7.75, 0.22), (6.55, -8.35, 0.26), (8.25, -9.25, 0.25)):
        Grk.lathe(
            Matrix.Translation((rx, ry, Z_RIVERBED + 0.02)),
            [(0.01, 0.0), (rr, 0.06), (rr * 0.88, 0.26), (rr * 0.42, 0.42), (0.01, 0.46)],
            10,
            "aged_bronze",
            cap=True,
        )
    Grk.build(ctx, "CW_river_bronze_boulders", base_grp, uv=0.6, smooth=False)

    Gww = rkp.Geo()
    M_ww = Matrix.Rotation(math.pi * 0.5, 4, "X")
    Gww.lathe(M_ww, [(0.01, -0.14), (0.14, -0.14), (0.14, 0.14), (0.01, 0.14)], 16, "brass_gold", cap=True)
    for kp in range(8):
        ap = 2.0 * math.pi * kp / 8.0
        Gww.box((0.28 * math.cos(ap), 0.0, 0.28 * math.sin(ap)), (0.28, 0.22, 0.045), "copper_armor", c=0.008, M=Matrix.Rotation(ap, 4, "Y"))
    ww_ob = Gww.build(ctx, "CW_river_waterwheel_spinner", root, uv=0.55, smooth=False, location=(-1.85, -9.15, 0.18))
    ww_ob.rotation_mode = "QUATERNION"
    ww_ob.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

    # 3.6. Thuyền Ván Nan Sông Hằng Nẹp Đồng Tán Đinh (`CW_river_boat` + `CW_river_boat_hull` `2-manifold` kín 100%, khớp OVL 1:1!)
    boat_pos = (0.52, -8.62, Z_WATER + 0.10)
    boat_yaw = math.radians(-11.0)
    boat_grp = rkp.group(ctx, "CW_river_boat", root)
    boat_grp.location = boat_pos
    boat_grp.rotation_mode = "QUATERNION"
    boat_grp.rotation_quaternion = Quaternion(Vector((0.0, 0.0, 1.0)), boat_yaw)

    # Đúc thân thuyền hai đầu nhọn khoét lòng nguyên khối `2-manifold` (`open_edges == 0, non_manifold_edges == 0`)
    Gbh = rkp.Geo()
    L_half = 2.75
    W_half = 0.62
    nu_b = 18
    # Lưới mặt cắt ngang 7 điểm từ mạn trái -> lòng trái -> đáy lòng -> lòng phải -> mạn phải (khép mặt kín 2 đầu mũi!)
    sec_rings = []
    for i in range(1, nu_b):
        u = -1.0 + 2.0 * i / float(nu_b)  # (-1, +1)
        xx = L_half * u
        shape = math.cos(u * math.pi * 0.5) ** 0.72
        sheer = 0.20 * (u * u)
        w_out = max(0.08, W_half * shape)
        w_in = max(0.04, (W_half - 0.085) * shape)
        z_keel = -0.22 + 0.16 * (u * u)
        z_gun = 0.30 + sheer
        z_floor = z_keel + 0.08
        prof_pts = [
            (xx, -w_out * 0.35, z_keel),
            (xx, -w_out, z_gun * 0.35),
            (xx, -w_out * 1.03, z_gun),
            (xx, -w_in, z_gun - 0.02),
            (xx, -w_in * 0.55, z_floor),
            (xx, +w_in * 0.55, z_floor),
            (xx, +w_in, z_gun - 0.02),
            (xx, +w_out * 1.03, z_gun),
            (xx, +w_out, z_gun * 0.35),
            (xx, +w_out * 0.35, z_keel),
        ]
        sec_rings.append([Gbh.bm.verts.new(p) for p in prof_pts])

    v_bow_L = Gbh.bm.verts.new((-L_half - 0.14, 0.0, 0.54))
    v_stern_R = Gbh.bm.verts.new((+L_half + 0.14, 0.0, 0.54))
    n_p = len(sec_rings[0])
    for r_i in range(len(sec_rings) - 1):
        ra, rb = sec_rings[r_i], sec_rings[r_i + 1]
        for k in range(n_p):
            kn = (k + 1) % n_p
            m_strake = "brass_warm" if k in (2, 7) else ("wood_bronze" if k in (0, 1, 8, 9) else "aged_bronze")
            Gbh.face([ra[k], rb[k], rb[kn], ra[kn]], m_strake)
    # Khép mũi trái & mũi phải bằng quạt tam giác sạch `2-manifold`
    for k in range(n_p):
        kn = (k + 1) % n_p
        Gbh.face([v_bow_L, sec_rings[0][k], sec_rings[0][kn]], "brass_gold")
        Gbh.face([v_stern_R, sec_rings[-1][kn], sec_rings[-1][k]], "brass_gold")
    Gbh.build(ctx, "CW_river_boat_hull", boat_grp, uv=0.48, smooth=False)

    # 3 Ghế ngang nẹp đồng + 5 sườn cong đồng trong lòng thuyền + Dây cáp đồng neo thuyền
    Gbd = rkp.Geo()
    for sx_seat, sw_seat in ((-1.25, 0.84), (0.0, 1.06), (1.25, 0.84)):
        Gbd.box((sx_seat, 0.0, 0.24), (0.24, sw_seat, 0.05), "wood_bronze", c=0.01)
        Gbd.box((sx_seat, 0.0, 0.27), (0.06, sw_seat * 0.96, 0.02), "brass_gold", c=0.004)
    Gbd.build(ctx, "CW_river_boat_seats", boat_grp, uv=0.5, smooth=False)

    Gmr = rkp.Geo()
    rope_pts = [
        (3.22, -9.06, 0.54),
        (4.35, -8.58, 0.24),
        (5.35, -7.85, 0.22),
        (6.05, Y_RIVER_BACK + 0.28, Z_LANDING + 0.14),
    ]
    Gmr.tube(rope_pts, 0.026, 8, "brass_warm", cap=True)
    Gmr.build(ctx, "CW_boat_mooring_chain", base_grp, uv=0.7, smooth=True)

    # 3.7. Con Lắc Đồng Hồ Trong Khoang Gầm Trái (`CW_pendulum`)
    p_piv = Vector(next(o["pivot_m"] for o in spec["oscillations"] if o["part"] == "CW_pendulum"))
    Gpd = rkp.Geo()
    Gpd.beam((0.0, 0.0, 0.0), (0.0, 0.0, -1.42), 0.055, 0.045, "steel_bright")
    Gpd.lathe(
        Matrix.Translation((0.0, 0.0, -1.46)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -0.06), (0.34, -0.05), (0.34, 0.05), (0.01, 0.06)],
        24,
        "brass_gold",
        cap=True,
    )
    pend_ob = Gpd.build(ctx, "CW_pendulum", root, uv=0.5, smooth=True, location=tuple(p_piv))
    pend_ob.rotation_mode = "QUATERNION"
    pend_ob.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

    return pend_ob, wave_objs, boat_grp, (ww_ob, 2)


# ---------------- 4. Nướng Clip Chuyển Động `idle` Khép Khít Vòng Lặp (`0,000° / 0,000 mm` Giật!) ----------------

def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    rot_osc_objs: list[tuple[bpy.types.Object, str]],
    wave_objs: list[bpy.types.Object],
    boat_ob: bpy.types.Object,
    spinners: list[tuple[bpy.types.Object, int]],
) -> int:
    fps = int(spec.get("fps", 24))
    dur = float(spec.get("idle_duration_sec", 8.0))
    n_frames = int(round(dur * fps))
    osc_map = {o["part"]: o for o in spec["oscillations"]}
    sp_spec_map = {s["part"]: s for s in spec["spinners"]}

    anim_targets: list[bpy.types.Object] = (
        list(gear_objs.values())
        + [ob for ob, _ in rot_osc_objs]
        + list(wave_objs)
        + [boat_ob]
        + [sp_ob for sp_ob, _ in spinners]
    )

    actions: dict[str, bpy.types.Action] = {}
    for ob in anim_targets:
        ob.rotation_mode = "QUATERNION"
        ob.animation_data_create()
        act = bpy.data.actions.new(f"{ob.name}|idle")
        ob.animation_data.action = act
        actions[ob.name] = act

    prev_quat: dict[str, Quaternion] = {}
    spinner_base_quats = {sp_ob.name: sp_ob.rotation_quaternion.copy() for sp_ob, _ in spinners}
    rot_osc_base_quats = {ob.name: ob.rotation_quaternion.copy() for ob, _ in rot_osc_objs}
    wave_base_loc = [w.location.copy() for w in wave_objs]
    boat_base_loc = boat_ob.location.copy()
    boat_base_quat = boat_ob.rotation_quaternion.copy()

    for f in range(n_frames + 1):
        # Đảm bảo tại khung cuối f == n_frames góc và vị trí trùng tuyệt đối 100% với f == 0!
        u_periodic = 0.0 if f == n_frames else (f / float(n_frames))
        u_linear = f / float(n_frames)

        for g in spec["gears"]:
            gid = g["id"]
            ob = gear_objs[gid]
            ang = float(g.get("phase_deg", 0.0)) + (float(g["turns_per_idle"]) * 360.0 * u_linear)
            q = place_gear_at_angle(ob, tuple(g["center_m"]), tuple(g["axis"]), ang)
            if gid in prev_quat and prev_quat[gid].dot(q) < 0.0:
                q = Quaternion((-q.w, -q.x, -q.y, -q.z))
                ob.rotation_quaternion = q
            prev_quat[gid] = q.copy()
            ob.keyframe_insert("rotation_quaternion", frame=f)

        for osc_ob, osc_key in rot_osc_objs:
            os_cfg = osc_map[osc_key]
            phi = 2.0 * math.pi * int(os_cfg["cycles_per_idle"]) * u_periodic + float(os_cfg.get("phase_rad", 0.0))
            ang_rad = math.radians(float(os_cfg["amplitude_deg"]) * math.sin(phi))
            qo = rot_osc_base_quats[osc_key] @ Quaternion(Vector(os_cfg["axis"]).normalized(), ang_rad)
            if osc_key in prev_quat and prev_quat[osc_key].dot(qo) < 0.0:
                qo = Quaternion((-qo.w, -qo.x, -qo.y, -qo.z))
            prev_quat[osc_key] = qo.copy()
            osc_ob.rotation_quaternion = qo
            osc_ob.keyframe_insert("rotation_quaternion", frame=f)

        for wi, w_ob in enumerate(wave_objs):
            w_key = f"CW_ganges_wave_{wi}"
            ws = osc_map[w_key]
            phi = 2.0 * math.pi * int(ws["cycles_per_idle"]) * u_periodic + float(ws.get("phase_rad", 0.0))
            dx = float(ws.get("amp_x_m", 0.24)) * math.sin(phi)
            dy = float(ws.get("amp_y_m", 0.04)) * math.cos(phi)
            dz = float(ws.get("amp_z_m", 0.035)) * math.sin(phi)
            bw = wave_base_loc[wi]
            w_ob.location = Vector((bw.x + dx, bw.y + dy, bw.z + dz))
            w_ob.keyframe_insert("location", frame=f)

        bs = osc_map["CW_river_boat"]
        b_phi = 2.0 * math.pi * int(bs["cycles_per_idle"]) * u_periodic + float(bs.get("phase_rad", 0.0))
        b_dz = float(bs["amp_z_m"]) * math.sin(b_phi)
        b_pitch = math.radians(float(bs.get("pitch_deg", 1.8)) * math.cos(b_phi))
        boat_ob.location = Vector((boat_base_loc.x, boat_base_loc.y, boat_base_loc.z + b_dz))
        qb = boat_base_quat @ Quaternion(Vector((0.0, 1.0, 0.0)), b_pitch)
        if "CW_river_boat" in prev_quat and prev_quat["CW_river_boat"].dot(qb) < 0.0:
            qb = Quaternion((-qb.w, -qb.x, -qb.y, -qb.z))
        prev_quat["CW_river_boat"] = qb.copy()
        boat_ob.rotation_quaternion = qb
        boat_ob.keyframe_insert("location", frame=f)
        boat_ob.keyframe_insert("rotation_quaternion", frame=f)

        for sp_ob, sp_turns_default in spinners:
            sp_key = sp_ob.name
            sp_cfg = sp_spec_map.get(sp_key, {})
            sp_axis = Vector(sp_cfg.get("axis", [0.0, 0.0, 1.0])).normalized()
            sp_turns = int(sp_cfg.get("turns_per_idle", sp_turns_default))
            sp_rad = math.radians(float(sp_turns) * 360.0 * u_linear)
            qs = spinner_base_quats[sp_key] @ Quaternion(sp_axis, sp_rad)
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


# ---------------- 5. Kiểm Định Hình Học Tự Động `.qa.json` (`2-manifold`, `BVH == 0`, Tán Me `360°`, Hướng Cửa Lò) ----------------

def _build_qa_report(
    scene: bpy.types.Scene,
    gear_objs: dict[str, bpy.types.Object],
    spinners: list[tuple[bpy.types.Object, int]],
    tree_info: dict,
    mouth_dot: float,
    tris: int,
) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_chassis_body",
        "CW_stair_left_solid",
        "CW_stair_right_solid",
        "CW_quench_trough",
        "CW_river_boat_hull",
        "CW_ganges_wave_0",
        "CW_ganges_wave_1",
        "CW_ganges_wave_2",
        "CW_l_workshop_plinth",
        "CW_armored_gable_roof",
        "CW_anvil_bronze_pedestal",
        "CW_anvil_292bce",
        "CW_wootz_furnace_dome",
        "CW_furnace_hearth",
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
    for sp_ob, _t in spinners:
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
        for nm in (
            "CW_chassis_body",
            "CW_stair_left_solid",
            "CW_stair_right_solid",
            "CW_quench_trough",
            "CW_l_workshop_plinth",
            "CW_anvil_bronze_pedestal",
            "CW_camshaft_stanchion",
            "CW_furnace_hearth",
        )
        if nm in by_name
    }
    gear_wall_overlaps: list[str] = []
    for gid, gob in gear_objs.items():
        gb = single_bvh(gob)
        for wnm, wb in wall_bvhs.items():
            ov = gb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}:{len(ov)}")

    return {
        "triangles": tris,
        "gears_count": len(gear_objs),
        "spinners_count": len(spinners),
        "l_house_unified": ("CW_l_workshop_plinth" in closed and closed["CW_l_workshop_plinth"]["open_edges"] == 0),
        "furnace_mouth_to_anvil_dot": mouth_dot,
        "closed": closed,
        "open_gears": open_gears,
        "open_augers": open_augers,
        "gear_wall_overlaps": gear_wall_overlaps,
        "tree_open_edges": tree_info["tree_open_edges"],
        "tree_detached_islands": tree_info["tree_detached_islands"],
        "canopy_span_x_m": tree_info["canopy_span_x_m"],
        "canopy_span_y_m": tree_info["canopy_span_y_m"],
        "canopy_xy_aspect": tree_info["canopy_xy_aspect"],
    }


# ---------------- 6. Điểm Vào Chính `export_horological_idle_glb` (`JPEG + Draco`, Xóa Nháp `finally`) ----------------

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

        pend_ob, wave_objs, boat_ob, river_ww_sp = build_chassis_stairs_trough_ganges_and_boat(ctx, root, mon, spec)
        roof_spinners = cwf.build_l_workshop_and_ribbed_armor_roof(ctx, root, mon)
        cwf.build_wootz_farm_tools_and_workshop_props(ctx, mon)
        hammer_arm_ob, rocker_ob, anvil_spinners = cwf.build_292bce_anvil_and_camshaft_hammer(ctx, root, mon, spec)
        bellows_L_ob, bellows_R_ob, cruc_sp, mouth_dot = cwf.build_wootz_furnace_crucibles_and_bellows(ctx, root, mon, spec)
        tree_info = cwf.build_clockwork_tamarind_tree_360(ctx, mon)

        spinners = roof_spinners + anvil_spinners + [cruc_sp, river_ww_sp]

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
            raise RuntimeError(f"Vượt ngân sách 900.000 tam giác cho Bản cơ khí E4-A: {tris}")

        qa_report = _build_qa_report(scene, gear_objs, spinners, tree_info, mouth_dot, tris)

        rot_osc_objs = [
            (pend_ob, "CW_pendulum"),
            (hammer_arm_ob, "CW_trip_hammer_arm"),
            (rocker_ob, "CW_anvil_rocker_link"),
            (bellows_L_ob, "CW_forge_bellows_top_L"),
            (bellows_R_ob, "CW_forge_bellows_top_R"),
        ]
        n_anim = _bake_seamless_idle_clip(spec, gear_objs, rot_osc_objs, wave_objs, boat_ob, spinners)

        bpy.ops.export_scene.gltf(
            filepath=str(out_glb),
            export_format="GLB",
            use_visible=True,
            export_yup=True,
            export_apply=False,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
            export_image_format="JPEG",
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
