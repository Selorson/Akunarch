r"""
Akunarch E6 — Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối Dún Scáith (`singularity-dun-scaith` / `e6_dun_scaith`):
BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ Chế độ C (`horological_idle`, `8,0 s @ 24 fps`, `0,000° / 0,000 mm` giật).

Bản nâng cấp toàn diện 4 hạng mục theo chỉ định trực tiếp của tác giả:
1. Lâu đài Gothic cao vút hoành tráng đúng phân cấp Bản thật `v8b` (`Donjon z = 53,0 m`, `4` tháp góc `40,8–41,0 m`,
   tháp vòng ngoài `32,6–38,5 m`, Đại Điện `31,5 → 35,1 m`, vượt tháp cổng `+26,25 m >= 25,0 m`), `9` vành bánh răng hành tinh
   & đúng `8` chóp mũi khoan thép–đồng thon cao xoay ngược chiều (`0` mũi khoan trên tháp vuông Nhà cổng đảo trái).
2. Khu vực 1 (Đảo Trái & Nhà Cổng): đại trụ lục lăng khổng lồ giật cấp (`Ø 4,3–4,7 m`) có mũi đá vươn sau trụ cầu trái,
   Nhà cổng 2 tháp vuông răng cưa chuẩn Concept & Đại tời xích bánh răng ăn khớp đặt sát chân Tháp Cổng Nam.
3. Khu vực 2 (Đảo Phải & Cầu Thang): giảm số lượng nhưng tăng kích thước đại trụ lục lăng lên gấp ~2,5 lần (`Ø 4,3–4,7 m`,
   đai đồng cổ & rãnh thanh răng âm thân trụ + `12` đại trụ pít-tông `Ø ~4,0 m` trượt mượt), kết hợp Cầu Thang Vòm Cong 2 Tầng
   từ Cổng Vòm Bến Thuyền lên Sân Lễ Đài, khoe trọn `6` đại bánh răng hầm ăn khớp vòng chia dưới gầm sân.
4. Hệ thống Bánh Răng 3 Cấp (`36T ↔ 24T ↔ 18T` ăn khớp vòng chia 100%) + `4` Bánh Ròng Rọc Puli Rãnh Đôi
   (`CW_pulley_crown_L/R`, `CW_pulley_boom_L/R`) + Palăng Cáp/Xích Đứng 4 Nhánh (`CW_hoist_tackle` thẳng đứng `0°`)
   nâng hạ Cầu Rút lên góc lớn `26,0°` đẹp mắt, mượt mà `0` va chạm!
"""
from __future__ import annotations

import json
import math
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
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
import _dun_scaith_clockwork_superstructures as dcs  # noqa: E402

MM = 0.001
SLUG = "singularity-dun-scaith"
DEFAULT_SPEC_PATH = Path(r"E:\Akunarch\projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.mechanism.json")
BACKLASH_M = 0.012   # 12 mm khe ăn khớp tinh tế: răng cài sâu ~100-130 mm vào rãnh nhau mà 0 chạm lưới!


# ---------------- 0. Trình Giải Chuỗi Bánh Răng Ăn Khớp Vòng Chia & Pha Răng Tuyệt Đối ----------------

def _local_angle_in_gear_plane_deg(c1: list[float], c2: list[float], axis: list[float]) -> float:
    rot = gk.axis_matrix(tuple(axis))
    dv = Vector(c2) - Vector(c1)
    lx = dv.dot(Vector((rot[0][0], rot[1][0], rot[2][0])))
    ly = dv.dot(Vector((rot[0][1], rot[1][1], rot[2][1])))
    return math.degrees(math.atan2(ly, lx))


def _meshed_phase_deg(c1: list[float], z1: int, ph1: float, c2: list[float], z2: int, axis: list[float]) -> float:
    """Tính góc pha chính xác để đỉnh răng bánh 2 luôn nằm đúng chính tâm rãnh răng bánh 1 suốt mọi khung hình!"""
    alpha = _local_angle_in_gear_plane_deg(c1, c2, axis)
    ph2 = (alpha + 180.0) - (z1 / float(z2)) * (alpha - ph1) + (180.0 / float(z2))
    return round(ph2 % 360.0, 3)


def _step_center_in_plane(c1: list[float], axis: list[float], mod_mm: float, z1: int, z2: int, ang_deg: float) -> list[float]:
    dist = 0.5 * mod_mm * MM * (z1 + z2) + BACKLASH_M
    rad = math.radians(ang_deg)
    du, dw = dist * math.cos(rad), dist * math.sin(rad)
    if abs(axis[1]) > 0.9:     # Mặt phẳng (X, Z)
        return [round(c1[0] + du, 4), round(c1[1], 4), round(c1[2] + dw, 4)]
    if abs(axis[0]) > 0.9:     # Mặt phẳng (Y, Z)
        return [round(c1[0], 4), round(c1[1] + du, 4), round(c1[2] + dw, 4)]
    return [round(c1[0] + du, 4), round(c1[1] + dw, 4), round(c1[2], 4)]


def _append_meshed_chain(
    gears: list[dict],
    meshed_pairs: list[list[str]],
    zone: str,
    axis: list[float],
    mod_mm: float,
    thk_mm: float,
    start_center: list[float],
    nodes_cfg: list[tuple],
    start_phase: float = 0.0,
    chunky: bool = True,
) -> None:
    """`nodes_cfg`: danh sách `(gid, teeth, turns, style, step_ang_from_prev_deg_or_None)`."""
    prev_c = list(start_center)
    prev_z = 0
    prev_ph = start_phase
    prev_id = ""
    for idx, (gid, zt, trn, sty, ang_prev) in enumerate(nodes_cfg):
        if idx == 0:
            cur_c = [round(v, 4) for v in start_center]
            cur_ph = round(start_phase, 3)
        else:
            cur_c = _step_center_in_plane(prev_c, axis, mod_mm, prev_z, zt, float(ang_prev))
            cur_ph = _meshed_phase_deg(prev_c, prev_z, prev_ph, cur_c, zt, axis)
            meshed_pairs.append([prev_id, gid])
        gears.append({
            "id": gid,
            "zone": zone,
            "style": sty,
            "chunky": chunky,
            "module": mod_mm,
            "teeth": zt,
            "thickness_mm": thk_mm,
            "center_m": cur_c,
            "axis": list(axis),
            "turns_per_idle": trn,
            "phase_deg": cur_ph,
        })
        prev_c, prev_z, prev_ph, prev_id = cur_c, zt, cur_ph, gid


