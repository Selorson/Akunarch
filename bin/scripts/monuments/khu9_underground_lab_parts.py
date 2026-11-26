r"""
Bộ hàm dựng Tổ Hợp Phòng Thí Nghiệm Ngầm Khu 9 (E8-B `khu9-underground-lab`) — Bản v2 (CMP Vòng 1):
dùng chung cho BẢN THẬT (`monuments/assemble_khu9_underground_lab.py`) và
BẢN CƠ KHÍ (`clockwork/khu9_underground_lab_mechanism_parts.py`).

Cập nhật chuẩn CMP Vòng 1 (#91) & Ground truth 1:1:
  - Xoay toàn bộ bố cục phòng cắt lớp `+90°` ngược chiều kim đồng hồ quanh trục `Z` để mở toang 2 mặt cắt tiền cảnh
    hướng thẳng về camera `(+6.8, -7.6, +4.4)`:
      + Hai bức tường cao 5,0 m chữ `L` nằm ở **hậu-trái (`-X`)** và **hậu-phải (`+Y`)**, gặp nhau ở đỉnh trên `(-X, +Y)`.
      + Hai khe ống mặt cắt thấp + bệ gờ cắt lớp mở thoáng hoàn toàn ở **tiền-trái (`-Y`)** và **tiền-phải (`+X`)**,
        phơi lộ rõ hai đường ống thép/đồng song song ở cả 2 mặt cắt.
      + **Bàn điều khiển Laser `E8-C`** (`klp.build_laser_console` v2) tựa lưng vào tường **hậu-trái (`-X`)**, quay mặt
        chính diện ra giữa phòng và camera.
      + **Găng giáp khổng lồ (`UL_armor_gauntlet_0` + khung ống bạc `UL_gauntlet_cradle`)** phóng lớn `~1,5×` đặt giữa phòng,
        cổ tay hướng về cầu thang sau, 4 ngón tay vươn về **tiền-trái**, lõi tròn vàng trên mu bàn tay phát sáng nối tia
        thẳng đứng lên đầu phát trần `UL_overhead_emitter` + 4 màn hologram chẩn đoán trong mờ (`Real`).
      + **Sàn lửng + Cầu thang 8 bậc + Cửa hầm tròn (`UL_vault_door`) + Bàn thí nghiệm phải (`~1,6×`) + Bình chuông lửa
        (`UL_flame_bell_jar_0` `~1,6×`)** xếp dọc tường **hậu-phải (`+Y`)** lộ diện 100% trước ống kính; vỏ chuông thủy tinh
        trong suốt quang học (`alphaMode = "BLEND"`) để lộ ngọn lửa cam rực sáng (`emissiveStrength <= 0.80`).
      + **2 dầm chữ `I` lớn chạy song song từ tường hậu-phải (`+Y`) ra tiền-trái (`-Y`)** (`Real`: thép nâu gỉ + cáp đen &
        ống thông gió vuông sát mép tường trên; `Mech`: dầm thép bạc sáng `silver steel` kèm thanh răng & bánh răng đồng).
      + Nâng sáng sàn lưới thép `grating` (`Real`: xám bạc `sRGB ~ 0.34`) và hệ ống đồng đỏ bóng dưới 4 ô sàn hở (`Mech`).

Chống spoil nghiêm ngặt (L2, L4 & mục E8-B):
  - Găng tay giáp cơ khí đỏ-đen trên giá là đạo cụ concept vô danh, tuyệt đối KHÔNG gắn tên nhân vật.
  - Bình chuông kính có ngọn lửa cam giữ `emissiveStrength <= 0.80`; màn hình sóng thuần hình học `0` chữ đọc được (`<= 0.50`).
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
import khu9_futuristic_laser_lab_parts as klp  # noqa: E402 — import CHỈ-ĐỌC từ E8-C

PROJECT_DIR = Path(r"E:\Akunarch\projects\khu9-underground-lab")
REAL_PARTS_DIR = PROJECT_DIR / "parts"
CW_PARTS_DIR = PROJECT_DIR / "clockwork" / "parts"

# ---------------- Số đo kiến trúc chuẩn Wave 4 mục E8-B (đã xoay +90° mở mặt cắt tiền cảnh +X, -Y) ----------------
ROOM_X_MIN, ROOM_X_MAX = -5.50, 5.50     # Rộng 11,0 m (tường cao hậu-trái ở x ∈ [-5.50, -4.70])
ROOM_Y_MIN, ROOM_Y_MAX = -5.00, 5.00     # Sâu 10,0 m (tường cao hậu-phải ở y ∈ [+4.20, +5.00])
WALL_THICK = 0.80                        # Tường bê tông / thép tán đinh dày 0,80 m
WALL_TOP_Z = 5.00                        # Cao 5,00 m
FLOOR_Z = 1.00                           # Mặt sàn lưới thép / khung đồng z = 1,00 m
TRENCH_BOT_Z = 0.36                      # Đáy khoang ống ngầm
BEAM_Z = 4.38                            # Cao độ 2 dầm chữ I trần song song z = 4,38 m
MEZZ_Z = 1.88                            # Sàn gác lửng góc hậu (-X, +Y) z = 1,88 m

# Toạ độ đặt các cụm chính khớp 1:1 góc camera preview (+6.8, -7.6, +4.4) nhìn về (0, 0)
CONSOLE_ORIGIN = (-3.65, -1.25, FLOOR_Z)  # Bàn laser E8-C tựa lưng vào tường hậu-trái (-X), xoay yaw = +pi/2
CONSOLE_YAW = math.pi * 0.5
CRADLE_ORIGIN = (0.55, -1.15, FLOOR_Z)    # Giá găng giáp khổng lồ (~1,5×) ở đúng tâm ô sàn giữa
CRADLE_HINGE_PIVOT = (0.55, -1.15, 1.34)  # Tâm bản lề h_cradle nghiêng 15° (nhịp 20–28)
GAUNTLET_YAW = 0.06                       # Song song dầm trần & ô sàn, 4 ngón tay -Y_local vươn thẳng về tiền-trái!
EMITTER_XY = (0.58, -1.29)                # Đầu phát laser trần treo thẳng từ dầm x=+0.58 xuống tâm lõi vàng mu găng giáp
WORKBENCH_ORIGIN = (3.05, 3.45, FLOOR_Z)  # Bàn thí nghiệm phải (~1,6×: 3,30 × 1,24 × 1,10 m) dọc tường hậu-phải (+Y)
VAULT_DOOR_POS = (0.85, 4.18, 2.48)       # Cửa hầm tròn trên tường hậu-phải (+Y) quay mặt -Y thẳng về camera!


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    is_clockwork: bool = False


# ---------------- Texture đồ hoạ thuần tuý (0 chữ viết, luôn ghi mới chống cache cũ) ----------------

def _write_lab_texture_png(out_path: Path, mode: str) -> Path:
    """Sinh ảnh PNG RGBA sạch (0 chữ viết) để mọi material đều có `baseColorTexture` chuẩn glTF."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 256, 256
    arr = np.zeros((h, w, 4), dtype=np.float32)
    arr[:, :, 3] = 1.0

    xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]

    if mode == "steel_grate":
        # Sàn lưới thép xám bạc sáng rõ (`sRGB ~ 0.36`, mắt lưới sắt sắc nét không bị chìm đen)
        gx = (np.arange(w)[None, :] % 16)
        gy = (np.arange(h)[:, None] % 16)
        bar = (gx < 6) | (gy < 6)
        rib = (gx == 1) | (gx == 2) | (gy == 1) | (gy == 2)
        arr[:, :, 0] = np.where(bar, 0.30, 0.065)
        arr[:, :, 1] = np.where(bar, 0.33, 0.074)
        arr[:, :, 2] = np.where(bar, 0.36, 0.085)
        arr[:, :, 0] = np.where(rib, 0.50, arr[:, :, 0])
        arr[:, :, 1] = np.where(rib, 0.54, arr[:, :, 1])
        arr[:, :, 2] = np.where(rib, 0.58, arr[:, :, 2])
    elif mode == "optical_glass":
        # Kính chuông thủy tinh quang học trong vắt không vân ô gạch
        edge = np.minimum(np.minimum(xs, 1.0 - xs), np.minimum(ys, 1.0 - ys))
        rim = np.exp(-edge * 18.0)
        arr[:, :, 0] = 0.72 + 0.18 * rim
        arr[:, :, 1] = 0.88 + 0.10 * rim
        arr[:, :, 2] = 0.94 + 0.06 * rim
        arr[:, :, 3] = 1.0
    elif mode == "holo_diag":
        # Màn hình hologram xanh băng không viền thô quanh nôi găng (biểu đồ xung sóng đứng, 0 chữ)
        arr[:, :, 0] = 0.04
        arr[:, :, 1] = 0.34
        arr[:, :, 2] = 0.48
        arr[:, :, 3] = 1.0
        grid = ((np.arange(w)[None, :] % 32 == 0) | (np.arange(h)[:, None] % 32 == 0))
        env = 0.36 * np.exp(-((xs - 0.35) / 0.14) ** 2) + 0.28 * np.exp(-((xs - 0.68) / 0.16) ** 2) + 0.08
        pulse_h = env * (0.45 + 0.55 * np.abs(np.sin(xs * 44.0)))
        bars = (ys >= 0.16) & (ys <= 0.16 + pulse_h) & ((np.arange(w)[None, :] % 6) < 4)
        wave = np.abs(ys - (0.68 + 0.14 * np.sin(xs * 22.0) * np.cos(xs * 6.0))) < 0.022
        border = (xs < 0.025) | (xs > 0.975) | (ys < 0.035) | (ys > 0.965)
        hi = bars | wave | border
        arr[:, :, 0] = np.where(grid, 0.10, arr[:, :, 0])
        arr[:, :, 1] = np.where(grid, 0.55, arr[:, :, 1])
        arr[:, :, 2] = np.where(grid, 0.72, arr[:, :, 2])
        arr[:, :, 0] = np.where(hi, 0.42, arr[:, :, 0])
        arr[:, :, 1] = np.where(hi, 0.96, arr[:, :, 1])
        arr[:, :, 2] = np.where(hi, 1.00, arr[:, :, 2])
    elif mode == "crt_green":
        # Màn hình máy hiện sóng CRT xanh lục sáng rõ (lưới ô + sóng sin đôi, 0 chữ)
        arr[:, :, 0] = 0.02
        arr[:, :, 1] = 0.12
        arr[:, :, 2] = 0.05
        grid = ((np.arange(w)[None, :] % 32 == 0) | (np.arange(h)[:, None] % 32 == 0))
        trace = np.abs(ys - (0.52 + 0.28 * np.sin(xs * 25.13) * np.exp(-((xs - 0.5) / 0.44) ** 2))) < 0.032
        arr[:, :, 1] = np.where(grid, 0.28, arr[:, :, 1])
        arr[:, :, 0] = np.where(trace, 0.38, arr[:, :, 0])
        arr[:, :, 1] = np.where(trace, 1.00, arr[:, :, 1])
        arr[:, :, 2] = np.where(trace, 0.48, arr[:, :, 2])
    else:
        # Ngọn lửa cam vàng rực sáng trong bình chuông kính
        rad = np.sqrt(((xs - 0.5) / 0.38) ** 2 + ((ys - 0.44) / 0.48) ** 2)
        core = np.clip(1.0 - rad, 0.0, 1.0)
        arr[:, :, 0] = np.clip(0.92 + 0.08 * core, 0.0, 1.0)
        arr[:, :, 1] = np.clip(0.38 + 0.58 * (core ** 1.25), 0.0, 1.0)
        arr[:, :, 2] = np.clip(0.06 + 0.42 * (core ** 2.1), 0.0, 1.0)

    img_name = f"UL_tex_{mode}_v2"
    old = bpy.data.images.get(img_name)
    if old is not None:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(img_name, width=w, height=h, alpha=True)
    img.pixels.foreach_set(arr.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return out_path


def _make_textured_emissive_mat(
    name: str,
    png_path: Path,
    emit_rgb: tuple[float, float, float],
    emit_strength: float,
    roughness: float = 0.16,
    metallic: float = 0.0,
    alpha_scalar: float | None = None,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if alpha_scalar is not None:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    old_img = bpy.data.images.get(png_path.name)
    if old_img is not None:
        bpy.data.images.remove(old_img)
    tex.image = bpy.data.images.load(str(png_path), check_existing=False)

    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if alpha_scalar is not None and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = float(alpha_scalar)
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = min(0.80, float(emit_strength))

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_optical_glass_mat(
    name: str,
    png_path: Path,
    alpha: float = 0.15,
) -> bpy.types.Material:
    """Kính chuông thủy tinh quang học trong suốt thật sự (`alphaMode = "BLEND"`, 0 vân gạch, giữ nguyên khi nén JPEG)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    old_img = bpy.data.images.get(png_path.name)
    if old_img is not None:
        bpy.data.images.remove(old_img)
    tex.image = bpy.data.images.load(str(png_path), check_existing=False)

    bsdf.inputs["Metallic"].default_value = 0.02
    bsdf.inputs["Roughness"].default_value = 0.05
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.49
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.88
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = float(alpha)
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.45, 0.82, 0.96, 1.0)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.05

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_poly_emissive_mat(
    name: str,
    slug: str,
    base_rgb: tuple[float, float, float],
    emit_rgb: tuple[float, float, float],
    emit_strength: float,
    metallic: float = 0.10,
    rough_scale: float = 0.22,
) -> bpy.types.Material:
    mat = kit.build_polyhaven_gltf_material(
        name, slug, base_override_linear=base_rgb, metallic=metallic, rough_scale=rough_scale, contrast=0.85,
    )
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            if "Emission Color" in n.inputs:
                n.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
            if "Emission Strength" in n.inputs:
                n.inputs["Emission Strength"].default_value = min(0.50, float(emit_strength))
            break
    return mat


def build_materials(variant: str = "real") -> dict[str, bpy.types.Material]:
    """Bộ vật liệu PBR v2 có đầy đủ `baseColorTexture` và độ sáng cân chỉnh chuẩn studio cho E8-B."""
    ph = kit.build_polyhaven_gltf_material
    baked_dir = Path(getattr(kit, "BAKED_DIR", Path(r"E:\Akunarch\_archive\p_all\scratch\_ul_tex")))
    baked_dir.mkdir(parents=True, exist_ok=True)

    p_grate = _write_lab_texture_png(baked_dir / "ul_steel_grate_v2.png", "steel_grate")
    p_glass = _write_lab_texture_png(baked_dir / "ul_optical_glass_v2.png", "optical_glass")
    p_holo = _write_lab_texture_png(baked_dir / "ul_holo_diag_v2.png", "holo_diag")
    p_crt = _write_lab_texture_png(baked_dir / "ul_crt_green_v2.png", "crt_green")
    p_flame = _write_lab_texture_png(baked_dir / "ul_bell_flame_v2.png", "flame")

    is_mech = (variant == "mech")
    tag = "cw" if is_mech else "real"

    mat_grate = ph(
        f"UL_{tag}_grate", "metal_plate_02",
        base_override_linear=(0.28, 0.30, 0.34), metallic=0.56, rough_scale=0.44, contrast=1.12,
    )
    bsdf_g = next((n for n in mat_grate.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf_g is not None:
        old_g = bpy.data.images.get(p_grate.name)
        if old_g is not None:
            bpy.data.images.remove(old_g)
        tex_g = mat_grate.node_tree.nodes.new("ShaderNodeTexImage")
        tex_g.image = bpy.data.images.load(str(p_grate), check_existing=False)
        for lk in list(bsdf_g.inputs["Base Color"].links):
            mat_grate.node_tree.links.remove(lk)
        mat_grate.node_tree.links.new(tex_g.outputs["Color"], bsdf_g.inputs["Base Color"])
        bsdf_g.inputs["Metallic"].default_value = 0.54
        bsdf_g.inputs["Roughness"].default_value = 0.42

    mats = {
        # Tường bê tông sáng rõ (`Real`) / Thép xám đen tán đinh gunmetal (`Mech`)
        "ul_wall": ph(
            f"UL_{tag}_wall",
            "metal_plate_02" if is_mech else "painted_plaster_wall",
            base_override_linear=(0.24, 0.25, 0.27) if is_mech else (0.45, 0.46, 0.45),
            metallic=0.64 if is_mech else 0.04,
            rough_scale=0.42 if is_mech else 0.88,
            contrast=1.22,
        ),
        "ul_crack_dark": ph(
            f"UL_{tag}_crack", "painted_plaster_wall",
            base_override_linear=(0.06, 0.06, 0.065), metallic=0.05, rough_scale=0.92, contrast=1.18,
        ),
        # Dầm chữ I trần: thép nâu gỉ ấm (`Real`) / thép bạc sáng `silver steel` (`Mech` — đúng #91!)
        "ul_ibeam": ph(
            f"UL_{tag}_ibeam",
            "metal_plate_02" if is_mech else "rusty_metal_04",
            base_override_linear=(0.58, 0.62, 0.67) if is_mech else (0.28, 0.18, 0.13),
            metallic=0.72 if is_mech else 0.66,
            rough_scale=0.28 if is_mech else 0.56,
            contrast=1.18,
        ),
        "ul_steel_dark": ph(
            f"UL_{tag}_steel_dark", "metal_plate_02",
            base_override_linear=(0.20, 0.22, 0.25), metallic=0.66, rough_scale=0.42, contrast=1.18,
        ),
        "ul_chrome": ph(
            f"UL_{tag}_chrome", "metal_plate_02",
            base_override_linear=(0.64, 0.68, 0.72), metallic=0.78, rough_scale=0.24, contrast=1.12,
        ),
        "ul_duct": ph(
            f"UL_{tag}_duct", "metal_plate_02",
            base_override_linear=(0.46, 0.50, 0.53), metallic=0.68, rough_scale=0.34, contrast=1.15,
        ),
        "ul_grate": mat_grate,
        "ul_brass": ph(
            f"UL_{tag}_brass", "metal_plate_02",
            base_override_linear=(0.86, 0.64, 0.24), metallic=0.72, rough_scale=0.28, contrast=1.18,
        ),
        "ul_bronze": ph(
            f"UL_{tag}_bronze", "rusty_metal_04",
            base_override_linear=(0.56, 0.40, 0.18), metallic=0.72, rough_scale=0.38, contrast=1.20,
        ),
        "ul_copper": ph(
            f"UL_{tag}_copper", "metal_plate_02",
            base_override_linear=(0.84, 0.38, 0.16), metallic=0.74, rough_scale=0.26, contrast=1.18,
        ),
        "ul_wood": ph(
            f"UL_{tag}_wood", "rusty_metal_04" if is_mech else "painted_plaster_wall",
            base_override_linear=(0.58, 0.42, 0.18) if is_mech else (0.34, 0.20, 0.10),
            metallic=0.68 if is_mech else 0.05,
            rough_scale=0.34 if is_mech else 0.62,
            contrast=1.18,
        ),
        "ul_red_armor": ph(
            f"UL_{tag}_red_armor", "painted_plaster_wall",
            base_override_linear=(0.56, 0.14, 0.06), metallic=0.38, rough_scale=0.40, contrast=1.16,
        ),
        "ul_shell_ivory": ph(
            f"UL_{tag}_ivory", "painted_plaster_wall",
            base_override_linear=(0.84, 0.80, 0.72), metallic=0.04, rough_scale=0.44, contrast=1.08,
        ),
        "ul_glass": _make_optical_glass_mat(f"UL_{tag}_optical_glass", p_glass, alpha=0.15),
        "ul_holo": _make_textured_emissive_mat(
            f"UL_{tag}_holo", p_holo, emit_rgb=(0.24, 0.90, 1.00), emit_strength=0.46, roughness=0.12, alpha_scalar=0.30,
        ),
        "ul_crt": _make_textured_emissive_mat(
            f"UL_{tag}_crt", p_crt, emit_rgb=(0.28, 0.96, 0.46), emit_strength=0.46, roughness=0.16,
        ),
        "ul_laser_cyan": _make_poly_emissive_mat(
            f"UL_{tag}_laser_cyan", "metal_plate_02",
            base_rgb=(0.35, 0.95, 1.00), emit_rgb=(0.26, 0.94, 1.00), emit_strength=0.50, metallic=0.04, rough_scale=0.14,
        ),
        "ul_core_gold": _make_poly_emissive_mat(
            f"UL_{tag}_core_gold", "metal_plate_02",
            base_rgb=(1.00, 0.78, 0.28), emit_rgb=(1.00, 0.76, 0.26), emit_strength=0.50, metallic=0.22, rough_scale=0.20,
        ),
        # Ngọn lửa cam rực sáng trong bình chuông kính: `emit_strength = 0.76 <= 0.80` (đúng luật E8-B)
        "ul_flame_orange": _make_textured_emissive_mat(
            f"UL_{tag}_flame", p_flame, emit_rgb=(1.00, 0.56, 0.14), emit_strength=0.76, roughness=0.18,
        ),
    }
    return mats


# ---------------- Primitive dựng hình sạch ----------------

def group(ctx: Ctx, name: str, parent: bpy.types.Object | None = None) -> bpy.types.Object:
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.25
    e.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(e)
    if parent is not None:
        e.parent = parent
    return e


def _finish(
    ctx: Ctx,
    bm: bmesh.types.BMesh,
    name: str,
    mat_key: str,
    parent: bpy.types.Object | None,
    uv_scale: float = 0.85,
    smooth: bool = False,
) -> bpy.types.Object:
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                u, v = co.x, co.y
            elif ax >= ay:
                u, v = co.y, co.z
            else:
                u, v = co.x, co.z
            lp[uv].uv = (u * uv_scale, v * uv_scale)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(ob)
    if mat_key and mat_key in ctx.mats:
        ob.data.materials.append(ctx.mats[mat_key])
    if parent is not None:
        ob.parent = parent
    return ob


def box(
    ctx: Ctx,
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_key: str,
    parent: bpy.types.Object | None,
    bevel: float = 0.012,
    rot: tuple[float, float, float] | None = None,
    uv: float = 0.85,
) -> bpy.types.Object:
    ob = kit.add_beveled_box(
        ctx.scene, name, center, size, ctx.mats[mat_key], parent,
        rot_xyz=rot if rot is not None else (0.0, 0.0, 0.0),
        bevel=bevel, uv_scale=uv,
    )
    ob.rotation_mode = "XYZ"
    return ob


def planar_uv_quad(
    ctx: Ctx,
    name: str,
    center: Vector,
    width: float,
    height: float,
    yaw: float,
    mat_key: str,
    parent: bpy.types.Object | None,
) -> bpy.types.Object:
    """Tấm phẳng hai mặt UV `0..1` chuẩn (0 đường chữ thập chia ô của box UV) cho bảng hologram xanh."""
    hw, hh = 0.5 * width, 0.5 * height
    u_dir = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    n_dir = Vector((math.sin(yaw), -math.cos(yaw), 0.0))
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    for sgn in (-1.0, 1.0):
        off = n_dir * (0.003 * sgn)
        v0 = bm.verts.new(tuple(center - u_dir * hw - Vector((0, 0, hh)) + off))
        v1 = bm.verts.new(tuple(center + u_dir * hw - Vector((0, 0, hh)) + off))
        v2 = bm.verts.new(tuple(center + u_dir * hw + Vector((0, 0, hh)) + off))
        v3 = bm.verts.new(tuple(center - u_dir * hw + Vector((0, 0, hh)) + off))
        fc = bm.faces.new([v0, v1, v2, v3] if sgn > 0 else [v1, v0, v3, v2])
        uvs = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)) if sgn > 0 else ((1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0))
        for lp, uv_pt in zip(fc.loops, uvs):
            lp[uv_lay].uv = uv_pt
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(ob)
    ob.data.materials.append(ctx.mats[mat_key])
    if parent is not None:
        ob.parent = parent
    return ob


def lathe(
    ctx: Ctx,
    name: str,
    profile_rz: list[tuple[float, float]],
    mat_key: str,
    parent: bpy.types.Object | None,
    segments: int = 32,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] | None = None,
    uv: float = 1.0,
) -> bpy.types.Object:
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r < 1e-5:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            rings.append([
                bm.verts.new((r * math.cos(2.0 * math.pi * k / segments),
                              r * math.sin(2.0 * math.pi * k / segments), z))
                for k in range(segments)
            ])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for k in range(segments):
                bm.faces.new([a[0], b[(k + 1) % segments], b[k]])
        elif len(b) == 1:
            for k in range(segments):
                bm.faces.new([a[k], a[(k + 1) % segments], b[0]])
        else:
            for k in range(segments):
                kn = (k + 1) % segments
                bm.faces.new([a[k], a[kn], b[kn], b[k]])
    ob = _finish(ctx, bm, name, mat_key, parent, uv_scale=uv, smooth=True)
    ob.location = location
    if rotation:
        ob.rotation_euler = rotation
    return ob


def rod_between(
    ctx: Ctx,
    name: str,
    p0: Vector,
    p1: Vector,
    radius: float,
    mat_key: str,
    parent: bpy.types.Object | None,
    segments: int = 16,
) -> bpy.types.Object:
    vec = p1 - p0
    length = max(1e-4, vec.length)
    mid = 0.5 * (p0 + p1)
    quat = vec.normalized().to_track_quat("Z", "Y")
    ob = lathe(
        ctx, name,
        [(0.0, -0.5 * length), (radius, -0.5 * length), (radius, 0.5 * length), (0.0, 0.5 * length)],
        mat_key, parent, segments=segments, location=tuple(mid),
    )
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = quat.to_euler("XYZ")
    return ob


# ---------------- Nạp TRELLIS.2 .glb (chuẩn trục thật, metallic mềm & lồng kính trong suốt) ----------------

def find_sculpt_path(ctx: Ctx, stems: tuple[str, ...]) -> Path | None:
    dirs = [CW_PARTS_DIR, REAL_PARTS_DIR] if ctx.is_clockwork else [REAL_PARTS_DIR, CW_PARTS_DIR]
    for d in dirs:
        if not d.is_dir():
            continue
        for st in stems:
            exact = d / f"{st}.glb"
            if exact.is_file():
                return exact
        for f in sorted(d.glob("*.glb")):
            low = f.stem.lower()
            if any(st.lower() in low for st in stems):
                return f
    return None


def _soften_trellis_materials(ob: bpy.types.Object, metallic_cap: float = 0.30, roughness_val: float = 0.42):
    """Hạ metallic=1.0 mặc định của TRELLIS để giáp đỏ-đen và đồng thau nổi sắc độ dưới nền studio tối."""
    for mat in ob.data.materials:
        if mat and mat.use_nodes:
            nt = mat.node_tree
            for n in nt.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    met_in = n.inputs.get("Metallic")
                    if met_in is not None:
                        for lk in list(met_in.links):
                            nt.links.remove(lk)
                        met_in.default_value = metallic_cap
                    rgh_in = n.inputs.get("Roughness")
                    if rgh_in is not None and not rgh_in.links:
                        rgh_in.default_value = roughness_val
                    em_in = n.inputs.get("Emission Strength")
                    if em_in is not None:
                        em_in.default_value = min(0.75, float(em_in.default_value))


def _load_raw_sculpt_mesh(ctx: Ctx, glb_path: Path, name: str, max_tris: int) -> bpy.types.Object:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in imported if o.type == "MESH"]
    if not meshes:
        for o in imported:
            bpy.data.objects.remove(o, do_unlink=True)
        raise RuntimeError(f"Không tìm thấy MESH trong {glb_path}")

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name

    for o in imported:
        if o != ob and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    ob.parent = None
    ob.rotation_mode = "XYZ"  # BẮT BUỘC đặt XYZ trước mọi biến đổi góc xoay
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if tris > max_tris > 0:
        mod = ob.modifiers.new("Decimate", "DECIMATE")
        mod.ratio = max(0.04, float(max_tris) / float(tris))
        bpy.ops.object.modifier_apply(modifier=mod.name)

    if ob.name not in ctx.scene.collection.objects:
        ctx.scene.collection.objects.link(ob)
    for col in list(ob.users_collection):
        if col != ctx.scene.collection:
            col.objects.unlink(ob)
    return ob


def import_armor_gauntlet_sculpt(
    ctx: Ctx,
    glb_path: Path,
    name: str = "UL_armor_gauntlet_0",
    length_y: float = 3.18,
    max_tris: int = 44000,
) -> bpy.types.Object:
    """
    Nạp `e8b_armor_gauntlet.glb` chuẩn tỷ lệ tự nhiên 1:1 (phóng lớn ~1,5×: dài 3,18 m):
      - Mesh gốc TRELLIS có chiều dài ngón->cổ tay dọc trục `Y` (`-Y` là 4 ngón đỏ, `+Y` là cổ tay),
        nhưng mặt mu bàn tay lõi vàng nghiêng `~52,7°` về `+X`.
      - Xoay đỉnh quanh trục `Y` góc `-0,92 rad` để lõi vàng mu bàn tay ngửa thẳng lên `+Z`, ngón cái ở `+X`
        (cạnh phải hướng về camera), và mũi 4 ngón tay phóng thẳng theo `-Y_local` (mặt trước chuẩn `test_sculpts_face_outward`)!
    """
    ob = _load_raw_sculpt_mesh(ctx, glb_path, name, max_tris=max_tris)
    rot_y = Matrix.Rotation(-0.92, 4, "Y")
    ob.data.transform(rot_y)

    vs = [v.co for v in ob.data.vertices]
    xs, ys, zs = [v.x for v in vs], [v.y for v in vs], [v.z for v in vs]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    z0 = min(zs)
    sy0 = max(1e-4, max(ys) - min(ys))
    k = length_y / sy0  # Phóng đẳng hướng giữ 100% tỷ lệ găng giáp khoẻ khoắn (~1.61 × 3.18 × 1.10 m)

    for v in ob.data.vertices:
        v.co.x = (v.co.x - cx) * k
        v.co.y = (v.co.y - cy) * k
        v.co.z = (v.co.z - z0) * k
    ob.data.update()
    _soften_trellis_materials(ob, metallic_cap=0.26, roughness_val=0.40)
    return ob


def import_flame_bell_jar_sculpt(
    ctx: Ctx,
    glb_path: Path,
    name: str = "UL_flame_bell_jar_0",
    target_height: float = 1.48,
    max_tris: int = 24000,
) -> bpy.types.Object:
    """
    Nạp `e8b_flame_bell_jar.glb` phóng lớn ~1,6× (cao 1,48 m, Ø 0,88 m):
      - Giữ 100% chân đế đồng-đỏ có mặt đồng hồ trước (`z_norm <= 0.255`) và cụm van đồng-đồng hồ đỉnh (`z_norm >= 0.812`) của TRELLIS.
      - Bóc bỏ lớp vỏ trụ đục đặc ở giữa (`0.255 < z_norm < 0.812`) từng che khuất ngọn lửa trong `CMP v1`,
        thay bằng **vòm chuông kính quang học trong suốt thật sự (`ul_glass`, `BLENDED`, `alpha = 0.15`)**
        và **ngọn lửa cam vàng 3D nhiều tầng rực sáng (`ul_flame_orange`, `emissiveStrength = 0.76 <= 0.80`)** bên trong!
    """
    ob = _load_raw_sculpt_mesh(ctx, glb_path, name, max_tris=max_tris)
    vs = [v.co for v in ob.data.vertices]
    xs, ys, zs = [v.x for v in vs], [v.y for v in vs], [v.z for v in vs]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    z_min, z_max = min(zs), max(zs)
    sz0 = max(1e-4, z_max - z_min)
    k = target_height / sz0

    for v in ob.data.vertices:
        v.co.x = (v.co.x - cx) * k
        v.co.y = (v.co.y - cy) * k
        v.co.z = (v.co.z - z_min) * k
    ob.data.update()
    _soften_trellis_materials(ob, metallic_cap=0.52, roughness_val=0.34)

    # Xoá dải mặt trụ đục của TRELLIS ở khoảng thân kính (0.255 < z_norm < 0.812)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    z_lo = 0.255 * target_height
    z_hi = 0.812 * target_height
    opaque_glass_faces = [
        f for f in bm.faces
        if z_lo < (sum(v.co.z for v in f.verts) / len(f.verts)) < z_hi
    ]
    if opaque_glass_faces:
        bmesh.ops.delete(bm, geom=opaque_glass_faces, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()

    # Dựng đĩa mâm đồng, ngọn lửa 3D cam rực sáng & lồng kính chuông quang học trong suốt rồi gộp vào đúng `UL_flame_bell_jar_0`
    tmp = group(ctx, f"_tmp_jar_inner_{name}")
    r_glass = 0.196 * k
    lathe(ctx, f"{name}_burner_plate", [
        (0.0, z_lo - 0.015), (r_glass * 1.03, z_lo - 0.015), (r_glass * 1.03, z_lo + 0.012),
        (0.08 * k, z_lo + 0.025), (0.0, z_lo + 0.025),
    ], "ul_brass", tmp, segments=28)
    lathe(ctx, f"{name}_top_collar", [
        (0.0, z_hi - 0.010), (0.115 * k, z_hi - 0.010), (0.115 * k, z_hi + 0.018), (0.0, z_hi + 0.018),
    ], "ul_brass", tmp, segments=24)

    # Ngọn lửa cam rực 3 lưỡi sống động bên trong chuông kính (`emit = 0.76 <= 0.80`)
    lathe(ctx, f"{name}_flame_main", [
        (0.0, 0.29 * target_height),
        (0.075 * k, 0.34 * target_height),
        (0.118 * k, 0.43 * target_height),
        (0.096 * k, 0.54 * target_height),
        (0.048 * k, 0.65 * target_height),
        (0.0, 0.74 * target_height),
    ], "ul_flame_orange", tmp, segments=22)
    for fi, (fx, fy, rot_xy, sc_f) in enumerate((
        (-0.045 * k, -0.020 * k, (0.08, -0.16, 0.0), 0.68),
        (0.048 * k, -0.018 * k, (0.06, 0.18, 0.0), 0.64),
    )):
        lathe(ctx, f"{name}_flame_tongue_{fi}", [
            (0.0, 0.31 * target_height),
            (0.062 * k * sc_f, 0.38 * target_height),
            (0.078 * k * sc_f, 0.47 * target_height),
            (0.035 * k * sc_f, 0.57 * target_height),
            (0.0, 0.64 * target_height),
        ], "ul_flame_orange", tmp, segments=16, location=(fx, fy, 0.0), rotation=rot_xy)

    # Vòm chuông kính hai mặt trong suốt thật sự (`BLENDED`, alpha = 0.15)
    lathe(ctx, f"{name}_clear_bell_dome", [
        (r_glass * 0.96, z_lo),
        (r_glass, z_lo),
        (r_glass, 0.67 * target_height),
        (r_glass * 0.86, 0.74 * target_height),
        (r_glass * 0.58, 0.79 * target_height),
        (0.105 * k, z_hi + 0.004),
        (0.095 * k, z_hi + 0.004),
        (r_glass * 0.54, 0.782 * target_height),
        (r_glass * 0.82, 0.732 * target_height),
        (r_glass * 0.96, 0.665 * target_height),
        (r_glass * 0.96, z_lo),
    ], "ul_glass", tmp, segments=36)

    bpy.context.view_layer.update()
    extra_meshes = [ch for ch in tmp.children_recursive if ch.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    for m in extra_meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()
    ob.name = name
    ob.rotation_mode = "XYZ"
    if tmp.name in bpy.data.objects:
        bpy.data.objects.remove(tmp, do_unlink=True)
    return ob


def _join_children_to_single_mesh(ctx: Ctx, root_empty: bpy.types.Object, name: str) -> bpy.types.Object:
    bpy.context.view_layer.update()
    meshes = [ch for ch in root_empty.children_recursive if ch.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.parent = None
    ob.rotation_mode = "XYZ"
    if root_empty.name in bpy.data.objects:
        bpy.data.objects.remove(root_empty, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob


def build_armor_gauntlet_fallback(ctx: Ctx, name: str = "UL_armor_gauntlet_0") -> bpy.types.Object:
    """Hình học sạch tạm ~1,5× cho `e8b_armor_gauntlet` (mũi 4 ngón tay ở -Y, cổ tay ở +Y, lõi vàng ngửa +Z)."""
    tmp = group(ctx, f"_tmp_{name}")
    lathe(ctx, f"{name}_cuff_core", [
        (0.0, 0.22), (0.45, 0.22), (0.48, 0.72), (0.52, 1.32), (0.54, 1.58), (0.0, 1.58)
    ], "ul_steel_dark", tmp, segments=28, rotation=(-math.pi * 0.5, 0.0, 0.0), location=(0.0, 0.0, 0.52))
    for bi, by in enumerate((0.48, 1.15)):
        lathe(ctx, f"{name}_cuff_band_{bi}", [
            (0.47, -0.13), (0.55, -0.13), (0.55, 0.13), (0.47, 0.13)
        ], "ul_red_armor", tmp, segments=28, rotation=(-math.pi * 0.5, 0.0, 0.0), location=(0.0, by, 0.52))
    box(ctx, f"{name}_palm", (0.0, -0.26, 0.50), (1.08, 0.96, 0.48), "ul_steel_dark", tmp, bevel=0.05)
    lathe(ctx, f"{name}_core_gem", [
        (0.0, 0.74), (0.24, 0.74), (0.24, 0.82), (0.0, 0.84)
    ], "ul_core_gold", tmp, segments=24, location=(0.0, -0.18, 0.0))
    for fi, fx in enumerate((-0.38, -0.13, 0.13, 0.38)):
        for seg_i, (fy, flen, fz) in enumerate(((-0.92, 0.28, 0.54), (-1.22, 0.26, 0.48), (-1.48, 0.22, 0.40))):
            mat_k = "ul_steel_dark" if seg_i == 2 else "ul_red_armor"
            box(ctx, f"{name}_finger_{fi}_{seg_i}", (fx, fy, fz), (0.19, flen, 0.18), mat_k, tmp,
                rot=(-0.18 * (seg_i + 1), 0.0, 0.0), bevel=0.02)
    box(ctx, f"{name}_thumb", (0.64, -0.58, 0.38), (0.24, 0.56, 0.22), "ul_red_armor", tmp, rot=(-0.22, 0.0, -0.35), bevel=0.02)
    return _join_children_to_single_mesh(ctx, tmp, name)


def build_flame_bell_jar_fallback(ctx: Ctx, name: str = "UL_flame_bell_jar_0") -> bpy.types.Object:
    """Hình học sạch tạm ~1,6× cho `e8b_flame_bell_jar` (cao 1,48 m, Ø 0,88 m, chuông kính trong suốt + lửa cam)."""
    tmp = group(ctx, f"_tmp_{name}")
    lathe(ctx, f"{name}_base", [
        (0.0, 0.0), (0.44, 0.0), (0.44, 0.06), (0.39, 0.10), (0.34, 0.29), (0.37, 0.35), (0.32, 0.40), (0.0, 0.40)
    ], "ul_brass", tmp, segments=32)
    lathe(ctx, f"{name}_front_gauge", [
        (0.0, -0.03), (0.095, -0.03), (0.095, 0.03), (0.0, 0.03)
    ], "ul_brass", tmp, segments=20, location=(0.0, -0.35, 0.20), rotation=(math.pi * 0.5, 0.0, 0.0))
    lathe(ctx, f"{name}_flame", [
        (0.0, 0.46), (0.11, 0.54), (0.17, 0.68), (0.13, 0.84), (0.06, 0.98), (0.0, 1.10)
    ], "ul_flame_orange", tmp, segments=20)
    lathe(ctx, f"{name}_bell_glass", [
        (0.29, 0.40), (0.31, 0.40), (0.31, 1.02), (0.26, 1.16), (0.16, 1.26), (0.07, 1.30)
    ], "ul_glass", tmp, segments=32)
    lathe(ctx, f"{name}_top_valve", [
        (0.0, 1.29), (0.09, 1.29), (0.07, 1.38), (0.035, 1.45), (0.08, 1.46), (0.08, 1.48), (0.0, 1.48)
    ], "ul_brass", tmp, segments=20)
    return _join_children_to_single_mesh(ctx, tmp, name)


# ---------------- 1. Tường cắt chữ L (xoay +90°), 2 khe ống tiền cảnh & sàn lưới sáng ----------------

def build_cutaway_shell_and_floor(ctx: Ctx, parent: bpy.types.Object):
    """
    Vỏ phòng thí nghiệm ngầm chữ L (11,0 × 10,0 × 5,0 m) đã xoay `+90°` chuẩn góc camera `(+6.8, -7.6, +4.4)`:
      - Hai bức tường cao 5,0 m ở **hậu-trái (`-X`)** và **hậu-phải (`+Y`)** gặp nhau tại đỉnh trên `(-5.50, +5.00)`.
      - Hai khe ống mặt cắt thấp ở **tiền-trái (`-Y`)** và **tiền-phải (`+X`)** + gờ bê tông/thép tán đinh cao 1,12 m
        ôm mũi tiền cảnh `(+5.50, -5.00)` đúng 1:1 hình khối cắt lớp trong cả 2 Concept!
    """
    g = group(ctx, "UL_shell_and_floor_grp", parent)
    is_mech = ctx.is_clockwork

    # 1) Bản đáy bê tông / thép hầm ngầm (bao chuẩn 11,0 × 10,0 m: X ∈ [-5.50, +5.50], Y ∈ [-5.00, +5.00])
    box(ctx, "UL_subfloor_slab_main", (0.0, 0.35, 0.18), (11.00, 9.30, 0.36), "ul_wall", g, bevel=0.02, uv=0.45)
    box(ctx, "UL_subfloor_slab_front_alcove", (2.10, -4.65, 0.18), (6.80, 0.70, 0.36), "ul_wall", g, bevel=0.02, uv=0.45)

    # 2) Hai bức tường đứng dày 0,80 m cao 5,00 m ở HẬU-TRÁI (-X) và HẬU-PHẢI (+Y) — 0 chắn tầm nhìn camera!
    box(ctx, "UL_wall_back_left", (-5.10, 0.32, 2.50), (WALL_THICK, 9.36, WALL_TOP_Z), "ul_wall", g, bevel=0.025, uv=0.38)
    box(ctx, "UL_wall_back_right", (0.40, 4.60, 2.50), (10.20, WALL_THICK, WALL_TOP_Z), "ul_wall", g, bevel=0.025, uv=0.38)

    # 3) Gờ tường mặt cắt tiền cảnh cao 1,12 m ôm mũi trước (+5.50, -5.00) và giật cấp mở 2 khe ống trái & phải!
    box(ctx, "UL_front_cutaway_rim_L", (2.10, -4.66, 0.56), (6.80, 0.68, 1.12), "ul_wall", g, bevel=0.025, uv=0.45)
    box(ctx, "UL_front_cutaway_rim_R", (5.16, -1.62, 0.56), (0.68, 5.40, 1.12), "ul_wall", g, bevel=0.025, uv=0.45)
    box(ctx, "UL_front_cutaway_step_L", (-1.02, -4.12, 0.56), (0.56, 0.72, 1.12), "ul_wall", g, bevel=0.020, uv=0.45)
    box(ctx, "UL_front_cutaway_step_R", (4.68, 0.92, 0.56), (0.72, 0.56, 1.12), "ul_wall", g, bevel=0.020, uv=0.45)

    if not is_mech:
        # Vết nứt bê tông điêu khắc trên mặt cắt tường & gờ tiền cảnh ở bản thật
        crack_specs = [
            ((-4.69, -2.85, 3.45), (0.04, 0.05, 1.45), (0.24, 0.0, 0.0)),
            ((-4.69, 1.20, 4.25), (0.04, 0.05, 1.10), (-0.32, 0.0, 0.0)),
            ((-1.80, 4.19, 4.30), (0.05, 0.04, 1.05), (0.0, 0.28, 0.0)),
            ((2.95, 4.19, 3.85), (0.05, 0.04, 1.25), (0.0, -0.25, 0.0)),
            ((1.10, -5.01, 0.58), (0.04, 0.04, 0.86), (0.0, 0.30, 0.0)),
            ((3.65, -5.01, 0.54), (0.04, 0.04, 0.80), (0.0, -0.22, 0.0)),
            ((5.51, -2.40, 0.58), (0.04, 0.04, 0.84), (0.28, 0.0, 0.0)),
        ]
        for ci, (cpos, csz, crot) in enumerate(crack_specs):
            box(ctx, f"UL_wall_crack_{ci}", cpos, csz, "ul_crack_dark", g, rot=crot, bevel=0.004)
    else:
        # Bản cơ khí: Ốp góc đồng vàng tán đinh ở 6 mũi tường cắt lớp + nẹp đứng dọc 2 mặt tường thép
        corner_plates = [
            ((-5.12, -4.10, 0.58), (0.84, 0.58, 1.16)),
            ((-1.02, -4.66, 0.58), (0.64, 0.72, 1.16)),
            ((5.16, -4.66, 0.58), (0.74, 0.74, 1.16)),
            ((5.16, 0.92, 0.58), (0.72, 0.64, 1.16)),
            ((5.16, 4.60, 0.58), (0.72, 0.84, 1.16)),
        ]
        for pi, (ppos, psz) in enumerate(corner_plates):
            box(ctx, f"UL_cw_brass_corner_{pi}", ppos, psz, "ul_brass", g, bevel=0.012)
        for si, sy in enumerate((-3.1, -1.2, 0.7, 2.5)):
            box(ctx, f"UL_cw_wall_seam_L_{si}", (-4.69, sy, 2.75), (0.04, 0.09, 4.30), "ul_steel_dark", g, bevel=0.005)
        for si, sx in enumerate((-3.2, -1.2, 0.8, 2.8, 4.5)):
            box(ctx, f"UL_cw_wall_seam_R_{si}", (sx, 4.19, 2.75), (0.09, 0.04, 4.30), "ul_steel_dark", g, bevel=0.005)

    # 4) 6 Cột chữ H dựng sát mặt trong 2 bức tường cao (-X và +Y)
    col_mat = "ul_brass" if is_mech else "ul_ibeam"
    col_locs = [
        (-4.56, -3.55, math.pi * 0.5),
        (-4.56, -0.55, math.pi * 0.5),
        (-4.56, 2.55, math.pi * 0.5),
        (-4.48, 4.06, 0.0),
        (-0.85, 4.06, 0.0),
        (4.55, 4.06, 0.0),
    ]
    for ci, (cx, cy, cz_rot) in enumerate(col_locs):
        cg = group(ctx, f"UL_wall_h_col_{ci}", g)
        cg.location = (cx, cy, 2.95)
        cg.rotation_euler = (0.0, 0.0, cz_rot)
        box(ctx, f"UL_wall_h_col_web_{ci}", (0.0, 0.0, 0.0), (0.06, 0.24, 3.96), col_mat, cg, bevel=0.006)
        box(ctx, f"UL_wall_h_col_fl0_{ci}", (0.0, -0.12, 0.0), (0.24, 0.04, 3.96), col_mat, cg, bevel=0.006)
        box(ctx, f"UL_wall_h_col_fl1_{ci}", (0.0, 0.12, 0.0), (0.24, 0.04, 3.96), col_mat, cg, bevel=0.006)

    # 5) Hệ ống dẫn lớn lộ rõ ở CẢ 2 KHE MẶT CẮT TIỀN CẢNH (tiền-trái y=-4.22 & tiền-phải x=+4.98) + dàn ống đồng đỏ dưới sàn!
    pipe_mat = "ul_copper" if is_mech else "ul_steel_dark"
    box(ctx, "UL_trench_riser_back_L", (-3.02, -3.90, 0.66), (3.44, 0.10, 0.60), "ul_wall", g, bevel=0.008)
    box(ctx, "UL_trench_riser_back_R", (4.70, 2.70, 0.66), (0.10, 3.04, 0.60), "ul_wall", g, bevel=0.008)
    for pi, pz in enumerate((0.54, 0.78)):
        # Khe mặt cắt tiền-trái (ngay dưới bàn Laser E8-C, phơi lộ 100% trước gờ sàn y=-3.92)
        rod_between(ctx, f"UL_trench_pipe_left_{pi}", Vector((-4.72, -4.18, pz)), Vector((-1.28, -4.18, pz)), 0.084, pipe_mat, g)
        # Khe mặt cắt tiền-phải (ngay dưới bàn Bình chuông lửa, phơi lộ 100% ngoài gờ x=+4.78)
        rod_between(ctx, f"UL_trench_pipe_right_{pi}", Vector((4.98, 1.20, pz)), Vector((4.98, 4.22, pz)), 0.082, pipe_mat, g)

    # Dàn ống ngầm chạy dưới đáy khoang sàn (z = 0.50 m, nằm dưới toàn bộ hệ bánh răng z >= 0.66 m, nổi rực sắc đồng đỏ ở bản Mech!)
    sub_pipe_ys = (-3.55, -2.35, -1.15, 0.25, 1.45) if is_mech else (-2.35, 0.15, 2.05)
    for pi, py in enumerate(sub_pipe_ys):
        rod_between(ctx, f"UL_trench_pipe_cross_{pi}", Vector((-4.55, py, 0.49)), Vector((4.55, py, 0.49)), 0.072, pipe_mat, g)
    if is_mech:
        for pi, px in enumerate((-1.95, -0.46, 0.80, 2.06, 3.45)):
            rod_between(ctx, f"UL_trench_pipe_long_{pi}", Vector((px, -4.15, 0.55)), Vector((px, 3.95, 0.55)), 0.068, "ul_copper", g)
        # Cặp ống đồng đỏ song song nổi bật dọc hai rãnh ngăn sàn hai bên nôi găng & trước bàn phải đúng `clockwork_hero.jpg`!
        for r_idx, rx_ch in enumerate((-0.46, 2.06)):
            for off_i, dx_p in enumerate((-0.055, 0.055)):
                rod_between(
                    ctx, f"UL_cw_channel_copper_Y_{r_idx}_{off_i}",
                    Vector((rx_ch + dx_p, -4.18, 0.92)), Vector((rx_ch + dx_p, 2.75, 0.92)),
                    0.042, "ul_copper", g,
                )
        for off_i, dy_p in enumerate((1.92, 2.12, 2.32)):
            rod_between(
                ctx, f"UL_cw_aisle_copper_X_{off_i}",
                Vector((2.12, dy_p, 0.90)), Vector((4.68, dy_p, 0.90)),
                0.044, "ul_copper", g,
            )
    else:
        # Bản thật: đường ống đồng/thép chạy gọn trong khe hẹp hai bên ô sàn nôi găng đúng `real_hero.jpg`
        for r_idx, rx_ch in enumerate((-0.46, 2.06)):
            rod_between(ctx, f"UL_real_channel_pipe_{r_idx}", Vector((rx_ch, -4.18, 0.93)), Vector((rx_ch, 1.72, 0.93)), 0.032, "ul_bronze", g)
    box(ctx, "UL_trench_junction_box", (5.04, 3.68, 0.62), (0.44, 0.48, 0.46), "ul_steel_dark", g, bevel=0.01)

    # 6) Khung dầm đỡ sàn z = 1,00 m + các ô tấm sàn lưới thép sáng rõ (`sRGB ~ 0.36`)
    frame_mat = "ul_brass" if is_mech else "ul_chrome"
    for bx in (-4.68, -2.54, -0.46, 2.06, 4.74):
        y0 = -3.88 if bx < -1.10 else (-4.28 if bx < 4.70 else 1.16)
        box(ctx, f"UL_floor_joist_Y_{bx:+.2f}", (bx, 0.5 * (y0 + 4.18), 0.96), (0.14, 4.18 - y0, 0.10), frame_mat, g, bevel=0.008)
    for by in (-4.28, -3.88, -1.08, 1.74, 4.18):
        x0 = -1.15 if by < -3.95 else -4.68
        box(ctx, f"UL_floor_joist_X_{by:+.2f}", (0.5 * (x0 + 4.74), by, 0.96), (4.74 - x0, 0.14, 0.10), frame_mat, g, bevel=0.008)

    # Viền gờ mặt cắt sàn chạy dọc hai mép cắt tiền-trái & tiền-phải (giống hệt nẹp đồng/thép chạy ngang sàn trong Concept!)
    box(ctx, "UL_cutaway_floor_trim_L", (-2.95, -3.92, 1.01), (3.55, 0.14, 0.08), "ul_brass" if is_mech else "ul_steel_dark", g, bevel=0.006)
    box(ctx, "UL_cutaway_floor_trim_R", (4.78, 2.68, 1.01), (0.14, 3.08, 0.08), "ul_brass" if is_mech else "ul_steel_dark", g, bevel=0.006)

    # 4 ô tấm sàn lưới chính phủ trọn 100% mặt sàn tiền cảnh & trung tâm (sẽ được DROP ở bản cơ khí để phơi lộ toàn bộ bánh răng đồng + ống đồng đỏ!)
    bay_rects = [
        ("UL_floor_grate_bay_0", (-1.50, -2.48, 0.99), (1.96, 2.68, 0.03)),
        ("UL_floor_grate_bay_1", (-1.50, 0.33, 0.99), (1.96, 2.68, 0.03)),
        ("UL_floor_grate_bay_2", (0.80, -1.27, 0.99), (2.38, 5.88, 0.03)),
        ("UL_floor_grate_bay_3", (3.40, -1.27, 0.99), (2.54, 5.88, 0.03)),
    ]
    for bname, bpos, bsz in bay_rects:
        box(ctx, bname, bpos, bsz, "ul_grate", g, bevel=0.004, uv=1.6)

    # Các ô sàn tĩnh nằm gọn dưới chân bàn laser E8-C (hậu-trái) và dưới gác lửng + cầu thang + gầm bàn phải (hậu-phải)
    box(ctx, "UL_floor_grate_console_pad", (-3.61, -1.07, 0.99), (2.06, 5.56, 0.03), "ul_grate", g, bevel=0.004, uv=1.6)
    if not is_mech:
        box(ctx, "UL_floor_grate_rear_pad", (0.03, 2.96, 0.99), (9.36, 2.38, 0.03), "ul_grate", g, bevel=0.004, uv=1.6)
    else:
        # Bản cơ khí: chừa hở hành lang ống đồng trước bàn phải, chỉ lót tấm đồng tối dưới chân gác lửng & chân bàn
        box(ctx, "UL_floor_grate_rear_pad", (-1.28, 2.96, 0.99), (6.72, 2.38, 0.03), "ul_grate", g, bevel=0.004, uv=1.6)
        box(ctx, "UL_floor_grate_wb_pad", (3.40, 3.46, 0.99), (2.54, 1.38, 0.03), "ul_grate", g, bevel=0.004, uv=1.6)


# ---------------- 2. Hai Dầm Chữ I Lớn Song Song Từ Hậu-Phải Ra Tiền-Trái + Ống Gió + Cửa Hầm ----------------

def build_overhead_beams_ducts_and_vault(ctx: Ctx, parent: bpy.types.Object):
    """
    Đúng chỉ dẫn CMP Vòng 1 (#91):
      - Giữ **2 dầm chữ I lớn chạy song song từ tường hậu-phải (`+Y`) ra tiền-trái (`-Y`)** (`Real`: thép nâu gỉ + bó cáp đen;
        `Mech`: dầm thép bạc sáng `silver steel` kèm cụm thanh răng - bánh răng đồng trên ray trần) thay vì 4 thanh ngang tối che phòng!
      - Ống thông gió vuông chạy sát mép trên 2 tường hậu, và Cửa hầm tròn nằm trên tường hậu-phải (`+Y`) nhìn thẳng về camera.
    """
    g = group(ctx, "UL_overhead_and_vault_grp", parent)
    is_mech = ctx.is_clockwork

    def _add_ibeam(bname: str, center: tuple[float, float, float], length: float, along_x: bool, web_h: float = 0.34, fl_w: float = 0.26):
        bg = group(ctx, bname, g)
        bg.location = center
        if not along_x:
            bg.rotation_euler = (0.0, 0.0, math.pi * 0.5)
        box(ctx, f"{bname}_web", (0.0, 0.0, 0.0), (length, 0.048, web_h), "ul_ibeam", bg, bevel=0.006)
        box(ctx, f"{bname}_top", (0.0, 0.0, 0.5 * web_h), (length, fl_w, 0.044), "ul_ibeam", bg, bevel=0.006)
        box(ctx, f"{bname}_bot", (0.0, 0.0, -0.5 * web_h), (length, fl_w, 0.044), "ul_ibeam", bg, bevel=0.006)

    # 2 dầm chữ I chủ đạo chạy song song từ tường hậu-phải (+Y) vươn ra tiền-trái (-Y) đúng 1:1 Concept!
    # Dầm 1 (x = +0.58) đi thẳng qua đỉnh đầu phát trần EMITTER_XY = (0.58, -1.29) & tâm lõi vàng găng giáp!
    for bi, bx in enumerate((-1.45, 0.58)):
        _add_ibeam(f"UL_ibeam_transverse_{bi}", (bx, 0.76, BEAM_Z), 6.84, along_x=False, web_h=0.34, fl_w=0.26)

    # 1 dầm giằng mảnh áp sát mép tường hậu (+Y) để neo đầu 2 dầm chính (không che bất kỳ chi tiết nào giữa phòng!)
    _add_ibeam("UL_ibeam_longitudinal_0", (-0.45, 3.96, BEAM_Z + 0.14), 8.20, along_x=True, web_h=0.20, fl_w=0.16)

    # Ống thông gió vuông mạ kẽm chạy gọn sát mép trên 2 bức tường hậu (-X và +Y) + ống đứng xuống sau sàn lửng
    box(ctx, "UL_hvac_duct_main_X", (-0.25, 3.86, 3.92), (7.60, 0.52, 0.44), "ul_duct", g, bevel=0.01, uv=1.2)
    box(ctx, "UL_hvac_duct_branch_Y", (-4.32, 1.85, 3.92), (0.52, 4.10, 0.44), "ul_duct", g, bevel=0.01, uv=1.2)
    box(ctx, "UL_hvac_duct_riser_Z", (-3.85, 3.82, 2.48), (0.56, 0.56, 2.65), "ul_duct", g, bevel=0.01, uv=1.2)
    for fi, fx in enumerate((-3.20, -1.60, 0.00, 1.60, 3.10)):
        box(ctx, f"UL_hvac_flange_{fi}", (fx, 3.86, 3.92), (0.05, 0.58, 0.50), "ul_steel_dark", g, bevel=0.005)

    if not is_mech:
        # Bó cáp đen võng tự nhiên dọc mép trên tường hậu-trái (-X) + chùm 4 ống cáp đen chạy ngang dưới 2 dầm chữ I đúng `real_hero.jpg`!
        for ci, z_base in enumerate((4.06, 3.90, 3.74)):
            pts_L = [
                Vector((-4.62, -3.50, z_base + 0.14)),
                Vector((-4.60, -1.80, z_base - 0.14)),
                Vector((-4.62, -0.10, z_base + 0.12)),
                Vector((-4.60, 1.65, z_base - 0.12)),
                Vector((-4.62, 3.45, z_base + 0.14)),
            ]
            for seg_i in range(len(pts_L) - 1):
                rod_between(ctx, f"UL_wall_cable_L_{ci}_{seg_i}", pts_L[seg_i], pts_L[seg_i + 1], 0.024, "ul_crack_dark", g, segments=10)
        for ci, (cy_off, cz_off) in enumerate(((0.94, 4.12), (1.08, 4.12), (0.94, 3.98), (1.08, 3.98))):
            rod_between(ctx, f"UL_ceiling_conduit_{ci}", Vector((-4.56, cy_off, cz_off)), Vector((2.65, cy_off, cz_off - 0.18)), 0.024, "ul_crack_dark", g, segments=12)
            box(ctx, f"UL_ceiling_conduit_tip_{ci}", (2.68, cy_off, cz_off - 0.18), (0.09, 0.045, 0.045), "ul_chrome", g, bevel=0.004)
    else:
        # Bản cơ khí: Thanh răng đôi bằng đồng vàng chạy vuông góc dưới 2 dầm thép bạc `silver steel` + thanh răng dọc dầm `x = +0.58` đúng `clockwork_hero.jpg`!
        for r_idx, ry_bar in enumerate((0.92, 1.18)):
            box(ctx, f"UL_cw_ceiling_rack_bar_{r_idx}", (-0.95, ry_bar, 4.15), (7.30, 0.085, 0.085), "ul_brass", g, bevel=0.005)
            for ti in range(26):
                rx_t = -4.35 + ti * 0.27
                box(ctx, f"UL_cw_rack_tooth_{r_idx}_{ti}", (rx_t, ry_bar, 4.09), (0.08, 0.06, 0.055), "ul_brass", g, bevel=0.002)
        box(ctx, "UL_cw_ceiling_rack_beam1", (0.58, -0.15, 4.16), (0.10, 2.65, 0.08), "ul_brass", g, bevel=0.005)
        # Bảng phù điêu biểu đồ sóng bằng đồng vàng gắn trên tường hậu-trái sau bàn Laser E8-C đúng `clockwork_hero.jpg`
        box(ctx, "UL_cw_wall_wave_plaque_frame", (-4.67, -1.55, 2.96), (0.04, 1.08, 0.56), "ul_steel_dark", g, bevel=0.006)
        box(ctx, "UL_cw_wall_wave_plaque_brass", (-4.65, -1.55, 2.96), (0.03, 1.00, 0.48), "ul_brass", g, bevel=0.004)

    # Cửa hầm kiên cố trên tường HẬU-PHẢI (+Y) tại VAULT_DOOR_POS = (0.85, 4.18, 2.48) quay mặt -Y thẳng về camera!
    vx, vy, vz = VAULT_DOOR_POS
    vault_mat = "ul_brass" if is_mech else "ul_steel_dark"
    # Khung vòm bo góc + cánh cửa hầm nổi khối rõ ràng giữa cầu thang và bàn bình lửa
    box(ctx, "UL_vault_door_outer_arch", (vx, vy - 0.02, vz - 0.12), (1.68, 0.14, 2.24), vault_mat, g, bevel=0.04)
    lathe(ctx, "UL_vault_door_frame", [
        (0.68, -0.06), (0.84, -0.06), (0.84, 0.08), (0.68, 0.08)
    ], vault_mat, g, segments=36, location=(vx, vy - 0.06, vz + 0.18), rotation=(math.pi * 0.5, 0.0, 0.0))
    lathe(ctx, "UL_vault_door_plate", [
        (0.0, -0.03), (0.70, -0.03), (0.70, 0.05), (0.0, 0.05)
    ], "ul_wall" if is_mech else "ul_steel_dark", g, segments=36, location=(vx, vy - 0.06, vz + 0.18), rotation=(math.pi * 0.5, 0.0, 0.0))
    for hi, hz in enumerate((vz - 0.36, vz + 0.52)):
        box(ctx, f"UL_vault_hinge_{hi}", (vx - 0.76, vy - 0.08, hz), (0.20, 0.14, 0.14), "ul_brass" if is_mech else "ul_ibeam", g, bevel=0.008)
    if not is_mech:
        lathe(ctx, "UL_vault_static_wheel", [
            (0.18, 0.06), (0.23, 0.06), (0.23, 0.10), (0.18, 0.10)
        ], "ul_chrome", g, segments=24, location=(vx, vy - 0.08, vz + 0.18), rotation=(math.pi * 0.5, 0.0, 0.0))


# ---------------- 3. Sàn Lửng Góc Hậu (-X, +Y, z = 1,88 m) + Lan Can + Cầu Thang 8 Bậc ----------------

def build_mezzanine_and_stairs(ctx: Ctx, parent: bpy.types.Object):
    """Sàn lửng tại góc đỉnh hậu `(-X, +Y)` cao `z = 1,88 m`, lan can ống thoáng và cầu thang 8 bậc đi xuống ngay sau cổ tay găng giáp."""
    g = group(ctx, "UL_mezzanine_grp", parent)
    is_mech = ctx.is_clockwork
    rail_mat = "ul_brass" if is_mech else "ul_chrome"

    # Mặt sàn gác lửng x ∈ [-4.62, -1.12] (3,50 m), y ∈ [1.76, 4.16] (2,40 m), z = 1,88 m
    box(ctx, "UL_mezz_deck", (-2.87, 2.96, MEZZ_Z - 0.03), (3.50, 2.40, 0.06), "ul_grate", g, bevel=0.006, uv=1.6)
    box(ctx, "UL_mezz_rim_front", (-2.87, 1.76, MEZZ_Z - 0.06), (3.54, 0.12, 0.14), rail_mat, g, bevel=0.008)
    box(ctx, "UL_mezz_rim_right", (-1.12, 2.96, MEZZ_Z - 0.06), (0.12, 2.44, 0.14), rail_mat, g, bevel=0.008)

    for pi, (px, py) in enumerate(((-4.50, 1.80), (-2.85, 1.80), (-1.18, 1.80), (-1.18, 4.06))):
        box(ctx, f"UL_mezz_post_{pi}", (px, py, 1.44), (0.12, 0.12, 0.88), rail_mat, g, bevel=0.006)

    # Lan can cao 1,08 m (chừa cửa cầu thang ở cạnh phải x = -1.12, y ∈ [1.82, 2.98])
    rail_posts = [
        (-4.52, 1.80), (-3.35, 1.80), (-2.20, 1.80), (-1.15, 1.80),
        (-1.15, 3.05), (-1.15, 4.08),
    ]
    for rpi, (rx, ry) in enumerate(rail_posts):
        rod_between(ctx, f"UL_mezz_rail_post_{rpi}", Vector((rx, ry, MEZZ_Z)), Vector((rx, ry, MEZZ_Z + 1.08)), 0.024, rail_mat, g, segments=12)
    for rhi, rz in enumerate((MEZZ_Z + 0.54, MEZZ_Z + 1.08)):
        rod_between(ctx, f"UL_mezz_rail_F_{rhi}", Vector((-4.52, 1.80, rz)), Vector((-1.15, 1.80, rz)), 0.022, rail_mat, g, segments=12)
        rod_between(ctx, f"UL_mezz_rail_R_{rhi}", Vector((-1.15, 3.05, rz)), Vector((-1.15, 4.08, rz)), 0.022, rail_mat, g, segments=12)

    # Cầu thang 8 bậc đi xuống từ x = -1.08 (z = 1.88) sang phải x = +0.28 (z = 1.00) tại y ∈ [1.86, 2.98] — lộ diện 100%!
    x_top, x_bot = -1.08, 0.28
    for si in range(8):
        frac = (si + 0.5) / 8.0
        sx = x_top + (x_bot - x_top) * frac
        sz = MEZZ_Z - (MEZZ_Z - FLOOR_Z) * ((si + 1) / 8.0) + 0.04
        box(ctx, f"UL_stair_step_{si}", (sx, 2.42, sz), (0.19, 1.08, 0.038), "ul_grate", g, bevel=0.004)
    for sgn, sy in (("F", 1.86), ("B", 2.98)):
        rod_between(ctx, f"UL_stair_stringer_{sgn}", Vector((x_top, sy, MEZZ_Z - 0.04)), Vector((x_bot, sy, FLOOR_Z + 0.02)), 0.034, rail_mat, g, segments=12)
        rod_between(ctx, f"UL_stair_handrail_{sgn}", Vector((x_top, sy, MEZZ_Z + 1.04)), Vector((x_bot, sy, FLOOR_Z + 1.02)), 0.022, rail_mat, g, segments=12)
        rod_between(ctx, f"UL_stair_bot_post_{sgn}", Vector((x_bot, sy, FLOOR_Z)), Vector((x_bot, sy, FLOOR_Z + 1.02)), 0.022, rail_mat, g, segments=12)


# ---------------- 4. Găng Giáp Trung Tâm Phóng ~1,5× + Khung Ống Bạc + Lõi Vàng & Tia Trần ----------------

def build_gauntlet_cradle_and_emitter(
    ctx: Ctx,
    parent: bpy.types.Object,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Găng giáp trung tâm `UL_armor_gauntlet_0` + khung ống thép bạc `UL_gauntlet_cradle` phóng lớn `~1,5×`:
      - Dài 3,18 m nằm giữa phòng `(0.35, -0.95, 1.34)`, 4 ngón tay vươn về **tiền-trái**, mặt trước `-Y_local` đạt `dot > 0.85` với camera!
      - Vòng lõi năng lượng vàng ấm `UL_gauntlet_dorsal_core` nổi rực trên mu bàn tay nối thẳng tia laser xanh lên `UL_overhead_emitter`.
      - Khớp bản lề `h_cradle` nghiêng 15° (nhịp 20–28) & vít me `ls_emitter` hạ 0,60 m (nhịp 30–38).
    """
    hx, hy, hz = CRADLE_HINGE_PIVOT
    base_g = group(ctx, "UL_cradle_pedestal_static", parent)
    is_mech = ctx.is_clockwork
    # Đúng #91: cả bản thật lẫn bản cơ khí đều dùng khung ống thép bạc sáng (`ul_chrome`) có khớp đồng để nổi bật trên nền bánh răng vàng!
    frame_mat = "ul_chrome"

    # Chân đế cố định gắn xuống dầm sàn đỡ trục bản lề ngang X tại z = 1,34 m
    for sgn in (-1.0, 1.0):
        box(ctx, f"UL_cradle_stanchion_{'L' if sgn < 0 else 'R'}",
            (hx + sgn * 0.88, hy, 1.16), (0.18, 0.24, 0.34), "ul_brass" if is_mech else "ul_steel_dark", base_g, bevel=0.008)
    rod_between(
        ctx, "UL_cradle_hinge_axle",
        Vector((hx - 0.98, hy, hz)), Vector((hx + 0.98, hy, hz)),
        0.044, "ul_brass" if is_mech else "ul_chrome", base_g, segments=18,
    )

    cradle = group(ctx, "UL_gauntlet_cradle", parent)
    cradle.location = (hx, hy, hz)

    yaw = GAUNTLET_YAW
    rot_z = Matrix.Rotation(yaw, 3, "Z")

    # Khung nôi ống thép bạc đôi bề thế (~4,00 × 2,04 m, phóng ~1,5× so với v1!) ôm quanh đại găng giáp
    loop_pts_local = [
        Vector((-0.68, -1.96, 0.02)),
        Vector((-0.98, -1.52, 0.06)),
        Vector((-0.98, 1.48, 0.24)),
        Vector((-0.62, 1.94, 0.32)),
        Vector((0.62, 1.94, 0.32)),
        Vector((0.98, 1.48, 0.24)),
        Vector((0.98, -1.52, 0.06)),
        Vector((0.68, -1.96, 0.02)),
    ]
    w_pts = [rot_z @ p for p in loop_pts_local]
    for i in range(len(w_pts)):
        rod_between(ctx, f"UL_cradle_rim_{i}", w_pts[i], w_pts[(i + 1) % len(w_pts)], 0.048, frame_mat, cradle, segments=16)
    # Vòng ống phụ tầng trên tạo khung nôi đôi dày dặn như Concept
    upper_pts_local = [
        Vector((-0.86, -1.15, 0.28)),
        Vector((-0.86, 1.38, 0.48)),
        Vector((0.86, 1.38, 0.48)),
        Vector((0.86, -1.15, 0.28)),
    ]
    uw_pts = [rot_z @ p for p in upper_pts_local]
    for i in range(3):
        rod_between(ctx, f"UL_cradle_upper_rail_{i}", uw_pts[i], uw_pts[i + 1], 0.036, frame_mat, cradle, segments=14)
    for ci, ly in enumerate((-1.30, -0.42, 0.48, 1.32)):
        p_a = rot_z @ Vector((-0.95, ly, 0.08 + 0.05 * ci))
        p_b = rot_z @ Vector((0.95, ly, 0.08 + 0.05 * ci))
        rod_between(ctx, f"UL_cradle_rib_{ci}", p_a, p_b, 0.034, "ul_brass" if is_mech else "ul_steel_dark", cradle, segments=12)
        for sgn, lr in ((-1.0, "L"), (1.0, "R")):
            rod_between(
                ctx, f"UL_cradle_strut_{ci}_{lr}",
                rot_z @ Vector((sgn * 0.95, ly, 0.08 + 0.05 * ci)),
                rot_z @ Vector((sgn * 0.85, ly, 0.34 + 0.05 * ci)),
                0.028, "ul_brass" if is_mech else frame_mat, cradle, segments=10,
            )

    # Nạp sculpt `e8b_armor_gauntlet` phóng lớn ~1,5× (dài 3,18 m, ngón tay hướng -Y_local ra tiền-trái!)
    p_gauntlet = find_sculpt_path(ctx, ("e8b_armor_gauntlet", "armor_gauntlet", "gauntlet"))
    gauntlet_ob = (
        import_armor_gauntlet_sculpt(
            ctx, p_gauntlet, "UL_armor_gauntlet_0",
            length_y=3.18,
            max_tris=38000 if is_mech else 56000,
        )
        if p_gauntlet is not None
        else build_armor_gauntlet_fallback(ctx, "UL_armor_gauntlet_0")
    )
    gauntlet_ob.rotation_mode = "XYZ"
    gauntlet_ob.location = (0.0, 0.0, 0.06)
    gauntlet_ob.rotation_euler = (-0.08, 0.0, yaw)  # Mũi ngón tay -Y chúc nhẹ tự nhiên, mặt -Y đạt dot > 0.85!
    gauntlet_ob.parent = cradle

    # Vòng tròn năng lượng vàng phát sáng trên mu bàn tay (`UL_gauntlet_dorsal_core`, `emit = 0.50`) đúng #91!
    core_local = rot_z @ Vector((0.02, -0.14, 0.98))
    lathe(ctx, "UL_gauntlet_dorsal_ring_outer", [
        (0.24, -0.02), (0.31, -0.02), (0.31, 0.025), (0.24, 0.025)
    ], "ul_core_gold", cradle, segments=32, location=tuple(core_local), rotation=(-0.08, 0.0, yaw))
    lathe(ctx, "UL_gauntlet_dorsal_core", [
        (0.0, -0.015), (0.19, -0.015), (0.19, 0.035), (0.0, 0.048)
    ], "ul_core_gold", cradle, segments=28, location=tuple(core_local), rotation=(-0.08, 0.0, yaw))

    # 4 Bảng hologram xanh băng phẳng không viền thô (`BLENDED`, UV 0..1) nổi quanh nôi găng ở bản thật!
    if not is_mech:
        holo_specs = [
            ((-1.08, -0.52, 0.86), 0.68, 0.42, yaw + 0.55),
            ((-1.02, 0.72, 0.96), 0.62, 0.38, yaw + 0.45),
            ((1.10, -0.58, 0.82), 0.68, 0.42, yaw + 0.55),
            ((1.06, 0.78, 0.94), 0.64, 0.38, yaw + 0.45),
        ]
        for hi, (hlp, hw, hh, hyaw) in enumerate(holo_specs):
            wp = rot_z @ Vector(hlp)
            planar_uv_quad(ctx, f"UL_gauntlet_holo_{hi}", wp, hw, hh, hyaw, "ul_holo", cradle)

    # Đầu phát laser trần treo từ dầm `x = +0.58` thẳng xuống tâm lõi vàng mu bàn tay!
    core_world_xy = Vector((hx, hy, 0.0)) + Vector((core_local.x, core_local.y, 0.0))
    emitter_z0 = 3.48 if is_mech else 2.88
    emitter = group(ctx, "UL_overhead_emitter", parent)
    emitter.location = (EMITTER_XY[0], EMITTER_XY[1], emitter_z0)

    tube_top_z = 0.62 if is_mech else 1.38
    rod_between(ctx, "UL_emitter_telescope_tube", Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, tube_top_z)), 0.048, frame_mat, emitter, segments=18)
    lathe(ctx, "UL_emitter_head_body", [
        (0.0, -0.20), (0.105, -0.20), (0.130, -0.04), (0.115, 0.18), (0.0, 0.18)
    ], "ul_brass" if is_mech else "ul_steel_dark", emitter, segments=24)
    lathe(ctx, "UL_emitter_nozzle_tip", [
        (0.0, -0.32), (0.036, -0.32), (0.068, -0.20), (0.0, -0.20)
    ], "ul_laser_cyan", emitter, segments=18)

    # Tia laser xanh đứng xuyên thẳng vào tâm lõi vàng trên mu bàn tay găng giáp + 4 tia quét định vị!
    beam_bot_z = -0.56 if not is_mech else -0.62
    rod_between(
        ctx, "UL_emitter_beam_main",
        Vector((0.0, 0.0, -0.30)),
        Vector((core_world_xy.x - EMITTER_XY[0], core_world_xy.y - EMITTER_XY[1], beam_bot_z)),
        0.016, "ul_laser_cyan", emitter, segments=12,
    )
    for bi, (dx, dy) in enumerate(((-0.42, -0.32), (0.42, -0.32), (-0.38, 0.34), (0.38, 0.34))):
        rod_between(
            ctx, f"UL_emitter_beam_cross_{bi}",
            Vector((0.0, 0.0, beam_bot_z + 0.06)), Vector((dx, dy, beam_bot_z)),
            0.008, "ul_laser_cyan", emitter, segments=8,
        )

    return cradle, emitter


# ---------------- 5. Bàn Thí Nghiệm Phải (~1,6×) + Bình Chuông Lửa Trong Suốt (~1,6×) ----------------

def build_right_workbench_and_props(ctx: Ctx, parent: bpy.types.Object):
    """
    Bàn thí nghiệm bên phải dọc tường hậu-phải `+Y` phóng lớn `~1,6×` (`3,30 × 1,24 × 1,10 m`, mặt bàn `z = 2,10 m`):
      - `Real`: khung thép tối, hộc 2 ngăn kéo bên phải, kệ gỗ dưới bên trái;
      - `Mech`: khung đồng vàng mở toang khoang gầm trái để phơi lộ 3 bánh răng đồng lớn `CW_g_wb1..3` quay trước camera!
      - Trên mặt bàn: Bình chuông thủy tinh trong suốt `UL_flame_bell_jar_0` cao `1,48 m` cháy rực lửa cam bên trong +
        máy hiện sóng CRT xanh lục + đầu băng từ 2 cuộn bạc + vỏ ốc trắng lớn + cuộn dây thừng/đồng.
    """
    wx, wy, wz = WORKBENCH_ORIGIN  # (3.05, 3.45, 1.00) -> X ∈ [1.40, 4.70], Y ∈ [2.83, 4.07]
    g = group(ctx, "UL_right_workbench_grp", parent)
    is_mech = ctx.is_clockwork
    frame_mat = "ul_brass" if is_mech else "ul_steel_dark"

    box(ctx, "UL_wb_top_slab", (wx, wy, wz + 1.07), (3.30, 1.24, 0.06), "ul_wood", g, bevel=0.010, uv=0.95)
    box(ctx, "UL_wb_apron_front", (wx, wy - 0.57, wz + 0.97), (3.24, 0.06, 0.14), frame_mat, g, bevel=0.006)

    # Hộc 2 ngăn kéo ở cánh phải (x ∈ [3.62, 4.62]); cánh trái (x ∈ [1.46, 3.55]) mở thoáng lộ bánh răng ở bản Mech!
    box(ctx, "UL_wb_drawer_cabinet", (wx + 1.06, wy, wz + 0.56), (1.02, 1.12, 0.82), "ul_wood", g, bevel=0.008)
    for di, dz in enumerate((wz + 0.74, wz + 0.38)):
        box(ctx, f"UL_wb_drawer_front_{di}", (wx + 1.06, wy - 0.57, dz), (0.88, 0.04, 0.30), frame_mat, g, bevel=0.004)
        box(ctx, f"UL_wb_drawer_pull_{di}", (wx + 1.06, wy - 0.60, dz), (0.22, 0.03, 0.03), "ul_brass", g, bevel=0.003)

    if not is_mech:
        box(ctx, "UL_wb_lower_shelf", (wx - 0.52, wy, wz + 0.24), (2.06, 1.10, 0.05), "ul_wood", g, bevel=0.006)
    else:
        # Khung giằng đồng mảnh dưới khoang bánh răng gầm bàn (không che 3 bánh răng `CW_g_wb1..3`!)
        box(ctx, "UL_wb_cw_bottom_rail_F", (wx - 0.52, wy - 0.56, wz + 0.12), (2.10, 0.06, 0.06), "ul_brass", g, bevel=0.004)
        box(ctx, "UL_wb_cw_bottom_rail_B", (wx - 0.52, wy + 0.56, wz + 0.12), (2.10, 0.06, 0.06), "ul_brass", g, bevel=0.004)

    for li, (lx, ly) in enumerate((
        (wx - 1.58, wy - 0.56), (wx + 1.58, wy - 0.56),
        (wx - 1.58, wy + 0.56), (wx + 1.58, wy + 0.56),
        (wx + 0.52, wy - 0.56), (wx + 0.52, wy + 0.56),
    )):
        box(ctx, f"UL_wb_leg_{li}", (lx, ly, wz + 0.52), (0.075, 0.075, 1.04), frame_mat, g, bevel=0.005)

    z_top = wz + 1.10  # Mặt bàn cao 2,10 m

    # 1) Sculpt Bình chuông lửa trong suốt phóng lớn ~1,6× (`cao 1,48 m, Ø 0,88 m`)
    p_jar = find_sculpt_path(ctx, ("e8b_flame_bell_jar", "flame_bell_jar", "bell_jar"))
    jar_ob = (
        import_flame_bell_jar_sculpt(ctx, p_jar, "UL_flame_bell_jar_0", target_height=1.48, max_tris=24000)
        if p_jar is not None
        else build_flame_bell_jar_fallback(ctx, "UL_flame_bell_jar_0")
    )
    jar_ob.rotation_mode = "XYZ"
    jar_ob.location = (wx + 0.22, wy + 0.02, z_top)
    # Quay +0.48 rad để mặt đồng hồ đo local -Y nhìn thẳng về camera (+6.8, -7.6) với dot > 0.94!
    jar_ob.rotation_euler = (0.0, 0.0, 0.48)
    jar_ob.parent = g

    # 2) Máy hiện sóng CRT xanh lục + Đầu băng từ 2 cuộn bạc ở cánh trái mặt bàn (quay mặt CRT -Y thẳng về camera!)
    box(ctx, "UL_wb_oscilloscope_body", (wx - 0.88, wy + 0.26, z_top + 0.28), (0.56, 0.50, 0.54), "ul_steel_dark", g, bevel=0.012)
    box(ctx, "UL_wb_oscilloscope_crt", (wx - 0.88, wy - 0.005, z_top + 0.32), (0.34, 0.024, 0.26), "ul_crt", g, bevel=0.003, uv=1.0)
    box(ctx, "UL_wb_tape_deck", (wx - 1.12, wy - 0.24, z_top + 0.09), (0.68, 0.56, 0.18), "ul_wood", g, bevel=0.008)
    for ri, rx_off in enumerate((-1.28, -0.96)):
        lathe(ctx, f"UL_wb_tape_reel_{ri}", [
            (0.0, 0.0), (0.135, 0.0), (0.135, 0.026), (0.0, 0.026)
        ], "ul_chrome", g, segments=22, location=(wx + rx_off, wy - 0.24, z_top + 0.185))

    # 3) Vỏ ốc trắng lớn + cuộn dây thừng/đồng ở cánh phải trước bình chuông lửa đúng 1:1 Concept!
    lathe(ctx, "UL_wb_fossil_shell", [
        (0.0, 0.0), (0.15, 0.02), (0.18, 0.10), (0.12, 0.20), (0.0, 0.24)
    ], "ul_shell_ivory", g, segments=22, location=(wx + 0.68, wy - 0.36, z_top))
    lathe(ctx, "UL_wb_study_coil", [
        (0.08, 0.0), (0.25, 0.0), (0.25, 0.05), (0.13, 0.08), (0.0, 0.08)
    ], "ul_bronze" if not is_mech else "ul_brass", g, segments=26, location=(wx + 1.18, wy - 0.22, z_top))


# ---------------- 6. Liên kết bắt buộc E8-C: Import chỉ-đọc `build_laser_console` ----------------

def build_imported_laser_console(ctx: Ctx, parent: bpy.types.Object, variant: str = "real") -> bpy.types.Object:
    """
    Gọi trực tiếp hàm nguồn chung `klp.build_laser_console(ctx, parent, scale=1.0, variant=variant)`
    từ `E:\\Akunarch\\bin\\scripts\\monuments\\khu9_futuristic_laser_lab_parts.py` (CHỈ-ĐỌC).
    Đặt tựa lưng vào tường hậu-trái (`-X`) tại `CONSOLE_ORIGIN = (-3.65, -1.25, 1.00)` với `yaw = +pi/2`:
      - Lộ trọn 100% bồn trụ kính đứng bên trái, ống kính bán trụ trong suốt, màn hình cong & 3 khoang gầm bánh răng!
      - Xoay nhẹ 2 đạo cụ rời trên mặt bàn (`KL_mech_gloves_0`, `KL_orange_headphones_0`) về phía camera `(+6.8, -7.6)`
        để hướng nhìn đạt `dot > 0.88` (0 chạm bất kỳ bánh răng hay file E8-C nào!).
    """
    console_root = klp.build_laser_console(ctx, parent=parent, scale=1.0, variant=variant)
    console_root.rotation_mode = "XYZ"
    console_root.location = CONSOLE_ORIGIN
    console_root.rotation_euler = (0.0, 0.0, CONSOLE_YAW)

    # Chỉnh góc đặt 2 đạo cụ rời trên đệm bàn hướng thẳng về camera cắt lớp (+6.8, -7.6) của phòng E8-B
    for prop_name in ("KL_mech_gloves_0", "KL_orange_headphones_0"):
        pob = bpy.data.objects.get(prop_name)
        if pob is not None and pob.parent is console_root:
            pob.rotation_mode = "XYZ"
            rx, ry, _ = pob.rotation_euler
            pob.rotation_euler = (rx, ry, -0.68)
    return console_root


# ---------------- Hàm tổng hợp Bản Thật ----------------

def build_full_underground_lab_real(scene: bpy.types.Scene) -> bpy.types.Object:
    mats = build_materials(variant="real")
    ctx = Ctx(scene=scene, mats=mats, is_clockwork=False)
    root = group(ctx, "khu9_underground_lab_root", None)

    p_shell = group(ctx, "part_shell_and_floor", root)
    p_overhead = group(ctx, "part_overhead_and_vault", root)
    p_mezz = group(ctx, "part_mezzanine", root)
    p_gauntlet = group(ctx, "part_gauntlet_rig", root)
    p_workbench = group(ctx, "part_workbench", root)
    p_console = group(ctx, "part_laser_console", root)

    build_cutaway_shell_and_floor(ctx, p_shell)
    build_overhead_beams_ducts_and_vault(ctx, p_overhead)
    build_mezzanine_and_stairs(ctx, p_mezz)
    build_gauntlet_cradle_and_emitter(ctx, p_gauntlet)
    build_right_workbench_and_props(ctx, p_workbench)
    build_imported_laser_console(ctx, p_console, variant="real")
    return root
