r"""
Kiến Trúc Thượng Tầng, Núi Thép Đa Diện, Học Viện Pythagoras, Biển Sóng Đồng Samos & Đại Điện Vòm Vàng Olympus
(`_samos_olympus_clockwork_superstructures.py` — Chế độ C `horological_idle`).
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import _aaa_monument_kit as kit
from gear_math import outer_radius
import _samos_olympus_clockwork_kit as ck

MM = ck.MM


# ==============================================================================
# 1. CẮT MỞ KHE LAN CAN TẠI MIỆNG CẦU THANG (`blocked_stair_mouths == []`)
# ==============================================================================

def stair_mouth_rects(pad: float = 0.25) -> list[tuple[float, float, float, float, float]]:
    sc, sl, sr, st = ck.STAIR_CENTRAL, ck.STAIR_LEFT, ck.STAIR_RIGHT, ck.STAIR_TREE_SIDE
    return [
        # Đỉnh & chân thang giữa
        (sc["x"] - sc["w"] * 0.5 - pad, sc["y0"] - 0.9 - pad, sc["x"] + sc["w"] * 0.5 + pad, sc["y0"] + 0.9 + pad, ck.Z_TERRACE),
        (sc["x"] - sc["w"] * 0.5 - pad, sc["y1"] - 0.9 - pad, sc["x"] + sc["w"] * 0.5 + pad, sc["y1"] + 0.9 + pad, ck.Z_TEMPLE),
        # Đỉnh & chân thang trái
        (sl["x"] - sl["w"] * 0.5 - 0.65 - pad, sl["y0"] - 1.0 - pad, sl["x"] + sl["w"] * 0.5 + 0.65 + pad, sl["y0"] + 1.0 + pad, ck.Z_PLAZA),
        (sl["x"] - sl["w"] * 0.5 - 0.65 - pad, sl["y1"] - 1.0 - pad, sl["x"] + sl["w"] * 0.5 + 0.65 + pad, sl["y1"] + 1.1 + pad, ck.Z_TEMPLE),
        # Đỉnh & chân thang phải (mở rộng cửa đón thang cuốn lên Sân Cây Thần #1 -> 0 thanh lan can chắn lối!)
        (sr["x"] - sr["w"] * 0.5 - 0.85 - pad, sr["y0"] - 1.2 - pad, sr["x"] + sr["w"] * 0.5 + 0.85 + pad, sr["y0"] + 1.2 + pad, ck.Z_PLAZA),
        (sr["x"] - sr["w"] * 0.5 - 0.95 - pad, sr["y1"] - 1.8 - pad, sr["x"] + sr["w"] * 0.5 + 0.95 + pad, sr["y1"] + 1.8 + pad, ck.Z_TREE),
        # Đỉnh & chân thang hông phải xuống sân cổ thụ
        (st["x0"] - 0.9 - pad, st["y"] - st["w"] * 0.5 - 0.55 - pad, st["x0"] + 0.9 + pad, st["y"] + st["w"] * 0.5 + 0.55 + pad, ck.Z_TEMPLE),
        (st["x1"] - 0.9 - pad, st["y"] - st["w"] * 0.5 - 0.55 - pad, st["x1"] + 0.9 + pad, st["y"] + st["w"] * 0.5 + 0.55 + pad, ck.Z_TREE),
    ]


def cut_rail_2d(pts: list[tuple[float, float]], z_rail: float, mouths: list[tuple[float, float, float, float, float]]):
    holes = [(x0, y0, x1, y1) for x0, y0, x1, y1, zm in mouths if abs(zm - z_rail) < 0.80]
    out, cur = [], [pts[0]]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        ivs = []
        for r in holes:
            t0, t1, ok = 0.0, 1.0, True
            for p0, d, lo, hi in ((ax, bx - ax, r[0], r[2]), (ay, by - ay, r[1], r[3])):
                if abs(d) < 1e-9:
                    ok = ok and (lo <= p0 <= hi)
                else:
                    ta, tb = sorted(((lo - p0) / d, (hi - p0) / d))
                    t0, t1 = max(t0, ta), min(t1, tb)
            if ok and t1 > t0:
                ivs.append((t0, t1))
        pt = lambda t: (ax + (bx - ax) * t, ay + (by - ay) * t)
        t = 0.0
        for t0, t1 in sorted(ivs):
            if t1 <= t:
                continue
            if t0 > t:
                cur.append(pt(t0))
            if len(cur) > 1:
                out.append(cur)
            cur, t = [pt(t1)], max(t, t1)
        if t < 1.0:
            cur.append(pt(1.0))
        else:
            cur = [pt(1.0)]
    if len(cur) > 1:
        out.append(cur)
    return out


def add_metallic_balustrade_bm(
    bm: bmesh.types.BMesh,
    pts: list[tuple[float, float]],
    z0: float,
    mouths: list[tuple[float, float, float, float, float]],
    h: float = 0.88,
    spacing: float = 0.68,
) -> int:
    segs = cut_rail_2d(pts, z0, mouths)
    n_bal = 0
    for seg in segs:
        for i in range(len(seg) - 1):
            ax, ay = seg[i]
            bx, by = seg[i + 1]
            L = math.hypot(bx - ax, by - ay)
            if L < 0.28:
                continue
            ang = math.atan2(by - ay, bx - ax)
            mx, my = 0.5 * (ax + bx), 0.5 * (ay + by)
            ck.add_disjoint_box(bm, (mx, my, z0 + 0.08), (L, 0.25, 0.16), mat_idx=0, rot_xyz=(0.0, 0.0, ang))
            ck.add_disjoint_box(bm, (mx, my, z0 + h - 0.08), (L, 0.27, 0.12), mat_idx=0, rot_xyz=(0.0, 0.0, ang))
            ck.add_disjoint_box(bm, (mx, my, z0 + h - 0.01), (L, 0.19, 0.03), mat_idx=1, rot_xyz=(0.0, 0.0, ang))
            cnt = max(1, int((L - 0.36) / spacing))
            for k in range(cnt):
                t = (k + 0.5) / float(cnt)
                px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                ck.add_closed_lathe(
                    bm, Matrix.Translation((px, py, z0 + 0.165)),
                    [(0.0, 0.0), (0.085, 0.0), (0.06, 0.10), (0.095, 0.30), (0.055, 0.48), (0.08, h - 0.31), (0.0, h - 0.31)],
                    8, mat_idx=1, smooth=True,
                )
                n_bal += 1
        for px, py in (seg[0], seg[-1]):
            ck.add_disjoint_box(bm, (px, py, z0 + 0.5 * h), (0.34, 0.34, h), mat_idx=0)
            ck.add_disjoint_box(bm, (px, py, z0 + h + 0.03), (0.40, 0.40, 0.06), mat_idx=1)
    return n_bal


# ==============================================================================
# 2. BIỂN SÓNG ĐỒNG SAMOS, KHUNG MÁY THÉP CẮT HỐC, 5 THÁC NGỌC LAM & THUYỀN ĐỒNG TRIREME
# ==============================================================================

def _left_sea_poly(inset: float = 0.0) -> list[tuple[float, float]]:
    x0 = ck.SEA_XL0 + inset
    x1 = ck.SEA_XL1 - 0.65 - inset
    y0 = ck.SEA_YL0 + inset
    # Lùi gọn mặt sau Bể Biển Trái về y = 13,55 m để nhường chỗ cho Kè Đế Đỡ Bệ Máy Mặt Tiền (y = 13,94..18,70 m) đỡ trọn 100% chân giàn cắt kéo như Concept!
    y1 = 13.55 - inset
    ch_f = 1.85
    ch_l = 1.35
    return [
        (x0 + ch_l, y0),
        (x1 - ch_f, y0),
        (x1, y0 + ch_f),
        (x1, y1),
        (x0, y1),
        (x0, y0 + ch_l),
    ]


def _right_sea_poly(inset: float = 0.0) -> list[tuple[float, float]]:
    x0 = ck.SEA_XL1 + 0.65 + inset
    x1 = ck.SEA_XR1 - inset
    y0 = ck.SEA_YR0 + inset
    y1 = ck.SEA_YR1 - 0.25 - inset
    ch_f = 1.75
    ch_r = 1.40
    return [
        (x0, y0),
        (x1 - ch_f, y0),
        (x1, y0 + ch_f),
        (x1, y1 - ch_r),
        (x1 - ch_r, y1),
        (x0, y1),
    ]


def build_samos_sea_chassis_waves_and_trireme(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[list[bpy.types.Object], bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    """Dựng 2 Bể biển kính + Khung đồng, Khung máy thép cắt hốc, 4 bảng đồng trơn, 6 dải sóng đồng,
    5 thác nước + máng đồng và Thuyền chiến đồng Trireme + 2 hàng mái chèo."""

    # 1. Khung đế đồng vát gờ của 2 Bể Biển Sóng Đồng Samos (`CW_samos_sea_frame` `2-manifold`)
    bm_fr = bmesh.new()
    ck.add_disjoint_prism(bm_fr, _left_sea_poly(-0.35), ck.Z_SEA_BOT, -2.28, mat_side=0, mat_top=1, mat_bot=2)
    ck.add_disjoint_prism(bm_fr, _right_sea_poly(-0.35), ck.Z_SEA_BOT, -2.28, mat_side=0, mat_top=1, mat_bot=2)
    # Gờ đồng mảnh lót dưới chân vách kính
    ck.add_disjoint_prism(bm_fr, _left_sea_poly(-0.14), -2.27, -2.02, mat_side=1, mat_top=1, mat_bot=1)
    ck.add_disjoint_prism(bm_fr, _right_sea_poly(-0.14), -2.27, -2.02, mat_side=1, mat_top=1, mat_bot=1)
    ck.finalize_bmesh_object(scene, mats_dict, bm_fr, ["brass_gold", "brass_warm", "gunmetal"], "CW_samos_sea_frame", mon, uv_scale=0.35)

    # 2. Hai Khối Kính Nước Ngọc Lam Trong Vắt (`CW_samos_sea_glass` `2-manifold`)
    bm_gl = bmesh.new()
    ck.add_disjoint_prism(bm_gl, _left_sea_poly(0.04), -2.00, ck.Z_SEA, mat_side=0, mat_top=0, mat_bot=0)
    ck.add_disjoint_prism(bm_gl, _right_sea_poly(0.04), -2.00, ck.Z_SEA, mat_side=0, mat_top=0, mat_bot=0)
    ck.finalize_bmesh_object(scene, mats_dict, bm_gl, ["sea_glass"], "CW_samos_sea_glass", mon, uv_scale=0.18)

    # 3. Khung Đế Đỡ Bệ Máy Thép – Đồng Giật Bậc (`CW_chassis_body` `2-manifold` gồm 4 khối đa giác LỒI tuyệt đối để `triangulate` không bao giờ bắc cầu ngang bể thuyền Trireme, vươn ra y = 13,94 m & x = 14,68 m đỡ 100% chân giàn chống!)
    bm_ch = bmesh.new()
    front_quay_poly = [
        (-16.85, 13.94),
        ( 14.68, 13.94),
        ( 14.68, 18.18),
        (-16.85, 18.18),
    ]
    core_deck_poly = [
        (-16.85, 18.20),
        ( 13.28, 18.20),
        ( 13.28, 58.60),
        (-16.85, 58.60),
    ]
    left_lug_poly = [
        (-22.20, 14.20),
        (-16.88, 14.20),
        (-16.88, 32.50),
        (-22.20, 32.50),
        (-23.60, 30.80),
        (-23.60, 15.80),
    ]
    right_bed_poly = [
        (13.31, 45.72),
        (24.80, 45.72),
        (26.60, 47.60),
        (26.60, 56.80),
        (24.60, 58.60),
        (13.31, 58.60),
    ]
    for cpoly, z_bot_p in (
        (front_quay_poly, ck.Z_SEA_BOT + 0.15),
        (core_deck_poly, ck.Z_SEA_BOT + 0.15),
        (left_lug_poly, -1.60),
        (right_bed_poly, -1.60),
    ):
        ck.add_disjoint_prism(bm_ch, cpoly, z_bot_p, ck.Z_DECK - 0.36, mat_side=1, mat_top=1, mat_bot=1)
        ck.add_disjoint_prism(bm_ch, cpoly, ck.Z_DECK - 0.35, ck.Z_DECK, mat_side=0, mat_top=0, mat_bot=1)
    # Gờ phào đồng giật bậc ôm chân kè mặt nước & gờ cổ bệ máy mặt tiền + trụ góc phải (bám sát kè đế máy thép – đồng trong ảnh Concept!)
    for z_m0, z_m1 in ((-0.12, 0.24), (1.60, 1.78)):
        ck.add_disjoint_box(bm_ch, (-1.08, 13.92, 0.5 * (z_m0 + z_m1)), (31.60, 0.14, z_m1 - z_m0), mat_idx=2)
        ck.add_disjoint_box(bm_ch, (14.69, 16.06, 0.5 * (z_m0 + z_m1)), (0.14, 4.26, z_m1 - z_m0), mat_idx=2)
    upper_shelf_poly = [
        (13.60, 44.00),
        (22.40, 44.00),
        (23.60, 45.30),
        (23.60, 53.60),
        (22.20, 55.00),
        (13.60, 55.00),
    ]
    ck.add_disjoint_prism(bm_ch, upper_shelf_poly, 10.65, 11.45, mat_side=0, mat_top=0, mat_bot=1)
    # Hộp vách máy thép sẫm nghiêng gọn bên trong gầm Sân Cổ Thụ (`x = 13.0..15.4, y = 39.4..43.8`, cách xa g_rstair_5 và trục vít nâng núi!)
    bulkhead_yz = [(39.4, 11.48), (43.8, 11.48), (43.1, ck.Z_TREE - 0.92), (39.8, ck.Z_TREE - 0.92)]
    M_bh = Matrix(((0, 0, 1, 13.05), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    ck.add_disjoint_prism(bm_ch, bulkhead_yz, 0.0, 2.25, mat_side=1, mat_top=0, mat_bot=1, M=M_bh)
    for sx, sy in (
        (-21.8, 16.2), (-21.8, 29.8), (-15.6, 14.7), (-0.4, 14.7), (10.6, 14.5), (13.9, 14.5),
        (24.8, 48.2), (24.8, 55.8), (22.2, 46.2), (22.2, 52.8),
    ):
        zz_sc = 11.47 if (sx > 20.0 and sy < 54.0 and abs(sx - 22.2) < 0.2) else ck.Z_DECK + 0.02
        ck.add_slotted_screw_bm(bm_ch, sx, sy, zz_sc, 0.34, mat_head=2, mat_slot=1)
    ck.finalize_bmesh_object(
        scene, mats_dict, bm_ch,
        ["silver_bright", "gunmetal", "brass_warm"],
        "CW_chassis_body", mon, uv_scale=0.22,
    )

    # 4. Bốn Bảng Đồng Trơn Không Chữ (`CW_blank_plaques`, Luật L4 chống spoil)
    bm_pl = bmesh.new()
    for px, py, pz, prz in (
        (12.35, 13.84, 0.88, 0.0),
        (-23.68, 22.50, 0.35, math.pi * 0.5),
        (26.68, 52.00, 0.35, math.pi * 0.5),
        (-1.50, 58.68, 0.45, 0.0),
    ):
        ck.add_disjoint_box(bm_pl, (px, py, pz), (2.40, 0.10, 0.76), mat_idx=0, rot_xyz=(0.0, 0.0, prz))
        ck.add_disjoint_box(bm_pl, (px, py, pz), (2.15, 0.13, 0.56), mat_idx=1, rot_xyz=(0.0, 0.0, prz))
    ck.finalize_bmesh_object(scene, mats_dict, bm_pl, ["aged_bronze", "brass_gold"], "CW_blank_plaques", mon)

    # 5. Sáu Dải Sóng Đồng Vàng Chuyển Động (`CW_samos_wave_L0..2`, `CW_samos_wave_R0..2` `2-manifold`)
    wave_objs: list[bpy.types.Object] = []
    for i, wcfg in enumerate(spec["bronze_waves"]):
        wob = ck.build_sinuous_bronze_wave_ribbon(
            scene, mats_dict,
            name=wcfg["id"],
            parent=root,
            center_xyz=tuple(wcfg["base_m"]),
            span_x=float(wcfg["span_x"]),
            span_y=float(wcfg["span_y"]),
            yaw_rad=math.radians(float(wcfg["yaw_deg"])),
            n_crests=int(wcfg.get("n_crests", 3)),
            seed=i + 1,
        )
        wave_objs.append(wob)

    # 6. Năm Dòng Thác Ngọc Lam & Máng Đồng Cơ Khí + Bọt Sủi Chân Thác
    bm_sp = bmesh.new()
    # Máng đồng cơ khí cho W1, W2 dưới vành Exedra + W3 dưới sườn phải Exedra & W4 dưới cầu thang phải
    ck.add_disjoint_box(bm_sp, (-8.85, 11.55, ck.Z_PLAZA - 0.52), (2.45, 1.75, 0.78), mat_idx=0)
    ck.add_disjoint_box(bm_sp, (-8.85, 11.55, ck.Z_PLAZA - 0.10), (2.62, 1.92, 0.14), mat_idx=1)
    ck.add_disjoint_box(bm_sp, ( 0.35,  6.15, ck.Z_PLAZA - 0.52), (2.55, 1.65, 0.78), mat_idx=0)
    ck.add_disjoint_box(bm_sp, ( 0.35,  6.15, ck.Z_PLAZA - 0.10), (2.72, 1.82, 0.14), mat_idx=1)
    ck.add_disjoint_box(bm_sp, (11.60, 20.10, 8.75), (4.60, 1.85, 1.15), mat_idx=0)
    ck.add_disjoint_box(bm_sp, (11.60, 20.10, 9.38), (4.75, 2.05, 0.16), mat_idx=1)
    ck.add_disjoint_box(bm_sp, (14.40, 41.50, 11.45), (3.60, 1.80, 1.05), mat_idx=0)
    ck.add_disjoint_box(bm_sp, (14.40, 41.50, 12.02), (3.75, 2.00, 0.16), mat_idx=1)
    # Gối ổ trục cho 4 guồng nước đồng (dừng cách mặt hông guồng 14 cm để 0 BVH overlap!)
    for g in spec["gears"]:
        if g["id"].startswith("g_waterwheel_"):
            wx, wy, wz = g["center_m"]
            ax_x = abs(g["axis"][0]) > 0.5
            if ax_x:
                ck.add_disjoint_beam(bm_sp, (wx - 1.35, wy, 0.05), (wx - 0.95, wy, wz), 0.34, 0.34, mat_idx=2)
            else:
                ck.add_disjoint_beam(bm_sp, (wx, wy + 1.35, 0.05), (wx, wy + 0.95, wz), 0.34, 0.34, mat_idx=2)
    ck.finalize_bmesh_object(scene, mats_dict, bm_sp, ["aged_bronze", "brass_gold", "gunmetal"], "CW_aqueduct_spouts", mon)

    bm_fl = bmesh.new()
    falls_defs = [
        # (p_top, p_mid, p_bot, w_top, w_bot) — dải thác rót thẳng vào cánh guồng đồng để khoe trọn 4 bánh guồng vàng mặt trước!
        ((-8.85, 10.95, ck.Z_PLAZA - 0.55), (-8.55,  9.75, 6.60), (-8.25,  8.85, 0.18), 1.65, 2.15),
        (( 0.35,  5.65, ck.Z_PLAZA - 0.48), ( 0.52,  5.35, 6.20), ( 0.65,  5.15, 0.18), 1.72, 2.25),
        ((13.85, 20.40, 8.65),              (15.35, 20.85, 5.20), (16.15, 21.15, 0.18), 1.65, 2.15),
        ((16.15, 41.80, 11.35),             (17.35, 42.15, 6.40), (18.05, 42.35, 0.18), 1.65, 2.15),
        (( 4.85, 30.20, ck.Z_TERRACE - 1.2),( 4.55, 28.50, 17.5), ( 4.25, 26.80, 12.6), 1.75, 2.10),
    ]
    for p_top, p_mid, p_bot, w_top, w_bot in falls_defs:
        n_sec = 16
        rings_f = []
        pts_c = []
        for s in range(n_sec + 1):
            u = s / float(n_sec)
            px_w = (1 - u) ** 2 * p_top[0] + 2 * (1 - u) * u * p_mid[0] + u ** 2 * p_bot[0]
            py_w = (1 - u) ** 2 * p_top[1] + 2 * (1 - u) * u * p_mid[1] + u ** 2 * p_bot[1]
            pz_w = (1 - u) ** 2 * p_top[2] + 2 * (1 - u) * u * p_mid[2] + u ** 2 * p_bot[2]
            pts_c.append((px_w, py_w, pz_w, 0.5 * (w_top + (w_bot - w_top) * u)))
        for i, (px_w, py_w, pz_w, hw_f) in enumerate(pts_c):
            d_xy = Vector((pts_c[min(n_sec, i + 1)][0] - pts_c[max(0, i - 1)][0], pts_c[min(n_sec, i + 1)][1] - pts_c[max(0, i - 1)][1], 0.0))
            side = Vector((-d_xy.y, d_xy.x, 0.0)).normalized() if d_xy.length > 1e-4 else Vector((1.0, 0.0, 0.0))
            nrm = Vector((d_xy.x, d_xy.y, 0.35)).normalized() if d_xy.length > 1e-4 else Vector((0.0, -1.0, 0.25)).normalized()
            ring = []
            for su, sn in ((-1.0, -0.14), (0.0, -0.16), (1.0, -0.14), (1.0, 0.14), (0.0, 0.20), (-1.0, 0.14)):
                p_v = Vector((px_w, py_w, pz_w)) + side * (hw_f * su) + nrm * sn
                ring.append(bm_fl.verts.new(p_v))
            rings_f.append(ring)
        for ra, rb in zip(rings_f, rings_f[1:]):
            for k in range(6):
                kn = (k + 1) % 6
                fc = bm_fl.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
                fc.material_index = 0
                fc.smooth = True
        ct_f = bm_fl.verts.new(p_top)
        cb_f = bm_fl.verts.new(p_bot)
        for k in range(6):
            kn = (k + 1) % 6
            bm_fl.faces.new((ct_f, rings_f[0][kn], rings_f[0][k])).material_index = 1
            bm_fl.faces.new((cb_f, rings_f[-1][k], rings_f[-1][kn])).material_index = 1

        rng_f = random.Random(int(abs(p_bot[0] * 31 + p_bot[1] * 17)))
        for p_sp, n_sp, r_sp in ((p_top, 4, 0.55), (p_bot, 9, 1.45)):
            for _ in range(n_sp):
                ang_f = rng_f.uniform(0.0, 2.0 * math.pi)
                rr_f = rng_f.uniform(0.15, r_sp)
                sz_f = rng_f.uniform(0.45, 0.95)
                ck.add_closed_lathe(
                    bm_fl,
                    Matrix.Translation((p_sp[0] + rr_f * math.cos(ang_f), p_sp[1] + rr_f * math.sin(ang_f), p_sp[2] - 0.05)),
                    [(0.0, 0.0), (sz_f, 0.0), (sz_f * 0.82, 0.20), (0.0, 0.34)],
                    10, mat_idx=1, smooth=True,
                )
    falls_ob = ck.finalize_bmesh_object(scene, mats_dict, bm_fl, ["falls_azure", "foam_pearl"], "CW_samos_waterfalls", mon, uv_scale=0.26)
    # Chỉnh UV dọc theo chiều rơi cho dải thác
    uv_l = falls_ob.data.uv_layers.active.data
    for poly in falls_ob.data.polygons:
        if poly.material_index == 0:
            for li in poly.loop_indices:
                co = falls_ob.data.vertices[falls_ob.data.loops[li].vertex_index].co
                uv_l[li].uv = ((co.x + co.y) * 0.22, co.z * 0.14)

    # 7. Thuyền Chiến Đồng Trireme Samos (`CW_samos_trireme_mover` + `CW_trireme_hull` `2-manifold` + 2 hàng chèo động)
    tri_mover = kit.create_part_empty(scene, "CW_samos_trireme_mover")
    tri_mover.parent = root
    tri_mover.rotation_mode = "QUATERNION"
    tri_mover.location = Vector((ck.SHIP_CENTER[0], ck.SHIP_CENTER[1], 0.42))
    tri_mover.rotation_quaternion = Matrix.Rotation(math.radians(-3.5), 4, "Z").to_quaternion()

    # Thân thuyền đồng loft KÍN `2-manifold` (trục cục bộ Y: mũi tại -L/2 hướng về tiền cảnh, đuôi cong cao tại +L/2)
    L_sh = 11.40
    B_sh = 2.72
    n_st, n_pt = 21, 10
    bm_hull = bmesh.new()
    rings_h = []
    for i in range(n_st):
        s = i / float(n_st - 1)
        y_l = (s - 0.5) * L_sh
        hb = (B_sh * 0.5) * (max(0.05, 1.0 - (2.0 * s - 1.0) ** 6) ** 0.5)
        ends = (1.0 - math.sin(math.pi * s)) ** 2.4
        sheer = 0.88 + 1.45 * ends * (1.28 if s > 0.5 else 1.05)
        keel = -0.22 + 0.36 * ((1.0 - math.sin(math.pi * s)) ** 1.3)
        # Vòng cắt ngang khép kín (mạn trái -> đáy -> mạn phải -> boong phẳng)
        sec_pts = []
        for q in range(n_pt):
            u = 2.0 * q / float(n_pt - 1) - 1.0
            xl = u * hb
            zl = keel + (sheer - keel) * (abs(u) ** 1.55)
            sec_pts.append((xl, y_l, zl))
        # Điểm giữa mặt boong
        sec_pts.append((0.35 * hb, y_l, sheer - 0.10))
        sec_pts.append((-0.35 * hb, y_l, sheer - 0.10))
        rings_h.append([bm_hull.verts.new(p) for p in sec_pts])

    m_ring = len(rings_h[0])
    for i in range(n_st - 1):
        ra, rb = rings_h[i], rings_h[i + 1]
        for q in range(m_ring):
            qn = (q + 1) % m_ring
            fc = bm_hull.faces.new((ra[q], rb[q], rb[qn], ra[qn]))
            fc.material_index = 1 if q >= n_pt - 1 else 0
            fc.smooth = False
    # Đóng kín nắp mũi & nắp đuôi bằng quạt tâm
    c_bow = bm_hull.verts.new((0.0, -0.5 * L_sh - 0.12, 0.55))
    c_stn = bm_hull.verts.new((0.0, 0.5 * L_sh + 0.12, 1.05))
    for q in range(m_ring):
        qn = (q + 1) % m_ring
        bm_hull.faces.new((c_bow, rings_h[0][qn], rings_h[0][q])).material_index = 0
        bm_hull.faces.new((c_stn, rings_h[-1][q], rings_h[-1][qn])).material_index = 0
    ck.finalize_bmesh_object(scene, mats_dict, bm_hull, ["aged_bronze", "brass_warm"], "CW_trireme_hull", tri_mover, uv_scale=0.42)

    # Cột buồm đồng, mũi húc đồng vàng & cánh buồm kim khí cong (`CW_trireme_rig`)
    bm_rig = bmesh.new()
    ck.add_disjoint_beam(bm_rig, (0.0, -0.5 * L_sh + 0.25, 0.02), (0.0, -0.5 * L_sh - 1.05, -0.05), 0.28, 0.26, mat_idx=1)
    ck.add_disjoint_beam(bm_rig, (0.0, -0.5 * L_sh + 0.10, 1.15), (0.0, -0.5 * L_sh - 0.55, 2.35), 0.20, 0.20, mat_idx=1)
    ck.add_disjoint_beam(bm_rig, (0.0, 0.5 * L_sh - 0.10, 1.35), (0.0, 0.5 * L_sh + 0.65, 2.75), 0.22, 0.22, mat_idx=1)
    ck.add_disjoint_beam(bm_rig, (0.0, -0.35, 0.70), (0.0, -0.35, 6.25), 0.20, 0.20, mat_idx=0)
    ck.add_disjoint_beam(bm_rig, (-2.35, -0.35, 5.35), (2.35, -0.35, 5.35), 0.13, 0.13, mat_idx=1)
    ck.add_disjoint_beam(bm_rig, (-2.20, -0.35, 2.35), (2.20, -0.35, 2.35), 0.11, 0.11, mat_idx=1)
    # Cánh buồm kim khí uốn phồng gió (`2-manifold` cong 7 đoạn như c1_sea_waves_waterwheels_trireme.png!)
    n_sl = 8
    for ks in range(n_sl):
        u0, u1 = ks / float(n_sl), (ks + 1) / float(n_sl)
        x_a, x_b = -2.18 + 4.36 * u0, -2.18 + 4.36 * u1
        y_a = -0.35 - 0.85 * math.sin(math.pi * u0)
        y_b = -0.35 - 0.85 * math.sin(math.pi * u1)
        ck.add_disjoint_beam(bm_rig, (x_a, y_a, 3.85), (x_b, y_b, 3.85), 0.10, 2.90, mat_idx=2)
    ck.finalize_bmesh_object(scene, mats_dict, bm_rig, ["aged_bronze", "brass_gold", "sail_metal"], "CW_trireme_rig", tri_mover, uv_scale=0.38)

    # Hai hàng mái chèo đồng vàng (`CW_trireme_oars_port` & `CW_trireme_oars_starboard`, 11 mái chèo mỗi mạn = 22 chèo)
    oar_objs = []
    for side_nm, sgn in (("CW_trireme_oars_port", -1.0), ("CW_trireme_oars_starboard", +1.0)):
        bm_oar = bmesh.new()
        piv_x = sgn * 1.18
        for ko in range(11):
            yo = -3.20 + ko * 0.64
            ck.add_disjoint_beam(bm_oar, (0.0, yo, 0.0), (sgn * 2.15, yo - 0.38, -0.62), 0.075, 0.075, mat_idx=0)
            ck.add_disjoint_box(bm_oar, (sgn * 2.02, yo - 0.35, -0.58), (0.48, 0.18, 0.045), mat_idx=0, rot_xyz=(0.0, sgn * 0.28, 0.0))
        oob = ck.finalize_bmesh_object(
            scene, mats_dict, bm_oar, ["brass_gold"], side_nm, tri_mover,
            uv_scale=0.55, location=(piv_x, 0.0, 0.58),
        )
        oar_objs.append(oob)

    return wave_objs, tri_mover, oar_objs[0], oar_objs[1]


# ==============================================================================
# 3. GIÀN CẮT KÉO CHỮ X THÉP TÔI XANH, 7 TRỤC VÍT ME NÂNG NÚI & CON LẮC ĐỒNG HỒ
# ==============================================================================

def build_scissor_trusses_and_mountain_lift_screws(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[list[bpy.types.Object], bpy.types.Object]:
    """Hệ Giàn Đỡ Cơ Khí Hạng Nặng (`CW_scissor_linkage` + `CW_lead_screw_bearings`):
    - Dầm hộp thép tôi xanh – thép than bản dày nẹp bích đồng + chốt trống đồng cỡ lớn `Ø 0,96 m`;
    - Đỡ chắc chắn 360° dưới Sân Exedra, Đài phun Hải Mã, Thềm Đền Tròn Rotunda bên trái, Thềm lối ra thang cuốn, Tháp đỡ Sân Cổ Thụ bên phải & cả 2 Thang Cuốn;
    - Trọn bộ 4 Tháp Kích Vít Nâng Núi có Đai Đỡ Đẩy Đỉnh (xóa khe hở 90 cm!), Con Trượt Đai Ốc Đồng Giữa Thân & Đôi Trụ Ray Dẫn Hướng Thép Sáng (`0` chạm BVH!)."""
    bm_sc = bmesh.new()

    def _add_heavy_scissor_bay_x(x_a: float, x_b: float, y_tr: float, z_lo: float, z_mid: float, z_hi: float, w_b: float = 0.84, h_b: float = 0.44) -> None:
        # Dầm ray đế thép – đồng bắt chặt trực tiếp xuống mặt bệ máy (z_shoe0 = z_lo - 0.17 = Z_DECK - 0.02 -> 0,0 mm lơ lửng!) + gối chân cột hộp thép & dầm gánh đỉnh
        z_shoe0 = z_lo - 0.17
        ck.add_disjoint_box(bm_sc, (0.5 * (x_a + x_b), y_tr, z_shoe0 + 0.16), (abs(x_b - x_a) + 1.36, 0.88, 0.32), mat_idx=0)
        ck.add_disjoint_box(bm_sc, (0.5 * (x_a + x_b), y_tr, z_shoe0 + 0.33), (abs(x_b - x_a) + 1.18, 0.68, 0.06), mat_idx=1)
        for px_base in (x_a, x_b):
            ck.add_disjoint_box(bm_sc, (px_base, y_tr, z_shoe0 + 0.24), (1.36, 1.18, 0.48), mat_idx=0)
            ck.add_disjoint_box(bm_sc, (px_base, y_tr, z_shoe0 + 0.52), (1.12, 0.96, 0.10), mat_idx=1)
        ck.add_disjoint_beam(bm_sc, (x_a - 0.55, y_tr, z_hi + 0.12), (x_b + 0.55, y_tr, z_hi + 0.12), 0.72, 0.54, mat_idx=0)
        # Cặp thanh cắt kéo chữ X kép thép tôi xanh + nẹp gân đồng vàng nổi giữa bụng dầm
        for p0, p1 in (
            ((x_a, y_tr, z_lo + 0.30), (x_b, y_tr, z_mid)),
            ((x_b, y_tr, z_lo + 0.30), (x_a, y_tr, z_mid)),
            ((x_a, y_tr, z_mid), (x_b, y_tr, z_hi)),
            ((x_b, y_tr, z_mid), (x_a, y_tr, z_hi)),
        ):
            ck.add_disjoint_beam(bm_sc, p0, p1, w_b, h_b, mat_idx=2)
            ck.add_disjoint_beam(bm_sc, p0, p1, w_b * 0.42, h_b + 0.08, mat_idx=1)
        # Trống chốt bản lề đồng đúc cỡ đại Ø 0,94 m
        for px, pz in (
            (0.5 * (x_a + x_b), 0.5 * (z_lo + 0.30 + z_mid)),
            (0.5 * (x_a + x_b), 0.5 * (z_mid + z_hi)),
            (x_a, z_mid),
            (x_b, z_mid),
        ):
            M_piv = Matrix.Translation((px, y_tr, pz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            ck.add_closed_lathe(bm_sc, M_piv, [(0.0, -0.34), (0.48, -0.34), (0.48, 0.34), (0.0, 0.34)], 18, mat_idx=1, smooth=True)
            ck.add_closed_lathe(bm_sc, M_piv, [(0.0, -0.40), (0.26, -0.40), (0.26, 0.40), (0.0, 0.40)], 14, mat_idx=0, smooth=True)

    # (a) Hai khoang Đại Giàn Cắt Kéo mặt tiền đặt vững chãi trên Bệ Đế Đỡ Mặt Tiền (sau đôi trục vít ngang y = 14,56 m như Concept!) + Đôi Công-xôn Vòm Thép đỡ Đài Phun Hải Mã!
    for x_a, x_b in ((-8.35, -1.65), (1.65, 8.35)):
        for y_tr in (15.85, 17.75):
            _add_heavy_scissor_bay_x(x_a, x_b, y_tr, ck.Z_DECK + 0.15, 6.65, ck.Z_PLAZA - 0.92, w_b=0.84, h_b=0.44)
    # Cổng giàn thép trung tâm kẹp hai bên Con Lắc Đồng Hồ & Đôi sườn vòm công-xôn thép đỡ vươn ra gầm Đài phun Hải Mã (đế neo chặt trên sàn bệ tại y = 15,80 m!)
    for x_arch in (-3.15, 3.45):
        ck.add_disjoint_box(bm_sc, (x_arch, 15.80, ck.Z_DECK + 0.22), (1.28, 1.24, 0.48), mat_idx=0)
        ck.add_disjoint_box(bm_sc, (x_arch, 15.80, ck.Z_DECK + 0.50), (1.04, 1.00, 0.10), mat_idx=1)
        ck.add_disjoint_beam(bm_sc, (x_arch, 15.80, ck.Z_DECK + 0.30), (x_arch, 12.50, 7.60), 0.68, 0.48, mat_idx=2)
        ck.add_disjoint_beam(bm_sc, (x_arch, 12.50, 7.60), (x_arch, 10.35, ck.Z_PLAZA - 0.80), 0.64, 0.46, mat_idx=2)
        ck.add_disjoint_beam(bm_sc, (x_arch, 15.80, 7.60), (x_arch, 12.50, 7.60), 0.52, 0.38, mat_idx=0)
        ck.add_closed_lathe(
            bm_sc, Matrix.Translation((x_arch, 12.50, 7.60)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
            [(0.0, -0.32), (0.42, -0.32), (0.42, 0.32), (0.0, 0.32)], 16, mat_idx=1, smooth=True,
        )

    # (b) Tháp Vành Khuyên Dầm Thép – Đồng & 4 Trụ Nghiêng Hộp Hạng Nặng + Giàn Chữ X Đôi đỡ Thềm Đền Tròn Rotunda bên trái (`ROT_C = (-17.80, 22.10)`)
    rx_c, ry_c = ck.ROT_C
    # Vành dầm thép hộp + nẹp đồng dưới gầm thềm Rotunda (r_in = 4.65 m > 3.98 m cách xa trục vít nâng núi #3 tại (-14.2, 20.4)!)
    ck.add_annular_collar_bm(bm_sc, rx_c, ry_c, ck.Z_PLAZA - 1.42, ck.Z_PLAZA - 0.80, 4.68, 6.28, 32, mat_idx=0, smooth=False)
    ck.add_annular_collar_bm(bm_sc, rx_c, ry_c, ck.Z_PLAZA - 1.18, ck.Z_PLAZA - 0.96, 6.24, 6.42, 32, mat_idx=1, smooth=False)
    for k_rc in range(8):
        ang_rc = math.radians(22.5 + 45.0 * k_rc)
        ca_rc, sa_rc = math.cos(ang_rc), math.sin(ang_rc)
        if (rx_c + 5.2 * ca_rc) < -14.8 or abs((ry_c + 5.2 * sa_rc) - 20.4) > 2.2:
            ck.add_disjoint_beam(
                bm_sc,
                (rx_c + 4.75 * ca_rc, ry_c + 4.75 * sa_rc, ck.Z_PLAZA - 1.85),
                (rx_c + 6.45 * ca_rc, ry_c + 6.45 * sa_rc, ck.Z_PLAZA - 0.82),
                0.42, 0.36, mat_idx=2,
            )
    rot_legs = [
        ((-22.05, 17.65), (-21.35, 18.45)),
        ((-22.05, 26.55), (-21.35, 25.75)),
        ((-16.95, 15.65), (-17.15, 16.55)),
        ((-17.15, 28.35), (-17.35, 27.45)),
    ]
    for (bx0, by0), (tx0, ty0) in rot_legs:
        ck.add_disjoint_box(bm_sc, (bx0, by0, ck.Z_DECK + 0.22), (1.30, 1.30, 0.48), mat_idx=0)
        ck.add_disjoint_box(bm_sc, (bx0, by0, ck.Z_DECK + 0.50), (1.06, 1.06, 0.10), mat_idx=1)
        ck.add_disjoint_beam(bm_sc, (bx0, by0, ck.Z_DECK + 0.40), (tx0, ty0, ck.Z_PLAZA - 1.10), 0.92, 0.62, mat_idx=2)
        ck.add_disjoint_beam(bm_sc, (bx0, by0, ck.Z_DECK + 0.40), (tx0, ty0, ck.Z_PLAZA - 1.10), 0.38, 0.70, mat_idx=1)
    # Giàn chữ X hạng nặng khóa cứng cả mặt trước & mặt hông trái của tháp đỡ Rotunda!
    for p_ra, p_rb in (
        ((-21.95, 17.85), (-17.05, 15.95)),
        ((-22.05, 18.05), (-22.05, 26.15)),
        ((-21.95, 26.35), (-17.25, 28.05)),
    ):
        z_rl, z_rm, z_rh = ck.Z_DECK + 0.55, 6.65, ck.Z_PLAZA - 1.25
        mx_r, my_r = 0.5 * (p_ra[0] + p_rb[0]), 0.5 * (p_ra[1] + p_rb[1])
        for q0, q1 in (
            ((*p_ra, z_rl), (*p_rb, z_rm)),
            ((*p_rb, z_rl), (*p_ra, z_rm)),
            ((*p_ra, z_rm), (*p_rb, z_rh)),
            ((*p_rb, z_rm), (*p_ra, z_rh)),
        ):
            ck.add_disjoint_beam(bm_sc, q0, q1, 0.66, 0.38, mat_idx=0)
            ck.add_disjoint_beam(bm_sc, q0, q1, 0.28, 0.44, mat_idx=1)
        ang_n = math.atan2(p_rb[1] - p_ra[1], p_rb[0] - p_ra[0]) + math.pi * 0.5
        for zp_h in (0.5 * (z_rl + z_rm), 0.5 * (z_rm + z_rh)):
            M_rp = Matrix.Translation((mx_r, my_r, zp_h)) @ Matrix.Rotation(ang_n, 4, "Z") @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
            ck.add_closed_lathe(bm_sc, M_rp, [(0.0, -0.28), (0.44, -0.28), (0.44, 0.28), (0.0, 0.28)], 16, mat_idx=1, smooth=True)

    # (c) Trụ Tháp Chữ A & Công-xôn Vòm Thép đỡ Thềm Lối Ra Chân Thang Cuốn Phải (`EXIT_C = (12.60, 17.60)`, đặt gọn 100% trên trụ kè phải `x <= 14.68, y >= 13.94`!)
    ck.add_disjoint_box(bm_sc, (12.25, 15.55, ck.Z_DECK + 0.14), (4.24, 1.06, 0.32), mat_idx=0)
    for sx_e, tx_e in ((10.75, 11.25), (13.75, 13.45)):
        ck.add_disjoint_box(bm_sc, (sx_e, 15.55, ck.Z_DECK + 0.23), (1.26, 1.26, 0.50), mat_idx=0)
        ck.add_disjoint_box(bm_sc, (sx_e, 15.55, ck.Z_DECK + 0.52), (1.02, 1.02, 0.10), mat_idx=1)
        ck.add_disjoint_beam(bm_sc, (sx_e, 15.55, ck.Z_DECK + 0.35), (tx_e, 16.05, ck.Z_PLAZA - 0.85), 0.84, 0.56, mat_idx=2)
        ck.add_disjoint_beam(bm_sc, (sx_e, 15.55, 6.80), (tx_e, 14.10, ck.Z_PLAZA - 0.82), 0.58, 0.42, mat_idx=1)
    ck.add_disjoint_beam(bm_sc, (10.80, 15.60, ck.Z_DECK + 0.50), (13.55, 15.95, ck.Z_PLAZA - 1.15), 0.58, 0.36, mat_idx=0)
    ck.add_disjoint_beam(bm_sc, (13.70, 15.60, ck.Z_DECK + 0.50), (11.15, 15.95, ck.Z_PLAZA - 1.15), 0.58, 0.36, mat_idx=0)

    # (d) Khung Cổng Thép Nghiêng Hạng Nặng đỡ trực tiếp bụng cả 2 Thang Cuốn (`CW_stair_right` & `CW_stair_left`, gối 100% trong biên sàn `x <= 13.28`!)
    for y_rs, z_top_rs in ((24.0, 14.6), (28.8, 18.8), (33.4, 22.8)):
        ck.add_disjoint_box(bm_sc, (12.46, y_rs, ck.Z_DECK + 0.22), (1.28, 1.15, 0.48), mat_idx=0)
        ck.add_disjoint_box(bm_sc, (12.46, y_rs, ck.Z_DECK + 0.50), (1.04, 0.94, 0.10), mat_idx=1)
        ck.add_disjoint_beam(bm_sc, (12.58, y_rs, ck.Z_DECK + 0.35), (12.10, y_rs, z_top_rs), 0.88, 0.54, mat_idx=2)
        ck.add_disjoint_beam(bm_sc, (10.35, y_rs - 2.2, ck.Z_DECK + 0.35), (12.40, y_rs, z_top_rs - 0.9), 0.72, 0.44, mat_idx=0)
        ck.add_closed_lathe(
            bm_sc, Matrix.Translation((12.30, y_rs, 0.5 * (ck.Z_DECK + z_top_rs))) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
            [(0.0, -0.34), (0.44, -0.34), (0.44, 0.34), (0.0, 0.34)],
            16, mat_idx=1, smooth=True,
        )
    for y_ls, z_top_ls in ((31.2, 15.0), (36.8, 20.8)):
        ck.add_disjoint_box(bm_sc, (-15.45, y_ls, ck.Z_DECK + 0.22), (1.26, 1.14, 0.48), mat_idx=0)
        ck.add_disjoint_box(bm_sc, (-15.45, y_ls, ck.Z_DECK + 0.50), (1.02, 0.92, 0.10), mat_idx=1)
        ck.add_disjoint_beam(bm_sc, (-15.45, y_ls, ck.Z_DECK + 0.35), (-14.40, y_ls, z_top_ls), 0.84, 0.52, mat_idx=2)
        ck.add_disjoint_beam(bm_sc, (-12.90, y_ls - 1.8, ck.Z_DECK + 0.35), (-14.40, y_ls, z_top_ls - 0.8), 0.68, 0.42, mat_idx=0)

    # (e) Đại Tháp Giàn Thép & Vành Khuyên Công-xôn đỡ Sân Tròn Cổ Thụ (`TREE_C = (15.40, 44.50)`) + Thềm Máy Tầng Giữa (`z = 11.45 m`)
    tcx_s, tcy_s = ck.TREE_C
    # Vành dầm thép hộp & 10 tay công-xôn vòm hướng tâm dưới gầm Sân Tròn Cổ Thụ (r_in = 5.15 m -> cách xa trục vít nâng núi #2 ở r=3.41 m tới 1.28 m!)
    ck.add_annular_collar_bm(bm_sc, tcx_s, tcy_s, ck.Z_TREE - 1.55, ck.Z_TREE - 0.86, 5.15, 6.55, 36, mat_idx=0, smooth=False)
    ck.add_annular_collar_bm(bm_sc, tcx_s, tcy_s, ck.Z_TREE - 1.28, ck.Z_TREE - 1.02, 6.50, 6.72, 36, mat_idx=1, smooth=False)
    for k_tc in range(10):
        ang_tc = math.radians(-80.0 + 32.0 * k_tc)
        ca_tc, sa_tc = math.cos(ang_tc), math.sin(ang_tc)
        ck.add_disjoint_beam(
            bm_sc,
            (tcx_s + 5.20 * ca_tc, tcy_s + 5.20 * sa_tc, ck.Z_TREE - 2.15),
            (tcx_s + 6.75 * ca_tc, tcy_s + 6.75 * sa_tc, ck.Z_TREE - 0.88),
            0.46, 0.38, mat_idx=2,
        )
    # 4 Cột Tháp Hộp Thép Nghiêng + Giàn Chữ X Hạng Nặng tầng trên (`z = 11.45 -> 24.15 m`, né trục vít #2 tại (17.20, 47.40) & g_lift_drive_2 r=1.25 m!)
    upper_tree_cols = [
        ((19.85, 44.35), (19.35, 44.35)),
        ((19.85, 50.85), (19.15, 49.65)),
        ((14.65, 44.35), (14.65, 44.35)),
        ((14.65, 50.85), (14.85, 49.85)),
    ]
    for (ux0, uy0), (ux1, uy1) in upper_tree_cols:
        ck.add_disjoint_box(bm_sc, (ux0, uy0, 11.68), (1.18, 1.18, 0.44), mat_idx=0)
        ck.add_disjoint_beam(bm_sc, (ux0, uy0, 11.75), (ux1, uy1, ck.Z_TREE - 1.15), 0.90, 0.58, mat_idx=2)
        ck.add_disjoint_beam(bm_sc, (ux0, uy0, 11.75), (ux1, uy1, ck.Z_TREE - 1.15), 0.38, 0.66, mat_idx=1)
    for y_ut in (44.35, 50.85):
        _add_heavy_scissor_bay_x(14.75, 19.75, y_ut, 11.55, 17.85, ck.Z_TREE - 1.25, w_b=0.72, h_b=0.40)
    # Giàn chữ X mặt hông phải của tháp trên (`x = 19.65`, `y = 44.45..50.65`)
    for q0, q1 in (
        ((19.65, 44.45, 11.85), (19.35, 50.25, 17.85)),
        ((19.65, 50.65, 11.85), (19.45, 44.45, 17.85)),
        ((19.45, 44.45, 17.85), (19.20, 49.65, ck.Z_TREE - 1.30)),
        ((19.35, 50.25, 17.85), (19.35, 44.45, ck.Z_TREE - 1.30)),
    ):
        ck.add_disjoint_beam(bm_sc, q0, q1, 0.68, 0.40, mat_idx=0)
    for zp_ut in (14.85, 20.75):
        M_up = Matrix.Translation((19.45, 47.45, zp_ut)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        ck.add_closed_lathe(bm_sc, M_up, [(0.0, -0.30), (0.46, -0.30), (0.46, 0.30), (0.0, 0.30)], 16, mat_idx=1, smooth=True)

    # Tầng dưới đỡ Thềm Máy Phải (`z = 2.15 -> 10.65 m`, đặt gọn 100% trên sàn phải `y >= 45.72`, `x ∈ [20.45, 23.55]` tránh g_chassis_bedR & horiz_screw_2!)
    for y_br in (46.55, 53.40):
        _add_heavy_scissor_bay_x(20.55, 23.45, y_br, ck.Z_DECK + 0.15, 6.45, 10.55, w_b=0.76, h_b=0.44)
    for x_lc, tx_lc in ((20.55, 20.75), (23.45, 23.15)):
        for y_lc in (46.55, 53.40):
            ck.add_disjoint_beam(bm_sc, (x_lc, y_lc, ck.Z_DECK + 0.35), (tx_lc, y_lc, 10.65), 0.92, 0.58, mat_idx=2)
    for q0, q1 in (
        ((23.35, 46.65, ck.Z_DECK + 0.45), (23.20, 53.30, 6.45)),
        ((23.35, 53.30, ck.Z_DECK + 0.45), (23.20, 46.65, 6.45)),
        ((23.20, 46.65, 6.45), (23.15, 53.30, 10.50)),
        ((23.20, 53.30, 6.45), (23.15, 46.65, 10.50)),
    ):
        ck.add_disjoint_beam(bm_sc, q0, q1, 0.68, 0.40, mat_idx=0)

    # (f) Ba khoang giàn cắt kéo chữ X đôi mặt hậu (`180°`) đỡ dưới lưng Đại Điện Olympus & Hành Lang Trái
    for x_ra, x_rb in ((-14.60, -9.20), (-7.80, -2.40), (-1.40, 4.00)):
        _add_heavy_scissor_bay_x(x_ra, x_rb, 57.35, ck.Z_DECK + 0.15, 14.20, ck.Z_TEMPLE - 1.35, w_b=0.74, h_b=0.40)

    ck.finalize_bmesh_object(scene, mats_dict, bm_sc, ["gunmetal", "brass_gold", "blued_steel"], "CW_scissor_linkage", mon, uv_scale=0.35)

    # 7 Trục vít me xoắn (`3` ngang gầm máy + `4` Tháp Kích Trục Vít Nâng Núi có Đai Đỡ Đỉnh, Con Trượt Đồng Giữa Thân & Đôi Ray Dẫn Hướng Thép Sáng!)
    screw_objs: list[bpy.types.Object] = []
    bm_brg = bmesh.new()
    for sc_cfg in spec["lead_screws"]:
        sob = ck.build_helical_screw_shaft(
            scene, mats_dict,
            name=sc_cfg["id"],
            parent=root,
            origin_m=tuple(sc_cfg["origin_m"]),
            axis=tuple(sc_cfg["axis"]),
            length_m=float(sc_cfg["length_m"]),
            r_core=float(sc_cfg.get("r_core_m", 0.24)),
            r_thread=float(sc_cfg.get("r_thread_m", 0.13)),
            n_turns=float(sc_cfg.get("helix_turns", 6.0)),
            double_helix=True,
            mat_pair=("brass_gold", "aged_bronze"),
        )
        screw_objs.append(sob)
        ox, oy, oz = sc_cfg["origin_m"]
        ax = Vector(sc_cfg["axis"]).normalized()
        L_s = float(sc_cfg["length_m"])
        r_max_sc = float(sc_cfg.get("r_core_m", 0.24)) + float(sc_cfg.get("r_thread_m", 0.13))
        if abs(ax.z) < 0.5:
            p_end = Vector((ox, oy, oz)) + ax * (L_s + 0.54)
            p_beg = Vector((ox, oy, oz)) - ax * 0.54
            for p_hb in (p_beg, p_end):
                h_ped = max(0.50, (oz + r_max_sc + 0.16) - (ck.Z_DECK - 0.02))
                ck.add_disjoint_box(bm_brg, (p_hb.x, p_hb.y, ck.Z_DECK - 0.02 + 0.5 * h_ped), (0.62, 0.62, h_ped), mat_idx=1)
                ck.add_disjoint_box(bm_brg, (p_hb.x, p_hb.y, ck.Z_DECK + 0.09), (0.84, 0.84, 0.18), mat_idx=2)
            # Gối đồng dẫn hướng giữa thân trục vít ngang mặt tiền (khe an toàn 16 cm quanh ren -> 0 chạm BVH, neo thẳng xuống mặt bệ máy như Concept!)
            p_mid_h = Vector((ox, oy, oz)) + ax * (0.5 * L_s)
            r_in_h = r_max_sc + 0.16
            M_hm = (
                Matrix.Translation((p_mid_h.x - 0.24, p_mid_h.y, p_mid_h.z)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
                if abs(ax.x) > 0.5
                else Matrix.Translation((p_mid_h.x, p_mid_h.y - 0.24, p_mid_h.z)) @ Matrix.Rotation(-math.pi * 0.5, 4, "X")
            )
            ck.add_closed_lathe(
                bm_brg, M_hm,
                [(r_in_h, 0.0), (r_in_h + 0.22, 0.0), (r_in_h + 0.22, 0.48), (r_in_h, 0.48), (r_in_h, 0.0)],
                20, mat_idx=2, smooth=True,
            )
        else:
            # Trục vít đứng nâng núi:
            # 1) Bệ gối đỡ đẩy đỉnh (`z_cap0 = oz + L_s + 0.16` -> nối khít 100% lên mặt đáy sàn trên, XÓA HẲN khe hở 90 cm mà vẫn chừa 16 cm đỉnh trục vít -> 0 chạm BVH!)
            z_cap0 = oz + L_s + 0.16
            z_slab_bot = (ck.Z_TREE - 0.86) if oz > 10.0 else (ck.Z_PLAZA - 0.80)
            h_cap = max(0.35, z_slab_bot - z_cap0)
            ck.add_closed_lathe(
                bm_brg, Matrix.Translation((ox, oy, z_cap0)),
                [(0.0, 0.0), (0.86, 0.0), (0.94, 0.32 * h_cap), (1.36, 0.82 * h_cap), (1.42, h_cap), (0.0, h_cap)],
                20, mat_idx=1, smooth=False,
            )
            ck.add_annular_collar_bm(bm_brg, ox, oy, z_cap0 + 0.04, z_cap0 + 0.24, 0.72, 1.02, 20, mat_idx=2, smooth=True)
            # 2) Con trượt đai ốc đồng mặt bích giữa thân trục vít (`r_in = r_max_sc + 0.16` -> chừa 16 cm quanh đỉnh ren -> 0 chạm BVH!)
            z_nut0 = oz + 0.34 * L_s
            r_nut_in = r_max_sc + 0.16
            ck.add_annular_collar_bm(bm_brg, ox, oy, z_nut0, z_nut0 + 1.05, r_nut_in, r_nut_in + 0.48, 24, mat_idx=0, smooth=True)
            ck.add_annular_collar_bm(bm_brg, ox, oy, z_nut0 + 0.32, z_nut0 + 0.72, r_nut_in + 0.44, r_nut_in + 0.66, 24, mat_idx=2, smooth=False)
            # 3) Đôi trụ ray dẫn hướng thép bạc sáng (`oy ± 1.04 m`, từ trên mặt bánh răng dẫn động chân vít `oz + 0.18` chạy suốt lên bệ đỉnh!)
            for sgn_g in (-1.0, 1.0):
                yg = oy + sgn_g * 1.04
                ck.add_closed_lathe(
                    bm_brg, Matrix.Translation((ox, yg, oz + 0.18)),
                    [(0.0, 0.0), (0.15, 0.0), (0.15, z_slab_bot - (oz + 0.18)), (0.0, z_slab_bot - (oz + 0.18))],
                    14, mat_idx=3, smooth=True,
                )
                # Tai kẹp nối con trượt đai ốc vào đôi trụ ray dẫn hướng
                ck.add_disjoint_box(bm_brg, (ox, oy + sgn_g * (0.5 * (r_nut_in + 0.44 + 1.04)), z_nut0 + 0.52), (0.48, 1.08 - r_nut_in, 0.56), mat_idx=1)
                # Đế cổ trục dẫn hướng
                ck.add_closed_lathe(
                    bm_brg, Matrix.Translation((ox, yg, oz + 0.16)),
                    [(0.0, 0.0), (0.30, 0.0), (0.30, 0.24), (0.0, 0.24)],
                    14, mat_idx=2, smooth=True,
                )

    ck.finalize_bmesh_object(scene, mats_dict, bm_brg, ["aged_bronze", "gunmetal", "brass_gold", "silver_bright"], "CW_lead_screw_bearings", mon)

    # Con lắc đồng hồ trung tâm (`CW_pendulum` `2-manifold`) đặt giữa khoang gầm Exedra
    p_cfg = next(o for o in spec["oscillations"] if o["part"] == "CW_pendulum")
    bm_pen = bmesh.new()
    ck.add_disjoint_beam(bm_pen, (0.0, 0.0, 0.0), (0.0, 0.0, -5.20), 0.16, 0.12, mat_idx=1)
    M_bob = Matrix.Translation((0.0, 0.0, -5.45)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    ck.add_closed_lathe(
        bm_pen, M_bob,
        [(0.0, -0.24), (1.15, -0.20), (1.35, -0.06), (1.35, 0.06), (1.15, 0.20), (0.0, 0.24)],
        24, mat_idx=0, smooth=True,
    )
    pendulum_ob = ck.finalize_bmesh_object(
        scene, mats_dict, bm_pen, ["brass_gold", "blued_steel"], "CW_pendulum", root,
        location=tuple(p_cfg["pivot_m"]),
    )
    return screw_objs, pendulum_ob


# ==============================================================================
# 4. KHỐI NÚI THÉP BẠC ĐA DIỆN PHAY XƯỚC (`CW_olympus_metal_massif` `2-manifold`)
# ==============================================================================

def _add_crystalline_steel_shard(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    rx: float,
    ry: float,
    yaw_deg: float,
    lean_x: float,
    lean_y: float,
    n_sides: int,
    seed: int,
    light_dir: Vector,
) -> None:
    rng = random.Random(seed)
    yaw = math.radians(yaw_deg)
    angs = sorted([2.0 * math.pi * k / n_sides + rng.uniform(-0.16, 0.16) for k in range(n_sides)])
    base_ring = []
    mid_ring = []
    z_mid = z0 + 0.62 * (z1 - z0)
    for a in angs:
        rr = rng.uniform(0.84, 1.12)
        lx, ly = rx * rr * math.cos(a), ry * rr * math.sin(a)
        wx = cx + lx * math.cos(yaw) - ly * math.sin(yaw)
        wy = cy + lx * math.sin(yaw) + ly * math.cos(yaw)
        base_ring.append(bm.verts.new((wx, wy, z0)))
        mx = cx + 0.58 * lean_x + 0.64 * (wx - cx)
        my = cy + 0.58 * lean_y + 0.64 * (wy - cy)
        mid_ring.append(bm.verts.new((mx, my, z_mid + rng.uniform(-0.45, 0.45))))

    apex = bm.verts.new((cx + lean_x, cy + lean_y, z1))
    bot_c = bm.verts.new((cx, cy, z0))
    for k in range(n_sides):
        kn = (k + 1) % n_sides
        f1 = bm.faces.new((base_ring[k], base_ring[kn], mid_ring[kn], mid_ring[k]))
        f2 = bm.faces.new((mid_ring[k], mid_ring[kn], apex))
        fb = bm.faces.new((bot_c, base_ring[kn], base_ring[k]))
        fb.material_index = 3
        fb.smooth = False
        for fc in (f1, f2):
            fc.smooth = False
            fc.normal_update()
            lit = fc.normal.dot(light_dir)
            fc.material_index = 0 if lit >= 0.24 else (1 if lit >= -0.15 else 2)


def build_faceted_olympus_metal_massif(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    mon: bpy.types.Object,
    spec: dict,
) -> bpy.types.Object:
    """Lưới núi thép bạc đa diện KÍN `2-manifold` (`smooth = False`) đỡ dưới Thềm Trước Điện, Hành Lang Trái, Đại Điện & Sân Cổ Thụ,
    tự động khoét sạch 100% khoang máy bánh răng, trục vít nâng núi & giàn cắt kéo (`gear_wall_overlaps == []`)!"""
    nx, ny = 28, 34
    xs = np.linspace(-16.20, 11.40, nx + 1)
    ys = np.linspace(23.20, 58.10, ny + 1)
    GX, GY = np.meshgrid(xs, ys)

    rng = np.random.default_rng(505)
    JX = GX + rng.uniform(-0.28, 0.28, GX.shape)
    JY = GY + rng.uniform(-0.28, 0.28, GY.shape)
    JX[:, 0], JX[:, -1] = GX[:, 0], GX[:, -1]
    JY[0, :], JY[-1, :] = GY[0, :], GY[-1, :]

    z_base = ck.Z_DECK + 0.12
    Z = np.full_like(JX, z_base)

    # Khối lõi núi dưới Đại Điện, Thềm Trước Điện, Hành Lang Trái & Sườn Sân Cổ Thụ
    def _box_hill(x0, y0, x1, y1, z_top, slope_m):
        dx = np.maximum(np.maximum(x0 - JX, JX - x1), 0.0)
        dy = np.maximum(np.maximum(y0 - JY, JY - y1), 0.0)
        return z_top - slope_m * np.hypot(dx, dy)

    Z = np.maximum(Z, _box_hill(ck.PODIUM[0] + 0.3, ck.PODIUM[1] + 0.3, ck.PODIUM[2] - 0.4, ck.PODIUM[3] - 3.1, ck.Z_TEMPLE - 1.35, 3.4))
    Z = np.maximum(Z, _box_hill(ck.TERRACE_RECT[0] + 0.4, ck.TERRACE_RECT[1] + 0.5, ck.TERRACE_RECT[2] - 0.5, ck.TERRACE_RECT[3], ck.Z_TERRACE - 1.05, 2.9))
    Z = np.maximum(Z, _box_hill(ck.LEFT_GALLERY[0] + 1.4, ck.LEFT_GALLERY[1] + 0.5, ck.LEFT_GALLERY[2], ck.LEFT_GALLERY[3] - 3.1, ck.Z_TEMPLE - 1.35, 3.5))
    # Gờ vách đá thép bậc trên phía trên Cầu thang phải (chỉ ở x <= 8.2, để bên dưới & bên phải cầu thang mở trọn khoang máy tối màu!)
    Z = np.maximum(Z, _box_hill(ck.PODIUM[2], 35.0, 7.60, 46.5, ck.Z_TREE - 1.25, 4.2))

    # Gợn đa diện tinh thể góc cạnh trên sườn vách trước (giữa Exedra và Thềm Trước Điện!)
    facet_noise = rng.uniform(-1.65, 1.75, Z.shape)
    on_slope = (Z > z_base + 1.2) & (Z < ck.Z_TERRACE - 1.3)
    Z = np.where(on_slope, Z + facet_noise, Z)

    # Khe vực thác giữa núi W5 (x ~ 4.5, y ~ 26..31)
    in_gorge = (np.abs(JX - 4.65) < 2.20) & (JY < 31.2)
    Z = np.where(in_gorge, np.minimum(Z, 12.2 + (JY - 25.0) * 1.45), Z)

    # Kẹp trần dưới các mặt sàn kiến trúc để không trồi đá xuyên sàn/bậc thang
    in_terrace = (JX >= ck.TERRACE_RECT[0] - 0.4) & (JX <= ck.TERRACE_RECT[2] + 0.4) & (JY >= ck.TERRACE_RECT[1] - 0.4) & (JY <= ck.TERRACE_RECT[3] + 0.3)
    Z = np.where(in_terrace, np.minimum(Z, ck.Z_TERRACE - 1.02), Z)
    in_podium = (JX >= ck.PODIUM[0] - 0.6) & (JX <= ck.PODIUM[2] + 0.6) & (JY >= ck.PODIUM[1] - 0.6) & (JY <= ck.PODIUM[3] + 0.6)
    Z = np.where(in_podium, np.minimum(Z, ck.Z_TEMPLE - 1.30), Z)
    in_lg = (JX >= ck.LEFT_GALLERY[0] - 0.4) & (JX <= ck.LEFT_GALLERY[2] + 0.2) & (JY >= ck.LEFT_GALLERY[1] - 0.4) & (JY <= ck.LEFT_GALLERY[3] + 0.4)
    Z = np.where(in_lg, np.minimum(Z, ck.Z_TEMPLE - 1.30), Z)

    # Tránh lòng thang trái, thang phải & vòng cột Exedra
    d_ex = np.hypot(JX - ck.PLAZA_C[0], JY - ck.PLAZA_C[1])
    Z = np.where(d_ex < ck.PLAZA_R + 0.85, z_base, Z)
    d_rot = np.hypot(JX - ck.ROT_C[0], JY - ck.ROT_C[1])
    Z = np.where(d_rot < ck.ROT_TERRACE_R + 0.75, z_base, Z)

    for sp in (ck.STAIR_LEFT, ck.STAIR_RIGHT):
        in_st = (np.abs(JX - sp["x"]) <= sp["w"] * 0.5 + 1.35) & (JY >= sp["y0"] - 1.2) & (JY <= sp["y1"] + 1.2)
        t_st = np.clip((JY - sp["y0"]) / max(0.1, sp["y1"] - sp["y0"]), 0.0, 1.0)
        z_st = sp["z0"] + (sp["z1"] - sp["z0"]) * t_st - 2.10
        Z = np.where(in_st, np.minimum(Z, np.maximum(z_base, z_st)), Z)

    # Mở thoáng hoàn toàn khoang máy dưới Cầu Thang Phải & Trống Cổ Thụ (x > 8.85 hạ dốc êm về z_base -> XÓA SẠCH 100% mảng tường xám phẳng đứng sau dàn 6 bánh răng!)
    Z = np.where(JX > 8.85, z_base, Z)

    # Tự động khoét sạch vùng an toàn quanh MỌI bánh răng & trục vít trong spec!
    for gg in spec["gears"]:
        gx_c, gy_c, gz_c = gg["center_m"]
        r_g = outer_radius(float(gg["module"]), int(gg["teeth"])) * MM
        d_xy = np.hypot(JX - gx_c, JY - gy_c)
        near_g = d_xy < (r_g + 1.65)
        Z = np.where(near_g, np.minimum(Z, max(z_base, gz_c - r_g - 1.25)), Z)

    for sc_cfg in spec["lead_screws"]:
        sx, sy, sz = sc_cfg["origin_m"]
        d_sc = np.hypot(JX - sx, JY - sy)
        Z = np.where(d_sc < 1.85, z_base, Z)

    Z = np.maximum(Z, z_base)
    Z[0, :], Z[-1, :], Z[:, 0], Z[:, -1] = z_base, z_base, z_base, z_base

    mat_mtn = ["silver_facet_hi", "silver_facet_mid", "silver_facet_dark", "gunmetal"]
    bm = bmesh.new()
    V = [[bm.verts.new((float(JX[j, i]), float(JY[j, i]), float(Z[j, i]))) for i in range(nx + 1)] for j in range(ny + 1)]
    light_dir = Vector((0.64, -0.58, 0.50)).normalized()

    for j in range(ny):
        for i in range(nx):
            v00, v10, v11, v01 = V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]
            tris = [(v00, v10, v11), (v00, v11, v01)] if ((i + j) % 2 == 0) else [(v00, v10, v01), (v10, v11, v01)]
            for ta, tb, tc in tris:
                fc = bm.faces.new((ta, tb, tc))
                fc.smooth = False
                zc_t = (ta.co.z + tb.co.z + tc.co.z) / 3.0
                xc_t = (ta.co.x + tb.co.x + tc.co.x) / 3.0
                if zc_t < z_base + 0.25 or (xc_t > 7.60 and zc_t < 18.5):
                    fc.material_index = 3
                else:
                    nrm = ((tb.co - ta.co).cross(tc.co - ta.co)).normalized()
                    lit = nrm.dot(light_dir)
                    fc.material_index = 0 if lit >= 0.22 else (1 if lit >= -0.16 else 2)

    border = (
        [V[0][i] for i in range(nx + 1)]
        + [V[j][nx] for j in range(1, ny + 1)]
        + [V[ny][i] for i in range(nx - 1, -1, -1)]
        + [V[j][0] for j in range(ny - 1, 0, -1)]
    )
    z_bot_sk = ck.Z_DECK + 0.02
    low = [bm.verts.new((v.co.x, v.co.y, z_bot_sk)) for v in border]
    for k in range(len(border)):
        kn = (k + 1) % len(border)
        fc_s = bm.faces.new((border[k], low[k], low[kn], border[kn]))
        fc_s.material_index = 3
        fc_s.smooth = False
    c_bot = bm.verts.new((0.0, 40.0, z_bot_sk))
    for k in range(len(low)):
        kn = (k + 1) % len(low)
        fc_b = bm.faces.new((c_bot, low[kn], low[k]))
        fc_b.material_index = 3
        fc_b.smooth = False

    # Các mảng đa diện tinh thể thép phay đan xen nhiều tầng bất đối xứng (không xếp đều 1 hàng nón nhọn!)
    shards = [
        (-9.60, 29.80, 12.20, 22.80, 4.1, 2.8, -22.0,  0.9,  0.8, 4, 201),
        (-6.20, 28.40, 11.80, 19.60, 3.8, 2.6,  28.0, -0.7,  0.9, 5, 208),
        (-3.60, 29.50, 13.40, 23.15, 4.2, 2.7,  14.0,  0.5,  1.1, 4, 202),
        ( 0.45, 28.80, 11.80, 21.40, 3.9, 2.8, -31.0, -0.8,  1.0, 5, 203),
        ( 1.85, 30.20, 15.20, 23.35, 3.4, 2.5,  19.0, -0.4,  0.7, 4, 209),
        ( 7.35, 29.60, 12.60, 22.90, 3.3, 2.9,  34.0, -0.9,  0.6, 4, 204),
        ( 7.95, 34.00, 15.20, 24.85, 2.9, 3.2,  16.0, -0.7,  0.4, 5, 205),
        ( 7.80, 38.20, 17.50, 25.40, 2.6, 3.0, -18.0, -0.6,  0.2, 4, 207),
        (-11.4, 35.20, 13.00, 25.80, 3.4, 3.2, -32.0,  0.6,  0.4, 4, 206),
        # Tinh thể trụ đá thép đa diện mặt hậu & hông trái (`180°` & `90°` sắc cạnh 360°, không còn mảng vách hộp phẳng!)
        (-13.8, 49.50,  3.20, 25.60, 3.2, 4.4,  24.0,  1.2, -0.5, 5, 210),
        (-11.8, 55.20,  3.20, 24.80, 3.8, 3.0, -19.0,  0.6, -1.2, 4, 211),
        ( -5.4, 55.40,  3.20, 25.40, 4.2, 3.1,  16.0,  0.0, -1.3, 5, 212),
        (  1.4, 55.30,  3.20, 24.90, 4.0, 3.0, -24.0, -0.5, -1.2, 4, 213),
        (  5.6, 52.80,  4.50, 24.20, 3.0, 3.4,  28.0, -1.0, -0.8, 4, 214),
    ]
    for sh in shards:
        _add_crystalline_steel_shard(bm, *sh, light_dir=light_dir)

    return ck.finalize_bmesh_object(scene, mats_dict, bm, mat_mtn, "CW_olympus_metal_massif", mon, uv_scale=0.16)


# ==============================================================================
# 5. QUẢNG TRƯỜNG SAO MẶT TRỜI HỌC VIỆN PYTHAGORAS, EXEDRA 26 CỘT & ROTUNDA VÒM BẠC
# ==============================================================================

def load_trellis_gold_statue(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    sculpt_cache: dict[str, bpy.types.Object],
    stem: str,
    name: str,
    parent: bpy.types.Object,
    x: float,
    y: float,
    z: float,
    height_m: float,
    rz_rad: float,
    center_base: bool = True,
) -> bpy.types.Object:
    if stem not in sculpt_cache:
        path = ck.SCULPT_DIR / f"{stem}.glb"
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        new_obs = [o for o in bpy.data.objects if o not in before]
        src = next(o for o in new_obs if o.type == "MESH")
        src.data.transform(src.matrix_world)
        src.parent = None
        src.matrix_world = Matrix.Identity(4)
        for o in new_obs:
            if o is not src:
                bpy.data.objects.remove(o, do_unlink=True)
        src.name = f"_src_{stem}"
        src.data.materials.clear()
        src.data.materials.append(mats_dict["brass_gold"])
        if src.name in scene.collection.objects:
            scene.collection.objects.unlink(src)
        sculpt_cache[stem] = src

    src = sculpt_cache[stem]
    dx = dy = 0.0
    if center_base:
        a = np.empty(len(src.data.vertices) * 3, np.float32)
        src.data.vertices.foreach_get("co", a)
        V = a.reshape(-1, 3)
        base = V[V[:, 2] < 0.06][:, :2]
        if len(base):
            c_, s_ = math.cos(rz_rad), math.sin(rz_rad)
            rx = base[:, 0] * c_ - base[:, 1] * s_
            ry = base[:, 0] * s_ + base[:, 1] * c_
            dx = -0.5 * float(rx.min() + rx.max()) * height_m
            dy = -0.5 * float(ry.min() + ry.max()) * height_m

    ob = src.copy()
    ob.name = name
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Matrix.Rotation(rz_rad, 4, "Z").to_quaternion()
    ob.location = Vector((x + dx, y + dy, z))
    ob.scale = Vector((height_m, height_m, height_m))
    ob.parent = parent
    scene.collection.objects.link(ob)
    return ob


def build_pythagoras_exedra_and_rotunda(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    sculpt_cache: dict[str, bpy.types.Object],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Dựng Quảng trường Học viện Pythagoras, Đĩa Sao Mặt Trời 16 tia tự xoay, Vòng 26 cột Exedra,
    Đài phun Hải Mã vàng & Đền tròn Rotunda 2 tầng vòm bạc 16 sườn đóng kín + chóp mũi khoan."""

    zP = ck.Z_PLAZA
    px_c, py_c = ck.PLAZA_C

    # 1. Sàn thép bạc Quảng trường Exedra (giếng thiên văn r = 4.56..5.48 m, tâm giếng lùi nhẹ +0.90 m theo +Y để cách xa thùy Đài phun LOBE_C -> 0 chạm & chứa đại tinh bàn Mặt Trời Ø 9,2 m!)
    dial_cy = py_c + 0.90
    bm_pz = bmesh.new()
    ck.add_annular_collar_bm(bm_pz, px_c, dial_cy, zP - 0.85, zP, 5.48, ck.PLAZA_R - 0.95, 64, mat_idx=0, smooth=False)
    ck.add_annular_collar_bm(bm_pz, px_c, py_c, zP - 0.85, zP, ck.PLAZA_R - 1.10, ck.PLAZA_R, 64, mat_idx=0, smooth=False)
    # Đáy giếng tinh bàn bạc-đồng sáng ấm (không để hố đen!) & đảo tròn tâm đỡ Sao Mặt Trời 16 tia
    ck.add_closed_lathe(
        bm_pz, Matrix.Translation((px_c, dial_cy, zP - 0.85)),
        [(0.0, 0.0), (5.52, 0.0), (5.52, 0.44), (4.56, 0.44), (4.56, 0.74), (0.0, 0.74)],
        64, mat_idx=0, smooth=False,
    )
    # Đai diềm chìa khóa vàng ôm ngoài sân Exedra
    ck.add_annular_collar_bm(bm_pz, px_c, py_c, zP - 0.78, zP - 0.08, ck.PLAZA_R - 0.12, ck.PLAZA_R + 0.16, 64, mat_idx=3, smooth=False)
    ck.add_annular_collar_bm(bm_pz, px_c, py_c, zP - 0.08, zP + 0.10, ck.PLAZA_R - 0.15, ck.PLAZA_R + 0.24, 64, mat_idx=1, smooth=False)

    # Sàn thùy Đài phun trước (mỏng 0.35 m ở rìa sau để không chạm vành bánh răng tinh bàn!), Thềm Rotunda trái & Thềm lối ra thang phải
    ck.add_closed_lathe(
        bm_pz, Matrix.Translation((ck.LOBE_C[0], ck.LOBE_C[1], zP - 0.05)),
        [(0.0, -0.75), (3.45, -0.75), (ck.LOBE_R, -0.02), (ck.LOBE_R, 0.05), (0.0, 0.05)],
        48, mat_idx=0, smooth=False,
    )
    ck.add_annular_collar_bm(bm_pz, ck.LOBE_C[0], ck.LOBE_C[1], zP - 0.72, zP - 0.08, ck.LOBE_R - 0.10, ck.LOBE_R + 0.14, 48, mat_idx=3, smooth=False)
    ck.add_annular_collar_bm(bm_pz, ck.LOBE_C[0], ck.LOBE_C[1], zP - 0.08, zP + 0.08, ck.LOBE_R - 0.12, ck.LOBE_R + 0.20, 48, mat_idx=1, smooth=False)
    for (cx_d, cy_d), r_d in ((ck.ROT_C, ck.ROT_TERRACE_R), (ck.EXIT_C, ck.EXIT_R)):
        ck.add_closed_lathe(
            bm_pz, Matrix.Translation((cx_d, cy_d, zP - 0.80)),
            [(0.0, 0.0), (r_d, 0.0), (r_d, 0.80), (0.0, 0.80)],
            48, mat_idx=0, smooth=False,
        )
        ck.add_annular_collar_bm(bm_pz, cx_d, cy_d, zP - 0.72, zP - 0.08, r_d - 0.10, r_d + 0.14, 48, mat_idx=3, smooth=False)
        ck.add_annular_collar_bm(bm_pz, cx_d, cy_d, zP - 0.08, zP + 0.08, r_d - 0.12, r_d + 0.20, 48, mat_idx=1, smooth=False)

    ck.finalize_bmesh_object(
        scene, mats_dict, bm_pz,
        ["silver_bright", "brass_gold", "gunmetal", "meander_gold"],
        "CW_exedra_plaza", mon, uv_scale=0.25,
    )

    # 2. Đĩa Sao Mặt Trời Học Viện Pythagoras 16 Tia Vàng Tự Xoay (`CW_pythagoras_sunburst_rotor` `Ø 9,2 m` phủ rộng mặt sân như Concept!)
    bm_sun = bmesh.new()
    ck.add_closed_lathe(
        bm_sun, Matrix.Identity(4),
        [(0.0, 0.0), (1.62, 0.0), (1.62, 0.20), (1.26, 0.28), (0.62, 0.35), (0.0, 0.37)],
        32, mat_idx=0, smooth=True,
    )
    ck.add_annular_collar_bm(bm_sun, 0.0, 0.0, 0.0, 0.15, 4.30, 4.56, 48, mat_idx=1, smooth=True)
    for kr in range(16):
        ang = 2.0 * math.pi * kr / 16.0
        r_tip = 4.48 if (kr % 2 == 0) else 3.92
        w_base = 0.50 if (kr % 2 == 0) else 0.36
        ca, sa = math.cos(ang), math.sin(ang)
        nx_r, ny_r = -sa, ca
        v_bl = bm_sun.verts.new((1.40 * ca - w_base * nx_r, 1.40 * sa - w_base * ny_r, 0.02))
        v_br = bm_sun.verts.new((1.40 * ca + w_base * nx_r, 1.40 * sa + w_base * ny_r, 0.02))
        v_tip = bm_sun.verts.new((r_tip * ca, r_tip * sa, 0.05))
        v_crest = bm_sun.verts.new((2.65 * ca, 2.65 * sa, 0.28 if (kr % 2 == 0) else 0.22))
        bm_sun.faces.new((v_bl, v_br, v_crest)).material_index = 0
        bm_sun.faces.new((v_br, v_tip, v_crest)).material_index = 0
        bm_sun.faces.new((v_tip, v_bl, v_crest)).material_index = 1
        bm_sun.faces.new((v_br, v_bl, v_tip)).material_index = 1
    sunburst_rotor = ck.finalize_bmesh_object(
        scene, mats_dict, bm_sun, ["brass_gold", "brass_warm"],
        "CW_pythagoras_sunburst_rotor", root,
        location=(px_c, dial_cy, zP - 0.04),
    )

    # 3. Hành Lang Vòng Cột Đôi Hình C & Mái Vòm Bạc Trơn Mượt Liền Khối Có 2 Đầu Hồi Tam Giác Exedra (`CW_exedra_colonnade` — XÓA HẲN 39 gân vạch ngang, quét trơn 144×24 phân đoạn mượt 100% như Concept!)
    bm_ex = bmesh.new()
    r_col_in, r_col_out = 7.05, 9.35
    r_mid_ex = 0.5 * (r_col_in + r_col_out)   # 8.20 m
    n_col_pairs = 20
    n_arc_ex = 144

    def _add_smooth_arc_band(r_in_b: float, r_out_b: float, z0_b: float, z1_b: float, mat_side_b: int, mat_top_b: int) -> None:
        vo0, vo1, vi0, vi1 = [], [], [], []
        for k_b in range(n_arc_ex + 1):
            a_b = ck.EX_A0 + (ck.EX_A1 - ck.EX_A0) * k_b / float(n_arc_ex)
            ca_b, sa_b = math.cos(a_b), math.sin(a_b)
            vo0.append(bm_ex.verts.new((px_c + r_out_b * ca_b, py_c + r_out_b * sa_b, z0_b)))
            vo1.append(bm_ex.verts.new((px_c + r_out_b * ca_b, py_c + r_out_b * sa_b, z1_b)))
            vi0.append(bm_ex.verts.new((px_c + r_in_b * ca_b, py_c + r_in_b * sa_b, z0_b)))
            vi1.append(bm_ex.verts.new((px_c + r_in_b * ca_b, py_c + r_in_b * sa_b, z1_b)))
        for k_b in range(n_arc_ex):
            f_out = bm_ex.faces.new((vo0[k_b], vo0[k_b + 1], vo1[k_b + 1], vo1[k_b]))
            f_in = bm_ex.faces.new((vi0[k_b + 1], vi0[k_b], vi1[k_b], vi1[k_b + 1]))
            f_out.material_index = f_in.material_index = mat_side_b
            f_out.smooth = f_in.smooth = True
            f_top = bm_ex.faces.new((vo1[k_b], vo1[k_b + 1], vi1[k_b + 1], vi1[k_b]))
            f_bot = bm_ex.faces.new((vo0[k_b + 1], vo0[k_b], vi0[k_b], vi0[k_b + 1]))
            f_top.material_index = mat_top_b
            f_bot.material_index = mat_side_b
            f_top.smooth = f_bot.smooth = False
        for f_cap in (
            bm_ex.faces.new((vo0[0], vo1[0], vi1[0], vi0[0])),
            bm_ex.faces.new((vo0[n_arc_ex], vi0[n_arc_ex], vi1[n_arc_ex], vo1[n_arc_ex])),
        ):
            f_cap.material_index = mat_side_b
            f_cap.smooth = False

    # Bậc nền Stylobate cong trơn mượt nâng đôi hàng cột
    _add_smooth_arc_band(6.72, 9.68, zP, zP + 0.20, mat_side_b=1, mat_top_b=0)

    for k in range(n_col_pairs):
        a = ck.EX_A0 + (ck.EX_A1 - ck.EX_A0) * k / float(n_col_pairs - 1)
        ca_k, sa_k = math.cos(a), math.sin(a)
        for r_ring in (r_col_in, r_col_out):
            ck.add_fluted_column_bm(bm_ex, px_c + r_ring * ca_k, py_c + r_ring * sa_k, zP + 0.20, ck.EX_COL_H, 0.235, mat_shaft=0, mat_cap=1, flutes=10)

    # Dầm cổ điển Architrave + chỉ Frieze vàng mảnh liền lạc + gờ Cornice bạc trơn (144 phân đoạn mượt, 0 răng vạch đứt khúc!)
    zE0 = zP + 0.20 + ck.EX_COL_H
    _add_smooth_arc_band(6.82, 9.58, zE0, zE0 + 0.34, mat_side_b=0, mat_top_b=0)
    _add_smooth_arc_band(6.76, 9.64, zE0 + 0.34, zE0 + 0.45, mat_side_b=1, mat_top_b=1)
    _add_smooth_arc_band(6.58, 9.82, zE0 + 0.45, zE0 + 0.66, mat_side_b=0, mat_top_b=0)

    # Mái Vòm Cong Bạc Trơn Mượt Liền Khối (`144` bước cung × `24` bước vòm elip, `smooth=True` 100% mặt vòm, `0` gân chia vạch, sống vòm cao +1,05 m trên diềm!)
    n_vault_prof = 24
    r_vault_half = 1.54
    h_vault_rise = 1.05
    z_vault_base = zE0 + 0.64
    vault_prof = [
        (
            r_mid_ex + r_vault_half * math.cos(math.pi * ip / float(n_vault_prof)),
            z_vault_base + h_vault_rise * math.sin(math.pi * ip / float(n_vault_prof)),
        )
        for ip in range(n_vault_prof + 1)
    ]
    vault_rings: list[list[bmesh.types.BMVert]] = []
    for k_v in range(n_arc_ex + 1):
        a_v = ck.EX_A0 + (ck.EX_A1 - ck.EX_A0) * k_v / float(n_arc_ex)
        ca_v, sa_v = math.cos(a_v), math.sin(a_v)
        vault_rings.append([bm_ex.verts.new((px_c + rv * ca_v, py_c + rv * sa_v, zv)) for rv, zv in vault_prof])

    for k_v in range(n_arc_ex):
        ra_v, rb_v = vault_rings[k_v], vault_rings[k_v + 1]
        for ip in range(n_vault_prof):
            # vault_prof đi từ r_max (ip=0) qua đỉnh vòm sang r_min (ip=n_vault_prof), góc a tăng ngược chiều kim đồng hồ -> pháp tuyến hướng lên (+Z)!
            f_v = bm_ex.faces.new((ra_v[ip], rb_v[ip], rb_v[ip + 1], ra_v[ip + 1]))
            f_v.material_index = 0
            f_v.smooth = True
        # Mặt đáy đóng kín 2-manifold nằm ẩn trong gờ Cornice (`smooth = False` để tách sạch pháp tuyến mép vòm không bị sẫm biên!)
        f_vb = bm_ex.faces.new((ra_v[0], ra_v[-1], rb_v[-1], rb_v[0]))
        f_vb.material_index = 0
        f_vb.smooth = False

    f_vs = bm_ex.faces.new(vault_rings[0][::-1])
    f_ve = bm_ex.faces.new(vault_rings[-1])
    f_vs.material_index = f_ve.material_index = 0
    f_vs.smooth = f_ve.smooth = False
    bmesh.ops.triangulate(bm_ex, faces=[f_vs, f_ve])

    # Hai cổng trán tường tam giác cổ điển (Propylon Gable Pediments `/\`) thanh lịch đồng sắc bạc – chỉ vàng như Concept gốc!
    for idx_end, a_end in enumerate((ck.EX_A0, ck.EX_A1)):
        sgn_out = -1.0 if idx_end == 0 else 1.0
        rad_v = Vector((math.cos(a_end), math.sin(a_end), 0.0))
        tan_v = Vector((-math.sin(a_end), math.cos(a_end), 0.0)) * sgn_out
        p_Port = Vector((px_c, py_c, 0.0)) + rad_v * r_mid_ex
        for u_pil in (-1.18, 1.18):
            pp = p_Port + rad_v * u_pil + tan_v * 0.16
            ck.add_disjoint_box(bm_ex, (pp.x, pp.y, zP + 0.20 + 0.5 * ck.EX_COL_H), (0.54, 0.54, ck.EX_COL_H), mat_idx=0, rot_xyz=(0.0, 0.0, a_end))
        M_gab = Matrix((
            (rad_v.x, 0.0, tan_v.x, p_Port.x),
            (rad_v.y, 0.0, tan_v.y, p_Port.y),
            (0.0,     1.0, 0.0,     zE0 + 0.64),
            (0.0,     0.0, 0.0,     1.0),
        ))
        ck.add_disjoint_prism(bm_ex, [(-1.66, 0.0), (1.66, 0.0), (0.0, 1.20)], -0.14, 0.26, mat_side=0, mat_top=0, mat_bot=0, M=M_gab)
        ck.add_disjoint_prism(bm_ex, [(-1.30, 0.10), (1.30, 0.10), (0.0, 0.96)], 0.16, 0.30, mat_side=2, mat_top=2, mat_bot=2, M=M_gab)

    ex_col_ob = ck.finalize_bmesh_object(scene, mats_dict, bm_ex, ["silver_bright", "brass_gold", "silver_facet_mid", "gunmetal"], "CW_exedra_colonnade", mon)
    # Gán UV tọa độ cung cực `(u_arc, v_arch)` liền mạch 100% cho toàn bộ mặt mái vòm trơn để không có đường gãy UV triplanar!
    uv_ex = ex_col_ob.data.uv_layers.active.data
    for poly in ex_col_ob.data.polygons:
        if poly.use_smooth and len(poly.loop_indices) == 4:
            c_poly = poly.center
            if c_poly.z > zE0 + 0.60:
                angs_uv = []
                phis_uv = []
                for li in poly.loop_indices:
                    co = ex_col_ob.data.vertices[ex_col_ob.data.loops[li].vertex_index].co
                    ang_l = math.atan2(co.y - py_c, co.x - px_c)
                    if ang_l < -math.pi * 0.5:
                        ang_l += 2.0 * math.pi
                    r_l = math.hypot(co.x - px_c, co.y - py_c)
                    angs_uv.append((ang_l - ck.EX_A0) * r_mid_ex * 0.14)
                    phis_uv.append((r_l - (r_mid_ex - r_vault_half)) * 0.22)
                for li, u_val, v_val in zip(poly.loop_indices, angs_uv, phis_uv):
                    uv_ex[li].uv = (u_val, v_val)

    # 4. Bể Đài Phun Nước & Tượng Hải Mã Vàng (`CW_fountain_basin` + `CW_statue_fountain`)
    lx, ly = ck.LOBE_C
    bm_ft = bmesh.new()
    ck.add_annular_collar_bm(bm_ft, lx, ly, zP, zP + 0.82, 3.05, 3.55, 40, mat_idx=0, smooth=True)
    ck.add_annular_collar_bm(bm_ft, lx, ly, zP + 0.82, zP + 0.96, 3.00, 3.68, 40, mat_idx=1, smooth=True)
    ck.add_closed_lathe(bm_ft, Matrix.Translation((lx, ly, zP + 0.05)), [(0.0, 0.0), (3.04, 0.0), (3.04, 0.58), (0.0, 0.58)], 36, mat_idx=2, smooth=True)
    ck.add_closed_lathe(bm_ft, Matrix.Translation((lx, ly, zP + 0.58)), [(0.0, 0.0), (1.65, 0.0), (1.65, 0.38), (0.0, 0.38)], 32, mat_idx=1, smooth=True)
    ck.finalize_bmesh_object(scene, mats_dict, bm_ft, ["silver_bright", "brass_gold", "sea_glass"], "CW_fountain_basin", mon)

    load_trellis_gold_statue(
        scene, mats_dict, sculpt_cache,
        stem="e5r_fountain_group", name="CW_statue_fountain", parent=mon,
        x=lx, y=ly, z=zP + 0.96, height_m=4.20, rz_rad=math.radians(-148.0), center_base=True,
    )

    # 5. Đền Tròn Rotunda 2 Tầng Vòm Bạc 16 Sườn Đóng Kín (`CW_rotunda_body` + `CW_rotunda_silver_dome` `2-manifold`)
    rx_c, ry_c = ck.ROT_C
    R_rot = ck.ROT_DRUM_R
    z1_rot = zP + ck.ROT_LOWER_H
    z2_rot = z1_rot + 0.68
    Ru_rot = R_rot - 0.52
    z3_rot = z2_rot + ck.ROT_UPPER_H

    bm_rb = bmesh.new()
    ck.add_closed_lathe(bm_rb, Matrix.Translation((rx_c, ry_c, zP)), [(0.0, 0.0), (R_rot + 0.42, 0.0), (R_rot + 0.42, 0.48), (0.0, 0.48)], 48, mat_idx=0)
    ck.add_closed_lathe(bm_rb, Matrix.Translation((rx_c, ry_c, zP + 0.48)), [(0.0, 0.0), (R_rot, 0.0), (R_rot, ck.ROT_LOWER_H - 0.48), (0.0, ck.ROT_LOWER_H - 0.48)], 48, mat_idx=1)
    for k in range(10):
        ang = 2.0 * math.pi * k / 10.0
        ang_w = 2.0 * math.pi * (k + 0.5) / 10.0
        ck.add_disjoint_box(bm_rb, (rx_c + (R_rot + 0.14) * math.cos(ang), ry_c + (R_rot + 0.14) * math.sin(ang), zP + 0.5 * ck.ROT_LOWER_H + 0.2), (0.34, 0.48, ck.ROT_LOWER_H - 0.6), mat_idx=0, rot_xyz=(0.0, 0.0, ang))
        ck.add_arched_lattice_window_bm(bm_rb, ck.ROT_C, R_rot, ang_w, zP + 0.85, 1.45, 2.95, mat_frame=0, mat_dark=4, mat_gold=2)
    ck.add_annular_collar_bm(bm_rb, rx_c, ry_c, z1_rot - 0.10, z1_rot + 0.22, R_rot - 0.10, R_rot + 0.42, 48, mat_idx=3, smooth=True)
    ck.add_closed_lathe(bm_rb, Matrix.Translation((rx_c, ry_c, z2_rot)), [(0.0, 0.0), (Ru_rot, 0.0), (Ru_rot, ck.ROT_UPPER_H), (0.0, ck.ROT_UPPER_H)], 48, mat_idx=1)
    for k in range(14):
        ang_w = 2.0 * math.pi * (k + 0.5) / 14.0
        ck.add_arched_lattice_window_bm(bm_rb, ck.ROT_C, Ru_rot, ang_w, z2_rot + 0.35, 0.86, 1.38, mat_frame=0, mat_dark=4, mat_gold=2)
    ck.add_annular_collar_bm(bm_rb, rx_c, ry_c, z3_rot - 0.12, z3_rot + 0.14, Ru_rot - 0.10, Ru_rot + 0.34, 48, mat_idx=3, smooth=True)
    ck.finalize_bmesh_object(scene, mats_dict, bm_rb, ["silver_bright", "silver_facet_mid", "brass_gold", "blued_steel", "gunmetal"], "CW_rotunda_body", mon)

    # Vòm Bạc 16 Sườn Đóng Kín (`CW_rotunda_silver_dome` `2-manifold`, `Zero Blooming Petals`!)
    bm_rd = bmesh.new()
    z_rd0 = z3_rot + 0.52   # Chừa đúng khe cho `g_rotunda_dome_ring` ở z3_rot + 0.32 quay 0 chạm!
    H_rd = ck.ROT_DOME_R * 0.88
    prof_rd = [(0.0, 0.0)] + [(ck.ROT_DOME_R * math.cos(0.5 * math.pi * q / 14.0), H_rd * math.sin(0.5 * math.pi * q / 14.0)) for q in range(15)]
    ck.add_closed_lathe(bm_rd, Matrix.Translation((rx_c, ry_c, z_rd0)), prof_rd, 48, mat_idx=0, smooth=True)
    for kr in range(16):
        ak = 2.0 * math.pi * kr / 16.0
        for q in range(1, 13):
            a_el0 = 0.5 * math.pi * q / 14.0
            a_el1 = 0.5 * math.pi * (q + 1) / 14.0
            p0 = (rx_c + (ck.ROT_DOME_R + 0.06) * math.cos(a_el0) * math.cos(ak), ry_c + (ck.ROT_DOME_R + 0.06) * math.cos(a_el0) * math.sin(ak), z_rd0 + (H_rd + 0.06) * math.sin(a_el0))
            p1 = (rx_c + (ck.ROT_DOME_R + 0.06) * math.cos(a_el1) * math.cos(ak), ry_c + (ck.ROT_DOME_R + 0.06) * math.cos(a_el1) * math.sin(ak), z_rd0 + (H_rd + 0.06) * math.sin(a_el1))
            ck.add_disjoint_beam(bm_rd, p0, p1, 0.16, 0.14, mat_idx=1)
    # Chòi đèn đỉnh Rotunda
    z_lan = z_rd0 + H_rd - 0.08
    ck.add_closed_lathe(bm_rd, Matrix.Translation((rx_c, ry_c, z_lan)), [(0.0, 0.0), (0.95, 0.0), (0.95, 1.35), (0.52, 1.85), (0.0, 1.95)], 16, mat_idx=1, smooth=True)
    ck.finalize_bmesh_object(scene, mats_dict, bm_rd, ["silver_bright", "brass_gold"], "CW_rotunda_silver_dome", mon)

    rot_finial = ck.build_horological_finial_auger(
        scene, mats_dict,
        name="CW_rotunda_finial_auger",
        parent=root,
        location=(rx_c, ry_c, z_lan + 2.00),
        length_m=1.45,
        r_core=0.14,
        r_flute=0.11,
        n_turns=2.5,
    )
    return sunburst_rotor, rot_finial


