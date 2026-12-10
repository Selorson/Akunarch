r"""
Bố cục toán học & đồ thị đi bộ (`walk_graph`) cho Bản Thật E2 Nam Bộ (`singularity-nam-bo-forest` / `e2_nambo_wild_cavern`).
Chỉ phụ thuộc `math` và `numpy` để bộ kiểm thử `test_singularity_nam_bo_forest_real.py` nạp siêu nhanh (< 0,03s) ngoài Blender.

Mọi tọa độ mét (Blender Z-up) được giải & chiếu ngược trực tiếp (`RMS = 4,04 px`) từ ảnh Concept gốc khóa 1:1:
  `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e2_nambo_wild_cavern_real_hero.jpg` (1376 × 768)
"""
from __future__ import annotations

import math
from collections import deque
import numpy as np

# ---------------- Kích thước bao sa bàn & mốc cao độ (m) ----------------
HALF_X = 22.0                  # Rộng mặt cắt địa chất X = 44,0 m
HALF_Y = 17.0                  # Sâu mặt cắt địa chất Y = 34,0 m
SOLID_ENVELOPE_X = 22.45       # Bao cứng cho khối đất/đá/nước
SOLID_ENVELOPE_Y = 17.45
FLORA_ENVELOPE_X = 25.80       # Tán cây rìa vách vươn tự nhiên đúng Concept
FLORA_ENVELOPE_Y = 20.60

Z_BASE_BOT = -2.85             # Đáy vỉa địa chất cắt lớp (chiếu đúng y_px = 760)
Z_WATER = 0.00                 # Mặt nước vũng suối cạn tiền cảnh (chiếu đúng y_px = 703)
Z_LAGOON_BED = -0.62           # Đáy sỏi cuội suối cạn trong vắt
Z_UPPER_STREAM = 1.02          # Mặt suối thượng nguồn từ lòng hang đổ ra bậc thác
Z_CAVE_FLOOR_MIN = 1.30        # Thềm đá cửa hang
Z_CAVE_FLOOR_MAX = 2.45        # Thềm đá sâu trong lòng hang (Nhà Trong Vách Đá)
Z_CLIFF_RIM = 13.10            # Đỉnh vách đá vôi hai cánh

# Hướng nhìn chuẩn của camera Hero (`az = -53,10°` ≈ `(+0,600; -0,800)`)
HERO_AZ_DEG = -53.104
HERO_CAM_XY = (math.cos(math.radians(HERO_AZ_DEG)), math.sin(math.radians(HERO_AZ_DEG)))
SCULPT_FACE_HERO_RZ = math.radians(41.8)

# ---------------- Đại Thụ Dầu Rái cổ thụ (`Dipterocarpus alatus`) ----------------
# Đã chuẩn hóa thẳng đứng thân chính (`lean = 0,20°`), tâm gốc đúng `(0, 0)`, toàn bộ chân rễ ăn ngập sát mặt đất `360°`:
DAU_RAI_XY = (-4.55, -1.80)
DAU_RAI_BASE_Z = 1.08
DAU_RAI_HEIGHT = 23.15
DAU_RAI_CROWN_R = 10.20

# 6 mạch rễ bò thấp sát mặt đất mọc liền từ BÊN TRONG lõi gốc (`r_start = 0.0`, cao `<= 0,38 m`, `0` vè giả tách rời khỏi thân!):
# (angle_deg_from_trunk, reach_m, height_at_core_m, crest_thick_m, base_flare_m, wave_seed)
BUTTRESS_ROOTS_SPEC = (
    (-16.0,  5.65, 0.38, 0.24, 0.48, 1.1),
    (-48.0,  5.35, 0.34, 0.22, 0.44, 2.5),
    (-86.0,  5.10, 0.36, 0.22, 0.45, 4.2),
    (-128.0, 4.95, 0.34, 0.20, 0.42, 6.1),
    (-166.0, 4.50, 0.32, 0.20, 0.40, 7.8),
    (+138.0, 4.40, 0.32, 0.20, 0.40, 9.1),
)

