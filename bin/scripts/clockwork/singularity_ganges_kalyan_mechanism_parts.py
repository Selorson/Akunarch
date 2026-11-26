"""Bộ phận kiến trúc & cơ khí riêng cho Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan`, CMP v2) theo `concept_house_e4a_kalyan_forge_clockwork_hero.jpg`.

Tái sử dụng `singularity_ganges_kalyan_parts.py` kết hợp:
- Hộp nền thép tán đinh ấm sáng (`base_override_linear = (0.24, 0.22, 0.19)`, `metallic = 0.72`) khoét cao 2 hốc sườn `2,28 m`
  (`z = -0,68 .. +1,60 m`) lộ trọn vòng 3 bánh đồng lớn sườn trái (`g_k1..3`) & 5 bánh đồng lớn sườn phải (`g_p_cl, g_p1..4`).
- Hai lán cột ống thép có đai (`CW_pipe_col_*`), vách cửa chớp kim loại (`CW_louver_panel_*`), mái đồng mờ ấm không bóng gương.
- Cây me cổ thụ thân/rễ bọc đồng mờ + đai đinh tán, GIỮ NGUYÊN tán lá xanh tự nhiên không bóng gương gắt.
- Gốc đe phóng lớn ~1,5× bọc đồng khoét hở mặt trước lộ lò xo xoắn + bánh răng đứng + trống cam 12 chốt (TUYỆT ĐỐI KHÔNG hộp sắt kín dưới đe theo L2/L3) + Búa máy tay đòn (`CW_trip_hammer`) nện 12 nhát nhịp 18–40.
- Lò vòm đồng tán đinh phóng lớn ~1,45× khoét hốc phải-trước lộ rõ chồng 6 đĩa nồi nấu kim loại xếp tầng quay (`CW_crucible_stack`) & ống thổi đồng.
"""

from __future__ import annotations

import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

for _p in (r"E:\Akunarch\bin\scripts\monuments", r"E:\Akunarch\bin\scripts\clockwork"):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import gear_kit_blender as gk  # noqa: E402
import singularity_ganges_kalyan_parts as kp  # noqa: E402

MM = gk.MM

DROP_PREFIXES = (
    "SGK_earth_main_back",
    "SGK_earth_wing_left",
    "SGK_earth_wing_right",
    "SGK_retaining_stone_",
)


def _clockwork_materials(base_mats: dict) -> dict:
    ph = kit.build_polyhaven_gltf_material
    mats = dict(base_mats)
    mats.update(
        {
            "brass": ph(
                "SGK_CW_BrightBrass",
                "metal_plate_02",
                base_override_linear=(0.82, 0.58, 0.22),
                metallic=0.78,
                rough_scale=0.46,
                contrast=1.22,
            ),
            "copper_dome": ph(
                "SGK_CW_CopperDome",
                "metal_plate_02",
                base_override_linear=(0.60, 0.36, 0.20),
                metallic=0.72,
                rough_scale=0.56,
                contrast=1.28,
            ),
            "copper_roof_matte": ph(
                "SGK_CW_CopperRoofMatte",
                "bark_willow_02",
                base_override_linear=(0.44, 0.28, 0.17),
                metallic=0.48,
                rough_scale=0.76,
                contrast=1.40,
            ),
            "tree_bronze": ph(
                "SGK_CW_TreeBronze",
                "metal_plate_02",
                base_override_linear=(0.50, 0.34, 0.19),
                metallic=0.64,
                rough_scale=0.62,
                contrast=1.30,
            ),
            "gunmetal": ph(
                "SGK_CW_Gunmetal",
                "metal_plate_02",
                base_override_linear=(0.24, 0.22, 0.19),
                metallic=0.72,
                rough_scale=0.56,
                contrast=1.28,
            ),
            "steel_pipe": ph(
                "SGK_CW_SteelPipe",
                "metal_plate_02",
                base_override_linear=(0.34, 0.36, 0.38),
                metallic=0.78,
                rough_scale=0.50,
            ),
            "louver_bronze": ph(
                "SGK_CW_LouverBronze",
                "metal_plate_02",
                base_override_linear=(0.38, 0.31, 0.20),
                metallic=0.70,
                rough_scale=0.60,
            ),
            "recess_dark": ph(
                "SGK_CW_RecessDark",
                "metal_plate_02",
                base_override_linear=(0.07, 0.065, 0.06),
                metallic=0.62,
                rough_scale=0.74,
            ),
            "flagstone": ph(
                "SGK_CW_SteelDeck",
                "metal_plate_02",
                base_override_linear=(0.30, 0.28, 0.24),
                metallic=0.72,
                rough_scale=0.58,
            ),
        }
    )
    return mats


