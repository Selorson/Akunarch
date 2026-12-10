r"""
Bố cục hình học thuần NumPy & đồ thị đi bộ (`walk_graph`) cho Bản Thật House E7:
Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge (`singularity-stonehenge-avalon` / `e7_stonehenge_avalon`).

- Không import `bpy` để kiểm thử đơn vị (`unittest`) chạy dưới 0,2 giây.
- Bảo toàn 100% `singularity_stonehenge_avalon_parts.py` cho Bản Cơ Khí.
"""
from __future__ import annotations

from collections import deque
import math
import numpy as np

INV_SQ2 = 1.0 / math.sqrt(2.0)

# Góc phương vị camera chuẩn của sân khấu `akunarch.exe` (+X, -Y nhìn vào gốc (0, 0))
FWD_AZIMUTH = -math.pi * 0.25
CAM_FACING_RZ = math.pi * 0.25

# Kích thước bao Đĩa Đế & Vòm Pha Lê Kết Giới (giải từ `camfit.py` trên ảnh gốc 1376x768)
R_BASE = 36.00
Z_BASE_BOT = 0.00
Z_BASE_TOP = 2.00

R_OUTER_RUNE_IN = 32.68
R_OUTER_RUNE_OUT = 35.52
N_OUTER_RUNES = 96

R_DOME = 32.34
H_DOME = 36.86
Z_DOME_APEX = Z_BASE_TOP + H_DOME  # 38.86 m
R_TERRAIN_MAX = 32.08
ENVELOPE_RADIUS = 36.45

# Tâm Gò Thánh Địa Nội Vi trong hệ thiết kế (sx, sy) — cân đối gần tâm đảo hơn để hài hòa 360°
SANCTUM_SX = 0.00
SANCTUM_SY = 4.10
Z_SANCTUM_CROWN = 6.30
Z_VILLAGE_SHELF = 2.34

# Vòng Cự Thạch Ngoại Vi 360° (`R_OUTER_HENGE = 28,10 m` đồng tâm tuyệt đối `(0, 0)` bao trọn cả Làng Cổ Celtic lẫn Thánh Địa!)
R_OUTER_HENGE = 28.10

# Hệ 3 Vòng Tròn Ma Pháp Bảo Vệ cân đối đồng tâm:
# - Vòng Đại Kết Giới Ngoài (`R = 30,25 m`) & Vòng Đại Kết Giới Giữa (`R = 25,55 m`): đồng tâm tuyệt đối `(0, 0)` kẹp Vòng Cự Thạch Ngoại Vi 360°!
# - Vòng Trận Đồ Đàn Tế Trong (`R = 9,85 m`): đồng tâm tuyệt đối quanh Bệ Rương Tinh Thể `(CHEST_SX, CHEST_SY)`!
R_WARD_RUNE_OUTER = 30.25
R_WARD_RUNE_MID = 25.55
R_SANCTUM_RUNE_OUTER = R_WARD_RUNE_OUTER
R_SANCTUM_RUNE_MID = R_WARD_RUNE_MID
R_SANCTUM_RUNE_INNER = 9.85

# Tâm Bệ Rương Đá Bát Giác, Chùm Rễ Xoắn & Tinh Thể Lam Ngọc
CHEST_SX = SANCTUM_SX
CHEST_SY = SANCTUM_SY
R_CHEST_DAIS = 2.82
R_ROOT_PEDESTAL = 4.25
CHEST_OUTER_DIAM = 5.65
CHEST_BODY_H = 1.96
CRYSTAL_H = 4.12
LID_OPEN_DEG = 104.0

# Đại Thụ Sồi Avalon (Bắc / Đông-Bắc ngay sau bệ tinh thể, lộ trọn phù điêu tròn cổ tự bên phải nắp rương, nằm gọn trong cả 2 vòng đá)
OAK_SX = 3.95
OAK_SY = 12.95
OAK_HEIGHT = 26.60
OAK_XY_SPAN = 25.20


def s2w(sx: float, sy: float, z: float = 0.0) -> tuple[float, float, float]:
    """Chuyển tọa độ thiết kế (sx ngang phải, sy sâu hậu cảnh, z cao) sang Blender World (x, y, z)."""
    return ((sx - sy) * INV_SQ2, (sx + sy) * INV_SQ2, float(z))


