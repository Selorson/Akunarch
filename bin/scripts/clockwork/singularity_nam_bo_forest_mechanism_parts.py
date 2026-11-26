"""
Bộ phận riêng của Đại Thụ Dầu Rái, Lòng Hang Vách Đá & Suối 7 Phiến Đá Sừng Nam Bộ
(E2 `singularity-nam-bo-forest`) BẢN CƠ KHÍ v2 — động cơ chung `assemble_mechanism_glb.py` tự gọi `build(scene, root, mech, raw)`.

Đối chiếu 1:1 với `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e2_nambo_wild_cavern_clockwork_hero.jpg`
và phản hồi CMP v1 (#53 Mục 2):
  - Mở rộng cửa hang trung tâm (`13,8 m × 9,2 m`) không bị vách phải che; lòng hang đồng ấm bắt sáng lộ trọn 6 mũi khoan xoắn
    đồng vàng lớn (`CW_drill_bit_0..5`, Ø 1,16 m, dài 3,1–4,3 m), 2 cột đồng chạm (`CW_cave_pillars`) và 2 đại bánh răng đứng
    hướng mặt tiền (`CW_g_cv1`, `CW_g_cv2`, 40T, Ø 2,6 m).
  - Nâng sáng vật liệu giáp vách núi thép-đồng vát cạnh tán đinh (`gunmetal_plate` & `bronze_armor_alt`), khung thép đáy (`steel_frame`),
    gán đồng vàng sáng (`metallic = 0.76`) cho toàn bộ 49 bánh răng `CW_g_*`.
  - Đưa đại bánh răng vách trái `CW_g_cliff` (80T, Ø 6,0 m) ra mặt vách trước-trái `(-13,20, -13,75, +8,20)` kèm vành khung đồng
    bán nguyệt tán đinh `CW_cliff_wheel_frame` lộ rõ 100% trước camera.
  - Tự đo bán kính vỏ thật của mesh TRELLIS `SNBF_dau_rai_tree` theo từng tầng cao để 7 vòng đai đồng tán đinh & 6 ốp rễ bạnh
    (`CW_tree_metal_bands`) ôm sát ngoài vỏ cây không bị chìm khuất; mở rộng & đẩy sát ra mặt tiền 2 khoang bánh răng + ống đồng đỏ ở đế.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import singularity_nam_bo_forest_parts as snbf  # noqa: E402

MM = 0.001

DROP = ("SNBF_soil_cutaway", "SNBF_stalactites")

# Chiều dài 6 mũi khoan xoắn đồng vàng lớn trên trần hang (m)
DRILL_LENGTHS_M = (3.45, 3.15, 3.30, 3.55, 4.30, 3.65)


def materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    gunmetal_plate = ph(
        "SNBF_cw_gunmetal_plate",
        "metal_plate_02",
        base_override_linear=(0.38, 0.33, 0.26),
        metallic=0.72,
        rough_scale=0.44,
        contrast=1.32,
        ao_strength=0.52,
    )
    bronze_armor_alt = ph(
        "SNBF_cw_bronze_armor",
        "metal_plate_02",
        base_override_linear=(0.48, 0.36, 0.20),
        metallic=0.74,
        rough_scale=0.42,
        contrast=1.28,
        ao_strength=0.50,
    )
    steel_frame = ph(
        "SNBF_cw_steel_frame",
        "metal_plate_02",
        base_override_linear=(0.30, 0.29, 0.27),
        metallic=0.72,
        rough_scale=0.45,
        contrast=1.28,
    )
    brass_bright = ph(
        "SNBF_cw_brass_bright",
        "metal_plate_02",
        base_override_linear=(0.80, 0.58, 0.22),
        metallic=0.76,
        rough_scale=0.36,
        contrast=1.22,
        ao_strength=0.48,
    )
    copper_pipe = ph(
        "SNBF_cw_copper_pipe",
        "metal_plate_02",
        base_override_linear=(0.78, 0.42, 0.22),
        metallic=0.78,
        rough_scale=0.34,
        contrast=1.22,
    )
    bronze_bark = ph(
        "SNBF_cw_bronze_bark",
        "rusty_metal_04",
        base_override_linear=(0.38, 0.27, 0.15),
        metallic=0.70,
        rough_scale=0.52,
        contrast=1.35,
    )
    dark_horn_metal = ph(
        "SNBF_cw_horn_metal",
        "metal_plate_02",
        base_override_linear=(0.14, 0.15, 0.17),
        metallic=0.76,
        rough_scale=0.38,
        contrast=1.30,
    )
    cave_warm_brass = ph(
        "SNBF_cw_cave_warm",
        "large_sandstone_blocks_01",
        base_override_linear=(0.68, 0.48, 0.25),
        metallic=0.36,
        rough_scale=0.52,
        contrast=1.22,
    )
    if cave_warm_brass.use_nodes:
        for nd in cave_warm_brass.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                nd.inputs["Emission Color"].default_value = (0.76, 0.54, 0.24, 1.0)
                nd.inputs["Emission Strength"].default_value = 0.20

    base_mats = snbf.build_materials()
    base_mats.update({
        "karst_rock": gunmetal_plate,
        "karst_moss": bronze_armor_alt,
        "cave_warm_stone": cave_warm_brass,
        "cave_floor_stone": cave_warm_brass,
        "dau_rai_bark": bronze_bark,
        "horn_basalt": dark_horn_metal,
        "steel_frame": steel_frame,
        "brass_bright": brass_bright,
        "copper_pipe": copper_pipe,
        "gunmetal_plate": gunmetal_plate,
        "bronze_armor_alt": bronze_armor_alt,
        "horn_metal": dark_horn_metal,
    })
    return base_mats


def _drop(name: str):
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise KeyError(f"Không tìm thấy '{name}' để bỏ trong bản cơ khí.")
    for ch in list(ob.children_recursive):
        if ch.name in bpy.data.objects:
            bpy.data.objects.remove(ch, do_unlink=True)
    if ob.name in bpy.data.objects:
        bpy.data.objects.remove(ob, do_unlink=True)


def _mm(v) -> Vector:
    return Vector(v) * MM


def build_rivets(ctx: snbf.Ctx, name: str, points: list[tuple[float, float, float]], parent, r: float = 0.065):
    bm = bmesh.new()
    for p in points:
        res = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=4, radius=r)
        bmesh.ops.translate(bm, vec=Vector(p), verts=res["verts"])
    return snbf._finish(ctx, bm, name, "brass_bright", parent, uv_scale=1.8, smooth=True)


def build_base_steel_frame_and_pipes(ctx: snbf.Ctx, parent) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Hộp khung thép-đồng tán đinh 44×34×4 m mở rộng 2 mặt tiền cảnh lộ rõ đoàn bánh răng đồng sáng + ống đồng đỏ."""
    frame_grp = snbf.group(ctx, "CW_base_steel_frame", parent)
    hx, hy = snbf.HALF_X, snbf.HALF_Y
    zb, zt = snbf.Z_BASE_BOT, -0.06

    # Mặt sàn thép đáy tại z = -4.0 m & 2 vách hậu kín (x = -22 và y = +17)
    snbf.box(ctx, "CW_base_floor_plate", (0.0, 0.0, zb + 0.14), (2.0 * hx, 2.0 * hy, 0.28), "steel_frame", frame_grp, bevel=0.02)
    snbf.box(ctx, "CW_base_back_wall_L", (-hx + 0.18, 0.0, -2.0), (0.36, 2.0 * hy, 3.95), "steel_frame", frame_grp, bevel=0.02)
    snbf.box(ctx, "CW_base_back_wall_R", (0.0, hy - 0.18, -2.0), (2.0 * hx, 0.36, 3.95), "steel_frame", frame_grp, bevel=0.02)

    # Vách lót sau khoang bánh răng trái & phải (lùi vào sau trục y=-16.78 / x=+21.78 để tôn nổi bật bánh đồng vàng sáng!)
    snbf.box(ctx, "CW_bay_backdrop_L", (-11.5, -15.20, -2.05), (20.8, 0.24, 3.70), "steel_frame", frame_grp, bevel=0.02)
    snbf.box(ctx, "CW_bay_backdrop_R", (20.40, 3.8, -2.05), (0.24, 25.6, 3.70), "steel_frame", frame_grp, bevel=0.02)

    # Dầm ngang trên & dưới viền đồng vàng sáng ở 2 mặt cắt tiền cảnh (y = -17.0 m và x = +22.0 m)
    snbf.box(ctx, "CW_beam_FL_bot", (0.0, -hy + 0.16, zb + 0.20), (2.0 * hx + 0.12, 0.36, 0.36), "brass_bright", frame_grp, bevel=0.02)
    snbf.box(ctx, "CW_beam_FL_top_soil", (-12.4, -hy + 0.16, zt - 0.16), (19.2, 0.38, 0.34), "brass_bright", frame_grp, bevel=0.02)
    snbf.box(ctx, "CW_beam_FL_stream_lip", (9.6, -hy + 0.16, -1.42), (24.8, 0.36, 0.28), "brass_bright", frame_grp, bevel=0.02)

    snbf.box(ctx, "CW_beam_FR_bot", (hx - 0.16, 0.0, zb + 0.20), (0.36, 2.0 * hy + 0.12, 0.36), "brass_bright", frame_grp, bevel=0.02)
    snbf.box(ctx, "CW_beam_FR_top_soil", (hx - 0.16, 4.2, zt - 0.16), (0.38, 25.6, 0.34), "brass_bright", frame_grp, bevel=0.02)
    snbf.box(ctx, "CW_beam_FR_stream_lip", (hx - 0.16, -12.8, -1.42), (0.36, 8.4, 0.28), "brass_bright", frame_grp, bevel=0.02)

    # Các trụ đứng chia ô rộng thoáng (KHÔNG đặt trụ che trước g_a1..3 tại x=-16.14..-11.70 hay g_b1..3 tại y=+2.1..+5.73!)
    fl_posts_x = (-21.8, -20.6, -9.6, -3.0, 4.8, 13.4, 21.8)
    for idx, px in enumerate(fl_posts_x):
        z_top_post = -1.30 if px > -2.5 else zt
        h_post = z_top_post - zb
        snbf.box(ctx, f"CW_post_FL_{idx}", (px, -hy + 0.16, zb + 0.5 * h_post), (0.38, 0.38, h_post), "steel_frame", frame_grp, bevel=0.02)
        snbf.box(ctx, f"CW_gusset_FL_{idx}", (px, -hy - 0.03, zb + 0.46), (0.58, 0.10, 0.46), "brass_bright", frame_grp, bevel=0.015)

    fr_posts_y = (-16.8, -8.6, -0.2, 8.2, 13.0, 16.8)
    for idx, py in enumerate(fr_posts_y):
        z_top_post = -1.30 if py < -8.8 else zt
        h_post = z_top_post - zb
        snbf.box(ctx, f"CW_post_FR_{idx}", (hx - 0.16, py, zb + 0.5 * h_post), (0.38, 0.38, h_post), "steel_frame", frame_grp, bevel=0.02)
        snbf.box(ctx, f"CW_gusset_FR_{idx}", (hx + 0.03, py, zb + 0.46), (0.10, 0.58, 0.46), "brass_bright", frame_grp, bevel=0.015)

    # Hệ ống đồng đỏ lớn sáng rực chạy nổi ngay mặt ngoài khung đáy (r = 0.23 m + r = 0.16 m)
    pipes_grp = snbf.group(ctx, "CW_copper_pipes", parent)
    bm_p = bmesh.new()
    pipe_main_pts = [
        Vector((-21.3, -16.92, -3.38)),
        Vector((-8.4, -16.92, -3.38)),
        Vector((-5.6, -16.92, -2.52)),
        Vector((-2.8, -16.92, -3.38)),
        Vector((21.0, -16.92, -3.38)),
        Vector((21.92, -16.0, -3.38)),
        Vector((21.92, -7.4, -3.38)),
        Vector((21.92, -4.8, -2.52)),
        Vector((21.92, 16.2, -3.38)),
    ]
    snbf._add_tapered_tube(bm_p, pipe_main_pts, [0.23] * len(pipe_main_pts), sides=14)

    snbf._add_tapered_tube(
        bm_p,
        [Vector((-21.2, -16.88, -0.78)), Vector((-4.0, -16.88, -0.78)), Vector((-2.6, -16.88, -2.15))],
        [0.16, 0.16, 0.16],
        sides=12,
    )
    snbf._add_tapered_tube(
        bm_p,
        [Vector((21.88, -7.8, -2.15)), Vector((21.88, -6.2, -0.78)), Vector((21.88, 16.0, -0.78))],
        [0.16, 0.16, 0.16],
        sides=12,
    )
    snbf._finish(ctx, bm_p, "CW_copper_manifold", "copper_pipe", pipes_grp, uv_scale=0.45, smooth=True)

    for fl_i, fx in enumerate((-18.5, -13.0, -7.5, 2.0, 10.0, 17.5)):
        fl = snbf.prism(ctx, f"CW_pipe_flange_L_{fl_i}", 14, 0.34, -0.08, 0.08, "brass_bright", pipes_grp, bevel=0.015)
        fl.location = (fx, -16.92, -3.38)
        fl.rotation_euler = (0.0, math.pi * 0.5, 0.0)
    for fr_i, fy in enumerate((-12.0, -2.0, 4.0, 10.5, 15.0)):
        fl = snbf.prism(ctx, f"CW_pipe_flange_R_{fr_i}", 14, 0.34, -0.08, 0.08, "brass_bright", pipes_grp, bevel=0.015)
        fl.location = (21.92, fy, -3.38)
        fl.rotation_euler = (math.pi * 0.5, 0.0, 0.0)

    return frame_grp, pipes_grp


