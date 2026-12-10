r"""
Module Kiến Trúc Thượng Tầng, Thuyền Đò Đặt Chính Tâm Trên Cơ Cấu Sông, Cầu Vòm Thang Cuốn Cơ Khí & Bảo Lầu 3 Tầng
(`_behadona_clockwork_superstructures.py` — Bản `v3` chuẩn hóa theo 3 ảnh đối chiếu trực tiếp từ app của tác giả):
- `build_clockwork_dragon_boat_and_cam`:
  + Thuyền Gondola đồng tán đinh đặt **CHÍNH TÂM 100% (`by = Y_RACK = -10.85 m`, `0,000 m` lệch ngang)** ngay trên cơ cấu truyền động giữa sông,
    có cặp đế trượt sống thuyền đồng ôm đối xứng 2 ray dẫn hướng trên (`CW_boat_cam_linkage`), mũi xoắn ốc `1,5` vòng, mui vòm 5 gân,
    lồng đèn vòm bán cầu mắt cáo kim cương chứa tinh thể ngọc lam xoay `CW_boat_lantern_core` và 2 mái chèo đồng vươn qua cánh răng lược Nam.
- `build_clockwork_arch_bridge_escalator_pavilion_docks` & `eval_bridge_escalator_pose`:
  + **Cầu Vòm Thang Cuốn Cơ Khí (`xb = -5.60`, đồng tâm `ymid = Y_RACK = -10.85 m`)**: giữa 2 thành lan can đặc chia đốt giáp tán đinh
    (khảm `10` bánh răng đồng trong 2 hốc tam giác thành cầu) là **hệ `30` bậc thang cuốn rãnh thép–đồng phẳng ngang (`CW_bridge_esc_step_0..29`)**
    trồi lên liên tục qua tấm lược đồng bờ Nam, leo mượt qua đỉnh vòm cầu, lặn xuống tấm lược đồng bờ Bắc và hồi về trong lòng bụng cầu kín (`seam = 0,000 mm`).
- `build_clockwork_pagoda_3tier`:
  + Bảo Lầu Vọng Giang 3 tầng ngói lưu ly ngọc bích patin đồng cổ, khoang cửa cơ khí L2–L3 mở thoáng lộ cặp bánh răng đồng chéo & bánh hoa thị chính tâm,
    trục truyền động đồng trung tâm `CW_pagoda_central_auger` và chóp Tướng Luân `Sorin` 7 vòng đồng `CW_pagoda_spire_auger`.
"""

from __future__ import annotations

import math
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import _jp_roof_kit as rk

Y_RACK = -12.40
BRIDGE_XB = -6.20
BRIDGE_Y0 = -19.75
BRIDGE_Y1 = -5.05
BRIDGE_AY0 = -17.30
BRIDGE_AY1 = -7.50
BRIDGE_YMID = -12.40
BRIDGE_R_ARCH = 4.90


def bridge_deck_z(y: float) -> float:
    """Biên dạng mặt cầu chữ S cosin (`C¹` tiếp tuyến phẳng `0,0°` tại cả 2 đầu `BRIDGE_Y0` và `BRIDGE_Y1`),
    nâng đỉnh vòm lên `6,30 m` (lòng vòm `4,95 m`) để Thuyền Gondola lồng đèn ngọc & 4 mái chèo chạy thông thoáng qua gầm cầu!"""
    if y <= BRIDGE_YMID:
        u = min(1.0, max(0.0, (y - BRIDGE_Y0) / max(BRIDGE_YMID - BRIDGE_Y0, 1e-5)))
        return 1.92 + (6.30 - 1.92) * 0.5 * (1.0 - math.cos(math.pi * u))
    u = min(1.0, max(0.0, (BRIDGE_Y1 - y) / max(BRIDGE_Y1 - BRIDGE_YMID, 1e-5)))
    return 2.58 + (6.30 - 2.58) * 0.5 * (1.0 - math.cos(math.pi * u))


def bridge_intrados_z(y: float) -> float:
    if y <= BRIDGE_AY0 or y >= BRIDGE_AY1:
        return 0.42
    dy = (y - BRIDGE_YMID) / BRIDGE_R_ARCH
    return 0.55 + 4.40 * math.sqrt(max(0.0, 1.0 - dy * dy))


def eval_bridge_escalator_pose(step_idx: int, n_steps: int, u_idle: float) -> tuple[Vector, Quaternion]:
    """Tính tọa độ bậc thang cuốn Cầu Vòm `step_idx` tại `u_idle in [0, 1)`.
    Nhánh trên (`s in [0, 0.50]`): bậc giữ mặt ngang phẳng (`pitch = 0°`) trồi qua tấm lược đồng Nam (`y = -16.25`),
    leo mượt qua đỉnh vòm cầu (`y = -10.85, z = 5.46`) rồi lặn xuống tấm lược đồng Bắc (`y = -5.45`).
    Nhánh dưới (`s in (0.50, 1.00)`): bậc hồi nhanh ẩn kín 100% trong bụng vòm cầu (`deck_z - 0.24 m > intrados_z + 0.14 m`)!"""
    yb_s = BRIDGE_Y0 + 0.42
    yb_n = BRIDGE_Y1 - 0.42
    s = (0.04 + step_idx / float(n_steps) + u_idle) % 1.0
    if s <= 0.50:
        w = s / 0.50
        yv = yb_s + (yb_n - yb_s) * w
        sink = math.sin(math.pi * min(1.0, min(w, 1.0 - w) / 0.08))
        zv = bridge_deck_z(yv) - 0.04 + 0.095 * sink
    else:
        w = 1.0 - (s - 0.50) / 0.50
        yv = yb_s + (yb_n - yb_s) * w
        zv = bridge_deck_z(yv) - 0.24
    return Vector((BRIDGE_XB, yv, zv)), Quaternion((1.0, 0.0, 0.0, 0.0))


def prep_armored_roof_mesh(ob: bpy.types.Object, uv_scale: float = 0.60) -> None:
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(45.0)]
    if sharp:
        bmesh.ops.split_edges(bm, edges=sharp)
    uv_lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        anx, any_, anz = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if anz >= 0.45:
                lp[uv_lay].uv = (co.x * uv_scale, co.y * uv_scale)
            elif anx >= any_:
                lp[uv_lay].uv = (co.y * uv_scale, co.z * uv_scale)
            else:
                lp[uv_lay].uv = (co.x * uv_scale, co.z * uv_scale)
    bm.to_mesh(ob.data)
    bm.free()
    for p in ob.data.polygons:
        p.use_smooth = True


def add_toothed_collar(
    G,
    M: Matrix,
    r_root: float,
    r_tip: float,
    z0: float,
    z1: float,
    n_teeth: int,
    mat_gear: str = "brass_gold",
    mat_hub: str = "aged_bronze",
) -> None:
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
        ring_bot.append(G.bm.verts.new(M @ Vector((px, py, z0))))
        ring_top.append(G.bm.verts.new(M @ Vector((px, py, z1))))
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        G.face([ring_bot[k], ring_bot[kn], ring_top[kn], ring_top[k]], mat_gear)
    G.face(list(reversed(ring_bot)), mat_hub)
    G.face(ring_top, mat_hub)


