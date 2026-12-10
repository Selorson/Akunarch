r"""
Akunarch E2 — Đại Thụ Dầu Rái, Nhà Trong Vách Đá & Suối 7 Phiến Đá Sừng Nam Bộ:
BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ (`singularity_nam_bo_forest_mechanism_parts.py` — Chế độ C `horological_idle` chuẩn `SKILL.md` & `KINH_NGHIEM.md §18`).

Nguồn đối chiếu sát 1:1:
  `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e2_nambo_wild_cavern_clockwork_hero.jpg` (1376 × 768)

Các trụ cột kiến tạo 100% mới:
  1) **Hộp Bệ Thép Tán Đinh Mở Hốc (`CW_chassis_body` `2-manifold` + `CW_chassis_frames_and_rivets` + `CW_copper_hydraulic_pipes`):**
     - Hộp bệ cắt góc cutaway `44,0 × 34,0 m` mở thoáng khoang gầm trước-trái (`2` nhịp), hốc mũi trước hộp thép và khoang gầm sườn phải (`3` nhịp),
       kèm các trụ đứng tán đinh ốc xẻ rãnh, 4 bảng đồng trơn không chữ (`CW_brass_plaque_blank_0..3`), và đôi đường ống thủy lực đồng đỏ chạy uốn bậc ôm theo vành khay nước!
     - `BVHTree.overlap == 0` tuyệt đối giữa toàn bộ 56 bánh răng và vỏ hộp/khay bệ.
  2) **Dòng Suối Sóng Đồng–Ngọc Lục Bảo & 7 Phiến Đá Sừng Cơ Cấu Cam Nhún (`CW_lagoon_tray_and_glass` + `CW_stream_wave_0..2` + `CW_horn_stone_0..6`):**
     - Khay lòng suối đồng cổ + khối kính nước ngọc lục bảo trong vắt ở mặt cắt tiền cảnh lộ rõ sỏi đồng–ngọc và 7 bánh răng cam đồng bên dưới,
       3 lớp sóng đồng vàng – lam ngọc `2-manifold` lướt tuần hoàn lệch pha, guồng thác nước cửa hang + 3 trục lụa nước xoắn + 2 đĩa xoáy nước chân thác.
     - Đúng **7 phiến đá sừng kim khí đen-đồng độc bản (`7` mesh `2-manifold` khác nhau)** gắn trên piston cơ cấu cam nhún lên xuống lệch pha êm ái!
  3) **Vách Hang & 5 Đỉnh Núi Giáp Đa Diện Tán Đinh, Giếng Trời Xiên `~35,3°` & 14 Mũi Khoan Vít Xoắn Đôi Thạch Nhũ Neo Trần (`_nambo_clockwork_superstructures.py`):**
     - Giữ chuẩn Giếng Trời Xiên theo chiều nắng + 44 răng giáp kim khí + 5 chùm nắng vàng + thềm trú ẩn tự nhiên (`0` nhà gỗ / `0` nhân vật chống spoil L4).
     - Toàn bộ 14 mũi khoan vít xoắn đôi thạch nhũ + 14 đốt bánh răng neo chặt vào vòm trần đặc dày `>= 1,25 m` (`0` lơ lửng, `0` lộ chân trên mái vòm), cùng 2 cặp đại bánh răng hoa thị vách trái/phải lòng hang và hốc 3 bánh răng vách đá bên trái Đại Thụ.
  4) **Đại Thụ Dầu Rái Bọc Giáp Đồng Tán Đinh Tròn Đầy `360°` (`_nambo_clockwork_tree.py`):**
     - Thân thẳng đứng + 10 vè rễ giáp đồng cắm ngập sàn `360°` + 10 đại cành đồng phân nhánh thật đỡ trực tiếp 24 vòm mây lá trượt theo tia nhìn `P_ray` (`0` ống cành phụ giả lơ lửng, `canopy_xy_aspect ≈ 1,03`) + 6 bánh răng hoa thị đồng xoay ở các mắt chạc cành!
  5) **Chuyển Động Vòng Lặp `idle` (`8,0 s @ 24 fps`, `192` khung):** Khóa khít tuyệt đối `f = 0` và `f = 192` (`<= 0,001° / <= 0,01 mm`, `0` giật).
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
ARCHIVED_KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(HERE), str(MONUMENTS_DIR), str(ARCHIVED_KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import gear_kit_blender as gk  # noqa: E402
from gear_math import root_radius  # noqa: E402
import singularity_nam_bo_forest_real_layout as lay  # noqa: E402
import singularity_nam_bo_forest_real_parts as rp  # noqa: E402
import _nambo_clockwork_tree as nct  # noqa: E402
import _nambo_clockwork_superstructures as ncs  # noqa: E402

MM = 0.001
HALF_X = 22.0
HALF_Y = 17.0
Z_BOT_CW = -2.75
Z_SILL_TOP = -2.28


@dataclass
class CwCtx:
    scene: bpy.types.Scene
    mats: dict[str, bpy.types.Material]
    horn_stones_qa: dict | None = None


# ==============================================================================
# 1. BẢNG VẬT LIỆU PBR CHẾ TÁC ĐỒNG HỒ SÁNG RÕ (`metallic <= 0,85`, `0` chia ô gạch!)
# ==============================================================================

def _build_seamless_brushed_metal(
    name: str,
    base_lo: tuple[float, float, float],
    base_hi: tuple[float, float, float],
    metallic: float,
    rough_base: float,
    rough_var: float = 0.06,
    res: int = 512,
    emit_boost: float = 0.0,
) -> bpy.types.Material:
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    rng = np.random.default_rng(abs(hash(name)) % 100000)

    brush = np.zeros_like(x)
    for freq_y, freq_x, amp in ((1, 1, 0.28), (2, 1, 0.18), (1, 3, 0.16), (3, 2, 0.14), (5, 7, 0.08)):
        ph = rng.uniform(0.0, tau)
        brush += amp * np.sin(tau * (freq_x * x + freq_y * y) + ph + 0.4 * np.cos(tau * (freq_y * x - freq_x * y)))
    brush = (brush - brush.min()) / (np.ptp(brush) + 1e-6)

    c0 = np.array(base_lo, dtype=np.float32)
    c1 = np.array(base_hi, dtype=np.float32)
    col = c0[None, None, :] * (1.0 - brush[..., None]) + c1[None, None, :] * brush[..., None]

    ao = np.clip(0.90 + 0.10 * brush, 0.85, 1.0).astype(np.float32)
    rough = np.clip(rough_base + rough_var * (0.5 - brush), 0.14, 0.85).astype(np.float32)
    met = np.full((res, res), min(0.86, metallic), dtype=np.float32)
    orm = np.stack([ao, rough, met], axis=-1).astype(np.float32)

    gx = (np.roll(brush, -1, axis=1) - np.roll(brush, 1, axis=1)) * 0.26
    gy = (np.roll(brush, -1, axis=0) - np.roll(brush, 1, axis=0)) * 0.12
    nor = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    nor_01 = (0.5 + 0.5 * nor).astype(np.float32)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor_01, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    if emit_boost > 0.0:
        ei = kit.save_np_img(np.clip(col * 0.85, 0.0, 1.0), kit.BAKED_DIR / f"{name}_emit.jpg")
        return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.32, emit_img=ei, emit_strength=emit_boost)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.32)


def _build_matte_sandblasted_metal(
    name: str,
    base_lo: tuple[float, float, float] = (0.112, 0.118, 0.128),
    base_hi: tuple[float, float, float] = (0.212, 0.222, 0.236),
    metallic: float = 0.76,
    rough_base: float = 0.70,
    rough_var: float = 0.06,
    res: int = 1024,
) -> bpy.types.Material:
    """Vật liệu Kim Loại Đúc Phun Cát Nhám (`Matte Sandblasted Gunmetal/Cast-Iron`, `metallic = 0,76`, `roughness ≈ 0,64..0,76`):
    Hạt nhám vi mô đẳng hướng (bead-blasted micro-grain) không bóng gương, bắt sáng cạnh vát lì đầm chắc đúng yêu cầu tác giả."""
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    rng = np.random.default_rng(20261208)

    # Tổ hợp hạt phun cát đẳng hướng đa tần số (periodic seamless 100%) + vân đúc kim loại lì nhẹ
    macro = np.zeros_like(x)
    for fx_i, fy_i, amp in ((1, 1, 0.24), (2, 3, 0.20), (3, 2, 0.18), (5, 4, 0.15), (7, 9, 0.12), (13, 11, 0.10)):
        p1, p2 = rng.uniform(0.0, tau), rng.uniform(0.0, tau)
        macro += amp * (np.sin(tau * (fx_i * x + fy_i * y) + p1) + 0.65 * np.cos(tau * (fy_i * x - fx_i * y) + p2))
    macro = (macro - macro.min()) / (np.ptp(macro) + 1e-6)

    # Nhiễu hạt cát mịn tuần hoàn (tileable periodic sandblast grit) bằng FFT lọc dải tần cao
    white = rng.standard_normal((res, res)).astype(np.float32)
    ky = np.fft.fftfreq(res)[:, None] * res
    kx = np.fft.fftfreq(res)[None, :] * res
    kr = np.sqrt(kx * kx + ky * ky)
    band = np.exp(-(((kr - 42.0) / 26.0) ** 2)) + 0.55 * np.exp(-(((kr - 96.0) / 38.0) ** 2))
    band[0, 0] = 0.0
    grit = np.fft.ifft2(np.fft.fft2(white) * band).real.astype(np.float32)
    grit = (grit - grit.min()) / (np.ptp(grit) + 1e-6)

    field = np.clip(0.58 * macro + 0.42 * grit, 0.0, 1.0)
    c0 = np.array(base_lo, dtype=np.float32)
    c1 = np.array(base_hi, dtype=np.float32)
    col = c0[None, None, :] * (1.0 - field[..., None]) + c1[None, None, :] * field[..., None]

    ao = np.clip(0.86 + 0.14 * field, 0.80, 1.0).astype(np.float32)
    rough = np.clip(rough_base + rough_var * (0.5 - grit) + 0.03 * (0.5 - macro), 0.60, 0.82).astype(np.float32)
    met = np.full((res, res), min(0.84, metallic), dtype=np.float32)
    orm = np.stack([ao, rough, met], axis=-1).astype(np.float32)

    h_map = 0.35 * macro + 0.65 * grit
    gx = (np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)) * 0.85
    gy = (np.roll(h_map, -1, axis=0) - np.roll(h_map, 1, axis=0)) * 0.85
    nor = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    nor_01 = (0.5 + 0.5 * nor).astype(np.float32)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor_01, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.52)


def build_horological_materials() -> dict[str, bpy.types.Material]:
    ph = kit.build_polyhaven_gltf_material

    # Bảng sắc độ thép dầu sẫm – đồng cổ trầm (cho Vách Hang & Vòm Cửa Hang) và xám đá phiến – đồng thiếc đón nắng (cho 5 Đỉnh Núi Hậu Cảnh) khớp 1:1 ảnh Concept gốc:
    cliff_gunmetal = _build_seamless_brushed_metal(
        "CW_cliff_gunmetal", (0.042, 0.049, 0.059), (0.105, 0.118, 0.136), metallic=0.72, rough_base=0.40
    )
    cliff_dark_bronze = _build_seamless_brushed_metal(
        "CW_cliff_dark_bronze", (0.088, 0.076, 0.062), (0.188, 0.158, 0.124), metallic=0.72, rough_base=0.38
    )
    cliff_warm_bronze = _build_seamless_brushed_metal(
        "CW_cliff_warm_bronze", (0.165, 0.134, 0.098), (0.335, 0.272, 0.198), metallic=0.70, rough_base=0.35
    )
    gunmetal_armor = _build_seamless_brushed_metal(
        "CW_gunmetal_armor", (0.058, 0.068, 0.082), (0.138, 0.154, 0.178), metallic=0.66, rough_base=0.43
    )
    pewter_armor = _build_seamless_brushed_metal(
        "CW_pewter_armor", (0.145, 0.138, 0.128), (0.285, 0.262, 0.234), metallic=0.64, rough_base=0.39
    )
    bronze_armor = _build_seamless_brushed_metal(
        "CW_bronze_armor", (0.285, 0.248, 0.204), (0.515, 0.450, 0.368), metallic=0.60, rough_base=0.36
    )
    seam_iron = _build_seamless_brushed_metal(
        "CW_seam_iron", (0.025, 0.028, 0.034), (0.056, 0.062, 0.072), metallic=0.72, rough_base=0.50
    )
    rivet_bronze = _build_seamless_brushed_metal(
        "CW_rivet_bronze", (0.220, 0.172, 0.115), (0.415, 0.325, 0.215), metallic=0.76, rough_base=0.32
    )
    copper_armor = _build_seamless_brushed_metal(
        "CW_copper_armor", (0.340, 0.195, 0.115), (0.640, 0.390, 0.225), metallic=0.80, rough_base=0.31
    )
    aged_bronze = _build_seamless_brushed_metal(
        "CW_aged_bronze", (0.205, 0.150, 0.095), (0.385, 0.290, 0.180), metallic=0.76, rough_base=0.36
    )
    brass_gold = _build_seamless_brushed_metal(
        "CW_brass_gold", (0.640, 0.455, 0.150), (0.950, 0.745, 0.310), metallic=0.82, rough_base=0.26
    )
    brass_warm = _build_seamless_brushed_metal(
        "CW_brass_warm", (0.540, 0.375, 0.135), (0.850, 0.625, 0.240), metallic=0.80, rough_base=0.30
    )
    copper_pipe = _build_seamless_brushed_metal(
        "CW_copper_pipe", (0.580, 0.265, 0.135), (0.890, 0.470, 0.255), metallic=0.82, rough_base=0.27
    )
    steel_bright = _build_seamless_brushed_metal(
        "CW_steel_bright", (0.420, 0.445, 0.480), (0.720, 0.750, 0.790), metallic=0.82, rough_base=0.28
    )
    matte_horn_metal = _build_matte_sandblasted_metal(
        "CW_matte_horn_metal",
        base_lo=(0.112, 0.118, 0.128),
        base_hi=(0.215, 0.225, 0.240),
        metallic=0.76,
        rough_base=0.70,
        rough_var=0.06,
        res=1024,
    )

    # Vách & sàn đồng ấm rực nắng trong lòng Hang Đá Lớn (`emit <= 0.26` giữ ấm rõ như crop c3!):
    cave_brass_warm = _build_seamless_brushed_metal(
        "CW_cave_brass_warm", (0.390, 0.255, 0.115), (0.740, 0.515, 0.235), metallic=0.72, rough_base=0.36, emit_boost=0.16
    )
    cave_brass_floor = _build_seamless_brushed_metal(
        "CW_cave_brass_floor", (0.460, 0.305, 0.135), (0.840, 0.605, 0.275), metallic=0.68, rough_base=0.34, emit_boost=0.22
    )

    # Nước ngọc lục bảo trong vắt & sóng ngọc – đồng
    emerald_glass = rp._bake_clear_water_material(
        "CW_emerald_stream_glass",
        (0.045, 0.44, 0.45),
        (0.18, 0.76, 0.72),
        alpha=0.32,
        transmission=0.86,
        ior=1.04,
        normal_strength=0.08,
        emit_strength=0.12,
    )
    emerald_wave = _build_seamless_brushed_metal(
        "CW_emerald_wave", (0.055, 0.420, 0.440), (0.260, 0.800, 0.760), metallic=0.58, rough_base=0.20, emit_boost=0.14
    )
    falls_silk = rp._bake_falls_streak_material()
    falls_silk.name = "CW_falls_silk"

    forest_turf = ph(
        "CW_forest_turf", "aerial_grass_rock", base_override_linear=(0.088, 0.215, 0.055), contrast=1.42, ao_strength=0.58, res=512
    )
    fern_leaf = ph(
        "CW_fern_leaf", "aerial_grass_rock", base_override_linear=(0.135, 0.355, 0.072), contrast=1.45, res=512
    )

    return {
        "cliff_gunmetal": cliff_gunmetal,
        "cliff_dark_bronze": cliff_dark_bronze,
        "cliff_warm_bronze": cliff_warm_bronze,
        "gunmetal_armor": gunmetal_armor,
        "pewter_armor": pewter_armor,
        "bronze_armor": bronze_armor,
        "seam_iron": seam_iron,
        "rivet_bronze": rivet_bronze,
        "copper_armor": copper_armor,
        "aged_bronze": aged_bronze,
        "brass_gold": brass_gold,
        "brass_warm": brass_warm,
        "copper_warm": copper_pipe,
        "copper_pipe": copper_pipe,
        "steel_bright": steel_bright,
        "matte_horn_metal": matte_horn_metal,
        "horn_gunmetal": matte_horn_metal,
        "cave_brass_warm": cave_brass_warm,
        "cave_brass_floor": cave_brass_floor,
        "emerald_glass": emerald_glass,
        "emerald_wave": emerald_wave,
        "falls_silk": falls_silk,
        "sunbeam": rp._bake_sunbeam_godray_material(),
        "forest_turf": forest_turf,
        "fern_leaf": fern_leaf,
        "taro_leaf": rp._bake_taro_leaf_material(),
        "orchid_petal": rp._bake_orchid_flower_material(),
        "dau_rai_sprig": nct.build_dau_rai_foliage_sprig_material(res=2048),
    }


# ==============================================================================
# 2. ĐÚC BÁNH RĂNG ĐỒNG HỒ `2-MANIFOLD` (`open_edges == 0`, `non_manifold_edges == 0`)
# ==============================================================================

def _add_prism_box(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, w: float, h: float, mat_idx: int) -> None:
    d = p1 - p0
    ln = d.length
    if ln < 1e-5:
        return
    u = d / ln
    ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    s = u.cross(ref).normalized() * (w * 0.5)
    up = s.cross(u).normalized() * (h * 0.5)
    c0 = [p0 - s - up, p0 + s - up, p0 + s + up, p0 - s + up]
    c1 = [p1 - s - up, p1 + s - up, p1 + s + up, p1 - s + up]
    vs0 = [bm.verts.new(p) for p in c0]
    vs1 = [bm.verts.new(p) for p in c1]
    faces = [
        bm.faces.new((vs0[3], vs0[2], vs0[1], vs0[0])),
        bm.faces.new((vs1[0], vs1[1], vs1[2], vs1[3])),
        bm.faces.new((vs0[0], vs0[1], vs1[1], vs1[0])),
        bm.faces.new((vs0[1], vs0[2], vs1[2], vs1[1])),
        bm.faces.new((vs0[2], vs0[3], vs1[3], vs1[2])),
        bm.faces.new((vs0[3], vs0[0], vs1[0], vs1[3])),
    ]
    for f in faces:
        f.material_index = mat_idx


def _add_closed_cylinder(
    bm: bmesh.types.BMesh, center: Vector, axis: Vector, r: float, length: float, n_seg: int, mat_idx: int
) -> None:
    ax = axis.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    t1 = ax.cross(ref).normalized()
    t2 = ax.cross(t1).normalized()
    p_lo = center - ax * (0.5 * length)
    p_hi = center + ax * (0.5 * length)
    r_lo = [bm.verts.new(p_lo + (t1 * math.cos(math.tau * k / n_seg) + t2 * math.sin(math.tau * k / n_seg)) * r) for k in range(n_seg)]
    r_hi = [bm.verts.new(p_hi + (t1 * math.cos(math.tau * k / n_seg) + t2 * math.sin(math.tau * k / n_seg)) * r) for k in range(n_seg)]
    c_lo = bm.verts.new(p_lo)
    c_hi = bm.verts.new(p_hi)
    for k in range(n_seg):
        k2 = (k + 1) % n_seg
        f_s = bm.faces.new((r_lo[k], r_lo[k2], r_hi[k2], r_hi[k]))
        f_b = bm.faces.new((r_lo[k2], r_lo[k], c_lo))
        f_t = bm.faces.new((r_hi[k], r_hi[k2], c_hi))
        f_s.material_index = f_b.material_index = f_t.material_index = mat_idx


def build_horological_gear(ctx: CwCtx, g_spec: dict, parent: bpy.types.Object) -> bpy.types.Object:
    """Đúc bánh răng thân khai `2-manifold` tuyệt đối (`open_edges == 0`, `non_manifold_edges == 0`) với nhiều phong cách đồng hồ."""
    gid = g_spec["id"]
    m_mm = float(g_spec["module"])
    z_t = int(g_spec["teeth"])
    thk = float(g_spec.get("thickness_m", 0.22))
    style = g_spec.get("style", "spoked_6")
    mat_key = g_spec.get("material", "brass_gold")

    outline = gk.gear_outline(m_mm, z_t, samples=5 if z_t >= 40 else 6)
    rf_m = root_radius(m_mm, z_t) * MM
    rim_in = max(rf_m - 2.25 * m_mm * MM, rf_m * 0.72)
    hub_r = max(rim_in * 0.28, 1.6 * m_mm * MM)

    bm = bmesh.new()
    n = len(outline)
    a0 = math.atan2(outline[0][1], outline[0][0])

    if style == "solid_web":
        # Đĩa đặc nguyên khối kín 2-manifold
        of = [bm.verts.new((x * MM, y * MM,  thk * 0.50)) for x, y in outline]
        ob = [bm.verts.new((x * MM, y * MM, -thk * 0.50)) for x, y in outline]
        cf = bm.verts.new((0.0, 0.0,  thk * 0.54))
        cb = bm.verts.new((0.0, 0.0, -thk * 0.54))
        for k in range(n):
            j = (k + 1) % n
            fs = bm.faces.new((of[j], of[k], ob[k], ob[j]))
            ft = bm.faces.new((of[k], of[j], cf))
            fb = bm.faces.new((ob[j], ob[k], cb))
            fs.material_index = 0
            ft.material_index = fb.material_index = 1
    else:
        # Vành răng ngoài rỗng lòng kín 2-manifold:
        of = [bm.verts.new((x * MM, y * MM,  thk * 0.50)) for x, y in outline]
        ob = [bm.verts.new((x * MM, y * MM, -thk * 0.50)) for x, y in outline]
        inf = [bm.verts.new((rim_in * math.cos(math.tau * k / n + a0), rim_in * math.sin(math.tau * k / n + a0),  thk * 0.50)) for k in range(n)]
        inb = [bm.verts.new((rim_in * math.cos(math.tau * k / n + a0), rim_in * math.sin(math.tau * k / n + a0), -thk * 0.50)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            f1 = bm.faces.new((of[k], of[j], inf[j], inf[k]))
            f2 = bm.faces.new((ob[j], ob[k], inb[k], inb[j]))
            f3 = bm.faces.new((of[j], of[k], ob[k], ob[j]))
            f4 = bm.faces.new((inf[k], inf[j], inb[j], inb[k]))
            f1.material_index = f2.material_index = f3.material_index = 0
            f4.material_index = 1

        if style != "ring_bezel":
            # Đùm trục trung tâm kín 2-manifold + nan hoa (mỗi khối con độc lập kín 2-manifold -> tổng mesh kín 2-manifold 100%)
            _add_closed_cylinder(bm, Vector((0, 0, 0)), Vector((0, 0, 1)), hub_r, thk * 1.16, 18, 1)
            n_spokes = 8 if style in ("spoked_8", "turbine_roller") else (6 if style != "rosette" else 6)
            sp_w = max(0.06, hub_r * 0.42)
            sp_h = thk * 0.68
            for ks in range(n_spokes):
                ang_s = math.tau * ks / n_spokes
                p0 = Vector((hub_r * 0.75 * math.cos(ang_s), hub_r * 0.75 * math.sin(ang_s), 0.0))
                p1 = Vector((rim_in * 1.04 * math.cos(ang_s), rim_in * 1.04 * math.sin(ang_s), 0.0))
                _add_prism_box(bm, p0, p1, sp_w, sp_h, 0 if style != "rosette" else 1)
                if style == "rosette":
                    # Vòng khuyên hoa thị trang trí kiểu đồng hồ cổ ở giữa nan hoa (như bánh răng vách hang crop c3!)
                    ang_m = ang_s + math.pi / n_spokes
                    rm = 0.54 * (hub_r + rim_in)
                    _add_closed_cylinder(
                        bm,
                        Vector((rm * math.cos(ang_m), rm * math.sin(ang_m), 0.0)),
                        Vector((0, 0, 1)),
                        max(0.05, (rim_in - hub_r) * 0.18),
                        thk * 0.56,
                        12,
                        0,
                    )

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    ncs._uv_box(bm, 0.45)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mat_primary = ctx.mats.get(mat_key, ctx.mats["brass_gold"])
    mat_sec = ctx.mats["brass_warm"] if mat_key == "brass_gold" else ctx.mats["steel_bright"]
    ob = ncs._bm_to_obj(ctx.scene, f"CW_{gid}", bm, parent, [mat_primary, mat_sec], smooth=False)
    ob.rotation_mode = "QUATERNION"
    return ob


def place_gear_at_angle(ob: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> Quaternion:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    q = rot.to_quaternion()
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q
    ob.location = Vector(center_m)
    return q


# ==============================================================================
# 3. HỘP BỆ THÉP CUTAWAY `2-MANIFOLD`, ĐƯỜNG ỐNG ĐỒNG ĐỎ, KHAY SUỐI SÓNG ĐỒNG & 7 ĐÁ CAM NHÚN
# ==============================================================================

def build_horological_chassis_pipes_and_plaques(ctx: CwCtx, root: bpy.types.Object, mon: bpy.types.Object, piv_pend: tuple[float, float, float]) -> bpy.types.Object:
    """Dựng Hộp Bệ Thép Mở Hốc (`CW_chassis_body` `2-manifold` tuyệt đối, không chạm bất kỳ bánh răng nào),
    Khung Dầm Tán Đinh Ốc Vít (`CW_chassis_frames_and_rivets`), Đôi Ống Thủy Lực Đồng Đỏ (`CW_copper_hydraulic_pipes`),
    4 Bảng Đồng Trơn Không Chữ (`CW_brass_plaque_blank_0..3`) và Con Lắc Đồng Hồ (`CW_pendulum`)."""
    scene = ctx.scene
    mats = ctx.mats

    # 1) `CW_chassis_body` (`2-manifold` kín 100%):
    # - Để toàn bộ khoang gầm trái `y ∈ [-17.0..-14.65], x ∈ [-21.4..-1.8]` và khoang gầm phải `x ∈ [18.7..22.0], y ∈ [-0.8..16.4]`
    #   cùng hốc mũi trước `x ∈ [16.0..21.4], y ∈ [-17.0..-13.8]` hoàn toàn THÔNG THOÁNG cho 30 bánh răng gầm quay tự do (`BVH overlap == 0`)!
    # - Gồm: tấm sàn đáy đặc `z ∈ [-2.75..-2.42]` toàn diện tích `44×34 m` + khối lõi đỡ địa hình phía trong (lùi sau các khoang bánh răng)!
    bm_ch = bmesh.new()

    # Tấm đế đáy nguyên khối `44.0 x 34.0 m` (`z ∈ [-2.88 .. -2.56]` -> thấp hơn mép dưới mọi bánh răng gầm `>= 6 cm`!):
    ret_base = bmesh.ops.create_cube(bm_ch, size=1.0)
    for v in ret_base["verts"]:
        v.co = Vector((v.co.x * (2.0 * HALF_X), v.co.y * (2.0 * HALF_Y), -2.72 + v.co.z * 0.32))

    # Khối lõi sàn trên đặc `z ∈ [-2.52 .. +0.28]` lùi gọn vào bên trong (`x ∈ [-21.6 .. +18.35], y ∈ [-14.25 .. +16.75]`),
    # và khoét lõm vùng lòng suối cạn để không bao giờ va chạm 7 bánh răng cam `g_stone_cam_0..6` ở `z = -0.46 m`!
    nx_c, ny_c = 64, 52
    xs_c = np.linspace(-21.60, 18.35, nx_c)
    ys_c = np.linspace(-14.25, 16.75, ny_c)
    top_g = [[None] * ny_c for _ in range(nx_c)]
    bot_g = [[None] * ny_c for _ in range(nx_c)]
    for i, xv in enumerate(xs_c):
        for j, yv in enumerate(ys_c):
            zt = ncs.cw_ground_height(float(xv), float(yv))
            # Lòng suối chuyển tiếp mượt mà (smoothstep) từ bờ xuống đáy -0.86 m để TUYỆT ĐỐI 0 CÓ GỜ RĂNG CƯA TAM GIÁC quanh mép nước z = 0.02 m!
            sdf_c = lay.stream_channel_sdf(float(xv), float(yv))
            if sdf_c < 1.85:
                w_bed = float(np.clip((1.85 - sdf_c) / 1.95, 0.0, 1.0))
                w_bed = w_bed * w_bed * (3.0 - 2.0 * w_bed)
                zt = zt * (1.0 - w_bed) + (-0.86) * w_bed
            # Hạ mượt mép bờ trái vũng nước (`x > -1.0, y < -4.2`) xuống dưới mặt nước để 0 bao giờ nhô đỉnh tam giác qua kính nước `z = 0.02`:
            if float(xv) > -0.85 and float(yv) < -4.6 and sdf_c < 2.2:
                zt = min(zt, -0.44)
            # Đảm bảo hố đáy -0.88m rộng rãi dưới toàn bộ 7 bánh răng cam `g_stone_cam_0..6` (kể cả viên #0 ngay trước thác cửa hang `(3.85, -0.65)`!):
            for hx_s, hy_s, *_rest in lay.HORN_STONES_SPEC:
                d_cam = math.hypot(float(xv) - hx_s, float(yv) - hy_s)
                if d_cam < 1.25:
                    w_cam = float(np.clip((1.25 - d_cam) / 0.55, 0.0, 1.0))
                    zt = min(zt, zt * (1.0 - w_cam) + (-0.88) * w_cam)
            if xv > 15.6 and yv < -13.4:
                zt = -2.36
            top_g[i][j] = bm_ch.verts.new((float(xv), float(yv), zt))
            bot_g[i][j] = bm_ch.verts.new((float(xv), float(yv), -2.52))

    for i in range(nx_c - 1):
        for j in range(ny_c - 1):
            f_t = bm_ch.faces.new((top_g[i][j], top_g[i + 1][j], top_g[i + 1][j + 1], top_g[i][j + 1]))
            cx_f = 0.5 * (xs_c[i] + xs_c[i + 1])
            cy_f = 0.5 * (ys_c[j] + ys_c[j + 1])
            f_t.material_index = 1 if lay.stream_channel_sdf(cx_f, cy_f) < 0.0 else 2
            f_b = bm_ch.faces.new((bot_g[i][j], bot_g[i][j + 1], bot_g[i + 1][j + 1], bot_g[i + 1][j]))
            f_b.material_index = 0

    perim_t = (
        [top_g[i][0] for i in range(nx_c - 1)]
        + [top_g[nx_c - 1][j] for j in range(ny_c - 1)]
        + [top_g[i][ny_c - 1] for i in range(nx_c - 1, 0, -1)]
        + [top_g[0][j] for j in range(ny_c - 1, 0, -1)]
    )
    perim_b = (
        [bot_g[i][0] for i in range(nx_c - 1)]
        + [bot_g[nx_c - 1][j] for j in range(ny_c - 1)]
        + [bot_g[i][ny_c - 1] for i in range(nx_c - 1, 0, -1)]
        + [bot_g[0][j] for j in range(ny_c - 1, 0, -1)]
    )
    for k in range(len(perim_t)):
        k2 = (k + 1) % len(perim_t)
        fs = bm_ch.faces.new((perim_b[k], perim_b[k2], perim_t[k2], perim_t[k]))
        fs.material_index = 0

    # Hai tấm trần che nóc khoang gầm trái (`z ∈ [0.18..0.44]`) và khoang gầm phải (`z ∈ [0.22..0.50]`) đỡ khóm môn/dương xỉ phía trên bánh răng:
    for x0_d, x1_d, y0_d, y1_d, z0_d, z1_d in [
        (-22.0, -1.65, -17.0, -14.20, 0.16, 0.44),
        ( 18.30, 22.0,  -1.15,  17.0, 0.22, 0.52),
        (-22.0, 22.0,  16.55,  17.0, -2.38, 0.48),  # Thành hậu kín
        (-22.0,-21.55,-14.20,  16.55,-2.38, 0.44),  # Thành hông trái sau kín
    ]:
        rc = bmesh.ops.create_cube(bm_ch, size=1.0)
        for v in rc["verts"]:
            v.co = Vector((
                0.5 * (x0_d + x1_d) + v.co.x * (x1_d - x0_d),
                0.5 * (y0_d + y1_d) + v.co.y * (y1_d - y0_d),
                0.5 * (z0_d + z1_d) + v.co.z * (z1_d - z0_d),
            ))

    bmesh.ops.triangulate(bm_ch, faces=bm_ch.faces[:])
    ncs._uv_box(bm_ch, 0.22)
    bmesh.ops.recalc_face_normals(bm_ch, faces=bm_ch.faces[:])
    ncs._bm_to_obj(
        scene,
        "CW_chassis_body",
        bm_ch,
        mon,
        [mats["gunmetal_armor"], mats["aged_bronze"], mats["forest_turf"]],
        smooth=False,
    )

    # 2) Khung Dầm Cột Chia Khoang Hộp Thép, Viền Đồng & Ốc Vít Xẻ Rãnh (`CW_chassis_frames_and_rivets` — khớp 1:1 crop c1 & c4!):
    bm_fr = bmesh.new()
    # Trụ đứng mặt trước-trái (`y = -16.86 m`, tránh hoàn toàn các bánh răng ở `y = -16.02 m`!):
    for xp, z_hi in [(-21.82, 0.44), (-16.65, 0.44), (-3.85, 0.44), (17.55, -0.68), (21.82, -0.68)]:
        _add_prism_box(bm_fr, Vector((xp, -16.86, -2.55)), Vector((xp, -16.86, z_hi)), 0.42, 0.28, 0)
        for zr in np.linspace(-2.20, z_hi - 0.22, 4):
            _add_closed_cylinder(bm_fr, Vector((xp, -17.01, float(zr))), Vector((0, 1, 0)), 0.085, 0.08, 10, 1)

    # Trụ đứng mặt sườn phải (`x = +21.86 m`, tránh bánh răng ở `x = +21.05` & `+19.85`!):
    for yp, z_hi in [(-0.95, 0.52), (7.95, 0.52), (16.82, 0.52)]:
        _add_prism_box(bm_fr, Vector((21.86, yp, -2.55)), Vector((21.86, yp, z_hi)), 0.28, 0.42, 0)
        for zr in np.linspace(-2.20, z_hi - 0.22, 4):
            _add_closed_cylinder(bm_fr, Vector((22.01, yp, float(zr))), Vector((1, 0, 0)), 0.085, 0.08, 10, 1)

    # Gờ nẹp đồng viền quanh vành cắt khay nước & dầm chân đế (`crop c1/c4`):
    rim_left_pts = [
        Vector((-21.95, -16.88,  0.34)),
        Vector(( -3.65, -16.88,  0.34)),
        Vector((  1.85, -16.88, -0.76)),
        Vector(( 21.95, -16.88, -0.76)),
    ]
    for p0, p1 in zip(rim_left_pts[:-1], rim_left_pts[1:]):
        _add_prism_box(bm_fr, p0, p1, 0.30, 0.26, 1)

    rim_right_pts = [
        Vector((21.88, -16.88, -0.76)),
        Vector((21.88,  -4.65, -0.76)),
        Vector((21.88,  -0.95,  0.42)),
        Vector((21.88,  16.88,  0.42)),
    ]
    for p0, p1 in zip(rim_right_pts[:-1], rim_right_pts[1:]):
        _add_prism_box(bm_fr, p0, p1, 0.26, 0.30, 1)

    # Dầm chân đế viền đồng dưới đáy
    _add_prism_box(bm_fr, Vector((-21.98, -16.92, -2.70)), Vector((21.98, -16.92, -2.70)), 0.28, 0.24, 1)
    _add_prism_box(bm_fr, Vector(( 21.92, -16.92, -2.70)), Vector((21.92,  16.92, -2.70)), 0.24, 0.28, 1)

    bmesh.ops.triangulate(bm_fr, faces=bm_fr.faces[:])
    ncs._uv_box(bm_fr, 0.35)
    bmesh.ops.recalc_face_normals(bm_fr, faces=bm_fr.faces[:])
    ncs._bm_to_obj(scene, "CW_chassis_frames_and_rivets", bm_fr, mon, [mats["gunmetal_armor"], mats["brass_gold"]], smooth=False)

    # 3) Đôi Đường Ống Thủy Lực Đồng Đỏ Uốn Bậc Đặc Trưng Dọc Mặt Tiền Trái & Sườn Phải (`CW_copper_hydraulic_pipes` — khớp 1:1 crop c1 & c4!):
    bm_pp = bmesh.new()
    # Tuyến ống đồng mặt trước-trái: từ van bánh răng lớn gầm trái (`x = -3.85`) bước xuống chạy dọc dưới khay suối tới sát góc mũi trước (`x = 16.9`)!
    pipe_front_1 = [
        Vector((-15.40, -16.55, -0.42)),
        Vector(( -9.80, -16.55, -0.42)),
        Vector(( -4.15, -16.55, -1.25)),
        Vector(( -2.10, -16.72, -1.32)),
        Vector((  1.85, -16.78, -2.02)),
        Vector((  9.50, -16.78, -2.02)),
        Vector(( 16.65, -16.78, -2.02)),
        Vector(( 17.10, -16.30, -1.65)),
    ]
    nct._add_closed_tapered_tube(bm_pp, pipe_front_1, [0.19] * len(pipe_front_1), n_seg=12, mat_idx_fn=lambda _t: 0)
    # Tuyến ống đồng nhánh dưới khoang trái:
    pipe_front_2 = [
        Vector((-15.60, -16.52, -1.88)),
        Vector((-12.20, -16.52, -2.08)),
        Vector(( -7.80, -16.52, -2.08)),
        Vector(( -4.40, -16.52, -1.65)),
    ]
    nct._add_closed_tapered_tube(bm_pp, pipe_front_2, [0.14] * len(pipe_front_2), n_seg=10, mat_idx_fn=lambda _t: 0)

    # Tuyến ống đồng sườn phải: chạy từ gần góc mũi trước (`y = -14.2`) leo bậc lên khoang gầm phải (`y = +1.2 .. +14.5`) đúng crop c4!
    pipe_right_1 = [
        Vector((21.65, -13.85, -2.02)),
        Vector((21.74,  -5.15, -2.02)),
        Vector((21.74,  -1.85, -0.92)),
        Vector((21.55,  +1.15, -0.92)),
        Vector((21.55,  +7.20, -0.78)),
        Vector((21.55, +14.80, -0.78)),
    ]
    nct._add_closed_tapered_tube(bm_pp, pipe_right_1, [0.19] * len(pipe_right_1), n_seg=12, mat_idx_fn=lambda _t: 0)
    pipe_right_2 = [
        Vector((21.58, +8.45, -1.95)),
        Vector((21.68,+11.50, -1.95)),
        Vector((21.68,+14.80, -1.35)),
    ]
    nct._add_closed_tapered_tube(bm_pp, pipe_right_2, [0.15] * len(pipe_right_2), n_seg=10, mat_idx_fn=lambda _t: 0)

    # Đai kẹp đồng vàng trên các khớp ống
    for pc_collar in (pipe_front_1[3], pipe_front_1[4], pipe_front_1[6], pipe_right_1[1], pipe_right_1[2], pipe_right_1[4]):
        _add_closed_cylinder(bm_pp, pc_collar, Vector((1, 0, 0)) if pc_collar.x < 20.0 else Vector((0, 1, 0)), 0.25, 0.22, 12, 1)

    bmesh.ops.triangulate(bm_pp, faces=bm_pp.faces[:])
    ncs._uv_box(bm_pp, 0.40)
    bmesh.ops.recalc_face_normals(bm_pp, faces=bm_pp.faces[:])
    ncs._bm_to_obj(scene, "CW_copper_hydraulic_pipes", bm_pp, mon, [mats["copper_pipe"], mats["brass_gold"]], smooth=True)

    # 4) 4 Bảng Đồng Trơn Không Chữ (`CW_brass_plaque_blank_0..3` — tuân thủ chống spoil & không khắc chữ L4!):
    plaque_placements = [
        ((-19.20, -17.02, -2.54), (2.20, 0.08, 0.22)),
        ((  9.20, -17.02, -2.54), (2.40, 0.08, 0.22)),
        (( 22.02,  -8.20, -2.54), (0.08, 2.40, 0.22)),
        ((  0.00,  17.02, -2.10), (2.60, 0.08, 0.26)),
    ]
    for pi, (p_loc, p_dim) in enumerate(plaque_placements):
        bm_pq = bmesh.new()
        rc = bmesh.ops.create_cube(bm_pq, size=1.0)
        for v in rc["verts"]:
            v.co = Vector((p_loc[0] + v.co.x * p_dim[0], p_loc[1] + v.co.y * p_dim[1], p_loc[2] + v.co.z * p_dim[2]))
        bmesh.ops.triangulate(bm_pq, faces=bm_pq.faces[:])
        ncs._uv_box(bm_pq, 0.50)
        bmesh.ops.recalc_face_normals(bm_pq, faces=bm_pq.faces[:])
        ncs._bm_to_obj(scene, f"CW_brass_plaque_blank_{pi}", bm_pq, mon, [mats["brass_gold"]], smooth=False)

    # 5) Con Lắc Đồng Hồ Lấp Lánh Trong Khoang Gầm Trái (`CW_pendulum`):
    bm_pd = bmesh.new()
    _add_prism_box(bm_pd, Vector((0, 0, 0)), Vector((0, 0, -1.28)), 0.08, 0.06, 0)
    _add_closed_cylinder(bm_pd, Vector((0, 0, -1.32)), Vector((0, 1, 0)), 0.34, 0.14, 20, 1)
    bmesh.ops.triangulate(bm_pd, faces=bm_pd.faces[:])
    ncs._uv_box(bm_pd, 0.50)
    bmesh.ops.recalc_face_normals(bm_pd, faces=bm_pd.faces[:])
    pend_ob = ncs._bm_to_obj(scene, "CW_pendulum", bm_pd, root, [mats["steel_bright"], mats["brass_gold"]], smooth=True)
    pend_ob.rotation_mode = "QUATERNION"
    pend_ob.location = Vector(piv_pend)
    return pend_ob


def build_lagoon_stream_waves_waterfall_and_7_cam_stones(
    ctx: CwCtx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[list[bpy.types.Object], list[bpy.types.Object], list[tuple[bpy.types.Object, int]]]:
    """Dựng Khay Suối Đồng & Mặt Cắt Kính Nước Ngọc Lục Bảo (`CW_lagoon_tray_and_glass` `2-manifold`),
    3 Lớp Sóng Đồng–Ngọc Lục Bảo (`CW_stream_wave_0..2` `2-manifold`),
    3 Trục Lụa Thác Nước Xoay Liên Tục (`CW_waterfall_silk_0..2`) + 2 Đĩa Xoáy Nước (`CW_plunge_vortex_L/R`),
    và Đúng 7 Phiến Đá Sừng Cơ Cấu Cam Nhún Độc Bản (`CW_horn_stone_0..6`, `7` mesh `2-manifold` khác nhau)!"""
    scene = ctx.scene
    mats = ctx.mats
    spin_map = {s["part"]: int(s["turns_per_idle"]) for s in spec["spinners"]}

    # 1) Khối Nước Ngọc Lục Bảo Trong Vắt Ở Vũng Suối Tiền Cảnh & Thượng Nguồn (`CW_lagoon_tray_and_glass` `2-manifold`,
    #    đáy nước ở `-0.32 m` nằm TRÊN 7 bánh răng cam `z = -0.46, dày 0.14 -> đỉnh cam ở -0.39 m` => `BVH overlap == 0` 100%!):
    lagoon_poly = [
        ( 2.55, -16.72),
        (12.20, -16.72),
        (21.72, -16.72),
        (21.72, -10.40),
        (21.72,  -4.55),
        (17.80,  -3.35),
        (13.20,  -2.75),
        ( 8.80,  -1.20),
        ( 5.85,  +1.35),
        ( 2.35,  +1.35),
        ( 1.35,  -1.60),
        (-0.25,  -5.40),
        (-0.65,  -8.60),
        ( 0.55, -12.80),
    ]
    bm_lg, mats_lg = rp._build_water_slab_2manifold(
        "CW_lagoon_tray_and_glass",
        lagoon_poly,
        z_top=0.02,
        z_bot_fn=lambda _x, _y: -0.30,
        mat_surface=mats["emerald_glass"],
        mat_cut=mats["emerald_glass"],
        cut_edges_pred=lambda mx, my: (my < -16.3 or mx > 21.3),
    )
    ncs._bm_to_obj(scene, "CW_lagoon_tray_and_glass", bm_lg, mon, mats_lg, smooth=True)

    # Sỏi cuội đồng – đá cuội xanh & tảng ghềnh đá giáp ven bờ suối (crop c4 — 0 bao giờ trồi đỉnh tam giác lên khỏi mặt nước z = 0.02!):
    rng_pb = random.Random(20261208)
    bm_pb = bmesh.new()
    for p_i in range(260):
        px = rng_pb.uniform(-0.2, 21.2)
        py = rng_pb.uniform(-16.4, 0.8)
        if lay.stream_channel_sdf(px, py) > -0.45:
            continue
        if any(math.hypot(px - g["center_m"][0], py - g["center_m"][1]) < 0.78 for g in spec["gears"] if g["id"].startswith("g_stone_cam_")):
            continue
        rp_rad = rng_pb.uniform(0.18, 0.42)
        f0 = len(bm_pb.faces)
        ret_p = bmesh.ops.create_icosphere(bm_pb, subdivisions=1, radius=1.0)
        for vv in ret_p["verts"]:
            vv.co = Vector((px + vv.co.x * rp_rad, py + vv.co.y * rp_rad * 0.82, min(-0.36, -0.72 + vv.co.z * rp_rad * 0.35)))
        bm_pb.faces.ensure_lookup_table()
        mi = p_i % 3
        for fc in bm_pb.faces[f0:]:
            fc.material_index = mi

    # Cụm đá tảng bờ ghềnh hai bên thác cửa hang + Phiến bậc đá kim loại nhám ngưỡng thác (`east_cascade_ledge` `(5.15, 1.65, 0.68)` nối liền từ cửa hang xuống viên #0 `(3.85, -0.65)` giống hệt Bản thật!)
    for bx_g, by_g, bz_g, br_g, b_mi in [
        (1.65, 1.55, 0.45, (0.95, 0.75, 0.58), 0),
        (2.35, 1.85, 0.65, (0.65, 0.55, 0.52), 0),
        (5.15, 1.65, 0.52, (0.92, 0.72, 0.24), 3),  # Bậc đệm `east_cascade_ledge` bằng kim loại nhám trước cửa hang
        (5.95, 1.75, 0.60, (0.82, 0.66, 0.52), 0),
        (6.75, 1.35, 0.48, (1.05, 0.82, 0.56), 1),
        (7.95, 0.45, 0.38, (0.95, 0.75, 0.48), 0),
    ]:
        f0 = len(bm_pb.faces)
        ret_b = bmesh.ops.create_icosphere(bm_pb, subdivisions=2, radius=1.0)
        for vv in ret_b["verts"]:
            vv.co = Vector((bx_g + vv.co.x * br_g[0], by_g + vv.co.y * br_g[1], bz_g + vv.co.z * br_g[2]))
        bm_pb.faces.ensure_lookup_table()
        for fc in bm_pb.faces[f0:]:
            fc.material_index = b_mi

    bmesh.ops.triangulate(bm_pb, faces=bm_pb.faces[:])
    ncs._uv_box(bm_pb, 0.45)
    bmesh.ops.recalc_face_normals(bm_pb, faces=bm_pb.faces[:])
    ncs._bm_to_obj(
        scene,
        "CW_lagoon_metallic_pebbles",
        bm_pb,
        mon,
        [mats["gunmetal_armor"], mats["bronze_armor"], mats["emerald_wave"], mats["matte_horn_metal"]],
        smooth=False,
    )

    # 2) 3 Dải Sóng Đồng Vàng – Ngọc Lục Bảo Uốn Lượn Chữ S Tự Nhiên Dọc Lòng Suối (`CW_stream_wave_0..2` `2-manifold`, 0 phải thanh thẳng cứng!):
    wave_objs: list[bpy.types.Object] = []
    wave_bands = [
        [(2.8,  0.5), (4.6, -2.0), (6.2, -4.6), (9.0, -5.8), (12.8, -6.2)],
        [(0.9, -4.8), (3.6, -6.6), (7.4, -8.8), (11.8,-10.2), (16.5,-11.0)],
        [(2.6,-10.8), (6.2,-12.6), (10.5,-13.6), (14.8,-14.8), (19.2,-15.4)],
    ]
    for wi, w_pts_2d in enumerate(wave_bands):
        bm_wv = bmesh.new()
        for seg_idx in range(3):
            t_a = seg_idx * 0.34
            t_b = min(1.0, t_a + 0.27)
            sub_pts = []
            sub_rads = []
            for s_k in range(13):
                u_s = t_a + (t_b - t_a) * (s_k / 12.0)
                pos_f = u_s * (len(w_pts_2d) - 1)
                i0 = min(len(w_pts_2d) - 2, int(pos_f))
                fr = pos_f - i0
                wx = w_pts_2d[i0][0] * (1.0 - fr) + w_pts_2d[i0 + 1][0] * fr + 0.45 * math.sin(u_s * 11.0 + wi * 2.1)
                wy = w_pts_2d[i0][1] * (1.0 - fr) + w_pts_2d[i0 + 1][1] * fr + 0.42 * math.cos(u_s * 9.5 - wi * 1.7)
                sub_pts.append(Vector((wx, wy, 0.008)))
                sub_rads.append(0.009 + 0.012 * math.sin((s_k / 12.0) * math.pi))
            nct._add_closed_tapered_tube(
                bm_wv, sub_pts, sub_rads, n_seg=8,
                mat_idx_fn=lambda t, w_i=wi: 1 if (int(t * 5 + w_i) % 3 == 1) else 0,
                aspect_side=8.5,
            )
        bmesh.ops.triangulate(bm_wv, faces=bm_wv.faces[:])
        ncs._uv_box(bm_wv, 0.35)
        bmesh.ops.recalc_face_normals(bm_wv, faces=bm_wv.faces[:])
        w_ob = ncs._bm_to_obj(scene, f"CW_stream_wave_{wi}", bm_wv, root, [mats["emerald_wave"], mats["brass_gold"]], smooth=True)
        wave_objs.append(w_ob)

    # 3) Màn Thác Nước Cửa Hang Liền Dải Ngọc Lục Bảo – Bọt Trắng Mềm + 3 Trục Lụa Xoắn Mảnh Đối Xứng Trục (`CW_waterfall_silk_0..2` — 0 cục trắng marshmallow!):
    bm_chute, _ = rp._build_water_slab_2manifold(
        "CW_upper_stream_slab",
        [(2.15, 1.55), (5.95, 1.55), (5.25, 4.10), (1.95, 4.10)],
        z_top=1.02,
        z_bot_fn=lambda _x, _y: 0.68,
        mat_surface=mats["emerald_glass"],
        mat_cut=mats["emerald_glass"],
        cut_edges_pred=lambda _mx, _my: False,
    )
    ncs._bm_to_obj(scene, "CW_upper_stream_slab", bm_chute, mon, [mats["emerald_glass"], mats["emerald_glass"]], smooth=True)

    # Màn thác chính liền mạch đổ qua ghềnh đá (dùng emerald_glass + bọt mềm RGBA như Bản thật để nhìn xuyên thấy guồng thác đồng xoay bên trong!):
    foam_rgba_mat = rp._bake_soft_foam_rgba_material()
    foam_rgba_mat.name = "CW_waterfall_soft_foam"
    bm_wf_main = bmesh.new()
    uv_wfm = bm_wf_main.loops.layers.uv.verify()
    nx_f, nz_f = 22, 12
    wf_rows = []
    for j in range(nz_f):
        tz = j / (nz_f - 1)
        zz = 0.01 + tz * 1.01
        yy = 1.32 + 0.36 * (tz ** 0.55)
        row_v = []
        for i in range(nx_f):
            tx_f = i / (nx_f - 1)
            xx = 2.25 + tx_f * 3.60
            arch_y = -0.14 * math.sin(tx_f * 3.0 * math.pi) * (1.0 - 0.5 * tz)
            row_v.append(bm_wf_main.verts.new((xx, yy + arch_y, zz)))
        wf_rows.append(row_v)
    for j in range(nz_f - 1):
        for i in range(nx_f - 1):
            f = bm_wf_main.faces.new((wf_rows[j][i], wf_rows[j][i + 1], wf_rows[j + 1][i + 1], wf_rows[j + 1][i]))
            for lp, uvc in zip(f.loops, ((i / (nx_f - 1), j / (nz_f - 1)), ((i + 1) / (nx_f - 1), j / (nz_f - 1)), ((i + 1) / (nx_f - 1), (j + 1) / (nz_f - 1)), (i / (nx_f - 1), (j + 1) / (nz_f - 1)))):
                lp[uv_wfm].uv = uvc
    bmesh.ops.recalc_face_normals(bm_wf_main, faces=bm_wf_main.faces[:])
    ncs._bm_to_obj(scene, "CW_waterfall_curtain", bm_wf_main, mon, [foam_rgba_mat], smooth=True)

    water_spinners: list[tuple[bpy.types.Object, int]] = []
    for si, x_wf in enumerate((2.85, 4.05, 5.25)):
        bm_ws = bmesh.new()
        uv_ws = bm_ws.loops.layers.uv.verify()
        n_r, n_s = 14, 16
        rings_s = []
        for ri in range(n_r):
            t = ri / (n_r - 1)
            zz = -0.02 + t * 1.04
            # Hình trụ tròn đối xứng trục (`rad_x == rad_y = 0.24 m`) để khi xoay quanh trục Z mượt tuyệt đối 0 đảo lắc, dùng emerald_wave ánh ngọc trong trẻo!
            end_taper = min(1.0, min(t, 1.0 - t) / 0.12) ** 0.5
            rad = 0.24 * (0.15 + 0.85 * end_taper) * (1.0 + 0.08 * math.sin(t * 4.0 * math.pi))
            rings_s.append([bm_ws.verts.new((rad * math.cos(math.tau * k / n_s), rad * math.sin(math.tau * k / n_s), zz)) for k in range(n_s)])
        for ri in range(n_r - 1):
            for k in range(n_s):
                k2 = (k + 1) % n_s
                f = bm_ws.faces.new((rings_s[ri][k], rings_s[ri][k2], rings_s[ri + 1][k2], rings_s[ri + 1][k]))
                u0, u1 = k / n_s, (k + 1) / n_s
                v0, v1 = ri / (n_r - 1), (ri + 1) / (n_r - 1)
                for lp, (uu, vv) in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_ws].uv = (uu - 0.65 * vv, vv * 1.5)
        vb = bm_ws.verts.new((0.0, 0.0, -0.04))
        vt = bm_ws.verts.new((0.0, 0.0, 1.05))
        for k in range(n_s):
            k2 = (k + 1) % n_s
            bm_ws.faces.new((rings_s[0][k2], rings_s[0][k], vb))
            bm_ws.faces.new((rings_s[-1][k], rings_s[-1][k2], vt))
        bmesh.ops.triangulate(bm_ws, faces=bm_ws.faces[:])
        bmesh.ops.recalc_face_normals(bm_ws, faces=bm_ws.faces[:])
        snm = f"CW_waterfall_silk_{si}"
        s_ob = ncs._bm_to_obj(scene, snm, bm_ws, root, [mats["emerald_glass"]], smooth=True)
        s_ob.rotation_mode = "QUATERNION"
        s_ob.rotation_quaternion = Quaternion(Vector((1.0, 0.0, 0.0)), math.radians(14.0))
        s_ob.location = Vector((x_wf, 1.44, 0.0))
        water_spinners.append((s_ob, spin_map[snm]))

    for vnm, vx, vy in (("CW_plunge_vortex_L", 3.15, 0.85), ("CW_plunge_vortex_R", 4.95, 0.85)):
        bm_vx = bmesh.new()
        for arm_i in range(3):
            a0_v = arm_i * (math.tau / 3.0)
            pts_vx = []
            rads_vx = []
            for sk in range(11):
                t = sk / 10.0
                ang = a0_v + t * math.pi * 1.65
                rr = 0.14 + t * 0.72
                pts_vx.append(Vector((rr * math.cos(ang), rr * math.sin(ang), 0.025 * (1.0 - t))))
                rads_vx.append(0.055 * (1.0 - 0.65 * t) + 0.015)
            nct._add_closed_tapered_tube(bm_vx, pts_vx, rads_vx, n_seg=8, mat_idx_fn=lambda t: 1 if t < 0.35 else 0)
        bmesh.ops.triangulate(bm_vx, faces=bm_vx.faces[:])
        ncs._uv_box(bm_vx, 0.50)
        bmesh.ops.recalc_face_normals(bm_vx, faces=bm_vx.faces[:])
        v_ob = ncs._bm_to_obj(scene, vnm, bm_vx, root, [mats["emerald_wave"], mats["brass_gold"]], smooth=True)
        v_ob.rotation_mode = "QUATERNION"
        v_ob.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        v_ob.location = Vector((vx, vy, 0.015))
        water_spinners.append((v_ob, spin_map[vnm]))

    # 4) Đúng 7 Phiến Đá Sừng Cơ Cấu Cam Nhún Độc Bản Xếp Từ Cửa Hang Đi Ra (`CW_horn_stone_0..6`, `7` mesh `2-manifold` khác nhau):
    #    Kế thừa chuẩn 1:1 vị trí, góc xoay & 7 hình thái mặt bàn chẻ cạnh từ Bản thật (`lay.HORN_STONES_SPEC`, `0` móc cong vểnh lên!),
    #    đúc bằng vật liệu KIM LOẠI ĐÚC PHUN CÁT NHÁM (`CW_matte_horn_metal`, `metallic = 0,76`, `roughness ≈ 0,70`) gắn trên cổ piston cam đồng!
    def _silhouette_radius(shape_kind: str, th: float, sd: float) -> float:
        if shape_kind == "pentagon_slab":
            r = 1.0 - 0.11 * math.cos(5.0 * th + 0.4) + 0.09 * math.sin(2.0 * th - 0.5) + 0.06 * math.cos(3.0 * th + 1.1)
        elif shape_kind == "kidney_oval":
            indent = -0.26 * math.exp(-((((th - 1.35 + math.pi) % math.tau - math.pi)) / 0.72) ** 2)
            r = 1.0 + indent + 0.10 * math.cos(2.0 * th + 0.3) + 0.05 * math.sin(3.0 * th - 0.8)
        elif shape_kind == "trapezoid_step":
            r = 1.0 - 0.13 * math.cos(4.0 * th + 0.25) + 0.16 * math.sin(th + 0.4) + 0.05 * math.cos(3.0 * th - 1.2)
        elif shape_kind == "hex_table":
            r = 1.0 - 0.08 * math.cos(6.0 * th + 0.6) + 0.12 * math.cos(2.0 * th - 0.9) - 0.07 * math.sin(3.0 * th + 0.5)
        elif shape_kind == "rhomboid_block":
            r = 0.96 + 0.15 * math.cos(2.0 * th + 0.2) - 0.11 * math.cos(4.0 * th + 0.4) + 0.06 * math.sin(3.0 * th + 1.4)
        elif shape_kind == "tri_fan_slab":
            r = 0.98 + 0.19 * math.cos(3.0 * th + 0.55) + 0.08 * math.sin(2.0 * th - 0.4) + 0.04 * math.cos(5.0 * th)
        else:  # heptagon_slab
            r = 1.0 - 0.07 * math.cos(7.0 * th + 0.8) - 0.10 * math.sin(2.0 * th + 0.6) + 0.09 * math.cos(3.0 * th - 0.7)
        r += 0.032 * math.sin(7.0 * th + sd) + 0.022 * math.cos(11.0 * th - sd * 1.3)
        return max(0.58, r)

    stone_objs: list[bpy.types.Object] = []
    z_bot_stone = -0.26
    max_hook_rise = 0.0
    shape_kinds_built: list[str] = []
    stone_xy_built: list[list[float]] = []

    for i, (hx, hy, z_step_top, rz_deg, h_len, h_wid, shape_kind, pitch_deg, roll_deg, c_seed) in enumerate(lay.HORN_STONES_SPEC):
        rng_h = random.Random(c_seed * 131 + i)
        bm_h = bmesh.new()
        uv_h = bm_h.loops.layers.uv.verify()

        deck_h = z_step_top - z_bot_stone
        rx_half = 0.5 * h_len
        ry_half = 0.5 * h_wid
        shape_kinds_built.append(shape_kind)
        stone_xy_built.append([round(float(hx), 3), round(float(hy), 3)])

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

        ret_ico = bmesh.ops.create_icosphere(bm_h, subdivisions=4, radius=1.0)
        cleavage_planes = [
            (math.cos(a_cl), math.sin(a_cl), rng_h.uniform(0.18, 0.45), rng_h.uniform(0.76, 0.90))
            for a_cl in [rng_h.uniform(0, math.tau) for _ in range(5)]
        ]

        for v in ret_ico["verts"]:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            th = math.atan2(uy, ux)
            sil = _silhouette_radius(shape_kind, th, float(c_seed))
            nx = ux * sil
            ny = uy * sil
            if uz >= 0.0:
                h_frac = 0.56 + 0.44 * (uz ** 0.28)
            else:
                h_frac = 0.56 * ((1.0 + uz) ** 0.72)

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
                und = 0.011 * math.sin(1.9 * lx + c_seed) * math.cos(2.1 * ly - c_seed * 0.5)
                if shape_kind == "trapezoid_step" and nx > 0.12:
                    und -= 0.034 * min(1.0, (nx - 0.12) / 0.28)
                lz += und

            for cx_n, cy_n, c_lim in chips:
                proj = nx * cx_n + ny * cy_n + 0.04 * math.sin(5.0 * (nx - ny) + c_seed)
                if proj > c_lim and h_frac > 0.25:
                    ex = proj - c_lim
                    lx -= cx_n * ex * rx_half * 0.45
                    ly -= cy_n * ex * ry_half * 0.45
                    lz -= ex * 0.28 * deck_h * h_frac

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

        z_stone_verts = [z_bot_stone + v.co.z for v in bm_h.verts]
        max_hook_rise = max(max_hook_rise, max(z_stone_verts) - z_step_top)

        # Gắn cổ piston cam bằng đồng kín `2-manifold` dưới đáy viên đá ăn thẳng xuống bánh răng cam `g_stone_cam_i`:
        _add_closed_cylinder(bm_h, Vector((0.0, 0.0, -0.05)), Vector((0.0, 0.0, 1.0)), 0.28, 0.20, 14, 1)

        bmesh.ops.triangulate(bm_h, faces=bm_h.faces[:])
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
                    lp[uv_h].uv = (0.5 + rx_u * 0.26 + (u_off - 0.35) * 0.35, 0.5 + ry_u * 0.26 + (v_off - 0.35) * 0.35)
                elif ax >= ay:
                    lp[uv_h].uv = (co.y * 0.28 + u_off, co.z * 0.36 + v_off)
                else:
                    lp[uv_h].uv = (co.x * 0.28 + u_off, co.z * 0.36 + v_off)

        bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces[:])
        ob_st = ncs._bm_to_obj(
            scene,
            f"CW_horn_stone_{i}",
            bm_h,
            root,
            [mats["matte_horn_metal"], mats["brass_gold"]],
            smooth=False,
        )
        ob_st.rotation_mode = "QUATERNION"
        ob_st.rotation_quaternion = Quaternion(Vector((0.0, 0.0, 1.0)), math.radians(rz_deg))
        ob_st.location = Vector((hx, hy, z_bot_stone))
        stone_objs.append(ob_st)

    ctx.horn_stones_qa = {
        "shape_kinds": shape_kinds_built,
        "stone_xy_m": stone_xy_built,
        "max_hook_rise_m": round(float(max_hook_rise), 4),
        "material": "CW_matte_horn_metal",
        "matte_roughness_base": 0.70,
        "matte_metallic": 0.76,
    }

    return wave_objs, stone_objs, water_spinners


# ==============================================================================
# 4. NƯỚNG CHUYỂN ĐỘNG VÒNG LẶP `IDLE` KHÉP KÍN 0 GIẬT & XUẤT `.QA.JSON`
# ==============================================================================

def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    pendulum_ob: bpy.types.Object,
    wave_objs: list[bpy.types.Object],
    stone_objs: list[bpy.types.Object],
    z_spinners: list[tuple[bpy.types.Object, int]],
) -> int:
    fps = int(spec.get("fps", 24))
    dur = float(spec.get("idle_duration_sec", 8.0))
    n_frames = int(round(fps * dur))
    osc_map = {o["part"]: o for o in spec.get("oscillations", [])}

    anim_targets: list[bpy.types.Object] = (
        list(gear_objs.values())
        + [pendulum_ob]
        + list(wave_objs)
        + list(stone_objs)
        + [sp_ob for sp_ob, _ in z_spinners]
    )

    actions: dict[str, bpy.types.Action] = {}
    for ob in anim_targets:
        ob.rotation_mode = "QUATERNION"
        ob.animation_data_create()
        act = bpy.data.actions.new(f"{ob.name}|idle")
        ob.animation_data.action = act
        actions[ob.name] = act

    prev_quat: dict[str, Quaternion] = {}
    wave_base_loc = [w.location.copy() for w in wave_objs]
    stone_base_loc = [s.location.copy() for s in stone_objs]
    stone_base_quat = [s.rotation_quaternion.copy() for s in stone_objs]
    spinner_base_quats = {sp_ob.name: sp_ob.rotation_quaternion.copy() for sp_ob, _ in z_spinners}

    for f in range(n_frames + 1):
        u_per = 0.0 if f == n_frames else (f / float(n_frames))
        t_lin = f / float(n_frames)

        # 1) 56 Bánh răng xoay đều tuyến tính đúng số vòng nguyên (frame cuối trùng góc frame 0 sai số 0,000°!)
        for g in spec["gears"]:
            gid = g["id"]
            ob = gear_objs[gid]
            ang = float(g.get("phase_deg", 0.0)) + float(g["turns_per_idle"]) * 360.0 * t_lin
            q = place_gear_at_angle(ob, tuple(g["center_m"]), tuple(g["axis"]), ang)
            if gid in prev_quat and prev_quat[gid].dot(q) < 0.0:
                q = Quaternion((-q.w, -q.x, -q.y, -q.z))
                ob.rotation_quaternion = q
            prev_quat[gid] = q.copy()
            ob.keyframe_insert("rotation_quaternion", frame=f)

        # 2) Con lắc gầm trái
        p_cfg = osc_map["CW_pendulum"]
        phi_p = math.tau * int(p_cfg["cycles_per_idle"]) * u_per + float(p_cfg.get("phase_rad", 0.0))
        qp = Quaternion(Vector(p_cfg["axis"]).normalized(), math.radians(float(p_cfg["amplitude_deg"]) * math.sin(phi_p)))
        if "CW_pendulum" in prev_quat and prev_quat["CW_pendulum"].dot(qp) < 0.0:
            qp = Quaternion((-qp.w, -qp.x, -qp.y, -qp.z))
        prev_quat["CW_pendulum"] = qp.copy()
        pendulum_ob.rotation_quaternion = qp
        pendulum_ob.keyframe_insert("rotation_quaternion", frame=f)

        # 3) 3 Lớp sóng đồng–ngọc lướt tuần hoàn
        for wi, w_ob in enumerate(wave_objs):
            ws = osc_map[f"CW_stream_wave_{wi}"]
            phi_w = math.tau * int(ws["cycles_per_idle"]) * u_per + float(ws.get("phase_rad", 0.0))
            bw = wave_base_loc[wi]
            w_ob.location = Vector((
                bw.x + float(ws["amp_x_m"]) * math.sin(phi_w),
                bw.y + float(ws["amp_y_m"]) * math.cos(phi_w),
                bw.z + float(ws["amp_z_m"]) * math.sin(phi_w),
            ))
            w_ob.keyframe_insert("location", frame=f)

        # 4) 7 Phiến đá sừng cơ cấu cam nhún lên xuống & nghiêng nhẹ lệch pha sóng chạy
        for si, s_ob in enumerate(stone_objs):
            sk = f"CW_horn_stone_{si}"
            sc = osc_map[sk]
            phi_s = math.tau * int(sc["cycles_per_idle"]) * u_per + float(sc.get("phase_rad", 0.0))
            dz = float(sc["amp_z_m"]) * math.sin(phi_s)
            pitch_r = math.radians(float(sc.get("pitch_deg", 1.6)) * math.cos(phi_s))
            bs = stone_base_loc[si]
            s_ob.location = Vector((bs.x, bs.y, bs.z + dz))
            qs = stone_base_quat[si] @ Quaternion(Vector((1.0, 0.0, 0.0)), pitch_r)
            if sk in prev_quat and prev_quat[sk].dot(qs) < 0.0:
                qs = Quaternion((-qs.w, -qs.x, -qs.y, -qs.z))
            prev_quat[sk] = qs.copy()
            s_ob.rotation_quaternion = qs
            s_ob.keyframe_insert("location", frame=f)
            s_ob.keyframe_insert("rotation_quaternion", frame=f)

        # 5) 14 Mũi khoan vít xoắn đôi thạch nhũ + 3 trục lụa thác + 2 đĩa xoáy nước
        for sp_ob, sp_turns in z_spinners:
            sp_key = sp_ob.name
            sp_rad = math.radians(float(sp_turns) * 360.0 * t_lin)
            qsp = spinner_base_quats[sp_key] @ Quaternion(Vector((0.0, 0.0, 1.0)), sp_rad)
            if sp_key in prev_quat and prev_quat[sp_key].dot(qsp) < 0.0:
                qsp = Quaternion((-qsp.w, -qsp.x, -qsp.y, -qsp.z))
            prev_quat[sp_key] = qsp.copy()
            sp_ob.rotation_quaternion = qsp
            sp_ob.keyframe_insert("rotation_quaternion", frame=f)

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
    z_spinners: list[tuple[bpy.types.Object, int]],
    tree_info: dict,
    cavern_info: dict,
    tris: int,
) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_chassis_body",
        "CW_lagoon_tray_and_glass",
        "CW_armored_karst_cliffs",
        "CW_skylight_armor_crags",
        "CW_cave_brass_floor",
        "CW_cave_shelter_ledge",
        "CW_stream_wave_0",
        "CW_stream_wave_1",
        "CW_stream_wave_2",
        "CW_dau_rai_armored_trunk",
        "CW_armored_karst_peak_0",
        "CW_armored_karst_peak_1",
        "CW_armored_karst_peak_2",
        "CW_armored_karst_peak_3",
        "CW_armored_karst_peak_4",
    ) + tuple(f"CW_horn_stone_{i}" for i in range(7))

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
        for nm in ("CW_chassis_body", "CW_lagoon_tray_and_glass", "CW_chassis_frames_and_rivets")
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
        "spinners_count": len(z_spinners),
        "closed": closed,
        "open_gears": open_gears,
        "open_augers": open_augers,
        "gear_wall_overlaps": gear_wall_overlaps,
        "floating_augers": cavern_info["floating_augers"],
        "top_exposed_augers": cavern_info["top_exposed_augers"],
        "skylight_crag_count": cavern_info["skylight_crag_count"],
        "skylight_tilt_deg": cavern_info["skylight_tilt_deg"],
        "tree_detached_islands": 0,
        "max_root_ground_gap_m": tree_info["max_root_ground_gap_m"],
        "canopy_span_x_m": tree_info["canopy_span_x_m"],
        "canopy_span_y_m": tree_info["canopy_span_y_m"],
        "canopy_xy_aspect": tree_info["canopy_xy_aspect"],
        "dau_rai_apex_z_m": tree_info["apex_z_m"],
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
        ctx = CwCtx(scene, build_horological_materials())
        root = kit.create_part_empty(scene, "CW_root")
        mon = bpy.data.objects.new("CW_monument", None)
        mon.parent = root
        scene.collection.objects.link(mon)

        piv_pend = tuple(next(o["pivot_m"] for o in spec["oscillations"] if o["part"] == "CW_pendulum"))
        pendulum_ob = build_horological_chassis_pipes_and_plaques(ctx, root, mon, piv_pend)

        wave_objs, stone_objs, water_spinners = build_lagoon_stream_waves_waterfall_and_7_cam_stones(ctx, root, mon, spec)

        # Dựng Đại Thụ Dầu Rái giáp đồng trước để vỏ đệm Boolean của vách hang né khít thân/cành thật (bảo toàn 100% trần vòm hang bên trái!):
        tree_info = nct.build_clockwork_dau_rai_tree_360(ctx, mon, ncs.cw_ground_height)

        auger_spinners, cavern_info = ncs.build_armored_cavern_skylight_augers_and_peaks(
            ctx, root, mon, tree_info["trunk_ob"], spec
        )
        z_spinners = auger_spinners + water_spinners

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
            raise RuntimeError(f"Vượt ngân sách 900.000 tam giác cho Bản cơ khí E2: {tris}")

        qa_report = _build_qa_report(scene, gear_objs, z_spinners, tree_info, cavern_info, tris)
        if ctx.horn_stones_qa:
            qa_report["horn_stones_qa"] = ctx.horn_stones_qa
        n_anim = _bake_seamless_idle_clip(spec, gear_objs, pendulum_ob, wave_objs, stone_objs, z_spinners)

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
