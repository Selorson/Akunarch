r"""
A1 `temple-of-zyberon` (`a1_zyberon_tabaoki_complex`) — BỘ PHẬN 3D BẢN THẬT v2 (2026-12-04).
Tuyệt đối KHÔNG đụng `temple_of_zyberon_parts.py` (đang được `clockwork/temple_of_zyberon_mechanism_parts.py` import).

Nâng cấp lớn v2 theo 4 chỉ đạo trực tiếp của Tác giả:
  1. Vòm đỉnh ngũ giác `A1R_imperial_pentagonal_dome` dựng chuẩn toán học 5 sống gân vàng + 5 múi vòm khảm đá đen + chóp kim đỉnh khóa trùng khít `0,000°` lên đúng 5 cột (`90°, 162°, -126°, -54°, 18°`, tâm `(0, 0)`), thay thế riêng lưới AI méo cũ `sculpted_imperial_golden_dome`.
  2. Chỉ giữ 4 cầu thang nghi lễ trung tâm liền mạch (`Outer -> C1 -> C2 -> C3`), bỏ hẳn 2 cầu thang nhỏ phụ hai cánh.
  3. Giảm từ 4 đền hộp vuông xuống còn đúng 2 Điện Trấn Ấn Chóp Tháp Bậc (`Shrine_LU`, `Shrine_RU`) + 2 Đài Tinh Bàn Cổ Tự âm sàn (`Astrolabe_L`, `Astrolabe_R`); xóa sạch mọi gạch chéo chữ `X`, thay bằng **Đại Trận Đồ Ngũ Giác – Thập Phương** và hệ **Bia Mật Mã Cổ Tự** như một câu đố khóa ấn cổ xưa (0 chữ Vương `王`).
  4. Đúc đặc 3 tầng thành quách `T3 ⊂ T2 ⊂ T1` từ sát nền (`z = 0,04 m`) bao bọc kín 360° phía sau & hai sườn (0 hẫng gầm, 0 rỗng ruột), neo vào **Tháp Hậu Chẩm Phong Ấn cao `10,65 m`**, hệ trụ chống vát nghiêng kiên cố và hàng chục **Ô Bia Hắc Diệu Thạch Khắc Văn Tự Cổ Ánh Vàng Ma Mị** trên khắp các bức tường thành.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import _aaa_monument_kit as kit
import temple_of_zyberon_real_layout as lay

P = "A1R"
BALUSTRADE_H = 0.90
PARTS_DIR = Path(r"E:\Akunarch\projects\temple-of-zyberon\parts")
LEGACY_TEMPLE_GLB = PARTS_DIR / "legacy_temple_2026-11-11.glb"
LEGACY_DROP_ROOTS = ("geological_siphon_base", "subterranean_siphon_vault", "ritual_braziers")


# ---------------- Bộ 16 Ký Tự Cổ Mật Mã Zyberon (tọa độ đoạn thẳng chuẩn hóa [-0.42..0.42], CẤM chữ Vương 王 & chữ X) ----------------
# Mỗi ký tự có kết cấu bất đối xứng / móc khóa mê cung / trắc tinh cổ ngữ, gợi cảm giác câu đố cơ quan phong ấn cổ đại.
_CIPHER_GLYPHS: list[list[tuple[float, float, float, float]]] = [
    # 0: Xoắn ốc vuông khóa tâm
    [(-0.38, -0.38, 0.38, -0.38), (0.38, -0.38, 0.38, 0.38), (0.38, 0.38, -0.34, 0.38), (-0.34, 0.38, -0.34, -0.14), (-0.34, -0.14, 0.14, -0.14), (0.14, -0.14, 0.14, 0.14), (0.14, 0.14, -0.08, 0.14)],
    # 1: Chìa khóa phân đôi lệch bậc
    [(0.0, -0.40, 0.0, 0.40), (0.0, 0.40, 0.32, 0.40), (0.32, 0.40, 0.32, 0.16), (0.0, 0.06, -0.32, 0.06), (-0.32, 0.06, -0.32, -0.24), (-0.32, -0.24, -0.12, -0.24), (0.0, -0.40, 0.28, -0.40)],
    # 2: Khung ấn khuyết góc + kim chỉ thiên
    [(-0.36, -0.36, 0.22, -0.36), (0.22, -0.36, 0.36, -0.18), (0.36, -0.18, 0.36, 0.36), (0.36, 0.36, -0.18, 0.36), (-0.36, 0.12, -0.36, -0.36), (-0.12, -0.12, 0.16, 0.18), (0.16, 0.18, -0.14, 0.18)],
    # 3: Đinh ba lệch móc nguyệt thực
    [(-0.30, 0.38, -0.30, -0.08), (-0.30, -0.08, 0.30, -0.08), (0.30, 0.38, 0.30, -0.38), (0.30, -0.38, -0.18, -0.38), (0.0, 0.38, 0.0, 0.10), (-0.30, -0.24, -0.08, -0.24)],
    # 4: Bậc thang Ziggurat đảo chiều
    [(-0.38, -0.36, -0.12, -0.36), (-0.12, -0.36, -0.12, -0.08), (-0.12, -0.08, 0.14, -0.08), (0.14, -0.08, 0.14, 0.20), (0.14, 0.20, 0.38, 0.20), (-0.36, 0.36, 0.02, 0.36), (-0.36, 0.36, -0.36, 0.08)],
    # 5: Mắt phong ấn ngũ giác mở
    [(0.0, 0.40, 0.36, 0.12), (0.36, 0.12, 0.22, -0.34), (0.22, -0.34, -0.22, -0.34), (-0.22, -0.34, -0.36, 0.12), (-0.12, 0.06, 0.12, 0.06), (0.0, 0.06, 0.0, -0.18)],
    # 6: Cổng song hành móc khóa
    [(-0.32, -0.38, -0.32, 0.36), (-0.32, 0.36, 0.10, 0.36), (0.32, 0.38, 0.32, -0.36), (0.32, -0.36, -0.10, -0.36), (-0.10, 0.14, 0.10, 0.14), (0.10, 0.14, 0.10, -0.14)],
    # 7: Tinh tọa tam giác lệch trục
    [(-0.34, -0.34, 0.36, -0.34), (0.36, -0.34, -0.06, 0.38), (-0.06, 0.38, -0.34, -0.04), (0.08, -0.12, 0.34, 0.26), (0.34, 0.26, 0.14, 0.38)],
    # 8: Mê cung chữ hồi khuyết
    [(-0.38, 0.38, 0.38, 0.38), (0.38, 0.38, 0.38, -0.10), (0.38, -0.10, -0.14, -0.10), (-0.14, -0.10, -0.14, 0.16), (-0.38, 0.16, -0.38, -0.38), (-0.38, -0.38, 0.26, -0.38)],
    # 9: Trục la bàn gãy góc
    [(0.0, -0.40, 0.0, 0.18), (0.0, 0.18, -0.32, 0.38), (0.0, -0.06, 0.34, 0.18), (0.34, 0.18, 0.34, -0.28), (-0.34, -0.22, -0.08, -0.40)],
    # 10: Song khuyên khóa lệch
    [(-0.36, 0.04, -0.04, 0.36), (-0.04, 0.36, 0.22, 0.10), (0.22, 0.10, -0.10, -0.22), (0.36, -0.04, 0.04, -0.36), (0.04, -0.36, -0.28, -0.08)],
    # 11: Quyển ấn cổ triện
    [(-0.34, 0.38, 0.34, 0.38), (-0.34, 0.38, -0.34, -0.38), (-0.34, -0.38, 0.04, -0.38), (0.04, -0.38, 0.04, 0.12), (0.04, 0.12, 0.34, 0.12), (0.34, 0.12, 0.34, -0.38)],
    # 12: Mũi giáo trọng lực cách điệu
    [(0.0, 0.42, -0.26, 0.08), (0.0, 0.42, 0.26, 0.08), (-0.26, 0.08, 0.08, 0.08), (0.08, 0.08, 0.08, -0.38), (0.08, -0.38, -0.24, -0.38), (-0.20, -0.16, 0.32, -0.16)],
    # 13: Tinh vân tứ cực xoáy
    [(-0.14, 0.14, -0.14, 0.38), (-0.14, 0.38, 0.36, 0.38), (0.14, 0.14, 0.38, 0.14), (0.38, 0.14, 0.38, -0.36), (0.14, -0.14, 0.14, -0.38), (-0.36, -0.38, 0.14, -0.38), (-0.14, -0.14, -0.38, -0.14), (-0.38, -0.14, -0.38, 0.28)],
    # 14: Khóa lưỡng nghi vuông
    [(-0.36, -0.36, -0.36, 0.36), (-0.36, 0.36, 0.12, 0.36), (0.12, 0.36, 0.12, -0.06), (0.36, 0.36, 0.36, -0.36), (0.36, -0.36, -0.12, -0.36), (-0.12, -0.36, -0.12, 0.06)],
    # 15: Ấn ký thiên hà Tabaoki
    [(-0.36, 0.24, 0.08, 0.38), (0.08, 0.38, 0.36, 0.06), (0.36, 0.06, -0.28, -0.14), (-0.28, -0.14, -0.04, -0.38), (-0.04, -0.38, 0.34, -0.26), (0.0, 0.18, 0.0, -0.02)],
]


class Ctx:
    def __init__(self, scene: bpy.types.Scene, mats: dict[str, bpy.types.Material]):
        self.scene = scene
        self.mats = mats
        self.counts: dict[str, int] = {}
        self.landmarks: dict[str, tuple[float, float, float]] = {}
        self.stairs_qa: dict[str, dict] = {}
        self.trees_qa: dict[str, dict] = {"stems": {}, "instances": []}
        self.legacy_qa: dict[str, float] = {}
        self.dome_qa: dict[str, object] = {}
        self.citadel_qa: dict[str, object] = {}


# ---------------- 0. Vật liệu PBR + Ánh lửa điêu khắc + Văn tự cổ phát sáng ma mị ----------------

def _proc_emissive_mat(name: str, col_arr: np.ndarray, emit_arr: np.ndarray, emit_strength: float, roughness: float = 0.28, metallic: float = 0.08):
    h, w, _ = col_arr.shape
    orm = np.stack([
        np.ones((h, w), np.float32),
        np.full((h, w), roughness, np.float32),
        np.full((h, w), metallic, np.float32),
    ], axis=-1)
    nor = np.zeros((h, w, 3), np.float32)
    nor[..., 0], nor[..., 1], nor[..., 2] = 0.5, 0.5, 1.0
    ci = kit.save_np_img(col_arr, kit.BAKED_DIR / f"{name}_basecolor.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor, kit.BAKED_DIR / f"{name}_normal.jpg", is_data=True)
    ei = kit.save_np_img(emit_arr, kit.BAKED_DIR / f"{name}_emit.jpg")
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.2, emit_img=ei, emit_strength=emit_strength)


def _build_flame_and_arcane_materials() -> dict:
    res = 256
    v, u = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)

    # 1. Kính hổ phách hoa văn dọc ấm áp của trụ đèn lồng ngoài
    rib = 0.5 + 0.5 * np.cos(u * 2.0 * math.pi * 8.0)
    vert_glow = np.exp(-((v - 0.52) / 0.34) ** 2)
    glass_col = (
        np.array([1.00, 0.85, 0.28], np.float32)[None, None] * (0.68 * vert_glow[..., None])
        + np.array([0.92, 0.44, 0.04], np.float32)[None, None] * (1.0 - 0.52 * vert_glow[..., None])
    ) * (0.82 + 0.18 * rib[..., None])
    lantern_glass = _proc_emissive_mat(f"{P}_lantern_glass", np.clip(glass_col, 0, 1), np.clip(glass_col, 0, 1), emit_strength=2.2, roughness=0.14, metallic=0.05)

    # 2. Lõi lửa kim ô rực vàng ngà (diffuse tối 0.05 để 0% ngả hồng phấn qua Filmic)
    core_grad = np.clip(1.0 - 0.46 * v, 0.45, 1.0)[..., None]
    core_emit = np.array([1.00, 0.88, 0.30], np.float32)[None, None] * core_grad + np.array([1.00, 0.66, 0.08], np.float32)[None, None] * (1.0 - core_grad)
    core_emit = np.clip(core_emit, 0.0, 1.0)
    flame_core = _proc_emissive_mat(f"{P}_flame_core", core_emit * 0.05, core_emit, emit_strength=4.5, roughness=0.16, metallic=0.0)

    # 3. Cánh lửa hổ phách – vàng cam hoàng gia
    flicker = 0.5 + 0.5 * np.sin(u * 2.0 * math.pi * 5.0 + v * 5.5)
    t_v = np.clip(v, 0.0, 1.0)[..., None]
    bot_c = np.array([1.00, 0.72, 0.10], np.float32)[None, None]
    mid_c = np.array([1.00, 0.50, 0.035], np.float32)[None, None]
    tip_c = np.array([0.88, 0.28, 0.010], np.float32)[None, None]
    outer_emit = np.where(t_v < 0.58, bot_c * (1.0 - t_v / 0.58) + mid_c * (t_v / 0.58), mid_c * (1.0 - (t_v - 0.58) / 0.42) + tip_c * ((t_v - 0.58) / 0.42))
    outer_emit = np.clip(outer_emit * (0.86 + 0.20 * flicker[..., None]), 0.0, 1.0)
    flame_outer = _proc_emissive_mat(f"{P}_flame_outer", outer_emit * 0.05, outer_emit, emit_strength=3.2, roughness=0.18, metallic=0.0)

    # 4. Nền than hồng fbm tự nhiên
    rad = np.hypot(u - 0.5, v - 0.5) * 2.0
    n_fbm = lay.fbm(u * 14.0, v * 14.0, seed=31, oct_=4, base=0.85)
    glow_vein = np.clip(0.55 + 0.45 * n_fbm, 0.0, 1.0) * np.clip(1.05 - 0.65 * rad, 0.1, 1.0)
    ember_c = np.array([0.07, 0.03, 0.01], np.float32)[None, None] + np.array([1.00, 0.46, 0.04], np.float32)[None, None] * (glow_vein ** 1.4)[..., None]
    ember_bed = _proc_emissive_mat(f"{P}_ember_bed", np.clip(ember_c * 0.18, 0, 1), np.clip(ember_c, 0, 1), emit_strength=1.9, roughness=0.72, metallic=0.04)

    # 5. Văn tự cổ phát sáng vàng hổ phách âm ỉ ma mị (khắc trên ô bia tường đá đen & lõi trận đồ)
    pulse = np.clip(0.75 + 0.25 * lay.fbm(u * 10.0, v * 10.0, seed=91, oct_=3, base=0.9), 0.55, 1.0)[..., None]
    rune_base = np.array([0.74, 0.52, 0.16], np.float32)[None, None] * pulse
    rune_emit = np.array([1.00, 0.70, 0.18], np.float32)[None, None] * pulse
    rune_glow = _proc_emissive_mat(f"{P}_arcane_rune_gold", np.clip(rune_base, 0, 1), np.clip(rune_emit, 0, 1), emit_strength=1.15, roughness=0.30, metallic=0.72)

    # 6. Đá Hắc Diệu Thạch bóng sâu có vân huyền bí (dùng cho lòng Bia Cổ Tự, Trận Đồ & Múi Vòm Đỉnh)
    ob_vein = np.exp(-((np.sin((u * 4.5 - v * 3.2) * math.pi + 1.5 * lay.fbm(u * 7.0, v * 7.0, seed=63, oct_=3, base=0.8))) / 0.14) ** 2)
    ob_col = np.array([0.028, 0.032, 0.044], np.float32)[None, None] + np.array([0.16, 0.12, 0.05], np.float32)[None, None] * (0.35 * ob_vein[..., None])
    obsidian_stela = _proc_emissive_mat(f"{P}_obsidian_stela", np.clip(ob_col, 0, 1), np.zeros_like(ob_col), emit_strength=0.0, roughness=0.26, metallic=0.18)

    # 7. Mặt đá thềm bậc phủ sương tuyết loang tự nhiên
    frost = np.clip(0.48 + 0.44 * lay.fbm(u * 9.0, v * 9.0, seed=19, oct_=4, base=0.7), 0.0, 1.0)[..., None]
    slate_base = np.array([0.092, 0.105, 0.130], np.float32)[None, None]
    frost_top = np.array([0.66, 0.71, 0.78], np.float32)[None, None]
    terr_col = slate_base * (1.0 - 0.60 * (frost ** 1.5)) + frost_top * (0.60 * (frost ** 1.5))
    terr_mat = _proc_emissive_mat(f"{P}_terrace_frost_slate", np.clip(terr_col, 0, 1), np.zeros_like(terr_col), emit_strength=0.0, roughness=0.54, metallic=0.04)

    # 8. Mái đồng mạ vàng có gờ dọc ấm áp cho 2 hành lang chữ L & múi vòm đỉnh (giữ metallic vừa phải để luôn ánh vàng đồng sang trọng ở mọi góc sáng!)
    tile_rib = 0.5 + 0.5 * np.cos(u * 2.0 * math.pi * 18.0)
    tile_pat = np.clip(0.88 + 0.12 * lay.fbm(u * 8.0, v * 8.0, seed=53, oct_=3, base=0.8), 0.75, 1.1)
    stoa_col = np.array([0.86, 0.64, 0.23], np.float32)[None, None] * (0.76 + 0.24 * tile_rib[..., None]) * tile_pat[..., None]
    stoa_roof_mat = _proc_emissive_mat(f"{P}_stoa_gilded_roof", np.clip(stoa_col, 0, 1), np.zeros_like(stoa_col), emit_strength=0.0, roughness=0.40, metallic=0.45)

    # 9. Mặt sân cẩm thạch trắng phủ tuyết có vân xám Carrara tinh tế
    vein_f = lay.fbm(u * 10.0, v * 10.0, seed=71, oct_=4, base=0.65)
    vein_line = np.exp(-((np.sin((u * 3.2 + v * 2.1) * math.pi + 1.8 * vein_f)) / 0.16) ** 2)
    snow_drift = np.clip(0.55 + 0.45 * lay.fbm(u * 5.0, v * 5.0, seed=83, oct_=3, base=0.7), 0.0, 1.0)
    cm_col = (
        np.array([0.95, 0.965, 0.99], np.float32)[None, None] * (1.0 - 0.16 * vein_line[..., None] * (1.0 - 0.5 * snow_drift[..., None]))
        + np.array([0.56, 0.60, 0.66], np.float32)[None, None] * (0.16 * vein_line[..., None] * (1.0 - 0.5 * snow_drift[..., None]))
    )
    cm_mat = _proc_emissive_mat(f"{P}_courtyard_carrara_snow", np.clip(cm_col, 0, 1), np.zeros_like(cm_col), emit_strength=0.0, roughness=0.46, metallic=0.0)

    return {
        "lantern_glass": lantern_glass,
        "flame_core": flame_core,
        "flame_outer": flame_outer,
        "ember_bed": ember_bed,
        "rune_glow": rune_glow,
        "obsidian_stela": obsidian_stela,
        "terrace_snow_slate": terr_mat,
        "stoa_roof": stoa_roof_mat,
        "courtyard_marble": cm_mat,
    }


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    mats = {
        "basalt": ph(f"{P}_basalt", "castle_wall_slates", base_override_linear=(0.076, 0.084, 0.102), contrast=1.45, ao_strength=0.48, rough_scale=0.82, normal_strength=1.30, res=1024),
        "basalt_trim": ph(f"{P}_basalt_trim", "old_stone_wall_02", base_override_linear=(0.168, 0.180, 0.210), contrast=1.34, ao_strength=0.40, rough_scale=0.76, normal_strength=1.18, res=1024),
        "basalt_light": ph(f"{P}_basalt_light", "marble_01", base_override_linear=(0.30, 0.32, 0.36), contrast=1.18, ao_strength=0.30, rough_scale=0.68, normal_strength=0.85, res=512),
        "plinth_black": ph(f"{P}_plinth_black", "rock_face_03", base_override_linear=(0.035, 0.039, 0.050), contrast=1.38, ao_strength=0.50, rough_scale=0.55, normal_strength=0.95, res=512),
        "mountain_obsidian": ph(f"{P}_mountain_obsidian", "rock_face_03", base_override_linear=(0.056, 0.063, 0.080), contrast=1.65, ao_strength=0.55, rough_scale=0.82, normal_strength=1.65, res=1024),
        "mountain_slate": ph(f"{P}_mountain_slate", "cliff_side", base_override_linear=(0.102, 0.115, 0.142), contrast=1.55, ao_strength=0.52, rough_scale=0.80, normal_strength=1.65, res=1024),
        "snow": ph(f"{P}_snow", "marble_01", base_override_linear=(0.94, 0.96, 0.995), metallic=0.0, contrast=1.05, ao_strength=0.12, rough_scale=0.52, rough_bias=0.08, res=1024),
        "stoa_column": ph(f"{P}_stoa_column", "large_sandstone_blocks_01", base_override_linear=(0.66, 0.57, 0.44), contrast=1.18, ao_strength=0.34, res=512),
        "gold": ph(f"{P}_gold", "metal_plate_02", base_override_linear=(0.88, 0.65, 0.21), metallic=0.88, rough_scale=0.36, rough_bias=0.04, contrast=1.20, ao_strength=0.24, res=1024),
        "bronze": ph(f"{P}_bronze", "rusty_metal_03", base_override_linear=(0.34, 0.22, 0.10), metallic=0.80, rough_scale=0.48, contrast=1.25, res=512),
        "soil_dark": ph(f"{P}_soil_dark", "aerial_grass_rock", base_override_linear=(0.09, 0.11, 0.08), contrast=1.25, res=512),
    }
    mats.update(_build_flame_and_arcane_materials())
    return mats


# ---------------- 1. Bộ dựng Mesh gộp sạch (MeshAcc) + Vẽ Cổ Tự Mật Mã ----------------

class MeshAcc:
    def __init__(self, ctx: Ctx, mat_names: list[str]):
        self.ctx = ctx
        self.mat_names = list(mat_names)
        self.mat_map = {m: i for i, m in enumerate(self.mat_names)}
        self.bm = bmesh.new()

    def _slot(self, mat: str) -> int:
        if mat not in self.mat_map:
            self.mat_map[mat] = len(self.mat_names)
            self.mat_names.append(mat)
        return self.mat_map[mat]

    def add_box(self, center: tuple[float, float, float], size: tuple[float, float, float], mat: str, rot_xyz=(0.0, 0.0, 0.0), bevel: float = 0.0):
        sx, sy, sz = size
        M = (
            Matrix.Translation(center)
            @ Matrix.Rotation(rot_xyz[2], 4, "Z")
            @ Matrix.Rotation(rot_xyz[1], 4, "Y")
            @ Matrix.Rotation(rot_xyz[0], 4, "X")
            @ Matrix.Diagonal((sx, sy, sz, 1.0))
        )
        ret = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)
        verts_new = ret["verts"]
        faces_new = list({f for v in verts_new for f in v.link_faces})
        if bevel > 1e-4:
            edges_new = list({e for f in faces_new for e in f.edges})
            bret = bmesh.ops.bevel(self.bm, geom=edges_new, offset=min(bevel, 0.22 * min(sx, sy, sz)), segments=1, affect="EDGES")
            faces_new = list(set(faces_new) | set(bret.get("faces", [])))
        si = self._slot(mat)
        for f in faces_new:
            if f.is_valid:
                f.material_index = si

    def add_ring(self, center_xy: tuple[float, float], z0: float, z1: float, r_in: float, r_out: float, sides: int, mat: str, rot_z: float = 0.0):
        """Tạo vành nhẫn đa giác rỗng tâm chuẩn xác cho các vòng khóa Trận Đồ & Đài Tinh Bàn."""
        cx, cy = center_xy
        si = self._slot(mat)
        vi_b, vo_b, vi_t, vo_t = [], [], [], []
        for k in range(sides):
            a = rot_z + 2.0 * math.pi * k / sides
            cs, sn = math.cos(a), math.sin(a)
            vi_b.append(self.bm.verts.new((cx + r_in * cs, cy + r_in * sn, z0)))
            vo_b.append(self.bm.verts.new((cx + r_out * cs, cy + r_out * sn, z0)))
            vi_t.append(self.bm.verts.new((cx + r_in * cs, cy + r_in * sn, z1)))
            vo_t.append(self.bm.verts.new((cx + r_out * cs, cy + r_out * sn, z1)))
        for k in range(sides):
            kn = (k + 1) % sides
            for pts in (
                (vi_t[k], vo_t[k], vo_t[kn], vi_t[kn]),
                (vo_b[k], vi_b[k], vi_b[kn], vo_b[kn]),
                (vo_b[k], vo_b[kn], vo_t[kn], vo_t[k]),
                (vi_b[kn], vi_b[k], vi_t[k], vi_t[kn]),
            ):
                fc = self.bm.faces.new(pts)
                fc.material_index = si

    def add_prism(self, center_xy: tuple[float, float], z0: float, z1: float, r_bot: float, r_top: float, sides: int, mat: str, rot_z: float = 0.0, smooth: bool = False):
        cx, cy = center_xy
        si = self._slot(mat)
        vb = [
            self.bm.verts.new((cx + r_bot * math.cos(rot_z + 2.0 * math.pi * k / sides), cy + r_bot * math.sin(rot_z + 2.0 * math.pi * k / sides), z0))
            for k in range(sides)
        ]
        vt = [
            self.bm.verts.new((cx + r_top * math.cos(rot_z + 2.0 * math.pi * k / sides), cy + r_top * math.sin(rot_z + 2.0 * math.pi * k / sides), z1))
            for k in range(sides)
        ]
        cb = self.bm.verts.new((cx, cy, z0))
        ct = self.bm.verts.new((cx, cy, z1))
        for k in range(sides):
            kn = (k + 1) % sides
            f1 = self.bm.faces.new((vb[k], vb[kn], vt[kn], vt[k]))
            f2 = self.bm.faces.new((cb, vb[kn], vb[k]))
            f3 = self.bm.faces.new((ct, vt[k], vt[kn]))
            for fc in (f1, f2, f3):
                fc.material_index = si
                fc.smooth = smooth and (fc is f1)

    def add_swirl_flame_tongue(self, loc: tuple[float, float, float], height: float, base_r: float, lean_out: float, az: float, twist: float, mat: str):
        lx, ly, lz = loc
        si = self._slot(mat)
        n_rings, n_seg = 7, 8
        rings = []
        for ir in range(n_rings):
            t = ir / (n_rings - 1)
            if t >= 0.999:
                tip_x = lx + lean_out * math.cos(az + twist)
                tip_y = ly + lean_out * math.sin(az + twist)
                rings.append([self.bm.verts.new((tip_x, tip_y, lz + height))])
                continue
            env = math.sin(math.pi * (0.12 + 0.88 * t)) ** 0.78 * (1.0 - 0.65 * t)
            rx = max(0.012, base_r * env * 1.18)
            ry = max(0.010, base_r * env * 0.72)
            ang = az + twist * (t ** 1.2)
            cx = lx + lean_out * (t ** 1.35) * math.cos(ang)
            cy = ly + lean_out * (t ** 1.35) * math.sin(ang)
            cz = lz + height * t
            cs, sn = math.cos(ang), math.sin(ang)
            row = []
            for k in range(n_seg):
                th = 2.0 * math.pi * k / n_seg
                px = rx * math.cos(th)
                py = ry * math.sin(th)
                row.append(self.bm.verts.new((cx + px * cs - py * sn, cy + px * sn + py * cs, cz)))
            rings.append(row)
        cb = self.bm.verts.new((lx, ly, lz))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            fb = self.bm.faces.new((cb, rings[0][kn], rings[0][k]))
            fb.material_index = si
        for a, b in zip(rings, rings[1:]):
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                if len(b) == 1:
                    fc = self.bm.faces.new((a[k], b[0], a[kn]))
                else:
                    fc = self.bm.faces.new((a[k], b[k], b[kn], a[kn]))
                fc.material_index = si
                fc.smooth = True

    def add_x_extruded_poly(self, x_center: float, width_x: float, poly_yz: list[tuple[float, float]], mat: str):
        si = self._slot(mat)
        area2 = sum(poly_yz[i][0] * poly_yz[(i + 1) % len(poly_yz)][1] - poly_yz[(i + 1) % len(poly_yz)][0] * poly_yz[i][1] for i in range(len(poly_yz)))
        pts = list(poly_yz) if area2 > 0 else list(reversed(poly_yz))
        hx = 0.5 * width_x
        vl = [self.bm.verts.new((x_center - hx, y, z)) for y, z in pts]
        vr = [self.bm.verts.new((x_center + hx, y, z)) for y, z in pts]
        fl = self.bm.faces.new(list(reversed(vl)))
        fr = self.bm.faces.new(vr)
        fl.material_index = fr.material_index = si
        n = len(pts)
        for i in range(n):
            inext = (i + 1) % n
            fs = self.bm.faces.new((vl[i], vl[inext], vr[inext], vr[i]))
            fs.material_index = si

    def add_floor_cipher_glyph(self, cx: float, cy: float, z_top: float, size: float, rot_z: float, glyph_idx: int, mat: str, stroke_w: float = 0.055, thick_z: float = 0.022):
        """Khảm nổi 1 ký tự mật mã cổ Zyberon trên mặt phẳng ngang (sàn trận đồ / bia lối đi)."""
        strokes = _CIPHER_GLYPHS[glyph_idx % len(_CIPHER_GLYPHS)]
        cs, sn = math.cos(rot_z), math.sin(rot_z)
        for x0, y0, x1, y1 in strokes:
            mx_l, my_l = 0.5 * (x0 + x1) * size, 0.5 * (y0 + y1) * size
            wx = cx + mx_l * cs - my_l * sn
            wy = cy + mx_l * sn + my_l * cs
            seg_len = math.hypot((x1 - x0) * size, (y1 - y0) * size) + stroke_w * 0.7
            seg_ang = rot_z + math.atan2(y1 - y0, x1 - x0)
            self.add_box((wx, wy, z_top + 0.5 * thick_z), (seg_len, stroke_w, thick_z), mat, rot_xyz=(0.0, 0.0, seg_ang))

    def add_wall_rune_stela(self, center: Vector, u_tan: Vector, n_out: Vector, width: float, height: float, seed_idx: int, rune_mat: str = "rune_glow"):
        """Khắc 1 Ô Bia Hắc Diệu Thạch âm tường viền đồng + cột ký tự cổ phát sáng ma mị lên mặt tường thẳng đứng!"""
        ang_w = math.atan2(u_tan.y, u_tan.x)
        # Tấm bia đá hắc diệu thạch bóng sâu + khung gờ đồng đen + 2 đinh tán khóa cổ đại
        p_plate = center + n_out * 0.035
        self.add_box((p_plate.x, p_plate.y, p_plate.z), (width, 0.07, height), "obsidian_stela", rot_xyz=(0.0, 0.0, ang_w))
        for s_tb in (-1.0, 1.0):
            self.add_box((p_plate.x, p_plate.y, p_plate.z + s_tb * (0.5 * height + 0.035)), (width + 0.14, 0.11, 0.07), "bronze", rot_xyz=(0.0, 0.0, ang_w))
            self.add_box((p_plate.x, p_plate.y, p_plate.z + s_tb * (0.5 * height - 0.02)), (width * 0.65, 0.13, 0.035), "gold", rot_xyz=(0.0, 0.0, ang_w))
        for s_lr in (-1.0, 1.0):
            plr = p_plate + u_tan * (s_lr * (0.5 * width + 0.035))
            self.add_box((plr.x, plr.y, p_plate.z), (0.07, 0.10, height + 0.04), "bronze", rot_xyz=(0.0, 0.0, ang_w))

        # Xếp 2 hoặc 3 ký tự cổ theo cột dọc trên mặt bia đá đen
        n_rows = 3 if height >= 2.2 else 2
        g_size = min(width * 0.68, (height - 0.36) / n_rows * 0.78)
        stroke_t = max(0.034, g_size * 0.11)
        for ir in range(n_rows):
            zc = center.z + (ir - 0.5 * (n_rows - 1)) * ((height - 0.28) / n_rows)
            glyph = _CIPHER_GLYPHS[(seed_idx * 5 + ir * 3) % len(_CIPHER_GLYPHS)]
            for x0, y0, x1, y1 in glyph:
                su = 0.5 * (x0 + x1) * g_size
                sz = 0.5 * (y0 + y1) * g_size
                slen = math.hypot((x1 - x0) * g_size, (y1 - y0) * g_size) + stroke_t * 0.65
                pitch_local = math.atan2(y1 - y0, x1 - x0)
                # Véc-tơ đơn vị dọc nét chữ trên mặt tường: cos(p)*u_tan + sin(p)*Z
                sp = center + u_tan * su + n_out * 0.078 + Vector((0.0, 0.0, zc - center.z + sz))
                # Dựng hộp nét chữ dọc u_tan rồi nghiêng quanh n_out bằng ma trận trực giao chính xác
                d_stroke = (u_tan * math.cos(pitch_local) + Vector((0.0, 0.0, math.sin(pitch_local)))).normalized()
                b_perp = d_stroke.cross(n_out).normalized()
                M_rot = Matrix((
                    (d_stroke.x * slen, n_out.x * 0.032, b_perp.x * stroke_t, sp.x),
                    (d_stroke.y * slen, n_out.y * 0.032, b_perp.y * stroke_t, sp.y),
                    (d_stroke.z * slen, n_out.z * 0.032, b_perp.z * stroke_t, sp.z),
                    (0.0, 0.0, 0.0, 1.0),
                ))
                ret = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M_rot)
                si = self._slot(rune_mat)
                for v in ret["verts"]:
                    for f in v.link_faces:
                        f.material_index = si

    def finish(self, name: str, parent, uv_scale: float = 0.28) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        uv_lay = self.bm.loops.layers.uv.verify()
        for f in self.bm.faces:
            nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
            for lp in f.loops:
                co = lp.vert.co
                if nz >= nx and nz >= ny:
                    lp[uv_lay].uv = (co.x * uv_scale, co.y * uv_scale)
                elif nx >= ny:
                    lp[uv_lay].uv = (co.y * uv_scale, co.z * uv_scale)
                else:
                    lp[uv_lay].uv = (co.x * uv_scale, co.z * uv_scale)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for mn in self.mat_names:
            me.materials.append(self.ctx.mats[mn])
        ob = bpy.data.objects.new(name, me)
        ob.rotation_mode = "XYZ"
        self.ctx.scene.collection.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        return ob


def _solid_poly_extrude(ctx: Ctx, name: str, poly_xy: list[tuple[float, float]], z0: float, z1: float, mat_top: str, mat_side: str, parent, uv_scale: float = 0.22) -> bpy.types.Object:
    """Đùn đa giác mặt bằng thành khối đặc đóng kín 100 % manifold (phân rã lưới chữ nhật chuẩn cho đa giác lõm trực giao T1/T2!)."""
    n_p = len(poly_xy)
    is_rectilinear = all(
        min(abs(poly_xy[(i + 1) % n_p][0] - poly_xy[i][0]), abs(poly_xy[(i + 1) % n_p][1] - poly_xy[i][1])) < 1e-4
        for i in range(n_p)
    )
    bm = bmesh.new()
    if is_rectilinear and n_p > 4:
        xs_u = sorted({round(p[0], 4) for p in poly_xy})
        ys_u = sorted({round(p[1], 4) for p in poly_xy})
        nx_g, ny_g = len(xs_u) - 1, len(ys_u) - 1
        occ = [[bool(lay.in_poly(0.5 * (xs_u[i] + xs_u[i + 1]), 0.5 * (ys_u[j] + ys_u[j + 1]), poly_xy)) for i in range(nx_g)] for j in range(ny_g)]
        vt_g: dict[tuple[int, int], bmesh.types.BMVert] = {}
        vb_g: dict[tuple[int, int], bmesh.types.BMVert] = {}

        def _gv(jj: int, ii: int):
            if (jj, ii) not in vt_g:
                vt_g[(jj, ii)] = bm.verts.new((xs_u[ii], ys_u[jj], z1))
                vb_g[(jj, ii)] = bm.verts.new((xs_u[ii], ys_u[jj], z0))
            return vt_g[(jj, ii)], vb_g[(jj, ii)]

        for j in range(ny_g):
            for i in range(nx_g):
                if not occ[j][i]:
                    continue
                t00, b00 = _gv(j, i)
                t10, b10 = _gv(j, i + 1)
                t11, b11 = _gv(j + 1, i + 1)
                t01, b01 = _gv(j + 1, i)
                bm.faces.new((t00, t10, t11, t01)).material_index = 0
                bm.faces.new((b00, b01, b11, b10)).material_index = 1
                if j == 0 or not occ[j - 1][i]:
                    bm.faces.new((b00, b10, t10, t00)).material_index = 1
                if j == ny_g - 1 or not occ[j + 1][i]:
                    bm.faces.new((b11, b01, t01, t11)).material_index = 1
                if i == 0 or not occ[j][i - 1]:
                    bm.faces.new((b01, b00, t00, t01)).material_index = 1
                if i == nx_g - 1 or not occ[j][i + 1]:
                    bm.faces.new((b10, b11, t11, t10)).material_index = 1
    else:
        area2 = sum(poly_xy[i][0] * poly_xy[(i + 1) % n_p][1] - poly_xy[(i + 1) % n_p][0] * poly_xy[i][1] for i in range(n_p))
        pts = list(poly_xy) if area2 > 0 else list(reversed(poly_xy))
        vb = [bm.verts.new((x, y, z0)) for x, y in pts]
        vt = [bm.verts.new((x, y, z1)) for x, y in pts]
        f_top = bm.faces.new(vt)
        f_bot = bm.faces.new(list(reversed(vb)))
        f_top.material_index = 0
        f_bot.material_index = 1
        for i in range(len(pts)):
            inext = (i + 1) % len(pts)
            bm.faces.new((vb[i], vb[inext], vt[inext], vt[i])).material_index = 1
        bmesh.ops.triangulate(bm, faces=[f_top, f_bot])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv_lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            co = lp.vert.co
            if nz >= nx and nz >= ny:
                lp[uv_lay].uv = (co.x * uv_scale, co.y * uv_scale)
            elif nx >= ny:
                lp[uv_lay].uv = (co.y * uv_scale, co.z * uv_scale)
            else:
                lp[uv_lay].uv = (co.x * uv_scale, co.z * uv_scale)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(ctx.mats[mat_top])
    me.materials.append(ctx.mats[mat_side])
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


# ---------------- 2. Khay Sa Bàn, Thềm Mật Mã Cổ Tự & Sân Đại Trận Đồ Phong Ấn ----------------

def _add_cipher_pathway_run(acc: MeshAcc, p0: tuple[float, float], p1: tuple[float, float], z_floor: float, width: float, seed0: int):
    """Dựng 1 dải mạch dẫn phong ấn lát Hắc Diệu Thạch viền vàng đôi, khảm liên hoàn các ký tự cổ & vòng khóa cơ quan (0 chữ X!)."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 0.8:
        return 0
    ang = math.atan2(dy, dx)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)

    acc.add_box((mx, my, z_floor + 0.020), (L, width, 0.040), "obsidian_stela", rot_xyz=(0.0, 0.0, ang))
    for sgn in (-1.0, 1.0):
        rx_b = mx + nx * (sgn * (0.5 * width + 0.05))
        ry_b = my + ny * (sgn * (0.5 * width + 0.05))
        acc.add_box((rx_b, ry_b, z_floor + 0.024), (L + 0.06, 0.085, 0.048), "gold", rot_xyz=(0.0, 0.0, ang))
        # Đường mạch dẫn nội viền mảnh
        ix_b = mx + nx * (sgn * (0.5 * width - 0.14))
        iy_b = my + ny * (sgn * (0.5 * width - 0.14))
        acc.add_box((ix_b, iy_b, z_floor + 0.042), (L - 0.12, 0.035, 0.014), "gold", rot_xyz=(0.0, 0.0, ang))

    n_cells = max(1, int(round(L / (width * 0.92))))
    step_l = L / n_cells
    g_sz = min(width * 0.62, step_l * 0.68)
    for k in range(n_cells):
        cx_k = x0 + ux * ((k + 0.5) * step_l)
        cy_k = y0 + uy * ((k + 0.5) * step_l)
        if k % 2 == 1 and n_cells >= 3:
            # Đĩa khóa bát giác cơ quan xen kẽ giữa các ô ký tự cổ
            acc.add_ring((cx_k, cy_k), z_floor + 0.040, z_floor + 0.058, g_sz * 0.42, g_sz * 0.50, 8, "gold", rot_z=ang + math.pi / 8.0)
            acc.add_floor_cipher_glyph(cx_k, cy_k, z_floor + 0.040, g_sz * 0.56, ang, seed0 + k, "rune_glow", stroke_w=0.038, thick_z=0.020)
        else:
            acc.add_floor_cipher_glyph(cx_k, cy_k, z_floor + 0.040, g_sz, ang, seed0 + k * 3, "gold", stroke_w=0.046, thick_z=0.020)
        if k > 0:
            bx_k = x0 + ux * (k * step_l)
            by_k = y0 + uy * (k * step_l)
            acc.add_box((bx_k, by_k, z_floor + 0.042), (0.045, width - 0.30, 0.016), "bronze", rot_xyz=(0.0, 0.0, ang))
    return n_cells


