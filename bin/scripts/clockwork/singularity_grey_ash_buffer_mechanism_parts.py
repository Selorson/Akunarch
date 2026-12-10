r"""
Akunarch E8-A — Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh
(`singularity-grey-ash-buffer` / `e8_post_apoc_america_khu9`):
BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ & CÔNG NGHIỆP HẠNG NẶNG (Chế độ C — `horological_idle`, `8,0 s @ 24 fps`, `0,000° / 0,000 mm` giật).

Được `assemble_mechanism_glb.py` tự động gọi qua `export_horological_idle_glb(slug, mech_path, out_glb)`.
Chạy trực tiếp file này (`py -3.13 singularity_grey_ash_buffer_mechanism_parts.py`) sẽ xuất mới đặc tả
`projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer.mechanism.json`.
"""
from __future__ import annotations

import json
import math
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(HERE), str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import singularity_grey_ash_buffer_real_layout as lay  # noqa: E402
from gear_math import outer_radius  # noqa: E402

MM = 0.001
SLUG = "singularity-grey-ash-buffer"
DEFAULT_SPEC_PATH = Path(r"E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer.mechanism.json")
CORE_LIFT_Z = 2.60


# ==============================================================================
# 1. SINH ĐẶC TẢ CƠ CẤU CHẾ ĐỘ C (`HOROLOGICAL_IDLE`, `8,0 S @ 24 FPS`)
# ==============================================================================