# ==============================================================================
# 6. CẦU THANG THANH RĂNG ĐỒNG VÀNG, LAN CAN, 2 TƯỢNG VÀNG & CỔ THỤ HOA TÍM DÂY BẠC `360°`
# ==============================================================================

def _escalator_s_eval(sp: dict, s: float) -> tuple[float, float, float]:
    """Quỹ đạo cổ ngỗng chữ S `C¹` mượt hai đầu (đoạn vào/ra ngang êm tại tấm lược dưới & tấm lược trên như thang cuốn cơ khí thật!)."""
    s_c = max(0.0, min(1.0, float(s)))
    a = 0.075
    m = 1.0 / (1.0 - a)
    if s_c < a:
        fz = 0.5 * m * (s_c * s_c / a)
    elif s_c <= 1.0 - a:
        fz = m * (s_c - 0.5 * a)
    else:
        u = 1.0 - s_c
        fz = 1.0 - 0.5 * m * (u * u / a)
    return (
        float(sp["x"]),
        float(sp["y0"]) + (float(sp["y1"]) - float(sp["y0"])) * s_c,
        float(sp["z0"]) + (float(sp["z1"]) - float(sp["z0"])) * fz,
    )


def _build_shared_escalator_step_mesh(mats_dict: dict[str, bpy.types.Material], step_w: float = 2.98) -> bpy.types.Mesh:
    """1 mesh bậc thang cuốn đồng khía rãnh + cổ bậc thép sẫm (`2-manifold`) dùng chung cho toàn bộ 54 bậc thang cuốn chuyển động!"""
    bm_st = bmesh.new()
    ck.add_disjoint_box(bm_st, (0.0, 0.0, -0.055), (step_w, 0.56, 0.11), mat_idx=0)
    for gx_rib in np.linspace(-step_w * 0.44, step_w * 0.44, 7):
        ck.add_disjoint_box(bm_st, (float(gx_rib), 0.0, 0.012), (0.08, 0.52, 0.026), mat_idx=1)
    ck.add_disjoint_box(bm_st, (0.0, -0.24, -0.24), (step_w - 0.04, 0.08, 0.32), mat_idx=2)
    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces[:])
    uv_s = bm_st.loops.layers.uv.verify()
    for f in bm_st.faces:
        for lp in f.loops:
            lp[uv_s].uv = (lp.vert.co.x * 0.7, lp.vert.co.y * 0.7)
    me = bpy.data.meshes.new("CW_samos_escalator_step_mesh")
    bm_st.to_mesh(me)
    bm_st.free()
    me.materials.append(mats_dict["brass_gold"])
    me.materials.append(mats_dict["brass_warm"])
    me.materials.append(mats_dict["gunmetal"])
    return me