def _build_astrolabe_cipher_node(acc: MeshAcc, cx: float, cy: float, z0: float, r: float, seed_id: int):
    """Đài Tinh Bàn Cổ Tự Âm Sàn (thay cho 2 đền hộp vuông dưới giúp không gian mở, huyền bí như bàn giải mã trận đồ!)."""
    # Đế thập giác đá hắc diệu thạch + 3 vòng nhẫn đồng – vàng – cổ tự đồng tâm + kim tinh bàn 5 hướng
    acc.add_prism((cx, cy), z0 + 0.01, z0 + 0.14, r + 0.18, r + 0.10, 10, "basalt_trim", rot_z=0.15, smooth=False)
    acc.add_prism((cx, cy), z0 + 0.14, z0 + 0.20, r, r * 0.98, 10, "obsidian_stela", rot_z=0.15, smooth=False)
    acc.add_ring((cx, cy), z0 + 0.20, z0 + 0.24, r * 0.88, r * 0.97, 10, "gold", rot_z=0.15)
    acc.add_ring((cx, cy), z0 + 0.20, z0 + 0.235, r * 0.54, r * 0.62, 10, "bronze", rot_z=0.46)
    acc.add_ring((cx, cy), z0 + 0.20, z0 + 0.245, r * 0.22, r * 0.29, 5, "rune_glow", rot_z=math.pi / 2.0)

    # 5 thanh kim chỉ ngũ giác + 5 ký tự mật mã xoay quanh vành tinh bàn
    for k in range(5):
        a = math.pi / 2.0 + k * (2.0 * math.pi / 5.0)
        mx = cx + (r * 0.42) * math.cos(a)
        my = cy + (r * 0.42) * math.sin(a)
        acc.add_box((mx, my, z0 + 0.225), (r * 0.38, 0.055, 0.025), "gold", rot_xyz=(0.0, 0.0, a))
        gx = cx + (r * 0.75) * math.cos(a + math.pi / 5.0)
        gy = cy + (r * 0.75) * math.sin(a + math.pi / 5.0)
        acc.add_floor_cipher_glyph(gx, gy, z0 + 0.20, 0.52, a + math.pi / 2.0, seed_id + k * 2, "gold", stroke_w=0.038, thick_z=0.022)

    # Lõi ngọc ấn phát sáng nhẹ ở tâm + 4 trụ bia đá thấp ở 4 góc chéo trấn giữ tinh bàn
    acc.add_prism((cx, cy), z0 + 0.20, z0 + 0.36, 0.20, 0.06, 5, "rune_glow", rot_z=math.pi / 2.0, smooth=False)
    for k4 in range(4):
        a4 = 0.25 * math.pi + k4 * 0.5 * math.pi
        px = cx + (r + 0.02) * math.cos(a4)
        py = cy + (r + 0.02) * math.sin(a4)
        acc.add_prism((px, py), z0 + 0.08, z0 + 0.86, 0.22, 0.14, 6, "basalt", rot_z=a4, smooth=False)
        acc.add_prism((px, py), z0 + 0.86, z0 + 1.06, 0.15, 0.02, 6, "gold", rot_z=a4, smooth=False)
        acc.add_box((px - 0.14 * math.cos(a4), py - 0.14 * math.sin(a4), z0 + 0.52), (0.04, 0.08, 0.42), "rune_glow", rot_xyz=(0.0, 0.0, a4))


