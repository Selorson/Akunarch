r"""
Bố cục mặt bằng, cao độ, cột đỡ, sống mái, tuyến đường đá uốn vòng quanh tháp, bờ sông xói mòn tự nhiên
và đồ thị đi bộ (`walk_graph`) cho Bản Thật A3 (`v2`):
Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda (`behadona-nilanda`).

Thuần Python + `numpy` (không phụ thuộc `bpy`) để chạy kiểm thử hình học & liên thông tức thì.
"""

from __future__ import annotations

import math
from collections import deque
import numpy as np

# ---------------- Khay Sa Bàn & Cao Độ Chuẩn (mét) ----------------
HALF = 22.5
X0, X1 = -HALF, +HALF
Y0, Y1 = -HALF, +HALF

Z_BOT = -1.85
Z_BED = -0.75
Z_WATER = 0.55

# Cao độ các thềm kiến trúc & đường dạo (đúc đặc từ Z_BOT)
Z_DOCK = 0.95          # Mặt sàn 2 bến gỗ nhô ra mặt sông (Bến Nam số 1 & Bến Đông)
Z_PAV = 1.35           # Nền đá Đình Thủy Tạ bờ Nam
Z_SOUTH_PROM = 1.95    # Đường đá dạo bờ Nam dẫn lên Cầu Vòm
Z_T1 = 2.15            # Bệ đá cổ rêu phong cấp 1 Bảo Lầu + Chiếu Nghỉ Bến Đò
Z_NORTH_PROM = 2.65    # Tuyến đường đá cổ uốn vòng quanh Bảo Lầu (số 2, cùng cốt 2,65 m)
Z_T2 = 4.72            # Bệ đá cổ rêu phong cấp 2 Bảo Lầu (sàn Tầng 1 + 4 Hiên/Dực Lầu)

BALUSTRADE_H = 0.90

# ---------------- Tâm & Kích Thước Bảo Lầu Vọng Giang ----------------
X_PAG, Y_PAG = 2.25, 6.45

# Cao độ các tầng Bảo Lầu (khóa sát gầm hành lang Lầu 2/3 lên đỉnh mái dưới — 0 cm lộ cổ hộp trơn)
Z_L1_EAVE = 8.40
Z_L1_RIDGE = 11.20
Z_BAL2 = 11.28         # Sàn hành lang Lầu 2 gối sát trên hệ đấu củng mái Tầng 1
Z_L2_EAVE = 14.35
Z_L2_RIDGE = 16.05
Z_BAL3 = 16.12         # Sàn hành lang Lầu 3 gối sát trên mái Lầu 2
Z_L3_EAVE = 18.65
Z_L3_RIDGE = 20.65
Z_SPIRE = 22.38        # Đỉnh chóp đồng Tướng Luân

# Bán kính tâm hàng cột góc của 3 tầng thân chính (vuông tuyệt đối col_hx == col_hy => góc 45,000°)
L1_COL_H = 3.20        # Cột góc Tầng 1 tại (X_PAG ± 3.20, Y_PAG ± 3.20)
L2_COL_H = 2.35        # Cột góc Lầu 2 tại (X_PAG ± 2.35, Y_PAG ± 2.35), hành lang 2.96 m
L3_COL_H = 1.75        # Cột góc Lầu 3 tại (X_PAG ± 1.75, Y_PAG ± 1.75), hành lang 2.30 m

L2_BAL_H = 2.96
L3_BAL_H = 2.30

# 4 Hiên / Dực Lầu chữ thập Tầng 1 (khóa đối xứng & sống mái trùng cột 0,000°)
PORCH_COL_HALF_W = 1.65    # Nửa rộng hàng cột Tiền/Hậu Hiên & Tả/Hữu Dực Lầu
FRONT_PORCH_COL_Y = Y_PAG - 5.05   # y = +1.40
REAR_PORCH_COL_Y = Y_PAG + 5.05    # y = +11.50
LEFT_WING_COL_X = X_PAG - 5.95     # x = -3.70
RIGHT_WING_COL_X = X_PAG + 5.95    # x = +8.20