def _upgrade_gear_brass_visibility(ctx: kp.Ctx) -> None:
    """Đồng bộ vật liệu đồng vàng sáng rõ cho toàn bộ bánh răng CW_g_* để nổi bật trong 2 hốc bệ."""
    bright_brass = ctx.mats["brass"]
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name.startswith("CW_g_"):
            kit.apply_box_uv_and_mat(ob, bright_brass, uv_scale=0.42)


def _purge_replaced(scene) -> None:
    kill = [
        o
        for o in list(scene.objects)
        if any(o.name == p or o.name.startswith(p) for p in DROP_PREFIXES)
    ]
    for o in kill:
        bpy.data.objects.remove(o, do_unlink=True)


def _build_riveted_steel_base_with_bays(ctx: kp.Ctx, parent) -> bpy.types.Object:
    """Hộp nền thép tán đinh ấm sáng có 2 cửa hốc khoét cao `2,28 m` (`z = -0,68 .. +1,60 m`),
    lộ trọn 100% vòng 3 bánh răng lớn sườn trái (`g_k1..3`) & 5 bánh răng đồng lớn sườn phải (`g_p_cl, g_p1..4`)."""
    g = kp.group(ctx, "CW_steel_base", parent)

    # Đáy bệ thép z = -0.88 .. -0.68 m
    kp.box(ctx, "CW_base_bottom_plate", (0.0, 0.0, -0.78), (17.16, 13.16, 0.20), "gunmetal", g, bevel=0.02)

    # Khối lõi hậu lùi về x <= +7.55, y >= -2.55 để KHÔNG che hốc phải (x = 7.75..8.50) hay hốc trái (y = -6.50..-5.75)
    kp.box(ctx, "CW_base_core_back", (-0.42, 1.95, 0.46), (15.80, 8.95, 2.52), "gunmetal", g, bevel=0.03)

    # --- HỐC TRÁI MỞ CAO 2,28 m (x ∈ [-8.28, -4.64], z_open ∈ [-0.68, +1.60]) ---
    kp.box(ctx, "CW_left_bay_pillar_L", (-8.40, -4.55, 0.46), (0.26, 3.96, 2.66), "gunmetal", g, bevel=0.02)
    kp.box(ctx, "CW_left_bay_pillar_R", (-4.80, -5.55, 0.46), (0.28, 1.96, 2.66), "gunmetal", g, bevel=0.02)
    kp.box(ctx, "CW_left_bay_top_beam", (-6.58, -6.38, 1.70), (3.88, 0.28, 0.20), "gunmetal", g, bevel=0.018)
    kp.box(ctx, "CW_left_bay_sill", (-6.58, -6.38, -0.76), (3.88, 0.30, 0.18), "brass", g, bevel=0.015)
    kp.box(ctx, "CW_left_bay_back", (-6.56, -5.72, 0.46), (3.72, 0.14, 2.38), "recess_dark", g)
    # Khung viền đồng mảnh quanh cửa hốc trái
    kp.box(ctx, "CW_left_bay_trim_top", (-6.58, -6.50, 1.61), (3.76, 0.08, 0.06), "brass", g)

    # --- HỐC PHẢI MỞ CAO 2,28 m (y ∈ [-3.92, +2.62], z_open ∈ [-0.68, +1.60]) ---
    # Khối mũi trước-phải cạnh cầu thang phải (y = -6.52 .. -3.92)
    kp.box(ctx, "CW_right_bay_pillar_F", (6.54, -5.22, 0.46), (3.96, 2.60, 2.66), "gunmetal", g, bevel=0.025)
    # Khối hậu phải dưới đuôi lán phải (y = +2.62 .. +6.52)
    kp.box(ctx, "CW_right_bay_pillar_B", (8.04, 4.57, 0.46), (0.96, 3.90, 2.66), "gunmetal", g, bevel=0.025)
    # Dầm mí trên mỏng z = +1.60 .. +1.80 m (không thò ra che đỉnh bánh răng g_p1 Ø 1.74 m tại z_top = +1.31 m!)
    kp.box(ctx, "CW_right_bay_top_beam", (8.38, -0.65, 1.70), (0.28, 6.66, 0.20), "gunmetal", g, bevel=0.018)
    kp.box(ctx, "CW_right_bay_sill", (8.38, -0.65, -0.76), (0.30, 6.66, 0.18), "brass", g, bevel=0.015)
    kp.box(ctx, "CW_right_bay_back", (7.68, -0.65, 0.46), (0.14, 6.64, 2.38), "recess_dark", g)
    kp.box(ctx, "CW_right_bay_trim_top", (8.50, -0.65, 1.61), (0.08, 6.58, 0.06), "brass", g)

    # Mặt thành thép tán đinh giữa 2 cầu thang (y = -2.62) & gờ đồng viền bệ trên
    kp.box(ctx, "CW_front_retaining_plate", (-0.15, -2.62, 1.02), (6.65, 0.22, 1.56), "gunmetal", g, bevel=0.02)
    kp.box(ctx, "CW_base_rim_front_R", (8.44, 0.0, 1.78), (0.20, 13.08, 0.10), "brass", g, bevel=0.012)
    kp.box(ctx, "CW_base_rim_front_L", (-6.58, -6.44, 1.78), (3.88, 0.20, 0.10), "brass", g, bevel=0.012)
    kp.box(ctx, "CW_base_rim_front_R_wing", (6.54, -6.44, 1.78), (3.96, 0.20, 0.10), "brass", g, bevel=0.012)

    # Nẹp sườn thép đứng & đinh tán đồng nổi sắc nét như concept Clockwork
    for sy_rib in (-2.2, -0.8, 0.6, 2.0):
        kp.box(ctx, f"CW_front_wall_seam_{int(sy_rib*10)}", (sy_rib, -2.72, 1.02), (0.08, 0.06, 1.50), "louver_bronze", g)
    for ri in range(18):
        yy = -6.2 + ri * 0.72
        kp.box(ctx, f"CW_rivet_R_{ri}", (8.53, yy, 1.70), (0.06, 0.06, 0.06), "brass", g)
    for li in range(9):
        xx = -8.3 + li * 0.44
        kp.box(ctx, f"CW_rivet_L_{li}", (xx, -6.53, 1.70), (0.06, 0.06, 0.06), "brass", g)

    return g