def build_horological_spec_dict() -> dict:
    gears: list[dict] = []

    # --- VÙNG 1: `chassis_bays` (17 Đại bánh răng truyền động trong 4 khoang hộp bệ thép 70x70m) ---
    # 1A. Khoang gầm trái (`y = -32.35 / -30.65`, ăn khớp chuẩn vòng chia 72T ↔ 72T ↔ 36T, m = 134 mm -> Ø 9,92 m!)
    gears.extend([
        {
            "id": "g_bayL_main_0", "zone": "chassis_bays", "style": "spoked_6", "heavy_drum": True,
            "module": 134.0, "teeth": 72, "thickness_mm": 540.0,
            "center_m": [-27.80, -32.35, 3.85], "axis": [0.0, -1.0, 0.0],
            "turns_per_idle": +1, "phase_deg": 4.0,
        },
        {
            "id": "g_bayL_main_1", "zone": "chassis_bays", "style": "spoked_6", "heavy_drum": True,
            "module": 134.0, "teeth": 72, "thickness_mm": 540.0,
            "center_m": [-18.152, -32.35, 3.85], "axis": [0.0, -1.0, 0.0],
            "turns_per_idle": -1, "phase_deg": 1.0,
        },
        {
            "id": "g_bayL_pinion", "zone": "chassis_bays", "style": "floral_6", "heavy_drum": True,
            "module": 134.0, "teeth": 36, "thickness_mm": 500.0,
            "center_m": [-13.125, -32.35, 9.055], "axis": [0.0, -1.0, 0.0],
            "turns_per_idle": +2, "phase_deg": 6.0,
        },
        {
            "id": "g_bayL_deep_0", "zone": "chassis_bays", "style": "floral_6", "heavy_drum": True,
            "module": 118.0, "teeth": 60, "thickness_mm": 440.0,
            "center_m": [-23.20, -30.65, 5.20], "axis": [0.0, -1.0, 0.0],
            "turns_per_idle": -1, "phase_deg": 11.0,
        },
        {
            "id": "g_bayL_deep_1", "zone": "chassis_bays", "style": "spoked_6", "heavy_drum": True,
            "module": 112.0, "teeth": 48, "thickness_mm": 440.0,
            "center_m": [-14.20, -30.65, 3.10], "axis": [0.0, -1.0, 0.0],
            "turns_per_idle": +2, "phase_deg": 15.0,
        },
    ])

    # 1B. Khoang mũi trước `(+35, -35)`: Chồng 3 đại bánh răng ngang Ø 8,54 m + Đôi bánh đà ống chỉ mũi trước đan xen cao độ
    gears.extend([
        {
            "id": "g_front_tier0", "zone": "chassis_bays", "style": "spoked_8", "heavy_drum": True,
            "module": 122.0, "teeth": 68, "thickness_mm": 540.0,
            "center_m": [25.60, -29.60, -0.55], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +1, "phase_deg": 0.0,
        },
        {
            "id": "g_front_tier1", "zone": "chassis_bays", "style": "floral_6", "heavy_drum": True,
            "module": 122.0, "teeth": 64, "thickness_mm": 520.0,
            "center_m": [25.60, -29.60, +1.65], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 8.0,
        },
        {
            "id": "g_front_tier2", "zone": "chassis_bays", "style": "spoked_8", "heavy_drum": True,
            "module": 122.0, "teeth": 68, "thickness_mm": 540.0,
            "center_m": [25.60, -29.60, +3.85], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +1, "phase_deg": 14.0,
        },
        {
            "id": "g_front_spool_bot", "zone": "chassis_bays", "style": "spoked_6", "heavy_drum": True,
            "module": 110.0, "teeth": 40, "thickness_mm": 720.0,
            "center_m": [32.15, -32.15, +0.45], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -2, "phase_deg": 3.0,
        },
        {
            "id": "g_front_spool_top", "zone": "chassis_bays", "style": "floral_6", "heavy_drum": True,
            "module": 110.0, "teeth": 40, "thickness_mm": 720.0,
            "center_m": [32.15, -32.15, +2.85], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +2, "phase_deg": 12.0,
        },
    ])

    # 1C. Khoang ống thủy lực đồng đỏ mặt phải-trước (`x = +35, y ∈ [-23..-3]`): Chồng 3 đại bánh răng trống đồng + Bánh thoát con lắc
    gears.extend([
        {
            "id": "g_midR_tier0", "zone": "chassis_bays", "style": "spoked_8", "heavy_drum": True,
            "module": 124.0, "teeth": 68, "thickness_mm": 540.0,
            "center_m": [27.90, -14.20, -0.50], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 5.0,
        },
        {
            "id": "g_midR_tier1", "zone": "chassis_bays", "style": "floral_6", "heavy_drum": True,
            "module": 124.0, "teeth": 64, "thickness_mm": 520.0,
            "center_m": [27.90, -14.20, +1.75], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +1, "phase_deg": 11.0,
        },
        {
            "id": "g_midR_tier2", "zone": "chassis_bays", "style": "spoked_8", "heavy_drum": True,
            "module": 124.0, "teeth": 68, "thickness_mm": 540.0,
            "center_m": [27.90, -14.20, +4.00], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 17.0,
        },
        {
            "id": "g_escapement", "zone": "chassis_bays", "style": "floral_6",
            "module": 96.0, "teeth": 32, "thickness_mm": 360.0,
            "center_m": [32.35, 2.20, 2.20], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": +3, "phase_deg": 0.0,
        },
    ])

    # 1D. Khoang cao nguyên mặt phải (`x = +35, y ∈ [12.6..33.4]`): Tam giác 3 đại bánh răng ăn khớp 84T ↔ 42T ↔ 42T (Ø 11,35 m!) + Bánh sâu
    gears.extend([
        {
            "id": "g_bayR_giant", "zone": "chassis_bays", "style": "spoked_8", "heavy_drum": True,
            "module": 132.0, "teeth": 84, "thickness_mm": 560.0,
            "center_m": [32.45, 27.10, 5.10], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": +1, "phase_deg": 2.0,
        },
        {
            "id": "g_bayR_mid", "zone": "chassis_bays", "style": "spoked_6", "heavy_drum": True,
            "module": 132.0, "teeth": 42, "thickness_mm": 520.0,
            "center_m": [32.45, 20.547, 10.220], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": -2, "phase_deg": 4.0,
        },
        {
            "id": "g_bayR_low", "zone": "chassis_bays", "style": "spoked_6", "heavy_drum": True,
            "module": 132.0, "teeth": 42, "thickness_mm": 520.0,
            "center_m": [32.45, 18.117, 5.237], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": +2, "phase_deg": 8.0,
        },
        {
            "id": "g_bayR_deep", "zone": "chassis_bays", "style": "floral_6", "heavy_drum": True,
            "module": 118.0, "teeth": 56, "thickness_mm": 440.0,
            "center_m": [30.55, 23.20, 4.60], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": -1, "phase_deg": 10.0,
        },
    ])

    # --- VÙNG 2: `urban_and_bridges` (6 bánh răng: 3 bánh răng hành tinh lòng Tháp Khung Cơ Khí + Vành cổ Art Deco + 2 Tời cáp Cầu Treo) ---
    sx_sp, sy_sp = lay.SKYSCRAPER_SPIRE_XY
    sx_ad, sy_ad = lay.SKYSCRAPER_ARTDECO_XY
    gears.extend([
        {
            "id": "g_spire_0", "zone": "urban_and_bridges", "style": "ring_hollow",
            "module": 92.0, "teeth": 38, "inner_bore_m": 0.96, "thickness_mm": 300.0,
            "center_m": [sx_sp, sy_sp, 31.40], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +2, "phase_deg": 0.0,
        },
        {
            "id": "g_spire_1", "zone": "urban_and_bridges", "style": "ring_hollow",
            "module": 88.0, "teeth": 36, "inner_bore_m": 0.94, "thickness_mm": 290.0,
            "center_m": [sx_sp, sy_sp, 35.40], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -2, "phase_deg": 7.0,
        },
        {
            "id": "g_spire_2", "zone": "urban_and_bridges", "style": "ring_hollow",
            "module": 84.0, "teeth": 34, "inner_bore_m": 0.92, "thickness_mm": 280.0,
            "center_m": [sx_sp, sy_sp, 39.20], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +2, "phase_deg": 14.0,
        },
        {
            "id": "g_artdeco_collar", "zone": "urban_and_bridges", "style": "ring_hollow",
            "module": 88.0, "teeth": 68, "inner_bore_m": 2.66, "thickness_mm": 280.0,
            "center_m": [sx_ad, sy_ad, 43.00], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 5.0,
        },
        {
            "id": "g_bridge_winch_S", "zone": "urban_and_bridges", "style": "spoked_6",
            "module": 72.0, "teeth": 28, "thickness_mm": 280.0,
            "center_m": [-15.20, -31.00, 17.05], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": +2, "phase_deg": 0.0,
        },
        {
            "id": "g_bridge_winch_N", "zone": "urban_and_bridges", "style": "spoked_6",
            "module": 72.0, "teeth": 28, "thickness_mm": 280.0,
            "center_m": [-7.55, -3.10, 24.05], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": -2, "phase_deg": 6.0,
        },
    ])

    # --- VÙNG 3: `viaduct_and_defenses` (6 bánh răng: 3 bánh răng truyền động sườn Cầu Cạn + 2 bánh đà Tàu Bọc Thép + Vành xoay Đài Pháo ZU-23) ---
    gears.extend([
        {
            "id": "g_viaduct_0", "zone": "viaduct_and_defenses", "style": "spoked_6",
            "module": 82.0, "teeth": 32, "thickness_mm": 260.0,
            "center_m": [13.52, -21.80, 14.65], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": +2, "phase_deg": 0.0,
        },
        {
            "id": "g_viaduct_1", "zone": "viaduct_and_defenses", "style": "floral_6",
            "module": 82.0, "teeth": 32, "thickness_mm": 260.0,
            "center_m": [13.52, -13.80, 14.65], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": -2, "phase_deg": 5.0,
        },
        {
            "id": "g_viaduct_2", "zone": "viaduct_and_defenses", "style": "spoked_6",
            "module": 82.0, "teeth": 32, "thickness_mm": 260.0,
            "center_m": [13.52, -5.80, 14.65], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": +2, "phase_deg": 10.0,
        },
        {
            "id": "g_train_drive_0", "zone": "viaduct_and_defenses", "style": "spoked_6",
            "module": 58.0, "teeth": 24, "thickness_mm": 200.0,
            "center_m": [14.02, -13.15, 16.55], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": +3, "phase_deg": 0.0,
        },
        {
            "id": "g_train_drive_1", "zone": "viaduct_and_defenses", "style": "floral_6",
            "module": 58.0, "teeth": 24, "thickness_mm": 200.0,
            "center_m": [14.02, -10.15, 16.55], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": -3, "phase_deg": 8.0,
        },
        {
            "id": "g_flak_ring", "zone": "viaduct_and_defenses", "style": "ring_hollow",
            "module": 58.0, "teeth": 40, "inner_bore_m": 0.94, "thickness_mm": 120.0,
            "center_m": [lay.FLAK_TOWER_XY[0], lay.FLAK_TOWER_XY[1], lay.Z_FLAK_TOWER_DECK + 0.10], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +2, "phase_deg": 0.0,
        },
    ])

    # --- VÙNG 4: `khu9_core_and_air_defense` (11 bánh răng: Đại vành hành tinh Lõi Khu 9 + 2 bánh thanh răng Cổng Tây + 7 vành phòng không + Vành vòm kính) ---
    acx, acy = lay.ARMORED_CORE_XY
    zt_ac = lay.Z_CORE_TOP + CORE_LIFT_Z  # 37.00 m
    sm0_z = round(lay.terrain_height_at(lay.SAM_LAUNCHER_SPECS[0][0], lay.SAM_LAUNCHER_SPECS[0][1]) + 0.18, 3)
    sm1_z = round(lay.terrain_height_at(lay.SAM_LAUNCHER_SPECS[1][0], lay.SAM_LAUNCHER_SPECS[1][1]) + 0.18, 3)
    gears.extend([
        {
            "id": "g_core_planetary_ring", "zone": "khu9_core_and_air_defense", "style": "ring_hollow",
            "module": 114.0, "teeth": 136, "inner_bore_m": 7.22, "thickness_mm": 380.0,
            "center_m": [acx, acy, zt_ac - 0.45], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 0.0,
            "core_shoulder_radius_m": 7.10,
        },
        {
            "id": "g_west_gate_L", "zone": "khu9_core_and_air_defense", "style": "spoked_6",
            "module": 76.0, "teeth": 28, "thickness_mm": 260.0,
            "center_m": [-6.80, -2.95, 19.80], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": +2, "phase_deg": 3.0,
        },
        {
            "id": "g_west_gate_R", "zone": "khu9_core_and_air_defense", "style": "spoked_6",
            "module": 76.0, "teeth": 28, "thickness_mm": 260.0,
            "center_m": [-1.60, -2.95, 19.80], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": -2, "phase_deg": 9.0,
        },
        {
            "id": "g_sam_radar_ring", "zone": "khu9_core_and_air_defense", "style": "ring_hollow",
            "module": 72.0, "teeth": 38, "inner_bore_m": 1.05, "thickness_mm": 200.0,
            "center_m": [lay.SAM_RADAR_SPEC[0], lay.SAM_RADAR_SPEC[1], lay.SAM_RADAR_SPEC[2] + 0.24], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 0.0,
        },
        {
            "id": "g_sam_ring_0", "zone": "khu9_core_and_air_defense", "style": "ring_hollow",
            "module": 74.0, "teeth": 42, "inner_bore_m": 1.18, "thickness_mm": 180.0,
            "center_m": [lay.SAM_LAUNCHER_SPECS[0][0], lay.SAM_LAUNCHER_SPECS[0][1], sm0_z], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +1, "phase_deg": 4.0,
        },
        {
            "id": "g_sam_ring_1", "zone": "khu9_core_and_air_defense", "style": "ring_hollow",
            "module": 74.0, "teeth": 42, "inner_bore_m": 1.18, "thickness_mm": 180.0,
            "center_m": [lay.SAM_LAUNCHER_SPECS[1][0], lay.SAM_LAUNCHER_SPECS[1][1], sm1_z], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -1, "phase_deg": 10.0,
        },
        {
            "id": "g_pantsir_ring", "zone": "khu9_core_and_air_defense", "style": "ring_hollow",
            "module": 72.0, "teeth": 40, "inner_bore_m": 1.10, "thickness_mm": 200.0,
            "center_m": [18.80, 15.45, lay.Z_FORTRESS_RIGHT_DECK + 0.22], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +2, "phase_deg": 0.0,
        },
        {
            "id": "g_ciws_ring", "zone": "khu9_core_and_air_defense", "style": "ring_hollow",
            "module": 58.0, "teeth": 34, "inner_bore_m": 0.80, "thickness_mm": 120.0,
            "center_m": [0.70, 3.60, lay.Z_FORTRESS_COURTYARD + 0.13], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -2, "phase_deg": 2.0,
        },
        {
            "id": "g_twinmg_ring", "zone": "khu9_core_and_air_defense", "style": "ring_hollow",
            "module": 56.0, "teeth": 32, "inner_bore_m": 0.76, "thickness_mm": 120.0,
            "center_m": [-9.20, 5.60, lay.Z_FORTRESS_COURTYARD + 0.13], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +2, "phase_deg": 6.0,
        },
        {
            "id": "g_cannon105_ring", "zone": "khu9_core_and_air_defense", "style": "ring_hollow",
            "module": 66.0, "teeth": 38, "inner_bore_m": 1.02, "thickness_mm": 150.0,
            "center_m": [5.60, 4.00, lay.Z_FORTRESS_COURTYARD + 0.15], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -2, "phase_deg": 8.0,
        },
        {
            "id": "g_dome_ring", "zone": "khu9_core_and_air_defense", "style": "ring_hollow",
            "module": 92.0, "teeth": 98, "inner_bore_m": 4.18, "thickness_mm": 240.0,
            "center_m": [lay.OBSERVATORY_DOME_XY[0], lay.OBSERVATORY_DOME_XY[1], lay.Z_FORTRESS_COURTYARD + 12.82], "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +1, "phase_deg": 0.0,
        },
    ])

    # --- VÙNG 5: `radar_and_turbines` (6 bánh răng: Cặp bánh răng hộp số sườn Tháp Rada + 4 bánh răng hộp số hở 2 Tua-bin gió) ---
    rtx, rty = lay.RADAR_TOWER_XY
    rx_u, ry_u = 0.62 / math.hypot(0.62, -0.78), -0.78 / math.hypot(0.62, -0.78)
    nx_u, ny_u = 0.78 / math.hypot(0.78, 0.62), 0.62 / math.hypot(0.78, 0.62)

    t1_nb = (lay.TURBINE_1_BASE[0] - rx_u * 1.15, lay.TURBINE_1_BASE[1] - ry_u * 1.15, lay.TURBINE_1_HUB_Z)
    t2_nb = (lay.TURBINE_2_BASE[0] - rx_u * 1.15, lay.TURBINE_2_BASE[1] - ry_u * 1.15, lay.TURBINE_2_HUB_Z)

    gears.extend([
        {
            "id": "g_radar_side_L", "zone": "radar_and_turbines", "style": "spoked_6",
            "module": 88.0, "teeth": 36, "thickness_mm": 280.0,
            "center_m": [round(rtx - 2.75, 3), round(rty + 0.55, 3), 45.20], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": +2, "phase_deg": 0.0,
        },
        {
            "id": "g_radar_side_R", "zone": "radar_and_turbines", "style": "floral_6",
            "module": 88.0, "teeth": 36, "thickness_mm": 280.0,
            "center_m": [round(rtx + 2.75, 3), round(rty + 0.55, 3), 45.20], "axis": [1.0, 0.0, 0.0],
            "turns_per_idle": -2, "phase_deg": 7.0,
        },
        {
            "id": "g_turb_nacelle_1", "zone": "radar_and_turbines", "style": "spoked_6",
            "module": 108.0, "teeth": 40, "thickness_mm": 340.0,
            "center_m": [round(t1_nb[0] + nx_u * 1.18, 3), round(t1_nb[1] + ny_u * 1.18, 3), t1_nb[2]],
            "axis": [round(nx_u, 4), round(ny_u, 4), 0.0],
            "turns_per_idle": +2, "phase_deg": 0.0,
        },
        {
            "id": "g_turb_aux_1", "zone": "radar_and_turbines", "style": "floral_6",
            "module": 86.0, "teeth": 26, "thickness_mm": 320.0,
            "center_m": [round(t1_nb[0] - rx_u * 1.80 + nx_u * 1.26, 3), round(t1_nb[1] - ry_u * 1.80 + ny_u * 1.26, 3), t1_nb[2] + 0.1],
            "axis": [round(nx_u, 4), round(ny_u, 4), 0.0],
            "turns_per_idle": -3, "phase_deg": 5.0,
        },
        {
            "id": "g_turb_nacelle_2", "zone": "radar_and_turbines", "style": "spoked_6",
            "module": 108.0, "teeth": 40, "thickness_mm": 340.0,
            "center_m": [round(t2_nb[0] + nx_u * 1.18, 3), round(t2_nb[1] + ny_u * 1.18, 3), t2_nb[2]],
            "axis": [round(nx_u, 4), round(ny_u, 4), 0.0],
            "turns_per_idle": -2, "phase_deg": 4.0,
        },
        {
            "id": "g_turb_aux_2", "zone": "radar_and_turbines", "style": "floral_6",
            "module": 86.0, "teeth": 26, "thickness_mm": 320.0,
            "center_m": [round(t2_nb[0] - rx_u * 1.80 + nx_u * 1.26, 3), round(t2_nb[1] - ry_u * 1.80 + ny_u * 1.26, 3), t2_nb[2] + 0.1],
            "axis": [round(nx_u, 4), round(ny_u, 4), 0.0],
            "turns_per_idle": +3, "phase_deg": 9.0,
        },
    ])

    # --- 8 MŨI KHOAN CÔNG BINH `2-FLUTE DOUBLE-HELIX AUGER` (7 dưới hộp bệ thép 4 khoang + 1 lõi Tháp Khung Cơ Khí) ---
    engineering_augers = [
        {
            "id": "CW_chassis_auger_L0", "zone": "chassis_bays",
            "center_m": [-24.60, -32.35, 11.45], "axis": [1.0, 0.0, 0.0],
            "length_m": 12.60, "r_core_m": 0.36, "r_flute_m": 0.36, "helix_turns": 6.0,
            "turns_per_idle": +3,
        },
        {
            "id": "CW_chassis_auger_L1", "zone": "chassis_bays",
            "center_m": [-10.35, -31.85, 3.30], "axis": [0.0, 0.0, -1.0],
            "length_m": 8.40, "r_core_m": 0.34, "r_flute_m": 0.34, "helix_turns": 5.0,
            "turns_per_idle": -3,
        },
        {
            "id": "CW_chassis_auger_F0", "zone": "chassis_bays",
            "center_m": [19.35, -32.20, 2.35], "axis": [0.0, 0.0, -1.0],
            "length_m": 7.00, "r_core_m": 0.32, "r_flute_m": 0.32, "helix_turns": 4.5,
            "turns_per_idle": +3,
        },
        {
            "id": "CW_chassis_auger_F1", "zone": "chassis_bays",
            "center_m": [32.45, -26.40, 2.35], "axis": [0.0, 0.0, -1.0],
            "length_m": 7.00, "r_core_m": 0.32, "r_flute_m": 0.32, "helix_turns": 4.5,
            "turns_per_idle": -3,
        },
        {
            "id": "CW_chassis_auger_MR0", "zone": "chassis_bays",
            "center_m": [31.95, -14.20, 5.25], "axis": [0.0, 1.0, 0.0],
            "length_m": 12.20, "r_core_m": 0.32, "r_flute_m": 0.30, "helix_turns": 6.0,
            "turns_per_idle": +3,
        },
        {
            "id": "CW_chassis_auger_MR1", "zone": "chassis_bays",
            "center_m": [23.50, -3.50, 2.40], "axis": [0.0, 0.0, -1.0],
            "length_m": 7.00, "r_core_m": 0.32, "r_flute_m": 0.32, "helix_turns": 4.5,
            "turns_per_idle": -3,
        },
        {
            "id": "CW_chassis_auger_R0", "zone": "chassis_bays",
            "center_m": [32.15, 14.05, 6.20], "axis": [0.0, 0.0, -1.0],
            "length_m": 13.80, "r_core_m": 0.36, "r_flute_m": 0.36, "helix_turns": 7.0,
            "turns_per_idle": +3,
        },
        {
            "id": "CW_chassis_auger_R1", "zone": "chassis_bays",
            "center_m": [31.65, 24.20, 15.60], "axis": [0.0, 1.0, 0.0],
            "length_m": 14.20, "r_core_m": 0.34, "r_flute_m": 0.34, "helix_turns": 6.5,
            "turns_per_idle": -3,
        },
        {
            "id": "CW_spire_core_auger", "zone": "urban_and_bridges",
            "center_m": [sx_sp, sy_sp, 35.10], "axis": [0.0, 0.0, 1.0],
            "length_m": 18.60, "r_core_m": 0.26, "r_flute_m": 0.26, "helix_turns": 8.0,
            "turns_per_idle": -3,
        },
    ]

    # --- 9 CƠ CẤU QUAY TRÒN LIÊN TỤC 360° (Số vòng nguyên trong 8,0 s -> 0,000° giật!) ---
    el_ciws = math.atan2(0.62, 1.0)
    dish_fwd = (0.36, -0.85, 0.38)
    df_len = math.sqrt(sum(c * c for c in dish_fwd))
    continuous_rotors = [
        {"id": "CW_sam_radar_turret", "base_yaw_deg": lay.SAM_RADAR_SPEC[3], "local_axis": [0.0, 0.0, 1.0], "turns_per_idle": +1},
        {"id": "CW_core_power_turbine", "base_yaw_deg": 0.0, "local_axis": [0.0, 0.0, 1.0], "turns_per_idle": +2},
        {"id": "CW_core_vent_turbine_0", "base_yaw_deg": 0.0, "local_axis": [0.0, 0.0, 1.0], "turns_per_idle": +4},
        {"id": "CW_core_vent_turbine_1", "base_yaw_deg": 0.0, "local_axis": [0.0, 0.0, 1.0], "turns_per_idle": -4},
        {"id": "CW_pantsir_search_radar", "base_yaw_deg": 0.0, "local_axis": [0.0, 0.0, 1.0], "turns_per_idle": +2},
        {
            "id": "CW_ciws_gatling_barrels",
            "local_basis_axis": [round(math.cos(el_ciws), 5), 0.0, round(math.sin(el_ciws), 5)],
            "turns_per_idle": +6,
        },
        {
            "id": "CW_radar_inner_gear_ring",
            "local_basis_axis": [round(c / df_len, 5) for c in dish_fwd],
            "turns_per_idle": +2,
        },
        {"id": "CW_turbine_rotor_1", "local_basis_axis": [round(rx_u, 5), round(ry_u, 5), 0.0], "turns_per_idle": +2},
        {"id": "CW_turbine_rotor_2", "local_basis_axis": [round(rx_u, 5), round(ry_u, 5), 0.0], "turns_per_idle": -2},
    ]

    # --- 9 THÁP PHÁO & ĐÀI CHẢO RADA QUAY QUÉT PHƯƠNG VỊ MƯỢT MÀ (Chu kỳ sin chẵn -> tại t=0 & t=T khớp 100% vị trí + pha vận tốc!) ---
    scanning_turrets = [
        {"id": "CW_radar_azimuth_yoke", "base_yaw_deg": 0.0, "amp_deg": 15.0, "cycles_per_idle": 1, "phase_rad": 0.0},
        {"id": "CW_aa_pantsir_turret", "base_yaw_deg": -128.0, "amp_deg": 16.0, "cycles_per_idle": 1, "phase_rad": 0.6},
        {"id": "CW_ciws_phalanx_turret", "base_yaw_deg": lay.GUN_TURRET_SPECS[1][4], "amp_deg": 18.0, "cycles_per_idle": 2, "phase_rad": 0.0},
        {"id": "CW_zu23_flak_turret", "base_yaw_deg": lay.GUN_TURRET_SPECS[0][4], "amp_deg": 18.0, "cycles_per_idle": 2, "phase_rad": 1.1},
        {"id": "CW_cannon_105_turret", "base_yaw_deg": lay.GUN_TURRET_SPECS[3][4], "amp_deg": 14.0, "cycles_per_idle": 1, "phase_rad": 1.8},
        {"id": "CW_twin_mg_turret", "base_yaw_deg": lay.GUN_TURRET_SPECS[2][4], "amp_deg": 16.0, "cycles_per_idle": 2, "phase_rad": 2.2},
        {"id": "CW_sam_launcher_0", "base_yaw_deg": lay.SAM_LAUNCHER_SPECS[0][3], "amp_deg": 10.0, "cycles_per_idle": 1, "phase_rad": 0.4},
        {"id": "CW_sam_launcher_1", "base_yaw_deg": lay.SAM_LAUNCHER_SPECS[1][3], "amp_deg": 10.0, "cycles_per_idle": 1, "phase_rad": 2.5},
        {"id": "CW_train_roof_turret", "base_yaw_deg": -90.0, "amp_deg": 16.0, "cycles_per_idle": 2, "phase_rad": 0.8},
    ]

    oscillations = [
        {
            "part": "CW_pendulum",
            "pivot_m": [33.55, 2.20, 5.45],
            "axis": [1.0, 0.0, 0.0],
            "amp_deg": 7.2,
            "cycles_per_idle": 4,
        }
    ]

    return {
        "schema_version": "2.0",
        "mode": "horological_idle",
        "slug": SLUG,
        "title_vi": "Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh — Bản Cơ Khí Công Nghiệp Hạng Nặng (Chế Độ C)",
        "idle_duration_sec": 8.0,
        "fps": 24,
        "gears": gears,
        "engineering_augers": engineering_augers,
        "continuous_rotors": continuous_rotors,
        "scanning_turrets": scanning_turrets,
        "oscillations": oscillations,
    }


