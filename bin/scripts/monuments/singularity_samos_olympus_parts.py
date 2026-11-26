"""
Bộ hàm dựng Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus (Wave 3 — E5 `singularity-samos-olympus`)
— dùng chung cho BẢN THẬT (`monuments/assemble_samos_olympus.py`) và BẢN CƠ KHÍ (`clockwork/singularity_samos_olympus_mechanism_parts.py`).

Nguồn chuẩn 1:1:
  - `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e5_olympus_samos_real_hero.jpg`
  - `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e5_olympus_samos_clockwork_hero.jpg`
  - `E:\\Akunarch\\docs\\p_all\\wave3_design.md` (mục E5)

Hệ trục thế giới Blender (Z-up, đơn vị mét, khớp `PreviewCam` nhìn từ `(+6.8, -7.6, +4.4)`):
  - `-Y`: hướng chéo xuống-trái trên khung ảnh (mặt tiền Đại điện, Thang lớn giữa, hướng mở Exedra & Đài phun)
  - `+X`: hướng chéo xuống-phải trên khung ảnh (hàng cột hông Đại điện, Thang phải dài, bệ Cây ô liu hoa tím)
  - `(+X, -Y)`: mũi tiền cảnh gần camera nhất (bến nước lục giác Ø 60 m & Thuyền Trireme 14 m)
  - `(-X, -Y)`: cánh trái (Rotunda vòm bạc Ø 9 m)
  - Đỉnh vòm vàng Đại điện đạt `z ≈ 64,2 m`.

Chống spoil / khoá Tác giả (L2, L4):
  - Tượng vàng chỉ là tượng thần Hy Lạp cổ vô danh cầm đinh ba (`generic golden statues`), tuyệt đối KHÔNG Fiora,
    KHÔNG Tom, KHÔNG Zeus/Apollo/Pha, KHÔNG Diệt Thần Tiễn, KHÔNG cung tên.
  - Thuyền Trireme trống hoàn toàn (không thuỷ thủ, không nhân vật).
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
MONUMENTS_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path(r"E:\Akunarch\bin\scripts\monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402

PROJECT_DIR = Path(r"E:\Akunarch\projects\singularity-samos-olympus")
PARTS_DIR = PROJECT_DIR / "parts"

# ---------------- mốc kích thước chuẩn E5 (m) — tách bạch hoàn toàn Exedra & Thềm Thang Lớn ----------------
HEX_R_OUTER = 30.0          # Ø 60 m đỉnh-đỉnh
HEX_R_INNER = 28.6
Z_BASE_BOT = 0.0
Z_SEA_TOP = 2.0
Z_RIM_TOP = 2.35

# Exedra tiền cảnh-trái (toàn bộ vòng 26 cột đứng hoàn toàn phía trước vách núi đỉnh, 0 cột bị lấp)
EXEDRA_CX, EXEDRA_CY, EXEDRA_Z = -6.8, -12.0, 18.0
EXEDRA_R = 9.2              # Ø 18,4 m
FOUNT_CX, FOUNT_CY = -7.8, -20.8
FOUNT_R = 2.0               # Ø 4,0 m

# Rotunda cánh trái
ROT_CX, ROT_CY, ROT_Z = -17.0, -2.4, 23.0
ROT_R = 4.5                 # Ø 9,0 m

# Bệ Cây ô liu cổ thụ hoa tím bên phải
OLIVE_CX, OLIVE_CY, OLIVE_Z = 16.8, 5.5, 36.2
OLIVE_PED_R = 3.2           # Ø 6,4 m

# Đại điện đỉnh núi (lùi về (+X, +Y) đúng bố cục isometric concept để sảnh thang trước ngồi vững trên mỏm đá đặc)
TEMPLE_CX, TEMPLE_CY, TEMPLE_Z = 2.6, 9.8, 39.0
TEMPLE_W = 17.8             # rộng theo X
TEMPLE_L = 21.2             # dài theo Y (tỷ lệ cổ điển 6 × 8 cột chu vi)
TEMPLE_STYL_Z = 41.2        # mặt sàn cột
TEMPLE_COL_H = 9.0          # cột 9 m -> z = 50.2
TEMPLE_CORNICE_Z = 52.3
TEMPLE_PED_APEX_Z = 56.0
DOME_CX, DOME_CY, DOME_BASE_Z = 2.6, 10.2, 56.4
DOME_R = 5.0                # Ø 10 m -> đỉnh lồng đèn z ≈ 64,2 m

CAM_AZ = math.atan2(-7.6, 6.8)  # hướng nhìn từ (+6.8, -7.6)
HEX_ROT0 = CAM_AZ + math.pi / 6.0  # cạnh đáy lục giác nằm ngang song song khung hình


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict


# ---------------- vật liệu PBR thủ tục 2K/1K (0 MB VRAM GPU) ----------------

def _build_sunstar_plaza_material(clockwork_mode: bool = False) -> bpy.types.Material:
    """Nền cẩm thạch trắng (hoặc thép bạc phay cơ khí) khảm Mặt Trời Helios 16 tia & diềm chìa khoá Hy Lạp mạ vàng."""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / ("metal_plate_02" if clockwork_mode else "marble_01")
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    px = (xx - 0.5) * 2.0
    py = (yy - 0.5) * 2.0
    rr = np.hypot(px, py)
    ang = np.arctan2(py, px)

    sector = ((ang + math.pi) / (2.0 * math.pi)) * 16.0
    sec_idx = np.floor(sector).astype(np.int32) % 16
    sec_u = np.abs((sector - np.floor(sector)) - 0.5) * 2.0
    r_tip = np.where((sec_idx % 2) == 0, 0.58, 0.43)
    ray_half_w = np.clip((r_tip - rr) / np.maximum(r_tip - 0.13, 1e-4), 0.0, 1.0) ** 0.76
    in_rays = (rr >= 0.13) & (rr <= r_tip) & (sec_u <= ray_half_w * 0.72)
    in_core = (rr <= 0.115) | ((rr >= 0.130) & (rr <= 0.158))
    meander_1 = (rr >= 0.61) & (rr <= 0.67) & (np.sin(ang * 48.0 + np.sign(np.sin((rr - 0.64) * 125.0)) * 0.9) > -0.15)
    meander_2 = (rr >= 0.83) & (rr <= 0.89) & (np.cos(ang * 64.0 + np.sign(np.cos((rr - 0.86) * 125.0)) * 0.9) > -0.15)
    ring_lines = (
        (np.abs(rr - 0.595) < 0.010)
        | (np.abs(rr - 0.685) < 0.010)
        | (np.abs(rr - 0.815) < 0.010)
        | (np.abs(rr - 0.905) < 0.010)
    )
    gold_mask = (in_rays | in_core | meander_1 | meander_2 | ring_lines).astype(np.float32)[:, :, None]
    luma = np.mean(diff, axis=2, keepdims=True)
    if clockwork_mode:
        base_col = np.clip(np.array([0.58, 0.61, 0.66], dtype=np.float32)[None, None, :] * (0.82 + 0.26 * luma), 0.14, 0.92)
        base_met = 0.66
    else:
        base_col = np.clip(np.array([0.89, 0.89, 0.90], dtype=np.float32)[None, None, :] * (0.82 + 0.24 * luma), 0.12, 0.97)
        base_met = 0.0
    gold_col = np.array([0.90, 0.68, 0.22], dtype=np.float32)[None, None, :] * (0.86 + 0.16 * luma)

    albedo = np.clip(base_col * (1.0 - gold_mask) + gold_col * gold_mask, 0.05, 0.98)
    r_out = np.clip((rgh * 0.48 + 0.20) * (1.0 - gold_mask) + 0.24 * gold_mask, 0.16, 0.82)
    m_out = base_met * (1.0 - gold_mask) + 0.84 * gold_mask
    orm_out = np.concatenate([np.full_like(r_out, 0.95), r_out, m_out], axis=2)

    tag = "cw_sunstar" if clockwork_mode else "sm_sunstar"
    col_img = kit.save_np_img(albedo, kit.BAKED_DIR / f"{tag}_col.jpg", is_data=False)
    orm_img = kit.save_np_img(orm_out, kit.BAKED_DIR / f"{tag}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{tag}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(f"SM_{tag}_plaza", col_img, orm_img, nor_img, normal_strength=0.60)


def _build_coffered_gold_dome_material() -> bpy.types.Material:
    """Vật liệu vòm đồng mạ vàng dập ô coffer hoa thị cho Đại điện Olympus."""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "metal_plate_02"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    cx_grid = np.abs(((xx * 12.0) % 1.0) - 0.5) * 2.0
    cy_grid = np.abs(((yy * 12.0) % 1.0) - 0.5) * 2.0
    coffer_frame = np.maximum(cx_grid, cy_grid)
    rosette = np.exp(-(((np.hypot(cx_grid, cy_grid) - 0.34) / 0.13) ** 2)) * (
        0.5 + 0.5 * np.cos(np.arctan2(cy_grid, cx_grid) * 8.0)
    )
    emboss = np.clip(0.55 * (coffer_frame > 0.78).astype(np.float32) + 0.68 * rosette, 0.0, 1.0)
    patina = 0.86 + 0.14 * np.mean(diff, axis=2, keepdims=True)
    albedo = np.clip(
        np.array([0.89, 0.68, 0.23], dtype=np.float32)[None, None, :] * patina * (0.78 + 0.28 * emboss[:, :, None]),
        0.06,
        0.98,
    )
    ao_ch = np.clip(0.76 + 0.24 * emboss[:, :, None], 0.0, 1.0)
    r_ch = np.clip(0.24 + 0.12 * rgh - 0.04 * emboss[:, :, None], 0.16, 0.44)
    orm_out = np.concatenate([ao_ch, r_ch, np.full_like(r_ch, 0.84)], axis=2)

    col_img = kit.save_np_img(albedo, kit.BAKED_DIR / "sm_gold_dome_col.jpg", is_data=False)
    orm_img = kit.save_np_img(orm_out, kit.BAKED_DIR / "sm_gold_dome_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / "sm_gold_dome_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material("SM_gold_dome", col_img, orm_img, nor_img, normal_strength=0.95)


def _build_vibrant_purple_blossom_material() -> bpy.types.Material:
    """Chùm hoa tím hoàng gia rực rỡ pha ánh tử đinh hương & lá non cho Cây ô liu cổ thụ (khớp 1:1 concept)."""
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    petals = (
        0.45 * (0.5 + 0.5 * np.sin(xx * 58.0 + np.cos(yy * 46.0) * 1.9))
        + 0.35 * (0.5 + 0.5 * np.cos(yy * 74.0 - np.sin(xx * 52.0) * 1.7))
        + 0.20 * (0.5 + 0.5 * np.sin((xx + yy) * 110.0))
    )
    leaf_flecks = np.clip((np.sin(xx * 26.0 - yy * 31.0) * np.cos(xx * 19.0 + yy * 23.0) - 0.58) * 3.0, 0.0, 1.0)[:, :, None]
    hl = np.clip((petals - 0.52) * 2.4, 0.0, 1.0)[:, :, None]
    deep_violet = np.array([0.24, 0.05, 0.52], dtype=np.float32)[None, None, :]
    royal_purple = np.array([0.52, 0.14, 0.86], dtype=np.float32)[None, None, :]
    lilac_tip = np.array([0.74, 0.36, 0.98], dtype=np.float32)[None, None, :]
    olive_gold = np.array([0.34, 0.38, 0.09], dtype=np.float32)[None, None, :]

    blossom_rgb = deep_violet * (1.0 - petals[:, :, None]) + royal_purple * petals[:, :, None]
    blossom_rgb = blossom_rgb * (1.0 - 0.55 * hl) + lilac_tip * (0.55 * hl)
    albedo = np.clip(blossom_rgb * (1.0 - 0.65 * leaf_flecks) + olive_gold * (0.65 * leaf_flecks), 0.04, 0.98)

    ao = np.clip(0.68 + 0.32 * petals[:, :, None], 0.55, 1.0)
    rgh = np.clip(0.78 - 0.16 * hl, 0.52, 0.88)
    orm = np.concatenate([ao, rgh, np.zeros_like(rgh)], axis=2)
    gx = np.gradient(petals, axis=1) * 2.2
    gy = np.gradient(petals, axis=0) * 2.2
    nz = np.ones_like(petals)
    inv_len = 1.0 / np.maximum(np.sqrt(gx * gx + gy * gy + nz * nz), 1e-5)
    nor = np.dstack([0.5 + 0.5 * (-gx * inv_len), 0.5 + 0.5 * (-gy * inv_len), 0.5 + 0.5 * (nz * inv_len)]).astype(np.float32)

    c_i = kit.save_np_img(albedo, kit.BAKED_DIR / "sm_olive_purple_col.jpg", is_data=False)
    o_i = kit.save_np_img(orm, kit.BAKED_DIR / "sm_olive_purple_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor, kit.BAKED_DIR / "sm_olive_purple_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material("SM_olive_purple_blossom", c_i, o_i, n_i, normal_strength=0.85)


def _build_frothy_waterfall_material() -> bpy.types.Material:
    """Dòng thác ngọc lam tung bọt trắng Aegean (không phát sáng giả)."""
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    edge_foam = np.clip((np.abs(xx - 0.5) * 2.0 - 0.46) / 0.54, 0.0, 1.0) ** 1.2
    streaks = (
        0.52 * (0.5 + 0.5 * np.sin(xx * 42.0 + np.sin(yy * 18.0) * 1.4))
        + 0.48 * (0.5 + 0.5 * np.cos(xx * 78.0 - yy * 26.0))
    )
    crest_foam = np.clip((streaks - 0.52) * 2.3 + 0.45 * edge_foam + 0.25 * (yy > 0.80).astype(np.float32), 0.0, 1.0)[:, :, None]
    turq_core = np.array([0.16, 0.68, 0.92], dtype=np.float32)[None, None, :]
    foam_white = np.array([0.93, 0.98, 1.00], dtype=np.float32)[None, None, :]
    albedo = np.clip(turq_core * (1.0 - crest_foam) + foam_white * crest_foam, 0.08, 0.99)
    rgh_out = 0.14 * (1.0 - crest_foam) + 0.42 * crest_foam
    orm_out = np.concatenate([np.full_like(rgh_out, 0.96), rgh_out, np.zeros_like(rgh_out)], axis=2)
    nor_out = np.dstack([np.full((res, res), 0.5, dtype=np.float32), np.full((res, res), 0.5, dtype=np.float32), np.ones((res, res), dtype=np.float32)])

    c_i = kit.save_np_img(albedo, kit.BAKED_DIR / "sm_waterfall_col.jpg", is_data=False)
    o_i = kit.save_np_img(orm_out, kit.BAKED_DIR / "sm_waterfall_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor_out, kit.BAKED_DIR / "sm_waterfall_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material("SM_waterfall", c_i, o_i, n_i, normal_strength=0.45)


def _build_sacred_fire_material() -> bpy.types.Material:
    """Ngọn lửa vàng hổ phách trên lư đồng 3 chân (emission ấm rõ, không loá)."""
    res = 256
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    rr = np.hypot(xx - 0.5, yy - 0.5) * 2.0
    mask = np.clip((0.46 - rr) / 0.18, 0.0, 1.0)[:, :, None]
    core_w = np.clip((0.26 - rr) / 0.18, 0.0, 1.0)[:, :, None]
    hot_gold = np.array([1.00, 0.94, 0.42], dtype=np.float32)[None, None, :]
    warm_amber = np.array([1.00, 0.56, 0.08], dtype=np.float32)[None, None, :]
    glow = warm_amber * (1.0 - core_w) + hot_gold * core_w
    base = np.array([0.16, 0.08, 0.02], dtype=np.float32)[None, None, :] * (1.0 - mask) + glow * (0.95 * mask)
    emit = glow * (mask ** 1.15)
    orm = np.dstack([np.full((res, res), 0.95, dtype=np.float32), np.full((res, res), 0.25, dtype=np.float32), np.zeros((res, res), dtype=np.float32)])
    nor = np.dstack([np.full((res, res), 0.5, dtype=np.float32), np.full((res, res), 0.5, dtype=np.float32), np.ones((res, res), dtype=np.float32)])

    c_i = kit.save_np_img(base, kit.BAKED_DIR / "sm_fire_col.jpg", is_data=False)
    o_i = kit.save_np_img(orm, kit.BAKED_DIR / "sm_fire_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor, kit.BAKED_DIR / "sm_fire_nor.jpg", is_data=True)
    e_i = kit.save_np_img(emit, kit.BAKED_DIR / "sm_fire_emit.jpg", is_data=False)
    return kit.make_principled_gltf_material("SM_sacred_fire", c_i, o_i, n_i, normal_strength=0.20, emit_img=e_i, emit_strength=1.80)


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "marble": ph(
            "SM_pentelic_marble", "marble_01",
            base_override_linear=(0.88, 0.88, 0.90), contrast=1.08, ao_strength=0.40, rough_scale=0.66, rough_bias=0.10,
        ),
        "marble_trim": ph(
            "SM_marble_greek_trim", "large_sandstone_blocks_01",
            base_override_linear=(0.84, 0.83, 0.80), contrast=1.22, ao_strength=0.50, rough_scale=0.72,
        ),
        "marble_roof": ph(
            "SM_marble_roof_tile", "grey_roof_tiles_02",
            base_override_linear=(0.83, 0.84, 0.86), contrast=1.10, ao_strength=0.38, rough_scale=0.72,
        ),
        "cliff_marble": ph(
            "SM_cliff_marble", "rock_face_03",
            base_override_linear=(0.76, 0.75, 0.73), contrast=1.34, ao_strength=0.58, rough_scale=0.84, normal_strength=1.28,
        ),
        "gold": ph(
            "SM_imperial_gold", "metal_plate_02",
            base_override_linear=(0.88, 0.66, 0.22), metallic=0.82, rough_scale=0.44, rough_bias=0.06, contrast=1.15,
        ),
        "gold_dome": _build_coffered_gold_dome_material(),
        "silver_dome": ph(
            "SM_silver_dome", "metal_plate_02",
            base_override_linear=(0.74, 0.76, 0.81), metallic=0.62, rough_scale=0.46, rough_bias=0.06, contrast=1.12,
        ),
        "cw_silver_stone": ph(
            "SM_cw_silver_pewter", "metal_plate_02",
            base_override_linear=(0.58, 0.61, 0.66), metallic=0.68, rough_scale=0.46, rough_bias=0.08, contrast=1.16,
        ),
        "cw_pewter_roof": ph(
            "SM_cw_pewter_roof", "metal_plate_02",
            base_override_linear=(0.44, 0.47, 0.53), metallic=0.72, rough_scale=0.48, rough_bias=0.08, contrast=1.18,
        ),
        "cw_warm_brass": ph(
            "SM_cw_warm_brass", "metal_plate_02",
            base_override_linear=(0.90, 0.68, 0.24), metallic=0.78, rough_scale=0.42, rough_bias=0.06, contrast=1.15,
        ),
        "glass_dome": ph(
            "SM_glass_dome", "metal_plate_02",
            base_override_linear=(0.26, 0.46, 0.60), metallic=0.22, rough_scale=0.20, rough_bias=0.02,
        ),
        "bronze": ph(
            "SM_antique_bronze", "metal_plate_02",
            base_override_linear=(0.36, 0.25, 0.12), metallic=0.80, rough_scale=0.56, contrast=1.22,
        ),
        "sunstar_mosaic": _build_sunstar_plaza_material(clockwork_mode=False),
        "cw_sunstar_mosaic": _build_sunstar_plaza_material(clockwork_mode=True),
        "sea_water": kit.build_rippled_water_material(
            "SM_aegean_sea",
            deep_rgb=(0.04, 0.48, 0.74),
            shallow_rgb=(0.24, 0.82, 0.95),
            caustic_rgb=(0.90, 0.98, 1.00),
            roughness=0.12,
            emit_strength=0.0,
        ),
        "waterfall": _build_frothy_waterfall_material(),
        "foam": ph(
            "SM_sea_foam", "painted_plaster_wall",
            base_override_linear=(0.92, 0.98, 1.00), contrast=1.05, ao_strength=0.16, rough_bias=0.22,
        ),
        "fire": _build_sacred_fire_material(),
        "olive_bark": ph(
            "SM_olive_bark", "bark_brown_02",
            base_override_linear=(0.68, 0.65, 0.59), contrast=1.30, rough_scale=0.88,
        ),
        "olive_purple": _build_vibrant_purple_blossom_material(),
        "olive_leaf": ph(
            "SM_olive_gold_green", "aerial_grass_rock",
            base_override_linear=(0.35, 0.39, 0.11), contrast=1.24, rough_scale=0.82,
        ),
        "wood_ship": ph(
            "SM_trireme_wood", "brown_planks_03",
            base_override_linear=(0.34, 0.20, 0.09), contrast=1.18, rough_scale=0.76,
        ),
        "sail_linen": ph(
            "SM_trireme_sail", "painted_plaster_wall",
            base_override_linear=(0.88, 0.84, 0.74), contrast=1.08, rough_scale=0.85,
        ),
    }


# ---------------- tiện ích hình học & nạp sculpt TRELLIS (L8) ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    emp = kit.create_part_empty(ctx.scene, name)
    if parent is not None:
        emp.parent = parent
    return emp


def _link(ctx: Ctx, bm: bmesh.types.BMesh, name: str, mat, parent, uv_scale: float = 0.35, smooth: bool = False) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    ctx.scene.collection.objects.link(ob)
    kit.apply_box_uv_and_mat(ob, mat, uv_scale=uv_scale)
    if parent is not None:
        kit.parent_keep_local(ob, parent)
    return ob


def box(
    ctx: Ctx,
    name: str,
    size: tuple[float, float, float],
    loc: tuple[float, float, float],
    mat,
    parent,
    rot_z: float = 0.0,
    bevel: float = 0.04,
    uv_scale: float = 0.32,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.22), segments=2, affect="EDGES")
    if rot_z:
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(rot_z, 3, "Z"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return _link(ctx, bm, name, mat, parent, uv_scale=uv_scale)


def prism(
    ctx: Ctx,
    name: str,
    sides: int,
    r_out: float,
    z0: float,
    z1: float,
    mat,
    parent,
    r_in: float = 0.0,
    loc_xy: tuple[float, float] = (0.0, 0.0),
    rot0: float = 0.0,
    bevel: float = 0.03,
    smooth: bool = False,
) -> bpy.types.Object:
    ob = kit.add_prism_ring(ctx.scene, name, r_out, r_in, z0, z1, sides=sides, bevel=bevel)
    if rot0:
        ob.data.transform(Matrix.Rotation(rot0, 4, "Z"))
        ob.data.update()
    ob.location = (loc_xy[0], loc_xy[1], 0.0)
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    kit.apply_box_uv_and_mat(ob, mat, uv_scale=0.32)
    if parent is not None:
        kit.parent_keep_local(ob, parent)
    return ob


def lathe(
    ctx: Ctx,
    name: str,
    rz_pts: list[tuple[float, float]],
    segs: int,
    loc: tuple[float, float, float],
    mat,
    parent,
    smooth: bool = True,
) -> bpy.types.Object:
    bm = bmesh.new()
    rings = []
    for r, z in rz_pts:
        rr = max(0.005, r)
        rings.append(
            [
                bm.verts.new((rr * math.cos(2.0 * math.pi * k / segs), rr * math.sin(2.0 * math.pi * k / segs), z))
                for k in range(segs)
            ]
        )
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new([rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]])
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return _link(ctx, bm, name, mat, parent, uv_scale=0.45, smooth=smooth)


def find_sculpt_path(stem: str) -> Path | None:
    """Tìm file `.glb` nặn TRELLIS trong `projects/singularity-samos-olympus/parts/`."""
    if not PARTS_DIR.is_dir():
        return None
    exact = PARTS_DIR / f"{stem}.glb"
    if exact.is_file():
        return exact
    matches = sorted(PARTS_DIR.glob(f"*{stem}*.glb"))
    return matches[0] if matches else None


def import_sculpt(
    ctx: Ctx,
    stem: str,
    name: str,
    target_height: float,
    decimate_ratio: float = 0.5,
    max_tris: int = 35_000,
    mat_override=None,
    target_span_xyz: tuple[float, float, float] | None = None,
) -> bpy.types.Object | None:
    """Nạp mesh `.glb` từ TRELLIS, gộp 1 object sạch, chuẩn hoá gốc ở đáy z=0, mặt trước hướng `-Y`."""
    glb = find_sculpt_path(stem)
    if glb is None:
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    imported = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in imported if o.type == "MESH"]
    if not meshes:
        for o in imported:
            bpy.data.objects.remove(o, do_unlink=True)
        return None

    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    ctx.scene.view_layers[0].objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = ctx.scene.view_layers[0].objects.active
    ob.name = name
    ob.parent = None
    # L8: bắt buộc đặt rotation_mode = 'XYZ' trước khi đụng rotation_euler
    ob.rotation_mode = "XYZ"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    for extra in imported:
        if extra != ob and extra.name in bpy.data.objects:
            bpy.data.objects.remove(extra, do_unlink=True)

    ob.data.calc_loop_triangles()
    raw_tris = len(ob.data.loop_triangles)
    eff_ratio = min(decimate_ratio, max_tris / max(raw_tris, 1))
    if eff_ratio < 0.98 and raw_tris > 1200:
        mod = ob.modifiers.new("DecimateCap", "DECIMATE")
        mod.ratio = max(0.03, eff_ratio)
        ctx.scene.view_layers[0].objects.active = ob
        bpy.ops.object.modifier_apply(modifier=mod.name)

    coords = np.empty(len(ob.data.vertices) * 3, dtype=np.float64)
    ob.data.vertices.foreach_get("co", coords)
    coords = coords.reshape((-1, 3))
    mn = coords.min(axis=0)
    mx = coords.max(axis=0)
    cx = 0.5 * float(mn[0] + mx[0])
    cy = 0.5 * float(mn[1] + mx[1])
    z0 = float(mn[2])
    if target_span_xyz is not None:
        sx = target_span_xyz[0] / max(1e-4, float(mx[0] - mn[0]))
        sy = target_span_xyz[1] / max(1e-4, float(mx[1] - mn[1]))
        sz = target_span_xyz[2] / max(1e-4, float(mx[2] - mn[2]))
    else:
        h = max(1e-4, float(mx[2] - mn[2]))
        sx = sy = sz = target_height / h
    coords[:, 0] = (coords[:, 0] - cx) * sx
    coords[:, 1] = (coords[:, 1] - cy) * sy
    coords[:, 2] = (coords[:, 2] - z0) * sz
    ob.data.vertices.foreach_set("co", coords.ravel())
    ob.data.update()

    if mat_override is not None:
        kit.apply_box_uv_and_mat(ob, mat_override, uv_scale=0.35)
    return ob


def _apply_vibrant_olive_materials(ctx: Ctx, ob: bpy.types.Object, clockwork_mode: bool = False) -> None:
    """Phân tách vật liệu theo vùng cao độ & cụm tán cho `SM_olive_tree` để tán hoa tím hoàng gia + lá vàng lục nổi rực rỡ."""
    mesh = ob.data
    mat_trunk = ctx.mats["cw_silver_stone"] if clockwork_mode else ctx.mats["olive_bark"]
    mat_purple = ctx.mats["olive_purple"]
    mat_leaf = ctx.mats["olive_leaf"]

    kit.apply_box_uv_and_mat(ob, mat_purple, uv_scale=0.34)
    mesh.materials.clear()
    mesh.materials.append(mat_trunk)   # 0: thân bạc xoắn
    mesh.materials.append(mat_purple)  # 1: chùm hoa tím rực rỡ
    mesh.materials.append(mat_leaf)    # 2: tán lá ô liu vàng lục

    for poly in mesh.polygons:
        px, py, pz = poly.center.x, poly.center.y, poly.center.z
        r_xy = math.hypot(px, py)
        if pz < 5.35 or (pz < 7.6 and r_xy < 1.95):
            poly.material_index = 0
        else:
            wave = math.sin(px * 1.35 + py * 1.15) + 0.75 * math.cos(pz * 1.65 - px * 0.95)
            poly.material_index = 1 if (pz > 8.6 or wave > -0.42) else 2


def place_oriented_sculpt(
    ctx: Ctx,
    src_mesh: bpy.types.Mesh,
    name: str,
    loc: tuple[float, float, float],
    yaw_z: float,
    parent: bpy.types.Object,
    scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0),
    reuse_obj: bpy.types.Object | None = None,
) -> bpy.types.Object:
    """Đặt bản thể sculpt với `rotation_mode = 'XYZ'` trước `rotation_euler`. `yaw_z = 0` nghĩa là mặt `-Y` nhìn về `-Y`."""
    if reuse_obj is not None and reuse_obj.parent is None:
        ob = reuse_obj
        ob.name = name
    else:
        ob = bpy.data.objects.new(name, src_mesh)
        ctx.scene.collection.objects.link(ob)
    ob.rotation_mode = "XYZ"
    ob.location = loc
    ob.rotation_euler = (0.0, 0.0, yaw_z)
    ob.scale = scale_xyz
    kit.parent_keep_local(ob, parent)
    return ob


def outward_yaw_from_origin(wx: float, wy: float) -> float:
    """Góc xoay Z sao cho mặt trước `-Y` của object quay hướng xuyên tâm ra ngoài khỏi gốc `(0, 0)`."""
    return math.atan2(wx, -wy)


# ---------------- kiến trúc cổ điển Hy Lạp (tỷ lệ mét thật) ----------------

def _build_fluted_column_mesh(ctx: Ctx, mesh_name: str, height: float, r_base: float, mat_col, n_flutes: int = 16) -> bpy.types.Mesh:
    """Tạo `bpy.types.Mesh` cột rãnh Hy Lạp cổ điển tỉ lệ mét thật để dùng chung (instancing) cho hàng chục cột."""
    bm = bmesh.new()
    verts_per_ring = n_flutes * 2
    plinth_h = height * 0.068
    torus_h = height * 0.062
    cap_h = height * 0.115
    shaft_z0 = plinth_h + torus_h
    shaft_z1 = height - cap_h

    for z0, z1, hw in ((0.0, plinth_h, r_base * 1.34), (height - cap_h * 0.44, height, r_base * 1.32)):
        b0 = [bm.verts.new((-hw, -hw, z0)), bm.verts.new((hw, -hw, z0)), bm.verts.new((hw, hw, z0)), bm.verts.new((-hw, hw, z0))]
        b1 = [bm.verts.new((-hw, -hw, z1)), bm.verts.new((hw, -hw, z1)), bm.verts.new((hw, hw, z1)), bm.verts.new((-hw, hw, z1))]
        bm.faces.new(list(reversed(b0)))
        bm.faces.new(b1)
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([b0[k], b0[kn], b1[kn], b1[k]])

    ring_specs = [
        (plinth_h, r_base * 1.24, 0.0),
        (plinth_h + torus_h * 0.55, r_base * 1.28, 0.0),
        (shaft_z0, r_base * 1.04, 0.0),
        (shaft_z0 + (shaft_z1 - shaft_z0) * 0.06, r_base * 1.00, 1.0),
        (shaft_z0 + (shaft_z1 - shaft_z0) * 0.40, r_base * 0.98, 1.0),
        (shaft_z0 + (shaft_z1 - shaft_z0) * 0.75, r_base * 0.91, 1.0),
        (shaft_z1, r_base * 0.85, 0.0),
        (height - cap_h * 0.62, r_base * 0.96, 0.0),
        (height - cap_h * 0.42, r_base * 1.24, 0.0),
    ]
    rings = []
    for rz, rr, fw in ring_specs:
        ring = []
        for iv in range(verts_per_ring):
            ang = 2.0 * math.pi * iv / verts_per_ring
            rad = rr * (1.0 - 0.095 * fw if (iv % 2 == 1) else 1.0)
            ring.append(bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), rz)))
        rings.append(ring)
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    for ir in range(len(rings) - 1):
        for iv in range(verts_per_ring):
            ivn = (iv + 1) % verts_per_ring
            bm.faces.new([rings[ir][iv], rings[ir][ivn], rings[ir + 1][ivn], rings[ir + 1][iv]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = plinth_h < p.center.z < (height - cap_h * 0.45)
    tmp = bpy.data.objects.new(f"{mesh_name}_uv_tmp", mesh)
    ctx.scene.collection.objects.link(tmp)
    kit.apply_box_uv_and_mat(tmp, mat_col, uv_scale=0.35)
    ctx.scene.collection.objects.unlink(tmp)
    bpy.data.objects.remove(tmp)
    return mesh


def _place_column_instance(
    ctx: Ctx,
    col_mesh: bpy.types.Mesh,
    name: str,
    loc: tuple[float, float, float],
    height: float,
    r_base: float,
    parent: bpy.types.Object,
    collar_mat=None,
) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, col_mesh)
    ob.location = loc
    ctx.scene.collection.objects.link(ob)
    kit.parent_keep_local(ob, parent)
    prism(
        ctx,
        f"{name}_gold_collar",
        16,
        r_base * 0.96,
        loc[2] + height * 0.85,
        loc[2] + height * 0.888,
        collar_mat or ctx.mats["gold"],
        parent,
        loc_xy=(loc[0], loc[1]),
        bevel=0.015,
    )
    return ob


def _add_curved_arc_band(
    ctx: Ctx,
    name: str,
    cx: float,
    cy: float,
    r_in: float,
    r_out: float,
    z0: float,
    z1: float,
    a_start: float,
    a_end: float,
    n_arc: int,
    mat,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    bm = bmesh.new()
    angs = [a_start + (a_end - a_start) * (k / n_arc) for k in range(n_arc + 1)]
    ob_v = [bm.verts.new((cx + r_out * math.cos(a), cy + r_out * math.sin(a), z0)) for a in angs]
    ot_v = [bm.verts.new((cx + r_out * math.cos(a), cy + r_out * math.sin(a), z1)) for a in angs]
    ib_v = [bm.verts.new((cx + r_in * math.cos(a), cy + r_in * math.sin(a), z0)) for a in angs]
    it_v = [bm.verts.new((cx + r_in * math.cos(a), cy + r_in * math.sin(a), z1)) for a in angs]
    for k in range(n_arc):
        bm.faces.new([ob_v[k], ob_v[k + 1], ot_v[k + 1], ot_v[k]])
        bm.faces.new([it_v[k], it_v[k + 1], ib_v[k + 1], ib_v[k]])
        bm.faces.new([ot_v[k], ot_v[k + 1], it_v[k + 1], it_v[k]])
        bm.faces.new([ib_v[k], ib_v[k + 1], ob_v[k + 1], ob_v[k]])
    bm.faces.new([ib_v[0], ob_v[0], ot_v[0], it_v[0]])
    bm.faces.new([ob_v[-1], ib_v[-1], it_v[-1], ot_v[-1]])
    return _link(ctx, bm, name, mat, parent, uv_scale=0.30)


def _add_pierced_rotunda_drum(
    ctx: Ctx,
    name_prefix: str,
    cx: float,
    cy: float,
    z0: float,
    r_outer: float,
    r_inner: float,
    height: float,
    n_arches: int,
    mat_wall,
    mat_trim,
    parent: bpy.types.Object,
    with_inner_core: bool = True,
) -> None:
    """Trống tròn vòm cuốn xuyên thủng tỷ lệ mét thật (trụ đá + cuốn vòm tròn + bổ trụ & gờ chỉ đỉnh)."""
    d_theta = 2.0 * math.pi / n_arches
    pier_ang = d_theta * 0.42
    z_spring = z0 + height * 0.56
    z_crown = z0 + height * 0.86
    z_top = z0 + height

    bm = bmesh.new()

    def sector_box(a0: float, a1: float, zb0: float, zb1: float, n_sub: int = 2):
        angs = [a0 + (a1 - a0) * (k / n_sub) for k in range(n_sub + 1)]
        ob_v = [bm.verts.new((cx + r_outer * math.cos(a), cy + r_outer * math.sin(a), zb0)) for a in angs]
        ot_v = [bm.verts.new((cx + r_outer * math.cos(a), cy + r_outer * math.sin(a), zb1)) for a in angs]
        ib_v = [bm.verts.new((cx + r_inner * math.cos(a), cy + r_inner * math.sin(a), zb0)) for a in angs]
        it_v = [bm.verts.new((cx + r_inner * math.cos(a), cy + r_inner * math.sin(a), zb1)) for a in angs]
        for k in range(n_sub):
            bm.faces.new([ob_v[k], ob_v[k + 1], ot_v[k + 1], ot_v[k]])
            bm.faces.new([it_v[k], it_v[k + 1], ib_v[k + 1], ib_v[k]])
            bm.faces.new([ot_v[k], ot_v[k + 1], it_v[k + 1], it_v[k]])
            bm.faces.new([ib_v[k], ib_v[k + 1], ob_v[k + 1], ob_v[k]])
        bm.faces.new([ib_v[0], ob_v[0], ot_v[0], it_v[0]])
        bm.faces.new([ob_v[-1], ib_v[-1], it_v[-1], ot_v[-1]])

    for ia in range(n_arches):
        a_base = ia * d_theta
        sector_box(a_base, a_base + pier_ang, z0, z_top, n_sub=2)
        o_a0 = a_base + pier_ang
        o_a1 = a_base + d_theta
        n_seg = 6
        angs = [o_a0 + (o_a1 - o_a0) * (k / n_seg) for k in range(n_seg + 1)]
        z_int = [z_spring + (z_crown - z_spring) * math.sqrt(max(0.0, 1.0 - ((2.0 * k / n_seg) - 1.0) ** 2)) for k in range(n_seg + 1)]
        ob_v = [bm.verts.new((cx + r_outer * math.cos(a), cy + r_outer * math.sin(a), zi)) for a, zi in zip(angs, z_int)]
        ot_v = [bm.verts.new((cx + r_outer * math.cos(a), cy + r_outer * math.sin(a), z_top)) for a in angs]
        ib_v = [bm.verts.new((cx + r_inner * math.cos(a), cy + r_inner * math.sin(a), zi)) for a, zi in zip(angs, z_int)]
        it_v = [bm.verts.new((cx + r_inner * math.cos(a), cy + r_inner * math.sin(a), z_top)) for a in angs]
        for k in range(n_seg):
            bm.faces.new([ob_v[k], ob_v[k + 1], ot_v[k + 1], ot_v[k]])
            bm.faces.new([it_v[k], it_v[k + 1], ib_v[k + 1], ib_v[k]])
            bm.faces.new([ot_v[k], ot_v[k + 1], it_v[k + 1], it_v[k]])
            bm.faces.new([ib_v[k], ib_v[k + 1], ob_v[k + 1], ob_v[k]])
        sector_box(o_a0, o_a1, z0, z0 + height * 0.14, n_sub=2)

    _link(ctx, bm, f"{name_prefix}_arcade", mat_wall, parent, uv_scale=0.28)
    for ia in range(n_arches):
        ma = ia * d_theta + 0.5 * pier_ang
        prism(
            ctx,
            f"{name_prefix}_pilaster_{ia}",
            10,
            r_outer * 0.055,
            z0,
            z_top,
            mat_wall,
            parent,
            loc_xy=(cx + (r_outer + r_outer * 0.02) * math.cos(ma), cy + (r_outer + r_outer * 0.02) * math.sin(ma)),
            bevel=0.02,
        )
    prism(ctx, f"{name_prefix}_cornice", max(24, n_arches * 2), r_outer * 1.07, z_top - 0.18, z_top + 0.28, mat_trim, parent, r_in=r_inner * 0.96, loc_xy=(cx, cy), bevel=0.04)
    if with_inner_core:
        prism(ctx, f"{name_prefix}_core", 24, r_inner * 0.82, z0, z_top - 0.10, ctx.mats["bronze"], parent, r_in=r_inner * 0.68, loc_xy=(cx, cy), bevel=0.03)


def _add_ribbed_dome(
    ctx: Ctx,
    name: str,
    cx: float,
    cy: float,
    z0: float,
    radius: float,
    height_scale: float,
    n_ribs: int,
    mat_dome,
    mat_rib,
    parent: bpy.types.Object,
    lattice_glass: bool = False,
) -> None:
    """Vòm bán cầu có sườn nổi + lồng đèn đỉnh tỷ lệ mét thật (hỗ trợ cả vỏ đặc lẫn vòm lưới vàng kính cơ khí)."""
    bm = bmesh.new()
    segs_per_bay = 3
    n_az = n_ribs * segs_per_bay
    n_el = 12
    rings = []
    for ie in range(n_el):
        phi = (ie / n_el) * (math.pi * 0.485)
        r_ring = radius * math.cos(phi)
        z_ring = z0 + radius * height_scale * math.sin(phi)
        ring = []
        for ia in range(n_az):
            ang = 2.0 * math.pi * ia / n_az
            in_bay = ia % segs_per_bay
            inset = -0.035 * radius if (lattice_glass and in_bay != 0) else (-0.018 * radius * math.sin(phi * 2.0) if in_bay != 0 else 0.016 * radius)
            rr = max(0.05, r_ring + inset)
            ring.append(bm.verts.new((cx + rr * math.cos(ang), cy + rr * math.sin(ang), z_ring)))
        rings.append(ring)
    apex_z = z0 + radius * height_scale
    v_top = bm.verts.new((cx, cy, apex_z))
    v_bot = bm.verts.new((cx, cy, z0))
    for ia in range(n_az):
        ian = (ia + 1) % n_az
        bm.faces.new([v_bot, rings[0][ian], rings[0][ia]])
        bm.faces.new([rings[-1][ia], rings[-1][ian], v_top])
    for ie in range(n_el - 1):
        for ia in range(n_az):
            ian = (ia + 1) % n_az
            bm.faces.new([rings[ie][ia], rings[ie][ian], rings[ie + 1][ian], rings[ie + 1][ia]])
    _link(ctx, bm, name, ctx.mats["glass_dome"] if lattice_glass else mat_dome, parent, uv_scale=0.35, smooth=True)

    prism(ctx, f"{name}_base_ring", max(24, n_ribs * 2), radius * 1.06, z0 - 0.22, z0 + 0.26, mat_rib, parent, r_in=radius * 0.92, loc_xy=(cx, cy), bevel=0.04)
    for ir in range(n_ribs):
        ang = 2.0 * math.pi * ir / n_ribs
        pts = [
            (
                cx + (radius * 1.028 * math.cos((k / 8.0) * math.pi * 0.47)) * math.cos(ang),
                cy + (radius * 1.028 * math.cos((k / 8.0) * math.pi * 0.47)) * math.sin(ang),
                z0 + (radius * height_scale * 1.02 * math.sin((k / 8.0) * math.pi * 0.47)),
            )
            for k in range(9)
        ]
        kit.add_curved_vein_polyline(ctx.scene, f"{name}_rib_{ir}", pts, radius * 0.034, radius * 0.024, mat_rib, parent, sides=6, uv_scale=0.45)

    if lattice_glass:
        for il, frac in enumerate((0.26, 0.52, 0.76)):
            phi = frac * math.pi * 0.47
            rl = radius * 1.025 * math.cos(phi)
            zl = z0 + radius * height_scale * 1.01 * math.sin(phi)
            prism(ctx, f"{name}_lat_ring_{il}", 28, rl + 0.11, zl - 0.09, zl + 0.09, mat_rib, parent, r_in=max(0.1, rl - 0.08), loc_xy=(cx, cy), bevel=0.02)

    lr = radius * 0.22
    lz0 = apex_z - 0.12
    lh = radius * 0.34
    prism(ctx, f"{name}_lantern_base", 16, lr * 1.18, lz0, lz0 + lh * 0.24, mat_rib, parent, loc_xy=(cx, cy), bevel=0.03)
    for k in range(8):
        ak = 2.0 * math.pi * k / 8.0
        prism(ctx, f"{name}_lantern_col_{k}", 8, lr * 0.16, lz0 + lh * 0.22, lz0 + lh * 0.86, mat_rib, parent, loc_xy=(cx + lr * 0.85 * math.cos(ak), cy + lr * 0.85 * math.sin(ak)), bevel=0.015)
    lathe(
        ctx,
        f"{name}_finial",
        [
            (lr * 1.12, 0.0),
            (lr * 0.90, lr * 0.36),
            (lr * 0.32, lr * 0.68),
            (lr * 0.22, lr * 0.96),
            (lr * 0.05, lr * 1.58),
        ],
        16,
        (cx, cy, lz0 + lh * 0.84),
        mat_rib,
        parent,
    )


def _build_brazier(ctx: Ctx, name: str, loc: tuple[float, float, float], parent: bpy.types.Object, scale: float = 1.0, clockwork_mode: bool = False) -> bpy.types.Object:
    """Lư lửa đồng 3 chân cổ điển Hy Lạp có bệ + chảo đồng + ngọn lửa vàng ấm."""
    grp = group(ctx, name, parent)
    x, y, z = loc
    mat_ped = ctx.mats["cw_silver_stone"] if clockwork_mode else ctx.mats["marble_trim"]
    mat_bowl = ctx.mats["cw_warm_brass"] if clockwork_mode else ctx.mats["gold"]
    prism(ctx, f"{name}_ped", 8, 0.60 * scale, z, z + 0.58 * scale, mat_ped, grp, loc_xy=(x, y), bevel=0.03)
    for k in range(3):
        ang = 2.0 * math.pi * k / 3.0 + 0.3
        pts = [
            (x + 0.46 * scale * math.cos(ang), y + 0.46 * scale * math.sin(ang), z + 0.54 * scale),
            (x + 0.34 * scale * math.cos(ang), y + 0.34 * scale * math.sin(ang), z + 1.08 * scale),
            (x + 0.44 * scale * math.cos(ang), y + 0.44 * scale * math.sin(ang), z + 1.52 * scale),
        ]
        kit.add_curved_vein_polyline(ctx.scene, f"{name}_leg_{k}", pts, 0.07 * scale, 0.055 * scale, ctx.mats["bronze"], grp, sides=6, uv_scale=0.5)
    lathe(
        ctx,
        f"{name}_bowl",
        [(0.18 * scale, 0.0), (0.58 * scale, 0.22 * scale), (0.72 * scale, 0.44 * scale), (0.64 * scale, 0.54 * scale)],
        16,
        (x, y, z + 1.36 * scale),
        mat_bowl,
        grp,
    )
    lathe(
        ctx,
        f"{name}_flame",
        [(0.40 * scale, 0.0), (0.46 * scale, 0.28 * scale), (0.28 * scale, 0.68 * scale), (0.06 * scale, 1.04 * scale)],
        12,
        (x, y, z + 1.76 * scale),
        ctx.mats["fire"],
        grp,
    )
    return grp


def _build_proxy_golden_statue_mesh(ctx: Ctx, height: float = 4.6) -> bpy.types.Mesh:
    """Proxy sạch trên CPU cho `e5_golden_statue` (tượng thần Hy Lạp cổ vô danh cầm đinh ba, hướng mặt `-Y`)."""
    bm = bmesh.new()
    s = height / 4.6

    def add_part(sz, lc, rz=0.0):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=sz, verts=b2.verts)
        bmesh.ops.bevel(b2, geom=b2.edges[:], offset=min(sz) * 0.18, segments=2, affect="EDGES")
        if rz:
            bmesh.ops.rotate(b2, matrix=Matrix.Rotation(rz, 3, "Z"), verts=b2.verts)
        bmesh.ops.translate(b2, vec=lc, verts=b2.verts)
        vmap = [bm.verts.new(v.co) for v in b2.verts]
        for f in b2.faces:
            bm.faces.new([vmap[v.index] for v in f.verts])
        b2.free()

    add_part((1.35 * s, 1.15 * s, 0.34 * s), (0.0, 0.0, 0.17 * s))
    add_part((0.92 * s, 0.68 * s, 2.35 * s), (0.0, 0.0, 1.50 * s))
    add_part((1.12 * s, 0.62 * s, 0.95 * s), (0.0, -0.03 * s, 2.95 * s))
    add_part((0.52 * s, 0.54 * s, 0.62 * s), (0.0, -0.04 * s, 3.72 * s))
    add_part((0.68 * s, 0.24 * s, 0.56 * s), (0.0, -0.34 * s, 3.02 * s))
    add_part((0.10 * s, 0.10 * s, 4.35 * s), (-0.68 * s, -0.14 * s, 2.32 * s))
    add_part((0.56 * s, 0.10 * s, 0.12 * s), (-0.68 * s, -0.14 * s, 4.18 * s))
    for dx_t in (-0.24 * s, 0.0, 0.24 * s):
        add_part((0.08 * s, 0.08 * s, 0.52 * s), (-0.68 * s + dx_t, -0.14 * s, 4.44 * s))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SM_proxy_golden_statue_mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    tmp = bpy.data.objects.new("SM_proxy_statue_tmp", mesh)
    ctx.scene.collection.objects.link(tmp)
    kit.apply_box_uv_and_mat(tmp, ctx.mats["gold"], uv_scale=0.45)
    ctx.scene.collection.objects.unlink(tmp)
    bpy.data.objects.remove(tmp)
    return mesh


def _build_proxy_olive_tree_mesh(ctx: Ctx) -> bpy.types.Mesh:
    """Proxy sạch trên CPU cho `e5_olive_tree` (cây ô liu cổ thụ thân xoắn bạc + tán hoa tím & vàng lục)."""
    bm = bmesh.new()

    def add_sphere(rad: tuple[float, float, float], center: tuple[float, float, float]):
        b2 = bmesh.new()
        bmesh.ops.create_icosphere(b2, subdivisions=2, radius=1.0)
        bmesh.ops.scale(b2, vec=rad, verts=b2.verts)
        bmesh.ops.translate(b2, vec=center, verts=b2.verts)
        vmap = [bm.verts.new(v.co) for v in b2.verts]
        for f in b2.faces:
            bm.faces.new([vmap[v.index] for v in f.verts])
        b2.free()

    for br_ang, tilt in ((0.0, 0.28), (2.1, 0.34), (4.2, 0.30)):
        for k in range(8):
            t = k / 7.0
            zz = t * 7.2
            rr = 1.25 * (1.0 - 0.58 * t)
            swirl = br_ang + t * 1.8
            cx = (0.4 + t * 2.6 * tilt * 3.0) * math.cos(swirl)
            cy = (0.4 + t * 2.6 * tilt * 3.0) * math.sin(swirl)
            add_sphere((rr, rr, 0.95), (cx, cy, zz + 0.6))

    canopy_blobs = [
        ((3.4, 3.0, 2.1), (0.0, -0.6, 10.6)),
        ((3.0, 2.6, 1.9), (-3.6, -1.2, 9.2)),
        ((3.0, 2.6, 1.9), (3.6, -1.0, 9.4)),
        ((2.7, 2.4, 1.8), (-2.2, 2.6, 9.8)),
        ((2.7, 2.4, 1.8), (2.4, 2.4, 9.6)),
        ((2.4, 2.2, 1.6), (-5.2, 0.4, 8.2)),
        ((2.4, 2.2, 1.6), (5.2, 0.2, 8.4)),
        ((2.5, 2.3, 1.7), (0.0, -3.4, 8.8)),
        ((2.3, 2.1, 1.5), (-3.0, -3.2, 8.0)),
        ((2.3, 2.1, 1.5), (3.1, -3.0, 8.2)),
        ((2.4, 2.2, 1.6), (0.0, 3.4, 9.2)),
    ]
    for rad, ctr in canopy_blobs:
        add_sphere(rad, ctr)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SM_proxy_olive_tree_mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    tmp = bpy.data.objects.new("SM_proxy_olive_tmp", mesh)
    ctx.scene.collection.objects.link(tmp)
    kit.apply_box_uv_and_mat(tmp, ctx.mats["olive_purple"], uv_scale=0.28)
    ctx.scene.collection.objects.unlink(tmp)
    bpy.data.objects.remove(tmp)
    return mesh


def _build_proxy_trireme_mesh(ctx: Ctx, include_oars: bool = True) -> bpy.types.Mesh:
    """Proxy sạch trên CPU cho `e5_trireme_ship` (dài 14 m theo trục X, mạn chèo hướng `-Y`, thuyền trống 100%)."""
    bm = bmesh.new()

    def add_box(sz, lc, rx=0.0, ry=0.0, rz=0.0):
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=sz, verts=b2.verts)
        bmesh.ops.bevel(b2, geom=b2.edges[:], offset=min(sz) * 0.16, segments=2, affect="EDGES")
        if rx or ry or rz:
            b2.transform(Euler((rx, ry, rz), "XYZ").to_matrix().to_4x4())
        bmesh.ops.translate(b2, vec=lc, verts=b2.verts)
        vmap = [bm.verts.new(v.co) for v in b2.verts]
        for f in b2.faces:
            bm.faces.new([vmap[v.index] for v in f.verts])
        b2.free()

    n_x = 14
    hull_rings = []
    for ix in range(n_x + 1):
        u = ix / n_x * 2.0 - 1.0
        xx = u * 6.4
        beam = max(0.18, 1.55 * (1.0 - (abs(u) ** 1.85)))
        keel_z = 0.35 * (u * u)
        deck_z = 1.35 + 0.55 * (u * u)
        ring = [
            bm.verts.new((xx, 0.0, keel_z)),
            bm.verts.new((xx, -beam * 0.78, keel_z + 0.38)),
            bm.verts.new((xx, -beam, deck_z)),
            bm.verts.new((xx, beam, deck_z)),
            bm.verts.new((xx, beam * 0.78, keel_z + 0.38)),
        ]
        hull_rings.append(ring)
    for ix in range(n_x):
        r0, r1 = hull_rings[ix], hull_rings[ix + 1]
        for k in range(len(r0)):
            kn = (k + 1) % len(r0)
            bm.faces.new([r0[k], r1[k], r1[kn], r0[kn]])
    bm.faces.new(list(reversed(hull_rings[0])))
    bm.faces.new(hull_rings[-1])

    add_box((1.35, 0.42, 0.46), (-6.85, 0.0, 0.62))
    add_box((0.55, 0.36, 2.25), (-6.35, 0.0, 2.10), ry=0.22)
    add_box((0.62, 0.38, 2.85), (6.35, 0.0, 2.45), ry=-0.28)
    add_box((0.26, 0.26, 6.80), (-0.20, 0.0, 4.40))
    add_box((5.60, 0.16, 0.22), (-0.20, -0.18, 6.95))
    add_box((5.20, 0.24, 3.60), (-0.20, -0.45, 5.05))

    if include_oars:
        for k in range(9):
            ox = -3.8 + k * 0.95
            add_box((0.11, 2.85, 0.09), (ox, -2.05, 0.86), rx=0.36)
            add_box((0.11, 2.85, 0.09), (ox, 2.05, 0.86), rx=-0.36)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SM_proxy_trireme_mesh" if include_oars else "SM_proxy_trireme_no_oars_mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    tmp = bpy.data.objects.new("SM_proxy_ship_tmp", mesh)
    ctx.scene.collection.objects.link(tmp)
    kit.apply_box_uv_and_mat(tmp, ctx.mats["wood_ship"], uv_scale=0.35)
    ctx.scene.collection.objects.unlink(tmp)
    bpy.data.objects.remove(tmp)
    return mesh


def _build_proxy_pediment_relief_mesh(ctx: Ctx) -> bpy.types.Mesh:
    """Proxy sạch trên CPU cho `e5_pediment_relief` (phù điêu tam giác mạ vàng rộng 16,4 m × cao 3,2 m, hướng `-Y`)."""
    bm = bmesh.new()
    w2 = 8.1
    h = 3.15
    yb, yf = 0.25, -0.05
    v = [
        bm.verts.new((-w2, yb, 0.0)),
        bm.verts.new((w2, yb, 0.0)),
        bm.verts.new((0.0, yb, h)),
        bm.verts.new((-w2, yf, 0.0)),
        bm.verts.new((w2, yf, 0.0)),
        bm.verts.new((0.0, yf, h)),
    ]
    bm.faces.new([v[0], v[1], v[2]])
    bm.faces.new([v[5], v[4], v[3]])
    bm.faces.new([v[0], v[3], v[4], v[1]])
    bm.faces.new([v[1], v[4], v[5], v[2]])
    bm.faces.new([v[2], v[5], v[3], v[0]])

    for kx in (-5.6, -4.1, -2.7, -1.3, 0.0, 1.3, 2.7, 4.1, 5.6):
        max_h = max(0.48, h * (1.0 - abs(kx) / (w2 * 0.92)) - 0.22)
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(0.76, 0.38, max_h), verts=b2.verts)
        bmesh.ops.bevel(b2, geom=b2.edges[:], offset=0.06, segments=2, affect="EDGES")
        b2.transform(Matrix.Translation((kx, -0.18, 0.5 * max_h + 0.08)))
        vmap = [bm.verts.new(vt.co) for vt in b2.verts]
        for f in b2.faces:
            bm.faces.new([vmap[vt.index] for vt in f.verts])
        b2.free()

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SM_proxy_pediment_relief_mesh")
    bm.to_mesh(mesh)
    bm.free()
    tmp = bpy.data.objects.new("SM_proxy_ped_tmp", mesh)
    ctx.scene.collection.objects.link(tmp)
    kit.apply_box_uv_and_mat(tmp, ctx.mats["gold"], uv_scale=0.35)
    ctx.scene.collection.objects.unlink(tmp)
    bpy.data.objects.remove(tmp)
    return mesh


# ---------------- 1. BỆ NƯỚC LỤC GIÁC Ø 60 M (chỉ Bản Thật; Bản Cơ Khí bỏ) ----------------

def build_hex_sea_base(ctx: Ctx, parent=None) -> bpy.types.Object:
    grp = group(ctx, "SM_hex_sea_base_grp", parent)
    prism(ctx, "SM_hex_floor_slab", 6, HEX_R_OUTER, Z_BASE_BOT, 0.45, ctx.mats["marble_trim"], grp, rot0=HEX_ROT0, bevel=0.06)
    prism(ctx, "SM_hex_marble_rim", 6, HEX_R_OUTER, 0.40, Z_RIM_TOP, ctx.mats["marble"], grp, r_in=HEX_R_INNER, rot0=HEX_ROT0, bevel=0.05)
    prism(ctx, "SM_hex_greek_key_gold", 6, HEX_R_OUTER + 0.12, Z_RIM_TOP - 0.34, Z_RIM_TOP - 0.08, ctx.mats["gold"], grp, r_in=HEX_R_INNER - 0.06, rot0=HEX_ROT0, bevel=0.02)
    prism(ctx, "SM_aegean_sea_water", 6, HEX_R_INNER + 0.05, 0.42, Z_SEA_TOP, ctx.mats["sea_water"], grp, rot0=HEX_ROT0, bevel=0.02)
    return grp


# ---------------- 2. VÁCH ĐÁ CẨM THẠCH TRẮNG CAO 40 M (chỉ Bản Thật; Bản Cơ Khí bỏ) ----------------

def _cliff_radius(th: float) -> float:
    return (
        22.8
        - 2.4 * math.exp(-(((math.atan2(math.sin(th - CAM_AZ), math.cos(th - CAM_AZ))) / 0.85) ** 2))
        + 3.1 * math.exp(-(((math.atan2(math.sin(th - 0.35), math.cos(th - 0.35))) / 0.72) ** 2))
        + 2.4 * math.exp(-(((math.atan2(math.sin(th - 2.85), math.cos(th - 2.85))) / 0.55) ** 2))
        + 1.3 * (1.0 - 2.0 * abs(math.sin(th * 4.0 + 0.4)))
        + 0.7 * math.sin(th * 7.0 - 0.8)
    )


def _cliff_top_z(x: float, y: float, rr: float, r_rim: float) -> float:
    edge_t = max(0.0, min(1.0, (r_rim - rr) / 4.0)) ** 0.50

    # 1) Đỉnh Đại điện (2.6, 9.8) -> z = 39.0
    dx_t = max(0.0, abs(x - TEMPLE_CX) - 8.8) / 6.2
    dy_t = max(0.0, abs(y - TEMPLE_CY) - 10.4) / 6.4
    w_tem = math.exp(-((dx_t * dx_t + dy_t * dy_t) * 1.15))

    # Mũi đá đặc đỡ Sảnh Thang Lớn Giữa (2.6, -4.2) -> z = 34.8 (không treo lơ lửng!)
    dx_sp = max(0.0, abs(x - TEMPLE_CX) - 4.8) / 3.8
    dy_sp = max(0.0, abs(y - (-3.4)) - 2.6) / 3.4
    w_spur = math.exp(-((dx_sp * dx_sp + dy_sp * dy_sp) * 1.25))

    # 2) Bệ Cây ô liu phải (16.8, 5.5) -> z = 33.4
    d_ol = math.hypot(x - OLIVE_CX, y - OLIVE_CY)
    w_ol = math.exp(-((max(0.0, d_ol - 3.4) / 4.0) ** 1.8))

    # 3) Rotunda trái (-17.0, -2.4) -> z = 23.0
    d_rot = math.hypot(x - ROT_CX, y - ROT_CY)
    w_rot = math.exp(-((max(0.0, d_rot - 4.8) / 4.0) ** 1.8))

    # 4) Exedra + Đài phun (-6.8, -12.0) -> z = 18.0
    d_ex = math.hypot(x - EXEDRA_CX, y - EXEDRA_CY)
    d_fn = math.hypot(x - FOUNT_CX, y - FOUNT_CY)
    w_ex = max(
        math.exp(-((max(0.0, d_ex - (EXEDRA_R + 0.4)) / 3.6) ** 1.8)),
        math.exp(-((max(0.0, d_fn - (FOUNT_R + 0.3)) / 2.4) ** 1.8)),
    )

    # Sống đá đỡ Thang phải dài (7.0, -10.0) -> (12.2, 3.8)
    vx, vy = 12.2 - 7.0, 3.8 - (-10.0)
    vl2 = vx * vx + vy * vy
    ts = max(0.0, min(1.0, ((x - 7.0) * vx + (y + 10.0) * vy) / vl2))
    d_st = math.hypot(x - (7.0 + ts * vx), y - (-10.0 + ts * vy))
    w_st = math.exp(-((d_st / 3.5) ** 2.0))
    z_st = 18.0 + ts * (35.8 - 18.0)

    # Sống đá đỡ Thang phụ trái (-13.4, 0.2) -> (-6.4, 5.8)
    vlx, vly = -6.4 - (-13.4), 5.8 - 0.2
    vll2 = vlx * vlx + vly * vly
    tl = max(0.0, min(1.0, ((x + 13.4) * vlx + (y - 0.2) * vly) / vll2))
    d_lst = math.hypot(x - (-13.4 + tl * vlx), y - (0.2 + tl * vly))
    w_lst = math.exp(-((d_lst / 3.0) ** 2.0))
    z_lst = 23.6 + tl * (38.5 - 23.6)

    crag = 2.4 * (1.0 - abs(math.sin(x * 0.25 + y * 0.20 + 0.4))) + 1.4 * (1.0 - abs(math.cos(x * 0.40 - y * 0.32)))
    flat_suppress = max(
        1.0 if d_ex < (EXEDRA_R + 0.8) else 0.0,
        1.0 if d_rot < 5.0 else 0.0,
        1.0 if (abs(x - TEMPLE_CX) < 9.2 and abs(y - TEMPLE_CY) < 11.2) else 0.0,
    )
    crag *= 1.0 - 0.94 * flat_suppress

    z_val = max(
        3.5 + 35.6 * w_tem + crag,
        34.8 * w_spur + 0.4 * crag,
        33.4 * w_ol + 0.5 * crag,
        23.0 * w_rot,
        z_st * w_st,
        z_lst * w_lst,
        18.0 * w_ex,
    )

    # KHOÁ CỨNG CMP #78: Toàn bộ lòng Exedra & vành 26 cột (d_ex <= EXEDRA_R + 0.65) cấm tuyệt đối nhô đá quá 17,70 m!
    if d_ex <= EXEDRA_R + 0.65:
        z_val = min(z_val, EXEDRA_Z - 0.30)
    elif d_ex < EXEDRA_R + 1.85:
        blend = (d_ex - (EXEDRA_R + 0.65)) / 1.20
        z_val = min(z_val, (EXEDRA_Z - 0.30) * (1.0 - blend) + z_val * blend)

    if d_fn <= FOUNT_R + 0.65:
        z_val = min(z_val, EXEDRA_Z - 0.30)

    return 1.6 + (z_val - 1.6) * edge_t


def build_marble_cliff(ctx: Ctx, parent=None) -> bpy.types.Object:
    """Khối núi vách đá cẩm thạch trắng đa diện cao 40 m (thuần CPU bmesh, 0 VRAM, khoét sạch lòng Exedra)."""
    grp = group(ctx, "SM_marble_cliff_grp", parent)
    bm = bmesh.new()
    n_ang = 128
    radii_frac = [0.12, 0.24, 0.36, 0.48, 0.60, 0.72, 0.83, 0.92, 0.97, 1.00]
    n_z = 20
    thetas = [2.0 * math.pi * i / n_ang for i in range(n_ang)]
    rim_r = [_cliff_radius(th) for th in thetas]

    vc = bm.verts.new((0.0, 0.0, _cliff_top_z(0.0, 0.0, 0.0, 22.8)))
    top_rows = [[vc] * n_ang]
    for rf in radii_frac:
        row = []
        for ia, th in enumerate(thetas):
            rr = rim_r[ia] * rf
            xx, yy = rr * math.cos(th), rr * math.sin(th)
            row.append(bm.verts.new((xx, yy, _cliff_top_z(xx, yy, rr, rim_r[ia]))))
        top_rows.append(row)

    for ir in range(len(top_rows) - 1):
        for ia in range(n_ang):
            ian = (ia + 1) % n_ang
            if ir == 0:
                bm.faces.new([top_rows[0][0], top_rows[1][ia], top_rows[1][ian]])
            else:
                bm.faces.new([top_rows[ir][ia], top_rows[ir + 1][ia], top_rows[ir + 1][ian], top_rows[ir][ian]])

    cliff_rows = [top_rows[-1]]
    for iz in range(1, n_z):
        sf = iz / (n_z - 1)
        row = []
        for ia, th in enumerate(thetas):
            z_top = top_rows[-1][ia].co.z
            zz = z_top * (1.0 - sf) + 1.4 * sf
            facet = 1.15 * (1.0 - 2.0 * abs(math.sin(th * 6.0 - sf * 1.7))) * math.sin(sf * math.pi) + 0.9 * sf
            rr = rim_r[ia] + facet
            row.append(bm.verts.new((rr * math.cos(th), rr * math.sin(th), zz)))
        cliff_rows.append(row)

    for iz in range(n_z - 1):
        for ia in range(n_ang):
            ian = (ia + 1) % n_ang
            bm.faces.new([cliff_rows[iz][ia], cliff_rows[iz][ian], cliff_rows[iz + 1][ian], cliff_rows[iz + 1][ia]])

    v_bot = bm.verts.new((0.0, 0.0, 1.4))
    for ia in range(n_ang):
        ian = (ia + 1) % n_ang
        bm.faces.new([v_bot, cliff_rows[-1][ian], cliff_rows[-1][ia]])

    cliff_ob = _link(ctx, bm, "SM_pentelic_cliff_massif", ctx.mats["cliff_marble"], grp, uv_scale=0.08, smooth=False)
    for p in cliff_ob.data.polygons:
        p.use_smooth = abs(p.normal.z) > 0.78

    # Các trụ vách đá cẩm thạch sắc cạnh đỡ thẳng dưới Sảnh Thang Lớn Giữa, chân Exedra & bệ Ô liu (0 trụ lọt vào Exedra!)
    buttress_specs = [
        ((-13.4, -18.2, 1.5), (5.2, 4.6, 16.0), 0.35),
        ((-2.4, -19.2, 1.5), (5.0, 4.4, 15.8), -0.25),
        ((6.8, -14.2, 1.5), (5.6, 5.0, 16.6), 0.48),
        ((16.5, -4.2, 1.5), (6.4, 5.8, 26.5), -0.40),
        ((18.0, 5.8, 1.5), (6.8, 6.4, 32.0), 0.22),
        ((-18.5, -8.2, 1.5), (6.0, 5.4, 21.2), -0.32),
        # Mỏm đá cẩm thạch đỡ cứng dưới chân Thang lớn giữa (nằm hoàn toàn ngoài d_ex > 10.6 m)
        ((3.4, -4.0, 18.0), (8.2, 5.2, 16.6), -0.10),
        ((-6.8, 1.6, 18.0), (6.8, 4.8, 19.5), 0.14),
        ((9.8, -3.2, 18.0), (5.6, 6.4, 15.5), -0.22),
    ]
    for idx, (loc_b, sz_b, rz_b) in enumerate(buttress_specs):
        box(ctx, f"SM_cliff_buttress_{idx}", sz_b, (loc_b[0], loc_b[1], loc_b[2] + 0.5 * sz_b[2]), ctx.mats["cliff_marble"], grp, rot_z=rz_b, bevel=0.38, uv_scale=0.12)
    return grp


# ---------------- 3. EXEDRA VÒNG CỘT CHỮ U 26 CỘT DORIC, KHẢM MẶT TRỜI 16 TIA & ĐÀI PHUN ----------------

def build_exedra_and_fountain(ctx: Ctx, parent=None, clockwork_mode: bool = False) -> bpy.types.Object:
    """Dựng trọn khối Exedra + Sàn khảm Mặt Trời 16 tia + 26 cột Doric + dầm vòng Stoa dày + Đài phun & Tượng vàng #4."""
    grp = group(ctx, "SM_exedra_grp", parent)
    mat_stone = ctx.mats["cw_silver_stone"] if clockwork_mode else ctx.mats["marble"]
    mat_trim = ctx.mats["cw_silver_stone"] if clockwork_mode else ctx.mats["marble_trim"]
    mat_gold = ctx.mats["cw_warm_brass"] if clockwork_mode else ctx.mats["gold"]
    mat_roof = ctx.mats["cw_pewter_roof"] if clockwork_mode else ctx.mats["marble_roof"]
    mat_mosaic = ctx.mats["cw_sunstar_mosaic"] if clockwork_mode else ctx.mats["sunstar_mosaic"]

    # Thềm tròn + đai vàng viền ngoài
    prism(ctx, "SM_exedra_deck", 56, EXEDRA_R + 0.48, EXEDRA_Z - 1.35, EXEDRA_Z, mat_stone, grp, loc_xy=(EXEDRA_CX, EXEDRA_CY), bevel=0.08)
    prism(ctx, "SM_exedra_gold_band", 56, EXEDRA_R + 0.56, EXEDRA_Z - 0.46, EXEDRA_Z - 0.16, mat_gold, grp, r_in=EXEDRA_R - 0.2, loc_xy=(EXEDRA_CX, EXEDRA_CY), bevel=0.02)
    prism(ctx, "SM_exedra_stylobate_ring", 56, EXEDRA_R + 0.22, EXEDRA_Z, EXEDRA_Z + 0.34, mat_trim, grp, r_in=EXEDRA_R - 2.15, loc_xy=(EXEDRA_CX, EXEDRA_CY), bevel=0.03)

    # Đĩa mặt sàn UV phẳng [0..1] cho hoạ tiết Mặt Trời 16 tia nằm chính tâm
    bm_fl = bmesh.new()
    uv_l = bm_fl.loops.layers.uv.new("UVMap")
    n_seg = 56
    r_fl = EXEDRA_R - 0.32
    vc = bm_fl.verts.new((EXEDRA_CX, EXEDRA_CY, EXEDRA_Z + 0.04))
    ring = [
        bm_fl.verts.new((EXEDRA_CX + r_fl * math.cos(2.0 * math.pi * k / n_seg), EXEDRA_CY + r_fl * math.sin(2.0 * math.pi * k / n_seg), EXEDRA_Z + 0.04))
        for k in range(n_seg)
    ]
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        f = bm_fl.faces.new([vc, ring[k], ring[kn]])
        for lp in f.loops:
            vx_l = (lp.vert.co.x - EXEDRA_CX) / (2.0 * r_fl) + 0.5
            vy_l = (lp.vert.co.y - EXEDRA_CY) / (2.0 * r_fl) + 0.5
            lp[uv_l].uv = (vx_l, vy_l)
    bmesh.ops.recalc_face_normals(bm_fl, faces=bm_fl.faces)
    m_fl = bpy.data.meshes.new("SM_exedra_sunstar_floor")
    bm_fl.to_mesh(m_fl)
    bm_fl.free()
    o_fl = bpy.data.objects.new("SM_exedra_sunstar_floor", m_fl)
    ctx.scene.collection.objects.link(o_fl)
    o_fl.data.materials.append(mat_mosaic)
    kit.parent_keep_local(o_fl, grp)

    # Vòng cột chữ U 26 cột Doric bề thế mở hướng về Đài phun (100% không bị lấp)
    open_ang = math.atan2(FOUNT_CY - EXEDRA_CY, FOUNT_CX - EXEDRA_CX)
    arc_start = open_ang + math.radians(46.0)
    arc_end = open_ang + math.radians(314.0)
    col_h = 5.65
    col_r = 0.44
    col_z0 = EXEDRA_Z + 0.34
    col_mat = mat_gold if clockwork_mode else mat_stone
    col_mesh = _build_fluted_column_mesh(ctx, f"SM_exedra_col_shared_{'cw' if clockwork_mode else 'real'}", col_h, col_r, col_mat)
    r_col_arc = EXEDRA_R - 0.85
    for ic in range(26):
        ang = arc_start + (arc_end - arc_start) * (ic / 25.0)
        cx_i = EXEDRA_CX + r_col_arc * math.cos(ang)
        cy_i = EXEDRA_CY + r_col_arc * math.sin(ang)
        _place_column_instance(ctx, col_mesh, f"SM_exedra_col_{ic}", (cx_i, cy_i, col_z0), col_h, col_r, grp, collar_mat=mat_gold)

    # Bộ dầm vòng cung Stoa 3 tầng dày dặn (Architrave + Frieze mạ vàng + Cornice nhô rộng + Lan can đỉnh)
    zb_a = col_z0 + col_h
    _add_curved_arc_band(ctx, "SM_exedra_entablature", EXEDRA_CX, EXEDRA_CY, r_col_arc - 1.05, r_col_arc + 0.72, zb_a, zb_a + 0.58, arc_start - 0.05, arc_end + 0.05, 44, mat_stone, grp)
    _add_curved_arc_band(ctx, "SM_exedra_gold_frieze", EXEDRA_CX, EXEDRA_CY, r_col_arc - 1.08, r_col_arc + 0.78, zb_a + 0.58, zb_a + 1.02, arc_start - 0.05, arc_end + 0.05, 44, mat_gold, grp)
    _add_curved_arc_band(ctx, "SM_exedra_cornice_roof", EXEDRA_CX, EXEDRA_CY, r_col_arc - 1.22, r_col_arc + 1.02, zb_a + 1.02, zb_a + 1.58, arc_start - 0.06, arc_end + 0.06, 44, mat_stone, grp)
    _add_curved_arc_band(ctx, "SM_exedra_attic_parapet", EXEDRA_CX, EXEDRA_CY, r_col_arc + 0.42, r_col_arc + 0.88, zb_a + 1.58, zb_a + 2.02, arc_start - 0.04, arc_end + 0.04, 44, mat_trim, grp)

    # 2 cổng đầu hồi (Propylaea) khoá 2 mút vòng cột chữ U
    for ip, end_a in enumerate((arc_start, arc_end)):
        px = EXEDRA_CX + r_col_arc * math.cos(end_a)
        py = EXEDRA_CY + r_col_arc * math.sin(end_a)
        box(ctx, f"SM_exedra_portal_roof_{ip}", (2.6, 2.4, 0.82), (px, py, zb_a + 1.95), mat_roof, grp, rot_z=end_a)

    # Hai dải lan can thấp viền cung mở phía trước dẫn ra Đài phun
    _add_curved_arc_band(ctx, "SM_exedra_front_balustrade_L", EXEDRA_CX, EXEDRA_CY, EXEDRA_R - 0.55, EXEDRA_R + 0.08, EXEDRA_Z, EXEDRA_Z + 0.92, open_ang + math.radians(16.0), arc_start, 10, mat_trim, grp)
    _add_curved_arc_band(ctx, "SM_exedra_front_balustrade_R", EXEDRA_CX, EXEDRA_CY, EXEDRA_R - 0.55, EXEDRA_R + 0.08, EXEDRA_Z, EXEDRA_Z + 0.92, arc_end, open_ang + math.radians(344.0), 10, mat_trim, grp)

    # Mũi Đài phun Ø 4,0 m nhô ra tiền cảnh
    prism(ctx, "SM_fountain_promontory", 28, FOUNT_R + 0.65, EXEDRA_Z - 1.35, EXEDRA_Z + 0.05, mat_stone, grp, loc_xy=(FOUNT_CX, FOUNT_CY), bevel=0.06)
    prism(ctx, "SM_fountain_rim", 28, FOUNT_R, EXEDRA_Z + 0.05, EXEDRA_Z + 0.88, mat_trim, grp, r_in=FOUNT_R - 0.38, loc_xy=(FOUNT_CX, FOUNT_CY), bevel=0.04)
    prism(ctx, "SM_fountain_gold_lip", 28, FOUNT_R + 0.08, EXEDRA_Z + 0.72, EXEDRA_Z + 0.92, mat_gold, grp, r_in=FOUNT_R - 0.42, loc_xy=(FOUNT_CX, FOUNT_CY), bevel=0.02)
    prism(ctx, "SM_fountain_water", 24, FOUNT_R - 0.34, EXEDRA_Z + 0.15, EXEDRA_Z + 0.74, ctx.mats["sea_water"], grp, loc_xy=(FOUNT_CX, FOUNT_CY), bevel=0.01)
    prism(ctx, "SM_fountain_pedestal", 16, 0.78, EXEDRA_Z + 0.20, EXEDRA_Z + 1.25, mat_gold, grp, loc_xy=(FOUNT_CX, FOUNT_CY), bevel=0.03)

    # Tượng vàng #4 trên đài phun (quay mặt xuyên tâm ra ngoài tiền cảnh)
    statue_src = import_sculpt(ctx, "e5_golden_statue", "SM_statue_fountain", target_height=2.65, max_tris=20_000, mat_override=mat_gold if clockwork_mode else None)
    if statue_src is not None:
        place_oriented_sculpt(ctx, statue_src.data, "SM_statue_fountain", (FOUNT_CX, FOUNT_CY, EXEDRA_Z + 1.25), outward_yaw_from_origin(FOUNT_CX, FOUNT_CY), grp, reuse_obj=statue_src)
    else:
        prx = _build_proxy_golden_statue_mesh(ctx, height=2.65)
        place_oriented_sculpt(ctx, prx, "SM_statue_fountain", (FOUNT_CX, FOUNT_CY, EXEDRA_Z + 1.25), outward_yaw_from_origin(FOUNT_CX, FOUNT_CY), grp)

    return grp


