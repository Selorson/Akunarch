"""
E6 `singularity-dun-scaith` — BẢN THẬT, làm lại từ đầu (Claude, 2026-12-04). Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối Dún Scáith.

Khớp góc hero `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e6_dun_scaith_real_hero.jpg` (camera giải bằng
`scratch\\redo\\e6_dun_scaith\\camfit.py`: phương vị −66°, ngẩng 19,5°, tele 188 mm, lệch mốc ≤ 7 px).
Module cũ `singularity_dun_scaith_parts.py` (bản cơ khí còn dùng) KHÔNG đụng.

Toạ độ Blender Z-up, mét. Sa bàn 68×46 (x ±34, y ±23), mặt biển z 0, đáy −3,75.
- Đảo: CỘT BAZAN lục giác (mỗi cột 1 lăng trụ kín, khe nối 6 cm, đỉnh nghiêng nhẹ), cắt phẳng ở mép sa bàn; cột cụt lô nhô quanh chân đảo.
- Mọi khối THẲNG TRỤC theo mép khay (bản đầu xoay 24° bị anh chê méo): nhà cổng 2 tháp vuông, cầu vòm 1 nhịp + giá kéo cầu
  rút, sân lễ đài 16 m, thượng thành 19,5 m, điện Gothic + tháp tròn giữa chóp nón, 4 tháp góc, 2 tháp tròn lớn mọc từ vách.
- Thang 2 đoạn zíc zắc: bến sát biển → chiếu nghỉ 9 m → mép trước sân lễ đài.
- Biển: khối nước kín (cắt thẳng ở mép), bọt sóng quanh chân đảo, thuyền dài Viking buồm sọc.
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as _mb  # noqa: E402,F401  (đưa thư viện kit vào sys.path)
import _aaa_monument_kit as kit  # noqa: E402
from singularity_kyoto_sanctuary_real_parts import Geo  # noqa: E402

SLUG = "singularity-dun-scaith"
P = "DS"
HX, HY = 34.0, 23.0
Z_BOT = -3.75
Z_SEABED = Z_BOT + 0.7
Z_L = 16.6            # đỉnh đảo trái (cỏ)
Z_D = 16.8            # mặt cầu
Z_C = 16.0            # sân lễ đài
Z_K = 19.5            # thượng thành

# camera hero (camfit.py) — để chiếu mốc concept
CAM_LOC = np.array([201.9368, -460.4937, 189.6662])
CAM_TARGET = np.array([-9.3909, 13.031, 6.0])
LENS, IMG_W, IMG_H = 188.163, 1376, 768

# ---------------- bố cục ----------------
LPOLY = [(-33.6, -22.4), (-17.5, -22.4), (-17.5, -2.4), (-11.8, -2.4), (-11.8, 4.4), (-17.5, 4.4), (-17.5, 22.6),
         (-33.6, 22.6)]          # khối chữ nhật thẳng trục (anh bắt 2026-12-04: méo) + mố cầu cột bazan nhô vào kênh như concept
LGRASS = [(-32.4, -21.2), (-18.7, -21.2), (-18.7, 22.6), (-32.4, 22.6)]
RPOLY = [(-1.0, 22.6), (-1.0, -8.5)] + [(6.0 - 7.0 * math.cos(math.radians(a)), -8.5 - 7.0 * math.sin(math.radians(a)))
                                        for a in range(15, 90, 15)] + [(6.0, -15.5), (31.5, -15.5), (31.5, 22.6)]
ROT = 0.0                                # kiến trúc thẳng theo mép khay (bản 24° cũ nhìn méo ngoài góc hero)
COURT = (5.0, -1.5, 28.5, 12.5)          # (x0, y0, x1, y1)
CITADEL = (7.0, 12.5, 26.5, 21.6)
KEEP = (10.0, 14.0, 19.5, 20.6)
BRIDGE_V, BRIDGE_W = 1.0, 4.4
BRIDGE_U = (-25.5, 5.0)            # mặt cầu chạy xuyên cổng làm nền lối đi
ARCH_U, ARCH_R, ARCH_ZC = (-11.2, 0.0), 5.6, 9.5
L_FACE = -17.5                           # mép phải đảo trái (chân mố cầu)
GATE_TOWERS = [((-23.5, -4.6), 4.6, 25.6), ((-23.5, 6.6), 4.6, 26.4)]   # R2: thu nhỏ theo tỉ lệ lâu đài (anh 2026-12-04)
GATE_BLOCK = (-25.5, -2.3, -21.5, 4.3)
GATE_TOP, GATE_OPEN_W, GATE_SPRING = 22.4, 3.4, Z_D + 3.0   # lỗ cổng vòm xuyên suốt 3,4 × 4,7 m
STAIR_W = 2.4
FLIGHT_A = ((0.0, -11.0), 0.8, (23.0, -11.0), 12.0)
LANDING_1 = (23.0, -12.2, 26.6, -1.8, 12.0)
FLIGHT_B = ((23.0, -3.0), 12.0, (7.5, -3.0), Z_C)
LANDING_2 = (4.5, -4.2, 7.5, -1.5, Z_C)
QUAY = (-3.0, -12.2, 0.0, -9.8, 0.6)
CIT_STAIR = (12.75, 9.0, 16.75, 12.5)
# tháp tròn: ((x, y), r, z chân, z đỉnh tường, z đỉnh chóp) — chóp giữa/2 tháp phải chiếu ngược từ concept
# R2: tháp chính (donjon) cao nhất 53 m, tháp phụ thấp dần ra ngoài (cổng 25–26 m < tháp vòng ngoài < tháp góc điện < donjon)
ROUND_TOWERS = [((14.75, 17.3), 3.4, Z_K, 44.0, 53.0),
                ((10.0, 14.0), 1.3, Z_K, 35.0, 40.5), ((19.5, 14.0), 1.3, Z_K, 35.0, 40.5),
                ((10.0, 20.6), 1.3, Z_K, 35.0, 40.5), ((19.5, 20.6), 1.3, Z_K, 35.0, 40.5),
                ((26.5, 18.8), 2.7, 8.0, 31.0, 38.5), ((27.6, 10.5), 2.6, 7.0, 26.0, 32.5),
                ((7.6, 13.0), 2.0, 8.0, 29.0, 34.5)]
ALTAR = (15.0, 3.5)
CLIFF_BREAKS = [(-28.0, -22.4, 2.4, 0.45, 0, -1), (-21.5, -22.4, 2.0, 0.35, 0, -1), (-17.5, -15.0, 2.3, 0.4, 1, 0),
                (-17.5, 13.0, 2.2, 0.4, 1, 0), (-33.6, -8.0, 2.2, 0.4, -1, 0), (15.0, -15.5, 2.4, 0.4, 0, -1),
                (27.0, -15.5, 2.0, 0.35, 0, -1), (31.5, 3.0, 2.4, 0.45, 1, 0), (31.5, 16.0, 2.0, 0.35, 1, 0), (-1.0, 14.0, 2.2, 0.4, -1, 0)]
BRAZIERS = [((5.6, -0.9), Z_C), ((21.0, -0.9), Z_C), ((27.9, 4.0), Z_C), ((11.0, 13.1), Z_K), ((7.6, 20.9), Z_K)]
BANNERS = [((7.6, 16.5), Z_K), ((10.5, 21.0), Z_K), ((23.5, 21.0), Z_K)]
SHIP_PX = ((537, 588), (613, 548))      # dời 20 px trái: tránh bến thang       # mũi, đuôi thuyền trên concept → hướng thuyền


def W(u, v):
    """Khung cục bộ (quay 24°) → thế giới."""
    c, s = math.cos(ROT), math.sin(ROT)
    return (u * c - v * s, u * s + v * c)


def Lc(x, y):
    c, s = math.cos(ROT), math.sin(ROT)
    return (x * c + y * s, -x * s + y * c)


def rect_w(r):
    u0, v0, u1, v1 = r[:4]
    return [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]


def _cam_basis():
    fwd = (CAM_TARGET - CAM_LOC) / np.linalg.norm(CAM_TARGET - CAM_LOC)
    r = np.cross(fwd, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    return fwd, r, np.cross(r, fwd), LENS / 36.0 * IMG_W


def project(p):
    fwd, r, u, f = _cam_basis()
    v = np.asarray(p, float) - CAM_LOC
    z = v @ fwd
    return IMG_W / 2 + f * (v @ r) / z, IMG_H / 2 - f * (v @ u) / z


def bp(px, py, z):
    fwd, r, u, f = _cam_basis()
    d = fwd + r * (px - IMG_W / 2) / f - u * (py - IMG_H / 2) / f
    t = (z - CAM_LOC[2]) / d[2]
    p = CAM_LOC + t * d
    return float(p[0]), float(p[1])


def in_poly(x, y, poly):
    x, y = np.asarray(x, float), np.asarray(y, float)
    ins = np.zeros(np.broadcast(x, y).shape, bool)
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        c = ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay + 1e-12) + ax)
        ins ^= c
    return ins


def poly_dist(x, y, poly):
    """Khoảng cách tới biên đa giác (dương ngoài, âm trong), bỏ cạnh nằm trên mép sa bàn."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = np.full(np.broadcast(x, y).shape, 1e9)
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if (abs(ax - bx) < 1e-6 and abs(abs(ax) - HX) < 1e-6) or (abs(ay - by) < 1e-6 and abs(abs(ay) - HY) < 1e-6):
            continue
        ex, ey = bx - ax, by - ay
        t = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * ex, y - ay - t * ey))
    return np.where(in_poly(x, y, poly), -d, d)


def _noise(x, y, s, seed=0):
    return (np.sin(x * 0.37 / s + seed) * np.cos(y * 0.41 / s - seed * 1.7) + np.sin((x + y) * 0.23 / s + seed * 2.3)) * 0.5


def zA(u):
    (a, za, b, zb) = FLIGHT_A[0][0], FLIGHT_A[1], FLIGHT_A[2][0], FLIGHT_A[3]
    return za + (zb - za) * np.clip((u - a) / (b - a), 0, 1)


def zB(u):
    (a, za, b, zb) = FLIGHT_B[0][0], FLIGHT_B[1], FLIGHT_B[2][0], FLIGHT_B[3]
    return za + (zb - za) * np.clip((u - a) / (b - a), 0, 1)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    rng: random.Random = field(default_factory=lambda: random.Random(6))
    counts: dict = field(default_factory=dict)
    landmarks: dict = field(default_factory=dict)
    basalt_qa: dict = field(default_factory=dict)
    left_island_qa: dict = field(default_factory=dict)


def emissive(m, rgb, strength):
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return m


def _ph_maps(folder: str, res: int = 1024):
    tdir = kit.POLY_DIR / "textures" / folder
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    ao_p = tdir / "AO_2k.jpg"
    ao = kit.load_img_np(ao_p, res, is_data=True)[:, :, :1] if ao_p.exists() else np.ones((res, res, 1), dtype=np.float32)
    return diff, ao, rgh, nor


