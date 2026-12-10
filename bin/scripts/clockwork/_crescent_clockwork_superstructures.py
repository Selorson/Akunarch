r"""
Cơ Cấu Thượng Tầng Siêu Cơ Khí Cho A4 Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới
(`_crescent_clockwork_superstructures.py` — Bản `v4` thực thi trọn vẹn 4 hạng mục tinh chỉnh của tác giả):
1. `build_four_tier_rotating_ward_altar`:
   - Đài Phong Ấn 4 Tầng Kết Giới Cơ Khí xoay ngược chiều nhau quanh Trục Vít Xoắn Đôi Trung Tâm (`CW_center_worm_shaft`),
     phân tầng cao độ chuẩn xác không va chạm với 4 vành bánh răng hành tinh (`g_plan_ring_0..3`).
   - Đã xóa triệt để cầu phụ số 2 phía Đông Nam (`CW_bridge_armor_se` — Điểm 2) và khép liền mạch lan can ngoài Vành Hành Lang
     `Ring 1` y như Bản thật; giữ duy nhất Cầu Vòm Cơ Khí Tây Bắc nối Cổng Hang (`CW_bridge_cave_nw`).
2. `build_mechanical_escalators` & `eval_escalator_tread_pose`:
   - Thiết kế mới hoàn toàn 3 Cầu Thang Cuốn Cơ Khí Vòm Cao hướng tâm (`CW_escalator_radial_sw/nw/se`) và Thang Cuốn Bến Thuyền
     (`CW_escalator_dock_sw`) kèm dàn 59 bậc thang cuốn rãnh đồng–thép (`CW_esc_<id>_tread_*`) chạy vòng lặp băng chuyền đi lên liên tục
     khép kín chu kỳ `0,000 mm` giật, vọt cao hoàn toàn bên trên toàn bộ bánh răng hành tinh & thềm xoay (`0` giao cắt — Điểm 1).
3. `build_four_curved_auger_horns_and_stele`:
   - Xóa bỏ hoàn toàn 2 trụ thẳng Bắc/Nam và 4 cây trục thẳng phụ; cả 4 hướng chính `N (+90°), S (-90°), W (180°), E (0°)` đều là
     **Sừng Mũi Khoan Vít Xoắn Cong Hướng Tâm** đối xứng bậc 4 tuyệt đối (`horns_4fold_err_m <= 0,001 m` — Điểm 3), mỗi sừng gồm
     5 đốt mũi khoan 3 rãnh xoắn tích hợp vòng răng đồng & mạch cổ tự lục bảo (`CW_horn_{N,S,W,E}_sec_{0..4}`, `2-manifold` kín 100%)
     tự xoay ngược chiều nhau quanh tiếp tuyến đường cong!
   - Bệ Hộp Số Đông Bắc (`CW_stele_sanctuary_pedestal`) nâng Đại Bia Trăng Khuyết (`CW_crescent_stele`).
4. `build_clockwork_pines_and_pavilion_boat`:
   - 14 Cây Thông Cơ Khí Lá Đồng Vàng (`CW_pine_auger_0..13`) bám chuẩn sống vách lưỡi liềm mới và Thuyền Đình Đồng 2 Tầng Mái Đao
     (`CW_pavilion_boat`) kèm cặp Guồng Chèo Bánh Răng quay (`CW_boat_paddle_L/R`).
"""
from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import crescent_ward_altar_real_layout as lay
import crescent_ward_altar_real_parts as rp


def add_toothed_collar(
    g: rp.Geo,
    M: Matrix,
    r_root: float,
    r_tip: float,
    z0: float,
    z1: float,
    n_teeth: int,
    mat_gear: str = "brass_gold",
    mat_hub: str = "gunmetal",
) -> None:
    """Đúc vành đốt bánh răng đồng `2-manifold` kín 100% (`open_edges == 0`)."""
    n_seg = n_teeth * 4
    ring_bot = []
    ring_top = []
    for k in range(n_seg):
        ang = 2.0 * math.pi * k / n_seg
        sub = k % 4
        r = r_tip if sub in (1, 2) else r_root
        if sub in (1, 2):
            ang += (-0.018 if sub == 1 else 0.018) * (2.0 * math.pi / n_teeth)
        px, py = r * math.cos(ang), r * math.sin(ang)
        ring_bot.append(g.bm.verts.new(M @ Vector((px, py, z0))))
        ring_top.append(g.bm.verts.new(M @ Vector((px, py, z1))))

    for k in range(n_seg):
        kn = (k + 1) % n_seg
        g.face([ring_bot[k], ring_bot[kn], ring_top[kn], ring_top[k]], mat_gear)
    g.face(list(reversed(ring_bot)), mat_hub)
    g.face(ring_top, mat_hub)


def add_cyl_solid(
    g: rp.Geo,
    M: Matrix,
    r_bot: float,
    r_top: float,
    z0: float,
    z1: float,
    seg: int,
    mat_side: str,
    mat_cap: str | None = None,
) -> None:
    mc = mat_cap or mat_side
    rb = [
        g.bm.verts.new(M @ Vector((r_bot * math.cos(2.0 * math.pi * k / seg), r_bot * math.sin(2.0 * math.pi * k / seg), z0)))
        for k in range(seg)
    ]
    rt = [
        g.bm.verts.new(M @ Vector((r_top * math.cos(2.0 * math.pi * k / seg), r_top * math.sin(2.0 * math.pi * k / seg), z1)))
        for k in range(seg)
    ]
    for k in range(seg):
        kn = (k + 1) % seg
        g.face([rb[k], rb[kn], rt[kn], rt[k]], mat_side)
    g.face(list(reversed(rb)), mc)
    g.face(rt, mc)