def w2s(wx: float | np.ndarray, wy: float | np.ndarray):
    """Chuyển tọa độ Blender World (wx, wy) về tọa độ thiết kế (sx, sy)."""
    return (wx + wy) * INV_SQ2, (-wx + wy) * INV_SQ2


def yaw_s2w(yaw_sanctum_rad: float) -> float:
    """Chuyển góc quay quanh Z trong hệ thiết kế (0 = mặt -Y hướng tiền cảnh -sy) sang Blender Euler Z."""
    return CAM_FACING_RZ + yaw_sanctum_rad


def dome_inner_radius_at_z(z: float | np.ndarray, clearance: float = 0.28):
    """Bán kính ngang tối đa cho phép bên trong lòng vòm pha lê tại cao độ z."""
    r_in = R_DOME - clearance
    h_in = H_DOME - clearance
    dz = np.maximum(0.0, np.asarray(z, dtype=np.float64) - Z_BASE_TOP)
    t = np.clip(dz / h_in, 0.0, 1.0)
    return r_in * np.sqrt(np.maximum(0.0, 1.0 - t * t))


def dome_signed_margin(wx: float | np.ndarray, wy: float | np.ndarray, wz: float | np.ndarray) -> np.ndarray:
    """Khoảng cách chuẩn hóa bên trong mặt trong vòm kính (> 0 là nằm gọn trong vòm, < 0 là xuyên vòm)."""
    r_in = R_DOME - 0.14
    h_in = H_DOME - 0.14
    rr = np.hypot(wx, wy)
    dz = np.maximum(0.0, np.asarray(wz, dtype=np.float64) - Z_BASE_TOP)
    ell = np.hypot(rr / r_in, dz / h_in)
    return (1.0 - ell) * min(r_in, h_in)


def terrain_height_sxy(sx: float | np.ndarray, sy: float | np.ndarray) -> float | np.ndarray:
    """Hàm cao độ địa hình mượt: Vành Cự Thạch Ngoại Vi 360° (z ~ 2,42 m), Thềm Làng Celtic (z ~ 2,50 m), Gò Thánh Địa (z ~ 6,30 m) & Gò Đất Rễ Đại Thụ Sồi lấp kín gầm rễ."""
    sx_a = np.asarray(sx, dtype=np.float64)
    sy_a = np.asarray(sy, dtype=np.float64)
    rr = np.hypot(sx_a, sy_a)

    # Thu mượt sát chân vòm kính để tạo rãnh thoát nước gọn gàng ở r = R_TERRAIN_MAX
    rim_taper = np.clip((R_TERRAIN_MAX - rr) / 1.65, 0.0, 1.0) ** 0.76

    # San phẳng nhẹ vành đai Vòng Cự Thạch Ngoại Vi & 2 Vòng Ma Pháp Bảo Vệ (r = 25,0 .. 31,0 m)
    outer_ring_flat = np.clip((rr - 23.5) / 3.2, 0.0, 1.0)

    # Gò Thánh Địa elip thoải quanh (SANCTUM_SX, SANCTUM_SY) bên trong lòng vòng đá
    dx_m = (sx_a - SANCTUM_SX) / 18.6
    dy_m = (sy_a - SANCTUM_SY) / 17.2
    r_m2 = dx_m * dx_m + dy_m * dy_m
    plateau = (Z_SANCTUM_CROWN - Z_VILLAGE_SHELF) * np.exp(-((r_m2 ** 1.35) * 0.96)) * (1.0 - 0.92 * outer_ring_flat)

    # Gò đất rêu cổ thụ 7 múi bồi cao +3,05 m ngay dưới lòng rễ Đại Thụ Sồi Avalon (lấp đặc 100% khoảng trống dưới gầm rễ, chừa phẳng vùng Bệ Rương!)
    dx_o = sx_a - OAK_SX
    dy_o = sy_a - OAK_SY
    r_o = np.hypot(dx_o, dy_o)
    ang_o = np.arctan2(dy_o, dx_o)
    chest_keep_flat = np.clip((np.hypot(sx_a - CHEST_SX, sy_a - CHEST_SY) - 4.30) / 1.15, 0.0, 1.0)
    lobe_o = 0.90 + 0.10 * np.cos(ang_o * 7.0 + 0.45)
    oak_hillock = 3.05 * np.exp(-(((r_o / (6.80 * lobe_o)) ** 2.85))) * chest_keep_flat * (1.0 - 0.95 * outer_ring_flat)

    # San phẳng nhẹ vùng thềm Làng Celtic phía Nam (sy < -10,8 m) nhưng chừa dốc thoải êm ở đường lên cổng đá nội vi (sx quanh -3,8)
    village_flat = np.clip((-10.8 - sy_a) / 4.8, 0.0, 1.0)
    ramp_corridor = np.exp(-(((sx_a + 3.6) / 3.6) ** 2)) * np.clip((sy_a + 18.5) / 9.5, 0.0, 1.0)
    village_suppress = village_flat * (1.0 - 0.50 * ramp_corridor)

    # Gợn cỏ tự nhiên vi mô (tắt ở lòng rương trung tâm & vành ma pháp ngoại vi)
    center_flat = np.clip((np.hypot(sx_a - CHEST_SX, sy_a - CHEST_SY) - 4.5) / 2.2, 0.0, 1.0)
    micro = (
        0.065 * np.sin(sx_a * 0.24 + 0.5) * np.cos(sy_a * 0.22 - 0.3)
        * center_flat * (1.0 - 0.75 * village_flat) * (1.0 - 0.85 * outer_ring_flat)
    )

    h = Z_VILLAGE_SHELF + plateau * (1.0 - 0.76 * village_suppress) + oak_hillock + micro
    out = Z_BASE_TOP + 0.08 + (h - (Z_BASE_TOP + 0.08)) * rim_taper
    if np.ndim(sx) == 0 and np.ndim(sy) == 0:
        return float(out)
    return out


