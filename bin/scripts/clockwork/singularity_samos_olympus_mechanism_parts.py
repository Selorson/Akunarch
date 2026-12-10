r"""
Akunarch E5 — Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus (`singularity-samos-olympus` / `e5_olympus_samos`):
BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ (Chế độ C — `horological_idle`, `8,0 s @ 24 fps`, `0,000° / 0,000 mm` giật).

Bám sát 1:1 `concept_house_e5_olympus_samos_clockwork_hero.jpg` (1024 × 1024, `RMS = 5,49 px <= 6,0 px`):
1. Biển Sóng Đồng Samos 2 bể bậc thang kính ngọc + khung đồng vát gờ + 6 dải sóng đồng uốn lượn chuyển động
   + 4 guồng nước đồng 8 nan dưới 4 thác ngọc lam + Thuyền chiến đồng Trireme dập dềnh & 2 hàng mái chèo quạt nước.
2. Khung máy thép phay xước bắt ốc (`0` chia ô gạch) + 4 bảng đồng trơn (`0` chữ) + Giàn cắt kéo chữ X thép tôi xanh
   + 7 Trục vít me xoắn (`3` ngang gầm máy + `4` trục vít thẳng đứng nâng núi) + Con lắc đồng hồ trung tâm.
3. Học viện Pythagoras: Đĩa Sao Mặt Trời 16 tia đồng vàng tự xoay ngược chiều với vành độ thiên văn trong giếng sân Exedra,
   vòng 26 cột hình C, đài phun Hải Mã vàng, dàn 6 đại bánh răng cầu thang phải bản dày ăn khớp liên hoàn & Rotunda vòm bạc 16 sườn đóng kín.
4. Trống cơ khí khắc chìa khóa vàng 2 tầng + vành bánh răng hành tinh + Cổ thụ hoa tím dây bạc tròn đầy `360°` (`canopy_xy_aspect >= 0,92`).
5. Đại Điện Vòm Vàng Olympus `6 × 10` cột (`20` cột rãnh đồng vàng + `8` trụ cột trục vít xoắn đôi tự xoay), đoàn `5 + 3` bánh răng trán tường ăn khớp,
   mái giáp đồng phay đứng đóng kín, Mái Vòm Vàng `20` sườn đóng kín khắc bản đồ sao (`Zero Blooming Petals`, `Zero Forced Crystals`),
   `2` vành bánh răng thiên văn đồng vàng xoay ngược chiều quanh chân vòm + Chóp cơ khí mũi khoan thiên văn tự xoay.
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
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(HERE), str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import gear_kit_blender as gk  # noqa: E402
from gear_math import outer_radius  # noqa: E402
import _samos_olympus_clockwork_kit as ck  # noqa: E402
import _samos_olympus_clockwork_superstructures as scs  # noqa: E402

MM = ck.MM
SLUG = "singularity-samos-olympus"
DEFAULT_SPEC_PATH = Path(r"E:\Akunarch\projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.mechanism.json")


# ==============================================================================
# 1. SINH ĐẶC TẢ CƠ KHÍ THẨM MỸ CHẾ ĐỘ C (`horological_idle`)
# ==============================================================================

def _make_kinematic_child(
    gid: str,
    zone: str,
    g_parent: dict,
    z_child: int,
    world_dir: tuple[float, float, float],
    style: str = "spoked_6",
    thk_mm: float = 560.0,
    chunky: bool = False,
) -> dict:
    ax = g_parent["axis"]
    M_ax = gk.axis_matrix(ax)
    ux = Vector((M_ax[0][0], M_ax[1][0], M_ax[2][0]))
    uy = Vector((M_ax[0][1], M_ax[1][1], M_ax[2][1]))
    wd = Vector(world_dir)
    alpha_rad = math.atan2(wd.dot(uy), wd.dot(ux))
    alpha_deg = math.degrees(alpha_rad)

    m_val = float(g_parent["module"])
    z_par = int(g_parent["teeth"])
    d_m = 0.5 * m_val * (z_par + z_child) * MM
    p_par = Vector(g_parent["center_m"])
    p_ch = p_par + d_m * (math.cos(alpha_rad) * ux + math.sin(alpha_rad) * uy)

    turns_par = int(g_parent["turns_per_idle"])
    assert (z_par * turns_par) % z_child == 0, f"Tỷ số răng không nguyên: {z_par}*{turns_par}/{z_child}"
    turns_ch = -(z_par * turns_par) // z_child
    ph_par = float(g_parent.get("phase_deg", 0.0))
    ph_ch = ((180.0 + alpha_deg) - (z_par / float(z_child)) * (alpha_deg - ph_par) + 180.0 / float(z_child)) % (360.0 / float(z_child))
    return {
        "id": gid,
        "zone": zone,
        "style": style,
        "chunky_gear": chunky,
        "module": m_val,
        "teeth": z_child,
        "thickness_mm": thk_mm,
        "center_m": [round(p_ch.x, 4), round(p_ch.y, 4), round(p_ch.z, 4)],
        "axis": list(ax),
        "turns_per_idle": turns_ch,
        "phase_deg": round(ph_ch, 3),
    }


def build_horological_spec_dict() -> dict:
    gears: list[dict] = []

    # --- VÙNG 1: `samos_bronze_sea` (4 Guồng nước đồng 8 nan Ø 4,0 m bề thế dưới 4 thác + 4 bánh răng truyền lực ăn khớp = 8) ---
    ww_defs = [
        ("0", 80.0, 48, 660.0, (-8.20,  8.80, 2.40), (1.0, 0.0, 0.0), +2, (0.0, +1.0, +0.25)),
        ("1", 80.0, 48, 660.0, ( 0.65,  5.20, 2.45), (1.0, 0.0, 0.0), -2, (0.0, +1.0, +0.25)),
        ("2", 78.0, 48, 640.0, (15.85, 21.30, 2.40), (0.0, 1.0, 0.0), +2, (0.0, 0.0, +1.00)),
        ("3", 78.0, 48, 640.0, (17.85, 42.55, 2.55), (0.0, 1.0, 0.0), -2, (0.0, 0.0, +1.00)),
    ]
    for idx_s, mod_w, z_w, thk_w, ctr_w, ax_w, tr_w, p_dir in ww_defs:
        g_ww = {
            "id": f"g_waterwheel_{idx_s}", "zone": "samos_bronze_sea", "style": "waterwheel_8",
            "module": mod_w, "teeth": z_w, "thickness_mm": thk_w,
            "center_m": list(ctr_w), "axis": list(ax_w),
            "turns_per_idle": tr_w, "phase_deg": float(int(idx_s) * 9.0),
        }
        g_pin = _make_kinematic_child(f"g_ww_pinion_{idx_s}", "samos_bronze_sea", g_ww, 24, p_dir, style="spoked_6", thk_mm=360.0)
        gears.extend([g_ww, g_pin])

    # --- VÙNG 2: `chassis_mountain_lift` (7 Trục vít me: 2 vít ngang đặt nổi trên thềm đế mặt tiền như Concept + 1 vít ngang bệ phải + 4 trục vít nâng núi + 10 đại bánh răng gầm máy) ---
    lead_screws = [
        {"id": "CW_lead_screw_horiz_0", "role": "chassis_bed",   "origin_m": [-9.05, 14.56, 2.70], "axis": [1.0, 0.0, 0.0], "length_m": 6.90, "r_core_m": 0.23, "r_thread_m": 0.12, "helix_turns": 7.0, "turns_per_idle": +3},
        {"id": "CW_lead_screw_horiz_1", "role": "chassis_bed",   "origin_m": [ 2.15, 14.56, 2.70], "axis": [1.0, 0.0, 0.0], "length_m": 6.90, "r_core_m": 0.23, "r_thread_m": 0.12, "helix_turns": 7.0, "turns_per_idle": -3},
        {"id": "CW_lead_screw_horiz_2", "role": "chassis_bed",   "origin_m": [24.60, 47.70, 3.05], "axis": [0.0, 1.0, 0.0], "length_m": 4.00, "r_core_m": 0.25, "r_thread_m": 0.14, "helix_turns": 5.0, "turns_per_idle": +3},
        {"id": "CW_mountain_lift_screw_0", "role": "mountain_lift", "origin_m": [-5.20, 21.10, 3.15], "axis": [0.0, 0.0, 1.0], "length_m": 7.20, "r_core_m": 0.28, "r_thread_m": 0.15, "helix_turns": 6.5, "turns_per_idle": +2},
        {"id": "CW_mountain_lift_screw_1", "role": "mountain_lift", "origin_m": [ 5.20, 21.10, 3.15], "axis": [0.0, 0.0, 1.0], "length_m": 7.20, "r_core_m": 0.28, "r_thread_m": 0.15, "helix_turns": 6.5, "turns_per_idle": -2},
        {"id": "CW_mountain_lift_screw_2", "role": "mountain_lift", "origin_m": [17.20, 47.40, 12.35],"axis": [0.0, 0.0, 1.0], "length_m": 11.00,"r_core_m": 0.30, "r_thread_m": 0.16, "helix_turns": 9.0, "turns_per_idle": +2},
        {"id": "CW_mountain_lift_screw_3", "role": "mountain_lift", "origin_m": [-14.20, 20.40, 3.15],"axis": [0.0, 0.0, 1.0], "length_m": 7.20, "r_core_m": 0.26, "r_thread_m": 0.14, "helix_turns": 6.5, "turns_per_idle": -2},
    ]
    for i, (lx, ly, lz, sgn) in enumerate([
        (-5.20, 21.10, 2.62, +2),
        ( 5.20, 21.10, 2.62, -2),
        (17.20, 47.40, 11.88, +2),
        (-14.20, 20.40, 2.62, -2),
    ]):
        gears.append({
            "id": f"g_lift_drive_{i}", "zone": "chassis_mountain_lift", "style": "spoked_6", "chunky_gear": True,
            "module": 66.0, "teeth": 36, "thickness_mm": 360.0,
            "center_m": [lx, ly, lz], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": sgn, "phase_deg": float(i * 7.0),
        })
    for tag, cx_d, cy_d, cz_d, sgn_d, sty_d in [
        ("drum_L0", -5.20, 26.20, 4.30, +1, "spoked_8"),
        ("drum_L1", -5.20, 26.20, 6.50, -1, "floral_6"),
        ("drum_R0",  5.20, 26.20, 4.30, -1, "spoked_8"),
        ("drum_R1",  5.20, 26.20, 6.50, +1, "floral_6"),
        ("bedR_0",  17.60, 51.20, 3.60, +1, "spoked_8"),
        ("bedR_1",  17.60, 51.20, 5.60, -1, "floral_6"),
    ]:
        gears.append({
            "id": f"g_chassis_{tag}", "zone": "chassis_mountain_lift", "style": sty_d, "heavy_drum": True,
            "module": 92.0, "teeth": 48, "thickness_mm": 720.0,
            "center_m": [cx_d, cy_d, cz_d], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": sgn_d, "phase_deg": 5.0 if sgn_d > 0 else 14.0,
        })

    # --- VÙNG 3: `pythagoras_academy` (14 bánh răng: Vành độ giếng Sao Mặt Trời Ø 10,8 m + 6 đại bánh răng cầu thang phải Ø 3,4..4,4 m + 2 máng nước + 3 lõi sân + 2 vành Rotunda) ---
    gears.append({
        "id": "g_pythagoras_plaza_ring", "zone": "pythagoras_academy", "style": "ring_hollow",
        "module": 54.0, "teeth": 192, "inner_bore_m": 4.76, "thickness_mm": 210.0,
        "center_m": [ck.PLAZA_C[0], round(ck.PLAZA_C[1] + 0.90, 2), round(ck.Z_PLAZA - 0.14, 2)], "axis": [0.0, 0.0, 1.0],
        "turns_per_idle": -1, "phase_deg": 0.0,
    })

    # Hộp số 7 ĐẠI BÁNH RĂNG truyền động Thang Cuốn Phải (#3: xếp 2 tầng so le tam giác ngay dưới bụng thanh răng thang cuốn tại x = 14.52 m,
    # 4 bánh hàng trên 32T quay -3 vòng đẩy thanh răng thang cuốn đi lên (+Y, +Z), 3 bánh trung gian hàng dưới 24T quay +4 vòng đảo chiều khớp vòng chia 0,000 mm!)
    sr = ck.STAIR_RIGHT
    dy_sr, dz_sr = sr["y1"] - sr["y0"], sr["z1"] - sr["z0"]
    L_sr = math.hypot(dy_sr, dz_sr)
    uy_sr, uz_sr = dy_sr / L_sr, dz_sr / L_sr
    th_sr = math.atan2(dz_sr, dy_sr)
    mod_rs = 98.0
    d_32_24 = 0.5 * mod_rs * (32 + 24) * MM   # 2.744 m
    span_pair = 4.60
    alpha_zig = math.acos((0.5 * span_pair) / d_32_24)
    dir_down = (0.0, math.cos(th_sr - alpha_zig), math.sin(th_sr - alpha_zig))
    dir_up   = (0.0, math.cos(th_sr + alpha_zig), math.sin(th_sr + alpha_zig))

    s0_rs, drop_rs = 2.60, 2.48
    y_rs0 = sr["y0"] + s0_rs * uy_sr + drop_rs * uz_sr
    z_rs0 = sr["z0"] + s0_rs * uz_sr - drop_rs * uy_sr
    g_rs0 = {
        "id": "g_rstair_0", "zone": "pythagoras_academy", "style": "spoked_8", "chunky_gear": True,
        "module": mod_rs, "teeth": 32, "thickness_mm": 640.0,
        "center_m": [14.52, round(y_rs0, 4), round(z_rs0, 4)], "axis": [1.0, 0.0, 0.0],
        "turns_per_idle": -3, "phase_deg": 0.0,
    }
    g_rs1 = _make_kinematic_child("g_rstair_1", "pythagoras_academy", g_rs0, 24, dir_down, style="floral_6", thk_mm=640.0, chunky=True)
    g_rs2 = _make_kinematic_child("g_rstair_2", "pythagoras_academy", g_rs1, 32, dir_up,   style="spoked_8", thk_mm=640.0, chunky=True)
    g_rs3 = _make_kinematic_child("g_rstair_3", "pythagoras_academy", g_rs2, 24, dir_down, style="floral_6", thk_mm=640.0, chunky=True)
    g_rs4 = _make_kinematic_child("g_rstair_4", "pythagoras_academy", g_rs3, 32, dir_up,   style="spoked_8", thk_mm=640.0, chunky=True)
    g_rs5 = _make_kinematic_child("g_rstair_5", "pythagoras_academy", g_rs4, 24, dir_down, style="floral_6", thk_mm=640.0, chunky=True)
    g_rs6 = _make_kinematic_child("g_rstair_6", "pythagoras_academy", g_rs5, 32, dir_up,   style="spoked_8", thk_mm=640.0, chunky=True)
    gears.extend([g_rs0, g_rs1, g_rs2, g_rs3, g_rs4, g_rs5, g_rs6])

    # Cặp bánh răng dẫn động máng thác đồng W3 dưới vai phải Exedra
    g_sp0 = {
        "id": "g_exedra_spout_0", "zone": "pythagoras_academy", "style": "spoked_8", "chunky_gear": True,
        "module": 60.0, "teeth": 36, "thickness_mm": 440.0,
        "center_m": [11.60, 18.55, 9.85], "axis": [0.0, 1.0, 0.0],
        "turns_per_idle": +2, "phase_deg": 4.0,
    }
    g_sp1 = _make_kinematic_child("g_exedra_spout_1", "pythagoras_academy", g_sp0, 24, (-1.0, 0.0, 0.0), style="floral_6", thk_mm=440.0, chunky=True)
    gears.extend([g_sp0, g_sp1])

    # 3 bánh răng ngang dưới gầm Quảng trường Học viện Pythagoras (`z = 8.65 m`)
    g_pc0 = {
        "id": "g_pyth_core_0", "zone": "pythagoras_academy", "style": "spoked_8",
        "module": 74.0, "teeth": 48, "thickness_mm": 360.0,
        "center_m": [-0.20, 20.60, 8.65], "axis": [0.0, 0.0, 1.0],
        "turns_per_idle": +2, "phase_deg": 0.0,
    }
    g_pc1 = _make_kinematic_child("g_pyth_core_1", "pythagoras_academy", g_pc0, 32, (-1.0, 0.0, 0.0), style="floral_6", thk_mm=360.0)
    g_pc2 = _make_kinematic_child("g_pyth_core_2", "pythagoras_academy", g_pc0, 32, (+1.0, 0.0, 0.0), style="floral_6", thk_mm=360.0)
    gears.extend([g_pc0, g_pc1, g_pc2])

    # 2 Vành bánh răng hành tinh trên Đền Tròn Rotunda Vòm Bạc (quay ngược chiều nhau!)
    z1_rot = ck.Z_PLAZA + ck.ROT_LOWER_H        # 16.95
    z3_rot = z1_rot + 0.68 + ck.ROT_UPPER_H     # 19.83
    gears.extend([
        {
            "id": "g_rotunda_waist_ring", "zone": "pythagoras_academy", "style": "ring_hollow",
            "module": 60.0, "teeth": 164, "inner_bore_m": 4.08, "thickness_mm": 200.0,
            "center_m": [ck.ROT_C[0], ck.ROT_C[1], round(z1_rot + 0.45, 2)], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +1, "phase_deg": 0.0,
            "cornice_radius_m": ck.ROT_DRUM_R,
        },
        {
            "id": "g_rotunda_dome_ring", "zone": "pythagoras_academy", "style": "ring_hollow",
            "module": 56.0, "teeth": 164, "inner_bore_m": 4.04, "thickness_mm": 190.0,
            "center_m": [ck.ROT_C[0], ck.ROT_C[1], round(z3_rot + 0.31, 2)], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 5.0,
            "cornice_radius_m": ck.ROT_DOME_R,
        },
    ])

    # --- VÙNG 4: `samos_tree_drum` (1 Vành bánh răng hành tinh Chậu Đồng Cổ Thụ + 4 bánh răng hoa thị trong tán hoa tím = 5) ---
    gears.append({
        "id": "g_tree_drum_ring", "zone": "samos_tree_drum", "style": "ring_hollow",
        "module": 54.0, "teeth": 158, "inner_bore_m": 3.56, "thickness_mm": 210.0,
        "center_m": [ck.TREE_C[0], ck.TREE_C[1], round(ck.Z_TREE + 0.28, 2)], "axis": [0.0, 0.0, 1.0],
        "turns_per_idle": +1, "phase_deg": 3.0,
        "cornice_radius_m": round(ck.TREE_DRUM_R + 0.12, 2),
    })
    for kb, (dx_b, dy_b, dz_b, sgn_b) in enumerate([
        (-2.80, -3.60, 10.60, -2),
        ( 2.90, -3.10, 11.20, +2),
        ( 3.60,  2.40, 11.60, -2),
        (-2.60,  3.20, 12.10, +2),
    ]):
        gears.append({
            "id": f"g_tree_blossom_{kb}", "zone": "samos_tree_drum", "style": "floral_6",
            "module": 32.0, "teeth": 24, "thickness_mm": 140.0,
            "center_m": [round(ck.TREE_C[0] + dx_b, 2), round(ck.TREE_C[1] + dy_b, 2), round(ck.Z_TREE + dz_b, 2)],
            "axis": [0.35, -0.85, 0.39],
            "turns_per_idle": sgn_b, "phase_deg": float(kb * 15.0),
        })

    # --- VÙNG 5: `olympus_pantheon` (8 Trụ cột trục vít + 8 bánh răng chân cột + 5 bánh răng trán tường trước + 3 trán tường sau + 2 vành thiên văn Vòm Vàng = 18) ---
    xs = [ck.X_AX + (i - (ck.NCOL_FRONT - 1) * 0.5) * (2.0 * ck.HALF_COL_X / (ck.NCOL_FRONT - 1)) for i in range(ck.NCOL_FRONT)]
    ys = [ck.YF + j * ((ck.YB - ck.YF) / (ck.NCOL_SIDE - 1)) for j in range(ck.NCOL_SIDE)]
    screw_col_picks = [
        (xs[1], ys[0],  +2),
        (xs[4], ys[0],  -2),
        (xs[1], ys[-1], -2),
        (xs[4], ys[-1], +2),
        (xs[0], ys[3],  +2),
        (xs[0], ys[6],  -2),
        (xs[-1], ys[3], -2),
        (xs[-1], ys[6], +2),
    ]
    screw_columns = []
    for ci, (cx_c, cy_c, sgn_c) in enumerate(screw_col_picks):
        screw_columns.append({
            "id": f"CW_pantheon_screw_col_{ci}",
            "xy": [round(cx_c, 2), round(cy_c, 2)],
            "turns_per_idle": sgn_c,
        })
        gears.append({
            "id": f"g_col_drive_{ci}", "zone": "olympus_pantheon", "style": "spoked_6",
            "module": 36.0, "teeth": 36, "thickness_mm": 180.0,
            "center_m": [round(cx_c, 3), round(cy_c, 3), round(ck.Z_TEMPLE + 0.62, 3)],
            "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": sgn_c, "phase_deg": float(ci * 8.0),
        })

    # 5 Bánh răng trán tường mặt tiền Đại Điện Olympus cỡ lớn lấp đầy trán tường (`1:1` với c4_olympus_pantheon_golden_dome.png!)
    zE = ck.Z_TEMPLE + 6.20   # 33.85
    ey0 = ys[0] - 0.90        # 35.40
    ey1 = ys[-1] + 0.90       # 56.46
    y_ped_f = round(ey0 + 0.04, 3)
    g_ped_c = {
        "id": "g_ped_center", "zone": "olympus_pantheon", "style": "cross_4",
        "module": 50.0, "teeth": 36, "thickness_mm": 220.0,
        "center_m": [ck.X_AX, y_ped_f, round(zE + 3.08, 3)], "axis": [0.0, -1.0, 0.0],
        "turns_per_idle": +2, "phase_deg": 0.0,
    }
    g_ped_L1 = _make_kinematic_child("g_ped_L1", "olympus_pantheon", g_ped_c, 24, (-0.985, 0.0, -0.172), style="spoked_6", thk_mm=220.0)
    g_ped_R1 = _make_kinematic_child("g_ped_R1", "olympus_pantheon", g_ped_c, 24, (+0.985, 0.0, -0.172), style="spoked_6", thk_mm=220.0)
    g_ped_L2 = _make_kinematic_child("g_ped_L2", "olympus_pantheon", g_ped_L1, 18, (-0.972, 0.0, -0.235), style="floral_6", thk_mm=210.0)
    g_ped_R2 = _make_kinematic_child("g_ped_R2", "olympus_pantheon", g_ped_R1, 18, (+0.972, 0.0, -0.235), style="floral_6", thk_mm=210.0)
    gears.extend([g_ped_c, g_ped_L1, g_ped_R1, g_ped_L2, g_ped_R2])

    # 3 Bánh răng trán tường hậu Đại Điện (cho góc xoay QA4 180° sống động!)
    y_ped_r = round(ey1 - 0.04, 3)
    g_ped_rc = {
        "id": "g_ped_rear_center", "zone": "olympus_pantheon", "style": "cross_4",
        "module": 42.0, "teeth": 36, "thickness_mm": 210.0,
        "center_m": [ck.X_AX, y_ped_r, round(zE + 2.93, 3)], "axis": [0.0, 1.0, 0.0],
        "turns_per_idle": -2, "phase_deg": 0.0,
    }
    g_ped_rL = _make_kinematic_child("g_ped_rear_L", "olympus_pantheon", g_ped_rc, 24, (-0.992, 0.0, -0.126), style="spoked_6", thk_mm=210.0)
    g_ped_rR = _make_kinematic_child("g_ped_rear_R", "olympus_pantheon", g_ped_rc, 24, (+0.992, 0.0, -0.126), style="spoked_6", thk_mm=210.0)
    gears.extend([g_ped_rc, g_ped_rL, g_ped_rR])

    # 2 Vành bánh răng thiên văn đồng vàng xoay ngược chiều quanh chân Mái Vòm Vàng Đóng Kín!
    zD1 = (zE + 2.00 + 2.75) + 0.35   # 38.95
    gears.extend([
        {
            "id": "g_dome_astro_lower", "zone": "olympus_pantheon", "style": "ring_hollow",
            "module": 62.0, "teeth": 190, "inner_bore_m": 5.40, "thickness_mm": 210.0,
            "center_m": [ck.X_AX, ck.Y_DOME, round(zD1 + 0.21, 3)], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +1, "phase_deg": 0.0,
            "cornice_radius_m": ck.R_PANTHEON_DRUM,
        },
        {
            "id": "g_dome_astro_upper", "zone": "olympus_pantheon", "style": "ring_hollow",
            "module": 60.0, "teeth": 192, "inner_bore_m": 5.40, "thickness_mm": 200.0,
            "center_m": [ck.X_AX, ck.Y_DOME, round(zD1 + 0.61, 3)], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 4.0,
            "cornice_radius_m": ck.R_PANTHEON_DRUM,
        },
    ])

    bronze_waves = [
        # 3 Cụm đại sóng đồng nhiều lớp phủ dày khắp Bể Biển Trái Samos trước kè đế máy y = 13,94 m (`1:1` với c1_sea_waves_waterwheels_trireme.png!)
        {"id": "CW_samos_wave_L0", "base_m": [-2.20,  3.30, 0.16], "span_x": 22.8, "span_y": 3.4, "yaw_deg":  0.0, "n_crests": 6, "amp_xy_m": [0.48, 0.18], "amp_z_m": 0.08, "cycles_per_idle": 2, "phase_rad": 0.0},
        {"id": "CW_samos_wave_L1", "base_m": [-2.40,  7.25, 0.16], "span_x": 23.0, "span_y": 3.4, "yaw_deg":  1.5, "n_crests": 6, "amp_xy_m": [-0.46, 0.18],"amp_z_m": 0.08, "cycles_per_idle": 2, "phase_rad": 2.094},
        {"id": "CW_samos_wave_L2", "base_m": [-1.80, 11.05, 0.16], "span_x": 21.5, "span_y": 3.0, "yaw_deg": -1.5, "n_crests": 5, "amp_xy_m": [0.42, -0.18],"amp_z_m": 0.07, "cycles_per_idle": 2, "phase_rad": 4.188},
        # 3 Cụm sóng đồng ôm trọn hai mạn và mũi Thuyền Chiến Đồng Trireme trong Bể Biển Phải
        {"id": "CW_samos_wave_R0", "base_m": [21.10, 32.00, 0.16], "span_x": 21.5, "span_y": 2.8, "yaw_deg": 90.0, "n_crests": 4, "amp_xy_m": [0.16, 0.50], "amp_z_m": 0.08, "cycles_per_idle": 2, "phase_rad": 0.6},
        {"id": "CW_samos_wave_R1", "base_m": [15.10, 32.00, 0.16], "span_x": 20.5, "span_y": 2.6, "yaw_deg": 90.0, "n_crests": 4, "amp_xy_m": [-0.16, -0.48],"amp_z_m": 0.08, "cycles_per_idle": 2, "phase_rad": 2.7},
        {"id": "CW_samos_wave_R2", "base_m": [18.20, 22.80, 0.16], "span_x":  7.4, "span_y": 3.4, "yaw_deg":  0.0, "n_crests": 4, "amp_xy_m": [0.40, 0.24], "amp_z_m": 0.07, "cycles_per_idle": 2, "phase_rad": 4.5},
    ]

    return {
        "schema_version": "2.0",
        "mode": "horological_idle",
        "slug": SLUG,
        "title_vi": "Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus — Bản Cơ Khí Thẩm Mỹ Chế Độ C",
        "idle_duration_sec": 8.0,
        "fps": 24,
        "gears": gears,
        "lead_screws": lead_screws,
        "screw_columns": screw_columns,
        "finial_augers": [
            {"id": "CW_olympus_dome_finial_auger", "turns_per_idle": +2},
            {"id": "CW_rotunda_finial_auger",      "turns_per_idle": +2},
        ],
        "pythagoras_sunburst": {
            "id": "CW_pythagoras_sunburst_rotor",
            "turns_per_idle": +1,
        },
        "bronze_waves": bronze_waves,
        "trireme_motion": {
            "mover": "CW_samos_trireme_mover",
            "heave_amp_m": 0.18,
            "surge_amp_m": 0.20,
            "pitch_amp_deg": 2.1,
            "roll_amp_deg": 1.4,
            "cycles_per_idle": 2,
        },
        "oscillations": [
            {
                "part": "CW_pendulum",
                "pivot_m": [0.0, 16.25, 10.60],
                "axis": [0.0, 1.0, 0.0],
                "amp_deg": 8.5,
                "cycles_per_idle": 4,
            },
            {
                "part": "CW_trireme_oars_port",
                "axis": [1.0, 0.0, 0.25],
                "amp_deg": 14.0,
                "cycles_per_idle": 4,
            },
            {
                "part": "CW_trireme_oars_starboard",
                "axis": [1.0, 0.0, -0.25],
                "amp_deg": -14.0,
                "cycles_per_idle": 4,
            },
        ],
        "olympus_superstructure": {
            "closed_golden_dome": True,
            "closed_rotunda_dome": True,
            "zero_blooming_petals": True,
            "zero_forced_crystals": True,
            "peristyle_columns_total": 28,
            "rotating_screw_columns": 8,
            "exedra_columns": 26,
        },
    }


# ==============================================================================
# 2. ĐẶT BÁNH RĂNG, NƯỚNG CHUYỂN ĐỘNG `idle` KHÉP KÍN `0,000° / 0,000 mm` & KIỂM ĐỊNH `.qa.json`
# ==============================================================================

def place_gear_at_angle(obj: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> None:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rot.to_quaternion()
    obj.location = Vector(center_m)


def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    screw_objs: list[bpy.types.Object],
    screw_col_objs: list[bpy.types.Object],
    finial_objs: dict[str, bpy.types.Object],
    sunburst_rotor: bpy.types.Object,
    wave_objs: list[bpy.types.Object],
    tri_mover: bpy.types.Object,
    oar_port: bpy.types.Object,
    oar_stbd: bpy.types.Object,
    pendulum_ob: bpy.types.Object,
    escalator_rig: list[dict],
    frame_step: int = 2,
) -> int:
    dur = float(spec["idle_duration_sec"])
    fps = int(spec["fps"])
    n_frames = int(round(dur * fps))   # 192 frames

    esc_step_objs = [sob for fl in escalator_rig for sob in fl["steps"]]
    anim_targets = (
        list(gear_objs.values())
        + screw_objs
        + screw_col_objs
        + list(finial_objs.values())
        + [sunburst_rotor, tri_mover, oar_port, oar_stbd, pendulum_ob]
        + wave_objs
        + esc_step_objs
    )
    actions: dict[str, bpy.types.Action] = {}
    for ob in anim_targets:
        ob.rotation_mode = "QUATERNION"
        ob.animation_data_create()
        act = bpy.data.actions.new(f"{ob.name}|idle")
        ob.animation_data.action = act
        actions[ob.name] = act

    prev_quats: dict[str, Quaternion] = {}

    def _insert_smooth_quat(ob: bpy.types.Object, q: Quaternion, frame: int) -> None:
        prev = prev_quats.get(ob.name)
        if prev is not None and prev.dot(q) < 0.0:
            q = Quaternion((-q.w, -q.x, -q.y, -q.z))
        prev_quats[ob.name] = q.copy()
        ob.rotation_quaternion = q
        ob.keyframe_insert("rotation_quaternion", frame=frame)

    p_cfg = next(o for o in spec["oscillations"] if o["part"] == "CW_pendulum")
    o_port_cfg = next(o for o in spec["oscillations"] if o["part"] == "CW_trireme_oars_port")
    o_stbd_cfg = next(o for o in spec["oscillations"] if o["part"] == "CW_trireme_oars_starboard")
    tri_cfg = spec["trireme_motion"]
    tri_base_loc = tri_mover.location.copy()
    tri_base_rot = Matrix.Rotation(math.radians(-3.5), 4, "Z")

    screw_map = {s["id"]: s for s in spec["lead_screws"]}
    col_map = {c["id"]: c for c in spec["screw_columns"]}
    fin_map = {f["id"]: f for f in spec["finial_augers"]}
    wave_map = {w["id"]: w for w in spec["bronze_waves"]}

    sample_frames = list(range(0, n_frames, frame_step))
    if sample_frames[-1] != n_frames:
        sample_frames.append(n_frames)

    for f in sample_frames:
        u = f / float(n_frames)
        u_per = 0.0 if f == n_frames else u

        # 1. Toàn bộ 55 bánh răng & guồng nước
        for g in spec["gears"]:
            gob = gear_objs[g["id"]]
            ang = float(g.get("phase_deg", 0.0)) + 360.0 * int(g["turns_per_idle"]) * u
            rot = gk.axis_matrix(g["axis"]) @ Matrix.Rotation(math.radians(ang), 4, "Z")
            gob.location = Vector(g["center_m"])
            _insert_smooth_quat(gob, rot.to_quaternion(), f)

        # 2. 7 Trục vít me nâng núi & gầm máy
        for sob in screw_objs:
            sc = screw_map[sob.name]
            ang = 360.0 * int(sc["turns_per_idle"]) * u
            rot = gk.axis_matrix(sc["axis"]) @ Matrix.Rotation(math.radians(ang), 4, "Z")
            _insert_smooth_quat(sob, rot.to_quaternion(), f)

        # 3. 8 Trụ cột trục vít xoắn đôi Đại Điện Olympus
        for cob in screw_col_objs:
            cs = col_map[cob.name]
            ang = 360.0 * int(cs["turns_per_idle"]) * u
            _insert_smooth_quat(cob, Matrix.Rotation(math.radians(ang), 4, "Z").to_quaternion(), f)

        # 4. 2 Chóp cơ khí mũi khoan (Olympus & Rotunda) + Đĩa Sao Mặt Trời Pythagoras
        for fnm, fob in finial_objs.items():
            ang = 360.0 * int(fin_map[fnm]["turns_per_idle"]) * u
            _insert_smooth_quat(fob, Matrix.Rotation(math.radians(ang), 4, "Z").to_quaternion(), f)

        sun_ang = 360.0 * int(spec["pythagoras_sunburst"]["turns_per_idle"]) * u
        _insert_smooth_quat(sunburst_rotor, Matrix.Rotation(math.radians(sun_ang), 4, "Z").to_quaternion(), f)

        # 5. 6 Dải sóng đồng Samos uốn lượn tuần hoàn (khóa f=0 và f=N trùng khít 0,000 mm!)
        for wob in wave_objs:
            wc = wave_map[wob.name]
            bx, by, bz = wc["base_m"]
            ax_w, ay_w = wc["amp_xy_m"]
            az_w = float(wc["amp_z_m"])
            ph = float(wc["phase_rad"])
            th = 2.0 * math.pi * int(wc["cycles_per_idle"]) * u_per
            dx = ax_w * math.sin(th + ph) - ax_w * math.sin(ph)
            dy = ay_w * math.cos(th + ph) - ay_w * math.cos(ph)
            dz = az_w * math.sin(th + ph * 0.5) - az_w * math.sin(ph * 0.5)
            wob.location = Vector((bx + dx, by + dy, bz + dz))
            wob.keyframe_insert("location", frame=f)

        # 6. Thuyền chiến đồng Trireme dập dềnh cưỡi sóng + 2 hàng mái chèo quạt nước
        th_ship = 2.0 * math.pi * int(tri_cfg["cycles_per_idle"]) * u_per
        tri_mover.location = tri_base_loc + Vector((
            0.0,
            float(tri_cfg["surge_amp_m"]) * math.sin(th_ship),
            float(tri_cfg["heave_amp_m"]) * math.sin(th_ship),
        ))
        tri_mover.keyframe_insert("location", frame=f)
        pitch_r = math.radians(float(tri_cfg["pitch_amp_deg"]) * math.sin(th_ship))
        roll_r = math.radians(float(tri_cfg["roll_amp_deg"]) * math.sin(2.0 * th_ship))
        rot_ship = tri_base_rot @ Matrix.Rotation(pitch_r, 4, "X") @ Matrix.Rotation(roll_r, 4, "Y")
        _insert_smooth_quat(tri_mover, rot_ship.to_quaternion(), f)

        for oar_ob, ocfg in ((oar_port, o_port_cfg), (oar_stbd, o_stbd_cfg)):
            ang_o = float(ocfg["amp_deg"]) * math.sin(2.0 * math.pi * int(ocfg["cycles_per_idle"]) * u_per)
            _insert_smooth_quat(oar_ob, Quaternion(Vector(ocfg["axis"]).normalized(), math.radians(ang_o)), f)

        # 7. Con lắc đồng hồ trung tâm
        p_deg = float(p_cfg["amp_deg"]) * math.sin(2.0 * math.pi * int(p_cfg["cycles_per_idle"]) * u_per)
        pendulum_ob.location = Vector(p_cfg["pivot_m"])
        _insert_smooth_quat(pendulum_ob, Quaternion(Vector(p_cfg["axis"]).normalized(), math.radians(p_deg)), f)

        # 8. Hai Thang Cuốn Cơ Khí chạy NGƯỢC CHIỀU NHAU (Thang phải `direction = +1` chạy LÊN Sân Cây Thần, Thang trái `direction = -1` chạy XUỐNG Quảng trường Rotunda/Exedra, `seam = 0,000 mm`!)
        for fl in escalator_rig:
            eval_fn = fl["eval_fn"]
            steps_f = fl["steps"]
            n_st = len(steps_f)
            cycles_f = int(fl.get("cycles_per_idle", 1))
            dir_sgn = int(fl.get("direction", 1))
            for k, sob in enumerate(steps_f):
                p_cyc = (dir_sgn * cycles_f * u_per + k / float(n_st)) % 1.0
                if p_cyc <= 0.80:
                    s_up = p_cyc / 0.80
                    px_s, py_s, pz_s = eval_fn(s_up)
                    if s_up < 0.055:
                        z_off = -0.32 * (1.0 - s_up / 0.055)
                    elif s_up > 0.945:
                        z_off = -0.32 * ((s_up - 0.945) / 0.055)
                    else:
                        z_off = 0.0
                    sc_v = 1.0
                else:
                    s_ret = (p_cyc - 0.80) / 0.20
                    s_up = 1.0 - s_ret
                    px_s, py_s, pz_s = eval_fn(s_up)
                    z_off = -0.52
                    sc_v = 0.16
                sob.location = Vector((px_s, py_s, pz_s + z_off))
                sob.scale = Vector((sc_v, sc_v, sc_v))
                sob.keyframe_insert("location", frame=f)
                sob.keyframe_insert("scale", frame=f)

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
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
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
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    screw_col_objs: list[bpy.types.Object],
    screw_objs: list[bpy.types.Object],
    auger_objs: list[bpy.types.Object],
    wave_objs: list[bpy.types.Object],
    check_mouths: list[tuple[float, float, float, float, float]],
    tree_qa: dict,
    unique_tris: int,
    instanced_tris: int,
) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_chassis_body",
        "CW_samos_sea_frame",
        "CW_samos_sea_glass",
        "CW_olympus_metal_massif",
        "CW_pantheon_podium",
        "CW_pantheon_roof",
        "CW_pantheon_golden_dome",
        "CW_rotunda_silver_dome",
        "CW_tree_meander_drum",
        "CW_tree_solid_root_collar",
        "CW_trireme_hull",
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

    def _check_manifold_list(objs: list[bpy.types.Object]) -> list[str]:
        bad = []
        for o in objs:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            oe = sum(1 for e in bm.edges if e.is_boundary)
            nme = sum(1 for e in bm.edges if not e.is_manifold)
            bm.free()
            if oe != 0 or nme != 0:
                bad.append(f"{o.name}:open={oe},non_manifold={nme}")
        return bad

    open_gears = _check_manifold_list(list(gear_objs.values()))
    open_screw_cols = _check_manifold_list(screw_col_objs)
    open_lead_screws = _check_manifold_list(screw_objs)
    open_augers = _check_manifold_list(auger_objs)
    open_waves = _check_manifold_list(wave_objs)

    wall_targets: dict[str, BVHTree] = {}
    for wnm in (
        "CW_chassis_body",
        "CW_samos_sea_frame",
        "CW_samos_sea_glass",
        "CW_aqueduct_spouts",
        "CW_scissor_linkage",
        "CW_lead_screw_bearings",
        "CW_olympus_metal_massif",
        "CW_exedra_plaza",
        "CW_exedra_colonnade",
        "CW_rotunda_body",
        "CW_rotunda_silver_dome",
        "CW_stair_central",
        "CW_stair_left",
        "CW_stair_right",
        "CW_stair_tree_side",
        "CW_rstair_gear_arbors",
        "CW_tree_meander_drum",
        "CW_tree_solid_root_collar",
        "CW_pantheon_podium",
        "CW_pantheon_fluted_columns",
        "CW_pantheon_cella",
        "CW_pantheon_entablature",
        "CW_pantheon_roof",
        "CW_pantheon_drum",
        "CW_pantheon_golden_dome",
    ):
        if wnm in by_name:
            bt = _make_group_bvh([by_name[wnm]])
            if bt is not None:
                wall_targets[wnm] = bt

    gear_wall_overlaps: list[str] = []
    for gid, gob in gear_objs.items():
        gb = _make_group_bvh([gob])
        if gb is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = gb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}:{len(ov)}")

    for mov_ob in screw_col_objs + screw_objs + auger_objs:
        mb = _make_group_bvh([mov_ob])
        if mb is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = mb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"{mov_ob.name}<->{wnm}:{len(ov)}")

    ship_collisions: list[str] = []
    if "CW_trireme_hull" in by_name:
        sb = _make_group_bvh([by_name["CW_trireme_hull"]])
        if sb is not None:
            for wnm in ("CW_chassis_body", "CW_samos_sea_frame", "CW_samos_sea_glass", "CW_olympus_metal_massif", "CW_aqueduct_spouts"):
                if wnm in wall_targets:
                    ov = sb.overlap(wall_targets[wnm])
                    if ov:
                        ship_collisions.append(f"CW_trireme_hull<->{wnm}:{len(ov)}")

    protrusions: dict[str, float] = {}
    for g in spec["gears"]:
        if "cornice_radius_m" in g:
            r_out = outer_radius(float(g["module"]), int(g["teeth"])) * MM
            protrusions[f"CW_{g['id']}"] = round(r_out - float(g["cornice_radius_m"]), 3)

    blocked_mouths: list[str] = []
    rob = by_name.get("CW_balustrades")
    if rob is not None:
        mw = rob.matrix_world
        for poly in rob.data.polygons:
            c = mw @ poly.center
            for mk, (mx0, my0, mx1, my1, mz) in enumerate(check_mouths):
                if (mx0 + 0.12 <= c.x <= mx1 - 0.12) and (my0 + 0.12 <= c.y <= my1 - 0.12) and (mz + 0.05 <= c.z <= mz + 1.15):
                    blocked_mouths.append(f"CW_balustrades@mouth#{mk}:({c.x:.2f},{c.y:.2f},{c.z:.2f})")
                    break

    # Kiểm định khắt khe hành lang suốt chiều dài + lối ra đỉnh Thang Cuốn Phải dẫn lên Cây Thần (#1: cấm tuyệt đối lan can/cột/sàn cắt ngang!)
    right_esc_blockers: list[str] = []
    sr_q = ck.STAIR_RIGHT
    for chk_nm in ("CW_balustrades", "CW_gate_columns", "CW_tree_meander_drum", "CW_olympus_metal_massif"):
        chk_ob = by_name.get(chk_nm)
        if chk_ob is None:
            continue
        mw_c = chk_ob.matrix_world
        for poly in chk_ob.data.polygons:
            c = mw_c @ poly.center
            if (sr_q["x"] - sr_q["w"] * 0.5 + 0.10) <= c.x <= (sr_q["x"] + sr_q["w"] * 0.5 - 0.10):
                if (sr_q["y0"] - 0.40) <= c.y <= (sr_q["y1"] + 2.10):
                    t_s = max(0.0, min(1.0, (c.y - sr_q["y0"]) / max(0.1, sr_q["y1"] - sr_q["y0"])))
                    z_walk = sr_q["z0"] + (sr_q["z1"] - sr_q["z0"]) * t_s
                    if (z_walk + 0.08) <= c.z <= (z_walk + 3.20):
                        right_esc_blockers.append(f"{chk_nm}@({c.x:.2f},{c.y:.2f},{c.z:.2f})")
                        if len(right_esc_blockers) >= 10:
                            break

    # Kiểm định độ cao sống mái vòm vòng cột Quảng trường Exedra & bề mặt vòm TRƠN MƯỢT 100% (`0` chia vạch gân sườn!)
    ex_crown_cm = 0
    ex_smooth_ratio = 0.0
    ex_ob = by_name.get("CW_exedra_colonnade")
    if ex_ob is not None:
        mw_e = ex_ob.matrix_world
        z_ridge_vals, z_eave_vals = [], []
        for v in ex_ob.data.vertices:
            p_e = mw_e @ v.co
            if p_e.z > ck.Z_PLAZA + ck.EX_COL_H + 0.35:
                r_e = math.hypot(p_e.x - ck.PLAZA_C[0], p_e.y - ck.PLAZA_C[1])
                if 7.90 <= r_e <= 8.50:
                    z_ridge_vals.append(p_e.z)
                elif 9.55 <= r_e <= 9.95:
                    z_eave_vals.append(p_e.z)
        if z_ridge_vals and z_eave_vals:
            ex_crown_cm = int(round((max(z_ridge_vals) - min(z_eave_vals)) * 100.0))

        vault_faces_total = 0
        vault_faces_smooth = 0
        for poly in ex_ob.data.polygons:
            c_e = mw_e @ poly.center
            if c_e.z > ck.Z_PLAZA + ck.EX_COL_H + 0.92:
                r_ce = math.hypot(c_e.x - ck.PLAZA_C[0], c_e.y - ck.PLAZA_C[1])
                ang_ce = math.atan2(c_e.y - ck.PLAZA_C[1], c_e.x - ck.PLAZA_C[0])
                if ang_ce < -math.pi * 0.5:
                    ang_ce += 2.0 * math.pi
                if (ck.EX_A0 + 0.08) <= ang_ce <= (ck.EX_A1 - 0.08) and 6.70 <= r_ce <= 9.70:
                    vault_faces_total += 1
                    if poly.use_smooth:
                        vault_faces_smooth += 1
        if vault_faces_total > 0:
            ex_smooth_ratio = round(vault_faces_smooth / float(vault_faces_total), 4)

    # Kiểm định 100% chân giàn cắt kéo, trụ đỡ sàn & gối trục vít mặt tiền đều có ĐẾ BỆ MÁY `CW_chassis_body` đỡ bên dưới (`0` chân lơ lửng trên biển!)
    unsupported_bases: list[str] = []
    ch_bvh = wall_targets.get("CW_chassis_body")
    sc_ob = by_name.get("CW_scissor_linkage")
    if ch_bvh is not None and sc_ob is not None:
        mw_sc = sc_ob.matrix_world
        # Mọi mặt đáy chân đế ở tầng trệt (z ∈ [2.05, 2.55] và pháp tuyến hướng xuống nz < -0.8) phải bắn tia trúng mặt sàn `CW_chassis_body` ngay bên dưới!
        for poly in sc_ob.data.polygons:
            c_s = mw_sc @ poly.center
            n_s = (mw_sc.to_3x3() @ poly.normal).normalized()
            if 2.05 <= c_s.z <= 2.55 and n_s.z < -0.80:
                hit_loc, _, _, hit_dist = ch_bvh.ray_cast(Vector((c_s.x, c_s.y, ck.Z_DECK + 0.45)), Vector((0.0, 0.0, -1.0)), 1.0)
                if hit_loc is None or hit_dist > 0.58:
                    unsupported_bases.append(f"CW_scissor_linkage@({c_s.x:.2f},{c_s.y:.2f},{c_s.z:.2f})")
                    if len(unsupported_bases) >= 12:
                        break

    return {
        "unique_triangles": unique_tris,
        "instanced_triangles": instanced_tris,
        "gears_count": len(gear_objs),
        "screw_columns_count": len(screw_col_objs),
        "lead_screws_count": len(screw_objs),
        "augers_count": len(auger_objs),
        "bronze_waves_count": len(wave_objs),
        "closed": closed,
        "open_gears": open_gears,
        "open_screw_columns": open_screw_cols,
        "open_lead_screws": open_lead_screws,
        "open_augers": open_augers,
        "open_waves": open_waves,
        "gear_wall_overlaps": gear_wall_overlaps,
        "ship_collisions": ship_collisions,
        "planetary_ring_protrusions_m": protrusions,
        "blocked_stair_mouths": blocked_mouths[:10],
        "right_escalator_corridor_blockers": right_esc_blockers,
        "unsupported_support_bases": unsupported_bases,
        "exedra_roof_crown_rise_cm": ex_crown_cm,
        "exedra_roof_smooth_face_ratio": ex_smooth_ratio,
        "tree_drum_meander_relief_faces": int(tree_qa.get("meander_relief_faces", 0)),
        "tree_360": tree_qa,
    }


def export_horological_idle_glb(slug: str, mech_path: Path, out_glb: Path) -> None:
    spec = json.loads(mech_path.read_text(encoding="utf-8"))
    out_glb = out_glb.resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    own_tmp_baked = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(out_glb.parent)))
    kit.MODELS_OUT_DIR = out_glb.parent
    kit.BAKED_DIR = own_tmp_baked
    try:
        scene, t0 = kit.init_blender_optix_scene(f"CLOCKWORK HOROLOGICAL IDLE — {slug}")
        mats = ck.build_horological_materials()
        sculpt_cache: dict[str, bpy.types.Object] = {}
        root = kit.create_part_empty(scene, "CW_root")
        mon = kit.create_part_empty(scene, "CW_monument")
        mon.parent = root

        cut_mouths = scs.stair_mouth_rects(pad=0.38)
        check_mouths = scs.stair_mouth_rects(pad=0.04)

        wave_objs, tri_mover, oar_port, oar_stbd = scs.build_samos_sea_chassis_waves_and_trireme(scene, mats, root, mon, spec)
        screw_objs, pendulum_ob = scs.build_scissor_trusses_and_mountain_lift_screws(scene, mats, root, mon, spec)
        scs.build_faceted_olympus_metal_massif(scene, mats, mon, spec)
        sunburst_rotor, rot_finial = scs.build_pythagoras_exedra_and_rotunda(scene, mats, sculpt_cache, root, mon, spec)
        tree_qa, escalator_rig = scs.build_stairs_terraces_statues_and_sacred_tree(scene, mats, sculpt_cache, root, mon, cut_mouths, spec)
        screw_col_objs, olympus_finial = scs.build_olympus_pantheon_and_golden_dome(scene, mats, root, mon, spec)

        for src_ob in list(sculpt_cache.values()):
            if src_ob.name not in scene.collection.objects:
                bpy.data.objects.remove(src_ob, do_unlink=True)

        gear_objs: dict[str, bpy.types.Object] = {}
        for g in spec["gears"]:
            gob = ck.build_manifold_gear(scene, mats, g, root)
            place_gear_at_angle(gob, tuple(g["center_m"]), tuple(g["axis"]), float(g.get("phase_deg", 0.0)))
            gear_objs[g["id"]] = gob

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

        finial_objs = {
            "CW_olympus_dome_finial_auger": olympus_finial,
            "CW_rotunda_finial_auger": rot_finial,
        }
        n_anim = _bake_seamless_idle_clip(
            spec, gear_objs, screw_objs, screw_col_objs, finial_objs,
            sunburst_rotor, wave_objs, tri_mover, oar_port, oar_stbd, pendulum_ob,
            escalator_rig,
            frame_step=2,
        )
        qa_report = _build_qa_report(
            scene, spec, gear_objs, screw_col_objs, screw_objs,
            list(finial_objs.values()) + [sunburst_rotor], wave_objs,
            check_mouths, tree_qa, unique_tris, instanced_tris,
        )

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
            f"=== [HOROLOGICAL IDLE E5] {slug}: {len(gear_objs)} bánh răng, {n_anim} node chuyển động, "
            f"{unique_tris} unique tris ({instanced_tris} instanced) -> {out_glb} ({out_glb.stat().st_size / 1048576:.2f} MB) trong {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(own_tmp_baked, ignore_errors=True)


if __name__ == "__main__":
    DEFAULT_SPEC_PATH.write_text(json.dumps(build_horological_spec_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    print("Wrote E5 horological spec:", DEFAULT_SPEC_PATH)