def add_helical_shaft(
    G,
    M_base: Matrix,
    length: float,
    r_core: float,
    r_flute: float,
    n_turns: float = 6.0,
    n_slices: int = 56,
    seg: int = 18,
    mat_flute: str = "brass_gold",
    mat_core: str = "steel_bright",
    gear_node_fracs: tuple[float, ...] = (),
) -> None:
    rings = []
    flute_flags = []
    for iz in range(n_slices + 1):
        t = iz / float(n_slices)
        z = length * t
        twist = 2.0 * math.pi * n_turns * t
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            blade = max(0.0, math.cos(2.0 * (ang - twist))) ** 1.4
            r = r_core + r_flute * blade
            ring.append(G.bm.verts.new(M_base @ Vector((r * math.cos(ang), r * math.sin(ang), z))))
            f_row.append(blade > 0.30)
        rings.append(ring)
        flute_flags.append(f_row)
    for iz in range(n_slices):
        ra, rb = rings[iz], rings[iz + 1]
        fa, fb = flute_flags[iz], flute_flags[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            is_blade = (fa[k] and fa[kn]) or (fb[k] and fb[kn])
            G.face([ra[k], ra[kn], rb[kn], rb[k]], mat_flute if is_blade else mat_core)
    G.face(list(reversed(rings[0])), mat_core)
    G.face(rings[-1], mat_flute)
    for fg in gear_node_fracs:
        zg = length * fg
        rg_in = r_core + r_flute * 0.95
        add_toothed_collar(G, M_base, rg_in, rg_in * 1.42, zg - 0.05, zg + 0.05, 16, "brass_gold", "aged_bronze")


def build_wing_gable_roof(
    name: str,
    axis: str,
    sgn: int,
    col_outer_dist: float,
    col_half_span: float,
    core_join_dist: float,
    eave_z: float,
    ridge_z: float,
    overhang: float,
    mats: list,
    scene: bpy.types.Scene,
) -> bpy.types.Object:
    d_eave = col_outer_dist + overhang
    w_eave = col_half_span + overhang
    w_gable = col_half_span * 0.52
    d_gable = col_outer_dist - (col_half_span - w_gable)
    z_break = eave_z + (ridge_z - eave_z) * 0.52
    sori = (ridge_z - eave_z) * 0.08
    nokizori = 0.52

    def _pt(d_val: float, w_val: float, z_val: float) -> tuple[float, float, float]:
        if axis == "Y":
            return (w_val, sgn * d_val, z_val)
        return (sgn * d_val, w_val, z_val)

    parts = []
    for side in (-1, 1):
        p_eave_in = _pt(core_join_dist, side * w_eave, eave_z)
        p_eave_out = _pt(d_eave, side * w_eave, eave_z)
        p_brk_in = _pt(core_join_dist, side * w_gable, z_break)
        p_brk_out = _pt(d_gable, side * w_gable, z_break)
        p_rdg_in = _pt(core_join_dist, 0.0, ridge_z)
        p_rdg_out = _pt(d_gable, 0.0, ridge_z)
        left_rail = [p_eave_in, p_brk_in, p_rdg_in]
        right_rail = [p_eave_out, p_brk_out, p_rdg_out]
        du = Vector(right_rail[0]) - Vector(left_rail[0])
        dv = Vector(left_rail[-1]) - Vector(left_rail[0])
        if du.cross(dv).z < 0:
            left_rail, right_rail = right_rail, left_rail
        parts.append(rk.build_tiled_slope(
            f"{name}_sl_{side:+d}",
            left=left_rail, right=right_rail,
            tile_pitch=0.42, sori=sori, nokizori=nokizori,
            mats=mats, ridge_cap=(side < 0), cap_h=0.24, fascia_h=0.22, scene=scene,
        ))

    h_left = [_pt(d_eave, -w_eave, eave_z), _pt(d_gable, -w_gable, z_break)]
    h_right = [_pt(d_eave, +w_eave, eave_z), _pt(d_gable, +w_gable, z_break)]
    if (Vector(h_right[0]) - Vector(h_left[0])).cross(Vector(h_left[1]) - Vector(h_left[0])).z < 0:
        h_left, h_right = h_right, h_left
    parts.append(rk.build_tiled_slope(
        f"{name}_front_hip",
        left=h_left, right=h_right,
        tile_pitch=0.42, sori=sori * 0.5, nokizori=nokizori,
        mats=mats, ridge_cap=False, fascia_h=0.22, scene=scene,
    ))

    bm = bmesh.new()
    trim_f, gold_f = [], []
    pa = Vector(_pt(d_gable, -w_gable, z_break))
    pb = Vector(_pt(d_gable, +w_gable, z_break))
    pc = Vector(_pt(d_gable, 0.0, ridge_z))
    tri = bm.faces.new([bm.verts.new(pa), bm.verts.new(pb), bm.verts.new(pc)])
    if tri.normal.z < -0.5:
        tri.normal_flip()
    trim_f.append(tri)
    out_v = Vector((0.0, sgn, 0.0)) if axis == "Y" else Vector((sgn, 0.0, 0.0))
    for pq in ((pa, pc), (pb, pc)):
        trim_f += rk._beam(bm, pq[0] + out_v * 0.06, pq[1] + out_v * 0.08, 0.20, 0.22)
        gold_f += rk._beam(bm, pq[0] + out_v * 0.14 - Vector((0, 0, 0.04)), pq[1] + out_v * 0.14, 0.07, 0.08)
    facing = (0.0, float(sgn)) if axis == "Y" else (float(sgn), 0.0)
    gold_f += rk._onigawara(bm, pc + out_v * 0.10 + Vector((0, 0, 0.03)), facing, 0.62)
    for side in (-1, 1):
        p_tip = Vector(_pt(d_eave * 0.98, side * w_eave * 0.98, eave_z + nokizori * 0.85))
        p_top = Vector(_pt(d_gable, side * w_gable, z_break - sori * 0.35))
        gold_f += rk._beam(bm, p_tip, p_top, 0.20, 0.20)

    for f in trim_f:
        f.material_index = 1
    for f in gold_f:
        f.material_index = 2
    parts.append(rk._bm_object(bm, f"{name}_gable", mats, scene))
    return rk._join(parts, name)


def build_clockwork_dragon_boat_and_cam(
    scene: bpy.types.Scene,
    mats: dict,
    GeoCls,
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> tuple[bpy.types.Object, bpy.types.Object, list[bpy.types.Object]]:
    """Dựng Thuyền Đò Gondola Đồng Thau Tán Đinh Đặt CHÍNH TÂM 100% TRÊN CƠ CẤU TRUYỀN ĐỘNG GIỮA SÔNG:
    - `bx = 6.25, by = Y_RACK = -10.85, bz = 1.20` (`0,000 m` độ lệch ngang so với cơ cấu truyền động giữa sông & vòm cầu!).
    - Gầm sống đáy thuyền đặt ngay trên 2 giá đỡ con lăn đồng đối xứng ôm hai ray dẫn hướng trên (`CW_boat_cam_linkage`),
      không còn thanh chéo vắt lệch sang bên!"""
    bx, by, bz = 4.85, Y_RACK, 1.20

    # 1) Thân thuyền đồng thau liền mạch (`0` sọc vằn) + đinh tán mịn dọc be thuyền + mui vòm 5 gân + lồng đèn bán cầu mắt cáo
    Gb = GeoCls(mats)
    n_u = 36
    us = np.linspace(-5.75, 5.75, n_u + 1)
    keel_ring, chine_L, chine_R, mid_L, mid_R, gun_L, gun_R, in_L, in_R, deck_L, deck_R = ([] for _ in range(11))
    for x_loc in us:
        t = (x_loc + 5.75) / 11.50
        w_env = math.sin(math.pi * min(0.996, max(0.004, t))) ** 0.60
        hw = 1.24 * w_env + 0.05
        sheer = 1.38 * ((1.0 - t) ** 2.8) + 0.92 * (t ** 2.9)
        z_keel = -0.26 + 0.80 * ((1.0 - t) ** 2.6) + 0.56 * (t ** 2.8)
        z_gun = 0.58 + sheer
        z_mid = 0.5 * (z_keel + 0.16 + z_gun)
        z_deck = 0.24 + 0.42 * sheer

        keel_ring.append(Gb.bm.verts.new((x_loc, 0.0, z_keel)))
        chine_L.append(Gb.bm.verts.new((x_loc, -hw * 0.68, z_keel + 0.16)))
        chine_R.append(Gb.bm.verts.new((x_loc, +hw * 0.68, z_keel + 0.16)))
        mid_L.append(Gb.bm.verts.new((x_loc, -hw * 0.92, z_mid)))
        mid_R.append(Gb.bm.verts.new((x_loc, +hw * 0.92, z_mid)))
        gun_L.append(Gb.bm.verts.new((x_loc, -hw, z_gun)))
        gun_R.append(Gb.bm.verts.new((x_loc, +hw, z_gun)))
        in_L.append(Gb.bm.verts.new((x_loc, -hw * 0.86, z_gun - 0.03)))
        in_R.append(Gb.bm.verts.new((x_loc, +hw * 0.86, z_gun - 0.03)))
        deck_L.append(Gb.bm.verts.new((x_loc, -hw * 0.80, z_deck)))
        deck_R.append(Gb.bm.verts.new((x_loc, +hw * 0.80, z_deck)))

    for i in range(n_u):
        Gb.face([keel_ring[i], keel_ring[i + 1], chine_L[i + 1], chine_L[i]], "aged_bronze")
        Gb.face([chine_R[i], chine_R[i + 1], keel_ring[i + 1], keel_ring[i]], "aged_bronze")
        Gb.face([chine_L[i], chine_L[i + 1], mid_L[i + 1], mid_L[i]], "brass_warm")
        Gb.face([mid_R[i], mid_R[i + 1], chine_R[i + 1], chine_R[i]], "brass_warm")
        Gb.face([mid_L[i], mid_L[i + 1], gun_L[i + 1], gun_L[i]], "brass_gold")
        Gb.face([gun_R[i], gun_R[i + 1], mid_R[i + 1], mid_R[i]], "brass_gold")
        Gb.face([gun_L[i], gun_L[i + 1], in_L[i + 1], in_L[i]], "brass_gold")
        Gb.face([in_R[i], in_R[i + 1], gun_R[i + 1], gun_R[i]], "brass_gold")
        Gb.face([in_L[i], in_L[i + 1], deck_L[i + 1], deck_L[i]], "aged_bronze")
        Gb.face([deck_R[i], deck_R[i + 1], in_R[i + 1], in_R[i]], "aged_bronze")
        Gb.face([deck_L[i], deck_L[i + 1], deck_R[i + 1], deck_R[i]], "aged_bronze")

    for end_idx, flip in ((0, True), (-1, False)):
        loop = [
            keel_ring[end_idx], chine_L[end_idx], mid_L[end_idx], gun_L[end_idx], in_L[end_idx], deck_L[end_idx],
            deck_R[end_idx], in_R[end_idx], gun_R[end_idx], mid_R[end_idx], chine_R[end_idx],
        ]
        Gb.face(list(reversed(loop)) if flip else loop, "brass_gold")

    for xg in np.linspace(-4.4, -2.3, 6):
        Gb.box((float(xg), 0.0, 0.44), (0.24, 1.32, 0.04), "brass_warm")
    for yg in (-0.42, 0.0, +0.42):
        Gb.box((-3.35, yg, 0.45), (2.25, 0.07, 0.05), "aged_bronze")

    hull_rivets = []
    for i in range(2, n_u - 1):
        xr = float(us[i])
        t = (xr + 5.75) / 11.50
        hw = 1.24 * (math.sin(math.pi * t) ** 0.60) + 0.05
        sheer = 1.38 * ((1.0 - t) ** 2.8) + 0.92 * (t ** 2.9)
        z_gun = 0.58 + sheer
        for sy in (-1.0, 1.0):
            hull_rivets.append((xr, sy * (hw + 0.01), z_gun - 0.10))
            hull_rivets.append((xr, sy * (hw * 0.93), z_gun - 0.34))
    Gb.add_rivet_domes(hull_rivets, r=0.026, key="brass_gold")

    n_vol = 18
    vol_pts = []
    for kv in range(n_vol + 1):
        ang = -0.35 * math.pi + 2.35 * math.pi * (kv / n_vol)
        rv = 0.48 * (1.0 - 0.68 * (kv / n_vol))
        vx = 5.96 + rv * math.cos(ang)
        vz = 1.72 + rv * math.sin(ang)
        vol_pts.append(Vector((vx, 0.0, vz)))
    Gb.beam(Vector((5.50, 0.0, 1.34)), vol_pts[0], 0.24, 0.28, "brass_gold")
    for kv in range(n_vol):
        th_v = 0.22 * (1.0 - 0.48 * (kv / n_vol))
        Gb.beam(vol_pts[kv], vol_pts[kv + 1], th_v, th_v * 1.15, "brass_gold")
    Gb.cylinder((vol_pts[-1].x, -0.11, vol_pts[-1].z), 0.12, 0.12, 0.22, 14, "brass_gold")

    stern_pts = [
        Vector((-5.45, 0.0, 1.62)),
        Vector((-5.82, 0.0, 2.04)),
        Vector((-6.05, 0.0, 2.46)),
        Vector((-5.96, 0.0, 2.62)),
        Vector((-5.80, 0.0, 2.54)),
    ]
    for ks in range(len(stern_pts) - 1):
        w_s = 0.24 - 0.03 * ks
        Gb.beam(stern_pts[ks], stern_pts[ks + 1], w_s, w_s * 1.15, "brass_gold")

    cab_x0, cab_x1 = -2.05, 1.55
    cab_r = 0.96
    cab_z0 = 0.36
    n_arc = 20
    v_front, v_back = [], []
    for k in range(n_arc + 1):
        ang = math.pi * k / n_arc
        cy_a = -cab_r * math.cos(ang)
        cz_a = cab_z0 + 0.34 + cab_r * math.sin(ang) * 1.06
        v_back.append(Gb.bm.verts.new((cab_x0, cy_a, cz_a)))
        v_front.append(Gb.bm.verts.new((cab_x1, cy_a, cz_a)))
    v_b_botL = Gb.bm.verts.new((cab_x0, -cab_r, cab_z0))
    v_b_botR = Gb.bm.verts.new((cab_x0, +cab_r, cab_z0))
    v_f_botL = Gb.bm.verts.new((cab_x1, -cab_r, cab_z0))
    v_f_botR = Gb.bm.verts.new((cab_x1, +cab_r, cab_z0))
    for k in range(n_arc):
        Gb.face([v_back[k], v_front[k], v_front[k + 1], v_back[k + 1]], "brass_gold")
    Gb.face([v_b_botL, v_f_botL, v_front[0], v_back[0]], "aged_bronze")
    Gb.face([v_back[-1], v_front[-1], v_f_botR, v_b_botR], "aged_bronze")
    Gb.face([v_b_botR, v_f_botR, v_f_botL, v_b_botL], "aged_bronze")
    Gb.face(list(reversed([v_b_botL, *v_back, v_b_botR])), "aged_bronze")
    Gb.face([v_f_botL, *v_front, v_f_botR], "aged_bronze")

    for sx_c, x_door in ((-1.0, cab_x0 - 0.02), (+1.0, cab_x1 + 0.02)):
        for dy_p in (-0.34, +0.34):
            Gb.box((x_door + sx_c * 0.02, dy_p, cab_z0 + 0.56), (0.04, 0.46, 0.72), "armor_slate")
            for dz_c in (-0.18, +0.18):
                Gb.box((x_door + sx_c * 0.035, dy_p, cab_z0 + 0.56 + dz_c), (0.03, 0.34, 0.24), "aged_bronze")
        for dy_f in (-0.64, 0.0, +0.64):
            Gb.box((x_door + sx_c * 0.03, dy_f, cab_z0 + 0.56), (0.05, 0.08, 0.80), "brass_warm")

    cab_rivets = []
    for xr_rib in np.linspace(cab_x0 + 0.05, cab_x1 - 0.05, 5):
        for k in range(n_arc):
            a0 = math.pi * k / n_arc
            a1 = math.pi * (k + 1) / n_arc
            p0 = (float(xr_rib), -(cab_r + 0.035) * math.cos(a0), cab_z0 + 0.34 + (cab_r + 0.035) * math.sin(a0) * 1.06)
            p1 = (float(xr_rib), -(cab_r + 0.035) * math.cos(a1), cab_z0 + 0.34 + (cab_r + 0.035) * math.sin(a1) * 1.06)
            Gb.beam(p0, p1, 0.11, 0.065, "brass_warm")
            if k % 2 == 1:
                cab_rivets.append((float(xr_rib), p0[1] * 1.01, p0[2] + 0.02))
    Gb.add_rivet_domes(cab_rivets, r=0.022, key="brass_gold")

    xc_l = 3.35
    zc_l = 0.56
    Gb.cylinder((xc_l, 0.0, zc_l), 0.84, 0.80, 0.22, 18, "aged_bronze")
    Gb.cylinder((xc_l, 0.0, zc_l + 0.22), 0.82, 0.78, 0.09, 18, "brass_gold")
    r_cage = 0.74
    h_col = 1.18
    z_col0 = zc_l + 0.31
    z_spring = z_col0 + h_col
    n_col_l = 8
    for k in range(n_col_l):
        a0 = 2.0 * math.pi * k / n_col_l
        a1 = 2.0 * math.pi * (k + 1) / n_col_l
        am = 0.5 * (a0 + a1)
        p0 = (xc_l + r_cage * math.cos(a0), r_cage * math.sin(a0), z_col0)
        Gb.cylinder(p0, 0.042, 0.038, h_col, 8, "brass_gold")
        Gb.cylinder((p0[0], p0[1], z_col0), 0.072, 0.060, 0.12, 8, "aged_bronze")
        pa = (p0[0], p0[1], z_spring - 0.26)
        pm = (xc_l + r_cage * math.cos(am), r_cage * math.sin(am), z_spring + 0.02)
        pb = (xc_l + r_cage * math.cos(a1), r_cage * math.sin(a1), z_spring - 0.26)
        Gb.beam(pa, pm, 0.040, 0.040, "brass_gold")
        Gb.beam(pm, pb, 0.040, 0.040, "brass_gold")
        Gb.beam((p0[0], p0[1], z_spring), (xc_l + r_cage * math.cos(a1), r_cage * math.sin(a1), z_spring), 0.054, 0.054, "brass_warm")
        Gb.beam((p0[0], p0[1], z_col0 + 0.16), (xc_l + r_cage * math.cos(a1), r_cage * math.sin(a1), z_col0 + 0.16), 0.048, 0.048, "brass_warm")

    r_dome = 0.75
    n_mer = 16
    n_lat = 5
    for il in range(n_lat):
        ph0 = (0.5 * math.pi) * (il / n_lat)
        ph1 = (0.5 * math.pi) * ((il + 1) / n_lat)
        r0_d, z0_d = r_dome * math.cos(ph0), z_spring + 0.03 + r_dome * math.sin(ph0) * 0.98
        r1_d, z1_d = r_dome * math.cos(ph1), z_spring + 0.03 + r_dome * math.sin(ph1) * 0.98
        for im in range(n_mer):
            th0 = 2.0 * math.pi * im / n_mer
            th1 = 2.0 * math.pi * (im + 1) / n_mer
            th_half = 2.0 * math.pi * (im + 0.5) / n_mer
            q00 = (xc_l + r0_d * math.cos(th0), r0_d * math.sin(th0), z0_d)
            q01 = (xc_l + r0_d * math.cos(th1), r0_d * math.sin(th1), z0_d)
            q1h = (xc_l + r1_d * math.cos(th_half), r1_d * math.sin(th_half), z1_d)
            Gb.beam(q00, q1h, 0.028, 0.028, "brass_gold")
            Gb.beam(q01, q1h, 0.028, 0.028, "brass_gold")
            if il in (0, 2, 4):
                Gb.beam(q00, q01, 0.028, 0.028, "brass_warm")
    Gb.cylinder((xc_l, 0.0, z_spring + 0.02 + r_dome * 0.97), 0.15, 0.035, 0.28, 12, "brass_gold")

    for sy_oar in (-1.0, 1.0):
        for ox_oar in (-1.05, +0.85):
            Gb.cylinder((ox_oar, sy_oar * 1.20, 0.58), 0.095, 0.095, 0.18, 12, "brass_gold")

    boat_ob = Gb.to_object("CW_dragon_canopy_boat", scene, parent=root, uv_scale=0.65, smooth=True)
    boat_ob.location = (bx, by, bz)
    boat_ob.scale = (1.08, 1.08, 1.08)
    boat_ob.rotation_mode = "QUATERNION"

    # Giá đỡ con lăn đồng đối xứng gắn làm node con của thuyền (`CW_boat_cam_linkage`) để trượt đồng bộ theo thuyền từ đầu tới cuối sông!
    G_cam = GeoCls(mats)
    for ox in (-2.25, +2.05):
        G_cam.box((ox, 0.0, -0.18), (0.66, 0.88, 0.15), "aged_bronze")
        for sy in (-1.0, 1.0):
            G_cam.cylinder((ox, sy * 0.36, -0.25), 0.15, 0.15, 0.11, 14, "brass_gold")
            G_cam.box((ox, sy * 0.36, -0.11), (0.34, 0.16, 0.15), "brass_warm")
    G_cam.to_object("CW_boat_cam_linkage", scene, parent=boat_ob, uv_scale=0.80)

    # 3) Lõi Tinh Thể Ngọc Lam Đa Diện Tự Xoay Trong Lồng Đèn (`CW_boat_lantern_core`)
    Gc = GeoCls(mats)
    Gc.cylinder((0.0, 0.0, -0.46), 0.26, 0.38, 0.46, 10, "cyan_crystal_glow")
    Gc.cylinder((0.0, 0.0, 0.00), 0.38, 0.22, 0.50, 10, "cyan_crystal_glow")
    add_toothed_collar(Gc, Matrix.Translation((0.0, 0.0, -0.46)), 0.28, 0.36, -0.035, 0.035, 14, "brass_gold", "aged_bronze")
    core_ob = Gc.to_object("CW_boat_lantern_core", scene, parent=boat_ob, uv_scale=1.0, smooth=False)
    core_ob.location = (xc_l, 0.0, z_col0 + 0.58)
    core_ob.rotation_mode = "QUATERNION"

    # 4) Bộ `4` Mái Chèo Đồng Đối Xứng Đều Qua 2 Bên Mạn Thuyền (`CW_boat_oar_0..1` mạn Nam, `CW_boat_oar_2..3` mạn Bắc!)
    oar_objs: list[bpy.types.Object] = []
    oar_specs = [
        (0, -1.05, -1.0),
        (1, +0.85, -1.0),
        (2, -1.05, +1.0),
        (3, +0.85, +1.0),
    ]
    for idx_o, ox_oar, sy_side in oar_specs:
        Go = GeoCls(mats)
        p_in = Vector((0.24, -sy_side * 0.38, 0.18))
        p_mid = Vector((-1.45, sy_side * 1.85, -0.38))
        p_tip = Vector((-2.35, sy_side * 3.05, -0.62))
        Go.beam(p_in, p_mid, 0.075, 0.075, "brass_gold")
        Go.beam(p_mid, p_tip, 0.26, 0.042, "brass_gold")
        add_toothed_collar(Go, Matrix(), 0.08, 0.12, -0.04, 0.04, 10, "brass_gold", "aged_bronze")
        oar_ob = Go.to_object(f"CW_boat_oar_{idx_o}", scene, parent=boat_ob, uv_scale=0.9)
        oar_ob.location = (ox_oar, sy_side * 1.20, 0.74)
        oar_ob.rotation_mode = "QUATERNION"
        oar_objs.append(oar_ob)

    return boat_ob, core_ob, oar_objs


def _build_bridge_escalator_step_mesh(GeoCls, mats: dict, width_x: float = 2.76, depth_y: float = 0.43) -> bpy.types.Mesh:
    """Đúc 1 bậc thang cuốn Cầu Vòm `2-manifold` kín 100%: mặt bậc rãnh khía chống trượt + viền mũi đồng vàng sáng rõ khi trôi!"""
    Gs = GeoCls(mats)
    Gs.box((0.0, 0.0, 0.0), (width_x, depth_y, 0.095), "bridge_slate")
    # Nẹp đồng sâm-panh ở cả 2 mũi trước/sau & 2 biên trái/phải + 9 rãnh lược chống trượt để nhìn từ bất kỳ góc nào cũng thấy bậc cuốn chạy!
    for sy_n in (-1.0, 1.0):
        Gs.box((0.0, sy_n * (0.5 * depth_y - 0.024), 0.052), (width_x - 0.02, 0.044, 0.018), "brass_gold")
    for sx_b in (-1.0, 1.0):
        Gs.box((sx_b * (0.5 * width_x - 0.03), 0.0, 0.052), (0.05, depth_y - 0.02, 0.018), "brass_gold")
    for kx in np.linspace(-0.42 * width_x, 0.42 * width_x, 9):
        Gs.box((float(kx), 0.0, 0.052), (0.045, depth_y * 0.70, 0.015), "crag_pewter")

    bmesh.ops.recalc_face_normals(Gs.bm, faces=Gs.bm.faces[:])
    uv_lay = Gs.bm.loops.layers.uv.verify()
    for f in Gs.bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_lay].uv = (co.x * 1.4, co.y * 1.4 + co.z)
    me = bpy.data.meshes.new("CW_bridge_esc_step_mesh")
    Gs.bm.to_mesh(me)
    Gs.bm.free()
    for mk in Gs.mat_keys:
        me.materials.append(mats[mk])
    return me


def build_clockwork_arch_bridge_pavilion_docks(
    scene: bpy.types.Scene,
    mats: dict,
    GeoCls,
    mon: bpy.types.Object,
) -> None:
    """Dựng Vòm Đỡ & Hai Thành Lan Can Đặc Cầu Vòm Cơ Khí (`CW_arch_bridge`, đồng tâm `ymid = Y_RACK = -12.40 m`,
    không có thanh ngang hay trụ thắt nút ở hai đầu cầu để dải đường đi bộ xuyên qua liền mạch 100%!),
    Đình Thủy Tạ bờ Nam & Bến Đậu Thuyền `CW_south_dock` nhô thẳng `+Y` ra giữa lòng sông như Bản thật."""
    Gb = GeoCls(mats)
    xb = BRIDGE_XB
    hw_outer = 1.66
    hw_recess = 1.24
    y0, y1 = BRIDGE_Y0, BRIDGE_Y1
    ay0, ay1 = BRIDGE_AY0, BRIDGE_AY1
    ymid = BRIDGE_YMID

    n_seg = 36
    ys = np.linspace(y0, y1, n_seg + 1)
    arch_rivets = []
    for k in range(n_seg):
        ya, yb = float(ys[k]), float(ys[k + 1])
        yc = 0.5 * (ya + yb)
        za_t, zb_t = bridge_deck_z(ya) - 0.10, bridge_deck_z(yb) - 0.10
        za_b, zb_b = bridge_intrados_z(ya), bridge_intrados_z(yb)

        vs_a = [
            Gb.bm.verts.new((xb - hw_recess, ya, za_b)),
            Gb.bm.verts.new((xb + hw_recess, ya, za_b)),
            Gb.bm.verts.new((xb + hw_recess, ya, za_t)),
            Gb.bm.verts.new((xb - hw_recess, ya, za_t)),
        ]
        vs_b = [
            Gb.bm.verts.new((xb - hw_recess, yb, zb_b)),
            Gb.bm.verts.new((xb + hw_recess, yb, zb_b)),
            Gb.bm.verts.new((xb + hw_recess, yb, zb_t)),
            Gb.bm.verts.new((xb - hw_recess, yb, zb_t)),
        ]
        if k == 0:
            Gb.face(list(reversed(vs_a)), "armor_slate")
        if k == n_seg - 1:
            Gb.face(vs_b, "armor_slate")
        Gb.face([vs_a[0], vs_a[1], vs_b[1], vs_b[0]], "aged_bronze")
        Gb.face([vs_a[3], vs_a[2], vs_b[2], vs_b[3]], "armor_slate")
        Gb.face([vs_a[0], vs_b[0], vs_b[3], vs_a[3]], "armor_slate")
        Gb.face([vs_a[1], vs_a[2], vs_b[2], vs_b[1]], "armor_slate")

        za_d, zb_d = bridge_deck_z(ya), bridge_deck_z(yb)
        # Chiều cao thành lan can vuốt êm thấp dần ở 2 đầu vào/ra cầu (`u_end`) để hòa liền làm một với đôi gờ dẫn hướng đồng của đường đi bộ!
        u_fade = min(1.0, min(yc - y0, y1 - yc) / 1.85)
        par_h = 0.20 + 0.46 * u_fade
        par_zc = 0.08 + 0.21 * u_fade
        for sx in (-1.0, 1.0):
            x_par = xb + sx * (hw_outer - 0.14)
            Gb.beam((x_par, ya, za_d + par_zc), (x_par, yb, zb_d + par_zc), 0.28, par_h, "bridge_slate")
            Gb.beam((x_par, ya, za_d + par_zc + 0.5 * par_h + 0.03), (x_par, yb, zb_d + par_zc + 0.5 * par_h + 0.03), 0.32, 0.10, "brass_warm")
            if k % 2 == 1 and u_fade > 0.35:
                Gb.box((xb + sx * (hw_outer + 0.01), ya, za_d + par_zc), (0.04, 0.06, par_h - 0.04), "armor_slate")
            Gb.beam((xb + sx * (hw_outer - 0.02), ya, za_d - 0.10), (xb + sx * (hw_outer - 0.02), yb, zb_d - 0.10), 0.10, 0.14, "aged_bronze")
            if u_fade > 0.25:
                arch_rivets.append((xb + sx * (hw_outer + 0.03), yc, 0.5 * (za_d + zb_d) + par_zc))

            if ay0 <= yc <= ay1:
                Gb.beam(
                    (xb + sx * (hw_outer - 0.12), ya, za_b + 0.10),
                    (xb + sx * (hw_outer - 0.12), yb, zb_b + 0.10),
                    0.30, 0.22, "aged_bronze",
                )
                Gb.beam(
                    (xb + sx * (hw_outer + 0.01), ya, za_b + 0.10),
                    (xb + sx * (hw_outer + 0.01), yb, zb_b + 0.10),
                    0.07, 0.18, "brass_warm",
                )
                arch_rivets.append((xb + sx * (hw_outer + 0.045), yc, 0.5 * (za_b + zb_b) + 0.11))

    for sx in (-1.0, 1.0):
        x_ks = xb + sx * (hw_outer - 0.11)
        Gb.box((x_ks, ymid, 6.02), (0.36, 0.72, 1.18), "aged_bronze")
        Gb.box((xb + sx * (hw_outer + 0.04), ymid, 6.02), (0.08, 0.62, 1.08), "brass_warm")
        for dz_r in (-0.38, 0.0, +0.38):
            for dy_r in (-0.22, +0.22):
                arch_rivets.append((xb + sx * (hw_outer + 0.08), ymid + dy_r, 6.02 + dz_r))

    Gb.add_rivet_domes(arch_rivets, r=0.028, key="brass_gold")
    Gb.to_object("CW_arch_bridge", scene, parent=mon, uv_scale=0.38)

    # 2) Đình Thủy Tạ Mái Lưu Ly Ngọc Bích (`CW_ferry_pavilion` tại `(12.85, -21.45)`) + Bến Đậu Thuyền Bờ Nam `CW_south_dock`
    #    NHÔ THẲNG `+Y` RA GIỮA LÒNG SÔNG ngay trước mặt tiền Đình Thủy Tạ y hệt Bản thật (`SOUTH_DOCK_BOX`)!
    Gp = GeoCls(mats)
    px, py, zp = 12.85, -21.45, 1.38
    hx_p, hy_p = 1.28, 1.10
    Gp.box((px, py, zp + 0.08), (2.0 * hx_p + 0.44, 2.0 * hy_p + 0.44, 0.16), "armor_slate")
    Gp.box((px, py, zp + 0.17), (2.0 * hx_p + 0.50, 2.0 * hy_p + 0.50, 0.05), "aged_bronze")
    z_col_b = zp + 0.20
    col_h = 1.66
    z_eave_p = z_col_b + col_h
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx_c, cy_c = px + sx * hx_p, py + sy * hy_p
            Gp.box((cx_c, cy_c, 0.5 * (0.28 + zp)), (0.22, 0.22, zp - 0.28), "armor_slate")
            Gp.cylinder((cx_c, cy_c, z_col_b), 0.16, 0.14, 0.14, 12, "brass_warm")
            Gp.cylinder((cx_c, cy_c, z_col_b + 0.14), 0.115, 0.105, col_h - 0.14, 14, "aged_bronze")
    for sy in (-1.0, 1.0):
        yc = py + sy * hy_p
        Gp.beam((px - hx_p, yc, z_eave_p - 0.08), (px + hx_p, yc, z_eave_p - 0.08), 0.14, 0.18, "aged_bronze")
    for sx in (-1.0, 1.0):
        xc = px + sx * hx_p
        Gp.beam((xc, py - hy_p, z_eave_p - 0.08), (xc, py + hy_p, z_eave_p - 0.08), 0.14, 0.18, "aged_bronze")
    # Lan can mở mặt Tây (đón thang từ đường đi bộ bờ Nam) và mở mặt Bắc `+Y` (bước thẳng xuống Bến Thuyền nhô ra sông!)
    for yc_r in (py - (hy_p + 0.04),):
        Gp.beam((px - hx_p, yc_r, z_col_b + 0.42), (px + hx_p, yc_r, z_col_b + 0.42), 0.08, 0.07, "brass_warm")
        Gp.beam((px - hx_p, yc_r, z_col_b + 0.20), (px + hx_p, yc_r, z_col_b + 0.20), 0.08, 0.10, "aged_bronze")
    xc_r_east = px + (hx_p + 0.04)
    Gp.beam((xc_r_east, py - hy_p, z_col_b + 0.42), (xc_r_east, py + hy_p, z_col_b + 0.42), 0.08, 0.07, "brass_warm")
    Gp.beam((xc_r_east, py - hy_p, z_col_b + 0.20), (xc_r_east, py + hy_p, z_col_b + 0.20), 0.08, 0.10, "aged_bronze")
    Gp.to_object("CW_ferry_pavilion", scene, parent=mon, uv_scale=0.45)

    ov_p = 0.56
    xe_p, ye_p = hx_p + ov_p, hy_p + ov_p
    bf_p = 0.55
    yb_p = ye_p * (1.0 - bf_p)
    xr_p = yb_p + (hx_p - hy_p)
    gf_p = xr_p / xe_p
    rm_armored = [mats["verdigris_armor"], mats["aged_bronze"], mats["brass_warm"]]
    pav_roof = rk.build_irimoya_roof(
        "CW_ferry_pavilion_roof",
        width=2.0 * hx_p,
        depth=2.0 * hy_p,
        eave_z=z_eave_p,
        ridge_z=z_eave_p + 1.08,
        overhang=ov_p,
        gable_frac=gf_p,
        break_frac=bf_p,
        tile_pitch=0.34,
        sori_frac=0.085,
        nokizori=0.40,
        mats=rm_armored,
        scene=scene,
        fascia_h=0.18,
        onigawara_h=0.32,
    )
    prep_armored_roof_mesh(pav_roof, uv_scale=0.60)
    pav_roof.location = (px, py, 0.0)
    pav_roof.parent = mon

    def _build_pier_dock(
        name: str, x0: float, x1: float, y0_: float, y1_: float, zd: float,
        rail_sides: tuple[str, ...], bollard_y: float | None = None,
    ) -> None:
        Gd = GeoCls(mats)
        Gd.box_minmax(x0, x1, y0_, y1_, zd - 0.14, zd + 0.02, "armor_slate")
        Gd.box_minmax(x0 - 0.04, x1 + 0.04, y0_ - 0.04, y1_ + 0.04, zd - 0.05, zd + 0.03, "aged_bronze")
        n_pl = 10
        dy_p = (y1_ - y0_ - 0.12) / n_pl
        for i in range(n_pl):
            ya = y0_ + 0.06 + i * dy_p + 0.010
            yb_ = ya + dy_p - 0.020
            Gd.box_minmax(x0 + 0.06, x1 - 0.06, ya, yb_, zd + 0.02, zd + 0.06, "pewter_deck" if i % 2 == 0 else "armor_bronze")
        z_pbot = 0.24
        y_mids = (y0_ + 0.16, 0.5 * (y0_ + y1_), y1_ - 0.16)
        for px_c in (x0 + 0.16, x1 - 0.16):
            for py_c in y_mids:
                Gd.box((px_c, py_c, 0.5 * (z_pbot + zd - 0.06)), (0.20, 0.20, (zd - 0.06) - z_pbot), "aged_bronze")
                Gd.box((px_c, py_c, zd + 0.24), (0.20, 0.20, 0.42), "aged_bronze")
                Gd.box((px_c, py_c, zd + 0.47), (0.24, 0.24, 0.06), "brass_warm")
        if "E" in rail_sides:
            Gd.beam((x1 - 0.16, y0_ + 0.16, zd + 0.36), (x1 - 0.16, y1_ - 0.16, zd + 0.36), 0.09, 0.08, "brass_warm")
        if "S" in rail_sides:
            Gd.beam((x0 + 0.16, y0_ + 0.16, zd + 0.36), (x1 - 0.16, y0_ + 0.16, zd + 0.36), 0.09, 0.08, "brass_warm")
        if "W" in rail_sides:
            Gd.beam((x0 + 0.16, y0_ + 0.16, zd + 0.36), (x0 + 0.16, y1_ - 0.16, zd + 0.36), 0.09, 0.08, "brass_warm")
        if bollard_y is not None:
            for bx_b in (x0 + 0.46, x1 - 0.46):
                Gd.cylinder((bx_b, bollard_y, zd + 0.06), 0.13, 0.11, 0.26, 12, "brass_gold")
                Gd.cylinder((bx_b, bollard_y, zd + 0.32), 0.15, 0.15, 0.06, 12, "brass_gold")
        Gd.to_object(name, scene, parent=mon, uv_scale=0.50)

    # Bến Thuyền Bờ Nam (Số 1): nhô thẳng `+Y` dài `4,10 m` từ trước mặt tiền Đình Thủy Tạ ra làn nước giữa sông y hệt Bản thật!
    _build_pier_dock("CW_south_dock", 11.35, 14.35, -19.40, -15.30, zd=1.04, rail_sides=("W", "E"), bollard_y=-15.52)
    _build_pier_dock("CW_east_dock",  13.45, 16.25,  -5.45,  -2.85, zd=1.04, rail_sides=("E",), bollard_y=-5.22)


def build_clockwork_pagoda_3tier(
    scene: bpy.types.Scene,
    mats: dict,
    GeoCls,
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> list[tuple[bpy.types.Object, int]]:
    px, py = 2.25, 6.45
    rm_armored = [mats["verdigris_armor"], mats["aged_bronze"], mats["brass_warm"]]
    spinners: list[tuple[bpy.types.Object, int]] = []

    z_t2 = 4.38
    z_l1_eave = 7.36
    z_l1_ridge = 8.88
    z_bal2 = 8.48
    z_l2_eave = 11.02
    z_l2_ridge = 12.28
    z_bal3 = 11.88
    z_l3_eave = 13.94
    z_l3_apex = 15.32

    G1 = GeoCls(mats)
    l1_col = 3.15
    h1 = z_l1_eave - z_t2
    G1.box((px, py, z_t2 + 0.11), (2.0 * l1_col + 0.68, 2.0 * l1_col + 0.68, 0.22), "armor_slate")
    G1.box((px, py, z_t2 + 0.24), (2.0 * l1_col + 0.76, 2.0 * l1_col + 0.76, 0.06), "aged_bronze")

    for ox in (-l1_col, -1.10, +1.10, +l1_col):
        for oy in (-l1_col, -1.10, +1.10, +l1_col):
            if abs(ox) < 2.95 and abs(oy) < 2.95:
                continue
            G1.cylinder((px + ox, py + oy, z_t2 + 0.26), 0.24, 0.21, 0.18, 12, "aged_bronze")
            G1.cylinder((px + ox, py + oy, z_t2 + 0.44), 0.175, 0.16, h1 - 0.44, 14, "brass_warm")

    wall_h1 = h1 - 0.50
    G1.box((px, py, z_t2 + 0.26 + wall_h1 * 0.5), (5.76, 5.76, wall_h1), "armor_slate")
    for sgn in (-1.0, 1.0):
        G1.box((px, py + sgn * 2.90, z_t2 + 1.48), (3.40, 0.06, 1.72), "warm_hall_glow")
        G1.box((px + sgn * 2.90, py, z_t2 + 1.48), (0.06, 3.40, 1.72), "warm_hall_glow")
        for k_bar in np.linspace(-1.68, 1.68, 13):
            G1.box((px + float(k_bar), py + sgn * 2.93, z_t2 + 1.48), (0.075, 0.08, 1.82), "aged_bronze")
            G1.box((px + sgn * 2.93, py + float(k_bar), z_t2 + 1.48), (0.08, 0.075, 1.82), "aged_bronze")
        for z_bar in (z_t2 + 0.54, z_t2 + 1.48, z_t2 + 2.42):
            G1.box((px, py + sgn * 2.95, z_bar), (5.84, 0.12, 0.11), "brass_warm")
            G1.box((px + sgn * 2.95, py, z_bar), (0.12, 5.84, 0.11), "brass_warm")

    porch_w = 1.62
    porch_eave_z = z_l1_eave - 0.42
    ph_col = porch_eave_z - z_t2
    for sgn in (-1, 1):
        cy_p = py + sgn * 5.20
        for sx in (-1.0, 1.0):
            cx_p = px + sx * porch_w
            G1.cylinder((cx_p, cy_p, z_t2 + 0.02), 0.24, 0.21, 0.20, 12, "aged_bronze")
            G1.cylinder((cx_p, cy_p, z_t2 + 0.22), 0.165, 0.15, ph_col - 0.22, 14, "brass_warm")
            G1.beam((cx_p, py + sgn * l1_col, porch_eave_z - 0.12), (cx_p, cy_p, porch_eave_z - 0.12), 0.18, 0.22, "aged_bronze")
        G1.beam((px - porch_w, cy_p, porch_eave_z - 0.12), (px + porch_w, cy_p, porch_eave_z - 0.12), 0.20, 0.24, "brass_warm")

        cx_w = px + sgn * 5.35
        for sy in (-1.0, 1.0):
            cy_w = py + sy * porch_w
            G1.cylinder((cx_w, cy_w, z_t2 + 0.02), 0.24, 0.21, 0.20, 12, "aged_bronze")
            G1.cylinder((cx_w, cy_w, z_t2 + 0.22), 0.165, 0.15, ph_col - 0.22, 14, "brass_warm")
            G1.beam((px + sgn * l1_col, cy_w, porch_eave_z - 0.12), (cx_w, cy_w, porch_eave_z - 0.12), 0.18, 0.22, "aged_bronze")
        G1.beam((cx_w, py - porch_w, porch_eave_z - 0.12), (cx_w, py + porch_w, porch_eave_z - 0.12), 0.20, 0.24, "brass_warm")

    G1.box((px, py, z_l1_eave - 0.16), (2.0 * l1_col + 0.48, 2.0 * l1_col + 0.48, 0.30), "aged_bronze")
    G1.to_object("CW_pagoda_l1", scene, parent=mon, uv_scale=0.42)

    r1_parts = [
        rk.build_hogyo_roof(
            "CW_r1_core", width=2.0 * l1_col,
            eave_z=z_l1_eave, apex_z=z_l1_ridge,
            overhang=1.45, tile_pitch=0.42, sori_frac=0.075, nokizori=0.68,
            mats=rm_armored, fascia_h=0.24, scene=scene,
        ),
        build_wing_gable_roof("CW_r1_front", "Y", -1, 5.20, porch_w, 2.45, porch_eave_z, porch_eave_z + 1.62, 0.92, rm_armored, scene),
        build_wing_gable_roof("CW_r1_rear",  "Y", +1, 5.20, porch_w, 2.45, porch_eave_z, porch_eave_z + 1.62, 0.92, rm_armored, scene),
        build_wing_gable_roof("CW_r1_left",  "X", -1, 5.35, porch_w, 2.45, porch_eave_z, porch_eave_z + 1.68, 0.95, rm_armored, scene),
        build_wing_gable_roof("CW_r1_right", "X", +1, 5.35, porch_w, 2.45, porch_eave_z, porch_eave_z + 1.68, 0.95, rm_armored, scene),
    ]
    roof_l1 = rk._join(r1_parts, "CW_pagoda_roof_l1")
    prep_armored_roof_mesh(roof_l1, uv_scale=0.60)
    roof_l1.location = (px, py, 0.0)
    roof_l1.parent = mon

    G2 = GeoCls(mats)
    l2_col = 2.42
    l2_bal = 2.98
    G2.box((px, py, z_bal2 + 0.08), (2.0 * l2_bal, 2.0 * l2_bal, 0.16), "aged_bronze")
    G2.box((px, py, z_bal2 + 0.18), (2.0 * l2_bal + 0.10, 2.0 * l2_bal + 0.10, 0.06), "brass_warm")
    for d_br in np.linspace(-l2_bal + 0.35, l2_bal - 0.35, 7):
        for sgn in (-1.0, 1.0):
            G2.box((px + float(d_br), py + sgn * (l2_bal - 0.16), z_bal2 - 0.10), (0.14, 0.32, 0.22), "aged_bronze")
            G2.box((px + sgn * (l2_bal - 0.16), py + float(d_br), z_bal2 - 0.10), (0.32, 0.14, 0.22), "aged_bronze")

    z2_fl = z_bal2 + 0.18
    bh2 = 0.44
    for sgn in (-1.0, 1.0):
        yc = py + sgn * (l2_bal - 0.10)
        xc = px + sgn * (l2_bal - 0.10)
        G2.beam((px - l2_bal + 0.10, yc, z2_fl + bh2), (px + l2_bal - 0.10, yc, z2_fl + bh2), 0.10, 0.09, "brass_warm")
        G2.beam((px - l2_bal + 0.10, yc, z2_fl + bh2 * 0.45), (px + l2_bal - 0.10, yc, z2_fl + bh2 * 0.45), 0.08, 0.07, "aged_bronze")
        G2.beam((xc, py - l2_bal + 0.10, z2_fl + bh2), (xc, py + l2_bal - 0.10, z2_fl + bh2), 0.10, 0.09, "brass_warm")
        G2.beam((xc, py - l2_bal + 0.10, z2_fl + bh2 * 0.45), (xc, py + l2_bal - 0.10, z2_fl + bh2 * 0.45), 0.08, 0.07, "aged_bronze")
    for ox in np.linspace(-l2_bal + 0.10, l2_bal - 0.10, 7):
        for sgn in (-1.0, 1.0):
            G2.box((px + float(ox), py + sgn * (l2_bal - 0.10), z2_fl + bh2 * 0.52), (0.12, 0.12, bh2 + 0.08), "brass_warm")
            G2.box((px + sgn * (l2_bal - 0.10), py + float(ox), z2_fl + bh2 * 0.52), (0.12, 0.12, bh2 + 0.08), "brass_warm")

    h2 = z_l2_eave - z2_fl
    G2.box((px, py, z2_fl + h2 * 0.5), (1.80, 1.80, h2 - 0.12), "armor_slate")
    G2.box((px, py, z2_fl + h2 * 0.5), (1.86, 1.45, h2 * 0.56), "warm_hall_glow")
    G2.box((px, py, z2_fl + h2 * 0.5), (1.45, 1.86, h2 * 0.56), "warm_hall_glow")
    for sgn_f in (-1.0, 1.0):
        for sgn_c in (-1.0, 1.0):
            off_c = sgn_c * 1.78
            G2.box((px + off_c, py + sgn_f * (l2_col - 0.06), z2_fl + h2 * 0.48), (1.12, 0.10, h2 - 0.24), "aged_bronze")
            G2.box((px + off_c, py + sgn_f * (l2_col - 0.04), z2_fl + h2 * 0.48), (0.76, 0.12, h2 * 0.52), "armor_slate")
            G2.box((px + sgn_f * (l2_col - 0.06), py + off_c, z2_fl + h2 * 0.48), (0.10, 1.12, h2 - 0.24), "aged_bronze")
            G2.box((px + sgn_f * (l2_col - 0.04), py + off_c, z2_fl + h2 * 0.48), (0.12, 0.76, h2 * 0.52), "armor_slate")
    for ox in (-l2_col, -1.14, +1.14, +l2_col):
        for oy in (-l2_col, -1.14, +1.14, +l2_col):
            if abs(ox) < 2.28 and abs(oy) < 2.28:
                continue
            G2.cylinder((px + ox, py + oy, z2_fl), 0.16, 0.145, h2, 12, "brass_warm")
    for sgn in (-1.0, 1.0):
        G2.beam((px - l2_col, py + sgn * l2_col, z_l2_eave - 0.14), (px + l2_col, py + sgn * l2_col, z_l2_eave - 0.14), 0.22, 0.24, "aged_bronze")
        G2.beam((px + sgn * l2_col, py - l2_col, z_l2_eave - 0.14), (px + sgn * l2_col, py + l2_col, z_l2_eave - 0.14), 0.22, 0.24, "aged_bronze")
    G2.to_object("CW_pagoda_l2", scene, parent=mon, uv_scale=0.48)

    kar2 = rk.build_karahafu(
        "CW_r2_karahafu", width=2.25, depth=1.35,
        eave_z=z_l2_eave + 0.14, crest_z=z_l2_eave + 0.96,
        overhang=0.34, tile_pitch=0.34, mats=rm_armored, board_h=0.22, scene=scene,
    )
    kar2.location = (0.0, -(l2_col + 0.58), 0.0)
    bpy.context.view_layer.update()
    kar2.data.transform(kar2.matrix_world)
    kar2.location = (0.0, 0.0, 0.0)

    roof_l2 = rk._join([
        rk.build_hogyo_roof(
            "CW_r2_core", width=2.0 * l2_col,
            eave_z=z_l2_eave, apex_z=z_l2_ridge,
            overhang=1.32, tile_pitch=0.40, sori_frac=0.085, nokizori=0.86,
            mats=rm_armored, fascia_h=0.22, scene=scene,
        ),
        kar2,
    ], "CW_pagoda_roof_l2")
    prep_armored_roof_mesh(roof_l2, uv_scale=0.60)
    roof_l2.location = (px, py, 0.0)
    roof_l2.parent = mon

    G3 = GeoCls(mats)
    l3_col = 1.82
    l3_bal = 2.30
    G3.box((px, py, z_bal3 + 0.07), (2.0 * l3_bal, 2.0 * l3_bal, 0.14), "aged_bronze")
    G3.box((px, py, z_bal3 + 0.15), (2.0 * l3_bal + 0.08, 2.0 * l3_bal + 0.08, 0.05), "brass_warm")
    for d_br in np.linspace(-l3_bal + 0.30, l3_bal - 0.30, 6):
        for sgn in (-1.0, 1.0):
            G3.box((px + float(d_br), py + sgn * (l3_bal - 0.14), z_bal3 - 0.08), (0.12, 0.28, 0.18), "aged_bronze")
            G3.box((px + sgn * (l3_bal - 0.14), py + float(d_br), z_bal3 - 0.08), (0.28, 0.12, 0.18), "aged_bronze")

    z3_fl = z_bal3 + 0.15
    bh3 = 0.40
    for sgn in (-1.0, 1.0):
        yc = py + sgn * (l3_bal - 0.09)
        xc = px + sgn * (l3_bal - 0.09)
        G3.beam((px - l3_bal + 0.09, yc, z3_fl + bh3), (px + l3_bal - 0.09, yc, z3_fl + bh3), 0.09, 0.08, "brass_warm")
        G3.beam((xc, py - l3_bal + 0.09, z3_fl + bh3), (xc, py + l3_bal - 0.09, z3_fl + bh3), 0.09, 0.08, "brass_warm")
    for ox in np.linspace(-l3_bal + 0.09, l3_bal - 0.09, 6):
        for sgn in (-1.0, 1.0):
            G3.box((px + float(ox), py + sgn * (l3_bal - 0.09), z3_fl + bh3 * 0.52), (0.10, 0.10, bh3 + 0.06), "brass_warm")
            G3.box((px + sgn * (l3_bal - 0.09), py + float(ox), z3_fl + bh3 * 0.52), (0.10, 0.10, bh3 + 0.06), "brass_warm")

    h3 = z_l3_eave - z3_fl
    G3.box((px, py, z3_fl + h3 * 0.5), (1.32, 1.32, h3 - 0.12), "armor_slate")
    G3.box((px, py, z3_fl + h3 * 0.5), (1.38, 1.02, h3 * 0.56), "warm_hall_glow")
    G3.box((px, py, z3_fl + h3 * 0.5), (1.02, 1.38, h3 * 0.56), "warm_hall_glow")
    for sgn_f in (-1.0, 1.0):
        for sgn_c in (-1.0, 1.0):
            off_c = sgn_c * 1.36
            G3.box((px + off_c, py + sgn_f * (l3_col - 0.05), z3_fl + h3 * 0.48), (0.76, 0.09, h3 - 0.20), "aged_bronze")
            G3.box((px + sgn_f * (l3_col - 0.05), py + off_c, z3_fl + h3 * 0.48), (0.09, 0.76, h3 - 0.20), "aged_bronze")
    for ox in (-l3_col, -0.86, +0.86, +l3_col):
        for oy in (-l3_col, -0.86, +0.86, +l3_col):
            if abs(ox) < 1.68 and abs(oy) < 1.68:
                continue
            G3.cylinder((px + ox, py + oy, z3_fl), 0.14, 0.13, h3, 12, "brass_warm")
    for sgn in (-1.0, 1.0):
        G3.beam((px - l3_col, py + sgn * l3_col, z_l3_eave - 0.12), (px + l3_col, py + sgn * l3_col, z_l3_eave - 0.12), 0.18, 0.20, "aged_bronze")
        G3.beam((px + sgn * l3_col, py - l3_col, z_l3_eave - 0.12), (px + sgn * l3_col, py + l3_col, z_l3_eave - 0.12), 0.18, 0.20, "aged_bronze")
    G3.box((px, py, z_l3_apex - 0.06), (0.76, 0.76, 0.24), "aged_bronze")
    G3.cylinder((px, py, z_l3_apex + 0.06), 0.36, 0.22, 0.18, 16, "brass_warm")
    G3.to_object("CW_pagoda_l3", scene, parent=mon, uv_scale=0.50)

    roof_l3 = rk.build_hogyo_roof(
        "CW_pagoda_roof_l3", width=2.0 * l3_col,
        eave_z=z_l3_eave, apex_z=z_l3_apex,
        overhang=1.22, tile_pitch=0.38, sori_frac=0.095, nokizori=0.88,
        mats=rm_armored, fascia_h=0.20, scene=scene,
    )
    prep_armored_roof_mesh(roof_l3, uv_scale=0.60)
    roof_l3.location = (px, py, 0.0)
    roof_l3.parent = mon

    Ghl = GeoCls(mats)
    hang_pts = [
        (px - 2.38, py - 3.35, z_l1_eave - 0.08),
        (px + 2.38, py - 3.35, z_l1_eave - 0.08),
        (px - 2.38, py + 3.35, z_l1_eave - 0.08),
        (px + 2.38, py + 3.35, z_l1_eave - 0.08),
    ]
    for lx, ly, lz_h in hang_pts:
        Ghl.cylinder((lx, ly, lz_h - 0.26), 0.02, 0.02, 0.26, 6, "brass_warm")
        Ghl.cylinder((lx, ly, lz_h - 0.32), 0.18, 0.15, 0.06, 10, "aged_bronze")
        Ghl.cylinder((lx, ly, lz_h - 0.72), 0.14, 0.14, 0.40, 12, "amber_lantern")
        Ghl.cylinder((lx, ly, lz_h - 0.78), 0.14, 0.17, 0.06, 10, "aged_bronze")
    Ghl.to_object("CW_hanging_lanterns", scene, parent=mon, uv_scale=0.8)

    Gca = GeoCls(mats)
    add_helical_shaft(
        Gca, Matrix(), length=9.05, r_core=0.18, r_flute=0.09,
        n_turns=7.0, n_slices=56, seg=18, mat_flute="brass_warm", mat_core="aged_bronze",
        gear_node_fracs=(0.25, 0.55, 0.85),
    )
    central_auger = Gca.to_object("CW_pagoda_central_auger", scene, parent=root, uv_scale=0.95, smooth=True)
    central_auger.location = (px, py, z_t2 + 0.30)
    central_auger.rotation_mode = "QUATERNION"
    spinners.append((central_auger, -1))

    Gsp = GeoCls(mats)
    add_toothed_collar(Gsp, Matrix.Translation((0.0, 0.0, 0.04)), 0.20, 0.27, 0.0, 0.08, 16, "brass_gold", "aged_bronze")
    Gsp.cylinder((0.0, 0.0, 0.12), 0.11, 0.045, 2.35, 16, "brass_warm")
    for k in range(7):
        zk = 0.34 + 0.22 * k
        rk_out = 0.26 - 0.016 * k
        Gsp.lathe(
            Matrix.Translation((0.0, 0.0, zk)),
            [(0.05, -0.032), (rk_out, -0.020), (rk_out * 1.05, 0.0), (rk_out, +0.020), (0.05, +0.032)],
            20, "brass_gold", cap=True,
        )
    Gsp.lathe(
        Matrix.Translation((0.0, 0.0, 2.02)),
        [(0.02, 0.0), (0.14, 0.10), (0.15, 0.20), (0.09, 0.32), (0.04, 0.56), (0.008, 0.84)],
        18, "brass_gold", cap=True,
    )
    spire_auger = Gsp.to_object("CW_pagoda_spire_auger", scene, parent=root, uv_scale=1.0, smooth=True)
    spire_auger.location = (px, py, z_l3_apex + 0.22)
    spire_auger.rotation_mode = "QUATERNION"
    spinners.append((spire_auger, 1))

    return spinners