def _build_louver_walls_and_pipe_columns(ctx: kp.Ctx, parent) -> bpy.types.Object:
    """Vách cửa chớp kim loại, đai ống thép bọc cột 2 lán cao thoáng & sống nóc đồng tán đinh."""
    g = kp.group(ctx, "CW_shed_metalwork", parent)
    z_top = kp.Z_SHED_FLOOR + kp.SHED_WALL_H

    # Thanh nan cửa chớp ngang dọc tường lán trái & lán phải (cao theo tường 3.60 m mới)
    for zi in range(10):
        zz = kp.Z_SHED_FLOOR + 0.34 + zi * 0.33
        kp.box(ctx, f"CW_louver_L_{zi}", (-8.00, -1.28, zz), (0.08, 7.35, 0.11), "brass" if zi in (0, 5, 9) else "louver_bronze", g)
        kp.box(ctx, f"CW_louver_R_{zi}", (3.70, 5.97, zz), (7.65, 0.08, 0.11), "brass" if zi in (0, 5, 9) else "louver_bronze", g)

    # Đai đồng quanh chân, giữa & đầu cột ống thép 2 lán
    col_coords = [(-4.60, y) for y in (-4.95, -2.48, -0.02, 2.38)] + [(x, 2.70) for x in (-0.10, 2.42, 4.95, 7.45)]
    for idx, (cx, cy) in enumerate(col_coords):
        kp.prism(ctx, f"CW_col_collar_bot_{idx}", 16, 0.21, kp.Z_SHED_FLOOR + 0.12, kp.Z_SHED_FLOOR + 0.36, "brass", g).location = (cx, cy, 0.0)
        kp.prism(ctx, f"CW_col_collar_mid_{idx}", 16, 0.19, kp.Z_SHED_FLOOR + 1.80, kp.Z_SHED_FLOOR + 1.98, "brass", g).location = (cx, cy, 0.0)
        kp.prism(ctx, f"CW_col_collar_top_{idx}", 16, 0.22, z_top - 0.32, z_top - 0.06, "brass", g).location = (cx, cy, 0.0)

    # Ốp sống nóc đồng tán đinh trên đỉnh 2 cánh mái
    kp.box(ctx, "CW_roof_ridge_cap_L", (-6.36, -1.28, 6.78), (0.34, 8.05, 0.16), "brass", g, bevel=0.02)
    kp.box(ctx, "CW_roof_ridge_cap_R", (3.73, 4.43, 6.78), (8.24, 0.34, 0.16), "brass", g, bevel=0.02)
    return g


