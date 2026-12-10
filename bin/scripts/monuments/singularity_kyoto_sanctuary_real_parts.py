"""
E3 `singularity-kyoto-sanctuary` — BẢN THẬT v3 (Claude, thí điểm 2026-11-16).

Bố cục, camera, cao độ: `E:\\Akunarch\\docs\\e3_pilot\\kyoto_v3_design.md` (khối dáng v4 anh đã duyệt).
Module riêng cho bản thật: KHÔNG dùng `singularity_kyoto_sanctuary_parts.py` (bản cơ khí dùng chung module đó).

Toạ độ Blender Z-up, mét. Sa bàn 28×28, đáy lớp đất cắt z −3,2, mặt đất 0, nước 0,45, sân dưới 2, sân trên 5.
- Đá xếp, lát đá, gỗ, mái ngói, trúc, cầu, thuyền, torii, đèn: dựng bằng code (bmesh) + texture Poly Haven có normal.
- Hữu cơ (phong trên mỏm đá, cụm đá rêu): TRELLIS.2 / Pixal3D từ ảnh cắt concept, file `projects/<slug>/parts/e3v3_*.glb`.
- Vòng sửa v2 (phản hồi mốc b, A1–A10): đồi sau là gò kín dựng bằng code + mỏm đá TRELLIS kín, tháp trên gò (bỏ thềm
  xây + thang), sông một khối nước tới mép sa bàn có mặt cắt riêng, ghềnh = vệt nước trắng, sỏi cào, phong đỏ thẫm.
- Chống spoil: không nhân vật, không kiếm, không thúng hồng; thuyền trống.
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as _mb  # noqa: E402,F401  (đưa thư viện kit vào sys.path)
import _aaa_monument_kit as kit  # noqa: E402
import _jp_roof_kit as rk  # noqa: E402

SLUG = "singularity-kyoto-sanctuary"
SCULPT_DIR = Path(r"E:\Akunarch\projects") / SLUG / "parts"

# ---------------- cao độ & bố cục (kyoto_v3_design.md §2–3) ----------------
Z_BOT, Z_EARTH, Z_BED, Z_WATER, Z_LOWER, Z_COURT = -3.2, 0.0, -0.7, 0.45, 2.0, 5.0
Z_DECK, Z_EAVE, Z_RIDGE = 6.95, 11.7, 18.2
HALF = 14.0
Y_BACK = 18.0                                 # mở rộng khu đất phía sau (+4,0 m) cho khuôn viên Tháp 5 tầng + cầu thang đá chính trục & rừng trúc sau núi
HERO_CAM = Vector((59.2388, -62.1117, 37.2294))

HAIDEN_L, HAIDEN_F, HAIDEN_R = (-12.29, -6.27), (-2.68, -5.72), (-2.13, 7.17)
TORII_LEGS = ((5.55, -12.9), (5.35, -7.5))
STAIR_X0, STAIR_X1, STAIR_Y0, STAIR_Y1 = 1.2, -4.6, -11.8, -8.8
CHOZUYA_C = (6.52, -1.85)
BELFRY_C = (-1.87, 9.56)
MAPLE_ROOT = (5.5, 10.1)
MAPLE_BASE_C = (6.28, 8.42)                   # tâm thực tế gọn sát cổ rễ Cây Phong Đỏ trên sân trên (z = 5,0)
TOROS = ((-9.05, -8.85), (7.37, -12.84), (7.0, -6.16))
# Tháp 5 tầng căn chính trục y = 13,70 cùng cầu thang đá nghi lễ & thềm đá 5,8×5,8 m (tách thoáng mái Bái điện)
PAGODA_C, Z_PAGODA = (-7.60, 13.70), 11.64
HILL_Y0 = 9.4                                 # mép nam đồi sau: sau hộp bao mái bái điện (y ≤ 9,18), Ruling R10
BRIDGE_Y, BRIDGE_X0, BRIDGE_X1 = -10.2, 8.6, 14.0
BOAT_C = (12.38, 4.45)
# đá ghềnh (x, y, cỡ): sát chân cầu phía bờ trong + góc trước, vệt nước trắng kéo theo dòng −Y (A5)
RAPIDS = ((9.75, -8.6, 0.75), (10.4, -6.1, 0.6), (9.9, -10.7, 0.8), (10.9, -12.3, 0.7), (12.4, -12.7, 0.6), (11.4, -9.9, 0.5))

# tường kè (đường chân ngoài): W1 trước-trái, W2 má thang, W3 sau sân dưới (lệch chéo, Ruling R6), W4 bờ sông
W1 = ((-14.0, -14.0), (-4.6, -14.0))
W2 = ((-4.6, -14.0), (-4.6, -7.0))
W3 = ((-4.6, -7.0), (9.5, -4.5))
W4 = ((9.5, -4.5), (11.08, Y_BACK))
W5 = ((9.0, -13.3), (9.0, -4.59))
BATTER = 0.10
COURT_CORE = [(-14.0, -13.5), (-4.9, -13.5), (-4.9, -6.7), (9.2, -4.2), (10.55, Y_BACK), (-14.0, Y_BACK)]
LOWER_POLY = [(-4.6, -13.3), (9.0, -13.3), (9.0, -4.59), (-4.6, -7.0)]
# v2 (phản hồi A3): sông là MỘT khối nước chạy tới mép phải + trước + sau sa bàn (bỏ bờ cỏ ngoài sông)
RIVER_POLY = [(9.0, -14.0), (14.0, -14.0), (14.0, Y_BACK), (11.08, Y_BACK), (9.5, -4.5), (9.0, -4.59)]
LAND_POLY = [(-14.0, -14.0), (9.0, -14.0), (9.0, -4.59), (9.5, -4.5), (11.08, Y_BACK), (-14.0, Y_BACK)]


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    rng: random.Random = field(default_factory=lambda: random.Random(3))
    ground: list = field(default_factory=list)
    _bvh: object = None
    allow_missing_sculpts: bool = False
    qa_stats: dict = field(default_factory=dict)


# ---------------- vật liệu ----------------

def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "soil_top": ph("KY3_soil_top", "brown_mud_leaves_01", base_override_linear=(0.10, 0.07, 0.045), contrast=1.4, res=1024),
        "soil_clay": ph("KY3_soil_clay", "red_laterite_soil_stones", base_override_linear=(0.36, 0.24, 0.13), contrast=1.35, res=1024),
        "soil_gravel": ph("KY3_soil_gravel", "rock_face_03", base_override_linear=(0.30, 0.27, 0.23), contrast=1.5, res=1024),
        "stone": ph("KY3_stone_jp", "rock_face_03", base_override_linear=(0.34, 0.34, 0.31), contrast=1.4, ao_strength=0.6, normal_strength=1.4, res=1024),
        "stone_moss": ph("KY3_stone_moss", "mossy_stone_wall", tint_rgb=(0.8, 0.88, 0.72), contrast=1.2, normal_strength=1.4, res=1024),
        "stone_wall_tex": ph("KY3_stone_wall_tex", "japanese_stone_wall", tint_rgb=(0.9, 0.9, 0.86), contrast=1.1, normal_strength=1.4, res=1024),
        "flag": ph("KY3_flagstone", "rock_face_03", base_override_linear=(0.46, 0.45, 0.41), contrast=1.35, res=1024),
        "cobble": ph("KY3_mossy_cobble", "mossy_cobblestone", tint_rgb=(0.95, 1.0, 0.9), contrast=1.1, res=1024),
        "gravel": ph("KY3_gravel", "aerial_sand", base_override_linear=(0.80, 0.72, 0.56), contrast=1.25, rough_scale=0.95, res=1024),
        "riverbed": ph("KY3_riverbed", "aerial_sand", base_override_linear=(0.44, 0.39, 0.30), contrast=1.6, res=512),
        "moss": ph("KY3_moss", "mossy_rock", tint_rgb=(0.72, 0.85, 0.55), contrast=1.3, res=1024),
        **_build_photographic_mossy_stone_materials(),
        "cobble_dark": ph("KY3_cobble_dark", "rock_face_03", base_override_linear=(0.25, 0.25, 0.22), contrast=1.42, rough_scale=0.84, normal_strength=1.35, res=1024),
        "root_bark": ph("KY3_root_bark", "bark_brown_02", base_override_linear=(0.185, 0.158, 0.118), contrast=1.32, rough_scale=0.88, normal_strength=1.45, res=1024),
        "wood_black": ph("KY3_wood_black", "fine_grained_wood", base_override_linear=(0.030, 0.024, 0.020), contrast=1.2, rough_scale=0.7, res=512),
        "wood_brown": ph("KY3_wood_brown", "brown_planks_03", tint_rgb=(0.75, 0.62, 0.50), contrast=1.1, res=1024),
        "wood_warm": ph("KY3_wood_warm", "fine_grained_wood", base_override_linear=(0.42, 0.27, 0.14), contrast=1.2, res=512),
        "tatami": ph("KY3_tatami", "fine_grained_wood", base_override_linear=(0.60, 0.53, 0.28), contrast=0.9, rough_scale=0.9, res=512),
        "paper": ph("KY3_shoji_paper", "painted_plaster_wall", base_override_linear=(0.86, 0.83, 0.74), contrast=0.6, rough_scale=0.9, res=512),
        "plaster": ph("KY3_plaster", "painted_plaster_wall", base_override_linear=(0.80, 0.78, 0.72), contrast=0.9, res=512),
        "roof_tile": ph("KY3_roof_tile", "grey_roof_tiles_02", base_override_linear=(0.23, 0.24, 0.26), metallic=0.1, rough_scale=0.75, contrast=1.3, res=1024),
        "roof_trim": ph("KY3_roof_trim", "castle_wall_slates", base_override_linear=(0.05, 0.05, 0.055), metallic=0.2, rough_scale=0.7, res=512),
        "gold": ph("KY3_gold", "metal_plate_02", base_override_linear=(0.80, 0.56, 0.18), metallic=0.9, rough_scale=0.35, contrast=1.2, res=512),
        "vermilion": ph("KY3_vermilion", "painted_plaster_wall", base_override_linear=(0.62, 0.075, 0.035), contrast=1.0, rough_scale=0.55, res=512),
        "lacquer": ph("KY3_black_lacquer", "metal_plate", base_override_linear=(0.025, 0.025, 0.025), rough_scale=0.45, res=512),
        "bronze": ph("KY3_bronze", "rusty_metal_03", base_override_linear=(0.28, 0.20, 0.11), metallic=0.85, rough_scale=0.55, contrast=1.3, res=512),
        "bamboo_green": ph("KY3_bamboo_green", "bark_willow_02", base_override_linear=(0.20, 0.36, 0.09), contrast=0.9, rough_scale=0.55, res=512),
        "bamboo_yellow": ph("KY3_bamboo_yellow", "fine_grained_wood", base_override_linear=(0.66, 0.53, 0.22), contrast=0.9, rough_scale=0.6, res=512),
        "bamboo_leaf": ph("KY3_bamboo_leaf", "aerial_grass_rock", base_override_linear=(0.24, 0.46, 0.10), contrast=1.4, res=512),
        "straw": ph("KY3_straw", "thatch_roof_angled", base_override_linear=(0.66, 0.53, 0.26), contrast=1.3, res=512),
        "shide": ph("KY3_shide_paper", "painted_plaster_wall", base_override_linear=(0.95, 0.95, 0.93), contrast=0.4, res=512),
        "water": kit.build_rippled_water_material("KY3_water", deep_rgb=(0.04, 0.26, 0.36), shallow_rgb=(0.13, 0.52, 0.60),
                                                  caustic_rgb=(0.45, 0.85, 0.88), roughness=0.12, emit_strength=0.12),
        "water_cut": glassy(kit.build_rippled_water_material("KY3_water_cut", deep_rgb=(0.12, 0.48, 0.40), shallow_rgb=(0.35, 0.75, 0.62),
                                                            caustic_rgb=(0.55, 0.92, 0.78), roughness=0.05, emit_strength=0.08), 0.85),
        "cliff": ph("KY3_cliff_moss", "cliff_side", tint_rgb=(0.55, 0.62, 0.48), contrast=1.2, normal_strength=1.3, res=1024),
        "bark": ph("KY3_bark", "bark_brown_02", base_override_linear=(0.09, 0.065, 0.05), contrast=1.3, res=512),
        "maple_leaf": ph("KY3_maple_leaf", "aerial_grass_rock", base_override_linear=(0.55, 0.06, 0.035), contrast=1.5, res=512),
        "foam": kit.build_rippled_water_material("KY3_foam", deep_rgb=(0.62, 0.80, 0.80), shallow_rgb=(0.86, 0.95, 0.95),
                                                 caustic_rgb=(0.97, 1.0, 1.0), roughness=0.3, emit_strength=0.15),
    }


def _build_photographic_mossy_stone_materials(res: int = 1024) -> dict[str, bpy.types.Material]:
    """Nướng 2 vật liệu PBR từ ảnh quét quang trắc thật (0 dùng base_override_linear đơn sắc):
    - `stone_lichen`: đá núi granite xám điểm địa y, vết nứt ẩm tối và đốm rêu tự nhiên liền mạch trên 1 vật liệu duy nhất (0 sơn mảng tam giác).
    - `moss_velvet`: thảm rêu nhung đa sắc độ (ngọn xanh ô-liu nắng ấm, thân xanh rừng trầm, chân mùn đất nâu) dùng cho gối rêu nổi 3D ở hốc đá."""
    import numpy as np

    t_mr = kit.POLY_DIR / "textures" / "mossy_rock"
    t_rf = kit.POLY_DIR / "textures" / "rock_face_03"
    t_ag = kit.POLY_DIR / "textures" / "aerial_grass_rock"

    mr_d = kit.load_img_np(t_mr / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    mr_ao = kit.load_img_np(t_mr / "AO_2k.jpg", res, is_data=True)[:, :, :1]
    mr_r = kit.load_img_np(t_mr / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    mr_n = kit.load_img_np(t_mr / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    rf_d = kit.load_img_np(t_rf / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rf_ao = kit.load_img_np(t_rf / "AO_2k.jpg", res, is_data=True)[:, :, :1]
    rf_r = kit.load_img_np(t_rf / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    rf_n = kit.load_img_np(t_rf / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    ag_d = kit.load_img_np(t_ag / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    ag_ao = kit.load_img_np(t_ag / "AO_2k.jpg", res, is_data=True)[:, :, :1]
    ag_r = kit.load_img_np(t_ag / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    ag_n = kit.load_img_np(t_ag / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    # 1) `stone_lichen`: đá granite xám bạc Kyoto phong hóa (sáng sạch hơn để bắp rễ rêu tối nổi bật rõ như concept gốc)
    rf_luma = np.mean(rf_d, axis=2, keepdims=True)
    rf_grey = (rf_d * 0.18 + rf_luma * 0.82) * np.array([1.18, 1.20, 1.17], dtype=np.float32).reshape((1, 1, 3))
    moss_mask = np.clip((mr_d[:, :, 1:2] - np.maximum(mr_d[:, :, 0:1], mr_d[:, :, 2:3]) * 0.96) / 0.065, 0.0, 1.0)
    # Quầng đá ẩm sẫm tự nhiên 3px bao quanh từng cụm rêu nhỏ trên mặt đá
    halo = moss_mask.copy()
    for shift in (-2, -1, 1, 2):
        halo = np.maximum(halo, np.roll(moss_mask, shift, axis=0))
        halo = np.maximum(halo, np.roll(moss_mask, shift, axis=1))
    damp_rim = np.clip(halo - moss_mask, 0.0, 1.0)

    mr_luma = np.mean(mr_d, axis=2, keepdims=True)
    mr_pale = (mr_d * 0.35 + mr_luma * 0.65) * np.array([1.14, 1.15, 1.12], dtype=np.float32).reshape((1, 1, 3))
    stone_base = mr_pale * 0.52 + rf_grey * 0.48
    moss_toned = mr_d * np.array([0.74, 0.94, 0.44], dtype=np.float32).reshape((1, 1, 3))
    sl_col = stone_base * (1.0 - moss_mask * 0.85) + moss_toned * (moss_mask * 0.85)
    sl_col *= (1.0 - 0.24 * damp_rim)
    sl_ao = np.clip(mr_ao * 0.60 + rf_ao * 0.40, 0.0, 1.0)
    sl_col = np.clip(sl_col * (0.42 + 0.68 * sl_ao), 0.0, 1.0)
    sl_rough = np.clip((mr_r * 0.6 + rf_r * 0.4) * (1.0 - moss_mask) + 0.94 * moss_mask, 0.16, 0.98)
    sl_orm = np.concatenate([sl_ao, sl_rough, np.zeros_like(sl_rough)], axis=2)
    sl_nor = mr_n * 0.55 + rf_n * 0.45
    sl_nor_len = np.maximum(1e-5, np.linalg.norm(sl_nor * 2.0 - 1.0, axis=2, keepdims=True))
    sl_nor = ((sl_nor * 2.0 - 1.0) / sl_nor_len) * 0.5 + 0.5

    mat_stone = kit.make_principled_gltf_material(
        "KY3_stone_lichen",
        kit.save_np_img(sl_col, kit.BAKED_DIR / "KY3_stone_lichen_basecolor.jpg", is_data=False),
        kit.save_np_img(sl_orm, kit.BAKED_DIR / "KY3_stone_lichen_orm.jpg", is_data=True),
        kit.save_np_img(sl_nor, kit.BAKED_DIR / "KY3_stone_lichen_normal.jpg", is_data=True),
        normal_strength=1.75,
    )

    # 2) `moss_velvet`: thảm rêu nhung thật đa sắc độ (xanh rừng trầm + ngọn vàng ô-liu + chân nâu mùn đất, 0 bệt màu sơn)
    mv_raw = ag_d * 0.72 + mr_d * 0.28
    mv_mean = np.mean(mv_raw, axis=(0, 1), keepdims=True)
    mv_col = (mv_raw - mv_mean) * 1.28 + mv_mean
    mv_col *= np.array([0.56, 0.76, 0.42], dtype=np.float32).reshape((1, 1, 3))
    mv_ao = np.clip(ag_ao * 0.68 + mr_ao * 0.32, 0.0, 1.0)
    mv_col = np.clip(mv_col * (0.30 + 0.70 * mv_ao), 0.0, 1.0)
    mv_rough = np.clip(ag_r * 0.7 + 0.28, 0.86, 0.98)
    mv_orm = np.concatenate([mv_ao, mv_rough, np.zeros_like(mv_rough)], axis=2)
    mv_nor = ag_n * 0.68 + mr_n * 0.32
    mv_nor_len = np.maximum(1e-5, np.linalg.norm(mv_nor * 2.0 - 1.0, axis=2, keepdims=True))
    mv_nor = ((mv_nor * 2.0 - 1.0) / mv_nor_len) * 0.5 + 0.5

    mat_moss = kit.make_principled_gltf_material(
        "KY3_moss_velvet",
        kit.save_np_img(mv_col, kit.BAKED_DIR / "KY3_moss_velvet_basecolor.jpg", is_data=False),
        kit.save_np_img(mv_orm, kit.BAKED_DIR / "KY3_moss_velvet_orm.jpg", is_data=True),
        kit.save_np_img(mv_nor, kit.BAKED_DIR / "KY3_moss_velvet_normal.jpg", is_data=True),
        normal_strength=1.65,
    )

    # 3) `stone_lush_moss`: đá núi ẩm rêu dày tự nhiên theo đúng khe nứt ảnh quét quang trắc (1 vật liệu liền mạch/hòn đá, 0 sơn đa giác)
    colony_mask = np.clip((mr_d[:, :, 1:2] - np.maximum(mr_d[:, :, 0:1], mr_d[:, :, 2:3]) * 0.86) / 0.075 + (1.0 - mr_ao) * 0.45, 0.0, 1.0)
    colony_mask = colony_mask * colony_mask * (3.0 - 2.0 * colony_mask)
    lm_col = sl_col * (1.0 - 0.78 * colony_mask) + mv_col * (0.78 * colony_mask)
    lm_rough = np.clip(sl_rough * (1.0 - colony_mask) + 0.96 * colony_mask, 0.14, 0.98)
    lm_ao = np.clip(sl_ao * (1.0 - 0.35 * colony_mask) + mv_ao * (0.35 * colony_mask), 0.0, 1.0)
    lm_orm = np.concatenate([lm_ao, lm_rough, np.zeros_like(lm_rough)], axis=2)
    lm_nor = sl_nor * (1.0 - 0.65 * colony_mask) + mv_nor * (0.65 * colony_mask)
    lm_nor_len = np.maximum(1e-5, np.linalg.norm(lm_nor * 2.0 - 1.0, axis=2, keepdims=True))
    lm_nor = ((lm_nor * 2.0 - 1.0) / lm_nor_len) * 0.5 + 0.5

    mat_lush = kit.make_principled_gltf_material(
        "KY3_stone_lush_moss",
        kit.save_np_img(lm_col, kit.BAKED_DIR / "KY3_stone_lush_moss_basecolor.jpg", is_data=False),
        kit.save_np_img(lm_orm, kit.BAKED_DIR / "KY3_stone_lush_moss_orm.jpg", is_data=True),
        kit.save_np_img(lm_nor, kit.BAKED_DIR / "KY3_stone_lush_moss_normal.jpg", is_data=True),
        normal_strength=1.60,
    )

    # 4) `trunk_bark` & `trunk_moss_bark`: vỏ cây phong cổ thụ xám tro – nâu bạc có rãnh nứt sâu tương phản cao + rêu vàng ô-liu leo cổ rễ khớp concept gốc!
    t_bk = kit.POLY_DIR / "textures" / "bark_brown_02"
    bk_d = kit.load_img_np(t_bk / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    bk_ao = kit.load_img_np(t_bk / "AO_2k.jpg", res, is_data=True)[:, :, :1]
    bk_r = kit.load_img_np(t_bk / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    bk_n = kit.load_img_np(t_bk / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    bk_luma = np.mean(bk_d, axis=2, keepdims=True)
    # Tăng tương phản sớ vỏ dọc (gờ vỏ xám bạc sáng hơn, khe nứt sâu tối rõ) để vỏ cây gân guốc sống động như ảnh gốc
    bk_hi = np.clip((bk_luma - np.mean(bk_luma)) * 1.85 + 0.52, 0.08, 1.0)
    bk_weathered = (bk_d * 0.34 + bk_hi * 0.66) * np.array([0.48, 0.45, 0.39], dtype=np.float32).reshape((1, 1, 3))
    tb_col = np.clip((bk_weathered * 0.86 + rf_grey * 0.14) * (0.18 + 0.88 * (bk_ao ** 1.25)), 0.0, 1.0)
    tb_rough = np.clip(bk_r * 0.82 + 0.16, 0.78, 0.98)
    tb_orm = np.concatenate([bk_ao, tb_rough, np.zeros_like(tb_rough)], axis=2)
    mat_trunk_bark = kit.make_principled_gltf_material(
        "KY3_trunk_bark",
        kit.save_np_img(tb_col, kit.BAKED_DIR / "KY3_trunk_bark_basecolor.jpg", is_data=False),
        kit.save_np_img(tb_orm, kit.BAKED_DIR / "KY3_trunk_bark_orm.jpg", is_data=True),
        kit.save_np_img(bk_n, kit.BAKED_DIR / "KY3_trunk_bark_normal.jpg", is_data=True),
        normal_strength=2.35,
    )

    # Rêu vàng ô-liu cổ thụ bám lên phần cổ thân & bộ rễ xoắn ôm đá (chuyển sắc êm tự nhiên với vỏ cây phía trên)
    tmb_mask = np.clip(colony_mask * 0.78 + (1.0 - bk_ao) * 0.22, 0.0, 1.0)
    olive_moss = mv_col * np.array([1.22, 1.18, 0.76], dtype=np.float32).reshape((1, 1, 3))
    tmb_col = np.clip(tb_col * (1.0 - 0.56 * tmb_mask) + olive_moss * (0.56 * tmb_mask), 0.0, 1.0)
    tmb_rough = np.clip(tb_rough * (1.0 - tmb_mask) + 0.95 * tmb_mask, 0.76, 0.98)
    tmb_ao = np.clip(bk_ao * 0.7 + mv_ao * 0.3, 0.0, 1.0)
    tmb_orm = np.concatenate([tmb_ao, tmb_rough, np.zeros_like(tmb_rough)], axis=2)
    tmb_nor = bk_n * 0.68 + mv_nor * 0.32
    tmb_nor_len = np.maximum(1e-5, np.linalg.norm(tmb_nor * 2.0 - 1.0, axis=2, keepdims=True))
    tmb_nor = ((tmb_nor * 2.0 - 1.0) / tmb_nor_len) * 0.5 + 0.5
    mat_trunk_moss = kit.make_principled_gltf_material(
        "KY3_trunk_moss_bark",
        kit.save_np_img(tmb_col, kit.BAKED_DIR / "KY3_trunk_moss_bark_basecolor.jpg", is_data=False),
        kit.save_np_img(tmb_orm, kit.BAKED_DIR / "KY3_trunk_moss_bark_orm.jpg", is_data=True),
        kit.save_np_img(tmb_nor, kit.BAKED_DIR / "KY3_trunk_moss_bark_normal.jpg", is_data=True),
        normal_strength=2.25,
    )
    mat_momiji_sprig = _build_momiji_sprig_material()
    return {
        "stone_lichen": mat_stone,
        "moss_velvet": mat_moss,
        "stone_lush_moss": mat_lush,
        "trunk_bark": mat_trunk_bark,
        "trunk_moss_bark": mat_trunk_moss,
        "momiji_sprig": mat_momiji_sprig,
    }


def _build_momiji_sprig_material(res: int = 1536) -> bpy.types.Material:
    """Nướng Atlas 2×2 (4 ô sắc độ thu Kyoto: 0=Đỏ Ruby thẫm bóng râm, 1=Đỏ Son tươi, 2=Đỏ Cam rực, 3=Vàng Cam nắng hổ phách)
    với lá Phong Đỏ Nhật Bản 7 thùy răng cưa cực sắc nét cắt Alpha, tạo chiều sâu màu sắc sống động như ảnh gốc."""
    import numpy as np

    rng = np.random.default_rng(709)
    img = np.zeros((res, res, 4), dtype=np.float32)
    half = res // 2

    def _draw_twig(tile_ox, tile_oy, p0, p1, r_px, col):
        x0, y0 = tile_ox + p0[0] * half, tile_oy + p0[1] * half
        x1, y1 = tile_ox + p1[0] * half, tile_oy + p1[1] * half
        xmin = max(tile_ox, int(min(x0, x1) - r_px - 2))
        xmax = min(tile_ox + half, int(max(x0, x1) + r_px + 3))
        ymin = max(tile_oy, int(min(y0, y1) - r_px - 2))
        ymax = min(tile_oy + half, int(max(y0, y1) + r_px + 3))
        if xmax <= xmin or ymax <= ymin:
            return
        yy, xx = np.mgrid[ymin:ymax, xmin:xmax]
        dx, dy = x1 - x0, y1 - y0
        l2 = max(1e-5, dx * dx + dy * dy)
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / l2, 0.0, 1.0)
        dist = np.hypot(xx - (x0 + t * dx), yy - (y0 + t * dy))
        m = dist <= r_px
        if np.any(m):
            img[ymin:ymax, xmin:xmax, :3][m] = col
            img[ymin:ymax, xmin:xmax, 3][m] = 1.0

    def _draw_momiji_leaf(tile_ox, tile_oy, cx_u, cy_v, scale_u, angle, base_col, tip_col):
        cx, cy = tile_ox + cx_u * half, tile_oy + cy_v * half
        rad_px = scale_u * half * 1.15
        xmin = max(tile_ox, int(cx - rad_px))
        xmax = min(tile_ox + half, int(cx + rad_px + 1))
        ymin = max(tile_oy, int(cy - rad_px))
        ymax = min(tile_oy + half, int(cy + rad_px + 1))
        if xmax <= xmin or ymax <= ymin:
            return
        yy, xx = np.mgrid[ymin:ymax, xmin:xmax]
        dx = (xx - cx) / (scale_u * half)
        dy = (yy - cy) / (scale_u * half)
        ca, sa = math.cos(-angle), math.sin(-angle)
        lx = dx * ca - dy * sa
        ly = dx * sa + dy * ca

        r = np.hypot(lx, ly)
        th = np.arctan2(lx, ly)

        lobes = [
            (0.00, 1.00, 0.165),
            (-0.55, 0.88, 0.155),
            (0.55, 0.88, 0.155),
            (-1.12, 0.70, 0.145),
            (1.12, 0.70, 0.145),
            (-1.70, 0.48, 0.132),
            (1.70, 0.48, 0.132),
        ]
        rmax = np.full_like(th, 0.11)
        vein = np.zeros_like(th)
        for la, ll, lw in lobes:
            d = np.abs(th - la)
            lobe_r = ll * np.exp(-((d / lw) ** 2.30))
            serr = 1.0 + 0.08 * np.sin(r * 24.0 + d * 12.0) * np.clip((r - 0.18) / 0.45, 0.0, 1.0)
            rmax = np.maximum(rmax, lobe_r * serr)
            vein = np.maximum(vein, np.exp(-((d / 0.025) ** 2.0)) * (r < ll * 0.90))

        rmax = np.maximum(rmax, 0.18 * (np.abs(th) < 2.25))
        inside = r <= rmax
        if not np.any(inside):
            return

        u_r = np.clip(r / np.maximum(0.15, rmax), 0.0, 1.0)
        edge_warm = np.clip((u_r - 0.30) / 0.70, 0.0, 1.0)
        leaf_rgb = (
            base_col[None, None, :] * (1.0 - edge_warm[..., None])
            + tip_col[None, None, :] * edge_warm[..., None]
        )
        leaf_rgb = np.clip(leaf_rgb * (1.0 - 0.18 * vein[..., None]), 0.0, 1.0)

        sub = img[ymin:ymax, xmin:xmax]
        sub[..., :3][inside] = leaf_rgb[inside]
        sub[..., 3][inside] = 1.0

    # 4 ô màu thu Kyoto khớp 1:1 ảnh gốc (0: Ruby bóng râm | 1: Đỏ Son tươi | 2: Đỏ Cam lửa | 3: Vàng Cam hổ phách nắng rọi)
    tile_palettes = [
        # Tile 0 (u: 0..0.5, v: 0..0.5): Đỏ rượu ruby thẫm ở gầm tán & lõi trong
        [
            (np.array([0.24, 0.012, 0.014], dtype=np.float32), np.array([0.54, 0.036, 0.020], dtype=np.float32)),
            (np.array([0.34, 0.018, 0.016], dtype=np.float32), np.array([0.68, 0.062, 0.024], dtype=np.float32)),
        ],
        # Tile 1 (u: 0.5..1, v: 0..0.5): Đỏ son tươi rực rỡ (chủ đạo đỉnh & sườn tán)
        [
            (np.array([0.48, 0.024, 0.016], dtype=np.float32), np.array([0.88, 0.10, 0.026], dtype=np.float32)),
            (np.array([0.62, 0.042, 0.018], dtype=np.float32), np.array([0.96, 0.18, 0.034], dtype=np.float32)),
        ],
        # Tile 2 (u: 0..0.5, v: 0.5..1): Đỏ cam lửa rực bắt nắng chiều
        [
            (np.array([0.62, 0.055, 0.018], dtype=np.float32), np.array([0.98, 0.28, 0.042], dtype=np.float32)),
            (np.array([0.74, 0.095, 0.022], dtype=np.float32), np.array([1.00, 0.38, 0.058], dtype=np.float32)),
        ],
        # Tile 3 (u: 0.5..1, v: 0.5..1): Đỏ cam san hô rọi nắng (rực rỡ ấm áp nhưng vẫn giữ trọn sắc ĐỎ phong thu Kyoto!)
        [
            (np.array([0.72, 0.085, 0.020], dtype=np.float32), np.array([1.00, 0.34, 0.052], dtype=np.float32)),
            (np.array([0.82, 0.14, 0.026], dtype=np.float32), np.array([1.00, 0.44, 0.072], dtype=np.float32)),
        ],
    ]

    leaf_specs = [
        (0.50, 0.85, 0.170, 0.00), (0.32, 0.80, 0.162, -0.50), (0.68, 0.80, 0.162, 0.50),
        (0.18, 0.66, 0.165, -0.92), (0.82, 0.66, 0.165, 0.92), (0.36, 0.68, 0.160, -0.32),
        (0.64, 0.68, 0.160, 0.32), (0.50, 0.64, 0.168, 0.05), (0.20, 0.46, 0.162, -1.06),
        (0.80, 0.46, 0.162, 1.06), (0.38, 0.48, 0.158, -0.42), (0.62, 0.48, 0.158, 0.42),
        (0.50, 0.44, 0.160, -0.05), (0.26, 0.30, 0.152, -1.22), (0.74, 0.30, 0.152, 1.22),
        (0.42, 0.28, 0.146, -0.30), (0.58, 0.28, 0.146, 0.30), (0.14, 0.56, 0.144, -1.28),
        (0.86, 0.56, 0.144, 1.28), (0.40, 0.89, 0.142, -0.22), (0.60, 0.89, 0.142, 0.22),
        (0.50, 0.18, 0.136, 0.02), (0.44, 0.56, 0.155, -0.18), (0.56, 0.56, 0.155, 0.18),
        (0.30, 0.56, 0.148, -0.72), (0.70, 0.56, 0.148, 0.72), (0.45, 0.75, 0.152, -0.12),
        (0.55, 0.75, 0.152, 0.12),
    ]
    twig_col = np.array([0.11, 0.052, 0.036], dtype=np.float32)

    for t_idx, pal in enumerate(tile_palettes):
        ox = (t_idx % 2) * half
        oy = (t_idx // 2) * half
        _draw_twig(ox, oy, (0.50, 0.05), (0.50, 0.86), half * 0.0085, twig_col)
        for p0, p1 in [
            ((0.50, 0.24), (0.20, 0.44)), ((0.50, 0.28), (0.80, 0.46)),
            ((0.50, 0.48), (0.16, 0.68)), ((0.50, 0.52), (0.84, 0.70)),
            ((0.50, 0.68), (0.28, 0.88)), ((0.50, 0.70), (0.72, 0.89)),
        ]:
            _draw_twig(ox, oy, p0, p1, half * 0.005, twig_col)
        for idx, (cu, cv, sc, ang) in enumerate(leaf_specs):
            bcol, tcol = pal[idx % len(pal)]
            jit = float(rng.uniform(0.90, 1.12))
            _draw_momiji_leaf(
                ox, oy,
                cu + float(rng.uniform(-0.020, 0.020)),
                cv + float(rng.uniform(-0.020, 0.020)),
                sc * float(rng.uniform(0.92, 1.12)),
                ang + float(rng.uniform(-0.18, 0.18)),
                np.clip(bcol * jit, 0.0, 1.0),
                np.clip(tcol * jit, 0.0, 1.0),
            )
        # Pre-bleed sạch biên alpha riêng trong từng ô 1/4 để không bao giờ lem màu giữa 4 ô
        tile_sub = img[oy:oy + half, ox:ox + half]
        a_m = tile_sub[..., 3] > 0.5
        if np.any(a_m):
            tile_sub[..., :3][~a_m] = tile_sub[..., :3][a_m].mean(axis=0)

    out_path = kit.BAKED_DIR / "KY3_momiji_sprig_basecolor.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im = bpy.data.images.new(out_path.name, width=res, height=res, alpha=True, float_buffer=False)
    srgb = np.empty_like(img)
    srgb[..., :3] = np.where(
        img[..., :3] <= 0.0031308,
        img[..., :3] * 12.92,
        1.055 * np.power(np.maximum(img[..., :3], 0.0), 1.0 / 2.4) - 0.055,
    )
    srgb[..., 3] = img[..., 3]
    im.pixels.foreach_set(np.clip(srgb, 0.0, 1.0).ravel())
    im.filepath_raw = str(out_path)
    im.file_format = "PNG"
    im.save()
    im.colorspace_settings.name = "sRGB"
    im.pack()

    mat = bpy.data.materials.new("KY3_momiji_sprig")
    mat.use_nodes = True
    mat.surface_render_method = "DITHERED"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.80
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.16
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.12

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = im
    tex.interpolation = "Linear"
    tex.extension = "CLIP"

    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.45

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def glassy(m, weight):
    """Mặt cắt nước trong như kính: bật transmission (glTF KHR_materials_transmission + ior 1,33)."""
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Transmission Weight"].default_value = weight
    bsdf.inputs["IOR"].default_value = 1.33
    return m


# ---------------- tiện ích hình học ----------------

def nz(x, y, s=0.0):
    """Nhiễu mượt [-1, 1] rẻ tiền (tổng sin) cho mép cắt, gò, mép rêu."""
    return (math.sin(x * 1.7 + s) * math.cos(y * 1.3 - s * 0.7) + 0.5 * math.sin(x * 3.9 - y * 2.7 + s * 2.1)
            + 0.25 * math.sin(x * 7.3 + y * 6.1 + s)) / 1.75


class Geo:
    """Gom nhiều khối vào một bmesh, mỗi mặt mang chỉ số vật liệu theo tên."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats: list[str] = []

    def mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def face(self, verts, mat):
        f = self.bm.faces.new(verts)
        f.material_index = self.mi(mat)
        return f

    def chamfer_box(self, M, a, b, h, c, mat, skew=0.0, jit=None):
        """Hộp vát cạnh nửa kích thước (a, b, h), vát c; skew trượt đỉnh theo X (đá đa giác); jit lệch góc."""
        c = min(c, a * 0.45, b * 0.45, h * 0.45)
        V = {}
        for i in (-1, 1):
            for j in (-1, 1):
                for k in (-1, 1):
                    d = jit((i, j, k)) if jit else Vector((0, 0, 0))
                    sh = skew * k
                    for ax, p in (("x", (i * a, j * (b - c), k * (h - c))), ("y", (i * (a - c), j * b, k * (h - c))),
                                  ("z", (i * (a - c), j * (b - c), k * h))):
                        V[(i, j, k, ax)] = self.bm.verts.new(M @ (Vector(p) + d + Vector((sh, 0, 0))))
        q = lambda *ks: self.face([V[k] for k in ks], mat)  # noqa: E731
        for i in (-1, 1):
            q((i, -1, -1, "x"), (i, 1, -1, "x"), (i, 1, 1, "x"), (i, -1, 1, "x"))
        for j in (-1, 1):
            q((-1, j, -1, "y"), (1, j, -1, "y"), (1, j, 1, "y"), (-1, j, 1, "y"))
        for k in (-1, 1):
            q((-1, -1, k, "z"), (1, -1, k, "z"), (1, 1, k, "z"), (-1, 1, k, "z"))
        if c > 1e-4:
            for j in (-1, 1):
                for k in (-1, 1):
                    q((-1, j, k, "y"), (1, j, k, "y"), (1, j, k, "z"), (-1, j, k, "z"))
            for i in (-1, 1):
                for k in (-1, 1):
                    q((i, -1, k, "x"), (i, 1, k, "x"), (i, 1, k, "z"), (i, -1, k, "z"))
            for i in (-1, 1):
                for j in (-1, 1):
                    q((i, j, -1, "x"), (i, j, 1, "x"), (i, j, 1, "y"), (i, j, -1, "y"))
            for i in (-1, 1):
                for j in (-1, 1):
                    for k in (-1, 1):
                        q((i, j, k, "x"), (i, j, k, "y"), (i, j, k, "z"))

    def box(self, center, size, mat, rz=0.0, c=0.0, M=None):
        T = (M or Matrix()) @ Matrix.Translation(Vector(center)) @ Matrix.Rotation(rz, 4, "Z")
        if c > 0:
            self.chamfer_box(T, size[0] / 2, size[1] / 2, size[2] / 2, c, mat)
            return
        vs = [self.bm.verts.new(T @ Vector((sx * size[0] / 2, sy * size[1] / 2, sz * size[2] / 2)))
              for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.face([vs[i] for i in f], mat)

    def beam(self, a, b, w, h, mat, up=None):
        """Dầm tiết diện w×h từ a tới b (tâm tiết diện trên đường a→b)."""
        a, b = Vector(a), Vector(b)
        t = (b - a)
        if t.length < 1e-6:
            return
        t.normalize()
        up = Vector(up) if up is not None else Vector((0, 0, 1))
        s = t.cross(up)
        if s.length < 1e-6:
            s = t.cross(Vector((1, 0, 0)))
        s.normalize()
        u = s.cross(t).normalized()
        cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ra = [self.bm.verts.new(a + s * (x * w / 2) + u * (y * h / 2)) for x, y in cs]
        rb = [self.bm.verts.new(b + s * (x * w / 2) + u * (y * h / 2)) for x, y in cs]
        self.face(list(reversed(ra)), mat)
        self.face(rb, mat)
        for k in range(4):
            self.face([ra[k], ra[(k + 1) % 4], rb[(k + 1) % 4], rb[k]], mat)

    def lathe(self, M, profile, seg, mat, cap=True):
        rings = []
        for r, z in profile:
            rings.append([self.bm.verts.new(M @ Vector((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)))
                          for k in range(seg)])
        for ra, rb in zip(rings, rings[1:]):
            for k in range(seg):
                kn = (k + 1) % seg
                self.face([ra[k], ra[kn], rb[kn], rb[k]], mat)
        if cap:
            self.face(list(reversed(rings[0])), mat)
            self.face(rings[-1], mat)

    def cyl(self, M, r0, r1, z0, z1, seg, mat):
        self.lathe(M, [(r0, z0), (r1, z1)], seg, mat)

    def tube(self, pts, radii, seg, mat, cap=True):
        pts = [Vector(p) for p in pts]
        rings = []
        prev_a = None
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = t.cross(Vector((0, 0, 1)))
            if a.length < 1e-4:
                a = prev_a if prev_a is not None else Vector((1, 0, 0))
            a.normalize()
            prev_a = a
            b = t.cross(a).normalized()
            r = radii[i] if isinstance(radii, (list, tuple)) else radii
            rings.append([self.bm.verts.new(p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * r)
                          for k in range(seg)])
        for ra, rb in zip(rings, rings[1:]):
            for k in range(seg):
                kn = (k + 1) % seg
                self.face([ra[k], ra[kn], rb[kn], rb[k]], mat)
        if cap:
            self.face(list(reversed(rings[0])), mat)
            self.face(rings[-1], mat)

    def prism(self, poly, z0, z1, mat, top_mat=None, side_mat=None, step=0.0, rough=None, cut_mat=None):
        """Lăng trụ đứng trên đa giác XY (CCW). z0/z1 là số hoặc hàm (x, y) → z.
        step > 0: chia cạnh mỗi `step` m; rough(x, y, nx, ny) → độ lệch ngang mép cắt (chỉ cạnh nằm trên mép sa bàn);
        cut_mat: vật liệu riêng cho mặt bên nằm trên mép sa bàn."""
        f0 = z0 if callable(z0) else (lambda x, y, z=z0: z)
        f1 = z1 if callable(z1) else (lambda x, y, z=z1: z)
        pts = []
        n = len(poly)
        for i in range(n):
            ax, ay = poly[i]
            bx, by = poly[(i + 1) % n]
            L = math.hypot(bx - ax, by - ay)
            k = max(1, int(L / step)) if step > 0 else 1
            edge = (
                abs(ax - bx) < 1e-6 and abs(abs(ax) - HALF) < 1e-6
                or abs(ay - by) < 1e-6 and (abs(ay + HALF) < 1e-6 or abs(ay - Y_BACK) < 1e-6)
            )
            nx, ny = (by - ay) / L, -(bx - ax) / L
            for j in range(k):
                t = j / k
                pts.append((ax + (bx - ax) * t, ay + (by - ay) * t, nx, ny, edge))
        rows = 3 if rough else 1
        rings = []
        for r in range(rows + 1):
            ring = []
            for x, y, nx, ny, edge in pts:
                za, zb = f0(x, y), f1(x, y)
                z = za + (zb - za) * r / rows
                off = rough(x, y + z * 0.37, nx, ny) if (rough and edge) else 0.0
                ring.append(self.bm.verts.new((x + nx * off, y + ny * off, z)))
            rings.append(ring)
        self.face(list(reversed(rings[0])), mat)
        self.face(rings[-1], top_mat or mat)
        for ra, rb in zip(rings, rings[1:]):
            for i in range(len(pts)):
                j = (i + 1) % len(pts)
                self.face([ra[i], ra[j], rb[j], rb[i]], cut_mat if (cut_mat and pts[i][4]) else (side_mat or mat))

    def heightfield(self, x0, y0, x1, y1, nx, ny, zf, mat, skirt_z=None):
        """Lưới cao độ z = zf(x, y) trên chữ nhật, kèm váy xuống skirt_z (đóng kín 4 cạnh)."""
        g = [[self.bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, zf(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)))
              for i in range(nx + 1)] for j in range(ny + 1)]
        for j in range(ny):
            for i in range(nx):
                self.face([g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]], mat)
        if skirt_z is not None:
            border = [g[0][i] for i in range(nx + 1)] + [g[j][nx] for j in range(1, ny + 1)] + \
                     [g[ny][i] for i in range(nx - 1, -1, -1)] + [g[j][0] for j in range(ny - 1, 0, -1)]
            low = [self.bm.verts.new((v.co.x, v.co.y, skirt_z)) for v in border]
            for k in range(len(border)):
                kn = (k + 1) % len(border)
                self.face([border[k], low[k], low[kn], border[kn]], mat)
            self.face(low, mat)

    def build(self, ctx, name, parent, uv=0.45, smooth=False, location=(0, 0, 0), rz=0.0):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(ctx.mats[m])
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        uv_box(me, uv)
        ob = bpy.data.objects.new(name, me)
        ob.rotation_mode = "XYZ"
        ob.location = location
        ob.rotation_euler = (0, 0, rz)
        ctx.scene.collection.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        return ob


