"""
Bộ hàm dựng Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh
(Wave 4 — E8-A `singularity-grey-ash-buffer`, `project_id: 1932`)
— dùng chung cho BẢN THẬT (`monuments/assemble_singularity_grey_ash_buffer.py`)
và BẢN CƠ KHÍ (`clockwork/singularity_grey_ash_buffer_mechanism_parts.py`).

Nguồn chuẩn 1:1:
  - `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e8_post_apoc_america_khu9_real_hero.jpg`
  - `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e8_post_apoc_america_khu9_clockwork_hero.jpg`
  - `E:\\Akunarch\\docs\\p_all\\wave4_design.md` (mục E8-A)

Hệ trục thế giới Blender (Z-up, đơn vị mét, khớp `PreviewCam` nhìn từ `(+6.8, -7.6, +4.4)`):
  - Khối đất cắt lớp: `70 × 70 m` (`X ∈ [-35, +35]`, `Y ∈ [-35, +35]`), đáy `z = 0,0 m`, cao nguyên `z = 14,0..15,2 m`.
  - `(-35, -35)`: góc trái (khung nhà bê tông cốt thép 4 tầng đổ nát; mặt cắt `y = -35` lộ `g_L1/g_L2`).
  - `(+35, -35)`: mũi tiền cảnh dưới cùng gần camera nhất (vùng trũng nhà nhỏ; mặt cắt cơ khí lộ chồng bánh nằm `g_F1..F3` + bánh đà + 3 ống đồng).
  - `(+35, +35)`: góc phải (2 tua-bin gió trên cao nguyên phải; mặt cắt `x = +35` lộ `g_R1/g_R2`).
  - Hai tuyến Cầu treo đỏ (`x = -9,2 m`) và Cầu cạn đường sắt 5 trụ (`x = +15,8 m`) chạy SONG SONG dọc trục `+Y` (từ gần rìa cắt tiền cảnh `y = -33..-30` vắt chéo lên-phải trên màn hình đâm thẳng góc 90° vào công sự Khu 9), kẹp giữa là hẻm núi sông khô phân tầng bậc đá sâu (`x ≈ -1..+3 m`) đổ ra sát rìa cắt trước-trái `y = -35`.
  - Hai cửa hầm sọc vàng-đen cảnh báo (kèm biển trống `GAB_tunnel_sign_blank`) mở thẳng về `-Y` hướng ra cầu cạn tiền cảnh & camera.
  - Đỉnh ăng-ten trên tháp ra-đa đạt `z = 52,0 m`.

Chống spoil / khoá Tác giả (Ruling, L2, L4):
  - Tuyệt đối KHÔNG nhân vật, KHÔNG logo, KHÔNG tên công trình thật.
  - Biển tên trên cửa hầm đường sắt (`GAB_tunnel_sign_blank`) ĐỂ TRỐNG HOÀN TOÀN (0 chữ, 0 số, 0 ký tự).
  - Sân trực thăng chỉ vẽ vòng tròn chuẩn tâm hình học (0 chữ H).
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

PROJECT_DIR = Path(r"E:\Akunarch\projects\singularity-grey-ash-buffer")
PARTS_DIR = PROJECT_DIR / "parts"

# ---------------- mốc kích thước chuẩn E8-A (m) ----------------
HALF_SPAN = 35.0               # 70 × 70 m
Z_BASE_BOT = 0.0
Z_RIVER_FLOOR = 4.2            # lòng sông khô nứt sâu
Z_LOWER_BASIN = 5.6            # vùng trũng tiền cảnh dưới cầu cạn đường sắt
Z_PLATEAU = 14.0               # cao nguyên đô thị trái & rìa cắt lớp dày 14 m
Z_FORTRESS_DECK = 22.5         # mặt sàn pháo đài Khu 9 (z = 14 -> 22.5)
Z_CORE_TOP = 34.5              # đỉnh khối bọc thép trung tâm 24 × 18 × 12 m
Z_RADAR_PIVOT = 41.2           # tâm xoay mâm chảo ra-đa
Z_APEX_ANTENNA = 52.0          # đỉnh ăng-ten cao nhất (z = 52.0 m)

# Hướng nhìn chuẩn PreviewCam (+6.8, -7.6, +4.4): mặt `-Y` xoay yaw_cam sẽ nhìn thẳng vào camera
CAM_YAW = math.atan2(6.8, 7.6)  # +0.7299 rad (+41.82 deg): local -Y -> (+0.6668, -0.7452, 0)

# Tuyến cầu cạn đường sắt 5 trụ chạy song song trục +Y từ tiền cảnh đâm thẳng góc 90° vào cửa hầm trên Khu 9
RAIL_START_XY = (15.8, -30.5)
RAIL_PORTAL_XY = (15.8, 3.5)
_rdx = RAIL_PORTAL_XY[0] - RAIL_START_XY[0]
_rdy = RAIL_PORTAL_XY[1] - RAIL_START_XY[1]
RAIL_SPAN_LEN = math.hypot(_rdx, _rdy)  # 34.0 m
RAIL_DIR = (0.0, 1.0, 0.0)
RAIL_YAW = math.pi * 0.5                # local +X dọc ray (+Y thế giới), local -Y hướng thẳng ra +X tiền cảnh!
Z_RAIL_DECK = 15.20

# Tâm tháp Ra-đa Khu 9
RADAR_TOWER_XY = (5.2, 17.0)

# Tâm 2 tua-bin gió trên cao nguyên phải (trục rô-to [0.6, -0.8, 0.0] vuông góc tuyệt đối với [0, 0, 1])
TURBINE_AXIS = (0.6, -0.8, 0.0)
TURBINE_1_BASE = (23.8, 19.5, 14.6)
TURBINE_1_HUB_Z = 38.8
TURBINE_2_BASE = (28.5, 8.2, 14.6)
TURBINE_2_HUB_Z = 35.6
TURBINE_BLADE_LEN = 7.0  # sải cánh Ø 14 m (bán kính 7 m)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict


# ---------------- vật liệu PBR thủ tục (0 MB VRAM GPU) ----------------

def _build_stratified_cutaway_material() -> bpy.types.Material:
    """Đất đá trầm tích cắt lớp dày 14 m tương phản cao cho 4 vách địa chất quanh khối 70 × 70 m."""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "rock_face_03"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    warp = 0.028 * np.sin(xx * 13.0) + 0.015 * np.cos(xx * 33.0)
    # Tầng trầm tích sắc nét sáng-tối đan xen như mặt cắt sa bàn địa chất `real_hero.jpg`
    s_major = np.sin((yy + warp) * 38.0)
    s_minor = np.cos((yy + warp * 1.5) * 92.0)
    s_fine = np.sin((yy - warp * 0.8) * 168.0)
    strata = 0.58 * s_major + 0.28 * s_minor + 0.14 * s_fine
    band_light = np.clip(0.5 + 0.65 * strata, 0.0, 1.0)[:, :, None]
    seam_dark = (np.abs(np.sin((yy + warp) * 19.0)) < 0.11).astype(np.float32)[:, :, None]

    luma = np.mean(diff, axis=2, keepdims=True)
    sand_light = np.array([0.62, 0.53, 0.41], dtype=np.float32)[None, None, :]
    ochre_mid = np.array([0.38, 0.31, 0.23], dtype=np.float32)[None, None, :]
    shale_seam = np.array([0.14, 0.12, 0.10], dtype=np.float32)[None, None, :]

    base_mix = ochre_mid * (1.0 - band_light) + sand_light * band_light
    albedo = np.clip((base_mix * (1.0 - 0.72 * seam_dark) + shale_seam * (0.72 * seam_dark)) * (0.70 + 0.58 * luma), 0.05, 0.92)
    r_out = np.clip(0.70 + 0.22 * rgh - 0.08 * band_light, 0.42, 0.96)
    orm_out = np.concatenate([np.clip(0.68 + 0.32 * luma - 0.22 * seam_dark, 0.20, 1.0), r_out, np.zeros_like(r_out)], axis=2)

    c_i = kit.save_np_img(albedo, kit.BAKED_DIR / "gab_cutaway_col.jpg", is_data=False)
    o_i = kit.save_np_img(orm_out, kit.BAKED_DIR / "gab_cutaway_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor, kit.BAKED_DIR / "gab_cutaway_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material("GAB_cutaway_earth", c_i, o_i, n_i, normal_strength=1.35)


def _build_cracked_riverbed_material() -> bpy.types.Material:
    """Bùn cát vàng đất khô nứt nẻ dưới đáy hẻm núi sông cạn."""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "cliff_side"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    g1 = np.abs(np.sin(xx * 26.0 + 1.8 * np.sin(yy * 18.0)))
    g2 = np.abs(np.sin(yy * 29.0 + 1.6 * np.cos(xx * 22.0)))
    crack = ((g1 < 0.09) | (g2 < 0.08)).astype(np.float32)[:, :, None]
    luma = np.mean(diff, axis=2, keepdims=True)
    mud = np.array([0.64, 0.51, 0.35], dtype=np.float32)[None, None, :] * (0.78 + 0.42 * luma)
    fissure = np.array([0.16, 0.11, 0.07], dtype=np.float32)[None, None, :]
    albedo = np.clip(mud * (1.0 - crack) + fissure * crack, 0.05, 0.92)
    r_out = np.clip(0.76 + 0.16 * rgh, 0.52, 0.98)
    orm_out = np.concatenate([np.clip(0.94 - 0.52 * crack, 0.25, 1.0), r_out, np.zeros_like(r_out)], axis=2)

    c_i = kit.save_np_img(albedo, kit.BAKED_DIR / "gab_mud_col.jpg", is_data=False)
    o_i = kit.save_np_img(orm_out, kit.BAKED_DIR / "gab_mud_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor, kit.BAKED_DIR / "gab_mud_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material("GAB_cracked_mud", c_i, o_i, n_i, normal_strength=1.15)


def _build_hazard_stripe_material() -> bpy.types.Material:
    """Vật liệu sọc chéo vàng-đen cảnh báo công nghiệp rực nét cho 2 cổng hầm Khu 9 (0 chữ)."""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "metal_plate_02"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    stripe = (((xx + yy) * 8.0) % 1.0 < 0.52).astype(np.float32)[:, :, None]
    grime = 0.80 + 0.22 * np.mean(diff, axis=2, keepdims=True)
    yellow = np.array([0.94, 0.72, 0.10], dtype=np.float32)[None, None, :]
    black = np.array([0.08, 0.08, 0.09], dtype=np.float32)[None, None, :]
    albedo = np.clip((yellow * stripe + black * (1.0 - stripe)) * grime, 0.04, 0.96)
    r_out = np.clip(0.46 + 0.28 * rgh, 0.26, 0.82)
    orm_out = np.concatenate([np.full_like(r_out, 0.94), r_out, np.full_like(r_out, 0.22)], axis=2)

    c_i = kit.save_np_img(albedo, kit.BAKED_DIR / "gab_hazard_col.jpg", is_data=False)
    o_i = kit.save_np_img(orm_out, kit.BAKED_DIR / "gab_hazard_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor, kit.BAKED_DIR / "gab_hazard_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material("GAB_hazard_stripes", c_i, o_i, n_i, normal_strength=0.60)


def _build_helipad_deck_material() -> bpy.types.Material:
    """Mặt đáp trực thăng nhựa đường xám kẻ vòng tròn chuẩn tâm hình học (0 chữ/số)."""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "old_stone_wall_02"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    px = (xx - 0.5) * 2.0
    py = (yy - 0.5) * 2.0
    rr = np.hypot(px, py)
    ring_outer = (rr >= 0.66) & (rr <= 0.74)
    ring_inner = (rr >= 0.28) & (rr <= 0.34)
    ticks = ((np.abs(px) < 0.04) & (rr >= 0.42) & (rr <= 0.62)) | ((np.abs(py) < 0.04) & (rr >= 0.42) & (rr <= 0.62))
    paint = (ring_outer | ring_inner | ticks).astype(np.float32)[:, :, None]
    luma = np.mean(diff, axis=2, keepdims=True)
    asphalt = np.array([0.22, 0.24, 0.26], dtype=np.float32)[None, None, :] * (0.80 + 0.36 * luma)
    mark_col = np.array([0.92, 0.78, 0.24], dtype=np.float32)[None, None, :] * (0.86 + 0.18 * luma)
    albedo = np.clip(asphalt * (1.0 - paint) + mark_col * paint, 0.06, 0.95)
    r_out = np.clip(0.64 + 0.20 * rgh - 0.14 * paint, 0.34, 0.92)
    orm_out = np.concatenate([np.full_like(r_out, 0.95), r_out, np.zeros_like(r_out)], axis=2)

    c_i = kit.save_np_img(albedo, kit.BAKED_DIR / "gab_helipad_col.jpg", is_data=False)
    o_i = kit.save_np_img(orm_out, kit.BAKED_DIR / "gab_helipad_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor, kit.BAKED_DIR / "gab_helipad_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material("GAB_helipad_surface", c_i, o_i, n_i, normal_strength=0.55)


def _build_observatory_glass_material(
    name: str = "GAB_dome_glass",
    tint_rgb=(0.50, 0.70, 0.80),
    alpha: float = 0.42,
) -> bpy.types.Material:
    """Vật liệu kính vòm quan sát trong suốt thật chuẩn glTF BLENDED (có baseColorTexture PBR)."""
    res = 256
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    grad = 0.86 + 0.14 * np.cos((yy - 0.5) * math.pi)
    col = np.clip(np.array(tint_rgb, dtype=np.float32)[None, None, :] * grad[:, :, None], 0.08, 0.96)
    rgba = np.dstack([col, np.full((res, res), alpha, dtype=np.float32)])
    orm = np.dstack([
        np.full((res, res), 0.98, dtype=np.float32),
        np.full((res, res), 0.12, dtype=np.float32),
        np.full((res, res), 0.16, dtype=np.float32),
    ])
    nor = np.dstack([
        np.full((res, res), 0.5, dtype=np.float32),
        np.full((res, res), 0.5, dtype=np.float32),
        np.ones((res, res), dtype=np.float32),
    ])
    c_i = kit.save_np_img(rgba, kit.BAKED_DIR / f"{name.lower()}_col.png", is_data=False)
    o_i = kit.save_np_img(orm, kit.BAKED_DIR / f"{name.lower()}_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor, kit.BAKED_DIR / f"{name.lower()}_nor.jpg", is_data=True)
    mat = kit.make_principled_gltf_material(name, c_i, o_i, n_i, normal_strength=0.15)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    tex_col = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image == c_i), None)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.inputs["Alpha"].default_value = alpha
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.58
        if tex_col is not None and "Alpha" in tex_col.outputs:
            nt.links.new(tex_col.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "cutaway_earth": _build_stratified_cutaway_material(),
        "cracked_mud": _build_cracked_riverbed_material(),
        "ash_ground": ph(
            "GAB_ash_ground", "old_stone_wall_02",
            base_override_linear=(0.54, 0.51, 0.46), contrast=1.22, ao_strength=0.46, rough_scale=0.86,
        ),
        "canyon_rock": ph(
            "GAB_canyon_rock", "cliff_side",
            base_override_linear=(0.54, 0.44, 0.33), contrast=1.32, ao_strength=0.52, rough_scale=0.86, normal_strength=1.30,
        ),
        "bunker_concrete": ph(
            "GAB_bunker_concrete", "large_sandstone_blocks_01",
            base_override_linear=(0.58, 0.56, 0.51), contrast=1.24, ao_strength=0.46, rough_scale=0.78,
        ),
        "concrete_dark": ph(
            "GAB_concrete_dark", "castle_wall_slates",
            base_override_linear=(0.38, 0.38, 0.39), contrast=1.24, ao_strength=0.48, rough_scale=0.78,
        ),
        # Nâng sáng thép bọc giáp Khu 9 (metallic vừa phải 0.36–0.42 để không bị đen sRGB ~ 0.04 dưới đèn studio!)
        "armor_plate": ph(
            "GAB_armor_plate", "metal_plate_02",
            base_override_linear=(0.38, 0.41, 0.46), metallic=0.36, rough_scale=0.56, rough_bias=0.08, contrast=1.22,
        ),
        "armor_rib": ph(
            "GAB_armor_rib", "metal_plate_02",
            base_override_linear=(0.50, 0.52, 0.56), metallic=0.42, rough_scale=0.50, rough_bias=0.06, contrast=1.18,
        ),
        "hazard": _build_hazard_stripe_material(),
        "helipad": _build_helipad_deck_material(),
        "bridge_red": ph(
            "GAB_bridge_red", "metal_plate_02",
            base_override_linear=(0.56, 0.18, 0.11), metallic=0.46, rough_scale=0.54, rough_bias=0.06, contrast=1.20,
        ),
        "rusted_steel": ph(
            "GAB_rusted_steel", "metal_plate_02",
            base_override_linear=(0.36, 0.22, 0.15), metallic=0.52, rough_scale=0.62, contrast=1.22,
        ),
        "curtain_glass": ph(
            "GAB_curtain_glass", "metal_plate_02",
            base_override_linear=(0.32, 0.42, 0.50), metallic=0.38, rough_scale=0.28, rough_bias=0.04, contrast=1.16,
        ),
        "artdeco_stone": ph(
            "GAB_artdeco_stone", "large_sandstone_blocks_01",
            base_override_linear=(0.56, 0.53, 0.47), contrast=1.28, ao_strength=0.48, rough_scale=0.76,
        ),
        "dome_glass": _build_observatory_glass_material(),
        "turbine_white": ph(
            "GAB_turbine_white", "painted_plaster_wall",
            base_override_linear=(0.80, 0.78, 0.73), contrast=1.12, ao_strength=0.32, rough_scale=0.58,
        ),
        "radar_metal": ph(
            "GAB_radar_metal", "metal_plate_02",
            base_override_linear=(0.68, 0.66, 0.63), metallic=0.42, rough_scale=0.48, rough_bias=0.06, contrast=1.16,
        ),
        "train_loco": ph(
            "GAB_train_loco", "metal_plate_02",
            base_override_linear=(0.36, 0.39, 0.37), metallic=0.44, rough_scale=0.52, rough_bias=0.06, contrast=1.18,
        ),
        "train_boxcar": ph(
            "GAB_train_boxcar", "metal_plate_02",
            base_override_linear=(0.44, 0.34, 0.25), metallic=0.40, rough_scale=0.56, contrast=1.20,
        ),
        "dozer_yellow": ph(
            "GAB_dozer_yellow", "metal_plate_02",
            base_override_linear=(0.78, 0.58, 0.14), metallic=0.36, rough_scale=0.52, contrast=1.16,
        ),
        "brass": ph(
            "GAB_brass", "metal_plate_02",
            base_override_linear=(0.92, 0.70, 0.26), metallic=0.76, rough_scale=0.36, rough_bias=0.05, contrast=1.12,
        ),
        "tunnel_void": ph(
            "GAB_tunnel_void", "castle_wall_slates",
            base_override_linear=(0.03, 0.03, 0.035), contrast=1.05, rough_scale=0.94,
        ),
    }


# ---------------- tiện ích hình học & nạp sculpt TRELLIS (L8) ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    emp = kit.create_part_empty(ctx.scene, name)
    if parent is not None:
        emp.parent = parent
    return emp


def _link(ctx: Ctx, bm: bmesh.types.BMesh, name: str, mat, parent, uv_scale: float = 0.30, smooth: bool = False) -> bpy.types.Object:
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
    uv_scale: float = 0.28,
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


def sloped_bastion(
    ctx: Ctx,
    name: str,
    bot_size: tuple[float, float],
    top_size: tuple[float, float],
    z0: float,
    z1: float,
    loc_xy: tuple[float, float],
    mat,
    parent,
    rot_z: float = 0.0,
    bevel: float = 0.06,
) -> bpy.types.Object:
    """Khối bunker bê tông / thép vát dốc công sự chuẩn Khu 9."""
    bm = bmesh.new()
    bx, by = bot_size[0] * 0.5, bot_size[1] * 0.5
    tx, ty = top_size[0] * 0.5, top_size[1] * 0.5
    vb = [
        bm.verts.new((-bx, -by, z0)),
        bm.verts.new((bx, -by, z0)),
        bm.verts.new((bx, by, z0)),
        bm.verts.new((-bx, by, z0)),
    ]
    vt = [
        bm.verts.new((-tx, -ty, z1)),
        bm.verts.new((tx, -ty, z1)),
        bm.verts.new((tx, ty, z1)),
        bm.verts.new((-tx, ty, z1)),
    ]
    bm.faces.new([vb[3], vb[2], vb[1], vb[0]])
    bm.faces.new([vt[0], vt[1], vt[2], vt[3]])
    for i in range(4):
        inext = (i + 1) % 4
        bm.faces.new([vb[i], vb[inext], vt[inext], vt[i]])
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES")
    if rot_z:
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(rot_z, 3, "Z"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(loc_xy[0], loc_xy[1], 0.0), verts=bm.verts)
    return _link(ctx, bm, name, mat, parent, uv_scale=0.22)


def strut(
    ctx: Ctx,
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    radius: float,
    mat,
    parent,
    sides: int = 6,
) -> bpy.types.Object:
    return kit.add_curved_vein_polyline(ctx.scene, name, [p0, p1], radius, radius, mat, parent, sides=sides, uv_scale=0.45)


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
        rr = max(0.004, r)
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
    return _link(ctx, bm, name, mat, parent, uv_scale=0.35, smooth=smooth)


def find_sculpt_path(stem: str) -> Path | None:
    """Tìm file `.glb` nặn TRELLIS trong `projects/singularity-grey-ash-buffer/parts/`."""
    if not PARTS_DIR.is_dir():
        return None
    exact = PARTS_DIR / f"{stem}.glb"
    if exact.is_file():
        return exact
    matches = sorted(PARTS_DIR.glob(f"*{stem}*.glb"))
    return matches[0] if matches else None


def _brighten_imported_sculpt_materials(ob: bpy.types.Object, min_metallic_cap: float = 0.45) -> None:
    """Giữ texture PBR gốc từ TRELLIS nhưng kẹp metallic quá cao để chi tiết không bị tối đen dưới đèn preview."""
    for slot in ob.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if "Metallic" in bsdf.inputs and not bsdf.inputs["Metallic"].is_linked:
                bsdf.inputs["Metallic"].default_value = min(float(bsdf.inputs["Metallic"].default_value), min_metallic_cap)
            if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = max(0.42, float(bsdf.inputs["Roughness"].default_value))


def import_sculpt(
    ctx: Ctx,
    stem: str,
    name: str,
    target_height: float,
    decimate_ratio: float = 0.55,
    max_tris: int = 45_000,
    mat_override=None,
    align_long_axis_x: bool = False,
    target_length_x: float | None = None,
) -> bpy.types.Object | None:
    """Nạp mesh `.glb` từ TRELLIS, gộp 1 object sạch, chuẩn hoá gốc ở đáy z=0, mặt trước hướng `-Y` (L8)."""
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
    # L8: bắt buộc đặt rotation_mode = 'XYZ' trước khi chạm vào rotation_euler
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
        mod.ratio = max(0.04, eff_ratio)
        ctx.scene.view_layers[0].objects.active = ob
        bpy.ops.object.modifier_apply(modifier=mod.name)

    coords = np.empty(len(ob.data.vertices) * 3, dtype=np.float64)
    ob.data.vertices.foreach_get("co", coords)
    coords = coords.reshape((-1, 3))

    if align_long_axis_x and len(coords) >= 8:
        xy = coords[:, :2] - coords[:, :2].mean(axis=0, keepdims=True)
        cov = (xy.T @ xy) / max(1, len(xy))
        eigvals, eigvecs = np.linalg.eigh(cov)
        u_long = eigvecs[:, int(np.argmax(eigvals))]
        if u_long[0] < 0.0:
            u_long = -u_long
        u_perp = np.array([-u_long[1], u_long[0]], dtype=np.float64)
        if u_perp[1] < 0.0:
            u_perp = -u_perp
        rot2 = np.stack([u_long, u_perp], axis=1)
        coords[:, :2] = xy @ rot2

    mn = coords.min(axis=0)
    mx = coords.max(axis=0)
    if target_length_x is not None:
        span_x = max(1e-4, float(mx[0] - mn[0]))
        scale_f = target_length_x / span_x
    else:
        h = max(1e-4, float(mx[2] - mn[2]))
        scale_f = target_height / h

    cx = 0.5 * float(mn[0] + mx[0])
    cy = 0.5 * float(mn[1] + mx[1])
    z0 = float(mn[2])
    coords[:, 0] = (coords[:, 0] - cx) * scale_f
    coords[:, 1] = (coords[:, 1] - cy) * scale_f
    coords[:, 2] = (coords[:, 2] - z0) * scale_f
    ob.data.vertices.foreach_set("co", coords.ravel())
    ob.data.update()

    if mat_override is not None:
        kit.apply_box_uv_and_mat(ob, mat_override, uv_scale=0.30)
    else:
        _brighten_imported_sculpt_materials(ob)
    return ob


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
    """Đặt sculpt với `rotation_mode = 'XYZ'` trước `rotation_euler`. `yaw_z = CAM_YAW` đưa mặt `-Y` nhìn thẳng camera."""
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
    if parent is not None:
        kit.parent_keep_local(ob, parent)
    return ob


# ---------------- 1. Khối đất cắt lớp 70 × 70 × 14 m & Hẻm núi sông khô phân bậc ----------------

def river_center_x(y: float) -> float:
    """Đường tâm lòng sông khô uốn lượn dọc hành lang giữa Cầu treo đỏ (`x = -9.2`) và Cầu cạn tàu hỏa (`x = +15.8`),
    đổ thẳng ra rìa cắt trước-trái `y = -35` tại `x ≈ +2,8 m` (sát mũi tiền cảnh đúng `real_hero.jpg`)."""
    t = max(0.0, min(1.0, (y + 35.0) / 38.5))
    return 2.8 - 3.2 * math.sin(t * math.pi * 1.15) + 1.1 * math.sin(t * math.pi * 2.4)


def terrain_height(x: float, y: float) -> float:
    """Độ cao địa hình mặt trên khối 70 × 70 m phân tầng bậc đá hẻm núi rõ rệt như `real_hero.jpg`."""
    # 1. Cao nguyên đô thị đổ nát bên trái (`x < -12.8`)
    if x < -12.8:
        t_l = min(1.0, (-12.8 - x) / 3.6)
        # Bậc giật cấp tự nhiên trên vách trái hẻm núi
        w_left = round(t_l * 3.0) / 3.0 * 0.45 + t_l * 0.55
    else:
        w_left = 0.0

    # 2. Cao nguyên Pháo đài Khu 9 phía sau (`y > 2.2`, `x > -12.5`)
    cliff_line_y = 2.2 - 0.06 * max(0.0, x - 6.0)
    if y > cliff_line_y and x > -12.5:
        ty = min(1.0, (y - cliff_line_y) / 3.4)
        tx = min(1.0, (x + 12.5) / 2.8)
        t_f = ty * tx
        w_fort = round(t_f * 3.0) / 3.0 * 0.45 + t_f * 0.55
    else:
        w_fort = 0.0

    # 3. Cao nguyên góc phải dưới chân 2 Tua-bin gió (`x > 24.5`, `y > 2.5`)
    if x > 24.5 and y > 2.5:
        w_turb = min(1.0, (x - 24.5) / 2.8) * min(1.0, (y - 2.5) / 2.8)
    else:
        w_turb = 0.0

    w_high = max(w_left, w_fort, w_turb)

    # 4. Hẻm sông khô nứt sâu (`z = 4.2 m`) cắt từ `y = -35` lên chân vách đá `y = +2.2`
    rx = river_center_x(y)
    dist_r = abs(x - rx)
    if y < 3.2 and dist_r < 5.6:
        river_blend = max(0.0, 1.0 - (dist_r / 5.6) ** 2) * min(1.0, (3.2 - y) / 2.6)
    else:
        river_blend = 0.0

    z_low = Z_LOWER_BASIN * (1.0 - river_blend) + Z_RIVER_FLOOR * river_blend
    z_high = Z_PLATEAU + 0.65 * max(0.0, (y - 5.0) / 30.0)
    rough = 0.16 * math.sin(x * 0.34 + y * 0.29) + 0.10 * math.cos(x * 0.71 - y * 0.51)
    return max(2.4, z_low * (1.0 - w_high) + z_high * w_high + rough * (0.35 + 0.65 * (1.0 - river_blend)))


def _add_stepped_canyon_ledge(
    ctx: Ctx,
    name: str,
    loc_xy: tuple[float, float],
    span_xy: tuple[float, float],
    z0: float,
    z1: float,
    mat,
    parent: bpy.types.Object,
    rot_z: float = 0.0,
    seed: float = 1.0,
) -> bpy.types.Object:
    """Khối vách đá phân tầng bậc thang góc cạnh chuẩn hẻm núi khô `real_hero.jpg` (thay cho ụ tròn mượt)."""
    bm = bmesh.new()
    tiers = 3
    dz = (z1 - z0) / tiers
    for it in range(tiers):
        sh = 1.0 - 0.19 * it
        sx = span_xy[0] * sh
        sy = span_xy[1] * sh
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.subdivide_edges(sub, edges=sub.edges[:], cuts=1, use_grid_fill=True)
        for v in sub.verts:
            nx, ny, nz = v.co.x, v.co.y, v.co.z
            jit_x = 1.0 + 0.12 * math.sin(ny * 5.2 + nz * 3.4 + seed + it)
            jit_y = 1.0 + 0.12 * math.cos(nx * 4.8 - nz * 3.1 + seed * 1.4 + it)
            taper = 1.0 - 0.10 * (nz + 0.5)
            v.co.x = nx * sx * jit_x * taper + 0.14 * it * math.sin(seed)
            v.co.y = ny * sy * jit_y * taper + 0.18 * it * math.cos(seed)
            v.co.z = z0 + (it + nz + 0.5) * dz
        vmap = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            bm.faces.new([vmap[v] for v in f.verts])
        sub.free()

    if rot_z:
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(rot_z, 3, "Z"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(loc_xy[0], loc_xy[1], 0.0), verts=bm.verts)
    return _link(ctx, bm, name, mat, parent, uv_scale=0.18, smooth=False)


def build_geological_cutaway_and_canyon(ctx: Ctx, parent: bpy.types.Object, clockwork_mode: bool = False) -> bpy.types.Object:
    """Dựng khối đất cắt lớp 70 × 70 × 14 m, lòng sông khô nứt & 20 bậc vách đá hẻm núi phân tầng."""
    grp = group(ctx, "GAB_geological_grp", parent)
    if clockwork_mode:
        return grp

    n_grid = 56
    xs = [(-HALF_SPAN + 2.0 * HALF_SPAN * i / n_grid) for i in range(n_grid + 1)]
    ys = [(-HALF_SPAN + 2.0 * HALF_SPAN * j / n_grid) for j in range(n_grid + 1)]

    bm_top = bmesh.new()
    v_top = [[bm_top.verts.new((xs[i], ys[j], terrain_height(xs[i], ys[j]))) for j in range(n_grid + 1)] for i in range(n_grid + 1)]
    for i in range(n_grid):
        for j in range(n_grid):
            bm_top.faces.new([v_top[i][j], v_top[i + 1][j], v_top[i + 1][j + 1], v_top[i][j + 1]])
    _link(ctx, bm_top, "GAB_terrain_surface", ctx.mats["ash_ground"], grp, uv_scale=0.08)

    bm_cut = bmesh.new()
    bot_ym = [bm_cut.verts.new((xs[i], -HALF_SPAN, Z_BASE_BOT)) for i in range(n_grid + 1)]
    top_ym = [bm_cut.verts.new((xs[i], -HALF_SPAN, terrain_height(xs[i], -HALF_SPAN))) for i in range(n_grid + 1)]
    for i in range(n_grid):
        bm_cut.faces.new([bot_ym[i], bot_ym[i + 1], top_ym[i + 1], top_ym[i]])

    bot_yp = [bm_cut.verts.new((xs[i], HALF_SPAN, Z_BASE_BOT)) for i in range(n_grid + 1)]
    top_yp = [bm_cut.verts.new((xs[i], HALF_SPAN, terrain_height(xs[i], HALF_SPAN))) for i in range(n_grid + 1)]
    for i in range(n_grid):
        bm_cut.faces.new([bot_yp[i + 1], bot_yp[i], top_yp[i], top_yp[i + 1]])

    bot_xp = [bm_cut.verts.new((HALF_SPAN, ys[j], Z_BASE_BOT)) for j in range(n_grid + 1)]
    top_xp = [bm_cut.verts.new((HALF_SPAN, ys[j], terrain_height(HALF_SPAN, ys[j]))) for j in range(n_grid + 1)]
    for j in range(n_grid):
        bm_cut.faces.new([bot_xp[j], bot_xp[j + 1], top_xp[j + 1], top_xp[j]])

    bot_xm = [bm_cut.verts.new((-HALF_SPAN, ys[j], Z_BASE_BOT)) for j in range(n_grid + 1)]
    top_xm = [bm_cut.verts.new((-HALF_SPAN, ys[j], terrain_height(-HALF_SPAN, ys[j]))) for j in range(n_grid + 1)]
    for j in range(n_grid):
        bm_cut.faces.new([bot_xm[j + 1], bot_xm[j], top_xm[j], top_xm[j + 1]])

    c00 = bm_cut.verts.new((-HALF_SPAN, -HALF_SPAN, Z_BASE_BOT))
    c10 = bm_cut.verts.new((HALF_SPAN, -HALF_SPAN, Z_BASE_BOT))
    c11 = bm_cut.verts.new((HALF_SPAN, HALF_SPAN, Z_BASE_BOT))
    c01 = bm_cut.verts.new((-HALF_SPAN, HALF_SPAN, Z_BASE_BOT))
    bm_cut.faces.new([c00, c01, c11, c10])
    _link(ctx, bm_cut, "GAB_cutaway_geological_block", ctx.mats["cutaway_earth"], grp, uv_scale=0.09)

    # Dải bùn đất khô nứt dưới đáy hẻm núi (y = -34.9 .. +2.2)
    bm_riv = bmesh.new()
    n_riv = 28
    r_rows = []
    for k in range(n_riv + 1):
        yk = -34.9 + 37.1 * k / n_riv
        xk = river_center_x(yk)
        hw = 4.2 - 1.1 * (k / n_riv)
        zk = Z_RIVER_FLOOR + 0.14 + 0.30 * (k / n_riv)
        r_rows.append([
            bm_riv.verts.new((xk - hw, yk, zk + 0.18)),
            bm_riv.verts.new((xk, yk, zk)),
            bm_riv.verts.new((xk + hw, yk, zk + 0.18)),
        ])
    for k in range(n_riv):
        bm_riv.faces.new([r_rows[k][0], r_rows[k][1], r_rows[k + 1][1], r_rows[k + 1][0]])
        bm_riv.faces.new([r_rows[k][1], r_rows[k][2], r_rows[k + 1][2], r_rows[k + 1][1]])
    _link(ctx, bm_riv, "GAB_dry_riverbed", ctx.mats["cracked_mud"], grp, uv_scale=0.15)

    # 20 khối vách đá phân tầng bậc thang hai bờ hẻm núi & đầu hẻm giữa 2 cầu (`stepped canyon cliff`)
    ledge_specs = [
        # Bờ vách trái hẻm núi (dưới chân cầu treo đỏ & cao nguyên đô thị)
        ((-13.4, -30.5), (5.8, 7.6), 4.2, 14.2, 0.08, 1.1),
        ((-13.6, -22.5), (5.6, 7.8), 4.2, 14.3, -0.06, 2.2),
        ((-13.8, -14.2), (6.0, 7.8), 4.2, 14.3, 0.05, 3.3),
        ((-13.4, -5.8), (5.8, 7.6), 4.3, 14.4, -0.08, 4.4),
        ((-12.8, 1.8), (5.6, 6.8), 4.5, 14.5, 0.12, 5.5),
        # Vách đá bậc thang chính diện giữa Cầu treo đỏ (`x=-9.2`) và Cầu cạn đường sắt (`x=+15.8`) — cực kỳ nổi khối!
        ((-3.8, 1.6), (7.2, 6.4), 4.4, 14.8, 0.05, 6.6),
        ((2.6, 1.8), (7.6, 6.4), 4.4, 14.9, -0.04, 7.7),
        ((9.2, 1.4), (7.4, 6.6), 4.8, 14.8, 0.06, 8.8),
        ((5.8, -3.6), (6.8, 5.4), 4.5, 11.2, -0.10, 9.9),
        ((9.8, -8.4), (5.8, 6.2), 4.6, 9.6, 0.14, 11.0),
        # Bờ đá phân bậc bên phải lòng sông (giữa sông cạn z=4.2 và sân vùng trũng z=5.6..7.8)
        ((7.8, -16.2), (4.6, 6.8), 4.2, 7.4, -0.08, 12.1),
        ((7.6, -24.0), (4.4, 6.6), 4.2, 7.0, 0.09, 13.2),
        ((8.2, -31.2), (4.6, 5.8), 4.2, 6.8, -0.06, 14.3),
        # Bờ đá thấp sát chân trụ cầu treo đỏ
        ((-5.2, -26.5), (3.8, 5.2), 4.2, 7.2, 0.12, 15.4),
        ((-4.8, -15.5), (3.8, 5.4), 4.2, 7.6, -0.11, 16.5),
        ((-4.6, -6.5), (4.2, 5.2), 4.3, 9.2, 0.08, 17.6),
        # Vách đá đỡ cao nguyên Tua-bin gió bên phải (`x = 25..33, y = 1..5`)
        ((26.2, 2.6), (5.6, 4.8), 5.4, 14.6, -0.05, 18.7),
        ((31.4, 2.8), (5.6, 4.8), 5.4, 14.6, 0.06, 19.8),
        ((-18.5, -32.2), (4.4, 3.6), 13.8, 15.6, 0.18, 20.9),
        ((30.2, 25.0), (5.4, 5.2), 14.2, 17.6, -0.15, 22.0),
    ]
    for idx, (lxy, spn, z0, z1, rz, sd) in enumerate(ledge_specs):
        _add_stepped_canyon_ledge(ctx, f"GAB_canyon_rock_{idx}", lxy, spn, z0, z1, ctx.mats["canyon_rock"], grp, rot_z=rz, seed=sd)

    return grp


# ---------------- 2. Cầu treo đỏ đổ nát (2 trụ 30 m, nhịp song song +Y cùng cầu cạn tàu hỏa) ----------------

def build_ruined_bridge(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """Cầu treo đỏ cao 30 m (`z = 4.2 -> 34.2 m`) chạy dọc trục `+Y` (`x = -9.2 m`), song song tuyệt đối với cầu cạn đường sắt."""
    grp = group(ctx, "GAB_ruined_bridge_grp", parent)
    p_start = Vector((-9.2, -33.2, 14.6))
    p_end = Vector((-9.2, 4.8, 14.9))
    span_vec = p_end - p_start
    span_len = span_vec.length  # 38.0 m (~40 m tính cả đầu dầm gãy & mố neo)
    u_br = span_vec.normalized()                      # (0.0, +1.0, 0.0)
    v_br = Vector((-u_br.y, u_br.x, 0.0)).normalized()  # (-1.0, 0.0, 0.0)
    yaw_br = math.atan2(u_br.y, u_br.x)               # +pi/2
    half_w = 2.45

    # Mố neo bê tông bờ công sự & bệ bờ tiền cảnh + đầu dầm thép gãy sát rìa cắt y = -35
    p_abut_l = p_start - u_br * 0.4
    p_abut_r = p_end + u_br * 0.8
    box(ctx, "GAB_bridge_abutment_left", (2.6, 6.2, 3.6), (p_abut_l.x, p_abut_l.y, 13.0), ctx.mats["bunker_concrete"], grp, rot_z=yaw_br)
    box(ctx, "GAB_bridge_abutment_right", (3.2, 6.4, 3.8), (p_abut_r.x, p_abut_r.y, 13.6), ctx.mats["bunker_concrete"], grp, rot_z=yaw_br)
    for sgn, sfx in ((-0.85, "L"), (0.85, "R")):
        fg_pt = p_start - u_br * 1.05 + v_br * (sgn * half_w)
        box(ctx, f"GAB_bridge_front_broken_girder_{sfx}", (1.5, 0.34, 0.52), (fg_pt.x, fg_pt.y, 14.52), ctx.mats["bridge_red"], grp, rot_z=yaw_br)

    # Hai trụ tháp đỏ cao đúng 30,0 m (`z = 4.2 -> 34.2 m`) đặt tại `s = 11.4 m` (`y = -21.8 m`) sừng sững ở tiền cảnh hẻm núi
    p_tower_mid = p_start + u_br * 11.4
    z_t0, z_t1 = Z_RIVER_FLOOR, Z_RIVER_FLOOR + 30.0
    tower_legs = []
    for side_idx, (side_sgn, leg_name) in enumerate(((-1.0, "GAB_bridge_tower_left"), (1.0, "GAB_bridge_tower_right"))):
        leg_xy = p_tower_mid + v_br * (side_sgn * (half_w + 0.58))
        tower_legs.append(leg_xy)
        box(ctx, f"GAB_bridge_pier_foot_{side_idx}", (2.5, 2.5, 2.0), (leg_xy.x, leg_xy.y, z_t0 + 0.8), ctx.mats["bunker_concrete"], grp, rot_z=yaw_br)
        sloped_bastion(
            ctx, leg_name, (1.62, 1.50), (1.02, 0.98), z_t0, z_t1,
            (leg_xy.x, leg_xy.y), ctx.mats["bridge_red"], grp, rot_z=yaw_br, bevel=0.04,
        )

    # 5 xà ngang portal & 4 tầng giằng chữ X nối hai trụ 30 m
    z_portal = [10.4, 15.2, 20.8, 26.5, 32.8]
    for iz, zb in enumerate(z_portal):
        box(
            ctx, f"GAB_bridge_crossbeam_{iz}",
            (1.20, (half_w + 0.58) * 2.0, 0.88),
            (p_tower_mid.x, p_tower_mid.y, zb),
            ctx.mats["bridge_red"], grp, rot_z=yaw_br,
        )
        if iz < len(z_portal) - 1:
            zt = z_portal[iz + 1]
            l0 = (tower_legs[0].x, tower_legs[0].y, zb + 0.35)
            l1 = (tower_legs[0].x, tower_legs[0].y, zt - 0.35)
            r0 = (tower_legs[1].x, tower_legs[1].y, zb + 0.35)
            r1 = (tower_legs[1].x, tower_legs[1].y, zt - 0.35)
            strut(ctx, f"GAB_bridge_xbrace_{iz}_a", l0, r1, 0.17, ctx.mats["bridge_red"], grp)
            strut(ctx, f"GAB_bridge_xbrace_{iz}_b", r0, l1, 0.17, ctx.mats["bridge_red"], grp)

    # Mặt cầu gãy làm 2 nhịp (`s = 0..26.8 m` và mẩu gãy `s = 31.4..span_len` sát cổng Khu 9)
    seg1_len = 26.8
    c_seg1 = p_start + u_br * (seg1_len * 0.5)
    box(ctx, "GAB_bridge_deck_main", (seg1_len, half_w * 2.0, 0.58), (c_seg1.x, c_seg1.y, 14.55), ctx.mats["concrete_dark"], grp, rot_z=yaw_br)
    for sgn, sfx in ((-1.0, "L"), (1.0, "R")):
        g_off = v_br * (sgn * half_w)
        box(ctx, f"GAB_bridge_truss_{sfx}", (seg1_len, 0.34, 1.40), (c_seg1.x + g_off.x, c_seg1.y + g_off.y, 14.78), ctx.mats["bridge_red"], grp, rot_z=yaw_br)

    seg2_len = span_len - 31.4
    c_seg2 = p_start + u_br * (31.4 + seg2_len * 0.5)
    box(ctx, "GAB_bridge_deck_broken_stub", (seg2_len, half_w * 2.0, 0.54), (c_seg2.x, c_seg2.y, 14.45), ctx.mats["concrete_dark"], grp, rot_z=yaw_br)
    for ig, sgn in enumerate((-0.78, 0.0, 0.78)):
        p_j0 = p_start + u_br * 26.5 + v_br * (sgn * half_w)
        p_j1 = p_start + u_br * 30.0 + v_br * (sgn * half_w * 0.9) - Vector((0.0, 0.0, 1.9 + 0.4 * ig))
        strut(ctx, f"GAB_bridge_snapped_girder_{ig}", (p_j0.x, p_j0.y, 14.5), (p_j1.x, p_j1.y, p_j1.z), 0.19, ctx.mats["bridge_red"], grp)

    # Hai dây cáp treo võng catenary chính & các dây treo đứng
    for sgn, sfx in ((-1.0, "L"), (1.0, "R")):
        lat = v_br * (sgn * (half_w + 0.44))
        pts_back = []
        for k in range(9):
            t = k / 8.0
            s = t * 11.4
            p = p_start + u_br * s + lat
            z_c = 15.2 + (33.8 - 15.2) * (t ** 1.35)
            pts_back.append((p.x, p.y, z_c))
        pts_fore = []
        for k in range(15):
            t = k / 14.0
            s = 11.4 + t * (span_len - 11.4)
            p = p_start + u_br * s + lat
            z_c = 15.4 + (33.8 - 15.4) * ((1.0 - t) ** 1.65)
            pts_fore.append((p.x, p.y, z_c))
        kit.add_curved_vein_polyline(ctx.scene, f"GAB_bridge_cable_{sfx}", pts_back + pts_fore[1:], 0.18, 0.18, ctx.mats["bridge_red"], grp, sides=8, uv_scale=0.5)

        for isusp in range(11):
            s_val = 2.0 + isusp * 2.30
            if abs(s_val - 11.4) < 1.1:
                continue
            p_xy = p_start + u_br * s_val + lat
            if s_val < 11.4:
                tt = s_val / 11.4
                z_top = 15.2 + (33.8 - 15.2) * (tt ** 1.35)
            else:
                tt = (s_val - 11.4) / (span_len - 11.4)
                z_top = 15.4 + (33.8 - 15.4) * ((1.0 - tt) ** 1.65)
            strut(ctx, f"GAB_bridge_suspender_{sfx}_{isusp}", (p_xy.x, p_xy.y, 14.9), (p_xy.x, p_xy.y, z_top), 0.065, ctx.mats["rusted_steel"], grp, sides=5)

    return grp


# ---------------- 3. Phế tích đô thị trái (2 tòa chọc trời + khung nhà cốt thép + 8 đống đổ nát) ----------------

def _build_skyscraper_spire_fallback(ctx: Ctx, name: str, loc: tuple[float, float, float], parent: bpy.types.Object) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(9.2, 9.2, 4.2), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, 2.1), verts=bm.verts)

    r_bot, r_top = 5.1, 3.1
    vb = [bm.verts.new((r_bot * math.cos(math.pi * k / 4.0 + math.pi / 8.0), r_bot * math.sin(math.pi * k / 4.0 + math.pi / 8.0), 4.2)) for k in range(8)]
    vt = [bm.verts.new((r_top * math.cos(math.pi * k / 4.0), r_top * math.sin(math.pi * k / 4.0), 27.7)) for k in range(8)]
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    for k in range(8):
        kn = (k + 1) % 8
        bm.faces.new([vb[k], vb[kn], vt[k]])
        bm.faces.new([vb[kn], vt[kn], vt[k]])

    for z0, z1, rad in ((27.7, 28.5, 2.4), (28.5, 31.5, 0.42), (31.5, 34.5, 0.16)):
        ring0 = [bm.verts.new((rad * math.cos(math.pi * k / 4.0), rad * math.sin(math.pi * k / 4.0), z0)) for k in range(8)]
        ring1 = [bm.verts.new((rad * 0.72 * math.cos(math.pi * k / 4.0), rad * 0.72 * math.sin(math.pi * k / 4.0), z1)) for k in range(8)]
        bm.faces.new(ring1)
        for k in range(8):
            kn = (k + 1) % 8
            bm.faces.new([ring0[k], ring0[kn], ring1[kn], ring1[k]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    ctx.scene.collection.objects.link(ob)
    kit.apply_box_uv_and_mat(ob, ctx.mats["curtain_glass"], uv_scale=0.18)
    ob.rotation_mode = "XYZ"
    ob.location = loc
    ob.rotation_euler = (0.0, 0.0, CAM_YAW)
    kit.parent_keep_local(ob, parent)
    return ob


def _build_skyscraper_artdeco_fallback(ctx: Ctx, name: str, loc: tuple[float, float, float], parent: bpy.types.Object) -> bpy.types.Object:
    bm = bmesh.new()
    tiers = [
        (10.2, 8.2, 0.0, 3.8),
        (8.0, 6.8, 3.8, 10.5),
        (6.4, 5.6, 10.5, 22.8),
        (4.8, 4.4, 22.8, 26.2),
        (3.1, 3.0, 26.2, 28.6),
        (1.3, 1.3, 28.6, 30.8),
        (0.26, 0.26, 30.8, 33.5),
    ]
    for sx, sy, z0, z1 in tiers:
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=(sx, sy, z1 - z0), verts=sub.verts)
        bmesh.ops.translate(sub, vec=(0.0, 0.0, 0.5 * (z0 + z1)), verts=sub.verts)
        vmap = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            bm.faces.new([vmap[v] for v in f.verts])
        sub.free()

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    ctx.scene.collection.objects.link(ob)
    kit.apply_box_uv_and_mat(ob, ctx.mats["artdeco_stone"], uv_scale=0.20)
    ob.rotation_mode = "XYZ"
    ob.location = loc
    ob.rotation_euler = (0.0, 0.0, CAM_YAW)
    kit.parent_keep_local(ob, parent)
    return ob


def _build_rubble_fallback_mesh(ctx: Ctx) -> bpy.types.Mesh:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        v.co.x *= 2.4 * (1.0 + 0.18 * math.sin(v.co.y * 4.0))
        v.co.y *= 2.1 * (1.0 + 0.18 * math.cos(v.co.x * 3.5))
        v.co.z = max(0.0, (v.co.z * 0.5 + 0.5) * 1.35)
    slabs = [
        ((1.8, 1.3, 0.28), (-0.4, -0.5, 0.85), (0.42, 0.18, 0.25)),
        ((1.5, 1.1, 0.26), (0.65, -0.4, 0.72), (0.36, -0.22, -0.30)),
        ((0.22, 0.22, 2.1), (0.55, -0.15, 1.15), (0.28, 0.24, 0.10)),
        ((0.20, 0.20, 1.9), (-0.75, -0.10, 1.05), (0.32, -0.28, -0.15)),
    ]
    for sz, tr, eu in slabs:
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=sz, verts=sub.verts)
        bmesh.ops.rotate(sub, matrix=Euler(eu, "XYZ").to_matrix(), verts=sub.verts)
        bmesh.ops.translate(sub, vec=tr, verts=sub.verts)
        vmap = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            bm.faces.new([vmap[v] for v in f.verts])
        sub.free()

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("GAB_rubble_fallback_mesh")
    bm.to_mesh(mesh)
    bm.free()
    tmp = bpy.data.objects.new("_gab_rubble_uv_tmp", mesh)
    ctx.scene.collection.objects.link(tmp)
    kit.apply_box_uv_and_mat(tmp, ctx.mats["bunker_concrete"], uv_scale=0.35)
    ctx.scene.collection.objects.unlink(tmp)
    bpy.data.objects.remove(tmp)
    return mesh


def _build_rebar_frame_building(
    ctx: Ctx,
    prefix: str,
    loc: tuple[float, float, float],
    span_xy: tuple[float, float],
    floors: int,
    floor_h: float,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Khung nhà bê tông cốt thép đổ nát + giàn giáo thép ống ở góc trái `(-29.2, -27.2)`."""
    fgrp = group(ctx, f"{prefix}_grp", parent)
    wx, wy = span_xy
    cx, cy, z0 = loc
    for fl in range(floors + 1):
        zf = z0 + fl * floor_h
        shrink = 0.85 if fl == floors else 1.0
        box(ctx, f"{prefix}_slab_{fl}", (wx * shrink, wy * shrink, 0.34), (cx, cy, zf), ctx.mats["bunker_concrete"], fgrp, rot_z=0.06)
    box(ctx, f"{prefix}_core_wall", (wx * 0.42, wy * 0.42, floors * floor_h), (cx + 0.4, cy + 0.4, z0 + 0.5 * floors * floor_h), ctx.mats["concrete_dark"], fgrp, rot_z=0.06)

    tot_h = floors * floor_h
    ic = 0
    for ix in (-0.44, 0.0, 0.44):
        for iy in (-0.44, 0.0, 0.44):
            px = cx + ix * wx
            py = cy + iy * wy
            box(ctx, f"{prefix}_col_{ic}", (0.46, 0.46, tot_h + 0.6), (px, py, z0 + 0.5 * tot_h + 0.3), ctx.mats["bunker_concrete"], fgrp)
            strut(ctx, f"{prefix}_rebar_{ic}", (px, py, z0 + tot_h + 0.5), (px + 0.15 * ix, py + 0.15 * iy, z0 + tot_h + 2.1), 0.065, ctx.mats["rusted_steel"], fgrp, sides=5)
            ic += 1

    for isc, (sx0, sy0, sx1, sy1) in enumerate([
        (cx - wx * 0.54, cy - wy * 0.54, cx + wx * 0.54, cy - wy * 0.54),
        (cx - wx * 0.54, cy - wy * 0.54, cx - wx * 0.54, cy + wy * 0.54),
    ]):
        strut(ctx, f"{prefix}_scaff_postA_{isc}", (sx0, sy0, z0), (sx0, sy0, z0 + tot_h + 1.4), 0.075, ctx.mats["rusted_steel"], fgrp, sides=5)
        strut(ctx, f"{prefix}_scaff_postB_{isc}", (sx1, sy1, z0), (sx1, sy1, z0 + tot_h + 1.4), 0.075, ctx.mats["rusted_steel"], fgrp, sides=5)
        strut(ctx, f"{prefix}_scaff_diag_{isc}", (sx0, sy0, z0 + 0.8), (sx1, sy1, z0 + tot_h + 0.4), 0.065, ctx.mats["rusted_steel"], fgrp, sides=5)
    return fgrp


