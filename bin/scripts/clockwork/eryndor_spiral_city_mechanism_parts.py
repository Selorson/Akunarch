r"""
Akunarch E1-B — Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (`eryndor-spiral-city` / `e1_eryndor_spiral_city`):
BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ `v2` (Chế độ C — `horological_idle`, `8,0 s @ 24 fps`, `0,000° / 0,000 mm` giật).

Tinh chỉnh toàn diện sau vòng tự soi `v1` (đối chiếu `1:1` với `concept_house_e1_eryndor_spiral_city_clockwork_hero.jpg`):
1. Khung bệ thép xám pewter-gunmetal ấm mở giếng trời quanh viền khung dầm (`CW_chassis_body` `2-manifold`) giúp ánh sáng rọi rực rỡ
   vào 16 đại bánh răng đồng vàng 2 tầng (`Ø 9,76 m` & `Ø 7,56 m`) và hệ ống thủy lực đồng đỏ uốn chữ U (`Ø 0,46 m`).
2. Vành tường thành 36 vòm mù liền lạc (`0` cầu thang đè cắt mặt ngoài tường thành), viền gờ đồng thấp `0,36 m` để phơi lộ trọn vẹn
   3 vành Hào Sóng Đồng – Bạc Sâm-panh cuộn ngược chiều & 4 Cầu Vòm Giàn Đồng Cơ Khí.
3. 4 Cổng Hầm Chân Núi vòm tròn bán nguyệt đinh tán đồng thau (`CW_gate_{south,east,north,west}`) thay cho khung cửa chữ nhật.
4. Các tầng núi vòm mù đỡ liền mạch dưới Đường Răng Cưa Xoắn Ốc rộng rãi (`0` cầu cạn mỏng bay lơ lửng), phơi lộ sáng rực
   5 Đại Vành Bánh Răng Hành Tinh xoay ngược chiều nhau & 4 đại bánh răng hoa thị/nan hoa `Ø 2,94 m` ngay dưới chân Sân Đỉnh Tháp (`c1`).
5. 22 Ngôi Nhà Phố Cổ Cơ Khí Hóa (`v2` — tấm giáp mái đồng đỏ hun cổ xen thép tôi xanh ôm phẳng `0,000°` mặt dốc mái, tỉ lệ bề thế
   khớp Silhouette Concept, gắn 22 bánh răng hoa thị đầu hồi xoay + 22 ống khói mũi khoan xoay) & 62 cây thông đồng cổ thanh thoát tròn `360°`.
6. Tháp Đồng Hồ Thiên Văn Gothic Eryndor đá thép xám đen sang trọng tôn bật Mặt Đồng Hồ Vàng Đồng Đông Nam `+X`, Vành Hành Tinh Tháp,
   Chóp Mũi Khoan Thiên Văn Xoắn Đôi & Đài Hỗn Thiên Nghi 2 khung xoay ngược chiều.
"""
from __future__ import annotations

import json
import math
import shutil
import sys
import tempfile
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(HERE), str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import eryndor_parts as ep  # noqa: E402  # CHỈ-ĐỌC
import gear_kit_blender as gk  # noqa: E402
import _eryndor_spiral_clockwork_houses as hkit  # noqa: E402

MM = 0.001

H_FOOT = 32.85
H_TOP = 32.00
Z_CHASSIS_BOT = 0.00
Z_CHASSIS_FLOOR = 0.96
Z_CHASSIS_DECK_BOT = 5.42
Z_CHASSIS_TOP = 5.85

R_OUTER_WALL_OUT = 30.10
R_OUTER_WALL_IN = 28.12
Z_LOWER_QUAY = 11.65

R_CANAL_OUT = 28.11
R_CANAL_IN = 24.45
Z_CANAL_FLOOR = 10.45

Z_TIER2_SHELF = 16.35
R_TIER2_WALL = 14.85
Z_TIER3_SHELF = 21.45
R_TIER3_WALL = 10.75
Z_GALLERY_BOT = 24.72
Z_SUMMIT_PLAZA = 28.75
R_SUMMIT_PLAZA = 7.65

PHI_TRAIL_START = -208.0
PHI_TRAIL_END = +366.5
R_TRAIL_START = 19.15
SUMMIT_GATE_LEFT_DEG = -19.5
SUMMIT_GATE_RIGHT_DEG = +6.5


def wrap_deg(deg: float) -> float:
    return (deg + 180.0) % 360.0 - 180.0


def ang_diff_deg(a: float, b: float) -> float:
    return abs(wrap_deg(a - b))


def trail_pose_mech(u: float) -> tuple[float, float, float]:
    uc = max(0.0, min(1.0, float(u)))
    phi = PHI_TRAIL_START + (PHI_TRAIL_END - PHI_TRAIL_START) * uc
    z0_tr = Z_LOWER_QUAY + 0.16
    p_z = 0.88 * uc + 0.12 * (uc ** 0.82)
    z = z0_tr + (Z_SUMMIT_PLAZA - z0_tr) * p_z
    p_r = uc ** 1.32
    r_base = R_TRAIL_START + (8.85 - R_TRAIL_START) * p_r
    if uc > 0.982:
        t_end = (uc - 0.982) / 0.018
        t_es = t_end * t_end * (3.0 - 2.0 * t_end)
        r = r_base * (1.0 - t_es) + (R_SUMMIT_PLAZA - 0.22 - 0.84) * t_es
    else:
        r = r_base
    return phi, r, z


# ---------------- 0. Bảng Vật Liệu Kim Khí Chế Tác Đồng Hồ Sáng Rõ (`metallic = 0.70..0.82 <= 0.90`) ----------------

def _build_horological_window_mat(mat_name: str = "CW_window_warm", emit_strength: float = 0.44) -> bpy.types.Material:
    emit_strength = min(float(emit_strength), 0.46)
    tdir = kit.POLY_DIR / "textures" / "metal_plate_02"
    res = 512
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rough = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, res, dtype=np.float32), np.linspace(0.0, 1.0, res, dtype=np.float32), indexing="ij")
    pane_x = np.minimum((xx * 4.0) % 1.0, 1.0 - ((xx * 4.0) % 1.0))
    pane_y = np.minimum((yy * 4.0) % 1.0, 1.0 - ((yy * 4.0) % 1.0))
    rr_c = np.hypot(xx - 0.5, yy - 0.5)
    ring_mullion = np.abs(rr_c - 0.30) < 0.024
    brass_mask = ((pane_x < 0.048) | (pane_y < 0.048) | ring_mullion).astype(np.float32)
    glow = np.exp(-(((xx - 0.5) / 0.44) ** 2 + ((yy - 0.42) / 0.48) ** 2))
    mottle = 0.88 + 0.22 * (diff[:, :, 0] - float(np.mean(diff[:, :, 0])))

    warm_hi = np.array([1.00, 0.74, 0.28], dtype=np.float32)
    warm_lo = np.array([0.84, 0.44, 0.12], dtype=np.float32)
    brass_col = np.array([0.68, 0.48, 0.18], dtype=np.float32)

    glass = (warm_lo[None, None, :] * (1.0 - 0.68 * glow[:, :, None]) + warm_hi[None, None, :] * (0.68 * glow[:, :, None])) * mottle[:, :, None]
    col = np.clip(glass * (1.0 - brass_mask[:, :, None]) + brass_col[None, None, :] * brass_mask[:, :, None], 0.03, 1.0)
    emit_arr = np.clip(glass * (1.0 - 0.90 * brass_mask[:, :, None]), 0.0, 1.0)

    ao = 1.0 - 0.28 * brass_mask[:, :, None]
    r_val = np.clip(0.18 + 0.24 * rough + 0.18 * brass_mask[:, :, None], 0.14, 0.75)
    met = 0.10 + 0.65 * brass_mask[:, :, None]
    orm = np.concatenate([ao, r_val, met], axis=2).astype(np.float32)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    emit_img = kit.save_np_img(emit_arr, kit.BAKED_DIR / f"{mat_name}_emit.jpg", is_data=False)
    return kit.make_principled_gltf_material(
        mat_name, col_img, orm_img, nor_img, normal_strength=0.55, emit_img=emit_img, emit_strength=emit_strength
    )


def build_horological_materials() -> dict[str, bpy.types.Material]:
    ph = kit.build_polyhaven_gltf_material
    # Thép pewter-gunmetal ấm xám phay xước chuẩn đồng hồ cơ (không ám xanh tím!)
    gunmetal = ph(
        "CW_gunmetal_steel", "metal_plate_02",
        base_override_linear=(0.24, 0.255, 0.285), metallic=0.72,
        rough_scale=0.38, rough_bias=0.04, contrast=1.22, ao_strength=0.52, res=1024,
    )
    tower_trim_steel = ph(
        "CW_tower_trim_steel", "metal_plate_02",
        base_override_linear=(0.33, 0.35, 0.39), metallic=0.74,
        rough_scale=0.34, rough_bias=0.03, contrast=1.18, ao_strength=0.46, res=512,
    )
    blued_armor_roof = ph(
        "CW_blued_armor_roof", "metal_plate_02",
        base_override_linear=(0.19, 0.23, 0.29), metallic=0.76,
        rough_scale=0.32, rough_bias=0.03, contrast=1.24, ao_strength=0.48, res=1024,
    )
    copper_roof_armor = ph(
        "CW_copper_roof_armor", "rusty_metal_sheet",
        base_override_linear=(0.56, 0.25, 0.14), metallic=0.76,
        rough_scale=0.33, rough_bias=0.03, contrast=1.22, ao_strength=0.50, res=1024,
    )
    pine_copper_dark = ph(
        "CW_pine_copper_dark", "rusty_metal_04",
        base_override_linear=(0.44, 0.20, 0.10), metallic=0.76,
        rough_scale=0.36, rough_bias=0.03, contrast=1.26, ao_strength=0.55, res=512,
    )
    steel_deck = ph(
        "CW_steel_deck", "metal_plate_02",
        base_override_linear=(0.32, 0.34, 0.38), metallic=0.72,
        rough_scale=0.36, rough_bias=0.04, normal_strength=0.45, contrast=1.16, ao_strength=0.44, res=1024,
    )
    steel_bright = ph(
        "CW_steel_bright", "metal_plate_02",
        base_override_linear=(0.62, 0.64, 0.68), metallic=0.78,
        rough_scale=0.25, rough_bias=0.02, contrast=1.14, ao_strength=0.40, res=512,
    )
    brass_gold = ph(
        "CW_brass_gold", "metal_plate_02",
        base_override_linear=(0.90, 0.67, 0.25), metallic=0.80,
        rough_scale=0.28, rough_bias=0.03, contrast=1.16, ao_strength=0.45, res=1024,
    )
    brass_warm = ph(
        "CW_brass_warm", "rusty_metal_03",
        base_override_linear=(0.76, 0.54, 0.21), metallic=0.77,
        rough_scale=0.33, rough_bias=0.04, contrast=1.16, ao_strength=0.48, res=512,
    )
    copper_pipe = ph(
        "CW_copper_pipe", "metal_plate_02",
        base_override_linear=(0.82, 0.40, 0.19), metallic=0.80,
        rough_scale=0.27, rough_bias=0.02, contrast=1.18, ao_strength=0.44, res=512,
    )
    aged_bronze = ph(
        "CW_aged_bronze", "rusty_metal_04",
        base_override_linear=(0.38, 0.29, 0.18), metallic=0.74,
        rough_scale=0.39, rough_bias=0.04, contrast=1.18, ao_strength=0.52, res=512,
    )
    wave_teal_steel = ph(
        "CW_wave_teal_steel", "metal_plate_02",
        base_override_linear=(0.42, 0.52, 0.56), metallic=0.76,
        rough_scale=0.24, rough_bias=0.02, contrast=1.18, ao_strength=0.38, res=512,
    )
    portal_dark = ph(
        "CW_portal_dark", "metal_plate_02",
        base_override_linear=(0.025, 0.028, 0.035), metallic=0.22,
        rough_scale=0.92, rough_bias=0.05, contrast=1.05, res=256,
    )
    dial_enamel = ph(
        "CW_dial_enamel", "rusty_metal_04",
        base_override_linear=(0.14, 0.11, 0.06), metallic=0.72,
        rough_scale=0.34, rough_bias=0.03, res=512,
    )
    dial_gilt = ph(
        "CW_dial_gilt", "metal_plate_02",
        base_override_linear=(1.00, 0.82, 0.36), metallic=0.76,
        rough_scale=0.22, rough_bias=0.02, contrast=0.80, res=512,
    )
    window_warm = _build_horological_window_mat("CW_window_warm", emit_strength=0.44)

    return {
        "gunmetal": gunmetal,
        "tower_trim_steel": tower_trim_steel,
        "blued_armor_roof": blued_armor_roof,
        "copper_roof_armor": copper_roof_armor,
        "pine_copper_dark": pine_copper_dark,
        "steel_deck": steel_deck,
        "steel_bright": steel_bright,
        "brass_gold": brass_gold,
        "brass_warm": brass_warm,
        "copper_pipe": copper_pipe,
        "aged_bronze": aged_bronze,
        "wave_teal_steel": wave_teal_steel,
        "portal_dark": portal_dark,
        "dial_enamel": dial_enamel,
        "dial_gilt": dial_gilt,
        "window_warm": window_warm,
    }


