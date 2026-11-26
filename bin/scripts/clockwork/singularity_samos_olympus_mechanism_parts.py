"""
Bộ phận cảnh quan & kiến trúc riêng cho BẢN CƠ KHÍ `singularity-samos-olympus` (Wave 3 — E5).
Được `assemble_mechanism_glb.py` nạp tự động qua `build(scene, root, mech, raw) -> dict[part_id, Object]`.

Đối chiếu 1:1 `concept_house_e5_olympus_samos_clockwork_hero.jpg` & CMP v2 (`#78`):
  - BỎ bệ lục giác cẩm thạch (`SM_hex_marble_rim`), mặt biển tự nhiên (`SM_aegean_sea_water`), vách núi cẩm thạch (`SM_pentelic_cliff_massif`) và phù điêu trán tường (`SM_pediment_relief`).
  - THÊM bệ khung thép bậc chữ thập gọn sát chân núi (không dư mảng vàng trống bên phải) + 2 khay nước kính ngọc lam viền đồng + 2 hệ dải sóng vàng uốn (`CW_gold_wave_left`, `CW_gold_wave_right`).
  - THÊM núi vách thép bạc đa diện sắc cạnh (`CW_steel_cliff_*`), khoét trống 100% lòng & vành 26 cột Exedra, đỡ chắc dưới Sảnh Thang Lớn Giữa và tích hợp vách thép vát + dầm giàn chéo X đỡ bệ Cây ô liu bên phải (không dùng 4 cột mảnh dài).
  - THÊM giàn nâng cắt kéo thép bạc chữ X sáng rõ (`CW_scissor_arm_pos`, `CW_scissor_arm_neg`) + 3 trục vít me đồng `ls_ex1..ls_ex3` nâng trọn khối Exedra (`CW_exedra_platform`) đúng `+2,0 m` trong nhịp `4–16`.
  - THÊM 4 đại bánh xe nước đồng nan hoa kép `Ø 5,2 m` (`CW_waterwheel_1..4` đồng tâm `g_ww1..g_ww4` 60T) + 4 máng đồng đón thác phía sau/trên để lộ 100% mặt bánh xe nước vàng từ góc nhìn hero.
  - THÊM thanh răng mạ vàng dọc má phải cầu thang dài (`CW_stair_golden_rack`) ăn nhịp với `g_st1, g_st2` & khung giàn thép phải lộ đôi đại bánh răng `g_st_big1 (Ø 3,89 m), g_st_big2 (Ø 3,02 m)`.
  - Đồng bộ sắc kim khí cho Đại điện, Rotunda, Exedra (cột & bậc đồng thau ấm + tường/nền thép bạc phay + vòm lưới vàng kính + 3 bánh răng trán tường `g_ped1..g_ped3`).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import singularity_samos_olympus_parts as sp  # noqa: E402


def _build_clockwork_extra_materials(mats: dict) -> None:
    ph = kit.build_polyhaven_gltf_material
    mats["steel_facet"] = ph(
        "CW_SM_steel_facet", "metal_plate_02",
        base_override_linear=(0.54, 0.57, 0.63), metallic=0.76, rough_scale=0.42, rough_bias=0.06, contrast=1.22,
    )
    mats["steel_bright_beam"] = ph(
        "CW_SM_steel_bright_beam", "metal_plate_02",
        base_override_linear=(0.64, 0.67, 0.72), metallic=0.72, rough_scale=0.38, rough_bias=0.05, contrast=1.18,
    )
    mats["steel_truss"] = ph(
        "CW_SM_steel_truss", "metal_plate_02",
        base_override_linear=(0.25, 0.27, 0.31), metallic=0.76, rough_scale=0.48, rough_bias=0.07, contrast=1.18,
    )
    mats["glass_basin"] = ph(
        "CW_SM_glass_basin", "metal_plate_02",
        base_override_linear=(0.11, 0.48, 0.64), metallic=0.16, rough_scale=0.16, rough_bias=0.02, contrast=1.12,
    )
    mats["copper_pipe"] = ph(
        "CW_SM_copper_pipe", "metal_plate_02",
        base_override_linear=(0.78, 0.40, 0.18), metallic=0.82, rough_scale=0.40, rough_bias=0.05, contrast=1.15,
    )


def _upgrade_gear_and_shaft_materials(scene: bpy.types.Scene, mats: dict, mech) -> None:
    """Nâng độ sáng & giảm metallic=1.0 của bánh răng đồng / trục vít me để nổi rõ rực rỡ trên IBL cơ khí."""
    brass_luminous = mats["cw_warm_brass"]
    steel_machined = mats["steel_facet"]
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        if ob.name.startswith("CW_ls_"):
            kit.apply_box_uv_and_mat(ob, brass_luminous, uv_scale=0.45)
        elif ob.name.startswith("CW_g_"):
            gid = ob.name[3:]
            g_spec = mech.gears.get(gid)
            target_mat = brass_luminous if (g_spec is None or g_spec.material == "brass") else steel_machined
            if ob.data.materials:
                ob.data.materials[0] = target_mat
            else:
                ob.data.materials.append(target_mat)
        elif ob.name.startswith("CW_s_"):
            if ob.data.materials:
                ob.data.materials[0] = mats["steel_truss"]


def _add_faceted_steel_block(
    ctx: sp.Ctx,
    name: str,
    loc: tuple[float, float, float],
    radii: tuple[float, float, float],
    parent: bpy.types.Object,
    seed: float = 1.0,
) -> bpy.types.Object:
    """Khối vách thép bạc đa diện phẳng sắc cạnh (flat-shaded) đúng chất núi thép trong `clockwork_hero.jpg`."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        jitter = 1.0 + 0.16 * math.sin(nx * 3.7 + ny * 2.9 + seed) + 0.11 * math.cos(nz * 4.1 - nx * 2.3 + seed * 1.7)
        wx = loc[0] + nx * radii[0] * jitter
        wy = loc[1] + ny * radii[1] * jitter
        wz = loc[2] + max(-0.10 * radii[2], (nz * 0.5 + 0.5) * radii[2] * jitter)
        # Khoá cứng: đẩy mọi đỉnh lỡ trồi vào vùng Exedra lùi ra ngoài vành Exedra + 0.85 m!
        dex = math.hypot(wx - sp.EXEDRA_CX, wy - sp.EXEDRA_CY)
        min_r = sp.EXEDRA_R + 0.85
        if dex < min_r and wz > sp.EXEDRA_Z - 1.2:
            if dex > 1e-3:
                wx = sp.EXEDRA_CX + (wx - sp.EXEDRA_CX) * (min_r / dex)
                wy = sp.EXEDRA_CY + (wy - sp.EXEDRA_CY) * (min_r / dex)
            else:
                wy = sp.EXEDRA_CY + min_r
        v.co = (wx, wy, wz)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, mesh)
    ctx.scene.collection.objects.link(ob)
    kit.apply_box_uv_and_mat(ob, ctx.mats["steel_facet"], uv_scale=0.16)
    kit.parent_keep_local(ob, parent)
    return ob


