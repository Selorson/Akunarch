"""
Bộ phận cảnh quan & kiến trúc riêng cho BẢN CƠ KHÍ `singularity-grey-ash-buffer` (Wave 4 — E8-A, `project_id: 1932`).
Được `assemble_mechanism_glb.py` nạp tự động qua `build(scene, root, mech, raw) -> dict[part_id, Object]`.

Đối chiếu 1:1 `concept_house_e8_post_apoc_america_khu9_clockwork_hero.jpg` & góp ý CMP `#88`:
  - Khung bệ thép xám xanh sáng sắc cạnh (`base_override_linear = (0.38, 0.40, 0.45)`, `metallic = 0.56`) viền đồng thau dày,
    khoét sâu 3 khoang cơ khí mở toang (hậu cảnh tối sâu 3,8 m tạo tương phản chiều sâu):
      + Khoang trái `y = -35`: lộ trọn cặp đại bánh răng nan hoa đồng `CW_g_L1` (`96T`, `Ø 11,04 m`) & `CW_g_L2` (`80T`, `Ø 9,20 m`)
      + Khoang mũi trước `(+35, -35)`: lộ trọn chồng bánh nằm `CW_g_F1..F3` (`Ø 7,04–8,80 m`) + bánh đà ống chỉ đồng `CW_front_apex_flywheel` + 3 ống đồng đỏ uốn cong dày
      + Khoang phải `x = +35`: lộ trọn cặp đại bánh răng nan hoa đồng `CW_g_R1` (`96T`, `Ø 11,52 m`) & `CW_g_R2` (`80T`, `Ø 9,60 m`)
      + Ô cửa trước `x ≈ +2,4 m`: lộ con lắc đồng `CW_pendulum_bob` & khối tim `H`
  - Lòng sông tấm thép tán đinh (`CW_steel_river_channel`) & vách đá bậc thang kim loại đồng-thép chạy song song hai cầu `+Y`.
  - Giàn khung tháp đồng-thép dày sáng cho Tòa chọc trời trái (`CW_skyscraper_spire_frame`) lộ rõ `CW_g_tw1` (`Ø 3,94 m`) & `CW_g_tw2` (`Ø 2,95 m`).
  - Cụm bánh răng nan hoa đồng `CW_g_tb1` & `CW_g_tb2` (`Ø 4,08 m`) lộ ngay tâm hub 2 tua-bin gió, vành răng đồng `CW_radar_toothed_rim` hướng 3/4 về camera, và thanh răng `CW_r_train` dọc cầu cạn `+Y`.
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
import singularity_grey_ash_buffer_parts as gp  # noqa: E402


def _upgrade_clockwork_materials(scene: bpy.types.Scene, mats: dict) -> None:
    """Nâng sáng toàn bộ thép cơ khí, đồng vàng ấm & đồng đỏ để không có bất kỳ mảng đen chìm nào dưới đèn preview."""
    ph = kit.build_polyhaven_gltf_material
    mats["cw_steel_chassis"] = ph(
        "CW_GAB_steel_chassis", "metal_plate_02",
        base_override_linear=(0.38, 0.40, 0.45), metallic=0.56, rough_scale=0.48, rough_bias=0.06, contrast=1.18,
    )
    mats["cw_steel_dark"] = ph(
        "CW_GAB_steel_recess", "metal_plate_02",
        base_override_linear=(0.15, 0.17, 0.20), metallic=0.50, rough_scale=0.58, rough_bias=0.06, contrast=1.14,
    )
    mats["cw_facet_cliff"] = ph(
        "CW_GAB_facet_cliff", "metal_plate_02",
        base_override_linear=(0.45, 0.37, 0.27), metallic=0.56, rough_scale=0.46, rough_bias=0.06, contrast=1.22,
    )
    mats["cw_bright_brass"] = ph(
        "CW_GAB_bright_brass", "metal_plate_02",
        base_override_linear=(0.95, 0.73, 0.27), metallic=0.76, rough_scale=0.35, rough_bias=0.05, contrast=1.10,
    )
    mats["cw_warm_steel_gear"] = ph(
        "CW_GAB_warm_steel_gear", "metal_plate_02",
        base_override_linear=(0.72, 0.63, 0.42), metallic=0.72, rough_scale=0.38, rough_bias=0.06, contrast=1.12,
    )
    mats["cw_copper_pipe"] = ph(
        "CW_GAB_copper_pipe", "metal_plate_02",
        base_override_linear=(0.88, 0.42, 0.20), metallic=0.78, rough_scale=0.36, rough_bias=0.04, contrast=1.14,
    )

    # Đổi chất liệu công trình trên mặt đất sang tông thép xanh - đồng vàng sáng đúng `clockwork_hero.jpg`
    mats["bunker_concrete"] = ph(
        "CW_GAB_bunker_metal", "metal_plate_02",
        base_override_linear=(0.44, 0.41, 0.37), metallic=0.52, rough_scale=0.48, rough_bias=0.06, contrast=1.20,
    )
    mats["concrete_dark"] = ph(
        "CW_GAB_dark_bronze", "metal_plate_02",
        base_override_linear=(0.30, 0.28, 0.25), metallic=0.56, rough_scale=0.50, rough_bias=0.06, contrast=1.18,
    )
    mats["armor_plate"] = ph(
        "CW_GAB_core_blued_steel", "metal_plate_02",
        base_override_linear=(0.35, 0.42, 0.51), metallic=0.56, rough_scale=0.45, rough_bias=0.06, contrast=1.18,
    )
    mats["armor_rib"] = ph(
        "CW_GAB_rib_steel", "metal_plate_02",
        base_override_linear=(0.50, 0.53, 0.58), metallic=0.58, rough_scale=0.44, rough_bias=0.06, contrast=1.16,
    )
    mats["dome_glass"] = gp._build_observatory_glass_material(
        name="CW_GAB_dome_amber_glass", tint_rgb=(0.78, 0.62, 0.30), alpha=0.40,
    )
    mats["brass"] = mats["cw_bright_brass"]

    for ob in scene.objects:
        if ob.type != "MESH" or not ob.name.startswith("CW_"):
            continue
        if ob.name.startswith("CW_s_"):
            ob.data.materials.clear()
            ob.data.materials.append(mats["cw_warm_steel_gear"])
        elif ob.name.startswith("CW_g_"):
            ob.data.materials.clear()
            ob.data.materials.append(mats["cw_bright_brass"])


def _attach_spoked_brass_rim_overlay(
    ctx: gp.Ctx,
    gear_obj: bpy.types.Object,
    pitch_r_m: float,
    thick_m: float,
    spokes: int = 6,
) -> None:
    """Gắn vành nổi + nan hoa đồng dày trực tiếp vào không gian cục bộ của bánh răng trưng bày `CW_g_*`
    để bắt sáng cực rõ trong 3 khoang mặt cắt mà không làm lệch tâm quay hay phát sinh NLA track mới."""
    bm = bmesh.new()
    r_out = pitch_r_m * 0.90
    r_in = pitch_r_m * 0.72
    r_hub = max(0.32, pitch_r_m * 0.24)
    hz = thick_m * 0.62

    # Vành gờ kép mặt trước & mặt sau
    segs = 28
    for sgn in (-1.0, 1.0):
        z_a = sgn * (thick_m * 0.46)
        z_b = sgn * hz
        ring_in_a, ring_out_a, ring_in_b, ring_out_b = [], [], [], []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            ca, sa = math.cos(ang), math.sin(ang)
            ring_in_a.append(bm.verts.new((r_in * ca, r_in * sa, z_a)))
            ring_out_a.append(bm.verts.new((r_out * ca, r_out * sa, z_a)))
            ring_in_b.append(bm.verts.new((r_in * ca, r_in * sa, z_b)))
            ring_out_b.append(bm.verts.new((r_out * ca, r_out * sa, z_b)))
        for k in range(segs):
            kn = (k + 1) % segs
            if sgn > 0:
                bm.faces.new([ring_in_b[k], ring_out_b[k], ring_out_b[kn], ring_in_b[kn]])
                bm.faces.new([ring_out_a[k], ring_out_a[kn], ring_out_b[kn], ring_out_b[k]])
                bm.faces.new([ring_in_b[k], ring_in_b[kn], ring_in_a[kn], ring_in_a[k]])
            else:
                bm.faces.new([ring_in_b[kn], ring_out_b[kn], ring_out_b[k], ring_in_b[k]])
                bm.faces.new([ring_out_b[k], ring_out_b[kn], ring_out_a[kn], ring_out_a[k]])
                bm.faces.new([ring_in_a[k], ring_in_a[kn], ring_in_b[kn], ring_in_b[k]])

    # Nắp hub trung tâm dày
    hub_segs = 16
    hb_f = [bm.verts.new((r_hub * math.cos(2.0 * math.pi * k / hub_segs), r_hub * math.sin(2.0 * math.pi * k / hub_segs), hz * 1.15)) for k in range(hub_segs)]
    hb_b = [bm.verts.new((r_hub * math.cos(2.0 * math.pi * k / hub_segs), r_hub * math.sin(2.0 * math.pi * k / hub_segs), -hz * 1.15)) for k in range(hub_segs)]
    bm.faces.new(hb_f)
    bm.faces.new(list(reversed(hb_b)))
    for k in range(hub_segs):
        kn = (k + 1) % hub_segs
        bm.faces.new([hb_b[k], hb_b[kn], hb_f[kn], hb_f[k]])

    # Các nan hoa đồng bản rộng
    spoke_len = max(0.2, r_in - r_hub * 0.85)
    spoke_w = max(0.22, pitch_r_m * 0.10)
    for isp in range(spokes):
        ang = 2.0 * math.pi * isp / spokes
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=(spoke_len, spoke_w, hz * 1.65), verts=sub.verts)
        bmesh.ops.translate(sub, vec=(r_hub * 0.85 + spoke_len * 0.5, 0.0, 0.0), verts=sub.verts)
        bmesh.ops.rotate(sub, matrix=Matrix.Rotation(ang, 3, "Z"), verts=sub.verts)
        vmap = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            bm.faces.new([vmap[v] for v in f.verts])
        sub.free()

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{gear_obj.name}_rim_overlay")
    bm.to_mesh(mesh)
    bm.free()
    child = bpy.data.objects.new(f"{gear_obj.name}_rim_overlay", mesh)
    ctx.scene.collection.objects.link(child)
    kit.apply_box_uv_and_mat(child, ctx.mats["cw_bright_brass"], uv_scale=0.35)
    child.parent = gear_obj
    child.location = (0.0, 0.0, 0.0)
    child.rotation_mode = "XYZ"
    child.rotation_euler = (0.0, 0.0, 0.0)


def _enhance_showcase_gears(ctx: gp.Ctx, scene: bpy.types.Scene, raw: dict) -> None:
    showcase_ids = {
        "g_L1", "g_L2", "g_R1", "g_R2",
        "g_F1", "g_F1_top", "g_F2", "g_F2_top", "g_F3",
        "g_tb1", "g_tb2", "g_tw1", "g_tw2",
    }
    raw_map = {g["id"]: g for g in raw.get("gears", []) if g.get("id") in showcase_ids}
    for gid, g_dict in raw_map.items():
        ob = scene.objects.get(f"CW_{gid}")
        if ob is None:
            continue
        pitch_r_m = 0.5 * float(g_dict["module"]) * float(g_dict["teeth"]) * 0.001
        thick_m = float(g_dict.get("thickness", 200.0)) * 0.001
        n_sp = 8 if pitch_r_m > 4.2 else 6
        _attach_spoked_brass_rim_overlay(ctx, ob, pitch_r_m, thick_m, spokes=n_sp)


def _add_stepped_metal_canyon_ledge(
    ctx: gp.Ctx,
    name: str,
    loc_xy: tuple[float, float],
    span_xy: tuple[float, float],
    z0: float,
    z1: float,
    parent: bpy.types.Object,
    rot_z: float = 0.0,
    seed: float = 1.0,
) -> bpy.types.Object:
    """Vách đá bậc thang kim loại đồng-thép sắc cạnh cho hẻm núi Bản Cơ Khí (khớp 1:1 `clockwork_hero.jpg`)."""
    return gp._add_stepped_canyon_ledge(
        ctx, name, loc_xy, span_xy, z0, z1, ctx.mats["cw_facet_cliff"], parent, rot_z=rot_z, seed=seed,
    )


def _build_riveted_steel_chassis(ctx: gp.Ctx, root: bpy.types.Object) -> bpy.types.Object:
    """Khung bệ thép tán đinh 70 × 70 m sáng sắc cạnh, khoét sâu 3 khoang cơ khí mở toang + bánh đà mũi trước + 3 ống đồng đỏ."""
    chassis = gp.group(ctx, "CW_steel_chassis", root)
    st = ctx.mats["cw_steel_chassis"]
    dk = ctx.mats["cw_steel_dark"]
    br = ctx.mats["cw_bright_brass"]
    cu = ctx.mats["cw_copper_pipe"]

    # 1. Tấm đáy thép toàn phần z = 0..0.75 m + gờ nẹp đồng dày viền chân
    gp.box(ctx, "CW_base_bottom_plate", (70.0, 70.0, 0.75), (0.0, 0.0, 0.375), st, chassis, bevel=0.06)
    gp.box(ctx, "CW_base_brass_plinth_ym", (70.2, 0.48, 0.42), (0.0, -34.92, 0.82), br, chassis, bevel=0.04)
    gp.box(ctx, "CW_base_brass_plinth_xp", (0.48, 70.2, 0.42), (34.92, 0.0, 0.82), br, chassis, bevel=0.04)

    # 2. KHOANG CƠ KHÍ MẶT TRÁI SÂU 3,8 M (`y = -35`, `x ∈ [-34.2, -13.2]`, lộ trọn `CW_g_L1` Ø 11 m & `CW_g_L2` Ø 9,2 m!)
    gp.box(ctx, "CW_left_plateau_deck", (22.2, 70.0, 0.75), (-23.9, 0.0, 13.62), st, chassis, bevel=0.06)
    gp.box(ctx, "CW_left_cornice_brass", (22.4, 0.52, 0.44), (-23.8, -34.92, 13.95), br, chassis, bevel=0.04)
    gp.box(ctx, "CW_left_bay_pillar_L", (1.45, 1.8, 12.6), (-34.25, -34.1, 7.05), st, chassis, bevel=0.06)
    gp.box(ctx, "CW_left_bay_pillar_R", (1.65, 2.2, 12.6), (-13.0, -33.9, 7.05), st, chassis, bevel=0.06)
    gp.box(ctx, "CW_left_bay_bezel_L", (0.38, 0.42, 12.2), (-33.45, -34.85, 7.05), br, chassis, bevel=0.03)
    gp.box(ctx, "CW_left_bay_bezel_R", (0.38, 0.42, 12.2), (-13.90, -34.85, 7.05), br, chassis, bevel=0.03)
    gp.box(ctx, "CW_left_bay_upper_rack_bar", (19.6, 0.65, 0.55), (-23.65, -33.3, 12.85), br, chassis, bevel=0.04)
    # Vách hậu khoang trái lùi sâu tới `y = -31.2 m` (hốc sâu 3,8 m!)
    gp.box(ctx, "CW_left_bay_backplate", (21.6, 0.55, 12.6), (-23.7, -31.2, 7.05), dk, chassis, bevel=0.03)
    gp.box(ctx, "CW_left_bay_floor_recess", (21.6, 3.8, 0.35), (-23.7, -33.1, 0.82), dk, chassis, bevel=0.02)

    # Vách hậu kín cho hai mặt sau khuất camera (`x = -35` và `y = +35`)
    gp.box(ctx, "CW_rear_wall_xm", (0.70, 70.0, 13.4), (-34.65, 0.0, 7.0), st, chassis, bevel=0.04)
    gp.box(ctx, "CW_rear_wall_yp", (70.0, 0.70, 13.8), (0.0, 34.65, 7.2), st, chassis, bevel=0.04)

    # 3. KHOANG CƠ KHÍ MŨI TIỀN CẢNH DƯỚI CÙNG `(+35, -35)` & Ô CON LẮC `H` (`z = 0.75..5.60 m`)
    gp.box(ctx, "CW_lower_basin_deck", (28.5, 38.0, 0.62), (20.75, -16.0, 5.29), st, chassis, bevel=0.05)
    gp.box(ctx, "CW_lower_deck_brass_ym", (28.6, 0.46, 0.38), (20.75, -34.92, 5.54), br, chassis, bevel=0.03)
    gp.box(ctx, "CW_lower_deck_brass_xp", (0.46, 38.2, 0.38), (34.92, -15.9, 5.54), br, chassis, bevel=0.03)

    # Các trụ khung mở toang 2 mặt khoang mũi `(+35, -35)` (`x = 14.5..34.5` trên `y = -35` & `y = -34.5..-7.5` trên `x = +35`)
    gp.box(ctx, "CW_front_apex_pillar", (1.25, 1.25, 4.45), (34.35, -34.35, 2.90), st, chassis, bevel=0.06)
    gp.box(ctx, "CW_front_apex_brass_trim", (1.42, 1.42, 0.42), (34.35, -34.35, 4.88), br, chassis, bevel=0.04)
    gp.box(ctx, "CW_front_mid_pillar_A", (1.25, 1.35, 4.45), (14.6, -34.3, 2.90), st, chassis, bevel=0.05)
    gp.box(ctx, "CW_front_mid_pillar_B", (1.15, 1.25, 4.45), (5.4, -34.3, 2.90), st, chassis, bevel=0.05)
    gp.box(ctx, "CW_front_mid_pillar_C", (1.15, 1.25, 4.45), (-0.6, -34.3, 2.90), st, chassis, bevel=0.05)
    gp.box(ctx, "CW_front_panel_mid", (8.2, 0.65, 4.35), (10.0, -34.55, 2.90), st, chassis, bevel=0.04)
    gp.box(ctx, "CW_pendulum_window_bezel", (5.6, 0.44, 0.34), (2.4, -34.82, 4.95), br, chassis, bevel=0.03)
    gp.box(ctx, "CW_front_right_pillar", (1.35, 1.35, 4.45), (34.3, -7.2, 2.90), st, chassis, bevel=0.05)
    gp.box(ctx, "CW_front_right_panel_step", (0.75, 17.8, 4.45), (34.60, 2.2, 2.90), st, chassis, bevel=0.04)
    # Hậu cảnh khoang mũi trước lùi sâu tạo độ rỗng cơ khí rõ nét
    gp.box(ctx, "CW_front_bay_recess_wall_x", (0.55, 26.5, 4.35), (25.2, -20.8, 2.90), dk, chassis, bevel=0.03)
    gp.box(ctx, "CW_front_bay_recess_wall_y", (19.5, 0.55, 4.35), (24.8, -12.2, 2.90), dk, chassis, bevel=0.03)

    # Bánh đà ống chỉ đồng hai mặt bích (`CW_front_apex_flywheel`) đặt sát góc mũi trước `(31.6, -31.6)` đúng `clockwork_hero.jpg`!
    gp.lathe(
        ctx, "CW_front_apex_flywheel",
        [
            (2.25, 0.85), (2.25, 1.28), (0.95, 1.42),
            (0.88, 2.85),
            (0.95, 4.25), (2.25, 4.40), (2.25, 4.82),
        ],
        24, (31.5, -31.5, 0.0), br, chassis,
    )

    # 3 ỐNG ĐỒNG ĐỎ UỐN CONG DÀY (`r = 0.34 m`) chạy nổi bật dọc khoang mặt phải-trước (`x = 34.35, y = -26.2 .. -8.8`)
    for ip, z_pipe in enumerate((1.55, 2.55, 3.55)):
        pts = [
            (31.8, -26.8, 1.05),
            (34.38, -25.4, z_pipe),
            (34.38, -17.2, z_pipe),
            (34.38, -9.4, z_pipe),
            (31.8, -8.2, 1.05),
        ]
        kit.add_curved_vein_polyline(ctx.scene, f"CW_copper_pipe_{ip}", pts, 0.34, 0.34, cu, chassis, sides=10, uv_scale=0.45)
    for icl, y_cl in enumerate((-23.0, -17.2, -11.4)):
        gp.box(ctx, f"CW_copper_pipe_clamp_{icl}", (0.56, 0.42, 2.95), (34.42, y_cl, 2.55), br, chassis, bevel=0.04)

    # 4. KHOANG CƠ KHÍ MẶT PHẢI SÂU 3,8 M (`x = +35, y ∈ [+11.5, +34.2]`, lộ trọn `CW_g_R1` Ø 11,5 m & `CW_g_R2` Ø 9,6 m!)
    gp.box(ctx, "CW_right_plateau_deck", (47.5, 32.5, 0.80), (11.25, 18.75, 14.15), st, chassis, bevel=0.06)
    gp.box(ctx, "CW_right_cornice_brass", (0.52, 24.8, 0.44), (34.92, 22.6, 14.48), br, chassis, bevel=0.04)
    gp.box(ctx, "CW_right_bay_pillar_F", (1.85, 1.55, 13.2), (34.05, 11.4, 7.35), st, chassis, bevel=0.06)
    gp.box(ctx, "CW_right_bay_pillar_B", (1.85, 1.45, 13.2), (34.05, 34.25, 7.35), st, chassis, bevel=0.06)
    gp.box(ctx, "CW_right_bay_bezel_F", (0.42, 0.38, 12.6), (34.85, 12.3, 7.35), br, chassis, bevel=0.03)
    gp.box(ctx, "CW_right_bay_bezel_B", (0.42, 0.38, 12.6), (34.85, 33.4, 7.35), br, chassis, bevel=0.03)
    gp.box(ctx, "CW_right_bay_step_wall", (0.75, 8.6, 9.2), (34.60, 6.6, 9.9), st, chassis, bevel=0.04)
    gp.box(ctx, "CW_right_bay_backplate", (0.55, 23.6, 13.1), (31.2, 22.8, 7.30), dk, chassis, bevel=0.03)
    gp.box(ctx, "CW_right_bay_floor_recess", (3.8, 23.6, 0.35), (33.1, 22.8, 0.82), dk, chassis, bevel=0.02)

    # 5. Lòng sông tấm thép tán đinh có gờ dẫn hướng cong bằng đồng (`CW_steel_river_channel`) chạy dọc hành lang giữa 2 cầu `+Y`
    bm_ch = bmesh.new()
    n_riv = 28
    rows = []
    for k in range(n_riv + 1):
        yk = -34.9 + 37.4 * k / n_riv
        xk = gp.river_center_x(yk)
        hw = 4.4 - 1.0 * (k / n_riv)
        zk = gp.Z_RIVER_FLOOR + 0.22 + 0.30 * (k / n_riv)
        rows.append([
            bm_ch.verts.new((xk - hw, yk, zk + 0.36)),
            bm_ch.verts.new((xk, yk, zk)),
            bm_ch.verts.new((xk + hw, yk, zk + 0.36)),
        ])
    for k in range(n_riv):
        bm_ch.faces.new([rows[k][0], rows[k][1], rows[k + 1][1], rows[k + 1][0]])
        bm_ch.faces.new([rows[k][1], rows[k][2], rows[k + 1][2], rows[k + 1][1]])
    gp._link(ctx, bm_ch, "CW_steel_river_channel", st, chassis, uv_scale=0.22)

    for sgn, sfx in ((-1.0, "L"), (1.0, "R")):
        curb_pts = [
            (
                gp.river_center_x(-34.6 + 36.8 * k / 18.0) + sgn * (4.2 - 0.95 * (k / 18.0)),
                -34.6 + 36.8 * k / 18.0,
                gp.Z_RIVER_FLOOR + 0.62 + 0.30 * (k / 18.0),
            )
            for k in range(19)
        ]
        kit.add_curved_vein_polyline(ctx.scene, f"CW_river_brass_curb_{sfx}", curb_pts, 0.22, 0.22, br, chassis, sides=6, uv_scale=0.5)

    # 6. Vách đá bậc thang kim loại đồng-thép hai bờ hẻm núi & đầu hẻm giữa 2 cầu `+Y`
    facet_specs = [
        ((-13.4, -30.2), (5.4, 7.4), 4.2, 14.0, 0.06, 1.2),
        ((-13.6, -22.2), (5.4, 7.6), 4.2, 14.1, -0.05, 2.4),
        ((-13.8, -14.0), (5.6, 7.6), 4.2, 14.1, 0.04, 3.6),
        ((-13.4, -5.6), (5.4, 7.4), 4.3, 14.2, -0.07, 4.8),
        ((-12.8, 1.8), (5.2, 6.4), 4.5, 14.3, 0.10, 6.0),
        # Vách kim loại bậc thang trung tâm giữa Cầu treo đỏ (`x=-9.2`) và Cầu cạn tàu hỏa (`x=+15.8`)
        ((-3.8, 1.6), (7.0, 6.2), 4.4, 14.6, 0.04, 7.2),
        ((2.6, 1.8), (7.4, 6.2), 4.4, 14.7, -0.04, 8.4),
        ((9.2, 1.4), (7.2, 6.2), 4.8, 14.6, 0.05, 9.6),
        ((5.8, -3.8), (6.4, 5.2), 4.5, 11.0, -0.08, 10.8),
        ((9.6, -8.6), (5.6, 5.8), 4.6, 9.4, 0.12, 12.0),
        ((8.0, -17.5), (4.2, 7.2), 4.2, 7.2, -0.06, 13.2),
        ((8.2, -27.5), (4.2, 6.8), 4.2, 6.8, 0.08, 14.4),
        ((26.2, 2.6), (5.4, 4.6), 5.4, 14.4, -0.04, 15.6),
        ((31.2, 2.8), (5.4, 4.6), 5.4, 14.4, 0.05, 16.8),
    ]
    for idx, (flxy, fspn, fz0, fz1, frz, fsd) in enumerate(facet_specs):
        _add_stepped_metal_canyon_ledge(ctx, f"CW_canyon_facet_{idx}", flxy, fspn, fz0, fz1, chassis, rot_z=frz, seed=fsd)

    return chassis


def _build_pendulum_bob(ctx: gp.Ctx, root: bpy.types.Object) -> bpy.types.Object:
    """Con lắc đồng thau đường kính 1,2 m treo tại `[2.4, -33.95, 4.2] m`, nhìn rõ qua ô cửa trước."""
    pgrp = gp.group(ctx, "CW_pendulum_bob", root)
    piv = (2.4, -33.95, 4.20)
    bob_c = (2.4, -33.95, 1.65)
    gp.strut(ctx, "CW_pendulum_rod", piv, bob_c, 0.08, ctx.mats["cw_warm_steel_gear"], pgrp, sides=6)
    bm_b = bmesh.new()
    bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=0.62)
    bmesh.ops.scale(bm_b, vec=(1.0, 0.30, 1.0), verts=bm_b.verts)
    bmesh.ops.translate(bm_b, vec=bob_c, verts=bm_b.verts)
    gp._link(ctx, bm_b, "CW_pendulum_lens", ctx.mats["cw_bright_brass"], pgrp, uv_scale=0.35, smooth=True)
    return pgrp


def _build_open_skyscraper_spire_frame(ctx: gp.Ctx, root: bpy.types.Object) -> bpy.types.Object:
    """Giàn khung tháp đồng-thép dày sáng cho Tòa chọc trời trái `(-23.5, -2.0, 14.0)`,
    lộ rực rỡ cặp bánh răng đồng `CW_g_tw1` (`Ø 3,94 m`) & `CW_g_tw2` (`Ø 2,95 m`)."""
    fgrp = gp.group(ctx, "CW_skyscraper_spire_frame_grp", root)
    cx, cy, z0 = -23.5, -2.0, gp.Z_PLATEAU
    rot_m = Matrix.Rotation(gp.CAM_YAW, 3, "Z")

    def wpt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        v = rot_m @ Vector((lx, ly, lz))
        return (cx + v.x, cy + v.y, z0 + v.z)

    # Đế tháp thép-đồng cao 3,8 m
    gp.box(ctx, "CW_skyscraper_spire_podium", (9.2, 9.2, 3.8), (cx, cy, z0 + 1.9), ctx.mats["cw_steel_chassis"], fgrp, rot_z=gp.CAM_YAW)
    gp.box(ctx, "CW_skyscraper_spire_podium_brass", (9.6, 9.6, 0.42), (cx, cy, z0 + 3.75), ctx.mats["cw_bright_brass"], fgrp, rot_z=gp.CAM_YAW)

    # 8 cột trụ chính dày (`r = 0.34 m`) đan xen đồng vàng & thép sáng + giằng chéo chữ X ở các mặt hông/tầng dưới
    r_b, r_t = 4.7, 2.8
    bot_pts = []
    top_pts = []
    for k in range(8):
        ang = math.pi * k / 4.0 + math.pi / 8.0
        p_b = wpt(r_b * math.cos(ang), r_b * math.sin(ang), 3.6)
        p_t = wpt(r_t * math.cos(ang), r_t * math.sin(ang), 28.0)
        bot_pts.append(p_b)
        top_pts.append(p_t)
        col_mat = ctx.mats["cw_bright_brass"] if (k % 2 == 0) else ctx.mats["armor_rib"]
        gp.strut(ctx, f"CW_spire_col_{k}", p_b, p_t, 0.34, col_mat, fgrp, sides=6)

    def _lerp_pt(p0, p1, f):
        return (p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f, p0[2] + (p1[2] - p0[2]) * f)

    bands = (0.0, 0.18, 0.36, 0.68, 0.85, 1.0)
    for ir, fr in enumerate(bands[1:]):
        ring = [_lerp_pt(bot_pts[k], top_pts[k], fr) for k in range(8)]
        ring.append(ring[0])
        kit.add_curved_vein_polyline(ctx.scene, f"CW_spire_collar_{ir}", ring, 0.24, 0.24, ctx.mats["cw_bright_brass"], fgrp, sides=6, uv_scale=0.45)

    # Giằng chéo chữ X đồng vàng quanh các ô (chừa trống ô mặt tiền `-Y` ở nhịp giữa `0.36..0.68` để lộ trọn `CW_g_tw1/tw2`!)
    for ib in range(len(bands) - 1):
        f0, f1 = bands[ib], bands[ib + 1]
        for k in range(8):
            kn = (k + 1) % 8
            # Ô mặt tiền `-Y` ứng với k = 5 (`-112.5° -> -67.5°`)
            if ib == 2 and k in (4, 5, 6):
                continue
            a0 = _lerp_pt(bot_pts[k], top_pts[k], f0)
            a1 = _lerp_pt(bot_pts[k], top_pts[k], f1)
            b0 = _lerp_pt(bot_pts[kn], top_pts[kn], f0)
            b1 = _lerp_pt(bot_pts[kn], top_pts[kn], f1)
            gp.strut(ctx, f"CW_spire_xbraceA_{ib}_{k}", a0, b1, 0.13, ctx.mats["cw_bright_brass"], fgrp, sides=5)
            gp.strut(ctx, f"CW_spire_xbraceB_{ib}_{k}", b0, a1, 0.13, ctx.mats["armor_rib"], fgrp, sides=5)

    # Kim thu sét đồng-thép trên đỉnh (`z = 42.0 -> 48.8 m`)
    gp.lathe(
        ctx, "CW_spire_crown_cap",
        [(2.9, z0 + 27.8), (2.2, z0 + 28.8), (0.85, z0 + 30.2)],
        16, (cx, cy, 0.0), ctx.mats["cw_bright_brass"], fgrp,
    )
    gp.strut(ctx, "CW_spire_antenna", (cx, cy, z0 + 29.8), (cx, cy, z0 + 34.8), 0.24, ctx.mats["cw_bright_brass"], fgrp, sides=8)
    for k in range(4):
        gp.strut(ctx, f"CW_spire_guy_{k}", top_pts[k * 2], (cx, cy, z0 + 30.8), 0.14, ctx.mats["cw_bright_brass"], fgrp, sides=5)

    # Marker dầm mặt tiền định hướng `-Y` xoay `CAM_YAW` để kiểm định `test_sculpts_face_outward` đồng nhất
    bm_m = bmesh.new()
    bmesh.ops.create_cube(bm_m, size=1.0)
    bmesh.ops.scale(bm_m, vec=(4.6, 0.52, 0.52), verts=bm_m.verts)
    mesh_m = bpy.data.meshes.new("CW_skyscraper_spire_frame")
    bm_m.to_mesh(mesh_m)
    bm_m.free()
    ob_m = bpy.data.objects.new("CW_skyscraper_spire_frame", mesh_m)
    ctx.scene.collection.objects.link(ob_m)
    kit.apply_box_uv_and_mat(ob_m, ctx.mats["cw_bright_brass"], uv_scale=0.35)
    ob_m.rotation_mode = "XYZ"
    ob_m.location = wpt(0.0, -3.75, 6.4)
    ob_m.rotation_euler = (0.0, 0.0, gp.CAM_YAW)
    kit.parent_keep_local(ob_m, fgrp)
    return fgrp


def _build_radar_toothed_bezel(ctx: gp.Ctx, dish_asm: bpy.types.Object) -> bpy.types.Object:
    """Vành bánh răng đồng 64 răng bao quanh mép chảo ra-đa Ø 11 m hướng 3/4 về camera hero."""
    bm = bmesh.new()
    n_teeth = 64
    r_in, r_root, r_tip = 5.30, 5.58, 5.92
    half_th = 0.22
    segs = n_teeth * 2
    ring_f_in, ring_f_out, ring_b_in, ring_b_out = [], [], [], []
    for k in range(segs):
        ang = 2.0 * math.pi * k / segs
        r_ext = r_tip if (k % 2 == 0) else r_root
        ca, sa = math.cos(ang), math.sin(ang)
        ring_f_in.append(bm.verts.new((r_in * ca, -half_th, r_in * sa)))
        ring_f_out.append(bm.verts.new((r_ext * ca, -half_th, r_ext * sa)))
        ring_b_in.append(bm.verts.new((r_in * ca, half_th, r_in * sa)))
        ring_b_out.append(bm.verts.new((r_ext * ca, half_th, r_ext * sa)))
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new([ring_f_in[k], ring_f_out[k], ring_f_out[kn], ring_f_in[kn]])
        bm.faces.new([ring_b_in[kn], ring_b_out[kn], ring_b_out[k], ring_b_in[k]])
        bm.faces.new([ring_f_out[k], ring_b_out[k], ring_b_out[kn], ring_f_out[kn]])
        bm.faces.new([ring_b_in[k], ring_f_in[k], ring_f_in[kn], ring_b_in[kn]])

    rt_x, rt_y = gp.RADAR_TOWER_XY
    dish_yaw = gp.CAM_YAW - 0.08
    tilt_mat = Euler((math.radians(-19.0), 0.0, dish_yaw), "XYZ").to_matrix()
    dish_center = Vector((rt_x + 1.1, rt_y - 1.3, gp.Z_RADAR_PIVOT + 3.5))
    bmesh.ops.rotate(bm, matrix=tilt_mat, verts=bm.verts)
    bmesh.ops.translate(bm, vec=dish_center, verts=bm.verts)
    return gp._link(ctx, bm, "CW_radar_toothed_rim", ctx.mats["cw_bright_brass"], dish_asm, uv_scale=0.25)


def _build_viaduct_toothed_rack(ctx: gp.Ctx, root: bpy.types.Object) -> bpy.types.Object:
    """Thanh răng đồng `CW_r_train` dài 36 m gắn dọc cầu cạn `+Y`, ăn khớp trực tiếp với bánh răng `CW_g_rk` (24T)."""
    u_r = Vector(gp.RAIL_DIR)
    p0 = Vector((gp.RAIL_START_XY[0], gp.RAIL_START_XY[1], gp.Z_RAIL_DECK))
    bm = bmesh.new()
    rack_len = 36.0
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(rack_len, 0.52, 0.28), verts=bm.verts)
    n_rt = 92
    step_x = rack_len / n_rt
    for it in range(n_rt):
        tx = -rack_len * 0.5 + (it + 0.5) * step_x
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=(step_x * 0.50, 0.48, 0.38), verts=sub.verts)
        bmesh.ops.translate(sub, vec=(tx, 0.0, -0.16), verts=sub.verts)
        vmap = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            bm.faces.new([vmap[v] for v in f.verts])
        sub.free()

    bmesh.ops.rotate(bm, matrix=Matrix.Rotation(gp.RAIL_YAW, 3, "Z"), verts=bm.verts)
    c_pt = p0 + u_r * 17.5 + Vector((0.0, 0.0, -0.02))
    bmesh.ops.translate(bm, vec=c_pt, verts=bm.verts)
    return gp._link(ctx, bm, "CW_r_train", ctx.mats["cw_bright_brass"], root, uv_scale=0.35)


def build(scene: bpy.types.Scene, root: bpy.types.Object, mech, raw: dict) -> dict[str, bpy.types.Object]:
    mats = gp.build_materials()
    _upgrade_clockwork_materials(scene, mats)
    ctx = gp.Ctx(scene, mats)

    _enhance_showcase_gears(ctx, scene, raw)

    static_grp = gp.group(ctx, "CW_monument_static_grp", root)
    chassis = _build_riveted_steel_chassis(ctx, root)
    pendulum_bob = _build_pendulum_bob(ctx, root)

    gp.build_ruined_bridge(ctx, static_grp)
    gp.build_urban_ruins(ctx, static_grp, clockwork_mode=True)
    _build_open_skyscraper_spire_frame(ctx, static_grp)

    khu9_refs = gp.build_khu9_bunker_and_radar(ctx, static_grp, clockwork_mode=True)
    dish_asm = khu9_refs["radar_dish_assembly"]
    dish_asm.parent = root
    _build_radar_toothed_bezel(ctx, dish_asm)

    turb_refs = gp.build_wind_turbines(ctx, static_grp, clockwork_mode=True)
    turb_refs["turbine_rotor_1"].parent = root
    turb_refs["turbine_rotor_2"].parent = root

    train_refs = gp.build_viaduct_train_and_props(ctx, static_grp, clockwork_mode=True, train_parent=root)
    _build_viaduct_toothed_rack(ctx, static_grp)

    return {
        "steel_chassis": chassis,
        "pendulum_bob": pendulum_bob,
        "radar_dish_assembly": dish_asm,
        "turbine_rotor_1": turb_refs["turbine_rotor_1"],
        "turbine_rotor_2": turb_refs["turbine_rotor_2"],
        "diesel_train": train_refs["diesel_train"],
    }
