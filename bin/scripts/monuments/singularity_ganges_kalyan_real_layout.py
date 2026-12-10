r"""Mô-đun bố cục toán học & đồ thị đi bộ (`walk_graph`) thuần Python/NumPy (0 phụ thuộc `bpy`)
cho BẢN THẬT Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan`).

Khớp thông số giải từ `camfit.py` (`RMS = 16,20 px` trên ảnh gốc `1376 × 768`):
- Khay sa bàn chữ nhật song song trục `(X, Y)`: `W = 18,00 m` (`[-9,00; +9,00]`), `D = 14,20 m` (`[-7,10; +7,10]`).
- Mặt nước sông Hằng: `z = 0,00 m`; đáy bệ đặc: `z = -0,85 m`; bến đất & thềm đá neo thuyền: `z = +0,24 m`;
  mặt sân lát phiến đá sa thạch: `z = +1,80 m`; nền hai gian nhà xưởng: `z = +1,98 m`.
"""
from __future__ import annotations

from collections import deque
import math

# Hằng số khung khay sa bàn (m)
HX = 9.00
HY = 7.10
ENVELOPE_HALF_XY = 13.50  # Bao gồm tán me cổ thụ vươn rộng tự nhiên ra rìa khay như Concept

Z_BOT = -0.85
Z_RIVERBED = -0.34
Z_WATER = 0.00
Z_LANDING = 0.24
Z_COURT = 1.80
Z_SHED = 1.98

# Tọa độ phân vùng địa hình bến nước & tường chắn sân (khớp camfit)
X_PIER_LEFT = -3.75      # Mép phải của trụ kè đá cổ bên trái bến nước
X_RIVER_RIGHT = 8.45     # Mép phải dải nước sông Hằng (có gờ kè đá 0,55 m khóa góc phải)
Y_RIVER_BACK = -4.85     # Mép bờ nước vào thềm bến đất rải sỏi
Y_RETAINING = -2.72      # Mép tường chắn sân đá giữa 2 cầu thang
X_SHOULDER_RIGHT = 7.35  # Mép phải cầu thang phải (chừa bờ vai đất 1,65 m tới x = +9,00)

# Hai cầu thang bậc đá dẫn liền mạch từ bến lên sân
STAIR_LEFT_X0 = -3.72
STAIR_LEFT_X1 = -2.18
STAIR_LEFT_N = 8

STAIR_RIGHT_X0 = 5.15
STAIR_RIGHT_X1 = 7.32
STAIR_RIGHT_N = 6

# Bể đá chữ nhật đựng nước tôi thép (2 tầng giật cấp đầm chắc, thành bể nhô +0,32 m trên sân đúng Concept)
TROUGH_CENTER_XY = (3.22, -3.52)
TROUGH_SIZE_XY = (2.74, 1.40)
TROUGH_Z_TOP = Z_COURT + 0.32

# Thuyền gỗ nan hai đầu nhọn neo sát bến (dài 5,26 m khớp OVL_r2, 0 va chạm bờ/bậc)
BOAT_POS = (-0.25, -5.92, Z_WATER + 0.04)
BOAT_YAW_DEG = -10.5

# Ngôi nhà chữ L nối liền 1 khối (cánh Tây kéo suốt từ y = -5,58 lên sát vách hậu y = +6,58; góc Tây-Bắc là ổ rơm ngủ)
SHED_L_X0, SHED_L_X1 = -8.48, -4.05
SHED_L_Y0, SHED_L_Y1 = -5.58, 6.58

SHED_R_X0, SHED_R_X1 = 1.05, 8.48
SHED_R_Y0, SHED_R_Y1 = 2.75, 6.58

STRAW_BED_POS = (-6.55, 4.95, Z_SHED)

Z_EAVE = 5.42            # Khớp đường mái chuẩn & lộ kèo tre dưới các mảng mái tranh đắp bùn xơ xác
Z_RIDGE = 6.82

# Hạt nhân trung tâm trên sân đá: Cây Me Cổ Thụ, Gốc Đe Sắt Rèn & Lò Nung Bùn Đất (cửa lò quay sang trái hướng về phía đe!)
HERO_AZ_DEG = -53.0      # Hướng camera hero (+X, -Y)
HERO_FACING_RZ = math.radians(90.0 + HERO_AZ_DEG)  # +37,0° quay mặt trước (-Y cục bộ) nhìn thẳng camera hero

TREE_POS = (-1.52, 2.18, Z_COURT)
ANVIL_POS = (0.24, -0.96, Z_COURT)
FURNACE_POS = (5.05, 0.16, Z_COURT)
FURNACE_MOUTH_DEG = 180.0   # Hướng 180° (-X vuông góc trục nhìn 270°->90°), quay ngang thẳng về phía Cây Me & Gốc Đe!
FURNACE_HEARTH_R = 2.08
FURNACE_DOME_R = 1.38
FURNACE_DOME_H = 2.68


def left_stair_steps() -> list[dict]:
    """8 bậc đá sa thạch dẫn liền một mạch từ bến đất (z=0.24) lên sân đá (z=1.80)."""
    steps = []
    y_bot = Y_RIVER_BACK + 0.22
    y_top = Y_RETAINING
    for i in range(STAIR_LEFT_N):
        u0 = i / STAIR_LEFT_N
        u1 = (i + 1) / STAIR_LEFT_N
        yc = 0.5 * ((y_bot + (y_top - y_bot) * u0) + (y_bot + (y_top - y_bot) * u1))
        zt = Z_LANDING + (Z_COURT - Z_LANDING) * u1
        steps.append({
            "idx": i,
            "cx": 0.5 * (STAIR_LEFT_X0 + STAIR_LEFT_X1),
            "cy": yc,
            "w": STAIR_LEFT_X1 - STAIR_LEFT_X0,
            "d": (y_top - y_bot) / STAIR_LEFT_N + 0.08,
            "z_top": zt,
            "z_bot": Z_LANDING - 0.12,
        })
    return steps


