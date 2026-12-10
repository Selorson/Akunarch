r"""
Bố cục mặt bằng `v2`, hàm độ cao địa hình hệ thống Hẻm Vực Chữ Y cắt đứt 100% sa bàn
và đồ thị giao thông liên thông (`walk_graph`) cho Bản Thật E8-A:
Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh (`singularity-grey-ash-buffer`).

Cải tổ kiến trúc – địa chất `v2` theo góp ý của tác giả:
  1. Hệ thống Hẻm Vực Đứt Gãy Chữ Y chia cắt VẬT LÝ 100% từ mép này sang mép kia (0 cầu đất nối tắt!):
     - Hẻm vực Sông Khô Chính đi từ vách cắt Nam `(X = +9,5, Y = -35,0)` uốn qua gầm Cầu Treo Đỏ tại `(-8,0, -17,0)`
       rồi thoát hẳn ra vách cắt Tây `(X = -35,0, Y = -13,0)` ngay sau lưng nhà bê tông sập 7 tầng.
     - Nhánh Khe Vực Đứt Gãy Phía Bắc tách từ `(-18,0, -14,2)` chạy dọc giữa Đảo Cao Ốc Đổ Nát (`X < -23`)
       và Thành Lũy Khu 9 (`X > -13,5`) thoát hẳn ra vách cắt Bắc `(X = -19,4, Y = +35,0)`.
     -> Bắt buộc phải qua Cầu Treo Thép Đỏ Golden Gate mới sang được Cổng Tây Khu 9, và qua Cầu Giàn Thép Công Binh
        mới sang được Đảo Cao Ốc Phế Tích!
  2. Vách đá Escarpment Đông – Tây gồ ghề tự nhiên hạ từ Cao nguyên Khu 9 (`z ~ 22,8 m`) xuống Thung lũng Tiền tuyến (`z ~ 7,8 m`),
     xóa bỏ rãnh thẳng nhân tạo dọc cầu cạn, làm rõ lý do Cầu Cạn Đường Sắt 5 trụ chữ H phải nâng tàu ở cao độ `15,2 m`.

Module thuần Python + NumPy (không phụ thuộc `bpy`), nạp tức thì trong `unittest`.
Tách độc lập 100% khỏi `singularity_grey_ash_buffer_parts.py` để bảo toàn tuyệt đối Bản cơ khí.
"""
from __future__ import annotations

import math
from collections import deque
import numpy as np

# ---------------- Kích thước tổng thể sa bàn địa chất 70 x 70 m ----------------
HALF_SPAN = 35.0
ENVELOPE_HALF_XY = 36.2
Z_BASE_BOT = 0.0
PARAPET_H = 0.90  # Chuẩn lan can / tường chắn ngực an toàn [0.85, 0.95] m

HERO_AZ_RAD = math.radians(-48.68)
CAM_DIR_XY = (math.cos(HERO_AZ_RAD), math.sin(HERO_AZ_RAD))

# ---------------- 1. Đảo Tiền Đồn Phế Tích Tây Nam (góc trái tiền cảnh) ----------------
REBAR_FRAME_XY = (-29.6, -28.2)
Z_REBAR_PAD = 15.50

# ---------------- 2. Đảo Cao Ốc Chọc Trời Đổ Nát Tây Bắc (cô lập hoàn toàn bởi khe vực!) ----------------
STEEL_MIDRISE_XY = (-31.0, -3.6)
Z_MIDRISE_PAD = 20.60

SKYSCRAPER_SPIRE_XY = (-29.2, 4.2)
Z_SPIRE_PAD = 21.60
Z_SPIRE_ROOF = 46.40
Z_SPIRE_TIP = 54.20

SKYSCRAPER_ARTDECO_XY = (-29.6, 16.8)
Z_ARTDECO_PAD = 22.80
Z_ARTDECO_ROOF = 47.00
Z_ARTDECO_TIP = 55.00

# Cầu giàn thép công binh bắc ngang Khe Vực Bắc nối Khu 9 sang Đảo Cao Ốc Phế Tích
NORTH_TRUSS_WEST = (-22.6, 2.2, 21.55)
NORTH_TRUSS_EAST = (-12.2, 2.2, 22.45)

# ---------------- 3. Cầu Treo Thép Đỏ Gỉ Golden Gate vượt vuông góc Hẻm Vực Sông Khô Chính ----------------
BRIDGE_SOUTH_ABUT = (-11.8, -30.6, 16.00)
BRIDGE_NORTH_ABUT = (-4.2, -3.4, 22.10)
BRIDGE_T1 = 0.34   # Trụ chữ H chính cao sừng sững dưới lòng hẻm vực (-9.22, -21.35)
BRIDGE_T2 = 0.74   # Trụ chữ H nhịp bắc trên thềm đá vách phải (-6.18, -10.47)
Z_BRIDGE_PYLON1_PAD = 4.25
Z_BRIDGE_PYLON1_TOP = 37.40
Z_BRIDGE_PYLON2_PAD = 9.80
Z_BRIDGE_PYLON2_TOP = 31.80