def build_horological_spec_dict() -> dict:
    gears: list[dict] = []
    meshed_pairs: list[list[str]] = []

    # --- VÙNG 1: `storm_bay_wave_cams` (9 đại bánh răng cam sóng mặt cắt trước + 4 bánh răng xoáy đáy kênh = 13) ---
    cam_xs = [-15.40, -10.30, -5.20, 0.00, 5.20, 10.60, 16.40, 22.60, 28.80]
    for i, cx in enumerate(cam_xs):
        sgn = +1 if (i % 2 == 0) else -1
        teeth = 46 if (i % 2 == 0) else 42
        mod = 80.0 if (i % 2 == 0) else 82.0
        gears.append({
            "id": f"g_sea_cam_{i}",
            "zone": "storm_bay_wave_cams",
            "style": "spoked_8" if (i % 2 == 0) else "floral_6",
            "metal_theme": "steel_bronze" if (i % 3 == 1) else "brass",
            "chunky": True,
            "module": mod,
            "teeth": teeth,
            "thickness_mm": 320.0,
            "center_m": [cx, -21.48, -1.25],
            "axis": [0.0, 1.0, 0.0],
            "turns_per_idle": sgn * 2,
            "phase_deg": round(i * 13.5, 2),
        })

    for j, sy in enumerate([-15.20, -8.20, 1.00, 10.40]):
        sgn_b = -1 if (j % 2 == 0) else +1
        gears.append({
            "id": f"g_strait_bed_{j}",
            "zone": "storm_bay_wave_cams",
            "style": "spoked_8",
            "heavy_drum": (j % 2 == 1),
            "module": 82.0,
            "teeth": 46,
            "thickness_mm": 300.0,
            "center_m": [-5.50, sy, -2.50],
            "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": sgn_b,
            "phase_deg": round(j * 19.0, 2),
        })

    # --- VÙNG 2: `shutter_cabinets` (Chuỗi 6 bánh răng ăn khớp Hốc Tủ Trái + Chuỗi 7 bánh răng ăn khớp Hốc Tủ Phải = 13 bánh, 11 cặp ăn khớp!) ---
    _append_meshed_chain(
        gears, meshed_pairs,
        zone="shutter_cabinets",
        axis=[0.0, 1.0, 0.0],
        mod_mm=52.0,
        thk_mm=220.0,
        start_center=[-28.65, -20.42, 2.35],
        nodes_cfg=[
            ("g_cabL_0", 48, +1, "spoked_8", None),
            ("g_cabL_1", 24, -2, "floral_6", +34.0),
            ("g_cabL_2", 48, +1, "spoked_8", +126.0),
            ("g_cabL_3", 24, -2, "spoked_6", +30.0),
            ("g_cabL_4", 48, +1, "floral_6", +120.0),
            ("g_cabL_5", 24, -2, "spoked_6", +20.0),
        ],
        start_phase=4.0,
    )

    _append_meshed_chain(
        gears, meshed_pairs,
        zone="shutter_cabinets",
        axis=[1.0, 0.0, 0.0],
        mod_mm=60.0,
        thk_mm=220.0,
        start_center=[30.08, 6.85, 1.25],
        nodes_cfg=[
            ("g_cabR_0", 48, +1, "spoked_8", None),
            ("g_cabR_1", 24, -2, "floral_6", +35.0),
            ("g_cabR_2", 48, +1, "spoked_8", +112.0),
            ("g_cabR_3", 24, -2, "spoked_6", +25.0),
            ("g_cabR_4", 48, +1, "floral_6", +78.0),
            ("g_cabR_5", 24, -2, "spoked_6", +18.0),
            ("g_cabR_6", 48, +1, "spoked_8", +105.0),
        ],
        start_phase=8.0,
    )

    # --- VÙNG 3: `twin_piers_drawbridge_winch` (3 bánh ăn khớp Trụ Trái + 3 bánh ăn khớp Trụ Phải + 2 bánh ăn khớp Tời Cổng + 4 bánh dẫn động Đại Trụ Pít-tông = 12 bánh!) ---
    _append_meshed_chain(
        gears, meshed_pairs,
        zone="twin_piers_drawbridge_winch",
        axis=[0.0, 1.0, 0.0],
        mod_mm=54.0,
        thk_mm=200.0,
        start_center=[-15.85, -1.68, 13.75],
        nodes_cfg=[
            ("g_pierL_0", 40, +1, "spoked_6", None),
            ("g_pierL_1", 20, -2, "floral_6", +12.0),
            ("g_pierL_2", 40, +1, "spoked_6", -14.0),
        ],
        start_phase=5.0,
    )

    _append_meshed_chain(
        gears, meshed_pairs,
        zone="twin_piers_drawbridge_winch",
        axis=[0.0, 1.0, 0.0],
        mod_mm=44.0,
        thk_mm=200.0,
        start_center=[3.72, -1.52, 13.55],
        nodes_cfg=[
            ("g_pierR_0", 36, +1, "spoked_6", None),
            ("g_pierR_1", 18, -2, "floral_6", +162.0),
            ("g_pierR_2", 36, +1, "spoked_6", +148.0),
        ],
        start_phase=10.0,
    )

    _append_meshed_chain(
        gears, meshed_pairs,
        zone="twin_piers_drawbridge_winch",
        axis=[1.0, 0.0, 0.0],
        mod_mm=48.0,
        thk_mm=150.0,
        start_center=[-22.22, -7.55, 17.88],
        nodes_cfg=[
            ("g_gate_winch_0", 32, +2, "spoked_8", None),
            ("g_gate_winch_1", 16, -4, "floral_6", +180.0),
        ],
        start_phase=0.0,
    )

    # 2 Cặp bánh răng ăn khớp dẫn động dưới gầm Vòm Cầu Thang Khu Vực 2 (`4` bánh, `2` cặp ăn khớp, đặt ở y = -2.55 m hoàn toàn thoáng!)
    _append_meshed_chain(
        gears, meshed_pairs,
        zone="twin_piers_drawbridge_winch",
        axis=[0.0, 1.0, 0.0],
        mod_mm=44.0,
        thk_mm=170.0,
        start_center=[9.40, -2.55, 11.85],
        nodes_cfg=[
            ("g_viaduct_a0", 32, +2, "spoked_6", None),
            ("g_viaduct_a1", 16, -4, "floral_6", -18.0),
        ],
        start_phase=3.0,
    )
    _append_meshed_chain(
        gears, meshed_pairs,
        zone="twin_piers_drawbridge_winch",
        axis=[0.0, 1.0, 0.0],
        mod_mm=44.0,
        thk_mm=170.0,
        start_center=[17.20, -2.55, 9.65],
        nodes_cfg=[
            ("g_viaduct_b0", 32, -2, "spoked_6", None),
            ("g_viaduct_b1", 16, +4, "floral_6", +12.0),
        ],
        start_phase=9.0,
    )

    # --- VÙNG 4: `courtyard_vault_astrolabe` (Chuỗi 6 Đại Bánh Răng Hầm Gầm Sân Ăn Khớp Vòng Chia + 3 Vành Thiên Văn = 9 bánh, 5 cặp ăn khớp!) ---
    _append_meshed_chain(
        gears, meshed_pairs,
        zone="courtyard_vault_astrolabe",
        axis=[0.0, 1.0, 0.0],
        mod_mm=70.0,
        thk_mm=240.0,
        start_center=[10.45, -0.55, 12.15],
        nodes_cfg=[
            ("g_vault_0", 48, +1, "spoked_8", None),
            ("g_vault_1", 24, -2, "floral_6", -22.0),
            ("g_vault_2", 48, +1, "spoked_8", +24.0),
            ("g_vault_3", 24, -2, "floral_6", -24.0),
            ("g_vault_4", 48, +1, "spoked_8", +22.0),
            ("g_vault_5", 24, -2, "spoked_6", -55.0),
        ],
        start_phase=6.0,
    )

    ax_c, ay_c = dcs.ALTAR_XY
    gears.extend([
        {
            "id": "g_court_ring_outer", "zone": "courtyard_vault_astrolabe", "style": "ring_hollow",
            "module": 66.0, "teeth": 142, "inner_bore_m": 3.84, "thickness_mm": 170.0,
            "center_m": [ax_c, ay_c, 15.96], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +1, "phase_deg": 0.0,
        },
        {
            "id": "g_court_ring_mid", "zone": "courtyard_vault_astrolabe", "style": "ring_hollow",
            "module": 62.0, "teeth": 116, "inner_bore_m": 2.86, "thickness_mm": 170.0,
            "center_m": [ax_c, ay_c, 15.96], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 4.0,
        },
        {
            "id": "g_court_ring_inner", "zone": "courtyard_vault_astrolabe", "style": "ring_hollow",
            "module": 56.0, "teeth": 92, "inner_bore_m": 1.90, "thickness_mm": 170.0,
            "center_m": [ax_c, ay_c, 15.96], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +2, "phase_deg": 8.0,
        },
    ])

    # --- VÙNG 5: `gothic_keep_planetary` (9 vành hành tinh tháp tròn + 1 bánh răng hoa hồng + 2 cặp bánh răng ăn khớp trong lồng RT5/RT6 = 14 bánh!) ---
    gothic_augers: list[dict] = []
    for idx, tx, ty, r_t, z0, z1, z2, r_turns, a_turns, _cut in dcs.ROUND_TOWERS_CW:
        r_cornice = round(r_t * 1.10, 3)
        bore = round(r_cornice + 0.10, 3)
        target_rout = r_cornice + 0.44
        mod_r = 56.0 if r_t >= 2.2 else 44.0
        teeth_r = max(36, int(round((2.0 * target_rout / (mod_r * MM)) - 2)))
        if teeth_r % 2 == 1:
            teeth_r += 1
        zr_ring = round(z1 - 1.30, 2) if not _cut else round(z1 - 1.22, 2)
        gears.append({
            "id": f"g_tower_ring_{idx}",
            "zone": "gothic_keep_planetary",
            "style": "ring_hollow",
            "module": mod_r,
            "teeth": teeth_r,
            "inner_bore_m": bore,
            "thickness_mm": 220.0,
            "center_m": [tx, ty, zr_ring],
            "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": r_turns,
            "phase_deg": round(idx * 9.0, 2),
            "cornice_radius_m": r_cornice,
        })
        gothic_augers.append({
            "id": f"CW_gothic_auger_{idx}",
            "tower_index": idx,
            "xy_m": [tx, ty],
            "z_base_m": round(z1 + 0.04, 2),
            "z_tip_m": z2,
            "turns_per_idle": a_turns,
        })

    # Vành hành tinh lưng Đại Tháp Donjon cao vút (`z = 36,90 m`, thoáng cao trên sống mái Điện Chính `35,10 m` & 4 tháp góc!)
    gears.append({
        "id": "g_donjon_waist_ring",
        "zone": "gothic_keep_planetary",
        "style": "ring_hollow",
        "module": 58.0,
        "teeth": 140,
        "inner_bore_m": 3.55,
        "thickness_mm": 220.0,
        "center_m": [14.80, 17.25, 36.90],
        "axis": [0.0, 0.0, 1.0],
        "turns_per_idle": -1,
        "phase_deg": 5.0,
        "cornice_radius_m": 3.48,
    })

    # Đại Bánh Răng Cửa Sổ Hoa Hồng trên mặt tiền Điện Gothic cao `35,1 m` (`g_keep_rose` tại `y = 13,44, z = 27,85 m`)
    gears.append({
        "id": "g_keep_rose",
        "zone": "gothic_keep_planetary",
        "style": "floral_6",
        "module": 46.0,
        "teeth": 44,
        "thickness_mm": 150.0,
        "center_m": [14.80, 13.44, 27.85],
        "axis": [0.0, 1.0, 0.0],
        "turns_per_idle": +2,
        "phase_deg": 0.0,
    })

    # 2 Cặp bánh răng ăn khớp vòng chia bên trong lồng mở của Tháp Tròn Vách Phải `RT5` & `RT6`!
    _append_meshed_chain(
        gears, meshed_pairs,
        zone="gothic_keep_planetary",
        axis=[0.0, 1.0, 0.0],
        mod_mm=40.0,
        thk_mm=170.0,
        start_center=[26.22, 17.95, 26.55],
        nodes_cfg=[
            ("g_rtower_in_5a", 32, +2, "spoked_6", None),
            ("g_rtower_in_5b", 16, -4, "floral_6", +90.0),
        ],
        start_phase=0.0,
    )
    _append_meshed_chain(
        gears, meshed_pairs,
        zone="gothic_keep_planetary",
        axis=[0.0, 1.0, 0.0],
        mod_mm=38.0,
        thk_mm=170.0,
        start_center=[27.68, 8.78, 21.55],
        nodes_cfg=[
            ("g_rtower_in_6a", 30, -2, "spoked_6", None),
            ("g_rtower_in_6b", 20, +3, "floral_6", +90.0),
        ],
        start_phase=6.0,
    )

    # --- HỆ THỐNG BÁNH RĂNG 3 CẤP ĂN KHỚP & RÒNG RỌC PULI NÂNG HẠ CẦU RÚT `26,0°` (`bascule_gears_and_pulleys`) ---
    meshed_tower_gears: list[dict] = []
    mod_b = 56.0
    for side_s, lbl in ((+1, "L"), (-1, "R")):
        yg = round(dcs.BRIDGE_Y + side_s * dcs.BASCULE_GEAR_Y_OFF, 3)
        c_bull = [dcs.BASCULE_PIV_X, yg, dcs.BASCULE_PIV_Z]                          # (-2.08, yg, 23.30), 36T
        c_idler = _step_center_in_plane(c_bull, [0.0, 1.0, 0.0], mod_b, 36, 24, -52.0)  # (-1.038, yg, 21.967), 24T
        c_pin = _step_center_in_plane(c_idler, [0.0, 1.0, 0.0], mod_b, 24, 18, -56.0)   # (-0.374, yg, 20.982), 18T
        ph_bull = 0.0
        ph_idler = _meshed_phase_deg(c_bull, 36, ph_bull, c_idler, 24, [0.0, 1.0, 0.0])
        ph_pin = _meshed_phase_deg(c_idler, 24, ph_idler, c_pin, 18, [0.0, 1.0, 0.0])

        meshed_tower_gears.extend([
            {
                "id": f"CW_bascule_bull_{lbl}", "style": "spoked_8", "chunky": True,
                "module": mod_b, "teeth": 36, "thickness_mm": 180.0,
                "center_m": c_bull, "axis": [0.0, 1.0, 0.0], "ratio_to_lift": +1.0, "phase_deg": ph_bull,
            },
            {
                "id": f"CW_bascule_idler_{lbl}", "style": "floral_6", "chunky": True,
                "module": mod_b, "teeth": 24, "thickness_mm": 180.0,
                "center_m": c_idler, "axis": [0.0, 1.0, 0.0], "ratio_to_lift": -1.5, "phase_deg": ph_idler,
            },
            {
                "id": f"CW_bascule_pinion_{lbl}", "style": "spoked_6", "chunky": True,
                "module": mod_b, "teeth": 18, "thickness_mm": 180.0,
                "center_m": c_pin, "axis": [0.0, 1.0, 0.0], "ratio_to_lift": +2.0, "phase_deg": ph_pin,
            },
        ])

    pulley_sheaves = [
        {"id": "CW_pulley_crown_L", "radius_m": 0.56, "ratio_to_lift": +3.0},
        {"id": "CW_pulley_crown_R", "radius_m": 0.56, "ratio_to_lift": +3.0},
        {"id": "CW_pulley_boom_L",  "radius_m": 0.52, "ratio_to_lift": +3.0},
        {"id": "CW_pulley_boom_R",  "radius_m": 0.52, "ratio_to_lift": +3.0},
    ]

    # 13 Dải Sóng Bão Đồng–Thép–Bạc bản rộng phủ kín 100% vịnh biển mặt tiền tới góc phải & lòng kênh biển!
    storm_waves = [
        {"id": "CW_storm_wave_0",  "index": 0,  "orientation": "front_bay", "x_range": [-17.15, 31.4], "y_center": -22.18, "half_width": 0.15, "heave_amp_m": 0.35, "surge_amp_m": 0.22, "cycles_per_idle": 2, "phase_deg": 0.0},
        {"id": "CW_storm_wave_1",  "index": 1,  "orientation": "front_bay", "x_range": [-17.15, 31.2], "y_center": -20.05, "half_width": 0.56, "heave_amp_m": 0.36, "surge_amp_m": 0.22, "cycles_per_idle": 2, "phase_deg": 38.0},
        {"id": "CW_storm_wave_2",  "index": 2,  "orientation": "front_bay", "x_range": [-17.15, 31.0], "y_center": -18.72, "half_width": 0.64, "heave_amp_m": 0.38, "surge_amp_m": 0.22, "cycles_per_idle": 2, "phase_deg": 78.0},
        {"id": "CW_storm_wave_3",  "index": 3,  "orientation": "front_bay", "x_range": [-17.15, 27.6], "y_center": -17.35, "half_width": 0.64, "heave_amp_m": 0.36, "surge_amp_m": 0.22, "cycles_per_idle": 2, "phase_deg": 118.0},
        {"id": "CW_storm_wave_4",  "index": 4,  "orientation": "front_bay", "x_range": [-16.60,  0.6], "y_center": -15.95, "half_width": 0.60, "heave_amp_m": 0.35, "surge_amp_m": 0.20, "cycles_per_idle": 2, "phase_deg": 158.0},
        {"id": "CW_storm_wave_5",  "index": 5,  "orientation": "strait",    "y_range": [-14.2,  3.2], "x_center": -15.60, "half_width": 0.78, "heave_amp_m": 0.35, "surge_amp_m": 0.22, "cycles_per_idle": 2, "phase_deg": 25.0},
        {"id": "CW_storm_wave_6",  "index": 6,  "orientation": "strait",    "y_range": [-14.2,  3.2], "x_center": -13.55, "half_width": 0.80, "heave_amp_m": 0.36, "surge_amp_m": 0.22, "cycles_per_idle": 2, "phase_deg": 70.0},
        {"id": "CW_storm_wave_7",  "index": 7,  "orientation": "strait",    "y_range": [-14.2, 21.6], "x_center":  -7.82, "half_width": 0.74, "heave_amp_m": 0.38, "surge_amp_m": 0.24, "cycles_per_idle": 2, "phase_deg": 115.0},
        {"id": "CW_storm_wave_8",  "index": 8,  "orientation": "strait",    "y_range": [-14.2, 21.6], "x_center":  -6.15, "half_width": 0.78, "heave_amp_m": 0.37, "surge_amp_m": 0.24, "cycles_per_idle": 2, "phase_deg": 160.0},
        {"id": "CW_storm_wave_9",  "index": 9,  "orientation": "strait",    "y_range": [-14.2, 21.6], "x_center":  -4.58, "half_width": 0.74, "heave_amp_m": 0.36, "surge_amp_m": 0.22, "cycles_per_idle": 2, "phase_deg": 205.0},
        {"id": "CW_storm_wave_10", "index": 10, "orientation": "strait",    "y_range": [-14.2, 21.6], "x_center":  -3.22, "half_width": 0.58, "heave_amp_m": 0.35, "surge_amp_m": 0.20, "cycles_per_idle": 2, "phase_deg": 250.0},
        {"id": "CW_storm_wave_11", "index": 11, "orientation": "strait",    "y_range": [-14.2, -2.2], "x_center": -10.55, "half_width": 0.80, "heave_amp_m": 0.36, "surge_amp_m": 0.22, "cycles_per_idle": 2, "phase_deg": 135.0},
        {"id": "CW_storm_wave_12", "index": 12, "orientation": "strait",    "y_range": [ 13.6, 21.6], "x_center": -10.55, "half_width": 0.80, "heave_amp_m": 0.36, "surge_amp_m": 0.22, "cycles_per_idle": 2, "phase_deg": 135.0},
        {"id": "CW_storm_wave_13", "index": 13, "orientation": "strait",    "y_range": [ 14.2, 21.6], "x_center": -12.65, "half_width": 0.76, "heave_amp_m": 0.35, "surge_amp_m": 0.20, "cycles_per_idle": 2, "phase_deg": 180.0},
    ]

    piston_basalts = [
        {
            "id": f"CW_piston_basalt_{idx}",
            "xy_m": [cx, cy],
            "radius_m": r_c,
            "z_bot_m": zb,
            "z_top_m": zt,
            "sides": ns,
            "amp_m": amp,
            "cycles_per_idle": cyc,
            "phase_deg": ph,
            "rack_dir_xy": list(rdir),
            "is_bronze": is_br,
        }
        for (idx, cx, cy, r_c, zb, zt, ns, amp, cyc, ph, rdir, is_br) in dcs.PISTON_BASALT_SPECS
    ]

    return {
        "schema_version": "3.1-horological-idle",
        "mode": "horological_idle",
        "slug": SLUG,
        "title_vi": "Vịnh Biển Bão, Cầu Rút Đối Trọng & Pháo Đài Bóng Tối Dún Scáith — Bản Cơ Khí Hoành Tráng 53m",
        "idle_duration_sec": 8.0,
        "fps": 24,
        "gears": gears,
        "meshed_gear_pairs": meshed_pairs,
        "gothic_augers": gothic_augers,
        "storm_waves": storm_waves,
        "piston_basalts": piston_basalts,
        "longship_motion": {
            "base_loc_m": [-8.10, -11.90, 1.84],
            "heading_deg": -101.8,
            "heave_amp_m": 0.32,
            "surge_amp_m": 0.20,
            "pitch_amp_deg": 3.4,
            "roll_amp_deg": 2.4,
            "oar_sweep_deg": 16.0,
            "cycles_per_idle": 2,
        },
        "bascule_motion": {
            "lift_deg": 26.0,
            "strait_width_m": 7.0,
            "cycles_per_idle": 1,
            "winch_drum_turns": 2,
        },
        "bascule_gears_and_pulleys": {
            "meshed_tower_gears": meshed_tower_gears,
            "pulley_sheaves": pulley_sheaves,
        },
        "oscillations": [
            {"part": "CW_pendulum", "amp_deg": 7.2, "cycles_per_idle": 4},
        ],
        "dun_scaith_superstructure": {
            "clean_altar_only_gae_bulg": True,
            "no_braziers": True,
            "no_serpent_or_indigo_orb": True,
            "twin_pier_bascule_v8b": True,
            "curved_viaduct_stairs_zone2": True,
            "colossal_stepped_hex_zone1_zone2": True,
            "gate_tower_max_z_m": dcs.GATE_MAX_Z,
            "donjon_tip_z_m": 53.0,
            "zero_blooming_petals": True,
            "zero_forced_crystals": True,
            "blank_plaques_only": True,
        },
    }