def _build_horological_s_escalator_y(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    step_mesh: bpy.types.Mesh,
    name: str,
    step_prefix: str,
    root: bpy.types.Object,
    parent: bpy.types.Object,
    sp: dict,
    n_steps: int,
    has_right_drive_rack: bool = False,
) -> tuple[bpy.types.Object, dict]:
    """Thang cuốn cơ khí cổ ngỗng chữ S (#1 & #2):
    - Hộp bụng thép sẫm kín giấu nhánh bậc hồi + thanh răng đồng vàng dưới bụng ăn khớp hộp số (#3);
    - Hai thành má thép bạc phay uốn cong chữ S, rãnh xích thép tối âm hông, băng tay vịn cuốn thép xanh trên gờ đồng vàng & 2 tang trống tròn đầu thang;
    - Tấm lược đồng vàng phẳng ngang ở 2 đầu đón/trả không vướng lan can + dàn bậc thang cuốn đồng trượt liên tục!"""
    x, y0, z0, y1, z1, w = sp["x"], sp["y0"], sp["z0"], sp["y1"], sp["z1"], sp["w"]
    cheek_w = 0.54
    bm = bmesh.new()
    n_seg_c = 22
    track_pts = [_escalator_s_eval(sp, k / float(n_seg_c)) for k in range(n_seg_c + 1)]

    # 1. Hộp bụng máng thang cuốn kín (`x` lệch nhẹ sang trái 0.14 m ở thang phải để chừa rãnh thoáng 100% cho dàn 7 bánh răng x=14.20..14.84!)
    x_belly = x - (0.14 if has_right_drive_rack else 0.0)
    w_belly = (w - 0.28) if has_right_drive_rack else (w - 0.08)
    for (_, ya, za), (_, yb, zb) in zip(track_pts, track_pts[1:]):
        ck.add_disjoint_beam(bm, (x_belly, ya, za - 0.48), (x_belly, yb, zb - 0.48), w_belly, 0.56, mat_idx=2)

    # Thanh răng đồng vàng dẫn động dưới bụng thang cuốn phải (`x = 13.88`, nằm sát cạnh trái dàn bánh răng x=14.20 -> nhìn ăn khớp khít 100% mà 0 chạm BVH!)
    if has_right_drive_rack:
        dy_s, dz_s = y1 - y0, z1 - z0
        L_s = math.hypot(dy_s, dz_s)
        uy_s, uz_s = dy_s / L_s, dz_s / L_s
        p_rk0 = (13.88, y0 + 1.40 * uy_s + 0.62 * uz_s, z0 + 1.40 * uz_s - 0.62 * uy_s)
        p_rk1 = (13.88, y0 + (L_s - 1.40) * uy_s + 0.62 * uz_s, z0 + (L_s - 1.40) * uz_s - 0.62 * uy_s)
        ck.add_disjoint_beam(bm, p_rk0, p_rk1, 0.34, 0.28, mat_idx=0)
        n_rack_teeth = 36
        th_rk = math.atan2(dz_s, dy_s)
        for kt in range(n_rack_teeth):
            ut = (kt + 0.5) / float(n_rack_teeth)
            ty = p_rk0[1] + (p_rk1[1] - p_rk0[1]) * ut + 0.18 * uz_s
            tz = p_rk0[2] + (p_rk1[2] - p_rk0[2]) * ut - 0.18 * uy_s
            ck.add_disjoint_box(bm, (13.88, ty, tz), (0.32, 0.20, 0.18), mat_idx=0, rot_xyz=(th_rk, 0.0, 0.0))

    # 2. Tấm lược đồng vàng (`comb plates`) đón & trả khách phẳng ngang ở 2 đầu thang cuốn
    ck.add_disjoint_box(bm, (x, y0 - 0.22, z0 - 0.08), (w + 0.08, 0.68, 0.18), mat_idx=0)
    ck.add_disjoint_box(bm, (x, y1 + 0.22, z1 - 0.08), (w + 0.08, 0.68, 0.18), mat_idx=0)

    # 3. Hai thành má thang cuốn uốn cong chữ S + rãnh xích âm thép tối + viền đồng vàng + băng tay vịn cuốn `blued_steel` + tang trống tròn 2 đầu!
    for sgn in (-1.0, 1.0):
        xc = x + sgn * (w * 0.5 + cheek_w * 0.5)
        for (_, ya, za), (_, yb, zb) in zip(track_pts, track_pts[1:]):
            # Thân má bạc phay uốn theo đường cong S
            ck.add_disjoint_beam(bm, (xc, ya, za + 0.30), (xc, yb, zb + 0.30), cheek_w, 0.88, mat_idx=1)
            # Rãnh xích cơ khí thép tối + nẹp thanh đồng chạy giữa hông ngoài
            ck.add_disjoint_beam(bm, (xc + sgn * (cheek_w * 0.47), ya, za + 0.32), (xc + sgn * (cheek_w * 0.47), yb, zb + 0.32), 0.08, 0.42, mat_idx=2)
            ck.add_disjoint_beam(bm, (xc + sgn * (cheek_w * 0.49), ya, za + 0.32), (xc + sgn * (cheek_w * 0.49), yb, zb + 0.32), 0.05, 0.14, mat_idx=0)
            # Đế gờ đồng vàng & băng tay vịn cuốn màu đồng cổ/thép tôi xanh
            ck.add_disjoint_beam(bm, (xc, ya, za + 0.78), (xc, yb, zb + 0.78), cheek_w + 0.08, 0.12, mat_idx=0)
            ck.add_disjoint_beam(bm, (xc, ya, za + 0.88), (xc, yb, zb + 0.88), cheek_w + 0.12, 0.11, mat_idx=3)

        # Hai đầu tang trống tròn (bullnose escalator terminals) bọc ổ xích ở chân & đỉnh thang cuốn
        for y_end, z_end, sgn_y in ((y0 - 0.18, z0 + 0.42, -1.0), (y1 + 0.18, z1 + 0.42, +1.0)):
            M_bn = Matrix.Translation((xc, y_end, z_end)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
            ck.add_closed_lathe(
                bm, M_bn,
                [(0.0, -cheek_w * 0.54), (0.50, -cheek_w * 0.54), (0.50, cheek_w * 0.54), (0.0, cheek_w * 0.54)],
                20, mat_idx=1, smooth=True,
            )
            ck.add_closed_lathe(
                bm, M_bn,
                [(0.0, -cheek_w * 0.58), (0.54, -cheek_w * 0.58), (0.54, -cheek_w * 0.44), (0.0, -cheek_w * 0.44)],
                20, mat_idx=0, smooth=True,
            )
            ck.add_closed_lathe(
                bm, M_bn,
                [(0.0, cheek_w * 0.44), (0.54, cheek_w * 0.44), (0.54, cheek_w * 0.58), (0.0, cheek_w * 0.58)],
                20, mat_idx=0, smooth=True,
            )
            ck.add_closed_lathe(
                bm, M_bn,
                [(0.0, -cheek_w * 0.63), (0.24, -cheek_w * 0.63), (0.24, cheek_w * 0.63), (0.0, cheek_w * 0.63)],
                16, mat_idx=3, smooth=True,
            )

    casing_ob = ck.finalize_bmesh_object(scene, mats_dict, bm, ["brass_gold", "silver_facet_mid", "gunmetal", "blued_steel"], name, parent)

    step_objs: list[bpy.types.Object] = []
    for k in range(n_steps):
        sob = bpy.data.objects.new(f"CW_esc_step_{step_prefix}_{k}", step_mesh)
        sob.rotation_mode = "QUATERNION"
        sob.rotation_quaternion = Matrix.Identity(4).to_quaternion()
        sob.parent = root
        scene.collection.objects.link(sob)
        step_objs.append(sob)

    rig_entry = {
        "name": name,
        "eval_fn": lambda s_val, _sp=dict(sp): _escalator_s_eval(_sp, s_val),
        "steps": step_objs,
        "cycles_per_idle": 1,
        "direction": +1 if has_right_drive_rack else -1,
    }
    return casing_ob, rig_entry


def _build_golden_rack_stair_x_down(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    sp: dict,
) -> bpy.types.Object:
    y, x0, z0, x1, z1, w = sp["y"], sp["x0"], sp["z0"], sp["x1"], sp["z1"], sp["w"]
    n_steps = max(5, int(round((z0 - z1) / 0.28)))
    rise = (z0 - z1) / float(n_steps)
    run = (x1 - x0) / float(n_steps)
    bm = bmesh.new()
    ck.add_disjoint_beam(bm, (x0, y, z0 - 0.38), (x1, y, z1 - 0.38), w * 0.92, 0.55, mat_idx=2)
    for i in range(n_steps):
        xc = x0 + (i + 0.5) * run
        zt = z0 - i * rise
        ck.add_disjoint_box(bm, (xc, y, zt - 0.055), (run * 0.96, w, 0.11), mat_idx=0)
        ck.add_disjoint_box(bm, (xc - 0.04 * run, y, zt - 0.19), (run * 0.88, w * 0.98, 0.19), mat_idx=2)
    for sgn in (-1.0, 1.0):
        yc = y + sgn * (w * 0.5 + 0.26)
        ck.add_disjoint_beam(bm, (x0, yc, z0 + 0.26), (x1, yc, z1 + 0.26), 0.52, 1.05, mat_idx=1)
        ck.add_disjoint_beam(bm, (x0, yc, z0 + 0.82), (x1, yc, z1 + 0.82), 0.60, 0.14, mat_idx=0)
    return ck.finalize_bmesh_object(scene, mats_dict, bm, ["brass_gold", "silver_facet_mid", "gunmetal"], name, parent)


def _add_brazier_bm(bm: bmesh.types.BMesh, x: float, y: float, z: float, scale: float = 1.0) -> None:
    M = Matrix.Translation((x, y, z))
    ck.add_closed_lathe(
        bm, M,
        [(0.0, 0.0), (0.34 * scale, 0.0), (0.46 * scale, 0.20 * scale), (0.76 * scale, 0.58 * scale), (0.68 * scale, 0.65 * scale), (0.0, 0.52 * scale)],
        14, mat_idx=1, smooth=True,
    )
    ck.add_closed_lathe(
        bm, Matrix.Translation((x, y, z + 0.55 * scale)),
        [(0.0, 0.0), (0.58 * scale, 0.08 * scale), (0.42 * scale, 0.72 * scale), (0.18 * scale, 1.35 * scale), (0.0, 1.75 * scale)],
        12, mat_idx=2, smooth=True,
    )


def _recolor_samos_sacred_tree_material(src_ob: bpy.types.Object) -> bpy.types.Material:
    """Biến đổi texture gốc của `e5r_tree.glb` sang chuẩn Cơ Khí Samos:
    - Thân & rễ xám/trắng -> Dây bạc phay xước & đồng vàng (`metallic = 0,78`, `roughness = 0,28`)
    - Vòm lá xanh-vàng -> Hoa tím hoàng gia đính cụm nhụy đồng vàng kim hoàn (`metallic = 0,42`, xuyên sáng nhẹ `emit = 0,14`)!"""
    orig_mat = src_ob.data.materials[0] if src_ob.data.materials else None
    src_img = None
    if orig_mat and orig_mat.use_nodes:
        for nd in orig_mat.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image is not None:
                src_img = nd.image
                break
    if src_img is None:
        return ck._build_seamless_brushed_metal("CW_samos_tree_horological", (0.30, 0.14, 0.48), (0.62, 0.35, 0.85), metallic=0.55, rough_base=0.35, emit_boost=0.14)

    w, h = src_img.size
    px = np.empty(w * h * 4, np.float32)
    src_img.pixels.foreach_get(px)
    rgb = px.reshape(h, w, 4)[..., :3].copy()

    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    sat = (max_c - min_c) / (max_c + 1e-5)

    # Nhận diện 3 vùng: (1) Hoa tím sẵn có (b > g), (2) Tán lá xanh-vàng (sat > 0.20 & g >= b), (3) Thân/rễ bạc (sat thấp)
    is_foliage_green = (sat > 0.20) & (g >= b * 0.96)
    is_purple = (sat > 0.22) & (b > g * 1.04)
    is_trunk = ~(is_foliage_green | is_purple)

    out_col = rgb.copy()
    # Vùng lá xanh-vàng: 88% chuyển sang tím violet hoàng gia đậm sâu, chỉ 12% đỉnh sáng nhất điểm nhụy đồng vàng tinh xảo như c3!
    gold_spark = is_foliage_green & (lum > 0.62) & ((r + g) > 1.28)
    violet_leaf = is_foliage_green & (~gold_spark)
    out_col[violet_leaf, 0] = np.clip(0.18 + 0.36 * lum[violet_leaf], 0.06, 0.58)
    out_col[violet_leaf, 1] = np.clip(0.05 + 0.17 * lum[violet_leaf], 0.02, 0.28)
    out_col[violet_leaf, 2] = np.clip(0.38 + 0.68 * lum[violet_leaf], 0.15, 0.94)

    out_col[gold_spark, 0] = np.clip(0.78 + 0.20 * lum[gold_spark], 0.68, 0.98)
    out_col[gold_spark, 1] = np.clip(0.56 + 0.20 * lum[gold_spark], 0.45, 0.80)
    out_col[gold_spark, 2] = np.clip(0.18 + 0.10 * lum[gold_spark], 0.12, 0.32)

    out_col[is_purple, 0] = np.clip(r[is_purple] * 0.86 + 0.04, 0.06, 0.68)
    out_col[is_purple, 1] = np.clip(g[is_purple] * 0.62, 0.02, 0.34)
    out_col[is_purple, 2] = np.clip(b[is_purple] * 1.18 + 0.08, 0.18, 0.96)

    out_col[is_trunk, 0] = np.clip(0.38 + 0.54 * lum[is_trunk], 0.20, 0.90)
    out_col[is_trunk, 1] = np.clip(0.37 + 0.52 * lum[is_trunk], 0.19, 0.88)
    out_col[is_trunk, 2] = np.clip(0.39 + 0.53 * lum[is_trunk], 0.22, 0.90)

    # Khảm đậm rõ các đường vân rãnh tím amethyst phát sáng dọc khe vỏ xoắn của thân bạc (#4: thân cây có đường vân tím tự nhiên chạy suốt thân & cành lớn như bản gốc!)
    blur_lum = 0.125 * (
        np.roll(lum, 2, axis=0) + np.roll(lum, -2, axis=0) + np.roll(lum, 2, axis=1) + np.roll(lum, -2, axis=1)
        + np.roll(lum, 5, axis=0) + np.roll(lum, -5, axis=0) + np.roll(lum, 5, axis=1) + np.roll(lum, -5, axis=1)
    )
    bark_crevice = is_trunk & ((blur_lum - lum) > 0.016) & (lum < 0.68)
    crev_t = np.clip((blur_lum - lum - 0.012) / 0.045, 0.0, 1.0)
    v_r = np.clip(0.46 + 0.28 * lum, 0.32, 0.78)
    v_g = np.clip(0.06 + 0.10 * lum, 0.03, 0.20)
    v_b = np.clip(0.82 + 0.18 * lum, 0.66, 1.00)
    out_col[bark_crevice, 0] = out_col[bark_crevice, 0] * (1.0 - 0.88 * crev_t[bark_crevice]) + v_r[bark_crevice] * (0.88 * crev_t[bark_crevice])
    out_col[bark_crevice, 1] = out_col[bark_crevice, 1] * (1.0 - 0.88 * crev_t[bark_crevice]) + v_g[bark_crevice] * (0.88 * crev_t[bark_crevice])
    out_col[bark_crevice, 2] = out_col[bark_crevice, 2] * (1.0 - 0.88 * crev_t[bark_crevice]) + v_b[bark_crevice] * (0.88 * crev_t[bark_crevice])

    met = np.where(bark_crevice, 0.45, np.where(is_trunk, 0.78, np.where(gold_spark, 0.80, 0.36))).astype(np.float32)
    rough = np.where(bark_crevice, 0.26, np.where(is_trunk, 0.29, np.where(gold_spark, 0.26, 0.44))).astype(np.float32)
    ao = np.clip(0.84 + 0.16 * lum, 0.78, 1.0).astype(np.float32)
    orm = np.stack([ao, rough, met], axis=-1).astype(np.float32)

    gx = (np.roll(lum, -1, axis=1) - np.roll(lum, 1, axis=1)) * 0.75
    gy = (np.roll(lum, -1, axis=0) - np.roll(lum, 1, axis=0)) * 0.75
    nor = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)

    nm = "CW_samos_tree_horological"
    ci = kit.save_np_img(out_col.astype(np.float32), kit.BAKED_DIR / f"{nm}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{nm}_orm.jpg", is_data=True)
    ni = kit.save_np_img((0.5 + 0.5 * nor).astype(np.float32), kit.BAKED_DIR / f"{nm}_nor.jpg", is_data=True)
    emit_arr = np.where(bark_crevice[..., None], out_col * 0.95, out_col * 0.48).astype(np.float32)
    ei = kit.save_np_img(emit_arr, kit.BAKED_DIR / f"{nm}_emit.jpg")
    return kit.make_principled_gltf_material(nm, ci, oi, ni, normal_strength=0.45, emit_img=ei, emit_strength=0.22)


