r"""
Bộ hàm dựng Buồng Lõi Laser Cận Cảnh Khu 9 (E8-C `khu9-futuristic-laser-lab` — v2 CMP) —
dùng chung cho:
  1. BẢN THẬT E8-C (`monuments/assemble_khu9_futuristic_laser_lab.py`)
  2. BẢN CƠ KHÍ E8-C (`clockwork/khu9_futuristic_laser_lab_mechanism_parts.py`)
  3. TÁI SỬ DỤNG CHỈ-ĐỌC TRONG E8-B (`khu9-underground-lab`) qua hàm chuẩn:
       `build_laser_console(ctx, parent, scale=1.0, variant="real"|"mech")`

Nguồn: `docs/p_all/wave4_design.md` (mục E8-C, 0,0033 m/px, bàn cong hình hạt đậu 3,20 × 1,90 m, mặt bàn z = 1,00 m, đỉnh bồn z = 2,50 m).
Ground truth 1:1:
  - `concepts/great_houses_locked_3d/concept_house_e8_khu9_futuristic_laser_lab_real_hero.jpg`
  - `concepts/great_houses_locked_3d/concept_house_e8_khu9_futuristic_laser_lab_clockwork_hero.jpg`

Chống spoil nghiêm ngặt (L2, L4 & mục E8-C):
  - Đôi găng tay trên đệm là đạo cụ concept vô danh, tuyệt đối KHÔNG gắn tên nhân vật.
  - Màn hình hiển thị biểu đồ sóng / cột chung chung, tuyệt đối KHÔNG có chữ đọc được.
  - Mọi vật liệu phát sáng (tia laser xanh, màn hình, vòng cổ tay găng) giữ `emissiveStrength <= 0.50`.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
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

PROJECT_DIR = Path(r"E:\Akunarch\projects\khu9-futuristic-laser-lab")
REAL_PARTS_DIR = PROJECT_DIR / "parts"
CW_PARTS_DIR = PROJECT_DIR / "clockwork" / "parts"

# ---------------- Số đo chuẩn của `build_laser_console(..., scale=1.0)` ----------------
CONSOLE_W = 3.20          # x ∈ [-1.60, +1.60] m
CONSOLE_D = 1.90          # y ∈ [-0.95, +0.95] m
CONSOLE_TABLE_Z = 1.00    # mặt bàn cao 1,00 m
CONSOLE_H = 2.50          # đỉnh nắp bồn trụ kính z = 2,50 m

TANK_CX, TANK_CY = -1.00, -0.02
TANK_R = 0.44             # Ø 0,88 m

# Ống kính bán trụ nằm ngang: bắt đầu từ trong lòng trụ kính đứng, chạy chéo mượt theo sống bàn và khớp kín vào cổ hộp màn hình cong
FRONT_MOUTH_XY = (-0.96, -0.53)
TUBE_P0 = Vector((-0.88, 0.02, 1.03))
TUBE_P1 = Vector((0.25, 0.47, 1.03))
TUBE_HALF_W = 0.25        # Rộng 0,50 m, vòm bán trụ cao từ z = 1,03 -> 1,54 m

GLOVE_PAD_XY = (0.95, -0.27)
HEADPHONE_XY = (-0.55, -0.52)
ORRERY_XY = (-0.46, -0.52)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    is_clockwork: bool = False


# ---------------- Sinh texture thuần đồ hoạ (0 chữ) & Vật liệu PBR Quang Học ----------------

def _save_rgba_png(out_path: Path, img_arr: np.ndarray) -> Path:
    """Luôn ghi đè PNG mới ra đĩa để tránh đọc nhầm ảnh tạm cũ."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    h, w, _ = img_arr.shape
    old = bpy.data.images.get(out_path.name)
    if old is not None:
        bpy.data.images.remove(old)
    bl_img = bpy.data.images.new(out_path.name, width=w, height=h, alpha=True)
    bl_img.pixels.foreach_set(np.clip(img_arr, 0.0, 1.0).ravel())
    bl_img.filepath_raw = str(out_path)
    bl_img.file_format = "PNG"
    bl_img.save()
    bpy.data.images.remove(bl_img)
    return out_path


def _write_optical_glass_png(out_path: Path) -> Path:
    """Texture kính quang học 128×128 mịn sạch (0 vân gạch/ô vuông), sắc xanh băng nhạt."""
    w, h = 128, 128
    arr = np.zeros((h, w, 4), dtype=np.float32)
    xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    sheen = 0.06 * np.exp(-((xs - 0.32) / 0.18) ** 2) + 0.04 * (1.0 - np.abs(2.0 * ys - 1.0))
    arr[:, :, 0] = np.clip(0.72 + sheen, 0.0, 1.0)
    arr[:, :, 1] = np.clip(0.92 + 0.6 * sheen, 0.0, 1.0)
    arr[:, :, 2] = np.clip(0.98 + 0.3 * sheen, 0.0, 1.0)
    arr[:, :, 3] = 0.16
    return _save_rgba_png(out_path, arr)


def _write_procedural_screen_png(out_path: Path, mode: str) -> Path:
    """Vẽ ảnh PNG 512×256 thuần biểu đồ sóng / cột bản rộng (0 chữ viết)."""
    w, h = 512, 256
    img_arr = np.zeros((h, w, 4), dtype=np.float32)
    img_arr[:, :, 3] = 1.0

    xs = np.linspace(0.0, 1.0, w, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]

    if mode == "cyan_wave":
        # Nền xanh đen sâu + lưới mảnh + phổ sóng đôi xanh băng rực nét
        img_arr[:, :, 0] = 0.02
        img_arr[:, :, 1] = 0.08
        img_arr[:, :, 2] = 0.13
        grid = ((np.arange(w)[None, :] % 32 == 0) | (np.arange(h)[:, None] % 32 == 0)).astype(np.float32)
        img_arr[:, :, 1] += 0.07 * grid
        img_arr[:, :, 2] += 0.11 * grid

        env = (
            0.78 * np.exp(-((xs - 0.28) / 0.052) ** 2)
            + 0.88 * np.exp(-((xs - 0.45) / 0.044) ** 2)
            + 0.64 * np.exp(-((xs - 0.72) / 0.060) ** 2)
            + 0.16
        )
        ripple = 0.5 + 0.5 * np.sin(xs * 96.0) * np.cos(xs * 35.0)
        wave_h = np.clip(0.14 + env * (0.38 + 0.54 * ripple), 0.14, 0.90)[None, :]
        fill = (ys >= 0.12) & (ys <= wave_h)
        crest = np.abs(ys - wave_h) < 0.024
        img_arr[:, :, 0] = np.where(fill, 0.10, img_arr[:, :, 0])
        img_arr[:, :, 1] = np.where(fill, 0.68, img_arr[:, :, 1])
        img_arr[:, :, 2] = np.where(fill, 0.94, img_arr[:, :, 2])
        img_arr[:, :, 0] = np.where(crest, 0.58, img_arr[:, :, 0])
        img_arr[:, :, 1] = np.where(crest, 0.97, img_arr[:, :, 1])
        img_arr[:, :, 2] = np.where(crest, 1.00, img_arr[:, :, 2])
        # Thanh chỉ báo đồ họa góc trên-phải (thuần vạch ngang, 0 chữ)
        hdr = (xs[None, :] >= 0.68) & (xs[None, :] <= 0.93) & ((ys >= 0.84) & (ys <= 0.87) | (ys >= 0.78) & (ys <= 0.80))
        img_arr[:, :, 1] = np.where(hdr, 0.86, img_arr[:, :, 1])
        img_arr[:, :, 2] = np.where(hdr, 0.98, img_arr[:, :, 2])
        border = 4
        for ch_i, val in enumerate((0.20, 0.86, 1.00)):
            img_arr[:border, :, ch_i] = val
            img_arr[-border:, :, ch_i] = val
            img_arr[:, :border, ch_i] = val
            img_arr[:, -border:, ch_i] = val

    elif mode == "amber_bars":
        # Nền đồng tối ấm + lưới ngang mảnh + 11 cột bar-chart vàng hổ phách BẢN RỘNG sáng rõ đúng Concept!
        img_arr[:, :, 0] = 0.07
        img_arr[:, :, 1] = 0.045
        img_arr[:, :, 2] = 0.012
        h_grid = (np.arange(h)[:, None] % 28 == 0).astype(np.float32)
        img_arr[:, :, 0] += 0.14 * h_grid
        img_arr[:, :, 1] += 0.09 * h_grid
        img_arr[:, :, 2] += 0.02 * h_grid

        heights = [0.38, 0.46, 0.34, 0.80, 0.52, 0.60, 0.45, 0.38, 0.52, 0.84, 0.48]
        n_bars = len(heights)
        y_base = int(0.11 * h)
        # Vạch đế sáng ngang dưới chân biểu đồ cột
        img_arr[y_base - 3 : y_base + 2, int(0.05 * w) : int(0.95 * w), 0] = 0.98
        img_arr[y_base - 3 : y_base + 2, int(0.05 * w) : int(0.95 * w), 1] = 0.68
        img_arr[y_base - 3 : y_base + 2, int(0.05 * w) : int(0.95 * w), 2] = 0.14

        for bi, bh in enumerate(heights):
            slot_w = 0.88 / n_bars
            u0 = 0.06 + bi * slot_w
            u1 = u0 + slot_w * 0.78  # Cột bản rộng chiếm 78% khe!
            x0, x1 = int(u0 * w), int(u1 * w)
            y1 = int((0.12 + 0.74 * bh) * h)
            # Thân cột vàng hổ phách đặc có khía đốt LED nhẹ (88% sáng, 12% khe mờ ấm)
            rows = np.arange(y_base, y1)
            bright_seg = (rows % 14) != 0
            for ri_local, r_idx in enumerate(rows):
                if bright_seg[ri_local]:
                    img_arr[r_idx, x0:x1, 0] = 1.00
                    img_arr[r_idx, x0:x1, 1] = 0.72
                    img_arr[r_idx, x0:x1, 2] = 0.14
                else:
                    img_arr[r_idx, x0:x1, 0] = 0.55
                    img_arr[r_idx, x0:x1, 1] = 0.34
                    img_arr[r_idx, x0:x1, 2] = 0.06
            # Đỉnh cột sáng vàng kim nổi bật
            img_arr[max(y_base, y1 - 6) : y1, x0:x1, 0] = 1.00
            img_arr[max(y_base, y1 - 6) : y1, x0:x1, 1] = 0.90
            img_arr[max(y_base, y1 - 6) : y1, x0:x1, 2] = 0.42

        # Vạch tiêu đề đồ họa góc trên-trái (0 chữ)
        hdr_a = (xs[None, :] >= 0.06) & (xs[None, :] <= 0.34) & ((ys >= 0.86) & (ys <= 0.89) | (ys >= 0.80) & (ys <= 0.82))
        img_arr[:, :, 0] = np.where(hdr_a, 0.96, img_arr[:, :, 0])
        img_arr[:, :, 1] = np.where(hdr_a, 0.68, img_arr[:, :, 1])
        img_arr[:, :, 2] = np.where(hdr_a, 0.18, img_arr[:, :, 2])
        border = 4
        for ch_i, val in enumerate((0.98, 0.68, 0.16)):
            img_arr[:border, :, ch_i] = val
            img_arr[-border:, :, ch_i] = val
            img_arr[:, :border, ch_i] = val
            img_arr[:, -border:, ch_i] = val

    else:  # holo_wave — tấm kính hologram không viền khung đặc
        img_arr[:, :, 0] = 0.14
        img_arr[:, :, 1] = 0.68
        img_arr[:, :, 2] = 0.88
        img_arr[:, :, 3] = 0.22
        # Đường mảnh chân đế & lưới chấm mờ
        base_line = (ys >= 0.11) & (ys <= 0.13) & (xs[None, :] >= 0.05) & (xs[None, :] <= 0.95)
        top_tick = (ys >= 0.92) & (ys <= 0.935) & (xs[None, :] >= 0.62) & (xs[None, :] <= 0.92)
        img_arr[:, :, 0] = np.where(base_line | top_tick, 0.52, img_arr[:, :, 0])
        img_arr[:, :, 1] = np.where(base_line | top_tick, 0.96, img_arr[:, :, 1])
        img_arr[:, :, 2] = np.where(base_line | top_tick, 1.00, img_arr[:, :, 2])
        img_arr[:, :, 3] = np.where(base_line | top_tick, 0.78, img_arr[:, :, 3])

    return _save_rgba_png(out_path, img_arr)


