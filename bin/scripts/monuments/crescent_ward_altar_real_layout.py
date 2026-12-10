r"""
Bố cục mặt bằng, cao độ, đa giác thềm đồng tâm `T3 ⊂ T2 ⊂ T1`, vành hành lang khuyết mở 2 bên,
2 mũi vách đá vòng cung lưỡi liềm, 4 thác nước từ khe đá, 2 cầu vòm đá, 4 cầu thang hướng tâm + thang bến,
thuyền mui gỗ đầu bằng, đá ngầm rêu và đồ thị đi bộ (`walk_graph`) cho Bản Thật A4 (`r2`):
Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới (`crescent-ward-altar`).

Thuần Python + `numpy` (không phụ thuộc `bpy`) để chạy kiểm thử hình học & liên thông tức thì.
"""
from __future__ import annotations

import math
from collections import deque
import numpy as np

# ---------------- Hằng Số Góc & Hệ Trục ----------------
C45 = math.sqrt(0.5)

# Tâm Đài Phong Ấn đồng tâm tuyệt đối tại (0, 0)
ALTAR_CENTER = (0.0, 0.0)

# Tâm hình học của vòng cung Vịnh Bán Nguyệt (giải từ camfit.py, RMS = 5,22 px)
BAY_CX, BAY_CY = -1.66, +1.80
R_WATER_CUT = 20.50       # Bán kính mặt cắt kính nước vòng cung tròn mượt tuyệt đối (từ tâm vịnh)
R_SEABED_OUT = 22.55      # Bán kính ngoài đĩa đáy trầm tích & gờ bãi cát tiền cảnh
R_TRAY_LIMIT = 24.20      # Giới hạn bán kính bao toàn sa bàn

# ---------------- Cao Độ Chuẩn (mét, Blender Z-up) ----------------
Z_BOT = -2.20             # Đáy phẳng kín toàn sa bàn (non_manifold_edges == 0)
Z_BED = -0.95             # Đáy cát dưới lòng vịnh
Z_SHOAL = -0.68           # Đỉnh gờ bãi cát vàng viền trước mặt cắt kính nước
Z_WATER = +0.55           # Mặt nước vịnh ngọc bích & hào nước đồng tâm trong vành đai

Z_DOCK_STEP = +0.68       # Bậc đá chân Thang Bến Thuyền sát mặt nước
Z_RIGHT_LANDING = +3.18   # Sảnh đá khoét trên Vách Phải đón Cầu Vòm Bờ Phải (nâng vòm cầu nổi rõ như concept!)
Z_R1 = +2.95              # Mặt hành lang Vành Đai Đá Cổ Khuyết Mở (Ring 1)
Z_R1_STEP = +3.42         # Thềm đá rêu phụ mặt Nam của Ring 1
Z_T1 = +2.95              # Mặt thềm tròn cấp 1 (T1) & 3 đập đá hướng tâm qua hào nước
Z_T2 = +3.74              # Mặt thềm tròn cấp 2 (T2, đỡ 4 bệ Trụ/Sừng)
Z_OCT = +4.62             # Mặt thành Hồ Xoáy Bát Giác trung tâm (T3)
Z_STELE_PED = +4.78       # Mặt bệ đá cổ phía Đông Bắc đỡ Bia Đá Trăng Khuyết
Z_CAVE_FLOOR = +5.85      # Sàn Cổng Vòm Hang Đá Tối trên Vách Trái (hạ khít concept c2)

BALUSTRADE_H = 0.90       # Chiều cao thành lan can đá an toàn (0,85..0,95 m)