def _build_central_golden_stair_y(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    sp: dict,
    cheek_w: float = 0.66,
) -> bpy.types.Object:
    x, y0, z0, y1, z1, w = sp["x"], sp["y0"], sp["z0"], sp["y1"], sp["z1"], sp["w"]
    n_steps = max(6, int(round((z1 - z0) / 0.28)))
    rise = (z1 - z0) / float(n_steps)
    run = (y1 - y0) / float(n_steps)
    bm = bmesh.new()
    ck.add_disjoint_beam(bm, (x, y0, z0 - 0.42), (x, y1, z1 - 0.42), w * 0.94, 0.58, mat_idx=2)
    for i in range(n_steps):
        yc = y0 + (i + 0.5) * run
        zt = z0 + (i + 1) * rise
        ck.add_disjoint_box(bm, (x, yc, zt - 0.055), (w, run * 0.96, 0.11), mat_idx=0)
        ck.add_disjoint_box(bm, (x, yc + 0.04 * run, zt - 0.20), (w * 0.98, run * 0.88, 0.20), mat_idx=2)
    for sgn in (-1.0, 1.0):
        xc = x + sgn * (w * 0.5 + cheek_w * 0.5)
        ck.add_disjoint_beam(bm, (xc, y0, z0 + 0.25), (xc, y1, z1 + 0.25), cheek_w, 1.12, mat_idx=1)
        ck.add_disjoint_beam(bm, (xc, y0, z0 + 0.84), (xc, y1, z1 + 0.84), cheek_w + 0.10, 0.15, mat_idx=0)
        ck.add_disjoint_box(bm, (xc, y0 - 0.24, z0 + 0.42), (cheek_w + 0.14, 0.48, 0.92), mat_idx=1)
        ck.add_disjoint_box(bm, (xc, y1 + 0.28, z1 + 0.42), (cheek_w + 0.16, 0.56, 0.92), mat_idx=1)
    return ck.finalize_bmesh_object(scene, mats_dict, bm, ["brass_gold", "silver_facet_mid", "gunmetal"], name, parent)


