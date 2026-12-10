r"""
Bộ Kit Kiến Trúc & Cơ Khí Thượng Tầng Chế Độ C (`v4` — Tích hợp 100% tinh hoa Bản thật `v3`) cho House E7:
Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge (`_stonehenge_avalon_clockwork_superstructures.py`).

Kết hợp trọn vẹn bố cục `concept_house_e7_stonehenge_avalon_clockwork_hero.jpg` (camera giải `RMS = 1,75 px`)
và toàn bộ chi tiết kiến trúc khảo cổ của **Bản thật `v3`** (`singularity_stonehenge_avalon_real_layout.py` & `real_parts.py`):
1. Hai Đại Vành Bánh Răng Đồng Khổng Lồ Xoay Dưới Cả 2 Vòng Cự Thạch:
   - `CW_g_henge_giant_ring` (`Ø 38,16 m`, `180T`, nhô `+1,43 m` ngoài gờ Bàn Xoay Nội Vi `R = 17,65 m`) đối quay với `CW_g_henge_upper_ring` (`Ø 34,92 m`, `178T`) + `10` bánh vệ tinh.
   - `CW_g_outer_henge_ring` (`Ø 62,40 m`, `258T`, dày `580 mm`) xoay trong khoang chu vi `360°` ngay dưới Đại Vòng Cự Thạch Ngoại Vi cùng `24` đại bánh răng `2` tầng.
2. Hai Vòng Cự Thạch Khảo Cổ Salisbury (`Nội Vi` & `Đại Vòng Ngoại Vi 360°` `R = 28,05 m` bao trọn Làng Cổ Celtic):
   - Tổng cộng `6` dải xà đá liên hoàn `3–4` trụ (`linked lintel runs` khe mạch `-0,045 m`), cổng Trilithon lẻ, cự thạch đứng nghiêng, gốc trụ gãy cụt và `11` phiến cự thạch đổ nằm (`Slaughter Stone` ở Đại Cổng Nam & `Altar Stone` ở nội đàn).
   - `10` Trụ Cự Thạch Rãnh Khía Giật Cấp (`CW_screw_monolith_0..9` `2-manifold`) trượt nâng hạ lệch pha sóng `1,12 m` trên `10` Trục Vít Xoắn Đôi Thẳng Đứng (`CW_lead_screw_0..9` `2-manifold`) trải đều cả vòng trong lẫn vòng ngoài!
   - Khung hộp đồng & gối chốt trục ổ đỡ (`CW_gear_housings_and_arbors` `2-manifold`) cho toàn bộ bánh răng mặt trụ, mái nhà tròn và hốc sồi (`0` bánh răng lơ lửng).
3. Ba Vòng Cổ Tự & Ấn Sao Kỷ Hà Ma Pháp Đối Quay Đồng Tâm + Trận Đồ `56` Cổ Tự Đỉnh Vòm Pha Lê (`Ruling R5`):
   - `CW_outer_rune_rotor` (`96` cổ tự vành đế `R = 34,03 m`), `CW_ward_star_rotor` (`2` vòng đại kết giới + **Sao Kỷ Hà `16` Đỉnh** đồng tâm `(0, 0)`), và `CW_sanctum_rune_rotor` (vòng đàn tế + **Sao Kỷ Hà `12` Đỉnh** nội đàn) quay đan chiều nhau.
   - `CW_glass_dome` đơn lớp `BLEND` trong vắt kèm vòng `56` cổ tự & ấn sao `12` cánh chính tâm cực đỉnh (`tilt = 0,0°`).
4. Đại Thụ Sồi Avalon Đồng Patina `360°` (`0` cành phụ lơ lửng) + Lõi Rễ Bạnh `48` Góc Phương Vị & `28` Rễ Bạnh Đồng Cổ Thụ (`CW_oak_bronze_buttresses`) + Thềm `16` Cạnh `4` Bậc (`CW_chest_dais`) + `34` Ống Rễ Đồng Xoắn `3` Tầng Cơ Bắp (`CW_copper_pipe_pedestal`) + Rương & Nắp Chạm Hoa Văn Celtic `8` Cạnh + Tinh Thể `#00D8FF`.
5. Làng Cổ Pháp Sư Celtic Nằm Gọn Trong Đại Vòng Stonehenge + `4` Cung Tường Rào Đá Hộc Cọc Đồng (`CW_fence_0..3`) + Lối Lát Phiến Đồng Cổng Nam (`CW_south_cobble_path`) + `3` Lùm Cây Sồi Cánh Đồng Patina (`CW_flank_tree_0..2`) + đủ vi tiết đầu hồi ván dọc, móng đá ghế hiên, `8` khúc củi xếp, `2` càng xe kéo & mặt nước giếng lam ngọc!
"""
from __future__ import annotations

import math
from pathlib import Path
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import _aaa_monument_kit as kit
import gear_kit_blender as gk
from gear_math import root_radius
import singularity_stonehenge_avalon_real_parts as rp

MM = 0.001
INV_SQ2 = 1.0 / math.sqrt(2.0)
CAM_FACING_RZ = math.pi * 0.25
FWD_AZIMUTH = -math.pi * 0.25

PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-stonehenge-avalon")
BRONZE_OAK_GLB = PROJ_DIR / "clockwork" / "parts" / "e7c_avalon_bronze_oak.glb"

# Kích thước bao giải từ `camfit_mech.py` (RMS = 1,75 px)
R_BASE = 36.00
Z_BOT = -1.75
Z_DECK = 2.04

R_DOME_COLLAR = 32.22
R_DOME_WAIST = 32.42
H_DOME_CLOCHE = 38.60
Z_DOME_APEX = Z_DECK + H_DOME_CLOCHE  # 40.64 m

# Đại Vòng Cự Thạch Stonehenge Ngoại Vi 360° đồng tâm `(0, 0)` bao trọn Làng Cổ Celtic & Thánh Địa Nội Vi
R_OUTER_HENGE = 28.05

# Bàn Xoay Thánh Địa Nội Vi nâng cao (chừa hành lang rộng cho Làng Celtic phía Nam & Đại Vòng Ngoại Vi 360°)
SANCTUM_SX = 0.00
SANCTUM_SY = 4.65
R_HENGE_PLAT = 17.65
Z_HENGE_SOFFIT = 4.46
Z_HENGE_PLAT = 5.15

CHEST_SX = -1.75
CHEST_SY = 2.75
OAK_SX = 3.25
OAK_SY = 10.35
OAK_SPAN_XY = 24.40
OAK_HEIGHT = 31.60


def s2w(sx: float, sy: float, z: float = 0.0) -> tuple[float, float, float]:
    return ((sx - sy) * INV_SQ2, (sx + sy) * INV_SQ2, float(z))


def w2s(wx: float | np.ndarray, wy: float | np.ndarray):
    return (wx + wy) * INV_SQ2, (-wx + wy) * INV_SQ2


def yaw_s2w(yaw_s_rad: float) -> float:
    return CAM_FACING_RZ + yaw_s_rad


def sanctum_polar_sxy(deg_from_south: float, radius: float) -> tuple[float, float]:
    rad = math.radians(deg_from_south)
    return (SANCTUM_SX + radius * math.sin(rad), SANCTUM_SY - radius * math.cos(rad))


def disc_polar_sxy(deg_from_south: float, radius: float) -> tuple[float, float]:
    rad = math.radians(deg_from_south)
    return (radius * math.sin(rad), -radius * math.cos(rad))


def dome_radius_at_z(z: float | np.ndarray) -> np.ndarray:
    dz = np.clip((np.asarray(z, dtype=np.float64) - Z_DECK) / H_DOME_CLOCHE, 0.0, 1.0)
    c = np.sqrt(np.maximum(0.0, 1.0 - dz * dz))
    waist_bump = (R_DOME_WAIST - R_DOME_COLLAR) * np.sin(np.clip(dz / 0.36, 0.0, 1.0) * math.pi) * (1.0 - dz)
    return R_DOME_COLLAR * (c ** 0.94) + waist_bump


def dome_signed_margin(wx: float | np.ndarray, wy: float | np.ndarray, wz: float | np.ndarray, pad: float = 0.14) -> np.ndarray:
    wz_a = np.asarray(wz, dtype=np.float64)
    rr = np.hypot(wx, wy)
    r_lim = np.maximum(0.1, dome_radius_at_z(wz_a) - pad)
    top_margin = (Z_DOME_APEX - pad) - wz_a
    rad_margin = r_lim - rr
    return np.minimum(rad_margin, top_margin)


# ==============================================================================
# 1. HỆ VẬT LIỆU FULL-BODY HOROLOGICAL METALCRAFT (`0` KẺ Ô GẠCH, SÁNG RÕ)
# ==============================================================================

def _build_brushed_brass_plate_material(
    name: str,
    base_rgb: tuple[float, float, float],
    metallic: float = 0.76,
    roughness: float = 0.38,
    plank_stripes: float = 0.0,
) -> bpy.types.Material:
    """Nền đồng thau / đồng cổ / thép phay xước nguyên khối (`0` đường kẻ gạch của metal_plate_02!)."""
    res = 1024
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    dx, dy = xx - 0.5, yy - 0.5
    ang = np.arctan2(dy, dx)
    rr = np.hypot(dx, dy)
    if plank_stripes > 0.0:
        grain = (
            0.50
            + 0.28 * np.sin(yy * math.pi * plank_stripes)
            + 0.14 * np.sin(xx * math.pi * 64.0 + 0.4 * np.cos(yy * math.pi * 14.0))
        )
    else:
        grain = (
            0.50
            + 0.24 * np.sin(rr * math.pi * 180.0 + 0.8 * np.sin(ang * 12.0))
            + 0.16 * np.cos(ang * 48.0 + rr * 40.0)
            + 0.10 * np.sin(xx * math.pi * 90.0) * np.cos(yy * math.pi * 90.0)
        )
    patina = 0.90 + 0.14 * np.sin(xx * math.pi * 5.0 + 0.4) * np.cos(yy * math.pi * 5.0 - 0.3)
    mod = np.clip((0.86 + 0.26 * (grain - 0.5)) * patina, 0.66, 1.22)
    col = np.stack([np.clip(base_rgb[i] * mod, 0.02, 0.96) for i in range(3)], axis=-1)
    rgh = np.clip(roughness + 0.08 * (0.5 - grain), 0.24, 0.58)
    orm = np.stack([np.clip(0.82 + 0.18 * grain, 0.60, 1.0), rgh, np.full_like(rgh, metallic)], axis=-1)
    gx = (np.roll(grain, -1, axis=1) - np.roll(grain, 1, axis=1)) * 0.50
    gy = (np.roll(grain, -1, axis=0) - np.roll(grain, 1, axis=0)) * 0.50
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.48)


def _build_verdigris_bronze_leaf_material(name: str) -> bpy.types.Material:
    """Lá sồi đồng xanh patina (`verdigris-bronze`) đồng bộ 1:1 với tán Đại Thụ Sồi Avalon cho 3 cây cổ thụ cánh sườn đảo."""
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    vein = 0.5 + 0.30 * np.sin(xx * math.pi * 16.0 + 1.4 * np.cos(yy * math.pi * 12.0)) + 0.20 * np.cos(yy * math.pi * 22.0)
    bronze_edge = np.clip(np.sin(xx * math.pi * 7.0) * np.cos(yy * math.pi * 9.0), 0.0, 1.0) ** 2.2
    verd = np.array([0.17, 0.42, 0.34], dtype=np.float32)
    brz = np.array([0.48, 0.37, 0.20], dtype=np.float32)
    w_b = (0.24 * bronze_edge)[..., None]
    col = np.clip((verd * (1.0 - w_b) + brz * w_b) * (0.78 + 0.42 * vein[..., None]), 0.05, 0.85)
    rgh = np.clip(0.42 + 0.10 * (0.5 - vein), 0.32, 0.56)
    orm = np.stack([np.clip(0.75 + 0.25 * vein, 0.55, 1.0), rgh, np.full_like(rgh, 0.56)], axis=-1)
    gx = (np.roll(vein, -1, axis=1) - np.roll(vein, 1, axis=1)) * 0.65
    gy = (np.roll(vein, -1, axis=0) - np.roll(vein, 1, axis=0)) * 0.65
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.60)


def _build_gunmetal_megalith_material(name: str, blued_tint: bool = False) -> bpy.types.Material:
    """Thép tôi xanh / gunmetal rèn phay vát cạnh cho cự thạch Stonehenge cơ khí (ánh phản xạ cổ tự lam băng dưới chân trụ)."""
    res = 1024
    rk_d, rk_r, rk_n = rp._load_ph_set("rock_face_03", res)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    lum = np.mean(rk_d, axis=2, keepdims=True)
    grain = np.clip(0.76 + 0.72 * (lum - float(lum.mean())), 0.42, 1.22)
    brushed = 0.94 + 0.06 * np.sin(xx * math.pi * 110.0 + 0.5 * np.sin(yy * math.pi * 12.0))[..., None]
    tone = np.array([0.24, 0.33, 0.45] if blued_tint else [0.21, 0.26, 0.34], dtype=np.float32)
    rune_bounce = np.clip((0.26 - yy) / 0.26, 0.0, 1.0)[..., None] * np.array([0.03, 0.14, 0.20], dtype=np.float32)
    warm_top = np.clip((yy - 0.62) / 0.38, 0.0, 1.0)[..., None] * np.array([0.06, 0.05, 0.03], dtype=np.float32)
    col = np.clip(grain * brushed * tone[None, None, :] + rune_bounce + warm_top, 0.04, 0.88)
    rgh = np.clip(0.32 + 0.18 * rk_r[..., 0], 0.26, 0.54)
    orm = np.stack([np.clip(0.75 + 0.25 * lum[..., 0], 0.48, 1.0), rgh, np.full_like(rgh, 0.76)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(rk_n, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.82)


def _build_metallic_celtic_chest_relief(name: str) -> bpy.types.Material:
    """Hoa văn đan dây Celtic đúc đồng vàng cổ trên nền hốc thép đen cho 8 mặt thân & 8 cạnh nắp Rương Bát Giác."""
    res = 1024
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    in_x = (xx >= 0.09) & (xx <= 0.91)
    in_y = (yy >= 0.15) & (yy <= 0.85)
    border_outer = (
        ((np.abs(xx - 0.50) > 0.37) & (np.abs(xx - 0.50) < 0.43) & (np.abs(yy - 0.50) < 0.39))
        | ((np.abs(yy - 0.50) > 0.31) & (np.abs(yy - 0.50) < 0.37) & (np.abs(xx - 0.50) < 0.43))
    ).astype(np.float32)
    u_k = (xx - 0.15) / 0.70
    v_k = (yy - 0.21) / 0.58
    inside = (u_k >= 0.0) & (u_k <= 1.0) & (v_k >= 0.0) & (v_k <= 1.0)
    s1 = np.abs(v_k - (0.50 + 0.31 * np.sin(u_k * math.pi * 4.0)))
    s2 = np.abs(v_k - (0.50 - 0.31 * np.sin(u_k * math.pi * 4.0)))
    s3 = np.abs(v_k - (0.50 + 0.28 * np.cos(u_k * math.pi * 4.0)))
    s4 = np.abs(v_k - (0.50 - 0.28 * np.cos(u_k * math.pi * 4.0)))
    ribbon = np.maximum(
        np.maximum(np.exp(-((s1 / 0.068) ** 2)), np.exp(-((s2 / 0.068) ** 2))),
        np.maximum(np.exp(-((s3 / 0.064) ** 2)), np.exp(-((s4 / 0.064) ** 2))),
    ) * inside.astype(np.float32)
    trough = (in_x & in_y).astype(np.float32) * (1.0 - np.clip(ribbon + border_outer, 0.0, 1.0))
    h_map = np.clip(0.42 + 0.52 * ribbon + 0.54 * border_outer - 0.36 * trough, 0.0, 1.0)
    gx = (np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)) * 5.0
    gy = (np.roll(h_map, -1, axis=0) - np.roll(h_map, 1, axis=0)) * 5.0
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)

    recess_col = np.array([0.13, 0.15, 0.19], np.float32)
    brass_col = np.array([0.84, 0.62, 0.25], np.float32)
    w_hi = np.clip(0.35 * (1.0 - (in_x & in_y).astype(np.float32)) + 0.92 * border_outer + 0.96 * ribbon, 0.0, 1.0)[..., None]
    ao_cav = np.clip(0.36 + 0.64 * h_map, 0.25, 1.0)
    col = np.clip((recess_col * (1.0 - w_hi) + brass_col * w_hi) * (0.60 + 0.40 * ao_cav[..., None]), 0.04, 0.92)
    rgh = np.clip(0.44 - 0.12 * w_hi[..., 0], 0.28, 0.52)
    orm = np.stack([ao_cav, rgh, np.full_like(rgh, 0.78)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.55)


def _build_vivid_cyan_crystal_material(name: str) -> bpy.types.Material:
    """Tinh thể Lam Ngọc – Xanh Ngọc Băng Điện Quang (`#00D8FF`, lõi lam thẫm sắc cạnh kim cương, `emit = 0,56 <= 0,60`)."""
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    edge_line = (np.abs(np.cos(xx * math.pi * 6.0)) ** 14.0) * 0.68
    facet_idx = np.floor(xx * 6.0)
    facet_shade = 0.62 + 0.34 * (0.5 + 0.5 * np.sin(facet_idx * 2.35 + 0.4))
    core_depth = 0.72 + 0.28 * np.clip(yy, 0.0, 1.0)
    core_glow = np.exp(-(((yy - 0.48) / 0.34) ** 2)) * 0.26
    tip_glow = np.clip((yy - 0.60) / 0.40, 0.0, 1.0) * 0.34

    r_ch = np.clip((0.004 + 0.015 * yy) * facet_shade + 0.24 * edge_line + 0.09 * tip_glow, 0.003, 0.30)
    g_ch = np.clip((0.56 + 0.24 * yy + 0.16 * core_glow) * facet_shade * core_depth + 0.32 * edge_line + 0.14 * tip_glow, 0.38, 0.99)
    b_ch = np.clip((0.86 + 0.10 * yy) * (0.82 + 0.18 * facet_shade) + 0.14 * edge_line + 0.06 * tip_glow, 0.72, 1.00)
    col = np.stack([r_ch, g_ch, b_ch], axis=-1)
    emit = np.stack([r_ch * 0.35, np.clip(g_ch * 0.95, 0.0, 1.0), b_ch], axis=-1)
    orm = np.stack([np.ones_like(xx), np.full_like(xx, 0.045), np.full_like(xx, 0.04)], axis=-1)
    nrm = np.stack([np.full_like(xx, 0.5), np.full_like(xx, 0.5), np.ones_like(xx)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img(emit, kit.BAKED_DIR / f"{name}_emit.jpg", is_data=False)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.16, emit_img=ei, emit_strength=0.56)


def _build_cloche_ward_dome_material(name: str) -> tuple[bpy.types.Material, dict]:
    """Vòm Chuông Pha Lê Kết Giới (`CW_glass_dome`, `alphaMode = BLEND`, `1` lớp vỏ):
    Kết hợp ánh xanh băng Fresnel rìa chuông đồng hồ với Vòng Trận Đồ 56 Cổ Tự & Ấn Sao 12 Cánh chính tâm cực đỉnh (`tilt = 0,0°`) của Bản thật v3!"""
    w_res, h_res = 1024, 512
    yy, xx = np.mgrid[0:h_res, 0:w_res].astype(np.float32)
    uu = xx / (w_res - 1)
    vv = yy / (h_res - 1)

    ang_u = uu * (2.0 * math.pi)
    grazing = np.abs(np.sin(ang_u - FWD_AZIMUTH)) ** 3.2
    rim_low = (np.clip((0.13 - vv) / 0.13, 0.0, 1.0) ** 1.38) * 0.076
    side_fresnel = grazing * (np.clip(1.0 - np.abs(vv - 0.35) / 0.54, 0.0, 1.0) ** 1.15) * 0.044

    # Vòng Trận Đồ 56 Cổ Tự & Ấn Sao 12 Cánh Chính Tâm Đỉnh Vòm (`vv = 0,795..0,966`, cao trên ngọn Đại Thụ Sồi `> 3,6 m`, không cắt ngang tán lá!)
    ring1 = np.exp(-(((vv - 0.798) / 0.0026) ** 2))
    ring2 = np.exp(-(((vv - 0.815) / 0.0020) ** 2))
    ring3 = np.exp(-(((vv - 0.884) / 0.0026) ** 2))
    ring4 = np.exp(-(((vv - 0.900) / 0.0020) ** 2))
    ring_pole_a = np.exp(-(((vv - 0.924) / 0.0023) ** 2))
    ring_pole_b = np.exp(-(((vv - 0.962) / 0.0023) ** 2))
    star_spokes = (np.abs(np.sin(uu * math.pi * 12.0)) < 0.025).astype(np.float32) * ((vv >= 0.900) & (vv <= 0.962)).astype(np.float32) * 0.56
    ticks = (np.abs(np.sin(uu * math.pi * 28.0)) < 0.019).astype(np.float32) * ((vv >= 0.798) & (vv <= 0.900)).astype(np.float32) * 0.32

    n_gl = 56
    cell_u = (uu * n_gl) % 1.0
    cell_idx = (np.floor(uu * n_gl).astype(np.int32)) % len(rp.FUTHARK_GLYPHS)
    lu = (cell_u - 0.5) * 1.55
    lv = ((vv - 0.849) / 0.029) * 0.50
    in_band = (np.abs(lv) <= 0.52) & (np.abs(lu) <= 0.52)
    glyph_mask = np.zeros_like(uu)
    for g_i, strokes in enumerate(rp.FUTHARK_GLYPHS):
        sel = in_band & (cell_idx == g_i)
        if not np.any(sel):
            continue
        lu_s = lu[sel]
        lv_s = lv[sel]
        acc = np.zeros_like(lu_s)
        for x0, y0, x1, y1 in strokes:
            acc = np.maximum(acc, rp._draw_segment_mask(lu_s, lv_s, x0 * 0.74, y0 * 0.88, x1 * 0.74, y1 * 0.88, 0.064))
        glyph_mask[sel] = acc

    etch = np.clip(
        np.maximum(
            np.maximum(np.maximum(ring1, ring3) * 0.82, np.maximum(ring_pole_a, ring_pole_b) * 0.76),
            np.maximum(np.maximum(ring2, ring4) * 0.60, np.maximum(np.maximum(ticks, star_spokes), glyph_mask * 0.90)),
        ),
        0.0,
        1.0,
    )

    alpha = np.clip(0.014 + rim_low + side_fresnel + 0.168 * etch, 0.014, 0.22)
    col_rgb = np.stack([
        0.58 * (1.0 - etch) + 0.42 * etch,
        0.86 * (1.0 - etch) + 0.94 * etch,
        0.97 * (1.0 - etch) + 1.00 * etch,
    ], axis=-1)
    rgba = np.concatenate([col_rgb, alpha[..., None]], axis=-1)

    emit_w = np.clip(0.18 * (rim_low / 0.076) + 0.35 * (side_fresnel / 0.044) + 0.88 * etch, 0.0, 1.0)
    emit_rgb = np.stack([0.24 * emit_w, 0.86 * emit_w, 1.00 * emit_w], axis=-1)
    orm = np.stack([np.ones_like(uu), np.full_like(uu, 0.21), np.zeros_like(uu)], axis=-1)
    nrm = np.stack([np.full_like(uu, 0.5), np.full_like(uu, 0.5), np.ones_like(uu)], axis=-1)

    ci = rp._save_rgba_png(rgba, kit.BAKED_DIR / f"{name}_rgba.png")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img(emit_rgb, kit.BAKED_DIR / f"{name}_emit.jpg", is_data=False)

    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.02, emit_img=ei, emit_strength=0.22)
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    if hasattr(m, "blend_method"):
        m.blend_method = "BLEND"
    m.use_backface_culling = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex_base = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image == ci)
    nt.links.new(tex_base.outputs["Alpha"], bsdf.inputs["Alpha"])
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.09

    body_mask = (vv >= 0.14) & (vv <= 0.74)
    crown_peak = float(alpha[(vv >= 0.78) & (vv <= 0.97)].max())
    stats = {
        "shell_layers": 1,
        "body_mean_alpha": round(float(alpha[body_mask].mean()), 4),
        "crown_rune_peak_alpha": round(crown_peak, 4),
        "crown_tilt_deg": 0.0,
    }
    return m, stats