def add_helical_auger_drill(
    g: rp.Geo,
    M_base: Matrix,
    length: float,
    r_core: float,
    r_flute: float,
    n_turns: float = 6.0,
    n_slices: int = 72,
    seg: int = 22,
    mat_flute: str = "brass_gold",
    mat_core: str = "gunmetal",
    gear_node_fracs: tuple[float, ...] = (),
    taper_tip: bool = True,
) -> None:
    """Đúc thân mũi khoan / trục vít xoắn đôi 2 rãnh (`2-manifold` kín 100%, `open_edges == 0`)."""
    rings = []
    flute_flags = []
    for iz in range(n_slices + 1):
        t = iz / float(n_slices)
        z = length * t
        if not taper_tip:
            taper = 1.0
        elif t <= 0.80:
            taper = 1.0 - 0.16 * (t / 0.80)
        else:
            u_tip = (1.0 - t) / 0.20
            taper = 0.84 * max(0.04, u_tip ** 0.78)
        twist = 2.0 * math.pi * n_turns * t
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            c2 = math.cos(2.0 * (ang - twist))
            blade = (max(0.0, c2) ** 1.35) if (not taper_tip or iz < n_slices) else 0.0
            r = taper * (r_core + r_flute * blade)
            ring.append(g.bm.verts.new(M_base @ Vector((r * math.cos(ang), r * math.sin(ang), z))))
            f_row.append(blade > 0.28)
        rings.append(ring)
        flute_flags.append(f_row)

    for iz in range(n_slices):
        ra, rb = rings[iz], rings[iz + 1]
        fa, fb = flute_flags[iz], flute_flags[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            is_blade = (fa[k] and fa[kn]) or (fb[k] and fb[kn])
            g.face([ra[k], ra[kn], rb[kn], rb[k]], mat_flute if is_blade else mat_core)

    g.face(list(reversed(rings[0])), mat_core)
    g.face(rings[-1], mat_flute if taper_tip else mat_core)

    for fg in gear_node_fracs:
        zg = length * fg
        tap_g = 1.0 if not taper_tip else (1.0 - 0.16 * min(1.0, fg / 0.80))
        rg_in = tap_g * (r_core + r_flute * 0.92)
        rg_out = rg_in * 1.48
        add_toothed_collar(g, M_base, rg_in, rg_out, zg - 0.075, zg + 0.075, 16, "brass_gold", "gunmetal")


def _add_arc_rune_band(
    g: rp.Geo,
    r_mid: float,
    band_w: float,
    z_top: float,
    deg0: float,
    deg1: float,
    n_glyphs: int,
    seed_idx: int,
) -> None:
    """Khảm dải mặt ngọc lục bảo sẫm + chuỗi cổ tự phát sáng `emerald_rune_glow` dọc cung tròn."""
    n_seg = max(12, int(round((deg1 - deg0) / 4.0)))
    rp._append_annular_arc_prism(
        g,
        0.0,
        0.0,
        deg0,
        deg1,
        n_seg,
        r_in_fn=lambda _d, _t: r_mid - band_w * 0.5,
        r_out_fn=lambda _d, _t: r_mid + band_w * 0.5,
        z_bot_val=z_top - 0.04,
        z_top_fn=lambda _x, _y, _r, _t, _u: z_top + 0.024,
        top_mat_fn=lambda *_a: "jade_rune_channel",
        in_mat_key="brass_gold",
        out_mat_key="brass_gold",
        cap_mat_key="brass_gold",
        bot_mat_key="gunmetal",
        n_rad=1,
    )
    up_z = Vector((0.0, 0.0, 1.0))
    for gi, dg in enumerate(np.linspace(deg0 + 3.0, deg1 - 3.0, n_glyphs)):
        rad = math.radians(float(dg))
        er = Vector((math.cos(rad), math.sin(rad), 0.0))
        et = Vector((-er.y, er.x, 0.0))
        gp = er * r_mid + Vector((0.0, 0.0, z_top + 0.028))
        g.rune_glyph_3d(gp, et, er, up_z, half_u=band_w * 0.26, half_v=band_w * 0.30, idx=seed_idx + gi, stroke_w=0.024)


# ---------------- 1. Đài Phong Ấn 4 Tầng Kết Giới Xoay & Cầu Vòm Hang Tây Bắc ----------------

def build_four_tier_rotating_ward_altar(
    ctx: rp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> None:
    """Dựng Đài Phong Ấn 4 Tầng Kết Giới Cơ Khí (phân tầng không chạm với 4 vành bánh răng hành tinh):
    - `CW_center_worm_shaft`: Trục vít xoắn đôi đồng–thép chạy xuyên tâm giếng.
    - `CW_altar_tier_0` (`Ring 1`, `r = 10,82..12,92 m`, `z = 1,58..2,95 m`, trên `g_plan_ring_0` `z <= 1,50 m`): lắc hành tinh `±4,2°`,
      lan can ngoài khép liền mạch qua `-45°` (đã bỏ cầu phụ số 2 Đông Nam theo Điểm 2!).
    - `CW_altar_tier_1` (`T1`, `r = 7,05..8,88 m`, `z = 2,36..2,91 m`, dưới `g_plan_ring_1` `z >= 3,00 m`): xoay `-1` vòng/idle.
    - `CW_altar_tier_2` (`T2`, `r = 4,38..6,92 m`, `z = 3,38..3,68 m`, giữa `g_plan_ring_1` & `g_plan_ring_2`): xoay `+1` vòng/idle.
    - `CW_altar_tier_3` (`T3`, `apothem = 3,18..4,32 m`, `z = 4,41..4,62 m`, trên `g_plan_ring_3` `z <= 4,35 m`): xoay `-1` vòng/idle.
    - `CW_vortex_iris_outer` & `CW_vortex_iris_inner`: Mống mắt xoáy 2 tầng 16 lá đồng vàng xoay ngược chiều.
    - `CW_bridge_cave_nw`: Duy nhất Cầu Vòm Cơ Khí Tây Bắc `+135°` nối vào Cổng Hang."""

    # 0. Trục Vít Xoắn Đôi Trung Tâm (`CW_center_worm_shaft`)
    g_worm = rp.Geo(ctx.mats)
    add_helical_auger_drill(
        g_worm,
        Matrix.Translation((0.0, 0.0, -2.10)),
        length=6.48,
        r_core=0.38,
        r_flute=0.30,
        n_turns=9.0,
        n_slices=88,
        seg=24,
        mat_flute="brass_gold",
        mat_core="gunmetal",
        gear_node_fracs=(0.18, 0.42, 0.66, 0.86),
        taper_tip=True,
    )
    add_toothed_collar(g_worm, Matrix.Translation((0.0, 0.0, 3.35)), 0.58, 0.76, -0.09, 0.09, 18, "brass_gold", "ruby")
    worm_ob = g_worm.to_object("CW_center_worm_shaft", ctx.scene, parent=root, uv_scale=0.65, smooth=True)
    worm_ob.rotation_mode = "QUATERNION"

    # 1. TẦNG ĐÀI 0 (`CW_altar_tier_0`): Hai cung Hành Lang Cột Đồng Khuyết Mở 2 Bên (`z = 1.58..2.95 m`)
    t0_grp = bpy.data.objects.new("CW_altar_tier_0", None)
    t0_grp.rotation_mode = "QUATERNION"
    t0_grp.parent = root
    ctx.scene.collection.objects.link(t0_grp)

    g_t0 = rp.Geo(ctx.mats)
    # Khe Tây Nam (-150°..-120°, rộng 30°) dành chỗ cho Sảnh Chuyển Tiếp Thang Cuốn Bến -> Thang Cuốn Tâm mà không bao giờ chạm khi Ring 1 lắc ±4,2°!
    cw_r1_arcs = {
        "wnw": (72.0, 210.0),
        "se": (-120.0, 22.0),
    }
    for arc_key, (d0, d1) in cw_r1_arcs.items():
        n_th = max(36, int(round((d1 - d0) / 2.2)))
        rp._append_annular_arc_prism(
            g_t0,
            0.0,
            0.0,
            d0,
            d1,
            n_th,
            r_in_fn=lambda _dg, _th: 10.82,
            r_out_fn=lambda _dg, _th: 12.92,
            z_bot_val=1.58,
            z_top_fn=lambda _x, _y, _r, _t, _u: lay.Z_R1,
            top_mat_fn=lambda *_a: "steel_deck",
            in_mat_key="aged_bronze",
            out_mat_key="gunmetal",
            cap_mat_key="brass_warm",
            bot_mat_key="gunmetal",
            n_rad=2,
        )
        _add_arc_rune_band(
            g_t0, r_mid=11.87, band_w=1.32, z_top=lay.Z_R1,
            deg0=d0 + 1.5, deg1=d1 - 1.5, n_glyphs=18, seed_idx=10 if arc_key == "wnw" else 40,
        )

        # Hàng thức cột đồng thau + ô hốc tối + gờ răng đồng mặt ngoài (z >= 1.62 m để hở 12 cm phía trên g_plan_ring_0!)
        n_bays = max(14, int(round((d1 - d0) / 5.2)))
        for dg in np.linspace(d0 + 2.0, d1 - 2.0, n_bays):
            rad = math.radians(float(dg))
            er = Vector((math.cos(rad), math.sin(rad), 0.0))
            et = Vector((-er.y, er.x, 0.0))
            g_t0.box((er.x * 12.96, er.y * 12.96, 2.22), (0.12, 0.76, 1.04), "dark_recess", rz=rad)
            rad_p = math.radians(float(dg) + (d1 - d0) / (2.0 * n_bays))
            ep = Vector((math.cos(rad_p), math.sin(rad_p), 0.0))
            g_t0.box((ep.x * 13.00, ep.y * 13.00, 2.24), (0.20, 0.26, 1.18), "brass_warm", rz=rad_p)
            g_t0.box((er.x * 13.03, er.y * 13.03, 2.78), (0.24, 1.12, 0.18), "brass_gold", rz=rad)
            for di in (-0.34, 0.0, +0.34):
                pd = er * 13.05 + et * di + Vector((0.0, 0.0, 2.60))
                g_t0.box((pd.x, pd.y, pd.z), (0.16, 0.14, 0.14), "brass_gold", rz=rad)

        # Gờ lan can đồng viền trong & ngoài Ring 1:
        # - Viền trong (r = 10.98 m): chừa cửa ±15,5° tại +135° và -45° đón Thang Cuốn Hướng Tâm.
        # - Viền ngoài (r = 12.76 m): CHỈ chừa cửa ±14,0° tại +135° đón Cầu Vòm Hang Tây Bắc; KHÉP LIỀN MẠCH qua -45° (Điểm 2)!
        for is_outer, r_rail in ((False, 10.98), (True, 12.76)):
            n_rl = max(14, int(round((d1 - d0) / 4.2)))
            ds = np.linspace(d0 + 1.0, d1 - 1.0, n_rl + 1)
            gap_angles = (+135.0,) if is_outer else (+135.0, -45.0)
            gap_half_deg = 14.0 if is_outer else 15.5
            for i_r in range(n_rl):
                dm = 0.5 * (float(ds[i_r]) + float(ds[i_r + 1]))
                if any(abs(((dm - sd + 180.0) % 360.0) - 180.0) < gap_half_deg for sd in gap_angles):
                    continue
                ra, rb = math.radians(float(ds[i_r])), math.radians(float(ds[i_r + 1]))
                pa = Vector((r_rail * math.cos(ra), r_rail * math.sin(ra), lay.Z_R1 + 0.16))
                pb = Vector((r_rail * math.cos(rb), r_rail * math.sin(rb), lay.Z_R1 + 0.16))
                g_t0.beam(pa, pb, 0.18, 0.28, "brass_warm")
                g_t0.beam(pa + Vector((0.0, 0.0, 0.18)), pb + Vector((0.0, 0.0, 0.18)), 0.22, 0.08, "brass_gold")

    g_t0.to_object("CW_altar_tier_0_mesh", ctx.scene, parent=t0_grp, uv_scale=0.30)

    # 2. TẦNG ĐÀI 1 (`CW_altar_tier_1`): Vành Kết Giới Cấp 1 (`z = 2.36..2.91 m`, `-1` vòng/idle)
    t1_grp = bpy.data.objects.new("CW_altar_tier_1", None)
    t1_grp.rotation_mode = "QUATERNION"
    t1_grp.parent = root
    ctx.scene.collection.objects.link(t1_grp)

    g_t1 = rp.Geo(ctx.mats)
    rp._append_annular_arc_prism(
        g_t1, 0.0, 0.0, 0.0, 360.0, 96,
        r_in_fn=lambda _d, _t: 7.05,
        r_out_fn=lambda _d, _t: 8.88,
        z_bot_val=2.36,
        z_top_fn=lambda _x, _y, _r, _t, _u: lay.Z_T1 - 0.04,
        top_mat_fn=lambda *_a: "gunmetal",
        in_mat_key="aged_bronze",
        out_mat_key="brass_warm",
        cap_mat_key="brass_warm",
        bot_mat_key="gunmetal",
        n_rad=2,
    )
    _add_arc_rune_band(g_t1, r_mid=8.04, band_w=1.18, z_top=lay.Z_T1 - 0.04, deg0=0.0, deg1=356.0, n_glyphs=32, seed_idx=70)
    for k in range(24):
        ak = 2.0 * math.pi * k / 24.0
        px, py = 8.92 * math.cos(ak), 8.92 * math.sin(ak)
        g_t1.box((px, py, lay.Z_T1 - 0.18), (0.24, 0.42, 0.22), "brass_gold", rz=ak)
    g_t1.to_object("CW_altar_tier_1_mesh", ctx.scene, parent=t1_grp, uv_scale=0.32)

    # 3. TẦNG ĐÀI 2 (`CW_altar_tier_2`): Vành Kết Giới Cấp 2 (`z = 3.38..3.68 m`, `+1` vòng/idle)
    t2_grp = bpy.data.objects.new("CW_altar_tier_2", None)
    t2_grp.rotation_mode = "QUATERNION"
    t2_grp.parent = root
    ctx.scene.collection.objects.link(t2_grp)

    g_t2 = rp.Geo(ctx.mats)
    rp._append_annular_arc_prism(
        g_t2, 0.0, 0.0, 0.0, 360.0, 88,
        r_in_fn=lambda _d, _t: 4.38,
        r_out_fn=lambda _d, _t: 6.92,
        z_bot_val=3.38,
        z_top_fn=lambda _x, _y, _r, _t, _u: lay.Z_T2 - 0.06,
        top_mat_fn=lambda *_a: "steel_deck",
        in_mat_key="gunmetal",
        out_mat_key="brass_warm",
        cap_mat_key="brass_warm",
        bot_mat_key="gunmetal",
        n_rad=2,
    )
    _add_arc_rune_band(g_t2, r_mid=6.32, band_w=0.86, z_top=lay.Z_T2 - 0.06, deg0=0.0, deg1=355.0, n_glyphs=28, seed_idx=110)
    for k in range(20):
        ak = 2.0 * math.pi * k / 20.0
        px, py = 6.96 * math.cos(ak), 6.96 * math.sin(ak)
        g_t2.box((px, py, lay.Z_T2 - 0.18), (0.22, 0.36, 0.18), "brass_gold", rz=ak)
    g_t2.to_object("CW_altar_tier_2_mesh", ctx.scene, parent=t2_grp, uv_scale=0.34)

    # 4. TẦNG ĐÀI 3 (`CW_altar_tier_3`): Đài Bát Giác Khắc Cổ Tự Trung Tâm (`z = 4.41..4.62 m`, `-1` vòng/idle)
    t3_grp = bpy.data.objects.new("CW_altar_tier_3", None)
    t3_grp.rotation_mode = "QUATERNION"
    t3_grp.parent = root
    ctx.scene.collection.objects.link(t3_grp)

    outer_oct = lay.octagon_polygon(lay.A_OCT_OUT + 0.06)
    inner_oct = lay.octagon_polygon(lay.A_OCT_IN)
    rp._extrude_annular_polygon_solid(
        "CW_altar_tier_3_oct",
        outer_oct,
        inner_oct,
        4.41,
        lay.Z_OCT,
        top_key="brass_warm",
        outer_side_key="gunmetal",
        inner_side_key="brass_gold",
        bot_key="gunmetal",
        ctx=ctx,
        parent=t3_grp,
        uv_scale=0.32,
    )
    g_t3r = rp.Geo(ctx.mats)
    r_rim_mid = 0.5 * (lay.A_OCT_IN + lay.A_OCT_OUT + 0.06)
    side_len = 2.0 * r_rim_mid * math.tan(math.pi / 8.0)
    up_z = Vector((0.0, 0.0, 1.0))
    for k in range(8):
        rf = math.radians(45.0 * k)
        ef = Vector((math.cos(rf), math.sin(rf), 0.0))
        et = Vector((-ef.y, ef.x, 0.0))
        c_face = ef * r_rim_mid + Vector((0.0, 0.0, lay.Z_OCT + 0.018))
        g_t3r.box((c_face.x, c_face.y, c_face.z), (0.48, side_len * 0.90, 0.032), "jade_rune_channel", rz=rf)
        rc_v = (lay.A_OCT_OUT + 0.08) / math.cos(math.pi / 8.0)
        av = math.radians(22.5 + 45.0 * k)
        g_t3r.box((rc_v * math.cos(av), rc_v * math.sin(av), 4.52), (0.24, 0.24, 0.20), "brass_gold", rz=av)
        for gi in range(8):
            u_t = (gi - 3.5) * (side_len * 0.80 / 8.0)
            gp = c_face + et * u_t + Vector((0.0, 0.0, 0.012))
            g_t3r.rune_glyph_3d(gp, et, ef, up_z, half_u=0.095, half_v=0.135, idx=k * 5 + gi, stroke_w=0.022)
    g_t3r.to_object("CW_altar_tier_3_runes", ctx.scene, parent=t3_grp, uv_scale=0.55)

    # 5. Mống Mắt Xoáy Kép 16 Lá Đồng Vàng (`CW_vortex_iris_outer` & `CW_vortex_iris_inner`)
    for iris_name, r_in_b, r_out_b, z_hi, z_lo, n_bl, twist_s in (
        ("CW_vortex_iris_outer", 1.55, 3.12, 4.38, 3.68, 16, +1.25),
        ("CW_vortex_iris_inner", 0.74, 1.66, 3.64, 2.82, 14, -1.35),
    ):
        g_ir = rp.Geo(ctx.mats)
        add_toothed_collar(g_ir, Matrix.Translation((0.0, 0.0, z_lo)), r_in_b * 0.90, r_in_b * 1.02, -0.06, 0.06, 20, "brass_gold", "gunmetal")
        for bi in range(n_bl):
            a0 = 2.0 * math.pi * bi / n_bl
            n_s = 12
            v_top_a, v_top_b, v_bot_a, v_bot_b = [], [], [], []
            for ks in range(n_s + 1):
                f = ks / float(n_s)
                rr = r_in_b + (r_out_b - r_in_b) * f
                ang = a0 + twist_s * (1.0 - f)
                w_a = (math.pi / n_bl) * 1.16
                zt = z_lo + (z_hi - z_lo) * (f ** 0.76)
                zb = zt - 0.08
                v_top_a.append(g_ir.bm.verts.new((rr * math.cos(ang - w_a), rr * math.sin(ang - w_a), zt)))
                v_top_b.append(g_ir.bm.verts.new((rr * math.cos(ang + w_a), rr * math.sin(ang + w_a), zt - 0.03)))
                v_bot_a.append(g_ir.bm.verts.new((rr * math.cos(ang - w_a), rr * math.sin(ang - w_a), zb)))
                v_bot_b.append(g_ir.bm.verts.new((rr * math.cos(ang + w_a), rr * math.sin(ang + w_a), zb - 0.03)))
            mk = "brass_gold" if bi % 2 == 0 else "wave_brass"
            for ks in range(n_s):
                g_ir.face([v_top_a[ks], v_top_b[ks], v_top_b[ks + 1], v_top_a[ks + 1]], mk)
                g_ir.face([v_bot_b[ks], v_bot_a[ks], v_bot_a[ks + 1], v_bot_b[ks + 1]], "aged_bronze")
                g_ir.face([v_bot_a[ks], v_top_a[ks], v_top_a[ks + 1], v_bot_a[ks + 1]], mk)
                g_ir.face([v_top_b[ks], v_bot_b[ks], v_bot_b[ks + 1], v_top_b[ks + 1]], "aged_bronze")
            g_ir.face([v_bot_a[0], v_bot_b[0], v_top_b[0], v_top_a[0]], "gunmetal")
            g_ir.face([v_top_a[-1], v_top_b[-1], v_bot_b[-1], v_bot_a[-1]], mk)
        ir_ob = g_ir.to_object(iris_name, ctx.scene, parent=root, uv_scale=0.45, smooth=True)
        ir_ob.rotation_mode = "QUATERNION"

    # 6. Ống Giếng Lõi Cơ Khí Tĩnh (`r = 2.72..3.06 m < hub_in = 3.16 m`, `z = -1.26..3.60 m` => 0 giao cắt với mọi vành bánh răng!)
    g_st = rp.Geo(ctx.mats)
    rp._append_annular_arc_prism(
        g_st, 0.0, 0.0, 0.0, 360.0, 48,
        r_in_fn=lambda _d, _t: 2.72,
        r_out_fn=lambda _d, _t: 3.06,
        z_bot_val=-1.26,
        z_top_fn=lambda *_a: 3.60,
        top_mat_fn=lambda *_a: "gunmetal",
        in_mat_key="dark_recess",
        out_mat_key="aged_bronze",
        cap_mat_key="gunmetal",
        bot_mat_key="gunmetal",
        n_rad=1,
    )
    g_st.to_object("CW_altar_static_core", ctx.scene, parent=mon, uv_scale=0.32)

    # 7. Duy Nhất Cầu Vòm Thép–Đồng Tây Bắc (`+135°`, `CW_bridge_cave_nw`) Nối Vào Cổng Hang (ĐÃ XÓA `CW_bridge_armor_se`!)
    gb = rp.Geo(ctx.mats)
    th_nw = math.radians(+135.0)
    er = Vector((math.cos(th_nw), math.sin(th_nw), 0.0))
    et = Vector((-er.y, er.x, 0.0))
    r0, z0, r1, z1, zc, bw = 13.06, lay.Z_R1 + 0.14, 18.85, lay.Z_CAVE_FLOOR, 5.20, 2.34
    hw = bw * 0.5

    def _dz_nw(u_v: float) -> float:
        return z0 * (1.0 - u_v) + z1 * u_v + max(0.0, zc - 0.5 * (z0 + z1)) * math.sin(math.pi * u_v)

    # Trụ mố cầu ngoài vành g_plan_ring_0 (r = 13.72 m > 13.37 m => 0 giao cắt với g_plan_ring_0 & CW_altar_tier_0!)
    for sgn in (-1.0, +1.0):
        pp_nw = er * 13.72 + et * (sgn * 0.88)
        add_cyl_solid(gb, Matrix.Translation((pp_nw.x, pp_nw.y, 0.0)), 0.26, 0.24, -1.25, 3.05, 12, "gunmetal")
        add_toothed_collar(gb, Matrix.Translation((pp_nw.x, pp_nw.y, 1.85)), 0.25, 0.34, -0.08, 0.08, 14, "brass_gold", "gunmetal")

    n_seg = 18
    for i in range(n_seg):
        u0, u1 = i / float(n_seg), (i + 1) / float(n_seg)
        ra, rb = r0 + (r1 - r0) * u0, r0 + (r1 - r0) * u1
        za, zb = _dz_nw(u0), _dz_nw(u1)
        gb.beam(er * ra + Vector((0.0, 0.0, za - 0.12)), er * rb + Vector((0.0, 0.0, zb - 0.12)), bw, 0.22, "gunmetal")
        pm_t = er * (0.5 * (ra + rb)) + Vector((0.0, 0.0, 0.5 * (za + zb) + 0.03))
        gb.box((pm_t.x, pm_t.y, pm_t.z), (abs(rb - ra) * 0.90, bw - 0.36, 0.08), "brass_warm" if i % 2 == 0 else "steel_deck", rz=th_nw)
        for sgn in (-1.0, +1.0):
            off_p = et * (sgn * (hw - 0.12))
            gb.beam(er * ra + off_p + Vector((0.0, 0.0, za + 0.38)), er * rb + off_p + Vector((0.0, 0.0, zb + 0.38)), 0.18, 0.74, "gunmetal")
            gb.beam(er * ra + off_p + Vector((0.0, 0.0, za + 0.80)), er * rb + off_p + Vector((0.0, 0.0, zb + 0.80)), 0.24, 0.09, "brass_gold")

    # Sườn vòm đồng đỏ bắt đầu từ r_a0 = 13.72 m (ngoài g_plan_ring_0!) và z_sp = 1.66 m (> 1.50 m)
    r_a0, r_a1 = 13.72, r0 + (r1 - r0) * 0.88
    r_ma, h_sp = 0.5 * (r_a0 + r_a1), 0.5 * (r_a1 - r_a0)
    z_sp = 1.66
    a_rise = max(0.85, _dz_nw(0.52) - 0.32 - z_sp)
    for k in range(12):
        a0, a1 = math.pi * k / 12.0, math.pi * (k + 1) / 12.0
        pa = er * (r_ma - h_sp * math.cos(a0)) + Vector((0.0, 0.0, z_sp + a_rise * math.sin(a0)))
        pb = er * (r_ma - h_sp * math.cos(a1)) + Vector((0.0, 0.0, z_sp + a_rise * math.sin(a1)))
        gb.beam(pa, pb, bw - 0.06, 0.26, "brass_gold" if k % 2 == 0 else "copper_pipe")
    gb.to_object("CW_bridge_cave_nw", ctx.scene, parent=mon, uv_scale=0.35)


# ---------------- 2. Bốn Tuyến Thang Cuốn Cơ Khí Vòm Cao (`CW_escalator_*` — Điểm 1: 0 Giao Cắt Bánh Răng!) ----------------

def eval_escalator_tread_pose(esc: dict, tread_idx: int, u_idle: float) -> tuple[Vector, Quaternion]:
    """Tính tọa độ & hướng bậc thang cuốn `tread_idx` tại thời điểm chuẩn hóa `u_idle in [0, 1)`.
    Mỗi bậc chạy trọn 1 vòng băng chuyền khép kín (nhánh trên đi lên lộ rõ `s in [0, 0.50]`, nhánh dưới hồi về
    ẩn gọn trong hộp bụng thép `s in (0.50, 1.00)`), đảm bảo `f = 0` và `f = n_frames` trùng khít tuyệt đối `0,000 mm`!"""
    th = math.radians(float(esc["theta_deg"]))
    er = Vector((math.cos(th), math.sin(th), 0.0))
    r_bot = float(esc["r_bot"])
    z_bot = float(esc["z_bot"])
    r_top = float(esc["r_top"])
    z_top = float(esc["z_top"])
    arch_h = float(esc.get("arch_h", 0.72))
    n_tr = int(esc["n_treads"])

    s = (0.06 + tread_idx / float(n_tr) + u_idle) % 1.0
    if s <= 0.50:
        w = s / 0.50
        sink = math.sin(math.pi * min(1.0, min(w, 1.0 - w) / 0.09))
        rr = r_bot + (r_top - r_bot) * w
        zz = z_bot + (z_top - z_bot) * w + arch_h * math.sin(math.pi * w) - 0.03 + 0.072 * sink
    else:
        w = 1.0 - (s - 0.50) / 0.50
        rr = r_bot + (r_top - r_bot) * w
        zz = z_bot + (z_top - z_bot) * w + arch_h * math.sin(math.pi * w) - 0.18

    loc = er * rr + Vector((0.0, 0.0, zz))
    rot = Matrix.Rotation(th, 4, "Z").to_quaternion()
    return loc, rot


def _build_escalator_tread_mesh(name: str, mats: dict, tread_w: float = 1.50, tread_d: float = 0.27) -> bpy.types.Mesh:
    """Đúc 1 bậc thang cuốn cơ khí rãnh đồng–thép `2-manifold` kín 100%."""
    g = rp.Geo(mats)
    g.box((0.0, 0.0, 0.0), (tread_d, tread_w, 0.064), "steel_deck")
    # Mũi bậc viền đồng vàng + 5 gân chống trượt đồng thau nổi sắc nét khi băng bậc trôi đi lên
    g.box((0.5 * tread_d - 0.024, 0.0, 0.038), (0.044, tread_w - 0.04, 0.016), "brass_gold")
    for ci in range(5):
        uy = (ci - 2.0) * (tread_w * 0.18)
        g.box((-0.01, uy, 0.037), (tread_d * 0.72, 0.042, 0.014), "brass_warm")

    bmesh.ops.recalc_face_normals(g.bm, faces=g.bm.faces[:])
    uv_lay = g.bm.loops.layers.uv.verify()
    for f in g.bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_lay].uv = (co.x * 1.8, co.y * 1.8 + co.z)
    me = bpy.data.meshes.new(name)
    g.bm.to_mesh(me)
    g.bm.free()
    for mk in g.mat_keys:
        me.materials.append(mats[mk])
    return me


def build_mechanical_escalators(
    ctx: rp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> list[tuple[bpy.types.Object, dict, int]]:
    """Dựng 4 Tuyến Thang Cuốn Cơ Khí Vòm Cao (`radial_sw`, `radial_nw`, `radial_se`, `dock_sw`) + 59 bậc thang cuốn chuyển động:
    - Toàn bộ dầm bụng hồi băng chuyền & chân trụ nâng cao vượt hẳn qua 4 vành bánh răng hành tinh (`g_plan_ring_0..3`)
      và 4 thềm xoay (`CW_altar_tier_0..3`), trụ chống chỉ hạ xuống đúng vùng hào tĩnh `r = 9,68 m` và ngoài `r = 14,18 m` (`0` overlap!)."""
    tread_mesh = _build_escalator_tread_mesh("CW_esc_tread_shared_mesh", ctx.mats)
    tread_items: list[tuple[bpy.types.Object, dict, int]] = []

    for esc in spec.get("escalators", []):
        eid = esc["id"]
        th_deg = float(esc["theta_deg"])
        th = math.radians(th_deg)
        er = Vector((math.cos(th), math.sin(th), 0.0))
        et = Vector((-er.y, er.x, 0.0))

        r_bot = float(esc["r_bot"])
        z_bot = float(esc["z_bot"])
        r_top = float(esc["r_top"])
        z_top = float(esc["z_top"])
        arch_h = float(esc.get("arch_h", 0.72))
        n_tr = int(esc["n_treads"])

        ge = rp.Geo(ctx.mats)
        belly_w = 1.72
        cheek_w = 0.20
        rail_off = 0.5 * belly_w + 0.5 * cheek_w  # ±0.96 m (mặt ngoài má thang ở ±1.06 m < 1.29 m của bánh răng g_esc_drv_*!)

        def _rup(w_v: float) -> float:
            return r_bot + (r_top - r_bot) * w_v

        def _zup(w_v: float) -> float:
            return z_bot + (z_top - z_bot) * w_v + arch_h * math.sin(math.pi * w_v)

        n_seg = 18
        for i in range(n_seg):
            w0, w1 = i / float(n_seg), (i + 1) / float(n_seg)
            ra, rb = _rup(w0), _rup(w1)
            za, zb = _zup(w0), _zup(w1)
            # Hộp bụng kín chứa nhánh hồi bậc thang cuốn (`z_up - 0.31 .. z_up - 0.05`)
            pa_b = er * ra + Vector((0.0, 0.0, za - 0.18))
            pb_b = er * rb + Vector((0.0, 0.0, zb - 0.18))
            ge.beam(pa_b, pb_b, belly_w, 0.26, "gunmetal")

            for sgn in (-1.0, +1.0):
                off_c = et * (sgn * rail_off)
                # Thành má thép bên hông + nẹp đồng hông + tay vịn đồng vàng bóng + chỉ dẫn sáng ngọc lục bảo
                ge.beam(er * ra + off_c + Vector((0.0, 0.0, za + 0.10)), er * rb + off_c + Vector((0.0, 0.0, zb + 0.10)), cheek_w, 0.54, "gunmetal")
                ge.beam(er * ra + off_c + Vector((0.0, 0.0, za - 0.08)), er * rb + off_c + Vector((0.0, 0.0, zb - 0.08)), cheek_w + 0.05, 0.08, "brass_warm")
                ge.beam(er * ra + off_c + Vector((0.0, 0.0, za + 0.42)), er * rb + off_c + Vector((0.0, 0.0, zb + 0.42)), cheek_w + 0.06, 0.09, "brass_gold")
                off_glow = et * (sgn * (0.5 * belly_w - 0.02))
                ge.beam(er * ra + off_glow + Vector((0.0, 0.0, za + 0.18)), er * rb + off_glow + Vector((0.0, 0.0, zb + 0.18)), 0.035, 0.035, "emerald_rune_glow")

        # Tấm lược đồng (comb plates) ở 2 đầu vào & ra thang cuốn + trụ đầu tay vịn bo tròn
        for r_end, z_end, dir_sgn in ((r_bot, z_bot, +1.0), (r_top, z_top, -1.0)):
            p_cb = er * (r_end + dir_sgn * 0.18) + Vector((0.0, 0.0, z_end - 0.08))
            ge.box((p_cb.x, p_cb.y, p_cb.z), (0.38, belly_w + 0.04, 0.18), "brass_gold", rz=th)
            for sgn in (-1.0, +1.0):
                p_nw = er * (r_end + dir_sgn * 0.22) + et * (sgn * rail_off)
                add_cyl_solid(ge, Matrix.Translation((p_nw.x, p_nw.y, z_end - 0.18)), 0.13, 0.13, 0.0, 0.65, 14, "brass_gold")

        # Hệ trụ chống tĩnh đặt chuẩn xác vào Vành Hào Tĩnh (r = 9.68 m) hoặc Ngoài Bến (r = 14.18 m) — 0% chạm bánh răng!
        if eid.startswith("radial_"):
            w_pier = (r_bot - 9.68) / (r_bot - r_top)
            z_pier_top = _zup(w_pier) - 0.24
            for sgn in (-1.0, +1.0):
                pp = er * 9.68 + et * (sgn * 0.78)
                add_cyl_solid(ge, Matrix.Translation((pp.x, pp.y, 0.0)), 0.19, 0.17, -1.25, z_pier_top, 12, "gunmetal")
                add_toothed_collar(ge, Matrix.Translation((pp.x, pp.y, 2.05)), 0.18, 0.26, -0.07, 0.07, 14, "brass_gold", "gunmetal")
                # Thanh giằng chéo đỡ vòm trên (nằm ở z >= 4.18 m, cao hoàn toàn trên g_plan_ring_2 z_max = 4.075 m!)
                w_hi = 0.62
                p_hi = er * _rup(w_hi) + et * (sgn * 0.78) + Vector((0.0, 0.0, _zup(w_hi) - 0.24))
                ge.beam(Vector((pp.x, pp.y, 4.16)), p_hi, 0.16, 0.16, "brass_warm")

            if eid == "radial_sw":
                # Sảnh chuyển tiếp tĩnh nối liền đỉnh thang cuốn bến (r = 12.05, z = 3.40) vào chân thang cuốn tâm (r = 11.35, z = 3.40)
                p_tr = er * 11.72 + Vector((0.0, 0.0, 3.24))
                ge.box((p_tr.x, p_tr.y, p_tr.z), (0.92, belly_w + 2.0 * cheek_w, 0.30), "gunmetal", rz=th)
                ge.box((p_tr.x, p_tr.y, 3.40), (0.88, belly_w, 0.05), "brass_warm", rz=th)
                for sgn in (-1.0, +1.0):
                    off_c = et * (sgn * rail_off)
                    ge.beam(er * 12.12 + off_c + Vector((0.0, 0.0, 3.52)), er * 11.32 + off_c + Vector((0.0, 0.0, 3.52)), cheek_w, 0.56, "gunmetal")
                    ge.beam(er * 12.12 + off_c + Vector((0.0, 0.0, 3.84)), er * 11.32 + off_c + Vector((0.0, 0.0, 3.84)), cheek_w + 0.06, 0.09, "brass_gold")
            else:
                # Bậc đón chân thang lơ lửng tĩnh cách mặt Ring 1 đúng 7 cm (z = 3.05..3.22 m > 2.98 m => Ring 1 lắc êm bên dưới!)
                p_st = er * (r_bot + 0.38) + Vector((0.0, 0.0, 3.14))
                ge.box((p_st.x, p_st.y, p_st.z), (0.36, belly_w + 0.12, 0.16), "brass_warm", rz=th)
        else:
            # Thang cuốn bến thuyền dock_sw: trụ bến ngoài r = 14.18 m (> 13.37 m của g_plan_ring_0!) + thềm cập thuyền đồng
            for sgn in (-1.0, +1.0):
                pp_d = er * 14.18 + et * (sgn * 0.78)
                add_cyl_solid(ge, Matrix.Translation((pp_d.x, pp_d.y, 0.0)), 0.20, 0.18, -1.25, z_bot - 0.08, 12, "gunmetal")
            p_dk = er * 14.42 + Vector((0.0, 0.0, 0.68))
            ge.box((p_dk.x, p_dk.y, p_dk.z), (0.68, belly_w + 0.36, 0.18), "brass_warm", rz=th)

        ge.to_object(f"CW_escalator_{eid}", ctx.scene, parent=mon, uv_scale=0.38)

        # Tạo dàn N bậc thang cuốn độc lập cho tuyến này
        for ti in range(n_tr):
            t_ob = bpy.data.objects.new(f"CW_esc_{eid}_tread_{ti}", tread_mesh)
            t_ob.rotation_mode = "QUATERNION"
            t_ob.parent = root
            loc0, rot0 = eval_escalator_tread_pose(esc, ti, 0.0)
            t_ob.location = loc0
            t_ob.rotation_quaternion = rot0
            ctx.scene.collection.objects.link(t_ob)
            tread_items.append((t_ob, esc, ti))

    return tread_items


# ---------------- 3. Bốn Sừng Mũi Khoan Vít Xoắn Cong Đối Xứng Bậc 4 (`CW_horn_{N,S,W,E}_sec_{0..4}` — Điểm 3!) ----------------

def _build_curved_horn_auger_segment_mesh(
    mesh_name: str,
    mats: dict,
    seg_len: float,
    t_a: float,
    t_b: float,
    seg_idx: int,
    phase_turns_0: float,
) -> bpy.types.Mesh:
    """Đúc nguyên khối `2-manifold` kín 100% (`open_edges == 0`, `non_manifold_edges == 0`) 1 đốt của Sừng Mũi Khoan Cong:
    - Dáng mũi khoan xoắn đôi (`2-flute spiral twist drill`) thanh thoát, mượt sắc như mũi khoan kim khí thật (52 lát cắt dọc/đốt,
      bước xoắn dài `0,58` vòng/đốt liên thông pha giữa 5 đốt, hết hẳn gai răng cưa),
    - Tích hợp khớp cầu nối âm ở đáy (`si > 0`), vòng đai bánh răng đồng gọn sát biên và rãnh mạch ngọc lục bảo phát sáng."""
    g = rp.Geo(mats)
    seg = 48
    n_body = 52
    is_tip = (seg_idx == 4)

    def _scale_at(tg: float) -> float:
        if tg <= 0.84:
            return 1.0 - 0.58 * ((tg / 0.84) ** 1.05)
        u_tip = max(0.0, (1.0 - tg) / 0.16)
        return 0.42 * max(0.028, u_tip ** 0.80)

    r_core_0 = 0.29
    r_flute_0 = 0.16
    rings: list[list[bmesh.types.BMVert]] = []
    ring_kind: list[str] = []
    flute_mat_rows: list[list[str]] = []

    sc_a = _scale_at(t_a)
    if seg_idx > 0:
        for z_kn, f_kn in ((-0.065, 0.52), (-0.018, 0.88)):
            rk = sc_a * r_core_0 * f_kn
            rings.append([
                g.bm.verts.new((rk * math.cos(2.0 * math.pi * k / seg), rk * math.sin(2.0 * math.pi * k / seg), z_kn))
                for k in range(seg)
            ])
            ring_kind.append("knuckle")
            flute_mat_rows.append(["aged_bronze"] * seg)

    # Vòng bánh răng đồng 12 răng gọn khít trong đường bao lưỡi khoan (không nhô gai lởm chởm!)
    collar_top = min(0.095, seg_len * 0.16)
    for z_col in (0.0, collar_top):
        ring_c = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / seg
            sub = k % 4
            r_base_c = sc_a * (r_core_0 + r_flute_0 * 0.62)
            rc = r_base_c * (1.04 if sub in (1, 2) else 0.90)
            ring_c.append(g.bm.verts.new((rc * math.cos(ang), rc * math.sin(ang), z_col)))
        rings.append(ring_c)
        ring_kind.append("collar")
        flute_mat_rows.append(["brass_gold" if (k % 4 in (1, 2)) else "gunmetal" for k in range(seg)])

    # Thân Mũi Khoan Xoắn Đôi (`2-flute spiral drill`) mượt liền mạch dọc theo đường cong sừng!
    z_b0 = collar_top + 0.018
    n_turns_seg = 0.58
    for iz in range(n_body + 1):
        u = iz / float(n_body)
        tg = t_a + (t_b - t_a) * (0.08 + 0.92 * u)
        sc = _scale_at(tg)
        zz = z_b0 + (seg_len - z_b0) * u
        twist = 2.0 * math.pi * (phase_turns_0 + n_turns_seg * u)
        ring_s = []
        mrow = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / seg
            c2 = math.cos(2.0 * (ang - twist))
            if is_tip and iz == n_body:
                rr = 0.012
                mk = "brass_gold"
            else:
                # Lưng lưỡi khoan phẳng sắc cạnh kiểu CNC twist-drill + rãnh thoát phoi khoét sâu mượt mà
                blade = min(1.0, max(0.0, (c2 + 0.15) / 0.85)) ** 1.15
                groove = max(0.0, -c2 - 0.10) ** 1.35
                rr = sc * (r_core_0 * (1.0 - 0.24 * groove) + r_flute_0 * blade)
                if c2 > 0.42:
                    mk = "brass_gold"
                elif c2 > -0.18:
                    mk = "aged_bronze"
                elif c2 < -0.74:
                    mk = "emerald_rune_glow"
                else:
                    mk = "gunmetal"
            ring_s.append(g.bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), zz)))
            mrow.append(mk)
        rings.append(ring_s)
        ring_kind.append("auger")
        flute_mat_rows.append(mrow)

    for ir in range(len(rings) - 1):
        ra, rb = rings[ir], rings[ir + 1]
        ka, kb = ring_kind[ir], ring_kind[ir + 1]
        ma, mb = flute_mat_rows[ir], flute_mat_rows[ir + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            if ka == "collar" and kb == "collar":
                f_mk = "brass_gold" if (k % 4 in (0, 1, 2)) else "gunmetal"
            elif ka == "collar" or kb == "collar":
                f_mk = "gunmetal"
            elif ka == "knuckle":
                f_mk = "aged_bronze"
            else:
                if ma[k] == "brass_gold" and mb[k] == "brass_gold":
                    f_mk = "brass_gold"
                elif ma[k] == "emerald_rune_glow" and mb[k] == "emerald_rune_glow":
                    f_mk = "emerald_rune_glow"
                elif ma[k] in ("brass_gold", "aged_bronze") or mb[k] in ("brass_gold", "aged_bronze"):
                    f_mk = "aged_bronze"
                else:
                    f_mk = "gunmetal"
            g.face([ra[k], ra[kn], rb[kn], rb[k]], f_mk)

    g.face(list(reversed(rings[0])), "gunmetal")
    g.face(rings[-1], "brass_gold" if is_tip else "gunmetal")

    bmesh.ops.recalc_face_normals(g.bm, faces=g.bm.faces[:])
    uv_lay = g.bm.loops.layers.uv.verify()
    for f in g.bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_lay].uv = (math.atan2(co.y, co.x) * 0.35, co.z * 0.85)
    me = bpy.data.meshes.new(mesh_name)
    g.bm.to_mesh(me)
    g.bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    for mk in g.mat_keys:
        me.materials.append(mats[mk])
    return me


