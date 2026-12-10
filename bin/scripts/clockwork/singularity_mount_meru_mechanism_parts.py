r"""
Akunarch E4-B — Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà (`singularity-mount-meru` / `e4b_meru_sanctuary`):
BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ `v2` (Chế độ C — `horological_idle`, `8,0 s @ 24 fps`, `0,000° / 0,000 mm` giật).

Tinh chỉnh toàn diện sau vòng tự soi `v1` đối chiếu `1:1` với `concept_house_e4b_meru_sanctuary_clockwork_hero.jpg`:
1. Hộp bệ thép 8 cạnh vát góc (`CW_chassis_body` `2-manifold`) chuyển các mảng trụ tường mặt tiền sang thép than `gunmetal` sẫm
   viền nẹp đồng cổ đinh tán sắc nét, mở rộng 2 chồng đại bánh răng 4 tầng bản dày `760 mm` (`Ø 9,1 m`, `heavy_drum = True`),
   bổ sung xi-lanh ống xếp đồng đỏ hai đầu khoang, bánh đà bậc vàng khối lớn ở hốc mũi trước & đôi con tiện đồng ở 2 hốc góc bên.
2. Xóa bỏ mảng tường hộp nâu 8 m dưới Cung Điện Đỉnh (thu bệ Cung Điện về đúng `2,45 m`), nâng vách núi tinh thể thép bạc đa diện
   (`CW_meru_metal_massif` + các khối tháp tinh thể thép bạc đa diện sắc cạnh `smooth = False`) lên đỡ sát chân Cung Điện & hai bên Tháp Trước,
   khôi phục trọn vẹn Đỉnh Bạc Sau (`57,6 m`), Đỉnh Bạc Vai Trái (`45,2 m`) và Cụm Tinh Thể Thép Bạc Tiền Cảnh Phải (`38,2 m`).
3. Khóa khít `0` khe hở khí cho toàn bộ 14 vành bánh răng hành tinh Shikhara theo đúng bán kính mặt cắt thật `r_mesh(z) + 4,5 cm`,
   kèm đai ổ bi thép tôi xanh (`CW_planetary_raceways`) và chóp Kalasha mũi khoan thiên văn tỉ lệ Vệ Đà tinh xảo xoay ngược chiều.
4. Giàn cắt kéo chữ X đôi bản dày hầm hố (`1,08 × 0,32 m`) + 4 trục vít me `Ø 0,96 m`, và đặt 5 đại bánh răng hẻm núi lấp ló
   ngay phía dưới / sau lưng tuyến cầu thang đồng chữ Z đúng bố cục chiều sâu của ảnh Concept gốc.
"""
from __future__ import annotations

import json
import math
import random
import shutil
import sys
import tempfile
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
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
import _meru_clockwork_superstructures as mcs  # noqa: E402

MM = 0.001
SLUG = "singularity-mount-meru"
DEFAULT_SPEC_PATH = Path(r"E:\Akunarch\projects\singularity-mount-meru\clockwork\singularity-mount-meru.mechanism.json")

H_C = mcs.H_CHASSIS        # 28.80 m
CH_FRONT = 6.95
CH_SIDE = 3.00
Z_BOT = mcs.Z_CHASSIS_BOT  # -5.90 m
Z_DECK = mcs.Z_DECK        # +6.60 m


# ---------------- 0. Sinh Đặc Tả Cơ Khí Thẩm Mỹ Chế Độ C (`v2`) ----------------