# ---------------- Đình Thủy Tạ & Bến Đậu Thuyền Gỗ Nhô Ra Sông (Số 1) ----------------
X_PAV, Y_PAV = 12.65, -15.65
PAV_COL_HX, PAV_COL_HY = 1.60, 1.30   # 4 cột Đình Thủy Tạ; xr_ridge = 1.60 - 1.30 = 0.30 m khóa sống góc 45,000°

# Bến gỗ Nam (Số 1): nhô hẳn 3,25 m từ bờ sông (ys ≈ -14,20) ra giữa mặt nước ngọc bích (-13,18 .. -9,95)
# ngay trước/cạnh Đình Thủy Tạ để khách bước ra đứng đón thuyền như ảnh gốc!
SOUTH_DOCK_BOX = (13.25, 16.55, -13.18, -9.95)    # (x0, x1, y0, y1) tại Z_DOCK = 0.95
EAST_DOCK_BOX = (13.35, 15.95, -3.55, -0.95)      # (x0, x1, y0, y1) tại Z_DOCK = 0.95

# ---------------- Cầu Vòm Đá Cổ Qua Sông ----------------
X_BRIDGE = -6.20
BRIDGE_W = 3.10
BRIDGE_Y0 = -13.20     # Đầu cầu Nam (ăn khớp Z_SOUTH_PROM = 1.95)
BRIDGE_Y1 = -2.20      # Đầu cầu Bắc (ăn khớp Z_NORTH_PROM = 2.65)
BRIDGE_ARCH_Y0 = -11.40
BRIDGE_ARCH_Y1 = -4.00
BRIDGE_CROWN_Z = 4.48

# ---------------- Thuyền Đầu Rồng Giữa Dòng Sông Ngọc ----------------
BOAT_POS = (4.25, -8.45, Z_WATER)
BOAT_LEN = 9.00
BOAT_YAW_DEG = 5.0     # Xuôi nhẹ theo dòng sông hướng +X, thoáng rộng >= 1,25 m tới mọi bậc thang & bến gỗ


# ---------------- Tuyến Đường Lát Đá Cổ Uốn Vòng Quanh Tòa Tháp (Số 2) ----------------
def sample_catmull_rom_2d(ctrl: list[tuple[float, float]], subdiv: int = 6) -> list[tuple[float, float]]:
    """Nội suy đường cong Catmull-Rom centripetal mượt mà không gãy góc vuông."""
    pts = [np.array(p, dtype=float) for p in ctrl]
    n = len(pts)
    out: list[tuple[float, float]] = []
    for i in range(n - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(n - 1, i + 2)]
        for k in range(subdiv):
            t = k / float(subdiv)
            t2 = t * t
            t3 = t2 * t
            q = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append((round(float(q[0]), 4), round(float(q[1]), 4)))
    out.append((round(float(pts[-1][0]), 4), round(float(pts[-1][1]), 4)))
    return out


# Đường điều khiển vòng cung quanh tòa tháp: từ đầu Bắc Cầu Vòm (-6.20, -2.18) -> lượn qua Tây Bắc ->
# ôm vòng trọn sau lưng Hậu Thành (+Y) -> vòng sang Đông -> dẫn thẳng tới đỉnh thang Bến Đông (14.65, +1.68)
PAGODA_LOOP_CTRL = [
    (-6.20, -2.18),
    (-6.35, -0.45),
    (-7.55, +2.35),
    (-8.55, +6.45),
    (-8.05, +10.25),
    (-5.75, +13.30),
    (-1.90, +14.95),
    (+2.25, +15.40),
    (+6.55, +14.90),
    (+10.35, +13.20),
    (+12.75, +10.15),
    (+13.30, +6.45),
    (+14.25, +3.65),
    (+14.65, +1.68),
]
PAGODA_LOOP_WAYPOINTS = sample_catmull_rom_2d(PAGODA_LOOP_CTRL, subdiv=5)