def _add_perimeter_brass_trim(
    ctx: sp.Ctx,
    prefix: str,
    cx: float,
    cy: float,
    sx: float,
    sy: float,
    z_mid: float,
    thick: float,
    height: float,
    parent: bpy.types.Object,
) -> None:
    """Viền đồng thau chạy dọc chu vi mép sàn thép (không phủ kín mặt sàn thành mảng vàng phẳng)."""
    mat_b = ctx.mats["cw_warm_brass"]
    sp.box(ctx, f"{prefix}_trim_N", (sx + thick, thick, height), (cx, cy + 0.5 * sy, z_mid), mat_b, parent, bevel=0.03)
    sp.box(ctx, f"{prefix}_trim_S", (sx + thick, thick, height), (cx, cy - 0.5 * sy, z_mid), mat_b, parent, bevel=0.03)
    sp.box(ctx, f"{prefix}_trim_E", (thick, sy + thick, height), (cx + 0.5 * sx, cy, z_mid), mat_b, parent, bevel=0.03)
    sp.box(ctx, f"{prefix}_trim_W", (thick, sy + thick, height), (cx - 0.5 * sx, cy, z_mid), mat_b, parent, bevel=0.03)


def _build_stepped_chassis_and_basins(ctx: sp.Ctx, root: bpy.types.Object) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Bệ khung thép bậc chữ thập gọn sát chân núi + 2 khay kính ngọc lam viền đồng + 2 bộ dải sóng vàng động."""
    grp = sp.group(ctx, "CW_stepped_chassis_grp", root)
    mat_b = ctx.mats["cw_warm_brass"]

    # 1) Sàn đế thép phay bậc chữ thập ôm gọn núi & khoang máy (KHÔNG lòi mảng vàng trống sang bên phải!)
    sp.box(ctx, "CW_chassis_main_plate", (24.4, 20.6, 1.45), (0.6, 8.2, 0.72), ctx.mats["steel_truss"], grp, bevel=0.08)
    _add_perimeter_brass_trim(ctx, "CW_chassis_main", 0.6, 8.2, 24.5, 20.7, 1.46, 0.48, 0.34, grp)

    sp.box(ctx, "CW_chassis_left_wing", (17.2, 16.4, 1.45), (-10.6, -6.8, 0.72), ctx.mats["steel_truss"], grp, bevel=0.08)
    _add_perimeter_brass_trim(ctx, "CW_chassis_left", -10.6, -6.8, 17.3, 16.5, 1.46, 0.44, 0.34, grp)

    sp.box(ctx, "CW_chassis_right_wing", (14.4, 13.4, 1.45), (9.8, 0.4, 0.72), ctx.mats["steel_truss"], grp, bevel=0.08)
    _add_perimeter_brass_trim(ctx, "CW_chassis_right", 9.8, 0.4, 14.5, 13.5, 1.46, 0.44, 0.34, grp)

    # Bệ sàn cơ khí nâng đỡ 3 trục vít me dưới lòng Exedra
    sp.box(ctx, "CW_scissor_floor_plate", (14.6, 13.6, 0.85), (-6.8, -12.0, 2.85), ctx.mats["steel_truss"], grp, bevel=0.05)
    _add_perimeter_brass_trim(ctx, "CW_scissor_floor", -6.8, -12.0, 14.7, 13.7, 3.30, 0.36, 0.26, grp)

    # 2) Khay nước kính trước-trái (đón Thác #1, #2 & 2 đại bánh xe nước g_ww1, g_ww2)
    sp.box(ctx, "CW_basin_left_frame", (17.2, 11.8, 0.68), (-10.2, -20.6, 0.34), mat_b, grp, bevel=0.05)
    sp.box(ctx, "CW_basin_left_glass", (16.4, 11.0, 1.55), (-10.2, -20.6, 1.36), ctx.mats["glass_basin"], grp, bevel=0.04)
    _add_perimeter_brass_trim(ctx, "CW_basin_left_top", -10.2, -20.6, 16.6, 11.2, 2.14, 0.34, 0.24, grp)

    # 3) Khay nước kính trước-phải (chứa Thuyền Trireme & đón Thác #3, #4 + g_ww3, g_ww4)
    sp.box(ctx, "CW_basin_right_frame", (18.4, 15.8, 0.68), (9.4, -12.2, 0.34), mat_b, grp, bevel=0.05)
    sp.box(ctx, "CW_basin_right_glass", (17.6, 15.0, 1.55), (9.4, -12.2, 1.36), ctx.mats["glass_basin"], grp, bevel=0.04)
    _add_perimeter_brass_trim(ctx, "CW_basin_right_top", 9.4, -12.2, 17.8, 15.2, 2.14, 0.34, 0.24, grp)

    # 4) Dải sóng vàng uốn lượn dày dặn trên mặt khay trái (`gold_wave_left`)
    wave_l = sp.group(ctx, "CW_gold_wave_left", root)
    for iw in range(7):
        wy = -25.2 + iw * 1.58
        pts = [
            (-17.4 + k * 2.40, wy + 0.45 * math.sin(k * 1.35 + iw * 0.8), 2.22 + 0.16 * math.cos(k * 1.6 + iw))
            for k in range(7)
        ]
        kit.add_curved_vein_polyline(ctx.scene, f"CW_gold_wave_L_{iw}", pts, 0.28, 0.18, mat_b, wave_l, sides=6, uv_scale=0.45)

    # 5) Dải sóng vàng uốn lượn trên mặt khay phải (`gold_wave_right`)
    wave_r = sp.group(ctx, "CW_gold_wave_right", root)
    for iw in range(7):
        wx = 1.8 + iw * 2.55
        pts = [
            (wx + 0.46 * math.sin(k * 1.25 + iw * 0.9), -18.8 + k * 2.22, 2.22 + 0.16 * math.sin(k * 1.5 + iw))
            for k in range(7)
        ]
        kit.add_curved_vein_polyline(ctx.scene, f"CW_gold_wave_R_{iw}", pts, 0.28, 0.18, mat_b, wave_r, sides=6, uv_scale=0.45)

    # 6) Ống đồng dẫn thuỷ lực quanh bệ
    for ip, p_pts in enumerate([
        [(-16.2, -14.2, 3.6), (-16.2, -4.0, 3.6), (-16.2, -4.0, 18.5)],
        [(2.6, -14.2, 3.6), (2.6, -14.2, 14.5), (4.0, -14.2, 14.5)],
        [(13.2, -5.2, 3.6), (13.2, -5.2, 16.8), (14.4, -5.2, 16.8)],
    ]):
        kit.add_curved_vein_polyline(ctx.scene, f"CW_copper_pipe_{ip}", p_pts, 0.26, 0.26, ctx.mats["copper_pipe"], grp, sides=10, uv_scale=0.5)

    return wave_l, wave_r


def _build_steel_cliff_and_trusses(ctx: sp.Ctx, root: bpy.types.Object) -> None:
    """Núi thép bạc đa diện sắc cạnh: để hở 100% Exedra & khoang cắt kéo, đỡ chắc dưới Thang giữa & bệ Ô liu phải."""
    grp = sp.group(ctx, "CW_steel_cliff_grp", root)
    mat_b = ctx.mats["cw_warm_brass"]

    # Khối lõi thép đỡ Đại điện đỉnh (2.6, 9.8, z = 16..39 m)
    sp.box(ctx, "CW_summit_steel_core", (17.8, 21.4, 22.8), (sp.TEMPLE_CX, sp.TEMPLE_CY + 0.2, 27.6), ctx.mats["steel_facet"], grp, bevel=0.35)

    # Bệ đỡ Rotunda trái (-17.0, -2.4, z = 20.6..23.0) + 4 dầm chống nghiêng thép bạc đúng concept
    sp.prism(ctx, "CW_rotunda_steel_shelf", 24, 6.2, 20.6, 23.0, ctx.mats["steel_facet"], grp, loc_xy=(sp.ROT_CX, sp.ROT_CY), bevel=0.08)
    sp.prism(ctx, "CW_rotunda_brass_collar", 24, 6.32, 21.6, 22.0, mat_b, grp, r_in=5.8, loc_xy=(sp.ROT_CX, sp.ROT_CY), bevel=0.03)
    for k in range(4):
        ang = math.radians(-155.0 + k * 44.0)
        p_top = (sp.ROT_CX + 5.2 * math.cos(ang), sp.ROT_CY + 5.2 * math.sin(ang), 20.8)
        p_bot = (sp.ROT_CX + 2.0 * math.cos(ang), sp.ROT_CY + 2.0 * math.sin(ang), 1.6)
        kit.add_curved_vein_polyline(ctx.scene, f"CW_rotunda_strut_{k}", [p_bot, p_top], 0.38, 0.38, ctx.mats["steel_bright_beam"], grp, sides=6, uv_scale=0.4)

    # Bệ Cây ô liu bên phải (16.8, 5.5): thay 4 cột mảnh bằng MỎM VÁCH THÉP BẠC ĐA DIỆN + GIÀN DẦM CHÉO X CÔNG-XÔN!
    sp.prism(ctx, "CW_olive_steel_cap", 28, 4.1, 31.2, 33.0, ctx.mats["steel_facet"], grp, loc_xy=(sp.OLIVE_CX, sp.OLIVE_CY), bevel=0.08)
    _add_faceted_steel_block(ctx, "CW_olive_steel_massif_0", (14.4, 5.4, 16.5), (4.8, 4.6, 16.8), grp, seed=11.2)
    _add_faceted_steel_block(ctx, "CW_olive_steel_massif_1", (16.2, 5.5, 22.5), (4.2, 4.0, 10.8), grp, seed=13.7)
    # Các thanh dầm thép bạc & chốt đồng chéo chữ X công-xôn đỡ dưới mỏm Cây ô liu (không cắm cọc mảnh xuống đất)
    cantilever_braces = [
        ((10.6, 2.6, 14.5), (18.4, 3.0, 32.0)),
        ((10.6, 8.4, 14.5), (18.4, 8.0, 32.0)),
        ((11.2, 2.8, 23.0), (17.8, 7.8, 31.8)),
        ((11.2, 8.2, 23.0), (17.8, 3.2, 31.8)),
        ((13.6, 1.8, 17.5), (19.0, 5.5, 32.2)),
    ]
    for ib_idx, (p0_b, p1_b) in enumerate(cantilever_braces):
        kit.add_curved_vein_polyline(ctx.scene, f"CW_olive_cantilever_beam_{ib_idx}", [p0_b, p1_b], 0.42, 0.34, ctx.mats["steel_bright_beam"], grp, sides=4, uv_scale=0.4)

    # Mảng vách thép bạc đa diện sắc cạnh đỡ thẳng dưới Sảnh Thang Lớn Giữa & sườn núi (0 khối lọt vào Exedra!)
    facet_specs = [
        # Đỡ thẳng dưới Sảnh Thang Lớn Giữa (x = 2.6, y = -3.2, z = 16..34.2 m)
        ((2.8, -3.2, 16.2), (6.4, 4.2, 18.2), 1.1),
        ((-2.6, -0.8, 17.5), (5.2, 4.2, 18.0), 2.3),
        ((7.2, -1.8, 17.0), (4.8, 4.4, 17.8), 3.7),
        # Sườn trái nối giữa Rotunda & Đại điện (sau lưng Exedra)
        ((-10.6, 2.6, 17.0), (5.8, 5.0, 21.5), 4.9),
        ((-5.8, 4.8, 18.0), (5.4, 4.8, 20.8), 6.1),
        # Sườn phải & hậu cảnh Đại điện
        ((10.8, 4.8, 17.5), (5.2, 5.2, 19.5), 7.4),
        ((2.6, 18.8, 2.0), (12.6, 5.6, 36.8), 9.8),
    ]
    for idx, (floc, frad, fseed) in enumerate(facet_specs):
        _add_faceted_steel_block(ctx, f"CW_steel_cliff_facet_{idx}", floc, frad, grp, seed=fseed)

    # Khung giàn thép bạc bên hông phải lộ rõ đôi đại bánh răng g_st_big1 (Ø 3,89 m) & g_st_big2 (Ø 3,02 m)
    # kèm 2 thanh chống nghiêng xuống sàn bậc phải y hệt `clockwork_hero.jpg`!
    right_truss_beams = [
        ((11.6, -7.8, 2.0), (11.6, -7.8, 21.0)),
        ((11.6, -0.4, 2.0), (11.6, -0.4, 24.5)),
        ((11.6, -7.8, 10.2), (11.6, -0.4, 18.8)),
        ((11.6, -0.4, 10.2), (11.6, -7.8, 18.8)),
        # Hai chân chống chéo từ khoang bánh răng phải xuống sàn bậc thép phải
        ((11.8, -4.2, 14.6), (15.8, -2.0, 1.5)),
        ((11.8, -0.8, 15.2), (15.8, 2.8, 1.5)),
    ]
    for it_b, (pa, pb) in enumerate(right_truss_beams):
        kit.add_curved_vein_polyline(ctx.scene, f"CW_right_bay_truss_{it_b}", [pa, pb], 0.36, 0.32, ctx.mats["steel_bright_beam"], grp, sides=4, uv_scale=0.4)

    # Thanh răng mạ vàng dọc má phải (+X) của Thang phải dài ăn nhịp g_st1 & g_st2
    kit.add_curved_vein_polyline(
        ctx.scene,
        "CW_stair_golden_rack",
        [(9.2, -9.8, 18.0), (11.4, -3.0, 27.0), (13.6, 3.8, 36.0)],
        0.44,
        0.34,
        mat_b,
        grp,
        sides=4,
        uv_scale=0.4,
    )


def _build_scissor_lift(ctx: sp.Ctx, root: bpy.types.Object) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Giàn nâng cắt kéo thép bạc sáng chữ X dưới Exedra xoay quanh `(-6.8, -12.0, 11.8 m)` ăn khớp 3 vít me đồng."""
    arm_pos = sp.group(ctx, "CW_scissor_arm_pos", root)
    arm_neg = sp.group(ctx, "CW_scissor_arm_neg", root)
    mat_beam = ctx.mats["steel_bright_beam"]
    mat_b = ctx.mats["cw_warm_brass"]

    # 3 mặt phẳng cắt kéo song song theo Y = -16.4, -12.0, -7.6 (trùng khít 3 trục vít me ls_ex1..3)
    for idx, yy in enumerate((-16.4, -12.0, -7.6)):
        kit.add_curved_vein_polyline(
            ctx.scene, f"CW_scissor_beam_pos_{idx}",
            [(-13.2, yy, 4.8), (-6.8, yy, 11.8), (-0.4, yy, 16.6)],
            0.48, 0.34, mat_beam, arm_pos, sides=4, uv_scale=0.4,
        )
        kit.add_curved_vein_polyline(
            ctx.scene, f"CW_scissor_beam_neg_{idx}",
            [(-0.4, yy, 4.8), (-6.8, yy, 11.8), (-13.2, yy, 16.6)],
            0.48, 0.34, mat_beam, arm_neg, sides=4, uv_scale=0.4,
        )
        # Chốt đồng tâm X đường kính 1,1 m sáng rực
        sp.prism(ctx, f"CW_scissor_pin_{idx}", 20, 0.56, 11.35, 12.25, mat_b, arm_pos, loc_xy=(-6.8, yy), bevel=0.04)
        # Gối trượt đồng ăn vào trục vít me ở chân giàn X
        sp.box(ctx, f"CW_scissor_nut_L_{idx}", (0.85, 0.85, 0.85), (-12.8, yy, 4.8), mat_b, arm_pos, bevel=0.05)
        sp.box(ctx, f"CW_scissor_nut_R_{idx}", (0.85, 0.85, 0.85), (-0.8, yy, 4.8), mat_b, arm_neg, bevel=0.05)

    # Thanh giằng đồng nối 3 cặp tay đòn cắt kéo
    sp.box(ctx, "CW_scissor_crossbar_pos_lo", (0.52, 9.6, 0.52), (-10.4, -12.0, 7.9), mat_b, arm_pos, bevel=0.04)
    sp.box(ctx, "CW_scissor_crossbar_neg_lo", (0.52, 9.6, 0.52), (-3.2, -12.0, 7.9), mat_b, arm_neg, bevel=0.04)
    sp.box(ctx, "CW_scissor_crossbar_pos_hi", (0.48, 9.6, 0.48), (-3.2, -12.0, 14.6), mat_b, arm_pos, bevel=0.04)
    sp.box(ctx, "CW_scissor_crossbar_neg_hi", (0.48, 9.6, 0.48), (-10.4, -12.0, 14.6), mat_b, arm_neg, bevel=0.04)
    return arm_pos, arm_neg