def build_four_curved_auger_horns_and_stele(
    ctx: rp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    parts_dir: Path,
    spec: dict,
) -> dict:
    """Dựng 4 Sừng Mũi Khoan Vít Xoắn Cong Hướng Tâm Đối Xứng Bậc 4 (`N +90°, S -90°, W 180°, E 0°` — Điểm 3)
    + Bệ Hộp Số Đông Bắc nâng Đại Bia Trăng Khuyết Điêu Khắc (`CW_crescent_stele`):
    - Cả 4 sừng đều uốn cong hướng vào tâm Hồ Xoáy `(0, 0)` theo đúng quỹ đạo Sừng Bản Thật (`r_base = 5,68 m -> r_tip = 3,96 m, z_tip = 11,72 m`),
      mỗi sừng gồm 5 đốt mũi khoan 3 rãnh xoắn `CW_horn_<K>_sec_{0..4}` tự xoay ngược chiều nhau quanh trục tiếp tuyến của từng đốt!"""
    spinner_turns = {s["part"]: int(s.get("turns_per_idle", 3)) for s in spec.get("spinners", [])}
    ez = Vector((0.0, 0.0, 1.0))
    t_breaks = (0.0, 0.20, 0.40, 0.60, 0.80, 1.00)

    # Dùng hình học Bezier chuẩn trong mặt phẳng hướng tâm (r, z) để cả 4 hướng N, S, W, E đối xứng bậc 4 tuyệt đối 100%!
    rz_p0 = (lay.R_HORN_BASE, 4.76)
    rz_p1 = (6.98, 7.10)
    rz_p2 = (6.16, 9.90)
    rz_p3 = (lay.R_HORN_TIP, lay.Z_HORN_TIP)

    def _bez_rz(t: float) -> tuple[float, float]:
        u = 1.0 - t
        rr = (u ** 3) * rz_p0[0] + 3.0 * (u ** 2) * t * rz_p1[0] + 3.0 * u * (t ** 2) * rz_p2[0] + (t ** 3) * rz_p3[0]
        zz = (u ** 3) * rz_p0[1] + 3.0 * (u ** 2) * t * rz_p1[1] + 3.0 * u * (t ** 2) * rz_p2[1] + (t ** 3) * rz_p3[1]
        return rr, zz

    seg_mesh_cache: dict[int, bpy.types.Mesh] = {}

    for hk, th_deg in (("N", +90.0), ("S", -90.0), ("W", 180.0), ("E", 0.0)):
        th = math.radians(th_deg)
        er = Vector((math.cos(th), math.sin(th), 0.0))
        et = Vector((-er.y, er.x, 0.0))

        # 1) Bệ ổ trục đồng gọn gàng `CW_horn_pedestal_<hk>` + đôi cầu gọng đồng thanh mảnh kiểu đồng hồ Tourbillon (bỏ tấm ván xám to thô!)
        gp = rp.Geo(ctx.mats)
        add_cyl_solid(gp, Matrix.Translation((er.x * 9.68, er.y * 9.68, 0.0)), 0.16, 0.15, -1.25, 4.24, 12, "aged_bronze")
        add_toothed_collar(gp, Matrix.Translation((er.x * 9.68, er.y * 9.68, 2.05)), 0.16, 0.24, -0.06, 0.06, 14, "brass_gold", "gunmetal")
        for sgn_arm in (-1.0, +1.0):
            p_arm_out = er * 9.68 + et * (sgn_arm * 0.14) + Vector((0.0, 0.0, 4.21))
            p_arm_in = er * 5.55 + et * (sgn_arm * 0.38) + Vector((0.0, 0.0, 4.21))
            gp.beam(p_arm_out, p_arm_in, 0.14, 0.12, "brass_warm")

        bx, by = er.x * lay.R_HORN_BASE, er.y * lay.R_HORN_BASE
        add_cyl_solid(gp, Matrix.Translation((bx, by, 0.0)), 0.68, 0.62, 4.15, 4.54, 16, "gunmetal", "brass_warm")
        add_toothed_collar(gp, Matrix.Translation((bx, by, 4.58)), 0.56, 0.68, -0.05, 0.05, 20, "brass_gold", "gunmetal")
        add_cyl_solid(gp, Matrix.Translation((bx, by, 0.0)), 0.50, 0.46, 4.63, 4.76, 16, "aged_bronze", "brass_gold")
        gp.to_object(f"CW_horn_pedestal_{hk}", ctx.scene, parent=mon, uv_scale=0.38)

        # 2) 5 Đốt Sừng Mũi Khoan Vít Xoắn Cong (`CW_horn_<hk>_sec_{0..4}`) liên thông pha xoắn mượt mà từ gốc lên đỉnh nhọn!
        for si in range(5):
            ta, tb = t_breaks[si], t_breaks[si + 1]
            ra_h, za_h = _bez_rz(ta)
            rb_h, zb_h = _bez_rz(tb)
            ca = er * ra_h + ez * za_h
            cb = er * rb_h + ez * zb_h
            chord = cb - ca
            seg_len = chord.length
            z_ax = chord.normalized()
            y_ax = et
            x_ax = y_ax.cross(z_ax).normalized()
            R_seg = Matrix((
                (x_ax.x, y_ax.x, z_ax.x, 0.0),
                (x_ax.y, y_ax.y, z_ax.y, 0.0),
                (x_ax.z, y_ax.z, z_ax.z, 0.0),
                (0.0,    0.0,    0.0,    1.0),
            ))

            part_nm = f"CW_horn_{hk}_sec_{si}"
            if si not in seg_mesh_cache:
                seg_mesh_cache[si] = _build_curved_horn_auger_segment_mesh(
                    f"CW_horn_auger_seg_{si}",
                    ctx.mats,
                    seg_len=seg_len,
                    t_a=ta,
                    t_b=tb,
                    seg_idx=si,
                    phase_turns_0=0.58 * si,
                )

            sec_ob = bpy.data.objects.new(part_nm, seg_mesh_cache[si])
            sec_ob.rotation_mode = "QUATERNION"
            sec_ob.parent = root
            sec_ob.location = ca
            sec_ob.rotation_quaternion = R_seg.to_quaternion()
            ctx.scene.collection.objects.link(sec_ob)

    # 3) Bệ Hộp Số Đông Bắc & Đại Bia Trăng Khuyết Điêu Khắc (`CW_stele_sanctuary_pedestal` + `CW_crescent_stele`)
    # Đặt đáy bệ ở z = 4.14 m (> 4.075 m của g_plan_ring_2) và r_in = 4.96 m (> 4.82 m của g_plan_ring_3),
    # 2 trụ chống tròn đặt tại r_actual = hypot(9.44, 2.15) = 9.682 m (giữa 9.35 m và 10.12 m => 0% giao cắt bánh răng!)
    sx, sy, sz = lay.STELE_POS
    rz_st = math.radians(lay.STELE_YAW_DEG)
    g_ped = rp.Geo(ctx.mats)
    er_ne = Vector((lay.C45, lay.C45, 0.0))
    et_ne = Vector((-er_ne.y, er_ne.x, 0.0))

    for sgn_p in (-1.0, +1.0):
        pp_s = er_ne * 9.44 + et_ne * (sgn_p * 2.15)
        add_cyl_solid(g_ped, Matrix.Translation((pp_s.x, pp_s.y, 0.0)), 0.22, 0.20, -1.25, 4.35, 14, "gunmetal")
        add_toothed_collar(g_ped, Matrix.Translation((pp_s.x, pp_s.y, 2.05)), 0.21, 0.30, -0.08, 0.08, 16, "brass_gold", "gunmetal")
        p_in = er_ne * 6.95 + et_ne * (sgn_p * 2.15)
        g_ped.beam(Vector((pp_s.x, pp_s.y, 4.25)), Vector((p_in.x, p_in.y, 4.25)), 0.56, 0.20, "gunmetal")

    p_box_c = er_ne * 6.98
    g_ped.box((p_box_c.x, p_box_c.y, 4.35), (7.64, 4.04, 0.42), "gunmetal", rz=rz_st)
    g_ped.box((p_box_c.x, p_box_c.y, 4.58), (7.76, 4.16, 0.08), "brass_gold", rz=rz_st)
    g_ped.box((sx, sy, 4.68), (7.38, 3.82, 0.14), "aged_bronze", rz=rz_st)
    g_ped.box((sx, sy, lay.Z_STELE_PED - 0.03), (7.48, 3.92, 0.06), "brass_gold", rz=rz_st)
    p_rear_seal = Vector((sx, sy, 0.0)) + er_ne * 1.62
    g_ped.box((p_rear_seal.x, p_rear_seal.y, lay.Z_STELE_PED + 0.115), (7.06, 0.34, 0.23), "gunmetal", rz=rz_st)
    g_ped.to_object("CW_stele_sanctuary_pedestal", ctx.scene, parent=mon, uv_scale=0.35)

    stele_path = parts_dir / "a4r_crescent_stele.glb"
    existing = set(ctx.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(stele_path))
    imp = [o for o in ctx.scene.objects if o not in existing]
    meshes_imp = [o for o in imp if o.type == "MESH"]
    for o in imp:
        if o not in meshes_imp:
            bpy.data.objects.remove(o, do_unlink=True)
    stele_ob = meshes_imp[0]
    stele_ob.name = "CW_crescent_stele"
    stele_ob.parent = mon
    stele_ob.rotation_mode = "XYZ"
    stele_ob.scale = (lay.STELE_HEIGHT, lay.STELE_HEIGHT, lay.STELE_HEIGHT)
    stele_ob.rotation_euler = (0.0, 0.0, rz_st)
    stele_ob.location = (sx, sy, sz - 0.082)

    for mat_s in stele_ob.data.materials:
        if mat_s and mat_s.node_tree:
            for nd_s in mat_s.node_tree.nodes:
                if nd_s.type == "TEX_IMAGE" and nd_s.image is not None:
                    nd_s.image.file_format = "JPEG"
                elif nd_s.type == "BSDF_PRINCIPLED":
                    nd_s.inputs["Metallic"].default_value = 0.42
                    nd_s.inputs["Roughness"].default_value = 0.54

    bpy.context.view_layer.update()
    front_world = (stele_ob.matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized()
    sw_dir = Vector((-lay.C45, -lay.C45, 0.0))
    dot_sw = float(front_world.x * sw_dir.x + front_world.y * sw_dir.y)
    return {"stele_front_facing_sw_dot": round(dot_sw, 5)}


# ---------------- 4. Mười Bốn Cây Thông Đồng Trục Vít & Thuyền Đình Đồng 2 Tầng Mái Đao ----------------

def _build_metallic_conifer_mesh(variant_idx: int, mats: dict) -> bpy.types.Mesh:
    """Cây thông kim loại đồng thau 9 tầng lá kim sắc cạnh + lõi trục vít xoắn giữa thân."""
    g = rp.Geo(mats)
    add_helical_auger_drill(
        g, Matrix(), length=0.94, r_core=0.032, r_flute=0.028, n_turns=6.0, n_slices=36, seg=14,
        mat_flute="brass_gold", mat_core="copper_pipe", taper_tip=True,
    )
    n_tiers = 9
    n_pts = 20
    for ti in range(n_tiers):
        u = ti / float(n_tiers - 1)
        z_bot = 0.14 + 0.72 * u
        z_top = z_bot + (0.18 * (1.0 - 0.48 * u))
        r_max = 0.29 * (1.0 - 0.74 * (u ** 0.92))
        twist = ti * 0.52 + variant_idx * 0.7
        apex = g.bm.verts.new((0.0, 0.0, z_top))
        under_hub = g.bm.verts.new((0.0, 0.0, z_bot + 0.028))
        ring_v = []
        for k in range(n_pts):
            ang = 2.0 * math.pi * k / n_pts + twist
            is_tip = (k % 2 == 0)
            rr = r_max * (1.02 if is_tip else 0.54)
            zz = z_bot + (0.0 if is_tip else 0.026)
            ring_v.append(g.bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), zz)))
        mk = "brass_gold" if (ti % 2 == 0) else "pine_bronze"
        for k in range(n_pts):
            kn = (k + 1) % n_pts
            g.face([ring_v[k], ring_v[kn], apex], mk)
            g.face([ring_v[kn], ring_v[k], under_hub], "aged_bronze")

    bmesh.ops.recalc_face_normals(g.bm, faces=g.bm.faces[:])
    uv_lay = g.bm.loops.layers.uv.verify()
    for f in g.bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_lay].uv = (co.x * 2.0, co.z * 2.0 + co.y * 1.4)
    me = bpy.data.meshes.new(f"CW_pine_auger_mesh_{variant_idx}")
    g.bm.to_mesh(me)
    g.bm.free()
    for mk in g.mat_keys:
        me.materials.append(mats[mk])
    return me