def _build_optical_glass_material(
    name: str, png_path: Path, alpha: float = 0.15, roughness: float = 0.05, emit_strength: float = 0.06,
) -> bpy.types.Material:
    """Kính quang học trong suốt thật sự (`alphaMode = BLEND`, `Alpha` vô hướng nên giữ nguyên độ trong suốt cả khi nén JPEG)."""
    old = bpy.data.materials.get(name)
    if old is not None:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(png_path), check_existing=True)

    bsdf.inputs["Metallic"].default_value = 0.02
    bsdf.inputs["Roughness"].default_value = roughness
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.48
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.88
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.32, 0.88, 1.00, 1.0)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = min(0.50, emit_strength)

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_screen_material(
    name: str, png_path: Path, emit_strength: float = 0.48, roughness: float = 0.20, alpha: float | None = None,
) -> bpy.types.Material:
    old = bpy.data.materials.get(name)
    if old is not None:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    if alpha is not None:
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(png_path), check_existing=True)
    bsdf.inputs["Metallic"].default_value = 0.06
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Emission Strength"].default_value = min(0.50, emit_strength)
    if alpha is not None and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_textured_emissive_mat(
    name: str, slug: str, base_rgb: tuple[float, float, float], emit_rgb: tuple[float, float, float],
    emit_strength: float = 0.48, metallic: float = 0.12, rough_scale: float = 0.24, alpha: float | None = None,
) -> bpy.types.Material:
    mat = kit.build_polyhaven_gltf_material(
        name, slug, base_override_linear=base_rgb, metallic=metallic, rough_scale=rough_scale, contrast=0.82,
    )
    if alpha is not None:
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
            n.inputs["Emission Strength"].default_value = min(0.50, float(emit_strength))
            if alpha is not None and "Alpha" in n.inputs:
                n.inputs["Alpha"].default_value = alpha
            break
    return mat


def build_materials(variant: str = "real") -> dict:
    """Bộ vật liệu PBR v2 cho cả `variant='real'` và `variant='mech'` (100% có baseColorTexture, emission <= 0.50)."""
    ph = kit.build_polyhaven_gltf_material
    baked_dir = Path(getattr(kit, "BAKED_DIR", Path(r"E:\Akunarch\_archive\p_all\scratch")))
    p_glass = _write_optical_glass_png(baked_dir / "kl_optical_glass_v2.png")
    p_cyan = _write_procedural_screen_png(baked_dir / "kl_screen_cyan_wave_v2.png", "cyan_wave")
    p_amber = _write_procedural_screen_png(baked_dir / "kl_screen_amber_bars_v2.png", "amber_bars")
    p_holo = _write_procedural_screen_png(baked_dir / "kl_screen_holo_wave_v2.png", "holo_wave")

    is_mech = (variant == "mech")
    tag = "mech" if is_mech else "real"

    # Vỏ bàn & mặt bàn gunmetal xám than sáng rõ cạnh vát (sRGB ~ 0.18–0.23, không bị đen kịt dưới đèn studio)
    hull_dark = (
        ph(f"KL_{tag}_riveted_gunmetal", "metal_plate_02", base_override_linear=(0.18, 0.20, 0.23), metallic=0.64, rough_scale=0.42, contrast=1.22)
        if is_mech else
        ph(f"KL_{tag}_gunmetal_body", "metal_plate_02", base_override_linear=(0.19, 0.21, 0.25), metallic=0.58, rough_scale=0.40, contrast=1.18)
    )
    hull_recess = ph(f"KL_{tag}_dark_recess", "metal_plate_02", base_override_linear=(0.08, 0.09, 0.11), metallic=0.62, rough_scale=0.48, contrast=1.15)
    hull_trim = (
        ph(f"KL_{tag}_brass_trim", "metal_plate_02", base_override_linear=(0.86, 0.63, 0.23), metallic=0.72, rough_scale=0.30, contrast=1.20)
        if is_mech else
        ph(f"KL_{tag}_slate_bevel", "metal_plate_02", base_override_linear=(0.31, 0.34, 0.39), metallic=0.68, rough_scale=0.34, contrast=1.16)
    )
    deck_silver = (
        ph(f"KL_{tag}_brass_mixer", "metal_plate_02", base_override_linear=(0.84, 0.61, 0.22), metallic=0.72, rough_scale=0.30, contrast=1.18)
        if is_mech else
        ph(f"KL_{tag}_brushed_aluminum", "metal_plate_02", base_override_linear=(0.68, 0.71, 0.76), metallic=0.76, rough_scale=0.28, contrast=1.12)
    )
    brass = ph(f"KL_{tag}_brass_gold", "metal_plate_02", base_override_linear=(0.86, 0.64, 0.24), metallic=0.72, rough_scale=0.30, contrast=1.20)
    bronze = ph(f"KL_{tag}_aged_bronze", "rusty_metal_04", base_override_linear=(0.52, 0.37, 0.16), metallic=0.72, rough_scale=0.38, contrast=1.20)
    glass_chamber = _build_optical_glass_material(f"KL_{tag}_optical_glass", p_glass, alpha=0.15, roughness=0.05, emit_strength=0.06)

    laser_cyan = _build_textured_emissive_mat(
        f"KL_{tag}_laser_cyan", "metal_plate_02",
        base_rgb=(0.48, 0.96, 1.00), emit_rgb=(0.30, 0.94, 1.00), emit_strength=0.50, metallic=0.04, rough_scale=0.14,
    )
    holo_bar = _build_textured_emissive_mat(
        f"KL_{tag}_holo_bar_cyan", "metal_plate_02",
        base_rgb=(0.45, 0.95, 1.00), emit_rgb=(0.28, 0.92, 1.00), emit_strength=0.48, metallic=0.04, rough_scale=0.16, alpha=0.84,
    )
    amber_glow = _build_textured_emissive_mat(
        f"KL_{tag}_amber_glow", "metal_plate_02",
        base_rgb=(0.98, 0.68, 0.18), emit_rgb=(1.00, 0.66, 0.15), emit_strength=0.46, metallic=0.16, rough_scale=0.24,
    )
    ruby_lens = _build_textured_emissive_mat(
        f"KL_{tag}_ruby_lens", "metal_plate_02",
        base_rgb=(0.76, 0.12, 0.28), emit_rgb=(0.85, 0.16, 0.34), emit_strength=0.38, metallic=0.18, rough_scale=0.18,
    )
    glove_red = ph(f"KL_{tag}_glove_crimson", "painted_plaster_wall", base_override_linear=(0.48, 0.08, 0.07), metallic=0.28, rough_scale=0.46)
    glove_black = ph(f"KL_{tag}_glove_carbon", "metal_plate_02", base_override_linear=(0.12, 0.13, 0.15), metallic=0.38, rough_scale=0.48)
    headphone_orange = ph(f"KL_{tag}_headphone_orange", "painted_plaster_wall", base_override_linear=(0.86, 0.30, 0.04), metallic=0.10, rough_scale=0.48)
    gauge_dial = _build_textured_emissive_mat(
        f"KL_{tag}_gauge_ivory", "painted_plaster_wall",
        base_rgb=(0.92, 0.88, 0.76), emit_rgb=(0.92, 0.86, 0.72), emit_strength=0.12, metallic=0.04, rough_scale=0.42,
    )

    return {
        "kl_hull": hull_dark,
        "kl_recess": hull_recess,
        "kl_trim": hull_trim,
        "kl_deck": deck_silver,
        "kl_brass": brass,
        "kl_bronze": bronze,
        "kl_glass": glass_chamber,
        "kl_laser": laser_cyan,
        "kl_holo_bar": holo_bar,
        "kl_amber": amber_glow,
        "kl_ruby": ruby_lens,
        "kl_glove_red": glove_red,
        "kl_glove_black": glove_black,
        "kl_orange": headphone_orange,
        "kl_gauge_dial": gauge_dial,
        "kl_screen_cyan": _build_screen_material(f"KL_{tag}_mat_screen_cyan", p_cyan, emit_strength=0.49),
        "kl_screen_amber": _build_screen_material(f"KL_{tag}_mat_screen_amber", p_amber, emit_strength=0.49),
        "kl_screen_holo": _build_screen_material(f"KL_{tag}_mat_screen_holo", p_holo, emit_strength=0.36, roughness=0.12, alpha=0.22),
    }


def _ensure_kl_ctx(ctx_or_scene, variant: str) -> Ctx:
    scene = getattr(ctx_or_scene, "scene", None) or bpy.context.scene
    mats_in = getattr(ctx_or_scene, "mats", None)
    if isinstance(mats_in, dict) and "kl_hull" in mats_in and "kl_recess" in mats_in and "kl_holo_bar" in mats_in:
        return Ctx(scene=scene, mats=mats_in, is_clockwork=(variant == "mech"))
    merged = dict(mats_in) if isinstance(mats_in, dict) else {}
    merged.update(build_materials(variant=variant))
    return Ctx(scene=scene, mats=merged, is_clockwork=(variant == "mech"))


# ---------------- Tiện ích hình học cơ bản ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
    e.rotation_mode = "XYZ"
    if parent is not None:
        e.parent = parent
    return e