# ==============================================================================
# 2. NƯỚNG NLA CLIP `IDLE` LIỀN MẠCH `0,000°` GIẬT & KIỂM ĐỊNH SIDE-CAR `.QA.JSON`
# ==============================================================================

def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict,
    auger_objs: dict,
    rotor_objs: dict,
    scanner_objs: dict,
    pendulum_ob,
    frame_step: int = 2,
) -> int:
    import bpy
    from mathutils import Matrix, Quaternion, Vector
    import gear_kit_blender as gk

    dur = float(spec["idle_duration_sec"])
    fps = int(spec["fps"])
    n_frames = int(round(dur * fps))  # 192 frames @ 24fps = 8.0s

    anim_targets = (
        list(gear_objs.values())
        + list(auger_objs.values())
        + list(rotor_objs.values())
        + list(scanner_objs.values())
        + [pendulum_ob]
    )
    actions = {}
    for ob in anim_targets:
        ob.rotation_mode = "QUATERNION"
        ob.animation_data_create()
        act = bpy.data.actions.new(f"{ob.name}|idle")
        ob.animation_data.action = act
        actions[ob.name] = act

    prev_quats: dict[str, Quaternion] = {}

    def _insert_smooth_quat(ob, q: Quaternion, frame: int) -> None:
        prev = prev_quats.get(ob.name)
        if prev is not None and prev.dot(q) < 0.0:
            q = Quaternion((-q.w, -q.x, -q.y, -q.z))
        prev_quats[ob.name] = q.copy()
        ob.rotation_quaternion = q
        ob.keyframe_insert("rotation_quaternion", frame=frame)

    sample_frames = list(range(0, n_frames, frame_step))
    if sample_frames[-1] != n_frames:
        sample_frames.append(n_frames)

    osc_p = spec["oscillations"][0]
    piv_p = Vector(osc_p["pivot_m"])
    ax_p = Vector(osc_p["axis"]).normalized()
    amp_p = float(osc_p["amp_deg"])
    cyc_p = int(osc_p["cycles_per_idle"])

    for f in sample_frames:
        u = f / float(n_frames)
        u_per = 0.0 if f == n_frames else u

        # 1. Toàn bộ 46 bánh răng 5 vùng
        for g in spec["gears"]:
            gob = gear_objs[g["id"]]
            ang = float(g.get("phase_deg", 0.0)) + 360.0 * int(g["turns_per_idle"]) * u
            rot = gk.axis_matrix(g["axis"]) @ Matrix.Rotation(math.radians(ang), 4, "Z")
            gob.location = Vector(g["center_m"])
            _insert_smooth_quat(gob, rot.to_quaternion(), f)

        # 2. Toàn bộ 9 mũi khoan công binh 2-flute auger
        for aug in spec["engineering_augers"]:
            aob = auger_objs[aug["id"]]
            ang_a = 360.0 * int(aug["turns_per_idle"]) * u
            rot_a = gk.axis_matrix(aug["axis"]) @ Matrix.Rotation(math.radians(ang_a), 4, "Z")
            aob.location = Vector(aug["center_m"])
            _insert_smooth_quat(aob, rot_a.to_quaternion(), f)

        # 3. Toàn bộ 9 cơ cấu quay tròn liên tục 360° (Đài Rada mảng pha AN/MPQ-65, Tuabin lõi Khu 9, Gatling CIWS, Rada Pantsir, 2 Tua-bin gió...)
        for rot_s in spec["continuous_rotors"]:
            rob = rotor_objs[rot_s["id"]]
            ang_r = 360.0 * int(rot_s["turns_per_idle"]) * u
            if "local_basis_axis" in rot_s:
                rm = gk.axis_matrix(rot_s["local_basis_axis"]) @ Matrix.Rotation(math.radians(ang_r), 4, "Z")
            else:
                base_yaw = float(rot_s.get("base_yaw_deg", 0.0))
                rm = Matrix.Rotation(math.radians(base_yaw + ang_r), 4, "Z")
            _insert_smooth_quat(rob, rm.to_quaternion(), f)

        # 4. Toàn bộ 9 tháp pháo & đài chảo Rada Ø 14m quay quét phương vị tuần hoàn mượt mà (`seam = 0,000°`!)
        for sc_s in spec["scanning_turrets"]:
            sob = scanner_objs[sc_s["id"]]
            ph = float(sc_s.get("phase_rad", 0.0))
            # Trừ `sin(ph)` để tại f=0 (và f=N) mọi tháp pháo đứng chuẩn góc hướng bắn chiến thuật `base_yaw_deg`!
            delta_deg = float(sc_s["amp_deg"]) * (
                math.sin(2.0 * math.pi * int(sc_s["cycles_per_idle"]) * u_per + ph) - math.sin(ph)
            )
            yaw_tot = float(sc_s["base_yaw_deg"]) + delta_deg
            _insert_smooth_quat(sob, Matrix.Rotation(math.radians(yaw_tot), 4, "Z").to_quaternion(), f)

        # 5. Con lắc đồng hồ
        p_deg = amp_p * math.sin(2.0 * math.pi * cyc_p * u_per)
        pendulum_ob.location = piv_p
        _insert_smooth_quat(pendulum_ob, Quaternion(ax_p, math.radians(p_deg)), f)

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


