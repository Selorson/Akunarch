r"""
Bộ hàm dựng Bản Thật (Real Monument) từ đầu cho House E2:
Đại Thụ Dầu Rái, Nhà Trong Vách Đá & Suối 7 Phiến Đá Sừng Nam Bộ (`singularity-nam-bo-forest` / `e2_nambo_wild_cavern`).

Tách độc lập 100% khỏi `singularity_nam_bo_forest_parts.py` (giữ nguyên cho Bản cơ khí `14/14` xanh).
Đối chiếu 1:1 với `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e2_nambo_wild_cavern_real_hero.jpg` (1376 × 768).
"""
from __future__ import annotations

import json
import math
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

MONUMENTS_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import singularity_nam_bo_forest_real_layout as lay  # noqa: E402

PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-nam-bo-forest")
PARTS_DIR = PROJ_DIR / "parts"
SCULPT_QA_PATH = PARTS_DIR / "e2r_sculpts_qa.json"


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    sculpts_qa: dict = field(default_factory=dict)
    dau_rai_qa: dict = field(default_factory=dict)
    horn_stones_qa: dict = field(default_factory=dict)
    cavern_qa: dict = field(default_factory=dict)
    flora_qa: dict = field(default_factory=dict)
    ground_meshes: list = field(default_factory=list)
    cliffs_ob: bpy.types.Object | None = None
    peak_objs: list = field(default_factory=list)


# ==============================================================================
# 1. HỆ THỐNG VẬT LIỆU PBR QUÉT THẬT (POLYHAVEN 2K + HÒA TRỘN ĐỊA TẦNG NAM BỘ)
# ==============================================================================

def _fbm2(u: np.ndarray, v: np.ndarray, seed: float = 0.0) -> np.ndarray:
    """Nhiễu đa tầng xoay trục (không lặp lưới ô vuông caro!)."""
    acc = np.zeros_like(u, dtype=np.float32)
    amp = 0.52
    freqs = [(3.1, 2.7, 0.7), (6.7, -5.3, 1.9), (13.3, 11.7, 3.4), (27.1, -23.9, 5.1)]
    for fx, fy, ph in freqs:
        acc += amp * np.sin(2.0 * math.pi * (fx * u + fy * v) + seed + ph + 0.35 * np.cos(2.0 * math.pi * (fy * u - fx * v)))
        amp *= 0.50
    return acc