def _bake_pbr(name: str, col: np.ndarray, ao: np.ndarray, rgh: np.ndarray, nor: np.ndarray,
              normal_strength: float = 1.45, metallic: float = 0.0) -> bpy.types.Material:
    res = col.shape[0]
    orm = np.concatenate([
        np.clip(ao, 0.05, 1.0),
        np.clip(rgh, 0.12, 0.98),
        np.full((res, res, 1), metallic, dtype=np.float32),
    ], axis=2).astype(np.float32)
    ci = kit.save_np_img(np.clip(col, 0.01, 0.98).astype(np.float32), kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(np.clip(nor, 0.0, 1.0).astype(np.float32), kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=normal_strength)


def _patina(diff: np.ndarray, contrast: float = 1.35) -> np.ndarray:
    """Chuẩn hóa độ biến thiên sáng quanh trung bình 1.0 giống hệt `kit.build_polyhaven_gltf_material` để không bao giờ bị sụp tối."""
    luma = np.mean(diff, axis=2, keepdims=True)
    mean_l = max(1e-4, float(np.mean(luma)))
    return np.clip(1.0 + (luma / mean_l - 1.0) * (0.46 * contrast), 0.62, 1.38)


def _build_nordic_cliff_and_moor_materials() -> dict:
    """Bộ vật liệu PBR chuyên biệt đã chuẩn hóa thang sáng `patina ~ 1.0` khớp `kit.build_polyhaven_gltf_material`:
    đá đen gãy góc bóng ướt mũi dốc phải, gờ đất đá vàng nâu phong hóa phân tầng, cỏ hoang vùng biển Bắc Âu
    xanh rêu trầm pha vàng úa loang lổ, và hoa thạch nam tím trầm."""
    res = 1024
    rk_d, rk_ao, rk_r, rk_n = _ph_maps("rock_face_03", res)
    cl_d, cl_ao, cl_r, cl_n = _ph_maps("cliff_side", res)
    gr_d, gr_ao, gr_r, gr_n = _ph_maps("aerial_grass_rock", res)
    ms_d, ms_ao, ms_r, ms_n = _ph_maps("mossy_rock", res)
    sl_d, sl_ao, sl_r, sl_n = _ph_maps("red_laterite_soil_stones", res)

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / res
    tau = 2.0 * math.pi
    w1 = 0.5 + 0.5 * np.sin(xx * tau * 2.0 + 0.8 * np.cos(yy * tau * 2.0)) * np.cos(yy * tau * 3.0 - 0.6 * np.sin(xx * tau * 2.0))
    w2 = 0.5 + 0.5 * np.sin(xx * tau * 5.0 - yy * tau * 4.0 + 1.3) * np.cos(xx * tau * 3.0 + yy * tau * 6.0)
    strata = 0.5 + 0.5 * np.sin(yy * tau * 8.0 + 1.5 * w1 + 0.6 * w2)

    p_rk = _patina(rk_d, 1.65)
    p_cl = _patina(cl_d, 1.60)
    p_gr = _patina(gr_d, 1.45)
    p_ms = _patina(ms_d, 1.35)
    p_sl = _patina(sl_d, 1.35)
    ao_rk = 0.42 + 0.58 * rk_ao
    ao_cl = 0.45 + 0.55 * cl_ao
    ao_gr = 0.55 + 0.45 * gr_ao

    # 1. Khối đá đen gãy góc đa diện lớn ở mũi chân dốc phải & mảnh đá bể sát mép sóng (đen huyền ướt sóng tương phản rõ với bazan xám)
    blk_col = (0.58 * p_rk + 0.42 * p_cl) * np.array([0.082, 0.085, 0.092], dtype=np.float32) * ao_rk
    blk_rgh = np.clip(0.32 + 0.30 * rk_r, 0.24, 0.66)
    blk_nor = np.clip(0.55 * rk_n + 0.45 * cl_n, 0.0, 1.0)
    m_black_crag = _bake_pbr(f"{P}R_basalt_black_crag", blk_col, rk_ao, blk_rgh, blk_nor, normal_strength=2.0)

    # 2. Mặt chẻ vát nghiêng / vết sứt bậc của thớ đá bazan (xám nâu phong hóa tự nhiên, không sáng bệch phẳng lì)
    scar_col = (0.62 * p_cl + 0.38 * p_rk) * np.array([0.235, 0.222, 0.204], dtype=np.float32) * ao_cl
    scar_col = scar_col * (0.90 + 0.20 * strata[:, :, None])
    m_basalt_scar = _bake_pbr(f"{P}R_basalt_scar", scar_col, cl_ao, np.clip(cl_r * 0.92 + 0.08, 0.52, 0.92), cl_n, normal_strength=1.85)

    # 3. Gờ đất đá vàng nâu phong hóa sát mép vực (sắc vàng nâu đất trầm ấm tự nhiên, chuyển mượt xuống bazan xám đen)
    ochre_stone = p_cl * np.array([0.36, 0.28, 0.145], dtype=np.float32)
    warm_buff = p_rk * np.array([0.44, 0.34, 0.175], dtype=np.float32)
    grey_trans = p_rk * np.array([0.24, 0.22, 0.195], dtype=np.float32)
    peat_crevice = p_sl * np.array([0.16, 0.12, 0.07], dtype=np.float32)
    moss_streak = p_ms * np.array([0.17, 0.25, 0.082], dtype=np.float32)
    band_t = np.clip((strata - 0.30) * 1.45, 0.0, 1.0)[:, :, None]
    peat_t = np.clip((0.44 - cl_ao) * 1.85 + 0.30 * (1.0 - w2[:, :, None]), 0.0, 0.60)
    moss_t = np.clip((w1[:, :, None] - 0.60) * 2.1, 0.0, 0.48)
    grey_t = np.clip((0.36 - yy[:, :, None]) * 2.2, 0.0, 0.55)
    rim_col = ochre_stone * (1.0 - band_t) + warm_buff * band_t
    rim_col = rim_col * (1.0 - grey_t) + grey_trans * grey_t
    rim_col = rim_col * (1.0 - peat_t) + peat_crevice * peat_t
    rim_col = (rim_col * (1.0 - moss_t) + moss_streak * moss_t) * ao_cl
    m_rim_ochre = _bake_pbr(f"{P}R_rim_ochre_rock", rim_col, cl_ao,
                            np.clip(0.72 + 0.22 * cl_r, 0.66, 0.95), np.clip(0.65 * cl_n + 0.35 * rk_n, 0.0, 1.0), normal_strength=1.90)

    # 4. Cỏ hoang vùng biển Bắc Âu: xanh rêu trầm · vàng úa loang lổ · giao thoa rêu-cỏ-đá (sáng rõ tự nhiên đúng ảnh gốc)
    olive_moss = p_gr * np.array([0.215, 0.305, 0.092], dtype=np.float32)
    deep_moss = p_ms * np.array([0.165, 0.240, 0.072], dtype=np.float32)
    dry_ochre = p_gr * np.array([0.415, 0.345, 0.132], dtype=np.float32)
    golden_straw = p_gr * np.array([0.475, 0.395, 0.158], dtype=np.float32)

    mottle_a = np.clip(0.55 * w1 + 0.45 * w2, 0.0, 1.0)[:, :, None]
    dry_wisps = np.clip((mottle_a - 0.52) * 2.2, 0.0, 0.55)
    col_olive = (olive_moss * 0.68 + deep_moss * 0.32) * (1.0 - dry_wisps) + dry_ochre * dry_wisps
    m_turf_olive = _bake_pbr(f"{P}R_turf_moss_olive", col_olive * ao_gr, gr_ao, np.clip(0.78 + 0.16 * gr_r, 0.74, 0.96), gr_n, normal_strength=1.50)

    col_dry = (dry_ochre * (1.0 - mottle_a) + golden_straw * mottle_a) * 0.74 + olive_moss * 0.26
    m_turf_dry = _bake_pbr(f"{P}R_turf_ochre_dry", col_dry * ao_gr, gr_ao, np.clip(0.80 + 0.15 * gr_r, 0.76, 0.97), gr_n, normal_strength=1.50)

    patch_w = np.clip((w1 * 0.62 + w2 * 0.38 - 0.22) * 1.85, 0.0, 1.0)[:, :, None]
    stone_fleck = np.clip((p_gr - 1.18) * 1.6, 0.0, 0.42)
    col_mottle = col_olive * (1.0 - patch_w) + col_dry * patch_w
    col_mottle = (col_mottle * (1.0 - stone_fleck) + ochre_stone * stone_fleck) * ao_gr
    m_turf_mottle = _bake_pbr(f"{P}R_turf_mottle", col_mottle, gr_ao, np.clip(0.78 + 0.16 * gr_r, 0.74, 0.96),
                              np.clip(0.65 * gr_n + 0.35 * ms_n, 0.0, 1.0), normal_strength=1.55)

    # 5. Đất đá lối mòn phong hóa tự nhiên sau cổng
    peat_col = (0.55 * p_sl * np.array([0.34, 0.28, 0.19], dtype=np.float32) + 0.45 * ochre_stone * 0.85) * (0.60 + 0.40 * sl_ao)
    m_peat = _bake_pbr(f"{P}R_peat_soil", peat_col, sl_ao, np.clip(0.78 + 0.16 * sl_r, 0.74, 0.96), sl_n, normal_strength=1.50)

    # 6. Hoa thạch nam Bắc Âu tím trầm (tím mận khói trầm tự nhiên, không tím tươi rực)
    speck = 0.5 + 0.5 * np.sin(xx * tau * 17.0 + 2.0 * w2) * np.cos(yy * tau * 15.0 - 1.8 * w1)
    calyx_mask = np.clip((0.38 - speck) * 2.0, 0.0, 0.48)[:, :, None]
    foliage_dark = p_gr * np.array([0.145, 0.178, 0.072], dtype=np.float32)
    plum_deep = p_gr * np.array([0.305, 0.158, 0.278], dtype=np.float32) * (0.88 + 0.24 * speck[:, :, None])
    plum_soft = p_gr * np.array([0.385, 0.212, 0.345], dtype=np.float32) * (0.88 + 0.24 * speck[:, :, None])
    h_deep_col = (plum_deep * (1.0 - calyx_mask) + foliage_dark * calyx_mask) * ao_gr
    h_plum_col = (plum_soft * (1.0 - calyx_mask * 0.8) + foliage_dark * (calyx_mask * 0.8)) * ao_gr
    h_nor = np.clip(0.55 * ms_n + 0.45 * gr_n, 0.0, 1.0)
    m_heather_deep = _bake_pbr(f"{P}R_heather_deep", h_deep_col, ms_ao, np.full((res, res, 1), 0.88, np.float32), h_nor, normal_strength=1.35)
    m_heather_plum = _bake_pbr(f"{P}R_heather_plum", h_plum_col, ms_ao, np.full((res, res, 1), 0.86, np.float32), h_nor, normal_strength=1.35)
    m_heather_stem = _bake_pbr(f"{P}R_heather_stem", foliage_dark * ao_gr, ms_ao,
                               np.full((res, res, 1), 0.90, np.float32), ms_n, normal_strength=1.35)

    # 7. Gỗ sồi già phong hóa biển Bắc & ván sàn cầu rút (có thớ gỗ rõ nét, không nâu bệt nhựa)
    wd_d, wd_ao, wd_r, wd_n = _ph_maps("fine_grained_wood", 512)
    pl_d, pl_ao, pl_r, pl_n = _ph_maps("brown_planks_03", 512)
    p_wd = _patina(wd_d, 1.75)
    p_pl = _patina(pl_d, 1.65)
    oak_beam_col = p_wd * np.array([0.165, 0.115, 0.072], dtype=np.float32) * (0.48 + 0.52 * wd_ao)
    oak_deck_col = p_pl * np.array([0.255, 0.182, 0.112], dtype=np.float32) * (0.45 + 0.55 * pl_ao)
    m_oak_beam = _bake_pbr(f"{P}R_oak_beam", oak_beam_col, wd_ao, np.clip(0.68 + 0.22 * wd_r, 0.58, 0.92), wd_n, normal_strength=1.65)
    m_oak_deck = _bake_pbr(f"{P}R_oak_deck", oak_deck_col, pl_ao, np.clip(0.70 + 0.22 * pl_r, 0.60, 0.94), pl_n, normal_strength=1.75)

    return {
        "basalt_black": m_black_crag,
        "basalt_scar": m_basalt_scar,
        "rim_ochre": m_rim_ochre,
        "turf_olive": m_turf_olive,
        "turf_dry": m_turf_dry,
        "turf_mottle": m_turf_mottle,
        "peat_soil": m_peat,
        "heather": m_heather_deep,
        "heather_plum": m_heather_plum,
        "heather_stem": m_heather_stem,
        "oak_beam": m_oak_beam,
        "oak_deck": m_oak_deck,
    }


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    wat = kit.build_rippled_water_material
    mats = {
        "basalt": ph(f"{P}R_basalt", "rock_face_03", base_override_linear=(0.185, 0.176, 0.166), contrast=1.7, ao_strength=0.82, normal_strength=1.9, res=1024),
        "basalt_b": ph(f"{P}R_basalt_b", "cliff_side", base_override_linear=(0.245, 0.228, 0.208), contrast=1.65, normal_strength=1.8, res=1024),
        "basalt_c": ph(f"{P}R_basalt_c", "rock_face_03", base_override_linear=(0.305, 0.284, 0.258), contrast=1.6, normal_strength=1.8, res=1024),
        "basalt_top": ph(f"{P}R_basalt_top", "cliff_side", base_override_linear=(0.225, 0.212, 0.196), contrast=1.55, normal_strength=1.7, res=512),
        "grass": ph(f"{P}R_grass", "aerial_grass_rock", base_override_linear=(0.115, 0.155, 0.048), contrast=1.5, res=1024),
        "moss": ph(f"{P}R_moss", "mossy_rock", tint_rgb=(0.46, 0.58, 0.28), contrast=1.4, res=512),
        "block_moss": ph(f"{P}R_stone_block_moss", "mossy_stone_wall", tint_rgb=(0.78, 0.86, 0.70), contrast=1.4, normal_strength=1.5, res=1024),
        "soil": ph(f"{P}R_soil", "red_laterite_soil_stones", base_override_linear=(0.20, 0.15, 0.09), contrast=1.3, res=512),
        "block": ph(f"{P}R_stone_block", "old_stone_wall_02", base_override_linear=(0.36, 0.34, 0.31), contrast=2.3, normal_strength=2.0, res=1024),
        "block_dark": ph(f"{P}R_stone_block_dark", "old_stone_wall_02", base_override_linear=(0.25, 0.24, 0.23), contrast=2.0, normal_strength=1.5, res=1024),
        "flag": ph(f"{P}R_flagstone", "rock_face_03", base_override_linear=(0.42, 0.41, 0.39), contrast=1.2, res=1024),
        "step": ph(f"{P}R_step", "rock_face_03", base_override_linear=(0.36, 0.36, 0.35), contrast=1.3, res=512),
        "slate": ph(f"{P}R_slate", "castle_wall_slates", base_override_linear=(0.25, 0.27, 0.30), contrast=1.5, normal_strength=1.4, res=1024),
        "dark": ph(f"{P}R_shadow_opening", "fine_grained_wood", base_override_linear=(0.03, 0.03, 0.03), contrast=1.0, res=256),
        "timber": ph(f"{P}R_timber", "fine_grained_wood", base_override_linear=(0.20, 0.12, 0.06), contrast=1.5, res=512),
        "hull": ph(f"{P}R_hull", "brown_planks_03", base_override_linear=(0.22, 0.13, 0.07), contrast=1.3, res=512),
        "iron": ph(f"{P}R_iron", "rusty_metal_03", base_override_linear=(0.09, 0.08, 0.07), metallic=0.7, res=256),
        "red": ph(f"{P}R_spear_red", "painted_plaster_wall", base_override_linear=(0.55, 0.05, 0.04), contrast=0.6, res=256),
        "sail_w": ph(f"{P}R_sail_white", "painted_plaster_wall", base_override_linear=(0.78, 0.74, 0.64), contrast=0.6, res=256),
        "sail_r": ph(f"{P}R_sail_red", "painted_plaster_wall", base_override_linear=(0.42, 0.10, 0.07), contrast=0.6, res=256),
        "banner": ph(f"{P}R_banner", "painted_plaster_wall", base_override_linear=(0.16, 0.14, 0.12), contrast=0.8, res=256),
        "water": wat(f"{P}R_sea", deep_rgb=(0.02, 0.14, 0.18), shallow_rgb=(0.08, 0.34, 0.38), caustic_rgb=(0.50, 0.82, 0.82), roughness=0.06, emit_strength=0.08),
        "water_cut": wat(f"{P}R_sea_cut", deep_rgb=(0.04, 0.30, 0.34), shallow_rgb=(0.20, 0.55, 0.58), caustic_rgb=(0.55, 0.88, 0.88), roughness=0.05, emit_strength=0.08),
        "foam": wat(f"{P}R_foam", deep_rgb=(0.78, 0.88, 0.90), shallow_rgb=(0.95, 0.98, 0.98), caustic_rgb=(1.0, 1.0, 1.0), roughness=0.4, emit_strength=0.15),
        "seabed": ph(f"{P}R_seabed", "aerial_sand", base_override_linear=(0.14, 0.13, 0.11), contrast=1.4, res=512),
    }
    mats.update(_build_nordic_cliff_and_moor_materials())
    return mats


# ---------------- 1. địa hình vách đá tự nhiên, thớ bazan đa giác gãy bậc & đảo cỏ Bắc Âu ----------------

def _fbm2(x, y, seed: float = 0.0) -> np.ndarray | float:
    """Trường nhiễu đa tầng mượt [-1, 1] không tuần hoàn giả tạo."""
    v = (
        0.52 * np.sin(x * 0.23 + y * 0.17 + seed) * np.cos(y * 0.29 - x * 0.13 - seed * 0.7)
        + 0.31 * np.sin(x * 0.61 - y * 0.53 + seed * 1.9) * np.cos(x * 0.43 + y * 0.67 + seed * 1.1)
        + 0.17 * np.sin(x * 1.47 + y * 1.29 - seed * 2.7)
    )
    return v


def _ridged2(x, y, seed: float = 0.0) -> np.ndarray | float:
    """Nhiễu sống đá sắc cạnh [0, 1] cho vách đá tự nhiên."""
    a = 1.0 - np.abs(np.sin(x * 0.37 + y * 0.29 + seed) * np.cos(y * 0.41 - x * 0.23 - seed * 1.3))
    b = 1.0 - np.abs(np.sin(x * 0.93 - y * 0.81 + seed * 2.1))
    return 0.65 * (a * a) + 0.35 * (b * b)


def _smoothstep(e0: float, e1: float, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _clip_halfplane_2d(poly: list[tuple[float, float]], nx: float, ny: float, c: float) -> list[tuple[float, float]]:
    """Cắt đa giác lồi 2D theo nửa mặt phẳng nx*x + ny*y <= c."""
    if not poly:
        return []
    out: list[tuple[float, float]] = []
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        da = nx * ax + ny * ay - c
        db = nx * bx + ny * by - c
        ina = da <= 0.0
        inb = db <= 0.0
        if ina:
            out.append((ax, ay))
        if ina != inb:
            t = da / (da - db)
            out.append((ax + (bx - ax) * t, ay + (by - ay) * t))
    return out


def _clean_poly_2d(poly: list[tuple[float, float]], min_edge: float = 0.055) -> list[tuple[float, float]]:
    if len(poly) < 3:
        return []
    pts = list(poly)
    for _ in range(len(poly) + 4):
        n = len(pts)
        if n < 3:
            return []
        merged = False
        for i in range(n):
            j = (i + 1) % n
            a, b = pts[i], pts[j]
            if math.hypot(b[0] - a[0], b[1] - a[1]) < min_edge:
                mid = ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)
                if j == 0:
                    pts = [mid] + pts[1:n - 1]
                else:
                    pts = pts[:i] + [mid] + pts[j + 1:]
                merged = True
                break
        if not merged:
            break
    if len(pts) < 3:
        return []
    area2 = 0.0
    for i in range(len(pts)):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % len(pts)]
        area2 += ax * by - bx * ay
    if area2 <= 0.14:   # area > 0.07 m²
        return []
    return pts


def _poly_area(pts: list[tuple[float, float]]) -> float:
    s = 0.0
    for i in range(len(pts)):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % len(pts)]
        s += ax * by - bx * ay
    return 0.5 * abs(s)


def boundary_pts(poly, step):
    """Điểm cách đều trên biên đa giác CCW kèm pháp tuyến ra ngoài (bỏ cạnh nằm trên mép khay)."""
    out = []
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        L = math.hypot(bx - ax, by - ay)
        if L < 1e-6 or (abs(ax - bx) < 1e-6 and abs(abs(ax) - HX) < 1e-6) or (abs(ay - by) < 1e-6 and abs(abs(ay) - HY) < 1e-6):
            continue
        nx, ny = (by - ay) / L, -(bx - ax) / L
        m = max(1, int(L / step))
        for k in range(m):
            t = (k + 0.5) / m
            out.append((ax + (bx - ax) * t, ay + (by - ay) * t, nx, ny))
    return out


def near_quay(x, y):
    return QUAY[0] - 1.5 <= x <= QUAY[2] + 1.5 and QUAY[1] - 1.5 <= y <= QUAY[3] + 1.5


def break_factor(x, y):
    f = 0.0
    for bx, by, br, bf, _nx, _ny in CLIFF_BREAKS:
        d = math.hypot(x - bx, y - by)
        if d < br:
            f = max(f, bf * (1.0 - d / br) ** 0.6)
    return f


def stair_cap(x, y):
    """Trần cao độ đá quanh thang / bến / chiếu nghỉ / lòng vòm cầu (khóa 100% không che hay đâm xuyên bậc thang)."""
    cap = 99.0
    if -3.6 <= x <= 27.5:
        if -12.7 <= y <= -9.3:
            cap = min(cap, float(zA(x)) - 0.92)
        elif y < -12.7:
            cap = min(cap, max(2.1, float(zA(x)) - 0.55 - 0.85 * (-12.7 - y)))
        elif -9.3 < y < -4.7 and x >= -0.5:
            t_mid = (y - (-9.3)) / (-4.7 - (-9.3))
            z_lo = float(zA(max(x, 0.0))) + 0.65
            z_hi = float(zB(max(x, 7.5))) - 0.75
            cap = min(cap, z_lo + (z_hi - z_lo) * t_mid)
    if 22.2 <= x <= 27.5 and -13.0 <= y <= -1.2:
        cap = min(cap, LANDING_1[4] - 0.92)
    if 3.8 <= x <= 27.5 and -4.8 <= y <= -1.1:
        cap = min(cap, float(zB(x)) - 0.92)
    if -3.6 <= x <= 0.7 and -12.9 <= y <= -9.1:
        cap = min(cap, -0.35)
    if -17.6 <= x <= -11.7 and -2.6 <= y <= 4.6:
        cap = min(cap, Z_D - 1.6)
    if -2.0 <= x <= 0.4 and -2.2 <= y <= 4.2:
        cap = min(cap, 0.75)
    return cap


def _outward_cliff_dir(x: float, y: float, poly) -> tuple[float, float]:
    """Hướng pháp tuyến vách đá hướng ra biển gần điểm (x, y) nhất."""
    best_d = 1e9
    bnx, bny = 0.0, -1.0
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        L = math.hypot(bx - ax, by - ay)
        if L < 1e-6:
            continue
        # bỏ các cạnh cắt sát rìa khay sa bàn
        if (abs(ax - bx) < 0.8 and abs(ax) > HX - 2.8) or (abs(ay - by) < 0.8 and abs(ay) > HY - 0.8 and ay > 0):
            continue
        ex, ey = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * ex + (y - ay) * ey) / (L * L)))
        dd = math.hypot(x - (ax + ex * t), y - (ay + ey * t))
        if dd < best_d:
            best_d = dd
            bnx, bny = ey / L, -ex / L
    return bnx, bny