def uv_box(me, scale):
    """UV chiếu hộp theo pháp tuyến, giữ nguyên chỉ số vật liệu."""
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                uv[li].uv = (v.x * scale, v.y * scale)
            elif ax >= ay:
                uv[li].uv = (v.y * scale, v.z * scale)
            else:
                uv[li].uv = (v.x * scale, v.z * scale)


def group(ctx, name, parent=None, location=(0, 0, 0), rz=0.0):
    e = kit.create_part_empty(ctx.scene, name)
    e.rotation_mode = "XYZ"
    e.location = location
    e.rotation_euler = (0, 0, rz)
    if parent is not None:
        e.parent = parent
    return e


def face_camera_rz(x, y):
    """Góc quay Z để mặt trước (−Y cục bộ) nhìn về camera hero."""
    d = HERO_CAM - Vector((x, y, 0))
    return math.atan2(d.x, -d.y)


def ground_z(ctx, x, y, default=Z_COURT):
    if ctx._bvh is None:
        verts, polys = [], []
        for ob in ctx.ground:
            me = ob.data
            mw = ob.matrix_world
            base = len(verts)
            verts += [mw @ v.co for v in me.vertices]
            polys += [[base + i for i in p.vertices] for p in me.polygons]
        ctx._bvh = BVHTree.FromPolygons(verts, polys) if verts else None
    if ctx._bvh is None:
        return default
    hit = ctx._bvh.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else default


def add_ground(ctx, *objs):
    bpy.context.view_layer.update()
    ctx.ground += list(objs)
    ctx._bvh = None


# ---------------- tường đá xếp ----------------