def _measure_tree_section(tree_obj: bpy.types.Object, z_world: float, z_tol: float = 0.55) -> tuple[float, float, float]:
    """Đo tâm (cx, cy) và bán kính ngoài của thân cây Dầu Rái (kể cả mesh TRELLIS) tại cao độ `z_world`."""
    bpy.context.view_layer.update()
    mw = tree_obj.matrix_world
    meshes = [tree_obj] if tree_obj.type == "MESH" else [c for c in tree_obj.children_recursive if c.type == "MESH"]
    pts_xy: list[tuple[float, float]] = []
    tx0, ty0, _ = snbf.TREE_POS
    for m_ob in meshes:
        mm = m_ob.matrix_world if m_ob is not tree_obj else mw
        for v in m_ob.data.vertices:
            wp = mm @ v.co
            if abs(wp.z - z_world) <= z_tol and math.hypot(wp.x - tx0, wp.y - ty0) <= 4.6:
                pts_xy.append((wp.x, wp.y))
    if not pts_xy:
        return tx0, ty0, 1.35
    cx = 0.5 * (min(p[0] for p in pts_xy) + max(p[0] for p in pts_xy))
    cy = 0.5 * (min(p[1] for p in pts_xy) + max(p[1] for p in pts_xy))
    # Dùng phân vị 92% để ôm khít quanh thân chính mà không bị 1 nhánh cành phụ kéo rộng quá mức
    dists = sorted(math.hypot(px - cx, py - cy) for px, py in pts_xy)
    r_trunk = dists[min(len(dists) - 1, int(len(dists) * 0.92))]
    return cx, cy, max(0.85, min(3.20, r_trunk))