# ---------------- 4. ROTUNDA TRÁI Ø 9 M, CỬA VÒM CUỐN, VÒM BẠC ----------------

def build_left_rotunda(ctx: Ctx, parent=None, clockwork_mode: bool = False) -> bpy.types.Object:
    grp = group(ctx, "SM_left_rotunda_grp", parent)
    mat_wall = ctx.mats["cw_silver_stone"] if clockwork_mode else ctx.mats["marble"]
    mat_trim = ctx.mats["cw_warm_brass"] if clockwork_mode else ctx.mats["marble_trim"]
    mat_gold = ctx.mats["cw_warm_brass"] if clockwork_mode else ctx.mats["gold"]

    prism(ctx, "SM_rotunda_step_0", 32, ROT_R + 1.15, ROT_Z, ROT_Z + 0.65, mat_wall, grp, loc_xy=(ROT_CX, ROT_CY), bevel=0.05)
    prism(ctx, "SM_rotunda_step_1", 32, ROT_R + 0.55, ROT_Z + 0.65, ROT_Z + 1.30, mat_wall, grp, loc_xy=(ROT_CX, ROT_CY), bevel=0.05)

    _add_pierced_rotunda_drum(ctx, "SM_rotunda_lower", ROT_CX, ROT_CY, ROT_Z + 1.30, ROT_R, ROT_R - 0.68, 5.20, 12, mat_wall, mat_gold, grp)
    _add_pierced_rotunda_drum(ctx, "SM_rotunda_upper", ROT_CX, ROT_CY, ROT_Z + 6.50, ROT_R * 0.88, ROT_R * 0.88 - 0.58, 3.10, 12, mat_wall, mat_trim, grp)
    _add_ribbed_dome(ctx, "SM_rotunda_silver_dome", ROT_CX, ROT_CY, ROT_Z + 9.60, ROT_R * 0.88, 0.94, 12, ctx.mats["silver_dome"], mat_gold if clockwork_mode else mat_wall, grp)
    return grp