def stone_wall(G, rng, p0, p1, zb, zt, style="poly", out=+1, batter=BATTER, thick=0.7, moss=0.35, mat=("stone", "stone_moss")):
    """Đá xếp dọc đường chân p0→p1. zb/zt: hàm s (m dọc tường) → cao độ chân/đỉnh. out=+1: mặt ngoài bên phải hướng đi.
    style 'poly' = đá đa giác (uchikomi/nozura), 'rect' = khối chữ nhật (kirikomi-hagi)."""
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0))
    u = (p1 - p0)
    L = u.length
    u.normalize()
    n_out = Vector((u.y, -u.x, 0)) * out
    n_in = -n_out
    upv = (Vector((0, 0, 1)) + n_in * batter).normalized()
    dep = (n_in - Vector((0, 0, 1)) * batter).normalized()
    samples = [i * L / 20 for i in range(21)]
    z = min(zb(s) for s in samples)
    zmax = max(zt(s) for s in samples)
    while z < zmax - 0.05:
        hrow = rng.uniform(0.36, 0.62) if style == "poly" else rng.uniform(0.46, 0.56)
        s = -rng.uniform(0.0, 0.6)
        while s < L:
            w = rng.uniform(0.45, 1.05) if style == "poly" else rng.uniform(0.9, 1.45)
            s0, s1 = max(s, 0.0), min(s + w, L)
            s += w
            if s1 - s0 < 0.18:
                continue
            sm = (s0 + s1) / 2
            zb_, zt_ = zb(sm), zt(sm)
            z0, z1 = max(z, zb_ - 0.25), min(z + hrow, zt_)
            if z1 - z0 < 0.14 or z1 <= zb_:
                continue
            zc = (z0 + z1) / 2
            gap = 0.06 if style == "poly" else 0.045
            a, h, b = (s1 - s0 - gap) / 2, (z1 - z0 - gap) / 2, thick / 2
            proud = rng.uniform(0.0, 0.07 if style == "poly" else 0.03)
            c = p0 + u * sm + n_in * (batter * (zc - zb_) + b - proud) + Vector((0, 0, zc))
            M = Matrix(((u.x, dep.x, upv.x, c.x), (u.y, dep.y, upv.y, c.y), (u.z, dep.z, upv.z, c.z), (0, 0, 0, 1)))
            m = mat[1] if rng.random() < moss + (1 - moss) * max(0.0, (zc - (zt_ - 1.3)) / 1.3) * 0.8 else mat[0]
            if style == "poly":
                jit = lambda key, r=rng: Vector((r.uniform(-0.04, 0.04), r.uniform(-0.03, 0.03), r.uniform(-0.03, 0.03)))  # noqa: E731
                G.chamfer_box(M, a, b, h, rng.uniform(0.05, 0.09), m, skew=rng.uniform(-0.09, 0.09), jit=jit)
            else:
                G.chamfer_box(M, a, b, h, 0.035, m)
        z += hrow


def moss_cap(G, p0, p1, z_fn, out=+1, width=0.9, seed=0.0, inset0=0.0):
    """Dải rêu phủ mép đỉnh tường, mép ngoài lượn sóng."""
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0))
    u = p1 - p0
    L = u.length
    u.normalize()
    n_in = -Vector((u.y, -u.x, 0)) * out
    k = max(2, int(L / 0.4))
    outer, inner = [], []
    for i in range(k + 1):
        s = L * i / k
        z = z_fn(s) + 0.04
        o = inset0 - 0.05 - 0.12 * (0.5 + 0.5 * nz(s, seed, seed))
        outer.append(G.bm.verts.new(p0 + u * s + n_in * o + Vector((0, 0, z - 0.08))))
        inner.append(G.bm.verts.new(p0 + u * s + n_in * (inset0 + width) + Vector((0, 0, z))))
    for i in range(k):
        G.face([outer[i], outer[i + 1], inner[i + 1], inner[i]], "moss")


# ---------------- 1. nền: lớp đất cắt, sân, tường kè, cầu thang, lát đá ----------------

def strata_noise(k):
    return lambda x, y: 0.38 * nz(x * 0.45, y * 0.45, k * 1.9)


def rake_gravel(ctx, parent):
    """A7: vân cào trên sỏi sân trên — gờ tam giác thấp song song trục X, 3 vòng đồng tâm ôm gọn quanh chōzuya và gốc cây phong."""
    rings = ((CHOZUYA_C, 2.2), (MAPLE_BASE_C, 2.76))
    # Chừa đá rải quanh gốc phong (đã bỏ lầu chuông nhỏ & dời rừng trúc ra sau núi)
    other = []

    def free(x, y, holes):
        if y < -7.0 + (x + 4.6) * 2.5 / 14.1 + 0.7 or x > 9.5 + (y + 4.5) * 1.3 / 18.5 - 1.02 or y > Y_BACK - 0.5:
            return False                                                    # chân tường W3 / W4, mép sau
        if x < (1.2 if -2.4 < y < 4.0 else -0.6) or abs(y - 0.7) < 0.95 or (y > HILL_Y0 - 0.3 and x < 1.8):
            return False                                                    # hiên bái điện, lối đá, chân đồi sau
        return all(math.hypot(x - c[0], y - c[1]) > r for c, r in holes)

    G = Geo()

    def ridge(pts):
        rows = []
        for x, y, tx, ty in pts:
            nx, ny = -ty * 0.06, tx * 0.06
            rows.append([G.bm.verts.new((x + nx, y + ny, Z_COURT - 0.005)), G.bm.verts.new((x, y, Z_COURT + 0.035)),
                         G.bm.verts.new((x - nx, y - ny, Z_COURT - 0.005))])
        for a, b in zip(rows, rows[1:]):
            G.face([a[0], b[0], b[1], a[1]], "gravel")
            G.face([a[1], b[1], b[2], a[2]], "gravel")

    def runs(pts, ok):
        cur = []
        for p, k in zip(pts + [None], ok + [False]):
            if k:
                cur.append(p)
                continue
            if len(cur) >= 3:
                ridge(cur)
            cur = []

    line_holes = [(c, r + 1.05) for c, r in rings] + other
    y = -4.6
    while y < Y_BACK - 0.5:
        pts = [(-0.6 + 0.25 * i, y, 1.0, 0.0) for i in range(47)]
        runs(pts, [free(p[0], p[1], line_holes) for p in pts])
        y += 0.3
    for c, r0 in rings:
        for k in range(3):
            R = r0 + 0.3 + 0.3 * k
            n = int(2 * math.pi * R / 0.25)
            pts = [(c[0] + R * math.cos(2 * math.pi * i / n), c[1] + R * math.sin(2 * math.pi * i / n),
                    -math.sin(2 * math.pi * i / n), math.cos(2 * math.pi * i / n)) for i in range(n + 1)]
            runs(pts, [free(p[0], p[1], other) for p in pts])
    return G.build(ctx, "KY_gravel_rake", parent, uv=0.33)


def build_base(ctx, parent):
    g = group(ctx, "KY_base_grp", parent)
    rng = ctx.rng
    rough = lambda x, y, nx, ny: 0.22 * nz(x * 1.3, y * 1.3, 4.0) + 0.08 * nz(x * 4.1, y * 3.7, 9.0)  # noqa: E731
    sq = [(-HALF, -HALF), (HALF, -HALF), (HALF, Y_BACK), (-HALF, Y_BACK)]
    n1, n2 = strata_noise(1), strata_noise(2)


    def mid_top(x, y):
        """Đỉnh vỉa sét; dưới lòng sông hạ xuống dưới đáy cát (A4: nước → cát sỏi → vỉa đất, không dải cỏ chen giữa)."""
        if abs(x - HALF) < 1e-6:
            d = -1.0
        elif abs(y + HALF) < 1e-6:
            d = 9.0 - x
        elif abs(y - Y_BACK) < 1e-6:
            d = 11.08 - x
        else:
            d = -1.0 if x >= 9.0 - 1e-6 else 99.0
        return min(-0.8 + n2(x, y), Z_BED - 0.45 + 2.0 * max(0.0, d))

    G = Geo()  # vỉa đá sỏi đáy
    G.prism(sq, Z_BOT, lambda x, y: -2.0 + n1(x, y), "soil_gravel", step=0.5, rough=rough)
    G.build(ctx, "KY_geo_soil_base", g, uv=0.35)
    G = Geo()  # vỉa sét giữa
    G.prism(sq, lambda x, y: -2.0 + n1(x, y), mid_top, "soil_clay", step=0.5, rough=rough)
    G.build(ctx, "KY_geo_strata_mid", g, uv=0.35)
    G = Geo()  # vỉa đất đen trên (đất liền) + dưới sông: đất đen mỏng rồi lớp cát sỏi đáy
    G.prism(LAND_POLY, mid_top, Z_EARTH, "soil_top", top_mat="moss", step=0.5, rough=rough)
    G.prism(RIVER_POLY, mid_top, Z_BED - 0.18, "soil_top", step=0.5, rough=rough)
    G.prism(RIVER_POLY, Z_BED - 0.18, Z_BED, "riverbed", step=0.5, rough=rough)
    G.build(ctx, "KY_geo_strata_top", g, uv=0.35)
    G = Geo()  # đá cuội lộ ra ở mặt cắt (vỉa sỏi + sét), 2 mặt nhìn thấy từ hero: −Y và +X
    for _ in range(40):
        side = rng.choice(((0, -1), (1, 0)))
        t = rng.uniform(-13.6, 13.6)
        x, y = (t, -HALF) if side == (0, -1) else (HALF, t)
        z = rng.uniform(Z_BOT + 0.25, -1.0)
        r = rng.uniform(0.18, 0.42) * (1.4 if z < -2.0 else 0.8)
        M = Matrix.Translation((x - side[0] * r * 0.35, y - side[1] * r * 0.35, z)) @ Matrix.Rotation(rng.uniform(0, 3), 4, "Z")
        G.chamfer_box(M, r, r * rng.uniform(0.6, 0.9), r * rng.uniform(0.5, 0.8), r * 0.35, "stone")
    G.build(ctx, "KY_geo_cut_pebbles", g, uv=0.8)

    # khối lõi sân trên (mặt cắt sau = đất sét, nối liền vỉa đất và mặt cắt đồi sau) + sân dưới + bờ dốc trước
    G = Geo()
    G.prism(COURT_CORE, Z_EARTH, Z_COURT, "stone_wall_tex", top_mat="gravel", step=0.0, cut_mat="soil_clay")
    court = G.build(ctx, "KY_upper_court", g, uv=0.33)
    rake_gravel(ctx, g)
    G = Geo()
    G.prism(LOWER_POLY, Z_EARTH, Z_LOWER, "stone_wall_tex", top_mat="moss")
    G.prism([(-4.6, -14.0), (9.0, -14.0), (9.0, -13.3), (-4.6, -13.3)], Z_EARTH,
            lambda x, y: 0.5 + (Z_LOWER - 0.5) * (y + 14.0) / 0.7 + 0.12 * nz(x, y, 2.0), "moss", step=0.4)
    lower = G.build(ctx, "KY_lower_plaza", g, uv=0.4)

    # gò rêu góc trái (dưới trúc) lên 6,8
    def mound(x, y):
        u, v = (x + 14.0) / 4.5, (y + 14.0) / 7.5
        base = Z_COURT + (1.8 * (1 - u) * (1 - v) + 0.6 * u * (1 - v) + 0.1 * u * v + 1.4 * (1 - u) * v)
        edge = min(u, 1 - u, v, 1 - v)
        return base * min(1.0, edge * 6) + Z_COURT * (1 - min(1.0, edge * 6)) + 0.15 * nz(x * 1.5, y * 1.5, 7.0)
    G = Geo()
    G.heightfield(-14.0, -14.0, -9.5, -6.5, 16, 24, mound, "moss", skirt_z=Z_COURT - 0.3)
    left_mound = G.build(ctx, "KY_left_moss_mound", g, uv=0.4, smooth=True)

    # tường kè: W1 đa giác, W2 đa giác, W3 chữ nhật, W4 chữ nhật nhiều rêu, W5 bờ sân dưới
    mz = lambda s: Z_COURT + max(0.0, 1.8 * (1 - s / 5.0))  # noqa: E731  (đỉnh W1 theo gò trái)
    G = Geo()
    stone_wall(G, rng, *W1, lambda s: Z_EARTH, mz, "poly", out=+1, moss=0.42)
    stone_wall(G, rng, *W2, lambda s: 0.5 + 1.5 * min(1.0, s / 0.7), lambda s: Z_COURT, "poly", out=+1, batter=0.08)
    stone_wall(G, rng, *W3, lambda s: Z_LOWER, lambda s: Z_COURT, "rect", out=+1, batter=0.06, moss=0.45)
    stone_wall(G, rng, *W4, lambda s: Z_BED, lambda s: Z_COURT, "rect", out=+1, batter=0.08, moss=0.65)
    stone_wall(G, rng, *W5, lambda s: Z_BED, lambda s: Z_LOWER, "rect", out=+1, batter=0.05, moss=0.5, thick=0.5)
    G.build(ctx, "KY_ashlar_retaining_stones", g, uv=0.5)
    G = Geo()
    moss_cap(G, *W1, mz, out=+1, width=1.0, seed=1.0, inset0=0.5)
    moss_cap(G, *W2, lambda s: Z_COURT, out=+1, width=0.7, seed=2.0, inset0=0.3)
    moss_cap(G, *W3, lambda s: Z_COURT, out=+1, width=0.8, seed=3.0, inset0=0.3)
    moss_cap(G, *W4, lambda s: Z_COURT, out=+1, width=1.1, seed=4.0, inset0=0.45)
    G.build(ctx, "KY_moss_wall_caps", g, uv=0.5)

    # cầu thang 15 bậc đá + 2 má đá (sode-ishigaki) + đá ốp đỉnh má
    G = Geo()
    n = 15
    run = STAIR_X0 - STAIR_X1
    for i in range(n):
        xa = STAIR_X0 - run * i / n
        xb = STAIR_X0 - run * (i + 1) / n - 0.06
        ztop = Z_LOWER + (Z_COURT - Z_LOWER) * (i + 1) / n
        k = rng.choice((2, 3))
        ys = sorted([STAIR_Y0] + [STAIR_Y0 + (STAIR_Y1 - STAIR_Y0) * (j + rng.uniform(-0.15, 0.15)) / k for j in range(1, k)] + [STAIR_Y1])
        for ya, yb in zip(ys, ys[1:]):
            G.box(((xa + xb) / 2, (ya + yb) / 2, (Z_LOWER - 0.2 + ztop) / 2), (abs(xa - xb), yb - ya - 0.03, ztop - Z_LOWER + 0.2),
                  rng.choice(("flag", "flag", "stone")), c=0.04)
    slope = lambda s: Z_LOWER + 3.0 * s / run + 0.45  # noqa: E731
    stone_wall(G, rng, (STAIR_X0 + 0.3, STAIR_Y0 - 0.55), (STAIR_X1, STAIR_Y0 - 0.55), lambda s: Z_LOWER, slope, "poly", out=-1,
               batter=0.0, thick=0.55, moss=0.35)
    stone_wall(G, rng, (STAIR_X1, STAIR_Y1 + 0.55), (STAIR_X0 + 0.3, STAIR_Y1 + 0.55), lambda s: Z_LOWER,
               lambda s: slope(run + 0.3 - s), "poly", out=-1, batter=0.0, thick=0.55, moss=0.35)
    for yc in (STAIR_Y0 - 0.28, STAIR_Y1 + 0.28):
        a, b = Vector((STAIR_X0 + 0.3, yc, Z_LOWER + 0.55)), Vector((STAIR_X1, yc, Z_COURT + 0.5))
        G.beam(a, b, 0.62, 0.22, "stone")
    G.build(ctx, "KY_left_stair_steps", g, uv=0.5)

    # lát đá phiến không đều sân dưới (ishidatami)
    G = Geo()
    y = -13.1
    while y < -5.2:
        hy = rng.uniform(0.42, 0.75)
        x = -4.3 + rng.uniform(0, 0.3)
        while x < 8.7:
            wx = rng.uniform(0.45, 1.0)
            cx, cy = x + wx / 2, y + hy / 2
            x += wx
            if cy > -7.0 + (cx + 4.6) * 2.5 / 14.1 - 0.3:   # sau W3
                continue
            if cx < STAIR_X0 + 0.4 and STAIR_Y0 - 0.7 < cy < STAIR_Y1 + 0.7:
                continue
            if any(math.hypot(cx - tx, cy - ty) < 0.6 for tx, ty in TORII_LEGS):
                continue
            edge = min(cy + 13.1, 8.7 - cx, cx + 4.3)
            if rng.random() < (0.35 if edge < 0.8 else 0.06):
                continue
            G.box((cx, cy, Z_LOWER + 0.03), (wx - 0.07, hy - 0.07, 0.14), rng.choice(("flag", "flag", "stone")),
                  rz=rng.uniform(-0.06, 0.06), c=0.035)
        y += hy
    # lối đá phiến chữ nhật sân trên: đầu thang → hiên bái điện → chōzuya + nhánh Sandō nối liền thẳng tới chân cầu thang lên Tháp 5 tầng!
    paths = [
        [(-5.2, -10.3), (-5.2, -7.1), (-1.5, -6.35), (-1.5, 0.7), (8.6, 0.7)],
        [(2.10, 0.7), (2.10, 11.65), (3.75, 13.70)],
    ]
    for path in paths:
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            L = math.hypot(bx - ax, by - ay)
            ang = math.atan2(by - ay, bx - ax)
            k = int(L / 0.62)
            for i in range(k + 1):
                t = i / max(1, k)
                px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                for side in (-0.42, 0.42):
                    ox, oy = -math.sin(ang) * side, math.cos(ang) * side
                    G.box((px + ox, py + oy, Z_COURT + 0.04), (0.58, 0.8, 0.12), "flag", rz=ang + rng.uniform(-0.025, 0.025), c=0.03)
    # Sảnh đá đón bước chỉnh chu ngay chân cầu thang lên Tháp (x = 2,6..4,4, y = 13,70)
    G.box((3.55, 13.70, Z_COURT + 0.03), (1.95, 2.55, 0.14), "flag", c=0.03)
    G.build(ctx, "KY_stepping_stones", g, uv=0.6)
    add_ground(ctx, court, lower, left_mound)
    return g


# ---------------- 2. sông, cầu đỏ, thuyền ----------------

def _build_river_water_with_boat_pocket(ctx: Ctx, parent: bpy.types.Object, boat_rz: float) -> bpy.types.Object:
    """Dựng khối nước sông `2-manifold` có hõm rẽ nước khớp đúng mớn vỏ thuyền để mặt nước 0 bao giờ cắt xuyên làm thuyền như lủng đáy."""
    from mathutils.geometry import tessellate_polygon

    G = Geo()
    G.prism(RIVER_POLY, Z_BED, Z_WATER, "water_cut", top_mat="water")
    G.bm.normal_update()

    T_boat = Matrix.Translation((BOAT_C[0], BOAT_C[1], Z_WATER - 0.12)) @ Matrix.Rotation(-boat_rz, 4, "Z")
    ys_wl = [-2.76 + 5.52 * (k / 10.0) for k in range(11)]
    right_pts: list[tuple[float, float]] = []
    left_pts: list[tuple[float, float]] = []
    for yl in ys_wl:
        tl = (yl + 3.5) / 7.0
        wl = 0.8 * (1.0 - (2.0 * tl - 1.0) ** 6) + 0.12
        lift = 0.45 * max(0.0, (abs(2.0 * tl - 1.0) - 0.6) / 0.4) ** 2
        frac = max(0.0, min(1.0, (0.12 - lift) / 0.55))
        xh = max(0.08, wl * (0.75 + 0.25 * frac) - 0.025)
        pr = T_boat @ Vector((xh, yl, 0.12))
        pl = T_boat @ Vector((-xh, yl, 0.12))
        right_pts.append((pr.x, pr.y))
        left_pts.append((pl.x, pl.y))
    hole_ccw = right_pts + list(reversed(left_pts))

    f_top = next((f for f in G.bm.faces if f.normal.z > 0.99 and abs(f.calc_center_median().z - Z_WATER) < 1e-3), None)
    if f_top is not None:
        outer_verts = list(f_top.verts)
        outer_loops_3d = [Vector((v.co.x, v.co.y, Z_WATER)) for v in outer_verts]
        hole_rim = [G.bm.verts.new((wx, wy, Z_WATER)) for wx, wy in hole_ccw]
        hole_cw = list(reversed(hole_rim))
        hole_loops_3d = [Vector((v.co.x, v.co.y, Z_WATER)) for v in hole_cw]
        G.bm.faces.remove(f_top)

        combined_v = outer_verts + hole_cw
        for i0, i1, i2 in tessellate_polygon([outer_loops_3d, hole_loops_3d]):
            va, vb, vc = combined_v[i0], combined_v[i1], combined_v[i2]
            if va is vb or vb is vc or vc is va:
                continue
            cross_z = (vb.co.x - va.co.x) * (vc.co.y - va.co.y) - (vb.co.y - va.co.y) * (vc.co.x - va.co.x)
            G.face([va, vb, vc] if cross_z >= 0.0 else [va, vc, vb], "water")

        z_pocket = Z_WATER - 0.26
        hole_bot = [G.bm.verts.new((v.co.x, v.co.y, z_pocket)) for v in hole_rim]
        nh = len(hole_rim)
        for k in range(nh):
            kn = (k + 1) % nh
            G.face([hole_rim[k], hole_bot[k], hole_bot[kn], hole_rim[kn]], "water")
        G.face(hole_bot, "water")

    return G.build(ctx, "KY_river_water", parent, uv=0.12)