# ---------------- 4. Tuyến Cầu Cạn Đường Sắt 5 Trụ Chữ H & Thung Lũng Tiền Tuyến ----------------
RAIL_X = 15.60
RAIL_Y_START = -30.20
RAIL_Y_PORTAL = 11.20
Z_RAIL_DECK = 15.20
RAIL_PIER_YS = (-25.8, -17.8, -9.8, -1.8, 5.4)

LOWER_ROAD_X = 21.40
LOWER_PORTAL_Y = 9.60
Z_LOWER_PORTAL = 8.60

# ---------------- 5. Tổ Hợp Pháo Đài Khoa Học Khu 9 (Đất liền cao điểm Đông Bắc) ----------------
Z_FORTRESS_COURTYARD = 22.80
Z_FORTRESS_RIGHT_DECK = 23.60

WEST_GATE_XY = (-4.2, 1.4)
ARMORED_CORE_XY = (-2.2, 18.4)
Z_CORE_BASE = 22.80
Z_CORE_TOP = 34.40
CORE_RAMP_FOOT_XY = (-2.2, 5.8)
CORE_RAMP_HEAD_XY = (-2.2, 11.4)
Z_CORE_PORTAL_SILL = 26.00

OBSERVATORY_DOME_XY = (-14.0, 22.8)
Z_DOME_BASE = 28.80
Z_DOME_APEX = 37.60
DOME_RADIUS = 3.45

RADAR_TOWER_XY = (-2.4, 20.8)
Z_RADAR_PEDESTAL_TOP = 44.20
RADAR_DISH_CENTER = (-2.6, 16.2, 49.50)
RADAR_DISH_DIAM = 14.00
Z_ANTENNA_APEX = 57.20

HELIPAD_XY = (10.0, 22.6)
Z_HELIPAD_DECK = 30.00
HELIPAD_SIZE = 8.40

# 2 Tua-bin Điện Gió 3 cánh cao vút cánh phải
TURBINE_1_BASE = (19.6, 27.4, 21.80)
TURBINE_1_HUB_Z = 43.20
TURBINE_1_BLADE_R = 7.40

TURBINE_2_BASE = (29.0, 24.2, 20.20)
TURBINE_2_HUB_Z = 38.80
TURBINE_2_BLADE_R = 7.10

# 4 công sự / trạm gác tiền tuyến bố trí tự nhiên theo đúng ảnh gốc (lùi sau hành lang bắn của lô cốt!)
SHACK_SPECS = (
    # (x, y, z_pad, w, d, h, yaw_deg, stories)
    (29.2, -25.4, 7.62, 4.6, 3.9, 3.1, -8.0, 1),    # 0: Trạm gác tiền tiêu lùi sau Lô cốt 1 (0 chắn tầm bắn hướng Nam!)
    (29.4, -15.6, 7.86, 5.0, 4.0, 3.2, 6.0, 1),     # 1: Nhà hậu cần kẹp sát vách Đông (ngoài quạt bắn Lô cốt 0!)
    (28.6, 5.4, 8.55, 4.8, 4.3, 5.8, -10.0, 2),     # 2: Lô cốt kiểm soát 2 tầng sát vách đá cạnh Hầm Dưới
    (14.5, 15.6, 23.60, 3.8, 3.2, 3.2, 0.0, 1),     # 3: Đài chỉ huy phòng không trên sàn thượng Hầm Trên (thoáng Helipad & Rada SAM!)
)

VEHICLE_SPECS = (
    # (x, y, z_base, kind, yaw_deg)
    (3.6, 9.4, Z_FORTRESS_COURTYARD, "yellow_loader", -32.0),     # 0: Xe xúc lật công binh bọc thép CAT 988 (bánh lốp gai tròn + thủy lực Z-bar)
    (24.4, -0.6, 8.28, "wrecked_apc", 18.0),                      # 1: Thiết giáp 8 bánh 8x8 IFV trúng đạn (8 bánh lốp gai + giáp nghiêng V-hull + pháo 30mm)
    (23.2, -19.2, 7.78, "olive_truck", 64.0),                     # 2: Xe tải quân sự bọc giáp 6x6 Gun-Truck (6 bánh lốp gai + kính chắn đạn + ụ súng nóc)
    (-6.4, 8.6, Z_FORTRESS_COURTYARD, "tracked_tankette", -62.0), # 3: Thiết giáp bánh xích công binh - tuần tiễu sân Tây Khu 9
)