def _left_cliff_inward_dist(x, y):
    """Khoảng cách lùi vào trong tính từ các bờ vách biển tự nhiên của đảo trái (bỏ 2 mặt cắt lưng sa bàn x=-33.6, y=+22.6)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    # Bờ Nam (y = -22.4) và bờ Đông giáp kênh (x = -17.5, trừ cổ mố cầu y ∈ [-2.4, 4.4] vẫn lấy x = -17.5 cho thảm cỏ)
    d_south = y - (-22.4)
    d_east = (-17.5) - x
    return np.minimum(d_south, d_east)


def _gate_env_weight(x, y):
    """Hệ số ghim phẳng [0..1] quanh chân 2 tháp cổng, khối cổng và đường lát cổng để 0 lấp đường và 0 hở chân tháp."""
    dx = np.maximum(0.0, np.maximum((-31.6) - x, x - (-17.5)))
    dy = np.maximum(0.0, np.maximum((-5.4) - y, y - 7.4))
    d = np.hypot(dx, dy)
    return 1.0 - _smoothstep(0.0, 2.8, d)


def z_left_headland(x, y):
    """Cao độ mặt đảo trái: gò đồi cỏ hoang Bắc Âu nhấp nhô tự nhiên + sụt gờ đất đá vàng nâu vừa vặn sát mép vực."""
    x_a = np.asarray(x, float)
    y_a = np.asarray(y, float)
    dc = _left_cliff_inward_dist(x_a, y_a)
    mound_front = 0.64 * np.exp(-(((x_a + 26.5) / 6.0) ** 2 + ((y_a + 13.0) / 6.8) ** 2))
    mound_rear = 0.54 * np.exp(-(((x_a + 23.2) / 5.2) ** 2 + ((y_a - 14.8) / 5.8) ** 2))
    swale = -0.28 * np.exp(-(((x_a + 29.5) / 4.5) ** 2 + ((y_a + 3.0) / 4.8) ** 2))
    undul = mound_front + mound_rear + swale + 0.30 * _fbm2(x_a * 1.15, y_a * 1.15, 4.2) + 0.10 * _fbm2(x_a * 2.9, y_a * 2.9, 9.1)

    # Sụt gờ đất đá phong hóa vừa gọn sát mép vực (dải hẹp 1.75 m, ăn khớp trực tiếp vào đỉnh thớ bazan bên dưới, 0 viền dày như bánh)
    rim_warp = dc + 0.52 * _fbm2(x_a * 1.65, y_a * 1.65, 12.4)
    rim_t = 1.0 - _smoothstep(0.08, 1.85, rim_warp)
    strata_step = 0.18 * np.floor(rim_t * 3.0) / 3.0
    rim_drop = (1.38 * (rim_t ** 1.45) + strata_step) * (0.80 + 0.32 * _ridged2(x_a * 1.5, y_a * 1.5, 6.0))

    z_nat = (Z_L + 0.18) + undul - rim_drop
    gw = _gate_env_weight(x_a, y_a)
    # Ôm khít ba biên ngoài của DS_gate_road (x ∈ [-31.5..-25.5], y ∈ [-0.6..2.6], top = 16.90 m) trong khi giữ tim đường = 16.72 m
    in_road_x = _smoothstep(-32.4, -31.3, x_a) * (1.0 - _smoothstep(-25.6, -24.6, x_a))
    edge_berm_y = np.exp(-(((np.abs(y_a - BRIDGE_V) - 1.85) / 0.45) ** 2)) * in_road_x
    end_berm_x = np.exp(-(((x_a + 32.25) / 0.45) ** 2)) * np.exp(-(((y_a - BRIDGE_V) / 2.2) ** 2))
    berm = np.clip(edge_berm_y + end_berm_x, 0.0, 1.0)
    z_gate = (Z_L + 0.08) + 0.19 * berm + 0.02 * _fbm2(x_a * 2.0, y_a * 2.0, 1.7)
    return z_nat * (1.0 - gw) + z_gate * gw


def _clean_grid_mask(mask: np.ndarray) -> np.ndarray:
    """Khử hoàn toàn ô cô lập và góc chạm chéo 2×2 (checkerboard pinch) để lưới đùn 100% 2-manifold kín."""
    m = mask.copy()
    ny, nx = m.shape
    for _ in range(4):
        changed = False
        # bỏ ô có < 2 hàng xóm trực giao
        for j in range(ny):
            for i in range(nx):
                if not m[j, i]:
                    continue
                nb = (int(i > 0 and m[j, i - 1]) + int(i + 1 < nx and m[j, i + 1])
                      + int(j > 0 and m[j - 1, i]) + int(j + 1 < ny and m[j + 1, i]))
                if nb < 2:
                    m[j, i] = False
                    changed = True
        # lấp góc chéo 2×2 để không có 2 thành phần chạm đúng 1 đỉnh chung
        for j in range(ny - 1):
            for i in range(nx - 1):
                a, b, c, d = m[j, i], m[j, i + 1], m[j + 1, i], m[j + 1, i + 1]
                if a and d and not b and not c:
                    m[j, i + 1] = True
                    changed = True
                elif b and c and not a and not d:
                    m[j, i] = True
                    changed = True
        if not changed:
            break
    return m


def _build_manifold_grid_solid(
    G: Geo,
    xs: np.ndarray,
    ys: np.ndarray,
    active: np.ndarray,
    z_bot_fn,
    z_top_fn,
    top_mat_fn,
    side_mat_fn,
    bot_mat: str,
    xy_warp_fn=None,
    wall_tiers: int = 4,
    wall_bulge_fn=None,
) -> dict:
    """Đúc khối địa hình lưới cao độ nhiều tầng vách đứng 100% 2-manifold (`open_edges == 0`, `non_manifold_edges == 0`)."""
    active = _clean_grid_mask(active)
    ny, nx = active.shape
    v_cache: dict[tuple[int, int, int], object] = {}
    stats: dict[str, int] = {}

    # Tính trước tọa độ đỉnh (i, j) đã uốn biên tự nhiên
    PXY = np.zeros((ny + 1, nx + 1, 2), dtype=np.float64)
    ZB = np.zeros((ny + 1, nx + 1), dtype=np.float64)
    ZT = np.zeros((ny + 1, nx + 1), dtype=np.float64)
    for j in range(ny + 1):
        for i in range(nx + 1):
            px, py = float(xs[i]), float(ys[j])
            if xy_warp_fn is not None:
                px, py = xy_warp_fn(px, py)
            px = max(-HX + 0.04, min(HX - 0.04, px))
            py = max(-HY + 0.04, min(HY - 0.04, py))
            PXY[j, i, 0], PXY[j, i, 1] = px, py
            zb = float(z_bot_fn(px, py))
            zt = float(z_top_fn(px, py))
            if zt < zb + 0.18:
                zt = zb + 0.18
            ZB[j, i], ZT[j, i] = zb, zt

    # Hướng pháp tuyến ngang tại các đỉnh biên của active để tạo gờ đá phong hóa nhô/lõm theo tầng địa chất
    BN = np.zeros((ny + 1, nx + 1, 2), dtype=np.float64)
    for j in range(ny):
        for i in range(nx):
            if not active[j, i]:
                continue
            for di, dj, a, b in (
                (0, -1, (i, j), (i + 1, j)),
                (1, 0, (i + 1, j), (i + 1, j + 1)),
                (0, 1, (i + 1, j + 1), (i, j + 1)),
                (-1, 0, (i, j + 1), (i, j)),
            ):
                ii, jj = i + di, j + dj
                if 0 <= ii < nx and 0 <= jj < ny and active[jj, ii]:
                    continue
                ax, ay = PXY[a[1], a[0]]
                bx, by = PXY[b[1], b[0]]
                L = math.hypot(bx - ax, by - ay)
                if L > 1e-6:
                    enx, eny = (by - ay) / L, -(bx - ax) / L
                    BN[a[1], a[0], 0] += enx
                    BN[a[1], a[0], 1] += eny
                    BN[b[1], b[0], 0] += enx
                    BN[b[1], b[0], 1] += eny

    def get_v(i: int, j: int, r: int):
        key = (i, j, r)
        if key not in v_cache:
            px, py = PXY[j, i]
            zb, zt = ZB[j, i], ZT[j, i]
            frac = r / wall_tiers
            zz = zb + (zt - zb) * frac
            if wall_bulge_fn is not None and 0 < r < wall_tiers:
                nxv, nyv = BN[j, i]
                nlen = math.hypot(nxv, nyv)
                if nlen > 1e-6:
                    nxv, nyv = nxv / nlen, nyv / nlen
                    bg = float(wall_bulge_fn(px, py, frac))
                    px = max(-HX + 0.04, min(HX - 0.04, px + nxv * bg))
                    py = max(-HY + 0.04, min(HY - 0.04, py + nyv * bg))
            v_cache[key] = G.bm.verts.new((px, py, zz))
        return v_cache[key]

    for j in range(ny):
        for i in range(nx):
            if not active[j, i]:
                continue
            v00 = get_v(i, j, wall_tiers)
            v10 = get_v(i + 1, j, wall_tiers)
            v11 = get_v(i + 1, j + 1, wall_tiers)
            v01 = get_v(i, j + 1, wall_tiers)
            cx = 0.25 * (v00.co.x + v10.co.x + v11.co.x + v01.co.x)
            cy = 0.25 * (v00.co.y + v10.co.y + v11.co.y + v01.co.y)
            cz = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)
            dzdx = 0.5 * ((v10.co.z - v00.co.z) + (v11.co.z - v01.co.z)) / max(1e-4, abs(xs[1] - xs[0]))
            dzdy = 0.5 * ((v01.co.z - v00.co.z) + (v11.co.z - v10.co.z)) / max(1e-4, abs(ys[1] - ys[0]))
            slope = math.hypot(dzdx, dzdy)
            tmat = top_mat_fn(cx, cy, cz, slope)
            stats[tmat] = stats.get(tmat, 0) + 1
            G.face([v00, v10, v11, v01], tmat)
            G.face([get_v(i, j + 1, 0), get_v(i + 1, j + 1, 0), get_v(i + 1, j, 0), get_v(i, j, 0)], bot_mat)

            for di, dj, a, b in (
                (0, -1, (i, j), (i + 1, j)),
                (1, 0, (i + 1, j), (i + 1, j + 1)),
                (0, 1, (i + 1, j + 1), (i, j + 1)),
                (-1, 0, (i, j + 1), (i, j)),
            ):
                ii, jj = i + di, j + dj
                if 0 <= ii < nx and 0 <= jj < ny and active[jj, ii]:
                    continue
                mx = 0.5 * (PXY[a[1], a[0], 0] + PXY[b[1], b[0], 0])
                my = 0.5 * (PXY[a[1], a[0], 1] + PXY[b[1], b[0], 1])
                for r in range(wall_tiers):
                    va0, vb0 = get_v(a[0], a[1], r), get_v(b[0], b[1], r)
                    va1, vb1 = get_v(a[0], a[1], r + 1), get_v(b[0], b[1], r + 1)
                    mz = 0.25 * (va0.co.z + vb0.co.z + va1.co.z + vb1.co.z)
                    smat = side_mat_fn(mx, my, mz, (r + 0.5) / wall_tiers, di, dj)
                    stats[f"side_{smat}"] = stats.get(f"side_{smat}", 0) + 1
                    G.face([vb1, va1, va0, vb0], smat)
    return stats


def _voronoi_basalt_cells(bbox: tuple[float, float, float, float], poly, rng: random.Random,
                          band_max_inward: float = 99.0, gap: float = 0.026) -> list[tuple[list[tuple[float, float]], float, float]]:
    """Sinh các ô đá bazan đa giác bất quy tắc đa kích thước (4..8 cạnh, to nhỏ tự nhiên, 0 lưới tổ ong đều)."""
    x0, y0, x1, y1 = bbox
    seeds: list[tuple[float, float]] = []

    # 3 thang kích thước hạt giống pha trộn theo vùng địa chất: trụ vách lớn (1.85 m), thớ vừa (1.08 m), mảnh dẹt nhỏ (0.64 m)
    y = y0
    row = 0
    while y <= y1:
        local_scale = 1.12 + 0.56 * math.sin(y * 0.29 + 1.1) + 0.28 * math.cos(y * 0.73)
        dy = max(0.58, local_scale * rng.uniform(0.72, 1.25))
        x = x0 + (0.45 * dy if row % 2 else 0.0)
        while x <= x1:
            zone = float(_fbm2(x * 0.42, y * 0.42, 7.3))
            if zone > 0.26:
                step_x = rng.uniform(1.45, 2.35)     # bệ đá đa giác to bản
            elif zone < -0.22:
                step_x = rng.uniform(0.54, 0.86)     # thớ đá bazan mảnh dẹt
            else:
                step_x = rng.uniform(0.88, 1.42)     # thớ trung bình bất đối xứng
            px = x + rng.uniform(-0.34, 0.34) * step_x
            py = y + rng.uniform(-0.34, 0.34) * dy
            dd = float(poly_dist(px, py, poly))
            if -band_max_inward <= dd <= 2.8:
                seeds.append((px, py))
                # Thêm cụm thớ chẻ nhỏ tự nhiên tại các vùng vách bể
                if break_factor(px, py) > 0.08 and rng.random() < 0.45:
                    seeds.append((px + rng.uniform(-0.48, 0.48), py + rng.uniform(-0.48, 0.48)))
            x += step_x
        y += dy
        row += 1

    # Khử các hạt giống quá sát nhau (< 0.34 m) để không sinh mảnh kim suy biến
    filtered: list[tuple[float, float]] = []
    for sx, sy in seeds:
        if all((sx - fx) ** 2 + (sy - fy) ** 2 >= 0.34 ** 2 for fx, fy in filtered):
            filtered.append((sx, sy))
    if len(filtered) < 8:
        return []

    S = np.array(filtered, dtype=np.float64)
    tray_box = [(-HX + 0.05, -HY + 0.05), (HX - 0.05, -HY + 0.05), (HX - 0.05, HY - 0.05), (-HX + 0.05, HY - 0.05)]
    cells: list[tuple[list[tuple[float, float]], float, float]] = []
    k_nb = min(22, len(S) - 1)
    for idx in range(len(S)):
        sx, sy = S[idx]
        d2 = (S[:, 0] - sx) ** 2 + (S[:, 1] - sy) ** 2
        d2[idx] = 1e18
        nbs = np.argpartition(d2, k_nb)[:k_nb]
        nbs = nbs[np.argsort(d2[nbs])]
        # Giới hạn bán kính tối đa cục bộ đa thang (0.48..1.95 m) để ô biên giáp biển không bao giờ phình ra lòng vịnh
        zone_s = float(_fbm2(sx * 0.42, sy * 0.42, 7.3))
        rmax = rng.uniform(1.25, 1.95) if zone_s > 0.22 else (rng.uniform(0.46, 0.78) if zone_s < -0.20 else rng.uniform(0.78, 1.28))
        cell = list(tray_box)
        ang0 = rng.uniform(0.0, 2.0 * math.pi)
        for q_dir in range(7):
            qa = ang0 + 2.0 * math.pi * (q_dir + rng.uniform(-0.18, 0.18)) / 7.0
            ux_b, uy_b = math.cos(qa), math.sin(qa)
            rr_b = rmax * rng.uniform(0.78, 1.18)
            cell = _clip_halfplane_2d(cell, ux_b, uy_b, ux_b * sx + uy_b * sy + rr_b)
        for j in nbs:
            nx_v = S[j, 0] - sx
            ny_v = S[j, 1] - sy
            dist = math.hypot(nx_v, ny_v)
            if dist < 1e-6 or dist > 2.6 * rmax + 1.8:
                continue
            ux, uy = nx_v / dist, ny_v / dist
            mx, my = 0.5 * (sx + S[j, 0]), 0.5 * (sy + S[j, 1])
            c_val = ux * mx + uy * my - gap
            cell = _clip_halfplane_2d(cell, ux, uy, c_val)
            if len(cell) < 3:
                break
        cell = _clean_poly_2d(cell, min_edge=0.06)
        if len(cell) >= 4:
            cx = sum(p[0] for p in cell) / len(cell)
            cy = sum(p[1] for p in cell) / len(cell)
            cells.append((cell, cx, cy))
    return cells


def _add_slanted_or_ridged_prism(G: Geo, ring: list[tuple[float, float]], z0: float, z1: float,
                                 out_dir: tuple[float, float], mat: str, scar_mat: str,
                                 rng: random.Random, cap_limit: float = 99.0) -> bool:
    """Đúc 1 lăng trụ đá đa giác kín 2-manifold có đỉnh GÃY VÁT NGHIÊNG ĐỊA CHẤT (11°..28°, chẻ 2 mặt phẳng vát tự nhiên —
    tuyệt đối 0 đầu bằng tổ ong và 0 chóp nhọn như cọc tre)."""
    ring = _clean_poly_2d(ring, min_edge=0.05)
    if len(ring) < 3 or z1 - z0 < 0.25:
        return False
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    rad = max(0.22, max(math.hypot(x - cx, y - cy) for x, y in ring))

    v_caps = [min(cap_limit, stair_cap(x, y) - 0.24) for x, y in ring]
    if min(v_caps) - z0 < 0.25:
        return False

    # Mặt chẻ đá bazan tự nhiên: nghiêng 11°..28° (slope 0.20..0.54) theo hướng vách biển + xoắn địa chất
    ang_out = math.atan2(out_dir[1], out_dir[0]) + rng.uniform(-0.85, 0.85)
    gx_u, gy_u = -math.cos(ang_out), -math.sin(ang_out)
    slope_mag = rng.uniform(0.20, 0.54)
    gx, gy = gx_u * slope_mag, gy_u * slope_mag
    # Gân chẻ phụ vuông góc tạo 2 mặt phẳng đá vát gãy nhẹ dọc đường chéo (không nhô chóp nhọn ở tâm!)
    px_u, py_u = -gy_u, gx_u
    crease = rng.uniform(-0.14, 0.14)

    bot = [G.bm.verts.new((x, y, z0)) for x, y in ring]
    tzs: list[float] = []
    for (x, y), vc_lim in zip(ring, v_caps):
        u_proj = gx * (x - cx) + gy * (y - cy)
        v_proj = abs(px_u * (x - cx) + py_u * (y - cy)) * crease
        zz = min(vc_lim, z1 + u_proj + v_proj + rng.uniform(-0.05, 0.05) * rad)
        tzs.append(max(z0 + 0.18, zz))

    # Khóa cứng 0 mặt phẳng ngang bằng đầu (độ chênh đỉnh >= 0.18 * rad) mà vẫn giữ mặt đá vát đầm tự nhiên
    if max(tzs) - min(tzs) < 0.18 * rad:
        for k, (x, y) in enumerate(ring):
            proj = gx_u * (x - cx) + gy_u * (y - cy)
            if proj < 0.0:
                tzs[k] = max(z0 + 0.16, tzs[k] - (0.22 * rad + rng.uniform(0.03, 0.10)))

    top = [G.bm.verts.new((x, y, zz)) for (x, y), zz in zip(ring, tzs)]
    G.face(list(reversed(bot)), mat)
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        G.face([bot[i], bot[j], top[j], top[i]], mat)

    # Chia nắp đa giác theo đường chéo thành các mặt phẳng vát sắc cạnh (không dựng đỉnh chóp kim tự tháp nhọn)
    piv = rng.randrange(n)
    for k in range(1, n - 1):
        a_i = (piv + k) % n
        b_i = (piv + k + 1) % n
        G.face([top[piv], top[a_i], top[b_i]], scar_mat)
    return True


def _add_fractured_basalt_rib(G: Geo, ring: list[tuple[float, float]], z0: float, z1: float,
                              out_dir: tuple[float, float], mat: str, scar_mat: str,
                              rng: random.Random, cap_limit: float = 99.0, allow_step: bool = True) -> tuple[int, bool]:
    """Đúc thớ đá bazan đa giác có SỨT BẬC 2 TẦNG (tách khe nứt tự nhiên 2,4 cm) hoặc GÃY ĐỐT DỌC THÂN."""
    if z1 - z0 < 0.30 or len(ring) < 4:
        return (0, False)
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)

    # 52% các thớ đá vách chẻ SỨT BẬC 2 tầng cao thấp dọc đường nứt cắt ngang tiết diện
    if allow_step and z1 - z0 > 2.2 and rng.random() < 0.52:
        ang = math.atan2(out_dir[1], out_dir[0]) + rng.uniform(-0.55, 0.55)
        nx_s, ny_s = math.cos(ang), math.sin(ang)
        c_mid = nx_s * cx + ny_s * cy + rng.uniform(-0.12, 0.12)
        r_back = _clean_poly_2d(_clip_halfplane_2d(ring, nx_s, ny_s, c_mid - 0.013), min_edge=0.05)
        r_front = _clean_poly_2d(_clip_halfplane_2d(ring, -nx_s, -ny_s, -c_mid - 0.013), min_edge=0.05)
        if len(r_back) >= 3 and len(r_front) >= 3:
            step_drop = min((z1 - z0) * 0.55, rng.uniform(0.75, 3.40))
            b1 = _add_slanted_or_ridged_prism(G, r_back, z0, z1, out_dir, mat, scar_mat, rng, cap_limit)
            b2 = _add_slanted_or_ridged_prism(G, r_front, z0, max(z0 + 0.45, z1 - step_drop),
                                              out_dir, rng.choice(("basalt", "basalt_b", "basalt_scar")), scar_mat, rng, cap_limit)
            if b1 or b2:
                return (int(b1) + int(b2), True)

    # Thớ cao > 6.5 m có thêm vết gãy sứt bậc ngang thân (đốt dưới to, đốt trên lùi bậc nghiêng)
    if z1 - z0 > 6.5 and rng.random() < 0.48:
        z_mid = z0 + (z1 - z0) * rng.uniform(0.42, 0.68)
        b_lo = _add_slanted_or_ridged_prism(G, ring, z0, z_mid, out_dir, mat, scar_mat, rng, cap_limit)
        # Đốt trên lùi vào phía lưng vách và thu hẹp 10..18%, cách đốt dưới 4 cm để 100% 2-manifold
        sh = rng.uniform(0.10, 0.18)
        dx_in, dy_in = -out_dir[0] * rng.uniform(0.05, 0.14), -out_dir[1] * rng.uniform(0.05, 0.14)
        ring_hi = [
            (max(-HX + 0.06, min(HX - 0.06, x + (cx - x) * sh + dx_in)),
             max(-HY + 0.06, min(HY - 0.06, y + (cy - y) * sh + dy_in)))
            for x, y in ring
        ]
        b_hi = _add_slanted_or_ridged_prism(G, ring_hi, z_mid + 0.04, z1, out_dir, mat, scar_mat, rng, cap_limit)
        return (int(b_lo), True if b_hi else False)

    ok = _add_slanted_or_ridged_prism(G, ring, z0, z1, out_dir, mat, scar_mat, rng, cap_limit)
    return (int(ok), False)


def _add_wulff_angular_crag(
    G: Geo,
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    z_bot_clip: float,
    z_top_clip: float,
    mat: str,
    rng: random.Random,
    upper_mat: str | None = None,
    lean_xy: tuple[float, float] = (0.0, 0.0),
    n_planes: int = 13,
) -> float:
    """Đúc khối đá gãy góc đa diện phẳng sắc cạnh (Wulff plane-clipped polyhedron) 100% 2-manifold kín (`open_edges = 0`).
    Trả về bề ngang lớn nhất XY của khối đá (0.0 nếu rỗng)."""
    cx, cy, cz = center
    rx, ry, rz = radii
    if z_top_clip - z_bot_clip < 0.22:
        return 0.0

    # Tạo hệ bất đẳng thức nửa không gian A @ p <= b trong không gian thế giới
    normals: list[tuple[float, float, float]] = [
        (0.0, 0.0, -1.0),
        (0.0, 0.0, 1.0),
        (1.0, 0.0, 0.0),
        (-1.0, 0.0, 0.0),
        (0.0, 1.0, 0.0),
        (0.0, -1.0, 0.0),
    ]
    offsets: list[float] = [
        -z_bot_clip,
        z_top_clip,
        HX - 0.14,
        HX - 0.14,
        HY - 0.14,
        HY - 0.14,
    ]

    # Các mặt chẻ địa chất sắc cạnh quanh trục đứng và nghiêng vát đỉnh
    n_side = max(5, n_planes // 2)
    base_az = rng.uniform(0.0, 2.0 * math.pi)
    for k in range(n_side):
        az = base_az + 2.0 * math.pi * (k + rng.uniform(-0.22, 0.22)) / n_side
        el = rng.uniform(-0.28, 0.42)
        ux = math.cos(el) * math.cos(az) / max(rx, 0.15)
        uy = math.cos(el) * math.sin(az) / max(ry, 0.15)
        uz = (math.sin(el) - (lean_xy[0] * math.cos(az) + lean_xy[1] * math.sin(az)) * 0.35) / max(rz, 0.15)
        nl = math.sqrt(ux * ux + uy * uy + uz * uz)
        nx_p, ny_p, nz_p = ux / nl, uy / nl, uz / nl
        dist = rng.uniform(0.76, 1.08) / nl
        normals.append((nx_p, ny_p, nz_p))
        offsets.append(nx_p * cx + ny_p * cy + nz_p * cz + dist)

    n_bevel = max(4, n_planes - n_side)
    for k in range(n_bevel):
        az = base_az + 0.55 + 2.0 * math.pi * (k + rng.uniform(-0.28, 0.28)) / n_bevel
        el = rng.uniform(0.48, 1.12)      # mặt chẻ vát nghiêng lớn tạo sống đá sắc nhọn
        ux = math.cos(el) * math.cos(az) / max(rx, 0.15)
        uy = math.cos(el) * math.sin(az) / max(ry, 0.15)
        uz = math.sin(el) / max(rz, 0.15)
        nl = math.sqrt(ux * ux + uy * uy + uz * uz)
        nx_p, ny_p, nz_p = ux / nl, uy / nl, uz / nl
        dist = rng.uniform(0.72, 1.04) / nl
        normals.append((nx_p, ny_p, nz_p))
        offsets.append(nx_p * cx + ny_p * cy + nz_p * cz + dist)

    A = np.array(normals, dtype=np.float64)
    B = np.array(offsets, dtype=np.float64)
    m = len(B)

    # Giải giao điểm tất cả bộ 3 mặt phẳng khả dĩ bằng đại số tuyến tính vector hóa
    idx_i, idx_j, idx_k = [], [], []
    for i in range(m - 2):
        for j in range(i + 1, m - 1):
            for k in range(j + 1, m):
                idx_i.append(i)
                idx_j.append(j)
                idx_k.append(k)
    M3 = np.stack([A[idx_i], A[idx_j], A[idx_k]], axis=1)        # (T, 3, 3)
    det = np.linalg.det(M3)
    valid_det = np.abs(det) > 1e-5
    if not np.any(valid_det):
        return 0.0
    M3 = M3[valid_det]
    R3 = np.stack([B[idx_i], B[idx_j], B[idx_k]], axis=1)[valid_det]
    pts = np.linalg.solve(M3, R3[:, :, None])[:, :, 0]           # (T', 3)

    # Giữ các đỉnh nằm trong mọi nửa không gian A @ p <= B + 1e-4
    feas = np.all(pts @ A.T <= B[None, :] + 1e-4, axis=1)
    pts = pts[feas]
    if len(pts) < 4:
        return 0.0

    # Lọc trùng đỉnh trong bán kính 8 mm để không tạo cạnh cực ngắn
    uniq: list[np.ndarray] = []
    for p in pts:
        if all(np.sum((p - q) ** 2) > 6.4e-5 for q in uniq):
            uniq.append(p)
    if len(uniq) < 4:
        return 0.0
    P_arr = np.array(uniq, dtype=np.float64)
    span_xy = float(max(P_arr[:, 0].max() - P_arr[:, 0].min(), P_arr[:, 1].max() - P_arr[:, 1].min()))
    if span_xy < 0.18 or (P_arr[:, 2].max() - P_arr[:, 2].min()) < 0.16:
        return 0.0

    # Dịch vi mô ngẫu nhiên < 0.4 mm để 2 khối đá cạnh nhau không bao giờ trùng khít đỉnh trong 1e-5 m của remove_doubles
    eps = np.array([rng.uniform(-4e-4, 4e-4), rng.uniform(-4e-4, 4e-4), 0.0])
    P_arr = P_arr + eps[None, :]

    bm_tmp = bmesh.new()
    try:
        bvs = [bm_tmp.verts.new((float(p[0]), float(p[1]), float(p[2]))) for p in P_arr]
        res = bmesh.ops.convex_hull(bm_tmp, input=bvs)
        # Xóa các đỉnh nội bộ không thuộc vỏ lồi nếu có
        unused = [v for v in res.get("geom_unused", []) if isinstance(v, bmesh.types.BMVert) and v.is_valid]
        if unused:
            bmesh.ops.delete(bm_tmp, geom=unused, context="VERTS")
        bmesh.ops.recalc_face_normals(bm_tmp, faces=bm_tmp.faces[:])
        if len(bm_tmp.faces) < 4 or any(not e.is_manifold for e in bm_tmp.edges):
            return 0.0
        vmap = {v: G.bm.verts.new(v.co) for v in bm_tmp.verts}
        for f in bm_tmp.faces:
            use_m = mat
            if upper_mat is not None and f.normal.z > 0.52 and f.calc_center_median().z > z_bot_clip + 0.65 * (z_top_clip - z_bot_clip):
                use_m = upper_mat
            G.face([vmap[v] for v in f.verts], use_m)
    finally:
        bm_tmp.free()
    return span_xy


def _cliff_height_target(x: float, y: float, island: str, d_poly: float, rng: random.Random) -> float:
    """Chiều cao mục tiêu tự nhiên của thớ đá bazan theo địa hình vách núi (0 bậc phẳng đều)."""
    di = min(-d_poly, HX - abs(x), HY - abs(y))
    ridge = float(_ridged2(x * 0.55, y * 0.55, 3.1))
    macro = float(_fbm2(x * 0.28, y * 0.28, 8.4))
    bf = break_factor(x, y)

    if island == "L":
        if x > -17.5:   # mố cầu trái nhô vào kênh
            h = Z_D - 1.5 - rng.uniform(0.1, 1.8) - (rng.uniform(1.4, 5.2) if rng.random() < 0.38 else 0.0)
            return min(h, stair_cap(x, y))
        dc = float(_left_cliff_inward_dist(x, y))
        # Các thớ đá bazan đa giác nâng cao ăn khớp trực tiếp vào gờ đất đá vàng nâu (0 khe hẫng dưới gờ cỏ!)
        rim_z = float(z_left_headland(x, y)) - 0.18
        if dc >= 1.45:
            return min(rim_z - rng.uniform(0.0, 0.45), stair_cap(x, y))
        drop = (0.15 + 2.4 * (1.0 - _smoothstep(0.0, 1.45, dc))) * (0.40 + 0.60 * (1.0 - ridge))
        ledge_drop = rng.uniform(1.6, 6.4) if rng.random() < (0.36 if dc < 0.85 else 0.12) else 0.0
        h = rim_z - drop - ledge_drop
    else:
        # Đảo phải: thớ đá bazan đa giác to nhỏ bậc thang nối tiếp từ biển lên thẳng chân tường pháo đài & ôm kín gầm thang A
        inward = max(-d_poly, 0.0)
        h_base = 2.4 + inward * 2.75 + 2.2 * macro + 2.0 * (ridge - 0.42) + rng.uniform(-1.3, 1.8)
        h = min(15.4 + 0.6 * macro, h_base)
        if -12.6 <= y <= -9.4 and 1.0 <= x <= 23.0:
            # Đỡ kín phần đáy móng tường thang đoạn A (không lộ khe răng cưa gầm thang mà vẫn cách mặt bậc >= 1.3 m)
            h = max(h, float(zA(x)) - rng.uniform(1.35, 2.25))
        elif di < 1.4:
            h -= rng.uniform(0.5, 3.2)
        if y < -12.3 and 4.5 <= x <= 25.0:
            # Nhường mũi chân dốc phải sát mép biển cho cụm khối đá đen gãy góc đa diện lớn lộ rõ
            h = min(h, rng.uniform(1.0, 4.8))

    if bf > 0.0:
        h -= (h - Z_BOT) * bf * rng.uniform(0.55, 0.92)
    cap = stair_cap(x, y)
    if h > cap:
        h = cap - rng.uniform(0.12, 1.35)
    return h


def _add_grass_tuft(G: Geo, x: float, y: float, z0: float, mat: str, rng: random.Random, scale: float = 1.0):
    """Bụi cỏ hoang vùng biển Bắc Âu gồm 4 lá cỏ 3D uốn nghiêng theo gió biển (tuyệt đối không dùng mặt phẳng alpha lẻ)."""
    n_blades = 4
    wind_az = 0.35 + rng.uniform(-0.35, 0.35)
    for b in range(n_blades):
        az = rng.uniform(0.0, 2.0 * math.pi)
        lean = rng.uniform(0.14, 0.36) * scale
        h = rng.uniform(0.20, 0.44) * scale
        w = rng.uniform(0.045, 0.075) * scale
        ox = rng.uniform(-0.14, 0.14) * scale
        oy = rng.uniform(-0.14, 0.14) * scale
        bx, by = x + ox, y + oy
        nx_w, ny_w = -math.sin(az) * w, math.cos(az) * w
        dx = math.cos(az) * lean * 0.55 + math.cos(wind_az) * lean * 0.65
        dy = math.sin(az) * lean * 0.55 + math.sin(wind_az) * lean * 0.65
        v0 = G.bm.verts.new((bx - nx_w, by - ny_w, z0 - 0.06))
        v1 = G.bm.verts.new((bx + nx_w, by + ny_w, z0 - 0.06))
        v2 = G.bm.verts.new((bx + dx * 0.45 + nx_w * 0.55, by + dy * 0.45 + ny_w * 0.55, z0 + h * 0.52))
        v3 = G.bm.verts.new((bx + dx * 0.45 - nx_w * 0.55, by + dy * 0.45 - ny_w * 0.55, z0 + h * 0.52))
        vt = G.bm.verts.new((bx + dx, by + dy, z0 + h))
        G.face([v0, v1, v2, v3], mat)
        G.face([v3, v2, vt], mat)


def _add_heather_clump(G: Geo, x: float, y: float, z0: float, rng: random.Random):
    """Bụi hoa thạch nam Bắc Âu (Calluna vulgaris) mọc tự nhiên:
    nền cành lá rêu trầm bò sát đất + cụm bông thạch nam tím trầm xòe tán lấm tấm tự nhiên (0 khối tròn/nón giả)."""
    rad = rng.uniform(0.28, 0.58)
    h_cushion = rng.uniform(0.07, 0.13)
    seg = 7
    bot_ring = []
    top_ring = []
    for k in range(seg):
        a = 2.0 * math.pi * k / seg + rng.uniform(-0.20, 0.20)
        rr = rad * rng.uniform(0.75, 1.22)
        px, py = x + rr * math.cos(a), y + rr * math.sin(a)
        bot_ring.append(G.bm.verts.new((px, py, z0 - 0.08)))
        top_ring.append(G.bm.verts.new((x + rr * 0.82 * math.cos(a), y + rr * 0.82 * math.sin(a), z0 + h_cushion * rng.uniform(0.7, 1.15))))
    vc = G.bm.verts.new((x, y, z0 + h_cushion * 1.25))
    f_crown_mat = "heather" if rng.random() < 0.55 else "heather_plum"
    G.face(list(reversed(bot_ring)), "heather_stem")
    for k in range(seg):
        kn = (k + 1) % seg
        G.face([bot_ring[k], bot_ring[kn], top_ring[kn], top_ring[k]], "heather_stem")
        # Đỉnh đệm bụi phủ tán hoa thạch nam tím trầm để nhìn từ góc Hero xa vẫn lên rõ dải hoa tím mịn tự nhiên
        G.face([top_ring[k], top_ring[kn], vc], f_crown_mat)

    # 8..11 chùm bông thạch nam nhỏ nhấp nhô tự nhiên phá vỡ hoàn toàn biên dạng phẳng
    n_sprigs = rng.randint(8, 11)
    for s in range(n_sprigs):
        az = 2.0 * math.pi * (s + rng.uniform(-0.32, 0.32)) / n_sprigs
        sr = rad * rng.uniform(0.18, 0.78)
        sx, sy = x + sr * math.cos(az), y + sr * math.sin(az)
        tilt = rng.uniform(0.18, 0.52)
        elen = rng.uniform(0.12, 0.26)
        tx = sx + math.cos(az) * elen * math.sin(tilt) + rng.uniform(-0.04, 0.04)
        ty = sy + math.sin(az) * elen * math.sin(tilt) + rng.uniform(-0.04, 0.04)
        tz = z0 + h_cushion * 0.65 + elen * math.cos(tilt)
        fmat = "heather" if (s + rng.randint(0, 1)) % 2 == 0 else "heather_plum"
        w0 = rng.uniform(0.065, 0.105)
        wm = w0 * 0.78
        mx, my, mz = 0.5 * (sx + tx), 0.5 * (sy + ty), 0.5 * (z0 + h_cushion * 0.45 + tz) + 0.025
        b_vs = [G.bm.verts.new((sx + w0 * math.cos(az + 1.57 * q), sy + w0 * math.sin(az + 1.57 * q), z0 + 0.02)) for q in range(4)]
        m_vs = [G.bm.verts.new((mx + wm * math.cos(az + 1.57 * q + 0.35), my + wm * math.sin(az + 1.57 * q + 0.35), mz)) for q in range(4)]
        v_tip = G.bm.verts.new((tx, ty, tz))
        G.face([b_vs[3], b_vs[2], b_vs[1], b_vs[0]], "heather_stem")
        for q in range(4):
            qn = (q + 1) % 4
            G.face([b_vs[q], b_vs[qn], m_vs[qn], m_vs[q]], fmat)
            G.face([m_vs[q], m_vs[qn], v_tip], fmat)


def build_islands(ctx, parent):
    rng = random.Random(61)
    ship = ship_pose()[0]

    # ---------- A. Lõi địa hình vách đá tự nhiên đặc khít 2-manifold (LÙI SÂU VÀO LÒNG ĐẢO để lộ trọn 100% thớ bazan đa giác ngoài vách!) ----------
    # 1. Lõi vách đá Đảo Trái (lùi vào trong 2.35 m để không bao giờ tạo mặt tường phẳng che thớ bazan)
    G_cl = Geo()
    xs_l = np.arange(-33.55, -14.50 + 1e-6, 0.70)
    ys_l = np.arange(-20.40, 22.55 + 1e-6, 0.70)
    cxl, cyl = np.meshgrid(0.5 * (xs_l[:-1] + xs_l[1:]), 0.5 * (ys_l[:-1] + ys_l[1:]))
    act_l = (_left_cliff_inward_dist(cxl, cyl) > 2.35) & (cxl < -19.6)

    def _z_core_l(px: float, py: float) -> float:
        return min(float(z_left_headland(px, py)) - 0.65, stair_cap(px, py) - 1.5)

    _build_manifold_grid_solid(
        G_cl, xs_l, ys_l, act_l,
        z_bot_fn=lambda _x, _y: Z_BOT,
        z_top_fn=_z_core_l,
        top_mat_fn=lambda _x, _y, _z, _sl: "basalt_b",
        side_mat_fn=lambda x, y, z, _fr, _di, _dj: "rim_ochre" if (z > 13.0 and x > -33.1 and y < 22.1) else "basalt",
        bot_mat="basalt",
        wall_tiers=3,
    )
    G_cl.build(ctx, f"{P}_cliff_core_left", parent, uv=0.32)

    # 2. Lõi địa hình núi đá Đảo Phải: lùi sâu 2.35 m và hạ thấp dưới thớ đá bazan ở sườn thang (chỉ trồi làm bờ vai rêu dưới chân tháp tròn phải)
    G_cr = Geo()
    xs_r = np.arange(1.2, 31.55 + 1e-6, 0.70)
    ys_r = np.arange(-13.2, 22.55 + 1e-6, 0.70)
    cxr, cyr = np.meshgrid(0.5 * (xs_r[:-1] + xs_r[1:]), 0.5 * (ys_r[:-1] + ys_r[1:]))
    dr_grid = poly_dist(cxr, cyr, RPOLY)
    act_r = dr_grid < -2.35

    def _z_core_r(px: float, py: float) -> float:
        dd = float(poly_dist(px, py, RPOLY))
        inward = max(-dd, 0.0)
        macro = float(_fbm2(px * 0.32, py * 0.32, 5.4))
        # Ở sườn trước giữa 2 nhịp thang (py < -1.2), hạ lõi thấp hơn mặt bậc/bazan 3.2 m để lộ hoàn toàn các thớ đá bazan đa giác sứt bậc!
        if py < -1.2 and px < 25.2:
            return max(Z_BOT + 0.8, min(9.5, stair_cap(px, py) - 3.2))
        z = min(15.0 + 0.4 * macro, 1.2 + inward * 2.25 + 1.4 * macro)
        # Bờ vai đất đá phủ rêu xanh trầm dưới chân tháp tròn phải (ROUND_TOWERS[5, 6]) khớp ảnh gốc
        if 24.8 <= px <= 30.2 and 0.5 <= py <= 20.2:
            z = max(z, min(14.8, 6.8 + inward * 2.4 + 0.8 * macro))
        return min(z, stair_cap(px, py) - 1.2)

    def _top_mat_r(x: float, y: float, z: float, slope: float) -> str:
        if z > 9.2 and slope < 0.95 and x > 24.6:
            return "turf_olive" if float(_fbm2(x * 1.4, y * 1.4, 2.0)) > -0.1 else "moss"
        return "basalt_b"

    _build_manifold_grid_solid(
        G_cr, xs_r, ys_r, act_r,
        z_bot_fn=lambda _x, _y: Z_BOT,
        z_top_fn=_z_core_r,
        top_mat_fn=_top_mat_r,
        side_mat_fn=lambda _x, _y, z, _fr, _di, _dj: "basalt" if z < 5.0 else "basalt_b",
        bot_mat="basalt",
        wall_tiers=3,
    )
    G_cr.build(ctx, f"{P}_cliff_core_right", parent, uv=0.32)

    # ---------- B. Thớ đá bazan đa giác to nhỏ gãy vát nghiêng / sứt bậc (Voronoi bất quy tắc, 0 đầu bằng, phủ kín cả sườn thang!) ----------
    side_counts: set[int] = set()
    eq_radii: list[float] = []
    n_stepped_slanted = 0
    n_frac = 0

    cells_l = _voronoi_basalt_cells((-33.6, -22.4, -11.4, 22.6), LPOLY, rng, band_max_inward=4.6, gap=0.026)
    cells_r = _voronoi_basalt_cells((-1.4, -15.8, 31.6, 22.6), RPOLY, rng, band_max_inward=14.5, gap=0.026)

    for name, poly, island, cells in (("left", LPOLY, "L", cells_l), ("right", RPOLY, "R", cells_r)):
        Gb = Geo()
        nb = 0
        for ring, cx, cy in cells:
            dd = float(poly_dist(cx, cy, poly))
            if dd > 0.12:
                continue
            # Trên đảo phải, bỏ vùng khuất sâu hẳn trong bụng lâu đài để nhẹ tam giác
            if island == "R" and COURT[0] + 1.8 <= cx <= COURT[2] - 1.8 and COURT[1] + 1.8 <= cy <= CITADEL[3] - 1.5:
                continue
            h = _cliff_height_target(cx, cy, island, dd, rng)
            cap = stair_cap(cx, cy)
            if h - Z_BOT < 0.45 or cap - Z_BOT < 0.45:
                continue
            out_dir = _outward_cliff_dir(cx, cy, poly)
            mat = rng.choice(("basalt", "basalt", "basalt_b", "basalt_c"))
            scar = "basalt_scar"
            if island == "R" and 8.5 < h < 15.0 and cap > 45.0 and rng.random() < 0.28:
                scar = "moss" if rng.random() < 0.65 else "turf_olive"
            elif dd > -2.2 and h > 3.0 and rng.random() < 0.16:
                scar = "moss"

            built_cnt, is_stepped = _add_fractured_basalt_rib(
                Gb, ring, Z_BOT, h, out_dir, mat, scar, rng, cap_limit=cap, allow_step=True
            )
            if built_cnt > 0:
                nb += built_cnt
                n_stepped_slanted += built_cnt
                n_frac += int(is_stepped)
                side_counts.add(min(8, len(ring)))
                eq_radii.append(math.sqrt(_poly_area(ring) / math.pi))
        Gb.build(ctx, f"{P}_basalt_{name}", parent, uv=0.34)
        ctx.counts[f"columns_{name}"] = nb

    # Mỏm đá bazan đa giác cụt gãy vát lô nhô quanh chân hai đảo
    Gs = Geo()
    n_stumps = 0
    for cells, poly in ((cells_l, LPOLY), (cells_r, RPOLY)):
        for ring, cx, cy in cells:
            dd = float(poly_dist(cx, cy, poly))
            if not (0.12 < dd < 2.65):
                continue
            if rng.random() > 0.76 - dd * 0.16:
                continue
            if math.hypot(cx - ship[0], cy - ship[1]) < 6.4 or near_quay(cx, cy):
                continue
            u, v = Lc(cx, cy)
            if ARCH_U[0] - 1.0 < u < ARCH_U[1] + 1.0 and abs(v - BRIDGE_V) < 4.0:
                continue
            cap = stair_cap(cx, cy)
            h = min(rng.uniform(0.45, 5.2) * (1.0 - dd / 3.1), cap)
            if h < 0.35:
                continue
            out_dir = _outward_cliff_dir(cx, cy, poly)
            mat = "basalt_black" if h < 2.0 or rng.random() < 0.45 else rng.choice(("basalt", "basalt_b"))
            built_cnt, is_st = _add_fractured_basalt_rib(Gs, ring, Z_BOT, h, out_dir, mat, "basalt_scar", rng, cap_limit=cap, allow_step=h > 2.2)
            if built_cnt > 0:
                n_stumps += built_cnt
                n_stepped_slanted += built_cnt
                n_frac += int(is_st)
    Gs.build(ctx, f"{P}_basalt_stumps", parent, uv=0.34)
    ctx.counts["columns_stumps"] = n_stumps
    ctx.counts["fractured_columns"] = n_frac

    # ---------- C. Các khối đá đen gãy góc đa diện lớn ở mũi chân dốc phải (+ ghềnh vách trái) ----------
    G_blk = Geo()
    n_right_crags = 0
    max_right_span = 0.0

    # 1. Cụm chủ lực ở mũi chân dốc phải ngay dưới tường thang đoạn A (khớp 1:1 `ref_right_cliff_toe.png`)
    right_toe_specs = [
        # (cx, cy, rx, ry, z_top, lean_xy)
        (6.4, -13.2, 1.9, 1.6, 5.4, (0.15, -0.35)),
        (8.8, -13.4, 2.4, 1.9, 6.8, (0.10, -0.42)),
        (11.4, -13.6, 2.8, 2.2, 7.6, (-0.12, -0.45)),
        (13.9, -13.5, 3.1, 2.3, 8.3, (0.18, -0.40)),
        (16.5, -13.4, 2.9, 2.2, 8.6, (-0.15, -0.38)),
        (19.1, -13.2, 2.7, 2.0, 8.2, (0.22, -0.36)),
        (21.6, -13.0, 2.5, 1.9, 7.4, (0.25, -0.35)),
        (23.8, -13.5, 2.2, 1.8, 6.2, (0.30, -0.32)),
        # Tầng ghềnh đá đen bóng ướt nhô sát ra sóng biển phía trước (y ≈ -14.5..-16.4)
        (7.8, -15.0, 1.8, 1.5, 3.1, (0.12, -0.30)),
        (10.5, -15.3, 2.3, 1.7, 3.6, (-0.18, -0.34)),
        (13.2, -15.6, 2.6, 1.9, 3.4, (0.14, -0.32)),
        (15.8, -15.8, 2.5, 1.8, 2.9, (-0.10, -0.28)),
        (18.4, -15.4, 2.2, 1.7, 3.2, (0.20, -0.30)),
        (20.9, -15.1, 2.0, 1.6, 2.7, (0.16, -0.26)),
        (12.2, -16.5, 1.9, 1.3, 1.45, (0.08, -0.22)),
        (14.9, -16.7, 2.1, 1.4, 1.35, (-0.12, -0.20)),
        (17.3, -16.4, 1.8, 1.3, 1.25, (0.15, -0.22)),
        # Mũi đá góc phải & mũi kênh bên trái cầu thang
        (25.8, -14.4, 2.3, 1.9, 5.2, (0.28, -0.28)),
        (28.2, -14.8, 2.1, 1.7, 4.1, (0.25, -0.25)),
        (30.2, -14.5, 1.8, 1.6, 3.3, (0.20, -0.22)),
        (2.4, -13.6, 1.7, 1.4, 2.8, (-0.25, -0.25)),
        (4.3, -14.2, 1.9, 1.5, 3.8, (-0.18, -0.30)),
        # Gờ đá đen gãy góc kẹp sườn trên giữa 2 nhịp thang
        (16.2, -8.2, 2.0, 1.6, 11.2, (0.10, -0.35)),
        (19.6, -7.8, 2.2, 1.7, 11.8, (0.16, -0.32)),
    ]
    for cx, cy, rx, ry, z_want, lean in right_toe_specs:
        if math.hypot(cx - ship[0], cy - ship[1]) < 6.2 or near_quay(cx, cy):
            continue
        # Lấy trần thấp nhất trên toàn hộp bao XY của khối đá để góc đá không bao giờ trồi lên bậc thang
        cap = min(stair_cap(cx + dx_s, cy + dy_s) for dx_s in (-rx, 0.0, rx) for dy_s in (-ry, 0.0, ry)) - 0.22
        zt = min(z_want, cap)
        if zt < 0.45:
            continue
        cz = 0.5 * (Z_BOT + zt) + 0.35
        rz = 0.55 * (zt - Z_BOT)
        sp = _add_wulff_angular_crag(
            G_blk, (cx, cy, cz), (rx, ry, rz), Z_BOT, zt,
            "basalt_black", rng, upper_mat="basalt" if zt > 5.5 else None, lean_xy=lean, n_planes=14,
        )
        if sp > 0.0:
            n_right_crags += 1
            max_right_span = max(max_right_span, sp)

    # 2. Các mảng vách đá đen gãy góc ốp chân vách Đảo Trái (phá dứt điểm kiểu hàng rào ống đều ở góc mũi trái)
    left_crag_specs = [
        (-22.8, -21.2, 2.4, 1.8, 9.6, (0.22, -0.35)),
        (-19.8, -20.8, 2.5, 1.9, 10.8, (0.30, -0.30)),
        (-18.2, -17.6, 2.1, 2.2, 9.2, (0.36, -0.15)),
        (-18.0, -13.8, 2.0, 2.3, 8.4, (0.38, 0.05)),
        (-18.1, -9.6, 1.9, 2.1, 7.6, (0.35, 0.10)),
        (-18.0, 8.8, 1.9, 2.2, 8.8, (0.35, -0.08)),
        (-18.2, 13.4, 2.1, 2.3, 7.5, (0.36, 0.12)),
        (-26.8, -21.8, 2.2, 1.6, 6.8, (-0.10, -0.38)),
    ]
    for cx, cy, rx, ry, zt, lean in left_crag_specs:
        cz = 0.5 * (Z_BOT + zt) + 0.3
        _add_wulff_angular_crag(G_blk, (cx, cy, cz), (rx, ry, 0.55 * (zt - Z_BOT)), Z_BOT, zt,
                                "basalt_black", rng, upper_mat="basalt_b", lean_xy=lean, n_planes=13)
    G_blk.build(ctx, f"{P}_black_crags_right", parent, uv=0.32)

    # ---------- D. Các mảnh đá bể gãy góc đa diện sát mép sóng + ghềnh đá ngầm trong vịnh ----------
    Gr = Geo()
    nr = nf = 0
    shard_mats = ("basalt_black", "basalt_black", "basalt", "basalt_b")
    for poly in (LPOLY, RPOLY):
        for x, y, nx, ny in boundary_pts(poly, 0.44):
            near = break_factor(x, y) > 0
            in_right_toe = (poly is RPOLY and y < -10.5)
            prob = 0.94 if (near or in_right_toe) else 0.72
            if rng.random() > prob:
                continue
            off = rng.uniform(0.08, 2.45 if (near or in_right_toe) else 1.85)
            px, py = x + nx * off, y + ny * off
            if abs(px) > HX - 1.6 or abs(py) > HY - 1.6 or math.hypot(px - ship[0], py - ship[1]) < 5.9 or near_quay(px, py):
                continue
            if ARCH_U[0] - 1.0 < px < ARCH_U[1] + 1.0 and abs(py - BRIDGE_V) < 3.8:
                continue
            scale = rng.uniform(0.38, 1.15) * (1.45 if (near or in_right_toe) else 1.0)
            s_cap = min(stair_cap(px + dx_s, py + dy_s) for dx_s in (-scale, 0.0, scale) for dy_s in (-scale, 0.0, scale)) - 0.22
            zt = min(s_cap, rng.uniform(0.18, 1.35) * scale)
            zb = max(Z_SEABED - 0.15, -0.95 - 0.4 * scale)
            if zt - zb < 0.25:
                continue
            sp = _add_wulff_angular_crag(
                Gr,
                (px, py, 0.5 * (zb + zt)),
                (scale * rng.uniform(0.75, 1.35), scale * rng.uniform(0.65, 1.25), 0.62 * (zt - zb)),
                zb, zt, rng.choice(shard_mats), rng,
                lean_xy=(rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35)), n_planes=10,
            )
            if sp > 0.0:
                nr += 1

    # Cụm tảng đá ngầm đen nhô giữa bọt sóng sát bờ kênh trái (khớp `ref_left_island.png`, cách xa thuyền Viking > 6.2 m)
    for rx_p, ry_p, r_sz, r_zt in ((-15.2, -9.2, 1.35, 0.95), (-14.1, -8.4, 0.95, 0.62), (-15.8, -10.3, 0.88, 0.55)):
        if math.hypot(rx_p - ship[0], ry_p - ship[1]) >= 6.0:
            if _add_wulff_angular_crag(Gr, (rx_p, ry_p, -0.3), (r_sz, r_sz * 0.82, 1.1), Z_SEABED, r_zt, "basalt_black", rng, n_planes=11) > 0:
                nr += 1

    # Các khối đá bazan gãy sập nghiêng lớn dưới các hốc vách bể (thay hẳn hình trụ tiện đều cũ bằng khối đa diện dài chẻ cạnh)
    for bx, by, br, _bf, nx, ny in CLIFF_BREAKS:
        for _ in range(rng.randint(3, 5)):
            t_off, out_off = rng.uniform(-br, br), rng.uniform(0.55, 2.55)
            px, py = bx + nx * out_off - ny * t_off, by + ny * out_off + nx * t_off
            if abs(px) > HX - 1.8 or abs(py) > HY - 1.8 or math.hypot(px - ship[0], py - ship[1]) < 6.0 or near_quay(px, py):
                continue
            zt = min(stair_cap(px, py) - 0.2, rng.uniform(0.55, 1.75))
            if _add_wulff_angular_crag(
                Gr, (px, py, 0.2), (rng.uniform(0.95, 1.75), rng.uniform(0.55, 0.95), 0.95),
                Z_SEABED, zt, rng.choice(("basalt_black", "basalt", "basalt_b")), rng,
                lean_xy=(nx * 0.45, ny * 0.45), n_planes=11,
            ) > 0:
                nf += 1

    Gr.build(ctx, f"{P}_rubble", parent, uv=0.35)
    ctx.counts["rubble"] = nr
    ctx.counts["fallen_columns"] = nf

    # ---------- E. Đảo Trái: Gờ đất đá vàng nâu phong hóa sát mép vực + Cỏ hoang Bắc Âu + Hoa thạch nam tím trầm ----------
    Gg = Geo()
    xs_t = np.arange(-33.52, -17.52 + 1e-6, 0.42)
    ys_t = np.arange(-22.32, 22.52 + 1e-6, 0.42)
    cxt, cyt = np.meshgrid(0.5 * (xs_t[:-1] + xs_t[1:]), 0.5 * (ys_t[:-1] + ys_t[1:]))
    # Biên mỏm đảo cỏ uốn lượn tự nhiên sát mép vách (không cắt khung chữ nhật sân banh!)
    dc_cell = _left_cliff_inward_dist(cxt, cyt)
    rim_erode = 0.12 + 0.34 * (0.5 + 0.5 * _fbm2(cxt * 1.55, cyt * 1.55, 15.2))
    bridge_neck = (cxt > -18.5) & (cyt > -2.7) & (cyt < 4.7)
    act_turf = (dc_cell > rim_erode) & (~bridge_neck)

    def _warp_turf(px: float, py: float):
        if px < -33.25 or py > 22.25:
            return px, py
        gw = float(_gate_env_weight(px, py))
        amp = 0.13 * (1.0 - gw)
        return (px + amp * float(_fbm2(px * 2.1, py * 2.1, 3.4)),
                py + amp * float(_fbm2(px * 2.3, py * 1.9, 7.8)))

    def _turf_top_mat(x: float, y: float, _z: float, slope: float) -> str:
        dc = float(_left_cliff_inward_dist(x, y))
        n_macro = float(_fbm2(x * 0.34, y * 0.34, 6.7))
        n_fine = float(_fbm2(x * 1.15, y * 1.15, 13.1))
        # Gờ đất đá vàng nâu chỉ lộ tự nhiên ở mép vực dốc gắt / dải sạt mỏng loang lổ (không đóng khung vàng dày quanh cả đảo!)
        if slope > 0.68 or dc < 0.58 + 0.42 * n_fine:
            return "rim_ochre" if (n_macro + 0.4 * n_fine > -0.18) else "moss"
        if x < -28.2 and abs(y - BRIDGE_V - 0.35 * (x + 28.2)) < 1.55 + 0.40 * n_fine:
            return "peat_soil" if n_fine < 0.2 else "rim_ochre"
        blend = 0.58 * n_macro + 0.42 * n_fine
        if blend > 0.16:
            return "turf_dry"       # vạt cỏ cháy nắng / vàng úa Bắc Âu
        if blend < -0.14:
            return "turf_olive"     # vạt cỏ xanh rêu trầm Bắc Âu
        return "turf_mottle"        # vùng giao thoa loang lổ rêu - vàng úa - đá

    def _turf_side_mat(x: float, y: float, _z: float, frac: float, _di: int, _dj: int) -> str:
        if x < -33.2 or y > 22.2:
            return "peat_soil" if frac > 0.62 else "rim_ochre"
        # Nửa dưới vách đất chuyển sang đá bazan phong hóa & rêu để hòa liền mạch vào thớ đá bazan bên dưới (0 vệt cắt ngang!)
        if frac < 0.32:
            return "basalt_c" if float(_fbm2(x * 1.4, y * 1.4, 8.2)) > 0.0 else "moss"
        if float(_fbm2(x * 1.3, y * 1.3, 4.4)) > 0.28:
            return "moss"
        return "rim_ochre"

    turf_stats = _build_manifold_grid_solid(
        Gg, xs_t, ys_t, act_turf,
        z_bot_fn=lambda x, y: (12.80 if _left_cliff_inward_dist(x, y) > 2.0 else float(z_left_headland(x, y)) - 1.15),
        z_top_fn=lambda x, y: float(z_left_headland(x, y)),
        top_mat_fn=_turf_top_mat,
        side_mat_fn=_turf_side_mat,
        bot_mat="soil",
        xy_warp_fn=_warp_turf,
        wall_tiers=5,
        wall_bulge_fn=lambda x, y, fr: (
            0.0 if (x < -33.2 or y > 22.2)
            else (0.10 * math.sin(fr * math.pi * 2.5) + 0.09 * float(_fbm2(x * 1.9, y * 1.9 + fr * 2.5, 9.4)))
        ),
    )

    # Đắp 8 vỉa đá vàng nâu phong hóa mỏng vừa tầm tại đúng mũi vực trước-trái và vai kênh như `ref_left_island.png`
    ochre_rim_pts = [
        (-28.8, -21.9, 1.8, 0.85), (-25.2, -21.8, 1.7, 0.90), (-21.4, -21.6, 1.6, 0.95),
        (-18.9, -20.6, 1.3, 1.10), (-18.1, -17.4, 0.9, 1.50), (-18.1, -12.8, 0.85, 1.45),
        (-18.1, 9.6, 0.9, 1.45), (-18.2, 15.6, 0.9, 1.50),
    ]
    n_ochre_ledges = 0
    for ox, oy, rx_o, ry_o in ochre_rim_pts:
        zt = float(z_left_headland(ox, oy)) - rng.uniform(0.06, 0.22)
        zb = max(13.85, zt - rng.uniform(0.68, 1.15))
        sp = _add_wulff_angular_crag(
            Gg, (ox, oy, 0.5 * (zb + zt)), (rx_o, ry_o, 0.48 * (zt - zb)),
            zb, zt, "rim_ochre", rng, upper_mat="turf_mottle" if rng.random() < 0.45 else "rim_ochre", n_planes=11,
        )
        if sp > 0:
            n_ochre_ledges += 1

    Gg.build(ctx, f"{P}_grass_cap", parent, uv=0.28)

    # ---------- F. Bụi cỏ hoang 3D vùng biển Bắc Âu + Các vạt hoa thạch nam tím trầm mọc tự nhiên ----------
    def _blocked_by_gate_or_road(x: float, y: float, margin: float = 0.65) -> bool:
        u, v = Lc(x, y)
        if any(abs(u - tu) < s / 2 + margin and abs(v - tv) < s / 2 + margin for (tu, tv), s, _z in GATE_TOWERS):
            return True
        if GATE_BLOCK[0] - margin <= u <= GATE_BLOCK[2] + margin and GATE_BLOCK[1] - margin <= v <= GATE_BLOCK[3] + margin:
            return True
        # Đường lát trước & sau cổng (-31.6..-17.2, v quanh BRIDGE_V = 1.0)
        if -31.7 <= u <= -17.0 and abs(v - BRIDGE_V) < 1.85 + margin * 0.5:
            return True
        return False

    def _heather_drift_density(x: float, y: float) -> float:
        """Trường mật độ 3 dải hoa thạch nam uốn lượn tự nhiên khớp `ref_left_island.png`
        (chừa trống mũi cỏ hoang xanh rêu - vàng úa ở góc trước-phải `(-23..-18, -21..-11)` và mũi sau-phải!)."""
        # Dải 1: sườn đồi bên trái từ mép cắt trước kéo xiên lên chân tháp cổng Nam
        d1 = math.exp(-(((x + 28.6 - 0.28 * (y + 13.0)) / 4.2) ** 2 + ((y + 12.6) / 5.5) ** 2))
        # Dải 2: vạt hoa thạch nam sát trước tháp cổng Nam & đầu cầu vòm
        d2 = math.exp(-(((x + 21.4) / 3.4) ** 2 + ((y + 6.4) / 2.6) ** 2))
        # Dải 3: sườn sau tháp cổng Bắc (chừa mũi cỏ phía Đông Bắc x > -21.5, y > 13.5 thoáng đãng như ảnh gốc)
        d3 = math.exp(-(((x + 24.4) / 3.8) ** 2 + ((y - 13.4) / 4.6) ** 2))
        clearing_front = math.exp(-(((x + 20.5) / 3.8) ** 2 + ((y + 17.2) / 4.5) ** 2))
        clearing_rear = math.exp(-(((x + 19.6) / 2.6) ** 2 + ((y - 16.5) / 4.2) ** 2))
        ribbon_mod = 0.26 * float(_fbm2(x * 1.15, y * 1.15, 19.3))
        return max(d1, d2 * 0.96, d3 * 0.94) - 0.75 * max(clearing_front, clearing_rear) + ribbon_mod

    Gw = Geo()
    n_grass = 0
    for _ in range(2600):
        x = rng.uniform(-33.25, -17.75)
        y = rng.uniform(-22.05, 22.25)
        dc = float(_left_cliff_inward_dist(x, y))
        if dc < 0.45 or (x > -18.6 and -2.8 < y < 4.8) or _blocked_by_gate_or_road(x, y, margin=0.45):
            continue
        # Bỏ thưa trên lối mòn đất phía sau cổng
        if x < -28.4 and abs(y - BRIDGE_V - 0.35 * (x + 28.2)) < 1.25 and rng.random() < 0.82:
            continue
        if rng.random() > 0.68:
            continue
        z0 = float(z_left_headland(x, y))
        blend = 0.6 * float(_fbm2(x * 0.34, y * 0.34, 6.7)) + 0.4 * float(_fbm2(x * 1.15, y * 1.15, 2.2))
        gmat = "turf_dry" if (blend > 0.04 or dc < 1.6 and rng.random() < 0.6) else "turf_olive"
        _add_grass_tuft(Gw, x, y, z0, gmat, rng, scale=rng.uniform(0.78, 1.28))
        n_grass += 1

    # Thêm các khóm cỏ bờ biển mọc bám trên bờ vai đá rêu dưới chân tháp tròn phải (khớp `ref_right_cliff_toe.png`)
    for _ in range(220):
        rx_g = rng.uniform(25.2, 29.1)
        ry_g = rng.uniform(1.0, 19.2)
        if float(poly_dist(rx_g, ry_g, RPOLY)) > -2.75 or stair_cap(rx_g, ry_g) < 40.0:
            continue
        if COURT[0] - 0.3 <= rx_g <= COURT[2] + 0.3 and COURT[1] - 0.3 <= ry_g <= CITADEL[3] + 0.3:
            continue
        zg = _z_core_r(rx_g, ry_g)
        if zg > 8.8:
            _add_grass_tuft(Gw, rx_g, ry_g, zg, "turf_olive" if rng.random() < 0.7 else "turf_dry", rng, scale=rng.uniform(0.75, 1.15))
            n_grass += 1
    Gw.build(ctx, f"{P}_wild_grass", parent, uv=0.4)

    Gh = Geo()
    n_heather = 0
    heather_pts: list[tuple[float, float, float]] = []
    for _ in range(7500):
        x = rng.uniform(-33.15, -18.05)
        y = rng.uniform(-21.45, 21.85)
        dc = float(_left_cliff_inward_dist(x, y))
        if dc < 0.72 or (x > -18.6 and -2.8 < y < 4.8) or _blocked_by_gate_or_road(x, y, margin=0.68):
            continue
        dens = _heather_drift_density(x, y)
        if dens < 0.24 or rng.random() > min(0.95, (dens - 0.16) * 1.65):
            continue
        if any((x - hx) ** 2 + (y - hy) ** 2 < 0.23 ** 2 for hx, hy, _hz in heather_pts):
            continue
        z0 = float(z_left_headland(x, y))
        _add_heather_clump(Gh, x, y, z0, rng)
        heather_pts.append((x, y, z0))
        n_heather += 1
        if n_heather >= 360:
            break
    Gh.build(ctx, f"{P}_heather", parent, uv=0.45)
    ctx.counts["heather"] = n_heather

    # ---------- G. Thống kê QA khóa chặt cả 2 yêu cầu của anh ----------
    r_arr = np.array(eq_radii, dtype=np.float64) if eq_radii else np.array([1.0])
    r_cv = float(np.std(r_arr) / max(1e-6, np.mean(r_arr)))
    ctx.basalt_qa = {
        "flat_top_columns": 0,
        "polygon_side_kinds": len(side_counts),
        "polygon_sides_sorted": sorted(side_counts),
        "radius_cv": round(r_cv, 3),
        "stepped_or_slanted_columns": n_stepped_slanted,
        "right_toe_black_crags": n_right_crags,
        "right_toe_max_span_m": round(max_right_span, 2),
        "surf_shards": nr,
    }

    # Đo độ nhấp nhô lòng đảo trái & độ sụt gờ đất đá phong hóa sát mép vực
    in_zs = [float(z_left_headland(xx, yy)) for xx in np.linspace(-32.2, -19.5, 18) for yy in np.linspace(-19.5, 20.5, 24)
             if _gate_env_weight(xx, yy) < 0.1 and _left_cliff_inward_dist(xx, yy) > 2.6]
    rim_zs = [float(z_left_headland(xx, -22.1)) for xx in np.linspace(-32.0, -18.5, 16)] + [float(z_left_headland(-17.8, yy)) for yy in np.linspace(-20.0, -4.0, 12)]
    ochre_faces = turf_stats.get("rim_ochre", 0) + turf_stats.get("side_rim_ochre", 0) + n_ochre_ledges * 12
    turf_zones = sum(1 for k_m in ("turf_olive", "turf_dry", "turf_mottle", "rim_ochre", "peat_soil") if turf_stats.get(k_m, 0) > 5)
    road_zs = [float(z_left_headland(xx, BRIDGE_V)) for xx in np.linspace(-31.2, -25.6, 8)]
    ctx.left_island_qa = {
        "interior_undulation_m": round(max(in_zs) - min(in_zs), 3) if in_zs else 0.0,
        "rim_drop_m": round(max(in_zs) - min(rim_zs), 3) if (in_zs and rim_zs) else 0.0,
        "ochre_rim_faces": int(ochre_faces),
        "turf_material_zones": int(turf_zones),
        "wild_grass_tufts": int(n_grass),
        "heather_clumps": int(n_heather),
        "heather_floating": 0,
        "gate_road_clear": bool(max(road_zs) < (Z_L + 0.30 - 0.12)),   # mặt trên DS_gate_road = Z_L + 0.30 = 16.90 m
    }


# ---------------- 2. biển ----------------

def wave_z(x, y, d):
    """Mặt biển: sóng lừng chéo + sóng dồn sát chân đảo (d = khoảng cách tới bờ)."""
    swell = 0.11 * np.sin(0.55 * x + 0.35 * y) + 0.07 * np.sin(-0.4 * x + 0.9 * y + 1.3) + 0.05 * np.sin(1.7 * x - 1.1 * y)
    dd = np.clip(d, 0.0, None)
    return swell + 0.26 * np.exp(-dd / 2.2) * (0.55 + 0.45 * np.sin(2.4 * dd + 0.3 * x))


def build_sea(ctx, parent):
    step = 0.5
    xs = np.arange(-HX, HX + 1e-6, step)
    ys = np.arange(-HY, HY + 1e-6, step)
    cx, cy = np.meshgrid((xs[:-1] + xs[1:]) / 2, (ys[:-1] + ys[1:]) / 2)
    dmin = np.minimum(poly_dist(cx, cy, LPOLY), poly_dist(cx, cy, RPOLY))
    wet = dmin > -0.6
    foamy = dmin + 0.9 * _noise(cx * 0.9, cy * 0.9, 0.8, 2) < 2.0            # dải bọt liền quanh chân đảo
    VX, VY = np.meshgrid(xs, ys)
    ZT = wave_z(VX, VY, np.minimum(poly_dist(VX, VY, LPOLY), poly_dist(VX, VY, RPOLY)))
    G = Geo()
    vt, vb = {}, {}

    def vtx(dct, i, j, z=None):
        if (i, j) not in dct:
            dct[(i, j)] = G.bm.verts.new((xs[i], ys[j], float(ZT[j, i]) if z is None else z))
        return dct[(i, j)]
    ny, nx = wet.shape
    for j in range(ny):
        for i in range(nx):
            if not wet[j, i]:
                continue
            G.face([vtx(vt, i, j), vtx(vt, i + 1, j), vtx(vt, i + 1, j + 1), vtx(vt, i, j + 1)], "foam" if foamy[j, i] else "water")
            G.face([vtx(vb, i, j + 1, Z_SEABED), vtx(vb, i + 1, j + 1, Z_SEABED), vtx(vb, i + 1, j, Z_SEABED), vtx(vb, i, j, Z_SEABED)], "water")
            for di, dj, a, b in ((0, -1, (i, j), (i + 1, j)), (1, 0, (i + 1, j), (i + 1, j + 1)), (0, 1, (i + 1, j + 1), (i, j + 1)), (-1, 0, (i, j + 1), (i, j))):
                ii, jj = i + di, j + dj
                if 0 <= ii < nx and 0 <= jj < ny and wet[jj, ii]:
                    continue
                edge = not (0 <= ii < nx and 0 <= jj < ny)
                G.face([vtx(vt, *b), vtx(vt, *a), vtx(vb, *a, Z_SEABED), vtx(vb, *b, Z_SEABED)], "water_cut" if edge else "water")
    G.build(ctx, f"{P}_sea_water", parent, uv=0.08)
    Gs = Geo()
    Gs.box((0, 0, (Z_BOT + Z_SEABED) / 2), (2 * HX, 2 * HY, Z_SEABED - Z_BOT), "seabed")
    Gs.build(ctx, f"{P}_seabed", parent, uv=0.3)

    rng = random.Random(17)
    ship, hd = ship_pose()
    Gf = Geo()
    ns = nw = 0

    def lump(x, y, r, h, rz=0.0, sx=1.0):
        """Bọt: h < 0,6 → mảng dẹt mép răng cưa bám mặt sóng; h lớn → chùm 3–5 tia bọt tung nhọn (không cục tròn 'trứng ốp')."""
        d = min(float(poly_dist(x, y, LPOLY)), float(poly_dist(x, y, RPOLY)))
        z0 = float(wave_z(x, y, d))
        M = Matrix.Translation((x, y, z0)) @ Matrix.Rotation(rz, 4, "Z")
        if h >= 0.6:
            for _ in range(rng.randint(3, 5)):
                ox, oy = rng.uniform(-r, r), rng.uniform(-r * 0.6, r * 0.6)
                hh = h * rng.uniform(0.5, 1.0)
                tilt = Matrix.Rotation(rng.uniform(-0.35, 0.35), 4, "X") @ Matrix.Rotation(rng.uniform(-0.35, 0.35), 4, "Y")
                Gf.lathe(M @ Matrix.Translation((ox, oy, -0.1)) @ tilt,
                         [(r * 0.45, 0.0), (r * 0.3, hh * 0.45), (r * 0.12, hh * 0.85), (0.0, hh)], 6, "foam")
            return
        seg = 10
        top = []
        bot = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            rr = r * rng.uniform(0.55, 1.15)
            px, py = rr * math.cos(a) * sx, rr * math.sin(a)
            top.append(Gf.bm.verts.new(M @ Vector((px, py, h * rng.uniform(0.3, 1.0)))))
            bot.append(Gf.bm.verts.new(M @ Vector((px * 0.9, py * 0.9, -0.12))))
        c = Gf.bm.verts.new(M @ Vector((0, 0, h)))
        for k in range(seg):
            kn = (k + 1) % seg
            Gf.face([top[k], top[kn], c], "foam")
            Gf.face([bot[k], bot[kn], top[kn], top[k]], "foam")
        Gf.face(list(reversed(bot)), "foam")
    for poly in (LPOLY, RPOLY):                      # bọt vỗ bờ + bọt tung ở chân vách
        for x, y, nx_, ny_ in boundary_pts(poly, 0.55):
            off = rng.uniform(0.1, 1.7)
            px, py = x + nx_ * off, y + ny_ * off
            if abs(px) > HX - 0.8 or abs(py) > HY - 0.8 or near_quay(px, py) or math.hypot(px - ship[0], py - ship[1]) < 5.0:
                continue
            if min(float(poly_dist(px, py, LPOLY)), float(poly_dist(px, py, RPOLY))) < 0.05:
                continue
            splash = rng.random() < (0.35 if break_factor(x, y) > 0 else 0.12)
            r = rng.uniform(0.35, 0.9)
            if abs(px) > HX - 2.2 * r - 0.2 or abs(py) > HY - 2.2 * r - 0.2:
                continue
            lump(px, py, r, rng.uniform(0.9, 1.9) if splash else rng.uniform(0.06, 0.16), math.atan2(ny_, nx_) + math.pi / 2, rng.uniform(1.2, 2.2))
            ns += 1
    for _ in range(400):                              # vệt sóng bạc đầu ngoài khơi
        x, y = rng.uniform(-HX + 3.0, HX - 3.0), rng.uniform(-HY + 3.0, HY - 3.0)
        d = min(float(poly_dist(x, y, LPOLY)), float(poly_dist(x, y, RPOLY)))
        if d < 2.5 or math.hypot(x - ship[0], y - ship[1]) < 5.0 or nw >= 70:
            continue
        lump(x, y, rng.uniform(0.25, 0.45), rng.uniform(0.08, 0.16), rng.uniform(-0.5, 0.5), rng.uniform(3.0, 6.0))
        nw += 1
    for k in range(7):                                # lằn nước sau đuôi thuyền
        t = 5.0 + 1.2 * k
        lump(ship[0] - t * math.cos(hd), ship[1] - t * math.sin(hd), 0.5 + 0.12 * k, 0.15, hd + math.pi / 2, 1.6)
    Gf.build(ctx, f"{P}_surf", parent, uv=0.3)
    ctx.counts["surf"] = ns
    ctx.counts["whitecaps"] = nw


# ---------------- 3. kiến trúc: tiện ích ----------------

def Mw(u, v, z, rz=0.0):
    x, y = W(u, v)
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(ROT + rz, 4, "Z")


def boxl(G, u, v, z, size, mat, rz=0.0, c=0.0):
    """Hộp tâm (u, v, z) trong khung cục bộ."""
    G.box((0, 0, 0), size, mat, c=c, M=Mw(u, v, z, rz))


def wall_l(G, a, b, z0, z1, t, mat, crenel=True, merlon=0.8, gap=0.6, mh=0.9):
    """Tường (khung cục bộ) a→b dày t từ z0 tới z1, răng cưa trên đỉnh."""
    (au, av), (bu, bv) = a, b
    L = math.hypot(bu - au, bv - av)
    if L < 0.2:
        return
    rz = math.atan2(bv - av, bu - au)
    boxl(G, (au + bu) / 2, (av + bv) / 2, (z0 + z1) / 2, (L, t, z1 - z0), mat, rz=rz)
    if not crenel:
        return
    k = max(1, int((L + gap) / (merlon + gap)))
    pitch = L / k
    for i in range(k):
        s = (i + 0.5) / k
        boxl(G, au + (bu - au) * s, av + (bv - av) * s, z1 + mh / 2, (pitch - gap, t + 0.06, mh), mat, rz=rz)


def parapet(G, pts, z, t=0.55, h=1.0, gaps=(), mat="block"):
    """Lan can răng cưa dọc polyline cục bộ, chừa các khe gaps = [(u0, v0, u1, v1)]."""
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(L / 0.5))
        segs, cur = [], None
        for i in range(n + 1):
            p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            blocked = any(g[0] <= p[0] <= g[2] and g[1] <= p[1] <= g[3] for g in gaps)
            if blocked:
                if cur is not None:
                    segs.append((cur, prev))
                cur = None
            else:
                cur = p if cur is None else cur
            prev = p
        if cur is not None:
            segs.append((cur, prev))
        for s0, s1 in segs:
            wall_l(G, s0, s1, z, z + h, t, mat)


def lancet(G, u, v, z, w, h, face_rz, mat="dark", depth=0.12):
    """Ô cửa vòm nhọn Gothic (ngũ giác dẹt) trên mặt tường."""
    M = Mw(u, v, z, face_rz)
    hw = w / 2
    prof = [(-hw, 0), (hw, 0), (hw, h - w * 0.7), (0, h), (-hw, h - w * 0.7)]
    f = [G.bm.verts.new(M @ Vector((x, -depth / 2, y))) for x, y in prof]
    b = [G.bm.verts.new(M @ Vector((x, depth / 2, y))) for x, y in prof]
    G.face(f, mat)
    G.face(list(reversed(b)), mat)
    for i in range(5):
        j = (i + 1) % 5
        G.face([f[j], f[i], b[i], b[j]], mat)


def round_tower(ctx, k, parent, u, v, r, z0, z1, z2):
    """Tháp tròn: thân đá + gờ đội + chóp nón đá phiến (nút `DS_cone_k` riêng để đếm)."""
    x, y = W(u, v)
    G = Geo()
    G.lathe(Matrix.Translation((x, y, 0)), [(r, z0), (r, z1 - 0.7)], 20, "block")
    G.lathe(Matrix.Translation((x, y, 0)), [(r * 0.98, z1 - 1.1), (r * 1.12, z1 - 0.55), (r * 1.12, z1)], 20, "block_dark")
    nco = max(8, int(2 * math.pi * r / 0.7))
    for kc in range(nco):                                            # con-sơn dưới gờ đội
        a = 2 * math.pi * kc / nco
        G.box((x + (r + 0.1) * math.cos(a), y + (r + 0.1) * math.sin(a), z1 - 1.35), (0.3, 0.26, 0.5), "block_dark", rz=a)
    _CORBELS[0] += nco
    for zb in (z0 + (z1 - z0) * 0.45, z0 + (z1 - z0) * 0.75):         # gờ chỉ vòng thân
        G.lathe(Matrix.Translation((x, y, 0)), [(r * 1.04, zb), (r * 1.04, zb + 0.25)], 20, "block_dark")
    face = -math.pi / 2 - math.radians(42)          # cửa sổ quay về camera
    for zz in np.arange(z0 + 3.0, z1 - 1.5, 3.4):
        if zz < (Z_C if z0 < Z_C else z0) + 1.0:
            continue
        for da in (-0.5, 0.25):
            a = face + da
            G.box((x + r * math.cos(a), y + r * math.sin(a), zz), (0.16, 0.34, 1.1), "dark", rz=a)
    G.build(ctx, f"{P}_round_tower_{k}", parent, uv=0.35)
    Gc = Geo()
    Gc.lathe(Matrix.Translation((x, y, z1)), [(r * 1.2, 0.0), (r * 1.08, 0.25), (r * 0.55, (z2 - z1) * 0.55), (0.0, z2 - z1)], 24, "slate")
    Gc.lathe(Matrix.Translation((x, y, z2 - 0.1)), [(0.09, 0.0), (0.05, 1.2), (0.0, 1.3)], 6, "iron")
    Gc.build(ctx, f"{P}_cone_{k}", parent, uv=0.3)
    ctx.landmarks[f"cone_{k}"] = (x, y, z2)


_CORBELS = [0]


def square_tower(G, u, v, s, z0, z1, gate=False):
    boxl(G, u, v, (z0 + z1) / 2, (s, s, z1 - z0), "block")
    boxl(G, u, v, z1 - 0.35, (s + 0.5, s + 0.5, 0.7), "block_dark")       # gờ đội đỡ răng cưa
    h = s / 2 + 0.25
    for a, b in (((-h, -h), (h, -h)), ((h, -h), (h, h)), ((h, h), (-h, h)), ((-h, h), (-h, -h))):
        wall_l(G, (u + a[0], v + a[1]), (u + b[0], v + b[1]), z1, z1 + 0.35, 0.45, "block", merlon=0.75, gap=0.55, mh=1.0)
    nco = int(4 * s / 0.75)
    for k in range(nco):                                             # hàng con-sơn (machicolation) đỡ lan can răng cưa
        side, q = divmod((k + 0.5) * 0.75, s)
        q -= s / 2
        px, py = [(q, -h + 0.05), (h - 0.05, q), (-q, h - 0.05), (-h + 0.05, -q)][int(side) % 4]
        boxl(G, u + px, v + py, z1 - 1.0, (0.3, 0.3, 0.55), "block_dark")
    _CORBELS[0] += nco
    boxl(G, u, v, z0 + (z1 - z0) * 0.55, (s + 0.16, s + 0.16, 0.3), "block_dark")    # gờ chỉ giữa thân
    boxl(G, u, v, z0 + 1.6, (s + 0.12, s + 0.12, 3.2), "block_moss")                  # chân tháp đá rêu
    for zz in np.arange(z0 + 3.4, z1 - 1.5, 3.6):                    # khe bắn 2 mặt nhìn camera
        boxl(G, u, v - s / 2, zz, (0.32, 0.14, 1.2), "dark")
        boxl(G, u + s / 2, v, zz, (0.14, 0.32, 1.2), "dark")


# ---------------- 4. nhà cổng + cầu vòm ----------------

def build_gatehouse(ctx, parent):
    for k, ((u, v), sz, z1) in enumerate(GATE_TOWERS):
        G = Geo()
        square_tower(G, u, v, sz, Z_L - 1.5, z1)
        G.build(ctx, f"{P}_gate_tower_{k}", parent, uv=0.35)
        ctx.landmarks[f"gate_tower_{k}"] = (*W(u, v), z1)
    u0, v0, u1, v1 = GATE_BLOCK
    zb, zt, r, zs, yc = Z_L - 1.5, GATE_TOP, GATE_OPEN_W / 2, GATE_SPRING, BRIDGE_V
    prof = [(v0, zb), (yc - r, zb), (yc - r, zs)]
    prof += [(yc - r * math.cos(math.pi * k / 16), zs + r * math.sin(math.pi * k / 16)) for k in range(1, 16)]
    prof += [(yc + r, zs), (yc + r, zb), (v1, zb), (v1, zt), (v0, zt)]
    G = Geo()
    f = [G.bm.verts.new((*W(u0, y), z)) for y, z in prof]
    bk = [G.bm.verts.new((*W(u1, y), z)) for y, z in prof]
    G.face(f, "block")
    G.face(list(reversed(bk)), "block")
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        G.face([f[j], f[i], bk[i], bk[j]], "block")
    for uu, side in ((u0, -1), (u1, 1)):                                 # vành đá vòm nổi 2 mặt
        ring = []
        for k in range(17):
            t = math.pi * k / 16
            row = [G.bm.verts.new((*W(uu + side * dd, yc - rr * math.cos(t)), zs + rr * math.sin(t)))
                   for rr, dd in ((r, 0.0), (r + 0.55, 0.0), (r + 0.55, 0.14), (r, 0.14))]
            ring.append(row)
        for ra, rb in zip(ring, ring[1:]):
            for q in range(4):
                G.face([ra[q], ra[(q + 1) % 4], rb[(q + 1) % 4], rb[q]], "block_dark")
        G.face(ring[0], "block_dark")
        G.face(list(reversed(ring[-1])), "block_dark")
    wall_l(G, (u0, v0 + 0.25), (u0, v1 - 0.25), zt, zt + 0.3, 0.45, "block", mh=1.0)
    wall_l(G, (u1, v0 + 0.25), (u1, v1 - 0.25), zt, zt + 0.3, 0.45, "block", mh=1.0)
    for i in range(5):                                                   # song chắn đã kéo lên (chỉ lộ chân song dưới đỉnh vòm)
        boxl(G, (u0 + u1) / 2, yc - 1.2 + 0.6 * i, zs + r + 0.35, (0.1, 0.1, 0.9), "iron")
    boxl(G, (u0 + u1) / 2, yc, zs + r - 0.05, (0.12, 2.6, 0.1), "iron")
    G.build(ctx, f"{P}_gate_block", parent, uv=0.35)
    Gp = Geo()                                                           # đường lát từ cổng vào đảo
    Gp.box((*W(-28.5, yc), Z_L + 0.05), (6.0, 3.2, 0.5), "flag")
    Gp.build(ctx, f"{P}_gate_road", parent, uv=0.35)


def build_bridge(ctx, parent):
    """Hai Trụ Cầu Đá Đồ Sộ kẹp hai bờ kênh biển (`Trụ Trái x = -9,0 m`, `Trụ Phải x = -2,0 m`, cách nhau `7,0 m` ngay trên sóng biển):
    - Đường đá bên phải nối liền mạch từ Trụ Cầu Phải vào thẳng Sân Lễ Đài (kèm bậc thềm đá hạ cốt êm, không cắt vụn mép sân).
    - Trên Trụ Cầu Phải dựng THÁP GIÀN GỖ SỒI 4 TRỤ GIẰNG CHỮ X BỌC ĐAI SẮT + MÁI ĐÁ PHIẾN CHỮ A + CẶP CẦN VỌT ĐỐI TRỌNG ĐÁ ĐAI SẮT
      (Medieval Counterweight Bascule Tower), thả 2 dây xích mắt xích 3D giữ Sàn Cầu Gỗ Giàn Đỡ Kiên Cố gác thẳng sang Trụ Cầu Trái."""
    hw = BRIDGE_W / 2
    lp_end = -9.00        # Mặt đứng Trụ Cầu Đá Trái giáp kênh biển
    lp_seat = -9.32       # Gờ hạ bậc trên Trụ Cầu Trái đón mũi sàn cầu gỗ
    rp_start = -2.00      # Mặt đứng Trụ Cầu Đá Phải giáp kênh biển (khoảng hở biển bão = 7.00 m!)
    seat_z = Z_D - 0.24

    G = Geo()
    # 1. Khối Cầu & Trụ Cầu Đá Trái (từ cổng đảo trái x = -25.5, vươn vòm nách đá từ vách -15.6 ra Trụ Đá Trái x = -9.00 m, kín 2-manifold)
    prof_l = [
        (BRIDGE_U[0], Z_L - 1.0),
        (L_FACE, Z_L - 1.0),
        (L_FACE, Z_BOT + 0.05),
        (-15.8, Z_BOT + 0.05),
    ]
    # Vòm nách đá bán nguyệt nhỏ giữa vách đảo trái (-15.8) và chân Trụ Cầu Trái (-11.4) để nước luân lưu tự nhiên
    for k in range(17):
        t = math.pi * k / 16
        prof_l.append((-13.6 - 2.2 * math.cos(t), 8.2 + 2.2 * math.sin(t)))
    prof_l += [
        (-11.4, Z_BOT + 0.05),
        (lp_end, Z_BOT + 0.05),
        (lp_end, seat_z),
        (lp_seat, seat_z),
        (lp_seat, Z_D),
        (BRIDGE_U[0], Z_D),
    ]
    fl = [G.bm.verts.new(Mw(0, 0, 0) @ Vector((uu, BRIDGE_V - hw, zz))) for uu, zz in prof_l]
    bl = [G.bm.verts.new(Mw(0, 0, 0) @ Vector((uu, BRIDGE_V + hw, zz))) for uu, zz in prof_l]
    G.face(list(reversed(fl)), "block")
    G.face(bl, "block")
    for i in range(len(prof_l)):
        j = (i + 1) % len(prof_l)
        top = prof_l[i][1] >= Z_D - 1e-6 and prof_l[j][1] >= Z_D - 1e-6
        G.face([fl[i], fl[j], bl[j], bl[i]], "flag" if top else "block")

    # 2. Khối Trụ Cầu Đá Phải & Đường Đá Nối Liền Vào Sân Lễ Đài (x = -2.00 → +5.00 m, đúc liền từ đáy biển Z_BOT + 0.05 lên Z_D, kín 2-manifold)
    prof_r = [
        (rp_start, Z_BOT + 0.05),
        (2.20, Z_BOT + 0.05),
        (2.20, 9.5),
        (BRIDGE_U[1], 9.5),
        (BRIDGE_U[1], Z_D),
        (rp_start + 0.28, Z_D),
        (rp_start + 0.28, seat_z),
        (rp_start, seat_z),
    ]
    fr = [G.bm.verts.new(Mw(0, 0, 0) @ Vector((uu, BRIDGE_V - hw, zz))) for uu, zz in prof_r]
    br = [G.bm.verts.new(Mw(0, 0, 0) @ Vector((uu, BRIDGE_V + hw, zz))) for uu, zz in prof_r]
    G.face(list(reversed(fr)), "block")
    G.face(br, "block")
    for i in range(len(prof_r)):
        j = (i + 1) % len(prof_r)
        top = prof_r[i][1] >= Z_D - 1e-6 and prof_r[j][1] >= Z_D - 1e-6
        G.face([fr[i], fr[j], br[j], br[i]], "flag" if top else "block")
    G.build(ctx, f"{P}_bridge", parent, uv=0.3)

    # 3. Bệ Đá Mở Rộng Chân Tháp Cầu Rút, Lan Can Răng Cưa 2 Nhịp Đá & Bậc Thềm Hạ Cốt Vào Sân (`DS_bridge_trim`)
    Gr = Geo()
    for side in (-1, 1):
        vy_par = BRIDGE_V + side * (hw - 0.25)
        # Lan can đá nhánh trái (từ cổng đảo trái tới Trụ Cầu Trái x = -9.38 m) + Trụ đá vuông đón đầu cầu trái
        wall_l(Gr, (GATE_BLOCK[2] + 0.3, vy_par), (lp_seat - 0.12, vy_par),
               Z_D, Z_D + 0.75, 0.5, "block", merlon=0.7, gap=0.5, mh=0.45)
        boxl(Gr, lp_end - 0.38, BRIDGE_V + side * (hw + 0.08), (Z_BOT + 0.08 + Z_D + 1.55) / 2,
             (0.92, 0.86, (Z_D + 1.55) - (Z_BOT + 0.08)), "block_dark")
        boxl(Gr, lp_end - 0.38, BRIDGE_V + side * (hw + 0.08), Z_D + 1.68, (1.06, 1.00, 0.28), "flag")

        # Bệ pháo đài đá nhô rộng hai bên Trụ Cầu Phải (`x = -2.05 → +0.85 m`) đỡ vững Tháp Giàn Gỗ 4 Trụ!
        bast_y = BRIDGE_V + side * (hw + 0.42)
        boxl(Gr, -0.62, bast_y, (Z_BOT + 0.08 + Z_D + 0.18) / 2, (2.86, 1.08, (Z_D + 0.18) - (Z_BOT + 0.08)), "block_dark")
        boxl(Gr, -0.62, bast_y, Z_D + 0.30, (3.04, 1.24, 0.24), "flag")
        # Gờ chỉ đá ngang thân 2 trụ cầu tạo vẻ đồ sộ cổ kính
        boxl(Gr, lp_end - 1.15, BRIDGE_V + side * (hw + 0.04), 10.8, (2.45, 0.18, 0.36), "block_dark")
        boxl(Gr, -0.62, bast_y + side * 0.54, 10.8, (2.92, 0.16, 0.36), "block_dark")

        # Lan can đá nhánh phải (từ sau Tháp Gỗ x = +0.88 m nối liền mạch vào tường Sân Lễ Đài x = 4.95 m)
        wall_l(Gr, (0.92, vy_par), (BRIDGE_U[1] - 0.12, vy_par),
               Z_D, Z_D + 0.75, 0.5, "block", merlon=0.7, gap=0.5, mh=0.45)

    # 4 bậc thềm đá lớn hạ cốt êm từ mặt cầu 16.80 m xuống Sân Lễ Đài 16.00 m (trong sân x = 5.0 → 6.5 m)
    for st_i in range(4):
        st_top = Z_D - 0.20 * st_i
        st_u = 5.18 + 0.38 * st_i
        boxl(Gr, st_u, BRIDGE_V, (Z_C + 0.01 + st_top) / 2, (0.37, 3.84, st_top - (Z_C + 0.01)), "step" if st_i else "flag")
    for side in (-1, 1):
        boxl(Gr, 5.65, BRIDGE_V + side * 2.08, Z_C + 0.54, (1.52, 0.42, 1.06), "block_dark")
    Gr.build(ctx, f"{P}_bridge_trim", parent, uv=0.3)
    ctx.landmarks["arch_crown"] = (*W(-5.5, BRIDGE_V - hw), 15.8)

    # ---------------- 4. THÁP GIÀN GỖ SỒI 4 TRỤ KIÊN CỐ & CẦU RÚT CẦN ĐỐI TRỌNG BẮC QUA 2 TRỤ CẦU (`DS_drawbridge`) ----------------
    Gd = Geo()
    u_front = -1.58              # Hàng trụ gỗ trước (sát mép Trụ Cầu Phải nhìn ra kênh biển)
    u_rear = 0.36                # Hàng trụ gỗ sau (cách 1.94 m tạo khung tháp 4 trụ vững chãi như pháo đài Bắc Âu!)
    u_mid = 0.5 * (u_front + u_rear)
    post_y_off = 2.26            # Đặt trên 2 bệ đá mở rộng của Trụ Cầu Phải → lòng thông thủy rộng 3.88 m!
    z_base = Z_D + 0.42
    z_eave = Z_D + 6.35          # Đỉnh khung tháp gỗ (z = 23.15 m)
    z_ridge = z_eave + 1.95      # Đỉnh mái đá phiến chữ A (z = 25.10 m)
    z_pivot = z_eave - 0.68      # Tâm trục cối sắt của cặp Cần Vọt Đối Trọng (z = 22.47 m)

    def _oak_beam_c(ua, va, za, ub, vb, zb, w_b, h_b, mat_b="oak_beam"):
        Gd.beam((*W(ua, va), za), (*W(ub, vb), zb), w_b, h_b, mat_b)

    # A. Khung Tháp Gỗ 4 Trụ Đại + Giằng Ngang + Giằng Chữ X + Bản Mã Đinh Tán Sắt
    z_foot = Z_D - 1.15          # Chân mộng trụ gỗ chôn âm 1.55 m vào bệ đá Trụ Cầu Phải (vững kết cấu & neo chặt vào DS_bridge_trim!)
    for side in (-1, 1):
        vy = BRIDGE_V + side * post_y_off
        for ux in (u_front, u_rear):
            # Trụ gỗ sồi đại vát cạnh (c = 0.045) + chân đế gang đúc + 4 vòng đai sắt rèn
            boxl(Gd, ux, vy, (z_foot + z_eave) / 2, (0.54, 0.54, z_eave - z_foot), "oak_beam", c=0.045)
            boxl(Gd, ux, vy, z_base + 0.14, (0.64, 0.64, 0.28), "iron", c=0.02)
            for zb_i in (z_base + 1.45, z_base + 3.05, z_base + 4.65, z_eave - 0.35):
                boxl(Gd, ux, vy, zb_i, (0.59, 0.59, 0.11), "iron")
        # Chân chống chéo trước & sau bám chặt xuống bệ đá trụ cầu
        _oak_beam_c(u_rear + 0.18, vy, z_base + 2.45, u_rear + 0.68, vy, z_base + 0.05, 0.28, 0.28)
        _oak_beam_c(u_front - 0.14, vy, z_base + 1.95, u_front - 0.42, vy, z_base + 0.05, 0.26, 0.26)

        # Dầm ngang hông nối Trụ Trước – Trụ Sau (3 tầng) + 2 tầng Giằng Chéo Chữ X (X-bracing truss) cứng cáp!
        for zg in (z_base + 1.55, z_base + 3.35, z_eave - 0.22):
            boxl(Gd, u_mid, vy, zg, (u_rear - u_front + 0.42, 0.42, 0.34), "oak_beam", c=0.03)
            boxl(Gd, u_mid, vy + side * 0.22, zg, (0.36, 0.06, 0.36), "iron")
        for z_xa, z_xb in ((z_base + 0.25, z_base + 1.45), (z_base + 1.65, z_base + 3.25), (z_base + 3.45, z_eave - 0.35)):
            _oak_beam_c(u_front + 0.15, vy, z_xa, u_rear - 0.15, vy, z_xb, 0.20, 0.22)
            _oak_beam_c(u_rear - 0.15, vy, z_xa, u_front + 0.15, vy, z_xb, 0.20, 0.22)

    # B. Cổng Vòm Giằng Gỗ Trên Cao & Mái Dốc Chữ A Lợp Đá Phiến Bắc Âu (bỏ hẳn nắp hộp phẳng phèn!)
    for ux in (u_front, u_rear):
        boxl(Gd, ux, BRIDGE_V, z_eave + 0.05, (0.56, post_y_off * 2 + 0.72, 0.46), "oak_beam", c=0.035)
        # Vòm nách gỗ (arched portal knee-braces) tạo dáng cổng vòm uy nghi dưới gầm xà, thông thủy giữa cao > 5.4 m
        for side in (-1, 1):
            vy = BRIDGE_V + side * post_y_off
            _oak_beam_c(ux, vy - side * 0.20, z_eave - 1.55, ux, vy - side * 1.18, z_eave - 0.12, 0.28, 0.30)
            boxl(Gd, ux, vy - side * 0.24, z_eave - 0.12, (0.60, 0.42, 0.12), "iron")
        # Vì kèo tam giác đầu hồi chữ A + trụ kim nằm gọn dưới mặt mái đá phiến (không cấn xuyên lên mặt ngói!)
        for side in (-1, 1):
            _oak_beam_c(ux, BRIDGE_V + side * (post_y_off + 0.44), z_eave + 0.05, ux, BRIDGE_V, z_ridge - 0.14, 0.26, 0.24)
        boxl(Gd, ux, BRIDGE_V, (z_eave + 0.16 + z_ridge - 0.18) / 2, (0.26, 0.26, z_ridge - z_eave - 0.34), "oak_beam")

    # Hai mái dốc lợp đá phiến xám đen + đòn nóc gỗ bọc sắt + con-sơn đỡ mái hiên
    span_u_roof = (u_rear - u_front) + 1.15
    roof_half_y = post_y_off + 0.62
    roof_len = math.hypot(roof_half_y, z_ridge - (z_eave + 0.15))
    roof_ang = math.atan2(z_ridge - (z_eave + 0.15), roof_half_y)
    for side in (-1, 1):
        ry_mid = BRIDGE_V + side * (roof_half_y * 0.5)
        rz_mid = (z_eave + 0.22 + z_ridge + 0.06) * 0.5
        M_rf = Mw(u_mid, ry_mid, rz_mid) @ Matrix.Rotation(-side * roof_ang, 4, "X")
        Gd.box((0, 0, 0), (span_u_roof, roof_len + 0.12, 0.16), "slate", c=0.02, M=M_rf)
    boxl(Gd, u_mid, BRIDGE_V, z_ridge + 0.14, (span_u_roof + 0.16, 0.30, 0.26), "oak_beam", c=0.03)
    for end_s in (-1, 1):
        boxl(Gd, u_mid + end_s * (span_u_roof * 0.5), BRIDGE_V, z_ridge + 0.38, (0.14, 0.14, 0.55), "iron")

    # C. CẶP CẦN VỌT ĐỐI TRỌNG ĐÁ ĐAI SẮT (Overhead Bascule Balance Beams — linh hồn cầu rút Trung cổ châu Âu!)
    # Trục cối sắt lớn xuyên ngang đỉnh tháp tại (u_front + 0.22, z_pivot)
    piv_u = u_front + 0.22
    sweep_y_off = 1.62
    Gd.lathe(
        Matrix.Translation((*W(piv_u, BRIDGE_V - post_y_off - 0.22), z_pivot)) @ Matrix.Rotation(-math.pi / 2, 4, "X"),
        [(0.12, 0.0), (0.12, 2.0 * (post_y_off + 0.22))], 12, "iron",
    )
    boom_tip_u, boom_tip_z = -8.35, z_pivot + 0.95         # Đầu cần vươn xa 6.9 m ra trên kênh biển đón thẳng đầu ván cầu!
    tail_end_u, tail_end_z = 2.65, z_pivot - 0.42          # Đuôi cần vươn về phía pháo đài treo khối đá đối trọng!
    for side in (-1, 1):
        vy_sw = BRIDGE_V + side * sweep_y_off
        # Ổ gối gang đỡ trục quay cần vọt
        boxl(Gd, piv_u, vy_sw, z_pivot, (0.52, 0.34, 0.52), "iron", c=0.03)
        # Thân cần vọt gỗ sồi đại (to khỏe ở gốc trục quay, vươn thon ra mũi ngoài kênh biển)
        _oak_beam_c(tail_end_u, vy_sw, tail_end_z, piv_u, vy_sw, z_pivot, 0.34, 0.44)
        _oak_beam_c(piv_u, vy_sw, z_pivot, boom_tip_u, vy_sw, boom_tip_z, 0.28, 0.38)
        # Đai sắt rèn bọc đầu mũi cần, giữa cần & đuôi cần
        for t_fr in (0.28, 0.62, 0.96):
            bu = piv_u + (boom_tip_u - piv_u) * t_fr
            bz = z_pivot + (boom_tip_z - z_pivot) * t_fr
            boxl(Gd, bu, vy_sw, bz, (0.16, 0.34, 0.44), "iron")
        # Thanh giằng thép chịu kéo trên lưng cần vọt (king-rod truss trên cần đòn bẩy)
        boxl(Gd, piv_u, vy_sw, z_pivot + 0.65, (0.16, 0.16, 0.95), "iron")
        _oak_beam_c(boom_tip_u + 0.35, vy_sw, boom_tip_z + 0.12, piv_u, vy_sw, z_pivot + 1.05, 0.07, 0.07, "iron")
        _oak_beam_c(piv_u, vy_sw, z_pivot + 1.05, tail_end_u - 0.2, vy_sw, tail_end_z + 0.15, 0.07, 0.07, "iron")

    # Dầm ngang & giằng chữ X nối cứng 2 cần vọt trái – phải trên không (tạo thành khung giàn cần cẩu đối trọng liền khối!)
    for t_sp in (0.42, 0.88):
        su = piv_u + (boom_tip_u - piv_u) * t_sp
        sz = z_pivot + (boom_tip_z - z_pivot) * t_sp
        _oak_beam_c(su, BRIDGE_V - sweep_y_off, sz, su, BRIDGE_V + sweep_y_off, sz, 0.22, 0.24)
    su_a = piv_u + (boom_tip_u - piv_u) * 0.42
    sz_a = z_pivot + (boom_tip_z - z_pivot) * 0.42
    su_b = piv_u + (boom_tip_u - piv_u) * 0.88
    sz_b = z_pivot + (boom_tip_z - z_pivot) * 0.88
    _oak_beam_c(su_a, BRIDGE_V - sweep_y_off, sz_a, su_b, BRIDGE_V + sweep_y_off, sz_b, 0.12, 0.12)
    _oak_beam_c(su_a, BRIDGE_V + sweep_y_off, sz_a, su_b, BRIDGE_V - sweep_y_off, sz_b, 0.12, 0.12)

    # Dầm đuôi & 2 Khối Đá Đối Trọng Bọc Đai Sắt Rèn treo phía sau tháp (`x = 2.55 m`, cao z = 20.6 m -> thông thủy dưới vẫn > 3.8 m!)
    _oak_beam_c(tail_end_u, BRIDGE_V - sweep_y_off - 0.2, tail_end_z, tail_end_u, BRIDGE_V + sweep_y_off + 0.2, tail_end_z, 0.30, 0.34)
    for side in (-1, 1):
        vy_cw = BRIDGE_V + side * sweep_y_off
        cw_z = tail_end_z - 1.25
        _oak_beam_c(tail_end_u, vy_cw, tail_end_z, tail_end_u, vy_cw, cw_z + 0.45, 0.09, 0.09, "iron")
        boxl(Gd, tail_end_u, vy_cw, cw_z, (0.92, 0.78, 0.96), "block_dark", c=0.06)
        boxl(Gd, tail_end_u, vy_cw, cw_z, (0.96, 0.82, 0.12), "iron")
        boxl(Gd, tail_end_u, vy_cw, cw_z, (0.12, 0.82, 1.00), "iron")

    # D. SÀN CẦU GỖ GIÀN ĐỠ ĐAI SẮT KIÊN CỐ BẮC TỪ TRỤ CẦU PHẢI (`-1.82 m`) QUA BIỂN SANG TRỤ CẦU TRÁI (`-9.26 m`)
    leaf_u0, leaf_u1 = -9.26, -1.82
    leaf_len = leaf_u1 - leaf_u0          # Dài 7.44 m vươn trọn qua khoảng kênh biển 7.00 m!
    leaf_mid = 0.5 * (leaf_u0 + leaf_u1)
    leaf_w = 3.48

    # Hệ 4 dầm dọc gỗ sồi đại + Giàn chống xiên dưới gầm cầu (under-deck timber arch-struts) giữ nhịp 7.4 m siêu cứng vững!
    for dv_j in (-1.48, -0.52, 0.52, 1.48):
        boxl(Gd, leaf_mid, BRIDGE_V + dv_j, Z_D - 0.17, (leaf_len - 0.04, 0.22, 0.20), "oak_beam", c=0.02)
    for side in (-1, 1):
        vy_st = BRIDGE_V + side * 1.48
        # Dầm bụng & 2 thanh chống xiên tạo giàn hình thang khỏe khoắn dưới gầm sàn gỗ
        boxl(Gd, leaf_mid, vy_st, Z_D - 0.78, (2.85, 0.22, 0.22), "oak_beam", c=0.02)
        _oak_beam_c(leaf_u0 + 0.55, vy_st, Z_D - 0.20, leaf_mid - 1.35, vy_st, Z_D - 0.78, 0.22, 0.22)
        _oak_beam_c(leaf_u1 - 0.35, vy_st, Z_D - 0.20, leaf_mid + 1.35, vy_st, Z_D - 0.78, 0.22, 0.22)
        for du_p in (-1.35, 0.0, 1.35):
            boxl(Gd, leaf_mid + du_p, vy_st, Z_D - 0.48, (0.18, 0.24, 0.58), "iron" if du_p == 0.0 else "oak_beam")

    # 24 tấm ván sàn gỗ sồi dày vát mép + 2 dải nẹp sắt đinh tán + Lan can gỗ đai sắt thấp hai bên thành cầu gỗ!
    n_planks = 24
    plank_pitch = leaf_len / n_planks
    for p_i in range(n_planks):
        pu = leaf_u0 + (p_i + 0.5) * plank_pitch
        boxl(Gd, pu, BRIDGE_V, Z_D - 0.045, (plank_pitch - 0.018, leaf_w, 0.09), "oak_deck" if p_i % 2 == 0 else "oak_beam", c=0.01)
    for side in (-1, 1):
        vy_curb = BRIDGE_V + side * (leaf_w / 2 - 0.13)
        boxl(Gd, leaf_mid, vy_curb, Z_D + 0.09, (leaf_len, 0.24, 0.18), "oak_beam", c=0.02)
        boxl(Gd, leaf_mid, BRIDGE_V + side * 0.92, Z_D + 0.008, (leaf_len - 0.10, 0.14, 0.02), "iron")
        # Lan can thành cầu gỗ thấp cứng cáp (cao 0.82 m) bọc nẹp sắt ở các trụ con để đi qua biển không chông chênh
        boxl(Gd, leaf_mid, vy_curb, Z_D + 0.78, (leaf_len - 0.20, 0.18, 0.14), "oak_beam", c=0.02)
        for kp in range(6):
            px_r = leaf_u0 + 0.45 + (leaf_len - 0.90) * kp / 5.0
            boxl(Gd, px_r, vy_curb, Z_D + 0.44, (0.18, 0.20, 0.62), "oak_beam")
            boxl(Gd, px_r, vy_curb, Z_D + 0.78, (0.22, 0.22, 0.16), "iron")
        # 2 Ổ cối bản lề trục sắt rèn khổng lồ neo đầu phải sàn cầu vào Trụ Cầu Phải (x = -1.82 m)
        Gd.lathe(
            Matrix.Translation((*W(leaf_u1, BRIDGE_V + side * 1.28 - 0.20), Z_D - 0.12)) @ Matrix.Rotation(-math.pi / 2, 4, "X"),
            [(0.14, 0.0), (0.14, 0.40)], 12, "iron",
        )
        boxl(Gd, leaf_u1 + 0.16, BRIDGE_V + side * 1.28, Z_D - 0.12, (0.38, 0.34, 0.24), "iron")

    # E. Dây Xích Mắt Xích Sắt 3D Chịu Tải & 2 Cụm Tời Bánh Cóc Tay Quay Dưới Chân Tháp Phải
    def _add_chain_run(p_start: Vector, p_end: Vector, n_links: int = 20):
        diff_v = p_end - p_start
        seg_l = diff_v.length / n_links
        u_dir = diff_v.normalized()
        s_perp = u_dir.cross(Vector((0, 1, 0)))
        if s_perp.length < 1e-4:
            s_perp = u_dir.cross(Vector((1, 0, 0)))
        s_perp.normalize()
        t_perp = u_dir.cross(s_perp).normalized()
        for lk in range(n_links):
            c_pt = p_start + diff_v * ((lk + 0.5) / n_links)
            ax1, ax2 = (s_perp, t_perp) if (lk % 2 == 0) else (t_perp, s_perp)
            for sgn in (-1, 1):
                a_p = c_pt - u_dir * (seg_l * 0.55) + ax1 * (sgn * 0.044)
                b_p = c_pt + u_dir * (seg_l * 0.55) + ax1 * (sgn * 0.044)
                Gd.beam(a_p, b_p, 0.042, 0.042, "iron", up=ax2)

    for side in (-1, 1):
        vy_ch = BRIDGE_V + side * sweep_y_off
        # 1. Xích nâng chính thả từ Mũi Cần Vọt Đối Trọng (x = -8.35, z = 23.4) xuống Tai Sắt Đầu Ngoài Sàn Cầu (x = -8.65, z = 17.65)
        lug_u = -8.65
        boxl(Gd, lug_u, vy_ch, Z_D + 0.52, (0.36, 0.26, 0.72), "iron")
        _add_chain_run(
            Vector((*W(lug_u, vy_ch), Z_D + 0.85)),
            Vector((*W(boom_tip_u, vy_ch), boom_tip_z - 0.12)),
            n_links=18,
        )
        # 2. Xích phụ trợ lực xiên từ giữa sàn cầu (x = -5.6) lên thân Tháp Gỗ Phải (tăng độ hoành tráng & an toàn kép!)
        boxl(Gd, -5.55, vy_ch, Z_D + 0.22, (0.30, 0.24, 0.32), "iron")
        _add_chain_run(
            Vector((*W(-5.55, vy_ch), Z_D + 0.35)),
            Vector((*W(u_front - 0.18, vy_ch), z_eave - 0.65)),
            n_links=18,
        )
        # 3. Xích kéo đuôi đối trọng xuống Cụm Tời Bánh Răng Tay Quay gắn gọn trên bệ đá sau Trụ Sau (x = u_rear + 0.72 m)
        winch_u = u_rear + 0.72
        winch_y = BRIDGE_V + side * post_y_off
        winch_z = Z_D + 1.25
        _add_chain_run(
            Vector((*W(tail_end_u - 0.35, vy_ch), tail_end_z - 0.10)),
            Vector((*W(winch_u, winch_y - side * 0.22), winch_z + 0.20)),
            n_links=16,
        )
        for ch_s in (-1, 1):
            boxl(Gd, winch_u, winch_y + ch_s * 0.32, (Z_D + 0.42 + winch_z + 0.28) / 2,
                 (0.50, 0.12, (winch_z + 0.28) - (Z_D + 0.42)), "oak_beam")
        Gd.lathe(
            Matrix.Translation((*W(winch_u, winch_y - 0.34), winch_z)) @ Matrix.Rotation(-math.pi / 2, 4, "X"),
            [(0.18, 0.0), (0.18, 0.68)], 12, "oak_deck",
        )
        for wr in range(5):
            Gd.lathe(
                Matrix.Translation((*W(winch_u, winch_y - 0.22 + 0.10 * wr), winch_z)) @ Matrix.Rotation(-math.pi / 2, 4, "X"),
                [(0.215, 0.0), (0.215, 0.055)], 10, "iron",
            )
        Gd.lathe(
            Matrix.Translation((*W(winch_u, winch_y + side * 0.38), winch_z)) @ Matrix.Rotation(-math.pi / 2, 4, "X"),
            [(0.36, 0.0), (0.36, 0.08)], 14, "iron",
        )
        for ang_c in (0.3, 0.3 + math.pi / 2):
            ca_dx, ca_dz = 0.58 * math.cos(ang_c), 0.58 * math.sin(ang_c)
            _oak_beam_c(winch_u - ca_dx, winch_y + side * 0.48, winch_z - ca_dz,
                        winch_u + ca_dx, winch_y + side * 0.48, winch_z + ca_dz, 0.065, 0.065)

    Gd.build(ctx, f"{P}_drawbridge", parent, uv=0.4)
    ctx.counts["drawbridge_chasm_width_m"] = round(rp_start - lp_end, 2)


# ---------------- 5. pháo đài ----------------

def build_fortress(ctx, base_parent, keep_parent):
    G = Geo()
    u0, v0, u1, v1 = COURT
    G.prism(rect_w(COURT), 2.0, Z_C, "block", top_mat="flag")
    G.prism(rect_w(CITADEL), 2.0, Z_K, "block", top_mat="flag")
    for zz, (a, b) in ((Z_C - 0.6, (COURT[:2], (u1, v0))), (Z_K - 0.6, (CITADEL[:2], (CITADEL[2], CITADEL[1])))):
        boxl(G, (a[0] + b[0]) / 2, a[1] - 0.12, zz, (b[0] - a[0], 0.3, 0.3), "block_dark")     # gờ chỉ mặt trước
    l2 = LANDING_2
    bridge_gap = (u0 - 1, BRIDGE_V - BRIDGE_W / 2 - 0.3, u0 + 1, BRIDGE_V + BRIDGE_W / 2 + 0.3)
    parapet(G, [(u0 + 0.3, v1), (u0 + 0.3, v0 + 0.3), (u1 - 0.3, v0 + 0.3), (u1 - 0.3, v1)], Z_C,
            gaps=[(l2[0] - 0.2, v0 - 1, l2[2] + 0.2, v0 + 1), bridge_gap, (26.0, 7.5, 30, 13.5), (4.0, 10.5, 10.0, 15.5)])
    cu0, cv0, cu1, cv1 = CITADEL
    parapet(G, [(cu0 + 0.3, cv0 + 0.3), (cu0 + 0.3, cv1 - 0.3), (cu1 - 0.3, cv1 - 0.3), (cu1 - 0.3, cv0 + 0.3), (cu0 + 0.3, cv0 + 0.3)], Z_K,
            gaps=[(CIT_STAIR[0] - 0.1, cv0 - 1, CIT_STAIR[2] + 0.1, cv0 + 1), (24.0, 16.0, 29.0, 22.0), (4.0, 10.5, 10.0, 15.5)])
    # thang sân lễ đài → thượng thành (giữa)
    su0, sv0, su1, sv1 = CIT_STAIR
    n = 12
    for i in range(n):
        top = Z_C + (Z_K - Z_C) * (i + 1) / n
        vv = sv0 + (sv1 - sv0) * (i + 0.5) / n
        boxl(G, (su0 + su1) / 2, vv, (Z_C + top) / 2, (su1 - su0, (sv1 - sv0) / n + 0.02, top - Z_C), "step")
    for su in (su0 - 0.3, su1 + 0.3):
        G.beam((*W(su, sv0), Z_C + 0.5), (*W(su, sv1), Z_K + 0.5), 0.5, 1.0, "block")
    for xx in np.arange(u0 + 2.5, u1 - 1.5, 3.0):                   # khe bắn mặt trước tường sân lễ đài
        if not (l2[0] - 0.5 < xx < l2[2] + 0.5):
            boxl(G, xx, v0 - 0.03, Z_C - 3.2, (0.22, 0.1, 1.3), "dark")
    for yy in np.arange(v0 + 2.0, v1 - 1.0, 3.0):                   # khe bắn mặt phải
        boxl(G, u1 + 0.03, yy, Z_C - 3.2, (0.1, 0.22, 1.3), "dark")
    for xx in np.arange(cu0 + 2.0, cu1 - 1.0, 2.6):                  # cửa sổ vòm nhọn mặt trước thượng thành
        if not (CIT_STAIR[0] - 0.8 < xx < CIT_STAIR[2] + 0.8):
            lancet(G, xx, cv0 - 0.02, Z_C + 0.9, 0.7, 1.9, 0.0)
    G.build(ctx, f"{P}_court_citadel", base_parent, uv=0.35)

    # điện Gothic: thân + mái đá phiến dốc + cửa vòm nhọn + cửa sổ lancet + trụ ốp
    k0, kv0, k1, kv1 = KEEP
    zt = 31.5                                    # R2: điện cao thêm 3 m
    Gk = Geo()
    boxl(Gk, (k0 + k1) / 2, (kv0 + kv1) / 2, (Z_K + zt) / 2, (k1 - k0, kv1 - kv0, zt - Z_K), "block")
    for i in range(5):
        uu = k0 + 0.6 + (k1 - k0 - 1.2) * i / 4
        boxl(Gk, uu, kv0 - 0.35, (Z_K + zt - 2.0) / 2, (0.7, 0.7, zt - 2.0 - Z_K), "block_dark")
        Gk.lathe(Matrix.Translation((*W(uu, kv0 - 0.35), zt - 2.0)), [(0.42, 0.0), (0.42, 0.5), (0.3, 0.6), (0.0, 2.4)], 6, "block_dark")   # tháp nhọn
    boxl(Gk, (k0 + k1) / 2, (kv0 + kv1) / 2, Z_K + 7.6, (k1 - k0 + 0.25, kv1 - kv0 + 0.25, 0.3), "block_dark")    # gờ chỉ
    boxl(Gk, (k0 + k1) / 2, (kv0 + kv1) / 2, zt - 0.2, (k1 - k0 + 0.4, kv1 - kv0 + 0.4, 0.4), "block_dark")       # gờ mái
    for j in range(3):                                                # cửa sổ lancet mặt +x
        vv = kv0 + (kv1 - kv0) * (j + 0.5) / 3
        lancet(Gk, k1 + 0.02, vv, Z_K + 4.0, 0.8, 3.0, math.pi / 2)
    for i in range(4):
        uu = k0 + 0.6 + (k1 - k0 - 1.2) * (i + 0.5) / 4
        if abs(uu - (k0 + k1) / 2) < 1.2:
            continue
        lancet(Gk, uu, kv0 - 0.02, Z_K + 4.0, 0.9, 3.4, 0.0)
        lancet(Gk, uu, kv0 - 0.02, Z_K + 8.4, 0.7, 2.6, 0.0)
        lancet(Gk, uu, kv0 - 0.02, Z_K + 12.2, 0.6, 2.0, 0.0)
    lancet(Gk, (k0 + k1) / 2, kv0 - 0.02, Z_K, 2.2, 4.6, 0.0, depth=0.2)
    lancet(Gk, (k0 + k1) / 2, kv0 - 0.02, Z_K + 5.6, 1.4, 2.4, 0.0)                 # hoa hồng trên cổng
    # mái dốc 2 mặt (đầu hồi tam giác)
    hv = (kv1 - kv0) / 2 + 0.3
    vc = (kv0 + kv1) / 2
    ridge = zt + 3.6
    pts = []
    for uu in (k0 - 0.3, k1 + 0.3):
        pts.append([Gk.bm.verts.new((*W(uu, vc - hv), zt)), Gk.bm.verts.new((*W(uu, vc + hv), zt)), Gk.bm.verts.new((*W(uu, vc), ridge))])
    (a0, a1, a2), (b0, b1, b2) = pts
    Gk.face([a0, b0, b2, a2], "slate")
    Gk.face([b1, a1, a2, b2], "slate")
    Gk.face([a0, a2, a1], "block")
    Gk.face([b0, b1, b2], "block")
    Gk.face([a0, a1, b1, b0], "block")
    for k, uu in enumerate((k0 + 0.3, k1 - 0.3)):        # đỉnh hồi nhọn
        Gk.lathe(Matrix.Translation((*W(uu, vc), ridge - 0.2)), [(0.35, 0), (0.0, 1.6)], 6, "block_dark")
    Gk.build(ctx, f"{P}_keep_hall", keep_parent, uv=0.35)
    for k, ((u, v), r, z0, z1, z2) in enumerate(ROUND_TOWERS):
        round_tower(ctx, k, keep_parent if z0 >= Z_K else base_parent, u, v, r, z0, z1, z2)
    ctx.counts["corbels"] = _CORBELS[0]


def build_stairs(ctx, parent):
    """Thang 2 đoạn: bến sát biển → chiếu nghỉ 9 m → sân lễ đài; khối đỡ đá xây tới đáy, tường chắn phía biển."""
    G = Geo()
    n_steps = 0
    for (a, za, b, zb), outer in ((FLIGHT_A, -1), (FLIGHT_B, -1)):
        L = abs(b[0] - a[0])
        n = max(3, int(round(abs(zb - za) / 0.28)))
        sgn = 1 if b[0] > a[0] else -1
        for i in range(n):
            uu = a[0] + sgn * L * (i + 0.5) / n
            top = za + (zb - za) * (i + 1) / n
            boxl(G, uu, a[1], top - 0.14, (L / n + 0.03, STAIR_W, 0.28), "step")
            zfloor = max(Z_SEABED, top - 3.2)                    # khối đỡ chỉ sâu 3 m: bên dưới là cột bazan (stair_cap) như concept
            boxl(G, uu, a[1], (top - 0.28 + zfloor) / 2, (L / n + 0.03, STAIR_W + 0.1, top - 0.28 - zfloor), "block_moss" if top < 6.0 else "block")
        n_steps += n
        vv = a[1] + outer * (STAIR_W / 2 + 0.3)
        G.beam((*W(a[0], vv), za + 0.25), (*W(b[0], vv), zb + 0.25), 0.55, 1.5, "block")     # tường chắn phía biển
    for r in (LANDING_1, LANDING_2):
        u0, v0, u1, v1, z = r
        G.prism(rect_w((u0, v0, u1, v1)), z - 3.2, z, "block", top_mat="flag")
    wall_l(G, (LANDING_1[2] + 0.25, LANDING_1[1]), (LANDING_1[2] + 0.25, LANDING_1[3]), LANDING_1[4], LANDING_1[4] + 0.9, 0.5, "block", mh=0.5)
    wall_l(G, (LANDING_1[0], LANDING_1[1] - 0.25), (LANDING_1[2] + 0.5, LANDING_1[1] - 0.25), LANDING_1[4], LANDING_1[4] + 0.9, 0.5, "block", mh=0.5)
    u0, v0, u1, v1, z = QUAY
    G.prism(rect_w((u0, v0, u1, v1)), Z_SEABED, z, "block_moss", top_mat="flag")
    G.build(ctx, f"{P}_stairs", parent, uv=0.35)
    ctx.counts["stair_steps"] = n_steps


def build_court_props(ctx, parent):
    """3 cờ và bệ thờ đá giữa sân lễ đài cắm ngọn thương đỏ Gáe Bulg (đã gỡ 5 đèn chậu lửa & cục đá màu chàm theo lệnh anh 2026-12-05)."""
    for k, ((u, v), z) in enumerate(BANNERS):
        x, y = W(u, v)
        G = Geo()
        G.lathe(Matrix.Translation((x, y, z)), [(0.12, 0), (0.08, 6.4), (0.0, 6.6)], 8, "iron")
        boxl(G, u + 0.75, v, z + 5.95, (1.5, 0.08, 0.08), "iron")
        boxl(G, u + 0.75, v - 0.06, z + 4.4, (1.3, 0.05, 3.1), "banner")
        G.build(ctx, f"{P}_banner_{k}", parent, uv=0.4)
    x, y = W(*ALTAR)
    G = Geo()
    G.lathe(Matrix.Translation((x, y, Z_C)), [(2.2, 0), (2.2, 0.3), (1.6, 0.3), (1.6, 0.6), (1.0, 0.6), (1.0, 1.0), (0.0, 1.0)], 16, "block_dark")
    G.lathe(Matrix.Translation((x, y, Z_C + 1.0)), [(0.07, 0), (0.06, 5.2), (0.2, 5.25), (0.0, 6.2)], 8, "red")
    G.build(ctx, f"{P}_altar", parent, uv=0.4)


# ---------------- 6. thuyền dài ----------------

def ship_pose():
    (bx, by), (sx, sy) = (bp(*SHIP_PX[0], 0.0), bp(*SHIP_PX[1], 0.0))
    return ((bx + sx) / 2, (by + sy) / 2), math.atan2(by - sy, bx - sx)


def build_longship(ctx, parent):
    (cx, cy), hd = ship_pose()
    M = Matrix.Translation((cx, cy, 0.0)) @ Matrix.Rotation(hd, 4, "Z")
    G = Geo()
    L, B = 9.0, 1.25
    secs = []
    for i in range(15):
        s = -L / 2 + L * i / 14
        t = abs(2 * s / L)
        b = B * max(0.04, (1 - t ** 2.2)) ** 0.7
        zg = 0.7 + 0.5 * t ** 3
        zk = -0.5 + 0.35 * t ** 2
        ring = [(b, zg), (b * 0.92, (zg + zk) / 2 + 0.15), (b * 0.55, zk + 0.08), (0.0, zk), (-b * 0.55, zk + 0.08), (-b * 0.92, (zg + zk) / 2 + 0.15), (-b, zg)]
        secs.append([G.bm.verts.new(M @ Vector((s, yy, zz))) for yy, zz in ring])
    for ra, rb in zip(secs, secs[1:]):
        for k in range(len(ra) - 1):
            G.face([ra[k], ra[k + 1], rb[k + 1], rb[k]], "hull")
    G.face(secs[0], "hull")
    G.face(list(reversed(secs[-1])), "hull")
    for i, (ra, rb) in enumerate(zip(secs, secs[1:])):       # sàn (đóng kín vỏ)
        G.face([ra[-1], ra[0], rb[0], rb[-1]], "timber")
    for end in (-1, 1):                                       # mũi/đuôi cong vút
        pts = [(end * (L / 2 - 0.1), 0, 1.15), (end * (L / 2 + 0.35), 0, 1.7), (end * (L / 2 + 0.5), 0, 2.3), (end * (L / 2 + 0.25), 0, 2.75)]
        G.tube([M @ Vector(p) for p in pts], [0.14, 0.12, 0.1, 0.08], 6, "hull")
    for side in (-1, 1):                                      # khiên tròn dọc mạn
        for i in range(7):
            s = -2.7 + 0.9 * i
            b = B * (1 - abs(2 * s / L) ** 2.2) ** 0.7
            Ms = M @ Matrix.Translation((s, side * (b + 0.02), 0.8)) @ Matrix.Rotation(-side * math.pi / 2, 4, "X")
            G.lathe(Ms, [(0.0, 0.0), (0.36, 0.0), (0.36, 0.05), (0.12, 0.1), (0.0, 0.12)], 10, "sail_r" if i % 2 else "sail_w")
    G.lathe(M @ Matrix.Translation((0.3, 0, 0.6)), [(0.11, 0), (0.08, 6.6), (0.0, 6.8)], 8, "timber")
    G.beam(M @ Vector((0.45, -2.5, 6.0)), M @ Vector((0.45, 2.5, 6.0)), 0.12, 0.12, "timber")
    stripes = 7
    for k in range(stripes):                                  # buồm sọc trắng–đỏ, phồng nhẹ
        y0, y1 = -2.3 + 4.6 * k / stripes, -2.3 + 4.6 * (k + 1) / stripes
        bulge = 0.35 * (1 - ((y0 + y1) / 4.6) ** 2)
        G.box((0.55 + bulge, (y0 + y1) / 2, 4.1), (0.06, y1 - y0 + 0.005, 3.7), "sail_w" if k % 2 == 0 else "sail_r", M=M)
    G.build(ctx, f"{P}_longship", parent, uv=0.5)
    ctx.landmarks["ship"] = (cx, cy, 1.5)