def build_tree_metal_bands_and_cliff_details(ctx: snbf.Ctx, parent) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Đai đồng vàng tán đinh ôm nổi ngoài vỏ thật `SNBF_dau_rai_tree` (`CW_tree_metal_bands`) + vành đại bánh răng vách trái (`CW_cliff_wheel_frame`)."""
    tx, ty, _ = snbf.TREE_POS
    tree_ob = bpy.data.objects["SNBF_dau_rai_tree"]
    bands_grp = snbf.group(ctx, "CW_tree_metal_bands", parent)
    rivet_pts: list[tuple[float, float, float]] = []

    # 7 vòng đai đồng vàng dày tán đinh đo trực tiếp theo bán kính thân cây tại từng cao độ (1.8 m -> 14.0 m)
    band_heights = (1.8, 3.5, 5.4, 7.4, 9.5, 11.7, 13.8)
    measured_sections: list[tuple[float, float, float, float]] = []
    for b_idx, bz in enumerate(band_heights):
        cx, cy, r_tr = _measure_tree_section(tree_ob, bz)
        bh = 0.42 - 0.015 * b_idx
        r_out = r_tr + 0.18
        r_in = max(0.35, r_tr - 0.14)
        ring = snbf.prism(
            ctx, f"CW_trunk_collar_{b_idx}", 20, r_out, bz - bh * 0.5, bz + bh * 0.5,
            "brass_bright", bands_grp, r_in=r_in, bevel=0.025,
        )
        ring.location = (cx, cy, 0.0)
        measured_sections.append((cx, cy, bz, r_out))
        for r_k in range(10):
            ang = 2.0 * math.pi * r_k / 10.0 + 0.18 * b_idx
            rivet_pts.append((cx + (r_out + 0.04) * math.cos(ang), cy + (r_out + 0.04) * math.sin(ang), bz))

    # 6 thanh nẹp đồng đỏ chạy dọc nối các đai quanh thân cây & 6 tấm giáp đồng vàng bọc sống rễ bạnh
    _, _, r_mid = _measure_tree_section(tree_ob, 7.6)
    for s_k in range(6):
        ang = 2.0 * math.pi * s_k / 6.0 + 0.35
        ca, sa = math.cos(ang), math.sin(ang)
        snbf.box(
            ctx, f"CW_trunk_vertical_strap_{s_k}",
            (tx + (r_mid + 0.10) * ca, ty + (r_mid + 0.10) * sa, 7.8),
            (0.20, 0.20, 12.4), "copper_pipe", bands_grp, bevel=0.02,
        )
        snbf.box(
            ctx, f"CW_buttress_armor_{s_k}",
            (tx + 3.25 * ca, ty + 3.25 * sa, 1.35),
            (0.38, 3.20, 0.32), "brass_bright", bands_grp,
            rot=(math.radians(30.0) * sa, -math.radians(30.0) * ca, ang + math.pi * 0.5),
            bevel=0.025,
        )

    build_rivets(ctx, "CW_trunk_rivets", rivet_pts, bands_grp, r=0.075)

    # Vành khung đồng bán nguyệt + tấm nền hốc tối tôn trọn đại bánh răng g_cliff 80T (Ø 6,0 m) tại (-13.20, -13.75, +8.20)
    cw_frame = snbf.group(ctx, "CW_cliff_wheel_frame", parent)
    wx, wy, wz = -13.20, -13.75, 8.20
    back_disc = snbf.prism(ctx, "CW_cliff_wheel_backplate", 36, 3.22, -0.10, 0.10, "steel_frame", cw_frame, bevel=0.02)
    back_disc.location = (wx, wy + 0.28, wz)
    back_disc.rotation_euler = (math.pi * 0.5, 0.0, 0.0)

    bezel = snbf.prism(ctx, "CW_cliff_wheel_bezel", 36, 3.48, -0.26, 0.26, "brass_bright", cw_frame, r_in=3.06, bevel=0.025)
    bezel.location = (wx, wy, wz)
    bezel.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    snbf.box(ctx, "CW_cliff_wheel_bearing", (wx, wy - 0.24, wz), (0.98, 0.46, 0.98), "copper_pipe", cw_frame, bevel=0.03)

    # Đai nẹp đồng vàng tán đinh viền rộng quanh vòm hang mới (rộng 13,8 m × cao 9,2 m) & đinh tán vách giáp
    cliff_rivets: list[tuple[float, float, float]] = []
    for a_i in range(11):
        ang = math.pi * (0.06 + 0.88 * a_i / 10.0)
        ax = snbf.CAVE_CENTER_X + 7.55 * math.cos(ang)
        az = 1.1 + 8.95 * math.sin(ang)
        snbf.box(
            ctx, f"CW_arch_rivet_plate_{a_i}",
            (ax, snbf.CAVE_MOUTH_Y - 0.30, az),
            (1.15, 0.28, 0.42), "brass_bright", cw_frame,
            rot=(0.0, -(ang - math.pi * 0.5), 0.0), bevel=0.02,
        )
        cliff_rivets.append((ax, snbf.CAVE_MOUTH_Y - 0.46, az))

    for r_ang_i in range(16):
        ra = 2.0 * math.pi * r_ang_i / 16.0
        cliff_rivets.append((wx + 3.26 * math.cos(ra), wy - 0.28, wz + 3.26 * math.sin(ra)))
    build_rivets(ctx, "CW_cliff_rivets", cliff_rivets, cw_frame, r=0.08)

    return bands_grp, cw_frame


def build_cave_pillars_and_drills(
    ctx: snbf.Ctx,
    parent,
    raw: dict,
) -> tuple[bpy.types.Object, bpy.types.Object, dict[str, bpy.types.Object]]:
    """
    2 cột đồng chạm lớn trong lòng hang (`CW_cave_pillars`), 6 mũi khoan nhũ đá xoắn đồng vàng lớn quay đồng bộ
    (`CW_drill_bit_0..5`) và 8 nón đồng tĩnh trên trần hang (`CW_static_stalactites`).
    """
    pil_grp = snbf.group(ctx, "CW_cave_pillars", parent)
    for tag, px, py in (("L", 0.55, 3.10), ("R", 9.85, 3.10)):
        snbf.prism(ctx, f"CW_cave_pillar_{tag}_base", 8, 0.82, 1.55, 2.35, "brass_bright", pil_grp, bevel=0.03).location = (px, py, 0.0)
        snbf.prism(ctx, f"CW_cave_pillar_{tag}_shaft", 12, 0.54, 2.35, 7.65, "copper_pipe", pil_grp, bevel=0.02).location = (px, py, 0.0)
        for ring_i, rz in enumerate((3.2, 4.35, 5.6, 6.8)):
            snbf.prism(ctx, f"CW_cave_pillar_{tag}_band_{ring_i}", 12, 0.68, rz - 0.12, rz + 0.12, "brass_bright", pil_grp, bevel=0.02).location = (px, py, 0.0)
        snbf.prism(ctx, f"CW_cave_pillar_{tag}_cap", 8, 0.88, 7.65, 8.45, "brass_bright", pil_grp, bevel=0.03).location = (px, py, 0.0)

    # 6 Mũi khoan nhũ đá xoắn đồng vàng lớn (`CW_drill_bit_0..5`, Ø 1,16 m, dài 3,15–4,30 m) gắn đúng tâm `s_drill1..6`
    drill_parts: dict[str, bpy.types.Object] = {}
    shaft_map = {s["id"]: s for s in raw["shafts"]}
    for d_idx in range(6):
        sh_info = shaft_map[f"s_drill{d_idx + 1}"]
        sx = sh_info["origin"][0] * MM
        sy = sh_info["origin"][1] * MM
        sz_top = 7.75
        d_len = DRILL_LENGTHS_M[d_idx]

        d_grp = snbf.group(ctx, f"CW_drill_bit_{d_idx}", parent)
        d_grp.rotation_mode = "QUATERNION"

        collar = snbf.prism(ctx, f"CW_drill_collar_{d_idx}", 16, 0.64, sz_top - 0.22, sz_top + 0.06, "copper_pipe", d_grp, bevel=0.02)
        collar.location = (sx, sy, 0.0)

        bm_d = bmesh.new()
        n_steps = 48
        n_sec = 16
        turns = 6.0
        rings = []
        for iz in range(n_steps + 1):
            fz = iz / n_steps
            zz = (sz_top - 0.18) - fz * d_len
            base_r = max(0.035, 0.58 * ((1.0 - fz) ** 0.78))
            ring = []
            for ia in range(n_sec):
                ang = 2.0 * math.pi * ia / n_sec
                helical_wave = math.cos(2.0 * (ang - turns * 2.0 * math.pi * fz))
                flute_scale = 0.68 + 0.34 * max(0.0, helical_wave)
                rr = base_r * flute_scale
                ring.append(bm_d.verts.new((sx + rr * math.cos(ang), sy + rr * math.sin(ang), zz)))
            rings.append(ring)

        vt = bm_d.verts.new((sx, sy, sz_top - 0.10))
        vb = bm_d.verts.new((sx, sy, sz_top - 0.18 - d_len - 0.08))
        for ia in range(n_sec):
            ian = (ia + 1) % n_sec
            bm_d.faces.new([vt, rings[0][ian], rings[0][ia]])
            for iz in range(n_steps):
                bm_d.faces.new([rings[iz][ia], rings[iz][ian], rings[iz + 1][ian], rings[iz + 1][ia]])
            bm_d.faces.new([rings[n_steps][ia], rings[n_steps][ian], vb])

        snbf._finish(ctx, bm_d, f"CW_drill_cone_mesh_{d_idx}", "brass_bright", d_grp, uv_scale=0.55, smooth=False)
        drill_parts[f"drill_bit_{d_idx}"] = d_grp

    # 8 Nón nhũ đá đồng xếp bậc tĩnh xen kẽ trên trần hang (`CW_static_stalactites`)
    static_grp = snbf.group(ctx, "CW_static_stalactites", parent)
    for s_idx, (cx, cy, cz_top, clen, cr) in enumerate(snbf.STALACTITES_SPEC[6:]):
        n_tiers = 5
        for t_i in range(n_tiers):
            f0 = t_i / n_tiers
            f1 = (t_i + 1) / n_tiers
            r_b = max(0.04, cr * (1.0 - f1))
            r_t = max(0.06, cr * (1.0 - f0) * 1.12)
            seg = snbf.prism(
                ctx, f"CW_static_cone_{s_idx}_{t_i}", 10, r_b,
                cz_top - f1 * clen, cz_top - f0 * clen,
                "copper_pipe" if t_i % 2 else "brass_bright",
                static_grp, r_top=r_t, bevel=0.01,
            )
            seg.location = (cx, cy, 0.0)

    return pil_grp, static_grp, drill_parts


def build_pendulum_and_movement_frame(ctx: snbf.Ctx, parent, raw: dict) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Con lắc đồng vàng trong ô đầu khung đáy trước-trái (`CW_pendulum`) & gối đỡ trục chính (`CW_movement_frame`)."""
    p_mo = next(m for m in raw["motions"] if m["part"] == "pendulum")
    piv = _mm(p_mo["pivot_mm"])

    p_grp = snbf.group(ctx, "CW_pendulum", parent)
    p_grp.rotation_mode = "QUATERNION"
    rod_len = 2.35
    snbf.box(
        ctx, "CW_pend_rod",
        (piv.x, piv.y, piv.z - rod_len * 0.5),
        (0.08, 0.08, rod_len), "steel_frame", p_grp, bevel=0.01,
    )
    bob = snbf.prism(ctx, "CW_pend_bob", 24, 0.46, -0.09, 0.09, "brass_bright", p_grp, bevel=0.02)
    bob.location = (piv.x, piv.y, piv.z - rod_len)
    bob.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    snbf.box(
        ctx, "CW_pend_anchor",
        (piv.x, piv.y + 0.14, piv.z - 0.45),
        (0.68, 0.10, 0.16), "copper_pipe", p_grp, bevel=0.015,
    )

    mf = snbf.group(ctx, "CW_movement_frame", parent)
    for idx, bx in enumerate((-19.8, -16.14, -13.80, -11.70, -13.20, 5.20, 20.80)):
        snbf.box(
            ctx, f"CW_bearing_L_{idx}",
            (bx, -16.78 if idx < 4 else -15.60, -2.95),
            (0.32, 0.44, 2.05), "brass_bright", mf, bevel=0.02,
        )
    for idx, by in enumerate((-12.0, 2.10, 4.08, 5.73, 10.2)):
        snbf.box(
            ctx, f"CW_bearing_R_{idx}",
            (21.78 if 1 <= idx <= 3 else 20.95, by, -2.95),
            (0.44, 0.32, 2.05), "brass_bright", mf, bevel=0.02,
        )
    return p_grp, mf