# ---------------- Bán Kính Đồng Tâm Đài Phong Ấn (từ (0, 0)) ----------------
# Mở rộng hào nước ngọc đồng tâm giữa T1 (8,85 m) và Ring 1 (10,75 m) rộng 1,90 m để hiện rõ làn nước xanh dưới 2 Sừng Đá!
A_OCT_IN = 3.18           # Apothem lòng trong Hồ Xoáy Bát Giác
A_OCT_OUT = 4.26          # Apothem viền ngoài Bát Giác T3
R_T2 = 7.05               # Bán kính cơ sở thềm tròn T2
R_T1 = 8.85               # Bán kính cơ sở thềm tròn T1 (hào nước ngọc r = 8.85 .. 10.75 m!)
R_R1_IN = 10.75           # Bán kính trong Vành Hành Lang Ring 1
R_R1_OUT = 12.95          # Bán kính ngoài Vành Hành Lang Ring 1

# Hai cung Vành Hành Lang Đá Cổ Ring 1 (khuyết mở 2 bên: Đông Bắc +22°..+72° và khe Thang Bến Tây Nam -144°..-126°)
RING1_ARCS_DEG = {
    "wnw": (72.0, 216.0),     # Cung Tây Bắc – Tây (+72° ngược chiều kim đồng hồ tới +216° = -144°)
    "se": (-126.0, 22.0),     # Cung Nam – Đông (-126° ngược chiều kim đồng hồ tới +22°, đầu cụt vuông sắc nét)
}

# Hai cung Mặt Cắt Nước Kính Vòng Cung Tròn Mượt (từ tâm vịnh)
FRONT_CUTAWAY_DEG = (-148.0, -67.0)
REAR_CUTAWAY_DEG = (21.5, 29.5)

# Hai cánh Vách Đá Lưỡi Liềm (góc cực từ tâm vịnh (BAY_CX, BAY_CY)):
# Vuốt nhọn cả hai đầu sừng đá lưỡi liềm (Cánh Chính vươn tới +29.5°, Cánh Phải vươn tới +21.5°)
CLIFF_MAIN_ARC_DEG = (29.5, 210.5)
CLIFF_RIGHT_ARC_DEG = (-67.0, 21.5)

# ---------------- Vị Trí 4 Sừng Đá Cong Hướng Tâm & Bia Đá Trăng Khuyết Trên T2 ----------------
# Cả 4 hướng chính (Bắc +90°, Nam -90°, Tây 180°, Đông 0°) đều là Sừng Đá Cong Khắc Cổ Tự uốn vào tâm Hồ Xoáy (0, 0)!
R_HORN_BASE = 5.68
R_HORN_TIP = 3.96
Z_HORN_TIP = 11.72
CURVED_HORNS = {
    "N": +90.0,
    "S": -90.0,
    "W": 180.0,
    "E":   0.0,
}

# Bia Đá Trăng Khuyết phía Đông Bắc (+45°), quay mặt chính diện (-Y local) về hướng Tây Nam (-135° => rz = -45.0°)
R_STELE = 6.78
STELE_POS = (round(R_STELE * C45, 4), round(R_STELE * C45, 4), Z_STELE_PED)
STELE_YAW_DEG = -45.0
STELE_HEIGHT = 10.52

# ---------------- 3 Cầu Thang Hướng Tâm + 1 Thang Bến Nước (đã xóa thang thừa phía sau Bia Đá tại +45°) ----------------
STAIRS = {
    "radial_sw": (-135.0, 4.34, Z_OCT,       8.25, Z_T1,        2.16, 10),
    "radial_nw": (+135.0, 4.34, Z_OCT,       8.25, Z_T1,        2.16, 10),
    "radial_se": (-45.0,  4.34, Z_OCT,       8.25, Z_T1,        2.16, 10),
    "dock_sw":   (-135.0, 10.80, Z_R1,      13.86, Z_DOCK_STEP, 2.18, 13),
}

# ---------------- Cầu Vòm Đá Nối Vành Hành Lang Vào Cổng Hang Đá Vách Trái (+135°) ----------------
# (Đã xóa mố cầu cụt ngoài Vành Ring 1 phía Đông Nam theo vòng khoanh đỏ của tác giả)
BRIDGES = {
    "cave_nw": {
        "theta_deg": +135.0,
        "r0": 12.88, "z0": Z_R1,
        "r1": 18.75, "z1": Z_CAVE_FLOOR,
        "z_arch_crown": 5.05,
        "width": 2.38,
    },
}