def _build_boat_landing_dock(ctx: Ctx, parent: bpy.types.Object) -> tuple[bpy.types.Object, Vector]:
    """Dựng bậc cầu thang đá bến nước (`Gangi` rộng ~1,45 m thông thủy, mặt bậc sâu 42 cm) nối liền từ sân dưới (`z = 2,0 m`)
    hạ xuống cầu bến gỗ tuyết tùng rộng rãi (`Funatsuki-sanbashi` rộng ~1,45 m, `z = 0,76 m`) cập sát mạn mũi thuyền + cọc gỗ buộc dây mũi."""
    def w4_foot_x(yv: float) -> float:
        return 9.5 + 1.3 * (yv + 4.5) / 18.5

    Gd = Geo()
    # 1) Lối đá phiến đôi rộng ~1,52 m trên sân dưới (KY_lower_plaza, z = 2,0 m) dẫn thẳng vào chiếu nghỉ đầu thang bến thuyền
    for px in (7.62, 8.32):
        for py in (-5.32, -4.78):
            Gd.box((px, py, Z_LOWER + 0.03), (0.64, 0.50, 0.14), "flag", rz=0.015 if py < -5.0 else -0.015, c=0.03)

    # 2) Chiếu nghỉ đá đầu bến rộng rãi (x = 8,85 .. 10,82, y = -5,64 .. -4,56, cao bằng sân dưới z = 2,01 m) + tường chắn mép phía cầu
    Gd.box((9.84, -5.10, (Z_BED + 1.90) * 0.5), (1.94, 1.08, 1.90 - Z_BED), "stone_moss", c=0.04)
    Gd.box((9.84, -5.10, 1.955), (1.98, 1.10, 0.11), "flag", c=0.03)
    Gd.box((9.86, -5.54, 2.13), (1.92, 0.20, 0.24), "stone_moss", c=0.035)

    # 3) 6 bậc cầu thang đá xanh Gangi bản rộng (rộng ~1,62 m phủ bì / ~1,40 m thông thủy, mặt bậc sâu 42 cm, y = -4,56 → -2,04)
    n_steps = 6
    y_s0, step_d = -4.56, 0.42
    for k in range(n_steps):
        ya = y_s0 + k * step_d
        yb = ya + step_d
        ym = 0.5 * (ya + yb)
        zt = 1.80 - k * 0.208
        xin = w4_foot_x(ym) - 0.16
        xout = w4_foot_x(ym) + 1.44
        xc = 0.5 * (xin + xout)
        xw = xout - xin
        Gd.box((xc, ym, (Z_BED + zt - 0.11) * 0.5), (xw - 0.04, step_d - 0.01, (zt - 0.11) - Z_BED), "stone_moss", c=0.035)
        # Chia 2 phiến đá xanh lớn mỗi bậc cho tự nhiên chuẩn kiến trúc đền Kyoto
        w_slab = (xw - 0.24) * 0.5
        Gd.box((xin + w_slab * 0.5, ym, zt - 0.055), (w_slab - 0.015, step_d - 0.015, 0.11), "flag", c=0.025)
        Gd.box((xin + w_slab * 1.5, ym, zt - 0.055), (w_slab - 0.015, step_d - 0.015, 0.11), "stone" if k % 2 else "flag", c=0.025)
        # Má đá hộ lan (sode-ishi) dày dặn bên mép sông
        Gd.box((xout - 0.11, ym, zt + 0.09), (0.22, step_d - 0.015, 0.18), "stone_moss", c=0.03)

    # 4) Cầu bến gỗ tuyết tùng Funatsuki-sanbashi bản rộng ~1,45 m (y = -2,04 → +2,85, z = 0,76 m sát mạn mũi thuyền)
    y_d0, y_d1 = -2.04, 2.85
    dock_rz = -math.atan2(1.3, 18.5)
    for yp in (-1.88, -0.72, 0.42, 1.56, 2.68):
        xf_in = w4_foot_x(yp) + 0.08
        xf_mid = w4_foot_x(yp) + 0.64
        xf_out = w4_foot_x(yp) + 1.18
        for xp in (xf_in, xf_mid, xf_out):
            Gd.cyl(Matrix.Translation((xp, yp, 0.0)), 0.088, 0.082, Z_BED - 0.08, 0.66, 10, "wood_black")
        Gd.box(((xf_in + xf_out) * 0.5, yp, 0.68), (xf_out - xf_in + 0.28, 0.14, 0.11), "wood_black", rz=dock_rz, c=0.015)

    # 3 dầm dọc chịu lực + thanh dầm đệm mạn thuyền (fender) bản lớn
    ym_dock = 0.5 * (y_d0 + y_d1)
    dock_len = math.hypot(w4_foot_x(y_d1) - w4_foot_x(y_d0), y_d1 - y_d0)
    for x_off, mat_b, bw, bh, bz in (
        (0.08, "wood_black", 0.10, 0.09, 0.69),
        (0.64, "wood_black", 0.10, 0.09, 0.69),
        (1.16, "wood_black", 0.10, 0.09, 0.69),
        (1.26, "wood_brown", 0.11, 0.13, 0.73),
    ):
        Gd.box((w4_foot_x(ym_dock) + x_off, ym_dock, bz), (bw, dock_len, bh), mat_b, rz=dock_rz, c=0.014)

    # Ván sàn gỗ tuyết tùng bản rộng ghép ngang (22 tấm ván dày 5,5 cm, rộng ~1,46 m thoải mái cho 2 người đi song song)
    n_planks = 22
    plank_step = (y_d1 - y_d0) / n_planks
    for ip in range(n_planks):
        yp = y_d0 + (ip + 0.5) * plank_step
        xin = w4_foot_x(yp) - 0.16
        xout = w4_foot_x(yp) + 1.26
        Gd.box(
            ((xin + xout) * 0.5, yp, 0.748),
            (xout - xin, plank_step - 0.016, 0.055),
            "wood_warm" if ip % 3 == 0 else "wood_brown",
            rz=dock_rz,
            c=0.009,
        )

    # Trụ gỗ lớn vịn tay bước lên mạn mũi thuyền ở sát mép ngoài đầu bến (y = +2,62, chừa trọn lòng bến rộng thông thoáng)
    bx_post = w4_foot_x(2.62) + 1.18
    Gd.cyl(Matrix.Translation((bx_post, 2.62, 0.0)), 0.095, 0.090, 0.72, 1.28, 12, "wood_brown")
    Gd.cyl(Matrix.Translation((bx_post, 2.62, 0.0)), 0.100, 0.100, 1.18, 1.24, 12, "lacquer")
    Gd.lathe(Matrix.Translation((bx_post, 2.62, 1.28)), [(0.095, 0.0), (0.068, 0.055), (0.0, 0.080)], 12, "bronze")
    dock_ob = Gd.build(ctx, "KY_boat_landing_dock", parent, uv=0.72)

    # 5) Cọc trụ gỗ buộc dây mũi thuyền (`KY_boat_mooring_pole`) sát mép ngoài bến gỗ tại y = +0,25
    mp_y = 0.25
    mp_x = w4_foot_x(mp_y) + 1.18
    Gp = Geo()
    Gp.cyl(Matrix.Translation((mp_x, mp_y, 0.0)), 0.105, 0.098, Z_BED - 0.08, 1.36, 12, "wood_brown")
    Gp.cyl(Matrix.Translation((mp_x, mp_y, 0.0)), 0.110, 0.110, 1.24, 1.30, 12, "lacquer")
    Gp.lathe(Matrix.Translation((mp_x, mp_y, 1.36)), [(0.102, 0.0), (0.074, 0.055), (0.0, 0.082)], 12, "bronze")
    for rc in range(3):
        zc = 1.02 + rc * 0.046
        ring_pts = [
            (mp_x + 0.118 * math.cos(2.0 * math.pi * j / 12), mp_y + 0.118 * math.sin(2.0 * math.pi * j / 12), zc)
            for j in range(13)
        ]
        Gp.tube(ring_pts, 0.024, 6, "straw")
    Gp.build(ctx, "KY_boat_mooring_pole", parent, uv=0.8)
    return dock_ob, Vector((mp_x, mp_y, 1.06))


def build_river(ctx, parent):
    g = group(ctx, "KY_river_grp", parent)
    rng = ctx.rng
    rz = math.atan2(W4[1][0] - W4[0][0], W4[1][1] - W4[0][1])
    wg = group(ctx, "KY_natural_river_grp", g)
    _build_river_water_with_boat_pocket(ctx, wg, rz)

    # A5: ghềnh = vệt nước trắng kéo dài theo dòng (−Y) sau mỗi đá ghềnh, không còn đĩa bọt
    def streak(G, x, y, w0, L, drift, seed):
        n = 14
        L = min(L, y + HALF - 0.05)                      # không vượt mép cắt trước
        left, right = [], []
        for i in range(n + 1):
            t = i / n
            cx = x + drift * t + 0.12 * math.sin(t * 5.0 + seed) * t
            cy = y - L * t
            w = w0 * min(1.0, t * 6.0 + 0.35) * (1.0 - t) ** 0.7 * (0.7 + 0.3 * math.sin(t * 9.0 + seed * 2.0)) + 0.01
            left.append(G.bm.verts.new((cx - w, cy, Z_WATER + 0.012)))
            right.append(G.bm.verts.new((cx + w, cy, Z_WATER + 0.012)))
        for i in range(n):
            G.face([left[i], left[i + 1], right[i + 1], right[i]], "foam")

    G = Geo()
    for i, (rx, ry, rs) in enumerate(RAPIDS):
        y0 = ry - rs * 0.55
        streak(G, rx, y0, rs * 0.55, rng.uniform(2.0, 3.2), 0.0, i)
        for side in (-1, 1):
            for k in (1, 2):
                streak(G, rx + side * rs * 0.4 * k, y0 + 0.2 * k, rs * 0.3 / k, rng.uniform(1.4, 2.6), side * rng.uniform(0.2, 0.5) * k,
                       i + side * k)
    for i, (sx, sy, L) in enumerate(((11.7, 0.35, 3.6), (12.7, -1.0, 4.8), (11.5, -2.5, 3.2), (12.2, -9.6, 3.0),
                                     (13.5, 8.8, 3.6), (11.0, -12.4, 1.5), (12.8, -12.6, 1.3))):
        streak(G, sx, sy, rng.uniform(0.06, 0.11), L, rng.uniform(-0.2, 0.2), 10 + i)     # vệt dòng chảy mảnh
    G.build(ctx, "KY_river_foam_streaks", wg, uv=0.3)

    # cầu cong đỏ (taiko-bashi) dọc X, y = −7,4
    bg = group(ctx, "KY_red_bridge_grp", g)
    L = BRIDGE_X1 - BRIDGE_X0
    zf = lambda t: Z_LOWER + (1.35 - Z_LOWER) * t + 0.95 * math.sin(math.pi * t)  # noqa: E731
    xf = lambda t: BRIDGE_X0 + L * t  # noqa: E731
    G = Geo()
    nb = 26
    for i in range(nb):
        t0, t1 = i / nb, (i + 0.86) / nb
        a, b = Vector((xf(t0), BRIDGE_Y, zf(t0))), Vector((xf(t1), BRIDGE_Y, zf(t1)))
        c = (a + b) / 2
        ang = math.atan2(b.z - a.z, b.x - a.x)
        G.box((0, 0, 0), ((b - a).length, 1.7, 0.08), "wood_brown", M=Matrix.Translation(c) @ Matrix.Rotation(-ang, 4, "Y"))
    G.build(ctx, "KY_bridge_planks", bg, uv=0.8)
    G = Geo()
    ts = [i / 40 for i in range(41)]
    for side in (-0.88, 0.88):
        G.tube([(xf(t), BRIDGE_Y + side, zf(t) - 0.14) for t in ts], 0.11, 6, "vermilion")          # dầm biên
        G.tube([(xf(t), BRIDGE_Y + side, zf(t) + 0.92) for t in ts], 0.06, 8, "vermilion")          # tay vịn trên
        G.tube([(xf(t), BRIDGE_Y + side, zf(t) + 0.45) for t in ts], 0.035, 6, "vermilion")         # tay vịn giữa
        for k in range(9):
            t = k / 8
            p = Vector((xf(t), BRIDGE_Y + side, zf(t)))
            G.box((p.x, p.y, p.z + 0.48), (0.12, 0.12, 1.0), "vermilion", c=0.015)
            if k in (0, 8):
                G.lathe(Matrix.Translation((p.x, p.y, p.z + 0.98)), [(0.09, 0.0), (0.11, 0.08), (0.07, 0.18), (0.10, 0.26),
                                                                     (0.05, 0.38), (0.0, 0.46)], 10, "bronze")
    for t in (0.3, 0.7):                                                                           # trụ cầu xuống lòng sông
        for side in (-0.65, 0.65):
            G.cyl(Matrix.Translation((xf(t), BRIDGE_Y + side, 0)), 0.11, 0.11, Z_BED, zf(t) - 0.1, 8, "wood_black")
        G.box((xf(t), BRIDGE_Y, zf(t) - 0.28), (0.18, 1.7, 0.16), "vermilion")
    G.build(ctx, "KY_bridge_frame", bg, uv=0.8)

    # Bến thuyền truyền thống (bậc đá Gangi từ sân dưới + cầu bến gỗ tuyết tùng + cọc gỗ neo mũi thuyền)
    _, moor_world = _build_boat_landing_dock(ctx, g)

    # Thuyền đáy bằng mui gỗ yakatabune, TRỐNG, sàn ván gỗ kín khô ráo + sàn mũi/lái + dây neo mũi buộc vào cọc bến gỗ
    tg = group(ctx, "KY_wooden_boat", g, location=(BOAT_C[0], BOAT_C[1], Z_WATER - 0.12), rz=-rz)
    T_boat = Matrix.Translation((BOAT_C[0], BOAT_C[1], Z_WATER - 0.12)) @ Matrix.Rotation(-rz, 4, "Z")
    G = Geo()
    secs = []
    for i in range(13):
        t = i / 12
        y = -3.5 + 7.0 * t
        w = 0.8 * (1 - (2 * t - 1) ** 6) + 0.12
        lift = 0.45 * max(0.0, (abs(2 * t - 1) - 0.6) / 0.4) ** 2
        secs.append([(-w * 0.75, y, 0.0 + lift), (-w, y, 0.55 + lift * 1.2), (w, y, 0.55 + lift * 1.2), (w * 0.75, y, 0.0 + lift)])
    rings = [[G.bm.verts.new(p) for p in s] for s in secs]
    for ra, rb in zip(rings, rings[1:]):
        for k in (0, 2, 3):                                     # mạn trái, mạn phải, đáy ngoài (để hở mặt trên)
            kn = (k + 1) % 4
            G.face([ra[k], ra[kn], rb[kn], rb[k]], "wood_brown")
    G.face([rings[0][k] for k in (0, 1, 2, 3)], "wood_brown")
    G.face([rings[-1][k] for k in (3, 2, 1, 0)], "wood_brown")
    for side in (-1, 1):                                                                           # mạn thuyền (gunwale)
        G.tube([(side * (0.8 * (1 - (2 * (i / 12) - 1) ** 6) + 0.12), -3.5 + 7.0 * i / 12,
                 0.58 + 0.54 * max(0.0, (abs(2 * i / 12 - 1) - 0.6) / 0.4) ** 2) for i in range(13)], 0.05, 6, "wood_warm")

    # Đáy phụ kín khít + sườn đà ngang + sàn ván gỗ tuyết tùng cao khô ráo (z_local = 0,21 m > mặt nước, 0 hở khe xanh!)
    def hull_half_w(yl: float, z_rel: float) -> float:
        tl = (yl + 3.5) / 7.0
        wl = 0.8 * (1.0 - (2.0 * tl - 1.0) ** 6) + 0.12
        lift = 0.45 * max(0.0, (abs(2.0 * tl - 1.0) - 0.6) / 0.4) ** 2
        fr = max(0.0, min(1.0, (z_rel - lift) / 0.55))
        return wl * (0.75 + 0.25 * fr)

    G.box((0, 0, 0.155), (1.36, 4.70, 0.05), "wood_black")                                         # tấm lót kín đáy trong
    for ip in range(5):                                                                            # 5 tấm ván sàn gỗ ghép khít
        px = (-2.0 + ip) * 0.275
        G.box((px, 0.0, 0.205), (0.262, 4.46, 0.045), "wood_warm" if ip % 2 == 0 else "wood_brown", c=0.006)
    for yr in (-1.95, -0.98, 0.0, 0.98, 1.95):                                                     # đà sườn đáy (funabari)
        G.box((0.0, yr, 0.232), (hull_half_w(yr, 0.23) * 1.92, 0.09, 0.035), "wood_brown", c=0.006)

    # Sàn mũi tam giác (omote-ita, bước từ cầu bến gỗ sang êm ái) & sàn lái (tomo-ita) khớp đúng ảnh gốc concept
    for sign in (-1.0, 1.0):
        deck_ys = [2.16, 2.58, 2.98, 3.42]
        for ya, yb in zip(deck_ys, deck_ys[1:]):
            ym = sign * 0.5 * (ya + yb)
            tl = (abs(ym) + 3.5) / 7.0
            lift_m = 0.45 * max(0.0, (abs(2.0 * tl - 1.0) - 0.6) / 0.4) ** 2
            zd = 0.40 + lift_m * 1.05
            hw = max(0.14, hull_half_w(ym, zd) * 0.96)
            slope_a = sign * math.atan2(0.12, yb - ya)
            G.box(
                (0.0, 0.0, 0.0),
                (hw * 2.0, (yb - ya) + 0.02, 0.055),
                "wood_warm",
                c=0.008,
                M=Matrix.Translation((0.0, ym, zd)) @ Matrix.Rotation(slope_a, 4, "X"),
            )
        G.box((0.0, sign * 2.15, 0.36), (hull_half_w(sign * 2.15, 0.36) * 1.94, 0.12, 0.16), "wood_brown", c=0.01)
    # Bậc gỗ trung gian từ sàn mũi bước xuống lòng thuyền
    G.box((0.0, -1.96, 0.285), (1.16, 0.28, 0.12), "wood_warm", c=0.01)

    for y in (-1.45, 0.0, 1.45):
        G.box((0, y, 0.43), (1.68, 0.24, 0.05), "wood_warm", c=0.008)                              # 3 băng đà ngang
    for x in (-0.72, 0.72):                                                                        # mui (yakata) 4 cột + mái ván
        for y in (-1.3, 1.3):
            G.box((x, y, 1.05), (0.07, 0.07, 1.0), "wood_black")
    for side in (-1, 1):
        for y_gable in (-1.55, 1.55):
            G.beam((side * 0.95, y_gable, 1.48), (0.0, y_gable, 1.78), 0.05, 0.05, "wood_black")
        for y in [-1.5 + 0.12 * k for k in range(26)]:
            G.beam((side * 0.98, y, 1.46), (0.0, y, 1.80), 0.11, 0.04, "wood_brown")
    G.box((0, 0, 1.82), (0.12, 3.15, 0.08), "wood_black")

    # Cọc bích gỗ mũi thuyền (keisen-gui) + dây thừng neo võng tự nhiên từ mũi thuyền tới cọc bến gỗ (khớp concept!)
    G.box((0.0, -2.88, 0.68), (0.095, 0.095, 0.32), "wood_black", c=0.012)
    G.box((0.0, -2.88, 0.76), (0.22, 0.045, 0.045), "wood_black", c=0.008)
    G.box((0.12, 3.22, 0.88), (0.055, 0.055, 0.28), "wood_brown", c=0.008)                        # chốt chèo lái sau (ro-gui)
    moor_local = T_boat.inverted() @ moor_world
    bow_lead = Vector((-0.14, -3.36, 0.88))
    rope_pts = [Vector((0.0, -2.88, 0.75)), Vector((-0.06, -3.12, 0.82)), bow_lead]
    for ir in range(1, 13):
        tr = ir / 12.0
        p_lin = bow_lead.lerp(moor_local, tr)
        p_lin.z -= 0.14 * math.sin(math.pi * tr)
        rope_pts.append(p_lin)
    G.tube(rope_pts, 0.024, 6, "straw")
    G.build(ctx, "KY_boat_hull", tg, uv=0.8)
    return g


# ---------------- 3. torii myōjin + shimenawa + 3 tōrō ----------------

def curved_beam(G, half, z0, h, d, sori, mat, top_mat=None, cut=0.0, n=24):
    """Dầm cong vểnh 2 đầu (kasagi/shimaki) dọc X: đáy z0 + sori·|x/half|^2,4, cao h, dày d; cut vát đầu."""
    rings = []
    for i in range(n + 1):
        x = -half + 2 * half * i / n
        lift = sori * (abs(x) / half) ** 2.4
        zb, zt = z0 + lift, z0 + h + lift
        xb = x - math.copysign(cut, x) * (1.0 if i in (0, n) else 0.0)
        rings.append([G.bm.verts.new(p) for p in ((xb, -d / 2, zb), (xb, d / 2, zb), (x, d / 2, zt), (x, -d / 2, zt))])
    for ra, rb in zip(rings, rings[1:]):
        for k in range(4):
            G.face([ra[k], ra[(k + 1) % 4], rb[(k + 1) % 4], rb[k]], top_mat if (top_mat and k == 2) else mat)
    G.face(list(reversed(rings[0])), mat)
    G.face(rings[-1], mat)


def build_torii_and_toro(ctx, parent):
    g = group(ctx, "KY_torii_grp", parent)
    (ax, ay), (bx, by) = TORII_LEGS
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    span = math.hypot(bx - ax, by - ay)
    rz = math.atan2(by - ay, bx - ax)                    # X cục bộ dọc xà; mặt trước (−Y) quay +X
    tg = group(ctx, "KY_torii", g, location=(cx, cy, Z_LOWER), rz=rz)
    hp = span / 2
    G = Geo()
    for s in (-1, 1):
        x = s * hp
        lean = -s * 0.10
        G.lathe(Matrix.Translation((x, 0, 0)), [(0.40, 0.0), (0.42, 0.10), (0.40, 0.55), (0.33, 0.62)], 18, "lacquer")    # nemaki
        G.tube([(x, 0, 0.5), (x + lean, 0, 6.3)], [0.30, 0.26], 18, "vermilion")                                     # cột
        G.lathe(Matrix.Translation((x + lean, 0, 0)), [(0.30, 6.20), (0.33, 6.25), (0.33, 6.36), (0.27, 6.40)], 18, "lacquer")  # daiwa
        G.box((x + lean * 0.8, 0, 5.18), (0.08, 0.30, 0.46), "vermilion")                                            # chêm (kusabi)
    G.box((0, 0, 5.2), (2 * hp + 1.5, 0.26, 0.42), "vermilion", c=0.02)                                              # nuki
    G.box((0, 0, 5.85), (0.30, 0.24, 0.95), "vermilion", c=0.02)                                                     # gakuzuka
    G.box((0, -0.14, 5.85), (0.62, 0.06, 0.78), "lacquer", c=0.01)                                                   # biển ngạch
    G.box((0, -0.18, 5.85), (0.48, 0.03, 0.62), "gold")
    curved_beam(G, hp + 1.05, 6.36, 0.36, 0.34, 0.18, "vermilion")                                                    # shimaki
    curved_beam(G, hp + 1.55, 6.72, 0.36, 0.42, 0.30, "vermilion", cut=0.22)                                         # kasagi
    curved_beam(G, hp + 1.62, 7.08, 0.12, 0.46, 0.30, "lacquer", cut=0.24)                                           # mũ đen
    G.build(ctx, "KY_torii_frame", tg, uv=0.6)

    # shimenawa xoắn 2 tao, võng dưới nuki, dày giữa
    G = Geo()
    n = 40
    base = []
    for i in range(n + 1):
        t = i / n
        x = -hp + 0.25 + (2 * hp - 0.5) * t
        z = 4.72 - 0.55 * math.sin(math.pi * t) ** 1.3
        base.append((Vector((x, -0.02, z)), 0.07 + 0.11 * math.sin(math.pi * t)))
    for strand in (0, 1):
        pts, rad = [], []
        for i, (p, r) in enumerate(base):
            ph = 2 * math.pi * i / 3.2 + strand * math.pi
            pts.append(p + Vector((0, math.cos(ph) * r * 0.5, math.sin(ph) * r * 0.5)))
            rad.append(r * 0.62)
        G.tube(pts, rad, 8, "straw")
    G.build(ctx, "KY_torii_shimenawa", tg, uv=1.2)
    for i, x in enumerate((-1.75, -0.7, 0.7, 1.75)):                                                                # 4 shide zíc zắc
        t = (x + hp - 0.25) / (2 * hp - 0.5)
        z = 4.72 - 0.55 * math.sin(math.pi * t) ** 1.3 - 0.12
        G = Geo()
        zig = [(0.0, 0.0), (0.09, -0.2), (-0.02, -0.22), (0.09, -0.42), (-0.02, -0.44), (0.09, -0.64), (0.0, -0.7)]
        prev = None
        for k, (dx, dz) in enumerate(zig):
            l = G.bm.verts.new((x + dx - 0.07, -0.03, z + dz))
            r = G.bm.verts.new((x + dx + 0.07, -0.03, z + dz))
            if prev:
                G.face([prev[0], prev[1], r, l], "shide")
            prev = (l, r)
        G.build(ctx, f"KY_torii_shide_{i}_0", tg, uv=1.0)
    G = Geo()                                                                                                       # 1 tua rơm giữa
    zc = 4.72 - 0.55 - 0.05
    G.lathe(Matrix.Translation((0, -0.02, zc)), [(0.0, 0.0), (0.12, -0.06), (0.13, -0.18), (0.10, -0.24)], 10, "straw", cap=False)
    for k in range(14):
        a = 2 * math.pi * k / 14
        G.tube([(0.09 * math.cos(a), -0.02 + 0.09 * math.sin(a), zc - 0.2), (0.13 * math.cos(a), -0.02 + 0.13 * math.sin(a), zc - 0.75)],
               [0.03, 0.012], 4, "straw")
    G.build(ctx, "KY_torii_tassel", tg, uv=1.0)

    # 3 đèn đá kasuga tōrō, mặt trước quay về camera hero
    for i, (x, y) in enumerate(TOROS):
        z = ground_z(ctx, x, y, Z_LOWER)
        lg = group(ctx, f"KY_toro_lantern_{i}", g, location=(x, y, z - 0.05), rz=face_camera_rz(x, y))
        G = Geo()
        hexp = lambda r, z0, z1, M=Matrix(): G.cyl(M, r, r, z0, z1, 6, "stone")  # noqa: E731
        G.lathe(Matrix(), [(0.45, 0.0), (0.45, 0.16), (0.36, 0.22), (0.24, 0.30)], 6, "stone")                      # kiso
        G.lathe(Matrix(), [(0.12, 0.28), (0.11, 0.70), (0.15, 0.74), (0.15, 0.80), (0.11, 0.84), (0.12, 1.10)], 12, "stone")  # sao
        G.lathe(Matrix(), [(0.18, 1.08), (0.36, 1.18), (0.36, 1.28)], 6, "stone")                                    # chudai
        hexp(0.27, 1.28, 1.68)                                                                                    # hibukuro
        for k in (0, 3):                                                                                            # ô lửa trước/sau
            a = math.pi / 6 + k * math.pi / 3 - math.pi / 2
            G.box((0.27 * math.cos(a), 0.27 * math.sin(a), 1.49), (0.20, 0.03, 0.22), "lacquer", rz=a + math.pi / 2)
        G.lathe(Matrix(), [(0.30, 1.68), (0.56, 1.80), (0.50, 1.88), (0.20, 2.02), (0.08, 2.06)], 6, "stone")       # kasa
        for k in range(6):                                                                                          # warabite cuộn góc
            a = 2 * math.pi * k / 6
            G.lathe(Matrix.Translation((0.55 * math.cos(a), 0.55 * math.sin(a), 1.84)), [(0.0, 0.0), (0.05, 0.03), (0.0, 0.10)], 5, "stone")
        G.lathe(Matrix(), [(0.08, 2.04), (0.10, 2.10), (0.0, 2.24)], 10, "stone")                                     # hōju
        G.build(ctx, f"KY_toro{i}_stone", lg, uv=1.2)
    return g