def build_urban_ruins(ctx: Ctx, parent: bpy.types.Object, clockwork_mode: bool = False) -> bpy.types.Object:
    """Dựng cụm 2 tòa chọc trời đổ nát, khung nhà cốt thép + giàn giáo & 8 đống đổ nát."""
    grp = group(ctx, "GAB_urban_ruins_grp", parent)

    # 1. Tòa chọc trời A — Kính chóp nhọn (`(-23.5, -2.0, 14.0)`)
    spire_loc = (-23.5, -2.0, Z_PLATEAU)
    if not clockwork_mode:
        spire_sc = import_sculpt(ctx, "e8a_skyscraper_spire", "GAB_skyscraper_spire", target_height=34.5, max_tris=50_000)
        if spire_sc is not None:
            place_oriented_sculpt(ctx, spire_sc.data, "GAB_skyscraper_spire", spire_loc, CAM_YAW, grp, reuse_obj=spire_sc)
        else:
            _build_skyscraper_spire_fallback(ctx, "GAB_skyscraper_spire", spire_loc, grp)

    # 2. Tòa chọc trời B — Bậc Art Deco (`(-16.2, 11.5, 14.0)`)
    artdeco_loc = (-16.2, 11.5, Z_PLATEAU)
    artdeco_sc = import_sculpt(ctx, "e8a_skyscraper_artdeco", "GAB_skyscraper_artdeco", target_height=33.5, max_tris=50_000)
    if artdeco_sc is not None:
        place_oriented_sculpt(ctx, artdeco_sc.data, "GAB_skyscraper_artdeco", artdeco_loc, CAM_YAW, grp, reuse_obj=artdeco_sc)
    else:
        _build_skyscraper_artdeco_fallback(ctx, "GAB_skyscraper_artdeco", artdeco_loc, grp)

    # 3. Khung nhà bê tông cốt thép 4 tầng + giàn giáo ở mũi trái & khung phụ dưới chân tòa tháp
    _build_rebar_frame_building(ctx, "GAB_ruined_rebar_frame", (-29.0, -27.2, Z_PLATEAU), (7.6, 7.2), floors=4, floor_h=3.1, parent=grp)
    _build_rebar_frame_building(ctx, "GAB_mid_ruined_frame", (-27.0, -9.8, Z_PLATEAU), (4.8, 4.6), floors=3, floor_h=2.9, parent=grp)

    truss_mat = ctx.mats["brass"] if clockwork_mode else ctx.mats["rusted_steel"]
    for it, (p0, p1) in enumerate([
        ((-23.8, -22.2, 14.2), (-26.8, -24.8, 20.8)),
        ((-18.2, 2.2, 14.2), (-20.8, 0.0, 23.6)),
        ((-15.4, -3.2, 14.2), (-18.2, -0.8, 19.8)),
    ]):
        strut(ctx, f"GAB_collapsed_truss_L_{it}", p0, p1, 0.24, truss_mat, grp)
        strut(ctx, f"GAB_collapsed_truss_R_{it}", (p0[0] + 1.8, p0[1] + 1.4, p0[2]), (p1[0] + 1.8, p1[1] + 1.4, p1[2]), 0.24, truss_mat, grp)
        for ir in range(1, 5):
            f = ir / 5.0
            ra = (p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f, p0[2] + (p1[2] - p0[2]) * f)
            rb = (ra[0] + 1.8, ra[1] + 1.4, ra[2])
            strut(ctx, f"GAB_collapsed_rung_{it}_{ir}", ra, rb, 0.13, ctx.mats["rusted_steel"], grp)

    # 4. 8 đống đổ nát bê tông cốt thép (`e8a_rubble_pile` instance, mặt `-Y` hướng ra camera)
    rubble_sc = import_sculpt(ctx, "e8a_rubble_pile", "_gab_rubble_master", target_height=1.85, max_tris=10_000)
    if rubble_sc is not None:
        rubble_mesh = rubble_sc.data
        bpy.data.objects.remove(rubble_sc, do_unlink=True)
    else:
        rubble_mesh = _build_rubble_fallback_mesh(ctx)

    rubble_spots = [
        ((-23.8, -19.5, Z_PLATEAU), CAM_YAW - 0.16, (1.18, 1.18, 1.12)),
        ((-18.5, -11.2, Z_PLATEAU), CAM_YAW + 0.14, (1.26, 1.22, 1.16)),
        ((-15.6, -4.5, Z_PLATEAU), CAM_YAW - 0.10, (1.30, 1.25, 1.20)),
        ((-12.8, 3.8, Z_PLATEAU + 0.2), CAM_YAW + 0.20, (1.15, 1.15, 1.05)),
        ((-1.8, 4.6, Z_PLATEAU + 0.5), CAM_YAW - 0.12, (1.08, 1.08, 0.98)),
        ((6.4, 4.2, Z_PLATEAU + 0.5), CAM_YAW + 0.08, (1.05, 1.05, 0.96)),
        ((12.0, -17.5, Z_LOWER_BASIN), CAM_YAW - 0.14, (1.00, 1.00, 0.94)),
        ((24.2, -13.5, Z_LOWER_BASIN), CAM_YAW + 0.16, (1.05, 1.05, 0.96)),
    ]
    for idx, (rloc, ryaw, rsc) in enumerate(rubble_spots):
        place_oriented_sculpt(ctx, rubble_mesh, f"GAB_rubble_pile_{idx}", rloc, ryaw, grp, scale_xyz=rsc)

    return grp