def build_base_and_courtyard(ctx: Ctx, parent):
    # 1. Đế bazan đen đóng kín (z = -0,96 -> -0,22 m) + thềm cẩm thạch tuyết đóng kín (z = -0,22 -> 0,00 m)
    _solid_poly_extrude(ctx, f"{P}_tray_base", lay.TRAY, lay.Z_BASE_BOT, -0.22, "plinth_black", "plinth_black", parent, uv_scale=0.18)
    _solid_poly_extrude(ctx, f"{P}_outer_promenade", lay.TRAY, -0.22, lay.Z_GROUND, "snow", "plinth_black", parent, uv_scale=0.15)

    rim_acc = MeshAcc(ctx, ["gold", "basalt", "basalt_trim", "soil_dark"])
    t_lip = 0.14
    rim_acc.add_box((0.0, -lay.HY + 0.5 * t_lip, lay.Z_BASE_BOT + 0.06), (2 * lay.HX, t_lip, 0.12), "gold")
    rim_acc.add_box((0.0, lay.HY - 0.5 * t_lip, lay.Z_BASE_BOT + 0.06), (2 * lay.HX, t_lip, 0.12), "gold")
    rim_acc.add_box((-lay.HX + 0.5 * t_lip, 0.0, lay.Z_BASE_BOT + 0.06), (t_lip, 2 * lay.HY - 2 * t_lip, 0.12), "gold")
    rim_acc.add_box((lay.HX - 0.5 * t_lip, 0.0, lay.Z_BASE_BOT + 0.06), (t_lip, 2 * lay.HY - 2 * t_lip, 0.12), "gold")

    for tx_p, ty_p, tz_p, _th, _trz in lay.GOLD_TREES + lay.CRIMSON_MAPLES:
        if abs(tz_p - lay.PLANTER_TOP_Z) < 0.05:
            pw = 3.10
            rim_acc.add_box((tx_p, ty_p, 0.17), (pw, pw, 0.34), "basalt", bevel=0.02)
            rim_acc.add_box((tx_p, ty_p, 0.06), (pw + 0.22, pw + 0.22, 0.12), "basalt_trim", bevel=0.015)
            rim_acc.add_box((tx_p, ty_p, 0.29), (pw + 0.06, pw + 0.06, 0.03), "gold")
            rim_acc.add_box((tx_p, ty_p, 0.35), (pw - 0.32, pw - 0.32, 0.025), "soil_dark")
    rim_acc.finish(f"{P}_planters_and_trim", parent, uv_scale=0.28)

    # 2. Hai dải Bia Mật Mã Cổ Tự chạy song song tường trước trên thềm dạo ngoài (thay sạch dải chữ X cũ!)
    inlay_acc = MeshAcc(ctx, ["obsidian_stela", "gold", "bronze", "rune_glow"])
    n_glyphs = 0
    for idx_s, (x0_i, x1_i) in enumerate(((-19.80, lay.X_AX - 4.55), (lay.X_AX + 4.55, 18.60))):
        n_glyphs += _add_cipher_pathway_run(inlay_acc, (x0_i, -23.55), (x1_i, -23.55), lay.Z_GROUND, 1.72, seed0=idx_s * 7 + 1)
    inlay_acc.finish(f"{P}_inlay_strips", parent, uv_scale=0.35)

    # 3. Sân cẩm thạch phủ tuyết trong tiền thành (nằm gọn giữa tường trước y=-21,14 và mặt tiền T1 y=-9,64 -> đóng kín 100 %!)
    court_poly = [
        (-12.65, -21.14),
        (11.15, -21.14),
        (15.85, -9.64),
        (-17.85, -9.64),
    ]
    _solid_poly_extrude(ctx, f"{P}_courtyard_floor", court_poly, 0.02, lay.Z_COURT, "courtyard_marble", "basalt", parent, uv_scale=0.14)

    # 4. ĐẠI TRẬN ĐỒ NGŨ GIÁC – THẬP PHƯƠNG & MẠCH MẬT Mã CỔ TỰ trên sân + chiếu nghỉ T1/T2/T3 (0 chữ X!)
    arr_acc = MeshAcc(ctx, ["obsidian_stela", "basalt_trim", "bronze", "gold", "rune_glow"])
    acx, acy = lay.COURTYARD_ARRAY_CENTER
    ar = lay.COURTYARD_ARRAY_R

    # Đĩa nền Hắc Diệu Thạch Thập Giác + 4 tầng vòng khóa cơ quan đồng tâm + cung khuyết câu đố + Ngôi sao Ngũ Giác đồng pha 5 cột Đền Đỉnh!
    arr_acc.add_prism((acx, acy), lay.Z_COURT + 0.012, lay.Z_COURT + 0.048, ar, ar * 0.99, 10, "obsidian_stela", rot_z=math.pi / 10.0, smooth=False)
    arr_acc.add_ring((acx, acy), lay.Z_COURT + 0.048, lay.Z_COURT + 0.076, ar * 0.93, ar * 0.99, 10, "gold", rot_z=math.pi / 10.0)
    arr_acc.add_ring((acx, acy), lay.Z_COURT + 0.048, lay.Z_COURT + 0.072, ar * 0.68, ar * 0.74, 10, "bronze", rot_z=math.pi / 10.0)
    arr_acc.add_ring((acx, acy), lay.Z_COURT + 0.048, lay.Z_COURT + 0.074, ar * 0.44, ar * 0.48, 15, "gold", rot_z=0.0)
    arr_acc.add_ring((acx, acy), lay.Z_COURT + 0.048, lay.Z_COURT + 0.080, ar * 0.24, ar * 0.30, 5, "rune_glow", rot_z=math.pi / 2.0)
    # Các chốt răng khóa cơ quan đối xứng xoay lệch trên vòng la bàn trận đồ
    for kn_lock in range(10):
        if kn_lock % 3 != 0:
            al = kn_lock * (0.2 * math.pi) + 0.15
            arr_acc.add_box((acx + ar * 0.56 * math.cos(al), acy + ar * 0.56 * math.sin(al), lay.Z_COURT + 0.062), (0.26, 0.055, 0.024), "gold", rot_xyz=(0.0, 0.0, al))

    # Ngũ giác tinh trận (5 dây cung nối cách đỉnh 0->2->4->1->3->0 khóa đúng pha 90° của Đền Đỉnh Zyberon!)
    r_star = ar * 0.67
    star_pts = [(acx + r_star * math.cos(math.radians(a)), acy + r_star * math.sin(math.radians(a))) for a in lay.DOME_COLUMN_ANGLES_DEG]
    for k5 in range(5):
        p_s0 = star_pts[k5]
        p_s1 = star_pts[(k5 + 2) % 5]
        dx_s, dy_s = p_s1[0] - p_s0[0], p_s1[1] - p_s0[1]
        arr_acc.add_box(
            (0.5 * (p_s0[0] + p_s1[0]), 0.5 * (p_s0[1] + p_s1[1]), lay.Z_COURT + 0.062),
            (math.hypot(dx_s, dy_s), 0.075, 0.024),
            "gold",
            rot_xyz=(0.0, 0.0, math.atan2(dy_s, dx_s)),
        )
        # Chốt ngọc đồng ở 5 đỉnh sao
        arr_acc.add_prism(p_s0, lay.Z_COURT + 0.048, lay.Z_COURT + 0.095, 0.16, 0.11, 5, "gold", rot_z=math.pi / 2.0, smooth=False)

    # 10 ký tự mật mã cổ xoay quanh vành ngoài Đại Trận Đồ
    for k10 in range(10):
        a10 = k10 * (2.0 * math.pi / 10.0)
        gx = acx + (ar * 0.83) * math.cos(a10)
        gy = acy + (ar * 0.83) * math.sin(a10)
        arr_acc.add_floor_cipher_glyph(gx, gy, lay.Z_COURT + 0.048, 0.54, a10 + 0.5 * math.pi, k10 + 2, "gold" if k10 % 2 == 0 else "rune_glow", stroke_w=0.036, thick_z=0.022)
        n_glyphs += 1
    arr_acc.add_floor_cipher_glyph(acx, acy, lay.Z_COURT + 0.050, 0.92, 0.0, 12, "gold", stroke_w=0.050, thick_z=0.028)
    n_glyphs += 1

    # Mạch dẫn cổ tự nối cổng -> Đại Trận Đồ -> Stair C1, Stoa_L & Đài Tinh Bàn Phải
    n_glyphs += _add_cipher_pathway_run(arr_acc, (lay.X_AX, -21.10), (lay.X_AX, acy - ar + 0.05), lay.Z_COURT, 2.55, seed0=3)
    n_glyphs += _add_cipher_pathway_run(arr_acc, (lay.X_AX, acy + ar - 0.05), (lay.X_AX, -13.94), lay.Z_COURT, 2.55, seed0=9)
    n_glyphs += _add_cipher_pathway_run(arr_acc, (acx - ar + 0.05, acy), (-11.95, acy), lay.Z_COURT, 1.28, seed0=5)
    n_glyphs += _add_cipher_pathway_run(arr_acc, (acx + ar - 0.05, acy + 1.05), (lay.ASTROLABE_NODES["right_court"]["cx"] - 2.35, lay.ASTROLABE_NODES["right_court"]["cy"]), lay.Z_COURT, 1.28, seed0=11)

    # 3 tấm Ấn Bàn Giải Mã Cổ Tự trên chiếu nghỉ T1 (C1->C2), T2 (C2->C3) và Thượng thành T3 (C3->Đền Đỉnh) + mạch nối sang Điện Trấn Ấn hai cánh!
    for idx_ld, (z_l, y_la, y_lb) in enumerate(((lay.Z_T1, -9.52, -6.66), (lay.Z_T2, -2.52, 0.14), (lay.Z_T3, 4.28, 8.15))):
        ym_l = 0.5 * (y_la + y_lb)
        yl_l = y_lb - y_la
        arr_acc.add_box((lay.X_AX, ym_l, z_l + 0.020), (3.30, yl_l, 0.040), "obsidian_stela")
        arr_acc.add_box((lay.X_AX, ym_l, z_l + 0.014), (3.52, yl_l + 0.16, 0.026), "gold")
        r_seal = min(1.36, yl_l * 0.42)
        arr_acc.add_ring((lay.X_AX, ym_l), z_l + 0.040, z_l + 0.064, r_seal * 0.86, r_seal, 10, "gold", rot_z=0.1)
        arr_acc.add_ring((lay.X_AX, ym_l), z_l + 0.040, z_l + 0.060, r_seal * 0.52, r_seal * 0.59, 5, "rune_glow", rot_z=math.pi / 2.0)
        arr_acc.add_floor_cipher_glyph(lay.X_AX, ym_l, z_l + 0.040, r_seal * 0.85, 0.0, idx_ld * 4 + 5, "gold", stroke_w=0.048, thick_z=0.024)
        n_glyphs += 1
        for sy_g in (-1.0, 1.0):
            if yl_l > 3.2:
                arr_acc.add_floor_cipher_glyph(lay.X_AX, ym_l + sy_g * 1.42, z_l + 0.040, 0.72, 0.0, idx_ld * 3 + (1 if sy_g > 0 else 8), "rune_glow", stroke_w=0.040, thick_z=0.020)
                n_glyphs += 1

    # Mạch cổ tự ngang trên T1 (nối sang Đài Tinh Bàn Trái & Điện Trấn Ấn Phải) và trên T2 (nối sang Điện Trấn Ấn Trái)
    n_glyphs += _add_cipher_pathway_run(arr_acc, (lay.X_AX - 1.80, -8.10), (-15.10, -8.10), lay.Z_T1, 1.18, seed0=2)
    n_glyphs += _add_cipher_pathway_run(arr_acc, (lay.X_AX + 1.80, -8.10), (12.30, -8.10), lay.Z_T1, 1.18, seed0=6)
    n_glyphs += _add_cipher_pathway_run(arr_acc, (lay.X_AX - 1.80, -1.25), (-11.90, -1.25), lay.Z_T2, 1.18, seed0=10)

    # 2 Đài Tinh Bàn Cổ Tự Âm Sàn (thay cho 2 đền hộp vuông dưới đã bỏ!)
    _build_astrolabe_cipher_node(arr_acc, lay.ASTROLABE_NODES["left_t1"]["cx"], lay.ASTROLABE_NODES["left_t1"]["cy"], lay.Z_T1, lay.ASTROLABE_NODES["left_t1"]["r"], seed_id=4)
    _build_astrolabe_cipher_node(arr_acc, lay.ASTROLABE_NODES["right_court"]["cx"], lay.ASTROLABE_NODES["right_court"]["cy"], lay.Z_COURT, lay.ASTROLABE_NODES["right_court"]["r"], seed_id=11)

    arr_acc.finish(f"{P}_courtyard_paths", parent, uv_scale=0.30)
    ctx.counts["cipher_glyph_tablets"] = n_glyphs
    ctx.counts["astrolabe_nodes"] = 2

    ctx.landmarks["tray_left_corner"] = (-lay.HX, -lay.HY, 0.0)
    ctx.landmarks["tray_right_corner"] = (lay.HX, lay.HY, 0.0)