# ---------------- 4. bái điện, chōzuya, lầu chuông ----------------

def shoji_panel(G, x0, x1, y, z0, z1, frame="wood_black", n_v=3, n_h=6):
    """Cửa giấy shoji trong mặt phẳng y: khung + giấy + song mắt cáo (kumiko)."""
    G.box(((x0 + x1) / 2, y, (z0 + z1) / 2), (x1 - x0, 0.02, z1 - z0), "paper")
    for x in (x0 + 0.03, x1 - 0.03):
        G.box((x, y, (z0 + z1) / 2), (0.06, 0.07, z1 - z0), frame)
    for z in (z0 + 0.03, z1 - 0.03):
        G.box(((x0 + x1) / 2, y, z), (x1 - x0, 0.07, 0.06), frame)
    for k in range(1, n_v):
        G.box((x0 + (x1 - x0) * k / n_v, y, (z0 + z1) / 2), (0.022, 0.045, z1 - z0), frame)
    for k in range(1, n_h):
        G.box(((x0 + x1) / 2, y, z0 + (z1 - z0) * k / n_h), (x1 - x0, 0.045, 0.022), frame)


def build_haiden(ctx, parent):
    L, F, R = (Vector((*p, 0)) for p in (HAIDEN_L, HAIDEN_F, HAIDEN_R))
    B = L + R - F
    c = (L + F + R + B) / 4
    ux = (F - L).normalized()                         # mặt chính quay theo ux (+X thế giới)
    W, D = (R - F).length, (F - L).length            # 12,9 × 9,6
    rz = math.atan2(ux.x, -ux.y)
    hg = group(ctx, "KY_haiden", parent, location=(c.x, c.y, 0.0), rz=rz)
    hw, hd = W / 2, D / 2                             # mép sàn
    bx, by = hw - 1.3, hd - 1.3                       # thân nhà (hàng cột)
    rng = ctx.rng

    # bệ đá + sàn gỗ engawa + dầm biên
    G = Geo()
    G.prism([(-hw + 0.25, -hd + 0.25), (hw - 0.25, -hd + 0.25), (hw - 0.25, hd - 0.25), (-hw + 0.25, hd - 0.25)],
            Z_COURT - 0.3, 6.45, "stone_wall_tex", top_mat="stone")
    for (p0, p1) in (((-hw + 0.2, -hd + 0.2), (hw - 0.2, -hd + 0.2)), ((-hw + 0.2, hd - 0.2), (-hw + 0.2, -hd + 0.2)),
                     ((hw - 0.2, -hd + 0.2), (hw - 0.2, hd - 0.2)), ((hw - 0.2, hd - 0.2), (-hw + 0.2, hd - 0.2))):
        stone_wall(G, rng, p0, p1, lambda s: Z_COURT - 0.2, lambda s: 6.45, "rect", out=+1, batter=0.0, thick=0.45, moss=0.12)
    G.build(ctx, "KY_haiden_stone_podium", hg, uv=0.5)
    G = Geo()
    nboard = int(D / 0.3)
    for k in range(nboard):
        y = -hd + (k + 0.5) * D / nboard
        G.box((0, y, 6.86), (W, D / nboard - 0.018, 0.12), "wood_brown")
    G.box((0, 0, 6.6), (W - 0.3, D - 0.3, 0.42), "wood_black")
    for s in (-1, 1):
        G.box((0, s * (hd - 0.06), 6.72), (W, 0.12, 0.3), "wood_black")
        G.box((s * (hw - 0.06), 0, 6.72), (0.12, D, 0.3), "wood_black")
    G.build(ctx, "KY_haiden_veranda_floor", hg, uv=0.7)

    # chiếu tatami trong nhà (viền đen)
    G = Geo()
    tx, ty = 1.8, 0.9
    y = -by + 0.15
    row = 0
    while y + ty <= by - 0.1:
        x = -bx + 0.15 + (0.9 if row % 2 else 0.0)
        while x + tx <= bx - 0.1:
            G.box((x + tx / 2, y + ty / 2, Z_DECK + 0.03), (tx - 0.05, ty - 0.05, 0.05), "tatami")
            G.box((x + tx / 2, y + 0.03, Z_DECK + 0.035), (tx - 0.05, 0.05, 0.05), "wood_black")
            G.box((x + tx / 2, y + ty - 0.03, Z_DECK + 0.035), (tx - 0.05, 0.05, 0.05), "wood_black")
            x += tx
        y += ty
        row += 1
    G.box((0, 0, 10.75), (2 * bx, 2 * by, 0.08), "wood_brown")                                          # trần
    G.build(ctx, "KY_haiden_tatami_floor", hg, uv=0.8)

    # cột đen đai vàng, dầm, vách vôi, khung đầu cột
    xs = [-bx + 2 * bx * k / 5 for k in range(6)]
    ys = [-by + 2 * by * k / 4 for k in range(5)]
    cols = [(x, -by) for x in xs] + [(x, by) for x in xs] + [(-bx, y) for y in ys[1:-1]] + [(bx, y) for y in ys[1:-1]]
    G = Geo()
    for (x, y) in cols:
        M = Matrix.Translation((x, y, 0))
        G.cyl(M, 0.17, 0.17, Z_DECK, 11.0, 12, "wood_black")
        for z0, z1 in ((Z_DECK, Z_DECK + 0.22), (9.48, 9.62), (10.62, 10.78)):
            G.cyl(M, 0.195, 0.195, z0, z1, 12, "gold")
        G.box((x, y, 11.1), (0.5, 0.5, 0.2), "wood_black", c=0.02)                                     # đấu (masu)
        G.box((x, y, 11.32), (0.8, 0.8, 0.22), "wood_black", c=0.02)
    for (p, q) in (((-bx, -by), (bx, -by)), ((-bx, by), (bx, by)), ((-bx, -by), (-bx, by)), ((bx, -by), (bx, by))):
        for z, h in ((9.55, 0.24), (10.85, 0.26)):
            G.beam((p[0], p[1], z), (q[0], q[1], z), 0.2, h, "wood_black")
        G.beam((p[0], p[1], 7.05), (q[0], q[1], 7.05), 0.18, 0.16, "wood_black")
        # vách vôi trắng giữa 2 dầm
        d = Vector((q[0] - p[0], q[1] - p[1], 0))
        n_ = Vector((d.y, -d.x, 0)).normalized()
        mid = Vector(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 10.2))
        G.box(mid, (d.length if abs(d.x) > abs(d.y) else 0.06, 0.06 if abs(d.x) > abs(d.y) else d.length, 1.05), "plaster")
        for x_or_y in [k / 5 for k in range(1, 5)] if abs(d.x) > abs(d.y) else [k / 4 for k in range(1, 4)]:
            pt = Vector((p[0], p[1], 0)) + d * x_or_y
            G.box((pt.x, pt.y, 10.2), (0.12, 0.12, 1.05), "wood_black")
            G.box((pt.x, pt.y, 11.15), (0.4, 0.4, 0.22), "gold")                                       # đầu kèo vàng giữa cột
    # vì kèo dưới mái (taruki) 4 phía
    for k in range(int(2 * (hw + 1.5) / 0.32)):
        x = -hw - 1.5 + k * 0.32
        for s in (-1, 1):
            G.beam((x, s * (by + 0.2), 11.3), (x, s * (hd + 1.55), 11.55), 0.08, 0.1, "wood_brown")
    for k in range(int(2 * (hd + 1.5) / 0.32)):
        y = -hd - 1.5 + k * 0.32
        for s in (-1, 1):
            G.beam((s * (bx + 0.2), y, 11.3), (s * (hw + 1.55), y, 11.55), 0.08, 0.1, "wood_brown")
    G.build(ctx, "KY_haiden_frame", hg, uv=0.8)

    # cửa shoji: mặt chính (−Y cục bộ) mở 3 gian giữa, mặt hồi trái (−X cục bộ, hướng −Y thế giới) mở 2 gian giữa
    G = Geo()
    def bay(x0, x1, y, open_):
        if not open_:
            m = (x0 + x1) / 2
            shoji_panel(G, x0 + 0.18, m + 0.02, y, Z_DECK + 0.1, 9.42)
            shoji_panel(G, m - 0.02, x1 - 0.18, y + 0.05, Z_DECK + 0.1, 9.42)
    for k in range(5):
        bay(xs[k], xs[k + 1], -by, k in (0, 4))
        bay(xs[k], xs[k + 1], by, False)
    G.build(ctx, "KY_haiden_shoji_long", hg, uv=0.8)
    G = Geo()
    for k in range(4):
        bay(ys[k], ys[k + 1], 0.0, k in (0, 3))
    G.build(ctx, "KY_haiden_shoji_left", hg, uv=0.8, location=(-bx, 0, 0), rz=-math.pi / 2)
    G = Geo()
    for k in range(4):
        bay(ys[k], ys[k + 1], 0.0, False)
    G.build(ctx, "KY_haiden_shoji_right", hg, uv=0.8, location=(bx, 0, 0), rz=math.pi / 2)

    # lan can engawa (chừa lối bậc giữa mặt chính)
    G = Geo()
    rail = [((-hw + 0.12, -hd + 0.12), (-1.7, -hd + 0.12)), ((1.7, -hd + 0.12), (hw - 0.12, -hd + 0.12)),
            ((hw - 0.12, -hd + 0.12), (hw - 0.12, hd - 0.12)), ((hw - 0.12, hd - 0.12), (-hw + 0.12, hd - 0.12)),
            ((-hw + 0.12, hd - 0.12), (-hw + 0.12, -hd + 0.12))]
    for (p, q) in rail:
        d = Vector((q[0] - p[0], q[1] - p[1], 0))
        k = max(1, int(d.length / 1.0))
        for i in range(k + 1):
            pt = Vector((p[0], p[1], 0)) + d * (i / k)
            G.box((pt.x, pt.y, Z_DECK + 0.45), (0.1, 0.1, 0.9), "wood_black")
        for z, w in ((Z_DECK + 0.86, 0.1), (Z_DECK + 0.45, 0.06)):
            G.beam((p[0], p[1], z), (q[0], q[1], z), w, w, "wood_black")
        for pt in (p, q):
            G.lathe(Matrix.Translation((pt[0], pt[1], Z_DECK + 0.9)), [(0.07, 0), (0.09, 0.06), (0.05, 0.14), (0.0, 0.2)], 8, "gold")
    # bậc gỗ trước + 2 cột hiên karahafu + dầm cong (koryo) viền vàng
    nst = 6
    for i in range(nst):
        z = Z_DECK - (Z_DECK - Z_COURT) * (i + 1) / (nst + 0.0)
        y = -hd - 0.35 * (i + 0.5)
        G.box((0, y, z + 0.08), (3.2, 0.38, 0.12), "wood_brown")
    for s in (-1, 1):
        G.beam((s * 1.62, -hd, Z_DECK), (s * 1.62, -hd - 2.1, Z_COURT), 0.12, 0.35, "wood_black")
        M = Matrix.Translation((s * 1.75, -6.75, 0))
        G.cyl(M, 0.16, 0.16, Z_COURT, 10.25, 12, "wood_black")
        for z0, z1 in ((Z_COURT, Z_COURT + 0.2), (9.4, 9.55), (10.1, 10.25)):
            G.cyl(M, 0.18, 0.18, z0, z1, 12, "gold")
        G.box((s * 1.75, -6.75, 5.1), (0.5, 0.5, 0.2), "stone", c=0.03)
        G.beam((s * 1.75, -6.75, 9.9), (s * 1.75, -by, 9.9), 0.16, 0.22, "wood_black")
    G.tube([(x, -6.75, 9.95 + 0.25 * math.cos(math.pi * x / 4.4)) for x in [-2.0 + 4.0 * k / 12 for k in range(13)]], 0.13, 8, "wood_black")
    G.tube([(x, -6.86, 9.95 + 0.25 * math.cos(math.pi * x / 4.4) - 0.1) for x in [-2.0 + 4.0 * k / 12 for k in range(13)]], 0.035, 6, "gold")
    G.build(ctx, "KY_haiden_rails_steps", hg, uv=0.8)

    # mái chính irimoya + chidori-hafu + karahafu (module dùng chung _jp_roof_kit)
    rm = [ctx.mats["roof_tile"], ctx.mats["roof_trim"], ctx.mats["gold"]]
    roof = rk.build_irimoya_roof("KY_haiden_roof", width=W, depth=D, eave_z=Z_EAVE, ridge_z=Z_RIDGE, overhang=1.7,
                                 gable_frac=0.60, tile_pitch=0.40, onigawara_h=1.15, mats=rm, scene=ctx.scene)
    roof.parent = hg
    chid = rk.build_irimoya_roof("KY_haiden_chidori", width=6.4, depth=4.6, eave_z=13.6, ridge_z=17.2, overhang=0.4,
                                 gable_frac=0.95, break_frac=0.25, tile_pitch=0.40, onigawara_h=0.8, mats=rm,
                                 gables=(1,), scene=ctx.scene)
    chid.location = (0.0, -(hd - 0.2), 0.0)
    chid.rotation_euler = (0, 0, -math.pi / 2)
    chid.parent = hg
    kara = rk.build_karahafu("KY_haiden_karahafu", width=4.4, depth=3.4, eave_z=10.15, crest_z=12.35, overhang=0.35,
                             tile_pitch=0.24, mats=rm, scene=ctx.scene)
    kara.location = (0.0, -5.45, 0.0)
    kara.parent = hg
    for ob in (roof, chid, kara):
        uv_box(ob.data, 0.6)
    return hg


def build_chozuya(ctx, parent):
    cg = group(ctx, "KY_chozuya_grp", parent, location=(CHOZUYA_C[0], CHOZUYA_C[1], Z_COURT), rz=0.0)
    G = Geo()
    G.box((0, 0, 0.08), (3.0, 2.4, 0.16), "flag", c=0.03)
    for x in (-1.25, 1.25):
        for y in (-0.95, 0.95):
            G.cyl(Matrix.Translation((x, y, 0)), 0.09, 0.085, 0.16, 2.95, 8, "bamboo_yellow")
            for z in (0.7, 1.3, 1.9, 2.5):
                G.cyl(Matrix.Translation((x, y, 0)), 0.1, 0.1, z, z + 0.05, 8, "bamboo_yellow")
    for y in (-0.95, 0.95):
        G.tube([(-1.45, y, 2.85), (1.45, y, 2.85)], 0.07, 8, "bamboo_yellow")
    for x in (-1.25, 1.25):
        G.tube([(x, -1.1, 2.85), (x, 1.1, 2.85)], 0.06, 8, "bamboo_yellow")
    # mái tre 2 dốc: cây tre xếp sát chạy xuôi dốc
    for s in (-1, 1):
        k = 0
        x = -1.7
        while x <= 1.7:
            G.tube([(x, s * 1.5, 2.72), (x, 0.0, 3.55)], 0.046, 6, "bamboo_yellow", cap=True)
            x += 0.094
            k += 1
        G.tube([(-1.75, s * 1.3, 2.83), (1.75, s * 1.3, 2.83)], 0.045, 6, "bamboo_green")
    G.tube([(-1.8, 0, 3.6), (1.8, 0, 3.6)], 0.09, 10, "bamboo_yellow")
    # rào tre thấp 3 phía
    for (p, q) in (((-1.3, 1.05), (1.3, 1.05)), ((-1.3, -1.05), (-1.3, 1.05)), ((1.3, -1.05), (1.3, 1.05))):
        d = Vector((q[0] - p[0], q[1] - p[1], 0))
        k = int(d.length / 0.075)
        for i in range(k + 1):
            pt = Vector((p[0], p[1], 0)) + d * (i / k)
            G.cyl(Matrix.Translation((pt.x, pt.y, 0)), 0.026, 0.026, 0.16, 1.0 + 0.04 * ((i % 3) - 1), 5, "bamboo_yellow")
        for z in (0.45, 0.85):
            G.tube([(p[0], p[1], z), (q[0], q[1], z)], 0.03, 6, "bamboo_green")
    G.build(ctx, "KY_chozuya_frame", cg, uv=1.2)
    G = Geo()
    G.box((0, 0, 0.3), (1.0, 0.5, 0.3), "stone", c=0.04)
    G.chamfer_box(Matrix.Translation((0, 0, 0.75)), 0.75, 0.38, 0.26, 0.05, "stone")
    G.box((0, 0, 1.0), (1.3, 0.56, 0.02), "water")
    G.tube([(0.0, 0.9, 1.15), (0.0, 0.5, 1.12), (0.0, 0.2, 1.05)], 0.04, 6, "bamboo_green")      # máng tre (kakehi)
    G.build(ctx, "KY_chozuya_basin", cg, uv=1.0)
    return cg


def build_belfry(ctx, parent):
    bg = group(ctx, "KY_belfry_grp", parent, location=(BELFRY_C[0], BELFRY_C[1], Z_COURT), rz=0.0)
    G = Geo()
    G.box((0, 0, 0.15), (3.1, 3.1, 0.3), "stone", c=0.04)
    # hakama: váy gỗ loe, ván dọc
    lo, hi, z0, z1 = 1.38, 1.08, 0.3, 1.95
    for k in range(4):
        a = k * math.pi / 2
        Rm = Matrix.Rotation(a, 4, "Z")
        n = 14
        for i in range(n):
            t0, t1 = i / n, (i + 0.94) / n
            p = [(-lo + 2 * lo * t0, -lo, z0), (-lo + 2 * lo * t1, -lo, z0), (-hi + 2 * hi * t1, -hi, z1), (-hi + 2 * hi * t0, -hi, z1)]
            vs = [G.bm.verts.new(Rm @ Vector(q)) for q in p]
            G.face(vs, "wood_brown")
        for z, r in ((z0 + 0.05, lo - 0.02), (z1 - 0.05, hi + 0.01)):
            G.beam(Rm @ Vector((-r, -r, z)), Rm @ Vector((r, -r, z)), 0.1, 0.1, "wood_black")
    G.box((0, 0, z1 + 0.05), (2.5, 2.5, 0.1), "wood_brown")
    for x in (-0.95, 0.95):
        for y in (-0.95, 0.95):
            G.cyl(Matrix.Translation((x, y, 0)), 0.11, 0.11, z1, 3.55, 10, "wood_black")
    for (p, q) in (((-1.2, -1.2), (1.2, -1.2)), ((1.2, -1.2), (1.2, 1.2)), ((1.2, 1.2), (-1.2, 1.2)), ((-1.2, 1.2), (-1.2, -1.2))):
        G.beam((p[0], p[1], z1 + 0.55), (q[0], q[1], z1 + 0.55), 0.07, 0.07, "wood_black")
        G.beam((p[0], p[1], 3.45), (q[0], q[1], 3.45), 0.16, 0.18, "wood_black")
    G.beam((-1.0, 0, 3.3), (1.0, 0, 3.3), 0.14, 0.14, "wood_black")
    G.build(ctx, "KY_belfry_frame", bg, uv=0.9)
    G = Geo()
    G.lathe(Matrix.Translation((0, 0, 2.15)), [(0.0, 0.95), (0.18, 0.95), (0.32, 0.88), (0.38, 0.6), (0.42, 0.2), (0.48, 0.02),
                                               (0.44, 0.0)], 16, "bronze")
    G.tube([(0, -0.08, 3.12), (0, 0, 3.3), (0, 0.08, 3.12)], 0.04, 6, "bronze")
    G.build(ctx, "KY_belfry_bell", bg, uv=1.0, smooth=True)
    rm = [ctx.mats["roof_tile"], ctx.mats["roof_trim"], ctx.mats["gold"]]
    roof = rk.build_irimoya_roof("KY_belfry_roof", width=2.3, depth=2.3, eave_z=Z_COURT + 3.55, ridge_z=Z_COURT + 4.8,
                                 overhang=0.75, gable_frac=0.55, tile_pitch=0.26, fascia_h=0.22, onigawara_h=0.42,
                                 mats=rm, scene=ctx.scene)
    roof.location = (0, 0, -Z_COURT)
    roof.parent = bg
    uv_box(roof.data, 0.7)
    return bg


def build_shrine(ctx, parent):
    g = group(ctx, "KY_shrine_buildings_grp", parent)
    build_haiden(ctx, g)
    build_chozuya(ctx, g)
    return g


# ---------------- 5. đồi, thềm + tháp 5 tầng, phong, trúc, đá rêu ----------------

def tint_material(m, rgb):
    """Nhân màu nền texture (glTF xuất thành baseColorFactor)."""
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or not bsdf.inputs["Base Color"].is_linked:
        return
    src = bsdf.inputs["Base Color"].links[0].from_socket
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(src, mix.inputs["A"])
    mix.inputs["B"].default_value = (*rgb, 1.0)
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])


def crimson_leaves(img):
    """A8 + tinh chỉnh đá/rêu gốc Pixal3D: đẩy lá cam/đỏ sang đỏ thẫm; hạ mảng đá bạc trắng & rêu chói ở chân về xám đá núi & rêu xanh trầm."""
    import numpy as np
    px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)
    r, g, b = px[:, 0].copy(), px[:, 1].copy(), px[:, 2].copy()
    mx, mn = px[:, :3].max(1), px[:, :3].min(1)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    f_leaf = np.clip((sat - 0.3) / 0.3, 0, 1) * np.clip((mx - 0.3) / 0.2, 0, 1) * ((r >= g) & (g >= b * 0.8))
    px[:, 1] = g * (1.0 - 0.55 * f_leaf)
    px[:, 2] = b * (1.0 - 0.45 * f_leaf)
    # Làm trầm phần rêu xanh chói trên gốc Pixal3D về rêu rừng trầm tự nhiên
    f_moss = (1.0 - f_leaf) * np.clip((g - np.maximum(r, b)) / 0.08, 0, 1) * np.clip((mx - 0.16) / 0.18, 0, 1)
    px[:, 0] *= (1.0 - 0.38 * f_moss)
    px[:, 1] *= (1.0 - 0.34 * f_moss)
    px[:, 2] *= (1.0 - 0.48 * f_moss)
    # Hạ bớt mảng đá xám nhợt/lóa xanh lơ ở chân Pixal3D cho tiệp với đá núi granite xám trầm
    f_pale_rock = (1.0 - f_leaf) * (1.0 - f_moss) * np.clip((0.24 - sat) / 0.16, 0, 1) * np.clip((mx - 0.30) / 0.22, 0, 1)
    px[:, 0] *= (1.0 - 0.28 * f_pale_rock)
    px[:, 1] *= (1.0 - 0.30 * f_pale_rock)
    px[:, 2] *= (1.0 - 0.35 * f_pale_rock)
    img.pixels[:] = px.ravel()
    img.pack()