# ---------------- 5. HAI CẦU THANG LỚN, SẢNH ĐỆM ĐẶC, 10 LƯ LỬA ĐỒNG & CÂY Ô LIU HOA TÍM ----------------

def _build_stair_flight(
    ctx: Ctx,
    name_prefix: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    width: float,
    n_steps: int,
    mat_step,
    mat_cheek,
    parent: bpy.types.Object,
) -> None:
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    horiz = max(0.1, math.hypot(dx, dy))
    yaw = math.atan2(dy, dx) - 0.5 * math.pi
    step_d = horiz / n_steps
    step_h = dz / max(1, n_steps)

    bm = bmesh.new()
    for i in range(n_steps):
        t = (i + 0.5) / n_steps
        sx = p0[0] + dx * t
        sy = p0[1] + dy * t
        sz_top = p0[2] + (i + 1) * step_h
        sz_bot = p0[2] - 0.55 if i == 0 else p0[2] + max(0.0, i * step_h - 0.85)
        b2 = bmesh.new()
        bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.scale(b2, vec=(width, step_d * 1.15, max(0.28, sz_top - sz_bot)), verts=b2.verts)
        bmesh.ops.rotate(b2, matrix=Matrix.Rotation(yaw, 3, "Z"), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(sx, sy, 0.5 * (sz_top + sz_bot)), verts=b2.verts)
        vmap = [bm.verts.new(v.co) for v in b2.verts]
        for f in b2.faces:
            bm.faces.new([vmap[v.index] for v in f.verts])
        b2.free()
    _link(ctx, bm, f"{name_prefix}_steps", mat_step, parent, uv_scale=0.30)

    ux, uy = -dy / horiz, dx / horiz
    slope_ang = math.atan2(dz, horiz)
    beam_len = math.hypot(horiz, dz) + 0.65
    for side, tag in ((-1.0, "L"), (1.0, "R")):
        off = side * (0.5 * width + 0.34)
        mx = 0.5 * (p0[0] + p1[0]) + ux * off
        my = 0.5 * (p0[1] + p1[1]) + uy * off
        mz = 0.5 * (p0[2] + p1[2]) + 0.38
        b_ch = bmesh.new()
        bmesh.ops.create_cube(b_ch, size=1.0)
        bmesh.ops.scale(b_ch, vec=(0.64, beam_len, 1.45), verts=b_ch.verts)
        bmesh.ops.bevel(b_ch, geom=b_ch.edges[:], offset=0.06, segments=2, affect="EDGES")
        b_ch.transform((Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(slope_ang, 4, "X")))
        bmesh.ops.translate(b_ch, vec=(mx, my, mz), verts=b_ch.verts)
        _link(ctx, b_ch, f"{name_prefix}_cheek_{tag}", mat_cheek, parent, uv_scale=0.28)