CAVE_PORTAL = {
    "theta_deg": +135.0,
    "r_mouth": 18.75,
    "r_back": 21.65,
    "z_floor": Z_CAVE_FLOOR,
    "clear_w": 2.50,
    "arch_h": 3.15,
}

# ---------------- 4 Dòng Thác Đổ Từ Khe Đá Vách Trái (thanh mảnh, có máng suối đá tự nhiên như c2!) ----------------
WATERFALLS = [
    ("wf_0", +168.0, 5.20, 0.88),
    ("wf_1", +156.5, 6.55, 0.66),
    ("wf_2", +145.5, 6.45, 0.96),
    ("wf_3", +128.5, 5.65, 0.80),
]

# ---------------- Thuyền Mui Gỗ Đầu Bằng Đậu Thoáng Trước Chân Thang Bến ----------------
BOAT_POS = (-11.25, -13.45, Z_WATER)
BOAT_LEN = 8.00
BOAT_WIDTH = 2.14
BOAT_YAW_DEG = -35.0

# ---------------- 11 Cụm Tảng Đá Ngầm Rêu Xanh Dưới Lòng Vịnh ----------------
SUBMERGED_REEF_ROCKS = [
    ("R00", -14.85, -7.40,  1.42, 0.95),
    ("R01", -14.95, -11.05, 1.22, 0.88),
    ("R02", -6.65,  -16.25, 1.55, 0.98),
    ("R03", -3.45,  -16.20, 1.90, 1.04),
    ("R04", -0.35,  -15.30, 1.40, 0.92),
    ("R05", +2.25,  -16.35, 1.45, 0.96),
    ("R06", +5.45,  -15.20, 1.92, 1.05),
    ("R07", +8.35,  -13.55, 1.45, 0.95),
    ("R08", +12.75, -10.55, 1.20, 0.88),
    ("R09", +15.25, +0.85,  1.25, 0.92),
    ("R10", -14.05, +6.95,  1.30, 0.92),
]

FRONT_RIM_OUTCROP = (
    round(BAY_CX + (R_WATER_CUT + 1.05) * math.cos(math.radians(-103.0)), 3),
    round(BAY_CY + (R_WATER_CUT + 1.05) * math.sin(math.radians(-103.0)), 3),
)

# ---------------- 14 Cây Thông Xanh Rừng Thoáng Tán Khớp 1:1 Bóng `OVL` (Rừng vách Trái + 1 cây cạnh Hang + 1 cây Bờ Phải) ----------------
PINE_SPECS = [
    ("P00", 207.0, -0.20, 3.9),
    ("P01", 201.5, +0.35, 4.5),
    ("P02", 196.0, -0.35, 4.3),
    ("P03", 190.5, +0.35, 4.9),
    ("P04", 185.0, -0.35, 4.6),
    ("P05", 179.5, +0.35, 5.1),
    ("P06", 174.0, -0.30, 4.7),
    ("P07", 168.5, +0.32, 5.2),
    ("P08", 162.5, -0.25, 4.9),
    ("P09", 157.0, +0.30, 5.3),
    ("P10", 151.5, -0.15, 4.8),
    ("P11", 146.5, +0.30, 4.4),
    ("P12", 123.5, -0.85, 4.6),   # Cây thông nép sát bên phải Cổng Hang Đá (c2)
    ("P13", -17.5, -1.85, 4.5),   # Cây thông đơn độc trên ghềnh thấp sát mép nước bờ trong Vách Phải (c4)!
]


def octagon_polygon(apothem: float) -> list[tuple[float, float]]:
    rc = apothem / math.cos(math.pi / 8.0)
    return [
        (round(rc * math.cos(math.radians(22.5 + 45.0 * k)), 5),
         round(rc * math.sin(math.radians(22.5 + 45.0 * k)), 5))
        for k in range(8)
    ]