def build_tower_clockwork_materials(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    """Vật liệu Tháp Đồng Hồ Gothic: thân thép gunmetal xám đen sang trọng + gờ thép sáng để tôn bật mặt số vàng đồng & Hỗn Thiên Nghi!"""
    return {
        "basalt": mats["blued_armor_roof"],
        "basalt_trim": mats["tower_trim_steel"],
        "slate": mats["gunmetal"],
        "brass": mats["brass_gold"],
        "bronze": mats["brass_gold"],
        "iron": mats["gunmetal"],
        "enamel": mats["dial_enamel"],
        "glass": mats["window_warm"],
        "oak": mats["aged_bronze"],
        "cedar": mats["copper_roof_armor"],
        "limestone": mats["steel_deck"],
        "frost": mats["tower_trim_steel"],
        "limestone_step": mats["brass_warm"],
        "granite": mats["gunmetal"],
        "wool_red": mats["copper_roof_armor"],
        "wool_white": mats["brass_gold"],
        "wax": mats["brass_gold"],
        "gilt": mats["dial_gilt"],
    }


# ---------------- 1. Khối Đặc Lưới Trực Giao 3D `2-Manifold` (`CW_chassis_body`) Mở Giếng Sáng & Đường Ống Đồng Đỏ ----------------

def _build_voxel_solid(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    xs: list[float],
    ys: list[float],
    zs: list[float],
    occ_fn,
    mat_top: str,
    mat_side: str,
    parent: bpy.types.Object,
    uv_scale: float = 0.20,
) -> bpy.types.Object:
    nx, ny, nz = len(xs) - 1, len(ys) - 1, len(zs) - 1
    occ = [
        [
            [
                bool(occ_fn(0.5 * (xs[ix] + xs[ix + 1]), 0.5 * (ys[iy] + ys[iy + 1]), 0.5 * (zs[iz] + zs[iz + 1])))
                for ix in range(nx)
            ]
            for iy in range(ny)
        ]
        for iz in range(nz)
    ]
    bm = bmesh.new()
    vmap: dict[tuple[int, int, int], bmesh.types.BMVert] = {}

    def gv(ix: int, iy: int, iz: int) -> bmesh.types.BMVert:
        k = (ix, iy, iz)
        if k not in vmap:
            vmap[k] = bm.verts.new((xs[ix], ys[iy], zs[iz]))
        return vmap[k]

    for iz in range(nz):
        for iy in range(ny):
            for ix in range(nx):
                if not occ[iz][iy][ix]:
                    continue
                if iz == nz - 1 or not occ[iz + 1][iy][ix]:
                    bm.faces.new((gv(ix, iy, iz + 1), gv(ix + 1, iy, iz + 1), gv(ix + 1, iy + 1, iz + 1), gv(ix, iy + 1, iz + 1))).material_index = 0
                if iz == 0 or not occ[iz - 1][iy][ix]:
                    bm.faces.new((gv(ix, iy, iz), gv(ix, iy + 1, iz), gv(ix + 1, iy + 1, iz), gv(ix + 1, iy, iz))).material_index = 1
                if iy == 0 or not occ[iz][iy - 1][ix]:
                    bm.faces.new((gv(ix, iy, iz), gv(ix + 1, iy, iz), gv(ix + 1, iy, iz + 1), gv(ix, iy, iz + 1))).material_index = 1
                if iy == ny - 1 or not occ[iz][iy + 1][ix]:
                    bm.faces.new((gv(ix + 1, iy + 1, iz), gv(ix, iy + 1, iz), gv(ix, iy + 1, iz + 1), gv(ix + 1, iy + 1, iz + 1))).material_index = 1
                if ix == 0 or not occ[iz][iy][ix - 1]:
                    bm.faces.new((gv(ix, iy + 1, iz), gv(ix, iy, iz), gv(ix, iy, iz + 1), gv(ix, iy + 1, iz + 1))).material_index = 1
                if ix == nx - 1 or not occ[iz][iy][ix + 1]:
                    bm.faces.new((gv(ix + 1, iy, iz), gv(ix + 1, iy + 1, iz), gv(ix + 1, iy + 1, iz + 1), gv(ix + 1, iy, iz + 1))).material_index = 1

    return hkit.finalize_bmesh_object(scene, mats_dict, bm, [mat_top, mat_side], name, parent, uv_scale=uv_scale, rot_mode="XYZ")


def build_chassis_conduits_and_plaques(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    mon: bpy.types.Object,
) -> None:
    # 1) Khung hộp bệ thép mở giếng sáng trên sàn chu vi (`z = 5.42..5.85 m`) để ánh nắng rọi thẳng vào 16 đại bánh răng vàng đồng!
    grid_1d = sorted({
        -H_FOOT, -32.35, -H_TOP, -31.22, -30.72,
        -27.20, -21.20, -16.00, -15.20, -9.20, -0.45, +0.45, +9.20, +15.20, +16.00, +21.20, +27.20,
        +30.72, +31.22, +H_TOP, +32.35, +H_FOOT,
    })
    zs_c = [Z_CHASSIS_BOT, 0.50, Z_CHASSIS_FLOOR, Z_CHASSIS_DECK_BOT, Z_CHASSIS_TOP]

    def occ_chassis(x: float, y: float, z: float) -> bool:
        ax, ay = abs(x), abs(y)
        if z < 0.50:
            return ax <= H_FOOT and ay <= H_FOOT
        if z < Z_CHASSIS_FLOOR:
            return ax <= 32.35 and ay <= 32.35
        if z > Z_CHASSIS_DECK_BOT:
            if ax > H_TOP or ay > H_TOP:
                return False
            # Giữ dầm khung viền ngoài (30.72..32.00), các dầm giằng ngang qua cột và nền tròn R <= 28.4 m đỡ tường thành,
            # KHOÉT HỞ các ô giếng trời ở 4 góc & 4 sườn ngoài để ánh sáng trời chiếu rực toàn bộ 16 đại bánh răng bên dưới!
            if ax >= 30.72 or ay >= 30.72:
                return True
            if ax <= 0.45 or ay <= 0.45 or (15.20 <= ax <= 16.00) or (15.20 <= ay <= 16.00):
                return True
            if (x * x + y * y) <= (28.35 * 28.35):
                return True
            return False
        # Vùng khoang máy hở (0.96 -> 5.42 m):
        if ax <= 9.20 and ay <= 9.20:
            return True
        if (30.72 <= ax <= H_TOP) and (30.72 <= ay <= H_TOP):
            return True
        on_x_rim = (31.22 <= ax <= H_TOP) and (ay <= H_TOP)
        on_y_rim = (31.22 <= ay <= H_TOP) and (ax <= H_TOP)
        if on_x_rim and (ay <= 0.45 or (15.20 <= ay <= 16.00)):
            return True
        if on_y_rim and (ax <= 0.45 or (15.20 <= ax <= 16.00)):
            return True
        return False

    _build_voxel_solid(scene, mats, "CW_chassis_body", grid_1d, grid_1d, zs_c, occ_chassis, "steel_deck", "gunmetal", mon)

    # 2) Hệ ống dẫn thủy lực đồng đỏ đường kính lớn (`Ø 0.46 m`) uốn chữ U kép nổi bật ngay sát 4 mặt sườn hở (`CW_copper_conduits`)
    bm_pipe = bmesh.new()
    bay_spans = ((-29.40, -17.10), (+17.10, +29.40))
    for face_tag in ("SW", "SE", "NE", "NW"):
        for s0, s1 in bay_spans:
            for p_tier, (z_run, d_perp, r_p) in enumerate(((1.66, 30.86, 0.23), (1.18, 31.12, 0.21))):
                s_in0 = s0 + p_tier * 0.72
                s_in1 = s1 - p_tier * 0.72
                len_h = s_in1 - s_in0
                smid = 0.5 * (s_in0 + s_in1)
                h_drop = Z_CHASSIS_DECK_BOT - z_run

                if face_tag in ("SW", "NE"):
                    y_c = -d_perp if face_tag == "SW" else +d_perp
                    M_h = Matrix.Translation((smid, y_c, z_run)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y")
                    hkit.add_closed_lathe(bm_pipe, M_h, [(0.0, -0.5 * len_h), (r_p, -0.5 * len_h), (r_p, 0.5 * len_h), (0.0, 0.5 * len_h)], 16, 0)
                    for xf in (s_in0 + 1.8, smid, s_in1 - 1.8):
                        M_fl = Matrix.Translation((xf, y_c, z_run)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y")
                        hkit.add_closed_lathe(bm_pipe, M_fl, [(0.0, -0.10), (r_p + 0.10, -0.10), (r_p + 0.10, 0.10), (0.0, 0.10)], 16, 1, smooth=False)
                    for x_end in (s_in0, s_in1):
                        M_v = Matrix.Translation((x_end, y_c, z_run))
                        hkit.add_closed_lathe(bm_pipe, M_v, [(0.0, -r_p), (r_p * 1.15, -r_p), (r_p, 0.18), (r_p, h_drop), (0.0, h_drop)], 16, 0)
                        hkit.add_closed_lathe(bm_pipe, M_v, [(0.0, h_drop - 0.20), (r_p + 0.11, h_drop - 0.20), (r_p + 0.11, h_drop - 0.02), (0.0, h_drop - 0.02)], 16, 1, smooth=False)
                else:
                    x_c = +d_perp if face_tag == "SE" else -d_perp
                    M_h = Matrix.Translation((x_c, smid, z_run)) @ Matrix.Rotation(-0.5 * math.pi, 4, "X")
                    hkit.add_closed_lathe(bm_pipe, M_h, [(0.0, -0.5 * len_h), (r_p, -0.5 * len_h), (r_p, 0.5 * len_h), (0.0, 0.5 * len_h)], 16, 0)
                    for yf in (s_in0 + 1.8, smid, s_in1 - 1.8):
                        M_fl = Matrix.Translation((x_c, yf, z_run)) @ Matrix.Rotation(-0.5 * math.pi, 4, "X")
                        hkit.add_closed_lathe(bm_pipe, M_fl, [(0.0, -0.10), (r_p + 0.10, -0.10), (r_p + 0.10, 0.10), (0.0, 0.10)], 16, 1, smooth=False)
                    for y_end in (s_in0, s_in1):
                        M_v = Matrix.Translation((x_c, y_end, z_run))
                        hkit.add_closed_lathe(bm_pipe, M_v, [(0.0, -r_p), (r_p * 1.15, -r_p), (r_p, 0.18), (r_p, h_drop), (0.0, h_drop)], 16, 0)
                        hkit.add_closed_lathe(bm_pipe, M_v, [(0.0, h_drop - 0.20), (r_p + 0.11, h_drop - 0.20), (r_p + 0.11, h_drop - 0.02), (0.0, h_drop - 0.02)], 16, 1, smooth=False)

    hkit.finalize_bmesh_object(scene, mats, bm_pipe, ["copper_pipe", "brass_gold"], "CW_copper_conduits", mon, uv_scale=0.65, rot_mode="XYZ")

    # 3) 4 Bảng đồng trơn không chữ (`CW_blank_plaques` — Luật L4)
    bm_plq = bmesh.new()
    for px, py, rz in (
        (0.0, -H_TOP - 0.04, 0.0),
        (H_TOP + 0.04, 0.0, 0.5 * math.pi),
        (0.0, H_TOP + 0.04, math.pi),
        (-H_TOP - 0.04, 0.0, -0.5 * math.pi),
    ):
        hkit.add_disjoint_box(bm_plq, (px, py, 5.64), (3.80, 0.08, 0.28), mat_idx=0, rot_xyz=(0.0, 0.0, rz))
        hkit.add_disjoint_box(bm_plq, (px, py, 5.64), (3.56, 0.11, 0.20), mat_idx=1, rot_xyz=(0.0, 0.0, rz))
    hkit.finalize_bmesh_object(scene, mats, bm_plq, ["aged_bronze", "brass_warm"], "CW_blank_plaques", mon, uv_scale=0.8, rot_mode="XYZ")


# ---------------- 2. Tường Thành 36 Vòm Mù Liền Lạc, Hào Sóng Đồng – Bạc Sâm-Panh & 4 Cầu Vòm Giàn Đồng ----------------

def _build_blind_arch_torus_solid(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    name: str,
    r_out: float,
    r_in: float,
    z_bot: float,
    z_top: float,
    n_arches: int,
    recess_d: float,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    sub = 10
    tot = n_arches * sub
    bm = bmesh.new()
    h_wall = z_top - z_bot
    z_plinth = z_bot + 0.48
    z_spring = z_bot + h_wall * 0.58
    z_arch_crown = z_bot + h_wall * 0.86
    z_cornice = z_top - 0.24

    loops = []
    bay_flags = []
    for s in range(tot):
        u = ((s % sub) + 0.5) / float(sub)
        ang = 2.0 * math.pi * s / float(tot)
        ca, sa = math.cos(ang), math.sin(ang)
        in_bay = 0.18 <= u <= 0.82
        if in_bay:
            ub = (u - 0.18) / 0.64
            z_so = z_spring + (z_arch_crown - z_spring) * math.sin(math.pi * ub)
            r_mid_face = r_out - recess_d
        else:
            z_so = z_arch_crown
            r_mid_face = r_out + 0.05

        prof = [
            (r_in, z_bot),
            (r_out + 0.10, z_bot),
            (r_out + 0.10, z_plinth),
            (r_mid_face, z_plinth + 0.04),
            (r_mid_face, z_so),
            (r_out + 0.05, z_so + 0.04),
            (r_out + 0.05, z_cornice),
            (r_out + 0.14, z_cornice + 0.04),
            (r_out + 0.14, z_top),
            (r_in, z_top),
        ]
        loops.append([bm.verts.new((rr * ca, rr * sa, zz)) for rr, zz in prof])
        bay_flags.append(in_bay)

    m_pts = len(loops[0])
    for s in range(tot):
        sn = (s + 1) % tot
        la, lb = loops[s], loops[sn]
        is_bay_seg = bay_flags[s] and bay_flags[sn]
        for k in range(m_pts):
            kn = (k + 1) % m_pts
            fc = bm.faces.new((la[k], lb[k], lb[kn], la[kn]))
            if k in (6, 7):
                fc.material_index = 2
            elif k == 8:
                fc.material_index = 3
            elif k == 3 and is_bay_seg:
                fc.material_index = 1
            else:
                fc.material_index = 0

    return hkit.finalize_bmesh_object(
        scene, mats, bm, ["gunmetal", "blued_armor_roof", "brass_warm", "steel_deck"],
        name, parent, uv_scale=0.25, rot_mode="XYZ",
    )


def _append_low_brass_coping_or_balustrade(
    bm: bmesh.types.BMesh,
    radius: float,
    deg0: float,
    deg1: float,
    z_base: float,
    height: float = 0.42,
) -> None:
    arc_len = abs(math.radians(deg1 - deg0)) * radius
    if arc_len < 0.70:
        return
    n_seg = max(3, int(round(arc_len / 1.05)))
    for z_lo, z_hi, hw, m_idx in ((0.01, 0.12, 0.15, 0), (height - 0.10, height, 0.17, 1)):
        rings = []
        for i in range(n_seg + 1):
            th = math.radians(deg0 + (deg1 - deg0) * (i / float(n_seg)))
            ca, sa = math.cos(th), math.sin(th)
            rings.append([
                bm.verts.new(((radius - hw) * ca, (radius - hw) * sa, z_base + z_lo)),
                bm.verts.new(((radius + hw) * ca, (radius + hw) * sa, z_base + z_lo)),
                bm.verts.new(((radius + hw) * ca, (radius + hw) * sa, z_base + z_hi)),
                bm.verts.new(((radius - hw) * ca, (radius - hw) * sa, z_base + z_hi)),
            ])
        for i in range(n_seg):
            a, b = rings[i], rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((a[k], b[k], b[kn], a[kn])).material_index = m_idx
        bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0])).material_index = m_idx
        bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3])).material_index = m_idx

    n_bal = max(2, int(round(arc_len / 0.56)))
    for j in range(n_bal + 1):
        deg = deg0 + (deg1 - deg0) * (j / float(n_bal))
        th = math.radians(deg)
        is_pier = j in (0, n_bal) or (j % 6 == 0)
        bw = 0.24 if is_pier else 0.10
        h_b = max(0.08, height - 0.23)
        hkit.add_disjoint_box(
            bm,
            (radius * math.cos(th), radius * math.sin(th), z_base + 0.125 + 0.5 * h_b),
            (bw, bw, h_b),
            mat_idx=1 if is_pier else 0,
            rot_xyz=(0.0, 0.0, th),
        )