def _finish(ctx: Ctx, bm, name, mat_key: str, parent, uv_scale=0.65, smooth=False, location=(0, 0, 0), rotation=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = bool(smooth)
    obj = bpy.data.objects.new(name, mesh)
    obj.rotation_mode = "XYZ"
    obj.location = location
    obj.rotation_euler = rotation
    ctx.scene.collection.objects.link(obj)
    kit.apply_box_uv_and_mat(obj, ctx.mats[mat_key], uv_scale=uv_scale)
    if parent is not None:
        obj.parent = parent
    return obj


def box(ctx: Ctx, name: str, center, size, mat_key: str, parent, rot=(0, 0, 0), bevel=0.008, uv=0.65):
    obj = kit.add_beveled_box(ctx.scene, name, center, size, ctx.mats[mat_key], parent, rot_xyz=rot, bevel=bevel, uv_scale=uv)
    obj.rotation_mode = "XYZ"
    return obj


def prism(ctx: Ctx, name: str, sides: int, r_out: float, z0: float, z1: float, mat_key: str, parent,
          r_in: float = 0.0, r_top: float | None = None, rot: float = 0.0, bevel: float = 0.006, uv: float = 0.65):
    obj = kit.add_prism_ring(
        ctx.scene, name, r_out, r_in, z0, z1, sides=sides, bevel=bevel, rot_offset=rot,
        r_outer_top=r_top, r_inner_top=None if r_top is None else (r_in if r_in > 0 else 0.0),
    )
    obj.rotation_mode = "XYZ"
    kit.apply_box_uv_and_mat(obj, ctx.mats[mat_key], uv_scale=uv)
    if parent is not None:
        obj.parent = parent
    return obj


def lathe(ctx: Ctx, name: str, profile: list[tuple[float, float]], mat_key: str, parent,
          segments: int = 32, location=(0, 0, 0), rotation=(0, 0, 0), uv: float = 0.80, smooth: bool = True):
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([
                bm.verts.new((r * math.cos(2 * math.pi * k / segments), r * math.sin(2 * math.pi * k / segments), z))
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
    return _finish(ctx, bm, name, mat_key, parent, uv_scale=uv, smooth=smooth, location=location, rotation=rotation)


def rod_between(ctx: Ctx, name: str, p0: Vector, p1: Vector, radius: float, mat_key: str, parent, segments: int = 12):
    """Dựng ống trụ thẳng nối từ `p0` tới `p1` (dùng cho tia laser xanh & thanh truyền cơ khí)."""
    diff = p1 - p0
    length = max(diff.length, 1e-4)
    mid = 0.5 * (p0 + p1)
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(diff.normalized())
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=length)
    ob = _finish(ctx, bm, name, mat_key, parent, uv_scale=1.2, smooth=True, location=tuple(mid))
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = q.to_euler("XYZ")
    return ob


def _build_swept_semi_arch(
    ctx: Ctx, name: str, p0: Vector, p1: Vector, r_out: float, r_in: float,
    z_floor: float, z_spring: float, mat_key: str, parent: bpy.types.Object,
    n_arc: int = 20, cap_ends: bool = False, smooth: bool = True,
) -> bpy.types.Object:
    """Dựng vòm bán trụ rỗng hai lớp kính/kim loại chạy dọc đoạn thẳng từ `p0` tới `p1`."""
    d_xy = Vector((p1.x - p0.x, p1.y - p0.y, 0.0))
    u = d_xy.normalized()
    v_perp = Vector((-u.y, u.x, 0.0))

    def _section_pts(pt: Vector, rad: float, z_bot: float) -> list[Vector]:
        pts = [Vector((pt.x - rad * v_perp.x, pt.y - rad * v_perp.y, z_bot))]
        for k in range(n_arc + 1):
            th = math.pi * (1.0 - k / n_arc)  # pi (trái) -> 0 (phải)
            lx = rad * math.cos(th)
            lz = z_spring + rad * math.sin(th)
            pts.append(Vector((pt.x + lx * v_perp.x, pt.y + lx * v_perp.y, lz)))
        pts.append(Vector((pt.x + rad * v_perp.x, pt.y + rad * v_perp.y, z_bot)))
        return pts

    bm = bmesh.new()
    outer0 = [bm.verts.new(tuple(q)) for q in _section_pts(p0, r_out, z_floor)]
    outer1 = [bm.verts.new(tuple(q)) for q in _section_pts(p1, r_out, z_floor)]
    inner0 = [bm.verts.new(tuple(q)) for q in _section_pts(p0, r_in, z_floor)]
    inner1 = [bm.verts.new(tuple(q)) for q in _section_pts(p1, r_in, z_floor)]
    m = len(outer0)

    for k in range(m - 1):
        bm.faces.new([outer0[k], outer1[k], outer1[k + 1], outer0[k + 1]])
        bm.faces.new([inner0[k + 1], inner1[k + 1], inner1[k], inner0[k]])
    # Hai mép đáy trái & phải
    bm.faces.new([inner0[0], inner1[0], outer1[0], outer0[0]])
    bm.faces.new([outer0[-1], outer1[-1], inner1[-1], inner0[-1]])

    if cap_ends:
        for k in range(m - 1):
            bm.faces.new([inner0[k], outer0[k], outer0[k + 1], inner0[k + 1]])
            bm.faces.new([outer1[k], inner1[k], inner1[k + 1], outer1[k + 1]])

    return _finish(ctx, bm, name, mat_key, parent, uv_scale=0.75, smooth=smooth)


# ---------------- Nạp TRELLIS.2 (.glb) + Tinh chỉnh PBR cho Găng tay & Tai nghe ----------------

def _drop_small_islands(me: bpy.types.Mesh, frac: float):
    bm = bmesh.new()
    bm.from_mesh(me)
    seen, islands = set(), []
    for f in bm.faces:
        if f in seen:
            continue
        stack, isl = [f], []
        seen.add(f)
        while stack:
            cur = stack.pop()
            isl.append(cur)
            for e in cur.edges:
                for nb in e.link_faces:
                    if nb not in seen:
                        seen.add(nb)
                        stack.append(nb)
        vs = {v for fc in isl for v in fc.verts}
        lo = Vector((min(v.co.x for v in vs), min(v.co.y for v in vs), min(v.co.z for v in vs)))
        hi = Vector((max(v.co.x for v in vs), max(v.co.y for v in vs), max(v.co.z for v in vs)))
        islands.append(((hi - lo).length, isl))
    if islands:
        big = max(d for d, _ in islands)
        dead = [f for d, isl in islands if d < frac * big for f in isl]
        if dead:
            bmesh.ops.delete(bm, geom=dead, context="FACES")
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me)
    bm.free()


def _soften_sculpt_metallic(ob: bpy.types.Object, metallic_cap: float = 0.28):
    """Giảm hệ số metallic quá cao của TRELLIS để nhựa cam / giáp đỏ-đen giữ sắc độ tươi rõ dưới đèn studio tối."""
    for mat in ob.data.materials:
        if mat is None or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        met_in = bsdf.inputs.get("Metallic")
        if met_in is not None:
            for lk in list(met_in.links):
                nt.links.remove(lk)
            met_in.default_value = metallic_cap
        rough_in = bsdf.inputs.get("Roughness")
        if rough_in is not None and not rough_in.links:
            rough_in.default_value = 0.44


def find_sculpt_path(ctx: Ctx, stems: tuple[str, ...]) -> Path | None:
    dirs = (CW_PARTS_DIR, REAL_PARTS_DIR) if ctx.is_clockwork else (REAL_PARTS_DIR, CW_PARTS_DIR)
    for d in dirs:
        if not d.is_dir():
            continue
        for st in stems:
            exact = d / f"{st}.glb"
            if exact.is_file():
                return exact
        for p in sorted(d.glob("*.glb")):
            low = p.stem.lower()
            if any(st.lower() in low for st in stems):
                return p
    return None


def import_sculpt(
    ctx: Ctx, path: Path, name: str, max_tris: int = 24000,
    height: float | None = None, width: float | None = None, depth: float | None = None,
    min_island: float = 0.06, metallic_cap: float = 0.28,
) -> bpy.types.Object:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"{path.name}: không có mesh khi import.")

    if len(meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for m in meshes:
            m.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
    else:
        ob = meshes[0]

    bpy.context.view_layer.update()
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.rotation_mode = "XYZ"

    for o in list(new):
        if o is not ob and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    ctx.scene.collection.objects.link(ob)

    if min_island > 0:
        _drop_small_islands(ob.data, min_island)

    co = [v.co for v in ob.data.vertices]
    mn = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    mx = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    sx_len = max(mx.x - mn.x, 1e-4)
    sy_len = max(mx.y - mn.y, 1e-4)
    sz_len = max(mx.z - mn.z, 1e-4)

    if height is not None and width is not None:
        kx = width / sx_len
        kz = height / sz_len
        ky = (depth / sy_len) if depth else 0.5 * (kx + kz)
    elif width is not None:
        k = width / sx_len
        kx = kz = k
        ky = (depth / sy_len) if depth else k
    elif height is not None:
        k = height / sz_len
        kx = kz = k
        ky = (depth / sy_len) if depth else k
    else:
        kx = ky = kz = 1.0

    ob.data.transform(
        Matrix.Diagonal((kx, ky, kz, 1.0))
        @ Matrix.Translation(-Vector(((mn.x + mx.x) * 0.5, (mn.y + mx.y) * 0.5, mn.z)))
    )

    ob.data.calc_loop_triangles()
    cur_tris = len(ob.data.loop_triangles)
    if cur_tris > max_tris:
        ratio = max(0.02, min(0.95, max_tris / float(cur_tris)))
        mod = ob.modifiers.new("decimate", "DECIMATE")
        mod.ratio = ratio
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.clear()
        old, ob.data = ob.data, me
        bpy.data.meshes.remove(old)

    _soften_sculpt_metallic(ob, metallic_cap=metallic_cap)
    ob.name = ob.data.name = name
    ob.rotation_mode = "XYZ"
    return ob


def _join_children_to_single_mesh(ctx: Ctx, root_empty: bpy.types.Object, name: str) -> bpy.types.Object:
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


def build_mech_gloves_fallback(ctx: Ctx, name: str = "KL_src_gloves") -> bpy.types.Object:
    """Fallback CPU: Đôi găng tay cơ khí đen-đỏ có khớp kim loại & vòng phát sáng cam ở cổ tay (0,68 × 0,40 × 0,16 m)."""
    tmp = group(ctx, f"{name}_tmp", None)
    for gi, (gx, gy, yaw) in enumerate(((-0.17, 0.05, -0.18), (0.17, -0.05, -0.18))):
        sub = group(ctx, f"{name}_g{gi}", tmp)
        box(ctx, f"{name}_cuff_{gi}", (0.0, -0.095, 0.058), (0.155, 0.11, 0.11), "kl_glove_red", sub, bevel=0.010)
        ring = prism(ctx, f"{name}_ring_{gi}", 18, 0.044, 0.112, 0.124, "kl_amber", sub, r_in=0.030, bevel=0.002)
        ring.location = (0.0, -0.09, 0.0)
        box(ctx, f"{name}_palm_{gi}", (0.0, 0.02, 0.048), (0.15, 0.145, 0.085), "kl_glove_black", sub, bevel=0.010)
        for fi, fx in enumerate((-0.052, -0.018, 0.018, 0.052)):
            flen = 0.115 if fi in (1, 2) else 0.098
            box(ctx, f"{name}_knuckle_{gi}_{fi}", (fx, 0.088, 0.072), (0.022, 0.028, 0.022), "kl_deck", sub, bevel=0.003)
            box(ctx, f"{name}_finger_{gi}_{fi}", (fx, 0.092 + 0.5 * flen, 0.040), (0.028, flen, 0.038), "kl_glove_red", sub, bevel=0.004)
        thumb_sgn = 1.0 if gi == 0 else -1.0
        box(ctx, f"{name}_thumb_{gi}", (thumb_sgn * 0.086, 0.022, 0.036), (0.038, 0.090, 0.038),
            "kl_glove_red", sub, rot=(0.0, 0.0, -thumb_sgn * 0.42), bevel=0.004)
        bpy.context.view_layer.update()
        for ch in list(sub.children):
            ch.location = Vector((gx, gy, 0.0)) + (Matrix.Rotation(yaw, 3, "Z") @ ch.location)
            ch.rotation_euler.z += yaw
    return _join_children_to_single_mesh(ctx, tmp, name)


def build_orange_headphones_fallback(ctx: Ctx, name: str = "KL_src_headphones") -> bpy.types.Object:
    """Fallback CPU: Tai nghe trùm tai gọng cam cao 0,36 m nổi bật cạnh bàn trộn."""
    tmp = group(ctx, f"{name}_tmp", None)
    n_seg = 18
    for si in range(n_seg):
        a0 = -0.58 * math.pi + (1.16 * math.pi) * (si + 0.5) / n_seg
        rx, rz = 0.145 * math.sin(a0), 0.195 + 0.155 * math.cos(a0)
        box(ctx, f"{name}_band_out_{si}", (rx, 0.0, rz), (0.032, 0.036, 0.020),
            "kl_glove_black", tmp, rot=(0.0, a0, 0.0), bevel=0.003)
        box(ctx, f"{name}_band_pad_{si}", (rx * 0.90, 0.0, rz - 0.014), (0.028, 0.032, 0.018),
            "kl_orange", tmp, rot=(0.0, a0, 0.0), bevel=0.003)
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        ex = sgn * 0.132
        lathe(ctx, f"{name}_cup_orange_{tag}", [
            (0.0, 0.0), (0.068, 0.0), (0.076, 0.024), (0.076, 0.052), (0.0, 0.052)
        ], "kl_orange", tmp, segments=22, location=(ex, 0.0, 0.105), rotation=(0.0, sgn * 1.48, 0.0))
        lathe(ctx, f"{name}_cup_pad_{tag}", [
            (0.030, 0.050), (0.078, 0.050), (0.078, 0.074), (0.030, 0.074)
        ], "kl_glove_black", tmp, segments=22, location=(ex, 0.0, 0.105), rotation=(0.0, sgn * 1.48, 0.0))
    rod_between(ctx, f"{name}_mic_boom", Vector((0.14, -0.02, 0.075)), Vector((-0.02, -0.15, 0.032)), 0.007, "kl_glove_black", tmp)
    box(ctx, f"{name}_mic_tip", (-0.032, -0.158, 0.032), (0.034, 0.022, 0.018), "kl_glove_black", tmp, bevel=0.004)
    return _join_children_to_single_mesh(ctx, tmp, name)


# ---------------- Biên dạng Bàn Cong Hình Hạt Đậu 3,20 × 1,90 m ----------------

def _kidney_contour_points(n_samples: int = 96, inset: float = 0.0) -> list[tuple[float, float]]:
    """Đường cong kín hình hạt đậu 96 điểm chuẩn hoá đúng bao [-(1.60-inset), +(1.60-inset)] × [-(0.95-inset), +(0.95-inset)]."""
    ctrl = [
        (-1.60, 0.04),
        (-1.52, -0.52),
        (-1.22, -0.88),
        (-0.76, -0.95),
        (-0.36, -0.78),
        (-0.04, -0.44),
        (0.32, -0.38),
        (0.72, -0.56),
        (1.12, -0.72),
        (1.48, -0.54),
        (1.60, -0.08),
        (1.52, 0.48),
        (1.18, 0.84),
        (0.62, 0.95),
        (-0.08, 0.86),
        (-0.78, 0.84),
        (-1.34, 0.68),
    ]
    m = len(ctrl)

    def catmull(p0, p1, p2, p3, t: float) -> tuple[float, float]:
        t2, t3 = t * t, t * t * t
        x = 0.5 * (
            (2.0 * p1[0])
            + (-p0[0] + p2[0]) * t
            + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
            + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
        )
        y = 0.5 * (
            (2.0 * p1[1])
            + (-p0[1] + p2[1]) * t
            + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
            + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
        )
        return (x, y)

    raw_pts = []
    for k in range(n_samples):
        u = (k / n_samples) * m
        idx = int(u) % m
        frac = u - int(u)
        raw_pts.append(catmull(ctrl[(idx - 1) % m], ctrl[idx], ctrl[(idx + 1) % m], ctrl[(idx + 2) % m], frac))

    min_x, max_x = min(p[0] for p in raw_pts), max(p[0] for p in raw_pts)
    min_y, max_y = min(p[1] for p in raw_pts), max(p[1] for p in raw_pts)
    target_hx = max(0.2, 1.60 - inset)
    target_hy = max(0.2, 0.95 - inset)

    out = []
    for px, py in raw_pts:
        nx = -target_hx + 2.0 * target_hx * ((px - min_x) / (max_x - min_x))
        ny = -target_hy + 2.0 * target_hy * ((py - min_y) / (max_y - min_y))
        out.append((nx, ny))
    return out


def _build_extruded_contour(
    ctx: Ctx, name: str, pts_2d: list[tuple[float, float]], z0: float, z1: float,
    mat_key: str, parent: bpy.types.Object, bevel_lip: float = 0.018,
) -> bpy.types.Object:
    """Đùn khối đặc vát mép trên/dưới từ biên dạng 2D kín."""
    bm = bmesh.new()
    n = len(pts_2d)
    cx = sum(p[0] for p in pts_2d) / n
    cy = sum(p[1] for p in pts_2d) / n

    def _scaled_ring(z_val: float, shrink: float):
        ring = []
        for px, py in pts_2d:
            vx, vy = px - cx, py - cy
            d = max(math.hypot(vx, vy), 1e-4)
            f = max(0.2, (d - shrink) / d)
            ring.append(bm.verts.new((cx + vx * f, cy + vy * f, z_val)))
        return ring

    if bevel_lip > 0 and (z1 - z0) > 2.5 * bevel_lip:
        r0 = _scaled_ring(z0, bevel_lip)
        r1 = _scaled_ring(z0 + bevel_lip, 0.0)
        r2 = _scaled_ring(z1 - bevel_lip, 0.0)
        r3 = _scaled_ring(z1, bevel_lip)
        rings = [r0, r1, r2, r3]
    else:
        rings = [_scaled_ring(z0, 0.0), _scaled_ring(z1, 0.0)]

    for ra, rb in zip(rings, rings[1:]):
        for k in range(n):
            kn = (k + 1) % n
            bm.faces.new([ra[k], ra[kn], rb[kn], rb[k]])

    c_bot = bm.verts.new((cx, cy, z0))
    c_top = bm.verts.new((cx, cy, z1))
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new([c_bot, rings[0][kn], rings[0][k]])
        bm.faces.new([c_top, rings[-1][k], rings[-1][kn]])

    return _finish(ctx, bm, name, mat_key, parent, uv_scale=0.55, smooth=True)


def _build_contour_ribbon_band(
    ctx: Ctx, name: str, pts_2d: list[tuple[float, float]], z0: float, z1: float,
    thickness: float, mat_key: str, parent: bpy.types.Object, add_rivets: bool = False,
) -> bpy.types.Object:
    """Dựng đai nẹp viền kim loại ôm quanh chu vi bàn (tùy chọn gắn hàng đinh tán đồng 3D)."""
    bm = bmesh.new()
    n = len(pts_2d)
    cx = sum(p[0] for p in pts_2d) / n
    cy = sum(p[1] for p in pts_2d) / n
    out_b, out_t, in_b, in_t = [], [], [], []
    for px, py in pts_2d:
        vx, vy = px - cx, py - cy
        d = max(math.hypot(vx, vy), 1e-4)
        ux, uy = vx / d, vy / d
        out_b.append(bm.verts.new((px, py, z0)))
        out_t.append(bm.verts.new((px, py, z1)))
        in_b.append(bm.verts.new((px - ux * thickness, py - uy * thickness, z0)))
        in_t.append(bm.verts.new((px - ux * thickness, py - uy * thickness, z1)))
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new([out_b[k], out_b[kn], out_t[kn], out_t[k]])
        bm.faces.new([in_b[kn], in_b[k], in_t[k], in_t[kn]])
        bm.faces.new([out_t[k], out_t[kn], in_t[kn], in_t[k]])
        bm.faces.new([in_b[k], in_b[kn], out_b[kn], out_b[k]])

    if add_rivets:
        z_mid = 0.5 * (z0 + z1)
        for k in range(0, n, 2):
            px, py = pts_2d[k]
            vx, vy = px - cx, py - cy
            d = max(math.hypot(vx, vy), 1e-4)
            ux, uy = vx / d, vy / d
            m_tr = Matrix.Translation((px + ux * 0.004, py + uy * 0.004, z_mid))
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0075, matrix=m_tr)

    return _finish(ctx, bm, name, mat_key, parent, uv_scale=0.60, smooth=False)