def build_stairs_terraces_statues_and_sacred_tree(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    sculpt_cache: dict[str, bpy.types.Object],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    cut_mouths: list[tuple[float, float, float, float, float]],
    spec: dict,
) -> tuple[dict, list[dict]]:
    """Dựng 2 Thang Cuốn Cơ Khí cổ ngỗng chữ S chuyển động (`CW_stair_right` lên Cây Thần mở thoáng miệng trên + `CW_stair_left`),
    thang đại sảnh giữa, hộp khung gá 7 bánh răng truyền động thang cuốn (#3), chậu đồng đúc nổi 3D Greek-Key & Cổ thụ thân bạc vân tím (#4)."""

    # 1. Thang Đại Sảnh Giữa + 2 Thang Cuốn Cơ Khí Cổ Ngỗng Chữ S (`28 + 26 = 54` bậc trượt mượt!) + Thang Hông Điện
    _build_central_golden_stair_y(scene, mats_dict, "CW_stair_central", mon, ck.STAIR_CENTRAL, cheek_w=0.66)
    esc_step_mesh = _build_shared_escalator_step_mesh(mats_dict, step_w=ck.STAIR_RIGHT["w"] - 0.18)
    _, rig_left = _build_horological_s_escalator_y(
        scene, mats_dict, esc_step_mesh, "CW_stair_left", "left", root, mon, ck.STAIR_LEFT, n_steps=26, has_right_drive_rack=False
    )
    _, rig_right = _build_horological_s_escalator_y(
        scene, mats_dict, esc_step_mesh, "CW_stair_right", "right", root, mon, ck.STAIR_RIGHT, n_steps=28, has_right_drive_rack=True
    )
    _build_golden_rack_stair_x_down(scene, mats_dict, "CW_stair_tree_side", mon, ck.STAIR_TREE_SIDE)
    escalator_rig = [rig_right, rig_left]

    # Khung hộp số chữ A & gối ổ bi đồng đỡ dàn 7 bánh răng truyền động Thang Cuốn Phải (#3: ôm hai bên hông dàn bánh răng x=14.20..14.84 với khe an toàn 13 cm -> 0 chạm BVH!)
    bm_arb = bmesh.new()
    rs_gears = [g for g in spec["gears"] if g["id"].startswith("g_rstair_")]
    x_in_plate = 13.86
    x_out_plate = 15.18
    # Dầm má hộp số thép sẫm chạy song song bụng thang cuốn kết nối trực tiếp toàn bộ 7 bánh răng vào gầm thang cuốn!
    g0_c = rs_gears[0]["center_m"]
    g6_c = rs_gears[-1]["center_m"]
    ck.add_disjoint_beam(bm_arb, (x_in_plate, g0_c[1] - 0.6, g0_c[2] - 0.3), (x_in_plate, g6_c[1] + 0.6, g6_c[2] + 0.3), 0.20, 0.56, mat_idx=1)
    ck.add_disjoint_beam(bm_arb, (x_out_plate, g0_c[1] - 0.6, g0_c[2] - 0.3), (x_out_plate, g6_c[1] + 0.6, g6_c[2] + 0.3), 0.18, 0.44, mat_idx=1)
    for idx_rg, g in enumerate(rs_gears):
        gx, gy, gz = g["center_m"]
        thk_m = float(g["thickness_mm"]) * MM
        x_g_lo = gx - 0.5 * thk_m   # 14.20
        x_g_hi = gx + 0.5 * thk_m   # 14.84
        # Trục ổ đỡ mặt trong nối vào bụng thang cuốn & gối ổ bi đồng mặt ngoài (chừa > 7 cm ngoài bầu hub ±0.68*t -> 0 BVH overlap!)
        ck.add_disjoint_beam(bm_arb, (ck.STAIR_RIGHT["x"] + 0.55, gy, gz), (x_g_lo - 0.20, gy, gz), 0.34, 0.34, mat_idx=0)
        ck.add_closed_lathe(
            bm_arb, Matrix.Translation((x_g_hi + 0.20, gy, gz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
            [(0.0, 0.0), (0.36, 0.0), (0.36, 0.18), (0.22, 0.28), (0.0, 0.28)],
            16, mat_idx=2, smooth=True,
        )
        # Thanh giằng tam giác hộp số nối trực tiếp bánh trung gian hàng dưới vào 2 bánh kéo thanh răng hàng trên (gọn sắc dưới bụng thang cuốn, 0 cọc hàng rào chắn khoang máy!)
        if idx_rg < len(rs_gears) - 1:
            gnx, gny, gnz = rs_gears[idx_rg + 1]["center_m"]
            ck.add_disjoint_beam(bm_arb, (x_out_plate + 0.03, gy, gz), (x_out_plate + 0.03, gny, gnz), 0.16, 0.28, mat_idx=1)
            ck.add_disjoint_beam(bm_arb, (x_in_plate - 0.02, gy, gz), (x_in_plate - 0.02, gny, gnz), 0.16, 0.28, mat_idx=1)
    ck.finalize_bmesh_object(scene, mats_dict, bm_arb, ["aged_bronze", "gunmetal", "brass_gold"], "CW_rstair_gear_arbors", mon)

    # 2. Thềm Ban Công Đối Xứng Trước Đại Điện (`CW_terrace_balcony`) & Hành Lang Phẳng Hông Trái (`CW_left_gallery`)
    bm_tb = bmesh.new()
    tx0, ty0, tx1, ty1 = ck.TERRACE_RECT
    ck.add_disjoint_prism(bm_tb, [(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)], ck.Z_TERRACE - 0.95, ck.Z_TERRACE, mat_side=0, mat_top=0, mat_bot=2)
    ck.add_disjoint_box(bm_tb, (0.5 * (tx0 + tx1), ty0 - 0.08, ck.Z_TERRACE - 0.46), (tx1 - tx0 + 0.16, 0.16, 0.72), mat_idx=3)
    for xc in np.linspace(tx0 + 1.1, tx1 - 1.1, 8):
        ck.add_disjoint_box(bm_tb, (float(xc), ty0 + 0.20, ck.Z_TERRACE - 1.22), (0.36, 0.45, 0.54), mat_idx=1)
    # Hai bệ tượng đối xứng trên thềm ban công
    for snm in ("S1", "S2"):
        sx, sy = ck.STATUE_POS[snm]
        ck.add_disjoint_box(bm_tb, (sx, sy, ck.Z_TERRACE + 0.65), (1.75, 1.75, 1.30), mat_idx=0)
        ck.add_disjoint_box(bm_tb, (sx, sy, ck.Z_TERRACE + 1.35), (1.96, 1.96, 0.12), mat_idx=1)
    ck.finalize_bmesh_object(scene, mats_dict, bm_tb, ["silver_bright", "brass_gold", "gunmetal", "meander_gold"], "CW_terrace_balcony", mon)

    bm_lg = bmesh.new()
    lx0, ly0, lx1, ly1 = ck.LEFT_GALLERY
    ck.add_disjoint_prism(bm_lg, [(lx0, ly0), (lx1 + 0.05, ly0), (lx1 + 0.05, ly1), (lx0, ly1)], ck.Z_TEMPLE - 1.25, ck.Z_TEMPLE, mat_side=0, mat_top=0, mat_bot=1)
    fg0 = ck.STAIR_LEFT["x"] + ck.STAIR_LEFT["w"] * 0.5 + 0.76
    ck.add_disjoint_prism(bm_lg, [(fg0, ck.PODIUM[1]), (lx1 + 0.05, ck.PODIUM[1]), (lx1 + 0.05, ly0 + 0.1), (fg0, ly0 + 0.1)], ck.Z_TEMPLE - 1.10, ck.Z_TEMPLE, mat_side=0, mat_top=0, mat_bot=1)
    ck.finalize_bmesh_object(scene, mats_dict, bm_lg, ["silver_bright", "gunmetal"], "CW_left_gallery", mon)

    # 2 Tượng Thần Vàng Vô Danh Đối Xứng (`CW_statue_S1` nữ thần & `CW_statue_S2` thần nam — ĐỒNG BỘ 1:1 BẢN THẬT: XÓA tượng `CW_statue_pronaos` trong tiền sảnh Đại Điện theo lệnh trực tiếp của anh!)
    load_trellis_gold_statue(scene, mats_dict, sculpt_cache, "e5r_goddess", "CW_statue_S1", mon, ck.STATUE_POS["S1"][0], ck.STATUE_POS["S1"][1], ck.Z_TERRACE + 1.42, 4.80, math.radians(33.5), center_base=True)
    load_trellis_gold_statue(scene, mats_dict, sculpt_cache, "e5r_statue", "CW_statue_S2", mon, ck.STATUE_POS["S2"][0], ck.STATUE_POS["S2"][1], ck.Z_TERRACE + 1.42, 4.80, math.radians(34.0), center_base=True)

    # Lư lửa đồng cổ đặt trên bệ tay vịn hai bên (BỎ 2 cột cao chắn đầu thang phải #1 để mở thông thoáng 100% lối bước ra Sân Cây Thần!)
    bm_gc = bmesh.new()
    for sgn in (-1.0, 1.0):
        bx_f = ck.STAIR_CENTRAL["x"] + sgn * (ck.STAIR_CENTRAL["w"] * 0.5 + 0.34)
        _add_brazier_bm(bm_gc, bx_f, ck.STAIR_CENTRAL["y0"] + 0.25, ck.Z_TERRACE + 0.92, scale=0.88)
    for sp_b in (ck.STAIR_RIGHT, ck.STAIR_LEFT):
        for t_fr in (0.02, 0.50, 0.98):
            _, yb, zb_s = _escalator_s_eval(sp_b, t_fr)
            for sgn in (-1.0, 1.0):
                xb = sp_b["x"] + sgn * (sp_b["w"] * 0.5 + 0.27)
                ck.add_disjoint_box(bm_gc, (xb, yb, zb_s + 0.98), (0.44, 0.44, 0.16), mat_idx=0)
                _add_brazier_bm(bm_gc, xb, yb, zb_s + 1.05, scale=0.54)
    ck.finalize_bmesh_object(scene, mats_dict, bm_gc, ["brass_gold", "aged_bronze", "flame"], "CW_gate_columns", mon)

    # 3. Sân Tròn Cổ Thụ & Chậu Khối Đồng Đúc Nổi 3D Hoa Văn Chìa Khóa Hy Lạp 2 Tầng (#4: `CW_tree_meander_drum` `2-manifold` bằng đồng cổ đúc nổi hoa văn 3D thật, 0 mặt đĩa đen phẳng!)
    tcx, tcy = ck.TREE_C
    zT = ck.Z_TREE
    bm_td = bmesh.new()
    meander_faces = 0

    # Sàn Sân Tròn Cổ Thụ + vành diềm đồng đúc nổi 36 ô hoa văn Greek-Key quanh mép sân
    ck.add_closed_lathe(bm_td, Matrix.Translation((tcx, tcy, zT - 0.90)), [(0.0, 0.0), (ck.TREE_R, 0.0), (ck.TREE_R, 0.90), (0.0, 0.90)], 64, mat_idx=0, smooth=False)
    ck.add_annular_collar_bm(bm_td, tcx, tcy, zT - 0.84, zT - 0.06, ck.TREE_R - 0.08, ck.TREE_R + 0.08, 64, mat_idx=1, smooth=False)
    meander_faces += ck.add_curved_3d_greek_key_band_bm(bm_td, (tcx, tcy), ck.TREE_R + 0.07, 0.11, zT - 0.78, zT - 0.12, n_units=36, mat_idx=2)

    ck.add_disjoint_prism(bm_td, [(ck.LANDING_R[0], ck.LANDING_R[1]), (ck.LANDING_R[2], ck.LANDING_R[1]), (ck.LANDING_R[2], ck.LANDING_R[3]), (ck.LANDING_R[0], ck.LANDING_R[3])], zT - 0.88, zT, mat_side=0, mat_top=0, mat_bot=4)
    ck.add_disjoint_prism(bm_td, [(ck.APRON_R[0], ck.APRON_R[1]), (ck.APRON_R[2], ck.APRON_R[1]), (ck.APRON_R[2], ck.APRON_R[3]), (ck.APRON_R[0], ck.APRON_R[3])], zT - 0.88, zT, mat_side=0, mat_top=0, mat_bot=4)

    # Khối Chậu Đồng Cổ (`aged_bronze` + `brass_warm` + `brass_gold`) 2 tầng chạm khắc nổi 3D Greek-Key (tầng 1 r=3.82 m, tầng 2 r=3.42 m, cao tới zT + 3.36 m)
    r_dr1 = ck.TREE_DRUM_R          # 3.82 m
    r_dr2 = ck.TREE_DRUM_R - 0.38   # 3.44 m
    drum_top_h = 3.36
    # Đế ổ bi đồng cổ dưới vành bánh răng hành tinh g_tree_drum_ring (ở zT + 0.28 m)
    ck.add_closed_lathe(bm_td, Matrix.Translation((tcx, tcy, zT)), [(0.0, 0.0), (3.40, 0.0), (3.40, 0.56), (0.0, 0.56)], 36, mat_idx=1, smooth=True)
    # Thân chậu đồng đúc 2 tầng giật cấp có phào cổ đồng ấm (mat_idx=1 aged_bronze làm nền chìm sâu tôn nổi hoa văn đồng vàng 3D!)
    ck.add_closed_lathe(
        bm_td, Matrix.Translation((tcx, tcy, zT + 0.54)),
        [
            (0.0, 0.0),
            (r_dr1 + 0.14, 0.0),
            (r_dr1 + 0.14, 0.16),
            (r_dr1, 0.22),
            (r_dr1, 1.24),
            (r_dr1 + 0.14, 1.30),
            (r_dr1 + 0.14, 1.44),
            (r_dr2, 1.52),
            (r_dr2, drum_top_h - 0.72),
            (r_dr2 + 0.16, drum_top_h - 0.66),
            (r_dr2 + 0.18, drum_top_h - 0.54),
            (0.0, drum_top_h - 0.54),
        ],
        48, mat_idx=1, smooth=False,
    )
    # Gờ phào chỉ đồng vàng ấm ôm chân, eo & miệng chậu đồng
    for z_m0, z_m1, r_m in (
        (zT + 0.54, zT + 0.70, r_dr1 + 0.16),
        (zT + 1.80, zT + 1.96, r_dr1 + 0.16),
        (zT + drum_top_h - 0.18, zT + drum_top_h + 0.04, r_dr2 + 0.20),
    ):
        ck.add_annular_collar_bm(bm_td, tcx, tcy, z_m0, z_m1, r_m - 0.32, r_m, 48, mat_idx=2, smooth=False)

    # Đúc nổi 3D hoa văn Chìa Khóa Hy Lạp (`Greek-Key Meander`) 16 ô ở cả Tầng 1 và Tầng 2!
    meander_faces += ck.add_curved_3d_greek_key_band_bm(bm_td, (tcx, tcy), r_dr1 - 0.01, 0.14, zT + 0.76, zT + 1.76, n_units=16, mat_idx=3)
    meander_faces += ck.add_curved_3d_greek_key_band_bm(bm_td, (tcx, tcy), r_dr2 - 0.01, 0.13, zT + 2.02, zT + drum_top_h - 0.22, n_units=16, mat_idx=3)

    # 8 Trụ bổ trụ (pilaster consoles) đồng đúc chạm gờ bậc ôm 8 góc chậu đồng như Concept!
    for k8 in range(8):
        a8 = math.radians(22.5 + 45.0 * k8)
        ca8, sa8 = math.cos(a8), math.sin(a8)
        ck.add_disjoint_box(
            bm_td,
            (tcx + (r_dr1 + 0.12) * ca8, tcy + (r_dr1 + 0.12) * sa8, zT + 1.25),
            (0.42, 0.56, 1.38), mat_idx=2, rot_xyz=(0.0, 0.0, a8),
        )
        ck.add_disjoint_box(
            bm_td,
            (tcx + (r_dr1 + 0.20) * ca8, tcy + (r_dr1 + 0.20) * sa8, zT + 1.25),
            (0.30, 0.38, 0.96), mat_idx=3, rot_xyz=(0.0, 0.0, a8),
        )
        ck.add_disjoint_box(
            bm_td,
            (tcx + (r_dr2 + 0.10) * ca8, tcy + (r_dr2 + 0.10) * sa8, zT + 2.60),
            (0.34, 0.44, 1.18), mat_idx=2, rot_xyz=(0.0, 0.0, a8),
        )

    # Mặt bồn cơ khí đồng chạm khắc nan hoa đồng tâm + sỏi bạc dưới chân rễ (XÓA HẲN mặt đĩa đen trơn!)
    ck.add_closed_lathe(
        bm_td, Matrix.Translation((tcx, tcy, zT + drum_top_h - 0.02)),
        [(0.0, 0.0), (r_dr2 - 0.16, 0.0), (r_dr2 - 0.16, 0.10), (1.90, 0.22), (0.0, 0.26)],
        36, mat_idx=1, smooth=True,
    )
    for r_ring_b in (2.95, 2.35, 1.75):
        ck.add_annular_collar_bm(bm_td, tcx, tcy, zT + drum_top_h + 0.04, zT + drum_top_h + 0.18, r_ring_b - 0.12, r_ring_b, 36, mat_idx=2, smooth=True)
    for k16 in range(16):
        a16 = 2.0 * math.pi * k16 / 16.0
        ck.add_disjoint_beam(
            bm_td,
            (tcx + 1.10 * math.cos(a16), tcy + 1.10 * math.sin(a16), zT + drum_top_h + 0.16),
            (tcx + (r_dr2 - 0.22) * math.cos(a16), tcy + (r_dr2 - 0.22) * math.sin(a16), zT + drum_top_h + 0.10),
            0.14, 0.10, mat_idx=3 if (k16 % 2 == 0) else 0,
        )

    ck.finalize_bmesh_object(scene, mats_dict, bm_td, ["silver_bright", "aged_bronze", "brass_warm", "brass_gold", "gunmetal"], "CW_tree_meander_drum", mon)

    # 4. Hệ Thống Lan Can Kim Khí Mở Miệng Cầu Thang (`CW_balustrades`, `blocked_stair_mouths == []`)
    bm_bal = bmesh.new()
    add_metallic_balustrade_bm(bm_bal, [(tx1 - 0.18, 34.55), (tx1 - 0.18, ty0 + 0.18), (tx0 + 0.18, ty0 + 0.18), (tx0 + 0.18, 34.55)], ck.Z_TERRACE, cut_mouths)
    add_metallic_balustrade_bm(bm_bal, [(ck.PODIUM[0] - 0.25, ck.PODIUM[1] + 0.18), (fg0 + 0.18, ck.PODIUM[1] + 0.18), (fg0 + 0.18, ly0 + 0.18), (lx0 + 0.18, ly0 + 0.18), (lx0 + 0.18, ly1 - 0.18), (ck.PODIUM[2] - 0.18, ly1 - 0.18), (ck.PODIUM[2] - 0.18, ck.PODIUM[1] + 0.18)], ck.Z_TEMPLE, cut_mouths)
    tree_arc = [(ck.LANDING_R[0] + 0.18, ck.LANDING_R[1] + 0.18), (ck.LANDING_R[2] - 0.18, ck.LANDING_R[1] + 0.18)]
    tree_arc += [(tcx + (ck.TREE_R - 0.22) * math.cos(math.radians(dg)), tcy + (ck.TREE_R - 0.22) * math.sin(math.radians(dg))) for dg in range(-64, 128, 10)]
    tree_arc += [(ck.APRON_R[0] + 0.25, ck.APRON_R[3] - 0.22)]
    add_metallic_balustrade_bm(bm_bal, tree_arc, ck.Z_TREE, cut_mouths)
    ck.finalize_bmesh_object(scene, mats_dict, bm_bal, ["silver_bright", "brass_gold"], "CW_balustrades", mon)

    # 5. Cổ Thụ Hoa Tím Dây Bạc Tròn Đầy `360°` (`CW_samos_sacred_tree`)
    tree_path = ck.SCULPT_DIR / "e5r_tree.glb"
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(tree_path))
    new_obs = [o for o in bpy.data.objects if o not in before]
    tree_ob = next(o for o in new_obs if o.type == "MESH")
    tree_ob.data.transform(tree_ob.matrix_world)
    tree_ob.parent = mon
    tree_ob.matrix_world = Matrix.Identity(4)
    for o in new_obs:
        if o is not tree_ob:
            bpy.data.objects.remove(o, do_unlink=True)

    tree_mat = _recolor_samos_sacred_tree_material(tree_ob)
    tree_ob.data.materials.clear()
    tree_ob.data.materials.append(tree_mat)

    # Ép gọn 100% phần gò đá rêu (`V[:, 2] < 0.25`) nằm chìm hoàn toàn bên trong lòng Trống Chìa Khóa Vàng (`<= zT + 3.38 m`) -> mặt trên trống CHỈ lộ thân bạc xoắn điêu khắc & 16 rễ dây bạc uốn lượn!
    H_tree = 14.80
    sx_t, sy_t, sz_t = H_tree, H_tree * 1.44, H_tree
    rz_tree = math.radians(29.2)
    c_r, s_r = math.cos(rz_tree), math.sin(rz_tree)

    arr = np.empty(len(tree_ob.data.vertices) * 3, np.float32)
    tree_ob.data.vertices.foreach_get("co", arr)
    V = arr.reshape(-1, 3)
    Vx = V[:, 0] * sx_t
    Vy = V[:, 1] * sy_t
    z_norm = V[:, 2]
    # Nén chiều cao phần gò đá chân cây (z_norm < 0.25) xuống <= 2.08 m (để zT + 1.25 + 2.08 = zT + 3.33 m < zT + 3.55 m mặt bồn!) trong khi giữ nguyên 100% thân xoắn & vòm tán!
    Vz = np.where(z_norm < 0.25, (z_norm / 0.25) * 2.08, 2.08 + ((z_norm - 0.25) / 0.75) * (H_tree - 2.08))
    low_mask = z_norm < 0.28
    r_xy = np.hypot(Vx, Vy)
    t_blend = np.clip((z_norm - 0.20) / 0.08, 0.0, 1.0)
    max_allow = 1.65 + 1.85 * t_blend
    clamp_k = np.where(low_mask & (r_xy > max_allow), max_allow / np.maximum(r_xy, 1e-5), 1.0)
    Vx *= clamp_k
    Vy *= clamp_k

    Wx = Vx * c_r - Vy * s_r
    Wy = Vx * s_r + Vy * c_r

    # Thu gọn triệt để các móng rễ xòe rời ở phần gốc dưới (`Vz < 4.10 m, r < 2.85 m`) chui gọn vào trong lòng Khối Bạnh Gốc Đặc Kim Loại
    # để TUYỆT ĐỐI 0 còn cọng/móng rễ rời nào thò ra mặt chậu, đồng thời giữ nguyên 100% tán hoa tím rủ bên ngoài & các cành trên!
    upper_neck = (Vz >= 3.75) & (Vz <= 4.45) & (np.hypot(Wx, Wy) <= 1.85)
    cx_neck = float(np.median(Wx[upper_neck])) if np.any(upper_neck) else 0.0
    cy_neck = float(np.median(Wy[upper_neck])) if np.any(upper_neck) else 0.0

    t_neck_z = np.clip((Vz - 2.20) / 1.95, 0.0, 1.0)
    cx_axis = cx_neck * t_neck_z
    cy_axis = cy_neck * t_neck_z
    dx_ax = Wx - cx_axis
    dy_ax = Wy - cy_axis
    r_ax = np.hypot(dx_ax, dy_ax)
    # Chỉ thu gọn vùng rễ gốc gần trục thân (`Vz < 4.15 m` và `r_ax < 2.85 m`), không đụng tới chùm lá tím rủ ở biên ngoài (`r_ax > 3.0 m`)!
    tuck_blend = np.clip((Vz - 3.65) / 0.50, 0.0, 1.0)
    r_core_cap = 0.68 + 2.20 * (tuck_blend ** 1.6)
    tuck_mask = (Vz < 4.15) & (r_ax < 2.85) & (r_ax > r_core_cap)
    tuck_scale = np.where(tuck_mask, r_core_cap / np.maximum(r_ax, 1e-5), 1.0)
    Wx = np.where(tuck_mask, cx_axis + dx_ax * tuck_scale, Wx)
    Wy = np.where(tuck_mask, cy_axis + dy_ax * tuck_scale, Wy)

    V_baked = np.stack([Wx, Wy, Vz], axis=-1).astype(np.float32)
    tree_ob.data.vertices.foreach_set("co", V_baked.ravel())
    tree_ob.data.update()

    tree_ob.name = "CW_samos_sacred_tree"
    tree_ob.rotation_mode = "QUATERNION"
    tree_ob.rotation_quaternion = Matrix.Identity(4).to_quaternion()
    tree_ob.location = Vector((tcx, tcy, zT + 1.25))

    can_pts = V_baked[V_baked[:, 2] > 0.45 * H_tree]
    span_x = float(can_pts[:, 0].max() - can_pts[:, 0].min())
    span_y = float(can_pts[:, 1].max() - can_pts[:, 1].min())
    aspect_xy = min(span_x, span_y) / max(span_x, span_y, 1e-5)

    # Đúc 1 KHỐI BẠNH GỐC THÂN BONSAI KIM LOẠI ĐẶC XOẮN LIỀN KHỐI `2-manifold` (`CW_tree_solid_root_collar`):
    # Đặt đế ngay trên mặt bồn nan hoa đồng (`zl = 2.18 -> z_world = zT + 3.43 m`) để loe bạnh chân kim loại vững chãi trên miệng chậu,
    # eo chữ S lõm gân guốc (`r_foot = 2.28 m -> r_waist = 1.10 m -> ôm khít cổ thân ở zl = 4.30 m`) với 8 đại múi kim loại xoắn + vân tím liền mạch!
    bm_rc = bmesh.new()
    n_ang_rc = 96
    n_z_rc = 30
    z_rc_bot_l = 2.18   # z_world = zT + 3.43 m (ngồi khít trên mặt bồn đồng zT + 3.46..3.52 m -> khoe trọn 100% bạnh rễ đúc đặc!)
    z_rc_top_l = 4.32   # z_world = zT + 5.57 m (ôm khít thân bạc xoắn trước khi chẻ nhánh)
    neck_pts = V_baked[(V_baked[:, 2] >= 3.85) & (V_baked[:, 2] <= 4.50) & (np.hypot(V_baked[:, 0] - cx_neck, V_baked[:, 1] - cy_neck) <= 1.85)]

    # Đo tiết diện thật của cổ thân trên ở zl ~ 4.25 m để miệng trên khối đặc hòa làm một với thân cây!
    top_profile_r = np.empty(n_ang_rc, dtype=np.float32)
    if len(neck_pts) >= 16:
        angs_n = np.arctan2(neck_pts[:, 1] - cy_neck, neck_pts[:, 0] - cx_neck)
        rads_n = np.hypot(neck_pts[:, 0] - cx_neck, neck_pts[:, 1] - cy_neck)
        for ka in range(n_ang_rc):
            th = 2.0 * math.pi * ka / float(n_ang_rc)
            da = np.abs(np.arctan2(np.sin(angs_n - th), np.cos(angs_n - th)))
            near_n = rads_n[da < 0.36]
            top_profile_r[ka] = np.clip(float(np.percentile(near_n, 82)) if len(near_n) >= 3 else float(np.percentile(rads_n, 75)), 0.82, 1.38)
    else:
        top_profile_r[:] = 1.04
    top_profile_r = 0.20 * (
        np.roll(top_profile_r, -2) + np.roll(top_profile_r, -1) + top_profile_r + np.roll(top_profile_r, 1) + np.roll(top_profile_r, 2)
    )

    rings_rc: list[list[bmesh.types.BMVert]] = []
    for iz in range(n_z_rc + 1):
        u = iz / float(n_z_rc)
        zl = z_rc_bot_l + (z_rc_top_l - z_rc_bot_l) * u
        s_axis = u * u * (3.0 - 2.0 * u)
        cx_u = cx_neck * s_axis
        cy_u = cy_neck * s_axis

        # Đường sinh bạnh gốc bonsai kim loại chữ S: chân loe đầm chắc trên mặt bồn đồng, thu eo gân guốc ở giữa rồi hòa mượt vào cổ thân!
        flare_foot = (1.0 - u) ** 2.35
        waist_pinch = 1.0 - 0.14 * math.sin(math.pi * min(1.0, u * 1.15))
        ring_v: list[bmesh.types.BMVert] = []
        for ka in range(n_ang_rc):
            th = 2.0 * math.pi * ka / float(n_ang_rc)
            hel1 = math.cos(8.0 * th - 2.0 * math.pi * 0.85 * u + 0.40 * math.sin(3.0 * th))
            hel2 = math.sin(16.0 * th - 2.0 * math.pi * 1.70 * u + 0.55 * math.cos(2.0 * th))
            buttress = (0.20 * hel1 + 0.06 * hel2) * (1.0 - 0.55 * (u ** 1.4))
            r_foot = 2.26 * (1.0 + 1.05 * buttress)
            r_trunk_u = float(top_profile_r[ka]) * waist_pinch * (1.0 + 0.55 * buttress)
            r_final = r_foot * flare_foot + r_trunk_u * (1.0 - flare_foot)
            wx_c = tcx + cx_u + r_final * math.cos(th)
            wy_c = tcy + cy_u + r_final * math.sin(th)
            wz_c = zT + 1.25 + zl
            ring_v.append(bm_rc.verts.new((wx_c, wy_c, wz_c)))
        rings_rc.append(ring_v)

    root_rad = 2.26 * 1.26

    for iz in range(n_z_rc):
        ra, rb = rings_rc[iz], rings_rc[iz + 1]
        for ka in range(n_ang_rc):
            kan = (ka + 1) % n_ang_rc
            fc_rc = bm_rc.faces.new((ra[ka], ra[kan], rb[kan], rb[ka]))
            fc_rc.smooth = True
            fc_rc.material_index = 0

    cb_rc = bm_rc.verts.new((tcx, tcy, zT + 1.25 + z_rc_bot_l))
    ct_rc = bm_rc.verts.new((tcx + cx_neck, tcy + cy_neck, zT + 1.25 + z_rc_top_l))
    for ka in range(n_ang_rc):
        kan = (ka + 1) % n_ang_rc
        bm_rc.faces.new((cb_rc, rings_rc[0][kan], rings_rc[0][ka])).material_index = 1
        bm_rc.faces.new((ct_rc, rings_rc[-1][ka], rings_rc[-1][kan])).material_index = 0

    rc_ob = ck.finalize_bmesh_object(scene, mats_dict, bm_rc, ["helical_root_metal", "brass_warm"], "CW_tree_solid_root_collar", mon, uv_scale=0.35)
    # Gán UV trụ `(u_theta, v_height)` theo tâm trục nghiêng `(tcx + cx_u, tcy + cy_u)` liền mạch 100% không vết cắt!
    uv_rc = rc_ob.data.uv_layers.active.data
    for poly in rc_ob.data.polygons:
        if poly.material_index == 0 and len(poly.loop_indices) == 4:
            u_raws = []
            v_raws = []
            for li in poly.loop_indices:
                co = rc_ob.data.vertices[rc_ob.data.loops[li].vertex_index].co
                v_uv = np.clip((co.z - (zT + 1.25 + z_rc_bot_l)) / max(0.01, z_rc_top_l - z_rc_bot_l), 0.0, 1.0)
                s_ax = float(v_uv * v_uv * (3.0 - 2.0 * v_uv))
                ang_uv = math.atan2(co.y - (tcy + cy_neck * s_ax), co.x - (tcx + cx_neck * s_ax)) / (2.0 * math.pi)
                if ang_uv < 0.0:
                    ang_uv += 1.0
                u_raws.append(ang_uv)
                v_raws.append(float(v_uv))
            if max(u_raws) - min(u_raws) > 0.5:
                u_raws = [u_val + 1.0 if u_val < 0.5 else u_val for u_val in u_raws]
            for li, u_val, v_val in zip(poly.loop_indices, u_raws, v_raws):
                uv_rc[li].uv = (u_val, v_val)

    return {
        "canopy_span_x_m": round(span_x, 3),
        "canopy_span_y_m": round(span_y, 3),
        "canopy_xy_aspect": round(aspect_xy, 4),
        "base_offset_m": 0.0,
        "root_radius_m": round(root_rad, 3),
        "drum_inner_radius_m": round(r_dr2 - 0.16, 3),
        "meander_relief_faces": meander_faces,
    }, escalator_rig


# ==============================================================================
# 7. ĐẠI ĐIỆN VÒM VÀNG OLYMPUS (`6 × 10` CỘT + `8` TRỤ CỘT TRỤC VÍT + VÒM VÀNG ĐÓNG KÍN + VÀNH THIÊN VĂN + CHÓP CƠ KHÍ)
# ==============================================================================

def build_olympus_pantheon_and_golden_dome(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[list[bpy.types.Object], bpy.types.Object]:
    """Dựng Đại Điện Đỉnh Núi Olympus Peristyle 6×10 cột (20 cột rãnh đồng vàng + 8 trụ cột trục vít xoắn đôi tự xoay),
    mái giáp đồng phay đứng đóng kín, tang trống cửa lưới vàng, Mái Vòm Vàng 20 sườn đóng kín khắc bản đồ sao,
    đai ổ bi cho 2 vành bánh răng thiên văn chân vòm & chóp cơ khí mũi khoan thiên văn tự xoay."""

    ax = ck.X_AX
    z0 = ck.Z_TEMPLE
    col_h = 6.20
    col_r = 0.54
    px0, py0, px1, py1 = ck.PODIUM

    xs = [ax + (i - (ck.NCOL_FRONT - 1) * 0.5) * (2.0 * ck.HALF_COL_X / (ck.NCOL_FRONT - 1)) for i in range(ck.NCOL_FRONT)]
    ys = [ck.YF + j * ((ck.YB - ck.YF) / (ck.NCOL_SIDE - 1)) for j in range(ck.NCOL_SIDE)]

    # 1. Bệ 3 Bậc Stylobate Thép Đen – Đồng Vàng (`CW_pantheon_podium` `2-manifold`)
    bm_pod = bmesh.new()
    for step_i, (ex, ey, z_lo, z_hi, mi) in enumerate([
        (0.55, 0.65, z0 - 1.95, z0 - 1.25, 0),
        (0.28, 0.32, z0 - 1.24, z0 - 0.62, 1),
        (0.00, 0.00, z0 - 0.61, z0,        0),
    ]):
        ck.add_disjoint_prism(
            bm_pod,
            [(px0 - ex, py0 - ey), (px1 + ex, py0 - ey), (px1 + ex, py1 + ex), (px0 - ex, py1 + ex)],
            z_lo, z_hi, mat_side=mi, mat_top=2 if step_i == 2 else mi, mat_bot=0,
        )
    ck.finalize_bmesh_object(scene, mats_dict, bm_pod, ["gunmetal", "brass_gold", "silver_facet_mid"], "CW_pantheon_podium", mon, uv_scale=0.28)

    # 2. 28 Cột Peristyle (6×10): tách 8 vị trí đối xứng làm Trụ Cột Trục Vít Xoắn Đôi Tự Xoay (`CW_pantheon_screw_col_0..7`), 20 cột còn lại là cột rãnh đồng vàng!
    screw_col_coords = {(round(cs["xy"][0], 2), round(cs["xy"][1], 2)): cs for cs in spec["screw_columns"]}
    all_peristyle_xy = []
    for x in xs:
        for y in (ys[0], ys[-1]):
            all_peristyle_xy.append((x, y))
    for y in ys[1:-1]:
        for x in (xs[0], xs[-1]):
            all_peristyle_xy.append((x, y))

    bm_col = bmesh.new()
    screw_col_objs: list[bpy.types.Object] = []
    for (cx, cy) in all_peristyle_xy:
        key = (round(cx, 2), round(cy, 2))
        if key in screw_col_coords:
            cs = screw_col_coords[key]
            # Đế cố định Attic (z0 .. z0 + 0.44) & Đầu cột cố định vàng (z0 + 5.66 .. z0 + 6.20),
            # chừa khe sạch cho bánh răng chân cột (z0 + 0.62) & thân trục vít tự xoay (z0 + 0.80 .. z0 + 5.60) -> `0` BVH overlap!
            ck.add_closed_lathe(
                bm_col, Matrix.Translation((cx, cy, z0)),
                [(0.0, 0.0), (0.72, 0.0), (0.72, 0.24), (0.58, 0.44), (0.0, 0.44)],
                18, mat_idx=1, smooth=True,
            )
            ck.add_closed_lathe(
                bm_col, Matrix.Translation((cx, cy, z0 + 5.66)),
                [(0.0, 0.0), (0.52, 0.0), (0.68, 0.22), (0.76, 0.36), (0.0, 0.36)],
                18, mat_idx=0, smooth=True,
            )
            ck.add_disjoint_box(bm_col, (cx, cy, z0 + 6.10), (1.52, 1.52, 0.20), mat_idx=0)
            sc_ob = ck.build_helical_screw_shaft(
                scene, mats_dict,
                name=cs["id"],
                parent=root,
                origin_m=(cx, cy, z0 + 0.80),
                axis=(0.0, 0.0, 1.0),
                length_m=4.80,
                r_core=0.33,
                r_thread=0.17,
                n_turns=5.0,
                double_helix=True,
                mat_pair=("brass_gold", "brass_warm"),
            )
            screw_col_objs.append(sc_ob)
        else:
            ck.add_fluted_column_bm(bm_col, cx, cy, z0, col_h, col_r, mat_shaft=0, mat_cap=1, flutes=10)

    ck.finalize_bmesh_object(scene, mats_dict, bm_col, ["brass_gold", "brass_warm"], "CW_pantheon_fluted_columns", mon, uv_scale=0.38)

    # 3. Cella Thép – Đồng & Khung Cửa Đại Điện (`CW_pantheon_cella`)
    bm_cel = bmesh.new()
    cx0, cx1, cy0, cy1 = ax - 4.10, ax + 4.10, ys[0] + 2.60, ys[-1] - 2.60
    ck.add_disjoint_box(bm_cel, (ax, 0.5 * (cy0 + cy1), z0 + 0.5 * (col_h + 0.20)), (cx1 - cx0, cy1 - cy0, col_h + 0.20), mat_idx=0)
    ck.add_disjoint_box(bm_cel, (ax, cy0 - 0.06, z0 + 2.40), (2.60, 0.14, 4.60), mat_idx=2)
    ck.add_disjoint_box(bm_cel, (ax, cy0 - 0.10, z0 + 4.82), (3.15, 0.20, 0.26), mat_idx=1)
    for sgn in (-1.0, 1.0):
        ck.add_disjoint_box(bm_cel, (ax + sgn * 1.45, cy0 - 0.10, z0 + 2.38), (0.24, 0.20, 4.76), mat_idx=1)
    ck.finalize_bmesh_object(scene, mats_dict, bm_cel, ["aged_bronze", "brass_gold", "gunmetal"], "CW_pantheon_cella", mon)

    # 4. Đòn Mái 3 Lớp Entablature (`CW_pantheon_entablature`)
    zE = z0 + col_h   # 33.85
    ex0, ex1 = xs[0] - 0.90, xs[-1] + 0.90
    ey0, ey1 = ys[0] - 0.90, ys[-1] + 0.90
    bm_ent = bmesh.new()
    ck.add_disjoint_prism(bm_ent, [(ex0, ey0), (ex1, ey0), (ex1, ey1), (ex0, ey1)], zE, zE + 0.72, mat_side=0, mat_top=0, mat_bot=2)
    ck.add_disjoint_prism(bm_ent, [(ex0 + 0.05, ey0 + 0.05), (ex1 - 0.05, ey0 + 0.05), (ex1 - 0.05, ey1 - 0.05), (ex0 + 0.05, ey1 - 0.05)], zE + 0.73, zE + 1.52, mat_side=2, mat_top=0, mat_bot=0)
    ck.add_disjoint_prism(bm_ent, [(ex0 - 0.42, ey0 - 0.42), (ex1 + 0.42, ey0 - 0.42), (ex1 + 0.42, ey1 + 0.42), (ex0 - 0.42, ey1 + 0.42)], zE + 1.53, zE + 1.98, mat_side=0, mat_top=1, mat_bot=0)
    # 68 phù điêu metope đồng vàng quanh dải frieze
    zf_m = zE + 1.12
    for x_o in np.linspace(ex0 + 0.65, ex1 - 0.65, 14):
        for y_o in (ey0 - 0.02, ey1 + 0.02):
            ck.add_disjoint_box(bm_ent, (float(x_o), y_o, zf_m), (0.52, 0.14, 0.48), mat_idx=1)
    for y_o in np.linspace(ey0 + 0.65, ey1 - 0.65, 20):
        for x_o in (ex0 - 0.02, ex1 + 0.02):
            ck.add_disjoint_box(bm_ent, (x_o, float(y_o), zf_m), (0.14, 0.52, 0.48), mat_idx=1)
    ck.finalize_bmesh_object(scene, mats_dict, bm_ent, ["silver_bright", "brass_gold", "gunmetal"], "CW_pantheon_entablature", mon)

    # 5. Mái Giáp Đồng Phay Đứng Đóng Kín (`CW_pantheon_roof` `2-manifold`, `Zero Blooming Petals`!)
    # Mặt trán tường thụt vào `ey0 + 0.45` để tạo hốc tam giác sâu cho 5 bánh răng trán tường `y = ey0 - 0.05` quay hoàn toàn tự do (`0` BVH overlap!)
    zR0 = zE + 2.00   # 35.85
    zR1 = zR0 + 2.75  # 38.60 (đỉnh nóc)
    half_r = (ex1 - ex0) * 0.5 + 0.65
    ya_core, yb_core = ey0 + 0.38, ey1 - 0.38
    bm_rf = bmesh.new()
    # Lăng trụ tam giác mái đóng kín (mặt cắt XZ đùn dọc Y)
    va0 = bm_rf.verts.new((ax - half_r, ya_core, zR0))
    vb0 = bm_rf.verts.new((ax + half_r, ya_core, zR0))
    vt0 = bm_rf.verts.new((ax, ya_core, zR1))
    va1 = bm_rf.verts.new((ax - half_r, yb_core, zR0))
    vb1 = bm_rf.verts.new((ax + half_r, yb_core, zR0))
    vt1 = bm_rf.verts.new((ax, yb_core, zR1))
    bm_rf.faces.new((va0, vt0, vt1, va1)).material_index = 0
    bm_rf.faces.new((vb0, vb1, vt1, vt0)).material_index = 0
    bm_rf.faces.new((va0, va1, vb1, vb0)).material_index = 2
    bm_rf.faces.new((va0, vb0, vt0)).material_index = 2
    bm_rf.faces.new((va1, vt1, vb1)).material_index = 2

    # Các sống gân đồng phay đứng dọc mái (standing-seam brass ribs như c4!)
    for y_rib in np.linspace(ya_core + 0.4, yb_core - 0.4, 22):
        ck.add_disjoint_beam(bm_rf, (ax - half_r + 0.08, float(y_rib), zR0 + 0.06), (ax, float(y_rib), zR1 + 0.06), 0.14, 0.12, mat_idx=1)
        ck.add_disjoint_beam(bm_rf, (ax + half_r - 0.08, float(y_rib), zR0 + 0.06), (ax, float(y_rib), zR1 + 0.06), 0.14, 0.12, mat_idx=1)

    # Khung gờ raking cornice bạc & đồng bao quanh trán tường trước và sau + Chóp hoa thị Acroteria điêu khắc (thay khối hộp thô!)
    for y_end in (ey0 - 0.36, ey1 + 0.36):
        ck.add_disjoint_beam(bm_rf, (ax - half_r - 0.10, y_end, zR0 + 0.10), (ax, y_end, zR1 + 0.24), 0.46, 0.36, mat_idx=3)
        ck.add_disjoint_beam(bm_rf, (ax + half_r + 0.10, y_end, zR0 + 0.10), (ax, y_end, zR1 + 0.24), 0.46, 0.36, mat_idx=3)
        for sgn in (-1.0, 1.0):
            ck.add_closed_lathe(
                bm_rf, Matrix.Translation((ax + sgn * half_r, y_end, zR0 + 0.26)),
                [(0.0, 0.0), (0.28, 0.0), (0.20, 0.24), (0.32, 0.56), (0.14, 0.92), (0.0, 1.05)],
                12, mat_idx=1, smooth=True,
            )
        ck.add_closed_lathe(
            bm_rf, Matrix.Translation((ax, y_end, zR1 + 0.32)),
            [(0.0, 0.0), (0.36, 0.0), (0.24, 0.28), (0.40, 0.68), (0.18, 1.12), (0.0, 1.32)],
            14, mat_idx=1, smooth=True,
        )
    ck.add_disjoint_beam(bm_rf, (ax, ey0 - 0.36, zR1 + 0.20), (ax, ey1 + 0.36, zR1 + 0.20), 0.48, 0.36, mat_idx=1)
    ck.finalize_bmesh_object(scene, mats_dict, bm_rf, ["brass_warm", "brass_gold", "gunmetal", "silver_bright"], "CW_pantheon_roof", mon, uv_scale=0.32)

    # 6. Tang Trống Cửa Vòm Lưới Vàng & Đai Ổ Bi Chân Vòm (`CW_pantheon_drum`)
    Rd = ck.R_PANTHEON_DRUM
    zD0 = zR0 - 0.40
    zD1 = zR1 + 0.35   # 38.95
    bm_dr = bmesh.new()
    ck.add_closed_lathe(bm_dr, Matrix.Translation((ax, ck.Y_DOME, zD0)), [(0.0, 0.0), (Rd, 0.0), (Rd, zD1 - zD0), (0.0, zD1 - zD0)], 48, mat_idx=0, smooth=True)
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        ang_w = 2.0 * math.pi * (k + 0.5) / 12.0
        ck.add_disjoint_box(bm_dr, (ax + (Rd + 0.12) * math.cos(ang), ck.Y_DOME + (Rd + 0.12) * math.sin(ang), 0.5 * (zR0 + zD1) + 0.1), (0.28, 0.36, zD1 - zR0 - 0.35), mat_idx=0, rot_xyz=(0.0, 0.0, ang))
        ck.add_arched_lattice_window_bm(bm_dr, (ax, ck.Y_DOME), Rd, ang_w, zD1 - 1.85, 0.88, 1.38, mat_frame=0, mat_dark=3, mat_gold=1)
    ck.add_closed_lathe(bm_dr, Matrix.Translation((ax, ck.Y_DOME, zD1)), [(0.0, 0.0), (Rd - 0.08, 0.0), (Rd - 0.08, 0.82), (0.0, 0.82)], 48, mat_idx=2, smooth=True)
    ck.finalize_bmesh_object(scene, mats_dict, bm_dr, ["silver_facet_mid", "brass_gold", "blued_steel", "gunmetal"], "CW_pantheon_drum", mon)

    # 7. Mái Vòm Vàng 20 Sườn Đóng Kín Khắc Bản Đồ Sao (`CW_pantheon_golden_dome` `2-manifold`, `Zero Blooming Petals`, `Zero Forced Crystals`!)
    zV0 = zD1 + 0.86   # 39.81 (nằm trên vành thiên văn thứ 2 `zD1 + 0.62` dày `220 mm` -> `0` chạm!)
    Rv, Hv = ck.R_PANTHEON_DOME, ck.H_PANTHEON_DOME
    bm_vd = bmesh.new()
    prof_vd = [(0.0, 0.0)] + [(Rv * math.cos(0.5 * math.pi * q / 16.0), Hv * math.sin(0.5 * math.pi * q / 16.0)) for q in range(17)]
    ck.add_closed_lathe(bm_vd, Matrix.Translation((ax, ck.Y_DOME, zV0)), prof_vd, 64, mat_idx=0, smooth=True)
    # Vòng xích đạo thiên văn nổi trên mặt Vòm Vàng (như c4_olympus_pantheon_golden_dome.png!)
    a_eq = math.radians(26.0)
    r_eq = Rv * math.cos(a_eq)
    z_eq = zV0 + Hv * math.sin(a_eq)
    ck.add_annular_collar_bm(bm_vd, ax, ck.Y_DOME, z_eq - 0.14, z_eq + 0.14, r_eq - 0.12, r_eq + 0.14, 64, mat_idx=1, smooth=True)
    # 20 sườn kinh tuyến vàng bóng hội tụ lên đỉnh vòm
    for kr in range(20):
        ak = 2.0 * math.pi * kr / 20.0
        for q in range(1, 15):
            a0_e = 0.5 * math.pi * q / 16.0
            a1_e = 0.5 * math.pi * (q + 1) / 16.0
            p0 = (ax + (Rv + 0.07) * math.cos(a0_e) * math.cos(ak), ck.Y_DOME + (Rv + 0.07) * math.cos(a0_e) * math.sin(ak), zV0 + (Hv + 0.07) * math.sin(a0_e))
            p1 = (ax + (Rv + 0.07) * math.cos(a1_e) * math.cos(ak), ck.Y_DOME + (Rv + 0.07) * math.cos(a1_e) * math.sin(ak), zV0 + (Hv + 0.07) * math.sin(a1_e))
            ck.add_disjoint_beam(bm_vd, p0, p1, 0.22, 0.16, mat_idx=1)
    # Đài cổ đỉnh vòm đỡ chóp cơ khí
    z_cup = zV0 + Hv - 0.06
    ck.add_closed_lathe(bm_vd, Matrix.Translation((ax, ck.Y_DOME, z_cup)), [(0.0, 0.0), (0.96, 0.0), (0.96, 0.34), (0.68, 0.48), (0.0, 0.48)], 24, mat_idx=1, smooth=True)
    ck.finalize_bmesh_object(scene, mats_dict, bm_vd, ["celestial_dome", "brass_gold"], "CW_pantheon_golden_dome", mon, uv_scale=0.14)

    # 8. Chóp Cơ Khí Mũi Khoan Thiên Văn Tự Xoay Đỉnh Vòm Vàng Olympus (`CW_olympus_dome_finial_auger` `2-manifold`)
    olympus_finial = ck.build_horological_finial_auger(
        scene, mats_dict,
        name="CW_olympus_dome_finial_auger",
        parent=root,
        location=(ax, ck.Y_DOME, z_cup + 0.53),
        length_m=1.75,
        r_core=0.18,
        r_flute=0.14,
        n_turns=3.0,
    )
    return screw_col_objs, olympus_finial