def build_stairs_braziers_and_olive(ctx: Ctx, parent=None, clockwork_mode: bool = False) -> bpy.types.Object:
    grp = group(ctx, "SM_stairs_olive_grp", parent)
    mat_stone = ctx.mats["cw_silver_stone"] if clockwork_mode else ctx.mats["marble"]
    mat_step = ctx.mats["cw_warm_brass"] if clockwork_mode else ctx.mats["marble"]
    mat_cheek = ctx.mats["cw_warm_brass"] if clockwork_mode else ctx.mats["marble_trim"]
    mat_gold = ctx.mats["cw_warm_brass"] if clockwork_mode else ctx.mats["gold"]

    # Sảnh đệm kiến trúc đặc đỡ thẳng dưới chân Thang lớn giữa (y = -5.6..-0.6, z = 33.4..35.0 m — 0% lơ lửng!)
    box(ctx, "SM_central_forecourt_terrace", (13.4, 5.4, 2.2), (TEMPLE_CX, -3.2, 33.9), mat_stone, grp, bevel=0.08)
    box(ctx, "SM_central_forecourt_gold_band", (13.6, 5.6, 0.36), (TEMPLE_CX, -3.2, 34.75), mat_gold, grp, bevel=0.03)
    box(ctx, "SM_central_stair_substructure", (7.8, 4.8, 4.8), (TEMPLE_CX, -2.8, 36.8), mat_stone, grp, bevel=0.08)

    # 1) Thang lớn giữa đặt vững trên Sảnh đệm (từ z=35.0 lên sảnh cột Đại điện z=41.2)
    _build_stair_flight(ctx, "SM_central_grand_stair", (TEMPLE_CX, -5.0, 35.0), (TEMPLE_CX, -0.8, TEMPLE_STYL_Z), 7.2, 16, mat_step, mat_cheek, grp)

    # 2) Thang phải dài nối sảnh dưới cạnh Exedra lên thềm Cây ô liu & Đại điện
    box(ctx, "SM_right_stair_lower_landing", (4.6, 4.2, 1.8), (6.8, -10.2, 17.5), mat_stone, grp, bevel=0.06)
    _build_stair_flight(ctx, "SM_right_long_stair", (7.0, -9.8, 18.2), (12.2, 3.8, 36.2), 3.5, 34, mat_step, mat_cheek, grp)
    box(ctx, "SM_olive_bridge_terrace", (6.2, 5.8, 1.8), (12.8, 5.5, 35.3), mat_stone, grp, bevel=0.06)

    # 3) Thang phụ cánh trái nối Rotunda lên đỉnh trái Đại điện
    _build_stair_flight(ctx, "SM_left_upper_stair", (-13.4, 0.2, 24.3), (-6.4, 5.8, 39.0), 2.9, 24, mat_step, mat_cheek, grp)

    # 4) Bệ tròn khắc vân chìa khoá Hy Lạp Ø 6,4 m + Cây ô liu cổ thụ hoa tím hoàng gia rực rỡ bên phải
    prism(ctx, "SM_olive_pedestal_base", 32, OLIVE_PED_R + 0.58, OLIVE_Z - 3.4, OLIVE_Z, mat_stone, grp, loc_xy=(OLIVE_CX, OLIVE_CY), bevel=0.06)
    prism(ctx, "SM_olive_greek_key_band", 32, OLIVE_PED_R + 0.68, OLIVE_Z - 1.95, OLIVE_Z - 0.55, mat_gold, grp, r_in=OLIVE_PED_R - 0.1, loc_xy=(OLIVE_CX, OLIVE_CY), bevel=0.03)
    prism(ctx, "SM_olive_curb_ring", 32, OLIVE_PED_R, OLIVE_Z, OLIVE_Z + 0.68, mat_cheek, grp, r_in=OLIVE_PED_R - 0.45, loc_xy=(OLIVE_CX, OLIVE_CY), bevel=0.03)

    olive_src = import_sculpt(ctx, "e5_olive_tree", "SM_olive_tree", target_height=14.6, max_tris=70_000)
    olive_yaw = outward_yaw_from_origin(OLIVE_CX, OLIVE_CY)
    if olive_src is not None:
        _apply_vibrant_olive_materials(ctx, olive_src, clockwork_mode=clockwork_mode)
        place_oriented_sculpt(
            ctx, olive_src.data, "SM_olive_tree",
            (OLIVE_CX, OLIVE_CY, OLIVE_Z + 0.15), olive_yaw, grp,
            scale_xyz=(1.15, 1.15, 1.04), reuse_obj=olive_src,
        )
    else:
        prx_ol = _build_proxy_olive_tree_mesh(ctx)
        place_oriented_sculpt(ctx, prx_ol, "SM_olive_tree", (OLIVE_CX, OLIVE_CY, OLIVE_Z + 0.15), olive_yaw, grp)

    # Bổ sung 16 chùm hoa tím hoàng gia 3D bồng bềnh ôm sát vòm tán ngoài Cây ô liu để nổi bật sắc tím ở cả góc xa
    bm_bl = bmesh.new()
    crown_offsets = [
        (0.0, -3.8, 10.2, 2.2, 1.5),
        (-3.6, -2.6, 9.8, 2.1, 1.4),
        (3.6, -2.4, 10.0, 2.1, 1.4),
        (-4.6, 0.6, 9.4, 2.0, 1.3),
        (4.6, 0.5, 9.6, 2.0, 1.3),
        (-2.4, 3.6, 10.4, 2.1, 1.4),
        (2.6, 3.4, 10.2, 2.1, 1.4),
        (0.0, 0.2, 12.6, 2.8, 1.6),
        (-2.2, -1.0, 11.8, 2.4, 1.5),
        (2.3, -0.8, 11.9, 2.4, 1.5),
        (-4.8, -1.6, 8.6, 1.8, 1.2),
        (4.9, -1.4, 8.8, 1.8, 1.2),
        (0.2, -4.8, 8.9, 1.9, 1.2),
        (-1.8, -4.4, 8.7, 1.7, 1.1),
        (2.0, -4.3, 8.8, 1.7, 1.1),
        (0.0, 4.4, 9.6, 2.0, 1.3),
    ]
    rot_ol = Matrix.Rotation(olive_yaw, 3, "Z")
    for ox, oy, oz, r_xy_b, r_z_b in crown_offsets:
        b2 = bmesh.new()
        bmesh.ops.create_icosphere(b2, subdivisions=2, radius=1.0)
        for v in b2.verts:
            jit = 1.0 + 0.14 * math.sin(v.co.x * 4.2 + ox) + 0.11 * math.cos(v.co.y * 3.8 - oy)
            v.co.x *= r_xy_b * jit
            v.co.y *= r_xy_b * jit
            v.co.z *= r_z_b * jit
        w_off = rot_ol @ Vector((ox, oy, oz))
        bmesh.ops.translate(b2, vec=(OLIVE_CX + w_off.x, OLIVE_CY + w_off.y, OLIVE_Z + 0.15 + w_off.z), verts=b2.verts)
        vmap = [bm_bl.verts.new(v.co) for v in b2.verts]
        for f in b2.faces:
            bm_bl.faces.new([vmap[v.index] for v in f.verts])
        b2.free()
    _link(ctx, bm_bl, "SM_olive_purple_crown_clusters", ctx.mats["olive_purple"], grp, uv_scale=0.35, smooth=True)

    # 5) 10 Lư lửa đồng 3 chân đặt vững trên các sảnh & thành thang
    brazier_locs = [
        (TEMPLE_CX - 5.2, -5.0, 35.0),
        (TEMPLE_CX + 5.2, -5.0, 35.0),
        (5.2, -10.2, 18.4),
        (8.8, -9.6, 18.4),
        (7.4, -4.4, 24.4),
        (11.4, -4.0, 24.4),
        (9.2, 0.8, 31.2),
        (13.4, 1.2, 31.2),
        (TEMPLE_CX + 8.0, -0.4, 39.0),
        (-10.2, 2.8, 31.4),
    ]
    for ib, bloc in enumerate(brazier_locs):
        _build_brazier(ctx, f"SM_brazier_{ib}", bloc, grp, scale=1.08, clockwork_mode=clockwork_mode)

    return grp