# ---------------- Đúng 7 Tảng Đá Đen Nam Bộ Đa Hình Dạng Xếp Từ Cửa Hang Đi Ra (`len == 7`, `0` móc cong!) ----------------
# Xếp nối tiếp tự nhiên từ ngay trước cửa hang / chân ghềnh thác (`y = -0,65 m`) lượn nhịp chân trái-phải ra bãi cuội tiền cảnh (`y = -14,35 m`).
# Mỗi viên có một hình dáng địa chất riêng biệt (`shape_kind`), kích thước, cao độ nhấp nhô, góc xoay tự do và vết nứt mẻ 3D:
# (x, y, z_step_top, rz_deg, len_m, wid_m, shape_kind, pitch_deg, roll_deg, crack_seed)
HORN_STONES_SPEC = (
    ( 3.85,  -0.65, 0.31,  14.0, 2.42, 1.92, "pentagon_slab",   1.1, -1.0, 11),  # #0 Bàn đá 5 cạnh bầu vát phẳng ngay cửa hang
    ( 4.95,  -2.95, 0.20, -38.0, 2.58, 1.38, "kidney_oval",    -1.3,  1.2, 23),  # #1 Tảng đá thuôn eo hạt đậu mòn nước nhịp 2
    ( 5.65,  -5.25, 0.30,  28.0, 2.28, 1.84, "trapezoid_step",  0.9,  1.1, 37),  # #2 Khối đá hình thang góc cạnh có bậc thềm nhẹ
    ( 7.25,  -7.45, 0.18, -16.0, 2.82, 2.06, "hex_table",      -1.0, -1.3, 51),  # #3 Phiến bàn đá lớn 6 cạnh bất đối xứng giữa suối
    ( 8.65,  -9.80, 0.33,  52.0, 2.12, 1.52, "rhomboid_block",  1.5,  1.0, 67),  # #4 Hòn đá thoi góc cạnh nhô cao tạo đà bật nhảy
    (10.65, -12.05, 0.21, -26.0, 2.54, 1.78, "tri_fan_slab",   -1.2, -1.0, 83),  # #5 Phiến đá tam giác bầu dáng cánh quạt sứt gờ
    (12.65, -14.35, 0.27,  21.0, 2.66, 1.94, "heptagon_slab",   1.0,  1.2, 97),  # #6 Tảng đá đa giác 7 cạnh rộng đáp ra bãi cuội cạn
)

# ---------------- Hang Đá Lớn (Nhà Trong Vách Đá), Giếng Trời Xiên Đá Lởm Chởm, Nhũ – Măng & Tia Nắng ----------------
CAVE_MOUTH_CENTER = (5.60, 0.40)
CAVE_AXIS_DIR = (-0.485, 0.874)
CAVE_ARCH_APEX_Z = 10.65
CAVE_ARCH_HALF_W = 6.00
WATERFALL_CENTER = (4.05, 1.85)

# Trục Giếng Trời Tự Nhiên Xiên Theo Chiều Nắng (~35,2° so với phương thẳng đứng, TUYỆT ĐỐI 0 tròn & 0 thẳng đứng!):
# Đáy luồng sáng trong lòng hang -> xuyên chéo qua trần hang ở (4.25, 6.45, 9.20) -> trổ miệng giếng trời gồ ghề ở (7.25, 6.20, 13.45)
SKYLIGHT_BOT_TARGET = (-0.85, 6.85, 1.85)
SKYLIGHT_CEIL_PT = (4.25, 6.45, 9.20)
SKYLIGHT_RIM_PT = (7.25, 6.20, 13.45)