# ---------------- 4. Pháo đài Khu 9, Cửa hầm biển trống, Vòm kính, Sân trực thăng & Tháp Ra-đa ----------------

def _build_tunnel_portal(
    ctx: Ctx,
    prefix: str,
    loc: tuple[float, float, float],
    open_w: float,
    open_h: float,
    rot_z: float,
    parent: bpy.types.Object,
    with_blank_sign: bool = False,
    clockwork_mode: bool = False,
) -> bpy.types.Object:
    """Cửa hầm sọc vàng đen cảnh báo mở thẳng về `-Y` (ra cầu cạn & camera);
    nếu `with_blank_sign=True` gắn biển tên TRỐNG 100% (Ruling: 0 chữ, 0 số, 0 node con)."""
    pgrp = group(ctx, f"{prefix}_grp", parent)
    cx, cy, z0 = loc
    u_fwd = Vector((-math.sin(rot_z), math.cos(rot_z), 0.0))  # hướng đi sâu vào hầm (+Y)
    u_rt = Vector((math.cos(rot_z), math.sin(rot_z), 0.0))

    # Vòm tường bê tông vát bao quanh nhô rõ ra mặt tiền
    sloped_bastion(
        ctx, f"{prefix}_concrete_surround",
        (open_w + 5.6, 4.8), (open_w + 4.0, 3.6), z0, z0 + open_h + 3.2,
        (cx + u_fwd.x * 0.9, cy + u_fwd.y * 0.9), ctx.mats["bunker_concrete"], pgrp, rot_z=rot_z,
    )
    if clockwork_mode:
        box(
            ctx, f"CW_{prefix}_brass_cap",
            (open_w + 4.3, 3.8, 0.34),
            (cx + u_fwd.x * 0.9, cy + u_fwd.y * 0.9, z0 + open_h + 3.22),
            ctx.mats["brass"], pgrp, rot_z=rot_z,
        )

    # 2 trụ sọc vàng đen dày + dầm ngang sọc vàng đen nổi bật trước vòm
    jamb_w = 1.08
    for sgn, sfx in ((-1.0, "L"), (1.0, "R")):
        jp = Vector((cx, cy, 0.0)) - u_fwd * 0.28 + u_rt * (sgn * (open_w * 0.5 + jamb_w * 0.5))
        box(ctx, f"{prefix}_hazard_jamb_{sfx}", (jamb_w, 1.55, open_h), (jp.x, jp.y, z0 + open_h * 0.5), ctx.mats["hazard"], pgrp, rot_z=rot_z)
    lp = Vector((cx, cy, 0.0)) - u_fwd * 0.28
    box(
        ctx, f"{prefix}_hazard_lintel",
        (open_w + jamb_w * 2.0, 1.60, 1.12),
        (lp.x, lp.y, z0 + open_h + 0.56),
        ctx.mats["hazard"], pgrp, rot_z=rot_z,
    )
    # Lòng tối sâu bên trong hầm
    vp = Vector((cx, cy, 0.0)) + u_fwd * 1.45
    box(ctx, f"{prefix}_throat_void", (open_w - 0.08, 3.6, open_h - 0.04), (vp.x, vp.y, z0 + open_h * 0.5), ctx.mats["tunnel_void"], pgrp, rot_z=rot_z, bevel=0.0)

    if with_blank_sign:
        # RULING / L4: Biển trên cửa hầm ĐỂ TRỐNG HOÀN TOÀN — tấm bảng sáng sạch đặt khung viền nổi bật, 0 chữ/số!
        sp_loc = Vector((cx, cy, 0.0)) - u_fwd * 0.88
        frame_mat = ctx.mats["brass"] if clockwork_mode else ctx.mats["armor_rib"]
        box(
            ctx, "GAB_tunnel_sign_frame",
            (6.2, 0.34, 1.38),
            (sp_loc.x, sp_loc.y, z0 + open_h + 1.95),
            frame_mat, pgrp, rot_z=rot_z, bevel=0.04,
        )
        box(
            ctx, "GAB_tunnel_sign_blank",
            (5.7, 0.40, 1.02),
            (sp_loc.x - u_fwd.x * 0.05, sp_loc.y - u_fwd.y * 0.05, z0 + open_h + 1.95),
            ctx.mats["bunker_concrete"], pgrp, rot_z=rot_z, bevel=0.02,
        )
    return pgrp