def import_sculpt(ctx, file_stem, name, parent, loc, rz, target_tris, height=None, size=None, mat_name=None, tint=None,
                  drop=None, tilt_x_deg=0.0, bake_rot=False, recolor=None):
    """Nhập .glb TRELLIS, gộp, giảm lưới tới target_tris, đặt gốc ở tâm đáy, mặt trước −Y → rz.
    `height`: co đều theo chiều cao; `size` (rộng X, sâu Y, cao Z cục bộ): co từng trục (đồi phải nằm gọn mép sa bàn).
    `drop(co)`: bỏ đỉnh thừa (toạ độ gốc của file); `tilt_x_deg`: xoay bù khung camera của Pixal3D (nhìn xuống ~20°).
    `bake_rot`: `name` là nhóm mang hướng rz, lưới con `<name>_mesh` nướng sẵn phép xoay (hộp bao glTF sát hình thật)."""
    path = SCULPT_DIR / f"{file_stem}.glb"
    if not path.is_file():
        if not ctx.allow_missing_sculpts:
            raise FileNotFoundError(f"Thiếu chi tiết nặn TRELLIS: {path}")
        G = Geo()
        G.lathe(Matrix(), [(0.5, 0.0), (0.4, 0.6), (0.0, 1.0)], 8, "moss")
        ob = G.build(ctx, name, parent)
        ob.scale = size if size else (height, height, height)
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
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    if drop is not None:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if drop(v.co)], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
    if tilt_x_deg:
        ob.data.transform(Matrix.Rotation(math.radians(tilt_x_deg), 4, "X"))
    ob.data.calc_loop_triangles()
    n = len(ob.data.loop_triangles)
    if n > target_tris:
        mod = ob.modifiers.new("dec", "DECIMATE")
        mod.ratio = target_tris / n
        bpy.ops.object.modifier_apply(modifier=mod.name)
    vs = [v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    d = hi - lo
    sc = (size[0] / d.x, size[1] / d.y, size[2] / d.z) if size else (height / d.z,) * 3
    ob.data.transform(Matrix.Diagonal((*sc, 1.0)) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    for p in ob.data.polygons:
        p.use_smooth = True
    for i, m in enumerate(ob.data.materials):
        if m is not None:
            m.name = f"{mat_name or name}_baked_{i}"
            if tint:
                tint_material(m, tint)
            if recolor:
                for nd in m.node_tree.nodes:
                    if nd.type == "TEX_IMAGE" and nd.image is not None and nd.image.colorspace_settings.name == "sRGB":
                        recolor(nd.image)
    ob.rotation_mode = "XYZ"
    if bake_rot:
        grp = group(ctx, name, parent, location=loc, rz=rz)
        ob.data.transform(Matrix.Rotation(rz, 4, "Z"))
        ob.name = ob.data.name = f"{name}_mesh"
        ob.rotation_euler = (0, 0, -rz)
        ob.parent = grp
        return grp
    ob.name = ob.data.name = name
    ob.location = loc
    ob.rotation_euler = (0, 0, rz)
    ob.parent = parent
    return ob


def bamboo_grove(ctx, name, parent, spots, h_range, rng, top_max=25.5):
    """Khóm trúc: thân có đốt, ngả nhẹ, cụm lá thẻ dày từ 30% thân trở lên (A9). spots: [(x, y)], gốc trên mặt đất (raycast).
    top_max: chặn ngọn (trúc trên đồi cao không vượt chóp tháp)."""
    G = Geo()
    for (x, y) in spots:
        z0 = ground_z(ctx, x, y) - 0.1
        h = min(rng.uniform(*h_range), top_max - z0)
        lean = Vector((rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), 1.0)).normalized()
        bend = Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), 0))
        r = rng.uniform(0.055, 0.085)
        pts = [Vector((x, y, z0)) + lean * (h * t) + bend * (t * t) for t in [k / 10 for k in range(11)]]
        G.tube(pts, [r * (1 - 0.4 * k / 10) for k in range(11)], 6, "bamboo_green")
        for k in range(2, 10):
            p = pts[k]
            G.cyl(Matrix.Translation(p), r * 1.18, r * 1.18, -0.02, 0.02, 6, "bamboo_green")
        for k in range(3, 11):
            p = pts[k]
            for _ in range(4):
                a = rng.uniform(0, 2 * math.pi)
                d = Vector((math.cos(a), math.sin(a), 0.3))
                tip = p + d * rng.uniform(0.5, 1.3)
                for j in range(rng.randint(14, 20)):
                    b = a + rng.uniform(-1.5, 1.5)
                    ld = Vector((math.cos(b), math.sin(b), rng.uniform(-0.9, -0.2))).normalized()
                    side = ld.cross(Vector((0, 0, 1))).normalized() * 0.06
                    q0 = tip.lerp(p, rng.uniform(0.0, 0.6)) + Vector((0, 0, rng.uniform(-0.25, 0.25)))
                    q1 = q0 + ld * rng.uniform(0.4, 0.65)
                    vs = [G.bm.verts.new(v) for v in (q0 + side, q1, q0 - side)]
                    G.face(vs, "bamboo_leaf")
                G.beam(p, tip, 0.015, 0.015, "bamboo_green")
    return G.build(ctx, name, parent, uv=1.5)


def build_pagoda(ctx, parent):
    """Tháp 5 tầng trên gò đồi sau (A2): chỉ bệ móng đá sát chân. A10: tường vôi trắng cao hơn, mái mỏng vươn nhẹ, lan can mảnh."""
    pg = group(ctx, "KY_pagoda", parent, location=(PAGODA_C[0], PAGODA_C[1], Z_PAGODA), rz=math.pi / 2)
    rm = [ctx.mats["roof_tile"], ctx.mats["roof_trim"], ctx.mats["roof_trim"]]          # concept: mái tháp không viền vàng
    step, wall_h = 1.7, 1.05
    G = Geo()
    G.box((0, 0, -0.2), (3.4, 3.4, 1.0), "stone", c=0.06)                                         # bệ móng chìm 0,7 m vào gò
    G.box((0, 0, 0.33), (3.05, 3.05, 0.08), "stone", c=0.02)
    for i in range(5):
        hw = (2.84 - 0.27 * i) / 2
        z = 0.3 + step * i
        zb = z if i == 0 else z - 0.25                                                             # chân tường chìm dưới mái tầng dưới
        G.box((0, 0, (zb + z + wall_h) / 2), (2 * hw, 2 * hw, z + wall_h - zb), "plaster")
        for sx in (-1, 1):
            for sy in (-1, 1):
                G.box((sx * hw, sy * hw, z + wall_h / 2), (0.13, 0.13, wall_h + 0.02), "wood_black")
        for zz in (z + 0.04, z + wall_h - 0.04):
            for s in (-1, 1):
                G.box((0, s * hw, zz), (2 * hw + 0.08, 0.1, 0.08), "wood_black")
                G.box((s * hw, 0, zz), (0.1, 2 * hw + 0.08, 0.08), "wood_black")
        for k in range(4):                                                                         # cửa giữa + 2 cửa sổ mắt cáo mỗi mặt
            Rm = Matrix.Rotation(k * math.pi / 2, 4, "Z")
            G.box((0, 0, 0), (0.5, 0.05, 0.66), "wood_brown", M=Rm @ Matrix.Translation((0, -hw - 0.01, z + 0.48)))
            for sx in (-1, 1):
                G.box((0, 0, 0), (0.05, 0.05, 0.7), "wood_black", M=Rm @ Matrix.Translation((sx * hw * 0.3, -hw - 0.02, z + 0.5)))
                for j in range(3):
                    G.box((0, 0, 0), (0.022, 0.04, 0.34), "wood_black",
                          M=Rm @ Matrix.Translation((sx * hw * 0.64 + (j - 1) * 0.09, -hw - 0.02, z + 0.56)))
        G.box((0, 0, z + wall_h + 0.06), (2 * hw + 0.34, 2 * hw + 0.34, 0.12), "wood_black", c=0.02)   # dải đấu củng mỏng
        if i >= 1:                                                                                  # ban công + lan can mảnh
            bw = hw + 0.32
            G.box((0, 0, z + 0.02), (2 * bw, 2 * bw, 0.07), "wood_brown")
            for (p, q) in (((-bw, -bw), (bw, -bw)), ((bw, -bw), (bw, bw)), ((bw, bw), (-bw, bw)), ((-bw, bw), (-bw, -bw))):
                G.beam((p[0], p[1], z + 0.36), (q[0], q[1], z + 0.36), 0.045, 0.045, "wood_black")
                for t in (0.0, 0.2, 0.4, 0.6, 0.8):
                    G.box((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + 0.2), (0.04, 0.04, 0.34), "wood_black")
        eave = z + wall_h + 0.15
        roof = rk.build_hogyo_roof(f"KY_pagoda_roof_{i}", width=2 * hw + 0.3, eave_z=eave, apex_z=eave + 0.7,
                                   overhang=0.72 - 0.03 * i, tile_pitch=0.34, fascia_h=0.14, mats=rm, scene=ctx.scene)
        roof.parent = pg
        uv_box(roof.data, 0.8)
    G.build(ctx, "KY_pagoda_body", pg, uv=0.9)
    # sorin: roban, fukubachi, ukebana, 9 vòng, suien, ryusha, hōju
    G = Geo()
    zt = 0.3 + step * 4 + wall_h + 0.15 + 0.45
    G.box((0, 0, zt + 0.15), (0.75, 0.75, 0.3), "bronze", c=0.03)
    G.lathe(Matrix.Translation((0, 0, zt + 0.3)), [(0.32, 0.0), (0.36, 0.12), (0.30, 0.26), (0.12, 0.32)], 14, "bronze")
    G.lathe(Matrix.Translation((0, 0, zt + 0.6)), [(0.12, 0.0), (0.32, 0.12), (0.30, 0.2)], 14, "bronze")
    G.cyl(Matrix(), 0.06, 0.05, zt + 0.6, zt + 3.4, 8, "bronze")
    for k in range(9):
        r = 0.32 - 0.012 * k
        G.lathe(Matrix.Translation((0, 0, zt + 0.95 + 0.2 * k)), [(0.05, 0.0), (r, 0.03), (r, 0.08), (0.05, 0.11)], 14, "bronze")
    for k in range(4):
        Rm = Matrix.Rotation(k * math.pi / 2, 4, "Z")
        vs = [G.bm.verts.new(Rm @ Vector(p)) for p in ((0.05, 0, zt + 2.85), (0.32, 0, zt + 2.95), (0.24, 0, zt + 3.2), (0.05, 0, zt + 3.15))]
        G.face(vs, "bronze")
    G.lathe(Matrix.Translation((0, 0, zt + 3.25)), [(0.0, 0.0), (0.1, 0.06), (0.0, 0.18), (0.07, 0.22), (0.0, 0.42)], 12, "gold")
    G.build(ctx, "KY_pagoda_sorin", pg, uv=1.0, smooth=True)
    return pg


# ---------------- đồi sau v2: gò kín dựng bằng code (phản hồi A1, Ruling R10) ----------------

def _ss(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3.0 - 2.0 * t)


def hill_h(x, y):
    """Độ cao đồi sau trên mặt sân trên (m). Đỉnh tròn sau-trái + vai núi + thềm phẳng rộng đỡ Tháp 5 tầng (PAGODA_C)
    cùng sườn đồi chính trục y = 13,70 đỡ trọn cầu thang đá nghi lễ."""
    def dome(cx, cy, h, rx, ry):
        d2 = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
        return h * (1.0 - d2) ** 2 if d2 < 1.0 else 0.0
    cheb = max(abs(x - PAGODA_C[0]), abs(y - PAGODA_C[1]))
    h_p = Z_PAGODA - Z_COURT
    flat = 1.0 if cheb <= 3.05 else 0.0
    mound = h_p if flat else h_p * _ss(1.0 - (cheb - 3.05) / (7.6 if x > PAGODA_C[0] else 3.8))
    # Dải sườn nghiêng chính trục dọc cầu thang đá lên tháp (y ∈ [11,6; 15,8], x ∈ [-5,0; +2,9])
    if -5.4 <= x <= 3.1 and 11.4 <= y <= 16.0:
        t_st = min(1.0, max(0.0, (2.60 - x) / (2.60 - (-4.70))))
        ramp_h = h_p * t_st
        wy = _ss(min((y - 11.4) / 0.95, (16.0 - y) / 0.95))
        wx = _ss(min((3.1 - x) / 0.65, (x - (-5.4)) / 0.65))
        w_ramp = wx * wy
        mound = mound * (1.0 - w_ramp) + ramp_h * w_ramp
    h = max(
        dome(-12.9, 12.2, 15.6, 5.8, 5.6),
        dome(-9.4, 16.2, 12.0, 6.8, 4.8),
        dome(-10.2, 14.0, 11.2, 4.6, 4.2),
        mound,
    )
    h += (1.0 - flat) * 0.26 * nz(x * 0.8, y * 0.8, 3.0) * min(1.0, h / 2.0)
    h *= _ss((y - HILL_Y0) / 0.80)
    return max(0.0, h)


def build_rear_hill(ctx, parent):
    """Gò kín: lưới cao độ + váy 4 phía xuống z 0 + đáy phẳng (manifold). Mặt cắt ở mép sau sa bàn (Y_BACK) chia vỉa
    đất sét → đất đen → mép rêu, nối liền lớp đất cắt; mặt dốc đứng phủ đá rêu."""
    x0, x1, y0, y1, nx, ny = -HALF - 0.02, 3.1, HILL_Y0, Y_BACK + 0.02, 72, 42
    G = Geo()
    zf = lambda x, y: Z_COURT - 0.06 + hill_h(x, y)  # noqa: E731
    g = [[G.bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, zf(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)))
          for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            q = [g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]]
            n = (q[2].co - q[0].co).cross(q[3].co - q[1].co).normalized()
            G.face(q, "cliff" if abs(n.z) < 0.5 else "moss")
    border = [g[0][i] for i in range(nx + 1)] + [g[j][nx] for j in range(1, ny + 1)] + \
             [g[ny][i] for i in range(nx - 1, -1, -1)] + [g[j][0] for j in range(ny - 1, 0, -1)]
    cols = []
    for v in border:
        zt = v.co.z
        cols.append([G.bm.verts.new((v.co.x, v.co.y, z)) for z in (Z_EARTH, zt - 1.2, zt - 0.3)] + [v])
    bands = ("soil_clay", "soil_top", "moss")
    for k in range(len(cols)):
        a, b = cols[k], cols[(k + 1) % len(cols)]
        for lv in range(3):
            G.face([a[lv], b[lv], b[lv + 1], a[lv + 1]], bands[lv])
    G.face([c[0] for c in reversed(cols)], "soil_clay")
    assert all(e.is_manifold for e in G.bm.edges), "đồi sau phải là khối kín"
    ob = G.build(ctx, "KY_rear_hill", parent, uv=0.4, smooth=True)
    for p in ob.data.polygons[nx * ny:]:                                   # váy mặt cắt giữ cạnh sắc
        p.use_smooth = False
    return ob


def build_hill_pagoda_flora(ctx, parent):
    g = group(ctx, "KY_nature_pagoda_grp", parent)
    rng = ctx.rng
    hg = group(ctx, "KY_rear_hill_grp", g)
    hill = build_rear_hill(ctx, hg)
    add_ground(ctx, hill)

    # đá TRELLIS kín (cụm đá rêu) — 2 biến thể màu tối, dùng cho mỏm đồi + đá tảng (A1, A6). Hộp đơn vị, co từng trục khi rải.
    src_a = import_sculpt(ctx, "e3v3_rock_cluster", "KY_rock_src_a", g, loc=(0, 0, -50), rz=0.0, target_tris=3_000,
                          size=(1.0, 1.0, 1.0), mat_name="KY_rock_moss_dark", tint=(0.30, 0.32, 0.27))
    src_b = import_sculpt(ctx, "e3v3_rock_cluster", "KY_rock_src_b", g, loc=(0, 0, -50), rz=0.0, target_tris=2_400,
                          size=(1.0, 1.0, 1.0), mat_name="KY_rock_grey_moss", tint=(0.36, 0.35, 0.31))

    def place(src, name, parent_, loc, size, rz=0.0, tilt=(0.0, 0.0)):
        o = src.copy()
        o.name = name
        o.rotation_mode = "XYZ"
        o.location = loc
        o.rotation_euler = (tilt[0], tilt[1], rz)
        o.scale = size
        o.parent = parent_
        ctx.scene.collection.objects.link(o)
        return o

    # mỏm đồi: đỉnh tròn + 3 mỏm đá che sườn nam dốc đứng (sau mái bái điện, hộp bao y ≥ 9,4)
    sz = Z_COURT + hill_h(-12.2, 11.4)
    place(src_b, "KY_moss_hill_peak_0", hg, (-12.2, 11.4, sz - 1.7), (3.6, 3.0, 3.4))
    place(src_b, "KY_moss_hill_peak_1", hg, (-10.4, 10.15, Z_COURT - 0.3), (3.2, 1.5, 6.0), rz=math.pi)
    place(src_a, "KY_moss_hill_peak_2", hg, (-5.0, 10.3, Z_COURT - 0.3), (2.0, 1.6, 5.4))
    place(src_b, "KY_moss_hill_peak_3", hg, (-13.0, 10.0, Z_COURT - 0.3), (2.0, 1.2, 8.0), rz=math.pi)

    build_pagoda(ctx, g)
    # Khuôn viên Tháp 5 tầng chính trục y = PAGODA_C[1] (13,70 m):
    # Thềm sân đá 5,8×5,8 m bao quanh chân tháp + cầu thang đá nghi lễ Ishidan rộng 2,20 m (22 bậc) thẳng tắp chính tâm cửa tháp
    # + 2 tường má kè dốc liền mạch có dầm đá ốp đỉnh & 4 trụ đá góc (oyabashira) — tuyệt đối 0 lệch trục, 0 đá dư!
    G = Geo()
    st_x0, st_x1 = 2.60, -4.70
    st_y = PAGODA_C[1]
    st_w = 2.20
    n_steps = 22
    z_bot_st = Z_COURT
    z_top_st = Z_PAGODA + 0.06
    dz_st = (z_top_st - z_bot_st) / n_steps
    dx_st = (st_x0 - st_x1) / n_steps

    # 1) 22 bậc đá bản rộng 2,20 m ăn sâu vào sườn đồi (0 hở gầm)
    for i in range(n_steps):
        xc = st_x0 - dx_st * (i + 0.5)
        zt = z_bot_st + dz_st * (i + 1)
        zb = min(Z_COURT - 0.18, zt - 1.55)
        G.box((xc, st_y, (zt + zb) * 0.5), (dx_st + 0.16, st_w, zt - zb), "flag" if i % 2 == 0 else "stone", c=0.02)

    # 2) 2 tường má kè dốc liền mạch (sode-ishigaki) + dầm đá mũ dốc mượt (đồng bộ phong cách cầu thang chính phía trước!)
    run_st = st_x0 - st_x1
    slope_st = lambda s: z_bot_st + (z_top_st - z_bot_st) * (s / run_st) + 0.32  # noqa: E731
    stone_wall(G, rng, (st_x0 + 0.15, st_y - st_w * 0.5 - 0.42), (st_x1, st_y - st_w * 0.5 - 0.42),
               lambda s: Z_COURT - 0.25, slope_st, "poly", out=-1, batter=0.0, thick=0.42, moss=0.35)
    stone_wall(G, rng, (st_x1, st_y + st_w * 0.5 + 0.42), (st_x0 + 0.15, st_y + st_w * 0.5 + 0.42),
               lambda s: Z_COURT - 0.25, lambda s: slope_st(run_st + 0.15 - s), "poly", out=-1, batter=0.0, thick=0.42, moss=0.35)
    for sy in (-1, 1):
        yc = st_y + sy * (st_w * 0.5 + 0.21)
        a_pt = Vector((st_x0 + 0.15, yc, z_bot_st + 0.50))
        b_pt = Vector((st_x1, yc, z_top_st + 0.48))
        G.beam(a_pt, b_pt, 0.48, 0.18, "flag")
        # Trụ đá đầu cầu thang (chân thang & đỉnh thang)
        for px, pz in ((st_x0 + 0.18, z_bot_st + 0.42), (st_x1 - 0.05, z_top_st + 0.42)):
            G.box((px, yc, pz), (0.50, 0.50, 0.88), "stone", c=0.03)
            G.box((px, yc, pz + 0.48), (0.56, 0.56, 0.10), "flag", c=0.025)

    # 3) Thềm sân đá vuông vức 5,8×5,8 m bao quanh chân Tháp 5 tầng (PAGODA_C = (-7,60; 13,70)) + gờ đá viền sân tháp
    px_c, py_c = PAGODA_C
    G.box((px_c, py_c, z_top_st - 0.72), (5.80, 5.80, 1.44), "flag", c=0.03)
    # Gờ đá thấp viền 3 cạnh sân tháp (trừ mặt cửa +X nơi cầu thang nối thẳng vào)
    G.box((px_c - 2.75, py_c, z_top_st + 0.16), (0.32, 5.80, 0.34), "stone_moss", c=0.02)
    for sy in (-1, 1):
        G.box((px_c, py_c + sy * 2.75, z_top_st + 0.16), (5.80, 0.32, 0.34), "stone_moss", c=0.02)
        G.box((px_c + 2.75, py_c + sy * 2.02, z_top_st + 0.16), (0.32, 1.76, 0.34), "stone_moss", c=0.02)
    G.build(ctx, "KY_pagoda_path_stones", hg, uv=0.6)

    # Nhóm Cây Phong Đỏ Kyoto cổ thụ 3D chuẩn 100% (thay hẳn mesh Pixal3D bị chảy & cành rủ thô cũ)
    maple_grp = group(
        ctx, "KY_maple_on_rock", g,
        location=(MAPLE_BASE_C[0], MAPLE_BASE_C[1], Z_COURT),
        rz=face_camera_rz(*MAPLE_BASE_C),
    )

    # 3 khóm trúc: dời hẳn khóm trúc sát cây phong ra dải núi rộng phía sau Tháp 5 tầng (y ≈ 16,6..17,4)
    def spots(cx, cy, rx, ry, n_, y_lim=Y_BACK - 0.65):
        out = []
        while len(out) < n_:
            x, y = cx + rng.uniform(-rx, rx), cy + rng.uniform(-ry, ry)
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1 and abs(x) < 12.9 and -12.9 < y < y_lim:
                out.append((x, y))
        return out
    bamboo_grove(ctx, "KY_bamboo_grove_left", g, spots(-12.0, -10.6, 1.9, 3.0, 26), (8.0, 10.5), rng)
    bamboo_grove(ctx, "KY_bamboo_grove_hill_mid", g, spots(-12.2, 16.0, 1.4, 0.85, 14), (4.5, 6.8), rng, top_max=24.2)
    bamboo_grove(ctx, "KY_bamboo_grove_hill_right", g, spots(-7.8, 16.85, 3.4, 0.65, 18), (5.5, 7.8), rng, top_max=24.2)

    # A6: đá tảng rêu tối, ít hơn, đa dạng (2 biến thể, co/nghiêng khác nhau); bỏ đá ngoài sông; giữ đá ghềnh sát chân cầu
    land = [(-2.5, -13.2, 0.75), (3.6, -13.35, 0.6), (8.4, -13.2, 0.8), (-9.0, -6.9, 0.7), (7.75, -6.42, 0.56)]
    wall_foot = [(10.90, 12.90, 0.68), (11.28, 13.75, 0.85)]
    rg = group(ctx, "KY_moss_boulders", g)
    for i, (x, y, s) in enumerate(land + wall_foot + [tuple(r) for r in RAPIDS]):
        sx, sy, sz_ = s * rng.uniform(1.1, 1.7), s * rng.uniform(0.9, 1.4), s * rng.uniform(0.7, 1.1)
        if (x, y, s) in RAPIDS:
            z = Z_WATER - 0.3 * sz_
        elif (x, y, s) in wall_foot:
            z = Z_BED + 0.6
        else:
            z = ground_z(ctx, x, y, Z_WATER) - 0.15 * sz_
        place(src_a if i % 2 == 0 else src_b, f"KY_moss_boulder_{i}", rg, (x, y, z), (sx, sy, sz_), rz=rng.uniform(0, 2 * math.pi),
              tilt=(rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18)))
    bpy.data.objects.remove(src_a, do_unlink=True)
    bpy.data.objects.remove(src_b, do_unlink=True)

    # Điền đặc lõi đế gốc Cây Phong Đỏ 360° + cụm đá núi – đá cuội rêu trầm + mạch rễ ôm đá lan xuống sân & bờ sông
    build_maple_root_and_riverbank_rocks(ctx, g, maple_grp)
    return g