# 20 nhũ đá thanh mảnh rủ tự nhiên BÊN DƯỚI vòm trần đá đặc dày >= 1,25 m (0 cái nào lơ lửng, 0 cái nào lộ ra khi nhìn từ trên xuống,
# và tránh hoàn toàn vùng miệng dưới của Giếng Trời Xiên quanh (4.25, 6.45)!):
# (x, y, z_max_cap, length_m, radius_top_m)
STALACTITES_SPEC = (
    # Dải thạch nhũ dưới trán vòm đá dày cửa hang (lùi vào y >= 1.55..2.20 nơi vòm đá dày đặc > 2,2 m!)
    (0.85,  2.15,  8.65, 2.05, 0.19),
    (1.65,  1.95,  9.05, 2.35, 0.21),
    (2.45,  1.80,  9.45, 2.75, 0.24),
    (3.30,  1.72,  9.75, 2.20, 0.19),
    (4.15,  1.68,  9.95, 3.00, 0.25),
    (5.00,  1.68, 10.05, 2.15, 0.18),
    (5.85,  1.72, 10.05, 3.25, 0.27),
    (6.70,  1.80,  9.85, 2.55, 0.22),
    (7.55,  1.92,  9.40, 1.95, 0.17),
    (8.35,  2.10,  8.85, 2.35, 0.20),
    # Tầng thạch nhũ lớp giữa & vòm trái/sau (tránh họng giếng trời xiên quanh x ∈ [2.6..6.0], y ∈ [5.0..7.8])
    (0.65,  3.65,  9.10, 2.40, 0.22),
    (1.95,  3.55,  9.65, 2.80, 0.24),
    (3.35,  3.45,  9.95, 2.25, 0.19),
    (4.85,  3.45,  9.90, 2.95, 0.25),
    (6.35,  3.60,  9.55, 2.45, 0.21),
    (-0.45, 5.45,  8.85, 2.25, 0.20),
    (1.05,  5.35,  9.35, 2.60, 0.23),
    (0.35,  7.35,  9.05, 2.15, 0.19),
    (1.85,  8.25,  9.10, 2.30, 0.20),
    (2.85,  4.25,  9.55, 2.20, 0.19),
)

# 5 măng đá tự nhiên (ĐÃ BỎ BỚT & DỜI SÁT VÁCH BIÊN để nhường trọn khoảng nền phẳng khô ráo ở giữa & hốc trái cho Cáo và Cậu bé trú ẩn!):
# (x, y, z_base, height_m, radius_base_m)
STALAGMITES_SPEC = (
    (-4.05,  6.15, 1.68, 2.15, 0.40),  # Măng đá nép sát vách đá trái (chắn gió nhẹ bên rìa hốc trú ẩn)
    (-3.35,  8.35, 1.88, 1.55, 0.32),  # Măng đá nhỏ góc sâu bên trái
    (+2.45,  8.35, 1.90, 2.35, 0.44),  # Măng đá thanh mảnh sát vách sâu bên phải đón rìa nắng
    (+3.55,  6.75, 1.72, 1.48, 0.32),  # Măng đá thấp nép chân vách phải
    (+5.35,  4.35, 1.42, 1.38, 0.30),  # Măng đá nhỏ gần cột đá cửa phải
)

# 5 dải tia nắng vàng ấm mảnh dịu lọt từ GIẾNG TRỜI NHỎ XIÊN ~35,3° chiếu xuống khoảng sân đá phẳng trước hốc trú ẩn:
SUNBEAMS_SPEC = (
    ((5.85,  6.32, 12.20), (-1.25,  6.80, 1.78), 0.36, 0.92),
    ((6.10,  6.28, 12.35), (-0.25,  6.75, 1.80), 0.44, 1.12),
    ((6.32,  6.48, 12.25), ( 0.65,  7.05, 1.82), 0.38, 0.96),
    ((5.70,  6.08, 12.05), (-1.85,  6.35, 1.72), 0.32, 0.82),
    ((6.28,  6.12, 12.15), ( 0.85,  6.45, 1.76), 0.34, 0.86),
)

# ---------------- 5 Cụm Đỉnh Núi Đá Vôi Rừng Già Hậu Cảnh (`KARST_PEAKS_SPEC`) ----------------
# (x, y, z_base, rx, ry, z_peak, seed) — phủ rêu rừng già xanh trầm pha sống đá vôi xám đúng crop 07!
KARST_PEAKS_SPEC = (
    (-17.4, -4.8,  9.2, 4.8, 5.0, 22.10, 1.3),  # Đỉnh karst nhọn cánh trái (px 252, 36)
    (-16.6,  6.2,  9.0, 5.4, 5.4, 20.35, 2.7),  # Đỉnh phụ trái-sau (px 358, 66)
    ( -1.8, 11.8,  8.8, 7.6, 5.0, 21.85, 4.1),  # Cụm tam phong trung tâm sau vòm hang (px 795, 38)
    (  7.2, 12.6,  8.8, 5.5, 4.6, 20.85, 5.8),  # Đỉnh phụ phải-giữa (px 975, 72)
    ( 12.8, 11.8,  8.6, 6.2, 5.0, 22.45, 7.5),  # Đỉnh karst lớn cánh phải (px 1058, 35)
)