def _build_waterwheel_shrouds_and_chutes(ctx: sp.Ctx, root: bpy.types.Object) -> dict[str, bpy.types.Object]:
    """4 đại bánh xe nước đồng nan hoa kép `Ø 5,20 m` đồng tâm `g_ww1..g_ww4` (`60T, Ø 4,68 m`) + 4 máng đồng dẫn thác."""
    specs = [
        ("waterwheel_1", (-12.2, -17.2, 5.0), "X"),
        ("waterwheel_2", (-7.4, -21.2, 5.0), "X"),
        ("waterwheel_3", (4.2, -15.6, 5.0), "Y"),
        ("waterwheel_4", (13.8, -6.6, 5.0), "Y"),
    ]
    out: dict[str, bpy.types.Object] = {}
    chute_grp = sp.group(ctx, "CW_waterfall_chutes_grp", root)
    mat_b = ctx.mats["cw_warm_brass"]

    for wid, (wx, wy, wz), ax_tag in specs:
        w_emp = sp.group(ctx, f"CW_{wid}", root)
        bm = bmesh.new()
        r_in, r_out = 2.15, 2.60
        half_w = 0.52
        n_pad = 20

        # Hai vành đồng hai bên má bánh xe nước + 8 nan hoa đồng lớn ở má ngoài hướng camera
        n_ring_seg = 36
        for side_s in (-1.0, 1.0):
            for rad_a, rad_b in ((r_in - 0.14, r_in + 0.08), (r_out - 0.16, r_out)):
                angs = [2.0 * math.pi * k / n_ring_seg for k in range(n_ring_seg)]
                if ax_tag == "X":
                    x0, x1 = wx + side_s * (half_w - 0.06), wx + side_s * (half_w + 0.08)
                    vo0 = [bm.verts.new((x0, wy + rad_b * math.cos(a), wz + rad_b * math.sin(a))) for a in angs]
                    vo1 = [bm.verts.new((x1, wy + rad_b * math.cos(a), wz + rad_b * math.sin(a))) for a in angs]
                    vi0 = [bm.verts.new((x0, wy + rad_a * math.cos(a), wz + rad_a * math.sin(a))) for a in angs]
                    vi1 = [bm.verts.new((x1, wy + rad_a * math.cos(a), wz + rad_a * math.sin(a))) for a in angs]
                else:
                    y0, y1 = wy + side_s * (half_w - 0.06), wy + side_s * (half_w + 0.08)
                    vo0 = [bm.verts.new((wx + rad_b * math.cos(a), y0, wz + rad_b * math.sin(a))) for a in angs]
                    vo1 = [bm.verts.new((wx + rad_b * math.cos(a), y1, wz + rad_b * math.sin(a))) for a in angs]
                    vi0 = [bm.verts.new((wx + rad_a * math.cos(a), y0, wz + rad_a * math.sin(a))) for a in angs]
                    vi1 = [bm.verts.new((wx + rad_a * math.cos(a), y1, wz + rad_a * math.sin(a))) for a in angs]
                for k in range(n_ring_seg):
                    kn = (k + 1) % n_ring_seg
                    bm.faces.new([vo0[k], vo0[kn], vo1[kn], vo1[k]])
                    bm.faces.new([vi1[k], vi1[kn], vi0[kn], vi0[k]])
                    bm.faces.new([vo1[k], vo1[kn], vi1[kn], vi1[k]])
                    bm.faces.new([vi0[k], vi0[kn], vo0[kn], vo0[k]])

        # 8 nan hoa hướng tâm nổi bật ở cả 2 bên má bánh xe nước
        for isp in range(8):
            ang = 2.0 * math.pi * isp / 8.0
            for side_s in (-1.0, 1.0):
                b_sp = bmesh.new()
                bmesh.ops.create_cube(b_sp, size=1.0)
                if ax_tag == "X":
                    bmesh.ops.scale(b_sp, vec=(0.14, 0.22, r_out - 0.35), verts=b_sp.verts)
                    bmesh.ops.rotate(b_sp, matrix=Matrix.Rotation(ang, 3, "X"), verts=b_sp.verts)
                    bmesh.ops.translate(
                        b_sp,
                        vec=(wx + side_s * half_w, wy - 0.5 * (r_out - 0.2) * math.sin(ang), wz + 0.5 * (r_out - 0.2) * math.cos(ang)),
                        verts=b_sp.verts,
                    )
                else:
                    bmesh.ops.scale(b_sp, vec=(0.22, 0.14, r_out - 0.35), verts=b_sp.verts)
                    bmesh.ops.rotate(b_sp, matrix=Matrix.Rotation(ang, 3, "Y"), verts=b_sp.verts)
                    bmesh.ops.translate(
                        b_sp,
                        vec=(wx + 0.5 * (r_out - 0.2) * math.sin(ang), wy + side_s * half_w, wz + 0.5 * (r_out - 0.2) * math.cos(ang)),
                        verts=b_sp.verts,
                    )
                vmap = [bm.verts.new(v.co) for v in b_sp.verts]
                for f in b_sp.faces:
                    bm.faces.new([vmap[v.index] for v in f.verts])
                b_sp.free()

        # 20 cánh gầu nước đồng bản rộng quanh chu vi `Ø 5,20 m`
        r_mid = 0.5 * (r_in + r_out)
        for ip in range(n_pad):
            ang = 2.0 * math.pi * ip / n_pad
            b2 = bmesh.new()
            bmesh.ops.create_cube(b2, size=1.0)
            if ax_tag == "X":
                bmesh.ops.scale(b2, vec=(half_w * 2.0, 0.12, r_out - r_in), verts=b2.verts)
                bmesh.ops.rotate(b2, matrix=Matrix.Rotation(ang + 0.22, 3, "X"), verts=b2.verts)
                bmesh.ops.translate(b2, vec=(wx, wy - r_mid * math.sin(ang), wz + r_mid * math.cos(ang)), verts=b2.verts)
            else:
                bmesh.ops.scale(b2, vec=(0.12, half_w * 2.0, r_out - r_in), verts=b2.verts)
                bmesh.ops.rotate(b2, matrix=Matrix.Rotation(ang + 0.22, 3, "Y"), verts=b2.verts)
                bmesh.ops.translate(b2, vec=(wx + r_mid * math.sin(ang), wy, wz + r_mid * math.cos(ang)), verts=b2.verts)
            vmap = [bm.verts.new(v.co) for v in b2.verts]
            for f in b2.faces:
                bm.faces.new([vmap[v.index] for v in f.verts])
            b2.free()

        sp._link(ctx, bm, f"CW_{wid}_paddles", mat_b, w_emp, uv_scale=0.4)
        out[wid] = w_emp

        # Máng đồng hứng thác đặt phía trên-sau bánh xe nước + 2 trụ đỡ thép bạc bên hông bánh
        if ax_tag == "X":
            sp.box(ctx, f"CW_{wid}_brass_chute", (1.65, 2.6, 0.58), (wx - 0.55, wy + 0.85, wz + 2.55), mat_b, chute_grp, bevel=0.05)
            sp.box(ctx, f"CW_{wid}_bearing_post", (0.42, 0.55, 3.1), (wx + half_w + 0.32, wy, 3.55), ctx.mats["steel_bright_beam"], chute_grp, bevel=0.04)
        else:
            sp.box(ctx, f"CW_{wid}_brass_chute", (2.6, 1.65, 0.58), (wx, wy + 0.85, wz + 2.55), mat_b, chute_grp, bevel=0.05)
            sp.box(ctx, f"CW_{wid}_bearing_post", (0.55, 0.42, 3.1), (wx, wy - half_w - 0.32, 3.55), ctx.mats["steel_bright_beam"], chute_grp, bevel=0.04)

    return out


