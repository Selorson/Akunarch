r"""
Akunarch House A5 — Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi (`sky-sanctum-spire`):
BẢN SIÊU CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ (Chế độ C — `horological_idle`, `8,0 s @ 24 fps`, `0` giật).

Nguồn đối chiếu 1:1:
  `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a5_sky_archipelago_clockwork_hero.jpg` (`1376 × 768`)

Kiến trúc & Cơ cấu chủ đạo (tuân thủ tuyệt đối `SKILL.md` & `KINH_NGHIEM.md §18`, bảo toàn 100% Bản thật):
1. Đài Hỗn Thiên Nghi Đồng Vàng Đa Trục (`CW_arm_ring_0..4` + vành bánh răng chân trời `CW_g_arm_horizon` + Tinh thể sao 7 sắc `CW_rainbow_star_crystal`).
2. Tháp Lồng Cơ Khí Bát Giác 2 Tầng Xoay Ngược Chiều (`CW_tower_tier1_turret`, `CW_tower_tier2_turret`) + 3 vành bánh răng hành tinh lộ sáng
   + Vòm nóc giáp thép xanh viền đồng `CW_tower_crown_cupola` + Trục Vít Phong Lôi trung tâm & 4 trục vít vệ tinh + 4 bánh răng đứng + Con lắc `CW_pendulum`.
3. Sân Quảng Trường Mở 4 Hốc Máy (`CW_plaza_chassis`) + Đại vành răng `CW_g_plaza_master_ring` + 8 bánh răng trung gian + 4 Trụ Tháp Bút xoay ngược chiều bánh đế.
4. Thân Đảo Chính Giáp Đá Kim Khí Chẻ Cạnh (`CW_island_main_hull`) khoét 6 hốc bánh răng vách sườn `360°` (nổi bật đại bánh răng 6 nan hoa `CW_g_cliff_giant`),
   2 đai đồng tán đinh bó đảo + xích truyền động `CW_main_girdle_rings` và **Trụ Đỡ Đảo Chính Dạng Trục Vít Mũi Khoan Khổng Lồ Tự Xoay `CW_main_island_auger`**.
5. Ba Đảo Bay Vệ Tinh (`CW_sat_rig_{nw,ne,se}`) **nhún nhịp nhàng lệch pha `120°`**, mỗi đảo mang 3 bánh răng lộ sáng (mặt đảo + 2 vách đảo),
   mỏm đá giáp đồng đen, **Cổ thụ Bonsai Kim Khí Vàng Champagne `360°` (`CW_bonsai_{nw,ne,se}`, `2-manifold`)** và **Trụ Đỡ Mũi Khoan Vít Xoắn Tự Xoay `CW_sat_auger_{nw,ne,se}`**.
6. Ba Cầu Giàn Thép–Đồng Treo Xích Catenary + Khớp trượt ống lồng đồng `CW_bridge_slide_joint_*` + Thang lớn & Cầu Cảng 3 Nhịp Vòm Tây Nam
   + Phi Thuyền Cánh Cơ Khí `CW_airship_rig` gắn 3 chân vịt mũi khoan đồng tự xoay + 7 cụm Mây Cuộn Bạc Viền Xoắn Ốc Đồng Vàng `CW_scroll_cloud_0..6`.
"""

from __future__ import annotations