def _build_tree_bronze_collars(ctx: kp.Ctx, parent) -> bpy.types.Object:
    """Đai đồng tán đinh ôm sát ngoài vỏ thân cây me cổ thụ đã phình to (đo bán kính thực tế trên lưới)."""
    tg = kp.group(ctx, "CW_tree_armor_bands", parent)
    tree_ob = bpy.data.objects.get("SGK_tamarind_tree")
    tx, ty, tz = kp.TREE_POS
    rz = kp.CAM_FACING_RZ
    rot_m = Matrix.Rotation(rz, 3, "Z")

    for bi, z_rel in enumerate((1.15, 2.25, 3.35, 4.45)):
        cx_loc, cy_loc, r_max = 0.0, 0.0, 1.05 - 0.08 * bi
        if tree_ob is not None and tree_ob.type == "MESH":
            band_vs = [v.co for v in tree_ob.data.vertices if abs(v.co.z - z_rel) < 0.25 and math.hypot(v.co.x, v.co.y) < 2.6]
            if len(band_vs) >= 8:
                cx_loc = sum(v.x for v in band_vs) / len(band_vs)
                cy_loc = sum(v.y for v in band_vs) / len(band_vs)
                dists = sorted(math.hypot(v.x - cx_loc, v.y - cy_loc) for v in band_vs)
                r_max = dists[int(0.88 * (len(dists) - 1))]
        w_off = rot_m @ Vector((cx_loc, cy_loc, 0.0))
        collar = kp.tube(
            ctx, f"CW_tree_collar_{bi}",
            max(0.25, r_max - 0.05), r_max + 0.07,
            tz + z_rel - 0.09, tz + z_rel + 0.09,
            "brass", tg, seg=24, bevel=0.015,
        )
        collar.location = (tx + w_off.x, ty + w_off.y, 0.0)
    return tg