def _build_pendulum_and_trireme_oars(ctx: sp.Ctx, root: bpy.types.Object) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    """Con lắc đồng trung tâm (SỬA ĐÚNG TÂM XOAY z = +7,8 m, 0 vật thể bay lơ lửng!) + 2 hàng mái chèo Trireme ±12°."""
    mat_b = ctx.mats["cw_warm_brass"]
    pend = sp.group(ctx, "CW_pendulum", root)
    sp.box(ctx, "CW_pendulum_rod", (0.18, 0.18, 4.2), (0.0, -3.0, 9.9), ctx.mats["steel_bright_beam"], pend, bevel=0.02)
    sp.prism(ctx, "CW_pendulum_bob", 24, 0.92, 7.55, 8.05, mat_b, pend, loc_xy=(0.0, -3.0), bevel=0.05)
    # Xoay bánh lắc quanh ĐÚNG tâm (0.0, -3.0, 7.80): T(+p) @ R_x(pi/2) @ T(-p) để bánh nằm đúng z = 6.88..8.72 m!
    pend_bob = bpy.data.objects["CW_pendulum_bob"]
    pend_bob.data.transform(
        Matrix.Translation((0.0, -3.0, 7.80))
        @ Matrix.Rotation(0.5 * math.pi, 4, "X")
        @ Matrix.Translation((0.0, 3.0, -7.80))
    )
    pend_bob.data.update()

    # Hai giàn mái chèo mạn thuyền Trireme đồng bộ toạ độ `ship_loc = (10.4, -12.6, 1.95)`
    ship_cx, ship_cy, pivot_z = 10.4, -12.6, 2.75
    ship_yaw = sp.outward_yaw_from_origin(ship_cx, ship_cy)
    rot_yaw = Matrix.Rotation(ship_yaw, 4, "Z")

    port_grp = sp.group(ctx, "CW_trireme_oars_port", root)
    stbd_grp = sp.group(ctx, "CW_trireme_oars_starboard", root)

    for side_sgn, oar_grp, tag in ((-1.0, stbd_grp, "starboard"), (1.0, port_grp, "port")):
        bm = bmesh.new()
        for k in range(9):
            lx = -3.8 + k * 0.95
            b2 = bmesh.new()
            bmesh.ops.create_cube(b2, size=1.0)
            bmesh.ops.scale(b2, vec=(0.13, 3.20, 0.10), verts=b2.verts)
            bmesh.ops.bevel(b2, geom=b2.edges[:], offset=0.02, segments=1, affect="EDGES")
            b2.transform(Euler((side_sgn * -0.34, 0.0, 0.0), "XYZ").to_matrix().to_4x4())
            bmesh.ops.translate(b2, vec=(lx, side_sgn * 2.15, -0.32), verts=b2.verts)
            b2.transform(Matrix.Translation((ship_cx, ship_cy, pivot_z)) @ rot_yaw)
            vmap = [bm.verts.new(v.co) for v in b2.verts]
            for f in b2.faces:
                bm.faces.new([vmap[v.index] for v in f.verts])
            b2.free()
        sp._link(ctx, bm, f"CW_trireme_oar_bank_{tag}", mat_b, oar_grp, uv_scale=0.45)

    return pend, port_grp, stbd_grp