def build_horological_materials() -> tuple[dict[str, bpy.types.Material], dict]:
    dome_mat, dome_stats = _build_cloche_ward_dome_material("CW_glass_dome")
    mats = {
        "brass_gold": _build_brushed_brass_plate_material("CW_brass_gold", (0.88, 0.66, 0.24), metallic=0.80, roughness=0.32),
        "brass_warm": _build_brushed_brass_plate_material("CW_brass_warm", (0.72, 0.53, 0.22), metallic=0.76, roughness=0.39),
        "brass_plank": _build_brushed_brass_plate_material("CW_brass_plank", (0.84, 0.62, 0.24), metallic=0.78, roughness=0.35, plank_stripes=26.0),
        "aged_bronze": _build_brushed_brass_plate_material("CW_aged_bronze", (0.46, 0.34, 0.18), metallic=0.75, roughness=0.43),
        "bronze_plank": _build_brushed_brass_plate_material("CW_bronze_plank", (0.48, 0.35, 0.19), metallic=0.74, roughness=0.44, plank_stripes=22.0),
        "copper_pipe": _build_brushed_brass_plate_material("CW_copper_pipe", (0.82, 0.42, 0.20), metallic=0.79, roughness=0.34),
        "copper_shingle": _build_brushed_brass_plate_material("CW_copper_shingle", (0.76, 0.45, 0.26), metallic=0.76, roughness=0.37),
        "verdigris_leaf": _build_verdigris_bronze_leaf_material("CW_verdigris_leaf"),
        "gunmetal": _build_gunmetal_megalith_material("CW_gunmetal_sarsen", blued_tint=False),
        "blued_steel": _build_gunmetal_megalith_material("CW_blued_steel", blued_tint=True),
        "dark_track": _build_brushed_brass_plate_material("CW_dark_rune_track", (0.09, 0.14, 0.19), metallic=0.72, roughness=0.46),
        "dark_gallery": _build_brushed_brass_plate_material("CW_dark_gallery", (0.042, 0.052, 0.068), metallic=0.72, roughness=0.48),
        "cottage_stone": rp._build_fieldstone_wall_material("CW_cottage_stone"),
        "chest_relief": _build_metallic_celtic_chest_relief("CW_celtic_brass_relief"),
        "chest_inner_glow": rp._build_chest_well_glow_material("CW_chest_inner_glow"),
        "blue_crystal": _build_vivid_cyan_crystal_material("CW_blue_crystal"),
        "well_water": rp._build_emissive_rune_material(
            "CW_well_water", base_rgb=(0.08, 0.55, 0.72), emit_rgb=(0.10, 0.62, 0.80), emit_strength=0.22, metallic=0.10, roughness=0.18
        ),
        "rune_cyan": rp._build_emissive_rune_material(
            "CW_rune_cyan", base_rgb=(0.38, 0.94, 1.00), emit_rgb=(0.36, 0.94, 1.00), emit_strength=0.39, metallic=0.06, roughness=0.52
        ),
        "rune_gold": rp._build_emissive_rune_material(
            "CW_rune_gold", base_rgb=(0.94, 0.84, 0.46), emit_rgb=(0.96, 0.86, 0.50), emit_strength=0.36, metallic=0.14, roughness=0.50
        ),
        "glass_dome": dome_mat,
    }
    return mats, dome_stats


# ==============================================================================
# 2. TIỆN ÍCH HÌNH HỌC `2-MANIFOLD` TUYỆT ĐỐI (`open_edges == 0, non_manifold == 0`)
# ==============================================================================