def _convert_anvil_stump_to_open_bronze_frame_and_hammer(ctx: kp.Ctx, arch, root, raw: dict) -> bpy.types.Object:
    """Khoét mở mặt trước gốc đe phóng lớn (~1.98 m) thành khung rễ đồng hở (KHÔNG hộp sắt kín),
    lộ rõ lò xo xoắn, bánh răng đứng, trống cam 12 chốt và búa máy tay đòn bên phải đe."""
    ax, ay, az = kp.ANVIL_POS
    anvil_ob = bpy.data.objects.get("SGK_anvil_stump")
    if anvil_ob is not None and anvil_ob.type == "MESH":
        bm = bmesh.new()
        bm.from_mesh(anvil_ob.data)
        # Khoét mở khoang cơ khí phía trước (-Y cục bộ) ở phần thân gốc z_local ∈ [0.06, 1.16], |x_local| < 0.48, y_local < +0.18
        # để giữ nguyên 4 chân rễ bạnh đồng 2 bên & mặt đe sắt phía trên (z_local = 1.16..1.98)
        cut_faces = []
        for f in bm.faces:
            c = f.calc_center_median()
            if 0.06 <= c.z <= 1.16 and abs(c.x) < 0.48 and c.y < 0.18:
                cut_faces.append(f)
        if cut_faces:
            bmesh.ops.delete(bm, geom=cut_faces, context="FACES")
            dead_v = [v for v in bm.verts if not v.link_faces]
            if dead_v:
                bmesh.ops.delete(bm, geom=dead_v, context="VERTS")
        bm.to_mesh(anvil_ob.data)
        bm.free()

        # Tách vật liệu: phần gốc rễ (z < 1.18) bọc đồng ấm, phần thân đe trên (z >= 1.18) thép rèn sẫm
        anvil_ob.data.materials.clear()
        anvil_ob.data.materials.append(ctx.mats["copper_dome"])
        anvil_ob.data.materials.append(ctx.mats["forged_iron"])
        verts = anvil_ob.data.vertices
        for poly in anvil_ob.data.polygons:
            cz = sum(verts[vi].co.z for vi in poly.vertices) / len(poly.vertices)
            poly.material_index = 1 if cz >= 1.18 else 0
        kit.apply_box_uv_and_mat(anvil_ob, ctx.mats["copper_dome"], uv_scale=0.42)
        anvil_ob.data.materials.append(ctx.mats["forged_iron"])
        for poly in anvil_ob.data.polygons:
            cz = sum(verts[vi].co.z for vi in poly.vertices) / len(poly.vertices)
            poly.material_index = 1 if cz >= 1.18 else 0

    ag = kp.group(ctx, "CW_anvil_mech_grp", arch)
    rz = kp.CAM_FACING_RZ
    # Đĩa vành đồng trên/dưới + vách hậu tối trong lòng hốc rễ đe (khung hở 100%, không hộp kín)
    kp.tube(ctx, "CW_anvil_frame_ring_bot", 0.22, 0.56, az + 0.02, az + 0.10, "brass", ag, seg=24).location = (ax, ay, 0.0)
    kp.tube(ctx, "CW_anvil_frame_ring_mid", 0.16, 0.50, az + 0.62, az + 0.69, "brass", ag, seg=24).location = (ax, ay, 0.0)
    kp.prism(ctx, "CW_anvil_frame_cap_top", 24, 0.56, az + 1.12, az + 1.20, "brass", ag).location = (ax, ay, 0.0)
    kp.box(ctx, "CW_anvil_recess_back", (ax - 0.18, ay + 0.18, az + 0.60), (0.86, 0.10, 1.08), "recess_dark", ag, rot=(0, 0, rz))

    # 2 trụ dẫn hướng thép & 5 vòng lò xo xoắn đồng dưới đế đe (z = 2.48 .. 2.92 m)
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        ox = ax + sgn * 0.34 * math.cos(rz)
        oy = ay + sgn * 0.34 * math.sin(rz)
        kp.prism(ctx, f"CW_anvil_guide_rod_{tag}", 12, 0.045, az + 0.08, az + 1.14, "steel_pipe", ag).location = (ox, oy, 0.0)
    for si in range(5):
        coil = kp.tube(
            ctx, f"CW_anvil_spring_coil_{si}",
            0.16, 0.28,
            az + 0.70 + si * 0.082, az + 0.75 + si * 0.082,
            "brass", ag, seg=22,
        )
        coil.location = (ax, ay, 0.0)

    # Giá đỡ trụ búa máy bên phải đe + Tay đòn búa máy gõ lên mặt đe cao 1.98 m (z ≈ 3.76 m)
    hm_mo = next(m for m in raw["motions"] if m["part"] == "trip_hammer")
    piv = Vector(hm_mo["pivot_mm"]) * MM
    kp.box(ctx, "CW_hammer_stanchion_L", (piv.x, piv.y - 0.22, az + 0.62), (0.22, 0.10, 1.24), "gunmetal", ag, bevel=0.015)
    kp.box(ctx, "CW_hammer_stanchion_R", (piv.x, piv.y + 0.22, az + 0.62), (0.22, 0.10, 1.24), "gunmetal", ag, bevel=0.015)
    kp.prism(ctx, "CW_hammer_pivot_boss", 16, 0.14, -0.26, 0.26, "brass", ag).location = (piv.x, piv.y, piv.z)
    bpy.data.objects["CW_hammer_pivot_boss"].rotation_euler = (math.pi * 0.5, 0.0, 0.0)

    bm = bmesh.new()
    p0 = piv
    p1 = Vector((ax + 0.10, ay, az + 2.02))
    d = p1 - p0
    mid = (p0 + p1) * 0.5
    rot_arm = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.075, radius2=0.060, depth=d.length,
        matrix=Matrix.Translation(mid) @ rot_arm,
    )
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.19, radius2=0.16, depth=0.48,
        matrix=Matrix.Translation(p1 - Vector((0, 0, 0.16))),
    )
    return kp._finish(ctx, bm, "CW_trip_hammer", "brass", root, uv_scale=0.45, smooth=True)