def build(scene: bpy.types.Scene, root: bpy.types.Object, mech, raw: dict) -> dict[str, bpy.types.Object]:
    mats = sp.build_materials()
    _build_clockwork_extra_materials(mats)
    _upgrade_gear_and_shaft_materials(scene, mats, mech)
    ctx = sp.Ctx(scene, mats)

    # 1) Bệ thép bậc chữ thập gọn + 2 khay kính ngọc lam + 2 hệ dải sóng vàng động
    wave_l, wave_r = _build_stepped_chassis_and_basins(ctx, root)

    # 2) Núi vách thép bạc đa diện + mỏm giàn chéo X đỡ Cây ô liu + giàn khung phải + thanh răng thang vàng
    _build_steel_cliff_and_trusses(ctx, root)

    # 3) Giàn cắt kéo thép bạc chữ X + Sàn nâng Exedra (đứng chuẩn z=18 m ở nhịp 0..4, nâng +2,0 m lên z=20 m ở nhịp 4..16)
    arm_pos, arm_neg = _build_scissor_lift(ctx, root)
    exedra_plat = sp.group(ctx, "CW_exedra_platform", root)
    sp.build_exedra_and_fountain(ctx, exedra_plat, clockwork_mode=True)

    # 4) Kiến trúc kim khí đồng thau – thép bạc phay đúng 1:1 `clockwork_hero.jpg`
    sp.build_left_rotunda(ctx, root, clockwork_mode=True)
    sp.build_stairs_braziers_and_olive(ctx, root, clockwork_mode=True)
    sp.build_grand_temple(ctx, root, clockwork_mode=True)
    sp.build_waterfalls_and_trireme(ctx, root, clockwork_mode=True)

    # 5) 4 đại bánh xe nước Ø 5,2 m + máng đồng + con lắc + 2 hàng mái chèo Trireme
    ww_objs = _build_waterwheel_shrouds_and_chutes(ctx, root)
    pend, oars_port, oars_stbd = _build_pendulum_and_trireme_oars(ctx, root)

    return {
        "pendulum": pend,
        "exedra_platform": exedra_plat,
        "scissor_arm_pos": arm_pos,
        "scissor_arm_neg": arm_neg,
        "waterwheel_1": ww_objs["waterwheel_1"],
        "waterwheel_2": ww_objs["waterwheel_2"],
        "waterwheel_3": ww_objs["waterwheel_3"],
        "waterwheel_4": ww_objs["waterwheel_4"],
        "trireme_oars_port": oars_port,
        "trireme_oars_starboard": oars_stbd,
        "gold_wave_left": wave_l,
        "gold_wave_right": wave_r,
    }