# ---------------- 6. ĐẠI ĐIỆN ĐỈNH PERISTYLE 17,8 × 21,2 M, VÒM VÀNG Ø 10 M & 3 TƯỢNG VÀNG ----------------

def build_grand_temple(ctx: Ctx, parent=None, clockwork_mode: bool = False) -> bpy.types.Object:
    grp = group(ctx, "SM_grand_temple_grp", parent)
    mat_stone = ctx.mats["cw_silver_stone"] if clockwork_mode else ctx.mats["marble"]
    mat_trim = ctx.mats["cw_silver_stone"] if clockwork_mode else ctx.mats["marble_trim"]
    mat_col = ctx.mats["cw_warm_brass"] if clockwork_mode else ctx.mats["marble"]
    mat_gold = ctx.mats["cw_warm_brass"] if clockwork_mode else ctx.mats["gold"]
    mat_roof = ctx.mats["cw_pewter_roof"] if clockwork_mode else ctx.mats["marble_roof"]

    # Bậc nền 3 cấp (crepidoma) từ z = 39.0 -> 41.2
    for step_i in range(3):
        shrink = step_i * 0.72
        z0 = TEMPLE_Z + step_i * 0.733
        box(
            ctx,
            f"SM_temple_stylobate_{step_i}",
            (TEMPLE_W + 1.6 - 2.0 * shrink, TEMPLE_L + 1.6 - 2.0 * shrink, 0.76),
            (TEMPLE_CX, TEMPLE_CY, z0 + 0.38),
            mat_stone,
            grp,
            bevel=0.05,
        )
    box(ctx, "SM_temple_stylobate_gold_band", (TEMPLE_W + 1.68, TEMPLE_L + 1.68, 0.24), (TEMPLE_CX, TEMPLE_CY, TEMPLE_Z + 0.62), mat_gold, grp, bevel=0.02)

    # Hệ cột rãnh Peristyle 6 × 8 cổ điển (24 cột chu vi + 4 cột hiên tiền sảnh = 28 cột cao 9 m)
    col_mesh = _build_fluted_column_mesh(ctx, f"SM_temple_col_shared_{'cw' if clockwork_mode else 'real'}", TEMPLE_COL_H, 0.62, mat_col)
    xs_6 = [TEMPLE_CX - 0.5 * (TEMPLE_W - 1.6) + k * ((TEMPLE_W - 1.6) / 5.0) for k in range(6)]
    ys_8 = [TEMPLE_CY - 0.5 * (TEMPLE_L - 1.6) + k * ((TEMPLE_L - 1.6) / 7.0) for k in range(8)]
    col_idx = 0
    for ix, xx in enumerate(xs_6):
        for iy, yy in enumerate(ys_8):
            if 0 < ix < 5 and 0 < iy < 7:
                continue
            _place_column_instance(ctx, col_mesh, f"SM_temple_col_{col_idx}", (xx, yy, TEMPLE_STYL_Z), TEMPLE_COL_H, 0.62, grp, collar_mat=mat_gold)
            col_idx += 1
    for px in (xs_6[1], xs_6[2], xs_6[3], xs_6[4]):
        _place_column_instance(ctx, col_mesh, f"SM_temple_pronaos_col_{col_idx}", (px, ys_8[1] + 0.55, TEMPLE_STYL_Z), TEMPLE_COL_H, 0.58, grp, collar_mat=mat_gold)
        col_idx += 1

    # Tường Cella trong + Cổng đồng mạ vàng hướng -Y
    box(ctx, "SM_temple_cella", (11.0, 13.8, TEMPLE_COL_H - 0.1), (TEMPLE_CX, TEMPLE_CY + 1.0, TEMPLE_STYL_Z + 0.5 * TEMPLE_COL_H), mat_trim, grp, bevel=0.06)
    box(ctx, "SM_temple_cella_portal", (4.2, 0.65, 6.8), (TEMPLE_CX, TEMPLE_CY + 1.0 - 6.95, TEMPLE_STYL_Z + 3.4), ctx.mats["bronze"], grp, bevel=0.04)

    # Bộ dầm diềm Entablature (architrave + frieze mạ vàng + gờ cornice)
    z_ent0 = TEMPLE_STYL_Z + TEMPLE_COL_H
    box(ctx, "SM_temple_architrave", (TEMPLE_W + 0.4, TEMPLE_L + 0.4, 0.78), (TEMPLE_CX, TEMPLE_CY, z_ent0 + 0.39), mat_stone, grp, bevel=0.04)
    box(ctx, "SM_temple_gold_frieze", (TEMPLE_W + 0.52, TEMPLE_L + 0.52, 0.74), (TEMPLE_CX, TEMPLE_CY, z_ent0 + 1.15), mat_gold, grp, bevel=0.03)
    box(ctx, "SM_temple_cornice", (TEMPLE_W + 1.2, TEMPLE_L + 1.2, 0.62), (TEMPLE_CX, TEMPLE_CY, z_ent0 + 1.82), mat_stone, grp, bevel=0.05)

    # Mái dốc 2 bên & Trán tường tam giác chuẩn chữ `^` (ĐÃ SỬA DẤU GÓC XOAY Y CMP #78!)
    bm_rf = bmesh.new()
    hw = 0.5 * (TEMPLE_W + 1.2)   # 9.5 m
    hl = 0.5 * (TEMPLE_L + 1.2)   # 11.2 m
    z_eave = TEMPLE_CORNICE_Z
    z_ridge = TEMPLE_PED_APEX_Z
    yf = TEMPLE_CY - hl           # -1.4 m
    yb = TEMPLE_CY + hl           # +21.0 m
    tymp_y = yf + 0.92            # -0.48 m (lõm sâu 0.92 m để chứa phù điêu hoặc 3 bánh răng trán tường)
    vf_l = bm_rf.verts.new((TEMPLE_CX - hw, yf, z_eave))
    vf_r = bm_rf.verts.new((TEMPLE_CX + hw, yf, z_eave))
    vf_top = bm_rf.verts.new((TEMPLE_CX, yf, z_ridge))
    vb_l = bm_rf.verts.new((TEMPLE_CX - hw, yb, z_eave))
    vb_r = bm_rf.verts.new((TEMPLE_CX + hw, yb, z_eave))
    vb_top = bm_rf.verts.new((TEMPLE_CX, yb, z_ridge))
    bm_rf.faces.new([vf_l, vf_top, vb_top, vb_l])
    bm_rf.faces.new([vf_r, vb_r, vb_top, vf_top])
    bm_rf.faces.new([vb_l, vb_top, vb_r])
    bm_rf.faces.new([vf_l, vb_l, vb_r, vf_r])
    _link(ctx, bm_rf, "SM_temple_pitched_roof", mat_roof, grp, uv_scale=0.26)

    # Sống nóc mạ vàng + gờ ngói dọc mái
    box(ctx, "SM_temple_ridge_beam", (0.58, TEMPLE_L + 1.3, 0.42), (TEMPLE_CX, TEMPLE_CY, z_ridge + 0.14), mat_gold, grp, bevel=0.04)

    # Vách hậu hốc trán tường mặt trước (-Y)
    bm_ty = bmesh.new()
    vt0 = bm_ty.verts.new((TEMPLE_CX - hw + 0.55, tymp_y, z_eave + 0.08))
    vt1 = bm_ty.verts.new((TEMPLE_CX + hw - 0.55, tymp_y, z_eave + 0.08))
    vt2 = bm_ty.verts.new((TEMPLE_CX, tymp_y, z_ridge - 0.28))
    bm_ty.faces.new([vt0, vt2, vt1])
    _link(ctx, bm_ty, "SM_temple_tympanum_back", ctx.mats["bronze"] if clockwork_mode else mat_trim, grp, uv_scale=0.30)

    # Gờ viền nghiêng trán tường tam giác chữ `^` dốc từ đỉnh z_ridge xuống 2 mép mái z_eave (trước & sau)
    slope_len = math.hypot(hw, z_ridge - z_eave) + 0.35
    slope_ang = math.atan2(z_ridge - z_eave, hw)
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        for face_tag, yy_c in (("", yf + 0.36), ("_back", yb - 0.36)):
            b_rk = bmesh.new()
            bmesh.ops.create_cube(b_rk, size=1.0)
            bmesh.ops.scale(b_rk, vec=(slope_len, 0.96, 0.52), verts=b_rk.verts)
            bmesh.ops.bevel(b_rk, geom=b_rk.edges[:], offset=0.05, segments=2, affect="EDGES")
            # Dấu `+sgn * slope_ang` trong hệ trục phải Z-up giúp hai gờ chụm tại đỉnh giữa tạo hình `^` chuẩn xác!
            bmesh.ops.rotate(b_rk, matrix=Matrix.Rotation(sgn * slope_ang, 3, "Y"), verts=b_rk.verts)
            bmesh.ops.translate(b_rk, vec=(TEMPLE_CX + 0.5 * sgn * hw, yy_c, 0.5 * (z_eave + z_ridge) + 0.12), verts=b_rk.verts)
            _link(ctx, b_rk, f"SM_temple_raking_cornice_{side}{face_tag}", mat_gold if clockwork_mode else mat_stone, grp, uv_scale=0.30)

    # Đỉnh trang trí Acroterion khoá mũi nhọn trán tường
    box(ctx, "SM_temple_pediment_acroterion", (1.25, 0.92, 0.95), (TEMPLE_CX, yf + 0.36, z_ridge + 0.48), mat_gold, grp, bevel=0.06)

    if not clockwork_mode:
        # Co giãn chuẩn tỷ lệ 3 chiều (16,4 × 0,95 × 3,22 m) để phù điêu lấp kín toàn bộ lòng tam giác trán tường!
        ped_src = import_sculpt(
            ctx, "e5_pediment_relief", "SM_pediment_relief",
            target_height=3.22, max_tris=40_000,
            mat_override=ctx.mats["gold"],
            target_span_xyz=(16.4, 0.92, 3.22),
        )
        if ped_src is not None:
            place_oriented_sculpt(ctx, ped_src.data, "SM_pediment_relief", (TEMPLE_CX, yf + 0.46, z_eave + 0.08), 0.0, grp, reuse_obj=ped_src)
        else:
            prx_ped = _build_proxy_pediment_relief_mesh(ctx)
            place_oriented_sculpt(ctx, prx_ped, "SM_pediment_relief", (TEMPLE_CX, yf + 0.46, z_eave + 0.08), 0.0, grp)

    # Bệ vuông attic + Trống tròn xuyên cửa sổ + Vòm Vàng Ø 10 m (đỉnh z ≈ 64,2 m)
    box(ctx, "SM_dome_attic_plinth", (12.2, 12.2, 1.5), (DOME_CX, DOME_CY, 53.35), mat_stone, grp, bevel=0.06)
    _add_pierced_rotunda_drum(ctx, "SM_temple_tholos_drum", DOME_CX, DOME_CY, 54.0, DOME_R + 0.45, DOME_R - 0.35, 2.40, 12, mat_stone, mat_gold, grp)
    _add_ribbed_dome(ctx, "SM_temple_gold_dome", DOME_CX, DOME_CY, DOME_BASE_Z, DOME_R, 0.96, 16, ctx.mats["gold_dome"], mat_gold, grp, lattice_glass=clockwork_mode)

    # 3 Tượng thần vàng vô danh (1 giữa hiên Đại điện, 2 bên Sảnh Thang Lớn Giữa) — đều hướng mặt `-Y` (yaw = 0.0)
    statue_src = import_sculpt(ctx, "e5_golden_statue", "SM_statue_temple_porch", target_height=5.2, max_tris=25_000, mat_override=mat_gold if clockwork_mode else None)
    statue_mesh = statue_src.data if statue_src is not None else _build_proxy_golden_statue_mesh(ctx, height=5.2)
    place_oriented_sculpt(ctx, statue_mesh, "SM_statue_temple_porch", (TEMPLE_CX, TEMPLE_CY - 0.5 * TEMPLE_L + 1.45, TEMPLE_STYL_Z + 0.02), 0.0, grp, reuse_obj=statue_src)

    for tag, sx in (("SM_statue_stair_left", TEMPLE_CX - 4.7), ("SM_statue_stair_right", TEMPLE_CX + 4.7)):
        box(ctx, f"{tag}_plinth", (2.2, 2.2, 2.2), (sx, -2.4, 36.1), mat_stone, grp, bevel=0.05)
        place_oriented_sculpt(ctx, statue_mesh, tag, (sx, -2.4, 37.2), 0.0, grp, scale_xyz=(0.86, 0.86, 0.86))

    return grp