# ---------------- 1. Thân Bàn Gunmetal & 3 Khoang Gầm ----------------

def _build_desk_hull_and_bays(ctx: Ctx, parent: bpy.types.Object, variant: str):
    """
    Thân bàn cong hình hạt đậu 3,20 × 1,90 m, mặt bàn z = 1,00 m:
      - `real`: Vỏ xám đen gunmetal sáng rõ khối + nẹp vát cạnh slate-silver + cửa sập hông trái.
      - `mech`: Khung thép xám đen tán đinh (`riveted dark gunmetal`) viền nẹp đồng vàng, mở thoáng 3 khoang gầm mặt tiền
        và cửa sổ hông trái để lộ trọn dàn đại bánh răng đồng vàng nan hoa!
    """
    g = group(ctx, "KL_desk_hull_grp", parent)
    is_mech = (variant == "mech")

    # Mặt bàn gunmetal dày 8,5 cm (z = 0,915 -> 1,000 m) đúng chuẩn 3,20 × 1,90 m
    top_pts = _kidney_contour_points(96, inset=0.0)
    _build_extruded_contour(ctx, "KL_tabletop_slab", top_pts, 0.915, CONSOLE_TABLE_Z, "kl_hull", g, bevel_lip=0.015)

    # Đai nẹp vát cạnh ôm quanh mặt bàn (slate sáng ở Real, đồng vàng đinh tán ở Mech)
    rim_pts = _kidney_contour_points(96, inset=0.003)
    _build_contour_ribbon_band(
        ctx, "KL_tabletop_trim", rim_pts, 0.900, 0.946, 0.036,
        "kl_brass" if is_mech else "kl_trim", g, add_rivets=is_mech,
    )

    # Đế chân gunmetal sát đất (z = 0,00 -> 0,10 m) + nẹp viền đế trên
    foot_pts = _kidney_contour_points(84, inset=0.08)
    _build_extruded_contour(ctx, "KL_pedestal_foot", foot_pts, 0.0, 0.10, "kl_hull", g, bevel_lip=0.012)
    foot_trim_pts = _kidney_contour_points(84, inset=0.076)
    _build_contour_ribbon_band(
        ctx, "KL_pedestal_foot_trim", foot_trim_pts, 0.082, 0.116, 0.028,
        "kl_brass" if is_mech else "kl_trim", g, add_rivets=is_mech,
    )

    if not is_mech:
        # Bản thật: Thân gầm 3 khoang kín gunmetal có đai gờ ngang & 3 tấm ốp vát cạnh + cửa sập hông trái
        body_pts = _kidney_contour_points(84, inset=0.10)
        _build_extruded_contour(ctx, "KL_pedestal_closed_body", body_pts, 0.095, 0.915, "kl_hull", g, bevel_lip=0.010)
        belt_pts = _kidney_contour_points(84, inset=0.094)
        _build_contour_ribbon_band(ctx, "KL_real_upper_belt", belt_pts, 0.81, 0.85, 0.024, "kl_trim", g, add_rivets=False)

        # Cửa bảo trì hông trái có khung nổi & tay nắm âm đúng Concept
        box(ctx, "KL_left_service_hatch", (-1.42, -0.26, 0.48), (0.05, 0.56, 0.56), "kl_trim", g, rot=(0.0, 0.0, 0.34), bevel=0.008)
        box(ctx, "KL_left_hatch_recess", (-1.435, -0.26, 0.30), (0.04, 0.22, 0.11), "kl_recess", g, rot=(0.0, 0.0, 0.34), bevel=0.004)

        for bi, (bx, by, rz, bw) in enumerate(((-0.80, -0.75, -0.24, 0.64), (0.04, -0.39, 0.08, 0.66), (0.92, -0.52, -0.28, 0.64))):
            box(ctx, f"KL_bay_panel_real_{bi}", (bx, by, 0.48), (bw, 0.045, 0.58), "kl_trim", g, rot=(0.0, 0.0, rz), bevel=0.006)
            box(ctx, f"KL_bay_panel_in_{bi}", (bx, by - 0.008, 0.48), (bw - 0.08, 0.040, 0.48), "kl_hull", g, rot=(0.0, 0.0, rz), bevel=0.005)
    else:
        # Bản cơ khí: Lõi hậu thép xám đen lùi sâu (inset=0.48) để MỞ RỘNG TỐI ĐA cả 3 hốc gầm mặt tiền & hốc đầu trái!
        spine_pts = _kidney_contour_points(72, inset=0.48)
        _build_extruded_contour(ctx, "KL_cw_inner_core_wall", spine_pts, 0.10, 0.915, "kl_recess", g, bevel_lip=0.008)

        # Vách vỏ phải-sau bọc thép xám đen tán đinh + viền đồng (không che 3 khoang mặt tiền!)
        right_end = box(ctx, "KL_cw_right_end_armor", (1.36, -0.02, 0.505), (0.24, 0.72, 0.80), "kl_hull", g, rot=(0.0, 0.0, -0.18), bevel=0.010)
        right_end.rotation_mode = "XYZ"
        box(ctx, "KL_cw_right_end_brass_frame", (1.46, -0.04, 0.505), (0.06, 0.62, 0.72), "kl_brass", g, rot=(0.0, 0.0, -0.18), bevel=0.006)

        # Khung cửa sổ hông trái (-X) bằng thép xám đen viền đồng lộ cặp bánh răng g_L1 / g_L2 và lồng con lắc H!
        for z_bar, h_bar in ((0.15, 0.07), (0.86, 0.08)):
            box(ctx, f"KL_cw_left_win_bar_{int(z_bar*100)}", (-1.45, -0.02, z_bar), (0.14, 0.66, h_bar), "kl_hull", g, rot=(0.0, 0.0, 0.12), bevel=0.006)
            box(ctx, f"KL_cw_left_win_brass_{int(z_bar*100)}", (-1.50, -0.02, z_bar), (0.05, 0.64, h_bar * 0.68), "kl_brass", g, rot=(0.0, 0.0, 0.12), bevel=0.004)
        for sgn, y_post in ((-1, -0.34), (1, 0.30)):
            box(ctx, f"KL_cw_left_win_post_{'FB'[sgn > 0]}", (-1.44, y_post, 0.505), (0.14, 0.09, 0.78), "kl_hull", g, bevel=0.006)
            box(ctx, f"KL_cw_left_win_post_br_{'FB'[sgn > 0]}", (-1.50, y_post, 0.505), (0.04, 0.06, 0.74), "kl_brass", g, bevel=0.004)

        # 4 trụ ngăn mảnh bằng THÉP XÁM ĐEN viền nẹp ĐỒNG VÀNG chia 3 khoang mặt tiền (hở 88% bề ngang để khoe trọn bánh răng lớn!)
        pilasters = [
            (-1.18, -0.58, 0.36),
            (-0.42, -0.54, 0.14),
            (0.44, -0.38, -0.12),
            (1.24, -0.36, -0.34),
        ]
        for idx, (px, py, rz) in enumerate(pilasters):
            box(ctx, f"KL_cw_bay_divider_{idx}", (px, py, 0.505), (0.10, 0.28, 0.80), "kl_hull", g, rot=(0.0, 0.0, rz), bevel=0.006)
            box(ctx, f"KL_cw_bay_pilaster_brass_{idx}", (px, py - 0.12, 0.505), (0.065, 0.05, 0.76), "kl_brass", g, rot=(0.0, 0.0, rz), bevel=0.004)

        # Đai dầm trán vòm thép đen + nẹp đồng mảnh phía trên 3 khoang gầm (z = 0,85 -> 0,91 m)
        arch_headers = [
            (-0.80, -0.68, -0.06, 0.74),
            (0.01, -0.44, 0.18, 0.82),
            (0.84, -0.44, -0.04, 0.78),
        ]
        for bi, (hx, hy, hrz, hw) in enumerate(arch_headers):
            box(ctx, f"KL_cw_bay_header_{bi}", (hx, hy, 0.875), (hw, 0.08, 0.07), "kl_hull", g, rot=(0.0, 0.0, hrz), bevel=0.005)
            box(ctx, f"KL_cw_bay_header_br_{bi}", (hx, hy - 0.032, 0.865), (hw - 0.04, 0.028, 0.036), "kl_brass", g, rot=(0.0, 0.0, hrz), bevel=0.003)

        # Ô khoét mặt bàn bên trái viền đồng vàng lộ ổ bánh răng đồng g_orrery / g_orr2 / g_orr3!
        well_ctr = (-0.68, -0.58)
        box(ctx, "KL_cw_left_gear_well", (well_ctr[0], well_ctr[1], 0.996), (0.56, 0.34, 0.018), "kl_recess", g, rot=(0.0, 0.0, -0.26), bevel=0.004)
        for side_s, dy_w in (("F", -0.17), ("B", 0.17)):
            off = Matrix.Rotation(-0.26, 3, "Z") @ Vector((0.0, dy_w, 0.0))
            box(ctx, f"KL_cw_left_well_rim_{side_s}", (well_ctr[0] + off.x, well_ctr[1] + off.y, 1.008),
                (0.58, 0.032, 0.022), "kl_brass", g, rot=(0.0, 0.0, -0.26), bevel=0.003)
        for side_s, dx_w in (("L", -0.28), ("R", 0.28)):
            off = Matrix.Rotation(-0.26, 3, "Z") @ Vector((dx_w, 0.0, 0.0))
            box(ctx, f"KL_cw_left_well_rim_{side_s}", (well_ctr[0] + off.x, well_ctr[1] + off.y, 1.008),
                (0.032, 0.36, 0.022), "kl_brass", g, rot=(0.0, 0.0, -0.26), bevel=0.003)

        # Khay viền đồng bên phải đỡ 2 đĩa bánh răng lớn `CW_g_gl1` & `CW_g_gl2` dưới đôi găng tay
        box(ctx, "KL_cw_right_glove_well", (0.95, -0.28, 1.002), (0.78, 0.50, 0.014), "kl_recess", g, rot=(0.0, 0.0, -0.64), bevel=0.004)
        lathe(ctx, "KL_cw_glove_well_ring_0", [
            (0.224, 1.000), (0.244, 1.000), (0.244, 1.018), (0.224, 1.018)
        ], "kl_brass", g, segments=36, location=(0.78, -0.15, 0.0))
        lathe(ctx, "KL_cw_glove_well_ring_1", [
            (0.224, 1.000), (0.244, 1.000), (0.244, 1.018), (0.224, 1.018)
        ], "kl_brass", g, segments=36, location=(1.1256, -0.4092, 0.0))