def build_clockwork_pines_and_pavilion_boat(
    ctx: rp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    armor_bvh,
    armor_center_r_fn,
) -> bpy.types.Object:
    """Dựng 14 Cây Thông Đồng Vàng đặt trên ổ bánh răng đồng tự xoay (`CW_pine_auger_0..13`) bám chuẩn sống vách lưỡi liềm mới
    và Thuyền Đình Đồng 2 Tầng Mái Đao (`CW_pavilion_boat`) kèm Cặp Guồng Chèo Bánh Răng quay (`CW_boat_paddle_L/R`)."""
    templates = [_build_metallic_conifer_mesh(v_i, ctx.mats) for v_i in range(3)]
    g_sockets = rp.Geo(ctx.mats)
    for idx, (pid, th_bay_deg, r_off, h_m) in enumerate(lay.PINE_SPECS):
        r_c_armor = armor_center_r_fn(th_bay_deg)
        r_mid = r_c_armor + r_off * 0.28
        rad = math.radians(th_bay_deg)
        px = lay.BAY_CX + r_mid * math.cos(rad)
        py = lay.BAY_CY + r_mid * math.sin(rad)

        hit = armor_bvh.ray_cast(Vector((px, py, 25.0)), Vector((0.0, 0.0, -1.0)), 30.0)
        if hit[0] is None:
            px = lay.BAY_CX + r_c_armor * math.cos(rad)
            py = lay.BAY_CY + r_c_armor * math.sin(rad)
            hit = armor_bvh.ray_cast(Vector((px, py, 25.0)), Vector((0.0, 0.0, -1.0)), 30.0)
        pz = float(hit[0].z) if hit[0] is not None else 4.2

        Ms = Matrix.Translation((px, py, pz))
        add_cyl_solid(g_sockets, Ms, 0.56, 0.52, -0.42, 0.05, 12, "gunmetal")
        add_toothed_collar(g_sockets, Ms, 0.54, 0.72, 0.05, 0.19, 18, "brass_gold", "gunmetal")

        ob = bpy.data.objects.new(f"CW_pine_auger_{idx}", templates[idx % len(templates)])
        ob.rotation_mode = "QUATERNION"
        ob.parent = root
        ob.location = (px, py, pz + 0.15)
        h_cw = h_m * 0.80
        w_sc = h_cw * 0.88
        ob.scale = (w_sc, w_sc, h_cw)
        ctx.scene.collection.objects.link(ob)

    g_sockets.to_object("CW_pine_gear_sockets", ctx.scene, parent=mon, uv_scale=0.55)

    # Thuyền Đình Đồng 2 Tầng Mái Đao + Cột Tiêu Đồng + 2 Guồng Chèo Bánh Răng (`CW_pavilion_boat`)
    bx, by = -10.45, -11.45
    bz_w = lay.Z_WATER + 0.05
    rz_bt = math.radians(-38.0)

    boat_grp = bpy.data.objects.new("CW_pavilion_boat", None)
    boat_grp.rotation_mode = "QUATERNION"
    boat_grp.parent = root
    boat_grp.location = (bx, by, bz_w)
    boat_grp.rotation_quaternion = Matrix.Rotation(rz_bt, 4, "Z").to_quaternion()
    ctx.scene.collection.objects.link(boat_grp)

    gb = rp.Geo(ctx.mats)
    hl = 4.15
    hw_b = 1.12
    stations = np.linspace(-hl, +hl, 17)
    outer_hull = []
    for xs in stations:
        u = abs(xs) / hl
        w_s = hw_b * (1.0 - 0.68 * (u ** 1.85))
        z_keel = -0.10 + 0.42 * (u ** 2.2)
        z_gun = 0.42 + 0.48 * (u ** 2.1)
        sec = [
            (xs, 0.0, z_keel),
            (xs, +w_s * 0.78, z_keel + 0.08),
            (xs, +w_s, z_gun),
            (xs, -w_s, z_gun),
            (xs, -w_s * 0.78, z_keel + 0.08),
        ]
        outer_hull.append([gb.bm.verts.new(Vector(p)) for p in sec])
    for i in range(len(stations) - 1):
        r0_h, r1_h = outer_hull[i], outer_hull[i + 1]
        for k0, k1 in ((0, 1), (1, 2), (4, 0), (3, 4)):
            gb.face([r0_h[k0], r1_h[k0], r1_h[k1], r0_h[k1]], "aged_bronze")
        gb.face([r0_h[3], r0_h[2], r1_h[2], r1_h[3]], "copper_pipe" if abs(stations[i]) < 1.8 else "brass_warm")
    gb.face([outer_hull[0][0], outer_hull[0][4], outer_hull[0][3], outer_hull[0][2], outer_hull[0][1]], "brass_gold")
    gb.face([outer_hull[-1][0], outer_hull[-1][1], outer_hull[-1][2], outer_hull[-1][3], outer_hull[-1][4]], "brass_gold")

    for xm in (-2.05, +2.05):
        add_cyl_solid(gb, Matrix.Translation((xm, 0.0, 0.40)), 0.045, 0.030, 0.0, 2.35, 8, "brass_gold")
    gb.box((0.0, 0.0, 0.56), (2.45, 1.76, 0.16), "gunmetal")
    gb.box((0.0, 0.0, 1.12), (1.76, 1.32, 0.96), "warm_core_glow")
    for sx_p in (-0.92, +0.92):
        for sy_p in (-0.68, +0.68):
            add_cyl_solid(gb, Matrix.Translation((sx_p, sy_p, 0.62)), 0.075, 0.070, 0.0, 1.12, 10, "brass_gold")
    gb.to_object("CW_boat_hull_body", ctx.scene, parent=boat_grp, uv_scale=0.50)

    gr = rp.Geo(ctx.mats)
    for lx, ly, z0_r, z1_r in ((1.62, 1.24, 1.56, 2.08), (1.14, 0.88, 1.98, 2.58)):
        b0 = [gr.bm.verts.new(p) for p in ((-lx, -ly, z0_r), (lx, -ly, z0_r), (lx, ly, z0_r), (-lx, ly, z0_r))]
        b1 = [gr.bm.verts.new(p) for p in ((-lx * 0.36, -ly * 0.18, z1_r), (lx * 0.36, -ly * 0.18, z1_r), (lx * 0.36, ly * 0.18, z1_r), (-lx * 0.36, ly * 0.18, z1_r))]
        gr.face(list(reversed(b0)), "gunmetal")
        gr.face(b1, "brass_gold")
        for k in range(4):
            kn = (k + 1) % 4
            gr.face([b0[k], b0[kn], b1[kn], b1[k]], "brass_gold")
        for sx_e in (-1.0, 1.0):
            for sy_e in (-1.0, 1.0):
                gr.beam((sx_e * lx * 0.75, sy_e * ly * 0.75, z0_r + 0.12), (sx_e * (lx + 0.24), sy_e * (ly + 0.18), z0_r + 0.24), 0.08, 0.07, "brass_gold")
    add_helical_auger_drill(gr, Matrix.Translation((0.0, 0.0, 2.56)), 0.66, 0.045, 0.045, n_turns=3.5, n_slices=20, seg=12, mat_flute="brass_gold", mat_core="steel_bright")
    gr.to_object("CW_boat_pavilion_roof", ctx.scene, parent=boat_grp, uv_scale=0.55)

    for side_nm, sy_w in (("CW_boat_paddle_L", +1.18), ("CW_boat_paddle_R", -1.18)):
        gw = rp.Geo(ctx.mats)
        Mw = Matrix.Rotation(math.pi * 0.5, 4, "X")
        add_toothed_collar(gw, Mw, 0.46, 0.62, -0.09, 0.09, 14, "brass_gold", "copper_pipe")
        add_cyl_solid(gw, Mw, 0.14, 0.14, -0.16, 0.16, 12, "steel_bright")
        pw_ob = gw.to_object(side_nm, ctx.scene, parent=boat_grp, uv_scale=0.70)
        pw_ob.location = (0.0, sy_w, 0.36)
        pw_ob.rotation_mode = "QUATERNION"

    return boat_grp