# ---------------- 7. SÁU THÁC NƯỚC AEGEAN & THUYỀN TRIREME 14 M (trống 100%) ----------------

def _build_waterfall_ribbon(
    ctx: Ctx,
    name: str,
    pts: list[tuple[float, float, float]],
    w_top: float,
    w_bot: float,
    parent: bpy.types.Object,
    with_foam_pool: bool = True,
) -> bpy.types.Object:
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    n = len(pts)
    rows = []
    dx_f = pts[-1][0] - pts[0][0]
    dy_f = pts[-1][1] - pts[0][1]
    hl = max(1e-3, math.hypot(dx_f, dy_f))
    tx, ty = -dy_f / hl, dx_f / hl
    for i, (px, py, pz) in enumerate(pts):
        t = i / max(1, n - 1)
        hw = 0.5 * (w_top * (1.0 - t) + w_bot * t)
        row = [
            bm.verts.new((px - tx * hw, py - ty * hw, pz)),
            bm.verts.new((px - tx * hw * 0.33, py - ty * hw * 0.33, pz + 0.14)),
            bm.verts.new((px + tx * hw * 0.33, py + ty * hw * 0.33, pz + 0.14)),
            bm.verts.new((px + tx * hw, py + ty * hw, pz)),
        ]
        rows.append(row)
    for i in range(n - 1):
        v0, v1 = i / (n - 1), (i + 1) / (n - 1)
        for k in range(3):
            u0, u1 = k / 3.0, (k + 1) / 3.0
            f = bm.faces.new([rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]])
            for lp, uv_pt in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_l].uv = uv_pt
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    ctx.scene.collection.objects.link(ob)
    ob.data.materials.append(ctx.mats["waterfall"])
    kit.parent_keep_local(ob, parent)

    if with_foam_pool:
        bx, by, bz = pts[-1]
        prism(ctx, f"{name}_plunge_foam", 18, w_bot * 0.72, bz - 0.05, bz + 0.18, ctx.mats["foam"], parent, loc_xy=(bx, by), bevel=0.04)
    return ob