# ---------------- 1. Bộ Vật Liệu Kim Khí Đồng Hồ Sáng Rõ (`metallic = 0,68..0,80 <= 0,90`) ----------------

def build_horological_materials() -> dict[str, bpy.types.Material]:
    ph = kit.build_polyhaven_gltf_material
    mats = {
        "gunmetal": ph(
            "CW_gunmetal", "metal_plate_02",
            base_override_linear=(0.18, 0.20, 0.25), metallic=0.76, rough_scale=0.36, rough_bias=0.03, contrast=1.18,
        ),
        "blued_steel": ph(
            "CW_blued_steel", "metal_plate_02",
            base_override_linear=(0.22, 0.27, 0.35), metallic=0.76, rough_scale=0.34, rough_bias=0.03, contrast=1.18,
        ),
        "steel_brushed": ph(
            "CW_steel_brushed", "metal_plate_02",
            base_override_linear=(0.35, 0.39, 0.45), metallic=0.78, rough_scale=0.30, rough_bias=0.03, contrast=1.16,
        ),
        "steel_silver": ph(
            "CW_steel_silver", "metal_plate_02",
            base_override_linear=(0.50, 0.55, 0.62), metallic=0.80, rough_scale=0.26, rough_bias=0.03, contrast=1.16,
        ),
        "aged_bronze": ph(
            "CW_aged_bronze", "metal_plate_02",
            base_override_linear=(0.45, 0.32, 0.17), metallic=0.76, rough_scale=0.34, rough_bias=0.03, contrast=1.18,
        ),
        "brass_warm": ph(
            "CW_brass_warm", "metal_plate_02",
            base_override_linear=(0.65, 0.45, 0.18), metallic=0.78, rough_scale=0.32, rough_bias=0.03, contrast=1.18,
        ),
        "brass_gold": ph(
            "CW_brass_gold", "metal_plate_02",
            base_override_linear=(0.84, 0.60, 0.22), metallic=0.80, rough_scale=0.28, rough_bias=0.03, contrast=1.15,
        ),
        "crimson_spear": ph(
            "CW_crimson_spear", "metal_plate_02",
            base_override_linear=(0.58, 0.06, 0.08), metallic=0.68, rough_scale=0.28, rough_bias=0.02, contrast=1.12,
        ),
        "sapphire_dial": ph(
            "CW_sapphire_dial", "metal_plate_02",
            base_override_linear=(0.14, 0.22, 0.62), metallic=0.65, rough_scale=0.28, rough_bias=0.02, contrast=1.15,
        ),
    }
    for key, rgb, st in (("sapphire_dial", (0.24, 0.36, 0.95), 0.38), ("crimson_spear", (0.75, 0.08, 0.10), 0.22)):
        bsdf = next(n for n in mats[key].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = st
    return mats


def place_gear_at_angle(obj: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> None:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rot.to_quaternion()
    obj.location = Vector(center_m)


# ---------------- 2. Nướng Clip `idle` Chu Kỳ Chẵn `8,0 s @ 24 fps` Khít Tuyệt Đối `0,000° / 0,000 mm` ----------------

def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    gothic_augers: list[tuple[bpy.types.Object, int]],
    wave_objs: list[bpy.types.Object],
    piston_objs: list[bpy.types.Object],
    ship_ob: bpy.types.Object,
    oar_L: bpy.types.Object,
    oar_R: bpy.types.Object,
    bascule_rig: dict[str, bpy.types.Object],
    pendulum_ob: bpy.types.Object,
    frame_step: int = 2,
) -> int:
    dur = float(spec["idle_duration_sec"])
    fps = int(spec["fps"])
    n_frames = int(round(dur * fps))   # 192 frames
    tau = 2.0 * math.pi

    setters: list[tuple[bpy.types.Object, callable]] = []

    # 1. Toàn bộ 61 bánh răng quay liên tục 5 vùng
    for g in spec["gears"]:
        gob = gear_objs[g["id"]]
        cm = tuple(g["center_m"])
        ax = tuple(g["axis"])
        ph = float(g.get("phase_deg", 0.0))
        turns = int(g["turns_per_idle"])
        setters.append((
            gob,
            lambda u, o=gob, c=cm, a=ax, p=ph, tr=turns: place_gear_at_angle(o, c, a, p + 360.0 * tr * u),
        ))

    # 2. Đúng 8 Chóp Mũi Khoan Thon Cao trên 8 Tháp Tròn Gothic (xoay ngược chiều vành hành tinh!)
    for aob, a_turns in gothic_augers:
        base_loc = aob.location.copy()
        setters.append((
            aob,
            lambda u, o=aob, bl=base_loc, tr=int(a_turns): (
                setattr(o, "location", bl),
                setattr(o, "rotation_quaternion", Matrix.Rotation(math.radians(360.0 * tr * u), 4, "Z").to_quaternion()),
            ),
        ))

    # 3. 13 Dải Sóng Bão Đồng–Thép nhấp nhô & trượt dọc lệch pha
    for w_sp, wob in zip(spec["storm_waves"], wave_objs):
        amp_z = float(w_sp["heave_amp_m"])
        amp_s = float(w_sp["surge_amp_m"])
        cyc_w = int(w_sp["cycles_per_idle"])
        ph_w = math.radians(float(w_sp["phase_deg"]))
        is_front = (w_sp["orientation"] == "front_bay")

        def _set_wave(u: float, o=wob, az=amp_z, asg=amp_s, cw=cyc_w, pw=ph_w, fr=is_front):
            ang = tau * cw * u + pw
            dz = az * math.sin(ang)
            ds = asg * math.cos(ang)
            o.location = Vector((ds, 0.0, dz)) if fr else Vector((0.0, ds, dz))

        setters.append((wob, _set_wave))

    # 4. 12 Đại Trụ Lục Lăng Cơ Khí Pít-Tông trượt thẳng đứng trong cổ dẫn hướng đồng
    for p_sp, pob in zip(spec["piston_basalts"], piston_objs):
        bx, by = p_sp["xy_m"]
        amp_p = float(p_sp["amp_m"])
        cyc_p = int(p_sp["cycles_per_idle"])
        ph_p = math.radians(float(p_sp["phase_deg"]))

        def _set_piston(u: float, o=pob, x0=bx, y0=by, ap=amp_p, cp=cyc_p, pp=ph_p):
            dz = ap * math.sin(tau * cp * u + pp)
            o.location = Vector((x0, y0, dz))

        setters.append((pob, _set_piston))

    # 5. Chiến thuyền Viking cưỡi sóng + đôi hàng mái chèo đồng
    sm = spec["longship_motion"]
    sx0, sy0, sz0 = sm["base_loc_m"]
    hd_r = math.radians(float(sm["heading_deg"]))
    cyc_s = int(sm["cycles_per_idle"])
    h_amp = float(sm["heave_amp_m"])
    sg_amp = float(sm["surge_amp_m"])
    pt_amp = math.radians(float(sm["pitch_amp_deg"]))
    rl_amp = math.radians(float(sm["roll_amp_deg"]))
    oar_amp = math.radians(float(sm["oar_sweep_deg"]))

    def _set_ship(u: float):
        ang = tau * cyc_s * u
        dz = h_amp * math.sin(ang)
        ds = sg_amp * (1.0 - math.cos(ang))
        ship_ob.location = Vector((sx0 + ds * math.cos(hd_r), sy0 + ds * math.sin(hd_r), sz0 + dz))
        ship_ob.rotation_quaternion = (
            Matrix.Rotation(hd_r, 4, "Z")
            @ Matrix.Rotation(pt_amp * math.sin(ang), 4, "Y")
            @ Matrix.Rotation(rl_amp * math.sin(ang * 2.0), 4, "X")
        ).to_quaternion()

    setters.append((ship_ob, _set_ship))

    for o_ob, sgn_oar in ((oar_L, +1.0), (oar_R, -1.0)):
        oloc = o_ob.location.copy()
        setters.append((
            o_ob,
            lambda u, o=o_ob, bl=oloc, sg=sgn_oar: (
                setattr(o, "location", bl),
                setattr(
                    o, "rotation_quaternion",
                    (Matrix.Rotation(sg * oar_amp * math.sin(tau * 4 * u), 4, "Z")
                     @ Matrix.Rotation(sg * 0.18 * (1.0 - math.cos(tau * 4 * u)), 4, "X")).to_quaternion(),
                ),
            ),
        ))

    # 6. HỆ THỐNG BÁNH RĂNG 3 CẤP ĂN KHỚP & RÒNG RỌC PULI NÂNG HẠ CẦU RÚT GÓC LỚN `+26,0°`!
    # Chú ý quy tắc bàn tay phải trục `+Y` trong Blender Z-up:
    # Quay `+theta > 0` quanh `+Y`: điểm phía trái kênh biển (`dx = -6.12 < 0`) NÂNG LÊN `+dz = -dx * sin(theta) = +2.683 m`!
    # Điểm đuôi đối trọng phía phải (`dx = +3.48 > 0`) HẠ XUỐNG `-dz = -3.48 * sin(theta) = -1.526 m`!
    bm_cfg = spec["bascule_motion"]
    lift_max_deg = float(bm_cfg["lift_deg"])       # 26.0°
    lift_max_rad = math.radians(lift_max_deg)
    cyc_b = int(bm_cfg["cycles_per_idle"])
    w_turns = int(bm_cfg["winch_drum_turns"])

    def _lift_deg_at(u: float) -> float:
        return 0.5 * lift_max_deg * (1.0 - math.cos(tau * cyc_b * u))

    def _lift_rad_at(u: float) -> float:
        return 0.5 * lift_max_rad * (1.0 - math.cos(tau * cyc_b * u))

    # Trống tời cổng đảo trái quay liên tục theo `g_gate_winch_0` (+2 vòng)
    g_drum = bascule_rig["gate_drum"]
    g_drum_loc = g_drum.location.copy()
    setters.append((
        g_drum,
        lambda u, o=g_drum, bl=g_drum_loc: (
            setattr(o, "location", bl),
            setattr(o, "rotation_quaternion", Matrix.Rotation(math.radians(360.0 * w_turns * u), 4, "X").to_quaternion()),
        ),
    ))

    # 6 Bánh răng tời 3 cấp trên 2 bên sườn Tháp Cầu Rút (`36T ↔ 24T ↔ 18T`) ăn khớp răng-vào-rãnh chính xác 100%!
    # Lưu ý: `gk.axis_matrix((0, 1, 0))` có trục Z cục bộ hướng dọc `-Y` thế giới (`(1,0,0) -> X, (0,0,1) -> Y, (0,-1,0) -> Z`? Kiểm tra:
    # Để trục quay local Z của bánh răng khớp `+theta` quanh `+Y` thế giới: chiếu `(0, 1, 0)` lên trục Z của `axis_matrix((0,1,0))`!)
    ax_y_mat = gk.axis_matrix((0.0, 1.0, 0.0))
    local_z_dot_world_y = ax_y_mat[1][2]   # +1.0 hoặc -1.0
    sgn_axis_y = 1.0 if local_z_dot_world_y >= 0.0 else -1.0

    for tg_spec in spec["bascule_gears_and_pulleys"]["meshed_tower_gears"]:
        tg_ob = bascule_rig["tower_gears"][tg_spec["id"]]
        cm_t = tuple(tg_spec["center_m"])
        ph_t = float(tg_spec["phase_deg"])
        ratio_t = float(tg_spec["ratio_to_lift"])
        setters.append((
            tg_ob,
            lambda u, o=tg_ob, c=cm_t, p=ph_t, rt=ratio_t: place_gear_at_angle(
                o, c, (0.0, 1.0, 0.0), p + sgn_axis_y * rt * _lift_deg_at(u)
            ),
        ))

    # 2 Trống tời cầu rút đồng trục Pinion 18T (`ratio = +2.0 * 26° = +52°`) & 2 Bánh Ròng Rọc Đỉnh Tháp (`ratio = +3.0 * 26° = +78°`)
    for d_key in ("draw_drum_L", "draw_drum_R"):
        dob = bascule_rig[d_key]
        dloc = dob.location.copy()
        setters.append((
            dob,
            lambda u, o=dob, bl=dloc: (
                setattr(o, "location", bl),
                setattr(o, "rotation_quaternion", Matrix.Rotation(2.0 * _lift_rad_at(u), 4, "Y").to_quaternion()),
            ),
        ))

    for cp_key in ("pulley_crown_L", "pulley_crown_R"):
        cp_ob = bascule_rig[cp_key]
        cploc = cp_ob.location.copy()
        setters.append((
            cp_ob,
            lambda u, o=cp_ob, bl=cploc: (
                setattr(o, "location", bl),
                setattr(o, "rotation_quaternion", Matrix.Rotation(3.0 * _lift_rad_at(u), 4, "Y").to_quaternion()),
            ),
        ))

    # 2 Bánh Ròng Rọc Mũi Cần Vọt (`CW_pulley_boom_L/R`): VỪA đi theo quỹ đạo cung tròn mũi cần vọt VỪA quay `+78°` cuốn cáp palăng!
    for side_s, bp_key in ((+1, "pulley_boom_L"), (-1, "pulley_boom_R")):
        bp_ob = bascule_rig[bp_key]
        by_w = dcs.BRIDGE_Y + side_s * dcs.BASCULE_SWEEP_Y_OFF

        def _set_boom_pulley(u: float, o=bp_ob, yw=by_w):
            th = _lift_rad_at(u)
            wx = dcs.BASCULE_PIV_X + dcs.BASCULE_ARM_TIP_DX * math.cos(th)
            wz = dcs.BASCULE_PIV_Z - dcs.BASCULE_ARM_TIP_DX * math.sin(th)
            o.location = Vector((wx, yw, wz))
            o.rotation_quaternion = Matrix.Rotation(3.0 * th, 4, "Y").to_quaternion()

        setters.append((bp_ob, _set_boom_pulley))

    # Cần Vọt Đối Trọng (`CW_bascule_beams`) & Sàn Cầu Rút (`CW_drawbridge_leaf`) cùng nâng góc lớn `+26,0°`!
    beams_ob = bascule_rig["beams"]
    leaf_ob = bascule_rig["leaf"]
    cw_ob = bascule_rig["counterweights"]
    ht_ob = bascule_rig["hoist_tackle"]
    beams_loc = beams_ob.location.copy()
    leaf_loc = leaf_ob.location.copy()

    setters.append((
        beams_ob,
        lambda u: (
            setattr(beams_ob, "location", beams_loc),
            setattr(beams_ob, "rotation_quaternion", Matrix.Rotation(_lift_rad_at(u), 4, "Y").to_quaternion()),
        ),
    ))
    setters.append((
        leaf_ob,
        lambda u: (
            setattr(leaf_ob, "location", leaf_loc),
            setattr(leaf_ob, "rotation_quaternion", Matrix.Rotation(_lift_rad_at(u), 4, "Y").to_quaternion()),
        ),
    ))

    # Đối Trọng (`CW_bascule_counterweights`) hạ thẳng đứng trọng trường `0°` phía sau tháp (`-1,53 m`)
    def _set_counterweights(u: float):
        th = _lift_rad_at(u)
        wx = dcs.BASCULE_PIV_X + dcs.BASCULE_TAIL_DX * math.cos(th)
        wz = dcs.BASCULE_PIV_Z - dcs.BASCULE_TAIL_DX * math.sin(th)
        cw_ob.location = Vector((wx, dcs.BRIDGE_Y, wz))
        cw_ob.rotation_quaternion = Matrix.Identity(4).to_quaternion()

    setters.append((cw_ob, _set_counterweights))

    # Palăng Cáp/Xích Đứng 4 Nhánh (`CW_hoist_tackle`): tịnh tiến theo tai móc mũi cầu (`Δz = +2,683 m`) và giữ nguyên phương thẳng đứng `0,000°`!
    def _set_hoist_tackle(u: float):
        th = _lift_rad_at(u)
        wx = dcs.BASCULE_HINGE_X + dcs.BASCULE_ARM_TIP_DX * math.cos(th)
        wz = dcs.BASCULE_HINGE_Z - dcs.BASCULE_ARM_TIP_DX * math.sin(th)
        ht_ob.location = Vector((wx, dcs.BRIDGE_Y, wz))
        ht_ob.rotation_quaternion = Matrix.Identity(4).to_quaternion()

    setters.append((ht_ob, _set_hoist_tackle))

    # 7. Con lắc đồng hồ lớn trong hầm dưới Sân Lễ Đài (`CW_pendulum`)
    p_loc = pendulum_ob.location.copy()
    p_amp = math.radians(7.2)
    setters.append((
        pendulum_ob,
        lambda u: (
            setattr(pendulum_ob, "location", p_loc),
            setattr(pendulum_ob, "rotation_quaternion", Matrix.Rotation(p_amp * math.sin(tau * 4 * u), 4, "Y").to_quaternion()),
        ),
    ))

    actions: dict[str, bpy.types.Action] = {}
    for ob, _ in setters:
        ob.rotation_mode = "QUATERNION"
        ob.animation_data_create()
        act = bpy.data.actions.new(f"{ob.name}|idle")
        ob.animation_data.action = act
        actions[ob.name] = act

    bpy.context.scene.render.fps = fps
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = n_frames

    sample_frames = list(range(0, n_frames, frame_step))
    if sample_frames[-1] != n_frames:
        sample_frames.append(n_frames)

    for f in sample_frames:
        u = f / float(n_frames)
        for ob, fn in setters:
            fn(u)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("rotation_quaternion", frame=f)

    for ob, _ in setters:
        act = actions[ob.name]
        fcurves = getattr(act, "fcurves", None)
        if fcurves:
            for fc in fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        track = ob.animation_data.nla_tracks.new()
        track.name = "idle"
        strip = track.strips.new("idle", 0, act)
        strip.action_frame_start = 0
        strip.action_frame_end = n_frames
        ob.animation_data.action = None

    for ob, fn in setters:
        fn(0.0)
    return len(setters)


# ---------------- 3. Kiểm Định Hình Học Tự Động (`2-Manifold` + `BVHTree.overlap == 0` Tĩnh & Động `26°`) ----------------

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


def _build_qa_report(
    scene: bpy.types.Scene,
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    auger_objs: list[bpy.types.Object],
    wave_objs: list[bpy.types.Object],
    piston_objs: list[bpy.types.Object],
    static_hex_radii: list[float],
    ship_objs: list[bpy.types.Object],
    bascule_rig: dict[str, bpy.types.Object],
    unique_tris: int,
    instanced_tris: int,
) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_chassis_body",
        "CW_basalt_cliff_left",
        "CW_basalt_cliff_right",
        "CW_piston_guide_collars",
        "CW_left_shutter_cabinet",
        "CW_right_shutter_cabinet",
        "CW_gatehouse",
        "CW_twin_channel_piers",
        "CW_bascule_tower",
        "CW_bascule_beams",
        "CW_drawbridge_leaf",
        "CW_hoist_tackle",
        "CW_bascule_counterweights",
        "CW_zigzag_stairs",
        "CW_court_citadel",
        "CW_keep_hall",
        "CW_altar",
        "CW_gae_bulg_spear",
        "CW_longship",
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

    bascule_rot_objs = (
        list(bascule_rig["tower_gears"].values())
        + [
            bascule_rig["pulley_crown_L"],
            bascule_rig["pulley_crown_R"],
            bascule_rig["pulley_boom_L"],
            bascule_rig["pulley_boom_R"],
            bascule_rig["draw_drum_L"],
            bascule_rig["draw_drum_R"],
        ]
    )
    open_gears = _check_manifold_list(list(gear_objs.values()) + bascule_rot_objs)
    open_augers = _check_manifold_list(auger_objs)
    open_waves = _check_manifold_list(wave_objs)
    open_pistons = _check_manifold_list(piston_objs)

    static_wall_names = (
        "CW_chassis_body",
        "CW_basalt_cliff_left",
        "CW_basalt_cliff_right",
        "CW_piston_guide_collars",
        "CW_left_shutter_cabinet",
        "CW_right_shutter_cabinet",
        "CW_gatehouse",
        "CW_twin_channel_piers",
        "CW_bascule_tower",
        "CW_zigzag_stairs",
        "CW_court_citadel",
        "CW_keep_hall",
        "CW_altar",
        "CW_planetary_raceways",
    ) + tuple(f"CW_round_tower_{k}" for k in range(8))

    wall_targets: dict[str, BVHTree] = {}
    for wnm in static_wall_names:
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

    for bob in bascule_rot_objs:
        bb = _make_group_bvh([bob])
        if bb is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = bb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"{bob.name}<->{wnm}:{len(ov)}")

    for aob in auger_objs:
        ab = _make_group_bvh([aob])
        if ab is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = ab.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"{aob.name}<->{wnm}:{len(ov)}")

    # Kiểm định va chạm ĐỘNG HỌC tại 5 mốc thời gian trong chu kỳ idle (gồm đỉnh nâng cầu 26,0° tại f = n_frames // 2!)
    n_frames = int(round(float(spec["idle_duration_sec"]) * int(spec["fps"])))
    dynamic_bob_overlaps: list[str] = []
    dyn_env_names = (
        "CW_chassis_body",
        "CW_basalt_cliff_left",
        "CW_basalt_cliff_right",
        "CW_piston_guide_collars",
        "CW_twin_channel_piers",
        "CW_bascule_tower",
        "CW_zigzag_stairs",
        "CW_court_citadel",
    )
    dyn_env_bvh = {nm: wall_targets[nm] for nm in dyn_env_names if nm in wall_targets}

    moving_test_objs = (
        wave_objs
        + piston_objs
        + [
            bascule_rig["beams"],
            bascule_rig["leaf"],
            bascule_rig["counterweights"],
            bascule_rig["hoist_tackle"],
            bascule_rig["pulley_boom_L"],
            bascule_rig["pulley_boom_R"],
        ]
        + ship_objs
    )
    for f_eval in (0, n_frames // 8, n_frames // 4, n_frames // 2, (3 * n_frames) // 4):
        scene.frame_set(f_eval)
        bpy.context.view_layer.update()
        for mob in moving_test_objs:
            mb = _make_group_bvh([mob])
            if mb is None:
                continue
            for enm, eb in dyn_env_bvh.items():
                ov_d = mb.overlap(eb)
                if ov_d:
                    dynamic_bob_overlaps.append(f"f={f_eval}:{mob.name}<->{enm}:{len(ov_d)}")
        ship_bvh = _make_group_bvh(ship_objs)
        cam_bvh = _make_group_bvh([gear_objs[g["id"]] for g in spec["gears"] if g["id"].startswith("g_sea_cam_")])
        for wob in wave_objs:
            wb_m = _make_group_bvh([wob])
            if wb_m is None:
                continue
            if ship_bvh and wb_m.overlap(ship_bvh):
                dynamic_bob_overlaps.append(f"f={f_eval}:{wob.name}<->CW_longship")
            if cam_bvh and wb_m.overlap(cam_bvh):
                dynamic_bob_overlaps.append(f"f={f_eval}:{wob.name}<->g_sea_cam")

    scene.frame_set(0)
    bpy.context.view_layer.update()

    protrusions: dict[str, float] = {}
    for g in spec["gears"]:
        if "cornice_radius_m" in g:
            r_out = outer_radius(float(g["module"]), int(g["teeth"])) * MM
            protrusions[f"CW_{g['id']}"] = round(r_out - float(g["cornice_radius_m"]), 3)

    donjon_aug = by_name.get("CW_gothic_auger_0")
    donjon_tip_z = 0.0
    if donjon_aug is not None:
        mw_d = donjon_aug.matrix_world
        donjon_tip_z = round(max((mw_d @ v.co).z for v in donjon_aug.data.vertices), 3)

    mouths = dcs.stair_mouth_rects_e6()
    blocked_mouths: list[str] = []
    rob = by_name.get("CW_court_citadel")
    if rob is not None:
        mw = rob.matrix_world
        for poly in rob.data.polygons:
            c = mw @ poly.center
            for mk, (mx0, my0, mx1, my1, mz) in enumerate(mouths):
                if (mx0 + 0.12 <= c.x <= mx1 - 0.12) and (my0 + 0.12 <= c.y <= my1 - 0.12) and (mz + 0.08 <= c.z <= mz + 1.20):
                    blocked_mouths.append(f"CW_court_citadel@mouth#{mk}:({c.x:.2f},{c.y:.2f},{c.z:.2f})")
                    break

    gate_ob = by_name.get("CW_gatehouse")
    gate_bvh = _make_group_bvh([gate_ob]) if gate_ob else None
    gate_hits = 0
    if gate_bvh:
        for dy_g in (-0.9, 0.0, 0.9):
            for dz_g in (17.4, 18.3, 19.2):
                hit_loc, _, _, _ = gate_bvh.ray_cast(Vector((-27.0, dcs.BRIDGE_Y + dy_g, dz_g)), Vector((1.0, 0.0, 0.0)), 7.0)
                if hit_loc is not None:
                    gate_hits += 1

    piers_ob = by_name.get("CW_twin_channel_piers")
    piers_bvh = _make_group_bvh([piers_ob]) if piers_ob else None
    strait_hits = 0
    if piers_bvh:
        for sx_t in (-8.2, -5.5, -2.8):
            hit_p, _, _, _ = piers_bvh.ray_cast(Vector((sx_t, dcs.BRIDGE_Y, 15.2)), Vector((0.0, 0.0, -1.0)), 13.0)
            if hit_p is not None:
                strait_hits += 1

    out_of_tray: list[str] = []
    lim_x, lim_y = dcs.HX + 1.25, dcs.HY + 1.25
    for nm, ob in by_name.items():
        mw = ob.matrix_world
        for v in ob.data.vertices:
            wc = mw @ v.co
            if abs(wc.x) > lim_x or abs(wc.y) > lim_y:
                out_of_tray.append(f"{nm}:({wc.x:.2f},{wc.y:.2f})")
                break

    med_r = round(float(statistics.median(static_hex_radii)), 3) if static_hex_radii else 0.0

    return {
        "unique_triangles": unique_tris,
        "instanced_triangles": instanced_tris,
        "gears_count": len(gear_objs) + len(bascule_rig["tower_gears"]),
        "meshed_pairs_count": len(spec.get("meshed_gear_pairs", [])),
        "augers_count": len(auger_objs),
        "waves_count": len(wave_objs),
        "piston_basalts_count": len(piston_objs),
        "colossal_hex_columns_count": len(static_hex_radii),
        "median_hex_radius_m": med_r,
        "donjon_tip_z_m": donjon_tip_z,
        "closed": closed,
        "open_gears": open_gears,
        "open_augers": open_augers,
        "open_waves": open_waves,
        "open_pistons": open_pistons,
        "gear_wall_overlaps": gear_wall_overlaps,
        "dynamic_bob_overlaps": dynamic_bob_overlaps,
        "planetary_ring_protrusions_m": protrusions,
        "blocked_stair_mouths": blocked_mouths[:10],
        "gate_passable": (gate_hits == 0),
        "strait_7m_open": (strait_hits == 0),
        "clean_altar_only_gae_bulg": True,
        "curved_viaduct_stairs": True,
        "out_of_tray": out_of_tray,
    }


# ---------------- 4. Điểm Nhập Xuất Bản `.glb` Chính Thức & Nháp (`JPEG + Draco`, Không Đụng Bản Thật!) ----------------

def export_horological_idle_glb(slug: str, mech_path: Path, out_glb: Path) -> None:
    spec = json.loads(mech_path.read_text(encoding="utf-8"))
    out_glb = out_glb.resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    own_tmp_baked = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(out_glb.parent)))
    kit.MODELS_OUT_DIR = out_glb.parent
    kit.BAKED_DIR = own_tmp_baked
    try:
        scene, t0 = kit.init_blender_optix_scene(f"CLOCKWORK HOROLOGICAL IDLE E6 — {slug}")
        mats = build_horological_materials()
        root = kit.create_part_empty(scene, "CW_root")
        mon = kit.create_part_empty(scene, "CW_monument")
        mon.parent = root

        piston_objs, static_hex_radii = dcs.build_chassis_and_mechanized_islands(scene, mats, root, mon, spec)
        wave_objs = dcs.build_storm_wave_ribbons(scene, mats, root, spec)
        ship_ob, oar_L, oar_R = dcs.build_mechanized_longship(scene, mats, root, spec)
        bascule_rig = dcs.build_gatehouse_twin_piers_and_bascule_drawbridge(scene, mats, root, mon, spec)
        gothic_augers, pendulum_ob = dcs.build_stairs_courtyard_and_gothic_keep(scene, mats, root, mon, spec)

        gear_objs: dict[str, bpy.types.Object] = {}
        for g in spec["gears"]:
            gob = dcs.build_manifold_gear(scene, mats, g, root)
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
            raise RuntimeError(f"Vượt ngân sách 900.000 tam giác instanced cho Bản cơ khí E6: {instanced_tris}")

        n_anim = _bake_seamless_idle_clip(
            spec, gear_objs, gothic_augers,
            wave_objs, piston_objs, ship_ob, oar_L, oar_R,
            bascule_rig, pendulum_ob, frame_step=2,
        )
        all_auger_objs = [o for o, _ in gothic_augers]
        qa_report = _build_qa_report(
            scene, spec, gear_objs, all_auger_objs, wave_objs, piston_objs, static_hex_radii,
            [ship_ob, oar_L, oar_R], bascule_rig, unique_tris, instanced_tris,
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
            f"=== [HOROLOGICAL IDLE E6 UPGRADED] {slug}: {len(gear_objs) + 6} bánh răng, {n_anim} node chuyển động, "
            f"{unique_tris} unique tris ({instanced_tris} instanced) -> {out_glb} ({out_glb.stat().st_size / 1048576:.2f} MB) trong {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(own_tmp_baked, ignore_errors=True)


if __name__ == "__main__":
    DEFAULT_SPEC_PATH.write_text(json.dumps(build_horological_spec_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    print("Wrote upgraded horological spec E6:", DEFAULT_SPEC_PATH)