def build_horological_spec_dict() -> dict:
    gears: list[dict] = []

    # --- VÙNG 1: `chassis_bays` (19 ĐẠI BÁNH RĂNG TRỐNG ĐỒNG KHỔNG LỒ Ø 13,4..14,2 m + CỤM BÁNH PHỤ 3 TẦNG Ø 7,1 m + ĐÔI BÁNH ĐÀ MŨI TRƯỚC Ø 9,2 m!) ---
    bay_tiers = [
        ("tier0", -3.65, 88, 158.0, 920.0, "spoked_8", +1, -1),
        ("tier1", -1.40, 84, 156.0, 900.0, "floral_6", -1, +1),
        ("tier2", +0.85, 88, 158.0, 920.0, "spoked_8", +1, -1),
        ("tier3", +3.10, 84, 156.0, 900.0, "floral_6", -1, +1),
    ]
    for t_tag, zz, z_t, mod, thk, sty, tr_l, tr_r in bay_tiers:
        gears.append({
            "id": f"g_bayL_{t_tag}", "zone": "chassis_bays", "style": sty, "heavy_drum": True,
            "module": mod, "teeth": z_t, "thickness_mm": thk,
            "center_m": [2.85, -20.65, zz], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": tr_l, "phase_deg": 5.0 if tr_l > 0 else 13.0,
        })
        gears.append({
            "id": f"g_bayR_{t_tag}", "zone": "chassis_bays", "style": sty, "heavy_drum": True,
            "module": mod, "teeth": z_t, "thickness_mm": thk,
            "center_m": [20.65, -2.85, zz], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": tr_r, "phase_deg": 5.0 if tr_r > 0 else 13.0,
        })

    for k_aux, (z_aux, sgn_aux) in enumerate([(-2.52, -2), (-0.28, +2), (+1.96, -2)]):
        gears.append({
            "id": f"g_bayL_aux{k_aux}", "zone": "chassis_bays", "style": "spoked_6", "heavy_drum": True,
            "module": 122.0, "teeth": 56, "thickness_mm": 860.0,
            "center_m": [-7.85, -22.15, z_aux], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": sgn_aux, "phase_deg": 8.0 + k_aux * 7.0,
        })
        gears.append({
            "id": f"g_bayR_aux{k_aux}", "zone": "chassis_bays", "style": "spoked_6", "heavy_drum": True,
            "module": 122.0, "teeth": 56, "thickness_mm": 860.0,
            "center_m": [22.15, 7.85, z_aux], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -sgn_aux, "phase_deg": 8.0 + k_aux * 7.0,
        })

    gears.extend([
        {
            "id": "g_prow_flywheel", "zone": "chassis_bays", "style": "spoked_8", "heavy_drum": True,
            "module": 128.0, "teeth": 70, "thickness_mm": 1040.0,
            "center_m": [19.90, -19.90, -3.70], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +1, "phase_deg": 0.0,
        },
        {
            "id": "g_prow_upper", "zone": "chassis_bays", "style": "floral_6", "heavy_drum": True,
            "module": 122.0, "teeth": 64, "thickness_mm": 920.0,
            "center_m": [19.90, -19.90, -1.95], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 7.0,
        },
        {
            "id": "g_cabinet_dial", "zone": "chassis_bays", "style": "floral_6",
            "module": 72.0, "teeth": 42, "thickness_mm": 180.0,
            "center_m": [21.10, -21.10, Z_DECK + 1.18], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +1, "phase_deg": 5.0,
        },
        {
            "id": "g_corner_W", "zone": "chassis_bays", "style": "spoked_6", "heavy_drum": True,
            "module": 84.0, "teeth": 40, "thickness_mm": 480.0,
            "center_m": [-25.60, -25.60, -2.55], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +2, "phase_deg": 8.0,
        },
        {
            "id": "g_corner_E", "zone": "chassis_bays", "style": "spoked_6", "heavy_drum": True,
            "module": 84.0, "teeth": 40, "thickness_mm": 480.0,
            "center_m": [25.60, 25.60, -2.55], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -2, "phase_deg": 8.0,
        },
    ])

    # --- VÙNG 2: `scissor_lift` (6 bánh răng dẫn động 4 trục vít me & gầm Cụm Đền Trái nhấp nhô ±1,12 m = 2,24 m!) ---
    screw_xs = [-20.8, -14.8, -8.8, -3.2]
    lead_screws = []
    for i, sx_l in enumerate(screw_xs):
        sgn = +2 if (i % 2 == 0) else -2
        gears.append({
            "id": f"g_scissor_drive_{i}", "zone": "scissor_lift", "style": "spoked_6", "chunky_stair_gear": True,
            "module": 74.0, "teeth": 40, "thickness_mm": 420.0,
            "center_m": [sx_l, -21.60, Z_DECK + 0.68], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": sgn, "phase_deg": i * 11.0,
        })
        lead_screws.append({
            "id": f"CW_lead_screw_{i}",
            "base_m": [sx_l, -21.60, Z_DECK + 1.14],
            "length_m": round(22.05 - (Z_DECK + 1.14), 3),
            "turns_per_idle": sgn,
        })
    gears.extend([
        {
            "id": "g_left_under_W", "zone": "scissor_lift", "style": "spoked_8", "heavy_drum": True,
            "module": 86.0, "teeth": 58, "thickness_mm": 440.0,
            "center_m": [-18.40, -14.00, mcs.Z_LEFT_CW - 2.55], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +1, "phase_deg": 4.0,
        },
        {
            "id": "g_left_under_E", "zone": "scissor_lift", "style": "floral_6", "heavy_drum": True,
            "module": 86.0, "teeth": 54, "thickness_mm": 440.0,
            "center_m": [-8.80, -14.00, mcs.Z_LEFT_CW - 2.55], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 12.0,
        },
    ])

    # --- VÙNG 3: `lower_shrine_turntable` (3 TẦNG BÁNH RĂNG CÙNG CAO ĐỘ ĂN KHỚP TRỰC TIẾP `48T ↔ 48T` GIỮA 2 TRỤC + 1 VÀNH HÀNH TINH = 7) ---
    d_ls = math.hypot(20.60 - 16.50, -8.40 - (-12.80))
    mod_ls = round(d_ls * 1000.0 / 48.0, 4)  # 125.2948 mm -> r_p1 + r_p2 = 6.01415 m khớp tuyệt đối 0.000 mm!
    alpha_ls = math.degrees(math.atan2(-8.40 - (-12.80), 20.60 - 16.50))
    for k_t, (z_ls, sgn_ls) in enumerate([
        (Z_DECK + 1.50, +2),
        (Z_DECK + 3.35, -2),
        (Z_DECK + 5.20, +2),
    ]):
        ph_f = round(k_t * 5.0, 3)
        ph_r = round(((180.0 + alpha_ls) - (alpha_ls - ph_f) + 180.0 / 48.0) % (360.0 / 48.0), 3)
        gears.append({
            "id": f"g_lowshrine_front_{k_t}", "zone": "lower_shrine_turntable", "style": "ring_hollow",
            "module": mod_ls, "teeth": 48, "inner_bore_m": 0.62, "thickness_mm": 480.0,
            "center_m": [16.50, -12.80, round(z_ls, 2)], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": sgn_ls, "phase_deg": ph_f,
        })
        gears.append({
            "id": f"g_lowshrine_rear_{k_t}", "zone": "lower_shrine_turntable", "style": "ring_hollow",
            "module": mod_ls, "teeth": 48, "inner_bore_m": 0.62, "thickness_mm": 480.0,
            "center_m": [20.60, -8.40, round(z_ls, 2)], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -sgn_ls, "phase_deg": ph_r,
        })
    ls_x, ls_y = mcs.LOWER_SHRINE_C_CW
    gears.append({
        "id": "g_spire_ring_LS", "zone": "lower_shrine_turntable", "style": "ring_hollow",
        "module": 58.0, "teeth": 78, "inner_bore_m": 1.96, "thickness_mm": 205.0,
        "center_m": [round(ls_x + 0.05, 2), round(ls_y + 1.30, 2), round((mcs.Z_LOWER_CW - 0.10) + 10.20 * 0.62, 2)],
        "axis": [0.0, 0.0, 1.0],
        "turns_per_idle": -2, "phase_deg": 0.0,
        "cornice_radius_m": 1.90,
    })

    # --- VÙNG 4: `cliff_gorge_train` (TRUYỀN ĐỘNG LIỀN MẠCH 100% ĂN KHỚP RĂNG-VÀO-RÃNH: THANG CUỐN HẠ E1/E2 -> RÒNG RỌC GHẾ XÍCH ĐU -> THANG CUỐN THƯỢNG E3/E4!) ---
    def _make_kinematic_child(
        gid: str,
        g_parent: dict,
        z_child: int,
        world_dir: tuple[float, float, float],
        style: str = "spoked_6",
        thk_mm: float = 700.0,
    ) -> dict:
        ax = g_parent["axis"]
        M_ax = gk.axis_matrix(ax)
        ux = Vector((M_ax[0][0], M_ax[1][0], M_ax[2][0]))
        uy = Vector((M_ax[0][1], M_ax[1][1], M_ax[2][1]))
        wd = Vector(world_dir)
        # Chiếu hướng mong muốn lên mặt phẳng bánh răng (ux, uy) chuẩn trực giao
        ca_raw = wd.dot(ux)
        sa_raw = wd.dot(uy)
        alpha_rad = math.atan2(sa_raw, ca_raw)
        alpha_deg = math.degrees(alpha_rad)

        m_val = float(g_parent["module"])
        z_par = int(g_parent["teeth"])
        d_m = 0.5 * m_val * (z_par + z_child) * MM
        p_par = Vector(g_parent["center_m"])
        p_ch = p_par + d_m * (math.cos(alpha_rad) * ux + math.sin(alpha_rad) * uy)

        turns_par = int(g_parent["turns_per_idle"])
        assert (z_par * turns_par) % z_child == 0, f"Tỷ số răng không nguyên: {z_par}*{turns_par} / {z_child}"
        turns_ch = -(z_par * turns_par) // z_child
        ph_par = float(g_parent.get("phase_deg", 0.0))
        ph_ch = ((180.0 + alpha_deg) - (z_par / float(z_child)) * (alpha_deg - ph_par) + 180.0 / float(z_child)) % (360.0 / float(z_child))
        return {
            "id": gid, "zone": "cliff_gorge_train", "style": style, "chunky_stair_gear": True,
            "module": m_val, "teeth": z_child, "thickness_mm": thk_mm,
            "center_m": [round(p_ch.x, 4), round(p_ch.y, 4), round(p_ch.z, 4)],
            "axis": list(ax),
            "turns_per_idle": turns_ch, "phase_deg": round(ph_ch, 3),
        }

    def _phase_for_placed_child(g_parent: dict, p_ch_vec: Vector, z_child: int) -> tuple[int, float]:
        M_ax = gk.axis_matrix(g_parent["axis"])
        ux = Vector((M_ax[0][0], M_ax[1][0], M_ax[2][0]))
        uy = Vector((M_ax[0][1], M_ax[1][1], M_ax[2][1]))
        dv = p_ch_vec - Vector(g_parent["center_m"])
        alpha_deg = math.degrees(math.atan2(dv.dot(uy), dv.dot(ux)))
        z_par = int(g_parent["teeth"])
        turns_par = int(g_parent["turns_per_idle"])
        turns_ch = -(z_par * turns_par) // z_child
        ph_par = float(g_parent.get("phase_deg", 0.0))
        ph_ch = ((180.0 + alpha_deg) - (z_par / float(z_child)) * (alpha_deg - ph_par) + 180.0 / float(z_child)) % (360.0 / float(z_child))
        return turns_ch, round(ph_ch, 3)

    # 1. Cặp bánh răng truyền động sát hông Thang cuốn Hạ E1 (m = 64 mm, 36T ↔ 24T, 144 răng/chu kỳ)
    g_e1_head = {
        "id": "g_e1_head", "zone": "cliff_gorge_train", "style": "spoked_6", "chunky_stair_gear": True,
        "module": 64.0, "teeth": 36, "thickness_mm": 600.0,
        "center_m": [10.65, -21.90, 8.15], "axis": [0.0, -1.0, 0.0],
        "turns_per_idle": +4, "phase_deg": 2.0,
    }
    g_e1_tail = _make_kinematic_child("g_e1_tail", g_e1_head, 24, (-0.95, 0.0, +0.30), style="floral_6", thk_mm=600.0)

    # 2. Chuỗi 3 bánh răng truyền động dọc sườn Thang cuốn Hạ E2 lên Sân Miếu Thấp (m = 68 mm, 24T ↔ 36T ↔ 24T)
    g_e2_0 = {
        "id": "g_e2_0", "zone": "cliff_gorge_train", "style": "floral_6", "chunky_stair_gear": True,
        "module": 68.0, "teeth": 24, "thickness_mm": 580.0,
        "center_m": [12.68, -21.10, 8.60], "axis": [1.0, 0.0, 0.0],
        "turns_per_idle": +6, "phase_deg": 3.0,
    }
    g_e2_1 = _make_kinematic_child("g_e2_1", g_e2_0, 36, (0.0, +0.894, +0.447), style="spoked_6", thk_mm=600.0)
    g_e2_2 = _make_kinematic_child("g_e2_2", g_e2_1, 24, (0.0, +0.894, +0.447), style="floral_6", thk_mm=580.0)

    # 3. Chuỗi 4 bánh răng ăn khớp thẳng hàng dưới bụng Thang cuốn Thượng E3 vuông góc 90° (`x = 3,30 m`, `m = 72 mm`, `36T ↔ 24T ↔ 36T ↔ 24T`)
    g_e3_0 = {
        "id": "g_e3_0", "zone": "cliff_gorge_train", "style": "spoked_6", "chunky_stair_gear": True,
        "module": 72.0, "teeth": 36, "thickness_mm": 620.0,
        "center_m": [mcs.X_E3_CW, -12.35, 23.95], "axis": [1.0, 0.0, 0.0],
        "turns_per_idle": +4, "phase_deg": 4.0,
    }
    g_e3_1 = _make_kinematic_child("g_e3_1", g_e3_0, 24, (0.0, +0.6046, +0.7965), style="floral_6", thk_mm=600.0)
    g_e3_2 = _make_kinematic_child("g_e3_2", g_e3_1, 36, (0.0, +0.6046, +0.7965), style="spoked_6", thk_mm=620.0)
    g_e3_3 = _make_kinematic_child("g_e3_3", g_e3_2, 24, (0.0, +0.6046, +0.7965), style="floral_6", thk_mm=600.0)

    # 4. Dàn 8 đại bánh răng đồng phẳng vách núi `y = -6.10` (`m = 84 mm`, họ `144` răng/idle: `48T×3 = 36T×4 = 24T×6`)
    #    nằm gọn phía sau Tháp Bàn Nâng Đứng (`x ∈ [5.6, 11.7]`, hoàn toàn tách rời khỏi Thang cuốn Thượng E3 `x = 3.30` -> `0` cắt chéo!)
    y_wall = -6.10
    g_gc_0 = {
        "id": "g_gorge_chain_0", "zone": "cliff_gorge_train", "style": "spoked_6", "chunky_stair_gear": True,
        "module": 84.0, "teeth": 36, "thickness_mm": 720.0,
        "center_m": [7.80, y_wall, 9.40], "axis": [0.0, -1.0, 0.0],
        "turns_per_idle": +4, "phase_deg": 0.0,
    }
    g_gc_1 = _make_kinematic_child("g_gorge_chain_1", g_gc_0, 48, (+0.480, 0.0, +0.877), style="spoked_8", thk_mm=740.0)
    g_gc_2 = _make_kinematic_child("g_gorge_chain_2", g_gc_1, 36, (-0.520, 0.0, +0.854), style="floral_6", thk_mm=720.0)
    g_gc_3 = _make_kinematic_child("g_gorge_chain_3", g_gc_2, 48, (+0.550, 0.0, +0.835), style="spoked_8", thk_mm=740.0)
    g_gc_4 = _make_kinematic_child("g_gorge_chain_4", g_gc_3, 48, (-0.480, 0.0, +0.877), style="floral_6", thk_mm=740.0)
    g_gc_br = _make_kinematic_child("g_gorge_chain_branch", g_gc_4, 24, (+0.985, 0.0, +0.170), style="spoked_6", thk_mm=680.0)
    g_gc_5 = _make_kinematic_child("g_gorge_chain_5", g_gc_4, 36, (+0.380, 0.0, +0.925), style="spoked_6", thk_mm=720.0)
    g_gc_6 = _make_kinematic_child("g_gorge_chain_6", g_gc_5, 48, (-0.360, 0.0, +0.933), style="spoked_8", thk_mm=740.0)

    gears.extend([
        g_e1_head, g_e1_tail,
        g_e2_0, g_e2_1, g_e2_2,
        g_e3_0, g_e3_1, g_e3_2, g_e3_3,
        g_gc_0, g_gc_1, g_gc_2, g_gc_3, g_gc_4, g_gc_br, g_gc_5, g_gc_6,
    ])

    # --- VÙNG 5: `vedic_palace_shikharas` (13 vành bánh răng hành tinh ôm khít thân tháp `r_mesh + 5 cm`, `0` khe hở khí!) ---
    # Số đo r_max_local chính xác từ e4br_spire_hi/lo (sxy = w / 0.62, đặt tại zc - 0.03*sh):
    #   frac_world = 0.14 (tức frac_mesh = 0.17) -> r_mesh = 0.296 * (w / 0.62) = 0.4774 * w
    #   frac_world = 0.35 (tức frac_mesh = 0.38) -> r_mesh = 0.265 * (w / 0.62) = 0.4274 * w
    #   frac_world = 0.62 (tức frac_mesh = 0.65) -> r_mesh = 0.188 * (w / 0.62) = 0.3032 * w
    _, _, s1_x, s1_y, s1_zfl, s1_wh, s1_sh, s1_sw, *_ = mcs.SHIKHARA_SPECS[0]
    s1_zc = s1_zfl + s1_wh
    r_s1_f14 = 0.478 * s1_sw
    r_s1_f35 = 0.428 * s1_sw
    r_s1_f62 = 0.304 * s1_sw

    def _snug_ring_entry(gid: str, cx: float, cy: float, cz: float, r_body: float, mod_mm: float, turns: int, phase: float) -> dict:
        r_bore = round(r_body + 0.055, 3)
        target_pitch_r = r_bore + 2.35 * mod_mm * MM
        teeth = int(round((2.0 * target_pitch_r) / (mod_mm * MM)))
        if teeth % 2 == 1:
            teeth += 1
        return {
            "id": gid, "zone": "vedic_palace_shikharas", "style": "ring_hollow",
            "module": mod_mm, "teeth": teeth, "inner_bore_m": r_bore, "thickness_mm": 235.0,
            "center_m": [cx, cy, round(cz, 2)], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": turns, "phase_deg": phase,
            "cornice_radius_m": round(r_body, 3),
        }

    gears.extend([
        _snug_ring_entry("g_s1_podium_ring", s1_x, s1_y, s1_zc + s1_sh * 0.14, r_s1_f14, 88.0, +1, 0.0),
        _snug_ring_entry("g_s1_waist_ring",  s1_x, s1_y, s1_zc + s1_sh * 0.36, r_s1_f35, 84.0, -1, 4.0),
        _snug_ring_entry("g_s1_neck_ring",   s1_x, s1_y, s1_zc + s1_sh * 0.62, r_s1_f62, 76.0, +1, 9.0),
    ])

    for sp_id, _idx, sx, sy, zfl, wh, sh, sw, _hi, r_turns, _at in mcs.SHIKHARA_SPECS[1:]:
        zc_i = zfl + wh
        r_body_i = 0.428 * sw
        mod_i = 64.0 if sw >= 4.6 else 56.0
        gears.append(_snug_ring_entry(f"g_spire_ring_{sp_id}", sx, sy, zc_i + sh * 0.35, r_body_i, mod_i, r_turns, 5.0))

    mx, my = mcs.MANDAPA_C_CW
    gears.append(_snug_ring_entry("g_mandapa_crown_ring", mx, my, mcs.Z_SUMMIT_CW + 8.15, 1.48, 58.0, +1, 7.0))

    tx, ty, _ = mcs.FRONT_TOWER_CW
    r_ft_ch = 0.5 * 3.50 * math.sqrt(2.0)
    gears.append(_snug_ring_entry("g_front_tower_ring", tx, ty, mcs.Z_FORE_CW + 2.55 + 2.65, r_ft_ch + 0.08, 64.0, -1, 3.0))

    kalasha_augers = [
        {"id": f"CW_kalasha_auger_{sp_id}", "tower": sp_id, "turns_per_idle": aug_t}
        for sp_id, _idx, _x, _y, _zf, _wh, _sh, _sw, _hi, _rt, aug_t in mcs.SHIKHARA_SPECS
    ]
    kalasha_augers.append({"id": "CW_kalasha_auger_LS", "tower": "LS", "turns_per_idle": +2})
    kalasha_augers.append({"id": "CW_kalasha_auger_mandapa", "tower": "mandapa_0", "turns_per_idle": -2})

    return {
        "schema_version": "2.0",
        "mode": "horological_idle",
        "slug": SLUG,
        "title_vi": "Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà — Bản Cơ Khí Vành Hành Tinh Shikhara & Chóp Kalasha Thiên Văn (v2)",
        "idle_duration_sec": 16.0,
        "fps": 24,
        "gears": gears,
        "kalasha_augers": kalasha_augers,
        "lead_screws": lead_screws,
        "scissor_bobbing": {
            "mover_node": "CW_left_platform_mover",
            "amp_m": 1.35,
            "stroke_peak_to_peak_m": 2.70,
            "cycles_per_idle": 4,
        },
        "vertical_platform_elevator": {
            "platform_node": "CW_vertical_lift_platform",
            "counterweight_node": "CW_lift_counterweight",
            "portal_node": "CW_palace_arrival_portico",
            "z_bottom_m": mcs.Z_LIFT_BOT,
            "z_top_m": mcs.Z_LIFT_TOP,
            "stroke_m": round(mcs.Z_LIFT_TOP - mcs.Z_LIFT_BOT, 2),
            "orthogonal_90deg_routing": True,
        },
        "oscillations": [
            {
                "part": "CW_pendulum",
                "pivot_m": [21.30, -21.30, 5.35],
                "axis": [0.70711, -0.70711, 0.0],
                "amp_deg": 9.5,
                "cycles_per_idle": 8,
            }
        ],
        "vedic_superstructure": {
            "closed_shikhara_form": True,
            "zero_blooming_petals": True,
            "zero_forced_crystals": True,
            "shikhara_count": 12,
            "chhatri_count": 8,
            "mandapa_count": 4,
            "amalaka_dome_count": 5,
        },
    }


