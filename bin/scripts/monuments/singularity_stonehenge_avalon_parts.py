"""Bộ phận dùng chung cho Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge
(E7 `singularity-stonehenge-avalon` — Bản thật & Bản cơ khí, v2 CMP).

Bám sát 1:1 `concept_house_e7_stonehenge_avalon_{real,clockwork}_hero.jpg` và `wave4_design.md` (Mục E7):
- Đĩa đế tròn Ø 72 m, dày 2 m (`z = 0..2 m`) + 2 dải cổ ngữ Elder Futhark sắc nét (`emission <= 0.4`).
- Vòm kính bán cầu mỏng trong trẻo Ø 68 m, cao 32 m (`z = 2..34 m`, `alpha ~ 0.12`, `emission <= 0.4`).
- Vòng cự thạch Stonehenge Ø 30.4 m (`R = 15.2 m`): 14 trụ sarsen đá vôi xám sáng cao 11.8–12.8 m + 6 đá ngang cong.
- Đại thụ sồi Avalon (`SSA_avalon_oak`, cao 28.0 m, tán Ø 25.8 m) lùi về hậu cảnh `(-7.6, +7.6)` vươn sát đỉnh vòm kính.
- Bệ rễ cổ thụ xoắn Ø 8.8 m + Rương bát giác chạm khắc Ø 5.0 m mở nắp 100° ở chính tâm `(0, 0)` lộ trụ tinh thể lam
  đa diện nhọn cao 3.7 m (`emission <= 0.6`, không tia sáng phụ).
- Ngôi làng pháp sư Celtic tiền cảnh đúng bố cục Concept: 2 nhà chữ nhật mái rơm vàng / tấm đồng ở chính diện tiền cảnh,
  giếng đá phía trước, nhà tròn nhỏ hai bên tiền cảnh, 2 nhà tròn lớn khoá hai cánh trái-phải, lán gỗ, xe kéo, hàng rào đá
  và 3 cây cổ thụ rìa vòm tán lá tự nhiên.
- Chống spoil L2/L3/L4: 0 nhân vật (không Nguyen Arya, không Fenrys), không cổng dịch chuyển.
- Luật L8: Mọi mesh nhập `.glb` từ TRELLIS.2 ép `rotation_mode = 'XYZ'` TRƯỚC khi gán `rotation_euler`, nướng tỷ lệ trực tiếp
  vào đỉnh mesh để `holder.scale == (1, 1, 1)` tuyệt đối không gây nổ scale cho con, mặt trước `-Y` quay về camera.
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

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as mb  # noqa: E402

kit = mb.kit

SLUG = "singularity-stonehenge-avalon"
PROJ_DIR = Path(rf"E:\Akunarch\projects\{SLUG}")
DEFAULT_PARTS_DIRS = (
    PROJ_DIR / "parts",
    PROJ_DIR / "clockwork" / "parts",
)

# Hằng số hình học chủ đạo (m)
BASE_R = 36.0            # Ø 72 m
BASE_Z0 = 0.0
BASE_Z1 = 2.0
DOME_R = 34.0            # Ø 68 m
DOME_H = 32.0            # z = 2.0 .. 34.0 m
RING_R = 15.0            # Vòng cự thạch Ø 30 m (khớp trục s_pil1..6 trong mechanism.json)
INNER_RUNE_R = 13.1      # Vòng cổ ngữ trong ôm sát lòng vòng cự thạch
SANCTUM_Z = 3.05         # Mặt gò trung tâm trong vòng cự thạch

# Hướng camera tiền cảnh (+X, -Y) -> góc phương vị -45°; xoay +45° để mặt -Y nhìn thẳng về camera
FWD_AZIMUTH = -math.pi * 0.25
CAM_FACING_RZ = math.radians(45.0)
OAK_POS = (-7.60, 7.60, SANCTUM_Z)
CHEST_POS = (0.0, 0.0, SANCTUM_Z)

# 14 góc phương vị trụ sarsen (độ tương đối so với hướng tiền cảnh FWD_AZIMUTH = -45°):
#   0..1: Trilithon tiền-trái   |  2..3: Trilithon tiền-phải  (khớp toạ độ s_pil1..4 trong mechanism.json)
#   4: Trụ đơn cánh trái        |  5: Trụ đơn cánh phải       (khớp toạ độ s_pil5..6 trong mechanism.json)
#   6..7: Trilithon giữa-trái   |  8..9: Trilithon giữa-phải
#   10..11: Trilithon hậu-trái  |  12..13: Trilithon hậu-phải
SARSEN_REL_DEGS: tuple[float, ...] = (
    -34.0, -50.0,
    34.0, 50.0,
    -74.0,
    74.0,
    -98.0, -114.0,
    98.0, 114.0,
    -136.0, -152.0,
    136.0, 152.0,
)

# 6 cặp đá ngang cong (trilithon lintels) nối các cặp trụ
LINTEL_SPANS_REL_DEG: tuple[tuple[float, float], ...] = (
    (-52.8, -31.2),
    (31.2, 52.8),
    (-116.8, -95.2),
    (95.2, 116.8),
    (-154.8, -133.2),
    (133.2, 154.8),
)

# 6 trụ mặt tiền & hai cánh mang chuỗi bánh răng mặt trụ trong bản cơ khí
CLOCKWORK_GEAR_PILLAR_INDICES: tuple[int, ...] = (0, 1, 2, 3, 4, 5)

# Thông số nhà tròn để bản thật & bản cơ khí đồng bộ 1:1 mà không cần cha-con lệch scale
# (idx, rel_deg, radius, diameter, total_height, rz)
ROUNDHOUSE_SPECS: tuple[tuple[int, float, float, float, float, float], ...] = (
    (0, -45.5, 25.0, 11.6, 8.8, CAM_FACING_RZ - math.radians(16.0)),
    (1, -24.5, 28.4, 7.6, 6.2, CAM_FACING_RZ - math.radians(7.0)),
    (2, 45.5, 25.0, 11.4, 8.6, CAM_FACING_RZ + math.radians(16.0)),
)
FRONT_COTTAGE_SPEC: tuple[float, float, float, float, float] = (
    23.5, 28.3, 7.6, 6.2, CAM_FACING_RZ + math.radians(7.0)
)

# 16 mẫu ký tự cổ ngữ Elder Futhark (mỗi nét là đoạn (x0, y0, x1, y1) trong ô [-0.42..0.42, -0.46..0.46])
FUTHARK_GLYPHS: tuple[tuple[tuple[float, float, float, float], ...], ...] = (
    ((-0.18, -0.45, -0.18, 0.45), (-0.18, 0.08, 0.28, 0.42), (-0.18, -0.14, 0.24, 0.18)),          # Fehu ᚠ
    ((-0.24, -0.45, -0.24, 0.45), (-0.24, 0.45, 0.20, 0.16), (0.20, 0.16, 0.24, -0.45)),           # Uruz ᚢ
    ((-0.16, -0.45, -0.16, 0.45), (-0.16, 0.22, 0.26, 0.0), (0.26, 0.0, -0.16, -0.22)),            # Thurisaz ᚦ
    ((-0.18, -0.45, -0.18, 0.45), (-0.18, 0.36, 0.26, 0.10), (-0.18, 0.06, 0.24, -0.20)),          # Ansuz ᚨ
    ((-0.20, -0.45, -0.20, 0.45), (-0.20, 0.45, 0.24, 0.18), (0.24, 0.18, -0.20, -0.04), (-0.12, -0.04, 0.26, -0.45)),  # Raido ᚱ
    ((0.20, 0.40, -0.22, 0.0), (-0.22, 0.0, 0.20, -0.40)),                                         # Kenaz ᚲ
    ((-0.28, -0.42, 0.28, 0.42), (-0.28, 0.42, 0.28, -0.42)),                                      # Gebo ᚷ
    ((-0.20, -0.45, -0.20, 0.45), (-0.20, 0.45, 0.26, 0.18), (0.26, 0.18, -0.20, -0.05)),          # Wunjo ᚹ
    ((-0.24, -0.45, -0.24, 0.45), (0.24, -0.45, 0.24, 0.45), (-0.24, 0.14, 0.24, -0.14)),          # Hagalaz ᚺ
    ((0.0, -0.45, 0.0, 0.45), (-0.26, 0.16, 0.26, -0.16)),                                         # Naudiz ᚾ
    ((0.0, -0.45, 0.0, 0.45), (0.0, 0.08, 0.30, 0.42), (0.0, 0.08, -0.30, 0.42)),                  # Algiz ᛉ
    ((-0.24, 0.44, 0.22, 0.12), (0.22, 0.12, -0.22, -0.12), (-0.22, -0.12, 0.24, -0.44)),          # Sowilo ᛊ
    ((0.0, -0.45, 0.0, 0.45), (0.0, 0.45, -0.28, 0.14), (0.0, 0.45, 0.28, 0.14)),                  # Tiwaz ᛏ
    ((-0.20, -0.45, -0.20, 0.45), (-0.20, 0.45, 0.22, 0.22), (0.22, 0.22, -0.20, 0.0), (-0.20, 0.0, 0.22, -0.22), (0.22, -0.22, -0.20, -0.45)),  # Berkanan ᛒ
    ((-0.26, -0.45, -0.26, 0.45), (0.26, -0.45, 0.26, 0.45), (-0.26, 0.42, 0.26, -0.05), (0.26, 0.42, -0.26, -0.05)),  # Mannaz ᛗ
    ((-0.28, -0.44, 0.18, 0.16), (0.28, -0.44, -0.18, 0.16), (-0.18, 0.16, 0.0, 0.44), (0.18, 0.16, 0.0, 0.44)),       # Othala ᛟ
)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict = field(default_factory=dict)
    parts_dirs: tuple[Path, ...] = DEFAULT_PARTS_DIRS
    is_clockwork: bool = False


def ground_height_at(r: float) -> float:
    """Cao độ mặt gò cỏ tự nhiên theo bán kính r tính từ tâm (0, 0)."""
    if r >= 33.8:
        return BASE_Z1 + 0.02
    t = max(0.0, min(1.0, 1.0 - (r / 31.5) ** 2))
    return BASE_Z1 + 0.04 + 1.01 * (t ** 1.25)


def polar_xy(rel_deg: float, radius: float) -> tuple[float, float]:
    ang = FWD_AZIMUTH + math.radians(rel_deg)
    return radius * math.cos(ang), radius * math.sin(ang)


def pillar_angle_rad(idx: int) -> float:
    return FWD_AZIMUTH + math.radians(SARSEN_REL_DEGS[idx])


def pillar_height_for(idx: int) -> float:
    """Độ cao hùng vĩ 11.4 .. 12.8 m phân tầng từ tiền cảnh lên hậu cảnh đúng phối cảnh Concept."""
    if idx in (0, 1, 2, 3):
        return 11.6
    if idx in (4, 5):
        return 11.0
    if idx in (6, 7, 8, 9):
        return 12.2
    return 12.8


def lintel_pillar_height_for(lintel_idx: int) -> float:
    if lintel_idx in (0, 1):
        return 11.6
    if lintel_idx in (2, 3):
        return 12.2
    return 12.8


# ---------------- Vật liệu PBR (glTF-compliant, khoá trần emission) ----------------

def _build_emissive_material(
    mat_name: str,
    folder: str,
    base_rgb: tuple[float, float, float],
    emit_rgb: tuple[float, float, float],
    emit_strength: float = 0.36,
    rough_scale: float = 0.38,
    metallic: float = 0.08,
    alpha: float = 1.0,
    res: int = 512,
):
    tdir = kit.POLY_DIR / "textures" / folder
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rough = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, 0]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    luma = 0.2126 * diff[:, :, 0] + 0.7152 * diff[:, :, 1] + 0.0722 * diff[:, :, 2]
    mean_l = max(float(luma.mean()), 1e-4)
    mod_amp = 0.25 if alpha < 1.0 else 1.10
    mod = np.clip((luma / mean_l - 1.0) * mod_amp + 1.0, 0.52, 1.48)
    col = np.zeros_like(diff)
    emit = np.zeros_like(diff)
    for c in range(3):
        col[:, :, c] = np.clip(base_rgb[c] * mod, 0.0, 1.0)
        emit[:, :, c] = np.clip(emit_rgb[c] * np.clip(mod, 0.78, 1.22), 0.0, 1.0)

    r_ch = np.clip(rough * rough_scale, 0.03 if alpha < 1.0 else 0.06, 0.95)
    m_ch = np.full((res, res), metallic, dtype=np.float32)
    ao_ch = np.clip(0.82 + 0.18 * (luma / mean_l), 0.55, 1.0)
    orm = np.stack([ao_ch, r_ch, m_ch], axis=-1)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_Col.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_ORM.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_Nor.jpg", is_data=True)
    emit_img = kit.save_np_img(emit, kit.BAKED_DIR / f"{mat_name}_Emit.jpg", is_data=False)
    mat = kit.make_principled_gltf_material(
        mat_name,
        col_img,
        orm_img,
        nor_img,
        normal_strength=0.18 if alpha < 1.0 else 0.85,
        emit_img=emit_img,
        emit_strength=emit_strength,
    )
    if alpha < 1.0:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Alpha"].default_value = float(alpha)
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        mat.use_backface_culling = True
    return mat


def clamp_imported_emissions(objs: list[bpy.types.Object], max_emit: float) -> None:
    """Đảm bảo mesh nhập từ TRELLIS.2 không bao giờ vượt trần emission cho phép."""
    seen: set[int] = set()
    for o in objs:
        if o.type != "MESH" or not o.data:
            continue
        for m in o.data.materials:
            if m is None or id(m) in seen or not m.use_nodes:
                continue
            seen.add(id(m))
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED" and "Emission Strength" in n.inputs:
                    cur = float(n.inputs["Emission Strength"].default_value)
                    if cur > max_emit:
                        n.inputs["Emission Strength"].default_value = max_emit


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "base_stone": ph("SSA_base_stone", "castle_wall_slates", base_override_linear=(0.24, 0.25, 0.27), contrast=1.42),
        "rune_bed": ph("SSA_rune_bed", "castle_wall_slates", base_override_linear=(0.08, 0.11, 0.14), contrast=1.35),
        "base_bronze_rim": ph(
            "SSA_base_bronze_rim", "metal_plate_02", base_override_linear=(0.56, 0.41, 0.21), metallic=0.78, rough_scale=0.48
        ),
        "turf_grass": ph("SSA_turf_grass", "aerial_grass_rock", base_override_linear=(0.15, 0.34, 0.10), contrast=1.38),
        "dirt_path": ph("SSA_dirt_path", "rock_face_03", base_override_linear=(0.40, 0.31, 0.20), contrast=1.30),
        "sarsen_stone": ph("SSA_sarsen_stone", "cliff_side", base_override_linear=(0.51, 0.51, 0.48), contrast=1.34),
        "bluestone": ph("SSA_bluestone", "rock_face_03", base_override_linear=(0.35, 0.40, 0.44), contrast=1.34),
        "stone_wall": ph("SSA_stone_wall", "mossy_stone_wall", base_override_linear=(0.38, 0.35, 0.30), contrast=1.38),
        "wattle_wall": ph("SSA_wattle_wall", "painted_plaster_wall", base_override_linear=(0.58, 0.50, 0.38), contrast=1.25),
        "thatch": ph("SSA_thatch", "bark_willow_02", base_override_linear=(0.58, 0.44, 0.20), contrast=1.40),
        "timber": ph("SSA_timber", "brown_planks_03", base_override_linear=(0.26, 0.18, 0.10), contrast=1.32),
        "oak_bark": ph("SSA_oak_bark", "bark_willow_02", base_override_linear=(0.27, 0.21, 0.15), contrast=1.45),
        "oak_leaf": ph("SSA_oak_leaf", "mossy_rock", base_override_linear=(0.12, 0.31, 0.09), contrast=1.42),
        "bush_leaf": ph("SSA_bush_leaf", "mossy_rock", base_override_linear=(0.15, 0.34, 0.11), contrast=1.36),
        "chest_stone": ph("SSA_chest_stone", "old_stone_wall_02", base_override_linear=(0.35, 0.36, 0.38), contrast=1.38),
        "chest_bronze": ph(
            "SSA_chest_bronze", "metal_plate_02", base_override_linear=(0.68, 0.50, 0.22), metallic=0.78, rough_scale=0.45
        ),
        # Ràng buộc cứng: dải rune & vòm kính cổ ngữ emission <= 0.4
        "rune_glow": _build_emissive_material(
            "SSA_rune_glow",
            "marble_01",
            base_rgb=(0.24, 0.82, 0.96),
            emit_rgb=(0.26, 0.88, 1.00),
            emit_strength=0.38,
            rough_scale=0.22,
            metallic=0.10,
        ),
        "rune_gold_line": _build_emissive_material(
            "SSA_rune_gold_line",
            "marble_01",
            base_rgb=(0.82, 0.78, 0.46),
            emit_rgb=(0.88, 0.84, 0.52),
            emit_strength=0.34,
            rough_scale=0.24,
            metallic=0.25,
        ),
        "chest_inner_glow": _build_emissive_material(
            "SSA_chest_inner_glow",
            "marble_01",
            base_rgb=(0.18, 0.68, 0.76),
            emit_rgb=(0.20, 0.78, 0.88),
            emit_strength=0.36,
            rough_scale=0.26,
            metallic=0.15,
        ),
        "glass_dome": _build_emissive_material(
            "SSA_glass_dome",
            "marble_01",
            base_rgb=(0.78, 0.92, 0.99),
            emit_rgb=(0.20, 0.68, 0.86),
            emit_strength=0.04,
            rough_scale=0.05,
            metallic=0.02,
            alpha=0.12,
        ),
        "dome_rune": _build_emissive_material(
            "SSA_dome_rune",
            "marble_01",
            base_rgb=(0.30, 0.82, 0.95),
            emit_rgb=(0.28, 0.86, 0.98),
            emit_strength=0.32,
            rough_scale=0.18,
            metallic=0.06,
            alpha=0.28,
        ),
        # Ràng buộc cứng: tinh thể lam trong rương bát giác emission <= 0.6
        "blue_crystal": _build_emissive_material(
            "SSA_blue_crystal",
            "marble_01",
            base_rgb=(0.22, 0.74, 1.00),
            emit_rgb=(0.26, 0.84, 1.00),
            emit_strength=0.58,
            rough_scale=0.10,
            metallic=0.05,
        ),
    }


def _grade_imported_sculpt_material(objs: list[bpy.types.Object], mode: str, tag: str) -> None:
    """Chỉnh sắc độ texture của mesh TRELLIS.2 ngay trong bộ nhớ để giữ trọn chi tiết UV:
    - `oak_real`: tán lá xanh ngọc lục bảo ấm nắng + vỏ sồi rêu cổ thụ.
    - `oak_mech`: tán lá đồng xanh patina (`verdigris`) + thân/rễ đồng đỏ & đồng cổ có độ kim loại PBR.
    - `thatch_real`: mái rơm vàng óng ấm áp + chân tường đá hộc xám rêu.
    - `chest_real`: đá chạm & đồng cổ sắc nét, mặt trong nắp & pha lê phát sáng ngọc lam (`<= 0.38`).
    """
    seen_mats: set[int] = set()
    for o in objs:
        if o.type != "MESH" or not o.data:
            continue
        for slot_idx, orig_mat in enumerate(list(o.data.materials)):
            if orig_mat is None or not orig_mat.use_nodes:
                continue
            mat = orig_mat.copy()
            mat.name = f"SSA_sculpt_{mode}_{tag}_{slot_idx}"
            o.data.materials[slot_idx] = mat
            if id(mat) in seen_mats:
                continue
            seen_mats.add(id(mat))

            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            col_tex = None
            for lk in list(bsdf.inputs["Base Color"].links):
                if lk.from_node.type == "TEX_IMAGE" and lk.from_node.image is not None:
                    col_tex = lk.from_node
                    break
            if col_tex is None:
                continue

            src_img = col_tex.image
            w, h = src_img.size[0], src_img.size[1]
            if w <= 0 or h <= 0:
                continue
            px = np.array(src_img.pixels[:], dtype=np.float32).reshape((h, w, 4))
            rgb = px[:, :, :3].copy()

            if mode == "oak_real":
                green_mask = np.clip((rgb[:, :, 1] - np.maximum(rgb[:, :, 0], rgb[:, :, 2])) * 6.5 + 0.25, 0.0, 1.0)
                foliage = np.stack(
                    [
                        np.clip(rgb[:, :, 0] * 0.95 + 0.02, 0.0, 1.0),
                        np.clip(rgb[:, :, 1] * 1.28 + 0.04, 0.0, 1.0),
                        np.clip(rgb[:, :, 2] * 0.82, 0.0, 1.0),
                    ],
                    axis=-1,
                )
                bark = np.stack(
                    [
                        np.clip(rgb[:, :, 0] * 1.14 + 0.02, 0.0, 1.0),
                        np.clip(rgb[:, :, 1] * 1.04 + 0.01, 0.0, 1.0),
                        np.clip(rgb[:, :, 2] * 0.86, 0.0, 1.0),
                    ],
                    axis=-1,
                )
                rgb = foliage * green_mask[:, :, None] + bark * (1.0 - green_mask[:, :, None])
            elif mode == "oak_mech":
                green_mask = np.clip((rgb[:, :, 1] - rgb[:, :, 0] * 0.96) * 7.5 + 0.20, 0.0, 1.0)
                luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
                l_mod = np.clip(0.55 + 1.15 * luma, 0.35, 1.35)
                verdigris = np.stack(
                    [
                        np.clip(0.32 * l_mod, 0.0, 1.0),
                        np.clip(0.74 * l_mod, 0.0, 1.0),
                        np.clip(0.62 * l_mod, 0.0, 1.0),
                    ],
                    axis=-1,
                )
                copper_bark = np.stack(
                    [
                        np.clip(0.84 * l_mod, 0.0, 1.0),
                        np.clip(0.56 * l_mod, 0.0, 1.0),
                        np.clip(0.30 * l_mod, 0.0, 1.0),
                    ],
                    axis=-1,
                )
                rgb = verdigris * green_mask[:, :, None] + copper_bark * (1.0 - green_mask[:, :, None])
                # Ngắt map ORM cũ (vốn non-metallic) để bật ánh kim đồng xanh / ống đồng rõ rệt
                for inp_nm in ("Metallic", "Roughness"):
                    if inp_nm in bsdf.inputs:
                        for lk in list(bsdf.inputs[inp_nm].links):
                            nt.links.remove(lk)
                bsdf.inputs["Metallic"].default_value = 0.74
                bsdf.inputs["Roughness"].default_value = 0.42
            elif mode == "thatch_real":
                warm_mask = np.clip((rgb[:, :, 0] - rgb[:, :, 2]) * 4.8 + 0.25, 0.0, 1.0)
                straw = np.stack(
                    [
                        np.clip(rgb[:, :, 0] * 1.26 + 0.05, 0.0, 1.0),
                        np.clip(rgb[:, :, 1] * 1.10 + 0.03, 0.0, 1.0),
                        np.clip(rgb[:, :, 2] * 0.72, 0.0, 1.0),
                    ],
                    axis=-1,
                )
                stone = np.stack(
                    [
                        np.clip(rgb[:, :, 0] * 1.05, 0.0, 1.0),
                        np.clip(rgb[:, :, 1] * 1.05, 0.0, 1.0),
                        np.clip(rgb[:, :, 2] * 1.00, 0.0, 1.0),
                    ],
                    axis=-1,
                )
                rgb = straw * warm_mask[:, :, None] + stone * (1.0 - warm_mask[:, :, None])
            elif mode == "chest_real":
                cyan_mask = np.clip((rgb[:, :, 2] - rgb[:, :, 0]) * 3.8 + (rgb[:, :, 1] - rgb[:, :, 0]) * 2.2, 0.0, 1.0)
                rgb[:, :, 0] = np.clip(rgb[:, :, 0] * 1.08, 0.0, 1.0)
                rgb[:, :, 1] = np.clip(rgb[:, :, 1] * (1.06 + 0.22 * cyan_mask), 0.0, 1.0)
                rgb[:, :, 2] = np.clip(rgb[:, :, 2] * (1.02 + 0.30 * cyan_mask), 0.0, 1.0)
                if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
                    emit_arr = np.stack(
                        [0.18 * cyan_mask, 0.78 * cyan_mask, 0.92 * cyan_mask],
                        axis=-1,
                    )
                    emit_img = kit.save_np_img(
                        emit_arr,
                        kit.BAKED_DIR / f"SSA_chest_sculpt_emit_{tag}_{slot_idx}.jpg",
                        is_data=False,
                    )
                    enode = nt.nodes.new("ShaderNodeTexImage")
                    enode.image = emit_img
                    nt.links.new(enode.outputs["Color"], bsdf.inputs["Emission Color"])
                    bsdf.inputs["Emission Strength"].default_value = 0.38

            new_col_img = kit.save_np_img(
                rgb,
                kit.BAKED_DIR / f"SSA_sculpt_{mode}_{tag}_{slot_idx}_Col.jpg",
                is_data=False,
            )
            col_tex.image = new_col_img


# ---------------- Tiện ích hình học & nhập Sculpt TRELLIS.2 ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
    if parent is not None:
        e.parent = parent
    return e


def _finish(
    ctx: Ctx,
    bm,
    name: str,
    mat: str,
    parent,
    uv_scale: float = 0.34,
    smooth: bool = False,
    location=(0.0, 0.0, 0.0),
    rotation=(0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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


def box(ctx: Ctx, name: str, center, size, mat: str, parent, rot=(0.0, 0.0, 0.0), bevel=0.02, uv=0.34):
    obj = kit.add_beveled_box(ctx.scene, name, center, size, ctx.mats[mat], parent, rot_xyz=rot, bevel=bevel, uv_scale=uv)
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = rot
    return obj


def prism(
    ctx: Ctx,
    name: str,
    sides: int,
    r_out: float,
    z0: float,
    z1: float,
    mat: str,
    parent,
    r_in: float = 0.0,
    r_top: float | None = None,
    rot: float = 0.0,
    bevel: float = 0.02,
    uv: float = 0.30,
    xy: tuple[float, float] = (0.0, 0.0),
):
    obj = kit.add_prism_ring(
        ctx.scene,
        name,
        r_out,
        r_in,
        z0,
        z1,
        sides=sides,
        bevel=bevel,
        rot_offset=rot,
        r_outer_top=r_top,
        r_inner_top=None if r_top is None else (r_in if r_in > 0 else 0.0),
    )
    obj.rotation_mode = "XYZ"
    obj.location.x = xy[0]
    obj.location.y = xy[1]
    kit.apply_box_uv_and_mat(obj, ctx.mats[mat], uv_scale=uv)
    obj.parent = parent
    return obj


def _clamp_local_verts_inside_dome(
    mesh: bpy.types.Mesh,
    holder_pos: tuple[float, float, float],
    holder_rot_xyz: tuple[float, float, float],
    r_clear: float = 33.10,
    h_clear: float = 31.10,
) -> None:
    """Ép mượt các đỉnh tán lá ở rìa luôn nằm gọn bên trong lòng vòm kính bán cầu (`DOME_R = 34, DOME_H = 32`)."""
    rot_m = Matrix.Identity(3)
    for ax_nm, ang in zip(("X", "Y", "Z"), holder_rot_xyz):
        rot_m = Matrix.Rotation(ang, 3, ax_nm) @ rot_m
    inv_rot = rot_m.inverted()
    hp = Vector(holder_pos)
    changed = False
    for v in mesh.vertices:
        w = hp + rot_m @ v.co
        dz = max(0.0, w.z - BASE_Z1)
        ell = math.sqrt((w.x / r_clear) ** 2 + (w.y / r_clear) ** 2 + (dz / h_clear) ** 2)
        if ell > 1.0:
            inv_e = 1.0 / ell
            w_clamped = Vector((w.x * inv_e, w.y * inv_e, BASE_Z1 + dz * inv_e))
            v.co = inv_rot @ (w_clamped - hp)
            changed = True
    if changed:
        mesh.update()


def find_sculpt_path(ctx: Ctx, stem: str) -> Path | None:
    for d in ctx.parts_dirs:
        p = d / f"{stem}.glb"
        if p.is_file() and p.stat().st_size > 1024:
            return p
    return None


def import_sculpt(
    ctx: Ctx,
    stem: str,
    name: str,
    parent: bpy.types.Object,
    target_pos: tuple[float, float, float],
    target_height: float,
    rot_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0),
    fallback_mat: str | None = None,
    target_xy_span: float | None = None,
    independent_xy: bool = False,
    clamp_inside_dome: bool = False,
    color_grade_mode: str | None = None,
    max_emit: float | None = None,
    max_tris: int | None = None,
) -> list[bpy.types.Object]:
    """Nạp mesh TRELLIS.2 `.glb`:
    - Ép `rotation_mode = 'XYZ'` TRƯỚC khi gán `rotation_euler` (Luật L8).
    - Nướng trực tiếp ma trận dịch tâm + tỷ lệ vào toạ độ đỉnh mesh (`o.data.transform`) để
      `holder.scale == (1.0, 1.0, 1.0)` — vĩnh viễn triệt tiêu lỗi nổ scale cha-con!
    """
    glb = find_sculpt_path(ctx, stem)
    if glb is None:
        return []
    before = set(ctx.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    imported = [o for o in ctx.scene.objects if o not in before]
    meshes = [o for o in imported if o.type == "MESH"]
    if not meshes:
        for o in imported:
            bpy.data.objects.remove(o, do_unlink=True)
        return []

    if max_tris is not None:
        cur_tris = 0
        for o in meshes:
            o.data.calc_loop_triangles()
            cur_tris += len(o.data.loop_triangles)
        if cur_tris > max_tris and cur_tris > 0:
            ratio = max(0.10, float(max_tris) / float(cur_tris))
            for o in meshes:
                mod = o.modifiers.new(name="SSA_Decimate", type="DECIMATE")
                mod.ratio = ratio
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.modifier_apply(modifier=mod.name)

    bpy.context.view_layer.update()
    bmin = Vector((1e9, 1e9, 1e9))
    bmax = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for corner in o.bound_box:
            w = o.matrix_world @ Vector(corner)
            bmin.x, bmin.y, bmin.z = min(bmin.x, w.x), min(bmin.y, w.y), min(bmin.z, w.z)
            bmax.x, bmax.y, bmax.z = max(bmax.x, w.x), max(bmax.y, w.y), max(bmax.z, w.z)

    cur_h = max(bmax.z - bmin.z, 1e-4)
    cur_xy = max(bmax.x - bmin.x, bmax.y - bmin.y, 1e-4)
    sz = target_height / cur_h
    if target_xy_span is not None:
        sxy = target_xy_span / cur_xy
        if not independent_xy:
            s_uni = min(sz, sxy)
            sx = sy = sz = s_uni
        else:
            sx = sy = sxy
    else:
        sx = sy = sz

    cx = 0.5 * (bmin.x + bmax.x)
    cy = 0.5 * (bmin.y + bmax.y)
    cz = bmin.z
    bake_mat = Matrix.Diagonal((sx, sy, sz, 1.0)) @ Matrix.Translation((-cx, -cy, -cz))

    holder = bpy.data.objects.new(name, None)
    ctx.scene.collection.objects.link(holder)
    holder.rotation_mode = "XYZ"
    holder.location = (0.0, 0.0, 0.0)
    holder.rotation_euler = (0.0, 0.0, 0.0)
    holder.scale = (1.0, 1.0, 1.0)

    for idx, o in enumerate(meshes):
        mw = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(bake_mat @ mw)
        if clamp_inside_dome:
            _clamp_local_verts_inside_dome(o.data, target_pos, rot_xyz)
        o.data.update()
        o.matrix_world = Matrix.Identity(4)
        o.rotation_mode = "XYZ"
        o.location = (0.0, 0.0, 0.0)
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.scale = (1.0, 1.0, 1.0)
        o.name = f"{name}_mesh_{idx}"
        if fallback_mat and not o.data.materials:
            kit.apply_box_uv_and_mat(o, ctx.mats[fallback_mat], uv_scale=0.45)
        o.parent = holder

    for o in imported:
        if o not in meshes and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    if color_grade_mode:
        _grade_imported_sculpt_material(meshes, color_grade_mode, name)
    if max_emit is not None:
        clamp_imported_emissions(meshes, max_emit)

    holder.scale = (1.0, 1.0, 1.0)
    holder.rotation_mode = "XYZ"
    holder.rotation_euler = rot_xyz
    holder.location = target_pos
    holder.parent = parent
    return [holder] + meshes


# ---------------- Tiện ích khắc Cổ ngữ Elder Futhark sắc nét ----------------

def add_futhark_glyphs_to_bm(
    bm: bmesh.types.BMesh,
    r_mid: float,
    z_base: float,
    n_glyphs: int,
    glyph_radial_h: float,
    glyph_tang_w: float,
    stroke_w: float,
    stroke_thick: float,
    ang_start: float = 0.0,
    ang_span: float = 2.0 * math.pi,
    local_origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    local_rot_z: float = 0.0,
) -> None:
    """Dựng các nét chữ cổ ngữ Elder Futhark nổi sắc cạnh dọc theo cung tròn `ang_start .. ang_start + ang_span`."""
    ox, oy, oz = local_origin
    cr, sr = math.cos(-local_rot_z), math.sin(-local_rot_z)

    def to_local(wx: float, wy: float, wz: float) -> Vector:
        dx, dy = wx - ox, wy - oy
        return Vector((dx * cr - dy * sr, dx * sr + dy * cr, wz - oz))

    for idx in range(n_glyphs):
        ang = ang_start + ang_span * (idx + 0.5) / max(1, n_glyphs)
        ca, sa = math.cos(ang), math.sin(ang)
        rx_u, ry_u = ca, sa
        tx_u, ty_u = -sa, ca
        cx, cy = r_mid * ca, r_mid * sa
        strokes = FUTHARK_GLYPHS[idx % len(FUTHARK_GLYPHS)]
        for x0, y0, x1, y1 in strokes:
            # y_glyph hướng xuyên tâm (ngoài/trong), x_glyph hướng tiếp tuyến quanh vành
            p0x = cx + rx_u * (y0 * glyph_radial_h) + tx_u * (x0 * glyph_tang_w)
            p0y = cy + ry_u * (y0 * glyph_radial_h) + ty_u * (x0 * glyph_tang_w)
            p1x = cx + rx_u * (y1 * glyph_radial_h) + tx_u * (x1 * glyph_tang_w)
            p1y = cy + ry_u * (y1 * glyph_radial_h) + ty_u * (x1 * glyph_tang_w)
            vx, vy = p1x - p0x, p1y - p0y
            ln = max(math.hypot(vx, vy), 1e-4)
            nx_p, ny_p = -vy / ln * (stroke_w * 0.5), vx / ln * (stroke_w * 0.5)
            ex_p, ey_p = vx / ln * (stroke_w * 0.35), vy / ln * (stroke_w * 0.35)
            corners_xy = [
                (p0x - ex_p - nx_p, p0y - ey_p - ny_p),
                (p1x + ex_p - nx_p, p1y + ey_p - ny_p),
                (p1x + ex_p + nx_p, p1y + ey_p + ny_p),
                (p0x - ex_p + nx_p, p0y - ey_p + ny_p),
            ]
            vb = [bm.verts.new(to_local(px, py, z_base)) for px, py in corners_xy]
            vt = [bm.verts.new(to_local(px, py, z_base + stroke_thick)) for px, py in corners_xy]
            bm.faces.new([vt[0], vt[1], vt[2], vt[3]])
            bm.faces.new([vb[3], vb[2], vb[1], vb[0]])
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([vb[k], vb[kn], vt[kn], vt[k]])


def add_arc_band_to_bm(
    bm: bmesh.types.BMesh,
    r_in: float,
    r_out: float,
    z0: float,
    z1: float,
    ang0: float,
    ang1: float,
    segs: int = 8,
    local_origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    local_rot_z: float = 0.0,
) -> None:
    """Dựng 1 cung vành khăn kín từ `ang0` tới `ang1` trong hệ trục cục bộ `(local_origin, local_rot_z)`."""
    ox, oy, oz = local_origin
    cr, sr = math.cos(-local_rot_z), math.sin(-local_rot_z)

    def to_local(wx: float, wy: float, wz: float) -> Vector:
        dx, dy = wx - ox, wy - oy
        return Vector((dx * cr - dy * sr, dx * sr + dy * cr, wz - oz))

    bi, bo, ti, to = [], [], [], []
    for s in range(segs + 1):
        a = ang0 + (ang1 - ang0) * (s / segs)
        ca, sa = math.cos(a), math.sin(a)
        bi.append(bm.verts.new(to_local(r_in * ca, r_in * sa, z0)))
        bo.append(bm.verts.new(to_local(r_out * ca, r_out * sa, z0)))
        ti.append(bm.verts.new(to_local(r_in * ca, r_in * sa, z1)))
        to.append(bm.verts.new(to_local(r_out * ca, r_out * sa, z1)))
    for s in range(segs):
        bm.faces.new([ti[s], to[s], to[s + 1], ti[s + 1]])
        bm.faces.new([bi[s + 1], bo[s + 1], bo[s], bi[s]])
        bm.faces.new([bo[s], bo[s + 1], to[s + 1], to[s]])
        bm.faces.new([bi[s + 1], bi[s], ti[s], ti[s + 1]])
    bm.faces.new([bi[0], bo[0], to[0], ti[0]])
    bm.faces.new([bo[-1], bi[-1], ti[-1], to[-1]])


# ---------------- 1. Đĩa Đế Ø 72 m, Gò Cỏ & Hai Vòng Cổ Ngữ Futhark Sắc Nét ----------------

def build_base_and_rune_rings(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    grp = group(ctx, "SSA_base_grp", parent)

    # Thân đĩa đế Ø 72 m (128 cạnh, dày 2.0 m) + vành đồng cổ ngoài cùng + rãnh đá đen đỡ cổ ngữ
    prism(ctx, "SSA_base_disc", 128, BASE_R, BASE_Z0, BASE_Z1, "base_stone", grp, bevel=0.05, uv=0.22)
    prism(ctx, "SSA_base_bronze_rim", 128, BASE_R + 0.05, BASE_Z0 + 0.08, BASE_Z1 + 0.09, "base_bronze_rim", grp, r_in=35.42, bevel=0.03)
    prism(ctx, "SSA_outer_rune_bed", 128, 35.42, BASE_Z1 - 0.02, BASE_Z1 + 0.04, "rune_bed", grp, r_in=33.92, bevel=0.015, uv=0.28)
    prism(ctx, "SSA_base_inner_curb", 128, 33.94, BASE_Z1 - 0.10, BASE_Z1 + 0.11, "base_bronze_rim", grp, r_in=33.58, bevel=0.02)

    # Dải cổ ngữ ngoài cùng (`SSA_rune_ring_outer`, R = 34.08 .. 35.28 m, emission <= 0.4):
    # Gồm 2 đường viền mảnh phát sáng + 80 ký tự cổ ngữ Elder Futhark tách nét sắc sảo đúng Concept!
    bm_ro = bmesh.new()
    add_arc_band_to_bm(bm_ro, 35.22, 35.33, BASE_Z1 + 0.035, BASE_Z1 + 0.085, 0.0, 2.0 * math.pi, segs=128)
    add_arc_band_to_bm(bm_ro, 34.04, 34.15, BASE_Z1 + 0.035, BASE_Z1 + 0.085, 0.0, 2.0 * math.pi, segs=128)
    add_futhark_glyphs_to_bm(
        bm_ro,
        r_mid=34.68,
        z_base=BASE_Z1 + 0.038,
        n_glyphs=84,
        glyph_radial_h=0.88,
        glyph_tang_w=0.68,
        stroke_w=0.10,
        stroke_thick=0.055,
    )
    _finish(ctx, bm_ro, "SSA_rune_ring_outer", "rune_glow", grp, uv_scale=0.55)
    prism(ctx, "SSA_outer_gold_hairline", 128, 35.40, BASE_Z1 + 0.04, BASE_Z1 + 0.085, "rune_gold_line", grp, r_in=35.33, bevel=0.005)

    # Gò cỏ tự nhiên (R = 33.75 m, nâng nhẹ về tâm SANCTUM_Z = 3.05 m)
    bm_g = bmesh.new()
    n_seg, n_rings = 96, 18
    ring_verts = []
    center_v = bm_g.verts.new((0.0, 0.0, SANCTUM_Z))
    for ir in range(1, n_rings + 1):
        rr = 33.75 * (ir / n_rings)
        row = []
        for iseg in range(n_seg):
            ang = 2.0 * math.pi * iseg / n_seg
            px, py = rr * math.cos(ang), rr * math.sin(ang)
            undul = 0.07 * math.sin(3.0 * ang + 0.5) * math.sin(math.pi * ir / n_rings)
            pz = ground_height_at(rr) + undul
            row.append(bm_g.verts.new((px, py, pz)))
        ring_verts.append(row)
    for iseg in range(n_seg):
        jn = (iseg + 1) % n_seg
        bm_g.faces.new([center_v, ring_verts[0][iseg], ring_verts[0][jn]])
    for ir in range(n_rings - 1):
        for iseg in range(n_seg):
            jn = (iseg + 1) % n_seg
            bm_g.faces.new([ring_verts[ir][iseg], ring_verts[ir + 1][iseg], ring_verts[ir + 1][jn], ring_verts[ir][jn]])
    _finish(ctx, bm_g, "SSA_ground_turf", "turf_grass", grp, uv_scale=0.18, smooth=True)

    # Vòng cổ ngữ Futhark trong ôm quanh lòng vòng cự thạch (`R = 13.1 m` + vòng vàng đồng tâm `R = 10.6 m` & vòng ngoại `R = 17.2 m`)
    z_in = ground_height_at(INNER_RUNE_R)
    prism(ctx, "SSA_inner_rune_bed", 96, INNER_RUNE_R + 0.68, z_in - 0.08, z_in + 0.08, "rune_bed", grp, r_in=INNER_RUNE_R - 0.68, bevel=0.015)
    bm_ri = bmesh.new()
    add_arc_band_to_bm(bm_ri, INNER_RUNE_R + 0.54, INNER_RUNE_R + 0.63, z_in + 0.075, z_in + 0.125, 0.0, 2.0 * math.pi, segs=96)
    add_arc_band_to_bm(bm_ri, INNER_RUNE_R - 0.63, INNER_RUNE_R - 0.54, z_in + 0.075, z_in + 0.125, 0.0, 2.0 * math.pi, segs=96)
    add_futhark_glyphs_to_bm(
        bm_ri,
        r_mid=INNER_RUNE_R,
        z_base=z_in + 0.078,
        n_glyphs=56,
        glyph_radial_h=0.80,
        glyph_tang_w=0.60,
        stroke_w=0.085,
        stroke_thick=0.05,
    )
    _finish(ctx, bm_ri, "SSA_rune_ring_inner", "rune_glow", grp, uv_scale=0.50)

    # Vòng chỉ vàng ấm bên trong lòng thánh địa & vòng cổ ngữ mảnh bao ngoài chân cự thạch đúng Concept
    z_gold = ground_height_at(10.5)
    prism(ctx, "SSA_sanctum_gold_circle", 96, 10.62, z_gold + 0.05, z_gold + 0.105, "rune_gold_line", grp, r_in=10.48, bevel=0.006)
    z_outer_stone_rune = ground_height_at(17.1)
    bm_rs = bmesh.new()
    add_arc_band_to_bm(bm_rs, 17.52, 17.61, z_outer_stone_rune + 0.055, z_outer_stone_rune + 0.10, 0.0, 2.0 * math.pi, segs=96)
    add_futhark_glyphs_to_bm(
        bm_rs,
        r_mid=17.05,
        z_base=z_outer_stone_rune + 0.058,
        n_glyphs=64,
        glyph_radial_h=0.68,
        glyph_tang_w=0.52,
        stroke_w=0.075,
        stroke_thick=0.045,
    )
    _finish(ctx, bm_rs, "SSA_stonehenge_outer_runes", "rune_glow", grp, uv_scale=0.50)

    # Lối mòn đất nện nối sân giếng giữa hai nhà chữ nhật vào cổng vòng cự thạch
    bm_path = bmesh.new()
    path_spines = [
        [polar_xy(1.0, r) for r in (13.8, 17.2, 20.6, 24.0, 27.5, 31.2)],
        [polar_xy(-36.0 + 9.0 * k, 26.5) for k in range(9)],
    ]
    for spine in path_spines:
        prev_pair = None
        for idx, (px, py) in enumerate(spine):
            if idx + 1 < len(spine):
                nx, ny = spine[idx + 1]
            else:
                nx, ny = px + (px - spine[idx - 1][0]), py + (py - spine[idx - 1][1])
            dx, dy = nx - px, ny - py
            ln = max(math.hypot(dx, dy), 1e-4)
            ux, uy = -dy / ln, dx / ln
            hw = 1.25
            rr_l = math.hypot(px - ux * hw, py - uy * hw)
            rr_r = math.hypot(px + ux * hw, py + uy * hw)
            vl = bm_path.verts.new((px - ux * hw, py - uy * hw, ground_height_at(rr_l) + 0.055))
            vr = bm_path.verts.new((px + ux * hw, py + uy * hw, ground_height_at(rr_r) + 0.055))
            if prev_pair is not None:
                bm_path.faces.new([prev_pair[0], prev_pair[1], vr, vl])
            prev_pair = (vl, vr)
    _finish(ctx, bm_path, "SSA_village_path", "dirt_path", grp, uv_scale=0.28, smooth=True)
    return grp


# ---------------- 2. Vòng Cự Thạch Stonehenge Ø 30 m (14 Trụ Sarsen Hùng Vĩ + 6 Đá Ngang Cong) ----------------

def _build_world_sarsen_pillar(
    ctx: Ctx,
    name: str,
    pos_xyz: tuple[float, float, float],
    tangential_w: float,
    radial_d: float,
    height: float,
    angle_rad: float,
    parent: bpy.types.Object,
    seed: float,
    slotted_clockwork: bool = False,
) -> bpy.types.Object:
    """Trụ cự thạch Sarsen:
    - Bản thật (`slotted_clockwork=False`): đá vôi nứt phong hoá cổ đại.
    - Bản cơ khí (`slotted_clockwork=True`): trụ thép xanh đen vát cạnh công nghiệp có rãnh lõm dọc sâu lộ chuỗi bánh răng đồng.
    """
    bm = bmesh.new()
    nx, ny, nz = (4, 6, 10) if slotted_clockwork else (4, 4, 9)
    grid = []
    for iz in range(nz + 1):
        tz = iz / nz
        taper = 1.0 - (0.06 if slotted_clockwork else 0.11) * (tz ** 0.90)
        edge_fade = math.sin(tz * math.pi) ** 0.45
        layer = []
        for iy in range(ny + 1):
            ty = iy / ny - 0.5
            row = []
            for ix in range(nx + 1):
                tx = ix / nx - 0.5
                px = tx * radial_d * taper
                py = ty * tangential_w * taper
                pz = tz * height
                corner = max(0.0, abs(tx) + abs(ty) - 0.78)
                px *= 1.0 - 0.26 * corner
                py *= 1.0 - 0.26 * corner
                if slotted_clockwork:
                    # Khắc rãnh dọc mặt ngoài (+X cục bộ) từ tz = 0.20 .. 0.84 để chuỗi bánh răng mặt trụ nằm gọn trong hốc
                    if tx > 0.15 and abs(ty) < 0.26 and 0.18 <= tz <= 0.85:
                        px -= 0.42 * radial_d
                else:
                    n_val = mb.fbm3(px * 2.1, py * 2.1, pz * 1.6, seed)
                    px += n_val * 0.045 * radial_d * (0.40 + 0.60 * edge_fade)
                    py += mb.fbm3(py * 2.4, px * 2.0, pz * 1.8, seed + 4.1) * 0.045 * tangential_w * (0.40 + 0.60 * edge_fade)
                    if iz == nz:
                        pz += mb.fbm3(px * 2.5, py * 2.5, 2.5, seed + 7.7) * 0.06
                row.append(bm.verts.new((px, py, pz)))
            layer.append(row)
        grid.append(layer)

    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new([grid[0][iy][ix], grid[0][iy + 1][ix], grid[0][iy + 1][ix + 1], grid[0][iy][ix + 1]])
            bm.faces.new([grid[nz][iy][ix], grid[nz][iy][ix + 1], grid[nz][iy + 1][ix + 1], grid[nz][iy + 1][ix]])
    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new([grid[iz][0][ix], grid[iz][0][ix + 1], grid[iz + 1][0][ix + 1], grid[iz + 1][0][ix]])
            bm.faces.new([grid[iz][ny][ix + 1], grid[iz][ny][ix], grid[iz + 1][ny][ix], grid[iz + 1][ny][ix + 1]])
        for iy in range(ny):
            bm.faces.new([grid[iz][iy + 1][0], grid[iz][iy][0], grid[iz + 1][iy][0], grid[iz + 1][iy + 1][0]])
            bm.faces.new([grid[iz][iy][nx], grid[iz][iy + 1][nx], grid[iz + 1][iy + 1][nx], grid[iz + 1][iy][nx]])

    return _finish(
        ctx,
        bm,
        name,
        "sarsen_stone",
        parent,
        uv_scale=0.34,
        smooth=not slotted_clockwork,
        location=pos_xyz,
        rotation=(0.0, 0.0, angle_rad),
    )


def _build_world_curved_lintel(
    ctx: Ctx,
    name: str,
    radius: float,
    ang0_rad: float,
    ang1_rad: float,
    z_bot: float,
    radial_w: float,
    height: float,
    parent: bpy.types.Object,
    seed: float,
    clean_metal: bool = False,
) -> bpy.types.Object:
    """Đá ngang cong (curved sarsen lintel) đặt trên đỉnh cặp trụ trilithon trong toạ độ thế giới (X, Y, Z)."""
    bm = bmesh.new()
    n_arc, n_rad, n_z = 10, 4, 4
    grid = []
    for iz in range(n_z + 1):
        tz = iz / n_z
        layer = []
        for ir in range(n_rad + 1):
            tr = ir / n_rad - 0.5
            row = []
            for ia in range(n_arc + 1):
                ta = ia / n_arc
                ang = ang0_rad + (ang1_rad - ang0_rad) * ta
                rr = radius + tr * radial_w
                wx, wy = rr * math.cos(ang), rr * math.sin(ang)
                wz = z_bot + tz * height
                end_ch = max(0.0, abs(ta - 0.5) * 2.0 - 0.82) * 0.12
                if not clean_metal:
                    rr_adj = rr + mb.fbm3(wx * 2.2, wy * 2.2, wz * 2.0, seed) * 0.04
                    wx, wy = rr_adj * math.cos(ang), rr_adj * math.sin(ang)
                    wz += mb.fbm3(wy * 2.5, wx * 2.5, wz * 1.9, seed + 3.3) * 0.03
                wz -= end_ch * height * (1.0 if tz > 0.5 else -0.4)
                row.append(bm.verts.new((wx, wy, wz)))
            layer.append(row)
        grid.append(layer)

    for ir in range(n_rad):
        for ia in range(n_arc):
            bm.faces.new([grid[0][ir][ia], grid[0][ir + 1][ia], grid[0][ir + 1][ia + 1], grid[0][ir][ia + 1]])
            bm.faces.new([grid[n_z][ir][ia], grid[n_z][ir][ia + 1], grid[n_z][ir + 1][ia + 1], grid[n_z][ir + 1][ia]])
    for iz in range(n_z):
        for ia in range(n_arc):
            bm.faces.new([grid[iz][0][ia], grid[iz][0][ia + 1], grid[iz + 1][0][ia + 1], grid[iz + 1][0][ia]])
            bm.faces.new([grid[iz][n_rad][ia + 1], grid[iz][n_rad][ia], grid[iz + 1][n_rad][ia], grid[iz + 1][n_rad][ia + 1]])
        for ir in range(n_rad):
            bm.faces.new([grid[iz][ir + 1][0], grid[iz][ir][0], grid[iz + 1][ir][0], grid[iz + 1][ir + 1][0]])
            bm.faces.new([grid[iz][ir][n_arc], grid[iz][ir + 1][n_arc], grid[iz + 1][ir + 1][n_arc], grid[iz + 1][ir][n_arc]])

    return _finish(ctx, bm, name, "sarsen_stone", parent, uv_scale=0.34, smooth=not clean_metal)


def build_stonehenge_circle(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    grp = group(ctx, "SSA_stonehenge_grp", parent)
    z_ring = ground_height_at(RING_R) - 0.22

    # 14 trụ sarsen Ø 30 m (cao 11.0 .. 12.8 m hùng vĩ đúng Concept)
    for i, rel_deg in enumerate(SARSEN_REL_DEGS):
        ang = FWD_AZIMUTH + math.radians(rel_deg)
        px, py = RING_R * math.cos(ang), RING_R * math.sin(ang)
        h_i = pillar_height_for(i)
        _build_world_sarsen_pillar(
            ctx,
            f"SSA_sarsen_pillar_{i}",
            (px, py, z_ring),
            tangential_w=2.68,
            radial_d=1.54,
            height=h_i,
            angle_rad=ang,
            parent=grp,
            seed=10.0 + i * 2.7,
            slotted_clockwork=(ctx.is_clockwork and i in CLOCKWORK_GEAR_PILLAR_INDICES),
        )

    # 6 đá ngang cong (curved lintels) trên 6 cặp trilithon
    for j, (d0, d1) in enumerate(LINTEL_SPANS_REL_DEG):
        a0 = FWD_AZIMUTH + math.radians(d0)
        a1 = FWD_AZIMUTH + math.radians(d1)
        h_p = lintel_pillar_height_for(j)
        _build_world_curved_lintel(
            ctx,
            f"SSA_sarsen_lintel_{j}",
            radius=RING_R,
            ang0_rad=a0,
            ang1_rad=a1,
            z_bot=z_ring + h_p - 0.14,
            radial_w=1.66,
            height=1.64,
            parent=grp,
            seed=40.0 + j * 3.1,
            clean_metal=ctx.is_clockwork,
        )

    # Vòng móng ngựa 8 trụ đá xanh (bluestones, cao 4.2–4.8 m nổi rõ bên trong vòng sarsen như Concept)
    z_blue = ground_height_at(11.6) - 0.16
    for k, b_deg in enumerate((-28.0, -64.0, -96.0, -128.0, 28.0, 64.0, 96.0, 128.0)):
        ang = FWD_AZIMUTH + math.radians(b_deg)
        bx, by = 11.6 * math.cos(ang), 11.6 * math.sin(ang)
        _build_world_sarsen_pillar(
            ctx,
            f"SSA_bluestone_{k}",
            (bx, by, z_blue),
            tangential_w=1.22,
            radial_d=0.88,
            height=4.35 + 0.35 * (k % 2),
            angle_rad=ang,
            parent=grp,
            seed=70.0 + k * 1.9,
            slotted_clockwork=ctx.is_clockwork,
        )
    return grp


# ---------------- 3. Đại Thụ Sồi Avalon (cao 28 m, tán Ø 25.8 m) & Bệ Rễ + Rương Bát Giác Trung Tâm ----------------

def _add_tapered_limb(bm, pts: list[tuple[float, float, float]], radii: list[float], segs: int = 8):
    rings = []
    for idx, (pt, rad) in enumerate(zip(pts, radii)):
        p = Vector(pt)
        if idx == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif idx == len(pts) - 1:
            t = (p - Vector(pts[idx - 1])).normalized()
        else:
            t = (Vector(pts[idx + 1]) - Vector(pts[idx - 1])).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        u = t.cross(up).normalized()
        v = u.cross(t).normalized()
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            flute = 1.0 + 0.12 * math.sin(4.0 * ang + idx * 0.7)
            ring.append(bm.verts.new(p + (u * math.cos(ang) + v * math.sin(ang)) * (rad * flute)))
        rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def _build_procedural_avalon_oak(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """Fallback sồi cổ thụ Avalon cao 28.0 m, tán Ø 25.5 m đặt tại OAK_POS = (-7.6, 7.6, SANCTUM_Z)."""
    bm_wood = bmesh.new()
    _add_tapered_limb(
        bm_wood,
        [(0.0, 0.0, -0.35), (-0.30, 0.18, 3.4), (0.35, -0.24, 7.5), (-0.22, 0.15, 11.8), (0.10, -0.12, 16.0), (0.0, 0.0, 19.6)],
        [2.75, 2.15, 1.72, 1.35, 0.95, 0.52],
        segs=12,
    )
    root_angles_deg = (-120.0, -95.0, -70.0, -42.0, -148.0, 148.0, 112.0, 74.0, 36.0, 180.0)
    for k, rdeg in enumerate(root_angles_deg):
        a = math.radians(rdeg)
        reach = 7.4 if -125.0 <= rdeg <= -35.0 else 5.4
        ca, sa = math.cos(a), math.sin(a)
        _add_tapered_limb(
            bm_wood,
            [
                (1.2 * ca, 1.2 * sa, 2.2),
                (2.9 * ca, 2.9 * sa, 1.05 + 0.20 * (k % 2)),
                (0.68 * reach * ca, 0.68 * reach * sa, 0.28),
                (reach * ca, reach * sa, -0.20),
            ],
            [0.78, 0.56, 0.36, 0.16],
            segs=8,
        )
    branch_specs = [
        [(0.1, -0.2, 12.2), (-3.4, -3.0, 16.0), (-6.8, -5.0, 19.4), (-8.8, -5.8, 21.6)],
        [(0.1, -0.1, 12.6), (3.5, -2.9, 16.4), (6.9, -4.8, 19.8), (8.7, -5.5, 21.8)],
        [(-0.2, 0.2, 13.4), (-4.4, 2.2, 17.4), (-7.6, 4.0, 20.8), (-9.2, 4.8, 22.8)],
        [(0.2, 0.2, 13.6), (4.4, 2.4, 17.6), (7.6, 3.9, 21.0), (9.1, 4.6, 23.0)],
        [(0.0, -0.2, 15.0), (0.0, -4.2, 19.0), (0.0, -7.5, 22.4), (0.0, -9.0, 24.0)],
        [(0.0, 0.2, 15.2), (0.0, 3.8, 19.2), (0.0, 6.8, 22.4), (0.0, 8.0, 24.0)],
    ]
    for pts in branch_specs:
        _add_tapered_limb(bm_wood, pts, [0.72, 0.52, 0.32, 0.16], segs=7)

    oak = _finish(
        ctx,
        bm_wood,
        "SSA_avalon_oak",
        "oak_bark",
        parent,
        uv_scale=0.34,
        smooth=True,
        location=OAK_POS,
        rotation=(0.0, 0.0, CAM_FACING_RZ),
    )

    bm_leaf = bmesh.new()
    canopy_blobs = [
        (0.0, 0.0, 25.0, 5.8, 5.4, 2.9),
        (0.0, -5.0, 22.6, 4.8, 4.4, 2.5),
        (0.0, 4.8, 22.8, 4.8, 4.4, 2.5),
        (-6.2, -3.6, 21.4, 4.4, 4.0, 2.3),
        (6.2, -3.6, 21.6, 4.4, 4.0, 2.3),
        (-6.4, 3.2, 22.0, 4.4, 4.0, 2.3),
        (6.4, 3.2, 22.1, 4.4, 4.0, 2.3),
        (-4.0, 0.0, 24.4, 4.4, 4.0, 2.4),
        (4.0, 0.0, 24.5, 4.4, 4.0, 2.4),
    ]
    for idx, (cx, cy, cz, rx, ry, rz) in enumerate(canopy_blobs):
        b0 = bmesh.new()
        bmesh.ops.create_icosphere(b0, subdivisions=2, radius=1.0)
        for v in b0.verts:
            pert = 1.0 + 0.14 * math.sin(4.1 * v.co.x + idx) * math.cos(3.7 * v.co.y - idx)
            v.co = Vector((cx + v.co.x * rx * pert, cy + v.co.y * ry * pert, cz + v.co.z * rz * pert))
        for f in b0.faces:
            bm_leaf.faces.new([bm_leaf.verts.new(v.co) for v in f.verts])
        b0.free()
    canopy = _finish(ctx, bm_leaf, "SSA_avalon_oak_canopy", "oak_leaf", oak, uv_scale=0.30, smooth=True)
    _clamp_local_verts_inside_dome(canopy.data, OAK_POS, (0.0, 0.0, CAM_FACING_RZ))
    return oak


def _build_root_pedestal_under_chest(ctx: Ctx, parent: bpy.types.Object, is_clockwork: bool = False) -> None:
    """Bệ tròn giật 3 cấp Ø 8.8 m + 20 rễ sồi xoắn / ống đồng vòm uốn lượn nâng rương bát giác lên cao 2.65 m đúng Concept."""
    dais_mat = "chest_stone"
    trim_mat = "chest_bronze"
    root_mat = "oak_bark"

    # Bệ đá/đồng 3 bậc tròn ở chân (z_local = -0.18 .. 0.72 m, Ø 8.8 m -> 7.2 m -> 5.6 m)
    prism(ctx, "SSA_chest_dais_0", 48, 4.42, -0.18, 0.24, dais_mat, parent, bevel=0.03, uv=0.28)
    prism(ctx, "SSA_chest_dais_0_rim", 48, 4.48, 0.16, 0.28, trim_mat, parent, r_in=4.22, bevel=0.015)
    prism(ctx, "SSA_chest_dais_1", 48, 3.62, 0.22, 0.50, dais_mat, parent, bevel=0.025, uv=0.28)
    prism(ctx, "SSA_chest_dais_1_rune", 48, 3.66, 0.44, 0.53, "rune_glow", parent, r_in=3.48, bevel=0.008)
    prism(ctx, "SSA_chest_dais_2", 32, 2.75, 0.48, 0.76, dais_mat, parent, bevel=0.025, uv=0.28)

    # Trụ lõi rỗng đỡ mặt bệ rương (để bản cơ khí nhìn xuyên qua khe ống đồng thấy trục đứng & con lắc bên dưới!)
    core_r_out = 1.35 if is_clockwork else 1.75
    core_r_in = 0.98 if is_clockwork else 0.0
    prism(ctx, "SSA_chest_pedestal_core", 16, core_r_out, 0.65, 2.62, dais_mat, parent, r_in=core_r_in, bevel=0.02)

    # 20 rễ sồi cổ thụ vặn xoắn (Real) / ống đồng uốn vòm có bích đồng (Mech) ôm từ vành Ø 8.4 m lên cổ bệ bát giác z = 2.62 m
    bm_roots = bmesh.new()
    n_roots = 20
    for k in range(n_roots):
        a0 = 2.0 * math.pi * k / n_roots
        twist = 0.20 * (1 if k % 2 == 0 else -1)
        r_bot = 4.05 if k % 2 == 0 else 3.55
        z_bot = 0.18 if k % 2 == 0 else 0.42
        pts = [
            (r_bot * math.cos(a0), r_bot * math.sin(a0), z_bot),
            (3.25 * math.cos(a0 + twist * 0.35), 3.25 * math.sin(a0 + twist * 0.35), 0.92 + 0.12 * (k % 3)),
            (2.58 * math.cos(a0 + twist * 0.75), 2.58 * math.sin(a0 + twist * 0.75), 1.82),
            (2.22 * math.cos(a0 + twist), 2.22 * math.sin(a0 + twist), 2.62),
        ]
        radii = [0.22, 0.28, 0.31, 0.26] if not is_clockwork else [0.18, 0.22, 0.24, 0.22]
        _add_tapered_limb(bm_roots, pts, radii, segs=10 if is_clockwork else 8)
    _finish(ctx, bm_roots, "SSA_chest_root_pedestal", root_mat, parent, uv_scale=0.35, smooth=True)

    if is_clockwork:
        # Vòng bích đồng tán đinh kẹp quanh các ống đồng dưới chân bệ rương đúng `clockwork_hero.jpg`
        for k in range(10):
            ang = 2.0 * math.pi * (2 * k) / n_roots + 0.08
            c = prism(ctx, f"SSA_chest_pipe_collar_{k}", 14, 0.31, -0.07, 0.07, trim_mat, parent, bevel=0.01)
            c.rotation_mode = "XYZ"
            c.location = (3.15 * math.cos(ang), 3.15 * math.sin(ang), 1.05)
            c.rotation_euler = (math.sin(ang) * 0.85, -math.cos(ang) * 0.85, 0.0)

    # Đài bát giác chạm khắc đỡ đáy rương tại z_local = 2.52 .. 2.82 m (Ø ~ 5.15 m)
    prism(ctx, "SSA_chest_crown_plinth", 8, 2.58, 2.48, 2.74, dais_mat, parent, rot=math.pi / 8, bevel=0.03)
    prism(ctx, "SSA_chest_crown_rim", 8, 2.66, 2.70, 2.86, trim_mat, parent, r_in=1.92, rot=math.pi / 8, bevel=0.02)


def _build_faceted_blue_crystal(
    ctx: Ctx,
    parent: bpy.types.Object,
    z_base: float,
    height: float = 3.65,
    radius: float = 0.82,
) -> bpy.types.Object:
    """Trụ tinh thể thiên thạch lam đa diện nhọn cao ~3.65 m (`Ø ~ 1.65 m`), kèm 5 mũi pha lê vệ tinh chân đế (`emission <= 0.6`)."""
    bm = bmesh.new()
    specs = [
        (0.0, 0.0, 0.0, radius, height, (0.0, 0.0, 0.18)),
        (-0.52, -0.32, 0.0, radius * 0.44, height * 0.56, (0.14, -0.18, 0.4)),
        (0.52, -0.30, 0.0, radius * 0.42, height * 0.54, (0.12, 0.19, -0.3)),
        (-0.38, 0.46, 0.0, radius * 0.40, height * 0.50, (-0.16, -0.12, 0.9)),
        (0.40, 0.44, 0.0, radius * 0.38, height * 0.48, (-0.15, 0.14, -0.7)),
    ]
    for sx, sy, sz_off, rad, h_s, rot_s in specs:
        b0 = bmesh.new()
        n_sides = 8 if rad > 0.6 else 6
        z_sh = h_s * 0.64
        r_bot = [b0.verts.new((rad * 0.88 * math.cos(2 * math.pi * k / n_sides), rad * 0.88 * math.sin(2 * math.pi * k / n_sides), 0.0)) for k in range(n_sides)]
        r_mid = [b0.verts.new((rad * math.cos(2 * math.pi * k / n_sides + 0.08), rad * math.sin(2 * math.pi * k / n_sides + 0.08), z_sh)) for k in range(n_sides)]
        v_tip = b0.verts.new((0.0, 0.0, h_s))
        b0.faces.new(list(reversed(r_bot)))
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            b0.faces.new([r_bot[k], r_bot[kn], r_mid[kn], r_mid[k]])
            b0.faces.new([r_mid[k], r_mid[kn], v_tip])
        rot_m = Matrix.Rotation(rot_s[2], 3, "Z") @ Matrix.Rotation(rot_s[1], 3, "Y") @ Matrix.Rotation(rot_s[0], 3, "X")
        bmesh.ops.rotate(b0, verts=b0.verts, cent=(0.0, 0.0, 0.0), matrix=rot_m)
        for f in b0.faces:
            bm.faces.new([bm.verts.new(v.co + Vector((sx, sy, z_base + sz_off))) for v in f.verts])
        b0.free()
    return _finish(ctx, bm, "SSA_chest_blue_crystal", "blue_crystal", parent, uv_scale=0.45)


def _build_procedural_octagon_chest(
    ctx: Ctx,
    parent: bpy.types.Object,
    articulated_lid: bool = False,
) -> tuple[bpy.types.Object, bpy.types.Object | None]:
    """Bệ rễ Ø 8.8 m + Rương đá/đồng bát giác Ø 5.0 m + Tinh thể lam nhọn cao 3.65 m (`emission <= 0.6`).
    - Bản thật (`articulated_lid=False`): nắp mở sẵn 100° ở cạnh sau (`z_local` đạt ~8.2 m).
    - Bản cơ khí (`articulated_lid=True`): nắp vòm rỗng `CW_chest_lid` đóng kín ở nhịp 0 (ôm gọn tinh thể cao 3.65 m,
      không xuyên thủng) và mở bản lề `h_lid` đúng 100° ở nhịp 34–42 quanh bản lề sau `(0, +2.22, 4.65)` cục bộ!
    """
    chest_holder = group(ctx, "SSA_octagon_chest", parent)
    chest_holder.rotation_mode = "XYZ"
    chest_holder.location = CHEST_POS
    chest_holder.rotation_euler = (0.0, 0.0, CAM_FACING_RZ)

    _build_root_pedestal_under_chest(ctx, chest_holder, is_clockwork=ctx.is_clockwork)

    # Thân rương bát giác Ø 5.0 m (`z_local = 2.84 .. 4.65 m`, bán kính ngoài 2.48 m, lòng trong 1.82 m)
    prism(ctx, "SSA_chest_floor", 8, 2.42, 2.82, 3.16, "chest_stone", chest_holder, rot=math.pi / 8, bevel=0.025)
    prism(ctx, "SSA_chest_walls", 8, 2.46, 3.14, 4.52, "chest_stone", chest_holder, r_in=1.80, rot=math.pi / 8, bevel=0.03)
    prism(ctx, "SSA_chest_bronze_bot_band", 8, 2.54, 2.84, 3.06, "chest_bronze", chest_holder, r_in=1.82, rot=math.pi / 8, bevel=0.02)
    prism(ctx, "SSA_chest_bronze_top_band", 8, 2.56, 4.38, 4.65, "chest_bronze", chest_holder, r_in=1.76, rot=math.pi / 8, bevel=0.02)
    prism(ctx, "SSA_chest_inner_glow_liner", 8, 1.79, 3.20, 4.56, "chest_inner_glow", chest_holder, r_in=1.68, rot=math.pi / 8, bevel=0.01)
    prism(ctx, "SSA_chest_crystal_socket", 8, 1.18, 3.14, 3.48, "chest_bronze", chest_holder, r_in=0.78, rot=math.pi / 8, bevel=0.015)

    # 8 trụ góc đồng nổi & khoá mặt tiền (-Y cục bộ)
    for k in range(8):
        ang = math.pi / 8 + k * (math.pi / 4)
        box(
            ctx,
            f"SSA_chest_pilaster_{k}",
            (2.40 * math.cos(ang), 2.40 * math.sin(ang), 3.72),
            (0.24, 0.24, 1.38),
            "chest_bronze",
            chest_holder,
            rot=(0.0, 0.0, ang),
            bevel=0.015,
        )
    box(ctx, "SSA_chest_front_clasp", (0.0, -2.38, 4.24), (0.68, 0.22, 0.58), "chest_bronze", chest_holder, bevel=0.02)

    # Tinh thể thiên thạch lam đa diện nhọn cao 3.65 m (`z_local = 3.15 .. 6.80 m`)
    _build_faceted_blue_crystal(ctx, chest_holder, z_base=3.15, height=3.65, radius=0.82)

    if articulated_lid:
        # Nắp vòm bát giác rỗng trong lòng (`z_local = 4.65 .. 6.95 m`) để khi đóng ở nhịp 0 che kín tinh thể cao 6.80 m,
        # và khi mở 100° quanh bản lề sau `(0, +2.22, 4.65)` lộ mặt trong phát sáng ngọc lam cao tới `z_local ~ 8.3 m`!
        lid_grp = group(ctx, "CW_chest_lid", parent)
        lid_grp.rotation_mode = "XYZ"
        lid_grp.location = CHEST_POS
        lid_grp.rotation_euler = (0.0, 0.0, CAM_FACING_RZ)
        prism(ctx, "CW_chest_lid_rim", 8, 2.58, 4.65, 4.92, "chest_bronze", lid_grp, r_in=1.74, rot=math.pi / 8, bevel=0.02)
        prism(ctx, "CW_chest_lid_vault_wall", 8, 2.50, 4.90, 6.62, "chest_stone", lid_grp, r_in=1.72, r_top=1.68, rot=math.pi / 8, bevel=0.025)
        prism(ctx, "CW_chest_lid_inner_glow", 8, 1.73, 4.92, 6.56, "chest_inner_glow", lid_grp, r_in=1.56, rot=math.pi / 8, bevel=0.01)
        prism(ctx, "CW_chest_lid_cap", 8, 1.72, 6.58, 6.94, "chest_bronze", lid_grp, r_top=0.95, rot=math.pi / 8, bevel=0.02)
        return chest_holder, lid_grp

    lid_pivot = group(ctx, "SSA_chest_lid_open", chest_holder)
    lid_pivot.rotation_mode = "XYZ"
    lid_pivot.location = (0.0, 2.22, 4.65)
    lid_pivot.rotation_euler = (math.radians(-100.0), 0.0, 0.0)
    prism(ctx, "SSA_chest_lid_rim", 8, 2.56, 0.0, 0.28, "chest_bronze", lid_pivot, r_in=1.72, rot=math.pi / 8, bevel=0.02, xy=(0.0, -2.22))
    prism(ctx, "SSA_chest_lid_body", 8, 2.48, 0.26, 1.48, "chest_stone", lid_pivot, r_in=1.68, r_top=1.62, rot=math.pi / 8, bevel=0.025, xy=(0.0, -2.22))
    prism(ctx, "SSA_chest_lid_glow_panel", 8, 1.70, 0.20, 1.38, "chest_inner_glow", lid_pivot, rot=math.pi / 8, bevel=0.015, xy=(0.0, -2.22))
    prism(ctx, "SSA_chest_lid_crown", 8, 1.66, 1.44, 1.76, "chest_bronze", lid_pivot, r_top=0.92, rot=math.pi / 8, bevel=0.02, xy=(0.0, -2.22))
    return chest_holder, None


def _build_oak_front_root_buttresses(ctx: Ctx, oak_holder: bpy.types.Object) -> None:
    """Đắp các dải rễ đại thụ bò lan về phía trước + phù điêu bánh xe Celtic cổ khảm giữa hốc rễ đại thụ đúng Concept."""
    bm = bmesh.new()
    root_paths = [
        [(-1.2, -1.8, 3.6), (-2.4, -3.6, 1.85), (-3.5, -5.6, 0.55), (-4.2, -7.2, -0.15)],
        [(1.2, -1.8, 3.6), (2.4, -3.6, 1.85), (3.5, -5.6, 0.55), (4.2, -7.2, -0.15)],
        [(-0.5, -2.1, 2.8), (-0.9, -4.4, 1.10), (-1.2, -6.8, 0.22), (-1.4, -8.4, -0.18)],
        [(0.5, -2.1, 2.8), (0.9, -4.4, 1.10), (1.2, -6.8, 0.22), (1.4, -8.4, -0.18)],
    ]
    for pts in root_paths:
        _add_tapered_limb(bm, pts, [0.68, 0.52, 0.36, 0.18], segs=8)
    _finish(ctx, bm, "SSA_oak_foreground_roots", "oak_bark", oak_holder, uv_scale=0.35, smooth=True)

    if not ctx.is_clockwork:
        # Phù điêu bánh xe đá Celtic tròn Ø 2.9 m nằm trong hốc rễ mặt tiền đại thụ (trong bản Mech chỗ này là 3 bánh răng đồng thật g_oak1..3!)
        wheel = group(ctx, "SSA_oak_root_wheel", oak_holder)
        wheel.rotation_mode = "XYZ"
        wheel.location = (0.0, -3.05, 2.15)
        wheel.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        prism(ctx, "SSA_oak_wheel_rim", 28, 1.45, -0.16, 0.16, "chest_stone", wheel, r_in=1.08, bevel=0.02)
        prism(ctx, "SSA_oak_wheel_hub", 20, 0.48, -0.20, 0.20, "chest_bronze", wheel, bevel=0.015)
        for s_i in range(8):
            sa = s_i * math.pi * 0.25
            box(
                ctx,
                f"SSA_oak_wheel_spoke_{s_i}",
                (0.78 * math.cos(sa), 0.78 * math.sin(sa), 0.0),
                (0.72, 0.16, 0.20),
                "chest_stone",
                wheel,
                rot=(0.0, 0.0, sa),
                bevel=0.01,
            )


def build_avalon_oak_and_chest(
    ctx: Ctx,
    parent: bpy.types.Object,
    articulated_chest: bool = False,
) -> tuple[bpy.types.Object, bpy.types.Object | None]:
    grp = group(ctx, "SSA_sanctum_grp", parent)

    # Đại thụ sồi Avalon lùi về `OAK_POS = (-7.60, 7.60, SANCTUM_Z)`, phóng cao 28.0 m × tán rộng 25.8 m sát đỉnh vòm kính!
    oak_grade = "oak_mech" if ctx.is_clockwork else "oak_real"
    oak_objs = import_sculpt(
        ctx,
        "e7_avalon_oak",
        "SSA_avalon_oak",
        grp,
        target_pos=OAK_POS,
        target_height=28.0,
        rot_xyz=(0.0, 0.0, CAM_FACING_RZ),
        fallback_mat="oak_bark",
        target_xy_span=25.8,
        independent_xy=True,
        clamp_inside_dome=True,
        color_grade_mode=oak_grade,
        max_emit=0.40,
        max_tris=95_000,
    )
    if oak_objs:
        _build_oak_front_root_buttresses(ctx, oak_objs[0])
    else:
        oak_fb = _build_procedural_avalon_oak(ctx, grp)
        _build_oak_front_root_buttresses(ctx, oak_fb)

    # Rương bát giác trung tâm Ø 5.0 m đặt trên bệ rễ xoắn Ø 8.8 m + tinh thể lam nhọn cao 3.65 m
    lid_obj = None
    if not articulated_chest:
        chest_objs = import_sculpt(
            ctx,
            "e7_octagon_chest",
            "SSA_octagon_chest",
            grp,
            target_pos=CHEST_POS,
            target_height=5.55,
            rot_xyz=(0.0, 0.0, CAM_FACING_RZ),
            fallback_mat="chest_stone",
            target_xy_span=5.15,
            independent_xy=True,
            color_grade_mode="chest_real",
            max_emit=0.40,
            max_tris=46_000,
        )
        if chest_objs:
            chest_holder = chest_objs[0]
            # Nâng phần rương sculpt lên đỉnh bệ rễ `z_local = 2.68 m` (tổng chiều cao cụm rương + nắp mở = 8.23 m!)
            for ch in list(chest_holder.children):
                if ch.type == "MESH":
                    ch.data.transform(Matrix.Translation((0.0, 0.0, 2.68)))
                    ch.data.update()
            _build_root_pedestal_under_chest(ctx, chest_holder, is_clockwork=False)
            # Đặt thêm trụ tinh thể lam đa diện nhọn cao 3.70 m sáng rực (`emission = 0.58 <= 0.60`) vươn cao từ lòng rương!
            _build_faceted_blue_crystal(ctx, chest_holder, z_base=3.48, height=3.72, radius=0.80)
        else:
            _build_procedural_octagon_chest(ctx, grp, articulated_lid=False)
    else:
        _, lid_obj = _build_procedural_octagon_chest(ctx, grp, articulated_lid=True)

    return grp, lid_obj


# ---------------- 4. Ngôi Làng Pháp Sư Celtic Tiền Cảnh (Đúng Bố Cục Concept 1:1) ----------------

def _build_procedural_roundhouse(
    ctx: Ctx,
    name: str,
    pos_xyz: tuple[float, float, float],
    diameter: float,
    total_h: float,
    rz: float,
    parent: bpy.types.Object,
    include_thatch_roof: bool = True,
) -> bpy.types.Object:
    """Nhà tròn tường đá/liếp trát vữa, mái tranh hình nón xếp bậc, cửa gỗ ở mặt trước -Y cục bộ."""
    holder = group(ctx, name, parent)
    holder.rotation_mode = "XYZ"
    holder.location = pos_xyz
    holder.rotation_euler = (0.0, 0.0, rz)

    r_wall = diameter * 0.5 * 0.84
    wall_h = total_h * 0.36
    prism(ctx, f"{name}_plinth", 32, r_wall + 0.22, -0.25, 0.95, "stone_wall", holder, bevel=0.03)
    prism(ctx, f"{name}_wall", 32, r_wall, 0.92, wall_h, "wattle_wall", holder, bevel=0.02)

    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        if abs(math.sin(a) + 1.0) < 0.08:
            continue
        box(
            ctx,
            f"{name}_post_{k}",
            ((r_wall + 0.04) * math.cos(a), (r_wall + 0.04) * math.sin(a), wall_h * 0.5),
            (0.16, 0.16, wall_h),
            "timber",
            holder,
            rot=(0.0, 0.0, a),
            bevel=0.01,
        )

    box(ctx, f"{name}_door_frame_l", (-0.58, -r_wall - 0.14, 1.12), (0.20, 0.38, 2.24), "timber", holder, bevel=0.015)
    box(ctx, f"{name}_door_frame_r", (0.58, -r_wall - 0.14, 1.12), (0.20, 0.38, 2.24), "timber", holder, bevel=0.015)
    box(ctx, f"{name}_door_lintel", (0.0, -r_wall - 0.16, 2.28), (1.48, 0.44, 0.24), "timber", holder, bevel=0.015)
    box(ctx, f"{name}_door_leaf", (0.0, -r_wall - 0.05, 1.10), (1.02, 0.12, 2.16), "timber", holder, bevel=0.01)

    if include_thatch_roof:
        r_eave = diameter * 0.5
        cone_h = total_h - (wall_h - 0.25)
        tiers = [
            (wall_h - 0.25, wall_h + cone_h * 0.38, r_eave, r_eave * 0.64),
            (wall_h + cone_h * 0.33, wall_h + cone_h * 0.72, r_eave * 0.68, r_eave * 0.31),
            (wall_h + cone_h * 0.67, total_h, r_eave * 0.35, 0.16),
        ]
        for t_i, (z0, z1, r0, r1) in enumerate(tiers):
            prism(ctx, f"{name}_thatch_tier_{t_i}", 36, r0, z0, z1, "thatch", holder, r_top=r1, bevel=0.03, uv=0.28)
        prism(ctx, f"{name}_smoke_cap", 16, 0.40, total_h - 0.12, total_h + 0.26, "timber", holder, r_in=0.18, bevel=0.015)
    return holder


def _build_rect_thatched_house(
    ctx: Ctx,
    name: str,
    pos_xyz: tuple[float, float, float],
    size_xy: tuple[float, float],
    rz: float,
    parent: bpy.types.Object,
    gable_front: bool = False,
) -> bpy.types.Object:
    """Nhà chữ nhật mái hai dốc:
    - `gable_front=True` (nhà trái trung tâm): tường đá hộc + đầu hồi tam giác & cửa chính quay thẳng ra mặt tiền `-Y`.
    - `gable_front=False` (nhà phải trung tâm): mặt mái nghiêng rộng rơm vàng / tấm đồng sáng quay thẳng ra mặt tiền `-Y`.
    """
    holder = group(ctx, name, parent)
    holder.rotation_mode = "XYZ"
    holder.location = pos_xyz
    holder.rotation_euler = (0.0, 0.0, rz)

    wx, dy = size_xy
    wall_h = 3.25
    apex_z = 6.35
    roof_mat = "chest_bronze" if ctx.is_clockwork else "thatch"
    wall_upper_mat = "stone_wall" if gable_front else "wattle_wall"

    box(ctx, f"{name}_plinth", (0.0, 0.0, 0.55), (wx + 0.28, dy + 0.28, 1.50), "stone_wall", holder, bevel=0.03)
    box(ctx, f"{name}_body", (0.0, 0.0, 1.15 + (wall_h - 1.15) * 0.5), (wx, dy, wall_h - 1.15), wall_upper_mat, holder, bevel=0.025)
    box(ctx, f"{name}_door_frame", (0.0, -dy * 0.5 - 0.06, 1.42), (1.58, 0.24, 2.55), "timber", holder, bevel=0.015)
    box(ctx, f"{name}_door", (0.0, -dy * 0.5 - 0.02, 1.35), (1.22, 0.14, 2.35), "timber", holder, bevel=0.015)

    bm = bmesh.new()
    hx, hy = wx * 0.5 + 0.58, dy * 0.5 + 0.58
    thick = 0.36 if ctx.is_clockwork else 0.44
    if gable_front:
        # Sống nóc chạy dọc trục Y -> đầu hồi tam giác quay về mặt tiền -Y đúng căn nhà trái trong Concept!
        pts = [
            (-hx, -hy, wall_h - 0.22),
            (0.0, -hy, apex_z),
            (hx, -hy, wall_h - 0.22),
            (-hx, hy, wall_h - 0.22),
            (0.0, hy, apex_z),
            (hx, hy, wall_h - 0.22),
        ]
        bot = [bm.verts.new(p) for p in pts]
        top = [bm.verts.new((p[0], p[1], p[2] + thick)) for p in pts]
        for f_idx in ((0, 3, 4, 1), (1, 4, 5, 2)):
            bm.faces.new([top[i] for i in f_idx])
            bm.faces.new([bot[i] for i in reversed(f_idx)])
        perimeter = [(0, 1), (1, 2), (2, 5), (5, 4), (4, 3), (3, 0)]
        for a, b in perimeter:
            bm.faces.new([bot[a], bot[b], top[b], top[a]])
        _finish(ctx, bm, f"{name}_thatch_roof", roof_mat, holder, uv_scale=0.30)

        bm_g = bmesh.new()
        for sy in (-dy * 0.49, dy * 0.49):
            v0 = bm_g.verts.new((-wx * 0.49, sy, wall_h))
            v1 = bm_g.verts.new((wx * 0.49, sy, wall_h))
            v2 = bm_g.verts.new((0.0, sy, apex_z - 0.04))
            bm_g.faces.new([v0, v1, v2] if sy < 0 else [v1, v0, v2])
        _finish(ctx, bm_g, f"{name}_gables", "timber" if not ctx.is_clockwork else "stone_wall", holder, uv_scale=0.34)
    else:
        # Sống nóc chạy dọc trục X -> mặt mái nghiêng rộng quay thẳng về mặt tiền -Y đúng căn nhà phải trong Concept!
        pts = [
            (-hx, -hy, wall_h - 0.22),
            (hx, -hy, wall_h - 0.22),
            (hx, 0.0, apex_z),
            (-hx, 0.0, apex_z),
            (-hx, hy, wall_h - 0.22),
            (hx, hy, wall_h - 0.22),
        ]
        bot = [bm.verts.new(p) for p in pts]
        top = [bm.verts.new((p[0], p[1], p[2] + thick)) for p in pts]
        for f_idx in ((0, 1, 2, 3), (3, 2, 5, 4)):
            bm.faces.new([top[i] for i in f_idx])
            bm.faces.new([bot[i] for i in reversed(f_idx)])
        perimeter = [(0, 1), (1, 2), (2, 5), (5, 4), (4, 3), (3, 0)]
        for a, b in perimeter:
            bm.faces.new([bot[a], bot[b], top[b], top[a]])
        _finish(ctx, bm, f"{name}_thatch_roof", roof_mat, holder, uv_scale=0.30)

        bm_g = bmesh.new()
        for sx in (-wx * 0.49, wx * 0.49):
            v0 = bm_g.verts.new((sx, -dy * 0.49, wall_h))
            v1 = bm_g.verts.new((sx, dy * 0.49, wall_h))
            v2 = bm_g.verts.new((sx, 0.0, apex_z - 0.04))
            bm_g.faces.new([v0, v1, v2] if sx > 0 else [v1, v0, v2])
        _finish(ctx, bm_g, f"{name}_gables", "wattle_wall", holder, uv_scale=0.34)

    if ctx.is_clockwork:
        # Sống nóc & nẹp đồng nổi chia múi trên mái nhà chữ nhật đúng `clockwork_hero.jpg`
        if gable_front:
            box(ctx, f"{name}_ridge_beam", (0.0, 0.0, apex_z + thick + 0.06), (0.24, dy + 1.20, 0.16), "chest_bronze", holder, bevel=0.01)
        else:
            box(ctx, f"{name}_ridge_beam", (0.0, 0.0, apex_z + thick + 0.06), (wx + 1.20, 0.24, 0.16), "chest_bronze", holder, bevel=0.01)
            for rib_x in (-wx * 0.30, 0.0, wx * 0.30):
                box(
                    ctx,
                    f"{name}_roof_rib_{rib_x:+.1f}",
                    (rib_x, -dy * 0.28, (wall_h + apex_z) * 0.5 + thick),
                    (0.14, dy * 0.68, 0.12),
                    "timber",
                    holder,
                    rot=(math.atan2(apex_z - wall_h, dy * 0.5), 0.0, 0.0),
                    bevel=0.01,
                )
    return holder


def _build_natural_flank_tree(
    ctx: Ctx,
    idx: int,
    pos_xyz: tuple[float, float, float],
    height: float,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Cây sồi/táo gai rìa làng có thân gân guốc chia 5 nhánh & 11 cụm tán lá hữu cơ tự nhiên (không dùng cầu trơn)."""
    t_grp = group(ctx, f"SSA_flank_tree_{idx}", parent)
    t_grp.rotation_mode = "XYZ"
    t_grp.location = pos_xyz

    bm_w = bmesh.new()
    _add_tapered_limb(
        bm_w,
        [(0.0, 0.0, -0.20), (0.18, -0.14, height * 0.22), (-0.15, 0.12, height * 0.45), (0.05, -0.06, height * 0.65)],
        [0.52, 0.38, 0.28, 0.16],
        segs=8,
    )
    limbs = [
        [(0.0, 0.0, height * 0.38), (-1.4, -0.9, height * 0.58), (-2.3, -1.4, height * 0.72)],
        [(0.0, 0.0, height * 0.40), (1.5, -0.8, height * 0.60), (2.4, -1.2, height * 0.74)],
        [(0.0, 0.0, height * 0.42), (-1.3, 1.1, height * 0.62), (-2.1, 1.7, height * 0.76)],
        [(0.0, 0.0, height * 0.44), (1.3, 1.0, height * 0.64), (2.0, 1.6, height * 0.78)],
    ]
    for pts in limbs:
        _add_tapered_limb(bm_w, pts, [0.24, 0.16, 0.09], segs=6)
    _finish(ctx, bm_w, f"SSA_flank_trunk_{idx}", "oak_bark", t_grp, uv_scale=0.38, smooth=True)

    bm_l = bmesh.new()
    clusters = [
        (0.0, 0.0, height * 0.84, 1.75, 1.65, 1.15),
        (-1.8, -1.1, height * 0.72, 1.45, 1.35, 0.95),
        (1.9, -0.9, height * 0.74, 1.45, 1.35, 0.95),
        (-1.7, 1.3, height * 0.75, 1.40, 1.30, 0.92),
        (1.6, 1.2, height * 0.76, 1.40, 1.30, 0.92),
        (0.0, -1.8, height * 0.68, 1.28, 1.18, 0.85),
        (0.0, 1.7, height * 0.70, 1.28, 1.18, 0.85),
        (-0.9, 0.0, height * 0.80, 1.35, 1.25, 0.90),
        (0.9, 0.0, height * 0.81, 1.35, 1.25, 0.90),
    ]
    for c_i, (cx, cy, cz, rx, ry, rz) in enumerate(clusters):
        b0 = bmesh.new()
        bmesh.ops.create_icosphere(b0, subdivisions=2, radius=1.0)
        for v in b0.verts:
            n_mod = 1.0 + 0.22 * math.sin(4.7 * v.co.x + c_i + idx) * math.cos(4.3 * v.co.y - c_i)
            v.co = Vector((cx + v.co.x * rx * n_mod, cy + v.co.y * ry * n_mod, cz + v.co.z * rz * n_mod))
        for f in b0.faces:
            bm_l.faces.new([bm_l.verts.new(v.co) for v in f.verts])
        b0.free()
    canopy_ob = _finish(ctx, bm_l, f"SSA_flank_canopy_{idx}", "bush_leaf", t_grp, uv_scale=0.35, smooth=True)
    _clamp_local_verts_inside_dome(canopy_ob.data, pos_xyz, (0.0, 0.0, 0.0), r_clear=32.95, h_clear=30.95)
    return t_grp