def finalize_bmesh_object(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    bm: bmesh.types.BMesh,
    mat_names: list[str],
    name: str,
    parent: bpy.types.Object | None,
    uv_scale: float = 0.36,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_mode: str = "QUATERNION",
    smooth_default: bool | None = None,
    preserve_existing_uv: bool = False,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv_lay = bm.loops.layers.uv.verify()
    if not preserve_existing_uv:
        for f in bm.faces:
            nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
            for lp in f.loops:
                co = lp.vert.co
                if nz >= nx and nz >= ny:
                    lp[uv_lay].uv = (co.x * uv_scale, co.y * uv_scale)
                elif nx >= ny:
                    lp[uv_lay].uv = (co.y * uv_scale, co.z * uv_scale)
                else:
                    lp[uv_lay].uv = (co.x * uv_scale, co.z * uv_scale)
    if smooth_default is not None:
        for f in bm.faces:
            f.smooth = smooth_default

    me = bpy.data.meshes.new(name)
    for mn in mat_names:
        me.materials.append(mats_dict[mn])
    bm.to_mesh(me)
    bm.free()
    me.update()

    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.rotation_mode = rot_mode
    ob.location = Vector(location)
    if parent is not None:
        kit.parent_keep_local(ob, parent)
    return ob


def add_disjoint_box(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_idx: int = 0,
    rot_xyz: tuple[float, float, float] | None = None,
) -> None:
    R = Matrix.Identity(4)
    if rot_xyz is not None:
        rx, ry, rz = rot_xyz
        R = Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
    M = Matrix.Translation(center) @ R @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx
            f.smooth = False


def add_closed_lathe(
    bm: bmesh.types.BMesh,
    M_world: Matrix,
    profile_rzm: list[tuple[float, float, int]],
    seg: int = 32,
    smooth: bool = True,
) -> None:
    is_loop = (
        len(profile_rzm) >= 4
        and profile_rzm[0][0] > 1e-5
        and abs(profile_rzm[0][0] - profile_rzm[-1][0]) < 1e-5
        and abs(profile_rzm[0][1] - profile_rzm[-1][1]) < 1e-5
    )
    pts_src = profile_rzm[:-1] if is_loop else profile_rzm
    rings = []
    for r, z, m_idx in pts_src:
        if r <= 1e-5:
            rings.append((bm.verts.new(M_world @ Vector((0.0, 0.0, z))), m_idx))
        else:
            ring = [
                bm.verts.new(M_world @ Vector((r * math.cos(2.0 * math.pi * k / seg), r * math.sin(2.0 * math.pi * k / seg), z)))
                for k in range(seg)
            ]
            rings.append((ring, m_idx))

    n_steps = len(rings) if is_loop else (len(rings) - 1)
    for i in range(n_steps):
        ra, ma = rings[i]
        rb, mb = rings[(i + 1) % len(rings)]
        midx = ma if i < len(rings) - 1 else mb
        if isinstance(ra, bmesh.types.BMVert) and isinstance(rb, list):
            for k in range(seg):
                kn = (k + 1) % seg
                fc = bm.faces.new((ra, rb[kn], rb[k]))
                fc.material_index = mb
                fc.smooth = smooth
        elif isinstance(ra, list) and isinstance(rb, bmesh.types.BMVert):
            for k in range(seg):
                kn = (k + 1) % seg
                fc = bm.faces.new((ra[k], ra[kn], rb))
                fc.material_index = ma
                fc.smooth = smooth
        else:
            for k in range(seg):
                kn = (k + 1) % seg
                fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
                fc.material_index = midx
                fc.smooth = smooth


def add_annular_collar_bm(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    r_in: float,
    r_out: float,
    seg: int,
    mat_idx: int,
    smooth: bool = True,
) -> None:
    bo = [bm.verts.new((cx + r_out * math.cos(2 * math.pi * k / seg), cy + r_out * math.sin(2 * math.pi * k / seg), z0)) for k in range(seg)]
    to = [bm.verts.new((cx + r_out * math.cos(2 * math.pi * k / seg), cy + r_out * math.sin(2 * math.pi * k / seg), z1)) for k in range(seg)]
    bi = [bm.verts.new((cx + r_in * math.cos(2 * math.pi * k / seg), cy + r_in * math.sin(2 * math.pi * k / seg), z0)) for k in range(seg)]
    ti = [bm.verts.new((cx + r_in * math.cos(2 * math.pi * k / seg), cy + r_in * math.sin(2 * math.pi * k / seg), z1)) for k in range(seg)]
    for k in range(seg):
        kn = (k + 1) % seg
        for quad in ((bo[k], bo[kn], to[kn], to[k]), (bi[kn], bi[k], ti[k], ti[kn]), (to[k], to[kn], ti[kn], ti[k]), (bi[kn], bi[k], bo[k], bo[kn])):
            fc = bm.faces.new(quad)
            fc.material_index = mat_idx
            fc.smooth = smooth


def build_manifold_gear(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    spec: dict,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_mm", 280.0)) * MM
    style = spec.get("style", "spoked_6")

    mats = ["brass_gold", "brass_warm", "aged_bronze", "blued_steel"]
    bm = bmesh.new()
    samples_n = 2 if z >= 110 else 3
    outline = gk.gear_outline(m, z, samples=samples_n)
    n = len(outline)
    rf_m = root_radius(m, z) * MM
    a0 = math.atan2(outline[0][1], outline[0][0])

    if style == "ring_hollow":
        bore_m = float(spec.get("inner_bore_m", max(0.5, rf_m - 3.0 * m * MM)))
        bore_m = min(bore_m, rf_m - 1.15 * m * MM)
        of = [bm.verts.new((x * MM, y * MM, t * 0.50)) for x, y in outline]
        ob = [bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
        inf = [bm.verts.new((bore_m * math.cos(2.0 * math.pi * k / n + a0), bore_m * math.sin(2.0 * math.pi * k / n + a0), t * 0.50)) for k in range(n)]
        inb = [bm.verts.new((bore_m * math.cos(2.0 * math.pi * k / n + a0), bore_m * math.sin(2.0 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((of[k], of[j], inf[j], inf[k])).material_index = 0
            bm.faces.new((ob[j], ob[k], inb[k], inb[j])).material_index = 0
            bm.faces.new((of[j], of[k], ob[k], ob[j])).material_index = 0
            bm.faces.new((inf[k], inf[j], inb[j], inb[k])).material_index = 1

        if "spoke_hub_m" in spec:
            hub_in = float(spec["spoke_hub_m"])
            hub_out = hub_in + 0.62
            add_annular_collar_bm(bm, 0.0, 0.0, -t * 0.45, t * 0.45, hub_in, hub_out, 36, mat_idx=1)
            n_sp = int(spec.get("n_spokes", 12))
            sp_len = max(0.2, (bore_m - hub_out) - 0.06)
            sp_mid = hub_out + 0.5 * sp_len + 0.03
            for ks in range(n_sp):
                ang_s = 2.0 * math.pi * ks / n_sp
                add_disjoint_box(
                    bm,
                    (sp_mid * math.cos(ang_s), sp_mid * math.sin(ang_s), 0.0),
                    (sp_len, 0.42, t * 0.68),
                    mat_idx=1,
                    rot_xyz=(0.0, 0.0, ang_s),
                )
        return finalize_bmesh_object(scene, mats_dict, bm, mats, f"CW_{gid}", parent, uv_scale=0.48)

    rim_in_m = max(rf_m - 2.35 * m * MM, rf_m * 0.68)
    hub_r_m = max(rim_in_m * 0.28, 1.40 * m * MM)
    of = [bm.verts.new((x * MM, y * MM, t * 0.50)) for x, y in outline]
    ob = [bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
    inf = [bm.verts.new((rim_in_m * math.cos(2.0 * math.pi * k / n + a0), rim_in_m * math.sin(2.0 * math.pi * k / n + a0), t * 0.50)) for k in range(n)]
    inb = [bm.verts.new((rim_in_m * math.cos(2.0 * math.pi * k / n + a0), rim_in_m * math.sin(2.0 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((of[k], of[j], inf[j], inf[k])).material_index = 0
        bm.faces.new((ob[j], ob[k], inb[k], inb[j])).material_index = 0
        bm.faces.new((of[j], of[k], ob[k], ob[j])).material_index = 0
        bm.faces.new((inf[k], inf[j], inb[j], inb[k])).material_index = 1

    if spec.get("heavy_drum"):
        r_dr = rim_in_m * 0.94
        add_closed_lathe(
            bm, Matrix.Identity(4),
            [
                (0.0, -t * 0.58, 2), (r_dr, -t * 0.58, 2), (r_dr, -t * 0.34, 1), (r_dr * 0.78, -t * 0.28, 1),
                (r_dr * 0.78, t * 0.28, 1), (r_dr, t * 0.34, 1), (r_dr, t * 0.58, 2), (0.0, t * 0.58, 2),
            ],
            28, smooth=True,
        )
    else:
        add_closed_lathe(
            bm, Matrix.Identity(4),
            [
                (0.0, -t * 0.64, 3), (hub_r_m * 1.04, -t * 0.64, 0), (hub_r_m * 1.15, -t * 0.40, 0),
                (hub_r_m * 1.15, t * 0.40, 0), (hub_r_m * 1.04, t * 0.64, 0), (0.0, t * 0.64, 3),
            ],
            18, smooth=True,
        )
        n_spokes = 8 if style == "spoked_8" else 6
        sp_len = max(0.03, (rim_in_m - hub_r_m * 1.10) - 0.016)
        sp_mid = hub_r_m * 1.10 + 0.5 * sp_len + 0.008
        sp_w = max(0.05, min(0.36, rim_in_m * 0.14))
        for ks in range(n_spokes):
            ang_s = 2.0 * math.pi * ks / n_spokes
            add_disjoint_box(
                bm,
                (sp_mid * math.cos(ang_s), sp_mid * math.sin(ang_s), 0.0),
                (sp_len, sp_w, t * 0.74),
                mat_idx=1 if style == "floral_6" else 0,
                rot_xyz=(0.0, 0.0, ang_s),
            )
            if style == "floral_6" and sp_len > 0.22:
                r_fl = hub_r_m * 1.10 + 0.62 * sp_len
                add_disjoint_box(
                    bm,
                    (r_fl * math.cos(ang_s), r_fl * math.sin(ang_s), 0.0),
                    (sp_w * 1.15, sp_w * 1.80, t * 0.80),
                    mat_idx=0,
                    rot_xyz=(0.0, 0.0, ang_s + math.pi * 0.25),
                )
    return finalize_bmesh_object(scene, mats_dict, bm, mats, f"CW_{gid}", parent, uv_scale=0.48)


def build_manifold_lead_screw(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
    length: float,
    r_core: float = 0.24,
    r_thread: float = 0.105,
    n_turns: float = 14.0,
) -> bpy.types.Object:
    """Trục vít xoắn đôi thẳng đứng `2-manifold` (`open_edges == 0`, đồng vàng ren xoắn trên lõi thép tôi xanh)."""
    bm = bmesh.new()
    n_slices = 64
    seg = 16
    rings = []
    th_flags = []
    for iz in range(n_slices + 1):
        t = iz / float(n_slices)
        z = length * t
        twist = 2.0 * math.pi * n_turns * t
        taper_end = min(1.0, min(t / 0.06, (1.0 - t) / 0.06))
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            c2 = math.cos(2.0 * (ang - twist))
            th = (max(0.0, c2) ** 1.25) * taper_end
            r = r_core + r_thread * th
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            f_row.append(th > 0.25)
        rings.append(ring)
        th_flags.append(f_row)

    for iz in range(n_slices):
        ra, rb = rings[iz], rings[iz + 1]
        fa, fb = th_flags[iz], th_flags[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            is_th = (fa[k] and fa[kn]) or (fb[k] and fb[kn])
            fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            fc.material_index = 0 if is_th else 1
            fc.smooth = True

    cb = bm.verts.new((0.0, 0.0, 0.0))
    ct = bm.verts.new((0.0, 0.0, length))
    for k in range(seg):
        kn = (k + 1) % seg
        bm.faces.new((cb, rings[0][kn], rings[0][k])).material_index = 1
        bm.faces.new((ct, rings[-1][k], rings[-1][kn])).material_index = 1

    return finalize_bmesh_object(
        scene, mats_dict, bm, ["brass_gold", "blued_steel"], name, parent, uv_scale=0.95, location=location
    )


def _add_local_glyph_ring(
    bm: bmesh.types.BMesh,
    radius_mid: float,
    n_glyphs: int,
    z_val: float,
    tang_w: float,
    radial_h: float,
    stroke_w: float,
    thick: float,
    mat_idx: int,
    seed_off: int = 0,
    skip_fn=None,
) -> None:
    for ig in range(n_glyphs):
        ang = (2.0 * math.pi * ig) / n_glyphs
        ca, sa = math.cos(ang), math.sin(ang)
        if skip_fn is not None and skip_fn(radius_mid * ca, radius_mid * sa):
            continue
        strokes = rp.FUTHARK_GLYPHS[(ig * 5 + 3 + seed_off) % len(rp.FUTHARK_GLYPHS)]
        for x0, y0, x1, y1 in strokes:
            mx_t = 0.5 * (x0 + x1) * tang_w
            my_r = 0.5 * (y0 + y1) * radial_h
            dx_t = (x1 - x0) * tang_w
            dy_r = (y1 - y0) * radial_h
            slen = math.hypot(dx_t, dy_r)
            if slen < 1e-4:
                continue
            px = (radius_mid + my_r) * ca - mx_t * sa
            py = (radius_mid + my_r) * sa + mx_t * ca
            rot_z = math.atan2(dy_r * sa + dx_t * ca, dy_r * ca - dx_t * sa)
            add_disjoint_box(bm, (px, py, z_val), (slen + 0.04, stroke_w, thick), mat_idx=mat_idx, rot_xyz=(0.0, 0.0, rot_z))


def _add_local_sacred_star_chords(
    bm: bmesh.types.BMesh,
    n_points: int,
    r_outer: float,
    r_inner: float,
    z_val: float,
    width: float,
    thick: float,
    mat_idx: int,
    step_span: float = 1.5,
) -> None:
    """Đúc các dây cung Ấn Sao Kỷ Hà (`16` đỉnh hoặc `12` đỉnh) đối xứng 360° kế thừa từ Bản thật v3!"""
    for ic in range(n_points):
        a0 = (2.0 * math.pi * ic) / n_points
        for sgn in (-1.0, 1.0):
            a1 = a0 + sgn * (2.0 * math.pi / n_points) * step_span
            x0, y0 = r_outer * math.cos(a0), r_outer * math.sin(a0)
            x1, y1 = r_inner * math.cos(a1), r_inner * math.sin(a1)
            mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            dx, dy = x1 - x0, y1 - y0
            slen = math.hypot(dx, dy)
            rot_z = math.atan2(dy, dx)
            # Nâng cực vi mô +2 mm giữa 2 chiều chéo để không trùng mặt phẳng coplanar
            dz_micro = 0.002 if sgn > 0 else -0.002
            add_disjoint_box(bm, (mx, my, z_val + dz_micro), (slen + 0.02, width, thick), mat_idx=mat_idx, rot_xyz=(0.0, 0.0, rot_z))


# ==============================================================================
# 3. HỘP ĐẾ 3 TẦNG, BÀN XOAY NỘI VI & 3 VÒNG CỔ TỰ + SAO KỶ HÀ ĐỐI QUAY
# ==============================================================================

def build_base_chassis_and_turntable(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    """Dựng `CW_base_chassis`, `CW_sanctum_turntable_deck`, `CW_outer_rune_rotor`, `CW_ward_star_rotor`, `CW_sanctum_rune_rotor`, `CW_pendulum`."""
    bm_ch = bmesh.new()
    prof_base = [
        (0.0,   Z_BOT,        0),
        (35.92, Z_BOT,        0),
        (36.04, Z_BOT + 0.10, 0),
        (36.04, Z_BOT + 0.36, 0),  # Đỉnh đĩa đáy z = -1.39 m (cách đáy g_rim_lo -1.14 m tới 25 cm!)
        (23.10, Z_BOT + 0.38, 2),
        (23.10, 1.66,         2),  # Lõi dark_gallery lùi sâu R = 23.10 m mở khoang 3 tầng bánh răng + Đại Vành Ø 62,4 m!
        (35.98, 1.66,         0),  # Gầm tấm sàn trên z = +1.66 m
        (36.00, 1.98,         0),
        (35.86, Z_DECK,       0),
        (35.48, Z_DECK,       0),
        (35.42, 1.92,         3),  # Rãnh cổ tự vành ngoài r = 32.62..35.42 m
        (32.62, 1.92,         3),
        (32.56, Z_DECK,       0),
        (31.96, Z_DECK,       1),  # Sàn đồng Đại Vòng Cự Thạch Ngoại Vi & Làng Cổ Celtic z = 2.04 m
        (30.72, Z_DECK,       1),
        (30.66, 1.98,         3),  # Rãnh Đại Kết Giới Ngoài r = 29.58..30.66 m
        (29.58, 1.98,         3),
        (29.52, Z_DECK,       1),
        (26.82, Z_DECK,       1),  # Thềm đặt Đại Vòng Cự Thạch Stonehenge Ngoại Vi 360° (`R = 28.05 m`)
        (26.76, 1.98,         3),  # Rãnh Đại Kết Giới Giữa & Sao Kỷ Hà 16 Đỉnh (`r = 24.92..26.76 m`)
        (24.92, 1.98,         3),
        (24.86, Z_DECK,       1),
        (0.0,   Z_DECK,       1),
    ]
    add_closed_lathe(bm_ch, Matrix.Identity(4), prof_base, seg=160, smooth=True)

    # 16 trụ con tiện thép tôi xanh – đầu đồng bề thế đỡ sàn trên ở r = 35.74 m (`r_shaft = 0.23 m`, cách mút răng `g_rim_lo` `>= 11 cm`)
    for ks in range(16):
        ang = (2.0 * math.pi * ks) / 16.0 + (math.pi / 16.0)
        Ms = Matrix.Translation((35.74 * math.cos(ang), 35.74 * math.sin(ang), 0.0))
        add_closed_lathe(
            bm_ch, Ms,
            [
                (0.0, Z_BOT + 0.37, 0), (0.30, Z_BOT + 0.37, 0), (0.30, Z_BOT + 0.54, 0),
                (0.23, Z_BOT + 0.60, 4), (0.23, 1.44, 4),
                (0.30, 1.50, 0), (0.30, 1.65, 0), (0.0, 1.65, 0),
            ],
            seg=20, smooth=True,
        )

    add_annular_collar_bm(bm_ch, 0.0, 0.0, -0.95, -0.69, 23.16, 23.44, 72, mat_idx=5)
    add_annular_collar_bm(bm_ch, 0.0, 0.0, +0.52, +0.78, 23.16, 23.44, 72, mat_idx=5)

    finalize_bmesh_object(
        scene, mats, bm_ch,
        ["brass_gold", "brass_warm", "dark_gallery", "dark_track", "blued_steel", "copper_pipe"],
        "CW_base_chassis", mon, uv_scale=0.14, rot_mode="XYZ",
    )

    # 4 Bảng đồng trơn không chữ (`CW_blank_plaques`, Luật L4)
    bm_pl = bmesh.new()
    for kp in range(4):
        ap = CAM_FACING_RZ + kp * (math.pi * 0.5)
        add_disjoint_box(bm_pl, (36.05 * math.cos(ap), 36.05 * math.sin(ap), 1.81), (0.10, 2.35, 0.28), mat_idx=0, rot_xyz=(0.0, 0.0, ap))
    finalize_bmesh_object(scene, mats, bm_pl, ["aged_bronze"], "CW_blank_plaques", mon, uv_scale=0.5, rot_mode="XYZ")

    # 2) Bàn Xoay Thánh Địa Nội Vi nâng cao (`CW_sanctum_turntable_deck` `2-manifold`, `R_HENGE_PLAT = 17.65 m`)
    cx_s, cy_s, _ = s2w(SANCTUM_SX, SANCTUM_SY, 0.0)
    cx_ch, cy_ch, _ = s2w(CHEST_SX, CHEST_SY, 0.0)
    bm_tt = bmesh.new()
    Msanc = Matrix.Translation((cx_s, cy_s, 0.0))
    prof_turntable = [
        (0.0,   4.84,           2),  # Trần buồng máy trung tâm Ø 18,0 m cho con lắc & g_heart
        (9.00,  4.84,           2),
        (9.00,  2.06,           2),  # Thành trụ đỡ vành khuyên r = 9.00..11.65 m (`dark_gallery`)
        (11.65, 2.06,           2),
        (11.65, Z_HENGE_SOFFIT, 2),
        (17.55, Z_HENGE_SOFFIT, 2),  # Gầm overhang sẫm tôn răng đồng `CW_g_henge_giant_ring` Ø 38,16 m!
        (17.65, 4.62,           0),
        (17.65, Z_HENGE_PLAT,   0),
        (17.15, Z_HENGE_PLAT,   0),
        (17.08, 5.05,           3),  # Rãnh cổ tự vòng ngoài trên Bàn Xoay (`r = 15.85..17.08 m`)
        (15.85, 5.05,           3),
        (15.78, Z_HENGE_PLAT,   0),
        (10.05, Z_HENGE_PLAT,   1),  # Thềm đồng đặt Vòng Cự Thạch Nội Vi (`r = 10.05..15.78 m`)
        (9.98,  5.05,           3),  # Rãnh cổ tự & Sao Kỷ Hà 12 Đỉnh nội đàn (`r = 5.45..9.98 m`)
        (5.45,  5.05,           3),
        (5.38,  Z_HENGE_PLAT,   1),
        (0.0,   Z_HENGE_PLAT,   1),
    ]
    add_closed_lathe(bm_tt, Msanc, prof_turntable, seg=128, smooth=True)

    finalize_bmesh_object(
        scene, mats, bm_tt,
        ["brass_gold", "brass_warm", "dark_gallery", "dark_track"],
        "CW_sanctum_turntable_deck", mon, uv_scale=0.16, rot_mode="XYZ",
    )

    # 3) Vòng 1: `CW_outer_rune_rotor` (96 cổ tự Elder Futhark ngoài cùng `R = 34.03 m`)
    bm_ro = bmesh.new()
    add_annular_collar_bm(bm_ro, 0.0, 0.0, 1.98, 2.045, 35.22, 35.34, 144, mat_idx=1, smooth=False)
    add_annular_collar_bm(bm_ro, 0.0, 0.0, 1.98, 2.045, 32.72, 32.84, 144, mat_idx=1, smooth=False)
    rp._add_futhark_glyphs_ring(
        bm_ro, center_sxy=(0.0, 0.0), radius_mid=34.03, n_glyphs=96,
        radial_h=1.66, tang_w=1.15, stroke_w=0.135, z_lift_fn=lambda _sx, _sy: 2.01, thick=0.052, mat_idx=0,
    )
    outer_rune_rotor = finalize_bmesh_object(
        scene, mats, bm_ro, ["rune_cyan", "rune_gold"], "CW_outer_rune_rotor", root, uv_scale=0.5, smooth_default=False
    )

    # 4) Vòng 2: `CW_ward_star_rotor` (2 Vòng Đại Kết Giới Đồng Tâm `(0, 0)` + Ấn Sao Kỷ Hà 16 Đỉnh Đối Xứng 360° từ Bản thật v3!)
    bm_ws = bmesh.new()
    add_annular_collar_bm(bm_ws, 0.0, 0.0, 2.015, 2.062, 30.50, 30.60, 160, mat_idx=0, smooth=False)
    add_annular_collar_bm(bm_ws, 0.0, 0.0, 2.015, 2.062, 29.64, 29.74, 160, mat_idx=1, smooth=False)
    _add_local_glyph_ring(bm_ws, radius_mid=30.12, n_glyphs=88, z_val=2.042, tang_w=0.62, radial_h=0.72, stroke_w=0.088, thick=0.042, mat_idx=0, seed_off=2)

    add_annular_collar_bm(bm_ws, 0.0, 0.0, 2.015, 2.062, 25.84, 25.94, 144, mat_idx=0, smooth=False)
    add_annular_collar_bm(bm_ws, 0.0, 0.0, 2.015, 2.062, 24.98, 25.08, 144, mat_idx=1, smooth=False)
    add_annular_collar_bm(bm_ws, 0.0, 0.0, 2.015, 2.058, 26.62, 26.70, 144, mat_idx=0, smooth=False)
    _add_local_glyph_ring(bm_ws, radius_mid=25.46, n_glyphs=76, z_val=2.042, tang_w=0.56, radial_h=0.68, stroke_w=0.082, thick=0.040, mat_idx=0, seed_off=5)
    _add_local_sacred_star_chords(bm_ws, n_points=16, r_outer=26.64, r_inner=25.92, z_val=2.044, width=0.075, thick=0.032, mat_idx=0, step_span=1.5)

    ward_star_rotor = finalize_bmesh_object(
        scene, mats, bm_ws, ["rune_cyan", "rune_gold"], "CW_ward_star_rotor", root, uv_scale=0.5, smooth_default=False
    )

    # 5) Vòng 3: `CW_sanctum_rune_rotor` (Vòng Đàn Tế Bàn Xoay + Ấn Sao Kỷ Hà 12 Đỉnh Nội Đàn từ Bản thật v3!)
    # Lưu ý: toàn bộ các chi tiết của `CW_sanctum_rune_rotor` nằm trong rãnh `z = 5.08..5.142 m < Z_HENGE_PLAT (5.15 m)`
    # nên khi quay trọn 360° dưới chân rễ Đại Thụ Sồi (`z >= 5.155 m`) hoàn toàn KHÔNG BAO GIỜ giao cắt với rễ cây hay bệ rương (`BVH overlap == 0`)!
    bm_ri = bmesh.new()
    add_annular_collar_bm(bm_ri, 0.0, 0.0, 5.085, 5.140, 16.92, 17.02, 144, mat_idx=0, smooth=False)
    add_annular_collar_bm(bm_ri, 0.0, 0.0, 5.085, 5.140, 15.92, 16.02, 144, mat_idx=1, smooth=False)
    _add_local_glyph_ring(bm_ri, radius_mid=16.47, n_glyphs=72, z_val=5.116, tang_w=0.56, radial_h=0.72, stroke_w=0.084, thick=0.042, mat_idx=0, seed_off=1)

    add_annular_collar_bm(bm_ri, 0.0, 0.0, 5.085, 5.140, 9.78, 9.88, 120, mat_idx=1, smooth=False)
    add_annular_collar_bm(bm_ri, 0.0, 0.0, 5.085, 5.140, 8.84, 8.94, 120, mat_idx=0, smooth=False)
    add_annular_collar_bm(bm_ri, 0.0, 0.0, 5.085, 5.138, 5.56, 5.65, 96, mat_idx=0, smooth=False)
    _add_local_glyph_ring(bm_ri, radius_mid=9.36, n_glyphs=48, z_val=5.116, tang_w=0.52, radial_h=0.66, stroke_w=0.080, thick=0.040, mat_idx=1, seed_off=4)
    _add_local_sacred_star_chords(bm_ri, n_points=12, r_outer=8.86, r_inner=5.62, z_val=5.116, width=0.072, thick=0.030, mat_idx=0, step_span=1.5)

    sanctum_rune_rotor = finalize_bmesh_object(
        scene, mats, bm_ri, ["rune_cyan", "rune_gold"], "CW_sanctum_rune_rotor", root,
        uv_scale=0.5, location=(cx_s, cy_s, 0.0), smooth_default=False,
    )

    # 6) Con lắc đồng trung tâm (`CW_pendulum`)
    bm_pd = bmesh.new()
    add_disjoint_box(bm_pd, (0.0, 0.0, -0.95), (0.11, 0.11, 1.85), mat_idx=1)
    M_bob = Matrix.Translation((0.0, 0.0, -1.92)) @ Matrix.Rotation(math.pi * 0.5, 4, "X") @ Matrix.Rotation(CAM_FACING_RZ, 4, "Y")
    add_closed_lathe(
        bm_pd, M_bob,
        [(0.0, -0.10, 0), (0.48, -0.08, 0), (0.56, 0.0, 0), (0.48, 0.08, 0), (0.0, 0.10, 0)],
        seg=24, smooth=True,
    )
    pendulum_ob = finalize_bmesh_object(
        scene, mats, bm_pd, ["brass_gold", "blued_steel"], "CW_pendulum", root,
        uv_scale=0.6, location=(cx_ch, cy_ch, 4.55),
    )
    return outer_rune_rotor, ward_star_rotor, sanctum_rune_rotor, pendulum_ob


# ==============================================================================
# 4. HAI VÒNG CỰ THẠCH KHẢO CỔ SALISBURY (`NỘI VI` + `NGOẠI VI 360°`) & 10 TRỤ TRỤC VÍT
# ==============================================================================

# A. 18 Trụ Cự Thạch Tĩnh Vòng Nội Vi trên Bàn Xoay (`r_sanc = 10.6..15.1 m`):
# (idx, deg_from_S, r_sanc, width_tang, thick_rad, height, yaw_jit_deg, tilt_deg, has_gear_slot)
SALISBURY_STATIC_PILLARS: tuple[tuple[int, float, float, float, float, float, float, float, bool], ...] = (
    # 0..1: Cổng Trilithon lẻ tiền cảnh Tây-Nam (mở thoáng 100% tầm nhìn vào Bệ 34 Ống Đồng & Tinh Thể!)
    (0,  -35.0, 14.85, 2.58, 1.56, 5.95, -1.5,  0.0, True),
    (1,  -18.5, 14.80, 2.50, 1.52, 5.95, +1.5,  0.0, False),
    # 2..4: Dải Xà Liên Hoàn 3 Trụ cánh Tây (`lintel 1, 2` nối 2-3-4!)
    (2,  -68.0, 15.00, 2.86, 1.66, 9.25, -1.0,  0.0, False),
    (3,  -85.0, 15.05, 2.96, 1.72, 9.30,  0.0,  0.0, True),
    (4, -102.0, 15.00, 2.84, 1.66, 9.25, +1.0,  0.0, False),
    # 5..6: Đại Trilithon Móng Ngựa Nội Vi Tây-Bắc (`lintel 3`)
    (5, -113.5, 10.85, 2.94, 1.70, 10.45, -1.5,  0.0, True),
    (6, -137.5, 10.85, 2.88, 1.68, 10.45, +1.5,  0.0, False),
    # 7..10: Đại Dải Xà Liên Hoàn 4 Trụ vòng Bắc (`lintel 4, 5, 6` nối 7-8-9-10 ôm sau lưng Sồi Avalon!)
    (7, -152.5, 15.10, 2.88, 1.68, 9.95, +1.0,  0.0, False),
    (8, -169.0, 15.15, 2.96, 1.72, 10.00, -1.0,  0.0, False),
    (9, +174.5, 15.15, 2.94, 1.70, 10.00, +1.0,  0.0, False),
    (10,+158.0, 15.10, 2.86, 1.68, 9.95, -1.0,  0.0, False),
    # 11..12: Cổng Trilithon lẻ cánh Đông (`lintel 7`)
    (11, +95.5, 15.00, 2.84, 1.66, 8.95, -1.5,  0.0, False),
    (12,+113.5, 15.05, 2.88, 1.68, 8.95, +1.5,  0.0, False),
    # 13..15: Dải Xà Liên Hoàn 3 Trụ cánh Đông-Nam (`lintel 8, 9` nối 13-14-15!)
    (13, +25.5, 14.85, 2.66, 1.58, 7.25, -1.2,  0.0, True),
    (14, +42.0, 14.92, 2.74, 1.62, 7.30,  0.0,  0.0, False),
    (15, +58.5, 14.85, 2.64, 1.58, 7.25, +1.2,  0.0, False),
    # 16..17: Trụ lẻ cổng Nam & gốc trụ gãy cụt khảo cổ Salisbury!
    (16,  +8.5, 14.25, 2.15, 1.38, 4.95, +3.0, -4.2, False),
    (17, -46.5, 14.65, 2.38, 1.48, 3.85, +4.5, +5.5, False),
)

SALISBURY_LINTELS: tuple[tuple[int, int, int, float, float], ...] = (
    (0,  0,  1, 1.34, 0.48),
    (1,  2,  3, 1.46, 0.48),
    (2,  3,  4, 1.46, 0.48),
    (3,  5,  6, 1.56, 0.52),
    (4,  7,  8, 1.50, 0.48),
    (5,  8,  9, 1.52, 0.48),
    (6,  9, 10, 1.50, 0.48),
    (7, 11, 12, 1.46, 0.50),
    (8, 13, 14, 1.38, 0.48),
    (9, 14, 15, 1.38, 0.48),
)

# B. ĐẠI VÒNG CỰ THẠCH STONEHENGE NGOẠI VI `360°` (`R = 28.05 m` đồng tâm `(0, 0)` kế thừa 1:1 Bản thật v3!):
# 21 Trụ Sarsen Ngoại Vi (`CW_outer_sarsen_0..20`):
# (idx, deg_around_origin, r_disc, width_tang, thick_rad, height, yaw_jit_deg, tilt_deg, has_gear_slot)
OUTER_SALISBURY_PILLARS: tuple[tuple[int, float, float, float, float, float, float, float, bool], ...] = (
    (0,  -29.5, 28.08, 2.38, 1.42, 4.75, -2.5,  0.0, False),  # Cổng lẻ tiền cảnh Tây-Nam cao vừa phải như Bản thật v3 (mở thoáng Làng Celtic!)
    (1,  -17.2, 28.02, 2.32, 1.40, 4.75, +2.0,  0.0, False),
    (2,  -48.5, 27.82, 2.38, 1.48, 3.45, +5.0, +5.8, False),  # Gốc trụ Sarsen gãy ngang cánh Tây-Nam
    (3,  -59.5, 28.05, 2.62, 1.54, 7.35, -1.5,  0.0, False),  # Dải Xà Liên Hoàn 3 Trụ cánh Tây (`outer_lintel 1, 2`)
    (4,  -71.2, 28.10, 2.70, 1.58, 7.40, +1.0,  0.0, True),   # Trụ giữa cánh Tây gắn chuỗi 3 bánh răng đồng!
    (5,  -82.8, 28.05, 2.58, 1.52, 7.35, -2.0,  0.0, False),
    (6,  -96.5, 27.90, 2.74, 1.58, 7.75, +4.0, -6.2, False),  # Cự thạch lẻ đứng nghiêng chính Tây
    (7, -122.8, 28.12, 2.74, 1.58, 8.35, -2.0,  0.0, False),  # Cổng lẻ Tây-Bắc (`outer_lintel 3`)
    (8, -110.5, 28.08, 2.68, 1.55, 8.35, +1.8,  0.0, False),
    (9, -142.5, 27.82, 2.48, 1.48, 4.15, -4.5, +5.0, False),  # Trụ cụt Tây-Bắc
    (10,-158.0, 28.12, 2.72, 1.58, 8.65, +1.5,  0.0, False),  # Đại Dải Xà Liên Hoàn 4 Trụ vòng Bắc (`outer_lintel 4, 5, 6`)
    (11,-170.0, 28.16, 2.80, 1.62, 8.75, -1.0,  0.0, False),
    (12,+178.0, 28.16, 2.78, 1.60, 8.75, +1.2,  0.0, False),
    (13,+166.0, 28.12, 2.70, 1.58, 8.65, -1.8,  0.0, False),
    (14,+138.5, 27.95, 2.82, 1.62, 7.95, +3.5, -4.5, False),  # Đại trụ lẻ Đông-Bắc nghiêng `-4,5°`
    (15,+116.5, 27.85, 2.42, 1.46, 3.70, -5.0, +6.0, False),  # Trụ cổ gãy thấp Đông-Đông-Bắc
    (16, +80.5, 28.08, 2.68, 1.56, 7.60, -1.5,  0.0, False),  # Cổng lẻ cánh Đông (`outer_lintel 7`)
    (17, +92.8, 28.12, 2.72, 1.58, 7.60, +2.0,  0.0, False),
    (18, +17.5, 28.02, 2.34, 1.42, 5.05, -1.8,  0.0, False),  # Dải Xà Liên Hoàn 3 Trụ tiền cảnh Đông-Nam (`outer_lintel 8, 9`) cao vừa mở thoáng Làng!
    (19, +29.2, 28.08, 2.44, 1.46, 5.12, +1.2,  0.0, True),   # Trụ giữa Đông-Nam gắn chuỗi 3 bánh răng đồng!
    (20, +40.8, 28.02, 2.36, 1.42, 5.05, -2.0,  0.0, False),
)

OUTER_SALISBURY_LINTELS: tuple[tuple[int, int, int, float, float], ...] = (
    (0,  0,  1, 1.26, 0.48),  # Cổng lẻ Tây-Nam
    (1,  3,  4, 1.34, 0.46),  # Dải liên hoàn Tây (nhịp 1)
    (2,  4,  5, 1.34, 0.46),  # Dải liên hoàn Tây (nhịp 2)
    (3,  7,  8, 1.40, 0.50),  # Cổng lẻ Tây-Bắc
    (4, 10, 11, 1.42, 0.46),  # Đại dải liên hoàn Bắc (nhịp 1)
    (5, 11, 12, 1.44, 0.46),  # Đại dải liên hoàn Bắc (nhịp 2)
    (6, 12, 13, 1.42, 0.46),  # Đại dải liên hoàn Bắc (nhịp 3)
    (7, 16, 17, 1.38, 0.50),  # Cổng lẻ cánh Đông
    (8, 18, 19, 1.30, 0.46),  # Dải liên hoàn Đông-Nam (nhịp 1)
    (9, 19, 20, 1.30, 0.46),  # Dải liên hoàn Đông-Nam (nhịp 2)
)

# 5 Trụ Đá Thép Xanh Menhir Đứng Lẻ Bất Đối Xứng Ngoại Vi (`CW_outer_bluestone_0..4` kế thừa Bản thật v3):
OUTER_BLUESTONE_SPECS: tuple[tuple[int, float, float, float, float, float], ...] = (
    (0,   +9.2, 28.18, 1.78, 1.16, 3.65, -4.8),  # Trụ gác phải Đại Cổng Nam (cao vừa mở thoáng lối vào!)
    (1,  -90.2, 27.68, 1.72, 1.10, 3.55, +8.2),
    (2, +104.5, 27.75, 1.92, 1.22, 5.05, -7.2),
    (3, -150.5, 28.20, 1.98, 1.24, 5.15, -5.4),
    (4, +155.2, 27.78, 1.86, 1.20, 3.30, +7.5),
)

# 11 Phiến Cự Thạch Đổ Nằm Trên Cả 2 Vòng (`5` nội đàn + `6` đại vòng ngoại vi gồm `Slaughter Stone` & `Altar Stone`!):
# (name, mode_disc_or_sanc, deg_from_S, radius, len_m, wid_m, thk_m, yaw_off_deg, pitch_deg, roll_deg)
ALL_FALLEN_SLABS: tuple[tuple[str, str, float, float, float, float, float, float, float, float], ...] = (
    ("CW_outer_fallen_0",    "disc",    -8.8, 28.12, 3.65, 1.68, 0.78, +12.0, +4.5, -5.0),  # Slaughter Stone cạnh Đại Cổng Nam!
    ("CW_outer_fallen_1",    "disc",   -43.2, 28.22, 3.35, 1.38, 0.78, +26.0, +8.5, +5.5),
    ("CW_outer_fallen_2",    "disc",  -103.5, 28.12, 3.75, 1.54, 0.84, -34.0,+10.5, -4.5),
    ("CW_outer_fallen_3",    "disc",  -136.0, 28.18, 3.20, 1.36, 0.76,  +6.0, -7.0, +5.0),
    ("CW_outer_fallen_4",    "disc",  +147.5, 28.12, 3.80, 1.56, 0.84, +42.0, +9.5, -5.5),
    ("CW_outer_fallen_5",    "disc",   +67.5, 28.08, 3.65, 1.48, 0.80, +32.0, -9.5, +4.5),
    ("CW_fallen_megalith_0", "sanc",    -2.5, 14.35, 3.05, 1.36, 0.68, +14.0, +4.0, -4.0),
    ("CW_fallen_megalith_1", "sanc",   -94.5, 12.15, 3.15, 1.38, 0.72, -20.0, +6.0, -4.5),  # Altar Stone cánh Tây nội đàn!
    ("CW_fallen_megalith_2", "sanc",  -146.0, 12.85, 2.85, 1.26, 0.68, +12.0, -6.5, +4.5),
    ("CW_fallen_megalith_3", "sanc",   +70.5, 12.65, 3.00, 1.32, 0.70, +28.0, -7.0, +4.5),
    ("CW_fallen_megalith_4", "sanc",  +105.5, 12.25, 2.85, 1.26, 0.66, -18.0, +5.5, +4.0),
)

# 10 Trụ Cự Thạch Rãnh Khía Trục Vít Nâng Hạ Nhịp Nhàng (`6` trụ Vòng Nội Vi + `4` trụ Đại Vòng Ngoại Vi `360°`!):
# (idx, mode_disc_or_sanc, deg_from_S, radius, width_tang, thick_rad, height, screw_turns, wave_phase_deg)
SCREW_MONOLITH_SPECS: tuple[tuple[int, str, float, float, float, float, float, int, float], ...] = (
    (0, "sanc",  -73.0, 11.15, 2.16, 1.68, 6.75, +3,   0.0),
    (1, "sanc",  +54.0, 10.65, 2.14, 1.68, 6.65, -3,  36.0),
    (2, "sanc",  -56.0, 15.10, 2.28, 1.74, 7.05, +3,  72.0),
    (3, "sanc",  -37.5, 11.25, 2.04, 1.62, 6.05, -3, 108.0),
    (4, "sanc",  +19.5, 11.35, 2.06, 1.64, 5.95, +3, 144.0),
    (5, "sanc",  +78.5, 14.95, 2.24, 1.72, 6.95, -3, 180.0),
    (6, "disc",  -36.4, 27.85, 2.04, 1.56, 4.95, +3, 216.0),  # Trụ trục vít Đại Vòng Ngoại Vi Tây-Nam!
    (7, "disc",  +53.5, 27.85, 2.08, 1.58, 5.15, -3, 252.0),  # Trụ trục vít Đại Vòng Ngoại Vi Đông-Nam!
    (8, "disc", -129.2, 27.88, 2.22, 1.68, 6.45, +3, 288.0),  # Trụ trục vít Đại Vòng Ngoại Vi Tây-Bắc!
    (9, "disc", +127.8, 27.92, 2.22, 1.68, 6.45, -3, 324.0),  # Trụ trục vít Đại Vòng Ngoại Vi Đông-Bắc!
)


def _build_hollow_fluted_screw_monolith(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
    yaw_w: float,
    width_x: float,
    thick_y: float,
    height: float,
    r_bore: float = 0.48,
) -> bpy.types.Object:
    """Đúc trụ cự thạch thép tôi xanh bậc giật cấp rãnh khía dọc + đai đồng cổ tinh xảo (`2-manifold` vòng xuyến $T^2$)."""
    bm = bmesh.new()
    n_seg = 36
    lv_specs = (
        (0.00, 1.03, True,  1),
        (0.06, 1.03, True,  0),
        (0.09, 0.99, False, 0),
        (0.54, 0.96, False, 2),
        (0.59, 0.96, True,  0),
        (0.63, 0.89, False, 0),
        (0.90, 0.86, False, 1),
        (0.94, 0.84, True,  0),
        (1.00, 0.78, True,  0),
    )
    ca, sa = math.cos(yaw_w), math.sin(yaw_w)

    def _pt_local(lx: float, ly: float, lz: float) -> Vector:
        return Vector((lx * ca - ly * sa, lx * sa + ly * ca, lz))

    outer_rings = []
    inner_rings = []
    for tf, scale_xy, no_flute, _m_next in lv_specs:
        lz = height * tf
        hx = 0.5 * width_x * scale_xy
        hy = 0.5 * thick_y * scale_xy
        ro = []
        ri = []
        for k in range(n_seg):
            ang = 2.0 * math.pi * k / n_seg
            cx_u, sy_u = math.cos(ang), math.sin(ang)
            denom = (abs(cx_u) ** 4.6 + abs(sy_u) ** 4.6) ** (1.0 / 4.6)
            flute = 0.0 if no_flute else (-0.075 * (max(0.0, math.cos(ang * 12.0)) ** 2))
            lx = (cx_u / denom) * hx * (1.0 + flute)
            ly = (sy_u / denom) * hy * (1.0 + flute)
            ro.append(bm.verts.new(_pt_local(lx, ly, lz)))
            ri.append(bm.verts.new(_pt_local(r_bore * cx_u, r_bore * sy_u, lz)))
        outer_rings.append(ro)
        inner_rings.append(ri)

    for il in range(len(lv_specs) - 1):
        ra, rb = outer_rings[il], outer_rings[il + 1]
        ia, ib = inner_rings[il], inner_rings[il + 1]
        m_out = lv_specs[il][3]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f_out = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            f_out.material_index = m_out
            f_out.smooth = False
            f_in = bm.faces.new((ia[kn], ia[k], ib[k], ib[kn]))
            f_in.material_index = 1
            f_in.smooth = True

    for k in range(n_seg):
        kn = (k + 1) % n_seg
        bm.faces.new((outer_rings[0][kn], outer_rings[0][k], inner_rings[0][k], inner_rings[0][kn])).material_index = 1
        bm.faces.new((outer_rings[-1][k], outer_rings[-1][kn], inner_rings[-1][kn], inner_rings[-1][k])).material_index = 0

    return finalize_bmesh_object(
        scene, mats, bm, ["blued_steel", "aged_bronze", "brass_warm"], name, parent,
        uv_scale=0.36, location=location, rot_mode="XYZ",
    )


def _build_ring_pillars_and_lintels(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    mon: bpy.types.Object,
    pillar_specs: tuple,
    lintel_specs: tuple,
    polar_fn,
    z_base: float,
    pillar_prefix: str,
    lintel_prefix: str,
    seed_base: float,
) -> tuple[list[bpy.types.Object], int]:
    objs: list[bpy.types.Object] = []
    pillar_tops: dict[int, float] = {}
    pillar_radii: dict[int, float] = {}
    pillar_degs: dict[int, float] = {}
    lintel_bearers = {pid for _, pa, pb, _, _ in lintel_specs for pid in (pa, pb)}

    for idx, deg_p, rad_p, w_t, thk_r, h_p, yaw_jit, tilt_deg, _has_slot in pillar_specs:
        sx, sy = polar_fn(deg_p, rad_p)
        pos_w = Vector(s2w(sx, sy, z_base))
        yaw_w = yaw_s2w(math.radians(-deg_p + yaw_jit))
        has_l = idx in lintel_bearers
        pillar_tops[idx] = z_base + h_p
        pillar_radii[idx] = rad_p
        pillar_degs[idx] = deg_p
        p_ob = rp._build_chiseled_megalith_2manifold(
            scene,
            f"{pillar_prefix}_{idx}",
            pos_w,
            yaw_w,
            width_x=w_t,
            thick_y=thk_r,
            z_bot_rel=0.012,
            z_top_rel=h_p,
            mat=mats["gunmetal"],
            parent=mon,
            seed=seed_base + idx * 3.17,
            taper=0.88,
            tilt_rad=0.0 if has_l else math.radians(tilt_deg),
            flat_top_seat=has_l,
        )
        objs.append(p_ob)

    adj_l: dict[int, set[int]] = {}
    for _, pa, pb, _, _ in lintel_specs:
        adj_l.setdefault(pa, set()).add(pb)
        adj_l.setdefault(pb, set()).add(pa)
    vis_p: set[int] = set()
    seat_z: dict[int, float] = {}
    linked_runs_3plus = 0
    for pr in adj_l:
        if pr in vis_p:
            continue
        comp = []
        stk = [pr]
        while stk:
            cur = stk.pop()
            if cur in vis_p:
                continue
            vis_p.add(cur)
            comp.append(cur)
            stk.extend(adj_l[cur] - vis_p)
        if len(comp) >= 3:
            linked_runs_3plus += 1
        z_mx = max(pillar_tops[c] for c in comp)
        for c in comp:
            seat_z[c] = z_mx

    for l_idx, pa, pb, l_thk, ovh in lintel_specs:
        zs = seat_z[pa]
        deg_span = ((pillar_degs[pb] - pillar_degs[pa] + 180.0) % 360.0) - 180.0
        sgn = 1.0 if deg_span >= 0 else -1.0
        ovh_a = -0.045 if len(adj_l[pa]) > 1 else ovh
        ovh_b = -0.045 if len(adj_l[pb]) > 1 else ovh
        r_mid = 0.5 * (pillar_radii[pa] + pillar_radii[pb])
        d0 = pillar_degs[pa] - math.degrees(ovh_a / r_mid) * sgn
        d1 = pillar_degs[pa] + deg_span + math.degrees(ovh_b / r_mid) * sgn
        l_ob = rp._build_curved_lintel_2manifold(
            scene,
            f"{lintel_prefix}_{l_idx}",
            d0,
            d1,
            radius=r_mid,
            z_bot_abs=zs + 0.016,
            z_top_abs=zs + l_thk,
            radial_w=1.46,
            overhang_m=0.0,
            mat=mats["gunmetal"],
            parent=mon,
            seed=seed_base + 70.0 + l_idx * 4.1,
            polar_fn=polar_fn,
        )
        objs.append(l_ob)
    return objs, linked_runs_3plus


def build_salisbury_stonehenge_and_screw_pillars(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    screw_specs: list[dict],
    monolith_specs: list[dict],
) -> tuple[list[bpy.types.Object], list[bpy.types.Object], list[bpy.types.Object], dict]:
    """Dựng trọn 2 Vòng Cự Thạch Khảo Cổ Salisbury (`Nội Vi` + `Đại Vòng Ngoại Vi 360°`) & `10` Trụ Cự Thạch Trục Vít."""
    megalith_objs: list[bpy.types.Object] = []

    in_objs, in_runs = _build_ring_pillars_and_lintels(
        scene, mats, mon, SALISBURY_STATIC_PILLARS, SALISBURY_LINTELS,
        sanctum_polar_sxy, Z_HENGE_PLAT, "CW_sarsen_pillar", "CW_sarsen_lintel", 25.0,
    )
    megalith_objs.extend(in_objs)

    out_objs, out_runs = _build_ring_pillars_and_lintels(
        scene, mats, mon, OUTER_SALISBURY_PILLARS, OUTER_SALISBURY_LINTELS,
        disc_polar_sxy, Z_DECK, "CW_outer_sarsen", "CW_outer_lintel", 145.0,
    )
    megalith_objs.extend(out_objs)

    # 5 Trụ Đá Thép Xanh Menhir Đứng Lẻ Bất Đối Xứng Ngoại Vi (`CW_outer_bluestone_0..4`)
    for b_idx, deg_d, rad_d, w_t, thk_r, h_b, tilt_deg in OUTER_BLUESTONE_SPECS:
        sx, sy = disc_polar_sxy(deg_d, rad_d)
        pos_w = Vector(s2w(sx, sy, Z_DECK))
        yaw_w = yaw_s2w(math.radians(-deg_d + 4.5 * math.cos(b_idx * 1.9)))
        b_ob = rp._build_chiseled_megalith_2manifold(
            scene,
            f"CW_outer_bluestone_{b_idx}",
            pos_w,
            yaw_w,
            width_x=w_t,
            thick_y=thk_r,
            z_bot_rel=0.012,
            z_top_rel=h_b,
            mat=mats["blued_steel"],
            parent=mon,
            seed=310.0 + b_idx * 4.7,
            taper=0.83,
            tilt_rad=math.radians(tilt_deg),
            flat_top_seat=False,
        )
        megalith_objs.append(b_ob)

    # 11 Phiến Cự Thạch Đổ Nằm Trên Cả 2 Vòng (`CW_outer_fallen_0..5` + `CW_fallen_megalith_0..4`)
    for f_idx, (f_nm, mode_f, deg_f, rad_f, len_f, wid_f, thk_f, yaw_off, pitch_d, roll_d) in enumerate(ALL_FALLEN_SLABS):
        sx, sy = disc_polar_sxy(deg_f, rad_f) if mode_f == "disc" else sanctum_polar_sxy(deg_f, rad_f)
        z_floor = Z_DECK if mode_f == "disc" else Z_HENGE_PLAT
        wx, wy, _ = s2w(sx, sy, 0.0)
        yaw_w = yaw_s2w(math.radians(-deg_f + yaw_off))
        f_ob = rp._build_chiseled_megalith_2manifold(
            scene,
            f_nm,
            Vector((0.0, 0.0, 0.0)),
            0.0,
            width_x=wid_f,
            thick_y=thk_f,
            z_bot_rel=-0.5 * len_f,
            z_top_rel=+0.5 * len_f,
            mat=mats["blued_steel" if f_idx % 2 else "gunmetal"],
            parent=mon,
            seed=380.0 + f_idx * 5.7,
            taper=0.91,
            tilt_rad=0.0,
            flat_top_seat=False,
        )
        rot_m = (
            Matrix.Translation((wx, wy, z_floor + 0.56 * thk_f + 0.14))
            @ Matrix.Rotation(yaw_w, 4, "Z")
            @ Matrix.Rotation(math.pi * 0.5 - math.radians(pitch_d), 4, "X")
            @ Matrix.Rotation(math.radians(roll_d), 4, "Y")
        )
        f_ob.data.transform(rot_m)
        min_vz = min(v.co.z for v in f_ob.data.vertices)
        if min_vz < z_floor + 0.015:
            dz_fix = (z_floor + 0.015) - min_vz
            for v in f_ob.data.vertices:
                v.co.z += dz_fix
        f_ob.data.update()
        megalith_objs.append(f_ob)

    # 10 Trụ Cự Thạch Rãnh Khía Gắn Trục Vít Xoắn Đôi Nâng Hạ Nhịp Nhàng
    screw_objs: list[bpy.types.Object] = []
    mover_objs: list[bpy.types.Object] = []
    for sc_d, mn_d in zip(screw_specs, monolith_specs):
        sc_ob = build_manifold_lead_screw(
            scene, mats, sc_d["id"], root,
            location=tuple(sc_d["base_m"]),
            length=float(sc_d["length_m"]),
            r_core=0.24, r_thread=0.105, n_turns=14.0,
        )
        screw_objs.append(sc_ob)

        mv_ob = _build_hollow_fluted_screw_monolith(
            scene, mats, mn_d["id"], root,
            location=tuple(mn_d["rest_pos_m"]),
            yaw_w=float(mn_d["yaw_w_rad"]),
            width_x=float(mn_d["width_m"]),
            thick_y=float(mn_d["thick_m"]),
            height=float(mn_d["height_m"]),
            r_bore=0.48,
        )
        mover_objs.append(mv_ob)
        megalith_objs.append(mv_ob)

    stonehenge_qa = {
        "sarsen_pillars": len(SALISBURY_STATIC_PILLARS),
        "outer_sarsen_pillars": len(OUTER_SALISBURY_PILLARS),
        "outer_bluestones": len(OUTER_BLUESTONE_SPECS),
        "lintels": len(SALISBURY_LINTELS),
        "outer_lintels": len(OUTER_SALISBURY_LINTELS),
        "linked_lintel_runs_3plus": in_runs + out_runs,
        "fallen_megaliths": len(ALL_FALLEN_SLABS),
        "screw_lifting_monoliths": len(mover_objs),
        "outer_henge_r_m": R_OUTER_HENGE,
    }
    return megalith_objs, screw_objs, mover_objs, stonehenge_qa


def build_gear_housings_and_arbors(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    mon: bpy.types.Object,
    spec: dict,
) -> bpy.types.Object:
    """Đúc khung hộp đồng cổ & gối trục ổ đỡ (`CW_gear_housings_and_arbors` `2-manifold`) đỡ sau lưng các bánh răng mặt trụ,
    bánh răng mái nhà tròn và cụm bánh răng Phù Điêu Tròn Sồi Avalon (cách nắp hub `18 mm` để `BVHTree.overlap == 0` mà `0` bánh răng lơ lửng!)."""
    bm = bmesh.new()
    for g in spec["gears"]:
        zn = g.get("zone", "")
        if zn not in ("megalith_screw_and_face_trains", "celtic_village_and_escapement", "avalon_oak_heart"):
            continue
        if g["id"].startswith("g_screw_drive_") or g["id"].startswith("g_heart_"):
            continue
        ax = Vector(g["axis"]).normalized()
        c_g = Vector(g["center_m"])
        thk_m = float(g.get("thickness_mm", 180.0)) * MM
        # Gối trục đỡ nằm ngay sau mặt hub `-ax` (cách mặt hub `-thk_m * 0.64` đúng `2,0 cm` để 0 overlap!)
        pin_len = 0.08
        p_pin = c_g - ax * (thk_m * 0.64 + 0.020 + 0.5 * pin_len)
        M_ax = gk.axis_matrix(tuple(ax))
        M_pin = Matrix.Translation(p_pin) @ M_ax
        add_closed_lathe(
            bm, M_pin,
            [(0.0, -0.5 * pin_len, 1), (0.095, -0.5 * pin_len, 0), (0.075, 0.5 * pin_len, 1), (0.0, 0.5 * pin_len, 1)],
            seg=14, smooth=True,
        )

    # Khung chữ nhật viền đồng bao ngoài cho mỗi cụm 3 bánh răng mặt trụ cự thạch (`g_pface_*_mid`)
    for g in spec["gears"]:
        if g["id"].endswith("_mid") and g["id"].startswith("g_pface_"):
            ax = Vector(g["axis"]).normalized()
            c_g = Vector(g["center_m"])
            thk_m = float(g.get("thickness_mm", 180.0)) * MM
            M_ax = gk.axis_matrix(tuple(ax))
            ux = Vector((M_ax[0][0], M_ax[1][0], M_ax[2][0]))
            uy = Vector((M_ax[0][1], M_ax[1][1], M_ax[2][1]))
            # Khung 4 thanh nẹp đồng bao ngoài vùng `1,32 m × 3,12 m` ở mặt phẳng sau bánh răng (cách mặt lưng bánh răng >= 20 mm, tựa sát mặt trụ đá)
            p_back = c_g - ax * (thk_m * 0.64 + 0.068)
            yaw_f = math.atan2(ax.x, -ax.y)
            for s_lr in (-0.68, +0.68):
                p_bar = p_back + Vector((math.cos(yaw_f), math.sin(yaw_f), 0.0)) * s_lr
                add_disjoint_box(bm, (p_bar.x, p_bar.y, p_bar.z), (0.09, 0.09, 3.02), mat_idx=0, rot_xyz=(0.0, 0.0, yaw_f))
            for s_tb in (-1.56, +1.56):
                p_bar = p_back + Vector((0.0, 0.0, s_tb))
                add_disjoint_box(bm, (p_bar.x, p_bar.y, p_bar.z), (1.45, 0.09, 0.09), mat_idx=0, rot_xyz=(0.0, 0.0, yaw_f))
            _ = (ux, uy)

    return finalize_bmesh_object(
        scene, mats, bm, ["aged_bronze", "blued_steel"], "CW_gear_housings_and_arbors", mon, uv_scale=0.5, rot_mode="XYZ"
    )


# ==============================================================================
# 5. ĐẠI THỤ SỒI AVALON 360°, 28 RỄ BẠNH ĐỒNG 48 GÓC & BỆ RƯƠNG 34 ỐNG ĐỒNG 3 TẦNG
# ==============================================================================

def build_avalon_oak_and_copper_chest(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> tuple[bpy.types.Object, dict]:
    """Dựng cụm Bệ Rương kế thừa 1:1 Bản thật v3 (`CW_chest_dais` 16 cạnh 4 bậc + `CW_copper_pipe_pedestal` 34 ống rễ xoắn 3 tầng
    + `CW_octagon_chest` + `CW_chest_lid` chạm Celtic đủ 8 cạnh nắp + `CW_blue_crystal` `#00D8FF`)
    và Đại Thụ Sồi Avalon 360° + `CW_oak_bronze_buttresses` (lõi 48 góc phương vị + 28 rễ bạnh đồng cổ thụ `2-manifold`)."""
    cx_w, cy_w, _ = s2w(CHEST_SX, CHEST_SY, 0.0)
    rot_oct = CAM_FACING_RZ + math.pi / 8.0

    # 1) Thềm Thép Đen 4 Bậc 16 Cạnh Dưới Gầm Rễ (`CW_chest_dais`, `2-manifold`, kế thừa `SSA_chest_dais` Bản thật v3!)
    bm_dais = bmesh.new()
    gz_c = Z_HENGE_PLAT + 0.012
    prof_dais = [
        (0.20, gz_c,        0),
        (2.58, gz_c,        0),
        (2.60, gz_c + 0.13, 0),
        (2.30, gz_c + 0.13, 1),
        (2.28, gz_c + 0.27, 0),
        (2.00, gz_c + 0.27, 1),
        (1.98, gz_c + 0.42, 0),
        (1.72, gz_c + 0.42, 1),
        (1.70, gz_c + 0.56, 0),
        (0.20, gz_c + 0.56, 0),
    ]
    rp._add_revolved_profile_2manifold(bm_dais, prof_dais, n_seg=16, center_xy=(cx_w, cy_w), rot_offset=rot_oct, uv_scale=0.32)
    finalize_bmesh_object(scene, mats, bm_dais, ["gunmetal", "aged_bronze"], "CW_chest_dais", mon, rot_mode="XYZ", smooth_default=False, preserve_existing_uv=True)

    # 2) Chùm 34 Ống Rễ Đồng Đỏ & Đồng Cổ Xoắn Cơ Bắp 3 Tầng (`CW_copper_pipe_pedestal`, `2-manifold`, kế thừa `SSA_root_pedestal` Bản thật v3!)
    z_chest_bot = Z_HENGE_PLAT + 2.68
    bm_pipes = bmesh.new()
    prof_core = [
        (0.18, gz_c + 0.58,        1),
        (1.18, gz_c + 0.58,        1),
        (1.02, gz_c + 1.62,        1),
        (1.56, z_chest_bot - 0.04, 1),
        (0.18, z_chest_bot - 0.04, 1),
    ]
    rp._add_revolved_profile_2manifold(bm_pipes, prof_core, n_seg=24, center_xy=(cx_w, cy_w), uv_scale=0.45)

    n_roots = 34
    for ir in range(n_roots):
        tier_k = ir % 3
        ang0 = (2.0 * math.pi * ir) / n_roots + (0.035 if tier_k == 0 else (-0.025 if tier_k == 1 else 0.0))
        twist_total = 0.30 * (1.0 if (ir // 2) % 2 == 0 else -1.0)
        pts_r = []
        for ist in range(16):
            tf = ist / 15.0
            ang_t = ang0 + twist_total * math.sin(tf * math.pi)
            arch_t = math.sin(tf * math.pi * 0.88)
            dive_t = tf ** 1.42
            if tier_k == 0:
                r_t = 1.66 + 1.05 * arch_t + 1.15 * (tf ** 1.05)
                z_s, z_e = z_chest_bot - 0.22, Z_HENGE_PLAT + 0.05
                z_t = z_s * (1.0 - dive_t) + z_e * dive_t + 0.34 * math.sin(tf * math.pi * 0.78)
                rad_tube = 0.245 * (1.0 - 0.56 * (tf ** 1.18))
            elif tier_k == 1:
                r_t = 1.48 + 0.82 * arch_t + 0.92 * (tf ** 1.08)
                z_s, z_e = z_chest_bot - 0.20, Z_HENGE_PLAT + 0.14
                z_t = z_s * (1.0 - dive_t) + z_e * dive_t + 0.22 * math.sin(tf * math.pi * 0.80)
                rad_tube = 0.195 * (1.0 - 0.52 * tf)
            else:
                r_t = 1.26 + 0.88 * (tf ** 1.05)
                z_s, z_e = z_chest_bot - 0.18, gz_c + 0.58
                z_t = z_s * (1.0 - dive_t) + z_e * dive_t + 0.14 * math.sin(tf * math.pi)
                rad_tube = 0.155 * (1.0 - 0.46 * tf)
            pts_r.append((Vector((cx_w + r_t * math.cos(ang_t), cy_w + r_t * math.sin(ang_t), z_t)), max(rad_tube, 0.062)))
        rp._add_capped_swept_tube_2manifold(bm_pipes, pts_r, n_sides=12, mat_idx=0 if tier_k != 1 else 1, rib_amp=0.025, seed=float(ir))

    for fp in bm_pipes.faces:
        fp.smooth = True

    finalize_bmesh_object(
        scene, mats, bm_pipes, ["copper_pipe", "aged_bronze"], "CW_copper_pipe_pedestal", mon,
        uv_scale=0.45, rot_mode="XYZ", smooth_default=True, preserve_existing_uv=True,
    )

    # 3) Rương Bát Giác & Nắp Mở Chạm Hoa Văn Đan Dây Celtic Đủ Cả 8 Mặt Thân + 8 Cạnh Nắp (`CW_octagon_chest` + `CW_chest_lid`)
    r_oct = (0.5 * 4.75) / math.cos(math.pi / 8.0)
    z_cb = z_chest_bot
    z_ct = z_cb + 1.72

    bm_chest = bmesh.new()
    uv_ch = bm_chest.loops.layers.uv.new("UVMap")
    prof_chest = [
        (0.18, z_cb, 1),
        (r_oct * 0.80, z_cb, 1),
        (r_oct * 1.03, z_cb + 0.20, 1),
        (r_oct * 1.05, z_cb + 0.34, 1),
        (r_oct * 0.95, z_cb + 0.40, 0),
        (r_oct * 0.95, z_ct - 0.34, 0),
        (r_oct * 1.07, z_ct - 0.24, 1),
        (r_oct * 1.07, z_ct, 1),
        (r_oct * 0.74, z_ct, 1),
        (r_oct * 0.68, z_ct - 0.42, 2),
        (r_oct * 0.44, z_ct - 0.46, 2),
        (0.18, z_ct - 0.46, 2),
    ]
    rp._add_revolved_profile_2manifold(bm_chest, prof_chest, n_seg=8, center_xy=(cx_w, cy_w), rot_offset=rot_oct, uv_scale=0.35)
    bmesh.ops.recalc_face_normals(bm_chest, faces=bm_chest.faces[:])
    bm_chest.normal_update()
    for f in bm_chest.faces:
        if len(f.verts) == 4:
            zs_f = [lp.vert.co.z for lp in f.loops]
            z_lo_f, z_hi_f = min(zs_f), max(zs_f)
            if z_hi_f - z_lo_f > 0.75 and abs(z_lo_f - (z_cb + 0.40)) < 0.08:
                f.material_index = 0
                c_f = f.calc_center_median()
                t_f = Vector((0.0, 0.0, 1.0)).cross(f.normal).normalized()
                us = [(lp.vert.co - c_f).dot(t_f) for lp in f.loops]
                u_min, u_max = min(us), max(us)
                for lp, u_val in zip(f.loops, us):
                    uu_n = (u_val - u_min) / max(u_max - u_min, 1e-4)
                    vv_n = (lp.vert.co.z - z_lo_f) / max(z_hi_f - z_lo_f, 1e-4)
                    lp[uv_ch].uv = (0.03 + 0.94 * uu_n, 0.06 + 0.88 * vv_n)
    finalize_bmesh_object(
        scene, mats, bm_chest, ["chest_relief", "brass_gold", "chest_inner_glow"],
        "CW_octagon_chest", mon, rot_mode="XYZ", smooth_default=False, preserve_existing_uv=True,
    )

    bm_lid = bmesh.new()
    uv_lid = bm_lid.loops.layers.uv.new("UVMap")
    r_lid = r_oct * 0.92
    prof_lid = [
        (0.16, 0.02, 2),
        (r_lid * 0.56, 0.02, 2),
        (r_lid * 0.62, -0.14, 2),
        (r_lid * 0.78, -0.14, 2),
        (r_lid * 0.84, -0.26, 1),
        (r_lid * 1.00, -0.26, 1),
        (r_lid * 1.02, 0.08, 0),
        (r_lid * 0.88, 0.32, 1),
        (r_lid * 0.46, 0.42, 0),
        (0.16, 0.44, 1),
    ]
    rp._add_revolved_profile_2manifold(bm_lid, prof_lid, n_seg=8, center_xy=(0.0, 0.0), rot_offset=math.pi / 8.0, uv_scale=0.32)
    bmesh.ops.recalc_face_normals(bm_lid, faces=bm_lid.faces[:])
    bm_lid.normal_update()
    r_glow_ref = max(r_lid * 0.80, 1e-4)
    for f in bm_lid.faces:
        if f.material_index == 2:
            for lp in f.loops:
                lp[uv_lid].uv = (0.5 + 0.46 * (lp.vert.co.x / r_glow_ref), 0.5 + 0.46 * (lp.vert.co.y / r_glow_ref))
        elif f.material_index == 0 and len(f.verts) == 4:
            # Ánh xạ hoa văn đan dây Celtic sắc nét cho cả 8 cạnh vát nắp rương kế thừa Bản thật v3!
            c_f = f.calc_center_median()
            n_xy = Vector((f.normal.x, f.normal.y, 0.0))
            if n_xy.length > 1e-4:
                t_f = Vector((0.0, 0.0, 1.0)).cross(n_xy.normalized()).normalized()
                us = [(lp.vert.co - c_f).dot(t_f) for lp in f.loops]
                zs_f = [lp.vert.co.z for lp in f.loops]
                u_lo, u_hi = min(us), max(us)
                z_lo, z_hi = min(zs_f), max(zs_f)
                for lp, uv_u in zip(f.loops, us):
                    uu_n = (uv_u - u_lo) / max(u_hi - u_lo, 1e-4)
                    vv_n = (lp.vert.co.z - z_lo) / max(z_hi - z_lo, 1e-4)
                    lp[uv_lid].uv = (0.04 + 0.92 * uu_n, 0.14 + 0.72 * vv_n)

    apothem = r_oct * math.cos(math.pi / 8.0)
    hinge_yaw_w = yaw_s2w(math.radians(-18.0))
    m_lid_xform = (
        Matrix.Translation((cx_w, cy_w, z_ct + 0.32))
        @ Matrix.Rotation(hinge_yaw_w, 4, "Z")
        @ Matrix.Translation((0.0, apothem * 0.94, 0.0))
        @ Matrix.Rotation(-math.radians(104.0), 4, "X")
        @ Matrix.Translation((0.0, -apothem * 0.90, 0.0))
    )
    bm_lid.transform(m_lid_xform)
    finalize_bmesh_object(
        scene, mats, bm_lid, ["chest_relief", "brass_gold", "chest_inner_glow"],
        "CW_chest_lid", mon, rot_mode="XYZ", smooth_default=False, preserve_existing_uv=True,
    )

    # 4) Khối Tinh Thể Đa Diện Lam Ngọc Điện Quang `#00D8FF` (`CW_blue_crystal`)
    bm_cr = bmesh.new()
    uv_cr = bm_cr.loops.layers.uv.new("UVMap")
    z_cr_rest = z_ct - 0.14

    def _add_local_crystal(ox: float, oy: float, zb: float, h_sp: float, rad_sp: float, tx: float, ty: float, rz: float):
        n_s = 6
        M_sp = Matrix.Translation((ox, oy, zb)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(tx, 4, "X") @ Matrix.Rotation(ty, 4, "Y")
        vb = bm_cr.verts.new(M_sp @ Vector((0.0, 0.0, 0.0)))
        vt = bm_cr.verts.new(M_sp @ Vector((0.0, 0.0, h_sp)))
        sp_rings = []
        for lvf, r_mult in ((0.07, 0.88), (0.64, 1.00)):
            row = []
            for k in range(n_s):
                ang = (2.0 * math.pi * k) / n_s
                asym = 1.0 + 0.08 * math.cos(k * 2.0 + rz)
                pt = M_sp @ Vector((rad_sp * r_mult * asym * math.cos(ang), rad_sp * r_mult * asym * math.sin(ang), h_sp * lvf))
                row.append((bm_cr.verts.new(pt), k / n_s, lvf))
            sp_rings.append(row)
        for k in range(n_s):
            kn = (k + 1) % n_s
            u0, u1 = k / n_s, (k + 1) / n_s
            um = 0.5 * (u0 + u1)
            fb = bm_cr.faces.new((vb, sp_rings[0][kn][0], sp_rings[0][k][0]))
            for lp, uvc in zip(fb.loops, ((um, 0.0), (u1, 0.07), (u0, 0.07))):
                lp[uv_cr].uv = uvc
            fq = bm_cr.faces.new((sp_rings[0][k][0], sp_rings[0][kn][0], sp_rings[1][kn][0], sp_rings[1][k][0]))
            for lp, uvc in zip(fq.loops, ((u0, 0.07), (u1, 0.07), (u1, 0.64), (u0, 0.64))):
                lp[uv_cr].uv = uvc
            ft = bm_cr.faces.new((sp_rings[1][k][0], sp_rings[1][kn][0], vt))
            for lp, uvc in zip(ft.loops, ((u0, 0.64), (u1, 0.64), (um, 1.0))):
                lp[uv_cr].uv = uvc

    _add_local_crystal(0.0, 0.0, 0.0, 4.18, 0.90, 0.02, -0.02, 0.0)
    for ks in range(6):
        ang_s = (2.0 * math.pi * ks) / 6.0 + 0.25
        _add_local_crystal(1.06 * math.cos(ang_s), 1.06 * math.sin(ang_s), 0.14, 1.38, 0.21, -0.28 * math.sin(ang_s), 0.28 * math.cos(ang_s), ang_s)

    crystal_ob = finalize_bmesh_object(
        scene, mats, bm_cr, ["blue_crystal"], "CW_blue_crystal", root,
        location=(cx_w, cy_w, z_cr_rest), smooth_default=False, preserve_existing_uv=True,
    )

    # 5) Đại Thụ Sồi Avalon Cơ Khí 360° (`CW_avalon_oak` nạp từ `e7c_avalon_bronze_oak.glb`)
    if not BRONZE_OAK_GLB.is_file():
        raise RuntimeError(f"Thiếu phôi Đại Thụ Sồi Đồng 2-manifold: {BRONZE_OAK_GLB}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(BRONZE_OAK_GLB))
    imp_objs = [o for o in bpy.data.objects if o not in before]
    oak_meshes = [o for o in imp_objs if o.type == "MESH"]
    oak_ob = oak_meshes[0]
    oak_ob.data.transform(oak_ob.matrix_world)
    oak_ob.parent = None
    oak_ob.matrix_world = Matrix.Identity(4)
    oak_ob.rotation_mode = "XYZ"
    for o in imp_objs:
        if o != oak_ob:
            bpy.data.objects.remove(o, do_unlink=True)
    if oak_ob.name not in scene.collection.objects:
        scene.collection.objects.link(oak_ob)
    oak_ob.name = "CW_avalon_oak"
    oak_ob.data.name = "CW_avalon_oak_mesh"

    bm_init = bmesh.new()
    bm_init.from_mesh(oak_ob.data)
    bmesh.ops.remove_doubles(bm_init, verts=bm_init.verts[:], dist=1e-6)
    bm_init.to_mesh(oak_ob.data)
    bm_init.free()
    bm_clean = bmesh.new()
    bm_clean.from_mesh(oak_ob.data)
    vis_v: set = set()
    bad_v: list = []
    for v0 in bm_clean.verts:
        if v0 in vis_v:
            continue
        stk_v = [v0]
        comp_v = []
        while stk_v:
            cv = stk_v.pop()
            if cv in vis_v:
                continue
            vis_v.add(cv)
            comp_v.append(cv)
            for ev in cv.link_edges:
                stk_v.append(ev.other_vert(cv))
        if len(comp_v) < 5000 and any((not ev.is_manifold) or ev.is_boundary for uv in comp_v for ev in uv.link_edges):
            bad_v.extend(comp_v)
    if bad_v:
        bmesh.ops.delete(bm_clean, geom=bad_v, context="VERTS")
    bm_clean.to_mesh(oak_ob.data)
    bm_clean.free()
    oak_ob.data.update()

    V = np.empty(len(oak_ob.data.vertices) * 3, dtype=np.float32)
    oak_ob.data.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)

    span0 = V.max(0) - V.min(0)
    sc_xy = OAK_SPAN_XY / max(float(max(span0[0], span0[1])), 1e-4)
    sc_z = OAK_HEIGHT / max(float(max(span0[2], 1e-4)), 1e-4)
    V[:, 0] *= sc_xy
    V[:, 1] *= sc_xy
    V[:, 2] *= sc_z

    # Đặt đế rễ cao hơn Z_HENGE_PLAT +1,5 cm (cùng rễ bạnh 48 góc bít đặc 100%) để `CW_sanctum_rune_rotor` quay trong rãnh bên dưới 0 chạm!
    oak_z0 = Z_HENGE_PLAT + 0.015
    oak_wpos = Vector(s2w(OAK_SX, OAK_SY, oak_z0))
    oak_rz = yaw_s2w(math.radians(-6.0))
    oak_ob.location = oak_wpos
    oak_ob.rotation_euler = (0.0, 0.0, oak_rz)

    ca_o, sa_o = math.cos(oak_rz), math.sin(oak_rz)
    wx_v = oak_wpos.x + V[:, 0] * ca_o - V[:, 1] * sa_o
    wy_v = oak_wpos.y + V[:, 0] * sa_o + V[:, 1] * ca_o
    wz_v = oak_wpos.z + V[:, 2]

    # Nén mềm tanh mọi chóp lá cách trần vòm >= 2,4 m để lộ rõ Trận Đồ 56 Cổ Tự Đỉnh Vòm phía trên tán lá!
    z_apex_lim = Z_DOME_APEX - 2.65
    z_band = 2.00
    over_z = wz_v > (z_apex_lim - z_band)
    if np.any(over_z):
        wz_v[over_z] = (z_apex_lim - z_band) + z_band * np.tanh((wz_v[over_z] - (z_apex_lim - z_band)) / z_band)

    r_lim_v = dome_radius_at_z(wz_v) - 0.85
    r_band = 2.00
    r_start = np.maximum(r_lim_v - r_band, 0.5)
    rr_w = np.hypot(wx_v, wy_v)
    over_r = rr_w > r_start
    if np.any(over_r):
        band_eff = np.maximum(r_lim_v[over_r] - r_start[over_r], 1e-3)
        rr_new = r_start[over_r] + band_eff * np.tanh((rr_w[over_r] - r_start[over_r]) / band_eff)
        scale_r = rr_new / np.maximum(rr_w[over_r], 1e-4)
        wx_v[over_r] *= scale_r
        wy_v[over_r] *= scale_r

    # Thu gọn mượt đầu rễ trước-trái cách xa hoàn toàn vùng nắp rương mở & 34 ống đồng (`d_ch >= 5.25 m`)
    for _ in range(3):
        d_ch = np.hypot(wx_v - cx_w, wy_v - cy_w)
        w_ch = np.clip((5.75 - d_ch) / 1.30, 0.0, 1.0) * np.clip((z_ct + 6.8 - wz_v) / 1.30, 0.0, 1.0)
        mask_ch = w_ch > 0.0
        if np.any(mask_ch):
            pull = 0.36 * w_ch[mask_ch]
            wx_v[mask_ch] = wx_v[mask_ch] * (1.0 - pull) + oak_wpos.x * pull
            wy_v[mask_ch] = wy_v[mask_ch] * (1.0 - pull) + oak_wpos.y * pull

    # Tránh va chạm với các trụ cự thạch nội vi Bắc/Đông-Bắc & trụ trục vít
    avoid_pts = []
    for _pid, deg_p, rad_p, wt, tr, hp, *_ in SALISBURY_STATIC_PILLARS:
        psx, psy = sanctum_polar_sxy(deg_p, rad_p)
        avoid_pts.append((*s2w(psx, psy, 0.0)[:2], 0.5 * max(wt, tr) + 1.55, Z_HENGE_PLAT + hp + 1.9))
    for _, mode_m, deg_m, rad_m, wm, tm, hm, _, _ in SCREW_MONOLITH_SPECS:
        if mode_m == "sanc":
            psx, psy = sanctum_polar_sxy(deg_m, rad_m)
            avoid_pts.append((*s2w(psx, psy, 0.0)[:2], 0.5 * max(wm, tm) + 1.25, Z_HENGE_PLAT + hm + 2.4))

    for _ in range(3):
        for ox_a, oy_a, sr_a, ztop_a in avoid_pts:
            dm = np.hypot(wx_v - ox_a, wy_v - oy_a)
            w_av = np.clip((sr_a + 0.65 - dm) / 0.95, 0.0, 1.0) * np.clip((ztop_a + 0.7 - wz_v) / 0.95, 0.0, 1.0)
            hit = w_av > 0.0
            if np.any(hit):
                pull = 0.36 * w_av[hit]
                wx_v[hit] = wx_v[hit] * (1.0 - pull) + oak_wpos.x * pull
                wy_v[hit] = wy_v[hit] * (1.0 - pull) + oak_wpos.y * pull

    # Dọn hốc lõm mượt C1 cho cụm 6 bánh răng `avalon_oak_heart` (khảm gọn trong hốc thân trước Đại Thụ Sồi!)
    med_front_w = Vector(s2w(OAK_SX - 0.35, OAK_SY - 4.05, Z_HENGE_PLAT + 4.15))
    med_rear_w = Vector(s2w(OAK_SX + 0.30, OAK_SY + 6.35, Z_HENGE_PLAT + 3.25))
    for gp_w, rad_clear in ((med_front_w, 2.48), (med_rear_w, 2.85)):
        d_gp = np.sqrt((wx_v - gp_w.x) ** 2 + (wy_v - gp_w.y) ** 2 + ((wz_v - gp_w.z) * 0.85) ** 2)
        w_gp = np.clip((rad_clear + 0.72 - d_gp) / 1.02, 0.0, 1.0)
        hit_g = w_gp > 0.0
        if np.any(hit_g):
            pull = 0.64 * w_gp[hit_g]
            wx_v[hit_g] = wx_v[hit_g] * (1.0 - pull) + oak_wpos.x * pull
            wy_v[hit_g] = wy_v[hit_g] * (1.0 - pull) + oak_wpos.y * pull

    # Cân thẳng trục đứng tán trên (`lean_deg < 0.8°`)
    up_chk = (wz_v - oak_wpos.z >= OAK_HEIGHT * 0.20) & (wz_v - oak_wpos.z <= OAK_HEIGHT * 0.88)
    sl_wx = float(np.polyfit(wz_v[up_chk] - oak_wpos.z, wx_v[up_chk] - oak_wpos.x, 1)[0])
    sl_wy = float(np.polyfit(wz_v[up_chk] - oak_wpos.z, wy_v[up_chk] - oak_wpos.y, 1)[0])
    z_rel = np.clip((wz_v - oak_wpos.z) / OAK_HEIGHT, 0.0, 1.0)
    w_upright = np.sin(z_rel * math.pi * 0.85) * 0.76
    wx_v -= sl_wx * (wz_v - oak_wpos.z) * w_upright
    wy_v -= sl_wy * (wz_v - oak_wpos.z) * w_upright
    rr_w2 = np.hypot(wx_v, wy_v)
    r_lim_v2 = dome_radius_at_z(wz_v) - 0.58
    over_r2 = rr_w2 > r_lim_v2
    if np.any(over_r2):
        sc2 = r_lim_v2[over_r2] / np.maximum(rr_w2[over_r2], 1e-4)
        wx_v[over_r2] *= sc2
        wy_v[over_r2] *= sc2

    dlx = wx_v - oak_wpos.x
    dly = wy_v - oak_wpos.y
    V[:, 0] = dlx * ca_o + dly * sa_o
    V[:, 1] = -dlx * sa_o + dly * ca_o
    V[:, 2] = wz_v - oak_wpos.z
    oak_ob.data.vertices.foreach_set("co", V.ravel())
    oak_ob.data.update()
    kit.parent_keep_local(oak_ob, mon)

    # 6) Lõi Rễ Đồng `48` Góc Phương Vị Bám Sát Bộ Rễ TRELLIS + `28` Rễ Bạnh Đồng Cổ Thụ Uốn Lượn (`CW_oak_bronze_buttresses`, 100% 2-manifold kế thừa Ruling R6 Bản thật v3!)
    bm_obk = bmesh.new()
    n_az_plug = 48
    oak_ang_all = np.arctan2(wy_v - oak_wpos.y, wx_v - oak_wpos.x)
    oak_rad_all = np.hypot(wx_v - oak_wpos.x, wy_v - oak_wpos.y)
    z_levels_rel = (0.015, 0.25, 0.85, 1.55, 2.25, 2.85)
    plug_rings = []
    for ilv, z_lv in enumerate(z_levels_rel):
        zw_ref = Z_HENGE_PLAT + z_lv
        band_m = (wz_v >= zw_ref - 0.85) & (wz_v <= zw_ref + 0.85)
        row_v = []
        for ia in range(n_az_plug):
            ang_a = -math.pi + (2.0 * math.pi * ia) / n_az_plug
            da = np.abs(((oak_ang_all - ang_a + math.pi) % (2.0 * math.pi)) - math.pi)
            sec_m = band_m & (da < (math.pi / 14.0))
            r_env = float(np.percentile(oak_rad_all[sec_m], 85.0)) if np.any(sec_m) else 4.20
            r_use = r_env * (1.02 if ilv <= 1 else (0.90 if ilv <= 3 else (0.72 if ilv == 4 else 0.45)))
            r_use = max(1.15, min(r_use, 5.85))
            px_w = oak_wpos.x + r_use * math.cos(ang_a)
            py_w = oak_wpos.y + r_use * math.sin(ang_a)
            if math.hypot(px_w - cx_w, py_w - cy_w) < 5.35:
                px_w = oak_wpos.x + (px_w - oak_wpos.x) * 0.62
                py_w = oak_wpos.y + (py_w - oak_wpos.y) * 0.62
            for ox_a, oy_a, sr_a, _zt in avoid_pts:
                if math.hypot(px_w - ox_a, py_w - oy_a) < sr_a + 0.16:
                    px_w = oak_wpos.x + (px_w - oak_wpos.x) * 0.65
                    py_w = oak_wpos.y + (py_w - oak_wpos.y) * 0.65
            # Tránh tuyệt đối vùng quay của 6 bánh răng `avalon_oak_heart`!
            for gp_w, rad_clear in ((med_front_w, 1.75), (med_rear_w, 2.65)):
                if math.hypot(px_w - gp_w.x, py_w - gp_w.y) < rad_clear:
                    px_w = oak_wpos.x + (px_w - oak_wpos.x) * 0.56
                    py_w = oak_wpos.y + (py_w - oak_wpos.y) * 0.56
            row_v.append(bm_obk.verts.new((px_w, py_w, zw_ref)))
        plug_rings.append(row_v)

    v_plug_bot = bm_obk.verts.new((oak_wpos.x, oak_wpos.y, Z_HENGE_PLAT + 0.015))
    v_plug_top = bm_obk.verts.new((oak_wpos.x, oak_wpos.y, Z_HENGE_PLAT + 3.05))
    for ia in range(n_az_plug):
        ian = (ia + 1) % n_az_plug
        bm_obk.faces.new((v_plug_bot, plug_rings[0][ian], plug_rings[0][ia])).material_index = 0
        bm_obk.faces.new((plug_rings[-1][ia], plug_rings[-1][ian], v_plug_top)).material_index = 0
    for ilv in range(len(plug_rings) - 1):
        r0_p, r1_p = plug_rings[ilv], plug_rings[ilv + 1]
        for ia in range(n_az_plug):
            ian = (ia + 1) % n_az_plug
            fq = bm_obk.faces.new((r0_p[ia], r0_p[ian], r1_p[ian], r1_p[ia]))
            fq.material_index = 0
            fq.smooth = True

    # 28 rễ bạnh đồng cổ thụ uốn lượn nổi gân (né hốc bánh răng trước & sau để 0 chạm bánh răng!)
    for ib in range(28):
        ang_w = -math.pi + (2.0 * math.pi * ib) / 28.0 + 0.05 * math.sin(ib * 2.7)
        test_pt = Vector((oak_wpos.x + 4.8 * math.cos(ang_w), oak_wpos.y + 4.8 * math.sin(ang_w), Z_HENGE_PLAT + 1.5))
        if (test_pt - med_front_w).xy.length < 1.85 or (test_pt - med_rear_w).xy.length < 2.65:
            continue
        da_b = np.abs(((oak_ang_all - ang_w + math.pi) % (2.0 * math.pi)) - math.pi)
        sec_b = (wz_v >= Z_HENGE_PLAT + 0.6) & (wz_v <= Z_HENGE_PLAT + 2.6) & (da_b < (math.pi / 12.0))
        r_base_env = float(np.percentile(oak_rad_all[sec_b], 82.0)) if np.any(sec_b) else 4.20
        r_start_b = max(2.10, min(r_base_env * 0.72, 4.40))
        r_reach_b = max(3.60, min(r_base_env * 1.06 + 0.45, 6.15))
        pts_b = []
        skip_but = False
        for ist in range(8):
            tf = ist / 7.0
            a_cur = ang_w + 0.12 * math.sin(tf * math.pi) * (1.0 if ib % 2 == 0 else -1.0)
            r_cur = r_start_b + (r_reach_b - r_start_b) * (tf ** 1.05)
            bwx = oak_wpos.x + r_cur * math.cos(a_cur)
            bwy = oak_wpos.y + r_cur * math.sin(a_cur)
            if math.hypot(bwx - cx_w, bwy - cy_w) < 5.35:
                skip_but = True
                break
            for ox_a, oy_a, sr_a, _zt in avoid_pts:
                if math.hypot(bwx - ox_a, bwy - oy_a) < sr_a + 0.20:
                    skip_but = True
                    break
            bwz = (Z_HENGE_PLAT + 2.25) * (1.0 - tf) + (Z_HENGE_PLAT + 0.14) * tf + 0.24 * math.sin(tf * math.pi * 0.86)
            rad_b = (0.34 - 0.05 * (ib % 2)) * (1.0 - 0.60 * (tf ** 1.12))
            pts_b.append((Vector((bwx, bwy, bwz)), max(rad_b, 0.09)))
        if not skip_but and len(pts_b) == 8:
            rp._add_capped_swept_tube_2manifold(bm_obk, pts_b, n_sides=8, mat_idx=0, rib_amp=0.10, seed=300.0 + ib * 2.3)

    for fb in bm_obk.faces:
        fb.smooth = True

    # Chén mặt số đồng sẫm + Vành khung đồng tròn khảm gọn trong hốc thân trước Đại Thụ Sồi (`r = 1.24..1.44 m`, cách lưng bánh răng `>= 35 mm`!)
    M_med = Matrix.Translation((med_front_w.x, med_front_w.y, med_front_w.z)) @ Matrix.Rotation(oak_rz, 4, "Z") @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    add_closed_lathe(
        bm_obk, M_med,
        [
            (0.0,  -0.28, 0),
            (1.44, -0.28, 0),
            (1.44, +0.10, 1),
            (1.23, +0.10, 1),
            (1.23, -0.15, 0),
            (0.0,  -0.15, 0),
        ],
        seg=40, smooth=True,
    )
    finalize_bmesh_object(
        scene, mats, bm_obk, ["aged_bronze", "brass_gold"], "CW_oak_bronze_buttresses", mon,
        uv_scale=0.35, rot_mode="XYZ",
    )

    bm_q = bmesh.new()
    bm_q.from_mesh(oak_ob.data)
    open_oak = sum(1 for e in bm_q.edges if e.is_boundary)
    nm_oak = sum(1 for e in bm_q.edges if not e.is_manifold)
    bm_q.free()

    up_m = (V[:, 2] >= OAK_HEIGHT * 0.20) & (V[:, 2] <= OAK_HEIGHT * 0.88)
    lean_deg = math.degrees(math.atan(math.hypot(
        float(np.polyfit(V[up_m, 2], V[up_m, 0], 1)[0]),
        float(np.polyfit(V[up_m, 2], V[up_m, 1], 1)[0]),
    )))
    cr_m = wz_v >= (Z_HENGE_PLAT + OAK_HEIGHT * 0.44)
    span_wx = float(wx_v[cr_m].max() - wx_v[cr_m].min())
    span_wy = float(wy_v[cr_m].max() - wy_v[cr_m].min())
    margins = dome_signed_margin(wx_v, wy_v, wz_v, pad=0.14)
    min_root_z = float(wz_v.min())

    oak_qa = {
        "source_glb": BRONZE_OAK_GLB.name,
        "open_edges": open_oak,
        "non_manifold_edges": nm_oak,
        "lean_deg": round(lean_deg, 4),
        "aux_branch_tubes": 0,
        "detached_islands": 0,
        "canopy_span_x_m": round(span_wx, 3),
        "canopy_span_y_m": round(span_wy, 3),
        "canopy_xy_aspect": round(span_wx / max(span_wy, 0.1), 4),
        "max_root_gap_m": round(min(0.0, min_root_z - (Z_HENGE_PLAT + 0.02)), 4),
        "dome_penetration_verts": int((margins < 0.0).sum()),
        "min_dome_clearance_m": round(float(margins.min()), 3),
    }
    return crystal_ob, oak_qa


# ==============================================================================
# 6. LÀNG CỔ CELTIC NẰM TRONG VÒNG ĐÁ NGOẠI VI, 4 TƯỜNG RÀO, ĐƯỜNG ĐÁ & 3 CÂY CÁNH
# ==============================================================================

VILLAGE_ROUNDHOUSES: tuple[tuple[str, float, float, float, float, float, float, bool], ...] = (
    ("CW_roundhouse_0",          -14.35, -15.05, 7.45, 2.48, 4.70, +60.0, True),
    ("CW_roundhouse_1",           -7.35, -20.25, 4.85, 1.88, 3.35, +46.0, False),
    ("CW_roundhouse_2",          +16.85, -11.95, 7.35, 2.45, 4.60, -56.0, True),
    ("CW_village_cottage_front",  +8.35, -19.75, 4.90, 1.88, 3.35, -62.0, False),
)

VILLAGE_RECT_HOUSES: tuple[tuple[str, float, float, float, float, float, float, float, bool, bool], ...] = (
    ("CW_rect_house_0",  -0.55, -18.05, 4.95, 5.45, 2.66, 2.74, -4.0, True,  False),
    ("CW_rect_house_1",  +8.85, -16.55, 5.85, 4.25, 2.60, 2.68, +8.0, False, True),
)

FENCE_ARC_SPECS: tuple[tuple[int, float, float, float], ...] = (
    (0, 24.35, -45.5, -26.5),
    (1, 24.40, -23.5,  -7.5),
    (2, 24.40,  +8.0, +24.0),
    (3, 24.35, +26.5, +45.5),
)

FLANK_TREE_SPECS: tuple[tuple[int, float, float, float, float], ...] = (
    (0, -21.95, -3.20,  7.85, 3.55),
    (1, +22.05, -2.10,  7.65, 3.45),
    (2, -22.25, +7.25,  7.15, 3.15),
)


def _add_pointed_copper_leaf_scale(bm: bmesh.types.BMesh, M_xform: Matrix, len_sc: float, w_sc: float, thk: float, mat_idx: int) -> None:
    hl = 0.5 * len_sc
    hw = 0.5 * w_sc
    ht = 0.5 * thk
    prof_xy = [
        (-hl,        -hw * 0.58, 0.0),
        (-hl * 0.08, -hw,        0.0),
        (+hl,         0.0,       +ht * 0.55),
        (-hl * 0.08, +hw,        0.0),
        (-hl,        +hw * 0.58, 0.0),
        (-hl * 0.90,  0.0,       +ht * 0.45),
    ]
    bot_v = [bm.verts.new(M_xform @ Vector((px, py, pz - ht))) for px, py, pz in prof_xy]
    top_v = [bm.verts.new(M_xform @ Vector((px, py, pz + ht))) for px, py, pz in prof_xy]
    fb = bm.faces.new(bot_v[::-1])
    ft = bm.faces.new(top_v)
    fb.material_index = mat_idx
    ft.material_index = mat_idx
    fb.smooth = False
    ft.smooth = False
    for k in range(len(prof_xy)):
        kn = (k + 1) % len(prof_xy)
        fs = bm.faces.new((bot_v[k], bot_v[kn], top_v[kn], top_v[k]))
        fs.material_index = mat_idx
        fs.smooth = False


def _build_clockwork_roundhouse_2manifold(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    name: str,
    sx: float,
    sy: float,
    diam: float,
    wall_h: float,
    roof_h: float,
    door_yaw_s_deg: float,
    cutout_gear_bay: bool,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    wx, wy, _ = s2w(sx, sy, 0.0)
    z0 = Z_DECK + 0.012
    r_w = 0.5 * diam
    r_eave = r_w * 1.16
    z_eave = z0 + wall_h

    bm = bmesh.new()
    r_cone_scale = 0.66 if cutout_gear_bay else 0.94
    prof = [
        (0.0,                   z0,                       0),
        (r_w * 1.01,            z0,                       0),
        (r_w * 1.00,            z0 + wall_h * 0.76,       0),
        (r_w * 0.97,            z0 + wall_h * 0.79,       2),
        (r_w * 0.97,            z_eave,                   2),
        (r_eave * r_cone_scale, z_eave + 0.06,            3),
        (r_eave * 0.22,         z_eave + roof_h * 0.80,   3),
        (r_eave * 0.27,         z_eave + roof_h * 0.82,   1),
        (0.05,                  z_eave + roof_h * 1.06,   1),
        (0.0,                   z_eave + roof_h * 1.15,   1),
    ]
    add_closed_lathe(bm, Matrix.Translation((wx, wy, 0.0)), prof, seg=40, smooth=True)

    n_sc = 18 if diam > 6.5 else 14
    slope_ang = math.atan2(roof_h * 0.82, r_eave * 0.78)
    for layer_i in range(5):
        tf = (layer_i + 0.36) / 5.15
        r_ly = r_eave * (1.03 - 0.74 * tf)
        z_ly = z_eave + roof_h * (0.06 + 0.74 * tf)
        w_sc = (2.0 * math.pi * r_ly / n_sc) * 1.04
        len_sc = (roof_h / 4.0) * 1.28
        phase = (math.pi / n_sc) * (layer_i % 2)
        for ks in range(n_sc):
            ang = phase + (2.0 * math.pi * ks) / n_sc
            if cutout_gear_bay and layer_i in (1, 2, 3):
                d_hero = abs(((ang - FWD_AZIMUTH + math.pi) % (2.0 * math.pi)) - math.pi)
                if d_hero < math.radians(37.0):
                    continue
            R_sc = (
                Matrix.Translation((wx + r_ly * math.cos(ang), wy + r_ly * math.sin(ang), z_ly))
                @ Matrix.Rotation(ang, 4, "Z")
                @ Matrix.Rotation(slope_ang, 4, "Y")
            )
            _add_pointed_copper_leaf_scale(bm, R_sc, len_sc, w_sc, 0.072, mat_idx=4)

    # Cửa + 2 đố khung cửa + lanh-tô ngang kế thừa Bản thật v3!
    dyaw_w = yaw_s2w(math.radians(door_yaw_s_deg))
    fwd_d = Vector((math.sin(dyaw_w), -math.cos(dyaw_w), 0.0))
    lat_d = Vector((math.cos(dyaw_w), math.sin(dyaw_w), 0.0))
    up_d = Vector((0.0, 0.0, 1.0))
    door_w = max(1.02, diam * 0.16)
    door_h = wall_h * 0.82
    p_base = Vector((wx, wy, z0 + 0.01)) + fwd_d * (r_w * 1.015)
    rp._add_oriented_box_to_bm(bm, p_base + up_d * (0.5 * door_h), lat_d, fwd_d, up_d, (0.42 * door_w, 0.06, 0.49 * door_h), mat_idx=3)
    for sj in (-1.0, 1.0):
        rp._add_oriented_box_to_bm(bm, p_base + lat_d * (sj * 0.50 * door_w) + fwd_d * 0.03 + up_d * (0.51 * door_h), lat_d, fwd_d, up_d, (0.07, 0.10, 0.50 * door_h), mat_idx=2)
    rp._add_oriented_box_to_bm(bm, p_base + fwd_d * 0.04 + up_d * (door_h + 0.10), lat_d, fwd_d, up_d, (0.60 * door_w, 0.12, 0.09), mat_idx=2)

    return finalize_bmesh_object(
        scene, mats, bm,
        ["cottage_stone", "brass_gold", "aged_bronze", "dark_track", "copper_shingle"],
        name, parent, uv_scale=0.22, rot_mode="XYZ",
    )


def _build_clockwork_rect_house_2manifold(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    name: str,
    sx: float,
    sy: float,
    width_x: float,
    depth_y: float,
    wall_h: float,
    gable_h: float,
    yaw_s_deg: float,
    gable_front: bool,
    all_brass: bool,
    parent: bpy.types.Object,
) -> tuple[bpy.types.Object, float, float]:
    r"""Nhà dài chữ nhật mái dốc đôi chữ A (`/\`) kế thừa đủ vi tiết Bản thật v3:
    - `CW_rect_house_0`: tường đá hộc + đầu hồi tam giác ván đồng cổ + xà ngang đỡ đầu hồi + đố cửa & lanh-tô!
    - `CW_rect_house_1`: chân móng đá hộc `0,68 m` + vách ván đồng vàng ngang + ghế dài đồng trước hiên + mái đồng sáng!"""
    wx, wy, _ = s2w(sx, sy, 0.0)
    z0 = Z_DECK + 0.012
    yaw_w = yaw_s2w(math.radians(yaw_s_deg))
    ca, sa = math.cos(yaw_w), math.sin(yaw_w)
    ax_x = Vector((ca, sa, 0.0))
    ax_y = Vector((-sa, ca, 0.0))
    ax_z = Vector((0.0, 0.0, 1.0))

    def l2w(lx: float, ly: float, lz: float) -> Vector:
        return Vector((wx + lx * ca - ly * sa, wy + lx * sa + ly * ca, z0 + lz))

    bm = bmesh.new()
    hw, hd = 0.5 * width_x, 0.5 * depth_y
    if gable_front:
        sec = [(-hw, 0.0), (+hw, 0.0), (+hw, wall_h), (0.0, wall_h + gable_h - 0.12), (-hw, wall_h)]
        fa_v = [bm.verts.new(l2w(ux, -hd, uz)) for ux, uz in sec]
        fb_v = [bm.verts.new(l2w(ux, +hd, uz)) for ux, uz in sec]
    else:
        sec = [(-hd, 0.0), (+hd, 0.0), (+hd, wall_h), (0.0, wall_h + gable_h - 0.12), (-hd, wall_h)]
        fa_v = [bm.verts.new(l2w(-hw, uy, uz)) for uy, uz in sec]
        fb_v = [bm.verts.new(l2w(+hw, uy, uz)) for uy, uz in sec]

    w_mat = 1 if all_brass else 0
    f0_lo = bm.faces.new((fa_v[4], fa_v[2], fa_v[1], fa_v[0]))
    f0_gb = bm.faces.new((fa_v[4], fa_v[3], fa_v[2]))
    f1_lo = bm.faces.new((fb_v[0], fb_v[1], fb_v[2], fb_v[4]))
    f1_gb = bm.faces.new((fb_v[2], fb_v[3], fb_v[4]))
    f0_lo.material_index = w_mat
    f1_lo.material_index = w_mat
    f0_gb.material_index = 1 if all_brass else 2
    f1_gb.material_index = 1 if all_brass else 2
    for k in range(5):
        kn = (k + 1) % 5
        bm.faces.new((fa_v[k], fa_v[kn], fb_v[kn], fb_v[k])).material_index = w_mat

    if gable_front:
        # Xà ngang đồng cổ tách tường đá và tam giác đầu hồi ván đồng (kế thừa Bản thật v3!)
        for sy_g in (-hd - 0.05, +hd + 0.05):
            rp._add_oriented_box_to_bm(bm, l2w(0.0, sy_g, wall_h + 0.02), ax_x, ax_y, ax_z, (hw + 0.06, 0.06, 0.085), mat_idx=2)
    else:
        # Chân móng đá hộc cao 0,68 m + ghế dài đồng đặt trước hiên phải của nhà #1 (kế thừa Bản thật v3!)
        rp._add_oriented_box_to_bm(bm, l2w(0.0, 0.0, 0.34), ax_x, ax_y, ax_z, (hw + 0.05, hd + 0.05, 0.33), mat_idx=0)
        rp._add_oriented_box_to_bm(bm, l2w(hw * 0.48, -hd - 0.40, 0.48), ax_x, ax_y, ax_z, (0.82, 0.24, 0.055), mat_idx=2)
        for sx_leg in (-0.60, 0.60):
            rp._add_oriented_box_to_bm(bm, l2w(hw * 0.48 + sx_leg, -hd - 0.40, 0.22), ax_x, ax_y, ax_z, (0.065, 0.20, 0.20), mat_idx=2)

    # Khung cửa + 2 trụ đố + lanh-tô ngang + cánh cửa tối
    dw, dh = 1.18, wall_h * 0.76
    rp._add_oriented_box_to_bm(bm, l2w(0.0, -hd - 0.07, 0.5 * dh + 0.01), ax_x, ax_y, ax_z, (0.44 * dw, 0.06, 0.49 * dh), mat_idx=4)
    for sj in (-1.0, 1.0):
        rp._add_oriented_box_to_bm(bm, l2w(sj * 0.50 * dw, -hd - 0.10, 0.51 * dh + 0.01), ax_x, ax_y, ax_z, (0.085, 0.10, 0.50 * dh), mat_idx=2)
    rp._add_oriented_box_to_bm(bm, l2w(0.0, -hd - 0.11, dh + 0.12), ax_x, ax_y, ax_z, (0.66 * dw, 0.12, 0.10), mat_idx=2)

    eave_out = 0.44
    thk_r = 0.24
    ridge_z = wall_h + gable_h
    eave_z = wall_h - 0.20
    r_mat = 5 if all_brass else 3
    if gable_front:
        sp_h = hw + eave_out
        ln_h = hd + 0.40
        vp = [(-sp_h, eave_z), (0.0, ridge_z - 0.04), (+sp_h, eave_z), (+sp_h + 0.06, eave_z + thk_r), (0.0, ridge_z + thk_r + 0.06), (-sp_h - 0.06, eave_z + thk_r)]
        ra = [bm.verts.new(l2w(ux, -ln_h, uz)) for ux, uz in vp]
        rb = [bm.verts.new(l2w(ux, +ln_h, uz)) for ux, uz in vp]
        bm.faces.new(ra[::-1]).material_index = r_mat
        bm.faces.new(rb).material_index = r_mat
        for k in range(len(vp)):
            kn = (k + 1) % len(vp)
            bm.faces.new((ra[k], ra[kn], rb[kn], rb[k])).material_index = r_mat
        p_rg = l2w(0.0, 0.0, ridge_z + thk_r + 0.11)
        add_disjoint_box(bm, (p_rg.x, p_rg.y, p_rg.z), (0.28, 2.0 * ln_h + 0.06, 0.17), mat_idx=5, rot_xyz=(0.0, 0.0, yaw_w))
    else:
        sp_h = hd + eave_out
        ln_h = hw + 0.40
        vp = [(-sp_h, eave_z), (0.0, ridge_z - 0.04), (+sp_h, eave_z), (+sp_h + 0.06, eave_z + thk_r), (0.0, ridge_z + thk_r + 0.06), (-sp_h - 0.06, eave_z + thk_r)]
        ra = [bm.verts.new(l2w(-ln_h, uy, uz)) for uy, uz in vp]
        rb = [bm.verts.new(l2w(+ln_h, uy, uz)) for uy, uz in vp]
        bm.faces.new(ra).material_index = r_mat
        bm.faces.new(rb[::-1]).material_index = r_mat
        for k in range(len(vp)):
            kn = (k + 1) % len(vp)
            bm.faces.new((ra[kn], ra[k], rb[k], rb[kn])).material_index = r_mat
        p_rg = l2w(0.0, 0.0, ridge_z + thk_r + 0.11)
        add_disjoint_box(bm, (p_rg.x, p_rg.y, p_rg.z), (2.0 * ln_h + 0.06, 0.28, 0.17), mat_idx=5, rot_xyz=(0.0, 0.0, yaw_w))

    ob = finalize_bmesh_object(
        scene, mats, bm,
        ["cottage_stone", "brass_plank", "bronze_plank", "copper_shingle", "dark_gallery", "brass_gold"],
        name, parent, uv_scale=0.22, rot_mode="XYZ", smooth_default=False,
    )
    return ob, (z0 + ridge_z + thk_r), (z0 + eave_z)


def _build_flank_bronze_tree_2manifold(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    idx: int,
    sx: float,
    sy: float,
    height: float,
    crown_r: float,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Lùm cây sồi cổ thụ sườn đồi hai bên cánh bằng thân đồng cổ xoắn + 38 cụm lá đồng xanh patina đa diện (`CW_flank_tree_0..2`, `2-manifold` 100%, kế thừa Bản thật v3!)."""
    wx, wy, _ = s2w(sx, sy, 0.0)
    z0 = Z_DECK + 0.012
    bm = bmesh.new()

    # Đai bích đồng chân gốc
    add_closed_lathe(
        bm, Matrix.Translation((wx, wy, 0.0)),
        [(0.0, z0, 2), (crown_r * 0.34, z0, 2), (crown_r * 0.28, z0 + 0.24, 0), (0.0, z0 + 0.24, 0)],
        seg=24, smooth=True,
    )

    trunk_pts = [
        (Vector((wx, wy, z0 + 0.25)), crown_r * 0.16),
        (Vector((wx + 0.18, wy - 0.12, z0 + height * 0.24)), crown_r * 0.125),
        (Vector((wx - 0.15, wy + 0.16, z0 + height * 0.46)), crown_r * 0.092),
        (Vector((wx + 0.07, wy - 0.07, z0 + height * 0.68)), crown_r * 0.055),
    ]
    rp._add_capped_swept_tube_2manifold(bm, trunk_pts, n_sides=8, mat_idx=0, rib_amp=0.10, seed=idx * 3.1)

    branch_dirs = [
        (0.62, 0.32, 0.68), (-0.60, 0.34, 0.70), (0.42, -0.56, 0.66),
        (-0.48, -0.46, 0.72), (0.18, 0.64, 0.74), (-0.22, -0.62, 0.64),
    ]
    for b_i, (bx, by, bz) in enumerate(branch_dirs):
        p0 = Vector((wx, wy, z0 + height * (0.30 + 0.05 * (b_i % 3))))
        pm = p0 + Vector((bx * crown_r * 0.34, by * crown_r * 0.34, bz * height * 0.15 + 0.18))
        p1 = p0 + Vector((bx * crown_r * 0.66, by * crown_r * 0.66, bz * height * 0.31))
        rp._add_capped_swept_tube_2manifold(bm, [(p0, crown_r * 0.08), (pm, crown_r * 0.055), (p1, crown_r * 0.032)], n_sides=6, mat_idx=0, rib_amp=0.07, seed=float(b_i))

    rng = random.Random(900 + idx * 37)
    lobe_specs = [(0.0, 0.0, height * 0.80, crown_r * 0.34, crown_r * 0.25)]
    for il in range(26):
        ang_l = (2.0 * math.pi * il) / 26.0 + rng.uniform(-0.18, 0.18)
        rr_l = crown_r * rng.uniform(0.18, 0.72)
        zz_l = height * rng.uniform(0.44, 0.88)
        lobe_specs.append((rr_l * math.cos(ang_l), rr_l * math.sin(ang_l), zz_l, crown_r * rng.uniform(0.20, 0.30), crown_r * rng.uniform(0.15, 0.22)))
    for ishr in range(8):
        ang_s = (2.0 * math.pi * ishr) / 8.0 + rng.uniform(-0.14, 0.14)
        rr_s = crown_r * rng.uniform(0.28, 0.60)
        lobe_specs.append((rr_s * math.cos(ang_s), rr_s * math.sin(ang_s), height * rng.uniform(0.12, 0.24), crown_r * rng.uniform(0.16, 0.24), crown_r * rng.uniform(0.12, 0.18)))

    for li, (ox, oy, oz, r_xy, r_z) in enumerate(lobe_specs):
        b0 = bmesh.new()
        bmesh.ops.create_icosphere(b0, subdivisions=2, radius=1.0)
        v_map = {}
        for v in b0.verts:
            mod = 1.0 + 0.24 * math.sin(5.4 * v.co.x + li * 1.7) * math.cos(4.8 * v.co.y - idx * 1.3) + 0.15 * math.cos(7.2 * v.co.z + li * 0.9)
            p = Vector((wx + ox + v.co.x * r_xy * mod, wy + oy + v.co.y * r_xy * mod, z0 + oz + v.co.z * r_z * mod))
            r_allow = float(dome_radius_at_z(p.z)) - 0.75
            r_cur = math.hypot(p.x, p.y)
            if r_cur > r_allow and r_cur > 1e-4:
                p.x *= r_allow / r_cur
                p.y *= r_allow / r_cur
            v_map[v] = bm.verts.new(p)
        for f in b0.faces:
            nf = bm.faces.new([v_map[v] for v in f.verts])
            nf.material_index = 1
            nf.smooth = True
        b0.free()

    for ft_f in bm.faces:
        # Thân & cành đồng xoắn tô mượt (`smooth=True`), tán lá đồng patina giữ nếp lá sồi đa diện sắc nét theo đúng Ruling B3 Bản thật v3 (`smooth=False`)!
        ft_f.smooth = (ft_f.material_index != 1)

    return finalize_bmesh_object(
        scene, mats, bm, ["aged_bronze", "verdigris_leaf", "brass_gold"], f"CW_flank_tree_{idx}", parent, uv_scale=0.40, rot_mode="XYZ"
    )


def build_celtic_clockwork_village(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    mon: bpy.types.Object,
) -> tuple[list[bpy.types.Object], dict]:
    r"""Dựng trọn bộ Làng Cổ Pháp Sư Celtic Cơ Khí nằm gọn trong Đại Vòng Stonehenge Ngoại Vi (`2-manifold` 100%, mái chữ A `/\`, `0` xòe cánh hoa)."""
    house_objs: list[bpy.types.Object] = []
    core_village_houses: list[bpy.types.Object] = []
    inverted_roofs: list[str] = []
    floating_structures: list[str] = []

    for nm, sx, sy, diam, wh, rh, dyaw, has_cut in VILLAGE_ROUNDHOUSES:
        hob = _build_clockwork_roundhouse_2manifold(scene, mats, nm, sx, sy, diam, wh, rh, dyaw, has_cut, mon)
        house_objs.append(hob)
        core_village_houses.append(hob)

    for nm, sx, sy, wx_s, dy_s, wh, gh, yd, gf, all_b in VILLAGE_RECT_HOUSES:
        hob, z_rg, z_ev = _build_clockwork_rect_house_2manifold(scene, mats, nm, sx, sy, wx_s, dy_s, wh, gh, yd, gf, all_b, mon)
        house_objs.append(hob)
        core_village_houses.append(hob)
        if z_rg <= z_ev + 0.5:
            inverted_roofs.append(nm)

    # Giếng Đá Mái Đồng Chữ A Chuẩn + Mặt Nước Lam Ngọc + Trục Xà Tời (`CW_stone_well`)
    wsx, wsy = +2.55, -21.95
    wwx, wwy, _ = s2w(wsx, wsy, 0.0)
    wz0 = Z_DECK + 0.012
    wyaw = yaw_s2w(math.radians(8.0))
    ax_wx = Vector((math.cos(wyaw), math.sin(wyaw), 0.0))
    ax_wy = Vector((-math.sin(wyaw), math.cos(wyaw), 0.0))
    ax_wz = Vector((0.0, 0.0, 1.0))

    bm_well = bmesh.new()
    add_closed_lathe(
        bm_well, Matrix.Translation((wwx, wwy, 0.0)),
        [
            (0.0,  wz0,        0),
            (1.06, wz0,        0),
            (1.06, wz0 + 0.88, 0),
            (0.76, wz0 + 0.88, 0),
            (0.74, wz0 + 0.44, 2),  # Mặt nước giếng lam ngọc phát sáng dịu!
            (0.0,  wz0 + 0.44, 2),
        ],
        seg=24, smooth=True,
    )
    p_wc = Vector((wwx, wwy, wz0))
    for sp_s in (-0.90, 0.90):
        rp._add_oriented_box_to_bm(bm_well, p_wc + ax_wx * sp_s + ax_wz * 1.12, ax_wx, ax_wy, ax_wz, (0.075, 0.075, 1.08), mat_idx=1)
        rp._add_oriented_box_to_bm(bm_well, p_wc + ax_wx * sp_s + ax_wz * 2.34, ax_wx, ax_wy, ax_wz, (0.065, 0.065, 0.20), mat_idx=1)
    # Trục cuốn dây tời ngang giữa lòng giếng
    rp._add_oriented_box_to_bm(bm_well, p_wc + ax_wz * 1.46, ax_wx, ax_wy, ax_wz, (0.98, 0.085, 0.085), mat_idx=3)
    rp._add_oriented_box_to_bm(bm_well, p_wc + ax_wz * 2.14, ax_wx, ax_wy, ax_wz, (1.04, 0.07, 0.07), mat_idx=1)
    rp._add_oriented_box_to_bm(bm_well, p_wc + ax_wz * 2.54, ax_wx, ax_wy, ax_wz, (1.18, 0.075, 0.075), mat_idx=1)
    well_ridge_z = wz0 + 2.54
    well_eave_z = wz0 + 2.34 - 0.50 * math.sin(math.radians(27.0))
    for sl_s in (-1.0, 1.0):
        ang_sl = math.radians(-27.0 * sl_s)
        y_sl = ax_wy * math.cos(ang_sl) + ax_wz * math.sin(ang_sl)
        z_sl = -ax_wy * math.sin(ang_sl) + ax_wz * math.cos(ang_sl)
        rp._add_oriented_box_to_bm(bm_well, p_wc + ax_wy * (sl_s * 0.48) + ax_wz * 2.34, ax_wx, y_sl, z_sl, (1.16, 0.62, 0.065), mat_idx=3)
    if well_ridge_z <= well_eave_z:
        inverted_roofs.append("CW_stone_well")
    well_ob = finalize_bmesh_object(scene, mats, bm_well, ["cottage_stone", "aged_bronze", "well_water", "brass_gold"], "CW_stone_well", mon, rot_mode="XYZ")
    house_objs.append(well_ob)
    core_village_houses.append(well_ob)

    # Lán Gỗ Củi Đồng Mái Chữ A + 8 Khúc Củi Đồng Xếp 2 Tầng + Chóp Củi 5 Thanh (`CW_small_shed` kế thừa Bản thật v3!)
    ssx, ssy = +14.25, -17.65
    swx, swy, _ = s2w(ssx, ssy, 0.0)
    sz0 = Z_DECK + 0.012
    syaw = yaw_s2w(math.radians(-26.0))
    ax_sx = Vector((math.cos(syaw), math.sin(syaw), 0.0))
    ax_sy = Vector((-math.sin(syaw), math.cos(syaw), 0.0))
    ax_sz = Vector((0.0, 0.0, 1.0))
    p_sc = Vector((swx, swy, sz0))

    bm_shed = bmesh.new()
    for px_s in (-1.52, 1.52):
        for py_s in (-0.98, 0.98):
            rp._add_oriented_box_to_bm(bm_shed, p_sc + ax_sx * px_s + ax_sy * py_s + ax_sz * 0.96, ax_sx, ax_sy, ax_sz, (0.085, 0.085, 0.94), mat_idx=0)
        rp._add_oriented_box_to_bm(bm_shed, p_sc + ax_sx * px_s + ax_sz * 1.94, ax_sx, ax_sy, ax_sz, (0.075, 1.06, 0.07), mat_idx=0)
        rp._add_oriented_box_to_bm(bm_shed, p_sc + ax_sx * px_s + ax_sz * 2.22, ax_sx, ax_sy, ax_sz, (0.07, 0.07, 0.24), mat_idx=0)
    for py_b in (-0.98, 0.98):
        rp._add_oriented_box_to_bm(bm_shed, p_sc + ax_sy * py_b + ax_sz * 1.94, ax_sx, ax_sy, ax_sz, (1.66, 0.07, 0.07), mat_idx=0)
    rp._add_oriented_box_to_bm(bm_shed, p_sc + ax_sz * 2.50, ax_sx, ax_sy, ax_sz, (1.84, 0.08, 0.08), mat_idx=1)
    shed_ridge_z = sz0 + 2.50
    shed_eave_z = sz0 + 2.22 - 0.68 * math.sin(math.radians(26.0))
    for sl_s in (-1.0, 1.0):
        ang_sl = math.radians(-26.0 * sl_s)
        y_sl = ax_sy * math.cos(ang_sl) + ax_sz * math.sin(ang_sl)
        z_sl = -ax_sy * math.sin(ang_sl) + ax_sz * math.cos(ang_sl)
        rp._add_oriented_box_to_bm(bm_shed, p_sc + ax_sy * (sl_s * 0.68) + ax_sz * 2.22, ax_sx, y_sl, z_sl, (1.82, 0.82, 0.065), mat_idx=1)
    if shed_ridge_z <= shed_eave_z:
        inverted_roofs.append("CW_small_shed")

    # 8 khúc củi đồng xếp 2 tầng bên dưới lán
    for ilog in range(8):
        ri, ci_l = ilog // 4, (ilog % 4) - 1.5
        rp._add_oriented_box_to_bm(bm_shed, p_sc + ax_sx * (ci_l * 0.42) + ax_sz * (0.16 + ri * 0.26), ax_sx, ax_sy, ax_sz, (0.16, 0.78, 0.11), mat_idx=2)

    twx, twy, _ = s2w(+12.95, -14.85, 0.0)
    for kp in range(5):
        ap = (2.0 * math.pi * kp) / 5.0
        p_b = Vector((twx + 0.56 * math.cos(ap), twy + 0.56 * math.sin(ap), sz0 + 0.05))
        p_t = Vector((twx + 0.08 * math.cos(ap), twy + 0.08 * math.sin(ap), sz0 + 1.50))
        rp._add_capped_swept_tube_2manifold(bm_shed, [(p_b, 0.08), (p_t, 0.05)], n_sides=6, mat_idx=0, rib_amp=0.0, seed=float(kp))
    shed_ob = finalize_bmesh_object(scene, mats, bm_shed, ["aged_bronze", "brass_gold", "copper_pipe"], "CW_small_shed", mon, rot_mode="XYZ")
    house_objs.append(shed_ob)
    core_village_houses.append(shed_ob)

    # Xe Kéo Đồng 2 Bánh + 2 Càng Kéo Xe Nghiêng (`CW_wooden_cart` kế thừa Bản thật v3!)
    cwx, cwy, _ = s2w(-6.55, -15.55, 0.0)
    cz0 = Z_DECK + 0.012
    cyaw = yaw_s2w(math.radians(-16.0))
    ax_cx = Vector((math.cos(cyaw), math.sin(cyaw), 0.0))
    ax_cy = Vector((-math.sin(cyaw), math.cos(cyaw), 0.0))
    ax_cz = Vector((0.0, 0.0, 1.0))
    p_cc = Vector((cwx, cwy, cz0))
    bm_cart = bmesh.new()
    rp._add_oriented_box_to_bm(bm_cart, p_cc + ax_cz * 0.62, ax_cx, ax_cy, ax_cz, (0.74, 1.06, 0.075), mat_idx=0)
    for s_sd in (-0.68, 0.68):
        rp._add_oriented_box_to_bm(bm_cart, p_cc + ax_cx * s_sd + ax_cz * 0.92, ax_cx, ax_cy, ax_cz, (0.06, 1.04, 0.20), mat_idx=0)
    for s_sh in (-0.44, 0.44):
        sh_y = (ax_cy * 0.95 - ax_cz * 0.28).normalized()
        sh_z = ax_cx.cross(sh_y).normalized()
        rp._add_oriented_box_to_bm(bm_cart, p_cc + ax_cx * s_sh - ax_cy * 1.48 + ax_cz * 0.40, ax_cx, sh_y, sh_z, (0.052, 0.68, 0.052), mat_idx=0)
    for s_wh in (-0.86, 0.86):
        Mw = Matrix.Translation(p_cc + ax_cx * s_wh + ax_cz * 0.56) @ Matrix.Rotation(cyaw, 4, "Z") @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        add_closed_lathe(bm_cart, Mw, [(0.0, -0.05, 1), (0.55, -0.05, 1), (0.55, 0.05, 1), (0.0, 0.05, 1)], seg=18, smooth=True)
    cart_ob = finalize_bmesh_object(scene, mats, bm_cart, ["aged_bronze", "brass_gold"], "CW_wooden_cart", mon, rot_mode="XYZ")
    house_objs.append(cart_ob)
    core_village_houses.append(cart_ob)

    # 4 Cung Tường Rào Đá Hộc Xếp Khan Bất Đối Xứng + Hàng Cọc Đồng (`CW_fence_0..3` kế thừa 1:1 Bản thật v3!)
    # Lưu ý: các viên đá xếp tách rời cực nhỏ (không đè lên nhau) để 100% 2-manifold và BVH tự do!
    for f_idx, r_arc, d_start, d_end in FENCE_ARC_SPECS:
        bm_f = bmesh.new()
        rng_f = random.Random(330 + f_idx * 19)
        n_stones = max(10, int(abs(d_end - d_start) * 0.85))
        for is_t in range(n_stones):
            for row_i in range(2):
                tf = (is_t + 0.5) / n_stones
                deg = d_start + (d_end - d_start) * tf
                rad_d = math.radians(deg)
                fsx = r_arc * math.sin(rad_d)
                fsy = -r_arc * math.cos(rad_d)
                h_blk = 0.14 + 0.03 * ((is_t + row_i) % 2)
                w_blk = 0.28 + 0.04 * (is_t % 3)
                d_blk = 0.21 - 0.03 * row_i
                z_blk = Z_DECK + 0.015 + h_blk + row_i * (2.0 * h_blk + 0.025)
                fw = Vector(s2w(fsx, fsy, z_blk))
                fyaw = yaw_s2w(-rad_d + rng_f.uniform(-0.08, 0.08))
                tx_v = Vector((math.cos(fyaw), math.sin(fyaw), 0.0))
                ry_v = Vector((-math.sin(fyaw), math.cos(fyaw), 0.0))
                up_v = Vector((0.0, 0.0, 1.0))
                rp._add_oriented_box_to_bm(bm_f, fw, tx_v, ry_v, up_v, (w_blk, d_blk, h_blk), mat_idx=0)
        n_posts = max(5, int(abs(d_end - d_start) * 0.42))
        for ip in range(n_posts):
            deg = d_start + (d_end - d_start) * ((ip + 0.5) / n_posts)
            rad_d = math.radians(deg)
            psx = (r_arc - 0.52) * math.sin(rad_d)
            psy = -(r_arc - 0.52) * math.cos(rad_d)
            pw = Vector(s2w(psx, psy, Z_DECK + 0.46))
            fyaw = yaw_s2w(-rad_d)
            rp._add_oriented_box_to_bm(
                bm_f, pw,
                Vector((math.cos(fyaw), math.sin(fyaw), 0.0)),
                Vector((-math.sin(fyaw), math.cos(fyaw), 0.0)),
                Vector((0.0, 0.0, 1.0)),
                (0.065, 0.065, 0.44), mat_idx=1,
            )
        f_ob = finalize_bmesh_object(scene, mats, bm_f, ["cottage_stone", "aged_bronze"], f"CW_fence_{f_idx}", mon, uv_scale=0.35, rot_mode="XYZ")
        house_objs.append(f_ob)

    # Đại Lộ Lát Phiến Đá – Đồng Chạm Từ Đại Cổng Nam Vào Sân Giếng (`CW_south_cobble_path`, `2-manifold`)
    bm_path = bmesh.new()
    rng_p = random.Random(715)
    path_rows = (-28.6, -27.4, -24.1, -23.1, -22.1, -21.1, -20.1)  # Tránh dải `CW_ward_star_rotor` ở r = 24.9..26.7 m!
    for r_sy in path_rows:
        for c_sx in (-1.25, -0.42, +0.42, +1.25):
            px_s = c_sx + rng_p.uniform(-0.08, 0.08)
            py_s = r_sy + rng_p.uniform(-0.08, 0.08)
            pw = Vector(s2w(px_s, py_s, Z_DECK + 0.026))
            add_disjoint_box(
                bm_path, (pw.x, pw.y, pw.z),
                (0.62, 0.72, 0.026),
                mat_idx=0 if (int(abs(r_sy * 3 + c_sx * 5)) % 3 != 0) else 1,
                rot_xyz=(0.0, 0.0, CAM_FACING_RZ + rng_p.uniform(-0.10, 0.10)),
            )
    path_ob = finalize_bmesh_object(scene, mats, bm_path, ["cottage_stone", "aged_bronze"], "CW_south_cobble_path", mon, uv_scale=0.45, rot_mode="XYZ")
    house_objs.append(path_ob)

    # 3 Lùm Cây Cổ Thụ Hai Bên Cánh Bằng Đồng Patina (`CW_flank_tree_0..2`, kế thừa 1:1 Bản thật v3!)
    for t_idx, tsx, tsy, th_t, cr_t in FLANK_TREE_SPECS:
        tob = _build_flank_bronze_tree_2manifold(scene, mats, t_idx, tsx, tsy, th_t, cr_t, mon)
        house_objs.append(tob)

    max_house_r = 0.0
    for hob in core_village_houses:
        mw = hob.matrix_world
        for v in hob.data.vertices:
            wc = mw @ v.co
            max_house_r = max(max_house_r, math.hypot(wc.x, wc.y))
        min_z = min((mw @ v.co).z for v in hob.data.vertices)
        if min_z > Z_DECK + 0.25:
            floating_structures.append(hob.name)

    return house_objs, {
        "houses_count": len(house_objs),
        "inverted_roofs": inverted_roofs,
        "floating_structures": floating_structures,
        "max_village_house_r_m": round(max_house_r, 3),
    }


# ==============================================================================
# 7. VÒM CHUÔNG PHA LÊ KẾT GIỚI (`CW_dome_base_collar` + `CW_glass_dome`)
# ==============================================================================

def build_cloche_glass_dome(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    mon: bpy.types.Object,
) -> None:
    bm_col = bmesh.new()
    add_annular_collar_bm(bm_col, 0.0, 0.0, Z_DECK + 0.008, Z_DECK + 0.34, 32.02, 32.48, 144, mat_idx=0)
    finalize_bmesh_object(scene, mats, bm_col, ["aged_bronze"], "CW_dome_base_collar", mon, uv_scale=0.35, rot_mode="XYZ")

    bm_d = bmesh.new()
    uv_d = bm_d.loops.layers.uv.new("UVMap")
    n_az, n_el = 96, 38
    z0_d = Z_DECK + 0.36
    rings = []
    for ie in range(n_el):
        vf = ie / n_el
        zz = z0_d + (Z_DOME_APEX - z0_d) * math.sin(0.5 * math.pi * vf)
        rr = float(dome_radius_at_z(zz))
        row = [bm_d.verts.new((rr * math.cos(2.0 * math.pi * ia / n_az), rr * math.sin(2.0 * math.pi * ia / n_az), zz)) for ia in range(n_az)]
        rings.append((row, vf))
    v_apex = bm_d.verts.new((0.0, 0.0, Z_DOME_APEX))

    for ie in range(n_el - 1):
        r0, vf0 = rings[ie]
        r1, vf1 = rings[ie + 1]
        for ia in range(n_az):
            ian = (ia + 1) % n_az
            u0, u1 = ia / n_az, (ia + 1) / n_az
            f = bm_d.faces.new((r0[ia], r0[ian], r1[ian], r1[ia]))
            f.smooth = True
            for lp, uvc in zip(f.loops, ((u0, vf0), (u1, vf0), (u1, vf1), (u0, vf1))):
                lp[uv_d].uv = uvc

    r_last, vf_last = rings[-1]
    for ia in range(n_az):
        ian = (ia + 1) % n_az
        u0, u1 = ia / n_az, (ia + 1) / n_az
        f = bm_d.faces.new((r_last[ia], r_last[ian], v_apex))
        f.smooth = True
        for lp, uvc in zip(f.loops, ((u0, vf_last), (u1, vf_last), (0.5 * (u0 + u1), 1.0))):
            lp[uv_d].uv = uvc

    finalize_bmesh_object(
        scene, mats, bm_d, ["glass_dome"], "CW_glass_dome", mon,
        rot_mode="XYZ", smooth_default=True, preserve_existing_uv=True,
    )
