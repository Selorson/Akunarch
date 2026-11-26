"""
Bộ phận riêng của Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi (A5 `sky-sanctum-spire`) BẢN CƠ KHÍ —
động cơ chung `assemble_mechanism_glb.py` tự gọi `build(scene, root, mech, raw)`.

Đối chiếu 1:1 với `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_a5_sky_archipelago_clockwork_hero.jpg`
và đặc tả `E:\\Akunarch\\docs\\p_all\\wave2_design.md` (mục A5):
  - Tái sử dụng `monuments/sky_sanctum_spire_parts.py` với vật liệu đá đa diện tối, đồng cổ, đồng vàng sáng, vàng lá bonsai.
  - Bỏ tường trắng & cửa sổ tháp (`SSS_tower_walls`), sàn đá (`SSS_plaza_stone`), bậc thềm che bánh răng (`SSS_tower_dais`),
    bệ đá vuông che bánh răng obelisk (`SSS_obelisk_0..3_base`), lan can đá 3 cầu (`SSS_bridge_0..2_parapet`) và 6 mây mềm (`SSS_cloud_0..5`).
  - Khoét hốc đá phẳng tại mặt vách tiền cảnh (−45°) để lộ trọn 100% đại bánh răng nan hoa `CW_g_face` (72T, Ø 5,92 m) trong vành đồng tán đinh `CW_cliff_wheel_frame`.
  - Sàn rãnh đồng `CW_brass_deck` hạ thấp lòng rãnh để lộ rõ vành răng kép đồng vàng `CW_g_tr` (160T, Ø 10,5 m) + 4 bánh chân obelisk `CW_g_ob1..4` (24T, Ø 1,69 m).
  - Thêm lồng tháp 8 trụ đồng + vòm nhọn (`CW_tower_cage`), trục vít xoắn ốc kép quay tại chỗ (`CW_helical_screw`),
    giàn thép/đồng dọc 3 cầu (`CW_bridge_truss_0..2`), 6 cụm mây cuộn bạc viền đồng tĩnh (`CW_scroll_cloud_0..5`),
    con lắc (`CW_pendulum`) và khung đỡ bộ máy (`CW_movement_frame`).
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
import sky_sanctum_spire_parts as sss  # noqa: E402

MM = 0.001

DROP = (
    ["SSS_tower_walls", "SSS_plaza_stone", "SSS_tower_dais"]
    + [f"SSS_obelisk_{i}_base" for i in range(4)]
    + [f"SSS_bridge_{i}_parapet" for i in range(3)]
    + [f"SSS_cloud_{i}" for i in range(6)]
)


def materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    dark_rock = ph(
        "SSS_cw_dark_rock",
        "rock_face_03",
        base_override_linear=(0.18, 0.14, 0.11),
        metallic=0.30,
        rough_scale=0.76,
        contrast=1.55,
        ao_strength=0.68,
    )
    bronze_dark = ph(
        "SSS_cw_bronze_dark",
        "rusty_metal_04",
        base_override_linear=(0.28, 0.20, 0.11),
        metallic=0.80,
        rough_scale=0.62,
        contrast=1.45,
        ao_strength=0.65,
    )
    bronze_plate = ph(
        "SSS_cw_bronze_plate",
        "metal_plate_02",
        base_override_linear=(0.40, 0.30, 0.16),
        metallic=0.78,
        rough_scale=0.50,
        contrast=1.35,
    )
    brass_gold = ph(
        "SSS_cw_brass_gold",
        "metal_plate_02",
        base_override_linear=(0.78, 0.58, 0.22),
        metallic=0.78,
        rough_scale=0.38,
        contrast=1.22,
        ao_strength=0.55,
    )
    obelisk_slate = ph(
        "SSS_cw_obelisk_slate",
        "metal_plate_02",
        base_override_linear=(0.34, 0.36, 0.40),
        metallic=0.68,
        rough_scale=0.46,
        contrast=1.25,
    )
    silver_cloud = ph(
        "SSS_cw_silver_cloud",
        "metal_plate_02",
        base_override_linear=(0.80, 0.82, 0.86),
        metallic=0.65,
        rough_scale=0.38,
        contrast=1.12,
    )
    gold_foliage = ph(
        "SSS_cw_gold_foliage",
        "rusty_metal_03",
        base_override_linear=(0.82, 0.64, 0.26),
        metallic=0.72,
        rough_scale=0.44,
        contrast=1.20,
    )
    chain_steel = ph(
        "SSS_cw_chain_steel",
        "metal_plate_02",
        base_override_linear=(0.36, 0.30, 0.22),
        metallic=0.76,
        rough_scale=0.46,
    )
    iron_dark = ph(
        "SSS_cw_iron",
        "metal_plate_02",
        base_override_linear=(0.14, 0.15, 0.17),
        metallic=0.82,
        rough_scale=0.56,
    )
    ruby = ph(
        "SSS_cw_ruby",
        "metal_plate_02",
        base_override_linear=(0.48, 0.03, 0.06),
        metallic=0.25,
        rough_scale=0.25,
    )
    return {
        "cliff_rock": dark_rock,
        "moss_top": bronze_plate,
        "white_stone": obelisk_slate,
        "white_trim": brass_gold,
        "plaza_stone": bronze_plate,
        "stone_trim": brass_gold,
        "brass_gold": brass_gold,
        "bronze_ring": bronze_plate,
        "wood_door": bronze_dark,
        "sail_canvas": silver_cloud,
        "iron_chain": chain_steel,
        "window_glass": iron_dark,
        "ivory_bark": bronze_dark,
        "ivory_leaf": gold_foliage,
        "cloud": silver_cloud,
        "rainbow_crystal": sss._build_rainbow_crystal_material("SSS_cw_rainbow_crystal_mat", emit_strength=0.58),
        "silver_cloud": silver_cloud,
        "iron": iron_dark,
        "ruby": ruby,
    }


def _drop(name: str):
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise KeyError(f"Không tìm thấy '{name}' để bỏ trong bản cơ khí.")
    for ch in list(ob.children_recursive):
        bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(ob, do_unlink=True)


def _mm(v) -> Vector:
    return Vector(v) * MM


def _carve_front_cliff_pocket_for_wheel(wheel_z: float = -5.50, pocket_r: float = 3.46, max_u_inside: float = 9.48) -> None:
    """Khoét hốc đá phẳng tại mặt vách trước (−45°) trên mesh `SSS_main_island` để bánh nan `CW_g_face` lộ trọn 100%."""
    isl = bpy.data.objects.get("SSS_main_island")
    if isl is None or isl.type != "MESH":
        return
    bpy.context.view_layer.update()
    mw = isl.matrix_world.copy()
    inv_mw = mw.inverted()
    inv_s2 = 0.7071067811865475
    changed = False
    for v in isl.data.vertices:
        w = mw @ v.co
        # Trục pháp tuyến vách trước u = (+X, -Y)/sqrt(2), trục ngang vách p = (+X, +Y)/sqrt(2)
        u = (w.x - w.y) * inv_s2
        if u <= max_u_inside:
            continue
        p = (w.x + w.y) * inv_s2
        d_rad = math.hypot(p, w.z - wheel_z)
        if d_rad <= pocket_r:
            u_new = max_u_inside
        elif d_rad < pocket_r + 0.65:
            t = (d_rad - pocket_r) / 0.65
            u_lim = max_u_inside + t * (u - max_u_inside)
            u_new = min(u, u_lim)
        else:
            continue
        wx_new = (u_new + p) * inv_s2
        wy_new = (p - u_new) * inv_s2
        v.co = inv_mw @ Vector((wx_new, wy_new, w.z))
        changed = True
    if changed:
        isl.data.update()


def build_tower_cage(ctx: sss.Ctx, parent) -> bpy.types.Object:
    """Lồng 8 trụ đồng vàng sáng mở thoáng + vòm đồng Gothic trên mỗi ô + thanh giằng chéo chữ X thay tường trắng."""
    g = sss.group(ctx, "CW_tower_cage", parent)
    rot8 = math.radians(22.5)
    r_cage = sss.TOWER_R - 0.16
    for k in range(8):
        a0 = rot8 + k * math.pi / 4
        a1 = rot8 + (k + 1) * math.pi / 4
        p0 = Vector((r_cage * math.cos(a0), r_cage * math.sin(a0), 0.0))
        p1 = Vector((r_cage * math.cos(a1), r_cage * math.sin(a1), 0.0))
        col = sss.prism(ctx, f"CW_cage_col_{k}", 8, 0.22, sss.Z_DAIS_TOP - 0.15, sss.Z_T2_TOP, "brass_gold", g, rot=a0, bevel=0.012)
        col.location = (p0.x, p0.y, 0.0)
        # Vòm nhọn đồng nối đỉnh từng ô tầng 1 và tầng 2 đúng concept cơ khí
        mid_xy = (p0 + p1) * 0.5
        face_ang = math.atan2(mid_xy.y, mid_xy.x)
        bay_w = (p1 - p0).length
        for tier_idx, z_top_arch in enumerate((7.85, 15.25)):
            bm_a = bmesh.new()
            outer_a = sss._pointed_lancet_profile(bay_w * 0.48, -1.25, -0.55, 0.0, n_arc=6)
            inner_a = sss._pointed_lancet_profile(bay_w * 0.40, -1.25, -0.60, -0.22, n_arc=6)
            sss._extrude_yz_ring(bm_a, outer_a, inner_a, -0.10, 0.10)
            sss._finish(ctx, bm_a, f"CW_cage_arch_{k}_{tier_idx}", "brass_gold", g, uv_scale=0.45,
                        location=(mid_xy.x, mid_xy.y, z_top_arch), rotation=(0.0, 0.0, face_ang))
        # Thanh giằng mảnh tầng 2 (giữ tầng 1 thoáng để lộ con lắc, Khối tim H & chân vít xoắn)
        for pa, pb, tag in ((Vector((p0.x, p0.y, 8.4)), Vector((p1.x, p1.y, 14.0)), "A"),
                            (Vector((p1.x, p1.y, 8.4)), Vector((p0.x, p0.y, 14.0)), "B")):
            mid = (pa + pb) * 0.5
            d = pb - pa
            br = sss.box(ctx, f"CW_cage_brace_{k}_{tag}", tuple(mid), (0.06, 0.06, d.length), "bronze_ring", g, bevel=0.008)
            br.rotation_euler = d.to_track_quat("Z", "Y").to_euler("XYZ")
    return g


def build_helical_screw(ctx: sss.Ctx, parent) -> bpy.types.Object:
    """Trục vít xoắn ốc kép bằng đồng vàng sáng (`CW_helical_screw`, z = 2.4 .. 15.0 m) quay tại chỗ quanh s_main."""
    g = sss.group(ctx, "CW_helical_screw", parent)
    g.rotation_mode = "QUATERNION"
    bm = bmesh.new()
    z0, z1 = 2.40, 15.00
    n_steps = 96
    turns = 4.5
    r_in, r_out = 0.24, 1.32
    for strand in (0.0, math.pi):
        rows = []
        for i in range(n_steps + 1):
            f = i / n_steps
            zz = z0 + (z1 - z0) * f
            ang = strand + f * turns * 2.0 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)
            pts = [
                (r_in * ca, r_in * sa, zz - 0.08),
                (r_out * ca, r_out * sa, zz - 0.05),
                (r_out * ca, r_out * sa, zz + 0.05),
                (r_in * ca, r_in * sa, zz + 0.08),
            ]
            rows.append([bm.verts.new(p) for p in pts])
        bm.faces.new(list(reversed(rows[0])))
        bm.faces.new(rows[-1])
        for i in range(n_steps):
            for j in range(4):
                jn = (j + 1) % 4
                bm.faces.new([rows[i][j], rows[i + 1][j], rows[i + 1][jn], rows[i][jn]])
    sss._finish(ctx, bm, "CW_helical_screw_mesh", "brass_gold", g, uv_scale=0.5, smooth=True)
    return g


def build_brass_deck_and_cliff_frame(ctx: sss.Ctx, parent) -> bpy.types.Object:
    """Sàn rãnh lộ rõ vành răng kép `g_tr` 160T + 4 bánh chân obelisk `g_ob1..4` 24T, và vành đồng đại bánh răng vách trước `g_face`."""
    g = sss.group(ctx, "CW_brass_deck", parent)

    # 1. Đáy rãnh tối (z = 0.28 m) dưới vành bánh răng để tạo tương phản sắc nét làm nổi răng đồng vàng
    sss.prism(ctx, "CW_gear_pit_floor", 48, 7.25, -0.16, 0.28, "iron", g, r_in=3.10, bevel=0.015)

    # 2. Vành sàn ngoài rìa đảo chính (r = 7.05 .. 10.30 m, thấp ở z = 0.22 m để không che 4 bánh g_ob1..4 ở z = 0.78 m)
    sss.prism(ctx, "CW_deck_plate_outer", 48, 9.85, -0.14, 0.20, "plaza_stone", g, r_in=7.02, bevel=0.02)
    sss.prism(ctx, "CW_deck_rim_brass", 48, 10.32, -0.18, 0.28, "brass_gold", g, r_in=9.76, bevel=0.02)

    # 3. Hai bậc vành đồng vàng sáng bên trong vành răng g_tr (r < 4.78 m, thấp hơn mặt trên g_tr ở z = 0.89 m)
    sss.prism(ctx, "CW_inner_step_0", 48, 4.76, 0.28, 0.50, "bronze_ring", g, r_in=3.20, bevel=0.015)
    sss.prism(ctx, "CW_inner_step_1", 48, 4.25, 0.50, 0.70, "brass_gold", g, r_in=2.75, bevel=0.015)

    # 4. Bốn lối đi lát đồng dẫn từ 3 cầu & cầu thang trước vào tháp (nằm ở 0°, 90°, 180°, -90°, tránh hoàn toàn 4 góc obelisk ±45°/±135°)
    for w_i, ang_deg in enumerate((0.0, 90.0, 180.0, -90.0)):
        aw = math.radians(ang_deg)
        nx, ny = math.cos(aw), math.sin(aw)
        sss.box(ctx, f"CW_radial_walk_{w_i}", (7.95 * nx, 7.95 * ny, 0.24), (3.10, 2.55, 0.16),
                "bronze_ring", g, rot=(0.0, 0.0, aw), bevel=0.015)

    # 5. Bốn cổ trụ bát giác đồng thau gọn (Ø 0.88 m, cao trên mặt bánh g_ob ở z = 0.86 .. 1.05 m) đỡ thân 4 obelisk
    for idx, ang_deg in enumerate((-45.0, 45.0, 135.0, -135.0)):
        ao = math.radians(ang_deg)
        ox, oy = sss.OBELISK_R * math.cos(ao), sss.OBELISK_R * math.sin(ao)
        col_ob = sss.prism(ctx, f"CW_obelisk_collar_{idx}", 8, 0.52, 0.86, 1.08, "brass_gold", g, rot=ao + math.pi / 8, bevel=0.015)
        col_ob.location = (ox, oy, 0.0)
        # Viền rãnh tròn đồng bao ngoài mỗi bánh răng chân obelisk (r_in = 0.92 m > r_outer 0.845 m của g_ob)
        pit_rim = sss.prism(ctx, f"CW_obelisk_pit_rim_{idx}", 32, 1.12, 0.20, 0.42, "brass_gold", g, r_in=0.92, bevel=0.012)
        pit_rim.location = (ox, oy, 0.0)

    # 6. Khung hốc đồng vàng sáng + đĩa nền tối tôn trọn đại bánh răng nan hoa g_face (72T, Ø 5,92 m) ở mặt vách trước (−45°)
    fw = sss.group(ctx, "CW_cliff_wheel_frame", g)
    ang_f = math.radians(-45.0)
    inv_s2 = 0.7071067811865475
    # Đĩa nền đồng sẫm ở đáy hốc (u = 9.66 m) để 5 nan hoa đồng sáng nổi bật rõ rệt
    back_disc = sss.prism(ctx, "CW_cliff_wheel_backplate", 48, 3.16, -0.14, 0.14, "wood_door", fw, bevel=0.02)
    back_disc.location = (9.66 * inv_s2, -9.66 * inv_s2, -5.50)
    back_disc.rotation_euler = (math.pi / 2, 0.0, ang_f + math.pi / 2)

    # Vành bezel đồng vàng tán đinh ôm sát chu vi bánh g_face (u = 9.55 .. 10.42 m, r_in = 3.00 m > r_outer 2.96 m)
    ring_bezel = sss.prism(ctx, "CW_cliff_wheel_bezel", 48, 3.52, -0.44, 0.44, "brass_gold", fw, r_in=3.00, bevel=0.025)
    ring_bezel.location = (9.98 * inv_s2, -9.98 * inv_s2, -5.50)
    ring_bezel.rotation_euler = (math.pi / 2, 0.0, ang_f + math.pi / 2)

    # Hai đai đồng vàng ngang bó quanh thân chóp đá dưới bánh xe đúng concept cơ khí
    sss.prism(ctx, "CW_island_girdle_upper", 48, 8.65, -8.55, -8.15, "brass_gold", fw, r_in=7.45, bevel=0.02)
    sss.prism(ctx, "CW_island_girdle_lower", 48, 8.05, -9.45, -9.10, "bronze_ring", fw, r_in=6.85, bevel=0.02)
    return g


def build_bridge_trusses(ctx: sss.Ctx, parent) -> bpy.types.Object:
    """Giàn đồng/thép hai bên 3 cầu nối đảo vệ tinh + giàn lan can cầu cạn bến tàu."""
    g = sss.group(ctx, "CW_bridge_trusses", parent)
    for idx, (_tag, ang_deg, rad, z_top, diam, _dep) in enumerate(sss.SAT_ISLANDS):
        tg = sss.group(ctx, f"CW_bridge_truss_{idx}", g)
        a = math.radians(ang_deg)
        nx, ny = math.cos(a), math.sin(a)
        tx, ty = -ny, nx
        r_s, r_e = 9.35, rad - diam * 0.44
        z_s, z_e = sss.Z_DECK + 0.14, z_top + 0.05
        span = r_e - r_s
        slope = -math.atan2(z_e - z_s, span)
        rm = 0.5 * (r_s + r_e)
        zm = 0.5 * (z_s + z_e)
        for sgn, side in ((-1, "L"), (1, "R")):
            px, py = rm * nx + sgn * 1.16 * tx, rm * ny + sgn * 1.16 * ty
            sss.box(ctx, f"CW_truss_{idx}_top_{side}", (px, py, zm + 0.72), (span, 0.12, 0.12),
                    "brass_gold", tg, rot=(0.0, slope, a), bevel=0.01)
            sss.box(ctx, f"CW_truss_{idx}_bot_{side}", (px, py, zm + 0.16), (span, 0.14, 0.14),
                    "bronze_ring", tg, rot=(0.0, slope, a), bevel=0.01)
            for p_i in range(7):
                fp = (p_i + 0.5) / 7.0
                rp = r_s + span * fp
                zp = z_s + (z_e - z_s) * fp + 0.44
                sss.box(ctx, f"CW_truss_{idx}_post_{side}_{p_i}",
                        (rp * nx + sgn * 1.16 * tx, rp * ny + sgn * 1.16 * ty, zp),
                        (0.09, 0.09, 0.58), "brass_gold", tg, rot=(0.0, 0.0, a))
    # Tay vịn đồng vàng dọc hai bên cầu cạn bến phi thuyền
    for sgn, side in ((-1, "L"), (1, "R")):
        sss.box(ctx, f"CW_viaduct_rail_{side}", (sgn * 1.46, -17.35, -1.52), (0.14, 8.60, 0.14), "brass_gold", g, bevel=0.01)
    return g


def build_scroll_clouds(ctx: sss.Ctx, parent) -> bpy.types.Object:
    """6 cụm mây cuộn bạc viền đồng tĩnh (`CW_scroll_cloud_0..5`) đúng concept bản cơ khí."""
    g = sss.group(ctx, "CW_scroll_clouds", parent)
    cloud_specs = [
        (-1.5, -16.0, -8.5, 1.55, -38.0),
        (5.5, -9.2, -10.8, 1.25, -52.0),
        (-16.5, -3.8, -3.6, 1.20, -25.0),
        (4.2, 13.8, -4.2, 1.22, -45.0),
        (15.5, -3.4, -7.8, 1.18, -40.0),
        (-0.5, -4.2, -13.5, 1.35, -48.0),
    ]
    for ci, (cx, cy, cz, sc, rot_deg) in enumerate(cloud_specs):
        cg = sss.group(ctx, f"CW_scroll_cloud_{ci}", g)
        lobes = [(-1.55, -0.05, 1.02), (0.0, 0.38, 1.45), (1.55, -0.08, 1.08), (-0.72, -0.38, 0.78), (0.82, -0.32, 0.82)]
        for li, (lx, lz, lr) in enumerate(lobes):
            disc = sss.prism(ctx, f"CW_scloud_{ci}_body_{li}", 28, lr * sc, -0.14 * sc, 0.14 * sc, "silver_cloud", cg, bevel=0.02)
            disc.location = (lx * sc, 0.0, lz * sc)
            disc.rotation_euler = (math.pi / 2, 0.0, 0.0)
            rim = sss.prism(ctx, f"CW_scloud_{ci}_rim_{li}", 28, (lr + 0.11) * sc, -0.18 * sc, 0.18 * sc,
                            "brass_gold", cg, r_in=(lr - 0.06) * sc, bevel=0.015)
            rim.location = (lx * sc, 0.0, lz * sc)
            rim.rotation_euler = (math.pi / 2, 0.0, 0.0)
        cg.location = (cx, cy, cz)
        cg.rotation_euler = (0.0, 0.0, math.radians(rot_deg) + math.pi / 2)
    return g


def build_pendulum(ctx: sss.Ctx, parent, pivot: Vector) -> bpy.types.Object:
    g = sss.group(ctx, "CW_pendulum", parent)
    g.rotation_mode = "QUATERNION"
    L = 1.65
    sss.box(ctx, "CW_pendulum_rod", (pivot.x, pivot.y, pivot.z - L * 0.5), (0.06, 0.06, L), "iron", g, bevel=0.008)
    bob = sss.prism(ctx, "CW_pendulum_bob", 24, 0.34, -0.09, 0.09, "brass_gold", g, bevel=0.02)
    bob.location = (pivot.x, pivot.y, pivot.z - L)
    bob.rotation_euler = (math.pi / 2, 0.0, 0.0)
    for sgn in (-1, 1):
        sss.box(ctx, f"CW_anchor_arm_{'LR'[sgn > 0]}",
                (pivot.x + sgn * 0.18, pivot.y + 0.18, pivot.z - 0.16),
                (0.40, 0.05, 0.06), "iron", g, rot=(0.0, sgn * math.radians(28.0), 0.0))
    return g


def build_movement_frame(ctx: sss.Ctx, parent, raw: dict) -> bpy.types.Object:
    g = sss.group(ctx, "CW_movement_frame", parent)
    sss.box(ctx, "CW_frame_beam_top", (-0.45, -1.10, 2.88), (2.3, 0.14, 0.14), "brass_gold", g)
    sss.box(ctx, "CW_frame_beam_bot", (-0.45, -1.10, 0.85), (2.3, 0.14, 0.14), "brass_gold", g)
    for idx, x in enumerate((-1.45, 0.55)):
        sss.box(ctx, f"CW_frame_post_{idx}", (x, -1.10, 1.86), (0.14, 0.14, 2.15), "brass_gold", g)
    for sid in ("s_esc", "s_t1", "s_tr_in", "s_main"):
        s = next(x for x in raw["shafts"] if x["id"] == sid)
        p = _mm(s["origin"])
        jw = sss.prism(ctx, f"CW_jewel_{sid}", 16, 0.09, -0.05, 0.05, "ruby", g, bevel=0.01)
        jw.location = (p.x, p.y, p.z)
    return g


def _upgrade_gear_brass_visibility(ctx: sss.Ctx) -> None:
    """Chuyển vật liệu đồng của toàn bộ bánh răng `CW_g_*` sang đồng vàng sáng (`metallic = 0.78`) để không bị tối xỉn trên nền đêm."""
    bright_brass = ctx.mats["brass_gold"]
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name.startswith("CW_g_"):
            for i, slot in enumerate(ob.data.materials):
                if slot is not None and slot.name == "CW_brass":
                    ob.data.materials[i] = bright_brass

    # Thêm vành đồng trong xoay liền khối cùng `CW_g_tr` để tạo hiệu ứng vành răng kép đồng vàng rực rỡ quanh chân tháp
    g_tr_ob = bpy.data.objects.get("CW_g_tr")
    if g_tr_ob is not None:
        inner_track = sss.prism(ctx, "CW_g_tr_inner_track", 64, 4.96, -0.09, 0.09, "brass_gold", g_tr_ob, r_in=4.74, bevel=0.015)
        inner_track.location = (0.0, 0.0, 0.0)


def build(scene, root, mech, raw) -> dict[str, bpy.types.Object]:
    ctx = sss.Ctx(scene, materials())
    monument = sss.group(ctx, "CW_monument", root)

    sss.build_islands_and_clouds(
        ctx, monument, monument, island_rock_override="cliff_rock", bonsai_leaf_override="ivory_leaf"
    )
    sss.build_plaza_and_obelisks(ctx, monument)
    sss.build_bridges_dock_and_airship(ctx, monument, monument)
    sss.build_octagonal_tower(ctx, monument)
    sss.build_armillary_and_crystal(ctx, monument)

    for name in DROP:
        _drop(name)

    _carve_front_cliff_pocket_for_wheel(wheel_z=-5.50, pocket_r=3.46, max_u_inside=9.48)
    build_tower_cage(ctx, monument)
    build_brass_deck_and_cliff_frame(ctx, monument)
    build_bridge_trusses(ctx, monument)
    build_scroll_clouds(ctx, monument)
    build_movement_frame(ctx, monument, raw)
    _upgrade_gear_brass_visibility(ctx)

    # Tách 5 vòng hỗn thiên nghi sang dưới `root` với chế độ QUATERNION để xoay mượt đa trục
    bpy.context.view_layer.update()
    parts: dict[str, bpy.types.Object] = {}
    for i in range(5):
        ob = bpy.data.objects[f"SSS_arm_ring_{i}"]
        mw = ob.matrix_world.copy()
        ob.parent = root
        ob.rotation_mode = "QUATERNION"
        ob.matrix_world = mw
        parts[f"arm_ring_{i}"] = ob

    motion_by_part = {m["part"]: m for m in raw.get("motions", [])}
    parts["pendulum"] = build_pendulum(ctx, root, _mm(motion_by_part["pendulum"]["pivot_mm"]))
    parts["helical_screw"] = build_helical_screw(ctx, root)
    return parts