def _build_observatory_dome(ctx: Ctx, loc: tuple[float, float, float], parent: bpy.types.Object, clockwork_mode: bool = False) -> bpy.types.Object:
    """Vòm quan sát kính khung Ø 7,0 m (`R = 3,5 m`) đặt nổi bật trên vai trái pháo đài Khu 9 (`x = -7.8, y = 12.4`),
    không bị khối trung tâm che khuất từ góc nhìn hero 3/4."""
    dgrp = group(ctx, "GAB_observatory_dome_grp", parent)
    cx, cy, z0 = loc
    r_dome = 3.5  # Ø 7 m chuẩn wave4_design.md
    z_spring = z0 + 2.8

    # Đế trống tròn bê tông / đồng-thép có gờ vành đai
    lathe(
        ctx, "GAB_observatory_drum",
        [(r_dome + 0.72, z0), (r_dome + 0.52, z_spring - 0.35), (r_dome + 0.78, z_spring)],
        24, (cx, cy, 0.0), ctx.mats["bunker_concrete"], dgrp,
    )
    rib_mat = ctx.mats["brass"] if clockwork_mode else ctx.mats["armor_rib"]
    lathe(
        ctx, "GAB_observatory_collar",
        [(r_dome + 0.82, z_spring - 0.24), (r_dome + 0.82, z_spring + 0.14)],
        24, (cx, cy, 0.0), rib_mat, dgrp,
    )

    # Kính thiên văn trụ bên trong vòm để nhìn xuyên qua lớp kính BLENDED thấy chiều sâu cơ khí/khoa học
    strut(ctx, "GAB_observatory_scope_tube", (cx + 0.4, cy + 0.3, z0 + 1.4), (cx + 1.5, cy - 1.4, z_spring + 2.2), 0.42, rib_mat, dgrp, sides=10)

    # Bán cầu kính trong suốt BLENDED
    bm = bmesh.new()
    segs, rings_n = 24, 8
    ring_verts = []
    for ir in range(rings_n):
        phi = (math.pi * 0.48) * (ir / rings_n)
        rr = r_dome * math.cos(phi)
        zz = z_spring + r_dome * math.sin(phi)
        ring_verts.append([bm.verts.new((cx + rr * math.cos(2.0 * math.pi * k / segs), cy + rr * math.sin(2.0 * math.pi * k / segs), zz)) for k in range(segs)])
    apex_v = bm.verts.new((cx, cy, z_spring + r_dome))
    for ir in range(rings_n - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new([ring_verts[ir][k], ring_verts[ir][kn], ring_verts[ir + 1][kn], ring_verts[ir + 1][k]])
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new([ring_verts[-1][k], ring_verts[-1][kn], apex_v])
    _link(ctx, bm, "GAB_observatory_dome", ctx.mats["dome_glass"], dgrp, uv_scale=0.35, smooth=True)

    # 12 khung sườn kinh tuyến + 2 vòng vĩ tuyến dày bắt sáng rõ nét
    for m_idx in range(12):
        ang = 2.0 * math.pi * m_idx / 12.0
        pts = [
            (
                cx + (r_dome + 0.08) * math.cos(phi) * math.cos(ang),
                cy + (r_dome + 0.08) * math.cos(phi) * math.sin(ang),
                z_spring + (r_dome + 0.08) * math.sin(phi),
            )
            for phi in [0.0, 0.36, 0.74, 1.12, 1.50]
        ]
        kit.add_curved_vein_polyline(ctx.scene, f"GAB_dome_rib_{m_idx}", pts, 0.11, 0.09, rib_mat, dgrp, sides=6, uv_scale=0.5)

    for ilat, phi_lat in enumerate((0.46, 0.96)):
        rr_l = (r_dome + 0.09) * math.cos(phi_lat)
        zz_l = z_spring + (r_dome + 0.09) * math.sin(phi_lat)
        lat_pts = [(cx + rr_l * math.cos(2.0 * math.pi * k / 20.0), cy + rr_l * math.sin(2.0 * math.pi * k / 20.0), zz_l) for k in range(21)]
        kit.add_curved_vein_polyline(ctx.scene, f"GAB_dome_lat_ring_{ilat}", lat_pts, 0.09, 0.09, rib_mat, dgrp, sides=6, uv_scale=0.5)

    return dgrp


def _build_lattice_antenna(
    ctx: Ctx,
    prefix: str,
    base_xyz: tuple[float, float, float],
    top_z: float,
    base_half: float,
    parent: bpy.types.Object,
    with_drums: bool = False,
    clockwork_mode: bool = False,
) -> bpy.types.Object:
    """Cột ăng-ten giàn thanh thép sắc nét cao tới `top_z` (cột chính đạt đúng `z = 52,0 m`)."""
    agrp = group(ctx, f"{prefix}_grp", parent)
    cx, cy, z0 = base_xyz
    mast_h = top_z - z0
    spire_split = z0 + mast_h * 0.72
    corners = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
    top_half = base_half * 0.34
    leg_mat = ctx.mats["brass"] if clockwork_mode else ctx.mats["armor_rib"]
    for ic, (sx, sy) in enumerate(corners):
        p0 = (cx + sx * base_half, cy + sy * base_half, z0)
        p1 = (cx + sx * top_half, cy + sy * top_half, spire_split)
        strut(ctx, f"{prefix}_leg_{ic}", p0, p1, 0.10, leg_mat, agrp, sides=5)
    n_bays = max(3, int(round((spire_split - z0) / 1.7)))
    for ib in range(n_bays):
        f0, f1 = ib / n_bays, (ib + 1) / n_bays
        zb = z0 + (spire_split - z0) * f0
        zt = z0 + (spire_split - z0) * f1
        hb = base_half * (1.0 - 0.66 * f0)
        ht = base_half * (1.0 - 0.66 * f1)
        strut(ctx, f"{prefix}_diagA_{ib}", (cx - hb, cy - hb, zb), (cx + ht, cy - ht, zt), 0.06, ctx.mats["radar_metal"], agrp, sides=4)
        strut(ctx, f"{prefix}_diagB_{ib}", (cx + hb, cy - hb, zb), (cx + ht, cy + ht, zt), 0.06, ctx.mats["radar_metal"], agrp, sides=4)
    strut(ctx, f"{prefix}_needle", (cx, cy, spire_split - 0.4), (cx, cy, top_z), 0.085, leg_mat, agrp, sides=6)
    if with_drums:
        for idr, zd in enumerate((z0 + mast_h * 0.34, z0 + mast_h * 0.54, z0 + mast_h * 0.68)):
            box(ctx, f"{prefix}_drum_{idr}", (0.98, 0.98, 0.58), (cx + 0.55, cy - 0.45, zd), ctx.mats["radar_metal"], agrp, bevel=0.10)
    return agrp


def build_khu9_bunker_and_radar(ctx: Ctx, parent: bpy.types.Object, clockwork_mode: bool = False) -> dict[str, bpy.types.Object]:
    """Dựng ~8 khối bunker bê tông vát sáng rõ, lõi bọc thép 24×18×12 m có sườn vát tương phản cao,
    2 cửa hầm sọc vàng đen mở thẳng về `-Y` (kèm biển trống `GAB_tunnel_sign_blank`),
    vòm kính Ø 7 m trên vai trái thoáng tầm nhìn, sân trực thăng 9×9 m, và tháp ra-đa chảo Ø 11 m + 3 ăng-ten (z = 52 m)."""
    grp = group(ctx, "GAB_khu9_fortress_grp", parent)
    refs: dict[str, bpy.types.Object] = {}

    # 1. Nền cao nguyên pháo đài & 9 khối công sự vát nghiêng (`GAB_bunker_bastion_0..8`)
    sloped_bastion(ctx, "GAB_bunker_main_terrace", (41.0, 28.0), (38.2, 26.0), 14.0, Z_FORTRESS_DECK, (8.0, 17.5), ctx.mats["bunker_concrete"], grp)
    bastion_specs = [
        ("GAB_bunker_bastion_0", (4.0, 5.4), (2.6, 4.2), 14.0, 23.2, (-12.2, 5.2), 0.0),
        ("GAB_bunker_bastion_1", (4.0, 5.4), (2.6, 4.2), 14.0, 23.2, (-5.8, 5.2), 0.0),
        ("GAB_bunker_bastion_2", (8.8, 5.2), (7.4, 4.0), 14.0, 22.8, (1.2, 4.6), 0.0),
        ("GAB_bunker_bastion_3", (7.8, 5.2), (6.6, 4.0), 14.0, 22.8, (9.4, 4.6), 0.0),
        ("GAB_bunker_bastion_4", (3.6, 5.6), (2.4, 4.4), 14.2, 23.8, (12.0, 4.2), 0.0),
        ("GAB_bunker_bastion_5", (3.6, 5.6), (2.4, 4.4), 14.2, 23.8, (19.6, 4.2), 0.0),
        ("GAB_bunker_bastion_6", (7.8, 4.8), (6.4, 3.6), 14.2, 22.2, (25.2, 4.6), 0.0),
        ("GAB_bunker_bastion_7", (11.5, 10.2), (10.2, 9.0), 14.2, 20.8, (21.5, 10.2), 0.0),
        ("GAB_bunker_bastion_8", (10.6, 10.6), (9.4, 9.4), Z_FORTRESS_DECK, 25.4, (-7.8, 12.4), 0.0),  # bệ vai trái đỡ Vòm kính Ø 7 m!
    ]
    for bname, b_bot, b_top, bz0, bz1, bxy, brot in bastion_specs:
        sloped_bastion(ctx, bname, b_bot, b_top, bz0, bz1, bxy, ctx.mats["bunker_concrete"], grp, rot_z=brot)

    # Gờ gân bê tông / nẹp đồng chạy dọc mép công sự Khu 9 để bắt sáng sắc nét
    trim_mat = ctx.mats["brass"] if clockwork_mode else ctx.mats["armor_rib"]
    box(ctx, "GAB_fortress_front_parapet_L", (16.5, 0.95, 1.05), (0.8, 3.8, Z_FORTRESS_DECK + 0.45), trim_mat, grp)
    box(ctx, "GAB_fortress_front_parapet_R", (11.0, 0.95, 1.05), (22.0, 6.2, 21.1), trim_mat, grp)

    if clockwork_mode:
        for bx in (-12.2, -5.8, 12.0, 19.6):
            for il in range(6):
                zl = 15.2 + il * 1.15
                yl = 2.65 + il * 0.08
                box(ctx, f"CW_bastion_louver_{int(bx*10)}_{il}", (2.2, 0.36, 0.28), (bx, yl, zl), ctx.mats["brass"], grp)

    # 2. Cổng cầu treo bên trái (`x = -9.2, y = 5.2`) + 2 Cửa hầm sọc vàng-đen mở thẳng về `-Y` (`rot_z = 0.0`!)
    box(ctx, "GAB_central_gate_lintel", (6.6, 2.6, 1.5), (-9.0, 5.2, 20.8), ctx.mats["bunker_concrete"], grp)
    box(ctx, "GAB_central_gate_void", (4.8, 2.4, 5.2), (-9.0, 5.6, 17.5), ctx.mats["tunnel_void"], grp, bevel=0.0)
    if clockwork_mode:
        box(ctx, "CW_central_gate_brass_arch", (6.8, 0.42, 0.45), (-9.0, 3.85, 21.35), ctx.mats["brass"], grp)

    # Cửa hầm đường sắt trên (`x = 15.8, y = 3.5, z = 15.2`) đón đoàn tàu chạy thẳng vào + BIỂN TRỐNG `GAB_tunnel_sign_blank`
    _build_tunnel_portal(
        ctx, "GAB_upper_rail_portal", (RAIL_PORTAL_XY[0], RAIL_PORTAL_XY[1], Z_RAIL_DECK),
        open_w=5.8, open_h=6.2, rot_z=0.0, parent=grp, with_blank_sign=True, clockwork_mode=clockwork_mode,
    )
    # Cửa hầm đường bộ dưới (`x = 21.2, y = 2.0, z = 5.6`) mở thoáng cạnh phải chân cầu cạn đúng `real_hero.jpg` & `clockwork_hero.jpg`
    _build_tunnel_portal(
        ctx, "GAB_lower_road_portal", (21.2, 2.0, Z_LOWER_BASIN),
        open_w=5.4, open_h=5.4, rot_z=0.0, parent=grp, with_blank_sign=False, clockwork_mode=clockwork_mode,
    )
    # Tường chắn dưới vùng trũng tiền cảnh
    box(ctx, "GAB_lower_blast_wall_A", (0.95, 9.2, 3.6), (11.6, -15.5, Z_LOWER_BASIN + 1.8), ctx.mats["bunker_concrete"], grp)
    box(ctx, "GAB_lower_blast_wall_B", (7.6, 0.95, 3.4), (24.8, -14.2, Z_LOWER_BASIN + 1.7), ctx.mats["bunker_concrete"], grp, rot_z=-0.28)

    # 3. Khối bọc thép trung tâm `24 × 18 m`, cao `12 m` (`z = 22.5 -> 34.5 m`) đặt tại `(6.0, 16.5)`
    core_cx, core_cy = 6.0, 16.5
    sloped_bastion(
        ctx, "GAB_armored_core", (24.0, 18.0), (20.4, 15.0),
        Z_FORTRESS_DECK, Z_CORE_TOP, (core_cx, core_cy), ctx.mats["armor_plate"], grp, bevel=0.14,
    )
    # Diềm mái & đai ngang giữa thân giúp khối trung tâm bắt sáng tách lớp 100%
    box(ctx, "GAB_core_mid_belt_front", (22.6, 0.55, 0.65), (core_cx, core_cy - 8.35, 28.6), trim_mat, grp)
    box(ctx, "GAB_core_mid_belt_right", (0.55, 16.6, 0.65), (core_cx + 11.2, core_cy, 28.6), trim_mat, grp)
    box(ctx, "GAB_core_roof_cornice", (21.0, 15.6, 0.62), (core_cx, core_cy, Z_CORE_TOP + 0.25), trim_mat, grp, bevel=0.08)

    # Sườn giáp thép dập nổi lớn mặt tiền & mặt phải (kèm nẹp đồng ở Bản Cơ Khí)
    for irib, rx_off in enumerate((-9.2, -5.6, 5.6, 9.2)):
        sloped_bastion(
            ctx, f"GAB_core_front_rib_{irib}", (2.3, 2.5), (1.7, 1.7),
            Z_FORTRESS_DECK, Z_CORE_TOP + 0.45, (core_cx + rx_off, core_cy - 8.4), ctx.mats["armor_rib"], grp, bevel=0.08,
        )
        if clockwork_mode:
            sloped_bastion(
                ctx, f"CW_core_front_rib_brass_{irib}", (0.52, 2.68), (0.42, 1.86),
                Z_FORTRESS_DECK + 0.1, Z_CORE_TOP + 0.52, (core_cx + rx_off, core_cy - 8.45), ctx.mats["brass"], grp, bevel=0.04,
            )
    for irib, ry_off in enumerate((-5.2, 0.0, 5.2)):
        sloped_bastion(
            ctx, f"GAB_core_side_rib_R_{irib}", (2.5, 2.3), (1.7, 1.7),
            Z_FORTRESS_DECK, Z_CORE_TOP + 0.45, (core_cx + 11.3, core_cy + ry_off), ctx.mats["armor_rib"], grp, bevel=0.08,
        )
        if clockwork_mode:
            sloped_bastion(
                ctx, f"CW_core_side_rib_brass_{irib}", (2.68, 0.52), (1.86, 0.42),
                Z_FORTRESS_DECK + 0.1, Z_CORE_TOP + 0.52, (core_cx + 11.35, core_cy + ry_off), ctx.mats["brass"], grp, bevel=0.04,
            )

    # Cửa hangar trung tâm (viền sọc vàng đen) & đường dốc thép sáng (`GAB_core_front_ramp`)
    box(ctx, "GAB_core_hangar_frame", (7.2, 2.0, 5.8), (core_cx - 0.6, core_cy - 8.6, 26.2), trim_mat, grp)
    box(ctx, "GAB_core_hangar_hazard_trim", (6.2, 1.85, 0.65), (core_cx - 0.6, core_cy - 8.8, 28.6), ctx.mats["hazard"], grp)
    box(ctx, "GAB_core_hangar_void", (5.4, 1.7, 4.4), (core_cx - 0.6, core_cy - 8.3, 25.6), ctx.mats["tunnel_void"], grp, bevel=0.0)
    bm_ramp = bmesh.new()
    bmesh.ops.create_cube(bm_ramp, size=1.0)
    bmesh.ops.scale(bm_ramp, vec=(4.8, 7.0, 0.52), verts=bm_ramp.verts)
    bmesh.ops.rotate(bm_ramp, matrix=Matrix.Rotation(math.radians(-25.0), 3, "X"), verts=bm_ramp.verts)
    bmesh.ops.translate(bm_ramp, vec=(core_cx - 0.6, core_cy - 11.6, 24.1), verts=bm_ramp.verts)
    _link(ctx, bm_ramp, "GAB_core_front_ramp", ctx.mats["radar_metal"], grp, uv_scale=0.35)

    # 4. Vòm quan sát kính khung Ø 7 m trên vai trái `(-7.8, 12.4, 25.4)` & Sân trực thăng `9 × 9 m` bên phải `(19.6, 15.2)`
    _build_observatory_dome(ctx, (-7.8, 12.4, 25.4), grp, clockwork_mode=clockwork_mode)

    sloped_bastion(ctx, "GAB_helipad_subbunker", (9.8, 9.8), (9.0, 9.0), Z_FORTRESS_DECK, 26.8, (19.6, 15.2), ctx.mats["armor_plate"], grp)
    box(ctx, "GAB_helipad_deck", (9.0, 9.0, 0.50), (19.6, 15.2, 27.05), ctx.mats["helipad"], grp, bevel=0.08, uv_scale=0.111)

    # 5. Tháp Ra-đa + Chảo Parabol Ø 11 m (`R = 5,5 m`) hướng 3/4 về camera + 3 cột ăng-ten giàn (đỉnh `z = 52,0 m`)
    rt_x, rt_y = RADAR_TOWER_XY
    sloped_bastion(ctx, "GAB_radar_tower_pedestal", (9.8, 9.0), (7.8, 7.4), Z_CORE_TOP, 40.6, (rt_x, rt_y), ctx.mats["bunker_concrete"], grp)
    box(ctx, "GAB_radar_tower_upper", (5.8, 5.6, 3.6), (rt_x, rt_y + 0.4, 42.2), ctx.mats["armor_plate"], grp)
    box(ctx, "GAB_radar_emblem_frame", (2.6, 0.40, 2.9), (rt_x, rt_y - 4.15, 37.8), ctx.mats["brass"], grp)
    if clockwork_mode:
        box(ctx, "CW_radar_pedestal_brass_collar", (8.2, 7.8, 0.48), (rt_x, rt_y, 40.55), ctx.mats["brass"], grp)

    dish_asm = group(ctx, "GAB_radar_dish_assembly", grp)
    refs["radar_dish_assembly"] = dish_asm

    box(ctx, "GAB_radar_yoke_base", (4.4, 4.4, 0.85), (rt_x, rt_y, Z_RADAR_PIVOT + 0.42), trim_mat, dish_asm)
    box(ctx, "GAB_radar_counterweight", (4.4, 3.6, 2.8), (rt_x - 1.2, rt_y + 2.8, Z_RADAR_PIVOT + 3.6), ctx.mats["armor_plate"], dish_asm, rot_z=CAM_YAW)

    # Lòng chảo parabol Ø 11 m (`R = 5,5 m`) có vành mép sắc nét + 12 sườn nan hoa nổi trong lòng chảo
    bm_dish = bmesh.new()
    segs_d, rings_d = 32, 8
    r_dish = 5.5
    depth_dish = 2.25
    d_rings = []
    for ir in range(rings_d + 1):
        u = ir / rings_d
        rr = max(0.08, r_dish * u)
        yy_local = -depth_dish * (1.0 - u * u)
        d_rings.append([
            bm_dish.verts.new((rr * math.cos(2.0 * math.pi * k / segs_d), yy_local, rr * math.sin(2.0 * math.pi * k / segs_d)))
            for k in range(segs_d)
        ])
    d_back = []
    for ir in range(rings_d + 1):
        u = ir / rings_d
        rr = max(0.08, r_dish * u)
        yy_local = -depth_dish * (1.0 - u * u) + 0.28
        d_back.append([
            bm_dish.verts.new((rr * math.cos(2.0 * math.pi * k / segs_d), yy_local, rr * math.sin(2.0 * math.pi * k / segs_d)))
            for k in range(segs_d)
        ])
    for ir in range(rings_d):
        for k in range(segs_d):
            kn = (k + 1) % segs_d
            bm_dish.faces.new([d_rings[ir][k], d_rings[ir + 1][k], d_rings[ir + 1][kn], d_rings[ir][kn]])
            bm_dish.faces.new([d_back[ir][k], d_back[ir][kn], d_back[ir + 1][kn], d_back[ir + 1][k]])
    for k in range(segs_d):
        kn = (k + 1) % segs_d
        bm_dish.faces.new([d_rings[-1][k], d_back[-1][k], d_back[-1][kn], d_rings[-1][kn]])

    dish_yaw = CAM_YAW - 0.08  # góc nghiêng 3/4 nhìn thẳng ra camera hero như Concept
    tilt_mat = Euler((math.radians(-19.0), 0.0, dish_yaw), "XYZ").to_matrix()
    dish_center = Vector((rt_x + 1.1, rt_y - 1.3, Z_RADAR_PIVOT + 3.5))
    bmesh.ops.rotate(bm_dish, matrix=tilt_mat, verts=bm_dish.verts)
    bmesh.ops.translate(bm_dish, vec=dish_center, verts=bm_dish.verts)
    dish_mat = ctx.mats["brass"] if clockwork_mode else ctx.mats["radar_metal"]
    # smooth=False để mép vành parabol & các ô tấm kim loại phản xạ rõ độ lõm của chảo (không bị nhìn nhầm thành quả cầu!)
    _link(ctx, bm_dish, "GAB_radar_dish", dish_mat, dish_asm, uv_scale=0.18, smooth=False)

    # Vành gờ mép chảo & 8 sườn nan hoa nổi trong lòng chảo để nhấn rõ độ lõm 3/4
    dish_rib_mat = ctx.mats["armor_rib"] if not clockwork_mode else ctx.mats["concrete_dark"]
    rim_pts = [
        tuple(dish_center + (tilt_mat @ Vector((r_dish * math.cos(2.0 * math.pi * k / 28.0), -0.04, r_dish * math.sin(2.0 * math.pi * k / 28.0)))))
        for k in range(29)
    ]
    kit.add_curved_vein_polyline(ctx.scene, "GAB_radar_dish_rim_collar", rim_pts, 0.16, 0.16, dish_rib_mat, dish_asm, sides=6, uv_scale=0.5)
    mid_ring_pts = [
        tuple(dish_center + (tilt_mat @ Vector((r_dish * 0.56 * math.cos(2.0 * math.pi * k / 24.0), -depth_dish * (1.0 - 0.56 * 0.56) - 0.04, r_dish * 0.56 * math.sin(2.0 * math.pi * k / 24.0)))))
        for k in range(25)
    ]
    kit.add_curved_vein_polyline(ctx.scene, "GAB_radar_dish_mid_ring", mid_ring_pts, 0.08, 0.08, dish_rib_mat, dish_asm, sides=5, uv_scale=0.5)
    for irad in range(8):
        ang_r = 2.0 * math.pi * irad / 8.0
        r_pts = [
            tuple(dish_center + (tilt_mat @ Vector((r_dish * u * math.cos(ang_r), -depth_dish * (1.0 - u * u) - 0.05, r_dish * u * math.sin(ang_r)))))
            for u in (0.12, 0.42, 0.72, 0.98)
        ]
        kit.add_curved_vein_polyline(ctx.scene, f"GAB_radar_dish_inner_rib_{irad}", r_pts, 0.075, 0.075, dish_rib_mat, dish_asm, sides=5, uv_scale=0.5)

    # Đầu thu hội tụ 3 chân (`GAB_radar_feed_horn`) phía trước lòng chảo
    fwd_dish = tilt_mat @ Vector((0.0, -1.0, 0.0))
    horn_pt = dish_center + fwd_dish * 3.85
    box(ctx, "GAB_radar_feed_horn", (0.86, 0.86, 0.86), (horn_pt.x, horn_pt.y, horn_pt.z), dish_rib_mat, dish_asm, bevel=0.12)
    for k in range(3):
        ang = 2.0 * math.pi * k / 3.0 + math.pi / 6.0
        rim_local = Vector((r_dish * 0.78 * math.cos(ang), -0.32, r_dish * 0.78 * math.sin(ang)))
        rim_w = dish_center + (tilt_mat @ rim_local)
        strut(ctx, f"GAB_radar_feed_strut_{k}", (rim_w.x, rim_w.y, rim_w.z), (horn_pt.x, horn_pt.y, horn_pt.z), 0.11, dish_rib_mat, dish_asm, sides=6)

    # 3 cột ăng-ten giàn thanh (Mast 0 đạt đúng `z = 52,0 m`, Mast 2 bên vai phải mang cụm trống vi ba nổi rõ)
    _build_lattice_antenna(ctx, "GAB_antenna_mast_0", (rt_x + 0.4, rt_y + 2.2, 43.8), Z_APEX_ANTENNA, 0.58, grp, with_drums=False, clockwork_mode=clockwork_mode)
    _build_lattice_antenna(ctx, "GAB_antenna_mast_1", (rt_x + 2.6, rt_y + 1.8, 40.6), 49.8, 0.55, grp, with_drums=False, clockwork_mode=clockwork_mode)
    _build_lattice_antenna(ctx, "GAB_antenna_mast_2", (15.4, 13.6, Z_CORE_TOP), 46.2, 0.86, grp, with_drums=True, clockwork_mode=clockwork_mode)

    return refs


# ---------------- 5. Hai Tua-bin Gió bên cánh phải (cánh 14 m, rô-to quay đồng bộ) ----------------

def _build_single_wind_turbine(
    ctx: Ctx,
    idx: int,
    base_xyz: tuple[float, float, float],
    hub_z: float,
    parent: bpy.types.Object,
    clockwork_mode: bool = False,
) -> bpy.types.Object:
    """Dựng tháp tua-bin côn tròn + gondola + rô-to 3 cánh dài 7 m (sải Ø 14 m) quay quanh `TURBINE_AXIS`."""
    tgrp = group(ctx, f"GAB_wind_turbine_{idx}_grp", parent)
    bx, by, bz = base_xyz
    tower_h = hub_z - bz

    lathe(
        ctx, f"GAB_turbine_tower_{idx}",
        [
            (1.68, bz),
            (1.56, bz + 1.3),
            (1.20, bz + 1.4),
            (0.98, bz + tower_h * 0.50),
            (0.76, hub_z - 0.6),
            (0.72, hub_z),
        ],
        20, (bx, by, 0.0),
        ctx.mats["armor_rib"] if clockwork_mode else ctx.mats["turbine_white"],
        tgrp,
    )
    if clockwork_mode:
        for ib, fz in enumerate((0.24, 0.50, 0.76, 0.94)):
            lathe(
                ctx, f"CW_turbine_{idx}_band_{ib}",
                [(1.14 - 0.25 * fz, bz + tower_h * fz - 0.24), (1.14 - 0.25 * fz, bz + tower_h * fz + 0.24)],
                20, (bx, by, 0.0), ctx.mats["brass"], tgrp,
            )

    ax = Vector(TURBINE_AXIS).normalized()       # (0.6, -0.8, 0.0)
    u_perp = Vector((-ax.y, ax.x, 0.0))          # (0.8, 0.6, 0.0)
    v_up = Vector((0.0, 0.0, 1.0))
    nacelle_yaw = math.atan2(ax.y, ax.x)

    nac_c = Vector((bx, by, hub_z)) - ax * 0.65
    box(
        ctx, f"GAB_turbine_nacelle_{idx}",
        (3.5, 1.72, 1.72), (nac_c.x, nac_c.y, nac_c.z),
        ctx.mats["armor_plate"] if clockwork_mode else ctx.mats["turbine_white"],
        tgrp, rot_z=nacelle_yaw, bevel=0.14,
    )
    if clockwork_mode:
        # Khung giá hộp số đồng hở trên đỉnh tháp tua-bin đúng `clockwork_hero.jpg`
        box(
            ctx, f"CW_turbine_gearbox_frame_{idx}",
            (3.75, 1.95, 0.34), (nac_c.x, nac_c.y, nac_c.z - 0.75),
            ctx.mats["brass"], tgrp, rot_z=nacelle_yaw, bevel=0.05,
        )
        box(
            ctx, f"CW_turbine_gearbox_arch_{idx}",
            (2.8, 1.92, 0.32), (nac_c.x, nac_c.y, nac_c.z + 0.82),
            ctx.mats["brass"], tgrp, rot_z=nacelle_yaw, bevel=0.05,
        )

    hub_pos = Vector((bx, by, hub_z)) + ax * 1.45
    rotor_emp = group(ctx, f"GAB_turbine_rotor_{idx}", parent)

    bm_hub = bmesh.new()
    bmesh.ops.create_icosphere(bm_hub, subdivisions=2, radius=0.90)
    bmesh.ops.translate(bm_hub, vec=hub_pos + ax * 0.25, verts=bm_hub.verts)
    _link(ctx, bm_hub, f"GAB_turbine_hub_{idx}", ctx.mats["brass"] if clockwork_mode else ctx.mats["turbine_white"], rotor_emp, smooth=True)

    base_phase = math.radians(18.0 if idx == 1 else 42.0)
    for ib in range(3):
        ang = base_phase + 2.0 * math.pi * ib / 3.0
        radial = u_perp * math.cos(ang) + v_up * math.sin(ang)
        chord_dir = (-u_perp * math.sin(ang) + v_up * math.cos(ang)) * 0.88 + ax * 0.25

        if not clockwork_mode:
            bm_bl = bmesh.new()
            stations = [
                (0.55, 0.40, 0.16),
                (1.80, 0.65, 0.14),
                (3.60, 0.50, 0.10),
                (5.40, 0.34, 0.07),
                (TURBINE_BLADE_LEN, 0.15, 0.04),
            ]
            st_rings = []
            for r_dist, half_c, half_t in stations:
                c_pt = hub_pos + radial * r_dist
                st_rings.append([
                    bm_bl.verts.new(c_pt - chord_dir * half_c - ax * half_t),
                    bm_bl.verts.new(c_pt + chord_dir * half_c - ax * half_t * 0.6),
                    bm_bl.verts.new(c_pt + chord_dir * half_c + ax * half_t * 0.6),
                    bm_bl.verts.new(c_pt - chord_dir * half_c + ax * half_t),
                ])
            bm_bl.faces.new(list(reversed(st_rings[0])))
            bm_bl.faces.new(st_rings[-1])
            for i_s in range(len(st_rings) - 1):
                for k in range(4):
                    kn = (k + 1) % 4
                    bm_bl.faces.new([st_rings[i_s][k], st_rings[i_s][kn], st_rings[i_s + 1][kn], st_rings[i_s + 1][k]])
            _link(ctx, bm_bl, f"GAB_turbine_blade_{idx}_{ib}", ctx.mats["turbine_white"], rotor_emp, uv_scale=0.35)
        else:
            p_root1 = hub_pos + radial * 0.72 - chord_dir * 0.42
            p_root2 = hub_pos + radial * 0.72 + chord_dir * 0.42
            p_tip1 = hub_pos + radial * TURBINE_BLADE_LEN - chord_dir * 0.16
            p_tip2 = hub_pos + radial * TURBINE_BLADE_LEN + chord_dir * 0.16
            strut(ctx, f"CW_turbine_sparA_{idx}_{ib}", tuple(p_root1), tuple(p_tip1), 0.10, ctx.mats["brass"], rotor_emp, sides=6)
            strut(ctx, f"CW_turbine_sparB_{idx}_{ib}", tuple(p_root2), tuple(p_tip2), 0.10, ctx.mats["brass"], rotor_emp, sides=6)
            for irung in range(1, 8):
                fr = irung / 8.0
                pa = p_root1.lerp(p_tip1, fr)
                pb = p_root2.lerp(p_tip2, fr)
                strut(ctx, f"CW_turbine_rung_{idx}_{ib}_{irung}", tuple(pa), tuple(pb), 0.068, ctx.mats["brass"], rotor_emp, sides=5)

    return rotor_emp


def build_wind_turbines(ctx: Ctx, parent: bpy.types.Object, clockwork_mode: bool = False) -> dict[str, bpy.types.Object]:
    r1 = _build_single_wind_turbine(ctx, 1, TURBINE_1_BASE, TURBINE_1_HUB_Z, parent, clockwork_mode=clockwork_mode)
    r2 = _build_single_wind_turbine(ctx, 2, TURBINE_2_BASE, TURBINE_2_HUB_Z, parent, clockwork_mode=clockwork_mode)
    return {"turbine_rotor_1": r1, "turbine_rotor_2": r2}


# ---------------- 6. Cầu cạn đường sắt 5 trụ, Đoàn tàu diesel 3 toa 22 m & Nhà nhỏ/Xe/Thùng ----------------

def _build_diesel_train_fallback_mesh(ctx: Ctx) -> bpy.types.Mesh:
    bm = bmesh.new()

    def _add_part(sz, tr, rot_eu=(0.0, 0.0, 0.0), bev=0.04):
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=sz, verts=sub.verts)
        if bev > 0.0:
            bmesh.ops.bevel(sub, geom=sub.edges[:], offset=min(bev, min(sz) * 0.2), segments=1, affect="EDGES")
        if any(rot_eu):
            bmesh.ops.rotate(sub, matrix=Euler(rot_eu, "XYZ").to_matrix(), verts=sub.verts)
        bmesh.ops.translate(sub, vec=tr, verts=sub.verts)
        vmap = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            bm.faces.new([vmap[v] for v in f.verts])
        sub.free()

    _add_part((7.6, 2.75, 0.55), (-7.1, 0.0, 0.72))
    _add_part((1.9, 2.35, 1.55), (-9.8, 0.0, 1.72))
    _add_part((2.0, 2.65, 2.35), (-8.0, 0.0, 2.15))
    _add_part((3.6, 2.30, 2.05), (-5.2, 0.0, 2.00))
    _add_part((0.65, 2.70, 0.62), (-10.85, 0.0, 0.52), (0.0, 0.28, 0.0))
    _add_part((1.4, 1.6, 0.30), (-5.0, 0.0, 3.15))

    for cx_car in (0.65, 7.65):
        _add_part((6.5, 2.68, 0.45), (cx_car, 0.0, 0.70))
        _add_part((6.4, 2.62, 2.45), (cx_car, 0.0, 2.12))
        _add_part((6.46, 2.05, 0.26), (cx_car, 0.0, 3.42))
        _add_part((1.45, 2.74, 2.05), (cx_car, 0.0, 2.10))

    _add_part((0.9, 0.55, 0.35), (-2.95, 0.0, 0.68))
    _add_part((0.9, 0.55, 0.35), (4.15, 0.0, 0.68))
    for bx_bogie in (-9.3, -4.9, -1.4, 2.7, 5.6, 9.7):
        _add_part((1.75, 2.35, 0.52), (bx_bogie, 0.0, 0.34), bev=0.06)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("GAB_diesel_train_fallback_mesh")
    bm.to_mesh(mesh)
    bm.free()
    tmp = bpy.data.objects.new("_gab_train_uv_tmp", mesh)
    ctx.scene.collection.objects.link(tmp)
    kit.apply_box_uv_and_mat(tmp, ctx.mats["train_loco"], uv_scale=0.28)
    ctx.scene.collection.objects.unlink(tmp)
    bpy.data.objects.remove(tmp)
    return mesh