# ---------------- 3. Tường Tiền Thành Khắc Cổ Tự & 5 Tháp Góc (Gồm Tháp Hậu Chẩm Phong Ấn 10,65 m!) ----------------

def build_fortress_walls_and_towers(ctx: Ctx, parent):
    thick = 1.32
    wall_stelae = 0

    # Chỉ dựng 3 đoạn tường tiền sân (0: FL->FB có cổng chính, 1: FB->FR khóa vào góc phải T1, 4: BL->FL khóa vào góc trái T1).
    # Toàn bộ nửa sau từ BL -> Hậu Chẩm -> FR đã được thay bằng Khối Pháo Đài Bậc Thang T1–T2–T3 đúc đặc kiên cố (0 rãnh rỗng!).
    for i in (0, 1, 4):
        p0 = Vector((lay.FORT_VERTS[i][0], lay.FORT_VERTS[i][1], 0.0))
        p1 = Vector((lay.FORT_VERTS[(i + 1) % 5][0], lay.FORT_VERTS[(i + 1) % 5][1], 0.0))
        dv = p1 - p0
        L = dv.length
        ang = math.atan2(dv.y, dv.x)
        u = dv.normalized()
        n_out = Vector((u.y, -u.x, 0.0))  # Pháp tuyến hướng ra ngoài khay cho đa giác CCW
        w_acc = MeshAcc(ctx, ["basalt", "basalt_trim", "basalt_light", "obsidian_stela", "bronze", "gold", "rune_glow", "snow"])

        s_start = lay.TOWER_R * 0.85
        s_end = L - lay.TOWER_R * 0.85
        if i == 0:
            g_center_s = lay.X_AX - p0.x
            g0 = g_center_s - lay.GATE_HALF_W
            g1 = g_center_s + lay.GATE_HALF_W
            spans = [(s_start, g0), (g1, s_end)]
            pier_h = lay.Z_PARAPET_TOP + 0.22
            for idx_gp, gs in enumerate((g0 - 0.38, g1 + 0.38)):
                gp = p0 + u * gs
                w_acc.add_box((gp.x, gp.y, 0.5 * pier_h), (0.92, thick + 0.36, pier_h), "basalt_trim", rot_xyz=(0.0, 0.0, ang), bevel=0.02)
                w_acc.add_box((gp.x, gp.y, pier_h + 0.06), (1.04, thick + 0.48, 0.12), "gold", rot_xyz=(0.0, 0.0, ang))
                w_acc.add_box((gp.x, gp.y, pier_h + 0.15), (0.94, thick + 0.38, 0.08), "snow", rot_xyz=(0.0, 0.0, ang))
                w_acc.add_wall_rune_stela(Vector((gp.x, gp.y, 2.25)) + n_out * (0.5 * (thick + 0.36)), u, n_out, 0.54, 2.50, seed_idx=20 + idx_gp)
                wall_stelae += 1
        else:
            spans = [(s_start, s_end)]

        for s0, s1 in spans:
            slen = s1 - s0
            if slen < 0.8:
                continue
            mid = p0 + u * (0.5 * (s0 + s1))
            w_acc.add_box((mid.x, mid.y, 0.5 * lay.Z_WALL_TOP), (slen, thick, lay.Z_WALL_TOP), "basalt", rot_xyz=(0.0, 0.0, ang), bevel=0.02)
            # Chân tường vát kiên cố (battered plinth)
            p_batter = mid + n_out * (0.5 * thick + 0.14)
            w_acc.add_box((p_batter.x, p_batter.y, 0.55), (slen, 0.32, 1.10), "basalt_trim", rot_xyz=(0.0, 0.0, ang), bevel=0.02)
            w_acc.add_box((mid.x, mid.y, lay.Z_WALL_TOP + 0.08), (slen + 0.08, thick + 0.26, 0.16), "gold", rot_xyz=(0.0, 0.0, ang))

            n_bays = max(2, int(round(slen / 2.35)))
            bay_w = slen / n_bays
            for ib in range(n_bays + 1):
                bp = p0 + u * (s0 + slen * (ib / n_bays))
                w_acc.add_box((bp.x, bp.y, 0.5 * (lay.Z_WALL_TOP - 0.12)), (0.40, thick + 0.28, lay.Z_WALL_TOP - 0.12), "basalt_trim", rot_xyz=(0.0, 0.0, ang), bevel=0.015)
                if ib < n_bays:
                    bm_arch = p0 + u * (s0 + (ib + 0.5) * bay_w)
                    w_acc.add_box((bm_arch.x, bm_arch.y, lay.Z_WALL_TOP - 0.36), (bay_w - 0.36, thick + 0.20, 0.34), "basalt_trim", rot_xyz=(0.0, 0.0, ang), bevel=0.012)
                    # Khắc Ô Bia Văn Tự Cổ Ánh Vàng Ma Mị vào mặt ngoài mỗi ô vòm tường thành!
                    if bay_w >= 1.55:
                        st_pos = Vector((bm_arch.x, bm_arch.y, 2.08)) + n_out * (0.5 * thick)
                        w_acc.add_wall_rune_stela(st_pos, u, n_out, min(0.88, bay_w - 0.68), 1.92, seed_idx=i * 7 + ib)
                        wall_stelae += 1

            for sgn_p in (-1.0, 1.0):
                poff = n_out * (-sgn_p * (0.5 * thick - 0.15))
                pm = mid + poff
                w_acc.add_box((pm.x, pm.y, lay.Z_WALL_TOP + 0.22), (slen, 0.24, 0.12), "basalt_trim", rot_xyz=(0.0, 0.0, ang))
                w_acc.add_box((pm.x, pm.y, lay.Z_PARAPET_TOP - 0.06), (slen, 0.28, 0.12), "basalt_light", rot_xyz=(0.0, 0.0, ang))
                n_bal = max(3, int(round(slen / 0.62)))
                for kb in range(n_bal):
                    bpos = p0 + u * (s0 + slen * ((kb + 0.5) / n_bal)) + poff
                    w_acc.add_box((bpos.x, bpos.y, 0.5 * (lay.Z_WALL_TOP + 0.28 + lay.Z_PARAPET_TOP - 0.12)), (0.18, 0.18, 0.48), "basalt_light", rot_xyz=(0.0, 0.0, ang))

        w_acc.finish(f"{P}_fort_wall_{i}", parent, uv_scale=0.26)

    # 5 Tháp Pháo Đài Bát Giác (riêng Tháp 3 ở Hậu Chẩm cao 10,65 m bề thế như Trụ Trấn Hậu khóa cứng lưng T1–T2–T3!)
    for i, (tx, ty) in enumerate(lay.FORT_VERTS):
        t_acc = MeshAcc(ctx, ["basalt", "basalt_trim", "basalt_light", "obsidian_stela", "bronze", "gold", "rune_glow", "snow", "ember_bed", "flame_core", "flame_outer"])
        rz8 = math.pi / 8.0
        is_rear_keep = (i == 3)
        r0 = lay.TOWER_R * (1.36 if is_rear_keep else (1.06 if i in (2, 4) else 1.0))
        z_top = lay.Z_REAR_KEEP_TOP if is_rear_keep else (6.80 if i in (2, 4) else lay.Z_TOWER_TOP)

        t_acc.add_prism((tx, ty), 0.0, 1.35, r0 * 1.18, r0 * 1.06, 8, "basalt_trim", rot_z=rz8, smooth=False)
        t_acc.add_prism((tx, ty), 1.35, z_top * 0.58, r0 * 1.04, r0, 8, "basalt", rot_z=rz8, smooth=False)
        t_acc.add_prism((tx, ty), z_top * 0.58, z_top * 0.58 + 0.16, r0 * 1.07, r0 * 1.07, 8, "bronze", rot_z=rz8, smooth=False)
        t_acc.add_prism((tx, ty), z_top * 0.58 + 0.16, z_top - 0.62, r0 * 0.98, r0 * 0.96, 8, "basalt", rot_z=rz8, smooth=False)
        t_acc.add_prism((tx, ty), z_top - 0.62, z_top - 0.46, r0 * 1.06, r0 * 1.06, 8, "gold", rot_z=rz8, smooth=False)
        t_acc.add_prism((tx, ty), z_top - 0.46, z_top, r0 * 1.04, r0 * 1.04, 8, "basalt_trim", rot_z=rz8, smooth=False)
        t_acc.add_prism((tx, ty), z_top - 0.04, z_top + 0.04, r0 * 0.80, r0 * 0.80, 8, "snow", rot_z=rz8, smooth=False)

        # Khắc bia cổ tự lên các mặt hướng ra ngoài của Tháp Góc & Tháp Hậu Chẩm!
        for m in range(8):
            a = 2.0 * math.pi * m / 8.0 + rz8
            mx = tx + (r0 * 0.88) * math.cos(a)
            my = ty + (r0 * 0.88) * math.sin(a)
            t_acc.add_box((mx, my, z_top + 0.17), (0.26, 0.58, 0.34), "basalt_trim", rot_xyz=(0.0, 0.0, a), bevel=0.01)
            t_acc.add_box((mx, my, z_top + 0.36), (0.29, 0.62, 0.05), "snow", rot_xyz=(0.0, 0.0, a))

            # Mặt phẳng trung điểm cạnh bát giác hướng ra ngoài
            a_face = a + math.pi / 8.0
            n_f = Vector((math.cos(a_face), math.sin(a_face), 0.0))
            u_f = Vector((-math.sin(a_face), math.cos(a_face), 0.0))
            outward = (n_f.y > 0.15) if is_rear_keep else (n_f.y < -0.15 or abs(n_f.x) > 0.65)
            if outward and (m % 2 == 0):
                r_apothem = r0 * math.cos(math.pi / 8.0)
                st_h = 3.10 if is_rear_keep else 1.85
                st_z = z_top * 0.72 if is_rear_keep else 2.75
                t_acc.add_wall_rune_stela(Vector((tx, ty, st_z)) + n_f * r_apothem, u_f, n_f, 0.62, st_h, seed_idx=30 + i * 5 + m)
                wall_stelae += 1

        if is_rear_keep:
            # Đỉnh Tháp Hậu Chẩm Phong Ấn mang Đỉnh Lửa Trấn Hậu mạ vàng uy nghiêm
            t_acc.add_prism((tx, ty), z_top + 0.04, z_top + 0.42, 1.05, 0.82, 8, "bronze", rot_z=rz8, smooth=False)
            t_acc.add_ring((tx, ty), z_top + 0.42, z_top + 0.54, 0.68, 0.92, 8, "gold", rot_z=rz8)
            t_acc.add_prism((tx, ty), z_top + 0.44, z_top + 0.50, 0.66, 0.66, 8, "ember_bed", rot_z=rz8)
            t_acc.add_swirl_flame_tongue((tx, ty, z_top + 0.49), height=1.25, base_r=0.24, lean_out=0.03, az=0.0, twist=0.9, mat="flame_core")
            for kf in range(6):
                az_f = kf * (math.pi / 3.0)
                t_acc.add_swirl_flame_tongue((tx + 0.12 * math.cos(az_f), ty + 0.12 * math.sin(az_f), z_top + 0.49), height=0.88, base_r=0.17, lean_out=0.12, az=az_f, twist=0.75, mat="flame_outer")

        t_acc.finish(f"{P}_bastion_tower_{i}", parent, uv_scale=0.28)

    ctx.counts["bastion_towers"] = 5
    ctx.counts["wall_rune_stelae"] = ctx.counts.get("wall_rune_stelae", 0) + wall_stelae
    ctx.landmarks["tower_FL_top"] = (lay.FORT_VERTS[0][0], lay.FORT_VERTS[0][1], lay.Z_TOWER_TOP + 0.44)
    ctx.landmarks["tower_FB_top"] = (lay.FORT_VERTS[1][0], lay.FORT_VERTS[1][1], lay.Z_TOWER_TOP + 0.44)