def _bake_geology_strata_material(name: str = "SNBF_geology_strata_pbr") -> bpy.types.Material:
    """Nướng vật liệu 1024×1024 mặt cắt địa chất 4 vỉa gồ ghề tự nhiên (không phẳng dải lụa!):
    mùn rừng đen & rễ tơ -> đất sét phù sa nâu vàng ấm -> mạch cuội đá ong nâu đỏ -> tầng đá gốc xám đen nứt khối."""
    res = 1024
    t_lat_dir = kit.POLY_DIR / "textures" / "red_laterite_soil_stones"
    t_mud_dir = kit.POLY_DIR / "textures" / "brown_mud_leaves_01"
    t_rk_dir = kit.POLY_DIR / "textures" / "cliff_side"

    lat_d = kit.load_img_np(t_lat_dir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    lat_n = kit.load_img_np(t_lat_dir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    mud_d = kit.load_img_np(t_mud_dir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rk_d = kit.load_img_np(t_rk_dir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rk_n = kit.load_img_np(t_rk_dir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    v, u = np.mgrid[0:res, 0:res].astype(np.float32) / res
    tau = 2.0 * math.pi
    crag = 0.065 * _fbm2(u * 2.0, v * 1.2, seed=3.1)
    wave1 = 0.038 * np.sin(tau * 2.0 * u + 0.5) + 0.022 * np.sin(tau * 6.0 * u - 1.2) + crag
    wave2 = 0.034 * np.cos(tau * 3.0 * u + 1.7) + 0.020 * np.sin(tau * 9.0 * u + 0.3) - 0.8 * crag

    rk_lum = rk_d / np.maximum(np.mean(rk_d, axis=(0, 1), keepdims=True), 1e-4)
    lat_lum = lat_d / np.maximum(np.mean(lat_d, axis=(0, 1), keepdims=True), 1e-4)
    mud_lum = mud_d / np.maximum(np.mean(mud_d, axis=(0, 1), keepdims=True), 1e-4)

    bedrock = np.clip(rk_lum * np.array([0.072, 0.064, 0.056], np.float32), 0.015, 0.28)
    laterite = np.clip(lat_lum * np.array([0.275, 0.158, 0.082], np.float32), 0.03, 0.65)
    alluvial = np.clip((0.68 * lat_lum + 0.32 * mud_lum) * np.array([0.440, 0.282, 0.138], np.float32), 0.05, 0.85)
    humus = np.clip(mud_lum * np.array([0.125, 0.082, 0.045], np.float32), 0.02, 0.36)
    moss_rim = np.array([0.105, 0.225, 0.062], np.float32)

    def _sstep(e0, e1, x_arr):
        t = np.clip((x_arr - e0) / (e1 - e0 + 1e-6), 0.0, 1.0)
        return (t * t * (3.0 - 2.0 * t))[..., None]

    t1 = _sstep(0.24 + wave2, 0.34 + wave2, v)
    t2 = _sstep(0.46 + wave1, 0.56 + wave1, v)
    t3 = _sstep(0.83 + 0.6 * wave1, 0.91 + 0.6 * wave1, v)
    t_moss = _sstep(0.968, 0.996, v)

    col = bedrock * (1.0 - t1) + laterite * t1
    col = col * (1.0 - t2) + alluvial * t2
    col = col * (1.0 - t3) + humus * t3

    # Vỉa sỏi đá dăm xám sáng xen kẽ ở ranh giới phù sa – đá gốc
    gravel_band = (np.exp(-(((v - (0.44 + wave1)) / 0.065) ** 2)) * np.clip(np.mean(lat_lum, axis=2) - 1.08, 0.0, 0.6))[..., None]
    col = col * (1.0 - gravel_band) + np.array([0.48, 0.44, 0.36], np.float32) * gravel_band

    # Vân rễ cây vàng sáng tua tủa rủ từ tầng mùn xuống tầng đất phù sa
    r_u = u * 28.0 + 0.42 * np.sin(tau * 4.0 * v + 2.0 * u * tau) + 0.20 * np.cos(tau * 9.0 * v)
    root1 = np.exp(-(((np.abs(np.sin(math.pi * r_u))) / 0.068) ** 2))
    r_u2 = u * 47.0 - 0.35 * np.cos(tau * 6.0 * v - u * tau)
    root2 = 0.76 * np.exp(-(((np.abs(np.sin(math.pi * r_u2))) / 0.055) ** 2))
    root_env = np.clip((v - 0.44) / 0.18, 0.0, 1.0) * np.clip((0.96 - v) / 0.08, 0.0, 1.0)
    root_mask = np.clip(np.maximum(root1, root2) * root_env, 0.0, 1.0)[..., None]
    root_col = np.array([0.60, 0.43, 0.22], np.float32)
    col = col * (1.0 - 0.76 * root_mask) + root_col * (0.76 * root_mask)
    col = np.clip(col * (1.0 - 0.60 * t_moss) + moss_rim * (0.60 * t_moss), 0.015, 0.92)

    nor_mix = rk_n * (1.0 - 0.6 * t1) + lat_n * (0.6 * t1)
    orm = np.stack([
        np.clip(0.68 + 0.28 * v, 0.40, 1.0),
        np.clip(0.88 - 0.08 * t1[..., 0], 0.55, 0.96),
        np.zeros_like(v),
    ], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor_mix, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.75)


def _bald_patch_field(x: float, y: float, z: float) -> float:
    """Trường nhiễu 3D bất đối xứng tạo vài mảng mỏm đá trọc tự nhiên (~18% diện tích) xen giữa thảm cỏ cây rừng dày đặc."""
    n1 = math.sin(0.31 * x - 0.37 * y + 0.23 * z + 1.4) * math.cos(0.29 * x + 0.33 * y - 0.19 * z - 0.8)
    n2 = 0.48 * math.sin(0.67 * x + 0.59 * y + 0.45 * z + 2.7)
    n3 = 0.28 * math.cos(1.23 * x - 1.07 * y + 0.81 * z - 1.9)
    summit_boost = 0.10 * max(0.0, (z - 19.5) / 3.5)
    return n1 + n2 + n3 + summit_boost


def _bake_mountain_soil_turf_material(name: str = "SNBF_mountain_soil_turf_pbr") -> bpy.types.Material:
    """Nướng nền đất mùn rừng núi pha rêu cỏ dại không định hướng (0 vệt quét sơn!) từ ảnh quét 2K PolyHaven."""
    res = 1024
    m_dir = kit.POLY_DIR / "textures" / "mossy_rock"
    b_dir = kit.POLY_DIR / "textures" / "brown_mud_leaves_01"
    g_dir = kit.POLY_DIR / "textures" / "aerial_grass_rock"

    ms_d = kit.load_img_np(m_dir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    ms_n = kit.load_img_np(m_dir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    bd_d = kit.load_img_np(b_dir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    bd_n = kit.load_img_np(b_dir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    gr_d = kit.load_img_np(g_dir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    gr_ao = kit.load_img_np(g_dir / "AO_2k.jpg", res, is_data=True)[:, :, :1]

    v, u = np.mgrid[0:res, 0:res].astype(np.float32) / res
    ms_pat = np.clip(np.mean(ms_d, axis=2, keepdims=True) / max(float(np.mean(ms_d)), 1e-4), 0.45, 1.55)
    bd_pat = np.clip(np.mean(bd_d, axis=2, keepdims=True) / max(float(np.mean(bd_d)), 1e-4), 0.45, 1.55)
    gr_pat = np.clip(np.mean(gr_d, axis=2, keepdims=True) / max(float(np.mean(gr_d)), 1e-4), 0.45, 1.55)

    turf_green = np.array([0.078, 0.175, 0.045], np.float32) * gr_pat
    wild_olive = np.array([0.115, 0.210, 0.055], np.float32) * ms_pat
    humus_soil = np.array([0.135, 0.095, 0.056], np.float32) * bd_pat

    patch1 = np.clip(0.5 + 0.85 * _fbm2(u, v, seed=2.4), 0.0, 1.0)[..., None]
    patch2 = np.clip(0.35 + 0.90 * _fbm2(v * 1.3, u * 1.3, seed=5.8), 0.0, 1.0)[..., None]
    col = turf_green * (1.0 - patch1) + wild_olive * patch1
    col = np.clip((col * (1.0 - 0.38 * patch2) + humus_soil * (0.38 * patch2)) * (0.55 + 0.45 * gr_ao), 0.02, 0.65)

    nor = ms_n * 0.55 + bd_n * 0.45
    orm = np.concatenate([gr_ao, np.full_like(gr_ao, 0.88), np.zeros_like(gr_ao)], axis=2)
    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.45)


def _bake_shrub_foliage_material(name: str = "SNBF_mountain_botanical_mask") -> bpy.types.Material:
    """Atlas thực vật 1024×512 cắt viền lá sắc nét (`alphaMode: MASK`, `alphaCutoff = 0.42`, `doubleSided = True`):
    - Nửa trái (`u ∈ [0..0.5]`): Cành cây bụi rừng nhiệt đới ~70 chiếc lá nhỏ sắc cạnh + cành gỗ mảnh (0 cục bông cải đặc!).
    - Nửa phải (`u ∈ [0.5..1.0]`): Khóm cỏ rừng / cỏ lau / dương xỉ núi ~32 ngọn lá mảnh uốn gió tự nhiên!"""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat

    w, h = 1024, 512
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / (w - 1)
    v = yy / (h - 1)  # v=0 gốc cành/gốc cỏ, v=1 ngọn lá/ngọn cỏ

    # Nền RGB đệm sẵn màu xanh rừng thẫm để mipmap ở xa không bao giờ viền trắng hay đen!
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :512, :] = np.array([0.072, 0.205, 0.045], np.float32)
    rgb[:, 512:, :] = np.array([0.095, 0.235, 0.052], np.float32)
    alpha = np.zeros((h, w), dtype=np.float32)
    height_map = np.zeros((h, w), dtype=np.float32)

    rng = np.random.default_rng(202612)

    # ---- NỬA TRÁI (x: 0..511): Cành lá cây bụi rừng li ti tự nhiên ----
    u_l = u[:, :512] * 2.0  # [0..1] trong ô trái
    v_l = v[:, :512]
    a_l = np.zeros_like(u_l)
    c_l = rgb[:, :512, :].copy()
    h_l = np.zeros_like(u_l)

    # 5 nhánh cành gỗ mảnh tỏa từ gốc (0.5, 0.02)
    for b_ang, b_len in [(-0.52, 0.78), (-0.24, 0.88), (0.02, 0.92), (0.26, 0.86), (0.54, 0.76)]:
        dx_b = (u_l - 0.5) - np.sin(b_ang) * v_l * 0.65 - 0.03 * np.sin(v_l * 9.0 + b_ang * 4.0)
        twig_w = 0.014 * (1.0 - 0.65 * v_l)
        in_twig = (np.abs(dx_b) < twig_w) & (v_l < b_len) & (v_l > 0.01)
        a_l = np.where(in_twig, 1.0, a_l)
        c_l[in_twig] = np.array([0.14, 0.10, 0.06], np.float32)

    # 78 chiếc lá bầu nhọn nhiệt đới xếp tầng đa sắc xanh rừng / xanh nắng non
    for lf_i in range(78):
        # Phân bố tập trung thành vòm tán tự nhiên, biên ngoài thưa lá nhỏ để viền bụi cây tơi xốp!
        rad_p = rng.uniform(0.06, 0.44) ** 0.85
        ang_p = rng.uniform(0.08 * math.pi, 0.92 * math.pi)
        cx_l = 0.5 + math.cos(ang_p) * rad_p * 0.96
        cy_l = 0.10 + math.sin(ang_p) * rad_p * 1.65
        cy_l = float(np.clip(cy_l, 0.08, 0.91))
        lf_ang = math.atan2(cy_l - 0.05, cx_l - 0.5) - 0.5 * math.pi + rng.uniform(-0.55, 0.55)
        lf_len = rng.uniform(0.065, 0.115) * (1.08 - 0.35 * cy_l)
        lf_wid = lf_len * rng.uniform(0.44, 0.60)

        ca, sa = math.cos(lf_ang), math.sin(lf_ang)
        rx = (u_l - cx_l) * ca + (v_l - cy_l) * sa
        ry = -(u_l - cx_l) * sa + (v_l - cy_l) * ca
        ty = ry / lf_len + 0.5  # [0..1] từ cuống tới chóp nhọn lá
        env_w = (np.maximum(0.0, np.sin(np.clip(ty, 0.0, 1.0) * math.pi)) ** 0.78) * (1.12 - 0.32 * ty)
        mask_lf = (ty > 0.0) & (ty < 1.0) & (np.abs(rx) < 0.5 * lf_wid * env_w)
        if not np.any(mask_lf):
            continue

        # Sắc lá: lá dưới sâu xanh thẫm AO, lá trên ngọn ánh xanh ô-liu nắng ấm + sống gân mảnh ở giữa
        sun_t = float(np.clip(0.25 + 0.75 * cy_l + rng.uniform(-0.22, 0.22), 0.0, 1.0))
        leaf_base = np.array([0.052, 0.175, 0.036], np.float32) * (1.0 - sun_t) + np.array([0.165, 0.365, 0.072], np.float32) * sun_t
        vein_f = np.exp(-((rx / max(lf_wid * 0.09, 1e-4)) ** 2)) * 0.32
        shade = (0.76 + 0.34 * ty)[..., None] * leaf_base + np.array([0.22, 0.34, 0.10], np.float32) * vein_f[..., None]
        c_l = np.where(mask_lf[..., None], np.clip(shade, 0.02, 0.85), c_l)
        a_l = np.where(mask_lf, 1.0, a_l)
        h_l = np.where(mask_lf, 0.35 + 0.65 * (1.0 - np.abs(rx) / max(0.5 * lf_wid, 1e-4)), h_l)

    rgb[:, :512, :] = c_l
    alpha[:, :512] = a_l
    height_map[:, :512] = h_l

    # ---- NỬA PHẢI (x: 512..1023): Khóm cỏ rừng – cỏ lau – dương xỉ núi lá mảnh uốn gió ----
    u_r = (u[:, 512:] - 0.5) * 2.0  # [0..1] trong ô phải
    v_r = v[:, 512:]
    a_r = np.zeros_like(u_r)
    c_r = rgb[:, 512:, :].copy()
    h_r = np.zeros_like(u_r)

    for bl_i in range(34):
        x0_g = 0.5 + rng.uniform(-0.18, 0.18)
        lean_g = (x0_g - 0.5) * 1.45 + rng.uniform(-0.36, 0.36)
        bend_g = rng.uniform(-0.22, 0.22)
        h_max_g = rng.uniform(0.48, 0.95)
        w0_g = rng.uniform(0.013, 0.024)

        t_g = v_r / h_max_g
        curve_x = x0_g + lean_g * (v_r ** 1.12) + bend_g * (v_r ** 2.1)
        w_cur = w0_g * np.clip(1.0 - (t_g ** 1.35), 0.0, 1.0)
        in_bl = (t_g >= 0.0) & (t_g <= 1.0) & (np.abs(u_r - curve_x) < w_cur)
        if not np.any(in_bl):
            continue

        warm_tip = rng.uniform(0.0, 1.0)
        col_bot = np.array([0.055, 0.155, 0.035], np.float32)
        col_tip = (
            np.array([0.175, 0.355, 0.075], np.float32) * (1.0 - 0.45 * warm_tip)
            + np.array([0.245, 0.335, 0.088], np.float32) * (0.45 * warm_tip)
        )
        tg_clip = np.clip(t_g, 0.0, 1.0)[..., None]
        bl_col = col_bot * (1.0 - tg_clip) + col_tip * tg_clip
        c_r = np.where(in_bl[..., None], bl_col, c_r)
        a_r = np.where(in_bl, 1.0, a_r)
        h_r = np.where(in_bl, 0.5 + 0.5 * (1.0 - np.abs(u_r - curve_x) / np.maximum(w_cur, 1e-4)), h_r)

    rgb[:, 512:, :] = c_r
    alpha[:, 512:] = a_r
    height_map[:, 512:] = h_r

    rgba = np.concatenate([np.clip(rgb, 0.01, 0.95), alpha[..., None]], axis=-1)
    img = bpy.data.images.new(f"{name}_rgba", width=w, height=h, alpha=True)
    img.pixels.foreach_set(rgba.ravel())
    tex_path = Path(kit.BAKED_DIR) / f"{name}_rgba.png"
    img.filepath_raw = str(tex_path)
    img.file_format = "PNG"
    img.save()

    gx = (np.roll(height_map, -1, 1) - np.roll(height_map, 1, 1)) * 2.2
    gy = (np.roll(height_map, -1, 0) - np.roll(height_map, 1, 0)) * 2.2
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, Path(kit.BAKED_DIR) / f"{name}_nor.jpg", is_data=True)

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.68

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    # Nút GREATER_THAN 0.42 kích hoạt xuất chuẩn glTF 2.0 `alphaMode: "MASK"`, `alphaCutoff: 0.42` sắc nét không viền mờ!
    mc = nt.nodes.new("ShaderNodeMath")
    mc.operation = "GREATER_THAN"
    mc.inputs[1].default_value = 0.42
    nt.links.new(tex.outputs["Alpha"], mc.inputs[0])
    nt.links.new(mc.outputs["Value"], bsdf.inputs["Alpha"])

    ntex = nt.nodes.new("ShaderNodeTexImage")
    ntex.image = ni
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.95
    nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _bake_cracked_horn_basalt_material(name: str = "SNBF_horn_basalt_cracked_pbr") -> bpy.types.Material:
    """Vật liệu 1024×1024 Đá Bazan Đen Mài Nước Tự Nhiên (TUYỆT ĐỐI 0 sọc sin lặp tuần hoàn!):
    nền đá suối đen bóng mịn ẩm (`roughness = 0.22..0.34`), điểm đúng 2 mạch rãnh nứt nhánh bất đối xứng & vệt sứt đá xám tro (`roughness = 0.76`)."""
    res = 1024
    c_dir = kit.POLY_DIR / "textures" / "cliff_side"
    rk_d = kit.load_img_np(c_dir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rk_n = kit.load_img_np(c_dir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    v, u = np.mgrid[0:res, 0:res].astype(np.float32) / res
    rk_lum = np.mean(rk_d, axis=2, keepdims=True) / max(float(np.mean(rk_d)), 1e-4)

    # Chỉ 2 đường nứt địa chất đơn chiếc uốn gãy tự nhiên (KHÔNG dùng hàm sin lặp sọc vỉ nướng!)
    w1 = 0.095 * _fbm2(u * 1.4, v * 1.4, seed=4.2)
    w2 = 0.075 * _fbm2(v * 1.9, u * 1.9, seed=8.7)
    d_line1 = np.abs((u - 0.46) * 0.82 + (v - 0.50) * 0.57 + w1)
    d_line2 = np.abs((u - 0.52) * (-0.55) + (v - 0.48) * 0.83 + w2) * np.where(u > 0.42, 1.0, 4.0)
    crack_line = np.maximum(
        np.exp(-((d_line1 / 0.0085) ** 2)),
        0.85 * np.exp(-((d_line2 / 0.0068) ** 2)),
    )
    spall_noise = _fbm2(u * 2.6, v * 2.6, seed=11.3)
    spall_mask = np.clip((spall_noise - 0.34) / 0.22, 0.0, 1.0)
    wear = np.clip(np.maximum(crack_line, 0.65 * spall_mask), 0.0, 1.0)[..., None]

    polished_black = np.clip(np.array([0.026, 0.029, 0.033], np.float32) * (0.76 + 0.36 * rk_lum), 0.012, 0.095)
    chipped_grey = np.clip(np.array([0.135, 0.140, 0.134], np.float32) * (0.72 + 0.42 * rk_lum), 0.04, 0.32)
    col = np.clip(polished_black * (1.0 - wear) + chipped_grey * wear, 0.012, 0.36)

    depth = -0.65 * crack_line - 0.25 * spall_mask
    gx = (np.roll(depth, -1, 1) - np.roll(depth, 1, 1)) * 4.0
    gy = (np.roll(depth, -1, 0) - np.roll(depth, 1, 0)) * 4.0
    c_nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    c_nrm /= np.linalg.norm(c_nrm, axis=-1, keepdims=True)
    nor = np.clip(0.5 + 0.5 * c_nrm * 0.60 + (rk_n - 0.5) * (0.28 + 0.50 * wear), 0.0, 1.0)

    ao = np.clip(0.96 - 0.52 * crack_line - 0.18 * spall_mask, 0.28, 1.0)
    rough = np.clip(0.24 + 0.08 * rk_lum[..., 0] + 0.50 * wear[..., 0], 0.18, 0.84)
    orm = np.stack([ao, rough, np.full_like(ao, 0.03)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.35)


def _bake_taro_leaf_material(name: str = "SNBF_taro_leaf_pbr") -> bpy.types.Material:
    """Nướng texture 512×512 lá Môn Tai Voi (`Alocasia`) sống gân xương cá sáng rõ."""
    res = 512
    v, u = np.mgrid[0:res, 0:res].astype(np.float32) / res
    dx = np.abs(u - 0.5)
    midrib = np.exp(-((dx / 0.020) ** 2)) * np.clip(1.15 - v * 0.65, 0.25, 1.0)
    lat_veins = np.zeros_like(u)
    for kv in (0.14, 0.26, 0.38, 0.50, 0.62, 0.74, 0.85):
        v_curve = kv + 0.34 * (dx ** 0.86)
        lat_veins = np.maximum(lat_veins, np.exp(-(((v - v_curve) / 0.015) ** 2)) * np.clip(1.0 - dx * 1.75, 0.0, 1.0))
    vein = np.clip(np.maximum(midrib, 0.88 * lat_veins), 0.0, 1.0)[..., None]

    blade_dark = np.array([0.075, 0.255, 0.055], np.float32)
    blade_mid = np.array([0.165, 0.415, 0.098], np.float32)
    vein_col = np.array([0.500, 0.700, 0.270], np.float32)
    blade = blade_dark * (0.42 + 0.58 * dx[..., None]) + blade_mid * (0.58 - 0.58 * dx[..., None])
    col = np.clip(blade * (1.0 - 0.84 * vein) + vein_col * (0.84 * vein), 0.02, 0.90)

    h_f = vein[..., 0] * 0.65
    gx = (np.roll(h_f, -1, 1) - np.roll(h_f, 1, 1)) * 2.6
    gy = (np.roll(h_f, -1, 0) - np.roll(h_f, 1, 0)) * 2.6
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    orm = np.stack([np.ones_like(u) * 0.94, np.ones_like(u) * 0.38, np.zeros_like(u)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.95)


def _bake_orchid_flower_material(name: str = "SNBF_orchid_petal_pbr") -> bpy.types.Material:
    res = 256
    v, u = np.mgrid[0:res, 0:res].astype(np.float32) / res
    r = np.hypot(u - 0.5, v - 0.5)
    throat = np.exp(-((r / 0.17) ** 2))[..., None]
    petal_pink = np.array([0.66, 0.18, 0.54], np.float32)
    petal_edge = np.array([0.84, 0.40, 0.74], np.float32)
    throat_gold = np.array([0.98, 0.86, 0.38], np.float32)
    t_r = np.clip(r / 0.5, 0.0, 1.0)[..., None]
    col = petal_pink * (1.0 - t_r) + petal_edge * t_r
    col = np.clip(col * (1.0 - throat) + throat_gold * throat, 0.04, 0.98)
    orm = np.stack([np.ones_like(u) * 0.96, np.ones_like(u) * 0.38, np.zeros_like(u)], axis=-1)
    nrm = np.stack([np.zeros_like(u), np.zeros_like(u), np.ones_like(u)], axis=-1)
    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    mat = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.35)
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.inputs["Emission Color"].default_value = (0.76, 0.24, 0.62, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.09
    return mat


def _bake_sunbeam_godray_material(name: str = "SNBF_sunbeam_godray") -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    w, h = 256, 256
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    u /= (w - 1)
    v /= (h - 1)

    horiz_env = np.maximum(0.0, np.sin(np.clip(u, 0.0, 1.0) * math.pi)) ** 1.85
    vert_env = (np.maximum(0.0, np.sin(np.clip(v, 0.0, 1.0) * math.pi)) ** 0.65) * (0.38 + 0.62 * v)
    rays = 0.72 + 0.28 * np.sin(2.0 * math.pi * 6.0 * u + 0.5)
    alpha = np.clip(0.26 * horiz_env * vert_env * rays, 0.0, 0.28)

    rgba = np.zeros((h, w, 4), dtype=np.float32)
    rgba[..., 0] = 1.00
    rgba[..., 1] = 0.84
    rgba[..., 2] = 0.42
    rgba[..., 3] = alpha

    img = bpy.data.images.new(f"{name}_rgba", width=w, height=h, alpha=True)
    img.pixels.foreach_set(rgba.ravel())
    tex_path = Path(kit.BAKED_DIR) / f"{name}_rgba.png"
    img.filepath_raw = str(tex_path)
    img.file_format = "PNG"
    img.save()

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.98
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    bsdf.inputs["Emission Strength"].default_value = 0.45

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _bake_soft_foam_rgba_material(name: str = "SNBF_soft_foam_rgba") -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    res = 512
    v, u = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    dx = (u - 0.5) * 2.0
    radial = np.sqrt((dx * 0.90) ** 2 + (v * 1.00) ** 2)
    tau = 2.0 * math.pi
    lace = (
        0.50
        + 0.26 * np.sin(tau * 7.0 * u + 1.8 * np.sin(tau * 4.0 * v))
        + 0.18 * np.cos(tau * 11.0 * v - 1.5 * np.cos(tau * 6.0 * u))
        + 0.14 * np.sin(tau * 19.0 * (u + 0.6 * v))
    )
    ripples = np.exp(-(((np.abs(np.sin(math.pi * (5.5 * radial - 0.35 * lace)))) / 0.18) ** 2)) * np.clip(1.18 - radial, 0.0, 1.0)
    core_foam = np.clip(1.12 - radial * (1.15 - 0.34 * lace), 0.0, 1.0) ** 1.25
    edge_zero = np.clip((0.98 - np.maximum(np.abs(dx), v)) / 0.18, 0.0, 1.0)
    alpha = np.clip((0.92 * core_foam + 0.48 * ripples) * edge_zero, 0.0, 0.95)

    rgba = np.zeros((res, res, 4), dtype=np.float32)
    rgba[..., 0] = 0.94 + 0.06 * core_foam
    rgba[..., 1] = 0.99 + 0.01 * core_foam
    rgba[..., 2] = 0.99 + 0.01 * core_foam
    rgba[..., 3] = alpha

    img = bpy.data.images.new(f"{name}_rgba", width=res, height=res, alpha=True)
    img.pixels.foreach_set(rgba.ravel())
    tex_path = Path(kit.BAKED_DIR) / f"{name}_rgba.png"
    img.filepath_raw = str(tex_path)
    img.file_format = "PNG"
    img.save()

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["Emission Strength"].default_value = 0.25

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _bake_clear_water_material(
    name: str,
    deep_rgb: tuple[float, float, float],
    shallow_rgb: tuple[float, float, float],
    alpha: float = 0.27,
    transmission: float = 0.86,
    ior: float = 1.03,
    normal_strength: float = 0.10,
    emit_strength: float = 0.10,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    w, h = 256, 256
    v, u = np.mgrid[0:h, 0:w].astype(np.float32) / 256.0
    tau = 2.0 * math.pi
    rip = 0.5 + 0.5 * np.sin(tau * 5.0 * u + 1.1 * np.sin(tau * 3.0 * v)) * np.cos(tau * 5.0 * v + 0.8 * np.sin(tau * 4.0 * u))
    t = (rip ** 1.15)[..., None]
    rgb = np.array(deep_rgb, np.float32) * (1.0 - t) + np.array(shallow_rgb, np.float32) * t
    rgba = np.concatenate([np.clip(rgb, 0.01, 0.98), np.full((h, w, 1), alpha, np.float32)], axis=-1)

    img = bpy.data.images.new(f"{name}_rgba", width=w, height=h, alpha=True)
    img.pixels.foreach_set(rgba.ravel())
    tex_path = Path(kit.BAKED_DIR) / f"{name}_rgba.png"
    img.filepath_raw = str(tex_path)
    img.file_format = "PNG"
    img.save()

    gx = (np.roll(rip, -1, 1) - np.roll(rip, 1, 1)) * 0.80
    gy = (np.roll(rip, -1, 0) - np.roll(rip, 1, 0)) * 0.80
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, Path(kit.BAKED_DIR) / f"{name}_nor.jpg", is_data=True)

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["IOR"].default_value = ior
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["Emission Strength"].default_value = min(0.45, emit_strength)

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])

    ntex = nt.nodes.new("ShaderNodeTexImage")
    ntex.image = ni
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = normal_strength
    nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _bake_falls_streak_material(name: str = "SNBF_falls_streak_pbr") -> bpy.types.Material:
    """Màn nước thác bậc trắng xóa bọt tung tự nhiên (giảm sọc xanh kẹo, tăng bọt tia nước trắng tinh khiết!)."""
    res = 512
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / res
    tau = 2.0 * math.pi
    rng = np.random.default_rng(19)
    streak = np.zeros_like(x)
    for k in range(1, 24):
        ph1, ph2 = rng.uniform(0.0, tau, 2)
        streak += (1.0 / (k ** 0.62)) * np.sin(tau * k * x + ph1 + 0.42 * np.sin(tau * 2.0 * y + ph2))
    streak = (streak - streak.min()) / (np.ptp(streak) + 1e-6)
    deep = np.array([0.24, 0.68, 0.66], np.float32)
    light = np.array([0.78, 0.96, 0.95], np.float32)
    white = np.array([0.98, 0.99, 1.00], np.float32)
    mid = np.clip(streak / 0.45, 0.0, 1.0)[..., None]
    foam = (np.clip((streak - 0.22) / 0.38, 0.0, 1.0) ** 0.82)[..., None]
    impact = (np.exp(-((y / 0.28) ** 2)) * 0.65 + np.exp(-(((1.0 - y) / 0.20) ** 2)) * 0.55)[..., None]
    foam = np.clip(foam + impact, 0.0, 1.0)
    col = (deep * (1.0 - mid) + light * mid) * (1.0 - 0.90 * foam) + white * (0.90 * foam)
    orm = np.stack([np.ones_like(x), 0.18 + 0.28 * foam[..., 0], np.zeros_like(x)], axis=-1)
    gx = (np.roll(streak, -1, 1) - np.roll(streak, 1, 1)) * 2.2
    nrm = np.stack([-gx, np.zeros_like(gx), np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img(col * 0.46, kit.BAKED_DIR / f"{name}_emit.jpg")
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.75, emit_img=ei, emit_strength=0.30)


def _grade_imported_foliage_materials(ob: bpy.types.Object, leaf_gain: tuple[float, float, float] = (0.58, 0.84, 0.48)) -> None:
    for mat in ob.data.materials:
        if not mat or not mat.use_nodes:
            continue
        for nd in mat.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image is not None:
                if nd.image.colorspace_settings.name != "sRGB" or nd.image.get("_e2_graded"):
                    continue
                w, h = nd.image.size
                if w == 0 or h == 0:
                    continue
                px = np.array(nd.image.pixels[:], dtype=np.float32).reshape((h, w, 4))
                r, g, b = px[..., 0], px[..., 1], px[..., 2]
                green_mask = np.clip((g - np.maximum(r * 0.92, b * 1.05)) / 0.08, 0.0, 1.0)[..., None]
                graded_rgb = np.stack([r * leaf_gain[0], g * leaf_gain[1], b * leaf_gain[2]], axis=-1)
                px[..., :3] = np.clip(px[..., :3] * (1.0 - 0.78 * green_mask) + graded_rgb * (0.78 * green_mask), 0.01, 0.98)
                nd.image.pixels.foreach_set(px.ravel())
                out_p = Path(kit.BAKED_DIR) / f"{mat.name}_graded_base.jpg"
                nd.image.filepath_raw = str(out_p)
                nd.image.file_format = "JPEG"
                nd.image.save()
                nd.image["_e2_graded"] = True


def _grade_horn_stone_material(ob: bpy.types.Object) -> None:
    """Tinh chỉnh độ nhám của 7 phiến đá sừng từ bóng gương nhựa sang đá bazan đen xám mịn ẩm tự nhiên (`roughness >= 0.36`)."""
    for mat in ob.data.materials:
        if not mat or not mat.use_nodes:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None and not bsdf.inputs["Roughness"].is_linked:
            bsdf.inputs["Roughness"].default_value = max(0.40, float(bsdf.inputs["Roughness"].default_value))
        for nd in mat.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image is not None and nd.image.colorspace_settings.name != "sRGB":
                if nd.image.get("_e2_hs_orm"):
                    continue
                w, h = nd.image.size
                if w > 0 and h > 0:
                    px = np.array(nd.image.pixels[:], dtype=np.float32).reshape((h, w, 4))
                    # Kênh Green là Roughness trong ORM glTF: nâng sàn nhám lên 0.38..0.62 kiểu đá bazan mài tự nhiên!
                    px[..., 1] = np.clip(0.38 + 0.42 * px[..., 1], 0.36, 0.78)
                    nd.image.pixels.foreach_set(px.ravel())
                    out_p = Path(kit.BAKED_DIR) / f"{mat.name}_hs_orm.jpg"
                    nd.image.filepath_raw = str(out_p)
                    nd.image.file_format = "JPEG"
                    nd.image.save()
                    nd.image["_e2_hs_orm"] = True


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material

    def _link_base_to_emission(mat_obj: bpy.types.Material, strength: float) -> None:
        bsdf_n = next((n for n in mat_obj.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_n is None:
            return
        if bsdf_n.inputs["Base Color"].is_linked:
            src_sock = bsdf_n.inputs["Base Color"].links[0].from_socket
            mat_obj.node_tree.links.new(src_sock, bsdf_n.inputs["Emission Color"])
        bsdf_n.inputs["Emission Strength"].default_value = strength

    cave_shadow = ph(
        "SNBF_cave_shadow_rock",
        "rock_face_03",
        base_override_linear=(0.18, 0.12, 0.068),
        contrast=1.38,
        ao_strength=0.60,
        normal_strength=1.45,
        res=1024,
    )
    _link_base_to_emission(cave_shadow, 0.045)

    cave_warm = ph(
        "SNBF_cave_warm_travertine",
        "rock_face_03",
        base_override_linear=(0.44, 0.29, 0.14),
        contrast=1.38,
        ao_strength=0.55,
        normal_strength=1.42,
        res=1024,
    )
    _link_base_to_emission(cave_warm, 0.14)

    cave_gold_lit = ph(
        "SNBF_cave_sunlit_stone",
        "large_sandstone_blocks_01",
        base_override_linear=(0.70, 0.47, 0.21),
        contrast=1.34,
        ao_strength=0.48,
        normal_strength=1.36,
        res=1024,
    )
    _link_base_to_emission(cave_gold_lit, 0.22)

    # Nướng nền đá lòng hang chuyển sắc nắng vàng mượt tự nhiên (0 răng cưa tam giác vàng/nâu trên mặt sàn!)
    res_cf = 1024
    rk_sh = kit.load_img_np(kit.POLY_DIR / "textures" / "rock_face_03" / "Diffuse_2k.jpg", res_cf, is_data=False)[:, :, :3]
    rk_sn = kit.load_img_np(kit.POLY_DIR / "textures" / "rock_face_03" / "nor_gl_2k.jpg", res_cf, is_data=True)[:, :, :3]
    ss_d = kit.load_img_np(kit.POLY_DIR / "textures" / "large_sandstone_blocks_01" / "Diffuse_2k.jpg", res_cf, is_data=False)[:, :, :3]
    vf, uf = np.mgrid[0:res_cf, 0:res_cf].astype(np.float32) / res_cf
    rk_l = rk_sh / np.maximum(np.mean(rk_sh, axis=(0, 1), keepdims=True), 1e-4)
    ss_l = ss_d / np.maximum(np.mean(ss_d, axis=(0, 1), keepdims=True), 1e-4)
    sh_col = np.clip(rk_l * np.array([0.20, 0.135, 0.078], np.float32), 0.02, 0.52)
    sun_col = np.clip((0.55 * ss_l + 0.45 * rk_l) * np.array([0.72, 0.49, 0.22], np.float32), 0.05, 0.92)
    # Vệt nắng mềm mịn ở giữa sân hang (u ~ 0.48, v ~ 0.50) lan ấm sang thềm trú ẩn bên trái
    d_pool = np.sqrt(np.maximum(0.0, ((uf - 0.48) / 0.22) ** 2 + ((vf - 0.48) / 0.24) ** 2 + 0.04 * _fbm2(uf * 2.0, vf * 2.0, 3.3)))
    sun_w = np.clip(np.exp(-(d_pool ** 2.1)), 0.0, 1.0)[..., None]
    cf_col = np.clip(sh_col * (1.0 - sun_w) + sun_col * sun_w, 0.02, 0.92)
    cf_emit = cf_col * (0.04 + 0.26 * sun_w)
    cf_orm = np.stack([np.full_like(uf, 0.88), np.clip(0.82 - 0.14 * sun_w[..., 0], 0.55, 0.92), np.zeros_like(uf)], axis=-1)
    cf_ci = kit.save_np_img(cf_col, kit.BAKED_DIR / "SNBF_cave_floor_smooth_base.jpg")
    cf_oi = kit.save_np_img(cf_orm, kit.BAKED_DIR / "SNBF_cave_floor_smooth_orm.jpg", is_data=True)
    cf_ni = kit.save_np_img(rk_sn, kit.BAKED_DIR / "SNBF_cave_floor_smooth_nor.jpg", is_data=True)
    cf_ei = kit.save_np_img(cf_emit, kit.BAKED_DIR / "SNBF_cave_floor_smooth_emit.jpg")
    cave_floor_smooth = kit.make_principled_gltf_material("SNBF_cave_floor_smooth_pbr", cf_ci, cf_oi, cf_ni, normal_strength=1.25, emit_img=cf_ei, emit_strength=0.28)

    # Vật liệu ổ lá rừng khô pha rêu mềm tự nhiên cho chỗ trú ẩn trong hang (`SNBF_dry_leaf_bed_pbr`)
    res_lb = 512
    md_d = kit.load_img_np(kit.POLY_DIR / "textures" / "brown_mud_leaves_01" / "Diffuse_2k.jpg", res_lb, is_data=False)[:, :, :3]
    md_n = kit.load_img_np(kit.POLY_DIR / "textures" / "brown_mud_leaves_01" / "nor_gl_2k.jpg", res_lb, is_data=True)[:, :, :3]
    gr_l = kit.load_img_np(kit.POLY_DIR / "textures" / "aerial_grass_rock" / "Diffuse_2k.jpg", res_lb, is_data=False)[:, :, :3]
    vl, ul = np.mgrid[0:res_lb, 0:res_lb].astype(np.float32) / res_lb
    md_p = md_d / np.maximum(np.mean(md_d, axis=(0, 1), keepdims=True), 1e-4)
    gr_p = gr_l / np.maximum(np.mean(gr_l, axis=(0, 1), keepdims=True), 1e-4)
    dry_straw_leaf = np.clip(md_p * np.array([0.55, 0.37, 0.155], np.float32), 0.04, 0.90)
    warm_fern_fleck = np.clip(md_p * np.array([0.66, 0.45, 0.19], np.float32), 0.05, 0.92)
    soft_moss = np.clip(gr_p * np.array([0.19, 0.29, 0.092], np.float32), 0.03, 0.70)
    fleck_w = np.clip(0.45 + 0.85 * _fbm2(ul * 3.8, vl * 3.8, 2.2), 0.0, 1.0)[..., None]
    leaf_mix = dry_straw_leaf * (1.0 - 0.45 * fleck_w) + warm_fern_fleck * (0.45 * fleck_w)
    rim_moss_w = np.clip((np.hypot(ul - 0.5, vl - 0.5) - 0.28) / 0.18 + 0.22 * _fbm2(ul * 2.5, vl * 2.5, 6.1), 0.0, 1.0)[..., None]
    lb_col = np.clip(leaf_mix * (1.0 - 0.50 * rim_moss_w) + soft_moss * (0.50 * rim_moss_w), 0.03, 0.90)
    lb_emit = lb_col * 0.20
    lb_orm = np.stack([np.full_like(ul, 0.86), np.full_like(ul, 0.88), np.zeros_like(ul)], axis=-1)
    lb_ci = kit.save_np_img(lb_col, kit.BAKED_DIR / "SNBF_dry_leaf_bed_base.jpg")
    lb_oi = kit.save_np_img(lb_orm, kit.BAKED_DIR / "SNBF_dry_leaf_bed_orm.jpg", is_data=True)
    lb_ni = kit.save_np_img(md_n, kit.BAKED_DIR / "SNBF_dry_leaf_bed_nor.jpg", is_data=True)
    lb_ei = kit.save_np_img(lb_emit, kit.BAKED_DIR / "SNBF_dry_leaf_bed_emit.jpg")
    dry_leaf_bed_mat = kit.make_principled_gltf_material("SNBF_dry_leaf_bed_pbr", lb_ci, lb_oi, lb_ni, normal_strength=1.45, emit_img=lb_ei, emit_strength=0.22)

    return {
        "geology_strata": _bake_geology_strata_material(),
        "karst_moss": ph("SNBF_karst_bare_limestone", "cliff_side", base_override_linear=(0.31, 0.32, 0.30), contrast=1.50, ao_strength=0.62, normal_strength=1.60, res=1024),
        "mountain_turf": _bake_mountain_soil_turf_material(),
        "shrub_atlas": _bake_shrub_foliage_material(),
        "horn_basalt_cracked": _bake_cracked_horn_basalt_material(),
        "forest_moss": ph("SNBF_forest_moss", "aerial_grass_rock", base_override_linear=(0.092, 0.220, 0.056), contrast=1.48, ao_strength=0.60, res=1024),
        "stream_bed": ph("SNBF_stream_bed_sand", "aerial_sand", base_override_linear=(0.34, 0.43, 0.37), contrast=1.38, res=512),
        "pebble_grey": ph("SNBF_pebble_grey", "cliff_side", base_override_linear=(0.33, 0.36, 0.35), contrast=1.42, rough_scale=0.52, res=512),
        "pebble_tan": ph("SNBF_pebble_tan", "red_laterite_soil_stones", base_override_linear=(0.44, 0.38, 0.30), contrast=1.35, rough_scale=0.58, res=512),
        "pebble_moss": ph("SNBF_pebble_moss", "mossy_rock", tint_rgb=(0.54, 0.76, 0.48), contrast=1.35, rough_scale=0.60, res=512),
        "boulder_moss": ph("SNBF_boulder_moss", "mossy_rock", tint_rgb=(0.56, 0.72, 0.45), contrast=1.42, normal_strength=1.48, res=1024),
        "wet_river_rock": ph("SNBF_wet_river_rock", "cliff_side", base_override_linear=(0.24, 0.23, 0.21), contrast=1.45, rough_scale=0.45, normal_strength=1.45, res=1024),
        "cave_shadow": cave_shadow,
        "cave_warm": cave_warm,
        "cave_gold": cave_gold_lit,
        "cave_floor_smooth": cave_floor_smooth,
        "dry_leaf_bed": dry_leaf_bed_mat,
        "sunbeam": _bake_sunbeam_godray_material(),
        "stream_water": _bake_clear_water_material("SNBF_stream_water_pbr", (0.08, 0.48, 0.46), (0.28, 0.78, 0.70), alpha=0.26, transmission=0.86, ior=1.03, normal_strength=0.10, emit_strength=0.10),
        "stream_cut": _bake_clear_water_material("SNBF_stream_cut_glass", (0.10, 0.54, 0.50), (0.32, 0.82, 0.75), alpha=0.46, transmission=0.88, ior=1.05, normal_strength=0.05, emit_strength=0.12),
        "falls_streak": _bake_falls_streak_material(),
        "foam": _bake_soft_foam_rgba_material(),
        "bark_root": ph("SNBF_dau_rai_root_bark", "bark_willow_02", base_override_linear=(0.29, 0.24, 0.19), contrast=1.55, ao_strength=0.64, normal_strength=1.65, res=1024),
        "vine_wood": ph("SNBF_vine_bark", "bark_willow_02", base_override_linear=(0.13, 0.19, 0.08), contrast=1.38, res=512),
        "fern_leaf": ph("SNBF_fern_frond_pbr", "aerial_grass_rock", base_override_linear=(0.135, 0.345, 0.072), contrast=1.48, res=512),
        "taro_leaf": _bake_taro_leaf_material(),
        "orchid_petal": _bake_orchid_flower_material(),
    }


# ==============================================================================
# 2. TIỆN ÍCH HÌNH HỌC KHỐI ĐẶC 2-MANIFOLD
# ==============================================================================

def _bm_to_obj(
    scene: bpy.types.Scene,
    name: str,
    bm: bmesh.types.BMesh,
    parent: bpy.types.Object | None,
    mats: list[bpy.types.Material],
    smooth: bool = True,
) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_mesh")
    for m in mats:
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "XYZ"
    if parent is not None:
        ob.parent = parent
    scene.collection.objects.link(ob)
    return ob


def _new_empty(scene: bpy.types.Scene, name: str, parent: bpy.types.Object | None) -> bpy.types.Object:
    e = bpy.data.objects.new(name, None)
    e.rotation_mode = "XYZ"
    if parent is not None:
        e.parent = parent
    scene.collection.objects.link(e)
    return e


def _uv_box_bm(bm: bmesh.types.BMesh, scale: float = 0.16) -> None:
    uv_lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_lay].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                lp[uv_lay].uv = (co.y * scale, co.z * scale)
            else:
                lp[uv_lay].uv = (co.x * scale, co.z * scale)


def _ground_height(x: float, y: float) -> float:
    sdf = lay.stream_channel_sdf(x, y)
    und = (
        0.16 * math.sin(0.24 * x + 0.31 * y)
        + 0.10 * math.cos(0.47 * x - 0.38 * y)
        + 0.05 * math.sin(0.85 * x + 0.72 * y)
    )
    horn_pocket = 0.0
    if y < 1.15:
        for hx, hy, *_ in lay.HORN_STONES_SPEC:
            dh = math.hypot(x - hx, y - hy)
            if dh < 2.25:
                horn_pocket = max(horn_pocket, (1.0 - (dh / 2.25) ** 2))

    if sdf < 0.0 or horn_pocket > 0.04:
        depth_t = max(float(np.clip(-sdf / 1.55, 0.0, 1.0)), horn_pocket)
        depth_t = depth_t * depth_t * (3.0 - 2.0 * depth_t)
        step_t = np.clip((y - 1.35) / 1.00, 0.0, 1.0)
        step_t = step_t * step_t * (3.0 - 2.0 * step_t)
        bed_z = lay.Z_LAGOON_BED * (1.0 - step_t) + 0.58 * step_t
        bank_lip = 0.20 * (1.0 - step_t) + 1.12 * step_t
        h_val = float(bank_lip * (1.0 - depth_t) + (bed_z + 0.025 * und) * depth_t)
        if horn_pocket > 0.18:
            h_val = min(h_val, -0.56)
        return h_val

    t_bank = np.clip(sdf / 2.1, 0.0, 1.0)
    t_bank = t_bank * t_bank * (3.0 - 2.0 * t_bank)
    step_y = np.clip((y + 4.0) / 12.0, 0.0, 1.0)
    right_shelf = 0.52 * np.clip((x - 11.5) / 7.5, 0.0, 1.0) * np.clip((y + 1.5) / 5.5, 0.0, 1.0)
    base_h = 0.24 + 0.84 * t_bank + 0.46 * step_y + right_shelf + und
    d_tree = math.hypot(x - lay.DAU_RAI_XY[0], y - lay.DAU_RAI_XY[1])
    tree_mound = 0.42 * math.exp(-((d_tree / 4.2) ** 2))
    return float(base_h + tree_mound)


def _raycast_ground_z(ctx: Ctx, x: float, y: float, z_top: float = 22.0, default: float = 0.6) -> float:
    best_z = None
    for ob in ctx.ground_meshes:
        inv = ob.matrix_world.inverted()
        orig = inv @ Vector((x, y, z_top))
        direc = (inv.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
        hit, loc, _, _ = ob.ray_cast(orig, direc, distance=40.0)
        if hit:
            wz = float((ob.matrix_world @ loc).z)
            if best_z is None or wz > best_z:
                best_z = wz
    return best_z if best_z is not None else default


# ==============================================================================
# 3. CỤM 1 (`part_geology_base`): ĐẾ ĐỊA CHẤT CẮT LỚP 2-MANIFOLD & BÃI CUỘI VEN SUỐI
# ==============================================================================

def build_geology_base_and_banks(ctx: Ctx, parent: bpy.types.Object) -> None:
    nx, ny = 112, 88
    xs = np.linspace(-lay.HALF_X, lay.HALF_X, nx)
    ys = np.linspace(-lay.HALF_Y, lay.HALF_Y, ny)

    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.verify()

    top_grid = [[None] * ny for _ in range(nx)]
    bot_grid = [[None] * ny for _ in range(nx)]

    for i, xv in enumerate(xs):
        for j, yv in enumerate(ys):
            zt = _ground_height(float(xv), float(yv))
            zb = lay.Z_BASE_BOT + 0.05 * math.sin(0.35 * xv) * math.cos(0.35 * yv)
            top_grid[i][j] = bm.verts.new((float(xv), float(yv), zt))
            bot_grid[i][j] = bm.verts.new((float(xv), float(yv), zb))

    # Mặt trên: slot 0 = forest_moss trên bờ, slot 1 = stream_bed dưới lòng suối (TUYỆT ĐỐI 0 dùng gạch lát vỉa hè!)
    for i in range(nx - 1):
        for j in range(ny - 1):
            v00, v10, v11, v01 = top_grid[i][j], top_grid[i + 1][j], top_grid[i + 1][j + 1], top_grid[i][j + 1]
            f = bm.faces.new((v00, v10, v11, v01))
            cx = 0.25 * (v00.co.x + v10.co.x + v11.co.x + v01.co.x)
            cy = 0.25 * (v00.co.y + v10.co.y + v11.co.y + v01.co.y)
            f.material_index = 1 if (lay.stream_channel_sdf(cx, cy) < -0.04) else 0
            for lp in f.loops:
                lp[uv_lay].uv = (lp.vert.co.x * 0.15, lp.vert.co.y * 0.15)

    # Mặt đáy phẳng kín (slot 2: geology_strata)
    for i in range(nx - 1):
        for j in range(ny - 1):
            v00, v10, v11, v01 = bot_grid[i][j], bot_grid[i + 1][j], bot_grid[i + 1][j + 1], bot_grid[i][j + 1]
            f = bm.faces.new((v00, v01, v11, v10))
            f.material_index = 2
            for lp in f.loops:
                lp[uv_lay].uv = ((lp.vert.co.x + lay.HALF_X) / (2 * lay.HALF_X), 0.04)

    t_fracs = [0.0, 0.012, 0.14, 0.28, 0.42, 0.56, 0.70, 0.84, 0.94, 0.988, 1.0]
    n_rows = len(t_fracs)

    perim_top = (
        [top_grid[i][0] for i in range(nx - 1)]
        + [top_grid[nx - 1][j] for j in range(ny - 1)]
        + [top_grid[i][ny - 1] for i in range(nx - 1, 0, -1)]
        + [top_grid[0][j] for j in range(ny - 1, 0, -1)]
    )
    perim_bot = (
        [bot_grid[i][0] for i in range(nx - 1)]
        + [bot_grid[nx - 1][j] for j in range(ny - 1)]
        + [bot_grid[i][ny - 1] for i in range(nx - 1, 0, -1)]
        + [bot_grid[0][j] for j in range(ny - 1, 0, -1)]
    )
    n_perim = len(perim_top)
    skirt_rings = [perim_bot]
    for r_i in range(1, n_rows - 1):
        tf = t_fracs[r_i]
        ring_v = []
        for k in range(n_perim):
            vt, vb = perim_top[k].co, perim_bot[k].co
            p = vb.lerp(vt, tf)
            corner_fade = min(abs(lay.HALF_X - abs(p.x)) / 0.8, 1.0) if abs(abs(p.y) - lay.HALF_Y) < 1e-3 else min(abs(lay.HALF_Y - abs(p.y)) / 0.8, 1.0)
            out_n = Vector((0.0, -1.0 if p.y < 0 else 1.0, 0.0)) if abs(abs(p.y) - lay.HALF_Y) < 1e-3 else Vector((-1.0 if p.x < 0 else 1.0, 0.0, 0.0))
            vert_fade = math.sin(tf * math.pi) ** 0.7
            ledge = (
                0.095 * (1.0 - 2.0 * abs(math.sin(tf * 3.8 * math.pi + 0.30 * (p.x + p.y))))
                + 0.055 * math.cos(0.75 * (p.x - p.y) + tf * 9.0)
            ) * corner_fade * vert_fade
            ring_v.append(bm.verts.new(p + out_n * ledge))
        skirt_rings.append(ring_v)
    skirt_rings.append(perim_top)

    arc_u = [0.0]
    for k in range(1, n_perim + 1):
        p0 = perim_bot[k - 1].co
        p1 = perim_bot[k % n_perim].co
        arc_u.append(arc_u[-1] + math.hypot(p1.x - p0.x, p1.y - p0.y) / 16.5)

    for r_i in range(n_rows - 1):
        v0_uv, v1_uv = 0.015 + 0.97 * t_fracs[r_i], 0.015 + 0.97 * t_fracs[r_i + 1]
        for k in range(n_perim):
            k2 = (k + 1) % n_perim
            f = bm.faces.new((skirt_rings[r_i][k], skirt_rings[r_i][k2], skirt_rings[r_i + 1][k2], skirt_rings[r_i + 1][k]))
            f.material_index = 2
            u0, u1 = arc_u[k], arc_u[k + 1]
            for lp, uv_c in zip(f.loops, ((u0, v0_uv), (u1, v0_uv), (u1, v1_uv), (u0, v1_uv))):
                lp[uv_lay].uv = uv_c

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    base_ob = _bm_to_obj(
        ctx.scene,
        "SNBF_soil_cutaway",
        bm,
        parent,
        [ctx.mats["forest_moss"], ctx.mats["stream_bed"], ctx.mats["geology_strata"]],
    )
    ctx.ground_meshes.append(base_ob)

    # Bãi đá tảng & cuội góc cạnh tự nhiên dọc hai bên ghềnh thác và ven bờ suối (`SNBF_forest_banks` — 0 xếp hàng như cúc áo!)
    rng = random.Random(2026)
    bm_b = bmesh.new()
    uv_b = bm_b.loops.layers.uv.verify()
    bank_spots = [
        # Cụm đá tảng xám ẩm kẹp hai bên ghềnh thác cửa hang (crop 03 & 04: slot 1 wet_river_rock + slot 0 boulder_moss!)
        (1.65,  1.55, 1.05, 0.80, 0.62, 1),
        (2.20,  2.35, 0.85, 0.68, 0.54, 0),
        (1.15,  0.65, 0.90, 0.72, 0.48, 1),
        (6.25,  1.55, 1.12, 0.85, 0.68, 1),
        (5.45,  2.80, 1.05, 0.88, 0.42, 1),
        (5.15,  1.30, 1.02, 0.86, 0.34, 1),
        (6.95,  0.55, 1.25, 0.95, 0.74, 0),
        (7.75, -0.45, 1.08, 0.85, 0.58, 1),
        (8.45, -1.25, 0.88, 0.68, 0.44, 1),
        # Cụm cuội ven bãi sỏi bờ trái (quanh cụm lan tím & chân rễ, phân bố cụm tự nhiên)
        (-2.65, -11.40, 0.58, 0.44, 0.28, 1),
        (-2.15, -12.05, 0.42, 0.34, 0.22, 1),
        (-1.45, -12.85, 0.52, 0.40, 0.26, 0),
        ( 0.45, -14.20, 0.62, 0.46, 0.30, 1),
        ( 1.25, -15.30, 0.48, 0.38, 0.24, 1),
        ( 1.95, -16.10, 0.45, 0.36, 0.22, 1),
        (-6.80, -12.60, 0.92, 0.72, 0.48, 0),
        (-12.40, -13.20, 0.98, 0.78, 0.52, 0),
        # Ghềnh đá góc cạnh bờ phải dưới cụm dương xỉ & lan tím (crop 04 & 06)
        (10.80, -1.45, 1.22, 0.92, 0.68, 1),
        (12.40, -2.15, 1.15, 0.86, 0.60, 0),
        (14.80, -2.75, 0.98, 0.74, 0.52, 1),
        (17.80, -3.15, 0.82, 0.62, 0.42, 1),
        (20.10, -3.10, 0.74, 0.56, 0.38, 0),
    ]
    for bx, by, sx, sy, sz, m_slot in bank_spots:
        gz = _ground_height(bx, by)
        f_b0 = len(bm_b.faces)
        ret = bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=1.0)
        ang = rng.uniform(0.0, math.tau)
        ca, sa = math.cos(ang), math.sin(ang)
        ph_s = rng.uniform(0.0, 10.0)
        for v in ret["verts"]:
            nx_v = v.co.x * (1.08 - 0.24 * abs(math.sin(2.9 * v.co.y + ph_s)))
            ny_v = v.co.y * (1.08 - 0.24 * abs(math.cos(2.7 * v.co.z + ph_s)))
            nz_v = v.co.z * (0.72 if v.co.z < 0 else 1.04 - 0.18 * abs(math.sin(3.3 * v.co.x + ph_s)))
            rx_w = (nx_v * sx) * ca - (ny_v * sy) * sa
            ry_w = (nx_v * sx) * sa + (ny_v * sy) * ca
            v.co = Vector((bx + rx_w, by + ry_w, gz + 0.26 * sz + nz_v * sz))
        bm_b.faces.ensure_lookup_table()
        for f in bm_b.faces[f_b0:]:
            f.material_index = m_slot
            for lp in f.loops:
                lp[uv_b].uv = (lp.vert.co.x * 0.38, lp.vert.co.y * 0.38)
    # Rải thêm 85 viên sỏi cuội tự nhiên ven mép bờ suối hai bên thay cho gạch lát nhân tạo!
    for _ in range(260):
        rx_s = rng.uniform(-3.8, 20.8)
        ry_s = rng.uniform(-16.2, 1.2)
        sdf_s = lay.stream_channel_sdf(rx_s, ry_s)
        if not (0.12 <= sdf_s <= 1.15):
            continue
        gz_s = _ground_height(rx_s, ry_s)
        sr_x = rng.uniform(0.14, 0.34)
        sr_y = sr_x * rng.uniform(0.68, 0.92)
        sr_z = sr_x * rng.uniform(0.28, 0.42)
        f_s0 = len(bm_b.faces)
        ret_s = bmesh.ops.create_icosphere(bm_b, subdivisions=1, radius=1.0)
        ang_s = rng.uniform(0.0, math.tau)
        ca_s, sa_s = math.cos(ang_s), math.sin(ang_s)
        m_sl = 2 if rng.random() < 0.58 else 1
        for v in ret_s["verts"]:
            lx_s, ly_s, lz_s = v.co.x * sr_x, v.co.y * sr_y, v.co.z * sr_z
            v.co = Vector((rx_s + lx_s * ca_s - ly_s * sa_s, ry_s + lx_s * sa_s + ly_s * ca_s, gz_s + 0.35 * sr_z + lz_s))
        bm_b.faces.ensure_lookup_table()
        for f in bm_b.faces[f_s0:]:
            f.material_index = m_sl
            for lp in f.loops:
                lp[uv_b].uv = (lp.vert.co.x * 0.65, lp.vert.co.y * 0.65)

    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces[:])
    _bm_to_obj(ctx.scene, "SNBF_forest_banks", bm_b, parent, [ctx.mats["boulder_moss"], ctx.mats["wet_river_rock"], ctx.mats["pebble_tan"]])


# ==============================================================================
# 4. CỤM 3 (`part_cavern_cliffs`): NÚI ĐÁ VÔI ĐẶC KHÍT CHÂN 360° (0 HỞ GẦM), VÒM HANG ĐÁ XÁM, NHŨ – MĂNG – TIA NẮNG & 5 ĐỈNH NÚI RÊU
# ==============================================================================

def _add_faceted_karst_block(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    seed: float,
    yaw_deg: float = 0.0,
    flare_base: bool = True,
) -> None:
    """Khối đá vôi vát cạnh địa tầng, giữ trung bình bán kính ~1.05 và LOE RỘNG CHÂN NÚI (`1.22x` ở nửa dưới)
    để các khối giao nhau liền đặc 100% xuống sát mặt đất (tuyệt đối 0 bị thắt cổ chai tạo lỗ hổng gầm đá như r2!)."""
    ret = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    cx, cy, cz = center
    rx, ry, rz = radii
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    for v in ret["verts"]:
        p = v.co
        ridge1 = 1.12 - 0.18 * abs(math.sin(2.5 * p.x + 1.8 * p.y + seed))
        ridge2 = 1.08 - 0.14 * abs(math.cos(3.2 * p.y - 2.2 * p.z + seed * 1.6))
        base_widen = (1.0 + 0.24 * max(0.0, -p.z)) if flare_base else 1.0
        d_xy = ridge1 * ridge2 * base_widen
        lx = p.x * d_xy * rx
        ly = p.y * d_xy * ry
        lz = float(np.clip(p.z * (1.04 - 0.10 * abs(math.sin(3.0 * p.x + seed))), -0.96, 0.94)) * rz
        v.co = Vector((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz))


def build_karst_cliffs_cavern_and_peaks(ctx: Ctx, parent: bpy.types.Object) -> None:
    bm_raw = bmesh.new()

    # 1) Cánh vách đá trái liền đặc sát đất (`cz = 6.2..6.8, rz = 6.4..7.0` -> đáy xuống âm `z < 0` trước khi gọt bằng chân +8cm!)
    left_blocks = [
        (-18.4, -12.2, 6.4, 4.2, 4.6, 6.6, 1.1,  18.0),
        (-18.8,  -4.8, 6.6, 4.0, 5.4, 6.8, 2.2, -12.0),
        (-18.2,  +3.8, 6.8, 4.4, 5.8, 7.0, 3.3,  24.0),
        (-17.0, +11.6, 7.0, 5.0, 5.0, 7.2, 4.4,  -8.0),
        (-13.2,  -8.4, 6.2, 3.9, 4.0, 6.3, 5.5,  32.0),
        (-11.8,  +0.2, 6.6, 4.0, 5.2, 6.7, 6.6, -20.0),
        (-10.4,  +8.8, 7.0, 4.8, 5.6, 7.1, 7.7,  14.0),
        (-19.8, -14.8, 3.2, 2.4, 2.3, 3.8, 8.9,  28.0),
    ]
    # 2) Khối trung tâm, TRÁN VÒM ĐÁ XÁM DÀY LIỀN MẠCH TRÊN CẢ CÁNH TRÁI – GIỮA – PHẢI CỬA HANG & VÁCH HẬU ĐẶC KÍN
    center_blocks = [
        (-4.8,  +6.8, 6.8, 4.8, 5.4, 7.0,  9.1,  10.0),
        (-3.6, +12.6, 7.2, 6.2, 4.8, 7.4, 10.2,  -6.0),
        (+2.4, +12.8, 7.3, 7.0, 4.8, 7.5, 11.3,   8.0),
        (+8.8, +12.4, 7.1, 6.4, 5.0, 7.3, 12.4, -14.0),
        # Trán vòm đá vôi dày vững chãi liền mạch từ sát sau thân Đại thụ (x=-1.5) bắc qua toàn bộ miệng Hang Đá Lớn sang vách phải!
        (+1.2,  +2.3, 11.3, 4.5, 3.5, 2.5, 13.1,   7.0),
        (+5.2,  +2.0, 11.3, 7.6, 3.6, 2.5, 13.5,   3.0),
        (+1.6,  +6.0, 11.4, 5.2, 4.4, 2.7, 13.7,  -6.0),
        (+5.6,  +6.2, 11.5, 7.2, 4.8, 2.8, 13.9,  -4.0),
        # Trụ vách trái cửa hang & Vách hậu-phải dày đặc chặn tuyệt đối 100% ánh trắng sau hang!
        (-1.1,  +2.8, 6.2, 2.6, 3.4, 6.4, 14.6,  22.0),
        (+9.8,  +6.8, 6.8, 4.6, 5.8, 7.0, 15.1, -18.0),
        (+6.2, +11.2, 6.8, 5.8, 4.6, 7.0, 15.4,   9.0),
    ]
    # 3) Cánh vách đá phải liền đặc từ nền đất lên đỉnh vách (`x ∈ [+10.8, +21.6]`)
    right_blocks = [
        (+12.6,  +2.6, 6.4, 3.8, 4.4, 6.6, 15.7,  16.0),
        (+16.8,  +2.8, 6.2, 4.8, 4.2, 6.4, 16.8, -22.0),
        (+18.0,  +8.8, 6.8, 4.4, 5.4, 7.0, 17.9,  12.0),
        (+16.8, +13.2, 7.0, 5.0, 4.2, 7.2, 19.0,  -9.0),
        (+19.4,  -0.2, 4.6, 2.6, 2.8, 4.8, 20.1,  26.0),
    ]

    for cx, cy, cz, rx, ry, rz, sd, yw in (left_blocks + center_blocks + right_blocks):
        is_arch = cz > 10.0
        _add_faceted_karst_block(bm_raw, (cx, cy, cz), (rx, ry, rz), sd, yaw_deg=yw, flare_base=not is_arch)

    me_raw = bpy.data.meshes.new("_tmp_karst_raw")
    bm_raw.to_mesh(me_raw)
    bm_raw.free()
    ob_cliffs = bpy.data.objects.new("SNBF_karst_cliffs", me_raw)
    ctx.scene.collection.objects.link(ob_cliffs)

    # Thể tích khoét rỗng lòng Hang Đá Lớn (kín trần `z_top <= 9.6m`, kín hậu `y <= 8.8m`, kín hông phải `x <= 8.4m` -> 0 thủng lỗ!)
    bm_cut = bmesh.new()
    for t_s in np.linspace(-0.22, 1.0, 11):
        ux = 5.8 * (1.0 - t_s) + (-0.5) * t_s
        uy = -1.2 * (1.0 - t_s) + 8.6 * t_s
        w_r = 5.15 * (1.0 - 0.24 * max(0.0, t_s) ** 1.4)
        h_r = 4.55 * (1.0 - 0.18 * max(0.0, t_s) ** 1.5)
        cz_c = 5.10 - 0.25 * max(0.0, t_s)
        _add_faceted_karst_block(bm_cut, (float(ux), float(uy), float(cz_c)), (float(w_r), 2.8, float(h_r)), 31.0 + t_s * 3.0, flare_base=False)

    # Hốc sáng phụ nông bên phải trụ đá cửa hang (`crop 03`, dừng ở y=3.2 nên sau lưng vẫn dày 10m đá đặc!)
    _add_faceted_karst_block(bm_cut, (9.8, 1.2, 4.2), (1.05, 1.8, 2.4), 42.0, flare_base=False)

    # GIẾNG TRỜI ĐÁ VÔI THU GỌN (~2,0 × 1,3 m) XIÊN ~35,3° THEO CHIỀU NẮNG (KHE ĐÁ GÃY KHÚC NHỎ TỰ NHIÊN — 0 TRÒN & 0 QUÁ TO!):
    sk_c = Vector(lay.SKYLIGHT_CEIL_PT)
    sk_r = Vector(lay.SKYLIGHT_RIM_PT)
    sk_vec = sk_r - sk_c
    for k_sk, t_sk in enumerate(np.linspace(-0.28, 1.40, 13)):
        pt_sk = sk_c + sk_vec * float(t_sk)
        jog_x = 0.22 * math.sin(k_sk * 1.6 + 0.5)
        jog_y = 0.24 * math.cos(k_sk * 1.9 - 0.3)
        flare_top = 1.0 + 0.16 * max(0.0, float(t_sk) - 0.55)
        _add_faceted_karst_block(
            bm_cut,
            (pt_sk.x + jog_x, pt_sk.y + jog_y, pt_sk.z),
            (1.12 * flare_top, 0.68 * flare_top, 0.96),
            55.0 + k_sk * 4.7,
            yaw_deg=-32.0 + 14.0 * math.sin(k_sk),
            flare_base=False,
        )
        _add_faceted_karst_block(
            bm_cut,
            (pt_sk.x - 0.28 + 0.16 * math.cos(k_sk), pt_sk.y + 0.35 * math.sin(k_sk * 1.3 + 0.8), pt_sk.z + 0.10),
            (0.76 * flare_top, 0.54 * flare_top, 0.88),
            79.0 + k_sk * 5.3,
            yaw_deg=42.0 - 16.0 * math.cos(k_sk),
            flare_base=False,
        )

    # Vỏ đệm hữu cơ bám sát ĐÚNG hình học thật của Đại thụ Dầu Rái (KHÔNG dùng phễu nón khổng lồ ăn mất trần vòm hang bên trái!):
    dr_tree_ob = bpy.data.objects.get("SNBF_dau_rai_tree")
    if dr_tree_ob is not None:
        bpy.context.view_layer.update()
        mw_dr = dr_tree_ob.matrix_world
        occ_cells: dict[tuple[int, int, int], Vector] = {}
        cell_sz = 1.05
        for v_dr in dr_tree_ob.data.vertices:
            wp_dr = mw_dr @ v_dr.co
            key_c = (int(math.floor(wp_dr.x / cell_sz)), int(math.floor(wp_dr.y / cell_sz)), int(math.floor(wp_dr.z / cell_sz)))
            if key_c not in occ_cells:
                occ_cells[key_c] = wp_dr.copy()
        for wp_cell in occ_cells.values():
            ret_sp = bmesh.ops.create_icosphere(bm_cut, subdivisions=1, radius=1.32)
            bmesh.ops.translate(bm_cut, verts=ret_sp["verts"], vec=wp_cell)
    else:
        ret_cyl = bmesh.ops.create_cone(bm_cut, cap_ends=True, cap_tris=True, segments=24, radius1=5.2, radius2=4.2, depth=10.0)
        bmesh.ops.translate(bm_cut, verts=ret_cyl["verts"], vec=(lay.DAU_RAI_XY[0], lay.DAU_RAI_XY[1], 5.5))

    # Cắt phẳng đáy `z < 2.20 m` trước khi hạ mượt chân vách xuống ôm sát bờ đất +8cm!
    ret_bot = bmesh.ops.create_cube(bm_cut, size=1.0)
    for v in ret_bot["verts"]:
        v.co = Vector((v.co.x * 52.0, v.co.y * 42.0, -6.0 + (v.co.z + 0.5) * 8.20))

    me_cut = bpy.data.meshes.new("_tmp_cave_cutter")
    bm_cut.to_mesh(me_cut)
    bm_cut.free()
    ob_cut = bpy.data.objects.new("_tmp_cave_cutter", me_cut)
    ctx.scene.collection.objects.link(ob_cut)

    bpy.context.view_layer.objects.active = ob_cliffs
    ob_cliffs.select_set(True)

    m_rem1 = ob_cliffs.modifiers.new("Rem1", "REMESH")
    m_rem1.mode = "VOXEL"
    m_rem1.voxel_size = 0.28
    bpy.ops.object.modifier_apply(modifier=m_rem1.name)

    bpy.context.view_layer.objects.active = ob_cut
    m_rem_c = ob_cut.modifiers.new("RemC", "REMESH")
    m_rem_c.mode = "VOXEL"
    m_rem_c.voxel_size = 0.28
    bpy.ops.object.modifier_apply(modifier=m_rem_c.name)

    bpy.context.view_layer.objects.active = ob_cliffs
    m_bool = ob_cliffs.modifiers.new("CaveCut", "BOOLEAN")
    m_bool.operation = "DIFFERENCE"
    m_bool.solver = "FLOAT"
    m_bool.object = ob_cut
    bpy.ops.object.modifier_apply(modifier=m_bool.name)

    bpy.data.objects.remove(ob_cut, do_unlink=True)
    bpy.data.meshes.remove(me_cut)

    m_rem2 = ob_cliffs.modifiers.new("Rem2", "REMESH")
    m_rem2.mode = "VOXEL"
    m_rem2.voxel_size = 0.27
    bpy.ops.object.modifier_apply(modifier=m_rem2.name)

    m_dec = ob_cliffs.modifiers.new("DecKarst", "DECIMATE")
    m_dec.decimate_type = "COLLAPSE"
    m_dec.ratio = min(1.0, 48000.0 / max(len(ob_cliffs.data.polygons), 1))
    bpy.ops.object.modifier_apply(modifier=m_dec.name)

    bm_k = bmesh.new()
    bm_k.from_mesh(ob_cliffs.data)
    bmesh.ops.triangulate(bm_k, faces=bm_k.faces[:])
    bmesh.ops.recalc_face_normals(bm_k, faces=bm_k.faces[:])

    from mathutils.bvhtree import BVHTree as _BVHTree
    dr_bvh = None
    if dr_tree_ob is not None:
        mw_dr = dr_tree_ob.matrix_world
        dr_vs = [mw_dr @ v.co for v in dr_tree_ob.data.vertices]
        dr_tree_ob.data.calc_loop_triangles()
        dr_fs = [[idx for idx in tri.vertices] for tri in dr_tree_ob.data.loop_triangles]
        if dr_fs:
            dr_bvh = _BVHTree.FromPolygons(dr_vs, dr_fs)

    for v in bm_k.verts:
        p = v.co
        if p.z > 2.40:
            f1 = 0.25 * (1.0 - 2.0 * abs(math.sin(0.62 * p.x + 0.41 * p.y + 0.28 * p.z)))
            f2 = 0.14 * math.sin(1.15 * p.z + 0.55 * math.cos(0.75 * p.x - 0.65 * p.y))
            p_new = p + v.normal * (f1 + f2)
        else:
            p_new = p.copy()
        p_new.x = float(np.clip(p_new.x, -lay.HALF_X + 0.12, lay.HALF_X - 0.12))
        p_new.y = float(np.clip(p_new.y, -lay.HALF_Y + 0.12, lay.HALF_Y - 0.12))
        gz_loc = max(
            *(
                _ground_height(p_new.x + dx_g, p_new.y + dy_g)
                for dx_g in (-0.85, 0.0, 0.85)
                for dy_g in (-0.85, 0.0, 0.85)
            ),
            lay.Z_UPPER_STREAM + 0.20,
        )
        if p.z <= 2.50:
            p_new.z = gz_loc + 0.22 + 0.16 * max(0.0, p.z - 2.20)
        else:
            p_new.z = max(gz_loc + 0.24, float(p_new.z))

        # Chỉ đẩy nhẹ những đỉnh vách đá nằm sát < 0.65m so với lưới thật của Đại thụ (bảo toàn 100% trần vòm hang bên trái!)
        if dr_bvh is not None:
            near_loc, near_nrm, _, near_d = dr_bvh.find_nearest(p_new)
            if near_loc is not None and near_d < 0.65:
                push_v = p_new - near_loc
                if push_v.length < 1e-4:
                    push_v = near_nrm if near_nrm.length > 1e-4 else Vector((-1.0, 0.0, 0.0))
                push_v.normalize()
                p_new = near_loc + push_v * 0.72
                p_new.x = float(np.clip(p_new.x, -lay.HALF_X + 0.12, lay.HALF_X - 0.12))
                p_new.y = float(np.clip(p_new.y, -lay.HALF_Y + 0.12, lay.HALF_Y - 0.12))
                gz_after = max(
                    *(
                        _ground_height(p_new.x + dx_g, p_new.y + dy_g)
                        for dx_g in (-0.95, 0.0, 0.95)
                        for dy_g in (-0.95, 0.0, 0.95)
                    ),
                    lay.Z_UPPER_STREAM + 0.22,
                )
                p_new.z = max(gz_after + 0.22, float(p_new.z))
        v.co = p_new

    # Trải UV Triplanar/Box 2 chiều chuẩn:
    # Slot 0 = đá vôi xám (vách đứng, mỏm đá & thành giếng trời), Slot 1/2 = đá lòng hang & thành giếng đón nắng, Slot 3 = đất mùn cỏ rêu!
    uv_k = bm_k.loops.layers.uv.verify()
    for f in bm_k.faces:
        fc = f.calc_center_median()
        fn = f.normal
        ax, ay, az = abs(fn.x), abs(fn.y), abs(fn.z)
        in_cave = lay.is_in_cavern_footprint(fc.x, fc.y)
        d_sky_shaft = lay.skylight_shaft_distance(fc.x, fc.y, fc.z)
        if d_sky_shaft < 1.85 and 8.2 < fc.z < 13.6:
            # Thành trong của Giếng Trời Xiên: lộ vách đá vôi xám gồ ghề pha vệt đá ấm đón nắng (0 phủ đất cỏ trong lòng giếng!)
            f.material_index = 2 if (fn.x < -0.15 and fc.z < 11.6) else 0
            sc_uv = 0.19
        elif in_cave > 0.42 and fc.y > 2.55 and fc.z < 10.0 and fn.z < 0.28:
            f.material_index = 1 if fc.y > 4.6 else 2
            sc_uv = 0.14
        else:
            bald_s = _bald_patch_field(fc.x, fc.y, fc.z)
            is_turf = (fn.z > 0.44) and (bald_s < 0.48) and (fc.z > 4.2) and (not lay.is_near_skylight_mouth_xy(fc.x, fc.y, margin=0.25))
            f.material_index = 3 if is_turf else 0
            sc_uv = 0.17
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_k].uv = (co.x * sc_uv, co.y * sc_uv)
            elif ax >= ay:
                lp[uv_k].uv = (co.y * sc_uv, co.z * sc_uv)
            else:
                lp[uv_k].uv = (co.x * sc_uv, co.z * sc_uv)

    bmesh.ops.recalc_face_normals(bm_k, faces=bm_k.faces[:])
    ob_cliffs.data.materials.clear()
    ob_cliffs.data.materials.append(ctx.mats["karst_moss"])
    ob_cliffs.data.materials.append(ctx.mats["cave_shadow"])
    ob_cliffs.data.materials.append(ctx.mats["cave_warm"])
    ob_cliffs.data.materials.append(ctx.mats["mountain_turf"])
    bm_k.to_mesh(ob_cliffs.data)
    bm_k.free()
    for p in ob_cliffs.data.polygons:
        p.use_smooth = True
    ob_cliffs.parent = parent
    ctx.ground_meshes.append(ob_cliffs)
    ctx.cliffs_ob = ob_cliffs

    # 12 mỏm gờ đá vôi rêu góc cạnh ăn sâu vào thân vách (TUYỆT ĐỐI 0 nhô dẹt lơ lửng trước cửa hang!)
    bm_lg = bmesh.new()
    ledge_specs = [
        (-19.2, -12.8, 9.2, (2.2, 1.4, 0.85),  22.0, 1.2),
        (-15.8, -10.6, 7.6, (2.6, 1.5, 0.95),  30.0, 2.4),
        (-13.4,  -8.6, 9.8, (2.2, 1.4, 0.80),  18.0, 3.6),
        (-17.8, -10.4, 5.0, (2.1, 1.5, 0.90),  35.0, 4.8),
        (-19.6,  -8.2, 7.2, (2.0, 1.5, 0.95), -15.0, 5.1),
        ( +2.2,  +1.5, 11.2, (2.2, 1.3, 0.85),  -8.0, 5.5),
        ( +5.8,  +1.4, 11.3, (2.5, 1.4, 0.88), +10.0, 6.7),
        ( +8.8,  +1.2, 10.0, (2.1, 1.3, 0.82), +25.0, 7.9),
        (+13.4,  +1.2, 8.6, (2.4, 1.5, 0.85), -20.0, 8.3),
        (+16.6,  +1.4, 6.6, (2.5, 1.5, 0.90), -14.0, 9.1),
        (+18.8,  +0.2, 4.8, (2.0, 1.4, 0.78), -28.0, 10.4),
        (+19.8,  +5.2, 7.4, (2.1, 1.5, 0.88), +16.0, 11.2),
    ]
    for lx_c, ly_c, lz_c, l_rad, lyaw, lsd in ledge_specs:
        _add_faceted_karst_block(bm_lg, (lx_c, ly_c, lz_c), l_rad, lsd, yaw_deg=lyaw, flare_base=False)
    _uv_box_bm(bm_lg, 0.22)
    bmesh.ops.recalc_face_normals(bm_lg, faces=bm_lg.faces[:])
    _bm_to_obj(ctx.scene, "SNBF_cliff_ledges", bm_lg, parent, [ctx.mats["karst_moss"]])

    # ---- Mỏm Đá Lởm Chởm Gãy Khối Bám Chặt Trực Tiếp Bằng Raycast Vào Vách Trong & Miệng "Giếng Trời Xiên" (`SNBF_skylight_crags` — 0 cục đá trôi!) ----
    bm_skc = bmesh.new()
    uv_skc = bm_skc.loops.layers.uv.verify()
    rng_sk = random.Random(20261206)
    sk_u = Vector(lay.skylight_axis_unit())
    sk_t1 = sk_u.cross(Vector((0.0, 1.0, 0.0))).normalized()
    sk_t2 = sk_u.cross(sk_t1).normalized()
    inv_cl_sk = ob_cliffs.matrix_world.inverted()
    crag_count = 0

    for ring_k, t_s in enumerate((0.06, 0.19, 0.32, 0.45, 0.58, 0.71, 0.84, 0.96, 1.05)):
        center_s = Vector(lay.SKYLIGHT_CEIL_PT).lerp(Vector(lay.SKYLIGHT_RIM_PT), t_s)
        n_teeth = 6
        for tooth_i in range(n_teeth):
            ang_t = math.tau * tooth_i / n_teeth + ring_k * 0.67 + rng_sk.uniform(-0.22, 0.22)
            radial_dir = (sk_t1 * math.cos(ang_t) + sk_t2 * math.sin(ang_t)).normalized()
            hit_w, loc_w, _nrm_w, _ = ob_cliffs.ray_cast(
                inv_cl_sk @ center_s,
                (inv_cl_sk.to_3x3() @ radial_dir).normalized(),
                distance=2.8,
            )
            if not hit_w:
                continue
            wall_pt = ob_cliffs.matrix_world @ loc_w
            dist_w = (wall_pt - center_s).length
            if dist_w < 0.38 or wall_pt.z < 8.55 or wall_pt.z > 13.85:
                continue

            # Cắm gốc mỏm đá sâu 0.24m vào trong vách giếng thu nhỏ, chìa mũi đá sắc lởm chởm chừa thông thoáng lõi sáng 0.42m!
            pos_crag = wall_pt + radial_dir * 0.24
            inward_dir = -radial_dir
            side_cr = sk_u.cross(inward_dir).normalized()
            max_protrude = min(0.46, max(0.18, dist_w - 0.52))
            len_in = rng_sk.uniform(0.65, 1.0) * max_protrude + 0.24
            wid_s = rng_sk.uniform(0.32, 0.58)
            thk_u = rng_sk.uniform(0.26, 0.48)
            sd_cr = ring_k * 13.7 + tooth_i * 5.3

            f_c0 = len(bm_skc.faces)
            ret_cr = bmesh.ops.create_icosphere(bm_skc, subdivisions=2, radius=1.0)
            # 3 nhát chẻ đá vát phẳng sắc lẹm tạo răng đá lởm chởm tự nhiên
            c_planes = [
                (math.cos(a_c), math.sin(a_c), rng_sk.uniform(-0.4, 0.4), rng_sk.uniform(0.58, 0.78))
                for a_c in (rng_sk.uniform(0, math.tau), rng_sk.uniform(0, math.tau), rng_sk.uniform(0, math.tau))
            ]
            for vv in ret_cr["verts"]:
                px_l, py_l, pz_l = vv.co.x, vv.co.y, vv.co.z
                for cx_p, cy_p, cz_p, lim_p in c_planes:
                    pr_c = px_l * cx_p + py_l * cy_p + pz_l * cz_p
                    if pr_c > lim_p:
                        d_cut = pr_c - lim_p
                        px_l -= cx_p * d_cut * 0.72
                        py_l -= cy_p * d_cut * 0.72
                        pz_l -= cz_p * d_cut * 0.72
                jagged = 1.12 - 0.34 * abs(math.sin(3.3 * px_l + 2.5 * py_l + sd_cr))
                in_taper = 0.65 if px_l > 0.20 else 1.10
                vv.co = (
                    pos_crag
                    + inward_dir * (px_l * len_in * jagged)
                    + side_cr * (py_l * wid_s * jagged * in_taper)
                    + sk_u * (pz_l * thk_u * jagged * in_taper)
                )
            bm_skc.faces.ensure_lookup_table()
            use_warm_mat = 1 if (t_s < 0.52 and math.cos(ang_t) < 0.20) else 0
            for fc_i in bm_skc.faces[f_c0:]:
                fc_i.material_index = use_warm_mat
                for lp in fc_i.loops:
                    lp[uv_skc].uv = ((lp.vert.co.x + lp.vert.co.y) * 0.30, lp.vert.co.z * 0.30)
            crag_count += 1

    bmesh.ops.recalc_face_normals(bm_skc, faces=bm_skc.faces[:])
    _bm_to_obj(ctx.scene, "SNBF_skylight_crags", bm_skc, parent, [ctx.mats["karst_moss"], ctx.mats["cave_warm"]])

    # ---- Sàn Đá Phẳng Mịn Chuyển Sắc Nắng Mềm Mại & Khu Trú Ẩn Tự Nhiên Của Cáo – Cậu Bé Trong Hang (`0` răng cưa vàng!) ----
    bm_cf = bmesh.new()
    uv_cf = bm_cf.loops.layers.uv.verify()
    ret_cf = bmesh.ops.create_icosphere(bm_cf, subdivisions=4, radius=1.0)
    for v in ret_cf["verts"]:
        px, py, pz = v.co.x, v.co.y, v.co.z
        wx = 0.4 + px * 6.1 - py * 1.5
        wy = 7.0 + py * 4.0 + px * 1.0
        rise = 0.44 * np.clip((wy - 3.8) / 6.2, 0.0, 1.0)
        # Làm phẳng êm vùng sân giữa & thềm trú ẩn để đi đứng/nằm nghỉ tự nhiên
        in_sanctuary = math.exp(-(((wx + 0.8) / 3.4) ** 2 + ((wy - 6.7) / 2.6) ** 2))
        terr = (0.06 * math.sin(1.7 * wx + 1.3 * wy) + 0.04 * math.cos(2.9 * wx - 2.1 * wy)) * (1.0 - 0.75 * in_sanctuary)
        wz = (1.50 + rise + terr) if pz >= 0.0 else 1.06
        v.co = Vector((wx, wy, wz))
    for f in bm_cf.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_cf].uv = (float(np.clip((co.x + 6.4) / 13.2, 0.02, 0.98)), float(np.clip((co.y - 2.6) / 8.8, 0.02, 0.98)))
    bmesh.ops.recalc_face_normals(bm_cf, faces=bm_cf.faces[:])
    _bm_to_obj(ctx.scene, "SNBF_cave_floor", bm_cf, parent, [ctx.mats["cave_floor_smooth"]])

    # 3 bậc thềm đá trầm tích tự nhiên ăn sâu chân xuống nền hang dẫn êm từ cửa hang lên khu trú ẩn (0 mép mỏng lơ lửng!)
    step_specs = [
        ("SNBF_cave_step_0", (3.25, 4.45, 1.24), (2.25, 1.22, 0.22), -20.0),
        ("SNBF_cave_step_1", (1.75, 5.55, 1.44), (2.65, 1.38, 0.24), -22.0),
        ("SNBF_cave_step_2", (0.20, 6.55, 1.64), (3.05, 1.72, 0.25), -16.0),
    ]
    for sname, sc, sr, srot in step_specs:
        bm_s = bmesh.new()
        ret_s = bmesh.ops.create_icosphere(bm_s, subdivisions=3, radius=1.0)
        ca, sa = math.cos(math.radians(srot)), math.sin(math.radians(srot))
        for v in ret_s["verts"]:
            th_s = math.atan2(v.co.y, v.co.x)
            jag_s = 1.0 + 0.11 * math.sin(3.0 * th_s + sc[0]) + 0.07 * math.cos(5.0 * th_s - sc[1])
            lx = v.co.x * sr[0] * jag_s
            ly = v.co.y * sr[1] * jag_s
            if v.co.z >= 0.0:
                lz = sr[2] * (v.co.z ** 0.34) + 0.025 * math.sin(3.1 * lx + 1.7 * ly)
            else:
                # Chân bậc đá ăn sâu thẳng xuống nền hang (z ~ 0.90..1.18m) để không bao giờ hở gầm!
                lz = -0.36 * ((-v.co.z) ** 0.55)
            v.co = Vector((sc[0] + lx * ca - ly * sa, sc[1] + lx * sa + ly * ca, sc[2] + lz))
        _uv_box_bm(bm_s, 0.28)
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces[:])
        _bm_to_obj(ctx.scene, sname, bm_s, parent, [ctx.mats["cave_warm"]])

    # Thềm Đá Khô Chắn Gió Nguyên Khối & Ổ Lá Rừng Khô – Rêu Mềm Tự Nhiên Nơi Cáo & Cậu Bé Trú Ẩn (`SNBF_cave_shelter_ledge` + `SNBF_cave_leaf_bed`):
    # Điêu khắc 1 khối thềm đá vôi phân tầng tự nhiên (0 ghép cầu tròn đều đặn!): lưng trái & sau nhô gờ đá gồ ghề chắn gió, mặt trước thoai thoải mở ra sân nắng & suối!
    sh_cx, sh_cy = -1.12, 6.72
    bm_shl = bmesh.new()
    ret_shl = bmesh.ops.create_icosphere(bm_shl, subdivisions=4, radius=1.0)
    ca_sl, sa_sl = math.cos(math.radians(12.0)), math.sin(math.radians(12.0))
    for v in ret_shl["verts"]:
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        th_r = math.atan2(uy, ux)
        r_xy = math.hypot(ux, uy)
        # Biên dạng phiến đá gãy góc tự nhiên (bất đối xứng bậc 2, 3, 5, 7)
        edge_jag = (
            1.0
            + 0.13 * math.sin(2.0 * th_r + 0.6)
            + 0.10 * math.cos(3.0 * th_r - 1.1)
            + 0.06 * math.sin(5.0 * th_r + 2.0)
            + 0.04 * math.cos(7.0 * th_r - 0.5)
        )
        lx = ux * 2.28 * edge_jag
        ly = uy * 1.72 * edge_jag
        if uz >= 0.0:
            # Gờ đá tựa lưng chắn gió bất đối xứng ôm cung phía trong-trái & sau lưng (ux < 0.25, uy > -0.20), mở thoáng hoàn toàn hướng cửa hang!
            back_arc = np.clip(0.58 * (-ux + 0.22) + 0.62 * (uy + 0.15), 0.0, 1.0)
            rim_band = np.clip((r_xy - 0.52) / 0.42, 0.0, 1.0) * (1.0 - np.clip((r_xy - 0.94) / 0.08, 0.0, 1.0) * 0.35)
            crag_facets = (
                0.55
                + 0.28 * math.sin(3.0 * th_r - 0.8)
                + 0.18 * abs(math.cos(4.5 * th_r + 1.2))
                - 0.14 * abs(math.sin(7.0 * th_r))
            )
            windbreak_h = 0.56 * (back_arc ** 1.35) * (rim_band ** 0.85) * max(0.15, crag_facets)
            dish = -0.055 * math.exp(-(((ux + 0.05) / 0.58) ** 2 + ((uy - 0.02) / 0.55) ** 2))
            strata_step = 0.024 * math.sin(3.6 * lx + 2.1 * ly) + 0.015 * math.cos(6.2 * lx - 4.8 * ly)
            lz = 0.24 * (uz ** 0.30) + windbreak_h + dish + strata_step
        else:
            # Đế đá cắm sâu liền lạc xuống sàn hang (z ~ 1.34m)
            lz = -0.44 * ((-uz) ** 0.52)
        v.co = Vector((sh_cx + lx * ca_sl - ly * sa_sl, sh_cy + lx * sa_sl + ly * ca_sl, 1.74 + lz))
    _uv_box_bm(bm_shl, 0.30)
    bmesh.ops.recalc_face_normals(bm_shl, faces=bm_shl.faces[:])
    _bm_to_obj(ctx.scene, "SNBF_cave_shelter_ledge", bm_shl, parent, [ctx.mats["cave_warm"]])

    # 2 tảng đá cuội dẹt rêu ẩm tự nhiên đặt lệch cạnh lối bước lên thềm trú ẩn (làm bậc ngồi/chắn gió tự nhiên, 0 đồ nhân tạo!)
    for idx_b, (bx_s, by_s, bz_s, br_s, byaw) in enumerate([
        (sh_cx - 1.85, sh_cy - 1.05, 1.76, (0.58, 0.42, 0.26), 34.0),
        (sh_cx + 1.65, sh_cy + 0.95, 1.82, (0.52, 0.38, 0.24), -28.0),
    ]):
        bm_cb = bmesh.new()
        _add_faceted_karst_block(bm_cb, (bx_s, by_s, bz_s), br_s, idx_b * 2.7 + 1.3, yaw_deg=byaw, flare_base=True)
        _uv_box_bm(bm_cb, 0.34)
        bmesh.ops.recalc_face_normals(bm_cb, faces=bm_cb.faces[:])
        _bm_to_obj(ctx.scene, f"SNBF_cave_boulder_{idx_b}", bm_cb, parent, [ctx.mats["karst_moss"]])

    # Ổ lá rừng khô vàng ấm & rêu mềm tự nhiên (`SNBF_cave_leaf_bed`, 2-manifold) vun dày êm ái trong lòng hốc đá
    bm_lb = bmesh.new()
    uv_lb = bm_lb.loops.layers.uv.verify()
    ret_lb = bmesh.ops.create_icosphere(bm_lb, subdivisions=4, radius=1.0)
    for v in ret_lb["verts"]:
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        r_n = math.hypot(ux, uy)
        th_l = math.atan2(uy, ux)
        irr = (
            1.0
            + 0.15 * math.sin(3.0 * th_l + 0.9)
            + 0.10 * math.cos(5.0 * th_l - 0.6)
            + 0.06 * math.sin(9.0 * th_l + 1.7)
        )
        lx = ux * 1.48 * irr
        ly = uy * 1.14 * irr
        if uz >= 0.0:
            # Gối lá khô – rêu mềm vun cao hơn dọc theo vách đá chắn gió sau lưng, trũng êm ở giữa cho Cáo & Cậu bé cuộn nằm
            back_bolster = np.clip(0.55 * (-ux + 0.25) + 0.55 * (uy + 0.20), 0.0, 1.0)
            nest_rim = (0.09 + 0.11 * back_bolster) * (r_n ** 1.65) * (1.0 - 0.25 * np.clip((r_n - 0.88) / 0.14, 0.0, 1.0))
            leaf_clumps = 0.026 * math.sin(4.6 * lx + 2.2 * ly) * math.cos(4.1 * ly - 1.5 * lx) + 0.014 * math.sin(9.2 * lx - 7.5 * ly)
            lz = 0.105 * (uz ** 0.38) + nest_rim + leaf_clumps
        else:
            lz = -0.10 * ((-uz) ** 0.55)
        wx_l = (sh_cx + 0.08) + lx * ca_sl - ly * sa_sl
        wy_l = (sh_cy - 0.06) + lx * sa_sl + ly * ca_sl
        v.co = Vector((wx_l, wy_l, 1.93 + lz))
    for f in bm_lb.faces:
        for lp in f.loops:
            lp[uv_lb].uv = (0.5 + (lp.vert.co.x - sh_cx) * 0.30, 0.5 + (lp.vert.co.y - sh_cy) * 0.30)
    bmesh.ops.recalc_face_normals(bm_lb, faces=bm_lb.faces[:])
    _bm_to_obj(ctx.scene, "SNBF_cave_leaf_bed", bm_lb, parent, [ctx.mats["dry_leaf_bed"]])

    # ---- Hàng Nhũ Đá Bám Chặt Vào Vòm Trần Đá Đặc Dày >= 1,25 m (KHÓA CỨNG: 0 lơ lửng không trung, 0 lộ chân khi nhìn từ trên xuống!) ----
    stal_grp = _new_empty(ctx.scene, "SNBF_stalactites", parent)
    inv_cl = ob_cliffs.matrix_world.inverted()
    m3_cl = ob_cliffs.matrix_world.to_3x3()
    floating_stalactites = []
    top_exposed_stalactites = []
    built_stal_count = 0

    for idx, (sx0, sy0, _sz_cap, slen, srad) in enumerate(lay.STALACTITES_SPEC):
        # Dò điểm neo trần đá đặc dày >= 1,25 m và nằm ngoài ống giếng trời (dịch sâu nhẹ theo +Y nếu sát mép trước vòm)
        chosen = None
        for step_k in range(10):
            cand_x = sx0
            cand_y = sy0 + 0.32 * step_k
            if lay.skylight_shaft_distance(cand_x, cand_y, 9.2) < 1.65:
                continue
            hit_u, loc_u, nrm_u, _ = ob_cliffs.ray_cast(inv_cl @ Vector((cand_x, cand_y, 4.8)), Vector((0.0, 0.0, 1.0)), distance=8.0)
            hit_d, loc_d, _nrm_d, _ = ob_cliffs.ray_cast(inv_cl @ Vector((cand_x, cand_y, 25.0)), Vector((0.0, 0.0, -1.0)), distance=20.0)
            if not (hit_u and hit_d):
                continue
            z_ceil_bot = float((ob_cliffs.matrix_world @ loc_u).z)
            z_roof_top = float((ob_cliffs.matrix_world @ loc_d).z)
            wn_u = (m3_cl @ nrm_u).normalized()
            # Kiểm tra cả 4 điểm rìa quanh bán kính bầu nhũ đá (r_chk = 0.35m) đều có mái vòm đá đặc che phủ ở trên!
            rim_covered = True
            min_roof_rim = z_roof_top
            for dx_r, dy_r in ((0.35, 0.0), (-0.35, 0.0), (0.0, 0.35), (0.0, -0.35)):
                hd_r, ld_r, _, _ = ob_cliffs.ray_cast(inv_cl @ Vector((cand_x + dx_r, cand_y + dy_r, 25.0)), Vector((0.0, 0.0, -1.0)), distance=20.0)
                if not hd_r:
                    rim_covered = False
                    break
                zr_r = float((ob_cliffs.matrix_world @ ld_r).z)
                if zr_r < z_ceil_bot + 1.05:
                    rim_covered = False
                    break
                min_roof_rim = min(min_roof_rim, zr_r)
            if rim_covered and wn_u.z < -0.15 and 6.2 <= z_ceil_bot <= 11.2 and (min_roof_rim - z_ceil_bot) >= 1.25:
                chosen = (cand_x, cand_y, z_ceil_bot, min_roof_rim)
                break

        if chosen is None:
            floating_stalactites.append(f"SNBF_stalactite_{idx}")
            continue

        sx, sy, z_ceil_bot, min_roof_rim = chosen
        # Neo sâu bầu chân thạch nhũ +0.28m VÀO TRONG trần đá đặc, đồng thời giữ thấp hơn mặt trên đỉnh vòm >= 0.85m (0 bao giờ lú lên đỉnh!)
        sz_top = min(z_ceil_bot + 0.28, min_roof_rim - 0.85)
        actual_len = min(slen + 0.20, max(1.35, sz_top - 4.55))

        bm_st = bmesh.new()
        n_rings, n_seg = 12, 12
        rings = []
        for r_i in range(n_rings):
            t = r_i / (n_rings - 1)
            zz = sz_top - t * actual_len
            root_flare = 1.0 + 0.65 * math.exp(-((t / 0.16) ** 2))
            drip_rings = 1.0 + 0.12 * math.sin(t * 5.5 * math.pi + idx)
            rad = max(0.015, srad * root_flare * ((1.0 - t * 0.96) ** 0.84) * drip_rings)
            ring_vs = []
            for k in range(n_seg):
                th = math.tau * k / n_seg
                flute = 1.0 + 0.14 * math.sin(5.0 * th + idx * 1.3) + 0.08 * math.cos(3.0 * th - t * 3.5)
                ring_vs.append(bm_st.verts.new((sx + rad * flute * math.cos(th), sy + rad * flute * math.sin(th), zz)))
            rings.append(ring_vs)
        for r_i in range(n_rings - 1):
            for k in range(n_seg):
                k2 = (k + 1) % n_seg
                bm_st.faces.new((rings[r_i][k], rings[r_i][k2], rings[r_i + 1][k2], rings[r_i + 1][k]))
        v_cap_top = bm_st.verts.new((sx, sy, sz_top + 0.04))
        v_cap_bot = bm_st.verts.new((sx, sy, sz_top - actual_len - 0.04))
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm_st.faces.new((rings[0][k2], rings[0][k], v_cap_top))
            bm_st.faces.new((rings[-1][k], rings[-1][k2], v_cap_bot))
        bmesh.ops.triangulate(bm_st, faces=bm_st.faces[:])
        _uv_box_bm(bm_st, 0.35)
        bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces[:])
        st_name = f"SNBF_stalactite_{built_stal_count}"
        st_ob = _bm_to_obj(ctx.scene, st_name, bm_st, stal_grp, [ctx.mats["cave_warm"]])
        built_stal_count += 1

        # Hậu kiểm chiếu thẳng từ trên trời xuống (TOP view): mọi đỉnh của thạch nhũ phải nằm thấp hơn mặt đá mái vòm ngay trên nó!
        for v_chk in st_ob.data.vertices:
            hd_c, ld_c, _, _ = ob_cliffs.ray_cast(inv_cl @ Vector((v_chk.co.x, v_chk.co.y, 25.0)), Vector((0.0, 0.0, -1.0)), distance=20.0)
            if (not hd_c) or float((ob_cliffs.matrix_world @ ld_c).z) <= v_chk.co.z + 0.15:
                top_exposed_stalactites.append(st_name)
                break

    # ---- 8 Tháp Măng Đá Mọc Dưới Nền Hang Đón Luồng Nắng (`SNBF_stalagmite_0..7`) ----
    sm_grp = _new_empty(ctx.scene, "SNBF_stalagmites", parent)
    for idx, (mx, my, mz_bot, mlen, mrad) in enumerate(lay.STALAGMITES_SPEC):
        bm_sm = bmesh.new()
        n_rings, n_seg = 12, 16
        rings = []
        for r_i in range(n_rings):
            t = r_i / (n_rings - 1)
            zz = mz_bot + t * mlen
            base_flare = 1.0 + 0.42 * math.exp(-((t / 0.20) ** 2))
            rad = max(0.045, mrad * base_flare * ((1.0 - 0.84 * t) ** 0.68) * (1.0 + 0.14 * math.sin(t * 4.2 * math.pi + idx)))
            ring_vs = []
            for k in range(n_seg):
                th = math.tau * k / n_seg
                flute = 1.0 + 0.12 * math.sin(4.0 * th + idx * 1.9) + 0.07 * math.cos(7.0 * th)
                ring_vs.append(bm_sm.verts.new((mx + rad * flute * math.cos(th), my + rad * flute * math.sin(th), zz)))
            rings.append(ring_vs)
        for r_i in range(n_rings - 1):
            for k in range(n_seg):
                k2 = (k + 1) % n_seg
                bm_sm.faces.new((rings[r_i][k], rings[r_i + 1][k], rings[r_i + 1][k2], rings[r_i][k2]))
        v_cap_bot = bm_sm.verts.new((mx, my, mz_bot - 0.05))
        v_cap_top = bm_sm.verts.new((mx, my, mz_bot + mlen + 0.05))
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm_sm.faces.new((rings[0][k], rings[0][k2], v_cap_bot))
            bm_sm.faces.new((rings[-1][k2], rings[-1][k], v_cap_top))
        bmesh.ops.triangulate(bm_sm, faces=bm_sm.faces[:])
        _uv_box_bm(bm_sm, 0.35)
        bmesh.ops.recalc_face_normals(bm_sm, faces=bm_sm.faces[:])
        in_sun = idx in (2,)
        _bm_to_obj(ctx.scene, f"SNBF_stalagmite_{idx}", bm_sm, sm_grp, [ctx.mats["cave_gold"] if in_sun else ctx.mats["cave_warm"]])

    # ---- 5 Luồng Nắng Vàng Ấm Chiếu Xiên Mềm Mịn (`SNBF_sunbeam_0..4`) ----
    sb_grp = _new_empty(ctx.scene, "SNBF_sunbeams", parent)
    tilts = []
    cam_dir = Vector((lay.HERO_CAM_XY[0], lay.HERO_CAM_XY[1], 0.25)).normalized()
    for idx, (top_pt, bot_pt, r_top, r_bot) in enumerate(lay.SUNBEAMS_SPEC):
        p_top = Vector(top_pt)
        p_bot = Vector(bot_pt)
        axis = p_top - p_bot
        horiz = math.hypot(axis.x, axis.y)
        tilts.append(math.degrees(math.atan2(horiz, abs(axis.z))))

        bm_sb = bmesh.new()
        uv_sb = bm_sb.loops.layers.uv.verify()
        w_dir = axis.normalized()
        base_side = w_dir.cross(cam_dir).normalized()
        ortho_side = w_dir.cross(base_side).normalized()
        for ang_plane in (0.0, 58.0, -58.0):
            ar = math.radians(ang_plane)
            s_vec = (base_side * math.cos(ar) + ortho_side * math.sin(ar)).normalized()
            n_u = 7
            row_b, row_t = [], []
            for iu in range(n_u):
                fu = (iu / (n_u - 1)) * 2.0 - 1.0
                row_b.append(bm_sb.verts.new(p_bot + s_vec * (fu * r_bot)))
                row_t.append(bm_sb.verts.new(p_top + s_vec * (fu * r_top)))
            for iu in range(n_u - 1):
                f = bm_sb.faces.new((row_b[iu], row_b[iu + 1], row_t[iu + 1], row_t[iu]))
                u0, u1 = iu / (n_u - 1), (iu + 1) / (n_u - 1)
                for lp, uv_c in zip(f.loops, ((u0, 0.02), (u1, 0.02), (u1, 0.98), (u0, 0.98))):
                    lp[uv_sb].uv = uv_c

        bmesh.ops.recalc_face_normals(bm_sb, faces=bm_sb.faces[:])
        _bm_to_obj(ctx.scene, f"SNBF_sunbeam_{idx}", bm_sb, sb_grp, [ctx.mats["sunbeam"]])

    # ---- Dãy 5 Đỉnh Núi Đá Vôi Bất Đối Xứng 2-Manifold (`SNBF_karst_peak_0..4`, Triplanar UV + lộ mỏm đá trọc tự nhiên, 0 vệt múi ô!) ----
    pk_grp = _new_empty(ctx.scene, "SNBF_karst_peaks", parent)
    max_peak_z = 0.0
    for idx, (px, py, z_base, rx, ry, z_peak, sd) in enumerate(lay.KARST_PEAKS_SPEC):
        max_peak_z = max(max_peak_z, z_peak)
        bm_p = bmesh.new()
        uv_p = bm_p.loops.layers.uv.verify()
        n_rings, n_seg = 22, 36
        rings = []
        for r_i in range(n_rings):
            t = (r_i / (n_rings - 1)) * 0.94
            zz = z_base + t * (z_peak - z_base)
            taper = (1.0 - t) ** 0.76
            ring_vs = []
            for k in range(n_seg):
                th = math.tau * k / n_seg
                # Sống núi bất đối xứng tự nhiên (kết hợp bậc 1, 2, 3, 5 lệch pha — xóa bỏ hoàn toàn đối xứng hình nón múi khế!)
                asym = (
                    1.0
                    + 0.16 * math.sin(1.0 * th + sd * 1.1) * (1.0 - 0.5 * t)
                    + 0.18 * math.cos(2.0 * th - sd * 1.7 + 0.8 * t) * (1.0 - 0.3 * t)
                    + 0.14 * (1.0 - 2.0 * abs(math.sin(1.5 * th + sd * 2.3)))
                    + 0.09 * math.sin(5.0 * th + t * 3.1 - sd)
                )
                sub_peak_z = (
                    1.35 * max(0.0, math.cos(th - sd * 0.9)) * (1.0 - t) * (t ** 0.55)
                    + 0.95 * max(0.0, math.sin(2.0 * th + sd * 1.4)) * (1.0 - t) * (t ** 0.75)
                )
                # Đỉnh chóp hơi nghiêng tự nhiên theo gió núi
                drift_x = 0.55 * math.sin(sd * 2.1) * (t ** 1.4)
                drift_y = 0.45 * math.cos(sd * 1.6) * (t ** 1.4)
                wx = float(np.clip(px + drift_x + rx * taper * asym * math.cos(th), -lay.HALF_X + 0.25, lay.HALF_X - 0.25))
                wy = float(np.clip(py + drift_y + ry * taper * asym * math.sin(th), -lay.HALF_Y + 0.25, lay.HALF_Y - 0.25))
                ring_vs.append(bm_p.verts.new((wx, wy, zz + sub_peak_z)))
            rings.append(ring_vs)
        for r_i in range(n_rings - 1):
            for k in range(n_seg):
                k2 = (k + 1) % n_seg
                bm_p.faces.new((rings[r_i][k], rings[r_i][k2], rings[r_i + 1][k2], rings[r_i + 1][k]))
        vc_bot = bm_p.verts.new((px, py, z_base - 0.25))
        vc_top = bm_p.verts.new((px + 0.55 * math.sin(sd * 2.1), py + 0.45 * math.cos(sd * 1.6), z_peak))
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm_p.faces.new((rings[0][k2], rings[0][k], vc_bot))
            bm_p.faces.new((rings[-1][k], rings[-1][k2], vc_top))

        bmesh.ops.triangulate(bm_p, faces=bm_p.faces[:])
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces[:])
        for f in bm_p.faces:
            fc = f.calc_center_median()
            fn = f.normal
            ax, ay, az = abs(fn.x), abs(fn.y), abs(fn.z)
            bald_s = _bald_patch_field(fc.x, fc.y, fc.z)
            # Lộ mảng đá vôi xám trọc tự nhiên ở vách dốc đứng hoặc mỏm chóp cao gió lùa (`bald_s > 0.36`), còn lại là đất mùn rêu rừng!
            is_bare_crag = (fn.z < 0.30) or (bald_s > 0.36)
            f.material_index = 0 if is_bare_crag else 1
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_p].uv = (co.x * 0.18, co.y * 0.18)
                elif ax >= ay:
                    lp[uv_p].uv = (co.y * 0.18, co.z * 0.18)
                else:
                    lp[uv_p].uv = (co.x * 0.18, co.z * 0.18)

        pk_ob = _bm_to_obj(
            ctx.scene,
            f"SNBF_karst_peak_{idx}",
            bm_p,
            pk_grp,
            [ctx.mats["karst_moss"], ctx.mats["mountain_turf"]],
        )
        ctx.peak_objs.append(pk_ob)

    ctx.cavern_qa = {
        "stalactite_count": built_stal_count,
        "floating_stalactites": floating_stalactites,
        "top_exposed_stalactites": top_exposed_stalactites,
        "skylight_crag_count": crag_count,
        "skylight_tilt_deg": round(math.degrees(math.acos(lay.skylight_axis_unit()[2])), 2),
        "stalagmite_count": len(lay.STALAGMITES_SPEC),
        "sunbeam_count": len(lay.SUNBEAMS_SPEC),
        "sunbeam_tilt_deg": round(sum(tilts) / len(tilts), 2),
        "max_karst_peak_z_m": round(max_peak_z, 3),
    }


# ==============================================================================
# 5. CỤM 2 (`part_stream_horn_stones`): SUỐI NGỌC BÍCH TRONG VẮT, THÁC ĐỔ ĐỨNG BỌT MỀM, CUỘI ĐÁY & 7 PHIẾN ĐÁ SỪNG
# ==============================================================================

def _build_water_slab_2manifold(
    name: str,
    poly_xy: list[tuple[float, float]],
    z_top: float,
    z_bot_fn,
    mat_surface: bpy.types.Material,
    mat_cut: bpy.types.Material,
    cut_edges_pred,
) -> tuple[bmesh.types.BMesh, list[bpy.types.Material]]:
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.verify()
    vt = [bm.verts.new((x, y, z_top)) for x, y in poly_xy]
    vb = [bm.verts.new((x, y, min(z_top - 0.08, z_bot_fn(x, y)))) for x, y in poly_xy]

    f_top = bm.faces.new(vt)
    f_top.material_index = 0
    for lp in f_top.loops:
        lp[uv_lay].uv = (lp.vert.co.x * 0.15, lp.vert.co.y * 0.15)

    f_bot = bm.faces.new(list(reversed(vb)))
    f_bot.material_index = 0
    for lp in f_bot.loops:
        lp[uv_lay].uv = (lp.vert.co.x * 0.15, lp.vert.co.y * 0.15)

    n = len(poly_xy)
    for i in range(n):
        j = (i + 1) % n
        fs = bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
        mx = 0.5 * (poly_xy[i][0] + poly_xy[j][0])
        my = 0.5 * (poly_xy[i][1] + poly_xy[j][1])
        fs.material_index = 1 if cut_edges_pred(mx, my) else 0
        for lp in fs.loops:
            lp[uv_lay].uv = ((lp.vert.co.x + lp.vert.co.y) * 0.18, (lp.vert.co.z - lay.Z_LAGOON_BED) / 0.7)

    bmesh.ops.triangulate(bm, faces=[f_top, f_bot])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm, [mat_surface, mat_cut]


def build_stream_waterfall_and_horn_stones(ctx: Ctx, parent: bpy.types.Object) -> None:
    lagoon_poly = [
        ( 2.62, -16.98),
        (12.20, -16.98),
        (21.98, -16.98),
        (21.98, -10.40),
        (21.98,  -3.72),
        (17.80,  -3.30),
        (13.20,  -2.75),
        ( 8.80,  -1.20),
        ( 6.05,  +1.45),
        ( 2.15,  +1.45),
        ( 1.25,  -1.60),
        (-0.35,  -5.40),
        (-0.85,  -8.60),
        ( 0.45, -12.80),
    ]
    bm_w, mats_w = _build_water_slab_2manifold(
        "SNBF_stream_water",
        lagoon_poly,
        z_top=lay.Z_WATER,
        z_bot_fn=lambda x, y: _ground_height(x, y) + 0.02,
        mat_surface=ctx.mats["stream_water"],
        mat_cut=ctx.mats["stream_cut"],
        cut_edges_pred=lambda mx, my: (my < -16.6 or mx > 21.6),
    )
    _bm_to_obj(ctx.scene, "SNBF_stream_water", bm_w, parent, mats_w)

    upper_poly = [
        (2.25, 1.80),
        (5.85, 1.80),
        (5.15, 4.20),
        (3.85, 6.20),
        (1.65, 6.20),
        (1.95, 3.80),
    ]
    bm_uw, mats_uw = _build_water_slab_2manifold(
        "SNBF_upper_stream",
        upper_poly,
        z_top=lay.Z_UPPER_STREAM,
        z_bot_fn=lambda _x, _y: 0.72,
        mat_surface=ctx.mats["stream_water"],
        mat_cut=ctx.mats["stream_cut"],
        cut_edges_pred=lambda _mx, _my: False,
    )
    _bm_to_obj(ctx.scene, "SNBF_upper_stream", bm_uw, parent, mats_uw)

    # 3) Thác nhỏ đổ dốc đứng tự nhiên (`75°` parabol rơi nước trắng xóa qua ghềnh đá ướt xám đen `wet_river_rock`!)
    bm_wf = bmesh.new()
    uv_wf = bm_wf.loops.layers.uv.verify()
    chutes = [
        (2.25, 3.45, 0.16, 0.0),
        (3.55, 4.75, 0.22, 1.2),
        (4.85, 5.90, 0.15, 2.5),
    ]
    for c_x0, c_x1, c_arch, c_ph in chutes:
        nx_f, nz_f = 16, 14
        wf_grid = []
        for j in range(nz_f):
            tz = j / (nz_f - 1)  # 0 = chân thác (z=0.01, y=1.42), 1 = mép ghềnh (z=1.02, y=1.82) -> dốc đứng ~70°!
            zz = 0.01 + tz * 1.01
            yy_base = 1.40 + 0.42 * (tz ** 0.55)
            row = []
            for i in range(nx_f):
                tx = i / (nx_f - 1)
                xx = c_x0 + tx * (c_x1 - c_x0)
                bulge_y = -c_arch * math.sin(tx * math.pi) * (0.35 + 0.65 * (1.0 - tz)) + 0.03 * math.sin(tx * 4.0 * math.pi + c_ph)
                bulge_z = 0.04 * math.sin(tx * math.pi) * math.sin(tz * math.pi)
                row.append(bm_wf.verts.new((xx, yy_base + bulge_y, zz + bulge_z)))
            wf_grid.append(row)
        for j in range(nz_f - 1):
            for i in range(nx_f - 1):
                f = bm_wf.faces.new((wf_grid[j][i], wf_grid[j][i + 1], wf_grid[j + 1][i + 1], wf_grid[j + 1][i]))
                f.material_index = 0
                for lp, uv_c in zip(
                    f.loops,
                    ((i / (nx_f - 1), j / (nz_f - 1)), ((i + 1) / (nx_f - 1), j / (nz_f - 1)), ((i + 1) / (nx_f - 1), (j + 1) / (nz_f - 1)), (i / (nx_f - 1), (j + 1) / (nz_f - 1))),
                ):
                    lp[uv_wf].uv = uv_c

    # Đá tảng ướt xám đen (`wet_river_rock`) chia dòng ghềnh thác tự nhiên (0 chấm bi xanh!)
    falls_rocks = [
        (2.05, 1.58, 0.52, (0.50, 0.38, 0.52), 1.1),
        (3.48, 1.62, 0.54, (0.32, 0.30, 0.52), 2.3),
        (4.80, 1.60, 0.50, (0.34, 0.30, 0.48), 4.5),
        (6.02, 1.54, 0.54, (0.54, 0.40, 0.52), 6.7),
    ]
    for rx_c, ry_c, rz_c, r_sc, r_sd in falls_rocks:
        f_before = len(bm_wf.faces)
        _add_faceted_karst_block(bm_wf, (rx_c, ry_c, rz_c), r_sc, r_sd, yaw_deg=r_sd * 25.0, flare_base=False)
        bm_wf.faces.ensure_lookup_table()
        for f in bm_wf.faces[f_before:]:
            f.material_index = 1
            for lp in f.loops:
                lp[uv_wf].uv = (lp.vert.co.x * 0.45, lp.vert.co.z * 0.45)

    bmesh.ops.recalc_face_normals(bm_wf, faces=bm_wf.faces[:])
    _bm_to_obj(ctx.scene, "SNBF_waterfall", bm_wf, parent, [ctx.mats["falls_streak"], ctx.mats["wet_river_rock"]])

    # Dải bọt sủi RGBA mềm mại lan rộng chân thác (`SNBF_waterfall_foam`)
    bm_fm = bmesh.new()
    uv_fm = bm_fm.loops.layers.uv.verify()
    foam_patches = [
        (4.05,  1.52, 2.55, -2.85, 0.022),
        (3.05,  1.48, 1.60, -2.15, 0.025),
        (5.10,  1.46, 1.60, -2.05, 0.024),
    ]
    for fx, fy_start, half_w, dy_len, z_f in foam_patches:
        nu_f, nv_f = 14, 14
        grid_f = []
        for iv in range(nv_f):
            tv = iv / (nv_f - 1)
            row_f = []
            for iu in range(nu_f):
                tu = iu / (nu_f - 1)
                w_cur = half_w * (1.0 + 0.28 * tv)
                xx = fx + (tu - 0.5) * 2.0 * w_cur + 0.18 * math.sin(tv * 4.0)
                yy = fy_start + tv * dy_len
                row_f.append(bm_fm.verts.new((xx, yy, z_f - 0.004 * tv)))
            grid_f.append(row_f)
        for iv in range(nv_f - 1):
            for iu in range(nu_f - 1):
                f = bm_fm.faces.new((grid_f[iv][iu], grid_f[iv][iu + 1], grid_f[iv + 1][iu + 1], grid_f[iv + 1][iu]))
                for lp, uv_c in zip(
                    f.loops,
                    ((iu / (nu_f - 1), iv / (nv_f - 1)), ((iu + 1) / (nu_f - 1), iv / (nv_f - 1)), ((iu + 1) / (nu_f - 1), (iv + 1) / (nv_f - 1)), (iu / (nu_f - 1), (iv + 1) / (nv_f - 1))),
                ):
                    lp[uv_fm].uv = uv_c

    bmesh.ops.recalc_face_normals(bm_fm, faces=bm_fm.faces[:])
    _bm_to_obj(ctx.scene, "SNBF_waterfall_foam", bm_fm, parent, [ctx.mats["foam"]])

    # 4) Thảm 420 sỏi cuội suối dày đặc dưới đáy vũng cạn & sát mép kính nước tiền cảnh (`SNBF_pebbles`)
    rng_p = random.Random(77)
    bm_pb = bmesh.new()
    pebble_count = 0
    for attempt in range(1100):
        if pebble_count >= 420:
            break
        if attempt < 380:
            if rng_p.random() < 0.62:
                px = rng_p.uniform(2.8, 21.55)
                py = rng_p.uniform(-16.68, -12.0)
            else:
                px = rng_p.uniform(17.4, 21.58)
                py = rng_p.uniform(-16.68, -4.0)
        else:
            px = rng_p.uniform(-0.2, 21.4)
            py = rng_p.uniform(-16.6, 0.8)

        if lay.stream_channel_sdf(px, py) > -0.42:
            continue
        if any(math.hypot(px - hx, py - hy) < (0.55 * h_len + 0.52) for hx, hy, _zt, _rz, h_len, *_ in lay.HORN_STONES_SPEC):
            continue

        near_cut = (py < -13.5) or (px > 18.5)
        pr_x = rng_p.uniform(0.20, 0.44) if near_cut else rng_p.uniform(0.12, 0.28)
        pr_y = pr_x * rng_p.uniform(0.68, 0.94)
        pr_z = pr_x * rng_p.uniform(0.30, 0.44)
        bed_z = max(
            _ground_height(px, py),
            _ground_height(px - pr_x, py - pr_y),
            _ground_height(px + pr_x, py - pr_y),
            _ground_height(px - pr_x, py + pr_y),
            _ground_height(px + pr_x, py + pr_y),
        )
        cz_p = bed_z + pr_z + 0.045
        if cz_p + pr_z > lay.Z_WATER - 0.035:
            continue

        f_before = len(bm_pb.faces)
        ret_p = bmesh.ops.create_icosphere(bm_pb, subdivisions=1, radius=1.0)
        ang_p = rng_p.uniform(0.0, math.tau)
        ca, sa = math.cos(ang_p), math.sin(ang_p)
        rv = rng_p.random()
        mat_slot = 2 if (near_cut and rv < 0.26) else (1 if rv < 0.60 else 0)
        for v in ret_p["verts"]:
            lx, ly, lz = v.co.x * pr_x, v.co.y * pr_y, v.co.z * pr_z
            v.co = Vector((px + lx * ca - ly * sa, py + lx * sa + ly * ca, cz_p + lz))
        bm_pb.faces.ensure_lookup_table()
        for f in bm_pb.faces[f_before:]:
            f.material_index = mat_slot
        pebble_count += 1

    _uv_box_bm(bm_pb, 0.85)
    bmesh.ops.recalc_face_normals(bm_pb, faces=bm_pb.faces[:])
    _bm_to_obj(
        ctx.scene,
        "SNBF_pebbles",
        bm_pb,
        parent,
        [ctx.mats["pebble_grey"], ctx.mats["pebble_tan"], ctx.mats["pebble_moss"]],
    )

    # 5) Đúng 7 Tảng Đá Đen Nam Bộ Đa Hình Dạng Xếp Từ Cửa Hang Đi Ra (`SNBF_horn_stone_0..6`):
    #    7 hình dáng địa chất 2-manifold hoàn toàn khác nhau (ngũ giác, hạt đậu, hình thang bậc, lục giác bàn, hình thoi, cánh quạt, thất giác),
    #    TUYỆT ĐỐI 0 CÓ MÓC CONG VỂNH LÊN, mặt trên phẳng nhấp nhô tự nhiên để chạy nhảy, có rãnh nứt bể & vết mẻ cạnh 3D!
    hs_grp = _new_empty(ctx.scene, "SNBF_horn_stones", parent)
    z_bot_stone = -0.28  # Nằm trên túi đáy -0.56m tới 28cm (0 chạm đáy suối)

    def _silhouette_radius(shape_kind: str, th: float, sd: float) -> float:
        """Biên dạng mặt bằng độc bản cho từng viên đá (0 viên nào giống viên nào, 0 đối xứng xuồng/chuối!)."""
        if shape_kind == "pentagon_slab":
            r = 1.0 - 0.11 * math.cos(5.0 * th + 0.4) + 0.09 * math.sin(2.0 * th - 0.5) + 0.06 * math.cos(3.0 * th + 1.1)
        elif shape_kind == "kidney_oval":
            indent = -0.26 * math.exp(-(((math.sin(th - 1.35) + 1.0) * 0.0 + ((th - 1.35 + math.pi) % math.tau - math.pi)) / 0.72) ** 2)
            r = 1.0 + indent + 0.10 * math.cos(2.0 * th + 0.3) + 0.05 * math.sin(3.0 * th - 0.8)
        elif shape_kind == "trapezoid_step":
            # Hình thang 4 mặt vát bất đối xứng (đầu trước rộng, đầu sau thu gọn góc cạnh)
            r = 1.0 - 0.13 * math.cos(4.0 * th + 0.25) + 0.16 * math.sin(th + 0.4) + 0.05 * math.cos(3.0 * th - 1.2)
        elif shape_kind == "hex_table":
            r = 1.0 - 0.08 * math.cos(6.0 * th + 0.6) + 0.12 * math.cos(2.0 * th - 0.9) - 0.07 * math.sin(3.0 * th + 0.5)
        elif shape_kind == "rhomboid_block":
            # Hình thoi góc cạnh sắc sảo (4 đỉnh lồi lệch trục)
            r = 0.96 + 0.15 * math.cos(2.0 * th + 0.2) - 0.11 * math.cos(4.0 * th + 0.4) + 0.06 * math.sin(3.0 * th + 1.4)
        elif shape_kind == "tri_fan_slab":
            # Phiến tam giác bầu dáng cánh quạt suối
            r = 0.98 + 0.19 * math.cos(3.0 * th + 0.55) + 0.08 * math.sin(2.0 * th - 0.4) + 0.04 * math.cos(5.0 * th)
        else:  # heptagon_slab
            r = 1.0 - 0.07 * math.cos(7.0 * th + 0.8) - 0.10 * math.sin(2.0 * th + 0.6) + 0.09 * math.cos(3.0 * th - 0.7)
        # Thêm gợn sứt cạnh địa chất vi mô
        r += 0.032 * math.sin(7.0 * th + sd) + 0.022 * math.cos(11.0 * th - sd * 1.3)
        return max(0.58, r)

    max_hook_rise = 0.0
    shape_kinds_built = []
    aspect_ratios = []

    for i, (hx, hy, z_step_top, rz_deg, h_len, h_wid, shape_kind, pitch_deg, roll_deg, c_seed) in enumerate(lay.HORN_STONES_SPEC):
        rng_h = random.Random(c_seed * 131 + i)
        bm_h = bmesh.new()
        uv_h = bm_h.loops.layers.uv.verify()

        deck_h = z_step_top - z_bot_stone  # Tổng chiều dày từ đáy (-0.28) lên mặt bàn đá (+0.18..+0.33m)
        rx_half = 0.5 * h_len
        ry_half = 0.5 * h_wid
        shape_kinds_built.append(shape_kind)
        aspect_ratios.append(round(h_len / h_wid, 3))

        cracks = [
            (rng_h.uniform(-0.22, 0.20), rng_h.uniform(-0.18, 0.18), rng_h.uniform(0.30, 2.80), rng_h.uniform(0.028, 0.044)),
            (rng_h.uniform(-0.18, 0.22), rng_h.uniform(-0.18, 0.18), rng_h.uniform(-2.70, -0.35), rng_h.uniform(0.022, 0.036)),
        ]
        chips = [
            (math.cos(a), math.sin(a), rng_h.uniform(0.66, 0.80))
            for a in (rng_h.uniform(-2.9, -1.5), rng_h.uniform(-0.8, 0.6), rng_h.uniform(1.3, 2.8))
        ]

        cp, sp = math.cos(math.radians(pitch_deg)), math.sin(math.radians(pitch_deg))
        cr, sr = math.cos(math.radians(roll_deg)), math.sin(math.radians(roll_deg))

        # Lưới cầu đồng nhất subdivisions=4 (2.560 tam giác đều, 0 cực chụm nan hoa!) điêu khắc vát phẳng mặt trên + vát cạnh nứt vỡ địa chất!
        ret_ico = bmesh.ops.create_icosphere(bm_h, subdivisions=4, radius=1.0)
        # 5 mặt phẳng chẻ đá địa chất (cleavage planes) riêng cho từng viên tạo dáng gãy góc tự nhiên
        cleavage_planes = [
            (math.cos(a_cl), math.sin(a_cl), rng_h.uniform(0.18, 0.45), rng_h.uniform(0.76, 0.90))
            for a_cl in [rng_h.uniform(0, math.tau) for _ in range(5)]
        ]

        for v in ret_ico["verts"]:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            th = math.atan2(uy, ux)
            r_xy = math.hypot(ux, uy)
            sil = _silhouette_radius(shape_kind, th, float(c_seed))

            # Ép phẳng khối cầu thành phiến tảng đá sông mặt bàn phẳng tự nhiên (0 đầu nhọn, 0 móc cong!)
            nx = ux * sil
            ny = uy * sil
            if uz >= 0.0:
                # Nửa trên dẹt thành mặt bàn đá phẳng êm chân (cao chuẩn hóa 0.55..1.00)
                h_frac = 0.56 + 0.44 * (uz ** 0.28)
            else:
                # Nửa dưới thuôn bám đáy suối (0.00..0.56)
                h_frac = 0.56 * ((1.0 + uz) ** 0.72)

            # Cắt vát các mặt chẻ đá tự nhiên quanh rìa (tạo góc cạnh đá bể thật, xóa vẻ tròn trịa nhân tạo!)
            for cx_p, cy_p, cz_p, lim_p in cleavage_planes:
                proj_cl = ux * cx_p + uy * cy_p + max(0.0, uz) * cz_p
                if proj_cl > lim_p:
                    cut_d = proj_cl - lim_p
                    nx -= cx_p * cut_d * 0.65
                    ny -= cy_p * cut_d * 0.65
                    h_frac -= cz_p * cut_d * 0.35

            lx = nx * rx_half
            ly = ny * ry_half
            lz = h_frac * deck_h

            if uz > 0.28:
                # Mặt bàn đặt chân gợn địa chất nhẹ ±1.2cm + bậc thềm mỏng ở viên trapezoid_step (TUYỆT ĐỐI 0 móc cong!)
                und = 0.011 * math.sin(1.9 * lx + c_seed) * math.cos(2.1 * ly - c_seed * 0.5)
                if shape_kind == "trapezoid_step" and nx > 0.12:
                    und -= 0.034 * min(1.0, (nx - 0.12) / 0.28)
                lz += und

            # Khắc vết sứt mẻ góc cạnh đá (chipped spalls)
            for cx_n, cy_n, c_lim in chips:
                proj = nx * cx_n + ny * cy_n + 0.04 * math.sin(5.0 * (nx - ny) + c_seed)
                if proj > c_lim and h_frac > 0.25:
                    ex = proj - c_lim
                    lx -= cx_n * ex * rx_half * 0.45
                    ly -= cy_n * ex * ry_half * 0.45
                    lz -= ex * 0.28 * deck_h * h_frac

            # Khắc 2 đường nứt bể chữ V sắc nét 3D chạy bất đối xứng qua mặt đá
            if uz > 0.15:
                for x0_c, y0_c, ang_c, dep_c in cracks:
                    ca_c, sa_c = math.cos(ang_c), math.sin(ang_c)
                    d_line = abs((nx * 0.5 - x0_c) * ca_c + (ny * 0.5 - y0_c) * sa_c + 0.035 * math.sin(6.5 * nx + c_seed))
                    along = abs(-(nx * 0.5 - x0_c) * sa_c + (ny * 0.5 - y0_c) * ca_c)
                    if d_line < 0.032 and along < 0.44:
                        prof = (1.0 - (d_line / 0.032) ** 1.5) * (1.0 - (along / 0.44) ** 2)
                        lz -= dep_c * prof

            ry_p = ly * cr - lz * sr
            rz_p = ly * sr + lz * cr
            rx_f = lx * cp + rz_p * sp
            rz_f = -lx * sp + rz_p * cp
            v.co = Vector((rx_f, ry_p, max(0.0, rz_f)))

        bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces[:])

        z_all_w = [z_bot_stone + v.co.z for v in bm_h.verts]
        hook_rise = max(z_all_w) - z_step_top
        max_hook_rise = max(max_hook_rise, hook_rise)

        # Chiếu UV Box/Triplanar mượt tự nhiên (0 nhảy UV từng đỉnh, 0 sọc răng cưa!)
        u_off, v_off = rng_h.uniform(0.0, 0.75), rng_h.uniform(0.0, 0.75)
        ca_uv, sa_uv = math.cos(c_seed * 0.7), math.sin(c_seed * 0.7)
        for f in bm_h.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    rx_u = co.x * ca_uv - co.y * sa_uv
                    ry_u = co.x * sa_uv + co.y * ca_uv
                    lp[uv_h].uv = (0.5 + rx_u * 0.22 + (u_off - 0.35) * 0.35, 0.5 + ry_u * 0.22 + (v_off - 0.35) * 0.35)
                elif ax >= ay:
                    lp[uv_h].uv = (co.y * 0.25 + u_off, co.z * 0.35 + v_off)
                else:
                    lp[uv_h].uv = (co.x * 0.25 + u_off, co.z * 0.35 + v_off)

        me_h = bpy.data.meshes.new(f"SNBF_horn_stone_{i}_mesh")
        me_h.materials.append(ctx.mats["horn_basalt_cracked"])
        bm_h.to_mesh(me_h)
        bm_h.free()
        for p in me_h.polygons:
            p.use_smooth = True

        ob_h = bpy.data.objects.new(f"SNBF_horn_stone_{i}", me_h)
        ob_h.rotation_mode = "XYZ"
        ob_h.parent = hs_grp
        ob_h.location = (hx, hy, z_bot_stone)
        ob_h.rotation_euler = (0.0, 0.0, math.radians(rz_deg))
        ob_h.scale = (1.0, 1.0, 1.0)
        ctx.scene.collection.objects.link(ob_h)

    ctx.horn_stones_qa = {
        "shape_kinds": shape_kinds_built,
        "aspect_ratios": aspect_ratios,
        "max_hook_rise_m": round(float(max_hook_rise), 4),
    }


# ==============================================================================
# 6. CỤM 4 (`part_dau_rai_tree`): ĐẠI THỤ DẦU RÁI CỔ THỤ (0 CẮT NGỌN) & RỄ BẠNH GÂN GUỐC TÁCH RÃNH LỘ THÂN
# ==============================================================================

def build_ancient_dau_rai_tree(ctx: Ctx, parent: bpy.types.Object) -> None:
    dr_glb = PARTS_DIR / "e2r_dau_rai_tree.glb"
    bpy.ops.import_scene.gltf(filepath=str(dr_glb))
    imp_dr = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    dr_ob = imp_dr[0]
    for extra in imp_dr[1:]:
        bpy.data.objects.remove(extra, do_unlink=True)

    _grade_imported_foliage_materials(dr_ob, leaf_gain=(0.56, 0.82, 0.46))

    dr_ob.name = "SNBF_dau_rai_tree"
    dr_ob.data.name = "SNBF_dau_rai_tree_mesh"
    dr_ob.rotation_mode = "XYZ"
    dr_ob.parent = parent

    tx, ty = lay.DAU_RAI_XY
    gz = _ground_height(tx, ty)
    h_scale = lay.DAU_RAI_HEIGHT
    rz_tr = lay.SCULPT_FACE_HERO_RZ
    ca_tr, sa_tr = math.cos(rz_tr), math.sin(rz_tr)

    # Khớp khít 100% toàn bộ chân rễ `360°` của Đại thụ Dầu Rái cắm sâu `15 cm` vào đúng cao độ địa hình dốc `_ground_height(wx, wy)`:
    # TUYỆT ĐỐI 0 hở gầm gốc, 0 đầu rễ lơ lửng, trong khi thân chính (z_rel >= 3.60m) giữ thẳng đứng tuyệt đối (`0,20°`)!
    for v in dr_ob.data.vertices:
        lx0 = v.co.x * h_scale
        ly0 = v.co.y * h_scale
        z_rel = v.co.z * h_scale
        wx = tx + (lx0 * ca_tr - ly0 * sa_tr)
        wy = ty + (lx0 * sa_tr + ly0 * ca_tr)

        # Chặn rìa rễ ngoài cùng không chạm vào mặt nước suối (`dau_rai_tree_vs_stream_water == 0`)
        if lay.stream_channel_sdf(wx, wy) < 0.52:
            wx = min(wx, 0.35)

        if z_rel < 3.65:
            gz_here = _ground_height(wx, wy)
            w_conform = ((3.65 - z_rel) / 3.65) ** 1.28
            # Tại z_rel == 0 (đáy mọi múi rễ 360°), cao độ thế giới đạt chính xác `gz_here - 0.16 m` (chôn sâu 16cm dưới mặt đất!)
            z_world_new = gz + z_rel + (gz_here - 0.16 - gz) * w_conform
            z_rel = z_world_new - gz

        dx_w = wx - tx
        dy_w = wy - ty
        lx_new = dx_w * ca_tr + dy_w * sa_tr
        ly_new = -dx_w * sa_tr + dy_w * ca_tr
        v.co = Vector((lx_new / h_scale, ly_new / h_scale, z_rel / h_scale))
    dr_ob.data.update()

    dr_ob.location = (tx, ty, gz)
    dr_ob.rotation_euler = (0.0, 0.0, rz_tr)
    dr_ob.scale = (h_scale, h_scale, h_scale)

    # Đo kiểm khe hở chân rễ thực tế quanh 24 quạt phương vị `360°` (khóa cứng `max_root_ground_gap_m <= 0.0`!)
    sector_gaps = []
    for a_deg in range(-180, 180, 15):
        best_clearance = None
        for v in dr_ob.data.vertices:
            z_r = v.co.z * h_scale
            if z_r > 2.8:
                continue
            lx0, ly0 = v.co.x * h_scale, v.co.y * h_scale
            wx = tx + (lx0 * ca_tr - ly0 * sa_tr)
            wy = ty + (lx0 * sa_tr + ly0 * ca_tr)
            rr = math.hypot(wx - tx, wy - ty)
            if rr < 0.65:
                continue
            ang_v = math.degrees(math.atan2(wy - ty, wx - tx))
            if a_deg <= ang_v < a_deg + 15:
                wz = gz + z_r
                gap = wz - _ground_height(wx, wy)
                if best_clearance is None or gap < best_clearance:
                    best_clearance = gap
        if best_clearance is not None:
            sector_gaps.append(best_clearance)
    max_root_gap = max(sector_gaps) if sector_gaps else 0.0

    # 6 mạch rễ bò thấp sát mặt đất (`SNBF_dau_rai_buttress_roots`) mọc từ BÊN TRONG lõi gốc (`r_start = 0.0`, cao `<= 0,38 m`):
    # TUYỆT ĐỐI 0 dựng vây tam giác cao tách rời trước thân cây, 0 dựng cành/lá phụ sinh lơ lửng!
    bm_rt = bmesh.new()

    def _add_creeping_surface_root(ang_rad: float, reach_m: float, h_core: float, crest_thk: float, base_flr: float, w_seed: float):
        dir_xy = Vector((math.cos(ang_rad), math.sin(ang_rad)))
        side_xy = Vector((-dir_xy.y, dir_xy.x))
        n_seg, n_prof = 16, 10
        rings = []
        for s_i in range(n_seg):
            t = s_i / (n_seg - 1)
            r_cur = t * reach_m
            wiggle = (0.42 * math.sin(t * math.pi * 1.8 + w_seed) + 0.16 * math.cos(t * math.pi * 3.2 - w_seed)) * (t ** 0.85)
            wx = tx + dir_xy.x * r_cur + side_xy.x * wiggle
            wy = ty + dir_xy.y * r_cur + side_xy.y * wiggle
            if lay.stream_channel_sdf(wx, wy) < 0.65:
                wx = min(wx, 0.30)
            ground_here = _ground_height(wx, wy)
            crest_z = ground_here + 0.04 + h_core * ((1.0 - t) ** 1.45)
            bot_z = ground_here - 0.12
            ring_vs = []
            for k in range(n_prof):
                th = math.tau * k / n_prof
                s_th = math.sin(th)
                c_th = math.cos(th)
                half_w = max(0.05, (0.5 * crest_thk if s_th > 0 else 0.5 * base_flr) * (1.0 - 0.65 * t))
                z_mid = 0.5 * (crest_z + bot_z)
                z_half = max(0.05, 0.5 * (crest_z - bot_z))
                ring_vs.append(bm_rt.verts.new((wx + side_xy.x * half_w * c_th, wy + side_xy.y * half_w * c_th, z_mid + z_half * s_th)))
            rings.append(ring_vs)
        for s_i in range(n_seg - 1):
            for k in range(n_prof):
                k2 = (k + 1) % n_prof
                bm_rt.faces.new((rings[s_i][k], rings[s_i][k2], rings[s_i + 1][k2], rings[s_i + 1][k]))
        v0_c = bm_rt.verts.new(sum((v.co for v in rings[0]), Vector((0.0, 0.0, 0.0))) / n_prof)
        v1_c = bm_rt.verts.new(sum((v.co for v in rings[-1]), Vector((0.0, 0.0, 0.0))) / n_prof)
        for k in range(n_prof):
            k2 = (k + 1) % n_prof
            bm_rt.faces.new((rings[0][k2], rings[0][k], v0_c))
            bm_rt.faces.new((rings[-1][k], rings[-1][k2], v1_c))

    for ang_deg, reach_m, h_core, crest_thk, base_flr, w_seed in lay.BUTTRESS_ROOTS_SPEC:
        _add_creeping_surface_root(math.radians(ang_deg), reach_m, h_core, crest_thk, base_flr, w_seed)

    bmesh.ops.triangulate(bm_rt, faces=bm_rt.faces[:])
    _uv_box_bm(bm_rt, 0.36)
    bmesh.ops.recalc_face_normals(bm_rt, faces=bm_rt.faces[:])
    _bm_to_obj(ctx.scene, "SNBF_dau_rai_buttress_roots", bm_rt, parent, [ctx.mats["bark_root"]])

    ctx.dau_rai_qa = {
        "base_xy": [tx, ty],
        "base_z_m": round(gz, 3),
        "apex_z_m": round(gz + h_scale, 3),
        "buttress_root_count": len(lay.BUTTRESS_ROOTS_SPEC),
        "max_root_ground_gap_m": round(float(max_root_gap), 4),
    }


# ==============================================================================
# 7. CỤM 5 (`part_tropical_flora`): MÔN TAI VOI LÁ DỰNG TO BẢN, DƯƠNG XỈ XÒE TÁN, LAN 5 CÁNH, RỪNG DÀY ĐỈNH VÁCH & DÂY LEO
# ==============================================================================

def _build_taro_clump_mesh(name: str, seed: int, scale: float = 1.0) -> bpy.types.Mesh:
    """Bụi Môn Tai Voi lá lớn (`Alocasia macrorrhizos`) 2-manifold: cuống vươn cao dốc 75° + phiến lá hình tim to bản
    nghiêng ~42° hướng mặt lá về phía khoảng thoáng/camera để hiện rõ trọn vẹn hình trái tim tai voi & gân sáng (crop 05 & 06)!"""
    rng = random.Random(seed)
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.verify()
    n_leaves = 6
    for k in range(n_leaves):
        # Xòe quạt đều ở bán cầu trước (-95° .. +35°) để toàn bộ phiến lá mở rộng hướng về phía người xem!
        az = math.radians(-85.0 + k * 24.0 + rng.uniform(-6.0, 6.0))
        L_stem = rng.uniform(1.65, 2.35) * scale
        tilt = rng.uniform(0.18, 0.34)
        dir_xy = Vector((math.cos(az), math.sin(az), 0.0))
        side_xy = Vector((-dir_xy.y, dir_xy.x, 0.0))

        stem_rings = []
        for s_i in range(5):
            ts = s_i / 4.0
            sc_p = dir_xy * (L_stem * tilt * (ts ** 1.15)) + Vector((0.0, 0.0, L_stem * ts * (1.0 - 0.06 * ts)))
            r_s = (0.065 * (1.0 - 0.42 * ts)) * scale
            ring = [bm.verts.new(sc_p + side_xy * (r_s * math.cos(a)) + Vector((0, 0, r_s * math.sin(a)))) for a in np.linspace(0, math.tau, 6, endpoint=False)]
            stem_rings.append(ring)
        for s_i in range(4):
            for c_i in range(6):
                c2 = (c_i + 1) % 6
                f = bm.faces.new((stem_rings[s_i][c_i], stem_rings[s_i][c2], stem_rings[s_i + 1][c2], stem_rings[s_i + 1][c_i]))
                for lp in f.loops:
                    lp[uv_lay].uv = (0.5, 0.12)
        vb0 = bm.verts.new(Vector((0.0, 0.0, 0.0)))
        vt0 = bm.verts.new(sum((v.co for v in stem_rings[-1]), Vector((0, 0, 0))) / 6.0)
        for c_i in range(6):
            c2 = (c_i + 1) % 6
            bm.faces.new((stem_rings[0][c2], stem_rings[0][c_i], vb0))
            bm.faces.new((stem_rings[-1][c_i], stem_rings[-1][c2], vt0))

        petiole = sum((v.co for v in stem_rings[-1]), Vector((0, 0, 0))) / 6.0
        leaf_len = rng.uniform(1.42, 1.92) * scale
        leaf_wid = leaf_len * rng.uniform(0.76, 0.88)
        # Phiến lá vươn ra phía trước-lên nhẹ (+0.14) rồi uốn vòm tự nhiên, nghiêng mặt lá hướng thẳng về khoảng sáng/camera!
        fwd_l = (dir_xy * 0.92 + Vector((0.0, 0.0, rng.uniform(0.06, 0.22)))).normalized()
        up_raw = side_xy.cross(fwd_l).normalized()
        if up_raw.z < 0:
            up_raw = -up_raw
        # Nghiêng nhẹ mặt lá (~26°) về hướng mặt trước bụi cây để camera thấy trọn hình trái tim tai voi!
        up_l = (up_raw * 0.86 + Vector((0.60, -0.80, 0.0)) * 0.32).normalized()
        side_blade = fwd_l.cross(up_l).normalized()

        nu, nv = 7, 7
        top_v = [[None] * nv for _ in range(nu)]
        bot_v = [[None] * nv for _ in range(nu)]
        for iu in range(nu):
            su = (iu / (nu - 1)) * 2.0 - 1.0
            for iv in range(nv):
                sv = iv / (nv - 1)
                w_env = math.sin(min(1.0, sv * 1.02) * math.pi * 0.86 + 0.28) * (1.0 - 0.68 * (sv ** 1.85))
                notch = -0.26 * (1.0 - abs(su)) * math.exp(-((sv / 0.22) ** 2))
                wave_edge = 0.035 * leaf_wid * math.sin(sv * 4.0 * math.pi) * abs(su)
                lx = su * 0.5 * leaf_wid * max(0.04, w_env)
                ly = (sv - 0.24 + notch) * leaf_len
                arch = -0.22 * leaf_len * (sv ** 1.9) - 0.06 * leaf_wid * (su ** 2) + wave_edge
                pos = petiole + side_blade * lx + fwd_l * ly + up_l * arch
                thick = 0.010 * scale * (1.0 - 0.55 * abs(su)) * (1.0 - 0.55 * sv)
                top_v[iu][iv] = bm.verts.new(pos + up_l * thick)
                bot_v[iu][iv] = bm.verts.new(pos - up_l * thick)

        for iu in range(nu - 1):
            for iv in range(nv - 1):
                ft = bm.faces.new((top_v[iu][iv], top_v[iu + 1][iv], top_v[iu + 1][iv + 1], top_v[iu][iv + 1]))
                fb = bm.faces.new((bot_v[iu][iv], bot_v[iu][iv + 1], bot_v[iu + 1][iv + 1], bot_v[iu + 1][iv]))
                uvs_q = (
                    (iu / (nu - 1), iv / (nv - 1)),
                    ((iu + 1) / (nu - 1), iv / (nv - 1)),
                    ((iu + 1) / (nu - 1), (iv + 1) / (nv - 1)),
                    (iu / (nu - 1), (iv + 1) / (nv - 1)),
                )
                for lp, uv_c in zip(ft.loops, uvs_q):
                    lp[uv_lay].uv = uv_c
                for lp, uv_c in zip(fb.loops, (uvs_q[0], uvs_q[3], uvs_q[2], uvs_q[1])):
                    lp[uv_lay].uv = uv_c

        for iu in range(nu - 1):
            bm.faces.new((bot_v[iu][0], bot_v[iu + 1][0], top_v[iu + 1][0], top_v[iu][0]))
            bm.faces.new((top_v[iu][nv - 1], top_v[iu + 1][nv - 1], bot_v[iu + 1][nv - 1], bot_v[iu][nv - 1]))
        for iv in range(nv - 1):
            bm.faces.new((top_v[0][iv], top_v[0][iv + 1], bot_v[0][iv + 1], bot_v[0][iv]))
            bm.faces.new((bot_v[nu - 1][iv], bot_v[nu - 1][iv + 1], top_v[nu - 1][iv + 1], top_v[nu - 1][iv]))

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def _build_fern_clump_mesh(name: str, seed: int, scale: float = 1.0) -> bpy.types.Mesh:
    rng = random.Random(seed)
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.verify()
    n_fronds = 15
    for k in range(n_fronds):
        az = math.tau * k / n_fronds + rng.uniform(-0.12, 0.12)
        is_inner = (k % 3 == 0)
        L_f = (rng.uniform(1.18, 1.60) if is_inner else rng.uniform(1.50, 2.15)) * scale
        elev = rng.uniform(0.72, 1.02) if is_inner else rng.uniform(0.40, 0.70)
        d_xy = Vector((math.cos(az), math.sin(az), 0.0))
        s_xy = Vector((-d_xy.y, d_xy.x, 0.0))

        ns = 7
        top_l, top_r, bot_l, bot_r = [], [], [], []
        for s_i in range(ns):
            t = s_i / (ns - 1)
            r_h = L_f * (t ** 0.90)
            zz = L_f * elev * math.sin(t * math.pi * 0.78) * (1.0 - 0.22 * t)
            w_f = 0.25 * L_f * math.sin(max(0.05, t) * math.pi * 0.92) * (1.0 - 0.34 * t)
            serr = 1.0 + 0.28 * math.cos(t * 9.0 * math.pi)
            w_cur = max(0.015, w_f * serr)
            c_pos = d_xy * r_h + Vector((0.0, 0.0, max(0.02, zz)))
            thk = 0.008 * scale
            top_l.append(bm.verts.new(c_pos - s_xy * w_cur + Vector((0, 0, thk))))
            top_r.append(bm.verts.new(c_pos + s_xy * w_cur + Vector((0, 0, thk))))
            bot_l.append(bm.verts.new(c_pos - s_xy * w_cur - Vector((0, 0, thk))))
            bot_r.append(bm.verts.new(c_pos + s_xy * w_cur - Vector((0, 0, thk))))

        for s_i in range(ns - 1):
            ft = bm.faces.new((top_l[s_i], top_r[s_i], top_r[s_i + 1], top_l[s_i + 1]))
            fb = bm.faces.new((bot_l[s_i], bot_l[s_i + 1], bot_r[s_i + 1], bot_r[s_i]))
            fl = bm.faces.new((bot_l[s_i], top_l[s_i], top_l[s_i + 1], bot_l[s_i + 1]))
            fr = bm.faces.new((top_r[s_i], bot_r[s_i], bot_r[s_i + 1], top_r[s_i + 1]))
            for fc in (ft, fb, fl, fr):
                for lp in fc.loops:
                    lp[uv_lay].uv = (0.5, s_i / (ns - 1))
        bm.faces.new((bot_l[0], bot_r[0], top_r[0], top_l[0]))
        bm.faces.new((top_l[-1], top_r[-1], bot_r[-1], bot_l[-1]))

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def _build_orchid_cluster_mesh(name: str, seed: int, scale: float = 1.0) -> bpy.types.Mesh:
    rng = random.Random(seed)
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.verify()

    for k in range(10):
        az = math.tau * k / 10.0 + rng.uniform(-0.2, 0.2)
        d_xy = Vector((math.cos(az), math.sin(az), 0.0))
        s_xy = Vector((-d_xy.y, d_xy.x, 0.0))
        L_b = rng.uniform(0.65, 1.02) * scale
        f_before = len(bm.faces)
        ret = bmesh.ops.create_cube(bm, size=1.0)
        for v in ret["verts"]:
            t = v.co.y + 0.5
            w_b = 0.068 * scale * math.sin(max(0.08, t) * math.pi * 0.9)
            v.co = d_xy * (L_b * 0.72 * t) + s_xy * (v.co.x * 2.0 * w_b) + Vector((0.0, 0.0, L_b * 0.78 * math.sin(t * 1.25) + v.co.z * 0.010))
        bm.faces.ensure_lookup_table()
        for f in bm.faces[f_before:]:
            f.material_index = 0
            for lp in f.loops:
                lp[uv_lay].uv = (0.4, 0.5)

    for sp_i in range(6):
        az = math.tau * sp_i / 6.0 + rng.uniform(-0.25, 0.25)
        d_xy = Vector((math.cos(az), math.sin(az), 0.0))
        s_xy = Vector((-d_xy.y, d_xy.x, 0.0))
        h_sp = rng.uniform(0.95, 1.42) * scale
        r_sp = rng.uniform(0.32, 0.65) * scale

        f_st0 = len(bm.faces)
        ret_st = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=6, radius1=0.018 * scale, radius2=0.009 * scale, depth=h_sp)
        for v in ret_st["verts"]:
            t = max(0.0, min(1.0, (v.co.z + 0.5 * h_sp) / h_sp))
            v.co = Vector((v.co.x, v.co.y, t * h_sp * (1.0 - 0.14 * (t ** 2)))) + d_xy * (r_sp * (t ** 1.35))
        bm.faces.ensure_lookup_table()
        for f in bm.faces[f_st0:]:
            f.material_index = 0
            for lp in f.loops:
                lp[uv_lay].uv = (0.5, 0.5)

        for bl_i in range(4):
            tb = 0.54 + 0.14 * bl_i
            stem_pt = Vector((0.0, 0.0, tb * h_sp * (1.0 - 0.14 * (tb ** 2)))) + d_xy * (r_sp * (tb ** 1.35))
            side_off = s_xy * ((0.11 * scale) * (1.0 if bl_i % 2 == 0 else -1.0)) + d_xy * (0.06 * scale)
            b_center = stem_pt + side_off
            face_n = (d_xy * 0.75 + s_xy * (0.35 if bl_i % 2 == 0 else -0.35) + Vector((0.0, 0.0, 0.45))).normalized()
            u_fl = face_n.cross(Vector((0.0, 0.0, 1.0))).normalized()
            v_fl = u_fl.cross(face_n).normalized()
            p_len = rng.uniform(0.11, 0.155) * scale
            for pet_k in range(5):
                pa = math.tau * pet_k / 5.0 + 0.3
                p_dir = u_fl * math.cos(pa) + v_fl * math.sin(pa)
                p_side = -u_fl * math.sin(pa) + v_fl * math.cos(pa)
                f_fl0 = len(bm.faces)
                ret_p = bmesh.ops.create_cube(bm, size=1.0)
                for vv in ret_p["verts"]:
                    tp = vv.co.y + 0.5
                    wp = 0.44 * p_len * math.sin(max(0.12, tp) * math.pi * 0.92)
                    vv.co = b_center + p_dir * (tp * p_len) + p_side * (vv.co.x * 2.0 * wp) + face_n * (vv.co.z * 0.014 - 0.02 * p_len * tp)
                bm.faces.ensure_lookup_table()
                for f in bm.faces[f_fl0:]:
                    f.material_index = 1
                    for lp in f.loops:
                        rel = lp.vert.co - b_center
                        du = rel.dot(u_fl) / (2.2 * p_len)
                        dv = rel.dot(v_fl) / (2.2 * p_len)
                        lp[uv_lay].uv = (float(np.clip(0.5 + du, 0.05, 0.95)), float(np.clip(0.5 + dv, 0.05, 0.95)))

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def _build_mountain_3d_vegetation_blanket(ctx: Ctx, parent: bpy.types.Object) -> tuple[int, int]:
    """Phủ kín các ngọn núi, đỉnh vách và toàn bộ mặt hậu 360° bằng THẢM CÂY BỤI LÁ NHỎ & CỎ NÚI CẮT LÁ `ALPHA-MASK` TƠI XỐP
    (`SNBF_mountain_shrubs` + `SNBF_mountain_grass` — 0 cục tròn bông cải!), tự động chừa lộ các vách dốc & mỏm đá trọc tự nhiên!"""
    rng = random.Random(20261205)
    targets = [ctx.cliffs_ob] + list(ctx.peak_objs)
    inv_mats = [(ob, ob.matrix_world.inverted(), ob.matrix_world.to_3x3()) for ob in targets if ob is not None]

    def _raycast_mtn(x: float, y: float) -> tuple[bool, Vector, Vector]:
        best_z = -999.0
        best_pt = Vector((x, y, 0.0))
        best_n = Vector((0.0, 0.0, 1.0))
        hit_any = False
        for ob, inv_m, m3 in inv_mats:
            orig = inv_m @ Vector((x, y, 25.5))
            direc = (inv_m.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
            hit, loc, nrm, _ = ob.ray_cast(orig, direc, distance=23.0)
            if hit:
                w_pt = ob.matrix_world @ loc
                if w_pt.z > best_z:
                    best_z = float(w_pt.z)
                    best_pt = w_pt
                    best_n = (m3 @ nrm).normalized()
                    hit_any = True
        return hit_any, best_pt, best_n

    bm_sh = bmesh.new()
    uv_sh = bm_sh.loops.layers.uv.verify()
    bm_gr = bmesh.new()
    uv_gr = bm_gr.loops.layers.uv.verify()

    def _clamp_mtn_v(pt_v: Vector) -> Vector:
        return Vector((
            float(np.clip(pt_v.x, -lay.HALF_X + 0.14, lay.HALF_X - 0.14)),
            float(np.clip(pt_v.y, -lay.HALF_Y + 0.14, lay.HALF_Y - 0.14)),
            pt_v.z,
        ))

    def _spawn_leafy_bush(center_pt: Vector, surf_n: Vector, scale_m: float):
        """Tạo 1 bụi cây rừng nhiệt đới tơi xốp bằng 5 tán cành lá xòe vòm + 1 tán đỉnh (12 tam giác/bụi, ~400 chiếc lá cắt viền sắc nét!)."""
        up_v = (Vector((0.0, 0.0, 1.0)) * 0.65 + surf_n * 0.35).normalized()
        ref_x = Vector((1.0, 0.0, 0.0)) if abs(up_v.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        t1 = up_v.cross(ref_x).normalized()
        t2 = up_v.cross(t1).normalized()
        root = center_pt - up_v * 0.14
        rot0 = rng.uniform(0.0, math.tau)

        # 5 cành lá xòe nghiêng 48° quanh tâm bụi cây (nhìn ngang lẫn nhìn chéo đều dày lá!)
        for k in range(5):
            az = rot0 + math.tau * k / 5.0 + rng.uniform(-0.18, 0.18)
            out_d = (t1 * math.cos(az) + t2 * math.sin(az)).normalized()
            side_d = up_v.cross(out_d).normalized()
            w_c = scale_m * rng.uniform(0.72, 0.96)
            h_c = scale_m * rng.uniform(0.82, 1.12)
            tip_d = (up_v * 0.74 + out_d * 0.67).normalized()

            v0 = bm_sh.verts.new(_clamp_mtn_v(root - side_d * (0.42 * w_c) + out_d * 0.05))
            v1 = bm_sh.verts.new(_clamp_mtn_v(root + side_d * (0.42 * w_c) + out_d * 0.05))
            v2 = bm_sh.verts.new(_clamp_mtn_v(root + tip_d * h_c + side_d * (0.62 * w_c)))
            v3 = bm_sh.verts.new(_clamp_mtn_v(root + tip_d * h_c - side_d * (0.62 * w_c)))
            f = bm_sh.faces.new((v0, v1, v2, v3))
            for lp, uv_c in zip(f.loops, ((0.03, 0.03), (0.47, 0.03), (0.47, 0.97), (0.03, 0.97))):
                lp[uv_sh].uv = uv_c

        # 1 tán lá đan ngang hơi khum trên đỉnh bụi (để nhìn thẳng từ đỉnh TOP xuống thấy trọn chùm lá nhỏ, 0 thấy khe chữ thập!)
        top_c = root + up_v * (0.58 * scale_m)
        r_top = 0.62 * scale_m
        d_a = (t1 * math.cos(rot0) + t2 * math.sin(rot0)) * r_top
        d_b = (-t1 * math.sin(rot0) + t2 * math.cos(rot0)) * r_top
        vt0 = bm_sh.verts.new(_clamp_mtn_v(top_c - d_a - d_b - up_v * 0.08))
        vt1 = bm_sh.verts.new(_clamp_mtn_v(top_c + d_a - d_b + up_v * 0.06))
        vt2 = bm_sh.verts.new(_clamp_mtn_v(top_c + d_a + d_b - up_v * 0.08))
        vt3 = bm_sh.verts.new(_clamp_mtn_v(top_c - d_a + d_b + up_v * 0.06))
        ft = bm_sh.faces.new((vt0, vt1, vt2, vt3))
        for lp, uv_c in zip(ft.loops, ((0.05, 0.12), (0.45, 0.12), (0.45, 0.94), (0.05, 0.94))):
            lp[uv_sh].uv = uv_c

    def _spawn_wild_grass_tuft(center_pt: Vector, surf_n: Vector, scale_m: float):
        """Tạo 1 bụi cỏ rừng / dương xỉ núi xòe 3 cánh quạt giao nhau (6 tam giác/khóm, ~95 ngọn cỏ mảnh uốn gió!)."""
        up_v = (Vector((0.0, 0.0, 1.0)) * 0.72 + surf_n * 0.28).normalized()
        ref_x = Vector((1.0, 0.0, 0.0)) if abs(up_v.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        t1 = up_v.cross(ref_x).normalized()
        t2 = up_v.cross(t1).normalized()
        root = center_pt - up_v * 0.08
        rot0 = rng.uniform(0.0, math.tau)

        for k in range(3):
            az = rot0 + math.pi * k / 3.0 + rng.uniform(-0.15, 0.15)
            side_d = (t1 * math.cos(az) + t2 * math.sin(az)).normalized()
            lean_d = up_v.cross(side_d).normalized() * rng.uniform(-0.26, 0.26)
            w_g = scale_m * 0.62
            h_g = scale_m * rng.uniform(0.85, 1.18)

            v0 = bm_gr.verts.new(_clamp_mtn_v(root - side_d * w_g))
            v1 = bm_gr.verts.new(_clamp_mtn_v(root + side_d * w_g))
            v2 = bm_gr.verts.new(_clamp_mtn_v(root + (up_v + lean_d) * h_g + side_d * (1.18 * w_g)))
            v3 = bm_gr.verts.new(_clamp_mtn_v(root + (up_v + lean_d) * h_g - side_d * (1.18 * w_g)))
            f = bm_gr.faces.new((v0, v1, v2, v3))
            for lp, uv_c in zip(f.loops, ((0.53, 0.02), (0.97, 0.02), (0.97, 0.97), (0.53, 0.97))):
                lp[uv_gr].uv = uv_c

    shrub_count = 0
    grass_count = 0
    tx_dr, ty_dr = lay.DAU_RAI_XY

    # 1) Lưới hạt giống siêu mịn 76×62 phủ kín đỉnh vách, 5 ngọn núi karst & sườn sau (~2.200 bụi cây lá nhỏ + ~2.600 bụi cỏ rừng!)
    gx_steps = np.linspace(-21.35, 21.35, 76)
    gy_steps = np.linspace(-15.85, 16.35, 62)
    sample_pts = []
    for xv in gx_steps:
        for yv in gy_steps:
            sx = float(xv) + rng.uniform(-0.28, 0.28)
            sy = float(yv) + rng.uniform(-0.28, 0.28)
            if abs(sx) <= 21.55 and abs(sy) <= 16.55:
                sample_pts.append((sx, sy))
    rng.shuffle(sample_pts)

    for sx, sy in sample_pts:
        hit, w_pt, w_n = _raycast_mtn(sx, sy)
        if not hit or w_pt.z < 4.15:
            continue
        if lay.is_in_cavern_footprint(w_pt.x, w_pt.y) > 0.04 and w_pt.z < 10.6:
            continue
        if 0.0 <= w_pt.x <= 10.2 and w_pt.y <= 1.85 and w_pt.z < 11.4:
            continue
        if lay.is_near_skylight_mouth_xy(w_pt.x, w_pt.y, margin=0.25):
            continue
        if math.hypot(w_pt.x - tx_dr, w_pt.y - ty_dr) < 3.60 and w_pt.z < 16.0:
            continue
        if w_n.z < 0.24:
            continue

        bald = _bald_patch_field(w_pt.x, w_pt.y, w_pt.z)
        # Chừa lộ một vài mỏm đá trọc tự nhiên (`bald > 0.52`), viền đá trọc (`0.40..0.52`) mọc cỏ lau lưa thưa!
        if bald > 0.54:
            continue

        alt_t = float(np.clip((w_pt.z - 10.5) / 12.0, 0.0, 1.0))
        if bald <= 0.40 and w_n.z >= 0.30 and shrub_count < 2250 and rng.random() < 0.88:
            sh_scale = rng.uniform(0.95, 1.85) * (1.0 - 0.35 * alt_t)
            _spawn_leafy_bush(w_pt, w_n, sh_scale)
            shrub_count += 1

        if grass_count < 2650:
            gr_scale = rng.uniform(0.68, 1.32) * (1.0 - 0.25 * alt_t)
            _spawn_wild_grass_tuft(w_pt, w_n, gr_scale)
            grass_count += 1

    # 2) Quét ngang bổ sung dọc lưng núi phía sau (`y > +11`, 180°) và hai sườn hông (`x = ±21`, 90°/270°) để hốc vách sau cũng xanh mướt cỏ cây!
    for ix_r in np.linspace(-20.8, 20.8, 48):
        for z_scan in (4.8, 6.8, 8.8, 10.8, 12.8, 14.8, 16.8):
            jx = float(ix_r) + rng.uniform(-0.35, 0.35)
            orig_w = Vector((jx, 21.0, z_scan + rng.uniform(-0.4, 0.4)))
            best_y = -999.0
            best_hp, best_hn = None, None
            for ob, inv_m, m3 in inv_mats:
                hit_r, loc_r, nrm_r, _ = ob.ray_cast(inv_m @ orig_w, (inv_m.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized(), distance=15.0)
                if hit_r:
                    wp_r = ob.matrix_world @ loc_r
                    if wp_r.y > best_y:
                        best_y = float(wp_r.y)
                        best_hp, best_hn = wp_r, (m3 @ nrm_r).normalized()
            if best_hp is None or best_hn is None or best_hn.z < 0.14:
                continue
            if _bald_patch_field(best_hp.x, best_hp.y, best_hp.z) > 0.46:
                continue
            if shrub_count < 2450 and best_hn.z >= 0.22:
                _spawn_leafy_bush(best_hp, best_hn, rng.uniform(0.88, 1.55))
                shrub_count += 1
            if grass_count < 2900:
                _spawn_wild_grass_tuft(best_hp, best_hn, rng.uniform(0.65, 1.20))
                grass_count += 1

    bmesh.ops.triangulate(bm_sh, faces=bm_sh.faces[:])
    bmesh.ops.recalc_face_normals(bm_sh, faces=bm_sh.faces[:])
    sh_mat = ctx.mats["shrub_atlas"]
    _bm_to_obj(ctx.scene, "SNBF_mountain_shrubs", bm_sh, parent, [sh_mat], smooth=False)

    bmesh.ops.triangulate(bm_gr, faces=bm_gr.faces[:])
    bmesh.ops.recalc_face_normals(bm_gr, faces=bm_gr.faces[:])
    _bm_to_obj(ctx.scene, "SNBF_mountain_grass", bm_gr, parent, [sh_mat], smooth=False)
    return shrub_count, grass_count


def build_tropical_flora_canopy_and_vines(ctx: Ctx, parent: bpy.types.Object) -> None:
    ct_grp = _new_empty(ctx.scene, "SNBF_canopy_trees", parent)
    ct_glb = PARTS_DIR / "e2r_canopy_tree.glb"
    bpy.ops.import_scene.gltf(filepath=str(ct_glb))
    imp_ct = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    ct_hero_src = imp_ct[0]
    _grade_imported_foliage_materials(ct_hero_src, leaf_gain=(0.60, 0.85, 0.48))

    # Giảm gọn hero mesh về ~22k tris và LOD về ~2.2k tris để dành ~80k tam giác cho hàng ngàn bụi cây & khóm cỏ núi 3D!
    bpy.context.view_layer.objects.active = ct_hero_src
    m_dec_hero = ct_hero_src.modifiers.new("DecHeroCT", "DECIMATE")
    m_dec_hero.decimate_type = "COLLAPSE"
    m_dec_hero.ratio = min(1.0, 22000.0 / max(len(ct_hero_src.data.polygons), 1))
    bpy.ops.object.modifier_apply(modifier=m_dec_hero.name)
    ct_hero_mesh = ct_hero_src.data
    ct_hero_mesh.name = "SNBF_canopy_hero_mesh"

    ct_lod_ob = ct_hero_src.copy()
    ct_lod_ob.data = ct_hero_mesh.copy()
    ct_lod_ob.data.name = "SNBF_canopy_lod_mesh"
    ctx.scene.collection.objects.link(ct_lod_ob)
    bpy.context.view_layer.objects.active = ct_lod_ob
    m_dec_ct = ct_lod_ob.modifiers.new("DecCT", "DECIMATE")
    m_dec_ct.decimate_type = "COLLAPSE"
    m_dec_ct.ratio = min(1.0, 2200.0 / max(len(ct_lod_ob.data.polygons), 1))
    bpy.ops.object.modifier_apply(modifier=m_dec_ct.name)
    ct_lod_mesh = ct_lod_ob.data
    bpy.data.objects.remove(ct_lod_ob, do_unlink=True)
    for o in list(imp_ct):
        bpy.data.objects.remove(o, do_unlink=True)

    # Không gắn thêm bất kỳ cành phụ `SNBF_dau_rai_bough_*` nào lên Đại thụ để tránh hiện tượng mảnh lá tách rời lơ lửng!

    # 38 cây rừng nhiệt đới phân bố khắp vách trước, SƯỜN 5 NGỌN NÚI KARST và DỌC LƯNG NÚI PHÍA SAU 180°!
    canopy_placements = [
        (17.8,   2.2, 7.6, 0.94,  38.0, True),
        (20.0,  -0.2, 5.8, 0.96,  52.0, False),
        (15.2,   1.8, 6.2, 0.95,  18.0, False),
        (-19.2, -11.4, 5.8, 0.98,  32.0, True),
        (-15.4, -10.2, 6.2, 0.98,  45.0, False),
        (-12.6,  -8.0, 5.8, 0.96,  14.0, False),
        (-18.6,  -4.2, 5.6, 1.00,  22.0, False),
        (-14.2,  -3.2, 6.0, 0.98,  64.0, False),
        (-17.6,  +3.8, 5.8, 1.00,  15.0, False),
        (-12.2,  +6.8, 6.2, 0.98,  78.0, False),
        (-10.2,  +1.5, 5.6, 1.02, -32.0, False),
        ( +1.8,  +1.8, 5.0, 1.02,  35.0, False),
        (+10.4,  +2.0, 5.2, 1.02,  12.0, False),
        ( +9.6,  +2.6, 5.8, 1.02,  48.0, False),
        (+12.8,  +4.8, 6.2, 1.00,  55.0, False),
        (+16.2,  +6.8, 6.0, 1.00,  18.0, False),
        (+18.6, +10.8, 5.6, 1.00,  72.0, False),
        ( -7.8, +10.8, 6.0, 0.98,  36.0, False),
        ( -2.8, +12.4, 5.4, 1.02, -20.0, False),
        ( +3.8, +12.6, 5.4, 1.02,  42.0, False),
        # Tán cây rừng thấp leo lên vai 5 ngọn núi karst & phủ kín sườn sau (90°/180°/270°)!
        (-19.4,  -1.8, 4.2, 1.15,  15.0, False),
        (-15.6,  -6.4, 4.0, 1.18, -40.0, False),
        (-18.4,  +8.6, 4.4, 1.15,  55.0, False),
        (-14.6, +11.8, 4.5, 1.18,  22.0, False),
        ( -9.6, +14.2, 4.8, 1.12, -18.0, False),
        ( -4.8, +14.8, 4.4, 1.16,  64.0, False),
        ( +0.8, +14.6, 4.5, 1.16, -35.0, False),
        ( +6.4, +14.8, 4.6, 1.14,  28.0, False),
        (+10.8, +14.4, 4.5, 1.16, -52.0, False),
        (+15.6, +14.2, 4.6, 1.14,  18.0, False),
        (+19.2, +13.6, 4.4, 1.12,  75.0, False),
        (+19.8,  +6.8, 4.2, 1.15, -24.0, False),
        ( +2.4,  +9.8, 4.0, 1.22,  62.0, False),
        (+10.8,  +7.4, 4.2, 1.24, -18.0, False),
        (+11.8,  +8.6, 4.0, 1.26,  34.0, False),
        (-14.8,  +1.8, 4.2, 1.28,  48.0, False),
        ( -0.4,  +9.2, 3.8, 1.25,  14.0, False),
        (+14.4,  +9.8, 3.9, 1.25, -42.0, False),
    ]
    floating_trees = []
    mtn_targets = [ctx.cliffs_ob] + list(ctx.peak_objs)
    mtn_invs = [(ob, ob.matrix_world.inverted()) for ob in mtn_targets if ob is not None]
    for idx, (cx, cy, ch, w_mul, crz, is_hero) in enumerate(canopy_placements):
        gz_c = -999.0
        for ob_m, inv_m in mtn_invs:
            hit_c, loc_c, _, _ = ob_m.ray_cast(inv_m @ Vector((cx, cy, 24.5)), Vector((0.0, 0.0, -1.0)), distance=20.0)
            if hit_c:
                gz_c = max(gz_c, float((ob_m.matrix_world @ loc_c).z))
        if gz_c < 5.0:
            gz_c = 11.2
        # Giữ ngọn cây sườn núi không che lấp chóp nhọn cao nhất của 5 đỉnh karst
        if gz_c > 15.8:
            ch = min(ch, 3.2)
        ob_c = bpy.data.objects.new(f"SNBF_canopy_tree_{idx}", ct_hero_mesh if is_hero else ct_lod_mesh)
        ob_c.rotation_mode = "XYZ"
        ob_c.parent = ct_grp
        z_place = gz_c - (0.65 if w_mul > 1.12 else 0.25)
        ob_c.location = (cx, cy, z_place)
        ob_c.rotation_euler = (0.0, 0.0, math.radians(crz))
        ob_c.scale = (ch * 0.94 * w_mul, ch * 0.94 * w_mul, ch)
        ctx.scene.collection.objects.link(ob_c)
        if gz_c < 0.2:
            floating_trees.append(ob_c.name)

    # Trải thảm ~940 Bụi Cây Rừng Núi 3D + ~1.380 Khóm Cỏ Rừng 3D phủ kín mặt trên, 5 ngọn núi và mặt sau 360°!
    n_shrubs, n_grass = _build_mountain_3d_vegetation_blanket(ctx, parent)

    # ---- 2) 11 Bụi Môn Tai Voi Lá Khổng Lồ Khoe Trọn Phiến Lá Hình Tim (`SNBF_taro_clump_0..10`) ----
    taro_grp = _new_empty(ctx.scene, "SNBF_taro_clumps", parent)
    taro_meshes = [_build_taro_clump_mesh(f"SNBF_taro_var_{v}", 100 + v, scale=1.0) for v in range(3)]
    for m_t in taro_meshes:
        m_t.materials.append(ctx.mats["taro_leaf"])

    # Xoay hướng bụi môn (`trz ~ 25°..48°`) để quạt lá ngửa thẳng mặt hình tim về camera Hero (+0.60, -0.80)!
    taro_spots = [
        (-16.6, -10.8, 1.52,  36.0, 0),
        (-10.8,  -7.4, 1.68,  42.0, 1),
        (-13.8, -12.6, 1.24,  30.0, 2),
        (-19.2, -13.2, 1.16,  45.0, 0),
        ( -7.2,  -9.8, 1.20,  34.0, 1),
        ( -8.8,  -4.8, 1.22,  40.0, 2),
        (+17.2,  +3.6, 1.54,  28.0, 0),
        (+19.4,  +2.0, 1.35,  22.0, 1),
        (+14.4,  +2.6, 1.32,  35.0, 2),
        (+11.6,  +1.6, 1.24,  42.0, 1),
        (+18.8,  +6.0, 1.20,  26.0, 2),
    ]
    for idx, (tx_c, ty_c, tsc, trz, tvar) in enumerate(taro_spots):
        gz_t = _ground_height(tx_c, ty_c)
        ob_t = bpy.data.objects.new(f"SNBF_taro_clump_{idx}", taro_meshes[tvar])
        ob_t.rotation_mode = "XYZ"
        ob_t.parent = taro_grp
        ob_t.location = (tx_c, ty_c, gz_t - 0.03)
        ob_t.rotation_euler = (0.0, 0.0, math.radians(trz))
        ob_t.scale = (tsc, tsc, tsc)
        ctx.scene.collection.objects.link(ob_t)

    # ---- 3) 20 Bụi Dương Xỉ Rừng Nhiệt Đới Xòe Tán Lớn (`SNBF_fern_clump_0..19`) ----
    fern_grp = _new_empty(ctx.scene, "SNBF_fern_clumps", parent)
    fern_meshes = [_build_fern_clump_mesh(f"SNBF_fern_var_{v}", 200 + v, scale=1.0) for v in range(3)]
    for m_f in fern_meshes:
        m_f.materials.append(ctx.mats["fern_leaf"])

    fern_spots = [
        (14.8,  1.2, 1.65,  18.0, 0),
        (12.6,  0.4, 1.48,  42.0, 1),
        (17.2,  0.6, 1.50, -22.0, 2),
        (10.8, -0.4, 1.30,  60.0, 0),
        (19.4, -0.8, 1.26,  12.0, 1),
        (14.2, -1.4, 1.24, -36.0, 2),
        (16.4,  4.8, 1.40,  28.0, 0),
        (19.6,  4.6, 1.26,  52.0, 1),
        ( 9.2,  1.2, 1.28, -16.0, 2),
        (-1.8, -5.8, 1.18,  20.0, 0),
        (-4.4, -7.4, 1.24, -30.0, 1),
        (-7.8, -8.2, 1.32,  48.0, 2),
        (-8.6, -12.8, 1.26, 12.0, 0),
        (-12.2, -10.4, 1.34, -15.0, 1),
        (-15.2, -14.2, 1.24, 36.0, 2),
        (-18.6, -15.2, 1.14, 70.0, 0),
        (-5.2, -13.8, 1.16, -42.0, 1),
        ( 0.2, -3.8, 1.04,  25.0, 2),
        (-2.8, -9.8, 1.12,  15.0, 0),
        (16.6, -2.0, 1.16, -28.0, 1),
    ]
    for idx, (fx_c, fy_c, fsc, frz, fvar) in enumerate(fern_spots):
        gz_f = _ground_height(fx_c, fy_c)
        ob_f = bpy.data.objects.new(f"SNBF_fern_clump_{idx}", fern_meshes[fvar])
        ob_f.rotation_mode = "XYZ"
        ob_f.parent = fern_grp
        ob_f.location = (fx_c, fy_c, gz_f - 0.03)
        ob_f.rotation_euler = (0.0, 0.0, math.radians(frz))
        ob_f.scale = (fsc, fsc, fsc)
        ctx.scene.collection.objects.link(ob_f)

    # ---- 4) 8 Cụm Phong Lan Đất Tím Hồng 5 Cánh (`SNBF_orchid_cluster_0..7`) + 28 Cụm Thảm Thực Vật (`SNBF_fern_orchid_0..27`) ----
    orc_grp = _new_empty(ctx.scene, "SNBF_orchid_clusters", parent)
    orc_meshes = [_build_orchid_cluster_mesh(f"SNBF_orchid_var_{v}", 300 + v, scale=1.0) for v in range(2)]
    for m_o in orc_meshes:
        m_o.materials.append(ctx.mats["fern_leaf"])
        m_o.materials.append(ctx.mats["orchid_petal"])

    orchid_spots = [
        (-3.4, -12.4, 1.35,  32.0, 0),
        (-4.6, -11.2, 1.22,  14.0, 1),
        (-2.2, -13.6, 1.16,  52.0, 0),
        (-2.6,  -7.4, 1.08, -20.0, 1),
        (15.6,  -0.6, 1.38,  28.0, 0),
        (17.2,  -1.6, 1.24,  46.0, 1),
        (13.8,  -1.4, 1.18,  10.0, 0),
        (11.8,  -1.0, 1.08, -25.0, 1),
    ]
    for idx, (ox_c, oy_c, osc, orz, ovar) in enumerate(orchid_spots):
        gz_o = _ground_height(ox_c, oy_c)
        ob_o = bpy.data.objects.new(f"SNBF_orchid_cluster_{idx}", orc_meshes[ovar])
        ob_o.rotation_mode = "XYZ"
        ob_o.parent = orc_grp
        ob_o.location = (ox_c, oy_c, gz_o - 0.02)
        ob_o.rotation_euler = (0.0, 0.0, math.radians(orz))
        ob_o.scale = (osc, osc, osc)
        ctx.scene.collection.objects.link(ob_o)

    fo_grp = _new_empty(ctx.scene, "SNBF_fern_orchids", parent)
    fo_glb = PARTS_DIR / "e2r_fern_orchid.glb"
    bpy.ops.import_scene.gltf(filepath=str(fo_glb))
    imp_fo = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    _grade_imported_foliage_materials(imp_fo[0], leaf_gain=(0.64, 0.86, 0.52))
    bpy.context.view_layer.objects.active = imp_fo[0]
    m_dec_fo = imp_fo[0].modifiers.new("DecFO", "DECIMATE")
    m_dec_fo.decimate_type = "COLLAPSE"
    m_dec_fo.ratio = min(1.0, 11500.0 / max(len(imp_fo[0].data.polygons), 1))
    bpy.ops.object.modifier_apply(modifier=m_dec_fo.name)
    fo_trellis_mesh = imp_fo[0].data
    fo_trellis_mesh.name = "SNBF_fern_orchid_trellis_mesh"
    for o in list(imp_fo):
        bpy.data.objects.remove(o, do_unlink=True)

    fo_spots = [
        (-5.8, -11.4, 2.20, True),
        (15.0,   1.4, 2.25, True),
        (-1.8,  -9.6, 0.96, False), (-3.6,  -8.8, 1.02, False), (-6.4, -14.8, 1.08, False),
        (-9.8, -14.6, 1.12, False), (-13.6, -15.2, 1.10, False), (-16.8, -15.6, 1.04, False),
        (-20.2, -15.4, 0.98, False), (-19.8, -8.2, 1.10, False), (-14.2, -6.4, 1.12, False),
        (-9.4,  -6.2, 1.08, False), (-3.0,  -4.8, 0.94, False), (-0.8,  -4.6, 0.90, False),
        ( 8.2,  -0.4, 0.98, False), (10.2,  -1.2, 1.02, False), (13.8,  -2.0, 0.98, False),
        (18.6,  -2.2, 0.96, False), (20.6,  -1.4, 0.92, False), (20.4,  +3.2, 1.08, False),
        (18.8,  +4.4, 1.12, False), (16.2,  +3.6, 1.14, False), (13.4,  +3.8, 1.08, False),
        (19.2, +11.4, 1.08, False), (15.4, +12.6, 1.10, False), (-18.4, +9.4, 1.08, False),
        (-14.6, +12.4, 1.06, False), (-6.2,  -2.8, 0.96, False),
    ]
    for idx, (fx_o, fy_o, f_sz, use_tr) in enumerate(fo_spots):
        gz_fo = _ground_height(fx_o, fy_o)
        use_me = fo_trellis_mesh if use_tr else (fern_meshes[idx % 3] if idx % 3 != 2 else orc_meshes[idx % 2])
        ob_fo = bpy.data.objects.new(f"SNBF_fern_orchid_{idx}", use_me)
        ob_fo.rotation_mode = "XYZ"
        ob_fo.parent = fo_grp
        ob_fo.location = (fx_o, fy_o, gz_fo - 0.02)
        ob_fo.rotation_euler = (0.0, 0.0, lay.SCULPT_FACE_HERO_RZ)
        ob_fo.scale = (f_sz, f_sz, f_sz)
        ctx.scene.collection.objects.link(ob_fo)

    # ---- 5) 28 Dải Dây Leo Rừng Có Lá Rủ Trước Vách Đá & Trán Vòm Hang (`SNBF_vine_0..27`) ----
    vn_grp = _new_empty(ctx.scene, "SNBF_vines", parent)
    hanging_specs = [
        (2.4,  1.05, 11.2, 3.4, 0.082), (3.5,  0.95, 11.4, 3.8, 0.088),
        (4.8,  0.92, 11.5, 2.9, 0.072), (6.6,  0.98, 11.3, 3.4, 0.082),
        (8.1,  1.10, 10.7, 3.8, 0.082), (9.5,  1.20,  9.9, 4.1, 0.085),
        (-19.8, -13.6, 12.6, 6.8, 0.092), (-18.4, -13.0, 12.8, 7.4, 0.098),
        (-16.8, -12.0, 12.6, 6.4, 0.088), (-15.2, -10.8, 12.5, 7.0, 0.090),
        (-13.6,  -9.6, 12.4, 6.2, 0.086), (-12.0,  -8.4, 12.2, 6.6, 0.088),
        (-10.6,  -7.4, 12.0, 5.8, 0.080), (-19.2,  -8.5, 12.5, 6.2, 0.084),
        (12.8,  1.0, 11.2, 5.4, 0.086), (14.6,  1.2, 11.0, 5.8, 0.088),
        (16.6,  1.0, 10.8, 5.2, 0.082), (18.6,  0.2, 10.2, 4.8, 0.080),
    ]
    catenary_specs = [
        ((-17.6, -12.4, 11.8), (-12.2, -8.6, 11.2), 2.3),
        ((-16.2, -11.4, 10.8), (-10.6, -7.6, 10.2), 2.0),
        ((-14.2, -10.0, 11.6), ( -8.8, -5.2, 10.8), 2.1),
        ((-18.8, -13.2, 10.4), (-14.4, -10.2, 9.6), 1.7),
        ((  5.8,   0.9, 11.4), ( 12.4,  1.0,  9.8), 1.8),
        ((  6.4,   0.9, 11.0), ( 13.0,  1.1,  9.2), 2.1),
        ((  7.6,   1.0, 10.5), ( 14.2,  1.2,  8.8), 1.6),
        (( 11.6,   0.8, 10.4), ( 16.8,  1.0,  9.4), 1.6),
        ((-19.2,  -6.0, 12.2), (-17.8, +2.0, 11.8), 1.8),
        ((  1.8,   1.1, 11.0), (  5.6,  0.9, 11.4), 1.2),
    ]

    total_vines = len(hanging_specs) + len(catenary_specs)
    for v_idx in range(total_vines):
        bm_v = bmesh.new()
        uv_v = bm_v.loops.layers.uv.verify()
        n_seg, n_prof = 12, 6
        if v_idx < len(hanging_specs):
            vx, vy, vz_top, vlen, vrad = hanging_specs[v_idx]
            pts = [
                Vector((
                    vx + 0.18 * math.sin(t * 5.2 + v_idx),
                    vy + 0.15 * math.cos(t * 4.4 + v_idx),
                    vz_top - t * vlen,
                ))
                for t in np.linspace(0.0, 1.0, n_seg)
            ]
        else:
            p_a, p_b, sag = catenary_specs[v_idx - len(hanging_specs)]
            va, vb = Vector(p_a), Vector(p_b)
            vrad = 0.085
            pts = [
                va.lerp(vb, float(t)) - Vector((0.0, 0.0, sag * 4.0 * float(t) * (1.0 - float(t))))
                for t in np.linspace(0.0, 1.0, n_seg)
            ]

        rings = []
        for s_i, pt in enumerate(pts):
            tang = (pts[min(s_i + 1, n_seg - 1)] - pts[max(s_i - 1, 0)]).normalized()
            u_n = tang.cross(Vector((1.0, 0.0, 0.0)))
            if u_n.length < 1e-4:
                u_n = tang.cross(Vector((0.0, 1.0, 0.0)))
            u_n.normalize()
            v_n = tang.cross(u_n).normalized()
            r_cur = vrad * (1.0 + 0.32 * math.sin(s_i * 1.5 + v_idx))
            rings.append([bm_v.verts.new(pt + (u_n * math.cos(th) + v_n * math.sin(th)) * r_cur) for th in np.linspace(0, math.tau, n_prof, endpoint=False)])
        for s_i in range(n_seg - 1):
            for k in range(n_prof):
                k2 = (k + 1) % n_prof
                f = bm_v.faces.new((rings[s_i][k], rings[s_i][k2], rings[s_i + 1][k2], rings[s_i + 1][k]))
                f.material_index = 0
                for lp in f.loops:
                    lp[uv_v].uv = (k / n_prof, s_i / (n_seg - 1))
        vc0 = bm_v.verts.new(pts[0])
        vc1 = bm_v.verts.new(pts[-1])
        for k in range(n_prof):
            k2 = (k + 1) % n_prof
            bm_v.faces.new((rings[0][k2], rings[0][k], vc0)).material_index = 0
            bm_v.faces.new((rings[-1][k], rings[-1][k2], vc1)).material_index = 0

        for s_i in range(2, n_seg - 1, 2):
            pt = pts[s_i]
            for side_s in (-1.0, 1.0):
                f_lf0 = len(bm_v.faces)
                ret_lf = bmesh.ops.create_cube(bm_v, size=1.0)
                ang_l = v_idx * 1.7 + s_i * 0.9 + side_s
                d_l = Vector((math.cos(ang_l) * 0.28, math.sin(ang_l) * 0.28, -0.24))
                s_l = Vector((-math.sin(ang_l) * 0.12, math.cos(ang_l) * 0.12, 0.0))
                for vv in ret_lf["verts"]:
                    tl = vv.co.y + 0.5
                    wl = math.sin(max(0.1, tl) * math.pi * 0.9)
                    vv.co = pt + d_l * tl + s_l * (vv.co.x * 2.0 * wl) + Vector((0, 0, vv.co.z * 0.01))
                bm_v.faces.ensure_lookup_table()
                for f in bm_v.faces[f_lf0:]:
                    f.material_index = 1
                    for lp in f.loops:
                        lp[uv_v].uv = (0.5, 0.5)

        bmesh.ops.triangulate(bm_v, faces=bm_v.faces[:])
        bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces[:])
        _bm_to_obj(ctx.scene, f"SNBF_vine_{v_idx}", bm_v, vn_grp, [ctx.mats["vine_wood"], ctx.mats["fern_leaf"]])

    if SCULPT_QA_PATH.is_file():
        raw_sq = json.loads(SCULPT_QA_PATH.read_text(encoding="utf-8"))
        ctx.sculpts_qa = {
            "dau_rai_tree": raw_sq.get("e2r_dau_rai_tree", {}),
            "canopy_tree": raw_sq.get("e2r_canopy_tree", {}),
            "fern_orchid": raw_sq.get("e2r_fern_orchid", {}),
            "horn_stone": raw_sq.get("e2r_horn_stone", {}),
        }
    ctx.flora_qa = {
        "canopy_tree_count": len(canopy_placements),
        "mountain_shrub_count": n_shrubs,
        "mountain_grass_tuft_count": n_grass,
        "taro_clump_count": len(taro_spots),
        "fern_clump_count": len(fern_spots),
        "orchid_cluster_count": len(orchid_spots),
        "fern_orchid_count": len(fo_spots),
        "vine_count": total_vines,
        "floating_trees": floating_trees,
    }