def _build_furnace_clockwork_trim_and_crucible(ctx: kp.Ctx, arch, root, raw: dict) -> bpy.types.Object:
    """Viền đồng đinh tán quanh hốc mở lò Ukku + ống thổi đồng + chồng 6 đĩa nồi nấu kim loại xoay lớn."""
    fx, fy, fz = kp.FURNACE_POS
    fg_trim = kp.group(ctx, "CW_ukku_trim_grp", arch)

    # Vành đai đồng ngang & cổ ống khói trên lò đồng Ukku Ø 2.84 m
    kp.tube(ctx, "CW_ukku_band_top", 0.72, 0.80, fz + 2.12, fz + 2.22, "brass", fg_trim, seg=32).location = (fx, fy, 0.0)
    kp.tube(ctx, "CW_ukku_chimney_lip", 0.20, 0.40, fz + 2.68, fz + 2.80, "brass", fg_trim, seg=28).location = (fx, fy, 0.0)

    # Khung trụ đồng 2 bên hốc cắt phải-trước (góc -68° và -14°) + hậu tối tôn chồng đĩa nồi nấu
    for tag, ang_d in (("L", -68.0), ("R", -14.0)):
        ar = math.radians(ang_d)
        kp.box(
            ctx, f"CW_ukku_bay_jamb_{tag}",
            (fx + 1.36 * math.cos(ar), fy + 1.36 * math.sin(ar), fz + 0.92),
            (0.16, 0.22, 1.38), "brass", fg_trim, rot=(0.0, -0.12, ar), bevel=0.015,
        )
    mid_ar = math.radians(-41.0)
    kp.box(
        ctx, "CW_ukku_bay_lintel",
        (fx + 1.24 * math.cos(mid_ar), fy + 1.24 * math.sin(mid_ar), fz + 1.62),
        (0.20, 1.28, 0.16), "brass", fg_trim, rot=(0.0, 0.0, mid_ar), bevel=0.015,
    )
    kp.box(
        ctx, "CW_ukku_bay_recess_back",
        (fx + 0.45 * math.cos(mid_ar), fy + 0.45 * math.sin(mid_ar), fz + 0.92),
        (0.14, 1.26, 1.36), "recess_dark", fg_trim, rot=(0.0, 0.0, mid_ar),
    )

    # Ống thổi gió bằng đồng uốn cong bên sườn phải lò Ukku
    bellows_pts = [
        (fx + 1.85, fy - 0.15, fz + 0.34),
        (fx + 1.68, fy - 0.52, fz + 0.56),
        (fx + 1.36, fy - 0.78, fz + 0.48),
    ]
    kit.add_curved_vein_polyline(ctx.scene, "CW_ukku_bellows_pipe", bellows_pts, 0.095, 0.065, ctx.mats["copper_dome"], fg_trim, sides=12, uv_scale=0.6)

    # Chồng 6 đĩa nồi nấu kim loại xếp tầng (Ø 0.88 m, cao 1.12 m) lộ rõ 100% trong hốc mở lò Ukku
    cr_mo = next(m for m in raw["motions"] if m["part"] == "crucible_stack")
    piv = Vector(cr_mo["pivot_mm"]) * MM
    bm = bmesh.new()
    # Trục giữa suốt chồng nồi
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.08, radius2=0.08, depth=1.22,
        matrix=Matrix.Translation((piv.x, piv.y, piv.z + 0.64)),
    )
    for i in range(6):
        zz = piv.z + 0.14 + i * 0.185
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=24,
            radius1=0.38, radius2=0.44, depth=0.115,
            matrix=Matrix.Translation((piv.x, piv.y, zz)),
        )
        # 3 vấu gờ lệch pha mỗi tầng để thấy cực rõ chuyển động quay
        for lug_k in range(3):
            la = (i * 0.55) + lug_k * (2.0 * math.pi / 3.0)
            bmesh.ops.create_cube(
                bm, size=0.11,
                matrix=Matrix.Translation((piv.x + 0.43 * math.cos(la), piv.y + 0.43 * math.sin(la), zz)) @ Matrix.Rotation(la, 4, "Z"),
            )
    return kp._finish(ctx, bm, "CW_crucible_stack", "brass", root, uv_scale=0.45, smooth=True)