def terrain_height_world(wx: float, wy: float) -> float:
    sx, sy = w2s(wx, wy)
    return float(terrain_height_sxy(sx, sy))


def disc_polar_sxy(deg_from_south: float, radius: float) -> tuple[float, float]:
    """Tọa độ (sx, sy) đồng tâm tuyệt đối quanh tâm đảo (0, 0); 0° = Nam (-sy, tiền cảnh), -90° = Tây (-sx), +90° = Đông (+sx), ±180° = Bắc (+sy)."""
    rad = math.radians(deg_from_south)
    return (radius * math.sin(rad), -radius * math.cos(rad))


def sanctum_polar_sxy(deg_from_south: float, radius: float) -> tuple[float, float]:
    """Tọa độ (sx, sy) quanh tâm Thánh Địa Nội Vi; 0° = Nam (-sy), -90° = Tây (-sx), +90° = Đông (+sx)."""
    rad = math.radians(deg_from_south)
    return (SANCTUM_SX + radius * math.sin(rad), SANCTUM_SY - radius * math.cos(rad))


# ==============================================================================
# A. VÒNG CỰ THẠCH MÓNG NGỰA NỘI VI (Bất đối xứng cổ đại quanh Bệ Rương & Sồi Avalon)
# ==============================================================================
# 14 Trụ Cự Thạch Sarsen Nội Vi (`SSA_sarsen_pillar_0..13`):
# (idx, deg_from_south, radius_from_sanctum, width_tang, thick_rad, height, yaw_jitter_deg, tilt_deg)
SARSEN_PILLAR_SPECS: tuple[tuple[int, float, float, float, float, float, float, float], ...] = (
    # 0..1: Cổng Trilithon nội vi Nam-Tây (rộng thông thủy > 2,55 m mở lối từ làng vào Bệ Rương Tinh Thể!)
    (0, -26.5, 13.65, 2.20, 1.42, 6.05, -2.5, +0.8),
    (1, -6.5,  13.55, 2.12, 1.36, 6.05, +2.0, -0.8),
    # 2..3: Hai cự thạch đứng lẻ cổ kính cánh Tây (trụ 2 thấp cụt ngọn, trụ 3 cao nghiêng nhẹ kiểu di tích thật)
    (2, -52.5, 15.05, 2.75, 1.62, 6.95, +4.5, +4.2),
    (3, -75.5, 15.35, 3.20, 1.80, 9.55, -3.5, -3.6),
    # 4..6: Đại cung Trilithon kép Tây – Tây Bắc (`lintel 1, 2`, cao 10,7..11,0 m)
    (4, -98.0,  15.25, 3.18, 1.78, 10.70, +2.0, +0.6),
    (5, -119.5, 15.35, 3.30, 1.84, 10.95, -1.5, -0.5),
    (6, -141.0, 15.25, 3.12, 1.76, 10.75, +2.5, +0.7),
    # 7..8: Đại Trilithon móng ngựa sát Tây-Bắc (`lintel 3`)
    (7, -110.0, 11.45, 2.88, 1.64, 9.45, -2.0, -0.6),
    (8, -135.0, 11.45, 2.82, 1.60, 9.45, +2.0, +0.6),
    # 9..10: Cặp Trilithon hậu cảnh Bắc-Tây (`lintel 4`)
    (9,  -163.5, 17.85, 3.00, 1.74, 10.25, -2.5, +0.8),
    (10, +175.5, 17.85, 2.92, 1.70, 10.25, +2.0, -0.7),
    # 11..12: Cặp Trilithon hậu cảnh Đông-Bắc sau lưng phải Đại Thụ Sồi (`lintel 5`)
    (11, +139.0, 17.85, 2.98, 1.72, 10.10, -2.0, -0.6),
    (12, +117.0, 17.85, 2.90, 1.68, 10.10, +2.5, +0.8),
    # 13: Đại Cự Thạch lẻ gác cánh Đông nghiêng phong hóa tự nhiên
    (13, +81.0,  15.25, 3.30, 1.82, 9.60, -4.0, -4.8),
)

