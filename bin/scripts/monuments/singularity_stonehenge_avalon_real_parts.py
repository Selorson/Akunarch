r"""
Bộ phận kiến trúc, địa hình, cổ tự, cự thạch, bệ rương bát giác tinh thể & vòm kết giới
cho Bản Thật House E7 — Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge (`singularity-stonehenge-avalon`).

- Khớp 1:1 với `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e7_stonehenge_avalon_real_hero.jpg`.
- Tách biệt hoàn toàn khỏi `singularity_stonehenge_avalon_parts.py` để bảo toàn 100% Bản Cơ Khí.
- Tuân thủ nghiêm ngặt `KINH_NGHIEM.md` §14–§17:
  + Mọi khối đặc địa hình / đế / cự thạch / rương / tinh thể / nhà cổ đạt `2-manifold` (`open_edges == 0`, `non_manifold_edges == 0`).
  + Đại Thụ Sồi Avalon nạp từ `parts\e7r_avalon_oak.glb` (`open_edges == 0`, `non_manifold_edges == 0`, `lean < 1,5°`, tâm đế `(0, 0)`), lộ rõ phù điêu tròn cổ tự bên phải nắp rương và nằm trọn 100% trong lòng vòm pha lê (`0` xuyên vòm).
  + Vòm Bán Cầu Pha Lê Kết Giới đơn lớp `BLEND` siêu trong suốt ở lòng giữa (`alpha ~ 0,020`), viền rìa Fresnel dịu & vòng trận đồ cổ tự mờ trên đỉnh vòm (`0` đục trắng, `0` đen bounce).
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from pathlib import Path
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
import numpy as np

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import singularity_stonehenge_avalon_real_layout as lay  # noqa: E402

SLUG = "singularity-stonehenge-avalon"
PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-stonehenge-avalon")
OAK_CLEAN_GLB = PROJ_DIR / "parts" / "e7r_avalon_oak.glb"

# 16 mẫu ký tự cổ ngữ Elder Futhark sắc nét (mỗi nét là (x0, y0, x1, y1) trong ô [-0.42..0.42, -0.46..0.46])
FUTHARK_GLYPHS: tuple[tuple[tuple[float, float, float, float], ...], ...] = (
    ((-0.18, -0.45, -0.18, 0.45), (-0.18, 0.08, 0.28, 0.42), (-0.18, -0.14, 0.24, 0.18)),
    ((-0.24, -0.45, -0.24, 0.45), (-0.24, 0.45, 0.20, 0.16), (0.20, 0.16, 0.24, -0.45)),
    ((-0.16, -0.45, -0.16, 0.45), (-0.16, 0.22, 0.26, 0.0), (0.26, 0.0, -0.16, -0.22)),
    ((-0.18, -0.45, -0.18, 0.45), (-0.18, 0.36, 0.26, 0.10), (-0.18, 0.06, 0.24, -0.20)),
    ((-0.20, -0.45, -0.20, 0.45), (-0.20, 0.45, 0.24, 0.18), (0.24, 0.18, -0.20, -0.04), (-0.12, -0.04, 0.26, -0.45)),
    ((0.20, 0.40, -0.22, 0.0), (-0.22, 0.0, 0.20, -0.40)),
    ((-0.28, -0.42, 0.28, 0.42), (-0.28, 0.42, 0.28, -0.42)),
    ((-0.20, -0.45, -0.20, 0.45), (-0.20, 0.45, 0.26, 0.18), (0.26, 0.18, -0.20, -0.05)),
    ((-0.24, -0.45, -0.24, 0.45), (0.24, -0.45, 0.24, 0.45), (-0.24, 0.14, 0.24, -0.14)),
    ((0.0, -0.45, 0.0, 0.45), (-0.26, 0.16, 0.26, -0.16)),
    ((0.0, -0.45, 0.0, 0.45), (0.0, 0.08, 0.30, 0.42), (0.0, 0.08, -0.30, 0.42)),
    ((-0.24, 0.44, 0.22, 0.12), (0.22, 0.12, -0.22, -0.12), (-0.22, -0.12, 0.24, -0.44)),
    ((0.0, -0.45, 0.0, 0.45), (0.0, 0.45, -0.28, 0.14), (0.0, 0.45, 0.28, 0.14)),
    ((-0.20, -0.45, -0.20, 0.45), (-0.20, 0.45, 0.22, 0.22), (0.22, 0.22, -0.20, 0.0), (-0.20, 0.0, 0.22, -0.22), (0.22, -0.22, -0.20, -0.45)),
    ((-0.26, -0.45, -0.26, 0.45), (0.26, -0.45, 0.26, 0.45), (-0.26, 0.42, 0.26, -0.05), (0.26, 0.42, -0.26, -0.05)),
    ((-0.28, -0.44, 0.18, 0.16), (0.28, -0.44, -0.18, 0.16), (-0.18, 0.16, 0.0, 0.44), (0.18, 0.16, 0.0, 0.44)),
)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    rng: random.Random = field(default_factory=lambda: random.Random(707))
    dome_qa: dict = field(default_factory=dict)
    stonehenge_qa: dict = field(default_factory=dict)
    chest_qa: dict = field(default_factory=dict)
    oak_qa: dict = field(default_factory=dict)
    village_qa: dict = field(default_factory=dict)


# ==============================================================================
# 1. HỆ VẬT LIỆU PBR 2K POLY HAVEN & VẬT LIỆU CHẠM KHẮC / PHA LÊ CHUYÊN BIỆT
# ==============================================================================

def _nonmetal(m: bpy.types.Material, spec_ior: float = 0.28, rough_val: float | None = None) -> bpy.types.Material:
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        for lk in list(bsdf.inputs["Metallic"].links):
            nt.links.remove(lk)
        bsdf.inputs["Metallic"].default_value = 0.0
        if rough_val is not None:
            for lk in list(bsdf.inputs["Roughness"].links):
                nt.links.remove(lk)
            bsdf.inputs["Roughness"].default_value = rough_val
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    return m


def _save_rgba_png(rgba: np.ndarray, out_path: Path) -> bpy.types.Image:
    rgba = np.clip(np.nan_to_num(rgba, nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0).astype(np.float32)
    h, w, _ = rgba.shape
    img = bpy.data.images.new(out_path.stem, width=w, height=h, alpha=True, is_data=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    img.save()
    return img


def _load_ph_set(folder: str, res: int = 1024):
    tdir = kit.POLY_DIR / "textures" / folder
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    return diff, rgh, nor


def _build_emissive_rune_material(
    name: str,
    base_rgb: tuple[float, float, float],
    emit_rgb: tuple[float, float, float],
    emit_strength: float = 0.36,
    metallic: float = 0.12,
    roughness: float = 0.24,
) -> bpy.types.Material:
    res = 256
    tdir = kit.POLY_DIR / "textures" / "marble_01"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    lum = 0.2126 * diff[:, :, 0] + 0.7152 * diff[:, :, 1] + 0.0722 * diff[:, :, 2]
    mod = np.clip(0.84 + 0.32 * (lum / max(float(lum.mean()), 1e-4) - 1.0), 0.70, 1.25)
    col = np.stack([np.clip(base_rgb[i] * mod, 0.0, 1.0) for i in range(3)], axis=-1)
    emit = np.stack([np.clip(emit_rgb[i] * mod, 0.0, 1.0) for i in range(3)], axis=-1)
    orm = np.stack(
        [np.full((res, res), 0.95, np.float32), np.full((res, res), roughness, np.float32), np.full((res, res), metallic, np.float32)],
        axis=-1,
    )
    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img(emit, kit.BAKED_DIR / f"{name}_emit.jpg", is_data=False)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.35, emit_img=ei, emit_strength=emit_strength)


def _build_weathered_sarsen_material(name: str, bluestone_tint: bool = False) -> bpy.types.Material:
    """Đá cự thạch sa thạch xám xanh phong hóa sáng rõ như `03_stonehenge_left_and_runes.png`:
    thân đá vôi/sa thạch xám lam sáng có vân địa y trắng bạc, chỉ chân đá (yy < 0.24) phủ rêu xanh ẩm."""
    res = 1024
    rk_d, rk_r, rk_n = _load_ph_set("rock_face_03", res)
    ms_d, ms_r, ms_n = _load_ph_set("mossy_rock", res)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)

    lichen = 0.5 + 0.5 * np.sin(xx * math.pi * 7.0 + 1.2 * np.cos(yy * math.pi * 5.0)) * np.cos(yy * math.pi * 6.0 - 0.8)
    moss_base = np.clip((0.24 - yy + 0.08 * np.sin(xx * math.pi * 6.0)) / 0.20, 0.0, 0.68)
    moss_patch = np.clip((lichen - 0.72) / 0.28, 0.0, 0.26) * (1.0 - 0.55 * yy)
    w_moss = np.clip(moss_base + moss_patch, 0.0, 0.72)[..., None]

    # Sắc đá xám lam lạnh sáng (pale cool blue-grey weathered sarsen) + vân nứt chẻ đá sắc nét & ánh phản xạ cổ tự dịu dưới chân đá!
    tone = np.array([0.40, 0.48, 0.52] if bluestone_tint else [0.54, 0.58, 0.60], dtype=np.float32)
    lum_rk = np.mean(rk_d, axis=2, keepdims=True)
    norm_l = np.clip(0.56 + 1.08 * (lum_rk - float(lum_rk.mean())), 0.18, 1.14)
    rune_bounce = np.clip((0.28 - yy) / 0.28, 0.0, 1.0)[..., None] * np.array([0.02, 0.09, 0.12], dtype=np.float32)
    stone_col = np.clip(norm_l * tone[None, None, :] * (0.88 + 0.24 * lichen[..., None]) + rune_bounce, 0.06, 0.90)
    moss_col = np.clip(ms_d * np.array([0.52, 0.82, 0.46], dtype=np.float32)[None, None, :], 0.04, 0.58)

    col = np.clip(stone_col * (1.0 - w_moss) + moss_col * w_moss, 0.05, 0.90)
    rgh = np.clip(rk_r[..., 0] * (1.0 - w_moss[..., 0]) + ms_r[..., 0] * w_moss[..., 0] + 0.12, 0.78, 0.98)
    nrm = rk_n * (1.0 - 0.35 * w_moss) + ms_n * (0.35 * w_moss)
    orm = np.stack([np.clip(0.72 + 0.28 * lum_rk[..., 0], 0.42, 1.0), rgh, np.zeros_like(rgh)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(np.clip(nrm, 0.0, 1.0), kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.52)
    return _nonmetal(m, 0.18)


def _build_mottled_thatch_material(name: str, moss_amount: float = 0.24) -> bpy.types.Material:
    """Mái tranh rơm lúa mạch vàng ấm phân tầng đốm rêu rừng tự nhiên (`mossy_rock` 0 vân gạch, `roughness >= 0,88` chống fireflies)."""
    res = 1024
    th_d, th_r, th_n = _load_ph_set("thatch_roof_angled", res)
    ms_d, _, ms_n = _load_ph_set("mossy_rock", res)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)

    wx = xx + 0.07 * np.sin(yy * math.pi * 4.0 + 0.6)
    wy = yy + 0.07 * np.cos(xx * math.pi * 5.0 - 0.4)
    blotch = (
        0.52 * np.sin(wx * math.pi * 4.4 + 0.8) * np.cos(wy * math.pi * 3.6 - 0.3)
        + 0.30 * np.sin(wx * math.pi * 9.2 - wy * math.pi * 6.4 + 1.7)
        + 0.18 * np.cos(wx * math.pi * 16.0 + wy * math.pi * 12.0 - 1.1)
    )
    bias = 0.34 * np.exp(-(((yy - 0.88) / 0.16) ** 2)) + 0.18 * np.exp(-(((yy - 0.10) / 0.12) ** 2))
    w_moss = np.clip((0.5 + 0.5 * blotch + bias - (1.0 - moss_amount)) / 0.25, 0.0, 0.78)[..., None]

    # Sợi rơm dọc rõ nét + bóng chồng lớp ngang tự nhiên kiểu mái tranh Celtic cổ
    strand = 0.5 + 0.5 * np.sin(xx * math.pi * 96.0 + 2.2 * np.sin(yy * math.pi * 10.0))
    course_shadow = 0.80 + 0.20 * np.sin(yy * math.pi * 8.0) ** 2
    lum_t = np.mean(th_d, axis=2, keepdims=True)
    straw_tone = np.clip(0.42 + 1.45 * (lum_t - float(lum_t.mean())), 0.12, 0.98)
    straw = np.clip(
        (0.42 * th_d + 0.58 * straw_tone * np.array([0.66, 0.53, 0.30], np.float32))
        * (0.86 + 0.24 * strand[..., None])
        * course_shadow[..., None]
        * np.array([1.08, 0.99, 0.78], np.float32),
        0.04,
        0.84,
    )
    moss = np.clip(0.48 * ms_d + 0.52 * np.array([0.16, 0.28, 0.09], np.float32), 0.03, 0.56)
    col = np.clip(straw * (1.0 - w_moss) + moss * w_moss, 0.03, 0.84)

    n_mix = th_n * (1.0 - 0.35 * w_moss) + ms_n * (0.35 * w_moss)
    nx = (n_mix[:, :, 0] * 2.0 - 1.0) * 0.88
    ny = (n_mix[:, :, 1] * 2.0 - 1.0) * 0.88
    nz = np.ones((res, res), dtype=np.float32)
    nl = np.sqrt(nx * nx + ny * ny + nz * nz)
    n_soft = np.stack([0.5 + 0.5 * (nx / nl), 0.5 + 0.5 * (ny / nl), 0.5 + 0.5 * (nz / nl)], axis=-1)
    rgh = np.clip(0.90 + 0.07 * th_r[..., 0], 0.90, 0.98)
    orm = np.stack([np.clip((0.66 + 0.34 * lum_t[..., 0]) * course_shadow, 0.30, 1.0), rgh, np.zeros_like(rgh)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(n_soft, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.08)
    return _nonmetal(m, 0.14)


def _build_carved_altar_stone_material(name: str) -> bpy.types.Material:
    """Đá vôi cổ xám cát phong hóa chạm gờ chỉ sắc nét cho gờ bệ & khung nắp Rương Bát Giác (không dùng đồng bóng trơn)."""
    res = 1024
    st_d, st_r, st_n = _load_ph_set("old_stone_wall_02", res)
    rk_d, _, rk_n = _load_ph_set("rock_face_03", res)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)

    lum = 0.65 * np.mean(rk_d, axis=2) + 0.35 * np.mean(st_d, axis=2)
    grain = np.clip(0.54 + 1.15 * (lum - float(lum.mean())), 0.18, 1.05)
    molding = 0.84 + 0.16 * np.cos(yy * math.pi * 6.0)
    col = np.clip(
        (grain * molding)[..., None] * np.array([0.50, 0.48, 0.42], dtype=np.float32),
        0.06,
        0.82,
    )
    rgh = np.clip(0.78 + 0.16 * st_r[..., 0], 0.76, 0.96)
    nrm = np.clip(0.65 * rk_n + 0.35 * st_n, 0.0, 1.0)
    orm = np.stack([np.clip(0.68 + 0.32 * grain, 0.38, 1.0), rgh, np.zeros_like(rgh)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.25)
    return _nonmetal(m, 0.20)


def _build_chest_well_glow_material(name: str) -> bpy.types.Material:
    """Lòng đá chạm bậc sâu của Nắp Rương & Hốc Tinh Thể: viền ngoài đá lam sẫm, tâm tỏa quầng ngọc lam loang tự nhiên (`emit = 0,36 <= 0,40`)."""
    res = 512
    rk_d, _, rk_n = _load_ph_set("rock_face_03", res)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    dx, dy = (xx - 0.5) * 2.0, (yy - 0.5) * 2.0
    ang = np.arctan2(dy, dx)
    # Khoảng cách bát giác chuẩn hóa r_oct in [0..1]
    r_oct = np.hypot(dx, dy) * np.cos(((ang + math.pi / 8.0) % (math.pi / 4.0)) - math.pi / 8.0) / math.cos(math.pi / 8.0)

    lum_r = np.mean(rk_d, axis=2)
    mottle = np.clip(0.72 + 0.85 * (lum_r - float(lum_r.mean())), 0.42, 1.28)
    # Rãnh bậc bát giác tối sắc nét ở r_oct ~ 0.68 và r_oct ~ 0.88
    step_groove = 1.0 - 0.52 * np.exp(-(((r_oct - 0.68) / 0.045) ** 2)) - 0.58 * np.exp(-(((r_oct - 0.88) / 0.055) ** 2))
    glow_falloff = np.clip(1.0 - (r_oct / 0.92) ** 1.65, 0.08, 1.0) * mottle * step_groove

    dark_stone = np.array([0.05, 0.14, 0.16], dtype=np.float32)
    cyan_stone = np.array([0.16, 0.68, 0.74], dtype=np.float32)
    col = np.clip(dark_stone[None, None, :] * (1.0 - glow_falloff[..., None]) + cyan_stone[None, None, :] * glow_falloff[..., None], 0.02, 0.86)
    emit = np.clip(glow_falloff[..., None] * np.array([0.12, 0.78, 0.88], dtype=np.float32), 0.0, 0.96)
    orm = np.stack([np.clip(step_groove, 0.35, 1.0), np.full_like(xx, 0.62), np.zeros_like(xx)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(rk_n, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img(emit, kit.BAKED_DIR / f"{name}_emit.jpg", is_data=False)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.95, emit_img=ei, emit_strength=0.36)
    return _nonmetal(m, 0.22)


def _build_fieldstone_wall_material(name: str) -> bpy.types.Material:
    """Tường đá hộc xây khan cổ điển Làng Celtic: giữ rõ từng viên đá xám-vàng đất, mạch vữa tối sâu và chân tường rêu ẩm."""
    res = 1024
    st_d, st_r, st_n = _load_ph_set("old_stone_wall_02", res)
    ms_d, _, ms_n = _load_ph_set("mossy_rock", res)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)

    lum_s = np.mean(st_d, axis=2, keepdims=True)
    # Tăng độ sâu khe mạch vữa tối và độ sáng viên đá nổi để lên khối 3D rõ mồn một từ xa!
    mortar_ao = np.clip((lum_s[..., 0] / max(float(lum_s.mean()), 1e-4)), 0.18, 1.45) ** 1.35
    mortar_ao = np.clip(mortar_ao, 0.14, 1.25)
    stone_col = np.clip(
        (0.55 * st_d + 0.45 * lum_s * np.array([0.52, 0.49, 0.43], np.float32)) * mortar_ao[..., None] * 1.15,
        0.03,
        0.82,
    )
    w_moss = np.clip((0.24 - yy + 0.06 * np.sin(xx * math.pi * 5.0)) / 0.22, 0.0, 0.58)[..., None]
    moss_col = np.clip(ms_d * np.array([0.48, 0.72, 0.36], np.float32), 0.03, 0.50)
    col = np.clip(stone_col * (1.0 - w_moss) + moss_col * w_moss, 0.03, 0.82)
    rgh = np.clip(0.84 + 0.12 * st_r[..., 0], 0.82, 0.98)
    nrm = np.clip(st_n * (1.0 - 0.3 * w_moss) + ms_n * (0.3 * w_moss), 0.0, 1.0)
    orm = np.stack([np.clip(mortar_ao, 0.25, 1.0), rgh, np.zeros_like(rgh)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.60)
    return _nonmetal(m, 0.18)


def _build_celtic_chest_relief_material(name: str) -> bpy.types.Material:
    """Vật liệu chạm khắc đá cổ sâu hoa văn đan dây Celtic (Celtic Interlace Knotwork) cho 8 mặt Bệ Rương Bát Giác."""
    res = 1024
    st_d, st_r, _ = _load_ph_set("rock_face_03", res)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)

    # Khung chữ nhật đá đục chìm sâu + họa tiết đan dây sóng đôi Celtic nổi sắc nét ở lòng ô [0.12..0.88, 0.18..0.82]
    in_x = (xx >= 0.09) & (xx <= 0.91)
    in_y = (yy >= 0.15) & (yy <= 0.85)
    border_outer = (
        ((np.abs(xx - 0.50) > 0.37) & (np.abs(xx - 0.50) < 0.43) & (np.abs(yy - 0.50) < 0.39))
        | ((np.abs(yy - 0.50) > 0.31) & (np.abs(yy - 0.50) < 0.37) & (np.abs(xx - 0.50) < 0.43))
    ).astype(np.float32)

    u_k = (xx - 0.15) / 0.70
    v_k = (yy - 0.21) / 0.58
    inside_panel = (u_k >= 0.0) & (u_k <= 1.0) & (v_k >= 0.0) & (v_k <= 1.0)
    # Dải dây đan mắt cáo Celtic nổi dày & tương phản sáng-tối mạnh như ảnh `01_chest_crystal_oak_trunk.png`
    s1 = np.abs(v_k - (0.50 + 0.31 * np.sin(u_k * math.pi * 4.0)))
    s2 = np.abs(v_k - (0.50 - 0.31 * np.sin(u_k * math.pi * 4.0)))
    s3 = np.abs(v_k - (0.50 + 0.28 * np.cos(u_k * math.pi * 4.0)))
    s4 = np.abs(v_k - (0.50 - 0.28 * np.cos(u_k * math.pi * 4.0)))
    ribbon = np.maximum(
        np.maximum(np.exp(-((s1 / 0.068) ** 2)), np.exp(-((s2 / 0.068) ** 2))),
        np.maximum(np.exp(-((s3 / 0.064) ** 2)), np.exp(-((s4 / 0.064) ** 2))),
    ) * inside_panel.astype(np.float32)

    trough = (in_x & in_y).astype(np.float32) * (1.0 - np.clip(ribbon + border_outer, 0.0, 1.0))
    h_map = np.clip(0.42 + 0.52 * ribbon + 0.54 * border_outer - 0.36 * trough, 0.0, 1.0)
    gx = (np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)) * 5.2
    gy = (np.roll(h_map, -1, axis=0) - np.roll(h_map, 1, axis=0)) * 5.2
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)

    lum_s = np.mean(st_d, axis=2, keepdims=True)
    grain = np.clip(0.75 + 0.65 * (lum_s - float(lum_s.mean())), 0.45, 1.20)
    recess_col = np.array([0.11, 0.11, 0.10], np.float32) * grain
    raised_col = np.array([0.56, 0.53, 0.46], np.float32) * grain
    w_hi = np.clip(0.28 * (1.0 - (in_x & in_y).astype(np.float32)) + 0.92 * border_outer + 0.95 * ribbon, 0.0, 1.0)[..., None]
    ao_cav = np.clip(0.32 + 0.68 * h_map, 0.22, 1.0)
    col = np.clip((recess_col * (1.0 - w_hi) + raised_col * w_hi) * (0.55 + 0.45 * ao_cav[..., None]), 0.03, 0.86)
    rgh = np.clip(0.78 + 0.16 * st_r[..., 0] - 0.08 * w_hi[..., 0], 0.68, 0.96)
    orm = np.stack([ao_cav, rgh, np.zeros_like(rgh)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.78)
    return _nonmetal(m, 0.20)


def _build_ice_sapphire_crystal_material(name: str) -> bpy.types.Material:
    """Khối Tinh Thể Đa Diện Lam Ngọc xanh băng điện quang rực rỡ dưới AgX (`emission = 0,58 <= 0,60`, sống cạnh lục lăng sắc sảo!)."""
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    # Gân cạnh đa diện sắc nét chạy dọc 6 mặt lăng trụ + phản quang mặt cắt chéo
    edge_line = np.abs(np.cos(xx * math.pi * 6.0)) ** 12.0 * 0.52
    facet_shade = 0.80 + 0.20 * np.sin(np.floor(xx * 6.0) * 2.1)
    caustic = 0.5 + 0.5 * np.sin(xx * math.pi * 12.0 + 1.8 * np.cos(yy * math.pi * 7.0))
    core_glow = np.exp(-(((yy - 0.46) / 0.36) ** 2)) * 0.24
    tip_glow = np.clip((yy - 0.64) / 0.36, 0.0, 1.0) * 0.26

    # Sắc Lam Ngọc – Xanh Băng (Electric Cyan-Sapphire: kênh G & B cao, kênh R cực thấp để AgX giữ nguyên màu ngọc băng rực sáng!)
    r_ch = np.clip((0.01 + 0.06 * yy + 0.34 * edge_line + 0.14 * tip_glow + 0.03 * caustic) * facet_shade, 0.01, 0.58)
    g_ch = np.clip((0.58 + 0.20 * yy + 0.16 * core_glow + 0.26 * edge_line + 0.12 * tip_glow + 0.06 * caustic) * facet_shade, 0.46, 0.98)
    b_ch = np.clip((0.90 + 0.08 * yy + 0.10 * edge_line + 0.06 * tip_glow) * (0.90 + 0.10 * facet_shade), 0.82, 1.00)
    col = np.stack([r_ch, g_ch, b_ch], axis=-1)
    emit = np.stack([r_ch * 0.62, g_ch * 0.96, b_ch], axis=-1)

    orm = np.stack([np.ones_like(xx), np.full_like(xx, 0.08), np.full_like(xx, 0.02)], axis=-1)
    nrm = np.stack([np.full_like(xx, 0.5), np.full_like(xx, 0.5), np.ones_like(xx)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img(emit, kit.BAKED_DIR / f"{name}_emit.jpg", is_data=False)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.18, emit_img=ei, emit_strength=0.58)


def _draw_segment_mask(uu: np.ndarray, vv: np.ndarray, u0: float, v0: float, u1: float, v1: float, half_w: float) -> np.ndarray:
    du, dv = u1 - u0, v1 - v0
    l2 = max(du * du + dv * dv, 1e-8)
    t = np.clip(((uu - u0) * du + (vv - v0) * dv) / l2, 0.0, 1.0)
    dist = np.hypot(uu - (u0 + t * du), vv - (v0 + t * dv))
    return np.clip(1.0 - dist / half_w, 0.0, 1.0)


def _build_crystal_ward_dome_material(name: str) -> tuple[bpy.types.Material, dict]:
    """Vòm Bán Cầu Pha Lê Kết Giới (`SSA_glass_dome`, `alphaMode = BLEND`):
    - Lòng vòm chính (`v = 0,12..0,66`): siêu trong suốt `alpha = 0,018` (98,2% trong vắt!).
    - Chân vòm & rìa bên theo góc nhìn Hero (`uu` quanh ±90° so với mặt trước): ánh xanh pha lê Fresnel dịu (`alpha ~ 0,045..0,075`) để hiện rõ biên cầu pha lê trên nền trắng mà không phủ sương nội cảnh.
    - Đỉnh chóp vòm cao (`v = 0,72..0,88`, tức `phi = 65°..79°` bao phía trên ngọn tán sồi như hào quang, không cắt ngang trước mặt cây!): 3 vòng chỉ mảnh + 24 vạch chia + 56 cổ tự thanh mảnh (`alpha_peak = 0,19`, `emit = 0,24 <= 0,40`).
    """
    w_res, h_res = 1024, 512
    yy, xx = np.mgrid[0:h_res, 0:w_res].astype(np.float32)
    uu = xx / (w_res - 1)
    vv = yy / (h_res - 1)

    # Đối xứng tròn xoay 360° tuyệt đối quanh trục đỉnh vòm `(0, 0, Z_DOME_APEX)` (`tilt = 0,0°` — chính tâm từ mọi góc xoay 0°/90°/180°/270° & TOP!):
    rim_low = np.clip((0.12 - vv) / 0.12, 0.0, 1.0) ** 1.45 * 0.072
    mid_sheen = (1.0 - vv * 0.55) * 0.010
    top_cap_rim = np.clip((vv - 0.92) / 0.08, 0.0, 1.0) ** 1.3 * 0.022

    # Vòng Trận Đồ Cổ Tự Đỉnh Vòm đồng tâm tuyệt đối `(0, 0)` (`v = 0,768 .. 0,962`, cao trên tán sồi >= 4 m, cân đối 360°):
    ring1 = np.exp(-(((vv - 0.770) / 0.0028) ** 2))
    ring2 = np.exp(-(((vv - 0.788) / 0.0021) ** 2))
    ring3 = np.exp(-(((vv - 0.866) / 0.0028) ** 2))
    ring4 = np.exp(-(((vv - 0.884) / 0.0021) ** 2))
    # Ấn sao ma pháp 12 cánh & cặp vòng tâm chóp đỉnh (`v = 0,912 .. 0,964`) khóa đúng chính tâm cực Bắc bán cầu!
    ring_pole_a = np.exp(-(((vv - 0.914) / 0.0024) ** 2))
    ring_pole_b = np.exp(-(((vv - 0.958) / 0.0024) ** 2))
    star_spokes = (np.abs(np.sin(uu * math.pi * 12.0)) < 0.026).astype(np.float32) * ((vv >= 0.884) & (vv <= 0.958)).astype(np.float32) * 0.58

    ticks = (np.abs(np.sin(uu * math.pi * 28.0)) < 0.020).astype(np.float32) * ((vv >= 0.770) & (vv <= 0.884)).astype(np.float32) * 0.34

    n_gl = 56
    cell_u = (uu * n_gl) % 1.0
    cell_idx = (np.floor(uu * n_gl).astype(np.int32)) % len(FUTHARK_GLYPHS)
    lu = (cell_u - 0.5) * 1.55
    lv = ((vv - 0.827) / 0.032) * 0.50
    in_band = (np.abs(lv) <= 0.52) & (np.abs(lu) <= 0.52)

    glyph_mask = np.zeros_like(uu)
    for g_i, strokes in enumerate(FUTHARK_GLYPHS):
        sel = in_band & (cell_idx == g_i)
        if not np.any(sel):
            continue
        lu_s = lu[sel]
        lv_s = lv[sel]
        acc = np.zeros_like(lu_s)
        for x0, y0, x1, y1 in strokes:
            acc = np.maximum(acc, _draw_segment_mask(lu_s, lv_s, x0 * 0.74, y0 * 0.88, x1 * 0.74, y1 * 0.88, 0.064))
        glyph_mask[sel] = acc

    etch = np.clip(
        np.maximum(
            np.maximum(np.maximum(ring1, ring3) * 0.82, np.maximum(ring_pole_a, ring_pole_b) * 0.76),
            np.maximum(np.maximum(ring2, ring4) * 0.60, np.maximum(np.maximum(ticks, star_spokes), glyph_mask * 0.90)),
        ),
        0.0,
        1.0,
    )

    alpha = np.clip(0.015 + rim_low + mid_sheen + top_cap_rim + 0.175 * etch, 0.014, 0.23)
    col_rgb = np.stack(
        [
            0.58 * (1.0 - etch) + 0.42 * etch,
            0.85 * (1.0 - etch) + 0.93 * etch,
            0.96 * (1.0 - etch) + 1.00 * etch,
        ],
        axis=-1,
    )
    rgba = np.concatenate([col_rgb, alpha[..., None]], axis=-1)

    emit_w = np.clip(0.14 * (rim_low / 0.072) + 0.90 * etch, 0.0, 1.0)
    emit_rgb = np.stack([0.24 * emit_w, 0.86 * emit_w, 1.00 * emit_w], axis=-1)
    orm = np.stack([np.ones_like(uu), np.full_like(uu, 0.22), np.zeros_like(uu)], axis=-1)
    nrm = np.stack([np.full_like(uu, 0.5), np.full_like(uu, 0.5), np.ones_like(uu)], axis=-1)

    ci = _save_rgba_png(rgba, kit.BAKED_DIR / f"{name}_rgba.png")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img(emit_rgb, kit.BAKED_DIR / f"{name}_emit.jpg", is_data=False)

    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.03, emit_img=ei, emit_strength=0.23)
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    if hasattr(m, "blend_method"):
        m.blend_method = "BLEND"
    m.use_backface_culling = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex_base = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image == ci)
    nt.links.new(tex_base.outputs["Alpha"], bsdf.inputs["Alpha"])
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08

    body_alpha = float(alpha[(vv >= 0.14) & (vv <= 0.72)].mean())
    crown_peak = float(alpha[(vv >= 0.76) & (vv <= 0.97)].max())
    return m, {
        "body_mean_alpha": round(body_alpha, 4),
        "crown_rune_peak_alpha": round(crown_peak, 4),
        "crown_tilt_deg": 0.0,
        "shell_layers": 1,
    }


def _build_sanctum_turf_material(name: str) -> bpy.types.Material:
    """Thảm cỏ rêu Salisbury & đường đất Làng Celtic nướng 2048x2048 trực tiếp theo tọa độ thiết kế `(sx, sy)`."""
    res = 2048
    gr_d, gr_r, gr_n = _load_ph_set("aerial_grass_rock", 1024)
    ms_d, ms_r, _ = _load_ph_set("mossy_cobblestone", 1024)
    md_d, md_r, md_n = _load_ph_set("brown_mud_leaves_01", 1024)

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    # Ánh xạ phẳng: u = 0.5 + sx / (2 * R_TERRAIN_MAX), v = 0.5 + sy / (2 * R_TERRAIN_MAX)
    sx = (xx - 0.5) * (2.0 * lay.R_TERRAIN_MAX)
    sy = (yy - 0.5) * (2.0 * lay.R_TERRAIN_MAX)

    u_tile = (xx * 7.0) % 1.0
    v_tile = (yy * 7.0) % 1.0
    c_gr = kit.sample_bilinear_2d(gr_d, u_tile, v_tile)
    r_gr = kit.sample_bilinear_2d(gr_r, u_tile, v_tile)[..., 0]
    n_gr = kit.sample_bilinear_2d(gr_n, u_tile, v_tile)

    c_ms = kit.sample_bilinear_2d(ms_d, (xx * 9.0) % 1.0, (yy * 9.0) % 1.0)
    c_md = kit.sample_bilinear_2d(md_d, (xx * 8.0) % 1.0, (yy * 8.0) % 1.0)
    r_md = kit.sample_bilinear_2d(md_r, (xx * 8.0) % 1.0, (yy * 8.0) % 1.0)[..., 0]
    n_md = kit.sample_bilinear_2d(md_n, (xx * 8.0) % 1.0, (yy * 8.0) % 1.0)

    # Đá cuội lát đại lộ qua Đại Cổng Cự Thạch Nam vào thẳng sân giếng Làng Celtic (`sx ~ -0.6..+1.6, sy ~ -30.5..-19.8`)
    cob_d, _, cob_n = _load_ph_set("old_stone_wall_02", 512)
    c_cob = kit.sample_bilinear_2d(cob_d, (xx * 22.0) % 1.0, (yy * 22.0) % 1.0)
    n_cob = kit.sample_bilinear_2d(cob_n, (xx * 22.0) % 1.0, (yy * 22.0) % 1.0)
    cob_w = np.exp(-(((sx - 0.35) / 1.35) ** 2)) * np.clip((-19.5 - sy) / 2.2, 0.0, 1.0) * np.clip((sy + 31.2) / 1.4, 0.0, 1.0) * 0.78

    # Tuyến đường đất ấm trong lòng làng Celtic & đường dốc lên Cổng Trilithon Nội Vi
    d_gate = np.exp(-(((sx - 0.4) / 2.4) ** 2)) * np.clip((-16.0 - sy) / 6.0, 0.0, 1.0)
    d_plaza = np.exp(-((((sx - 1.8) / 4.8) ** 2) + (((sy + 19.2) / 2.8) ** 2)))
    d_west = np.exp(-((((sx + 5.2) / 3.4) ** 2) + (((sy + 17.8) / 2.0) ** 2)))
    ramp_x = -0.6 - 3.6 * np.clip((sy + 18.5) / 9.5, 0.0, 1.0)
    d_ramp = np.exp(-(((sx - ramp_x) / 1.70) ** 2)) * np.clip((sy + 19.0) / 2.6, 0.0, 1.0) * np.clip((-7.5 - sy) / 3.0, 0.0, 1.0)
    dirt_w = np.clip(np.maximum(np.maximum(d_gate * 0.84, d_plaza * 0.76), np.maximum(d_west * 0.55, d_ramp * 0.62)), 0.0, 0.88)

    # Tán cỏ xanh non tự nhiên + lớp mùn đất rễ sồi rêu thẫm lấp đầy gò gốc Đại Thụ Sồi Avalon
    r_disc = np.hypot(sx, sy)
    r_sanc = np.hypot(sx - lay.SANCTUM_SX, sy - lay.SANCTUM_SY)
    r_oak = np.hypot(sx - lay.OAK_SX, sy - lay.OAK_SY)
    oak_mound_w = np.clip(np.exp(-(((r_oak / 9.25) ** 2.25))) * 0.96, 0.0, 0.95)
    oak_shade = np.exp(-((((sx - lay.OAK_SX) / 9.2) ** 2) + (((sy - lay.OAK_SY) / 8.4) ** 2))) * 0.34
    ring_shade = (
        np.exp(-(((r_sanc - 14.8) / 1.9) ** 2)) * 0.18
        + np.exp(-(((r_disc - lay.R_OUTER_HENGE) / 1.6) ** 2)) * 0.20
    )
    meadow_var = 0.90 + 0.14 * np.sin(sx * 0.28 + 0.6) * np.cos(sy * 0.26 - 0.4)

    turf_col = (
        c_gr * np.array([0.74, 1.08, 0.52], np.float32) * 0.60
        + c_ms * np.array([0.66, 1.02, 0.48], np.float32) * 0.24
        + np.array([0.11, 0.24, 0.07], np.float32) * 0.24
    ) * meadow_var[..., None] * np.clip(1.0 - oak_shade[..., None] - ring_shade[..., None], 0.42, 1.0)
    oak_loam_col = 0.66 * c_md * np.array([0.82, 0.68, 0.44], np.float32) + 0.34 * c_ms * np.array([0.48, 0.68, 0.30], np.float32)
    turf_col = turf_col * (1.0 - oak_mound_w[..., None]) + oak_loam_col * oak_mound_w[..., None]

    dirt_col = c_md * np.array([1.06, 0.86, 0.64], np.float32) * 0.90
    cob_col = np.clip(c_cob * np.array([0.92, 0.88, 0.80], np.float32) * 1.15, 0.06, 0.78)
    base_col = turf_col * (1.0 - dirt_w[..., None]) + dirt_col * dirt_w[..., None]
    base_col = base_col * (1.0 - cob_w[..., None]) + cob_col * cob_w[..., None]

    # Hào quang phản chiếu đồng tâm 360° dọc 2 Vòng Đại Kết Giới `(0, 0)` & Vòng Đàn Tế Nội Vi (tắt dưới gò đất rễ Sồi Avalon!)
    halo1 = np.exp(-(((r_disc - lay.R_WARD_RUNE_OUTER) / 0.82) ** 2)) * 0.24
    halo2 = np.exp(-(((r_disc - lay.R_WARD_RUNE_MID) / 0.76) ** 2)) * 0.22
    halo3 = np.exp(-(((r_sanc - lay.R_SANCTUM_RUNE_INNER) / 0.68) ** 2)) * 0.22 * np.clip(1.0 - oak_mound_w * 1.25, 0.0, 1.0)
    col = np.clip(
        base_col
        + (halo1 + halo2)[..., None] * np.array([0.12, 0.52, 0.62], np.float32)
        + halo3[..., None] * np.array([0.46, 0.44, 0.22], np.float32),
        0.02,
        0.92,
    )
    rgh = np.clip(r_gr * (1.0 - dirt_w) + r_md * dirt_w + 0.14, 0.68, 0.97)
    nrm = (n_gr * (1.0 - dirt_w[..., None]) + n_md * dirt_w[..., None]) * (1.0 - cob_w[..., None]) + n_cob * cob_w[..., None]
    orm = np.stack([np.clip(1.0 - 0.35 * oak_shade - 0.20 * ring_shade, 0.48, 1.0), rgh, np.zeros_like(rgh)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(np.clip(nrm, 0.0, 1.0), kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.95)
    return _nonmetal(m, 0.20)


def _build_oak_root_earth_material(name: str) -> bpy.types.Material:
    """Vật liệu đất mùn cổ thụ pha vỏ sồi rêu ẩm điền đặc các hốc rễ Đại Thụ Sồi Avalon (tiệp màu 1:1 giữa vỏ sồi TRELLIS & thảm rêu)."""
    res = 1024
    bk_d, bk_r, bk_n = _load_ph_set("bark_willow_02", res)
    md_d, md_r, md_n = _load_ph_set("brown_mud_leaves_01", res)
    ms_d, _, _ = _load_ph_set("mossy_rock", res)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    # Dưới chân (yy nhỏ) đậm màu đất mùn rêu ẩm, lên cao (yy lớn) tiệp hẳn sang màu vỏ sồi nâu vàng rêu cổ thụ
    t_up = np.clip(yy * 1.25, 0.0, 1.0)[..., None]
    moss_patch = np.clip(0.35 + 0.45 * np.sin(xx * math.pi * 10.0) * np.cos(yy * math.pi * 8.0), 0.0, 0.78)[..., None]
    bark_col = bk_d * np.array([1.05, 0.92, 0.62], np.float32) * 0.72 + ms_d * np.array([0.48, 0.66, 0.30], np.float32) * 0.28
    earth_col = md_d * np.array([0.78, 0.66, 0.44], np.float32) * (1.0 - 0.45 * moss_patch) + ms_d * np.array([0.42, 0.64, 0.28], np.float32) * (0.45 * moss_patch)
    col = np.clip(earth_col * (1.0 - t_up * 0.75) + bark_col * (t_up * 0.75), 0.03, 0.68)
    rgh = np.clip(md_r[..., 0] * 0.5 + bk_r[..., 0] * 0.5 + 0.14, 0.76, 0.98)
    nrm = np.clip(md_n * 0.45 + bk_n * 0.55, 0.0, 1.0)
    orm = np.stack([np.full_like(rgh, 0.72), rgh, np.zeros_like(rgh)], axis=-1)
    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.25)
    return _nonmetal(m, 0.16, rough_val=0.90)


def _build_leaf_canopy_material(name: str) -> bpy.types.Material:
    """Tán lá rừng sồi xanh lục thẫm rêu phong đồng điệu 1:1 với tán Đại Thụ Sồi Avalon (xóa sắc xanh chuối non)."""
    res = 512
    ms_d, _, ms_n = _load_ph_set("mossy_rock", res)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    leaf = (
        0.50
        + 0.28 * np.sin(xx * math.pi * 34.0 + np.sin(yy * math.pi * 18.0))
        + 0.22 * np.cos(yy * math.pi * 38.0 - xx * math.pi * 14.0)
    )
    lum_m = np.mean(ms_d, axis=2, keepdims=True)
    shade = np.clip(0.32 + 0.95 * leaf, 0.18, 1.18)[..., None]
    col = np.clip(
        (0.45 * ms_d * np.array([0.38, 0.72, 0.28], np.float32) + 0.55 * lum_m * np.array([0.14, 0.34, 0.09], np.float32)) * shade,
        0.02,
        0.46,
    )
    orm = np.stack([np.clip(0.38 + 0.62 * leaf, 0.28, 1.0), np.full_like(xx, 0.88), np.zeros_like(xx)], axis=-1)
    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(ms_n, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.28)
    return _nonmetal(m, 0.16, rough_val=0.88)


def build_materials() -> tuple[dict, dict]:
    ph = kit.build_polyhaven_gltf_material
    dome_mat, dome_stats = _build_crystal_ward_dome_material("SSA_glass_dome")

    mats = {
        "base_bronze": ph(
            "SSA_base_bronze_rim", "metal_plate_02",
            base_override_linear=(0.48, 0.36, 0.18), metallic=0.76, rough_scale=0.48, contrast=1.22, res=1024,
        ),
        "rune_bed": _nonmetal(ph(
            "SSA_rune_bed", "castle_wall_slates",
            base_override_linear=(0.07, 0.11, 0.13), contrast=1.30, rough_scale=0.85, res=1024,
        ), 0.26),
        "turf": _build_sanctum_turf_material("SSA_turf_2k"),
        "sarsen": _build_weathered_sarsen_material("SSA_sarsen_weathered", bluestone_tint=False),
        "bluestone": _build_weathered_sarsen_material("SSA_bluestone_weathered", bluestone_tint=True),
        "dais_stone": _nonmetal(ph(
            "SSA_dais_stone", "old_stone_wall_02",
            base_override_linear=(0.17, 0.18, 0.16), contrast=1.42, rough_scale=0.94, res=1024,
        ), 0.20),
        "root_wood": _nonmetal(ph(
            "SSA_root_wood", "bark_willow_02",
            base_override_linear=(0.27, 0.20, 0.12), contrast=1.56, rough_scale=0.90, res=1024,
        ), 0.20),
        "oak_buttress_bark": _build_oak_root_earth_material("SSA_oak_buttress_bark"),
        "chest_relief": _build_celtic_chest_relief_material("SSA_celtic_chest_relief"),
        "chest_bronze": _build_carved_altar_stone_material("SSA_chest_carved_stone"),
        "chest_inner_glow": _build_chest_well_glow_material("SSA_chest_inner_glow"),
        "blue_crystal": _build_ice_sapphire_crystal_material("SSA_blue_crystal"),
        "rune_cyan": _build_emissive_rune_material(
            "SSA_rune_cyan",
            base_rgb=(0.36, 0.90, 1.00),
            emit_rgb=(0.34, 0.92, 1.00),
            emit_strength=0.38,
            metallic=0.04,
            roughness=0.58,
        ),
        "rune_gold": _build_emissive_rune_material(
            "SSA_rune_gold",
            base_rgb=(0.92, 0.82, 0.46),
            emit_rgb=(0.96, 0.86, 0.50),
            emit_strength=0.36,
            metallic=0.10,
            roughness=0.58,
        ),
        "cottage_stone": _build_fieldstone_wall_material("SSA_cottage_stone"),
        "wattle_timber": _nonmetal(ph(
            "SSA_wattle_timber", "brown_planks_03",
            base_override_linear=(0.28, 0.20, 0.12), contrast=1.48, rough_scale=0.92, res=1024,
        ), 0.18),
        "dark_door": _nonmetal(ph(
            "SSA_dark_door", "fine_grained_wood",
            base_override_linear=(0.07, 0.05, 0.03), contrast=1.20, rough_scale=0.92, res=512,
        ), 0.18),
        "thatch_round": _build_mottled_thatch_material("SSA_thatch_round", moss_amount=0.20),
        "thatch_rect": _build_mottled_thatch_material("SSA_thatch_rect", moss_amount=0.42),
        "well_water": kit.build_rippled_water_material(
            "SSA_well_water",
            deep_rgb=(0.03, 0.09, 0.11),
            shallow_rgb=(0.06, 0.18, 0.20),
            caustic_rgb=(0.12, 0.30, 0.32),
            roughness=0.18,
            emit_strength=0.0,
        ),
        "flank_bark": _nonmetal(ph(
            "SSA_flank_bark", "bark_willow_02",
            base_override_linear=(0.24, 0.20, 0.14), contrast=1.34, rough_scale=0.92, res=512,
        ), 0.20),
        "flank_leaf": _build_leaf_canopy_material("SSA_flank_leaf"),
        "glass_dome": dome_mat,
    }
    return mats, dome_stats


# ==============================================================================
# 2. TIỆN ÍCH DỰNG KHỐI KÍN `2-MANIFOLD` SẠCH (`open_edges == 0`, `non_manifold == 0`)
# ==============================================================================

def _link_bmesh_object(
    scene: bpy.types.Scene,
    bm: bmesh.types.BMesh,
    name: str,
    mats: list[bpy.types.Material],
    parent: bpy.types.Object,
    smooth: bool = True,
    auto_box_uv_scale: float | None = None,
) -> bpy.types.Object:
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if len(bm.loops.layers.uv) == 0:
        bm.loops.layers.uv.new("UVMap")

    me = bpy.data.meshes.new(name)
    # QUAN TRỌNG: Phải nạp đủ các slot vật liệu TRƯỚC `bm.to_mesh(me)` (gọi `me.materials.clear()` sau `to_mesh` sẽ xóa sạch `material_index` của toàn bộ đa giác về 0!)
    for m in mats:
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "XYZ"
    scene.collection.objects.link(ob)
    if auto_box_uv_scale is not None and len(mats) == 1:
        kit.apply_box_uv_and_mat(ob, mats[0], uv_scale=auto_box_uv_scale)
    kit.parent_keep_local(ob, parent)
    return ob


def _add_revolved_profile_2manifold(
    bm: bmesh.types.BMesh,
    profile_rz_mat: list[tuple[float, float, int]],
    n_seg: int,
    center_xy: tuple[float, float] = (0.0, 0.0),
    rot_offset: float = 0.0,
    uv_scale: float = 0.25,
) -> None:
    """Quay kín đường sinh `(r, z, mat_idx)` từ tâm đáy `(0, z_bot)` qua vành ngoài tới tâm đỉnh `(0, z_top)` -> 100% 2-manifold $S^2$!"""
    uv_lay = bm.loops.layers.uv.verify()
    cx, cy = center_xy
    z_bot = profile_rz_mat[0][1]
    z_top = profile_rz_mat[-1][1]
    v_bot = bm.verts.new((cx, cy, z_bot))
    v_top = bm.verts.new((cx, cy, z_top))

    rings = []
    for r, z, m_idx in profile_rz_mat:
        row = []
        for i in range(n_seg):
            ang = rot_offset + (2.0 * math.pi * i) / n_seg
            row.append(bm.verts.new((cx + r * math.cos(ang), cy + r * math.sin(ang), z)))
        rings.append((row, r, z, m_idx))

    # Quạt đáy (pháp tuyến -Z)
    row0, r0, _, m0 = rings[0]
    for i in range(n_seg):
        inext = (i + 1) % n_seg
        f = bm.faces.new((v_bot, row0[inext], row0[i]))
        f.material_index = m0
        for lp in f.loops:
            lp[uv_lay].uv = ((lp.vert.co.x - cx) * uv_scale, (lp.vert.co.y - cy) * uv_scale)

    # Các dải tứ giác thân
    s_acc = 0.0
    for k in range(len(rings) - 1):
        ra_v, ra_r, ra_z, _ = rings[k]
        rb_v, rb_r, rb_z, mb_i = rings[k + 1]
        ds = math.hypot(rb_r - ra_r, rb_z - ra_z)
        v0_uv = s_acc * uv_scale
        v1_uv = (s_acc + ds) * uv_scale
        s_acc += ds
        rmid = max(0.5 * (ra_r + rb_r), 0.4)
        u_rep = max(1.0, round(2.0 * math.pi * rmid * uv_scale))
        for i in range(n_seg):
            inext = (i + 1) % n_seg
            u0 = (i / n_seg) * u_rep
            u1 = ((i + 1) / n_seg) * u_rep
            f = bm.faces.new((ra_v[i], ra_v[inext], rb_v[inext], rb_v[i]))
            f.material_index = mb_i
            for lp, uv_c in zip(f.loops, ((u0, v0_uv), (u1, v0_uv), (u1, v1_uv), (u0, v1_uv))):
                lp[uv_lay].uv = uv_c

    # Quạt đỉnh (pháp tuyến +Z)
    rowL, _, _, mL = rings[-1]
    for i in range(n_seg):
        inext = (i + 1) % n_seg
        f = bm.faces.new((rowL[i], rowL[inext], v_top))
        f.material_index = mL
        for lp in f.loops:
            lp[uv_lay].uv = ((lp.vert.co.x - cx) * uv_scale, (lp.vert.co.y - cy) * uv_scale)


def _add_closed_tube_ring(
    bm: bmesh.types.BMesh,
    r_in: float,
    r_out: float,
    z0: float,
    z1: float,
    n_seg: int,
    center_xy: tuple[float, float] = (0.0, 0.0),
    mat_idx: int = 0,
    z_fn=None,
) -> None:
    """Vòng xuyến hộp chữ nhật đặc kín 2-manifold $T^2$ (`open_edges = 0`, `non_manifold = 0`)."""
    uv_lay = bm.loops.layers.uv.verify()
    cx, cy = center_xy
    quad_rings = []
    for i in range(n_seg):
        ang = (2.0 * math.pi * i) / n_seg
        ca, sa = math.cos(ang), math.sin(ang)
        xi, yi = cx + r_in * ca, cy + r_in * sa
        xo, yo = cx + r_out * ca, cy + r_out * sa
        zi = z_fn(xi, yi) if z_fn else 0.0
        zo = z_fn(xo, yo) if z_fn else 0.0
        # 4 đỉnh mặt cắt: trong-dưới, ngoài-dưới, ngoài-trên, trong-trên
        v0 = bm.verts.new((xi, yi, zi + z0))
        v1 = bm.verts.new((xo, yo, zo + z0))
        v2 = bm.verts.new((xo, yo, zo + z1))
        v3 = bm.verts.new((xi, yi, zi + z1))
        quad_rings.append((v0, v1, v2, v3))

    for i in range(n_seg):
        inext = (i + 1) % n_seg
        a = quad_rings[i]
        b = quad_rings[inext]
        u0, u1 = i / n_seg * 12.0, (i + 1) / n_seg * 12.0
        for idxs in ((0, 1), (1, 2), (2, 3), (3, 0)):
            p0, p1 = idxs
            f = bm.faces.new((a[p0], b[p0], b[p1], a[p1]))
            f.material_index = mat_idx
            for lp, uvc in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))):
                lp[uv_lay].uv = uvc


def _add_oriented_box_to_bm(
    bm: bmesh.types.BMesh,
    center: Vector,
    ax_x: Vector,
    ax_y: Vector,
    ax_z: Vector,
    half_extents: tuple[float, float, float],
    mat_idx: int = 0,
) -> None:
    uv_lay = bm.loops.layers.uv.verify()
    hx, hy, hz = half_extents
    vs = []
    for sz in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sx in (-1.0, 1.0):
                p = center + ax_x * (sx * hx) + ax_y * (sy * hy) + ax_z * (sz * hz)
                vs.append(bm.verts.new(p))
    faces_idx = [
        (0, 2, 3, 1),
        (4, 5, 7, 6),
        (0, 1, 5, 4),
        (2, 6, 7, 3),
        (0, 4, 6, 2),
        (1, 3, 7, 5),
    ]
    for f4 in faces_idx:
        f = bm.faces.new([vs[k] for k in f4])
        f.material_index = mat_idx
        for lp, uvc in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            lp[uv_lay].uv = uvc


def _add_futhark_glyphs_ring(
    bm: bmesh.types.BMesh,
    center_sxy: tuple[float, float],
    radius_mid: float,
    n_glyphs: int,
    radial_h: float,
    tang_w: float,
    stroke_w: float,
    z_lift_fn,
    thick: float = 0.045,
    mat_idx: int = 0,
) -> None:
    csx, csy = center_sxy
    for k in range(n_glyphs):
        ang = (2.0 * math.pi * k) / n_glyphs
        ca, sa = math.cos(ang), math.sin(ang)
        strokes = FUTHARK_GLYPHS[(k * 5 + 3) % len(FUTHARK_GLYPHS)]
        for x0, y0, x1, y1 in strokes:
            # x: tiếp tuyến, y: hướng tâm
            mx_t = 0.5 * (x0 + x1) * tang_w
            my_r = 0.5 * (y0 + y1) * radial_h
            dx_t = (x1 - x0) * tang_w
            dy_r = (y1 - y0) * radial_h
            seg_len = math.hypot(dx_t, dy_r)
            if seg_len < 1e-4:
                continue

            # Chuyển sang (sx, sy) rồi Blender World
            # Vector hướng tâm r_hat = (ca, sa), vector tiếp tuyến t_hat = (-sa, ca)
            sx_p = csx + (radius_mid + my_r) * ca - mx_t * sa
            sy_p = csy + (radius_mid + my_r) * sa + mx_t * ca
            wz = z_lift_fn(sx_p, sy_p)
            p_c = Vector(lay.s2w(sx_p, sy_p, wz))

            # Hướng dọc nét trong (sx, sy)
            dsx = dy_r * ca - dx_t * sa
            dsy = dy_r * sa + dx_t * ca
            dir_w = Vector(lay.s2w(dsx, dsy, 0.0)).normalized()
            up_w = Vector((0.0, 0.0, 1.0))
            lat_w = up_w.cross(dir_w).normalized()
            _add_oriented_box_to_bm(
                bm,
                p_c,
                dir_w,
                lat_w,
                up_w,
                (0.5 * seg_len + 0.35 * stroke_w, 0.5 * stroke_w, 0.5 * thick),
                mat_idx=mat_idx,
            )


# ==============================================================================
# 3. DỰNG ĐẾ ĐĨA TRÒN VIỀN ĐỒNG CỔ TỰ, ĐỊA HÌNH CỎ RÊU & 3 VÒNG TRẬN ĐỒ CỔ TỰ
# ==============================================================================

def build_base_terrain_and_runes(ctx: Ctx, parent: bpy.types.Object) -> None:
    scene = ctx.scene
    m = ctx.mats

    # 3.1. Khối Đế Đĩa Tròn Viền Đồng Cổ Tự (`SSA_base_disc`, 100% 2-manifold $S^2$, Ø 72 m)
    # Profile từ r_min = 0.25 m trong lòng đế ra tới R_BASE = 36.00 m rồi vòng xuống z = 0.00 m:
    # Mặt trong r <= 32.54 m hạ xuống z = 1.84 m để tách khỏi đáy `SSA_ground_turf` (z_bot = 1.91 m -> overlap == 0!).
    bm_base = bmesh.new()
    prof_base = [
        (0.35, 0.00, 0),
        (35.88, 0.00, 0),
        (36.00, 0.14, 0),
        (36.00, 1.08, 0),
        (35.82, 1.24, 0),
        (35.82, 1.84, 0),
        (35.64, 2.00, 0),  # Đỉnh gờ đồng ngoài
        (35.48, 2.00, 0),
        (35.42, 1.93, 1),  # Đáy lòng rãnh đá đen khắc cổ tự (mat 1 = rune_bed)
        (32.72, 1.93, 1),
        (32.66, 2.00, 0),  # Gờ đồng trong sát chân vòm
        (32.56, 2.00, 0),
        (32.54, 1.84, 0),  # Lòng chảo trong đỡ địa hình (cách đáy địa hình +7 cm)
        (0.35, 1.84, 0),
    ]
    _add_revolved_profile_2manifold(bm_base, prof_base, n_seg=160, uv_scale=0.14)
    _link_bmesh_object(scene, bm_base, "SSA_base_disc", [m["base_bronze"], m["rune_bed"]], parent, smooth=True)

    # 3.2. Chuỗi 96 Cổ Tự Elder Futhark Phát Sáng Xanh Ngọc – Vàng Ấm chạy trọn 360° (`SSA_rune_ring_outer`)
    bm_rout = bmesh.new()
    # Chỉ viền vàng ấm ngoài & trong + chỉ xanh băng
    _add_closed_tube_ring(bm_rout, 35.40, 35.56, 2.004, 2.048, n_seg=160, mat_idx=1)  # gold
    _add_closed_tube_ring(bm_rout, 35.22, 35.33, 1.935, 1.985, n_seg=160, mat_idx=0)  # cyan
    _add_closed_tube_ring(bm_rout, 32.82, 32.94, 1.935, 1.985, n_seg=160, mat_idx=0)  # cyan
    _add_closed_tube_ring(bm_rout, 32.64, 32.78, 2.004, 2.048, n_seg=160, mat_idx=1)  # gold
    _add_futhark_glyphs_ring(
        bm_rout,
        center_sxy=(0.0, 0.0),
        radius_mid=34.08,
        n_glyphs=lay.N_OUTER_RUNES,
        radial_h=1.78,
        tang_w=1.22,
        stroke_w=0.145,
        z_lift_fn=lambda _sx, _sy: 1.965,
        thick=0.055,
        mat_idx=0,
    )
    _link_bmesh_object(scene, bm_rout, "SSA_rune_ring_outer", [m["rune_cyan"], m["rune_gold"]], parent, smooth=False)

    # 3.3. Khối Địa Hình Đồi Cỏ Xanh Salisbury, Gò Đất Rễ Sồi & Thềm Làng Cổ Celtic (`SSA_ground_turf`, lưới mịn `256 x 56` 100% 2-manifold $S^2$)
    bm_turf = bmesh.new()
    uv_t = bm_turf.loops.layers.uv.new("UVMap")
    n_az = 256
    radii_f = [round(0.025 + 0.975 * (k / 55.0), 5) for k in range(56)]
    z_bot_turf = 1.91

    v_top_c = bm_turf.verts.new(lay.s2w(0.0, 0.0, lay.terrain_height_sxy(0.0, 0.0)))
    v_bot_c = bm_turf.verts.new((0.0, 0.0, z_bot_turf))

    top_rings = []
    for rf in radii_f:
        rr = rf * lay.R_TERRAIN_MAX
        row = []
        for ia in range(n_az):
            ang = (2.0 * math.pi * ia) / n_az
            sx = rr * math.cos(ang)
            sy = rr * math.sin(ang)
            zz = lay.terrain_height_sxy(sx, sy)
            v = bm_turf.verts.new(lay.s2w(sx, sy, zz))
            row.append((v, 0.5 + sx / (2.0 * lay.R_TERRAIN_MAX), 0.5 + sy / (2.0 * lay.R_TERRAIN_MAX)))
        top_rings.append(row)

    bot_rim = []
    for ia in range(n_az):
        ang = (2.0 * math.pi * ia) / n_az
        sx = lay.R_TERRAIN_MAX * math.cos(ang)
        sy = lay.R_TERRAIN_MAX * math.sin(ang)
        v = bm_turf.verts.new(lay.s2w(sx, sy, z_bot_turf))
        bot_rim.append(v)

    # Quạt tâm mặt trên
    for ia in range(n_az):
        ian = (ia + 1) % n_az
        va, ua, vva = top_rings[0][ia]
        vb, ub, vvb = top_rings[0][ian]
        f = bm_turf.faces.new((v_top_c, va, vb))
        for lp, uvc in zip(f.loops, ((0.5, 0.5), (ua, vva), (ub, vvb))):
            lp[uv_t].uv = uvc

    # Các dải vòng mặt trên
    for ir in range(len(top_rings) - 1):
        r0 = top_rings[ir]
        r1 = top_rings[ir + 1]
        for ia in range(n_az):
            ian = (ia + 1) % n_az
            f = bm_turf.faces.new((r0[ia][0], r1[ia][0], r1[ian][0], r0[ian][0]))
            for lp, item in zip(f.loops, (r0[ia], r1[ia], r1[ian], r0[ian])):
                lp[uv_t].uv = (item[1], item[2])

    # Thành đứng ngoài rìa & quạt đáy phẳng z = 1.91 m
    outer_top = top_rings[-1]
    for ia in range(n_az):
        ian = (ia + 1) % n_az
        fs = bm_turf.faces.new((outer_top[ia][0], bot_rim[ia], bot_rim[ian], outer_top[ian][0]))
        for lp in fs.loops:
            lp[uv_t].uv = (outer_top[ia][1], outer_top[ia][2])
        fb = bm_turf.faces.new((v_bot_c, bot_rim[ian], bot_rim[ia]))
        for lp in fb.loops:
            lp[uv_t].uv = (0.5, 0.5)

    _link_bmesh_object(scene, bm_turf, "SSA_ground_turf", [m["turf"]], parent, smooth=True)

    # 3.4. Ba Vòng Tròn Ma Pháp Bảo Vệ Cân Đối Đồng Tâm Trên Thảm Cỏ Rêu (`SSA_rune_ring_sanctum_outer`, `mid`, `inner`)
    def _w_z_fn(wx: float, wy: float) -> float:
        return lay.terrain_height_world(wx, wy)

    def _s_z_fn(sx: float, sy: float) -> float:
        return float(lay.terrain_height_sxy(sx, sy)) + 0.032

    disc_wxy = (0.0, 0.0)
    sanc_wxy = lay.s2w(lay.SANCTUM_SX, lay.SANCTUM_SY, 0.0)[:2]

    # Vòng 1 — Đại Kết Giới Bảo Vệ Ngoài (`R = 30,25 m`, đồng tâm tuyệt đối `(0, 0)`, chạy trọn 360° ôm cả Vòng Đá Ngoại Vi & Làng!)
    bm_sr1 = bmesh.new()
    _add_closed_tube_ring(bm_sr1, lay.R_WARD_RUNE_OUTER + 0.48, lay.R_WARD_RUNE_OUTER + 0.62, 0.008, 0.048, 160, disc_wxy, 0, _w_z_fn)
    _add_closed_tube_ring(bm_sr1, lay.R_WARD_RUNE_OUTER - 0.62, lay.R_WARD_RUNE_OUTER - 0.48, 0.008, 0.048, 160, disc_wxy, 1, _w_z_fn)
    _add_futhark_glyphs_ring(
        bm_sr1, (0.0, 0.0), lay.R_WARD_RUNE_OUTER,
        n_glyphs=96, radial_h=0.86, tang_w=0.68, stroke_w=0.095, z_lift_fn=_s_z_fn, thick=0.040, mat_idx=0,
    )
    _link_bmesh_object(scene, bm_sr1, "SSA_rune_ring_sanctum_outer", [m["rune_cyan"], m["rune_gold"]], parent, smooth=False)

    # Vòng 2 — Đại Kết Giới Bảo Vệ Trong Vòng Đá (`R = 25,55 m`, đồng tâm tuyệt đối `(0, 0)`) + Sao Kỷ Hà 16 Đỉnh Đối Xứng 360°!
    bm_sr2 = bmesh.new()
    _add_closed_tube_ring(bm_sr2, lay.R_WARD_RUNE_MID + 0.46, lay.R_WARD_RUNE_MID + 0.58, 0.008, 0.046, 144, disc_wxy, 0, _w_z_fn)
    _add_closed_tube_ring(bm_sr2, lay.R_WARD_RUNE_MID - 0.58, lay.R_WARD_RUNE_MID - 0.46, 0.008, 0.046, 144, disc_wxy, 1, _w_z_fn)
    # Vành phụ kỷ hà ở R = 26,82 m (nằm gọn phía trong chân trụ cự thạch ngoại vi R = 28,10 m -> 0 cắt xuyên đá!)
    r_star_outer = 26.82
    _add_closed_tube_ring(bm_sr2, r_star_outer - 0.06, r_star_outer + 0.06, 0.008, 0.042, 144, disc_wxy, 0, _w_z_fn)
    _add_futhark_glyphs_ring(
        bm_sr2, (0.0, 0.0), lay.R_WARD_RUNE_MID,
        n_glyphs=80, radial_h=0.78, tang_w=0.60, stroke_w=0.088, z_lift_fn=_s_z_fn, thick=0.038, mat_idx=0,
    )
    # 16 cặp dây cung sao ma pháp đối xứng tuyệt đối 360° quanh gốc `(0, 0)` giữa R = 26,80 m và R = 26,12 m
    r_ch_in = lay.R_WARD_RUNE_MID + 0.56
    for ic in range(16):
        a0 = (2.0 * math.pi * ic) / 16.0
        for sign_c in (-1.0, 1.0):
            a1 = a0 + sign_c * (2.0 * math.pi / 16.0) * 1.50
            p_start = (r_star_outer * math.cos(a0), r_star_outer * math.sin(a0))
            p_end = (r_ch_in * math.cos(a1), r_ch_in * math.sin(a1))
            for iseg in range(6):
                t0, t1 = iseg / 6.0, (iseg + 1) / 6.0
                sx0 = p_start[0] + (p_end[0] - p_start[0]) * t0
                sy0 = p_start[1] + (p_end[1] - p_start[1]) * t0
                sx1 = p_start[0] + (p_end[0] - p_start[0]) * t1
                sy1 = p_start[1] + (p_end[1] - p_start[1]) * t1
                w0 = Vector(lay.s2w(sx0, sy0, _s_z_fn(sx0, sy0)))
                w1 = Vector(lay.s2w(sx1, sy1, _s_z_fn(sx1, sy1)))
                dv = w1 - w0
                up_v = Vector((0.0, 0.0, 1.0))
                lat_v = up_v.cross(dv.normalized()).normalized()
                _add_oriented_box_to_bm(bm_sr2, 0.5 * (w0 + w1), dv.normalized(), lat_v, up_v, (0.5 * dv.length + 0.02, 0.044, 0.018), mat_idx=0)
    _link_bmesh_object(scene, bm_sr2, "SSA_rune_ring_sanctum_mid", [m["rune_cyan"], m["rune_gold"]], parent, smooth=False)

    # Vòng 3 — Trận Đồ Đàn Tế Nội Vi (`R = 9,85 m`, đồng tâm quanh Bệ Rương Tinh Thể, chìm tự nhiên dưới gò đất rễ Sồi Avalon!)
    def _oak_bury_sxy(sx_p: float, sy_p: float) -> float:
        d_oak = math.hypot(sx_p - lay.OAK_SX, sy_p - lay.OAK_SY)
        return 0.68 * max(0.0, min(1.0, (9.05 - d_oak) / 1.25))

    def _w_z_inner(wx: float, wy: float) -> float:
        sx_p, sy_p = lay.w2s(wx, wy)
        return float(lay.terrain_height_sxy(sx_p, sy_p)) - _oak_bury_sxy(float(sx_p), float(sy_p))

    def _s_z_inner(sx_p: float, sy_p: float) -> float:
        return float(lay.terrain_height_sxy(sx_p, sy_p)) + 0.032 - _oak_bury_sxy(sx_p, sy_p)

    bm_sr3 = bmesh.new()
    _add_closed_tube_ring(bm_sr3, lay.R_SANCTUM_RUNE_INNER + 0.44, lay.R_SANCTUM_RUNE_INNER + 0.56, 0.008, 0.048, 120, sanc_wxy, 1, _w_z_inner)
    _add_closed_tube_ring(bm_sr3, lay.R_SANCTUM_RUNE_INNER - 0.56, lay.R_SANCTUM_RUNE_INNER - 0.44, 0.008, 0.048, 120, sanc_wxy, 0, _w_z_inner)
    r_altar_in = 6.35
    _add_closed_tube_ring(bm_sr3, r_altar_in - 0.06, r_altar_in + 0.06, 0.008, 0.042, 96, sanc_wxy, 0, _w_z_inner)
    _add_futhark_glyphs_ring(
        bm_sr3, (lay.SANCTUM_SX, lay.SANCTUM_SY), lay.R_SANCTUM_RUNE_INNER,
        n_glyphs=48, radial_h=0.76, tang_w=0.56, stroke_w=0.085, z_lift_fn=_s_z_inner, thick=0.040, mat_idx=1,
    )
    r_in_outer = lay.R_SANCTUM_RUNE_INNER - 0.54
    for ic in range(12):
        a0 = (2.0 * math.pi * ic) / 12.0
        for sign_c in (-1.0, 1.0):
            a1 = a0 + sign_c * (2.0 * math.pi / 12.0) * 1.50
            p_start = (lay.SANCTUM_SX + r_in_outer * math.cos(a0), lay.SANCTUM_SY + r_in_outer * math.sin(a0))
            p_end = (lay.SANCTUM_SX + r_altar_in * math.cos(a1), lay.SANCTUM_SY + r_altar_in * math.sin(a1))
            for iseg in range(5):
                t0, t1 = iseg / 5.0, (iseg + 1) / 5.0
                sx0 = p_start[0] + (p_end[0] - p_start[0]) * t0
                sy0 = p_start[1] + (p_end[1] - p_start[1]) * t0
                sx1 = p_start[0] + (p_end[0] - p_start[0]) * t1
                sy1 = p_start[1] + (p_end[1] - p_start[1]) * t1
                w0 = Vector(lay.s2w(sx0, sy0, _s_z_inner(sx0, sy0)))
                w1 = Vector(lay.s2w(sx1, sy1, _s_z_inner(sx1, sy1)))
                dv = w1 - w0
                up_v = Vector((0.0, 0.0, 1.0))
                lat_v = up_v.cross(dv.normalized()).normalized()
                _add_oriented_box_to_bm(bm_sr3, 0.5 * (w0 + w1), dv.normalized(), lat_v, up_v, (0.5 * dv.length + 0.02, 0.038, 0.016), mat_idx=0)
    _link_bmesh_object(scene, bm_sr3, "SSA_rune_ring_inner", [m["rune_cyan"], m["rune_gold"]], parent, smooth=False)


# ==============================================================================
# 4. VÒNG CỰ THẠCH STONEHENGE, DẦM ĐÁ NGANG TRILITHONS & TRỤ ĐÁ LAM NỘI VI
# ==============================================================================

def _build_chiseled_megalith_2manifold(
    scene: bpy.types.Scene,
    name: str,
    center_w: Vector,
    yaw_w: float,
    width_x: float,
    thick_y: float,
    z_bot_rel: float,
    z_top_rel: float,
    mat: bpy.types.Material,
    parent: bpy.types.Object,
    seed: float,
    taper: float = 0.86,
    tilt_rad: float = 0.0,
    flat_top_seat: bool = True,
) -> bpy.types.Object:
    """Dựng khối đá nguyên khối vát cạnh tự nhiên 2-manifold $S^2$ (`open_edges = 0`, `non_manifold = 0`),
    UV dọc `v = 0..1` để chân đá lên rêu ẩm và đỉnh đá lên địa y xám phong hóa."""
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    n_col = 16
    n_row = 11
    ca, sa = math.cos(yaw_w), math.sin(yaw_w)
    ct, st = math.cos(tilt_rad), math.sin(tilt_rad)

    # 6 mặt phẳng chẻ đá ngẫu nhiên cố định theo seed để tạo diện vát tự nhiên không giống khối hộp tròn đều
    planes = [
        (math.cos(seed * 1.7 + k * 1.047), math.sin(seed * 1.7 + k * 1.047), 0.14 * math.sin(seed * 2.3 + k))
        for k in range(6)
    ]

    def xform(lx: float, ly: float, lz: float) -> Vector:
        # Nghiêng nhẹ quanh X cục bộ nếu là trụ đá lam cổ
        ly_t = ly * ct - lz * st
        lz_t = ly * st + lz * ct
        wx = center_w.x + lx * ca - ly_t * sa
        wy = center_w.y + lx * sa + ly_t * ca
        wz = center_w.z + lz_t
        return Vector((wx, wy, wz))

    v_bot = bm.verts.new(xform(0.0, 0.0, z_bot_rel))
    v_top = bm.verts.new(xform(0.0, 0.0, z_top_rel))

    rings = []
    for ir in range(n_row):
        vf = ir / (n_row - 1)
        lz = z_bot_rel + (z_top_rel - z_bot_rel) * vf
        tap = 1.0 - (1.0 - taper) * (vf ** 1.1)
        # Vuốt vát nhẹ ở đỉnh & chân trụ
        chamfer = 0.90 if ir in (0, n_row - 1) else (0.97 if ir in (1, n_row - 2) else 1.0)
        hx = 0.5 * width_x * tap * chamfer
        hy = 0.5 * thick_y * tap * chamfer
        row = []
        for ic in range(n_col):
            ang = (2.0 * math.pi * ic) / n_col
            cx_u = math.cos(ang)
            sy_u = math.sin(ang)
            # Siêu elip bậc 4 (chữ nhật vát góc tự nhiên)
            denom = (abs(cx_u) ** 3.6 + abs(sy_u) ** 3.6) ** (1.0 / 3.6)
            lx = (cx_u / denom) * hx
            ly = (sy_u / denom) * hy

            # Biến thiên diện vát đá phong hóa tự nhiên mạnh hơn (tắt ở vòng đỉnh nếu đỡ xà ngang; riêng trụ lẻ/gãy tạo mỏm đá mẻ tự nhiên!)
            if not (flat_top_seat and ir >= n_row - 2):
                crag = 0.0
                for px_n, py_n, pz_n in planes:
                    d_pl = px_n * cx_u + py_n * sy_u + pz_n * (vf - 0.5) * 2.0
                    crag += 0.056 * math.tanh(d_pl * 2.6)
                crag += 0.042 * math.sin(ang * 3.0 + vf * 5.2 + seed) + 0.024 * math.cos(ang * 5.0 - vf * 7.4 - seed)
                lx *= (1.0 + crag)
                ly *= (1.0 + crag * 1.18)
                if ir == n_row - 1 and not flat_top_seat:
                    lz_j = lz + 0.22 * math.sin(ang * 1.0 + seed * 1.7) + 0.11 * math.cos(ang * 2.0 - seed)
                elif ir != 0:
                    lz_j = lz + 0.06 * math.sin(ang * 2.0 + seed * 1.9) * math.sin(vf * math.pi)
                else:
                    lz_j = lz
            else:
                lz_j = lz

            row.append((bm.verts.new(xform(lx, ly, lz_j)), ic / n_col * 2.0, vf))
        rings.append(row)

    for ic in range(n_col):
        icn = (ic + 1) % n_col
        fb = bm.faces.new((v_bot, rings[0][icn][0], rings[0][ic][0]))
        for lp in fb.loops:
            lp[uv_lay].uv = (0.5, 0.02)
        ft = bm.faces.new((rings[-1][ic][0], rings[-1][icn][0], v_top))
        for lp in ft.loops:
            lp[uv_lay].uv = (0.5, 0.96)

    for ir in range(n_row - 1):
        r0, r1 = rings[ir], rings[ir + 1]
        for ic in range(n_col):
            icn = (ic + 1) % n_col
            u0, u1 = (ic / n_col) * 2.0, ((ic + 1) / n_col) * 2.0
            f = bm.faces.new((r0[ic][0], r0[icn][0], r1[icn][0], r1[ic][0]))
            for lp, uvc in zip(f.loops, ((u0, r0[ic][2]), (u1, r0[ic][2]), (u1, r1[ic][2]), (u0, r1[ic][2]))):
                lp[uv_lay].uv = uvc

    return _link_bmesh_object(scene, bm, name, [mat], parent, smooth=True)


def _build_curved_lintel_2manifold(
    scene: bpy.types.Scene,
    name: str,
    deg_a: float,
    deg_b: float,
    radius: float,
    z_bot_abs: float,
    z_top_abs: float,
    radial_w: float,
    overhang_m: float,
    mat: bpy.types.Material,
    parent: bpy.types.Object,
    seed: float,
    polar_fn=None,
) -> bpy.types.Object:
    """Dầm đá ngang Trilithon uốn cong nhẹ theo cung vòng tròn, vát cạnh đá tự nhiên, kín 100% 2-manifold $S^2$."""
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    p_fn = polar_fn if polar_fn is not None else lay.sanctum_polar_sxy

    # Chuẩn hóa chênh lệch góc ngắn nhất quanh vòng tròn (-180..+180)
    d_span = ((deg_b - deg_a + 180.0) % 360.0) - 180.0
    extra_deg = math.degrees(overhang_m / max(radius, 1.0)) * (1.0 if d_span >= 0 else -1.0)
    d0 = deg_a - extra_deg
    d1 = deg_a + d_span + extra_deg

    n_len = 12
    n_sec = 14
    h_lintel = z_top_abs - z_bot_abs
    hw = 0.5 * radial_w
    hh = 0.5 * h_lintel
    zc = 0.5 * (z_bot_abs + z_top_abs)

    def arc_pt(t_u: float, dr: float, dz: float) -> Vector:
        deg = d0 + (d1 - d0) * t_u
        sx, sy = p_fn(deg, radius + dr)
        return Vector(lay.s2w(sx, sy, zc + dz))

    v_cap0 = bm.verts.new(arc_pt(0.0, 0.0, 0.0))
    v_cap1 = bm.verts.new(arc_pt(1.0, 0.0, 0.0))

    slices = []
    for il in range(n_len):
        tu = il / (n_len - 1)
        end_chamf = 0.88 if il in (0, n_len - 1) else (0.97 if il in (1, n_len - 2) else 1.0)
        row = []
        for isec in range(n_sec):
            ang = (2.0 * math.pi * isec) / n_sec
            ca, sa = math.cos(ang), math.sin(ang)
            # Mặt cắt chữ nhật vát gờ sắc cạnh bậc 8 để dầm đá ngang vuông vức hùng vĩ như phiến cự thạch thật!
            denom = (abs(ca) ** 8.0 + abs(sa) ** 8.0) ** (1.0 / 8.0)
            dr = (ca / denom) * hw * end_chamf
            dz = (sa / denom) * hh * end_chamf
            # Giữ đáy phẳng sạch để không chạm đỉnh trụ bên dưới (`BVH overlap == 0`)
            if sa > -0.65 and il not in (0, n_len - 1):
                jag = 1.0 + 0.038 * math.sin(ang * 3.0 + tu * 6.0 + seed) + 0.022 * math.cos(ang * 5.0 - tu * 8.0)
                dr *= jag
                if sa > 0.2:
                    dz *= (1.0 + 0.045 * math.sin(tu * math.pi * 3.0 + seed))
            row.append((bm.verts.new(arc_pt(tu, dr, dz)), tu * 2.2, 0.35 + 0.55 * (0.5 + 0.5 * sa)))
        slices.append(row)

    for isec in range(n_sec):
        isn = (isec + 1) % n_sec
        # Kiểm hướng pháp tuyến hai đầu hồi
        f0 = bm.faces.new((v_cap0, slices[0][isn][0], slices[0][isec][0]))
        f1 = bm.faces.new((slices[-1][isec][0], slices[-1][isn][0], v_cap1))
        for f in (f0, f1):
            for lp in f.loops:
                lp[uv_lay].uv = (0.5, 0.65)

    for il in range(n_len - 1):
        s0, s1 = slices[il], slices[il + 1]
        for isec in range(n_sec):
            isn = (isec + 1) % n_sec
            f = bm.faces.new((s0[isec][0], s0[isn][0], s1[isn][0], s1[isec][0]))
            for lp, it in zip(f.loops, (s0[isec], s0[isn], s1[isn], s1[isec])):
                lp[uv_lay].uv = (it[1], it[2])

    return _link_bmesh_object(scene, bm, name, [mat], parent, smooth=True)


def _build_fallen_megalith_2manifold(
    scene: bpy.types.Scene,
    name: str,
    sx: float,
    sy: float,
    yaw_w: float,
    length_m: float,
    width_m: float,
    thick_m: float,
    pitch_rad: float,
    roll_rad: float,
    mat: bpy.types.Material,
    parent: bpy.types.Object,
    seed: float,
) -> bpy.types.Object:
    """Phiến cự thạch / xà đá cổ đổ nằm hoặc cắm nghiêng vùi một phần vào thảm cỏ rêu (`2-manifold` $S^2$ tuyệt đối!)."""
    gz = float(lay.terrain_height_sxy(sx, sy))
    wx, wy, _ = lay.s2w(sx, sy, 0.0)
    # Dựng phiến đá dọc trục Z cục bộ rồi xoay nằm (~90° - pitch) và dìm ~38% chiều dày vào mặt cỏ để đằm chắc tự nhiên
    ob = _build_chiseled_megalith_2manifold(
        scene,
        name,
        Vector((0.0, 0.0, 0.0)),
        0.0,
        width_x=width_m,
        thick_y=thick_m,
        z_bot_rel=-0.5 * length_m,
        z_top_rel=+0.5 * length_m,
        mat=mat,
        parent=parent,
        seed=seed,
        taper=0.90,
        tilt_rad=0.0,
        flat_top_seat=False,
    )
    rot_m = (
        Matrix.Translation((wx, wy, gz + 0.26 * thick_m))
        @ Matrix.Rotation(yaw_w, 4, "Z")
        @ Matrix.Rotation(math.pi * 0.5 - pitch_rad, 4, "X")
        @ Matrix.Rotation(roll_rad, 4, "Y")
    )
    ob.data.transform(rot_m)
    ob.data.update()
    return ob


def build_stonehenge_circle(ctx: Ctx, parent: bpy.types.Object) -> None:
    scene = ctx.scene
    m = ctx.mats

    pillar_tops: dict[int, float] = {}
    pillar_radii: dict[int, float] = {}
    pillar_degs: dict[int, float] = {}

    lintel_bearers = {
        p_id
        for _, pa, pb, _, _ in (*lay.SARSEN_LINTEL_SPECS, *lay.OUTER_SARSEN_LINTEL_SPECS)
        for p_id in (pa, pb)
    }

    for idx, deg_s, rad, w_tang, thk_rad, h_p, yaw_jit, tilt_deg in lay.SARSEN_PILLAR_SPECS:
        sx, sy = lay.sanctum_polar_sxy(deg_s, rad)
        gz = float(lay.terrain_height_sxy(sx, sy))
        pos_w = Vector(lay.s2w(sx, sy, gz))
        yaw_w = lay.yaw_s2w(math.radians(-deg_s + yaw_jit))
        has_lintel = idx in lintel_bearers
        z_top_abs = gz + h_p
        pillar_tops[idx] = z_top_abs
        pillar_radii[idx] = rad
        pillar_degs[idx] = deg_s

        _build_chiseled_megalith_2manifold(
            scene,
            f"SSA_sarsen_pillar_{idx}",
            pos_w,
            yaw_w,
            width_x=w_tang,
            thick_y=thk_rad,
            z_bot_rel=-0.45,
            z_top_rel=h_p,
            mat=m["sarsen"],
            parent=parent,
            seed=10.0 + idx * 3.17,
            taper=0.84 + 0.05 * math.sin(idx * 1.9),
            tilt_rad=0.0 if has_lintel else math.radians(tilt_deg),
            flat_top_seat=has_lintel,
        )

    adj_inner: dict[int, set[int]] = {}
    for _, pa, pb, _, _ in lay.SARSEN_LINTEL_SPECS:
        adj_inner.setdefault(pa, set()).add(pb)
        adj_inner.setdefault(pb, set()).add(pa)
    vis_in: set[int] = set()
    seat_inner: dict[int, float] = {}
    for p_root in adj_inner:
        if p_root in vis_in:
            continue
        comp = []
        stk = [p_root]
        while stk:
            cur = stk.pop()
            if cur in vis_in:
                continue
            vis_in.add(cur)
            comp.append(cur)
            stk.extend(adj_inner[cur] - vis_in)
        z_mx = max(pillar_tops[p_c] for p_c in comp)
        for p_c in comp:
            seat_inner[p_c] = z_mx

    for p_i, z_seat in seat_inner.items():
        ob_p = scene.objects.get(f"SSA_sarsen_pillar_{p_i}")
        cur_top = pillar_tops[p_i]
        target_top = z_seat - 0.012
        if ob_p is not None and abs(target_top - cur_top) > 1e-4:
            gz_p = ob_p.location.z
            scale_z = (target_top - (gz_p - 0.45)) / (cur_top - (gz_p - 0.45))
            for v in ob_p.data.vertices:
                v.co.z = -0.45 + (v.co.z + 0.45) * scale_z
            ob_p.data.update()
            pillar_tops[p_i] = target_top

    for l_idx, pa, pb, l_thk, ovh in lay.SARSEN_LINTEL_SPECS:
        z_seat = seat_inner[pa]
        deg_span = ((pillar_degs[pb] - pillar_degs[pa] + 180.0) % 360.0) - 180.0
        sgn = 1.0 if deg_span >= 0 else -1.0
        ovh_a = -0.05 if len(adj_inner[pa]) > 1 else ovh
        ovh_b = -0.05 if len(adj_inner[pb]) > 1 else ovh
        r_mid = 0.5 * (pillar_radii[pa] + pillar_radii[pb])
        d_start = pillar_degs[pa] - math.degrees(ovh_a / r_mid) * sgn
        d_end = pillar_degs[pa] + deg_span + math.degrees(ovh_b / r_mid) * sgn
        _build_curved_lintel_2manifold(
            scene,
            f"SSA_sarsen_lintel_{l_idx}",
            d_start,
            d_end,
            radius=r_mid,
            z_bot_abs=z_seat + 0.004,
            z_top_abs=z_seat + l_thk,
            radial_w=1.56,
            overhang_m=0.0,
            mat=m["sarsen"],
            parent=parent,
            seed=80.0 + l_idx * 4.3,
        )

    for b_idx, deg_s, rad, w_t, thk_r, h_b, tilt_deg in lay.BLUESTONE_SPECS:
        sx, sy = lay.sanctum_polar_sxy(deg_s, rad)
        gz = float(lay.terrain_height_sxy(sx, sy))
        pos_w = Vector(lay.s2w(sx, sy, gz))
        yaw_w = lay.yaw_s2w(math.radians(-deg_s + 4.0 * math.sin(b_idx * 2.3)))
        _build_chiseled_megalith_2manifold(
            scene,
            f"SSA_bluestone_{b_idx}",
            pos_w,
            yaw_w,
            width_x=w_t,
            thick_y=thk_r,
            z_bot_rel=-0.38,
            z_top_rel=h_b,
            mat=m["bluestone"],
            parent=parent,
            seed=210.0 + b_idx * 5.1,
            taper=0.81,
            tilt_rad=math.radians(tilt_deg),
            flat_top_seat=False,
        )

    # ---- ĐẠI VÒNG CỰ THẠCH STONEHENGE NGOẠI VI TỰ NHIÊN (`Stonehenge Salisbury` 360°: xà liên hoàn + trụ lẻ + trụ cụt + đá đổ!) ----
    for idx, deg_d, rad, w_tang, thk_rad, h_p, yaw_jit, tilt_deg in lay.OUTER_SARSEN_PILLAR_SPECS:
        sx, sy = lay.disc_polar_sxy(deg_d, rad)
        gz = float(lay.terrain_height_sxy(sx, sy))
        pos_w = Vector(lay.s2w(sx, sy, gz))
        yaw_w = lay.yaw_s2w(math.radians(-deg_d + yaw_jit))
        has_lintel = idx in lintel_bearers
        z_top_abs = gz + h_p
        pillar_tops[idx] = z_top_abs
        pillar_radii[idx] = rad
        pillar_degs[idx] = deg_d

        _build_chiseled_megalith_2manifold(
            scene,
            f"SSA_sarsen_pillar_{idx}",
            pos_w,
            yaw_w,
            width_x=w_tang,
            thick_y=thk_rad,
            z_bot_rel=-0.45,
            z_top_rel=h_p,
            mat=m["sarsen"],
            parent=parent,
            seed=110.0 + idx * 3.17,
            taper=0.83 + 0.05 * math.cos(idx * 1.7),
            tilt_rad=0.0 if has_lintel else math.radians(tilt_deg),
            flat_top_seat=has_lintel,
        )

    # Chuẩn hóa cao độ đỉnh theo từng nhóm dải xà liên hoàn (VD: 17-18-19, 24-25-26-27, 32-33-34) để các xà nối tiếp bằng mặt tự nhiên!
    adj_lintel: dict[int, set[int]] = {}
    for _, pa, pb, _, _ in lay.OUTER_SARSEN_LINTEL_SPECS:
        adj_lintel.setdefault(pa, set()).add(pb)
        adj_lintel.setdefault(pb, set()).add(pa)
    visited_p: set[int] = set()
    group_seat: dict[int, float] = {}
    for p_root in adj_lintel:
        if p_root in visited_p:
            continue
        comp = []
        stack = [p_root]
        while stack:
            cur = stack.pop()
            if cur in visited_p:
                continue
            visited_p.add(cur)
            comp.append(cur)
            stack.extend(adj_lintel[cur] - visited_p)
        z_max_comp = max(pillar_tops[p_c] for p_c in comp)
        for p_c in comp:
            group_seat[p_c] = z_max_comp

    for p_i, z_seat in group_seat.items():
        ob_p = scene.objects.get(f"SSA_sarsen_pillar_{p_i}")
        cur_top = pillar_tops[p_i]
        target_top = z_seat - 0.012
        if ob_p is not None and abs(target_top - cur_top) > 1e-4:
            gz_p = ob_p.location.z
            scale_z = (target_top - (gz_p - 0.45)) / (cur_top - (gz_p - 0.45))
            for v in ob_p.data.vertices:
                v.co.z = -0.45 + (v.co.z + 0.45) * scale_z
            ob_p.data.update()
            pillar_tops[p_i] = target_top

    for l_idx, pa, pb, l_thk, ovh in lay.OUTER_SARSEN_LINTEL_SPECS:
        z_seat = group_seat[pa]
        # Với trụ trung gian đỡ 2 xà liên tiếp (như 18, 25, 26, 33), thu nhẹ overhang đầu trong để 2 xà nối khít mà không giao cắt nhau (`BVH overlap == 0`!)
        deg_span = ((pillar_degs[pb] - pillar_degs[pa] + 180.0) % 360.0) - 180.0
        sgn = 1.0 if deg_span >= 0 else -1.0
        shared_a = len(adj_lintel[pa]) > 1
        shared_b = len(adj_lintel[pb]) > 1
        r_mid = 0.5 * (pillar_radii[pa] + pillar_radii[pb])
        ovh_a = -0.04 if shared_a else ovh
        ovh_b = -0.04 if shared_b else ovh
        d_start = pillar_degs[pa] - math.degrees(ovh_a / r_mid) * sgn
        d_end = pillar_degs[pa] + deg_span + math.degrees(ovh_b / r_mid) * sgn
        _build_curved_lintel_2manifold(
            scene,
            f"SSA_sarsen_lintel_{l_idx}",
            d_start,
            d_end,
            radius=r_mid,
            z_bot_abs=z_seat + 0.004,
            z_top_abs=z_seat + l_thk,
            radial_w=1.48,
            overhang_m=0.0,
            mat=m["sarsen"],
            parent=parent,
            seed=180.0 + l_idx * 4.3,
            polar_fn=lay.disc_polar_sxy,
        )

    for b_idx, deg_d, rad, w_t, thk_r, h_b, tilt_deg in lay.OUTER_BLUESTONE_SPECS:
        sx, sy = lay.disc_polar_sxy(deg_d, rad)
        gz = float(lay.terrain_height_sxy(sx, sy))
        pos_w = Vector(lay.s2w(sx, sy, gz))
        yaw_w = lay.yaw_s2w(math.radians(-deg_d + 5.5 * math.cos(b_idx * 1.9)))
        _build_chiseled_megalith_2manifold(
            scene,
            f"SSA_bluestone_{b_idx}",
            pos_w,
            yaw_w,
            width_x=w_t,
            thick_y=thk_r,
            z_bot_rel=-0.38,
            z_top_rel=h_b,
            mat=m["bluestone"],
            parent=parent,
            seed=310.0 + b_idx * 4.7,
            taper=0.82,
            tilt_rad=math.radians(tilt_deg),
            flat_top_seat=False,
        )

    # 10 Phiến Cự Thạch Đổ Nằm / Chìm Nửa Thân Trên Thảm Cỏ (`SSA_fallen_stone_0..9`)
    for f_idx, mode_f, deg_f, rad_f, len_f, wid_f, thk_f, yaw_off, pitch_d, roll_d, use_blue in lay.FALLEN_STONE_SPECS:
        sx, sy = lay.disc_polar_sxy(deg_f, rad_f) if mode_f == "disc" else lay.sanctum_polar_sxy(deg_f, rad_f)
        yaw_w = lay.yaw_s2w(math.radians(-deg_f + yaw_off))
        _build_fallen_megalith_2manifold(
            scene,
            f"SSA_fallen_stone_{f_idx}",
            sx,
            sy,
            yaw_w,
            length_m=len_f,
            width_m=wid_f,
            thick_m=thk_f,
            pitch_rad=math.radians(pitch_d),
            roll_rad=math.radians(roll_d),
            mat=m["bluestone"] if use_blue else m["sarsen"],
            parent=parent,
            seed=420.0 + f_idx * 6.3,
        )


# ==============================================================================
# 5. BỆ RƯƠNG ĐÁ BÁT GIÁC HOA VĂN CELTIC, CHÙM RỄ XOẮN, TINH THỂ LAM & SỒI AVALON
# ==============================================================================

def _add_capped_swept_tube_2manifold(
    bm: bmesh.types.BMesh,
    pts_r: list[tuple[Vector, float]],
    n_sides: int,
    mat_idx: int = 0,
    rib_amp: float = 0.06,
    seed: float = 0.0,
) -> None:
    """Ống hữu cơ uốn cong đóng nắp nhọn 2 đầu -> 100% 2-manifold $S^2$ (`open_edges = 0`, `non_manifold = 0`)."""
    uv_lay = bm.loops.layers.uv.verify()
    frames = []
    up_ref = Vector((0.0, 0.0, 1.0))
    for i, (p, rad) in enumerate(pts_r):
        if i == 0:
            t_vec = (pts_r[1][0] - p).normalized()
        elif i == len(pts_r) - 1:
            t_vec = (p - pts_r[-2][0]).normalized()
        else:
            t_vec = (pts_r[i + 1][0] - pts_r[i - 1][0]).normalized()
        if abs(t_vec.dot(up_ref)) > 0.94:
            ref = Vector((1.0, 0.0, 0.0))
        else:
            ref = up_ref
        n_vec = t_vec.cross(ref).normalized()
        b_vec = t_vec.cross(n_vec).normalized()
        frames.append((p, rad, t_vec, n_vec, b_vec))

    v_start = bm.verts.new(frames[0][0] - frames[0][2] * (frames[0][1] * 0.45))
    v_end = bm.verts.new(frames[-1][0] + frames[-1][2] * (frames[-1][1] * 0.45))

    rings = []
    for idx_f, (p, rad, _tv, nv, bv) in enumerate(frames):
        vf = idx_f / max(len(frames) - 1, 1)
        row = []
        for k in range(n_sides):
            ang = (2.0 * math.pi * k) / n_sides + vf * 1.35
            rib = 1.0 + rib_amp * math.sin(ang * 4.0 + seed)
            pt = p + (nv * math.cos(ang) + bv * math.sin(ang)) * (rad * rib)
            row.append((bm.verts.new(pt), k / n_sides, vf * 3.0))
        rings.append(row)

    for k in range(n_sides):
        kn = (k + 1) % n_sides
        f0 = bm.faces.new((v_start, rings[0][kn][0], rings[0][k][0]))
        f0.material_index = mat_idx
        for lp in f0.loops:
            lp[uv_lay].uv = (0.5, 0.0)
        f1 = bm.faces.new((rings[-1][k][0], rings[-1][kn][0], v_end))
        f1.material_index = mat_idx
        for lp in f1.loops:
            lp[uv_lay].uv = (0.5, 1.0)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            f = bm.faces.new((r0[k][0], r0[kn][0], r1[kn][0], r1[k][0]))
            f.material_index = mat_idx
            for lp, it in zip(f.loops, (r0[k], r0[kn], r1[kn], r1[k])):
                lp[uv_lay].uv = (it[1], it[2])


def build_avalon_oak_and_chest(ctx: Ctx, parent: bpy.types.Object) -> None:
    scene = ctx.scene
    m = ctx.mats

    cx_w, cy_w, gz_c = lay.s2w(lay.CHEST_SX, lay.CHEST_SY, lay.terrain_height_sxy(lay.CHEST_SX, lay.CHEST_SY))
    rot_oct = lay.CAM_FACING_RZ + math.pi / 8.0

    # 5.1. Thềm Đá Đen Chạm 4 Bậc Thu Gọn Dưới Gầm Rễ (`SSA_chest_dais`, R = 2,82 m, 16 cạnh vát cổ kính, 2-manifold $S^2$)
    bm_dais = bmesh.new()
    prof_dais = [
        (0.22, gz_c - 0.25, 0),
        (2.80, gz_c - 0.25, 0),
        (2.82, gz_c + 0.13, 0),
        (2.50, gz_c + 0.13, 0),
        (2.48, gz_c + 0.28, 0),
        (2.18, gz_c + 0.28, 0),
        (2.16, gz_c + 0.44, 0),
        (1.88, gz_c + 0.44, 0),
        (1.86, gz_c + 0.58, 0),
        (0.22, gz_c + 0.58, 0),
    ]
    _add_revolved_profile_2manifold(bm_dais, prof_dais, n_seg=16, center_xy=(cx_w, cy_w), rot_offset=rot_oct, uv_scale=0.30)
    _link_bmesh_object(scene, bm_dais, "SSA_chest_dais", [m["dais_stone"]], parent, smooth=False)

    # 5.2. Chùm 34 Rễ Gỗ Cổ Thụ Xoắn Cơ Bắp Dày Đặc Nâng Đỡ Bệ Rương (`SSA_root_pedestal`, 2-manifold)
    z_chest_bot = gz_c + 3.02
    bm_roots = bmesh.new()
    prof_core = [
        (0.18, gz_c + 0.62, 0),
        (1.32, gz_c + 0.62, 0),
        (1.12, gz_c + 1.80, 0),
        (1.72, z_chest_bot - 0.05, 0),
        (0.18, z_chest_bot - 0.05, 0),
    ]
    _add_revolved_profile_2manifold(bm_roots, prof_core, n_seg=24, center_xy=(cx_w, cy_w), uv_scale=0.45)

    n_roots = 34
    for ir in range(n_roots):
        tier_k = ir % 3
        ang0 = (2.0 * math.pi * ir) / n_roots + (0.035 if tier_k == 0 else (-0.025 if tier_k == 1 else 0.0))
        twist_total = 0.30 * (1.0 if (ir // 2) % 2 == 0 else -1.0)
        pts_r = []
        n_st = 10
        for ist in range(n_st):
            tf = ist / (n_st - 1)
            ang_t = ang0 + twist_total * math.sin(tf * math.pi)
            if tier_k == 0:
                # 12 rễ trụ lớn cơ bắp vươn vòm rộng phủ qua các bậc đá ra tận thảm cỏ (r = 4.55 m)
                r_t = 2.10 + 0.72 * math.sin(tf * math.pi * 0.82) + 2.45 * (tf ** 1.28)
                z_start = z_chest_bot - 0.34
                z_end = gz_c + 0.14
                z_t = z_start * (1.0 - tf) + z_end * tf + 0.44 * math.sin(tf * math.pi)
                rad_tube = 0.285 * (1.0 - 0.62 * (tf ** 1.15))
            elif tier_k == 1:
                # 11 rễ xoắn tầng trung đan chéo dày đặc và bám ngoài vành bậc 1 (r = 3.65 m)
                r_t = 1.88 + 0.48 * math.sin(tf * math.pi) + 1.78 * (tf ** 1.22)
                z_start = z_chest_bot - 0.32
                z_end = gz_c + 0.16
                z_t = z_start * (1.0 - tf) + z_end * tf + 0.28 * math.sin(tf * math.pi)
                rad_tube = 0.225 * (1.0 - 0.58 * tf)
            else:
                # 11 rễ phụ ôm sát lõi và gác chân lên bậc đá trên (z >= gz_c + 0.76 m)
                r_t = 1.56 + 0.92 * (tf ** 1.12)
                z_start = z_chest_bot - 0.28
                z_end = gz_c + 0.76
                z_t = z_start * (1.0 - tf) + z_end * tf + 0.16 * math.sin(tf * math.pi)
                rad_tube = 0.165 * (1.0 - 0.50 * tf)
            px = cx_w + r_t * math.cos(ang_t)
            py = cy_w + r_t * math.sin(ang_t)
            pts_r.append((Vector((px, py, z_t)), max(rad_tube, 0.052)))
        _add_capped_swept_tube_2manifold(bm_roots, pts_r, n_sides=8, mat_idx=0, rib_amp=0.10, seed=float(ir))

    _link_bmesh_object(scene, bm_roots, "SSA_root_pedestal", [m["root_wood"]], parent, smooth=True)

    # 5.3. Bệ Rương Đá Bát Giác Chạm Hoa Văn Đan Dây Celtic (`SSA_octagon_chest`, 100% 2-manifold $S^2$)
    r_oct = (0.5 * lay.CHEST_OUTER_DIAM) / math.cos(math.pi / 8.0)
    z_cb = z_chest_bot
    z_ct = z_cb + lay.CHEST_BODY_H

    bm_chest = bmesh.new()
    uv_ch = bm_chest.loops.layers.uv.new("UVMap")
    prof_chest = [
        (0.18, z_cb, 1),
        (r_oct * 0.80, z_cb, 1),
        (r_oct * 1.03, z_cb + 0.20, 1),
        (r_oct * 1.05, z_cb + 0.34, 1),
        (r_oct * 0.95, z_cb + 0.40, 0),
        (r_oct * 0.95, z_ct - 0.34, 0),
        (r_oct * 1.07, z_ct - 0.24, 1),
        (r_oct * 1.07, z_ct, 1),
        (r_oct * 0.74, z_ct, 1),
        (r_oct * 0.68, z_ct - 0.42, 2),
        (r_oct * 0.50, z_ct - 0.46, 2),
        (r_oct * 0.46, z_ct - 0.72, 1),
        (r_oct * 0.42, z_ct - 0.32, 1),
        (0.18, z_ct - 0.38, 2),
    ]
    _add_revolved_profile_2manifold(bm_chest, prof_chest, n_seg=8, center_xy=(cx_w, cy_w), rot_offset=rot_oct, uv_scale=0.35)
    # Bắt buộc cập nhật pháp tuyến BMesh trước khi tính hệ trục tiếp tuyến cho 8 mặt chạm nổi Celtic!
    bmesh.ops.recalc_face_normals(bm_chest, faces=bm_chest.faces[:])
    bm_chest.normal_update()
    for f in bm_chest.faces:
        if len(f.verts) == 4:
            zs_f = [lp.vert.co.z for lp in f.loops]
            z_lo_f, z_hi_f = min(zs_f), max(zs_f)
            if z_hi_f - z_lo_f > 0.75 and abs(z_lo_f - (z_cb + 0.40)) < 0.08:
                f.material_index = 0
                c_f = f.calc_center_median()
                t_f = Vector((0.0, 0.0, 1.0)).cross(f.normal).normalized()
                us = [(lp.vert.co - c_f).dot(t_f) for lp in f.loops]
                u_min, u_max = min(us), max(us)
                for lp, u_val in zip(f.loops, us):
                    uu_n = (u_val - u_min) / max(u_max - u_min, 1e-4)
                    vv_n = (lp.vert.co.z - z_lo_f) / max(z_hi_f - z_lo_f, 1e-4)
                    lp[uv_ch].uv = (0.03 + 0.94 * uu_n, 0.06 + 0.88 * vv_n)

    _link_bmesh_object(
        scene, bm_chest, "SSA_octagon_chest",
        [m["chest_relief"], m["chest_bronze"], m["chest_inner_glow"]],
        parent, smooth=False,
    )

    # 5.4. Nắp Rương Đá Bát Giác Mở `104°` Về Phía Sau-Phải (`hinge_yaw_s = -14°`, mở trọn hốc phù điêu tròn trên gốc sồi Avalon!)
    bm_lid = bmesh.new()
    uv_lid = bm_lid.loops.layers.uv.new("UVMap")
    r_lid = r_oct * 0.99
    prof_lid = [
        (0.16, 0.02, 2),                 # Lòng nắp đá chạm bậc phát sáng ngọc lam (mat 2 = chest_inner_glow)
        (r_lid * 0.54, 0.02, 2),
        (r_lid * 0.60, -0.14, 2),
        (r_lid * 0.76, -0.14, 2),
        (r_lid * 0.82, -0.30, 1),        # Vành gờ đá cổ chạm chỉ miệng nắp (mat 1 = chest_carved_stone)
        (r_lid * 1.00, -0.30, 1),
        (r_lid * 1.02, 0.08, 0),         # Cạnh bát giác chạm hoa văn Celtic (mat 0 = chest_relief)
        (r_lid * 0.88, 0.34, 1),
        (r_lid * 0.46, 0.44, 0),
        (0.16, 0.46, 1),
    ]
    _add_revolved_profile_2manifold(bm_lid, prof_lid, n_seg=8, center_xy=(0.0, 0.0), rot_offset=math.pi / 8.0, uv_scale=0.32)
    bmesh.ops.recalc_face_normals(bm_lid, faces=bm_lid.faces[:])
    bm_lid.normal_update()
    r_glow_ref = max(r_lid * 0.80, 1e-4)
    for f in bm_lid.faces:
        if f.material_index == 2:
            for lp in f.loops:
                lp[uv_lid].uv = (
                    0.5 + 0.46 * (lp.vert.co.x / r_glow_ref),
                    0.5 + 0.46 * (lp.vert.co.y / r_glow_ref),
                )
        elif f.material_index == 0 and len(f.verts) == 4:
            c_f = f.calc_center_median()
            n_xy = Vector((f.normal.x, f.normal.y, 0.0))
            if n_xy.length > 1e-4:
                t_f = Vector((0.0, 0.0, 1.0)).cross(n_xy.normalized()).normalized()
                us = [(lp.vert.co - c_f).dot(t_f) for lp in f.loops]
                zs_f = [lp.vert.co.z for lp in f.loops]
                u_lo, u_hi = min(us), max(us)
                z_lo, z_hi = min(zs_f), max(zs_f)
                for lp, uv_u in zip(f.loops, us):
                    uu_n = (uv_u - u_lo) / max(u_hi - u_lo, 1e-4)
                    vv_n = (lp.vert.co.z - z_lo) / max(z_hi - z_lo, 1e-4)
                    lp[uv_lid].uv = (0.04 + 0.92 * uu_n, 0.14 + 0.72 * vv_n)

    apothem = r_oct * math.cos(math.pi / 8.0)
    hinge_yaw_w = lay.yaw_s2w(math.radians(-14.0))
    open_rad = math.radians(lay.LID_OPEN_DEG)
    m_lid_xform = (
        Matrix.Translation((cx_w, cy_w, z_ct + 0.32))
        @ Matrix.Rotation(hinge_yaw_w, 4, "Z")
        @ Matrix.Translation((0.0, apothem * 0.96, 0.0))
        @ Matrix.Rotation(-open_rad, 4, "X")
        @ Matrix.Translation((0.0, -apothem * 0.92, 0.0))
    )
    bm_lid.transform(m_lid_xform)
    _link_bmesh_object(
        scene, bm_lid, "SSA_chest_lid",
        [m["chest_relief"], m["chest_bronze"], m["chest_inner_glow"]],
        parent, smooth=False,
    )

    # 5.5. Khối Tinh Thể Đa Diện Lam Ngọc Xanh Băng Sắc Cạnh (`SSA_blue_crystal`, trụ lục lăng chủ đạo lớn + 6 mũi tinh thể chân, 2-manifold)
    bm_cr = bmesh.new()
    uv_cr = bm_cr.loops.layers.uv.new("UVMap")
    z_cr0 = z_ct - 0.30

    def _add_crystal_prism(ox: float, oy: float, z_b: float, h_sp: float, rad_sp: float, tilt_x: float, tilt_y: float, rot_z: float):
        n_s = 6
        M_sp = (
            Matrix.Translation((cx_w + ox, cy_w + oy, z_b))
            @ Matrix.Rotation(rot_z, 4, "Z")
            @ Matrix.Rotation(tilt_x, 4, "X")
            @ Matrix.Rotation(tilt_y, 4, "Y")
        )
        vb = bm_cr.verts.new(M_sp @ Vector((0.0, 0.0, 0.0)))
        vt = bm_cr.verts.new(M_sp @ Vector((0.0, 0.0, h_sp)))
        # Dáng trụ tinh thể thạch anh phẳng thẳng (base -> shoulder sắc tại 0.62*h -> chóp kim tự tháp nhọn vươn cao!)
        lv_specs = [(0.07, 0.88), (0.62, 1.00)]
        sp_rings = []
        for lvf, r_mult in lv_specs:
            row = []
            for k in range(n_s):
                ang = (2.0 * math.pi * k) / n_s
                asym = 1.0 + 0.09 * math.cos(k * 2.0 + rot_z)
                pt = M_sp @ Vector((rad_sp * r_mult * asym * math.cos(ang), rad_sp * r_mult * asym * math.sin(ang), h_sp * lvf))
                row.append((bm_cr.verts.new(pt), k / n_s, lvf))
            sp_rings.append(row)
        for k in range(n_s):
            kn = (k + 1) % n_s
            fb = bm_cr.faces.new((vb, sp_rings[0][kn][0], sp_rings[0][k][0]))
            for lp in fb.loops:
                lp[uv_cr].uv = ((k + 0.5) / n_s, 0.04)
            fq = bm_cr.faces.new((sp_rings[0][k][0], sp_rings[0][kn][0], sp_rings[1][kn][0], sp_rings[1][k][0]))
            for lp, uvc in zip(fq.loops, ((k / n_s, 0.07), ((k + 1) / n_s, 0.07), ((k + 1) / n_s, 0.64), (k / n_s, 0.64))):
                lp[uv_cr].uv = uvc
            ft = bm_cr.faces.new((sp_rings[1][k][0], sp_rings[1][kn][0], vt))
            for lp, uvc in zip(ft.loops, ((k / n_s, 0.64), ((k + 1) / n_s, 0.64), ((k + 0.5) / n_s, 0.99))):
                lp[uv_cr].uv = uvc

    # Trụ tinh thể chủ đạo uy nghi ở tâm + 6 mũi tinh thể phụ mọc xòe quanh chân (cách trụ chính >= 6 cm để 100% 2-manifold độc lập!)
    _add_crystal_prism(0.0, 0.0, z_cr0, lay.CRYSTAL_H, 0.96, 0.03, -0.02, rot_oct)
    for k_sub in range(6):
        ang_s = rot_oct + (2.0 * math.pi * k_sub) / 6.0 + 0.25
        d_sub = 1.22
        ox_s = d_sub * math.cos(ang_s)
        oy_s = d_sub * math.sin(ang_s)
        tx_s = -0.32 * math.sin(ang_s)
        ty_s = +0.32 * math.cos(ang_s)
        _add_crystal_prism(ox_s, oy_s, z_cr0 + 0.16, lay.CRYSTAL_H * 0.34, 0.22, tx_s, ty_s, ang_s)

    _link_bmesh_object(scene, bm_cr, "SSA_blue_crystal", [m["blue_crystal"]], parent, smooth=False)
    z_cr_top = z_cr0 + lay.CRYSTAL_H

    ctx.chest_qa = {
        "concentric_offset_m": 0.0,
        "root_strands_count": n_roots,
        "lid_open_deg": lay.LID_OPEN_DEG,
        "crystal_tip_z_m": round(float(z_cr_top), 3),
    }

    # 5.6. Đại Thụ Sồi Avalon Cổ Thụ Khảm Phù Điêu Tròn Cổ Tự (`SSA_avalon_oak` nạp từ `parts\e7r_avalon_oak.glb`)
    if not OAK_CLEAN_GLB.is_file():
        raise RuntimeError(f"Thiếu mảnh TRELLIS đã chuẩn hóa: {OAK_CLEAN_GLB}")

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(OAK_CLEAN_GLB))
    imp_objs = [o for o in bpy.data.objects if o not in before]
    oak_meshes = [o for o in imp_objs if o.type == "MESH"]
    if not oak_meshes:
        raise RuntimeError("e7r_avalon_oak.glb không có mesh")

    oak_ob = oak_meshes[0]
    oak_ob.data.transform(oak_ob.matrix_world)
    oak_ob.parent = None
    oak_ob.matrix_world = Matrix.Identity(4)
    oak_ob.rotation_mode = "XYZ"
    for o in imp_objs:
        if o != oak_ob:
            bpy.data.objects.remove(o, do_unlink=True)
    if oak_ob.name not in scene.collection.objects:
        scene.collection.objects.link(oak_ob)

    oak_ob.name = "SSA_avalon_oak"
    oak_ob.data.name = "SSA_avalon_oak_mesh"

    # Nướng tỷ lệ kích thước thật vào lưới để `scale == (1, 1, 1)` và kẹp mềm mọi chóp lá sát trần vòm (cách mặt trong vòm >= 0,55 m)
    V = np.empty(len(oak_ob.data.vertices) * 3, dtype=np.float32)
    oak_ob.data.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)

    span0 = V.max(0) - V.min(0)
    sx_scale = lay.OAK_XY_SPAN / max(float(max(span0[0], span0[1])), 1e-4)
    sz_scale = lay.OAK_HEIGHT / max(float(span0[2]), 1e-4)

    # Đo kiểm tâm đế (z <= 0.06) và độ nghiêng trước khi đặt vào sân khấu
    bf0 = V[V[:, 2] <= 0.06]
    base_off = float(math.hypot(0.5 * (bf0[:, 0].min() + bf0[:, 0].max()), 0.5 * (bf0[:, 1].min() + bf0[:, 1].max())))
    up0 = V[(V[:, 2] >= 0.20) & (V[:, 2] <= 0.92)]
    lean_deg = math.degrees(math.atan(math.hypot(float(np.polyfit(up0[:, 2], up0[:, 0], 1)[0]), float(np.polyfit(up0[:, 2], up0[:, 1], 1)[0]))))

    V[:, 0] *= sx_scale
    V[:, 1] *= sx_scale
    V[:, 2] *= sz_scale

    # Dìm sâu chân Đại Thụ Sồi Avalon (-3,22 m so với đỉnh gò đất rêu cổ thụ +3,05 m) để đất mùn lấp đặc 100% gầm rễ mà giữ nguyên tầm cao Phù Điêu Tròn!
    oak_gz = float(lay.terrain_height_sxy(lay.OAK_SX, lay.OAK_SY)) - 3.22
    oak_wpos = Vector(lay.s2w(lay.OAK_SX, lay.OAK_SY, oak_gz))
    oak_rz = lay.yaw_s2w(math.radians(-5.0))
    oak_ob.location = oak_wpos
    oak_ob.rotation_euler = (0.0, 0.0, oak_rz)

    ca_o, sa_o = math.cos(oak_rz), math.sin(oak_rz)
    wx_v = oak_wpos.x + V[:, 0] * ca_o - V[:, 1] * sa_o
    wy_v = oak_wpos.y + V[:, 0] * sa_o + V[:, 1] * ca_o
    wz_v = oak_wpos.z + V[:, 2]

    # Neo chặt toàn bộ viền chân rễ & vòm rễ thấp (`V[:, 2] < 3,55 m`, nằm dưới hốc Phù Điêu Tròn `4,6..8,2 m`) cắm ngập vào đất rêu (`0` khe hở gầm rễ!)
    low_skirt = V[:, 2] < 3.55
    if np.any(low_skirt):
        sx_sk, sy_sk = lay.w2s(wx_v[low_skirt], wy_v[low_skirt])
        gz_sk = lay.terrain_height_sxy(sx_sk, sy_sk)
        t_sk = np.clip(V[low_skirt, 2] / 3.55, 0.0, 1.0)
        # Mép dưới cùng cắm sâu -0,75 m dưới mặt đất, vuốt mượt lên thân tại V[:,2] = 3,55 m
        target_sk = (gz_sk - 0.75) * (1.0 - (t_sk ** 1.25)) + wz_v[low_skirt] * (t_sk ** 1.25)
        wz_v[low_skirt] = np.minimum(wz_v[low_skirt], target_sk)

    # 1) Kẹp mềm theo mặt elipsoid trong của vòm pha lê (clearance = 0.62 m)
    r_in = lay.R_DOME - 0.62
    h_in = lay.H_DOME - 0.62
    rr_w = np.hypot(wx_v, wy_v)
    dz_w = np.maximum(0.0, wz_v - lay.Z_BASE_TOP)
    ell = np.hypot(rr_w / r_in, dz_w / h_in)
    over = ell > 1.0
    if np.any(over):
        inv_e = 1.0 / ell[over]
        wx_v[over] *= inv_e
        wy_v[over] *= inv_e
        wz_v[over] = lay.Z_BASE_TOP + dz_w[over] * inv_e

    # 2) Thu gọn đầu rễ trước-trái tránh hoàn toàn vùng nắp rương mở & chùm rễ bệ rương (`d_ch >= 5.35 m`)
    for _it_c in range(4):
        dx_ch = wx_v - cx_w
        dy_ch = wy_v - cy_w
        d_ch = np.hypot(dx_ch, dy_ch)
        near_ch = (d_ch < 5.35) & (wz_v < z_ct + 6.5)
        if not np.any(near_ch):
            break
        wx_v[near_ch] = wx_v[near_ch] * 0.72 + oak_wpos.x * 0.28
        wy_v[near_ch] = wy_v[near_ch] * 0.72 + oak_wpos.y * 0.28

    # 3) Tránh toàn bộ trụ cự thạch, dầm xà ngang, bluestone & phiến đá đổ (`BVH overlap == 0` 100%)
    stone_obstacles = []
    for p_idx, deg_s, rad_s, w_t, thk_r, h_p, _yj, _td in lay.SARSEN_PILLAR_SPECS:
        if p_idx in (4, 5, 6, 7, 8, 9, 10, 11, 12, 13):
            psx, psy = lay.sanctum_polar_sxy(deg_s, rad_s)
            stone_obstacles.append((psx, psy, 0.5 * max(w_t, thk_r) + 2.05, h_p + 2.55))
    for _bi, deg_s, rad_s, w_t, thk_r, h_b, _td in lay.BLUESTONE_SPECS:
        psx, psy = lay.sanctum_polar_sxy(deg_s, rad_s)
        stone_obstacles.append((psx, psy, 0.5 * max(w_t, thk_r) + 1.25, h_b + 0.95))
    for _pi, deg_d, rad_d, w_t, thk_r, h_p, _yj, _td in lay.OUTER_SARSEN_PILLAR_SPECS:
        psx, psy = lay.disc_polar_sxy(deg_d, rad_d)
        stone_obstacles.append((psx, psy, 0.5 * max(w_t, thk_r) + 1.50, h_p + 2.20))
    for _bi, deg_d, rad_d, w_t, thk_r, h_b, _td in lay.OUTER_BLUESTONE_SPECS:
        psx, psy = lay.disc_polar_sxy(deg_d, rad_d)
        stone_obstacles.append((psx, psy, 0.5 * max(w_t, thk_r) + 1.20, h_b + 0.95))
    for _fi, mode_f, deg_f, rad_f, len_f, wid_f, thk_f, *_rest in lay.FALLEN_STONE_SPECS:
        psx, psy = lay.disc_polar_sxy(deg_f, rad_f) if mode_f == "disc" else lay.sanctum_polar_sxy(deg_f, rad_f)
        stone_obstacles.append((psx, psy, 0.5 * max(len_f, wid_f) + 0.95, thk_f + 1.20))

    # Các điểm giữa nhịp của toàn bộ dầm đá ngang nội vi & ngoại vi gần tán/rễ sồi
    for deg_a in (115.0, 122.0, 128.0, 134.0, 140.0):
        msx, msy = lay.sanctum_polar_sxy(deg_a, 17.65)
        stone_obstacles.append((msx, msy, 2.95, 13.5))
    for deg_b in (-161.0, -168.0, -175.0, 178.0):
        msx, msy = lay.sanctum_polar_sxy(deg_b, 17.65)
        stone_obstacles.append((msx, msy, 2.95, 13.5))
    for deg_c in (-108.0, -116.0, -124.0, -132.0, -138.0):
        msx, msy = lay.sanctum_polar_sxy(deg_c, 11.45)
        stone_obstacles.append((msx, msy, 2.65, 11.8))
    for deg_o in (120.0, 128.5, 136.0, 157.0, 165.0, 172.0, -157.0, -165.0, -172.0):
        msx, msy = lay.disc_polar_sxy(deg_o, lay.R_OUTER_HENGE)
        stone_obstacles.append((msx, msy, 2.75, 12.2))

    for _pass in range(4):
        for osx_p, osy_p, safe_r, safe_h in stone_obstacles:
            owx, owy, ogz = lay.s2w(osx_p, osy_p, lay.terrain_height_sxy(osx_p, osy_p))
            dm = np.hypot(wx_v - owx, wy_v - owy)
            hit_m = (dm < safe_r) & (wz_v < ogz + safe_h)
            if np.any(hit_m):
                dx_o = wx_v[hit_m] - oak_wpos.x
                dy_o = wy_v[hit_m] - oak_wpos.y
                wx_v[hit_m] = oak_wpos.x + dx_o * 0.65
                wy_v[hit_m] = oak_wpos.y + dy_o * 0.65

    # Đưa ngược về tọa độ cục bộ của `SSA_avalon_oak`
    dlx = wx_v - oak_wpos.x
    dly = wy_v - oak_wpos.y
    V[:, 0] = dlx * ca_o + dly * sa_o
    V[:, 1] = -dlx * sa_o + dly * ca_o
    V[:, 2] = wz_v - oak_wpos.z
    oak_ob.data.vertices.foreach_set("co", V.ravel())
    oak_ob.data.update()

    kit.parent_keep_local(oak_ob, parent)

    # 5.7. Lõi Đất Mùn – Vỏ Sồi Bám Theo Biên Dạng Thật Của Gốc TRELLIS & 28 Rễ Bạnh Cổ Thụ (`SSA_oak_root_buttresses`, 100% 2-manifold $S^2$)
    bm_obk = bmesh.new()
    uv_obk = bm_obk.loops.layers.uv.new("UVMap")
    n_az_plug = 48
    oak_ang_all = np.arctan2(wy_v - oak_wpos.y, wx_v - oak_wpos.x)
    oak_rad_all = np.hypot(wx_v - oak_wpos.x, wy_v - oak_wpos.y)

    # Đo biên dạng bán kính ngoài thực tế của bộ rễ `SSA_avalon_oak` theo 48 góc phương vị và 6 tầng cao độ (dưới hốc Phù Điêu Tròn z ~ 10,2 m!)
    z_levels_rel = (-0.85, 0.05, 1.15, 2.25, 3.25, 4.05, 4.45)
    plug_rings = []
    for ilv, z_rel_lv in enumerate(z_levels_rel):
        zw_ref = oak_gz + max(z_rel_lv, 0.40) + 1.25
        band_m = (wz_v >= zw_ref - 1.10) & (wz_v <= zw_ref + 1.10)
        row_v = []
        v_uv = ilv / (len(z_levels_rel) - 1)
        for ia in range(n_az_plug):
            ang_a = -math.pi + (2.0 * math.pi * ia) / n_az_plug
            # Góc chênh tròn [-pi, pi]
            da = np.abs(((oak_ang_all - ang_a + math.pi) % (2.0 * math.pi)) - math.pi)
            sec_m = band_m & (da < (math.pi / 14.0))
            if np.any(sec_m):
                r_env = float(np.percentile(oak_rad_all[sec_m], 88.0))
            else:
                r_env = 5.60
            # Tầng sát đất loe rộng hơn mép rễ +0,35 m rồi thu sát 93% biên dạng rễ để lấp đặc 100% hốc tối giữa các chân rễ mà vẫn nổi gân rễ ngoài!
            if ilv == 0:
                r_use = r_env * 1.04 + 0.35
            elif ilv == 1:
                r_use = r_env * 0.99 + 0.15
            elif ilv <= 4:
                r_use = r_env * 0.93
            elif ilv == 5:
                r_use = min(r_env * 0.76, 4.20)
            else:
                r_use = 1.65
            r_use = max(1.45, min(r_use, 8.65))
            px_w = oak_wpos.x + r_use * math.cos(ang_a)
            py_w = oak_wpos.y + r_use * math.sin(ang_a)
            psx, psy = lay.w2s(px_w, py_w)
            pgz = float(lay.terrain_height_sxy(psx, psy))
            if ilv == 0:
                pz_w = pgz - 0.75
            elif ilv == 1:
                pz_w = pgz + 0.12
            else:
                pz_w = max(pgz + 0.18, oak_gz + z_rel_lv + 1.10)

            # Kẹp tuyệt đối cách xa Bệ Rương Tinh Thể (`d_ch >= 5.50 m`) & toàn bộ trụ đá/phiến đá
            d_ch_p = math.hypot(px_w - cx_w, py_w - cy_w)
            if d_ch_p < 5.50:
                sc_c = 0.60
                px_w = oak_wpos.x + (px_w - oak_wpos.x) * sc_c
                py_w = oak_wpos.y + (py_w - oak_wpos.y) * sc_c
            for osx_p, osy_p, safe_r, _sh in stone_obstacles:
                owx_s, owy_s, _ = lay.s2w(osx_p, osy_p, 0.0)
                if math.hypot(px_w - owx_s, py_w - owy_s) < safe_r + 0.18:
                    px_w = oak_wpos.x + (px_w - oak_wpos.x) * 0.66
                    py_w = oak_wpos.y + (py_w - oak_wpos.y) * 0.66

            row_v.append((bm_obk.verts.new((px_w, py_w, pz_w)), (ia / n_az_plug) * 6.0, v_uv))
        plug_rings.append(row_v)

    v_plug_bot = bm_obk.verts.new((oak_wpos.x, oak_wpos.y, oak_gz - 0.75))
    v_plug_top = bm_obk.verts.new((oak_wpos.x, oak_wpos.y, oak_gz + 5.65))
    for ia in range(n_az_plug):
        ian = (ia + 1) % n_az_plug
        fb = bm_obk.faces.new((v_plug_bot, plug_rings[0][ian][0], plug_rings[0][ia][0]))
        ft = bm_obk.faces.new((plug_rings[-1][ia][0], plug_rings[-1][ian][0], v_plug_top))
        for f_cap in (fb, ft):
            for lp in f_cap.loops:
                lp[uv_obk].uv = (0.5, 0.5)
    for ilv in range(len(plug_rings) - 1):
        r0_p, r1_p = plug_rings[ilv], plug_rings[ilv + 1]
        for ia in range(n_az_plug):
            ian = (ia + 1) % n_az_plug
            fq = bm_obk.faces.new((r0_p[ia][0], r0_p[ian][0], r1_p[ian][0], r1_p[ia][0]))
            for lp, itm in zip(fq.loops, (r0_p[ia], r0_p[ian], r1_p[ian], r1_p[ia])):
                lp[uv_obk].uv = (itm[1], itm[2])

    # 28 rễ bạnh cổ thụ uốn lượn nổi gân vươn ra ngoài viền gốc & cắm ngập xuống thảm cỏ rêu
    n_but = 28
    for ib in range(n_but):
        ang_w = -math.pi + (2.0 * math.pi * ib) / n_but + 0.06 * math.sin(ib * 2.7)
        da_b = np.abs(((oak_ang_all - ang_w + math.pi) % (2.0 * math.pi)) - math.pi)
        sec_b = (wz_v >= oak_gz + 1.8) & (wz_v <= oak_gz + 4.2) & (da_b < (math.pi / 12.0))
        r_base_env = float(np.percentile(oak_rad_all[sec_b], 85.0)) if np.any(sec_b) else 5.50
        r_start_b = max(2.80, min(r_base_env * 0.78, 6.20))
        r_reach_b = max(4.50, min(r_base_env * 1.12 + 0.75, 9.35))
        pts_b = []
        for ist in range(9):
            tf = ist / 8.0
            swerve = 0.14 * math.sin(tf * math.pi) * (1.0 if ib % 2 == 0 else -1.0)
            a_cur = ang_w + swerve
            r_cur = r_start_b + (r_reach_b - r_start_b) * (tf ** 1.05)
            bwx = oak_wpos.x + r_cur * math.cos(a_cur)
            bwy = oak_wpos.y + r_cur * math.sin(a_cur)
            if math.hypot(bwx - cx_w, bwy - cy_w) < 5.55:
                bwx = oak_wpos.x + (bwx - oak_wpos.x) * 0.60
                bwy = oak_wpos.y + (bwy - oak_wpos.y) * 0.60
            for osx_p, osy_p, safe_r, _sh in stone_obstacles:
                owx_s, owy_s, _ = lay.s2w(osx_p, osy_p, 0.0)
                if math.hypot(bwx - owx_s, bwy - owy_s) < safe_r + 0.22:
                    bwx = oak_wpos.x + (bwx - oak_wpos.x) * 0.66
                    bwy = oak_wpos.y + (bwy - oak_wpos.y) * 0.66
            bsx, bsy = lay.w2s(bwx, bwy)
            bgz = float(lay.terrain_height_sxy(bsx, bsy))
            z_start_b = max(bgz + 1.15, oak_gz + 3.85 - 0.22 * (ib % 3))
            z_end_b = bgz - 0.58
            bwz = z_start_b * (1.0 - tf) + z_end_b * tf + 0.38 * math.sin(tf * math.pi * 0.86)
            rad_b = (0.54 - 0.07 * (ib % 2)) * (1.0 - 0.64 * (tf ** 1.12))
            pts_b.append((Vector((bwx, bwy, bwz)), max(rad_b, 0.12)))
        _add_capped_swept_tube_2manifold(bm_obk, pts_b, n_sides=8, mat_idx=0, rib_amp=0.14, seed=300.0 + ib * 2.3)

    _link_bmesh_object(scene, bm_obk, "SSA_oak_root_buttresses", [m["oak_buttress_bark"]], parent, smooth=True)

    margins = lay.dome_signed_margin(wx_v, wy_v, wz_v)
    bm_q = bmesh.new()
    bm_q.from_mesh(oak_ob.data)
    bmesh.ops.remove_doubles(bm_q, verts=bm_q.verts[:], dist=1e-4)
    open_oak = sum(1 for e in bm_q.edges if len(e.link_faces) == 1)
    nm_oak = sum(1 for e in bm_q.edges if not e.is_manifold)
    bm_q.free()

    ctx.oak_qa = {
        "source_glb": OAK_CLEAN_GLB.name,
        "open_edges": open_oak,
        "non_manifold_edges": nm_oak,
        "lean_deg": round(lean_deg, 4),
        "base_offset_xy_m": round(base_off, 5),
        "dome_penetration_verts": int((margins < 0.0).sum()),
        "min_dome_clearance_m": round(float(margins.min()), 3),
    }


# ==============================================================================
# 6. LÀNG CỔ PHÁP SƯ CELTIC TIỀN CẢNH: 3+1 NHÀ TRÒN, 2 NHÀ DÀI, GIẾNG, XE, LÁN, RÀO & CÂY
# ==============================================================================

def _build_roundhouse_2manifold(
    scene: bpy.types.Scene,
    name: str,
    sx: float,
    sy: float,
    diam: float,
    wall_h: float,
    roof_h: float,
    door_yaw_s_deg: float,
    mats_dict: dict,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Nhà tròn Celtic tường đá hộc + cổ vách đan liễu + khung cửa gỗ + mái tranh rơm 4 tầng nón phủ rêu,
    đúc thành 1 lưới kín `2-manifold` (`open_edges = 0`, `non_manifold = 0`)."""
    gz = float(lay.terrain_height_sxy(sx, sy))
    wx, wy, _ = lay.s2w(sx, sy, 0.0)
    r_w = 0.5 * diam
    r_eave = r_w * 1.22
    z_eave = gz + wall_h

    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    # Danh sách slot vật liệu: 0=cottage_stone, 1=wattle_timber, 2=thatch_round, 3=dark_door
    prof = [
        (0.20, gz - 0.42, 0),
        (r_w * 1.02, gz - 0.42, 0),
        (r_w * 1.00, gz + wall_h * 0.74, 0),   # Tường đá hộc xây tròn (UV lớn hiện rõ từng viên đá!)
        (r_w * 0.96, gz + wall_h * 0.77, 1),   # Cổ vách đan gỗ liễu dưới hiên
        (r_w * 0.96, z_eave - 0.08, 1),
        (r_eave * 0.94, z_eave - 0.16, 2),     # Gầm diềm mái tranh rơm đua rộng dày
        (r_eave * 1.03, z_eave + 0.08, 2),     # Bậc rơm tầng 1 nhô dày sắc nét
        (r_eave * 0.73, z_eave + roof_h * 0.28, 2),
        (r_eave * 0.80, z_eave + roof_h * 0.29, 2),  # Bậc chồng lớp rơm tầng 2
        (r_eave * 0.49, z_eave + roof_h * 0.56, 2),
        (r_eave * 0.55, z_eave + roof_h * 0.57, 2),  # Bậc chồng lớp rơm tầng 3
        (r_eave * 0.25, z_eave + roof_h * 0.81, 2),
        (r_eave * 0.30, z_eave + roof_h * 0.83, 1),  # Đai gỗ liễu bó chóp mái
        (r_eave * 0.25, z_eave + roof_h * 0.87, 2),
        (r_eave * 0.07, z_eave + roof_h * 0.99, 2),
        (0.03, z_eave + roof_h * 1.07, 1),     # Chóp gỗ đỉnh mái
    ]
    _add_revolved_profile_2manifold(bm, prof, n_seg=44, center_xy=(wx, wy), uv_scale=0.20)

    # Cửa gỗ sồi + 2 trụ khung cửa + lanh-tô ngang (R_z(dyaw_w) @ (0, -1) = (+sin(dyaw_w), -cos(dyaw_w))!)
    dyaw_w = lay.yaw_s2w(math.radians(door_yaw_s_deg))
    fwd_d = Vector((math.sin(dyaw_w), -math.cos(dyaw_w), 0.0))
    lat_d = Vector((math.cos(dyaw_w), math.sin(dyaw_w), 0.0))
    up_d = Vector((0.0, 0.0, 1.0))

    door_w = max(1.05, diam * 0.16)
    door_h = wall_h * 0.84
    p_base = Vector((wx, wy, gz)) + fwd_d * (r_w * 1.015)

    _add_oriented_box_to_bm(bm, p_base + up_d * (0.5 * door_h), lat_d, fwd_d, up_d, (0.42 * door_w, 0.07, 0.5 * door_h), mat_idx=3)
    for s_j in (-1.0, 1.0):
        _add_oriented_box_to_bm(
            bm, p_base + lat_d * (s_j * 0.50 * door_w) + fwd_d * 0.03 + up_d * (0.52 * door_h),
            lat_d, fwd_d, up_d, (0.075, 0.11, 0.52 * door_h), mat_idx=1,
        )
    _add_oriented_box_to_bm(
        bm, p_base + fwd_d * 0.04 + up_d * (door_h + 0.11),
        lat_d, fwd_d, up_d, (0.62 * door_w, 0.13, 0.095), mat_idx=1,
    )

    return _link_bmesh_object(
        scene, bm, name,
        [mats_dict["cottage_stone"], mats_dict["wattle_timber"], mats_dict["thatch_round"], mats_dict["dark_door"]],
        parent, smooth=True,
    )