def build_outer_wall_canal_waves_and_bridges(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> list[tuple[bpy.types.Object, dict]]:
    # 1) Tường thành 36 vòm mù `CW_outer_curtain_wall` liền lạc 360° đúng chuẩn Concept
    _build_blind_arch_torus_solid(
        scene, mats, "CW_outer_curtain_wall",
        R_OUTER_WALL_OUT, R_OUTER_WALL_IN, Z_CHASSIS_TOP, Z_LOWER_QUAY,
        n_arches=36, recess_d=0.44, parent=mon,
    )

    # Gờ lan can đồng thấp `0.38 m` chạy tròn 360° trên đỉnh vành tường thành 36 vòm mù (0 nhà đè lên tường thành như Bản thật!),
    # chỉ mở 4 nhịp nghỉ tại đúng 4 Cầu Vòm Tứ Phương (-45°, +45°, +135°, -135°)
    bm_ob = bmesh.new()
    _append_low_brass_coping_or_balustrade(bm_ob, 29.84, -130.5, -49.5, Z_LOWER_QUAY, height=0.38)
    _append_low_brass_coping_or_balustrade(bm_ob, 29.84, -40.5, +40.5, Z_LOWER_QUAY, height=0.38)
    _append_low_brass_coping_or_balustrade(bm_ob, 29.84, +49.5, +130.5, Z_LOWER_QUAY, height=0.38)
    _append_low_brass_coping_or_balustrade(bm_ob, 29.84, +139.5, +220.5, Z_LOWER_QUAY, height=0.38)

    hkit.finalize_bmesh_object(scene, mats, bm_ob, ["gunmetal", "brass_warm"], "CW_outer_balustrade", mon, uv_scale=0.35, rot_mode="XYZ")

    # 2) Máng hào đồng & bờ kè trong `CW_canal_trough` (`2-manifold` Torus)
    bm_ct = bmesh.new()
    n_ct = 144
    ct_loops = []
    for s in range(n_ct):
        th = 2.0 * math.pi * s / float(n_ct)
        ca, sa = math.cos(th), math.sin(th)
        prof_ct = [
            (13.80, 9.80),
            (R_CANAL_OUT, 9.80),
            (R_CANAL_OUT, Z_LOWER_QUAY - 0.04),
            (R_CANAL_OUT - 0.16, Z_LOWER_QUAY - 0.04),
            (R_CANAL_OUT - 0.16, Z_CANAL_FLOOR),
            (R_CANAL_IN, Z_CANAL_FLOOR),
            (R_CANAL_IN, 11.04),
            (23.46, 11.04),
            (23.46, 11.52),
            (24.12, 11.52),
            (24.12, Z_LOWER_QUAY),
            (13.80, Z_LOWER_QUAY),
        ]
        ct_loops.append([bm_ct.verts.new((rr * ca, rr * sa, zz)) for rr, zz in prof_ct])
    m_ct = len(ct_loops[0])
    for s in range(n_ct):
        sn = (s + 1) % n_ct
        la, lb = ct_loops[s], ct_loops[sn]
        for k in range(m_ct):
            kn = (k + 1) % m_ct
            fc = bm_ct.faces.new((la[k], lb[k], lb[kn], la[kn]))
            if k == 4:
                fc.material_index = 2
            elif k in (5, 6, 7, 8, 9):
                fc.material_index = 1
            elif k == 10:
                fc.material_index = 3
            else:
                fc.material_index = 0
    hkit.finalize_bmesh_object(
        scene, mats, bm_ct, ["gunmetal", "brass_warm", "wave_teal_steel", "steel_deck"],
        "CW_canal_trough", mon, uv_scale=0.22, rot_mode="XYZ",
    )

    # 3) 3 Vành Hào Sóng Đồng Vàng & Bạc Sâm-panh Chạm Nổi (`CW_canal_wave_ring_0..2`, mỗi vành `2-manifold` Torus!)
    wave_objs: list[tuple[bpy.types.Object, dict]] = []
    osc_list = [o for o in spec["oscillations"] if o["part"].startswith("CW_canal_wave_ring_")]
    for w_idx, w_cfg in enumerate(osc_list):
        wnm = w_cfg["part"]
        ri = float(w_cfg["r_in_m"])
        ro = float(w_cfg["r_out_m"])
        rm = 0.5 * (ri + ro)
        bm_w = bmesh.new()
        n_w = 180
        n_crests = 28 + w_idx * 6
        w_loops = []
        for s in range(n_w):
            ang = 2.0 * math.pi * s / float(n_w)
            ca, sa = math.cos(ang), math.sin(ang)
            crest = 0.16 * (0.5 + 0.5 * math.sin(n_crests * ang + w_idx * 1.3)) ** 1.25
            sway_r = 0.09 * math.cos(n_crests * ang)
            prof_w = [
                (ri + sway_r, -0.15),
                (ro + sway_r, -0.15),
                (ro + sway_r, 0.04 + 0.50 * crest),
                (rm + sway_r, 0.10 + crest),
                (ri + sway_r, 0.04 + 0.50 * crest),
            ]
            w_loops.append([bm_w.verts.new((rr * ca, rr * sa, zz)) for rr, zz in prof_w])
        for s in range(n_w):
            sn = (s + 1) % n_w
            la, lb = w_loops[s], w_loops[sn]
            mod_c = ((s * n_crests) // n_w) % 3
            for k in range(5):
                kn = (k + 1) % 5
                fc = bm_w.faces.new((la[k], lb[k], lb[kn], la[kn]))
                if k in (2, 3):
                    fc.material_index = 0 if mod_c == 0 else (1 if mod_c == 1 else 2)
                else:
                    fc.material_index = 3
        w_ob = hkit.finalize_bmesh_object(
            scene, mats, bm_w, ["brass_gold", "steel_bright", "wave_teal_steel", "aged_bronze"],
            wnm, root, uv_scale=0.38, location=(0.0, 0.0, float(w_cfg["base_z_m"])), rot_mode="QUATERNION",
        )
        wave_objs.append((w_ob, w_cfg))

    # 4) 4 Cầu Vòm Giàn Đồng Cơ Khí Tứ Phương (`CW_bridge_{south,east,north,west}` tại `-45°, +45°, +135°, -135°` đúng như Bản thật!)
    for bname, bdeg in (("south", -45.0), ("east", +45.0), ("north", +135.0), ("west", -135.0)):
        bm_br = bmesh.new()
        th = math.radians(bdeg)
        R_z = Matrix.Rotation(th, 3, "Z")
        n_sp = 18
        r0_b, r1_b = 24.08, 28.25
        hw_b = 1.72
        arch_rings = []
        for i in range(n_sp + 1):
            u = i / float(n_sp)
            rr = r0_b + (r1_b - r0_b) * u
            arch_rise = math.sin(math.pi * u)
            z_soffit = 11.54 + 0.96 * arch_rise
            z_deck = Z_LOWER_QUAY + 0.06 + 0.78 * arch_rise
            pts_loc = [
                (rr, -hw_b, z_soffit),
                (rr, +hw_b, z_soffit),
                (rr, +hw_b, z_deck),
                (rr, -hw_b, z_deck),
            ]
            arch_rings.append([bm_br.verts.new(R_z @ Vector(p)) for p in pts_loc])
        for i in range(n_sp):
            ra, rb = arch_rings[i], arch_rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                bm_br.faces.new((ra[k], rb[k], rb[kn], ra[kn])).material_index = 2 if k == 2 else 1
        bm_br.faces.new((arch_rings[0][3], arch_rings[0][2], arch_rings[0][1], arch_rings[0][0])).material_index = 0
        bm_br.faces.new((arch_rings[-1][0], arch_rings[-1][1], arch_rings[-1][2], arch_rings[-1][3])).material_index = 0

        # Vòm giàn đồng chạm rỗng + lan can tay vịn đồng vàng + 4 trụ đèn đầu cầu
        for sgn in (-1.0, 1.0):
            for i in range(n_sp):
                um = (i + 0.5) / float(n_sp)
                rrm = r0_b + (r1_b - r0_b) * um
                zm = Z_LOWER_QUAY + 0.06 + 0.78 * math.sin(math.pi * um)
                seg_l = (r1_b - r0_b) / float(n_sp) + 0.035
                slope_br = -math.atan2(0.78 * math.pi * math.cos(math.pi * um), r1_b - r0_b)
                p_top = R_z @ Vector((rrm, sgn * (hw_b - 0.10), zm + 0.72))
                hkit.add_disjoint_box(bm_br, tuple(p_top), (seg_l, 0.17, 0.12), mat_idx=1, rot_xyz=(0.0, slope_br, th))
                p_rib = R_z @ Vector((rrm, sgn * (hw_b + 0.04), 11.56 + 0.96 * math.sin(math.pi * um)))
                hkit.add_disjoint_box(bm_br, tuple(p_rib), (seg_l, 0.11, 0.14), mat_idx=1, rot_xyz=(0.0, slope_br, th))
                if i % 2 == 0:
                    p_bal = R_z @ Vector((rrm, sgn * (hw_b - 0.10), zm + 0.36))
                    hkit.add_disjoint_box(bm_br, tuple(p_bal), (0.13, 0.13, 0.64), mat_idx=1, rot_xyz=(0.0, 0.0, th))
            p_arb = R_z @ Vector((26.22, sgn * 1.94, 12.16))
            hkit.add_disjoint_box(bm_br, tuple(p_arb), (0.28, 0.26, 0.28), mat_idx=1, rot_xyz=(0.0, 0.0, th))
            for r_end in (r0_b + 0.16, r1_b - 0.16):
                p_pr = R_z @ Vector((r_end, sgn * (hw_b - 0.10), Z_LOWER_QUAY + 0.52))
                hkit.add_disjoint_box(bm_br, tuple(p_pr), (0.36, 0.36, 1.04), mat_idx=1, rot_xyz=(0.0, 0.0, th))

        hkit.finalize_bmesh_object(
            scene, mats, bm_br, ["gunmetal", "brass_gold", "steel_deck"],
            f"CW_bridge_{bname}", mon, uv_scale=0.38, rot_mode="XYZ",
        )

    return wave_objs


# ---------------- 3. Núi Thép Phân Tầng, Tường Vòm Đỡ Đường Xoắn Ốc, 4 Cổng Vòm Tròn & Ổ Đại Bánh Răng Đỉnh ----------------

class SpiralEscalatorCurve:
    """Đường cong tham số theo chiều dài cung 3D `s in [0, L]` dọc suốt 1,60 vòng xoắn ốc lên Sân Đỉnh Tháp."""

    def __init__(self, n_samples: int = 360):
        pts = []
        for i in range(n_samples + 1):
            u = i / float(n_samples)
            phi_d, r_v, z_v = trail_pose_mech(u)
            th = math.radians(phi_d)
            pts.append((r_v * math.cos(th), r_v * math.sin(th), z_v))
        arr = np.array(pts, dtype=np.float64)
        diffs = arr[1:] - arr[:-1]
        dls = np.sqrt(np.sum(diffs * diffs, axis=1))
        self.s_cum = np.concatenate([[0.0], np.cumsum(dls)])
        self.total_len = float(self.s_cum[-1])
        self.xs = arr[:, 0]
        self.ys = arr[:, 1]
        self.zs = arr[:, 2]
        yaws = np.arctan2(diffs[:, 1], diffs[:, 0])
        self.yaws = np.unwrap(np.concatenate([yaws, [yaws[-1]]]))

    def sample_s(self, s_m: float) -> tuple[float, float, float, float]:
        sq = min(self.total_len, max(0.0, float(s_m)))
        x = float(np.interp(sq, self.s_cum, self.xs))
        y = float(np.interp(sq, self.s_cum, self.ys))
        z = float(np.interp(sq, self.s_cum, self.zs))
        yaw = float(np.interp(sq, self.s_cum, self.yaws))
        return x, y, z, yaw


def _build_spiral_escalator_step_mesh(scene: bpy.types.Scene, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Đúc 1 bậc Thang Cuốn Cơ Khí nằm ngang `2-manifold` (`dài 0,78 m × rộng 1,62 m × cổ bậc cao 0,23 m`):
    - Giữ mặt bậc PHẲNG NGANG (`pitch = 0°`) suốt hành trình leo xoắn ốc: mỗi bậc cao hơn bậc sau `~9,5 cm` lộ rõ cổ bậc đứng
      và mũi bậc nẹp đồng vàng sáng rực (`x_local = -0.355` là mép mũi bậc hướng xuống dưới dốc!) + 7 rãnh lược chống trượt dọc."""
    bm = bmesh.new()
    # Thân bậc + cổ bậc đứng đặc (`z_local in [-0.20, +0.015]`) che kín tuyệt đối khoảng hở dưới gầm bậc
    hkit.add_disjoint_box(bm, (0.0, 0.0, -0.0925), (0.78, 1.62, 0.215), mat_idx=0)
    # Mặt bậc chống trượt thép xám sáng
    hkit.add_disjoint_box(bm, (0.0, 0.0, +0.028), (0.76, 1.58, 0.024), mat_idx=1)
    # Nẹp mũi bậc đồng vàng nổi bật ở mép bậc lộ ra ngoài (`-X`) & 2 viền an toàn hai bên mép bậc (`±Y`)
    hkit.add_disjoint_box(bm, (-0.352, 0.0, +0.043), (0.056, 1.56, 0.014), mat_idx=2)
    for sy_b in (-0.765, +0.765):
        hkit.add_disjoint_box(bm, (0.01, sy_b, +0.042), (0.68, 0.036, 0.012), mat_idx=2)
    # 7 gân rãnh lược chống trượt chạy dọc chiều tiến của thang cuốn (`+X`)
    for ky in (-0.60, -0.40, -0.20, 0.0, +0.20, +0.40, +0.60):
        hkit.add_disjoint_box(bm, (0.02, ky, +0.043), (0.64, 0.044, 0.010), mat_idx=3)

    ob_tmp = hkit.finalize_bmesh_object(
        scene, mats, bm, ["gunmetal", "steel_deck", "brass_gold", "blued_armor_roof"], "_tpl_spiral_esc_step", None, uv_scale=1.2
    )
    me = ob_tmp.data
    bpy.data.objects.remove(ob_tmp, do_unlink=True)
    return me


def eval_spiral_esc_step_pose(
    curve: SpiralEscalatorCurve,
    step_idx: int,
    n_steps: int,
    u_idle: float,
    active_frac: float = 0.92,
) -> tuple[Vector, Quaternion, Vector]:
    """Tính `(location, rotation_quaternion, scale)` khép kín `0,000 mm` cho bậc thang cuốn `step_idx`:
    - `92%` chu kỳ (`s_cyc <= 0.92`): `~177` bậc nối đuôi khít nhau leo xoắn ốc phẳng ngang (`pitch = 0°`) từ Tấm Lược Chân Núi lên Tấm Lược Sân Đỉnh Tháp!
    - `8%` chu kỳ còn lại (`s_cyc > 0.92`): lặn dưới Tấm Lược Sân Đỉnh vào thẳng trục lõi đặc của `CW_spiral_metal_mountain` (`R = 0`), thu nhỏ ẩn hoàn toàn trong núi thép rồi trồi êm qua Tấm Lược Chân Núi!"""
    L = curve.total_len
    s_cyc = (step_idx / float(n_steps) + u_idle) % 1.0

    if s_cyc <= active_frac:
        w = s_cyc / active_frac
        s_m = w * L
        x, y, z, yaw = curve.sample_s(s_m)
        edge_m = min(s_m, L - s_m)
        sink = 0.0 if edge_m >= 0.85 else 0.145 * (1.0 - edge_m / 0.85)
        sc = 1.0 if edge_m >= 0.26 else (0.03 + 0.97 * (edge_m / 0.26))
        return (
            Vector((x, y, z + 0.036 - sink)),
            Quaternion(Vector((0.0, 0.0, 1.0)), yaw),
            Vector((sc, sc, sc)),
        )

    w_ret = (s_cyc - active_frac) / (1.0 - active_frac)
    x_end, y_end, z_end, yaw_end = curve.sample_s(L)
    x_beg, y_beg, z_beg, yaw_beg = curve.sample_s(0.0)
    z_top_hide = z_end + 0.036 - 0.145
    z_bot_hide = z_beg + 0.036 - 0.145

    if w_ret <= 0.22:
        t1 = w_ret / 0.22
        xr = x_end * (1.0 - t1)
        yr = y_end * (1.0 - t1)
        zr = z_top_hide * (1.0 - t1) + 28.56 * t1
        yaw_r = yaw_end
    elif w_ret <= 0.78:
        t2 = (w_ret - 0.22) / 0.56
        xr, yr = 0.0, 0.0
        zr = 28.56 * (1.0 - t2) + 11.68 * t2
        dyaw = ((yaw_beg - yaw_end + math.pi) % (2.0 * math.pi)) - math.pi
        yaw_r = yaw_end + dyaw * t2
    else:
        t3 = (w_ret - 0.78) / 0.22
        xr = x_beg * t3
        yr = y_beg * t3
        zr = 11.68 * (1.0 - t3) + z_bot_hide * t3
        yaw_r = yaw_beg

    return (
        Vector((xr, yr, zr)),
        Quaternion(Vector((0.0, 0.0, 1.0)), yaw_r),
        Vector((0.03, 0.03, 0.03)),
    )


def build_spiral_mountain_tiers_road_and_summit(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[SpiralEscalatorCurve, list[tuple[bpy.types.Object, int, int]], dict]:
    # 1) Khối Núi Giáp Thép Phân Tầng `CW_spiral_metal_mountain` (`2-manifold` 100%, màu gunmetal xám đen đồng bộ, 0 nón xanh dương!)
    bm_mt = bmesh.new()
    n_ang = 120
    profile_base = [
        (19.05, Z_LOWER_QUAY - 0.15),
        (18.85, 13.40),
        (14.15, Z_TIER2_SHELF - 0.02),
        (13.75, 16.95),
        (13.45, 19.10),
        (10.05, Z_TIER3_SHELF - 0.02),
        (9.75,  22.05),
        (9.35,  23.60),
        (7.45,  Z_GALLERY_BOT - 0.04),
        (2.65,  Z_GALLERY_BOT - 0.02),
        (2.62,  Z_SUMMIT_PLAZA - 0.05),
    ]
    rings_mt = []
    for ir, (r_nom, z_nom) in enumerate(profile_base):
        row = []
        for ia in range(n_ang):
            ang = 2.0 * math.pi * ia / float(n_ang)
            facet = 0.12 * math.cos(12.0 * ang + ir * 0.7) if ir in (1, 4, 7) else 0.02 * math.cos(18.0 * ang)
            rr = r_nom + facet
            row.append(bm_mt.verts.new((rr * math.cos(ang), rr * math.sin(ang), z_nom)))
        rings_mt.append(row)

    bot_c = bm_mt.verts.new((0.0, 0.0, Z_LOWER_QUAY - 0.15))
    top_c = bm_mt.verts.new((0.0, 0.0, Z_SUMMIT_PLAZA - 0.05))
    for ia in range(n_ang):
        ian = (ia + 1) % n_ang
        bm_mt.faces.new((bot_c, rings_mt[0][ian], rings_mt[0][ia])).material_index = 0
        for ir in range(len(rings_mt) - 1):
            fc = bm_mt.faces.new((rings_mt[ir][ia], rings_mt[ir][ian], rings_mt[ir + 1][ian], rings_mt[ir + 1][ia]))
            fc.material_index = 2 if ir in (2, 5, 8) else (1 if ir in (0, 3, 6) else 0)
            fc.smooth = False
        bm_mt.faces.new((top_c, rings_mt[-1][ia], rings_mt[-1][ian])).material_index = 0

    hkit.finalize_bmesh_object(
        scene, mats, bm_mt, ["gunmetal", "steel_deck", "brass_warm"],
        "CW_spiral_metal_mountain", mon, uv_scale=0.22, rot_mode="XYZ",
    )

    # 2) Hệ Tường Vòm Mù Giáp Thép Các Tầng Xoáy Ốc & Vách Đỡ Vòm Dưới Đường Xoắn Ốc (`CW_spiral_tier_walls`)
    grp_tw = kit.create_part_empty(scene, "CW_spiral_tier_walls")
    grp_tw.rotation_mode = "XYZ"
    grp_tw.parent = mon

    _build_blind_arch_torus_solid(
        scene, mats, "CW_tier2_arcade_drum",
        r_out=R_TIER2_WALL, r_in=13.90, z_bot=Z_LOWER_QUAY, z_top=Z_TIER2_SHELF,
        n_arches=28, recess_d=0.36, parent=grp_tw,
    )
    _build_blind_arch_torus_solid(
        scene, mats, "CW_tier3_arcade_drum",
        r_out=R_TIER3_WALL, r_in=9.90, z_bot=17.05, z_top=Z_TIER3_SHELF,
        n_arches=22, recess_d=0.32, parent=grp_tw,
    )

    bm_decks = bmesh.new()
    hkit.add_closed_lathe(
        bm_decks, Matrix.Identity(4),
        [(9.90, 16.76), (14.30, 16.76), (14.30, 17.05), (9.90, 17.05), (9.90, 16.76)],
        72, mat_idx=0, smooth=False,
    )
    hkit.add_closed_lathe(
        bm_decks, Matrix.Identity(4),
        [(7.40, 21.86), (10.25, 21.86), (10.25, 22.10), (7.40, 22.10), (7.40, 21.86)],
        64, mat_idx=0, smooth=False,
    )
    _append_low_brass_coping_or_balustrade(bm_decks, 14.12, -175.0, +175.0, 17.05, height=0.46)
    _append_low_brass_coping_or_balustrade(bm_decks, 10.10, -175.0, +175.0, 22.10, height=0.44)

    # Trụ đỡ vòm đường xoắn ốc tầng dưới & giữa (`zp < 21.40 m`): giữ mặt trên `zp >= 21.40 m` hoàn toàn thông thoáng để phơi lộ 100% Ổ Đại Bánh Răng Thành Cổ Đỉnh Núi & Nhà Phố Tầng 2!
    n_arc_p = 44
    for kp in range(1, n_arc_p):
        up = kp / float(n_arc_p)
        php, rp_c, zp = trail_pose_mech(up)
        if any(ang_diff_deg(php, gd) < 8.5 for gd in (-45.0, +45.0, +135.0, -135.0)):
            continue
        if zp < 16.32:
            z_sup_bot = Z_LOWER_QUAY + 0.02
        elif 16.85 < zp < 21.40:
            z_sup_bot = 16.78 if rp_c - 0.55 < 14.25 else Z_LOWER_QUAY + 0.02
            if z_sup_bot < 16.0 and rp_c - 0.55 <= 15.45:
                continue
        else:
            continue
        h_sup = (zp - 0.42) - z_sup_bot
        if h_sup > 0.30:
            thp = math.radians(php)
            r_pier = rp_c + 0.32
            # Kiểm tra an toàn tuyệt đối không chạm bất kỳ vành bánh răng nào
            if (r_pier - 0.55 <= 15.42 and z_sup_bot < 16.75 and (zp - 0.42) > 16.40):
                continue
            if (r_pier - 0.55 <= 11.48 and z_sup_bot < 21.85 and (zp - 0.42) > 21.50):
                continue
            if r_pier - 0.55 <= 7.68:
                continue
            hkit.add_disjoint_box(
                bm_decks,
                (r_pier * math.cos(thp), r_pier * math.sin(thp), z_sup_bot + 0.5 * h_sup),
                (0.95, 1.05, h_sup),
                mat_idx=2,
                rot_xyz=(0.0, 0.0, thp),
            )

    hkit.finalize_bmesh_object(scene, mats, bm_decks, ["steel_deck", "brass_warm", "gunmetal"], "CW_tier_house_decks", grp_tw, uv_scale=0.30, rot_mode="XYZ")

    # 3) 4 Cổng Hầm Vòm Bán Nguyệt Đúc Mượt + Lưới Song Sắt & Phù Điêu Đá Khóa Vòm Đồng (`CW_gate_{south,east,north,west}`)
    for gname, gdeg in (("south", -45.0), ("east", +45.0), ("north", +135.0), ("west", -135.0)):
        bm_gt = bmesh.new()
        th = math.radians(gdeg)
        R_g = Matrix.Rotation(th, 3, "Z")
        r_g = 19.35
        M_gt = Matrix.Translation(R_g @ Vector((r_g, 0.0, Z_LOWER_QUAY))) @ Matrix.Rotation(th, 4, "Z") @ Matrix.Rotation(0.5 * math.pi, 4, "Y")

        # Khối vòm đá thép nguyên khối khoét cổng bán nguyệt mượt (2-manifold prism extrusion dọc trục hướng tâm!)
        r_open = 1.18
        r_outer = 2.02
        z_sp = 2.45
        n_arc_g = 20
        outer_pts = [(-r_outer, 0.0)]
        for ka in range(n_arc_g + 1):
            ag = math.pi * (1.0 - ka / float(n_arc_g))
            outer_pts.append((r_outer * math.cos(ag), z_sp + r_outer * math.sin(ag)))
        outer_pts.append((+r_outer, 0.0))
        inner_pts = [(+r_open, 0.0)]
        for ka in range(n_arc_g + 1):
            ag = math.pi * (ka / float(n_arc_g))
            inner_pts.append((r_open * math.cos(ag), z_sp + r_open * math.sin(ag)))
        inner_pts.append((-r_open, 0.0))

        # Để đảm bảo đa giác lồi/đơn giản 100% không tự cắt, chia thành 2 cánh trụ + các đốt vòm đồng tâm khít mượt
        for sgn in (-1.0, 1.0):
            p_p = R_g @ Vector((r_g + 0.06, sgn * 1.60, Z_LOWER_QUAY + 1.24))
            hkit.add_disjoint_box(bm_gt, tuple(p_p), (1.36, 0.84, 2.48), mat_idx=0, rot_xyz=(0.0, 0.0, th))
            p_base = R_g @ Vector((r_g + 0.12, sgn * 1.60, Z_LOWER_QUAY + 0.18))
            hkit.add_disjoint_box(bm_gt, tuple(p_base), (1.48, 0.94, 0.36), mat_idx=1, rot_xyz=(0.0, 0.0, th))
            p_cap = R_g @ Vector((r_g + 0.12, sgn * 1.60, Z_LOWER_QUAY + 2.46))
            hkit.add_disjoint_box(bm_gt, tuple(p_cap), (1.46, 0.92, 0.14), mat_idx=1, rot_xyz=(0.0, 0.0, th))

        # Hốc hầm sâu + song sắt cửa sập cơ khí đồng cổ bên trong cổng
        p_void = R_g @ Vector((r_g - 0.18, 0.0, Z_LOWER_QUAY + 1.85))
        hkit.add_disjoint_box(bm_gt, tuple(p_void), (0.96, 2.36, 3.66), mat_idx=2, rot_xyz=(0.0, 0.0, th))
        for y_bar in (-0.84, -0.42, 0.0, +0.42, +0.84):
            h_bar = 2.40 + math.sqrt(max(0.0, 1.16 * 1.16 - y_bar * y_bar))
            p_bar = R_g @ Vector((r_g + 0.34, y_bar, Z_LOWER_QUAY + 0.5 * h_bar))
            hkit.add_disjoint_box(bm_gt, tuple(p_bar), (0.07, 0.07, h_bar), mat_idx=1, rot_xyz=(0.0, 0.0, th))
        for z_cross in (1.15, 2.15):
            p_cb = R_g @ Vector((r_g + 0.34, 0.0, Z_LOWER_QUAY + z_cross))
            hkit.add_disjoint_box(bm_gt, tuple(p_cb), (0.08, 2.28, 0.08), mat_idx=1, rot_xyz=(0.0, 0.0, th))

        # Vành vòm bán nguyệt 24 đốt mịn liền lạc + gờ đồng vàng bao viền + phù điêu bánh răng khóa vòm đỉnh cổng!
        n_vs = 24
        for kv in range(n_vs):
            a0_v = math.pi * kv / float(n_vs)
            a1_v = math.pi * (kv + 1) / float(n_vs)
            am_v = 0.5 * (a0_v + a1_v)
            r_mid_v = 1.60
            arc_w = r_mid_v * (a1_v - a0_v) + 0.035
            yv = -r_mid_v * math.cos(am_v)
            zv = Z_LOWER_QUAY + 2.48 + r_mid_v * math.sin(am_v)
            p_v = R_g @ Vector((r_g + 0.08, yv, zv))
            M_v = (
                Matrix.Translation(p_v)
                @ Matrix.Rotation(th, 4, "Z")
                @ Matrix.Rotation(am_v - 0.5 * math.pi, 4, "X")
                @ Matrix.Diagonal((1.38, arc_w, 0.84, 1.0))
            )
            ret = bmesh.ops.create_cube(bm_gt, size=1.0, matrix=M_v)
            for v in ret["verts"]:
                for f in v.link_faces:
                    f.material_index = 0
            # Viền chỉ đồng chạy ôm mép trong & mép ngoài vòm bán nguyệt
            for r_trim in (1.22, 1.98):
                yt = -r_trim * math.cos(am_v)
                zt = Z_LOWER_QUAY + 2.48 + r_trim * math.sin(am_v)
                p_t = R_g @ Vector((r_g + 0.14, yt, zt))
                M_t = (
                    Matrix.Translation(p_t)
                    @ Matrix.Rotation(th, 4, "Z")
                    @ Matrix.Rotation(am_v - 0.5 * math.pi, 4, "X")
                    @ Matrix.Diagonal((1.48, r_trim * (a1_v - a0_v) + 0.03, 0.11, 1.0))
                )
                ret_t = bmesh.ops.create_cube(bm_gt, size=1.0, matrix=M_t)
                for v in ret_t["verts"]:
                    for f in v.link_faces:
                        f.material_index = 1

        # Đá khóa vòm + huy hiệu bánh răng đồng vàng chính tâm đỉnh cổng (như c3!)
        p_ks = R_g @ Vector((r_g + 0.20, 0.0, Z_LOWER_QUAY + 2.48 + 1.62))
        hkit.add_disjoint_box(bm_gt, tuple(p_ks), (1.52, 0.42, 0.96), mat_idx=1, rot_xyz=(0.0, 0.0, th))
        M_crest = Matrix.Translation(R_g @ Vector((r_g + 0.96, 0.0, Z_LOWER_QUAY + 3.25))) @ Matrix.Rotation(th, 4, "Z") @ Matrix.Rotation(0.5 * math.pi, 4, "Y")
        hkit.add_toothed_collar_bm(bm_gt, M_crest, 0.10, 0.24, 0.31, 0.0, 0.08, 12, 1, 0)

        hkit.finalize_bmesh_object(
            scene, mats, bm_gt, ["gunmetal", "brass_warm", "portal_dark"],
            f"CW_gate_{gname}", mon, uv_scale=0.40, rot_mode="XYZ",
        )

    # 4) Máng Thang Cuốn Cơ Khí Xoắn Ốc 1,60 Vòng CCW (`CW_spiral_rack_road`, lòng chữ U có 2 thành má đồng vàng + 2 Tấm Lược Đồng, `2-manifold` 100%)
    bm_rd = bmesh.new()
    n_tr = 180
    hw_rd = 1.06
    hw_ch = 0.85
    rd_loops = []
    for i in range(n_tr + 1):
        u_t = i / float(n_tr)
        phi_t, r_t, z_t = trail_pose_mech(u_t)
        th_t = math.radians(phi_t)
        ca_t, sa_t = math.cos(th_t), math.sin(th_t)
        r_in_out = r_t - hw_rd
        r_in_in = r_t - hw_ch
        r_out_in = r_t + hw_ch
        r_out_out = r_t + hw_rd
        if u_t <= 0.06:
            zb = Z_LOWER_QUAY + 0.01
        elif u_t <= 0.14:
            t_tr = (u_t - 0.06) / 0.08
            zb = (Z_LOWER_QUAY + 0.01) * (1.0 - t_tr) + (z_t - 0.46) * t_tr
        elif u_t >= 0.93:
            t_hi = min(1.0, (u_t - 0.93) / 0.045)
            zb = (z_t - 0.46) * (1.0 - t_hi) + (z_t - 0.16) * t_hi
        else:
            zb = z_t - 0.46
        z_ch = z_t - 0.09
        z_curb = z_t + 0.16
        prof_u = (
            (r_in_out, zb),
            (r_out_out, zb),
            (r_out_out, z_curb),
            (r_out_in, z_curb),
            (r_out_in, z_ch),
            (r_in_in, z_ch),
            (r_in_in, z_curb),
            (r_in_out, z_curb),
        )
        rd_loops.append([bm_rd.verts.new((rr * ca_t, rr * sa_t, zz)) for rr, zz in prof_u])

    for i in range(n_tr):
        la, lb = rd_loops[i], rd_loops[i + 1]
        for k in range(8):
            kn = (k + 1) % 8
            fc = bm_rd.faces.new((la[k], lb[k], lb[kn], la[kn]))
            fc.material_index = 2 if k in (2, 6) else (1 if k == 4 else 0)

    # Bịt kín 2 mặt đầu mút bằng 3 tứ giác lồi chia đúng cạnh (`2-manifold` tuyệt đối: `0` cạnh hở, `0` non-manifold!)
    l0 = rd_loops[0]
    for q0 in ((0, 5, 4, 1), (1, 4, 3, 2), (0, 7, 6, 5)):
        bm_rd.faces.new([l0[idx] for idx in q0]).material_index = 0
    l1 = rd_loops[-1]
    for q1 in ((0, 1, 4, 5), (1, 2, 3, 4), (0, 5, 6, 7)):
        bm_rd.faces.new([l1[idx] for idx in q1]).material_index = 0

    # 2 Tấm Lược Đồng Thau (`Comb Plates`) ở đầu vào Chân Núi & đầu ra Sân Đỉnh Tháp
    esc_curve = SpiralEscalatorCurve(n_samples=360)
    for s_comb in (0.12, esc_curve.total_len - 0.12):
        cx_c, cy_c, cz_c, cyaw_c = esc_curve.sample_s(s_comb)
        hkit.add_disjoint_box(bm_rd, (cx_c, cy_c, cz_c + 0.032), (0.62, 1.72, 0.068), mat_idx=2, rot_xyz=(0.0, 0.0, cyaw_c))

    hkit.finalize_bmesh_object(
        scene, mats, bm_rd, ["gunmetal", "steel_deck", "brass_gold"],
        "CW_spiral_rack_road", mon, uv_scale=0.36, rot_mode="XYZ",
    )

    # Khởi tạo `192` Bậc Thang Cuốn Xoắn Ốc Phẳng Ngang (`CW_spiral_esc_step_0..191`) chạy liên tục đưa lên Đỉnh Tháp!
    esc_cfg = spec.get("spiral_escalator", {})
    n_esc_steps = int(esc_cfg.get("step_count", 192))
    esc_active_frac = float(esc_cfg.get("active_fraction", 0.92))
    esc_step_mesh = _build_spiral_escalator_step_mesh(scene, mats)
    bm_chk = bmesh.new()
    bm_chk.from_mesh(esc_step_mesh)
    esc_open_edges = sum(1 for e in bm_chk.edges if e.is_boundary)
    esc_nm_edges = sum(1 for e in bm_chk.edges if not e.is_manifold)
    bm_chk.free()

    esc_step_items: list[tuple[bpy.types.Object, int, int]] = []
    for k_st in range(n_esc_steps):
        st_ob = bpy.data.objects.new(f"CW_spiral_esc_step_{k_st}", esc_step_mesh)
        st_ob.rotation_mode = "QUATERNION"
        loc0, q0, sc0 = eval_spiral_esc_step_pose(esc_curve, k_st, n_esc_steps, 0.0, active_frac=esc_active_frac)
        st_ob.location = loc0
        st_ob.rotation_quaternion = q0
        st_ob.scale = sc0
        scene.collection.objects.link(st_ob)
        st_ob.parent = root
        esc_step_items.append((st_ob, k_st, n_esc_steps))

    # 5) Lan Can Đồng – Thép `47` Điểm Trụ + `14` Cột Đèn Đồng Đồng Trục `0.000 mm` (`CW_spiral_railing`)
    bm_rl = bmesh.new()
    n_posts = 47
    lamp_indices = set(range(3, 45, 3))
    rail_pts: list[Vector] = []
    for jp in range(n_posts):
        up = 0.008 + 0.992 * (jp / float(n_posts - 1))
        php, rp_p, zp = trail_pose_mech(up)
        thp = math.radians(php)
        rc = rp_p + hw_rd - 0.12
        pt = Vector((rc * math.cos(thp), rc * math.sin(thp), zp))
        rail_pts.append(pt)
        if jp < n_posts - 1:
            is_lamp = jp in lamp_indices
            pw = 0.22 if is_lamp else 0.12
            ph_h = 0.72
            hkit.add_disjoint_box(bm_rl, (pt.x, pt.y, pt.z + 0.5 * ph_h), (pw, pw, ph_h), mat_idx=1 if is_lamp else 0, rot_xyz=(0.0, 0.0, thp))
            if is_lamp:
                M_lp = Matrix.Translation((pt.x, pt.y, pt.z + ph_h + 0.01))
                hkit.add_closed_lathe(bm_rl, M_lp, [(0.0, 0.0), (0.07, 0.0), (0.045, 1.38), (0.10, 1.44), (0.0, 1.48)], 10, 1)
                hkit.add_disjoint_box(bm_rl, (pt.x, pt.y, pt.z + ph_h + 1.62), (0.24, 0.24, 0.28), mat_idx=2, rot_xyz=(0.0, 0.0, thp))
                hkit.add_disjoint_box(bm_rl, (pt.x, pt.y, pt.z + ph_h + 1.80), (0.32, 0.32, 0.09), mat_idx=1, rot_xyz=(0.0, 0.0, thp))

    for jp in range(n_posts - 1):
        pa, pb = rail_pts[jp], rail_pts[jp + 1]
        seg = pb - pa
        slen = seg.length
        mid = 0.5 * (pa + pb)
        horiz = math.hypot(seg.x, seg.y)
        pitch = -math.atan2(seg.z, max(1e-4, horiz))
        yaw = math.atan2(seg.y, seg.x)
        for z_bar in (0.34, 0.64):
            hkit.add_disjoint_box(bm_rl, (mid.x, mid.y, mid.z + z_bar), (slen + 0.04, 0.068, 0.068), mat_idx=1, rot_xyz=(0.0, pitch, yaw))

    hkit.finalize_bmesh_object(
        scene, mats, bm_rl, ["gunmetal", "brass_warm", "window_warm"],
        "CW_spiral_railing", mon, uv_scale=0.50, rot_mode="XYZ",
    )

    # 6) Ổ Đại Bánh Răng Thành Cổ Đỉnh Núi Dưới Chân Tháp (`CW_summit_gear_gallery`, `z = 24.65 -> 28.46 m`, `8` cột đồng mảnh R=6.42m)
    bm_gal = bmesh.new()
    hkit.add_closed_lathe(
        bm_gal, Matrix.Identity(4),
        [(2.60, 24.64), (7.55, 24.64), (7.55, 24.85), (2.60, 24.85), (2.60, 24.64)],
        64, mat_idx=0, smooth=False,
    )
    for kc in range(8):
        thc = kc * (math.pi / 4.0)
        M_col = Matrix.Translation((6.42 * math.cos(thc), 6.42 * math.sin(thc), 0.0))
        hkit.add_closed_lathe(
            bm_gal, M_col,
            [(0.0, 24.86), (0.16, 24.86), (0.12, 25.05), (0.12, 28.30), (0.17, 28.45), (0.0, 28.45)],
            14, mat_idx=1, smooth=True,
        )
    hkit.finalize_bmesh_object(
        scene, mats, bm_gal, ["gunmetal", "brass_gold"],
        "CW_summit_gear_gallery", mon, uv_scale=0.40, rot_mode="XYZ",
    )

    # 7) Sân Tròn Đỉnh Núi (`CW_summit_plaza`, `2-manifold` lathe drum `z = 28.46 -> 28.75 m`, `R = 7.65 m`) & `CW_summit_balustrade`
    bm_sp = bmesh.new()
    hkit.add_closed_lathe(
        bm_sp, Matrix.Identity(4),
        [(0.0, 28.46), (R_SUMMIT_PLAZA, 28.46), (R_SUMMIT_PLAZA + 0.14, 28.58), (R_SUMMIT_PLAZA + 0.14, Z_SUMMIT_PLAZA), (0.0, Z_SUMMIT_PLAZA)],
        64, mat_idx=0, smooth=False,
    )
    sp_ob = hkit.finalize_bmesh_object(scene, mats, bm_sp, ["steel_deck", "brass_warm"], "CW_summit_plaza", mon, uv_scale=0.28, rot_mode="XYZ")
    for poly in sp_ob.data.polygons:
        if abs(poly.normal.z) < 0.65:
            poly.material_index = 1

    bm_sb = bmesh.new()
    sb_r = R_SUMMIT_PLAZA - 0.22
    _append_low_brass_coping_or_balustrade(bm_sb, sb_r, SUMMIT_GATE_RIGHT_DEG, SUMMIT_GATE_LEFT_DEG + 360.0, Z_SUMMIT_PLAZA, height=0.68)
    for gdeg_s in (SUMMIT_GATE_LEFT_DEG, SUMMIT_GATE_RIGHT_DEG):
        ths = math.radians(gdeg_s)
        px_s, py_s = sb_r * math.cos(ths), sb_r * math.sin(ths)
        hkit.add_disjoint_box(bm_sb, (px_s, py_s, Z_SUMMIT_PLAZA + 0.38), (0.34, 0.34, 0.76), mat_idx=1, rot_xyz=(0.0, 0.0, ths))
        M_sl = Matrix.Translation((px_s, py_s, Z_SUMMIT_PLAZA + 0.77))
        hkit.add_closed_lathe(bm_sb, M_sl, [(0.0, 0.0), (0.07, 0.0), (0.045, 1.35), (0.0, 1.42)], 10, 1)
        hkit.add_disjoint_box(bm_sb, (px_s, py_s, Z_SUMMIT_PLAZA + 2.32), (0.26, 0.26, 0.28), mat_idx=2, rot_xyz=(0.0, 0.0, ths))
    hkit.finalize_bmesh_object(
        scene, mats, bm_sb, ["gunmetal", "brass_warm", "window_warm"],
        "CW_summit_balustrade", mon, uv_scale=0.42, rot_mode="XYZ",
    )

    esc_qa = {
        "step_count": n_esc_steps,
        "step_open_edges": esc_open_edges,
        "step_non_manifold_edges": esc_nm_edges,
        "spiral_length_m": round(esc_curve.total_len, 2),
    }
    return esc_curve, esc_step_items, esc_qa


# ---------------- 4. Tháp Đồng Hồ Thiên Văn Eryndor P0 + Chóp Mũi Khoan Thiên Văn & Hỗn Thiên Nghi Tự Xoay ----------------

P0_CLOCKWORK_TOWER_GLB = Path(r"E:\Akunarch\projects\eryndor-clocktower-concept\clockwork\_master\eryndor-clocktower-concept_mechanism.glb")


def build_mechanized_clocktower_and_armillary(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[bpy.types.Object, dict[str, tuple[bpy.types.Object, tuple[float, float, float], int]], dict]:
    """Nhập nguyên bản Tháp Đồng Hồ Thiên Văn Eryndor — BẢN CƠ KHÍ P0 (`eryndor-clocktower-concept_mechanism.glb`,
    lồng tầng trệt hở khoe hệ bánh răng đồng cổ, mặt đồng hồ thiên văn + bánh răng trán tháp, lầu chuông, mái đồng đỏ & Hỗn Thiên Nghi)
    đặt thẳng lên Sân Đỉnh Núi, tối ưu lưới giữ gọn dưới ngân sách 900k tam giác và nối chuyển động mượt vào clip `idle` 48s!"""
    tw_cfg = spec["astronomical_tower"]
    tw_scale = float(tw_cfg["tower_scale"])

    if not P0_CLOCKWORK_TOWER_GLB.is_file():
        raise FileNotFoundError(f"Thiếu file Tháp Đồng Hồ Bản Cơ Khí P0: {P0_CLOCKWORK_TOWER_GLB}")

    existing_objs = set(bpy.data.objects)
    existing_acts = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(P0_CLOCKWORK_TOWER_GLB))
    imported_objs = [o for o in bpy.data.objects if o not in existing_objs]

    # Xóa sạch toàn bộ clip `assemble`/`idle` cũ của P0 để không rò rỉ vào clip `idle` duy nhất của thành phố
    for o in imported_objs:
        if o.animation_data is not None:
            o.animation_data_clear()
    for act in list(bpy.data.actions):
        if act not in existing_acts:
            bpy.data.actions.remove(act, do_unlink=True)

    # Giảm nhẹ lưới các cụm điêu khắc mật độ cao (> 1500 mặt) của P0 giữ trọn 100% phom dáng sắc nét mà tổng tam giác cả thành phố < 840k
    decimated_meshes: set[str] = set()
    for o in imported_objs:
        if o.type != "MESH" or o.data is None:
            continue
        me = o.data
        if me.name in decimated_meshes:
            continue
        decimated_meshes.add(me.name)
        n_poly = len(me.polygons)
        if n_poly <= 1200:
            continue
        onm_low = o.name.lower()
        ratio = 0.55 if ("clock_face" in onm_low or "armillary" in onm_low) else (0.18 if n_poly > 15000 else 0.28)
        mod = o.modifiers.new(name="_dec_p0", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_ob = o.evaluated_get(depsgraph)
        new_me = bpy.data.meshes.new_from_object(eval_ob)
        o.modifiers.remove(mod)
        # Cập nhật mọi instance dùng chung mesh này
        users = [u for u in imported_objs if u.type == "MESH" and u.data == me]
        for u in users:
            u.data = new_me
        bpy.data.meshes.remove(me, do_unlink=True)

    # Tạo node cha `CW_clocktower_root` trên Sân Đỉnh và gắn toàn bộ cây P0 vào (đổi tiền tố `P0CW_` tránh trùng tên `CW_root`/`CW_pendulum`!)
    tower_root = kit.create_part_empty(scene, "CW_clocktower_root")
    tower_root.rotation_mode = "XYZ"
    tower_root.parent = mon

    orig_to_obj: dict[str, bpy.types.Object] = {}
    top_imported = [o for o in imported_objs if o.parent is None]
    for o in imported_objs:
        orig_name = o.name
        orig_to_obj[orig_name] = o
        o.name = f"P0CW_{orig_name}"

    for top_o in top_imported:
        top_o.parent = tower_root
    bpy.context.view_layer.update()

    # Đọc các cụm đồng hồ & Hỗn Thiên Nghi trong P0 để gắn pivot xoay đồng bộ vào clip `idle` 48s
    dial_grp = orig_to_obj.get("ER_clock_face")
    arm_grp = orig_to_obj.get("ER_armillary")

    sun_hand_pivot = kit.create_part_empty(scene, "CW_clock_sun_hand")
    sun_hand_pivot.rotation_mode = "QUATERNION"
    sun_hand_pivot.parent = dial_grp if dial_grp is not None else tower_root
    sun_hand_pivot.location = (0.0, 0.0, 0.0)

    zodiac_pivot = kit.create_part_empty(scene, "CW_clock_zodiac_ring")
    zodiac_pivot.rotation_mode = "QUATERNION"
    zodiac_pivot.parent = dial_grp if dial_grp is not None else tower_root
    zodiac_pivot.location = (0.0, 0.0, 0.0)

    arm_outer_piv = kit.create_part_empty(scene, "CW_armillary_outer")
    arm_outer_piv.rotation_mode = "QUATERNION"
    arm_outer_piv.parent = arm_grp if arm_grp is not None else tower_root
    arm_outer_piv.location = (0.0, 0.0, 0.0)

    arm_inner_piv = kit.create_part_empty(scene, "CW_armillary_inner")
    arm_inner_piv.rotation_mode = "QUATERNION"
    arm_inner_piv.parent = arm_grp if arm_grp is not None else tower_root
    arm_inner_piv.location = (0.0, 0.0, 0.0)

    # BẮT BUỘC cập nhật ma trận của cả 4 pivot TRƯỚC khi gán `matrix_world` cho các con!
    bpy.context.view_layer.update()

    def _reparent_keep_world(child: bpy.types.Object | None, new_parent: bpy.types.Object) -> None:
        if child is None:
            return
        mw_keep = child.matrix_world.copy()
        child.parent = new_parent
        child.matrix_parent_inverse = new_parent.matrix_world.inverted()
        child.matrix_world = mw_keep

    for nm in ("ER_clock_face_hand_sun", "ER_clock_face_sun"):
        _reparent_keep_world(orig_to_obj.get(nm), sun_hand_pivot)

    for nm in ("ER_clock_face_zodiac_ring", *(f"ER_zodiac_{k}" for k in range(12))):
        _reparent_keep_world(orig_to_obj.get(nm), zodiac_pivot)

    for nm in ("ER_armillary_outer", "ER_armillary_equator"):
        _reparent_keep_world(orig_to_obj.get(nm), arm_outer_piv)

    for nm in ("ER_armillary_ecliptic", "ER_armillary_meridian_a", "ER_armillary_meridian_b", "ER_armillary_axis", "ER_armillary_globe", *(f"ER_armillary_tick{k}" for k in range(24))):
        _reparent_keep_world(orig_to_obj.get(nm), arm_inner_piv)

    # Xóa trụ tĩnh cũ của Hỗn Thiên Nghi để đặt `CW_tower_astronomical_auger` xoay gọn không va chạm
    old_stem = orig_to_obj.pop("ER_armillary_stem", None)
    if old_stem is not None:
        bpy.data.objects.remove(old_stem, do_unlink=True)

    tower_root.location = (0.0, 0.0, Z_SUMMIT_PLAZA + 0.008)
    tower_root.scale = (tw_scale, tw_scale, tw_scale)
    bpy.context.view_layer.update()

    # Mũi khoan trục vít thiên văn xoay đồng trục gắn ngay trên đỉnh Hỗn Thiên Nghi (hoàn toàn thoáng không chạm mái P0!)
    z_arm_center = (arm_grp.matrix_world.translation.z if arm_grp is not None else (Z_SUMMIT_PLAZA + 25.0 * tw_scale))
    tower_auger_ob = hkit.build_manifold_helical_auger(
        scene, mats, "CW_tower_astronomical_auger", root,
        location=(0.0, 0.0, z_arm_center + 1.50),
        length=0.62, r_core=0.11, r_flute=0.12, n_turns=3.5,
        mat_flute_name="brass_gold", mat_core_name="aged_bronze",
        collar_fracs=(0.30, 0.70),
    )

    ecc_world = 0.0
    if dial_grp is not None and "ER_clock_face_zodiac_ring" in orig_to_obj:
        dial_mw = dial_grp.matrix_world.translation
        zring_mw = orig_to_obj["ER_clock_face_zodiac_ring"].matrix_world.translation
        ecc_world = math.hypot(zring_mw.y - dial_mw.y, zring_mw.z - dial_mw.z)

    tower_rotors: dict[str, tuple[bpy.types.Object, tuple[float, float, float], int]] = {
        "CW_tower_astronomical_auger": (tower_auger_ob, (0.0, 0.0, 1.0), int(tw_cfg["spire_auger_turns"])),
        "CW_armillary_outer": (arm_outer_piv, (0.0, 0.0, 1.0), int(tw_cfg["armillary_outer_turns"])),
        "CW_armillary_inner": (arm_inner_piv, (0.0, 0.0, 1.0), int(tw_cfg["armillary_inner_turns"])),
        "CW_clock_sun_hand": (sun_hand_pivot, (1.0, 0.0, 0.0), int(tw_cfg["clock_sun_hand_turns"])),
        "CW_clock_zodiac_ring": (zodiac_pivot, (1.0, 0.0, 0.0), int(tw_cfg["clock_zodiac_ring_turns"])),
    }

    # Cho quay luôn 5 đại bánh răng ngang lộ thiên bên trong tầng trệt & lồng Tháp P0 Bản Cơ Khí!
    p0_internal_gears = [
        ("CW_g_tier1", (0.0, 0.0, 1.0), +6),
        ("CW_g_tier2", (0.0, 0.0, 1.0), -6),
        ("CW_g_tier3", (0.0, 0.0, 1.0), +6),
        ("CW_g_tier4", (0.0, 0.0, 1.0), -6),
        ("CW_g_crown_ring", (0.0, 0.0, 1.0), +4),
    ]
    for gnm, gax, gtr in p0_internal_gears:
        gob = orig_to_obj.get(gnm)
        if gob is not None:
            gob.rotation_mode = "QUATERNION"
            tower_rotors[gob.name] = (gob, gax, gtr)

    tower_qa = {
        "zodiac_eccentricity_m": round(float(ecc_world), 6),
        "tower_scale": tw_scale,
        "p0_clockwork_source": str(P0_CLOCKWORK_TOWER_GLB.name),
    }
    return tower_auger_ob, tower_rotors, tower_qa


# ---------------- 5. Đặt 22 Ngôi Nhà Phố Cổ Cơ Khí Hóa (`v2`) + 22 Mũi Khoan Xoay + 64 Thông Đồng Cổ Tròn `360°` ----------------

def build_mechanized_houses_and_copper_pines(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[list[bpy.types.Object], list[tuple[bpy.types.Object, tuple[float, float, float], int]], dict, dict]:
    house_meshes = hkit.build_mechanized_guildhouse_templates(scene, mats)
    pine_meshes = hkit.build_copper_horological_pine_templates(scene, mats)

    house_open = 0
    house_nm = 0
    for me in house_meshes.values():
        bm_c = bmesh.new()
        bm_c.from_mesh(me)
        house_open += sum(1 for e in bm_c.edges if e.is_boundary)
        house_nm += sum(1 for e in bm_c.edges if not e.is_manifold)
        bm_c.free()

    pine_open = 0
    pine_aspects = []
    for me in pine_meshes.values():
        bm_p = bmesh.new()
        bm_p.from_mesh(me)
        pine_open += sum(1 for e in bm_p.edges if e.is_boundary)
        xs_p = [v.co.x for v in bm_p.verts]
        ys_p = [v.co.y for v in bm_p.verts]
        sx_p = max(xs_p) - min(xs_p)
        sy_p = max(ys_p) - min(ys_p)
        pine_aspects.append(min(sx_p, sy_p) / max(1e-4, max(sx_p, sy_p)))
        bm_p.free()

    house_auger_objs: list[bpy.types.Object] = []
    extra_spinners: list[tuple[bpy.types.Object, tuple[float, float, float], int]] = []

    for h in spec["mechanized_houses"]["houses"]:
        hid = int(h["id"])
        var = int(h["variant"])
        sc = float(h["scale"])
        hob = bpy.data.objects.new(f"CW_mech_house_{hid}", house_meshes[var])
        hob.rotation_mode = "XYZ"
        hob.location = (float(h["x"]), float(h["y"]), float(h["z"]))
        hob.rotation_euler = (0.0, 0.0, math.radians(float(h["yaw_deg"])))
        hob.scale = (sc, sc, sc)
        scene.collection.objects.link(hob)
        hob.parent = mon

        ax, ay, az = h["auger_origin_m"]
        a_ob = hkit.build_manifold_helical_auger(
            scene, mats, f"CW_house_auger_{hid}", root,
            location=(float(ax), float(ay), float(az)),
            length=1.16 * sc, r_core=0.10 * sc, r_flute=0.11 * sc, n_turns=4.0,
            mat_flute_name="brass_gold", mat_core_name="copper_pipe",
            collar_fracs=(0.30, 0.70), n_slices=26, seg=14,
        )
        house_auger_objs.append(a_ob)
        extra_spinners.append((a_ob, (0.0, 0.0, 1.0), int(h["auger_turns_per_idle"])))

    # Bệ bàn xoay đồng thau đỡ các cụm thông đồng ở 4 góc giếng sáng (`CW_corner_pine_pads`)
    bm_pads = bmesh.new()
    pine_placements: list[tuple[float, float, float, int, float, bool]] = []
    corner_clusters = [
        # Góc Nam tiền cảnh (+X, -Y) — cụm 12 cây thông đồng dày đẹp như c3!
        ((+29.5, -29.5, 2, 1.04, True), (+26.5, -29.8, 1, 0.98, True), (+29.8, -26.5, 1, 0.98, False),
         (+23.2, -30.2, 2, 1.00, False), (+30.2, -23.2, 2, 1.00, False), (+19.8, -30.4, 1, 0.94, False),
         (+30.4, -19.8, 1, 0.94, False), (+16.5, -30.4, 0, 0.88, False), (+30.4, -16.5, 0, 0.88, False),
         (+27.2, -27.2, 1, 0.92, False), (+24.6, -28.0, 0, 0.86, False), (+28.0, -24.6, 0, 0.86, False)),
        # Góc Tây cánh trái (-X, -Y) — 10 cây thông đồng c2
        ((-29.5, -29.5, 2, 1.02, True), (-26.5, -29.8, 1, 0.96, True), (-29.8, -26.5, 1, 0.96, False),
         (-23.2, -30.2, 2, 0.98, False), (-30.2, -23.2, 2, 0.98, False), (-19.8, -30.4, 1, 0.90, False),
         (-30.4, -19.8, 1, 0.90, False), (-27.0, -27.0, 1, 0.90, False), (-24.6, -28.0, 0, 0.84, False), (-28.0, -24.6, 0, 0.84, False)),
        # Góc Đông cánh phải (+X, +Y) — 10 cây thông đồng c4
        ((+29.5, +29.5, 2, 1.02, True), (+26.5, +29.8, 1, 0.96, True), (+29.8, +26.5, 1, 0.96, False),
         (+23.2, +30.2, 2, 0.98, False), (+30.2, +23.2, 2, 0.98, False), (+19.8, +30.4, 1, 0.90, False),
         (+30.4, +19.8, 1, 0.90, False), (+27.0, +27.0, 1, 0.90, False), (+24.6, +28.0, 0, 0.84, False), (+28.0, +24.6, 0, 0.84, False)),
        # Góc Bắc hậu cảnh (-X, +Y) — 10 cây thông đồng
        ((-29.5, +29.5, 2, 1.02, True), (-26.5, +29.8, 1, 0.96, True), (-29.8, +26.5, 1, 0.96, False),
         (-23.2, +30.2, 2, 0.98, False), (-30.2, +23.2, 2, 0.98, False), (-19.8, +30.4, 1, 0.90, False),
         (-30.4, +19.8, 1, 0.90, False), (-27.0, +27.0, 1, 0.90, False), (-24.6, +28.0, 0, 0.84, False), (-28.0, +24.6, 0, 0.84, False)),
    ]
    for cl in corner_clusters:
        for px, py, pv, psc, spin in cl:
            pine_placements.append((px, py, Z_CHASSIS_TOP, pv, psc, spin))
            # Đĩa ổ đồng thau đỡ dưới từng gốc cây góc bệ để không bao giờ đứng lơ lửng trên ô giếng sáng!
            M_pd = Matrix.Translation((px, py, 0.0))
            hkit.add_closed_lathe(
                bm_pads, M_pd,
                [(0.0, Z_CHASSIS_DECK_BOT), (1.15, Z_CHASSIS_DECK_BOT), (1.15, Z_CHASSIS_TOP + 0.02), (0.0, Z_CHASSIS_TOP + 0.02)],
                16, mat_idx=0, smooth=False,
            )
    hkit.finalize_bmesh_object(scene, mats, bm_pads, ["aged_bronze"], "CW_corner_pine_pads", mon, uv_scale=0.5, rot_mode="XYZ")

    foothill_pine_degs = (
        (-111.0, 22.4, 1, 0.80), (-103.5, 21.8, 2, 0.84), (-90.5, 22.3, 1, 0.78), (-86.0, 21.9, 0, 0.74),
        (-70.5,  22.3, 0, 0.74), (-22.5,  22.3, 1, 0.80), (-2.5,  21.9, 2, 0.84), (+25.5, 21.8, 0, 0.76),
        (+69.0,  22.0, 1, 0.78), (+98.0,  21.8, 0, 0.76), (+110.0, 22.1, 1, 0.78), (-148.0, 22.2, 0, 0.74),
        (-160.0, 22.0, 1, 0.76),
    )
    for pdeg, pr, pv, psc in foothill_pine_degs:
        thp = math.radians(pdeg)
        pine_placements.append((pr * math.cos(thp), pr * math.sin(thp), Z_LOWER_QUAY, pv, psc, False))

    upper_pines = (
        (+28.0,  6.75, Z_SUMMIT_PLAZA, 0, 0.52, False),
        (+44.0,  6.75, Z_SUMMIT_PLAZA, 1, 0.56, False),
        (+60.0,  6.75, Z_SUMMIT_PLAZA, 0, 0.48, False),
        (+35.0,  9.25, 22.10,          1, 0.64, False),
        (+52.0,  9.25, 22.10,          0, 0.60, False),
        (+70.0,  9.25, 22.10,          1, 0.62, False),
        (-90.5, 13.30, 17.05,          0, 0.66, False),
        (+42.0, 13.30, 17.05,          1, 0.66, False),
    )
    for pdeg, pr, pz, pv, psc, spin in upper_pines:
        thp = math.radians(pdeg)
        pine_placements.append((pr * math.cos(thp), pr * math.sin(thp), pz, pv, psc, spin))

    for pidx, (px, py, pz, pv, psc, is_turntable) in enumerate(pine_placements):
        pob = bpy.data.objects.new(f"CW_copper_pine_{pidx}", pine_meshes[pv])
        pob.location = (px, py, pz)
        pob.scale = (psc, psc, psc)
        scene.collection.objects.link(pob)
        if is_turntable:
            pob.rotation_mode = "QUATERNION"
            pob.parent = root
            extra_spinners.append((pob, (0.0, 0.0, 1.0), 3 if pidx % 2 == 0 else -3))
        else:
            pob.rotation_mode = "XYZ"
            pob.rotation_euler = (0.0, 0.0, (pidx * 1.37) % (2.0 * math.pi))
            pob.parent = mon

    houses_qa = {
        "mechanized_house_count": len(spec["mechanized_houses"]["houses"]),
        "chimney_auger_count": len(house_auger_objs),
        "open_edges": house_open,
        "non_manifold_edges": house_nm,
    }
    pines_qa = {
        "copper_pine_count": len(pine_placements),
        "open_edges": pine_open,
        "min_xy_aspect": round(float(min(pine_aspects)), 4),
    }
    return house_auger_objs, extra_spinners, houses_qa, pines_qa


# ---------------- 6. Con Lắc Đồng Hồ Mặt Tiền, Nướng Clip `idle` Mượt `0` Giật & Kiểm Định `.qa.json` ----------------

def build_pendulum(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    pivot_m: tuple[float, float, float],
) -> bpy.types.Object:
    bm = bmesh.new()
    length = 2.85
    hkit.add_disjoint_box(bm, (0.0, 0.0, -0.5 * length), (0.10, 0.08, length), mat_idx=0)
    M_hub = Matrix.Rotation(0.5 * math.pi, 4, "X")
    hkit.add_closed_lathe(bm, M_hub, [(0.0, -0.10), (0.22, -0.10), (0.22, 0.10), (0.0, 0.10)], 18, 1)
    M_bob = Matrix.Translation((0.0, 0.0, -length)) @ Matrix.Rotation(0.5 * math.pi, 4, "X")
    hkit.add_closed_lathe(
        bm, M_bob,
        [(0.0, -0.14), (0.46, -0.10), (0.68, 0.0), (0.46, 0.10), (0.0, 0.14)],
        26, mat_idx=1, smooth=True,
    )
    hkit.add_closed_lathe(
        bm, M_bob,
        [(0.0, 0.142), (0.18, 0.155), (0.0, 0.19)],
        16, mat_idx=2, smooth=True,
    )
    return hkit.finalize_bmesh_object(
        scene, mats, bm, ["steel_bright", "brass_gold", "copper_pipe"],
        "CW_pendulum", root, uv_scale=0.75, location=pivot_m, rot_mode="QUATERNION",
    )


def place_gear_at_angle(obj: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> None:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rot.to_quaternion()
    obj.location = Vector(center_m)


def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    pendulum_ob: bpy.types.Object,
    wave_objs: list[tuple[bpy.types.Object, dict]],
    rotors: list[tuple[bpy.types.Object, tuple[float, float, float], int]],
    esc_curve: SpiralEscalatorCurve,
    esc_step_items: list[tuple[bpy.types.Object, int, int]],
    frame_step: int = 2,
) -> int:
    dur = float(spec["idle_duration_sec"])
    fps = int(spec["fps"])
    n_frames = int(round(dur * fps))
    osc_map = {o["part"]: o for o in spec["oscillations"]}
    esc_active_frac = float(spec.get("spiral_escalator", {}).get("active_fraction", 0.92))

    anim_targets: list[bpy.types.Object] = (
        list(gear_objs.values())
        + [pendulum_ob]
        + [w_ob for w_ob, _ in wave_objs]
        + [r_ob for r_ob, _, _ in rotors]
        + [st_ob for st_ob, _, _ in esc_step_items]
    )
    actions: dict[str, bpy.types.Action] = {}
    for ob in anim_targets:
        ob.rotation_mode = "QUATERNION"
        ob.animation_data_create()
        act = bpy.data.actions.new(f"{ob.name}|idle")
        ob.animation_data.action = act
        actions[ob.name] = act

    p_cfg = osc_map["CW_pendulum"]
    piv_p = Vector(p_cfg["pivot_m"])
    ax_p = Vector(p_cfg["axis"]).normalized()
    amp_p = float(p_cfg["amp_deg"])
    cyc_p = int(p_cfg["cycles_per_idle"])

    prev_quats: dict[str, Quaternion] = {}

    def _insert_smooth_quat(ob: bpy.types.Object, q: Quaternion, frame: int) -> None:
        prev = prev_quats.get(ob.name)
        if prev is not None and prev.dot(q) < 0.0:
            q = Quaternion((-q.w, -q.x, -q.y, -q.z))
        prev_quats[ob.name] = q.copy()
        ob.rotation_quaternion = q
        ob.keyframe_insert("rotation_quaternion", frame=frame)

    sample_frames = list(range(0, n_frames, frame_step))
    if sample_frames[-1] != n_frames:
        sample_frames.append(n_frames)

    for f in sample_frames:
        u = f / float(n_frames)
        u_periodic = 0.0 if f == n_frames else u

        for g in spec["gears"]:
            gob = gear_objs[g["id"]]
            ang = float(g.get("phase_deg", 0.0)) + 360.0 * int(g["turns_per_idle"]) * u
            rot = gk.axis_matrix(g["axis"]) @ Matrix.Rotation(math.radians(ang), 4, "Z")
            gob.location = Vector(g["center_m"])
            _insert_smooth_quat(gob, rot.to_quaternion(), f)

        p_deg = amp_p * math.sin(2.0 * math.pi * cyc_p * u_periodic)
        pendulum_ob.location = piv_p
        _insert_smooth_quat(pendulum_ob, Quaternion(ax_p, math.radians(p_deg)), f)

        for w_ob, w_cfg in wave_objs:
            w_ang = 360.0 * int(w_cfg["turns_per_idle"]) * u
            w_dz = float(w_cfg["amp_z_m"]) * math.sin(2.0 * math.pi * int(w_cfg["cycles_per_idle"]) * u_periodic + float(w_cfg["phase_rad"]))
            w_ob.location = Vector((0.0, 0.0, float(w_cfg["base_z_m"]) + w_dz))
            w_ob.keyframe_insert("location", frame=f)
            _insert_smooth_quat(w_ob, Quaternion(Vector((0.0, 0.0, 1.0)), math.radians(w_ang)), f)

        for r_ob, r_axis, r_turns in rotors:
            r_ang = 360.0 * int(r_turns) * u
            _insert_smooth_quat(r_ob, Quaternion(Vector(r_axis).normalized(), math.radians(r_ang)), f)

        for st_ob, k_st, n_st in esc_step_items:
            st_loc, st_q, st_sc = eval_spiral_esc_step_pose(esc_curve, k_st, n_st, u_periodic, active_frac=esc_active_frac)
            st_ob.location = st_loc
            st_ob.scale = st_sc
            st_ob.keyframe_insert("location", frame=f)
            st_ob.keyframe_insert("scale", frame=f)
            _insert_smooth_quat(st_ob, st_q, f)

    def _iter_action_fcurves(act_obj):
        if hasattr(act_obj, "fcurves"):
            yield from act_obj.fcurves
        if hasattr(act_obj, "layers"):
            for layer in act_obj.layers:
                for strip in getattr(layer, "strips", []):
                    for cbag in getattr(strip, "channelbags", []):
                        yield from getattr(cbag, "fcurves", [])

    for ob in anim_targets:
        act = actions[ob.name]
        for fc in _iter_action_fcurves(act):
            for kp_pt in fc.keyframe_points:
                kp_pt.interpolation = "LINEAR"
        track = ob.animation_data.nla_tracks.new()
        track.name = "idle"
        track.strips.new("idle", 0, act)
        ob.animation_data.action = None

    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = n_frames
    bpy.context.scene.render.fps = fps
    bpy.context.scene.frame_set(0)
    return len(anim_targets)


def _make_group_bvh(objs: list[bpy.types.Object]) -> BVHTree | None:
    verts_all: list[Vector] = []
    polys_all: list[list[int]] = []
    for ob in objs:
        if ob is None or ob.type != "MESH" or len(ob.data.polygons) == 0:
            continue
        mw = ob.matrix_world
        base = len(verts_all)
        verts_all.extend(mw @ v.co for v in ob.data.vertices)
        for p in ob.data.polygons:
            polys_all.append([base + vi for vi in p.vertices])
    if not polys_all:
        return None
    return BVHTree.FromPolygons(verts_all, polys_all)


def _build_qa_report(
    scene: bpy.types.Scene,
    gear_objs: dict[str, bpy.types.Object],
    auger_objs: list[bpy.types.Object],
    tower_qa: dict,
    houses_qa: dict,
    pines_qa: dict,
    esc_qa: dict,
    unique_tris: int,
    instanced_tris: int,
) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_chassis_body",
        "CW_outer_curtain_wall",
        "CW_canal_trough",
        "CW_canal_wave_ring_0",
        "CW_canal_wave_ring_1",
        "CW_canal_wave_ring_2",
        "CW_spiral_metal_mountain",
        "CW_spiral_rack_road",
        "CW_summit_plaza",
    )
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
    for aob in auger_objs:
        bm = bmesh.new()
        bm.from_mesh(aob.data)
        oe = sum(1 for e in bm.edges if e.is_boundary)
        nme = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        if oe != 0 or nme != 0:
            open_augers.append(f"{aob.name}:open={oe},non_manifold={nme}")

    wall_targets: dict[str, BVHTree] = {}
    for wnm in (
        "CW_chassis_body",
        "CW_copper_conduits",
        "CW_corner_pine_pads",
        "CW_outer_curtain_wall",
        "CW_canal_trough",
        "CW_spiral_metal_mountain",
        "CW_tier2_arcade_drum",
        "CW_tier3_arcade_drum",
        "CW_tier_house_decks",
        "CW_spiral_rack_road",
        "CW_summit_gear_gallery",
        "CW_summit_plaza",
        "CW_bridge_south",
        "CW_bridge_east",
        "CW_bridge_north",
        "CW_bridge_west",
    ):
        if wnm in by_name:
            bt = _make_group_bvh([by_name[wnm]])
            if bt is not None:
                wall_targets[wnm] = bt

    house_objs = [o for nm, o in by_name.items() if nm.startswith("CW_mech_house_")]
    hbvh = _make_group_bvh(house_objs)
    if hbvh is not None:
        wall_targets["CW_mech_houses"] = hbvh

    tw_root = bpy.data.objects.get("CW_clocktower_root")
    if tw_root is not None:
        tw_meshes = [o for o in tw_root.children_recursive if o.type == "MESH"]
        tbvh = _make_group_bvh(tw_meshes)
        if tbvh is not None:
            wall_targets["CW_clocktower_body"] = tbvh

    gear_wall_overlaps: list[str] = []
    for gid, gob in gear_objs.items():
        gb = _make_group_bvh([gob])
        if gb is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = gb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}:{len(ov)}")

    for aob in auger_objs:
        ab = _make_group_bvh([aob])
        if ab is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = ab.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"{aob.name}<->{wnm}:{len(ov)}")

    out_of_tray: list[str] = []
    for nm, ob in by_name.items():
        lim = H_FOOT + (2.80 if nm.startswith(("CW_copper_pine_", "CW_mech_house_")) else 0.35)
        mw = ob.matrix_world
        for v in ob.data.vertices:
            wc = mw @ v.co
            if abs(wc.x) > lim or abs(wc.y) > lim:
                out_of_tray.append(f"{nm}:({wc.x:.2f},{wc.y:.2f})")
                break

    return {
        "unique_triangles": unique_tris,
        "instanced_triangles": instanced_tris,
        "gears_count": len(gear_objs),
        "augers_count": len(auger_objs),
        "closed": closed,
        "open_gears": open_gears,
        "open_augers": open_augers,
        "gear_wall_overlaps": gear_wall_overlaps,
        "out_of_tray": out_of_tray,
        "clocktower": tower_qa,
        "houses": houses_qa,
        "pines": pines_qa,
        "escalator": esc_qa,
    }


def export_horological_idle_glb(slug: str, mech_path: Path, out_glb: Path) -> None:
    spec = json.loads(mech_path.read_text(encoding="utf-8"))
    out_glb = out_glb.resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    own_tmp_baked = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(out_glb.parent)))
    kit.MODELS_OUT_DIR = out_glb.parent
    kit.BAKED_DIR = own_tmp_baked
    try:
        scene, t0 = kit.init_blender_optix_scene(f"CLOCKWORK HOROLOGICAL IDLE v2 — {slug}")
        mats = build_horological_materials()
        root = kit.create_part_empty(scene, "CW_root")
        mon = kit.create_part_empty(scene, "CW_monument")
        mon.parent = root

        build_chassis_conduits_and_plaques(scene, mats, mon)
        wave_objs = build_outer_wall_canal_waves_and_bridges(scene, mats, root, mon, spec)
        esc_curve, esc_step_items, esc_qa = build_spiral_mountain_tiers_road_and_summit(scene, mats, root, mon, spec)
        tower_auger_ob, tower_rotors_dict, tower_qa = build_mechanized_clocktower_and_armillary(scene, mats, root, mon, spec)
        house_auger_objs, extra_spinners, houses_qa, pines_qa = build_mechanized_houses_and_copper_pines(scene, mats, root, mon, spec)

        gear_objs: dict[str, bpy.types.Object] = {}
        for g in spec["gears"]:
            gob = hkit.build_manifold_gear(scene, mats, g, root)
            place_gear_at_angle(gob, tuple(g["center_m"]), tuple(g["axis"]), float(g.get("phase_deg", 0.0)))
            gear_objs[g["id"]] = gob

        piv_pend = tuple(next(o["pivot_m"] for o in spec["oscillations"] if o["part"] == "CW_pendulum"))
        pendulum_ob = build_pendulum(scene, mats, root, piv_pend)

        bpy.context.view_layer.update()
        seen_meshes: set[str] = set()
        unique_tris = 0
        instanced_tris = 0
        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            slots = list(ob.data.materials)
            if not slots or any(s is None for s in slots):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
            ob.data.calc_loop_triangles()
            t_cnt = len(ob.data.loop_triangles)
            instanced_tris += t_cnt
            if ob.data.name not in seen_meshes:
                seen_meshes.add(ob.data.name)
                unique_tris += t_cnt
        if instanced_tris > 900_000:
            raise RuntimeError(f"Vượt ngân sách 900.000 tam giác instanced cho Bản cơ khí: {instanced_tris}")

        all_augers = [tower_auger_ob] + house_auger_objs
        qa_report = _build_qa_report(scene, gear_objs, all_augers, tower_qa, houses_qa, pines_qa, esc_qa, unique_tris, instanced_tris)

        all_rotors = list(tower_rotors_dict.values()) + extra_spinners
        n_anim = _bake_seamless_idle_clip(spec, gear_objs, pendulum_ob, wave_objs, all_rotors, esc_curve, esc_step_items, frame_step=2)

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
            export_frame_step=2,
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
            f"=== [HOROLOGICAL IDLE v2] {slug}: {len(gear_objs)} bánh răng, {n_anim} node chuyển động, "
            f"{unique_tris} unique tris ({instanced_tris} instanced) -> {out_glb} ({out_glb.stat().st_size / 1048576:.2f} MB) trong {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(own_tmp_baked, ignore_errors=True)