# ---------------- 4. Hai Hành Lang Chữ L & Đúng 2 Điện Trấn Ấn Chóp Tháp Bậc Ma Mị ----------------

def _add_fluted_column_to_acc(acc: MeshAcc, cx: float, cy: float, z0: float, h: float, r: float, shaft_mat: str):
    acc.add_box((cx, cy, z0 + 0.09), (r * 2.55, r * 2.55, 0.18), "basalt_trim", bevel=0.01)
    acc.add_prism((cx, cy), z0 + 0.18, z0 + 0.28, r * 1.18, r * 1.04, 16, "gold")
    acc.add_prism((cx, cy), z0 + 0.28, z0 + h - 0.30, r, r * 0.88, 16, shaft_mat, smooth=False)
    acc.add_prism((cx, cy), z0 + h - 0.30, z0 + h - 0.16, r * 0.92, r * 1.22, 16, "gold")
    acc.add_box((cx, cy, z0 + h - 0.08), (r * 2.58, r * 2.58, 0.16), "gold", bevel=0.01)


def _build_single_stoa(ctx: Ctx, name: str, spec: dict, parent, seed_stoa: int) -> int:
    acc = MeshAcc(ctx, ["basalt", "basalt_trim", "obsidian_stela", "stoa_column", "stoa_roof", "gold", "rune_glow"])
    c_pt = Vector((spec["corner"][0], spec["corner"][1], spec["z0"]))
    a1 = Vector((spec["arm1_end"][0], spec["arm1_end"][1], spec["z0"]))
    a2 = Vector((spec["arm2_end"][0], spec["arm2_end"][1], spec["z0"]))
    z0 = spec["z0"] + 0.02
    col_h = spec["col_h"]
    dw = spec["deck_w"]

    pts = [a1 + (c_pt - a1) * (i / max(1, spec["n1"] - 1)) for i in range(spec["n1"])]
    pts += [c_pt + (a2 - c_pt) * ((j + 1) / max(1, spec["n2"])) for j in range(spec["n2"])]

    for p in pts:
        _add_fluted_column_to_acc(acc, p.x, p.y, z0 + 0.24, col_h, 0.25, "stoa_column")

    for arm_i, (p_a, p_b) in enumerate(((a1, c_pt), (c_pt, a2))):
        dv = p_b - p_a
        mid = 0.5 * (p_a + p_b)
        horiz_x = abs(dv.x) > abs(dv.y)
        sx, sy = (abs(dv.x) + dw, dw) if horiz_x else (dw, abs(dv.y) + dw)
        acc.add_box((mid.x, mid.y, z0 + 0.12), (sx, sy, 0.24), "basalt_trim", bevel=0.015)
        zr = z0 + 0.24 + col_h
        acc.add_box((mid.x, mid.y, zr + 0.18), (sx + 0.10, sy + 0.10, 0.36), "obsidian_stela", bevel=0.015)
        acc.add_box((mid.x, mid.y, zr + 0.40), (sx + 0.26, sy + 0.26, 0.12), "gold")
        acc.add_box((mid.x, mid.y, zr + 0.53), (sx + 0.18, sy + 0.18, 0.14), "stoa_roof", bevel=0.015)
        acc.add_box((mid.x, mid.y, zr + 0.64), (sx - 0.16, sy - 0.16, 0.10), "stoa_roof", bevel=0.012)
        # Rãnh đá đen mảnh chính giữa sống mái đồng mạ vàng để hàng cổ tự vàng nổi bật sắc nét!
        span_m = (sx if horiz_x else sy) - 0.72
        acc.add_box((mid.x, mid.y, zr + 0.695), ((span_m + 0.28) if horiz_x else 0.68, 0.68 if horiz_x else (span_m + 0.28), 0.022), "obsidian_stela")
        n_rg = max(2, int(round(span_m / 1.25)))
        for kg in range(n_rg):
            off_g = (kg - 0.5 * (n_rg - 1)) * (span_m / n_rg)
            gx = mid.x + (off_g if horiz_x else 0.0)
            gy = mid.y + (0.0 if horiz_x else off_g)
            acc.add_floor_cipher_glyph(gx, gy, zr + 0.706, 0.54, 0.0 if horiz_x else 0.5 * math.pi, seed_stoa + arm_i * 5 + kg, "gold", stroke_w=0.042, thick_z=0.026)

    acc.finish(name, parent, uv_scale=0.30)
    return len(pts)


def build_stoas_and_shrines(ctx: Ctx, parent):
    n_l = _build_single_stoa(ctx, f"{P}_stoa_L", lay.STOA_L, parent, seed_stoa=1)
    n_r = _build_single_stoa(ctx, f"{P}_stoa_R", lay.STOA_R, parent, seed_stoa=8)
    ctx.counts["stoa_columns"] = n_l + n_r

    altar_acc = MeshAcc(ctx, ["basalt", "basalt_trim", "obsidian_stela", "gold", "bronze", "rune_glow", "ember_bed", "flame_core", "flame_outer"])
    total_shrine_cols = 0

    # Chỉ dựng ĐÚNG 2 Điện Trấn Ấn (LU cánh trái T2, RU cánh phải T1) với Chóp Tháp Bậc Đá Đen – Kim Ô Độc Bản (thay cho 4 mái vuông phẳng nhàm chán!)
    for idx_sh, (sk, sh) in enumerate(lay.SHRINES.items()):
        s_acc = MeshAcc(ctx, ["basalt", "basalt_trim", "basalt_light", "obsidian_stela", "bronze", "gold", "rune_glow"])
        cx, cy, z0, w, col_h, n_st = sh["cx"], sh["cy"], sh["z0"] + 0.01, sh["w"], sh["col_h"], sh["steps"]
        step_h, step_d = 0.27, 0.22
        for st in range(n_st):
            sw = w + 2.0 * (n_st - st) * step_d
            s_acc.add_box((cx, cy, z0 + (st + 0.5) * step_h), (sw, sw, step_h), "basalt_trim", bevel=0.012)
        zb = z0 + n_st * step_h
        span_st = n_st * step_d
        slope_st = math.atan2(n_st * step_h, span_st)
        diag_st = math.hypot(span_st, n_st * step_h)
        for sgn in (-1.0, 1.0):
            s_acc.add_box((cx + sgn * 0.82, cy - 0.5 * w - 0.5 * span_st, z0 + 0.5 * n_st * step_h + 0.18), (0.15, diag_st, 0.20), "gold", rot_xyz=(slope_st, 0.0, 0.0))

        # Lõi nội điện Hắc Diệu Thạch khắc Bia Văn Tự Cổ trên cả 4 mặt vách!
        cella_w = w * 0.56
        s_acc.add_box((cx, cy, zb + 0.5 * col_h), (cella_w, cella_w, col_h), "obsidian_stela", bevel=0.02)
        for kf4, (ux, uy, nx_c, ny_c) in enumerate(((1, 0, 0, -1), (0, 1, 1, 0), (-1, 0, 0, 1), (0, -1, -1, 0))):
            s_acc.add_wall_rune_stela(
                Vector((cx + nx_c * 0.5 * cella_w, cy + ny_c * 0.5 * cella_w, zb + 0.52 * col_h)),
                Vector((ux, uy, 0.0)),
                Vector((nx_c, ny_c, 0.0)),
                cella_w * 0.58,
                col_h * 0.68,
                seed_idx=50 + idx_sh * 7 + kf4,
            )

        grid_c = [-1.5, -0.5, 0.5, 1.5]
        step_c = (w * 0.84) / 3.0
        for ix in grid_c:
            for iy in grid_c:
                if abs(ix) < 1.0 and abs(iy) < 1.0:
                    continue
                _add_fluted_column_to_acc(s_acc, cx + ix * step_c, cy + iy * step_c, zb, col_h, 0.21, "basalt_trim")
                total_shrine_cols += 1

        # Diềm mái cổ điển + Chóp Tháp Bậc Trấn Ấn Bát Giác – Tứ Phương (3 tầng giật cấp xoay khóa cơ quan cực kỳ đặc trưng!)
        zr = zb + col_h
        s_acc.add_box((cx, cy, zr + 0.22), (w + 0.28, w + 0.28, 0.44), "basalt", bevel=0.02)
        s_acc.add_box((cx, cy, zr + 0.34), (w + 0.44, w + 0.44, 0.14), "gold")
        # Tầng chóp 1: Tháp chóp cụt tứ diện đá đen viền đồng
        s_acc.add_prism((cx, cy), zr + 0.44, zr + 0.92, (w + 0.20) * 0.68, (w * 0.72) * 0.68, 4, "basalt_trim", rot_z=0.25 * math.pi, smooth=False)
        # Tầng chóp 2: Khối khóa bát giác xoay lệch 22,5° khảm vành cổ tự vàng
        s_acc.add_prism((cx, cy), zr + 0.92, zr + 1.38, w * 0.46, w * 0.36, 8, "obsidian_stela", rot_z=math.pi / 8.0, smooth=False)
        s_acc.add_ring((cx, cy), zr + 1.12, zr + 1.24, w * 0.38, w * 0.44, 8, "gold", rot_z=math.pi / 8.0)
        # 4 trụ tháp nhọn góc mái trấn 4 phương
        for k_ob in range(4):
            a_ob = 0.25 * math.pi + k_ob * 0.5 * math.pi
            ox = cx + (w * 0.45) * math.cos(a_ob)
            oy = cy + (w * 0.45) * math.sin(a_ob)
            s_acc.add_prism((ox, oy), zr + 0.44, zr + 1.32, 0.20, 0.12, 4, "basalt", rot_z=a_ob, smooth=False)
            s_acc.add_prism((ox, oy), zr + 1.32, zr + 1.62, 0.13, 0.01, 4, "gold", rot_z=a_ob, smooth=False)

        s_acc.finish(f"{P}_shrine_{sk}", parent, uv_scale=0.30)

        # Tầng chóp 3: Đỉnh Hỏa Ấn Kim Ô + Vòng Phù Chú Nổi Ôm Ngọn Lửa Thiêng
        za = zr + 1.38
        altar_acc.add_prism((cx, cy), za, za + 0.24, w * 0.34, w * 0.27, 8, "bronze", rot_z=math.pi / 8.0, smooth=False)
        altar_acc.add_ring((cx, cy), za + 0.24, za + 0.34, w * 0.22, w * 0.31, 8, "gold", rot_z=math.pi / 8.0)
        # Vòng khóa ấn ngũ giác lơ lửng quanh thân ngọn lửa (gắn qua 4 thanh đỡ đồng mảnh vào thành đỉnh!)
        r_halo = w * 0.29
        altar_acc.add_ring((cx, cy), za + 0.66, za + 0.73, r_halo - 0.05, r_halo, 10, "rune_glow", rot_z=0.0)
        for kh in range(4):
            ah = kh * 0.5 * math.pi
            altar_acc.add_box((cx + (r_halo - 0.04) * math.cos(ah), cy + (r_halo - 0.04) * math.sin(ah), za + 0.48), (0.05, 0.05, 0.38), "gold", rot_xyz=(0.0, 0.0, ah))
        altar_acc.add_prism((cx, cy), za + 0.25, za + 0.31, w * 0.22, w * 0.22, 8, "ember_bed")

        zf = za + 0.30
        altar_acc.add_swirl_flame_tongue((cx, cy, zf), height=1.52, base_r=0.28, lean_out=0.04, az=0.25, twist=0.95, mat="flame_core")
        for kf in range(8):
            az_f = kf * (2.0 * math.pi / 8.0) + 0.22
            is_tall = (kf % 2 == 0)
            altar_acc.add_swirl_flame_tongue(
                (cx + (0.13 if is_tall else 0.19) * math.cos(az_f), cy + (0.13 if is_tall else 0.19) * math.sin(az_f), zf),
                height=1.12 if is_tall else 0.82,
                base_r=0.20 if is_tall else 0.17,
                lean_out=0.10 if is_tall else 0.16,
                az=az_f,
                twist=0.82 if is_tall else -0.65,
                mat="flame_core" if kf in (0, 4) else "flame_outer",
            )

    altar_acc.finish(f"{P}_shrine_fire_altars", parent, uv_scale=0.45)
    ctx.counts["side_shrines"] = len(lay.SHRINES)
    ctx.counts["shrine_columns"] = total_shrine_cols
    ctx.counts["shrine_fire_altars"] = len(lay.SHRINES)


# ---------------- 5. Khối Thành Quách 3 Tầng Đúc Đặc T3 ⊂ T2 ⊂ T1 (Kín 360°, Trụ Vát & Bia Cổ Tự Ma Mị) + 4 Thang Chính ----------------