# ---------------- 2. Trụ Kính Đứng, Ống Kính Bán Trụ Nằm Ngang & Mạng Tia Laser Xanh ----------------

def _build_toothed_arch_portal(
    ctx: Ctx, name: str, center_xy: tuple[float, float], yaw: float, is_mech: bool, parent: bpy.types.Object,
):
    """
    Vòm miệng trước của buồng laser đặt ngay phía trước trụ kính đứng ở cánh trái bàn:
      - `Real`: Vòm chữ U thép gunmetal vát cạnh sắc nét + thấu kính quang học trong suốt.
      - `Mech`: Vòm vành răng đồng vàng có 22 răng hướng tâm + đai gunmetal tán đinh + thấu kính trong suốt.
    """
    p_xy = Vector((center_xy[0], center_xy[1], 0.0))
    fwd = Vector((math.sin(yaw), -math.cos(yaw), 0.0))
    p_back = p_xy - fwd * 0.085
    p_front = p_xy + fwd * 0.015

    # Khung vòm chính chữ U
    _build_swept_semi_arch(
        ctx, name, p_back, p_front, r_out=0.295, r_in=0.215,
        z_floor=1.015, z_spring=1.26, mat_key="kl_brass" if is_mech else "kl_trim",
        parent=parent, n_arc=24, cap_ends=True, smooth=False,
    )
    # Gờ viền trong gunmetal sẫm tạo chiều sâu công nghiệp
    _build_swept_semi_arch(
        ctx, f"{name}_inner_bezel", p_back + fwd * 0.015, p_front + fwd * 0.012, r_out=0.222, r_in=0.196,
        z_floor=1.02, z_spring=1.26, mat_key="kl_recess" if is_mech else "kl_hull",
        parent=parent, n_arc=22, cap_ends=True, smooth=False,
    )
    # Bệ tỳ chân vòm trên mặt bàn
    box(ctx, f"{name}_sill", (center_xy[0], center_xy[1], 1.022), (0.64, 0.14, 0.040),
        "kl_hull", parent, rot=(0.0, 0.0, yaw), bevel=0.006)

    if is_mech:
        # 20 răng đồng hướng tâm quanh vòm miệng trước đúng Concept Cơ Khí!
        v_right = Vector((math.cos(yaw), math.sin(yaw), 0.0))
        n_teeth = 20
        for ti in range(n_teeth):
            th = math.pi * (0.04 + 0.92 * (ti / (n_teeth - 1)))
            rad = 0.304
            tx = center_xy[0] - fwd.x * 0.032 + v_right.x * (rad * math.cos(th))
            ty = center_xy[1] - fwd.y * 0.032 + v_right.y * (rad * math.cos(th))
            tz = 1.26 + rad * math.sin(th)
            # Xoay răng vuông góc mặt vòm
            tooth = box(ctx, f"{name}_tooth_{ti}", (tx, ty, tz), (0.020, 0.058, 0.030), "kl_brass", parent, bevel=0.002)
            n_dir = v_right * math.cos(th) + Vector((0.0, 0.0, math.sin(th)))
            tooth.rotation_euler = Vector((0.0, 0.0, 1.0)).rotation_difference(n_dir.normalized()).to_euler("XYZ")

    # Tấm kính quang học trong suốt bịt kín mặt trước vòm
    _build_swept_semi_arch(
        ctx, "KL_front_viewport_lens", p_xy - fwd * 0.025, p_xy - fwd * 0.008, r_out=0.200, r_in=0.002,
        z_floor=1.03, z_spring=1.26, mat_key="kl_glass",
        parent=parent, n_arc=20, cap_ends=True, smooth=True,
    )