# 6 Dầm Đá Ngang Trilithon Nội Vi (`SSA_sarsen_lintel_0..5`):
SARSEN_LINTEL_SPECS: tuple[tuple[int, int, int, float, float], ...] = (
    (0, 0, 1,  1.26, 0.48),
    (1, 4, 5,  1.52, 0.54),
    (2, 5, 6,  1.52, 0.54),
    (3, 7, 8,  1.44, 0.50),
    (4, 9, 10, 1.48, 0.52),
    (5, 11, 12, 1.46, 0.52),
)

# 6 Trụ Đá Lam Nội Vi (`SSA_bluestone_0..5`, cao thấp & nghiêng tự nhiên):
BLUESTONE_SPECS: tuple[tuple[int, float, float, float, float, float, float], ...] = (
    (0, -81.0, 9.20,  2.05, 1.15, 6.10, +3.2),
    (1, +48.0, 9.15,  2.12, 1.18, 6.75, -2.8),
    (2, +45.5, 14.40, 2.55, 1.42, 5.45, +5.5),
    (3, +98.5, 15.15, 2.68, 1.50, 8.25, -3.5),
    (4, +70.5, 11.35, 1.42, 0.96, 3.65, +6.8),
    (5, -41.5, 14.75, 1.85, 1.26, 2.55, +8.5),
)

