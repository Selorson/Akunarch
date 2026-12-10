r"""
Bộ Kit Cơ Khí Hóa Công Nghiệp Hạng Nặng cho House E8-A:
Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh (`_grey_ash_clockwork_superstructures.py` — Chế độ C `horological_idle`).

Kế thừa 100% tinh hoa kiến trúc & chiến thuật của Bản thật v4 (`singularity_grey_ash_buffer_real_layout.py` & `real_parts.py`):
  1. Hẻm vực đứt gãy chữ Y chia cắt hoàn toàn 3 miền (`main_river_max_floor_z <= 5,2 m`, `north_rift_max_floor_z <= 7,2 m`),
     đúc thành vỏ địa hình giáp thép phay xước tán đinh dày `0,72 m` (`CW_armored_canyon_terrain`, `2-manifold`),
     lòng sông tấm thép uốn cong viền đồng (`CW_steel_river_channel`) & vách đá kim khí đa diện sắc cạnh (`CW_metallic_cliff_outcrops`).
  2. Hộp bệ thép cắt 4 khoang (`CW_chassis_body`, `Z_BOT = -2,20 m`, `2-manifold`) + 3 ống thủy lực đồng đỏ (`CW_copper_conduits`) +
     4 bảng đồng trơn không chữ (`CW_blank_plaques`) + dàn đại bánh răng truyền động & 7 mũi khoan công binh `2-flute auger` dưới gầm bệ.
  3. Hệ thống Phòng tuyến Tường Chắn tích hợp Lô cốt 0 + Lô cốt 1, 2 + Đài tháp thép `3,86 m` nâng pháo `ZU-23-2` vượt tường +
     4 xe cơ giới bọc giáp tỷ lệ 1:35 (`CAT 988K`, `8x8 Stryker`, `6x6 Gun-Truck`, `Tracked Tankette`) + Cầu cạn 5 trụ chữ H + Tàu bọc thép cơ khí 3 toa.
  4. Lõi Pháo Đài Khu 9 giáp thép tôi xanh 16 sống gân + Vành bánh răng hành tinh lõi + Tuabin năng lượng lõi 16 cánh đồng + 2 Tuabin quạt hút nóc +
     Lưới Phòng không 3 tầng (`2 × SAM Patriot/NASAMS`, Đài Rada mảng pha `AN/MPQ-65` xoay `360°`, `Pantsir-S1` + Rada sục sạo xoay `360°`,
     `CIWS Phalanx` + bó 6 nòng Gatling xoay nhanh, Đại bác `105mm`, Đại liên đôi) + Tháp Rada Parabol đồng `Ø 14,0 m` có vành răng lòng chảo +
     2 Đại Tua-bin Điện Gió cánh khung xương đồng – thép.
"""
from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import _aaa_monument_kit as kit
import gear_kit_blender as gk
from gear_math import root_radius
import singularity_grey_ash_buffer_real_layout as lay
import singularity_grey_ash_buffer_real_parts as rp

MM = 0.001
H_CHASSIS = 35.0
Z_CHASSIS_BOT = -2.20
Z_FLOOR_TOP = -1.55
SHELL_THICK = 0.72
CORE_LIFT_Z = 2.60  # Đế bàn xoay cơ khí nâng nhẹ Boong-ke & Tháp Rada khớp cao độ concept cơ khí (v ~ 148 px)
CLEAN_RUBBLE_GLB = Path(r"E:\Akunarch\projects\singularity-grey-ash-buffer\parts\e8a_rubble_pile_redo.glb")
CAM_FACE_YAW = rp.CAM_FACE_YAW


# ==============================================================================
# 1. HỆ VẬT LIỆU KIM KHÍ CHẾ TÁC ĐỒNG HỒ & CÔNG NGHIỆP HẠNG NẶNG (METALLIC <= 0.85)
# ==============================================================================

def _save_cw_pbr(name: str, col: np.ndarray, orm: np.ndarray, nor: np.ndarray, n_str: float = 0.90) -> bpy.types.Material:
    c_i = kit.save_np_img(col, kit.BAKED_DIR / f"{name.lower()}_col.jpg", is_data=False)
    o_i = kit.save_np_img(orm, kit.BAKED_DIR / f"{name.lower()}_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor, kit.BAKED_DIR / f"{name.lower()}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, c_i, o_i, n_i, normal_strength=n_str)


def _build_riveted_plate_mat(
    name: str,
    base_rgb: tuple[float, float, float],
    metallic: float = 0.76,
    rough_base: float = 0.34,
    grid_n: int = 0,
    brass_seams: bool = False,
) -> bpy.types.Material:
    """Kim loại phay xước chế tác đồng hồ tinh tế: mặc định nguyên tấm `grid_n = 0` (`0` chia ô kẻ gạch giả tạo!),
    chỉ tạo gân tấm nhẹ khi `grid_n > 0` trên thân vỏ kiến trúc."""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "metal_plate_02"
    tdir2 = kit.POLY_DIR / "textures" / "brushed_concrete"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    diff2 = kit.load_img_np(tdir2 / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = 0.62 * np.mean(diff, axis=2, keepdims=True) + 0.38 * np.mean(np.rot90(diff2, 1), axis=2, keepdims=True)
    base_c = np.array(base_rgb, dtype=np.float32)[None, None, :] * (0.78 + 0.46 * luma)

    if grid_n > 0:
        gx = np.abs((xx * grid_n) % 1.0 - 0.5)
        gy = np.abs((yy * grid_n) % 1.0 - 0.5)
        seam = ((gx > 0.484) | (gy > 0.484)).astype(np.float32)[:, :, None]
        rivet = (
            ((gx > 0.435) & (gx < 0.465) & (np.abs(((yy * grid_n * 6.0) % 1.0) - 0.5) < 0.11))
            | ((gy > 0.435) & (gy < 0.465) & (np.abs(((xx * grid_n * 6.0) % 1.0) - 0.5) < 0.11))
        ).astype(np.float32)[:, :, None]
        brass_c = np.array([0.74, 0.58, 0.30], dtype=np.float32)[None, None, :]
        if brass_seams:
            col = base_c * (1.0 - 0.18 * seam) + brass_c * (0.20 * rivet)
        else:
            col = base_c * (1.0 - 0.16 * seam) + (base_c * 1.20) * (0.16 * rivet)
        ao = np.clip(0.94 - 0.15 * seam + 0.04 * rivet, 0.48, 1.0)
    else:
        # Bề mặt kim loại phay xước tự nhiên nguyên khối (0 đường kẻ ô bàn cờ!)
        patina = 0.92 + 0.16 * np.mean(diff2, axis=2, keepdims=True)
        col = base_c * patina
        ao = np.clip(0.86 + 0.18 * luma, 0.52, 1.0)

    col = np.clip(col, 0.05, 0.92)
    rough = np.clip(rough_base + 0.20 * (rgh - 0.5), 0.22, 0.66)
    met = np.full_like(rough, metallic)
    orm = np.concatenate([ao, rough, met], axis=2)
    return _save_cw_pbr(name, col, orm, nor, n_str=0.82)


def _build_artdeco_bronze_mat() -> bpy.types.Material:
    """Vật liệu đồng thiếc Art Deco có rãnh cửa sổ dọc sẫm sắc nét đúng 1:1 cao ốc thứ hai trong ảnh gốc `c4`!"""
    res = 512
    tdir = kit.POLY_DIR / "textures" / "metal_plate_02"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)

    # 8 rãnh cửa sổ dọc Art Deco + thanh đố tầng ngang mảnh
    win_x = (np.abs(((xx * 8.0) % 1.0) - 0.5) < 0.24).astype(np.float32)
    win_y = (np.abs(((yy * 18.0) % 1.0) - 0.5) < 0.34).astype(np.float32)
    recess = (win_x * win_y)[:, :, None]
    flute = (np.abs(((xx * 8.0) % 1.0) - 0.5) > 0.42).astype(np.float32)[:, :, None]

    pewter = np.array([0.46, 0.41, 0.33], dtype=np.float32)[None, None, :] * (0.80 + 0.42 * luma)
    brass_rib = np.array([0.66, 0.54, 0.32], dtype=np.float32)[None, None, :] * (0.84 + 0.32 * luma)
    dark_win = np.array([0.13, 0.14, 0.17], dtype=np.float32)[None, None, :]
    col = pewter * (1.0 - 0.35 * flute) + brass_rib * (0.35 * flute)
    col = np.clip(col * (1.0 - 0.82 * recess) + dark_win * (0.82 * recess), 0.05, 0.90)
    ao = np.clip(0.94 - 0.42 * recess, 0.35, 1.0)
    rough = np.clip(0.36 + 0.16 * rgh - 0.10 * recess, 0.20, 0.62)
    orm = np.concatenate([ao, rough, np.full_like(rough, 0.76)], axis=2)
    return _save_cw_pbr("CW_artdeco_fluted_bronze", col, orm, nor, n_str=0.85)


def _build_helipad_brass_h_mat() -> tuple[bpy.types.Material, bool]:
    res = 512
    tdir = kit.POLY_DIR / "textures" / "metal_plate_02"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)
    rr = np.hypot(xx - 0.5, yy - 0.5)
    ring = ((rr > 0.34) & (rr < 0.385)).astype(np.float32)
    border = ((np.abs(xx - 0.5) > 0.44) | (np.abs(yy - 0.5) > 0.44)).astype(np.float32) * ((np.abs(xx - 0.5) < 0.475) & (np.abs(yy - 0.5) < 0.475)).astype(np.float32)
    h_left = ((xx > 0.35) & (xx < 0.405) & (np.abs(yy - 0.5) < 0.19)).astype(np.float32)
    h_right = ((xx > 0.595) & (xx < 0.65) & (np.abs(yy - 0.5) < 0.19)).astype(np.float32)
    h_bar = ((xx >= 0.39) & (xx <= 0.61) & (np.abs(yy - 0.5) < 0.032)).astype(np.float32)
    mark = np.clip(ring + border + h_left + h_right + h_bar, 0.0, 1.0)[:, :, None]

    slate = np.array([0.23, 0.28, 0.36], dtype=np.float32)[None, None, :] * (0.78 + 0.45 * luma)
    brass = np.array([0.88, 0.68, 0.28], dtype=np.float32)[None, None, :] * (0.85 + 0.30 * luma)
    col = np.clip(slate * (1.0 - 0.88 * mark) + brass * (0.88 * mark), 0.06, 0.95)
    rough = np.clip(0.36 + 0.16 * rgh - 0.08 * mark, 0.22, 0.62)
    met = np.full_like(rough, 0.78)
    orm = np.concatenate([np.full_like(rough, 0.94), rough, met], axis=2)
    has_h = float(np.mean(h_bar)) > 0.002 and float(np.mean(h_left)) > 0.004
    return _save_cw_pbr("CW_helipad_brass_h", col, orm, nor, n_str=0.72), has_h


def _build_brass_hazard_mat() -> bpy.types.Material:
    res = 256
    tdir = kit.POLY_DIR / "textures" / "metal_plate_02"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    luma = np.mean(diff, axis=2, keepdims=True)
    stripe = (((xx + yy) * 7.0) % 1.0 < 0.52).astype(np.float32)[:, :, None]
    gold = np.array([0.86, 0.64, 0.20], dtype=np.float32)[None, None, :] * (0.82 + 0.34 * luma)
    dark = np.array([0.14, 0.16, 0.20], dtype=np.float32)[None, None, :] * (0.80 + 0.35 * luma)
    col = np.clip(dark * (1.0 - stripe) + gold * stripe, 0.05, 0.94)
    rough = np.clip(0.34 + 0.16 * rgh, 0.22, 0.58)
    orm = np.concatenate([np.full_like(rough, 0.93), rough, np.full_like(rough, 0.76)], axis=2)
    return _save_cw_pbr("CW_brass_hazard_stripe", col, orm, nor, n_str=0.75)