def t1_radius_at(theta_rad: float) -> float:
    ang_diff = abs(((math.degrees(theta_rad) - 45.0 + 180.0) % 360.0) - 180.0)
    if ang_diff < 31.5:
        w = 1.0 if ang_diff <= 25.5 else 0.5 * (1.0 + math.cos(math.pi * (ang_diff - 25.5) / 6.0))
        return R_T1 + 1.81 * w   # Đạt 10.66 m (< R_R1_IN 10.75 m), ôm trọn toàn bộ bệ lớn Bia Trăng!
    return R_T1


def t2_radius_at(theta_rad: float) -> float:
    deg = math.degrees(theta_rad)
    ang_ne = abs(((deg - 45.0 + 180.0) % 360.0) - 180.0)
    r = R_T2
    if ang_ne < 31.0:
        w = 1.0 if ang_ne <= 25.0 else 0.5 * (1.0 + math.cos(math.pi * (ang_ne - 25.0) / 6.0))
        r = R_T2 + 2.85 * w      # Đạt 9.90 m (> góc bệ 9.60 m và < T1 10.66 m), đỡ trọn 100% bệ Bia Trăng!
    # Chỉ khoét rãnh hẹp vừa đủ (±13.5°) đón 3 cầu thang hướng tâm để giữ vòng thềm tròn T2 đầy đặn!
    for st_deg in (-135.0, +135.0, -45.0):
        ad = abs(((deg - st_deg + 180.0) % 360.0) - 180.0)
        if ad < 13.8:
            r = min(r, 4.22)
    return r


T3_POLY = octagon_polygon(A_OCT_OUT)
T2_POLY = [
    (round(t2_radius_at(a) * math.cos(a), 5), round(t2_radius_at(a) * math.sin(a), 5))
    for a in np.linspace(0.0, 2.0 * math.pi, 144, endpoint=False)
]
T1_POLY = [
    (round(t1_radius_at(a) * math.cos(a), 5), round(t1_radius_at(a) * math.sin(a), 5))
    for a in np.linspace(0.0, 2.0 * math.pi, 144, endpoint=False)
]


def point_in_poly(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) + 1e-15) + xi):
            inside = not inside
        j = i
    return inside


# ---------------- Hàm Hình Dáng 2 Mũi Vách Đá Lưỡi Liềm (khớp viền OVL_r1!) ----------------

def cliff_main_profile(theta_bay_deg: float) -> tuple[float, float, float]:
    """Vách Lưỡi Liềm Chính (29.5° .. 210.5°):
    - Vuốt bề dày cực mảnh (0,045 m) thành mũi sừng lưỡi liềm sắc nhọn tại +29.5° khớp bóng OVL!
    - Sống vách phía Bắc thanh mảnh (~6.6–7.8 m), vồng lên ~9.45 m ôm nóc Cổng Hang Đá ở Tây Bắc rồi hạ mượt về mép cắt trái."""
    t0, t1 = CLIFF_MAIN_ARC_DEG
    u = max(0.0, min(1.0, (theta_bay_deg - t0) / (t1 - t0)))   # u=0 tại mũi nhọn ĐB +29.5°, u=1 tại mép cắt trái 210.5°
    taper_w = math.sin(min(1.0, u / 0.38) * math.pi * 0.5) ** 1.45
    taper_end = 0.55 + 0.45 * math.sin(min(1.0, (1.0 - u) / 0.16) * math.pi * 0.5)
    half_thick = 0.045 + 2.15 * taper_w * taper_end
    r_mid = 19.72 + 0.42 * math.sin(u * math.pi)
    wob = 0.40 * math.sin(math.radians(theta_bay_deg * 5.5)) + 0.22 * math.cos(math.radians(theta_bay_deg * 13.0))
    r_in = r_mid - half_thick + wob * taper_w
    r_out = r_mid + half_thick + 0.38 * wob * taper_w
    cave_bump = 2.05 * math.exp(-(((u - 0.58) / 0.16) ** 2))
    base_arch = 3.10 + 4.55 * (math.sin(u * math.pi * 0.88 + 0.08) ** 0.85) + cave_bump
    tip_taper = 0.32 + 0.68 * (math.sin(min(1.0, u / 0.22) * math.pi * 0.5) ** 0.85)
    z_ridge = base_arch * tip_taper
    if u > 0.86:
        k = (u - 0.86) / 0.14
        z_ridge = z_ridge * (1.0 - 0.36 * k)
    return r_in, r_out, z_ridge