# ==============================================================================
# B. ĐẠI VÒNG CỰ THẠCH STONEHENGE NGOẠI VI PHONG HÓA TỰ NHIÊN (`Stonehenge Salisbury` 360°)
#    Phá bỏ nhịp đều tăm tắp: kết hợp Dải Xà Đá Liên Hoàn 3–4 trụ, Cổng Đôi lẻ,
#    Trụ Gãy Cụt Ngọn, Cự Thạch Đứng Nghiêng & 10 Phiến Đá Đổ Nằm Trên Cỏ Rêu!
# ==============================================================================
# 21 Trụ Sarsen Ngoại Vi (`SSA_sarsen_pillar_14..34`):
# (idx, deg_around_origin, radius_from_origin, width_tang, thick_rad, height, yaw_jitter_deg, tilt_deg)
OUTER_SARSEN_PILLAR_SPECS: tuple[tuple[int, float, float, float, float, float, float, float], ...] = (
    # 14..15: Cổng Trilithon lẻ tiền cảnh Tây-Nam (`lintel 6`)
    (14, -29.0, 28.15, 2.52, 1.52, 6.35, -2.5, +0.9),
    (15, -16.8, 28.05, 2.42, 1.48, 6.35, +2.0, -0.7),
    # 16: Gốc trụ Sarsen cổ gãy ngang lưng chừng ở cánh Tây-Nam (không xà, cạnh phiến xà đổ `fallen_1`!)
    (16, -48.5, 27.75, 2.45, 1.55, 3.45, +5.0, +5.8),
    # 17..19: Dải Xà Đá Liên Hoàn 3 Trụ cánh Tây (`lintel 7` nối 17-18 & `lintel 8` nối 18-19 — đặc trưng Stonehenge gốc!)
    (17, -59.5, 28.10, 2.68, 1.58, 7.50, -1.5, -0.6),
    (18, -71.2, 28.15, 2.76, 1.62, 7.55, +1.0, +0.4),
    (19, -82.8, 28.10, 2.64, 1.56, 7.50, -2.0, -0.8),
    # 20: Cự thạch đứng lẻ nghiêng gió thời gian ở chính Tây (`tilt = -6,8°`, không xà)
    (20, -96.5, 27.85, 2.85, 1.66, 7.95, +4.0, -6.8),
    # 21..22: Cổng Trilithon Tây-Bắc (`lintel 9`)
    (21, -122.8, 28.20, 2.82, 1.65, 8.65, -2.0, +0.7),
    (22, -110.5, 28.15, 2.74, 1.60, 8.65, +1.8, -0.6),
    # 23: Trụ cụt rêu phong Tây-Bắc (gãy 1/2 chiều cao, nghiêng `+5,2°`)
    (23, -142.5, 27.70, 2.55, 1.52, 4.25, -4.5, +5.2),
    # 24..27: Đại Dải Xà Liên Hoàn 4 Trụ vòng Bắc (`lintel 10, 11, 12` nối liền 24-25-26-27 ôm sau lưng Sồi Avalon!)
    (24, -158.0, 28.25, 2.80, 1.64, 9.05, +1.5, +0.5),
    (25, -170.0, 28.30, 2.88, 1.68, 9.15, -1.0, -0.4),
    (26, +178.0, 28.30, 2.86, 1.66, 9.15, +1.2, +0.5),
    (27, +166.0, 28.25, 2.78, 1.64, 9.05, -1.8, -0.6),
    # 28: Đại trụ đơn lẻ Đông-Bắc đứng sừng sững nghiêng nhẹ `-4,5°` (cạnh phiến cự thạch đổ `fallen_4`)
    (28, +138.5, 27.95, 2.95, 1.70, 8.20, +3.5, -4.5),
    # 29: Trụ cổ gãy thấp hướng Đông-Đông-Bắc
    (29, +116.5, 27.80, 2.48, 1.50, 3.75, -5.0, +6.2),
    # 30..31: Cổng Trilithon cánh Đông (`lintel 13`)
    (30, +80.5,  28.15, 2.75, 1.62, 7.85, -1.5, -0.7),
    (31, +92.8,  28.20, 2.80, 1.64, 7.85, +2.0, +0.8),
    # 32..34: Dải Xà Liên Hoàn 3 Trụ cánh Đông-Nam (`lintel 14, 15` nối 32-33-34!)
    (32, +17.5,  28.05, 2.48, 1.50, 6.65, -1.8, +0.6),
    (33, +29.2,  28.12, 2.58, 1.54, 6.72, +1.2, -0.5),
    (34, +40.8,  28.05, 2.52, 1.50, 6.65, -2.0, +0.7),
)

# 10 Dầm Đá Ngang Ngoại Vi (`SSA_sarsen_lintel_6..15` — gồm cả dải liên hoàn 3-4 trụ lẫn cổng đôi!):
OUTER_SARSEN_LINTEL_SPECS: tuple[tuple[int, int, int, float, float], ...] = (
    (6,  14, 15, 1.28, 0.50),  # Cổng lẻ Tây-Nam
    (7,  17, 18, 1.38, 0.48),  # Dải liên hoàn Tây (nhịp 1)
    (8,  18, 19, 1.38, 0.48),  # Dải liên hoàn Tây (nhịp 2)
    (9,  21, 22, 1.44, 0.52),  # Cổng lẻ Tây-Bắc
    (10, 24, 25, 1.46, 0.48),  # Đại dải liên hoàn Bắc (nhịp 1)
    (11, 25, 26, 1.48, 0.48),  # Đại dải liên hoàn Bắc (nhịp 2)
    (12, 26, 27, 1.46, 0.48),  # Đại dải liên hoàn Bắc (nhịp 3)
    (13, 30, 31, 1.42, 0.52),  # Cổng lẻ cánh Đông
    (14, 32, 33, 1.32, 0.48),  # Dải liên hoàn Đông-Nam (nhịp 1)
    (15, 33, 34, 1.32, 0.48),  # Dải liên hoàn Đông-Nam (nhịp 2)
)