def build_celtic_village(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    grp = group(ctx, "SSA_village_grp", parent)

    # 1. 3 nhà tròn mái nón (`SSA_roundhouse_0..2`):
    #    - #0 (cánh trái lớn Ø 11.6 m), #1 (tiền cảnh trái Ø 7.6 m), #2 (cánh phải lớn Ø 11.4 m)
    for idx, rel_deg, rad, diam, h_tot, rz in ROUNDHOUSE_SPECS:
        rx, ry = polar_xy(rel_deg, rad)
        rz_ground = ground_height_at(rad)
        if ctx.is_clockwork:
            # Trong bản cơ khí: dựng thân tròn đá-đồng sạch để phủ mái vảy đồng xếp lớp TĨNH (L3) chuẩn tỷ lệ 1:1
            _build_procedural_roundhouse(
                ctx,
                f"SSA_roundhouse_{idx}",
                (rx, ry, rz_ground),
                diam,
                h_tot,
                rz,
                grp,
                include_thatch_roof=False,
            )
        else:
            imported = import_sculpt(
                ctx,
                "e7_roundhouse_thatch",
                f"SSA_roundhouse_{idx}",
                grp,
                target_pos=(rx, ry, rz_ground - 0.12),
                target_height=h_tot,
                rot_xyz=(0.0, 0.0, rz),
                fallback_mat="thatch",
                target_xy_span=diam,
                independent_xy=True,
                color_grade_mode="thatch_real",
                max_emit=0.40,
                max_tris=22_000,
            )
            if not imported:
                _build_procedural_roundhouse(ctx, f"SSA_roundhouse_{idx}", (rx, ry, rz_ground), diam, h_tot, rz, grp)

    # Nhà chòi tròn nhỏ đối xứng ở tiền cảnh phải (`SSA_village_cottage_front`, giữ đúng `count("SSA_roundhouse_") == 3`)
    fc_deg, fc_rad, fc_diam, fc_h, fc_rz = FRONT_COTTAGE_SPEC
    fcx, fcy = polar_xy(fc_deg, fc_rad)
    _build_procedural_roundhouse(
        ctx,
        "SSA_village_cottage_front",
        (fcx, fcy, ground_height_at(fc_rad)),
        fc_diam,
        fc_h,
        fc_rz,
        grp,
        include_thatch_roof=not ctx.is_clockwork,
    )

    # 2. 2 nhà chữ nhật mái rơm vàng / tấm đồng đứng ngay chính diện tiền cảnh (trái: đầu hồi cửa đá; phải: mái dốc ngang)
    hx0, hy0 = polar_xy(-10.5, 23.6)
    _build_rect_thatched_house(
        ctx,
        "SSA_rect_house_0",
        (hx0, hy0, ground_height_at(23.6)),
        (6.6, 8.2),
        CAM_FACING_RZ - math.radians(6.0),
        grp,
        gable_front=True,
    )
    hx1, hy1 = polar_xy(13.5, 23.4)
    _build_rect_thatched_house(
        ctx,
        "SSA_rect_house_1",
        (hx1, hy1, ground_height_at(23.4)),
        (8.4, 6.2),
        CAM_FACING_RZ + math.radians(10.0),
        grp,
        gable_front=False,
    )

    # 3. 1 lán nhỏ (4.2 × 3.2 m) ở tiền cảnh phải (ngay giữa chòi tròn nhỏ và nhà tròn lớn cánh phải đúng Concept)
    sx, sy = polar_xy(34.5, 28.5)
    sz = ground_height_at(28.5)
    shed = group(ctx, "SSA_small_shed", grp)
    shed.rotation_mode = "XYZ"
    shed.location = (sx, sy, sz)
    shed.rotation_euler = (0.0, 0.0, CAM_FACING_RZ + math.radians(22.0))
    for px in (-1.85, 1.85):
        for py in (-1.35, 1.35):
            box(ctx, f"SSA_shed_post_{px:+.1f}_{py:+.1f}", (px, py, 1.35), (0.18, 0.18, 2.70), "timber", shed, bevel=0.01)
    box(ctx, "SSA_shed_back_wall", (0.0, 1.35, 1.20), (3.85, 0.18, 2.40), "wattle_wall", shed, bevel=0.015)
    box(
        ctx,
        "SSA_shed_roof",
        (0.0, 0.0, 2.78),
        (4.35, 3.40, 0.28),
        "chest_bronze" if ctx.is_clockwork else "thatch",
        shed,
        rot=(math.radians(14.0), 0.0, 0.0),
        bevel=0.02,
    )

    # 4. 1 giếng đá có mái che đặt ở sân trước giữa hai nhà chữ nhật đúng `real_hero.jpg` & `clockwork_hero.jpg`
    wx, wy = polar_xy(1.5, 28.4)
    wz = ground_height_at(28.4)
    well = group(ctx, "SSA_stone_well", grp)
    well.rotation_mode = "XYZ"
    well.location = (wx, wy, wz)
    well.rotation_euler = (0.0, 0.0, CAM_FACING_RZ)
    prism(ctx, "SSA_well_curb", 20, 1.12, -0.15, 0.90, "stone_wall", well, r_in=0.76, bevel=0.02)
    box(ctx, "SSA_well_post_l", (-0.92, 0.0, 1.32), (0.15, 0.15, 2.64), "timber", well, bevel=0.01)
    box(ctx, "SSA_well_post_r", (0.92, 0.0, 1.32), (0.15, 0.15, 2.64), "timber", well, bevel=0.01)
    box(ctx, "SSA_well_beam", (0.0, 0.0, 2.30), (2.05, 0.14, 0.14), "timber", well, bevel=0.01)
    box(
        ctx,
        "SSA_well_roof_l",
        (0.0, -0.46, 2.72),
        (2.25, 1.15, 0.18),
        "chest_bronze" if ctx.is_clockwork else "thatch",
        well,
        rot=(math.radians(28.0), 0.0, 0.0),
        bevel=0.015,
    )
    box(
        ctx,
        "SSA_well_roof_r",
        (0.0, 0.46, 2.72),
        (2.25, 1.15, 0.18),
        "chest_bronze" if ctx.is_clockwork else "thatch",
        well,
        rot=(math.radians(-28.0), 0.0, 0.0),
        bevel=0.015,
    )

    # 5. 1 xe kéo gỗ 2 bánh đặt ở ngõ giữa nhà tròn cánh trái và nhà chữ nhật trái (trống không người/ngựa)
    cx, cy = polar_xy(-26.0, 23.2)
    cz = ground_height_at(23.2)
    cart = group(ctx, "SSA_wooden_cart", grp)
    cart.rotation_mode = "XYZ"
    cart.location = (cx, cy, cz)
    cart.rotation_euler = (0.0, 0.0, CAM_FACING_RZ - math.radians(12.0))
    box(ctx, "SSA_cart_bed", (0.0, 0.0, 0.68), (1.52, 2.25, 0.16), "timber", cart, bevel=0.01)
    box(ctx, "SSA_cart_side_l", (-0.72, 0.0, 0.98), (0.10, 2.20, 0.48), "timber", cart, bevel=0.01)
    box(ctx, "SSA_cart_side_r", (0.72, 0.0, 0.98), (0.10, 2.20, 0.48), "timber", cart, bevel=0.01)
    box(ctx, "SSA_cart_shaft_l", (-0.44, -1.70, 0.62), (0.10, 1.40, 0.10), "timber", cart, bevel=0.01)
    box(ctx, "SSA_cart_shaft_r", (0.44, -1.70, 0.62), (0.10, 1.40, 0.10), "timber", cart, bevel=0.01)
    for s_idx, sx_w in enumerate((-0.86, 0.86)):
        wh = prism(ctx, f"SSA_cart_wheel_{s_idx}", 18, 0.60, -0.06, 0.06, "timber", cart, r_in=0.45, bevel=0.01)
        wh.rotation_mode = "XYZ"
        wh.location = (sx_w, 0.0, 0.60)
        wh.rotation_euler = (0.0, math.pi * 0.5, 0.0)

    # 6. 4 đoạn tường rào đá rêu + cọc gỗ ôm cung ngoài làng tiền cảnh (R = 31.6 m) đúng Concept
    fence_specs = [
        (0, -37.0, 31.5, CAM_FACING_RZ - math.radians(37.0)),
        (1, -13.0, 31.6, CAM_FACING_RZ - math.radians(13.0)),
        (2, 13.0, 31.6, CAM_FACING_RZ + math.radians(13.0)),
        (3, 37.0, 31.5, CAM_FACING_RZ + math.radians(37.0)),
    ]
    for f_idx, rel_deg, rad, rz in fence_specs:
        fx, fy = polar_xy(rel_deg, rad)
        fz = ground_height_at(rad)
        f_grp = group(ctx, f"SSA_fence_{f_idx}", grp)
        f_grp.rotation_mode = "XYZ"
        f_grp.location = (fx, fy, fz)
        f_grp.rotation_euler = (0.0, 0.0, rz)
        box(ctx, f"SSA_fence_{f_idx}_wall", (0.0, 0.0, 0.34), (5.40, 0.48, 0.78), "stone_wall", f_grp, bevel=0.025)
        for p_i, px_p in enumerate((-2.3, -0.8, 0.8, 2.3)):
            box(ctx, f"SSA_fence_{f_idx}_post_{p_i}", (px_p, 0.0, 0.78), (0.14, 0.14, 1.18), "timber", f_grp, bevel=0.01)
        box(ctx, f"SSA_fence_{f_idx}_rail", (0.0, 0.0, 1.10), (5.20, 0.10, 0.10), "timber", f_grp, bevel=0.01)

    # 7. 3 cụm cây cổ thụ nhỏ tán lá hữu cơ tự nhiên hai bên cánh làng (nằm gọn trong vòm kính)
    bush_specs = [
        (0, -68.0, 26.2, 8.2),
        (1, 68.0, 26.2, 8.0),
        (2, 96.0, 25.8, 7.2),
    ]
    for b_idx, rel_deg, rad, h_b in bush_specs:
        bx, by = polar_xy(rel_deg, rad)
        bz = ground_height_at(rad)
        _build_natural_flank_tree(ctx, b_idx, (bx, by, bz), h_b, grp)
    return grp


# ---------------- 5. Vòm Kính Bán Cầu Ø 68 m, Cao 32 m (Trong Trẻo Như Pha Lê) ----------------

def build_glass_dome(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    grp = group(ctx, "SSA_dome_grp", parent)

    # Vành chân vòm kính bằng đồng cổ tại R = 34.0 m
    prism(ctx, "SSA_dome_base_collar", 128, DOME_R + 0.16, BASE_Z1, BASE_Z1 + 0.32, "base_bronze_rim", grp, r_in=DOME_R - 0.16, bevel=0.02)

    # Vòm kính bán cầu mỏng đơn lớp (alpha BLEND = 0.12, emit = 0.04, trong vắt nhìn xuyên rõ 100% nội cảnh)
    bm = bmesh.new()
    n_az, n_el = 72, 24
    rings = []
    for ie in range(n_el):
        phi = (math.pi * 0.5) * (ie / n_el)
        rr = DOME_R * math.cos(phi)
        zz = BASE_Z1 + DOME_H * math.sin(phi)
        row = [bm.verts.new((rr * math.cos(2.0 * math.pi * ia / n_az), rr * math.sin(2.0 * math.pi * ia / n_az), zz)) for ia in range(n_az)]
        rings.append(row)
    apex = bm.verts.new((0.0, 0.0, BASE_Z1 + DOME_H))
    for ie in range(n_el - 1):
        for ia in range(n_az):
            jan = (ia + 1) % n_az
            bm.faces.new([rings[ie][ia], rings[ie][jan], rings[ie + 1][jan], rings[ie + 1][ia]])
    for ia in range(n_az):
        jan = (ia + 1) % n_az
        bm.faces.new([rings[-1][ia], rings[-1][jan], apex])
    _finish(ctx, bm, "SSA_glass_dome", "glass_dome", grp, uv_scale=0.14, smooth=True)

    # Trong bản thật: hoạ tiết cổ ngữ khắc mờ ôm sát mặt cong vòm kính phía trên tán đại thụ (không làm vòng đặc lơ lửng!)
    if not ctx.is_clockwork:
        bm_etch = bmesh.new()
        phi_e = math.radians(56.0)
        r_e = (DOME_R - 0.06) * math.cos(phi_e)
        z_e = BASE_Z1 + (DOME_H - 0.06) * math.sin(phi_e)
        add_futhark_glyphs_to_bm(
            bm_etch,
            r_mid=r_e,
            z_base=z_e,
            n_glyphs=40,
            glyph_radial_h=0.62,
            glyph_tang_w=0.46,
            stroke_w=0.055,
            stroke_thick=0.018,
        )
        _finish(ctx, bm_etch, "SSA_dome_etched_runes", "dome_rune", grp, uv_scale=0.50)
    return grp