# 3 Lô cốt bê tông cốt thép 8 cạnh lỗ châu mai kép (`GAB_pillbox_0..2` — tích hợp thẳng lên tuyến tường chắn & mũi tiền tiêu, 0 bị tường/nhà che!)
PILLBOX_SPECS = (
    # (x, y, z_pad, radius, height, aim_yaw_deg, has_cupola)
    (25.95, -6.80, 8.02, 1.38, 2.75, -102.0, True),  # 0: Lô cốt tích hợp NGAY TRÊN TUYẾN TƯỜNG CHẮN (mũi châu mai nhô ra trước tường, quạt bắn 180° sạch!)
    (24.80, -31.40, 7.52, 1.38, 2.60, -104.0, True), # 1: Lô cốt mũi nhọn tiền tiêu ĐỨNG TRƯỚC nhà gác 0 (khóa cửa ngõ đường bộ Nam, 0 vật cản!)
    (-9.20, -1.20, 21.60, 1.36, 2.50, -108.0, False),# 2: Lô cốt mép vực khóa dọc mặt Cầu Treo Đỏ Golden Gate
)

# Đài tháp bê tông cao điểm sau tường chắn nâng ụ pháo ZU-23-2 cao vượt đỉnh tường +2,35 m (`GAB_flak_watchtower`)
FLAK_TOWER_XY = (29.80, -3.10)
Z_FLAK_TOWER_PAD = 8.24
Z_FLAK_TOWER_DECK = 12.10  # Cao hơn đỉnh tường chắn (z ~ 11.0 m) +1.10 m, nòng pháo ở z = 13.35 m bắn vượt tường 100%!

# 4 Ụ súng / Tháp pháo phòng thủ chuyên dụng (`GAB_gun_turret_0..3`, cộng thêm `GAB_fortress_aa_turret` = 5 ụ pháo!)
GUN_TURRET_SPECS = (
    # (x, y, z_base, kind, aim_yaw_deg)
    (FLAK_TOWER_XY[0], FLAK_TOWER_XY[1], Z_FLAK_TOWER_DECK + 0.02, "revetted_zu23", -106.0), # 0: Ụ ZU-23-2 đặt trên ĐÀI THÁP CAO 3,9 m bắn vượt đỉnh tường chắn & canh trời thấp!
    (0.7, 3.6, Z_FORTRESS_COURTYARD + 0.04, "ciws_gatling", -82.0),   # 1: Tổ hợp pháo phòng không tầm cực gần CIWS Phalanx 6 nòng ngóc +32° canh trời Nam (thoáng vòm Cổng Tây)!
    (-9.2, 5.6, Z_FORTRESS_COURTYARD + 0.04, "twin_mg_cupola", -162.0), # 2: Tháp súng máy nòng đôi bọc thép khóa đầu Cầu Giàn Thép Bắc
    (5.6, 4.0, Z_FORTRESS_COURTYARD + 0.04, "cannon_105mm", -78.0),   # 3: Tháp pháo đại bác 105mm bọc giáp vát cạnh trên đại lô cốt trung tâm
)

# Hệ thống Tên lửa Phòng không Tầm trung - Cao (`Patriot / NASAMS` 4 ống phóng nghiêng +40°) & Đài Rada Mảng pha Điều khiển Hỏa lực
SAM_LAUNCHER_SPECS = (
    # (x, y, z_pad, aim_yaw_deg, elev_deg)
    (25.60, 16.80, 22.20, -58.0, 40.0),   # 0: Khẩu đội SAM Đông trên thềm cao vách đá Khu 9 (khóa bầu trời Đông - Nam)
    (-12.40, 12.80, 22.80, -138.0, 42.0), # 1: Khẩu đội SAM Tây trên thềm phẳng Khu 9 (khóa bầu trời Tây - Bắc, 9/9 điểm đế phẳng 22,8 m!)
)
SAM_RADAR_SPEC = (17.60, 22.30, Z_FORTRESS_RIGHT_DECK + 0.03, -68.0)  # Đài Rada mảng pha AN/MPQ-65 đặt trên thượng đài bastion_9

# 8 cụm đổ nát hữu cơ chuẩn hóa sạch (kích thước đa dạng, rải đúng chân các vùng sập nổ!)
RUBBLE_SPECS = (
    (-23.8, -26.8, 4.6, 3.7, 18.0),    # 0: Chân sàn sập nhà bê tông 7 tầng góc trái
    (-17.4, -29.8, 3.8, 3.1, 62.0),    # 1: Bãi đổ nát ven đường dẫn lên Cầu Treo Đỏ
    (-24.4, -3.4, 3.3, 2.8, 35.0),     # 2: Sườn Nam Đảo Cao Ốc (cách Tháp Kính > 6.5 m -> 0 overlap!)
    (-26.8, 10.2, 3.8, 3.2, 52.0),     # 3: Hố sập lớn giữa Tháp Kính & Cao Ốc Art Deco (trên nền phẳng Đảo Tây Bắc!)
    (-28.4, 24.8, 3.6, 3.0, 24.0),     # 4: Chân sườn Bắc Cao Ốc Art Deco (nằm trọn trên thềm phẳng Đảo Tây Bắc!)
    (3.2, -0.4, 4.0, 3.1, 45.0),       # 5: Thềm công trường bị pháo kích trước đại thành lũy Khu 9
    (8.6, 2.2, 3.6, 2.8, 12.0),        # 6: Đống bê tông vỡ chân trụ chống trước Hầm Trên
    (19.2, -12.4, 3.7, 2.8, 55.0),     # 7: Đống vỡ trước tường chắn chống tăng thung lũng dưới
)