# ---------------- Hàm trường địa hình lòng suối & mặt đất ----------------

def stream_channel_sdf(x: float, y: float) -> float:
    """Khoảng cách có dấu tới vùng lòng suối / vũng cạn tiền cảnh (< 0 là trong lòng nước, > 0 là trên bờ)."""
    if y >= -5.5:
        t = np.clip((y - (-5.5)) / (8.0 - (-5.5)), 0.0, 1.0)
        cx = 7.5 * (1.0 - t) + 1.8 * t + 1.10 * math.sin(t * math.pi)
        half_w = 5.8 * (1.0 - t) + 2.25 * t
        d_upper = abs(x - cx) - half_w
    else:
        d_upper = 99.0

    y_bank_bound = (
        -3.65
        + 5.20 * math.exp(-((x - 5.2) / 5.6) ** 2)
        - 0.72 * max(0.0, 4.5 - x) ** 1.28
        - 0.12 * max(0.0, x - 12.0)
    )
    x_left_bound = 2.55 - 3.65 * math.sin(np.clip((y + 17.0) / 14.5, 0.0, 1.0) * math.pi * 0.78)
    d_lagoon = max(x_left_bound - x, y - y_bank_bound)
    return min(d_upper, d_lagoon)


def is_in_cavern_footprint(x: float, y: float) -> float:
    """Trả về hệ số [0..1] mức độ nằm trong lòng Hang Đá Lớn (1.0 = giữa lòng hang, 0.0 = ngoài vách)."""
    dx = x - CAVE_MOUTH_CENTER[0]
    dy = y - CAVE_MOUTH_CENTER[1]
    u = dx * CAVE_AXIS_DIR[0] + dy * CAVE_AXIS_DIR[1]      # chiều sâu vào hang: [-0.8 .. +10.8]
    v = dx * CAVE_AXIS_DIR[1] - dy * CAVE_AXIS_DIR[0]      # chiều ngang hang: [-5.5 .. +5.6]
    if u < -0.6 or u > 11.2:
        return 0.0
    half_w = 5.65 * (1.0 - 0.30 * max(0.0, (u - 1.6) / 9.6) ** 1.5)
    if abs(v) >= half_w:
        return 0.0
    t_w = 1.0 - (abs(v) / half_w) ** 2.2
    t_u = 1.0 if u <= 8.5 else max(0.0, 1.0 - ((u - 8.5) / 2.7) ** 2)
    return float(np.clip(t_w * t_u, 0.0, 1.0))