def build_waterfalls_and_trireme(ctx: Ctx, parent=None, clockwork_mode: bool = False) -> bpy.types.Object:
    grp = group(ctx, "SM_water_trireme_grp", parent)

    if not clockwork_mode:
        # 6 Thác nước chuẩn Bản Thật
        falls = [
            ("SM_waterfall_0_far_left", [(-18.2, -9.8, 20.5), (-20.2, -12.2, 12.0), (-21.8, -14.2, 2.05)], 2.2, 3.2),
            ("SM_waterfall_1_fount_left", [(-12.2, -16.8, 16.8), (-13.2, -18.5, 9.5), (-14.0, -19.8, 2.05)], 2.0, 2.8),
            ("SM_waterfall_2_fount_front", [(-7.8, -21.2, 17.2), (-8.1, -22.5, 9.8), (-8.4, -23.6, 2.05)], 2.4, 3.4),
            ("SM_waterfall_3_upper_mid", [(4.2, -5.2, 31.5), (4.8, -7.2, 24.8), (5.2, -8.8, 18.4)], 1.8, 2.4),
            ("SM_waterfall_4_mid_front", [(4.8, -14.8, 16.8), (5.8, -16.6, 9.2), (6.8, -18.2, 2.05)], 2.2, 3.2),
            ("SM_waterfall_5_far_right", [(15.8, -4.5, 25.5), (18.0, -6.2, 14.0), (19.8, -7.8, 2.05)], 2.4, 3.6),
        ]
    else:
        # 5 dòng thác ngọc lam ở Bản Cơ Khí: đổ từ trên xuống máng đồng phía SAU/TRÊN của 4 đại bánh xe nước Ø 5,2 m
        # để KHÔNG che khuất mặt nan hoa vàng của 4 bánh xe nước từ góc nhìn hero!
        falls = [
            ("SM_waterfall_1_wheel1", [(-13.4, -15.6, 16.8), (-13.1, -16.6, 10.6), (-12.8, -17.4, 7.2)], 1.8, 2.1),
            ("SM_waterfall_2_wheel2", [(-8.6, -19.8, 17.0), (-8.3, -20.6, 10.8), (-8.0, -21.3, 7.2)], 1.9, 2.2),
            ("SM_waterfall_3_upper_mid", [(4.2, -5.2, 31.5), (4.8, -7.2, 24.8), (5.2, -8.8, 19.2)], 1.7, 2.1),
            ("SM_waterfall_4_wheel3", [(4.2, -13.4, 15.8), (4.2, -14.2, 10.4), (4.2, -14.8, 7.2)], 1.9, 2.2),
            ("SM_waterfall_5_wheel4", [(13.8, -4.6, 17.5), (13.8, -5.3, 11.2), (13.8, -5.8, 7.2)], 1.9, 2.2),
        ]
    for fname, fpts, wt, wb in falls:
        _build_waterfall_ribbon(ctx, fname, fpts, wt, wb, grp, with_foam_pool=(fpts[-1][2] < 5.0))

    if clockwork_mode:
        # Bọt nước tung trắng dưới chân 4 đại bánh xe nước trong 2 khay kính
        for idx_p, (px, py) in enumerate(((-12.2, -17.2), (-7.4, -21.2), (4.2, -15.6), (13.8, -6.6))):
            prism(ctx, f"SM_cw_wheel_splash_foam_{idx_p}", 20, 2.35, 2.08, 2.30, ctx.mats["foam"], grp, loc_xy=(px, py), bevel=0.04)

    # Thuyền Trireme gỗ dài 14 m trống hoàn toàn (mặt trước `-Y` là mạn chèo quay hướng xuyên tâm ra ngoài tiền cảnh)
    ship_loc = (10.4, -12.6, 1.95) if clockwork_mode else (4.2, -21.2, 1.85)
    ship_yaw = outward_yaw_from_origin(ship_loc[0], ship_loc[1])
    ship_src = import_sculpt(ctx, "e5_trireme_ship", "SM_trireme_ship", target_height=8.4, max_tris=50_000)
    if ship_src is not None:
        place_oriented_sculpt(ctx, ship_src.data, "SM_trireme_ship", ship_loc, ship_yaw, grp, reuse_obj=ship_src)
    else:
        prx_ship = _build_proxy_trireme_mesh(ctx, include_oars=not clockwork_mode)
        place_oriented_sculpt(ctx, prx_ship, "SM_trireme_ship", ship_loc, ship_yaw, grp)

    return grp