# Hạt polyline tim sông khô chính (Nam -> Gầm Cầu Treo -> Vách Tây) & nhánh khe vực Bắc uốn lượn tự nhiên
MAIN_RIVER_PTS = np.array([
    (9.8, -35.8),
    (5.6, -29.0),
    (0.6, -22.5),
    (-4.2, -18.6),
    (-8.8, -16.8),   # Cắt vuông góc ngay dưới nhịp chính Cầu Treo Đỏ!
    (-15.8, -14.8),
    (-25.2, -12.8),
    (-35.8, -14.2),  # Thoát hẳn ra vách cắt Tây!
], dtype=np.float64)

NORTH_RIFT_PTS = np.array([
    (-15.8, -14.8),  # Tách mượt ngay từ khúc cua Sông Khô Chính
    (-19.2, -6.5),
    (-17.6, 2.2),    # Đi ngay dưới gầm Cầu Giàn Thép Công Binh
    (-20.4, 11.5),
    (-20.8, 22.5),
    (-21.2, 35.8),   # Thoát hẳn ra vách cắt Bắc!
], dtype=np.float64)


def smoothstep(e0: float, e1: float, x: float | np.ndarray):
    t = np.clip((x - e0) / (e1 - e0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def bridge_point(t: float) -> tuple[float, float, float]:
    x = BRIDGE_SOUTH_ABUT[0] + (BRIDGE_NORTH_ABUT[0] - BRIDGE_SOUTH_ABUT[0]) * t
    y = BRIDGE_SOUTH_ABUT[1] + (BRIDGE_NORTH_ABUT[1] - BRIDGE_SOUTH_ABUT[1]) * t
    z_lin = BRIDGE_SOUTH_ABUT[2] + (BRIDGE_NORTH_ABUT[2] - BRIDGE_SOUTH_ABUT[2]) * t
    camber = 0.55 * 4.0 * t * (1.0 - t)
    return (x, y, z_lin + camber)


def _polyline_dist_and_progress(X: np.ndarray, Y: np.ndarray, pts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Tính khoảng cách ngắn nhất từ lưới (X, Y) tới polyline `pts` và tham số dọc tuyến `u in [0, 1]`."""
    best_d2 = np.full_like(X, 1e12, dtype=np.float64)
    best_u = np.zeros_like(X, dtype=np.float64)
    seg_lens = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
    tot_len = float(np.sum(seg_lens))
    cum = 0.0
    for k in range(len(pts) - 1):
        ax, ay = pts[k]
        bx, by = pts[k + 1]
        vx, vy = bx - ax, by - ay
        v2 = vx * vx + vy * vy + 1e-12
        t = np.clip(((X - ax) * vx + (Y - ay) * vy) / v2, 0.0, 1.0)
        px = ax + t * vx
        py = ay + t * vy
        d2 = (X - px) ** 2 + (Y - py) ** 2
        u_here = (cum + t * seg_lens[k]) / tot_len
        mask = d2 < best_d2
        best_d2 = np.where(mask, d2, best_d2)
        best_u = np.where(mask, u_here, best_u)
        cum += float(seg_lens[k])
    return np.sqrt(best_d2), best_u


def main_river_distance(X: np.ndarray | float, Y: np.ndarray | float) -> tuple[np.ndarray, np.ndarray]:
    xa = np.asarray(X, dtype=np.float64)
    ya = np.asarray(Y, dtype=np.float64)
    return _polyline_dist_and_progress(xa, ya, MAIN_RIVER_PTS)


def north_rift_distance(X: np.ndarray | float, Y: np.ndarray | float) -> tuple[np.ndarray, np.ndarray]:
    xa = np.asarray(X, dtype=np.float64)
    ya = np.asarray(Y, dtype=np.float64)
    return _polyline_dist_and_progress(xa, ya, NORTH_RIFT_PTS)


def canyon_center_x(y: np.ndarray | float) -> np.ndarray | float:
    """Hàm tra cứu tim khe vực theo Y (phục vụ tương thích kiểm thử & phân vùng Đông - Tây)."""
    ya = np.asarray(y, dtype=np.float64)
    # Từ Y=-35..-15 bám theo Sông Khô Chính; từ Y>-15 bám theo Nhánh Khe Vực Bắc
    y_nodes = np.array([-35.5, -29.0, -22.5, -18.5, -15.0, -5.0, 2.2, 12.0, 23.5, 35.5], dtype=np.float64)
    x_nodes = np.array([9.6, 5.2, 0.4, -4.2, -17.2, -18.2, -18.4, -18.8, -19.2, -19.6], dtype=np.float64)
    res = np.interp(ya, y_nodes, x_nodes)
    return float(res) if np.ndim(y) == 0 else res


def _pad_blend(X: np.ndarray, Y: np.ndarray, cx: float, cy: float, hx: float, hy: float, margin: float) -> np.ndarray:
    """San nền siêu-elip bậc 4 (`superellipse`) bo góc mềm mại: vừa ngoại tiếp trọn đế chữ nhật vừa 0 tràn xa!"""
    rx = hx * 1.22 + 0.08
    ry = hy * 1.22 + 0.08
    u4 = ((X - cx) / max(rx, 0.2)) ** 4 + ((Y - cy) / max(ry, 0.2)) ** 4
    rr = u4 ** 0.25
    d_m = np.maximum(rr - 1.0, 0.0) * min(rx, ry)
    return 1.0 - smoothstep(0.0, margin, d_m)


def terrain_height_grid(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    # 1. Nhiễu đá gãy góc đa tần số không tuần hoàn sóng đều
    ridged_1 = np.abs(np.sin(X * 0.37 + 0.8 * np.cos(Y * 0.29))) - 0.5
    ridged_2 = np.abs(np.cos(X * 0.83 - Y * 0.71 + 0.5)) - 0.5
    crag_detail = 0.62 * ridged_1 + 0.40 * ridged_2

    # Hố đạn pháo (shell craters) tạo độ lồi lõm chiến trường hậu tận thế trên cao nguyên & thung lũng
    craters = np.zeros_like(X, dtype=np.float64)
    crater_specs = [
        (-21.5, -26.5, 2.4, 0.85),
        (-25.2, -6.8, 2.2, 0.75),
        (2.8, -1.2, 2.3, 0.70),
        (19.2, -23.5, 2.5, 0.72),
        (25.8, -10.8, 2.3, 0.68),
        (12.2, -14.5, 2.8, 0.85),
    ]
    for ccx, ccy, cr_r, cr_d in crater_specs:
        rr = np.hypot(X - ccx, Y - ccy) / cr_r
        bowl = np.clip(1.0 - rr * rr, 0.0, 1.0) ** 1.5
        rim = np.exp(-(((rr - 1.05) / 0.22) ** 2)) * 0.28
        craters += cr_d * (rim - bowl)

    # 2. Ba miền cao độ nền TRƯỚC KHI khoét hẻm vực chữ Y:
    # (a) Đảo Tiền Đồn Tây Nam (góc trái tiền cảnh: nhà bê tông 7 tầng & đầu Nam Cầu Treo)
    z_sw_island = 15.45 + 0.65 * smoothstep(-35.0, -20.0, Y) + 0.55 * crag_detail + craters

    # (b) Đảo Cao Ốc Đổ Nát Tây Bắc (cô lập phía Tây Khe Vực Bắc)
    z_nw_island = 20.60 + 2.35 * smoothstep(-6.0, 18.0, Y) + 0.60 * crag_detail + craters

    # (c) Đất liền phía Đông: Cao nguyên Pháo đài Khu 9 (Bắc) hạ vách đá Escarpment gồ ghề xuống Thung lũng Tiền tuyến (Nam)
    # Mũi đá Cổng Tây vươn tới Y = -5.6 để đón nhịp Bắc Cầu Treo Đỏ tự nhiên (0 ụ tròn!); tại Hầm Tàu X=15.6 lùi về Y = 11.8
    west_promontory = -3.4 * np.exp(-(((X - (-4.5)) / 5.2) ** 2))
    y_escarp = (
        -2.4
        + west_promontory
        + 7.2 * smoothstep(-0.5, 11.5, X)
        + 7.2 * smoothstep(11.0, 18.0, X)
        - 2.8 * smoothstep(23.5, 33.5, X)
        + 1.15 * np.sin(X * 0.24 + 0.5)
    )
    # Bậc thềm công trường phòng thủ trước thành lũy Khu 9 (X in [0.5, +11.5], Y in [-2.8, +4.2], z ~ 15.8 m)
    w_apron = (
        smoothstep(-3.8, -1.2, Y)
        * (1.0 - smoothstep(3.2, 5.8, Y))
        * smoothstep(-0.2, 2.2, X)
        * (1.0 - smoothstep(10.5, 13.5, X))
    )
    t_high_fort = smoothstep(y_escarp - 3.6, y_escarp + 3.4, Y)

    # Cao nguyên Khu 9 (z ~ 22.8 - 23.6 m, hạ nhẹ ở sườn gió Đông Bắc cho 2 Tua-bin)
    z_fort_high = 22.80 + 0.80 * smoothstep(4.0, 15.0, X) * (1.0 - smoothstep(20.0, 28.0, X))
    w_turb_ridge = smoothstep(17.5, 23.5, X) * smoothstep(16.0, 22.5, Y)
    z_turb_ridge = 21.80 - 1.65 * smoothstep(19.5, 31.0, X) + 0.68 * crag_detail
    z_khu9_top = z_fort_high * (1.0 - w_turb_ridge) + z_turb_ridge * w_turb_ridge

    # Thung lũng Tiền tuyến phía Nam (z ~ 7.5 - 8.6 m) có gò đá tự nhiên ven bờ Đông sông khô (X ~ +2..+11, Y ~ -20..-6)
    bluff_w = np.exp(-(((X - 6.2) / 5.4) ** 2)) * np.exp(-(((Y - (-11.5)) / 7.8) ** 2))
    z_valley_low = 7.45 + 1.15 * smoothstep(-33.0, 9.6, Y) + 3.40 * bluff_w + 0.28 * crag_detail + 0.55 * craters

    z_east_raw = z_valley_low + (z_khu9_top - z_valley_low) * t_high_fort
    z_east_main = z_east_raw * (1.0 - 0.78 * w_apron) + (15.85 + 0.35 * crag_detail) * (0.78 * w_apron)

    # Ghép 3 miền nền theo ranh giới khe vực
    w_north_west = smoothstep(-15.5, -12.5, Y) * (1.0 - smoothstep(-21.5, -16.5, X))
    w_south_west = (1.0 - smoothstep(-16.5, -12.5, Y)) * (1.0 - smoothstep(-4.0, 4.0, X - (2.0 - 0.55 * (Y + 25.0))))
    z_plateau = z_east_main * (1.0 - w_north_west) + z_nw_island * w_north_west
    z_plateau = z_plateau * (1.0 - w_south_west) + z_sw_island * w_south_west

    # San phẳng mặt đế các công trình trên từng đảo TRƯỚC KHI khoét hẻm vực (để KHÔNG BAO GIỜ lấp mất hẻm vực!)
    plateau_pads = [
        (REBAR_FRAME_XY[0], REBAR_FRAME_XY[1], 4.2, 4.2, 2.0, Z_REBAR_PAD),
        (BRIDGE_SOUTH_ABUT[0], BRIDGE_SOUTH_ABUT[1], 2.5, 2.5, 1.8, BRIDGE_SOUTH_ABUT[2] - 0.15),
        (STEEL_MIDRISE_XY[0], STEEL_MIDRISE_XY[1], 2.8, 2.6, 1.6, Z_MIDRISE_PAD),
        (SKYSCRAPER_SPIRE_XY[0], SKYSCRAPER_SPIRE_XY[1], 3.8, 3.8, 1.6, Z_SPIRE_PAD),
        (SKYSCRAPER_ARTDECO_XY[0], SKYSCRAPER_ARTDECO_XY[1], 4.2, 3.8, 1.6, Z_ARTDECO_PAD),
        (NORTH_TRUSS_WEST[0], NORTH_TRUSS_WEST[1], 1.6, 1.8, 1.2, NORTH_TRUSS_WEST[2] - 0.12),
        (NORTH_TRUSS_EAST[0], NORTH_TRUSS_EAST[1], 1.6, 1.8, 1.2, NORTH_TRUSS_EAST[2] - 0.12),
        (BRIDGE_NORTH_ABUT[0], BRIDGE_NORTH_ABUT[1], 2.6, 2.4, 1.8, BRIDGE_NORTH_ABUT[2] - 0.25),
        (-0.8, 15.5, 10.6, 12.6, 2.2, Z_FORTRESS_COURTYARD),
        (OBSERVATORY_DOME_XY[0], OBSERVATORY_DOME_XY[1], 4.2, 4.2, 1.8, Z_FORTRESS_COURTYARD),
        (12.8, 18.8, 5.6, 5.4, 2.0, Z_FORTRESS_RIGHT_DECK),
        (TURBINE_1_BASE[0], TURBINE_1_BASE[1], 3.2, 3.2, 2.2, TURBINE_1_BASE[2]),
        (TURBINE_2_BASE[0], TURBINE_2_BASE[1], 3.0, 3.0, 2.2, TURBINE_2_BASE[2]),
        (LOWER_ROAD_X, 6.5, 3.4, 3.2, 1.8, Z_LOWER_PORTAL),
        (LOWER_ROAD_X, -13.0, 2.8, 14.5, 1.8, 7.88),
    ]
    for py_i in RAIL_PIER_YS:
        z_p = 7.55 + 0.85 * smoothstep(-28.0, 6.0, py_i)
        plateau_pads.append((RAIL_X, py_i, 2.0, 1.25, 1.1, float(z_p)))
    for px_b, py_b, pz_b, pr_b, *_ in PILLBOX_SPECS:
        plateau_pads.append((px_b, py_b, pr_b * 1.15, pr_b * 1.15, 1.3, pz_b))
    plateau_pads.append((FLAK_TOWER_XY[0], FLAK_TOWER_XY[1], 2.0, 2.0, 1.4, Z_FLAK_TOWER_PAD))
    for sm_x, sm_y, sm_z, *_ in SAM_LAUNCHER_SPECS:
        plateau_pads.append((sm_x, sm_y, 2.4, 2.4, 1.6, sm_z))
    for sx, sy, sz, sw, sd, *_ in SHACK_SPECS:
        plateau_pads.append((sx, sy, sw * 0.62, sd * 0.66, 1.4, sz))
    # San phẳng thềm đá trước & dưới miệng Hầm Trên (Y = 7.0..12.2) xuống z = 12.5 m để cầu cạn & ray 0% chạm đá!
    plateau_pads.append((RAIL_X, 9.6, 2.2, 2.6, 0.9, 12.50))

    for cx, cy, hx, hy, mrg, zt in plateau_pads:
        w = _pad_blend(X, Y, cx, cy, hx, hy, mrg)
        z_plateau = z_plateau * (1.0 - w) + zt * w

    # 3. KHOÉT ĐỨT HOÀN TOÀN HỆ THỐNG HẺM VỰC CHỮ Y (SÔNG KHÔ CHÍNH + KHE VỰC ĐỨT GÃY BẮC)!
    d_main, u_main = main_river_distance(X, Y)
    d_rift, u_rift = north_rift_distance(X, Y)

    # Bề rộng đáy sông khô chính (~3.6 m) & vách đá bậc thang mượt tự nhiên (giảm răng cưa lưới chéo C2!)
    w_bed_main = 3.65 - 0.40 * u_main + 0.25 * np.sin(u_main * 12.0)
    w_rim_main = w_bed_main + 5.30
    t_main = smoothstep(w_bed_main, w_rim_main, d_main)
    t_main_step = 0.72 * t_main + 0.16 * smoothstep(0.22, 0.50, t_main) + 0.12 * smoothstep(0.60, 0.88, t_main)
    z_floor_main = 3.45 + 1.15 * u_main - 0.26 * np.exp(-((d_main / 1.45) ** 2))

    # Khe vực đứt gãy phía Bắc (khớp mượt cao độ đáy 4.12 m ngay ngã ba chữ Y, sâu 16 m tới tận mép Bắc!)
    w_bed_rift = 2.15 + 0.22 * np.sin(u_rift * 13.0 + 0.8)
    w_rim_rift = w_bed_rift + 2.85
    t_rift = smoothstep(w_bed_rift, w_rim_rift, d_rift)
    t_rift_step = 0.58 * t_rift + 0.26 * smoothstep(0.22, 0.48, t_rift) + 0.16 * smoothstep(0.62, 0.88, t_rift)
    z_floor_rift = 4.12 + 2.35 * u_rift

    # Hợp nhất 2 nhánh khe vực chữ Y (lấy bề mặt thấp hơn để giao cắt chữ Y mượt tuyệt đối!)
    z_after_main = z_floor_main + (z_plateau - z_floor_main) * t_main_step
    z_after_rift = z_floor_rift + (z_plateau - z_floor_rift) * t_rift_step
    Z = np.minimum(z_after_main, z_after_rift)

    # Gờ đá gãy góc tự nhiên dọc hai bên sườn hẻm vực (bảo toàn lòng bùn phẳng mịn 100% ở đáy sông!)
    not_in_bed = smoothstep(w_bed_main - 0.1, w_bed_main + 0.9, d_main) * smoothstep(w_bed_rift - 0.1, w_bed_rift + 0.8, d_rift)
    in_cliff = not_in_bed * np.clip(
        (1.0 - smoothstep(w_rim_main - 1.2, w_rim_main, d_main)) + (1.0 - smoothstep(w_rim_rift - 0.9, w_rim_rift, d_rift)),
        0.0, 1.0,
    )
    rock_jagged = 1.05 * ridged_2 + 0.55 * ridged_1 + 0.32 * np.sin(X * 0.92 + 1.4 * np.cos(Y * 0.87))
    Z = Z + in_cliff * rock_jagged

    # 4. Chỉ đặt 2 bệ móng elip nhỏ gọn cho Trụ Cầu Treo 1 (dưới hẻm vực) & Trụ Cầu Treo 2 (trên thềm vách phải)
    p1_xy = bridge_point(BRIDGE_T1)
    p2_xy = bridge_point(BRIDGE_T2)
    for px_f, py_f, hx_f, hy_f, z_f in [
        (p1_xy[0], p1_xy[1], 1.75, 1.45, Z_BRIDGE_PYLON1_PAD),
        (p2_xy[0], p2_xy[1], 1.65, 1.35, Z_BRIDGE_PYLON2_PAD),
    ]:
        wf = _pad_blend(X, Y, px_f, py_f, hx_f, hy_f, 1.25)
        Z = Z * (1.0 - wf) + z_f * wf

    return np.clip(Z, 2.80, 26.00)


def terrain_height_at(x: float, y: float) -> float:
    arr = terrain_height_grid(np.array([[x]], dtype=np.float64), np.array([[y]], dtype=np.float64))
    return float(arr[0, 0])


# ---------------- Đồ thị đi bộ & cơ giới liên thông (`walk_graph` — MỌI NHÁNH PHẢI QUA CẦU THẬT!) ----------------
WALK_NODES: dict[str, tuple[float, float, float]] = {
    # Đảo Tiền Đồn Tây Nam -> BẮT BUỘC đi qua Cầu Treo Đỏ mới sang được Khu 9!
    "urban_rebar_ruin":       (-25.2, -28.0, 15.6),
    "urban_bridge_approach":  (-11.8, -30.6, 16.0),
    "bridge_south_mouth":     (-11.8, -30.6, 16.0),
    "bridge_mid_deck":        bridge_point(0.50),
    "bridge_north_mouth":     (-4.2, -3.4, 22.1),
    # Cổng Tây Khu 9 -> chia 2 ngả: vào Sân Pháo Đài HOẶC qua Cầu Giàn Thép Công Binh sang Đảo Cao Ốc!
    "west_fortress_gate":     (-4.2, 0.6, 22.8),
    "north_truss_east_mouth": (-12.2, 2.2, 22.45),
    "north_truss_west_mouth": (-22.6, 2.2, 21.55),
    "urban_spire_plaza":      (-25.8, 4.2, 21.6),
    "urban_artdeco_plaza":    (-24.8, 16.2, 22.8),
    # Nội khu Pháo Đài Khoa Học Khu 9
    "fortress_courtyard_w":   (-2.2, 6.2, 22.8),
    "armored_core_portal":    (-2.2, 11.4, 26.0),
    "fortress_courtyard_c":   (3.4, 9.5, 22.8),
    "fortress_right_deck":    (12.2, 15.8, 23.6),
    "helipad_deck_entry":     (10.0, 18.2, 30.0),
    "turbine_ridge_walk":     (21.5, 24.5, 21.5),
    # Thung lũng Tiền tuyến tầng dưới -> vào Hầm Đường Bộ
    "lower_road_south":       (21.4, -28.0, 7.6),
    "lower_checkpoint_gate":  (21.4, -6.5, 8.0),
    "lower_road_tunnel":      (21.4, 9.6, 8.6),
}

WALK_EDGES: tuple[tuple[str, str], ...] = (
    ("urban_rebar_ruin", "urban_bridge_approach"),
    ("urban_bridge_approach", "bridge_south_mouth"),
    ("bridge_south_mouth", "bridge_mid_deck"),
    ("bridge_mid_deck", "bridge_north_mouth"),
    ("bridge_north_mouth", "west_fortress_gate"),
    ("west_fortress_gate", "north_truss_east_mouth"),
    ("north_truss_east_mouth", "north_truss_west_mouth"),
    ("north_truss_west_mouth", "urban_spire_plaza"),
    ("urban_spire_plaza", "urban_artdeco_plaza"),
    ("west_fortress_gate", "fortress_courtyard_w"),
    ("fortress_courtyard_w", "armored_core_portal"),
    ("fortress_courtyard_w", "fortress_courtyard_c"),
    ("fortress_courtyard_c", "fortress_right_deck"),
    ("fortress_right_deck", "helipad_deck_entry"),
    ("fortress_right_deck", "turbine_ridge_walk"),
    ("lower_road_south", "lower_checkpoint_gate"),
    ("lower_checkpoint_gate", "lower_road_tunnel"),
    ("lower_road_tunnel", "fortress_courtyard_c"),
)


def walk_graph_is_connected(start: str = "lower_road_south") -> tuple[bool, int, list[str]]:
    adj: dict[str, list[str]] = {k: [] for k in WALK_NODES}
    for a, b in WALK_EDGES:
        adj[a].append(b)
        adj[b].append(a)
    seen = {start}
    q = deque([start])
    while q:
        cur = q.popleft()
        for nb in adj[cur]:
            if nb not in seen:
                seen.add(nb)
                q.append(nb)
    unreachable = sorted(set(WALK_NODES) - seen)
    return (len(unreachable) == 0, len(WALK_NODES), unreachable)