def cliff_right_profile(theta_bay_deg: float) -> tuple[float, float, float]:
    """Vách Lưỡi Liềm Bờ Phải (-67.0° .. +21.5°):
    - Tăng độ dày đá xói mòn tự nhiên dọc sườn phải và vuốt nhọn sắc như lưỡi liềm (0,045 m) tại +21.5°!"""
    t0, t1 = CLIFF_RIGHT_ARC_DEG
    u = max(0.0, min(1.0, (theta_bay_deg - t0) / (t1 - t0)))   # u=0 tại mép cắt phải -67°, u=1 tại mũi nhọn +21.5°
    taper_w = math.sin(min(1.0, (1.0 - u) / 0.38) * math.pi * 0.5) ** 1.45
    taper_front = 0.58 + 0.42 * math.sin(min(1.0, u / 0.18) * math.pi * 0.5)
    half_thick = 0.045 + 1.88 * taper_w * taper_front
    r_mid = 19.68 + 0.34 * math.sin(u * math.pi)
    wob = 0.36 * math.sin(math.radians(theta_bay_deg * 6.5 + 20.0)) + 0.20 * math.cos(math.radians(theta_bay_deg * 15.0))
    r_in = r_mid - half_thick + wob * taper_w
    r_out = r_mid + half_thick + 0.34 * wob * taper_w
    horn_crest = 2.40 * math.exp(-(((u - 0.82) / 0.18) ** 2))
    z_ridge = 4.15 + 1.15 * math.sin(u * math.pi) + horn_crest
    if u > 0.88:
        kt = (u - 0.88) / 0.12
        z_ridge = z_ridge * (1.0 - 0.42 * kt)
    return r_in, r_out, z_ridge


WALK_NODES = (
    "boat_dock_step",
    "ring1_wnw_promenade",
    "ring1_se_promenade",
    "causeway_sw",
    "causeway_nw",
    "causeway_se",
    "terrace_t1_ring",
    "octagon_vortex_rim",
    "ne_stele_sanctuary",
    "nw_cave_portal",
)

WALK_EDGES = (
    ("boat_dock_step", "causeway_sw"),
    ("causeway_sw", "ring1_wnw_promenade"),
    ("causeway_sw", "ring1_se_promenade"),
    ("causeway_sw", "terrace_t1_ring"),
    ("causeway_sw", "octagon_vortex_rim"),
    ("ring1_wnw_promenade", "causeway_nw"),
    ("causeway_nw", "terrace_t1_ring"),
    ("causeway_nw", "octagon_vortex_rim"),
    ("causeway_nw", "nw_cave_portal"),
    ("ring1_se_promenade", "causeway_se"),
    ("causeway_se", "terrace_t1_ring"),
    ("causeway_se", "octagon_vortex_rim"),
    ("octagon_vortex_rim", "ne_stele_sanctuary"),
    ("ne_stele_sanctuary", "terrace_t1_ring"),
)


def walk_graph_is_connected() -> tuple[bool, int, list[str]]:
    adj: dict[str, list[str]] = {n: [] for n in WALK_NODES}
    for a, b in WALK_EDGES:
        adj[a].append(b)
        adj[b].append(a)
    seen = {WALK_NODES[0]}
    q = deque([WALK_NODES[0]])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                q.append(v)
    unreachable = [n for n in WALK_NODES if n not in seen]
    return len(unreachable) == 0, len(WALK_NODES), unreachable