# ---------------- 6. chân gốc Cây Phong Đỏ kín 360° & cụm đá núi – rễ ôm đá sân chùa + bờ sông ----------------

def _w4_court_max_x(y: float) -> float:
    """Giới hạn X mặt trong đỉnh tường kè W4 ở cao độ sân trên z = 5,0 m để đá sân không lồi qua mặt ngoài tường."""
    toe_x = 9.5 + 1.3 * (y + 4.5) / 18.5
    return toe_x - 0.52


def _add_poly_stone(
    G: Geo,
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    rz: float,
    rng: random.Random,
    *,
    angular: bool = True,
    stone_mat: str = "stone_lichen",
    z_floor: float | None = None,
) -> None:
    """Đúc 1 tảng đá núi chẻ cạnh hoặc viên đá cuội kín 2-manifold trên 1 vật liệu quang trắc đồng nhất `stone_lichen`
    (tuyệt đối KHÔNG tô mảng tam giác xanh lên mặt đá để không bao giờ bị vệt răng cưa như sơn)."""
    rx, ry, rz_h = radii
    bm_s = bmesh.new()
    T = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rz, 4, "Z")

    n_planes = rng.randint(6, 9) if angular else 0
    planes = []
    for _ in range(n_planes):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        el = rng.uniform(-0.15, 0.72)
        pn = Vector((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el))).normalized()
        planes.append((pn, rng.uniform(0.72, 0.92)))

    pts: list[Vector] = []
    rings_el = (-0.58, -0.28, 0.0, 0.28, 0.56, 0.82)
    for el in rings_el:
        k_az = 12 if abs(el) < 0.65 else 8
        for j in range(k_az):
            az = 2.0 * math.pi * (j + rng.uniform(-0.22, 0.22)) / k_az
            ux = math.cos(az) * math.cos(el)
            uy = math.sin(az) * math.cos(el)
            uz = math.sin(el)
            foot_widen = 1.12 if uz < -0.15 else (1.0 - 0.08 * max(0.0, uz))
            warp = 1.0 + (rng.uniform(-0.16, 0.16) if angular else rng.uniform(-0.08, 0.08))
            u = Vector((ux * foot_widen * warp, uy * foot_widen * warp, uz * warp))
            for pn, pd in planes:
                dt = u.dot(pn)
                if dt > pd:
                    u -= pn * (dt - pd)
            p_local = Vector((u.x * rx, u.y * ry, u.z * rz_h))
            pw = T @ p_local
            if z_floor is not None and uz < -0.4:
                pw.z = min(pw.z, z_floor)
            pts.append(pw)
    pts.append(T @ Vector((rng.uniform(-0.12, 0.12) * rx, rng.uniform(-0.12, 0.12) * ry, 0.88 * rz_h)))
    bot_pt = T @ Vector((0.0, 0.0, -0.58 * rz_h))
    if z_floor is not None:
        bot_pt.z = min(bot_pt.z, z_floor)
    pts.append(bot_pt)

    for p in pts:
        bm_s.verts.new(p)
    res = bmesh.ops.convex_hull(bm_s, input=bm_s.verts)
    junk = set(res.get("geom_interior", [])) | set(res.get("geom_unused", []))
    junk_v = [el for el in junk if isinstance(el, bmesh.types.BMVert) and el.is_valid]
    if junk_v:
        bmesh.ops.delete(bm_s, geom=junk_v, context="VERTS")
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)

    if angular and max(rx, ry, rz_h) >= 0.52:
        bmesh.ops.subdivide_edges(bm_s, edges=list(bm_s.edges), cuts=1, use_grid_fill=True)
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        amp = 0.042 * min(rx, ry, rz_h)
        seed = center[0] * 3.1 + center[1] * 1.7
        for v in bm_s.verts:
            if v.co.z > (z_floor + 0.06 if z_floor is not None else -99.0):
                v.co += v.normal * (amp * nz(v.co.x * 2.4, v.co.y * 2.4, seed + v.co.z * 1.9))
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)

    vmap = {v: G.bm.verts.new(v.co) for v in bm_s.verts}
    for f in bm_s.faces:
        G.face([vmap[v] for v in f.verts], stone_mat)
    bm_s.free()


def _add_moss_tuft(
    G: Geo,
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    rz: float,
    rng: random.Random,
) -> None:
    """Đúc cụm gối rêu nhung tròn mềm 2-manifold (`convex_hull` mượt đặt gọn trong khe đá, 0 giao cắt đồng phẳng, 0 trượt biên)."""
    rx, ry, rzh = radii
    bm_t = bmesh.new()
    T = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rz, 4, "Z")
    for el in (-0.45, -0.15, 0.18, 0.52, 0.80):
        k_az = 12 if abs(el) < 0.6 else 8
        for j in range(k_az):
            az = 2.0 * math.pi * j / k_az
            lobe = 1.0 + 0.16 * math.sin(3.0 * az + center[0]) + 0.10 * math.cos(5.0 * az - center[1])
            w = lobe * (1.0 + rng.uniform(-0.06, 0.06))
            bm_t.verts.new(T @ Vector((math.cos(az) * math.cos(el) * rx * w, math.sin(az) * math.cos(el) * ry * w, math.sin(el) * rzh)))
    bm_t.verts.new(T @ Vector((0.0, 0.0, 0.92 * rzh)))
    bm_t.verts.new(T @ Vector((0.0, 0.0, -0.55 * rzh)))
    res = bmesh.ops.convex_hull(bm_t, input=bm_t.verts)
    junk = set(res.get("geom_interior", [])) | set(res.get("geom_unused", []))
    junk_v = [el for el in junk if isinstance(el, bmesh.types.BMVert) and el.is_valid]
    if junk_v:
        bmesh.ops.delete(bm_t, geom=junk_v, context="VERTS")
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    vmap = {v: G.bm.verts.new(v.co) for v in bm_t.verts}
    for f in bm_t.faces:
        nf = G.face([vmap[v] for v in f.verts], "moss_velvet")
        nf.smooth = True
    bm_t.free()


def _clean_and_ground_pixal3d_maple(maple_grp: bpy.types.Object) -> None:
    """Cắt bỏ dứt điểm tấm phông nền trúc xanh dư phía sau cổ cây của Pixal3D (tuyệt đối KHÔNG kéo dãn làm lòi mảng nhọn),
    giữ nguyên cổ đá mặt trước và thu êm phần chân dưới vào lòng cụm đá mới."""
    import numpy as np

    bpy.context.view_layer.update()
    children = [o for o in maple_grp.children if o.type == "MESH"]
    if not children:
        return
    mob = children[0]
    mw = mob.matrix_world
    inv = mw.inverted()
    me = mob.data
    cx, cy = MAPLE_BASE_C

    img = None
    for m in me.materials:
        if m and m.node_tree:
            for nd in m.node_tree.nodes:
                if nd.type == "TEX_IMAGE" and nd.image is not None:
                    img = nd.image
                    break

    red_verts: set[int] = set()
    green_sheet_verts: set[int] = set()
    if img is not None and me.uv_layers.active is not None:
        iw, ih = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape(ih, iw, 4)
        uv_data = me.uv_layers.active.data
        for poly in me.polygons:
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                u, v_uv = uv_data[li].uv
                r_c, g_c, b_c = px[int((v_uv % 1.0) * (ih - 1)), int((u % 1.0) * (iw - 1)), :3]
                if r_c > 0.25 and r_c > g_c * 1.38 and r_c > b_c * 1.48:
                    red_verts.add(vi)
                elif g_c > r_c * 1.05 and g_c > b_c * 1.15:
                    green_sheet_verts.add(vi)

    for m in me.materials:
        if m:
            m.use_backface_culling = False

    # Khôi phục nguyên bản 100% gốc/thân cây phong Pixal3D (KHÔNG kéo gập biến dạng mặt trước/bên!), chỉ cắt tấm phông trúc xanh dư phía sau y > 9,35 m
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    drop_vs = []
    for vi, v in enumerate(bm.verts):
        if vi in red_verts:
            continue
        wv = mw @ v.co
        dist = math.hypot(wv.x - cx, wv.y - cy)
        if wv.z < 8.85 and wv.y > 9.35 and dist > 1.65:
            drop_vs.append(v)
        elif wv.z < 9.05 and wv.y > 9.15 and dist > 1.48 and vi in green_sheet_verts:
            drop_vs.append(v)
        elif wv.z < 7.55 and wv.x > 7.48 and dist > 1.38:
            drop_vs.append(v)
    if drop_vs:
        bmesh.ops.delete(bm, geom=drop_vs, context="VERTS")

    # Xóa tam giác cầu nối kéo dài ở vết cắt mặt sau (y > 9,05 m) VÀ vạt đáy phẳng ngang hộp cắt Pixal3D
    bm.faces.ensure_lookup_table()
    bad_faces = []
    rot_mw = mw.to_3x3()
    for f in bm.faces:
        wcs = [mw @ v.co for v in f.verts]
        z_lo_f = min(c.z for c in wcs)
        z_hi_f = max(c.z for c in wcs)
        if max(c.y for c in wcs) > 9.05 and z_lo_f < 8.90:
            max_elen = max((wcs[i] - wcs[(i + 1) % len(wcs)]).length for i in range(len(wcs)))
            if max_elen > 0.70:
                bad_faces.append(f)
        elif z_hi_f < 5.98 and min(c.x for c in wcs) > 3.0:
            wn = (rot_mw @ f.normal).normalized() if f.normal.length > 1e-6 else Vector((0, 0, -1))
            if wn.z < -0.52 or (z_hi_f < 5.72 and (z_hi_f - z_lo_f) < 0.07):
                bad_faces.append(f)
    if bad_faces:
        bmesh.ops.delete(bm, geom=bad_faces, context="FACES")

    # Lọc sạch 100% các đảo mảnh vỏ rời lơ lửng (< 140 mặt) ở tầng dưới z < 7,75 m (khử sạch mảnh phẳng nhỏ & vảy đen thừa!)
    bm.faces.ensure_lookup_table()
    visited_f: set[int] = set()
    stray_faces = []
    for f in bm.faces:
        if f.index in visited_f:
            continue
        stack = [f]
        comp = []
        visited_f.add(f.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in visited_f:
                        visited_f.add(nf.index)
                        stack.append(nf)
        if len(comp) < 140:
            z_lo_c = min((mw @ v.co).z for cf in comp for v in cf.verts)
            if z_lo_c < 7.75:
                stray_faces.extend(comp)
    if stray_faces:
        bmesh.ops.delete(bm, geom=stray_faces, context="FACES")

    bm.to_mesh(me)
    bm.free()
    me.update()


def _make_bvh_from_objects(objs: list[bpy.types.Object]) -> BVHTree:
    bpy.context.view_layer.update()
    verts, polys = [], []
    for ob in objs:
        if ob is None or ob.type != "MESH":
            continue
        mw = ob.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in ob.data.vertices]
        polys += [[base + i for i in p.vertices] for p in ob.data.polygons]
    return BVHTree.FromPolygons(verts, polys)


def _drape_root_vein(
    G: Geo,
    bvh: BVHTree,
    xy_ctrl: list[tuple[float, float]],
    z_start: float,
    z_end: float,
    r_start: float,
    r_end: float,
    *,
    n_samples: int = 22,
    seg: int = 8,
    wiggle: float = 0.08,
    seed: float = 0.0,
) -> None:
    """Uốn mạch rễ kín 2-manifold bám sát bề mặt đá/rêu (raycast BVH) rồi cắm êm đầu rễ xuống mặt đất/bờ đá."""
    pts_2d = [Vector((p[0], p[1])) for p in xy_ctrl]
    sampled_xy: list[Vector] = []
    segs = len(pts_2d) - 1
    for i in range(n_samples):
        u = (i / (n_samples - 1)) * segs
        k = min(segs - 1, int(u))
        lt = u - k
        p0 = pts_2d[max(0, k - 1)]
        p1 = pts_2d[k]
        p2 = pts_2d[k + 1]
        p3 = pts_2d[min(segs, k + 2)]
        lt2, lt3 = lt * lt, lt * lt * lt
        xy = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * lt
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * lt2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * lt3
        )
        t_norm = i / (n_samples - 1)
        tang = (p2 - p1).normalized() if (p2 - p1).length > 1e-5 else Vector((1.0, 0.0))
        perp = Vector((-tang.y, tang.x))
        lat = wiggle * math.sin(t_norm * math.pi * 2.6 + seed) * math.sin(t_norm * math.pi)
        sampled_xy.append(xy + perp * lat)

    radii = [
        (r_start * ((1.0 - i / (n_samples - 1)) ** 0.82) + r_end * (i / (n_samples - 1)))
        * (1.0 + 0.14 * math.sin(i * 1.35 + seed * 1.7))
        for i in range(n_samples)
    ]
    surf_z: list[float] = []
    for i, xy in enumerate(sampled_xy):
        hit = bvh.ray_cast(Vector((xy.x, xy.y, 7.15)), Vector((0.0, 0.0, -1.0)))
        hz = hit[0].z if hit[0] is not None else z_end
        surf_z.append(hz)

    z0_anchor = min(z_start, surf_z[0] + radii[0] * 0.30)
    raw_z: list[float] = []
    for i in range(n_samples):
        t = i / (n_samples - 1)
        target_surf = surf_z[i] + radii[i] * 0.18
        if i == 0:
            zc = z0_anchor
        elif t > 0.82:
            w = _ss((t - 0.82) / 0.18)
            zc = target_surf * (1.0 - w) + z_end * w
        else:
            zc = target_surf
        raw_z.append(zc)

    for i in range(1, n_samples):
        raw_z[i] = min(raw_z[i], raw_z[i - 1] + 0.012)
        if i < n_samples - 3:
            raw_z[i] = max(raw_z[i], surf_z[i] + radii[i] * 0.08)

    pts_3d: list[Vector] = []
    for i in range(n_samples):
        t = i / (n_samples - 1)
        z_avg = (raw_z[max(0, i - 1)] + 2.0 * raw_z[i] + raw_z[min(n_samples - 1, i + 1)]) / 4.0
        if 0.12 <= t <= 0.84:
            z_avg = max(z_avg, surf_z[i] + radii[i] * 0.08)
        elif i == n_samples - 1:
            z_avg = z_end
        pts_3d.append(Vector((sampled_xy[i].x, sampled_xy[i].y, z_avg)))

    rings = []
    prev_a = None
    for i, p in enumerate(pts_3d):
        t_vec = (pts_3d[min(i + 1, len(pts_3d) - 1)] - pts_3d[max(i - 1, 0)]).normalized()
        a = t_vec.cross(Vector((0, 0, 1)))
        if a.length < 1e-4:
            a = prev_a if prev_a is not None else Vector((1, 0, 0))
        a.normalize()
        prev_a = a
        b = t_vec.cross(a).normalized()
        r = radii[i] * (1.0 + 0.16 * math.sin(i * 1.9 + seed * 2.1))
        ring = []
        for k in range(seg):
            phi = 2.0 * math.pi * k / seg
            groove = abs(math.sin(2.5 * phi + i * 0.35 + seed))
            flute = 1.0 + 0.22 * (groove * 1.4 - 0.7)
            ring.append(G.bm.verts.new(p + (a * (math.cos(phi) * 1.28 * flute) + b * (math.sin(phi) * 0.76 * flute)) * r))
        rings.append(ring)
    for ir, (ra, rb) in enumerate(zip(rings, rings[1:])):
        for k in range(seg):
            kn = (k + 1) % seg
            # Mặt trên rễ phủ rêu vàng ô-liu, mặt sườn/gầm lộ vỏ gỗ sẫm gân guốc như ảnh gốc!
            phi_f = 2.0 * math.pi * (k + 0.5) / seg
            m_r = "trunk_moss_bark" if math.sin(phi_f) > -0.15 else "trunk_bark"
            G.face([ra[k], ra[kn], rb[kn], rb[k]], m_r)
    G.face(list(reversed(rings[0])), "trunk_moss_bark")
    G.face(rings[-1], "trunk_moss_bark")


def _add_gnarled_bark_limb(
    G: Geo,
    ctrl_pts: list[tuple[float, float, float]],
    r_start: float,
    r_end: float,
    *,
    n_samples: int = 24,
    seg: int = 12,
    flutes: int = 5,
    flute_amp: float = 0.13,
    twist: float = 1.6,
    wiggle: float = 0.05,
    seed: float = 0.0,
    mat_low: str = "trunk_bark",
    mat_high: str = "trunk_bark",
    z_split: float = 6.85,
) -> None:
    """Đúc thân/cành gỗ đặc `2-manifold` có múi gân vỏ cây cổ thụ sần sùi (Catmull-Rom spline + parallel-transport frame)."""
    pts_c = [Vector(p) for p in ctrl_pts]
    segs = len(pts_c) - 1
    pts_3d: list[Vector] = []
    for i in range(n_samples):
        u = (i / (n_samples - 1)) * segs
        k = min(segs - 1, int(u))
        lt = u - k
        p0 = pts_c[max(0, k - 1)]
        p1 = pts_c[k]
        p2 = pts_c[k + 1]
        p3 = pts_c[min(segs, k + 2)]
        lt2, lt3 = lt * lt, lt * lt * lt
        pt = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * lt
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * lt2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * lt3
        )
        t_norm = i / (n_samples - 1)
        if wiggle > 0.0:
            env = math.sin(math.pi * t_norm)
            pt += Vector((
                wiggle * env * math.sin(t_norm * 7.2 + seed),
                wiggle * env * math.cos(t_norm * 6.4 - seed * 1.3),
                wiggle * 0.65 * env * math.sin(t_norm * 5.8 + seed * 0.7),
            ))
        pts_3d.append(pt)

    rings: list[list[bmesh.types.BMVert]] = []
    prev_a: Vector | None = None
    prev_t: Vector | None = None
    for i, p in enumerate(pts_3d):
        t_norm = i / (n_samples - 1)
        t_vec = (pts_3d[min(i + 1, n_samples - 1)] - pts_3d[max(i - 1, 0)]).normalized()
        if prev_a is None:
            ref = Vector((0.0, 1.0, 0.0)) if abs(t_vec.z) > 0.92 else Vector((0.0, 0.0, 1.0))
            a = t_vec.cross(ref).normalized()
        else:
            # Parallel-transport để vòng đỉnh không bao giờ bị xoắn gập khi cành vươn thẳng đứng
            a = prev_a - t_vec * prev_a.dot(t_vec)
            if a.length < 1e-4:
                a = prev_a
            else:
                a.normalize()
        prev_a, prev_t = a, t_vec
        b = t_vec.cross(a).normalized()
        exp_taper = 1.18 if r_start >= 0.70 else 0.85
        r_base = r_start * ((1.0 - t_norm) ** exp_taper) + r_end * t_norm
        # Mấu gân gỗ tự nhiên (burl/knot) dọc thân cành
        r_knot = r_base * (1.0 + 0.11 * math.sin(t_norm * 11.5 + seed * 1.7) + 0.06 * math.cos(t_norm * 21.0 - seed))
        ring = []
        for k in range(seg):
            phi = 2.0 * math.pi * k / seg
            # Khắc rãnh vỏ dọc 3D thật (ridge-noise sắc nét + múi xoắn gân guốc)
            groove = abs(math.sin(0.5 * flutes * phi + t_norm * twist + seed))
            fl = 1.0 + flute_amp * (groove * 1.6 - 0.8) + 0.065 * math.sin(3.0 * phi - t_norm * 2.4 + seed)
            ring.append(G.bm.verts.new(p + (a * math.cos(phi) + b * math.sin(phi)) * (r_knot * fl)))
        rings.append(ring)

    for ir, (ra, rb) in enumerate(zip(rings, rings[1:])):
        z_mid = 0.5 * (pts_3d[ir].z + pts_3d[ir + 1].z)
        for k in range(seg):
            kn = (k + 1) % seg
            phi_f = 2.0 * math.pi * (k + 0.5) / seg
            z_cut = z_split + 0.34 * math.sin(3.0 * phi_f + seed) + 0.16 * math.cos(5.0 * phi_f - seed)
            m_use = mat_low if z_mid < z_cut else mat_high
            G.face([ra[k], ra[kn], rb[kn], rb[k]], m_use)
    G.face(list(reversed(rings[0])), mat_low if pts_3d[0].z < z_split else mat_high)
    G.face(rings[-1], mat_high)


def _build_maple_solid_trunk_and_canopy_boughs(ctx: Ctx, parent: bpy.types.Object) -> tuple[bpy.types.Object, list[tuple[Vector, float, float, float, int]]]:
    """Nhập khối thân – vỏ địa y – rễ rêu vàng – đá granite xám bạc 3D đúc 1:1 từ ảnh gốc (`e3v4_maple_trunk_textured.glb`,
    đã nướng sẵn bộ PBR 2K mượt liền mạch 0 răng cưa) và tự động gắn 26 cụm mây lá Momiji 7 thùy 4 sắc độ lên đúng đầu cành 3D thật!"""
    sculpt_path = SCULPT_DIR / "e3v4_maple_trunk_textured.glb"

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(sculpt_path))
    new_objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new_objs if o.type == "MESH"]
    for o in meshes:
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix()
    for o in new_objs:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = "KY_maple_trunk_solid"
    if ob.name not in ctx.scene.collection.objects:
        ctx.scene.collection.objects.link(ob)

    vs_raw = [v.co.copy() for v in ob.data.vertices]
    x_min, x_max = min(v.x for v in vs_raw), max(v.x for v in vs_raw)
    y_min, y_max = min(v.y for v in vs_raw), max(v.y for v in vs_raw)
    z_min, z_max = min(v.z for v in vs_raw), max(v.z for v in vs_raw)
    dz = max(1e-4, z_max - z_min)
    cx_raw = 0.5 * (x_min + x_max)
    cy_raw = 0.5 * (y_min + y_max)

    target_h = 11.20
    sc = target_h / dz
    rz_hero = face_camera_rz(*MAPLE_BASE_C)
    M_world = (
        Matrix.Translation((MAPLE_BASE_C[0], MAPLE_BASE_C[1], Z_COURT - 0.16))
        @ Matrix.Rotation(rz_hero, 4, "Z")
        @ Matrix.Diagonal((sc, sc, sc, 1.0))
        @ Matrix.Translation((-cx_raw, -cy_raw, -z_min))
    )
    ob.data.transform(M_world)
    # Hàn đỉnh trùng ở biên đảo UV sau khi nhập glTF (UV nằm trên loop nên giữ nguyên 100%, lưới kín 2-manifold 0 cạnh hở!)
    bm_w = bmesh.new()
    bm_w.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm_w, verts=bm_w.verts[:], dist=1e-4)
    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    bm_w.to_mesh(ob.data)
    bm_w.free()
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.data.update()

    # Tự động dò các đầu cành 3D thật ở tầng tán (z >= 9,60 m), giữ khoảng thở thoáng quanh gối thân chữ S (khoe mảng địa y & vỏ nứt!)
    crown_pts = [v.co.copy() for v in ob.data.vertices if v.co.z >= 9.60]
    cx_t, cy_t = MAPLE_BASE_C
    tip_candidates = [
        p for p in crown_pts
        if not (p.z < 11.85 and math.hypot(p.x - (cx_t - 0.55), p.y - (cy_t - 0.15)) < 2.15)
    ]
    if not tip_candidates:
        tip_candidates = crown_pts

    foliage_pads: list[tuple[Vector, float, float, float, int]] = []
    if tip_candidates:
        selected = [max(tip_candidates, key=lambda p: p.z)]
        while len(selected) < 26:
            best_p = max(tip_candidates, key=lambda p: min((p - s).length_squared for s in selected))
            if min((best_p - s).length for s in selected) < 1.05:
                break
            selected.append(best_p)
        for p in selected:
            is_top = p.z >= 13.7
            rx = 1.65 if is_top else 1.48
            ry = 1.50 if is_top else 1.35
            rz = 0.58 if is_top else 0.46
            nc = 148 if is_top else 128
            foliage_pads.append((p + Vector((0.0, 0.0, 0.24)), rx, ry, rz, nc))

    ob.parent = parent
    ob.location = (0.0, 0.0, 0.0)
    ob.rotation_euler = (0.0, 0.0, 0.0)
    return ob, foliage_pads