def right_stair_steps() -> list[dict]:
    """6 bậc đá bản rộng cạnh Bể Đá Tôi Thép dẫn liền mạch từ thềm neo thuyền (z=0.28) lên sân đá (z=1.80)."""
    steps = []
    z_start = Z_LANDING + 0.04
    y_bot = Y_RIVER_BACK + 0.34
    y_top = Y_RETAINING
    for i in range(STAIR_RIGHT_N):
        u0 = i / STAIR_RIGHT_N
        u1 = (i + 1) / STAIR_RIGHT_N
        yc = 0.5 * ((y_bot + (y_top - y_bot) * u0) + (y_bot + (y_top - y_bot) * u1))
        zt = z_start + (Z_COURT - z_start) * u1
        steps.append({
            "idx": i,
            "cx": 0.5 * (STAIR_RIGHT_X0 + STAIR_RIGHT_X1),
            "cy": yc,
            "w": STAIR_RIGHT_X1 - STAIR_RIGHT_X0,
            "d": (y_top - y_bot) / STAIR_RIGHT_N + 0.09,
            "z_top": zt,
            "z_bot": Z_LANDING - 0.12,
        })
    return steps


WALK_NODES: dict[str, tuple[float, float, float]] = {
    "boat_mooring":     (1.65, -5.05, Z_LANDING),
    "landing_left":     (-2.95, -4.55, Z_LANDING),
    "landing_mid":      (-0.35, -4.35, Z_LANDING),
    "landing_right":    (6.20, -4.45, Z_LANDING + 0.04),
    "stair_left_mid":   (-2.95, -3.65, 0.5 * (Z_LANDING + Z_COURT)),
    "stair_right_mid":  (6.20, -3.55, 0.5 * (Z_LANDING + Z_COURT)),
    "court_stair_L":    (-2.95, -2.15, Z_COURT),
    "court_trough":     (3.42, -2.05, Z_COURT),
    "court_stair_R":    (6.20, -2.05, Z_COURT),
    "court_anvil":      (-1.15, -1.45, Z_COURT),
    "court_center":     (1.85, 0.55, Z_COURT),
    "court_furnace":    (2.75, -1.15, Z_COURT),
    "court_east":       (7.45, 0.95, Z_COURT),
    "shed_left_front":  (-5.45, -3.65, Z_SHED),
    "shed_left_mid":    (-5.45, -0.85, Z_SHED),
    "shed_left_inner":  (-5.45, 2.05, Z_SHED),
    "straw_bed_corner": (-5.35, 4.65, Z_SHED),
    "shed_rear_hall":   (-1.55, 5.35, Z_SHED),
    "shed_right_west":  (1.65, 3.85, Z_SHED),
    "shed_right_mid":   (4.45, 3.85, Z_SHED),
    "shed_right_east":  (6.95, 3.85, Z_SHED),
}

WALK_EDGES: tuple[tuple[str, str], ...] = (
    ("boat_mooring", "landing_mid"),
    ("boat_mooring", "landing_right"),
    ("landing_left", "landing_mid"),
    ("landing_left", "stair_left_mid"),
    ("stair_left_mid", "court_stair_L"),
    ("landing_right", "stair_right_mid"),
    ("stair_right_mid", "court_stair_R"),
    ("court_stair_L", "court_anvil"),
    ("court_anvil", "court_trough"),
    ("court_trough", "court_stair_R"),
    ("court_anvil", "court_center"),
    ("court_center", "court_furnace"),
    ("court_furnace", "court_trough"),
    ("court_stair_L", "shed_left_front"),
    ("court_anvil", "shed_left_mid"),
    ("shed_left_front", "shed_left_mid"),
    ("shed_left_mid", "shed_left_inner"),
    ("shed_left_inner", "straw_bed_corner"),
    ("straw_bed_corner", "shed_rear_hall"),
    ("shed_rear_hall", "shed_right_west"),
    ("court_center", "shed_right_west"),
    ("shed_right_west", "shed_right_mid"),
    ("shed_right_mid", "shed_right_east"),
    ("court_stair_R", "court_east"),
    ("court_east", "shed_right_east"),
)


def validate_walk_graph() -> dict:
    adj: dict[str, list[str]] = {k: [] for k in WALK_NODES}
    bad_edges = []
    for a, b in WALK_EDGES:
        adj[a].append(b)
        adj[b].append(a)
        pa, pb = WALK_NODES[a], WALK_NODES[b]
        d_xy = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        dz = abs(pb[2] - pa[2])
        if d_xy < 1e-4 or d_xy > 5.8 or dz / max(d_xy, 0.2) > 0.92:
            bad_edges.append({"edge": f"{a}<->{b}", "d_xy": round(d_xy, 3), "dz": round(dz, 3)})

    start = "boat_mooring"
    visited = {start}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in visited:
                visited.add(v)
                q.append(v)

    unreachable = sorted(set(WALK_NODES.keys()) - visited)
    return {
        "node_count": len(WALK_NODES),
        "edge_count": len(WALK_EDGES),
        "connected": len(unreachable) == 0 and len(bad_edges) == 0,
        "unreachable": unreachable,
        "bad_edges": bad_edges,
    }