# 9 Trụ Đá Lam / Menhir Đứng Lẻ Bất Đối Xứng Ngoại Vi (`SSA_bluestone_6..14`, bán kính & góc nghiêng biến thiên tự nhiên):
OUTER_BLUESTONE_SPECS: tuple[tuple[int, float, float, float, float, float, float], ...] = (
    (6,  +9.2,   28.35, 2.05, 1.28, 4.85, -4.8),  # Trụ cổng phải đứng nghiêng cổ kính (bên trái là Phiến Đá Tế nằm `fallen_0`!)
    (7,  -36.5,  27.45, 1.82, 1.18, 4.15, +7.2),
    (8,  +53.5,  27.60, 2.22, 1.36, 4.65, -5.8),
    (9,  -90.2,  27.25, 1.75, 1.12, 3.55, +8.4),
    (10, +104.5, 27.40, 1.95, 1.24, 5.15, -7.5),
    (11, -129.2, 27.15, 1.84, 1.18, 4.70, -6.2),
    (12, +127.8, 28.45, 2.18, 1.35, 5.85, +4.6),
    (13, -150.5, 28.40, 2.02, 1.26, 5.25, -5.4),
    (14, +155.2, 27.55, 1.90, 1.22, 3.30, +7.8),
)

# 10 Phiến Cự Thạch Đổ Nằm / Chìm Nửa Thân Trên Thảm Cỏ Rêu (`SSA_fallen_stone_0..9` — đặc sản khảo cổ Stonehenge!):
# (idx, mode_origin_or_sanctum, deg, radius, length_m, width_m, thick_m, yaw_offset_deg, pitch_deg, roll_deg, use_bluestone)
FALLEN_STONE_SPECS: tuple[tuple[int, str, float, float, float, float, float, float, float, float, bool], ...] = (
    # 0: "Slaughter Stone" (Phiến Đá Tế Nằm cạnh lối vào chính Nam — đối diện trụ đứng `+9,2°` đúng như Stonehenge thật!)
    (0, "disc",    -8.8,   28.20, 3.95, 1.92, 0.86, +12.0,  +4.5, -5.0, False),
    # 1: Xà đá ngang gãy rớt xuống cỏ cạnh gốc trụ cụt Tây-Nam (`-48,5°`)
    (1, "disc",    -42.0,  28.35, 3.85, 1.48, 0.96, +32.0,  +9.5, +6.0, False),
    # 2: Cự thạch lớn ngã nghiêng ở khoảng trống cánh Tây (`-103,5°`)
    (2, "disc",    -103.5, 28.25, 4.35, 1.68, 1.02, -38.0, +12.5, -4.5, False),
    # 3: Phiến xà cổ vùi nửa thân vào rêu ở Tây-Bắc (`-136,8°`)
    (3, "disc",    -136.8, 28.50, 3.35, 1.42, 0.88, +6.0,   -7.5, +5.5, True),
    # 4: Đại cự thạch đổ sập ở khoảng trống Đông-Bắc (`+147,5°`)
    (4, "disc",    +147.5, 28.25, 4.50, 1.75, 1.05, +48.0, +10.5, -6.0, False),
    # 5: Phiến đá nằm rêu phong cánh Đông (`+109,5°`)
    (5, "disc",    +109.5, 28.35, 3.65, 1.46, 0.88, -22.0,  +6.0, +4.5, True),
    # 6: Cự thạch đổ dài ở sườn Đông-Nam (`+67,5°`, giữa trụ `+53,5°` và cổng `+80,5°`)
    (6, "disc",    +67.5,  28.15, 4.25, 1.62, 0.96, +35.0, -10.5, +5.0, False),
    # 7: "Altar Stone" (Phiến Đá Bàn Tế nằm nghiêng trong lòng vòng móng ngựa nội vi cánh Tây)
    (7, "sanctum", -63.0,  11.85, 3.45, 1.42, 0.78, +18.0,  +5.0, -4.0, True),
    # 8: Trụ đá lam ngã chéo trên đồi cỏ nội vi cánh Đông
    (8, "sanctum", +61.5,  12.55, 3.20, 1.28, 0.76, -28.0, +16.0, -5.5, True),
    # 9: Mảnh cự thạch cổ nằm ven bãi cỏ Nam-Đông nội vi
    (9, "sanctum", +24.5,  13.25, 2.90, 1.30, 0.74, +15.0,  -6.5, +4.0, False),
)