def skylight_axis_unit() -> tuple[float, float, float]:
    """Vector đơn vị hướng xiên ~35° của Giếng Trời từ trần hang vươn chéo lên bầu trời theo đúng chiều nắng."""
    dx = SKYLIGHT_RIM_PT[0] - SKYLIGHT_CEIL_PT[0]
    dy = SKYLIGHT_RIM_PT[1] - SKYLIGHT_CEIL_PT[1]
    dz = SKYLIGHT_RIM_PT[2] - SKYLIGHT_CEIL_PT[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    return (dx / ln, dy / ln, dz / ln)


def skylight_shaft_distance(x: float, y: float, z: float) -> float:
    """Khoảng cách vuông góc (m) từ điểm 3D (x, y, z) tới trục xiên của Giếng Trời."""
    ux, uy, uz = skylight_axis_unit()
    rx = x - SKYLIGHT_CEIL_PT[0]
    ry = y - SKYLIGHT_CEIL_PT[1]
    rz = z - SKYLIGHT_CEIL_PT[2]
    proj = rx * ux + ry * uy + rz * uz
    px = rx - proj * ux
    py = ry - proj * uy
    pz = rz - proj * uz
    return math.sqrt(px * px + py * py + pz * pz)


def is_near_skylight_mouth_xy(x: float, y: float, margin: float = 0.0) -> bool:
    """Kiểm tra điểm (x, y) có nằm trong phạm vi miệng Giếng Trời nhỏ gọn trên mặt đỉnh núi không."""
    dx = (x - 7.05) / (1.52 + margin)
    dy = (y - 6.25) / (1.18 + margin)
    return (dx * dx + dy * dy) <= 1.0


# ---------------- Đồ thị đi bộ liên thông (`walk_graph`) ----------------

WALK_NODES: dict[str, tuple[float, float, float]] = {
    "left_fore_bank":       ( 1.45, -13.80, 0.42),
    "horn_stone_0":         ( 3.85,  -0.65, 0.31),
    "horn_stone_1":         ( 4.95,  -2.95, 0.20),
    "horn_stone_2":         ( 5.65,  -5.25, 0.30),
    "horn_stone_3":         ( 7.25,  -7.45, 0.18),
    "horn_stone_4":         ( 8.65,  -9.80, 0.33),
    "horn_stone_5":         (10.65, -12.05, 0.21),
    "horn_stone_6":         (12.65, -14.35, 0.27),
    "right_fore_bank":      (18.20,  -3.25, 0.58),
    "left_taro_glade":      (-8.80,  -7.40, 1.15),
    "dau_rai_root_terrace": ( 0.85,  -1.40, 0.92),
    "right_fern_bank":      (12.80,  -1.85, 1.05),
    "east_cascade_ledge":   ( 5.15,   1.65, 0.68),
    "cave_mouth_threshold": ( 3.65,   4.35, 1.30),
    "cave_step_mid":        ( 2.10,   6.20, 1.70),
    "cave_sanctuary_floor": (-0.55,   8.45, 2.02),
}

WALK_EDGES: tuple[tuple[str, str], ...] = (
    ("cave_sanctuary_floor", "cave_step_mid"),
    ("cave_step_mid", "cave_mouth_threshold"),
    ("cave_mouth_threshold", "east_cascade_ledge"),
    ("east_cascade_ledge", "horn_stone_0"),
    ("dau_rai_root_terrace", "horn_stone_0"),
    ("horn_stone_0", "horn_stone_1"),
    ("horn_stone_1", "horn_stone_2"),
    ("horn_stone_2", "horn_stone_3"),
    ("horn_stone_3", "horn_stone_4"),
    ("horn_stone_4", "horn_stone_5"),
    ("horn_stone_5", "horn_stone_6"),
    ("horn_stone_6", "left_fore_bank"),
    ("left_fore_bank", "left_taro_glade"),
    ("left_taro_glade", "dau_rai_root_terrace"),
    ("dau_rai_root_terrace", "cave_mouth_threshold"),
    ("east_cascade_ledge", "right_fern_bank"),
    ("right_fern_bank", "right_fore_bank"),
)


def walk_graph_is_connected() -> tuple[bool, int, list[str], float]:
    """Kiểm tra liên thông 100% từ lòng hang qua cửa hang & 7 viên đá đen đi ra ngoài, bước nhảy tối đa <= 3,45 m."""
    adj: dict[str, list[str]] = {k: [] for k in WALK_NODES}
    for a, b in WALK_EDGES:
        adj[a].append(b)
        adj[b].append(a)
    start = "cave_sanctuary_floor"
    visited = {start}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in visited:
                visited.add(v)
                q.append(v)
    unreachable = sorted(set(WALK_NODES) - visited)

    chain = ["cave_mouth_threshold", "east_cascade_ledge"] + [f"horn_stone_{i}" for i in range(7)]
    max_hop = 0.0
    for n0, n1 in zip(chain[:-1], chain[1:]):
        p0, p1 = WALK_NODES[n0], WALK_NODES[n1]
        hop = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        max_hop = max(max_hop, hop)

    return len(unreachable) == 0, len(WALK_NODES), unreachable, round(max_hop, 4)