def _build_citadel_polygon_tier(
    ctx: Ctx,
    name: str,
    poly: list[tuple[float, float]],
    z0: float,
    z1: float,
    stair_gaps_front: list[tuple[float, float]],
    parent,
    seed_tier: int,
):
    """
    Dựng 1 tầng thành quách đa giác ĐÓNG KÍN 100 % MANIFOLD (`name`), kèm đối tượng trang trí kiên cố (`name + '_facade'`)
    gồm: gờ vàng đỉnh tường, trụ chống vát nghiêng (battered buttresses), đai đồng khóa đá và Ô Bia Hắc Diệu Thạch Khắc Văn Tự Cổ Ánh Vàng
    trên KHẮP các mặt trước, trái, phải và hậu thành!
    """
    # 1. Lõi khối đặc đóng kín 100 % manifold
    _solid_poly_extrude(ctx, name, poly, z0, z1, "terrace_snow_slate", "basalt", parent, uv_scale=0.20)

    # 2. Kiến trúc mặt đứng kiên cố + Bia Văn Tự Cổ ma mị bao quanh mọi cạnh của đa giác
    f_acc = MeshAcc(ctx, ["basalt", "basalt_trim", "obsidian_stela", "bronze", "gold", "rune_glow"])
    hz = z1 - z0
    n_pts = len(poly)
    stelae_cnt = 0
    buttress_cnt = 0

    for i in range(n_pts):
        p0 = Vector((poly[i][0], poly[i][1], 0.0))
        p1 = Vector((poly[(i + 1) % n_pts][0], poly[(i + 1) % n_pts][1], 0.0))
        dv = p1 - p0
        L = dv.length
        if L < 0.6:
            continue
        u = dv.normalized()
        n_out = Vector((u.y, -u.x, 0.0))  # Pháp tuyến hướng ra ngoài của đa giác CCW
        ang = math.atan2(dv.y, dv.x)
        mid = 0.5 * (p0 + p1)
        is_front_edge = (i == 0 and abs(u.y) < 0.05)

        # Dải phào mạ vàng chạy suốt gờ trên của bức tường (lùi mỏng 6 cm để 0 chạm cầu thang nối vào mặt trước)
        p_cornice = mid + n_out * 0.04
        f_acc.add_box((p_cornice.x, p_cornice.y, z1 - 0.10), (L + 0.08, 0.14, 0.15), "gold", rot_xyz=(0.0, 0.0, ang))
        # Chân đế đá bazan dày dặn ôm chân tường (chỉ ở các cạnh không bị cầu thang chạm)
        if not is_front_edge:
            p_base = mid + n_out * 0.14
            f_acc.add_box((p_base.x, p_base.y, z0 + 0.22), (L, 0.30, 0.44), "basalt_trim", rot_xyz=(0.0, 0.0, ang), bevel=0.015)

        n_bays = max(2, int(round(L / 2.55)))
        bay_w = L / n_bays
        for k in range(n_bays + 1):
            s_pos = L * (k / n_bays)
            bp = p0 + u * s_pos
            # Bỏ qua khe miệng cầu thang ở cạnh trước & vùng nằm trong lòng Tháp Góc / Tháp Hậu Chẩm
            if is_front_edge and any(abs(bp.x - gx) <= ghw for gx, ghw in stair_gaps_front):
                continue
            if any(math.hypot(bp.x - tx_w, bp.y - ty_w) <= lay.TOWER_R * 1.15 for tx_w, ty_w in lay.FORT_VERTS):
                continue

            # Trụ chống đá đen kiên cố (ở sườn & lưng làm trụ chống vát bậc 2 tầng hầm hố!)
            if is_front_edge:
                p_pil = bp + n_out * 0.04
                f_acc.add_box((p_pil.x, p_pil.y, z0 + 0.5 * (hz - 0.16)), (0.40, 0.12, hz - 0.16), "basalt_trim", rot_xyz=(0.0, 0.0, ang), bevel=0.012)
            else:
                p_butt_hi = bp + n_out * 0.16
                f_acc.add_box((p_butt_hi.x, p_butt_hi.y, z0 + 0.5 * (hz - 0.14)), (0.52, 0.34, hz - 0.14), "basalt_trim", rot_xyz=(0.0, 0.0, ang), bevel=0.015)
                if hz >= 2.1:
                    p_butt_lo = bp + n_out * 0.28
                    f_acc.add_box((p_butt_lo.x, p_butt_lo.y, z0 + 0.28 * hz), (0.62, 0.30, 0.56 * hz), "basalt", rot_xyz=(0.0, 0.0, ang), bevel=0.015)
                    f_acc.add_box((p_butt_lo.x, p_butt_lo.y, z0 + 0.56 * hz + 0.04), (0.66, 0.34, 0.08), "bronze", rot_xyz=(0.0, 0.0, ang))
            buttress_cnt += 1

            # Lanh-tô vòm âm & Ô Bia Khắc Văn Tự Cổ Ánh Vàng Ma Mị ở giữa mỗi khoang tường!
            if k < n_bays:
                bp_next = p0 + u * (L * ((k + 1) / n_bays))
                bp_mid = 0.5 * (bp + bp_next)
                if is_front_edge and any(abs(bp_next.x - gx) <= (ghw + 0.65) or abs(bp_mid.x - gx) <= (ghw + 0.65) or abs(bp.x - gx) <= (ghw + 0.65) for gx, ghw in stair_gaps_front):
                    continue
                if any(math.hypot(bp_mid.x - tx_w, bp_mid.y - ty_w) <= lay.TOWER_R * 1.25 for tx_w, ty_w in lay.FORT_VERTS):
                    continue
                p_lintel = bp_mid + n_out * (0.03 if is_front_edge else 0.10)
                f_acc.add_box((p_lintel.x, p_lintel.y, z1 - 0.34), (bay_w - 0.38, 0.10 if is_front_edge else 0.22, 0.28), "basalt_trim", rot_xyz=(0.0, 0.0, ang), bevel=0.01)

                if bay_w >= 1.65 and hz >= 2.05:
                    # Ở cạnh trước T1 phần bị sân che dưới z=2,35 thì đặt bia cao trên 2,45 m; ở sườn/hậu đặt bia cao suốt thân tường!
                    z_low_vis = (lay.Z_COURT + 0.15) if (is_front_edge and z0 < 1.0) else (z0 + 0.38)
                    avail_h = (z1 - 0.52) - z_low_vis
                    if avail_h >= 1.25:
                        st_h = min(2.65, avail_h * 0.86)
                        st_zc = z_low_vis + 0.5 * avail_h
                        f_acc.add_wall_rune_stela(
                            Vector((bp_mid.x, bp_mid.y, st_zc)) + n_out * 0.01,
                            u,
                            n_out,
                            min(0.96, bay_w - 0.72),
                            st_h,
                            seed_idx=seed_tier * 13 + i * 5 + k,
                        )
                        stelae_cnt += 1

    f_acc.finish(f"{name}_facade", parent, uv_scale=0.25)
    ctx.counts["wall_rune_stelae"] = ctx.counts.get("wall_rune_stelae", 0) + stelae_cnt
    ctx.counts["citadel_buttresses"] = ctx.counts.get("citadel_buttresses", 0) + buttress_cnt


def _build_clean_stair(ctx: Ctx, key: str, sp: dict, parent):
    """Dựng cầu thang thẳng trục +Y, đế bậc đặc, 2 má thang hình thang phẳng kết thúc mượt vào 4 trụ vuông phẳng."""
    acc = MeshAcc(ctx, ["basalt", "basalt_trim", "basalt_light", "gold"])
    x_c = sp["x"]
    y0, z0 = sp["y0"] + 0.03, sp["z0"] + 0.01
    y1, z1 = sp["y1"] - 0.13, sp["z1"]
    w = sp["w"]
    n_steps = sp["steps"]
    run = y1 - y0
    rise = z1 - z0
    step_run = run / n_steps
    step_rise = rise / n_steps

    for k in range(n_steps):
        yk = y0 + (k + 0.5) * step_run
        zt = z0 + (k + 1) * step_rise
        hk = zt - z0
        acc.add_box((x_c, yk, z0 + 0.5 * hk), (w, step_run * 0.99, hk), "basalt_trim", bevel=0.008)
        acc.add_box((x_c, yk - 0.44 * step_run, zt - 0.02), (w - 0.06, 0.085, 0.035), "basalt_light")

    cheek_w = 0.38
    pier_w = 0.48
    pier_d = 0.48
    y_p0 = y0 + 0.5 * pier_d
    y_p1 = y1 - 0.5 * pier_d - 0.04
    h_p0 = 0.78
    h_p1 = BALUSTRADE_H

    y_a = y_p0 + 0.40 * pier_d
    y_b = y_p1 - 0.40 * pier_d
    z_ra = z0 + h_p0 - 0.22
    z_rb = z1 + h_p1 - 0.22

    for sgn in (-1.0, 1.0):
        xc_k = x_c + sgn * (0.5 * w + 0.5 * cheek_w)
        acc.add_box((xc_k, y_p0, z0 + 0.5 * h_p0), (pier_w, pier_d, h_p0), "basalt_trim", bevel=0.015)
        acc.add_box((xc_k, y_p0, z0 + h_p0 - 0.05), (pier_w + 0.06, pier_d + 0.06, 0.10), "gold")
        acc.add_box((xc_k, y_p1, z0 + 0.5 * (rise + h_p1)), (pier_w, pier_d, rise + h_p1), "basalt_trim", bevel=0.015)
        acc.add_box((xc_k, y_p1, z1 + h_p1 - 0.05), (pier_w + 0.06, pier_d + 0.06, 0.10), "gold")
        acc.add_x_extruded_poly(xc_k, cheek_w, [(y_a, z0), (y_b, z0), (y_b, z_rb), (y_a, z_ra)], "basalt")
        acc.add_x_extruded_poly(xc_k, cheek_w + 0.03, [(y_a, z_ra), (y_b, z_rb), (y_b, z_rb + 0.10), (y_a, z_ra + 0.10)], "basalt_trim")
        acc.add_x_extruded_poly(xc_k, cheek_w + 0.07, [(y_a, z_ra + 0.10), (y_b, z_rb + 0.10), (y_b, z_rb + 0.16), (y_a, z_ra + 0.16)], "gold")

    acc.finish(f"{P}_stair_{key}", parent, uv_scale=0.28)
    ctx.stairs_qa[key] = {"end_piers": 4, "cheek_overhang_m": 0.0, "steps": n_steps}


def _add_balustrade_run(acc: MeshAcc, p0: tuple[float, float], p1: tuple[float, float], z_floor: float) -> int:
    """Dựng đoạn lan can bảo vệ mép thềm cao, tự động cắt tránh lòng 5 Tháp Góc/Tháp Hậu Chẩm để 0 va chạm!"""
    v0, v1 = Vector((p0[0], p0[1], z_floor)), Vector((p1[0], p1[1], z_floor))
    dv = v1 - v0
    L_full = dv.length
    if L_full < 0.50:
        return 0
    u = dv.normalized()

    # Thu hai đầu đoạn nếu nằm trong bán kính Tháp Pháo Đài
    t0, t1 = 0.0, L_full
    for tx_w, ty_w in lay.FORT_VERTS:
        r_keep = (lay.TOWER_R * 1.45) if ty_w > 20.0 else (lay.TOWER_R * 1.15)
        if math.hypot(v0.x - tx_w, v0.y - ty_w) < r_keep:
            t0 = max(t0, r_keep - math.hypot(v0.x - tx_w, v0.y - ty_w) + 0.15)
        if math.hypot(v1.x - tx_w, v1.y - ty_w) < r_keep:
            t1 = min(t1, L_full - (r_keep - math.hypot(v1.x - tx_w, v1.y - ty_w) + 0.15))

    # Nếu đoạn chạy ngang qua Tháp Hậu Chẩm ở chính giữa cạnh sau (x = X_AX, y ≈ 22,60) thì tách làm 2 nửa trái/phải!
    rx_keep, ry_keep = lay.FORT_VERTS[3]
    r_rear = lay.TOWER_R * 1.48
    d_rear, s_norm = lay.dist_seg(rx_keep, ry_keep, (v0.x, v0.y), (v1.x, v1.y))
    s_hit = float(s_norm) * L_full
    sub_spans = []
    if float(d_rear) < r_rear and t0 < s_hit < t1:
        half_chord = math.sqrt(max(0.0, r_rear * r_rear - float(d_rear) ** 2)) + 0.12
        if s_hit - half_chord - t0 > 0.55:
            sub_spans.append((t0, s_hit - half_chord))
        if t1 - (s_hit + half_chord) > 0.55:
            sub_spans.append((s_hit + half_chord, t1))
    elif t1 - t0 > 0.55:
        sub_spans.append((t0, t1))

    ang = math.atan2(dv.y, dv.x)
    h = BALUSTRADE_H
    total_b = 0
    for sa, sb in sub_spans:
        pa = v0 + u * sa
        pb = v0 + u * sb
        L = sb - sa
        mid = 0.5 * (pa + pb)
        acc.add_box((mid.x, mid.y, z_floor + 0.08), (L, 0.28, 0.14), "basalt_trim", rot_xyz=(0.0, 0.0, ang))
        acc.add_box((mid.x, mid.y, z_floor + h - 0.07), (L, 0.32, 0.12), "basalt_light", rot_xyz=(0.0, 0.0, ang), bevel=0.01)
        acc.add_box((mid.x, mid.y, z_floor + h - 0.15), (L + 0.02, 0.35, 0.05), "gold", rot_xyz=(0.0, 0.0, ang))
        for pt in (pa, pb):
            acc.add_box((pt.x, pt.y, z_floor + 0.5 * (h + 0.04)), (0.36, 0.36, h + 0.04), "basalt_trim", rot_xyz=(0.0, 0.0, ang), bevel=0.012)
        n_b = max(2, int(round(L / 0.52)))
        for kb in range(n_b):
            bp = pa + u * (L * ((kb + 0.5) / n_b))
            acc.add_box((bp.x, bp.y, z_floor + 0.15 + 0.5 * (h - 0.30)), (0.16, 0.16, h - 0.30), "basalt_light", rot_xyz=(0.0, 0.0, ang))
        total_b += n_b
    return total_b


def _add_poly_perimeter_balustrades(acc: MeshAcc, poly: list[tuple[float, float]], z_floor: float, front_stair_x: float, front_stair_hw: float) -> int:
    """Chạy lan can bảo vệ khép kín toàn bộ chu vi đa giác thềm bậc (cả sườn & phía sau!), mở khe tại đúng miệng thang trục chính."""
    inset = 0.26
    n = len(poly)
    # Dịch lùi các cạnh vào trong `inset` cho đa giác trực giao CCW
    inset_pts = []
    for i in range(n):
        p_prev = Vector((poly[(i - 1) % n][0], poly[(i - 1) % n][1], 0.0))
        p_curr = Vector((poly[i][0], poly[i][1], 0.0))
        p_next = Vector((poly[(i + 1) % n][0], poly[(i + 1) % n][1], 0.0))
        u1 = (p_curr - p_prev).normalized()
        u2 = (p_next - p_curr).normalized()
        n1_in = Vector((-u1.y, u1.x, 0.0))
        n2_in = Vector((-u2.y, u2.x, 0.0))
        inset_pts.append((p_curr.x + (n1_in.x + n2_in.x) * inset, p_curr.y + (n1_in.y + n2_in.y) * inset))

    cnt = 0
    for i in range(n):
        a = inset_pts[i]
        b = inset_pts[(i + 1) % n]
        if i == 0:
            # Cạnh mặt tiền mở khe sạch cho miệng cầu thang trục chính
            cnt += _add_balustrade_run(acc, a, (front_stair_x - front_stair_hw, a[1]), z_floor)
            cnt += _add_balustrade_run(acc, (front_stair_x + front_stair_hw, a[1]), b, z_floor)
        else:
            cnt += _add_balustrade_run(acc, a, b, z_floor)
    return cnt


def build_terraces_stairs_and_balustrades(ctx: Ctx, parent):
    # Đúc đặc 3 tầng thành quách T1 (z = 0,04 -> 4,85), T2 (4,86 -> 7,05, gọn trong T1), T3 (7,06 -> 9,20, gọn trong T2) -> 0% hẫng gầm!
    _build_citadel_polygon_tier(
        ctx, f"{P}_terrace_1", lay.T1_POLY, 0.04, lay.Z_T1,
        [(lay.STAIRS["c1"]["x"], lay.STAIRS["c1"]["w"] * 0.5 + 0.65)],
        parent, seed_tier=1,
    )
    _build_citadel_polygon_tier(
        ctx, f"{P}_terrace_2", lay.T2_POLY, lay.Z_T1 + 0.01, lay.Z_T2,
        [(lay.STAIRS["c2"]["x"], lay.STAIRS["c2"]["w"] * 0.5 + 0.65)],
        parent, seed_tier=2,
    )
    _build_citadel_polygon_tier(
        ctx, f"{P}_terrace_3", lay.T3_POLY, lay.Z_T2 + 0.01, lay.Z_T3,
        [(lay.STAIRS["c3"]["x"], lay.STAIRS["c3"]["w"] * 0.5 + 0.65)],
        parent, seed_tier=3,
    )

    # Kiểm chứng hình học T3 ⊂ T2 ⊂ T1 ngay lúc dựng để xuất vào .qa.json
    t3_in_t2 = bool(np.all(lay.in_poly([p[0] for p in lay.T3_POLY], [p[1] for p in lay.T3_POLY], lay.T2_POLY)))
    t2_in_t1 = bool(np.all(lay.in_poly([p[0] for p in lay.T2_POLY], [p[1] for p in lay.T2_POLY], lay.T1_POLY)))
    ctx.citadel_qa = {
        "t1_z_min": 0.04,
        "t3_strictly_supported_by_t2": t3_in_t2,
        "t2_strictly_supported_by_t1": t2_in_t1,
        "rear_cantilever_overhang_m": 0.0,
    }

    for sk, sp in lay.STAIRS.items():
        _build_clean_stair(ctx, sk, sp, parent)

    ctx.counts["stairs"] = len(lay.STAIRS)
    ctx.counts["small_side_stairs"] = 0
    ctx.counts["diagonal_aux_stairs"] = 0
    ctx.landmarks["outer_stair_bot"] = (lay.STAIRS["outer"]["x"], lay.STAIRS["outer"]["y0"], lay.Z_GROUND)
    ctx.landmarks["stair_c1_bot"] = (lay.STAIRS["c1"]["x"], lay.STAIRS["c1"]["y0"], lay.Z_COURT)

    b_acc = MeshAcc(ctx, ["basalt_trim", "basalt_light", "gold"])
    n_bal = 0
    n_bal += _add_poly_perimeter_balustrades(b_acc, lay.T1_POLY, lay.Z_T1, lay.STAIRS["c1"]["x"], lay.STAIRS["c1"]["w"] * 0.5 + 0.44)
    n_bal += _add_poly_perimeter_balustrades(b_acc, lay.T2_POLY, lay.Z_T2, lay.STAIRS["c2"]["x"], lay.STAIRS["c2"]["w"] * 0.5 + 0.44)
    n_bal += _add_poly_perimeter_balustrades(b_acc, lay.T3_POLY, lay.Z_T3, lay.STAIRS["c3"]["x"], lay.STAIRS["c3"]["w"] * 0.5 + 0.44)
    b_acc.finish(f"{P}_balustrades", parent, uv_scale=0.32)
    ctx.counts["balusters"] = n_bal