def _build_tank_and_horizontal_tube(ctx: Ctx, parent: bpy.types.Object, variant: str):
    """
    Trụ kính đứng quang học trong suốt Ø 0,88 m (đỉnh nắp z = 2,50 m),
    ống kính bán trụ nằm ngang khớp liền mạch từ vòm miệng trước qua trụ đứng tới cổ hộp màn hình cong,
    giá gương/lăng kính phân tách tia và 10 tia laser xanh băng sắc nét (`emissiveStrength <= 0.50`).
    """
    g = group(ctx, "KL_laser_chamber_grp", parent)
    is_mech = (variant == "mech")
    rim_mat = "kl_brass" if is_mech else "kl_trim"

    # 1. Đế bồn trụ kính trên thùy trái mặt bàn (z = 1,00 -> 1,11 m, có bậc đỡ sắc cạnh)
    lathe(ctx, "KL_tank_base_collar", [
        (0.0, 1.00), (0.515, 1.00), (0.515, 1.045), (0.485, 1.075), (0.485, 1.105),
        (0.448, 1.115), (0.0, 1.115)
    ], "kl_hull" if is_mech else "kl_trim", g, segments=44, location=(TANK_CX, TANK_CY, 0.0), smooth=False)
    if is_mech:
        lathe(ctx, "KL_tank_base_brass_ring", [
            (0.478, 1.035), (0.524, 1.035), (0.524, 1.072), (0.478, 1.072)
        ], "kl_brass", g, segments=44, location=(TANK_CX, TANK_CY, 0.0), smooth=False)

    # 2. Thành trụ kính đứng quang học TRONG SUỐT THẬT SỰ (`alphaMode = BLEND`, `alpha = 0.15`, 0 vân ô gạch!)
    cyl_glass = prism(ctx, "KL_tank_glass_cyl", 48, TANK_R, 1.105, 2.20, "kl_glass", g, r_in=TANK_R - 0.016, bevel=0.001)
    cyl_glass.location = (TANK_CX, TANK_CY, 0.0)

    # 3. Nắp trụ đứng phẳng giật bậc vát mép công nghiệp sắc cạnh (đỉnh chuẩn z = 2,50 m!)
    if not is_mech:
        lathe(ctx, "KL_tank_top_cap", [
            (0.0, 2.185), (0.468, 2.185), (0.476, 2.205), (0.476, 2.265),
            (0.448, 2.295), (0.448, 2.365), (0.470, 2.388), (0.470, 2.448),
            (0.436, 2.488), (0.372, 2.488), (0.365, 2.472), (0.338, 2.472),
            (0.332, 2.500), (0.0, 2.500),
        ], "kl_hull", g, segments=48, location=(TANK_CX, TANK_CY, 0.0), smooth=False)
        lathe(ctx, "KL_tank_top_bevel_ring", [
            (0.432, 2.452), (0.474, 2.452), (0.444, 2.490), (0.428, 2.490),
        ], "kl_trim", g, segments=48, location=(TANK_CX, TANK_CY, 0.0), smooth=False)
        # 4 ngàm kẹp công nghiệp quanh đai nắp đúng Concept
        for ci in range(4):
            ca = math.pi * (0.25 + 0.5 * ci)
            cx = TANK_CX + 0.462 * math.cos(ca)
            cy = TANK_CY + 0.462 * math.sin(ca)
            box(ctx, f"KL_tank_cap_latch_{ci}", (cx, cy, 2.33), (0.055, 0.085, 0.16), "kl_trim", g, rot=(0.0, 0.0, ca), bevel=0.005)
    else:
        # Bản Cơ Khí: Cổ nắp r = 0,448 m để vành răng ngoài `CW_g_cap` (120T, R = 0,488 m tại z = 2,19 m) NHÔ HẲN RA NGOÀI 4 cm!
        # Mặt đỉnh nắp phẳng hạ ở z = 2,415 m (KHÔNG làm thành chậu cao che khuất) để lộ trọn 5 bánh răng đồng lớn `g_cap_sun` + `g_pl1..4`!
        lathe(ctx, "KL_tank_top_cap_brass", [
            (0.0, 2.155), (0.450, 2.155), (0.450, 2.235),
            (0.474, 2.255), (0.474, 2.335), (0.452, 2.365),
            (0.466, 2.382), (0.466, 2.422), (0.422, 2.422),
            (0.415, 2.412), (0.0, 2.412),
        ], "kl_hull", g, segments=48, location=(TANK_CX, TANK_CY, 0.0), smooth=False)
        lathe(ctx, "KL_tank_top_brass_crown_bezel", [
            (0.420, 2.378), (0.472, 2.378), (0.472, 2.426), (0.420, 2.426),
        ], "kl_brass", g, segments=48, location=(TANK_CX, TANK_CY, 0.0), smooth=False)
        lathe(ctx, "KL_tank_lower_brass_lip", [
            (0.444, 2.142), (0.474, 2.142), (0.474, 2.168), (0.444, 2.168),
        ], "kl_brass", g, segments=48, location=(TANK_CX, TANK_CY, 0.0), smooth=False)

    # 4. Cụm giá gương / lăng kính quang học bên trong trụ đứng & đầu ống ngang (lộ sắc nét qua lớp kính trong suốt!)
    if not is_mech:
        # Bản thật: Giá quang học gunmetal + lăng kính tách tia trung tâm + 2 thấu kính hội tụ
        rod_between(ctx, "KL_real_optic_post_L", Vector((TANK_CX - 0.14, TANK_CY + 0.06, 1.11)), Vector((TANK_CX - 0.14, TANK_CY + 0.06, 2.18)), 0.012, "kl_trim", g)
        rod_between(ctx, "KL_real_optic_post_R", Vector((TANK_CX + 0.14, TANK_CY - 0.06, 1.11)), Vector((TANK_CX + 0.14, TANK_CY - 0.06, 2.18)), 0.012, "kl_trim", g)
        prism_real = prism(ctx, "KL_real_beam_splitter", 4, 0.12, 1.24, 1.56, "kl_glass", g, rot=0.35, bevel=0.003)
        prism_real.location = (TANK_CX + 0.02, TANK_CY - 0.02, 0.0)
        box(ctx, "KL_real_prism_pedestal", (TANK_CX + 0.02, TANK_CY - 0.02, 1.17), (0.20, 0.20, 0.12), "kl_hull", g, bevel=0.005)
    else:
        # Bản cơ khí: Giá gimbal đồng vàng + lăng kính 3 cạnh + thấu kính hồng ngọc viền đồng
        prism_glass = prism(ctx, "KL_cw_internal_prism", 3, 0.145, 1.24, 1.66, "kl_glass", g, bevel=0.004)
        prism_glass.location = (TANK_CX - 0.02, TANK_CY - 0.01, 0.0)
        box(ctx, "KL_cw_prism_holder", (TANK_CX - 0.02, TANK_CY - 0.01, 1.18), (0.24, 0.24, 0.12), "kl_brass", g, bevel=0.005)
        rod_between(ctx, "KL_cw_prism_strut_0", Vector((TANK_CX - 0.16, TANK_CY + 0.08, 1.12)), Vector((TANK_CX - 0.16, TANK_CY + 0.08, 2.15)), 0.014, "kl_brass", g)
        rod_between(ctx, "KL_cw_prism_strut_1", Vector((TANK_CX + 0.14, TANK_CY + 0.12, 1.12)), Vector((TANK_CX + 0.14, TANK_CY + 0.12, 2.15)), 0.014, "kl_brass", g)
        focus_yaw = math.atan2(TUBE_P1.y - TUBE_P0.y, TUBE_P1.x - TUBE_P0.x)
        lathe(ctx, "KL_cw_focusing_lens_rim", [
            (0.145, -0.024), (0.205, -0.024), (0.205, 0.024), (0.145, 0.024)
        ], "kl_brass", g, segments=28, location=(-0.56, 0.15, 1.29), rotation=(0.0, math.pi * 0.5, focus_yaw))
        lathe(ctx, "KL_cw_focusing_lens_core", [
            (0.0, -0.014), (0.150, -0.012), (0.150, 0.012), (0.0, 0.014)
        ], "kl_ruby", g, segments=24, location=(-0.56, 0.15, 1.29), rotation=(0.0, math.pi * 0.5, focus_yaw))

    # 5. Vòm miệng trước (`KL_front_viewport_arch`) + khoang kính nối thẳng vào mặt trước trụ kính đứng!
    front_yaw = 0.14  # Hướng thẳng ra tiền cảnh (-Y lệch nhẹ +X), nằm gọn ngay trước trụ đứng!
    _build_toothed_arch_portal(ctx, "KL_front_viewport_arch", FRONT_MOUTH_XY, front_yaw, is_mech=is_mech, parent=g)
    _build_swept_semi_arch(
        ctx, "KL_front_vestibule_glass",
        Vector((FRONT_MOUTH_XY[0], FRONT_MOUTH_XY[1], 1.03)),
        Vector((TANK_CX + 0.02, TANK_CY - 0.12, 1.03)),
        r_out=0.245, r_in=0.230, z_floor=1.03, z_spring=1.26,
        mat_key="kl_glass", parent=g, n_arc=20, cap_ends=False, smooth=True,
    )

    # 6. Ống kính bán trụ nằm ngang (`KL_horiz_glass_tube`) chạy chéo mượt từ lòng trụ đứng khớp kín vào cổ hộp màn hình cong!
    _build_swept_semi_arch(
        ctx, "KL_horiz_glass_tube", TUBE_P0, TUBE_P1,
        r_out=TUBE_HALF_W, r_in=TUBE_HALF_W - 0.016,
        z_floor=1.035, z_spring=1.285, mat_key="kl_glass",
        parent=g, n_arc=24, cap_ends=False, smooth=True,
    )

    # Hai thanh ray chân đế & lòng rãnh tối đỡ dưới ống bán trụ (giúp tia laser phản chiếu rõ nét và không hở đáy)
    tube_xy = Vector((TUBE_P1.x - TUBE_P0.x, TUBE_P1.y - TUBE_P0.y, 0.0))
    tube_len = tube_xy.length
    tube_mid_xy = 0.5 * (TUBE_P0 + TUBE_P1)
    tube_yaw = math.atan2(tube_xy.y, tube_xy.x)
    v_perp = Vector((-math.sin(tube_yaw), math.cos(tube_yaw), 0.0))
    box(ctx, "KL_tube_floor_bed", (tube_mid_xy.x, tube_mid_xy.y, 1.022), (tube_len, 2.0 * TUBE_HALF_W + 0.06, 0.036),
        "kl_recess", g, rot=(0.0, 0.0, tube_yaw), bevel=0.005)
    for sgn, lr_tag in ((-1.0, "L"), (1.0, "R")):
        rail_c = tube_mid_xy + v_perp * (sgn * (TUBE_HALF_W + 0.018))
        box(ctx, f"KL_tube_side_rail_{lr_tag}", (rail_c.x, rail_c.y, 1.042), (tube_len, 0.044, 0.048),
            rim_mat, g, rot=(0.0, 0.0, tube_yaw), bevel=0.005)

    # 3 đai vòm kẹp (`KL_tube_collar_ring_0..2`) ôm khít ống kính bán trụ (vòng 0 ôm mối giao trụ đứng, vòng 2 sát cổ màn hình)
    u_dir = tube_xy.normalized()
    for ri, u_ring in enumerate((0.30, 0.60, 0.88)):
        rp = TUBE_P0.lerp(TUBE_P1, u_ring)
        _build_swept_semi_arch(
            ctx, f"KL_tube_collar_ring_{ri}", rp - u_dir * 0.032, rp + u_dir * 0.032,
            r_out=TUBE_HALF_W + 0.032, r_in=TUBE_HALF_W - 0.004,
            z_floor=1.025, z_spring=1.285, mat_key=rim_mat,
            parent=g, n_arc=22, cap_ends=True, smooth=False,
        )

    # Cổ nối chuyển tiếp đặc (`KL_tube_hood_collar`) chụp kín đầu phải của ống ngang nối liền vào hông trái hộp màn hình cong!
    collar_p0 = TUBE_P1 - u_dir * 0.06
    collar_p1 = TUBE_P1 + u_dir * 0.14
    _build_swept_semi_arch(
        ctx, "KL_tube_hood_collar", collar_p0, collar_p1,
        r_out=TUBE_HALF_W + 0.065, r_in=0.0,
        z_floor=1.01, z_spring=1.34, mat_key="kl_hull",
        parent=g, n_arc=22, cap_ends=True, smooth=False,
    )
    _build_swept_semi_arch(
        ctx, "KL_tube_hood_collar_rim", collar_p0 - u_dir * 0.018, collar_p0 + u_dir * 0.020,
        r_out=TUBE_HALF_W + 0.078, r_in=TUBE_HALF_W + 0.002,
        z_floor=1.015, z_spring=1.34, mat_key=rim_mat,
        parent=g, n_arc=22, cap_ends=True, smooth=False,
    )

    # 7. Đúng 10 tia laser xanh băng (`KL_laser_beam_0..9`, `emissiveStrength <= 0.50`) đan chéo rực nét suốt trụ đứng -> vòm trước -> ống ngang!
    p_mouth_in = Vector((FRONT_MOUTH_XY[0] + 0.01, FRONT_MOUTH_XY[1] + 0.06, 1.24))
    p_prism_lo = Vector((TANK_CX - 0.02, TANK_CY - 0.02, 1.28))
    p_prism_hi = Vector((TANK_CX + 0.03, TANK_CY + 0.02, 1.50))
    p_end_hi = Vector((0.20, 0.45, 1.44))
    p_end_lo = Vector((0.21, 0.45, 1.18))
    p_end_mid = Vector((0.22, 0.46, 1.31))
    laser_segments = [
        # 2 tia đứng từ nắp trụ kính phóng xuống lăng kính trung tâm
        (Vector((TANK_CX - 0.08, TANK_CY + 0.04, 2.17)), p_prism_lo),
        (Vector((TANK_CX + 0.10, TANK_CY - 0.06, 2.17)), p_prism_hi),
        # 2 tia phản xạ ra vòm miệng trước ở cánh trái bàn
        (p_prism_hi, p_mouth_in + Vector((-0.09, 0.0, -0.06))),
        (p_mouth_in + Vector((0.09, 0.0, 0.05)), p_prism_lo),
        # 6 tia đan chéo chữ X sắc nét dọc suốt lòng ống kính bán trụ nằm ngang tới sát cổ hộp màn hình
        (Vector((TANK_CX - 0.14, TANK_CY - 0.10, 1.46)), p_end_lo),
        (Vector((TANK_CX - 0.12, TANK_CY - 0.08, 1.16)), p_end_hi),
        (p_prism_lo, p_end_hi + Vector((-0.02, -0.06, -0.03))),
        (p_prism_hi, p_end_lo + Vector((0.02, 0.05, 0.02))),
        (Vector((-0.56, 0.15, 1.47)), Vector((0.18, 0.40, 1.15))),
        (Vector((-0.58, 0.12, 1.15)), p_end_mid),
    ]
    for li, (lp0, lp1) in enumerate(laser_segments):
        rod_between(ctx, f"KL_laser_beam_{li}", lp0, lp1, 0.0135, "kl_laser", g, segments=10)

    # 8. Tấm Hologram không viền trong mờ (`alpha = 0.22`) + dải cột phổ sóng đứng xanh băng phía trên ống ngang ở Bản Thật!
    if not is_mech:
        holo_ctr = Vector((-0.34, 0.22, 1.88))
        holo_yaw = 0.38  # Vuông góc hướng nhìn 3/4 (+6.8, -7.6)
        hw, hh = 0.44, 0.24
        u_h = Vector((math.cos(holo_yaw), math.sin(holo_yaw), 0.0))
        n_h = Vector((math.sin(holo_yaw), -math.cos(holo_yaw), 0.0))

        # Màn kính hologram phẳng UV 0..1 chuẩn xác (không dùng box UV nên tuyệt đối không có đường chữ thập giữa tấm!)
        bm_h = bmesh.new()
        uv_h = bm_h.loops.layers.uv.new("UVMap")
        for sgn_n in (-1.0, 1.0):
            off = n_h * (0.0025 * sgn_n)
            v0 = bm_h.verts.new(tuple(holo_ctr - u_h * hw - Vector((0, 0, hh)) + off))
            v1 = bm_h.verts.new(tuple(holo_ctr + u_h * hw - Vector((0, 0, hh)) + off))
            v2 = bm_h.verts.new(tuple(holo_ctr + u_h * hw + Vector((0, 0, hh)) + off))
            v3 = bm_h.verts.new(tuple(holo_ctr - u_h * hw + Vector((0, 0, hh)) + off))
            fc = bm_h.faces.new([v0, v1, v2, v3] if sgn_n > 0 else [v1, v0, v3, v2])
            uvs = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)) if sgn_n > 0 else ((1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0))
            for lp, uv_pt in zip(fc.loops, uvs):
                lp[uv_h].uv = uv_pt
        bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
        me_h = bpy.data.meshes.new("KL_holo_screen")
        bm_h.to_mesh(me_h)
        bm_h.free()
        ob_h = bpy.data.objects.new("KL_holo_screen", me_h)
        ob_h.rotation_mode = "XYZ"
        ctx.scene.collection.objects.link(ob_h)
        ob_h.data.materials.append(ctx.mats["kl_screen_holo"])
        ob_h.parent = g

        # Phổ xung sóng đứng 3D phát sáng xanh băng nổi trên mặt kính hologram trong suốt (khớp 1:1 Concept!)
        tmp_spec = group(ctx, "_tmp_holo_bars", None)
        n_spikes = 28
        for si in range(n_spikes):
            us = (si + 0.5) / n_spikes
            env_s = (
                0.82 * math.exp(-((us - 0.34) / 0.09) ** 2)
                + 0.62 * math.exp(-((us - 0.64) / 0.11) ** 2)
                + 0.14
            )
            sh = max(0.035, min(0.38, env_s * (0.42 + 0.46 * abs(math.sin(si * 1.9))) * 2.0 * hh))
            bx_u = -0.88 * hw + 1.76 * hw * us
            p_bar = holo_ctr + u_h * bx_u + Vector((0.0, 0.0, -0.74 * hh + 0.5 * sh))
            box(ctx, f"_hbar_{si}", tuple(p_bar), (0.016, 0.008, sh), "kl_holo_bar", tmp_spec,
                rot=(0.0, 0.0, holo_yaw), bevel=0.001)
        bars_ob = _join_children_to_single_mesh(ctx, tmp_spec, "KL_holo_spectrum_bars")
        bars_ob.parent = ob_h