def build_viaduct_train_and_props(
    ctx: Ctx,
    parent: bpy.types.Object,
    clockwork_mode: bool = False,
    train_parent: bpy.types.Object | None = None,
) -> dict[str, bpy.types.Object]:
    """Dựng cầu cạn đường sắt 5 trụ H-frame chạy song song trục `+Y` cùng cầu treo đỏ,
    đoàn tàu diesel 3 toa dài 22 m chui thẳng vào cửa hầm trên, cùng 4 nhà bê tông nhỏ, 3 xe & 12 cụm thùng."""
    grp = group(ctx, "GAB_viaduct_and_props_grp", parent)
    u_r = Vector(RAIL_DIR)                    # (0.0, +1.0, 0.0)
    v_r = Vector((-u_r.y, u_r.x, 0.0))        # (-1.0, 0.0, 0.0)
    p0 = Vector((RAIL_START_XY[0], RAIL_START_XY[1], Z_RAIL_DECK))

    # 1. Cầu cạn đường sắt trên cao (`s = -1.2 .. 36.8 m` -> `y = -31.7 .. +6.3 m`, chui sâu vào lòng cửa hầm trên)
    viad_len = 38.0
    c_viad = p0 + u_r * (-1.2 + viad_len * 0.5)
    box(ctx, "GAB_railway_viaduct_deck", (viad_len, 3.8, 0.78), (c_viad.x, c_viad.y, Z_RAIL_DECK - 0.39), ctx.mats["bunker_concrete"], grp, rot_z=RAIL_YAW)
    par_mat = ctx.mats["brass"] if clockwork_mode else ctx.mats["concrete_dark"]
    for sgn, sfx in ((-1.0, "L"), (1.0, "R")):
        par_off = v_r * (sgn * 1.80)
        box(ctx, f"GAB_viaduct_parapet_{sfx}", (viad_len, 0.30, 0.68), (c_viad.x + par_off.x, c_viad.y + par_off.y, Z_RAIL_DECK + 0.20), par_mat, grp, rot_z=RAIL_YAW)
        rail_off = v_r * (sgn * 0.78)
        box(ctx, f"GAB_viaduct_steel_rail_{sfx}", (viad_len, 0.15, 0.20), (c_viad.x + rail_off.x, c_viad.y + rail_off.y, Z_RAIL_DECK + 0.10), ctx.mats["rusted_steel"], grp, rot_z=RAIL_YAW)

    # Đầu dầm thép gãy nhô ra ở mũi trước cầu cạn sát mũi dưới tiền cảnh (`y = -31.7 .. -33.6`)
    for sgn, sfx in ((-0.92, "L"), (0.92, "R")):
        st_pt = p0 + u_r * (-2.1) + v_r * sgn
        box(ctx, f"GAB_viaduct_broken_tip_{sfx}", (2.2, 0.38, 0.58), (st_pt.x, st_pt.y, Z_RAIL_DECK - 0.36), ctx.mats["rusted_steel"], grp, rot_z=RAIL_YAW)

    # Đúng 5 trụ đỡ cầu cạn (`GAB_rail_pier_0..4`) đứng thẳng hàng dọc trục +Y từ vùng trũng `z = 5.6 m` lên `z = 14.85 m`
    pier_stations = [2.2, 8.4, 14.6, 20.8, 27.0]
    for ip, s_pier in enumerate(pier_stations):
        pc = p0 + u_r * s_pier
        pier_grp = group(ctx, f"GAB_rail_pier_{ip}", grp)
        pier_h = (Z_RAIL_DECK - 0.65) - Z_LOWER_BASIN
        z_mid = Z_LOWER_BASIN + pier_h * 0.5
        for sgn, sfx in ((-1.0, "L"), (1.0, "R")):
            lp = pc + v_r * (sgn * 1.24)
            box(ctx, f"GAB_rail_pier_{ip}_col_{sfx}", (0.94, 0.84, pier_h), (lp.x, lp.y, z_mid), ctx.mats["bunker_concrete"], pier_grp, rot_z=RAIL_YAW)
        box(ctx, f"GAB_rail_pier_{ip}_cap", (1.32, 3.85, 0.88), (pc.x, pc.y, Z_RAIL_DECK - 0.92), ctx.mats["bunker_concrete"], pier_grp, rot_z=RAIL_YAW)
        box(ctx, f"GAB_rail_pier_{ip}_tie", (0.76, 2.55, 0.58), (pc.x, pc.y, Z_LOWER_BASIN + pier_h * 0.54), par_mat, pier_grp, rot_z=RAIL_YAW)

    # 2. Đoàn tàu diesel + 2 toa hàng dài 22,0 m (`GAB_diesel_train`)
    # Bản Thật: đặt tại s = 18,5 m (`y = -12,0 m`, mũi tàu vừa chuẩn bị chui vào miệng cửa hầm trên `y = +3,5 m`!).
    # Bản Cơ Khí: đặt tại s = 10,5 m (`y = -20,0 m`) để nhịp 10..34 thanh răng `r_train` đẩy tàu tiến đúng +12,0 m tới s = 22,5 m (`y = -8,0 m`, mũi tàu tiến sâu vào cửa hầm!).
    s_train0 = 10.5 if clockwork_mode else 18.5
    t_pos = p0 + u_r * s_train0
    eff_train_parent = train_parent if train_parent is not None else grp

    train_sc = import_sculpt(
        ctx, "e8a_diesel_train", "GAB_diesel_train", target_height=3.6,
        max_tris=40_000, align_long_axis_x=True, target_length_x=22.0,
    )
    if train_sc is not None:
        train_obj = place_oriented_sculpt(
            ctx, train_sc.data, "GAB_diesel_train",
            (t_pos.x, t_pos.y, Z_RAIL_DECK + 0.14), RAIL_YAW, eff_train_parent, reuse_obj=train_sc,
        )
    else:
        t_mesh = _build_diesel_train_fallback_mesh(ctx)
        train_obj = place_oriented_sculpt(
            ctx, t_mesh, "GAB_diesel_train",
            (t_pos.x, t_pos.y, Z_RAIL_DECK + 0.14), RAIL_YAW, eff_train_parent,
        )

    # 3. 4 nhà bê tông nhỏ (`GAB_shack_0..3`), 3 xe cơ giới (`GAB_vehicle_0..2`) & 12 cụm thùng hàng (`GAB_cargo_prop_0..11`)
    shack_specs = [
        ((27.8, -28.8, Z_LOWER_BASIN), (4.2, 3.6, 2.9), 0.0),     # nhà nhỏ ngay mũi tiền cảnh dưới cùng đúng Concept!
        ((21.2, -26.5, Z_LOWER_BASIN), (3.8, 3.4, 2.7), 0.0),
        ((29.2, -6.2, Z_LOWER_BASIN), (4.0, 3.6, 4.2), 0.0),      # nhà trạm gác sát cửa hầm dưới bên phải
        ((21.5, 9.8, 20.8), (4.8, 3.8, 2.9), 0.0),
    ]
    for idx, (sloc, ssz, srot) in enumerate(shack_specs):
        box(ctx, f"GAB_shack_{idx}", ssz, (sloc[0], sloc[1], sloc[2] + ssz[2] * 0.5), ctx.mats["bunker_concrete"], grp, rot_z=srot)
        box(ctx, f"GAB_shack_{idx}_roof_rim", (ssz[0] + 0.28, ssz[1] + 0.28, 0.30), (sloc[0], sloc[1], sloc[2] + ssz[2] + 0.12), par_mat, grp, rot_z=srot)
        box(ctx, f"GAB_shack_{idx}_door", (0.90, 0.20, 1.70), (sloc[0], sloc[1] - ssz[1] * 0.5, sloc[2] + 0.85), ctx.mats["tunnel_void"], grp, rot_z=srot, bevel=0.0)

    # Xe 0: Xe ủi/xúc bọc thép sơn vàng công nghiệp trên thềm mặt tiền Khu 9
    v0 = group(ctx, "GAB_vehicle_0", grp)
    box(ctx, "GAB_vehicle_0_body", (4.4, 2.4, 1.70), (13.4, 6.8, Z_FORTRESS_DECK + 1.08), ctx.mats["dozer_yellow"], v0, rot_z=-0.42)
    box(ctx, "GAB_vehicle_0_cab", (1.9, 1.85, 1.30), (13.9, 7.1, Z_FORTRESS_DECK + 2.30), ctx.mats["armor_plate"], v0, rot_z=-0.42)
    box(ctx, "GAB_vehicle_0_blade", (0.50, 2.8, 1.20), (11.2, 5.8, Z_FORTRESS_DECK + 0.74), ctx.mats["dozer_yellow"], v0, rot_z=-0.42)

    # Xe 1: Xe bọc thép vận tải 6 bánh ở sân dưới trước cửa hầm đường bộ
    v1 = group(ctx, "GAB_vehicle_1", grp)
    box(ctx, "GAB_vehicle_1_hull", (4.9, 2.3, 1.60), (22.8, -8.5, Z_LOWER_BASIN + 1.08), ctx.mats["armor_plate"], v1, rot_z=1.35)
    box(ctx, "GAB_vehicle_1_turret", (1.7, 1.45, 0.68), (22.8, -8.3, Z_LOWER_BASIN + 2.08), ctx.mats["armor_rib"], v1, rot_z=1.35)

    # Xe 2: Khung xe cháy gỉ dưới chân cầu cạn tiền cảnh
    v2 = group(ctx, "GAB_vehicle_2", grp)
    box(ctx, "GAB_vehicle_2_wreck", (3.8, 1.85, 1.12), (19.6, -19.8, Z_LOWER_BASIN + 0.66), ctx.mats["rusted_steel"], v2, rot_z=0.58)

    # 12 cụm thùng hàng & phuy nhiên liệu (0 nhân vật)
    crate_spots = [
        (1.8, 6.2, Z_FORTRESS_DECK), (3.4, 6.0, Z_FORTRESS_DECK), (9.2, 6.4, Z_FORTRESS_DECK),
        (10.6, 6.8, Z_FORTRESS_DECK), (-2.2, 6.8, Z_FORTRESS_DECK), (17.5, 8.2, 20.8),
        (24.6, 8.2, 20.8), (-1.2, 4.8, Z_PLATEAU + 0.5), (8.4, 4.6, Z_PLATEAU + 0.5),
        (24.2, -29.8, Z_LOWER_BASIN), (26.5, -18.2, Z_LOWER_BASIN), (19.8, -6.2, Z_LOWER_BASIN),
    ]
    for ic, (cx_p, cy_p, cz_p) in enumerate(crate_spots):
        box(
            ctx, f"GAB_cargo_prop_{ic}",
            (1.18, 0.95, 0.90), (cx_p, cy_p, cz_p + 0.45),
            ctx.mats["dozer_yellow"] if ic % 3 == 0 else ctx.mats["train_boxcar"],
            grp, rot_z=0.27 * ic,
        )

    return {"diesel_train": train_obj}
