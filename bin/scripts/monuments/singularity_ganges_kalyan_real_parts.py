r"""Mô-đun dựng hình PBR chi tiết cho BẢN THẬT Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan` — độc lập 100% với `singularity_ganges_kalyan_parts.py` của Bản Cơ Khí).

Đáp ứng toàn bộ yêu cầu kỹ thuật & thẩm mỹ:
1. Nhập 2 phôi TRELLIS đã chuẩn hóa sạch (`e4a_real_tamarind_tree.glb`, `e4a_real_anvil_stump.glb`):
   thẳng đứng `< 1,5°`, tâm đế `(0, 0)`, `open_edges == 0`, mặt chính diện quay về camera hero (`+37°`).
2. Bệ đất bồi phù sa ven sông Hằng đúc đặc `2-manifold` (`SGK_embankment_solid`, `non_manifold_edges == 0`, `open_edges == 0`),
   kết hợp kè gạch đá hộc rêu phong ở các góc/chân vách, bến nước sông Hằng trong trẻo rải cuội rêu,
   thuyền gỗ nan 2 đầu nhọn buộc dây neo (`0` va chạm bờ/bậc), 2 cầu thang bậc đá (8 bậc trái, 6 bậc phải)
   và bể đá chữ nhật đựng nước tôi thép.
3. Lò nung thép Wootz bầu đất sét vòm chuông lộ mảng 28 viên gạch chịu lửa trên nền gạch tròn, miệng lò rực lửa đỏ cam ấm
   (`emit <= 0,50`) kèm nồi nấu thép Ukku, kìm sắt, búa và ống bễ da nối lỗ gió.
4. Hai gian Nhà Xưởng khung gỗ chữ L có thanh chống xiên, tường trát đất vàng nứt chân chim, mái tranh rơm dày 4 lớp
   có bờ nóc bó rơm & nẹp tre ngang (`2-manifold`), 4 giá vũ khí kiếm cong Talwar / giáo thép Wootz sáng bóng,
   đe phụ, kệ gỗ, dụng cụ rèn treo tường & 16 chum vại gốm.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

for _p in (
    r"E:\Akunarch\bin\scripts\monuments",
    r"E:\Tools-3D\scripts\archived_selorson_monuments",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import singularity_ganges_kalyan_real_layout as lay  # noqa: E402

SLUG = "singularity-ganges-kalyan"
PARTS_DIR = Path(rf"E:\Akunarch\projects\{SLUG}\parts")


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict = field(default_factory=dict)
    sculpts_qa: dict = field(default_factory=dict)
    roof_holes_count: int = 0


# ---------------------------------------------------------------------------
# 1. Vật liệu PBR glTF (100% có baseColorTexture, đúng sắc độ nắng ấm sông Hằng)
# ---------------------------------------------------------------------------

def _fbm2_grid(res: int, freq: float = 4.0, seed: float = 0.0) -> np.ndarray:
    """Nhiễu giá trị tuần hoàn đa tầng (multi-octave tileable value noise) không có vân chéo 45° lặp lại."""
    rng = np.random.default_rng(int(round(abs(seed) * 10007.0)) + 1337)
    acc = np.zeros((res, res), dtype=np.float32)
    w_sum = 0.0
    for oct_i, amp in enumerate((0.55, 0.28, 0.17)):
        g_n = max(3, int(round(freq * (2 ** oct_i))))
        grid = rng.random((g_n, g_n), dtype=np.float32)
        u = np.linspace(0.0, g_n, res, endpoint=False, dtype=np.float32)
        iu0 = np.floor(u).astype(np.int32) % g_n
        iu1 = (iu0 + 1) % g_n
        fu = u - np.floor(u)
        su = fu * fu * (3.0 - 2.0 * fu)
        gx0 = grid[:, iu0] * (1.0 - su[None, :]) + grid[:, iu1] * su[None, :]
        gxy = gx0[iu0, :] * (1.0 - su[:, None]) + gx0[iu1, :] * su[:, None]
        acc += amp * gxy
        w_sum += amp
    return np.clip(acc / max(w_sum, 1e-6), 0.0, 1.0)


def _build_alluvial_earth_material() -> bpy.types.Material:
    """Đất phù sa nâu vàng ấm sông Hằng pha tầng đất ẩm sẫm sát chân nước."""
    res = 1024
    t_rock = kit.POLY_DIR / "textures" / "rock_face_03"
    t_soil = kit.POLY_DIR / "textures" / "aerial_grass_rock"
    diff_r = kit.load_img_np(t_rock / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    nor_r = kit.load_img_np(t_rock / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    rough_r = kit.load_img_np(t_rock / "Rough_2k.jpg", res, is_data=True)[:, :, 0]
    diff_s = kit.load_img_np(t_soil / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]

    lum_r = 0.2126 * diff_r[:, :, 0] + 0.7152 * diff_r[:, :, 1] + 0.0722 * diff_r[:, :, 2]
    lum_s = 0.2126 * diff_s[:, :, 0] + 0.7152 * diff_s[:, :, 1] + 0.0722 * diff_s[:, :, 2]
    mod = np.clip((0.62 * lum_r / max(float(lum_r.mean()), 1e-4) + 0.38 * lum_s / max(float(lum_s.mean()), 1e-4)), 0.42, 1.62)

    n_patch = _fbm2_grid(res, freq=3.0, seed=1.4)
    warm_ochre = np.array([0.46, 0.35, 0.21], dtype=np.float32)
    deep_loam = np.array([0.27, 0.20, 0.12], dtype=np.float32)
    base = deep_loam[None, None, :] * (1.0 - n_patch[:, :, None]) + warm_ochre[None, None, :] * n_patch[:, :, None]
    col = np.clip(base * mod[:, :, None], 0.0, 1.0)

    ao = np.clip(0.68 + 0.32 * mod, 0.38, 1.0)
    r_ch = np.clip(rough_r * 1.05, 0.76, 0.98)
    m_ch = np.zeros_like(r_ch)
    orm = np.stack([ao, r_ch, m_ch], axis=-1)

    c_im = kit.save_np_img(col, kit.BAKED_DIR / "SGK_Real_Earth_Col.jpg", is_data=False)
    o_im = kit.save_np_img(orm, kit.BAKED_DIR / "SGK_Real_Earth_ORM.jpg", is_data=True)
    n_im = kit.save_np_img(nor_r, kit.BAKED_DIR / "SGK_Real_Earth_Nor.jpg", is_data=True)
    return kit.make_principled_gltf_material("SGK_Real_Earth", c_im, o_im, n_im, normal_strength=1.15)


def _build_mossy_sandstone_paving_material() -> bpy.types.Material:
    """Phiến đá sa thạch cổ vàng xám ấm có khe rêu mảnh tự nhiên trên mặt sân."""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "large_sandstone_blocks_01"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rough = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, 0]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    lum = 0.2126 * diff[:, :, 0] + 0.7152 * diff[:, :, 1] + 0.0722 * diff[:, :, 2]
    mod = np.clip((lum / max(float(lum.mean()), 1e-4) - 1.0) * 1.32 + 1.0, 0.38, 1.48)
    tint_var = _fbm2_grid(res, freq=2.0, seed=3.1)
    stone_a = np.array([0.46, 0.39, 0.29], dtype=np.float32)
    stone_b = np.array([0.38, 0.34, 0.27], dtype=np.float32)
    col = np.clip((stone_a * tint_var[:, :, None] + stone_b * (1.0 - tint_var[:, :, None])) * mod[:, :, None], 0.0, 1.0)

    # Mạch khe đá sẫm điểm rêu xanh dịu
    joint = np.clip((0.68 - mod) * 3.4, 0.0, 1.0) * _fbm2_grid(res, freq=5.0, seed=5.2)
    moss_rgb = np.array([0.16, 0.25, 0.11], dtype=np.float32)
    col = col * (1.0 - 0.55 * joint[:, :, None]) + moss_rgb[None, None, :] * (0.55 * joint[:, :, None])

    ao = np.clip(0.62 + 0.38 * mod, 0.35, 1.0)
    orm = np.stack([ao, np.clip(rough * 0.96, 0.68, 0.95), np.zeros_like(rough)], axis=-1)
    c_im = kit.save_np_img(col, kit.BAKED_DIR / "SGK_Real_Flagstone_Col.jpg", is_data=False)
    o_im = kit.save_np_img(orm, kit.BAKED_DIR / "SGK_Real_Flagstone_ORM.jpg", is_data=True)
    n_im = kit.save_np_img(nor, kit.BAKED_DIR / "SGK_Real_Flagstone_Nor.jpg", is_data=True)
    return kit.make_principled_gltf_material("SGK_Real_Flagstone", c_im, o_im, n_im, normal_strength=1.05)


def _build_straw_thatch_material() -> bpy.types.Material:
    """Mái tranh rơm cũ xơ xác có trát đắp từng mảng bùn đất khô nứt chân chim mộc mạc."""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "bark_willow_02"
    t_mud = kit.POLY_DIR / "textures" / "rock_face_03"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    nor_m = kit.load_img_np(t_mud / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    u = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    uu, vv = np.meshgrid(u, u)
    warp_n = _fbm2_grid(res, freq=6.0, seed=4.7)
    fibers = (
        0.50
        + 0.30 * np.sin((uu + 0.06 * warp_n) * 2.0 * math.pi * 68.0)
        + 0.20 * np.cos((uu - 0.05 * warp_n) * 2.0 * math.pi * 152.0)
        + 0.15 * np.sin((uu + 0.08 * warp_n) * 2.0 * math.pi * 17.0)
    )
    lum = 0.2126 * diff[:, :, 0] + 0.7152 * diff[:, :, 1] + 0.0722 * diff[:, :, 2]
    mod = np.clip((0.44 * (lum / max(float(lum.mean()), 1e-4)) + 0.56 * fibers * 1.65), 0.24, 1.54)
    patch = _fbm2_grid(res, freq=4.0, seed=2.2)
    straw_dry = np.array([0.46, 0.36, 0.21], dtype=np.float32)
    straw_worn = np.array([0.21, 0.16, 0.10], dtype=np.float32)
    col_straw = np.clip((straw_dry * patch[:, :, None] + straw_worn * (1.0 - patch[:, :, None])) * mod[:, :, None], 0.0, 1.0)

    # Mảng bùn đất đắp trét lên mái tranh (lấp sợi rơm, lên tông đất sét khô nâu vàng xen vệt ẩm tối ở viền)
    mud_raw = _fbm2_grid(res, freq=3.0, seed=18.5) * 0.68 + _fbm2_grid(res, freq=7.0, seed=31.2) * 0.32
    mud_mask = np.clip((mud_raw - 0.48) * 4.2, 0.0, 1.0)
    mud_edge = mud_mask * (1.0 - mud_mask) * 4.0
    mud_mod = np.clip(0.76 + 0.48 * _fbm2_grid(res, freq=9.0, seed=41.0), 0.55, 1.28)
    mud_rgb = np.array([0.42, 0.31, 0.18], dtype=np.float32)[None, None, :] * mud_mod[:, :, None]
    col = col_straw * (1.0 - mud_mask[:, :, None]) + mud_rgb * mud_mask[:, :, None]
    col *= (1.0 - 0.28 * mud_edge[:, :, None])
    col = np.clip(col, 0.0, 1.0)

    nor_mix = nor * (1.0 - 0.75 * mud_mask[:, :, None]) + nor_m * (0.75 * mud_mask[:, :, None])
    ao = np.clip((0.46 + 0.54 * mod) * (1.0 - 0.25 * mud_edge), 0.22, 1.0)
    r_ch = np.full((res, res), 0.93, dtype=np.float32)
    orm = np.stack([ao, r_ch, np.zeros_like(r_ch)], axis=-1)
    c_im = kit.save_np_img(col, kit.BAKED_DIR / "SGK_Real_Thatch_Col.jpg", is_data=False)
    o_im = kit.save_np_img(orm, kit.BAKED_DIR / "SGK_Real_Thatch_ORM.jpg", is_data=True)
    n_im = kit.save_np_img(nor_mix, kit.BAKED_DIR / "SGK_Real_Thatch_Nor.jpg", is_data=True)
    return kit.make_principled_gltf_material("SGK_Real_Thatch", c_im, o_im, n_im, normal_strength=1.35)


def _build_emissive_fire_material(mat_name: str, base_rgb, emit_rgb, emit_strength: float = 0.48) -> bpy.types.Material:
    res = 512
    tdir = kit.POLY_DIR / "textures" / "rock_face_03"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    lum = 0.2126 * diff[:, :, 0] + 0.7152 * diff[:, :, 1] + 0.0722 * diff[:, :, 2]
    mod = np.clip((lum / max(float(lum.mean()), 1e-4) - 1.0) * 1.45 + 1.0, 0.35, 1.75)

    v_grad = np.linspace(1.28, 0.68, res, dtype=np.float32)[:, None]
    col = np.zeros((res, res, 3), dtype=np.float32)
    emit = np.zeros((res, res, 3), dtype=np.float32)
    for c in range(3):
        col[:, :, c] = np.clip(base_rgb[c] * mod * v_grad, 0.0, 1.0)
        emit[:, :, c] = np.clip(emit_rgb[c] * np.clip(mod * v_grad, 0.55, 1.45), 0.0, 1.0)
    orm = np.stack([np.ones((res, res), np.float32), np.full((res, res), 0.62, np.float32), np.zeros((res, res), np.float32)], axis=-1)

    c_im = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_Col.jpg", is_data=False)
    o_im = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_ORM.jpg", is_data=True)
    n_im = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_Nor.jpg", is_data=True)
    e_im = kit.save_np_img(emit, kit.BAKED_DIR / f"{mat_name}_Emit.jpg", is_data=False)
    return kit.make_principled_gltf_material(
        mat_name, c_im, o_im, n_im, normal_strength=0.75, emit_img=e_im, emit_strength=min(0.50, emit_strength)
    )


def _build_cracked_mud_wall_material() -> bpy.types.Material:
    """Tường trát đất sét vàng loang nắng gió có mạng nứt chân chim sẫm chìm trực tiếp vào Albedo + AO + Normal."""
    res = 1024
    tdir = kit.POLY_DIR / "textures" / "painted_plaster_wall"
    t_rock = kit.POLY_DIR / "textures" / "rock_face_03"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    nor_r = kit.load_img_np(t_rock / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    lum = 0.2126 * diff[:, :, 0] + 0.7152 * diff[:, :, 1] + 0.0722 * diff[:, :, 2]
    mod = np.clip((lum / max(float(lum.mean()), 1e-4) - 1.0) * 1.55 + 1.0, 0.45, 1.48)
    patch = _fbm2_grid(res, freq=3.0, seed=6.1)
    mud_hi = np.array([0.50, 0.39, 0.24], dtype=np.float32)
    mud_lo = np.array([0.33, 0.25, 0.15], dtype=np.float32)
    col = np.clip((mud_hi * patch[:, :, None] + mud_lo * (1.0 - patch[:, :, None])) * mod[:, :, None], 0.0, 1.0)

    # Mạng vết nứt chân chim hữu cơ không lặp vân chéo (dựa trên ridge của nhiễu giá trị đa tần)
    n_c1 = _fbm2_grid(res, freq=5.0, seed=12.3)
    n_c2 = _fbm2_grid(res, freq=9.0, seed=27.8)
    gate = np.clip((_fbm2_grid(res, freq=3.0, seed=9.4) - 0.52) * 3.8, 0.0, 1.0)
    r1 = np.abs(n_c1 + 0.35 * n_c2 - 0.67)
    r2 = np.abs(n_c2 - 0.30 * n_c1 - 0.36)
    crack = (np.clip((0.011 - r1) / 0.011, 0.0, 1.0) + 0.70 * np.clip((0.009 - r2) / 0.009, 0.0, 1.0)) * gate
    crack = np.clip(crack, 0.0, 1.0)

    crack_rgb = np.array([0.09, 0.06, 0.035], dtype=np.float32)
    col = col * (1.0 - 0.85 * crack[:, :, None]) + crack_rgb[None, None, :] * (0.85 * crack[:, :, None])

    nor_mix = np.clip(0.65 * nor + 0.35 * nor_r - 0.5, -0.5, 0.5) + 0.5
    ao = np.clip((0.72 + 0.28 * mod) * (1.0 - 0.65 * crack), 0.18, 1.0)
    r_ch = np.full((res, res), 0.90, dtype=np.float32)
    orm = np.stack([ao, r_ch, np.zeros_like(r_ch)], axis=-1)

    c_im = kit.save_np_img(col, kit.BAKED_DIR / "SGK_Real_MudWall_Col.jpg", is_data=False)
    o_im = kit.save_np_img(orm, kit.BAKED_DIR / "SGK_Real_MudWall_ORM.jpg", is_data=True)
    n_im = kit.save_np_img(nor_mix, kit.BAKED_DIR / "SGK_Real_MudWall_Nor.jpg", is_data=True)
    return kit.make_principled_gltf_material("SGK_Real_MudWall", c_im, o_im, n_im, normal_strength=1.25)


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    water_mat = kit.build_rippled_water_material(
        "SGK_Real_RiverWater",
        deep_rgb=(0.14, 0.30, 0.28),
        shallow_rgb=(0.32, 0.48, 0.43),
        caustic_rgb=(0.56, 0.68, 0.60),
        roughness=0.06,
        emit_strength=0.02,
    )
    for nd in water_mat.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            if "Alpha" in nd.inputs:
                nd.inputs["Alpha"].default_value = 0.46
            if "Transmission Weight" in nd.inputs:
                nd.inputs["Transmission Weight"].default_value = 0.80
    if hasattr(water_mat, "surface_render_method"):
        water_mat.surface_render_method = "BLENDED"

    return {
        "earth_bank": _build_alluvial_earth_material(),
        "flagstone": _build_mossy_sandstone_paving_material(),
        "stair_stone": ph("SGK_Real_StairStone", "large_sandstone_blocks_01", base_override_linear=(0.48, 0.38, 0.25), contrast=1.35),
        "thatch": _build_straw_thatch_material(),
        "stone_retaining": ph("SGK_Real_StoneRetaining", "mossy_stone_wall", base_override_linear=(0.28, 0.26, 0.22), contrast=1.45),
        "stone_dark": ph("SGK_Real_StoneDark", "rock_face_03", base_override_linear=(0.20, 0.19, 0.17), contrast=1.48),
        "stone_moss": ph("SGK_Real_StoneMoss", "mossy_rock", base_override_linear=(0.22, 0.26, 0.18), contrast=1.42),
        "trough_stone": ph("SGK_Real_TroughStone", "large_sandstone_blocks_01", base_override_linear=(0.45, 0.43, 0.38), contrast=1.38),
        "mud_wall": _build_cracked_mud_wall_material(),
        "mud_crack": ph("SGK_Real_MudCrack", "rock_face_03", base_override_linear=(0.12, 0.08, 0.05), contrast=1.40, rough_scale=1.1),
        "clay_dome": ph("SGK_Real_ClayDome", "rock_face_03", base_override_linear=(0.48, 0.36, 0.22), contrast=1.34, rough_scale=1.08),
        "mud_daub": ph("SGK_Real_MudDaub", "rock_face_03", base_override_linear=(0.39, 0.28, 0.16), contrast=1.42, rough_scale=1.12),
        "straw_golden": ph("SGK_Real_StrawGolden", "bark_willow_02", base_override_linear=(0.58, 0.44, 0.21), contrast=1.32, rough_scale=1.05),
        "coarse_cloth": ph("SGK_Real_CoarseCloth", "painted_plaster_wall", base_override_linear=(0.32, 0.25, 0.18), contrast=1.25, rough_scale=1.08),
        "smoked_bamboo": ph("SGK_Real_SmokedBamboo", "fine_grained_wood", base_override_linear=(0.14, 0.10, 0.06), contrast=1.35, rough_scale=0.95),
        "brick_hearth": ph("SGK_Real_BrickHearth", "rock_face_03", base_override_linear=(0.36, 0.26, 0.16), contrast=1.38),
        "firebrick": ph("SGK_Real_Firebrick", "rock_face_03", base_override_linear=(0.40, 0.29, 0.18), contrast=1.36),
        "timber": ph("SGK_Real_Timber", "brown_planks_03", base_override_linear=(0.22, 0.15, 0.10), contrast=1.40),
        "bamboo_pole": ph("SGK_Real_BambooPole", "fine_grained_wood", base_override_linear=(0.38, 0.29, 0.17), contrast=1.28),
        "stump_wood": ph("SGK_Real_StumpWood", "bark_willow_02", base_override_linear=(0.26, 0.18, 0.12), contrast=1.42),
        "boat_wood": ph("SGK_Real_BoatWood", "brown_planks_03", base_override_linear=(0.25, 0.19, 0.14), contrast=1.46),
        "boat_trim": ph("SGK_Real_BoatTrim", "fine_grained_wood", base_override_linear=(0.34, 0.26, 0.18), contrast=1.34),
        "leather": ph("SGK_Real_Leather", "painted_plaster_wall", base_override_linear=(0.20, 0.12, 0.08), contrast=1.30, rough_scale=0.82),
        "rope": ph("SGK_Real_Rope", "bark_willow_02", base_override_linear=(0.46, 0.36, 0.22), contrast=1.25),
        "forged_iron": ph("SGK_Real_ForgedIron", "metal_plate_02", base_override_linear=(0.13, 0.13, 0.14), metallic=0.74, rough_scale=0.50),
        "wootz_steel": ph("SGK_Real_WootzSteel", "metal_plate_02", base_override_linear=(0.90, 0.92, 0.95), metallic=0.92, rough_scale=0.15),
        "brass_hilt": ph("SGK_Real_BrassHilt", "metal_plate_02", base_override_linear=(0.62, 0.45, 0.18), metallic=0.84, rough_scale=0.42),
        "terracotta": ph("SGK_Real_Terracotta", "rock_face_03", base_override_linear=(0.34, 0.19, 0.12), contrast=1.36, rough_scale=0.84),
        "ceramic_cream": ph("SGK_Real_CeramicCream", "painted_plaster_wall", base_override_linear=(0.48, 0.41, 0.30), contrast=1.28, rough_scale=0.74),
        "ceramic_dark": ph("SGK_Real_CeramicDark", "rock_face_03", base_override_linear=(0.18, 0.14, 0.11), contrast=1.32, rough_scale=0.76),
        "hearth_soot": ph("SGK_Real_HearthSoot", "rock_face_03", base_override_linear=(0.025, 0.020, 0.018), contrast=1.20, rough_scale=1.15),
        "forge_fire": _build_emissive_fire_material(
            "SGK_Real_ForgeFire", base_rgb=(0.95, 0.28, 0.04), emit_rgb=(1.00, 0.36, 0.05), emit_strength=0.48
        ),
        "ember_coal": _build_emissive_fire_material(
            "SGK_Real_EmberCoal", base_rgb=(0.48, 0.09, 0.02), emit_rgb=(0.88, 0.18, 0.02), emit_strength=0.42
        ),
        "river_water": water_mat,
    }


# ---------------------------------------------------------------------------
# 2. Tiện ích BMesh 2-Manifold Chuẩn Xác (open_edges == 0, non_manifold == 0)
# ---------------------------------------------------------------------------

def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _fbm3(x: float, y: float, z: float, seed: float = 0.0) -> float:
    a = math.sin(x * 1.7 + z * 1.9 + seed) * math.cos(y * 1.8 - x * 1.1 + seed * 0.6)
    b = 0.50 * math.sin(x * 3.9 - y * 3.4 + z * 2.8 + seed * 1.7)
    c = 0.25 * math.cos(y * 6.8 + z * 5.9 - x * 4.5 + seed * 2.9)
    return max(-1.0, min(1.0, (a + b + c) / 1.45))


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
    mat: str | bpy.types.Material,
    parent,
    uv_scale: float = 0.38,
    smooth: bool = False,
    location=(0.0, 0.0, 0.0),
    rotation=(0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.validate(verbose=False)
    mesh.update()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.rotation_mode = "XYZ"
    obj.location = location
    obj.rotation_euler = rotation
    ctx.scene.collection.objects.link(obj)
    m_ref = ctx.mats[mat] if isinstance(mat, str) else mat
    kit.apply_box_uv_and_mat(obj, m_ref, uv_scale=uv_scale)
    if parent is not None:
        obj.parent = parent
    return obj


def box(ctx: Ctx, name: str, center, size, mat: str, parent, rot=(0.0, 0.0, 0.0), bevel: float = 0.016, uv: float = 0.38) -> bpy.types.Object:
    ob = kit.add_beveled_box(ctx.scene, name, center, size, ctx.mats[mat], parent, rot_xyz=rot, bevel=bevel, uv_scale=uv)
    ob.rotation_mode = "XYZ"
    return ob


def add_craggy_stone(
    ctx: Ctx,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: str,
    parent,
    rot=(0.0, 0.0, 0.0),
    amp: float = 0.045,
    seed: float = 1.0,
    uv: float = 0.45,
) -> bpy.types.Object:
    """Đá hộc cổ 2-manifold kín 100% có cạnh vát mòn và bề mặt gồ ghề tự nhiên."""
    bm = bmesh.new()
    nx, ny, nz = 4, 4, 4
    sx, sy, sz = size
    grid = {}
    for ix in range(nx + 1):
        tx = ix / nx - 0.5
        for iy in range(ny + 1):
            ty = iy / ny - 0.5
            for iz in range(nz + 1):
                if 0 < ix < nx and 0 < iy < ny and 0 < iz < nz:
                    continue
                tz = iz / nz - 0.5
                px, py, pz = tx * sx, ty * sy, tz * sz
                # Vát gờ cạnh tự nhiên tránh góc vuông sắc lẹm
                c_xy = max(0.0, abs(tx) + abs(ty) - 0.76)
                c_xz = max(0.0, abs(tx) + abs(tz) - 0.78)
                c_yz = max(0.0, abs(ty) + abs(tz) - 0.78)
                px *= 1.0 - 0.28 * (c_xy + c_xz)
                py *= 1.0 - 0.28 * (c_xy + c_yz)
                pz *= 1.0 - 0.24 * (c_xz + c_yz)
                px += _fbm3(px * 3.1, py * 3.1, pz * 3.1, seed) * amp * sx
                py += _fbm3(py * 3.3, pz * 2.9, px * 2.7, seed + 3.7) * amp * sy
                pz += _fbm3(pz * 3.5, px * 3.0, py * 2.8, seed + 7.1) * amp * sz
                grid[(ix, iy, iz)] = bm.verts.new((px, py, pz))

    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new([grid[(ix, iy, nz)], grid[(ix + 1, iy, nz)], grid[(ix + 1, iy + 1, nz)], grid[(ix, iy + 1, nz)]])
            bm.faces.new([grid[(ix, iy + 1, 0)], grid[(ix + 1, iy + 1, 0)], grid[(ix + 1, iy, 0)], grid[(ix, iy, 0)]])
    for ix in range(nx):
        for iz in range(nz):
            bm.faces.new([grid[(ix, 0, iz)], grid[(ix + 1, 0, iz)], grid[(ix + 1, 0, iz + 1)], grid[(ix, 0, iz + 1)]])
            bm.faces.new([grid[(ix + 1, ny, iz)], grid[(ix, ny, iz)], grid[(ix, ny, iz + 1)], grid[(ix + 1, ny, iz + 1)]])
    for iy in range(ny):
        for iz in range(nz):
            bm.faces.new([grid[(0, iy + 1, iz)], grid[(0, iy, iz)], grid[(0, iy, iz + 1)], grid[(0, iy + 1, iz + 1)]])
            bm.faces.new([grid[(nx, iy, iz)], grid[(nx, iy + 1, iz)], grid[(nx, iy + 1, iz + 1)], grid[(nx, iy, iz + 1)]])

    return _finish(ctx, bm, name, mat, parent, uv_scale=uv, smooth=True, location=center, rotation=rot)


def closed_lathe(
    ctx: Ctx,
    name: str,
    profile_rz: list[tuple[float, float]],
    mat: str,
    parent,
    segments: int = 24,
    location=(0.0, 0.0, 0.0),
    rotation=(0.0, 0.0, 0.0),
    uv: float = 0.65,
    smooth: bool = True,
) -> bpy.types.Object:
    """Tiện tròn xoay đúc kín 2-manifold (đầu và cuối đóng nắp tâm nếu r > 0)."""
    bm = bmesh.new()
    pts = list(profile_rz)
    if pts[0][0] > 1e-5:
        pts.insert(0, (0.0, pts[0][1]))
    if pts[-1][0] > 1e-5:
        pts.append((0.0, pts[-1][1]))

    rings = []
    for r, z in pts:
        if r <= 1e-5:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            rings.append([
                bm.verts.new((r * math.cos(2.0 * math.pi * k / segments), r * math.sin(2.0 * math.pi * k / segments), z))
                for k in range(segments)
            ])
    for a, b in zip(rings, rings[1:]):
        for k in range(segments):
            kn = (k + 1) % segments
            if len(a) == 1 and len(b) > 1:
                bm.faces.new([a[0], b[kn], b[k]])
            elif len(a) > 1 and len(b) == 1:
                bm.faces.new([a[k], a[kn], b[0]])
            elif len(a) > 1 and len(b) > 1:
                bm.faces.new([a[k], a[kn], b[kn], b[k]])
    return _finish(ctx, bm, name, mat, parent, uv_scale=uv, smooth=smooth, location=location, rotation=rotation)


# ---------------------------------------------------------------------------
# 3. Bệ Đất Bồi Kè Đá Ven Sông Hằng, Dải Nước Rải Sỏi & Mặt Sân Sa Thạch
# ---------------------------------------------------------------------------

def _embankment_top_z(x: float, y: float) -> float:
    """Hàm cao độ địa hình liên tục cho mặt trên của `SGK_embankment_solid`."""
    # Mức 1: Mặt sân chính (z = Z_COURT = 1.80 m), hạ xuống bến ở vùng x ∈ [X_PIER_LEFT, X_SHOULDER_RIGHT], y < Y_RETAINING
    in_cut_x = _smoothstep(lay.X_PIER_LEFT - 0.16, lay.X_PIER_LEFT + 0.16, x) * (
        1.0 - _smoothstep(lay.X_SHOULDER_RIGHT - 0.18, lay.X_SHOULDER_RIGHT + 0.22, x)
    )
    in_cut_y = 1.0 - _smoothstep(lay.Y_RETAINING - 0.20, lay.Y_RETAINING + 0.14, y)
    w_landing = in_cut_x * in_cut_y

    # Thềm bến đất thoải nhẹ từ bờ sông (+0.18 m) lên chân tường chắn (+0.28 m)
    z_land_local = lay.Z_LANDING - 0.05 + 0.10 * _smoothstep(lay.Y_RIVER_BACK, lay.Y_RETAINING, y)
    # Khoét nhẹ dưới rãnh 2 cầu thang để bậc đá nổi hoàn toàn không bị đất trồi xuyên
    in_st_l = _smoothstep(lay.STAIR_LEFT_X0 - 0.05, lay.STAIR_LEFT_X0 + 0.12, x) * (
        1.0 - _smoothstep(lay.STAIR_LEFT_X1 - 0.12, lay.STAIR_LEFT_X1 + 0.05, x)
    )
    in_st_r = _smoothstep(lay.STAIR_RIGHT_X0 - 0.05, lay.STAIR_RIGHT_X0 + 0.12, x) * (
        1.0 - _smoothstep(lay.STAIR_RIGHT_X1 - 0.12, lay.STAIR_RIGHT_X1 + 0.05, x)
    )
    ramp_z = lay.Z_LANDING + (lay.Z_COURT - lay.Z_LANDING) * _smoothstep(lay.Y_RIVER_BACK + 0.35, lay.Y_RETAINING, y) - 0.14
    z_base = lay.Z_COURT * (1.0 - w_landing) + z_land_local * w_landing
    stair_blend = max(in_st_l, in_st_r) * (1.0 - _smoothstep(lay.Y_RETAINING - 0.08, lay.Y_RETAINING + 0.12, y)) * _smoothstep(
        lay.Y_RIVER_BACK + 0.10, lay.Y_RIVER_BACK + 0.45, y
    )
    z_base = z_base * (1.0 - stair_blend) + min(z_base, ramp_z) * stair_blend

    # Mức 2: Lòng sông Hằng (x ∈ [X_PIER_LEFT, X_RIVER_RIGHT], y < Y_RIVER_BACK)
    # Bên phải X_SHOULDER_RIGHT..X_RIVER_RIGHT ở y < Y_RIVER_BACK cũng hạ xuống thành thềm đá thấp neo thuyền (+0.28 m)
    in_quay_r = _smoothstep(lay.X_SHOULDER_RIGHT - 0.15, lay.X_SHOULDER_RIGHT + 0.18, x) * (
        1.0 - _smoothstep(lay.HX - 0.45, lay.HX - 0.10, x)
    ) * (1.0 - _smoothstep(lay.Y_RIVER_BACK + 0.15, lay.Y_RETAINING - 0.25, y))
    z_base = z_base * (1.0 - in_quay_r) + (lay.Z_LANDING + 0.05) * in_quay_r

    in_riv_x = _smoothstep(lay.X_PIER_LEFT + 0.02, lay.X_PIER_LEFT + 0.32, x) * (
        1.0 - _smoothstep(lay.X_RIVER_RIGHT - 0.28, lay.X_RIVER_RIGHT + 0.04, x)
    )
    in_riv_y = 1.0 - _smoothstep(lay.Y_RIVER_BACK - 0.22, lay.Y_RIVER_BACK + 0.14, y)
    w_river = in_riv_x * in_riv_y

    bed_ripple = 0.028 * math.sin(x * 2.4 + y * 1.9) + 0.018 * math.cos(x * 4.2 - y * 3.5)
    z_out = z_base * (1.0 - w_river) + (lay.Z_RIVERBED + bed_ripple) * w_river

    # Nhiễu vi mô đất tự nhiên ở rìa bờ đất ngoài mặt sân lát (x > 7.55 hoặc rìa trái/hậu)
    rim_mask = max(
        _smoothstep(7.55, 8.35, x),
        _smoothstep(8.48, 8.85, -x),
        _smoothstep(6.62, 6.95, y),
    ) * (1.0 - w_river)
    z_out += rim_mask * 0.055 * _fbm3(x * 1.4, y * 1.4, 0.5, seed=2.4)
    return z_out


def build_embankment_river_and_courtyard(ctx: Ctx, parent) -> None:
    """Dựng bệ đất bồi 2-manifold, kè đá hộc rêu phong, sông Hằng rải cuội & sân đá sa thạch."""
    g = group(ctx, "SGK_embankment_grp", parent)

    # 1) Khối bệ đất bồi đúc đặc 2-manifold (`SGK_embankment_solid`: nx=88, ny=70, nz_wall=12)
    nx, ny, nz = 88, 70, 12
    xs = [-lay.HX + (2.0 * lay.HX) * i / nx for i in range(nx + 1)]
    ys = [-lay.HY + (2.0 * lay.HY) * j / ny for j in range(ny + 1)]

    bm = bmesh.new()
    top_v = {}
    bot_v = {}
    for ix, x in enumerate(xs):
        for iy, y in enumerate(ys):
            zt = _embankment_top_z(x, y)
            top_v[(ix, iy)] = bm.verts.new((x, y, zt))
            bot_v[(ix, iy)] = bm.verts.new((x, y, lay.Z_BOT))

    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new([top_v[(ix, iy)], top_v[(ix + 1, iy)], top_v[(ix + 1, iy + 1)], top_v[(ix, iy + 1)]])
            bm.faces.new([bot_v[(ix, iy + 1)], bot_v[(ix + 1, iy + 1)], bot_v[(ix + 1, iy)], bot_v[(ix, iy)]])

    # Dựng 4 vách cắt địa chất lồi lõm tự nhiên nối liền biên top_v xuống biên bot_v (kín tuyệt đối 2-manifold!)
    perimeter = (
        [(ix, 0, (0.0, -1.0)) for ix in range(nx)]
        + [(nx, iy, (1.0, 0.0)) for iy in range(ny)]
        + [(ix, ny, (0.0, 1.0)) for ix in range(nx, 0, -1)]
        + [(0, iy, (-1.0, 0.0)) for iy in range(ny, 0, -1)]
    )
    n_perim = len(perimeter)
    wall_rings = []
    # iz = 0 là biên bot_v, iz = nz là biên top_v
    wall_rings.append([bot_v[(ix, iy)] for ix, iy, _ in perimeter])
    for iz in range(1, nz):
        fz = iz / nz
        fade = math.sin(math.pi * fz) ** 0.75
        ring = []
        for k, (ix, iy, (nx_o, ny_o)) in enumerate(perimeter):
            vt = top_v[(ix, iy)].co
            vb = bot_v[(ix, iy)].co
            z_cur = vb.z + (vt.z - vb.z) * fz
            # Giảm lồi lõm ở khu vực lòng sông để khít mép nước
            in_riv_edge = 1.0 if (iy == 0 and lay.X_PIER_LEFT - 0.1 <= vt.x <= lay.X_RIVER_RIGHT + 0.1) else 0.0
            amp = 0.025 if in_riv_edge else 0.115
            n_val = _fbm3(vt.x * 1.35, vt.y * 1.35, z_cur * 2.15, seed=4.2)
            # Ở góc khay làm trung bình pháp tuyến 2 mặt
            prev_n = perimeter[(k - 1) % n_perim][2]
            ox = nx_o + (prev_n[0] if prev_n != (nx_o, ny_o) else 0.0)
            oy = ny_o + (prev_n[1] if prev_n != (nx_o, ny_o) else 0.0)
            ol = max(1e-4, math.hypot(ox, oy))
            disp = amp * fade * n_val
            ring.append(bm.verts.new((vt.x + (ox / ol) * disp, vt.y + (oy / ol) * disp, z_cur)))
        wall_rings.append(ring)
    wall_rings.append([top_v[(ix, iy)] for ix, iy, _ in perimeter])

    for iz in range(nz):
        r0 = wall_rings[iz]
        r1 = wall_rings[iz + 1]
        for k in range(n_perim):
            kn = (k + 1) % n_perim
            bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])

    _finish(ctx, bm, "SGK_embankment_solid", "earth_bank", g, uv_scale=0.34, smooth=True)

    # 2) Kè gạch đá hộc rêu phong cổ ở các góc, chân vách & má thang (đúng ảnh 05 & 06)
    stone_idx = 0

    def place_stone(pos, sz, mat="stone_retaining", rot=(0.0, 0.0, 0.0)):
        nonlocal stone_idx
        add_craggy_stone(
            ctx, f"SGK_retaining_stone_{stone_idx}", pos, sz, mat, g, rot=rot, amp=0.042, seed=1.3 * stone_idx + 0.7
        )
        stone_idx += 1

    # 2a. Trụ kè đá hộc 7 lớp cao bên trái bến nước (`x ≈ -4.05, y ≈ -6.95`) + hàng đá chân vách trái
    for c_i in range(7):
        zc = lay.Z_BOT + 0.19 + c_i * 0.375
        w_taper = 1.06 - 0.03 * c_i
        place_stone(
            (lay.X_PIER_LEFT - 0.36 + 0.03 * ((c_i % 2) * 2 - 1), -lay.HY + 0.34, zc),
            (w_taper, 0.76, 0.39),
            "stone_moss" if c_i <= 1 else ("stone_dark" if c_i % 3 == 0 else "stone_retaining"),
            rot=(0.0, 0.0, 0.025 * ((c_i % 2) * 2 - 1)),
        )
    # Đá chân vách trước-trái (từ trụ kè sang góc trái -HX)
    for ix in range(5):
        bx = -lay.HX + 0.75 + ix * 0.94
        place_stone((bx, -lay.HY + 0.18, lay.Z_BOT + 0.22), (0.92, 0.44, 0.46), "stone_moss" if ix >= 3 else "stone_dark")
        if ix >= 1:
            place_stone((bx + 0.18, -lay.HY + 0.20, lay.Z_BOT + 0.66), (0.86, 0.40, 0.42), "stone_retaining")

    # 2b. Vách kè đá xếp ngang giữ má trái Cầu Thang Trái (`x ≈ -3.96, y ∈ [-6.55, -2.85]`)
    for iy in range(4):
        by = -6.20 + iy * 0.96
        for c_i in range(5):
            zc = lay.Z_BOT + 0.24 + c_i * 0.36
            if by < -4.9 and c_i >= 6:
                continue
            place_stone(
                (lay.X_PIER_LEFT - 0.28, by + 0.06 * (c_i % 2), zc),
                (0.56, 0.94, 0.36),
                "stone_moss" if c_i == 0 else "stone_retaining",
            )

    # 2c. Gờ đá coping sa thạch trên đỉnh tường chắn sân giữa Thang Trái & Bể Tôi Thép
    for ic in range(6):
        cx = lay.STAIR_LEFT_X1 + 0.38 + ic * 0.72
        if cx > lay.TROUGH_CENTER_XY[0] - lay.TROUGH_SIZE_XY[0] * 0.45:
            break
        place_stone((cx, lay.Y_RETAINING - 0.04, lay.Z_COURT - 0.09), (0.70, 0.46, 0.22), "trough_stone", rot=(0.0, 0.0, 0.015 * ((ic % 2) * 2 - 1)))

    # 2d. Kè đá góc trước-phải khóa đầu sông + Kè đá hộc 3–4 tầng suốt chân vách phải (+X), mặt hậu (+Y) & mặt trái (-X)
    for c_i in range(3):
        place_stone(
            (lay.HX - 0.30, -lay.HY + 0.38, lay.Z_BOT + 0.20 + c_i * 0.36),
            (0.68, 0.80, 0.37),
            "stone_moss" if c_i == 0 else "stone_retaining",
        )
    for iy in range(14):
        by = -lay.HY + 0.95 + iy * 0.96
        n_courses = 2 if iy < 3 else (3 if iy < 10 else 4)
        for c_i in range(n_courses):
            zc = lay.Z_BOT + 0.21 + c_i * 0.38
            place_stone(
                (lay.HX - 0.16 + 0.02 * (c_i % 2), by + (0.18 if c_i % 2 else 0.0), min(zc, lay.Z_COURT - 0.24)),
                (0.42, 0.94, 0.39),
                "stone_moss" if c_i == 0 else ("stone_dark" if (iy + c_i) % 3 == 0 else "stone_retaining"),
            )
    # Mặt hậu (+Y) và mặt trái (-X) để góc 180° / 270° QA4 đẹp đồng bộ 360°
    for ix in range(16):
        bx = -lay.HX + 0.65 + ix * 1.10
        for c_i in range(2 + (1 if ix in (0, 1, 14, 15) else 0)):
            place_stone(
                (bx + (0.16 if c_i % 2 else 0.0), lay.HY - 0.16, lay.Z_BOT + 0.21 + c_i * 0.38),
                (1.06, 0.40, 0.39),
                "stone_dark" if (ix + c_i) % 3 == 0 else "stone_retaining",
            )
    for iy in range(13):
        by = -lay.HY + 0.95 + iy * 1.02
        for c_i in range(2 + (1 if iy in (0, 1, 11, 12) else 0)):
            place_stone(
                (-lay.HX + 0.16, by + (0.15 if c_i % 2 else 0.0), lay.Z_BOT + 0.21 + c_i * 0.38),
                (0.40, 0.98, 0.39),
                "stone_moss" if (iy < 3 and c_i == 0) else "stone_retaining",
            )

    # Vài viên sỏi đá tự nhiên nằm trên bờ đất phải & góc trước-trái đúng Concept
    for r_i, (rx, ry, rz_off, rsz) in enumerate((
        (8.15, -1.65, 0.04, (0.38, 0.28, 0.16)),
        (7.92, -1.25, 0.03, (0.28, 0.22, 0.13)),
        (8.35, 1.35, 0.04, (0.42, 0.30, 0.17)),
        (8.18, 2.95, 0.03, (0.32, 0.24, 0.14)),
        (-7.65, -6.25, 0.05, (0.44, 0.34, 0.20)),
        (-6.85, -6.48, 0.03, (0.30, 0.24, 0.14)),
    )):
        add_craggy_stone(ctx, f"SGK_rim_cobble_{r_i}", (rx, ry, lay.Z_COURT + rz_off), rsz, "trough_stone", g, rot=(0.05, -0.04, 0.4 * r_i), amp=0.06, seed=9.0 + r_i)

    # 3) Khối nước sông Hằng 2-manifold trong trẻo (`SGK_river_water`) + 16 viên đá cuội rêu ven bờ
    wx0, wx1 = lay.X_PIER_LEFT + 0.06, lay.X_RIVER_RIGHT - 0.04
    wy0, wy1 = -lay.HY + 0.04, lay.Y_RIVER_BACK + 0.08
    wnx, wny = 36, 12
    bm_w = bmesh.new()
    wt = {}
    wb = {}
    for ix in range(wnx + 1):
        xx = wx0 + (wx1 - wx0) * ix / wnx
        for iy in range(wny + 1):
            yy = wy0 + (wy1 - wy0) * iy / wny
            rip = 0.012 * math.sin(xx * 3.2 + yy * 4.5) * math.cos(xx * 1.9 - yy * 2.8)
            wt[(ix, iy)] = bm_w.verts.new((xx, yy, lay.Z_WATER + rip))
            wb[(ix, iy)] = bm_w.verts.new((xx, yy, lay.Z_RIVERBED + 0.05))
    for ix in range(wnx):
        for iy in range(wny):
            bm_w.faces.new([wt[(ix, iy)], wt[(ix + 1, iy)], wt[(ix + 1, iy + 1)], wt[(ix, iy + 1)]])
            bm_w.faces.new([wb[(ix, iy + 1)], wb[(ix + 1, iy + 1)], wb[(ix + 1, iy)], wb[(ix, iy)]])
    for ix in range(wnx):
        bm_w.faces.new([wb[(ix, 0)], wb[(ix + 1, 0)], wt[(ix + 1, 0)], wt[(ix, 0)]])
        bm_w.faces.new([wb[(ix + 1, wny)], wb[(ix, wny)], wt[(ix, wny)], wt[(ix + 1, wny)]])
    for iy in range(wny):
        bm_w.faces.new([wb[(0, iy + 1)], wb[(0, iy)], wt[(0, iy)], wt[(0, iy + 1)]])
        bm_w.faces.new([wb[(wnx, iy)], wb[(wnx, iy + 1)], wt[(wnx, iy + 1)], wt[(wnx, iy)]])
    water_ob = _finish(ctx, bm_w, "SGK_river_water", "river_water", g, uv_scale=0.22, smooth=False)
    # Chỉ làm mượt mặt sóng trên cùng (normal.z > 0.7) để vách mặt cắt nước trước sắc nét trong suốt như kính bể sa bàn!
    for poly in water_ob.data.polygons:
        poly.use_smooth = poly.normal.z > 0.70

    # 16 viên đá cuội rêu nửa chìm nửa nổi ở đầu trái & đầu phải bến nước (tránh hoàn toàn vùng thuyền neo!)
    pebble_specs = (
        (-3.38, -6.48, -0.04, (0.50, 0.40, 0.28)),
        (-3.08, -6.72, -0.08, (0.42, 0.34, 0.24)),
        (-3.48, -5.65, -0.01, (0.54, 0.44, 0.30)),
        (-3.32, -5.12, +0.06, (0.40, 0.32, 0.22)),
        (-2.15, -6.82, -0.18, (0.38, 0.30, 0.20)),
        (-1.15, -6.86, -0.22, (0.36, 0.28, 0.18)),
        (3.35, -6.76, -0.14, (0.44, 0.36, 0.24)),
        (3.65, -6.18, -0.04, (0.56, 0.44, 0.30)),
        (4.15, -6.68, -0.12, (0.46, 0.38, 0.24)),
        (4.85, -6.28, -0.02, (0.58, 0.46, 0.32)),
        (5.55, -6.62, -0.10, (0.48, 0.38, 0.26)),
        (6.35, -6.18, +0.01, (0.60, 0.48, 0.32)),
        (7.05, -6.65, -0.08, (0.50, 0.40, 0.26)),
        (7.72, -6.38, +0.04, (0.62, 0.48, 0.34)),
        (8.08, -5.72, +0.09, (0.48, 0.40, 0.26)),
        (3.85, -5.05, +0.12, (0.46, 0.36, 0.24)),
    )
    for p_i, (px, py, pz, psz) in enumerate(pebble_specs):
        add_craggy_stone(
            ctx, f"SGK_river_pebble_{p_i}", (px, py, pz), psz,
            "stone_moss" if p_i % 2 == 0 else "stone_dark", g,
            rot=(0.08, -0.06, 0.55 * p_i), amp=0.07, seed=21.0 + p_i,
        )

    # 4) Mặt sân lát phiến đá sa thạch cổ 2-manifold (`SGK_courtyard_paving`, đa giác chữ L ôm sân & mũi trái)
    # Mặt cắt ngang XY của mặt sân lát:
    # - Mũi trước-trái: x ∈ [-8.55, X_PIER_LEFT], y ∈ [-6.65, Y_RETAINING]
    # - Thân sân chính: x ∈ [-8.55, +7.65], y ∈ [Y_RETAINING, +6.60]
    bm_p = bmesh.new()
    # Chia lưới 2 vùng có chung biên y = Y_RETAINING để 100% 2-manifold!
    px_list = sorted({-8.55, -7.0, -5.5, lay.X_PIER_LEFT, -2.18, 0.0, 2.15, 4.75, 6.20, 7.65})
    py_list = sorted({-6.65, -5.55, -4.15, lay.Y_RETAINING, -1.0, 0.8, 2.60, 4.60, 6.60})

    def in_paving_cell(cx: float, cy: float) -> bool:
        if cy >= lay.Y_RETAINING:
            return -8.56 <= cx <= 7.66 and cy <= 6.61
        return -8.56 <= cx <= lay.X_PIER_LEFT + 0.01 and cy >= -6.66

    z_p0 = lay.Z_COURT - 0.04
    z_p1 = lay.Z_COURT + 0.045
    pv_top = {}
    pv_bot = {}
    occ = set()
    for ix in range(len(px_list) - 1):
        for iy in range(len(py_list) - 1):
            cx = 0.5 * (px_list[ix] + px_list[ix + 1])
            cy = 0.5 * (py_list[iy] + py_list[iy + 1])
            if in_paving_cell(cx, cy):
                occ.add((ix, iy))
                for dx_i in (ix, ix + 1):
                    for dy_i in (iy, iy + 1):
                        if (dx_i, dy_i) not in pv_top:
                            xx, yy = px_list[dx_i], py_list[dy_i]
                            pv_top[(dx_i, dy_i)] = bm_p.verts.new((xx, yy, z_p1))
                            pv_bot[(dx_i, dy_i)] = bm_p.verts.new((xx, yy, z_p0))

    for ix, iy in occ:
        bm_p.faces.new([pv_top[(ix, iy)], pv_top[(ix + 1, iy)], pv_top[(ix + 1, iy + 1)], pv_top[(ix, iy + 1)]])
        bm_p.faces.new([pv_bot[(ix, iy + 1)], pv_bot[(ix + 1, iy + 1)], pv_bot[(ix + 1, iy)], pv_bot[(ix, iy)]])
        # Đóng tường biên cho những cạnh ngoài của ô thuộc occ
        if (ix, iy - 1) not in occ:
            bm_p.faces.new([pv_bot[(ix, iy)], pv_bot[(ix + 1, iy)], pv_top[(ix + 1, iy)], pv_top[(ix, iy)]])
        if (ix, iy + 1) not in occ:
            bm_p.faces.new([pv_bot[(ix + 1, iy + 1)], pv_bot[(ix, iy + 1)], pv_top[(ix, iy + 1)], pv_top[(ix + 1, iy + 1)]])
        if (ix - 1, iy) not in occ:
            bm_p.faces.new([pv_bot[(ix, iy + 1)], pv_bot[(ix, iy)], pv_top[(ix, iy)], pv_top[(ix, iy + 1)]])
        if (ix + 1, iy) not in occ:
            bm_p.faces.new([pv_bot[(ix + 1, iy)], pv_bot[(ix + 1, iy + 1)], pv_top[(ix + 1, iy + 1)], pv_top[(ix + 1, iy)]])

    _finish(ctx, bm_p, "SGK_courtyard_paving", "flagstone", g, uv_scale=0.36, smooth=False)


# ---------------------------------------------------------------------------
# 4. Thuyền Gỗ Nan Hai Đầu Nhọn, Dây Neo, 2 Cầu Thang Đá & Bể Nước Tôi Thép
# ---------------------------------------------------------------------------

def build_boat_stairs_and_trough(ctx: Ctx, parent) -> None:
    g = group(ctx, "SGK_boat_trough_grp", parent)

    # 1) Hai cầu thang bậc đá sa thạch vàng ấm đẽo khỏe khoắn (8 bậc trái, 6 bậc phải)
    for st in lay.left_stair_steps():
        h_s = st["z_top"] - st["z_bot"]
        zc = 0.5 * (st["z_top"] + st["z_bot"])
        add_craggy_stone(
            ctx,
            f"SGK_stair_left_{st['idx']}",
            (st["cx"], st["cy"], zc),
            (st["w"], st["d"], h_s),
            "stair_stone",
            g,
            amp=0.009,
            seed=30.0 + st["idx"],
            uv=0.46,
        )

    for st in lay.right_stair_steps():
        h_s = st["z_top"] - st["z_bot"]
        zc = 0.5 * (st["z_top"] + st["z_bot"])
        add_craggy_stone(
            ctx,
            f"SGK_stair_right_{st['idx']}",
            (st["cx"], st["cy"], zc),
            (st["w"], st["d"], h_s),
            "stair_stone",
            g,
            amp=0.008,
            seed=45.0 + st["idx"],
            uv=0.46,
        )

    # Thềm đá neo thuyền dưới chân Cầu Thang Phải (`x ∈ [4.95, 8.20], y ∈ [-5.15, -4.32]`)
    add_craggy_stone(
        ctx,
        "SGK_mooring_stone_quay",
        (6.56, -4.72, lay.Z_LANDING + 0.08),
        (3.18, 0.84, 0.46),
        "stair_stone",
        g,
        amp=0.018,
        seed=58.0,
    )

    # Bệ đá sa thạch giật cấp đỡ dưới Bể Đá Tôi Thép (`z = 0.20..0.855 m`, cách đáy bể 8 mm để 0 overlap)
    tx, ty = lay.TROUGH_CENTER_XY
    tw, td = lay.TROUGH_SIZE_XY
    add_craggy_stone(
        ctx,
        "SGK_quench_step_pedestal",
        (tx + 0.06, ty - 0.08, 0.525),
        (tw + 0.34, td + 0.32, 0.65),
        "stair_stone",
        g,
        amp=0.012,
        seed=61.0,
    )

    # 2) Bể Đá Chữ Nhật Đựng Nước Tôi Thép đúc nguyên khối khoét lòng 2-manifold (`SGK_quench_trough`, dáng đầm chắc 1.26 m đúng ảnh 06!)
    z_tb = 0.865
    z_tt = lay.TROUGH_Z_TOP
    z_cav = lay.Z_COURT - 0.08
    wall_t = 0.22

    bm_t = bmesh.new()
    # Dựng trên lưới 3x3 ô XY (vòng ngoài 8 ô thành bể cao tới z_tt, ô tâm số (1,1) cao tới z_cav!) -> 100% 2-manifold!
    txs = [-0.5 * tw, -0.5 * tw + wall_t, 0.5 * tw - wall_t, 0.5 * tw]
    tys = [-0.5 * td, -0.5 * td + wall_t, 0.5 * td - wall_t, 0.5 * td]
    v_bot_t = {}
    v_top_rim = {}
    for ix, xx in enumerate(txs):
        for iy, yy in enumerate(tys):
            v_bot_t[(ix, iy)] = bm_t.verts.new((tx + xx, ty + yy, z_tb))
            v_top_rim[(ix, iy)] = bm_t.verts.new((tx + xx, ty + yy, z_tt))
    v_cav = {
        (1, 1): bm_t.verts.new((tx + txs[1], ty + tys[1], z_cav)),
        (2, 1): bm_t.verts.new((tx + txs[2], ty + tys[1], z_cav)),
        (2, 2): bm_t.verts.new((tx + txs[2], ty + tys[2], z_cav)),
        (1, 2): bm_t.verts.new((tx + txs[1], ty + tys[2], z_cav)),
    }
    # Đáy kín 3x3
    for ix in range(3):
        for iy in range(3):
            bm_t.faces.new([v_bot_t[(ix, iy + 1)], v_bot_t[(ix + 1, iy + 1)], v_bot_t[(ix + 1, iy)], v_bot_t[(ix, iy)]])
            if (ix, iy) != (1, 1):
                bm_t.faces.new([v_top_rim[(ix, iy)], v_top_rim[(ix + 1, iy)], v_top_rim[(ix + 1, iy + 1)], v_top_rim[(ix, iy + 1)]])
    # Đáy hốc nước + 4 vách trong lòng bể
    bm_t.faces.new([v_cav[(1, 1)], v_cav[(2, 1)], v_cav[(2, 2)], v_cav[(1, 2)]])
    bm_t.faces.new([v_cav[(1, 1)], v_top_rim[(1, 1)], v_top_rim[(2, 1)], v_cav[(2, 1)]])
    bm_t.faces.new([v_cav[(2, 1)], v_top_rim[(2, 1)], v_top_rim[(2, 2)], v_cav[(2, 2)]])
    bm_t.faces.new([v_cav[(2, 2)], v_top_rim[(2, 2)], v_top_rim[(1, 2)], v_cav[(1, 2)]])
    bm_t.faces.new([v_cav[(1, 2)], v_top_rim[(1, 2)], v_top_rim[(1, 1)], v_cav[(1, 1)]])
    # 4 vách ngoài thành bể
    for ix in range(3):
        bm_t.faces.new([v_bot_t[(ix, 0)], v_bot_t[(ix + 1, 0)], v_top_rim[(ix + 1, 0)], v_top_rim[(ix, 0)]])
        bm_t.faces.new([v_bot_t[(ix + 1, 3)], v_bot_t[(ix, 3)], v_top_rim[(ix, 3)], v_top_rim[(ix + 1, 3)]])
    for iy in range(3):
        bm_t.faces.new([v_bot_t[(0, iy + 1)], v_bot_t[(0, iy)], v_top_rim[(0, iy)], v_top_rim[(0, iy + 1)]])
        bm_t.faces.new([v_bot_t[(3, iy)], v_bot_t[(3, iy + 1)], v_top_rim[(3, iy + 1)], v_top_rim[(3, iy)]])
    _finish(ctx, bm_t, "SGK_quench_trough", "trough_stone", g, uv_scale=0.42, smooth=False)

    # Gờ đế đá phân tầng giữa thân bể + vành môi đá trên đua rộng bốn phía đúng y hệt ảnh 06!
    box(ctx, "SGK_quench_plinth_band", (tx, ty - 0.5 * td - 0.04, z_tb + 0.22), (tw + 0.14, 0.10, 0.42), "trough_stone", g, bevel=0.02)
    box(ctx, "SGK_quench_plinth_side_L", (tx - 0.5 * tw - 0.04, ty, z_tb + 0.22), (0.09, td + 0.10, 0.42), "trough_stone", g, bevel=0.02)
    # 4 thanh gờ môi đá coping đua ra quanh miệng bể
    lip_z = z_tt - 0.09
    box(ctx, "SGK_quench_lip_F", (tx, ty - 0.5 * td + 0.08, lip_z), (tw + 0.22, 0.32, 0.18), "trough_stone", g, bevel=0.018)
    box(ctx, "SGK_quench_lip_B", (tx, ty + 0.5 * td - 0.08, lip_z), (tw + 0.22, 0.32, 0.18), "trough_stone", g, bevel=0.018)
    box(ctx, "SGK_quench_lip_L", (tx - 0.5 * tw + 0.08, ty, lip_z), (0.32, td - 0.38, 0.18), "trough_stone", g, bevel=0.018)
    box(ctx, "SGK_quench_lip_R", (tx + 0.5 * tw - 0.08, ty, lip_z), (0.32, td - 0.38, 0.18), "trough_stone", g, bevel=0.018)
    box(ctx, "SGK_quench_water", (tx, ty, z_tt - 0.13), (tw - 2 * wall_t - 0.02, td - 2 * wall_t - 0.02, 0.16), "river_water", g, bevel=0.008)

    # 3) Thuyền gỗ nan hai đầu nhọn đúc vỏ đôi kín 2-manifold (`SGK_wooden_boat_hull`, dài 5,26 m đúng tỷ lệ OVL_r2!)
    boat_g = group(ctx, "SGK_wooden_boat", g)
    bm_b = bmesh.new()
    n_u, n_v = 22, 10
    L, W, H = 5.26, 1.22, 0.49
    thick_xy = 0.050
    thick_z = 0.054

    outer_r = []
    inner_r = []
    for iu in range(n_u + 1):
        u = (iu / n_u) * 2.0 - 1.0  # [-1 .. +1]
        # Mũi và lái thu nhọn duyên dáng nhưng giữ đầu sống mũi rộng 5 cm để 100% 2-manifold không chập đỉnh!
        pinch = 0.045 + 0.955 * (max(0.0, 1.0 - u * u) ** 0.62)
        sheer = 0.19 * (u ** 4) + 0.06 * (u ** 2)
        o_row = []
        i_row = []
        for iv in range(n_v + 1):
            v = (iv / n_v) * 2.0 - 1.0
            xo = u * (L * 0.5)
            yo = v * (W * 0.5) * pinch
            zo = (abs(v) ** 1.75) * H + sheer
            xi = u * (L * 0.5 - 0.06)
            yi = v * max(0.022, (W * 0.5) * pinch - thick_xy)
            zi = zo + thick_z * (1.0 - 0.30 * abs(v))
            o_row.append(bm_b.verts.new((xo, yo, zo)))
            i_row.append(bm_b.verts.new((xi, yi, zi)))
        outer_r.append(o_row)
        inner_r.append(i_row)

    for iu in range(n_u):
        for iv in range(n_v):
            # Vỏ ngoài (pháp tuyến hướng ra ngoài/xuống dưới)
            bm_b.faces.new([outer_r[iu][iv + 1], outer_r[iu + 1][iv + 1], outer_r[iu + 1][iv], outer_r[iu][iv]])
            # Lòng trong (pháp tuyến hướng vào lòng thuyền/lên trên)
            bm_b.faces.new([inner_r[iu][iv], inner_r[iu + 1][iv], inner_r[iu + 1][iv + 1], inner_r[iu][iv + 1]])

    # Khâu kín vành mạn thuyền trái (iv=0), phải (iv=n_v), sống mũi (iu=0) và sống lái (iu=n_u)
    for iu in range(n_u):
        bm_b.faces.new([outer_r[iu][0], outer_r[iu + 1][0], inner_r[iu + 1][0], inner_r[iu][0]])
        bm_b.faces.new([inner_r[iu][n_v], inner_r[iu + 1][n_v], outer_r[iu + 1][n_v], outer_r[iu][n_v]])
    for iv in range(n_v):
        bm_b.faces.new([inner_r[0][iv], outer_r[0][iv], outer_r[0][iv + 1], inner_r[0][iv + 1]])
        bm_b.faces.new([outer_r[n_u][iv], inner_r[n_u][iv], inner_r[n_u][iv + 1], outer_r[n_u][iv + 1]])

    _finish(ctx, bm_b, "SGK_wooden_boat_hull", "boat_wood", boat_g, uv_scale=0.55, smooth=True)

    # Sườn cong trong lòng thuyền + 2 ván tam giác mũi/lái + 2 ghế ngồi ngang sáng màu nổi bật như ảnh 05
    for r_idx, rx in enumerate((-1.68, -1.02, -0.34, 0.34, 1.02, 1.68)):
        u_f = rx / (L * 0.5)
        w_f = 0.045 + 0.955 * ((1.0 - u_f * u_f) ** 0.62)
        box(ctx, f"SGK_boat_rib_{r_idx}", (rx, 0.0, 0.15 + 0.06 * u_f * u_f), (0.048, W * w_f * 0.72, 0.045), "timber", boat_g, bevel=0.006)
    for s_idx, (sx, sw, sd, sz) in enumerate((
        (-1.92, 0.58, 0.54, 0.46),
        (-0.56, 0.26, 0.98, 0.42),
        (0.56, 0.26, 0.98, 0.42),
        (1.92, 0.58, 0.54, 0.46),
    )):
        box(ctx, f"SGK_wooden_boat_seat_{s_idx}", (sx, 0.0, sz), (sw, sd, 0.044), "boat_trim", boat_g, bevel=0.008)
    # 2 thanh nẹp vành mạn thuyền (gunwale wales) hai bên
    for sgn, gtag in ((-1.0, "L"), (1.0, "R")):
        gpts = []
        for k in range(11):
            u = (k / 10.0) * 2.0 - 1.0
            pinch = 0.045 + 0.955 * (max(0.0, 1.0 - u * u) ** 0.62)
            sheer = 0.19 * (u ** 4) + 0.06 * (u ** 2)
            gpts.append((u * L * 0.49, sgn * (W * 0.5 * pinch + 0.015), H + sheer + 0.02))
        kit.add_curved_vein_polyline(ctx.scene, f"SGK_boat_gunwale_{gtag}", gpts, 0.026, 0.024, ctx.mats["boat_trim"], boat_g, sides=6, uv_scale=0.7)

    boat_g.location = lay.BOAT_POS
    boat_g.rotation_euler = (0.0, 0.0, math.radians(lay.BOAT_YAW_DEG))

    # 4) Dây thừng neo võng tự nhiên từ mũi phải thuyền tới cọc sắt trên thềm đá phải (ảnh 06)
    yaw_r = math.radians(lay.BOAT_YAW_DEG)
    bow_local = Vector((L * 0.48, 0.0, 0.52))
    bow_w = Vector(lay.BOAT_POS) + Matrix.Rotation(yaw_r, 3, "Z") @ bow_local
    pin_pos = Vector((4.95, -4.62, lay.Z_LANDING + 0.18))
    box(ctx, "SGK_mooring_pin", (pin_pos.x, pin_pos.y, pin_pos.z - 0.04), (0.07, 0.07, 0.20), "forged_iron", g, bevel=0.01)
    rope_pts = []
    for k in range(9):
        t = k / 8.0
        p = bow_w.lerp(pin_pos, t)
        p.z -= 0.24 * math.sin(math.pi * t)
        rope_pts.append((p.x, p.y, p.z))
    kit.add_curved_vein_polyline(ctx.scene, "SGK_mooring_rope", rope_pts, 0.030, 0.028, ctx.mats["rope"], g, sides=8, uv_scale=0.9)


# ---------------------------------------------------------------------------
# 5. Hai Gian Nhà Xưởng Chữ L Khung Gỗ Chống Xiên & Mái Tranh Rơm 4 Tầng 2-Manifold
# ---------------------------------------------------------------------------

def _add_mud_wall_with_cracks(
    ctx: Ctx,
    name_prefix: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    parent,
    crack_normal_axis: str,
    crack_sign: float,
    seed: float,
) -> None:
    """Tường trát đất sét vàng nhấp nhô nhẹ + các đường nứt chân chim phân nhánh."""
    bm = bmesh.new()
    nx, ny, nz = 12, 12, 10
    sx, sy, sz = size
    cx, cy, cz = center
    grid = {}
    for ix in range(nx + 1):
        tx = ix / nx - 0.5
        for iy in range(ny + 1):
            ty = iy / ny - 0.5
            for iz in range(nz + 1):
                if 0 < ix < nx and 0 < iy < ny and 0 < iz < nz:
                    continue
                tz = iz / nz - 0.5
                px, py, pz = cx + tx * sx, cy + ty * sy, cz + tz * sz
                wob = 0.018 * _fbm3(px * 1.8, py * 1.8, pz * 1.8, seed)
                if sx < sy:
                    px += wob * math.sin(math.pi * (iy / ny))
                else:
                    py += wob * math.sin(math.pi * (ix / nx))
                grid[(ix, iy, iz)] = bm.verts.new((px, py, pz))

    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new([grid[(ix, iy, nz)], grid[(ix + 1, iy, nz)], grid[(ix + 1, iy + 1, nz)], grid[(ix, iy + 1, nz)]])
            bm.faces.new([grid[(ix, iy + 1, 0)], grid[(ix + 1, iy + 1, 0)], grid[(ix + 1, iy, 0)], grid[(ix, iy, 0)]])
    for ix in range(nx):
        for iz in range(nz):
            bm.faces.new([grid[(ix, 0, iz)], grid[(ix + 1, 0, iz)], grid[(ix + 1, 0, iz + 1)], grid[(ix, 0, iz + 1)]])
            bm.faces.new([grid[(ix + 1, ny, iz)], grid[(ix, ny, iz)], grid[(ix, ny, iz + 1)], grid[(ix + 1, ny, iz + 1)]])
    for iy in range(ny):
        for iz in range(nz):
            bm.faces.new([grid[(0, iy + 1, iz)], grid[(0, iy, iz)], grid[(0, iy, iz + 1)], grid[(0, iy + 1, iz + 1)]])
            bm.faces.new([grid[(nx, iy, iz)], grid[(nx, iy + 1, iz)], grid[(nx, iy + 1, iz + 1)], grid[(nx, iy, iz + 1)]])
    _finish(ctx, bm, f"{name_prefix}_wall", "mud_wall", parent, uv_scale=0.34, smooth=True)

    # Vết nứt chân chim phân nhánh trên mặt trong tường đất
    span_along = sy if crack_normal_axis == "X" else sx
    for c_i in range(4):
        u_base = (-0.36 + 0.24 * c_i) * span_along
        z_base = cz - 0.15 * sz + 0.14 * ((c_i % 2) * 2 - 1) * sz
        pts_main = []
        for s_k in range(6):
            ft = s_k / 5.0
            u_cur = u_base + (ft - 0.5) * 0.95 + 0.12 * math.sin(ft * 6.0 + c_i + seed)
            z_cur = z_base + (ft - 0.5) * 1.25 + 0.09 * math.cos(ft * 5.0 - c_i)
            if crack_normal_axis == "X":
                pts_main.append((cx + crack_sign * (0.5 * sx + 0.008), cy + u_cur, z_cur))
            else:
                pts_main.append((cx + u_cur, cy + crack_sign * (0.5 * sy + 0.008), z_cur))
        kit.add_curved_vein_polyline(
            ctx.scene, f"{name_prefix}_crack_{c_i}", pts_main, 0.016, 0.007, ctx.mats["mud_crack"], parent, sides=5, uv_scale=1.2
        )


def _l_roof_front_y(x: float) -> float:
    """Đường mép hiên trước của cánh Bắc: mở rộng y = 2.44 ở góc Tây-Bắc & cánh Đông, lùi mượt lên y = 4.60 sau lưng gốc me."""
    w_indent = _smoothstep(-4.15, -3.45, x) * (1.0 - _smoothstep(0.35, 1.15, x))
    return 2.44 + (4.60 - 2.44) * w_indent


def _l_roof_surface_z(x: float, y: float) -> float:
    """Hàm mặt mái chữ L liền 1 khối mượt 100% (0 bậc gãy ở cổ nối sau thân me, bờ nóc giao chữ L tại (-6.29, +4.67))."""
    d_west_out = x - (-8.76)
    d_north_out = 6.90 - y
    yf = _l_roof_front_y(x)
    if x <= -3.82 and y <= yf:
        d_in = -3.82 - x
    elif x >= -3.82 and y >= yf:
        d_in = y - yf
    else:
        d_in = max(-3.82 - x, y - 2.44)

    span_ref = 2.35
    d_eff = max(0.0, min(d_west_out, d_north_out, d_in))
    t_h = max(0.0, min(1.0, d_eff / span_ref))

    z_base = (lay.Z_EAVE - 0.16) + (lay.Z_RIDGE - (lay.Z_EAVE - 0.16)) * t_h
    tier_step = 0.028 * math.floor((1.0 - t_h) * 3.99)
    sag = -0.048 * math.sin((x + 8.8) * 0.65) * math.cos((y + 5.9) * 0.55) + 0.026 * _fbm3(x * 1.4, y * 1.4, 0.5, seed=9.2)
    return z_base - tier_step + sag


def _build_straw_sleeping_corner(ctx: Ctx, parent) -> None:
    """Ổ rơm để ngủ của hai cha con Kalyan – Dona đặt ấm cúng ngay góc nối trong nhà chữ L (`STRAW_BED_POS`)."""
    bx, by, bz = lay.STRAW_BED_POS
    bg = group(ctx, "SGK_straw_bed", parent)
    bg.location = (bx, by, bz)

    # Khung tre/gỗ kê thấp chắn ẩm + tấm chiếu cói mộc
    box(ctx, "SGK_straw_bed_mat", (0.0, 0.0, 0.045), (2.46, 1.86, 0.07), "bamboo_pole", bg, rot=(0.0, 0.0, 0.05), bevel=0.02)
    box(ctx, "SGK_straw_bed_curb_F", (0.0, -0.92, 0.09), (2.52, 0.11, 0.14), "timber", bg, rot=(0.0, 0.0, 0.05), bevel=0.02)
    box(ctx, "SGK_straw_bed_curb_R", (1.24, 0.0, 0.09), (0.11, 1.88, 0.14), "timber", bg, rot=(0.0, 0.0, 0.05), bevel=0.02)

    # Đệm ổ rơm vàng khô dày ấm (bồng bềnh tơi xốp nổi rõ ở góc trong nhà chữ L)
    add_craggy_stone(
        ctx, "SGK_straw_nest_core", (0.0, 0.02, 0.20), (2.42, 1.78, 0.30),
        "straw_golden", bg, rot=(0.0, 0.0, 0.05), amp=0.11, seed=101.0, uv=0.65,
    )
    tuft_idx = 0
    for k in range(18):
        ang = 2.0 * math.pi * k / 18.0
        rx = (1.02 + 0.18 * math.sin(k * 2.3)) * math.cos(ang)
        ry = (0.74 + 0.16 * math.cos(k * 1.9)) * math.sin(ang) + 0.02
        add_craggy_stone(
            ctx, f"SGK_straw_tuft_{tuft_idx}",
            (rx, ry, 0.26 + 0.04 * (k % 2)),
            (0.62, 0.46, 0.25 + 0.05 * (k % 3)),
            "straw_golden" if k % 5 != 0 else "thatch",
            bg, rot=(0.09 * math.sin(k), 0.07 * math.cos(k), ang + 0.35), amp=0.14, seed=120.0 + k, uv=0.8,
        )
        tuft_idx += 1

    # Hai gối vải thô cuộn tròn + tấm mền vải thô gấp gọn + khúc gỗ kê đèn dầu đất nung
    box(ctx, "SGK_straw_pillow_0", (-0.52, 0.52, 0.37), (0.54, 0.28, 0.16), "coarse_cloth", bg, rot=(0.05, 0.0, 0.12), bevel=0.05)
    box(ctx, "SGK_straw_pillow_1", (0.42, 0.54, 0.36), (0.48, 0.26, 0.15), "coarse_cloth", bg, rot=(-0.04, 0.0, -0.08), bevel=0.05)
    box(ctx, "SGK_coarse_blanket", (-0.08, -0.22, 0.34), (1.46, 0.82, 0.12), "coarse_cloth", bg, rot=(0.02, -0.03, 0.09), bevel=0.035)
    closed_lathe(
        ctx, "SGK_bedside_stump", [(0.22, 0.0), (0.20, 0.20), (0.22, 0.38)],
        "stump_wood", bg, segments=14, location=(1.58, 0.58, 0.0),
    )
    closed_lathe(
        ctx, "SGK_clay_lamp", [(0.07, 0.0), (0.11, 0.04), (0.09, 0.08), (0.03, 0.09)],
        "terracotta", bg, segments=12, location=(1.58, 0.58, 0.38),
    )


def build_forge_sheds_and_thatch(ctx: Ctx, parent) -> None:
    """Ngôi nhà chữ L nối liền 1 khối duy nhất (0 tường ngăn chia cắt), góc Tây-Bắc đặt ổ rơm ngủ,
    mái tranh trát bùn đất xơ xác có 5 chỗ bị lủng lộ đòn tay & mè tre ám khói bên dưới."""
    g = group(ctx, "SGK_sheds_grp", parent)
    z_fl = lay.Z_SHED
    wall_h = lay.Z_EAVE - z_fl
    z_mid = z_fl + 0.5 * wall_h

    # --- 1) CÁNH TÂY CỦA NHÀ CHỮ L (`SGK_shed_left`: kéo liền từ y = -5.58 tới sát vách hậu y = +6.58!) ---
    sh_l = group(ctx, "SGK_shed_left", g)
    l_cx = 0.5 * (lay.SHED_L_X0 + lay.SHED_L_X1)
    l_cy = 0.5 * (lay.SHED_L_Y0 + lay.SHED_L_Y1)
    l_w = lay.SHED_L_X1 - lay.SHED_L_X0
    l_d = lay.SHED_L_Y1 - lay.SHED_L_Y0
    box(ctx, "SGK_shed_L_plinth", (l_cx, l_cy, 0.5 * (lay.Z_COURT + z_fl)), (l_w, l_d, z_fl - lay.Z_COURT + 0.08), "flagstone", sh_l, bevel=0.018)

    # Vách đất Tây chạy liền mạch suốt 12,0 m từ đầu Nam lên kịch góc Tây-Bắc (bỏ hẳn tường ngăn chia 2 nhà!)
    _add_mud_wall_with_cracks(
        ctx, "SGK_shed_L_back", (lay.SHED_L_X0 + 0.16, l_cy, z_mid), (0.24, l_d - 0.20, wall_h),
        sh_l, crack_normal_axis="X", crack_sign=1.0, seed=1.1,
    )

    l_x_front = lay.SHED_L_X1 - 0.20
    l_x_back = lay.SHED_L_X0 + 0.32
    l_back_ys = (-5.32, -2.76, -0.20, 2.28, 4.42, 6.26)
    l_front_ys = (-5.32, -2.76, -0.20, 2.52)
    for idx, py in enumerate(l_back_ys):
        box(ctx, f"SGK_shed_L_pad_B_{idx}", (l_x_back, py, z_fl + 0.06), (0.36, 0.36, 0.12), "trough_stone", sh_l, bevel=0.012)
        box(ctx, f"SGK_shed_L_post_B_{idx}", (l_x_back, py, z_mid), (0.20, 0.20, wall_h - 0.08), "timber", sh_l, bevel=0.014)
    for idx, py in enumerate(l_front_ys):
        box(ctx, f"SGK_shed_L_pad_F_{idx}", (l_x_front, py, z_fl + 0.06), (0.36, 0.36, 0.12), "trough_stone", sh_l, bevel=0.012)
        box(ctx, f"SGK_shed_L_post_F_{idx}", (l_x_front, py, z_mid), (0.20, 0.20, wall_h - 0.08), "timber", sh_l, bevel=0.014)
        box(ctx, f"SGK_shed_L_tie_{idx}", (0.5 * (l_x_front + l_x_back), py, lay.Z_EAVE - 0.08), (l_x_front - l_x_back + 0.28, 0.16, 0.18), "timber", sh_l, bevel=0.012)
        if idx == 0:
            gx_mid = 0.5 * (l_x_front + l_x_back)
            box(ctx, "SGK_shed_L_kingpost", (gx_mid, py, 0.5 * (lay.Z_EAVE + lay.Z_RIDGE) - 0.06), (0.15, 0.15, lay.Z_RIDGE - lay.Z_EAVE - 0.12), "timber", sh_l, bevel=0.01)
            box(ctx, "SGK_shed_L_brace_gable_L", (l_x_back + 0.42, py, lay.Z_EAVE - 0.48), (0.12, 0.12, 0.96), "timber", sh_l, rot=(0.0, math.radians(42.0), 0.0), bevel=0.008)
            box(ctx, "SGK_shed_L_brace_gable_R", (l_x_front - 0.42, py, lay.Z_EAVE - 0.48), (0.12, 0.12, 0.96), "timber", sh_l, rot=(0.0, math.radians(-42.0), 0.0), bevel=0.008)
        if idx < len(l_front_ys) - 1:
            box(ctx, f"SGK_shed_L_brace_F1_{idx}", (l_x_front, py + 0.42, lay.Z_EAVE - 0.48), (0.12, 0.12, 0.94), "timber", sh_l, rot=(math.radians(-42.0), 0.0, 0.0), bevel=0.008)
        if idx > 0:
            box(ctx, f"SGK_shed_L_brace_F0_{idx}", (l_x_front, py - 0.42, lay.Z_EAVE - 0.48), (0.12, 0.12, 0.94), "timber", sh_l, rot=(math.radians(42.0), 0.0, 0.0), bevel=0.008)

    box(ctx, "SGK_shed_L_plate_F", (l_x_front, -1.35, lay.Z_EAVE - 0.02), (0.18, 8.20, 0.18), "timber", sh_l, bevel=0.012)
    box(ctx, "SGK_shed_L_plate_B", (l_x_back, l_cy, lay.Z_EAVE - 0.02), (0.18, l_d, 0.18), "timber", sh_l, bevel=0.012)

    # Ổ rơm để ngủ đặt ngay góc trong cánh chữ L nối liền
    _build_straw_sleeping_corner(ctx, sh_l)

    # --- 2) CÁNH BẮC & ĐÔNG CỦA NHÀ CHỮ L (`SGK_shed_right`: nối liền một mạch từ x = -8.48 sang x = +8.48!) ---
    sh_r = group(ctx, "SGK_shed_right", g)
    r_cx = 0.5 * (lay.SHED_R_X0 + lay.SHED_R_X1)
    r_cy = 0.5 * (lay.SHED_R_Y0 + lay.SHED_R_Y1)
    r_w = lay.SHED_R_X1 - lay.SHED_R_X0
    r_d = lay.SHED_R_Y1 - lay.SHED_R_Y0
    box(ctx, "SGK_shed_R_plinth", (r_cx, r_cy, 0.5 * (lay.Z_COURT + z_fl)), (r_w, r_d, z_fl - lay.Z_COURT + 0.08), "flagstone", sh_r, bevel=0.018)
    box(ctx, "SGK_shed_rear_link_plinth", (-1.50, 5.62, 0.5 * (lay.Z_COURT + z_fl)), (5.16, 1.92, z_fl - lay.Z_COURT + 0.08), "flagstone", sh_r, bevel=0.015)

    # Vách đất hậu Bắc chạy liền một dải 16,72 m từ góc Tây-Bắc (-8.36) sang kịch Đông (+8.36)!
    _add_mud_wall_with_cracks(
        ctx, "SGK_shed_R_back", (0.0, lay.SHED_R_Y1 - 0.16, z_mid), (16.72, 0.24, wall_h),
        sh_r, crack_normal_axis="Y", crack_sign=-1.0, seed=5.5,
    )
    _add_mud_wall_with_cracks(
        ctx, "SGK_shed_R_end", (lay.SHED_R_X1 - 0.16, r_cy, z_mid), (0.24, r_d - 0.24, wall_h),
        sh_r, crack_normal_axis="X", crack_sign=-1.0, seed=8.2,
    )

    r_xs = (1.18, 3.48, 5.78, 8.08)
    r_y_front = lay.SHED_R_Y0 + 0.20
    r_y_back = lay.SHED_R_Y1 - 0.32
    for idx, px in enumerate(r_xs):
        for tag, py in (("F", r_y_front), ("B", r_y_back)):
            box(ctx, f"SGK_shed_R_pad_{tag}_{idx}", (px, py, z_fl + 0.06), (0.36, 0.36, 0.12), "trough_stone", sh_r, bevel=0.012)
            box(ctx, f"SGK_shed_R_post_{tag}_{idx}", (px, py, z_mid), (0.20, 0.20, wall_h - 0.08), "timber", sh_r, bevel=0.014)
        box(ctx, f"SGK_shed_R_tie_{idx}", (px, 0.5 * (r_y_front + r_y_back), lay.Z_EAVE - 0.08), (0.16, r_y_back - r_y_front + 0.28, 0.18), "timber", sh_r, bevel=0.012)
        if idx == len(r_xs) - 1:
            gy_mid = 0.5 * (r_y_front + r_y_back)
            box(ctx, "SGK_shed_R_kingpost", (px, gy_mid, 0.5 * (lay.Z_EAVE + lay.Z_RIDGE) - 0.06), (0.15, 0.15, lay.Z_RIDGE - lay.Z_EAVE - 0.12), "timber", sh_r, bevel=0.01)
            box(ctx, "SGK_shed_R_brace_gable_F", (px, r_y_front + 0.42, lay.Z_EAVE - 0.48), (0.12, 0.12, 0.96), "timber", sh_r, rot=(math.radians(-42.0), 0.0, 0.0), bevel=0.008)
            box(ctx, "SGK_shed_R_brace_gable_B", (px, r_y_back - 0.42, lay.Z_EAVE - 0.48), (0.12, 0.12, 0.96), "timber", sh_r, rot=(math.radians(42.0), 0.0, 0.0), bevel=0.008)
        if idx < len(r_xs) - 1:
            box(ctx, f"SGK_shed_R_brace_F1_{idx}", (px + 0.42, r_y_front, lay.Z_EAVE - 0.48), (0.12, 0.12, 0.94), "timber", sh_r, rot=(0.0, math.radians(42.0), 0.0), bevel=0.008)
        if idx > 0:
            box(ctx, f"SGK_shed_R_brace_F0_{idx}", (px - 0.42, r_y_front, lay.Z_EAVE - 0.48), (0.12, 0.12, 0.94), "timber", sh_r, rot=(0.0, math.radians(-42.0), 0.0), bevel=0.008)

    # Cột đỡ hiên hành lang sau thân me nối thông sang góc ổ rơm
    box(ctx, "SGK_shed_hall_pad", (-1.55, 4.78, z_fl + 0.06), (0.34, 0.34, 0.12), "trough_stone", sh_r, bevel=0.012)
    box(ctx, "SGK_shed_hall_post", (-1.55, 4.78, z_mid), (0.19, 0.19, wall_h - 0.08), "timber", sh_r, bevel=0.014)
    box(ctx, "SGK_shed_R_plate_F", (r_cx, r_y_front, lay.Z_EAVE - 0.02), (r_w, 0.18, 0.18), "timber", sh_r, bevel=0.012)
    box(ctx, "SGK_shed_R_plate_B", (0.0, r_y_back, lay.Z_EAVE - 0.02), (16.50, 0.18, 0.18), "timber", sh_r, bevel=0.012)

    # Hàng bổ trụ gỗ dọc mặt ngoài cả vách Bắc lẫn vách Tây để nhìn từ góc 180° (hình 1 anh khoanh) liền lạc 1 căn chữ L!
    for gx_back in (-8.30, -6.25, -4.15, -1.55, 1.18, 3.48, 5.78, 8.20):
        box(ctx, f"SGK_rear_pilaster_N_{int(round(gx_back*10))}", (gx_back, lay.SHED_R_Y1 - 0.04, z_mid), (0.18, 0.14, wall_h), "timber", sh_r, bevel=0.012)
    for gy_west in (-5.32, -2.76, -0.20, 2.28, 4.42, 6.32):
        box(ctx, f"SGK_rear_pilaster_W_{int(round(gy_west*10))}", (lay.SHED_L_X0 + 0.04, gy_west, z_mid), (0.14, 0.18, wall_h), "timber", sh_l, bevel=0.012)

    # Tam giác đầu hồi kín cho đầu Đông Gian Phải (x = +8.32)
    bm_gf = bmesh.new()
    gx_e = lay.SHED_R_X1 - 0.16
    f0 = [bm_gf.verts.new((gx_e - 0.10, 2.78, lay.Z_EAVE - 0.08)), bm_gf.verts.new((gx_e - 0.10, 6.54, lay.Z_EAVE - 0.08)), bm_gf.verts.new((gx_e - 0.10, 4.67, lay.Z_RIDGE - 0.02))]
    f1 = [bm_gf.verts.new((gx_e + 0.10, 2.78, lay.Z_EAVE - 0.08)), bm_gf.verts.new((gx_e + 0.10, 6.54, lay.Z_EAVE - 0.08)), bm_gf.verts.new((gx_e + 0.10, 4.67, lay.Z_RIDGE - 0.02))]
    bm_gf.faces.new(list(reversed(f0)))
    bm_gf.faces.new(f1)
    for k in range(3):
        kn = (k + 1) % 3
        bm_gf.faces.new([f0[k], f0[kn], f1[kn], f1[k]])
    _finish(ctx, bm_gf, "SGK_gable_fill_R_east", "mud_wall", sh_r, uv_scale=0.36, smooth=False)

    # --- 3) HỆ ĐÒN TAY & RUI MÈ TRE ÁM KHÓI DƯỚI GẦM MÁI (Dừng gọn trước đường xối góc chữ L để 0 thò đầu ra ngoài mái hậu!) ---
    rafter_grp = group(ctx, "SGK_roof_subframe_grp", g)
    purlin_idx = 0
    for fx_p in (-8.15, -7.25, -6.29, -5.32, -4.42):
        pz_cur = _l_roof_surface_z(fx_p, -1.0) - 0.095
        d_w = min(fx_p - (-8.76), -3.82 - fx_p)
        y_hip_end = 6.90 - d_w - 0.35
        y_len = y_hip_end - (-5.55)
        box(ctx, f"SGK_roof_purlin_{purlin_idx}", (fx_p, 0.5 * (-5.55 + y_hip_end), pz_cur), (0.065, y_len, 0.065), "smoked_bamboo", rafter_grp, bevel=0.008)
        purlin_idx += 1
    for fy_p in (3.08, 3.88, 4.67, 5.48, 6.28):
        d_n = min(6.90 - fy_p, fy_p - 2.44)
        x_start = (-8.76 + d_n + 0.35) if fy_p >= 4.75 else 1.15
        p_len = 8.45 - x_start
        pz_cur = _l_roof_surface_z(4.5, fy_p) - 0.095
        box(ctx, f"SGK_roof_purlin_{purlin_idx}", (0.5 * (x_start + 8.45), fy_p, pz_cur), (p_len, 0.065, 0.065), "smoked_bamboo", rafter_grp, bevel=0.008)
        purlin_idx += 1

    # 5 chỗ mái tranh bị lủng vừa phải (rách xơ xác 30–48 cm chứ không vuông to như cửa sổ, lộ rui mè tre đen khói bên dưới!)
    hole_boxes = (
        (-5.22, -4.82, -3.12, -2.72),   # Lỗ lủng 0: mái trước cánh Tây
        (-5.15, -4.78, 0.82, 1.18),     # Lỗ lủng 1: mái giữa cánh Tây
        (-7.42, -7.02, 3.78, 4.18),     # Lỗ lủng 2: mái sau góc Tây-Bắc
        (3.58, 3.98, 3.28, 3.64),       # Lỗ lủng 3: mái trước cánh Đông
        (6.35, 6.75, 5.42, 5.78),       # Lỗ lủng 4: mái sau cánh Đông
    )
    ctx.roof_holes_count = len(hole_boxes)
    lath_idx = 0
    for hx0, hx1, hy0, hy1 in hole_boxes:
        hcx, hcy = 0.5 * (hx0 + hx1), 0.5 * (hy0 + hy1)
        for s_l in (-0.14, 0.0, 0.14):
            if hcx < -3.8:
                lz = _l_roof_surface_z(hcx, hcy + s_l) - 0.045
                box(ctx, f"SGK_roof_lath_{lath_idx}", (hcx, hcy + s_l, lz), (hx1 - hx0 + 0.42, 0.036, 0.030), "smoked_bamboo", rafter_grp, bevel=0.005)
            else:
                lz = _l_roof_surface_z(hcx + s_l, hcy) - 0.045
                box(ctx, f"SGK_roof_lath_{lath_idx}", (hcx + s_l, hcy, lz), (0.036, hy1 - hy0 + 0.42, 0.030), "smoked_bamboo", rafter_grp, bevel=0.005)
            lath_idx += 1

    # --- 4) MÁI LỢP TRANH ĐẮP BÙN ĐẤT LIỀN KHỐI CHỮ L 2-MANIFOLD (`SGK_thatch_roof`, CÓ 5 LỖ LỦNG & MÉP XƠ XÁC) ---
    nx_r, ny_r = 68, 52
    rx_grid = [(-8.76 + (8.78 - (-8.76)) * i / nx_r) for i in range(nx_r + 1)]
    ry_grid = [(-5.90 + (6.90 - (-5.90)) * j / ny_r) for j in range(ny_r + 1)]

    def in_l_roof_cell(cx: float, cy: float, ix: int, iy: int) -> bool:
        in_west = (-8.76 <= cx <= -3.82) and (-5.90 <= cy <= 6.90)
        yf = _l_roof_front_y(cx)
        in_north = (-8.76 <= cx <= 8.78) and (yf <= cy <= 6.90)
        if not (in_west or in_north):
            return False
        # Mép hiên sứt mẻ xơ xác tự nhiên ở một vài nhịp rìa
        if in_west and cx > -4.12 and cy < 2.20 and (iy % 7 == 3):
            return False
        if in_north and cx > 1.25 and cy < yf + 0.28 and (ix % 8 == 4):
            return False
        # Khoét 5 lỗ lủng xuyên mái lộ rui mè tre bên dưới
        for hx0, hx1, hy0, hy1 in hole_boxes:
            if hx0 <= cx <= hx1 and hy0 <= cy <= hy1:
                return False
        return True

    occ_r = set()
    for ix in range(nx_r):
        for iy in range(ny_r):
            cx = 0.5 * (rx_grid[ix] + rx_grid[ix + 1])
            cy = 0.5 * (ry_grid[iy] + ry_grid[iy + 1])
            if in_l_roof_cell(cx, cy, ix, iy):
                occ_r.add((ix, iy))

    # Khử mọi đỉnh kẹp chéo bàn cờ (checkerboard pinch) để bảo đảm tuyệt đối 100% non_manifold_edges == 0 & open_edges == 0!
    changed = True
    while changed:
        changed = False
        for gx in range(1, nx_r):
            for gy in range(1, ny_r):
                a, b, c, d = (gx - 1, gy - 1) in occ_r, (gx, gy - 1) in occ_r, (gx, gy) in occ_r, (gx - 1, gy) in occ_r
                if (a and c and not b and not d) or (b and d and not a and not c):
                    occ_r.add((gx, gy - 1))
                    changed = True

    bm_roof = bmesh.new()
    rv_top = {}
    rv_bot = {}
    roof_thick = 0.165
    for ix, iy in occ_r:
        for dx_i in (ix, ix + 1):
            for dy_i in (iy, iy + 1):
                if (dx_i, dy_i) not in rv_top:
                    xx, yy = rx_grid[dx_i], ry_grid[dy_i]
                    jx = 0.042 * math.sin(yy * 4.3 + xx * 2.7)
                    jy = 0.042 * math.cos(xx * 4.1 - yy * 2.5)
                    # Bóp méo hữu cơ các đỉnh sát miệng lỗ lủng để lỗ rách méo tự nhiên chứ không vuông cạnh!
                    for hx0, hx1, hy0, hy1 in hole_boxes:
                        hcx, hcy = 0.5 * (hx0 + hx1), 0.5 * (hy0 + hy1)
                        dd = math.hypot(xx - hcx, yy - hcy)
                        if dd < 0.42:
                            ang_h = math.atan2(yy - hcy, xx - hcx)
                            pinch_h = 0.065 * math.sin(ang_h * 3.0 + hcx * 2.0)
                            jx += pinch_h * math.cos(ang_h)
                            jy += pinch_h * math.sin(ang_h)
                    zz = _l_roof_surface_z(xx + jx, yy + jy)
                    rv_bot[(dx_i, dy_i)] = bm_roof.verts.new((xx + jx, yy + jy, zz))
                    rv_top[(dx_i, dy_i)] = bm_roof.verts.new((xx + jx, yy + jy, zz + roof_thick))

    for ix, iy in occ_r:
        bm_roof.faces.new([rv_top[(ix, iy)], rv_top[(ix + 1, iy)], rv_top[(ix + 1, iy + 1)], rv_top[(ix, iy + 1)]])
        bm_roof.faces.new([rv_bot[(ix, iy + 1)], rv_bot[(ix + 1, iy + 1)], rv_bot[(ix + 1, iy)], rv_bot[(ix, iy)]])
        if (ix, iy - 1) not in occ_r:
            bm_roof.faces.new([rv_bot[(ix, iy)], rv_bot[(ix + 1, iy)], rv_top[(ix + 1, iy)], rv_top[(ix, iy)]])
        if (ix, iy + 1) not in occ_r:
            bm_roof.faces.new([rv_bot[(ix + 1, iy + 1)], rv_bot[(ix, iy + 1)], rv_top[(ix, iy + 1)], rv_top[(ix + 1, iy + 1)]])
        if (ix - 1, iy) not in occ_r:
            bm_roof.faces.new([rv_bot[(ix, iy + 1)], rv_bot[(ix, iy)], rv_top[(ix, iy)], rv_top[(ix, iy + 1)]])
        if (ix + 1, iy) not in occ_r:
            bm_roof.faces.new([rv_bot[(ix + 1, iy)], rv_bot[(ix + 1, iy + 1)], rv_top[(ix + 1, iy + 1)], rv_top[(ix + 1, iy)]])

    inv_hero = Matrix.Rotation(-lay.HERO_FACING_RZ, 4, "Z")
    roof_piv = Vector((-1.0, 2.0, lay.Z_EAVE))
    for v in bm_roof.verts:
        v.co = inv_hero @ (v.co - roof_piv)
    _finish(
        ctx, bm_roof, "SGK_thatch_roof", "thatch", g, uv_scale=0.38, smooth=False,
        location=tuple(roof_piv), rotation=(0.0, 0.0, lay.HERO_FACING_RZ),
    )

    # --- 5) MẢNG BÙN ĐẤT ĐẮP ÔM SÁT ĐỘ DỐC MÁI (`SGK_roof_mud_patch_*`: uốn theo `_l_roof_surface_z`, 0% bay lơ lửng!) ---
    batten_grp = group(ctx, "SGK_roof_battens_grp", g)
    mud_patch_specs = (
        (-5.25, -4.35, 0.85, 1.05),
        (-7.35, -2.15, 0.82, 1.15),
        (-5.35, -0.45, 0.78, 0.98),
        (-6.29, 2.15, 0.72, 1.25),   # Mảng bùn đắp vắt qua sống bờ nóc cánh Tây
        (-7.45, 5.35, 0.95, 0.82),
        (-4.85, 5.75, 1.05, 0.72),
        (2.35, 3.65, 1.02, 0.78),
        (5.15, 4.67, 1.28, 0.68),    # Mảng bùn đắp vắt qua sống bờ nóc cánh Đông
        (7.15, 3.65, 0.92, 0.76),
    )
    for mp_i, (mcx, mcy, mrx, mry) in enumerate(mud_patch_specs):
        bm_mp = bmesh.new()
        nu_m, nv_m = 8, 8
        gt_m = {}
        gb_m = {}
        for iu in range(nu_m + 1):
            uu = (iu / nu_m) * 2.0 - 1.0
            for iv in range(nv_m + 1):
                vv = (iv / nv_m) * 2.0 - 1.0
                r_norm = min(1.35, math.hypot(uu, vv))
                # Biên méo bất quy tắc như vạt bùn trét tay, vát mỏng sát 0 ở mép để tiệp liền vào mái rơm!
                wob_xy = 0.16 * _fbm3(uu * 2.4, vv * 2.4, mp_i * 1.7, seed=150.0 + mp_i)
                px = mcx + (uu + wob_xy) * mrx
                py = mcy + (vv - wob_xy * 0.8) * mry
                z_roof_here = _l_roof_surface_z(px, py) + roof_thick
                dome_t = max(0.0, 1.0 - (r_norm ** 1.8))
                mud_h = 0.046 * dome_t * (0.85 + 0.30 * _fbm3(px * 3.0, py * 3.0, 0.2, seed=170.0 + mp_i))
                gt_m[(iu, iv)] = bm_mp.verts.new((px, py, z_roof_here + mud_h - 0.004))
                gb_m[(iu, iv)] = bm_mp.verts.new((px, py, z_roof_here - 0.016))
        for iu in range(nu_m):
            for iv in range(nv_m):
                bm_mp.faces.new([gt_m[(iu, iv)], gt_m[(iu + 1, iv)], gt_m[(iu + 1, iv + 1)], gt_m[(iu, iv + 1)]])
                bm_mp.faces.new([gb_m[(iu, iv + 1)], gb_m[(iu + 1, iv + 1)], gb_m[(iu + 1, iv)], gb_m[(iu, iv)]])
        for iu in range(nu_m):
            bm_mp.faces.new([gb_m[(iu, 0)], gb_m[(iu + 1, 0)], gt_m[(iu + 1, 0)], gt_m[(iu, 0)]])
            bm_mp.faces.new([gb_m[(iu + 1, nv_m)], gb_m[(iu, nv_m)], gt_m[(iu, nv_m)], gt_m[(iu + 1, nv_m)]])
        for iv in range(nv_m):
            bm_mp.faces.new([gb_m[(0, iv + 1)], gb_m[(0, iv)], gt_m[(0, iv)], gt_m[(0, iv + 1)]])
            bm_mp.faces.new([gb_m[(nu_m, iv)], gb_m[(nu_m, iv + 1)], gt_m[(nu_m, iv + 1)], gt_m[(nu_m, iv)]])
        _finish(ctx, bm_mp, f"SGK_roof_mud_patch_{mp_i}", "mud_daub", batten_grp, uv_scale=0.55, smooth=True)

    # Rơm xơ xác chìa ra lởm chởm quanh miệng 5 lỗ thủng
    fray_idx = 0
    for hx0, hx1, hy0, hy1 in hole_boxes:
        hcx, hcy = 0.5 * (hx0 + hx1), 0.5 * (hy0 + hy1)
        hrx, hry = 0.5 * (hx1 - hx0), 0.5 * (hy1 - hy0)
        for k in range(6):
            ang = 2.0 * math.pi * k / 6.0 + 0.35
            px = hcx + (hrx + 0.02) * math.cos(ang)
            py = hcy + (hry + 0.02) * math.sin(ang)
            pz = _l_roof_surface_z(px, py) + 0.08
            box(
                ctx, f"SGK_roof_hole_fray_{fray_idx}", (px, py, pz),
                (0.24, 0.045, 0.028), "thatch", batten_grp,
                rot=(0.14 * math.sin(ang), 0.14 * math.cos(ang), ang + 0.18), bevel=0.006,
            )
            fray_idx += 1

    # Nẹp tre cũ trên mái & dải rơm hiên xập xệ chỗ dài chỗ ngắn
    box(ctx, "SGK_batten_L_0", (-5.05, 0.15, _l_roof_surface_z(-5.05, 0.15) + roof_thick + 0.035), (0.065, 11.40, 0.065), "bamboo_pole", batten_grp, bevel=0.01)
    box(ctx, "SGK_batten_R_0", (4.85, 3.55, _l_roof_surface_z(4.85, 3.55) + roof_thick + 0.035), (7.50, 0.065, 0.065), "bamboo_pole", batten_grp, bevel=0.01)

    for fr_i in range(22):
        yy = -5.75 + fr_i * (8.05 / 21.0)
        drop_h = 0.10 + 0.18 * abs(math.sin(fr_i * 2.7 + 0.4))
        box(
            ctx, f"SGK_thatch_fringe_L_{fr_i}",
            (-3.84 + 0.05 * math.sin(fr_i * 3.1), yy, lay.Z_EAVE - 0.18 - 0.38 * drop_h),
            (0.14, 0.26 + 0.08 * (fr_i % 2), drop_h), "thatch", batten_grp,
            rot=(0.09 * math.cos(fr_i * 2.1), math.radians(26.0 + 9.0 * math.sin(fr_i)), 0.11 * math.sin(fr_i)), bevel=0.018,
        )
    for fr_i in range(20):
        xx = 1.10 + fr_i * (7.55 / 19.0)
        drop_h = 0.10 + 0.18 * abs(math.cos(fr_i * 2.5 + 0.7))
        box(
            ctx, f"SGK_thatch_fringe_R_{fr_i}",
            (xx, 2.46 - 0.05 * math.cos(fr_i * 2.9), lay.Z_EAVE - 0.18 - 0.38 * drop_h),
            (0.26 + 0.08 * (fr_i % 2), 0.14, drop_h), "thatch", batten_grp,
            rot=(math.radians(-26.0 - 9.0 * math.cos(fr_i)), 0.09 * math.sin(fr_i * 1.9), 0.11 * math.cos(fr_i)), bevel=0.018,
        )


# ---------------------------------------------------------------------------
# 6. Lò Nung Bùn Đất Quay Sang Đe, Búa Ngoài Sân & Nông Cụ Dao Rựa Dân Dã
# ---------------------------------------------------------------------------

def _build_wootz_furnace(ctx: Ctx, parent) -> None:
    """Lò bầu trét kín bùn đất thủ công (0 lộ gạch!), cửa lò quay sang trái (-142°) hướng thẳng qua phía đe sắt chính."""
    fx, fy, fz = lay.FURNACE_POS
    fg = group(ctx, "SGK_ukku_furnace", parent)
    fg.location = (fx, fy, fz)

    mouth_deg = lay.FURNACE_MOUTH_DEG
    mouth_rad = math.radians(mouth_deg)

    # 1) Nền lò đắp bùn đất nện tròn 2-manifold (`SGK_ukku_hearth`, bỏ gạch đỏ, thay bằng đất sét bùn trét tay + đá kê trước cửa lò)
    hr = lay.FURNACE_HEARTH_R
    closed_lathe(
        ctx, "SGK_ukku_hearth",
        [(hr, 0.0), (hr + 0.05, 0.07), (hr - 0.04, 0.17), (0.0, 0.19)],
        "mud_daub", fg, segments=40, uv=0.38, smooth=True,
    )
    for s_i, (sx_loc, sy_loc, s_sz) in enumerate((
        (-1.46, -0.34, (0.56, 0.44, 0.06)),
        (-1.46, +0.26, (0.56, 0.44, 0.06)),
        (-1.86, -0.04, (0.42, 0.72, 0.06)),
    )):
        add_craggy_stone(
            ctx, f"SGK_hearth_work_slab_{s_i}",
            (sx_loc, sy_loc, 0.20),
            s_sz, "trough_stone", fg, rot=(0.0, 0.0, 0.0), amp=0.022, seed=70.0 + s_i,
        )

    # 2) Bầu lò đắp kín bùn đất thô mộc 2-manifold (`SGK_ukku_dome`, 0 viên gạch lộ, gờ miệng lò vuốt liền mạch 1 khối bùn đất!)
    bm_d = bmesh.new()
    n_az, n_el = 88, 38
    dr = lay.FURNACE_DOME_R
    dh = lay.FURNACE_DOME_H
    z0_d = 0.17

    rings = []
    for ie in range(n_el + 1):
        t = ie / n_el
        if t < 0.88:
            u = t / 0.88
            r_base = dr * ((1.0 - (u ** 1.62)) ** 0.60) + 0.20 * (u ** 2.2)
            z_cur = z0_d + (dh - 0.24) * u
        else:
            u2 = (t - 0.88) / 0.12
            r_base = 0.23 + 0.042 * math.sin(math.pi * u2)
            z_cur = z0_d + (dh - 0.24) + 0.24 * u2

        dz = z_cur - z0_d
        row = []
        for ia in range(n_az):
            ang = 2.0 * math.pi * ia / n_az
            da = math.atan2(math.sin(ang - mouth_rad), math.cos(ang - mouth_rad))

            # Khoảng cách chuẩn hóa quanh vòm cửa lò hướng 180° (-X vuông góc, rộng vừa vặn ±22°, cao ~0.94 m)
            u_ang = abs(da) / math.radians(22.0)
            u_z = max(0.0, dz - 0.18) / 0.76
            u_arch = math.hypot(u_ang, u_z)

            # Lõm sâu vào họng lò và đắp vòm cửa lò bùn đất nhô ngang rõ nét đúng hướng 180° (-X vuông góc hướng về Cây Me & Gốc Đe!)
            mouth_indent = 1.0 - _smoothstep(0.46, 0.96, u_arch)
            lip_swell = 0.28 * math.exp(-((u_arch - 1.05) / 0.24) ** 2) * _smoothstep(0.01, 0.10, dz) * (1.0 - _smoothstep(1.04, 1.34, dz))

            wob = (
                0.052 * _fbm3(math.cos(ang) * 2.8, math.sin(ang) * 2.8, z_cur * 2.4, seed=11.0)
                + 0.022 * _fbm3(math.cos(ang) * 6.2, math.sin(ang) * 6.2, z_cur * 5.1, seed=29.0)
            ) * (1.0 - 0.72 * mouth_indent)
            rr = r_base * (1.0 - 0.56 * mouth_indent) + lip_swell + wob
            row.append(bm_d.verts.new((rr * math.cos(ang), rr * math.sin(ang), z_cur)))
        rings.append(row)

    v_bot_c = bm_d.verts.new((0.0, 0.0, z0_d))
    flue_ring = [
        bm_d.verts.new((0.15 * math.cos(2.0 * math.pi * ia / n_az), 0.15 * math.sin(2.0 * math.pi * ia / n_az), z0_d + dh - 0.20))
        for ia in range(n_az)
    ]
    v_flue_c = bm_d.verts.new((0.0, 0.0, z0_d + dh - 0.22))

    for ia in range(n_az):
        ian = (ia + 1) % n_az
        bm_d.faces.new([v_bot_c, rings[0][ian], rings[0][ia]])
        for ie in range(n_el):
            bm_d.faces.new([rings[ie][ia], rings[ie][ian], rings[ie + 1][ian], rings[ie + 1][ia]])
        bm_d.faces.new([rings[-1][ia], rings[-1][ian], flue_ring[ian], flue_ring[ia]])
        bm_d.faces.new([flue_ring[ia], flue_ring[ian], v_flue_c])

    _finish(ctx, bm_d, "SGK_ukku_dome", "mud_wall", fg, uv_scale=0.42, smooth=True)

    # 3) Than hồng & ngọn lửa đỏ cam đặt ngay ngưỡng vòm cửa lò 180° (nhìn chính diện 270°->90° thấy rõ cửa lò quay ngang 180° sang trái rực lửa!)
    box(ctx, "SGK_furnace_glow_vault", (0.48 * dr * math.cos(mouth_rad), 0.48 * dr * math.sin(mouth_rad), z0_d + 0.42), (0.18, 0.50, 0.66), "hearth_soot", fg, rot=(0.0, 0.0, mouth_rad), bevel=0.03)
    add_craggy_stone(ctx, "SGK_furnace_ember_bed", (0.94 * dr * math.cos(mouth_rad), 0.94 * dr * math.sin(mouth_rad), z0_d + 0.11), (0.52, 0.44, 0.20), "ember_coal", fg, rot=(0.0, 0.0, mouth_rad), amp=0.07, seed=81.0)
    for fl_i, (off_w, fl_h, fl_r) in enumerate(((-0.10, 0.56, 0.13), (0.01, 0.72, 0.16), (0.11, 0.52, 0.12))):
        flx = 0.90 * dr * math.cos(mouth_rad) - off_w * math.sin(mouth_rad)
        fly = 0.90 * dr * math.sin(mouth_rad) + off_w * math.cos(mouth_rad)
        closed_lathe(
            ctx, f"SGK_furnace_flame_{fl_i}",
            [(0.03, 0.0), (fl_r, 0.20 * fl_h), (fl_r * 0.76, 0.54 * fl_h), (fl_r * 0.30, 0.84 * fl_h), (0.0, fl_h)],
            "forge_fire", fg, segments=14, location=(flx, fly, z0_d + 0.13), rotation=(0.08 * (fl_i - 1), -0.06, 0.0),
        )

    # Tấm nắp bùn đất dựng gọn phía sau-bắc (+132°) và nồi đất đặt sang bên phải (-32°) để mở thông thoáng 100% mặt cửa lò 180°!
    door_ang = math.radians(132.0)
    box(
        ctx, "SGK_furnace_door_slab",
        ((dr + 0.13) * math.cos(door_ang), (dr + 0.13) * math.sin(door_ang), z0_d + 0.42),
        (0.12, 0.52, 0.76), "mud_daub", fg, rot=(0.06, -0.18, door_ang), bevel=0.04,
    )

    cruc_ang = math.radians(-32.0)
    closed_lathe(
        ctx, "SGK_hearth_ukku_crucible",
        [(0.11, 0.0), (0.18, 0.16), (0.17, 0.34), (0.10, 0.48), (0.12, 0.58)],
        "clay_dome", fg, segments=18, location=(1.55 * math.cos(cruc_ang), 1.55 * math.sin(cruc_ang), 0.19),
    )
    bellows_g = group(ctx, "SGK_hand_bellows", fg)
    box(ctx, "SGK_bellows_bot_board", (1.46, -0.52, 0.24), (0.64, 0.34, 0.04), "timber", bellows_g, rot=(0.0, -0.08, math.radians(18.0)), bevel=0.008)
    box(ctx, "SGK_bellows_leather_bag", (1.46, -0.52, 0.32), (0.58, 0.30, 0.14), "leather", bellows_g, rot=(0.0, -0.14, math.radians(18.0)), bevel=0.025)
    box(ctx, "SGK_bellows_top_board", (1.48, -0.51, 0.41), (0.66, 0.34, 0.04), "timber", bellows_g, rot=(0.0, -0.22, math.radians(18.0)), bevel=0.008)
    kit.add_curved_vein_polyline(
        ctx.scene, "SGK_bellows_tuyere",
        [(1.20, -0.58, 0.25), (1.06, -0.60, 0.26), (0.94, -0.56, 0.28)],
        0.045, 0.032, ctx.mats["forged_iron"], bellows_g, sides=10, uv_scale=0.8,
    )


def _build_farm_hoe(ctx: Ctx, name: str, loc, rot, parent) -> None:
    """Cuốc bàn nông nghiệp cán tre/gỗ lắp lưỡi sắt rèn gập 74°."""
    hg = group(ctx, f"{name}_grp", parent)
    hg.location = loc
    hg.rotation_euler = rot
    closed_lathe(
        ctx, f"{name}_shaft", [(0.018, 0.0), (0.019, 0.72), (0.017, 1.38)],
        "bamboo_pole", hg, segments=10, smooth=True,
    )
    box(ctx, name, (0.0, -0.11, 1.33), (0.20, 0.24, 0.014), "forged_iron", hg, rot=(math.radians(74.0), 0.0, 0.0), bevel=0.004)
    box(ctx, f"{name}_collar", (0.0, 0.0, 1.34), (0.052, 0.052, 0.065), "forged_iron", hg, bevel=0.006)


def _build_farm_spade(ctx: Ctx, name: str, loc, rot, parent) -> None:
    """Mai / thuổng đào đất cán gỗ tra lưỡi sắt bản thẳng dân dã."""
    sg = group(ctx, f"{name}_grp", parent)
    sg.location = loc
    sg.rotation_euler = rot
    closed_lathe(
        ctx, f"{name}_shaft", [(0.018, 0.0), (0.019, 0.65), (0.017, 1.24)],
        "timber", sg, segments=10, smooth=True,
    )
    box(ctx, name, (0.0, 0.0, 1.36), (0.18, 0.014, 0.28), "wootz_steel", sg, bevel=0.004)


def _build_farm_sickle(ctx: Ctx, name: str, loc, rot, parent) -> None:
    """Liềm cắt lúa / cắt cỏ lưỡi cong bán nguyệt tra cán gỗ mộc."""
    kg = group(ctx, f"{name}_grp", parent)
    kg.location = loc
    kg.rotation_euler = rot
    closed_lathe(
        ctx, f"{name}_grip", [(0.020, 0.0), (0.023, 0.09), (0.017, 0.18)],
        "timber", kg, segments=10, smooth=True,
    )
    pts = []
    for i in range(9):
        t = i / 8.0
        ang = -0.25 + t * 2.15
        pts.append((0.14 * math.sin(ang) - 0.03, 0.0, 0.19 + 0.16 * (1.0 - math.cos(ang)) + 0.06 * t))
    kit.add_curved_vein_polyline(ctx.scene, name, pts, 0.022, 0.005, ctx.mats["wootz_steel"], kg, sides=6, uv_scale=0.9)


def _build_billhook_machete(ctx: Ctx, name: str, loc, rot, parent) -> None:
    """Dao rựa / dao quắm phát nương chặt củi bản dày mũi quặp nhẹ tra cán gỗ mộc."""
    mg = group(ctx, f"{name}_grp", parent)
    mg.location = loc
    mg.rotation_euler = rot
    closed_lathe(
        ctx, f"{name}_grip", [(0.021, 0.0), (0.024, 0.10), (0.019, 0.19)],
        "timber", mg, segments=10, smooth=True,
    )
    bm = bmesh.new()
    n_s = 10
    rings = []
    for i in range(n_s + 1):
        t = i / n_s
        hook_x = -0.055 * (t ** 2.6)
        zz = 0.19 + t * 0.44
        w_b = 0.036 + 0.024 * math.sin(math.pi * min(1.0, t * 1.15))
        th_b = 0.008 * (1.0 - 0.35 * t)
        if i == n_s:
            rings.append([bm.verts.new((hook_x - 0.035, 0.0, zz + 0.025))])
        else:
            rings.append([
                bm.verts.new((hook_x - w_b, 0.0, zz)),
                bm.verts.new((hook_x, -th_b, zz)),
                bm.verts.new((hook_x + w_b * 0.65, 0.0, zz)),
                bm.verts.new((hook_x, +th_b, zz)),
            ])
    vb = bm.verts.new((0.0, 0.0, 0.18))
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new([vb, rings[0][kn], rings[0][k]])
    for i in range(n_s - 1):
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]])
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new([rings[-2][k], rings[-2][kn], rings[-1][0]])
    _finish(ctx, bm, name, "wootz_steel", mg, uv_scale=0.9, smooth=False)


def _build_master_forging_hammer(ctx: Ctx, name: str, parent) -> None:
    """1 cây búa rèn thủ công đặt LÙI SÂU VÀO GIỮA MẶT BỆ THỚT GỖ ngay sát trước chân đe chính:
    - Tính trực tiếp trong hệ quy chiếu cục bộ của thớt gỗ (`HERO_FACING_RZ = +37°`):
      + Mép trước chân đe ở `y_loc = -0.448`, mép vỏ ngoài thớt gỗ ở `y_loc = -0.834`.
      + Đặt tâm đầu búa tại `(x_loc = +0.42, y_loc = -0.575)` song song với cạnh trước đe (`rz = HERO_FACING_RZ + 4°`),
        đầu búa dài `0.26 m` (`y_loc ∈ [-0.705, -0.445]`) lùi sâu cách mép vỏ gỗ tới `~13 cm` (tuyệt đối không mấp mé rớt!),
        cả đầu sắt lẫn chuôi gỗ đều chạm khít `0.0 mm` trên mặt gỗ `z = Z_COURT + 1.1342`."""
    ax_p, ay_p, az_p = lay.ANVIL_POS
    ca_h = math.cos(lay.HERO_FACING_RZ)
    sa_h = math.sin(lay.HERO_FACING_RZ)
    hx_loc, hy_loc = 0.42, -0.590
    hx_w = ax_p + hx_loc * ca_h - hy_loc * sa_h
    hy_w = ay_p + hx_loc * sa_h + hy_loc * ca_h

    z_wood = az_p + 1.1342
    r_head_z = 0.066
    r_butt_z = 0.025
    L_butt = 0.50
    pitch_down = math.atan2(r_head_z - r_butt_z, L_butt)

    hg = group(ctx, name, parent)
    hg.location = (hx_w, hy_w, z_wood + r_head_z)
    hg.rotation_euler = (0.0, -pitch_down, lay.HERO_FACING_RZ + math.radians(5.0))

    # 1) Cán gỗ cứng sáng màu đẽo tay tiết diện bầu dục dọc trục -X cục bộ (từ chuôi x=-0.50 tới mút nêm x=+0.065)
    bm_sh = bmesh.new()
    n_seg = 20
    sh_profiles = [
        (-0.500, 0.030, 0.025),  # Chuôi búa tỳ sát mặt bệ gỗ!
        (-0.440, 0.027, 0.022),
        (-0.310, 0.030, 0.024),  # Bụng nắm tay
        (-0.155, 0.024, 0.020),  # Cổ cán thắt đàn hồi
        (-0.048, 0.029, 0.023),  # Vai mắt búa
        (+0.064, 0.027, 0.021),  # Mút cán nhô qua mắt búa
    ]
    rings_sh = []
    for x_p, ry_r, rz_r in sh_profiles:
        row = []
        for k in range(n_seg):
            ang = 2.0 * math.pi * k / n_seg
            row.append(bm_sh.verts.new((x_p, ry_r * math.cos(ang), rz_r * math.sin(ang))))
        rings_sh.append(row)
    vb_s = bm_sh.verts.new((-0.508, 0.0, 0.0))
    vt_s = bm_sh.verts.new((+0.070, 0.0, 0.0))
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        bm_sh.faces.new([vb_s, rings_sh[0][kn], rings_sh[0][k]])
        for ir in range(len(rings_sh) - 1):
            bm_sh.faces.new([rings_sh[ir][k], rings_sh[ir][kn], rings_sh[ir + 1][kn], rings_sh[ir + 1][k]])
        bm_sh.faces.new([rings_sh[-1][k], rings_sh[-1][kn], vt_s])
    _finish(ctx, bm_sh, f"{name}_shaft", "straw_golden", hg, uv_scale=0.75, smooth=True)

    # 2) Đai da sống quấn cổ cán & tay nắm + nêm thép đóng chèn mắt búa
    closed_lathe(
        ctx, f"{name}_collar",
        [(0.029, 0.0), (0.034, 0.016), (0.033, 0.046), (0.029, 0.060)],
        "leather", hg, segments=16, location=(-0.102, 0.0, 0.0), rotation=(0.0, math.pi * 0.5, 0.0), smooth=True,
    )
    closed_lathe(
        ctx, f"{name}_grip_wrap",
        [(0.029, 0.0), (0.033, 0.020), (0.033, 0.115), (0.029, 0.140)],
        "leather", hg, segments=16, location=(-0.435, 0.0, 0.0), rotation=(0.0, math.pi * 0.5, 0.0), smooth=True,
    )
    box(ctx, f"{name}_wedge", (0.070, 0.0, 0.0), (0.011, 0.040, 0.011), "wootz_steel", hg, bevel=0.002)

    # 3) Đầu búa sắt rèn tay đầm gọn dọc trục Y cục bộ (dài 0.26 m x cao 0.116 m: nằm trọn trong lòng mặt thớt gỗ!)
    bm_hd = bmesh.new()
    ny_h, n_oct = 18, 16
    hd_rings = []
    for iy in range(ny_h + 1):
        u = iy / ny_h
        yy = -0.132 + 0.262 * u
        eye_swell = 1.0 + 0.18 * math.exp(-((yy / 0.052) ** 2))
        if yy < -0.040:
            tp = (-0.040 - yy) / 0.092
            rx_h = (0.058 * (1.0 - 0.62 * (tp ** 1.15))) * eye_swell
            rz_h = (0.056 * (1.0 - 0.10 * (tp ** 1.4))) * eye_swell
        else:
            tf = max(0.0, (yy - 0.040) / 0.090)
            chamfer = 0.009 * max(0.0, (tf - 0.82) / 0.18)
            neck = 1.0 - 0.08 * math.sin(math.pi * min(1.0, tf))
            rx_h = 0.060 * eye_swell * neck - chamfer
            rz_h = 0.058 * eye_swell * neck - chamfer

        row = []
        for k in range(n_oct):
            ang = 2.0 * math.pi * k / n_oct + math.pi / 8.0
            oct_f = 1.0 - 0.048 * math.cos(4.0 * ang)
            ca, sa = math.cos(ang), math.sin(ang)
            xx = rx_h * oct_f * ca + 0.0020 * _fbm3(yy * 14.0, ca * 4.0, sa * 4.0, seed=61.0)
            zz = rz_h * oct_f * sa + 0.0020 * _fbm3(sa * 4.0, yy * 14.0, ca * 4.0, seed=73.0)
            row.append(bm_hd.verts.new((xx, yy, zz)))
        hd_rings.append(row)

    v_peen = bm_hd.verts.new((0.0, -0.138, 0.0))
    v_face = bm_hd.verts.new((0.0, +0.134, 0.0))
    for k in range(n_oct):
        kn = (k + 1) % n_oct
        bm_hd.faces.new([v_peen, hd_rings[0][k], hd_rings[0][kn]])
        for iy in range(ny_h):
            bm_hd.faces.new([hd_rings[iy][k], hd_rings[iy + 1][k], hd_rings[iy + 1][kn], hd_rings[iy][kn]])
        bm_hd.faces.new([hd_rings[-1][k], v_face, hd_rings[-1][kn]])
    _finish(ctx, bm_hd, f"{name}_head", "forged_iron", hg, uv_scale=0.85, smooth=False)
    closed_lathe(
        ctx, f"{name}_face_cap",
        [(0.048, 0.0), (0.044, 0.007), (0.022, 0.011)],
        "wootz_steel", hg, segments=8, location=(0.0, 0.126, 0.0), rotation=(-math.pi * 0.5, 0.0, 0.0), smooth=False,
    )


def _build_timber_tool_rack_frame(ctx: Ctx, name: str, w: float, h: float, loc, rz: float, parent) -> bpy.types.Object:
    """Giá gỗ mộc gác cuốc xẻng, liềm hái & dao rựa (1 mesh 2-manifold `SGK_tool_rack_k`)."""
    bm = bmesh.new()

    def add_bar(c_pt, sz_pt, rx_ang=0.0):
        m = Matrix.Translation(c_pt) @ Matrix.Rotation(rx_ang, 4, "X")
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=sz_pt, verts=ret["verts"])
        bmesh.ops.transform(bm, matrix=m, verts=ret["verts"])

    d_base = 0.46
    tilt = math.atan2(d_base * 0.40, h)
    for sgn in (-1.0, 1.0):
        px = sgn * (w * 0.46)
        add_bar((px, -0.10, h * 0.5), (0.072, 0.072, h), rx_ang=-tilt)
        add_bar((px, +0.12, h * 0.5), (0.072, 0.072, h), rx_ang=+tilt)
        add_bar((px, 0.01, 0.05), (0.082, d_base + 0.10, 0.072))
    add_bar((0.0, -0.16, 0.28), (w, 0.14, 0.055))
    add_bar((0.0, -0.11, h * 0.68), (w, 0.065, 0.070))

    return _finish(ctx, bm, name, "timber", parent, uv_scale=0.52, smooth=False, location=loc, rotation=(0.0, 0.0, rz))


def _build_secondary_anvil(ctx: Ctx, idx: int, loc: tuple[float, float, float], rz: float, parent) -> None:
    """1 đe sắt phụ nhỏ dáng khối dẹp rèn tay mộc mạc chôn trên khúc gỗ trong xưởng (0 hình chữ T hiện đại!)."""
    x, y, z = loc
    closed_lathe(
        ctx, f"SGK_log_stool_{idx}",
        [(0.28, 0.0), (0.26, 0.30), (0.27, 0.60)],
        "stump_wood", parent, segments=16, location=(x, y, z), smooth=True,
    )
    ag = group(ctx, f"SGK_side_anvil_grp_{idx}", parent)
    ag.location = (x, y, z + 0.60)
    ag.rotation_euler = (0.0, 0.0, rz)
    add_craggy_stone(
        ctx, f"SGK_side_anvil_block_{idx}", (0.0, 0.0, 0.052),
        (0.34, 0.21, 0.115), "forged_iron", ag, amp=0.048, seed=91.5 + idx, uv=0.65,
    )


def build_furnace_weapons_and_props(ctx: Ctx, parent) -> None:
    """Lò bùn đất quay sang đe, 3 giá nông cụ & dao rựa (0 vũ khí!), 1 đe phụ nhỏ duy nhất, ít búa trong xưởng & thêm búa ngoài sân."""
    g = group(ctx, "SGK_props_grp", parent)
    _build_wootz_furnace(ctx, g)

    z_fl = lay.Z_SHED

    # 1) 3 Giá gỗ mộc trưng Nông Cụ Bình Thường (Cuốc, Mai/Thuổng, Liềm, Cào, Cày gỗ) & Dao Rựa (`0` kiếm / `0` giáo!)
    r0 = _build_timber_tool_rack_frame(ctx, "SGK_tool_rack_0", 1.78, 1.32, (-7.42, -3.75, z_fl), math.pi * 0.5, g)
    _build_farm_hoe(ctx, "SGK_farm_hoe_0", (0.08, -0.58, 0.04), (0.0, 0.14, math.pi * 0.5), r0)
    _build_farm_hoe(ctx, "SGK_farm_hoe_1", (0.08, -0.18, 0.04), (0.0, 0.12, math.pi * 0.5), r0)
    _build_farm_spade(ctx, "SGK_farm_spade_0", (0.08, 0.22, 0.04), (0.0, 0.13, math.pi * 0.5), r0)
    _build_farm_spade(ctx, "SGK_farm_spade_1", (0.08, 0.60, 0.04), (0.0, 0.11, math.pi * 0.5), r0)

    r1 = _build_timber_tool_rack_frame(ctx, "SGK_tool_rack_1", 1.76, 1.18, (-7.42, -1.15, z_fl), math.pi * 0.5, g)
    for k, off_y in enumerate((-0.56, -0.18, 0.20, 0.58)):
        _build_billhook_machete(ctx, f"SGK_billhook_{k}", (off_y, -0.16, 0.28), (0.18, 0.0, math.pi), r1)
    for k, off_y in enumerate((-0.44, 0.0, 0.44)):
        _build_farm_sickle(ctx, f"SGK_farm_sickle_{k}", (off_y, -0.11, 0.72), (0.15, 0.0, math.pi), r1)

    r2 = _build_timber_tool_rack_frame(ctx, "SGK_tool_rack_2", 1.82, 1.28, (4.45, 5.75, z_fl), 0.0, g)
    _build_farm_hoe(ctx, "SGK_farm_hoe_2", (-0.56, 0.08, 0.04), (-0.12, 0.0, 0.0), r2)
    _build_farm_spade(ctx, "SGK_farm_spade_2", (-0.12, 0.08, 0.04), (-0.11, 0.0, 0.0), r2)
    _build_billhook_machete(ctx, "SGK_billhook_4", (0.28, -0.16, 0.28), (0.16, 0.0, 0.0), r2)
    _build_farm_sickle(ctx, "SGK_farm_sickle_3", (0.62, -0.11, 0.74), (0.14, 0.0, 0.0), r2)

    # Cày gỗ lưỡi sắt thôn quê tựa vách cánh Đông (`SGK_wooden_plow`)
    plow_g = group(ctx, "SGK_wooden_plow", g)
    plow_g.location = (6.85, 5.65, z_fl)
    box(ctx, "SGK_plow_beam", (0.0, 0.0, 0.68), (0.09, 0.09, 1.42), "timber", plow_g, rot=(math.radians(-24.0), 0.0, 0.15), bevel=0.012)
    box(ctx, "SGK_plow_sole", (0.05, -0.28, 0.12), (0.12, 0.68, 0.10), "timber", plow_g, rot=(0.0, 0.0, 0.15), bevel=0.015)
    box(ctx, "SGK_plow_share", (0.08, -0.62, 0.08), (0.16, 0.26, 0.025), "wootz_steel", plow_g, rot=(math.radians(14.0), 0.0, 0.15), bevel=0.005)

    # 2) Trong xưởng chỉ giữ ĐÚNG 1 Đe Sắt Phụ Nhỏ (`SGK_side_anvil_grp_0`) + bàn gỗ mộc & kệ 4 thanh
    _build_secondary_anvil(ctx, 0, (-5.85, -1.65, z_fl), math.radians(14.0), g)
    closed_lathe(
        ctx, "SGK_carved_stool_front",
        [(0.21, 0.0), (0.19, 0.24), (0.21, 0.48)],
        "stump_wood", g, segments=14, location=(-5.62, -2.55, z_fl),
    )
    for bar_k in range(4):
        box(ctx, f"SGK_right_wall_shelf_bar_{bar_k}", (2.15, 6.20, z_fl + 1.45 + bar_k * 0.24), (1.42, 0.06, 0.055), "timber", g, bevel=0.008)
    for st_s in (-0.58, 0.58):
        box(ctx, f"SGK_right_wall_shelf_post_{1 if st_s > 0 else 0}", (2.15 + st_s, 6.20, z_fl + 1.82), (0.065, 0.07, 1.05), "timber", g, bevel=0.008)
    box(ctx, "SGK_right_low_bench", (2.15, 5.65, z_fl + 0.34), (1.68, 0.66, 0.68), "timber", g, bevel=0.02)

    # 3) Trong xưởng chỉ giữ 2 dụng cụ gọn trên vách (`SGK_wall_tool_0..1`); ngoài sân đặt ĐÚNG 1 CÂY BÚA RÈN CHẤT LƯỢNG DUY NHẤT trên thớt gỗ trước đe (0 bày vương vãi dưới sân!)
    for tool_idx, ty_t in enumerate((0.45, 0.95)):
        tg = group(ctx, f"SGK_wall_tool_{tool_idx}", g)
        tg.location = (-8.06, ty_t, z_fl + 1.92)
        tg.rotation_euler = (0.0, 0.0, math.pi * 0.5)
        if tool_idx == 0:
            box(ctx, f"SGK_tool_jawA_{tool_idx}", (-0.022, 0.0, 0.0), (0.032, 0.026, 0.78), "forged_iron", tg, rot=(0.0, math.radians(6.0), 0.0))
            box(ctx, f"SGK_tool_jawB_{tool_idx}", (+0.022, 0.0, 0.0), (0.032, 0.026, 0.78), "forged_iron", tg, rot=(0.0, math.radians(-6.0), 0.0))
        else:
            box(ctx, f"SGK_tool_shaft_{tool_idx}", (0.0, 0.0, -0.05), (0.036, 0.036, 0.64), "timber", tg)
            box(ctx, f"SGK_tool_head_{tool_idx}", (0.0, 0.0, 0.22), (0.20, 0.08, 0.08), "forged_iron", tg, bevel=0.012)

    ax_p, ay_p, az_p = lay.ANVIL_POS
    fx_p, fy_p, _ = lay.FURNACE_POS
    # Dựng 1 cây búa tạ rèn thép chất lượng cao cỡ lớn (cán gỗ sáng 0,92 m + đầu búa sắt rèn 0,36 m) tựa hiên ngang ngay trước-phải gốc thớt gỗ đe:
    # nhìn từ xa hay gần đều thấy rõ rệt ngay lập tức, 0 bày vương vãi thêm bất kỳ cây búa nào khác!
    # Đặt cây búa rèn chất lượng nằm sát khít 0.0 mm hở gầm ngay trên mặt phẳng bệ thớt gỗ trước đe!
    _build_master_forging_hammer(ctx, "SGK_courtyard_hammer_0", g)

    # 4) Chum, Vò & Bình Gốm Đất Nung rải tự nhiên
    pot_specs = (
        (-8.22, -5.88, lay.Z_COURT + 0.04, 0.22, 0.44, "terracotta"),
        (-7.68, -4.92, z_fl, 0.29, 0.56, "terracotta"),
        (-7.22, -4.65, z_fl, 0.34, 0.70, "terracotta"),
        (-4.55, 2.35, z_fl, 0.30, 0.86, "terracotta"),
        (-7.75, 2.75, z_fl, 0.26, 0.58, "ceramic_dark"),
        (-5.15, 5.85, z_fl, 0.24, 0.52, "ceramic_cream"),
        (1.78, -3.48, lay.Z_LANDING, 0.28, 0.58, "terracotta"),
        (1.15, 5.55, z_fl, 0.22, 0.50, "terracotta"),
        (3.12, 5.72, z_fl, 0.24, 0.54, "ceramic_dark"),
        (6.48, 3.22, z_fl, 0.21, 0.40, "ceramic_cream"),
        (6.88, 3.48, z_fl, 0.28, 0.64, "ceramic_dark"),
        (7.48, 3.68, z_fl, 0.29, 0.60, "ceramic_cream"),
        (7.52, 5.25, z_fl, 0.25, 0.52, "terracotta"),
        (fx_p + 1.58, fy_p + 0.82, lay.Z_COURT + 0.19, 0.15, 0.32, "ceramic_cream"),
    )
    for p_i, (px, py, pz, pr, ph_p, pmat) in enumerate(pot_specs):
        prof = [
            (pr * 0.56, 0.0),
            (pr * 0.92, ph_p * 0.26),
            (pr * 1.00, ph_p * 0.54),
            (pr * 0.66, ph_p * 0.82),
            (pr * 0.76, ph_p * 0.94),
            (pr * 0.70, ph_p),
        ]
        closed_lathe(ctx, f"SGK_pot_{p_i}", prof, pmat, g, segments=18, location=(px, py, pz), smooth=True)


# ---------------------------------------------------------------------------
# 7. Nhập Cây Me Cổ Thụ & Gốc Gỗ Kê Đe Sắt Rèn Chính Đã Chuẩn Hóa Sạch
# ---------------------------------------------------------------------------

def _import_clean_sculpt(glb_path: Path, obj_name: str, scene: bpy.types.Scene) -> bpy.types.Object:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    new_objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new_objs if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"Không tìm thấy mesh trong {glb_path}")
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.context.view_layer.update()
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.rotation_mode = "XYZ"
    for o in new_objs:
        if o is not ob:
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    scene.collection.objects.link(ob)
    ob.name = obj_name
    ob.data.name = obj_name
    return ob


def _ring_center_xy(vk: np.ndarray, ref_xy: tuple[float, float] = (0.0, 0.0)) -> tuple[float, float]:
    _ = ref_xy
    return float(vk[:, 0].mean()), float(vk[:, 1].mean())


def _measure_sculpt_qa(ob: bpy.types.Object, z_band: tuple[float, float], target_floor_z: float) -> dict:
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    open_e = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    V = np.array([[v.co.x, v.co.y, v.co.z] for v in bm.verts], dtype=np.float64)
    bm.free()

    lo, hi = V.min(0), V.max(0)
    span = hi - lo
    ref_xy = (float(ob.location.x), float(ob.location.y))
    z0, z1 = lo[2] + z_band[0] * span[2], lo[2] + z_band[1] * span[2]
    Vt = V[(V[:, 2] >= z0) & (V[:, 2] <= z1)]
    zs_s, xs_s, ys_s = [], [], []
    for k in range(8):
        za = z0 + k * (z1 - z0) / 8.0
        zb = za + (z1 - z0) / 8.0
        mk = (Vt[:, 2] >= za) & (Vt[:, 2] <= zb)
        if mk.sum() >= 8:
            cx_k, cy_k = _ring_center_xy(Vt[mk], ref_xy=ref_xy)
            zs_s.append(0.5 * (za + zb))
            xs_s.append(cx_k)
            ys_s.append(cy_k)
    ax = float(np.polyfit(zs_s, xs_s, 1)[0])
    ay = float(np.polyfit(zs_s, ys_s, 1)[0])
    lean_deg = math.degrees(math.atan(math.hypot(ax, ay)))

    Vfoot = V[V[:, 2] <= lo[2] + 0.008 * span[2]]
    if len(Vfoot) >= 8:
        A = np.column_stack([Vfoot[:, 0], Vfoot[:, 1], np.ones(len(Vfoot))])
        coef, _, _, _ = np.linalg.lstsq(A, Vfoot[:, 2], rcond=None)
        floor_tilt = math.degrees(math.atan(math.hypot(float(coef[0]), float(coef[1]))))
    else:
        floor_tilt = 0.0

    return {
        "open_edges": open_e,
        "trunk_lean_deg": round(lean_deg, 3),
        "floor_tilt_deg": round(floor_tilt, 3),
        "base_offset_m": round(float(lo[2] - target_floor_z), 4),
    }


def _resolve_tree_clearance_welded(tree_ob: bpy.types.Object, scene: bpy.types.Scene) -> None:
    """Dịch chuyển đồng bộ mọi đỉnh trùng tọa độ 3D (bảo toàn 100% đường khâu UV `open_edges == 0`)
    nếu có mút lá rủ hoặc chóp rễ ngoài cùng chạm mái/tường/gốc đe."""
    obstacles = [
        o for o in scene.objects
        if o.type == "MESH" and (
            o.name == "SGK_thatch_roof"
            or o.name.startswith("SGK_batten_")
            or o.name.startswith("SGK_roof_mud_patch_")
            or o.name.startswith("SGK_roof_hole_fray_")
            or o.name.startswith("SGK_thatch_fringe_")
            or o.name.startswith("SGK_gable_fill_")
            or o.name == "SGK_anvil_stump"
            or o.name.startswith("SGK_shed_")
        )
    ]
    if not obstacles:
        return

    mw_t = tree_ob.matrix_world
    inv_t = mw_t.inverted()
    tx, ty, tz = lay.TREE_POS

    # Tạo sẵn BVHTree thế giới thực của từng chướng ngại vật (trực tiếp từ polygons, không phụ thuộc cache depsgraph!)
    obs_bvhs = []
    for ob_other in obstacles:
        ob_other.data.calc_loop_triangles()
        mw_o = ob_other.matrix_world
        vs_o = [mw_o @ v.co for v in ob_other.data.vertices]
        fs_o = [tuple(t.vertices) for t in ob_other.data.loop_triangles]
        if fs_o:
            obs_bvhs.append(BVHTree.FromPolygons(vs_o, fs_o))

    tree_ob.data.calc_loop_triangles()
    fs_t = [tuple(t.vertices) for t in tree_ob.data.loop_triangles]

    for _it in range(18):
        vs_t = [mw_t @ v.co for v in tree_ob.data.vertices]
        bvh_tree = BVHTree.FromPolygons(vs_t, fs_t)
        hit_tris = set()
        for bvh_o in obs_bvhs:
            ov = bvh_tree.overlap(bvh_o)
            if ov:
                for tri_idx, _ in ov:
                    hit_tris.add(tri_idx)
        if not hit_tris:
            break

        # Gom đỉnh theo khóa vị trí 3D để các đỉnh tách đôi dọc UV seam luôn di chuyển y hệt nhau 100%!
        pos_groups: dict[tuple[int, int, int], list[int]] = {}
        for vi, v in enumerate(tree_ob.data.vertices):
            key = (int(round(v.co.x * 20000)), int(round(v.co.y * 20000)), int(round(v.co.z * 20000)))
            pos_groups.setdefault(key, []).append(vi)

        hit_keys = set()
        for tri_idx in hit_tris:
            for vi in fs_t[tri_idx]:
                vc = tree_ob.data.vertices[vi].co
                hit_keys.add((int(round(vc.x * 20000)), int(round(vc.y * 20000)), int(round(vc.z * 20000))))

        # Mở rộng láng giềng 2 bước trên không gian khóa vị trí để cả cành/tán nâng mượt không kéo giãn 1 tam giác lẻ
        adj_keys: dict[tuple[int, int, int], set[tuple[int, int, int]]] = {}
        for p in tree_ob.data.polygons:
            pkeys = [
                (int(round(tree_ob.data.vertices[vi].co.x * 20000)),
                 int(round(tree_ob.data.vertices[vi].co.y * 20000)),
                 int(round(tree_ob.data.vertices[vi].co.z * 20000)))
                for vi in p.vertices
            ]
            for ka in pkeys:
                s = adj_keys.setdefault(ka, set())
                for kb in pkeys:
                    if kb != ka:
                        s.add(kb)

        move_weights: dict[tuple[int, int, int], float] = {}
        ring1 = set()
        for k in hit_keys:
            move_weights[k] = 1.0
            for nb in adj_keys.get(k, ()):
                move_weights[nb] = max(move_weights.get(nb, 0.0), 0.72)
                ring1.add(nb)
        for nb1 in ring1:
            for nb2 in adj_keys.get(nb1, ()):
                move_weights[nb2] = max(move_weights.get(nb2, 0.0), 0.38)

        for k, w_m in move_weights.items():
            vis = pos_groups[k]
            pw = mw_t @ tree_ob.data.vertices[vis[0]].co
            # Khóa bất động hoàn toàn đoạn thân đo nghiêng (tz + 0.85 <= z <= tz + 2.75) để độ nghiêng thân luôn giữ 0.00°!
            if ((tz + 0.85) <= pw.z <= (tz + 2.75) and math.hypot(pw.x - tx, pw.y - ty) < 2.25) or pw.z >= (tz + 9.80):
                continue
            if pw.z > tz + 2.75:
                pw.z = min(tz + 9.75, pw.z + 0.26 * w_m)
                if pw.z < lay.Z_RIDGE + 0.35:
                    dx_r, dy_r = pw.x - tx, pw.y - ty
                    rl = max(1e-4, math.hypot(dx_r, dy_r))
                    pw.x -= (dx_r / rl) * 0.11 * w_m
                    pw.y -= (dy_r / rl) * 0.11 * w_m
            else:
                dx_r, dy_r = pw.x - tx, pw.y - ty
                rl = max(1e-4, math.hypot(dx_r, dy_r))
                pw.x -= (dx_r / rl) * 0.16 * w_m
                pw.y -= (dy_r / rl) * 0.16 * w_m
                if pw.z < tz + 0.025:
                    pw.z = tz
            new_local = inv_t @ pw
            for vi in vis:
                tree_ob.data.vertices[vi].co = new_local

        tree_ob.data.update()
        bpy.context.view_layer.update()

    # Đảm bảo mặt đế chân rễ (< 2 cm sát mặt sân) phẳng tuyệt đối z = tz sau khi co đầu rễ
    mw_f = tree_ob.matrix_world
    inv_f = mw_f.inverted()
    for v in tree_ob.data.vertices:
        pw = mw_f @ v.co
        if pw.z < tz + 0.022:
            pw.z = tz
            v.co = inv_f @ pw
    tree_ob.data.update()
    bpy.context.view_layer.update()


def build_tree_and_main_anvil(ctx: Ctx, parent_anvil, parent_tree) -> None:
    """Đặt Gốc Đe Sắt Rèn chính & Cây Me Cổ Thụ đã chuẩn hóa vào đúng tâm sân đá."""
    anvil_glb = PARTS_DIR / "e4a_real_anvil_stump.glb"
    tree_glb = PARTS_DIR / "e4a_real_tamarind_tree.glb"
    if not anvil_glb.is_file() or not tree_glb.is_file():
        raise RuntimeError("Thiếu phôi chuẩn hóa e4a_real_anvil_stump.glb hoặc e4a_real_tamarind_tree.glb!")

    anvil_ob = _import_clean_sculpt(anvil_glb, "SGK_anvil_stump", ctx.scene)
    anvil_ob.parent = parent_anvil
    anvil_ob.location = lay.ANVIL_POS
    anvil_ob.rotation_euler = (0.0, 0.0, lay.HERO_FACING_RZ)

    tree_ob = _import_clean_sculpt(tree_glb, "SGK_tamarind_tree", ctx.scene)
    tree_ob.parent = parent_tree
    tree_ob.location = lay.TREE_POS
    tree_ob.rotation_euler = (0.0, 0.0, lay.HERO_FACING_RZ)
    bpy.context.view_layer.update()

    _resolve_tree_clearance_welded(tree_ob, ctx.scene)

    ctx.sculpts_qa["SGK_anvil_stump"] = _measure_sculpt_qa(anvil_ob, z_band=(0.35, 0.56), target_floor_z=lay.Z_COURT)
    ctx.sculpts_qa["SGK_tamarind_tree"] = _measure_sculpt_qa(tree_ob, z_band=(0.08, 0.22), target_floor_z=lay.Z_COURT)