# ---------------- 3. Hộp Màn Hình Cong Đôi & Cụm Bàn Trộn Trung Tâm ----------------

def _build_curved_screens_and_controls(ctx: Ctx, parent: bpy.types.Object, variant: str):
    """Hộp màn hình cong kép khớp kín với cổ ống ngang (giữ đúng toạ độ đỉnh cho 3 tay vẽ `plotter_arm_0..2`) + bàn trộn sáng nét."""
    g = group(ctx, "KL_screens_controls_grp", parent)
    is_mech = (variant == "mech")

    # Giữ nguyên tâm cung (0.78, -0.04) & r_front = 0.68 để 3 pivot plotter_arm_0..2 khớp động học tuyệt đối!
    # Cắt gọn mép trái ở a_end = -0.75 rad (x = +0.28, y = +0.42) và mở dày lưng r_back = 0.90 để nuốt trọn cổ ống ngang không hở!
    scr_cx, scr_cy = 0.78, -0.04
    r_front, r_back = 0.68, 0.90
    a_start, a_end = -1.78, -0.75
    n_arc = 22
    z_bot, z_top = 1.00, 1.94

    bm_hood = bmesh.new()
    front_b, front_t, back_b, back_t = [], [], [], []
    for k in range(n_arc + 1):
        a = a_start + (a_end - a_start) * (k / n_arc)
        ca, sa = math.cos(a), math.sin(a)
        front_b.append(bm_hood.verts.new((scr_cx - r_front * ca, scr_cy - r_front * sa, z_bot)))
        front_t.append(bm_hood.verts.new((scr_cx - r_front * ca, scr_cy - r_front * sa, z_top)))
        back_b.append(bm_hood.verts.new((scr_cx - r_back * ca, scr_cy - r_back * sa, z_bot)))
        back_t.append(bm_hood.verts.new((scr_cx - r_back * ca, scr_cy - r_back * sa, z_top - 0.05)))
    for k in range(n_arc):
        bm_hood.faces.new([front_b[k], front_b[k + 1], front_t[k + 1], front_t[k]])
        bm_hood.faces.new([back_b[k + 1], back_b[k], back_t[k], back_t[k + 1]])
        bm_hood.faces.new([front_t[k], front_t[k + 1], back_t[k + 1], back_t[k]])
        bm_hood.faces.new([back_b[k], back_b[k + 1], front_b[k + 1], front_b[k]])
    bm_hood.faces.new([back_b[0], front_b[0], front_t[0], back_t[0]])
    bm_hood.faces.new([front_b[-1], back_b[-1], back_t[-1], front_t[-1]])
    _finish(ctx, bm_hood, "KL_screen_hood_shell", "kl_hull", g, uv_scale=0.60, smooth=True)

    # Nẹp viền trên & viền hông bằng đồng vàng (Mech) / slate sáng (Real) trên hộp màn hình
    bm_rim = bmesh.new()
    rt_f, rt_b, rb_f, rb_b = [], [], [], []
    for k in range(n_arc + 1):
        a = a_start + (a_end - a_start) * (k / n_arc)
        ca, sa = math.cos(a), math.sin(a)
        rt_f.append(bm_rim.verts.new((scr_cx - (r_front - 0.012) * ca, scr_cy - (r_front - 0.012) * sa, z_top + 0.012)))
        rt_b.append(bm_rim.verts.new((scr_cx - (r_front + 0.055) * ca, scr_cy - (r_front + 0.055) * sa, z_top + 0.012)))
        rb_f.append(bm_rim.verts.new((scr_cx - (r_front - 0.012) * ca, scr_cy - (r_front - 0.012) * sa, z_top - 0.028)))
        rb_b.append(bm_rim.verts.new((scr_cx - (r_front + 0.055) * ca, scr_cy - (r_front + 0.055) * sa, z_top - 0.028)))
    for k in range(n_arc):
        bm_rim.faces.new([rb_f[k], rb_f[k + 1], rt_f[k + 1], rt_f[k]])
        bm_rim.faces.new([rt_f[k], rt_f[k + 1], rt_b[k + 1], rt_b[k]])
        bm_rim.faces.new([rt_b[k], rt_b[k + 1], rb_b[k + 1], rb_b[k]])
        bm_rim.faces.new([rb_b[k], rb_b[k + 1], rb_f[k + 1], rb_f[k]])
    bm_rim.faces.new([rb_b[0], rb_f[0], rt_f[0], rt_b[0]])
    bm_rim.faces.new([rb_f[-1], rb_b[-1], rt_b[-1], rt_f[-1]])
    _finish(ctx, bm_rim, "KL_screen_hood_top_bezel", "kl_brass" if is_mech else "kl_trim", g, uv_scale=0.55, smooth=False)

    # Hai tấm màn hình cong UV 0..1 chuẩn: biểu đồ sóng xanh băng (trên) & biểu đồ cột vàng hổ phách bản rộng (dưới)
    for scr_name, z0, z1, mat_key in (
        ("KL_curved_screen_upper", 1.50, 1.88, "kl_screen_cyan"),
        ("KL_curved_screen_lower", 1.07, 1.45, "kl_screen_amber"),
    ):
        bm_s = bmesh.new()
        uv_lay = bm_s.loops.layers.uv.new("UVMap")
        rr = r_front - 0.014
        vb, vt = [], []
        for k in range(n_arc + 1):
            a = (a_start + 0.04) + (a_end - a_start - 0.08) * (k / n_arc)
            vb.append(bm_s.verts.new((scr_cx - rr * math.cos(a), scr_cy - rr * math.sin(a), z0)))
            vt.append(bm_s.verts.new((scr_cx - rr * math.cos(a), scr_cy - rr * math.sin(a), z1)))
        for k in range(n_arc):
            f = bm_s.faces.new([vb[k], vb[k + 1], vt[k + 1], vt[k]])
            u0, u1 = k / n_arc, (k + 1) / n_arc
            f.loops[0][uv_lay].uv = (u0, 0.0)
            f.loops[1][uv_lay].uv = (u1, 0.0)
            f.loops[2][uv_lay].uv = (u1, 1.0)
            f.loops[3][uv_lay].uv = (u0, 1.0)
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        me_s = bpy.data.meshes.new(scr_name)
        bm_s.to_mesh(me_s)
        bm_s.free()
        for p in me_s.polygons:
            p.use_smooth = True
        ob_s = bpy.data.objects.new(scr_name, me_s)
        ob_s.rotation_mode = "XYZ"
        ctx.scene.collection.objects.link(ob_s)
        ob_s.data.materials.append(ctx.mats[mat_key])
        ob_s.parent = g

    # Bệ nâng vòng cung sau hộp màn hình (khớp gờ bậc tròn phía sau bên phải trong cả 2 Concept)
    box(ctx, "KL_screen_rear_plinth", (0.74, 0.48, 1.04), (0.86, 0.56, 0.08),
        "kl_brass" if is_mech else "kl_trim", g, rot=(0.0, 0.0, -0.22), bevel=0.010)

    # Gờ bảng điều khiển nghiêng dọc sống bàn
    box(ctx, "KL_fascia_riser", (0.04, -0.06, 1.06), (1.30, 0.18, 0.12), "kl_hull", g, rot=(0.34, 0.0, 0.24), bevel=0.008)
    box(ctx, "KL_fascia_trim_strip", (0.04, -0.07, 1.115), (1.28, 0.04, 0.022), "kl_brass" if is_mech else "kl_trim", g, rot=(0.34, 0.0, 0.24), bevel=0.003)
    box(ctx, "KL_fascia_lcd", (-0.08, -0.10, 1.082), (0.32, 0.03, 0.080), "kl_screen_cyan", g, rot=(0.34, 0.0, 0.24), bevel=0.003)

    if not is_mech:
        for ki in range(4):
            lathe(ctx, f"KL_rotary_knob_{ki}", [
                (0.0, 0.0), (0.028, 0.0), (0.025, 0.030), (0.0, 0.030)
            ], "kl_deck", g, segments=18,
                location=(0.16 + ki * 0.092, -0.04 + ki * 0.022, 1.086), rotation=(0.36, 0.0, 0.24))

    # Bàn trộn trung tâm sáng rõ mặt nhôm bạc (Real) / đồng vàng (Mech)
    deck_pos = Vector((0.06, -0.26, 1.024))
    deck_yaw = 0.22
    box(ctx, "KL_mixer_deck_bezel", tuple(deck_pos - Vector((0, 0, 0.008))), (0.74, 0.30, 0.032),
        "kl_trim", g, rot=(0.08, 0.0, deck_yaw), bevel=0.006)
    box(ctx, "KL_mixer_deck_plate", tuple(deck_pos), (0.70, 0.27, 0.042),
        "kl_deck", g, rot=(0.08, 0.0, deck_yaw), bevel=0.006)
    rot_m = Matrix.Rotation(deck_yaw, 3, "Z")
    for sl_i, lx in enumerate((-0.26, -0.18)):
        p_track = deck_pos + (rot_m @ Vector((lx, -0.01, 0.020)))
        box(ctx, f"KL_fader_slot_{sl_i}", tuple(p_track), (0.014, 0.14, 0.012), "kl_recess", g, rot=(0.08, 0.0, deck_yaw), bevel=0.002)
        p_sl = deck_pos + (rot_m @ Vector((lx, -0.02 + 0.04 * sl_i, 0.032)))
        box(ctx, f"KL_fader_cap_{sl_i}", tuple(p_sl), (0.030, 0.046, 0.026), "kl_hull", g, rot=(0.08, 0.0, deck_yaw), bevel=0.003)
    # Ô màn hình phụ sáng trên mặt mixer
    p_sub_lcd = deck_pos + (rot_m @ Vector((-0.02, 0.055, 0.023)))
    box(ctx, "KL_mixer_mini_lcd", tuple(p_sub_lcd), (0.18, 0.055, 0.010), "kl_screen_cyan", g, rot=(0.08, 0.0, deck_yaw), bevel=0.002)
    for btn_i in range(12):
        bx = -0.10 + (btn_i % 6) * 0.036
        by = -0.065 + (btn_i // 6) * 0.038
        p_bt = deck_pos + (rot_m @ Vector((bx, by, 0.026)))
        box(ctx, f"KL_keypad_btn_{btn_i}", tuple(p_bt), (0.025, 0.025, 0.014),
            "kl_hull" if is_mech else "kl_trim", g, rot=(0.08, 0.0, deck_yaw), bevel=0.002)
    p_jog = deck_pos + (rot_m @ Vector((0.24, 0.00, 0.022)))
    lathe(ctx, "KL_jog_dial_wheel", [
        (0.0, 0.0), (0.064, 0.0), (0.058, 0.034), (0.0, 0.034)
    ], "kl_brass" if is_mech else "kl_deck", g, segments=28, location=tuple(p_jog))


# ---------------- 4. Đạo Cụ Mặt Bàn & Chi Tiết Cơ Khí Đặc Trưng ----------------

def _build_props_and_mech_extras(ctx: Ctx, parent: bpy.types.Object, variant: str) -> dict[str, bpy.types.Object]:
    """
    Đặt đạo cụ và cơ cấu nổi trên mặt bàn:
      - `real`: Tai nghe gọng cam phóng lớn `~1,48×` dựng nghiêng cạnh mixer + Đôi găng tay phóng `~1,22×` trên đệm viền cam phát sáng.
      - `mech`: 4 đồng hồ áp suất mặt trắng ngà sáng rõ, vòm chuông thủy tinh trong suốt chứa hỗn thiên nghi mini,
        3 tay đòn kim vẽ bản dày, giàn thanh truyền cổ tay găng & Đôi găng tay đặt trên 2 đại bánh răng đồng `CW_g_gl1` & `CW_g_gl2`.
    """
    is_mech = (variant == "mech")
    anim_handles: dict[str, bpy.types.Object] = {}
    front_yaw = 0.42  # Quay mặt trước -Y hướng thẳng về góc camera 3/4 (+6.8, -7.6) -> dot > 0.90!

    # 1. Đôi găng tay cơ khí đen-đỏ phóng ~1,22× và giữ độ dày giáp 3D khoẻ khoắn
    p_gloves = find_sculpt_path(ctx, ("e8c_mech_gloves", "mech_gloves"))
    gloves_ob = (
        import_sculpt(ctx, p_gloves, "KL_mech_gloves_0", max_tris=26000, width=0.70, depth=0.43, height=0.22, metallic_cap=0.26)
        if p_gloves is not None
        else build_mech_gloves_fallback(ctx, "KL_mech_gloves_0")
    )
    gloves_ob.rotation_mode = "XYZ"
    gloves_ob.location = (GLOVE_PAD_XY[0], GLOVE_PAD_XY[1], 1.044 if is_mech else 1.018)
    gloves_ob.rotation_euler = (-0.22, 0.0, front_yaw)
    gloves_ob.parent = parent

    if not is_mech:
        # Đệm găng tay rộng có viền sáng vàng hổ phách nổi rõ
        box(ctx, "KL_glove_pad_base", (GLOVE_PAD_XY[0], GLOVE_PAD_XY[1], 1.010), (0.78, 0.46, 0.020),
            "kl_recess", parent, rot=(0.0, 0.0, front_yaw - 0.52), bevel=0.008)
        box(ctx, "KL_glove_pad_glow_rim", (GLOVE_PAD_XY[0], GLOVE_PAD_XY[1], 1.005), (0.82, 0.50, 0.012),
            "kl_amber", parent, rot=(0.0, 0.0, front_yaw - 0.52), bevel=0.004)

        # Tai nghe trùm tai gọng cam phóng ~1,48× giữ nguyên tỷ lệ đứng tự nhiên (không ép bẹp chiều cao!) sát cụm phím trái
        p_hp = find_sculpt_path(ctx, ("e8c_orange_headphones", "orange_headphones", "headphones"))
        hp_ob = (
            import_sculpt(ctx, p_hp, "KL_orange_headphones_0", max_tris=14000, width=0.38, metallic_cap=0.16)
            if p_hp is not None
            else build_orange_headphones_fallback(ctx, "KL_orange_headphones_0")
        )
        hp_ob.rotation_mode = "XYZ"
        hp_ob.location = (HEADPHONE_XY[0], HEADPHONE_XY[1], 1.006)
        hp_ob.rotation_euler = (0.24, -0.10, front_yaw)
        hp_ob.parent = parent
    else:
        # --- BẢN CƠ KHÍ: Bệ trục đỡ găng trên 2 đĩa bánh răng Ø 44,4 cm + Giàn thanh truyền song song phía cổ tay ---
        for gi, (gx, gy) in enumerate(((0.78, -0.15), (1.1256, -0.4092))):
            prism(ctx, f"KL_cw_glove_pedestal_{gi}", 16, 0.075, 1.00, 1.046, "kl_brass", parent, bevel=0.004).location = (gx, gy, 0.0)

        clamp = group(ctx, "KL_cw_glove_clamp_rig", parent)
        box(ctx, "KL_cw_clamp_base", (1.36, -0.02, 1.055), (0.20, 0.22, 0.11), "kl_hull", clamp, rot=(0.0, 0.0, -0.25), bevel=0.006)
        box(ctx, "KL_cw_clamp_brass_cap", (1.36, -0.02, 1.115), (0.18, 0.20, 0.026), "kl_brass", clamp, rot=(0.0, 0.0, -0.25), bevel=0.004)
        # Giàn thanh truyền cơ khí kép bằng đồng vàng vươn tới cổ hai găng tay đúng Concept!
        for li_arm, (p_a, p_b, p_c) in enumerate((
            (Vector((1.32, 0.04, 1.13)), Vector((1.08, 0.02, 1.24)), Vector((0.84, -0.08, 1.15))),
            (Vector((1.38, -0.08, 1.13)), Vector((1.22, -0.16, 1.23)), Vector((1.06, -0.28, 1.15))),
        )):
            rod_between(ctx, f"KL_cw_clamp_arm_{li_arm}", p_a, p_b, 0.018, "kl_brass", clamp)
            rod_between(ctx, f"KL_cw_clamp_fore_{li_arm}", p_b, p_c, 0.015, "kl_brass", clamp)
            lathe(ctx, f"KL_cw_clamp_joint_{li_arm}", [
                (0.0, -0.020), (0.032, -0.020), (0.032, 0.020), (0.0, 0.020)
            ], "kl_brass", clamp, segments=16, location=tuple(p_b), rotation=(math.pi * 0.5, 0.0, 0.35))
        rod_between(ctx, "KL_cw_clamp_crossbar", Vector((1.08, 0.02, 1.24)), Vector((1.22, -0.16, 1.23)), 0.013, "kl_hull", clamp)

        # --- Chụp chuông thủy tinh TRONG SUỐT (`KL_cw_orrery_belljar`) + Hỗn thiên nghi đồng vàng sáng rõ bên trong ---
        ox, oy = ORRERY_XY
        lathe(ctx, "KL_cw_orrery_plinth", [
            (0.0, 1.00), (0.155, 1.00), (0.155, 1.035), (0.138, 1.058), (0.0, 1.058)
        ], "kl_brass", parent, segments=32, location=(ox, oy, 0.0), smooth=False)
        lathe(ctx, "KL_cw_orrery_belljar", [
            (0.124, 1.055), (0.132, 1.055), (0.132, 1.25), (0.102, 1.32), (0.048, 1.36), (0.0, 1.37)
        ], "kl_glass", parent, segments=32, location=(ox, oy, 0.0), smooth=True)
        lathe(ctx, "KL_cw_orrery_top_knob", [
            (0.0, 1.365), (0.024, 1.375), (0.016, 1.395), (0.0, 1.400)
        ], "kl_brass", parent, segments=18, location=(ox, oy, 0.0))

        orrery = group(ctx, "KL_cw_mini_orrery", parent)
        orrery.location = (ox, oy, 1.17)
        for ri, (rr, rx_ang, ry_ang) in enumerate(((0.096, 0.35, 0.0), (0.078, -0.48, 0.55), (0.060, 0.0, 0.85))):
            ring = lathe(ctx, f"KL_cw_orrery_ring_{ri}", [
                (rr - 0.008, -0.007), (rr, -0.007), (rr, 0.007), (rr - 0.008, 0.007)
            ], "kl_brass", orrery, segments=28, rotation=(rx_ang, ry_ang, 0.0))
            ring.rotation_mode = "XYZ"
        lathe(ctx, "KL_cw_orrery_core_sun", [
            (0.0, -0.028), (0.028, 0.0), (0.0, 0.028)
        ], "kl_amber", orrery, segments=18)
        anim_handles["mini_orrery"] = orrery

        # --- 4 Đồng hồ áp suất mặt trắng ngà sáng rõ (giữ nguyên đúng 4 toạ độ pivot_mm trong .mechanism.json!) ---
        gauge_specs = [
            ((-0.78, -0.66, 1.15), (math.pi * 0.38, 0.0, 0.38), 0.078, True),
            ((0.16, -0.04, 1.11), (math.pi * 0.34, 0.0, 0.24), 0.052, False),
            ((0.28, -0.01, 1.11), (math.pi * 0.34, 0.0, 0.24), 0.052, False),
            ((0.40, 0.02, 1.11), (math.pi * 0.34, 0.0, 0.24), 0.052, False),
        ]
        for gi, (gpos, grot, grad, has_stem) in enumerate(gauge_specs):
            if has_stem:
                rod_between(ctx, f"KL_cw_gauge_stem_{gi}", Vector((gpos[0], gpos[1], 1.00)), Vector(gpos), 0.015, "kl_brass", parent)
            lathe(ctx, f"KL_cw_gauge_case_{gi}", [
                (0.0, -0.020), (grad, -0.020), (grad, 0.018), (grad * 0.86, 0.018), (0.0, 0.013)
            ], "kl_brass", parent, segments=26, location=gpos, rotation=grot)
            lathe(ctx, f"KL_cw_gauge_face_{gi}", [
                (0.0, 0.014), (grad * 0.85, 0.014), (grad * 0.85, 0.017), (0.0, 0.017)
            ], "kl_gauge_dial", parent, segments=26, location=gpos, rotation=grot)
            ptr = group(ctx, f"KL_cw_gauge_ptr_{gi}", parent)
            ptr.location = gpos
            box(ctx, f"KL_cw_gauge_needle_{gi}", (0.0, -0.020, grad * 0.36), (0.008, 0.008, grad * 0.72), "kl_recess", ptr, bevel=0.001)
            anim_handles[f"gauge_ptr_{gi}"] = ptr

        # --- 3 Tay đòn kim vẽ (`KL_cw_plotter_arm_0..2`) bản dày khoẻ khoắn trên đỉnh hộp màn hình cong ---
        plotter_pivots = [
            ((0.33, 0.47, 1.92), -0.10),
            ((0.53, 0.59, 1.92), 0.08),
            ((0.77, 0.64, 1.92), -0.06),
        ]
        for pi, (ppiv, rest_ang) in enumerate(plotter_pivots):
            lathe(ctx, f"KL_cw_plotter_hub_{pi}", [
                (0.0, -0.026), (0.064, -0.026), (0.064, 0.026), (0.0, 0.026)
            ], "kl_brass", parent, segments=22, location=ppiv, rotation=(math.pi * 0.44, 0.0, 0.38))
            arm = group(ctx, f"KL_cw_plotter_arm_{pi}", parent)
            arm.location = ppiv
            tip_local = Vector((0.06 * math.sin(rest_ang) + 0.035, -0.075, -0.50))
            rod_between(ctx, f"KL_cw_plotter_stylus_{pi}", Vector((0.0, 0.0, 0.0)), tip_local, 0.017, "kl_brass", arm)
            rod_between(ctx, f"KL_cw_plotter_brace_{pi}", Vector((0.0, 0.035, -0.06)), tip_local * 0.62, 0.011, "kl_hull", arm)
            lathe(ctx, f"KL_cw_plotter_nib_{pi}", [
                (0.0, -0.018), (0.026, 0.0), (0.0, 0.018)
            ], "kl_ruby", arm, segments=14, location=tuple(tip_local))
            anim_handles[f"plotter_arm_{pi}"] = arm

    return anim_handles


# ---------------- API CÔNG KHAI DÙNG CHUNG CHO E8-C VÀ E8-B ----------------

def build_laser_console(
    ctx,
    parent: bpy.types.Object | None = None,
    scale: float = 1.0,
    variant: str = "real",
) -> bpy.types.Object:
    """
    Hàm nguồn chung chuẩn Wave 4 (dùng cho E8-C và được E8-B import chỉ-đọc):
      - `variant="real"`: Bàn điều khiển laser cận cảnh Khu 9 bản thật (gunmetal xám than, kính quang học trong suốt,
        nắp phẳng vát cạnh, màn holo nổi trong mờ, bar-chart vàng rộng, tai nghe cam 1,48×, đôi găng 1,22×).
      - `variant="mech"`: Bàn điều khiển laser bản cơ khí (thép gunmetal tán đinh viền đồng vàng, 3 khoang gầm hở + cửa sổ trái,
        vòm vành răng đồng, lăng kính + thấu kính trong ống trong suốt, 4 đồng hồ trắng sáng, chụp chuông kính trong suốt,
        3 tay đòn kim vẽ dày, giàn thanh truyền cổ tay găng).
      - Bbox chuẩn tại `scale=1.0`: `W = 3,20 m` (`[-1.60, +1.60]`), `D = 1,90 m` (`[-0.95, +0.95]`), `H = 2,50 m` (`[0.00, 2.50]`).
    """
    if variant not in ("real", "mech"):
        raise ValueError(f"variant không hợp lệ: {variant!r} (chỉ nhận 'real' hoặc 'mech').")
    kl_ctx = _ensure_kl_ctx(ctx, variant=variant)
    root = group(kl_ctx, f"KL_laser_console_{variant}", parent)
    root.scale = (float(scale), float(scale), float(scale))

    _build_desk_hull_and_bays(kl_ctx, root, variant=variant)
    _build_tank_and_horizontal_tube(kl_ctx, root, variant=variant)
    _build_curved_screens_and_controls(kl_ctx, root, variant=variant)
    _build_props_and_mech_extras(kl_ctx, root, variant=variant)
    return root
