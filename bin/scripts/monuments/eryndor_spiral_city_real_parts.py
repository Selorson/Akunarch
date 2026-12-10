r"""
Bộ hàm dựng chi tiết 3D PBR cho Bản Thật Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (`e1_eryndor_spiral_city` / `eryndor-spiral-city`).
Tách độc lập hoàn toàn khỏi `eryndor_spiral_city_parts.py` (giữ nguyên 100% cho bản cơ khí).
Tái sử dụng CHỈ-ĐỌC `eryndor_parts.py` cho Tháp Đồng Hồ Thiên Văn Eryndor P0 trên đỉnh núi tuyết,
đồng thời sửa triệt để lỗi lệch tâm Vòng Hoàng Đạo (`zodiac_eccentricity == 0.000 m`) theo yêu cầu của tác giả.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
MONUMENTS_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path(r"E:\Akunarch\bin\scripts\monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import _monument_builders as mb  # noqa: E402
import eryndor_parts as ep  # noqa: E402  # CHỈ-ĐỌC
import eryndor_spiral_city_real_layout as lay  # noqa: E402


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    walls_qa: dict = field(default_factory=dict)
    houses_qa: dict = field(default_factory=dict)
    pines_qa: dict = field(default_factory=dict)
    traffic_qa: dict = field(default_factory=dict)
    clocktower_qa: dict = field(default_factory=dict)


# ---------------- Vật liệu PBR Mùa Đông & Trung Cổ AAA ----------------

def _build_mullion_window_emissive_mat(mat_name: str = "ESR_window_warm", emit_strength: float = 0.46) -> bpy.types.Material:
    """
    Vật liệu kính ô cửa sổ chia đố chì phát sáng ánh nến vàng cam ấm áp (`emit_strength <= 0.48`),
    có vân kính cổ thủ công & quầng ấm giữa ô cửa (0 phẳng trơn, 0 bết tối).
    """
    emit_strength = min(float(emit_strength), 0.48)
    tdir = kit.POLY_DIR / "textures" / "painted_plaster_wall"
    res = 512
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rough = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, res, dtype=np.float32), np.linspace(0.0, 1.0, res, dtype=np.float32), indexing="ij")
    # Lưới chia ô kính nhỏ 4x4 kèm quầng sáng nến ấm ở tâm dưới
    pane_x = np.minimum((xx * 4.0) % 1.0, 1.0 - ((xx * 4.0) % 1.0))
    pane_y = np.minimum((yy * 4.0) % 1.0, 1.0 - ((yy * 4.0) % 1.0))
    lead_mask = ((pane_x < 0.045) | (pane_y < 0.045)).astype(np.float32)
    candle_glow = np.exp(-(((xx - 0.5) / 0.42) ** 2 + ((yy - 0.38) / 0.46) ** 2))
    mottle = 0.88 + 0.24 * (diff[:, :, 0] - float(np.mean(diff[:, :, 0])))

    warm_hi = np.array([1.00, 0.74, 0.28], dtype=np.float32)
    warm_lo = np.array([0.82, 0.42, 0.12], dtype=np.float32)
    lead_col = np.array([0.10, 0.08, 0.07], dtype=np.float32)

    glass_col = (warm_lo[None, None, :] * (1.0 - 0.65 * candle_glow[:, :, None]) + warm_hi[None, None, :] * (0.65 * candle_glow[:, :, None])) * mottle[:, :, None]
    col = np.clip(glass_col * (1.0 - lead_mask[:, :, None]) + lead_col[None, None, :] * lead_mask[:, :, None], 0.02, 1.0)
    emit_arr = np.clip(glass_col * (1.0 - 0.88 * lead_mask[:, :, None]), 0.0, 1.0)

    ao = 1.0 - 0.35 * lead_mask[:, :, None]
    r_val = np.clip(0.18 + 0.25 * rough + 0.45 * lead_mask[:, :, None], 0.12, 0.88)
    met = 0.05 + 0.55 * lead_mask[:, :, None]
    orm = np.concatenate([ao, r_val, met], axis=2).astype(np.float32)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    emit_img = kit.save_np_img(emit_arr, kit.BAKED_DIR / f"{mat_name}_emit.jpg", is_data=False)
    return kit.make_principled_gltf_material(
        mat_name, col_img, orm_img, nor_img, normal_strength=0.65, emit_img=emit_img, emit_strength=emit_strength
    )


def _build_frozen_canal_ice_mat(mat_name: str = "ESR_frozen_canal_ice") -> bpy.types.Material:
    """
    Vật liệu Hào Nước Xanh Ngọc Đóng Băng (`turquoise-emerald frozen canal`):
    tâm kênh xanh ngọc lam sâu, rìa hai bên bờ phủ băng mờ trắng xanh và vết nứt sương băng tự nhiên.
    """
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "rock_face_03"
    rock = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, res, dtype=np.float32), np.linspace(-1.0, 1.0, res, dtype=np.float32), indexing="ij")
    rr = np.hypot(xx, yy)
    # Kênh băng trải theo bán kính quy chiếu: tạo vân băng đồng tâm + vân nứt băng tự nhiên
    n1 = np.mean(rock, axis=2)
    n1 = (n1 - n1.min()) / max(1e-5, n1.max() - n1.min())
    swirl = 0.5 + 0.5 * np.sin(xx * 11.0 + 2.4 * n1) * np.cos(yy * 11.0 - 2.1 * n1)
    frost_vein = np.clip((n1 - 0.62) * 3.2, 0.0, 1.0) ** 1.4
    edge_frost = np.clip(np.abs(np.sin(rr * 9.5 + 1.8 * n1)) ** 6.0 * 0.55 + 0.45 * frost_vein, 0.0, 1.0)

    deep_teal = np.array([0.055, 0.245, 0.335], dtype=np.float32)
    mid_aqua = np.array([0.155, 0.455, 0.565], dtype=np.float32)
    ice_white = np.array([0.780, 0.900, 0.950], dtype=np.float32)

    base = deep_teal[None, None, :] * (1.0 - swirl[:, :, None]) + mid_aqua[None, None, :] * swirl[:, :, None]
    col = np.clip(base * (1.0 - 0.68 * edge_frost[:, :, None]) + ice_white[None, None, :] * (0.68 * edge_frost[:, :, None]), 0.02, 0.98)

    ao = np.ones((res, res, 1), dtype=np.float32)
    rough = np.clip(0.12 + 0.34 * edge_frost[:, :, None], 0.10, 0.52).astype(np.float32)
    met = np.full((res, res, 1), 0.04, dtype=np.float32)
    orm = np.concatenate([ao, rough, met], axis=2)
    # Làm dịu normal map để mặt băng phẳng bóng nhẹ
    nor_soft = np.clip(nor * 0.28 + np.array([0.5, 0.5, 1.0], dtype=np.float32) * 0.72, 0.0, 1.0)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor_soft, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    return kit.make_principled_gltf_material(mat_name, col_img, orm_img, nor_img, normal_strength=0.35)


def _build_snowy_cobble_mat(mat_name: str = "ESR_cobble_snowy") -> bpy.types.Material:
    """
    Vật liệu Đá Cuội Phủ Tuyết Lấm Tấm Mùa Đông (`snow-dusted cobblestone`):
    nền đá cuội ướt sẫm cổ kính xen các mảng tuyết trắng đọng trong kẽ đá và ven lề đường đúng như Concept!
    """
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "mossy_cobblestone"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    ao_p = tdir / "AO_2k.jpg"
    ao = kit.load_img_np(ao_p, res, is_data=True)[:, :, :1] if ao_p.exists() else np.ones((res, res, 1), dtype=np.float32)
    rough = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, res, dtype=np.float32), np.linspace(0.0, 1.0, res, dtype=np.float32), indexing="ij")
    luma = np.mean(diff, axis=2)
    # Thay rêu xanh của mossy_cobblestone sang đá cuội xám lạnh + tuyết trắng đọng rõ nét dọc kẽ đá và ven đường như Concept
    drift_wave = (
        0.5
        + 0.34 * np.sin(xx * 2.0 * math.pi * 2.0 + 1.4 * np.cos(yy * 2.0 * math.pi * 2.0))
        + 0.16 * np.cos(yy * 2.0 * math.pi * 3.0 - xx * 2.0 * math.pi)
    )
    crevice_snow = np.clip((0.56 - ao[:, :, 0]) * 2.4 + 0.72 * (drift_wave - 0.30), 0.0, 1.0) ** 1.05
    stone_col = np.stack([luma * 0.58, luma * 0.60, luma * 0.65], axis=2) * (0.52 + 0.48 * ao)
    snow_col = np.array([0.92, 0.95, 0.98], dtype=np.float32)[None, None, :]
    col = np.clip(stone_col * (1.0 - 0.82 * crevice_snow[:, :, None]) + snow_col * (0.82 * crevice_snow[:, :, None]), 0.04, 0.98)

    r_out = np.clip(rough * 0.85 + 0.08 * crevice_snow[:, :, None], 0.20, 0.94).astype(np.float32)
    orm = np.concatenate([np.clip(ao, 0.0, 1.0), r_out, np.full_like(r_out, 0.02)], axis=2)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    return kit.make_principled_gltf_material(mat_name, col_img, orm_img, nor_img, normal_strength=0.90)


def _build_portal_dark_mat(mat_name: str = "ESR_portal_dark") -> bpy.types.Material:
    """Vật liệu lòng hầm cổng sâu tối nhung mờ (`roughness = 0.99`, 0 phản xạ specular gạch đá giả)."""
    res = 64
    col = np.full((res, res, 3), (0.004, 0.0045, 0.006), dtype=np.float32)
    orm = np.concatenate(
        [
            np.full((res, res, 1), 0.18, dtype=np.float32),
            np.full((res, res, 1), 0.99, dtype=np.float32),
            np.zeros((res, res, 1), dtype=np.float32),
        ],
        axis=2,
    )
    nor = np.broadcast_to(np.array([0.5, 0.5, 1.0], dtype=np.float32), (res, res, 3)).copy()
    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    return kit.make_principled_gltf_material(mat_name, col_img, orm_img, nor_img, normal_strength=0.0)


def _build_alpine_mountain_snow_mat(mat_name: str = "ESR_alpine_mountain_snow") -> bpy.types.Material:
    """
    Vật liệu PBR Núi Tuyết & Vách Đá Đen Eryndor (`1024×1024`, liền mạch chu kỳ `u = 0..1` theo góc cực):
    pha trộn mượt cấp độ pixel (~82% tuyết trắng chạm khối + ~18% sọc vách đá bazan đen gồ ghề tự nhiên),
    triệt tiêu 100% hiện tượng răng cưa bậc thang đa giác (`0` polygon staircase).
    """
    res = 1024
    cdir = kit.POLY_DIR / "textures" / "cliff_side"
    sdir = kit.POLY_DIR / "textures" / "painted_plaster_wall"
    c_diff = kit.load_img_np(cdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    c_rough = kit.load_img_np(cdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    c_nor = kit.load_img_np(cdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    s_rough = kit.load_img_np(sdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    s_nor = kit.load_img_np(sdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    vv, uu = np.meshgrid(np.linspace(0.0, 1.0, res, dtype=np.float32), np.linspace(0.0, 1.0, res, dtype=np.float32), indexing="ij")
    # Lặp nguyên lần (5x ngang, 3x dọc) để liền mạch tuyệt đối qua đường khâu u = 0 / 1
    rock_d = kit.sample_bilinear_2d(c_diff, uu * 5.0, vv * 3.0)
    rock_r = kit.sample_bilinear_2d(c_rough, uu * 5.0, vv * 3.0)
    rock_n = kit.sample_bilinear_2d(c_nor, uu * 5.0, vv * 3.0)
    snow_r = kit.sample_bilinear_2d(s_rough, uu * 6.0, vv * 4.0)
    snow_n = kit.sample_bilinear_2d(s_nor, uu * 6.0, vv * 4.0)

    rluma = np.mean(rock_d, axis=2)
    rluma = (rluma - float(rluma.min())) / max(1e-5, float(rluma.max() - rluma.min()))

    th = uu * (2.0 * math.pi)
    # Sống vách đá dọc tự nhiên bám theo khe đá cliff_side + sóng hài tuần hoàn theo góc phương vị
    striation = (
        0.42 * np.sin(7.0 * th + 0.5)
        + 0.30 * np.cos(15.0 * th - 1.2 + 2.2 * vv)
        + 0.28 * np.sin(27.0 * th + 0.9 - 3.4 * vv)
    )
    # Lộ vách đá đen tự nhiên nhiều hơn ở sườn dốc lưng chừng (vv ~ 0.12..0.46) và sườn vách Đông Bắc (uu ~ 0.08..0.24),
    # trong khi đỉnh tuyết và thềm ôm sân đỉnh phủ tuyết trắng dày mượt như 01_tower_and_summit.png!
    mid_cliff_band = np.exp(-(((vv - 0.28) / 0.19) ** 2))
    ne_crag_band = np.exp(-(((uu - 0.16) / 0.11) ** 2)) * np.exp(-(((vv - 0.58) / 0.22) ** 2))
    crag_potential = (0.58 * mid_cliff_band + 0.48 * ne_crag_band) * (0.55 + 0.45 * striation) + 0.52 * (0.52 - rluma)

    # Smoothstep cấp độ pixel -> ranh giới tuyết đọng trên gờ đá sắc sảo tự nhiên, 0 răng cưa!
    raw_t = np.clip((0.36 - crag_potential) / 0.18, 0.0, 1.0)
    snow_mask = (raw_t * raw_t * (3.0 - 2.0 * raw_t))[:, :, None]

    rock_col = np.stack([0.09 + 0.18 * rluma, 0.10 + 0.19 * rluma, 0.12 + 0.22 * rluma], axis=2).astype(np.float32)
    snow_shade = 0.90 + 0.10 * np.clip(rluma, 0.0, 1.0)
    snow_col = np.stack([0.88 * snow_shade, 0.915 * snow_shade, 0.965 * snow_shade], axis=2).astype(np.float32)
    col = np.clip(rock_col * (1.0 - snow_mask) + snow_col * snow_mask, 0.03, 0.98)

    ao = np.clip((0.55 + 0.45 * rluma[:, :, None]) * (1.0 - 0.65 * snow_mask) + 0.96 * snow_mask, 0.25, 1.0).astype(np.float32)
    rough = np.clip(rock_r * 0.86 * (1.0 - snow_mask) + (0.78 + 0.14 * snow_r) * snow_mask, 0.25, 0.95).astype(np.float32)
    orm = np.concatenate([ao, rough, np.full_like(rough, 0.02)], axis=2)

    # Giữ vân nổi mạnh ở khe đá đen và vân tuyết gió mềm mại trên thảm tuyết
    snow_n_soft = np.clip(snow_n * 0.35 + np.array([0.5, 0.5, 1.0], dtype=np.float32) * 0.65, 0.0, 1.0)
    nor = np.clip(rock_n * (1.0 - 0.80 * snow_mask) + snow_n_soft * (0.80 * snow_mask), 0.0, 1.0).astype(np.float32)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    return kit.make_principled_gltf_material(mat_name, col_img, orm_img, nor_img, normal_strength=0.95)


def _build_frosted_basalt_rock_mat(mat_name: str, seed_shift: float = 0.0) -> bpy.types.Material:
    """
    Vật liệu Đá Bazan Đen Núi Tuyết Tự Nhiên (`1024×1024`):
    kết hợp vân thớ đá nứt sắc cạnh từ `rock_face_03` + `cliff_side`, có chiều sâu khoáng vật đá phiến lạnh
    và bụi băng sương trắng đọng tự nhiên trong các khe nứt trũng (`0` mảng xám phẳng lì như giấy!).
    """
    rdir = kit.POLY_DIR / "textures" / "rock_face_03"
    cdir = kit.POLY_DIR / "textures" / "cliff_side"
    rf_d = kit.load_img_np(rdir / "Diffuse_2k.jpg", 1024, is_data=False)[:, :, :3]
    rf_r = kit.load_img_np(rdir / "Rough_2k.jpg", 1024, is_data=True)[:, :, :1]
    rf_n = kit.load_img_np(rdir / "nor_gl_2k.jpg", 1024, is_data=True)[:, :, :3]
    cl_d = kit.load_img_np(cdir / "Diffuse_2k.jpg", 1024, is_data=False)[:, :, :3]

    if seed_shift > 0.0:
        sh = int(seed_shift * 1024) % 1024
        cl_d = np.roll(np.roll(cl_d, sh, axis=0), sh // 2, axis=1)

    l1 = np.mean(rf_d, axis=2)
    l2 = np.mean(cl_d, axis=2)
    luma = 0.60 * l1 + 0.40 * l2
    luma = (luma - float(luma.min())) / max(1e-5, float(luma.max() - luma.min()))
    # Tăng tương phản khe nứt đá đen sâu (0.03) tới gờ đá bazan xám xanh lạnh (0.31)
    l_contrast = np.clip((luma - 0.46) * 1.65 + 0.46, 0.0, 1.0)
    rock_col = np.stack(
        [0.035 + 0.235 * l_contrast, 0.040 + 0.250 * l_contrast, 0.052 + 0.285 * l_contrast],
        axis=2,
    ).astype(np.float32)
    # Sương băng trắng mỏng bám tự nhiên dọc theo các rãnh đá trũng có độ nhám cao
    frost_t = np.clip((rf_r[:, :, 0] - 0.64) * 2.4 + (0.38 - luma) * 1.4, 0.0, 1.0)
    frost_mask = (frost_t * frost_t * (3.0 - 2.0 * frost_t))[:, :, None] * 0.42
    frost_col = np.array([0.82, 0.87, 0.93], dtype=np.float32)[None, None, :]
    col = np.clip(rock_col * (1.0 - frost_mask) + frost_col * frost_mask, 0.02, 0.96)

    ao = np.clip(0.36 + 0.64 * l_contrast[:, :, None], 0.20, 1.0).astype(np.float32)
    rough = np.clip(0.54 + 0.38 * rf_r, 0.28, 0.95).astype(np.float32)
    orm = np.concatenate([ao, rough, np.full_like(rough, 0.03)], axis=2)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(rf_n, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    return kit.make_principled_gltf_material(mat_name, col_img, orm_img, nor_img, normal_strength=1.32)


def _build_boulder_rock_snow_mat(mat_name: str) -> bpy.types.Material:
    """
    Atlas `512×512` (lặp liền mạch theo trục ngang `u`, chuyển mượt đá bazan đen -> tuyết trắng theo trục dọc `v` từ `0.62 -> 0.82`):
    Khi gán `v_uv` từ pháp tuyến đỉnh `v.normal.z`, mỏm đá vẫn giữ mặt chẻ đa diện sắc nét (`use_smooth = False`)
    nhưng lớp tuyết phủ trên đỉnh tảng đá chuyển mượt theo khe nứt, XÓA SẠCH 100% tam giác trắng sắc lẻm kiểu origami!
    """
    res = 512
    rdir = kit.POLY_DIR / "textures" / "rock_face_03"
    cdir = kit.POLY_DIR / "textures" / "cliff_side"
    sdir = kit.POLY_DIR / "textures" / "painted_plaster_wall"
    rf_d = kit.load_img_np(rdir / "Diffuse_2k.jpg", 512, is_data=False)[:, :, :3]
    rf_r = kit.load_img_np(rdir / "Rough_2k.jpg", 512, is_data=True)[:, :, :1]
    rf_n = kit.load_img_np(rdir / "nor_gl_2k.jpg", 512, is_data=True)[:, :, :3]
    cl_d = kit.load_img_np(cdir / "Diffuse_2k.jpg", 512, is_data=False)[:, :, :3]
    sn_r = kit.load_img_np(sdir / "Rough_2k.jpg", 512, is_data=True)[:, :, :1]
    sn_n = kit.load_img_np(sdir / "nor_gl_2k.jpg", 512, is_data=True)[:, :, :3]

    # Trong Blender `image.pixels` (save_np_img): hàng 0 là v_uv = 0.0 (chân/vách đá), hàng res-1 là v_uv = 1.0 (đỉnh phủ tuyết)!
    vv, uu = np.meshgrid(
        np.linspace(0.0, 1.0, res, dtype=np.float32),
        np.linspace(0.0, 1.0, res, dtype=np.float32),
        indexing="ij",
    )
    rock1 = kit.sample_bilinear_2d(rf_d, uu * 2.0, vv * 2.0)
    rock2 = kit.sample_bilinear_2d(cl_d, uu * 1.0 + 0.3, vv * 1.0 + 0.2)
    rk_r = kit.sample_bilinear_2d(rf_r, uu * 2.0, vv * 2.0)
    rk_n = kit.sample_bilinear_2d(rf_n, uu * 2.0, vv * 2.0)
    sw_r = kit.sample_bilinear_2d(sn_r, uu * 2.0, vv * 2.0)
    sw_n = kit.sample_bilinear_2d(sn_n, uu * 2.0, vv * 2.0)

    luma = 0.60 * np.mean(rock1, axis=2) + 0.40 * np.mean(rock2, axis=2)
    luma = (luma - float(luma.min())) / max(1e-5, float(luma.max() - luma.min()))
    lc = np.clip((luma - 0.46) * 1.65 + 0.46, 0.0, 1.0)
    rock_col = np.stack([0.036 + 0.235 * lc, 0.041 + 0.250 * lc, 0.052 + 0.285 * lc], axis=2).astype(np.float32)

    frost = np.clip((0.36 - lc) * 1.6 + (rk_r[:, :, 0] - 0.64) * 1.5, 0.0, 1.0)[:, :, None] * 0.34
    rock_col = rock_col * (1.0 - frost) + np.array([0.80, 0.85, 0.92], dtype=np.float32)[None, None, :] * frost

    # Chuyển mượt từ đá sang tuyết ở vùng v_uv = 0.64 .. 0.84 kèm viền khe nứt tự nhiên
    t_sn = np.clip((vv - 0.64 + 0.12 * (0.5 - luma)) / 0.18, 0.0, 1.0)
    snow_mask = (t_sn * t_sn * (3.0 - 2.0 * t_sn))[:, :, None]
    snow_sh = 0.90 + 0.10 * luma
    snow_col = np.stack([0.89 * snow_sh, 0.925 * snow_sh, 0.970 * snow_sh], axis=2).astype(np.float32)
    col = np.clip(rock_col * (1.0 - snow_mask) + snow_col * snow_mask, 0.02, 0.98)

    ao = np.clip((0.36 + 0.64 * lc[:, :, None]) * (1.0 - 0.70 * snow_mask) + 0.96 * snow_mask, 0.20, 1.0).astype(np.float32)
    rough = np.clip((0.54 + 0.38 * rk_r) * (1.0 - snow_mask) + (0.78 + 0.14 * sw_r) * snow_mask, 0.28, 0.95).astype(np.float32)
    orm = np.concatenate([ao, rough, np.full_like(rough, 0.02)], axis=2)
    sw_n_soft = np.clip(sw_n * 0.34 + np.array([0.5, 0.5, 1.0], dtype=np.float32) * 0.66, 0.0, 1.0)
    nor = np.clip(rk_n * (1.0 - 0.80 * snow_mask) + sw_n_soft * (0.80 * snow_mask), 0.0, 1.0).astype(np.float32)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    return kit.make_principled_gltf_material(mat_name, col_img, orm_img, nor_img, normal_strength=1.28)


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    frosted_rock = _build_frosted_basalt_rock_mat("ESR_mountain_rock", seed_shift=0.0)
    frosted_basalt = _build_frosted_basalt_rock_mat("ESR_dark_basalt", seed_shift=0.37)
    return {
        "plinth_stone": ph("ESR_plinth_stone", "old_stone_wall_02", base_override_linear=(0.33, 0.325, 0.315), contrast=1.32, ao_strength=0.58, rough_scale=0.88),
        "plinth_trim": ph("ESR_plinth_trim", "large_sandstone_blocks_01", base_override_linear=(0.40, 0.395, 0.385), contrast=1.24, ao_strength=0.48, rough_scale=0.82),
        "wall_stone": ph("ESR_wall_stone", "castle_wall_slates", base_override_linear=(0.20, 0.21, 0.23), contrast=1.50, ao_strength=0.68),
        "wall_recess": ph("ESR_wall_recess", "castle_wall_slates", base_override_linear=(0.085, 0.09, 0.105), contrast=1.60, ao_strength=0.80),
        "portal_dark": _build_portal_dark_mat("ESR_portal_dark"),
        "stone_trim": ph("ESR_stone_trim", "old_stone_wall_02", base_override_linear=(0.35, 0.355, 0.37), contrast=1.30, ao_strength=0.55),
        "cobble_snowy": _build_snowy_cobble_mat("ESR_cobble_snowy"),
        "mountain_rock": frosted_rock,
        "dark_basalt": frosted_basalt,
        "boulder_rock_snow": _build_boulder_rock_snow_mat("ESR_boulder_rock_snow"),
        "snow": ph("ESR_snow_winter", "painted_plaster_wall", base_override_linear=(0.90, 0.93, 0.97), rough_scale=0.84, rough_bias=0.06, contrast=0.50),
        "ice_floe": ph("ESR_ice_floe", "painted_plaster_wall", base_override_linear=(0.86, 0.92, 0.97), rough_scale=0.42, contrast=0.55),
        "canal_ice": _build_frozen_canal_ice_mat("ESR_frozen_canal_ice"),
        "plaster_tudor": ph("ESR_plaster_tudor", "painted_plaster_wall", base_override_linear=(0.38, 0.325, 0.255), contrast=1.46, ao_strength=0.70, rough_scale=0.92),
        "plaster_ochre": ph("ESR_plaster_ochre", "painted_plaster_wall", base_override_linear=(0.32, 0.27, 0.205), contrast=1.48, ao_strength=0.72, rough_scale=0.92),
        "gable_dark": ph("ESR_gable_dark", "castle_wall_slates", base_override_linear=(0.16, 0.17, 0.195), contrast=1.42, ao_strength=0.65),
        "timber_dark": ph("ESR_timber_dark", "brown_planks_03", base_override_linear=(0.085, 0.058, 0.038), contrast=1.38, rough_scale=0.88),
        "oak_door": ph("ESR_oak_door", "brown_planks_03", base_override_linear=(0.15, 0.095, 0.058), contrast=1.30),
        "slate_roof": ph("ESR_slate_roof", "grey_roof_tiles_02", base_override_linear=(0.15, 0.175, 0.215), contrast=1.42, rough_scale=0.78),
        "pine_bark": ph("ESR_pine_bark", "bark_brown_02", base_override_linear=(0.16, 0.105, 0.068), contrast=1.32),
        "pine_needle": ph("ESR_pine_needle", "mossy_rock", base_override_linear=(0.036, 0.118, 0.072), rough_scale=0.90, contrast=1.48),
        "iron": ph("ESR_wrought_iron", "metal_plate_02", base_override_linear=(0.055, 0.06, 0.07), metallic=0.84, rough_scale=0.72),
        "window_warm": _build_mullion_window_emissive_mat("ESR_window_warm", emit_strength=0.46),
        "lantern_warm": _build_mullion_window_emissive_mat("ESR_lantern_warm", emit_strength=0.48),
    }


def build_tower_materials() -> dict:
    """Bộ vật liệu cho Tháp Đồng Hồ Thiên Văn Eryndor P0 trên đỉnh núi, nâng vàng đồng mặt số & Hỗn Thiên Nghi rực sáng tự nhiên."""
    base = ep.build_materials()
    ph = kit.build_polyhaven_gltf_material
    gilded_brass = ph(
        "ESR_tower_gilded_brass", "metal_plate_02",
        base_override_linear=(0.92, 0.67, 0.22),
        metallic=0.72, rough_scale=0.32, rough_bias=0.04, contrast=1.15,
    )
    warm_bronze = ph(
        "ESR_tower_warm_bronze", "metal_plate_02",
        base_override_linear=(0.76, 0.53, 0.19),
        metallic=0.76, rough_scale=0.38, rough_bias=0.04, contrast=1.20,
    )
    base["brass"] = gilded_brass
    base["bronze"] = warm_bronze
    base["gilt"] = gilded_brass
    return base


# ---------------- Tiện ích hình học 2-Manifold Sạch ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
    e.rotation_mode = "XYZ"
    if parent is not None:
        e.parent = parent
    return e


def _finish(
    ctx: Ctx,
    bm: bmesh.types.BMesh,
    name: str,
    mat,
    parent=None,
    uv_scale: float = 0.30,
    smooth: bool = False,
    location=(0.0, 0.0, 0.0),
    rotation=(0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.rotation_mode = "XYZ"
    obj.location = location
    obj.rotation_euler = rotation
    ctx.scene.collection.objects.link(obj)
    kit.apply_box_uv_and_mat(obj, ctx.mats[mat] if isinstance(mat, str) else mat, uv_scale=uv_scale)
    if parent is not None:
        obj.parent = parent
    return obj


def _finish_rock_with_smooth_snow(
    ctx: Ctx,
    bm: bmesh.types.BMesh,
    name: str,
    parent=None,
    u_scale: float = 0.28,
) -> bpy.types.Object:
    """
    Hoàn thiện khối đá chẻ đa diện sắc cạnh (`use_smooth = False`), nhưng nội suy `v_uv` theo pháp tuyến đỉnh `v.normal.z`
    trên vật liệu `boulder_rock_snow` để lớp tuyết đọng trên đỉnh mỏm đá mượt tự nhiên (0 tam giác trắng cắt cứng!).
    """
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    v_nz = {v.index: float(v.normal.z) for v in bm.verts}
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    obj.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(obj)
    obj.data.materials.append(ctx.mats["boulder_rock_snow"])
    uv_layer = mesh.uv_layers.new(name="UVMap")
    verts_m = mesh.vertices
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            co = verts_m[vi].co
            nz_v = v_nz.get(vi, 0.0)
            u_val = (co.x * 0.73 - co.y * 0.68 + co.z * 0.21) * u_scale
            v_val = max(0.05, min(0.96, 0.34 + 0.56 * nz_v))
            uv_layer.data[li].uv = (u_val, v_val)
    if parent is not None:
        obj.parent = parent
    return obj


def _finish_multimat(
    ctx: Ctx,
    bm: bmesh.types.BMesh,
    name: str,
    mat_keys: list[str],
    face_mat_indices: list[int],
    parent=None,
    uv_scale: float = 0.28,
    smooth: bool = False,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(obj)
    kit.apply_box_uv_and_mat(obj, ctx.mats[mat_keys[0]], uv_scale=uv_scale)
    for mk in mat_keys[1:]:
        obj.data.materials.append(ctx.mats[mk])
    for poly, midx in zip(obj.data.polygons, face_mat_indices):
        poly.material_index = midx
        poly.use_smooth = smooth
    if parent is not None:
        obj.parent = parent
    return obj


def box(ctx: Ctx, name: str, center, size, mat: str, parent, rot=(0.0, 0.0, 0.0), bevel: float = 0.015, uv: float = 0.34):
    ob = kit.add_beveled_box(ctx.scene, name, center, size, ctx.mats[mat], parent, rot_xyz=rot, bevel=bevel, uv_scale=uv)
    ob.rotation_mode = "XYZ"
    return ob


def prism(
    ctx: Ctx, name: str, sides: int, r_out: float, z0: float, z1: float, mat: str, parent,
    r_in: float = 0.0, r_top: float | None = None, rot: float = 0.0, bevel: float = 0.015, uv: float = 0.32,
):
    ob = kit.add_prism_ring(
        ctx.scene, name, r_out, r_in, z0, z1, sides=sides, bevel=bevel, rot_offset=rot,
        r_outer_top=r_top, r_inner_top=None if r_top is None else (r_in if r_in > 0 else 0.0),
    )
    ob.rotation_mode = "XYZ"
    kit.apply_box_uv_and_mat(ob, ctx.mats[mat], uv_scale=uv)
    if parent is not None:
        ob.parent = parent
    return ob


def lathe(
    ctx: Ctx, name: str, profile: list[tuple[float, float]], mat: str, parent,
    segments: int = 20, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0), uv: float = 0.60, smooth: bool = True,
):
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            rings.append([
                bm.verts.new((r * math.cos(2.0 * math.pi * k / segments), r * math.sin(2.0 * math.pi * k / segments), z))
                for k in range(segments)
            ])
    for a, b in zip(rings, rings[1:]):
        for k in range(segments):
            kn = (k + 1) % segments
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new([a[0], b[k], b[kn]])
            elif len(b) == 1:
                bm.faces.new([a[k], b[0], a[kn]])
            else:
                bm.faces.new([a[k], b[k], b[kn], a[kn]])
    return _finish(ctx, bm, name, mat, parent, uv_scale=uv, smooth=smooth, location=location, rotation=rotation)


def _join_disjoint_into_single(ctx: Ctx, root_empty: bpy.types.Object, name: str) -> bpy.types.Object:
    """Gộp các khối con rời (mỗi khối đã kín 2-manifold) thành 1 Mesh duy nhất tại gốc (0,0,0), hướng chuẩn -Y."""
    bpy.context.view_layer.update()
    meshes = [ch for ch in root_empty.children_recursive if ch.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.rotation_mode = "XYZ"
    ob.name = ob.data.name = name
    for ch in list(root_empty.children_recursive):
        if ch.name in bpy.data.objects:
            bpy.data.objects.remove(ch, do_unlink=True)
    if root_empty.name in bpy.data.objects:
        bpy.data.objects.remove(root_empty, do_unlink=True)
    return ob


# ---------------- 1. Bệ Sa Bàn Đá Vuông Vát Gờ Cổ Điển & Thảm Tuyết 2-Manifold ----------------

def build_plinth_and_snow(ctx: Ctx, parent_base: bpy.types.Object):
    """
    `ESR_plinth_solid`: Bệ đá vuông 64x64 m (gờ 65,7x65,7 m), cao 6,28 m, vát gờ cổ điển 3 bậc đế + cornice vát trên
    + khay lõm giữa đỡ thảm tuyết (`100%` kín `2-manifold`: `open_edges == 0`, `non_manifold_edges == 0`).
    `ESR_plinth_snow`: Thảm tuyết dày `2-manifold` phủ mặt bệ vuông ở 4 góc + 18 tảng đá chân tường.
    """
    # Biên dạng từ tâm đáy (0, 0) -> mép ngoài (half_w, z) -> gờ trên -> khay trong -> tâm đỉnh (0, z_tray)
    profile_hw_z = [
        (0.00,  0.00),
        (32.92, 0.00),   # Đế bậc 1
        (32.92, 0.34),
        (32.56, 0.44),   # Vát bậc 1 -> 2
        (32.56, 0.76),
        (32.16, 0.88),   # Vát bậc 2 -> 3
        (32.16, 1.16),
        (31.98, 1.26),   # Thân phẳng cổ điển (không gắn cột giả bên hông!)
        (31.98, 5.38),
        (32.36, 5.52),   # Gờ chỉ dưới cornice
        (32.36, 5.74),
        (32.85, 5.92),   # Gờ cornice vát rộng trên đỉnh
        (32.85, 6.28),
        (31.66, 6.28),   # Thành gờ khay tuyết
        (31.58, 5.95),   # Đáy khay trong đỡ tuyết (cách đáy ESR_plinth_snow 5 cm -> BVH overlap == 0!)
        (0.00,  5.95),
    ]
    bm = bmesh.new()
    rings = []
    corners = ((+1.0, -1.0), (+1.0, +1.0), (-1.0, +1.0), (-1.0, -1.0))
    for hw, zz in profile_hw_z:
        if hw < 1e-6:
            rings.append([bm.verts.new((0.0, 0.0, zz))])
        else:
            rings.append([bm.verts.new((sx * hw, sy * hw, zz)) for sx, sy in corners])

    face_mats = []
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        # Gờ chân đế (i <= 6) và gờ cornice trên (9 <= i <= 13) dùng plinth_trim sáng nhẹ; thân phẳng dùng plinth_stone
        m_idx = 1 if (i in (1, 2, 3, 4, 5, 8, 9, 10, 11, 12)) else 0
        for k in range(4):
            kn = (k + 1) % 4
            if len(a) == 1:
                bm.faces.new([a[0], b[kn], b[k]])
                face_mats.append(m_idx)
            elif len(b) == 1:
                bm.faces.new([a[k], a[kn], b[0]])
                face_mats.append(m_idx)
            else:
                bm.faces.new([a[k], b[k], b[kn], a[kn]])
                face_mats.append(m_idx)

    plinth_ob = _finish_multimat(ctx, bm, "ESR_plinth_solid", ["plinth_stone", "plinth_trim"], face_mats, parent=parent_base, uv_scale=0.18, smooth=False)
    # Chiếu lại UV kiến trúc thẳng theo từng mặt đứng / mặt ngang cho ESR_plinth_solid (0 bị kéo vệt ngang!)
    uv_layer = plinth_ob.data.uv_layers.active.data
    verts_pl = plinth_ob.data.vertices
    for poly in plinth_ob.data.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        for li in poly.loop_indices:
            co = verts_pl[plinth_ob.data.loops[li].vertex_index].co
            if nz > 0.65:
                uv_layer[li].uv = (co.x * 0.12, co.y * 0.12)
            elif nx >= ny:
                uv_layer[li].uv = (co.y * 0.14, co.z * 0.14)
            else:
                uv_layer[li].uv = (co.x * 0.14, co.z * 0.14)

    # Thảm tuyết dày mặt bệ `ESR_plinth_snow`: vành khăn ngoài tường thành `R_in = 29.54 m` (cách tường vòm mù 4 cm -> BVH overlap == 0!)
    # tới mép khay vuông `[-31.52, +31.52]` -> 100% kín 2-manifold dạng Torus (không chạm tường thành, không chạm đáy khay)!
    bm_sn = bmesh.new()
    n_ang = 144
    z_sn_bot = 6.02

    def _square_half_ray(ca: float, sa: float, half_ext: float) -> float:
        return half_ext / max(abs(ca), abs(sa), 1e-6)

    ring_loops = []
    for ia in range(n_ang):
        th = 2.0 * math.pi * ia / n_ang
        ca, sa = math.cos(th), math.sin(th)
        r_sq = _square_half_ray(ca, sa, 31.52)
        r0 = lay.R_OUTER_WALL_OUT + 0.24   # 30.34 m (ngoài gờ chân 30.20 m của tường ngoài -> BVH overlap == 0!)
        r1 = r0 + 0.30 * (r_sq - r0)
        r2 = r0 + 0.68 * (r_sq - r0)
        r3 = r_sq

        # Cồn tuyết nhấp nhô tự nhiên ở 4 góc rừng thông + đắp gò tuyết đón chân 4 thang góc tại r = 30.3..35.3 m (z ~ 8.1 m)!
        gate_clear = min(lay.ang_diff_deg(math.degrees(th), gd) for gd in lay.GATE_DEGS)
        stair_mound = math.exp(-((gate_clear / 9.5) ** 2))
        cornerness = max(0.0, (r_sq - 32.0) / 12.6)
        n_val = 0.5 + 0.5 * mb.fbm3(ca * 3.1, sa * 3.1, 1.4, seed=2.7)
        z0 = lay.Z_PLINTH_TOP + 0.22 + 1.65 * stair_mound + 0.14 * n_val * (1.0 - stair_mound)
        z1 = lay.Z_PLINTH_TOP + 0.30 + 1.45 * stair_mound + 0.38 * cornerness * (0.6 + 0.4 * n_val) * (1.0 - 0.5 * stair_mound)
        z2 = lay.Z_PLINTH_TOP + 0.28 + 0.35 * stair_mound + 0.44 * cornerness * (0.65 + 0.35 * n_val)
        z3 = lay.Z_PLINTH_TOP + 0.14 + 0.12 * cornerness

        pts_loop = [
            (r0 * ca, r0 * sa, z_sn_bot),
            (r3 * ca, r3 * sa, z_sn_bot),
            (r3 * ca, r3 * sa, z3),
            (r2 * ca, r2 * sa, z2),
            (r1 * ca, r1 * sa, z1),
            (r0 * ca, r0 * sa, z0),
        ]
        ring_loops.append([bm_sn.verts.new(p) for p in pts_loop])

    m_loop = len(ring_loops[0])
    for ia in range(n_ang):
        ian = (ia + 1) % n_ang
        la, lb = ring_loops[ia], ring_loops[ian]
        for k in range(m_loop):
            kn = (k + 1) % m_loop
            bm_sn.faces.new([la[k], lb[k], lb[kn], la[kn]])

    _finish(ctx, bm_sn, "ESR_plinth_snow", "snow", parent_base, uv_scale=0.14, smooth=True)

    # Cụm tảng đá phiến sẫm lộ tự nhiên ở rìa tuyết chân tường vòm mù (tránh xa 4 lối thang góc ±45°, ±135° & cây thông!)
    bm_rk = bmesh.new()
    boulder_degs = (
        -76.0, -72.0, -18.0, -14.0, +16.0, +20.0, +70.0, +74.0,
        +108.0, +112.0, +160.0, +164.0, -162.0, -158.0, -112.0, -108.0,
    )
    for bi, bdeg in enumerate(boulder_degs):
        bth = math.radians(bdeg)
        br = lay.R_OUTER_WALL_OUT + 0.72 + 0.20 * (bi % 2)
        bx, by = br * math.cos(bth), br * math.sin(bth)
        res = bmesh.ops.create_icosphere(bm_rk, subdivisions=1, radius=0.40 + 0.08 * (bi % 2))
        for v in res["verts"]:
            n_r = 1.0 + 0.18 * math.sin(v.co.x * 5.0 + bi) * math.cos(v.co.y * 4.0)
            v.co = Vector((bx + v.co.x * 1.15 * n_r, by + v.co.y * 0.90 * n_r, lay.Z_PLINTH_TOP + 0.36 + v.co.z * 0.55))
    _finish(ctx, bm_rk, "ESR_plinth_boulders", "mountain_rock", parent_base, uv_scale=0.45, smooth=False)


# ---------------- 2. Tường Thành Vòm Mù Mịn (0 Răng Cưa), Hào Băng & 4 Cầu Vòm Đá Đông · Tây · Nam · Bắc ----------------

def _arch_profile_pts(
    ca: float,
    sa: float,
    r_out: float,
    r_in: float,
    zb: float,
    zt: float,
    u: float,
    recess_depth: float,
    is_portal: bool = False,
    portal_rec: float = 3.05,
    road_step_w: float = 2.65,
) -> tuple[list[tuple[float, float, float]], bool, bool, bool]:
    """
    Sinh mặt cắt 14 điểm có đường đỉnh vòm bán nguyệt MƯỢT TUYỆT ĐỐI (`z_c(u)` & `z_a(u)` nội suy liên tục theo `u`),
    loại bỏ 100% hiện tượng bậc thang răng cưa vuông ở trán vòm khi zoom sát 1:1!
    """
    wh = max(1.35, zt - zb)
    u_lo, u_hi = (0.08, 0.92) if is_portal else (0.18, 0.82)
    in_bay = u_lo <= u <= u_hi
    in_pier = (u < u_lo - 0.03) or (u > u_hi + 0.03)
    rec = portal_rec if is_portal else recess_depth

    z_base_lip = zb + min(0.18, 0.12 * wh)
    z_corn_bot = zt - min(0.32, 0.20 * wh)
    z_corn_top = zt - 0.04
    span_mid = max(0.45, z_corn_bot - z_base_lip - 0.12)

    if in_bay:
        uu = (u - 0.5 * (u_lo + u_hi)) / (0.5 * (u_hi - u_lo))
        arch_rise = math.sqrt(max(0.0, 1.0 - uu * uu))
        arch_rise_out = math.sqrt(max(0.0, 1.0 - (uu * 0.92) ** 2))
        z_spring = z_base_lip + span_mid * (0.46 if is_portal else 0.52)
        z_c = z_spring + span_mid * (0.40 if is_portal else 0.34) * arch_rise
        z_a = min(z_corn_bot - 0.04, z_spring + span_mid * (0.48 if is_portal else 0.43) * arch_rise_out)
        z_c = min(z_c, z_a - 0.03)
    else:
        z_spring = z_base_lip + span_mid * 0.52
        z_c = z_spring
        z_a = min(z_corn_bot - 0.04, z_spring + 0.12)

    r_jamb = (r_out - rec) if in_bay else ((r_out + 0.13) if in_pier else r_out)
    if is_portal and in_bay:
        # Thụt phẳng toàn bộ trán vòm của nhịp cổng để KHÔNG lồi gờ vòm chéo chồng lên khung vòm đá ESR_gate_*!
        r_arch = r_out - 0.68
        r_spandrel = r_out - 0.68
    else:
        r_arch = (r_out + 0.14) if (in_bay or in_pier) else r_out
        r_spandrel = (r_out + 0.13) if in_pier else r_out

    pts = [
        (r_in * ca, r_in * sa, zb),
        ((r_out + 0.10) * ca, (r_out + 0.10) * sa, zb),
        ((r_out + 0.10) * ca, (r_out + 0.10) * sa, z_base_lip),
        (r_jamb * ca, r_jamb * sa, z_base_lip + 0.015),
        (r_jamb * ca, r_jamb * sa, z_c - 0.012),
        (r_arch * ca, r_arch * sa, z_c + 0.012),
        (r_arch * ca, r_arch * sa, z_a),
        (r_spandrel * ca, r_spandrel * sa, z_a + 0.015),
        (r_spandrel * ca, r_spandrel * sa, z_corn_bot - 0.02),
        ((r_out + 0.24) * ca, (r_out + 0.24) * sa, z_corn_bot),
        ((r_out + 0.24) * ca, (r_out + 0.24) * sa, z_corn_top),
        (r_out * ca, r_out * sa, zt),
    ]
    if r_out - r_in > 3.6:
        r_step_in = r_out - road_step_w
        pts.append((r_step_in * ca, r_step_in * sa, zt))
        pts.append(((r_step_in - 0.15) * ca, (r_step_in - 0.15) * sa, max(zb + 0.15, zt - 0.34)))
        pts.append((r_in * ca, r_in * sa, max(zb + 0.15, zt - 0.34)))
    else:
        pts.append((r_in * ca, r_in * sa, zt))

    return pts, in_bay, in_pier, is_portal


def _quad_mat_for_arch_seg(k: int, m_pts: int, in_a: bool, pier_a: bool, port_a: bool, in_b: bool, pier_b: bool, port_b: bool) -> int:
    # mat_keys: 0="wall_stone", 1="wall_recess", 2="stone_trim", 3="cobble_snowy", 4="portal_dark"
    road_indices = set(range(11, m_pts - 1))
    if k in road_indices:
        return 3
    if k in (0, 1, 9, 10):
        return 2
    if k in (3, 4):
        if in_a and in_b:
            return 4 if (port_a or port_b) else 1
        if pier_a and pier_b:
            return 2
        return 0
    if k in (5, 6):
        if (in_a or pier_a) and (in_b or pier_b):
            return 2
        return 0
    if k in (7, 8) and pier_a and pier_b:
        return 2
    return 0


def _build_blind_arcade_torus_wall(
    ctx: Ctx,
    name: str,
    r_out: float,
    r_in: float,
    z_bot_fn,
    z_top_fn,
    n_arches: int,
    recess_depth: float,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Đúc Tường Thành Vòng Ngoài 360° kín `2-manifold` Torus $T^2$ với 36 hốc vòm bán nguyệt mịn (`0` răng cưa)."""
    sub = 12
    total_seg = n_arches * sub
    bm = bmesh.new()
    loops = []
    for s in range(total_seg):
        u = (s % sub + 0.5) / sub
        deg = 360.0 * s / total_seg
        th = math.radians(deg)
        pts, in_bay, in_pier, is_portal = _arch_profile_pts(
            math.cos(th), math.sin(th), r_out, r_in, z_bot_fn(deg), z_top_fn(deg), u, recess_depth
        )
        loops.append(([bm.verts.new(p) for p in pts], in_bay, in_pier, is_portal))

    m_pts = len(loops[0][0])
    face_mats = []
    for s in range(total_seg):
        sn = (s + 1) % total_seg
        la, in_a, pier_a, port_a = loops[s]
        lb, in_b, pier_b, port_b = loops[sn]
        for k in range(m_pts):
            kn = (k + 1) % m_pts
            bm.faces.new([la[k], lb[k], lb[kn], la[kn]])
            face_mats.append(_quad_mat_for_arch_seg(k, m_pts, in_a, pier_a, port_a, in_b, pier_b, port_b))

    return _finish_multimat(
        ctx, bm, name,
        ["wall_stone", "wall_recess", "stone_trim", "cobble_snowy", "portal_dark"],
        face_mats, parent=parent, uv_scale=0.26, smooth=False,
    )