def _build_pendulum(ctx: kp.Ctx, parent, raw: dict) -> bpy.types.Object:
    """Con lắc đồng hồ trong khoang trái."""
    p_mo = next(m for m in raw["motions"] if m["part"] == "pendulum")
    piv = Vector(p_mo["pivot_mm"]) * MM
    rod_len = 1.35
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.032, radius2=0.032, depth=rod_len,
        matrix=Matrix.Translation(piv - Vector((0.0, 0.0, rod_len * 0.5))),
    )
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=22, radius1=0.30, radius2=0.30, depth=0.10,
        matrix=Matrix.Translation(piv - Vector((0.0, 0.0, rod_len))) @ Matrix.Rotation(math.pi / 2, 4, "X"),
    )
    return kp._finish(ctx, bm, "CW_pendulum", "brass", parent, uv_scale=0.45, smooth=True)


def _attach_cam_drum(ctx: kp.Ctx) -> None:
    """Gắn trống cam 12 chốt lớn + vành răng cam đứng làm con của CW_g_av lộ rõ trong hốc dưới đe."""
    av_gear = bpy.data.objects.get("CW_g_av")
    if av_gear is None:
        return
    bm = bmesh.new()
    r_d = 0.34
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=r_d, radius2=r_d, depth=0.22)
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        px, py = (r_d + 0.055) * math.cos(ang), (r_d + 0.055) * math.sin(ang)
        m_p = Matrix.Translation((px, py, 0.0)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.030, radius2=0.022, depth=0.12, matrix=m_p)

    # Bánh cam đứng (vertical spoked cam wheel Ø 0.54 m) ở khoang dưới của hốc rễ đe như concept Clockwork
    v_center = Vector((0.0, -0.10, -0.22))
    m_v = Matrix.Translation(v_center) @ Matrix.Rotation(math.pi / 2, 4, "X")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.26, radius2=0.26, depth=0.09, matrix=m_v)
    for t_i in range(16):
        ta = 2.0 * math.pi * t_i / 16.0
        tc = v_center + Vector((0.28 * math.cos(ta), 0.0, 0.28 * math.sin(ta)))
        bmesh.ops.create_cube(bm, size=0.055, matrix=Matrix.Translation(tc) @ Matrix.Rotation(ta, 4, "Y"))

    kp._finish(ctx, bm, "CW_cd_hammer_drum", "brass", av_gear, uv_scale=0.5, smooth=True)


def build(scene, root, mech, raw: dict) -> dict[str, bpy.types.Object]:
    """Entry point cho `assemble_mechanism_glb.py`."""
    ctx = kp.Ctx(scene=scene, mats=_clockwork_materials(kp.build_materials()))
    arch = kp.group(ctx, "CW_architecture", root)

    # 1. Dựng nền/cầu thang/sông/thuyền/máng tôi rồi thay đất đá bằng hộp thép tán đinh ấm sáng 2 hốc mở cao 2.28 m
    kp.build_embankment_stairs_and_river(ctx, arch)
    _purge_replaced(scene)
    _build_riveted_steel_base_with_bays(ctx, arch)
    kp.build_boat_and_quench_trough(ctx, arch)

    # 2. Hai lán cột ống thép cao thoáng + vách cửa chớp đồng + mái đồng mờ ấm không bóng gương
    kp.build_forge_sheds(ctx, arch, wall_mat="louver_bronze", post_mat="steel_pipe", roof_mat_override="copper_roof_matte")
    _build_louver_walls_and_pipe_columns(ctx, arch)

    # 3. Đe sắt phóng lớn ~1.5× + lò vòm đồng phóng lớn ~1.45× mở hốc nồi nấu + cây me thân đồng lá xanh tự nhiên
    kp.build_furnace_anvil_and_props(ctx, arch, dome_mat="copper_dome", cut_crucible_bay=True)
    kp.build_tamarind_tree(ctx, arch, bark_mat_override="tree_bronze")
    _build_tree_bronze_collars(ctx, arch)

    # 4. Khoét khung đồng dưới đe + búa máy tay đòn, chồng 6 đĩa nồi nấu xoay, con lắc, trống cam & nâng sáng bánh răng đồng
    hammer_ob = _convert_anvil_stump_to_open_bronze_frame_and_hammer(ctx, arch, root, raw)
    crucible_ob = _build_furnace_clockwork_trim_and_crucible(ctx, arch, root, raw)
    pendulum_ob = _build_pendulum(ctx, root, raw)
    _attach_cam_drum(ctx)
    _upgrade_gear_brass_visibility(ctx)

    return {
        "pendulum": pendulum_ob,
        "trip_hammer": hammer_ob,
        "crucible_stack": crucible_ob,
    }