SOUTH_PATH_CTRL = [
    (-6.20, -13.22),
    (-6.85, -14.45),
    (-6.45, -15.70),
    (-4.55, -16.50),
    (-1.45, -16.55),
    (+2.10, -16.10),
    (+5.65, -15.65),
    (+8.85, -15.65),
]
SOUTH_PATH_WAYPOINTS = sample_catmull_rom_2d(SOUTH_PATH_CTRL, subdiv=4)


def min_dist_to_polyline(x: float, y: float, pts: list[tuple[float, float]]) -> float:
    best = 1e9
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        if l2 < 1e-12:
            d = math.hypot(x - ax, y - ay)
        else:
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / l2))
            d = math.hypot(x - (ax + t * dx), y - (ay + t * dy))
        if d < best:
            best = d
    return best


def polyline_length_and_max_turn_deg(pts: list[tuple[float, float]]) -> tuple[float, float]:
    total = 0.0
    max_turn = 0.0
    segs = []
    for i in range(len(pts) - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        L = math.hypot(dx, dy)
        if L > 1e-6:
            total += L
            segs.append((dx / L, dy / L))
    for i in range(len(segs) - 1):
        dot = max(-1.0, min(1.0, segs[i][0] * segs[i + 1][0] + segs[i][1] * segs[i + 1][1]))
        ang = math.degrees(math.acos(dot))
        if ang > max_turn:
            max_turn = ang
    return round(total, 3), round(max_turn, 3)


# ---------------- Đa Giác Trực Giao T2 ⊂ T1 (Đúc Đặc Kín 360° Từ Z_BOT) ----------------
def cruciform_poly(cx: float, cy: float, core_hx: float, core_hy: float,
                   arm_w_half: float, ext_neg_y: float, ext_pos_y: float,
                   ext_neg_x: float, ext_pos_x: float) -> list[tuple[float, float]]:
    """Đa giác chữ thập 12 đỉnh ngược chiều kim đồng hồ, mọi cạnh song song 0,0° với X hoặc Y."""
    xL, xR = cx - core_hx, cx + core_hx
    yF, yB = cy - core_hy, cy + core_hy
    ax0, ax1 = cx - arm_w_half, cx + arm_w_half
    ay0, ay1 = cy - arm_w_half, cy + arm_w_half
    return [
        (ax0, yF - ext_neg_y),
        (ax1, yF - ext_neg_y),
        (ax1, yF),
        (xR, yF),
        (xR, ay0),
        (xR + ext_pos_x, ay0),
        (xR + ext_pos_x, ay1),
        (xR, ay1),
        (xR, yB),
        (ax1, yB),
        (ax1, yB + ext_pos_y),
        (ax0, yB + ext_pos_y),
        (ax0, yB),
        (xL, yB),
        (xL, ay1),
        (xL - ext_neg_x, ay1),
        (xL - ext_neg_x, ay0),
        (xL, ay0),
        (xL, yF),
        (ax0, yF),
    ]


# Bệ cấp 2 (Z_T2 = 4,72 m): lõi 9,0×9,0 m + Tiền/Hậu Hiên & Tả/Hữu Dực Lầu
T2_POLY = cruciform_poly(
    X_PAG, Y_PAG,
    core_hx=4.50, core_hy=4.50,
    arm_w_half=2.65,
    ext_neg_y=1.10,   # y_front = 6.45 - 4.50 - 1.10 = +0.85
    ext_pos_y=1.10,   # y_rear  = 6.45 + 4.50 + 1.10 = +12.05
    ext_neg_x=2.10,   # x_left  = 2.25 - 4.50 - 2.10 = -4.35
    ext_pos_x=2.10,   # x_right = 2.25 + 4.50 + 2.10 = +8.85
)

# Bệ cấp 1 (Z_T1 = 2,15 m): bao trùm T2 với bậc giật >= 0,55 m bốn phía + Chiếu Nghỉ Bến Đò phía trước (-Y)
T1_POLY = [
    (-1.65, -3.80),   # Góc trước-trái Chiếu Nghỉ Bến Đò (ban công ngắm cầu vòm)
    (5.45, -3.80),    # Góc trước-phải Chiếu Nghỉ Bến Đò (bao trọn tay Tiền Hiên x=4.90 với lề +0.55 m)
    (5.45, 1.40),
    (7.30, 1.40),
    (7.30, 3.20),
    (9.40, 3.20),
    (9.40, 9.70),
    (7.30, 9.70),
    (7.30, 11.50),
    (5.50, 11.50),
    (5.50, 12.60),
    (-1.00, 12.60),
    (-1.00, 11.50),
    (-2.80, 11.50),
    (-2.80, 9.70),
    (-4.90, 9.70),
    (-4.90, 3.20),
    (-2.80, 3.20),
    (-2.80, 1.40),
    (-1.65, 1.40),
]


def point_in_poly(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-15) + x1):
            inside = not inside
    return inside


