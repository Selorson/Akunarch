r"""
Bộ hàm dựng chi tiết 3D PBR `2-manifold` cho Bản Thật E8-A:
Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh (`e8_post_apoc_america_khu9` / `singularity-grey-ash-buffer`).

Tách độc lập hoàn toàn khỏi `singularity_grey_ash_buffer_parts.py` (giữ nguyên 100% cho Bản cơ khí).
Tuân thủ tuyệt đối `KINH_NGHIEM.md` §14–§17:
  - Khối địa chất cắt lớp xám tro `70 x 70 m` & hẻm vực sông khô uốn chữ S đúc đặc 2-manifold (`open_edges == 0`, `non_manifold_edges == 0`).
  - Cụm cao ốc chọc trời đổ nát bờ trái (Tháp kính vát kim tự 8 mặt lộ dầm thép chữ I gỉ trong hốc vỡ 3D, Cao ốc đá Art Deco vỡ sườn lộ khung thép, Khung nhà bê tông cốt thép 5 tầng góc trái kèm sàn sập nghiêng, Khung thép trung tầng, mảng tường bê tông đục lỗ đổ nghiêng + 8 cụm `e8a_rubble_pile_redo.glb` đã chuẩn hóa sạch).
  - Cầu Treo Thép Đỏ Gỉ kiểu Golden Gate 2 trụ tháp chữ H cao Art Deco, dây cáp võng catenary parabol chính, 22 cặp dây treo thẳng đứng, giàn mắt cáo Warren dưới gầm nối liền mạch sang Cổng Trái Pháo Đài.
  - Pháo Đài Khoa Học Khu 9: 10 phân đoạn thành lũy bê tông vát nghiêng trụ chống dày + tường chắn ngực `0,90 m`, Boong-ke trung tâm bọc giáp thép đen 16 sống gân dọc + đường dốc lên cửa chính, Tháp Rada Chảo Parabol Khổng Lồ Ø `13,8 m` + 3 giàn ăng-ten viễn thông + Mái vòm kính khung thép `BLEND`, Bãi đáp trực thăng chữ `H` + xe cơ giới vàng + 2 Tua-bin Điện Gió 3 cánh cao vút.
  - Tuyến Cầu Cạn Đường Sắt dầm hộp bê tông trên 5 trụ khung chữ H dẫn Đoàn Tàu Bọc Thép 3 Toa chạy thẳng vào Cổng Hầm Trên sọc vàng – đen (biển kim loại trống `0` chữ), ngay bên dưới là Cổng Hầm Đường Bộ Tầng Dưới sọc vàng – đen, dãy tường chắn bê tông có cổng kiểm soát và 4 trạm gác nhỏ.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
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
import singularity_grey_ash_buffer_real_layout as lay  # noqa: E402

PROJECT_DIR = Path(r"E:\Akunarch\projects\singularity-grey-ash-buffer")
CLEAN_RUBBLE_GLB = PROJECT_DIR / "parts" / "e8a_rubble_pile_redo.glb"
CAM_FACE_YAW = math.atan2(6.8, 7.6)  # +0.7299 rad: local -Y hướng thẳng về phía camera (+6.8, -7.6)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict[str, bpy.types.Material]
    parts_norm_qa: dict = field(default_factory=dict)
    fortress_qa: dict = field(default_factory=dict)
    traffic_qa: dict = field(default_factory=dict)
    train_qa: dict = field(default_factory=dict)


# ==============================================================================
# 1. HỆ THỐNG VẬT LIỆU PBR THỦ TỤC + QUÉT 2K POLYHAVEN (0 MB VRAM GPU)
# ==============================================================================

def _save_pbr(name: str, col: np.ndarray, orm: np.ndarray, nor: np.ndarray, n_str: float = 0.85) -> bpy.types.Material:
    c_i = kit.save_np_img(col, kit.BAKED_DIR / f"{name.lower()}_col.jpg", is_data=False)
    o_i = kit.save_np_img(orm, kit.BAKED_DIR / f"{name.lower()}_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor, kit.BAKED_DIR / f"{name.lower()}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, c_i, o_i, n_i, normal_strength=n_str)


def _mat_cutaway_strata() -> bpy.types.Material:
    """Mặt cắt địa tầng đá phiến xám tro – nâu đất khô nứt nẻ chéo đúng 1:1 mép sa bàn concept."""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "rock_face_03"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)
    # Địa tầng trầm tích ngang đứt gãy bậc thang tự nhiên (khử hoàn toàn sóng hình sin tuần hoàn!)
    fault_step = 0.022 * np.tanh(np.sin(xx * 5.3 + 0.9) * 5.0) + 0.014 * np.tanh(np.cos(xx * 11.7 - 0.5) * 6.0)
    warp = fault_step + 0.048 * (luma[:, :, 0] - 0.5)
    strata = 0.52 * np.sin((yy + warp) * 31.0) + 0.30 * np.cos((yy + warp * 1.3) * 79.0) + 0.18 * np.sin((yy - warp * 0.7) * 163.0)
    band = np.clip(0.5 + 0.60 * strata, 0.0, 1.0)[:, :, None]
    seam = (np.abs(np.sin((yy + warp) * 15.5)) < 0.085).astype(np.float32)[:, :, None]
    fiss1 = (np.abs(np.sin((xx * 1.45 + yy * 0.92 + 0.16 * luma[:, :, 0]) * 11.0)) < 0.038).astype(np.float32)[:, :, None]
    fiss2 = (np.abs(np.cos((xx * 0.95 - yy * 1.25 + 0.14 * luma[:, :, 0]) * 9.0)) < 0.030).astype(np.float32)[:, :, None]
    crack = np.maximum(seam, np.maximum(0.85 * fiss1, 0.75 * fiss2))

    ash_light = np.array([0.46, 0.41, 0.35], dtype=np.float32)[None, None, :]
    shale_mid = np.array([0.27, 0.24, 0.21], dtype=np.float32)[None, None, :]
    dark_fiss = np.array([0.09, 0.08, 0.07], dtype=np.float32)[None, None, :]
    top_crust = smoothstep_np(0.84, 0.96, yy)[:, :, None]
    ochre_rim = np.array([0.55, 0.46, 0.35], dtype=np.float32)[None, None, :]

    base = shale_mid * (1.0 - band) + ash_light * band
    base = base * (1.0 - 0.55 * top_crust) + ochre_rim * (0.55 * top_crust)
    col = np.clip((base * (1.0 - 0.76 * crack) + dark_fiss * (0.76 * crack)) * (0.72 + 0.56 * luma), 0.04, 0.90)
    ao = np.clip(0.72 + 0.28 * luma - 0.30 * crack, 0.18, 1.0)
    rough = np.clip(0.74 + 0.20 * rgh, 0.48, 0.97)
    orm = np.concatenate([ao, rough, np.zeros_like(rough)], axis=2)
    return _save_pbr("GABR_cutaway_strata", col, orm, nor, n_str=1.35)


def smoothstep_np(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / (e1 - e0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _mat_canyon_cliff() -> bpy.types.Material:
    """Vách đá hẻm vực nâu xám tro phong hóa ăn nhập mượt với cao nguyên (khử viền cam gắt!)."""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "cliff_side"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)
    ledges = 0.5 + 0.5 * np.sin((yy + 0.05 * (luma[:, :, 0] - 0.5)) * 34.0)
    ledge_m = ledges[:, :, None]
    warm_rock = np.array([0.48, 0.41, 0.33], dtype=np.float32)[None, None, :]
    ash_rock = np.array([0.32, 0.29, 0.25], dtype=np.float32)[None, None, :]
    col = np.clip((ash_rock * (1.0 - ledge_m) + warm_rock * ledge_m) * (0.68 + 0.64 * luma), 0.06, 0.88)
    ao = np.clip(0.66 + 0.34 * luma, 0.22, 1.0)
    rough = np.clip(0.76 + 0.18 * rgh, 0.52, 0.97)
    orm = np.concatenate([ao, rough, np.zeros_like(rough)], axis=2)
    return _save_pbr("GABR_canyon_cliff", col, orm, nor, n_str=1.35)


def _mat_ash_wasteland() -> bpy.types.Material:
    """Mặt đất chiến trường hậu tận thế 100% hữu cơ từ 2 texture đá PolyHaven đan chéo (0% vân sóng sin ngựa vằn C1!)."""
    res = 1024
    tdir1 = kit.POLY_DIR / "textures" / "aerial_grass_rock"
    tdir2 = kit.POLY_DIR / "textures" / "rock_face_03"
    diff1 = kit.load_img_np(tdir1 / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh1 = kit.load_img_np(tdir1 / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor1 = kit.load_img_np(tdir1 / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    diff2 = kit.load_img_np(tdir2 / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]

    luma1 = np.mean(diff1, axis=2, keepdims=True)
    # Xoay lật diff2 để trộn đa tỷ lệ phi tuần hoàn tuyệt đối
    luma2 = np.mean(np.rot90(diff2, 1), axis=2, keepdims=True)
    scorch_pit = smoothstep_np(0.18, 0.32, 1.0 - (0.55 * luma1 + 0.45 * luma2))
    ochre_patch = smoothstep_np(0.52, 0.74, luma2)

    pale_ash = np.array([0.50, 0.46, 0.40], dtype=np.float32)[None, None, :]
    ochre_dirt = np.array([0.44, 0.37, 0.29], dtype=np.float32)[None, None, :]
    dark_grit = np.array([0.27, 0.25, 0.22], dtype=np.float32)[None, None, :]
    char_blk = np.array([0.14, 0.13, 0.12], dtype=np.float32)[None, None, :]

    m = smoothstep_np(0.32, 0.68, luma1)
    base = dark_grit * (1.0 - m) + pale_ash * m
    base = base * (1.0 - 0.38 * ochre_patch) + ochre_dirt * (0.38 * ochre_patch)
    col = np.clip(base * (1.0 - 0.42 * scorch_pit) + char_blk * (0.42 * scorch_pit), 0.06, 0.86)
    ao = np.clip(0.72 + 0.28 * luma1 - 0.18 * scorch_pit, 0.30, 1.0)
    rough = np.clip(0.82 + 0.15 * rgh1, 0.62, 0.98)
    orm = np.concatenate([ao, rough, np.zeros_like(rough)], axis=2)
    return _save_pbr("GABR_ash_wasteland", col, orm, nor1, n_str=1.12)


def _mat_cracked_mud() -> bpy.types.Material:
    """Đáy sông khô cạn đất sét nứt chân chim đa giác + vệt lòng lạch sẫm ở tâm."""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "aerial_sand"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)
    # Mạng vết nứt chân chim Voronoi xấp xỉ đa tần số
    w1 = np.abs(np.sin(xx * 34.0 + 2.1 * np.sin(yy * 23.0) + 1.5 * luma[:, :, 0]))
    w2 = np.abs(np.sin((xx * 0.6 + yy * 0.8) * 39.0 + 1.9 * np.cos(xx * 27.0)))
    w3 = np.abs(np.sin((xx * 0.8 - yy * 0.6) * 31.0 + 1.6 * np.sin(yy * 19.0)))
    crack = ((w1 < 0.075) | (w2 < 0.068) | (w3 < 0.055)).astype(np.float32)[:, :, None]

    # Dải lạch bùn khô sẫm ở giữa kênh (xx ~ 0.5)
    channel = np.exp(-(((xx - 0.50 - 0.05 * np.sin(yy * 12.5)) / 0.20) ** 2))[:, :, None]
    dry_silt = np.array([0.66, 0.54, 0.39], dtype=np.float32)[None, None, :] * (0.82 + 0.36 * luma)
    damp_bed = np.array([0.36, 0.31, 0.22], dtype=np.float32)[None, None, :] * (0.80 + 0.35 * luma)
    fissure = np.array([0.14, 0.10, 0.07], dtype=np.float32)[None, None, :]

    mud_base = dry_silt * (1.0 - 0.72 * channel) + damp_bed * (0.72 * channel)
    col = np.clip(mud_base * (1.0 - 0.82 * crack * (1.0 - 0.55 * channel)) + fissure * (0.82 * crack * (1.0 - 0.55 * channel)), 0.05, 0.92)
    ao = np.clip(0.95 - 0.55 * crack, 0.25, 1.0)
    rough = np.clip(0.82 + 0.14 * rgh - 0.12 * channel, 0.50, 0.98)
    orm = np.concatenate([ao, rough, np.zeros_like(rough)], axis=2)
    return _save_pbr("GABR_cracked_mud", col, orm, nor, n_str=1.15)


def _mat_asphalt_road() -> bpy.types.Material:
    """Đường nhựa xám bám bụi cát ven lề dẫn vào hầm đường bộ & mặt cầu."""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "brushed_concrete"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)
    dust_edge = smoothstep_np(0.32, 0.49, np.abs(xx - 0.5))[:, :, None]
    asph = np.array([0.24, 0.25, 0.27], dtype=np.float32)[None, None, :] * (0.78 + 0.42 * luma)
    dust = np.array([0.56, 0.51, 0.43], dtype=np.float32)[None, None, :] * (0.82 + 0.32 * luma)
    col = np.clip(asph * (1.0 - 0.72 * dust_edge) + dust * (0.72 * dust_edge), 0.06, 0.90)
    orm = np.concatenate([np.full_like(rgh, 0.92), np.clip(0.72 + 0.20 * rgh, 0.45, 0.96), np.zeros_like(rgh)], axis=2)
    return _save_pbr("GABR_asphalt_road", col, orm, nor, n_str=0.65)


def _mat_bunker_concrete() -> bpy.types.Material:
    """Bê tông cốt thép công sự Khu 9 xám chì chiến trận: ám khói đạn pháo, rỉ nước mưa dọc & mạch cốp-pha sâu."""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "brushed_concrete"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)
    streaks = 0.5 + 0.5 * np.sin(xx * 46.0 + 2.6 * luma[:, :, 0])
    rain_grime = (streaks[:, :, None] * smoothstep_np(0.38, 0.98, 1.0 - yy)[:, :, None]) * 0.44
    h_joint = (np.abs((yy * 8.0) % 1.0 - 0.5) > 0.468).astype(np.float32)[:, :, None]
    v_joint = (np.abs((xx * 6.0) % 1.0 - 0.5) > 0.480).astype(np.float32)[:, :, None]
    panel_seam = np.maximum(h_joint, 0.78 * v_joint)
    dust_foot = smoothstep_np(0.0, 0.32, 0.32 - yy)[:, :, None] * 0.38
    blast_soot = smoothstep_np(0.72, 0.95, (0.5 + 0.5 * np.sin(xx * 9.0 + yy * 7.0 + 3.2 * luma[:, :, 0]))[:, :, None]) * 0.38

    conc = np.array([0.36, 0.34, 0.31], dtype=np.float32)[None, None, :] * (0.70 + 0.58 * luma)
    warm_dust = np.array([0.45, 0.37, 0.28], dtype=np.float32)[None, None, :]
    rust_stain = np.array([0.28, 0.16, 0.09], dtype=np.float32)[None, None, :]
    base_c = conc * (1.0 - dust_foot) + warm_dust * dust_foot
    base_c = base_c * (1.0 - 0.22 * rain_grime) + rust_stain * (0.22 * rain_grime)
    col = np.clip(base_c * (1.0 - 0.75 * rain_grime - 0.40 * panel_seam - blast_soot), 0.05, 0.82)
    ao = np.clip(0.86 - 0.28 * panel_seam - 0.20 * rain_grime - 0.22 * blast_soot, 0.28, 1.0)
    rough = np.clip(0.76 + 0.18 * rgh, 0.50, 0.96)
    orm = np.concatenate([ao, rough, np.zeros_like(rough)], axis=2)
    return _save_pbr("GABR_bunker_concrete", col, orm, nor, n_str=1.05)


def _mat_dark_armor(name: str, base_rgb: tuple[float, float, float], met_val: float = 0.70) -> bpy.types.Material:
    """Giáp thép đen xám gunmetal gân dọc của Boong-ke trung tâm Khu 9."""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "metal_plate_02"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)
    seam = ((np.abs((xx * 4.0) % 1.0 - 0.5) > 0.48) | (np.abs((yy * 4.0) % 1.0 - 0.5) > 0.48)).astype(np.float32)[:, :, None]
    col_b = np.array(base_rgb, dtype=np.float32)[None, None, :] * (0.75 + 0.52 * luma)
    rust_tint = np.array([0.28, 0.17, 0.10], dtype=np.float32)[None, None, :]
    rust_m = np.clip((luma - 0.62) * 2.2, 0.0, 0.25)
    col = np.clip((col_b * (1.0 - rust_m) + rust_tint * rust_m) * (1.0 - 0.30 * seam), 0.03, 0.85)
    ao = np.clip(0.92 - 0.28 * seam, 0.40, 1.0)
    rough = np.clip(0.36 + 0.28 * rgh, 0.22, 0.76)
    met = np.full_like(rough, met_val)
    orm = np.concatenate([ao, rough, met], axis=2)
    return _save_pbr(name, col, orm, nor, n_str=0.80)


def _mat_bridge_red_rust() -> bpy.types.Material:
    """Thép cầu treo sơn đỏ oxit sắt phong hóa gỉ sét kiểu Golden Gate hậu tận thế."""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "rusty_metal_04"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    luma = np.mean(diff, axis=2, keepdims=True)
    red_paint = np.array([0.55, 0.19, 0.11], dtype=np.float32)[None, None, :]
    dark_rust = np.array([0.25, 0.10, 0.06], dtype=np.float32)[None, None, :]
    m = smoothstep_np(0.28, 0.66, luma)
    col = np.clip(dark_rust * (1.0 - m) + red_paint * m, 0.04, 0.82)
    rough = np.clip(0.46 + 0.32 * rgh, 0.30, 0.88)
    orm = np.concatenate([np.clip(0.75 + 0.25 * luma, 0.35, 1.0), rough, np.full_like(rough, 0.56)], axis=2)
    return _save_pbr("GABR_bridge_red_rust", col, orm, nor, n_str=0.95)


def _mat_glass_curtain() -> bpy.types.Material:
    """Mặt dựng kính xanh xám hậu tận thế: nhiều ô kính vỡ tối đen bất quy tắc & vệt khói cháy nổ."""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "metal_plate"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)
    gx = np.minimum((xx * 24.0) % 1.0, 1.0 - ((xx * 24.0) % 1.0))
    gy = np.minimum((yy * 36.0) % 1.0, 1.0 - ((yy * 36.0) % 1.0))
    mullion = ((gx < 0.070) | (gy < 0.060)).astype(np.float32)[:, :, None]
    spandrel = (((yy * 36.0) % 1.0) < 0.24).astype(np.float32)[:, :, None]

    # Hash ô kính vỡ thủng đen ngòm & vệt khói lửa bốc lên từ các tầng cháy
    cell_x = np.floor(xx * 24.0)
    cell_y = np.floor(yy * 36.0)
    cell_hash = np.mod(np.sin(cell_x * 12.9898 + cell_y * 78.233) * 43758.5453, 1.0)
    broken_pane = ((cell_hash < 0.34) & (spandrel[:, :, 0] < 0.5)).astype(np.float32)[:, :, None]
    soot_plume = smoothstep_np(0.62, 0.94, (0.5 + 0.5 * np.sin(xx * 10.5 + 1.8 * luma[:, :, 0]))[:, :, None]) * 0.46

    glass_hi = np.array([0.30, 0.38, 0.45], dtype=np.float32)[None, None, :]
    glass_lo = np.array([0.12, 0.16, 0.20], dtype=np.float32)[None, None, :]
    void_blk = np.array([0.03, 0.03, 0.04], dtype=np.float32)[None, None, :]
    alu_col = np.array([0.44, 0.45, 0.47], dtype=np.float32)[None, None, :]
    pane = (glass_lo * (0.45 + 0.45 * spandrel) + glass_hi * (0.55 - 0.45 * spandrel)) * (0.74 + 0.48 * luma)
    pane = pane * (1.0 - broken_pane) + void_blk * broken_pane
    col = np.clip((pane * (1.0 - mullion) + alu_col * mullion) * (1.0 - soot_plume), 0.02, 0.85)
    rough = np.clip(0.22 + 0.28 * rgh + 0.32 * mullion + 0.45 * broken_pane + 0.30 * soot_plume, 0.14, 0.96)
    met = (0.34 + 0.36 * mullion) * (1.0 - 0.85 * broken_pane)
    orm = np.concatenate([np.clip(0.90 - 0.18 * mullion - 0.45 * broken_pane, 0.25, 1.0), rough, met], axis=2)
    return _save_pbr("GABR_glass_curtain", col, orm, nor, n_str=0.55)


def _mat_artdeco_stone() -> bpy.types.Material:
    """Mặt đứng đá vôi xám Art Deco có 12 dải ô cửa sổ dọc sâu tương phản rõ từ xa & vệt cháy nổ C4!"""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "painted_plaster_wall"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)
    wx = (xx * 14.0) % 1.0
    wy = (yy * 28.0) % 1.0
    win_bay = ((wx > 0.22) & (wx < 0.78) & (wy > 0.18) & (wy < 0.86)).astype(np.float32)[:, :, None]
    spandrel_bay = ((wx > 0.22) & (wx < 0.78) & ~((wy > 0.18) & (wy < 0.86))).astype(np.float32)[:, :, None]
    soot = np.clip(0.18 * (1.0 - yy[:, :, None]) + 0.25 * (0.52 - luma), 0.0, 0.34)

    limestone = np.array([0.44, 0.41, 0.37], dtype=np.float32)[None, None, :] * (0.76 + 0.48 * luma) * (1.0 - soot)
    spandrel_c = np.array([0.16, 0.15, 0.14], dtype=np.float32)[None, None, :] * (0.80 + 0.35 * luma)
    dark_win = np.array([0.03, 0.04, 0.05], dtype=np.float32)[None, None, :]
    col = limestone * (1.0 - win_bay - spandrel_bay) + spandrel_c * spandrel_bay + dark_win * win_bay
    col = np.clip(col, 0.02, 0.90)
    ao = np.clip(0.95 - 0.50 * win_bay - 0.18 * spandrel_bay, 0.22, 1.0)
    rough = np.clip(0.76 + 0.18 * rgh - 0.42 * win_bay, 0.20, 0.95)
    met = 0.04 + 0.24 * win_bay
    orm = np.concatenate([ao, rough, met], axis=2)
    return _save_pbr("GABR_artdeco_stone", col, orm, nor, n_str=0.88)


def _mat_hazard_stripe() -> bpy.types.Material:
    """Sọc chéo vàng – đen cảnh báo công nghiệp sắc nét cho khung cổng hầm."""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "metal_plate_02"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    stripe = (((xx + yy) * 9.0) % 1.0 < 0.50).astype(np.float32)[:, :, None]
    grime = 0.78 + 0.26 * np.mean(diff, axis=2, keepdims=True)
    yel = np.array([0.94, 0.71, 0.09], dtype=np.float32)[None, None, :]
    blk = np.array([0.07, 0.07, 0.08], dtype=np.float32)[None, None, :]
    col = np.clip((yel * stripe + blk * (1.0 - stripe)) * grime, 0.03, 0.96)
    rough = np.clip(0.45 + 0.28 * rgh, 0.25, 0.84)
    orm = np.concatenate([np.full_like(rough, 0.94), rough, np.full_like(rough, 0.24)], axis=2)
    return _save_pbr("GABR_hazard_stripes", col, orm, nor, n_str=0.55)


def _mat_helipad_h() -> tuple[bpy.types.Material, bool]:
    """Mặt bãi đáp trực thăng nhựa đường xám đen kẻ vòng tròn định vị + chữ H chuẩn tâm."""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "brushed_concrete"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    px = (xx - 0.5) * 2.0
    py = (yy - 0.5) * 2.0
    rr = np.hypot(px, py)

    ring_yel = ((rr >= 0.66) & (rr <= 0.72)).astype(np.float32)[:, :, None] * 0.82
    border_yel = ((np.abs(px) > 0.90) | (np.abs(py) > 0.90)).astype(np.float32)[:, :, None] * 0.48

    # Chữ H chuẩn tâm sắc nét bên trong vòng tròn
    h_left = (px >= -0.28) & (px <= -0.17) & (np.abs(py) <= 0.34)
    h_right = (px >= 0.17) & (px <= 0.28) & (np.abs(py) <= 0.34)
    h_bar = (np.abs(px) <= 0.28) & (np.abs(py) <= 0.058)
    h_mask = (h_left | h_right | h_bar).astype(np.float32)[:, :, None] * 0.86

    luma = np.mean(diff, axis=2, keepdims=True)
    asph = np.array([0.14, 0.15, 0.16], dtype=np.float32)[None, None, :] * (0.72 + 0.52 * luma)
    yel = np.array([0.62, 0.49, 0.19], dtype=np.float32)[None, None, :] * (0.68 + 0.42 * luma)
    wht = np.array([0.64, 0.65, 0.62], dtype=np.float32)[None, None, :] * (0.70 + 0.40 * luma)

    col = asph * (1.0 - np.clip(ring_yel + border_yel + h_mask, 0.0, 1.0)) + yel * np.clip(ring_yel + border_yel, 0.0, 1.0) + wht * h_mask
    col = np.clip(col, 0.04, 0.88)
    rough = np.clip(0.74 + 0.20 * rgh - 0.08 * h_mask, 0.45, 0.96)
    orm = np.concatenate([np.full_like(rough, 0.92), rough, np.zeros_like(rough)], axis=2)
    return _save_pbr("GABR_helipad_h", col, orm, nor, n_str=0.72), bool(h_mask.sum() > 500)


def _mat_turbine_white() -> bpy.types.Material:
    """Thép sơn xám tro công nghiệp ám khói chiến trường & đai gỉ nâu sẫm tại khớp ống tua-bin gió."""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "painted_plaster_wall"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)
    band = (
        np.exp(-(((yy - 0.18) / 0.028) ** 2))
        + np.exp(-(((yy - 0.46) / 0.024) ** 2))
        + np.exp(-(((yy - 0.74) / 0.022) ** 2))
        + 0.72 * smoothstep_np(0.0, 0.12, 0.12 - yy)
    )
    grime = 0.18 * (0.5 + 0.5 * np.sin(xx * 22.0 + 3.0 * luma[:, :, 0]))[:, :, None]
    rust_m = np.clip(band[:, :, None] * (0.60 + 0.55 * luma), 0.0, 0.82)
    wht = np.array([0.55, 0.53, 0.49], dtype=np.float32)[None, None, :] * (0.76 + 0.40 * luma) * (1.0 - grime)
    rust = np.array([0.32, 0.18, 0.10], dtype=np.float32)[None, None, :]
    col = np.clip(wht * (1.0 - rust_m) + rust * rust_m, 0.06, 0.86)
    rough = np.clip(0.54 + 0.26 * rgh + 0.20 * rust_m, 0.34, 0.92)
    orm = np.concatenate([np.full_like(rough, 0.90), rough, np.full_like(rough, 0.32)], axis=2)
    return _save_pbr("GABR_turbine_white", col, orm, nor, n_str=0.68)


def _mat_radar_dish() -> bpy.types.Material:
    """Lòng chảo rada parabol hợp kim sơn xám trắng phong hóa chia múi đồng tâm & xuyên tâm."""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "metal_plate"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    px, py = (xx - 0.5) * 2.0, (yy - 0.5) * 2.0
    rr = np.hypot(px, py)
    ang = (np.arctan2(py, px) + math.pi) / (2.0 * math.pi)
    seam_r = (np.abs((rr * 5.0) % 1.0 - 0.5) > 0.47).astype(np.float32)
    seam_a = (np.abs((ang * 16.0) % 1.0 - 0.5) > 0.475).astype(np.float32)
    seams = np.clip(seam_r + seam_a, 0.0, 1.0)[:, :, None]

    luma = np.mean(diff, axis=2, keepdims=True)
    center_grime = np.exp(-((rr / 0.30) ** 2))[:, :, None] * 0.26
    rust_streak = np.clip((luma - 0.58) * 1.6, 0.0, 0.22)
    pale_alu = np.array([0.56, 0.53, 0.48], dtype=np.float32)[None, None, :] * (0.78 + 0.40 * luma)
    rust_c = np.array([0.38, 0.26, 0.18], dtype=np.float32)[None, None, :]
    dish_b = pale_alu * (1.0 - rust_streak) + rust_c * rust_streak
    col = np.clip(dish_b * (1.0 - 0.30 * seams - center_grime), 0.09, 0.90)
    rough = np.clip(0.42 + 0.26 * rgh, 0.26, 0.82)
    orm = np.concatenate([np.clip(0.94 - 0.22 * seams, 0.5, 1.0), rough, np.full_like(rough, 0.44)], axis=2)
    return _save_pbr("GABR_radar_dish", col, orm, nor, n_str=0.60)


def _mat_dome_glass() -> bpy.types.Material:
    """Vật liệu kính vòm quan sát BLEND chuẩn glTF (có baseColorTexture RGBA)."""
    res = 256
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    grad = 0.82 + 0.18 * np.cos((yy - 0.5) * math.pi)
    col = np.clip(np.array([0.44, 0.56, 0.60], dtype=np.float32)[None, None, :] * grad[:, :, None], 0.08, 0.95)
    rgba = np.dstack([col, np.full((res, res), 0.46, dtype=np.float32)])
    orm = np.dstack([np.full((res, res), 0.96, np.float32), np.full((res, res), 0.14, np.float32), np.full((res, res), 0.18, np.float32)])
    nor = np.dstack([np.full((res, res), 0.5, np.float32), np.full((res, res), 0.5, np.float32), np.ones((res, res), np.float32)])
    c_i = kit.save_np_img(rgba, kit.BAKED_DIR / "gabr_dome_glass_col.png", is_data=False)
    o_i = kit.save_np_img(orm, kit.BAKED_DIR / "gabr_dome_glass_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor, kit.BAKED_DIR / "gabr_dome_glass_nor.jpg", is_data=True)
    mat = kit.make_principled_gltf_material("GABR_dome_glass", c_i, o_i, n_i, normal_strength=0.15)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    col_tex = next((n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image == c_i), None)
    if bsdf and col_tex and "Alpha" in bsdf.inputs:
        mat.node_tree.links.new(col_tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


def _mat_tunnel_void() -> bpy.types.Material:
    """Lòng hầm tối nhung mờ (roughness = 0.99) tạo chiều sâu hút mắt."""
    res = 128
    col = np.full((res, res, 3), 0.016, dtype=np.float32)
    orm = np.dstack([np.full((res, res), 0.25, np.float32), np.full((res, res), 0.99, np.float32), np.zeros((res, res), np.float32)])
    nor = np.dstack([np.full((res, res), 0.5, np.float32), np.full((res, res), 0.5, np.float32), np.ones((res, res), np.float32)])
    return _save_pbr("GABR_tunnel_void", col, orm, nor, n_str=0.10)


def _mat_tire_rubber() -> bpy.types.Material:
    """Cao su lốp gai xe quân sự / công trình đen nhám bám bụi tro đất chiến trường (0% bóng nhựa!)."""
    res = 256
    tdir = kit.POLY_DIR / "textures" / "brushed_concrete"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    luma = np.mean(diff, axis=2, keepdims=True)
    rub = np.array([0.055, 0.055, 0.058], dtype=np.float32)[None, None, :]
    dust = np.array([0.24, 0.21, 0.17], dtype=np.float32)[None, None, :]
    m_d = smoothstep_np(0.54, 0.86, luma) * 0.42
    col = np.clip(rub * (1.0 - m_d) + dust * m_d, 0.02, 0.45)
    rough = np.clip(0.84 + 0.12 * rgh, 0.72, 0.98)
    orm = np.concatenate([np.clip(0.75 + 0.25 * luma, 0.35, 1.0), rough, np.zeros_like(rough)], axis=2)
    return _save_pbr("GABR_tire_rubber", col, orm, nor, n_str=0.85)


def build_materials() -> tuple[dict[str, bpy.types.Material], bool]:
    ph = kit.build_polyhaven_gltf_material
    heli_mat, has_h = _mat_helipad_h()
    mats = {
        "cutaway_strata": _mat_cutaway_strata(),
        "canyon_cliff": _mat_canyon_cliff(),
        "ash_wasteland": _mat_ash_wasteland(),
        "cracked_mud": _mat_cracked_mud(),
        "asphalt_road": _mat_asphalt_road(),
        "bunker_concrete": _mat_bunker_concrete(),
        "concrete_dark": ph(
            "GABR_concrete_dark", "old_stone_wall_02",
            base_override_linear=(0.24, 0.23, 0.21), metallic=0.0, rough_scale=0.90, rough_bias=0.10, contrast=1.18,
        ),
        "dark_armor": _mat_dark_armor("GABR_dark_armor", (0.16, 0.17, 0.20), met_val=0.68),
        "armor_rib": _mat_dark_armor("GABR_armor_rib", (0.31, 0.33, 0.37), met_val=0.74),
        "armored_train": _mat_dark_armor("GABR_armored_train", (0.28, 0.30, 0.29), met_val=0.60),
        "bridge_red": _mat_bridge_red_rust(),
        "rusted_steel": ph(
            "GABR_rusted_steel", "rusty_metal_03",
            base_override_linear=(0.24, 0.13, 0.08), metallic=0.66, rough_scale=0.68, rough_bias=0.08, contrast=1.20,
        ),
        "cable_steel": _mat_dark_armor("GABR_cable_steel", (0.18, 0.16, 0.15), met_val=0.78),
        "glass_curtain": _mat_glass_curtain(),
        "artdeco_stone": _mat_artdeco_stone(),
        "hazard_stripe": _mat_hazard_stripe(),
        "helipad_h": heli_mat,
        "turbine_white": _mat_turbine_white(),
        "radar_dish": _mat_radar_dish(),
        "dome_glass": _mat_dome_glass(),
        "tunnel_void": _mat_tunnel_void(),
        "yellow_machinery": _mat_dark_armor("GABR_yellow_machinery", (0.82, 0.56, 0.08), met_val=0.38),
        "tire_rubber": _mat_tire_rubber(),
        "crate_olive": ph(
            "GABR_crate_olive", "brown_planks_03",
            base_override_linear=(0.30, 0.27, 0.17), metallic=0.15, rough_scale=0.82, rough_bias=0.08, contrast=1.15,
        ),
    }
    return mats, has_h


# ==============================================================================
# 2. BỘ PRIMITIVE HÌNH HỌC ĐẶC `2-MANIFOLD` TUYỆT ĐỐI (`open_edges == 0`)
# ==============================================================================

def _assign_box_uv_face(f: bmesh.types.BMFace, uv_lay, uv_scale: float = 0.16) -> None:
    n = f.normal
    ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
    for lp in f.loops:
        co = lp.vert.co
        if az >= ax and az >= ay:
            u, v = co.x * uv_scale, co.y * uv_scale
        elif ax >= ay:
            u, v = co.y * uv_scale, co.z * uv_scale
        else:
            u, v = co.x * uv_scale, co.z * uv_scale
        lp[uv_lay].uv = (u, v)


def _add_closed_loft(
    bm: bmesh.types.BMesh,
    rings: list[list[tuple[float, float, float]]],
    mat_index: int = 0,
    uv_lay=None,
    uv_scale: float = 0.16,
) -> list[bmesh.types.BMFace]:
    """
    Đúc khối ống đa giác kín `2-manifold` từ danh sách vòng đỉnh đồng bậc `M >= 3`:
    đáy phẳng + các dải mặt bên tứ giác + nắp đỉnh phẳng, tự động đảm bảo pháp tuyến hướng ra ngoài!
    """
    assert len(rings) >= 2
    m = len(rings[0])
    assert m >= 3 and all(len(r) == m for r in rings)
    v_rings = [[bm.verts.new(pt) for pt in r] for r in rings]
    created: list[bmesh.types.BMFace] = []

    # Đáy (ngược chiều) & Đỉnh (cùng chiều)
    f_bot = bm.faces.new(list(reversed(v_rings[0])))
    created.append(f_bot)
    for r_i in range(len(v_rings) - 1):
        ra, rb = v_rings[r_i], v_rings[r_i + 1]
        for k in range(m):
            kn = (k + 1) % m
            f_side = bm.faces.new([ra[k], ra[kn], rb[kn], rb[k]])
            created.append(f_side)
    f_top = bm.faces.new(v_rings[-1])
    created.append(f_top)

    bmesh.ops.recalc_face_normals(bm, faces=created)
    if uv_lay is not None:
        for f in created:
            f.material_index = mat_index
            _assign_box_uv_face(f, uv_lay, uv_scale)
    else:
        for f in created:
            f.material_index = mat_index
    return created


def _add_closed_box(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    sx: float,
    sy: float,
    yaw_rad: float = 0.0,
    top_scale: tuple[float, float] = (1.0, 1.0),
    top_shift: tuple[float, float] = (0.0, 0.0),
    mat_index: int = 0,
    uv_lay=None,
    uv_scale: float = 0.18,
) -> list[bmesh.types.BMFace]:
    """Đúc khối hộp / chóp cụt vuông vát nghiêng kín `2-manifold`."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hx0, hy0 = sx * 0.5, sy * 0.5
    hx1, hy1 = hx0 * top_scale[0], hy0 * top_scale[1]
    base_pts = [(-hx0, -hy0), (hx0, -hy0), (hx0, hy0), (-hx0, hy0)]
    top_pts = [
        (-hx1 + top_shift[0], -hy1 + top_shift[1]),
        (hx1 + top_shift[0], -hy1 + top_shift[1]),
        (hx1 + top_shift[0], hy1 + top_shift[1]),
        (-hx1 + top_shift[0], hy1 + top_shift[1]),
    ]
    r0 = [(cx + px * ca - py * sa, cy + px * sa + py * ca, z0) for px, py in base_pts]
    r1 = [(cx + px * ca - py * sa, cy + px * sa + py * ca, z1) for px, py in top_pts]
    return _add_closed_loft(bm, [r0, r1], mat_index=mat_index, uv_lay=uv_lay, uv_scale=uv_scale)