def _build_rect_house_2manifold(
    scene: bpy.types.Scene,
    name: str,
    sx: float,
    sy: float,
    width_x: float,
    depth_y: float,
    wall_h: float,
    gable_h: float,
    yaw_s_deg: float,
    gable_front: bool,
    mats_dict: dict,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Nhà chữ nhật Celtic tường đá / gỗ-đá lợp mái tranh rơm dốc đôi phủ rêu, kín 100% 2-manifold (`open_edges = 0`, `non_manifold = 0`)."""
    gz = float(lay.terrain_height_sxy(sx, sy))
    wx, wy, _ = lay.s2w(sx, sy, 0.0)
    yaw_w = lay.yaw_s2w(math.radians(yaw_s_deg))
    ca, sa = math.cos(yaw_w), math.sin(yaw_w)

    def l2w(lx: float, ly: float, lz: float) -> Vector:
        return Vector((wx + lx * ca - ly * sa, wy + lx * sa + ly * ca, gz + lz))

    ax_x = Vector((ca, sa, 0.0))
    ax_y = Vector((-sa, ca, 0.0))
    ax_z = Vector((0.0, 0.0, 1.0))

    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    # Slot: 0=cottage_stone, 1=wattle_timber, 2=thatch_rect, 3=dark_door
    hw = 0.5 * width_x
    hd = 0.5 * depth_y

    # 1. Thân nhà ngũ giác đầu hồi đặc kín 2-manifold (đáy tại lz = -0.45 m tới sống đầu hồi wall_h + gable_h - 0.12 m)
    # Gable chạy dọc trục Y nếu `gable_front=True` (mặt đầu hồi hướng về -Y tiền cảnh), hoặc chạy dọc trục X nếu `gable_front=False`!
    if gable_front:
        sec_2d = [
            (-hw, -0.45), (+hw, -0.45), (+hw, wall_h), (0.0, wall_h + gable_h - 0.14), (-hw, wall_h),
        ]
        front_back = [
            [bm.verts.new(l2w(ux, -hd, uz)) for ux, uz in sec_2d],
            [bm.verts.new(l2w(ux, +hd, uz)) for ux, uz in sec_2d],
        ]
    else:
        sec_2d = [
            (-hd, -0.45), (+hd, -0.45), (+hd, wall_h), (0.0, wall_h + gable_h - 0.14), (-hd, wall_h),
        ]
        front_back = [
            [bm.verts.new(l2w(-hw, uy, uz)) for uy, uz in sec_2d],
            [bm.verts.new(l2w(+hw, uy, uz)) for uy, uz in sec_2d],
        ]

    wall_mat = 0 if gable_front else 1
    # Chia mặt đầu hồi thành tứ giác tường dưới (đá hộc cho nhà #0) + tam giác đầu hồi ván gỗ ngang (mat 1) không phát sinh T-junction!
    fb0, fb1 = front_back[0], front_back[1]
    f_a_low = bm.faces.new((fb0[4], fb0[2], fb0[1], fb0[0]))
    f_a_gab = bm.faces.new((fb0[4], fb0[3], fb0[2]))
    f_b_low = bm.faces.new((fb1[0], fb1[1], fb1[2], fb1[4]))
    f_b_gab = bm.faces.new((fb1[2], fb1[3], fb1[4]))
    f_a_low.material_index = wall_mat
    f_b_low.material_index = wall_mat
    f_a_gab.material_index = 1
    f_b_gab.material_index = 1

    for k in range(5):
        kn = (k + 1) % 5
        fs = bm.faces.new((fb0[k], fb0[kn], fb1[kn], fb1[k]))
        fs.material_index = 0 if k == 0 else wall_mat
    for f in bm.faces:
        for lp in f.loops:
            # Chiếu UV theo hướng tiếp tuyến mặt tường với tỷ lệ 0.20 để rõ từng viên đá xây & thớ ván gỗ!
            u_proj = (lp.vert.co.x - wx) * ca + (lp.vert.co.y - wy) * sa if gable_front else -(lp.vert.co.x - wx) * sa + (lp.vert.co.y - wy) * ca
            lp[uv_lay].uv = (u_proj * 0.20, (lp.vert.co.z - gz) * 0.20)

    # Dầm xà gỗ ngang đỡ đầu hồi cho nhà đá #0 (`gable_front=True`), hoặc ốp chân tường đá + ghế gỗ cho nhà #1
    if gable_front:
        for sy_g in (-hd - 0.05, +hd + 0.05):
            _add_oriented_box_to_bm(bm, l2w(0.0, sy_g, wall_h + 0.02), ax_x, ax_y, ax_z, (hw + 0.08, 0.07, 0.09), mat_idx=1)
    else:
        _add_oriented_box_to_bm(bm, l2w(0.0, 0.0, 0.32), ax_x, ax_y, ax_z, (hw + 0.06, hd + 0.06, 0.72), mat_idx=0)
        # Ghế gỗ nhỏ đặt trước hiên nhà #1 đúng ảnh `05_celtic_village_foreground.png`
        _add_oriented_box_to_bm(bm, l2w(hw * 0.52, -hd - 0.42, 0.48), ax_x, ax_y, ax_z, (0.85, 0.26, 0.06), mat_idx=1)
        for sx_leg in (-0.65, 0.65):
            _add_oriented_box_to_bm(bm, l2w(hw * 0.52 + sx_leg, -hd - 0.42, 0.20), ax_x, ax_y, ax_z, (0.07, 0.22, 0.26), mat_idx=1)

    # 2. Cửa gỗ sồi + khung đố + lanh-tô đá/gỗ
    dw, dh = 1.24, wall_h * 0.78
    p_door = l2w(0.0, -hd - 0.08, 0.5 * dh)
    _add_oriented_box_to_bm(bm, p_door, ax_x, ax_y, ax_z, (0.44 * dw, 0.07, 0.5 * dh), mat_idx=3)
    for sj in (-1.0, 1.0):
        _add_oriented_box_to_bm(bm, l2w(sj * 0.50 * dw, -hd - 0.11, 0.52 * dh), ax_x, ax_y, ax_z, (0.09, 0.11, 0.52 * dh), mat_idx=0 if gable_front else 1)
    _add_oriented_box_to_bm(bm, l2w(0.0, -hd - 0.12, dh + 0.12), ax_x, ax_y, ax_z, (0.68 * dw, 0.13, 0.11), mat_idx=1)

    # 3. Mái tranh rơm dốc đôi dày đúc liền khối chữ V đặc kín 2-manifold + con lươn rơm bó nóc!
    eave_out = 0.52
    thk_r = 0.34
    if gable_front:
        span_half = hw + eave_out
        ridge_z = wall_h + gable_h
        eave_z = wall_h - 0.22
        len_half = hd + 0.48
        v_prof = [
            (-span_half, eave_z),
            (0.0, ridge_z - 0.04),
            (+span_half, eave_z),
            (+span_half + 0.08, eave_z + thk_r),
            (0.0, ridge_z + thk_r + 0.08),
            (-span_half - 0.08, eave_z + thk_r),
        ]
        ra = [bm.verts.new(l2w(ux, -len_half, uz)) for ux, uz in v_prof]
        rb = [bm.verts.new(l2w(ux, +len_half, uz)) for ux, uz in v_prof]
    else:
        span_half = hd + eave_out
        ridge_z = wall_h + gable_h
        eave_z = wall_h - 0.22
        len_half = hw + 0.48
        v_prof = [
            (-span_half, eave_z),
            (0.0, ridge_z - 0.04),
            (+span_half, eave_z),
            (+span_half + 0.08, eave_z + thk_r),
            (0.0, ridge_z + thk_r + 0.08),
            (-span_half - 0.08, eave_z + thk_r),
        ]
        ra = [bm.verts.new(l2w(-len_half, uy, uz)) for uy, uz in v_prof]
        rb = [bm.verts.new(l2w(+len_half, uy, uz)) for uy, uz in v_prof]

    fa_r = bm.faces.new(ra[::-1] if gable_front else ra)
    fb_r = bm.faces.new(rb if gable_front else rb[::-1])
    fa_r.material_index = 2
    fb_r.material_index = 2
    for lp in list(fa_r.loops) + list(fb_r.loops):
        lp[uv_lay].uv = (0.5, 0.5)

    n_vp = len(v_prof)
    for k in range(n_vp):
        kn = (k + 1) % n_vp
        verts_q = (ra[k], ra[kn], rb[kn], rb[k]) if gable_front else (ra[kn], ra[k], rb[k], rb[kn])
        fq = bm.faces.new(verts_q)
        fq.material_index = 2
        # Hai mặt dốc trên cùng (k=3 và k=4) có UV xuôi từ diềm lên nóc mái
        if k == 3:
            uvs = ((0.0, 0.05), (0.0, 0.95), (1.8, 0.95), (1.8, 0.05))
        elif k == 4:
            uvs = ((0.0, 0.95), (0.0, 0.05), (1.8, 0.05), (1.8, 0.95))
        else:
            uvs = ((0.0, 0.10), (1.0, 0.10), (1.0, 0.25), (0.0, 0.25))
        for lp, uvc in zip(fq.loops, uvs):
            lp[uv_lay].uv = uvc

    # Con lươn rơm bó nóc mái
    if gable_front:
        _add_oriented_box_to_bm(bm, l2w(0.0, 0.0, ridge_z + thk_r + 0.18), ax_x, ax_y, ax_z, (0.28, len_half + 0.06, 0.14), mat_idx=2)
    else:
        _add_oriented_box_to_bm(bm, l2w(0.0, 0.0, ridge_z + thk_r + 0.18), ax_x, ax_y, ax_z, (len_half + 0.06, 0.28, 0.14), mat_idx=2)

    return _link_bmesh_object(
        scene, bm, name,
        [mats_dict["cottage_stone"], mats_dict["wattle_timber"], mats_dict["thatch_rect"], mats_dict["dark_door"]],
        parent, smooth=True,
    )


def _build_flank_tree_2manifold(
    scene: bpy.types.Scene,
    idx: int,
    sx: float,
    sy: float,
    height: float,
    crown_r: float,
    mats_dict: dict,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Cây cổ thụ sườn đồi hai bên cánh Làng Celtic (`SSA_flank_tree_0..2`, 2-manifold, 100% nằm gọn trong vòm pha lê)."""
    gz = float(lay.terrain_height_sxy(sx, sy))
    wx, wy, _ = lay.s2w(sx, sy, 0.0)
    t_grp = kit.create_part_empty(scene, f"SSA_flank_tree_{idx}")
    t_grp.location = (0.0, 0.0, 0.0)
    kit.parent_keep_local(t_grp, parent)

    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    # Thân chính + 6 cành sồi uốn khúc cổ thụ lộ thấp thoáng giữa tán lá (mat 0 = flank_bark)
    trunk_pts = [
        (Vector((wx, wy, gz - 0.35)), crown_r * 0.17),
        (Vector((wx + 0.20, wy - 0.14, gz + height * 0.22)), crown_r * 0.13),
        (Vector((wx - 0.16, wy + 0.18, gz + height * 0.45)), crown_r * 0.095),
        (Vector((wx + 0.08, wy - 0.08, gz + height * 0.68)), crown_r * 0.055),
    ]
    _add_capped_swept_tube_2manifold(bm, trunk_pts, n_sides=8, mat_idx=0, rib_amp=0.12, seed=idx * 3.1)

    branch_dirs = [
        (0.62, 0.32, 0.68), (-0.60, 0.34, 0.70), (0.42, -0.56, 0.66),
        (-0.48, -0.46, 0.72), (0.18, 0.64, 0.74), (-0.22, -0.62, 0.64),
    ]
    for b_i, (bx, by, bz) in enumerate(branch_dirs):
        p0 = Vector((wx, wy, gz + height * (0.30 + 0.05 * (b_i % 3))))
        pm = p0 + Vector((bx * crown_r * 0.34, by * crown_r * 0.34, bz * height * 0.15 + 0.2))
        p1 = p0 + Vector((bx * crown_r * 0.68, by * crown_r * 0.68, bz * height * 0.32))
        _add_capped_swept_tube_2manifold(bm, [(p0, crown_r * 0.085), (pm, crown_r * 0.06), (p1, crown_r * 0.035)], n_sides=6, mat_idx=0, rib_amp=0.08, seed=b_i)

    # 38 cụm tán lá sồi nhỏ nhăn sắc cạnh kiểu bonsai cổ thụ (xóa hẳn dáng khối cầu trơn xanh chuối!)
    rng = random.Random(900 + idx * 37)
    lobe_specs = [(0.0, 0.0, height * 0.80, crown_r * 0.34, crown_r * 0.25)]
    for il in range(27):
        ang_l = (2.0 * math.pi * il) / 27.0 + rng.uniform(-0.18, 0.18)
        rr_l = crown_r * rng.uniform(0.18, 0.74)
        zz_l = height * rng.uniform(0.42, 0.88)
        lobe_specs.append((rr_l * math.cos(ang_l), rr_l * math.sin(ang_l), zz_l, crown_r * rng.uniform(0.20, 0.31), crown_r * rng.uniform(0.15, 0.23)))
    # 10 bụi cây rêu nhỏ lúp xúp dưới chân gốc
    for ishr in range(10):
        ang_s = (2.0 * math.pi * ishr) / 10.0 + rng.uniform(-0.15, 0.15)
        rr_s = crown_r * rng.uniform(0.26, 0.68)
        lobe_specs.append((rr_s * math.cos(ang_s), rr_s * math.sin(ang_s), height * rng.uniform(0.08, 0.22), crown_r * rng.uniform(0.18, 0.27), crown_r * rng.uniform(0.13, 0.20)))

    for li, (ox, oy, oz, r_xy, r_z) in enumerate(lobe_specs):
        b0 = bmesh.new()
        bmesh.ops.create_icosphere(b0, subdivisions=2, radius=1.0)
        v_map = {}
        for v in b0.verts:
            mod = (
                1.0
                + 0.26 * math.sin(5.4 * v.co.x + li * 1.7) * math.cos(4.8 * v.co.y - idx * 1.3)
                + 0.16 * math.cos(7.2 * v.co.z + li * 0.9)
            )
            p = Vector((wx + ox + v.co.x * r_xy * mod, wy + oy + v.co.y * r_xy * mod, gz + oz + v.co.z * r_z * mod))
            # Kẹp mềm vào trong lòng vòm pha lê (clearance >= 0,68 m)
            r_allow = float(lay.dome_inner_radius_at_z(p.z, clearance=0.68))
            r_cur = math.hypot(p.x, p.y)
            if r_cur > r_allow and r_cur > 1e-4:
                p.x *= r_allow / r_cur
                p.y *= r_allow / r_cur
            v_map[v] = bm.verts.new(p)
        for f in b0.faces:
            nf = bm.faces.new([v_map[v] for v in f.verts])
            nf.material_index = 1
            for lp in nf.loops:
                lp[uv_lay].uv = (0.5 + 0.55 * (lp.vert.co.x - wx) / crown_r, 0.5 + 0.55 * (lp.vert.co.z - gz) / height)
        b0.free()

    return _link_bmesh_object(scene, bm, f"SSA_flank_tree_{idx}_mesh", [mats_dict["flank_bark"], mats_dict["flank_leaf"]], t_grp, smooth=False)


def build_celtic_village(ctx: Ctx, parent: bpy.types.Object) -> None:
    scene = ctx.scene
    m = ctx.mats

    house_objs = []
    # 6.1. 3 Nhà tròn mái nón (`SSA_roundhouse_0..2`) + 1 Chòi kho tròn tiền cảnh phải (`SSA_village_cottage_front`)
    for idx, sx, sy, diam, wall_h, roof_h, dyaw in lay.ROUNDHOUSE_SPECS:
        house_objs.append(_build_roundhouse_2manifold(scene, f"SSA_roundhouse_{idx}", sx, sy, diam, wall_h, roof_h, dyaw, m, parent))

    gsx, gsy, gdiam, gwh, grh, gdyaw = lay.FRONT_GRANARY_SPEC
    house_objs.append(_build_roundhouse_2manifold(scene, "SSA_village_cottage_front", gsx, gsy, gdiam, gwh, grh, gdyaw, m, parent))

    # 6.2. 2 Nhà chữ nhật mái tranh dốc đôi (`SSA_rect_house_0..1`)
    for idx, sx, sy, wx_s, dy_s, wall_h, gab_h, yaw_d, gab_front in lay.RECT_HOUSE_SPECS:
        house_objs.append(_build_rect_house_2manifold(scene, f"SSA_rect_house_{idx}", sx, sy, wx_s, dy_s, wall_h, gab_h, yaw_d, gab_front, m, parent))

    # 6.3. Giếng Đá Cổ Mái Gỗ Dốc Đôi (`SSA_stone_well`)
    wsx, wsy = lay.WELL_SXY
    wgz = float(lay.terrain_height_sxy(wsx, wsy))
    wwx, wwy, _ = lay.s2w(wsx, wsy, 0.0)
    wyaw = lay.yaw_s2w(math.radians(8.0))
    ax_wx = Vector((math.cos(wyaw), math.sin(wyaw), 0.0))
    ax_wy = Vector((-math.sin(wyaw), math.cos(wyaw), 0.0))
    ax_wz = Vector((0.0, 0.0, 1.0))

    bm_well = bmesh.new()
    # Thành giếng rỗng tròn + đáy nước giếng (mat 0 = cottage_stone, mat 1 = wattle_timber, mat 2 = well_water)
    prof_well = [
        (0.12, wgz - 0.30, 0),
        (1.08, wgz - 0.30, 0),
        (1.08, wgz + 0.88, 0),
        (0.76, wgz + 0.88, 0),
        (0.74, wgz + 0.42, 2),
        (0.12, wgz + 0.42, 2),
    ]
    _add_revolved_profile_2manifold(bm_well, prof_well, n_seg=24, center_xy=(wwx, wwy), uv_scale=0.55)
    p_wc = Vector((wwx, wwy, wgz))
    for sp_s in (-0.92, 0.92):
        _add_oriented_box_to_bm(bm_well, p_wc + ax_wx * sp_s + ax_wz * 0.94, ax_wx, ax_wy, ax_wz, (0.08, 0.08, 1.16), mat_idx=1)
        # Trụ đứng đỡ đòn dông chữ A trên xà ngang giếng
        _add_oriented_box_to_bm(bm_well, p_wc + ax_wx * sp_s + ax_wz * 2.26, ax_wx, ax_wy, ax_wz, (0.065, 0.065, 0.22), mat_idx=1)
    _add_oriented_box_to_bm(bm_well, p_wc + ax_wz * 2.06, ax_wx, ax_wy, ax_wz, (1.06, 0.075, 0.075), mat_idx=1)
    _add_oriented_box_to_bm(bm_well, p_wc + ax_wz * 2.48, ax_wx, ax_wy, ax_wz, (1.20, 0.075, 0.075), mat_idx=1)  # Đòn dông đỉnh mái giếng
    # Mái gỗ dốc chữ A xuôi nước chuẩn (`ang_sl = -27° * sl_s` -> cao ở sống nóc y=0, dốc xuống 2 diềm mái!)
    for sl_s in (-1.0, 1.0):
        ang_sl = math.radians(-27.0 * sl_s)
        y_sl = ax_wy * math.cos(ang_sl) + ax_wz * math.sin(ang_sl)
        z_sl = -ax_wy * math.sin(ang_sl) + ax_wz * math.cos(ang_sl)
        _add_oriented_box_to_bm(bm_well, p_wc + ax_wy * (sl_s * 0.50) + ax_wz * 2.28, ax_wx, y_sl, z_sl, (1.18, 0.64, 0.07), mat_idx=1)
    _link_bmesh_object(scene, bm_well, "SSA_stone_well", [m["cottage_stone"], m["wattle_timber"], m["well_water"]], parent, smooth=True)

    # 6.4. Xe Kéo Gỗ 2 Bánh (`SSA_wooden_cart`)
    csx, csy = lay.CART_SXY
    cgz = float(lay.terrain_height_sxy(csx, csy))
    cwx, cwy, _ = lay.s2w(csx, csy, 0.0)
    cyaw = lay.yaw_s2w(math.radians(-16.0))
    ax_cx = Vector((math.cos(cyaw), math.sin(cyaw), 0.0))
    ax_cy = Vector((-math.sin(cyaw), math.cos(cyaw), 0.0))
    ax_cz = Vector((0.0, 0.0, 1.0))
    p_cc = Vector((cwx, cwy, cgz - 0.18))

    bm_cart = bmesh.new()
    _add_oriented_box_to_bm(bm_cart, p_cc + ax_cz * 0.64, ax_cx, ax_cy, ax_cz, (0.78, 1.12, 0.08), mat_idx=0)
    for s_sd in (-0.72, 0.72):
        _add_oriented_box_to_bm(bm_cart, p_cc + ax_cx * s_sd + ax_cz * 0.96, ax_cx, ax_cy, ax_cz, (0.06, 1.10, 0.22), mat_idx=0)
    for s_sh in (-0.46, 0.46):
        sh_y = (ax_cy * 0.96 - ax_cz * 0.26).normalized()
        sh_z = ax_cx.cross(sh_y).normalized()
        _add_oriented_box_to_bm(bm_cart, p_cc + ax_cx * s_sh - ax_cy * 1.55 + ax_cz * 0.44, ax_cx, sh_y, sh_z, (0.055, 0.72, 0.055), mat_idx=0)
    for s_wh in (-0.90, 0.90):
        # Bánh xe gỗ đặc vát rãnh 18 cạnh 2-manifold
        bm_w = bmesh.new()
        _add_revolved_profile_2manifold(
            bm_w,
            [(0.06, -0.055, 0), (0.58, -0.055, 0), (0.58, 0.055, 0), (0.06, 0.055, 0)],
            n_seg=18, center_xy=(0.0, 0.0), uv_scale=0.65,
        )
        bm_w.transform(Matrix.Translation(p_cc + ax_cx * s_wh + ax_cz * 0.58) @ Matrix.Rotation(cyaw, 4, "Z") @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
        uv_c = bm_cart.loops.layers.uv.verify()
        vmap = {v: bm_cart.verts.new(v.co) for v in bm_w.verts}
        for f in bm_w.faces:
            nf = bm_cart.faces.new([vmap[v] for v in f.verts])
            for lp in nf.loops:
                lp[uv_c].uv = (0.4, 0.4)
        bm_w.free()
    _link_bmesh_object(scene, bm_cart, "SSA_wooden_cart", [m["wattle_timber"]], parent, smooth=True)

    # 6.5. Lán Gỗ Củi Mái Dốc Đôi + Chóp Củi Xếp (`SSA_small_shed`)
    ssx, ssy = lay.SHED_SXY
    sgz = float(lay.terrain_height_sxy(ssx, ssy))
    swx, swy, _ = lay.s2w(ssx, ssy, 0.0)
    syaw = lay.yaw_s2w(math.radians(-26.0))
    ax_sx = Vector((math.cos(syaw), math.sin(syaw), 0.0))
    ax_sy = Vector((-math.sin(syaw), math.cos(syaw), 0.0))
    ax_sz = Vector((0.0, 0.0, 1.0))
    p_sc = Vector((swx, swy, sgz))

    bm_shed = bmesh.new()
    for px_s in (-1.62, 1.62):
        for py_s in (-1.05, 1.05):
            _add_oriented_box_to_bm(bm_shed, p_sc + ax_sx * px_s + ax_sy * py_s + ax_sz * 0.82, ax_sx, ax_sy, ax_sz, (0.095, 0.095, 1.10), mat_idx=0)
        # Xà ngang đầu hồi & trụ chống đòn dông chữ A
        _add_oriented_box_to_bm(bm_shed, p_sc + ax_sx * px_s + ax_sz * 1.92, ax_sx, ax_sy, ax_sz, (0.08, 1.14, 0.075), mat_idx=0)
        _add_oriented_box_to_bm(bm_shed, p_sc + ax_sx * px_s + ax_sz * 2.22, ax_sx, ax_sy, ax_sz, (0.075, 0.075, 0.28), mat_idx=0)
    for py_b in (-1.05, 1.05):
        _add_oriented_box_to_bm(bm_shed, p_sc + ax_sy * py_b + ax_sz * 1.92, ax_sx, ax_sy, ax_sz, (1.76, 0.075, 0.075), mat_idx=0)
    _add_oriented_box_to_bm(bm_shed, p_sc + ax_sz * 2.52, ax_sx, ax_sy, ax_sz, (1.98, 0.085, 0.085), mat_idx=0)  # Đòn dông đỉnh mái chữ A
    # Hai mái ván dốc chữ A xuôi nước chuẩn (`ang_sl = -26° * sl_s` -> đỉnh nhọn ở giữa z=2,58 m, dốc xuôi xuống 2 bên diềm z=1,84 m!)
    for sl_s in (-1.0, 1.0):
        ang_sl = math.radians(-26.0 * sl_s)
        y_sl = ax_sy * math.cos(ang_sl) + ax_sz * math.sin(ang_sl)
        z_sl = -ax_sy * math.sin(ang_sl) + ax_sz * math.cos(ang_sl)
        _add_oriented_box_to_bm(bm_shed, p_sc + ax_sy * (sl_s * 0.74) + ax_sz * 2.22, ax_sx, y_sl, z_sl, (1.96, 0.88, 0.075), mat_idx=0)
    # Các khúc củi xếp bên dưới lán
    for ilog in range(8):
        ri, ci_l = ilog // 4, (ilog % 4) - 1.5
        _add_oriented_box_to_bm(bm_shed, p_sc + ax_sx * (ci_l * 0.44) + ax_sz * (0.20 + ri * 0.28), ax_sx, ax_sy, ax_sz, (0.18, 0.82, 0.12), mat_idx=0)
    # Chóp củi dựng chữ A nhỏ phía sau lán (`TEEPEE_SXY`)
    tsx, tsy = lay.TEEPEE_SXY
    tgz = float(lay.terrain_height_sxy(tsx, tsy))
    twx, twy, _ = lay.s2w(tsx, tsy, 0.0)
    for kp in range(5):
        ap = (2.0 * math.pi * kp) / 5.0
        p_bot = Vector((twx + 0.62 * math.cos(ap), twy + 0.62 * math.sin(ap), tgz - 0.10))
        p_top = Vector((twx + 0.08 * math.cos(ap), twy + 0.08 * math.sin(ap), tgz + 1.55))
        _add_capped_swept_tube_2manifold(bm_shed, [(p_bot, 0.085), (p_top, 0.055)], n_sides=6, mat_idx=0, rib_amp=0.04, seed=kp)
    _link_bmesh_object(scene, bm_shed, "SSA_small_shed", [m["wattle_timber"]], parent, smooth=True)

    # 6.6. 4 Cung Tường Rào Đá Hộc Xếp Khan Bất Đối Xứng + Hàng Cọc Gỗ (`SSA_fence_0..3`)
    for f_idx, r_arc, d_start, d_end in lay.FENCE_ARC_SPECS:
        bm_f = bmesh.new()
        rng_f = random.Random(330 + f_idx * 19)
        n_stones = max(12, int(abs(d_end - d_start) * 1.15))
        for is_t in range(n_stones):
            for row_i in range(2):
                tf = (is_t + 0.5 + 0.24 * (row_i - 0.5) + rng_f.uniform(-0.10, 0.10)) / n_stones
                deg = d_start + (d_end - d_start) * max(0.02, min(0.98, tf))
                rad_d = math.radians(deg)
                r_jit = r_arc + rng_f.uniform(-0.08, 0.08)
                fsx = r_jit * math.sin(rad_d)
                fsy = -r_jit * math.cos(rad_d)
                fgz = float(lay.terrain_height_sxy(fsx, fsy))
                h_blk = rng_f.uniform(0.15, 0.25)
                w_blk = rng_f.uniform(0.32, 0.56)
                d_blk = rng_f.uniform(0.20, 0.31) - 0.03 * row_i
                fw = Vector(lay.s2w(fsx, fsy, fgz + 0.14 + row_i * 0.31 + rng_f.uniform(-0.03, 0.04)))
                fyaw = lay.yaw_s2w(-rad_d + rng_f.uniform(-0.14, 0.14))
                tx_v = Vector((math.cos(fyaw), math.sin(fyaw), rng_f.uniform(-0.05, 0.05))).normalized()
                up_v = Vector((rng_f.uniform(-0.04, 0.04), rng_f.uniform(-0.04, 0.04), 1.0)).normalized()
                ry_v = up_v.cross(tx_v).normalized()
                tx_v = ry_v.cross(up_v).normalized()
                _add_oriented_box_to_bm(bm_f, fw, tx_v, ry_v, up_v, (w_blk, d_blk, h_blk), mat_idx=0)
        # Hàng cọc gỗ mộc phía trong bờ đá
        n_posts = max(5, int(abs(d_end - d_start) * 0.45))
        for ip in range(n_posts):
            deg = d_start + (d_end - d_start) * ((ip + 0.5) / n_posts)
            rad_d = math.radians(deg)
            psx = (r_arc - 0.50) * math.sin(rad_d)
            psy = -(r_arc - 0.50) * math.cos(rad_d)
            pgz = float(lay.terrain_height_sxy(psx, psy))
            pw = Vector(lay.s2w(psx, psy, pgz + 0.46 + rng_f.uniform(-0.05, 0.06)))
            fyaw = lay.yaw_s2w(-rad_d + rng_f.uniform(-0.08, 0.08))
            _add_oriented_box_to_bm(
                bm_f, pw,
                Vector((math.cos(fyaw), math.sin(fyaw), 0.0)),
                Vector((-math.sin(fyaw), math.cos(fyaw), 0.0)),
                Vector((0, 0, 1)),
                (0.065, 0.065, 0.56), mat_idx=1,
            )
        _link_bmesh_object(scene, bm_f, f"SSA_fence_{f_idx}", [m["cottage_stone"], m["wattle_timber"]], parent, smooth=False)

    # 6.7. 3 Lùm Cây Cổ Thụ Hai Bên Cánh Trong Vòm Kính (`SSA_flank_tree_0..2`)
    for t_idx, tsx, tsy, th_t, cr_t in lay.FLANK_TREE_SPECS:
        _build_flank_tree_2manifold(scene, t_idx, tsx, tsy, th_t, cr_t, m, parent)

    # Kiểm toán độ kín `2-manifold` của toàn bộ nhà Celtic
    h_open = 0
    h_nm = 0
    for hob in house_objs:
        bm_c = bmesh.new()
        bm_c.from_mesh(hob.data)
        bmesh.ops.remove_doubles(bm_c, verts=bm_c.verts[:], dist=1e-5)
        h_open += sum(1 for e in bm_c.edges if len(e.link_faces) == 1)
        h_nm += sum(1 for e in bm_c.edges if not e.is_manifold)
        bm_c.free()
    ctx.village_qa = {
        "houses_count": len(house_objs),
        "houses_open_edges": h_open,
        "houses_non_manifold_edges": h_nm,
    }


# ==============================================================================
# 7. VÒM BÁN CẦU PHA LÊ KẾT GIỚI & VÀNH ĐỒNG CHÂN VÒM (`2-MANIFOLD` + `BLEND`)
# ==============================================================================

def build_glass_dome(ctx: Ctx, parent: bpy.types.Object) -> None:
    scene = ctx.scene
    m = ctx.mats

    # 7.1. Vành đồng cổ chân vòm (`SSA_dome_base_collar`, 100% 2-manifold $T^2$ tách biệt khỏi `SSA_base_disc` & `SSA_ground_turf`!)
    # `SSA_base_disc` bậc trong ở r = 32.54 m (z = 1.84 m); `SSA_ground_turf` mép ngoài ở r = 32.08 m -> đặt vành đồng ở r = 32.14 .. 32.50 m, z = 1.90 .. 2.34 m!
    bm_col = bmesh.new()
    _add_closed_tube_ring(bm_col, 32.14, 32.50, 1.90, 2.34, n_seg=160, mat_idx=0)
    _link_bmesh_object(scene, bm_col, "SSA_dome_base_collar", [m["base_bronze"]], parent, smooth=True)

    # 7.2. Vòm Bán Cầu Pha Lê Đơn Lớp (`SSA_glass_dome`, `alphaMode = BLEND`, ánh xạ cầu `(u = azimuth, v = phi/(pi/2))`)
    bm_d = bmesh.new()
    uv_d = bm_d.loops.layers.uv.new("UVMap")
    n_az, n_el = 96, 36
    z0_d = 2.35  # Bắt đầu ngay trên vành đồng (+1 cm) để 0 giao cắt với vành đồng!
    h_span = lay.Z_DOME_APEX - z0_d

    rings = []
    for ie in range(n_el):
        vf = ie / n_el
        phi = (math.pi * 0.5) * vf
        rr = lay.R_DOME * math.cos(phi)
        zz = z0_d + h_span * math.sin(phi)
        row = []
        for ia in range(n_az):
            ang = (2.0 * math.pi * ia) / n_az
            v = bm_d.verts.new((rr * math.cos(ang), rr * math.sin(ang), zz))
            row.append(v)
        rings.append((row, vf))

    v_apex = bm_d.verts.new((0.0, 0.0, lay.Z_DOME_APEX))

    for ie in range(n_el - 1):
        r0, vf0 = rings[ie]
        r1, vf1 = rings[ie + 1]
        for ia in range(n_az):
            ian = (ia + 1) % n_az
            u0, u1 = ia / n_az, (ia + 1) / n_az
            f = bm_d.faces.new((r0[ia], r0[ian], r1[ian], r1[ia]))
            for lp, uvc in zip(f.loops, ((u0, vf0), (u1, vf0), (u1, vf1), (u0, vf1))):
                lp[uv_d].uv = uvc

    r_last, vf_last = rings[-1]
    for ia in range(n_az):
        ian = (ia + 1) % n_az
        u0, u1 = ia / n_az, (ia + 1) / n_az
        f = bm_d.faces.new((r_last[ia], r_last[ian], v_apex))
        for lp, uvc in zip(f.loops, ((u0, vf_last), (u1, vf_last), (0.5 * (u0 + u1), 1.0))):
            lp[uv_d].uv = uvc

    _link_bmesh_object(scene, bm_d, "SSA_glass_dome", [m["glass_dome"]], parent, smooth=True)