# ---------------- 8 Cầu Thang Trực Giao Liền Mạch (0 Thang Phụ Đâm Ngang) ----------------
STAIRS = {
    "main_upper": dict(
        axis="Y", x=2.25, w=2.60,
        y0=0.84, z0=Z_T2, y1=-2.86, z1=Z_T1, steps=14,
        from_node="pagoda_plinth_t2", to_node="water_landing_t1",
    ),
    "water_front": dict(
        axis="Y", x=2.25, w=2.45,
        y0=-3.81, z0=Z_T1, y1=-6.15, z1=Z_WATER, steps=9,
        from_node="water_landing_t1", to_node="river_boarding_front",
    ),
    "water_cove": dict(
        axis="X", y=-2.35, w=2.20,
        x0=5.46, z0=Z_T1, x1=7.80, z1=Z_WATER, steps=9,
        from_node="water_landing_t1", to_node="river_boarding_cove",
    ),
    "west_plinth": dict(
        axis="X", y=6.45, w=2.20,
        x0=-7.30, z0=Z_NORTH_PROM, x1=-4.36, z1=Z_T2, steps=11,
        from_node="north_promenade", to_node="pagoda_plinth_t2",
    ),
    "east_plinth": dict(
        axis="X", y=6.45, w=2.20,
        x0=8.86, z0=Z_T2, x1=11.80, z1=Z_NORTH_PROM, steps=11,
        from_node="pagoda_plinth_t2", to_node="east_promenade",
    ),
    "east_dock": dict(
        axis="Y", x=14.65, w=2.20,
        y0=1.65, z0=Z_NORTH_PROM, y1=-0.94, z1=Z_DOCK, steps=9,
        from_node="east_promenade", to_node="east_wooden_dock",
    ),
    "south_garden": dict(
        axis="X", y=-15.65, w=2.20,
        x0=8.85, z0=Z_SOUTH_PROM, x1=10.25, z1=Z_PAV, steps=4,
        from_node="south_promenade", to_node="ferry_pavilion",
    ),
    "south_dock": dict(
        axis="Y", x=14.65, w=1.95,
        y0=-14.12, z0=Z_PAV, y1=-13.19, z1=Z_DOCK, steps=3,
        from_node="ferry_pavilion", to_node="south_wooden_dock",
    ),
}

# Các tuyến đường bộ liên kết trên mặt phẳng cùng cốt
WALK_LINKS = [
    ("south_promenade", "stone_arch_bridge"),
    ("stone_arch_bridge", "north_promenade"),
    ("north_promenade", "rear_bastion_walk"),
    ("rear_bastion_walk", "east_promenade"),
]


def build_walk_graph() -> dict[str, set[str]]:
    g: dict[str, set[str]] = {}
    for a, b in WALK_LINKS:
        g.setdefault(a, set()).add(b)
        g.setdefault(b, set()).add(a)
    for st in STAIRS.values():
        a, b = st["from_node"], st["to_node"]
        g.setdefault(a, set()).add(b)
        g.setdefault(b, set()).add(a)
    return g