def _add_closed_tube_segment(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    radius: float,
    sides: int = 8,
    r1: float | None = None,
    mat_index: int = 0,
    uv_lay=None,
    uv_scale: float = 0.22,
) -> list[bmesh.types.BMFace]:
    """Đúc đoạn thanh tròn / dây cáp / ống thép kín 2 đầu `2-manifold` nối p0 -> p1."""
    dv = p1 - p0
    L = dv.length
    if L < 1e-5:
        return []
    rad1 = radius if r1 is None else r1
    w = dv / L
    up = Vector((0.0, 0.0, 1.0)) if abs(w.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    u = up.cross(w).normalized()
    v = w.cross(u).normalized()
    ring0, ring1 = [], []
    for k in range(sides):
        a = 2.0 * math.pi * k / sides
        ca, sa = math.cos(a), math.sin(a)
        d_rad = u * ca + v * sa
        c0 = p0 + d_rad * radius
        c1 = p1 + d_rad * rad1
        ring0.append((c0.x, c0.y, c0.z))
        ring1.append((c1.x, c1.y, c1.z))
    return _add_closed_loft(bm, [ring0, ring1], mat_index=mat_index, uv_lay=uv_lay, uv_scale=uv_scale)


def _add_closed_beam_p0p1(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    w_u: float,
    h_v: float,
    mat_index: int = 0,
    uv_lay=None,
    uv_scale: float = 0.22,
) -> list[bmesh.types.BMFace]:
    """Đúc thanh dầm hộp vuông nối p0 -> p1 kín 2 đầu `2-manifold`."""
    dv = p1 - p0
    L = dv.length
    if L < 1e-5:
        return []
    w = dv / L
    up = Vector((0.0, 0.0, 1.0)) if abs(w.z) < 0.92 else Vector((0.0, 1.0, 0.0))
    u = up.cross(w).normalized() * (w_u * 0.5)
    v = w.cross(u).normalized() * (h_v * 0.5)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    r0 = [tuple(p0 + sx * u + sy * v) for sx, sy in corners]
    r1 = [tuple(p1 + sx * u + sy * v) for sx, sy in corners]
    return _add_closed_loft(bm, [r0, r1], mat_index=mat_index, uv_lay=uv_lay, uv_scale=uv_scale)


def _finalize_bm_object(
    scene: bpy.types.Scene,
    name: str,
    bm: bmesh.types.BMesh,
    materials: list[bpy.types.Material],
    parent: bpy.types.Object | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(f"{name}_mesh")
    bm.to_mesh(me)
    bm.free()
    for m in materials:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "XYZ"
    ob.location = location
    ob.rotation_euler = rotation_xyz
    scene.collection.objects.link(ob)
    if parent is not None:
        kit.parent_keep_local(ob, parent)
    return ob


def _measure_norm_metrics(ob: bpy.types.Object, is_horizontal_x: bool = False) -> dict:
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    open_e = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    non_man = sum(1 for e in bm.edges if not e.is_manifold)
    V = np.array([[v.co.x, v.co.y, v.co.z] for v in bm.verts], dtype=np.float64)
    bm.free()
    az = float(np.polyfit(V[:, 2], V[:, 0], 1)[0]) if len(V) > 4 else 0.0
    bz = float(np.polyfit(V[:, 2], V[:, 1], 1)[0]) if len(V) > 4 else 0.0
    slope_mag = abs(bz) if is_horizontal_x else math.hypot(az, bz)
    lean = round(math.degrees(math.atan(slope_mag)), 4)
    h = float(V[:, 2].max() - V[:, 2].min())
    Vb = V[V[:, 2] <= float(V[:, 2].min()) + 0.06 * max(h, 0.1)]
    cx = 0.5 * float(Vb[:, 0].min() + Vb[:, 0].max())
    cy = 0.5 * float(Vb[:, 1].min() + Vb[:, 1].max())
    return {
        "open_edges": open_e,
        "non_manifold_edges": non_man,
        "lean_deg": lean,
        "base_center_err_m": round(math.hypot(cx, cy), 5),
    }


# ==============================================================================
# 3. KHỐI ĐỊA CHẤT CẮT LỚP XÁM TRO 70×70 M & HẺM VỰC SÔNG KHÔ (`2-MANIFOLD`)
# ==============================================================================

def build_geological_canyon_and_roads(ctx: Ctx, parent: bpy.types.Object) -> None:
    """
    Đúc đặc 1 khối địa chất `70 × 70 m` (`GAB_cutaway_geological_block`) kín tuyệt đối `2-manifold`
    gồm 5 vật liệu liền mạch:
      0: cutaway_strata (4 mặt cắt bên & đáy z=0)
      1: ash_wasteland  (cao nguyên xám tro)
      2: canyon_cliff   (vách hẻm vực dốc phân tầng)
      3: cracked_mud    (lòng sông khô nứt chân chim uốn chữ S)
      4: asphalt_road   (tuyến đường nhựa sân trũng dẫn vào Cổng Hầm Dưới & đường đầu cầu)
    Kèm `GAB_dry_riverbed` (các dải cồn bùn nứt & đá tảng ven hẻm vực `2-manifold`, `0` giao cắt công trình).
    """
    N = 192  # Bước lưới 0.364 m mịn sắc nét cho vách hẻm vực uốn chéo (C2!)
    xs = np.linspace(-lay.HALF_SPAN, lay.HALF_SPAN, N + 1)
    ys = np.linspace(-lay.HALF_SPAN, lay.HALF_SPAN, N + 1)
    XX, YY = np.meshgrid(xs, ys, indexing="ij")
    ZZ = lay.terrain_height_grid(XX, YY)

    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")

    top_v = [[bm.verts.new((float(XX[i, j]), float(YY[i, j]), float(ZZ[i, j]))) for j in range(N + 1)] for i in range(N + 1)]

    # Vòng biên đáy z = 0.0 đúng theo chu vi lưới để 100% 2-manifold (0 T-junction!)
    perim_ij: list[tuple[int, int]] = []
    for i in range(N):
        perim_ij.append((i, 0))
    for j in range(N):
        perim_ij.append((N, j))
    for i in range(N, 0, -1):
        perim_ij.append((i, N))
    for j in range(N, 0, -1):
        perim_ij.append((0, j))

    bot_ring = [bm.verts.new((float(xs[i]), float(ys[j]), 0.0)) for i, j in perim_ij]

    # Tính trước khoảng cách từ từng ô mặt trên tới hệ thống Hẻm Vực Chữ Y & Đường Đầu Cầu
    cx_grid = 0.25 * (XX[:-1, :-1] + XX[1:, :-1] + XX[1:, 1:] + XX[:-1, 1:])
    cy_grid = 0.25 * (YY[:-1, :-1] + YY[1:, :-1] + YY[1:, 1:] + YY[:-1, 1:])
    d_main_g, u_main_g = lay.main_river_distance(cx_grid, cy_grid)
    d_rift_g, u_rift_g = lay.north_rift_distance(cx_grid, cy_grid)
    # Khoảng cách tới đường dẫn lên Cầu Treo Đỏ trên Đảo Tây Nam: (-22.5, -34.8) -> (-11.8, -30.6)
    ap_ax, ap_ay = -22.5, -34.8
    ap_vx, ap_vy = lay.BRIDGE_SOUTH_ABUT[0] - ap_ax, lay.BRIDGE_SOUTH_ABUT[1] - ap_ay
    ap_v2 = ap_vx * ap_vx + ap_vy * ap_vy
    ap_t = np.clip(((cx_grid - ap_ax) * ap_vx + (cy_grid - ap_ay) * ap_vy) / ap_v2, 0.0, 1.0)
    d_sw_road_g = np.hypot(cx_grid - (ap_ax + ap_t * ap_vx), cy_grid - (ap_ay + ap_t * ap_vy))

    # Mặt trên chia vật liệu theo độ dốc, đáy sông chữ Y & các tuyến đường nhựa
    for i in range(N):
        for j in range(N):
            v00, v10, v11, v01 = top_v[i][j], top_v[i + 1][j], top_v[i + 1][j + 1], top_v[i][j + 1]
            f = bm.faces.new([v00, v10, v11, v01])
            f.normal_update()
            cx = float(cx_grid[i, j])
            cy = float(cy_grid[i, j])
            cz = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)
            dm_ij = float(d_main_g[i, j])
            dr_ij = float(d_rift_g[i, j])

            in_main_bed = dm_ij < 3.85 and cz < 6.25
            in_rift_bed = dr_ij < 2.45 and cz < 7.85
            in_low_road = (abs(cx - lay.LOWER_ROAD_X) < 2.55 and -34.4 < cy < lay.LOWER_PORTAL_Y + 0.6 and cz < 10.2)
            in_sw_road = (float(d_sw_road_g[i, j]) < 2.15 and cz > 14.5)
            in_fort_road = (abs(cx - lay.WEST_GATE_XY[0]) < 2.35 and -3.8 < cy < 5.2 and cz > 20.5)

            if in_main_bed or in_rift_bed:
                f.material_index = 3
                for lp in f.loops:
                    dm_v, um_v = lay.main_river_distance(lp.vert.co.x, lp.vert.co.y)
                    dr_v, ur_v = lay.north_rift_distance(lp.vert.co.x, lp.vert.co.y)
                    if in_main_bed:
                        lp[uv_lay].uv = (0.5 + float(dm_v) / 7.8, float(um_v) * 4.8)
                    else:
                        lp[uv_lay].uv = (0.5 + float(dr_v) / 5.2, float(ur_v) * 4.2)
            elif in_low_road or in_sw_road or in_fort_road:
                f.material_index = 4
                for lp in f.loops:
                    rx_c = lay.LOWER_ROAD_X if in_low_road else (lay.WEST_GATE_XY[0] if in_fort_road else -16.5)
                    u_a = 0.5 + (lp.vert.co.x - rx_c) / 5.2
                    v_a = lp.vert.co.y * 0.14
                    lp[uv_lay].uv = (u_a, v_a)
            elif f.normal.z < 0.72:
                f.material_index = 2
                _assign_box_uv_face(f, uv_lay, uv_scale=0.085)
            else:
                f.material_index = 1
                _assign_box_uv_face(f, uv_lay, uv_scale=0.075)

    # 4 Mặt cắt địa chất xung quanh (UV trải dọc Z chuẩn địa tầng trầm tích!)
    m_p = len(perim_ij)
    for k in range(m_p):
        kn = (k + 1) % m_p
        i0, j0 = perim_ij[k]
        i1, j1 = perim_ij[kn]
        vt0, vt1 = top_v[i0][j0], top_v[i1][j1]
        vb0, vb1 = bot_ring[k], bot_ring[kn]
        fs = bm.faces.new([vb0, vb1, vt1, vt0])
        fs.material_index = 0
        for lp in fs.loops:
            co = lp.vert.co
            s_along = (co.x + co.y) * 0.045
            v_z = min(0.98, max(0.02, co.z / 22.0))
            lp[uv_lay].uv = (s_along, v_z)

    # Đáy kín bằng quạt tâm (0, 0, 0) để tam giác hóa đáy sạch sẽ 100% 2-manifold
    v_bot_ctr = bm.verts.new((0.0, 0.0, 0.0))
    for k in range(m_p):
        kn = (k + 1) % m_p
        fb = bm.faces.new([bot_ring[kn], bot_ring[k], v_bot_ctr])
        fb.material_index = 0
        _assign_box_uv_face(fb, uv_lay, uv_scale=0.04)

    mats_geo = [
        ctx.mats["cutaway_strata"],
        ctx.mats["ash_wasteland"],
        ctx.mats["canyon_cliff"],
        ctx.mats["cracked_mud"],
        ctx.mats["asphalt_road"],
    ]
    _finalize_bm_object(ctx.scene, "GAB_cutaway_geological_block", bm, mats_geo, parent=parent)

    # Đá tảng talus dọc hai nhánh hẻm vực chữ Y + mố trụ cầu cũ đã bị đánh sập dưới lòng sông khô (`GAB_dry_riverbed`)
    bm_riv = bmesh.new()
    uv_riv = bm_riv.loops.layers.uv.new("UVMap")
    rng = np.random.default_rng(819)
    p1_xy = lay.bridge_point(lay.BRIDGE_T1)
    p2_xy = lay.bridge_point(lay.BRIDGE_T2)
    boulder_candidates = [
        (7.2, -31.8), (11.2, -30.5), (2.2, -26.5), (7.6, -24.0),
        (-2.2, -21.8), (2.8, -19.2), (-14.2, -17.6), (-13.5, -12.2),
        (-22.5, -15.8), (-24.5, -10.4), (-30.5, -16.6), (-31.8, -11.4),
        (-16.2, -8.5), (-21.4, -5.2), (-15.2, 7.8), (-22.0, 9.5),
        (-16.0, 17.5), (-21.2, 21.0), (-17.2, 29.5), (-22.5, 31.0),
    ]
    for bx, by in boulder_candidates:
        if math.hypot(bx - p1_xy[0], by - p1_xy[1]) < 5.6 or math.hypot(bx - p2_xy[0], by - p2_xy[1]) < 5.2:
            continue
        if abs(by - lay.NORTH_TRUSS_WEST[1]) < 3.4 and -24.5 < bx < -11.0:
            continue
        bz = lay.terrain_height_at(bx, by) + 0.02
        bw = float(rng.uniform(1.0, 1.9))
        bd = float(rng.uniform(0.9, 1.7))
        bh = float(rng.uniform(0.65, 1.55))
        _add_closed_box(
            bm_riv, bx, by, bz, bz + bh, bw, bd,
            yaw_rad=float(rng.uniform(0.0, math.pi)),
            top_scale=(0.58, 0.54),
            top_shift=(float(rng.uniform(-0.15, 0.15)), float(rng.uniform(-0.15, 0.15))),
            mat_index=0, uv_lay=uv_riv, uv_scale=0.25,
        )
    # 2 mố trụ cầu bê tông cũ bị đánh sập dưới đáy sông tại (-20.2, -13.6) — chứng tích đường cũ đã đứt!
    for ox_r, oy_r, h_st in [(-20.4, -14.4, 2.65), (-19.8, -12.0, 1.95)]:
        zr0 = lay.terrain_height_at(ox_r, oy_r) + 0.02
        _add_closed_box(bm_riv, ox_r, oy_r, zr0, zr0 + h_st, 1.35, 1.05, yaw_rad=0.22, top_scale=(0.78, 0.82), mat_index=1, uv_lay=uv_riv)
        _add_closed_box(bm_riv, ox_r + 0.25, oy_r, zr0 + h_st + 0.01, zr0 + h_st + 0.85, 0.08, 0.08, mat_index=2, uv_lay=uv_riv)
    _finalize_bm_object(
        ctx.scene, "GAB_dry_riverbed", bm_riv,
        [ctx.mats["canyon_cliff"], ctx.mats["bunker_concrete"], ctx.mats["rusted_steel"]], parent=parent,
    )

    # Mỏm đá địa tầng đa diện 9 cạnh bất đối xứng tự nhiên dọc vách hẻm vực chữ Y & Escarpment (`GAB_cliff_outcrops`)
    bm_oc = bmesh.new()
    uv_oc = bm_oc.loops.layers.uv.new("UVMap")

    def add_fractured_crag(cx_r: float, cy_r: float, z0_r: float, rx_r: float, ry_r: float, h_r: float, seed_i: int) -> None:
        m_v = 9
        rings_r = []
        for kz, (uz, sh_f) in enumerate([(0.0, 1.05), (0.48, 0.88), (0.82, 0.64), (1.0, 0.36)]):
            ring_k = []
            for kv in range(m_v):
                ang = 2.0 * math.pi * kv / m_v + 0.37 * seed_i + 0.09 * kz
                irr = 0.74 + 0.32 * math.sin(kv * 2.7 + seed_i * 1.9) + 0.16 * math.cos(kv * 4.1 - kz)
                px = cx_r + rx_r * sh_f * irr * math.cos(ang) + 0.12 * uz * math.sin(seed_i)
                py = cy_r + ry_r * sh_f * irr * math.sin(ang) - 0.12 * uz * math.cos(seed_i)
                ring_k.append((px, py, z0_r + h_r * uz))
            rings_r.append(ring_k)
        _add_closed_loft(bm_oc, rings_r, mat_index=0, uv_lay=uv_oc, uv_scale=0.18)

    outcrop_pts = [
        (3.8, -28.0, 1.6, 1.3, 2.3), (-0.8, -23.5, 1.7, 1.4, 2.6), (2.4, -14.2, 1.8, 1.4, 2.8),
        (5.6, -6.5, 1.7, 1.4, 2.7), (9.2, -1.8, 1.8, 1.4, 2.9),
        (-16.2, -21.5, 1.6, 1.3, 2.4), (-23.8, -18.5, 1.7, 1.4, 2.5), (-31.5, -18.8, 1.6, 1.3, 2.3),
        (-22.8, -8.5, 1.6, 1.3, 2.4), (-14.8, -6.8, 1.6, 1.4, 2.5),
        (-14.6, 11.2, 1.6, 1.3, 2.4), (-22.8, 13.8, 1.6, 1.3, 2.4), (-15.0, 26.5, 1.7, 1.4, 2.6),
        (26.6, 8.6, 1.8, 1.4, 3.2), (29.8, 9.0, 2.0, 1.5, 3.6), (32.4, 7.8, 1.7, 1.4, 3.0),
    ]
    for idx_o, (ox, oy, orx, ory, oh) in enumerate(outcrop_pts):
        if math.hypot(ox - p1_xy[0], oy - p1_xy[1]) < 5.6 or math.hypot(ox - p2_xy[0], oy - p2_xy[1]) < 5.2:
            continue
        oz = max(1.0, lay.terrain_height_at(ox, oy) - 0.65)
        add_fractured_crag(ox, oy, oz, orx, ory, oh, idx_o + 3)

    _finalize_bm_object(ctx.scene, "GAB_cliff_outcrops", bm_oc, [ctx.mats["canyon_cliff"], ctx.mats["bunker_concrete"]], parent=parent)


# ==============================================================================
# 4. CỤM CAO ỐC CHỌC TRỜI ĐỔ NÁT, KHUNG NHÀ CỐT THÉP & CẦU TREO ĐỎ GOLDEN GATE
# ==============================================================================

def _rot2d(x: float, y: float, ang: float) -> tuple[float, float]:
    c, s = math.cos(ang), math.sin(ang)
    return (x * c - y * s, x * s + y * c)


def _build_skyscraper_spire(ctx: Ctx, parent: bpy.types.Object) -> None:
    """
    Tháp kính vát kim tự 8 mặt lộ khung xương thép chữ I gỉ (`GAB_skyscraper_spire`):
    - Căn tường song song tuyệt đối với trục khay X, Y (xoay bù `-CAM_FACE_YAW` trong không gian cục bộ,
      đặt object `rotation_euler = (0, 0, CAM_FACE_YAW)` để vừa thẳng khay vừa hướng mặt `-Y` về camera!).
    - Hốc vỡ 3D khoét lõm sâu vào thân kính ở tầng dưới và tầng trên, bên trong dựng cột & dầm thép chữ I gỉ thật!
    - Đúc 100% từ các khối kín 2-manifold (`open_edges == 0`, `non_manifold_edges == 0`, `lean < 1.5°`, tâm đế `(0, 0)`).
    """
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    inv_yaw = -CAM_FACE_YAW

    h_podium = 3.60
    h_roof = lay.Z_SPIRE_ROOF - lay.Z_SPIRE_PAD
    h_tip = lay.Z_SPIRE_TIP - lay.Z_SPIRE_PAD

    # 1. Đế podium bê tông 3 tầng thanh thoát (6.2 x 6.2 m — sửa A3!)
    _add_closed_box(bm, 0.0, 0.0, 0.0, h_podium, 6.20, 6.20, yaw_rad=inv_yaw, mat_index=1, uv_lay=uv_lay, uv_scale=0.16)
    _add_closed_box(bm, 0.0, 0.0, h_podium, h_podium + 0.32, 6.38, 6.38, yaw_rad=inv_yaw, mat_index=1, uv_lay=uv_lay, uv_scale=0.18)

    # 2. Lõi bê tông – thép tối bên trong thân tháp + Khung giàn cột & sàn thép chữ I gỉ lộ ra ở các tầng vỡ!
    _add_closed_box(
        bm, 0.0, 0.0, h_podium + 0.34, h_roof, 3.35, 3.35,
        yaw_rad=inv_yaw, top_scale=(0.74, 0.74), mat_index=3, uv_lay=uv_lay, uv_scale=0.20,
    )

    bands = [
        (h_podium + 0.34, 5.20, False),
        (5.22, 11.20, True),
        (11.22, 14.50, False),
        (14.52, 20.60, True),
        (20.62, h_roof, False),
    ]
    for zb0, zb1, breached in bands:
        for z_pair_idx, zz in enumerate((zb0, zb1)):
            u_h = (zz - h_podium) / (h_roof - h_podium)
            half_w = 3.06 * (1.0 - 0.30 * u_h)
            chamf = 0.18 + 0.62 * u_h
            c_in = half_w * (1.0 - chamf)
            oct_world = [
                (-c_in, -half_w), (c_in, -half_w),
                (half_w, -c_in), (half_w, c_in),
                (c_in, half_w), (-c_in, half_w),
                (-half_w, c_in), (-half_w, -c_in),
            ]
            pts_loc = []
            for idx_p, (wx, wy) in enumerate(oct_world):
                if breached and idx_p in (1, 2, 3):
                    wx *= 0.58
                    wy *= 0.58
                lx, ly = _rot2d(wx, wy, inv_yaw)
                pts_loc.append((lx, ly, zz))
            if z_pair_idx == 0:
                ring_lo = pts_loc
            else:
                ring_hi = pts_loc
        _add_closed_loft(bm, [ring_lo, ring_hi], mat_index=0, uv_lay=uv_lay, uv_scale=0.16)

        if breached:
            n_fl = 5
            for kf in range(n_fl):
                zf = zb0 + (zb1 - zb0) * (kf + 0.5) / n_fl
                u_f = (zf - h_podium) / (h_roof - h_podium)
                hw = 2.92 * (1.0 - 0.30 * u_f)
                for sgn_a in (-1.0, 1.0):
                    la1 = _rot2d(-hw * 0.66, sgn_a * hw * 0.86, inv_yaw)
                    lb1 = _rot2d(hw * 0.66, sgn_a * hw * 0.86, inv_yaw)
                    _add_closed_beam_p0p1(bm, Vector((la1[0], la1[1], zf)), Vector((lb1[0], lb1[1], zf)), 0.12, 0.15, mat_index=2, uv_lay=uv_lay)
                    la2 = _rot2d(sgn_a * hw * 0.86, -hw * 0.66, inv_yaw)
                    lb2 = _rot2d(sgn_a * hw * 0.86, hw * 0.66, inv_yaw)
                    _add_closed_beam_p0p1(bm, Vector((la2[0], la2[1], zf)), Vector((lb2[0], lb2[1], zf)), 0.12, 0.15, mat_index=2, uv_lay=uv_lay)
                    # Dầm ngang neo thẳng từ dầm biên vào lõi bê tông trung tâm (0 thanh nào lơ lửng!)
                    ti1 = _rot2d(0.0, sgn_a * 1.45, inv_yaw)
                    to1 = _rot2d(0.0, sgn_a * hw * 0.85, inv_yaw)
                    _add_closed_beam_p0p1(bm, Vector((ti1[0], ti1[1], zf - 0.02)), Vector((to1[0], to1[1], zf - 0.02)), 0.11, 0.12, mat_index=2, uv_lay=uv_lay)
                    ti2 = _rot2d(sgn_a * 1.45, 0.0, inv_yaw)
                    to2 = _rot2d(sgn_a * hw * 0.85, 0.0, inv_yaw)
                    _add_closed_beam_p0p1(bm, Vector((ti2[0], ti2[1], zf - 0.02)), Vector((to2[0], to2[1], zf - 0.02)), 0.11, 0.12, mat_index=2, uv_lay=uv_lay)
            u_m = (0.5 * (zb0 + zb1) - h_podium) / (h_roof - h_podium)
            hw_m = 2.90 * (1.0 - 0.30 * u_m)
            for cx_w, cy_w in [
                (0.35 * hw_m, -0.86 * hw_m), (-0.35 * hw_m, 0.86 * hw_m),
                (0.86 * hw_m, -0.35 * hw_m), (-0.86 * hw_m, 0.35 * hw_m),
                (-0.35 * hw_m, -0.86 * hw_m), (0.35 * hw_m, 0.86 * hw_m),
                (-0.86 * hw_m, -0.35 * hw_m), (0.86 * hw_m, 0.35 * hw_m),
            ]:
                lc = _rot2d(cx_w, cy_w, inv_yaw)
                _add_closed_box(bm, lc[0], lc[1], zb0 + 0.02, zb1 - 0.02, 0.15, 0.15, yaw_rad=inv_yaw, mat_index=2, uv_lay=uv_lay)

    _add_closed_box(bm, 0.0, 0.0, h_roof + 0.02, h_roof + 0.50, 3.35, 3.35, yaw_rad=inv_yaw, mat_index=1, uv_lay=uv_lay)
    ring_r = 1.48
    for k in range(12):
        a0 = 2.0 * math.pi * k / 12
        a1 = 2.0 * math.pi * (k + 1) / 12
        p0 = Vector((ring_r * math.cos(a0), ring_r * math.sin(a0), h_roof + 0.95))
        p1 = Vector((ring_r * math.cos(a1), ring_r * math.sin(a1), h_roof + 0.95))
        _add_closed_tube_segment(bm, p0, p1, 0.09, sides=6, mat_index=2, uv_lay=uv_lay)
    # Thân kim thu sét trung tâm + 4 chân chéo
    _add_closed_tube_segment(
        bm, Vector((0.0, 0.0, h_roof + 0.56)), Vector((0.0, 0.0, h_tip)),
        0.24, sides=8, r1=0.05, mat_index=1, uv_lay=uv_lay,
    )
    for k in range(4):
        ak = 2.0 * math.pi * k / 4.0 + 0.4
        _add_closed_tube_segment(
            bm,
            Vector((1.55 * math.cos(ak), 1.55 * math.sin(ak), h_roof + 0.58)),
            Vector((0.16 * math.cos(ak), 0.16 * math.sin(ak), h_roof + 3.60)),
            0.065, sides=6, mat_index=2, uv_lay=uv_lay,
        )

    ob = _finalize_bm_object(
        ctx.scene,
        "GAB_skyscraper_spire",
        bm,
        [ctx.mats["glass_curtain"], ctx.mats["bunker_concrete"], ctx.mats["rusted_steel"], ctx.mats["concrete_dark"]],
        parent=parent,
        location=(lay.SKYSCRAPER_SPIRE_XY[0], lay.SKYSCRAPER_SPIRE_XY[1], lay.Z_SPIRE_PAD + 0.006),
        rotation_xyz=(0.0, 0.0, CAM_FACE_YAW),
    )
    ctx.parts_norm_qa["skyscraper_spire"] = _measure_norm_metrics(ob)


def _build_skyscraper_artdeco(ctx: Ctx, parent: bpy.types.Object) -> None:
    """
    Cao ốc đá vôi Art Deco giật 5 cấp vỡ mảng sườn lộ khung dầm thép (`GAB_skyscraper_artdeco`):
    kín tuyệt đối `2-manifold`, thẳng trục `< 0,2°`, tâm chân đế `(0, 0)`.
    """
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    inv_yaw = -CAM_FACE_YAW

    h_roof = lay.Z_ARTDECO_ROOF - lay.Z_ARTDECO_PAD  # 23.80 m
    h_tip = lay.Z_ARTDECO_TIP - lay.Z_ARTDECO_PAD    # 32.00 m

    tiers = [
        (0.00, 3.20, 6.90, 5.80, 0),
        (3.22, 7.60, 5.90, 5.00, 0),
        (7.62, 18.60, 4.85, 4.20, 0),
        (18.62, 21.80, 3.80, 3.30, 0),
        (21.82, h_roof, 2.85, 2.50, 1),
    ]
    for z0, z1, sx, sy, m_idx in tiers:
        if abs(z0 - 7.62) < 0.1:
            _add_closed_box(bm, 0.0, 0.0, 7.62, 11.25, sx, sy, yaw_rad=inv_yaw, mat_index=0, uv_lay=uv_lay, uv_scale=0.16)
            _add_closed_box(bm, 0.0, 0.0, 11.27, 14.95, sx * 0.76, sy * 0.76, yaw_rad=inv_yaw, mat_index=3, uv_lay=uv_lay, uv_scale=0.18)
            _add_closed_box(bm, 0.0, 0.0, 14.97, 18.60, sx, sy, yaw_rad=inv_yaw, mat_index=0, uv_lay=uv_lay, uv_scale=0.16)
            for zf in (12.0, 13.1, 14.2):
                for sgn_s in (-1.0, 1.0):
                    la1, lb1 = _rot2d(-2.1, sgn_s * 1.98, inv_yaw), _rot2d(2.1, sgn_s * 1.98, inv_yaw)
                    _add_closed_beam_p0p1(bm, Vector((la1[0], la1[1], zf)), Vector((lb1[0], lb1[1], zf)), 0.13, 0.15, mat_index=2, uv_lay=uv_lay)
                    la2, lb2 = _rot2d(sgn_s * 2.28, -1.82, inv_yaw), _rot2d(sgn_s * 2.28, 1.82, inv_yaw)
                    _add_closed_beam_p0p1(bm, Vector((la2[0], la2[1], zf)), Vector((lb2[0], lb2[1], zf)), 0.13, 0.15, mat_index=2, uv_lay=uv_lay)
            for cx_w, cy_w in [(-0.95, -1.98), (0.95, 1.98), (0.95, -1.98), (-0.95, 1.98), (2.25, -0.95), (-2.25, 0.95)]:
                lc = _rot2d(cx_w, cy_w, inv_yaw)
                _add_closed_box(bm, lc[0], lc[1], 11.30, 14.92, 0.16, 0.16, yaw_rad=inv_yaw, mat_index=2, uv_lay=uv_lay)
        else:
            _add_closed_box(bm, 0.0, 0.0, z0, z1, sx, sy, yaw_rad=inv_yaw, mat_index=m_idx, uv_lay=uv_lay, uv_scale=0.16)

    for sx_s in (-1.0, 1.0):
        for sy_s in (-1.0, 1.0):
            lc = _rot2d(sx_s * 1.72, sy_s * 2.12, inv_yaw)
            _add_closed_box(bm, lc[0], lc[1], 3.25, 18.55, 0.45, 0.24, yaw_rad=inv_yaw, mat_index=0, uv_lay=uv_lay, uv_scale=0.18)

    # Tháp cổ Art Deco giật 3 bậc đá sẫm – thép phong hóa + kim thu sét cao vút (B5!)
    _add_closed_box(bm, 0.0, 0.0, h_roof + 0.02, h_roof + 1.45, 2.05, 1.85, yaw_rad=inv_yaw, top_scale=(0.76, 0.76), mat_index=3, uv_lay=uv_lay)
    _add_closed_box(bm, 0.0, 0.0, h_roof + 1.47, h_roof + 3.10, 1.32, 1.22, yaw_rad=inv_yaw, top_scale=(0.62, 0.62), mat_index=2, uv_lay=uv_lay)
    _add_closed_tube_segment(bm, Vector((0.0, 0.0, h_roof + 3.12)), Vector((0.0, 0.0, h_tip)), 0.18, sides=8, r1=0.035, mat_index=2, uv_lay=uv_lay)

    ob = _finalize_bm_object(
        ctx.scene,
        "GAB_skyscraper_artdeco",
        bm,
        [ctx.mats["artdeco_stone"], ctx.mats["bunker_concrete"], ctx.mats["rusted_steel"], ctx.mats["concrete_dark"]],
        parent=parent,
        location=(lay.SKYSCRAPER_ARTDECO_XY[0], lay.SKYSCRAPER_ARTDECO_XY[1], lay.Z_ARTDECO_PAD + 0.006),
        rotation_xyz=(0.0, 0.0, CAM_FACE_YAW),
    )
    ctx.parts_norm_qa["skyscraper_artdeco"] = _measure_norm_metrics(ob)


def _add_czech_hedgehog(bm: bmesh.types.BMesh, cx: float, cy: float, z0: float, scale_h: float, yaw_r: float, mat_idx: int, uv_lay) -> None:
    """Chướng ngại vật chống tăng chữ X bằng 3 thanh dầm thép gỉ đan chéo (Czech Hedgehog)."""
    c, s = math.cos(yaw_r), math.sin(yaw_r)
    L = 0.72 * scale_h
    zc = z0 + 0.56 * scale_h
    dirs = [
        Vector((0.82 * c - 0.15 * s, 0.82 * s + 0.15 * c, 0.58)).normalized(),
        Vector((-0.45 * c - 0.72 * s, -0.45 * s + 0.72 * c, 0.58)).normalized(),
        Vector((-0.42 * c + 0.74 * s, -0.42 * s - 0.74 * c, 0.58)).normalized(),
    ]
    pc = Vector((cx, cy, zc))
    for k_d, dv in enumerate(dirs):
        # Lệch vi mô 2 cm giữa 3 thanh để không trùng đỉnh tại tâm
        off = Vector((0.02 * (k_d - 1), -0.02 * (k_d - 1), 0.015 * k_d))
        _add_closed_beam_p0p1(bm, pc + off - dv * L, pc + off + dv * L, 0.11 * scale_h, 0.11 * scale_h, mat_index=mat_idx, uv_lay=uv_lay)


def _build_secondary_urban_ruins_and_rubble(ctx: Ctx, parent: bpy.types.Object) -> None:
    """
    1. `GAB_rebar_frame_left`: Khung nhà bê tông 7 tầng bị oanh tạc bay góc mái, cột gãy lởm chởm, sắt thép uốn cong & 3 mảng sàn sập chồng chéo.
    2. `GAB_ruined_steel_midrise`: Khung nhà thép 5 tầng trúng bom vặn xoắn giằng chéo & sàn sập.
    3. `GAB_tilted_facade_slabs`: Bãi chiến trường phế tích đô thị ngổn ngang (mảng tường mặt dựng 16 ô cửa đổ nghiêng 40°, giàn thép sập chéo, dầm I vương vãi mọi góc, dải phân cách bê tông Jersey, chướng ngại vật chống tăng & xác xe cháy).
    4. `GAB_north_rift_truss_bridge`: Cầu giàn thép công binh Warren bắc ngang Khe Vực Đứt Gãy Bắc nối Khu 9 sang Đảo Cao Ốc.
    5. `8 × GAB_rubble_pile_0..7`: Nạp từ `e8a_rubble_pile_redo.glb` với góc xoay & tỷ lệ tự nhiên không trùng lặp.
    """
    # 1. Khung nhà bê tông 7 tầng bị pháo kích tàn phá góc trái (-29.6, -28.2)
    bm_rf = bmesh.new()
    uv_rf = bm_rf.loops.layers.uv.new("UVMap")
    cx, cy, z0 = lay.REBAR_FRAME_XY[0], lay.REBAR_FRAME_XY[1], lay.Z_REBAR_PAD + 0.006
    cols_xy = [-3.15, -1.60, 0.0, 1.60, 3.15]
    n_floors = 7
    fh = 1.62
    for ix in cols_xy:
        for iy in cols_xy:
            if abs(ix) < 2.2 and abs(iy) < 2.2:
                continue
            # Cột phía Đông-Nam (ix > 0, iy < 0.5) bị trúng bom sập cụt ở tầng 4-5, góc Tây-Bắc còn cao lởm chởm!
            if ix > 1.2 and iy < 0.8:
                col_h = 4.3 * fh + 0.35 * math.sin(ix * 3.0 + iy)
            elif ix > 0.0:
                col_h = 5.6 * fh + 0.45 * math.cos(iy * 2.0)
            else:
                col_h = n_floors * fh + (0.65 if (ix + iy) < -2.0 else -0.35)
            _add_closed_box(bm_rf, cx + ix, cy + iy, z0, z0 + col_h, 0.30, 0.30, mat_index=2, uv_lay=uv_rf)
            # Cốt thép chờ uốn cong tua tủa sau vụ nổ (không thẳng đơ!)
            rb_p0 = Vector((cx + ix + 0.06, cy + iy, z0 + col_h))
            rb_p1 = rb_p0 + Vector((0.28 * math.sin(ix * 2.3 + iy), 0.24 * math.cos(iy * 3.1), 1.15))
            _add_closed_tube_segment(bm_rf, rb_p0, rb_p1, 0.032, sides=5, mat_index=1, uv_lay=uv_rf)
            rb_p2 = Vector((cx + ix - 0.06, cy + iy + 0.05, z0 + col_h))
            rb_p3 = rb_p2 + Vector((-0.22 * math.cos(ix * 1.7), 0.30 * math.sin(ix - iy), 0.88))
            _add_closed_tube_segment(bm_rf, rb_p2, rb_p3, 0.030, sides=5, mat_index=1, uv_lay=uv_rf)

    for fl in range(1, n_floors + 1):
        zf = z0 + fl * fh
        # Các tầng trên cùng bị bom xé toạc nửa bên phải!
        if fl <= 4:
            _add_closed_box(bm_rf, cx, cy - 2.50, zf - 0.20, zf, 6.60, 1.55, mat_index=0, uv_lay=uv_rf)
            _add_closed_box(bm_rf, cx, cy + 2.50, zf - 0.20, zf, 6.60, 1.55, mat_index=0, uv_lay=uv_rf)
            _add_closed_box(bm_rf, cx - 2.50, cy, zf - 0.20, zf, 1.55, 3.40, mat_index=0, uv_lay=uv_rf)
            _add_closed_box(bm_rf, cx + 2.50, cy, zf - 0.20, zf, 1.55, 3.40, mat_index=0, uv_lay=uv_rf)
        elif fl <= 6:
            _add_closed_box(bm_rf, cx - 1.15, cy - 2.50, zf - 0.20, zf, 4.30, 1.45, mat_index=0, uv_lay=uv_rf)
            _add_closed_box(bm_rf, cx - 0.75, cy + 2.50, zf - 0.20, zf, 5.10, 1.45, mat_index=0, uv_lay=uv_rf)
            _add_closed_box(bm_rf, cx - 2.50, cy, zf - 0.20, zf, 1.55, 3.40, mat_index=0, uv_lay=uv_rf)
        else:
            _add_closed_box(bm_rf, cx - 1.75, cy + 2.45, zf - 0.20, zf, 3.10, 1.35, mat_index=0, uv_lay=uv_rf)
            _add_closed_box(bm_rf, cx - 2.50, cy + 0.55, zf - 0.20, zf, 1.45, 2.50, mat_index=0, uv_lay=uv_rf)

    # Mảng tường gạch/bê tông vỡ dở ở tầng 1-3 kèm ô cửa thủng
    _add_closed_box(bm_rf, cx - 3.12, cy - 0.8, z0 + 0.1, z0 + 4.65, 0.22, 3.80, mat_index=0, uv_lay=uv_rf)
    _add_closed_box(bm_rf, cx - 1.20, cy - 3.12, z0 + 0.1, z0 + 3.10, 3.40, 0.22, mat_index=0, uv_lay=uv_rf)

    # 3 mảng sàn bê tông pancake đổ sập nghiêng chồng lên giàn thép gãy bên hông phải!
    for s_idx, (z_hi, x_far, y_sh, w_sl) in enumerate([(6.4, 6.8, -0.7, 2.8), (4.8, 6.1, 1.1, 2.5), (3.1, 5.2, -0.1, 2.2)]):
        _add_closed_beam_p0p1(
            bm_rf,
            Vector((cx + 2.85, cy + y_sh, z0 + z_hi)),
            Vector((cx + x_far, cy + y_sh + 0.45 * (s_idx - 1), z0 + 0.28 + 0.18 * s_idx)),
            w_sl, 0.26, mat_index=0, uv_lay=uv_rf,
        )
    for ky in (-2.0, -0.5, 0.9, 2.1):
        _add_closed_beam_p0p1(
            bm_rf,
            Vector((cx + 3.10, cy + ky, z0 + 6.9)),
            Vector((cx + 7.25, cy + ky + 0.55, z0 + 0.25)),
            0.20, 0.20, mat_index=1, uv_lay=uv_rf,
        )
    _finalize_bm_object(
        ctx.scene, "GAB_rebar_frame_left", bm_rf,
        [ctx.mats["bunker_concrete"], ctx.mats["rusted_steel"], ctx.mats["concrete_dark"]], parent=parent,
    )

    # 2. Khung thép trung tầng trúng bom vặn xoắn (`GAB_ruined_steel_midrise`)
    bm_sm = bmesh.new()
    uv_sm = bm_sm.loops.layers.uv.new("UVMap")
    mx, my, mz0 = lay.STEEL_MIDRISE_XY[0], lay.STEEL_MIDRISE_XY[1], lay.Z_MIDRISE_PAD + 0.006
    for ix in (-2.2, 0.0, 2.2):
        for iy in (-1.9, 0.0, 1.9):
            ch = 10.4 if (ix < 0 and iy >= 0) else (8.4 if ix <= 0 else 6.1)
            _add_closed_box(bm_sm, mx + ix, my + iy, mz0, mz0 + ch, 0.25, 0.25, mat_index=0, uv_lay=uv_sm)
    for fl in range(1, 6):
        zf = mz0 + fl * 1.92
        if fl <= 3:
            _add_closed_beam_p0p1(bm_sm, Vector((mx - 2.3, my - 1.9, zf)), Vector((mx + 2.3, my - 1.9, zf)), 0.20, 0.22, mat_index=0, uv_lay=uv_sm)
            _add_closed_beam_p0p1(bm_sm, Vector((mx + 2.2, my - 2.0, zf)), Vector((mx + 2.2, my + 2.0, zf)), 0.20, 0.22, mat_index=0, uv_lay=uv_sm)
            _add_closed_box(bm_sm, mx - 0.5, my + 0.3, zf - 0.16, zf, 3.2, 2.6, mat_index=1, uv_lay=uv_sm)
        _add_closed_beam_p0p1(bm_sm, Vector((mx - 2.3, my + 1.9, zf)), Vector((mx + (2.3 if fl <= 4 else 0.2), my + 1.9, zf)), 0.20, 0.22, mat_index=0, uv_lay=uv_sm)
        _add_closed_beam_p0p1(bm_sm, Vector((mx - 2.2, my - 2.0, zf)), Vector((mx - 2.2, my + 2.0, zf)), 0.20, 0.22, mat_index=0, uv_lay=uv_sm)
    # Dầm giằng chéo chữ X & sàn sập xệ bên sườn phải
    _add_closed_beam_p0p1(bm_sm, Vector((mx - 2.2, my - 1.9, mz0 + 0.3)), Vector((mx + 2.2, my - 1.9, mz0 + 5.7)), 0.15, 0.15, mat_index=0, uv_lay=uv_sm)
    _add_closed_beam_p0p1(bm_sm, Vector((mx + 0.1, my - 0.5, mz0 + 7.6)), Vector((mx + 3.4, my - 1.4, mz0 + 0.35)), 2.2, 0.22, mat_index=1, uv_lay=uv_sm)
    _finalize_bm_object(ctx.scene, "GAB_ruined_steel_midrise", bm_sm, [ctx.mats["rusted_steel"], ctx.mats["concrete_dark"]], parent=parent)

    # 3. Bãi chiến trường phế tích đô thị ngổn ngang (`GAB_tilted_facade_slabs` — mảng mặt dựng vỡ răng cưa bất quy tắc C3!)
    bm_ts = bmesh.new()
    uv_ts = bm_ts.loops.layers.uv.new("UVMap")
    # (a) Mảng mặt dựng cao ốc sập vỡ tựa trực tiếp từ chân tường podium & đống đổ nát xuống mặt đất phẳng (nằm trọn X <= -26.2 trong thềm phẳng, 0% thò ra mép vực!)
    _add_closed_beam_p0p1(
        bm_ts,
        Vector((-28.8, 7.26, lay.Z_SPIRE_PAD + 3.05)),
        Vector((-26.8, 9.8, lay.terrain_height_at(-26.8, 9.8) + 0.15)),
        2.25, 0.42, mat_index=0, uv_lay=uv_ts,
    )
    _add_closed_beam_p0p1(
        bm_ts,
        Vector((-28.2, 10.2, lay.terrain_height_at(-28.2, 10.2) + 1.75)),
        Vector((-26.4, 12.2, lay.terrain_height_at(-26.4, 12.2) + 0.14)),
        1.85, 0.38, mat_index=0, uv_lay=uv_ts,
    )
    _add_closed_beam_p0p1(
        bm_ts,
        Vector((-30.8, 7.28, lay.Z_SPIRE_PAD + 2.45)),
        Vector((-29.2, 9.2, lay.terrain_height_at(-29.2, 9.2) + 0.14)),
        2.05, 0.34, mat_index=2, uv_lay=uv_ts,
    )

    # (b) Các dầm hộp thép gãy đổ tuân thủ trọng lực 100%: nằm gọn trên thềm phẳng (X <= -26.3), tỳ sát tường podium/đống đổ nát & chạm đất phẳng!
    girder_wrecks = [
        (Vector((-27.8, 7.26, lay.Z_SPIRE_PAD + 3.10)), Vector((-26.4, 9.4, lay.terrain_height_at(-26.4, 9.4) + 0.14)), 0.26, 0.26),
        (Vector((-27.6, 10.2, lay.terrain_height_at(-27.6, 10.2) + 1.55)), Vector((-26.3, 11.9, lay.terrain_height_at(-26.3, 11.9) + 0.13)), 0.25, 0.25),
        (Vector((-29.8, 11.8, lay.terrain_height_at(-29.8, 11.8) + 0.13)), Vector((-26.8, 13.0, lay.terrain_height_at(-26.8, 13.0) + 0.13)), 0.24, 0.24),
        (Vector((-28.82, -3.55, lay.Z_MIDRISE_PAD + 2.45)), Vector((-26.6, -2.5, lay.terrain_height_at(-26.6, -2.5) + 0.13)), 0.25, 0.24),
        (Vector((-28.6, 19.65, lay.Z_ARTDECO_PAD + 2.75)), Vector((-27.2, 22.4, lay.terrain_height_at(-27.2, 22.4) + 0.14)), 0.26, 0.25),
        (Vector((-23.7, -26.6, lay.terrain_height_at(-23.7, -26.6) + 1.32)), Vector((-20.2, -27.6, lay.terrain_height_at(-20.2, -27.6) + 0.13)), 0.25, 0.24),
        (Vector((-21.6, -29.0, lay.terrain_height_at(-21.6, -29.0) + 0.13)), Vector((-18.2, -28.0, lay.terrain_height_at(-18.2, -28.0) + 0.13)), 0.24, 0.22),
    ]
    for gp0, gp1, gw, gh in girder_wrecks:
        _add_closed_beam_p0p1(bm_ts, gp0, gp1, gw, gh, mat_index=1, uv_lay=uv_ts)

    # (c) Các mảnh bê tông vỡ đa giác, dải phân cách Jersey & chướng ngại vật chống tăng chữ X dọc đường đầu Cầu Treo!
    debris_slabs = [
        (-21.2, -29.8, 2.2, 1.3, 0.42, 0.48),
        (-18.8, -26.2, 2.5, 1.5, 0.38, -0.62),
        (-15.8, -32.8, 1.9, 0.65, 0.85, 0.35),   # Dải phân cách bê tông Jersey chắn sườn đường đầu cầu
        (-9.4, -31.6, 1.9, 0.65, 0.85, -0.25),   # Dải phân cách Jersey mố phải đầu Nam cầu treo
        (-24.2, 13.8, 2.4, 1.6, 0.45, 0.85),
        (-31.8, 10.4, 2.6, 1.5, 0.42, -0.40),
        (-32.4, 22.5, 2.8, 1.7, 0.48, 0.52),
    ]
    for dx_s, dy_s, sw_s, sd_s, sh_s, yaw_s in debris_slabs:
        zs0 = lay.terrain_height_at(dx_s, dy_s) + 0.02
        _add_closed_box(bm_ts, dx_s, dy_s, zs0, zs0 + sh_s, sw_s, sd_s, yaw_rad=yaw_s, top_scale=(0.78, 0.86), mat_index=2, uv_lay=uv_ts)

    # Chướng ngại vật chống tăng chữ X (Czech Hedgehogs) & xác ô tô cháy đen ven đường dẫn lên Cầu Treo Đỏ
    for hx_c, hy_c, hyaw in [(-15.2, -28.4, 0.4), (-9.2, -29.2, 1.1), (-23.8, 0.4, 0.7)]:
        hz0 = lay.terrain_height_at(hx_c, hy_c) + 0.02
        _add_czech_hedgehog(bm_ts, hx_c, hy_c, hz0, 1.05, hyaw, 1, uv_ts)
    # Xác xe bán tải / SUV cháy rụi đầu Cầu Treo Đỏ tại (-19.4, -31.8) — thân vát khí động, khung trụ A/B/C rỗng & 4 mâm bánh tròn!
    z_car = lay.terrain_height_at(-19.4, -31.8) + 0.03
    c_yaw = 0.58
    cc_a, cs_a = math.cos(c_yaw), math.sin(c_yaw)
    def _car_pt(lx_c: float, ly_c: float, lz_c: float) -> Vector:
        return Vector((-19.4 + lx_c * cc_a - ly_c * cs_a, -31.8 + lx_c * cs_a + ly_c * cc_a, z_car + lz_c))
    # Gầm + nắp capo vát + thùng sau hở + nóc cabin chống bằng 4 cột trụ A/B mảnh
    _add_closed_box(bm_ts, -19.4, -31.8, z_car + 0.28, z_car + 0.78, 3.55, 1.56, yaw_rad=c_yaw, top_scale=(0.94, 0.92), mat_index=3, uv_lay=uv_ts)
    hp0 = _car_pt(1.05, 0.0, 0.78)
    _add_closed_box(bm_ts, hp0.x, hp0.y, z_car + 0.76, z_car + 1.02, 1.32, 1.44, yaw_rad=c_yaw, top_scale=(0.82, 0.90), top_shift=(-0.10, 0.0), mat_index=1, uv_lay=uv_ts)
    rf0 = _car_pt(-0.08, 0.0, 1.38)
    _add_closed_box(bm_ts, rf0.x, rf0.y, z_car + 1.32, z_car + 1.42, 1.38, 1.28, yaw_rad=c_yaw, mat_index=1, uv_lay=uv_ts)
    for px_p, py_p in [(0.55, -0.62), (0.55, 0.62), (-0.68, -0.62), (-0.68, 0.62)]:
        _add_closed_beam_p0p1(bm_ts, _car_pt(px_p * 1.12, py_p * 1.06, 0.76), _car_pt(px_p, py_p, 1.34), 0.08, 0.08, mat_index=1, uv_lay=uv_ts)
    for wx_c in (-1.12, 1.12):
        for wy_c in (-0.78, 0.78):
            _add_closed_tube_segment(bm_ts, _car_pt(wx_c, wy_c - 0.14, 0.34), _car_pt(wx_c, wy_c + 0.14, 0.34), 0.33, sides=14, mat_index=3, uv_lay=uv_ts)

    _finalize_bm_object(
        ctx.scene, "GAB_tilted_facade_slabs", bm_ts,
        [ctx.mats["artdeco_stone"], ctx.mats["rusted_steel"], ctx.mats["bunker_concrete"], ctx.mats["dark_armor"]], parent=parent,
    )

    # 4. CẦU GIÀN THÉP CÔNG BINH BẮC QUA KHE VỰC ĐỨT GÃY BẮC (`GAB_north_rift_truss_bridge`)
    # Lý giải hoàn hảo kết nối từ Khu 9 sang Đảo Cao Ốc Đổ Nát khi Khe Vực Bắc cắt đứt 100% tới mép Bắc!
    bm_nb = bmesh.new()
    uv_nb = bm_nb.loops.layers.uv.new("UVMap")
    pw = Vector(lay.NORTH_TRUSS_WEST)
    pe = Vector(lay.NORTH_TRUSS_EAST)
    nb_hw = 1.65
    n_nb = 8
    nb_rings = []
    for k in range(n_nb + 1):
        u_k = k / float(n_nb)
        pk = pw.lerp(pe, u_k)
        nb_rings.append([
            (pk.x, pk.y - nb_hw, pk.z - 0.28),
            (pk.x, pk.y + nb_hw, pk.z - 0.28),
            (pk.x, pk.y + nb_hw, pk.z),
            (pk.x, pk.y - nb_hw, pk.z),
        ])
    _add_closed_loft(bm_nb, nb_rings, mat_index=1, uv_lay=uv_nb, uv_scale=0.22)
    # 2 mố bê tông đầu cầu bám vách đá & thành giàn thép mắt cáo Warren cao 0.90 m hai bên
    _add_closed_box(bm_nb, pw.x - 0.45, pw.y, pw.z - 1.35, pw.z + 0.35, 1.25, nb_hw * 2.2, mat_index=2, uv_lay=uv_nb)
    _add_closed_box(bm_nb, pe.x + 0.45, pe.y, pe.z - 1.35, pe.z + 0.35, 1.25, nb_hw * 2.2, mat_index=2, uv_lay=uv_nb)
    for sgn_y in (-1.0, 1.0):
        yy_t = pw.y + sgn_y * (nb_hw - 0.10)
        _add_closed_beam_p0p1(bm_nb, Vector((pw.x, yy_t, pw.z + lay.PARAPET_H)), Vector((pe.x, yy_t, pe.z + lay.PARAPET_H)), 0.14, 0.14, mat_index=0, uv_lay=uv_nb)
        _add_closed_beam_p0p1(bm_nb, Vector((pw.x, yy_t, pw.z - 0.85)), Vector((pe.x, yy_t, pe.z - 0.85)), 0.16, 0.16, mat_index=0, uv_lay=uv_nb)
        for k in range(n_nb):
            u0, u1 = k / float(n_nb), (k + 1) / float(n_nb)
            p_a, p_b = pw.lerp(pe, u0), pw.lerp(pe, u1)
            _add_closed_beam_p0p1(bm_nb, Vector((p_a.x, yy_t, p_a.z - 0.82)), Vector((p_a.x, yy_t, p_a.z + lay.PARAPET_H)), 0.12, 0.12, mat_index=0, uv_lay=uv_nb)
            if k % 2 == 0:
                _add_closed_beam_p0p1(bm_nb, Vector((p_a.x, yy_t, p_a.z - 0.80)), Vector((p_b.x, yy_t, p_b.z + lay.PARAPET_H - 0.05)), 0.10, 0.10, mat_index=0, uv_lay=uv_nb)
            else:
                _add_closed_beam_p0p1(bm_nb, Vector((p_a.x, yy_t, p_a.z + lay.PARAPET_H - 0.05)), Vector((p_b.x, yy_t, p_b.z - 0.80)), 0.10, 0.10, mat_index=0, uv_lay=uv_nb)
    _finalize_bm_object(
        ctx.scene, "GAB_north_rift_truss_bridge", bm_nb,
        [ctx.mats["rusted_steel"], ctx.mats["dark_armor"], ctx.mats["bunker_concrete"]], parent=parent,
    )

    # 4. Nạp mảnh hữu cơ chuẩn hóa sạch `e8a_rubble_pile_redo.glb` và nhân bản 8 vị trí chuẩn
    assert CLEAN_RUBBLE_GLB.is_file(), f"Thiếu file đã chuẩn hóa: {CLEAN_RUBBLE_GLB}"
    before = set(ctx.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(CLEAN_RUBBLE_GLB))
    imp_obs = [o for o in ctx.scene.objects if o not in before]
    src_mesh_ob = next(o for o in imp_obs if o.type == "MESH")
    shared_rubble_mesh = src_mesh_ob.data
    # Hàn ngưỡng 1e-4 khử sai số lượng tử hóa glTF để kín tuyệt đối ngay cả ở ngưỡng kiểm 1e-5!
    bm_rw = bmesh.new()
    bm_rw.from_mesh(shared_rubble_mesh)
    bmesh.ops.remove_doubles(bm_rw, verts=bm_rw.verts[:], dist=1e-5)
    for _ in range(4):
        bad_f = set()
        for e in bm_rw.edges:
            if len(e.link_faces) > 2:
                for fs in sorted(e.link_faces, key=lambda f: f.calc_area())[:-2]:
                    bad_f.add(fs)
        if bad_f:
            bmesh.ops.delete(bm_rw, geom=list(bad_f), context="FACES")
        open_r = [e for e in bm_rw.edges if len(e.link_faces) == 1]
        if not open_r:
            break
        uv_l = bm_rw.loops.layers.uv.active
        vis = set()
        for e0 in open_r:
            if e0 in vis or not e0.is_valid or len(e0.link_faces) != 1:
                continue
            f0 = e0.link_faces[0]
            vs, vn = e0.verts[0], e0.verts[1]
            for lp in f0.loops:
                if lp.edge == e0:
                    vs, vn = lp.link_loop_next.vert, lp.vert
                    break
            ring = [vs]
            vis.add(e0)
            cur = vn
            for _g in range(500):
                if cur == vs:
                    break
                ring.append(cur)
                ne = next((ce for ce in cur.link_edges if ce not in vis and len(ce.link_faces) == 1), None)
                if ne is None:
                    break
                vis.add(ne)
                cur = ne.other_vert(cur)
            if len(ring) >= 3 and cur == vs:
                vc = bm_rw.verts.new(sum((rv.co for rv in ring), Vector((0, 0, 0))) / len(ring))
                uv0 = ring[0].link_loops[0][uv_l].uv.copy() if (uv_l and ring[0].link_loops) else Vector((0.5, 0.5))
                for kr in range(len(ring)):
                    nf = bm_rw.faces.new([ring[kr], ring[(kr + 1) % len(ring)], vc])
                    if uv_l:
                        for lp in nf.loops:
                            lp[uv_l].uv = uv0
    bmesh.ops.recalc_face_normals(bm_rw, faces=bm_rw.faces[:])
    bm_rw.to_mesh(shared_rubble_mesh)
    bm_rw.free()
    shared_rubble_mesh.update()
    # Ghi thông số chuẩn hóa vào QA
    ctx.parts_norm_qa["e8a_rubble_pile_redo"] = _measure_norm_metrics(src_mesh_ob)
    for o in imp_obs:
        bpy.data.objects.remove(o, do_unlink=True)

    for idx, (rx, ry, sxy, sz, yaw_deg_r) in enumerate(lay.RUBBLE_SPECS):
        rz = lay.terrain_height_at(rx, ry) + 0.02
        rob = bpy.data.objects.new(f"GAB_rubble_pile_{idx}", shared_rubble_mesh)
        rob.rotation_mode = "XYZ"
        rob.location = (rx, ry, rz)
        # Xoay & co giãn bất đối xứng tự nhiên để 8 đống đổ nát không bao giờ trông như bản sao lặp lại từ góc TOP!
        rob.rotation_euler = (0.0, 0.0, math.radians(yaw_deg_r))
        rob.scale = (sxy, sxy * (0.82 + 0.04 * (idx % 4)), sz)
        ctx.scene.collection.objects.link(rob)
        kit.parent_keep_local(rob, parent)


def build_suspension_bridge(ctx: Ctx, parent: bpy.types.Object) -> None:
    """
    Cầu Treo Thép Đỏ Gỉ kiểu Golden Gate nối liền mạch bờ trái sang Cổng Trái Pháo Đài:
      - `GAB_bridge_tower_left` (Trụ chữ H chính dưới đáy hẻm vực, cao `32,6 m`, 4 tầng giằng Art Deco + 2 tầng giằng chéo X)
      - `GAB_bridge_tower_right` (Trụ chữ H bắc trên thềm hẻm vực, 3 tầng giằng Art Deco + giằng X)
      - `GAB_bridge_deck_main` (Bản mặt cầu nhựa nứt nẻ + giàn mắt cáo Warren đỏ dưới gầm + lan can thép đỏ 2 bên)
      - `GAB_bridge_main_cables` (2 dây cáp võng catenary parabol chính + 4 dây neo mố đá hai đầu)
      - `GAB_bridge_suspenders` (22 cặp dây cáp treo thẳng đứng nối từ cáp chính xuống dầm biên mặt cầu)
    """
    p_s = Vector(lay.BRIDGE_SOUTH_ABUT)
    p_n = Vector(lay.BRIDGE_NORTH_ABUT)
    span_vec = p_n - p_s
    horiz = Vector((span_vec.x, span_vec.y, 0.0))
    span_len = horiz.length
    fwd_xy = horiz / span_len
    right_xy = Vector((fwd_xy.y, -fwd_xy.x, 0.0))
    bridge_yaw = math.atan2(fwd_xy.y, fwd_xy.x) - math.pi * 0.5  # local +Y dọc theo nhịp cầu!

    deck_half_w = 2.05
    cable_lat = 2.25

    def build_h_pylon(name: str, t_pos: float, z_pad: float, z_top: float, n_upper_struts: int) -> bpy.types.Object:
        pt_d = Vector(lay.bridge_point(t_pos))
        z_deck = pt_d.z
        bm_p = bmesh.new()
        uv_p = bm_p.loops.layers.uv.new("UVMap")

        # Bệ móng đá bê tông đôi dưới chân tháp
        for sgn in (-1.0, 1.0):
            leg_c = Vector((pt_d.x, pt_d.y, 0.0)) + right_xy * (sgn * cable_lat)
            _add_closed_box(bm_p, leg_c.x, leg_c.y, z_pad + 0.005, z_pad + 1.45, 1.65, 2.10, yaw_rad=bridge_yaw, mat_index=1, uv_lay=uv_p)
            # Thân cột thép chữ H thuôn nhẹ kiểu Art Deco Golden Gate
            _add_closed_box(
                bm_p, leg_c.x, leg_c.y, z_pad + 1.46, z_top,
                1.08, 1.38, yaw_rad=bridge_yaw, top_scale=(0.68, 0.68), mat_index=0, uv_lay=uv_p, uv_scale=0.18,
            )
            # Nấc giật cấp gân dọc hai bên chân tháp
            _add_closed_box(
                bm_p, leg_c.x, leg_c.y, z_pad + 1.46, z_deck + 6.5,
                1.32, 0.72, yaw_rad=bridge_yaw, top_scale=(0.82, 0.82), mat_index=0, uv_lay=uv_p, uv_scale=0.20,
            )

        # Dầm đỡ dưới gầm mặt cầu + giằng chéo chữ X dưới gầm
        z_u0 = z_pad + 1.8
        z_u1 = z_deck - 1.25
        if z_u1 - z_u0 > 2.2:
            p_l_mid = Vector((pt_d.x, pt_d.y, 0.5 * (z_u0 + z_u1))) - right_xy * (cable_lat - 0.35)
            p_r_mid = Vector((pt_d.x, pt_d.y, 0.5 * (z_u0 + z_u1))) + right_xy * (cable_lat - 0.35)
            _add_closed_beam_p0p1(bm_p, p_l_mid, p_r_mid, 0.55, 0.65, mat_index=0, uv_lay=uv_p)
            for za, zb in [(z_u0 + 0.4, 0.5 * (z_u0 + z_u1) - 0.2), (0.5 * (z_u0 + z_u1) + 0.2, z_u1 - 0.2)]:
                pl_a = Vector((pt_d.x, pt_d.y, za)) - right_xy * (cable_lat - 0.35)
                pr_a = Vector((pt_d.x, pt_d.y, za)) + right_xy * (cable_lat - 0.35)
                pl_b = Vector((pt_d.x, pt_d.y, zb)) - right_xy * (cable_lat - 0.35)
                pr_b = Vector((pt_d.x, pt_d.y, zb)) + right_xy * (cable_lat - 0.35)
                _add_closed_beam_p0p1(bm_p, pl_a, pr_b, 0.22, 0.22, mat_index=0, uv_lay=uv_p)
                _add_closed_beam_p0p1(bm_p, pr_a, pl_b, 0.22, 0.22, mat_index=0, uv_lay=uv_p)

        # Dầm ngang đỡ bản cầu
        _add_closed_beam_p0p1(
            bm_p,
            Vector((pt_d.x, pt_d.y, z_deck - 0.95)) - right_xy * (cable_lat + 0.2),
            Vector((pt_d.x, pt_d.y, z_deck - 0.95)) + right_xy * (cable_lat + 0.2),
            0.75, 0.70, mat_index=0, uv_lay=uv_p,
        )

        # Các dầm ngang cổng chữ H phía trên mặt cầu (cao thông thủy >= 4.2 m cho xe đi qua!)
        for ks in range(n_upper_struts):
            u_s = (ks + 1) / float(n_upper_struts)
            zs = (z_deck + 4.4) + (z_top - 0.9 - (z_deck + 4.4)) * u_s
            pl_s = Vector((pt_d.x, pt_d.y, zs)) - right_xy * (cable_lat - 0.28)
            pr_s = Vector((pt_d.x, pt_d.y, zs)) + right_xy * (cable_lat - 0.28)
            _add_closed_beam_p0p1(bm_p, pl_s, pr_s, 0.58, 1.05, mat_index=0, uv_lay=uv_p)

        return _finalize_bm_object(ctx.scene, name, bm_p, [ctx.mats["bridge_red"], ctx.mats["bunker_concrete"]], parent=parent)

    build_h_pylon("GAB_bridge_tower_left", lay.BRIDGE_T1, lay.Z_BRIDGE_PYLON1_PAD, lay.Z_BRIDGE_PYLON1_TOP, n_upper_struts=4)
    build_h_pylon("GAB_bridge_tower_right", lay.BRIDGE_T2, lay.Z_BRIDGE_PYLON2_PAD, lay.Z_BRIDGE_PYLON2_TOP, n_upper_struts=3)

    # Mặt cầu liền mạch + giàn mắt cáo dưới gầm + 2 mố đá đầu cầu (`GAB_bridge_deck_main`)
    bm_d = bmesh.new()
    uv_d = bm_d.loops.layers.uv.new("UVMap")
    n_seg = 28
    deck_rings = []
    for k in range(n_seg + 1):
        tk = k / float(n_seg)
        pt = Vector(lay.bridge_point(tk))
        p_bl = pt - right_xy * deck_half_w + Vector((0, 0, -0.32))
        p_br = pt + right_xy * deck_half_w + Vector((0, 0, -0.32))
        p_tr = pt + right_xy * deck_half_w + Vector((0, 0, 0.0))
        p_tl = pt - right_xy * deck_half_w + Vector((0, 0, 0.0))
        deck_rings.append([(p_bl.x, p_bl.y, p_bl.z), (p_br.x, p_br.y, p_br.z), (p_tr.x, p_tr.y, p_tr.z), (p_tl.x, p_tl.y, p_tl.z)])
    _add_closed_loft(bm_d, deck_rings, mat_index=1, uv_lay=uv_d, uv_scale=0.18)

    # Giàn thép Warren đỏ dưới gầm & lan can bảo vệ hai bên (cao 0.90 m chuẩn an toàn)
    for sgn in (-1.0, 1.0):
        off_lat = right_xy * (sgn * (deck_half_w - 0.08))
        # Dầm hạ biên dưới gầm & tay vịn lan can trên
        for k in range(n_seg):
            t0, t1 = k / float(n_seg), (k + 1) / float(n_seg)
            pa = Vector(lay.bridge_point(t0)) + off_lat
            pb = Vector(lay.bridge_point(t1)) + off_lat
            # Thanh biên dưới gầm (z - 1.15)
            _add_closed_beam_p0p1(bm_d, pa + Vector((0, 0, -1.10)), pb + Vector((0, 0, -1.10)), 0.16, 0.16, mat_index=0, uv_lay=uv_d)
            # Thanh chéo Warren dưới gầm
            if k % 2 == 0:
                _add_closed_beam_p0p1(bm_d, pa + Vector((0, 0, -0.34)), pb + Vector((0, 0, -1.08)), 0.11, 0.11, mat_index=0, uv_lay=uv_d)
            else:
                _add_closed_beam_p0p1(bm_d, pa + Vector((0, 0, -1.08)), pb + Vector((0, 0, -0.34)), 0.11, 0.11, mat_index=0, uv_lay=uv_d)
            # Tay vịn lan can cao 0.90 m (tránh đụng 2 thân trụ H tại t1, t2!)
            if abs(0.5 * (t0 + t1) - lay.BRIDGE_T1) > 0.035 and abs(0.5 * (t0 + t1) - lay.BRIDGE_T2) > 0.035:
                _add_closed_beam_p0p1(bm_d, pa + Vector((0, 0, lay.PARAPET_H)), pb + Vector((0, 0, lay.PARAPET_H)), 0.10, 0.10, mat_index=0, uv_lay=uv_d)

    # 2 mố bê tông neo cáp ở đầu Nam và đầu Bắc
    for t_ab, z_ab_bot in [(0.0, lay.BRIDGE_SOUTH_ABUT[2] - 0.12), (1.0, lay.Z_FORTRESS_COURTYARD - 0.35)]:
        p_ab = Vector(lay.bridge_point(t_ab))
        for sgn in (-1.0, 1.0):
            ca = p_ab + right_xy * (sgn * cable_lat)
            _add_closed_box(bm_d, ca.x, ca.y, z_ab_bot, p_ab.z + 1.15, 1.15, 1.65, yaw_rad=bridge_yaw, mat_index=2, uv_lay=uv_d)

    _finalize_bm_object(
        ctx.scene, "GAB_bridge_deck_main", bm_d,
        [ctx.mats["bridge_red"], ctx.mats["asphalt_road"], ctx.mats["bunker_concrete"]], parent=parent,
    )

    # Dây cáp võng catenary parabol chính (`GAB_bridge_main_cables`) & hàng dây treo thẳng đứng (`GAB_bridge_suspenders`)
    def cable_z_at(t: float) -> float:
        z_d = lay.bridge_point(t)[2]
        if t <= lay.BRIDGE_T1:
            u = t / lay.BRIDGE_T1
            z_lin = (lay.BRIDGE_SOUTH_ABUT[2] + 1.05) * (1.0 - u) + (lay.Z_BRIDGE_PYLON1_TOP + 0.15) * u
            sag = -1.65 * 4.0 * u * (1.0 - u)
            return max(z_d + 0.85, z_lin + sag)
        elif t <= lay.BRIDGE_T2:
            u = (t - lay.BRIDGE_T1) / (lay.BRIDGE_T2 - lay.BRIDGE_T1)
            z_lin = (lay.Z_BRIDGE_PYLON1_TOP + 0.15) * (1.0 - u) + (lay.Z_BRIDGE_PYLON2_TOP + 0.15) * u
            sag = -6.80 * 4.0 * u * (1.0 - u)
            return max(z_d + 1.15, z_lin + sag)
        else:
            u = (t - lay.BRIDGE_T2) / (1.0 - lay.BRIDGE_T2)
            z_lin = (lay.Z_BRIDGE_PYLON2_TOP + 0.15) * (1.0 - u) + (lay.BRIDGE_NORTH_ABUT[2] + 1.05) * u
            sag = -1.10 * 4.0 * u * (1.0 - u)
            return max(z_d + 0.85, z_lin + sag)

    bm_cab = bmesh.new()
    uv_cab = bm_cab.loops.layers.uv.new("UVMap")
    n_cab = 36
    for sgn in (-1.0, 1.0):
        lat_v = right_xy * (sgn * cable_lat)
        pts_c = []
        for k in range(n_cab + 1):
            tk = k / float(n_cab)
            pd = Vector(lay.bridge_point(tk))
            pts_c.append(Vector((pd.x, pd.y, cable_z_at(tk))) + lat_v)
        for k in range(n_cab):
            _add_closed_tube_segment(bm_cab, pts_c[k], pts_c[k + 1], 0.16, sides=8, mat_index=0, uv_lay=uv_cab)
    _finalize_bm_object(ctx.scene, "GAB_bridge_main_cables", bm_cab, [ctx.mats["bridge_red"]], parent=parent)

    bm_sus = bmesh.new()
    uv_sus = bm_sus.loops.layers.uv.new("UVMap")
    sus_pairs = 0
    for k in range(1, 25):
        tk = k / 25.0
        if abs(tk - lay.BRIDGE_T1) < 0.032 or abs(tk - lay.BRIDGE_T2) < 0.032:
            continue
        pd = Vector(lay.bridge_point(tk))
        zc = cable_z_at(tk)
        if zc - pd.z < 0.9:
            continue
        sus_pairs += 1
        for sgn in (-1.0, 1.0):
            lat_v = right_xy * (sgn * cable_lat)
            _add_closed_tube_segment(
                bm_sus,
                Vector((pd.x, pd.y, pd.z - 0.10)) + lat_v,
                Vector((pd.x, pd.y, zc - 0.08)) + lat_v,
                0.048, sides=6, mat_index=0, uv_lay=uv_sus,
            )
    _finalize_bm_object(ctx.scene, "GAB_bridge_suspenders", bm_sus, [ctx.mats["cable_steel"]], parent=parent)
    ctx.traffic_qa["bridge_pylons"] = 2
    ctx.traffic_qa["bridge_suspender_pairs"] = sus_pairs


# ==============================================================================
# 5. TUYẾN CẦU CẠN ĐƯỜNG SẮT 5 TRỤ H, TÀU BỌC THÉP 3 TOA, 2 CỔNG HẦM & TRẠM GÁC
# ==============================================================================

def build_viaduct_train_tunnels_and_yard(ctx: Ctx, parent_viaduct: bpy.types.Object, parent_bunker: bpy.types.Object) -> None:
    """
    1. `GAB_railway_viaduct_deck` (`2-manifold`) + `5 × GAB_rail_pier_0..4` (khung chữ H bê tông – giằng thép)
    2. `GAB_diesel_train` (`2-manifold`, 1 đầu máy bọc thép mũi vát + 2 toa hàng bọc thép gân sườn, thẳng tắp trên 2 ray)
    3. `GAB_upper_rail_portal_hazard_lintel` + `GAB_tunnel_sign_blank` + lòng hầm trên
    4. `GAB_lower_road_portal_hazard_lintel` + lòng hầm đường bộ tầng dưới
    5. `GAB_blast_wall` (tường chắn bê tông ngang có cổng đường bộ) + `4 × GAB_shack_0..3` + `3 × GAB_vehicle_0..2` + `12 × GAB_crate_cluster`
    """
    rx = lay.RAIL_X
    y0, y1 = lay.RAIL_Y_START, lay.RAIL_Y_PORTAL - 0.64
    zd = lay.Z_RAIL_DECK

    # 1. Dầm hộp bê tông cầu cạn + thành chắn hai bên + 2 thanh ray thép (`GAB_railway_viaduct_deck` — 100% 2-manifold)
    bm_v = bmesh.new()
    uv_v = bm_v.loops.layers.uv.new("UVMap")
    ymid = 0.5 * (y0 + y1)
    ylen = y1 - y0
    # Dầm hộp dưới + mặt sàn tà-vẹt + 2 thành gờ bê tông + 2 thanh ray thép (tách cao độ vi mô 3 mm để 0 cạnh trùng T-junction!)
    _add_closed_box(bm_v, rx, ymid, zd - 1.15, zd - 0.26, 2.50, ylen, mat_index=0, uv_lay=uv_v, uv_scale=0.14)
    _add_closed_box(bm_v, rx, ymid, zd - 0.255, zd, 3.45, ylen, mat_index=0, uv_lay=uv_v, uv_scale=0.14)
    for sgn in (-1.0, 1.0):
        _add_closed_box(bm_v, rx + sgn * 1.56, ymid, zd + 0.004, zd + 0.46, 0.30, ylen, mat_index=0, uv_lay=uv_v, uv_scale=0.18)
        _add_closed_box(bm_v, rx + sgn * 0.68, ymid + 0.55, zd + 0.004, zd + 0.20, 0.14, ylen + 1.10, mat_index=1, uv_lay=uv_v, uv_scale=0.25)
    # Các thanh sắt cốt thép chờ nhô ra ở đầu cụt tiền cảnh y0!
    for dx_r in (-1.1, -0.4, 0.4, 1.1):
        _add_closed_box(bm_v, rx + dx_r, y0 - 0.48, zd - 0.18, zd - 0.10, 0.07, 0.92, mat_index=1, uv_lay=uv_v)

    _finalize_bm_object(
        ctx.scene, "GAB_railway_viaduct_deck", bm_v,
        [ctx.mats["bunker_concrete"], ctx.mats["armored_train"]], parent=parent_viaduct,
    )

    # 2. Năm trụ chữ H bê tông cốt thép (`GAB_rail_pier_0..4` — lấy max cao độ góc đế + 1.5 cm để 0% chạm đất!)
    for idx, py in enumerate(lay.RAIL_PIER_YS):
        bm_p = bmesh.new()
        uv_p = bm_p.loops.layers.uv.new("UVMap")
        zp0 = max(lay.terrain_height_at(rx + dx_p, py + dy_p) for dx_p in (-1.65, 0.0, 1.65) for dy_p in (-0.98, 0.0, 0.98)) + 0.015
        zp1 = zd - 1.16  # Cách đáy dầm 1 cm để BVHTree.overlap == 0 tuyệt đối!
        # Bệ móng bê tông rộng
        _add_closed_box(bm_p, rx, py, zp0, zp0 + 0.55, 3.20, 1.90, mat_index=0, uv_lay=uv_p)
        for sgn in (-1.0, 1.0):
            _add_closed_box(bm_p, rx + sgn * 1.02, py, zp0 + 0.56, zp1 - 0.42, 0.58, 0.78, mat_index=0, uv_lay=uv_p)
        # Xà mũ trụ đỡ dầm & giằng ngang giữa chữ H
        _add_closed_box(bm_p, rx, py, zp1 - 0.41, zp1, 2.95, 1.15, mat_index=0, uv_lay=uv_p)
        z_mid = 0.5 * (zp0 + 0.6 + zp1 - 0.4)
        _add_closed_box(bm_p, rx, py, z_mid - 0.22, z_mid + 0.22, 1.42, 0.52, mat_index=0, uv_lay=uv_p)
        # Giằng chéo thép giữa hai chân chữ H
        _add_closed_beam_p0p1(bm_p, Vector((rx - 0.70, py, zp0 + 0.7)), Vector((rx + 0.70, py, z_mid - 0.25)), 0.12, 0.12, mat_index=1, uv_lay=uv_p)
        _add_closed_beam_p0p1(bm_p, Vector((rx + 0.70, py, zp0 + 0.7)), Vector((rx - 0.70, py, z_mid - 0.25)), 0.12, 0.12, mat_index=1, uv_lay=uv_p)
        _finalize_bm_object(ctx.scene, f"GAB_rail_pier_{idx}", bm_p, [ctx.mats["bunker_concrete"], ctx.mats["rusted_steel"]], parent=parent_viaduct)

    # 3. ĐOÀN TÀU BỌC THÉP 3 TOA SẮC CẠNH (`GAB_diesel_train` — Code Blender PBR `2-manifold`)
    # Xây trong hệ tọa độ cục bộ: trục dài dọc +X cục bộ, hông phải hướng -Y cục bộ;
    # đặt xoay Z = +90° (`RAIL_YAW`) tại (rx, -0.40, zd + 0.21) để bánh tàu đỗ khít trên ray (0 overlap!),
    # đầu máy mũi vát ở phía tiền cảnh (-Y thế giới) và toa 3 tiến vào miệng hầm trên (+Y thế giới)!
    bm_t = bmesh.new()
    uv_t = bm_t.loops.layers.uv.new("UVMap")

    # 3 toa tại x_local = [-7.35, 0.0, +7.35], mỗi toa dài ~6.70 m, rộng 2.36 m
    car_xs = [-7.35, 0.0, 7.35]
    for c_idx, cx_l in enumerate(car_xs):
        # Khung gầm bogies + 4 cặp bánh thép trên ray (y_local = ±0.68, đáy bánh tại z_local = 0.0)
        for bx_off in (-2.05, 2.05):
            bx = cx_l + bx_off
            _add_closed_box(bm_t, bx, 0.0, 0.22, 0.56, 1.75, 1.82, mat_index=1, uv_lay=uv_t, uv_scale=0.30)
            for ax_off in (-0.52, 0.52):
                for sgn_y in (-1.0, 1.0):
                    # Bánh xe lăng trụ 10 cạnh trục Y cục bộ
                    w_p0 = Vector((bx + ax_off, sgn_y * 0.60, 0.36))
                    w_p1 = Vector((bx + ax_off, sgn_y * 0.78, 0.36))
                    _add_closed_tube_segment(bm_t, w_p0, w_p1, 0.35, sides=10, mat_index=1, uv_lay=uv_t)

        # Sàn khung gầm toa
        _add_closed_box(bm_t, cx_l, 0.0, 0.58, 0.88, 6.65, 2.34, mat_index=1, uv_lay=uv_t, uv_scale=0.22)

        if c_idx == 0:
            # Đầu máy bọc thép chiến trận hậu tận thế: lưỡi ủi mìn mũi vát, tấm giáp tán đinh, ống xả kép & ụ súng nóc!
            _add_closed_box(
                bm_t, cx_l - 2.35, 0.0, 0.89, 2.22, 1.98, 2.28,
                top_scale=(0.62, 0.86), top_shift=(0.32, 0.0), mat_index=0, uv_lay=uv_t, uv_scale=0.20,
            )
            _add_closed_box(bm_t, cx_l - 3.08, 0.0, 1.48, 1.84, 0.34, 0.92, mat_index=3, uv_lay=uv_t)
            _add_closed_box(
                bm_t, cx_l + 0.55, 0.0, 0.89, 2.88, 4.78, 2.34,
                top_scale=(0.94, 0.84), mat_index=0, uv_lay=uv_t, uv_scale=0.18,
            )
            _add_closed_box(bm_t, cx_l - 1.15, 0.0, 2.15, 2.74, 1.50, 2.16, mat_index=2, uv_lay=uv_t, uv_scale=0.25)
            # Cửa chớp tản nhiệt + tấm yếm giáp che bánh dọc 2 hông
            for sgn_y in (-1.0, 1.0):
                _add_closed_box(bm_t, cx_l + 0.35, sgn_y * 1.18, 0.52, 0.92, 5.65, 0.07, mat_index=1, uv_lay=uv_t)
                for lx_i in (-0.1, 0.9, 1.9):
                    _add_closed_box(bm_t, cx_l + lx_i, sgn_y * 1.18, 1.25, 2.38, 0.70, 0.10, mat_index=3, uv_lay=uv_t)
            # Lưỡi cày phá chướng ngại vật (cowcatcher) hầm hố mũi đầu máy (đáy z=0.30 để tâm bánh xe chuẩn 0.0!)
            _add_closed_box(
                bm_t, cx_l - 3.45, 0.0, 0.30, 0.90, 0.68, 2.32,
                top_scale=(0.48, 0.90), top_shift=(0.20, 0.0), mat_index=1, uv_lay=uv_t,
            )
            for rx_f in (-0.2, 0.95, 2.05):
                _add_closed_box(bm_t, cx_l + rx_f, 0.0, 2.89, 3.18, 0.86, 1.54, mat_index=3, uv_lay=uv_t)
            for sgn_ex in (-0.38, 0.38):
                _add_closed_tube_segment(bm_t, Vector((cx_l - 0.55, sgn_ex, 2.75)), Vector((cx_l - 0.45, sgn_ex, 3.32)), 0.09, sides=8, mat_index=1, uv_lay=uv_t)
        else:
            # 2 Toa pháo đài bọc thép có sống gân dày, yếm che bánh & ụ tháp súng máy phòng thủ trên nóc!
            _add_closed_box(
                bm_t, cx_l, 0.0, 0.89, 2.76, 6.55, 2.34,
                top_scale=(0.98, 0.88), mat_index=0, uv_lay=uv_t, uv_scale=0.18,
            )
            for sgn_y in (-1.0, 1.0):
                _add_closed_box(bm_t, cx_l, sgn_y * 1.18, 0.52, 0.90, 5.95, 0.07, mat_index=1, uv_lay=uv_t)
            for rib_x in np.linspace(-2.75, 2.75, 7):
                for sgn_y in (-1.0, 1.0):
                    _add_closed_box(bm_t, cx_l + float(rib_x), sgn_y * 1.20, 0.92, 2.64, 0.16, 0.10, mat_index=3, uv_lay=uv_t)
            for sgn_y in (-1.0, 1.0):
                _add_closed_box(bm_t, cx_l, sgn_y * 1.19, 1.05, 2.48, 1.55, 0.12, mat_index=1, uv_lay=uv_t)
            _add_closed_box(bm_t, cx_l, 0.0, 2.77, 3.00, 5.80, 1.48, mat_index=3, uv_lay=uv_t)
            # Ụ súng bọc thép xoay trên nóc toa 2
            if c_idx == 1:
                _add_closed_tube_segment(bm_t, Vector((cx_l - 1.2, 0.0, 3.01)), Vector((cx_l - 1.2, 0.0, 3.38)), 0.58, sides=10, r1=0.46, mat_index=1, uv_lay=uv_t)
                _add_closed_tube_segment(bm_t, Vector((cx_l - 1.35, -0.14, 3.24)), Vector((cx_l - 2.35, -0.22, 3.34)), 0.045, sides=6, mat_index=3, uv_lay=uv_t)
                _add_closed_tube_segment(bm_t, Vector((cx_l - 1.35, 0.14, 3.24)), Vector((cx_l - 2.35, 0.06, 3.34)), 0.045, sides=6, mat_index=3, uv_lay=uv_t)

    # 2 khớp nối mềm (couplers) nối liền 3 toa
    for c_mid in (-3.68, 3.68):
        _add_closed_box(bm_t, c_mid, 0.0, 0.95, 2.25, 0.72, 1.42, mat_index=2, uv_lay=uv_t)

    train_ob = _finalize_bm_object(
        ctx.scene, "GAB_diesel_train", bm_t,
        [ctx.mats["armored_train"], ctx.mats["dark_armor"], ctx.mats["concrete_dark"], ctx.mats["armor_rib"]],
        parent=parent_viaduct,
        location=(rx, -0.35, zd + 0.21),
        rotation_xyz=(0.0, 0.0, math.pi * 0.5),
    )
    ctx.parts_norm_qa["diesel_train"] = _measure_norm_metrics(train_ob, is_horizontal_x=True)
    ctx.train_qa["car_count"] = 3

    # 4. CỔNG HẦM ĐƯỜNG SẮT TẦNG TRÊN + CỔNG HẦM ĐƯỜNG BỘ TẦNG DƯỚI (viền sọc vàng – đen + biển trống)
    def build_hazard_portal(
        lintel_name: str,
        void_name: str,
        px: float,
        py: float,
        z_floor: float,
        op_w: float,
        op_h: float,
        wall_t: float = 1.15,
    ) -> None:
        # Khung vát chữ U ngược sơn sọc chéo vàng – đen cảnh báo
        bm_h = bmesh.new()
        uv_h = bm_h.loops.layers.uv.new("UVMap")
        hw = op_w * 0.5
        for sgn in (-1.0, 1.0):
            _add_closed_box(bm_h, px + sgn * (hw + 0.48), py, z_floor + 0.02, z_floor + op_h + 0.85, 0.92, wall_t, mat_index=0, uv_lay=uv_h, uv_scale=0.22)
        _add_closed_box(bm_h, px, py, z_floor + op_h + 0.02, z_floor + op_h + 0.92, op_w + 1.88, wall_t + 0.04, mat_index=0, uv_lay=uv_h, uv_scale=0.22)
        _finalize_bm_object(ctx.scene, lintel_name, bm_h, [ctx.mats["hazard_stripe"]], parent=parent_bunker)

        # Vòm vỏ bê tông ngoài ôm khung vàng đen + hộp tối sâu bên trong lòng hầm (`tunnel_void`)
        bm_v0 = bmesh.new()
        uv_v0 = bm_v0.loops.layers.uv.new("UVMap")
        z_foot_p = min(z_floor, lay.terrain_height_at(px, py) + 0.02)
        for sgn in (-1.0, 1.0):
            _add_closed_box(bm_v0, px + sgn * (hw + 1.32), py + 0.25, z_foot_p, z_floor + op_h + 1.95, 0.74, wall_t + 0.85, mat_index=0, uv_lay=uv_v0)
        _add_closed_box(bm_v0, px, py + 0.25, z_floor + op_h + 0.94, z_floor + op_h + 2.15, op_w + 3.40, wall_t + 0.88, mat_index=0, uv_lay=uv_v0)
        # Hộp đen mờ phía sau miệng hầm (đặt lùi vào +Y để không va chạm đầu tàu!)
        _add_closed_box(bm_v0, px, py + 2.85, z_floor + 0.05, z_floor + op_h - 0.02, op_w - 0.06, 3.80, mat_index=1, uv_lay=uv_v0)
        _finalize_bm_object(ctx.scene, void_name, bm_v0, [ctx.mats["bunker_concrete"], ctx.mats["tunnel_void"]], parent=parent_bunker)

    # Cổng hầm đường sắt tầng trên (cao thông thủy 4.55 m đón đoàn tàu bọc thép cao 3.2 m!)
    build_hazard_portal("GAB_upper_rail_portal_hazard_lintel", "GAB_upper_rail_portal_frame", rx, lay.RAIL_Y_PORTAL, zd + 0.01, op_w=4.10, op_h=4.55)

    # Bảng kim loại công nghiệp ĐỂ TRỐNG HOÀN TOÀN (`GAB_tunnel_sign_blank` — áp sát mặt trán bê tông hầm trên, 0 lơ lửng, 0 node con!)
    bm_sg = bmesh.new()
    uv_sg = bm_sg.loops.layers.uv.new("UVMap")
    _add_closed_box(bm_sg, rx, lay.RAIL_Y_PORTAL - 0.86, zd + 5.56, zd + 6.42, 4.80, 0.22, mat_index=0, uv_lay=uv_sg, uv_scale=0.30)
    _finalize_bm_object(ctx.scene, "GAB_tunnel_sign_blank", bm_sg, [ctx.mats["dark_armor"]], parent=parent_bunker)

    # Cổng hầm đường bộ tầng dưới (`GAB_lower_road_portal_hazard_lintel`)
    build_hazard_portal(
        "GAB_lower_road_portal_hazard_lintel", "GAB_lower_road_portal_frame",
        lay.LOWER_ROAD_X, lay.LOWER_PORTAL_Y, lay.Z_LOWER_PORTAL + 0.02, op_w=4.40, op_h=3.65,
    )

    # 5. PHÒNG TUYẾN TƯỜNG CHẮN CHỐNG TĂNG BÊ TÔNG CỐT THÉP & CHƯỚNG NGẠI VẬT CHIẾN TRƯỜNG (`GAB_blast_wall`)
    # Chạy chéo ngang thung lũng từ sát Cầu Cạn (X = 17.3) tới vách đá Đông (X = 32.8) khớp 1:1 `zoom_fortress_warzone.png`!
    bm_bw = bmesh.new()
    uv_bw = bm_bw.loops.layers.uv.new("UVMap")
    wy_b = -6.50
    wall_segs = [
        (17.42, 19.18, 2.95),   # Cánh trái sát trụ cổng gác Tây
        (23.62, 24.20, 2.95),   # Nhịp nối trụ cổng Đông sang sườn trái Lô cốt 0
        (27.70, 30.35, 2.85),   # Cánh phải nhịp 1 (nối từ sườn phải Lô cốt 0)
        (30.55, 32.85, 2.60),   # Cánh phải nhịp 2 tựa vào vách đá Đông
    ]
    for seg_x0, seg_x1, wh in wall_segs:
        scx = 0.5 * (seg_x0 + seg_x1)
        sw = seg_x1 - seg_x0
        zb = lay.terrain_height_at(scx, wy_b) + 0.02
        if sw >= 1.55:
            _add_closed_box(bm_bw, scx, wy_b, zb, zb + 1.48, sw, 0.78, top_scale=(0.99, 0.88), mat_index=0, uv_lay=uv_bw)
            slit_w = sw * 0.54
            pillar_w = 0.5 * (sw - slit_w)
            for sgn_p in (-1.0, 1.0):
                px_s = scx + sgn_p * (0.5 * slit_w + 0.5 * pillar_w)
                _add_closed_box(bm_bw, px_s, wy_b, zb + 1.48, zb + 1.78, pillar_w, 0.70, mat_index=2, uv_lay=uv_bw)
            _add_closed_box(bm_bw, scx, wy_b, zb + 1.78, zb + wh, sw, 0.68, top_scale=(0.98, 0.76), mat_index=0, uv_lay=uv_bw)
            _add_closed_box(bm_bw, scx, wy_b + 0.68, zb, zb + 0.52, sw * 0.86, 0.58, mat_index=2, uv_lay=uv_bw)
        else:
            _add_closed_box(bm_bw, scx, wy_b, zb, zb + wh, sw, 0.78, top_scale=(0.98, 0.65), mat_index=0, uv_lay=uv_bw)
        if sw >= 1.40:
            for dx_bt in (-sw * 0.32, sw * 0.32):
                _add_closed_box(bm_bw, scx + dx_bt, wy_b - 0.52, zb, zb + wh * 0.88, 0.44, 0.58, top_scale=(0.65, 0.40), top_shift=(0.0, 0.18), mat_index=0, uv_lay=uv_bw)
        for k_rb in (-0.22, 0.18):
            if abs(k_rb) < sw * 0.42:
                p_r0 = Vector((scx + k_rb, wy_b, zb + wh))
                p_r1 = p_r0 + Vector((0.12 * math.sin(scx + k_rb * 5), -0.08, 0.46))
                _add_closed_tube_segment(bm_bw, p_r0, p_r1, 0.026, sides=5, mat_index=1, uv_lay=uv_bw)

    for gx_p in (19.25, 23.55):
        z_gp = lay.terrain_height_at(gx_p, wy_b) + 0.02
        _add_closed_box(bm_bw, gx_p, wy_b, z_gp, z_gp + 3.55, 0.95, 1.15, top_scale=(0.86, 0.86), mat_index=2, uv_lay=uv_bw)

    for hx_t, hy_t, hyaw_t in [
        (18.0, -9.2, 0.35), (28.6, -9.4, 0.95), (31.0, -9.0, 0.22),
        (18.4, -22.5, 0.65), (18.5, -28.2, 0.40),
    ]:
        hz_t = lay.terrain_height_at(hx_t, hy_t) + 0.02
        _add_czech_hedgehog(bm_bw, hx_t, hy_t, hz_t, 1.05, hyaw_t, 1, uv_bw)

    for jx, jy, jyaw in [(18.6, -15.2, 1.48), (24.4, -14.2, -1.35), (18.6, -31.2, 1.52), (24.5, 2.2, 1.25)]:
        jz0 = lay.terrain_height_at(jx, jy) + 0.02
        _add_closed_box(bm_bw, jx, jy, jz0, jz0 + 0.88, 2.10, 0.62, yaw_rad=jyaw, top_scale=(0.96, 0.52), mat_index=0, uv_lay=uv_bw)

    _finalize_bm_object(
        ctx.scene, "GAB_blast_wall", bm_bw,
        [ctx.mats["bunker_concrete"], ctx.mats["rusted_steel"], ctx.mats["concrete_dark"]], parent=parent_viaduct,
    )

    # ĐÀI THÁP PHÁO BÊ TÔNG CỐT THÉP CAO ĐIỂM SAU TƯỜNG CHẮN (`GAB_flak_watchtower` — nâng ZU-23-2 cao vượt tường chắn +2,8 m!)
    bm_ft = bmesh.new()
    uv_ft = bm_ft.loops.layers.uv.new("UVMap")
    ftx, fty = lay.FLAK_TOWER_XY
    zb_ft = lay.terrain_height_at(ftx, fty) + 0.015
    zd_ft = lay.Z_FLAK_TOWER_DECK
    _add_closed_box(bm_ft, ftx, fty, zb_ft, zd_ft - 0.36, 3.25, 3.25, top_scale=(0.86, 0.86), mat_index=0, uv_lay=uv_ft, uv_scale=0.18)
    for sx_f in (-1.0, 1.0):
        for sy_f in (-1.0, 1.0):
            _add_closed_box(
                bm_ft, ftx + sx_f * 1.42, fty + sy_f * 1.42, zb_ft, zd_ft - 0.38, 0.58, 0.58,
                top_scale=(0.55, 0.55), top_shift=(-sx_f * 0.12, -sy_f * 0.12), mat_index=1, uv_lay=uv_ft,
            )
    _add_closed_box(bm_ft, ftx, fty, zd_ft - 0.35, zd_ft, 3.56, 3.56, top_scale=(1.02, 1.02), mat_index=1, uv_lay=uv_ft, uv_scale=0.20)
    _add_closed_box(bm_ft, ftx, fty - 1.52, zb_ft + 1.85, zb_ft + 2.25, 1.45, 0.16, mat_index=2, uv_lay=uv_ft)
    for sx_ld in (-0.26, 0.26):
        _add_closed_tube_segment(bm_ft, Vector((ftx + sx_ld, fty + 1.72, zb_ft + 0.05)), Vector((ftx + sx_ld, fty + 1.78, zd_ft + 0.45)), 0.04, sides=6, mat_index=2, uv_lay=uv_ft)
    for k_rg in range(9):
        zr_l = zb_ft + 0.38 + k_rg * 0.42
        _add_closed_tube_segment(bm_ft, Vector((ftx - 0.26, fty + 1.75, zr_l)), Vector((ftx + 0.26, fty + 1.75, zr_l)), 0.028, sides=5, mat_index=3, uv_lay=uv_ft)
    _finalize_bm_object(
        ctx.scene, "GAB_flak_watchtower", bm_ft,
        [ctx.mats["bunker_concrete"], ctx.mats["concrete_dark"], ctx.mats["dark_armor"], ctx.mats["rusted_steel"]],
        parent=parent_viaduct,
    )

    # 6. Bốn lô cốt / trạm gác bê tông thời chiến (`GAB_shack_0..3` — có bao cát công sự mái, vết đạn & lỗ bắn!)
    for idx, (sx, sy, sz, sw, sd, sh, syaw, stories) in enumerate(lay.SHACK_SPECS):
        bm_sh = bmesh.new()
        uv_sh = bm_sh.loops.layers.uv.new("UVMap")
        zb = sz + 0.01
        yr = math.radians(syaw)
        ca_s, sa_s = math.cos(yr), math.sin(yr)
        _add_closed_box(bm_sh, sx, sy, zb, zb + sh, sw, sd, yaw_rad=yr, mat_index=0, uv_lay=uv_sh, uv_scale=0.22)
        # Gờ mái công sự bao cát / bê tông răng lược & máy phát điện/điều hòa gỉ trên mái
        _add_closed_box(bm_sh, sx, sy, zb + sh + 0.005, zb + sh + 0.34, sw + 0.18, sd + 0.18, yaw_rad=yr, mat_index=1, uv_lay=uv_sh)
        _add_closed_box(bm_sh, sx + (sw * 0.22) * ca_s, sy + (sw * 0.22) * sa_s, zb + sh + 0.35, zb + sh + 0.92, 0.95, 0.78, yaw_rad=yr, mat_index=2, uv_lay=uv_sh)
        # Ụ bao cát chắn trước cửa trạm gác & khe châu mai tối
        sb_x = sx - (-sd * 0.66) * sa_s
        sb_y = sy + (-sd * 0.66) * ca_s
        _add_closed_box(bm_sh, sb_x, sb_y, zb, zb + 0.82, sw * 0.52, 0.48, yaw_rad=yr, top_scale=(0.90, 0.78), mat_index=3, uv_lay=uv_sh)
        for st_i in range(stories):
            zw = zb + 1.25 + st_i * 2.40
            wx1 = sx - (-sd * 0.51) * sa_s
            wy1 = sy + (-sd * 0.51) * ca_s
            _add_closed_box(bm_sh, wx1, wy1, zw, zw + 0.58, sw * 0.62, 0.10, yaw_rad=yr, mat_index=2, uv_lay=uv_sh)
            wx2 = sx + (-sw * 0.51) * ca_s
            wy2 = sy + (-sw * 0.51) * sa_s
            _add_closed_box(bm_sh, wx2, wy2, zw, zw + 0.58, 0.10, sd * 0.52, yaw_rad=yr, mat_index=2, uv_lay=uv_sh)
        _finalize_bm_object(
            ctx.scene, f"GAB_shack_{idx}", bm_sh,
            [ctx.mats["bunker_concrete"], ctx.mats["concrete_dark"], ctx.mats["dark_armor"], ctx.mats["crate_olive"]],
            parent=parent_bunker if idx == 3 else parent_viaduct,
        )

    # 7. BỐN PHƯƠNG TIỆN CƠ GIỚI – THIẾT GIÁP ĐỘ CHI TIẾT MÔ HÌNH TỶ LỆ CAO (`GAB_vehicle_0..3` — bánh lốp gai 18-20 cạnh, thủy lực, giáp nghiêng V-hull & xích sắt!)
    def _add_heavy_offroad_wheel(
        bm_w: bmesh.types.BMesh,
        wc: Vector,
        axle_dir: Vector,
        fwd_dir: Vector,
        up_dir: Vector,
        radius: float,
        width: float,
        rim_mat: int,
        tire_mat: int,
        hub_mat: int,
        uv_w,
        n_sides: int = 18,
        n_lugs: int = 14,
    ) -> None:
        hw = width * 0.5
        # Thân lốp cao su vát vai 4 tiết diện kín 2-manifold
        prof = [
            (-hw * 0.92, radius * 0.56),
            (-hw, radius * 0.88),
            (-hw * 0.84, radius),
            (hw * 0.84, radius),
            (hw, radius * 0.88),
            (hw * 0.92, radius * 0.56),
        ]
        rings_t = []
        for lat_o, rr_o in prof:
            rk = []
            for ks in range(n_sides):
                ang = 2.0 * math.pi * ks / n_sides
                pt = wc + axle_dir * lat_o + (fwd_dir * math.cos(ang) + up_dir * math.sin(ang)) * rr_o
                rk.append((pt.x, pt.y, pt.z))
            rings_t.append(rk)
        _add_closed_loft(bm_w, rings_t, mat_index=tire_mat, uv_lay=uv_w, uv_scale=0.45)

        # Gai lốp địa hình 3D (off-road chevron lugs) chạy quanh chu vi bánh xe!
        for kl in range(n_lugs):
            ang_l = 2.0 * math.pi * kl / n_lugs
            r_dir = fwd_dir * math.cos(ang_l) + up_dir * math.sin(ang_l)
            t_dir = -fwd_dir * math.sin(ang_l) + up_dir * math.cos(ang_l)
            lc = wc + r_dir * (radius + 0.018)
            p_l0 = lc - axle_dir * (hw * 0.78) - t_dir * (0.04 * radius)
            p_l1 = lc + axle_dir * (hw * 0.78) + t_dir * (0.04 * radius)
            _add_closed_beam_p0p1(bm_w, p_l0, p_l1, 0.14 * radius, 0.075 * radius, mat_index=tire_mat, uv_lay=uv_w)

        # Mâm vành thép lõm + bầu trục hành tinh (planetary hub cap) nổi sắc cạnh
        _add_closed_tube_segment(bm_w, wc - axle_dir * (hw * 0.86), wc + axle_dir * (hw * 0.86), radius * 0.58, sides=14, mat_index=rim_mat, uv_lay=uv_w)
        _add_closed_tube_segment(bm_w, wc - axle_dir * (hw * 1.04), wc + axle_dir * (hw * 1.04), radius * 0.28, sides=10, mat_index=hub_mat, uv_lay=uv_w)

    for idx, (vx, vy, vz, kind, vyaw) in enumerate(lay.VEHICLE_SPECS):
        bm_vh = bmesh.new()
        uv_vh = bm_vh.loops.layers.uv.new("UVMap")
        zb = (vz if vz > 15.0 else lay.terrain_height_at(vx, vy)) + 0.015
        yr = math.radians(vyaw)
        fwd_v = Vector((math.cos(yr), math.sin(yr), 0.0))
        rgt_v = Vector((math.sin(yr), -math.cos(yr), 0.0))
        up_v = Vector((0.0, 0.0, 1.0))

        def vpt(lx: float, ly: float, lz: float) -> Vector:
            return Vector((vx, vy, zb)) + fwd_v * lx + rgt_v * ly + up_v * lz

        if kind == "yellow_loader":
            # --- CAT 988K / D9 XE XÚC LẬT CÔNG BINH BỌC THÉP HẠNG NẶNG ---
            w_rad = 0.62
            # 4 bánh lốp gai 20 cạnh khổng lồ + 2 cầu trục vi sai thép + 4 vè chắn bùn vát góc
            for lx_w in (-1.28, 1.22):
                p_ax_l, p_ax_r = vpt(lx_w, -0.92, w_rad), vpt(lx_w, 0.92, w_rad)
                _add_closed_tube_segment(bm_vh, p_ax_l, p_ax_r, 0.16, sides=8, mat_index=1, uv_lay=uv_vh)
                for sgn_y in (-1.0, 1.0):
                    wc = vpt(lx_w, sgn_y * 1.04, w_rad)
                    _add_heavy_offroad_wheel(bm_vh, wc, rgt_v * sgn_y, fwd_v, up_v, w_rad, 0.48, rim_mat=0, tire_mat=4, hub_mat=1, uv_w=uv_vh, n_sides=20, n_lugs=16)
                    # Vè chắn bùn thép gập 2 nhịp trên bánh
                    fd_c = vpt(lx_w, sgn_y * 0.98, w_rad * 2.08)
                    _add_closed_box(bm_vh, fd_c.x, fd_c.y, zb + w_rad * 1.96, zb + w_rad * 2.12, 1.18, 0.50, yaw_rad=yr, mat_index=0, uv_lay=uv_vh)

            # Khung sườn khớp nối trung tâm + Khoang động cơ vát đuôi có lưới tản nhiệt chớp đen & đối trọng gang!
            ch_c = vpt(-0.12, 0.0, 0.85)
            _add_closed_box(bm_vh, ch_c.x, ch_c.y, zb + 0.56, zb + 1.18, 3.45, 1.46, yaw_rad=yr, mat_index=1, uv_lay=uv_vh)
            eng_c = vpt(-1.18, 0.0, 1.45)
            _add_closed_box(bm_vh, eng_c.x, eng_c.y, zb + 1.16, zb + 2.08, 1.78, 1.62, yaw_rad=yr, top_scale=(0.86, 0.88), top_shift=(0.10, 0.0), mat_index=0, uv_lay=uv_vh)
            cw_c = vpt(-2.08, 0.0, 1.10)
            _add_closed_box(bm_vh, cw_c.x, cw_c.y, zb + 0.68, zb + 1.56, 0.46, 1.74, yaw_rad=yr, top_scale=(0.78, 0.94), mat_index=1, uv_lay=uv_vh)
            gr_c = vpt(-2.06, 0.0, 1.75)
            _add_closed_box(bm_vh, gr_c.x, gr_c.y, zb + 1.54, zb + 1.98, 0.14, 1.18, yaw_rad=yr, mat_index=6, uv_lay=uv_vh)
            # Ống xả đứng + nắp chụp che mưa thép gỉ trên capo
            _add_closed_tube_segment(bm_vh, vpt(-1.05, 0.48, 2.06), vpt(-1.05, 0.48, 2.86), 0.075, sides=8, mat_index=3, uv_lay=uv_vh)
            _add_closed_beam_p0p1(bm_vh, vpt(-1.05, 0.48, 2.85), vpt(-1.22, 0.48, 2.98), 0.14, 0.12, mat_index=3, uv_lay=uv_vh)

            # Cabin ROPS lồng thép chống lật 3D: lõi kính đen thụt sâu + 4 cột trụ A/B vàng + mái che nắng + đèn pha nóc!
            cab_x = 0.05
            cb_c = vpt(cab_x, 0.0, 1.85)
            _add_closed_box(bm_vh, cb_c.x, cb_c.y, zb + 1.19, zb + 1.65, 1.38, 1.48, yaw_rad=yr, mat_index=0, uv_lay=uv_vh)
            _add_closed_box(bm_vh, cb_c.x, cb_c.y, zb + 1.66, zb + 2.58, 1.18, 1.28, yaw_rad=yr, top_scale=(0.90, 0.94), mat_index=6, uv_lay=uv_vh)
            for px_c in (-0.60, 0.58):
                for py_c in (-0.66, 0.66):
                    _add_closed_beam_p0p1(bm_vh, vpt(cab_x + px_c, py_c, 1.64), vpt(cab_x + px_c * 0.90, py_c * 0.95, 2.62), 0.095, 0.095, mat_index=1, uv_lay=uv_vh)
            rf_c = vpt(cab_x + 0.04, 0.0, 2.66)
            _add_closed_box(bm_vh, rf_c.x, rf_c.y, zb + 2.60, zb + 2.75, 1.50, 1.56, yaw_rad=yr, mat_index=0, uv_lay=uv_vh)
            # Đèn pha nóc đôi & cầu thang bậc trèo hai bên hông cabin
            for sgn_l in (-0.42, 0.42):
                _add_closed_box(bm_vh, vpt(cab_x + 0.72, sgn_l, 2.66).x, vpt(cab_x + 0.72, sgn_l, 2.66).y, zb + 2.58, zb + 2.72, 0.14, 0.22, yaw_rad=yr, mat_index=5, uv_lay=uv_vh)
            for sgn_st in (-1.0, 1.0):
                for z_st in (0.72, 1.02):
                    st_p = vpt(cab_x, sgn_st * 0.82, z_st)
                    _add_closed_box(bm_vh, st_p.x, st_p.y, zb + z_st - 0.03, zb + z_st + 0.03, 0.48, 0.18, yaw_rad=yr, mat_index=5, uv_lay=uv_vh)

            # Cơ cấu tay cần Z-Bar + đôi xi-lanh thủy lực mạ bạc + gầu xúc đá uốn lòng máng 7 răng thép!
            for sgn_a in (-0.66, 0.66):
                _add_closed_beam_p0p1(bm_vh, vpt(0.72, sgn_a, 1.68), vpt(1.68, sgn_a, 1.18), 0.16, 0.26, mat_index=0, uv_lay=uv_vh)
                _add_closed_beam_p0p1(bm_vh, vpt(1.65, sgn_a, 1.18), vpt(2.48, sgn_a, 0.52), 0.15, 0.22, mat_index=0, uv_lay=uv_vh)
                # Xi-lanh thủy lực vỏ đen + ty ben thép sáng
                _add_closed_tube_segment(bm_vh, vpt(0.78, sgn_a * 0.88, 1.02), vpt(1.38, sgn_a * 0.88, 1.16), 0.075, sides=8, mat_index=1, uv_lay=uv_vh)
                _add_closed_tube_segment(bm_vh, vpt(1.35, sgn_a * 0.88, 1.15), vpt(1.82, sgn_a * 0.88, 1.26), 0.045, sides=8, mat_index=5, uv_lay=uv_vh)
            _add_closed_tube_segment(bm_vh, vpt(1.85, -0.70, 1.05), vpt(1.85, 0.70, 1.05), 0.11, sides=8, mat_index=1, uv_lay=uv_vh)
            # Xi-lanh lật gầu trung tâm (Z-bar bellcrank)
            _add_closed_beam_p0p1(bm_vh, vpt(1.85, 0.0, 0.82), vpt(1.92, 0.0, 1.56), 0.14, 0.18, mat_index=0, uv_lay=uv_vh)
            _add_closed_tube_segment(bm_vh, vpt(0.88, 0.0, 1.72), vpt(1.52, 0.0, 1.62), 0.08, sides=8, mat_index=1, uv_lay=uv_vh)
            _add_closed_tube_segment(bm_vh, vpt(1.50, 0.0, 1.62), vpt(1.90, 0.0, 1.54), 0.048, sides=8, mat_index=5, uv_lay=uv_vh)

            # Gầu xúc đá cong lòng máng (ghép từ tấm đáy + tấm lưng vát + 2 má tam giác bên + 7 răng xới đá sắc nhọn!)
            bk_bot = vpt(2.78, 0.0, 0.18)
            _add_closed_box(bm_vh, bk_bot.x, bk_bot.y, zb + 0.12, zb + 0.24, 0.92, 2.32, yaw_rad=yr, mat_index=1, uv_lay=uv_vh)
            _add_closed_beam_p0p1(bm_vh, vpt(2.36, -1.14, 0.18), vpt(2.36, 1.14, 0.18), 0.14, 0.14, mat_index=0, uv_lay=uv_vh)
            _add_closed_beam_p0p1(bm_vh, vpt(2.34, 0.0, 0.20), vpt(2.22, 0.0, 1.15), 2.32, 0.14, mat_index=0, uv_lay=uv_vh)
            for sgn_bk in (-1.12, 1.12):
                _add_closed_beam_p0p1(bm_vh, vpt(2.30, sgn_bk, 0.65), vpt(2.96, sgn_bk, 0.22), 0.10, 0.72, mat_index=0, uv_lay=uv_vh)
            for ty_t in np.linspace(-0.96, 0.96, 7):
                _add_closed_beam_p0p1(bm_vh, vpt(3.18, float(ty_t), 0.17), vpt(3.48, float(ty_t), 0.13), 0.10, 0.07, mat_index=5, uv_lay=uv_vh)

        elif kind == "wrecked_apc":
            # --- THIẾT GIÁP CHIẾN ĐẤU 8 BÁNH 8x8 STRYKER / BTR-82 BỊ BẮN HỎNG ---
            w_rad = 0.47
            # 8 bánh lốp chiến đấu 4 cầu (bánh số 2 bên phải bị mìn nổ xệ nghiêng 18°!)
            for ax_i, lx_a in enumerate((-2.02, -0.72, 0.72, 1.98)):
                _add_closed_tube_segment(bm_vh, vpt(lx_a, -0.95, w_rad), vpt(lx_a, 0.95, w_rad), 0.12, sides=8, mat_index=1, uv_lay=uv_vh)
                for sgn_y in (-1.0, 1.0):
                    damaged = (ax_i == 1 and sgn_y > 0)
                    ax_d = (rgt_v * sgn_y + up_v * (0.32 if damaged else 0.0)).normalized()
                    up_d = fwd_v.cross(ax_d).normalized() * sgn_y
                    wc = vpt(lx_a, sgn_y * 1.06, w_rad - (0.06 if damaged else 0.0))
                    _add_heavy_offroad_wheel(bm_vh, wc, ax_d, fwd_v, up_d, w_rad, 0.35, rim_mat=3 if damaged else 2, tire_mat=4, hub_mat=1, uv_w=uv_vh, n_sides=18, n_lugs=14)

            # Thân giáp nghiêng chống mìn chữ V (boat-shaped multi-plane sloped armor loft 6 tiết diện!)
            hull_secs = [
                (-2.85, 0.68, 0.82, 0.92, 1.28),   # Đuôi cửa đổ quân
                (-1.65, 0.44, 1.16, 1.18, 1.56),   # Khoang chở quân sau
                (0.45,  0.44, 1.16, 1.18, 1.58),   # Khoang chiến đấu giữa
                (1.75,  0.48, 1.12, 1.06, 1.48),   # Khoang lái trước
                (2.68,  0.66, 0.96, 0.88, 1.16),   # Mũi giáp nghiêng Glacis
                (3.05,  0.84, 0.72, 0.72, 0.96),   # Chóp mũi phá sóng
            ]
            hull_rings = []
            for lx_h, zb_h, hw_b, hw_m, zt_h in hull_secs:
                z_mid = 0.52 * zb_h + 0.48 * zt_h
                pts_h = [
                    vpt(lx_h, -hw_b * 0.68, zb_h),
                    vpt(lx_h, hw_b * 0.68, zb_h),
                    vpt(lx_h, hw_m, z_mid),
                    vpt(lx_h, hw_b * 0.82, zt_h),
                    vpt(lx_h, -hw_b * 0.82, zt_h),
                    vpt(lx_h, -hw_m, z_mid),
                ]
                hull_rings.append([(p.x, p.y, p.z) for p in pts_h])
            _add_closed_loft(bm_vh, hull_rings, mat_index=1, uv_lay=uv_vh, uv_scale=0.26)

            # Kính tiềm vọng lái xe, 10 hộp giáp phản ứng nổ ERA hai bên sườn & lồng ống xả bọc thép!
            drv_c = vpt(1.55, -0.38, 1.62)
            _add_closed_box(bm_vh, drv_c.x, drv_c.y, zb + 1.50, zb + 1.72, 0.56, 0.62, yaw_rad=yr, top_scale=(0.82, 0.86), mat_index=6, uv_lay=uv_vh)
            for sgn_e in (-1.0, 1.0):
                for ex_i in (-1.9, -1.1, -0.3, 0.5, 1.3):
                    era_p = vpt(ex_i, sgn_e * 1.16, 1.24)
                    _add_closed_box(bm_vh, era_p.x, era_p.y, zb + 1.08, zb + 1.42, 0.66, 0.10, yaw_rad=yr, mat_index=2 if (int(ex_i * 2) % 2 == 0) else 3, uv_lay=uv_vh)
            _add_closed_box(bm_vh, vpt(-1.35, 0.98, 1.62).x, vpt(-1.35, 0.98, 1.62).y, zb + 1.52, zb + 1.76, 1.35, 0.28, yaw_rad=yr, mat_index=3, uv_lay=uv_vh)

            # Tháp pháo tự động 8 cạnh bị đạn xuyên làm nghiêng lệch + pháo tự động 30mm có loa giảm giật & 6 ống phóng lựu khói!
            tur_yaw = yr + 0.34
            tc_p = vpt(0.25, 0.06, 1.85)
            _add_closed_tube_segment(bm_vh, Vector((tc_p.x, tc_p.y, zb + 1.55)), Vector((tc_p.x, tc_p.y, zb + 1.74)), 0.82, sides=12, mat_index=1, uv_lay=uv_vh)
            _add_closed_box(bm_vh, tc_p.x, tc_p.y, zb + 1.72, zb + 2.22, 1.78, 1.52, yaw_rad=tur_yaw, top_scale=(0.72, 0.74), mat_index=3, uv_lay=uv_vh)
            tf_v = Vector((math.cos(tur_yaw), math.sin(tur_yaw), -0.10)).normalized()
            tr_v = Vector((math.sin(tur_yaw), -math.cos(tur_yaw), 0.0))
            g_base = Vector((tc_p.x, tc_p.y, zb + 1.98)) + tf_v * 0.75
            _add_closed_tube_segment(bm_vh, g_base, g_base + tf_v * 1.05, 0.11, sides=8, mat_index=1, uv_lay=uv_vh)
            _add_closed_tube_segment(bm_vh, g_base + tf_v * 1.02, g_base + tf_v * 2.45, 0.058, sides=8, mat_index=5, uv_lay=uv_vh)
            _add_closed_tube_segment(bm_vh, g_base + tf_v * 2.42, g_base + tf_v * 2.66, 0.092, sides=8, mat_index=1, uv_lay=uv_vh)
            for ks_m in (-2, -1, 1, 2):
                sm_p = Vector((tc_p.x, tc_p.y, zb + 2.02)) + tr_v * (0.68 if ks_m > 0 else -0.68) + tf_v * (0.12 * abs(ks_m))
                _add_closed_tube_segment(bm_vh, sm_p, sm_p + tf_v * 0.28 + up_v * 0.14, 0.045, sides=6, mat_index=5, uv_lay=uv_vh)

        elif kind == "olive_truck":
            # --- XE TẢI QUÂN SỰ BỌC GIÁP 6x6 OSHKOSH / HEMTT GUN-TRUCK ---
            w_rad = 0.51
            # 6 bánh lốp gai chiến thuật (1 cầu lái trước + 2 cầu kép tandem sau) + sắt-xi đôi + bình dầu tròn!
            for lx_t in (-1.92, -0.76, 1.56):
                _add_closed_tube_segment(bm_vh, vpt(lx_t, -0.90, w_rad), vpt(lx_t, 0.90, w_rad), 0.12, sides=8, mat_index=1, uv_lay=uv_vh)
                for sgn_y in (-1.0, 1.0):
                    wc = vpt(lx_t, sgn_y * 1.00, w_rad)
                    _add_heavy_offroad_wheel(bm_vh, wc, rgt_v * sgn_y, fwd_v, up_v, w_rad, 0.38, rim_mat=2, tire_mat=4, hub_mat=1, uv_w=uv_vh, n_sides=18, n_lugs=14)
            for sgn_f in (-0.42, 0.42):
                _add_closed_beam_p0p1(bm_vh, vpt(-2.55, sgn_f, 0.72), vpt(2.45, sgn_f, 0.72), 0.14, 0.20, mat_index=1, uv_lay=uv_vh)
            for sgn_tk in (-0.82, 0.82):
                _add_closed_tube_segment(bm_vh, vpt(0.32, sgn_tk, 0.70), vpt(0.92, sgn_tk, 0.70), 0.24, sides=10, mat_index=1, uv_lay=uv_vh)

            # Đầu cabin bọc thép vát chiến thuật + cản sắt Bullbar bảo vệ két nước + kính chắn đạn đôi + ống xả đứng!
            cab_p = vpt(1.52, 0.0, 1.50)
            _add_closed_box(bm_vh, cab_p.x, cab_p.y, zb + 0.84, zb + 2.18, 1.68, 2.02, yaw_rad=yr, top_scale=(0.88, 0.94), mat_index=2, uv_lay=uv_vh)
            nose_p = vpt(2.38, 0.0, 1.25)
            _add_closed_box(bm_vh, nose_p.x, nose_p.y, zb + 0.80, zb + 1.58, 0.68, 1.92, yaw_rad=yr, top_scale=(0.76, 0.92), top_shift=(-0.08, 0.0), mat_index=2, uv_lay=uv_vh)
            # Cản thép Bullbar phía trước + tời kéo cáp
            for z_bb in (0.76, 1.12, 1.44):
                _add_closed_beam_p0p1(bm_vh, vpt(2.76, -0.92, z_bb), vpt(2.76, 0.92, z_bb), 0.08, 0.08, mat_index=1, uv_lay=uv_vh)
            for y_bb in (-0.88, -0.32, 0.32, 0.88):
                _add_closed_beam_p0p1(bm_vh, vpt(2.76, y_bb, 0.72), vpt(2.72, y_bb, 1.50), 0.08, 0.08, mat_index=1, uv_lay=uv_vh)
            # 2 ô kính chống đạn thụt sâu mặt trước cabin + ống xả bọc lưới thép bên hông
            for sgn_ws in (-0.46, 0.46):
                ws_p = vpt(2.26, sgn_ws, 1.84)
                _add_closed_box(bm_vh, ws_p.x, ws_p.y, zb + 1.66, zb + 2.02, 0.12, 0.74, yaw_rad=yr, mat_index=6, uv_lay=uv_vh)
            _add_closed_tube_segment(bm_vh, vpt(0.62, -1.04, 0.85), vpt(0.62, -1.04, 2.58), 0.085, sides=8, mat_index=3, uv_lay=uv_vh)

            # Vòng tháp súng máy hạng nặng .50 cal M2HB có khiên thép bảo vệ xạ thủ trên nóc cabin!
            rg_p = vpt(1.42, 0.22, 2.22)
            _add_closed_tube_segment(bm_vh, Vector((rg_p.x, rg_p.y, zb + 2.18)), Vector((rg_p.x, rg_p.y, zb + 2.42)), 0.48, sides=10, mat_index=1, uv_lay=uv_vh)
            sh_p = rg_p + fwd_v * 0.38 + up_v * 0.34
            _add_closed_box(bm_vh, sh_p.x, sh_p.y, zb + 2.38, zb + 2.76, 0.10, 0.66, yaw_rad=yr, mat_index=1, uv_lay=uv_vh)
            _add_closed_tube_segment(bm_vh, rg_p + up_v * 0.36, rg_p + fwd_v * 1.15 + up_v * 0.42, 0.042, sides=6, mat_index=5, uv_lay=uv_vh)

            # Thùng hàng thép gân sườn trúng mảnh pháo + gọng mui thép cong & kiện đạn bên trong!
            bed_p = vpt(-1.05, 0.0, 1.25)
            _add_closed_box(bm_vh, bed_p.x, bed_p.y, zb + 0.86, zb + 1.04, 3.25, 2.08, yaw_rad=yr, mat_index=1, uv_lay=uv_vh)
            for sgn_bd in (-1.0, 1.0):
                sw_p = vpt(-1.05, sgn_bd * 1.00, 1.42)
                _add_closed_box(bm_vh, sw_p.x, sw_p.y, zb + 1.04, zb + 1.76, 3.22, 0.10, yaw_rad=yr, mat_index=3, uv_lay=uv_vh)
                for rx_b in np.linspace(-2.45, 0.35, 6):
                    rb_p = vpt(float(rx_b), sgn_bd * 1.05, 1.40)
                    _add_closed_box(bm_vh, rb_p.x, rb_p.y, zb + 0.96, zb + 1.78, 0.10, 0.08, yaw_rad=yr, mat_index=1, uv_lay=uv_vh)
            # Kiện hàng quân nhu trên thùng xe & gọng khung bạt thép bị móp xiên
            cg1 = vpt(-0.65, -0.25, 1.40)
            _add_closed_box(bm_vh, cg1.x, cg1.y, zb + 1.05, zb + 1.78, 1.15, 0.95, yaw_rad=yr + 0.12, mat_index=2, uv_lay=uv_vh)
            for bx_bow in (-2.25, -1.15, -0.05):
                _add_closed_beam_p0p1(bm_vh, vpt(bx_bow, -0.98, 1.76), vpt(bx_bow + 0.06, -0.62, 2.28), 0.06, 0.06, mat_index=3, uv_lay=uv_vh)
                _add_closed_beam_p0p1(bm_vh, vpt(bx_bow + 0.06, -0.62, 2.28), vpt(bx_bow + 0.06, 0.62, 2.25), 0.06, 0.06, mat_index=3, uv_lay=uv_vh)
                _add_closed_beam_p0p1(bm_vh, vpt(bx_bow + 0.06, 0.62, 2.25), vpt(bx_bow, 0.98, 1.76), 0.06, 0.06, mat_index=3, uv_lay=uv_vh)

        else:
            # --- `tracked_tankette`: XE THIẾT GIÁP BÁNH XÍCH TUẦN TIỄU – CÔNG BINH HẠNG NẶNG ---
            # 2 cụm xích sắt (Caterpillar tracks) có bánh chủ động trước, bánh hướng dẫn sau, 5 bánh chịu nặng & yếm giáp che xích!
            for sgn_tr in (-1.0, 1.0):
                ty_tr = sgn_tr * 1.02
                # Dải xích cao su-thép khép kín bao quanh dàn bánh
                tr_pts2d = [
                    (-1.68, 0.04), (1.68, 0.04), (2.06, 0.48), (1.92, 0.88),
                    (-1.88, 0.88), (-2.04, 0.46),
                ]
                r_in = [tuple(vpt(px_t, ty_tr - 0.24, pz_t)) for px_t, pz_t in tr_pts2d]
                r_out = [tuple(vpt(px_t, ty_tr + 0.24, pz_t)) for px_t, pz_t in tr_pts2d]
                _add_closed_loft(bm_vh, [r_in, r_out], mat_index=4, uv_lay=uv_vh, uv_scale=0.38)
                # 5 bánh tỳ chịu nặng + bánh sao chủ động + bánh căng xích
                for wx_r in np.linspace(-1.42, 1.42, 5):
                    _add_closed_tube_segment(bm_vh, vpt(float(wx_r), ty_tr - 0.27, 0.34), vpt(float(wx_r), ty_tr + 0.27, 0.34), 0.28, sides=12, mat_index=1, uv_lay=uv_vh)
                for wx_sp, wz_sp in [(-1.74, 0.54), (1.78, 0.56)]:
                    _add_closed_tube_segment(bm_vh, vpt(wx_sp, ty_tr - 0.27, wz_sp), vpt(wx_sp, ty_tr + 0.27, wz_sp), 0.26, sides=12, mat_index=5, uv_lay=uv_vh)
                # Yếm giáp vát che nửa trên dải xích
                sk_p = vpt(0.0, ty_tr + sgn_tr * 0.18, 0.82)
                _add_closed_box(bm_vh, sk_p.x, sk_p.y, zb + 0.56, zb + 0.96, 3.88, 0.12, yaw_rad=yr, mat_index=1, uv_lay=uv_vh)

            # Thân thiết giáp vát góc tàng hình + lưỡi ủi công binh phía mũi + tháp pháo tự động pháo kép & bệ phóng tên lửa!
            tk_c = vpt(-0.05, 0.0, 1.05)
            _add_closed_box(bm_vh, tk_c.x, tk_c.y, zb + 0.42, zb + 1.38, 3.92, 1.64, yaw_rad=yr, top_scale=(0.82, 0.88), mat_index=1, uv_lay=uv_vh)
            dz_p = vpt(2.34, 0.0, 0.38)
            _add_closed_box(bm_vh, dz_p.x, dz_p.y, zb + 0.08, zb + 0.76, 0.26, 2.38, yaw_rad=yr, top_scale=(0.55, 0.98), top_shift=(-0.10, 0.0), mat_index=0, uv_lay=uv_vh)
            for sgn_dz in (-0.65, 0.65):
                _add_closed_beam_p0p1(bm_vh, vpt(1.85, sgn_dz, 0.52), vpt(2.28, sgn_dz, 0.32), 0.14, 0.16, mat_index=1, uv_lay=uv_vh)
            tt_c = vpt(-0.22, 0.0, 1.65)
            _add_closed_tube_segment(bm_vh, Vector((tt_c.x, tt_c.y, zb + 1.38)), Vector((tt_c.x, tt_c.y, zb + 1.56)), 0.72, sides=12, mat_index=5, uv_lay=uv_vh)
            _add_closed_box(bm_vh, tt_c.x, tt_c.y, zb + 1.55, zb + 2.04, 1.56, 1.38, yaw_rad=yr - 0.25, top_scale=(0.74, 0.78), mat_index=2, uv_lay=uv_vh)
            tf_tk = Vector((math.cos(yr - 0.25), math.sin(yr - 0.25), 0.08)).normalized()
            tr_tk = Vector((math.sin(yr - 0.25), -math.cos(yr - 0.25), 0.0))
            for sgn_cn in (-0.22, 0.22):
                p_c0 = Vector((tt_c.x, tt_c.y, zb + 1.80)) + tr_tk * sgn_cn + tf_tk * 0.65
                _add_closed_tube_segment(bm_vh, p_c0, p_c0 + tf_tk * 1.65, 0.052, sides=8, mat_index=5, uv_lay=uv_vh)
            ms_p = Vector((tt_c.x, tt_c.y, zb + 1.84)) + tr_tk * 0.86
            _add_closed_box(bm_vh, ms_p.x, ms_p.y, zb + 1.64, zb + 2.06, 0.92, 0.42, yaw_rad=yr - 0.25, mat_index=0, uv_lay=uv_vh)

        _finalize_bm_object(
            ctx.scene, f"GAB_vehicle_{idx}", bm_vh,
            [
                ctx.mats["yellow_machinery"],
                ctx.mats["dark_armor"],
                ctx.mats["crate_olive"],
                ctx.mats["rusted_steel"],
                ctx.mats["tire_rubber"],
                ctx.mats["armor_rib"],
                ctx.mats["tunnel_void"],
            ],
            parent=parent_bunker if vz > 15.0 else parent_viaduct,
        )

    # 8. BA LÔ CỐT BÊ TÔNG LỤC GIÁC LỖ CHÂU MAI KÉP (`GAB_pillbox_0..2`) & BỐN Ụ SÚNG PHÒNG THỦ (`GAB_gun_turret_0..3`)
    for idx_pb, (px_b, py_b, pz_b, pr_b, ph_b, aim_deg, has_cup) in enumerate(lay.PILLBOX_SPECS):
        bm_pb = bmesh.new()
        uv_pb = bm_pb.loops.layers.uv.new("UVMap")
        zb_p = lay.terrain_height_at(px_b, py_b) + 0.015
        ay_r = math.radians(aim_deg)
        f_pb = Vector((math.cos(ay_r), math.sin(ay_r), 0.0))
        r_pb = Vector((math.sin(ay_r), -math.cos(ay_r), 0.0))

        # Thân lô cốt bê tông bát giác vát nghiêng 12° dày dặn + Mái mũ bê tông chống đạn pháo khoan nhô diềm!
        pb_rings = []
        for zz_p, rr_s in [(zb_p, pr_b * 1.06), (zb_p + 0.45, pr_b * 1.02), (zb_p + ph_b - 0.36, pr_b * 0.86)]:
            pb_rings.append([
                (px_b + rr_s * math.cos(ay_r + 2 * math.pi * k / 8 + math.pi / 8), py_b + rr_s * math.sin(ay_r + 2 * math.pi * k / 8 + math.pi / 8), zz_p)
                for k in range(8)
            ])
        _add_closed_loft(bm_pb, pb_rings, mat_index=0, uv_lay=uv_pb, uv_scale=0.22)

        cap_rings = []
        for zz_c, rr_c in [(zb_p + ph_b - 0.35, pr_b * 1.02), (zb_p + ph_b + 0.02, pr_b * 0.96), (zb_p + ph_b + 0.22, pr_b * 0.72)]:
            cap_rings.append([
                (px_b + rr_c * math.cos(ay_r + 2 * math.pi * k / 8 + math.pi / 8), py_b + rr_c * math.sin(ay_r + 2 * math.pi * k / 8 + math.pi / 8), zz_c)
                for k in range(8)
            ])
        _add_closed_loft(bm_pb, cap_rings, mat_index=1, uv_lay=uv_pb, uv_scale=0.22)

        # Khung thép lỗ châu mai bậc thang chống mảnh đạn văng + 2 nòng đại liên thò ra khóa đường tiếp cận!
        emb_c = Vector((px_b, py_b, zb_p + ph_b * 0.56)) + f_pb * (pr_b * 0.88)
        _add_closed_box(bm_pb, emb_c.x, emb_c.y, zb_p + ph_b * 0.42, zb_p + ph_b * 0.70, 0.32, pr_b * 0.95, yaw_rad=ay_r, mat_index=2, uv_lay=uv_pb)
        emb_in = emb_c + f_pb * 0.08
        _add_closed_box(bm_pb, emb_in.x, emb_in.y, zb_p + ph_b * 0.49, zb_p + ph_b * 0.63, 0.14, pr_b * 0.76, yaw_rad=ay_r, mat_index=5, uv_lay=uv_pb)
        for sgn_mg in (-0.24, 0.24):
            mg0 = emb_c + r_pb * sgn_mg
            _add_closed_tube_segment(bm_pb, mg0, mg0 + f_pb * 0.95, 0.048, sides=8, mat_index=3, uv_lay=uv_pb)
            _add_closed_tube_segment(bm_pb, mg0 + f_pb * 0.92, mg0 + f_pb * 1.12, 0.070, sides=8, mat_index=2, uv_lay=uv_pb)

        # Cửa thép chống nổ phía lưng + bao cát công sự mái + tháp quan sát/súng máy phụ trên nóc!
        dr_c = Vector((px_b, py_b, zb_p + 0.95)) - f_pb * (pr_b * 0.90)
        _add_closed_box(bm_pb, dr_c.x, dr_c.y, zb_p + 0.12, zb_p + 1.65, 0.18, 0.82, yaw_rad=ay_r, mat_index=2, uv_lay=uv_pb)
        _add_closed_tube_segment(bm_pb, Vector((px_b, py_b, zb_p + ph_b + 0.22)) - f_pb * 0.45, Vector((px_b, py_b, zb_p + ph_b + 0.82)) - f_pb * 0.45, 0.08, sides=8, mat_index=2, uv_lay=uv_pb)
        if has_cup:
            _add_closed_tube_segment(bm_pb, Vector((px_b, py_b, zb_p + ph_b + 0.22)), Vector((px_b, py_b, zb_p + ph_b + 0.68)), 0.52, sides=10, r1=0.42, mat_index=2, uv_lay=uv_pb)
            _add_closed_tube_segment(bm_pb, Vector((px_b, py_b, zb_p + ph_b + 0.50)) + f_pb * 0.35, Vector((px_b, py_b, zb_p + ph_b + 0.56)) + f_pb * 1.25, 0.042, sides=6, mat_index=3, uv_lay=uv_pb)
        else:
            for k_sb in (-1, 0, 1):
                sb_p = Vector((px_b, py_b, zb_p + ph_b + 0.22)) + f_pb * 0.52 + r_pb * (k_sb * 0.52)
                _add_closed_box(bm_pb, sb_p.x, sb_p.y, zb_p + ph_b + 0.18, zb_p + ph_b + 0.52, 0.42, 0.50, yaw_rad=ay_r + 0.15 * k_sb, top_scale=(0.85, 0.88), mat_index=4, uv_lay=uv_pb)

        _finalize_bm_object(
            ctx.scene, f"GAB_pillbox_{idx_pb}", bm_pb,
            [
                ctx.mats["bunker_concrete"],
                ctx.mats["concrete_dark"],
                ctx.mats["dark_armor"],
                ctx.mats["armor_rib"],
                ctx.mats["crate_olive"],
                ctx.mats["tunnel_void"],
            ],
            parent=parent_bunker if pz_b > 15.0 else parent_viaduct,
        )

    for idx_gt, (gx_t, gy_t, gz_t, g_kind, g_aim_deg) in enumerate(lay.GUN_TURRET_SPECS):
        bm_gt = bmesh.new()
        uv_gt = bm_gt.loops.layers.uv.new("UVMap")
        zb_g = (gz_t if gz_t > 11.5 else lay.terrain_height_at(gx_t, gy_t) + 0.015)
        gy_r = math.radians(g_aim_deg)
        fg = Vector((math.cos(gy_r), math.sin(gy_r), 0.0))
        rg = Vector((math.sin(gy_r), -math.cos(gy_r), 0.0))
        ug = Vector((0.0, 0.0, 1.0))
        gc = Vector((gx_t, gy_t, zb_g))

        if g_kind == "revetted_zu23":
            _add_closed_tube_segment(bm_gt, gc, gc + ug * 0.16, 1.38, sides=14, mat_index=1, uv_lay=uv_gt)
            for k_rv in range(9):
                ang_rv = gy_r + math.radians(48.0 + k_rv * 33.0)
                rv_p = gc + Vector((math.cos(ang_rv), math.sin(ang_rv), 0.0)) * 1.26
                _add_closed_box(bm_gt, rv_p.x, rv_p.y, zb_g + 0.15, zb_g + 0.82, 0.40, 0.68, yaw_rad=ang_rv, top_scale=(0.76, 0.88), mat_index=4 if (k_rv % 2 == 0) else 0, uv_lay=uv_gt)
            for d_leg in (fg, -fg, rg, -rg):
                _add_closed_beam_p0p1(bm_gt, gc + ug * 0.22, gc + d_leg * 0.96 + ug * 0.20, 0.14, 0.12, mat_index=2, uv_lay=uv_gt)
            _add_closed_tube_segment(bm_gt, gc + ug * 0.20, gc + ug * 1.02, 0.34, sides=10, r1=0.24, mat_index=2, uv_lay=uv_gt)
            sh_g = gc + fg * 0.36 + ug * 1.28
            _add_closed_box(bm_gt, sh_g.x, sh_g.y, zb_g + 0.92, zb_g + 1.66, 0.10, 1.15, yaw_rad=gy_r, top_scale=(0.95, 0.82), mat_index=2, uv_lay=uv_gt)
            el_fg = (fg + ug * 0.32).normalized()
            for sgn_z in (-0.22, 0.22):
                b0 = gc + rg * sgn_z + ug * 1.24 - fg * 0.18
                _add_closed_box(bm_gt, (b0 + rg * (sgn_z * 0.9)).x, (b0 + rg * (sgn_z * 0.9)).y, zb_g + 1.06, zb_g + 1.42, 0.48, 0.24, yaw_rad=gy_r, mat_index=4, uv_lay=uv_gt)
                _add_closed_tube_segment(bm_gt, b0, b0 + el_fg * 2.25, 0.052, sides=8, mat_index=3, uv_lay=uv_gt)
                _add_closed_tube_segment(bm_gt, b0 + el_fg * 2.22, b0 + el_fg * 2.44, 0.082, sides=8, r1=0.05, mat_index=2, uv_lay=uv_gt)

        elif g_kind == "ciws_gatling":
            _add_closed_tube_segment(bm_gt, gc, gc + ug * 0.46, 0.98, sides=12, r1=0.86, mat_index=1, uv_lay=uv_gt)
            _add_closed_tube_segment(bm_gt, gc + ug * 0.47, gc + ug * 0.78, 0.72, sides=12, mat_index=2, uv_lay=uv_gt)
            for sgn_yk in (-0.56, 0.56):
                yk_p = gc + rg * sgn_yk
                _add_closed_box(bm_gt, yk_p.x, yk_p.y, zb_g + 0.78, zb_g + 1.88, 0.62, 0.22, yaw_rad=gy_r, top_scale=(0.78, 0.92), mat_index=2, uv_lay=uv_gt)
            _add_closed_tube_segment(bm_gt, gc - fg * 0.35 + ug * 1.38, gc + fg * 0.55 + ug * 1.56, 0.42, sides=12, mat_index=2, uv_lay=uv_gt)
            rd_b = gc + ug * 1.86
            _add_closed_tube_segment(bm_gt, rd_b, rd_b + ug * 1.02, 0.52, sides=14, mat_index=6, uv_lay=uv_gt)
            _add_closed_tube_segment(bm_gt, rd_b + ug * 1.02, rd_b + ug * 1.38, 0.52, sides=14, r1=0.14, mat_index=6, uv_lay=uv_gt)
            gt_dir = (fg + ug * 0.62).normalized()
            gt_u = gt_dir.cross(rg).normalized()
            gt_org = gc + fg * 0.46 + ug * 1.50
            _add_closed_tube_segment(bm_gt, gt_org, gt_org + gt_dir * 1.62, 0.055, sides=8, mat_index=2, uv_lay=uv_gt)
            for k_br in range(6):
                ab = 2.0 * math.pi * k_br / 6.0
                off_b = (rg * math.cos(ab) + gt_u * math.sin(ab)) * 0.095
                _add_closed_tube_segment(bm_gt, gt_org + off_b, gt_org + off_b + gt_dir * 1.68, 0.028, sides=6, mat_index=3, uv_lay=uv_gt)
            for d_cl in (0.65, 1.32, 1.58):
                _add_closed_tube_segment(bm_gt, gt_org + gt_dir * d_cl, gt_org + gt_dir * (d_cl + 0.08), 0.15, sides=10, mat_index=2, uv_lay=uv_gt)

        elif g_kind == "twin_mg_cupola":
            # Tháp súng máy nòng đôi bọc thép vát cạnh khóa chặt đầu Cầu Giàn Thép Bắc!
            _add_closed_tube_segment(bm_gt, gc, gc + ug * 0.52, 1.05, sides=10, r1=0.92, mat_index=0, uv_lay=uv_gt)
            _add_closed_box(bm_gt, gx_t, gy_t, zb_g + 0.53, zb_g + 1.32, 1.48, 1.36, yaw_rad=gy_r, top_scale=(0.74, 0.78), mat_index=2, uv_lay=uv_gt)
            op_p = gc - fg * 0.20 + rg * 0.35 + ug * 1.42
            _add_closed_box(bm_gt, op_p.x, op_p.y, zb_g + 1.32, zb_g + 1.58, 0.38, 0.34, yaw_rad=gy_r, mat_index=3, uv_lay=uv_gt)
            for sgn_m in (-0.22, 0.22):
                m0 = gc + rg * sgn_m + fg * 0.62 + ug * 0.96
                _add_closed_tube_segment(bm_gt, m0, m0 + fg * 1.35, 0.050, sides=8, mat_index=3, uv_lay=uv_gt)
                _add_closed_tube_segment(bm_gt, m0 + fg * 1.32, m0 + fg * 1.48, 0.075, sides=8, mat_index=2, uv_lay=uv_gt)

        else:
            # `cannon_105mm`: Tháp đại bác pháo đài 105mm bọc giáp tàng hình vát đa diện trên đại lô cốt trung tâm!
            _add_closed_tube_segment(bm_gt, gc, gc + ug * 0.58, 1.38, sides=12, r1=1.22, mat_index=1, uv_lay=uv_gt)
            _add_closed_box(bm_gt, gx_t - fg.x * 0.18, gy_t - fg.y * 0.18, zb_g + 0.59, zb_g + 1.62, 2.35, 1.98, yaw_rad=gy_r, top_scale=(0.68, 0.74), mat_index=2, uv_lay=uv_gt)
            # Bầu khiên pháo (gun mantlet) + nòng đại bác 105mm có bầu hút khói (bore evacuator) & loa giảm giật đầu nòng!
            mt_p = gc + fg * 0.92 + ug * 1.12
            _add_closed_box(bm_gt, mt_p.x, mt_p.y, zb_g + 0.86, zb_g + 1.38, 0.52, 0.86, yaw_rad=gy_r, top_scale=(0.75, 0.88), mat_index=3, uv_lay=uv_gt)
            cn_dir = (fg + ug * 0.06).normalized()
            _add_closed_tube_segment(bm_gt, mt_p, mt_p + cn_dir * 3.15, 0.105, sides=10, r1=0.085, mat_index=3, uv_lay=uv_gt)
            _add_closed_tube_segment(bm_gt, mt_p + cn_dir * 1.35, mt_p + cn_dir * 1.85, 0.145, sides=10, mat_index=2, uv_lay=uv_gt)
            _add_closed_tube_segment(bm_gt, mt_p + cn_dir * 3.12, mt_p + cn_dir * 3.42, 0.14, sides=10, mat_index=2, uv_lay=uv_gt)
            eo_p = gc - fg * 0.35 + rg * 0.45 + ug * 1.68
            _add_closed_tube_segment(bm_gt, eo_p - ug * 0.06, eo_p + ug * 0.32, 0.22, sides=10, mat_index=6, uv_lay=uv_gt)

        _finalize_bm_object(
            ctx.scene, f"GAB_gun_turret_{idx_gt}", bm_gt,
            [
                ctx.mats["bunker_concrete"],
                ctx.mats["concrete_dark"],
                ctx.mats["dark_armor"],
                ctx.mats["armor_rib"],
                ctx.mats["crate_olive"],
                ctx.mats["tunnel_void"],
                ctx.mats["radar_dish"],
            ],
            parent=parent_bunker if gz_t > 15.0 else parent_viaduct,
        )

    crate_coords = [
        (-4.8, 11.2, lay.Z_FORTRESS_COURTYARD),
        (0.4, 11.2, lay.Z_FORTRESS_COURTYARD),
        (0.2, 7.2, lay.Z_FORTRESS_COURTYARD),
        (-9.0, 13.8, lay.Z_FORTRESS_COURTYARD),
        (6.8, 13.8, lay.Z_FORTRESS_COURTYARD),
        (10.8, 13.4, lay.Z_FORTRESS_RIGHT_DECK + 0.03),
        (10.8, 15.2, lay.Z_FORTRESS_RIGHT_DECK + 0.03),
        (3.6, -0.8, 0.0),
        (6.8, -0.9, 0.0),
        (28.0, -29.8, 0.0),
        (26.4, -12.6, 0.0),
        (25.8, 4.2, 0.0),
    ]
    for idx, (cx_c, cy_c, cz_fix) in enumerate(crate_coords):
        bm_cr = bmesh.new()
        uv_cr = bm_cr.loops.layers.uv.new("UVMap")
        zb = (cz_fix if cz_fix > 1.0 else lay.terrain_height_at(cx_c, cy_c)) + 0.015
        _add_closed_box(bm_cr, cx_c, cy_c, zb, zb + 0.85, 1.15, 0.88, yaw_rad=0.18 * idx, mat_index=0, uv_lay=uv_cr, uv_scale=0.4)
        _add_closed_box(bm_cr, cx_c + 0.72, cy_c + 0.15, zb, zb + 0.62, 0.78, 0.68, yaw_rad=-0.25 * idx, mat_index=1, uv_lay=uv_cr, uv_scale=0.4)
        _finalize_bm_object(ctx.scene, f"GAB_crate_cluster_{idx}", bm_cr, [ctx.mats["crate_olive"], ctx.mats["yellow_machinery"]], parent=parent_bunker)


# ==============================================================================
# 6. PHÁO ĐÀI KHU 9, BOONG-KE GIÁP THÉP ĐEN, THÁP RADA, VÒM KÍNH, BÃI ĐÁP H & 2 TUA-BIN
# ==============================================================================

def build_khu9_fortress_radar_and_turbines(ctx: Ctx, parent_bunker: bpy.types.Object, parent_radar: bpy.types.Object) -> None:
    """
    1. `10 × GAB_bunker_bastion_0..9` (thành lũy bê tông vát nghiêng + đại trụ chống dày + khe châu mai + lan can 0,90 m)
       kèm `GAB_west_fortress_gate` (cổng trái viền sọc vàng – đen đón đường từ Cầu Treo Đỏ).
    2. `GAB_armored_core` (`2-manifold` boong-ke trung tâm bát giác bọc giáp thép đen 16 sống gân dọc) + `GAB_core_front_ramp`.
    3. `GAB_observatory_dome` (mái vòm kính bán cầu `BLEND` lồng khung kinh – vĩ tuyến thép đen cánh trái).
    4. `GAB_helipad_deck` (bãi đáp trực thăng chữ H cánh phải + cầu thang thép nối sân).
    5. `GAB_radar_pedestal` (`2-manifold`) + `GAB_radar_dish` (Ø `13,8 m`) + `GAB_radar_feed_horn` + `3 × GAB_antenna_mast_0..2_grp`.
    6. `GAB_turbine_tower_1` & `GAB_turbine_tower_2` (`2-manifold` 2 tua-bin điện gió 3 cánh cao vút cánh phải).
    """
    zc = lay.Z_FORTRESS_COURTYARD

    # 1. Cổng Trái Pháo Đài (`GAB_west_fortress_gate`) đón đường từ Cầu Treo Đỏ đi thẳng vào sân chính
    bm_wg = bmesh.new()
    uv_wg = bm_wg.loops.layers.uv.new("UVMap")
    wgx, wgy = lay.WEST_GATE_XY
    for sgn in (-1.0, 1.0):
        _add_closed_box(bm_wg, wgx + sgn * 2.55, wgy, 15.8, zc + 3.20, 1.80, 3.20, top_scale=(0.76, 0.82), mat_index=0, uv_lay=uv_wg)
        _add_closed_box(bm_wg, wgx + sgn * 1.62, wgy - 1.15, zc - 0.15, zc + 2.85, 0.55, 0.65, mat_index=1, uv_lay=uv_wg)
    _add_closed_box(bm_wg, wgx, wgy, zc + 2.86, zc + 3.85, 6.80, 3.10, top_scale=(0.92, 0.88), mat_index=0, uv_lay=uv_wg)
    _add_closed_box(bm_wg, wgx, wgy - 1.18, zc + 2.48, zc + 2.85, 3.78, 0.62, mat_index=1, uv_lay=uv_wg)
    _finalize_bm_object(ctx.scene, "GAB_west_fortress_gate", bm_wg, [ctx.mats["bunker_concrete"], ctx.mats["hazard_stripe"]], parent=parent_bunker)
    ctx.traffic_qa["hazard_tunnel_portals"] = 3

    # 10 phân đoạn đại thành lũy bê tông vát nghiêng LIỀN MẠCH hai bên Cổng Tây & suốt sườn Khu 9 (`GAB_bunker_bastion_0..9` — D3!)
    bastion_defs = [
        # (cx, cy, z0, z1, sx, sy, yaw_deg, has_buttress, has_parapet)
        (-9.2, 5.4, 16.2, zc + 0.02, 3.8, 3.8, 0.0, True, True),                           # 0: Thành lũy cánh trái khép liền sát Cổng Tây (thoáng miệng Cầu Giàn Bắc!)
        (0.4, 3.6, 15.2, zc + 0.02, 3.8, 3.8, 0.0, True, True),                            # 1: Thành lũy cánh phải khép liền sát Cổng Tây!
        (5.6, 3.8, 15.2, zc + 0.02, 6.4, 4.2, 0.0, True, True),                            # 2: Đại lô cốt trung tâm có khe châu mai sâu
        (10.2, 6.8, 14.8, zc + 0.02, 5.0, 4.6, -24.0, True, True),                         # 3: Cánh chéo nối vào Hầm Đường Sắt
        (10.4, 11.4, 14.2, lay.Z_FORTRESS_RIGHT_DECK, 2.3, 3.8, 0.0, True, False),         # 4: Đại trụ chống trái Cổng Hầm Trên
        (20.9, 11.8, 14.55, lay.Z_FORTRESS_RIGHT_DECK, 2.3, 3.4, 0.0, True, False),        # 5: Đại trụ chống phải Cổng Hầm Trên
        (16.6, 14.8, 21.96, lay.Z_FORTRESS_RIGHT_DECK + 0.02, 9.8, 6.2, 0.0, False, True), # 6: Sàn pháo binh rộng trên nóc Hầm Trên!
        (25.2, 12.2, 14.6, 21.8, 5.4, 3.5, 0.0, True, True),                               # 7: Thành chắn cánh Đông cạnh vách đá
        (lay.OBSERVATORY_DOME_XY[0], lay.OBSERVATORY_DOME_XY[1], 19.6, zc + 5.92, 7.2, 7.2, 0.0, True, False),  # 8: Pháo đài bệ đỡ Vòm Kính trái
        (17.4, 22.0, 20.4, lay.Z_FORTRESS_RIGHT_DECK + 0.01, 5.2, 4.6, 0.0, True, False),  # 9: Thượng đài bệ đỡ Đài Rada Phòng Không AN/MPQ-65!
    ]
    for idx, (bx, by, bz0, bz1, bsx, bsy, byaw, add_butt, add_par) in enumerate(bastion_defs):
        bm_b = bmesh.new()
        uv_b = bm_b.loops.layers.uv.new("UVMap")
        yr = math.radians(byaw)
        ca, sa = math.cos(yr), math.sin(yr)
        _add_closed_box(bm_b, bx, by, bz0, bz1, bsx, bsy, yaw_rad=yr, top_scale=(0.86, 0.84), mat_index=0, uv_lay=uv_b, uv_scale=0.14)
        if bsx >= 4.0 and (bz1 - bz0) >= 5.5:
            ex = bx + 0.0 * ca - (-bsy * 0.44) * sa
            ey = by + 0.0 * sa + (-bsy * 0.44) * ca
            _add_closed_box(bm_b, ex, ey, bz1 - 2.15, bz1 - 1.55, bsx * 0.66, 0.35, yaw_rad=yr, mat_index=1, uv_lay=uv_b)
        if add_butt:
            for sgn in (-1.0, 1.0):
                px_o, py_o = sgn * (bsx * 0.36), -bsy * 0.50
                ux = bx + px_o * ca - py_o * sa
                uy = by + px_o * sa + py_o * ca
                _add_closed_box(
                    bm_b, ux, uy, bz0, bz1 + 0.15, 1.08, 1.48,
                    yaw_rad=yr, top_scale=(0.62, 0.45), top_shift=(0.0, 0.35), mat_index=0, uv_lay=uv_b,
                )
        if add_par:
            px_o, py_o = 0.0, -bsy * 0.38
            ux = bx + px_o * ca - py_o * sa
            uy = by + px_o * sa + py_o * ca
            _add_closed_box(bm_b, ux, uy, bz1 + 0.005, bz1 + lay.PARAPET_H, bsx * 0.82, 0.44, yaw_rad=yr, mat_index=0, uv_lay=uv_b)
        _finalize_bm_object(ctx.scene, f"GAB_bunker_bastion_{idx}", bm_b, [ctx.mats["bunker_concrete"], ctx.mats["concrete_dark"]], parent=parent_bunker)

    # CÔNG TRƯỜNG GIA CỐ THÀNH LŨY THỜI CHIẾN, CẨU XOAY CÔNG BINH & Ụ PHÁO NÒNG ĐÔI (`GAB_fortress_construction_rig` & `GAB_fortress_aa_turret`)
    # Khắc họa sống động bối cảnh Khu 9 vừa chịu pháo kích liên miên vừa khẩn trương gia cố vỏ giáp!
    bm_cg = bmesh.new()
    uv_cg = bm_cg.loops.layers.uv.new("UVMap")
    # (a) Hệ giàn giáo ống thép 3 tầng + sàn gỗ công tác dựng trước tường thành `bastion_2` (cách mặt tường > 0.35 m để 0 overlap!)
    scaf_x0, scaf_x1 = 3.2, 7.6
    scaf_y_in, scaf_y_out = 0.85, -0.15
    z_sc0 = lay.terrain_height_at(5.4, 0.3) + 0.05
    for sx_p in (scaf_x0, 0.5 * (scaf_x0 + scaf_x1), scaf_x1):
        for sy_p in (scaf_y_out, scaf_y_in):
            _add_closed_tube_segment(bm_cg, Vector((sx_p, sy_p, z_sc0)), Vector((sx_p, sy_p, z_sc0 + 6.52)), 0.055, sides=6, mat_index=0, uv_lay=uv_cg)
    for z_fl in (z_sc0 + 1.85, z_sc0 + 3.70, z_sc0 + 5.55):
        _add_closed_box(bm_cg, 0.5 * (scaf_x0 + scaf_x1), 0.5 * (scaf_y_in + scaf_y_out), z_fl - 0.08, z_fl, (scaf_x1 - scaf_x0) + 0.25, 0.88, mat_index=2, uv_lay=uv_cg)
        _add_closed_tube_segment(bm_cg, Vector((scaf_x0, scaf_y_out, z_fl + 0.85)), Vector((scaf_x1, scaf_y_out, z_fl + 0.85)), 0.04, sides=5, mat_index=0, uv_lay=uv_cg)
        for sx_p in (scaf_x0, 0.5 * (scaf_x0 + scaf_x1), scaf_x1):
            _add_closed_tube_segment(bm_cg, Vector((sx_p, scaf_y_out, z_fl + 0.85)), Vector((sx_p, scaf_y_in, z_fl + 0.85)), 0.036, sides=5, mat_index=0, uv_lay=uv_cg)
    _add_closed_tube_segment(bm_cg, Vector((scaf_x0, scaf_y_out, z_sc0 + 0.2)), Vector((scaf_x1, scaf_y_out, z_sc0 + 5.5)), 0.042, sides=5, mat_index=0, uv_lay=uv_cg)

    # (b) Tường công sự tiền tiêu bị pháo bắn sứt mẻ + container vật tư & dầm thép chữ I trên thềm trước thành (z ~ 15.8 m)
    for wx_a, wy_a, wyaw_a in [(1.4, -1.9, 0.22), (4.8, -2.4, -0.08), (8.2, -1.8, -0.32)]:
        za0 = lay.terrain_height_at(wx_a, wy_a) + 0.03
        _add_closed_box(bm_cg, wx_a, wy_a, za0, za0 + 1.15, 2.55, 0.58, yaw_rad=wyaw_a, top_scale=(0.88, 0.65), mat_index=3, uv_lay=uv_cg)
    # 2 thùng container công binh & đống dầm thép chờ lắp giáp tại (5.2, -1.1)
    zc_ap = lay.terrain_height_at(5.2, -1.1) + 0.03
    _add_closed_box(bm_cg, 5.2, -1.1, zc_ap, zc_ap + 1.35, 2.35, 1.15, yaw_rad=-0.12, mat_index=2, uv_lay=uv_cg)
    _add_closed_box(bm_cg, 2.2, -0.8, zc_ap, zc_ap + 1.15, 1.85, 1.05, yaw_rad=0.18, mat_index=1, uv_lay=uv_cg)

    # (c) Cần cẩu xoay công binh màu vàng (`slewing construction crane`) tại (7.75, 10.6, z = 22.83 m) có móc cáp chữ V nối liền dầm thép!
    cr_x, cr_y, cr_z = 7.75, 10.6, zc + 0.03
    _add_closed_box(bm_cg, cr_x, cr_y, cr_z, cr_z + 0.72, 1.75, 1.75, top_scale=(0.86, 0.86), mat_index=4, uv_lay=uv_cg)
    _add_closed_box(bm_cg, cr_x, cr_y, cr_z + 0.72, cr_z + 2.38, 1.42, 1.50, yaw_rad=-0.45, mat_index=1, uv_lay=uv_cg)
    p_boom_base = Vector((cr_x, cr_y, cr_z + 1.95))
    p_boom_tip = Vector((cr_x - 1.1, cr_y - 4.8, cr_z + 7.45))
    _add_closed_beam_p0p1(bm_cg, p_boom_base, p_boom_tip, 0.42, 0.46, mat_index=1, uv_lay=uv_cg)
    p_hook = p_boom_tip + Vector((0.0, 0.0, -3.05))
    _add_closed_tube_segment(bm_cg, p_boom_tip, p_hook, 0.040, sides=6, mat_index=4, uv_lay=uv_cg)
    _add_closed_box(bm_cg, p_hook.x, p_hook.y, p_hook.z - 0.16, p_hook.z + 0.06, 0.24, 0.24, mat_index=1, uv_lay=uv_cg)
    b_end_l = p_hook + Vector((-1.15, -0.35, -0.45))
    b_end_r = p_hook + Vector((1.15, 0.35, -0.45))
    _add_closed_tube_segment(bm_cg, p_hook + Vector((0, 0, -0.14)), p_hook.lerp(b_end_l, 0.62) + Vector((0, 0, -0.18)), 0.028, sides=5, mat_index=4, uv_lay=uv_cg)
    _add_closed_tube_segment(bm_cg, p_hook + Vector((0, 0, -0.14)), p_hook.lerp(b_end_r, 0.62) + Vector((0, 0, -0.18)), 0.028, sides=5, mat_index=4, uv_lay=uv_cg)
    _add_closed_beam_p0p1(bm_cg, b_end_l, b_end_r, 0.28, 0.32, mat_index=0, uv_lay=uv_cg)

    _finalize_bm_object(
        ctx.scene, "GAB_fortress_construction_rig", bm_cg,
        [ctx.mats["rusted_steel"], ctx.mats["yellow_machinery"], ctx.mats["crate_olive"], ctx.mats["bunker_concrete"], ctx.mats["dark_armor"]],
        parent=parent_bunker,
    )

    # Ụ TỔ HỢP PHÁO – TÊN LỬA PHÒNG KHÔNG NÒNG ĐÔI TRÊN SÀN THƯỢNG HẦM ĐƯỜNG SẮT (`GAB_fortress_aa_turret` — nâng cấp rada dẫn bắn & bệ lô cốt!)
    bm_aa = bmesh.new()
    uv_aa = bm_aa.loops.layers.uv.new("UVMap")
    tx_a, ty_a, tz_a = 18.8, 15.45, lay.Z_FORTRESS_RIGHT_DECK + 0.05
    tyaw_a = math.radians(-38.0)
    ca_t, sa_t = math.cos(tyaw_a), math.sin(tyaw_a)
    fwd_aa = Vector((sa_t, -ca_t, 0.0))
    rgt_aa = Vector((ca_t, sa_t, 0.0))
    up_aa = Vector((0.0, 0.0, 1.0))
    c_aa = Vector((tx_a, ty_a, tz_a))
    for k_tb in range(6):
        ang_tb = tyaw_a - math.pi * 0.5 + math.radians(-85.0 + k_tb * 34.0)
        tb_x, tb_y = tx_a + 1.85 * math.cos(ang_tb), ty_a + 1.85 * math.sin(ang_tb)
        _add_closed_box(bm_aa, tb_x, tb_y, tz_a, tz_a + 0.85, 0.38, 0.98, yaw_rad=ang_tb, top_scale=(0.75, 0.92), mat_index=1, uv_lay=uv_aa)
    _add_closed_tube_segment(bm_aa, c_aa, c_aa + up_aa * 0.68, 1.46, sides=12, r1=1.30, mat_index=1, uv_lay=uv_aa)
    _add_closed_box(bm_aa, tx_a, ty_a, tz_a + 0.69, tz_a + 1.98, 2.24, 2.52, yaw_rad=tyaw_a, top_scale=(0.72, 0.76), mat_index=0, uv_lay=uv_aa)
    el_aa = (fwd_aa + up_aa * 0.72).normalized()
    for sgn_g in (-0.52, 0.52):
        g_p0 = c_aa + rgt_aa * sgn_g + fwd_aa * 0.72 + up_aa * 1.48
        g_p1 = g_p0 + el_aa * 3.35
        _add_closed_tube_segment(bm_aa, g_p0, g_p0 + el_aa * 1.15, 0.15, sides=8, mat_index=0, uv_lay=uv_aa)
        _add_closed_tube_segment(bm_aa, g_p0, g_p1, 0.082, sides=8, r1=0.068, mat_index=2, uv_lay=uv_aa)
        _add_closed_tube_segment(bm_aa, g_p1 - el_aa * 0.28, g_p1, 0.12, sides=8, mat_index=0, uv_lay=uv_aa)
    el_ms = (fwd_aa + up_aa * 0.78).normalized()
    el_ms_u = rgt_aa.cross(el_ms).normalized()
    for sgn_s in (-1.0, 1.0):
        for row_m in (0, 1):
            for col_m in (-1, 0, 1):
                m_base = (
                    c_aa
                    + rgt_aa * (sgn_s * (1.28 + row_m * 0.26))
                    + el_ms_u * (col_m * 0.25)
                    + up_aa * 1.42
                    - el_ms * 0.85
                )
                _add_closed_tube_segment(bm_aa, m_base, m_base + el_ms * 2.15, 0.105, sides=8, mat_index=3, uv_lay=uv_aa)
                _add_closed_tube_segment(bm_aa, m_base + el_ms * 2.15, m_base + el_ms * 2.24, 0.112, sides=8, mat_index=5, uv_lay=uv_aa)
    fc_top = c_aa - fwd_aa * 0.32 + up_aa * 1.99
    _add_closed_tube_segment(bm_aa, fc_top, fc_top + up_aa * 0.56, 0.18, sides=8, mat_index=2, uv_lay=uv_aa)
    _add_closed_box(bm_aa, fc_top.x, fc_top.y, tz_a + 2.54, tz_a + 2.92, 2.25, 0.34, yaw_rad=tyaw_a + 0.35, mat_index=4, uv_lay=uv_aa)
    tr_front = c_aa + fwd_aa * 0.92 + up_aa * 1.56
    _add_closed_tube_segment(bm_aa, tr_front, tr_front + el_aa * 0.32, 0.44, sides=12, r1=0.16, mat_index=4, uv_lay=uv_aa)
    _finalize_bm_object(
        ctx.scene, "GAB_fortress_aa_turret", bm_aa,
        [ctx.mats["dark_armor"], ctx.mats["bunker_concrete"], ctx.mats["armor_rib"], ctx.mats["crate_olive"], ctx.mats["radar_dish"], ctx.mats["hazard_stripe"]],
        parent=parent_bunker,
    )

    # HỆ THỐNG TÊN LỬA PHÒNG KHÔNG TẦM TRUNG – CAO (`GAB_sam_launcher_0..1` KIỂU PATRIOT PAC-3 / NASAMS 4 ỐNG PHÓNG)
    # & ĐÀI RADA MẢNG PHA ĐIỀU KHIỂN HỎA LỰC (`GAB_sam_radar_unit` KIỂU AN/MPQ-65)
    for idx_sm, (smx, smy, smz_pad, sm_yaw_deg, sm_el_deg) in enumerate(lay.SAM_LAUNCHER_SPECS):
        bm_sm = bmesh.new()
        uv_sm = bm_sm.loops.layers.uv.new("UVMap")
        zb_sm = lay.terrain_height_at(smx, smy) + 0.015
        yr_sm = math.radians(sm_yaw_deg)
        el_sm = math.radians(sm_el_deg)
        f_sm = Vector((math.cos(yr_sm), math.sin(yr_sm), 0.0))
        r_sm = Vector((math.sin(yr_sm), -math.cos(yr_sm), 0.0))
        u_sm = Vector((0.0, 0.0, 1.0))
        c_sm = Vector((smx, smy, zb_sm))

        pad_rings = [
            [(smx + 2.08 * math.cos(2 * math.pi * k / 8), smy + 2.08 * math.sin(2 * math.pi * k / 8), zb_sm) for k in range(8)],
            [(smx + 1.96 * math.cos(2 * math.pi * k / 8), smy + 1.96 * math.sin(2 * math.pi * k / 8), zb_sm + 0.22) for k in range(8)],
        ]
        _add_closed_loft(bm_sm, pad_rings, mat_index=0, uv_lay=uv_sm, uv_scale=0.22)
        for ang_ou in (45.0, 135.0, 225.0, 315.0):
            ao = yr_sm + math.radians(ang_ou)
            d_ou = Vector((math.cos(ao), math.sin(ao), 0.0))
            _add_closed_beam_p0p1(bm_sm, c_sm + u_sm * 0.42, c_sm + d_ou * 1.72 + u_sm * 0.30, 0.22, 0.18, mat_index=2, uv_lay=uv_sm)
            _add_closed_tube_segment(bm_sm, c_sm + d_ou * 1.68 + u_sm * 0.22, c_sm + d_ou * 1.68 + u_sm * 0.56, 0.14, sides=8, mat_index=3, uv_lay=uv_sm)
            _add_closed_tube_segment(bm_sm, c_sm + d_ou * 1.68 + u_sm * 0.20, c_sm + d_ou * 1.68 + u_sm * 0.28, 0.26, sides=10, mat_index=2, uv_lay=uv_sm)
        _add_closed_box(bm_sm, smx, smy, zb_sm + 0.23, zb_sm + 0.68, 2.35, 1.85, yaw_rad=yr_sm, mat_index=2, uv_lay=uv_sm)
        _add_closed_tube_segment(bm_sm, c_sm + u_sm * 0.68, c_sm + u_sm * 1.06, 0.96, sides=14, r1=0.88, mat_index=2, uv_lay=uv_sm)
        gen_c = c_sm - f_sm * 0.92 + u_sm * 1.38
        _add_closed_box(bm_sm, gen_c.x, gen_c.y, zb_sm + 1.06, zb_sm + 1.82, 0.95, 1.65, yaw_rad=yr_sm, mat_index=4, uv_lay=uv_sm)
        _add_closed_tube_segment(bm_sm, gen_c - r_sm * 0.68 + u_sm * 0.42, gen_c - r_sm * 0.68 + u_sm * 2.15, 0.038, sides=6, mat_index=3, uv_lay=uv_sm)

        dir_m = (f_sm * math.cos(el_sm) + u_sm * math.sin(el_sm)).normalized()
        up_m = r_sm.cross(dir_m).normalized()
        piv_m = c_sm - f_sm * 0.48 + u_sm * 1.36
        _add_closed_beam_p0p1(bm_sm, piv_m - dir_m * 0.45, piv_m + dir_m * 2.95, 1.32, 0.22, mat_index=2, uv_lay=uv_sm)
        for sgn_hy in (-0.48, 0.48):
            h_p0 = c_sm + f_sm * 0.58 + r_sm * sgn_hy + u_sm * 1.05
            h_p1 = piv_m + dir_m * 1.55 + r_sm * sgn_hy - up_m * 0.12
            h_mid = h_p0.lerp(h_p1, 0.52)
            _add_closed_tube_segment(bm_sm, h_p0, h_mid, 0.095, sides=8, mat_index=2, uv_lay=uv_sm)
            _add_closed_tube_segment(bm_sm, h_p0, h_p1, 0.055, sides=8, mat_index=3, uv_lay=uv_sm)

        can_len = 4.25
        for row_c in (0, 1):
            for sgn_col in (-0.36, 0.36):
                c_axis0 = piv_m - dir_m * 0.85 + r_sm * sgn_col + up_m * (0.44 + row_c * 0.64)
                c_axis1 = c_axis0 + dir_m * can_len
                _add_closed_beam_p0p1(bm_sm, c_axis0, c_axis1, 0.56, 0.56, mat_index=4, uv_lay=uv_sm)
                for fr_u in (0.12, 0.38, 0.64, 0.88):
                    p_rb = c_axis0.lerp(c_axis1, fr_u)
                    _add_closed_beam_p0p1(bm_sm, p_rb - dir_m * 0.06, p_rb + dir_m * 0.06, 0.62, 0.62, mat_index=2, uv_lay=uv_sm)
                _add_closed_beam_p0p1(bm_sm, c_axis1 - dir_m * 0.14, c_axis1 + dir_m * 0.02, 0.59, 0.59, mat_index=5, uv_lay=uv_sm)
                if row_c == 1 and sgn_col > 0:
                    _add_closed_tube_segment(bm_sm, c_axis1 - dir_m * 0.20, c_axis1 + dir_m * 0.48, 0.19, sides=10, r1=0.02, mat_index=6, uv_lay=uv_sm)
                else:
                    _add_closed_beam_p0p1(bm_sm, c_axis1 + dir_m * 0.02, c_axis1 + dir_m * 0.08, 0.52, 0.52, mat_index=2, uv_lay=uv_sm)
        bl_p = piv_m - dir_m * 1.02 + up_m * 0.72
        _add_closed_beam_p0p1(bm_sm, bl_p - up_m * 0.55, bl_p + up_m * 0.55 - dir_m * 0.25, 1.48, 0.10, mat_index=2, uv_lay=uv_sm)

        _finalize_bm_object(
            ctx.scene, f"GAB_sam_launcher_{idx_sm}", bm_sm,
            [
                ctx.mats["bunker_concrete"],
                ctx.mats["concrete_dark"],
                ctx.mats["dark_armor"],
                ctx.mats["armor_rib"],
                ctx.mats["crate_olive"],
                ctx.mats["hazard_stripe"],
                ctx.mats["radar_dish"],
            ],
            parent=parent_bunker,
        )

    bm_sr = bmesh.new()
    uv_sr = bm_sr.loops.layers.uv.new("UVMap")
    srx, sry, srz = lay.SAM_RADAR_SPEC[0], lay.SAM_RADAR_SPEC[1], lay.SAM_RADAR_SPEC[2]
    sr_yaw = math.radians(lay.SAM_RADAR_SPEC[3])
    f_sr = Vector((math.cos(sr_yaw), math.sin(sr_yaw), 0.0))
    r_sr = Vector((math.sin(sr_yaw), -math.cos(sr_yaw), 0.0))
    u_sr = Vector((0.0, 0.0, 1.0))
    c_sr = Vector((srx, sry, srz))
    _add_closed_box(bm_sr, srx, sry, srz, srz + 0.95, 2.85, 2.45, yaw_rad=sr_yaw, top_scale=(0.92, 0.92), mat_index=2, uv_lay=uv_sr)
    _add_closed_tube_segment(bm_sr, c_sr + u_sr * 0.96, c_sr + u_sr * 1.42, 0.92, sides=14, r1=0.82, mat_index=3, uv_lay=uv_sr)
    n_arr = (f_sr * math.cos(math.radians(26.0)) + u_sr * math.sin(math.radians(26.0))).normalized()
    up_arr = r_sr.cross(n_arr).normalized()
    arr_c = c_sr + u_sr * 2.55
    _add_closed_beam_p0p1(bm_sr, arr_c - n_arr * 0.42, arr_c + n_arr * 0.04, 2.68, 2.28, mat_index=2, uv_lay=uv_sr)
    _add_closed_beam_p0p1(bm_sr, arr_c + n_arr * 0.04, arr_c + n_arr * 0.14, 2.32, 1.92, mat_index=6, uv_lay=uv_sr)
    iff_c = arr_c + up_arr * 1.28
    _add_closed_beam_p0p1(bm_sr, iff_c - r_sr * 1.22, iff_c + r_sr * 1.22, 0.18, 0.22, mat_index=6, uv_lay=uv_sr)
    cool_c = arr_c - n_arr * 0.68
    _add_closed_beam_p0p1(bm_sr, cool_c - up_arr * 0.65, cool_c + up_arr * 0.65, 1.45, 0.55, mat_index=4, uv_lay=uv_sr)
    _add_closed_beam_p0p1(bm_sr, c_sr + u_sr * 1.38 - n_arr * 0.18, arr_c - n_arr * 0.35, 0.95, 0.75, mat_index=2, uv_lay=uv_sr)
    _finalize_bm_object(
        ctx.scene, "GAB_sam_radar_unit", bm_sr,
        [
            ctx.mats["bunker_concrete"],
            ctx.mats["concrete_dark"],
            ctx.mats["dark_armor"],
            ctx.mats["armor_rib"],
            ctx.mats["crate_olive"],
            ctx.mats["hazard_stripe"],
            ctx.mats["radar_dish"],
        ],
        parent=parent_radar,
    )

    # Dốc bậc chuyển tiếp sân chính (22.0 m) -> sân cánh phải (23.2 m) để walk_graph đi mượt
    bm_st = bmesh.new()
    uv_st = bm_st.loops.layers.uv.new("UVMap")
    _add_closed_box(bm_st, 8.2, 14.5, zc + 0.01, lay.Z_FORTRESS_RIGHT_DECK, 3.2, 3.4, top_scale=(0.55, 0.95), top_shift=(0.72, 0.0), mat_index=0, uv_lay=uv_st)
    _finalize_bm_object(ctx.scene, "GAB_courtyard_east_ramp", bm_st, [ctx.mats["bunker_concrete"]], parent=parent_bunker)

    # 2. BOONG-KE TRUNG TÂM BỌC GIÁP THÉP ĐEN GÂN DỌC (`GAB_armored_core` — 100% 2-manifold!)
    bm_ac = bmesh.new()
    uv_ac = bm_ac.loops.layers.uv.new("UVMap")
    acx, acy = lay.ARMORED_CORE_XY
    zb_ac = lay.Z_CORE_BASE + 0.015
    zt_ac = lay.Z_CORE_TOP

    def core_oct_ring(z_val: float, shrink: float) -> list[tuple[float, float, float]]:
        hx = 7.60 * shrink
        hy = 6.50 * shrink
        ch = 2.15 * shrink
        pts2 = [
            (-hx + ch, -hy), (hx - ch, -hy),
            (hx, -hy + ch), (hx, hy - ch),
            (hx - ch, hy), (-hx + ch, hy),
            (-hx, hy - ch), (-hx, -hy + ch),
        ]
        return [(acx + px, acy + py, z_val) for px, py in pts2]

    _add_closed_loft(
        bm_ac,
        [
            core_oct_ring(zb_ac, 1.00),
            core_oct_ring(zb_ac + 6.80, 0.90),
            core_oct_ring(zt_ac, 0.76),
        ],
        mat_index=0, uv_lay=uv_ac, uv_scale=0.14,
    )

    # Sống gân giáp thép nghiêng ôm khít theo đúng độ vát thân Boong-ke từ chân lên tới vai mái (sửa dứt điểm D2!)
    for rx_off in (-4.3, -2.9, -1.6, 1.6, 2.9, 4.3):
        for sgn_y in (-1.0, 1.0):
            y_b = acy + sgn_y * 6.52
            y_t = acy + sgn_y * (6.52 * 0.76)
            x_b = acx + rx_off
            x_t = acx + rx_off * 0.82
            _add_closed_beam_p0p1(bm_ac, Vector((x_b, y_b, zb_ac + 0.05)), Vector((x_t, y_t, zt_ac + 0.08)), 0.56, 0.62, mat_index=1, uv_lay=uv_ac)
    for ry_off in (-2.2, 2.2):
        for sgn_x in (-1.0, 1.0):
            x_b = acx + sgn_x * 7.62
            x_t = acx + sgn_x * (7.62 * 0.76)
            y_b = acy + ry_off
            y_t = acy + ry_off * 0.82
            _add_closed_beam_p0p1(bm_ac, Vector((x_b, y_b, zb_ac + 0.05)), Vector((x_t, y_t, zt_ac + 0.08)), 0.56, 0.62, mat_index=1, uv_lay=uv_ac)

    _add_closed_box(bm_ac, acx, acy - 6.38, lay.Z_CORE_PORTAL_SILL, lay.Z_CORE_PORTAL_SILL + 3.40, 3.40, 0.52, mat_index=1, uv_lay=uv_ac)
    _add_closed_box(bm_ac, acx, acy - 6.66, lay.Z_CORE_PORTAL_SILL + 0.12, lay.Z_CORE_PORTAL_SILL + 2.95, 2.60, 0.14, mat_index=2, uv_lay=uv_ac)
    # 2 chụp thông gió hình nấm thép gỉ trên vai nóc Boong-ke đúng ảnh gốc `03_fortress_core_and_radar.png` (B4, tránh đế Rada!)
    for vx_m, vy_m in [(acx + 2.6, acy - 3.6), (acx - 4.4, acy - 3.6)]:
        _add_closed_tube_segment(bm_ac, Vector((vx_m, vy_m, zt_ac + 0.02)), Vector((vx_m, vy_m, zt_ac + 1.05)), 0.36, sides=10, mat_index=1, uv_lay=uv_ac)
        _add_closed_tube_segment(bm_ac, Vector((vx_m, vy_m, zt_ac + 1.06)), Vector((vx_m, vy_m, zt_ac + 1.48)), 0.66, sides=10, r1=0.22, mat_index=3, uv_lay=uv_ac)

    _finalize_bm_object(
        ctx.scene, "GAB_armored_core", bm_ac,
        [ctx.mats["dark_armor"], ctx.mats["armor_rib"], ctx.mats["tunnel_void"], ctx.mats["rusted_steel"]], parent=parent_bunker,
    )

    bm_rm = bmesh.new()
    uv_rm = bm_rm.loops.layers.uv.new("UVMap")
    rfy, rhy = lay.CORE_RAMP_FOOT_XY[1], acy - 6.92
    r0_rm = [
        (acx - 1.65, rfy, zc + 0.02),
        (acx + 1.65, rfy, zc + 0.02),
        (acx + 1.65, rhy, zc + 0.02),
        (acx - 1.65, rhy, zc + 0.02),
    ]
    r1_rm = [
        (acx - 1.55, rfy, zc + 0.22),
        (acx + 1.55, rfy, zc + 0.22),
        (acx + 1.55, rhy, lay.Z_CORE_PORTAL_SILL),
        (acx - 1.55, rhy, lay.Z_CORE_PORTAL_SILL),
    ]
    _add_closed_loft(bm_rm, [r0_rm, r1_rm], mat_index=0, uv_lay=uv_rm, uv_scale=0.20)
    for sgn in (-1.0, 1.0):
        _add_closed_beam_p0p1(
            bm_rm,
            Vector((acx + sgn * 1.58, rfy, zc + 0.45)),
            Vector((acx + sgn * 1.58, rhy, lay.Z_CORE_PORTAL_SILL + 0.45)),
            0.22, 0.55, mat_index=1, uv_lay=uv_rm,
        )
    _finalize_bm_object(ctx.scene, "GAB_core_front_ramp", bm_rm, [ctx.mats["bunker_concrete"], ctx.mats["armor_rib"]], parent=parent_bunker)

    # 3. MÁI VÒM KÍNH QUAN SÁT KHUNG THÉP BÊN TRÁI (`GAB_observatory_dome` — vật liệu BLEND + khung kinh vĩ tuyến)
    # Đặt tại (-15.5, 20.5) cách sườn trái Armored Core (> 1.8 m khe hở) để 0 overlap!
    dx, dy = lay.OBSERVATORY_DOME_XY
    zd0 = zc + 5.96
    r_dm = lay.DOME_RADIUS
    bm_db = bmesh.new()
    uv_db = bm_db.loops.layers.uv.new("UVMap")
    # Đế trống bê tông tròn 20 cạnh có gờ và ô cửa dọc
    drum_rings = []
    for zz, rr in [(zd0, r_dm + 0.55), (zd0 + 2.20, r_dm + 0.35), (zd0 + 2.65, r_dm + 0.52)]:
        drum_rings.append([(dx + rr * math.cos(2 * math.pi * k / 20), dy + rr * math.sin(2 * math.pi * k / 20), zz) for k in range(20)])
    _add_closed_loft(bm_db, drum_rings, mat_index=0, uv_lay=uv_db, uv_scale=0.18)
    # Lõi thiết bị thiên văn tối bên trong vòm kính
    _add_closed_tube_segment(bm_db, Vector((dx, dy, zd0 + 2.68)), Vector((dx, dy, zd0 + 5.10)), 1.35, sides=12, r1=0.85, mat_index=1, uv_lay=uv_db)
    # Khung sườn kinh tuyến & vĩ tuyến thép đen ôm ngoài mặt kính
    z_spr = zd0 + 2.66
    for k_mer in range(12):
        am = 2.0 * math.pi * k_mer / 12.0
        ca, sa = math.cos(am), math.sin(am)
        for st in range(5):
            el0 = (math.pi * 0.48) * (st / 5.0)
            el1 = (math.pi * 0.48) * ((st + 1) / 5.0)
            rr_f = r_dm + 0.08
            p0 = Vector((dx + rr_f * math.cos(el0) * ca, dy + rr_f * math.cos(el0) * sa, z_spr + rr_f * math.sin(el0)))
            p1 = Vector((dx + rr_f * math.cos(el1) * ca, dy + rr_f * math.cos(el1) * sa, z_spr + rr_f * math.sin(el1)))
            _add_closed_tube_segment(bm_db, p0, p1, 0.065, sides=6, mat_index=1, uv_lay=uv_db)
    for el_deg in (22.0, 48.0, 72.0):
        elr = math.radians(el_deg)
        rr_p = (r_dm + 0.08) * math.cos(elr)
        zz_p = z_spr + (r_dm + 0.08) * math.sin(elr)
        for k in range(20):
            a0, a1 = 2 * math.pi * k / 20, 2 * math.pi * (k + 1) / 20
            _add_closed_tube_segment(
                bm_db,
                Vector((dx + rr_p * math.cos(a0), dy + rr_p * math.sin(a0), zz_p)),
                Vector((dx + rr_p * math.cos(a1), dy + rr_p * math.sin(a1), zz_p)),
                0.055, sides=6, mat_index=1, uv_lay=uv_db,
            )
    _finalize_bm_object(ctx.scene, "GAB_observatory_drum_frame", bm_db, [ctx.mats["bunker_concrete"], ctx.mats["dark_armor"]], parent=parent_bunker)

    # Vòm kính bán cầu kín `BLEND` (`GAB_observatory_dome`)
    bm_gl = bmesh.new()
    uv_gl = bm_gl.loops.layers.uv.new("UVMap")
    hemi_rings = []
    for st in range(6):
        el = (math.pi * 0.47) * (st / 5.0)
        rr = (r_dm - 0.04) * math.cos(el)
        zz = z_spr + 0.02 + (r_dm - 0.04) * math.sin(el)
        hemi_rings.append([(dx + rr * math.cos(2 * math.pi * k / 20), dy + rr * math.sin(2 * math.pi * k / 20), zz) for k in range(20)])
    _add_closed_loft(bm_gl, hemi_rings, mat_index=0, uv_lay=uv_gl, uv_scale=0.14)
    _finalize_bm_object(ctx.scene, "GAB_observatory_dome", bm_gl, [ctx.mats["dome_glass"]], parent=parent_bunker)

    # 4. BÃI ĐÁP TRỰC THĂNG CHỮ H CÁNH PHẢI (`GAB_helipad_deck` — bệ boong-ke bê tông vát đặc chắc khỏe A5!)
    hx, hy = lay.HELIPAD_XY
    hz = lay.Z_HELIPAD_DECK
    hs = lay.HELIPAD_SIZE
    bm_hp = bmesh.new()
    uv_hp = bm_hp.loops.layers.uv.new("UVMap")
    _add_closed_box(bm_hp, hx, hy, lay.Z_FORTRESS_RIGHT_DECK + 0.03, hz - 0.54, hs * 0.88, hs * 0.86, top_scale=(0.86, 0.86), mat_index=1, uv_lay=uv_hp)
    # 2 trụ chống vát đỡ mặt trước bệ sân đáp đúng như ảnh gốc `05_turbines_and_helipad.png`!
    for sgn_hb in (-1.0, 1.0):
        _add_closed_box(
            bm_hp, hx + sgn_hb * (hs * 0.28), hy - hs * 0.44,
            lay.Z_FORTRESS_RIGHT_DECK + 0.04, hz - 0.56, 0.72, 0.92,
            top_scale=(0.65, 0.45), top_shift=(0.0, 0.25), mat_index=1, uv_lay=uv_hp,
        )
    # Mặt sàn đáp gán UV [0, 1] x [0, 1] chuẩn xác cho mặt trên để hiện trọn vòng tròn + chữ H!
    r0_h = [(hx - hs * 0.5, hy - hs * 0.5, hz - 0.55), (hx + hs * 0.5, hy - hs * 0.5, hz - 0.55), (hx + hs * 0.5, hy + hs * 0.5, hz - 0.55), (hx - hs * 0.5, hy + hs * 0.5, hz - 0.55)]
    r1_h = [(hx - hs * 0.5, hy - hs * 0.5, hz), (hx + hs * 0.5, hy - hs * 0.5, hz), (hx + hs * 0.5, hy + hs * 0.5, hz), (hx - hs * 0.5, hy + hs * 0.5, hz)]
    f_hp = _add_closed_loft(bm_hp, [r0_h, r1_h], mat_index=1, uv_lay=uv_hp, uv_scale=0.18)
    f_top_hp = f_hp[-1]
    f_top_hp.material_index = 0
    uv_quad = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for lp, uv_c in zip(f_top_hp.loops, uv_quad):
        lp[uv_hp].uv = uv_c
    # Viền khung lưới thép bảo vệ quanh rìa bãi đáp + thang thép leo từ sân phải (23.2 -> 30.6 m)
    for sgn in (-1.0, 1.0):
        _add_closed_box(bm_hp, hx + sgn * (hs * 0.52), hy, hz - 0.12, hz + 0.12, 0.24, hs + 0.45, mat_index=2, uv_lay=uv_hp)
        _add_closed_box(bm_hp, hx, hy + sgn * (hs * 0.52), hz - 0.12, hz + 0.12, hs + 0.02, 0.24, mat_index=2, uv_lay=uv_hp)
    _add_closed_beam_p0p1(
        bm_hp,
        Vector((hx + 1.8, hy - hs * 0.58, lay.Z_FORTRESS_RIGHT_DECK + 0.05)),
        Vector((hx + 1.8, hy - hs * 0.52, hz - 0.15)),
        0.95, 0.28, mat_index=2, uv_lay=uv_hp,
    )
    _finalize_bm_object(
        ctx.scene, "GAB_helipad_deck", bm_hp,
        [ctx.mats["helipad_h"], ctx.mats["bunker_concrete"], ctx.mats["dark_armor"]], parent=parent_bunker,
    )

    # 5. THÁP RADA CHỈ HUY TÔNG XÁM CHÌ CHIẾN TRẬN, CHẢO PARABOL Ø 14,0 M & 3 GIÀN ĂNG-TEN (`GAB_radar_pedestal` — 2-manifold, 0 đâm xuyên!)
    rtx, rty = lay.RADAR_TOWER_XY
    bm_rp = bmesh.new()
    uv_rp = bm_rp.loops.layers.uv.new("UVMap")
    zp_base = lay.Z_CORE_TOP + 0.26
    z_tier1 = zp_base + 5.15
    z_tier2 = lay.Z_RADAR_PEDESTAL_TOP + 1.15
    _add_closed_box(bm_rp, rtx, rty, zp_base, z_tier1, 8.20, 7.20, top_scale=(0.88, 0.88), mat_index=0, uv_lay=uv_rp, uv_scale=0.16)
    for sx_p in (-1.0, 1.0):
        for sy_p in (-1.0, 1.0):
            _add_closed_box(bm_rp, rtx + sx_p * 3.75, rty + sy_p * 3.25, zp_base + 0.04, z_tier1 - 0.02, 0.65, 0.65, mat_index=1, uv_lay=uv_rp)
    _add_closed_box(bm_rp, rtx, rty + 0.2, z_tier1 + 0.01, z_tier1 + 0.32, 8.15, 7.10, mat_index=1, uv_lay=uv_rp)
    _add_closed_box(bm_rp, rtx, rty - 3.42, zp_base + 2.15, zp_base + 3.85, 1.85, 0.22, mat_index=3, uv_lay=uv_rp)
    _add_closed_box(bm_rp, rtx, rty + 0.65, z_tier1 + 0.34, z_tier2, 5.05, 4.80, top_scale=(0.78, 0.82), mat_index=0, uv_lay=uv_rp, uv_scale=0.18)
    # Buồng đối trọng nằm gọn phía SAU lưng chảo (+Y >= rty + 2.4) để 0% chạm mặt lõm của chảo!
    _add_closed_box(bm_rp, rtx + 0.4, rty + 2.6, z_tier2 + 0.02, z_tier2 + 3.60, 4.20, 4.40, top_scale=(1.08, 1.05), mat_index=1, uv_lay=uv_rp, uv_scale=0.18)
    # Càng nâng nối sát bầu trục xoay mặt lưng chảo Rada (khe vi mô 5 cm để BVHTree.overlap == 0 mà mắt nhìn khít liền 100%!)
    dish_fwd_ref = Vector((0.36, -0.85, 0.38)).normalized()
    p_hub_end = Vector(lay.RADAR_DISH_CENTER) + dish_fwd_ref * (-0.35 * 2.35 - 0.28 - 1.02)
    _add_closed_beam_p0p1(
        bm_rp, Vector((rtx, rty + 0.45, z_tier2 - 0.4)), p_hub_end - Vector((0.0, 0.0, 0.12)),
        0.96, 0.92, mat_index=1, uv_lay=uv_rp,
    )
    _add_closed_tube_segment(bm_rp, Vector((rtx - 2.45, rty + 0.65, z_tier1 + 2.5)), Vector((rtx + 2.45, rty + 0.65, z_tier1 + 2.5)), 0.95, sides=12, mat_index=1, uv_lay=uv_rp)
    _add_closed_box(bm_rp, rtx + 2.45, rty - 3.45, zp_base + 0.1, z_tier1 - 0.05, 0.52, 0.28, mat_index=2, uv_lay=uv_rp)
    _finalize_bm_object(
        ctx.scene, "GAB_radar_pedestal", bm_rp,
        [ctx.mats["concrete_dark"], ctx.mats["dark_armor"], ctx.mats["rusted_steel"], ctx.mats["armor_rib"]], parent=parent_radar,
    )

    # Chảo Rada Parabol Khổng Lồ Ø 13,8 m (`GAB_radar_dish`) + Cụm 4 chân giằng & `GAB_radar_feed_horn`
    dc = Vector(lay.RADAR_DISH_CENTER)
    dish_r = lay.RADAR_DISH_DIAM * 0.5  # 6.90 m
    dish_depth = 2.35
    # Hướng trục chảo 3/4 về phía trước – trái (az = -118° hay vector hướng nhìn từ tâm chảo ra ngoài: (+0.38, -0.84, +0.38))
    dish_fwd = Vector((0.36, -0.85, 0.38)).normalized()
    dish_right = dish_fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    dish_up = dish_right.cross(dish_fwd).normalized()

    bm_ds = bmesh.new()
    uv_ds = bm_ds.loops.layers.uv.new("UVMap")
    n_az = 32
    n_rad = 6
    thick_d = 0.28
    # Tạo vỏ chảo parabol có độ dày thật kín 2-manifold: dựng từ vòng r_min = 0.45 m tới r_max = 6.90 m rồi đóng nắp tâm!
    r_vals = [0.42 + (dish_r - 0.42) * (kr / float(n_rad)) for kr in range(n_rad + 1)]
    front_rings = []
    back_rings = []
    for rr in r_vals:
        u_r = rr / dish_r
        z_par = dish_depth * (u_r * u_r - 0.35)
        rf, rb = [], []
        for ka in range(n_az):
            ang = 2.0 * math.pi * ka / n_az
            ca, sa = math.cos(ang), math.sin(ang)
            pf = dc + dish_right * (rr * ca) + dish_up * (rr * sa) + dish_fwd * z_par
            pb = pf - dish_fwd * thick_d
            rf.append(bm_ds.verts.new(pf))
            rb.append(bm_ds.verts.new(pb))
        front_rings.append(rf)
        back_rings.append(rb)

    # Nắp tâm trước & sau + mặt lõm trước + mặt lồi sau + vành mép ngoài = 100% 2-manifold!
    p_cf = dc + dish_fwd * (-0.35 * dish_depth)
    p_cb = p_cf - dish_fwd * thick_d
    v_cf = bm_ds.verts.new(p_cf)
    v_cb = bm_ds.verts.new(p_cb)

    def set_dish_uv(f_d: bmesh.types.BMFace, m_i: int) -> None:
        f_d.material_index = m_i
        for lp in f_d.loops:
            rel = lp.vert.co - dc
            u_d = 0.5 + rel.dot(dish_right) / (2.05 * dish_r)
            v_d = 0.5 + rel.dot(dish_up) / (2.05 * dish_r)
            lp[uv_ds].uv = (u_d, v_d)

    for ka in range(n_az):
        kan = (ka + 1) % n_az
        set_dish_uv(bm_ds.faces.new([v_cf, front_rings[0][ka], front_rings[0][kan]]), 0)
        set_dish_uv(bm_ds.faces.new([v_cb, back_rings[0][kan], back_rings[0][ka]]), 1)
        for kr in range(n_rad):
            set_dish_uv(bm_ds.faces.new([front_rings[kr][ka], front_rings[kr + 1][ka], front_rings[kr + 1][kan], front_rings[kr][kan]]), 0)
            set_dish_uv(bm_ds.faces.new([back_rings[kr][kan], back_rings[kr + 1][kan], back_rings[kr + 1][ka], back_rings[kr][ka]]), 1)
        # Vành ngoài dày sắc nét
        set_dish_uv(bm_ds.faces.new([front_rings[-1][ka], back_rings[-1][ka], back_rings[-1][kan], front_rings[-1][kan]]), 1)

    # Bầu khớp xoay trung tâm sau lưng chảo + Gân thép xuyên tâm UỐN CONG PARABOL 4 ĐOẠN bám sát vỏ sau (0% lơ lửng, 0% đâm xuyên!)
    _add_closed_tube_segment(bm_ds, p_cb - dish_fwd * 0.02, p_cb - dish_fwd * 0.62, 0.92, sides=14, r1=0.76, mat_index=1, uv_lay=uv_ds)
    rib_rs = [0.72, 2.25, 3.85, 5.35, dish_r * 0.94]
    for k_rib in range(16):
        ang_r = 2.0 * math.pi * k_rib / 16.0
        ca_r, sa_r = math.cos(ang_r), math.sin(ang_r)
        for kr_s in range(len(rib_rs) - 1):
            r_a, r_b = rib_rs[kr_s], rib_rs[kr_s + 1]
            pa_r = dc + dish_right * (r_a * ca_r) + dish_up * (r_a * sa_r) + dish_fwd * (dish_depth * ((r_a / dish_r) ** 2 - 0.35) - thick_d - 0.08)
            pb_r = dc + dish_right * (r_b * ca_r) + dish_up * (r_b * sa_r) + dish_fwd * (dish_depth * ((r_b / dish_r) ** 2 - 0.35) - thick_d - 0.08)
            _add_closed_beam_p0p1(bm_ds, pa_r, pb_r, 0.13, 0.18, mat_index=2, uv_lay=uv_ds)
    for r_ring_b in (dish_r * 0.45, dish_r * 0.82):
        zb_ring = dish_depth * ((r_ring_b / dish_r) ** 2 - 0.35) - thick_d - 0.09
        for ka in range(24):
            a0, a1 = 2 * math.pi * ka / 24.0, 2 * math.pi * (ka + 1) / 24.0
            p0_b = dc + dish_right * (r_ring_b * math.cos(a0)) + dish_up * (r_ring_b * math.sin(a0)) + dish_fwd * zb_ring
            p1_b = dc + dish_right * (r_ring_b * math.cos(a1)) + dish_up * (r_ring_b * math.sin(a1)) + dish_fwd * zb_ring
            _add_closed_tube_segment(bm_ds, p0_b, p1_b, 0.09, sides=6, mat_index=2, uv_lay=uv_ds)

    _finalize_bm_object(ctx.scene, "GAB_radar_dish", bm_ds, [ctx.mats["radar_dish"], ctx.mats["dark_armor"], ctx.mats["armor_rib"]], parent=parent_radar)

    # Đầu thu sóng trung tâm gọn thanh mảnh & 4 chân giằng mắt cáo chữ A bám khít lòng chảo (`GAB_radar_feed_horn`)
    bm_fh = bmesh.new()
    uv_fh = bm_fh.loops.layers.uv.new("UVMap")
    p_focus = dc + dish_fwd * 4.25
    _add_closed_tube_segment(bm_fh, p_cf + dish_fwd * 0.02, p_cf + dish_fwd * 1.25, 0.36, sides=10, r1=0.20, mat_index=0, uv_lay=uv_fh)
    _add_closed_tube_segment(bm_fh, p_focus - dish_fwd * 0.55, p_focus + dish_fwd * 0.28, 0.32, sides=10, r1=0.16, mat_index=1, uv_lay=uv_fh)
    for k_leg in range(4):
        ang = math.radians(45.0 + 90.0 * k_leg)
        r_m = dish_r * 0.72
        z_m = dish_depth * ((r_m / dish_r) ** 2 - 0.35) + 0.02
        p_foot = dc + dish_right * (r_m * math.cos(ang)) + dish_up * (r_m * math.sin(ang)) + dish_fwd * z_m
        _add_closed_tube_segment(bm_fh, p_foot, p_focus - dish_fwd * 0.12, 0.085, sides=6, mat_index=1, uv_lay=uv_fh)
    _finalize_bm_object(ctx.scene, "GAB_radar_feed_horn", bm_fh, [ctx.mats["dark_armor"], ctx.mats["armor_rib"]], parent=parent_radar)

    # Ba cột giàn ăng-ten viễn thông mắt cáo (`GAB_antenna_mast_0..2_grp`)
    z_top_counter = z_tier2 + 3.64
    mast_specs = [
        (rtx + 0.5, rty + 3.8, z_top_counter, lay.Z_ANTENNA_APEX, 0.40, 6, 1),
        (rtx + 2.0, rty + 3.0, z_top_counter, lay.Z_ANTENNA_APEX - 2.3, 0.34, 5, 1),
        (acx + 5.2, acy + 3.2, lay.Z_CORE_TOP + 0.12, lay.Z_CORE_TOP + 11.2, 0.62, 8, 3),
    ]
    for idx, (mx, my, mz0, mz1, mhw, n_tr, n_dr) in enumerate(mast_specs):
        grp_empty = bpy.data.objects.new(f"GAB_antenna_mast_{idx}_grp", None)
        grp_empty.empty_display_size = 0.5
        grp_empty.location = (0.0, 0.0, 0.0)
        ctx.scene.collection.objects.link(grp_empty)
        kit.parent_keep_local(grp_empty, parent_radar)

        bm_m = bmesh.new()
        uv_m = bm_m.loops.layers.uv.new("UVMap")
        # 4 cột góc thuôn nhẹ + giằng ngang + giằng chéo + kim thu đỉnh + trống phát sóng vi ba
        for sx_i in (-1.0, 1.0):
            for sy_i in (-1.0, 1.0):
                _add_closed_tube_segment(
                    bm_m,
                    Vector((mx + sx_i * mhw, my + sy_i * mhw, mz0)),
                    Vector((mx + sx_i * mhw * 0.45, my + sy_i * mhw * 0.45, mz1 - 1.8)),
                    0.065, sides=6, r1=0.04, mat_index=0, uv_lay=uv_m,
                )
        for kt in range(n_tr):
            u0, u1 = kt / float(n_tr), (kt + 1) / float(n_tr)
            zt0 = mz0 + (mz1 - 1.8 - mz0) * u0
            zt1 = mz0 + (mz1 - 1.8 - mz0) * u1
            hw0 = mhw * (1.0 - 0.55 * u0)
            hw1 = mhw * (1.0 - 0.55 * u1)
            for sgn in (-1.0, 1.0):
                _add_closed_tube_segment(bm_m, Vector((mx - hw1, my + sgn * hw1, zt1)), Vector((mx + hw1, my + sgn * hw1, zt1)), 0.04, sides=5, mat_index=0, uv_lay=uv_m)
                _add_closed_tube_segment(bm_m, Vector((mx + sgn * hw1, my - hw1, zt1)), Vector((mx + sgn * hw1, my + hw1, zt1)), 0.04, sides=5, mat_index=0, uv_lay=uv_m)
                _add_closed_tube_segment(bm_m, Vector((mx - hw0, my + sgn * hw0, zt0)), Vector((mx + hw1, my + sgn * hw1, zt1)), 0.035, sides=5, mat_index=0, uv_lay=uv_m)
        # Chữ thập khóa đỉnh tháp giữ chân kim thu sét trung tâm (0% lơ lửng!) + Kim mảnh trên đỉnh
        hw_top = mhw * 0.45
        _add_closed_tube_segment(bm_m, Vector((mx - hw_top, my - hw_top, mz1 - 1.82)), Vector((mx + hw_top, my + hw_top, mz1 - 1.82)), 0.04, sides=5, mat_index=0, uv_lay=uv_m)
        _add_closed_tube_segment(bm_m, Vector((mx - hw_top, my + hw_top, mz1 - 1.82)), Vector((mx + hw_top, my - hw_top, mz1 - 1.82)), 0.04, sides=5, mat_index=0, uv_lay=uv_m)
        _add_closed_tube_segment(bm_m, Vector((mx, my, mz1 - 1.85)), Vector((mx, my, mz1)), 0.045, sides=6, r1=0.015, mat_index=0, uv_lay=uv_m)
        # Trống phát sóng vi ba tròn gắn gá thép bám khít vào cột tháp thuôn (0 lơ lửng!)
        for kd in range(n_dr):
            zd_i = mz0 + (mz1 - 2.6 - mz0) * (0.42 + 0.24 * kd)
            u_d = (zd_i - mz0) / max(0.5, (mz1 - 1.8 - mz0))
            hw_d = mhw * (1.0 - 0.55 * min(1.0, max(0.0, u_d)))
            _add_closed_beam_p0p1(
                bm_m, Vector((mx, my - hw_d * 0.5, zd_i)), Vector((mx + hw_d + 0.28, my - hw_d * 0.35, zd_i)),
                0.10, 0.10, mat_index=0, uv_lay=uv_m,
            )
            _add_closed_tube_segment(
                bm_m, Vector((mx + hw_d + 0.22, my - hw_d * 0.32, zd_i)), Vector((mx + hw_d + 0.72, my - hw_d * 0.52, zd_i)),
                0.42, sides=10, mat_index=1, uv_lay=uv_m,
            )
        _finalize_bm_object(ctx.scene, f"GAB_antenna_mast_{idx}_mesh", bm_m, [ctx.mats["dark_armor"], ctx.mats["radar_dish"]], parent=grp_empty)

    # 6. HAI TUA-BIN ĐIỆN GIÓ 3 CÁNH CAO VÚT CÁNH PHẢI (`GAB_turbine_tower_1`, `GAB_turbine_tower_2` — 100% 2-manifold!)
    rot_axis = Vector((0.62, -0.78, 0.0)).normalized()
    rot_tan = Vector((0.78, 0.62, 0.0)).normalized()
    rot_up = Vector((0.0, 0.0, 1.0))

    for t_idx, (t_base, hub_z, bl_r) in enumerate(
        [
            (lay.TURBINE_1_BASE, lay.TURBINE_1_HUB_Z, lay.TURBINE_1_BLADE_R),
            (lay.TURBINE_2_BASE, lay.TURBINE_2_HUB_Z, lay.TURBINE_2_BLADE_R),
        ],
        start=1,
    ):
        tx, ty, tz = t_base
        bm_tb = bmesh.new()
        uv_tb = bm_tb.loops.layers.uv.new("UVMap")
        zb_t = tz + 0.015

        # Bệ móng bê tông tròn + Thân cột thép ống côn tròn cao vút (UV dọc để hiện đai gỉ nâu ngang thân!)
        ped_rings = []
        for zz, rr in [(zb_t, 1.85), (zb_t + 0.85, 1.65)]:
            ped_rings.append([(tx + rr * math.cos(2 * math.pi * k / 16), ty + rr * math.sin(2 * math.pi * k / 16), zz) for k in range(16)])
        _add_closed_loft(bm_tb, ped_rings, mat_index=1, uv_lay=uv_tb, uv_scale=0.22)

        tower_rings = []
        n_tz = 8
        for kt in range(n_tz + 1):
            u_t = kt / float(n_tz)
            zz = (zb_t + 0.86) + (hub_z - 0.65 - (zb_t + 0.86)) * u_t
            rr = 1.12 * (1.0 - 0.46 * u_t)
            tower_rings.append([(tx + rr * math.cos(2 * math.pi * k / 16), ty + rr * math.sin(2 * math.pi * k / 16), zz) for k in range(16)])
        f_tw = _add_closed_loft(bm_tb, tower_rings, mat_index=0, uv_lay=uv_tb, uv_scale=0.14)
        for f in f_tw[1:-1]:
            for lp in f.loops:
                ang_u = (math.atan2(lp.vert.co.y - ty, lp.vert.co.x - tx) + math.pi) / (2.0 * math.pi)
                v_h = (lp.vert.co.z - zb_t) / max(1.0, hub_z - zb_t)
                lp[uv_tb].uv = (ang_u, np.clip(v_h, 0.01, 0.99))

        # Vỏ buồng máy phát điện khí động học vát cạnh có tản nhiệt đuôi + cột đo gió đỉnh (A6!)
        nac_c = Vector((tx, ty, hub_z))
        nac_yaw = math.atan2(rot_axis.y, rot_axis.x)
        _add_closed_box(
            bm_tb, nac_c.x - rot_axis.x * 0.72, nac_c.y - rot_axis.y * 0.72,
            hub_z - 0.62, hub_z + 0.92, 3.65, 1.68,
            yaw_rad=nac_yaw, top_scale=(0.88, 0.82), mat_index=0, uv_lay=uv_tb, uv_scale=0.22,
        )
        # Cột đo gió anemometer mảnh trên lưng buồng máy
        _add_closed_tube_segment(
            bm_tb, nac_c - rot_axis * 1.55 + Vector((0, 0, 0.94)), nac_c - rot_axis * 1.55 + Vector((0, 0, 1.95)),
            0.035, sides=6, r1=0.02, mat_index=1, uv_lay=uv_tb,
        )
        p_hub = nac_c + rot_axis * 1.48
        _add_closed_tube_segment(bm_tb, nac_c + rot_axis * 1.12, nac_c + rot_axis * 2.28, 0.74, sides=12, r1=0.14, mat_index=0, uv_lay=uv_tb)

        for b_deg in (92.0, 212.0, 332.0):
            br = math.radians(b_deg)
            b_dir = rot_tan * math.cos(br) + rot_up * math.sin(br)
            b_chord = (-rot_tan * math.sin(br) + rot_up * math.cos(br))
            # Cánh khí động học 4 tiết diện thuôn nhọn từ gốc cánh tới đầu mút cánh
            bl_rings = []
            for u_b, w_c, th_c in [(0.08, 0.36, 0.18), (0.28, 0.62, 0.20), (0.68, 0.38, 0.11), (1.00, 0.10, 0.04)]:
                pc = p_hub + b_dir * (bl_r * u_b)
                pts_sec = [
                    pc - b_chord * (w_c * 0.35) - rot_axis * (th_c * 0.5),
                    pc + b_chord * (w_c * 0.65) - rot_axis * (th_c * 0.4),
                    pc + b_chord * (w_c * 0.65) + rot_axis * (th_c * 0.4),
                    pc - b_chord * (w_c * 0.35) + rot_axis * (th_c * 0.5),
                ]
                bl_rings.append([(p.x, p.y, p.z) for p in pts_sec])
            _add_closed_loft(bm_tb, bl_rings, mat_index=0, uv_lay=uv_tb, uv_scale=0.18)

        _finalize_bm_object(ctx.scene, f"GAB_turbine_tower_{t_idx}", bm_tb, [ctx.mats["turbine_white"], ctx.mats["bunker_concrete"]], parent=parent_radar)