# ==============================================================================
# C. LÀNG CỔ CELTIC NẰM TRỌN BÊN TRONG LÒNG ĐẠI VÒNG CỰ THẠCH STONEHENGE (`r <= 24,6 m`)
# ==============================================================================
# 3 Nhà Tròn Mái Nón (`SSA_roundhouse_0..2`): (idx, sx, sy, diam, wall_h, roof_h, door_yaw_sanctum_deg)
ROUNDHOUSE_SPECS: tuple[tuple[int, float, float, float, float, float, float], ...] = (
    (0, -12.80, -14.10, 8.00, 2.48, 4.65, +64.0),   # Nhà tròn lớn cánh trái (nằm gọn trong vòng cự thạch ngoại vi!)
    (1, -7.15,  -20.25, 4.95, 1.86, 3.25, +48.0),   # Nhà tròn nhỏ tiền cảnh trái
    (2, +16.25, -10.85, 8.00, 2.46, 4.60, -58.0),   # Nhà tròn lớn cánh phải
)
# Chòi kho tròn nhỏ tiền cảnh phải (`SSA_village_cottage_front` — giữ đúng `count(SSA_roundhouse_) == 3`)
FRONT_GRANARY_SPEC: tuple[float, float, float, float, float, float] = (
    +8.15, -19.65, 5.00, 1.85, 3.25, -64.0
)

# 2 Nhà Chữ Nhật Mái Tranh Dốc Đôi (`SSA_rect_house_0..1`):
# (idx, sx, sy, width_x, depth_y, wall_h, gable_h, yaw_sanctum_deg, gable_front_door)
RECT_HOUSE_SPECS: tuple[tuple[int, float, float, float, float, float, float, float, bool], ...] = (
    (0, -0.25, -15.20, 5.10, 6.20, 2.68, 2.72, -4.0, True),   # Nhà đá đầu hồi mở cửa chính diện
    (1, +7.25, -13.00, 6.60, 4.80, 2.60, 2.66, +9.0, False),  # Nhà gỗ-đá mở cửa mặt bên + ghế gỗ
)

WELL_SXY = (+2.35, -21.65)
CART_SXY = (-6.15, -11.90)
SHED_SXY = (+14.35, -17.65)
TEEPEE_SXY = (+12.85, -14.60)

# 4 Cung Tường Rào Đá Hộc Thấp + Cọc Gỗ (`SSA_fence_0..3` tại `r_arc = 24,65 m`, nằm bên trong vòng ma pháp giữa `25,55 m` & vòng đá `28,10 m`):
FENCE_ARC_SPECS: tuple[tuple[int, float, float, float], ...] = (
    (0, 24.65, -46.0, -26.0),
    (1, 24.70, -23.5, -7.2),
    (2, 24.70, +7.8,  +24.5),
    (3, 24.65, +26.5, +46.0),
)

# 3 Lùm Cây Cổ Thụ & Bụi Rừng Hai Bên Cánh (nằm gọn trong vòng cự thạch ngoại vi!):
FLANK_TREE_SPECS: tuple[tuple[int, float, float, float, float], ...] = (
    (0, -19.80, -5.80,  8.10, 4.30),
    (1, +20.40, -2.20,  7.90, 4.20),
    (2, -18.80, +10.80, 7.30, 3.90),
)


def _roundhouse_front_point(sx: float, sy: float, diam: float, door_yaw_s_deg: float, extra: float = 1.25) -> tuple[float, float]:
    # R_z(yaw_s) @ (0, -1) = (+sin(yaw_s), -cos(yaw_s)) trong hệ thiết kế (sx, sy)!
    rad = math.radians(door_yaw_s_deg)
    r_step = 0.5 * diam * 1.22 + extra
    return (sx + r_step * math.sin(rad), sy - r_step * math.cos(rad))