def walk_graph_is_connected() -> tuple[bool, int, list[str]]:
    g = build_walk_graph()
    nodes = sorted(g.keys())
    if not nodes:
        return False, 0, []
    seen = {nodes[0]}
    q = deque([nodes[0]])
    while q:
        u = q.popleft()
        for v in g[u]:
            if v not in seen:
                seen.add(v)
                q.append(v)
    return len(seen) == len(nodes), len(nodes), sorted(set(nodes) - seen)


# ---------------- Biên Dòng Sông Behadona Bị Nước Xói Mòn Tự Nhiên Cả 2 Bên Bờ (Số 3) ----------------
def _bank_erosion_wave(x: float, phase: float) -> float:
    return (
        0.42 * math.sin(x * 0.58 + phase)
        + 0.24 * math.sin(x * 1.37 - phase * 0.7)
        + 0.12 * math.cos(x * 2.65 + phase * 1.3)
    )


def river_banks(x: float) -> tuple[float, float]:
    """Trả về (y_south, y_north) của hai bờ sông xói mòn tự nhiên tại x ∈ [-22.5, +22.5].
    Giữ êm tại mố Cầu Vòm, chân Bệ Bảo Lầu và 2 Bến Gỗ; phần còn lại uốn hốc đá xói mòn tự nhiên.
    """
    ks = [
        (-22.5, -15.35),
        (-16.0, -13.55),
        (-8.4, -11.55),
        (-4.2, -11.55),
        (1.5, -13.15),
        (8.8, -14.18),
        (15.8, -14.18),   # Nền bờ đá dưới Đình Thủy Tạ; từ đây Bến Gỗ Nam (SOUTH_DOCK_BOX) vươn thẳng 4,2 m ra sông tới y=-9,95!
        (18.6, -15.35),
        (22.5, -13.85),
    ]
    kn = [
        (-22.5, -3.75),
        (-15.5, -3.45),
        (-8.4, -3.90),
        (-4.2, -3.95),
        (-1.8, -3.92),
        (5.32, -3.92),
        (5.38, +1.28),
        (8.6, +1.22),
        (11.4, +0.15),
        (13.2, -0.98),
        (16.1, -0.98),
        (19.5, -2.55),
        (22.5, -4.30),
    ]
    ys = float(np.interp(x, [p[0] for p in ks], [p[1] for p in ks]))
    yn = float(np.interp(x, [p[0] for p in kn], [p[1] for p in kn]))

    # Trọng số xói mòn tự nhiên bờ Nam (tắt ở mố cầu Nam [-8.4, -4.2] và thềm Đình Thủy Tạ [10.0, 16.4])
    ws_bridge = min(1.0, max(0.0, abs(x - (-6.3)) - 2.0) / 1.6)
    ws_pav = min(1.0, max(0.0, abs(x - 13.2) - 3.2) / 1.5)
    ws_edge = min(1.0, (22.5 - abs(x)) / 1.2)
    ys += (ws_bridge * ws_pav * ws_edge) * _bank_erosion_wave(x, 0.8)

    # Trọng số xói mòn tự nhiên bờ Bắc–Đông (tắt ở mố cầu Bắc + bệ T1 [-8.4, +8.4] và Bến Đông [13.0, 16.3])
    if x < -8.2:
        wn = min(1.0, (-8.2 - x) / 1.5) * ws_edge
    elif 8.4 < x < 13.0:
        wn = math.sin(math.pi * (x - 8.4) / (13.0 - 8.4)) * 0.65
    elif x > 16.2:
        wn = min(1.0, (x - 16.2) / 1.4) * ws_edge
    else:
        wn = 0.0
    yn += wn * _bank_erosion_wave(x, 2.4)

    return ys, yn