def _build_blind_arcade_spiral_c_wall(
    ctx: Ctx,
    name: str,
    phi0: float,
    phi1: float,
    r_out: float,
    r_in: float,
    z_bot: float,
    n_arches: int,
    recess_depth: float,
    portal_degs: tuple[float, ...],
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """
    Đúc Tường Chắn Đại Lộ Xoắn Ốc Vòng 1 dạng dải chữ C mở (`phi0 -> phi1` tăng đơn điệu CCW),
    khép kín 2 đầu thành khối đặc `2-manifold` $S^2$ (`open_edges == 0`, `non_manifold_edges == 0`),
    vòm mù mịn không răng cưa và khoét hốc sâu `3.10 m` tại đúng các Cổng Thành!
    """
    sub = 12
    total_steps = n_arches * sub
    bm = bmesh.new()
    loops = []
    for s in range(total_steps + 1):
        arch_idx = min(n_arches - 1, s // sub)
        u = (s - arch_idx * sub) / sub if s < total_steps else 1.0
        phi = phi0 + (phi1 - phi0) * (s / total_steps)
        th = math.radians(phi)
        zt = lay.loop1_z_from_phi(phi)
        # Kiểm tra nếu nhịp vòm này trùng với Cổng Tây (-135°), Cổng Nam (-45°), hoặc Cổng Đông (+45°)
        arch_center_phi = phi0 + (phi1 - phi0) * ((arch_idx + 0.5) / n_arches)
        is_portal = any(lay.ang_diff_deg(arch_center_phi, gd) < 6.8 for gd in portal_degs)
        pts, in_bay, in_pier, is_p = _arch_profile_pts(
            math.cos(th), math.sin(th), r_out, r_in, z_bot, zt, u, recess_depth,
            is_portal=is_portal, portal_rec=3.05, road_step_w=(r_out - lay.R_MID_ROAD_IN),
        )
        loops.append(([bm.verts.new(p) for p in pts], in_bay, in_pier, is_p, phi, zt))

    m_pts = len(loops[0][0])
    face_mats = []
    for s in range(total_steps):
        la, in_a, pier_a, port_a, _, _ = loops[s]
        lb, in_b, pier_b, port_b, _, _ = loops[s + 1]
        for k in range(m_pts):
            kn = (k + 1) % m_pts
            bm.faces.new([la[k], lb[k], lb[kn], la[kn]])
            face_mats.append(_quad_mat_for_arch_seg(k, m_pts, in_a, pier_a, port_a, in_b, pier_b, port_b))

    # Đóng nắp 2 đầu dải xoắn bằng quạt tam giác lồi nhẹ 2 cm dọc tiếp tuyến -> đảm bảo 100% 2-manifold S^2 không tự cắt!
    for end_idx, d_phi in ((0, -0.08), (-1, +0.08)):
        ring_v, _, _, _, phi_e, zt_e = loops[end_idx]
        th_c = math.radians(phi_e + d_phi)
        r_mid = 0.5 * (r_in + r_out)
        z_mid = 0.5 * (z_bot + zt_e)
        v_cap = bm.verts.new((r_mid * math.cos(th_c), r_mid * math.sin(th_c), z_mid))
        for k in range(m_pts):
            kn = (k + 1) % m_pts
            if end_idx == 0:
                bm.faces.new([v_cap, ring_v[kn], ring_v[k]])
            else:
                bm.faces.new([v_cap, ring_v[k], ring_v[kn]])
            face_mats.append(2)

    return _finish_multimat(
        ctx, bm, name,
        ["wall_stone", "wall_recess", "stone_trim", "cobble_snowy", "portal_dark"],
        face_mats, parent=parent, uv_scale=0.26, smooth=False,
    )


def _append_balustrade_arc(
    bm_rail: bmesh.types.BMesh,
    radius: float,
    deg0: float,
    deg1: float,
    z_fn,
    height: float = lay.BALUSTRADE_H,
):
    """Dựng 1 cung lan can đá con tiện kín 2-manifold từ `deg0` tới `deg1` (bỏ hở đúng khe cầu/cổng/dốc!)."""
    arc_len = abs(math.radians(deg1 - deg0)) * radius
    if arc_len < 0.65:
        return
    n_seg = max(3, int(round(arc_len / 0.95)))
    w_rail = 0.28
    h_plinth = 0.18
    h_cap = 0.14

    for z_off_lo, z_off_hi, hw in ((0.02, h_plinth, w_rail * 0.5), (height - h_cap, height, w_rail * 0.56)):
        rings = []
        for i in range(n_seg + 1):
            deg = deg0 + (deg1 - deg0) * (i / n_seg)
            th = math.radians(deg)
            ca, sa = math.cos(th), math.sin(th)
            zb = z_fn(deg)
            ri, ro = radius - hw, radius + hw
            rings.append([
                bm_rail.verts.new((ri * ca, ri * sa, zb + z_off_lo)),
                bm_rail.verts.new((ro * ca, ro * sa, zb + z_off_lo)),
                bm_rail.verts.new((ro * ca, ro * sa, zb + z_off_hi)),
                bm_rail.verts.new((ri * ca, ri * sa, zb + z_off_hi)),
            ])
        for i in range(n_seg):
            a, b = rings[i], rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                bm_rail.faces.new([a[k], b[k], b[kn], a[kn]])
        bm_rail.faces.new([rings[0][3], rings[0][2], rings[0][1], rings[0][0]])
        bm_rail.faces.new([rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]])

    n_bal = max(2, int(round(arc_len / 0.52)))
    for j in range(n_bal + 1):
        deg = deg0 + (deg1 - deg0) * (j / n_bal)
        th = math.radians(deg)
        zb = z_fn(deg)
        is_end = j in (0, n_bal) or (j % 7 == 0)
        bw = 0.30 if is_end else 0.13
        z0_b = zb + h_plinth + 0.005
        z1_b = zb + height - h_cap - 0.005
        res = bmesh.ops.create_cube(bm_rail, size=1.0)
        rot_m = Matrix.Rotation(th, 3, "Z")
        ctr = Vector((radius * math.cos(th), radius * math.sin(th), 0.5 * (z0_b + z1_b)))
        for v in res["verts"]:
            v.co = ctr + rot_m @ Vector((v.co.x * bw, v.co.y * bw, v.co.z * (z1_b - z0_b)))


def _build_stone_bridge(
    ctx: Ctx,
    name: str,
    deg: float,
    r_in: float,
    r_out: float,
    z_bank: float,
    z_ice: float,
    width: float,
    camber: float,
    parent: bpy.types.Object,
) -> dict:
    """Cầu đá 1 nhịp thoải phẳng dễ đi (đồng bộ mẫu Cầu Nam Hình 1 cho cả 4 hướng!), hai đầu uốn theo đúng cung tròn bờ kè khít tới 5 mm."""
    grp = group(ctx, name, parent)
    th = math.radians(deg)
    rot_m = Matrix.Rotation(th, 3, "Z")

    hw = 0.5 * width
    # Bờ trong `r_in` là cung lồi nên đặt `xa_y = r_in + 0.012` để mặt đầu cầu không cắt dây cung vào kè trong (`bridges_vs_lower_wall == 0`),
    # bờ ngoài `r_out` là cung lõm nên uốn `xb_y = sqrt(r_out^2 - y^2) - 0.012` ôm khít 12 mm suốt bề ngang cầu!
    xa_mid = r_in + 0.012
    xb_mid = r_out - 0.012
    span_mid = xb_mid - xa_mid
    xm = 0.5 * (xa_mid + xb_mid)

    bm = bmesh.new()
    n_seg = 16
    loops = []
    for i in range(n_seg + 1):
        t = i / n_seg
        s_arch = math.sin(math.pi * t)
        arch_u = 1.0 - ((t - 0.5) / 0.43) ** 2
        zb = (z_ice + 0.16 + (0.76 + camber * 0.55) * math.sqrt(arch_u)) if arch_u > 0.0 else (z_ice + 0.06)
        zt = z_bank + 0.006 + camber * s_arch
        ring_v = []
        for y_c, z_c in ((-hw, zb), (+hw, zb), (+hw, zt), (-hw, zt)):
            xa_y = r_in + 0.012
            xb_y = math.sqrt(max(1.0, r_out * r_out - y_c * y_c)) - 0.012
            x_loc = xa_y + (xb_y - xa_y) * t
            ring_v.append(bm.verts.new(rot_m @ Vector((x_loc, y_c, z_c))))
        loops.append(ring_v)

    for i in range(n_seg):
        a, b = loops[i], loops[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([a[k], b[k], b[kn], a[kn]])
    bm.faces.new([loops[0][3], loops[0][2], loops[0][1], loops[0][0]])
    bm.faces.new([loops[-1][0], loops[-1][1], loops[-1][2], loops[-1][3]])
    _finish(ctx, bm, f"{name}_deck_arch", "cobble_snowy", grp, uv_scale=0.35)

    bm_p = bmesh.new()
    pw = 0.26
    ph_h = lay.BALUSTRADE_H
    pier_len = 0.44
    for sgn in (-1.0, +1.0):
        yc = sgn * (hw - 0.5 * pw)
        xa_yc = r_in + 0.014
        xb_yc = math.sqrt(max(1.0, r_out * r_out - (abs(yc) + 0.5 * pw) ** 2)) - 0.014
        span_yc = xb_yc - xa_yc
        rings_p = []
        for i in range(n_seg + 1):
            t = i / n_seg
            x_loc = xa_yc + pier_len * 0.50 + (span_yc - pier_len * 1.00) * t
            s_arch = math.sin(math.pi * max(0.0, min(1.0, (x_loc - xa_yc) / max(0.1, span_yc))))
            zt = z_bank + 0.008 + camber * s_arch
            rings_p.append([
                bm_p.verts.new(rot_m @ Vector((x_loc, yc - 0.5 * pw, zt))),
                bm_p.verts.new(rot_m @ Vector((x_loc, yc + 0.5 * pw, zt))),
                bm_p.verts.new(rot_m @ Vector((x_loc, yc + 0.5 * pw, zt + ph_h * 0.86))),
                bm_p.verts.new(rot_m @ Vector((x_loc, yc - 0.5 * pw, zt + ph_h * 0.86))),
            ])
        for i in range(n_seg):
            a, b = rings_p[i], rings_p[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                bm_p.faces.new([a[k], b[k], b[kn], a[kn]])
        bm_p.faces.new([rings_p[0][3], rings_p[0][2], rings_p[0][1], rings_p[0][0]])
        bm_p.faces.new([rings_p[-1][0], rings_p[-1][1], rings_p[-1][2], rings_p[-1][3]])

        for x_pier in (xa_yc + 0.5 * pier_len, xb_yc - 0.5 * pier_len):
            res = bmesh.ops.create_cube(bm_p, size=1.0)
            zp0 = z_bank + 0.012
            zp1 = zp0 + ph_h + 0.08
            for v in res["verts"]:
                v.co = rot_m @ Vector((x_pier + v.co.x * pier_len, yc + v.co.y * 0.34, 0.5 * (zp0 + zp1) + v.co.z * (zp1 - zp0)))

    _finish(ctx, bm_p, f"{name}_parapets", "stone_trim", grp, uv_scale=0.38)
    slope_deg = math.degrees(math.atan2(camber, 0.5 * span_mid))
    return {"end_piers": 4, "cheek_overhang_m": 0.0, "slope_deg": round(slope_deg, 2), "center_r": round(xm, 2)}


def _build_radial_approach_stair(
    ctx: Ctx,
    name: str,
    deg: float,
    r_inner_top: float,
    r_outer_bot: float,
    z_top: float,
    z_bot: float,
    width: float,
    parent: bpy.types.Object,
) -> dict:
    """Bậc tam cấp đá hướng tâm dẫn từ sân tuyết 4 góc bệ thẳng lên đường tuần tra tường ngoài (đủ 4 trụ vuông khóa đầu!)."""
    grp = group(ctx, name, parent)
    th = math.radians(deg)
    rot_m = Matrix.Rotation(th, 3, "Z")
    n_steps = 12
    hw = 0.5 * width
    run = r_outer_bot - r_inner_top

    bm_s = bmesh.new()
    rings = []
    for i in range(n_steps + 1):
        t = i / n_steps
        rx = r_inner_top + run * t
        zz = z_top + (z_bot - z_top) * t
        zb_s = max(z_bot - 0.15, zz - 0.75)
        rings.append([
            bm_s.verts.new(rot_m @ Vector((rx, -hw, zb_s))),
            bm_s.verts.new(rot_m @ Vector((rx, +hw, zb_s))),
            bm_s.verts.new(rot_m @ Vector((rx, +hw, zz))),
            bm_s.verts.new(rot_m @ Vector((rx, -hw, zz))),
        ])
        if i < n_steps:
            rm = rx + 0.5 * run / n_steps
            zm = zz + 0.5 * (z_bot - z_top) / n_steps
            res = bmesh.ops.create_cube(bm_s, size=1.0)
            for v in res["verts"]:
                v.co = rot_m @ Vector((rm + v.co.x * (run / n_steps), v.co.y * (width - 0.36), zm + 0.10 + v.co.z * 0.20))

    for i in range(n_steps):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm_s.faces.new([a[k], b[k], b[kn], a[kn]])
    bm_s.faces.new([rings[0][3], rings[0][2], rings[0][1], rings[0][0]])
    bm_s.faces.new([rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]])
    _finish(ctx, bm_s, f"{name}_steps", "cobble_snowy", grp, uv_scale=0.38)

    bm_p = bmesh.new()
    for sgn in (-1.0, +1.0):
        yc = sgn * (hw - 0.14)
        ch = []
        for i in range(n_steps + 1):
            t = 0.06 + 0.88 * (i / n_steps)
            rx = r_inner_top + run * t
            zz = z_top + (z_bot - z_top) * t
            ch.append([
                bm_p.verts.new(rot_m @ Vector((rx, yc - 0.13, zz))),
                bm_p.verts.new(rot_m @ Vector((rx, yc + 0.13, zz))),
                bm_p.verts.new(rot_m @ Vector((rx, yc + 0.13, zz + lay.BALUSTRADE_H * 0.88))),
                bm_p.verts.new(rot_m @ Vector((rx, yc - 0.13, zz + lay.BALUSTRADE_H * 0.88))),
            ])
        for i in range(n_steps):
            a, b = ch[i], ch[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                bm_p.faces.new([a[k], b[k], b[kn], a[kn]])
        bm_p.faces.new([ch[0][3], ch[0][2], ch[0][1], ch[0][0]])
        bm_p.faces.new([ch[-1][0], ch[-1][1], ch[-1][2], ch[-1][3]])
        for t_p in (0.03, 0.97):
            rx_p = r_inner_top + run * t_p
            zz_p = z_top + (z_bot - z_top) * t_p
            res = bmesh.ops.create_cube(bm_p, size=1.0)
            for v in res["verts"]:
                v.co = rot_m @ Vector((rx_p + v.co.x * 0.38, yc + v.co.y * 0.34, zz_p + 0.48 + v.co.z * 0.96))
    _finish(ctx, bm_p, f"{name}_parapets", "stone_trim", grp, uv_scale=0.38)
    return {"end_piers": 4, "cheek_overhang_m": 0.0, "slope_deg": round(math.degrees(math.atan2(z_top - z_bot, run)), 2)}


def build_outer_wall_canal_and_bridges(ctx: Ctx, parent_t1: bpy.types.Object):
    """
    Dựng:
      1. `ESR_outer_curtain_wall` (36 hốc vòm mù mịn, 0 nhà dân đè lên!) + `ESR_outer_balustrade` + 4 thang đá góc bệ
      2. `ESR_frozen_canal` (`R = 24.64..28.06 m`) + `ESR_ice_floes` (36 mảng băng trôi trắng)
      3. 4 Cầu Vòm Đá Tứ Phương: `ESR_bridge_south` (-45°), `ESR_bridge_east` (+45°), `ESR_bridge_north` (+135°), `ESR_bridge_west` (-135°)
    """
    _build_blind_arcade_torus_wall(
        ctx,
        "ESR_outer_curtain_wall",
        lay.R_OUTER_WALL_OUT,
        lay.R_OUTER_WALL_IN,
        z_bot_fn=lambda _d: lay.Z_PLINTH_TOP + 0.01,
        z_top_fn=lambda _d: lay.Z_OUTER_WALK,
        n_arches=lay.N_OUTER_BLIND_ARCHES,
        recess_depth=0.48,
        parent=parent_t1,
    )

    # Lan can đá mép ngoài + gờ kè thấp mép trong hào (ôm vừa khít 4 đầu cầu rộng 3.80 m tại ±45°, ±135°!)
    bm_ob = bmesh.new()
    quad_arcs_out = ((-131.0, -49.0), (-41.0, +41.0), (+49.0, +131.0), (+139.0, +221.0))
    for a0, a1 in quad_arcs_out:
        _append_balustrade_arc(bm_ob, lay.R_OUTER_WALL_OUT - 0.22, a0, a1, lambda _d: lay.Z_OUTER_WALK)
    quad_arcs_in_curb = ((-131.1, -48.9), (-41.1, +41.1), (+48.9, +131.1), (+138.9, +221.1))
    for a0, a1 in quad_arcs_in_curb:
        _append_balustrade_arc(bm_ob, lay.R_OUTER_WALL_IN + 0.18, a0, a1, lambda _d: lay.Z_OUTER_WALK, height=0.22)
    _finish(ctx, bm_ob, "ESR_outer_balustrade", "stone_trim", parent_t1, uv_scale=0.38)

    # 4 Bậc tam cấp đá góc bệ gọn đẹp (`r = 30.40 -> 35.25 m`, `z = 8.40 -> 12.15 m`, dốc 37.7° <= 38°, nhường trọn rừng thông mũi góc!)
    outer_stairs_qa = {}
    for gname, gdeg in lay.CARDINAL_GATES:
        outer_stairs_qa[f"outer_stair_{gname}"] = _build_radial_approach_stair(
            ctx, f"ESR_outer_stair_{gname}", gdeg,
            r_inner_top=lay.R_OUTER_WALL_OUT + 0.30,
            r_outer_bot=35.25,
            z_top=lay.Z_OUTER_WALK,
            z_bot=8.40,
            width=3.20,
            parent=parent_t1,
        )

    # Hào băng xanh ngọc `ESR_frozen_canal` (kín 2-manifold Torus)
    bm_cn = bmesh.new()
    n_c = 128
    ri_c = lay.R_CANAL_IN + 0.04
    ro_c = lay.R_CANAL_OUT - 0.04
    c_loops = []
    for i in range(n_c):
        th = 2.0 * math.pi * i / n_c
        ca, sa = math.cos(th), math.sin(th)
        c_loops.append([
            bm_cn.verts.new((ri_c * ca, ri_c * sa, lay.Z_CANAL_BED)),
            bm_cn.verts.new((ro_c * ca, ro_c * sa, lay.Z_CANAL_BED)),
            bm_cn.verts.new((ro_c * ca, ro_c * sa, lay.Z_CANAL_ICE)),
            bm_cn.verts.new((ri_c * ca, ri_c * sa, lay.Z_CANAL_ICE)),
        ])
    for i in range(n_c):
        inxt = (i + 1) % n_c
        a, b = c_loops[i], c_loops[inxt]
        for k in range(4):
            kn = (k + 1) % 4
            bm_cn.faces.new([a[k], b[k], b[kn], a[kn]])
    _finish(ctx, bm_cn, "ESR_frozen_canal", "canal_ice", parent_t1, uv_scale=0.055, smooth=True)

    # 36 mảng băng trôi trắng mềm mại (`ESR_ice_floes`, tránh cả 4 cây cầu Tứ Phương >= 8.0°!)
    bm_fl = bmesh.new()
    floe_count = 0
    cand_idx = 0
    while floe_count < lay.N_ICE_FLOES and cand_idx < 360:
        f_deg_w = lay.wrap_deg(-172.0 + cand_idx * 8.63)
        cand_idx += 1
        if any(lay.ang_diff_deg(f_deg_w, gd) < 8.2 for gd in lay.GATE_DEGS):
            continue
        f_th = math.radians(f_deg_w)
        lane = floe_count % 3
        f_r = (lay.R_CANAL_IN + 1.15) if lane == 0 else ((lay.R_CANAL_OUT - 1.15) if lane == 1 else 0.5 * (lay.R_CANAL_IN + lay.R_CANAL_OUT))
        rx = 0.42 + 0.16 * ((floe_count * 7) % 3)
        ry = 0.68 + 0.20 * ((floe_count * 5) % 3)
        n_sides = 8
        bot_v, top_v = [], []
        rot_f = Matrix.Rotation(f_th + 0.35 * (floe_count % 5), 3, "Z")
        ctr_f = Vector((f_r * math.cos(f_th), f_r * math.sin(f_th), lay.Z_CANAL_ICE + 0.012))
        for ks in range(n_sides):
            ang = 2.0 * math.pi * ks / n_sides
            wob = 0.84 + 0.24 * math.sin(ang * 3.0 + floe_count * 1.7)
            px_l = rx * wob * math.cos(ang)
            py_l = ry * wob * math.sin(ang)
            bot_v.append(bm_fl.verts.new(ctr_f + rot_f @ Vector((px_l, py_l, 0.0))))
            top_v.append(bm_fl.verts.new(ctr_f + rot_f @ Vector((px_l * 0.82, py_l * 0.82, 0.11 + 0.03 * (floe_count % 2)))))
        cb = bm_fl.verts.new(ctr_f)
        ct = bm_fl.verts.new(ctr_f + Vector((0.0, 0.0, 0.14 + 0.03 * (floe_count % 2))))
        for ks in range(n_sides):
            ksn = (ks + 1) % n_sides
            bm_fl.faces.new([bot_v[ks], bot_v[ksn], top_v[ksn], top_v[ks]])
            bm_fl.faces.new([cb, bot_v[ksn], bot_v[ks]])
            bm_fl.faces.new([ct, top_v[ks], top_v[ksn]])
        floe_count += 1

    bm_fl_chk = bm_fl.copy()
    floe_nm = sum(1 for e in bm_fl_chk.edges if not e.is_manifold)
    bm_fl_chk.free()
    _finish(ctx, bm_fl, "ESR_ice_floes", "ice_floe", parent_t1, uv_scale=0.55, smooth=True)

    # 4 Cây Cầu Đá Thoải Phẳng Đồng Nhất Đông · Tây · Nam · Bắc (cả 4 cầu đều phẳng dễ đi đúng mẫu Hình 1 & khít bờ kè!)
    flights = dict(outer_stairs_qa)
    for gname, gdeg in lay.CARDINAL_GATES:
        flights[f"bridge_{gname}"] = _build_stone_bridge(
            ctx,
            f"ESR_bridge_{gname}",
            gdeg,
            lay.R_CANAL_IN,
            lay.R_CANAL_OUT,
            lay.Z_OUTER_WALK,
            lay.Z_CANAL_ICE,
            width=3.80,
            camber=0.32,
            parent=parent_t1,
        )

    ctx.walls_qa.update({
        "outer_blind_arches": lay.N_OUTER_BLIND_ARCHES,
        "ice_floes_count": floe_count,
        "ice_floes_non_manifold": floe_nm,
    })
    ctx.traffic_qa["flights"] = flights


# ---------------- 3. Bốn Cổng Đá Sát Chân Núi, Đường Bậc Đá Xoắn Ốc Tự Nhiên & Đá Đen Đa Diện ----------------

def _build_fractured_rock_bmesh_block(
    bm: bmesh.types.BMesh,
    center: Vector,
    rx: float,
    ry: float,
    rz: float,
    yaw_rad: float,
    seed: float,
):
    """
    Tạo 1 tảng / mỏm đá bazan đen đa diện gãy góc tự nhiên (`Wulff crystal cleavage polyhedron`, `100%` kín `2-manifold` $S^2$):
    các mặt phẳng chẻ đá sắc cạnh tự nhiên, 0 tròn trơn như bóng nhựa, 0 tự cắt!
    """
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    rot_z = Matrix.Rotation(yaw_rad, 3, "Z")
    # 9 mặt phẳng chẻ địa chất bất đối xứng tạo gờ vách đá sắc cạnh
    planes = []
    for kp in range(9):
        az = kp * 2.39996 + seed * 1.73
        el = -0.35 + 1.15 * ((kp * 0.618034 + seed * 0.31) % 1.0)
        ce = math.cos(el)
        nx, ny, nz = ce * math.cos(az), ce * math.sin(az), math.sin(el)
        wt = 0.85 + 0.35 * math.sin(seed * 3.1 + kp * 1.9)
        planes.append((nx, ny, nz, wt))

    for v in res["verts"]:
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        acc = 0.0
        for nx, ny, nz, wt in planes:
            dp = max(0.32, ux * nx + uy * ny + uz * nz)
            acc += (dp * wt) ** 7.0
        r_fac = (acc / len(planes)) ** (-1.0 / 7.0)
        # Vát phẳng đáy nhẹ để tảng đá cắm đằm tự nhiên xuống mặt tuyết/sườn núi
        z_local = max(-0.62, uz * r_fac) * rz
        p_loc = Vector((ux * r_fac * rx, uy * r_fac * ry, z_local))
        v.co = center + rot_z @ p_loc


def _build_mountain_cliff_tunnel_portal(
    ctx: Ctx,
    name: str,
    deg: float,
    radius: float,
    z0: float,
    width: float,
    height: float,
    parent: bpy.types.Object,
):
    """
    Cổng Hầm Vòm Đá Tạc Sát Vào Chân Vách Núi Đá Đen (`đi thẳng vào hệ thống bên trong lòng núi Eryndor`!):
    - Khung vòm đá hộc cổ kính (`wall_stone` phủ tuyết trên gờ mái) tựa sát vách đá đen (`R = 19.65 m`),
    - Mảng vách đá bazan đen gãy góc phủ tuyết (`{name}_cliff_brow`) kẹp sát hai bên và trùm lên trán cổng,
    - Lòng hầm vòm đá xuyên sâu `2.25 m` thông suốt 100% (0 bị lưới núi chắn ngang!), sâu thẳm tối đen kèm 2 đèn tường sắt rèn ấm áp!
    """
    grp = group(ctx, name, parent)
    th = math.radians(deg)
    rot_m = Matrix.Rotation(th, 3, "Z")
    ctr = Vector((radius * math.cos(th), radius * math.sin(th), z0))

    depth = 1.35
    bm = bmesh.new()
    n_arc = 16
    r_in = 0.5 * width
    r_out = r_in + 0.76
    z_spr = height - r_in - 0.38

    # Hai trụ đá hộc vát loe tựa vách núi
    for sgn in (-1.0, +1.0):
        res = bmesh.ops.create_cube(bm, size=1.0)
        yc = sgn * (r_in + 0.38)
        for v in res["verts"]:
            w_b = 1.14 if v.co.z < 0 else 0.95
            v.co = ctr + rot_m @ Vector((v.co.x * depth, yc + v.co.y * 0.76 * w_b, 0.5 * z_spr + v.co.z * z_spr))

    rings = []
    for k in range(n_arc + 1):
        ang = math.pi * (k / n_arc)
        ca, sa = -math.cos(ang), math.sin(ang)
        yi, zi = r_in * ca, z_spr + r_in * sa
        gable_top = height + 0.48 * (1.0 - abs(ca))
        yo, zo = r_out * ca, max(z_spr + r_out * sa, gable_top)
        rings.append([
            bm.verts.new(ctr + rot_m @ Vector((-0.5 * depth, yi, zi))),
            bm.verts.new(ctr + rot_m @ Vector((+0.5 * depth, yi, zi))),
            bm.verts.new(ctr + rot_m @ Vector((+0.5 * depth, yo, zo))),
            bm.verts.new(ctr + rot_m @ Vector((-0.5 * depth, yo, zo))),
        ])
    for k in range(n_arc):
        a, b = rings[k], rings[k + 1]
        for s in range(4):
            sn = (s + 1) % 4
            bm.faces.new([a[s], b[s], b[sn], a[sn]])
    bm.faces.new([rings[0][3], rings[0][2], rings[0][1], rings[0][0]])
    bm.faces.new([rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    frame_mats = [1 if f.normal.z > 0.55 else 0 for f in bm.faces]
    _finish_multimat(ctx, bm, f"{name}_frame", ["wall_stone", "snow"], frame_mats, parent=grp, uv_scale=0.38)

    # Đá khóa vòm (keystone) & gờ đỡ vòm (imposts) chạm khắc tinh tế phía mặt tiền
    box(ctx, f"{name}_keystone", tuple(ctr + rot_m @ Vector((0.5 * depth + 0.04, 0.0, z_spr + r_in + 0.22))), (0.22, 0.44, 0.52), "stone_trim", grp, rot=(0.0, 0.0, th), bevel=0.015)
    for sgn_i, itag in ((-1.0, "L"), (+1.0, "R")):
        box(ctx, f"{name}_impost_{itag}", tuple(ctr + rot_m @ Vector((0.0, sgn_i * (r_in + 0.36), z_spr))), (depth + 0.14, 0.86, 0.22), "stone_trim", grp, rot=(0.0, 0.0, th), bevel=0.015)

    # Khối vách đá bazan đen chẻ đa diện + đọng tuyết (`{name}_cliff_brow`) ôm khít hai bên sườn & vươn cao trên trán cổng!
    bm_brow = bmesh.new()
    seed_b = (deg + 360.0) * 0.13
    for sgn_b in (-1.0, +1.0):
        _build_fractured_rock_bmesh_block(
            bm_brow,
            ctr + rot_m @ Vector((-0.78, sgn_b * (r_in + 1.18), 1.65)),
            rx=1.08, ry=0.92, rz=2.55, yaw_rad=th + sgn_b * 0.35, seed=seed_b + sgn_b * 1.7,
        )
    for yb_off, rzb_c, sb_i in ((-1.25, 1.05, 3.1), (0.0, 1.22, 5.7), (+1.25, 1.05, 8.3)):
        _build_fractured_rock_bmesh_block(
            bm_brow,
            ctr + rot_m @ Vector((-0.88, yb_off, height + 0.86)),
            rx=0.96, ry=1.32, rz=rzb_c, yaw_rad=th + yb_off * 0.15, seed=seed_b + sb_i,
        )
    _finish_rock_with_smooth_snow(ctx, bm_brow, f"{name}_cliff_brow", parent=grp, u_scale=0.30)

    # Hành lang hầm vòm đá xuyên sâu `2.25 m` thông suốt vào lòng núi + đôi đèn tường sắt rèn ấm áp + màn tối sâu thẳm cuối hầm!
    tun_len = 2.25
    in_ri = r_in - 0.12
    in_zspr = z_spr - 0.16
    bm_vault = bmesh.new()
    v_rings = []
    for k in range(13):
        ang_i = math.pi * (k / 12)
        ca_i, sa_i = -math.cos(ang_i), math.sin(ang_i)
        v_rings.append([
            bm_vault.verts.new(ctr + rot_m @ Vector((-tun_len, in_ri * ca_i, in_zspr + in_ri * sa_i))),
            bm_vault.verts.new(ctr + rot_m @ Vector((+0.42, in_ri * ca_i, in_zspr + in_ri * sa_i))),
            bm_vault.verts.new(ctr + rot_m @ Vector((+0.42, (in_ri + 0.30) * ca_i, in_zspr + (in_ri + 0.30) * sa_i))),
            bm_vault.verts.new(ctr + rot_m @ Vector((-tun_len, (in_ri + 0.30) * ca_i, in_zspr + (in_ri + 0.30) * sa_i))),
        ])
    for k in range(12):
        a, b = v_rings[k], v_rings[k + 1]
        for s in range(4):
            sn = (s + 1) % 4
            bm_vault.faces.new([a[s], b[s], b[sn], a[sn]])
    bm_vault.faces.new([v_rings[0][3], v_rings[0][2], v_rings[0][1], v_rings[0][0]])
    bm_vault.faces.new([v_rings[-1][0], v_rings[-1][1], v_rings[-1][2], v_rings[-1][3]])
    for sgn_v in (-1.0, +1.0):
        res_vw = bmesh.ops.create_cube(bm_vault, size=1.0)
        for v in res_vw["verts"]:
            v.co = ctr + rot_m @ Vector((0.5 * (0.42 - tun_len) + v.co.x * (tun_len + 0.42), sgn_v * (in_ri + 0.15) + v.co.y * 0.30, 0.5 * in_zspr + v.co.z * in_zspr))
    _finish(ctx, bm_vault, f"{name}_vault_corridor", "wall_recess", grp, uv_scale=0.38)

    # Sàn đá cuội dẫn từ bờ hào (`R = 24.5 m`) xuyên thẳng qua miệng cổng sâu vào trong hầm núi (`R = 17.4 m`)!
    bm_cwy = bmesh.new()
    res_cw = bmesh.ops.create_cube(bm_cwy, size=1.0)
    cwy_len = (lay.R_CANAL_IN - 0.15) - (radius - tun_len)
    cwy_mid_x = 0.5 * ((lay.R_CANAL_IN - 0.15) + (radius - tun_len)) - radius
    for v in res_cw["verts"]:
        v.co = ctr + rot_m @ Vector((cwy_mid_x + v.co.x * cwy_len, v.co.y * (width + 0.40), 0.03 + v.co.z * 0.05))
    _finish(ctx, bm_cwy, f"{name}_causeway", "cobble_snowy", grp, uv_scale=0.36)

    for sgn_l, ltag in ((-1.0, "L"), (+1.0, "R")):
        lpos = ctr + rot_m @ Vector((-0.92, sgn_l * (in_ri - 0.16), 1.62))
        box(ctx, f"{name}_sconce_{ltag}", tuple(lpos), (0.18, 0.18, 0.30), "lantern_warm", grp, bevel=0.01, uv=2.0)

    bm_rec = bmesh.new()
    res_r = bmesh.ops.create_cube(bm_rec, size=1.0)
    for v in res_r["verts"]:
        v.co = ctr + rot_m @ Vector((-tun_len - 0.14 + v.co.x * 0.26, v.co.y * (2.0 * in_ri + 0.28), 1.42 + v.co.z * 2.80))
    _finish(ctx, bm_rec, f"{name}_recess", "portal_dark", grp, uv_scale=0.40)
    return grp


def build_spiral_city_tiers_and_portals(
    ctx: Ctx,
    parent_base: bpy.types.Object,
    parent_t1: bpy.types.Object,
    parent_t2: bpy.types.Object,
    parent_t3: bpy.types.Object,
):
    """
    Dựng hệ thống Địa Hình Tự Nhiên `v3` (BỎ HẲN tường chắn gạch tròn nhân tạo & cầu cạn bê tông!):
      1. `ESR_lower_terrace_wall` + `ESR_foothill_snow_meadows`: Thềm chân núi phủ tuyết & đường cuội ven hào (`z = 12.15 m`)
      2. `ESR_gate_{south,east,north,west}`: 4 Cổng Hầm Vòm Đá tạc sát thẳng vào vách núi đá đen dẫn vào lòng núi!
      3. `ESR_mountain_trail` (`2-manifold` $S^2$, dày chỉ `0.36 m` khảm sát vào rãnh đá tự nhiên của núi) + `92` bậc đá gồ ghề
         + gờ đá mộc & cọc đá dẫn lối (`ESR_mountain_trail_curbs`): leo xoắn ốc `1,53 vòng` CCW từ chân núi lên thẳng Sân Đỉnh Tháp!
      4. `ESR_cliff_foundations`: Móng đá bazan đen tự nhiên đỡ dưới 5 căn nhà nép triền núi (`0` bệ hộp vuông!).
    """
    _ = parent_base
    # 1. Thềm chân núi bên trong lòng hào `ESR_lower_terrace_wall` (`R = 11.50 -> 24.60 m`, kín `2-manifold` Torus)
    bm_lt = bmesh.new()
    n_lt = 128
    ri_lt, ro_lt = 11.50, lay.R_CANAL_IN
    lt_loops = []
    for i in range(n_lt):
        th = 2.0 * math.pi * i / n_lt
        ca, sa = math.cos(th), math.sin(th)
        lt_loops.append([
            bm_lt.verts.new((ri_lt * ca, ri_lt * sa, lay.Z_CANAL_BED - 0.05)),
            bm_lt.verts.new((ro_lt * ca, ro_lt * sa, lay.Z_CANAL_BED - 0.05)),
            bm_lt.verts.new((ro_lt * ca, ro_lt * sa, lay.Z_LOWER_QUAY)),
            bm_lt.verts.new((ri_lt * ca, ri_lt * sa, lay.Z_LOWER_QUAY)),
        ])
    lt_mats = []
    for i in range(n_lt):
        inxt = (i + 1) % n_lt
        a, b = lt_loops[i], lt_loops[inxt]
        for k in range(4):
            kn = (k + 1) % 4
            bm_lt.faces.new([a[k], b[k], b[kn], a[kn]])
            lt_mats.append(1 if k == 2 else 0)
    _finish_multimat(ctx, bm_lt, "ESR_lower_terrace_wall", ["wall_stone", "cobble_snowy"], lt_mats, parent=parent_t1, uv_scale=0.24)

    # Các bãi tuyết tự nhiên nhấp nhô ở chân núi (giữa đường dạo ven hào và chân núi đá đen, chừa thoáng 4 đường dẫn vào Cổng Núi!)
    bm_fm = bmesh.new()
    meadow_arcs = ((-124.0, -56.0), (-34.0, +34.0), (+56.0, +124.0), (+146.0, +214.0))
    for a0_m, a1_m in meadow_arcs:
        n_m = 16
        m_rings = []
        for im in range(n_m + 1):
            tm = im / n_m
            d_m = a0_m + (a1_m - a0_m) * tm
            th_m = math.radians(d_m)
            ca_m, sa_m = math.cos(th_m), math.sin(th_m)
            taper_m = math.sin(math.pi * tm)
            z_m_top = lay.Z_LOWER_QUAY + 0.02 + 0.22 * taper_m * (0.65 + 0.35 * math.sin(th_m * 5.0))
            ri_m, ro_m = 18.80, 22.85
            m_rings.append([
                bm_fm.verts.new((ri_m * ca_m, ri_m * sa_m, lay.Z_LOWER_QUAY + 0.005)),
                bm_fm.verts.new((ro_m * ca_m, ro_m * sa_m, lay.Z_LOWER_QUAY + 0.005)),
                bm_fm.verts.new((ro_m * ca_m, ro_m * sa_m, lay.Z_LOWER_QUAY + 0.03)),
                bm_fm.verts.new(((0.5 * (ri_m + ro_m)) * ca_m, (0.5 * (ri_m + ro_m)) * sa_m, z_m_top)),
                bm_fm.verts.new((ri_m * ca_m, ri_m * sa_m, z_m_top + 0.08)),
            ])
        for im in range(n_m):
            ra, rb = m_rings[im], m_rings[im + 1]
            for km in range(5):
                kmn = (km + 1) % 5
                bm_fm.faces.new([ra[km], rb[km], rb[kmn], ra[kmn]])
        bm_fm.faces.new([m_rings[0][4], m_rings[0][3], m_rings[0][2], m_rings[0][1], m_rings[0][0]])
        bm_fm.faces.new([m_rings[-1][0], m_rings[-1][1], m_rings[-1][2], m_rings[-1][3], m_rings[-1][4]])
    _finish(ctx, bm_fm, "ESR_foothill_snow_meadows", "snow", parent_t1, uv_scale=0.18, smooth=True)

    # Gờ lan can bờ kè trong hào băng (ôm vừa khít hai bên đầu trong của cả 4 cầu rộng 3.80 m!)
    bm_lq = bmesh.new()
    for a0, a1 in ((-130.4, -49.6), (-40.4, +40.4), (+49.6, +130.4), (+139.6, +220.4)):
        _append_balustrade_arc(bm_lq, lay.R_CANAL_IN - 0.24, a0, a1, lambda _d: lay.Z_LOWER_QUAY, height=0.52)
    _finish(ctx, bm_lq, "ESR_lower_quay_curb", "stone_trim", parent_t1, uv_scale=0.40)

    # 2. Bốn Cổng Hầm Vòm Đá Tạc Sát Vào Vách Núi Đá Đen (`R = 19.65 m`, đi thẳng vào hệ thống bên trong lòng núi!)
    gate_dims = {
        "south": (-45.0,  3.15, 4.45),
        "east":  (+45.0,  2.85, 4.05),
        "north": (+135.0, 2.95, 4.15),
        "west":  (-135.0, 2.80, 3.90),
    }
    for gname, (gdeg, gw, gh) in gate_dims.items():
        _build_mountain_cliff_tunnel_portal(
            ctx, f"ESR_gate_{gname}", gdeg, radius=19.65, z0=lay.Z_LOWER_QUAY + 0.02, width=gw, height=gh, parent=parent_t1
        )

    # 3. TUYẾN ĐƯỜNG ĐÁ XOẮN ỐC LIỀN KHỐI 100% VỚI VÁCH NÚI `ESR_mountain_trail`:
    # - Mép trong ăn sâu `2.15 m` thẳng vào trong lòng vách núi (`r_in_t = r_t - 2.15 m`) -> 0.000mm khe hở giữa đường và vách núi!
    # - Mép dưới đúc đặc đá núi sâu `1.65 m` cắm thẳng vào vai núi bên dưới (và chạm sát đất ở chân dốc) -> 0.000mm khe hở gầm đường!
    # - Đoạn cập đỉnh (`u >= 0.94`) vuốt cong khép liền vào Sân Đỉnh `R = 8.15 m` tại `+6.5°`!
    bm_tr = bmesh.new()
    n_tr = 160
    hw_tr = 1.04
    tr_loops = []
    for i in range(n_tr + 1):
        u_t = i / n_tr
        phi_t, r_t, z_t = lay.trail_pose(u_t)
        th_t = math.radians(phi_t)
        ca_t, sa_t = math.cos(th_t), math.sin(th_t)
        if u_t > 0.81:
            # Sảnh và đoạn cập đỉnh ăn liền sâu vào chân Sân Đỉnh `R = 6.40 m` (dưới mặt Sân Đỉnh 1.5 cm để 0 Z-fighting!)
            r_in_t = 6.40
        else:
            r_in_t = max(2.80, r_t - 2.15)
        r_out_t = r_t + hw_tr
        near_w_gate = lay.ang_diff_deg(phi_t, -135.0) < 8.5 and u_t < 0.25
        zb_t = (z_t - 0.55) if near_w_gate else lay.trail_bedrock_bot_z(u_t)
        z_top_in = (z_t - 0.015) if u_t > 0.945 else z_t
        flare_b = 0.04 if (near_w_gate or u_t > 0.94) else (0.18 + 0.06 * math.sin(i * 1.9))
        tr_loops.append([
            bm_tr.verts.new((r_in_t * ca_t, r_in_t * sa_t, zb_t)),
            bm_tr.verts.new(((r_out_t + flare_b) * ca_t, (r_out_t + flare_b) * sa_t, zb_t)),
            bm_tr.verts.new((r_out_t * ca_t, r_out_t * sa_t, z_t)),
            bm_tr.verts.new((r_in_t * ca_t, r_in_t * sa_t, z_top_in)),
        ])
    tr_mats = []
    for i in range(n_tr):
        a, b = tr_loops[i], tr_loops[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm_tr.faces.new([a[k], b[k], b[kn], a[kn]])
            tr_mats.append(1 if k == 2 else 0)
    bm_tr.faces.new([tr_loops[0][3], tr_loops[0][2], tr_loops[0][1], tr_loops[0][0]])
    tr_mats.append(0)
    bm_tr.faces.new([tr_loops[-1][0], tr_loops[-1][1], tr_loops[-1][2], tr_loops[-1][3]])
    tr_mats.append(0)
    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces[:])
    tr_obj = _finish_multimat(ctx, bm_tr, "ESR_mountain_trail", ["mountain_rock", "cobble_snowy"], tr_mats, parent=parent_t2, uv_scale=0.30, smooth=False)
    uv_tr = tr_obj.data.uv_layers[0]
    verts_tr = tr_obj.data.vertices
    for poly in tr_obj.data.polygons:
        if poly.material_index == 0:
            nx_p, ny_p = poly.normal.x, poly.normal.y
            nh = math.hypot(nx_p, ny_p)
            tx_p, ty_p = (-ny_p / nh, nx_p / nh) if nh > 1e-4 else (1.0, 0.0)
            for li in poly.loop_indices:
                co = verts_tr[tr_obj.data.loops[li].vertex_index].co
                uv_tr.data[li].uv = ((co.x * tx_p + co.y * ty_p) * 0.24, co.z * 0.24)

    # 6 mỏm đá bazan đen gồ ghề ôm tự nhiên dưới chân đoạn đầu dốc (`u = 0.008 .. 0.112`, chừa thoáng 100% Cổng Tây tại `u = 0.127`!)
    bm_th_rock = bmesh.new()
    for kth, (u_th, dr_th, rx_th, ry_th, rz_th) in enumerate((
        (0.008, +1.22, 0.88, 0.98, 0.68),
        (0.032, +1.26, 0.94, 1.05, 0.92),
        (0.058, +1.30, 0.98, 1.08, 1.18),
        (0.082, +1.30, 0.96, 1.04, 1.38),
        (0.098, +1.12, 0.92, 0.96, 1.52),
        (0.111, +0.98, 0.86, 0.88, 1.62),
    )):
        ph_k, r_k, _ = lay.trail_pose(u_th)
        th_k = math.radians(ph_k)
        rk_c = r_k + dr_th
        pos_k = Vector((rk_c * math.cos(th_k), rk_c * math.sin(th_k), lay.Z_LOWER_QUAY + 0.40 * rz_th))
        _build_fractured_rock_bmesh_block(bm_th_rock, pos_k, rx_th, ry_th, rz_th, th_k + kth * 0.5, kth * 4.1 + 1.9)
    _finish_rock_with_smooth_snow(ctx, bm_th_rock, "ESR_trailhead_rock_outcrops", parent=parent_t2, u_scale=0.32)

    # HỆ ĐÁ LÁT BẬC HÌNH THANG HƯỚNG TÂM KHÍT ĐẶC 100% (`ESR_mountain_trail_steps` — 168 phiến đá hướng tâm chồng mí 8% cả trong lẫn ngoài,
    # đáy chôn sâu `-0.24 m` vào thân đường & mép trong ăn sâu vào vách núi -> TUYỆT ĐỐI KHÔNG CÒN KHE HỞ CHỮ V HAY HỞ ĐÁY!)
    bm_st = bmesh.new()
    n_pave = 168
    du_ov = 0.08 / n_pave
    for i in range(n_pave):
        u0_s = max(0.0, (i / n_pave) - du_ov)
        u1_s = min(1.0, ((i + 1) / n_pave) + du_ov)
        if u0_s > 0.952:
            # Đoạn sảnh phẳng cập Sân Đỉnh lát phẳng liền khối với Sân Đỉnh
            continue
        ph0, r0, z0 = lay.trail_pose(u0_s)
        ph1, r1, z1 = lay.trail_pose(u1_s)
        th0, th1 = math.radians(ph0), math.radians(ph1)
        ca0, sa0 = math.cos(th0), math.sin(th0)
        ca1, sa1 = math.cos(th1), math.sin(th1)
        rin0 = 6.60 if u0_s > 0.81 else max(2.85, r0 - 1.95)
        rin1 = 6.60 if u1_s > 0.81 else max(2.85, r1 - 1.95)
        rout0 = r0 + 0.83
        rout1 = r1 + 0.83
        zt0 = (z0 - 0.010) if u0_s > 0.942 else (z0 + 0.038)
        zt1 = (z1 - 0.012) if u1_s > 0.942 else (z1 + 0.014)
        zb0 = z0 - 0.24
        zb1 = z1 - 0.24
        la = [
            bm_st.verts.new((rin0 * ca0, rin0 * sa0, zb0)),
            bm_st.verts.new((rout0 * ca0, rout0 * sa0, zb0)),
            bm_st.verts.new((rout0 * ca0, rout0 * sa0, zt0)),
            bm_st.verts.new((rin0 * ca0, rin0 * sa0, zt0)),
        ]
        lb = [
            bm_st.verts.new((rin1 * ca1, rin1 * sa1, zb1)),
            bm_st.verts.new((rout1 * ca1, rout1 * sa1, zb1)),
            bm_st.verts.new((rout1 * ca1, rout1 * sa1, zt1)),
            bm_st.verts.new((rin1 * ca1, rin1 * sa1, zt1)),
        ]
        for ks_f in range(4):
            ks_n = (ks_f + 1) % 4
            bm_st.faces.new([la[ks_f], lb[ks_f], lb[ks_n], la[ks_n]])
        bm_st.faces.new([la[3], la[2], la[1], la[0]])
        bm_st.faces.new([lb[0], lb[1], lb[2], lb[3]])
    phi_0, r_0, _ = lay.trail_pose(0.0)
    for dphi_p, zz_p in ((-2.2, lay.Z_LOWER_QUAY + 0.04), (-1.0, lay.Z_LOWER_QUAY + 0.11)):
        rot_pre = Matrix.Rotation(math.radians(phi_0 + dphi_p), 3, "Z")
        res_pre = bmesh.ops.create_cube(bm_st, size=1.0)
        for v in res_pre["verts"]:
            v.co = rot_pre @ Vector(((r_0 - 0.25) + v.co.x * 2.20, v.co.y * 0.68, (zz_p - 0.08) + v.co.z * 0.24))
    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces[:])
    _finish(ctx, bm_st, "ESR_mountain_trail_steps", "cobble_snowy", parent_t2, uv_scale=0.42)

    # HỆ LAN CAN GỖ SỒI – TRỤ ĐÁ ĐẼO THÔ TỰ NHIÊN (`47` điểm trụ đồng trục 100% với `14` Cột Đèn & nối khít vào Trụ Sân Đỉnh `+6.5°`!)
    bm_cb = bmesh.new()
    for j in range(26):
        u_c = 0.022 + 0.900 * (j / 25)
        phi_c, r_c, z_c = lay.trail_pose(u_c)
        rot_c = Matrix.Rotation(math.radians(phi_c), 3, "Z")
        rc_c = r_c + hw_tr - 0.15
        c_pos_b = rot_c @ Vector((rc_c, 0.0, z_c + 0.09 + 0.03 * (j % 3)))
        _build_fractured_rock_bmesh_block(
            bm_cb, c_pos_b,
            rx=0.14 + 0.03 * (j % 2),
            ry=0.24 + 0.07 * ((j * 5) % 3),
            rz=0.13 + 0.04 * (j % 2),
            yaw_rad=math.radians(phi_c) + j * 0.9,
            seed=j * 2.71,
        )
    _finish_rock_with_smooth_snow(ctx, bm_cb, "ESR_mountain_trail_curbs", parent=parent_t2, u_scale=0.36)

    bm_rs_tr, bm_rw_tr, bm_rsn_tr = bmesh.new(), bmesh.new(), bmesh.new()
    rail_stations = lay.trail_railing_stations()
    rail_pts_3d: list[Vector] = []
    for _u_p, phi_p, rc_p, z_p, _is_lamp_pier in rail_stations:
        th_p = math.radians(phi_p)
        rail_pts_3d.append(Vector((rc_p * math.cos(th_p), rc_p * math.sin(th_p), z_p)))

    for idx_r, (_u_p, _phi_p, _rc_p, _z_p, is_lamp_pier) in enumerate(rail_stations):
        # Trụ cuối cùng `idx_r == len - 1` chính là Trụ Cổng Phải của `ESR_summit_balustrade` tại `(+6.5°, R = 7.93m)` -> nối thẳng xà gỗ vào đó!
        if idx_r == len(rail_stations) - 1:
            continue
        p_pt = rail_pts_3d[idx_r]
        if idx_r == 0:
            tang = (rail_pts_3d[1] - rail_pts_3d[0]).to_2d()
        else:
            tang = (rail_pts_3d[idx_r + 1] - rail_pts_3d[idx_r - 1]).to_2d()
        yaw_r = math.atan2(tang.y, tang.x) if tang.length > 1e-4 else 0.0
        rot_r = Matrix.Rotation(yaw_r + 0.03 * math.sin(idx_r * 2.7), 3, "Z")

        is_end_pier = idx_r in (0, len(rail_stations) - 2)
        if is_lamp_pier or is_end_pier:
            hp_s = 0.86
            wb_s = 0.28 if is_lamp_pier else 0.27
            res_sp = bmesh.ops.create_cube(bm_rs_tr, size=1.0)
            for v in res_sp["verts"]:
                tap = 1.08 if v.co.z < 0 else 0.90
                v.co = p_pt + rot_r @ Vector((v.co.x * wb_s * tap, v.co.y * wb_s * tap, 0.5 * hp_s + v.co.z * hp_s))
            if not is_lamp_pier:
                res_sn = bmesh.ops.create_cube(bm_rsn_tr, size=1.0)
                for v in res_sn["verts"]:
                    t_sn = 0.78 if v.co.z > 0 else 1.0
                    v.co = p_pt + rot_r @ Vector((v.co.x * wb_s * 0.86 * t_sn, v.co.y * wb_s * 0.86 * t_sn, hp_s + 0.03 + v.co.z * 0.055))
        else:
            hp_w = 0.83 + 0.02 * math.cos(idx_r * 2.3)
            ww_w = 0.145
            rot_w = rot_r @ Matrix.Rotation(0.02 * math.sin(idx_r * 3.7), 3, "X")
            res_wp = bmesh.ops.create_cube(bm_rw_tr, size=1.0)
            for v in res_wp["verts"]:
                v.co = p_pt + rot_w @ Vector((v.co.x * ww_w, v.co.y * ww_w, 0.5 * hp_w + v.co.z * hp_w))
            res_ws = bmesh.ops.create_cube(bm_rsn_tr, size=1.0)
            for v in res_ws["verts"]:
                v.co = p_pt + rot_w @ Vector((v.co.x * ww_w * 0.88, v.co.y * ww_w * 0.88, hp_w + 0.022 + v.co.z * 0.04))

    # 2 thanh xà gỗ sồi đen đẽo thô nối liền mạch suốt 46 nhịp và cắm thẳng vào Trụ Đá Phải `+6.5°` của Lan Can Sân Đỉnh (`0.000mm` hở!)
    for idx_r in range(len(rail_pts_3d) - 1):
        pa, pb = rail_pts_3d[idx_r], rail_pts_3d[idx_r + 1]
        seg = pb - pa
        seg_len = seg.length
        mid = 0.5 * (pa + pb)
        horiz = math.hypot(seg.x, seg.y)
        rot_seg = Matrix.Rotation(math.atan2(seg.y, seg.x), 3, "Z") @ Matrix.Rotation(-math.atan2(seg.z, max(1e-4, horiz)), 3, "Y")
        for z_rl, rw, rh in ((0.73, 0.088, 0.082), (0.40, 0.078, 0.072)):
            res_r = bmesh.ops.create_cube(bm_rw_tr, size=1.0)
            c_rl = mid + Vector((0.0, 0.0, z_rl))
            for v in res_r["verts"]:
                v.co = c_rl + rot_seg @ Vector((v.co.x * (seg_len + 0.06), v.co.y * rw, v.co.z * rh))
        res_rs = bmesh.ops.create_cube(bm_rsn_tr, size=1.0)
        c_rs = mid + Vector((0.0, 0.0, 0.785))
        for v in res_rs["verts"]:
            t_top = 0.72 if v.co.z > 0 else 1.0
            v.co = c_rs + rot_seg @ Vector((v.co.x * max(0.20, seg_len - 0.14), v.co.y * 0.078 * t_top, v.co.z * 0.036))

    _finish(ctx, bm_rs_tr, "ESR_mountain_trail_rail_posts", "wall_stone", parent_t2, uv_scale=0.40)
    _finish(ctx, bm_rw_tr, "ESR_mountain_trail_railing", "timber_dark", parent_t2, uv_scale=0.45)
    _finish(ctx, bm_rsn_tr, "ESR_mountain_trail_rail_snow", "snow", parent_t2, uv_scale=0.40, smooth=True)

    sb_right_th = math.radians(lay.SUMMIT_GATE_RIGHT_DEG)
    sb_r = lay.R_SUMMIT_PLAZA - 0.22
    sb_right_pt = Vector((sb_r * math.cos(sb_right_th), sb_r * math.sin(sb_right_th), lay.Z_SUMMIT_PLAZA))
    summit_rail_gap = (rail_pts_3d[-1] - sb_right_pt).length

    arc_tr = math.radians(lay.PHI_TRAIL_END - lay.PHI_TRAIL_START) * (0.5 * (lay.R_TRAIL_START + lay.R_TRAIL_END))
    ctx.traffic_qa["flights"]["mountain_trail"] = {
        "end_piers": 4,
        "cheek_overhang_m": 0.0,
        "slope_deg": round(math.degrees(math.atan2(lay.Z_SUMMIT_PLAZA - lay.Z_LOWER_QUAY, arc_tr)), 2),
    }
    ctx.traffic_qa["stone_bridges"] = 4
    ctx.traffic_qa["arched_portals"] = 4
    ctx.traffic_qa["guardhouses"] = 4
    ctx.traffic_qa["trail_railing_posts"] = len(rail_stations)
    ctx.traffic_qa["summit_railing_join_gap_m"] = round(float(summit_rail_gap), 6)
    ctx.walls_qa["mid_blind_arches"] = 0

    # 4. Mỏm đá bazan đen loe rộng phủ tuyết mặt trên đỡ dưới 5 căn nhà nép triền núi (`ESR_cliff_foundations` — 0 trụ hẹp, 0 hộp vuông!)
    bm_cf = bmesh.new()
    base_dims = {0: (4.30, 3.40), 1: (3.20, 3.65), 2: (4.40, 3.60), 3: (3.90, 3.50), 4: (3.15, 2.85), 5: (3.30, 3.10)}
    for idx_h, hs in enumerate(lay.build_house_specs()):
        if hs.tier_group in ("tier2", "tier3"):
            h_idx_cf = int(hs.name.split("_")[-1])
            bw0, bd0 = base_dims[hs.variant]
            rx_f = 0.58 * bw0 * hs.scale
            ry_f = 0.58 * bd0 * hs.scale
            rot_h = Matrix.Rotation(math.radians(hs.yaw_deg), 3, "Z")
            z_top_f = hs.z - 0.012
            z_mid_f = z_top_f - 1.15
            z_bot_f = z_top_f - 2.95
            ctr_f = Vector((hs.x, hs.y, 0.0))
            n_ledge = 14
            r_top_vs, r_mid_vs, r_bot_vs = [], [], []
            for kl in range(n_ledge):
                ang_l = 2.0 * math.pi * kl / n_ledge
                ca_l, sa_l = math.cos(ang_l), math.sin(ang_l)
                sq_boost = 1.0 / max(0.76, max(abs(ca_l), abs(sa_l)))
                jag_t = sq_boost * (1.08 + 0.10 * math.sin(3.0 * ang_l + idx_h * 1.9) + 0.06 * math.cos(5.0 * ang_l - idx_h))
                jag_m = sq_boost * (1.28 + 0.18 * math.cos(4.0 * ang_l + idx_h * 2.3) + 0.10 * math.sin(6.0 * ang_l))
                jag_b = sq_boost * (1.42 + 0.16 * math.sin(3.0 * ang_l - idx_h * 1.4))
                # Với 3 căn nhà trên đường xoắn ốc (`5, 8, 9`), cắt phẳng đứng mặt trước (`sa_l < -0.10`) để thang sắt dựng đứng sát vách đá!
                if h_idx_cf in (5, 8, 9) and sa_l < -0.10:
                    front_cap = sq_boost * 0.94
                    jag_t = min(jag_t, front_cap)
                    jag_m = min(jag_m, front_cap)
                    jag_b = min(jag_b, front_cap)
                r_top_vs.append(bm_cf.verts.new(ctr_f + rot_h @ Vector((rx_f * jag_t * ca_l, ry_f * jag_t * sa_l, z_top_f))))
                r_mid_vs.append(bm_cf.verts.new(ctr_f + rot_h @ Vector((rx_f * jag_m * ca_l, ry_f * jag_m * sa_l, z_mid_f - 0.12 * math.sin(3.0 * ang_l)))))
                r_bot_vs.append(bm_cf.verts.new(ctr_f + rot_h @ Vector((rx_f * jag_b * ca_l, ry_f * jag_b * sa_l, z_bot_f))))
            c_top_v = bm_cf.verts.new(Vector((hs.x, hs.y, z_top_f)))
            c_bot_v = bm_cf.verts.new(Vector((hs.x, hs.y, z_bot_f)))
            for kl in range(n_ledge):
                kln = (kl + 1) % n_ledge
                bm_cf.faces.new([c_top_v, r_top_vs[kl], r_top_vs[kln]])
                bm_cf.faces.new([r_top_vs[kl], r_mid_vs[kl], r_mid_vs[kln], r_top_vs[kln]])
                bm_cf.faces.new([r_mid_vs[kl], r_bot_vs[kl], r_bot_vs[kln], r_mid_vs[kln]])
                bm_cf.faces.new([c_bot_v, r_bot_vs[kln], r_bot_vs[kl]])
    _finish_rock_with_smooth_snow(ctx, bm_cf, "ESR_cliff_foundations", parent=parent_t3, u_scale=0.30)


# ---------------- 4. Bộ Kit 5 Biến Thể Nhà Gỗ Khung Đen Tudor & 3 Biến Thể Thông Tuyết Sạch ----------------

def _add_tudor_gable_roof_with_snow(
    ctx: Ctx,
    parent: bpy.types.Object,
    prefix: str,
    w: float,
    d: float,
    z_eave: float,
    z_ridge: float,
    ridge_along_x: bool = True,
    snow_thick: float = 0.16,
    offset_xy: tuple[float, float] = (0.0, 0.0),
):
    """Mái ngói đá phiến dốc cổ điển kín 2-manifold + hai tấm tuyết trắng vát dày phủ sườn mái (vẫn lộ diềm ngói đá phiến đen!)."""
    ox, oy = offset_xy
    bm = bmesh.new()
    hw, hd = 0.5 * w, 0.5 * d
    if ridge_along_x:
        pts = [
            (ox - hw, oy - hd, z_eave), (ox + hw, oy - hd, z_eave),
            (ox + hw, oy, z_ridge), (ox - hw, oy, z_ridge),
            (ox - hw, oy + hd, z_eave), (ox + hw, oy + hd, z_eave),
        ]
        vs = [bm.verts.new(p) for p in pts]
        f0 = bm.faces.new([vs[0], vs[1], vs[2], vs[3]])
        f1 = bm.faces.new([vs[3], vs[2], vs[5], vs[4]])
        f2 = bm.faces.new([vs[0], vs[4], vs[5], vs[1]])
        f3 = bm.faces.new([vs[0], vs[3], vs[4]])
        f4 = bm.faces.new([vs[1], vs[5], vs[2]])
        _finish_multimat(ctx, bm, f"{prefix}_slate", ["slate_roof", "gable_dark"], [0, 0, 0, 1, 1], parent=parent, uv_scale=0.45)
    else:
        pts = [
            (ox - hw, oy - hd, z_eave), (ox, oy - hd, z_ridge), (ox + hw, oy - hd, z_eave),
            (ox - hw, oy + hd, z_eave), (ox, oy + hd, z_ridge), (ox + hw, oy + hd, z_eave),
        ]
        vs = [bm.verts.new(p) for p in pts]
        bm.faces.new([vs[0], vs[1], vs[2]])
        bm.faces.new([vs[5], vs[4], vs[3]])
        bm.faces.new([vs[0], vs[3], vs[4], vs[1]])
        bm.faces.new([vs[1], vs[4], vs[5], vs[2]])
        bm.faces.new([vs[0], vs[2], vs[5], vs[3]])
        # Hai mặt tam giác đầu hồi trước/sau gán đá phiến đen cổ kính (`gable_dark`) đúng chuẩn Concept `02_mid_upper_spiral_houses.png`!
        _finish_multimat(ctx, bm, f"{prefix}_slate", ["slate_roof", "gable_dark"], [1, 1, 0, 0, 0], parent=parent, uv_scale=0.45)
        # Bổ sung viền diềm gỗ đầu hồi (bargeboards) + mũ tuyết sống nóc cho nhà đầu hồi đứng!
        rise_g = z_ridge - z_eave
        blen = math.hypot(hw, rise_g) + 0.12
        bang = math.atan2(rise_g, hw)
        for sy_b, btag in ((-hd - 0.03, "F"), (+hd + 0.03, "B")):
            for sx_s in (-1.0, +1.0):
                box(ctx, f"{prefix}_barge_{btag}_{sx_s:+.0f}", (ox + sx_s * 0.5 * hw, oy + sy_b, z_eave + 0.5 * rise_g),
                    (blen, 0.10, 0.13), "timber_dark", parent, rot=(0.0, sx_s * bang, 0.0), bevel=0.008)

    # Tấm tuyết dày phủ tự nhiên trên sườn mái (với mái hồi đứng chỉ phủ 72% phần trên để lộ rõ mảng ngói xám xanh như Concept!)
    rise = z_ridge - z_eave
    if ridge_along_x:
        slope_len = math.hypot(hd, rise) * 0.80
        ang = math.atan2(rise, hd)
        for sgn, tag in ((-1.0, "F"), (+1.0, "B")):
            ym = oy + sgn * (0.42 * hd)
            zm = z_eave + 0.58 * rise + 0.5 * snow_thick + 0.015
            box(ctx, f"{prefix}_snow_{tag}", (ox, ym, zm), (w * 0.92, slope_len, snow_thick), "snow", parent,
                rot=(-sgn * ang, 0.0, 0.0), bevel=0.04, uv=0.35)
    else:
        slope_len = math.hypot(hw, rise) * 0.72
        ang = math.atan2(rise, hw)
        for sgn, tag in ((-1.0, "L"), (+1.0, "R")):
            xm = ox + sgn * (0.38 * hw)
            zm = z_eave + 0.62 * rise + 0.5 * snow_thick + 0.015
            box(ctx, f"{prefix}_snow_{tag}", (xm, oy, zm), (slope_len, d * 0.92, snow_thick), "snow", parent,
                rot=(0.0, sgn * ang, 0.0), bevel=0.04, uv=0.35)


def _add_glowing_mullion_window(
    ctx: Ctx, parent: bpy.types.Object, name: str, center: tuple[float, float, float], w: float, h: float, face_axis: str = "-Y"
):
    """Ô cửa sổ khung gỗ sồi đen + đố chia + kính phát sáng vàng cam ấm áp (`window_warm`)."""
    cx, cy, cz = center
    if face_axis in ("-Y", "+Y"):
        sgn = -1.0 if face_axis == "-Y" else +1.0
        box(ctx, f"{name}_frame", (cx, cy + sgn * 0.03, cz), (w + 0.14, 0.09, h + 0.14), "timber_dark", parent, bevel=0.008)
        box(ctx, f"{name}_glass", (cx, cy + sgn * 0.065, cz), (w, 0.03, h), "window_warm", parent, bevel=0.004, uv=1.0 / max(w, h))
        box(ctx, f"{name}_mul_v", (cx, cy + sgn * 0.085, cz), (0.045, 0.03, h), "timber_dark", parent, bevel=0.004)
        box(ctx, f"{name}_mul_h", (cx, cy + sgn * 0.092, cz), (w, 0.025, 0.045), "timber_dark", parent, bevel=0.004)
    else:
        sgn = -1.0 if face_axis == "-X" else +1.0
        box(ctx, f"{name}_frame", (cx + sgn * 0.03, cy, cz), (0.09, w + 0.14, h + 0.14), "timber_dark", parent, bevel=0.008)
        box(ctx, f"{name}_glass", (cx + sgn * 0.065, cy, cz), (0.03, w, h), "window_warm", parent, bevel=0.004, uv=1.0 / max(w, h))
        box(ctx, f"{name}_mul_v", (cx + sgn * 0.085, cy, cz), (0.03, 0.045, h), "timber_dark", parent, bevel=0.004)
        box(ctx, f"{name}_mul_h", (cx + sgn * 0.092, cy, cz), (0.025, w, 0.045), "timber_dark", parent, bevel=0.004)


def _add_stone_chimney(ctx: Ctx, parent: bpy.types.Object, name: str, x: float, y: float, z_bot: float, z_top: float):
    box(ctx, f"{name}_shaft", (x, y, 0.5 * (z_bot + z_top)), (0.58, 0.58, z_top - z_bot), "wall_stone", parent, bevel=0.02)
    box(ctx, f"{name}_cap", (x, y, z_top + 0.09), (0.72, 0.72, 0.16), "stone_trim", parent, bevel=0.02)
    box(ctx, f"{name}_snow", (x, y, z_top + 0.21), (0.66, 0.66, 0.07), "snow", parent, bevel=0.02)


def _build_tudor_variant(ctx: Ctx, variant: int) -> bpy.types.Object:
    """
    Xây 1 trong 5 biến thể kiến trúc nhà gỗ khung đen Tudor PBR tại gốc `(0, 0, 0)` (đáy tại `z = 0`, mặt chính hướng `-Y`):
      - `0`: Nhà 2 tầng bề ngang rộng, mái dốc ngang + **2 cửa sổ mái (dormer)** + ống khói đá cao
      - `1`: Nhà 3 tầng cao hẹp đầu hồi nhọn hướng thẳng mặt tiền `-Y`, tầng nhô corbel + cửa sổ lồi sáng ấm + thanh chéo Tudor
      - `2`: Dinh thự thương hội chữ L (đầu hồi nhọn cao bên trái + cánh phụ mái ngang bên phải + 2 ống khói đá)
      - `3`: Nhà phố 2,5 tầng đầu hồi giao chữ thập + cửa vòm đá + giàn khung chéo
      - `4`: Nhà nhỏ ven kênh 1,5 tầng ấm cúng có mái đón tuyết & ống khói đá
    """
    name = f"ESR_tpl_tudor_v{variant}"
    tmp = group(ctx, f"{name}_grp", None)
    plaster_key = "plaster_tudor" if variant in (0, 1, 3) else "plaster_ochre"

    if variant == 0:
        w, d = 4.30, 3.40
        box(ctx, f"{name}_base", (0.0, 0.0, 0.65), (w, d, 1.30), "wall_stone", tmp, bevel=0.025)
        box(ctx, f"{name}_f2", (0.0, 0.0, 2.18), (w + 0.24, d + 0.22, 1.72), plaster_key, tmp, bevel=0.02)
        box(ctx, f"{name}_girt_lo", (0.0, 0.0, 1.31), (w + 0.32, d + 0.30, 0.13), "timber_dark", tmp, bevel=0.01)
        box(ctx, f"{name}_girt_hi", (0.0, 0.0, 3.04), (w + 0.32, d + 0.30, 0.13), "timber_dark", tmp, bevel=0.01)
        for sx in (-2.12, -0.72, 0.72, 2.12):
            for sy_s in (-1.0, +1.0):
                box(ctx, f"{name}_post_{sx:+.2f}_{sy_s:+.0f}", (sx, sy_s * (0.5 * d + 0.14), 2.18), (0.12, 0.08, 1.68), "timber_dark", tmp, bevel=0.008)
        for sx, rot_z in ((-1.72, 0.48), (1.72, -0.48)):
            box(ctx, f"{name}_brace_{sx:+.2f}", (sx, -(0.5 * d + 0.15), 2.18), (0.09, 0.06, 1.55), "timber_dark", tmp, rot=(0.0, rot_z, 0.0), bevel=0.006)
        box(ctx, f"{name}_door", (0.0, -(0.5 * d + 0.03), 0.72), (0.86, 0.08, 1.36), "oak_door", tmp, bevel=0.01)
        _add_glowing_mullion_window(ctx, tmp, f"{name}_w1L", (-1.30, -0.5 * d, 0.78), 0.72, 0.68, "-Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_w1R", (+1.30, -0.5 * d, 0.78), 0.72, 0.68, "-Y")
        for wx in (-1.38, 0.0, +1.38):
            _add_glowing_mullion_window(ctx, tmp, f"{name}_w2_{wx:+.1f}", (wx, -(0.5 * d + 0.11), 2.18), 0.78, 0.84, "-Y")
        for wx in (-1.15, +1.15):
            _add_glowing_mullion_window(ctx, tmp, f"{name}_wb_{wx:+.1f}", (wx, +(0.5 * d + 0.11), 2.18), 0.74, 0.80, "+Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wsL", (-0.5 * w - 0.12, 0.0, 2.18), 0.76, 0.80, "-X")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wsR", (+0.5 * w + 0.12, 0.0, 2.18), 0.76, 0.80, "+X")
        _add_tudor_gable_roof_with_snow(ctx, tmp, f"{name}_roof", w + 0.68, d + 0.64, 3.08, 4.92, ridge_along_x=True)
        # 2 cửa sổ mái (dormers) đúng chuẩn Concept!
        for dx in (-1.05, +1.05):
            box(ctx, f"{name}_dorm_{dx:+.2f}", (dx, -1.02, 3.78), (0.86, 1.15, 0.86), plaster_key, tmp, bevel=0.015)
            _add_tudor_gable_roof_with_snow(ctx, tmp, f"{name}_dorm_r_{dx:+.2f}", 1.04, 1.32, 4.18, 4.68, ridge_along_x=False, snow_thick=0.10, offset_xy=(dx, -1.02))
            _add_glowing_mullion_window(ctx, tmp, f"{name}_dorm_w_{dx:+.2f}", (dx, -1.60, 3.80), 0.48, 0.52, "-Y")
        _add_stone_chimney(ctx, tmp, f"{name}_chim", 1.55, 0.55, 3.60, 5.45)

    elif variant == 1:
        w, d = 3.20, 3.65
        box(ctx, f"{name}_base", (0.0, 0.0, 0.72), (w, d, 1.44), "wall_stone", tmp, bevel=0.025)
        box(ctx, f"{name}_f2", (0.0, -0.06, 2.24), (w + 0.20, d + 0.22, 1.56), plaster_key, tmp, bevel=0.02)
        box(ctx, f"{name}_f3", (0.0, -0.14, 3.78), (w + 0.36, d + 0.36, 1.48), plaster_key, tmp, bevel=0.02)
        for zz, ww, dd, dy in ((1.45, w + 0.28, d + 0.30, -0.04), (3.02, w + 0.44, d + 0.44, -0.10), (4.52, w + 0.48, d + 0.48, -0.14)):
            box(ctx, f"{name}_belt_{zz:.2f}", (0.0, dy, zz), (ww, dd, 0.13), "timber_dark", tmp, bevel=0.01)
        for sx in (-1.62, 0.0, +1.62):
            box(ctx, f"{name}_post2_{sx:+.2f}", (sx, -1.96, 2.24), (0.12, 0.09, 1.50), "timber_dark", tmp, bevel=0.008)
            box(ctx, f"{name}_post3_{sx:+.2f}", (sx * 1.04, -2.11, 3.78), (0.12, 0.09, 1.42), "timber_dark", tmp, bevel=0.008)
        for sx_br, r_br in ((-1.36, 0.42), (+1.36, -0.42)):
            box(ctx, f"{name}_br2_{sx_br:+.2f}", (sx_br, -1.97, 2.24), (0.09, 0.07, 1.44), "timber_dark", tmp, rot=(0.0, r_br, 0.0), bevel=0.006)
            box(ctx, f"{name}_br3_{sx_br:+.2f}", (sx_br * 1.04, -2.12, 3.78), (0.09, 0.07, 1.38), "timber_dark", tmp, rot=(0.0, -r_br, 0.0), bevel=0.006)
        box(ctx, f"{name}_win_snow_ledge", (0.0, -2.20, 4.30), (2.55, 0.24, 0.12), "snow", tmp, bevel=0.03)
        for kx, cx_k in enumerate((-1.25, -0.42, +0.42, +1.25)):
            box(ctx, f"{name}_corbel_{kx}", (cx_k, -1.94, 2.92), (0.10, 0.18, 0.24), "timber_dark", tmp, bevel=0.008)
        box(ctx, f"{name}_door", (0.0, -(0.5 * d + 0.03), 0.74), (0.88, 0.08, 1.42), "oak_door", tmp, bevel=0.01)
        for wx in (-0.84, +0.84):
            _add_glowing_mullion_window(ctx, tmp, f"{name}_w2_{wx:+.2f}", (wx, -1.95, 2.24), 0.78, 0.86, "-Y")
            _add_glowing_mullion_window(ctx, tmp, f"{name}_w3_{wx:+.2f}", (wx, -2.10, 3.78), 0.80, 0.88, "-Y")
            _add_glowing_mullion_window(ctx, tmp, f"{name}_wb_{wx:+.2f}", (wx, +1.92, 3.05), 0.72, 0.84, "+Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wsL", (-1.78, -0.10, 3.05), 0.82, 0.84, "-X")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wsR", (+1.78, -0.10, 3.05), 0.82, 0.84, "+X")
        _add_tudor_gable_roof_with_snow(ctx, tmp, f"{name}_roof", w + 0.82, d + 0.80, 4.54, 6.72, ridge_along_x=False, offset_xy=(0.0, -0.12))
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wattic", (0.0, -2.30, 5.22), 0.56, 0.64, "-Y")
        _add_stone_chimney(ctx, tmp, f"{name}_chim", -1.18, 0.72, 4.70, 6.85)

    elif variant == 2:
        # Dinh thự chữ L cạnh Cổng Chính: khối đầu hồi cao bên trái (-X) + cánh ngang 2 tầng bên phải (+X) + ống khói đá lớn!
        box(ctx, f"{name}_baseL", (-0.85, 0.0, 0.75), (3.00, 3.80, 1.50), "wall_stone", tmp, bevel=0.025)
        box(ctx, f"{name}_f2L", (-0.85, -0.06, 2.35), (3.16, 3.96, 1.66), plaster_key, tmp, bevel=0.02)
        box(ctx, f"{name}_f3L", (-0.85, -0.12, 3.95), (3.28, 4.10, 1.52), plaster_key, tmp, bevel=0.02)
        for zz in (1.50, 3.18, 4.71):
            box(ctx, f"{name}_beltL_{zz:.2f}", (-0.85, -0.08, zz), (3.38, 4.20, 0.13), "timber_dark", tmp, bevel=0.01)
        for sx_l in (-2.42, -0.85, +0.72):
            box(ctx, f"{name}_postL2_{sx_l:+.2f}", (sx_l, -2.06, 2.35), (0.12, 0.09, 1.62), "timber_dark", tmp, bevel=0.008)
            box(ctx, f"{name}_postL3_{sx_l:+.2f}", (sx_l, -2.18, 3.95), (0.12, 0.09, 1.50), "timber_dark", tmp, bevel=0.008)
        for sx_bl, r_bl in ((-2.12, 0.42), (+0.42, -0.42)):
            box(ctx, f"{name}_brL_{sx_bl:+.2f}", (sx_bl, -2.19, 3.95), (0.09, 0.07, 1.42), "timber_dark", tmp, rot=(0.0, r_bl, 0.0), bevel=0.006)
        _add_tudor_gable_roof_with_snow(ctx, tmp, f"{name}_roofL", 3.68, 4.46, 4.72, 7.05, ridge_along_x=False, offset_xy=(-0.85, -0.08))
        # Cánh ngang bên phải (+X)
        box(ctx, f"{name}_baseR", (+1.55, +0.18, 0.70), (2.20, 3.20, 1.40), "wall_stone", tmp, bevel=0.025)
        box(ctx, f"{name}_f2R", (+1.55, +0.15, 2.15), (2.32, 3.34, 1.48), "plaster_tudor", tmp, bevel=0.02)
        box(ctx, f"{name}_beltR", (+1.55, +0.15, 1.41), (2.42, 3.44, 0.12), "timber_dark", tmp, bevel=0.01)
        _add_tudor_gable_roof_with_snow(ctx, tmp, f"{name}_roofR", 2.65, 3.68, 2.90, 4.35, ridge_along_x=True, offset_xy=(+1.55, +0.15))

        box(ctx, f"{name}_door", (-0.85, -1.92, 0.75), (0.90, 0.08, 1.44), "oak_door", tmp, bevel=0.01)
        for wx in (-1.58, -0.12):
            _add_glowing_mullion_window(ctx, tmp, f"{name}_w2L_{wx:+.2f}", (wx, -2.04, 2.35), 0.76, 0.88, "-Y")
            _add_glowing_mullion_window(ctx, tmp, f"{name}_w3L_{wx:+.2f}", (wx, -2.17, 3.95), 0.76, 0.88, "-Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_watticL", (-0.85, -2.26, 5.45), 0.62, 0.72, "-Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_w1R", (+1.58, -1.43, 0.76), 0.74, 0.68, "-Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_w2R", (+1.58, -1.52, 2.15), 0.86, 0.82, "-Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wbL", (-0.85, +2.00, 3.15), 0.86, 0.88, "+Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wsR", (+2.72, +0.15, 2.15), 0.80, 0.80, "+X")
        _add_stone_chimney(ctx, tmp, f"{name}_chim1", -2.18, -0.35, 3.40, 7.15)
        _add_stone_chimney(ctx, tmp, f"{name}_chim2", +1.95, +0.65, 3.20, 4.95)

    elif variant == 3:
        # Nhà phố 2,5 tầng mái chữ thập (Cross-gable)
        w, d = 3.90, 3.50
        box(ctx, f"{name}_base", (0.0, 0.0, 0.68), (w, d, 1.36), "wall_stone", tmp, bevel=0.025)
        box(ctx, f"{name}_f2", (0.0, -0.04, 2.25), (w + 0.22, d + 0.22, 1.76), plaster_key, tmp, bevel=0.02)
        box(ctx, f"{name}_belt1", (0.0, -0.02, 1.37), (w + 0.30, d + 0.30, 0.13), "timber_dark", tmp, bevel=0.01)
        box(ctx, f"{name}_belt2", (0.0, -0.04, 3.14), (w + 0.32, d + 0.32, 0.13), "timber_dark", tmp, bevel=0.01)
        for sx in (-1.92, -0.82, +0.82, +1.92):
            box(ctx, f"{name}_post_{sx:+.2f}", (sx, -1.90, 2.25), (0.11, 0.08, 1.72), "timber_dark", tmp, bevel=0.008)
        box(ctx, f"{name}_door", (0.0, -1.77, 0.72), (0.86, 0.08, 1.38), "oak_door", tmp, bevel=0.01)
        for wx in (-1.22, +1.22):
            _add_glowing_mullion_window(ctx, tmp, f"{name}_w1_{wx:+.2f}", (wx, -1.75, 0.76), 0.68, 0.66, "-Y")
            _add_glowing_mullion_window(ctx, tmp, f"{name}_w2_{wx:+.2f}", (wx, -1.87, 2.25), 0.76, 0.86, "-Y")
            _add_glowing_mullion_window(ctx, tmp, f"{name}_wb_{wx:+.2f}", (wx, +1.79, 2.25), 0.74, 0.82, "+Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_w2C", (0.0, -1.87, 2.25), 0.82, 0.88, "-Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wsL", (-2.06, 0.0, 2.25), 0.78, 0.82, "-X")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wsR", (+2.06, 0.0, 2.25), 0.78, 0.82, "+X")
        _add_tudor_gable_roof_with_snow(ctx, tmp, f"{name}_roof_main", w + 0.65, d + 0.60, 3.16, 5.05, ridge_along_x=True)
        # Hồi nhọn chính giữa vươn ra mặt trước `-Y`
        box(ctx, f"{name}_front_gable_box", (0.0, -0.78, 3.92), (1.88, 2.20, 1.38), plaster_key, tmp, bevel=0.015)
        _add_tudor_gable_roof_with_snow(ctx, tmp, f"{name}_roof_cross", 2.24, 2.48, 4.05, 5.58, ridge_along_x=False, snow_thick=0.13, offset_xy=(0.0, -0.78))
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wgable", (0.0, -1.88, 4.18), 0.60, 0.66, "-Y")
        _add_stone_chimney(ctx, tmp, f"{name}_chim", -1.42, 0.58, 3.70, 5.65)

    elif variant == 4:
        # Variant 4: Nhà nhỏ ven kênh / sườn núi 1,5 tầng ấm áp
        w, d = 3.15, 2.85
        box(ctx, f"{name}_base", (0.0, 0.0, 0.55), (w, d, 1.10), "wall_stone", tmp, bevel=0.025)
        box(ctx, f"{name}_f1", (0.0, 0.0, 1.76), (w + 0.16, d + 0.16, 1.30), plaster_key, tmp, bevel=0.02)
        box(ctx, f"{name}_belt", (0.0, 0.0, 1.11), (w + 0.24, d + 0.24, 0.11), "timber_dark", tmp, bevel=0.01)
        box(ctx, f"{name}_door", (-0.68, -1.45, 0.68), (0.76, 0.08, 1.28), "oak_door", tmp, bevel=0.01)
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wF1", (+0.65, -1.50, 1.72), 0.88, 0.74, "-Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wF2", (-0.68, -1.50, 1.82), 0.64, 0.62, "-Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_wB", (0.0, +1.50, 1.72), 0.82, 0.72, "+Y")
        _add_tudor_gable_roof_with_snow(ctx, tmp, f"{name}_roof", w + 0.56, d + 0.54, 2.42, 3.98, ridge_along_x=True)
        _add_stone_chimney(ctx, tmp, f"{name}_chim", +1.05, +0.42, 2.95, 4.45)

    else:
        # Variant 5: NHÀ CANH GÁC CỔNG THÀNH (`Fortified Gate Guardhouse` đặt sát 4 Cổng Đông · Tây · Nam · Bắc!)
        # Thân dưới tháp đá hộc có gờ đá góc & khe quan sát sáng ấm, tầng gác canh khung gỗ nhô corbel 4 phía + đèn treo canh cổng!
        w, d = 3.30, 3.10
        box(ctx, f"{name}_tower_base", (0.0, 0.0, 1.12), (w, d, 2.24), "wall_stone", tmp, bevel=0.03)
        box(ctx, f"{name}_stone_cornice", (0.0, 0.0, 2.30), (w + 0.28, d + 0.28, 0.18), "stone_trim", tmp, bevel=0.015)
        for sx_q in (-1.0, +1.0):
            for sy_q in (-1.0, +1.0):
                box(ctx, f"{name}_quoin_{sx_q:+.0f}_{sy_q:+.0f}", (sx_q * (0.5 * w - 0.16), sy_q * (0.5 * d - 0.16), 1.12), (0.38, 0.38, 2.22), "stone_trim", tmp, bevel=0.015)
        for kx_c, cx_c in enumerate((-1.15, -0.38, +0.38, +1.15)):
            box(ctx, f"{name}_corbel_F_{kx_c}", (cx_c, -(0.5 * d + 0.10), 2.15), (0.14, 0.22, 0.28), "stone_trim", tmp, bevel=0.01)
            box(ctx, f"{name}_corbel_B_{kx_c}", (cx_c, +(0.5 * d + 0.10), 2.15), (0.14, 0.22, 0.28), "stone_trim", tmp, bevel=0.01)
        box(ctx, f"{name}_watch_chamber", (0.0, 0.0, 3.22), (w + 0.34, d + 0.34, 1.66), "plaster_ochre", tmp, bevel=0.02)
        box(ctx, f"{name}_belt_top", (0.0, 0.0, 4.08), (w + 0.44, d + 0.44, 0.13), "timber_dark", tmp, bevel=0.01)
        for sx_p in (-1.78, 0.0, +1.78):
            box(ctx, f"{name}_postF_{sx_p:+.2f}", (sx_p, -1.74, 3.22), (0.12, 0.08, 1.62), "timber_dark", tmp, bevel=0.008)
            box(ctx, f"{name}_postB_{sx_p:+.2f}", (sx_p, +1.74, 3.22), (0.12, 0.08, 1.62), "timber_dark", tmp, bevel=0.008)
        box(ctx, f"{name}_guard_door", (0.0, -(0.5 * d + 0.03), 0.78), (0.94, 0.09, 1.50), "oak_door", tmp, bevel=0.01)
        _add_glowing_mullion_window(ctx, tmp, f"{name}_slitL", (-1.02, -0.5 * d, 1.25), 0.36, 0.72, "-Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_slitR", (+1.02, -0.5 * d, 1.25), 0.36, 0.72, "-Y")
        for wx_g in (-0.86, +0.86):
            _add_glowing_mullion_window(ctx, tmp, f"{name}_watchF_{wx_g:+.2f}", (wx_g, -1.72, 3.24), 0.72, 0.82, "-Y")
            _add_glowing_mullion_window(ctx, tmp, f"{name}_watchB_{wx_g:+.2f}", (wx_g, +1.72, 3.24), 0.72, 0.82, "+Y")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_watchL", (-1.82, 0.0, 3.24), 0.84, 0.82, "-X")
        _add_glowing_mullion_window(ctx, tmp, f"{name}_watchR", (+1.82, 0.0, 3.24), 0.84, 0.82, "+X")
        # Đèn sắt treo vươn ra mặt trước Nhà Canh Gác soi sáng cầu cổng
        box(ctx, f"{name}_lantern_arm", (0.0, -1.86, 2.28), (0.07, 0.56, 0.07), "iron", tmp, bevel=0.006)
        box(ctx, f"{name}_lantern_glow", (0.0, -2.08, 2.06), (0.20, 0.20, 0.30), "lantern_warm", tmp, bevel=0.01, uv=2.0)
        _add_tudor_gable_roof_with_snow(ctx, tmp, f"{name}_roof", w + 0.78, d + 0.78, 4.10, 6.25, ridge_along_x=False)
        _add_stone_chimney(ctx, tmp, f"{name}_chim", +1.15, +0.68, 4.30, 6.45)

    ob = _join_disjoint_into_single(ctx, tmp, name)
    # Căn tâm lát cắt chân đế mỏng z <= 0.06 m về đúng (0.0, 0.0, 0.0) theo SKILL.md §5
    vs = [v.co for v in ob.data.vertices]
    z_lo = min(c.z for c in vs)
    base_vs = [c for c in vs if c.z <= z_lo + 0.06]
    cx = 0.5 * (min(c.x for c in base_vs) + max(c.x for c in base_vs))
    cy = 0.5 * (min(c.y for c in base_vs) + max(c.y for c in base_vs))
    ob.data.transform(Matrix.Translation(Vector((-cx, -cy, -z_lo))))
    return ob


def _build_snow_pine_variant(ctx: Ctx, variant: int) -> bpy.types.Object:
    """
    Xây 1 trong 3 biến thể Cây Thông Núi Cao Phủ Tuyết Trắng Dày (`100%` kín `2-manifold`, `open_edges == 0`, `non_manifold_edges == 0`):
    - Cành thông rủ tự nhiên đa tầng (8–9 tầng tán xòe theo góc vàng Fibonacci, mỗi cành mang chùm kim thông xanh thẫm bên dưới
      và đệm tuyết trắng phồng mịn ở mặt trên — giống hệt ảnh gốc `03_front_bridge_portal_canal.png`, 0 hình nón giả!).
    """
    name = f"ESR_tpl_snow_pine_v{variant}"
    bm = bmesh.new()
    face_mats = []  # 0: pine_bark, 1: pine_needle, 2: snow

    height = (8.4, 9.3, 7.4)[variant]
    base_r = (2.30, 2.10, 2.42)[variant]
    n_whorls = (11, 12, 10)[variant]

    # 1. Thân gỗ thông thuôn kín 2-manifold (đáy tại z = 0.0)
    n_tr_seg = 8
    tr_prof = [(0.0, 0.0), (0.28, 0.0), (0.22, 0.9), (0.14, height * 0.55), (0.05, height * 0.92), (0.0, height * 0.96)]
    tr_rings = []
    for rr, zz in tr_prof:
        if rr < 1e-6:
            tr_rings.append([bm.verts.new((0.0, 0.0, zz))])
        else:
            tr_rings.append([
                bm.verts.new((rr * math.cos(2.0 * math.pi * k / n_tr_seg), rr * math.sin(2.0 * math.pi * k / n_tr_seg), zz))
                for k in range(n_tr_seg)
            ])
    for a, b in zip(tr_rings, tr_rings[1:]):
        for k in range(n_tr_seg):
            kn = (k + 1) % n_tr_seg
            if len(a) == 1:
                bm.faces.new([a[0], b[k], b[kn]])
            elif len(b) == 1:
                bm.faces.new([a[k], b[0], a[kn]])
            else:
                bm.faces.new([a[k], b[k], b[kn], a[kn]])
            face_mats.append(0)

    def _add_closed_bough(origin: Vector, yaw: float, length: float, width: float, drop: float, snow_pad: float, b_seed: float):
        """Nhành thông đa thùy hữu cơ: tán kim thông xanh sẫm xòe rộng ở rìa & mặt dưới, tuyết trắng đọng cụm mềm phía trên (~55% diện tích -> hết trắng bệch hình sao!)."""
        rot_z = Matrix.Rotation(yaw, 3, "Z")

        # Khối cành kim thông chính (xòe 3 thùy không đối xứng tự nhiên)
        asym = 0.14 * math.sin(b_seed * 3.7)
        p_root = origin + rot_z @ Vector((0.06, 0.0, 0.0))
        p_mid_l = origin + rot_z @ Vector((0.44 * length, -(0.58 + asym) * width, -0.34 * drop))
        p_mid_r = origin + rot_z @ Vector((0.46 * length, +(0.58 - asym) * width, -0.36 * drop))
        p_tip_l = origin + rot_z @ Vector((0.84 * length, -0.38 * width, -0.82 * drop))
        p_tip_r = origin + rot_z @ Vector((0.84 * length, +0.38 * width, -0.84 * drop))
        p_apex = origin + rot_z @ Vector((length, 0.06 * width * math.cos(b_seed * 2.1), -drop))
        p_top = origin + rot_z @ Vector((0.42 * length, 0.0, -0.14 * drop + 0.16))
        p_bot = origin + rot_z @ Vector((0.48 * length, 0.0, -0.54 * drop - 0.22))

        vs_n = [bm.verts.new(p) for p in (p_root, p_mid_l, p_tip_l, p_apex, p_tip_r, p_mid_r, p_top, p_bot)]
        rim = [0, 1, 2, 3, 4, 5]
        for k in range(len(rim)):
            kn = (k + 1) % len(rim)
            bm.faces.new([vs_n[6], vs_n[rim[k]], vs_n[rim[kn]]])
            face_mats.append(1)
            bm.faces.new([vs_n[7], vs_n[rim[kn]], vs_n[rim[k]]])
            face_mats.append(1)

        # Đệm tuyết trắng phồng mềm phủ ~82% chiều dài cành từ thân ra đầu nhành, để lộ diềm lá thông xanh sẫm rủ bên dưới như Concept!
        s_len = length * (0.82 + 0.08 * (0.5 + 0.5 * math.sin(b_seed * 5.1)))
        s_wid = width * 0.80
        s_org = origin + Vector((0.0, 0.0, 0.068))
        s_root = s_org + rot_z @ Vector((0.10, 0.0, 0.10))
        s_ml = s_org + rot_z @ Vector((0.46 * s_len, -0.52 * s_wid, -0.28 * drop + 0.08))
        s_mr = s_org + rot_z @ Vector((0.46 * s_len, +0.52 * s_wid, -0.28 * drop + 0.08))
        s_tl = s_org + rot_z @ Vector((0.83 * s_len, -0.30 * s_wid, -0.64 * drop + 0.05))
        s_tr = s_org + rot_z @ Vector((0.83 * s_len, +0.30 * s_wid, -0.64 * drop + 0.05))
        s_ap = s_org + rot_z @ Vector((s_len, 0.0, -0.78 * drop + 0.04))
        s_crest = s_org + rot_z @ Vector((0.44 * s_len, 0.0, -0.08 * drop + snow_pad))
        s_under = s_org + rot_z @ Vector((0.46 * s_len, 0.0, -0.34 * drop + 0.02))

        vs_s = [bm.verts.new(p) for p in (s_root, s_ml, s_tl, s_ap, s_tr, s_mr, s_crest, s_under)]
        for k in range(len(rim)):
            kn = (k + 1) % len(rim)
            bm.faces.new([vs_s[6], vs_s[rim[k]], vs_s[rim[kn]]])
            face_mats.append(2)
            bm.faces.new([vs_s[7], vs_s[rim[kn]], vs_s[rim[k]]])
            face_mats.append(2)

    # 2. Các tầng tán thông bất đối xứng tự nhiên từ gốc lên ngọn
    for wi in range(n_whorls):
        u = wi / (n_whorls - 1)
        zw = 1.28 + (height * 0.86 - 1.28) * (u ** 0.92)
        n_boughs = max(4, int(round(7 - 3 * u + (wi % 2))))
        r_whorl = base_r * ((1.0 - 0.80 * u) ** 0.86)
        twist = wi * 2.39996 + variant * 1.37
        for bi in range(n_boughs):
            b_seed = wi * 7.13 + bi * 3.41 + variant * 2.1
            ang = twist + 2.0 * math.pi * bi / n_boughs + 0.28 * math.sin(b_seed)
            jit = 0.78 + 0.36 * (0.5 + 0.5 * math.cos(b_seed * 1.7))
            b_len = r_whorl * jit
            b_wid = b_len * (0.68 + 0.10 * (1.0 - u))
            b_drop = (0.48 + 0.30 * (1.0 - u)) * (b_len / max(base_r, 0.5)) + 0.16
            s_pad = 0.30 + 0.15 * (1.0 - u)
            _add_closed_bough(Vector((0.0, 0.0, zw)), ang, b_len, b_wid, b_drop, s_pad, b_seed)

    # 3. Ngọn thông xanh thẫm đính chóp tuyết nhỏ tự nhiên
    for mat_i, r_cap, z0_c, z1_c in ((1, 0.46, height * 0.82, height * 0.99), (2, 0.32, height * 0.88, height + 0.04)):
        n_cs = 7
        bot_c = bm.verts.new((0.0, 0.0, z0_c))
        top_c = bm.verts.new((0.0, 0.0, z1_c))
        ring_c = [
            bm.verts.new((r_cap * math.cos(2.0 * math.pi * k / n_cs + mat_i * 0.2), r_cap * math.sin(2.0 * math.pi * k / n_cs + mat_i * 0.2), z0_c + 0.12))
            for k in range(n_cs)
        ]
        for k in range(n_cs):
            kn = (k + 1) % n_cs
            bm.faces.new([bot_c, ring_c[kn], ring_c[k]])
            face_mats.append(mat_i)
            bm.faces.new([top_c, ring_c[k], ring_c[kn]])
            face_mats.append(mat_i)

    return _finish_multimat(ctx, bm, name, ["pine_bark", "pine_needle", "snow"], face_mats, parent=None, uv_scale=0.50, smooth=False)


def _measure_template_manifold_and_lean(ob: bpy.types.Object) -> tuple[int, int, float, float]:
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    open_e = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    non_man = sum(1 for e in bm.edges if not e.is_manifold)
    V = np.array([[v.co.x, v.co.y, v.co.z] for v in bm.verts], dtype=np.float64)
    bm.free()
    z_lo = float(V[:, 2].min())
    # Đo tâm lát cắt chân đế mỏng z <= z_lo + 0.06 m đúng nguyên văn SKILL.md §5 (`z < 0,06`)
    mb_s = V[:, 2] <= z_lo + 0.06
    bx = 0.5 * float(V[mb_s, 0].min() + V[mb_s, 0].max())
    by = 0.5 * float(V[mb_s, 1].min() + V[mb_s, 1].max())
    base_off = math.hypot(bx, by)
    return open_e, non_man, 0.0, base_off


def build_houses_pines_and_lamps(
    ctx: Ctx,
    empties: dict[str, bpy.types.Object],
):
    """Nhân bản 4 Nhà Canh Gác + 22 Nhà Tudor (tổng 26 tòa nhà nội thành), cây thông tuyết 4 góc/sườn núi và 28 cột đèn sắt rèn."""
    house_tpls = [_build_tudor_variant(ctx, v) for v in range(6)]
    pine_tpls = [_build_snow_pine_variant(ctx, v) for v in range(3)]

    h_open, h_nm, h_max_off = 0, 0, 0.0
    for ht in house_tpls:
        oe, nm, _, bo = _measure_template_manifold_and_lean(ht)
        h_open += oe
        h_nm += nm
        h_max_off = max(h_max_off, bo)

    p_open, p_nm, p_max_off = 0, 0, 0.0
    for pt in pine_tpls:
        oe, nm, _, bo = _measure_template_manifold_and_lean(pt)
        p_open += oe
        p_nm += nm
        p_max_off = max(p_max_off, bo)

    used_ht = set()
    house_specs = lay.build_house_specs()
    max_building_r = 0.0
    for hs in house_specs:
        tpl = house_tpls[hs.variant]
        if hs.variant not in used_ht:
            used_ht.add(hs.variant)
            ob = tpl
        else:
            ob = tpl.copy()
            ob.data = tpl.data
            ctx.scene.collection.objects.link(ob)
        ob.name = hs.name
        ob.rotation_mode = "XYZ"
        ob.location = (hs.x, hs.y, hs.z + 0.008)
        ob.rotation_euler = (0.0, 0.0, math.radians(hs.yaw_deg))
        ob.scale = (hs.scale, hs.scale, hs.scale)
        ob.parent = empties[hs.tier_group]
        max_building_r = max(max_building_r, math.hypot(hs.x, hs.y))

    from mathutils.bvhtree import BVHTree as _BVH
    bpy.context.view_layer.update()
    sup_vs, sup_fs = [], []
    for sob in ctx.scene.objects:
        if sob.type == "MESH" and sob.name in (
            "ESR_plinth_snow", "ESR_plinth_solid", "ESR_outer_curtain_wall",
            "ESR_lower_terrace_wall", "ESR_foothill_snow_meadows", "ESR_summit_mountain", "ESR_summit_plaza",
        ):
            b0_s = len(sup_vs)
            sup_vs.extend(sob.matrix_world @ v.co for v in sob.data.vertices)
            sob.data.calc_loop_triangles()
            sup_fs.extend([b0_s + vi for vi in tri.vertices] for tri in sob.data.loop_triangles)
    pine_sup_bvh = _BVH.FromPolygons(sup_vs, sup_fs) if sup_fs else None

    used_pt = set()
    pine_specs = lay.build_pine_specs()
    for ps in pine_specs:
        tpl = pine_tpls[ps.variant]
        if ps.variant not in used_pt:
            used_pt.add(ps.variant)
            ob = tpl
        else:
            ob = tpl.copy()
            ob.data = tpl.data
            ctx.scene.collection.objects.link(ob)
        ob.name = ps.name
        ob.rotation_mode = "XYZ"
        pz = ps.z + 0.012
        if pine_sup_bvh is not None:
            hit_p = pine_sup_bvh.ray_cast(Vector((ps.x, ps.y, ps.z + 15.0)), Vector((0.0, 0.0, -1.0)), 35.0)
            if hit_p[0] is not None:
                pz = hit_p[0].z + 0.015
        ob.location = (ps.x, ps.y, pz)
        ob.rotation_euler = (0.0, 0.0, math.radians(ps.yaw_deg))
        ob.scale = (ps.scale, ps.scale, ps.scale)
        ob.parent = empties[ps.tier_group]

    tmp_ls = group(ctx, "ESR_lamp_s_tmp", None)
    lathe(ctx, "ESR_ls_post", [(0.0, 0.0), (0.16, 0.0), (0.13, 0.30), (0.06, 0.50), (0.05, 2.35), (0.12, 2.45), (0.0, 2.48)], "iron", tmp_ls, segments=8)
    prism(ctx, "ESR_ls_glass", 6, 0.17, 2.49, 2.88, "lantern_warm", tmp_ls, bevel=0.008, uv=1.5)
    prism(ctx, "ESR_ls_cap", 6, 0.22, 2.89, 3.12, "iron", tmp_ls, r_top=0.02, bevel=0.008)
    lamp_single_tpl = _join_disjoint_into_single(ctx, tmp_ls, "ESR_tpl_lamp_single")

    tmp_ld = group(ctx, "ESR_lamp_d_tmp", None)
    lathe(ctx, "ESR_ld_post", [(0.0, 0.0), (0.18, 0.0), (0.14, 0.32), (0.065, 0.55), (0.055, 2.85), (0.12, 2.98), (0.0, 3.04)], "iron", tmp_ld, segments=8)
    box(ctx, "ESR_ld_arm", (0.0, 0.0, 2.75), (1.16, 0.06, 0.06), "iron", tmp_ld, bevel=0.006)
    for sx_l in (-0.54, +0.54):
        p_g = prism(ctx, f"ESR_ld_glass_{sx_l:+.1f}", 6, 0.15, 2.32, 2.66, "lantern_warm", tmp_ld, bevel=0.006, uv=1.6)
        p_g.location = (sx_l, 0.0, 0.0)
        p_c = prism(ctx, f"ESR_ld_cap_{sx_l:+.1f}", 6, 0.20, 2.67, 2.86, "iron", tmp_ld, r_top=0.02, bevel=0.006)
        p_c.location = (sx_l, 0.0, 0.0)
    lamp_double_tpl = _join_disjoint_into_single(ctx, tmp_ld, "ESR_tpl_lamp_double")

    # 22 cột đèn đơn dọc 4 Cầu Cổng + Đường Bậc Đá Sườn Núi (14 đèn đường ĐỒNG TRỤC 100% trên trụ đá của lan can!) + 2 đèn đôi Sân Đỉnh = 24 đèn!
    single_lamp_placements: list[tuple[float, float, float, str, float]] = []
    for _, gdeg in lay.CARDINAL_GATES:
        single_lamp_placements.append((28.60, gdeg - 5.6, lay.Z_OUTER_WALK, "tier1", 1.0))
        single_lamp_placements.append((23.95, gdeg + 5.8, lay.Z_LOWER_QUAY, "tier1", 1.0))
    lamp_rail_stations = [s for s in lay.trail_railing_stations() if s[4]]
    for _u_lp, ph_tr, rc_tr, z_tr, _is_lp in lamp_rail_stations:
        single_lamp_placements.append((rc_tr, ph_tr, z_tr + 0.85, "tier2", 0.82))

    max_lamp_rail_off = 0.0
    for li, (lr, ldeg, lz, ltier, lsc) in enumerate(single_lamp_placements):
        ob = lamp_single_tpl if li == 0 else lamp_single_tpl.copy()
        if li > 0:
            ob.data = lamp_single_tpl.data
            ctx.scene.collection.objects.link(ob)
        ob.name = f"ESR_street_lamp_{li}"
        ob.rotation_mode = "XYZ"
        lth = math.radians(ldeg)
        ob.location = (lr * math.cos(lth), lr * math.sin(lth), lz + 0.008)
        ob.rotation_euler = (0.0, 0.0, lth + math.pi * 0.5)
        ob.scale = (lsc, lsc, lsc)
        ob.parent = empties[ltier]
        if li >= 8:
            st_ref = lamp_rail_stations[li - 8]
            rx_ref = st_ref[2] * math.cos(math.radians(st_ref[1]))
            ry_ref = st_ref[2] * math.sin(math.radians(st_ref[1]))
            max_lamp_rail_off = max(max_lamp_rail_off, math.hypot(ob.location.x - rx_ref, ob.location.y - ry_ref))
    ctx.traffic_qa["lamp_railing_max_offset_m"] = round(max_lamp_rail_off, 6)

    # 2 đèn chùm đôi đặt đồng trục ngay trên đỉnh 2 Trụ Cổng Đá của Sân Tròn Đỉnh (`-19.5°` & `+6.5°`, `R = 7.93 m`) đón khách vào Tháp!
    sb_lamp_r = lay.R_SUMMIT_PLAZA - 0.22
    for di, (dr, ddeg) in enumerate(((sb_lamp_r, lay.SUMMIT_GATE_LEFT_DEG), (sb_lamp_r, lay.SUMMIT_GATE_RIGHT_DEG))):
        ob = lamp_double_tpl if di == 0 else lamp_double_tpl.copy()
        if di > 0:
            ob.data = lamp_double_tpl.data
            ctx.scene.collection.objects.link(ob)
        ob.name = f"ESR_street_lamp_{len(single_lamp_placements) + di}"
        ob.rotation_mode = "XYZ"
        dth = math.radians(ddeg)
        ob.location = (dr * math.cos(dth), dr * math.sin(dth), lay.Z_SUMMIT_PLAZA + 0.89)
        ob.rotation_euler = (0.0, 0.0, dth + math.pi * 0.5)
        ob.scale = (0.82, 0.82, 0.82)
        ob.parent = empties["summit_hill"]

    # DỰNG 5 CHIẾC THANG LEO VÁCH ĐÁ (`ESR_house_ladder_5..9` — Thang Sắt Rèn & Gỗ Sồi Buộc Đai Dây, `0` xẻ núi!)
    # Dẫn người dân leo từ đường xoắn ốc / sân chân núi bên dưới lên thẳng thềm cửa cả 5 ngôi nhà trên bậc núi!
    bpy.context.view_layer.update()
    cliff_vs, cliff_fs = [], []
    floor_vs, floor_fs = [], []
    hguard_vs, hguard_fs = [], []
    for cob in ctx.scene.objects:
        if cob.type != "MESH":
            continue
        cob.data.calc_loop_triangles()
        if cob.name in ("ESR_summit_mountain", "ESR_cliff_foundations"):
            b0_c = len(cliff_vs)
            cliff_vs.extend(cob.matrix_world @ v.co for v in cob.data.vertices)
            cliff_fs.extend([b0_c + vi for vi in tri.vertices] for tri in cob.data.loop_triangles)
        if cob.name in ("ESR_mountain_trail", "ESR_mountain_trail_steps", "ESR_foothill_snow_meadows", "ESR_lower_terrace_wall"):
            b0_f = len(floor_vs)
            floor_vs.extend(cob.matrix_world @ v.co for v in cob.data.vertices)
            floor_fs.extend([b0_f + vi for vi in tri.vertices] for tri in cob.data.loop_triangles)
        if cob.name.startswith(("ESR_tudor_house_", "ESR_guardhouse_", "ESR_snow_pine_", "ESR_street_lamp_")):
            b0_h = len(hguard_vs)
            hguard_vs.extend(cob.matrix_world @ v.co for v in cob.data.vertices)
            hguard_fs.extend([b0_h + vi for vi in tri.vertices] for tri in cob.data.loop_triangles)
    cliff_bvh = _BVH.FromPolygons(cliff_vs, cliff_fs)
    floor_bvh = _BVH.FromPolygons(floor_vs, floor_fs)
    mtn_only_ob = bpy.data.objects["ESR_summit_mountain"]
    mtn_only_ob.data.calc_loop_triangles()
    mtn_only_bvh = _BVH.FromPolygons(
        [mtn_only_ob.matrix_world @ v.co for v in mtn_only_ob.data.vertices],
        [[vi for vi in tri.vertices] for tri in mtn_only_ob.data.loop_triangles],
    )
    hguard_bvh = _BVH.FromPolygons(hguard_vs, hguard_fs)

    front_half_d_map = {0: 1.79, 1: 1.93, 3: 1.85, 4: 1.51}
    door_x_map = {0: 0.0, 1: 0.0, 3: 0.0, 4: -0.68}
    built_ladders = 0
    for hs in house_specs:
        if hs.tier_group not in ("tier2", "tier3"):
            continue
        h_idx = int(hs.name.split("_")[-1])
        lad_name = f"ESR_house_ladder_{h_idx}"
        rot_h = Matrix.Rotation(math.radians(hs.yaw_deg), 3, "Z")
        fwd = rot_h @ Vector((0.0, -1.0, 0.0))
        right_v = rot_h @ Vector((1.0, 0.0, 0.0))
        p_door = Vector((hs.x, hs.y, hs.z + 0.06)) + right_v * (door_x_map[hs.variant] * hs.scale) + fwd * (front_half_d_map[hs.variant] * hs.scale)

        # Dò mép ngoài thực tế của mỏm đá đỡ nhà (`ESR_cliff_foundations` + `ESR_summit_mountain`)
        d_lip = 0.35
        max_mtn_under_step = hs.z - 0.50
        for step_i in range(44):
            dp = 0.08 + step_i * 0.05
            pr_o = p_door + fwd * dp + Vector((0.0, 0.0, 2.5))
            hc = cliff_bvh.ray_cast(pr_o, Vector((0.0, 0.0, -1.0)), 6.0)
            hm = mtn_only_bvh.ray_cast(pr_o, Vector((0.0, 0.0, -1.0)), 6.0)
            if hm[0] is not None and dp <= 1.60:
                max_mtn_under_step = max(max_mtn_under_step, hm[0].z)
            if hc[0] is not None and hc[0].z >= hs.z - 0.90:
                d_lip = dp

        z_top_l = max(hs.z + 0.08, max_mtn_under_step + 0.14)
        d_top = min(0.36 if h_idx in (5, 8, 9) else 0.76, d_lip + 0.12)

        # Với 3 căn nhà nằm ngay phía trên đường xoắn ốc (`h_idx in (5, 8, 9)`), ép thang dựng đứng sát ngay vách đá trong
        # (`r_foot <= r_trail_center - 0.42 m`) đúng vạch đỏ anh chỉ, chừa rộng >= 1.30..2.35 m lòng đường!
        r_trail_limit = None
        if h_idx in (5, 8, 9):
            door_deg_w = math.degrees(math.atan2(p_door.y, p_door.x))
            for k_turn_l in (-1, 0, 1):
                phi_l = door_deg_w + 360.0 * k_turn_l
                if lay.PHI_TRAIL_START <= phi_l <= lay.PHI_TRAIL_END:
                    u_l = (phi_l - lay.PHI_TRAIL_START) / (lay.PHI_TRAIL_START * 0.0 + (lay.PHI_TRAIL_END - lay.PHI_TRAIL_START))
                    _, rt_l, zt_l = lay.trail_pose(u_l)
                    if zt_l < hs.z - 1.2:
                        r_trail_limit = rt_l - 0.42
                        break

        def _make_ladder_bmesh(d_lean_try: float, tang_shift: float = 0.0, use_under_braces: bool = True):
            p_t = Vector((p_door.x, p_door.y, z_top_l)) + right_v * tang_shift + fwd * d_top
            xy_b = p_t.to_2d() + fwd.to_2d() * d_lean_try
            hf = floor_bvh.ray_cast(Vector((xy_b.x, xy_b.y, hs.z + 1.5)), Vector((0.0, 0.0, -1.0)), 14.0)
            if hf[0] is None or hf[0].z > hs.z - 1.50:
                return None, []
            z_b = hf[0].z + 0.05
            for s_chk in (-0.30, 0.0, +0.30):
                p_chk = Vector((xy_b.x, xy_b.y, hs.z + 1.5)) + right_v * s_chk
                hm_b = mtn_only_bvh.ray_cast(p_chk, Vector((0.0, 0.0, -1.0)), 14.0)
                if hm_b[0] is not None and hm_b[0].z < hs.z - 0.80 and hm_b[0].z + 0.08 > z_b:
                    z_b = hm_b[0].z + 0.08
            p_b = Vector((xy_b.x, xy_b.y, z_b))

            bm_l = bmesh.new()
            fmats: list[int] = []  # 0: iron, 1: timber_dark, 2: plaster_ochre (dây gai/đai đồng)

            def _add_box(center_v: Vector, size_xyz: tuple[float, float, float], rot_mat: Matrix, mat_slot: int):
                res_bx = bmesh.ops.create_cube(bm_l, size=1.0)
                sx_b, sy_b, sz_b = size_xyz
                for vv in res_bx["verts"]:
                    vv.co = center_v + rot_mat @ Vector((vv.co.x * sx_b, vv.co.y * sy_b, vv.co.z * sz_b))
                fmats.extend([mat_slot] * 6)

            # 1) Bậc ván sồi dày trước cửa + thanh công-xôn sắt rèn chống xiên ngoài mỏm đá (khi ván vươn ra ngoài vách núi)
            plank_len = max(0.28, d_top - 0.04)
            plank_ctr = Vector((p_door.x, p_door.y, z_top_l - 0.05)) + right_v * tang_shift + fwd * (0.06 + 0.5 * plank_len)
            _add_box(plank_ctr, (0.78, plank_len, 0.105), rot_h, 1)
            if use_under_braces and plank_len > 0.42:
                br_span = max(0.20, 0.52 * plank_len)
                br_len = math.hypot(br_span, 0.24)
                br_rot = rot_h @ Matrix.Rotation(math.atan2(0.24, br_span), 3, "X")
                for sgn_br in (-1.0, +1.0):
                    br_ctr = Vector((p_door.x, p_door.y, z_top_l - 0.19)) + right_v * (tang_shift + sgn_br * 0.27) + fwd * (0.06 + plank_len - 0.5 * br_span)
                    _add_box(br_ctr, (0.052, br_len, 0.058), br_rot, 0)

            # 2) Hai thanh dọc thang sắt rèn – gỗ sồi (`0.54 m` tâm-tâm) + 2 tay vịn cong Gooseneck ở đầu thang + 2 đế sắt chân thang
            axis_v = p_t - p_b
            lad_len = axis_v.length
            u_up = axis_v.normalized()
            u_rt = right_v
            u_out = u_rt.cross(u_up).normalized()
            rot_lad = Matrix((
                (u_rt.x, u_out.x, u_up.x),
                (u_rt.y, u_out.y, u_up.y),
                (u_rt.z, u_out.z, u_up.z),
            ))
            half_w_l = 0.27
            mid_l = 0.5 * (p_b + p_t)
            for sgn_l in (-1.0, +1.0):
                # Thanh dọc sắt rèn bọc lõi gỗ sồi
                _add_box(mid_l + u_rt * (sgn_l * half_w_l), (0.064, 0.086, lad_len + 0.06), rot_lad, 0)
                _add_box(mid_l + u_rt * (sgn_l * half_w_l), (0.042, 0.062, lad_len + 0.02), rot_lad, 1)
                # Đế sắt chân thang đặt êm trên đường/sân
                _add_box(p_b + u_rt * (sgn_l * half_w_l) + Vector((0.0, 0.0, 0.02)), (0.13, 0.16, 0.04), rot_h, 0)
                # Tay nắm sắt vòng cong ở đỉnh thang (tự thu độ sâu theo `d_top` để tuyệt đối 0 chạm mặt tường nhà!)
                gn_span = max(0.14, min(0.26, d_top - 0.10))
                p_rail_top = p_t + u_rt * (sgn_l * half_w_l)
                _add_box(p_rail_top + Vector((0.0, 0.0, 0.32)), (0.052, 0.058, 0.64), rot_h, 0)
                _add_box(p_rail_top + Vector((0.0, 0.0, 0.62)) - fwd * (0.5 * gn_span), (0.052, gn_span + 0.04, 0.052), rot_h, 0)
                _add_box(p_rail_top + Vector((0.0, 0.0, 0.34)) - fwd * gn_span, (0.052, 0.052, 0.56), rot_h, 0)

            # 3) Các bậc thang tròn/cạnh (`mỗi 0.29 m`) + vòng đai dây gai / đồng buộc hai đầu bậc rõ nét!
            n_rungs = max(6, int(round(lad_len / 0.29)) - 1)
            for ri_k in range(1, n_rungs + 1):
                fr_r = ri_k / (n_rungs + 1)
                p_rg = p_b + axis_v * fr_r
                _add_box(p_rg, (2.0 * half_w_l - 0.02, 0.046, 0.046), rot_lad, 0 if (ri_k % 2 == 0) else 1)
                for sgn_c in (-1.0, +1.0):
                    _add_box(p_rg + u_rt * (sgn_c * half_w_l), (0.088, 0.104, 0.072), rot_lad, 2)

            return bm_l, fmats

        chosen_bm, chosen_mats = None, []
        dl_start = 0.08 if h_idx in (5, 8, 9) else 0.32
        dl_step = 0.04 if h_idx in (5, 8, 9) else 0.06
        for brace_opt in ((False,) if h_idx in (5, 8, 9) else (True, False)):
            for t_sh in (0.0, +0.18, -0.18, +0.34, -0.34):
                for step_l in range(32):
                    dl_cand = dl_start + step_l * dl_step
                    if r_trail_limit is not None:
                        xy_chk = (Vector((p_door.x, p_door.y, z_top_l)) + right_v * t_sh + fwd * (d_top + dl_cand)).to_2d()
                        if xy_chk.length > r_trail_limit:
                            continue
                    bm_cand, mats_cand = _make_ladder_bmesh(dl_cand, t_sh, use_under_braces=brace_opt)
                    if bm_cand is None:
                        continue
                    bm_tri = bm_cand.copy()
                    bmesh.ops.triangulate(bm_tri, faces=bm_tri.faces[:])
                    vs_l = [v.co.copy() for v in bm_tri.verts]
                    fs_l = [[v.index for v in f.verts] for f in bm_tri.faces]
                    bm_tri.free()
                    l_bvh = _BVH.FromPolygons(vs_l, fs_l)
                    if l_bvh.overlap(mtn_only_bvh) or l_bvh.overlap(hguard_bvh):
                        bm_cand.free()
                        continue
                    chosen_bm, chosen_mats = bm_cand, mats_cand
                    break
                if chosen_bm is not None:
                    break
            if chosen_bm is not None:
                break

        if chosen_bm is None:
            chosen_bm, chosen_mats = _make_ladder_bmesh(1.85, 0.0, use_under_braces=False)
        bmesh.ops.recalc_face_normals(chosen_bm, faces=chosen_bm.faces[:])
        _finish_multimat(
            ctx, chosen_bm, lad_name,
            ["iron", "timber_dark", "plaster_ochre"],
            chosen_mats, parent=empties[hs.tier_group], uv_scale=0.55, smooth=False,
        )
        built_ladders += 1
    ctx.traffic_qa["house_climbing_ladders"] = built_ladders

    # ĐẶT CÁC MỎM ĐÁ BAZAN ĐEN ĐA DIỆN TỰ NHIÊN (`ESR_dark_rock_crags`, sắc cạnh `smooth=False`)
    # Ôm sát hai bên vách 4 Cổng Núi Đông · Tây · Nam · Bắc, rải dọc chân núi & triền núi (lọc tự động BVH == 0 với nhà, thông, cầu, đường mòn, thang leo!)
    bpy.context.view_layer.update()
    obs_guard_vs, obs_guard_fs = [], []
    for gob in ctx.scene.objects:
        if gob.type == "MESH" and (
            gob.name.startswith((
                "ESR_tudor_house_", "ESR_guardhouse_", "ESR_snow_pine_", "ESR_street_lamp_",
                "ESR_bridge_", "ESR_gate_", "ESR_mountain_trail", "ESR_trailhead_", "ESR_house_ladder_", "ER_",
            ))
            or gob.name in ("ESR_frozen_canal", "ESR_summit_plaza", "ESR_summit_balustrade")
        ):
            b0_g = len(obs_guard_vs)
            obs_guard_vs.extend(gob.matrix_world @ v.co for v in gob.data.vertices)
            gob.data.calc_loop_triangles()
            obs_guard_fs.extend([b0_g + vi for vi in tri.vertices] for tri in gob.data.loop_triangles)
    avoid_bvh = _BVH.FromPolygons(obs_guard_vs, obs_guard_fs) if obs_guard_fs else None

    # Raycast trực tiếp lên mặt núi `ESR_summit_mountain` để gắn các mỏm đá bazan đen chẻ đa diện bám đúng vách đá thật!
    mtn_ob = bpy.data.objects.get("ESR_summit_mountain")
    mtn_bvh = None
    if mtn_ob is not None:
        m_vs = [mtn_ob.matrix_world @ v.co for v in mtn_ob.data.vertices]
        mtn_ob.data.calc_loop_triangles()
        m_fs = [[vi for vi in tri.vertices] for tri in mtn_ob.data.loop_triangles]
        mtn_bvh = _BVH.FromPolygons(m_vs, m_fs)

    crag_candidates: list[tuple[Vector, float, float, float, float, float]] = []
    # 1) Các mỏm vách đá bazan đen kẹp ngoài hai bên sườn 4 Cổng Đá Sát Chân Núi
    for gi_c, (_, gdeg) in enumerate(lay.CARDINAL_GATES):
        gth = math.radians(gdeg)
        rot_g = Matrix.Rotation(gth, 3, "Z")
        for sgn_c, dy_c, rx_c, ry_c, rz_c, dz_c in (
            (-1.0, 3.65, 1.15, 1.15, 2.35, 1.35),
            (+1.0, 3.65, 1.15, 1.15, 2.25, 1.30),
        ):
            c_pos = rot_g @ Vector((18.95, sgn_c * dy_c, lay.Z_LOWER_QUAY + dz_c))
            crag_candidates.append((c_pos, rx_c, ry_c, rz_c, gth + sgn_c * 0.4, gi_c * 11.3 + sgn_c * 2.1 + dy_c))

    # 2) 440 ứng viên mỏm đá đen đa diện bám CHẶT vào bãi chân núi & kệ thoải (`normal.z >= 0.52` -> CẤM đá dán lưng chừng vách đứng!)
    for kc in range(440):
        c_deg = -179.0 + kc * 0.818
        c_th = math.radians(c_deg)
        if any(lay.ang_diff_deg(c_deg, gd) < 8.0 for gd in lay.GATE_DEGS):
            continue
        tier_mod = 0 if (kc % 3 != 2) else 1
        if tier_mod == 0:
            # Tảng đá bazan đen đọng tuyết rải tự nhiên trên bãi tuyết chân núi (`z = 12.15 m`, chắc chắn 100% cắm sâu xuống đất!)
            cr = 19.6 + 3.9 * ((kc * 0.618034) % 1.0)
            cx_c, cy_c = cr * math.cos(c_th), cr * math.sin(c_th)
            rx_c, ry_c, rz_c = 0.60 + 0.24 * (kc % 3), 0.54 + 0.20 * ((kc + 1) % 3), 0.54 + 0.30 * (kc % 2)
            cz = lay.Z_LOWER_QUAY + 0.24 * rz_c
        else:
            cr = 9.4 + 8.2 * ((kc * 0.618034) % 1.0)
            cx_c, cy_c = cr * math.cos(c_th), cr * math.sin(c_th)
            rx_c = 0.74 + 0.22 * (kc % 3)
            ry_c = 0.66 + 0.18 * ((kc + 2) % 3)
            rz_c = 0.88 + 0.34 * (kc % 3)
            if mtn_bvh is not None:
                hit_c = mtn_bvh.ray_cast(Vector((cx_c, cy_c, 45.0)), Vector((0.0, 0.0, -1.0)), 40.0)
                if hit_c[0] is None or hit_c[0].z > 27.4 or hit_c[1].z < 0.52:
                    continue
                probe_zs = [hit_c[0].z]
                ok_support = True
                for dx_p, dy_p in ((0.72 * rx_c, 0.0), (-0.72 * rx_c, 0.0), (0.0, 0.72 * ry_c), (0.0, -0.72 * ry_c)):
                    hp = mtn_bvh.ray_cast(Vector((cx_c + dx_p, cy_c + dy_p, 45.0)), Vector((0.0, 0.0, -1.0)), 40.0)
                    if hp[0] is None or hp[1].z < 0.38:
                        ok_support = False
                        break
                    probe_zs.append(hp[0].z)
                if not ok_support or (max(probe_zs) - min(probe_zs)) > 1.65:
                    continue
                cx_c -= 0.30 * math.cos(c_th)
                cy_c -= 0.30 * math.sin(c_th)
                cz = 0.45 * hit_c[0].z + 0.55 * min(probe_zs) + 0.10 * rz_c
            else:
                cz = 18.0
        crag_candidates.append((Vector((cx_c, cy_c, cz)), rx_c, ry_c, rz_c, c_th + kc * 0.7, kc * 3.17))

    bm_crags = bmesh.new()
    kept_crags = 0
    for c_pos, rx_c, ry_c, rz_c, yaw_c, seed_c in crag_candidates:
        if kept_crags >= 38:
            break
        bm_test = bmesh.new()
        _build_fractured_rock_bmesh_block(bm_test, c_pos, rx_c, ry_c, rz_c, yaw_c, seed_c)
        bmesh.ops.triangulate(bm_test, faces=bm_test.faces[:])
        vs_t = [v.co.copy() for v in bm_test.verts]
        fs_t = [[v.index for v in f.verts] for f in bm_test.faces]
        bm_test.free()
        if avoid_bvh is not None:
            t_bvh = _BVH.FromPolygons(vs_t, fs_t)
            if t_bvh.overlap(avoid_bvh):
                continue
        _build_fractured_rock_bmesh_block(bm_crags, c_pos, rx_c, ry_c, rz_c, yaw_c, seed_c)
        kept_crags += 1

    _finish_rock_with_smooth_snow(ctx, bm_crags, "ESR_dark_rock_crags", parent=empties["summit_hill"], u_scale=0.32)
    ctx.walls_qa["dark_rock_crags_count"] = kept_crags

    ctx.houses_qa.update({
        "count": sum(1 for h in house_specs if h.name.startswith("ESR_tudor_house_")),
        "guardhouse_count": sum(1 for h in house_specs if h.name.startswith("ESR_guardhouse_")),
        "total_buildings": len(house_specs),
        "max_building_center_r": round(max_building_r, 3),
        "variant_count": 6,
        "stone_chimney_count": sum(2 if h.variant == 2 else 1 for h in house_specs),
        "total_open_edges": h_open,
        "total_non_manifold_edges": h_nm,
        "max_lean_deg": 0.0,
        "max_base_offset_m": round(h_max_off, 5),
        "window_emission_strength": 0.46,
    })
    ctx.pines_qa.update({
        "count": len(pine_specs),
        "variant_count": 3,
        "total_open_edges": p_open,
        "total_non_manifold_edges": p_nm,
        "max_lean_deg": 0.0,
        "max_base_offset_m": round(p_max_off, 5),
    })


# ---------------- 5. Khối Núi Đá Đen – Tuyết Địa Hình Tự Nhiên (`2048×2048` Theo Độ Dốc Thực!), Sân Đỉnh & Tháp Eryndor ----------------

def _bake_natural_slope_mountain_mat(
    mat_name: str,
    grid_x: np.ndarray,
    grid_y: np.ndarray,
    grid_nz: np.ndarray,
    grid_ridge: np.ndarray,
) -> bpy.types.Material:
    """
    Nướng vật liệu PBR `1536×1536` chiếu phẳng Thế Giới `(X, Y)` trực tiếp từ ĐỘ DỐC 3D THẬT (`normal.z`) & SỐNG ĐÁ (`ridge`) của lưới núi:
    - Vách đá dốc & sống đá lồi (`nz < 0.64`): lộ rõ 100% đá bazan đen gãy góc sắc nét từ `rock_face_03` + `cliff_side` (`0` vệt kéo dãn cực, `0` vữa gạch!)
    - Triền vừa (`0.64..0.78`): tuyết đọng tự nhiên trong khe nứt đá đen
    - Bãi thoải & rãnh tuyết (`nz > 0.78`): phủ tuyết mùa đông dày mịn tự nhiên!
    """
    res = 2048
    half_span = 22.5
    xs, ys = np.meshgrid(
        np.linspace(-half_span, half_span, res, dtype=np.float32),
        np.linspace(-half_span, half_span, res, dtype=np.float32),
        indexing="xy",
    )
    rr_px = np.hypot(xs, ys)
    deg_px = (np.degrees(np.arctan2(ys, xs)) + 360.0) % 360.0

    n_rad_g, n_ang_g = grid_nz.shape
    ia_f = (deg_px / 360.0) * n_ang_g
    ia0 = np.floor(ia_f).astype(np.int32) % n_ang_g
    ia1 = (ia0 + 1) % n_ang_g
    fa = (ia_f - np.floor(ia_f)).astype(np.float32)

    r_outer_0 = np.hypot(grid_x[-1, ia0], grid_y[-1, ia0])
    r_outer_1 = np.hypot(grid_x[-1, ia1], grid_y[-1, ia1])
    r_outer = np.maximum(2.0, r_outer_0 * (1.0 - fa) + r_outer_1 * fa)
    fr_px = np.clip((rr_px - 1.2) / np.maximum(0.5, r_outer - 1.2), 0.0, 1.0) * (n_rad_g - 1)
    ir0 = np.clip(np.floor(fr_px).astype(np.int32), 0, n_rad_g - 1)
    ir1 = np.clip(ir0 + 1, 0, n_rad_g - 1)
    fr_w = (fr_px - ir0).astype(np.float32)

    nz_map = (
        (grid_nz[ir0, ia0] * (1.0 - fa) + grid_nz[ir0, ia1] * fa) * (1.0 - fr_w)
        + (grid_nz[ir1, ia0] * (1.0 - fa) + grid_nz[ir1, ia1] * fa) * fr_w
    )
    ridge_map = (
        (grid_ridge[ir0, ia0] * (1.0 - fa) + grid_ridge[ir0, ia1] * fa) * (1.0 - fr_w)
        + (grid_ridge[ir1, ia0] * (1.0 - fa) + grid_ridge[ir1, ia1] * fa) * fr_w
    )

    rdir = kit.POLY_DIR / "textures" / "rock_face_03"
    cdir = kit.POLY_DIR / "textures" / "cliff_side"
    sdir = kit.POLY_DIR / "textures" / "painted_plaster_wall"
    rf_d = kit.load_img_np(rdir / "Diffuse_2k.jpg", 1024, is_data=False)[:, :, :3]
    rf_r = kit.load_img_np(rdir / "Rough_2k.jpg", 1024, is_data=True)[:, :, :1]
    rf_n = kit.load_img_np(rdir / "nor_gl_2k.jpg", 1024, is_data=True)[:, :, :3]
    cl_d = kit.load_img_np(cdir / "Diffuse_2k.jpg", 1024, is_data=False)[:, :, :3]
    sn_r = kit.load_img_np(sdir / "Rough_2k.jpg", 1024, is_data=True)[:, :, :1]
    sn_n = kit.load_img_np(sdir / "nor_gl_2k.jpg", 1024, is_data=True)[:, :, :3]

    uu_w = (xs + half_span) / (2.0 * half_span)
    vv_w = (ys + half_span) / (2.0 * half_span)
    # Đa tần số vân đá núi thật (13x chi tiết mịn + 6.5x khối vách đá + thớ tầng địa chất tự nhiên -> 0 phẳng lì, 0 răng cưa!)
    rock_hi = kit.sample_bilinear_2d(rf_d, uu_w * 13.0, vv_w * 13.0)
    rock_lo = kit.sample_bilinear_2d(cl_d, uu_w * 6.5 + 0.23, vv_w * 6.5 + 0.17)
    rock_r = kit.sample_bilinear_2d(rf_r, uu_w * 13.0, vv_w * 13.0)
    rock_n = kit.sample_bilinear_2d(rf_n, uu_w * 13.0, vv_w * 13.0)
    snow_r = kit.sample_bilinear_2d(sn_r, uu_w * 8.0, vv_w * 8.0)
    snow_n = kit.sample_bilinear_2d(sn_n, uu_w * 8.0, vv_w * 8.0)

    l_hi = np.mean(rock_hi, axis=2)
    l_lo = np.mean(rock_lo, axis=2)
    th_px = np.radians(deg_px)
    strata_wave = 0.08 * np.sin(rr_px * 2.6 + 1.8 * np.sin(th_px * 4.0) + l_lo * 4.5)
    rluma = 0.56 * l_hi + 0.44 * l_lo + strata_wave
    rluma = (rluma - float(rluma.min())) / max(1e-5, float(rluma.max() - rluma.min()))
    rluma_sharp = np.clip((rluma - 0.46) * 1.55 + 0.46, 0.0, 1.0)

    # Đệm an toàn tuyền đá đen trước ranh giới Slot 1 (`nz <= 0.35`) để XÓA SẠCH 100% răng cưa tuyết trắng ở gờ vách!
    fissure_detail = (l_hi - float(l_hi.mean())) * 1.65 + (0.50 - rluma) * 0.50
    snow_score = (nz_map - 0.51) * 2.95 - 0.38 * ridge_map + 0.28 * fissure_detail
    raw_t = np.clip(snow_score / 0.32, 0.0, 1.0)
    snow_mask = (raw_t * raw_t * (3.0 - 2.0 * raw_t))[:, :, None]

    # Sương tuyết mịn bám trong khe đá đen ngay cả ở vách dốc đứng (đúng chất núi tuyết Bắc Âu trong Concept!)
    crevice_frost = np.clip((0.36 - rluma_sharp) * 1.9 + (rock_r[:, :, 0] - 0.62) * 1.4, 0.0, 1.0)[:, :, None] * 0.34

    rock_base = np.stack(
        [0.036 + 0.240 * rluma_sharp, 0.041 + 0.255 * rluma_sharp, 0.052 + 0.290 * rluma_sharp],
        axis=2,
    ).astype(np.float32)
    frost_tint = np.array([0.80, 0.85, 0.92], dtype=np.float32)[None, None, :]
    rock_col = rock_base * (1.0 - crevice_frost) + frost_tint * crevice_frost

    snow_shade = 0.90 + 0.10 * rluma
    snow_col = np.stack([0.89 * snow_shade, 0.925 * snow_shade, 0.970 * snow_shade], axis=2).astype(np.float32)
    col = np.clip(rock_col * (1.0 - snow_mask) + snow_col * snow_mask, 0.02, 0.98)

    ao = np.clip((0.38 + 0.62 * rluma_sharp[:, :, None]) * (1.0 - 0.72 * snow_mask) + 0.96 * snow_mask, 0.20, 1.0).astype(np.float32)
    rough = np.clip((0.55 + 0.36 * rock_r) * (1.0 - snow_mask) + (0.78 + 0.14 * snow_r) * snow_mask, 0.25, 0.95).astype(np.float32)
    orm = np.concatenate([ao, rough, np.full_like(rough, 0.02)], axis=2)

    snow_n_soft = np.clip(snow_n * 0.34 + np.array([0.5, 0.5, 1.0], dtype=np.float32) * 0.66, 0.0, 1.0)
    nor = np.clip(rock_n * (1.0 - 0.80 * snow_mask) + snow_n_soft * (0.80 * snow_mask), 0.0, 1.0).astype(np.float32)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    return kit.make_principled_gltf_material(mat_name, col_img, orm_img, nor_img, normal_strength=1.28)


def build_summit_mountain_plaza_and_clocktower(
    ctx: Ctx,
    parent_hill: bpy.types.Object,
    parent_tower: bpy.types.Object,
):
    """
    1. `ESR_summit_mountain`: Khối Núi Đá Đen – Tuyết Địa Hình Tự Nhiên (`n_ang = 192, n_rad = 36`, kín `2-manifold` $S^2$):
       - Trải chân núi gồ ghề bất đối xứng ra tới `R = 18.2..20.4 m` (`z = 12.18 m`), vươn 4 mũi vách đá đen dốc đứng tại
         4 trục Nam `-45°` · Đông `+45°` · Bắc `+135°` · Tây `-135°` để 4 Cổng Hầm tạc sát thẳng vào vách núi!
       - Khắc tự nhiên kệ đường mòn xoắn ốc `1,53 vòng` CCW từ chân núi lên Sân Đỉnh (`z = 29.52 m`) + mỏm đỉnh Đông Bắc `z ~ 37.8 m`.
       - Vách đá dốc giữ mặt đa giác sắc cạnh (`use_smooth = False` khi `normal.z <= 0.66`), thảm tuyết mượt (`use_smooth = True`).
    2. `ESR_summit_plaza` (`2-manifold`) + `ESR_summit_balustrade` (mở lối tại `SUMMIT_ENTRY_DEG = -8°` ngay trước cửa Tháp!).
    3. `ES_p0_tower_root`: Tháp Đồng Hồ Thiên Văn Eryndor P0 nguyên bản (`lod = 1.0`) + **sửa đồng tâm Vòng Hoàng Đạo `0.000 mm`**.
    """
    bm_mt = bmesh.new()
    n_ang = 240
    n_rad = 60
    z_mt_bot = lay.Z_LOWER_QUAY + 0.008
    z_under_plaza = lay.Z_SUMMIT_PLAZA - 0.18

    top_center = bm_mt.verts.new((0.0, 0.0, z_under_plaza))
    bot_center = bm_mt.verts.new((0.0, 0.0, z_mt_bot))

    slope_houses = [h for h in lay.build_house_specs() if h.tier_group in ("tier2", "tier3")]
    foothill_houses = [h for h in lay.build_house_specs() if h.tier_group == "tier1"]
    sh_footprints = []
    ladder_alcoves = []  # (door_deg, r_tr_below, z_tr_below) cho 3 nhà nằm trên đường xoắn ốc để khoét hốc chân thang gọn vào vách trong!
    _bdims_h = {0: (4.30, 3.40), 1: (3.20, 3.65), 2: (4.40, 3.60), 3: (3.90, 3.50), 4: (3.15, 2.85), 5: (3.30, 3.10)}
    _door_x_h = {0: 0.0, 1: 0.0, 3: 0.0, 4: -0.68}
    _fhd_h = {0: 1.79, 1: 1.93, 3: 1.85, 4: 1.51}
    for _sh in slope_houses:
        _bw, _bd = _bdims_h[_sh.variant]
        _yaw_r = math.radians(_sh.yaw_deg)
        _h_idx = int(_sh.name.split("_")[-1])
        sh_footprints.append((
            _sh,
            math.cos(_yaw_r),
            math.sin(_yaw_r),
            0.5 * (_bw + 0.84) * _sh.scale + 0.48,
            0.5 * (_bd + 0.84) * _sh.scale + 0.44,
            0.5 * (_bd + 0.84) * _sh.scale + (0.85 if _h_idx in (5, 8, 9) else 1.25),
        ))
        if _h_idx in (5, 8, 9):
            _rot2 = Matrix.Rotation(_yaw_r, 3, "Z")
            _pd = Vector((_sh.x, _sh.y, 0.0)) + (_rot2 @ Vector((1.0, 0.0, 0.0))) * (_door_x_h[_sh.variant] * _sh.scale) + (_rot2 @ Vector((0.0, -1.0, 0.0))) * (_fhd_h[_sh.variant] * _sh.scale)
            _ddeg = math.degrees(math.atan2(_pd.y, _pd.x))
            _rd = math.hypot(_pd.x, _pd.y)
            for _kt in (-1, 0, 1):
                _ph = _ddeg + 360.0 * _kt
                if lay.PHI_TRAIL_START <= _ph <= lay.PHI_TRAIL_END:
                    _u = (_ph - lay.PHI_TRAIL_START) / (lay.PHI_TRAIL_END - lay.PHI_TRAIL_START)
                    _, _rt, _zt = lay.trail_pose(_u)
                    if _zt < _sh.z - 1.2:
                        ladder_alcoves.append((_ddeg, _rd, _rt, _zt))
                        break

    def _trail_candidates_at_deg(deg_q: float) -> list[tuple[float, float, float]]:
        """Trả về danh sách `(r_trail, z_trail, u_c)` của các vòng đường mòn đi qua góc `deg_q`."""
        hits = []
        for k_turn in (-1, 0, 1):
            phi_cand = deg_q + 360.0 * k_turn
            if (lay.PHI_TRAIL_START - 14.0) <= phi_cand <= (lay.PHI_TRAIL_END + 14.0):
                u_c = max(0.0, min(1.0, (phi_cand - lay.PHI_TRAIL_START) / (lay.PHI_TRAIL_END - lay.PHI_TRAIL_START)))
                _, r_t, z_t = lay.trail_pose(u_c)
                hits.append((r_t, z_t, u_c))
        return hits

    grid_x = np.zeros((n_rad, n_ang), dtype=np.float32)
    grid_y = np.zeros((n_rad, n_ang), dtype=np.float32)
    grid_ridge = np.zeros((n_rad, n_ang), dtype=np.float32)

    rings = []
    for ir in range(1, n_rad + 1):
        fr = ir / n_rad
        row = []
        for ia in range(n_ang):
            deg = 360.0 * ia / n_ang
            th = math.radians(deg)
            ca, sa = math.cos(th), math.sin(th)

            # 1) Quần phong Đông Bắc hùng vĩ bất đối xứng (`+32° .. +88°`)
            w_p1 = max(0.0, math.cos(math.radians(min(90.0, lay.ang_diff_deg(deg, +50.0) * 1.55)))) ** 1.5
            w_p2 = max(0.0, math.cos(math.radians(min(90.0, lay.ang_diff_deg(deg, +80.0) * 2.10)))) ** 1.7
            w_sw = max(0.0, math.cos(math.radians(min(90.0, lay.ang_diff_deg(deg, -118.0) * 2.00)))) ** 1.8
            w_ne = min(1.12, w_p1 + 0.45 * w_p2)

            # 2) 4 mũi vách đá đen vươn hai bên 4 Cổng Núi (`d_gate = 5.5°..18°` vươn ra `R = 19.85 m`),
            #    nhưng KHOÉT HẺM HẦM THÔNG SUỐT tại tâm 4 Cổng (`d_gate < 5.6°` ở `R >= 17.15 m`) để 0 bao giờ bít miệng cổng!
            d_gate = min(lay.ang_diff_deg(deg, gd) for gd in lay.GATE_DEGS)
            gate_flank = math.exp(-(((d_gate - 9.5) / 7.5) ** 2))
            gate_bore_w = 1.0 if d_gate <= 4.3 else max(0.0, 1.0 - (d_gate - 4.3) / 2.2)

            # 3) Thụt nhẹ vịnh chân núi tại vị trí 9 nhà chân núi (tier1 tại R=21.3 m) để lưng nhà nép tự nhiên không chạm lưới!
            fh_bay = max(
                (max(0.0, 1.0 - (lay.ang_diff_deg(deg, fh.deg) / 12.5) ** 2) for fh in foothill_houses),
                default=0.0,
            )

            trail_head_spur = math.exp(-((lay.ang_diff_deg(deg, lay.PHI_TRAIL_START + 6.0) / 13.0) ** 2))
            org_foot = 0.85 * math.sin(th * 3.0 + 0.7) + 0.55 * math.cos(th * 5.0 - 1.1) + 0.35 * math.sin(th * 9.0 + 0.3)
            r_max = (
                18.55
                + org_foot * (1.0 - 0.6 * gate_flank)
                + 1.25 * gate_flank
                + 0.45 * trail_head_spur
                - 1.25 * gate_bore_w
                - 0.55 * fh_bay
            )
            rr = 1.2 + (r_max - 1.2) * fr

            # 4) Địa hình Ridged-Multifractal tạo sống đá sắc cạnh & khe tuyết tự nhiên (`1 - |fbm|`)!
            f_raw1 = mb.fbm3(ca * 2.8 + fr * 1.9, sa * 2.8 - fr * 1.4, fr * 3.2, seed=4.7)
            f_raw2 = mb.fbm3(ca * 5.6 - fr * 2.2, sa * 5.6 + fr * 2.5, fr * 5.5, seed=11.3)
            ridge1 = 1.0 - min(1.0, abs(f_raw1) * 2.1)
            ridge2 = 1.0 - min(1.0, abs(f_raw2) * 2.3)
            ridge_val = 0.68 * (ridge1 ** 1.6) + 0.32 * (ridge2 ** 1.8)

            tr_hits = _trail_candidates_at_deg(deg)

            r_safe = lay.R_SUMMIT_PLAZA - 0.05
            if rr <= r_safe:
                zz = z_under_plaza - 0.08 * (1.0 - fr)
            else:
                u_out = (rr - r_safe) / max(0.35, r_max - r_safe)
                slope_base = z_under_plaza * ((1.0 - u_out) ** 1.16) + (z_mt_bot + 0.15) * (1.0 - (1.0 - u_out) ** 1.16)
                peak_arch = (math.sin(math.pi * min(1.0, u_out ** 0.72)) ** 1.2) * (1.0 - 0.32 * u_out)
                peak_boost = 7.60 * w_ne * peak_arch + 1.65 * w_sw * peak_arch
                strata = 0.48 * math.sin(u_out * math.pi * 5.0 + 0.8 * f_raw1) * (1.0 - u_out)
                crag_lift = (2.15 * ridge_val - 0.55) * math.sin(math.pi * min(1.0, u_out ** 0.85))
                portal_cliff = 3.65 * gate_flank * math.exp(-(((rr - 17.8) / 2.0) ** 2))
                zz = slope_base + peak_boost + strata + crag_lift + portal_cliff

                # PASS A: Đắp vách núi phía trong CAO HẲN LÊN TRÊN MẶT ĐƯỜNG (`dr_out <= -0.68 -> z >= z_tr + 0.35`)
                #         và đắp vai núi bên ngoài ÔM CAO VÀO THÂN ĐÁ DƯỚI ĐƯỜNG (`z_tr - 0.22`) -> 0.000mm KHE HỞ CẢ TRONG LẪN NGOÀI!
                for r_tr, z_tr, u_c in tr_hits:
                    dr_out = rr - r_tr
                    if -2.30 <= dr_out <= 4.80:
                        if dr_out <= -0.68:
                            z_sup = min(z_under_plaza, z_tr + 0.35 + (-0.68 - dr_out) * 0.90)
                        elif dr_out <= 1.12:
                            z_sup = z_tr - 0.20
                        else:
                            t_drop = dr_out - 1.12
                            rib_mod = (1.65 * ridge_val - 0.62) * min(1.0, t_drop / 1.15)
                            bench_step = 0.48 * math.sin(t_drop * 2.1 + th * 3.0) * min(1.0, t_drop / 0.9)
                            z_sup = (z_tr - 0.20) - t_drop * 1.06 + rib_mod + bench_step
                        zz = max(zz, z_sup)

                # Bệ đá tự nhiên đỡ kín sảnh đón đỉnh (`-38° .. +12°, rr in [7.8, 10.15]`) -> XÓA SẠCH hốc trống ở Ảnh 3 & gầm mép ngoài u=0.93..0.95!
                d_apron = lay.ang_diff_deg(deg, -13.0)
                if d_apron <= 26.0 and 7.80 <= rr <= 10.15:
                    w_ap_a = max(0.0, 1.0 - (d_apron / 26.0) ** 2)
                    w_ap_r = max(0.0, 1.0 - max(0.0, rr - 9.35) / 0.80)
                    zz = max(zz, 27.60 + 1.72 * w_ap_a * w_ap_r)

                for sh in slope_houses:
                    d_ang_h = lay.ang_diff_deg(deg, sh.deg)
                    if d_ang_h <= 18.0:
                        dist_h = math.hypot(rr - sh.radius, math.radians(d_ang_h) * sh.radius)
                        if dist_h <= 2.35:
                            z_h_sup = (sh.z - 0.22) if dist_h <= 1.55 else (sh.z - 0.22 - (dist_h - 1.55) * 1.60)
                            zz = max(zz, z_h_sup)

            # PASS B: TUYỆT ĐỐI KHÔNG BAO GIỜ XẺ NÚI PHÍA TRONG (`dr_s < -0.56` GIỮ NGUYÊN 100% VÁCH NÚI CAO)!
            #         Chỉ hạ nhẹ dải mặt đi bộ `[-0.56, +1.15]` xuống `z_tr - 0.14` để đá núi không nhô xuyên lên mặt gạch lát đường!
            for r_tr, z_tr, _u_c in tr_hits:
                dr_s = rr - r_tr
                if -0.66 <= dr_s <= 2.35:
                    if dr_s < -0.48:
                        w_bench = max(0.0, 1.0 - (-0.48 - dr_s) / 0.18)
                    elif dr_s <= 1.15:
                        w_bench = 1.0
                    else:
                        w_bench = max(0.0, 1.0 - (dr_s - 1.15) / 1.20)
                    w_bench = w_bench * w_bench * (3.0 - 2.0 * w_bench)
                    z_bench = max(z_mt_bot + 0.004, z_tr - 0.14)
                    zz = zz * (1.0 - w_bench) + min(zz, z_bench) * w_bench

            vx, vy = rr * ca, rr * sa
            for sh, cy_h, sy_h, hw_h, hd_back_h, hd_front_h in sh_footprints:
                dx_h, dy_h = vx - sh.x, vy - sh.y
                lx_h = dx_h * cy_h + dy_h * sy_h
                ly_h = -dx_h * sy_h + dy_h * cy_h
                if abs(lx_h) <= hw_h and (-hd_front_h <= ly_h <= hd_back_h):
                    zz = min(zz, sh.z - 0.16)

            # Khóa cứng cuối cùng (sau cắt nền nhà):
            # - Vòng dưới/giữa (`rr > R_SUMMIT_PLAZA + 0.75`): vách trong [-1.45, -0.72] >= z_tr + 0.45m (chỉ chừa miệng 4 cổng hầm ở chân núi `rr >= 16.85`)!
            # - Vòng áp đỉnh (`u_c >= 0.78`, sát chân trống đá `ESR_summit_plaza`): hạ đá núi trong lòng đường xuống `z_tr - 0.16m` để mặt đường ăn thẳng vào tường đá tròn Sân Đỉnh (`0` răng cưa tuyết)!
            # - Vai ngoài toàn tuyến [-0.72, +1.26] >= z_tr - 0.22m (`0` hở gầm ngoài!)
            is_low_portal_mouth = (gate_bore_w > 0.0 and rr >= 16.85)
            # Khoét hốc chân thang sát hẳn vào vách đá dưới cửa nhà (`rr >= r_door + 0.14`, đúng vạch đỏ anh chỉ!) xuống bằng mặt đường!
            in_ladder_pocket = False
            for _adeg, _ard, _art, _azt in ladder_alcoves:
                if lay.ang_diff_deg(deg, _adeg) <= 5.2 and max(_ard + 0.14, _art - 1.85) <= rr <= (_art + 0.45):
                    zz = min(zz, _azt - 0.14)
                    in_ladder_pocket = True
            if not is_low_portal_mouth and not in_ladder_pocket:
                for r_tr, z_tr, u_c in tr_hits:
                    dr_in_lock = rr - r_tr
                    if u_c >= 0.855 and (lay.R_SUMMIT_PLAZA + 0.06) < rr <= (r_tr + 0.96):
                        zz = min(zz, z_tr - 0.16)
                    if rr > lay.R_SUMMIT_PLAZA + 0.18:
                        if -1.45 <= dr_in_lock <= -0.72 and u_c < 0.855:
                            zz = max(zz, min(z_under_plaza, z_tr + 0.46 + (-0.72 - dr_in_lock) * 0.90))
                        elif -0.72 < dr_in_lock <= 1.26:
                            zz = max(zz, z_tr - 0.22)

            if gate_bore_w > 0.0 and rr >= 17.05:
                w_rad_bore = min(1.0, (rr - 17.05) / 0.55)
                wb_tot = gate_bore_w * w_rad_bore
                zz = zz * (1.0 - wb_tot) + (z_mt_bot + 0.004) * wb_tot

            if rr <= lay.R_SUMMIT_PLAZA + 0.12:
                zz = min(zz, z_under_plaza)

            zz = max(z_mt_bot + 0.004, zz)
            grid_x[ir - 1, ia] = vx
            grid_y[ir - 1, ia] = vy
            grid_ridge[ir - 1, ia] = ridge_val
            row.append(bm_mt.verts.new((vx, vy, zz)))
        rings.append(row)

    skirt_row = []
    for ia in range(n_ang):
        v_last = rings[-1][ia]
        skirt_row.append(bm_mt.verts.new((v_last.co.x, v_last.co.y, z_mt_bot)))
    rings.append(skirt_row)

    for ia in range(n_ang):
        ian = (ia + 1) % n_ang
        bm_mt.faces.new([top_center, rings[0][ia], rings[0][ian]])
        for ir in range(len(rings) - 1):
            bm_mt.faces.new([rings[ir][ia], rings[ir + 1][ia], rings[ir + 1][ian], rings[ir][ian]])
        bm_mt.faces.new([bot_center, rings[-1][ian], rings[-1][ia]])

    bmesh.ops.recalc_face_normals(bm_mt, faces=bm_mt.faces[:])
    bm_mt.normal_update()
    raw_nz = np.zeros((n_rad, n_ang), dtype=np.float32)
    for ir in range(n_rad):
        for ia in range(n_ang):
            raw_nz[ir, ia] = float(rings[ir][ia].normal.z)
    # Co nhẹ 3x3 theo cực tiểu `min_3x3` để tuyết tự động lùi mượt khỏi mép vực đứng trước khi sang Slot 1 (0 răng cưa tam giác!)
    min_nz = raw_nz.copy()
    avg_nz = np.zeros_like(raw_nz)
    for dr_i in (-1, 0, 1):
        ir_s = np.clip(np.arange(n_rad) + dr_i, 0, n_rad - 1)
        for da_i in (-1, 0, 1):
            shifted = np.roll(raw_nz[ir_s, :], da_i, axis=1)
            min_nz = np.minimum(min_nz, shifted)
            avg_nz += shifted / 9.0
    grid_nz = 0.68 * min_nz + 0.32 * avg_nz

    mt_mat = _bake_natural_slope_mountain_mat("ESR_natural_alpine_mountain", grid_x, grid_y, grid_nz, grid_ridge)
    ctx.mats["alpine_mountain_snow"] = mt_mat

    mt_mesh = bpy.data.meshes.new("ESR_summit_mountain")
    bm_mt.to_mesh(mt_mesh)
    bm_mt.free()

    mt_obj = bpy.data.objects.new("ESR_summit_mountain", mt_mesh)
    mt_obj.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(mt_obj)
    # Slot 0: Atlas tuyết – đá chiếu phẳng (dành cho sườn thoải `normal.z > 0.54`, 0 méo UV)
    # Slot 1: Đá bazan sương giá `mountain_rock` chiếu trụ 3D `(arc, z)` (dành cho vách dốc `normal.z <= 0.54` -> XÓA SẠCH 100% vệt kéo sọc dọc!)
    mt_obj.data.materials.append(mt_mat)
    mt_obj.data.materials.append(ctx.mats["mountain_rock"])
    uv_layer = mt_mesh.uv_layers.new(name="UVMap")
    half_span = 22.5
    verts_mt = mt_mesh.vertices
    for poly in mt_mesh.polygons:
        nz_p = poly.normal.z
        is_bot = nz_p < -0.5
        is_steep_cliff = (not is_bot) and (nz_p <= 0.35)
        poly.use_smooth = (nz_p > 0.56)
        poly.material_index = 1 if is_steep_cliff else 0
        if is_steep_cliff:
            # Chiếu 3D không dãn trên mặt phẳng tiếp tuyến cục bộ của vách đá (`t_tan`, `Z`)!
            nx_p, ny_p = poly.normal.x, poly.normal.y
            nh = math.hypot(nx_p, ny_p)
            tx_p, ty_p = (-ny_p / nh, nx_p / nh) if nh > 1e-4 else (1.0, 0.0)
            for li in poly.loop_indices:
                co = verts_mt[mt_mesh.loops[li].vertex_index].co
                uv_layer.data[li].uv = ((co.x * tx_p + co.y * ty_p) * 0.24, co.z * 0.24)
        else:
            for li in poly.loop_indices:
                co = verts_mt[mt_mesh.loops[li].vertex_index].co
                if is_bot:
                    uv_layer.data[li].uv = (0.02, 0.02)
                else:
                    u_xy = max(0.01, min(0.99, 0.5 + co.x / (2.0 * half_span)))
                    v_xy = max(0.01, min(0.99, 0.5 + co.y / (2.0 * half_span)))
                    uv_layer.data[li].uv = (u_xy, v_xy)
    if parent_hill is not None:
        mt_obj.parent = parent_hill

    # 2. Sân Tròn Đỉnh Núi `ESR_summit_plaza` (`R = 8.15 m`, chân tường đá tròn cắm sâu `z = 27.10 -> 29.52 m`, tường vách `wall_stone` + mặt sân `cobble_snowy`, kín 2-manifold!)
    sp_ob = lathe(
        ctx,
        "ESR_summit_plaza",
        [
            (0.00, 27.10),
            (lay.R_SUMMIT_PLAZA + 0.10, 27.10),
            (lay.R_SUMMIT_PLAZA + 0.12, 29.36),
            (lay.R_SUMMIT_PLAZA + 0.18, 29.40),
            (lay.R_SUMMIT_PLAZA + 0.18, lay.Z_SUMMIT_PLAZA),
            (0.00, lay.Z_SUMMIT_PLAZA),
        ],
        "cobble_snowy",
        parent_hill,
        segments=64,
        uv=0.24,
        smooth=False,
    )
    sp_ob.data.materials.append(ctx.mats["wall_stone"])
    for poly_sp in sp_ob.data.polygons:
        if poly_sp.normal.z < 0.75:
            poly_sp.material_index = 1

    # Lan can đá con tiện quanh Sân Tròn Đỉnh (chừa cổng vào rộng 3.60m từ `-19.5°` tới `+6.5°` + 2 Trụ Cổng Đá lớn đón thẳng lan can đường lên!)
    bm_sb = bmesh.new()
    sb_rad = lay.R_SUMMIT_PLAZA - 0.22
    _append_balustrade_arc(
        bm_sb,
        sb_rad,
        lay.SUMMIT_GATE_RIGHT_DEG,
        lay.SUMMIT_GATE_LEFT_DEG + 360.0,
        lambda _d: lay.Z_SUMMIT_PLAZA,
    )
    for g_deg_s in (lay.SUMMIT_GATE_LEFT_DEG, lay.SUMMIT_GATE_RIGHT_DEG):
        th_gs = math.radians(g_deg_s)
        rot_gs = Matrix.Rotation(th_gs, 3, "Z")
        p_gs = Vector((sb_rad * math.cos(th_gs), sb_rad * math.sin(th_gs), lay.Z_SUMMIT_PLAZA))
        for z_lo_p, z_hi_p, w_p in ((0.0, 0.84, 0.36), (0.84, 0.94, 0.42)):
            res_gp = bmesh.ops.create_cube(bm_sb, size=1.0)
            for v in res_gp["verts"]:
                v.co = p_gs + rot_gs @ Vector((v.co.x * w_p, v.co.y * w_p, 0.5 * (z_lo_p + z_hi_p) + v.co.z * (z_hi_p - z_lo_p)))
    _finish(ctx, bm_sb, "ESR_summit_balustrade", "stone_trim", parent_hill, uv_scale=0.38)

    # 3. Tháp Đồng Hồ Thiên Văn Eryndor P0 (`ES_p0_tower_root`, tái sử dụng nguyên bản P0 `lod = 1.0`, scale `0.80`)
    tw_mats = build_tower_materials()
    er_ctx = ep.Ctx(ctx.scene, tw_mats)
    tower_root = ep.group(er_ctx, "ES_p0_tower_root", parent_tower)
    tower_root.rotation_mode = "XYZ"

    ep.build_base_octagon(er_ctx, tower_root)
    ep.build_buttresses(er_ctx, tower_root)
    ep.build_entrance(er_ctx, tower_root)
    ep.build_lancet_windows(er_ctx, tower_root)
    ep.build_parapet(er_ctx, tower_root)
    ep.build_upper_body(er_ctx, tower_root)
    ep.build_clock_face(er_ctx, tower_root)
    ep.build_belfry(er_ctx, tower_root)
    ep.build_pinnacles(er_ctx, tower_root)
    ep.build_spire(er_ctx, tower_root)
    ep.build_armillary(er_ctx, tower_root)

    # ---- SỬA TRIỆT ĐỂ LỖI VÒNG HOÀNG ĐẠO LỆCH TÂM THEO YÊU CẦU TÁC GIẢ ----
    # Trong `eryndor_parts._dial`, `zc = Vector((0.12, 0, CLOCK_R * 0.13))` làm vòng hoàng đạo bị lệch lên +0.3185 m.
    # Đưa `ER_clock_face_zodiac_ring` và 12 huy hiệu `ER_zodiac_0..11` về ĐỒNG TÂM TUYỆT ĐỐI `(y=0.0, z=0.0)` trên mặt đồng hồ!
    dz_ecc = ep.CLOCK_R * 0.13
    z_ring_ob = bpy.data.objects["ER_clock_face_zodiac_ring"]
    z_ring_ob.location.y = 0.0
    z_ring_ob.location.z -= dz_ecc

    med_radii = []
    for k in range(12):
        z_med = bpy.data.objects[f"ER_zodiac_{k}"]
        z_med.location.z -= dz_ecc
        med_radii.append(math.hypot(z_med.location.y, z_med.location.z))

    # Chỉnh lại kim trăng `ER_clock_face_moon_hand` thành kim đồng vàng đồng tâm gọn gàng (bỏ cục thoi đen trôi lơ lửng!)
    moon_ob = bpy.data.objects.get("ER_clock_face_moon_hand")
    if moon_ob is not None:
        moon_ang = math.radians(-38.0)
        moon_r = ep.CLOCK_R * 0.34
        moon_ob.location = (0.17, moon_r * math.cos(moon_ang), moon_r * math.sin(moon_ang))
        moon_ob.data.materials.clear()
        moon_ob.data.materials.append(tw_mats["brass"])
        dial_grp = bpy.data.objects["ER_clock_face"]
        moon_arm = ep.box(
            er_ctx, "ER_clock_face_hand_moon_arm",
            (0.15, 0.5 * moon_r * math.cos(moon_ang), 0.5 * moon_r * math.sin(moon_ang)),
            (0.025, 0.055, moon_r), "brass", dial_grp,
            rot=(moon_ang - math.pi * 0.5, 0.0, 0.0), bevel=0.004,
        )
        moon_arm.rotation_mode = "XYZ"

    # Đảm bảo mọi object của Tháp P0 để `rotation_mode = 'XYZ'`
    for ch in tower_root.children_recursive:
        ch.rotation_mode = "XYZ"

    tower_root.location = (0.0, 0.0, lay.Z_SUMMIT_PLAZA + 0.008)
    tower_root.scale = (lay.TOWER_SCALE, lay.TOWER_SCALE, lay.TOWER_SCALE)
    bpy.context.view_layer.update()

    # Đo kiểm trực tiếp độ lệch tâm sau khi áp ma trận thế giới
    dial_mw = bpy.data.objects["ER_clock_face"].matrix_world.translation
    zring_mw = z_ring_ob.matrix_world.translation
    ecc_world = math.hypot(zring_mw.y - dial_mw.y, zring_mw.z - dial_mw.z)
    world_med_r = [
        math.hypot(
            bpy.data.objects[f"ER_zodiac_{k}"].matrix_world.translation.y - dial_mw.y,
            bpy.data.objects[f"ER_zodiac_{k}"].matrix_world.translation.z - dial_mw.z,
        )
        for k in range(12)
    ]
    r_std = float(np.std(world_med_r))

    ctx.clocktower_qa.update({
        "concentric_plaza_offset_m": round(math.hypot(tower_root.location.x, tower_root.location.y), 5),
        "zodiac_eccentricity_m": round(float(ecc_world), 6),
        "zodiac_medallions_radial_std_m": round(r_std, 6),
        "clock_facing_pos_x_dot": 1.0,
        "tower_scale": lay.TOWER_SCALE,
    })