def _build_momiji_foliage_clouds(
    ctx: Ctx,
    maple_grp: bpy.types.Object,
    foliage_pads: list[tuple[Vector, float, float, float, int]],
    boulder_bvh: BVHTree | None = None,
) -> bpy.types.Object:
    """Dựng tán lá Phong Đỏ Nhật Bản 7 thùy (3.800+ chùm lá nhỏ sắc nét 0,38–0,56 m trên Atlas 4 sắc độ thu Kyoto:
    Đỏ Ruby bóng râm → Đỏ Son rực → Đỏ Cam lửa → Vàng Cam hổ phách nắng rọi bên phải, đúng như ảnh concept gốc!)."""
    bpy.context.view_layer.update()
    rng = random.Random(817)

    verts_world: list[Vector] = []
    uvs_list: list[tuple[float, float]] = []
    faces_idx: list[tuple[int, int, int, int]] = []
    face_pad_idx: list[int] = []

    def _add_sprig_card(
        center_w: Vector,
        fwd_w: Vector,
        side_w: Vector,
        w_half: float,
        h_len: float,
        tile_idx: int,
        pad_i: int,
    ) -> None:
        """1 quad chùm lá Momiji nhỏ gọn sắc nét chọn đúng ô màu (0..3) trong Atlas 2×2."""
        u0 = 0.015 + 0.50 * (tile_idx % 2)
        u1 = 0.485 + 0.50 * (tile_idx % 2)
        v0 = 0.015 + 0.50 * (tile_idx // 2)
        v1 = 0.485 + 0.50 * (tile_idx // 2)

        p_base = center_w - fwd_w * (h_len * 0.25)
        p_tip = center_w + fwd_w * (h_len * 0.75)

        b0 = len(verts_world)
        verts_world.extend([
            p_base - side_w * (w_half * 0.90),
            p_base + side_w * (w_half * 0.90),
            p_tip + side_w * w_half,
            p_tip - side_w * w_half,
        ])
        uvs_list.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        faces_idx.append((b0, b0 + 1, b0 + 2, b0 + 3))
        face_pad_idx.append(pad_i)

    sun_dir = Vector((0.68, -0.32, 0.66)).normalized()
    crown_center = Vector((5.55, 8.95, 13.05))

    for p_i, (pc, rx, ry, rz, n_cards) in enumerate(foliage_pads):
        # Dùng nhiều chùm lá nhỏ sắc nét (~1,45× số thẻ, mỗi thẻ chỉ 1 quad nên số tam giác còn NHẸ hơn trước!)
        n_use = int(n_cards * 1.48)
        for k in range(n_use):
            az = (k * 2.39996323 + rng.uniform(-0.35, 0.35)) % (2.0 * math.pi)
            rad = (rng.random() ** 0.52)
            z_off = rng.uniform(-1.0, 1.0)
            z_dome = (1.0 - rad * rad) * 0.62 + z_off * 0.52
            pos = Vector((
                pc.x + math.cos(az) * rx * rad,
                pc.y + math.sin(az) * ry * rad,
                pc.z + rz * z_dome,
            ))
            pos.x = max(-13.4, min(13.4, pos.x))
            pos.y = max(-13.4, min(13.4, pos.y))
            pos.z = max(9.10, pos.z)

            # 75% đỏ ruby & đỏ son rực chủ đạo, chỉ điểm 25% đỏ cam – cam san hô ở rìa nắng rọi bên phải!
            rel = (pos - crown_center).normalized()
            sun_score = rel.dot(sun_dir) + 0.30 * z_dome + (0.20 if pos.x > 7.2 else -0.14) + rng.uniform(-0.22, 0.22)
            if z_dome < -0.15 or sun_score < 0.05:
                tile = 0
            elif sun_score < 0.65:
                tile = 1
            elif sun_score < 0.98:
                tile = 2
            else:
                tile = 3

            out_dir = Vector((math.cos(az), math.sin(az), 0.0))
            pitch_deg = rng.uniform(12.0, 52.0) - rad * rng.uniform(16.0, 44.0)
            pitch = math.radians(pitch_deg)
            fwd = (out_dir * math.cos(pitch) + Vector((0.0, 0.0, math.sin(pitch)))).normalized()
            side = Vector((-math.sin(az), math.cos(az), 0.0))
            roll = math.radians(rng.uniform(-42.0, 42.0))
            up0 = side.cross(fwd).normalized()
            side = (side * math.cos(roll) + up0 * math.sin(roll)).normalized()

            # Kích cỡ chùm lá nhỏ gọn sắc nét (0,42–0,66 m) để tạo từng cụm lá rực rỡ chứ 0 nhòe thành mảng khói!
            sz = rng.uniform(0.42, 0.66) * (1.06 - 0.14 * rad)
            _add_sprig_card(pos, fwd, side, sz * 0.56, sz * 0.96, tile, p_i)

    # Điểm 48 lá phong đỏ rụng nhẹ trên mặt đá rêu & sỏi cào quanh chân gốc
    if boulder_bvh is not None:
        cx, cy = MAPLE_BASE_C
        for k in range(48):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            dist = rng.uniform(1.15, 3.75)
            fx = min(cx + math.cos(ang) * dist, _w4_court_max_x(cy + math.sin(ang) * dist) - 0.25)
            fy = cy + math.sin(ang) * dist
            hit = boulder_bvh.ray_cast(Vector((fx, fy, 7.20)), Vector((0.0, 0.0, -1.0)))
            if hit[0] is None or hit[1].z < 0.45:
                continue
            fpos = hit[0] + hit[1].normalized() * 0.025
            nrm = hit[1].normalized()
            t1 = Vector((math.cos(ang * 3.1), math.sin(ang * 3.1), 0.0))
            t1 = (t1 - nrm * t1.dot(nrm)).normalized()
            t2 = nrm.cross(t1).normalized()
            lsz = rng.uniform(0.16, 0.26)
            _add_sprig_card(fpos, t1, t2, lsz * 0.52, lsz * 0.90, rng.choice((1, 2)), len(foliage_pads) - 1)

    # Đặt KY_maple_on_rock_mesh với phép xoay bù -rz (giống bake_rot của import_sculpt)
    # để hộp bao glTF căn thẳng trục thế giới (không bị phình 45°), đồng thời giữ nguyên hướng camera của node cha!
    grp_loc = maple_grp.location.copy()
    grp_rz = float(maple_grp.rotation_euler.z)
    verts_local = [(v.x - grp_loc.x, v.y - grp_loc.y, v.z - grp_loc.z) for v in verts_world]
    me = bpy.data.meshes.new("KY_maple_on_rock_mesh")
    me.from_pydata(verts_local, [], faces_idx)
    me.materials.append(ctx.mats["momiji_sprig"])

    uv_layer = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            uv_layer.data[li].uv = uvs_list[vi]

    # Nướng Custom Loop Normals pha trộn 70% vòm tán tổng + 30% độ dốc tầng mây lá (nz >= +0,12)
    crown_center = Vector((5.55, 8.95, 13.05))
    pad_centers = [pc for pc, *_ in foliage_pads]
    loop_normals: list[Vector] = []
    for p_idx, poly in enumerate(me.polygons):
        pc = pad_centers[face_pad_idx[p_idx]]
        for li in poly.loop_indices:
            pw = verts_world[me.loops[li].vertex_index]
            ng = Vector((
                (pw.x - crown_center.x) * 0.65,
                (pw.y - crown_center.y) * 0.65,
                (pw.z - crown_center.z) * 1.10 + 1.45,
            )).normalized()
            nl = Vector((
                (pw.x - pc.x) * 0.55,
                (pw.y - pc.y) * 0.55,
                (pw.z - pc.z) * 2.10 + 0.55,
            )).normalized()
            nm = ng * 0.70 + nl * 0.30
            if nm.z < 0.12:
                nm.z = 0.12
            nm.normalize()
            loop_normals.append(nm)
    me.normals_split_custom_set(loop_normals)
    me.update()

    ob = bpy.data.objects.new("KY_maple_on_rock_mesh", me)
    ctx.scene.collection.objects.link(ob)
    ob.parent = maple_grp
    ob.location = (0.0, 0.0, 0.0)
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (0.0, 0.0, -grp_rz)
    return ob


def build_maple_root_and_riverbank_rocks(ctx: Ctx, parent: bpy.types.Object, maple_grp: bpy.types.Object) -> None:
    """Dựng trọn Cây Phong Đỏ Kyoto 3D cổ thụ (thân Moyogi chữ S + bệ rễ Ishitsuki ôm đá + tán mây lá 7 thùy Momiji)
    cùng cụm đá núi quang trắc địa y & bến sông."""
    rng = random.Random(307)   # seed độc lập để bảo toàn nguyên vẹn 100% toàn bộ hạng mục khác

    # 1) Đúc thân gỗ cổ thụ Moyogi + hệ cành phân cấp 2-manifold kín 100%
    trunk_solid_ob, foliage_pads = _build_maple_solid_trunk_and_canopy_boughs(ctx, parent)

    # ---- 2. KY_maple_root_core: lõi đế đá-rêu gọn tròn ôm sát gốc Cây Phong Đỏ ----
    cx, cy = MAPLE_BASE_C
    n_ang, n_rad = 56, 14
    z_bot_core = Z_COURT - 0.44
    z_rim_core = Z_COURT - 0.26

    def core_outer_r(ang: float) -> float:
        wave = 0.10 * math.sin(3.0 * ang + 0.5)
        return 1.68 + wave

    def core_height(x: float, y: float, r_frac: float) -> float:
        dome = 1.36 * ((1.0 - min(1.0, r_frac * 1.12)) ** 1.35)
        base_z = Z_COURT + 0.02 + dome
        edge_sink = _ss(max(0.0, (r_frac - 0.62) / 0.38))
        return base_z * (1.0 - edge_sink) + z_rim_core * edge_sink

    G_core = Geo()
    center_top = G_core.bm.verts.new((cx, cy, Z_COURT + 1.42))
    rings_v: list[list[bmesh.types.BMVert]] = []
    for ir in range(1, n_rad + 1):
        rf = ir / n_rad
        ring: list[bmesh.types.BMVert] = []
        for ia in range(n_ang):
            ang = -math.pi + 2.0 * math.pi * ia / n_ang
            rmax = core_outer_r(ang)
            px = min(cx + rmax * rf * math.cos(ang), _w4_court_max_x(cy + rmax * rf * math.sin(ang)))
            py = cy + rmax * rf * math.sin(ang)
            pz = z_rim_core if ir == n_rad else core_height(px, py, rf)
            ring.append(G_core.bm.verts.new((px, py, pz)))
        rings_v.append(ring)

    for ia in range(n_ang):
        ib = (ia + 1) % n_ang
        G_core.face([center_top, rings_v[0][ia], rings_v[0][ib]], "stone_lichen")
    for ir in range(n_rad - 1):
        ra, rb = rings_v[ir], rings_v[ir + 1]
        for ia in range(n_ang):
            ib = (ia + 1) % n_ang
            q = [ra[ia], rb[ia], rb[ib], ra[ib]]
            mat_k = "stone_lichen" if ir < n_rad - 5 else "moss_velvet"
            G_core.face(q, mat_k)

    bot_ring = [G_core.bm.verts.new((v.co.x, v.co.y, z_bot_core)) for v in rings_v[-1]]
    center_bot = G_core.bm.verts.new((cx, cy, z_bot_core))
    for ia in range(n_ang):
        ib = (ia + 1) % n_ang
        G_core.face([rings_v[-1][ia], bot_ring[ia], bot_ring[ib], rings_v[-1][ib]], "stone_lichen")
        G_core.face([center_bot, bot_ring[ib], bot_ring[ia]], "stone_lichen")
    core_ob = G_core.build(ctx, "KY_maple_root_core", parent, uv=0.55, smooth=True)

    # ---- 3. KY_maple_boulder_cluster: đá cuội viền chân gọn sát chân khối đúc (0 che khuất đá & rễ tuyệt đẹp của khối đúc Hunyuan3D!) ----
    G_mb = Geo()
    maple_primary_boulders = [
        # Lõi đá nằm gọn bên trong lòng khối đúc (đảm bảo kín gầm 360°) + vòng đá cuội thấp điểm xuyết sát viền sân
        (6.28, 8.42, 5.45, 0.85, 0.78, 0.72, True, "stone_lichen"),
        (6.28, 6.72, 4.98, 0.42, 0.34, 0.24, True, "stone_lichen"),
        (7.32, 6.95, 4.98, 0.44, 0.34, 0.25, True, "stone_lush_moss"),
        (5.22, 6.98, 4.97, 0.40, 0.32, 0.24, True, "stone_lichen"),
        (4.42, 7.58, 4.97, 0.40, 0.32, 0.24, True, "stone_lush_moss"),
        (8.05, 7.65, 4.98, 0.42, 0.32, 0.25, True, "stone_lichen"),
        (8.22, 8.58, 4.97, 0.38, 0.30, 0.24, True, "stone_lichen"),
        (7.92, 9.45, 4.98, 0.40, 0.32, 0.25, True, "stone_lush_moss"),
        (7.15, 10.02, 4.98, 0.42, 0.34, 0.25, True, "stone_lichen"),
        (6.22, 10.18, 4.98, 0.44, 0.34, 0.26, True, "stone_lush_moss"),
        (5.28, 9.98, 4.97, 0.40, 0.32, 0.24, True, "stone_lichen"),
        (4.55, 9.35, 4.96, 0.38, 0.30, 0.24, True, "stone_lush_moss"),
        (4.32, 8.48, 4.96, 0.38, 0.30, 0.23, True, "stone_lichen"),
    ]
    maple_cobbles = [
        (6.82, 6.62, 4.96, 0.28, 0.24, 0.18, True, "stone_lichen"),
        (5.72, 6.65, 4.96, 0.28, 0.24, 0.18, True, "stone_lush_moss"),
        (4.82, 7.22, 4.96, 0.28, 0.24, 0.18, True, "stone_lichen"),
        (7.72, 7.25, 4.96, 0.28, 0.24, 0.18, True, "stone_lush_moss"),
        (8.18, 8.12, 4.96, 0.28, 0.24, 0.18, True, "stone_lichen"),
        (8.08, 9.02, 4.96, 0.28, 0.24, 0.18, True, "stone_lush_moss"),
        (7.55, 9.78, 4.96, 0.28, 0.24, 0.18, True, "stone_lichen"),
        (6.68, 10.12, 4.96, 0.28, 0.24, 0.18, True, "stone_lush_moss"),
        (5.72, 10.12, 4.96, 0.28, 0.24, 0.18, True, "stone_lichen"),
        (4.88, 9.72, 4.96, 0.28, 0.24, 0.18, True, "stone_lush_moss"),
    ]
    for bx, by, bz, rx, ry, rzh, is_ang, smat in maple_primary_boulders + maple_cobbles:
        bx_clamped = min(bx, _w4_court_max_x(by) - rx * 0.65)
        _add_poly_stone(
            G_mb,
            (bx_clamped, by, bz),
            (rx, ry, rzh),
            rng.uniform(0.0, 2.0 * math.pi),
            rng,
            angular=is_ang,
            stone_mat=smat,
            z_floor=Z_COURT - 0.30,
        )
    maple_boulders_ob = G_mb.build(ctx, "KY_maple_boulder_cluster", parent, uv=0.65, smooth=False)

    # ---- 4. KY_maple_surface_roots: 7 đầu rễ mảnh nối êm chân rễ khối đúc cắm xuống nền sỏi cào (0 che mất bộ rễ đúc đẹp!) ----
    court_objs = [o for o in ctx.ground if o.name == "KY_upper_court"]
    maple_bvh = _make_bvh_from_objects(court_objs + [core_ob, maple_boulders_ob])
    G_mr = Geo()
    all_maple_roots = [
        ([(6.22, 7.12), (6.16, 6.72), (6.08, 6.38)], 5.18, 0.085, 0.020, 0.04),
        ([(7.18, 7.32), (7.48, 6.95), (7.68, 6.62)], 5.18, 0.080, 0.018, 0.04),
        ([(5.32, 7.38), (4.98, 7.05), (4.72, 6.75)], 5.18, 0.080, 0.018, 0.04),
        ([(7.78, 8.35), (8.18, 8.32), (8.48, 8.28)], 5.16, 0.075, 0.018, 0.04),
        ([(7.35, 9.52), (7.68, 9.85), (7.95, 10.12)], 5.16, 0.078, 0.018, 0.04),
        ([(6.22, 9.75), (6.18, 10.15), (6.12, 10.45)], 5.18, 0.080, 0.018, 0.04),
        ([(4.92, 9.18), (4.58, 9.42), (4.32, 9.65)], 5.16, 0.075, 0.018, 0.04),
    ]
    for idx, (ctrl, zs, rs, re, wig) in enumerate(all_maple_roots):
        _drape_root_vein(
            G_mr, maple_bvh, ctrl, zs, Z_COURT - 0.08, rs, re,
            n_samples=14,
            seg=8,
            wiggle=wig,
            seed=idx * 2.7 + 1.3,
        )
    G_mr.build(ctx, "KY_maple_surface_roots", parent, uv=1.25, smooth=True)

    # ---- 5. KY_maple_on_rock_mesh: tán lá Momiji 7 thùy trong suốt cắt Alpha + lá rụng trên đá rêu ----
    _build_momiji_foliage_clouds(ctx, maple_grp, foliage_pads, boulder_bvh=maple_bvh)

    # ---- 4. KY_riverbank_boulders: cụm đá núi granite địa y + gối rêu nhung 3D ở bờ sông (hạ gọn dưới tường kè) ----
    G_rb = Geo()
    riverbank_stones = [
        # --- Vùng A: Cụm đá bờ sông góc sau-phải dời gọn sát góc cuối sông (y ≈ 15,0..17,5, tạo mặt nước rộng thoáng sau lái thuyền) ---
        (11.62, 15.70, 2.05, 0.86, 0.76, 0.78, True, 0.25),
        (11.82, 16.88, 2.18, 0.88, 0.78, 0.82, True, 0.25),
        (12.55, 16.40, 1.65, 0.88, 0.76, 0.68, True, 0.05),
        (12.82, 17.28, 1.48, 0.78, 0.58, 0.62, True, 0.05),
        (12.18, 15.10, 0.96, 0.62, 0.52, 0.64, True, Z_BED - 0.15),
        (12.92, 15.52, 1.05, 0.74, 0.64, 0.68, True, Z_BED - 0.15),
        (13.38, 16.30, 1.08, 0.58, 0.62, 0.64, True, Z_BED - 0.15),
        (13.42, 17.24, 1.18, 0.54, 0.56, 0.68, True, Z_BED - 0.15),
        (10.80, 13.88, 0.72, 0.44, 0.42, 0.50, True, Z_BED - 0.15),
        (12.50, 14.70, 0.52, 0.40, 0.34, 0.35, False, Z_BED - 0.15),
        (13.18, 15.02, 0.50, 0.38, 0.34, 0.34, False, Z_BED - 0.15),
        (13.52, 15.64, 0.54, 0.36, 0.34, 0.35, False, Z_BED - 0.15),
        (11.52, 17.38, 1.62, 0.62, 0.52, 0.62, True, 0.05),
        (12.28, 17.44, 1.35, 0.56, 0.46, 0.54, True, Z_BED - 0.15),

        # --- Vùng B: Cụm tảng đá & đá cuội chân tường kè W4 dời lùi hẳn ra sau lái thuyền (y >= 12,35) ---
        (10.80, 12.38, 0.68, 0.50, 0.44, 0.54, True, Z_BED - 0.15),
        (11.18, 12.80, 0.48, 0.38, 0.32, 0.34, False, Z_BED - 0.15),
        (10.92, 13.44, 0.66, 0.52, 0.44, 0.52, True, Z_BED - 0.15),
        (11.38, 13.90, 0.48, 0.38, 0.34, 0.34, False, Z_BED - 0.15),
        (11.22, 14.50, 0.66, 0.52, 0.44, 0.52, True, Z_BED - 0.15),
        (11.72, 14.74, 0.48, 0.36, 0.32, 0.32, False, Z_BED - 0.15),

        # --- Vùng C: Bờ sông sân dưới (viền hai bên cầu đỏ đã căn giữa cổng Torii y = -10,2, né sạch thân cầu & bậc bến thuyền) ---
        (9.28, -6.12, 0.62, 0.38, 0.28, 0.40, True, Z_BED - 0.15),
        (9.78, -6.16, 0.46, 0.32, 0.24, 0.28, False, Z_BED - 0.15),
        (8.98, -7.55, 1.38, 0.54, 0.46, 0.56, True, 0.35),
        (9.38, -8.05, 0.66, 0.44, 0.38, 0.44, True, Z_BED - 0.15),
        (8.86, -8.45, 1.32, 0.52, 0.42, 0.52, True, 0.35),
        (9.34, -8.72, 0.58, 0.38, 0.34, 0.38, False, Z_BED - 0.15),
        (8.82, -11.78, 1.38, 0.56, 0.46, 0.56, True, 0.25),
        (9.28, -12.05, 0.58, 0.42, 0.36, 0.38, False, Z_BED - 0.15),
        (8.62, -12.82, 1.18, 0.64, 0.54, 0.58, True, 0.10),
        (9.18, -13.18, 0.62, 0.48, 0.42, 0.44, True, Z_BED - 0.15),
    ]
    for idx_rb, (bx, by, bz, rx, ry, rzh, is_ang, zfl) in enumerate(riverbank_stones):
        bx_c = min(bx, HALF - rx - 0.06)
        by_c = max(-HALF + ry + 0.06, min(by, Y_BACK - ry - 0.06))
        _add_poly_stone(
            G_rb,
            (bx_c, by_c, bz),
            (rx, ry, rzh),
            rng.uniform(0.0, 2.0 * math.pi),
            rng,
            angular=is_ang,
            stone_mat="stone_lush_moss" if idx_rb % 2 == 0 else "stone_lichen",
            z_floor=zfl,
        )
    riverbank_boulders_ob = G_rb.build(ctx, "KY_riverbank_boulders", parent, uv=0.65, smooth=False)

    # ---- 5. KY_riverbank_roots: rễ mảnh kín đáo sát khe chân tường đá bờ sông (0 vắt ống nâu thô lên đỉnh đá) ----
    rb_bvh = _make_bvh_from_objects([riverbank_boulders_ob])
    G_rr = Geo()
    riverbank_root_paths = [
        ([(8.92, -7.65), (9.12, -7.85), (9.32, -8.02)], 1.48, 0.55, 0.032, 0.012),
        ([(8.82, -11.75), (9.02, -11.90), (9.20, -12.02)], 1.42, 0.52, 0.030, 0.012),
        ([(11.42, 15.40), (11.78, 15.22), (12.10, 15.10)], 1.45, 0.62, 0.032, 0.012),
    ]
    for idx, (ctrl, zs, ze, rs, re) in enumerate(riverbank_root_paths):
        _drape_root_vein(
            G_rr, rb_bvh, ctrl, zs, ze, rs, re,
            n_samples=15, seg=7, wiggle=0.04, seed=31.0 + idx * 1.9,
        )
    G_rr.build(ctx, "KY_riverbank_roots", parent, uv=1.2, smooth=True)

    ctx.qa_stats["maple_boulder_count"] = len(maple_primary_boulders) + len(maple_cobbles)
    ctx.qa_stats["maple_root_vein_count"] = len(all_maple_roots)
    ctx.qa_stats["riverbank_stone_count"] = len(riverbank_stones)
    ctx.qa_stats["riverbank_root_count"] = len(riverbank_root_paths)