# ---------------- 9 Đèn Đá Lục Giác Cổ (Đặt Dọc Bệ Phẳng & Vòng Đường Đá Quanh Tháp) ----------------
STONE_LANTERNS = [
    # (name, x, y, z_base, height_m, rz_deg)
    ("L01_bridge_S_west", -9.15, -13.25, Z_SOUTH_PROM, 2.25, 0.0),
    ("L02_bridge_S_east", -4.20, -12.60, Z_SOUTH_PROM, 2.35, 0.0),
    ("L03_bridge_N_lower", -8.35, -1.35, Z_NORTH_PROM, 2.30, 0.0),
    ("L04_bridge_N_upper", -9.45, +2.85, Z_NORTH_PROM, 2.25, 0.0),
    ("L05_rear_prom_N", +2.25, +17.05, Z_NORTH_PROM, 2.25, 0.0),
    ("L06_plinth_front_R", +4.72, -1.55, Z_T1, 2.15, 0.0),
    ("L07_pavilion_west", +10.75, -16.85, Z_PAV, 2.15, 0.0),
    ("L08_east_dock_W", +12.45, +1.25, Z_NORTH_PROM, 2.20, 0.0),
    ("L09_east_dock_E", +16.75, +1.25, Z_NORTH_PROM, 2.20, 0.0),
]

# ---------------- 18 Cây Phong Thu Nilanda (Lộ Trọn Gốc & Né Sạch Đường Đá Uốn Vòng Quanh Tháp) ----------------
# (name, variant, x, y, z_ground, height_m, rz_deg)
MAPLE_TREES = [
    # Cụm 1: Rừng Phong Đỉnh Đồi Đá Tây Bắc (4 cây lùi trên sườn đồi sau bờ đá xói mòn)
    ("M01_NW_cliff_1", "autumn", -18.80, +3.40, 4.90, 8.20, 18.0),
    ("M02_NW_cliff_2", "crimson", -14.60, +8.20, 5.70, 9.40, -35.0),
    ("M03_NW_cliff_3", "crimson", -11.80, +13.60, 5.90, 9.00, 52.0),
    ("M04_NW_cliff_4", "autumn", -17.40, +14.20, 6.30, 8.90, 110.0),
    # Cụm 2: Rừng Phong Hậu Sơn Sau Tuyến Đường Vòng Quanh Tháp (4 cây bao cảnh mặt sau 360°)
    ("M05_rear_1", "crimson", -5.20, +18.80, 5.80, 9.00, -75.0),
    ("M06_rear_2", "autumn", +1.40, +19.40, 6.10, 9.30, 15.0),
    ("M07_rear_3", "crimson", +8.20, +18.90, 5.90, 9.10, 95.0),
    ("M08_rear_4", "crimson", +14.60, +16.80, 5.60, 8.80, -140.0),
    # Cụm 3: Rừng Phong Sườn Đông Ngoài Đường Vòng (3 cây bên phải Bảo Lầu & Bờ Đông)
    ("M09_east_1", "crimson", +17.80, +10.20, 5.20, 8.60, 42.0),
    ("M10_east_2", "autumn", +18.90, +4.60, 4.60, 8.00, -28.0),
    ("M11_east_3", "crimson", +19.40, -0.40, 3.80, 7.30, 132.0),
    # Cụm 4: Rừng Phong Rìa Ngoài Bờ Nam (7 cây đỏ - cam ôm sát biên Nam/Tây Nam, cao độ đồng bộ sườn đồi để mép cắt phẳng đẹp)
    ("M12_south_W1", "crimson", -20.40, -17.20, 2.95, 7.10, 25.0),
    ("M13_south_W2", "autumn", -18.20, -20.30, 3.25, 7.00, -64.0),
    ("M14_south_W3", "crimson", -14.20, -21.15, 3.25, 5.30, 88.0),
    ("M15_south_M1", "autumn", -9.40, -21.30, 3.20, 4.65, -115.0),
    ("M16_south_M2", "crimson", -3.80, -21.30, 3.15, 4.60, 12.0),
    ("M17_south_E1", "autumn", +1.80, -21.15, 3.15, 4.85, -48.0),
    ("M18_south_E2", "crimson", +6.80, -20.75, 3.10, 5.10, 74.0),
]