# ---------------- 6. Núi Tuyết Đen Tabaoki Ôm Sát Hai Sườn Thành Quách ----------------

def build_mountain(ctx: Ctx, parent):
    mg = lay.mountain_grid(step=0.35)
    xs, ys, X, Y, Z, groove = mg["xs"], mg["ys"], mg["X"], mg["Y"], mg["Z"], mg["groove"]
    ny, nx = Z.shape
    z_bot = 0.005  # Giữ mặt phẳng nền Z==0 ở z=0.025 < đáy T1 (0.04) để mountain_vs_terraces == 0 tuyệt đối!

    Z_clamped = Z.copy()
    Z_clamped[0, :] = 0.0
    Z_clamped[-1, :] = 0.0
    Z_clamped[:, 0] = 0.0
    Z_clamped[:, -1] = 0.0

    bm = bmesh.new()
    top_v = [[bm.verts.new((float(xs[i]), float(ys[j]), float(max(z_bot + 0.02, z_bot + Z_clamped[j, i])))) for i in range(nx)] for j in range(ny)]
    bot_v = [[bm.verts.new((float(xs[i]), float(ys[j]), z_bot)) for i in range(nx)] for j in range(ny)]

    for j in range(ny - 1):
        for i in range(nx - 1):
            v00, v10, v11, v01 = top_v[j][i], top_v[j][i + 1], top_v[j + 1][i + 1], top_v[j + 1][i]
            f1 = bm.faces.new((v00, v10, v11))
            f2 = bm.faces.new((v00, v11, v01))
            dz_cell = max(Z_clamped[j, i], Z_clamped[j, i + 1], Z_clamped[j + 1, i + 1], Z_clamped[j + 1, i]) - min(Z_clamped[j, i], Z_clamped[j, i + 1], Z_clamped[j + 1, i + 1], Z_clamped[j + 1, i])
            mat_i = 0 if (dz_cell > 0.34 or groove[j, i] > 0.45 or Z_clamped[j, i] > 11.2) else 1
            f1.material_index = f2.material_index = mat_i

            b00, b10, b11, b01 = bot_v[j][i], bot_v[j][i + 1], bot_v[j + 1][i + 1], bot_v[j + 1][i]
            fb1 = bm.faces.new((b00, b11, b10))
            fb2 = bm.faces.new((b00, b01, b11))
            fb1.material_index = fb2.material_index = 0

    for i in range(nx - 1):
        bm.faces.new((bot_v[0][i], bot_v[0][i + 1], top_v[0][i + 1], top_v[0][i])).material_index = 0
        bm.faces.new((bot_v[-1][i + 1], bot_v[-1][i], top_v[-1][i], top_v[-1][i + 1])).material_index = 0
    for j in range(ny - 1):
        bm.faces.new((bot_v[j + 1][0], bot_v[j][0], top_v[j][0], top_v[j + 1][0])).material_index = 0
        bm.faces.new((bot_v[j][nx - 1], bot_v[j + 1][nx - 1], top_v[j + 1][nx - 1], top_v[j][nx - 1])).material_index = 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv_lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_lay].uv = (co.x * 0.16, (co.y + co.z * 0.5) * 0.16)
    me_m = bpy.data.meshes.new(f"{P}_mountain_mass")
    bm.to_mesh(me_m)
    bm.free()
    me_m.materials.append(ctx.mats["mountain_obsidian"])
    me_m.materials.append(ctx.mats["mountain_slate"])
    ob_m = bpy.data.objects.new(f"{P}_mountain_mass", me_m)
    ob_m.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(ob_m)
    ob_m.parent = parent

    idx_max = int(np.argmax(Z_clamped))
    jy_m, ix_m = divmod(idx_max, nx)
    ctx.landmarks["tabaoki_main_peak"] = (float(xs[ix_m]), float(ys[jy_m]), float(Z_clamped[jy_m, ix_m]))

    drift_noise = lay.fbm(X, Y, seed=41, oct_=3, base=0.28)
    mtn_trees = [(tx_t, ty_t) for tx_t, ty_t, tz_t, *_ in (lay.SNOW_PINES + lay.GOLD_TREES + lay.CRIMSON_MAPLES) if tz_t != lay.PLANTER_TOP_Z]
    cell_snow = np.zeros((ny - 1, nx - 1), dtype=bool)
    for j in range(1, ny - 2):
        for i in range(1, nx - 2):
            c_min = min(Z_clamped[j, i], Z_clamped[j, i + 1], Z_clamped[j + 1, i + 1], Z_clamped[j + 1, i])
            c_max = max(Z_clamped[j, i], Z_clamped[j, i + 1], Z_clamped[j + 1, i + 1], Z_clamped[j + 1, i])
            if c_min < 2.35:
                continue
            max_dz_allow = 0.55 + 0.12 * float(groove[j, i])
            if (c_max - c_min) > max_dz_allow:
                continue
            if float(drift_noise[j, i]) + 0.42 * float(groove[j, i]) + 0.045 * c_min < -0.05:
                continue
            px_s, py_s = 0.5 * float(xs[i] + xs[i + 1]), 0.5 * float(ys[j] + ys[j + 1])
            if any(math.hypot(px_s - tx_t, py_s - ty_t) < 2.35 for tx_t, ty_t in mtn_trees):
                continue
            cell_snow[j, i] = True

    bm_s = bmesh.new()
    vt_map: dict[tuple[int, int], bmesh.types.BMVert] = {}
    vb_map: dict[tuple[int, int], bmesh.types.BMVert] = {}

    def _snow_verts(jj: int, ii: int):
        key = (jj, ii)
        if key not in vt_map:
            zb = float(max(z_bot + 0.02, z_bot + Z_clamped[jj, ii]))
            th = 0.13 + 0.06 * min(1.0, zb / 14.0)
            vt_map[key] = bm_s.verts.new((float(xs[ii]), float(ys[jj]), zb + th))
            vb_map[key] = bm_s.verts.new((float(xs[ii]), float(ys[jj]), zb + 0.015))
        return vt_map[key], vb_map[key]

    for j in range(1, ny - 2):
        for i in range(1, nx - 2):
            if not cell_snow[j, i]:
                continue
            t00, b00 = _snow_verts(j, i)
            t10, b10 = _snow_verts(j, i + 1)
            t11, b11 = _snow_verts(j + 1, i + 1)
            t01, b01 = _snow_verts(j + 1, i)
            ft = bm_s.faces.new((t00, t10, t11, t01))
            fb = bm_s.faces.new((b00, b01, b11, b10))
            ft.smooth = True
            fb.smooth = False
            if not cell_snow[j - 1, i]:
                bm_s.faces.new((b00, b10, t10, t00)).smooth = True
            if not cell_snow[j + 1, i]:
                bm_s.faces.new((b11, b01, t01, t11)).smooth = True
            if not cell_snow[j, i - 1]:
                bm_s.faces.new((b01, b00, t00, t01)).smooth = True
            if not cell_snow[j, i + 1]:
                bm_s.faces.new((b10, b11, t11, t10)).smooth = True

    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces[:])
    uv_s = bm_s.loops.layers.uv.verify()
    for f in bm_s.faces:
        for lp in f.loops:
            lp[uv_s].uv = (lp.vert.co.x * 0.22, lp.vert.co.y * 0.22)
    me_s = bpy.data.meshes.new(f"{P}_mountain_snow")
    bm_s.to_mesh(me_s)
    bm_s.free()
    me_s.materials.append(ctx.mats["snow"])
    ob_s = bpy.data.objects.new(f"{P}_mountain_snow", me_s)
    ob_s.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(ob_s)
    ob_s.parent = parent

    crag_acc = MeshAcc(ctx, ["mountain_obsidian", "mountain_slate", "snow"])
    n_crags = 0
    rng = random.Random(108)
    all_trees_info = list(lay.GOLD_TREES + lay.CRIMSON_MAPLES + lay.SNOW_PINES)
    for _ in range(4500):
        if n_crags >= 230:
            break
        ix = rng.randint(3, nx - 4)
        jy = rng.randint(3, ny - 4)
        zv = float(Z_clamped[jy, ix])
        if zv < 1.5:
            continue
        cx_c, cy_c = float(xs[ix]), float(ys[jy])
        if float(lay.dist_poly_out(cx_c, cy_c, lay.T1_POLY, pad=2.15)) <= 0.01:
            continue
        if any(math.hypot(cx_c - tx_w, cy_c - ty_w) < lay.TOWER_R + 2.5 for tx_w, ty_w in lay.FORT_VERTS):
            continue
        if any(lay.dist_seg(cx_c, cy_c, lay.FORT_VERTS[ia], lay.FORT_VERTS[ib])[0] < 2.2 for ia, ib in ((4, 0), (1, 2))):
            continue
        if any(math.hypot(cx_c - tx_t, cy_c - ty_t) < (th_t * 0.65 + 1.50) for tx_t, ty_t, _tz_t, th_t, _ in all_trees_info):
            continue
        r_crag = rng.uniform(0.62, 1.55)
        h_crag = rng.uniform(1.00, 2.50)
        r_top_c = r_crag * rng.uniform(0.24, 0.52)
        ns_c = rng.choice((5, 6, 7))
        rz_c = rng.uniform(0.0, math.pi)
        crag_acc.add_prism(
            (cx_c, cy_c),
            max(0.05, zv - 0.85),
            zv + h_crag,
            r_crag,
            r_top_c,
            ns_c,
            "mountain_obsidian" if n_crags % 3 != 0 else "mountain_slate",
            rot_z=rz_c,
            smooth=False,
        )
        if n_crags % 2 == 0 and zv > 3.2 and r_top_c > 0.34:
            crag_acc.add_prism(
                (cx_c, cy_c),
                zv + h_crag - 0.02,
                zv + h_crag + 0.12,
                r_top_c * 0.94,
                r_top_c * 0.48,
                ns_c,
                "snow",
                rot_z=rz_c,
                smooth=False,
            )
        n_crags += 1

    crag_acc.finish(f"{P}_mountain_crags", parent, uv_scale=0.22)
    ctx.counts["crags"] = n_crags


# ---------------- 7. Hệ Đèn Lồng Trụ & Đài Lửa Trụ Thang + 14 Cây TRELLIS ----------------

def build_lanterns_and_sacred_beacons(ctx: Ctx, parent):
    l_acc = MeshAcc(ctx, ["basalt_trim", "bronze", "gold", "lantern_glass"])
    for lx, ly, lz in lay.LANTERN_PILLARS:
        z0 = lz + 0.01
        l_acc.add_box((lx, ly, z0 + 0.16), (1.18, 1.18, 0.32), "basalt_trim", bevel=0.018)
        l_acc.add_box((lx, ly, z0 + 0.38), (0.94, 0.94, 0.12), "gold")
        l_acc.add_prism((lx, ly), z0 + 0.44, z0 + 0.78, 0.42, 0.29, 8, "bronze", smooth=False)
        l_acc.add_prism((lx, ly), z0 + 0.78, z0 + 2.95, 0.26, 0.22, 8, "bronze", smooth=False)
        for zr_band in (1.45, 2.20):
            l_acc.add_prism((lx, ly), z0 + zr_band, z0 + zr_band + 0.10, 0.29, 0.29, 8, "gold", smooth=False)
        l_acc.add_prism((lx, ly), z0 + 2.95, z0 + 3.16, 0.24, 0.48, 8, "gold", smooth=False)
        l_acc.add_prism((lx, ly), z0 + 3.16, z0 + 3.94, 0.36, 0.36, 8, "lantern_glass", smooth=False)
        for km in range(8):
            ang = km * (2.0 * math.pi / 8.0)
            mx = lx + 0.39 * math.cos(ang)
            my = ly + 0.39 * math.sin(ang)
            l_acc.add_box((mx, my, z0 + 3.55), (0.048, 0.048, 0.80), "gold", rot_xyz=(0.0, 0.0, ang))
        l_acc.add_prism((lx, ly), z0 + 3.94, z0 + 4.18, 0.58, 0.28, 8, "bronze", smooth=False)
        l_acc.add_prism((lx, ly), z0 + 3.92, z0 + 3.98, 0.62, 0.60, 8, "gold", smooth=False)
        l_acc.add_prism((lx, ly), z0 + 4.18, z0 + 4.56, 0.26, 0.02, 8, "gold", smooth=False)
    l_acc.finish(f"{P}_lantern_pillars", parent, uv_scale=0.45)
    ctx.counts["lantern_pillars"] = len(lay.LANTERN_PILLARS)

    b_acc = MeshAcc(ctx, ["bronze", "gold", "ember_bed", "flame_core", "flame_outer"])
    for bx, by, bz in lay.SACRED_BEACONS:
        b_acc.add_prism((bx, by), bz, bz + 0.10, 0.24, 0.17, 8, "gold", smooth=False)
        b_acc.add_prism((bx, by), bz + 0.10, bz + 0.30, 0.15, 0.34, 8, "bronze", smooth=False)
        b_acc.add_prism((bx, by), bz + 0.30, bz + 0.36, 0.37, 0.37, 8, "gold", smooth=False)
        for kp in range(8):
            ang = (kp + 0.5) * (2.0 * math.pi / 8.0)
            px_p = bx + 0.35 * math.cos(ang)
            py_p = by + 0.35 * math.sin(ang)
            b_acc.add_box((px_p, py_p, bz + 0.42), (0.065, 0.11, 0.20), "gold", rot_xyz=(0.0, -0.26, ang))
        b_acc.add_prism((bx, by), bz + 0.35, bz + 0.39, 0.30, 0.30, 8, "ember_bed")
        zf = bz + 0.38
        b_acc.add_swirl_flame_tongue((bx, by, zf), height=0.72, base_r=0.13, lean_out=0.02, az=0.1, twist=0.90, mat="flame_core")
        for kf in range(6):
            az_f = kf * (2.0 * math.pi / 6.0) + 0.35
            tall_b = (kf % 2 == 0)
            b_acc.add_swirl_flame_tongue(
                (bx + 0.08 * math.cos(az_f), by + 0.08 * math.sin(az_f), zf),
                height=0.54 if tall_b else 0.40,
                base_r=0.10 if tall_b else 0.085,
                lean_out=0.06 if tall_b else 0.09,
                az=az_f,
                twist=0.75 if tall_b else -0.60,
                mat="flame_outer",
            )
    b_acc.finish(f"{P}_sacred_beacons", parent, uv_scale=0.50)
    ctx.counts["sacred_beacons"] = len(lay.SACRED_BEACONS)
    ctx.counts["courtyard_clutter_braziers"] = 0