def build_walk_graph() -> tuple[dict[str, tuple[float, float, float]], list[tuple[str, str]]]:
    """Đồ thị đi bộ 20 nút liên thông 100% từ ngoài Đại Cổng Cự Thạch Nam -> xuyên vào Làng Cổ Celtic -> Cổng Trilithon Nội Vi -> Bệ Tinh Thể & Sồi Avalon."""
    px_s, py_s = sanctum_polar_sxy(-16.5, 14.10)
    px_in, py_in = sanctum_polar_sxy(-16.5, 11.20)

    r0_door = _roundhouse_front_point(ROUNDHOUSE_SPECS[0][1], ROUNDHOUSE_SPECS[0][2], ROUNDHOUSE_SPECS[0][3], ROUNDHOUSE_SPECS[0][6], 1.35)
    r1_door = _roundhouse_front_point(ROUNDHOUSE_SPECS[1][1], ROUNDHOUSE_SPECS[1][2], ROUNDHOUSE_SPECS[1][3], ROUNDHOUSE_SPECS[1][6], 1.15)
    r2_door = _roundhouse_front_point(ROUNDHOUSE_SPECS[2][1], ROUNDHOUSE_SPECS[2][2], ROUNDHOUSE_SPECS[2][3], ROUNDHOUSE_SPECS[2][6], 1.15)
    gr_door = _roundhouse_front_point(FRONT_GRANARY_SPEC[0], FRONT_GRANARY_SPEC[1], FRONT_GRANARY_SPEC[2], FRONT_GRANARY_SPEC[5], 1.10)

    raw_sxy = {
        "south_gate":             (0.05, -29.60),   # Ngoài Đại Vòng Cự Thạch Ngoại Vi
        "outer_henge_gateway":    (0.05, -26.20),   # Xuyên qua Đại Cổng Stonehenge Ngoại Vi & tường làng
        "well_plaza":             (0.05, -22.20),
        "village_square":         (-0.20, -20.10),
        "roundhouse_1_door":      r1_door,
        "west_lane":              (-3.85, -19.20),
        "west_upper":             (-3.95, -16.80),
        "roundhouse_0_door":      r0_door,
        "rect_house_0_door":      (-0.15, -18.95),
        "east_plaza":             (4.30, -18.60),
        "granary_front_door":     gr_door,
        "rect_house_1_door":      (6.80, -16.25),
        "east_lane":              (11.40, -15.80),
        "small_shed_entry":       (11.95, -17.40),
        "roundhouse_2_door":      r2_door,
        "hillside_approach":      (-3.95, -11.20),
        "trilithon_portal_south": (px_s, py_s),
        "sanctum_lawn_south":     (px_in, py_in),
        "chest_altar_front":      (CHEST_SX + 1.10, CHEST_SY - 5.20),
        "avalon_oak_front":       (5.55, 4.95),
    }
    nodes = {}
    for k, (sx, sy) in raw_sxy.items():
        z = float(terrain_height_sxy(sx, sy))
        nodes[k] = s2w(sx, sy, z)

    edges = [
        ("south_gate", "outer_henge_gateway"),
        ("outer_henge_gateway", "well_plaza"),
        ("well_plaza", "village_square"),
        ("village_square", "roundhouse_1_door"),
        ("village_square", "rect_house_0_door"),
        ("village_square", "east_plaza"),
        ("east_plaza", "granary_front_door"),
        ("east_plaza", "rect_house_1_door"),
        ("rect_house_1_door", "east_lane"),
        ("east_lane", "small_shed_entry"),
        ("east_lane", "roundhouse_2_door"),
        ("village_square", "west_lane"),
        ("west_lane", "west_upper"),
        ("west_upper", "roundhouse_0_door"),
        ("west_upper", "hillside_approach"),
        ("hillside_approach", "trilithon_portal_south"),
        ("trilithon_portal_south", "sanctum_lawn_south"),
        ("sanctum_lawn_south", "chest_altar_front"),
        ("chest_altar_front", "avalon_oak_front"),
    ]
    return nodes, edges


def walk_graph_status() -> tuple[bool, int, list[str], float]:
    """Trả về `(is_connected, node_count, unreachable_nodes, max_slope_deg)`."""
    nodes, edges = build_walk_graph()
    adj: dict[str, list[str]] = {k: [] for k in nodes}
    max_slope_deg = 0.0
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
        pa, pb = nodes[a], nodes[b]
        horiz = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        vert = abs(pb[2] - pa[2])
        slope = math.degrees(math.atan2(vert, max(horiz, 1e-6)))
        if slope > max_slope_deg:
            max_slope_deg = slope

    seen = {"south_gate"}
    q = deque(["south_gate"])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                q.append(v)
    unreachable = sorted(set(nodes) - seen)
    return (len(unreachable) == 0, len(nodes), unreachable, round(max_slope_deg, 2))