# ---------------- 1. Bảng Vật Liệu Kim Khí Chế Tác Đồng Hồ Sáng Rõ (`metallic = 0.70..0.82 <= 0.90`) ----------------

def _build_horological_window_mat(mat_name: str = "CW_window_warm", emit_strength: float = 0.36) -> bpy.types.Material:
    emit_strength = min(float(emit_strength), 0.46)
    tdir = kit.POLY_DIR / "textures" / "metal_plate_02"
    res = 512
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rough = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, res, dtype=np.float32), np.linspace(0.0, 1.0, res, dtype=np.float32), indexing="ij")
    pane_x = np.minimum((xx * 4.0) % 1.0, 1.0 - ((xx * 4.0) % 1.0))
    pane_y = np.minimum((yy * 4.0) % 1.0, 1.0 - ((yy * 4.0) % 1.0))
    brass_mask = ((pane_x < 0.05) | (pane_y < 0.05)).astype(np.float32)
    glow = np.exp(-(((xx - 0.5) / 0.45) ** 2 + ((yy - 0.44) / 0.48) ** 2))
    mottle = 0.88 + 0.22 * (diff[:, :, 0] - float(np.mean(diff[:, :, 0])))

    warm_hi = np.array([0.95, 0.68, 0.24], dtype=np.float32)
    warm_lo = np.array([0.52, 0.30, 0.10], dtype=np.float32)
    brass_col = np.array([0.65, 0.46, 0.17], dtype=np.float32)

    glass = (warm_lo[None, None, :] * (1.0 - 0.65 * glow[:, :, None]) + warm_hi[None, None, :] * (0.65 * glow[:, :, None])) * mottle[:, :, None]
    col = np.clip(glass * (1.0 - brass_mask[:, :, None]) + brass_col[None, None, :] * brass_mask[:, :, None], 0.03, 1.0)
    emit_arr = np.clip(glass * (1.0 - 0.90 * brass_mask[:, :, None]), 0.0, 1.0)

    ao = 1.0 - 0.26 * brass_mask[:, :, None]
    r_val = np.clip(0.18 + 0.24 * rough + 0.18 * brass_mask[:, :, None], 0.14, 0.75)
    met = 0.10 + 0.65 * brass_mask[:, :, None]
    orm = np.concatenate([ao, r_val, met], axis=2).astype(np.float32)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    emit_img = kit.save_np_img(emit_arr, kit.BAKED_DIR / f"{mat_name}_emit.jpg", is_data=False)
    return kit.make_principled_gltf_material(
        mat_name, col_img, orm_img, nor_img, normal_strength=0.55, emit_img=emit_img, emit_strength=emit_strength
    )


def _build_frosted_cabinet_glass_mat(mat_name: str = "CW_frosted_glass") -> bpy.types.Material:
    tdir = kit.POLY_DIR / "textures" / "painted_plaster_wall"
    res = 256
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    mottle = 0.92 + 0.12 * (diff[:, :, 0:1] - float(np.mean(diff[:, :, 0])))
    col = np.clip(np.array([0.82, 0.87, 0.91], dtype=np.float32)[None, None, :] * mottle, 0.4, 1.0)
    ao = np.ones((res, res, 1), dtype=np.float32)
    r_val = np.full((res, res, 1), 0.20, dtype=np.float32)
    met = np.full((res, res, 1), 0.10, dtype=np.float32)
    orm = np.concatenate([ao, r_val, met], axis=2)
    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    mat = kit.make_principled_gltf_material(mat_name, col_img, orm_img, nor_img, normal_strength=0.20)
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = 0.48
    return mat


def _build_brushed_metal_mat(mat_name: str, base_rgb: tuple[float, float, float], metallic: float, rough_val: float) -> bpy.types.Material:
    res = 512
    rng = np.random.default_rng(abs(hash(mat_name)) % (2 ** 31))
    streaks_h = rng.normal(0.0, 1.0, (res, 32)).astype(np.float32)
    streaks_h = np.repeat(streaks_h, res // 32, axis=1)
    streaks_h = mcs._box_blur_2d(streaks_h, 3)
    grain = 1.0 + 0.06 * np.clip(streaks_h, -1.8, 1.8)[:, :, None]

    col = np.clip(np.array(base_rgb, dtype=np.float32)[None, None, :] * grain, 0.02, 1.0)
    ao = np.full((res, res, 1), 0.96, dtype=np.float32)
    r_arr = np.clip(np.full((res, res, 1), rough_val, dtype=np.float32) * (1.0 - 0.12 * (grain - 1.0)), 0.15, 0.65)
    m_arr = np.full((res, res, 1), metallic, dtype=np.float32)
    orm = np.concatenate([ao, r_arr, m_arr], axis=2).astype(np.float32)

    gy = np.gradient(streaks_h, axis=0) * 0.26
    gx = np.gradient(streaks_h, axis=1) * 0.10
    nor = np.stack([0.5 - 0.5 * gx, 0.5 - 0.5 * gy, np.ones_like(gx)], axis=2)
    nor /= np.linalg.norm(nor * 2.0 - 1.0, axis=2, keepdims=True) + 1e-6
    nor = np.clip(0.5 + 0.5 * nor, 0.0, 1.0).astype(np.float32)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    return kit.make_principled_gltf_material(mat_name, col_img, orm_img, nor_img, normal_strength=0.35)


def build_horological_materials() -> dict[str, bpy.types.Material]:
    ph = kit.build_polyhaven_gltf_material
    return {
        "gunmetal": _build_brushed_metal_mat("CW_gunmetal_steel", (0.12, 0.13, 0.15), metallic=0.74, rough_val=0.40),
        "steel_deck": _build_brushed_metal_mat("CW_steel_deck", (0.31, 0.325, 0.35), metallic=0.72, rough_val=0.36),
        "steel_bright": _build_brushed_metal_mat("CW_steel_bright", (0.74, 0.78, 0.84), metallic=0.80, rough_val=0.22),
        "silver_facet_hi": _build_brushed_metal_mat("CW_silver_facet_hi", (0.80, 0.84, 0.89), metallic=0.80, rough_val=0.22),
        "silver_facet_mid": _build_brushed_metal_mat("CW_silver_facet_mid", (0.50, 0.55, 0.62), metallic=0.78, rough_val=0.29),
        "silver_facet_dark": _build_brushed_metal_mat("CW_silver_facet_dark", (0.28, 0.32, 0.38), metallic=0.77, rough_val=0.35),
        "blued_armor_roof": _build_brushed_metal_mat("CW_blued_armor_roof", (0.18, 0.22, 0.28), metallic=0.76, rough_val=0.32),
        "brass_gold": ph(
            "CW_brass_gold", "rusty_metal_03",
            base_override_linear=(0.92, 0.69, 0.26), metallic=0.80,
            rough_scale=0.28, rough_bias=0.03, contrast=1.14, ao_strength=0.40, res=1024,
        ),
        "brass_warm": ph(
            "CW_brass_warm", "rusty_metal_03",
            base_override_linear=(0.74, 0.54, 0.22), metallic=0.76,
            rough_scale=0.33, rough_bias=0.04, contrast=1.16, ao_strength=0.44, res=512,
        ),
        "aged_bronze": ph(
            "CW_aged_bronze", "rusty_metal_04",
            base_override_linear=(0.45, 0.34, 0.18), metallic=0.74,
            rough_scale=0.38, rough_bias=0.04, contrast=1.18, ao_strength=0.48, res=512,
        ),
        "copper_pipe": _build_brushed_metal_mat("CW_copper_pipe", (0.84, 0.41, 0.20), metallic=0.80, rough_val=0.26),
        "portal_dark": _build_brushed_metal_mat("CW_portal_dark", (0.04, 0.045, 0.055), metallic=0.25, rough_val=0.82),
        "window_warm": _build_horological_window_mat("CW_window_warm", emit_strength=0.36),
        "frosted_glass": _build_frosted_cabinet_glass_mat("CW_frosted_glass"),
    }


# ---------------- 2. Hộp Bệ Thép Than Gunmetal 2 Khoang Hở, Xi-lanh Ống Xếp Đồng & Tủ Kính Bát Giác ----------------

def _octagon_xy(h: float, ch_f: float, ch_s: float) -> list[tuple[float, float]]:
    return [
        (-h + ch_s, -h),
        (h - ch_f, -h),
        (h, -h + ch_f),
        (h, h - ch_s),
        (h - ch_s, h),
        (-h + ch_s, h),
        (-h, h - ch_s),
        (-h, -h + ch_s),
    ]


def _ring_strip_extrude(
    bm: bmesh.types.BMesh,
    p_out: list[tuple[float, float]],
    p_in: list[tuple[float, float]],
    z0: float,
    z1: float,
    mat_side: int,
    mat_cap: int,
) -> None:
    n = len(p_out)
    bo = [bm.verts.new((x, y, z0)) for x, y in p_out]
    to = [bm.verts.new((x, y, z1)) for x, y in p_out]
    bi = [bm.verts.new((x, y, z0)) for x, y in p_in]
    ti = [bm.verts.new((x, y, z1)) for x, y in p_in]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bo[i], bo[j], to[j], to[i])).material_index = mat_side
        bm.faces.new((bi[j], bi[i], ti[i], ti[j])).material_index = mat_side
        bm.faces.new((to[i], to[j], ti[j], ti[i])).material_index = mat_cap
        bm.faces.new((bi[j], bi[i], bo[i], bo[j])).material_index = mat_cap