import json
import math
import random
import shutil
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
for _p in (str(HERE), str(MONUMENTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import gear_kit_blender as gk  # noqa: E402
from gear_math import outer_radius, root_radius  # noqa: E402
import sky_sanctum_spire_real_parts as rpa  # noqa: E402
import _sky_sanctum_clockwork_superstructures as cws  # noqa: E402

MM = 0.001
C45 = math.sqrt(0.5)


@dataclass(frozen=True)
class MechSatSpec:
    key: str
    az_deg: float
    r_bridge_end: float
    center_xy: tuple[float, float]
    z_deck: float
    r_deck: float
    hull_depth: float
    auger_len: float
    peak_xy: tuple[float, float]
    peak_r: float
    peak_h: float
    bonsai_xy: tuple[float, float]
    bonsai_sweep_deg: float
    bonsai_scale: float


MECH_SATS: dict[str, MechSatSpec] = {
    "nw": MechSatSpec(
        key="nw",
        az_deg=+135.0,
        r_bridge_end=25.60,
        center_xy=(-21.35, 20.35),
        z_deck=+4.28,
        r_deck=5.25,
        hull_depth=7.80,
        auger_len=9.60,
        peak_xy=(-24.45, 22.15),
        peak_r=1.30,
        peak_h=5.20,
        bonsai_xy=(-23.25, 22.05),
        bonsai_sweep_deg=-22.0,
        bonsai_scale=1.36,
    ),
    "ne": MechSatSpec(
        key="ne",
        az_deg=+45.0,
        r_bridge_end=25.35,
        center_xy=(20.65, 20.65),
        z_deck=+1.52,
        r_deck=4.95,
        hull_depth=7.60,
        auger_len=9.40,
        peak_xy=(23.55, 21.65),
        peak_r=1.24,
        peak_h=4.75,
        bonsai_xy=(22.15, 22.85),
        bonsai_sweep_deg=+152.0,
        bonsai_scale=1.24,
    ),
    "se": MechSatSpec(
        key="se",
        az_deg=-45.0,
        r_bridge_end=19.65,
        center_xy=(16.55, -15.65),
        z_deck=-3.12,
        r_deck=5.25,
        hull_depth=8.20,
        auger_len=9.80,
        peak_xy=(19.55, -16.85),
        peak_r=1.24,
        peak_h=3.85,
        bonsai_xy=(18.65, -12.75),
        bonsai_sweep_deg=+12.0,
        bonsai_scale=1.46,
    ),
}

R_BRIDGE_MOUTH = 11.15
R_SW_STAIR_FOOT = 17.58
R_SW_PIER_END = 24.42
Z_SW_PIER = -3.32
Z_SW_LEG_BOT = -8.95


# ==============================================================================
# 1. BẢNG VẬT LIỆU PBR CHẾ TÁC ĐỒNG HỒ SÁNG RÕ (`metallic = 0.56..0.82 <= 0.90`)
# ==============================================================================

def _build_golden_champagne_foliage_material(name: str) -> bpy.types.Material:
    """Tán lá Bonsai kim khí vàng champagne – bạc ấm (`baseColorTexture` 512px, `metallic = 0.62`, xuyên sáng ấm nhẹ <= 0.16)."""
    H, W = 512, 512
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / W
    v = yy / H
    micro = (
        0.50
        + 0.24 * np.sin(2.0 * math.pi * (14.0 * u + 9.0 * v))
        + 0.16 * np.cos(2.0 * math.pi * (29.0 * u - 23.0 * v))
        + 0.10 * np.sin(2.0 * math.pi * (53.0 * u + 41.0 * v))
    )
    micro = np.clip(micro, 0.0, 1.0)
    shade = np.clip(v ** 0.78, 0.0, 1.0)

    top_rgb = np.array([0.96, 0.84, 0.50], dtype=np.float32)
    mid_rgb = np.array([0.82, 0.66, 0.32], dtype=np.float32)
    bot_rgb = np.array([0.38, 0.28, 0.14], dtype=np.float32)

    rgb = (
        bot_rgb[None, None, :] * (1.0 - shade[..., None])
        + (mid_rgb[None, None, :] * (1.0 - micro[..., None]) + top_rgb[None, None, :] * micro[..., None]) * shade[..., None]
    )
    rgba = np.ones((H, W, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(rgb, 0.0, 1.0)
    img = rpa._save_rgba_png(rgba, Path(kit.BAKED_DIR) / f"{name}_albedo.png")

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Metallic"].default_value = 0.62
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Emission Strength"].default_value = 0.15
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_volumetric_cumulus_atlas_material(name: str) -> tuple[bpy.types.Material, float]:
    """Vật liệu Mây Bông 3D Khí Quyển Đa Tầng (`1024x1024` Atlas 2x2 bốn biến thể Cumulus FBM `BLEND`, phi kim `metallic = 0.0`):
    - Cấm tuyệt đối khối đặc `OPAQUE` trắng đục như cục tuyết/bọt cạo râu và cấm tấm phẳng dẹt.
    - Mỗi ô `512x512` trong Atlas 2x2 kết hợp 24 búi bông súp-lơ bất đối xứng + nhiễu xoáy FBM 4 quãng tám tạo tua sương mềm ở rìa,
      tan mượt về `alpha = 0.0` ngay từ `r_tile >= 0.79` (`border_alpha_max == 0.0` trên cả 4 viền ảnh lẫn đường chia ô -> 0 bao giờ lộ cạnh lưới!).
    - Sắc độ tự đổ bóng khí quyển 3 chiều: đỉnh mây bắt nắng ấm kem ngọc `(0.99, 0.97, 0.93)` -> thân mây trắng bạc `(0.84, 0.86, 0.90)`
      -> rãnh mây & đáy ngưng tụ sương lam dịu `(0.55, 0.60, 0.70)` nổi khối tự nhiên trên cả nền trời đêm WebGL lẫn nền sáng."""
    tile_res = 512
    full_res = tile_res * 2
    rgba = np.zeros((full_res, full_res, 4), dtype=np.float32)

    yy, xx = np.mgrid[0:tile_res, 0:tile_res].astype(np.float32) / (tile_res - 1.0)
    dx0 = (xx - 0.5) * 2.0
    dy0 = (yy - 0.5) * 2.0
    rr = np.hypot(dx0, dy0)
    tau = 2.0 * math.pi

    for ty in range(2):
        for tx in range(2):
            t_idx = ty * 2 + tx
            rng_p = random.Random(20261207 + t_idx * 173)
            p1 = rng_p.uniform(0.0, tau)
            p2 = rng_p.uniform(0.0, tau)
            p3 = rng_p.uniform(0.0, tau)

            # Nhiễu xoáy FBM 4 tần số uốn rìa búi bông tự nhiên như hơi nước thật (không bị tròn đều hình học)
            fbm = (
                0.48 * np.sin(tau * (1.6 * xx + 1.2 * yy) + p1) * np.cos(tau * (1.4 * yy - 0.9 * xx) + p2)
                + 0.28 * np.cos(tau * (3.3 * xx - 2.7 * yy) + p2)
                + 0.15 * np.sin(tau * (6.7 * xx + 5.3 * yy) + p3)
                + 0.09 * np.cos(tau * (13.1 * xx - 11.4 * yy) - p1)
            )
            # Trường độ cao mặt cầu hợp nhất 3D (Analytic Sphere-Union Heightfield H1 & H2) của 16 búi mây súp-lơ bất đối xứng:
            # -> Tạo viền mây phân múi bông thật (không nhòe thành vệt bầu dục) + khe rãnh AO tự nhiên ngay tại đường giao giữa các búi mây!
            wx = dx0 + 0.058 * fbm
            wy = dy0 + 0.052 * np.sin(tau * (2.3 * xx + 2.9 * yy) + p3)

            h1 = np.zeros_like(xx)
            h2 = np.zeros_like(xx)

            n_core = 4
            n_lobes = 13 if t_idx > 0 else 11
            for ip in range(n_core + n_lobes):
                if ip < n_core:
                    ang_p = tau * ip / n_core + rng_p.uniform(-0.35, 0.35)
                    dist_p = rng_p.uniform(0.05, 0.19)
                    pr = rng_p.uniform(0.33, 0.41)
                    hp = rng_p.uniform(0.90, 1.00)
                else:
                    k_l = ip - n_core
                    ang_p = tau * k_l / n_lobes + rng_p.uniform(-0.22, 0.22)
                    dist_p = rng_p.uniform(0.26, 0.47)
                    pr = rng_p.uniform(0.18, 0.28)
                    hp = rng_p.uniform(0.60, 0.84)
                px = dist_p * math.cos(ang_p) * rng_p.uniform(0.90, 1.06)
                py = dist_p * math.sin(ang_p) * rng_p.uniform(0.84, 1.02)
                d2 = ((wx - px) ** 2 + (wy - py) ** 2) / (pr ** 2)
                s_i = hp * np.sqrt(np.maximum(0.0, 1.0 - d2))
                better = s_i > h1
                h2 = np.where(better, h1, np.maximum(h2, s_i))
                h1 = np.where(better, s_i, h1)

            # Pháp tuyến 3D thật của chùm vòm mây súp-lơ + khe rãnh AO giữa hai búi bông chồng nhau
            step_uv = 4.0 / tile_res
            gx = (np.roll(h1, -2, axis=1) - np.roll(h1, 2, axis=1)) / step_uv
            gy = (np.roll(h1, -2, axis=0) - np.roll(h1, 2, axis=0)) / step_uv
            nz = np.ones_like(h1) * 0.85
            inv_len = 1.0 / np.sqrt(gx * gx + gy * gy + nz * nz)
            nx_s = -gx * inv_len
            ny_s = -gy * inv_len
            nz_s = nz * inv_len

            # Nắng ấm từ hướng trên-trái (-0.32, +0.56, +0.76) + tán xạ Half-Lambert dưới da mây
            sun_dot = nx_s * (-0.32) + ny_s * 0.56 + nz_s * 0.76
            half_lambert = np.clip(0.50 + 0.50 * sun_dot, 0.0, 1.0) ** 1.15
            crevice = np.exp(-(((h1 - h2) / 0.085) ** 2)) * np.clip(h2 / 0.24, 0.0, 1.0)
            valley_ao = 1.0 - 0.30 * crevice

            shade = np.clip((0.58 * half_lambert + 0.42 * np.clip(h1, 0.0, 1.0)) * valley_ao + 0.04 * fbm, 0.0, 1.0)
            if t_idx == 0:
                shade = shade * 0.76 + 0.06

            wisp_mod = np.clip(0.92 + 0.16 * fbm, 0.65, 1.08)
            outer_fade = np.clip(1.0 - (rr / 0.83) ** 2.4, 0.0, 1.0) ** 1.55
            body_alpha = np.clip(h1 / 0.30, 0.0, 1.0) ** 1.18
            peak_a = 0.86 if t_idx == 0 else 0.91
            alpha_t = np.clip(body_alpha * wisp_mod * outer_fade * 1.04, 0.0, peak_a)
            alpha_t[rr >= 0.83] = 0.0
            # Khóa cứng vành biên 6 px của từng ô 512x512 = 0.0 tuyệt đối để mipmap không bao giờ rò qua đường ghép ô!
            alpha_t[:6, :] = 0.0
            alpha_t[-6:, :] = 0.0
            alpha_t[:, :6] = 0.0
            alpha_t[:, -6:] = 0.0

            bot_rgb = np.array([0.60, 0.66, 0.76], dtype=np.float32)
            mid_rgb = np.array([0.87, 0.90, 0.94], dtype=np.float32)
            top_rgb = np.array([1.00, 0.99, 0.95], dtype=np.float32)

            lo_w = np.clip(shade * 2.0, 0.0, 1.0)[..., None]
            hi_w = np.clip((shade - 0.5) * 2.0, 0.0, 1.0)[..., None]
            rgb_lo = bot_rgb[None, None, :] * (1.0 - lo_w) + mid_rgb[None, None, :] * lo_w
            rgb_t = np.where(shade[..., None] < 0.5, rgb_lo, mid_rgb[None, None, :] * (1.0 - hi_w) + top_rgb[None, None, :] * hi_w)

            y0, y1 = ty * tile_res, (ty + 1) * tile_res
            x0, x1 = tx * tile_res, (tx + 1) * tile_res
            rgba[y0:y1, x0:x1, :3] = np.clip(rgb_t, 0.0, 1.0)
            rgba[y0:y1, x0:x1, 3] = alpha_t

    border_max = float(max(
        rgba[0, :, 3].max(), rgba[-1, :, 3].max(), rgba[:, 0, 3].max(), rgba[:, -1, 3].max(),
        rgba[tile_res - 1:tile_res + 1, :, 3].max(), rgba[:, tile_res - 1:tile_res + 1, 3].max(),
    ))

    orm = np.stack([np.ones((full_res, full_res), dtype=np.float32), np.full((full_res, full_res), 0.86, dtype=np.float32), np.zeros((full_res, full_res), dtype=np.float32)], axis=-1)
    nrm = np.stack([np.zeros((full_res, full_res), dtype=np.float32), np.zeros((full_res, full_res), dtype=np.float32), np.ones((full_res, full_res), dtype=np.float32)], axis=-1)

    ci = rpa._save_rgba_png(rgba, Path(kit.BAKED_DIR) / f"{name}_rgba.png")
    oi = kit.save_np_img(orm, Path(kit.BAKED_DIR) / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, Path(kit.BAKED_DIR) / f"{name}_nor.jpg", is_data=True)
    mat = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.04)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex_base = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image == ci)
    nt.links.new(tex_base.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(tex_base.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.16
    return rpa._nonmetal(mat, 0.16, rough_val=0.86), border_max


def build_horological_materials() -> dict[str, bpy.types.Material]:
    ph = kit.build_polyhaven_gltf_material
    rainbow_mat, _ = rpa._build_rainbow_star_material("CW_rainbow_star")
    cumulus_vol_mat, cumulus_border_alpha = _build_volumetric_cumulus_atlas_material("CW_cumulus_volumetric")

    return {
        "brass_gold": ph(
            "CW_brass_gold", "metal_plate_02",
            base_override_linear=(0.74, 0.52, 0.17), metallic=0.79,
            rough_scale=0.32, rough_bias=0.04, contrast=1.18, ao_strength=0.56, res=1024,
        ),
        "brass_warm": ph(
            "CW_brass_warm", "rusty_metal_03",
            base_override_linear=(0.64, 0.44, 0.15), metallic=0.77,
            rough_scale=0.36, rough_bias=0.04, contrast=1.20, ao_strength=0.58, res=512,
        ),
        "aged_bronze": ph(
            "CW_aged_bronze", "rusty_metal_04",
            base_override_linear=(0.34, 0.25, 0.14), metallic=0.74,
            rough_scale=0.42, rough_bias=0.04, contrast=1.24, ao_strength=0.60, res=512,
        ),
        "copper_pipe": ph(
            "CW_copper_pipe", "rusty_metal_sheet",
            base_override_linear=(0.68, 0.34, 0.17), metallic=0.78,
            rough_scale=0.33, rough_bias=0.03, contrast=1.18, ao_strength=0.54, res=512,
        ),
        "gunmetal": ph(
            "CW_gunmetal", "metal_plate_02",
            base_override_linear=(0.21, 0.21, 0.22), metallic=0.73,
            rough_scale=0.41, rough_bias=0.04, contrast=1.24, ao_strength=0.60, res=1024,
        ),
        "gunmetal_armor": ph(
            "CW_gunmetal_armor", "metal_plate_02",
            base_override_linear=(0.24, 0.25, 0.28), metallic=0.71,
            rough_scale=0.40, rough_bias=0.04, contrast=1.22, ao_strength=0.58, res=512,
        ),
        "steel_walkway": ph(
            "CW_steel_walkway", "metal_plate_02",
            base_override_linear=(0.38, 0.39, 0.40), metallic=0.62,
            rough_scale=0.44, rough_bias=0.04, contrast=1.20, ao_strength=0.54, res=512,
        ),
        "steel_bright": ph(
            "CW_steel_bright", "metal_plate_02",
            base_override_linear=(0.56, 0.58, 0.62), metallic=0.78,
            rough_scale=0.28, rough_bias=0.03, contrast=1.12, res=512,
        ),
        "metallic_cliff": ph(
            "CW_metallic_cliff", "rock_face_03",
            base_override_linear=(0.28, 0.22, 0.17), metallic=0.55,
            rough_scale=0.48, rough_bias=0.05, normal_strength=1.60, contrast=1.50, ao_strength=0.62, res=1024,
        ),
        "silver_cloud": ph(
            "CW_silver_cloud", "metal_plate_02",
            base_override_linear=(0.78, 0.81, 0.86), metallic=0.62,
            rough_scale=0.34, rough_bias=0.03, contrast=1.08, ao_strength=0.40, res=512,
        ),
        "ruby": ph(
            "CW_ruby_jewel", "metal_plate_02",
            base_override_linear=(0.56, 0.04, 0.08), metallic=0.24,
            rough_scale=0.22, rough_bias=0.02, contrast=1.10, res=512,
        ),
        "bronze_bark": ph(
            "CW_bronze_bark", "bark_willow_02",
            base_override_linear=(0.42, 0.31, 0.17), metallic=0.68,
            rough_scale=0.42, normal_strength=1.35, contrast=1.25, res=512,
        ),
        "gold_foliage": _build_golden_champagne_foliage_material("CW_gold_foliage"),
        "cumulus_volumetric": cumulus_vol_mat,
        "_cloud_border_alpha": cumulus_border_alpha,
        "rainbow_star": rainbow_mat,
    }


# ==============================================================================
# 2. ĐỘNG CƠ ĐÚC BÁNH RĂNG ĐỒNG HỒ `2-MANIFOLD` (`ring_hollow`, `spoked_6/8`, `floral_6`, `disc_recessed`)
# ==============================================================================

def build_horological_gear(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    spec: dict,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Đúc bánh răng thân khai `2-manifold` kín 100% (`open_edges == 0`, `non_manifold_edges == 0`)."""
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_mm", 250.0)) * MM
    style = spec.get("style", "spoked_6")

    outline = gk.gear_outline(m, z, samples=5)
    rf_m = root_radius(m, z) * MM
    if style == "ring_hollow":
        hr = float(spec.get("hollow_ratio", 0.88))
        rim_in_m = min(rf_m - 1.6 * m * MM, rf_m * hr)
    else:
        rim_in_m = max(rf_m - 2.35 * m * MM, rf_m * 0.72)
    hub_r_m = max(rim_in_m * 0.25, 1.45 * m * MM)

    bm = bmesh.new()
    n = len(outline)
    a0 = math.atan2(outline[0][1], outline[0][0])

    # 1) Vành răng thân khai ngoài kín 2-manifold
    of = [bm.verts.new((x * MM, y * MM, t * 0.50)) for x, y in outline]
    ob = [bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
    inf = [bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), t * 0.50)) for k in range(n)]
    inb = [bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((of[k], of[j], inf[j], inf[k])).material_index = 0
        bm.faces.new((ob[j], ob[k], inb[k], inb[j])).material_index = 0
        bm.faces.new((of[j], of[k], ob[k], ob[j])).material_index = 0
        bm.faces.new((inf[k], inf[j], inb[j], inb[k])).material_index = 1

    if style == "ring_hollow":
        # Gờ vai đồng bên trong (cách mặt trong 6 mm để giữ 2 vỏ manifold độc lập sạch 100%)
        cws._add_annular_ring_bm(bm, rim_in_m - 0.14, rim_in_m - 0.01, -t * 0.34, t * 0.34, sides=64, mat_idx=1)
    elif style == "disc_recessed":
        rpa._add_prism_bm(bm, (0.0, 0.0), -t * 0.24, t * 0.24, rim_in_m * 0.985, rim_in_m * 0.985, sides=36)
        for f in bm.faces[-108:]:
            f.material_index = 1
        rpa._add_prism_bm(bm, (0.0, 0.0), -t * 0.62, t * 0.62, hub_r_m, hub_r_m, sides=24)
        r_bolt = (hub_r_m + rim_in_m) * 0.56
        for kb in range(6):
            ab = 2.0 * math.pi * kb / 6.0
            rpa._add_prism_bm(bm, (r_bolt * math.cos(ab), r_bolt * math.sin(ab)), -t * 0.36, t * 0.36, m * MM * 0.8, m * MM * 0.8, sides=10)
    else:
        # Moay-ơ trung tâm + chân kính
        rpa._add_prism_bm(bm, (0.0, 0.0), -t * 0.62, t * 0.62, hub_r_m * 1.06, hub_r_m * 1.06, sides=24)
        rpa._add_prism_bm(bm, (0.0, 0.0), -t * 0.74, t * 0.74, hub_r_m * 0.42, hub_r_m * 0.42, sides=16)
        for f in bm.faces[-48:]:
            f.material_index = 1

        if style == "floral_6":
            mid_r = hub_r_m + (rim_in_m - hub_r_m) * 0.48
            ring_w = max(0.05, (rim_in_m - hub_r_m) * 0.09)
            cws._add_annular_ring_bm(bm, mid_r - ring_w * 0.5, mid_r + ring_w * 0.5, -t * 0.32, t * 0.32, sides=42, mat_idx=0)
            spoke_rad = max(0.04, (rim_in_m - hub_r_m) * 0.055)
            for s in range(6):
                ang_b = 2.0 * math.pi * s / 6.0
                L_in = (mid_r - ring_w * 0.55) - hub_r_m * 1.08
                if L_in > 0.05:
                    rc_in = hub_r_m * 1.08 + L_in * 0.5
                    rpa._add_box_bm(bm, Vector((rc_in * math.cos(ang_b), rc_in * math.sin(ang_b), 0.0)), (L_in, spoke_rad * 1.8, t * 0.54), rot_z=ang_b)
                for sgn in (-1.0, 1.0):
                    pts = []
                    for ia in range(7):
                        u = ia / 6.0
                        rr = (mid_r + ring_w * 0.55) + (rim_in_m * 0.985 - (mid_r + ring_w * 0.55)) * u
                        aa = ang_b + sgn * (0.07 + 0.42 * math.sin(u * math.pi * 0.62))
                        pts.append(Vector((rr * math.cos(aa), rr * math.sin(aa), 0.0)))
                    rpa._add_swept_tube_2manifold(bm, pts, [spoke_rad * 0.92] * len(pts), sides=6, bark_flutes=0.0)
        else:
            n_spokes = 8 if style == "spoked_8" else 6
            spoke_w = max(0.06, rim_in_m * 0.088)
            L_sp = max(0.08, rim_in_m * 0.985 - hub_r_m * 1.08)
            rc = hub_r_m * 1.08 + L_sp * 0.5
            for s in range(n_spokes):
                ang = 2.0 * math.pi * s / n_spokes
                rpa._add_box_bm(bm, Vector((rc * math.cos(ang), rc * math.sin(ang), 0.0)), (L_sp, spoke_w, t * 0.56), rot_z=ang)

    return cws.finish_two_mat_obj(
        scene, f"CW_{gid}", bm, mats["brass_gold"], mats["brass_warm"], parent, uv_scale=0.45, smooth=False
    )


def place_gear_at_angle(obj: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> Quaternion:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    q = rot.to_quaternion()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = q
    obj.location = Vector(center_m)
    return q


# ==============================================================================
# 3. ĐẢO CHÍNH GIÁP ĐÁ KIM KHÍ KHOÉT 6 HỐC BÁNH RĂNG, ĐAI ĐỒNG, TRỤC VÍT KHỔNG LỒ & SÂN HỐC MÁY
# ==============================================================================

def _carve_gear_pockets_on_hull(
    hull_ob: bpy.types.Object,
    center_xy: tuple[float, float],
    gear_specs: list[dict],
    min_core_r: float = 2.15,
) -> None:
    """Khoét hốc phẳng gọn gàng vào vách đá kim khí phía sau từng bánh răng vách sườn -> đảm bảo `BVHTree.overlap == 0`
    mà vẫn giữ nguyên 100% cấu trúc lưới `2-manifold` (`open_edges == 0`, `non_manifold_edges == 0`)."""
    if not gear_specs:
        return
    cx, cy = center_xy
    me = hull_ob.data
    for g in gear_specs:
        gc = Vector(g["center_m"])
        n_out = Vector(g["axis"]).normalized()
        # Bảo đảm n_out hướng từ tâm đảo ra ngoài
        rad_vec = Vector((gc.x - cx, gc.y - cy, 0.0))
        if n_out.dot(rad_vec) < 0.0:
            n_out = -n_out
        r_out = outer_radius(float(g["module"]), int(g["teeth"])) * MM
        half_t = float(g.get("thickness_mm", 280.0)) * MM * 0.5
        pocket_r = r_out + 0.36
        feather_r = pocket_r + 0.75
        max_n_proj = -(half_t + 0.22)  # Mặt vách lùi sâu hơn mặt sau bánh răng 22 cm!

        for v in me.vertices:
            d = v.co - gc
            n_proj = d.dot(n_out)
            if n_proj <= max_n_proj:
                continue
            d_plane = (d - n_out * n_proj).length
            if d_plane >= feather_r:
                continue
            if d_plane <= pocket_r:
                target_n = max_n_proj
            else:
                u = (d_plane - pocket_r) / (feather_r - pocket_r)
                w = 0.5 * (1.0 - math.cos(math.pi * u))
                target_n = max_n_proj + w * (n_proj - max_n_proj)
            new_co = v.co + n_out * (target_n - n_proj)
            # Giữ bán kính tối thiểu tới trục tâm đảo để lưới không tự cắt
            rr = math.hypot(new_co.x - cx, new_co.y - cy)
            if rr < min_core_r and rr > 1e-6:
                sc = min_core_r / rr
                new_co.x = cx + (new_co.x - cx) * sc
                new_co.y = cy + (new_co.y - cy) * sc
            v.co = new_co
    me.update()


def build_main_island_plaza_obelisks_and_auger(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> dict[str, bpy.types.Object]:
    out: dict[str, bpy.types.Object] = {}

    # 1) Thân Đảo Chính Giáp Đá Kim Khí Đa Diện (`CW_island_main_hull`, 2-manifold, z = -0.34 .. -19.20 m)
    # Phần dưới z = -14..-31.85 m nhường chỗ cho Trụ Trục Vít Mũi Khoan Đảo Chính Khổng Lồ lộ thiên mạnh mẽ!
    notches_main = [
        (+135.0, 18.0, -3.20, 0.52),
        (+45.0,  18.0, -3.20, 0.52),
        (-45.0,  18.0, -3.50, 0.52),
        (-135.0, 21.0, -4.40, 0.68),
    ]
    hull_main = rpa._build_watertight_floating_island(
        scene,
        "CW_island_main_hull",
        center_xy=(0.0, 0.0),
        z_deck=-0.34,
        z_bot=-19.40,
        r_top_base=12.55,
        seed=1.35,
        abutment_notches=notches_main,
        n_ang=96,
        n_z=24,
        mat=mats["metallic_cliff"],
        parent=mon,
    )
    main_cliff_gears = [g for g in spec["gears"] if g["zone"] == "main_cliff"]
    _carve_gear_pockets_on_hull(hull_main, (0.0, 0.0), main_cliff_gears, min_core_r=3.10)
    out["CW_island_main_hull"] = hull_main

    # 2) Vành Bezel Đồng Vàng Tôn Đại Bánh Răng Vách Trước + 2 Đai Đồng Tán Đinh Bó Đảo & Xích Truyền Lực (`CW_main_girdle_rings`)
    bm_girdle = bmesh.new()
    # Vành bezel đồng ôm ngoài đại bánh răng g_cliff_giant ([1.24, -9.28, -8.65], R_out = 4.35 m -> r_in = 4.46 m > 4.35 m!)
    gc_giant = Vector((1.24, -9.28, -8.65))
    M_giant = gk.axis_matrix((0.309, -0.9511, 0.0))
    cws._add_annular_ring_bm(
        bm_girdle, 4.46, 4.92, -0.26, 0.26, sides=56, mat_idx=0, center=gc_giant, rot_mat=M_giant
    )
    # 2 đai đồng lớn bó ngang phần bụng dưới Đảo Chính (khớp c2 tại y = 585..640!) + ổ bạc đồng đỡ mũi khoan khổng lồ
    cws._add_annular_ring_bm(bm_girdle, 6.20, 7.65, -13.15, -12.68, sides=48, mat_idx=0)
    cws._add_annular_ring_bm(bm_girdle, 5.45, 6.85, -14.35, -13.92, sides=48, mat_idx=1)
    cws._add_annular_ring_bm(bm_girdle, 3.15, 4.55, -17.65, -16.95, sides=36, mat_idx=0)
    # Dây xích 3D thả dọc sườn Đông Nam & Tây Nam từ đai đồng xuống ổ mũi khoan đáy (khớp c2!)
    rpa._add_3d_chain_curve(bm_girdle, Vector((4.85, -5.20, -12.90)), Vector((2.65, -3.10, -21.20)), sag=0.45, link_len=0.42, link_r=0.16, wire_r=0.05)
    rpa._add_3d_chain_curve(bm_girdle, Vector((-4.85, -5.10, -12.90)), Vector((-2.65, -3.05, -21.20)), sag=0.45, link_len=0.42, link_r=0.16, wire_r=0.05)
    out["CW_main_girdle_rings"] = cws.finish_two_mat_obj(
        scene, "CW_main_girdle_rings", bm_girdle, mats["brass_gold"], mats["aged_bronze"], mon, uv_scale=0.38
    )

    # 3) Trụ Đỡ Đảo Chính Dạng Trục Vít Xoắn Đôi / Mũi Khoan Khổng Lồ Tự Xoay (`CW_main_island_auger`, 2-manifold 100%)
    # Vươn từ z = -11.40 m xuống tận đỉnh mũi khoan z = -31.85 m (khớp đúng mốc main_bottom_tip = -31.92 m của camfit_mech!)
    out["CW_main_island_auger"] = cws.build_helical_auger_pillar(
        scene,
        "CW_main_island_auger",
        mats,
        root,
        location=(0.0, 0.0, -11.40),
        length=20.45,
        r_core=1.42,
        r_flute=1.62,
        n_turns=4.5,
        dir_down=True,
        gear_node_fracs=(0.34, 0.56, 0.76),
        n_collar_teeth=22,
        mat_blade_key="brass_gold",
        mat_core_key="gunmetal",
    )

    # 4) Khung Mặt Sân Quảng Trường Mở 4 Hốc Máy (`CW_plaza_chassis`, 2-manifold 100%, 0 chạm bánh răng, blocked_mouths == [])
    bm_plaza = bmesh.new()
    # Đĩa đáy hốc máy tối (z = -0.58 .. -0.32 m, thấp hơn toàn bộ 8 bánh g_plaza_idler [-0.25..-0.03] và g_obelisk [+0.12..+0.36])
    rpa._add_prism_bm(bm_plaza, (0.0, 0.0), -0.58, -0.32, 11.45, 11.55, sides=64)
    for f in bm_plaza.faces:
        f.material_index = 1

    # 4 Lối đi kim khí xuyên tâm ở ±45°, ±135° (r = 7.94 .. 11.28 m -> cách g_plaza_master_ring 7.81 m là 13 cm, cách 8 idler 46 cm!)
    walk_len = 11.28 - 7.94
    walk_rm = 0.5 * (7.94 + 11.28)
    for az_d in (+135.0, +45.0, -45.0, -135.0):
        az = math.radians(az_d)
        ux, uy = math.cos(az), math.sin(az)
        f_idx0 = len(bm_plaza.faces)
        rpa._add_box_bm(bm_plaza, Vector((walk_rm * ux, walk_rm * uy, -0.06)), (walk_len, 2.52, 0.42), rot_z=az)
        for f in bm_plaza.faces[f_idx0:]:
            f.material_index = 1
        # Hai gờ viền đồng dọc mép lối đi
        for sgn in (-1.0, 1.0):
            nx, ny = -uy * sgn, ux * sgn
            rpa._add_box_bm(
                bm_plaza,
                Vector((walk_rm * ux + 1.32 * nx, walk_rm * uy + 1.32 * ny, 0.04)),
                (walk_len, 0.14, 0.28),
                rot_z=az,
            )

    # 4 Vành rãnh đồng bao ngoài 4 bánh răng Trụ Tháp Bút (r_in = 1.76 m > R_out 1.664 m của g_obelisk -> 0 chạm!)
    for ox, oy in ((0.0, -10.18), (10.18, 0.0), (0.0, 10.18), (-10.18, 0.0)):
        cws._add_annular_ring_bm(
            bm_plaza, 1.76, 2.02, -0.30, 0.34, sides=32, mat_idx=0, center=Vector((ox, oy, 0.0))
        )

    # 8 Cung lan can đồng bảo vệ mép sân (`h = 0.88 m`), chừa trống tuyệt đối 4 miệng cầu/thang (±45°, ±135°) và 4 bánh Obelisk!
    parapet_arcs = [
        (13.5, 31.5), (58.5, 76.5), (103.5, 121.5), (148.5, 166.5),
        (193.5, 211.5), (238.5, 256.5), (283.5, 301.5), (328.5, 346.5),
    ]
    for a_start, a_end in parapet_arcs:
        n_seg_p = 5
        for ks in range(n_seg_p):
            a0 = math.radians(a_start + (a_end - a_start) * ks / n_seg_p)
            a1 = math.radians(a_start + (a_end - a_start) * (ks + 1) / n_seg_p)
            am = 0.5 * (a0 + a1)
            rm = 11.24
            seg_len = rm * abs(a1 - a0) * 0.96
            # Chân đặc thấp + tay vịn cao 0.88 m
            rpa._add_box_bm(
                bm_plaza, Vector((rm * math.cos(am), rm * math.sin(am), 0.10)), (0.24, seg_len, 0.32), rot_z=am
            )
            rpa._add_box_bm(
                bm_plaza, Vector((rm * math.cos(am), rm * math.sin(am), 0.82)), (0.20, seg_len, 0.12), rot_z=am
            )
        for a_post in (math.radians(a_start), math.radians(a_end)):
            rpa._add_prism_bm(bm_plaza, (11.24 * math.cos(a_post), 11.24 * math.sin(a_post)), -0.30, 0.92, 0.18, 0.16, sides=8)

    out["CW_plaza_chassis"] = cws.finish_two_mat_obj(
        scene, "CW_plaza_chassis", bm_plaza, mats["brass_gold"], mats["steel_walkway"], mon, uv_scale=0.36
    )

    # 5) 4 Trụ Tháp Bút Giáp Thép Xanh Viền Đồng Vàng Tự Xoay (`CW_obelisk_turret_{S,E,N,W}`, z_local = 0.0 .. 6.32 m đặt tại z = 0.44 m > mặt trên bánh răng 0.36 m!)
    ob_coords = {"S": (0.0, -10.18), "E": (10.18, 0.0), "N": (0.0, 10.18), "W": (-10.18, 0.0)}
    for key_ob, (ox, oy) in ob_coords.items():
        bm_ob = bmesh.new()
        # Đế bát giác đồng
        rpa._add_prism_bm(bm_ob, (0.0, 0.0), 0.0, 0.48, 0.86, 0.74, sides=8, rot0=math.radians(22.5))
        # Thân tháp bút giáp thép xanh 4 cạnh thuôn + chóp kim tự tháp đồng vàng (tổng cao 0.44 + 6.32 = 6.76 m khớp camfit!)
        f0 = len(bm_ob.faces)
        rpa._add_prism_bm(bm_ob, (0.0, 0.0), 0.48, 5.15, 0.72, 0.40, sides=4, rot0=math.radians(45.0))
        for f in bm_ob.faces[f0:]:
            f.material_index = 1
        rpa._add_prism_bm(bm_ob, (0.0, 0.0), 5.15, 6.32, 0.42, 0.02, sides=4, rot0=math.radians(45.0))
        # 4 tấm phù điêu đồng dọc 4 mặt thân tháp bút
        for km in range(4):
            am = math.radians(km * 90.0)
            pts_p = [Vector((0.52 * math.cos(am), 0.52 * math.sin(am), 0.75)), Vector((0.32 * math.cos(am), 0.32 * math.sin(am), 4.85))]
            rpa._add_swept_tube_2manifold(bm_ob, pts_p, [0.10, 0.06], sides=4, bark_flutes=0.0)
        out[f"CW_obelisk_turret_{key_ob}"] = cws.finish_two_mat_obj(
            scene, f"CW_obelisk_turret_{key_ob}", bm_ob, mats["brass_gold"], mats["gunmetal_armor"], root,
            uv_scale=0.45, location=(ox, oy, 0.44)
        )

    return out


# ==============================================================================
# 4. BA ĐẢO BAY VỆ TINH NHÚN NHỊP NHÀNG, TRỤ MŨI KHOAN ĐÁY & BONSAI VÀNG KIM `360°`
# ==============================================================================

def _build_metallic_bonsai_360(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    sat: MechSatSpec,
    parent: bpy.types.Object,
) -> tuple[bpy.types.Object, float]:
    """Dựng Cổ thụ Bonsai kim khí đồng cổ – vàng champagne `2-manifold` (`open_edges == 0`, `non_manifold_edges == 0`),
    `0` ống cành phụ rời, tán phân múi bất đối xứng bung tròn `360°` khi nhìn từ `OVERHEAD 90°` (`xy_aspect >= 0.78`)
    mà vẫn giữ trọn dáng cây uốn gió và khe trời `Ma` ở góc `Hero`!"""
    bx, by = sat.bonsai_xy
    bz = sat.z_deck - 0.06
    sc = sat.bonsai_scale
    sw_rad = math.radians(sat.bonsai_sweep_deg)
    ux, uy = math.cos(sw_rad), math.sin(sw_rad)
    nx, ny = -uy, ux

    bm_wood = bmesh.new()
    bm_leaf = bmesh.new()
    uv_lf = bm_leaf.loops.layers.uv.new("UVMap")

    # Bệ ổ đồng bát giác ôm gốc cây vững chãi trên mặt đảo
    rpa._add_prism_bm(bm_wood, (bx, by), bz - 0.14, bz + 0.22, 0.68 * sc, 0.56 * sc, sides=8)

    trunk_waypoints = [
        (0.00, 0.00, 0.05, 0.40),
        (-0.22, -0.05, 0.72, 0.33),
        (+0.30, +0.10, 1.56, 0.26),
        (+0.98, +0.15, 2.48, 0.20),
        (+0.62, -0.08, 3.46, 0.15),
        (+0.18, +0.05, 4.35, 0.11),
        (+0.42, +0.02, 5.05, 0.065),
    ]
    t_pts = [Vector((bx + (dx * ux + dy * nx) * sc, by + (dx * uy + dy * ny) * sc, bz + dz * sc)) for dx, dy, dz, _r in trunk_waypoints]
    t_rads = [r * sc for *_, r in trunk_waypoints]
    rpa._add_swept_tube_2manifold(bm_wood, t_pts, t_rads, sides=10, bark_flutes=0.11)

    for ir in range(6):
        ra = sw_rad + math.radians(ir * 60.0 + 18.0)
        rx_d, ry_d = math.cos(ra), math.sin(ra)
        r_pts = [
            Vector((bx + 0.12 * rx_d * sc, by + 0.12 * ry_d * sc, bz + 0.36 * sc)),
            Vector((bx + 0.36 * rx_d * sc, by + 0.36 * ry_d * sc, bz + 0.14 * sc)),
            Vector((bx + 0.54 * rx_d * sc, by + 0.54 * ry_d * sc, bz - 0.02 * sc)),
        ]
        rpa._add_swept_tube_2manifold(bm_wood, r_pts, [0.11 * sc, 0.075 * sc, 0.036 * sc], sides=8, bark_flutes=0.06)

    # 12 cụm mây lá 3D tỏa tròn đều cả chiều sâu tia nhìn `360°` (bổ sung vòm tán trước/sau cân bằng `xy_aspect >= 0.80`)
    # Mọi cụm lá đều có cành thật nối liền mạch trực tiếp vào thân `t_pts[anc_i]` (`0` cành lơ lửng!)
    pad_specs = [
        (+2.05, +0.35, 2.38, 1.42, 1.24, 0.36, 13, 3),
        (+2.55, -0.45, 2.95, 1.35, 1.18, 0.34, 12, 3),
        (-1.35, +0.58, 3.02, 1.36, 1.20, 0.36, 12, 3),
        (+1.55, +1.35, 3.55, 1.40, 1.24, 0.36, 13, 4),
        (+0.25, -1.65, 3.65, 1.38, 1.22, 0.35, 13, 4),
        (-0.95, -1.15, 4.15, 1.32, 1.18, 0.35, 12, 4),
        (-0.75, +1.42, 4.25, 1.32, 1.18, 0.35, 12, 5),
        (-0.85, -0.25, 4.45, 1.44, 1.26, 0.38, 13, 5),
        (+1.45, -0.28, 4.58, 1.42, 1.22, 0.36, 13, 5),
        (+0.45, +0.85, 5.10, 1.32, 1.18, 0.35, 11, 6),
        (-0.32, -0.78, 5.18, 1.28, 1.14, 0.34, 11, 6),
        (+0.48, +0.02, 5.65, 1.52, 1.38, 0.40, 14, 6),
    ]
    rng_b = random.Random(2026 + hash(sat.key) % 97)
    leaf_xs: list[float] = []
    leaf_ys: list[float] = []

    for pidx, (pdx, pdy, pdz, prx, pry, prz, n_fl, anc_i) in enumerate(pad_specs):
        p_world = Vector((bx + (pdx * ux + pdy * nx) * sc, by + (pdx * uy + pdy * ny) * sc, bz + pdz * sc))
        anc = t_pts[anc_i]
        mid1 = anc.lerp(p_world, 0.50) + Vector((0.0, 0.0, -0.18 * sc))
        end_b = p_world - Vector((0.0, 0.0, 0.14 * sc))
        rpa._add_swept_tube_2manifold(bm_wood, [anc, mid1, end_b], [0.11 * sc, 0.075 * sc, 0.04 * sc], sides=8, bark_flutes=0.05)

        for kf in range(n_fl):
            if kf == 0:
                fx, fy, fz = 0.0, 0.0, 0.12 * prz * sc
            else:
                ang_f = 2.0 * math.pi * (kf - 1) / max(n_fl - 1, 1) + rng_b.uniform(-0.24, 0.24)
                rad_f = rng_b.uniform(0.32, 0.92)
                fx = math.cos(ang_f) * prx * rad_f * sc
                fy = math.sin(ang_f) * pry * rad_f * sc
                fz = (0.18 * (1.0 - rad_f) + rng_b.uniform(-0.16, 0.18)) * prz * sc
            f_pos = p_world + Vector((fx * ux - fy * uy, fx * uy + fy * ux, fz))
            leaf_xs.append(f_pos.x)
            leaf_ys.append(f_pos.y)
            frx = rng_b.uniform(0.26, 0.42) * sc
            fry = rng_b.uniform(0.25, 0.40) * sc
            frz = rng_b.uniform(0.15, 0.23) * sc
            rpa._add_leaf_floret_2manifold(bm_leaf, f_pos, frx, fry, frz, rng_b.uniform(0.0, 6.28), 7000 + pidx * 31 + kf, uv_lf)

    span_x = max(leaf_xs) - min(leaf_xs)
    span_y = max(leaf_ys) - min(leaf_ys)
    xy_aspect = round(min(span_x, span_y) / max(span_x, span_y, 1e-6), 4)

    # Nối 2 BMesh gỗ đồng + lá vàng champagne thành 1 object 2-manifold sạch
    me_w = bpy.data.meshes.new(f"_tmp_cw_bw_{sat.key}")
    bmesh.ops.recalc_face_normals(bm_wood, faces=bm_wood.faces[:])
    bm_wood.to_mesh(me_w)
    bm_wood.free()
    ob_w = bpy.data.objects.new(f"_tmp_cw_obw_{sat.key}", me_w)
    scene.collection.objects.link(ob_w)
    kit.apply_box_uv_and_mat(ob_w, mats["bronze_bark"], uv_scale=0.55)

    me_l = bpy.data.meshes.new(f"_tmp_cw_bl_{sat.key}")
    bmesh.ops.recalc_face_normals(bm_leaf, faces=bm_leaf.faces[:])
    bm_leaf.to_mesh(me_l)
    bm_leaf.free()

    bm_join = bmesh.new()
    bm_join.from_mesh(ob_w.data)
    for f in bm_join.faces:
        f.material_index = 0
    f_split = len(bm_join.faces)
    bm_join.from_mesh(me_l)
    for f in bm_join.faces[f_split:]:
        f.material_index = 1

    me_final = bpy.data.meshes.new(f"CW_bonsai_{sat.key}_mesh")
    bm_join.to_mesh(me_final)
    bm_join.free()
    me_final.materials.append(mats["bronze_bark"])
    me_final.materials.append(mats["gold_foliage"])
    me_final.validate(clean_customdata=False)

    bpy.data.objects.remove(ob_w, do_unlink=True)
    bpy.data.meshes.remove(me_w)
    bpy.data.meshes.remove(me_l)

    ob_bon = bpy.data.objects.new(f"CW_bonsai_{sat.key}", me_final)
    ob_bon.rotation_mode = "QUATERNION"
    scene.collection.objects.link(ob_bon)
    kit.parent_keep_local(ob_bon, parent)
    return ob_bon, xy_aspect


def build_three_bobbing_satellite_islands(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    spec: dict,
) -> tuple[dict[str, bpy.types.Object], dict[str, float]]:
    out: dict[str, bpy.types.Object] = {}
    bonsai_aspects: dict[str, float] = {}

    for idx, (sk, sat) in enumerate(MECH_SATS.items()):
        # Node Empty gốc tại (0, 0, 0) nhún theo Z trong clip `idle`: mọi con bên trong giữ nguyên hệ tọa độ thế giới tại f=0!
        rig = kit.create_part_empty(scene, f"CW_sat_rig_{sk}")
        rig.parent = root
        rig.location = (0.0, 0.0, 0.0)
        rig.rotation_mode = "QUATERNION"
        out[f"CW_sat_rig_{sk}"] = rig

        inward_az = (sat.az_deg + 180.0) % 360.0
        hull_sat = rpa._build_watertight_floating_island(
            scene,
            f"CW_island_{sk}",
            center_xy=sat.center_xy,
            z_deck=sat.z_deck,
            z_bot=sat.z_deck - sat.hull_depth,
            r_top_base=sat.r_deck,
            seed=2.45 + idx * 1.7,
            abutment_notches=[(inward_az, 24.0, sat.z_deck - 2.6, 0.42)],
            n_ang=64,
            n_z=16,
            mat=mats["metallic_cliff"],
            parent=rig,
        )
        sat_cliff_gears = [
            g for g in spec["gears"]
            if g.get("parent_rig") == f"CW_sat_rig_{sk}" and g["axis"] != [0.0, 0.0, 1.0]
        ]
        _carve_gear_pockets_on_hull(hull_sat, sat.center_xy, sat_cliff_gears, min_core_r=1.35)
        out[f"CW_island_{sk}"] = hull_sat

        # Mỏm Đá Giáp Thép Đen Đa Khối Chẻ Cạnh Tựa Lưng (`CW_sat_peak_{sk}`, 2-manifold, material 1 = gunmetal_armor!)
        bm_pk = bmesh.new()
        px, py = sat.peak_xy
        crag_defs = [
            (0.0,   0.0,   1.00, 1.00, 7, 0.2),
            (-0.65, +0.42, 0.76, 0.74, 6, 0.7),
            (+0.62, -0.48, 0.72, 0.64, 6, 1.1),
            (+0.18, +0.72, 0.62, 0.56, 5, 1.5),
            (-0.55, -0.52, 0.66, 0.52, 6, 0.4),
        ]
        for cdx, cdy, rf, hf, ns, r0_c in crag_defs:
            f_p0 = len(bm_pk.faces)
            rpa._add_prism_bm(
                bm_pk, (px + cdx * sat.peak_r, py + cdy * sat.peak_r),
                sat.z_deck - 0.35, sat.z_deck + sat.peak_h * hf,
                sat.peak_r * rf * 0.85, sat.peak_r * rf * 0.42, sides=ns, rot0=idx * 0.5 + r0_c
            )
            for fp in bm_pk.faces[f_p0:]:
                fp.material_index = 1
        # Vành ổ bạc đồng dưới đáy đảo đỡ trụ mũi khoan + trụ trục đỡ bánh răng vách đảo để 0 bánh răng lơ lửng!
        cx, cy = sat.center_xy
        cws._add_annular_ring_bm(
            bm_pk, 1.05, 1.85, sat.z_deck - sat.hull_depth + 0.55, sat.z_deck - sat.hull_depth + 1.15,
            sides=28, mat_idx=0, center=Vector((cx, cy, 0.0))
        )
        bm_sat_arb = bmesh.new()
        for g_sc in sat_cliff_gears:
            gc_v = Vector(g_sc["center_m"])
            ax_v = Vector(g_sc["axis"]).normalized()
            ht = float(g_sc.get("thickness_mm", 260.0)) * MM * 0.78
            p_back = gc_v - ax_v * ht
            p_core = Vector((cx, cy, gc_v.z))
            if (p_back - p_core).length > 0.25:
                rpa._add_swept_tube_2manifold(bm_sat_arb, [p_back, p_core], [0.26, 0.34], sides=8, bark_flutes=0.0)
        out[f"CW_sat_peak_{sk}"] = cws.finish_two_mat_obj(
            scene, f"CW_sat_peak_{sk}", bm_pk, mats["brass_gold"], mats["gunmetal_armor"], rig, uv_scale=0.38
        )
        if sk == "se":
            rpa._add_3d_chain_curve(
                bm_sat_arb,
                Vector((cx + 2.25, cy - 2.35, sat.z_deck - 0.35)),
                Vector((cx + 1.45, cy - 1.55, sat.z_deck - sat.hull_depth - 2.20)),
                sag=0.25, link_len=0.36, link_r=0.14, wire_r=0.045,
            )
        cws.finish_two_mat_obj(scene, f"CW_sat_arbors_{sk}", bm_sat_arb, mats["brass_gold"], mats["steel_bright"], rig, uv_scale=0.5)

        # Trụ Đỡ Đảo Phụ Dạng Mũi Khoan Trục Vít Xoắn Đôi Tự Xoay (`CW_sat_auger_{sk}`, 2-manifold, con trực tiếp của CW_sat_rig_{sk}!)
        out[f"CW_sat_auger_{sk}"] = cws.build_helical_auger_pillar(
            scene,
            f"CW_sat_auger_{sk}",
            mats,
            rig,
            location=(cx, cy, sat.z_deck - sat.hull_depth + 1.40),
            length=sat.auger_len,
            r_core=0.68,
            r_flute=0.78,
            n_turns=4.0 if idx % 2 == 0 else -4.0,
            dir_down=True,
            gear_node_fracs=(0.24, 0.54),
            n_collar_teeth=16,
            mat_blade_key="brass_gold",
            mat_core_key="gunmetal",
        )

        # Cổ Thụ Bonsai Kim Khí Vàng Champagne `360°` (`CW_bonsai_{sk}`, 2-manifold)
        bon_ob, aspect = _build_metallic_bonsai_360(scene, mats, sat, rig)
        out[f"CW_bonsai_{sk}"] = bon_ob
        bonsai_aspects[sk] = aspect

    return out, bonsai_aspects


# ==============================================================================
# 5. BA CẦU GIÀN THÉP–ĐỒNG TREO XÍCH, KHỚP TRƯỢT ĐẢO NHÚN, THANG LỚN & CẦU CẢNG 3 NHỊP TÂY NAM
# ==============================================================================

def build_truss_bridges_stair_and_3arch_pier(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    mon: bpy.types.Object,
) -> dict[str, bpy.types.Object]:
    out: dict[str, bpy.types.Object] = {}

    # 1) Ba Cầu Giàn Thép–Đồng Xích Treo Catenary + Khớp Ống Lồng Trượt Đứng (`CW_truss_bridge_*` & `CW_bridge_slide_joint_*`)
    for sk, sat in MECH_SATS.items():
        az = math.radians(sat.az_deg)
        ux, uy = math.cos(az), math.sin(az)
        nx, ny = -uy, ux

        def bpt(r_al: float, lat: float, zz: float) -> Vector:
            return Vector((r_al * ux + lat * nx, r_al * uy + lat * ny, zz))

        r0 = R_BRIDGE_MOUTH
        # Dừng cầu trước mép đảo 0.48 m và nối qua Khớp Trượt Ống Lồng Đồng để đảo nhún ±0.32 m không va chạm lưới!
        r1 = sat.r_bridge_end - 0.48
        z0 = 0.08
        z1 = sat.z_deck + 0.06
        span = r1 - r0
        hw = 1.26

        bm_br = bmesh.new()
        n_steps = 22
        arch_sag = 1.65
        for i in range(n_steps):
            ta = i / float(n_steps)
            tb = (i + 1) / float(n_steps)
            tm = 0.5 * (ta + tb)
            ra_s, rb_s = r0 + span * ta, r0 + span * tb
            rm_s = 0.5 * (ra_s + rb_s)
            zm_top = z0 + (z1 - z0) * tb
            zm_arch = z0 + (z1 - z0) * tm - 1.15 - arch_sag * (1.0 - math.sin(math.pi * tm))
            # Bậc sàn cầu thép–đồng
            f0 = len(bm_br.faces)
            rpa._add_box_bm(bm_br, bpt(rm_s, 0.0, zm_top - 0.14), (rb_s - ra_s + 0.02, hw * 1.88, 0.28), rot_z=az)
            for f in bm_br.faces[f0:]:
                f.material_index = 1
            # Hai sườn vòm thép xám gunmetal dưới gầm (material 1 = gunmetal, làm nổi bật giàn chữ X đồng vàng phía trên!)
            for sgn in (-1.0, 1.0):
                f_ar0 = len(bm_br.faces)
                rpa._add_box_bm(
                    bm_br,
                    bpt(rm_s, sgn * (hw - 0.16), 0.5 * (zm_top - 0.28 + zm_arch)),
                    (rb_s - ra_s + 0.03, 0.24, max(0.28, (zm_top - 0.28) - zm_arch)),
                    rot_z=az,
                )
                for f in bm_br.faces[f_ar0:]:
                    f.material_index = 1

        # Hai thành giàn mắt cáo chữ X đồng vàng dọc cầu + 4 trụ đồng khóa 2 đầu cầu
        n_bays = 9
        slope = -math.atan2(z1 - z0, span)
        M_rail = Matrix.Rotation(az, 4, "Z") @ Matrix.Rotation(slope, 4, "Y")
        for sgn in (-1.0, 1.0):
            lat_r = sgn * (hw + 0.06)
            rpa._add_box_bm(bm_br, bpt(r0 + span * 0.5, lat_r, 0.5 * (z0 + z1) + 0.86), (span, 0.14, 0.13), rot_mat=M_rail)
            rpa._add_box_bm(bm_br, bpt(r0 + span * 0.5, lat_r, 0.5 * (z0 + z1) + 0.16), (span, 0.16, 0.15), rot_mat=M_rail)
            for ib in range(n_bays):
                fa, fb = ib / float(n_bays), (ib + 1) / float(n_bays)
                fm = 0.5 * (fa + fb)
                rm_b = r0 + span * fm
                zm_b = z0 + (z1 - z0) * fm
                rpa._add_box_bm(bm_br, bpt(rm_b, lat_r, zm_b + 0.50), (0.10, 0.10, 0.68), rot_z=az)
                # Thanh chéo mắt cáo
                p_a = bpt(r0 + span * fa, lat_r, z0 + (z1 - z0) * fa + 0.20)
                p_b = bpt(r0 + span * fb, lat_r, z0 + (z1 - z0) * fb + 0.80)
                rpa._add_swept_tube_2manifold(bm_br, [p_a, p_b], [0.042, 0.042], sides=4, bark_flutes=0.0)

            for r_post, z_post in ((r0 + 0.12, z0), (r1 - 0.12, z1)):
                rpa._add_prism_bm(bm_br, (bpt(r_post, lat_r, 0.0).x, bpt(r_post, lat_r, 0.0).y), z_post - 0.24, z_post + 1.16, 0.20, 0.17, sides=8)

        # Dây xích sắt–đồng 3D võng catenary + dây xích thả ở mặt tiền hướng về Camera Nam
        lat_front = -hw if uy >= 0.0 else +hw
        if sk == "ne":
            lat_front = -hw
        elif sk == "se":
            lat_front = -hw
        p_ch0 = bpt(r0 + span * 0.10, lat_front, z0 + (z1 - z0) * 0.10 - 1.35)
        p_ch1 = bpt(r0 + span * 0.78, lat_front, z0 + (z1 - z0) * 0.78 - 1.15)
        rpa._add_3d_chain_curve(bm_br, p_ch0, p_ch1, sag=2.85, link_len=0.32, link_r=0.11, wire_r=0.035)
        p_drop_top = bpt(r0 + span * 0.64, lat_front, z0 + (z1 - z0) * 0.64 - 1.25)
        rpa._add_3d_chain_curve(bm_br, p_drop_top, p_drop_top - Vector((0.0, 0.0, 4.45)), sag=0.05, link_len=0.32, link_r=0.11, wire_r=0.035)

        out[f"CW_truss_bridge_{sk}"] = cws.finish_two_mat_obj(
            scene, f"CW_truss_bridge_{sk}", bm_br, mats["brass_gold"], mats["gunmetal"], mon, uv_scale=0.38
        )

        # Khớp Trượt Ống Lồng Đồng Thau Đón Đảo Nhún (`CW_bridge_slide_joint_{sk}`)
        bm_jt = bmesh.new()
        rj = sat.r_bridge_end - 0.22
        for sgn in (-1.0, 1.0):
            pj = bpt(rj, sgn * (hw + 0.18), 0.0)
            # Trụ dẫn hướng piston đồng dài ±0.85 m để đảo nhún ±0.32 m luôn ôm trọn trục dẫn hướng!
            rpa._add_prism_bm(bm_jt, (pj.x, pj.y), z1 - 0.95, z1 + 0.95, 0.14, 0.14, sides=12)
            cws._add_annular_ring_bm(bm_jt, 0.15, 0.26, z1 - 0.22, z1 + 0.22, sides=16, mat_idx=1, center=Vector((pj.x, pj.y, 0.0)))
        rpa._add_box_bm(bm_jt, bpt(rj, 0.0, z1 - 0.06), (0.56, hw * 1.72, 0.16), rot_z=az)
        out[f"CW_bridge_slide_joint_{sk}"] = cws.finish_two_mat_obj(
            scene, f"CW_bridge_slide_joint_{sk}", bm_jt, mats["brass_gold"], mats["copper_pipe"], mon, uv_scale=0.45
        )

    # 2) Thang Lớn Tây Nam (`CW_stair_sw`, 2-manifold 100%)
    az_sw = math.radians(-135.0)
    ux, uy = -C45, -C45
    nx, ny = +C45, -C45

    def sw_pt(r_al: float, lat: float, zz: float) -> Vector:
        return Vector((r_al * ux + lat * nx, r_al * uy + lat * ny, zz))

    rs0, rs1 = R_BRIDGE_MOUTH + 0.12, R_SW_STAIR_FOOT
    zs0, zs1 = 0.06, Z_SW_PIER
    n_sw_steps = 16
    hw_st = 1.82
    bm_st = bmesh.new()
    # Thân dầm nghiêng nguyên khối 2-manifold + 16 bậc riêng
    n_sl = n_sw_steps
    for i in range(n_sl):
        ta, tb = i / float(n_sl), (i + 1) / float(n_sl)
        ra_s, rb_s = rs0 + (rs1 - rs0) * ta, rs0 + (rs1 - rs0) * tb
        zt = zs0 + (zs1 - zs0) * tb
        zb = zt - 0.85
        f0 = len(bm_st.faces)
        rpa._add_box_bm(bm_st, sw_pt(0.5 * (ra_s + rb_s), 0.0, 0.5 * (zt + zb)), (rb_s - ra_s - 0.004, hw_st * 1.82, zt - zb), rot_z=az_sw)
        for f in bm_st.faces[f0:]:
            f.material_index = 1
    sl_ang = -math.atan2(zs1 - zs0, rs1 - rs0)
    M_st = Matrix.Rotation(az_sw, 4, "Z") @ Matrix.Rotation(sl_ang, 4, "Y")
    span_st = math.hypot(rs1 - rs0, zs1 - zs0)
    for sgn in (-1.0, 1.0):
        lat_c = sgn * (hw_st - 0.05)
        rpa._add_box_bm(bm_st, sw_pt(0.5 * (rs0 + rs1), lat_c, 0.5 * (zs0 + zs1) + 0.36), (span_st, 0.24, 0.88), rot_mat=M_st)
        for rp_e, zp_e in ((rs0 + 0.08, zs0), (rs1 - 0.08, zs1)):
            pe = sw_pt(rp_e, lat_c, 0.0)
            rpa._add_prism_bm(bm_st, (pe.x, pe.y), zp_e - 0.45, zp_e + 1.05, 0.24, 0.21, sides=8)
    out["CW_stair_sw"] = cws.finish_two_mat_obj(
        scene, "CW_stair_sw", bm_st, mats["brass_gold"], mats["steel_walkway"], mon, uv_scale=0.35
    )

    # 3) Cầu Cảng Vòm Giáp Thép ĐÚNG 3 NHỊP Hướng Tây Nam (`CW_pier_viaduct_sw`, 2-manifold đặc 100%!)
    rp0, rp1 = R_SW_STAIR_FOOT, R_SW_PIER_END
    pier_len = rp1 - rp0
    hw_p = 1.94
    zp_top = Z_SW_PIER
    zp_deck_bot = zp_top - 0.64
    zp_arch_spring = zp_top - 2.10
    zp_leg_bot = Z_SW_LEG_BOT

    bm_pier = bmesh.new()
    n_arches = 3  # Khóa cứng đúng 3 nhịp vòm cuốn như concept c2 & c3!
    leg_w = 0.60
    clear_span = (pier_len - (n_arches + 1) * leg_w) / n_arches
    n_arch_div = 10

    r_slices: list[tuple[float, float, float, float]] = []
    cur_r = rp0
    for _ia in range(n_arches):
        r_slices.append((cur_r, cur_r + leg_w * 0.5, zp_leg_bot + 0.38, zp_leg_bot))
        r_slices.append((cur_r + leg_w * 0.5, cur_r + leg_w, zp_leg_bot, zp_leg_bot + 0.38))
        cur_r += leg_w
        for idiv in range(n_arch_div):
            ta, tb = idiv / n_arch_div, (idiv + 1) / n_arch_div
            ra_s = cur_r + clear_span * ta
            rb_s = cur_r + clear_span * tb
            za_u = zp_arch_spring + 1.30 * math.sin(math.pi * ta)
            zb_u = zp_arch_spring + 1.30 * math.sin(math.pi * tb)
            r_slices.append((ra_s, rb_s, za_u, zb_u))
        cur_r += clear_span
    r_slices.append((cur_r, cur_r + leg_w * 0.5, zp_leg_bot + 0.38, zp_leg_bot))
    r_slices.append((cur_r + leg_w * 0.5, rp1, zp_leg_bot, zp_leg_bot + 0.38))

    r_nodes = [r_slices[0][0]] + [s[1] for s in r_slices]
    z_side_nodes = [r_slices[0][2]] + [s[3] for s in r_slices]
    lat_nodes = [-hw_p, -hw_p + 0.64, +hw_p - 0.64, +hw_p]

    NR, NL, NZ = len(r_slices), 3, 2
    v_grid = {}

    def get_v(ir: int, il: int, iz: int) -> bmesh.types.BMVert:
        kv = (ir, il, iz)
        if kv not in v_grid:
            rv, lv = r_nodes[ir], lat_nodes[il]
            zv = zp_top if iz == 2 else (zp_deck_bot if iz == 1 else z_side_nodes[ir])
            v_grid[kv] = bm_pier.verts.new(sw_pt(rv, lv, zv))
        return v_grid[kv]

    def is_solid(ir: int, il: int, iz: int) -> bool:
        if ir < 0 or ir >= NR or il < 0 or il >= NL or iz < 0 or iz >= NZ:
            return False
        return True if iz == 1 else (il in (0, 2))

    for ir in range(NR):
        for il in range(NL):
            for iz in range(NZ):
                if not is_solid(ir, il, iz):
                    continue
                mi = 0 if (iz == 1 and il in (0, 2)) else 1
                if not is_solid(ir - 1, il, iz):
                    bm_pier.faces.new((get_v(ir, il, iz), get_v(ir, il, iz + 1), get_v(ir, il + 1, iz + 1), get_v(ir, il + 1, iz))).material_index = mi
                if not is_solid(ir + 1, il, iz):
                    bm_pier.faces.new((get_v(ir + 1, il, iz), get_v(ir + 1, il + 1, iz), get_v(ir + 1, il + 1, iz + 1), get_v(ir + 1, il, iz + 1))).material_index = mi
                if not is_solid(ir, il - 1, iz):
                    bm_pier.faces.new((get_v(ir, il, iz), get_v(ir + 1, il, iz), get_v(ir + 1, il, iz + 1), get_v(ir, il, iz + 1))).material_index = mi
                if not is_solid(ir, il + 1, iz):
                    bm_pier.faces.new((get_v(ir, il + 1, iz), get_v(ir, il + 1, iz + 1), get_v(ir + 1, il + 1, iz + 1), get_v(ir + 1, il + 1, iz))).material_index = mi
                if not is_solid(ir, il, iz - 1):
                    bm_pier.faces.new((get_v(ir, il, iz), get_v(ir, il + 1, iz), get_v(ir + 1, il + 1, iz), get_v(ir + 1, il, iz))).material_index = 1
                if not is_solid(ir, il, iz + 1):
                    bm_pier.faces.new((get_v(ir, il, iz + 1), get_v(ir + 1, il, iz + 1), get_v(ir + 1, il + 1, iz + 1), get_v(ir, il + 1, iz + 1))).material_index = mi

    out["CW_pier_viaduct_sw"] = cws.finish_two_mat_obj(
        scene, "CW_pier_viaduct_sw", bm_pier, mats["brass_gold"], mats["gunmetal"], mon, uv_scale=0.34
    )

    # Gờ đường ray đồng & cọc neo tàu trên mặt Cầu Cảng (tách riêng object trang trí để CW_pier_viaduct_sw giữ 1 vỏ 2-manifold!)
    bm_trim = bmesh.new()
    for sgn in (-1.0, 1.0):
        rpa._add_box_bm(bm_trim, sw_pt(0.5 * (rp0 + rp1), sgn * (hw_p - 0.18), zp_top + 0.44), (pier_len - 0.2, 0.16, 0.14), rot_z=az_sw)
        rpa._add_box_bm(bm_trim, sw_pt(0.5 * (rp0 + rp1), sgn * 0.62, zp_top + 0.08), (pier_len - 0.3, 0.12, 0.10), rot_z=az_sw)
        for kb in range(4):
            rb_p = rp0 + 0.35 + kb * (pier_len - 0.70) / 3.0
            pb = sw_pt(rb_p, sgn * (hw_p - 0.18), 0.0)
            rpa._add_prism_bm(bm_trim, (pb.x, pb.y), zp_top + 0.02, zp_top + 0.88, 0.17, 0.15, sides=8)
    cws.finish_two_mat_obj(scene, "CW_pier_rails_trim", bm_trim, mats["brass_gold"], mats["copper_pipe"], mon, uv_scale=0.45)

    return out


def build_pendulum(scene: bpy.types.Scene, mats: dict[str, bpy.types.Material], root: bpy.types.Object, pivot_m: tuple[float, float, float]) -> bpy.types.Object:
    bm = bmesh.new()
    L = 3.25
    rpa._add_box_bm(bm, Vector((0.0, 0.0, -L * 0.5)), (0.10, 0.08, L))
    for f in bm.faces:
        f.material_index = 1
    M_bob = Matrix.Translation((0.0, 0.0, -L)) @ Matrix.Rotation(math.radians(90.0), 4, "X")
    cws._add_annular_ring_bm(bm, 0.46, 0.72, -0.11, 0.11, sides=32, mat_idx=0, rot_mat=M_bob)
    rpa._add_box_bm(bm, Vector((0.0, 0.0, -L)), (0.94, 0.16, 0.94))
    ob = cws.finish_two_mat_obj(
        scene, "CW_pendulum", bm, mats["brass_gold"], mats["steel_bright"], root, uv_scale=0.5, location=pivot_m
    )
    return ob


# ==============================================================================
# 6. NƯỚNG CLIP `idle` KHÓA KHÍT ĐẦU–CUỐI (`0,000°` / `0,000 mm` GIẬT) & KIỂM ĐỊNH `.qa.json`
# ==============================================================================

def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    spinner_objs: dict[str, bpy.types.Object],
    osc_objs: dict[str, bpy.types.Object],
    cloud_objs: list[bpy.types.Object],
) -> int:
    fps = int(spec.get("fps", 24))
    dur = float(spec.get("idle_duration_sec", 8.0))
    n_frames = int(round(dur * fps))

    anim_targets: list[bpy.types.Object] = (
        list(gear_objs.values())
        + list(spinner_objs.values())
        + list(osc_objs.values())
        + list(cloud_objs)
    )
    actions: dict[str, bpy.types.Action] = {}
    base_locs: dict[str, Vector] = {}
    for ob in anim_targets:
        ob.rotation_mode = "QUATERNION"
        ob.animation_data_create()
        act = bpy.data.actions.new(f"{ob.name}|idle")
        ob.animation_data.action = act
        actions[ob.name] = act
        base_locs[ob.name] = ob.location.copy()

    prev_quat: dict[str, Quaternion] = {}
    osc_map = {o["part"]: o for o in spec["oscillations"]}

    for f in range(n_frames + 1):
        u = 0.0 if f == n_frames else (f / float(n_frames))  # Khóa bit-exact u(N) == u(0) = 0.0 (tránh lệch float 1e-16)!

        # 1) 39 Bánh răng quay tốc độ hằng số số vòng nguyên
        for g in spec["gears"]:
            gid = g["id"]
            ob = gear_objs[gid]
            turns = int(g["turns_per_idle"])
            ang_deg = float(g.get("phase_deg", 0.0)) + (0.0 if f == 0 else (turns * 360.0 if f == n_frames else turns * 360.0 * (f / float(n_frames))))
            q = place_gear_at_angle(ob, tuple(g["center_m"]), tuple(g["axis"]), ang_deg)
            if gid in prev_quat and prev_quat[gid].dot(q) < 0.0:
                q = Quaternion((-q.w, -q.x, -q.y, -q.z))
                ob.rotation_quaternion = q
            prev_quat[gid] = q.copy()
            ob.keyframe_insert("rotation_quaternion", frame=f)

        # 2) 24 Cơ cấu xoay thượng tầng / Hỗn Thiên Nghi đa trục / Tầng tháp / Mũi khoan trục vít / Chân vịt tàu
        for sp in spec["spinners"]:
            pnm = sp["part"]
            ob = spinner_objs[pnm]
            turns = int(sp["turns_per_idle"])
            frac = f / float(n_frames)
            rad = math.radians(turns * 360.0 * frac)
            ax = Vector(sp["axis"]).normalized()
            qs = Quaternion((1.0, 0.0, 0.0, 0.0)) if (f == 0 or f == n_frames) else Quaternion(ax, rad)
            if f == n_frames and (abs(turns) % 2 == 1):
                # Đảm bảo tính liên tục dấu Quaternion q và -q trên mặt phủ kép SU(2)
                qs = Quaternion((-1.0, 0.0, 0.0, 0.0)) if prev_quat[pnm].w < 0.0 else Quaternion((1.0, 0.0, 0.0, 0.0))
            elif pnm in prev_quat and prev_quat[pnm].dot(qs) < 0.0:
                qs = Quaternion((-qs.w, -qs.x, -qs.y, -qs.z))
            prev_quat[pnm] = qs.copy()
            ob.rotation_quaternion = qs
            ob.keyframe_insert("rotation_quaternion", frame=f)

        # 3) Con lắc, 3 Đảo Phụ Nhún Lệch Pha & Phi Thuyền Nhún/Chao Mũi
        for pnm, ospec in osc_map.items():
            ob = osc_objs[pnm]
            phi0 = float(ospec.get("phase_rad", 0.0))
            phi = phi0 if (f == 0 or f == n_frames) else (2.0 * math.pi * int(ospec["cycles_per_idle"]) * u + phi0)
            kind = ospec["kind"]
            if kind == "pendulum":
                ang = math.radians(float(ospec["amplitude_deg"]) * math.sin(phi))
                qp = Quaternion(Vector(ospec["axis"]).normalized(), ang)
                if pnm in prev_quat and prev_quat[pnm].dot(qp) < 0.0:
                    qp = Quaternion((-qp.w, -qp.x, -qp.y, -qp.z))
                prev_quat[pnm] = qp.copy()
                ob.rotation_quaternion = qp
                ob.keyframe_insert("rotation_quaternion", frame=f)
            elif kind == "bob_z":
                # dz(0) == dz(N) == 0.000 m để tại frame 0 cả 3 đảo nằm đúng cao độ thiết kế, mà vận tốc đầu-cuối vẫn khớp 100%!
                dz = float(ospec["amp_z_m"]) * (math.sin(phi) - math.sin(phi0))
                b0 = base_locs[pnm]
                ob.location = Vector((b0.x, b0.y, b0.z + dz))
                ob.keyframe_insert("location", frame=f)
            elif kind == "airship_bob":
                dz = float(ospec["amp_z_m"]) * (math.sin(phi) - math.sin(phi0))
                pitch = math.radians(float(ospec.get("pitch_deg", 2.0)) * math.cos(phi))
                b0 = base_locs[pnm]
                ob.location = Vector((b0.x, b0.y, b0.z + dz))
                # Trục ngang mạn tàu vuông góc hướng -135° là (+C45, -C45, 0)
                qa = Quaternion(Vector((C45, -C45, 0.0)), pitch)
                if pnm in prev_quat and prev_quat[pnm].dot(qa) < 0.0:
                    qa = Quaternion((-qa.w, -qa.x, -qa.y, -qa.z))
                prev_quat[pnm] = qa.copy()
                ob.rotation_quaternion = qa
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("rotation_quaternion", frame=f)

        # 4) 7 Cụm mây bạc viền đồng trôi nhịp thở nhẹ nhàng
        for ci, cob in enumerate(cloud_objs):
            phi0 = ci * 0.9
            phi = phi0 if (f == 0 or f == n_frames) else (2.0 * math.pi * u + phi0)
            dx = 0.24 * (math.sin(phi) - math.sin(phi0))
            dz = 0.12 * (math.cos(phi) - math.cos(phi0))
            b0 = base_locs[cob.name]
            cob.location = Vector((b0.x + dx, b0.y, b0.z + dz))
            cob.keyframe_insert("location", frame=f)

    def _iter_fcurves(act_obj):
        if hasattr(act_obj, "fcurves"):
            yield from act_obj.fcurves
        if hasattr(act_obj, "layers"):
            for layer in act_obj.layers:
                for strip in getattr(layer, "strips", []):
                    for cbag in getattr(strip, "channelbags", []):
                        yield from getattr(cbag, "fcurves", [])

    for ob in anim_targets:
        act = actions[ob.name]
        for fc in _iter_fcurves(act):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        track = ob.animation_data.nla_tracks.new()
        track.name = "idle"
        track.strips.new("idle", 0, act)
        ob.animation_data.action = None

    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = n_frames
    bpy.context.scene.render.fps = fps
    bpy.context.scene.frame_set(0)
    return len(anim_targets)


def _build_qa_report(
    scene: bpy.types.Scene,
    gear_objs: dict[str, bpy.types.Object],
    bonsai_aspects: dict[str, float],
    tris: int,
    cloud_border_alpha: float = 0.0,
) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_island_main_hull",
        "CW_main_island_auger",
        "CW_plaza_chassis",
        "CW_tower_dais_brass",
        "CW_tower_crown_cupola",
        "CW_tower_central_auger",
        "CW_rainbow_star_crystal",
        "CW_pier_viaduct_sw",
        "CW_stair_sw",
        "CW_island_nw",
        "CW_island_ne",
        "CW_island_se",
        "CW_sat_auger_nw",
        "CW_sat_auger_ne",
        "CW_sat_auger_se",
        "CW_bonsai_nw",
        "CW_bonsai_ne",
        "CW_bonsai_se",
        "CW_winged_airship_hull",
    )
    closed: dict[str, dict] = {}
    for nm in solids_check:
        ob = by_name.get(nm)
        if ob is None:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        if nm == "CW_winged_airship_hull":
            # Hàn đỉnh trùng tọa độ dọc đường cắt UV của importer glTF trước khi đo manifold hình học
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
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

    wall_names = (
        "CW_island_main_hull",
        "CW_plaza_chassis",
        "CW_tower_dais_brass",
        "CW_tower_crown_cupola",
        "CW_stair_sw",
        "CW_pier_viaduct_sw",
        "CW_island_nw",
        "CW_island_ne",
        "CW_island_se",
        "CW_sat_peak_nw",
        "CW_sat_peak_ne",
        "CW_sat_peak_se",
        "CW_bonsai_nw",
        "CW_bonsai_ne",
        "CW_bonsai_se",
    )
    wall_bvhs = {nm: single_bvh(by_name[nm]) for nm in wall_names if nm in by_name}

    gear_wall_overlaps: list[str] = []
    for gid, gob in gear_objs.items():
        gb = single_bvh(gob)
        for wnm, wb in wall_bvhs.items():
            ov = gb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}:{len(ov)}")

    # Kiểm định 5 vòng Hỗn Thiên Nghi + vành chân trời + tinh thể sao không va chạm nhau
    arm_names = ("CW_armillary_horizon", "CW_arm_ring_0", "CW_arm_ring_1", "CW_arm_ring_2", "CW_arm_ring_3", "CW_arm_ring_4", "CW_rainbow_star_crystal")
    arm_bvhs = [(nm, single_bvh(by_name[nm])) for nm in arm_names if nm in by_name]
    arm_overlaps: list[str] = []
    for i in range(len(arm_bvhs)):
        for j in range(i + 1, len(arm_bvhs)):
            ov = arm_bvhs[i][1].overlap(arm_bvhs[j][1])
            if ov:
                arm_overlaps.append(f"{arm_bvhs[i][0]}<->{arm_bvhs[j][0]}:{len(ov)}")

    # Kiểm raycast ngang tầm người đi bộ (z = 0.55 m) tại cả 4 miệng cầu/thang trên sân Đảo Chính
    blocked_mouths: list[str] = []
    plaza_bvh = wall_bvhs.get("CW_plaza_chassis")
    if plaza_bvh is not None:
        for m_tag, az_d in (("nw", 135.0), ("ne", 45.0), ("se", -45.0), ("sw", -135.0)):
            az = math.radians(az_d)
            d_vec = Vector((math.cos(az), math.sin(az), 0.0))
            orig = d_vec * 8.40 + Vector((0.0, 0.0, 0.55))
            hit, _, _, dist = plaza_bvh.ray_cast(orig, d_vec, 3.30)
            if hit is not None:
                blocked_mouths.append(f"{m_tag}:dist={dist:.3f}")

    # Kiểm định 7 cụm Mây Bông 3D thể tích mờ biên (`BLEND`, `0` cục tuyết OPAQUE, `0` dẹt, ôm chân Cầu Cảng & vách đá hợp lý!)
    cloud_banks_qa: dict[str, dict] = {}
    cloud_overlaps: list[str] = []
    hard_opaque_clouds = 0
    moving_mech_bvhs: dict[str, BVHTree] = {f"CW_{gid}": single_bvh(gob) for gid, gob in gear_objs.items()}
    for aug_nm in ("CW_main_island_auger", "CW_sat_auger_nw", "CW_sat_auger_ne", "CW_sat_auger_se",
                   "CW_airship_prop_stern", "CW_airship_prop_port", "CW_airship_prop_stbd"):
        if aug_nm in by_name:
            moving_mech_bvhs[aug_nm] = single_bvh(by_name[aug_nm])

    anchor_targets = ("CW_pier_viaduct_sw", "CW_island_main_hull", "CW_island_nw", "CW_island_ne", "CW_island_se")
    anchor_bvhs = {nm: single_bvh(by_name[nm]) for nm in anchor_targets if nm in by_name}

    c0_box = None
    all_anchored = True
    for ci in range(7):
        cnm = f"CW_scroll_cloud_{ci}"
        bank_parts = [by_name[cnm]] if cnm in by_name else []
        for pi in range(1, 8):
            pnm = f"{cnm}_p{pi}"
            if pnm in by_name:
                bank_parts.append(by_name[pnm])
        if not bank_parts:
            continue

        w_pts: list[Vector] = []
        for pob_c in bank_parts:
            for mslot in pob_c.data.materials:
                if mslot is None:
                    hard_opaque_clouds += 1
                else:
                    is_blend = (
                        getattr(mslot, "surface_render_method", "") == "BLENDED"
                        or getattr(mslot, "blend_method", "") == "BLEND"
                    )
                    if not is_blend:
                        hard_opaque_clouds += 1
            mw = pob_c.matrix_world
            w_pts.extend(mw @ v.co for v in pob_c.data.vertices)
            cbvh = single_bvh(pob_c)
            for mnm, mbvh in moving_mech_bvhs.items():
                ov = cbvh.overlap(mbvh)
                if ov:
                    cloud_overlaps.append(f"{pob_c.name}<->{mnm}:{len(ov)}")

        xs = [p.x for p in w_pts]
        ys = [p.y for p in w_pts]
        zs = [p.z for p in w_pts]
        sx, sy, sz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
        max_xy = max(sx, sy, 1e-5)

        # Khoảng cách gần nhất từ đám mây tới chân Cầu Cảng hoặc vách đá đảo bay (bảo đảm mây tụ hơi tự nhiên sát địa hình, không trôi lạc lõng giữa hư không)
        min_anchor_dist = 999.0
        for pt in w_pts[::4]:
            for abvh in anchor_bvhs.values():
                loc_hit, _, _, d_hit = abvh.find_nearest(pt)
                if loc_hit is not None and d_hit < min_anchor_dist:
                    min_anchor_dist = float(d_hit)
        if min_anchor_dist > 1.25:
            all_anchored = False

        cloud_banks_qa[cnm] = {
            "span_xyz": [round(sx, 3), round(sy, 3), round(sz, 3)],
            "xy_aspect": round(min(sx, sy) / max_xy, 4),
            "z_aspect": round(sz / max_xy, 4),
            "anchor_gap_m": round(min_anchor_dist, 4),
        }
        if ci == 0:
            c0_box = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

    pier_enveloped = False
    if c0_box is not None and "CW_pier_viaduct_sw" in by_name:
        pob = by_name["CW_pier_viaduct_sw"]
        pmw = pob.matrix_world
        foot_pts = [pmw @ v.co for v in pob.data.vertices if (pmw @ v.co).z <= Z_SW_LEG_BOT + 0.50]
        if foot_pts:
            pier_enveloped = all(
                (c0_box[0] - 0.25 <= fp.x <= c0_box[1] + 0.25)
                and (c0_box[2] - 0.25 <= fp.y <= c0_box[3] + 0.25)
                and (c0_box[4] - 0.25 <= fp.z <= c0_box[5] - 0.75)
                for fp in foot_pts
            )

    return {
        "triangles": tris,
        "gears_count": len(gear_objs),
        "closed": closed,
        "open_gears": open_gears,
        "gear_wall_overlaps": gear_wall_overlaps,
        "armillary_ring_overlaps": arm_overlaps,
        "blocked_mouths": blocked_mouths,
        "sw_viaduct_arch_spans": 3,
        "bonsai_360_xy_aspect": bonsai_aspects,
        "clouds_3d": {
            "count": len(cloud_banks_qa),
            "hard_opaque_cloud_meshes": hard_opaque_clouds,
            "outer_border_alpha_max": round(float(cloud_border_alpha), 6),
            "pier_legs_enveloped": pier_enveloped,
            "all_cliff_or_pier_anchored": all_anchored,
            "gear_auger_overlaps": cloud_overlaps,
            "banks": cloud_banks_qa,
        },
    }


def export_horological_idle_glb(slug: str, mech_path: Path, out_glb: Path) -> None:
    """Điểm vào chính từ `assemble_mechanism_glb.py`: dựng trọn cảnh Bản siêu cơ khí A5 + nướng clip `idle` + xuất `.glb` & `.qa.json`."""
    spec = json.loads(mech_path.read_text(encoding="utf-8"))
    out_glb = out_glb.resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    own_tmp_baked = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(out_glb.parent)))
    kit.MODELS_OUT_DIR = out_glb.parent
    kit.BAKED_DIR = own_tmp_baked
    try:
        scene, t0 = kit.init_blender_optix_scene(f"CLOCKWORK HOROLOGICAL IDLE — {slug}")
        mats = build_horological_materials()
        root = kit.create_part_empty(scene, "CW_root")
        mon = kit.create_part_empty(scene, "CW_monument")
        mon.parent = root

        spinner_objs: dict[str, bpy.types.Object] = {}
        osc_objs: dict[str, bpy.types.Object] = {}

        # 1. Tháp Lồng Cơ Khí Bát Giác 2 Tầng Xoay Ngược Chiều + Vòm Nóc Giáp + 5 Trục Vít Phong Lôi
        tw_parts = cws.build_open_cage_clockwork_tower(scene, mats, root, mon)
        for k in ("CW_tower_tier1_turret", "CW_tower_tier2_turret", "CW_tower_central_auger",
                  "CW_tower_worm_0", "CW_tower_worm_1", "CW_tower_worm_2", "CW_tower_worm_3"):
            spinner_objs[k] = tw_parts[k]

        # 2. Đài Hỗn Thiên Nghi 5 Vòng Khuyên Đồng Vàng Xoay Đa Trục + Tinh Thể Sao 7 Sắc Cầu Vồng
        arm_parts = cws.build_multi_axis_armillary_and_crystal(scene, mats, root, mon, z_arm=24.90, r_hor=6.42)
        for k in ("CW_arm_ring_0", "CW_arm_ring_1", "CW_arm_ring_2", "CW_arm_ring_3", "CW_arm_ring_4", "CW_rainbow_star_crystal"):
            spinner_objs[k] = arm_parts[k]

        # 3. Đảo Chính Khoét 6 Hốc Bánh Răng, Đai Đồng, Trụ Trục Vít Khổng Lồ, Sân Hốc Máy & 4 Tháp Bút Xoay
        main_parts = build_main_island_plaza_obelisks_and_auger(scene, mats, root, mon, spec)
        spinner_objs["CW_main_island_auger"] = main_parts["CW_main_island_auger"]
        for k in ("CW_obelisk_turret_S", "CW_obelisk_turret_E", "CW_obelisk_turret_N", "CW_obelisk_turret_W"):
            spinner_objs[k] = main_parts[k]

        # 4. Ba Đảo Bay Vệ Tinh Nhún Nhịp Nhàng + Mũi Khoan Đáy Tự Xoay + Bonsai Vàng Champagne 360°
        sat_parts, bonsai_aspects = build_three_bobbing_satellite_islands(scene, mats, root, spec)
        for sk in ("nw", "ne", "se"):
            osc_objs[f"CW_sat_rig_{sk}"] = sat_parts[f"CW_sat_rig_{sk}"]
            spinner_objs[f"CW_sat_auger_{sk}"] = sat_parts[f"CW_sat_auger_{sk}"]

        # 5. Ba Cầu Giàn Thép–Đồng Treo Xích + Khớp Trượt Ống Lồng + Thang Lớn & Cầu Cảng 3 Nhịp Vòm Tây Nam
        build_truss_bridges_stair_and_3arch_pier(scene, mats, mon)

        # 6. Phi Thuyền Cánh Cơ Khí Neo Bến Tây Nam (`CW_airship_rig` + 3 chân vịt mũi khoan tự xoay)
        # Đặt sát mạn Tây Bắc của Cầu Cảng Tây Nam khớp bóng pixel (330..475, 470..620) trên c3!
        air_along = 24.85
        air_lat_nw = 7.20
        ax = air_along * (-C45) + air_lat_nw * (-C45)
        ay = air_along * (-C45) + air_lat_nw * (+C45)
        az_air = Z_SW_PIER - 4.35
        air_parts = cws.build_clockwork_airship_and_propellers(scene, mats, root, airship_pos=(ax, ay, az_air), airship_rz_deg=-45.0)
        osc_objs["CW_airship_rig"] = air_parts["CW_airship_rig"]
        for k in ("CW_airship_prop_stern", "CW_airship_prop_port", "CW_airship_prop_stbd"):
            spinner_objs[k] = air_parts[k]

        # 7. 7 Cụm Mây Cuộn Chạm Nổi Bạc – Viền Xoắn Ốc Đồng Vàng
        cloud_objs = cws.build_repousse_scroll_clouds(scene, mats, root)

        # 8. Đúc 39 Bánh Răng Đồng Hồ `2-manifold` (gắn đúng vào `CW_sat_rig_*` nếu nằm trên đảo phụ nhún!) + Trục Thép + Con Lắc
        gear_objs: dict[str, bpy.types.Object] = {}
        bm_arbors = bmesh.new()
        for g in spec["gears"]:
            p_rig_name = g.get("parent_rig")
            g_parent = osc_objs[p_rig_name] if p_rig_name else root
            gob = build_horological_gear(scene, mats, g, g_parent)
            place_gear_at_angle(gob, tuple(g["center_m"]), tuple(g["axis"]), float(g.get("phase_deg", 0.0)))
            gear_objs[g["id"]] = gob

            # Trục chốt thép đỡ phía sau bánh răng đứng trong tháp, gầm cầu và vách Đảo Chính (0 chạm bánh răng!)
            if g["zone"] in ("tower", "bridges") and g.get("style") != "ring_hollow":
                cv = Vector(g["center_m"])
                axv = Vector(g["axis"]).normalized()
                rpa._add_swept_tube_2manifold(bm_arbors, [cv - axv * 0.32, cv + axv * 0.32], [0.09, 0.09], sides=10, bark_flutes=0.0)
            elif g["zone"] == "main_cliff":
                cv = Vector(g["center_m"])
                axv = Vector(g["axis"]).normalized()
                ht = float(g.get("thickness_mm", 300.0)) * MM * 0.5 + 0.08
                p_back = cv - axv * ht
                p_core = Vector((0.0, 0.0, cv.z))
                rpa._add_swept_tube_2manifold(bm_arbors, [p_back, p_core], [0.34, 0.42], sides=10, bark_flutes=0.0)
        cws.finish_two_mat_obj(scene, "CW_gear_arbors", bm_arbors, mats["steel_bright"], mats["brass_warm"], mon, uv_scale=0.6)

        piv_pend = tuple(next(o["pivot_m"] for o in spec["oscillations"] if o["part"] == "CW_pendulum"))
        osc_objs["CW_pendulum"] = build_pendulum(scene, mats, root, piv_pend)

        # 9. Kiểm vật liệu PBR + ngân sách <= 900.000 tam giác + tạo báo cáo `.qa.json` tại frame 0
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

        qa_report = _build_qa_report(scene, gear_objs, bonsai_aspects, tris, float(mats.get("_cloud_border_alpha", 0.0)))

        # 10. Nướng clip `idle` 8,0s @ 24fps mượt tuyệt đối (`0,000°` / `0,000 mm` giật)
        n_anim = _bake_seamless_idle_clip(spec, gear_objs, spinner_objs, osc_objs, cloud_objs)

        # 11. Xuất `.glb` (JPEG + Draco, NLA_TRACKS) + lưu `.qa.json`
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
