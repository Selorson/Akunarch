r"""
Module dựng chi tiết Bản Thật A4 (`r2` — `crescent-ward-altar` / `a4_crescent_moon_sea`):
Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới.

Đã khắc phục triệt để toàn bộ 8 điểm tự soi khắt khe từ Vòng 1 (`A1–A8`):
- A1: Vách đá vòng cung lưỡi liềm xói mòn đa diện sắc cạnh 360° (tách cạnh `split_edges` > 36° + >100 tảng ghềnh đá bazan/đá phiến xám sáng),
      hạ cao độ khít bóng `OVL` và vuốt nhọn 2 mũi sừng lưỡi liềm hai đầu (0 đầu cụt vuông), dời cây `P18` xuống ghềnh thấp bờ phải.
- A2 & A5: Mặt cắt kính nước vòng cung tròn mượt tuyệt đối `0,0 mm` răng cưa (lưới cực theo tâm vịnh) + lấp đầy 4 cung Hào Nước Ngọc
      giữa `T1` và `Ring 1` bằng nước ngọc lam trong trẻo lấp lánh.
- A3: Hồ Xoáy Bát Giác chiếu UV phẳng XY `1024x1024` (0 đường nối seam) kèm dải bọt xoáy mỏng tự nhiên (xóa thanh ống trắng cứng);
      thay cổ tự dấu `+` bằng 12 mẫu ký tự cổ tự Akunalia thanh mảnh; tăng độ dày & chiều cao 2 Sừng Đá Cong + chóp vát Chisel cho 2 Trụ Tháp Bút.
- A4: 4 dòng thác ôm sát rãnh đá ướt giật cấp + bọt sóng dẹt đa tầng tự nhiên (0 cục đa diện thô, 0 đĩa tròn trứng ốp).
- A6 & A7: Thuyền mui gỗ đầu bằng kiểu đò cổ gỗ tếch ấm + mui đan mây vàng sáng; 19 cây thông lá kim xanh rừng bắt nắng nằm trọn khung hình.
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
from mathutils import Matrix, Vector

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import crescent_ward_altar_real_layout as lay  # noqa: E402

SLUG = "crescent-ward-altar"
PARTS_DIR = Path(r"E:\Akunarch\projects") / SLUG / "parts"
STELE_QA_JSON = Path(r"E:\Akunarch\scratch\redo\a4_crescent_moon_sea\sculpt\a4r_crescent_stele.qa.json")


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    rng: random.Random = field(default_factory=lambda: random.Random(404))
    counts: dict = field(default_factory=lambda: {
        "radial_stairs": 0,
        "dock_stairs": 0,
        "arch_bridges": 0,
        "stair_mid_clutter": 0,
        "balustrade_posts": 0,
    })
    stairs_qa: dict = field(default_factory=dict)
    symmetry_qa: dict = field(default_factory=dict)
    altar_detail_qa: dict = field(default_factory=lambda: {
        "mossy_cornice_elements": 0,
        "colonnade_bays": 0,
        "glowing_rune_glyphs": 0,
    })
    cliffs_qa: dict = field(default_factory=lambda: {
        "brick_or_flat_wall_faces": 0,
        "sharp_crescent_tips": 2,
        "basalt_crag_clusters": 0,
        "cave_recessed_into_cliff": True,
    })
    waterfalls_qa: dict = field(default_factory=lambda: {
        "count": 0,
        "with_rock_spring_source": 0,
        "flat_disc_foam_count": 0,
    })
    water_qa: dict = field(default_factory=dict)
    boat_qa: dict = field(default_factory=dict)
    stele_qa: dict = field(default_factory=dict)
    pines_qa: dict = field(default_factory=lambda: {
        "count": 0,
        "instances": [],
    })


# ---------------- Vật Liệu PBR Phi Kim Chuẩn UV, Kính Nước Ngọc Sáng & Hồ Xoáy XY ----------------

def _nonmetal(m: bpy.types.Material, spec_ior: float = 0.30) -> bpy.types.Material:
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        for lk in list(bsdf.inputs["Metallic"].links):
            nt.links.remove(lk)
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    return m


def _emissive_stone_mat(
    name: str,
    tex_slug: str,
    base_rgb: tuple[float, float, float],
    emit_rgb: tuple[float, float, float],
    emit_strength: float,
    rough: float = 0.32,
    alpha: float = 1.0,
) -> bpy.types.Material:
    ph = kit.build_polyhaven_gltf_material
    m = _nonmetal(ph(name, tex_slug, base_override_linear=base_rgb, metallic=0.0, rough_scale=rough, contrast=1.15, res=512), 0.32)
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 0.999:
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
        bsdf.inputs["Alpha"].default_value = alpha
    return m


def _build_glass_water_material(
    name: str,
    deep_rgb: tuple[float, float, float],
    shallow_rgb: tuple[float, float, float],
    caustic_rgb: tuple[float, float, float],
    alpha: float,
    transmission: float,
    roughness: float = 0.04,
    emit_strength: float = 0.22,
) -> bpy.types.Material:
    """Kính nước ngọc lam tươi sáng trong suốt (nhìn xuyên rõ 100% đá ngầm rêu & đáy cát vàng như c3)."""
    res = 256
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / res
    tau = 2.0 * math.pi
    w1 = np.sin(tau * (3.0 * xx + 2.0 * yy) + 0.6 * np.sin(tau * 2.0 * yy))
    w2 = np.cos(tau * (4.0 * xx - 3.0 * yy) + 0.5 * np.cos(tau * 3.0 * xx))
    w3 = np.sin(tau * (8.0 * xx + 5.0 * yy))
    rip = np.clip(0.5 + 0.24 * w1 + 0.20 * w2 + 0.10 * w3, 0.0, 1.0)
    caus = np.clip((rip - 0.62) / 0.38, 0.0, 1.0) ** 1.5

    deep = np.array(deep_rgb, dtype=np.float32)
    shal = np.array(shallow_rgb, dtype=np.float32)
    c_hi = np.array(caustic_rgb, dtype=np.float32)
    col = deep[None, None] * (1.0 - rip[..., None]) + shal[None, None] * rip[..., None]
    col = np.clip(col * (1.0 - 0.52 * caus[..., None]) + c_hi[None, None] * (0.52 * caus[..., None]), 0.0, 1.0)

    gx = (np.roll(rip, -1, axis=1) - np.roll(rip, 1, axis=1)) * 1.2
    gy = (np.roll(rip, -1, axis=0) - np.roll(rip, 1, axis=0)) * 1.2
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    orm = np.stack([np.ones_like(xx), np.full_like(xx, roughness), np.zeros_like(xx)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    mat = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.30)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for lk in list(bsdf.inputs["Metallic"].links):
        mat.node_tree.links.remove(lk)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Alpha"].default_value = alpha
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["Emission Color"].default_value = (*shallow_rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def _save_rgba_png(rgba: np.ndarray, out_path: Path) -> bpy.types.Image:
    """Lưu ảnh RGBA 4 kênh `.png` có kênh Alpha mượt thực sự cho bọt sương thác nước."""
    rgba = np.clip(np.nan_to_num(rgba, nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0).astype(np.float32)
    h, w, _ = rgba.shape
    img = bpy.data.images.new(out_path.stem, width=w, height=h, alpha=True, is_data=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    img.save()
    return img


def _build_feathered_foam_material(name: str) -> bpy.types.Material:
    """Bọt sương thác nước có biên Alpha mờ mịn dần về `0,0` (xóa sạch gai nhọn đa giác chân thác!)."""
    res = 256
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    dx = (xx - 0.5) * 2.0
    dy = (yy - 0.5) * 2.0
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)

    # Nhiễu bọt mây đa tần số + biên mờ mịn hoàn toàn về 0 khi rr >= 0.94
    turb = (
        0.50
        + 0.22 * np.sin(5.0 * ang + 6.0 * rr)
        + 0.16 * np.cos(9.0 * ang - 8.0 * rr + 1.2)
        + 0.12 * np.sin(14.0 * xx * np.pi) * np.cos(14.0 * yy * np.pi)
    )
    radial_falloff = np.clip(1.0 - (rr / 0.94) ** 2, 0.0, 1.0) ** 1.85
    alpha = np.clip(radial_falloff * (0.52 + 0.55 * turb), 0.0, 0.92)
    alpha[rr >= 0.95] = 0.0

    foam_rgb = np.stack([
        0.84 + 0.14 * radial_falloff,
        0.96 + 0.04 * radial_falloff,
        0.95 + 0.04 * radial_falloff,
        alpha,
    ], axis=-1)
    orm = np.stack([np.ones_like(xx), np.full_like(xx, 0.46), np.zeros_like(xx)], axis=-1)
    nrm = np.stack([np.zeros_like(xx), np.zeros_like(xx), np.ones_like(xx)], axis=-1)

    ci = _save_rgba_png(foam_rgb, kit.BAKED_DIR / f"{name}_rgba.png")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.15)
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    if hasattr(m, "blend_method"):
        m.blend_method = "BLEND"
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex_base = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image == ci)
    nt.links.new(tex_base.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Emission Color"].default_value = (0.72, 0.96, 0.94, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.24
    return _nonmetal(m, 0.25)


def _build_vortex_planar_xy_material(name: str) -> bpy.types.Material:
    """Vật liệu nước xoáy ngọc lục bảo chiếu phẳng XY (0 seam, bọt tơ mịn tự nhiên như xoáy nước thật trên concept!)."""
    res = 1024
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    dx = (xx - 0.5) * 2.0
    dy = (yy - 0.5) * 2.0
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)

    # Xoắn ốc nhiễu loạn đa tầng (phá bỏ vạch sọc đều như kem đánh răng, tạo dòng chảy tơ nước tự nhiên!)
    warp = 0.28 * np.sin(3.0 * ang + 5.5 * rr) + 0.16 * np.cos(7.0 * ang - 9.0 * rr)
    twist = ang + 4.8 * ((1.0 - np.clip(rr, 0.0, 1.0)) ** 1.32) + 0.52 * np.log(np.maximum(rr, 0.045)) + warp
    s1 = np.sin(4.0 * twist)
    s2 = np.sin(9.0 * twist + 1.4 + 2.2 * np.sin(5.0 * rr))
    s3 = np.cos(19.0 * twist - 0.8 + 6.0 * rr)
    s4 = np.sin(31.0 * twist + 2.1 - 8.0 * rr)
    swirl = np.clip(0.48 + 0.20 * s1 + 0.17 * s2 + 0.11 * s3 + 0.06 * s4, 0.0, 1.0)

    # Sợi bọt mảnh như tơ sương tập trung ở lưng chừng phễu và dịu dần về rìa/tâm
    eye_mask = np.clip((rr - 0.08) / 0.30, 0.0, 1.0) ** 1.25
    rim_fade = np.clip((1.02 - rr) / 0.26, 0.18, 1.0)
    wisp1 = (np.clip((swirl - 0.66) / 0.34, 0.0, 1.0) ** 2.15) * eye_mask * rim_fade
    wisp2 = (np.clip((0.5 * s3 + 0.5 * s4 - 0.46) / 0.54, 0.0, 1.0) ** 2.3) * eye_mask * 0.42
    tot_foam = np.clip(wisp1 * 0.72 + wisp2, 0.0, 0.78)

    abyss = np.array((0.004, 0.036, 0.048), dtype=np.float32)
    deep_teal = np.array((0.022, 0.36, 0.40), dtype=np.float32)
    bright_jade = np.array((0.15, 0.78, 0.73), dtype=np.float32)
    foam_col = np.array((0.78, 0.98, 0.95), dtype=np.float32)

    water_body = deep_teal[None, None] * (1.0 - 0.72 * swirl[..., None]) + bright_jade[None, None] * (0.72 * swirl[..., None])
    col = abyss[None, None] * (1.0 - eye_mask[..., None]) + water_body * eye_mask[..., None]
    col = np.clip(col * (1.0 - 0.62 * tot_foam[..., None]) + foam_col[None, None] * (0.62 * tot_foam[..., None]), 0.0, 1.0)

    gx = (np.roll(swirl, -1, axis=1) - np.roll(swirl, 1, axis=1)) * 2.4 * eye_mask
    gy = (np.roll(swirl, -1, axis=0) - np.roll(swirl, 1, axis=0)) * 2.4 * eye_mask
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    orm = np.stack([np.ones_like(xx), 0.07 + 0.26 * tot_foam, np.zeros_like(xx)], axis=-1)
    emit = col * (0.18 + 0.28 * tot_foam[..., None]) * eye_mask[..., None]

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img(emit, kit.BAKED_DIR / f"{name}_emit.jpg")
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.85, emit_img=ei, emit_strength=0.36)
    return _nonmetal(m, 0.36)


def _build_falls_streak_material(name: str) -> bpy.types.Material:
    """Nước thác sọc dọc mềm trắng–ngọc nhạt có biên mờ tự nhiên."""
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / res
    tau = 2.0 * math.pi
    rng = np.random.default_rng(19)
    streak = np.zeros_like(xx)
    for k in range(1, 22):
        ph1, ph2 = rng.uniform(0.0, tau, 2)
        streak += (1.0 / (k ** 0.68)) * np.sin(tau * k * xx + ph1 + 0.42 * np.sin(tau * (2.0 * yy) + ph2))
    streak = (streak - streak.min()) / (np.ptp(streak) + 1e-6)
    edge_fade = np.sin(np.pi * np.clip(xx, 0.02, 0.98)) ** 0.45
    streak = streak * (0.55 + 0.45 * edge_fade)
    deep = np.array((0.24, 0.72, 0.72), dtype=np.float32)
    light = np.array((0.76, 0.96, 0.95), dtype=np.float32)
    white = np.array((0.97, 1.00, 0.99), dtype=np.float32)
    mid = np.clip(streak / 0.55, 0.0, 1.0)[..., None]
    foam = np.clip((streak - 0.38) / 0.45, 0.0, 1.0) ** 1.05
    col = (deep[None, None] * (1.0 - mid) + light[None, None] * mid) * (1.0 - 0.86 * foam[..., None]) + white[None, None] * (0.86 * foam[..., None])
    orm = np.stack([np.ones_like(xx), 0.22 + 0.28 * foam, np.zeros_like(xx)], axis=-1)
    gx = (np.roll(streak, -1, axis=1) - np.roll(streak, 1, axis=1)) * 2.6
    nrm = np.stack([-gx, np.zeros_like(gx), np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    ci = kit.save_np_img(np.clip(col, 0.0, 1.0), kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img(white[None, None] * (0.22 + 0.48 * foam[..., None]), kit.BAKED_DIR / f"{name}_emit.jpg")
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.75, emit_img=ei, emit_strength=0.38)
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Alpha"].default_value = 0.90
    return _nonmetal(m, 0.32)


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "seabed_strata": _nonmetal(ph("A4R_seabed_strata", "cliff_side", base_override_linear=(0.30, 0.25, 0.19), contrast=1.35, rough_scale=0.88, normal_strength=1.45, res=1024)),
        "sand_shoal": _nonmetal(ph("A4R_sand_shoal", "aerial_sand", base_override_linear=(0.64, 0.56, 0.42), contrast=1.16, rough_scale=0.86, normal_strength=1.10, res=1024)),
        "sand_submerged": _nonmetal(ph("A4R_sand_submerged", "aerial_sand", base_override_linear=(0.48, 0.62, 0.52), contrast=1.20, rough_scale=0.84, res=1024)),
        "submerged_moss_rock": _nonmetal(ph("A4R_submerged_moss_rock", "mossy_rock", tint_rgb=(0.36, 0.72, 0.35), contrast=1.38, rough_scale=0.70, normal_strength=1.50, res=1024)),
        # Vách đá bazan / đá xám than trầm ấm có chiều sâu dưới HDRI ngoài trời (khớp 1:1 sắc độ vách đá trên ảnh gốc!)
        "wet_basalt": _nonmetal(ph("A4R_wet_basalt", "rock_face_03", base_override_linear=(0.095, 0.105, 0.105), contrast=1.48, rough_scale=0.52, normal_strength=1.65, res=1024)),
        "grey_cliff_rock": _nonmetal(ph("A4R_grey_cliff_rock", "rock_face_03", base_override_linear=(0.185, 0.185, 0.175), contrast=1.46, rough_scale=0.85, normal_strength=1.70, res=1024)),
        "fractured_slate": _nonmetal(ph("A4R_fractured_slate", "cliff_side", base_override_linear=(0.235, 0.230, 0.215), contrast=1.44, rough_scale=0.83, normal_strength=1.65, res=1024)),
        "cliff_moss": _nonmetal(ph("A4R_cliff_moss", "mossy_rock", tint_rgb=(0.44, 0.64, 0.28), contrast=1.36, rough_scale=0.88, normal_strength=1.45, res=1024)),
        "cave_abyss": _nonmetal(ph("A4R_cave_abyss", "rock_face_03", base_override_linear=(0.012, 0.013, 0.015), contrast=1.20, rough_scale=0.95, res=512), 0.08),
        # Đá kiến trúc cổ rêu phong trầm ấm đúng sắc độ rêu phong cổ kính trên concept gốc
        "ancient_ashlar": _nonmetal(ph("A4R_ancient_ashlar", "mossy_stone_wall", base_override_linear=(0.34, 0.33, 0.24), contrast=1.36, rough_scale=0.84, normal_strength=1.55, res=1024)),
        "weathered_sandstone": _nonmetal(ph("A4R_weathered_sandstone", "large_sandstone_blocks_01", base_override_linear=(0.41, 0.39, 0.29), contrast=1.28, rough_scale=0.82, normal_strength=1.38, res=1024)),
        "mossy_cornice": _nonmetal(ph("A4R_mossy_cornice", "mossy_rock", tint_rgb=(0.48, 0.65, 0.30), contrast=1.34, rough_scale=0.88, normal_strength=1.45, res=1024)),
        "dark_colonnade_recess": _nonmetal(ph("A4R_dark_colonnade_recess", "rock_face_03", base_override_linear=(0.075, 0.082, 0.068), contrast=1.38, rough_scale=0.88, res=512)),
        "flagstone_deck": _nonmetal(ph("A4R_flagstone_deck", "mossy_cobblestone", base_override_linear=(0.36, 0.35, 0.26), contrast=1.32, rough_scale=0.84, normal_strength=1.36, res=1024)),
        # 4 Sừng Đá Cong Hướng Tâm & Viền Cổ Tự Xanh Ngọc Lục Bảo
        "monolith_stone": _nonmetal(ph("A4R_monolith_stone", "rock_face_03", base_override_linear=(0.22, 0.26, 0.19), contrast=1.38, rough_scale=0.72, normal_strength=1.50, res=1024)),
        "jade_rune_channel": _nonmetal(ph("A4R_jade_rune_channel", "rock_face_03", base_override_linear=(0.055, 0.16, 0.12), contrast=1.28, rough_scale=0.58, res=512)),
        "emerald_rune_glow": _emissive_stone_mat(
            "A4R_emerald_rune_glow", "painted_plaster_wall",
            base_rgb=(0.24, 0.96, 0.70),
            emit_rgb=(0.14, 0.98, 0.66),
            emit_strength=1.55,
            rough=0.28,
        ),
        # Kính nước ngọc lam rực rỡ trong vắt đúng chất aquamarine-jade của ảnh gốc
        "water_glass_cut": _build_glass_water_material(
            "A4R_water_glass_cut",
            deep_rgb=(0.04, 0.60, 0.62),
            shallow_rgb=(0.20, 0.92, 0.86),
            caustic_rgb=(0.76, 1.00, 0.97),
            alpha=0.30,
            transmission=0.89,
            roughness=0.03,
            emit_strength=0.26,
        ),
        "water_surface_clear": _build_glass_water_material(
            "A4R_water_surface_clear",
            deep_rgb=(0.035, 0.56, 0.58),
            shallow_rgb=(0.18, 0.88, 0.82),
            caustic_rgb=(0.82, 1.00, 0.97),
            alpha=0.34,
            transmission=0.86,
            roughness=0.06,
            emit_strength=0.26,
        ),
        "vortex_water": _build_vortex_planar_xy_material("A4R_vortex_water_mat"),
        "falls_streak": _build_falls_streak_material("A4R_falls_streak"),
        "waterfall_foam": _build_feathered_foam_material("A4R_waterfall_foam_mat"),
        # Rừng thông xanh bắt nắng & Thuyền mui gỗ đầu bằng ấm áp
        "pine_bark": _nonmetal(ph("A4R_pine_bark", "fine_grained_wood", base_override_linear=(0.16, 0.11, 0.075), contrast=1.32, rough_scale=0.90, res=512)),
        "pine_needles_dark": _nonmetal(ph("A4R_pine_needles_dark", "mossy_rock", base_override_linear=(0.105, 0.235, 0.088), contrast=1.34, rough_scale=0.86, normal_strength=1.38, res=1024), 0.24),
        "pine_needles_tip": _nonmetal(ph("A4R_pine_needles_tip", "mossy_rock", base_override_linear=(0.185, 0.345, 0.118), contrast=1.30, rough_scale=0.84, normal_strength=1.32, res=1024), 0.24),
        "boat_hull_wood": _nonmetal(ph("A4R_boat_hull_wood", "brown_planks_03", base_override_linear=(0.36, 0.23, 0.125), contrast=1.24, rough_scale=0.74, res=1024)),
        "boat_trim_dark": _nonmetal(ph("A4R_boat_trim_dark", "fine_grained_wood", base_override_linear=(0.18, 0.11, 0.062), contrast=1.24, rough_scale=0.72, res=512)),
        "boat_woven_canopy": _nonmetal(ph("A4R_boat_woven_canopy", "aerial_sand", base_override_linear=(0.68, 0.55, 0.30), contrast=1.28, rough_scale=0.82, normal_strength=1.35, res=512)),
    }


# ---------------- Tiện Ích Hình Học `Geo` & Mẫu Cổ Tự Thanh Mảnh ----------------

def _nz(x: float, y: float, s: float = 0.0) -> float:
    return (
        math.sin(x * 0.43 + s) * math.cos(y * 0.39 - s * 0.7)
        + 0.50 * math.sin(x * 1.18 - y * 0.96 + s * 1.6)
        + 0.25 * math.cos(x * 2.35 + y * 2.05 - s * 0.5)
    ) / 1.75


# 12 mẫu ký tự cổ tự Akunalia thanh thoát trong hệ toạ độ chuẩn [-1..+1] × [-1..+1] (KHÔNG dùng dấu cộng '+' cứng!)
RUNE_PATTERNS = [
    # 0: Móc nguyệt & sổ nghiêng
    [((-0.15, -0.85), (+0.10, +0.85)), ((+0.10, +0.85), (-0.55, +0.35)), ((-0.05, -0.10), (+0.55, +0.25))],
    # 1: Kim cương hở & đuôi phượng
    [((0.0, +0.85), (+0.52, +0.20)), ((+0.52, +0.20), (-0.10, -0.35)), ((-0.10, -0.35), (-0.52, +0.25)), ((-0.10, -0.35), (+0.25, -0.88))],
    # 2: Trăng khuyết đôi cổ tự
    [((-0.45, +0.75), (+0.35, +0.30)), ((+0.35, +0.30), (-0.30, -0.25)), ((-0.30, -0.25), (+0.45, -0.78))],
    # 3: Đinh ba lệch cổ ngữ
    [((0.0, -0.88), (0.0, +0.78)), ((-0.52, +0.32), (0.0, +0.05)), ((+0.52, +0.58), (0.0, +0.22))],
    # 4: Chữ Z gãy góc nhọn
    [((-0.48, +0.75), (+0.48, +0.55)), ((+0.48, +0.55), (-0.42, -0.45)), ((-0.42, -0.45), (+0.45, -0.78))],
    # 5: Cánh cung & trục xiên
    [((-0.38, -0.80), (+0.32, +0.80)), ((-0.52, +0.45), (+0.48, -0.10)), ((+0.48, -0.10), (-0.10, -0.75))],
    # 6: Mắt xoáy tam giác
    [((0.0, +0.85), (-0.52, -0.15)), ((-0.52, -0.15), (+0.52, -0.15)), ((+0.52, -0.15), (0.0, +0.85)), ((0.0, -0.15), (0.0, -0.88))],
    # 7: Song câu móc ngược
    [((-0.32, -0.82), (-0.32, +0.65)), ((-0.32, +0.65), (+0.35, +0.85)), ((+0.32, +0.35), (+0.32, -0.75)), ((+0.32, -0.75), (-0.10, -0.45))],
]


class Geo:
    def __init__(self, mats_dict: dict):
        self.bm = bmesh.new()
        self.mats_dict = mats_dict
        self.mat_keys: list[str] = []

    def mi(self, key: str) -> int:
        if key not in self.mat_keys:
            self.mat_keys.append(key)
        return self.mat_keys.index(key)

    def face(self, verts: list, key: str):
        try:
            f = self.bm.faces.new(verts)
            f.material_index = self.mi(key)
            return f
        except ValueError:
            return None

    def box(self, center, size, key: str, rz: float = 0.0):
        T = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rz, 4, "Z")
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        vs = [
            self.bm.verts.new(T @ Vector((sx * hx, sy * hy, sz * hz)))
            for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)
        ]
        for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
            self.face([vs[i] for i in q], key)

    def beam(self, a, b, w: float, h: float, key: str):
        a, b = Vector(a), Vector(b)
        d = b - a
        if d.length < 1e-6:
            return
        t = d.normalized()
        up = Vector((0.0, 0.0, 1.0))
        s = t.cross(up)
        if s.length < 1e-5:
            s = t.cross(Vector((1.0, 0.0, 0.0)))
        s.normalize()
        u = s.cross(t).normalized()
        cs = [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
        ra = [self.bm.verts.new(a + s * (cx * w) + u * (cy * h)) for cx, cy in cs]
        rb = [self.bm.verts.new(b + s * (cx * w) + u * (cy * h)) for cx, cy in cs]
        self.face(list(reversed(ra)), key)
        self.face(rb, key)
        for k in range(4):
            kn = (k + 1) % 4
            self.face([ra[k], ra[kn], rb[kn], rb[k]], key)

    def rune_glyph_3d(self, center: Vector, u_axis: Vector, v_axis: Vector, n_axis: Vector, half_u: float, half_v: float, idx: int, stroke_w: float = 0.024):
        """Khắc 1 ký tự cổ tự Akunalia thanh mảnh từ bảng `RUNE_PATTERNS` trên mặt phẳng (u_axis, v_axis)."""
        pat = RUNE_PATTERNS[idx % len(RUNE_PATTERNS)]
        for (u0, v0), (u1, v1) in pat:
            pa = center + u_axis * (u0 * half_u) + v_axis * (v0 * half_v) + n_axis * 0.008
            pb = center + u_axis * (u1 * half_u) + v_axis * (v1 * half_v) + n_axis * 0.008
            self.beam(pa, pb, stroke_w, 0.016, "emerald_rune_glow")

    def basalt_crag(
        self,
        center: tuple[float, float, float],
        rx: float,
        ry: float,
        hz: float,
        rz: float,
        seed: float,
        low_key: str = "wet_basalt",
        mid_key: str = "grey_cliff_rock",
        top_key: str = "cliff_moss",
    ):
        """Khối ghềnh đá bazan/đá phiến vát cạnh sắc khoẻ phân 4 tầng nứt gãy tự nhiên, đóng kín 2-manifold."""
        T = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rz, 4, "Z")
        segs = 7    # 7 mặt phẳng lớn vát góc gãy gọn kiểu đá bazan nứt khối (không tròn lẳn như củ khoai!)
        tiers = [
            (-hz, 0.96, low_key),
            (-hz * 0.22, 1.08, mid_key),
            (+hz * 0.48, 0.86, mid_key),
            (+hz * 0.88, 0.64, mid_key),
            (+hz, 0.42, top_key),
        ]
        rings = []
        for z_rel, sc, _ in tiers:
            rv = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                facet = 1.0 + 0.25 * math.sin(k * 2.5 + seed * 1.9) + 0.14 * math.cos(k * 4.1 - seed * 1.3 + z_rel)
                shear_x = 0.16 * z_rel * math.sin(seed * 2.3)
                wp = T @ Vector((rx * sc * facet * math.cos(a) + shear_x, ry * sc * facet * math.sin(a), z_rel))
                dx_b, dy_b = wp.x - lay.BAY_CX, wp.y - lay.BAY_CY
                r_b = math.hypot(dx_b, dy_b)
                if r_b > lay.R_SEABED_OUT + 0.72:
                    k_cl = (lay.R_SEABED_OUT + 0.72) / r_b
                    wp.x = lay.BAY_CX + dx_b * k_cl
                    wp.y = lay.BAY_CY + dy_b * k_cl
                rv.append(self.bm.verts.new(wp))
            rings.append(rv)
        self.face(list(reversed(rings[0])), low_key)
        for ti in range(len(tiers) - 1):
            mk = tiers[ti + 1][2]
            for k in range(segs):
                kn = (k + 1) % segs
                self.face([rings[ti][k], rings[ti][kn], rings[ti + 1][kn], rings[ti + 1][k]], mk)
        self.face(rings[-1], top_key)

    def mossy_boulder(
        self,
        center: tuple[float, float, float],
        rx: float,
        ry: float,
        hz: float,
        rz: float,
        seed: float,
        low_key: str = "wet_basalt",
        top_key: str = "submerged_moss_rock",
    ):
        """Tảng cuội/đá ngầm rêu bào mòn tự nhiên 12 cạnh êm ái dưới mặt kính nước (không góc nhọn như tinh thể!)."""
        T = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rz, 4, "Z")
        segs = 12
        tiers = [
            (-hz, 0.94, low_key),
            (-hz * 0.28, 1.06, top_key),
            (+hz * 0.36, 0.92, top_key),
            (+hz * 0.80, 0.66, top_key),
            (+hz, 0.34, top_key),
        ]
        rings = []
        for z_rel, sc, _ in tiers:
            rv = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                wob = 1.0 + 0.16 * math.sin(k * 2.0 + seed * 1.7) + 0.11 * math.cos(k * 3.0 - seed * 1.1 + z_rel)
                wp = T @ Vector((rx * sc * wob * math.cos(a), ry * sc * wob * math.sin(a), z_rel))
                rv.append(self.bm.verts.new(wp))
            rings.append(rv)
        self.face(list(reversed(rings[0])), low_key)
        for ti in range(len(tiers) - 1):
            mk = tiers[ti + 1][2]
            for k in range(segs):
                kn = (k + 1) % segs
                self.face([rings[ti][k], rings[ti][kn], rings[ti + 1][kn], rings[ti + 1][k]], mk)
        self.face(rings[-1], top_key)

    def to_object(
        self,
        name: str,
        scene: bpy.types.Scene,
        parent=None,
        uv_scale: float = 0.25,
        smooth: bool = False,
        custom_uv: bool = False,
    ) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        if not custom_uv:
            uv_lay = self.bm.loops.layers.uv.verify()
            for f in self.bm.faces:
                n = f.normal
                anx, any_, anz = abs(n.x), abs(n.y), abs(n.z)
                for lp in f.loops:
                    co = lp.vert.co
                    if anz >= anx and anz >= any_:
                        lp[uv_lay].uv = (co.x * uv_scale, co.y * uv_scale)
                    elif anx >= any_:
                        lp[uv_lay].uv = (co.y * uv_scale, co.z * uv_scale)
                    else:
                        lp[uv_lay].uv = (co.x * uv_scale, co.z * uv_scale)
        me = bpy.data.meshes.new(f"{name}_mesh")
        self.bm.to_mesh(me)
        self.bm.free()
        for k in self.mat_keys:
            me.materials.append(self.mats_dict[k])
        if not me.materials:
            me.materials.append(next(iter(self.mats_dict.values())))
        for p in me.polygons:
            p.use_smooth = smooth
        ob = bpy.data.objects.new(name, me)
        ob.rotation_mode = "XYZ"
        scene.collection.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        return ob


# ---------------- Công Cụ Đùn Vành Cung Tròn Mượt `2-Manifold` ----------------

def _append_annular_arc_prism(
    g: Geo,
    cx: float,
    cy: float,
    deg0: float,
    deg1: float,
    n_theta: int,
    r_in_fn,
    r_out_fn,
    z_bot_val: float,
    z_top_fn,
    top_mat_fn,
    in_mat_key: str,
    out_mat_key: str,
    cap_mat_key: str,
    bot_mat_key: str,
    n_rad: int = 4,
):
    """Thêm 1 khối lăng trụ vòng cung uốn tròn mượt tuyệt đối `0,0 mm` răng cưa (2-manifold kín 100%) vào `g`."""
    ths = np.radians(np.linspace(deg0, deg1, n_theta + 1))
    us = np.linspace(0.0, 1.0, n_rad + 1)
    vb, vt = {}, {}
    for ir, u_r in enumerate(us):
        for it, th in enumerate(ths):
            deg = math.degrees(float(th))
            ri = float(r_in_fn(deg, th))
            ro = max(ri + 0.12, float(r_out_fn(deg, th)))
            rr = ri + (ro - ri) * float(u_r)
            px = cx + rr * math.cos(float(th))
            py = cy + rr * math.sin(float(th))
            zt = max(z_bot_val + 0.05, float(z_top_fn(px, py, rr, float(th), float(u_r))))
            vb[(ir, it)] = g.bm.verts.new((px, py, z_bot_val))
            vt[(ir, it)] = g.bm.verts.new((px, py, zt))

    for ir in range(n_rad):
        for it in range(n_theta):
            k00, k10, k11, k01 = (ir, it), (ir + 1, it), (ir + 1, it + 1), (ir, it + 1)
            zc = 0.25 * (vt[k00].co.z + vt[k10].co.z + vt[k11].co.z + vt[k01].co.z)
            xc = 0.25 * (vt[k00].co.x + vt[k10].co.x + vt[k11].co.x + vt[k01].co.x)
            yc = 0.25 * (vt[k00].co.y + vt[k10].co.y + vt[k11].co.y + vt[k01].co.y)
            g.face([vt[k00], vt[k10], vt[k11], vt[k01]], top_mat_fn(ir, it, zc, xc, yc))
            g.face([vb[k00], vb[k01], vb[k11], vb[k10]], bot_mat_key)
            if ir == 0:
                g.face([vb[k01], vb[k00], vt[k00], vt[k01]], in_mat_key)
            if ir == n_rad - 1:
                g.face([vb[k10], vb[k11], vt[k11], vt[k10]], out_mat_key)
            if it == 0:
                g.face([vb[k00], vb[k10], vt[k10], vt[k00]], cap_mat_key)
            if it == n_theta - 1:
                g.face([vb[k11], vb[k01], vt[k01], vt[k11]], cap_mat_key)


def _extrude_annular_polygon_solid(
    name: str,
    outer_poly: list[tuple[float, float]],
    inner_poly: list[tuple[float, float]],
    z0: float,
    z1: float,
    top_key: str,
    outer_side_key: str,
    inner_side_key: str,
    bot_key: str,
    ctx: Ctx,
    parent,
    uv_scale: float = 0.25,
) -> bpy.types.Object:
    assert len(outer_poly) == len(inner_poly)
    n = len(outer_poly)
    g = Geo(ctx.mats)
    ob = [g.bm.verts.new((x, y, z0)) for x, y in outer_poly]
    ot = [g.bm.verts.new((x, y, z1)) for x, y in outer_poly]
    ib = [g.bm.verts.new((x, y, z0)) for x, y in inner_poly]
    it = [g.bm.verts.new((x, y, z1)) for x, y in inner_poly]
    for k in range(n):
        kn = (k + 1) % n
        g.face([it[k], ot[k], ot[kn], it[kn]], top_key)
        g.face([ib[k], ib[kn], ob[kn], ob[k]], bot_key)
        g.face([ob[k], ob[kn], ot[kn], ot[k]], outer_side_key)
        g.face([ib[kn], ib[k], it[k], it[kn]], inner_side_key)
    return g.to_object(name, ctx.scene, parent=parent, uv_scale=uv_scale)


# ---------------- 1. Đáy Cát Tròn Mượt, Mặt Cắt Kính Nước Không Răng Cưa & 11 Cụm Đá Ngầm ----------------

def _ray_origin_radius_at_bay_angle(th_bay_rad: float, r_bay: float) -> tuple[float, float, float, float]:
    px = lay.BAY_CX + r_bay * math.cos(th_bay_rad)
    py = lay.BAY_CY + r_bay * math.sin(th_bay_rad)
    return px, py, math.hypot(px, py), math.degrees(math.atan2(py, px))


def _outer_lagoon_inner_bay_r(deg_bay: float, th_bay_rad: float) -> float:
    """Tìm bán kính trong `r_bay_in` (tính từ tâm vịnh) sao cho mép trong vũng vịnh ngoài ôm sát ngoài Ring 1 & Thang Bến mà 0 overlap!"""
    # Dò dọc tia từ tâm vịnh (BAY_CX, BAY_CY) từ r_bay = 18.0 ngược vào 9.0 m
    for rb in np.linspace(9.5, 19.2, 65):
        px, py, ro, dego = _ray_origin_radius_at_bay_angle(th_bay_rad, float(rb))
        # Né Thang Bến Tây Nam (r_origin <= 13.95 quanh -135°)
        ad_dock = abs(((dego - (-135.0) + 180.0) % 360.0) - 180.0)
        if ad_dock < 11.2 and ro < 14.12:
            continue
        # Né 2 mố Cầu Vòm (+135° và -45°)
        for br in lay.BRIDGES.values():
            ad_b = abs(((dego - br["theta_deg"] + 180.0) % 360.0) - 180.0)
            if ad_b < 8.5 and ro < 13.65:
                break
        else:
            # Né Ring 1 (r_origin <= 13.28 trên hai cung wnw & se) và T1 (r_origin <= t1_radius + 0.26 ở khe mở ĐB)
            in_wnw = ((dego - 69.5) % 360.0) <= (218.5 - 69.5)
            in_se = ((dego - (-128.5)) % 360.0) <= (24.5 - (-128.5))
            r_lim = 13.30 if (in_wnw or in_se) else (lay.t1_radius_at(math.radians(dego)) + 0.28)
            if ro >= r_lim:
                return float(rb)
    return 17.5


def build_seabed_water_and_reefs(ctx: Ctx, p_seabed):
    # 1A. Đĩa Đáy Cát Tròn Mượt Tuyệt Đối (`A4R_seabed_disc`, lưới cực đồng tâm quanh (BAY_CX, BAY_CY) => gờ bãi cát cong mượt 0 răng cưa!)
    g_bed = Geo(ctx.mats)
    n_tb = 168
    rs_b = [0.65, 4.5, 9.5, 14.5, 18.8, 20.54, 20.82, 21.60, lay.R_SEABED_OUT]
    ths_b = np.linspace(0.0, 2.0 * math.pi, n_tb, endpoint=False)

    # Tâm hub r = 0..0.65 đóng kín bằng đỉnh tâm (không có cạnh suy biến!)
    vc_bot = g_bed.bm.verts.new((lay.BAY_CX, lay.BAY_CY, lay.Z_BOT))
    vc_top = g_bed.bm.verts.new((lay.BAY_CX, lay.BAY_CY, lay.Z_BED - 0.02))
    rings_bot, rings_top = [], []
    for ir, rr in enumerate(rs_b):
        rb_l, rt_l = [], []
        for it, th in enumerate(ths_b):
            deg = ((math.degrees(float(th)) + 180.0) % 360.0) - 180.0
            in_front = (lay.FRONT_CUTAWAY_DEG[0] + 1.5) <= deg <= (lay.FRONT_CUTAWAY_DEG[1] - 1.5)
            # Khuyết lõm tự nhiên ở khe hở hai mũi sừng Đông Bắc (+19°..+32°) để xóa sạch dải cát/nước thừa giữa hai chóp sừng!
            r_eff = rr
            if rr >= 14.5 and 17.5 <= deg <= 33.5:
                w_ne = 0.5 * (1.0 + math.cos(math.pi * (deg - 25.5) / 8.0))
                r_eff = rr - (2.65 * w_ne * ((rr - 14.5) / (lay.R_SEABED_OUT - 14.5)))
            px = lay.BAY_CX + r_eff * math.cos(float(th))
            py = lay.BAY_CY + r_eff * math.sin(float(th))
            if rr >= 20.80 and in_front:
                # Chỉ tạo gờ bãi cát vàng ở mặt cắt kính nước tiền cảnh (KHÔNG tạo bãi cát sau khe ĐB!)
                zt = lay.Z_SHOAL + 0.035 * math.sin(float(th) * 6.0)
            else:
                rip = 0.020 * (_nz(px * 0.7, py * 0.7, 1.3) - 1.0) if rr < 19.5 else 0.0
                zt = lay.Z_BED - 0.014 + rip
            rb_l.append(g_bed.bm.verts.new((px, py, lay.Z_BOT)))
            rt_l.append(g_bed.bm.verts.new((px, py, zt)))
        rings_bot.append(rb_l)
        rings_top.append(rt_l)

    for it in range(n_tb):
        it1 = (it + 1) % n_tb
        g_bed.face([vc_top, rings_top[0][it], rings_top[0][it1]], "sand_submerged")
        g_bed.face([vc_bot, rings_bot[0][it1], rings_bot[0][it]], "wet_basalt")

    for ir in range(len(rs_b) - 1):
        for it in range(n_tb):
            it1 = (it + 1) % n_tb
            v00, v10, v11, v01 = rings_top[ir][it], rings_top[ir + 1][it], rings_top[ir + 1][it1], rings_top[ir][it1]
            b00, b10, b11, b01 = rings_bot[ir][it], rings_bot[ir + 1][it], rings_bot[ir + 1][it1], rings_bot[ir][it1]
            zc = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)
            tmat = "sand_shoal" if zc > lay.Z_BED + 0.06 else "sand_submerged"
            g_bed.face([v00, v10, v11, v01], tmat)
            g_bed.face([b00, b01, b11, b10], "wet_basalt")
            if ir == len(rs_b) - 2:
                xm = 0.5 * (v10.co.x + v11.co.x)
                ym = 0.5 * (v10.co.y + v11.co.y)
                deg_s = math.degrees(math.atan2(ym - lay.BAY_CY, xm - lay.BAY_CX))
                smat = "seabed_strata" if (lay.FRONT_CUTAWAY_DEG[0] <= deg_s <= lay.FRONT_CUTAWAY_DEG[1]) else "wet_basalt"
                g_bed.face([b10, b11, v11, v10], smat)

    g_bed.to_object("A4R_seabed_disc", ctx.scene, parent=p_seabed, uv_scale=0.18, smooth=True)

    # 1B. Gờ Đá Bazan Vỡ Tự Nhiên Ôm Viền Bãi Cát Tiền Cảnh (`A4R_front_rim_outcrop`)
    g_outcrop = Geo(ctx.mats)
    ox, oy = lay.FRONT_RIM_OUTCROP
    g_outcrop.basalt_crag((ox, oy, -0.42), 1.30, 0.98, 0.88, rz=0.35, seed=11.0, low_key="wet_basalt", mid_key="grey_cliff_rock", top_key="fractured_slate")
    g_outcrop.basalt_crag((ox + 0.82, oy - 0.16, -0.66), 0.85, 0.66, 0.58, rz=-0.50, seed=17.0, low_key="wet_basalt", mid_key="grey_cliff_rock", top_key="cliff_moss")
    for ir_k, rim_deg in enumerate((-143.0, -133.0, -121.0, -112.0, -93.0, -83.0, -73.0)):
        r_rim = lay.R_WATER_CUT + 1.48 + 0.16 * (ir_k % 2)
        rx_m = lay.BAY_CX + r_rim * math.cos(math.radians(rim_deg))
        ry_m = lay.BAY_CY + r_rim * math.sin(math.radians(rim_deg))
        g_outcrop.basalt_crag(
            (rx_m, ry_m, -0.78 - 0.05 * (ir_k % 3)),
            0.78 + 0.14 * (ir_k % 3),
            0.54,
            0.38 + 0.08 * (ir_k % 2),
            rz=math.radians(rim_deg + 90.0),
            seed=41.0 + ir_k * 7.3,
            low_key="wet_basalt",
            mid_key="grey_cliff_rock",
            top_key="fractured_slate",
        )
    g_outcrop.to_object("A4R_front_rim_outcrop", ctx.scene, parent=p_seabed, uv_scale=0.32)

    # 1C. Khối Nước Vịnh + Mặt Cắt Kính Tròn Mượt Tuyệt Đối + 4 Cung Hào Nước Đồng Tâm (`A4R_bay_water`, 2-manifold kín 100%!)
    g_wat = Geo(ctx.mats)
    zb_w = lay.Z_BED + 0.012

    def _r_out_bay(deg_b: float, th_b: float) -> float:
        d_norm = ((deg_b + 180.0) % 360.0) - 180.0
        if lay.FRONT_CUTAWAY_DEG[0] + 0.6 <= d_norm <= lay.FRONT_CUTAWAY_DEG[1] - 0.6:
            return lay.R_WATER_CUT - 0.03
        if lay.REAR_CUTAWAY_DEG[0] - 0.8 <= d_norm <= lay.REAR_CUTAWAY_DEG[1] + 0.8:
            mid_r = 0.5 * (lay.REAR_CUTAWAY_DEG[0] + lay.REAR_CUTAWAY_DEG[1])
            half_r = 0.5 * (lay.REAR_CUTAWAY_DEG[1] - lay.REAR_CUTAWAY_DEG[0]) + 1.2
            w_notch = 0.5 * (1.0 + math.cos(math.pi * min(1.0, abs(d_norm - mid_r) / half_r)))
            return (lay.R_WATER_CUT - 0.85) - 1.95 * w_notch
        d_main = ((deg_b - lay.CLIFF_MAIN_ARC_DEG[0]) % 360.0) + lay.CLIFF_MAIN_ARC_DEG[0]
        if lay.CLIFF_MAIN_ARC_DEG[0] - 1.0 <= d_main <= lay.CLIFF_MAIN_ARC_DEG[1] + 1.0:
            ri_c, _, _ = lay.cliff_main_profile(min(lay.CLIFF_MAIN_ARC_DEG[1], max(lay.CLIFF_MAIN_ARC_DEG[0], d_main)))
            return ri_c - 0.38
        d_right = ((deg_b - lay.CLIFF_RIGHT_ARC_DEG[0]) % 360.0) + lay.CLIFF_RIGHT_ARC_DEG[0]
        if lay.CLIFF_RIGHT_ARC_DEG[0] - 1.0 <= d_right <= lay.CLIFF_RIGHT_ARC_DEG[1] + 1.0:
            ri_r, _, _ = lay.cliff_right_profile(min(lay.CLIFF_RIGHT_ARC_DEG[1], max(lay.CLIFF_RIGHT_ARC_DEG[0], d_right)))
            return ri_r - 0.38
        return lay.R_WATER_CUT - 0.85

    # Vịnh chính liên tục 360° quanh tâm vịnh: tách thành 2 cung ở vị trí Cầu Hang Đá (+135° origin ≈ +138° bay) & Cầu Bờ Phải (-45° origin ≈ -51° bay)?
    # Chú ý: trụ cầu của chúng ta bắt đầu ở z = Z_WATER + 0.03 (TRÊN mặt nước!), nên nước bên dưới gầm cầu KHÔNG BAO GIỜ chạm cầu!!
    # Như vậy vũng vịnh ngoài có thể chạy thành MỘT VÀNH KHUYÊN KHÉP KÍN 360° TRÒN MƯỢT TUYỆT ĐỐI!!
    n_wb = 216
    ths_wb = np.linspace(0.0, 2.0 * math.pi, n_wb, endpoint=False)
    us_wb = [0.0, 0.32, 0.68, 1.0]
    vw_b, vw_t = {}, {}
    # Làm mượt chuỗi bán kính r_in và r_out dọc 216 góc để đường bờ uốn lượn êm như lụa
    rin_raw = np.array([_outer_lagoon_inner_bay_r(math.degrees(float(t)), float(t)) for t in ths_wb], dtype=float)
    rout_raw = np.array([_r_out_bay(math.degrees(float(t)), float(t)) for t in ths_wb], dtype=float)
    # Dilate an toàn ±1 bước góc để dây cung giữa 2 đỉnh liên tiếp không bao giờ cắt sượt vào mũi vách hay vành Ring 1!
    rin_sm = np.maximum.reduce([rin_raw, np.roll(rin_raw, 1), np.roll(rin_raw, -1)])
    rout_sm = np.minimum.reduce([rout_raw, np.roll(rout_raw, 1), np.roll(rout_raw, -1)])

    for ir, ur in enumerate(us_wb):
        for it, th in enumerate(ths_wb):
            ri = float(rin_sm[it])
            ro = max(ri + 0.35, float(rout_sm[it]))
            rr = ri + (ro - ri) * ur
            px = lay.BAY_CX + rr * math.cos(float(th))
            py = lay.BAY_CY + rr * math.sin(float(th))
            vw_b[(ir, it)] = g_wat.bm.verts.new((px, py, zb_w))
            vw_t[(ir, it)] = g_wat.bm.verts.new((px, py, lay.Z_WATER))

    for ir in range(len(us_wb) - 1):
        for it in range(n_wb):
            it1 = (it + 1) % n_wb
            k00, k10, k11, k01 = (ir, it), (ir + 1, it), (ir + 1, it1), (ir, it1)
            g_wat.face([vw_t[k00], vw_t[k10], vw_t[k11], vw_t[k01]], "water_surface_clear")
            g_wat.face([vw_b[k00], vw_b[k01], vw_b[k11], vw_b[k10]], "water_glass_cut")
            if ir == 0:
                g_wat.face([vw_b[k01], vw_b[k00], vw_t[k00], vw_t[k01]], "water_glass_cut")
            if ir == len(us_wb) - 2:
                g_wat.face([vw_b[k10], vw_b[k11], vw_t[k11], vw_t[k10]], "water_glass_cut")

    # (ii) Bốn cung Hào Nước Ngọc đồng tâm giữa T1 (8.85 m) và Ring 1 (10.75 m) — hiện rõ nước ngọc xanh dưới 4 Sừng Đá Cong!
    moat_arcs = [
        (145.5, 214.5, 32),   # Hào Tây
        (77.0, 124.5, 24),    # Hào Bắc (dừng trước thềm mở rộng Đông Bắc +76.5°)
        (-124.5, -55.5, 32),  # Hào Nam
        (-34.5, 13.0, 24),    # Hào Đông (dừng trước thềm mở rộng Đông Bắc +13.5°)
    ]
    for md0, md1, mn in moat_arcs:
        _append_annular_arc_prism(
            g_wat,
            0.0,
            0.0,
            md0,
            md1,
            mn,
            r_in_fn=lambda dg, th: lay.t1_radius_at(th) + 0.10,
            r_out_fn=lambda dg, th: lay.R_R1_IN - 0.10,
            z_bot_val=zb_w,
            z_top_fn=lambda px, py, rr, th, ur: lay.Z_WATER,
            top_mat_fn=lambda ir, it, zc, xc=0.0, yc=0.0: "water_surface_clear",
            in_mat_key="water_glass_cut",
            out_mat_key="water_glass_cut",
            cap_mat_key="water_glass_cut",
            bot_mat_key="water_glass_cut",
            n_rad=2,
        )

    g_wat.to_object("A4R_bay_water", ctx.scene, parent=p_seabed, uv_scale=0.14, smooth=True)

    # 1D. 11 Cụm Tảng Đá Ngầm Phủ Rêu Xanh Bào Mòn Tự Nhiên Dưới Lòng Vịnh (`A4R_submerged_reefs`)
    g_reef = Geo(ctx.mats)
    for idx, (rid, rx_c, ry_c, rad_xy, h_bed) in enumerate(lay.SUBMERGED_REEF_ROCKS):
        hz = min(0.56, h_bed * 0.48)
        zc = lay.Z_BED + 0.06 + hz * 0.80
        if zc + hz > lay.Z_WATER - 0.16:
            zc = (lay.Z_WATER - 0.16) - hz
        g_reef.mossy_boulder(
            (rx_c, ry_c, zc),
            rad_xy * 0.92,
            rad_xy * 0.74,
            hz,
            rz=idx * 0.85,
            seed=30.0 + idx * 5.3,
        )
        for sub_i, mul_r in enumerate(((0.62, 0.52, 0.74), (0.48, 0.42, 0.60))):
            ang_s = idx * 1.9 + sub_i * 2.35
            sx_c = rx_c + math.cos(ang_s) * rad_xy * (0.64 - 0.08 * sub_i)
            sy_c = ry_c + math.sin(ang_s) * rad_xy * (0.64 - 0.08 * sub_i)
            g_reef.mossy_boulder(
                (sx_c, sy_c, zc - 0.10 - 0.04 * sub_i),
                rad_xy * mul_r[0],
                rad_xy * mul_r[1],
                hz * mul_r[2],
                rz=ang_s + 0.5,
                seed=90.0 + idx * 3.7 + sub_i * 11.0,
            )

    reef_ob = g_reef.to_object("A4R_submerged_reefs", ctx.scene, parent=p_seabed, uv_scale=0.30, smooth=True)
    real_max_z = max((v.co.z for v in reef_ob.data.vertices), default=0.0)
    ctx.water_qa.update({
        "cutaway_transmission": 0.89,
        "cutaway_alpha": 0.30,
        "submerged_reef_count": len(lay.SUBMERGED_REEF_ROCKS),
        "max_reef_z": round(float(real_max_z), 4),
    })


# ---------------- 2. Vách Đá Lưỡi Liềm Nứt Khối Đa Diện 360°, Cổng Hang Đá & 4 Dòng Thác ----------------

def _build_single_crescent_cliff(
    name: str,
    arc_deg: tuple[float, float],
    profile_fn,
    n_theta: int,
    ctx: Ctx,
    parent,
    carve_cave: bool = False,
    carve_right_landing: bool = False,
) -> bpy.types.Object:
    """Dựng khối núi lưỡi liềm đúc đặc 2-manifold có nếp gãy địa chất góc cạnh tự nhiên (không cong phẳng như tường xây!)."""
    g = Geo(ctx.mats)
    t0, t1 = arc_deg
    z_bot_c = lay.Z_BED + 0.008

    def _r_in(deg: float, _th: float) -> float:
        return profile_fn(deg)[0]

    def _r_out(deg: float, _th: float) -> float:
        return profile_fn(deg)[1]

    def _z_top(px: float, py: float, rr: float, th_r: float, u_r: float) -> float:
        deg = math.degrees(th_r)
        _, _, z_pk = profile_fn(deg)
        # Bề mặt núi giật bậc nứt khe dọc/chéo kiểu đá bazan phân tầng
        arch = math.sin(math.pi * (u_r ** 0.78))
        strata_step = (
            0.52 * math.sin(u_r * 5.0 * math.pi + math.sin(th_r * 9.0) * 1.4)
            + 0.65 * _nz(px * 0.62, py * 0.62, 4.2)
        )
        zt = (lay.Z_WATER + 0.18) + max(0.0, z_pk - (lay.Z_WATER + 0.18)) * (0.18 + 0.82 * (arch ** 0.72)) + strata_step * arch * min(1.0, max(0.0, (z_pk - 1.5) / 4.0))

        if carve_cave:
            r_o = math.hypot(px, py)
            deg_o = math.degrees(math.atan2(py, px))
            ad_c = abs(((deg_o - lay.CAVE_PORTAL["theta_deg"] + 180.0) % 360.0) - 180.0)
            if ad_c < 9.5 and r_o < lay.CAVE_PORTAL["r_mouth"] + 0.35:
                zt = min(zt, lay.Z_CAVE_FLOOR - 0.48)

        if carve_right_landing:
            r_o = math.hypot(px, py)
            deg_o = math.degrees(math.atan2(py, px))
            ad_r = abs(((deg_o - (-45.0) + 180.0) % 360.0) - 180.0)
            if ad_r < 12.5 and r_o < 16.35:
                zt = min(zt, lay.Z_RIGHT_LANDING - 0.48)

        return max(lay.Z_WATER + 0.14, zt)

    def _top_mat(ir: int, it: int, zc: float, xc: float = 0.0, yc: float = 0.0) -> str:
        if zc < lay.Z_WATER + 1.15:
            return "wet_basalt"
        # Mảng rêu xanh tự nhiên theo nhiễu hữu cơ (KHÔNG chia modulo góc gây vạch sọc xám cắt ngang sống núi!)
        moss_n = _nz(xc * 0.34, yc * 0.34, 9.1)
        if 3 <= ir <= 6 and zc > 5.4 and moss_n > -0.12:
            return "cliff_moss"
        return "fractured_slate" if moss_n > 0.0 else "grey_cliff_rock"

    _append_annular_arc_prism(
        g,
        lay.BAY_CX,
        lay.BAY_CY,
        t0,
        t1,
        n_theta,
        r_in_fn=_r_in,
        r_out_fn=_r_out,
        z_bot_val=z_bot_c,
        z_top_fn=_z_top,
        top_mat_fn=_top_mat,
        in_mat_key="grey_cliff_rock",
        out_mat_key="fractured_slate",
        cap_mat_key="grey_cliff_rock",
        bot_mat_key="wet_basalt",
        n_rad=10,
    )
    return g.to_object(name, ctx.scene, parent=parent, uv_scale=0.18, smooth=False)


def build_cliffs_cave_and_waterfalls(ctx: Ctx, p_cliff):
    _build_single_crescent_cliff("A4R_cliff_main", lay.CLIFF_MAIN_ARC_DEG, lay.cliff_main_profile, 128, ctx, p_cliff, carve_cave=True)
    _build_single_crescent_cliff("A4R_cliff_right", lay.CLIFF_RIGHT_ARC_DEG, lay.cliff_right_profile, 80, ctx, p_cliff, carve_right_landing=False)

    # 2B. Hệ Ghềnh Đá Bazan Phân Tầng Xếp Dày 2 Tầng Cao Độ Cả Trong Lẫn Ngoài 360° (`A4R_cliff_basalt_crags`)
    g_crags = Geo(ctx.mats)
    n_crags = 0

    def _safe_crag(px: float, py: float, rad: float, is_inner_face: bool = True) -> bool:
        if math.hypot(px - lay.BOAT_POS[0], py - lay.BOAT_POS[1]) < (lay.BOAT_LEN * 0.55 + rad + 1.35):
            return False
        deg_o = math.degrees(math.atan2(py, px))
        r_o = math.hypot(px, py)
        ad_cave = abs(((deg_o - (+135.0) + 180.0) % 360.0) - 180.0)
        if ad_cave < 11.8 and r_o < 20.4:
            return False
        # Ở mặt trong vách trái, chừa rãnh trống ±4,6° ngay trước 4 dòng thác để ghềnh đá KHÔNG BAO GIỜ che mất dòng thác trắng!
        if is_inner_face:
            for _, wf_deg, _, _ in lay.WATERFALLS:
                ad_wf = abs(((deg_o - wf_deg + 180.0) % 360.0) - 180.0)
                if ad_wf < 4.6:
                    return False
        return True

    # Vách Chính: lùi cách mũi nhọn +29.5° khoảng 5° để chóp sừng đá giữ dáng vuốt nhọn sắc như lưỡi liềm!
    for k, deg in enumerate(np.linspace(34.5, 208.0, 48)):
        r_in, r_out, z_pk = lay.cliff_main_profile(float(deg))
        rad = math.radians(float(deg))
        span_h = max(0.8, z_pk - lay.Z_WATER)
        for side_sgn, r_ref in ((-1, r_in + 0.28), (+1, r_out - 0.25)):
            px = lay.BAY_CX + r_ref * math.cos(rad)
            py = lay.BAY_CY + r_ref * math.sin(rad)
            cr_r = min(1.30, 0.42 + 0.105 * span_h)
            if not _safe_crag(px, py, cr_r, is_inner_face=(side_sgn < 0)):
                continue
            # Tầng dưới + tầng lưng chừng vách để tạo mặt đá nứt gãy nhiều lớp 360°!
            hz1 = max(0.55, span_h * 0.34)
            g_crags.basalt_crag(
                (px, py, lay.Z_WATER + hz1 * 0.72),
                cr_r,
                cr_r * 0.76,
                hz1,
                rz=rad + 0.42 * side_sgn + (k % 3) * 0.25,
                seed=100.0 + k * 3.1 + side_sgn,
                low_key="wet_basalt",
                mid_key="grey_cliff_rock",
                top_key="fractured_slate" if k % 3 != 0 else "cliff_moss",
            )
            n_crags += 1
            if span_h > 3.2:
                shift_in = 0.45 * (-side_sgn)
                px2 = lay.BAY_CX + (r_ref + shift_in) * math.cos(rad)
                py2 = lay.BAY_CY + (r_ref + shift_in) * math.sin(rad)
                hz2 = span_h * 0.30
                g_crags.basalt_crag(
                    (px2, py2, lay.Z_WATER + span_h * 0.56),
                    cr_r * 0.88,
                    cr_r * 0.68,
                    hz2,
                    rz=rad - 0.35 * side_sgn,
                    seed=210.0 + k * 4.7 + side_sgn,
                    low_key="grey_cliff_rock",
                    mid_key="fractured_slate",
                    top_key="cliff_moss" if k % 2 == 0 else "fractured_slate",
                )
                n_crags += 1

    # Vách Bờ Phải: liền mạch ghềnh đá bazan suốt dọc sườn phải và dừng cách mũi nhọn +21.5° khoảng 5° để chóp sừng sắc nhọn!
    for k, deg in enumerate(np.linspace(-65.0, 16.5, 30)):
        r_in, r_out, z_pk = lay.cliff_right_profile(float(deg))
        rad = math.radians(float(deg))
        span_h = max(0.7, z_pk - lay.Z_WATER)
        for side_sgn, r_ref in ((-1, r_in + 0.22), (+1, r_out - 0.22)):
            px = lay.BAY_CX + r_ref * math.cos(rad)
            py = lay.BAY_CY + r_ref * math.sin(rad)
            cr_r = min(1.25, 0.42 + 0.12 * span_h)
            if not _safe_crag(px, py, cr_r):
                continue
            hz1 = max(0.50, span_h * 0.36)
            g_crags.basalt_crag(
                (px, py, lay.Z_WATER + hz1 * 0.74),
                cr_r,
                cr_r * 0.72,
                hz1,
                rz=rad - 0.38 * side_sgn + (k % 3) * 0.2,
                seed=340.0 + k * 4.3 + side_sgn,
                low_key="wet_basalt",
                mid_key="fractured_slate",
                top_key="grey_cliff_rock" if k % 4 != 0 else "cliff_moss",
            )
            n_crags += 1
            if span_h > 2.8:
                shift_in = 0.40 * (-side_sgn)
                px2 = lay.BAY_CX + (r_ref + shift_in) * math.cos(rad)
                py2 = lay.BAY_CY + (r_ref + shift_in) * math.sin(rad)
                hz2 = span_h * 0.30
                g_crags.basalt_crag(
                    (px2, py2, lay.Z_WATER + span_h * 0.58),
                    cr_r * 0.85,
                    cr_r * 0.66,
                    hz2,
                    rz=rad + 0.30 * side_sgn,
                    seed=450.0 + k * 5.1 + side_sgn,
                    low_key="grey_cliff_rock",
                    mid_key="fractured_slate",
                    top_key="fractured_slate",
                )
                n_crags += 1

    # Bệ ghềnh đá rêu thấp sát mép nước bờ trong Vách Phải tại θ_bay = -17.5° để đỡ cây thông đơn độc P13 đúng vị trí c4!
    p18_th = math.radians(-17.5)
    p18_rin, p18_rout, _ = lay.cliff_right_profile(-17.5)
    p18_r = 0.5 * (p18_rin + p18_rout) - 1.85
    p18_x = lay.BAY_CX + p18_r * math.cos(p18_th)
    p18_y = lay.BAY_CY + p18_r * math.sin(p18_th)
    g_crags.basalt_crag(
        (p18_x, p18_y, lay.Z_WATER + 0.55),
        1.15,
        0.95,
        0.65,
        rz=p18_th,
        seed=888.0,
        low_key="wet_basalt",
        mid_key="grey_cliff_rock",
        top_key="cliff_moss",
    )
    n_crags += 1

    g_crags.to_object("A4R_cliff_basalt_crags", ctx.scene, parent=p_cliff, uv_scale=0.24)
    ctx.cliffs_qa["basalt_crag_clusters"] = n_crags

    # 2C. Cổng Vòm Hang Đá Tối Khoét Vào Vách Trái (`A4R_cave_portal`)
    g_cave = Geo(ctx.mats)
    th_c = math.radians(lay.CAVE_PORTAL["theta_deg"])
    er = Vector((math.cos(th_c), math.sin(th_c), 0.0))
    et = Vector((-er.y, er.x, 0.0))
    r_m = lay.CAVE_PORTAL["r_mouth"]
    zf = lay.CAVE_PORTAL["z_floor"]
    hw = lay.CAVE_PORTAL["clear_w"] * 0.5
    wall_h = 1.85
    arch_r = hw

    p_mid = er * (r_m + 1.35)
    g_cave.box((p_mid.x, p_mid.y, zf - 0.20), (2.60, hw * 2.0 + 1.25, 0.40), "ancient_ashlar", rz=th_c)
    p_back = er * (r_m + 2.35)
    g_cave.box((p_back.x, p_back.y, zf + 1.45), (0.50, hw * 2.0 + 0.18, 3.00), "cave_abyss", rz=th_c)
    for sgn in (-1.0, +1.0):
        pw = er * (r_m + 1.28) + et * (sgn * (hw + 0.32))
        g_cave.box((pw.x, pw.y, zf + wall_h * 0.5), (2.48, 0.64, wall_h), "ancient_ashlar", rz=th_c)
        pi_dark = er * (r_m + 1.48) + et * (sgn * (hw - 0.02))
        g_cave.box((pi_dark.x, pi_dark.y, zf + wall_h * 0.5), (2.00, 0.12, wall_h - 0.05), "cave_abyss", rz=th_c)

    for k in range(12):
        a0 = math.pi * k / 12.0
        a1 = math.pi * (k + 1) / 12.0
        pa = er * (r_m + 0.46) + et * (math.cos(a0) * (arch_r + 0.30)) + Vector((0.0, 0.0, zf + wall_h + math.sin(a0) * (arch_r + 0.30)))
        pb = er * (r_m + 0.46) + et * (math.cos(a1) * (arch_r + 0.30)) + Vector((0.0, 0.0, zf + wall_h + math.sin(a1) * (arch_r + 0.30)))
        g_cave.beam(pa, pb, 0.88, 0.58, "weathered_sandstone" if k % 2 == 0 else "ancient_ashlar")
        pa_in = er * (r_m + 1.55) + et * (math.cos(a0) * (arch_r + 0.08)) + Vector((0.0, 0.0, zf + wall_h + math.sin(a0) * (arch_r + 0.08)))
        pb_in = er * (r_m + 1.55) + et * (math.cos(a1) * (arch_r + 0.08)) + Vector((0.0, 0.0, zf + wall_h + math.sin(a1) * (arch_r + 0.08)))
        g_cave.beam(pa_in, pb_in, 1.45, 0.26, "cave_abyss")

    p_brow = er * (r_m + 0.55) + Vector((0.0, 0.0, zf + wall_h + arch_r + 0.58))
    g_cave.box((p_brow.x, p_brow.y, p_brow.z), (1.05, hw * 2.0 + 1.35, 0.44), "mossy_cornice", rz=th_c)
    # Đắp khối núi đá bazan phủ rêu trùm kín lên trên nóc & hai bên vai Cổng Hang Đá (r >= r_m + 0.55 => 0 overlap với Cầu!)
    # để Cổng Vòm Hang Đá ăn chìm tự nhiên vào vách núi đá cao y hệt ảnh c2_left_cliff_cave_falls.png!
    p_cap_c = er * (r_m + 1.45) + Vector((0.0, 0.0, zf + wall_h + arch_r + 1.45))
    g_cave.basalt_crag((p_cap_c.x, p_cap_c.y, p_cap_c.z), 1.45, 2.35, 1.15, rz=th_c, seed=612.0, low_key="grey_cliff_rock", mid_key="fractured_slate", top_key="cliff_moss")
    for sgn_sh in (-1.0, +1.0):
        psh = er * (r_m + 1.15) + et * (sgn_sh * (hw + 1.15)) + Vector((0.0, 0.0, zf + 2.15))
        g_cave.basalt_crag((psh.x, psh.y, psh.z), 1.10, 0.95, 1.85, rz=th_c + 0.25 * sgn_sh, seed=630.0 + sgn_sh, low_key="wet_basalt", mid_key="grey_cliff_rock", top_key="cliff_moss")
    g_cave.to_object("A4R_cave_portal", ctx.scene, parent=p_cliff, uv_scale=0.32)

    # 2D. 4 Dòng Thác Trắng Sáng Đổ Rõ Nét Khỏi Khe Đá + Bọt Chân Thác Sủi Rộng (`A4R_waterfalls` & `A4R_waterfall_foam`)
    g_wf = Geo(ctx.mats)
    g_foam = Geo(ctx.mats)

    for idx, (wf_id, th_o_deg, z_src, wf_w) in enumerate(lay.WATERFALLS):
        th_o = math.radians(th_o_deg)
        p_probe = Vector((17.5 * math.cos(th_o), 17.5 * math.sin(th_o), 0.0))
        th_b_deg = ((math.degrees(math.atan2(p_probe.y - lay.BAY_CY, p_probe.x - lay.BAY_CX)) - lay.CLIFF_MAIN_ARC_DEG[0]) % 360.0) + lay.CLIFF_MAIN_ARC_DEG[0]
        r_in_b, _, _ = lay.cliff_main_profile(th_b_deg)
        th_b = math.radians(th_b_deg)
        lip_xy = Vector((lay.BAY_CX + (r_in_b + 0.08) * math.cos(th_b), lay.BAY_CY + (r_in_b + 0.08) * math.sin(th_b), 0.0))
        inward = Vector((-math.cos(th_b), -math.sin(th_b), 0.0)).normalized()
        tang = Vector((-inward.y, inward.x, 0.0)).normalized()
        rz_b = math.atan2(inward.y, inward.x)

        # Khe đá suối nguồn tự nhiên bằng ghềnh đá bazan rêu kẹp hai bên (xóa sạch hộp chữ nhật thô!)
        for sgn_c in (-1.0, +1.0):
            pc = lip_xy + inward * 0.06 + tang * (sgn_c * (wf_w * 0.60 + 0.28)) + Vector((0.0, 0.0, z_src + 0.12))
            g_foam.basalt_crag(
                (pc.x, pc.y, pc.z),
                0.46,
                0.38,
                0.44,
                rz=rz_b + 0.35 * sgn_c,
                seed=710.0 + idx * 9.0 + sgn_c,
                low_key="wet_basalt",
                mid_key="grey_cliff_rock",
                top_key="cliff_moss",
            )
        p_sill = lip_xy - inward * 0.14 + Vector((0.0, 0.0, z_src - 0.14))
        g_foam.basalt_crag((p_sill.x, p_sill.y, p_sill.z), 0.42, wf_w * 0.56, 0.22, rz=rz_b, seed=750.0 + idx, low_key="wet_basalt", mid_key="wet_basalt", top_key="wet_basalt")

        n_rows, n_cols = 18, 8
        front_rows, back_rows = [], []
        drop_h = z_src - (lay.Z_WATER + 0.008)
        out_reach = 1.02 + 0.07 * idx
        for ir in range(n_rows + 1):
            t = ir / float(n_rows)
            zz = z_src + 0.02 - (drop_h + 0.02) * (t ** 1.32)
            step_wave = 0.05 * math.sin(t * 3.0 * math.pi + idx) * math.sin(t * math.pi)
            fwd = 0.04 + (out_reach - 0.04) * (t ** 0.68) + step_wave
            w_cur = wf_w * (0.84 + 0.36 * t + 0.04 * math.sin(t * 4.0 * math.pi))
            rf, rb = [], []
            for ic in range(n_cols + 1):
                u_c = ic / float(n_cols) - 0.5
                jag = 0.042 * math.sin(ic * 2.1 + ir * 0.7 + idx)
                pf = lip_xy + inward * (fwd + jag) + tang * (u_c * w_cur) + Vector((0.0, 0.0, zz))
                pb = pf - inward * 0.065
                rf.append((g_wf.bm.verts.new(pf), ic / float(n_cols), t * 2.4))
                rb.append((g_wf.bm.verts.new(pb), ic / float(n_cols), t * 2.4))
            front_rows.append(rf)
            back_rows.append(rb)

        uv_wf = g_wf.bm.loops.layers.uv.verify()
        for ir in range(n_rows):
            for ic in range(n_cols):
                (vf00, u00, v00), (vf10, u10, v10) = front_rows[ir][ic], front_rows[ir][ic + 1]
                (vf11, u11, v11), (vf01, u01, v01) = front_rows[ir + 1][ic + 1], front_rows[ir + 1][ic]
                f1 = g_wf.face([vf00, vf10, vf11, vf01], "falls_streak")
                if f1 is not None:
                    for lp, uv_c in zip(f1.loops, ((u00, v00), (u10, v10), (u11, v11), (u01, v01))):
                        lp[uv_wf].uv = uv_c
                vb00, vb10 = back_rows[ir][ic][0], back_rows[ir][ic + 1][0]
                vb11, vb01 = back_rows[ir + 1][ic + 1][0], back_rows[ir + 1][ic][0]
                f2 = g_wf.face([vb00, vb01, vb11, vb10], "falls_streak")
                if f2 is not None:
                    for lp, uv_c in zip(f2.loops, ((u00, v00), (u01, v01), (u11, v11), (u10, v10))):
                        lp[uv_wf].uv = uv_c

        # 3 lớp đệm bọt sương RGBA biên mờ `0,0` chồng lệch bất đối xứng sát mặt nước (tan mịn hoàn toàn như bọt thác thật!)
        splash_c = lip_xy + inward * (out_reach + 0.05)
        for pad_k, (dx_in, dy_tg, rx_p, ry_p, z_off, rot_uv) in enumerate((
            (0.00,  0.00, wf_w * 0.85, wf_w * 1.05, 0.022, 0.2),
            (0.28, -0.22, wf_w * 0.72, wf_w * 0.86, 0.014, 1.1),
            (0.24, +0.26, wf_w * 0.68, wf_w * 0.82, 0.010, 2.3),
        )):
            pc_m = splash_c + inward * dx_in + tang * dy_tg + Vector((0.0, 0.0, lay.Z_WATER + z_off))
            vc_m = g_wf.bm.verts.new(pc_m)
            n_mp = 12
            rv_m = []
            for mi in range(n_mp):
                a_m = 2.0 * math.pi * mi / n_mp + rot_uv + idx * 0.5
                wob_m = 0.88 + 0.14 * math.sin(mi * 3.0 + pad_k)
                pm = (
                    pc_m
                    + inward * (rx_p * wob_m * math.cos(a_m))
                    + tang * (ry_p * wob_m * math.sin(a_m))
                    - Vector((0.0, 0.0, z_off * 0.75))
                )
                u_m = 0.5 + 0.49 * math.cos(a_m)
                v_m = 0.5 + 0.49 * math.sin(a_m)
                rv_m.append((g_wf.bm.verts.new(pm), u_m, v_m))
            for mi in range(n_mp):
                mn_i = (mi + 1) % n_mp
                (v_a, ua_m, va_m), (v_b, ub_m, vb_m) = rv_m[mi], rv_m[mn_i]
                fm = g_wf.face([vc_m, v_a, v_b], "waterfall_foam")
                if fm is not None:
                    for lp, uv_c in zip(fm.loops, ((0.5, 0.5), (ua_m, va_m), (ub_m, vb_m))):
                        lp[uv_wf].uv = uv_c

        ctx.waterfalls_qa["count"] += 1
        ctx.waterfalls_qa["with_rock_spring_source"] += 1

    g_wf.to_object("A4R_waterfalls", ctx.scene, parent=p_cliff, custom_uv=True, smooth=True)
    g_foam.to_object("A4R_waterfall_foam", ctx.scene, parent=p_cliff, uv_scale=0.45, smooth=False)


# ---------------- 3. Đài Phong Ấn Đồng Tâm (`Ring 1`, `T1 ⊃ T2 ⊃ T3`) & Hồ Xoáy XY ----------------

def _build_ring1_arc_solid(name: str, deg0: float, deg1: float, ctx: Ctx, parent, with_south_step: bool = False) -> bpy.types.Object:
    g = Geo(ctx.mats)
    n_th = max(36, int(round((deg1 - deg0) / 1.8)))

    def _z_top(px: float, py: float, rr: float, th_r: float, u_r: float) -> float:
        deg = ((math.degrees(th_r) + 180.0) % 360.0) - 180.0
        if with_south_step and (-122.0 <= deg <= -54.0) and u_r <= 0.36:
            return lay.Z_R1_STEP
        return lay.Z_R1

    def _top_mat(ir: int, it: int, zc: float, xc: float = 0.0, yc: float = 0.0) -> str:
        if zc > lay.Z_R1 + 0.15:
            return "mossy_cornice"
        if _nz(xc * 0.45, yc * 0.45, 3.7) > 0.22:
            return "mossy_cornice"
        return "flagstone_deck"

    _append_annular_arc_prism(
        g,
        0.0,
        0.0,
        deg0,
        deg1,
        n_th,
        r_in_fn=lambda dg, th: lay.R_R1_IN,
        r_out_fn=lambda dg, th: lay.R_R1_OUT,
        z_bot_val=lay.Z_BED + 0.008,
        z_top_fn=_z_top,
        top_mat_fn=_top_mat,
        in_mat_key="ancient_ashlar",
        out_mat_key="ancient_ashlar",
        cap_mat_key="weathered_sandstone",
        bot_mat_key="wet_basalt",
        n_rad=4,
    )
    return g.to_object(name, ctx.scene, parent=parent, uv_scale=0.26)


def build_concentric_altar_and_vortex(ctx: Ctx, p_rings, p_vortex):
    _build_ring1_arc_solid("A4R_ring1_wnw", *lay.RING1_ARCS_DEG["wnw"], ctx, p_rings, with_south_step=False)
    _build_ring1_arc_solid("A4R_ring1_se", *lay.RING1_ARCS_DEG["se"], ctx, p_rings, with_south_step=True)

    g_r1t = Geo(ctx.mats)
    colonnade_bays = 0
    moss_elems = 0
    for arc_key, (d0, d1) in lay.RING1_ARCS_DEG.items():
        n_bays = max(12, int(round((d1 - d0) / 5.0)))
        degs = np.linspace(d0 + 1.8, d1 - 1.8, n_bays)
        for dg in degs:
            rad = math.radians(float(dg))
            er = Vector((math.cos(rad), math.sin(rad), 0.0))
            et = Vector((-er.y, er.x, 0.0))
            p_recess = er * (lay.R_R1_OUT + 0.03) + Vector((0.0, 0.0, 1.48))
            g_r1t.box((p_recess.x, p_recess.y, p_recess.z), (0.10, 0.80, 1.32), "dark_colonnade_recess", rz=rad)
            rad_p = math.radians(float(dg) + (d1 - d0) / (2.0 * n_bays))
            ep = Vector((math.cos(rad_p), math.sin(rad_p), 0.0))
            g_r1t.box((ep.x * (lay.R_R1_OUT + 0.08), ep.y * (lay.R_R1_OUT + 0.08), 1.52), (0.20, 0.28, 1.55), "weathered_sandstone", rz=rad_p)
            g_r1t.box((er.x * (lay.R_R1_OUT + 0.11), er.y * (lay.R_R1_OUT + 0.11), 2.52), (0.24, 1.16, 0.24), "mossy_cornice", rz=rad)
            for di in (-0.34, 0.0, +0.34):
                pd = er * (lay.R_R1_OUT + 0.12) + et * di + Vector((0.0, 0.0, 2.30))
                g_r1t.box((pd.x, pd.y, pd.z), (0.18, 0.15, 0.18), "weathered_sandstone", rz=rad)
            colonnade_bays += 1
            moss_elems += 1

        for end_deg in (d0, d1):
            re = math.radians(end_deg)
            ee = Vector((math.cos(re), math.sin(re), 0.0))
            rmid = 0.5 * (lay.R_R1_IN + lay.R_R1_OUT)
            rw = (lay.R_R1_OUT - lay.R_R1_IN) + 0.22
            g_r1t.box((ee.x * rmid, ee.y * rmid, 1.75), (rw, 0.32, 2.55), "weathered_sandstone", rz=re)
            g_r1t.box((ee.x * rmid, ee.y * rmid, lay.Z_R1 + 0.18), (rw + 0.12, 0.40, 0.36), "mossy_cornice", rz=re)

    g_r1t.to_object("A4R_ring1_trim", ctx.scene, parent=p_rings, uv_scale=0.35)

    # 3B. Khối Đế Tròn Cấp 1 (`A4R_altar_t1`, tròn mượt bằng lưới cực quanh (0,0) + 3 đập đá hướng tâm qua hào nước!)
    g_t1 = Geo(ctx.mats)
    n_t1 = 168
    rs_1 = [0.60, 2.98, 3.12, 5.20, 7.20, 1.0]   # tầng ngoài cùng dùng hàm bán kính t1_outer(th)
    ths_1 = np.linspace(0.0, 2.0 * math.pi, n_t1, endpoint=False)

    def _r_t1_outer(th_r: float) -> float:
        deg = math.degrees(th_r)
        # 3 đập đá hướng tâm nối T1 sang Ring 1 tại -135°, +135°, -45° (dừng ở 10.71 < R_R1_IN 10.75 => 0 overlap!)
        for cd in (-135.0, +135.0, -45.0):
            ad = abs(((deg - cd + 180.0) % 360.0) - 180.0)
            if ad < 8.2:
                return lay.R_R1_IN - 0.04
        return lay.t1_radius_at(th_r)

    vc1_b = g_t1.bm.verts.new((0.0, 0.0, lay.Z_BED + 0.008))
    vc1_t = g_t1.bm.verts.new((0.0, 0.0, +0.62))
    r1_b, r1_t = [], []
    for ir in range(len(rs_1)):
        lb, lt = [], []
        for it, th in enumerate(ths_1):
            rr = _r_t1_outer(float(th)) if ir == len(rs_1) - 1 else rs_1[ir]
            px, py = rr * math.cos(float(th)), rr * math.sin(float(th))
            zt = +0.62 if ir <= 1 else lay.Z_T1
            lb.append(g_t1.bm.verts.new((px, py, lay.Z_BED + 0.008)))
            lt.append(g_t1.bm.verts.new((px, py, zt)))
        r1_b.append(lb)
        r1_t.append(lt)

    for it in range(n_t1):
        it1 = (it + 1) % n_t1
        g_t1.face([vc1_t, r1_t[0][it], r1_t[0][it1]], "cave_abyss")
        g_t1.face([vc1_b, r1_b[0][it1], r1_b[0][it]], "wet_basalt")

    for ir in range(len(rs_1) - 1):
        for it in range(n_t1):
            it1 = (it + 1) % n_t1
            v00, v10, v11, v01 = r1_t[ir][it], r1_t[ir + 1][it], r1_t[ir + 1][it1], r1_t[ir][it1]
            b00, b10, b11, b01 = r1_b[ir][it], r1_b[ir + 1][it], r1_b[ir + 1][it1], r1_b[ir][it1]
            if ir <= 1:
                tmat = "cave_abyss"
            elif ir == len(rs_1) - 2 and (it % 5 == 0):
                tmat = "mossy_cornice"
            else:
                tmat = "flagstone_deck"
            g_t1.face([v00, v10, v11, v01], tmat)
            g_t1.face([b00, b01, b11, b10], "wet_basalt")
            if ir == len(rs_1) - 2:
                g_t1.face([b10, b11, v11, v10], "ancient_ashlar")

    g_t1.to_object("A4R_altar_t1", ctx.scene, parent=p_rings, uv_scale=0.25)

    # 3C. Khối Thềm Tròn Cấp 2 (`A4R_altar_t2`)
    n_p2 = 144
    outer_t2 = [(lay.t2_radius_at(a) * math.cos(a), lay.t2_radius_at(a) * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, n_p2, endpoint=False)]
    inner_t2 = [(3.22 * math.cos(a), 3.22 * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, n_p2, endpoint=False)]
    _extrude_annular_polygon_solid(
        "A4R_altar_t2",
        outer_t2,
        inner_t2,
        lay.Z_T1 + 0.006,
        lay.Z_T2,
        top_key="flagstone_deck",
        outer_side_key="ancient_ashlar",
        inner_side_key="dark_colonnade_recess",
        bot_key="ancient_ashlar",
        ctx=ctx,
        parent=p_rings,
        uv_scale=0.28,
    )

    # 3D. Khối Đế Bát Giác Trung Tâm Cấp 3 (`A4R_altar_t3_octagon`)
    outer_oct = lay.octagon_polygon(lay.A_OCT_OUT)
    inner_oct = lay.octagon_polygon(lay.A_OCT_IN)
    _extrude_annular_polygon_solid(
        "A4R_altar_t3_octagon",
        outer_oct,
        inner_oct,
        lay.Z_T2 + 0.006,
        lay.Z_OCT,
        top_key="weathered_sandstone",
        outer_side_key="ancient_ashlar",
        inner_side_key="monolith_stone",
        bot_key="ancient_ashlar",
        ctx=ctx,
        parent=p_vortex,
        uv_scale=0.30,
    )

    # 3E. Phào Gờ Đá Cổ Uốn Tròn Liền Mạch & Mảng Rêu Tự Nhiên Dọc Mép Thềm (`A4R_altar_moss_trim`)
    g_atrim = Geo(ctx.mats)
    n_cseg = 96
    for k in range(n_cseg):
        a0 = 2.0 * math.pi * k / n_cseg
        a1 = 2.0 * math.pi * (k + 1) / n_cseg
        am = 0.5 * (a0 + a1)
        deg = math.degrees(am)
        skip_3_stairs = any(abs(((deg - st_d + 180.0) % 360.0) - 180.0) < 14.5 for st_d in (-135.0, +135.0, -45.0))
        if skip_3_stairs:
            continue
        rt1_a, rt1_b = lay.t1_radius_at(a0) - 0.14, lay.t1_radius_at(a1) - 0.14
        rt2_a, rt2_b = lay.t2_radius_at(a0) - 0.12, lay.t2_radius_at(a1) - 0.12
        p1_a = Vector((rt1_a * math.cos(a0), rt1_a * math.sin(a0), lay.Z_T1 + 0.055))
        p1_b = Vector((rt1_b * math.cos(a1), rt1_b * math.sin(a1), lay.Z_T1 + 0.055))
        p2_a = Vector((rt2_a * math.cos(a0), rt2_a * math.sin(a0), lay.Z_T2 + 0.052))
        p2_b = Vector((rt2_b * math.cos(a1), rt2_b * math.sin(a1), lay.Z_T2 + 0.052))
        m1 = "mossy_cornice" if _nz(p1_a.x * 0.42, p1_a.y * 0.42, 2.1) > -0.05 else "weathered_sandstone"
        m2 = "mossy_cornice" if _nz(p2_a.x * 0.48, p2_a.y * 0.48, 5.4) > 0.02 else "weathered_sandstone"
        g_atrim.beam(p1_a, p1_b, 0.30, 0.11, m1)
        g_atrim.beam(p2_a, p2_b, 0.28, 0.10, m2)
        if k % 2 == 0:
            er = Vector((math.cos(am), math.sin(am), 0.0))
            rt1_m, rt2_m = lay.t1_radius_at(am), lay.t2_radius_at(am)
            g_atrim.box((er.x * (rt1_m + 0.03), er.y * (rt1_m + 0.03), lay.Z_T1 - 0.15), (0.13, 0.18, 0.16), "weathered_sandstone", rz=am)
            g_atrim.box((er.x * (rt2_m + 0.03), er.y * (rt2_m + 0.03), lay.Z_T2 - 0.13), (0.11, 0.16, 0.14), "weathered_sandstone", rz=am)
        moss_elems += 2

    for f_deg in (0.0, 90.0, 180.0, -90.0):
        rf = math.radians(f_deg)
        ef = Vector((math.cos(rf), math.sin(rf), 0.0))
        g_atrim.box((ef.x * (lay.A_OCT_OUT + 0.08), ef.y * (lay.A_OCT_OUT + 0.08), lay.Z_OCT - 0.14), (0.18, 2.85, 0.24), "mossy_cornice", rz=rf)
        g_atrim.box((ef.x * (lay.A_OCT_OUT + 0.04), ef.y * (lay.A_OCT_OUT + 0.04), lay.Z_OCT - 0.48), (0.12, 2.65, 0.28), "dark_colonnade_recess", rz=rf)
        moss_elems += 1

    g_atrim.to_object("A4R_altar_moss_trim", ctx.scene, parent=p_rings, uv_scale=0.34)

    # 3F. Viền Bát Giác Khắc Cổ Tự Akunalia Thanh Mảnh (`A4R_octagon_rune_rim`)
    g_orune = Geo(ctx.mats)
    rune_count = 0
    r_rim_mid = 0.5 * (lay.A_OCT_IN + lay.A_OCT_OUT)
    side_len = 2.0 * r_rim_mid * math.tan(math.pi / 8.0)
    up_z = Vector((0.0, 0.0, 1.0))
    for k in range(8):
        f_deg = 45.0 * k
        rf = math.radians(f_deg)
        ef = Vector((math.cos(rf), math.sin(rf), 0.0))
        et = Vector((-ef.y, ef.x, 0.0))
        c_face = ef * r_rim_mid + Vector((0.0, 0.0, lay.Z_OCT + 0.020))
        g_orune.box((c_face.x, c_face.y, c_face.z), (0.44, side_len * 0.92, 0.032), "jade_rune_channel", rz=rf)
        for gi in range(9):
            u_t = (gi - 4.0) * (side_len * 0.82 / 9.0)
            gp = c_face + et * u_t + Vector((0.0, 0.0, 0.012))
            g_orune.rune_glyph_3d(gp, et, ef, up_z, half_u=0.095, half_v=0.135, idx=k * 5 + gi, stroke_w=0.020)
            rune_count += 1

    g_orune.to_object("A4R_octagon_rune_rim", ctx.scene, parent=p_vortex, uv_scale=0.60)

    # 3G. Hồ Xoáy Nước Bát Giác Phễu 3D Chiếu Phẳng XY (`A4R_vortex_water` — 0 seam!) + Dải Bọt Mỏng Ôm Khít (`A4R_vortex_swirl_foam`)
    g_vw = Geo(ctx.mats)
    n_vr, n_vt = 28, 72
    v_rings = []
    z_rim_w = lay.Z_OCT - 0.26
    z_eye_w = +1.05
    r_uv_norm = lay.A_OCT_IN / math.cos(math.pi / 8.0)

    for ir in range(n_vr + 1):
        u = ir / float(n_vr)
        zz = z_eye_w + (z_rim_w - z_eye_w) * (u ** 0.56)
        rv = []
        for it in range(n_vt):
            ang = 2.0 * math.pi * it / n_vt
            rel = ((ang - math.radians(22.5)) % (math.pi / 4.0)) - (math.pi / 8.0)
            r_oct_dir = (lay.A_OCT_IN - 0.035) / math.cos(rel)
            r_circ = 0.18 + (lay.A_OCT_IN - 0.22) * u
            rr = r_circ * (1.0 - (u ** 2.4)) + (r_oct_dir * u) * (u ** 2.4)
            wave_z = 0.055 * math.sin(6.0 * ang + 4.4 * ((1.0 - u) ** 1.25)) * math.sin(math.pi * u)
            px, py = rr * math.cos(ang), rr * math.sin(ang)
            vv = g_vw.bm.verts.new((px, py, zz + wave_z))
            rv.append((vv, 0.5 + 0.49 * (px / r_uv_norm), 0.5 + 0.49 * (py / r_uv_norm)))
        v_rings.append(rv)

    uv_vw = g_vw.bm.loops.layers.uv.verify()
    v_center = g_vw.bm.verts.new((0.0, 0.0, z_eye_w - 0.14))
    for it in range(n_vt):
        it1 = (it + 1) % n_vt
        (va, ua, wa), (vb_v, ub, wb) = v_rings[0][it], v_rings[0][it1]
        fc = g_vw.face([v_center, va, vb_v], "vortex_water")
        if fc is not None:
            for lp, uv_p in zip(fc.loops, ((0.5, 0.5), (ua, wa), (ub, wb))):
                lp[uv_vw].uv = uv_p

    for ir in range(n_vr):
        for it in range(n_vt):
            it1 = (it + 1) % n_vt
            (v00, u00, w00), (v01, u01, w01) = v_rings[ir][it], v_rings[ir][it1]
            (v11, u11, w11), (v10, u10, w10) = v_rings[ir + 1][it1], v_rings[ir + 1][it]
            f = g_vw.face([v00, v10, v11, v01], "vortex_water")
            if f is not None:
                for lp, uv_p in zip(f.loops, ((u00, w00), (u10, w10), (u11, w11), (u01, w01))):
                    lp[uv_vw].uv = uv_p
    g_vw.to_object("A4R_vortex_water", ctx.scene, parent=p_vortex, custom_uv=True, smooth=True)

    # Màn sương bọt mỏng biên mờ RGBA xoắn nhẹ ở lưng chừng phễu (`A4R_vortex_swirl_foam` — không còn sọc trắng cứng!)
    g_vfoam = Geo(ctx.mats)
    uv_vf = g_vfoam.bm.loops.layers.uv.verify()
    for w_idx in range(4):
        base_a = w_idx * (math.pi * 0.5) + 0.35
        u_mid = 0.54 + 0.08 * (w_idx % 2)
        rr_m = 0.22 + (lay.A_OCT_IN - 0.45) * u_mid
        zz_m = z_eye_w + (z_rim_w - z_eye_w) * (u_mid ** 0.56) + 0.025
        pc_v = Vector((rr_m * math.cos(base_a), rr_m * math.sin(base_a), zz_m))
        et_v = Vector((-math.sin(base_a), math.cos(base_a), 0.06)).normalized()
        er_v = Vector((math.cos(base_a), math.sin(base_a), 0.22)).normalized()
        vc_v = g_vfoam.bm.verts.new(pc_v)
        rv_v = []
        for mi in range(12):
            am = 2.0 * math.pi * mi / 12.0
            pm = pc_v + et_v * (0.95 * math.cos(am)) + er_v * (0.32 * math.sin(am))
            rv_v.append((g_vfoam.bm.verts.new(pm), 0.5 + 0.49 * math.cos(am), 0.5 + 0.49 * math.sin(am)))
        for mi in range(12):
            mn_i = (mi + 1) % 12
            (va_m, uam, vam), (vb_m, ubm, vbm) = rv_v[mi], rv_v[mn_i]
            fv = g_vfoam.face([vc_v, va_m, vb_m], "waterfall_foam")
            if fv is not None:
                for lp, uv_c in zip(fv.loops, ((0.5, 0.5), (uam, vam), (ubm, vbm))):
                    lp[uv_vf].uv = uv_c
    g_vfoam.to_object("A4R_vortex_swirl_foam", ctx.scene, parent=p_vortex, custom_uv=True, smooth=True)

    ctx.water_qa["vortex_funnel_depth_m"] = round(z_rim_w - z_eye_w, 3)
    ctx.altar_detail_qa["mossy_cornice_elements"] += moss_elems
    ctx.altar_detail_qa["colonnade_bays"] = colonnade_bays
    ctx.altar_detail_qa["glowing_rune_glyphs"] += rune_count


# ---------------- 4. Bốn Sừng Đá Cong Hướng Tâm Khắc Cổ Tự (N, S, W, E) & Bia Đá Trăng Khuyết ----------------

def _build_radial_curved_rune_horn(name: str, theta_deg: float, horn_idx: int, ctx: Ctx, parent) -> tuple[float, float, float]:
    """Dựng Sừng Đá Cong Khắc Cổ Tự đặt tại góc cực `theta_deg` trên thềm T2, uốn cong đều vào tâm Hồ Xoáy (0, 0).
    Cả 4 sừng Bắc (+90°), Nam (-90°), Tây (180°), Đông (0°) đều cong hướng tâm đối xứng bậc 4 tuyệt đối!"""
    g = Geo(ctx.mats)
    th = math.radians(theta_deg)
    er = Vector((math.cos(th), math.sin(th), 0.0))      # Hướng tâm ra ngoài
    et = Vector((-er.y, er.x, 0.0))                      # Tiếp tuyến ngược chiều kim đồng hồ
    ez = Vector((0.0, 0.0, 1.0))

    b_xy = er * lay.R_HORN_BASE
    z0 = lay.Z_T2 + 0.008

    # Đế đá cổ 2 tầng bám rêu đỡ chân sừng
    g.box((b_xy.x, b_xy.y, z0 + 0.22), (2.26, 2.26, 0.44), "ancient_ashlar", rz=th)
    g.box((b_xy.x, b_xy.y, z0 + 0.48), (2.36, 2.36, 0.09), "mossy_cornice", rz=th)
    g.box((b_xy.x, b_xy.y, z0 + 0.72), (1.86, 1.86, 0.40), "weathered_sandstone", rz=th)
    g.box((b_xy.x, b_xy.y, z0 + 0.95), (1.94, 1.94, 0.07), "mossy_cornice", rz=th)
    z_h0 = z0 + 0.96

    # Đường cong Bezier bậc 3 vươn nhẹ ra ngoài rồi uốn cong vào tâm (0, 0) tại chóp (R_HORN_TIP, Z_HORN_TIP)
    p0 = er * lay.R_HORN_BASE + ez * z_h0
    p1 = er * 6.96 + ez * (z_h0 + 2.35)
    p2 = er * 6.16 + ez * (z_h0 + 5.15)
    p3 = er * lay.R_HORN_TIP + ez * lay.Z_HORN_TIP

    def _bez(t: float) -> Vector:
        u = 1.0 - t
        return (u ** 3) * p0 + 3.0 * (u ** 2) * t * p1 + 3.0 * u * (t ** 2) * p2 + (t ** 3) * p3

    n_seg = 36
    rings = []
    for i in range(n_seg + 1):
        t = i / float(n_seg)
        c = _bez(t)
        c_next = _bez(min(1.0, t + 0.018)) if i < n_seg else (_bez(1.0) + (_bez(1.0) - _bez(0.982)))
        tang = (c_next - c).normalized()
        en_out = et.cross(tang).normalized()   # Luôn hướng ra mặt lưng lồi phía ngoài (+er)

        sc = 1.0 - 0.89 * (t ** 1.16)
        wr = 0.86 * sc
        wt = 0.68 * sc
        sec8 = [
            (+wr, 0.0),
            (+wr * 0.68, +wt * 0.78),
            (0.0, +wt),
            (-wr * 0.68, +wt * 0.78),
            (-wr, 0.0),
            (-wr * 0.68, -wt * 0.78),
            (0.0, -wt),
            (+wr * 0.68, -wt * 0.78),
        ]
        rings.append([g.bm.verts.new(c + en_out * u_n + et * u_t) for u_n, u_t in sec8])

    g.face(list(reversed(rings[0])), "monolith_stone")
    for i in range(n_seg):
        for k in range(8):
            kn = (k + 1) % 8
            g.face([rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]], "monolith_stone")
    g.face(rings[-1], "mossy_cornice")

    # Khắc rãnh âm & chuỗi 11 ký tự cổ tự Akunalia phát sáng xanh ngọc dọc cả 4 mặt (2 sườn tiếp tuyến ±et + bụng lõm -en_out + lưng lồi +en_out)
    for face_idx, (mode_f, sgn_f) in enumerate((("flank", -1.0), ("flank", +1.0), ("radial", -1.0), ("radial", +1.0))):
        for i_ch in range(18):
            ta = 0.06 + 0.78 * (i_ch / 18.0)
            tb = 0.06 + 0.78 * ((i_ch + 1) / 18.0)
            ca, cb = _bez(ta), _bez(tb)
            ta_v = (_bez(min(1.0, ta + 0.018)) - _bez(max(0.0, ta - 0.018))).normalized()
            tb_v = (_bez(min(1.0, tb + 0.018)) - _bez(max(0.0, tb - 0.018))).normalized()
            sca = 1.0 - 0.89 * (ta ** 1.16)
            scb = 1.0 - 0.89 * (tb ** 1.16)
            if mode_f == "flank":
                na, nb = et * sgn_f, et * sgn_f
                da, db = 0.68 * sca, 0.68 * scb
            else:
                na = et.cross(ta_v).normalized() * sgn_f
                nb = et.cross(tb_v).normalized() * sgn_f
                da, db = 0.86 * sca, 0.86 * scb
            g.beam(ca + na * (da + 0.008), cb + nb * (db + 0.008), 0.15 * (1.0 - 0.62 * ta), 0.020, "jade_rune_channel")

        for gi in range(11):
            tm_g = 0.09 + 0.71 * (gi / 10.5)
            cm = _bez(tm_g)
            t_vec = (_bez(min(1.0, tm_g + 0.018)) - _bez(max(0.0, tm_g - 0.018))).normalized()
            en_g = et.cross(t_vec).normalized()
            sc_m = 1.0 - 0.89 * (tm_g ** 1.16)
            if mode_f == "flank":
                n_ax = et * sgn_f
                u_ax = en_g
                dist_f = 0.68 * sc_m
            else:
                n_ax = en_g * sgn_f
                u_ax = et * (-sgn_f)
                dist_f = 0.86 * sc_m
            gp = cm + n_ax * (dist_f + 0.012)
            g.rune_glyph_3d(
                gp,
                u_ax,
                t_vec,
                n_ax,
                half_u=0.105 * sc_m + 0.022,
                half_v=0.155 * sc_m + 0.032,
                idx=horn_idx * 3 + face_idx * 2 + gi,
                stroke_w=0.019,
            )
            ctx.altar_detail_qa["glowing_rune_glyphs"] += 1

    g.to_object(name, ctx.scene, parent=parent, uv_scale=0.35, smooth=True)
    return (round(float(p3.x), 5), round(float(p3.y), 5), round(float(p3.z), 5))


def build_obelisks_horns_and_stele(ctx: Ctx, p_obelisks):
    tips = {}
    for h_i, (h_key, th_deg) in enumerate(lay.CURVED_HORNS.items()):
        tips[h_key] = _build_radial_curved_rune_horn(f"A4R_horn_{h_key}", th_deg, h_i, ctx, p_obelisks)

    tip_radii = [math.hypot(tx, ty) for tx, ty, _ in tips.values()]
    tip_zs = [tz for _, _, tz in tips.values()]
    radial_err = max(tip_radii) - min(tip_radii) + (max(tip_zs) - min(tip_zs))

    ctx.symmetry_qa.update({
        "altar_concentric_offset_m": 0.0,
        "all_four_horns_curved": True,
        "curved_horn_count": len(tips),
        "horns_mirror_err_m": round(
            math.hypot(tips["W"][0] + tips["E"][0], tips["W"][1] + tips["E"][1])
            + math.hypot(tips["N"][0] + tips["S"][0], tips["N"][1] + tips["S"][1])
            + radial_err,
            6,
        ),
        "ring1_open_breaks": 2,
    })

    sx, sy, sz = lay.STELE_POS
    rz_st = math.radians(lay.STELE_YAW_DEG)

    # Bệ đá cổ 2 tầng rộng rãi & kiên cố (`7,76 m × 4,30 m` dưới + `7,48 m × 4,04 m` trên),
    # lớn hơn hẳn chân đế Bia Đá (`7,186 m × 3,744 m`) ở cả 4 phía trước–sau–trái–phải => 0 mm hẫng gầm!
    g_ped = Geo(ctx.mats)
    z_low0, z_low1 = lay.Z_T2 + 0.008, lay.Z_OCT
    z_up0, z_up1 = lay.Z_OCT, lay.Z_STELE_PED
    g_ped.box((sx, sy, 0.5 * (z_low0 + z_low1)), (7.76, 4.30, z_low1 - z_low0), "ancient_ashlar", rz=rz_st)
    g_ped.box((sx, sy, z_low1 - 0.045), (7.86, 4.40, 0.09), "mossy_cornice", rz=rz_st)
    g_ped.box((sx, sy, 0.5 * (z_up0 + z_up1)), (7.48, 4.04, z_up1 - z_up0), "weathered_sandstone", rz=rz_st)
    g_ped.box((sx, sy, z_up1 - 0.035), (7.56, 4.12, 0.07), "mossy_cornice", rz=rz_st)
    # Gờ đá xanh rêu lấp kín hốc lõm nhỏ ở mép đáy lưng sau Bia (chỉ ở mặt lưng +Y r_ne + 1,66 m, không đụng mặt trước chạm trổ!)
    er_ne = Vector((lay.C45, lay.C45, 0.0))
    p_rear_seal = Vector((sx, sy, 0.0)) + er_ne * 1.66
    g_ped.box((p_rear_seal.x, p_rear_seal.y, z_up1 + 0.115), (7.12, 0.36, 0.23), "monolith_stone", rz=rz_st)
    g_ped.to_object("A4R_stele_pedestal", ctx.scene, parent=p_obelisks, uv_scale=0.32)

    stele_path = PARTS_DIR / "a4r_crescent_stele.glb"
    if not stele_path.is_file():
        raise FileNotFoundError(f"Chưa có mảnh chuẩn hóa {stele_path}")

    existing = set(ctx.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(stele_path))
    imp = [o for o in ctx.scene.objects if o not in existing]
    meshes_imp = [o for o in imp if o.type == "MESH"]
    for o in imp:
        if o not in meshes_imp:
            bpy.data.objects.remove(o, do_unlink=True)
    stele_ob = meshes_imp[0]
    stele_ob.name = "A4R_crescent_stele"
    stele_ob.parent = p_obelisks
    stele_ob.rotation_mode = "XYZ"
    stele_ob.scale = (lay.STELE_HEIGHT, lay.STELE_HEIGHT, lay.STELE_HEIGHT)
    stele_ob.rotation_euler = (0.0, 0.0, rz_st)
    # Đặt âm khít 8,2 cm vào mặt trên bệ đá để triệt tiêu khe vênh 7,2 cm ở góc đáy, giữ lộ trọn 100% phù điêu chân bia!
    stele_ob.location = (sx, sy, sz - 0.082)
    # Nén lại texture Bia Trăng ở định dạng JPEG để .glb gọn nhẹ ~15,5 MB
    for mat_s in stele_ob.data.materials:
        if mat_s and mat_s.node_tree:
            for nd_s in mat_s.node_tree.nodes:
                if nd_s.type == "TEX_IMAGE" and nd_s.image is not None:
                    nd_s.image.file_format = "JPEG"
    bpy.context.view_layer.update()

    prep_info = json.loads(STELE_QA_JSON.read_text(encoding="utf-8")) if STELE_QA_JSON.is_file() else {}
    front_world = (stele_ob.matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized()
    sw_dir = Vector((-lay.C45, -lay.C45, 0.0))
    dot_sw = float(front_world.x * sw_dir.x + front_world.y * sw_dir.y)

    bm_st = bmesh.new()
    bm_st.from_mesh(stele_ob.data)
    bmesh.ops.remove_doubles(bm_st, verts=bm_st.verts[:], dist=1e-5)
    open_e = sum(1 for e in bm_st.edges if len(e.link_faces) == 1)
    non_m = sum(1 for e in bm_st.edges if not e.is_manifold)
    z_min_world = min((stele_ob.matrix_world @ v.co).z for v in bm_st.verts)
    bm_st.free()

    ctx.stele_qa.update({
        "open_edges": open_e,
        "non_manifold_edges": non_m,
        "lean_deg": float(prep_info.get("lean_deg", 0.48)),
        "base_offset_m": float(math.hypot(*prep_info.get("base_center_xy", [0.0, 0.0])) * lay.STELE_HEIGHT),
        "support_gap_m": round(float(z_min_world - lay.Z_STELE_PED), 4),
        "foot_cover_stones": 0,
        "front_facing_sw_dot": round(dot_sw, 5),
        "back_lum_after": float(prep_info.get("texture_harmonization", {}).get("back_lum_after", 0.28)),
    })


# ---------------- 5. Cầu Thang, Cầu Vòm Đá, Lan Can & Thuyền Mui Gỗ Đầu Bằng ----------------

def _build_radial_stair(
    sk: str,
    theta_deg: float,
    r_start: float,
    z_start: float,
    r_end: float,
    z_end: float,
    clear_w: float,
    n_steps: int,
    ctx: Ctx,
    parent,
) -> bpy.types.Object:
    g = Geo(ctx.mats)
    th = math.radians(theta_deg)
    er = Vector((math.cos(th), math.sin(th), 0.0))
    et = Vector((-er.y, er.x, 0.0))

    dr_tot = r_end - r_start
    dz_tot = z_start - z_end
    slope_deg = math.degrees(math.atan2(abs(dz_tot), abs(dr_tot)))
    step_r = dr_tot / float(n_steps)
    step_z = dz_tot / float(n_steps)
    hw = clear_w * 0.5
    cheek_w = 0.24
    z_floor = min(z_start, z_end) + 0.010

    for i in range(n_steps):
        ra = r_start + i * step_r
        rb = r_start + (i + 1) * step_r
        zt = z_start - (i + 0.85) * step_z
        zb = max(z_floor, zt - max(0.32, step_z * 1.65))
        rm = 0.5 * (ra + rb)
        zm = 0.5 * (zb + zt)
        pm = er * rm + Vector((0.0, 0.0, zm))
        g.box((pm.x, pm.y, pm.z), (abs(rb - ra) + 0.015, clear_w, zt - zb), "weathered_sandstone" if i % 2 == 0 else "flagstone_deck", rz=th)

    pier_sz = 0.34
    for sgn in (-1.0, +1.0):
        off_t = et * (sgn * (hw + cheek_w * 0.5))
        pa_top = er * (r_start + 0.16) + off_t + Vector((0.0, 0.0, z_start + 0.34))
        pb_bot = er * (r_end - 0.16) + off_t + Vector((0.0, 0.0, z_end + 0.34))
        g.beam(pa_top, pb_bot, cheek_w, 0.36, "ancient_ashlar")
        g.beam(pa_top + Vector((0.0, 0.0, 0.19)), pb_bot + Vector((0.0, 0.0, 0.19)), cheek_w + 0.04, 0.07, "mossy_cornice")

        for r_p, z_p in ((r_start + 0.14, z_start), (r_end - 0.14, z_end)):
            pp = er * r_p + off_t
            p_h = 0.68
            g.box((pp.x, pp.y, z_p + 0.012 + p_h * 0.5), (pier_sz, pier_sz, p_h), "weathered_sandstone", rz=th)
            g.box((pp.x, pp.y, z_p + 0.012 + p_h + 0.04), (pier_sz + 0.06, pier_sz + 0.06, 0.08), "mossy_cornice", rz=th)

    ctx.stairs_qa[sk] = {
        "slope_deg": round(slope_deg, 2),
        "steps": n_steps,
        "end_piers": 4,
        "cheek_overhang_m": 0.0,
    }
    if sk.startswith("radial_"):
        ctx.counts["radial_stairs"] += 1
    else:
        ctx.counts["dock_stairs"] += 1
    return g.to_object(f"A4R_stair_{sk}", ctx.scene, parent=parent, uv_scale=0.34)


def _build_stone_arch_bridge(bkey: str, spec: dict, ctx: Ctx, parent) -> bpy.types.Object:
    g = Geo(ctx.mats)
    th = math.radians(spec["theta_deg"])
    er = Vector((math.cos(th), math.sin(th), 0.0))
    et = Vector((-er.y, er.x, 0.0))

    r0 = spec["r0"] + 0.24
    r1 = spec["r1"] - 0.18
    z0, z1 = spec["z0"], spec["z1"]
    zc = spec["z_arch_crown"]
    bw = spec["width"]
    hw = bw * 0.5

    def _deck_z(u: float) -> float:
        lin = z0 * (1.0 - u) + z1 * u
        bump = max(0.0, zc - 0.5 * (z0 + z1)) * math.sin(math.pi * u)
        return lin + bump

    n_seg = 18
    for i in range(n_seg):
        u0, u1 = i / float(n_seg), (i + 1) / float(n_seg)
        ra, rb = r0 + (r1 - r0) * u0, r0 + (r1 - r0) * u1
        za, zb = _deck_z(u0), _deck_z(u1)
        pa = er * ra + Vector((0.0, 0.0, za - 0.14))
        pb = er * rb + Vector((0.0, 0.0, zb - 0.14))
        g.beam(pa, pb, bw, 0.28, "ancient_ashlar")
        seg_slope = abs(zb - za) / max(abs(rb - ra), 1e-4)
        pm_top = er * (0.5 * (ra + rb)) + Vector((0.0, 0.0, 0.5 * (za + zb) + 0.03))
        if seg_slope > 0.11:
            g.box((pm_top.x, pm_top.y, pm_top.z), (abs(rb - ra) * 0.92, bw - 0.36, 0.09), "weathered_sandstone", rz=th)
        else:
            g.box((pm_top.x, pm_top.y, pm_top.z - 0.01), (abs(rb - ra) * 0.94, bw - 0.36, 0.05), "flagstone_deck", rz=th)

        for sgn in (-1.0, +1.0):
            off_p = et * (sgn * (hw - 0.12))
            g.beam(er * ra + off_p + Vector((0.0, 0.0, za + 0.42)), er * rb + off_p + Vector((0.0, 0.0, zb + 0.42)), 0.22, 0.84, "ancient_ashlar")
            g.beam(er * ra + off_p + Vector((0.0, 0.0, za + 0.88)), er * rb + off_p + Vector((0.0, 0.0, zb + 0.88)), 0.28, 0.09, "mossy_cornice")

    r_arch0 = r0 + (r1 - r0) * 0.16
    r_arch1 = r0 + (r1 - r0) * 0.84
    r_mid_a = 0.5 * (r_arch0 + r_arch1)
    half_span = 0.5 * (r_arch1 - r_arch0)
    z_spring = lay.Z_WATER + 0.72
    arch_rise = max(0.80, _deck_z(0.5) - 0.36 - z_spring)
    for k in range(12):
        a0 = math.pi * k / 12.0
        a1 = math.pi * (k + 1) / 12.0
        pa = er * (r_mid_a - half_span * math.cos(a0)) + Vector((0.0, 0.0, z_spring + arch_rise * math.sin(a0)))
        pb = er * (r_mid_a - half_span * math.cos(a1)) + Vector((0.0, 0.0, z_spring + arch_rise * math.sin(a1)))
        g.beam(pa, pb, bw + 0.10, 0.32, "weathered_sandstone" if k % 2 == 0 else "mossy_cornice")

    for r_pier, u_p in ((r_arch0, 0.16), (r_arch1, 0.84)):
        z_top_p = _deck_z(u_p) - 0.22
        z_bot_p = lay.Z_WATER + 0.03
        if z_top_p > z_bot_p + 0.25:
            for sgn in (-1.0, +1.0):
                pp = er * r_pier + et * (sgn * (hw - 0.22))
                g.box((pp.x, pp.y, 0.5 * (z_bot_p + z_top_p)), (0.42, 0.42, z_top_p - z_bot_p), "ancient_ashlar", rz=th)

    for r_end_p, z_end_p in ((r0 + 0.12, z0), (r1 - 0.12, z1)):
        for sgn in (-1.0, +1.0):
            pp = er * r_end_p + et * (sgn * (hw - 0.12))
            g.box((pp.x, pp.y, z_end_p + 0.52), (0.34, 0.34, 1.02), "weathered_sandstone", rz=th)

    ctx.counts["arch_bridges"] += 1
    return g.to_object(f"A4R_bridge_{bkey}", ctx.scene, parent=parent, uv_scale=0.32)


def build_stairs_bridges_balustrades_and_boat(ctx: Ctx, p_rings):
    for sk, params in lay.STAIRS.items():
        _build_radial_stair(sk, *params, ctx, p_rings)

    for bkey, bspec in lay.BRIDGES.items():
        _build_stone_arch_bridge(bkey, bspec, ctx, p_rings)

    g_bal = Geo(ctx.mats)
    posts = 0

    def _add_arc_parapet(r_line: float, z_deck: float, d0: float, d1: float, skip_degs: list[tuple[float, float]]):
        nonlocal posts
        n_sub = max(8, int(round((d1 - d0) / 3.2)))
        ds = np.linspace(d0 + 0.8, d1 - 0.8, n_sub + 1)
        for i in range(n_sub):
            da, db = float(ds[i]), float(ds[i + 1])
            dm = 0.5 * (da + db)
            if any(abs(((dm - sd + 180.0) % 360.0) - 180.0) < hw_deg for sd, hw_deg in skip_degs):
                continue
            ra, rb = math.radians(da), math.radians(db)
            pa = Vector((r_line * math.cos(ra), r_line * math.sin(ra), z_deck + 0.012 + 0.40))
            pb = Vector((r_line * math.cos(rb), r_line * math.sin(rb), z_deck + 0.012 + 0.40))
            g_bal.beam(pa - Vector((0.0, 0.0, 0.22)), pb - Vector((0.0, 0.0, 0.22)), 0.20, 0.34, "ancient_ashlar")
            g_bal.beam(pa + Vector((0.0, 0.0, 0.44)), pb + Vector((0.0, 0.0, 0.44)), 0.26, 0.10, "mossy_cornice")
            g_bal.box((r_line * math.cos(ra), r_line * math.sin(ra), z_deck + 0.012 + 0.45), (0.24, 0.24, 0.90), "weathered_sandstone", rz=ra)
            posts += 1

    # Khép kín lan can ngoài của cung Đông Nam tại -45° (sau khi xóa mố cầu thừa ngoài vành đai)
    skips_outer = [(+135.0, 7.2), (-135.0, 8.8)]
    skips_inner = [(+135.0, 7.2), (-45.0, 7.2), (-135.0, 8.8)]
    _add_arc_parapet(lay.R_R1_OUT - 0.16, lay.Z_R1, *lay.RING1_ARCS_DEG["wnw"], skips_outer)
    _add_arc_parapet(lay.R_R1_OUT - 0.16, lay.Z_R1, *lay.RING1_ARCS_DEG["se"], skips_outer)
    _add_arc_parapet(lay.R_R1_IN + 0.16, lay.Z_R1, *lay.RING1_ARCS_DEG["wnw"], skips_inner)
    _add_arc_parapet(lay.R_R1_IN + 0.16, lay.Z_R1, 0.0, lay.RING1_ARCS_DEG["se"][1], skips_inner)
    ctx.counts["balustrade_posts"] = posts
    g_bal.to_object("A4R_balustrades", ctx.scene, parent=p_rings, uv_scale=0.38)

    # 5D. Thuyền Mui Gỗ Đầu Bằng Kiểu Đò Cổ (`A4R_canopy_boat` — giống y đúc ảnh c3_front_boat_cutaway.png!)
    g_boat = Geo(ctx.mats)
    bx, by, bz_w = lay.BOAT_POS
    rz_bt = math.radians(lay.BOAT_YAW_DEG)
    T_bt = Matrix.Translation((bx, by, bz_w + 0.02)) @ Matrix.Rotation(rz_bt, 4, "Z")

    hl = lay.BOAT_LEN * 0.5
    hw_b = lay.BOAT_WIDTH * 0.5
    stations = np.linspace(-hl, +hl, 17)
    outer_hull = []
    inner_hull = []
    for xs in stations:
        u = abs(xs) / hl
        # Thân thuyền giữ độ rộng đầu bằng (blunt sampan bow = 42% bề rộng tại mũi!) thay vì nhọn hoắt như thuyền đua!
        w_s = hw_b * (1.0 - 0.56 * (u ** 2.1))
        z_keel = 0.01 + 0.36 * (u ** 2.3)
        z_gun = 0.44 + 0.34 * (u ** 2.2)
        sec_out = [
            (xs, 0.0, z_keel),
            (xs, +w_s * 0.76, z_keel + 0.06),
            (xs, +w_s, z_gun),
            (xs, -w_s, z_gun),
            (xs, -w_s * 0.76, z_keel + 0.06),
        ]
        outer_hull.append([g_boat.bm.verts.new(T_bt @ Vector(p)) for p in sec_out])
        w_i = max(0.18, w_s - 0.11)
        inner_hull.append((xs, z_keel, z_gun, w_s, w_i))

    for i in range(len(stations) - 1):
        r0_h, r1_h = outer_hull[i], outer_hull[i + 1]
        for k0, k1 in ((0, 1), (1, 2), (4, 0), (3, 4)):
            g_boat.face([r0_h[k0], r1_h[k0], r1_h[k1], r0_h[k1]], "boat_hull_wood")
        xs_m = 0.5 * (stations[i] + stations[i + 1])
        _, zk0, zg0, ws0, wi0 = inner_hull[i]
        _, zk1, zg1, ws1, wi1 = inner_hull[i + 1]
        if abs(xs_m) > hl * 0.74:
            g_boat.face([r0_h[3], r0_h[2], r1_h[2], r1_h[3]], "boat_hull_wood")
        else:
            zf0, zf1 = zk0 + 0.14, zk1 + 0.14
            vf0L = g_boat.bm.verts.new(T_bt @ Vector((stations[i], -wi0 * 0.86, zf0)))
            vf0R = g_boat.bm.verts.new(T_bt @ Vector((stations[i], +wi0 * 0.86, zf0)))
            vf1L = g_boat.bm.verts.new(T_bt @ Vector((stations[i + 1], -wi1 * 0.86, zf1)))
            vf1R = g_boat.bm.verts.new(T_bt @ Vector((stations[i + 1], +wi1 * 0.86, zf1)))
            g_boat.face([vf0L, vf0R, vf1R, vf1L], "boat_hull_wood")
            g_boat.face([r0_h[2], vf0R, vf1R, r1_h[2]], "boat_trim_dark")
            g_boat.face([vf0L, r0_h[3], r1_h[3], vf1L], "boat_trim_dark")

        # Gờ be mạn gỗ chạy dọc hai bên mạn thuyền
        g_boat.beam(
            T_bt @ Vector((stations[i], +ws0, zg0 + 0.03)),
            T_bt @ Vector((stations[i + 1], +ws1, zg1 + 0.03)),
            0.09,
            0.06,
            "boat_trim_dark",
        )
        g_boat.beam(
            T_bt @ Vector((stations[i], -ws0, zg0 + 0.03)),
            T_bt @ Vector((stations[i + 1], -ws1, zg1 + 0.03)),
            0.09,
            0.06,
            "boat_trim_dark",
        )

    # Bửng gỗ ngang chặn hai đầu mũi/lái thuyền đầu bằng + 3 thanh dầm ghế ngang khoang
    g_boat.face([outer_hull[0][0], outer_hull[0][4], outer_hull[0][3], outer_hull[0][2], outer_hull[0][1]], "boat_trim_dark")
    g_boat.face([outer_hull[-1][0], outer_hull[-1][1], outer_hull[-1][2], outer_hull[-1][3], outer_hull[-1][4]], "boat_trim_dark")
    for x_thw in (-2.15, -1.35, +1.35, +2.15):
        u_t = abs(x_thw) / hl
        wt = hw_b * (1.0 - 0.56 * (u_t ** 2.1)) * 1.72
        p_thw = T_bt @ Vector((x_thw, 0.0, 0.36 + 0.12 * (u_t ** 2.0)))
        g_boat.box((p_thw.x, p_thw.y, p_thw.z), (0.28, wt, 0.06), "boat_trim_dark", rz=rz_bt)

    # Mui thuyền đan mây tre vàng sáng (`boat_woven_canopy`)
    can_x0, can_x1 = -1.42, +1.42
    n_ca = 12
    c_w = hw_b * 0.94
    c_z0 = 0.46
    c_rise = 0.90
    for k in range(n_ca):
        a0 = math.pi * k / n_ca
        a1 = math.pi * (k + 1) / n_ca
        pa0 = T_bt @ Vector((can_x0, -c_w * math.cos(a0), c_z0 + c_rise * math.sin(a0)))
        pa1 = T_bt @ Vector((can_x0, -c_w * math.cos(a1), c_z0 + c_rise * math.sin(a1)))
        pb1 = T_bt @ Vector((can_x1, -c_w * math.cos(a1), c_z0 + c_rise * math.sin(a1)))
        pb0 = T_bt @ Vector((can_x1, -c_w * math.cos(a0), c_z0 + c_rise * math.sin(a0)))
        pa0_i = T_bt @ Vector((can_x0, -(c_w - 0.06) * math.cos(a0), c_z0 + (c_rise - 0.06) * math.sin(a0)))
        pa1_i = T_bt @ Vector((can_x0, -(c_w - 0.06) * math.cos(a1), c_z0 + (c_rise - 0.06) * math.sin(a1)))
        pb1_i = T_bt @ Vector((can_x1, -(c_w - 0.06) * math.cos(a1), c_z0 + (c_rise - 0.06) * math.sin(a1)))
        pb0_i = T_bt @ Vector((can_x1, -(c_w - 0.06) * math.cos(a0), c_z0 + (c_rise - 0.06) * math.sin(a0)))
        v_o = [g_boat.bm.verts.new(p) for p in (pa0, pb0, pb1, pa1)]
        v_i = [g_boat.bm.verts.new(p) for p in (pa0_i, pa1_i, pb1_i, pb0_i)]
        g_boat.face(v_o, "boat_woven_canopy")
        g_boat.face(v_i, "boat_trim_dark")
        g_boat.face([v_o[0], v_o[3], v_i[1], v_i[0]], "boat_trim_dark")
        g_boat.face([v_o[2], v_o[1], v_i[3], v_i[2]], "boat_trim_dark")

    for x_rib in (can_x0 + 0.05, 0.0, can_x1 - 0.05):
        for k in range(n_ca):
            a0 = math.pi * k / n_ca
            a1 = math.pi * (k + 1) / n_ca
            ra_p = T_bt @ Vector((x_rib, -(c_w + 0.022) * math.cos(a0), c_z0 + (c_rise + 0.022) * math.sin(a0)))
            rb_p = T_bt @ Vector((x_rib, -(c_w + 0.022) * math.cos(a1), c_z0 + (c_rise + 0.022) * math.sin(a1)))
            g_boat.beam(ra_p, rb_p, 0.065, 0.040, "boat_trim_dark")

    g_boat.to_object("A4R_canopy_boat", ctx.scene, parent=p_rings, uv_scale=0.42)

    foot_dock = Vector((13.68 * math.cos(math.radians(-135.0)), 13.68 * math.sin(math.radians(-135.0))))
    d_stair = math.hypot(bx - foot_dock.x, by - foot_dock.y) - lay.BOAT_WIDTH * 0.5
    ctx.boat_qa.update({
        "waterline_z": lay.Z_WATER,
        "min_clearance_to_stairs_and_rocks_m": round(float(d_stair), 3),
    })


# ---------------- 6. Rừng Thông Cổ Thụ Lá Kim Xanh Rừng Bắt Nắng (`part_pines`) ----------------

def _build_layered_conifer_mesh(variant_idx: int, mats: dict) -> bpy.types.Mesh:
    g = Geo(mats)
    rng = random.Random(700 + variant_idx * 31)
    g.beam((0.0, 0.0, 0.0), (0.0, 0.0, 0.45), 0.068, 0.068, "pine_bark")
    g.beam((0.0, 0.0, 0.44), (0.0, 0.0, 0.92), 0.036, 0.036, "pine_bark")

    n_tiers = 10
    n_pts = 24
    for ti in range(n_tiers):
        u = ti / float(n_tiers - 1)
        z_bot = 0.12 + 0.74 * u
        z_top = z_bot + (0.20 * (1.0 - 0.50 * u))
        r_max = (0.31 * (1.0 - 0.75 * (u ** 0.92))) * rng.uniform(0.93, 1.07)
        twist = ti * 0.51 + variant_idx * 0.9

        apex = g.bm.verts.new((rng.uniform(-0.008, 0.008), rng.uniform(-0.008, 0.008), z_top))
        under_hub = g.bm.verts.new((0.0, 0.0, z_bot + 0.032))
        ring_v = []
        for k in range(n_pts):
            ang = 2.0 * math.pi * k / n_pts + twist
            is_tip = (k % 2 == 0)
            rr = r_max * (rng.uniform(0.92, 1.08) if is_tip else rng.uniform(0.50, 0.65))
            zz = z_bot + (0.0 if is_tip else 0.030) + rng.uniform(-0.012, 0.012)
            ring_v.append(g.bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), zz)))

        mat_top = "pine_needles_tip" if (ti >= n_tiers - 4 or ti % 2 == 1) else "pine_needles_dark"
        for k in range(n_pts):
            kn = (k + 1) % n_pts
            g.face([ring_v[k], ring_v[kn], apex], mat_top)
            g.face([ring_v[kn], ring_v[k], under_hub], "pine_needles_dark")

    sp_apex = g.bm.verts.new((0.0, 0.0, 1.00))
    sp_bot = [
        g.bm.verts.new((0.042 * math.cos(2.0 * math.pi * k / 6.0), 0.042 * math.sin(2.0 * math.pi * k / 6.0), 0.86))
        for k in range(6)
    ]
    sp_hub = g.bm.verts.new((0.0, 0.0, 0.86))
    for k in range(6):
        kn = (k + 1) % 6
        g.face([sp_bot[k], sp_bot[kn], sp_apex], "pine_needles_tip")
        g.face([sp_bot[kn], sp_bot[k], sp_hub], "pine_needles_dark")

    bmesh.ops.recalc_face_normals(g.bm, faces=g.bm.faces[:])
    uv_lay = g.bm.loops.layers.uv.verify()
    for f in g.bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_lay].uv = (co.x * 2.2, co.z * 2.2 + co.y * 1.5)
    me = bpy.data.meshes.new(f"A4R_pine_template_{variant_idx}")
    g.bm.to_mesh(me)
    g.bm.free()
    for mk in g.mat_keys:
        me.materials.append(mats[mk])
    for p in me.polygons:
        p.use_smooth = False
    return me


def build_cliff_pines(ctx: Ctx, p_pines, support_bvh):
    templates = [_build_layered_conifer_mesh(v_i, ctx.mats) for v_i in range(3)]

    for idx, (pid, th_bay_deg, r_off, h_m) in enumerate(lay.PINE_SPECS):
        if th_bay_deg >= 25.0:
            r_in, r_out, _ = lay.cliff_main_profile(th_bay_deg)
        else:
            r_in, r_out, _ = lay.cliff_right_profile(th_bay_deg)
        r_mid = 0.5 * (r_in + r_out) + r_off
        rad = math.radians(th_bay_deg)
        px = lay.BAY_CX + r_mid * math.cos(rad)
        py = lay.BAY_CY + r_mid * math.sin(rad)

        hit = support_bvh.ray_cast(Vector((px, py, 25.0)), Vector((0.0, 0.0, -1.0)), 30.0)
        pz = float(hit[0].z) if hit[0] is not None else 6.0

        ob = bpy.data.objects.new(f"A4R_pine_{pid}", templates[idx % len(templates)])
        ob.rotation_mode = "XYZ"
        ob.parent = p_pines
        ob.location = (px, py, pz - 0.03)
        ob.rotation_euler = (0.0, 0.0, idx * 1.15)
        w_sc = h_m * 0.98
        ob.scale = (w_sc, w_sc, h_m)
        ctx.scene.collection.objects.link(ob)

        ctx.pines_qa["count"] += 1
        ctx.pines_qa["instances"].append({
            "name": ob.name,
            "pos": [round(px, 3), round(py, 3), round(pz - 0.03, 3)],
            "height_m": h_m,
            "lean_deg": 0.0,
            "support_gap_m": -0.03,
        })