def build_chassis_cabinet_and_conduits(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    mat_ch = ["gunmetal", "steel_deck", "aged_bronze", "brass_warm", "steel_bright", "copper_pipe"]
    bm = bmesh.new()

    p_bot_lip = _octagon_xy(H_C + 0.36, CH_FRONT + 0.14, CH_SIDE + 0.14)
    mcs.add_disjoint_prism_extrusion(bm, Matrix.Identity(4), p_bot_lip, Z_BOT, Z_BOT + 0.52, mat_side=2, mat_cap=0)
    p_bot_core = _octagon_xy(H_C - 0.04, CH_FRONT, CH_SIDE)
    mcs.add_disjoint_prism_extrusion(bm, Matrix.Identity(4), p_bot_core, Z_BOT + 0.54, Z_BOT + 1.05, mat_side=0, mat_cap=0)

    p_top_out = _octagon_xy(H_C + 0.32, CH_FRONT + 0.12, CH_SIDE + 0.12)
    p_top_in = _octagon_xy(16.80, 3.60, 2.10)
    _ring_strip_extrude(bm, p_top_out, p_top_in, Z_DECK - 0.72, Z_DECK, mat_side=2, mat_cap=1)
    p_rim_in = _octagon_xy(H_C - 0.78, CH_FRONT - 0.30, CH_SIDE - 0.24)
    _ring_strip_extrude(bm, _octagon_xy(H_C + 0.38, CH_FRONT + 0.14, CH_SIDE + 0.14), p_rim_in, Z_DECK - 0.26, Z_DECK + 0.04, mat_side=3, mat_cap=2)

    z_wall_mid = 0.5 * (Z_BOT + 1.08 + Z_DECK - 0.75)
    h_wall = (Z_DECK - 0.75) - (Z_BOT + 1.08)
    mcs.add_disjoint_box(bm, (-27.95, 2.0, z_wall_mid), (1.10, 48.0, h_wall), 0)
    mcs.add_disjoint_box(bm, (2.0, 27.95, z_wall_mid), (48.0, 1.10, h_wall), 0)
    # Lùi vách ngăn hậu sâu vào lòng bệ (-11.80 / +11.80) và thu gọn vách chéo (13.6, -13.6) để chứa trọn chồng đại bánh răng Ø 14,22 m!
    mcs.add_disjoint_box(bm, (-1.0, -11.80, z_wall_mid), (23.5, 0.70, h_wall), 0)
    mcs.add_disjoint_box(bm, (11.80, 1.0, z_wall_mid), (0.70, 23.5, h_wall), 0)
    mcs.add_disjoint_box(bm, (13.6, -13.6, z_wall_mid), (0.70, 8.6, h_wall), 0, rot_xyz=(0.0, 0.0, math.radians(-45.0)))

    # SỬA VÒNG v2: Trụ tường mặt tiền bằng THÉP THAN GUNMETAL SẪM (mat 0) kèm nẹp viền đồng cổ mảnh (mat 2/3) đúng 1:1 ảnh Concept c1!
    pilasters = [
        ((16.10, -27.95), (4.5, 1.55)),
        ((27.95, -16.10), (1.55, 4.5)),
        ((-18.40, -27.95), (7.2, 1.55)),
        ((27.95, 18.40), (1.55, 7.2)),
    ]
    for (px, py), (sx, sy) in pilasters:
        mcs.add_disjoint_box(bm, (px, py, z_wall_mid), (sx, sy, h_wall), 0)
        # Chỉ bo gờ nẹp đồng mảnh ở đỉnh & chân trụ, giữ toàn bộ mặt trụ đen gunmetal sang trọng!
        mcs.add_disjoint_box(bm, (px, py, Z_DECK - 0.96), (sx + 0.16, sy + 0.16, 0.34), 2)
        mcs.add_disjoint_box(bm, (px, py, Z_BOT + 1.26), (sx + 0.16, sy + 0.16, 0.34), 2)

    # Khung gờ đồng cổ viền quanh miệng 2 khoang máy + nẹp đứng tán đinh
    mcs.add_disjoint_box(bm, (-0.4, -28.36, Z_DECK - 1.02), (28.2, 0.68, 0.50), 2)
    mcs.add_disjoint_box(bm, (-0.4, -28.36, Z_BOT + 1.32), (28.2, 0.68, 0.48), 2)
    mcs.add_disjoint_box(bm, (-14.4, -28.36, z_wall_mid), (0.85, 0.72, h_wall), 2)
    mcs.add_disjoint_box(bm, (13.6, -28.36, z_wall_mid), (0.85, 0.72, h_wall), 2)

    mcs.add_disjoint_box(bm, (28.36, 0.4, Z_DECK - 1.02), (0.68, 28.2, 0.50), 2)
    mcs.add_disjoint_box(bm, (28.36, 0.4, Z_BOT + 1.32), (0.68, 28.2, 0.48), 2)
    mcs.add_disjoint_box(bm, (28.36, -13.6, z_wall_mid), (0.72, 0.85, h_wall), 2)
    mcs.add_disjoint_box(bm, (28.36, 14.4, z_wall_mid), (0.72, 0.85, h_wall), 2)

    # Hai xi-lanh ống xếp đồng đỏ (ribbed copper bellows) ở góc ngoài 2 khoang máy (nhường không gian cho cụm bánh phụ 3 tầng Ø 7,08 m!)
    for bx_c, by_c in ((-13.15, -24.20), (24.20, 13.15)):
        mcs.add_closed_lathe(
            bm, Matrix.Translation((bx_c, by_c, Z_BOT + 1.20)),
            [
                (0.0, 0.0), (1.28, 0.0), (1.36, 0.85), (1.08, 1.15),
                (1.38, 1.75), (1.38, 2.65), (1.08, 2.95), (1.38, 3.65),
                (1.38, 4.65), (1.10, 5.05), (1.34, 6.15), (1.34, 8.85), (0.0, 8.85),
            ],
            22, 5, smooth=True,
        )

    # Hai trụ con tiện đồng đứng trong hốc vát góc trái (-25.6, -25.6) & góc phải (+25.6, +25.6) (đặt trên bánh răng góc dày 480 mm!)
    for cx_c, cy_c in ((-25.60, -25.60), (25.60, 25.60)):
        mcs.add_closed_lathe(
            bm, Matrix.Translation((cx_c, cy_c, -1.65)),
            [(0.0, 0.0), (0.85, 0.0), (1.05, 0.55), (0.72, 1.15), (0.96, 4.95), (1.12, 6.55), (0.0, 7.25)],
            18, 3, smooth=True,
        )

    for sc_t in np.linspace(-22.5, 18.5, 11):
        for px_s, py_s in ((float(sc_t), -27.95), (27.95, -float(sc_t))):
            mcs.add_closed_lathe(
                bm, Matrix.Translation((px_s, py_s, Z_DECK + 0.04)),
                [(0.0, 0.0), (0.20, 0.0), (0.20, 0.08), (0.14, 0.14), (0.0, 0.14)],
                10, 4, smooth=True,
            )

    mcs.finalize_bmesh_object(scene, mats_dict, bm, mat_ch, "CW_chassis_body", mon, uv_scale=0.25, merge_verts=False)

    # Cụm 3 đường ống thủy lực đồng đỏ chữ U (`y = -28.38` & `x = +28.38` -> cách bánh răng g_bay r_out=4.53 tại -23.35 tới 0.50 m!)
    bm_cp = bmesh.new()
    for _idx_p, (inset, z_p, r_p) in enumerate([(0.0, Z_BOT + 1.88, 0.24), (0.64, Z_BOT + 2.48, 0.22), (1.28, Z_BOT + 3.08, 0.20)]):
        x0_l, x1_l = -13.4 + inset, 12.6 - inset
        y_l = -28.38
        mcs.add_u_pipe_bm(
            bm_cp,
            [(x0_l, y_l, Z_DECK - 1.35), (x0_l, y_l, z_p + 0.55), (x0_l + 0.55, y_l, z_p),
             (x1_l - 0.55, y_l, z_p), (x1_l, y_l, z_p + 0.55), (x1_l, y_l, Z_DECK - 1.35)],
            radius=r_p, mat_idx=0,
        )
        y0_r, y1_r = -12.6 + inset, 13.4 - inset
        x_r = 28.38
        mcs.add_u_pipe_bm(
            bm_cp,
            [(x_r, y0_r, Z_DECK - 1.35), (x_r, y0_r, z_p + 0.55), (x_r, y0_r + 0.55, z_p),
             (x_r, y1_r - 0.55, z_p), (x_r, y1_r, z_p + 0.55), (x_r, y1_r, Z_DECK - 1.35)],
            radius=r_p, mat_idx=0,
        )
    mcs.finalize_bmesh_object(scene, mats_dict, bm_cp, ["copper_pipe"], "CW_copper_conduits", mon, uv_scale=0.60, merge_verts=False)

    bm_plq = bmesh.new()
    for px_q, py_q, rz_q in [
        (16.10, -28.80, 0.0),
        (-16.80, -28.80, 0.0),
        (28.80, -16.10, math.pi * 0.5),
        (28.80, 16.80, math.pi * 0.5),
    ]:
        mcs.add_disjoint_box(bm_plq, (px_q, py_q, 0.40), (2.40, 0.12, 1.65), 0, rot_xyz=(0.0, 0.0, rz_q))
    mcs.finalize_bmesh_object(scene, mats_dict, bm_plq, ["aged_bronze"], "CW_blank_plaques", mon, uv_scale=0.50, merge_verts=False)

    cx_cab, cy_cab = 21.10, -21.10
    bm_cab = bmesh.new()
    mat_cab = ["brass_warm", "aged_bronze", "frosted_glass"]
    r_cab_out = 3.25
    r_cab_in = 2.55
    p_cab_base = [(cx_cab + (r_cab_out + 0.35) * math.cos(math.radians(22.5 + 45 * k)),
                   cy_cab + (r_cab_out + 0.35) * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    mcs.add_disjoint_prism_extrusion(bm_cab, Matrix.Identity(4), p_cab_base, Z_DECK + 0.02, Z_DECK + 0.44, mat_side=1, mat_cap=0)

    p_co = [(cx_cab + r_cab_out * math.cos(math.radians(22.5 + 45 * k)),
             cy_cab + r_cab_out * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    p_ci = [(cx_cab + r_cab_in * math.cos(math.radians(22.5 + 45 * k)),
             cy_cab + r_cab_in * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    _ring_strip_extrude(bm_cab, p_co, p_ci, Z_DECK + 1.92, Z_DECK + 2.34, mat_side=0, mat_cap=0)

    for k in range(8):
        kn = (k + 1) % 8
        mx_k, my_k = p_co[k]
        mcs.add_disjoint_box(bm_cab, (mx_k, my_k, Z_DECK + 1.18), (0.34, 0.34, 1.44), 0, rot_xyz=(0.0, 0.0, math.radians(22.5 + 45 * k)))
        gx_mid = 0.5 * (p_co[k][0] + p_co[kn][0]) * 0.96 + cx_cab * 0.04
        gy_mid = 0.5 * (p_co[k][1] + p_co[kn][1]) * 0.96 + cy_cab * 0.04
        w_pane = math.hypot(p_co[kn][0] - p_co[k][0], p_co[kn][1] - p_co[k][1]) - 0.36
        rz_pane = math.atan2(p_co[kn][1] - p_co[k][1], p_co[kn][0] - p_co[k][0])
        mcs.add_disjoint_box(bm_cab, (gx_mid, gy_mid, Z_DECK + 1.18), (w_pane, 0.10, 1.36), 2, rot_xyz=(0.0, 0.0, rz_pane))
    p_top_glass = [(cx_cab + (r_cab_in - 0.06) * math.cos(math.radians(22.5 + 45 * k)),
                    cy_cab + (r_cab_in - 0.06) * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    mcs.add_disjoint_prism_extrusion(bm_cab, Matrix.Identity(4), p_top_glass, Z_DECK + 2.12, Z_DECK + 2.22, mat_side=2, mat_cap=2)
    mcs.finalize_bmesh_object(scene, mats_dict, bm_cab, mat_cab, "CW_octagonal_glass_cabinet", mon, uv_scale=0.55, merge_verts=False)

    bm_ptr = bmesh.new()
    mcs.add_closed_lathe(
        bm_ptr, Matrix.Identity(4),
        [(0.0, 0.0), (0.34, 0.0), (0.38, 0.22), (0.18, 0.42), (0.18, 2.15), (0.32, 2.35), (0.0, 2.95)],
        12, 0, smooth=True,
    )
    mcs.add_disjoint_box(bm_ptr, (0.0, 0.0, 1.50), (1.75, 0.22, 0.18), 0)
    dial_ptr_ob = mcs.finalize_bmesh_object(
        scene, mats_dict, bm_ptr, ["brass_gold"], "CW_dial_pointer", root,
        uv_scale=0.80, location=(cx_cab, cy_cab, Z_DECK + 2.38), merge_verts=False,
    )

    # Con lắc quả nặng đồng bậc lớn sáng rõ tại hốc mũi trước (nằm trên bánh đà g_prow_flywheel z=-3.15±0.48)
    piv_p = tuple(spec["oscillations"][0]["pivot_m"])
    bm_pend = bmesh.new()
    mcs.add_disjoint_box(bm_pend, (0.0, 0.0, -2.25), (0.34, 0.34, 4.30), 1)
    mcs.add_closed_lathe(
        bm_pend,
        Matrix.Translation((0.0, 0.0, -4.65)),
        [(0.0, -0.78), (3.10, -0.72), (3.25, -0.15), (3.10, 0.42), (1.65, 0.58), (1.65, 1.25), (0.85, 1.45), (0.0, 1.55)],
        28, 0, smooth=True,
    )
    pend_ob = mcs.finalize_bmesh_object(
        scene, mats_dict, bm_pend, ["brass_warm", "steel_bright"], "CW_pendulum", root,
        uv_scale=0.55, location=piv_p, merge_verts=False,
    )

    return dial_ptr_ob, pend_ob


# ---------------- 3. Quần Phong Tuyết Sơn Meru Thép Bạc Tinh Thể Đa Diện Sắc Cạnh (`CW_meru_metal_massif` `v2`) ----------------

def _seg_ridge_z(x: np.ndarray, y: np.ndarray, a: tuple[float, float, float], b: tuple[float, float, float], slope: float) -> np.ndarray:
    ax, ay, az = a
    bx, by, bz = b
    ux, uy = bx - ax, by - ay
    L2 = ux * ux + uy * uy + 1e-9
    t = np.clip(((x - ax) * ux + (y - ay) * uy) / L2, 0.0, 1.0)
    d = np.hypot(x - ax - t * ux, y - ay - t * uy)
    return az + (bz - az) * t - slope * d


def _add_crystalline_steel_shard(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z_base: float,
    z_tip: float,
    rx: float,
    ry: float,
    rz_deg: float,
    tilt_x_deg: float,
    tilt_y_deg: float,
    n_sides: int,
    seed: int,
    light_dir: Vector,
) -> None:
    """Đúc 1 tháp đá tinh thể thép bạc đa diện phẳng sắc cạnh (`2-manifold`, `smooth = False`) bắt sáng kiểu giáp kim loại Concept!"""
    rng = random.Random(seed)
    h = z_tip - z_base
    if h < 1.2:
        return
    R = (
        Matrix.Translation((cx, cy, z_base))
        @ Matrix.Rotation(math.radians(rz_deg), 4, "Z")
        @ Matrix.Rotation(math.radians(tilt_y_deg), 4, "Y")
        @ Matrix.Rotation(math.radians(tilt_x_deg), 4, "X")
    )
    angs = sorted([2.0 * math.pi * (k + rng.uniform(-0.18, 0.18)) / n_sides for k in range(n_sides)])
    radii_0 = [1.0 + rng.uniform(-0.16, 0.18) for _ in range(n_sides)]
    v_bot = [bm.verts.new(R @ Vector((rx * r * math.cos(a), ry * r * math.sin(a), 0.0))) for a, r in zip(angs, radii_0)]
    v_mid = [bm.verts.new(R @ Vector((rx * r * 0.76 * math.cos(a + 0.08), ry * r * 0.76 * math.sin(a + 0.08), h * 0.56))) for a, r in zip(angs, radii_0)]
    tip_off = Vector((rng.uniform(-0.15, 0.15) * rx, rng.uniform(-0.15, 0.15) * ry, h))
    v_top = bm.verts.new(R @ tip_off)
    c_bot = bm.verts.new(R @ Vector((0.0, 0.0, 0.0)))

    def _mat_for_face(fc_verts) -> int:
        nrm = ((fc_verts[1].co - fc_verts[0].co).cross(fc_verts[2].co - fc_verts[0].co)).normalized()
        d_lit = nrm.dot(light_dir)
        if d_lit >= 0.24:
            return 0  # silver_facet_hi
        if d_lit >= -0.18:
            return 1  # silver_facet_mid
        return 2      # silver_facet_dark

    for k in range(n_sides):
        kn = (k + 1) % n_sides
        f_b = bm.faces.new((c_bot, v_bot[kn], v_bot[k]))
        f_b.material_index = 2
        f_b.smooth = False

        # Tách tứ giác thân dưới thành 2 tam giác phẳng sắc cạnh để 100% đồng phẳng không cong vênh
        for tri in ((v_bot[k], v_bot[kn], v_mid[kn]), (v_bot[k], v_mid[kn], v_mid[k])):
            f1 = bm.faces.new(tri)
            f1.smooth = False
            f1.material_index = _mat_for_face(tri)

        tri_top = (v_mid[k], v_mid[kn], v_top)
        f2 = bm.faces.new(tri_top)
        f2.smooth = False
        f2.material_index = _mat_for_face(tri_top)


def build_faceted_metal_massif(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    mon: bpy.types.Object,
    spec: dict,
) -> bpy.types.Object:
    """Dựng khối núi kim khí đa diện phẳng sắc cạnh (`CW_meru_metal_massif` `2-manifold`) kèm các tháp tinh thể thép bạc nhọn đúng Concept!"""
    H_M = 27.10
    n_grid = 32
    us = np.linspace(-H_M, H_M, n_grid + 1)
    UX, UY = np.meshgrid(us, us)

    rng = np.random.default_rng(20261208)
    step = (2.0 * H_M) / n_grid
    JX = UX.copy()
    JY = UY.copy()
    JX[1:-1, 1:-1] += rng.uniform(-0.36, 0.36, (n_grid - 1, n_grid - 1)) * step
    JY[1:-1, 1:-1] += rng.uniform(-0.36, 0.36, (n_grid - 1, n_grid - 1)) * step

    for j in range(n_grid + 1):
        for i in range(n_grid + 1):
            x, y = float(JX[j, i]), float(JY[j, i])
            if x - y > 2.0 * H_M - 6.4:
                excess = (x - y) - (2.0 * H_M - 6.4)
                x -= 0.52 * excess
                y += 0.52 * excess
            for sx_c, sy_c in ((-1, -1), (1, 1), (-1, 1)):
                val = sx_c * x + sy_c * y
                lim = 2.0 * H_M - 3.2
                if val > lim:
                    ex = val - lim
                    x -= sx_c * 0.52 * ex
                    y -= sy_c * 0.52 * ex
            JX[j, i], JY[j, i] = x, y

    Z = np.full_like(JX, Z_DECK + 0.10)
    ridges = [
        # 1. Đỉnh Bạc Phía Sau (cao 58.2 m, nhô sắc nét phía sau S2/S1 tại u=665, v=143)
        ((-13.8, 12.2, 58.2), (-22.0, 18.0, 36.0), 1.65),
        ((-13.8, 12.2, 58.2), (-9.0, 24.0, 28.0), 1.60),
        ((-13.8, 12.2, 58.2), (-1.5, 18.5, 43.0), 1.55),
        ((-1.5, 18.5, 43.0), (16.0, 23.0, 24.0), 1.65),
        ((-13.8, 12.2, 58.2), (-16.8, 1.5, 39.5), 1.50),
        # 2. Đỉnh Bạc Vai Trái phía sau Cụm Đền Cắt Kéo (cao 45.8 m tại u=493, v=297)
        ((-19.2, -5.8, 45.8), (-16.8, 1.5, 39.5), 1.50),
        ((-19.2, -5.8, 45.8), (-25.2, -1.5, 20.0), 1.95),
        ((-19.2, -5.8, 45.8), (-11.0, -5.2, 34.0), 1.70),
        # 3. Khối vách thép đỡ ngay dưới chân Bệ Cung Điện Đỉnh (cao sát Z_FORE_CW - 2.30 = 35.95 m!)
        ((-9.5, -1.2, 35.9), (15.5, -1.2, 35.9), 1.65),
        ((-9.5, 14.0, 39.0), (20.5, 14.0, 39.0), 1.55),
        # 4. Cụm Đỉnh Tinh Thể Thép Bạc Tiền Cảnh Phải (dâng vút cao 37.8 m ngay bên phải Tháp Trước & Sườn Phải!)
        ((23.4, -1.8, 37.6), (25.8, -8.5, 15.0), 2.15),
        ((23.4, -1.8, 37.6), (24.4, 9.8, 38.0), 1.55),
        ((24.4, 9.8, 38.0), (26.0, 19.5, 15.0), 2.05),
    ]
    for pa, pb, slp in ridges:
        Z = np.maximum(Z, _seg_ridge_z(JX, JY, pa, pb, slp))

    crystal_facet = (
        2.10 * np.abs(np.sin(JX * 0.48 + JY * 0.31))
        + 1.55 * np.abs(np.cos(JX * 0.30 - JY * 0.52 + 0.6))
        - 1.35
    )
    slope_mask = np.clip((Z - (Z_DECK + 2.0)) / 7.0, 0.0, 1.0)
    Z = Z + crystal_facet * slope_mask

    # Vuốt biên ngoài gắt hơn (chỉ trong dải 2.2 m sát mép boong) để sườn núi tiền cảnh phải giữ được vách tinh thể dựng cao!
    d_edge = np.minimum(np.minimum(JX + H_M, H_M - JX), np.minimum(JY + H_M, H_M - JY))
    Z = np.minimum(Z, Z_DECK + 0.08 + 9.2 * np.maximum(d_edge, 0.0))

    # --- KHOÉT SẠCH 3 VÙNG CƠ KHÍ LỘ THIÊN (0 VA CHẠM 100% CHO GIÀN CẮT KÉO, THANG CUỐN E3 & BÀN NÂNG ĐỨNG) ---
    Z = np.where((JX <= 1.2) & (JY <= -7.2), Z_DECK + 0.06, Z)
    Z = np.where((JX >= 0.4) & (JX <= 11.2) & (JY <= -4.4), Z_DECK + 0.06, Z)
    Z = np.where((JX >= 6.2) & (JY <= -4.4), Z_DECK + 0.06, Z)
    Z = np.where((JX >= 0.8) & (JX <= 5.8) & (JY >= -5.4) & (JY <= -2.4), np.minimum(Z, mcs.Z_FORE_CW - 3.60), Z)

    gorge_gears = [g for g in spec["gears"] if g["zone"] == "cliff_gorge_train"]
    for gg in gorge_gears:
        gx_c, gy_c, gz_c = gg["center_m"]
        r_g = outer_radius(float(gg["module"]), int(gg["teeth"])) * MM
        d_xy = np.hypot(JX - gx_c, JY - gy_c)
        front_of_gear = ((JX - gx_c) - (JY - gy_c)) > -1.45
        in_pocket = (d_xy < r_g + 2.45) | (front_of_gear & (d_xy < r_g + 3.90) & (JY < gy_c + 2.3))
        z_clear = max(Z_DECK + 0.06, gz_c - r_g - 1.45)
        Z = np.where(in_pocket, np.minimum(Z, z_clear), Z)

    # Kẹp trần dưới mặt đáy Bệ Cung Điện Đỉnh (chỉ trong phạm vi bệ X0..X1, cho phép mỏm núi phải X > X1+0.4 vươn cao tự do!)
    px0, px1, py0, _pyf, py1 = mcs.PALACE_RECT_CW
    under_pal = (JX >= px0 - 0.5) & (JX <= px1 + 0.35) & (JY >= py0 - 0.5) & (JY <= py1 + 0.5)
    Z = np.where(under_pal, np.minimum(Z, mcs.Z_FORE_CW - 2.55), Z)
    ft_x, ft_y, ft_zb = mcs.FRONT_TOWER_CW
    near_ft = (np.abs(JX - ft_x) < 2.85) & (np.abs(JY - ft_y) < 2.85)
    Z = np.where(near_ft, np.minimum(Z, ft_zb + 0.5), Z)

    Z = np.maximum(Z, Z_DECK + 0.05)
    Z[0, :] = Z_DECK + 0.05
    Z[-1, :] = Z_DECK + 0.05
    Z[:, 0] = Z_DECK + 0.05
    Z[:, -1] = Z_DECK + 0.05

    mat_mtn = ["silver_facet_hi", "silver_facet_mid", "silver_facet_dark", "gunmetal"]
    bm = bmesh.new()
    V = [[bm.verts.new((float(JX[j, i]), float(JY[j, i]), float(Z[j, i]))) for i in range(n_grid + 1)] for j in range(n_grid + 1)]

    light_dir = Vector((0.65, -0.56, 0.51)).normalized()
    for j in range(n_grid):
        for i in range(n_grid):
            v00, v10, v11, v01 = V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]
            tris = [(v00, v10, v11), (v00, v11, v01)] if ((i + j) % 2 == 0) else [(v00, v10, v01), (v10, v11, v01)]
            for ta, tb, tc in tris:
                fc = bm.faces.new((ta, tb, tc))
                fc.smooth = False
                nrm = ((tb.co - ta.co).cross(tc.co - ta.co)).normalized()
                zc_tri = (ta.co.z + tb.co.z + tc.co.z) / 3.0
                xc_tri = (ta.co.x + tb.co.x + tc.co.x) / 3.0
                yc_tri = (ta.co.y + tb.co.y + tc.co.y) / 3.0
                if zc_tri < Z_DECK + 0.30:
                    fc.material_index = 3
                elif (-4.5 <= xc_tri <= 9.5) and (-20.0 <= yc_tri <= -2.5) and zc_tri < 34.5:
                    fc.material_index = 3
                else:
                    lit = nrm.dot(light_dir)
                    fc.material_index = 0 if lit >= 0.24 else (1 if lit >= -0.15 else 2)

    border = (
        [V[0][i] for i in range(n_grid + 1)]
        + [V[j][n_grid] for j in range(1, n_grid + 1)]
        + [V[n_grid][i] for i in range(n_grid - 1, -1, -1)]
        + [V[j][0] for j in range(n_grid - 1, 0, -1)]
    )
    z_skirt_bot = Z_DECK - 0.12
    low = [bm.verts.new((v.co.x, v.co.y, z_skirt_bot)) for v in border]
    for k in range(len(border)):
        kn = (k + 1) % len(border)
        fc_s = bm.faces.new((border[k], low[k], low[kn], border[kn]))
        fc_s.material_index = 3
        fc_s.smooth = False
    c_bot = bm.verts.new((0.0, 0.0, z_skirt_bot))
    for k in range(len(low)):
        kn = (k + 1) % len(low)
        fc_b = bm.faces.new((c_bot, low[kn], low[k]))
        fc_b.material_index = 3
        fc_b.smooth = False

    # --- ĐÚC THÊM CÁC KHỐI NÚI TINH THỂ THÉP BẠC ĐA DIỆN BẢN RỘNG SẮC CẠNH (`2-MANIFOLD` DISJOINT ISLANDS TRONG CÙNG MESH!) ---
    # Đế rộng vát chóp sắc (không làm ống trụ hẹp) khớp dáng vách tinh thể đa diện 1:1 với ảnh Concept!
    crystal_shards = [
        # Cụm núi tinh thể thép bạc vách Tiền Cảnh Phải & Sườn Phải (đế rộng 4.5..5.6 m vuốt nhọn lên đỉnh, tránh xa bàn xoay Miếu Thấp y <= -4.8)
        (22.8,  0.6, Z_DECK + 0.1, 38.8, 3.6, 4.4, 24.0,  2.0, -5.0, 5, 101),
        (23.6,  6.4, Z_DECK + 0.1, 39.2, 3.8, 4.8, 52.0, -2.0, -5.0, 5, 102),
        (23.5, 12.4, Z_DECK + 0.1, 36.8, 3.6, 4.6, 16.0,  2.0, -4.0, 5, 103),
        (24.4, 17.8, Z_DECK + 0.1, 28.5, 3.2, 3.8, 64.0, -3.0, -3.0, 5, 104),
        (24.8,  3.2, Z_DECK + 0.1, 27.5, 2.4, 3.8, 38.0,  0.0, -4.0, 5, 105),
        (24.8,  9.8, Z_DECK + 0.1, 26.8, 2.4, 3.8, 72.0,  0.0, -4.0, 5, 106),
        # Vách tinh thể dưới mặt tiền Cung Điện (phía sau cầu thang & bên trái Tháp Trước)
        (11.6, -2.4, Z_DECK + 9.5, 35.7, 3.0, 2.2, 22.0,  2.0,  0.0, 5, 108),
        (14.6, -2.2, Z_DECK + 8.5, 35.8, 2.6, 2.2, 54.0,  2.0, -2.0, 5, 109),
        # Đỉnh Trái đa diện bản rộng tự nhiên phía sau Cụm Đền Cắt Kéo (xóa hẳn cột hẹp đứng u=505, khớp mỏm bạc u=493, v=297!)
        (-19.2, -3.6, Z_DECK + 0.5, 44.2, 5.4, 4.6, -28.0, -3.0, 4.0, 5, 110),
        (-14.6, -3.2, Z_DECK + 4.0, 39.8, 4.6, 3.8, -22.0, -3.0, 2.0, 5, 111),
        (-22.6,  1.5, Z_DECK + 0.2, 35.2, 3.8, 4.2, -16.0, -2.0, 4.0, 5, 112),
        # Đỉnh Sau đa diện bản rộng sắc nét (u=665, v=143!)
        (-13.8, 12.2, 18.0, 58.4, 5.6, 5.2, 14.0,  0.0, 0.0, 5, 113),
        (-18.8, 15.8, 12.0, 47.5, 4.6, 4.4, 38.0, -2.0, 3.0, 5, 114),
        ( -8.2, 18.8, 12.0, 46.2, 4.4, 4.2, -22.0, -3.0, 0.0, 5, 115),
    ]
    for sh_args in crystal_shards:
        _add_crystalline_steel_shard(bm, *sh_args, light_dir=light_dir)

    return mcs.finalize_bmesh_object(scene, mats_dict, bm, mat_mtn, "CW_meru_metal_massif", mon, uv_scale=0.16, merge_verts=False)


# ---------------- 4. Đặt Bánh Răng, Nướng Chuyển Động Vòng Lặp `idle` Khép Kín `0,000°` & Xuất `.qa.json` ----------------

def place_gear_at_angle(obj: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> None:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rot.to_quaternion()
    obj.location = Vector(center_m)


def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    pendulum_ob: bpy.types.Object,
    rotors: list[tuple[bpy.types.Object, tuple[float, float, float], int]],
    bob_rig: dict,
    escalator_rig: list[dict],
    lift_rig: dict,
    frame_step: int = 4,
) -> int:
    dur = float(spec["idle_duration_sec"])
    fps = int(spec["fps"])
    n_frames = int(round(dur * fps))
    p_cfg = next(o for o in spec["oscillations"] if o["part"] == "CW_pendulum")
    piv_p = Vector(p_cfg["pivot_m"])
    ax_p = Vector(p_cfg["axis"]).normalized()
    amp_p = float(p_cfg["amp_deg"])
    cyc_p = int(p_cfg["cycles_per_idle"])

    bob_cfg = spec["scissor_bobbing"]
    amp_bob = float(bob_cfg["amp_m"])
    cyc_bob = int(bob_cfg["cycles_per_idle"])
    left_mover = bob_rig["left_mover"]
    mid_pins = bob_rig["mid_pins"]
    z_mid_0 = float(bob_rig["z_mid_0"])
    gangway_ob = bob_rig["gangway"]
    scissor_arms = bob_rig["scissor_arms"]
    bob_gids = bob_rig["bobbing_gear_ids"]
    bob_anms = bob_rig["bobbing_auger_names"]

    lift_plat_ob = lift_rig["platform"]
    lift_cw_ob = lift_rig["counterweight"]
    sheave_front_ob = lift_rig["sheave_front"]
    sheave_rear_ob = lift_rig["sheave_rear"]
    rack_pinion_ob = lift_rig["rack_pinion"]
    lift_drop_ob = lift_rig["lift_cable_drop"]
    cw_drop_ob = lift_rig["cw_cable_drop"]
    r_pinion_p = float(lift_rig["r_pinion_pitch"])
    M_ax_x = gk.axis_matrix((1.0, 0.0, 0.0))

    esc_step_objs = [sob for fl in escalator_rig for sob in fl["steps"]]
    lift_anim_objs = [lift_plat_ob, lift_cw_ob, sheave_front_ob, sheave_rear_ob, rack_pinion_ob, lift_drop_ob, cw_drop_ob]
    anim_targets = (
        list(gear_objs.values())
        + [pendulum_ob, left_mover, mid_pins, gangway_ob]
        + [arm_ob for arm_ob, *_ in scissor_arms]
        + [r_ob for r_ob, _, _ in rotors]
        + esc_step_objs
        + lift_anim_objs
    )
    base_rotor_locs = {r_ob.name: r_ob.location.copy() for r_ob, _, _ in rotors}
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

    sample_frames = list(range(0, n_frames, frame_step))
    if sample_frames[-1] != n_frames:
        sample_frames.append(n_frames)

    for f in sample_frames:
        u = f / float(n_frames)
        u_periodic = 0.0 if f == n_frames else u

        # 1. Chuyển động nhấp nhô động học toàn bộ Cụm Đền Trái + Giàn cắt kéo chữ X co duỗi + Cầu dẫn bản lề nghiêng mượt!
        dz = amp_bob * math.sin(2.0 * math.pi * cyc_bob * u_periodic)
        left_mover.location = Vector((0.0, 0.0, dz))
        left_mover.keyframe_insert("location", frame=f)

        mid_pins.location = Vector((0.0, 0.0, z_mid_0 + 0.5 * dz))
        mid_pins.keyframe_insert("location", frame=f)

        h_u = 0.5 * ((mcs.SCISSOR_Z_TOP_0 + dz) - mcs.SCISSOR_Z_BOT)
        theta_u = math.asin(max(-0.985, min(0.985, h_u / mcs.SCISSOR_PIV_SPAN)))
        for arm_ob, x_bay, t_idx, sgn_slp in scissor_arms:
            arm_ob.location = Vector((x_bay, mcs.SCISSOR_Y_CENTER, mcs.SCISSOR_Z_BOT + (0.5 + t_idx) * h_u))
            arm_ob.keyframe_insert("location", frame=f)
            ry_u = -theta_u if sgn_slp > 0 else +theta_u
            _insert_smooth_quat(arm_ob, Matrix.Rotation(ry_u, 4, "Y").to_quaternion(), f)

        ry_gw = math.asin(max(-0.95, min(0.95, dz / mcs.GANGWAY_LEN)))
        gangway_ob.location = Vector(mcs.GANGWAY_PIVOT)
        _insert_smooth_quat(gangway_ob, Matrix.Rotation(ry_gw, 4, "Y").to_quaternion(), f)

        # 2. Bánh răng 5 vùng (các vành hành tinh L1..L3 & g_left_under_W/E vừa tự xoay vừa nhấp nhô đồng bộ theo tháp!)
        for g in spec["gears"]:
            gid = g["id"]
            gob = gear_objs[gid]
            ang = float(g.get("phase_deg", 0.0)) + 360.0 * int(g["turns_per_idle"]) * u
            rot = gk.axis_matrix(g["axis"]) @ Matrix.Rotation(math.radians(ang), 4, "Z")
            cx, cy, cz = g["center_m"]
            if gid in bob_gids:
                gob.location = Vector((cx, cy, cz + dz))
                gob.keyframe_insert("location", frame=f)
            else:
                gob.location = Vector((cx, cy, cz))
            _insert_smooth_quat(gob, rot.to_quaternion(), f)

        p_deg = amp_p * math.sin(2.0 * math.pi * cyc_p * u_periodic)
        pendulum_ob.location = piv_p
        _insert_smooth_quat(pendulum_ob, Quaternion(ax_p, math.radians(p_deg)), f)

        for r_ob, r_axis, r_turns in rotors:
            if r_ob.name in bob_anms:
                r_ob.location = base_rotor_locs[r_ob.name] + Vector((0.0, 0.0, dz))
                r_ob.keyframe_insert("location", frame=f)
            r_ang = 360.0 * int(r_turns) * u
            _insert_smooth_quat(r_ob, Quaternion(Vector(r_axis).normalized(), math.radians(r_ang)), f)

        # 3. Toàn bộ 78 bậc thang cuốn trượt ngang liên tục lên trên 6 vế thang & hồi ngầm kín trong hộp bụng thang (`seam = 0,000 mm`!)
        for fl in escalator_rig:
            ax_f, ay_f, za_f = fl["a"]
            bx_f, by_f, zb_f = fl["b"]
            steps_f = fl["steps"]
            n_st = len(steps_f)
            for k, sob in enumerate(steps_f):
                p_cyc = (u_periodic + k / float(n_st)) % 1.0
                if p_cyc <= 0.78:
                    s_up = p_cyc / 0.78
                    # Nổi êm ra khỏi tấm lược dưới (0..0.06) & lặn êm vào tấm lược trên (0.94..1.0)
                    if s_up < 0.06:
                        z_off = -0.34 * (1.0 - s_up / 0.06)
                    elif s_up > 0.94:
                        z_off = -0.34 * ((s_up - 0.94) / 0.06)
                    else:
                        z_off = 0.0
                    sc_v = 1.0
                else:
                    # Nhánh hồi ngầm 100% bên trong hộp bụng kín CW_zigzag_stairs (z_off = -0.56 m, scale = 0.18 -> 0 chớp nháy!)
                    s_ret = (p_cyc - 0.78) / 0.22
                    s_up = 1.0 - s_ret
                    z_off = -0.56
                    sc_v = 0.18
                sob.location = Vector((
                    ax_f + (bx_f - ax_f) * s_up,
                    ay_f + (by_f - ay_f) * s_up,
                    za_f + (zb_f - za_f) * s_up + z_off,
                ))
                sob.scale = Vector((sc_v, sc_v, sc_v))
                sob.keyframe_insert("location", frame=f)
                sob.keyframe_insert("scale", frame=f)

        # 4. Bàn Nâng Đứng Thẳng Đứng `0°` (`CW_vertical_lift_platform`) + Đối Trọng Ngược Chiều (`CW_lift_counterweight`) + Đôi Puli Đỉnh Tháp & Cáp Kéo!
        z_lift = mcs.lift_elevation_at(u_periodic)
        z_cw = (mcs.Z_LIFT_BOT + mcs.Z_LIFT_TOP) - z_lift
        lift_plat_ob.location = Vector((mcs.X_LIFT_CW, mcs.Y_LIFT_CW, z_lift))
        lift_plat_ob.keyframe_insert("location", frame=f)
        lift_cw_ob.location = Vector((mcs.X_LIFT_CW, mcs.Y_CW_BLOCK, z_cw))
        lift_cw_ob.keyframe_insert("location", frame=f)

        dz_lift = z_lift - mcs.Z_LIFT_BOT
        ang_sh_rad = -dz_lift / mcs.SHEAVE_R_CABLE
        q_sh = (M_ax_x @ Matrix.Rotation(ang_sh_rad, 4, "Z")).to_quaternion()
        _insert_smooth_quat(sheave_front_ob, q_sh, f)
        _insert_smooth_quat(sheave_rear_ob, q_sh, f)

        ang_rk_rad = +dz_lift / r_pinion_p
        q_rk = (M_ax_x @ Matrix.Rotation(ang_rk_rad, 4, "Z")).to_quaternion()
        _insert_smooth_quat(rack_pinion_ob, q_rk, f)

        len_l_cab = max(0.25, (mcs.Z_SHEAVE_AXLE - 0.02) - (z_lift + 2.84))
        lift_drop_ob.scale = Vector((1.0, 1.0, len_l_cab))
        lift_drop_ob.keyframe_insert("scale", frame=f)

        len_cw_cab = max(0.25, (mcs.Z_SHEAVE_AXLE - 0.02) - (z_cw + 1.26))
        cw_drop_ob.scale = Vector((1.0, 1.0, len_cw_cab))
        cw_drop_ob.keyframe_insert("scale", frame=f)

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
            for kp_pt in fc.keyframe_points:
                kp_pt.interpolation = "LINEAR"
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
    lift_rig: dict,
    auger_objs: list[bpy.types.Object],
    screw_objs: list[bpy.types.Object],
    mouths: list[tuple[float, float, float, float, float]],
    unique_tris: int,
    instanced_tris: int,
) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_chassis_body",
        "CW_meru_metal_massif",
        "CW_lower_shrine_plinth",
        "CW_left_cluster_plinth",
        "CW_palace_plinth",
        "CW_main_sanctum_podium",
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

    lift_rotors = [lift_rig["sheave_front"], lift_rig["sheave_rear"], lift_rig["rack_pinion"]]
    open_gears = _check_manifold_list(list(gear_objs.values()) + lift_rotors)
    open_augers = _check_manifold_list(auger_objs)
    open_lead_screws = _check_manifold_list(screw_objs)

    wall_targets: dict[str, BVHTree] = {}
    for wnm in (
        "CW_chassis_body",
        "CW_copper_conduits",
        "CW_octagonal_glass_cabinet",
        "CW_meru_metal_massif",
        "CW_scissor_linkage",
        "CW_scissor_top_frame",
        "CW_lead_screw_sleeves",
        "CW_lower_shrine_plinth",
        "CW_lower_shrine_arbors",
        "CW_left_cluster_plinth",
        "CW_palace_plinth",
        "CW_palace_arrival_portico",
        "CW_main_sanctum_podium",
        "CW_summit_sanctums",
        "CW_left_sanctums",
        "CW_front_tower",
        "CW_zigzag_stairs",
        "CW_lift_tower_and_stations",
        "CW_lift_haul_cables",
        "CW_planetary_raceways",
        "CW_left_planetary_raceways",
    ):
        if wnm in by_name:
            bt = _make_group_bvh([by_name[wnm]])
            if bt is not None:
                wall_targets[wnm] = bt

    shikhara_objs = [o for nm, o in by_name.items() if nm.startswith("CW_shikhara_")]
    sbvh = _make_group_bvh(shikhara_objs)
    if sbvh is not None:
        wall_targets["CW_shikharas_all"] = sbvh

    gear_wall_overlaps: list[str] = []
    for gid, gob in gear_objs.items():
        gb = _make_group_bvh([gob])
        if gb is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = gb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}:{len(ov)}")

    for lrob in lift_rotors:
        lb = _make_group_bvh([lrob])
        if lb is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = lb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"{lrob.name}<->{wnm}:{len(ov)}")

    for aob in auger_objs + screw_objs:
        ab = _make_group_bvh([aob])
        if ab is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = ab.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"{aob.name}<->{wnm}:{len(ov)}")

    protrusions: dict[str, float] = {}
    for g in spec["gears"]:
        if "cornice_radius_m" in g:
            r_out = outer_radius(float(g["module"]), int(g["teeth"])) * MM
            protrusions[f"CW_{g['id']}"] = round(r_out - float(g["cornice_radius_m"]), 3)

    blocked_mouths: list[str] = []
    for rnm in ("CW_palace_balustrade", "CW_left_cluster_balustrade", "CW_lower_shrine_balustrade"):
        rob = by_name.get(rnm)
        if rob is None:
            continue
        mw = rob.matrix_world
        for poly in rob.data.polygons:
            c = mw @ poly.center
            for mk, (mx0, my0, mx1, my1, mz) in enumerate(mouths):
                if (mx0 + 0.15 <= c.x <= mx1 - 0.15) and (my0 + 0.15 <= c.y <= my1 - 0.15) and (mz + 0.05 <= c.z <= mz + 1.15):
                    blocked_mouths.append(f"{rnm}@mouth#{mk}:({c.x:.2f},{c.y:.2f},{c.z:.2f})")
                    break

    out_of_tray: list[str] = []
    lim = H_C + 0.65
    for nm, ob in by_name.items():
        mw = ob.matrix_world
        for v in ob.data.vertices:
            wc = mw @ v.co
            if abs(wc.x) > lim or abs(wc.y) > lim:
                out_of_tray.append(f"{nm}:({wc.x:.2f},{wc.y:.2f})")
                break

    # Kiểm chứng BVH ĐỘNG HỌC tại đỉnh nhấp nhô (+amp) và đáy nhấp nhô (-amp) của Giàn Cắt Kéo & Cụm Đền Trái!
    n_frames = int(round(float(spec["idle_duration_sec"]) * int(spec["fps"])))
    cyc_bob = int(spec["scissor_bobbing"]["cycles_per_idle"])
    f_peak = max(1, n_frames // (4 * cyc_bob))
    f_trough = max(2, (3 * n_frames) // (4 * cyc_bob))

    static_env_names = (
        "CW_chassis_body",
        "CW_meru_metal_massif",
        "CW_zigzag_stairs",
        "CW_lift_tower_and_stations",
        "CW_lift_haul_cables",
        "CW_lift_sheave_front",
        "CW_lift_sheave_rear",
        "CW_lift_rack_pinion",
        "CW_scissor_linkage",
        "CW_lead_screw_0",
        "CW_lead_screw_1",
        "CW_lead_screw_2",
        "CW_lead_screw_3",
        "CW_g_scissor_drive_0",
        "CW_g_scissor_drive_1",
        "CW_g_scissor_drive_2",
        "CW_g_scissor_drive_3",
    )
    static_env_bvh = {nm: _make_group_bvh([by_name[nm]]) for nm in static_env_names if nm in by_name}
    moving_check_names = (
        [
            "CW_left_cluster_plinth", "CW_scissor_top_frame", "CW_lead_screw_sleeves",
            "CW_scissor_gangway", "CW_g_left_under_W", "CW_g_left_under_E",
            "CW_vertical_lift_platform", "CW_lift_counterweight",
        ]
        + [f"CW_scissor_arm_b{b}_t{t}_{s}" for b in range(3) for t in range(2) for s in ("p", "n")]
    )
    dynamic_bob_overlaps: list[str] = []
    for ph_lbl, f_eval in (("lift_bot", 0), ("peak", f_peak), ("lift_top", n_frames // 2), ("trough", f_trough)):
        scene.frame_set(f_eval)
        bpy.context.view_layer.update()
        for mnm in moving_check_names:
            mob = by_name.get(mnm)
            if mob is None:
                continue
            mbvh = _make_group_bvh([mob])
            if mbvh is None:
                continue
            for snm, sbvh_st in static_env_bvh.items():
                if sbvh_st is None:
                    continue
                ov_d = mbvh.overlap(sbvh_st)
                if ov_d:
                    dynamic_bob_overlaps.append(f"{ph_lbl}@{f_eval}:{mnm}<->{snm}:{len(ov_d)}")
    scene.frame_set(0)
    bpy.context.view_layer.update()

    return {
        "unique_triangles": unique_tris,
        "instanced_triangles": instanced_tris,
        "gears_count": len(gear_objs),
        "augers_count": len(auger_objs),
        "lead_screws_count": len(screw_objs),
        "closed": closed,
        "open_gears": open_gears,
        "open_augers": open_augers,
        "open_lead_screws": open_lead_screws,
        "gear_wall_overlaps": gear_wall_overlaps,
        "dynamic_bob_overlaps": dynamic_bob_overlaps,
        "planetary_ring_protrusions_m": protrusions,
        "blocked_stair_mouths": blocked_mouths[:10],
        "out_of_tray": out_of_tray,
    }


def export_horological_idle_glb(slug: str, mech_path: Path, out_glb: Path) -> None:
    spec = json.loads(mech_path.read_text(encoding="utf-8"))
    out_glb = out_glb.resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    own_tmp_baked = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(out_glb.parent)))
    kit.MODELS_OUT_DIR = out_glb.parent
    kit.BAKED_DIR = own_tmp_baked
    try:
        scene, t0 = kit.init_blender_optix_scene(f"CLOCKWORK HOROLOGICAL IDLE v2 — {slug}")
        mats = build_horological_materials()
        sculpt_cache: dict[str, bpy.types.Object] = {}
        root = kit.create_part_empty(scene, "CW_root")
        mon = kit.create_part_empty(scene, "CW_monument")
        mon.parent = root

        cut_mouths = mcs.stair_mouth_rects(pad=0.45)
        check_mouths = mcs.stair_mouth_rects(pad=0.05)
        dial_ptr_ob, pendulum_ob = build_chassis_cabinet_and_conduits(scene, mats, root, mon, spec)
        build_faceted_metal_massif(scene, mats, mon, spec)

        pal_rotors, pal_augers = mcs.build_vedic_summit_palace(scene, mats, sculpt_cache, root, mon, cut_mouths)
        left_rotors, left_augers, screw_objs, bob_rig = mcs.build_left_scissor_cluster(
            scene, mats, sculpt_cache, root, mon, cut_mouths, spec["lead_screws"]
        )
        ls_rotor, ls_auger = mcs.build_lower_shrine_cluster(scene, mats, sculpt_cache, root, mon, cut_mouths)
        _truss_ob, escalator_rig = mcs.build_zigzag_brass_stairs(scene, mats, root, mon)
        lift_rig = mcs.build_vertical_platform_elevator(scene, mats, root, mon)
        mcs.build_escalator_drive_arbors(scene, mats, mon, spec)
        mcs.build_spire_bearing_collars(scene, mats, mon, bob_rig["left_mover"], spec)

        for src_ob in list(sculpt_cache.values()):
            if src_ob.name not in scene.collection.objects:
                bpy.data.objects.remove(src_ob, do_unlink=True)

        gear_objs: dict[str, bpy.types.Object] = {}
        for g in spec["gears"]:
            gob = mcs.build_manifold_gear(scene, mats, g, root)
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

        all_augers = pal_augers + left_augers + [ls_auger]
        all_rotors = pal_rotors + left_rotors + [ls_rotor, (dial_ptr_ob, (0.0, 0.0, 1.0), -2)]
        n_anim = _bake_seamless_idle_clip(spec, gear_objs, pendulum_ob, all_rotors, bob_rig, escalator_rig, lift_rig, frame_step=4)
        qa_report = _build_qa_report(scene, spec, gear_objs, lift_rig, all_augers, screw_objs, check_mouths, unique_tris, instanced_tris)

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
            export_frame_step=4,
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
            f"=== [HOROLOGICAL IDLE v2] {slug}: {len(gear_objs)} bánh răng, {n_anim} node chuyển động, "
            f"{unique_tris} unique tris ({instanced_tris} instanced) -> {out_glb} ({out_glb.stat().st_size / 1048576:.2f} MB) trong {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(own_tmp_baked, ignore_errors=True)


if __name__ == "__main__":
    DEFAULT_SPEC_PATH.write_text(json.dumps(build_horological_spec_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    print("Wrote horological spec v2:", DEFAULT_SPEC_PATH)