def _make_group_bvh(objs: list):
    from mathutils.bvhtree import BVHTree

    verts_all = []
    polys_all = []
    for ob in objs:
        if ob is None or ob.type != "MESH" or len(ob.data.polygons) == 0:
            continue
        mw = ob.matrix_world
        base = len(verts_all)
        verts_all.extend(mw @ v.co for v in ob.data.vertices)
        ob.data.calc_loop_triangles()
        for tri in ob.data.loop_triangles:
            polys_all.append([base + vi for vi in tri.vertices])
    if not polys_all:
        return None
    return BVHTree.FromPolygons(verts_all, polys_all)


def _build_qa_report(
    scene,
    spec: dict,
    gear_objs: dict,
    auger_objs: dict,
    scanner_objs: dict,
    has_h: bool,
    unique_tris: int,
    instanced_tris: int,
) -> dict:
    import bmesh
    import bpy
    from mathutils import Vector

    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_chassis_body",
        "CW_copper_conduits",
        "CW_armored_canyon_terrain",
        "CW_skyscraper_spire_frame",
        "CW_skyscraper_artdeco",
        "CW_armored_core",
        "CW_radar_pedestal",
        "CW_railway_viaduct_deck",
        "CW_diesel_train",
        "CW_turbine_tower_1",
        "CW_turbine_tower_2",
    )
    closed: dict[str, dict] = {}
    for nm in solids_check:
        ob = by_name.get(nm)
        if ob is None:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        closed[nm] = {
            "verts": len(bm.verts),
            "faces": len(bm.faces),
            "open_edges": sum(1 for e in bm.edges if e.is_boundary),
            "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
        }
        bm.free()

    def _check_manifold_list(objs: list) -> list[str]:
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
    open_augers = _check_manifold_list(list(auger_objs.values()))

    wall_targets = {}
    for wnm in (
        "CW_chassis_body",
        "CW_copper_conduits",
        "CW_armored_canyon_terrain",
        "CW_skyscraper_spire_frame",
        "CW_skyscraper_artdeco",
        "CW_armored_core",
        "CW_radar_pedestal",
        "CW_railway_viaduct_deck",
        "CW_diesel_train",
        "CW_turbine_tower_1",
        "CW_turbine_tower_2",
        "CW_flak_watchtower",
        "CW_west_fortress_gate",
        "CW_observatory_drum_frame",
    ):
        if wnm in by_name:
            bt = _make_group_bvh([by_name[wnm]])
            if bt is not None:
                wall_targets[wnm] = bt
    bastion_objs = [o for nm, o in by_name.items() if nm.startswith("CW_bunker_bastion_")]
    if bastion_objs:
        wall_targets["CW_bastions_all"] = _make_group_bvh(bastion_objs)

    gear_wall_overlaps: list[str] = []
    for gid, gob in gear_objs.items():
        gb = _make_group_bvh([gob])
        if gb is None:
            continue
        for wnm, wb in wall_targets.items():
            if wb is not None and gb.overlap(wb):
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}")

    for aid, aob in auger_objs.items():
        ab = _make_group_bvh([aob])
        if ab is None:
            continue
        for wnm, wb in wall_targets.items():
            if wb is not None and ab.overlap(wb):
                gear_wall_overlaps.append(f"{aid}<->{wnm}")

    # Kiểm chứng BVH ĐỘNG HỌC khi toàn bộ tháp pháo & Chảo Rada Ø 14m quay quét tới 2 biên cực trị!
    n_frames = int(round(float(spec["idle_duration_sec"]) * int(spec["fps"])))
    mast_objs = [o for nm, o in by_name.items() if nm.startswith("CW_antenna_mast_")]
    scan_env_bvh = {
        "CW_radar_pedestal": wall_targets.get("CW_radar_pedestal"),
        "CW_armored_core": wall_targets.get("CW_armored_core"),
        "CW_antenna_masts": _make_group_bvh(mast_objs),
        "CW_bastions_all": wall_targets.get("CW_bastions_all"),
        "CW_helipad_deck": _make_group_bvh([by_name["CW_helipad_deck"]]) if "CW_helipad_deck" in by_name else None,
    }
    dynamic_scan_overlaps: list[str] = []
    for f_eval in (n_frames // 4, (3 * n_frames) // 4):
        scene.frame_set(f_eval)
        bpy.context.view_layer.update()
        for snm, sob in scanner_objs.items():
            sb = _make_group_bvh([sob])
            if sb is None:
                continue
            for enm, eb in scan_env_bvh.items():
                if eb is not None and sb.overlap(eb):
                    dynamic_scan_overlaps.append(f"f{f_eval}:{snm}<->{enm}")
    scene.frame_set(0)
    bpy.context.view_layer.update()

    # Kiểm lối thông qua Cổng Tây, Cổng Tường Chắn & Miệng Hầm Đường Sắt (`blocked_mouths == []`)
    obs_bvh = _make_group_bvh(
        bastion_objs + ([by_name["CW_blast_wall"]] if "CW_blast_wall" in by_name else [])
    )
    blocked_mouths: list[str] = []
    if obs_bvh is not None:
        for mname, p0, p1 in [
            ("west_gate_passage", Vector((-4.2, -1.4, 22.65)), Vector((-4.2, 3.2, 22.65))),
            ("lower_blast_wall_gate", Vector((21.4, -8.2, 8.65)), Vector((21.4, -4.8, 8.65))),
            ("upper_rail_tunnel_approach", Vector((15.6, 8.8, 16.5)), Vector((15.6, 10.8, 16.5))),
        ]:
            dv = p1 - p0
            if obs_bvh.ray_cast(p0, dv.normalized(), dv.length)[0] is not None:
                blocked_mouths.append(mname)

    # Kiểm toán học đường ngắm bắn & góc phóng tên lửa 3D (`blocked_firing_arcs == []` — kế thừa chuẩn v4!)
    los_objs = [
        o for nm, o in by_name.items()
        if nm in ("CW_armored_canyon_terrain", "CW_blast_wall", "CW_flak_watchtower", "CW_railway_viaduct_deck", "CW_armored_core", "CW_west_fortress_gate")
        or nm.startswith(("CW_shack_", "CW_bunker_bastion_", "CW_rail_pier_"))
    ]
    los_bvh = _make_group_bvh(los_objs)
    blocked_firing_arcs: list[str] = []
    if los_bvh is not None:
        ug = Vector((0.0, 0.0, 1.0))
        arc_checks = []
        for idx_p, (px_b, py_b, _pz, pr_b, ph_b, aim_deg, _cup) in enumerate(lay.PILLBOX_SPECS):
            zb_p = lay.terrain_height_at(px_b, py_b) + 0.015
            f_p = Vector((math.cos(math.radians(aim_deg)), math.sin(math.radians(aim_deg)), 0.0))
            muz_p = Vector((px_b, py_b, zb_p + ph_b * 0.56)) + f_p * (pr_b * 0.88 + 1.25)
            arc_checks.append((f"pillbox_{idx_p}", muz_p, (f_p + Vector((0.0, 0.0, 0.03))).normalized(), 15.0))

        gx0, gy0, gz0, _, ga0 = lay.GUN_TURRET_SPECS[0]
        fg0 = Vector((math.cos(math.radians(ga0)), math.sin(math.radians(ga0)), 0.0))
        el0 = (fg0 + ug * 0.34).normalized()
        arc_checks.append(("zu23_over_wall", Vector((gx0, gy0, gz0 + 1.38)) + fg0 * 2.25, (fg0 - ug * 0.08).normalized(), 18.0))
        arc_checks.append(("zu23_aa_sky", Vector((gx0, gy0, gz0 + 1.38)) + el0 * 2.55, el0, 24.0))

        gx1, gy1, gz1, _, ga1 = lay.GUN_TURRET_SPECS[1]
        fg1 = Vector((math.cos(math.radians(ga1)), math.sin(math.radians(ga1)), 0.0))
        d_cw = (fg1 + ug * 0.62).normalized()
        arc_checks.append(("ciws_phalanx_sky", Vector((gx1, gy1, gz1 + 1.52)) + fg1 * 0.36 + d_cw * 2.05, d_cw, 26.0))

        f_pt = Vector((math.cos(math.radians(-128.0)), math.sin(math.radians(-128.0)), 0.0))
        d_pt = (f_pt + ug * 0.72).normalized()
        arc_checks.append(("pantsir_sky", Vector((18.80, 15.45, lay.Z_FORTRESS_RIGHT_DECK + 1.50)) + f_pt * 0.68 + d_pt * 3.45, d_pt, 28.0))

        for idx_sm, (smx, smy, _smz, sm_yaw, sm_el) in enumerate(lay.SAM_LAUNCHER_SPECS):
            zb_sm = lay.terrain_height_at(smx, smy) + 0.36
            f_s = Vector((math.cos(math.radians(sm_yaw)), math.sin(math.radians(sm_yaw)), 0.0))
            d_s = (f_s * math.cos(math.radians(sm_el)) + ug * math.sin(math.radians(sm_el))).normalized()
            arc_checks.append((f"sam_{idx_sm}", Vector((smx, smy, zb_sm + 2.15)) + d_s * 3.95, d_s, 30.0))

        for aname, orig_a, dir_a, dist_a in arc_checks:
            if los_bvh.ray_cast(orig_a, dir_a, dist_a)[0] is not None:
                blocked_firing_arcs.append(aname)

    # Kiểm Hẻm Vực Đứt Gãy Chữ Y chia cắt 100%
    p1_c = lay.bridge_point(lay.BRIDGE_T1)
    main_zs = [
        lay.terrain_height_at(
            float(min(34.8, max(-34.8, lay.MAIN_RIVER_PTS[k, 0] + (lay.MAIN_RIVER_PTS[k + 1, 0] - lay.MAIN_RIVER_PTS[k, 0]) * us))),
            float(min(34.8, max(-34.8, lay.MAIN_RIVER_PTS[k, 1] + (lay.MAIN_RIVER_PTS[k + 1, 1] - lay.MAIN_RIVER_PTS[k, 1]) * us))),
        )
        for k in range(len(lay.MAIN_RIVER_PTS) - 1)
        for us in (0.15, 0.50, 0.85)
        if math.hypot(
            (lay.MAIN_RIVER_PTS[k, 0] + (lay.MAIN_RIVER_PTS[k + 1, 0] - lay.MAIN_RIVER_PTS[k, 0]) * us) - p1_c[0],
            (lay.MAIN_RIVER_PTS[k, 1] + (lay.MAIN_RIVER_PTS[k + 1, 1] - lay.MAIN_RIVER_PTS[k, 1]) * us) - p1_c[1],
        ) > 3.2
    ]
    rift_zs = [
        lay.terrain_height_at(
            float(min(34.8, max(-34.8, lay.NORTH_RIFT_PTS[k, 0] + (lay.NORTH_RIFT_PTS[k + 1, 0] - lay.NORTH_RIFT_PTS[k, 0]) * us))),
            float(min(34.8, max(-34.8, lay.NORTH_RIFT_PTS[k, 1] + (lay.NORTH_RIFT_PTS[k + 1, 1] - lay.NORTH_RIFT_PTS[k, 1]) * us))),
        )
        for k in range(len(lay.NORTH_RIFT_PTS) - 1)
        for us in (0.15, 0.50, 0.85)
    ]

    # Đo độ nhô lộ sáng của Đại vành bánh răng hành tinh Lõi Khu 9
    g_core = next(g for g in spec["gears"] if g["id"] == "g_core_planetary_ring")
    r_core_out = outer_radius(float(g_core["module"]), int(g_core["teeth"])) * MM
    core_prot = round(r_core_out - float(g_core["core_shoulder_radius_m"]), 3)

    # Kiểm ranh giới hộp bệ sa bàn (cho phép cánh tua-bin ở rìa phải vươn nhẹ tự nhiên trong lim = 37.2 m)
    out_of_tray: list[str] = []
    for nm, ob in by_name.items():
        lim = 37.5 if "turbine_rotor" in nm else 36.2
        mw = ob.matrix_world
        for v in ob.data.vertices:
            wc = mw @ v.co
            if abs(wc.x) > lim or abs(wc.y) > lim:
                out_of_tray.append(f"{nm}:({wc.x:.2f},{wc.y:.2f})")
                break

    return {
        "unique_triangles": unique_tris,
        "instanced_triangles": instanced_tris,
        "gears_count": len(gear_objs),
        "augers_count": len(auger_objs),
        "scanners_count": len(scanner_objs),
        "closed": closed,
        "open_gears": open_gears,
        "open_augers": open_augers,
        "gear_wall_overlaps": gear_wall_overlaps,
        "dynamic_scan_overlaps": dynamic_scan_overlaps,
        "blocked_mouths": blocked_mouths,
        "blocked_firing_arcs": blocked_firing_arcs,
        "helipad_has_h_mark": has_h,
        "core_ring_protrusion_m": core_prot,
        "geology": {
            "main_river_max_floor_z": round(max(main_zs), 3),
            "north_rift_max_floor_z": round(max(rift_zs), 3),
        },
        "out_of_tray": out_of_tray,
    }


def export_horological_idle_glb(slug: str, mech_path: Path, out_glb: Path) -> None:
    import bpy
    from mathutils import Matrix, Vector
    import _aaa_monument_kit as kit
    import gear_kit_blender as gk
    import _grey_ash_clockwork_superstructures as gcs

    spec = json.loads(mech_path.read_text(encoding="utf-8"))
    out_glb = out_glb.resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    own_tmp_baked = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(out_glb.parent)))
    kit.MODELS_OUT_DIR = out_glb.parent
    kit.BAKED_DIR = own_tmp_baked
    try:
        scene, t0 = kit.init_blender_optix_scene(f"CLOCKWORK HOROLOGICAL IDLE — {slug}")
        mats, has_h = gcs.build_horological_materials()
        root = kit.create_part_empty(scene, "CW_root")
        mon = kit.create_part_empty(scene, "CW_monument")
        mon.parent = root

        gcs.build_armored_canyon_terrain_and_river(scene, mats, mon)
        pendulum_ob = gcs.build_chassis_conduits_plaques_and_pendulum(scene, mats, root, mon, spec)

        auger_by_id = {a["id"]: a for a in spec["engineering_augers"]}
        spire_auger_ob = gcs.build_open_mechanized_skyscraper_spire(
            scene, mats, root, mon, auger_by_id["CW_spire_core_auger"]
        )
        scanner_objs, rotor_objs = gcs.build_heritage_bridges_viaduct_vehicles_and_defenses(scene, mats, root, mon)
        gcs.build_khu9_core_radars_sam_and_turbines(scene, mats, root, mon, scanner_objs, rotor_objs)

        auger_objs = {"CW_spire_core_auger": spire_auger_ob}
        for aug in spec["engineering_augers"]:
            if aug["id"] not in auger_objs:
                auger_objs[aug["id"]] = gcs.build_engineering_auger(scene, mats, aug, root)

        gear_objs = {}
        for g in spec["gears"]:
            gob = gcs.build_manifold_gear(scene, mats, g, root)
            rot0 = gk.axis_matrix(g["axis"]) @ Matrix.Rotation(math.radians(float(g.get("phase_deg", 0.0))), 4, "Z")
            gob.rotation_mode = "QUATERNION"
            gob.rotation_quaternion = rot0.to_quaternion()
            gob.location = Vector(g["center_m"])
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
            tc = len(ob.data.loop_triangles)
            instanced_tris += tc
            if ob.data.name not in seen_meshes:
                seen_meshes.add(ob.data.name)
                unique_tris += tc
        if instanced_tris > 900_000:
            raise RuntimeError(f"Vượt ngân sách 900.000 tam giác instanced cho Bản cơ khí: {instanced_tris}")

        n_anim = _bake_seamless_idle_clip(
            spec, gear_objs, auger_objs, rotor_objs, scanner_objs, pendulum_ob, frame_step=2
        )
        qa_report = _build_qa_report(
            scene, spec, gear_objs, auger_objs, scanner_objs, has_h, unique_tris, instanced_tris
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
        out_glb.with_suffix(".qa.json").write_text(
            json.dumps(qa_report, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        if out_glb.is_file() and out_glb.parent.name.lower() != "_master":
            stale_master = out_glb.parent / "_master" / out_glb.name
            if stale_master.is_file():
                hist_dir = out_glb.parent / "_master" / "history"
                hist_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(stale_master), str(hist_dir / f"{out_glb.stem}.{int(time.time() * 1000)}.glb"))

        print(
            f"=== [HOROLOGICAL IDLE E8-A] {slug}: {len(gear_objs)} bánh răng, {len(auger_objs)} mũi khoan, "
            f"{n_anim} node chuyển động, {unique_tris} unique tris ({instanced_tris} instanced) -> "
            f"{out_glb} ({out_glb.stat().st_size / 1048576:.2f} MB) trong {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(own_tmp_baked, ignore_errors=True)


if __name__ == "__main__":
    DEFAULT_SPEC_PATH.write_text(
        json.dumps(build_horological_spec_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("Wrote horological spec:", DEFAULT_SPEC_PATH)