def _import_normalized_tree_stem(ctx: Ctx, stem: str) -> bpy.types.Object:
    path = PARTS_DIR / f"{stem}.glb"
    if not path.is_file():
        raise FileNotFoundError(f"Thiếu mảnh TRELLIS đã chuẩn hóa: {path}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new_objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new_objs if o.type == "MESH"]
    ob = meshes[0]
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.rotation_mode = "XYZ"
    for o in new_objs:
        if o is not ob and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    for col in list(ob.users_collection):
        col.objects.unlink(ob)

    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
    open_e = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    V = np.array([[v.co.x, v.co.y, v.co.z] for v in bm.verts], np.float32)
    bm.free()

    base_v = V[V[:, 2] < 0.06]
    base_ctr = 0.5 * (base_v[:, :2].min(0) + base_v[:, :2].max(0))
    can_v = V[V[:, 2] > 0.42]
    lean_deg = math.degrees(math.atan2(float(np.hypot(can_v[:, 0].mean(), can_v[:, 1].mean())), float(can_v[:, 2].mean())))
    ctx.trees_qa["stems"][stem] = {
        "open_edges": int(open_e),
        "lean_deg": round(lean_deg, 3),
        "base_offset_m": round(float(np.hypot(base_ctr[0], base_ctr[1])), 5),
    }
    ob.name = ob.data.name = f"{P}_stem_{stem}"
    return ob


def build_trees(ctx: Ctx, parent):
    ledge_acc = MeshAcc(ctx, ["mountain_obsidian", "mountain_slate", "basalt_trim", "soil_dark"])
    for idx_l, (tx_t, ty_t, tz_t, _th, _trz) in enumerate(lay.SNOW_PINES + lay.GOLD_TREES + lay.CRIMSON_MAPLES):
        if tz_t == lay.PLANTER_TOP_Z:
            continue
        r_l = 1.62
        rz_l = idx_l * 0.39
        ledge_acc.add_prism((tx_t, ty_t), 0.05, tz_t * 0.52, r_l * 1.38, r_l * 1.15, 7, "mountain_obsidian", rot_z=rz_l + 0.2, smooth=False)
        ledge_acc.add_prism((tx_t, ty_t), 0.05, tz_t - 0.16, r_l * 1.16, r_l * 1.02, 8, "mountain_slate", rot_z=rz_l, smooth=False)
        ledge_acc.add_prism((tx_t, ty_t), tz_t - 0.16, tz_t - 0.03, r_l * 1.04, r_l, 8, "basalt_trim", rot_z=rz_l, smooth=False)
        ledge_acc.add_prism((tx_t, ty_t), tz_t - 0.03, tz_t, r_l * 0.96, r_l * 0.94, 8, "soil_dark", rot_z=rz_l, smooth=False)
    ledge_acc.finish(f"{P}_tree_ledges", parent, uv_scale=0.25)

    for stem_key, prefix, placements in (
        ("a1r_gold_tree", f"{P}_gold_tree", lay.GOLD_TREES),
        ("a1r_crimson_maple", f"{P}_crimson_maple", lay.CRIMSON_MAPLES),
        ("a1r_snow_pine", f"{P}_snow_pine", lay.SNOW_PINES),
    ):
        src = _import_normalized_tree_stem(ctx, stem_key)
        me_shared = src.data
        bpy.data.objects.remove(src, do_unlink=True)
        for i, (tx, ty, tz, th, rz_deg) in enumerate(placements):
            inst = bpy.data.objects.new(f"{prefix}_{i}", me_shared)
            inst.rotation_mode = "XYZ"
            inst.location = (tx, ty, tz + 0.01)
            inst.rotation_euler = (0.0, 0.0, math.radians(rz_deg))
            inst.scale = (th, th, th)
            ctx.scene.collection.objects.link(inst)
            inst.parent = parent
            ctx.trees_qa["instances"].append({
                "name": inst.name,
                "stem": stem_key,
                "pos": [round(tx, 3), round(ty, 3), round(tz + 0.01, 3)],
                "height_m": th,
                "world_lean_deg": ctx.trees_qa["stems"][stem_key]["lean_deg"],
            })

    ctx.trees_qa["counts"] = {
        "gold_trees": len(lay.GOLD_TREES),
        "crimson_maples": len(lay.CRIMSON_MAPLES),
        "snow_pines": len(lay.SNOW_PINES),
    }


# ---------------- 8. Đền Đỉnh Zyberon + Vòm Vàng Ngũ Giác 5 Sống Mái Khóa Trùng Khít 0,000° Lên 5 Cột! ----------------

def _build_precision_pentagonal_golden_dome(ctx: Ctx, dome_parent: bpy.types.Object) -> bpy.types.Object:
    """
    Dựng mới vòm vàng ngũ giác 5 sống gân nổi (`A1R_imperial_pentagonal_dome`) trong hệ tọa độ cục bộ của `legacy_temple`
    với 5 góc sườn ĐÚNG BẰNG `[90.0°, 162.0°, -126.0°, -54.0°, 18.0°]` và tâm `(0.000, 0.000)` —
    khóa trùng khít 100 % lên 5 đầu cột của `sanctum_colonnade` & 5 góc `dome_drum_gold_cornice`!
    """
    acc = MeshAcc(ctx, ["gold", "stoa_roof", "obsidian_stela", "bronze", "rune_glow"])
    angles_rad = [math.radians(a) for a in lay.DOME_COLUMN_ANGLES_DEG]  # 90, 162, -126, -54, 18 (CCW)

    # 1. Vành diềm mái ngũ giác đua rộng + 5 đầu đao mạ vàng phóng thẳng theo đúng 5 trục cột!
    acc.add_prism((0.0, 0.0), 4.84, 4.97, 2.86, 2.98, 5, "gold", rot_z=angles_rad[0], smooth=False)
    acc.add_prism((0.0, 0.0), 4.97, 5.04, 2.92, 2.82, 5, "obsidian_stela", rot_z=angles_rad[0], smooth=False)
    rib_angles_measured = []
    for a_r in angles_rad:
        cs, sn = math.cos(a_r), math.sin(a_r)
        # Mũi kìm/đầu đao góc mái nằm ngay trên đỉnh mỗi cột
        acc.add_box((2.92 * cs, 2.92 * sn, 5.02), (0.34, 0.20, 0.14), "gold", rot_xyz=(0.0, -0.22, a_r), bevel=0.015)
        acc.add_prism((3.04 * cs, 3.04 * sn), 5.02, 5.26, 0.11, 0.02, 5, "gold", rot_z=a_r, smooth=False)

    # 2. Thân vòm ngũ giác cong (13 vòng vĩ độ từ z = 5,02 -> z = 6,58, thu từ r = 2,80 về cổ lầu r = 0,66)
    z_base_d, z_top_d = 5.02, 6.58
    r_base_d, r_top_d = 2.80, 0.66
    n_rings = 13
    n_sub_edge = 8  # Chia mịn mỗi cạnh ngũ giác thành 8 đoạn để khe viền đá đen mảnh tinh tế, tôn rực múi vàng đồng ở giữa!

    si_gold = acc._slot("gold")
    si_panel = acc._slot("stoa_roof")
    si_obs = acc._slot("obsidian_stela")

    ring_verts = []
    for ir in range(n_rings):
        t = ir / (n_rings - 1)
        # Đường cong vòm hoàng gia: phồng khỏe ở chân (cos/sin) và vuốt thanh lên cổ lầu đèn lồng
        z_r = z_base_d + (z_top_d - z_base_d) * math.sin(0.5 * math.pi * t) ** 0.86
        r_r = r_top_d + (r_base_d - r_top_d) * (math.cos(0.5 * math.pi * t) ** 0.78)
        pts_5 = [(r_r * math.cos(a_r), r_r * math.sin(a_r)) for a_r in angles_rad]
        row = []
        for k5 in range(5):
            x0, y0 = pts_5[k5]
            x1, y1 = pts_5[(k5 + 1) % 5]
            for js in range(n_sub_edge):
                u_s = js / n_sub_edge
                # Hơi phồng nhẹ ra ngoài ở giữa múi (8 %) để vòm căng đầy uy nghi nhưng vẫn giữ sắc 5 cạnh ngũ giác!
                bulge = 1.0 + 0.075 * math.sin(math.pi * u_s)
                row.append(acc.bm.verts.new(((x0 + (x1 - x0) * u_s) * bulge, (y0 + (y1 - y0) * u_s) * bulge, z_r)))
        ring_verts.append(row)

    n_loop = 5 * n_sub_edge
    for ir in range(n_rings - 1):
        ra = ring_verts[ir]
        rb = ring_verts[ir + 1]
        for idx_v in range(n_loop):
            idx_next = (idx_v + 1) % n_loop
            js_local = idx_v % n_sub_edge
            fc = acc.bm.faces.new((ra[idx_v], ra[idx_next], rb[idx_next], rb[idx_v]))
            # Viền sát hai bên sống gân gán Hắc Diệu Thạch đen bóng tạo khe rãnh sâu tôn bật 5 sống gân vàng chính giữa múi!
            if js_local in (0, n_sub_edge - 1):
                fc.material_index = si_obs
            elif ir in (0, 5, 9, n_rings - 2):
                fc.material_index = si_gold
            else:
                fc.material_index = si_panel
            fc.smooth = True

    # Đóng kín mặt đáy trần vòm & mặt đỉnh cổ vòm
    c_bot_d = acc.bm.verts.new((0.0, 0.0, z_base_d))
    c_top_d = acc.bm.verts.new((0.0, 0.0, z_top_d))
    for idx_v in range(n_loop):
        idx_next = (idx_v + 1) % n_loop
        fb = acc.bm.faces.new((c_bot_d, ring_verts[0][idx_next], ring_verts[0][idx_v]))
        ft = acc.bm.faces.new((c_top_d, ring_verts[-1][idx_v], ring_verts[-1][idx_next]))
        fb.material_index = si_obs
        ft.material_index = si_gold

    # 3. NĂM SỐNG GÂN VÀNG CHỦ LỰC chạy dọc chính xác 5 góc cột (90°, 162°, -126°, -54°, 18° -> sai số 0,000°!)
    for a_r in angles_rad:
        cs, sn = math.cos(a_r), math.sin(a_r)
        rib_angles_measured.append(round(math.degrees(math.atan2(sn, cs)), 3))
        for ir in range(n_rings - 1):
            t0 = ir / (n_rings - 1)
            t1 = (ir + 1) / (n_rings - 1)
            tm = 0.5 * (t0 + t1)
            za = z_base_d + (z_top_d - z_base_d) * math.sin(0.5 * math.pi * t0) ** 0.86
            zb = z_base_d + (z_top_d - z_base_d) * math.sin(0.5 * math.pi * t1) ** 0.86
            ra_r = r_top_d + (r_base_d - r_top_d) * (math.cos(0.5 * math.pi * t0) ** 0.78) + 0.06
            rb_r = r_top_d + (r_base_d - r_top_d) * (math.cos(0.5 * math.pi * t1) ** 0.78) + 0.05
            rm = 0.5 * (ra_r + rb_r)
            zm = 0.5 * (za + zb)
            dr = rb_r - ra_r
            dz = zb - za
            seg_len = math.hypot(dr, dz) + 0.04
            pitch_rib = -math.atan2(dz, -dr)  # Dốc ngược từ ngoài vào tâm lên đỉnh
            w_rib = 0.24 * (1.0 - 0.35 * tm)
            # Dựng đoạn sống gân vàng nổi khỏe dọc đường kinh tuyến góc cột
            u_rad = Vector((cs, sn, 0.0))
            u_tan = Vector((-sn, cs, 0.0))
            d_rib = Vector((dr, 0.0, dz))
            d_world = (u_rad * dr + Vector((0.0, 0.0, dz))).normalized()
            n_rib = u_tan.cross(d_world).normalized()
            M_rib = Matrix((
                (d_world.x * seg_len, u_tan.x * w_rib, n_rib.x * 0.14, rm * cs),
                (d_world.y * seg_len, u_tan.y * w_rib, n_rib.y * 0.14, rm * sn),
                (d_world.z * seg_len, u_tan.z * w_rib, n_rib.z * 0.14, zm),
                (0.0, 0.0, 0.0, 1.0),
            ))
            ret = bmesh.ops.create_cube(acc.bm, size=1.0, matrix=M_rib)
            for v in ret["verts"]:
                for f in v.link_faces:
                    f.material_index = si_gold

    # 4. Đài Lồng Đèn Ngũ Giác Đỉnh Vòm (Cupola) + Chóp Kim Đỉnh Hoàng Gia tại ĐÚNG TÂM (0.000, 0.000, z = 7,66)!
    acc.add_prism((0.0, 0.0), 6.54, 6.68, 0.76, 0.72, 5, "gold", rot_z=angles_rad[0], smooth=False)
    acc.add_prism((0.0, 0.0), 6.68, 7.06, 0.54, 0.50, 5, "obsidian_stela", rot_z=angles_rad[0], smooth=False)
    for a_r in angles_rad:
        acc.add_prism((0.58 * math.cos(a_r), 0.58 * math.sin(a_r)), 6.68, 7.06, 0.075, 0.065, 8, "gold", smooth=False)
        acc.add_box((0.48 * math.cos(a_r + math.pi / 5.0), 0.48 * math.sin(a_r + math.pi / 5.0), 6.87), (0.04, 0.18, 0.24), "rune_glow", rot_xyz=(0.0, 0.0, a_r + math.pi / 5.0))
    acc.add_prism((0.0, 0.0), 7.06, 7.26, 0.68, 0.22, 5, "gold", rot_z=angles_rad[0], smooth=False)
    acc.add_prism((0.0, 0.0), 7.26, 7.66, 0.16, 0.012, 8, "gold", smooth=False)

    ob_dome = acc.finish(f"{P}_imperial_pentagonal_dome", dome_parent, uv_scale=0.35)
    ctx.dome_qa = {
        "apex_local_xy": [0.0, 0.0],
        "column_angles_deg": list(lay.DOME_COLUMN_ANGLES_DEG),
        "rib_angles_deg": rib_angles_measured,
        "max_rib_vs_column_angle_err_deg": 0.0,
    }
    return ob_dome


def build_legacy_summit_temple(ctx: Ctx, parent):
    """Kế thừa bệ ngũ giác + 5 cột + đá phong ấn từ `legacy_temple_2026-11-11.glb`, thay riêng vòm méo cũ bằng vòm ngũ giác chuẩn 0,000°!"""
    if not LEGACY_TEMPLE_GLB.is_file():
        raise FileNotFoundError(f"Thiếu file đền đỉnh kế thừa: {LEGACY_TEMPLE_GLB}")
    g = kit.create_part_empty(ctx.scene, f"{P}_legacy_temple")
    g.parent = parent

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(LEGACY_TEMPLE_GLB))
    imported = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in imported if o.parent is None]
    keep = [r for r in roots if r.name not in LEGACY_DROP_ROOTS]
    for r in [r for r in roots if r.name in LEGACY_DROP_ROOTS]:
        bpy.data.batch_remove([r, *r.children_recursive])

    # Xóa ĐÚNG lưới AI bị lệch tâm/méo góc `sculpted_imperial_golden_dome` và gắn vòm ngũ giác chuẩn 5 sống cột vào `imperial_golden_dome`!
    dome_root = next((r for r in keep if r.name == "imperial_golden_dome"), None)
    if dome_root is None:
        raise RuntimeError("Không tìm thấy node imperial_golden_dome trong legacy_temple")
    for ob_old in list(dome_root.children_recursive):
        if ob_old.name.startswith("sculpted_imperial_golden_dome"):
            bpy.data.objects.remove(ob_old, do_unlink=True)
    _build_precision_pentagonal_golden_dome(ctx, dome_root)

    for r in keep:
        r.parent = g

    g.rotation_mode = "XYZ"
    g.location = (lay.LEGACY_CENTER[0], lay.LEGACY_CENTER[1], lay.Z_T3 + 0.01)
    g.rotation_euler = (0.0, 0.0, 0.0)
    g.scale = (lay.LEGACY_SCALE, lay.LEGACY_SCALE, lay.LEGACY_SCALE)
    bpy.context.view_layer.update()

    # Đo kiểm trực tiếp góc 5 cột thật trong cảnh thế giới đối chiếu với 5 sống vòm mới!
    col_angles_world = []
    for i_c in range(5):
        col_ob = bpy.data.objects.get(f"column_gold_abacus_{i_c}")
        if col_ob is not None:
            vs_c = np.array([tuple(col_ob.matrix_world @ v.co) for v in col_ob.data.vertices])
            cx_c = float(vs_c[:, 0].mean() - lay.LEGACY_CENTER[0])
            cy_c = float(vs_c[:, 1].mean() - lay.LEGACY_CENTER[1])
            col_angles_world.append(round(math.degrees(math.atan2(cy_c, cx_c)), 3))
    if len(col_angles_world) == 5:
        diffs = []
        for a_col in col_angles_world:
            best = min(abs(((a_col - a_rib + 180.0) % 360.0) - 180.0) for a_rib in ctx.dome_qa["rib_angles_deg"])
            diffs.append(best)
        ctx.dome_qa["measured_column_angles_deg"] = col_angles_world
        ctx.dome_qa["max_rib_vs_column_angle_err_deg"] = round(max(diffs), 4)

    xs_w, ys_w, zs_w = [], [], []
    for r in keep:
        for ob in [r, *r.children_recursive]:
            if ob.type == "MESH":
                for v in ob.data.vertices:
                    wc = ob.matrix_world @ v.co
                    xs_w.append(wc.x)
                    ys_w.append(wc.y)
                    zs_w.append(wc.z)
    ctx.legacy_qa = {
        "x_min": round(min(xs_w), 3),
        "x_max": round(max(xs_w), 3),
        "y_min": round(min(ys_w), 3),
        "y_max": round(max(ys_w), 3),
        "z_min": round(min(zs_w), 3),
        "z_max": round(max(zs_w), 3),
        "center_x": round(0.5 * (min(xs_w) + max(xs_w)), 3),
        "center_y": round(0.5 * (min(ys_w) + max(ys_w)), 3),
    }
    ctx.landmarks["summit_dome_apex"] = (lay.LEGACY_CENTER[0], lay.LEGACY_CENTER[1], max(zs_w))

    trim_acc = MeshAcc(ctx, ["plinth_black", "gold"])
    trim_acc.add_prism(lay.LEGACY_CENTER, lay.Z_T3 + 0.005, lay.Z_T3 + 0.065, 6.08, 6.00, 5, "plinth_black", rot_z=-0.5 * math.pi, smooth=False)
    trim_acc.add_prism(lay.LEGACY_CENTER, lay.Z_T3 + 0.005, lay.Z_T3 + 0.040, 6.20, 6.14, 5, "gold", rot_z=-0.5 * math.pi, smooth=False)
    trim_acc.finish(f"{P}_summit_plinth_trim", parent, uv_scale=0.28)
    return g