def _build_amber_dome_glass() -> bpy.types.Material:
    res = 256
    tdir = kit.POLY_DIR / "textures" / "metal_plate_02"
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    luma = np.mean(diff, axis=2, keepdims=True)
    rgb = np.clip(np.array([0.78, 0.60, 0.28], dtype=np.float32)[None, None, :] * (0.84 + 0.30 * luma), 0.10, 0.95)
    alpha = np.full((res, res, 1), 0.56, dtype=np.float32)
    rgba = np.concatenate([rgb, alpha], axis=2)
    orm = np.concatenate([np.ones((res, res, 1), dtype=np.float32), np.full((res, res, 1), 0.16, dtype=np.float32), np.full((res, res, 1), 0.25, dtype=np.float32)], axis=2)
    c_i = kit.save_np_img(rgba, kit.BAKED_DIR / "cw_amber_dome_col.png", is_data=False)
    o_i = kit.save_np_img(orm, kit.BAKED_DIR / "cw_amber_dome_orm.jpg", is_data=True)
    n_i = kit.save_np_img(nor, kit.BAKED_DIR / "cw_amber_dome_nor.jpg", is_data=True)
    mat = kit.make_principled_gltf_material("CW_amber_dome_glass", c_i, o_i, n_i, normal_strength=0.35)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    col_tex = next((n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image == c_i), None)
    if bsdf and col_tex and "Alpha" in bsdf.inputs:
        mat.node_tree.links.new(col_tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


def build_horological_materials() -> tuple[dict[str, bpy.types.Material], bool]:
    helipad_mat, has_h = _build_helipad_brass_h_mat()
    artdeco_mat = _build_artdeco_bronze_mat()
    mats = {
        # Bảng màu Kim Khí Công Nghiệp – Đồng Hồ Sang Trọng (ấm đồng thiếc cổ & thép chì phay; thép tôi xanh chỉ dành riêng cho Lõi Khu 9 & Tháp Khung Cơ Khí đúng tranh gốc!)
        "brass_gold": _build_riveted_plate_mat("CW_brass_gold", (0.76, 0.60, 0.28), metallic=0.80, rough_base=0.29, grid_n=0),
        "brass_warm": _build_riveted_plate_mat("CW_brass_warm", (0.61, 0.48, 0.27), metallic=0.76, rough_base=0.34, grid_n=2),
        "aged_bronze": _build_riveted_plate_mat("CW_aged_bronze", (0.41, 0.36, 0.29), metallic=0.69, rough_base=0.39, grid_n=3, brass_seams=True),
        "copper_pipe": _build_riveted_plate_mat("CW_copper_pipe", (0.74, 0.41, 0.25), metallic=0.81, rough_base=0.28, grid_n=0),
        "gunmetal": _build_riveted_plate_mat("CW_gunmetal_chassis", (0.23, 0.23, 0.24), metallic=0.71, rough_base=0.40, grid_n=2, brass_seams=True),
        "blued_steel": _build_riveted_plate_mat("CW_blued_steel_core", (0.20, 0.26, 0.35), metallic=0.79, rough_base=0.32, grid_n=3, brass_seams=True),
        "core_rib_steel": _build_riveted_plate_mat("CW_core_rib_steel", (0.29, 0.35, 0.43), metallic=0.80, rough_base=0.30, grid_n=2, brass_seams=True),
        "silver_steel": _build_riveted_plate_mat("CW_silver_steel_deck", (0.32, 0.31, 0.30), metallic=0.66, rough_base=0.44, grid_n=0),
        "dark_recess": _build_riveted_plate_mat("CW_dark_recess_iron", (0.12, 0.13, 0.15), metallic=0.66, rough_base=0.48, grid_n=0),
        "oxide_copper_bridge": _build_riveted_plate_mat("CW_oxide_copper_bridge", (0.50, 0.28, 0.19), metallic=0.73, rough_base=0.39, grid_n=2, brass_seams=True),
        "facet_cliff_bronze": _build_riveted_plate_mat("CW_facet_cliff_bronze", (0.44, 0.37, 0.29), metallic=0.65, rough_base=0.43, grid_n=0),
        "dark_tire_iron": _build_riveted_plate_mat("CW_dark_lug_iron", (0.17, 0.18, 0.20), metallic=0.68, rough_base=0.52, grid_n=0),
        "artdeco_fluted": artdeco_mat,
        "hazard_stripe": _build_brass_hazard_mat(),
        "helipad_h": helipad_mat,
        "dome_glass": _build_amber_dome_glass(),
    }
    mats.update({
        "bunker_concrete": mats["aged_bronze"],
        "concrete_dark": mats["gunmetal"],
        "dark_armor": mats["blued_steel"],
        "armor_rib": mats["core_rib_steel"],
        "rusted_steel": mats["aged_bronze"],
        "armored_train": mats["gunmetal"],
        "bridge_red": mats["oxide_copper_bridge"],
        "cable_steel": mats["brass_warm"],
        "asphalt_road": mats["silver_steel"],
        "artdeco_stone": mats["artdeco_fluted"],
        "glass_curtain": mats["blued_steel"],
        "crate_olive": mats["aged_bronze"],
        "yellow_machinery": mats["brass_gold"],
        "radar_dish": mats["brass_gold"],
        "turbine_white": mats["blued_steel"],
        "tunnel_void": mats["dark_recess"],
        "tire_rubber": mats["dark_tire_iron"],
    })
    return mats, has_h


# ==============================================================================
# 2. TIỆN ÍCH BMESH KHÉP KÍN `2-MANIFOLD` TUYỆT ĐỐI (`OPEN_EDGES == 0`)
# ==============================================================================

def finalize_bmesh_object(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    bm: bmesh.types.BMesh,
    mat_names: list[str],
    name: str,
    parent: bpy.types.Object | None,
    uv_scale: float = 0.28,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_xyz: tuple[float, float, float] | None = None,
    merge_verts: bool = False,
) -> bpy.types.Object:
    if merge_verts:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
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
    for mn in mat_names:
        me.materials.append(mats_dict[mn])
    ob = bpy.data.objects.new(name, me)
    if rot_xyz is not None:
        ob.rotation_mode = "XYZ"
        ob.rotation_euler = rot_xyz
    else:
        ob.rotation_mode = "QUATERNION"
    ob.location = location
    scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def add_disjoint_box(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_idx: int,
    rot_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    rx, ry, rz = rot_xyz
    R = Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
    M = Matrix.Translation(center) @ R @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx
            f.smooth = False


def add_disjoint_beam(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    w: float,
    h: float,
    mat_idx: int,
) -> None:
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    L = d.length
    if L < 1e-4:
        return
    u = d / L
    up = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.96 else Vector((1.0, 0.0, 0.0))
    rx = up.cross(u).normalized()
    ry = u.cross(rx).normalized()
    c = (v0 + v1) * 0.5
    M = Matrix((
        (rx.x * w, ry.x * h, u.x * L, c.x),
        (rx.y * w, ry.y * h, u.y * L, c.y),
        (rx.z * w, ry.z * h, u.z * L, c.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx
            f.smooth = False


def add_closed_lathe(
    bm: bmesh.types.BMesh,
    M: Matrix,
    profile_rz: list[tuple[float, float]],
    seg: int,
    mat_idx: int,
    smooth: bool = False,
) -> None:
    pts = list(profile_rz)
    if pts[0][0] > 1e-5:
        pts = [(0.0, pts[0][1])] + pts
    if pts[-1][0] > 1e-5:
        pts = pts + [(0.0, pts[-1][1])]
    rings: list[list[bmesh.types.BMVert]] = []
    for r, z in pts:
        if r <= 1e-5:
            rings.append([bm.verts.new(M @ Vector((0.0, 0.0, z)))])
        else:
            rings.append([
                bm.verts.new(M @ Vector((r * math.cos(2.0 * math.pi * k / seg), r * math.sin(2.0 * math.pi * k / seg), z)))
                for k in range(seg)
            ])
    for i in range(len(rings) - 1):
        ra, rb = rings[i], rings[i + 1]
        if len(ra) == 1 and len(rb) == 1:
            continue
        if len(ra) == 1:
            for k in range(seg):
                kn = (k + 1) % seg
                fc = bm.faces.new((ra[0], rb[kn], rb[k]))
                fc.material_index = mat_idx
                fc.smooth = smooth
        elif len(rb) == 1:
            for k in range(seg):
                kn = (k + 1) % seg
                fc = bm.faces.new((ra[k], ra[kn], rb[0]))
                fc.material_index = mat_idx
                fc.smooth = smooth
        else:
            for k in range(seg):
                kn = (k + 1) % seg
                fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
                fc.material_index = mat_idx
                fc.smooth = smooth


def add_annular_collar_bm(
    bm: bmesh.types.BMesh,
    M: Matrix,
    z0: float,
    z1: float,
    r_in: float,
    r_out: float,
    seg: int,
    mat_idx: int,
) -> None:
    bo = [bm.verts.new(M @ Vector((r_out * math.cos(2 * math.pi * k / seg), r_out * math.sin(2 * math.pi * k / seg), z0))) for k in range(seg)]
    to = [bm.verts.new(M @ Vector((r_out * math.cos(2 * math.pi * k / seg), r_out * math.sin(2 * math.pi * k / seg), z1))) for k in range(seg)]
    bi = [bm.verts.new(M @ Vector((r_in * math.cos(2 * math.pi * k / seg), r_in * math.sin(2 * math.pi * k / seg), z0))) for k in range(seg)]
    ti = [bm.verts.new(M @ Vector((r_in * math.cos(2 * math.pi * k / seg), r_in * math.sin(2 * math.pi * k / seg), z1))) for k in range(seg)]
    for k in range(seg):
        kn = (k + 1) % seg
        bm.faces.new((bo[k], bo[kn], to[kn], to[k])).material_index = mat_idx
        bm.faces.new((bi[kn], bi[k], ti[k], ti[kn])).material_index = mat_idx
        bm.faces.new((to[k], to[kn], ti[kn], ti[k])).material_index = mat_idx
        bm.faces.new((bi[kn], bi[k], bo[k], bo[kn])).material_index = mat_idx


def add_toothed_collar_bm(
    bm: bmesh.types.BMesh,
    M: Matrix,
    r_in: float,
    r_root: float,
    r_tip: float,
    z0: float,
    z1: float,
    n_teeth: int,
    mat_gear: int,
    mat_hub: int,
) -> None:
    n_seg = n_teeth * 4
    out_b, out_t = [], []
    for k in range(n_seg):
        ang = 2.0 * math.pi * k / n_seg
        sub = k % 4
        r = r_tip if sub in (1, 2) else r_root
        if sub in (1, 2):
            ang += (-0.018 if sub == 1 else 0.018) * (2.0 * math.pi / n_teeth)
        px, py = r * math.cos(ang), r * math.sin(ang)
        out_b.append(bm.verts.new(M @ Vector((px, py, z0))))
        out_t.append(bm.verts.new(M @ Vector((px, py, z1))))
    if r_in > 1e-4:
        in_b, in_t = [], []
        for k in range(n_seg):
            ang = 2.0 * math.pi * k / n_seg
            px, py = r_in * math.cos(ang), r_in * math.sin(ang)
            in_b.append(bm.verts.new(M @ Vector((px, py, z0))))
            in_t.append(bm.verts.new(M @ Vector((px, py, z1))))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new((out_b[k], out_b[kn], out_t[kn], out_t[k])).material_index = mat_gear
            bm.faces.new((in_b[kn], in_b[k], in_t[k], in_t[kn])).material_index = mat_hub
            bm.faces.new((in_t[k], out_t[k], out_t[kn], in_t[kn])).material_index = mat_gear
            bm.faces.new((out_b[k], in_b[k], in_b[kn], out_b[kn])).material_index = mat_gear
    else:
        cb = bm.verts.new(M @ Vector((0.0, 0.0, z0)))
        ct = bm.verts.new(M @ Vector((0.0, 0.0, z1)))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new((out_b[k], out_b[kn], out_t[kn], out_t[k])).material_index = mat_gear
            bm.faces.new((cb, out_b[kn], out_b[k])).material_index = mat_hub
            bm.faces.new((ct, out_t[k], out_t[kn])).material_index = mat_hub


def add_u_pipe_bm(
    bm: bmesh.types.BMesh,
    waypoints: list[tuple[float, float, float]],
    radius: float,
    mat_idx: int,
    n_seg: int = 12,
) -> None:
    pts = [Vector(p) for p in waypoints]
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            t_sum = (pts[i] - pts[i - 1]).normalized() + (pts[i + 1] - pts[i]).normalized()
            tan = t_sum.normalized() if t_sum.length > 1e-5 else (pts[i + 1] - pts[i]).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        n1 = tan.cross(up).normalized()
        n2 = tan.cross(n1).normalized()
        rings.append([
            bm.verts.new(p + n1 * (radius * math.cos(2.0 * math.pi * k / n_seg)) + n2 * (radius * math.sin(2.0 * math.pi * k / n_seg)))
            for k in range(n_seg)
        ])
    for a, b in zip(rings, rings[1:]):
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            fc = bm.faces.new((a[k], a[kn], b[kn], b[k]))
            fc.material_index = mat_idx
            fc.smooth = True
    c0 = bm.verts.new(pts[0])
    c1 = bm.verts.new(pts[-1])
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        bm.faces.new((c0, rings[0][kn], rings[0][k])).material_index = mat_idx
        bm.faces.new((c1, rings[-1][k], rings[-1][kn])).material_index = mat_idx


# ==============================================================================
# 3. BÁNH RĂNG CÔNG NGHIỆP `2-MANIFOLD` & MŨI KHOAN CÔNG BINH `2-FLUTE AUGER`
# ==============================================================================

def build_manifold_gear(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    spec: dict,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_mm", 320.0)) * MM
    style = spec.get("style", "spoked_6")

    mats = ["brass_gold", "brass_warm", "aged_bronze", "gunmetal"]
    bm = bmesh.new()
    samples_n = 2 if z >= 88 else 3
    outline = gk.gear_outline(m, z, samples=samples_n)
    n = len(outline)
    rf_m = root_radius(m, z) * MM
    a0 = math.atan2(outline[0][1], outline[0][0])

    if style == "ring_hollow":
        r_bore = max(0.20, float(spec.get("inner_bore_m", rf_m * 0.72)))
        r_bore = min(r_bore, rf_m - 0.08)
        vo_b = [bm.verts.new((x * MM, y * MM, -t * 0.5)) for x, y in outline]
        vo_t = [bm.verts.new((x * MM, y * MM, t * 0.5)) for x, y in outline]
        vi_b = [bm.verts.new((r_bore * math.cos(a0 + 2 * math.pi * i / n), r_bore * math.sin(a0 + 2 * math.pi * i / n), -t * 0.5)) for i in range(n)]
        vi_t = [bm.verts.new((r_bore * math.cos(a0 + 2 * math.pi * i / n), r_bore * math.sin(a0 + 2 * math.pi * i / n), t * 0.5)) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((vo_b[i], vo_b[j], vo_t[j], vo_t[i])).material_index = 0
            bm.faces.new((vi_b[j], vi_b[i], vi_t[i], vi_t[j])).material_index = 3
            bm.faces.new((vi_t[i], vo_t[i], vo_t[j], vi_t[j])).material_index = 0
            bm.faces.new((vo_b[i], vi_b[i], vi_b[j], vo_b[j])).material_index = 0
        if rf_m - r_bore > 0.24:
            add_annular_collar_bm(bm, Matrix.Identity(4), t * 0.505, t * 0.59, r_bore + 0.04, rf_m * 0.95, 32, mat_idx=1)
            add_annular_collar_bm(bm, Matrix.Identity(4), -t * 0.59, -t * 0.505, r_bore + 0.04, rf_m * 0.95, 32, mat_idx=1)
    else:
        rim_in_m = max(0.24, rf_m * 0.74)
        hub_r_m = max(0.16, min(rim_in_m * 0.36, rf_m * 0.28))
        vo_b = [bm.verts.new((x * MM, y * MM, -t * 0.5)) for x, y in outline]
        vo_t = [bm.verts.new((x * MM, y * MM, t * 0.5)) for x, y in outline]
        vi_b = [bm.verts.new((rim_in_m * math.cos(a0 + 2 * math.pi * i / n), rim_in_m * math.sin(a0 + 2 * math.pi * i / n), -t * 0.5)) for i in range(n)]
        vi_t = [bm.verts.new((rim_in_m * math.cos(a0 + 2 * math.pi * i / n), rim_in_m * math.sin(a0 + 2 * math.pi * i / n), t * 0.5)) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((vo_b[i], vo_b[j], vo_t[j], vo_t[i])).material_index = 0
            bm.faces.new((vi_b[j], vi_b[i], vi_t[i], vi_t[j])).material_index = 2
            bm.faces.new((vi_t[i], vo_t[i], vo_t[j], vi_t[j])).material_index = 0
            bm.faces.new((vo_b[i], vi_b[i], vi_b[j], vo_b[j])).material_index = 0

        is_heavy = bool(spec.get("heavy_drum", False))
        flange_z = t * (0.60 if is_heavy else 0.56)
        add_annular_collar_bm(bm, Matrix.Identity(4), t * 0.505, flange_z, rim_in_m * 0.97, rf_m * 0.95, 28, mat_idx=1)
        add_annular_collar_bm(bm, Matrix.Identity(4), -flange_z, -t * 0.505, rim_in_m * 0.97, rf_m * 0.95, 28, mat_idx=1)

        prof_hub = [
            (0.0, -t * 0.68),
            (hub_r_m * 1.05, -t * 0.68),
            (hub_r_m * 1.18, -t * 0.42),
            (hub_r_m * 1.18, t * 0.42),
            (hub_r_m * 1.05, t * 0.68),
            (0.0, t * 0.68),
        ]
        add_closed_lathe(bm, Matrix.Identity(4), prof_hub, 20, mat_idx=0, smooth=True)

        n_spokes = 8 if style == "spoked_8" else 6
        sp_len = max(0.05, (rim_in_m - hub_r_m * 1.12) - 0.02)
        sp_mid = hub_r_m * 1.12 + 0.5 * sp_len + 0.01
        sp_w = max(0.14, min(0.58, rim_in_m * (0.14 if n_spokes == 8 else 0.17)))
        sp_thk = t * (0.84 if is_heavy else 0.72)
        for ks in range(n_spokes):
            ang_s = 2.0 * math.pi * ks / n_spokes
            add_disjoint_box(
                bm,
                (sp_mid * math.cos(ang_s), sp_mid * math.sin(ang_s), 0.0),
                (sp_len, sp_w, sp_thk),
                mat_idx=1 if style == "floral_6" else 0,
                rot_xyz=(0.0, 0.0, ang_s),
            )
            if style == "floral_6" and sp_len > 0.45:
                r_fl = hub_r_m * 1.12 + 0.62 * sp_len
                add_disjoint_box(
                    bm,
                    (r_fl * math.cos(ang_s), r_fl * math.sin(ang_s), 0.0),
                    (sp_w * 1.15, sp_w * 1.85, sp_thk * 1.06),
                    mat_idx=0,
                    rot_xyz=(0.0, 0.0, ang_s + math.pi * 0.25),
                )

    return finalize_bmesh_object(scene, mats_dict, bm, mats, f"CW_{gid}", parent, uv_scale=0.45)


def build_engineering_auger(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    spec: dict,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Mũi khoan công binh hạng nặng `2-flute double-helix auger` (`2-manifold` 100%) có thân vít xoắn đôi sắc cạnh,
    đầu mũi khoan chóp nhọn công nghiệp & đốt vành bánh răng đồng dẫn động tự xoay quanh trục Z cục bộ!
    """
    aid = spec["id"]
    length = float(spec["length_m"])
    r_core = float(spec.get("r_core_m", 0.34))
    r_flute = float(spec.get("r_flute_m", 0.34))
    n_turns = float(spec.get("helix_turns", 5.5))

    bm = bmesh.new()
    n_slices = 44
    seg = 16
    rings = []
    flute_flags = []
    for iz in range(n_slices + 1):
        u = iz / float(n_slices)
        z = (u - 0.5) * length
        if u < 0.08:
            taper = 0.45 + 0.55 * (u / 0.08)
        elif u <= 0.84:
            taper = 1.0
        else:
            u_tip = (1.0 - u) / 0.16
            taper = max(0.06, u_tip ** 0.72)
        twist = 2.0 * math.pi * n_turns * u
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            c2 = math.cos(2.0 * (ang - twist))
            blade = (max(0.0, c2) ** 1.25) if (0.10 < u < 0.94) else 0.0
            r = taper * r_core + taper * r_flute * blade
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            f_row.append(blade > 0.24)
        rings.append(ring)
        flute_flags.append(f_row)

    for iz in range(n_slices):
        ra, rb = rings[iz], rings[iz + 1]
        fa, fb = flute_flags[iz], flute_flags[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            is_blade = (fa[k] and fa[kn]) or (fb[k] and fb[kn])
            fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            fc.material_index = 0 if is_blade else 2
            fc.smooth = True

    cb = bm.verts.new((0.0, 0.0, -0.5 * length))
    ct = bm.verts.new((0.0, 0.0, +0.5 * length))
    for k in range(seg):
        kn = (k + 1) % seg
        bm.faces.new((cb, rings[0][kn], rings[0][k])).material_index = 2
        bm.faces.new((ct, rings[-1][k], rings[-1][kn])).material_index = 0

    # Đốt vành bánh răng đồng dẫn động ở chuôi mũi khoan (`u = 0.16` và `u = 0.52`)
    for u_col in (0.16, 0.52):
        zc = (u_col - 0.5) * length
        rg_in = (r_core + r_flute) + 0.02
        rg_root = rg_in + r_core * 0.24
        rg_tip = rg_root + r_core * 0.32
        hh = max(0.14, min(0.32, length * 0.032))
        add_toothed_collar_bm(bm, Matrix.Identity(4), rg_in, rg_root, rg_tip, zc - hh, zc + hh, 14, 0, 1)

    ob = finalize_bmesh_object(scene, mats_dict, bm, ["brass_gold", "copper_pipe", "blued_steel"], aid, parent, uv_scale=0.65)
    rot = gk.axis_matrix(spec["axis"])
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = rot.to_quaternion()
    ob.location = Vector(spec["center_m"])
    return ob


# ==============================================================================
# 4. VỎ ĐỊA HÌNH GIÁP THÉP TÁN ĐINH HẺM VỰC CHỮ Y & HỘP BỆ THÉP CẮT 4 KHOANG
# ==============================================================================

def build_armored_canyon_terrain_and_river(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    parent: bpy.types.Object,
) -> None:
    """Vỏ địa hình giáp thép phay xước tán đinh dày `0,72 m` (`CW_armored_canyon_terrain` `2-manifold` tuyệt đối!)
    giữ nguyên 100% Hẻm Vực Đứt Gãy Chữ Y của Bản thật v4 nhưng tạo khoảng rỗng cơ khí rộng thênh thang bên dưới
    cho toàn bộ 4 khoang bánh răng & mũi khoan công binh (`0` giao cắt)!
    """
    N = 176
    xs = np.linspace(-H_CHASSIS, H_CHASSIS, N + 1)
    ys = np.linspace(-H_CHASSIS, H_CHASSIS, N + 1)
    XX, YY = np.meshgrid(xs, ys, indexing="ij")
    ZZ = lay.terrain_height_grid(XX, YY)
    ZZ_BOT = ZZ - SHELL_THICK

    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")

    top_v = [[bm.verts.new((float(XX[i, j]), float(YY[i, j]), float(ZZ[i, j]))) for j in range(N + 1)] for i in range(N + 1)]
    bot_v = [[bm.verts.new((float(XX[i, j]), float(YY[i, j]), float(ZZ_BOT[i, j]))) for j in range(N + 1)] for i in range(N + 1)]

    cx_grid = 0.25 * (XX[:-1, :-1] + XX[1:, :-1] + XX[1:, 1:] + XX[:-1, 1:])
    cy_grid = 0.25 * (YY[:-1, :-1] + YY[1:, :-1] + YY[1:, 1:] + YY[:-1, 1:])
    d_main_g, _ = lay.main_river_distance(cx_grid, cy_grid)
    d_rift_g, _ = lay.north_rift_distance(cx_grid, cy_grid)

    for i in range(N):
        for j in range(N):
            ft = bm.faces.new((top_v[i][j], top_v[i + 1][j], top_v[i + 1][j + 1], top_v[i][j + 1]))
            ft.normal_update()
            ft.smooth = True
            fb = bm.faces.new((bot_v[i][j + 1], bot_v[i + 1][j + 1], bot_v[i + 1][j], bot_v[i][j]))
            fb.material_index = 3
            fb.smooth = False

            cx, cy = float(cx_grid[i, j]), float(cy_grid[i, j])
            cz = 0.25 * (top_v[i][j].co.z + top_v[i + 1][j].co.z + top_v[i + 1][j + 1].co.z + top_v[i][j + 1].co.z)
            in_bed = (float(d_main_g[i, j]) < 3.85 and cz < 6.25) or (float(d_rift_g[i, j]) < 2.45 and cz < 7.85)
            in_road = (abs(cx - lay.LOWER_ROAD_X) < 2.55 and -34.4 < cy < lay.LOWER_PORTAL_Y + 0.6 and cz < 10.2)
            if in_bed:
                ft.material_index = 2  # Lòng kênh thép sẫm
            elif in_road:
                ft.material_index = 0  # Tuyến đường tấm thép phay
            elif ft.normal.z < 0.74:
                ft.material_index = 1  # Vách hẻm vực đồng thiếc mượt không răng cưa bóng nắng
            else:
                ft.material_index = 0  # Mặt boong cao nguyên thép phay tán đinh

    perim_ij: list[tuple[int, int]] = (
        [(i, 0) for i in range(N)]
        + [(N, j) for j in range(N)]
        + [(i, N) for i in range(N, 0, -1)]
        + [(0, j) for j in range(N, 0, -1)]
    )
    m_p = len(perim_ij)
    for k in range(m_p):
        i0, j0 = perim_ij[k]
        i1, j1 = perim_ij[(k + 1) % m_p]
        fs = bm.faces.new((bot_v[i0][j0], bot_v[i1][j1], top_v[i1][j1], top_v[i0][j0]))
        fs.material_index = 4  # Diềm viền đồng vàng quanh mép boong cắt!

    finalize_bmesh_object(
        scene,
        mats,
        bm,
        ["silver_steel", "facet_cliff_bronze", "gunmetal", "dark_recess", "brass_warm"],
        "CW_armored_canyon_terrain",
        parent,
        uv_scale=0.09,
    )

    # Lòng sông tấm thép cong tán đinh có 2 gờ dẫn hướng đồng vàng nổi (`CW_steel_river_channel`)
    bm_ch = bmesh.new()
    n_seg = 42
    # Lấy quỹ đạo mượt dọc MAIN_RIVER_PTS bên trong [-32.2, +32.2] để mép gờ 2.4m nằm gọn 100% trong hộp bệ!
    t_samples = np.linspace(0.06, 0.94, n_seg + 1)
    seg_lens = np.hypot(np.diff(lay.MAIN_RIVER_PTS[:, 0]), np.diff(lay.MAIN_RIVER_PTS[:, 1]))
    cum_s = np.concatenate([[0.0], np.cumsum(seg_lens)])
    tot_s = float(cum_s[-1])
    c_pts: list[Vector] = []
    for ts in t_samples:
        target_s = ts * tot_s
        idx_s = min(len(seg_lens) - 1, max(0, int(np.searchsorted(cum_s, target_s) - 1)))
        loc_u = (target_s - float(cum_s[idx_s])) / max(1e-6, float(seg_lens[idx_s]))
        px = float(lay.MAIN_RIVER_PTS[idx_s, 0] + (lay.MAIN_RIVER_PTS[idx_s + 1, 0] - lay.MAIN_RIVER_PTS[idx_s, 0]) * loc_u)
        py = float(lay.MAIN_RIVER_PTS[idx_s, 1] + (lay.MAIN_RIVER_PTS[idx_s + 1, 1] - lay.MAIN_RIVER_PTS[idx_s, 1]) * loc_u)
        px = max(-32.2, min(32.2, px))
        py = max(-32.2, min(32.2, py))
        pz = lay.terrain_height_at(px, py) + 0.05
        c_pts.append(Vector((px, py, pz)))

    p1_xy = lay.bridge_point(lay.BRIDGE_T1)
    uv_ch = bm_ch.loops.layers.uv.new("UVMap")
    # Chia thành các dải liên tục mượt 2-manifold (0 gãy răng cưa bậc thang!), chừa khoang sạch quanh móng Trụ 1 cầu treo
    runs_ch: list[list[Vector]] = []
    cur_run: list[Vector] = []
    for pt_c in c_pts:
        if math.hypot(pt_c.x - p1_xy[0], pt_c.y - p1_xy[1]) < 3.55:
            if len(cur_run) >= 3:
                runs_ch.append(cur_run)
            cur_run = []
        else:
            cur_run.append(pt_c)
    if len(cur_run) >= 3:
        runs_ch.append(cur_run)

    for run_pts in runs_ch:
        bed_rings: list[list[tuple[float, float, float]]] = []
        curb_L_rings: list[list[tuple[float, float, float]]] = []
        curb_R_rings: list[list[tuple[float, float, float]]] = []
        for idx_p, pt_c in enumerate(run_pts):
            if idx_p == 0:
                tan = run_pts[1] - run_pts[0]
            elif idx_p == len(run_pts) - 1:
                tan = run_pts[-1] - run_pts[-2]
            else:
                tan = run_pts[idx_p + 1] - run_pts[idx_p - 1]
            tan.z = 0.0
            if tan.length < 1e-4:
                tan = Vector((1.0, 0.0, 0.0))
            tan.normalize()
            nrm = Vector((-tan.y, tan.x, 0.0))
            zl = lay.terrain_height_at(pt_c.x - nrm.x * 2.15, pt_c.y - nrm.y * 2.15)
            zr = lay.terrain_height_at(pt_c.x + nrm.x * 2.15, pt_c.y + nrm.y * 2.15)
            zb_c = min(pt_c.z, zl, zr) - 0.14
            zt_l = zl + 0.05
            zt_r = zr + 0.05
            pL = pt_c - nrm * 2.15
            pR = pt_c + nrm * 2.15
            bed_rings.append([
                (pL.x, pL.y, zb_c),
                (pR.x, pR.y, zb_c),
                (pR.x, pR.y, zt_r),
                (pL.x, pL.y, zt_l),
            ])
            for sgn_c, rings_dst, z_top_c in ((-1.0, curb_L_rings, zt_l), (1.0, curb_R_rings, zt_r)):
                pi = pt_c + nrm * (sgn_c * 2.02)
                po = pt_c + nrm * (sgn_c * 2.34)
                if sgn_c < 0:
                    pi, po = po, pi
                rings_dst.append([
                    (pi.x, pi.y, z_top_c - 0.12),
                    (po.x, po.y, z_top_c - 0.12),
                    (po.x, po.y, z_top_c + 0.18),
                    (pi.x, pi.y, z_top_c + 0.18),
                ])
        rp._add_closed_loft(bm_ch, bed_rings, mat_index=0, uv_lay=uv_ch, uv_scale=0.22)
        rp._add_closed_loft(bm_ch, curb_L_rings, mat_index=1, uv_lay=uv_ch, uv_scale=0.35)
        rp._add_closed_loft(bm_ch, curb_R_rings, mat_index=1, uv_lay=uv_ch, uv_scale=0.35)
    for f_ch in bm_ch.faces:
        f_ch.smooth = True

    finalize_bmesh_object(scene, mats, bm_ch, ["gunmetal", "brass_warm"], "CW_steel_river_channel", parent, uv_scale=0.22)

    # Vách đá kim khí đa diện cắt mặt chẻ phẳng (`CW_metallic_cliff_outcrops` — `smooth = False`, 36 mỏm đa diện đúc đặc ôm dọc hẻm vực & vách Khu 9!)
    bm_oc = bmesh.new()
    uv_oc = bm_oc.loops.layers.uv.new("UVMap")
    p2_xy = lay.bridge_point(lay.BRIDGE_T2)
    outcrop_pts = [
        (-13.8, -31.2, 2.7, 2.3, 6.2), (-14.8, -26.5, 2.5, 2.1, 5.8), (-15.8, -21.8, 2.6, 2.2, 5.8),
        (-21.5, -18.8, 2.5, 2.0, 5.2), (-26.8, -18.2, 2.5, 2.0, 5.0), (-31.6, -18.4, 2.3, 1.9, 4.8),
        (4.2, -28.2, 2.3, 1.9, 3.8), (1.4, -24.0, 2.4, 1.9, 4.2), (-1.2, -19.8, 2.3, 1.8, 4.2),
        (2.4, -14.0, 2.6, 2.1, 4.8), (5.2, -8.8, 2.6, 2.1, 5.4), (7.8, -4.2, 2.7, 2.2, 5.8),
        (10.6, -0.4, 2.7, 2.2, 6.0), (1.8, -3.2, 2.5, 2.0, 5.5), (-2.2, -5.8, 2.4, 1.9, 5.2),
        (-13.6, -6.2, 2.2, 1.8, 4.4), (-22.8, -8.5, 2.2, 1.8, 4.4), (-22.6, 7.8, 2.2, 1.8, 4.5),
        (-14.6, 10.8, 2.3, 1.9, 4.6), (-22.8, 15.2, 2.2, 1.8, 4.4), (-14.8, 20.5, 2.3, 1.9, 4.8),
        (-15.0, 27.5, 2.3, 1.8, 4.6), (-22.6, 29.0, 2.2, 1.8, 4.4),
        (26.4, 8.8, 2.5, 2.0, 5.4), (29.6, 9.0, 2.6, 2.1, 5.8), (32.4, 8.4, 2.4, 1.9, 5.2),
    ]
    for idx_o, (ox, oy, orx, ory, oh) in enumerate(outcrop_pts):
        if math.hypot(ox - p1_xy[0], oy - p1_xy[1]) < 5.6 or math.hypot(ox - p2_xy[0], oy - p2_xy[1]) < 5.2:
            continue
        oz = max(1.2, lay.terrain_height_at(ox, oy) - 0.55)
        m_v = 7
        rings_r = []
        for kz, (uz, sh_f) in enumerate([(0.0, 1.05), (0.50, 0.86), (0.86, 0.58), (1.0, 0.28)]):
            ring_k = []
            for kv in range(m_v):
                ang = 2.0 * math.pi * kv / m_v + 0.43 * idx_o + 0.09 * kz
                irr = 0.76 + 0.28 * math.sin(kv * 2.5 + idx_o * 1.7)
                ring_k.append((ox + orx * sh_f * irr * math.cos(ang), oy + ory * sh_f * irr * math.sin(ang), oz + oh * uz))
            rings_r.append(ring_k)
        rp._add_closed_loft(bm_oc, rings_r, mat_index=0 if (idx_o % 2 == 0) else 1, uv_lay=uv_oc, uv_scale=0.18)
    for f in bm_oc.faces:
        f.smooth = False

    finalize_bmesh_object(scene, mats, bm_oc, ["facet_cliff_bronze", "aged_bronze"], "CW_metallic_cliff_outcrops", parent, uv_scale=0.18)


def _ceil_under_terrain(x0: float, x1: float, y0: float, y1: float, margin: float = 0.84) -> float:
    gx = np.linspace(x0, x1, 9)
    gy = np.linspace(y0, y1, 9)
    XX, YY = np.meshgrid(gx, gy, indexing="ij")
    return float(np.min(lay.terrain_height_grid(XX, YY))) - margin


def build_chassis_conduits_plaques_and_pendulum(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> bpy.types.Object:
    """Hộp bệ thép 70x70m mở 4 khoang cơ khí (`CW_chassis_body` `2-manifold`, `0` chạm `CW_armored_canyon_terrain`),
    3 ống thủy lực đồng đỏ (`CW_copper_conduits`), 4 bảng đồng trơn không chữ (`CW_blank_plaques`) & Con lắc `CW_pendulum`!
    """
    bm = bmesh.new()
    # mats: 0=gunmetal, 1=brass_gold, 2=dark_recess, 3=brass_warm

    # 1. Đế thép nguyên tấm đáy hộp z = [-2.20 .. -1.55] + Gờ chân đồng thau 4 cạnh
    add_disjoint_box(bm, (0.0, 0.0, 0.5 * (Z_CHASSIS_BOT + Z_FLOOR_TOP)), (69.92, 69.92, Z_FLOOR_TOP - Z_CHASSIS_BOT), mat_idx=0)
    add_disjoint_box(bm, (0.0, -34.86, -1.86), (70.16, 0.36, 0.52), mat_idx=1)
    add_disjoint_box(bm, (34.86, 0.0, -1.86), (0.36, 70.16, 0.52), mat_idx=1)
    add_disjoint_box(bm, (0.0, 34.86, -1.86), (70.16, 0.36, 0.52), mat_idx=1)
    add_disjoint_box(bm, (-34.86, 0.0, -1.86), (0.36, 70.16, 0.52), mat_idx=1)

    # 2. Hai vách lưng khuất sau (`x = -34.62` và `y = +34.62`) chia theo nhịp tự động kẹp dưới `ZZ_under` (`0` overlap!)
    for k_seg in range(14):
        ya, yb = -33.5 + k_seg * (67.0 / 14.0), -33.5 + (k_seg + 1) * (67.0 / 14.0) - 0.04
        zc_w = _ceil_under_terrain(-35.0, -34.1, ya, yb, margin=0.82)
        if zc_w > Z_FLOOR_TOP + 0.4:
            add_disjoint_box(bm, (-34.62, 0.5 * (ya + yb), 0.5 * (Z_FLOOR_TOP + 0.02 + zc_w)), (0.68, yb - ya, zc_w - (Z_FLOOR_TOP + 0.02)), mat_idx=0)
    for k_seg in range(14):
        xa, xb = -33.5 + k_seg * (67.0 / 14.0), -33.5 + (k_seg + 1) * (67.0 / 14.0) - 0.04
        zc_n = _ceil_under_terrain(xa, xb, 34.1, 35.0, margin=0.82)
        if zc_n > Z_FLOOR_TOP + 0.4:
            add_disjoint_box(bm, (0.5 * (xa + xb), 34.62, 0.5 * (Z_FLOOR_TOP + 0.02 + zc_n)), (xb - xa, 0.68, zc_n - (Z_FLOOR_TOP + 0.02)), mat_idx=0)

    # 3. MẶT TRÁI-TRƯỚC (`y = -35`):
    #    - Trụ góc Tây-Nam `[-35.0..-33.55]`
    #    - Khoang Gầm Trái MỞ TOANG `x ∈ [-33.50 .. -8.55]` (vách hậu tối sâu ở `y = -29.35`, thanh răng đồng ngang dưới boong)
    #    - Vách thép chắn dưới miệng sông `x ∈ [-8.50 .. +15.20]` (chia 8 nhịp bám sát gầm sông thép!)
    #    - Khoang Mũi Trước MỞ TOANG `x ∈ [+15.25 .. +33.65]` + Trụ góc mũi trước `(+34.35, -34.35)`
    zc_sw_pil = _ceil_under_terrain(-35.0, -33.4, -35.0, -33.4, margin=0.80)
    add_disjoint_box(bm, (-34.26, -34.26, 0.5 * (Z_FLOOR_TOP + 0.02 + zc_sw_pil)), (1.42, 1.42, zc_sw_pil - (Z_FLOOR_TOP + 0.02)), mat_idx=0)
    add_disjoint_box(bm, (-33.50, -34.82, 0.5 * (Z_FLOOR_TOP + 0.2 + zc_sw_pil - 0.2)), (0.34, 0.34, zc_sw_pil - Z_FLOOR_TOP - 0.4), mat_idx=1)

    zc_lb_r = _ceil_under_terrain(-8.55, -7.05, -35.0, -33.4, margin=0.80)
    add_disjoint_box(bm, (-7.80, -34.26, 0.5 * (Z_FLOOR_TOP + 0.02 + zc_lb_r)), (1.42, 1.42, zc_lb_r - (Z_FLOOR_TOP + 0.02)), mat_idx=0)
    add_disjoint_box(bm, (-8.56, -34.82, 0.5 * (Z_FLOOR_TOP + 0.2 + zc_lb_r - 0.2)), (0.34, 0.34, zc_lb_r - Z_FLOOR_TOP - 0.4), mat_idx=1)

    # Vách hậu tối sâu khoang trái (`y = -29.30`, chừa thoáng bánh răng & mũi khoan) + Thanh răng đồng ngang dưới boong trái!
    zc_lb_back = _ceil_under_terrain(-33.4, -8.6, -29.7, -28.9, margin=0.85)
    add_disjoint_box(bm, (-21.0, -29.30, 0.5 * (Z_FLOOR_TOP + 0.02 + zc_lb_back)), (24.6, 0.48, zc_lb_back - (Z_FLOOR_TOP + 0.02)), mat_idx=2)
    add_disjoint_box(bm, (-21.0, -34.45, zc_lb_r - 0.36), (24.8, 0.85, 0.58), mat_idx=1)
    for k_rt in range(28):
        rx_t = -32.8 + k_rt * 0.86
        add_disjoint_box(bm, (rx_t, -34.55, zc_lb_r - 0.82), (0.38, 0.62, 0.32), mat_idx=1)

    # Vách chắn thép tán đinh dưới miệng sông khô `x ∈ [-7.05 .. +15.15]`
    for k_ap in range(8):
        xa = -7.04 + k_ap * (22.16 / 8.0)
        xb = -7.04 + (k_ap + 1) * (22.16 / 8.0) - 0.03
        zc_ap = _ceil_under_terrain(xa, xb, -35.0, -33.9, margin=0.80)
        if zc_ap > Z_FLOOR_TOP + 0.3:
            add_disjoint_box(bm, (0.5 * (xa + xb), -34.55, 0.5 * (Z_FLOOR_TOP + 0.02 + zc_ap)), (xb - xa, 0.78, zc_ap - (Z_FLOOR_TOP + 0.02)), mat_idx=0)

    # Trụ phân khoang mũi trước `x = +15.85`; mở thoáng hẳn góc mũi trước `(+35, -35)` (cột đỡ mảnh ở trong) để phơi trọn Bánh đà ống chỉ đồng đúng `c2`!
    zc_fp_l = _ceil_under_terrain(15.2, 16.6, -35.0, -33.5, margin=0.80)
    add_disjoint_box(bm, (15.90, -34.30, 0.5 * (Z_FLOOR_TOP + 0.02 + zc_fp_l)), (1.36, 1.36, zc_fp_l - (Z_FLOOR_TOP + 0.02)), mat_idx=0)
    add_disjoint_box(bm, (16.65, -34.82, 0.5 * (Z_FLOOR_TOP + 0.2 + zc_fp_l - 0.2)), (0.32, 0.32, zc_fp_l - Z_FLOOR_TOP - 0.4), mat_idx=1)

    zc_apex = _ceil_under_terrain(33.6, 35.0, -35.0, -33.6, margin=0.80)
    add_disjoint_box(bm, (34.45, -34.45, zc_apex - 0.30), (1.12, 1.12, 0.48), mat_idx=1)

    # Ống chỉ đồng ở mũi trước sẽ do cặp bánh đà `g_front_spool_bot/top` đảm nhiệm để quay sống động 0 va chạm!

    # 4. MẶT PHẢI (`x = +35`):
    #    - Trụ phân khoang ống đồng `y = -24.20`, vách bậc thềm `y ∈ [6.40..12.10]` dưới vách đá & Trụ khoang cao nguyên phải `y = 12.10`
    for py_pil in (-24.20, 6.40, 12.10):
        zc_p = _ceil_under_terrain(33.5, 35.0, py_pil - 0.75, py_pil + 0.75, margin=0.80)
        add_disjoint_box(bm, (34.30, py_pil, 0.5 * (Z_FLOOR_TOP + 0.02 + zc_p)), (1.36, 1.42, zc_p - (Z_FLOOR_TOP + 0.02)), mat_idx=0)
        add_disjoint_box(bm, (34.82, py_pil, 0.5 * (Z_FLOOR_TOP + 0.2 + zc_p - 0.2)), (0.32, 1.56, zc_p - Z_FLOOR_TOP - 0.4), mat_idx=1)

    for k_st in range(3):
        ya_s = 7.15 + k_st * (4.20 / 3.0)
        yb_s = 7.15 + (k_st + 1) * (4.20 / 3.0) - 0.04
        zc_st = _ceil_under_terrain(33.8, 35.0, ya_s, yb_s, margin=0.82)
        if zc_st > Z_FLOOR_TOP + 0.3:
            add_disjoint_box(bm, (34.48, 0.5 * (ya_s + yb_s), 0.5 * (Z_FLOOR_TOP + 0.02 + zc_st)), (0.82, yb_s - ya_s, zc_st - (Z_FLOOR_TOP + 0.02)), mat_idx=0)

    zc_ne_pil = _ceil_under_terrain(33.5, 35.0, 33.5, 35.0, margin=0.80)
    add_disjoint_box(bm, (34.30, 34.30, 0.5 * (Z_FLOOR_TOP + 0.02 + zc_ne_pil)), (1.38, 1.38, zc_ne_pil - (Z_FLOOR_TOP + 0.02)), mat_idx=0)

    # Vách hậu tối sâu cho khoang mũi + ống đồng (`x = 17.40, y ∈ [-33.5, +5.6]`) và khoang cao nguyên phải (`x = 28.80, y ∈ [+12.2, +33.5]`)
    zc_fb_back = _ceil_under_terrain(17.0, 17.8, -33.5, 5.6, margin=0.90)
    add_disjoint_box(bm, (17.40, -14.0, 0.5 * (Z_FLOOR_TOP + 0.02 + zc_fb_back)), (0.48, 38.8, zc_fb_back - (Z_FLOOR_TOP + 0.02)), mat_idx=2)

    zc_rb_back = _ceil_under_terrain(28.4, 29.2, 12.6, 33.5, margin=0.90)
    add_disjoint_box(bm, (28.80, 22.90, 0.5 * (Z_FLOOR_TOP + 0.02 + zc_rb_back)), (0.48, 21.0, zc_rb_back - (Z_FLOOR_TOP + 0.02)), mat_idx=2)
    # Thanh răng đồng dưới boong tua-bin khoang phải
    add_disjoint_box(bm, (34.45, 22.85, zc_ne_pil - 0.42), (0.82, 19.8, 0.54), mat_idx=1)
    for k_rt in range(22):
        ry_t = 13.4 + k_rt * 0.88
        add_disjoint_box(bm, (34.52, ry_t, zc_ne_pil - 0.86), (0.60, 0.38, 0.30), mat_idx=1)

    finalize_bmesh_object(scene, mats, bm, ["gunmetal", "brass_gold", "dark_recess", "brass_warm"], "CW_chassis_body", mon, uv_scale=0.22)

    # 5. Ba đường ống thủy lực đồng đỏ uốn bậc khoang phải-trước (`CW_copper_conduits` `2-manifold`!)
    bm_cu = bmesh.new()
    for ip, z_p in enumerate((0.45, 1.95, 3.45)):
        y_s = -21.60 - ip * 1.15
        y_e = -6.80 + ip * 1.15
        add_u_pipe_bm(
            bm_cu,
            [
                (31.10 - ip * 0.45, y_s - 0.85, -1.45),
                (34.18, y_s, z_p),
                (34.18, -14.20, z_p),
                (34.18, y_e, z_p),
                (31.10 - ip * 0.45, y_e + 0.85, -1.45),
            ],
            radius=0.32,
            mat_idx=0,
            n_seg=12,
        )
    for y_cl in (-18.65, -10.15):
        for zp_c in (0.45, 1.95, 3.45):
            add_disjoint_box(bm_cu, (34.18, y_cl, zp_c + 0.01), (0.80, 0.28, 0.78), mat_idx=1)
    finalize_bmesh_object(scene, mats, bm_cu, ["copper_pipe", "brass_gold"], "CW_copper_conduits", mon, uv_scale=0.45)

    # 6. Bốn bảng đồng trơn vát cạnh không khắc chữ (`CW_blank_plaques` — Luật chống chữ rác AI & chống spoil!)
    bm_pl = bmesh.new()
    for px_l, py_l, pz_l, sx_l, sy_l, sz_l in [
        (3.8, -34.96, 1.35, 4.6, 0.14, 1.35),
        (-3.6, -34.96, 1.35, 4.6, 0.14, 1.35),
        (34.96, 6.40, 2.25, 0.14, 1.25, 2.10),
        (-34.26, -34.98, 5.20, 1.20, 0.14, 2.10),
    ]:
        add_disjoint_box(bm_pl, (px_l, py_l, pz_l), (sx_l, sy_l, sz_l), mat_idx=0)
    finalize_bmesh_object(scene, mats, bm_pl, ["brass_gold"], "CW_blank_plaques", mon, uv_scale=0.5)

    # 7. Con lắc đồng hồ lớn (`CW_pendulum`) treo trong khoang phải-trước tại `(33.45, 2.20, 5.45)`
    osc = spec["oscillations"][0]
    piv = tuple(osc["pivot_m"])
    bm_pd = bmesh.new()
    add_disjoint_box(bm_pd, (0.0, 0.0, -1.85), (0.14, 0.20, 3.70), mat_idx=1)
    add_closed_lathe(
        bm_pd,
        Matrix.Translation((0.0, 0.0, -3.85)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
        [(0.0, -0.24), (0.85, -0.18), (1.12, 0.0), (0.85, 0.18), (0.0, 0.24)],
        24,
        mat_idx=0,
        smooth=True,
    )
    pend_ob = finalize_bmesh_object(scene, mats, bm_pd, ["brass_gold", "silver_steel"], "CW_pendulum", root, location=piv)
    return pend_ob


# ==============================================================================
# 5. KẾ THỪA TINH HOA BẢN THẬT V4 + CƠ KHÍ HÓA TOÀN BỘ THƯỢNG TẦNG & HỆ QUAY QUÉT
# ==============================================================================

def _rename_gab_to_cw(scene: bpy.types.Scene) -> None:
    for ob in list(scene.objects):
        if ob.name.startswith("GAB_"):
            new_nm = "CW_" + ob.name[4:]
            ob.name = new_nm
            if ob.type == "MESH" and ob.data is not None:
                ob.data.name = new_nm


def build_open_mechanized_skyscraper_spire(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    auger_spec: dict,
) -> bpy.types.Object:
    """Tháp Chọc Trời Khung Cơ Khí Trái (`CW_skyscraper_spire_frame` `2-manifold`, bám sát `c4` `1:1`):
    8 cột trụ thép tôi xanh – đồng vàng thuôn kim tự + 5 vành đai đồng + giằng chéo chữ X mở toang lòng tháp
    để phơi lộ `3` bánh răng đồng `CW_g_spire_0..2` và Trục Mũi Khoan Lõi Tháp `CW_spire_core_auger` tự xoay!
    """
    bm = bmesh.new()
    cx, cy, z0 = lay.SKYSCRAPER_SPIRE_XY[0], lay.SKYSCRAPER_SPIRE_XY[1], lay.Z_SPIRE_PAD + 0.02
    h_podium = 3.40
    h_roof = lay.Z_SPIRE_ROOF - lay.Z_SPIRE_PAD
    h_tip = lay.Z_SPIRE_TIP - lay.Z_SPIRE_PAD

    # Bệ tháp thép tôi xanh + gờ đồng vàng (`z_local = 0..3.65 m`)
    add_disjoint_box(bm, (0.0, 0.0, 0.5 * h_podium), (6.40, 6.40, h_podium), mat_idx=0)
    add_disjoint_box(bm, (0.0, 0.0, h_podium + 0.16), (6.72, 6.72, 0.30), mat_idx=1)

    r_b, r_t = 3.05, 1.65
    bot_pts, top_pts = [], []
    for k in range(8):
        ang = math.pi * k / 4.0 + math.pi / 8.0
        pb = (r_b * math.cos(ang), r_b * math.sin(ang), h_podium + 0.32)
        pt = (r_t * math.cos(ang), r_t * math.sin(ang), h_roof)
        bot_pts.append(pb)
        top_pts.append(pt)
        add_disjoint_beam(bm, pb, pt, 0.42, 0.42, mat_idx=1 if (k % 2 == 0) else 0)

    def _lpt(a, b, f):
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f)

    bands = (0.0, 0.22, 0.48, 0.74, 1.0)
    for fr in bands[1:]:
        for k in range(8):
            kn = (k + 1) % 8
            pa = _lpt(bot_pts[k], top_pts[k], fr)
            pb = _lpt(bot_pts[kn], top_pts[kn], fr)
            add_disjoint_beam(bm, pa, pb, 0.30, 0.34, mat_idx=1)

    # Ốp tấm giáp thép tôi xanh tam giác ở tầng chân (0..0.22) và tầng cổ đỉnh (0.74..1.0) ôm khít tiếp tuyến 8 cạnh tháp đúng `c4` 1:1
    # trong khi mở toang 100% khoang giữa (0.22..0.74) để khoe 3 bánh răng đồng & trục mũi khoan lõi!
    for f0_sh, f1_sh in ((0.0, 0.22), (0.74, 1.0)):
        for k in range(8):
            kn = (k + 1) % 8
            p00 = Vector(_lpt(bot_pts[k], top_pts[k], f0_sh))
            p10 = Vector(_lpt(bot_pts[kn], top_pts[kn], f0_sh))
            p11 = Vector(_lpt(bot_pts[kn], top_pts[kn], f1_sh))
            p01 = Vector(_lpt(bot_pts[k], top_pts[k], f1_sh))
            mid_lo = (p00 + p10) * 0.5
            mid_hi = (p01 + p11) * 0.5
            L_sh = (mid_hi - mid_lo).length
            u_up = (mid_hi - mid_lo) / max(L_sh, 1e-4)
            tang = (p10 - p00).normalized()
            n_out = tang.cross(u_up).normalized()
            if n_out.dot(Vector((mid_lo.x, mid_lo.y, 0.0))) < 0.0:
                n_out = -n_out
                tang = -tang
            w_sh = ((p10 - p00).length + (p11 - p01).length) * 0.41
            c_sh = (mid_lo + mid_hi) * 0.5 + n_out * 0.06
            M_sh = Matrix((
                (tang.x * w_sh, n_out.x * 0.14, u_up.x * L_sh, c_sh.x),
                (tang.y * w_sh, n_out.y * 0.14, u_up.y * L_sh, c_sh.y),
                (tang.z * w_sh, n_out.z * 0.14, u_up.z * L_sh, c_sh.z),
                (0.0, 0.0, 0.0, 1.0),
            ))
            ret_sh = bmesh.ops.create_cube(bm, size=1.0, matrix=M_sh)
            for v_sh in ret_sh["verts"]:
                for f_sh in v_sh.link_faces:
                    f_sh.material_index = 0
                    f_sh.smooth = False

    # Giằng chéo chữ X ở các mặt bên/sau của khoang giữa (chừa thoáng mặt tiền nhìn về camera)
    for ib in (1, 2):
        f0, f1 = bands[ib], bands[ib + 1]
        for k in range(8):
            if k in (4, 5, 6, 7):
                continue
            kn = (k + 1) % 8
            a0, a1 = _lpt(bot_pts[k], top_pts[k], f0), _lpt(bot_pts[k], top_pts[k], f1)
            b0, b1 = _lpt(bot_pts[kn], top_pts[kn], f0), _lpt(bot_pts[kn], top_pts[kn], f1)
            add_disjoint_beam(bm, a0, b1, 0.16, 0.16, mat_idx=1)
            add_disjoint_beam(bm, b0, a1, 0.15, 0.15, mat_idx=0)

    # Đài cổ tháp thép tôi xanh 8 cạnh + vành đai đồng vàng + Kim thu sét giàn thanh ngang sắc nét trên đỉnh (`c4` `1:1`!)
    add_closed_lathe(
        bm,
        Matrix.Translation((0.0, 0.0, h_roof + 0.02)),
        [(0.0, 0.0), (1.92, 0.0), (1.88, 0.28), (0.0, 0.28)],
        8,
        mat_idx=1,
        smooth=False,
    )
    add_closed_lathe(
        bm,
        Matrix.Translation((0.0, 0.0, h_roof + 0.31)),
        [(0.0, 0.0), (1.66, 0.0), (1.38, 1.45), (0.72, 1.85), (0.0, 1.85)],
        8,
        mat_idx=0,
        smooth=False,
    )
    spire_mast_h = (h_tip - h_roof) + 2.15
    add_closed_lathe(
        bm,
        Matrix.Translation((0.0, 0.0, h_roof + 2.17)),
        [(0.0, 0.0), (0.58, 0.0), (0.48, 0.35), (0.14, 0.55), (0.06, spire_mast_h - 2.17), (0.0, spire_mast_h - 2.17)],
        12,
        mat_idx=1,
        smooth=False,
    )
    for zm_bar, wm_bar in ((h_roof + 3.4, 1.45), (h_roof + 5.0, 1.05), (h_roof + 6.6, 0.72)):
        if zm_bar < h_roof + spire_mast_h - 0.5:
            add_disjoint_box(bm, (0.0, 0.0, zm_bar), (wm_bar, 0.09, 0.09), mat_idx=1)
            add_disjoint_box(bm, (0.0, 0.0, zm_bar + 0.14), (0.09, wm_bar, 0.09), mat_idx=1)

    finalize_bmesh_object(
        scene,
        mats,
        bm,
        ["blued_steel", "brass_gold", "copper_pipe"],
        "CW_skyscraper_spire_frame",
        mon,
        uv_scale=0.25,
        location=(cx, cy, z0),
        rot_xyz=(0.0, 0.0, CAM_FACE_YAW),
    )

    auger_ob = build_engineering_auger(scene, mats, auger_spec, root)
    return auger_ob


def build_heritage_bridges_viaduct_vehicles_and_defenses(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> tuple[dict[str, bpy.types.Object], dict[str, bpy.types.Object]]:
    """Tái sử dụng các bộ dựng `2-manifold` chuẩn xác của Bản thật v4 cho:
    - Cao ốc Art Deco, Khung nhà 7 tầng, Cầu Giàn Thép Khe Vực Bắc, 8 cụm phế tích kim khí & Cầu Treo Đỏ Golden Gate
    - Cầu cạn 5 trụ chữ H, Đoàn tàu bọc thép 3 toa, 2 Cổng hầm viền sọc vàng-đồng, Biển đồng trơn `0` chữ,
      Phòng tuyến Tường Chắn + 3 Lô cốt 8 cạnh + Đài tháp ZU-23 + 4 Trạm gác + 4 Xe cơ giới bọc giáp tỷ lệ 1:35!
    Sau đó tách riêng các Tháp Pháo Quay Quét & Tháp Súng Nóc Tàu sang node động dưới `CW_root`!
    """
    ctx = rp.Ctx(scene, mats)
    rp._build_skyscraper_artdeco(ctx, mon)
    rp._build_secondary_urban_ruins_and_rubble(ctx, mon)
    rp.build_suspension_bridge(ctx, mon)
    rp.build_viaduct_train_tunnels_and_yard(ctx, mon, mon)

    # Đổi toàn bộ vật liệu của 8 phôi `e8a_rubble_pile_redo` sang kim loại phế tích đồng cổ – thép than
    for idx_r in range(8):
        rob = scene.objects.get(f"GAB_rubble_pile_{idx_r}")
        if rob is not None and rob.type == "MESH":
            rob.data.materials.clear()
            rob.data.materials.append(mats["aged_bronze" if (idx_r % 2 == 0) else "gunmetal"])

    # Xóa 4 ụ súng tĩnh `GAB_gun_turret_0..3` để thay bằng 4 Tháp Pháo Cơ Khí Quay Quét Tự Động (cùng toạ độ chuẩn v4!)
    for idx_gt in range(4):
        old_gt = scene.objects.get(f"GAB_gun_turret_{idx_gt}")
        if old_gt is not None:
            old_me = old_gt.data
            bpy.data.objects.remove(old_gt, do_unlink=True)
            if old_me is not None and old_me.users == 0:
                bpy.data.meshes.remove(old_me)

    _rename_gab_to_cw(scene)

    # Cơ khí hóa sâu Đoàn tàu hơi nước bọc giáp 3 toa (`CW_diesel_train`): dịch ra giữa cầu cạn (`y = -4.55`) & khảm đai đồng vàng + ống đồng đỏ đúng `c2` 1:1!
    train_shift_y = -4.20
    tr_ob = scene.objects.get("CW_diesel_train")
    if tr_ob is not None and tr_ob.type == "MESH":
        tr_ob.location.y += train_shift_y
        tr_ob.data.materials[0] = mats["aged_bronze"]
        tr_ob.data.materials[1] = mats["blued_steel"]
        tr_ob.data.materials.append(mats["brass_gold"])   # mat_idx = 4
        tr_ob.data.materials.append(mats["copper_pipe"])  # mat_idx = 5
        bm_tr = bmesh.new()
        bm_tr.from_mesh(tr_ob.data)
        M_boil = Matrix.Translation((-7.15, 0.0, 2.15)) @ Matrix.Rotation(-math.pi * 0.5, 4, "Y")
        add_closed_lathe(bm_tr, M_boil, [(0.0, -2.35), (1.02, -2.35), (1.02, 2.35), (1.10, 2.58), (0.64, 2.88), (0.0, 2.88)], 18, mat_idx=1, smooth=True)
        for zb_b in (-1.75, -0.58, 0.60, 1.82, 2.46):
            add_annular_collar_bm(bm_tr, M_boil, zb_b - 0.10, zb_b + 0.10, 0.88, 1.11, 18, mat_idx=4)
        # Ống khói loe đồng vàng + Đèn pha đồng đôi trước mũi đầu máy + Thanh truyền bên hông & Cửa sập đồng nóc 2 toa sau
        add_closed_lathe(bm_tr, Matrix.Translation((-9.15, 0.0, 2.95)), [(0.0, 0.0), (0.30, 0.0), (0.25, 0.55), (0.42, 0.82), (0.0, 0.82)], 14, mat_idx=4)
        for sy_hl in (-0.52, 0.52):
            add_disjoint_box(bm_tr, (-10.12, sy_hl, 1.55), (0.28, 0.32, 0.32), mat_idx=4)
        for sgn_s in (-1.0, 1.0):
            add_disjoint_box(bm_tr, (-7.20, sgn_s * 1.24, 1.55), (4.60, 0.12, 0.16), mat_idx=5)
            add_disjoint_box(bm_tr, (-7.35, sgn_s * 0.88, 0.38), (4.20, 0.10, 0.14), mat_idx=4)
        for cx_car in (0.0, 7.35):
            for dx_h in (-1.85, 0.0, 1.85):
                add_disjoint_box(bm_tr, (cx_car + dx_h, 0.0, 3.06), (0.92, 1.12, 0.16), mat_idx=4)
        bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces[:])
        bm_tr.to_mesh(tr_ob.data)
        bm_tr.free()

    # Thanh răng đồng chạy suốt mặt cầu cạn đường sắt (`CW_viaduct_toothed_rack` `2-manifold`)
    bm_rk = bmesh.new()
    y0, y1 = lay.RAIL_Y_START + 0.4, lay.RAIL_Y_PORTAL - 0.8
    ylen = y1 - y0
    ymid = 0.5 * (y0 + y1)
    add_disjoint_box(bm_rk, (lay.RAIL_X, ymid, lay.Z_RAIL_DECK + 0.08), (0.48, ylen, 0.14), mat_idx=0)
    n_rt = 64
    for kt in range(n_rt):
        yt = y0 + (kt + 0.5) * (ylen / n_rt)
        add_disjoint_box(bm_rk, (lay.RAIL_X, yt, lay.Z_RAIL_DECK + 0.19), (0.44, 0.26, 0.08), mat_idx=0)
    finalize_bmesh_object(scene, mats, bm_rk, ["brass_gold"], "CW_viaduct_toothed_rack", mon, uv_scale=0.35)

    # Tháp súng cơ khí quay quét trên nóc toa 2 Đoàn tàu bọc thép (`CW_train_roof_turret` dịch đồng bộ theo đoàn tàu!)
    bm_tt = bmesh.new()
    add_closed_lathe(bm_tt, Matrix.Identity(4), [(0.0, 0.0), (0.64, 0.0), (0.54, 0.44), (0.0, 0.44)], 12, mat_idx=0)
    for sy_b in (-0.16, 0.16):
        add_disjoint_beam(bm_tt, (0.20, sy_b, 0.28), (1.45, sy_b, 0.36), 0.09, 0.09, mat_idx=1)
    train_turret = finalize_bmesh_object(
        scene, mats, bm_tt, ["brass_gold", "blued_steel"], "CW_train_roof_turret", root,
        location=(lay.RAIL_X, -1.55 + train_shift_y, lay.Z_RAIL_DECK + 3.62),
    )

    scanners: dict[str, bpy.types.Object] = {"CW_train_roof_turret": train_turret}
    rotors: dict[str, bpy.types.Object] = {}

    # Dựng 4 Tháp Pháo Cơ Khí Quay Quét Mượt Mà ở đúng toạ độ vàng của Bản thật v4 (`blocked_firing_arcs == []`!)
    # 0: `CW_zu23_flak_turret` trên đỉnh Đài Tháp `CW_flak_watchtower` (cao vượt tường chắn +2,8 m!)
    gx0, gy0, gz0, _, ga0 = lay.GUN_TURRET_SPECS[0]
    bm_zu = bmesh.new()
    add_closed_lathe(bm_zu, Matrix.Identity(4), [(0.0, 0.02), (0.88, 0.02), (0.76, 0.34), (0.34, 0.98), (0.0, 0.98)], 14, mat_idx=1)
    add_disjoint_box(bm_zu, (0.34, 0.0, 1.24), (0.14, 1.18, 0.74), mat_idx=0)
    for sy_z in (-0.24, 0.24):
        add_disjoint_box(bm_zu, (-0.12, sy_z * 1.9, 1.18), (0.50, 0.26, 0.38), mat_idx=2)
        add_disjoint_beam(bm_zu, (-0.10, sy_z, 1.20), (2.15, sy_z, 1.92), 0.11, 0.11, mat_idx=0)
    zu_ob = finalize_bmesh_object(scene, mats, bm_zu, ["brass_gold", "blued_steel", "aged_bronze"], "CW_zu23_flak_turret", root, location=(gx0, gy0, gz0 + 0.18))
    scanners["CW_zu23_flak_turret"] = zu_ob

    # 1: `CW_ciws_phalanx_turret` + con quay nhanh `CW_ciws_gatling_barrels` (6 nòng xoay `20 mm` ngóc `+32°`!)
    gx1, gy1, gz1, _, ga1 = lay.GUN_TURRET_SPECS[1]
    bm_cw = bmesh.new()
    add_closed_lathe(bm_cw, Matrix.Identity(4), [(0.0, 0.02), (0.78, 0.02), (0.68, 0.56), (0.0, 0.56)], 14, mat_idx=1)
    for sy_k in (-0.54, 0.54):
        add_disjoint_box(bm_cw, (0.0, sy_k, 1.22), (0.64, 0.22, 1.18), mat_idx=1)
    # Vòm Rada Phalanx đồng vàng sáng bóng
    add_closed_lathe(
        bm_cw,
        Matrix.Translation((0.0, 0.0, 1.76)),
        [(0.0, 0.0), (0.52, 0.0), (0.52, 0.96), (0.36, 1.26), (0.0, 1.38)],
        16,
        mat_idx=0,
        smooth=True,
    )
    ciws_ob = finalize_bmesh_object(scene, mats, bm_cw, ["brass_gold", "blued_steel"], "CW_ciws_phalanx_turret", root, location=(gx1, gy1, gz1 + 0.18))
    scanners["CW_ciws_phalanx_turret"] = ciws_ob

    # Bó 6 nòng Gatling là con trực tiếp của `CW_ciws_phalanx_turret`: trục Z cục bộ trùng đúng hướng bắn ngóc +32°!
    bm_gb = bmesh.new()
    add_closed_lathe(bm_gb, Matrix.Identity(4), [(0.0, 0.0), (0.24, 0.0), (0.24, 0.35), (0.10, 0.38), (0.10, 1.65), (0.0, 1.65)], 12, mat_idx=1)
    for kb in range(6):
        ab = 2.0 * math.pi * kb / 6.0
        bx_g, by_g = 0.125 * math.cos(ab), 0.125 * math.sin(ab)
        add_disjoint_beam(bm_gb, (bx_g, by_g, 0.25), (bx_g, by_g, 1.82), 0.052, 0.052, mat_idx=0)
    for z_cl in (0.72, 1.35, 1.72):
        add_annular_collar_bm(bm_gb, Matrix.Identity(4), z_cl, z_cl + 0.08, 0.07, 0.175, 14, mat_idx=0)
    gat_ob = finalize_bmesh_object(scene, mats, bm_gb, ["brass_gold", "blued_steel"], "CW_ciws_gatling_barrels", ciws_ob)
    el_ciws = math.atan2(0.62, 1.0)  # +31.8° chuẩn hướng nòng
    gat_axis_local = (math.cos(el_ciws), 0.0, math.sin(el_ciws))
    gat_ob.rotation_mode = "QUATERNION"
    gat_ob.rotation_quaternion = gk.axis_matrix(gat_axis_local).to_quaternion()
    gat_ob.location = Vector((0.36, 0.0, 1.34))
    rotors["CW_ciws_gatling_barrels"] = gat_ob

    # 2: `CW_twin_mg_turret` khóa Cầu Giàn Thép Bắc
    gx2, gy2, gz2, _, _ = lay.GUN_TURRET_SPECS[2]
    bm_mg = bmesh.new()
    add_disjoint_box(bm_mg, (0.0, 0.0, 0.52), (1.46, 1.34, 0.86), mat_idx=1)
    add_disjoint_box(bm_mg, (-0.18, 0.32, 1.08), (0.42, 0.36, 0.28), mat_idx=0)
    for sy_m in (-0.22, 0.22):
        add_disjoint_beam(bm_mg, (0.55, sy_m, 0.62), (1.98, sy_m, 0.66), 0.10, 0.10, mat_idx=0)
    mg_ob = finalize_bmesh_object(scene, mats, bm_mg, ["brass_gold", "blued_steel"], "CW_twin_mg_turret", root, location=(gx2, gy2, gz2 + 0.22))
    scanners["CW_twin_mg_turret"] = mg_ob

    # 3: `CW_cannon_105_turret` đại bác pháo đài 105mm bọc giáp trên `bastion_2`
    gx3, gy3, gz3, _, _ = lay.GUN_TURRET_SPECS[3]
    bm_cn = bmesh.new()
    add_disjoint_box(bm_cn, (-0.16, 0.0, 0.62), (2.32, 1.92, 1.02), mat_idx=1)
    add_disjoint_box(bm_cn, (0.95, 0.0, 0.68), (0.52, 0.88, 0.56), mat_idx=0)
    add_disjoint_beam(bm_cn, (1.10, 0.0, 0.70), (4.25, 0.0, 0.88), 0.21, 0.21, mat_idx=0)
    add_disjoint_box(bm_cn, (2.55, 0.0, 0.79), (0.54, 0.30, 0.30), mat_idx=2)
    add_disjoint_box(bm_cn, (4.22, 0.0, 0.88), (0.34, 0.32, 0.30), mat_idx=1)
    cn_ob = finalize_bmesh_object(scene, mats, bm_cn, ["brass_gold", "blued_steel", "copper_pipe"], "CW_cannon_105_turret", root, location=(gx3, gy3, gz3 + 0.26))
    scanners["CW_cannon_105_turret"] = cn_ob

    return scanners, rotors


def build_khu9_core_radars_sam_and_turbines(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    scanners: dict[str, bpy.types.Object],
    rotors: dict[str, bpy.types.Object],
) -> None:
    """Dựng Khu 9 Thượng Tầng Cơ Khí Hạng Nặng (`c3` & `c4` `1:1`):
    - 10 Đại thành lũy thép `CW_bunker_bastion_0..9` + Cổng Tây đôi trụ khảm thanh răng đồng `CW_west_fortress_gate` + Cẩu công binh
    - Boong-ke Lõi Khu 9 giáp thép tôi xanh 16 sống gân (`CW_armored_core` `2-manifold`) nâng trên bệ bàn xoay `+2,60 m` +
      Tuabin Năng Lượng Lõi 16 Cánh Đồng (`CW_core_power_turbine`) + 2 Tuabin Quạt Hút Nóc (`CW_core_vent_turbine_0..1`)
    - Lưới Phòng Không 3 Tầng Quay Quét: `CW_sam_launcher_0..1`, `CW_sam_radar_turret` (`AN/MPQ-65` xoay `360°`),
      `CW_aa_pantsir_turret` + `CW_pantsir_search_radar` (xoay `360°`)
    - Mái vòm quan sát đồng – kính hổ phách `CW_observatory_dome` (`BLEND`) + Bãi đáp chữ `H` khắc đồng `CW_helipad_deck`
    - Đại Tháp Rada Chảo Parabol Đồng `Ø 14,0 m` (`CW_radar_pedestal` + `CW_radar_azimuth_yoke` quét phương vị + `CW_radar_inner_gear_ring` xoay tròn)
    - 2 Đại Tua-bin Điện Gió Cánh Giàn Xương Cá Đồng – Thép (`CW_turbine_tower_1..2` + `CW_turbine_rotor_1..2`).
    """
    ctx = rp.Ctx(scene, mats)
    zc = lay.Z_FORTRESS_COURTYARD

    # 1. Cổng Tây Pháo Đài (`CW_west_fortress_gate`) nâng cấp Đôi Trụ Vát Khảm Thanh Răng Đồng Vàng (`c4` `[430..535, 380..495]` 1:1!)
    bm_wg = bmesh.new()
    uv_wg = bm_wg.loops.layers.uv.new("UVMap")
    wgx, wgy = lay.WEST_GATE_XY
    for sgn in (-1.0, 1.0):
        rp._add_closed_box(bm_wg, wgx + sgn * 2.60, wgy, 15.8, zc + 3.40, 1.92, 3.30, top_scale=(0.76, 0.82), mat_index=0, uv_lay=uv_wg)
        rp._add_closed_box(bm_wg, wgx + sgn * 1.62, wgy - 1.18, zc - 0.15, zc + 2.85, 0.55, 0.65, mat_index=1, uv_lay=uv_wg)
        # Dải 14 răng đồng vàng ăn dọc sườn trước hai đại trụ Cổng Tây đúng y tranh gốc c4!
        for kr in range(14):
            zr_k = 16.4 + kr * 0.68
            yr_k = wgy - 1.56 + 0.22 * (kr / 14.0)
            add_disjoint_box(bm_wg, (wgx + sgn * 2.60, yr_k, zr_k), (0.86, 0.34, 0.34), mat_idx=2)
    rp._add_closed_box(bm_wg, wgx, wgy, zc + 2.86, zc + 3.95, 6.95, 3.15, top_scale=(0.92, 0.88), mat_index=0, uv_lay=uv_wg)
    rp._add_closed_box(bm_wg, wgx, wgy - 1.20, zc + 2.48, zc + 2.85, 3.80, 0.62, mat_index=1, uv_lay=uv_wg)
    finalize_bmesh_object(scene, mats, bm_wg, ["aged_bronze", "hazard_stripe", "brass_gold"], "CW_west_fortress_gate", mon, uv_scale=0.20)

    # 2. 10 Đại thành lũy thép Khu 9 + Giàn giáo & Cẩu công binh + Mái vòm kính + Bãi đáp H (kế thừa hàm chuẩn v4 rồi đổi tiền tố CW_)
    # Tạm gọi `build_khu9_fortress_radar_and_turbines` rồi thay thế các khối tĩnh bằng phiên bản động cơ khí hóa!
    tmp_bunker = bpy.data.objects.new("_tmp_bunker", None)
    tmp_radar = bpy.data.objects.new("_tmp_radar", None)
    scene.collection.objects.link(tmp_bunker)
    scene.collection.objects.link(tmp_radar)
    rp.build_khu9_fortress_radar_and_turbines(ctx, tmp_bunker, tmp_radar)

    # Chuyển các công trình nền tĩnh chuẩn v4 sang `mon`, xóa các khối tĩnh sẽ được thay bằng bản cơ khí động!
    replace_with_dynamic = {
        "GAB_west_fortress_gate",  # đã dựng bản thanh răng đồng ở trên
        "GAB_fortress_aa_turret",
        "GAB_sam_launcher_0",
        "GAB_sam_launcher_1",
        "GAB_sam_radar_unit",
        "GAB_armored_core",
        "GAB_core_front_ramp",
        "GAB_radar_pedestal",
        "GAB_radar_dish",
        "GAB_radar_feed_horn",
        "GAB_turbine_tower_1",
        "GAB_turbine_tower_2",
    }
    for ob in list(scene.objects):
        if ob.parent in (tmp_bunker, tmp_radar):
            if ob.name in replace_with_dynamic:
                me = ob.data if ob.type == "MESH" else None
                bpy.data.objects.remove(ob, do_unlink=True)
                if me is not None and me.users == 0:
                    bpy.data.meshes.remove(me)
            else:
                ob.parent = mon
    bpy.data.objects.remove(tmp_bunker, do_unlink=True)
    bpy.data.objects.remove(tmp_radar, do_unlink=True)
    _rename_gab_to_cw(scene)

    # Dãy Thành Lũy Bậc Thang & 3 Đại Trụ Chống Khảm Thanh Răng Đồng ôm mặt tiền vách đá Khu 9 (`CW_front_cliff_retaining_wall`, 0 chạm bánh răng / đường bắn!)
    bm_fcw = bmesh.new()
    uv_fcw = bm_fcw.loops.layers.uv.new("UVMap")
    rp._add_closed_box(bm_fcw, 6.45, 0.15, 14.80, zc - 0.12, 12.10, 2.45, top_scale=(0.98, 0.78), mat_index=0, uv_lay=uv_fcw, uv_scale=0.18)
    rp._add_closed_box(bm_fcw, 6.45, -1.15, 17.85, 18.55, 12.30, 0.55, mat_index=1, uv_lay=uv_fcw)
    for bx_p in (1.45, 5.95, 10.45):
        rp._add_closed_beam_p0p1(
            bm_fcw,
            Vector((bx_p, -2.05, 14.40)),
            Vector((bx_p, -0.78, zc - 0.06)),
            1.36,
            1.15,
            mat_index=0,
            uv_lay=uv_fcw,
        )
        for kr_b in range(11):
            fb = (kr_b + 0.5) / 11.0
            yb_r = -2.55 + (-0.78 - (-2.05)) * fb
            zb_r = 14.70 + (zc - 0.25 - 14.70) * fb
            add_disjoint_box(bm_fcw, (bx_p, yb_r, zb_r), (0.68, 0.30, 0.28), mat_idx=2)
    finalize_bmesh_object(scene, mats, bm_fcw, ["aged_bronze", "blued_steel", "brass_gold"], "CW_front_cliff_retaining_wall", mon, uv_scale=0.20)

    # Nâng 3 cột giàn ăng-ten viễn thông & Mái Vòm Quan Sát Đồng-Kính Hổ Phách lên lộ trọn trên vai trái Boong-ke (`c4` `1:1`!)
    for idx_m in range(3):
        m_grp = scene.objects.get(f"CW_antenna_mast_{idx_m}_grp")
        if m_grp is not None:
            m_grp.location.z += CORE_LIFT_Z
    for dm_nm in ("CW_bunker_bastion_8", "CW_observatory_drum_frame", "CW_observatory_dome"):
        dm_ob = scene.objects.get(dm_nm)
        if dm_ob is not None:
            dm_ob.location.z += 4.20

    # 3. BOONG-KE LÕI KHU 9 GIÁP THÉP TÔI XANH ĐẠI SỐNG GÂN VÁT BẬC (`CW_armored_core` `2-manifold`) + DỐC ĐỒNG + TUABIN LÕI PHÁO ĐÀI!
    acx, acy = lay.ARMORED_CORE_XY
    zb_ac = lay.Z_CORE_BASE + 0.02
    zt_ac = lay.Z_CORE_TOP + CORE_LIFT_Z  # 37.00 m
    bm_ac = bmesh.new()
    uv_ac = bm_ac.loops.layers.uv.new("UVMap")

    def core_oct_ring(z_val: float, shrink: float) -> list[tuple[float, float, float]]:
        hx, hy, ch = 7.65 * shrink, 6.55 * shrink, 2.15 * shrink
        pts2 = [
            (-hx + ch, -hy), (hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch),
            (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch),
        ]
        return [(acx + px, acy + py, z_val) for px, py in pts2]

    rp._add_closed_loft(
        bm_ac,
        [core_oct_ring(zb_ac, 1.00), core_oct_ring(zb_ac + 7.80, 0.90), core_oct_ring(zt_ac, 0.74)],
        mat_index=0,
        uv_lay=uv_ac,
        uv_scale=0.15,
    )
    # 16 Đại Trụ Sống Gân Giáp Thép Tôi Xanh Vát Vai Dày Hầm Hố + Viền Đai Đinh Tán Đồng (thấp hơn `g_core_planetary_ring` tại `zt_ac - 0.45` để 0 chạm!)
    z_rib_hi = zt_ac - 0.95
    for rx_off in (-4.4, -2.95, -1.65, 1.65, 2.95, 4.4):
        for sgn_y in (-1.0, 1.0):
            rp._add_closed_beam_p0p1(
                bm_ac,
                Vector((acx + rx_off, acy + sgn_y * 6.72, zb_ac + 0.06)),
                Vector((acx + rx_off * 0.78, acy + sgn_y * (6.55 * 0.77 + 0.28), z_rib_hi)),
                0.92,
                0.98,
                mat_index=1,
                uv_lay=uv_ac,
            )
            rp._add_closed_box(
                bm_ac, acx + rx_off * 0.77, acy + sgn_y * (6.55 * 0.75), z_rib_hi - 0.35, z_rib_hi + 0.18,
                0.96, 0.88, top_scale=(0.82, 0.65), mat_index=3, uv_lay=uv_ac,
            )
    for ry_off in (-2.3, 2.3):
        for sgn_x in (-1.0, 1.0):
            rp._add_closed_beam_p0p1(
                bm_ac,
                Vector((acx + sgn_x * 7.82, acy + ry_off, zb_ac + 0.06)),
                Vector((acx + sgn_x * (7.65 * 0.77 + 0.28), acy + ry_off * 0.78, z_rib_hi)),
                0.98,
                0.92,
                mat_index=1,
                uv_lay=uv_ac,
            )
            rp._add_closed_box(
                bm_ac, acx + sgn_x * (7.65 * 0.75), acy + ry_off * 0.77, z_rib_hi - 0.35, z_rib_hi + 0.18,
                0.88, 0.96, top_scale=(0.65, 0.82), mat_index=3, uv_lay=uv_ac,
            )
    sill_z = lay.Z_CORE_PORTAL_SILL + 0.65
    rp._add_closed_box(bm_ac, acx, acy - 6.36, sill_z, sill_z + 3.65, 3.55, 0.68, mat_index=3, uv_lay=uv_ac)
    rp._add_closed_box(bm_ac, acx, acy - 6.72, sill_z + 0.12, sill_z + 3.08, 2.65, 0.18, mat_index=2, uv_lay=uv_ac)
    finalize_bmesh_object(scene, mats, bm_ac, ["blued_steel", "core_rib_steel", "dark_recess", "brass_warm"], "CW_armored_core", mon, uv_scale=0.16)

    # Đường dốc đồng thau dẫn lên cửa chính Boong-ke (`CW_core_front_ramp`)
    bm_rm = bmesh.new()
    uv_rm = bm_rm.loops.layers.uv.new("UVMap")
    rfy, rhy = lay.CORE_RAMP_FOOT_XY[1], acy - 6.90
    rp._add_closed_loft(
        bm_rm,
        [
            [(acx - 1.65, rfy, zc + 0.02), (acx + 1.65, rfy, zc + 0.02), (acx + 1.65, rhy, zc + 0.02), (acx - 1.65, rhy, zc + 0.02)],
            [(acx - 1.55, rfy, zc + 0.24), (acx + 1.55, rfy, zc + 0.24), (acx + 1.55, rhy, sill_z), (acx - 1.55, rhy, sill_z)],
        ],
        mat_index=0,
        uv_lay=uv_rm,
        uv_scale=0.22,
    )
    for sgn in (-1.0, 1.0):
        rp._add_closed_beam_p0p1(
            bm_rm,
            Vector((acx + sgn * 1.58, rfy, zc + 0.45)),
            Vector((acx + sgn * 1.58, rhy, sill_z + 0.48)),
            0.24,
            0.56,
            mat_index=1,
            uv_lay=uv_rm,
        )
    finalize_bmesh_object(scene, mats, bm_rm, ["silver_steel", "brass_gold"], "CW_core_front_ramp", mon, uv_scale=0.22)

    # Rô-to Tuabin Năng Lượng Lõi Pháo Đài Khu 9 (`CW_core_power_turbine`: 16 cánh tuabin đồng nghiêng khí động học xoay ngược chiều vành hành tinh!)
    rtx, rty = lay.RADAR_TOWER_XY
    bm_ct = bmesh.new()
    add_annular_collar_bm(bm_ct, Matrix.Identity(4), -0.32, 0.32, 4.45, 5.05, 32, mat_idx=1)
    for kb in range(16):
        ang_b = 2.0 * math.pi * kb / 16.0
        add_disjoint_box(
            bm_ct,
            (5.42 * math.cos(ang_b), 5.42 * math.sin(ang_b), 0.0),
            (0.92, 0.26, 0.54),
            mat_idx=0,
            rot_xyz=(0.38, 0.0, ang_b),
        )
    core_turb = finalize_bmesh_object(
        scene, mats, bm_ct, ["brass_gold", "blued_steel"], "CW_core_power_turbine", root,
        location=(rtx, rty, zt_ac + 0.48),
    )
    rotors["CW_core_power_turbine"] = core_turb

    # 2 Tuabin Quạt Hút Khí Nhiệt Lõi Đồng trên hai vai nóc Boong-ke (`CW_core_vent_turbine_0`, `CW_core_vent_turbine_1`)
    for iv, (vx_m, vy_m) in enumerate([(acx + 3.2, acy - 3.6), (acx - 4.4, acy - 3.6)]):
        bm_vt = bmesh.new()
        add_closed_lathe(bm_vt, Matrix.Identity(4), [(0.0, 0.0), (0.48, 0.0), (0.42, 0.95), (0.76, 1.32), (0.28, 1.68), (0.0, 1.68)], 14, mat_idx=0)
        for kv in range(8):
            av = 2.0 * math.pi * kv / 8.0
            add_disjoint_box(bm_vt, (0.64 * math.cos(av), 0.64 * math.sin(av), 1.18), (0.42, 0.10, 0.46), mat_idx=1, rot_xyz=(0.35, 0.0, av))
        vt_ob = finalize_bmesh_object(scene, mats, bm_vt, ["brass_gold", "copper_pipe"], f"CW_core_vent_turbine_{iv}", root, location=(vx_m, vy_m, zt_ac + 0.06))
        rotors[f"CW_core_vent_turbine_{iv}"] = vt_ob

    # 4. ĐÀI RADA MẢNG PHA `AN/MPQ-65` XOAY TRÒN `360°` (`CW_sam_radar_turret`) & 2 BỆ TÊN LỬA `SAM` QUAY QUÉT (`CW_sam_launcher_0..1`) & `PANTSIR-S1`!
    srx, sry, srz, _ = lay.SAM_RADAR_SPEC
    bm_sr = bmesh.new()
    add_disjoint_box(bm_sr, (0.0, 0.0, 0.45), (2.25, 2.05, 0.86), mat_idx=1)
    n_arr = Vector((math.cos(math.radians(26.0)), 0.0, math.sin(math.radians(26.0)))).normalized()
    arr_c = Vector((0.0, 0.0, 2.05))
    add_disjoint_beam(bm_sr, tuple(arr_c - n_arr * 0.36), tuple(arr_c + n_arr * 0.05), 2.35, 2.65, mat_idx=1)
    add_disjoint_beam(bm_sr, tuple(arr_c + n_arr * 0.06), tuple(arr_c + n_arr * 0.16), 1.96, 2.32, mat_idx=0)
    add_disjoint_box(bm_sr, (-0.35, 0.0, 3.22), (0.24, 2.38, 0.24), mat_idx=2)
    add_disjoint_box(bm_sr, (-0.75, 0.0, 1.85), (0.62, 1.35, 1.10), mat_idx=2)
    sr_ob = finalize_bmesh_object(scene, mats, bm_sr, ["brass_gold", "blued_steel", "copper_pipe"], "CW_sam_radar_turret", root, location=(srx, sry, srz + 0.48))
    rotors["CW_sam_radar_turret"] = sr_ob

    for idx_sm, (smx, smy, _smz, _smyaw, sm_el_deg) in enumerate(lay.SAM_LAUNCHER_SPECS):
        zb_sm = lay.terrain_height_at(smx, smy) + 0.36
        el_sm = math.radians(sm_el_deg)
        dir_m = Vector((math.cos(el_sm), 0.0, math.sin(el_sm))).normalized()
        up_m = Vector((-math.sin(el_sm), 0.0, math.cos(el_sm))).normalized()
        bm_sm = bmesh.new()
        add_disjoint_box(bm_sm, (0.0, 0.0, 0.32), (2.20, 1.82, 0.56), mat_idx=1)
        add_disjoint_box(bm_sm, (-0.88, 0.0, 0.96), (0.92, 1.58, 0.72), mat_idx=2)
        piv_m = Vector((-0.45, 0.0, 1.02))
        add_disjoint_beam(bm_sm, tuple(piv_m - dir_m * 0.42), tuple(piv_m + dir_m * 2.95), 0.24, 1.34, mat_idx=1)
        for sy_h in (-0.48, 0.48):
            add_disjoint_beam(bm_sm, (0.55, sy_h, 0.65), tuple(piv_m + dir_m * 1.45 + Vector((0.0, sy_h, -0.10))), 0.14, 0.14, mat_idx=0)
        for row_c in (0, 1):
            for sy_c in (-0.36, 0.36):
                c0 = piv_m - dir_m * 0.82 + Vector((0.0, sy_c, 0.0)) + up_m * (0.42 + row_c * 0.64)
                c1 = c0 + dir_m * 4.22
                add_disjoint_beam(bm_sm, tuple(c0), tuple(c1), 0.55, 0.55, mat_idx=1 if row_c == 0 else 2)
                for fu in (0.14, 0.50, 0.88):
                    pm = c0.lerp(c1, fu)
                    add_disjoint_beam(bm_sm, tuple(pm - dir_m * 0.06), tuple(pm + dir_m * 0.06), 0.62, 0.62, mat_idx=0)
        sm_ob = finalize_bmesh_object(scene, mats, bm_sm, ["brass_gold", "blued_steel", "aged_bronze"], f"CW_sam_launcher_{idx_sm}", root, location=(smx, smy, zb_sm))
        scanners[f"CW_sam_launcher_{idx_sm}"] = sm_ob

    # Tổ hợp Phòng không `Pantsir-S1` (`CW_aa_pantsir_turret` + con `CW_pantsir_search_radar` xoay `360°` trên đỉnh!)
    tx_a, ty_a, tz_a = 18.80, 15.45, lay.Z_FORTRESS_RIGHT_DECK + 0.42
    bm_pt = bmesh.new()
    add_disjoint_box(bm_pt, (0.0, 0.0, 0.68), (2.18, 2.02, 1.24), mat_idx=1)
    el_p = Vector((1.0, 0.0, 0.72)).normalized()
    up_p = Vector((-0.72, 0.0, 1.0)).normalized()
    for sy_g in (-0.52, 0.52):
        p0_g = Vector((0.68, sy_g, 1.05))
        add_disjoint_beam(bm_pt, tuple(p0_g), tuple(p0_g + el_p * 3.25), 0.14, 0.14, mat_idx=0)
    for sy_s in (-1.0, 1.0):
        for row_m in (0, 1):
            for col_m in (-1, 0, 1):
                mb0 = Vector((0.0, sy_s * (1.24 + row_m * 0.25), 0.98)) + up_p * (col_m * 0.25) - el_p * 0.80
                add_disjoint_beam(bm_pt, tuple(mb0), tuple(mb0 + el_p * 2.18), 0.20, 0.20, mat_idx=2)
    add_closed_lathe(bm_pt, Matrix.Translation((0.96, 0.0, 1.08)) @ Matrix.Rotation(math.radians(54.0), 4, "Y"), [(0.0, 0.0), (0.44, 0.0), (0.20, 0.34), (0.0, 0.34)], 12, mat_idx=0)
    pantsir_ob = finalize_bmesh_object(scene, mats, bm_pt, ["brass_gold", "blued_steel", "copper_pipe"], "CW_aa_pantsir_turret", root, location=(tx_a, ty_a, tz_a))
    scanners["CW_aa_pantsir_turret"] = pantsir_ob

    bm_psr = bmesh.new()
    add_closed_lathe(bm_psr, Matrix.Identity(4), [(0.0, 0.0), (0.20, 0.0), (0.18, 0.52), (0.0, 0.52)], 10, mat_idx=1)
    add_disjoint_box(bm_psr, (0.0, 0.0, 0.68), (0.34, 2.28, 0.34), mat_idx=0)
    psr_ob = finalize_bmesh_object(scene, mats, bm_psr, ["brass_gold", "blued_steel"], "CW_pantsir_search_radar", pantsir_ob, location=(-0.32, 0.0, 1.32))
    rotors["CW_pantsir_search_radar"] = psr_ob

    # 5. ĐẠI THÁP CHỈ HUY RADA CHẢO PARABOL ĐỒNG `Ø 14,0 M` (`CW_radar_pedestal` `2-manifold` + `CW_radar_azimuth_yoke` + `CW_radar_inner_gear_ring`)!
    bm_rp = bmesh.new()
    uv_rp = bm_rp.loops.layers.uv.new("UVMap")
    zp_base = zt_ac + 0.92  # Ngay phía trên Rô-to Tuabin Lõi Khu 9 (0 overlap!)
    z_t1 = zp_base + 4.85
    z_t2 = lay.Z_RADAR_PEDESTAL_TOP + CORE_LIFT_Z + 0.65
    rp._add_closed_box(bm_rp, rtx, rty, zp_base, z_t1, 7.80, 6.85, top_scale=(0.88, 0.88), mat_index=0, uv_lay=uv_rp, uv_scale=0.18)
    for sx_p in (-1.0, 1.0):
        for sy_p in (-1.0, 1.0):
            rp._add_closed_box(bm_rp, rtx + sx_p * 3.55, rty + sy_p * 3.05, zp_base + 0.04, z_t1 - 0.02, 0.62, 0.62, mat_index=1, uv_lay=uv_rp)
    rp._add_closed_box(bm_rp, rtx, rty - 3.25, zp_base + 1.55, zp_base + 3.45, 2.15, 0.24, mat_index=1, uv_lay=uv_rp)
    rp._add_closed_box(bm_rp, rtx, rty + 0.55, z_t1 + 0.02, z_t2, 4.85, 4.65, top_scale=(0.78, 0.82), mat_index=0, uv_lay=uv_rp, uv_scale=0.18)
    # Cặp Tháp Kim Thu Phát Viễn Đoán Cao Vút phía sau lưng Chảo Rada (`y = rty + 4.95`, cách đối trọng quay > 1.15 m suốt biên độ ±15°!)
    rp._add_closed_box(bm_rp, rtx + 0.10, rty + 4.25, z_t1 - 0.75, z_t1 - 0.15, 3.45, 1.95, mat_index=0, uv_lay=uv_rp)
    for mx_off, z_top_m in ((-1.05, 62.20), (1.25, 60.40)):
        mx_w, my_w = rtx + mx_off, rty + 4.95
        rp._add_closed_box(bm_rp, mx_w, my_w, z_t1 - 0.14, z_t1 + 8.60, 0.52, 0.52, top_scale=(0.55, 0.55), mat_index=0, uv_lay=uv_rp)
        rp._add_closed_box(bm_rp, mx_w, my_w, z_t1 + 8.62, z_top_m, 0.24, 0.24, top_scale=(0.30, 0.30), mat_index=1, uv_lay=uv_rp)
        for z_cb in (z_t1 + 5.5, z_t1 + 9.2, z_t1 + 12.8, z_top_m - 1.8):
            rp._add_closed_box(bm_rp, mx_w, my_w, z_cb, z_cb + 0.14, 1.35, 0.14, mat_index=1, uv_lay=uv_rp)
    finalize_bmesh_object(scene, mats, bm_rp, ["blued_steel", "brass_gold"], "CW_radar_pedestal", mon, uv_scale=0.18)

    # Cụm Càng Xoay Phương Vị + Chảo Rada Parabol Đồng `Ø 14,0 m` + Feed Horn (`CW_radar_azimuth_yoke` đặt tâm xoay tại `(rtx, rty + 0.55, z_t2 + 0.06)`)
    yoke_piv = Vector((rtx, rty + 0.55, z_t2 + 0.06))
    dc_world = Vector((lay.RADAR_DISH_CENTER[0], lay.RADAR_DISH_CENTER[1], lay.RADAR_DISH_CENTER[2] + CORE_LIFT_Z + 0.35))
    dc_loc = dc_world - yoke_piv
    dish_r = lay.RADAR_DISH_DIAM * 0.5
    dish_depth = 2.35
    dish_fwd = Vector((0.36, -0.85, 0.38)).normalized()
    dish_right = dish_fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    dish_up = dish_right.cross(dish_fwd).normalized()

    bm_yk = bmesh.new()
    uv_yk = bm_yk.loops.layers.uv.new("UVMap")
    # Đế bàn xoay & buồng đối trọng phía sau lưng chảo (cách giàn ăng-ten > 1.8 m suốt biên độ quét ±15°!)
    add_closed_lathe(bm_yk, Matrix.Identity(4), [(0.0, 0.0), (1.95, 0.0), (1.78, 0.72), (0.0, 0.72)], 20, mat_idx=1)
    add_disjoint_box(bm_yk, (0.0, 1.45, 2.05), (3.60, 2.85, 2.55), mat_idx=2)
    p_cf = dc_loc + dish_fwd * (-0.35 * dish_depth)
    p_cb = p_cf - dish_fwd * 0.28
    add_disjoint_beam(bm_yk, (0.0, 0.25, 1.35), tuple(p_cb - dish_fwd * 0.35), 0.96, 0.92, mat_idx=1)

    # Vỏ Chảo Parabol Đồng Vàng `2-manifold` (32 múi xuyên tâm sáng rực rỡ!)
    n_az, n_rad, thick_d = 32, 6, 0.28
    r_vals = [0.42 + (dish_r - 0.42) * (kr / float(n_rad)) for kr in range(n_rad + 1)]
    front_rings, back_rings = [], []
    for rr in r_vals:
        u_r = rr / dish_r
        z_par = dish_depth * (u_r * u_r - 0.35)
        rf, rb = [], []
        for ka in range(n_az):
            ang = 2.0 * math.pi * ka / n_az
            pf = dc_loc + dish_right * (rr * math.cos(ang)) + dish_up * (rr * math.sin(ang)) + dish_fwd * z_par
            rf.append(bm_yk.verts.new(pf))
            rb.append(bm_yk.verts.new(pf - dish_fwd * thick_d))
        front_rings.append(rf)
        back_rings.append(rb)
    v_cf = bm_yk.verts.new(p_cf)
    v_cb = bm_yk.verts.new(p_cb)
    for ka in range(n_az):
        kan = (ka + 1) % n_az
        bm_yk.faces.new((v_cf, front_rings[0][ka], front_rings[0][kan])).material_index = 0
        bm_yk.faces.new((v_cb, back_rings[0][kan], back_rings[0][ka])).material_index = 2
        for kr in range(n_rad):
            bm_yk.faces.new((front_rings[kr][ka], front_rings[kr + 1][ka], front_rings[kr + 1][kan], front_rings[kr][kan])).material_index = 0
            bm_yk.faces.new((back_rings[kr][kan], back_rings[kr + 1][kan], back_rings[kr + 1][ka], back_rings[kr][ka])).material_index = 2
        bm_yk.faces.new((front_rings[-1][ka], back_rings[-1][ka], back_rings[-1][kan], front_rings[-1][kan])).material_index = 1

    # Vành gờ thép tôi xanh – đồng dày bọc quanh mép ngoài Chảo Rada Ø 14 m + bầu đĩa trung tâm tối tạo chiều sâu hút mắt đúng `c4`!
    M_dish_rim = Matrix.Translation(dc_loc) @ gk.axis_matrix(tuple(dish_fwd))
    z_rim_par = dish_depth * (1.0 - 0.35)
    add_annular_collar_bm(bm_yk, M_dish_rim, z_rim_par - 0.36, z_rim_par + 0.22, dish_r - 0.38, dish_r + 0.32, 36, mat_idx=2)
    add_annular_collar_bm(bm_yk, M_dish_rim, z_rim_par + 0.04, z_rim_par + 0.28, dish_r - 0.18, dish_r + 0.20, 36, mat_idx=1)
    add_closed_lathe(bm_yk, Matrix.Translation(p_cf) @ gk.axis_matrix(tuple(dish_fwd)), [(0.0, 0.01), (1.35, 0.01), (1.20, 0.26), (0.0, 0.26)], 20, mat_idx=2)

    # 16 sống gân đồng sau lưng chảo + 3 chân giằng Feed Horn trước lòng chảo (`c4` có đúng 3 giằng chữ Y!)
    rib_rs = [0.75, 2.30, 3.95, 5.45, dish_r * 0.95]
    for k_rib in range(16):
        ang_r = 2.0 * math.pi * k_rib / 16.0
        ca_r, sa_r = math.cos(ang_r), math.sin(ang_r)
        for kr_s in range(len(rib_rs) - 1):
            r_a, r_b = rib_rs[kr_s], rib_rs[kr_s + 1]
            pa_r = dc_loc + dish_right * (r_a * ca_r) + dish_up * (r_a * sa_r) + dish_fwd * (dish_depth * ((r_a / dish_r) ** 2 - 0.35) - thick_d - 0.09)
            pb_r = dc_loc + dish_right * (r_b * ca_r) + dish_up * (r_b * sa_r) + dish_fwd * (dish_depth * ((r_b / dish_r) ** 2 - 0.35) - thick_d - 0.09)
            add_disjoint_beam(bm_yk, tuple(pa_r), tuple(pb_r), 0.15, 0.20, mat_idx=1)

    p_focus = dc_loc + dish_fwd * 4.15
    add_disjoint_beam(bm_yk, tuple(p_cf + dish_fwd * 0.05), tuple(p_focus + dish_fwd * 0.15), 0.42, 0.42, mat_idx=1)
    for k_leg in range(3):
        ang_l = math.radians(30.0 + 120.0 * k_leg)
        r_m = dish_r * 0.74
        z_m = dish_depth * ((r_m / dish_r) ** 2 - 0.35) + 0.06
        p_foot = dc_loc + dish_right * (r_m * math.cos(ang_l)) + dish_up * (r_m * math.sin(ang_l)) + dish_fwd * z_m
        add_disjoint_beam(bm_yk, tuple(p_foot), tuple(p_focus - dish_fwd * 0.10), 0.16, 0.16, mat_idx=1)

    yoke_ob = finalize_bmesh_object(scene, mats, bm_yk, ["brass_gold", "brass_warm", "blued_steel"], "CW_radar_azimuth_yoke", root, uv_scale=0.16, location=tuple(yoke_piv))
    scanners["CW_radar_azimuth_yoke"] = yoke_ob

    # Vành Bánh Răng Đồng Tâm Lòng Chảo Rada (`CW_radar_inner_gear_ring` — con của `CW_radar_azimuth_yoke`, xoay quanh đúng pháp tuyến chảo!)
    r_ring_dish = dish_r * 0.56  # 3.92 m, nằm giữa tâm chảo và chân 3 thanh giằng (`0.74 * dish_r`) -> 0 va chạm 100%!
    z_par_ring = dish_depth * ((r_ring_dish / dish_r) ** 2 - 0.35) + 0.22
    bm_dr = bmesh.new()
    add_toothed_collar_bm(bm_dr, Matrix.Identity(4), r_ring_dish - 0.36, r_ring_dish, r_ring_dish + 0.28, -0.14, 0.14, 52, 0, 1)
    dish_ring_ob = finalize_bmesh_object(scene, mats, bm_dr, ["brass_gold", "copper_pipe"], "CW_radar_inner_gear_ring", yoke_ob)
    dish_ring_ob.rotation_mode = "QUATERNION"
    dish_ring_ob.rotation_quaternion = gk.axis_matrix(tuple(dish_fwd)).to_quaternion()
    dish_ring_ob.location = dc_loc + dish_fwd * z_par_ring
    rotors["CW_radar_inner_gear_ring"] = dish_ring_ob

    # 6. HAI ĐẠI TUA-BIN ĐIỆN GIÓ CƠ KHÍ CÁNH GIÀN XƯƠNG CÁ ĐỒNG – THÉP (`CW_turbine_tower_1..2` `2-manifold` + `CW_turbine_rotor_1..2`, `c3` `1:1`!)
    rot_axis = Vector((0.62, -0.78, 0.0)).normalized()
    nac_yaw = math.atan2(rot_axis.y, rot_axis.x)

    for t_idx, (t_base, hub_z, bl_r) in enumerate(
        [
            (lay.TURBINE_1_BASE, lay.TURBINE_1_HUB_Z, lay.TURBINE_1_BLADE_R),
            (lay.TURBINE_2_BASE, lay.TURBINE_2_HUB_Z, lay.TURBINE_2_BLADE_R),
        ],
        start=1,
    ):
        tx, ty, tz = t_base
        zb_t = tz + 0.02
        bm_tw = bmesh.new()
        # Bệ tròn + trụ côn thép tôi xanh có 4 vòng đai đồng vàng chia đốt như ảnh `c3`!
        prof_tw = [(0.0, zb_t), (1.92, zb_t), (1.72, zb_t + 0.90), (1.16, zb_t + 0.95), (0.68, hub_z - 0.95), (0.0, hub_z - 0.95)]
        add_closed_lathe(bm_tw, Matrix.Translation((tx, ty, 0.0)), prof_tw, 18, mat_idx=0, smooth=False)
        for u_band in (0.22, 0.48, 0.74, 0.94):
            z_bd = (zb_t + 1.0) + (hub_z - 1.1 - (zb_t + 1.0)) * u_band
            r_bd = 1.16 * (1.0 - 0.41 * u_band) + 0.10
            add_annular_collar_bm(bm_tw, Matrix.Translation((tx, ty, 0.0)), z_bd - 0.22, z_bd + 0.22, r_bd * 0.65, r_bd, 18, mat_idx=1)
        # Khung sườn hộp số hở trên đỉnh trụ (`Nacelle` cơ khí hở lộ bánh răng đồng lớn `c3`!)
        nac_back = Vector((tx, ty, hub_z)) - rot_axis * 1.15
        add_disjoint_box(bm_tw, (nac_back.x, nac_back.y, hub_z), (2.45, 1.55, 1.45), mat_idx=0, rot_xyz=(0.0, 0.0, nac_yaw))
        add_disjoint_box(bm_tw, (nac_back.x - rot_axis.x * 0.85, nac_back.y - rot_axis.y * 0.85, hub_z + 0.1), (1.05, 1.75, 1.65), mat_idx=1, rot_xyz=(0.0, 0.0, nac_yaw))
        finalize_bmesh_object(scene, mats, bm_tw, ["blued_steel", "brass_gold"], f"CW_turbine_tower_{t_idx}", mon, uv_scale=0.22)

        # Rô-to 3 cánh giàn khung xương cá đồng – thép (`CW_turbine_rotor_1..2`, xoay quanh trục cục bộ Z = `rot_axis`)
        p_hub = Vector((tx, ty, hub_z)) + rot_axis * 2.05
        bm_rt = bmesh.new()
        add_closed_lathe(bm_rt, Matrix.Identity(4), [(0.0, -0.45), (0.86, -0.45), (0.94, 0.15), (0.28, 0.92), (0.0, 0.92)], 16, mat_idx=0, smooth=True)
        add_toothed_collar_bm(bm_rt, Matrix.Identity(4), 0.72, 1.18, 1.38, -0.36, -0.10, 24, 0, 1)
        for kb in range(3):
            ab = math.radians(18.0 + 120.0 * kb)
            ux_b = Vector((math.cos(ab), math.sin(ab), 0.0))
            uy_b = Vector((-math.sin(ab), math.cos(ab), 0.0))
            # Hai thanh xà dọc cánh bản rộng + 8 thanh nan ngang tạo cánh giàn khung cơ khí bề thế sắc sảo như `c3`!
            p_root_a = ux_b * 0.85 - uy_b * 0.56
            p_root_b = ux_b * 0.85 + uy_b * 0.56
            p_tip_a = ux_b * bl_r - uy_b * 0.28
            p_tip_b = ux_b * bl_r + uy_b * 0.28
            add_disjoint_beam(bm_rt, tuple(p_root_a), tuple(p_tip_a), 0.18, 0.20, mat_idx=0)
            add_disjoint_beam(bm_rt, tuple(p_root_b), tuple(p_tip_b), 0.18, 0.20, mat_idx=0)
            add_disjoint_beam(bm_rt, tuple(p_tip_a), tuple(p_tip_b), 0.18, 0.20, mat_idx=0)
            for kr_g in range(1, 9):
                uf = kr_g / 9.0
                ra_g = p_root_a.lerp(p_tip_a, uf)
                rb_g = p_root_b.lerp(p_tip_b, uf)
                add_disjoint_beam(bm_rt, tuple(ra_g), tuple(rb_g), 0.14, 0.15, mat_idx=1 if (kr_g % 2 == 0) else 0)
        rt_ob = finalize_bmesh_object(scene, mats, bm_rt, ["brass_gold", "blued_steel"], f"CW_turbine_rotor_{t_idx}", root)
        rt_ob.rotation_mode = "QUATERNION"
        rt_ob.rotation_quaternion = gk.axis_matrix(tuple(rot_axis)).to_quaternion()
        rt_ob.location = p_hub
        rotors[f"CW_turbine_rotor_{t_idx}"] = rt_ob