def _upgrade_gear_brass_visibility(ctx: snbf.Ctx) -> None:
    """Chuyển toàn bộ bánh răng đồng `CW_g_*` sang vật liệu đồng vàng sáng ấm (`metallic = 0.76`) để bắt sáng rõ trong Cycles."""
    bright_brass = ctx.mats["brass_bright"]
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name.startswith("CW_g_"):
            for i, slot in enumerate(ob.data.materials):
                if slot is not None and slot.name == "CW_brass":
                    ob.data.materials[i] = bright_brass


def build(scene: bpy.types.Scene, root: bpy.types.Object, _mech, raw: dict) -> dict[str, bpy.types.Object]:
    ctx = snbf.Ctx(scene, materials(), parts_dirs=(snbf.CW_PARTS_DIR, snbf.REAL_PARTS_DIR))
    arch = snbf.group(ctx, "CW_architecture", root)

    snbf.build_cutaway_base_and_banks(ctx, arch)
    snbf.build_stream_waterfall_and_horn_stones(ctx, arch, horn_mat_override="horn_metal")
    snbf.build_karst_cliffs_and_cavern(ctx, arch, faceted_riveted=True)
    snbf.build_ancient_dau_rai_tree(ctx, arch)
    snbf.build_tropical_flora_canopy_and_vines(ctx, arch)

    for name in DROP:
        _drop(name)

    frame_grp, _ = build_base_steel_frame_and_pipes(ctx, root)
    _, cw_cliff_frame = build_tree_metal_bands_and_cliff_details(ctx, root)
    pil_grp, _, drill_parts = build_cave_pillars_and_drills(ctx, root, raw)
    pendulum, mf = build_pendulum_and_movement_frame(ctx, root, raw)
    _upgrade_gear_brass_visibility(ctx)

    out_parts: dict[str, bpy.types.Object] = {
        "pendulum": pendulum,
        "left_base_train": frame_grp,
        "right_base_train": mf,
        "left_cliff_wheel": cw_cliff_frame,
        "cave_wheels": pil_grp,
    }
    out_parts.update(drill_parts)
    return out_parts
