r"""
A1 `temple-of-zyberon` (`a1_zyberon_tabaoki_complex`) — BỐ CỤC + ĐỊA HÌNH + ĐỒ THỊ ĐI BỘ bản v2 (2026-12-04):
  1. Vòm đỉnh ngũ giác 5 sống mái khóa trùng khít 0,000° lên đúng 5 cột (90°, 162°, -126°, -54°, 18°).
  2. Bỏ 2 cầu thang phụ nhỏ hai cánh — chỉ giữ 4 cầu thang nghi lễ trung tâm liền mạch (Outer -> C1 -> C2 -> C3).
  3. Giảm 4 đền hộp vuông xuống còn 2 Điện Trấn Ấn chóp tháp bậc (LU, RU) + 2 Đài Tinh Bàn Cổ Tự âm sàn (LL, RL) + Đại Trận Đồ Mật Mã Cổ Tự (0 chữ X đơn điệu, 0 chữ Vương).
  4. Khối thành quách bậc thang T3 ⊂ T2 ⊂ T1 đúc đặc từ cốt nền z = 0,04 m bao bọc kín 360° phía sau & hai bên (0 hẫng gầm, 0 rãnh rỗng), neo vào Tháp Hậu Chẩm 10,65 m + trụ chống vát + tường khắc văn tự cổ ma mị.
Chỉ dùng `math` + `numpy` (KHÔNG import `bpy` để bộ test `unittest` nạp tức thì < 0,1 s).
"""

from __future__ import annotations

import math
from collections import deque

import numpy as np

# ---------------- camera hero (giải từ 4 cạnh khay + 2 điểm tụ trực giao, RMS = 2,08 px) ----------------
W_IMG, H_IMG = 1376, 768
CAM_LOC = np.array([43.9919, -76.5309, 46.4345], dtype=float)
CAM_TARGET = np.array([-0.3274, -2.3190, 4.3636], dtype=float)
CAM_LENS = 48.158


def _cam_basis():
    f = CAM_LENS / 36.0 * W_IMG
    fwd = (CAM_TARGET - CAM_LOC) / np.linalg.norm(CAM_TARGET - CAM_LOC)
    r = np.cross(fwd, [0.0, 0.0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, fwd)
    return f, fwd, r, u


_F, _FWD, _R, _U = _cam_basis()


def project(x: float, y: float, z: float) -> np.ndarray:
    v = np.array([x, y, z], dtype=float) - CAM_LOC
    zc = float(v @ _FWD)
    return np.array([W_IMG / 2.0 + _F * float(v @ _R) / zc, H_IMG / 2.0 - _F * float(v @ _U) / zc])


def backproject(u: float, v: float, z: float) -> tuple[float, float]:
    d = _FWD + _R * ((u - W_IMG / 2.0) / _F) - _U * ((v - H_IMG / 2.0) / _F)
    t = (z - CAM_LOC[2]) / d[2]
    pt = CAM_LOC + t * d
    return float(pt[0]), float(pt[1])


# ---------------- kích thước khay & cao độ ----------------
HX, HY = 24.00, 25.14
X0, X1 = -HX, HX
Y0, Y1 = -HY, HY
TRAY = [(-HX, -HY), (HX, -HY), (HX, HY), (-HX, HY)]

Z_BASE_BOT = -0.96
Z_GROUND = 0.00      # Thềm dạo cẩm thạch phủ tuyết ngoài tường thành
Z_COURT = 2.35       # Sân Đại Trận Đồ Cổ Tự trong tường thành trước
Z_T1 = 4.85          # Tầng thành quách 1 (đúc đặc từ z = 0,04 -> 4,85 m)
Z_T2 = 7.05          # Tầng thành quách 2 (đúc đặc từ z = 4,86 -> 7,05 m, nằm gọn 100 % trong T1)
Z_T3 = 9.20          # Thượng thành đỉnh 3 (đúc đặc từ z = 7,06 -> 9,20 m, nằm gọn 100 % trong T2)

X_AX = -2.10         # Trục nghi lễ trung tâm OuterStair → C1 → C2 → C3 → Đền đỉnh → Tháp Hậu Chẩm

# ---------------- 5 Tháp Pháo Đài Góc & Tường Bao Tiền Sân Khép Kín Vào Khối Thành T1 ----------------
# Tower 4 (Trái) & Tower 2 (Phải) khóa thẳng vào 2 góc mặt tiền của T1 (-18,60; -9,60) và (16,60; -9,60) -> 0 khe hở!
# Tower 3 (Hậu Chẩm) đứng sừng sững tại (-2,10; 22,60) cao 10,65 m đỡ trọn sống lưng T1–T2–T3!
FORT_VERTS: list[tuple[float, float]] = [
    (-13.10, -21.80),   # 0: Tower_FL (Trước-Trái)
    (11.60, -21.80),    # 1: Tower_FB (Trước-Dưới)
    (16.60, -9.60),     # 2: Tower_FR (Khóa góc phải mặt tiền T1)
    (X_AX, 22.60),      # 3: Tower_REAR (Tháp Hậu Chẩm Phong Ấn cao 10,65 m khóa lưng thành)
    (-18.60, -9.60),    # 4: Tower_BL (Khóa góc trái mặt tiền T1)
]
TOWER_R = 1.72
Z_WALL_TOP = 4.05
Z_PARAPET_TOP = 4.85
Z_TOWER_TOP = 6.45
Z_REAR_KEEP_TOP = 10.65
GATE_HALF_W = 3.05

# ---------------- Đa giác 3 tầng Thành Quách Đúc Đặc T3 ⊂ T2 ⊂ T1 (0 hẫng gầm, 0 rỗng ruột!) ----------------
# Cắt vát góc sau-trái và góc phải-sau để sườn núi đá đen Tabaoki ôm khít tự nhiên mà T3 vẫn nằm gọn 100 % trên mặt T2, T2 gọn 100 % trên mặt T1!
T3_RECT = (-9.40, 4.20, 5.20, 19.60)
T3_POLY: list[tuple[float, float]] = [
    (-9.40, 4.20),
    (5.20, 4.20),
    (5.20, 19.60),
    (-9.40, 19.60),
]

T2_POLY: list[tuple[float, float]] = [
    (-15.40, -2.60),
    (6.35, -2.60),
    (6.35, 21.10),
    (-11.00, 21.10),
    (-11.00, 8.60),
    (-15.40, 8.60),
]
T2_RECT = (-15.40, -2.60, 6.35, 21.10)  # Bbox bao ngoài cho tính toán nhanh

T1_POLY: list[tuple[float, float]] = [
    (-18.60, -9.60),
    (16.60, -9.60),
    (16.60, 1.80),
    (7.55, 1.80),
    (7.55, 22.60),
    (-12.60, 22.60),
    (-12.60, 10.20),
    (-18.60, 10.20),
]
T1_RECT = (-18.60, -9.60, 16.60, 22.60)

# Đền đỉnh Zyberon (kế thừa bệ + 5 cột + đá phong ấn từ legacy_temple_2026-11-11.glb, dựng mới vòm 5 sống chuẩn 0,000° lên 5 cột!)
LEGACY_CENTER = (X_AX, 13.55)
LEGACY_SCALE = 1.40
# 5 góc cột chuẩn của sanctum_colonnade (bán kính cột 2,46 * 1,40 = 3,444 m): 90°, 162°, -126°, -54°, 18°
DOME_COLUMN_ANGLES_DEG = (90.0, 162.0, -126.0, -54.0, 18.0)

# ---------------- Chỉ giữ 4 Cầu Thang Nghi Lễ Trục Chính (bỏ hẳn 2 cầu thang phụ nhỏ hai cánh!) ----------------
STAIRS = {
    "outer": dict(x=X_AX, y0=-24.65, z0=Z_GROUND, y1=-21.16, z1=Z_COURT, w=4.30, steps=14, from_reg="promenade", to_reg="courtyard"),
    "c1": dict(x=X_AX, y0=-13.90, z0=Z_COURT, y1=-9.60, z1=Z_T1, w=4.30, steps=14, from_reg="courtyard", to_reg="t1"),
    "c2": dict(x=X_AX, y0=-6.60, z0=Z_T1, y1=-2.60, z1=Z_T2, w=4.10, steps=13, from_reg="t1", to_reg="t2"),
    "c3": dict(x=X_AX, y0=0.20, z0=Z_T2, y1=4.20, z1=Z_T3, w=3.90, steps=13, from_reg="t2", to_reg="t3"),
}

# ---------------- 2 Hành Lang Trận Đồ Chữ L (Stoa) Thẳng Trục 0° Trên Sân ----------------
STOA_L = dict(
    corner=(-12.60, -11.40),
    arm1_end=(-12.60, -16.85),
    arm2_end=(-6.60, -11.40),
    n1=7,
    n2=5,
    z0=Z_COURT,
    col_h=3.30,
    deck_w=1.88,
)
STOA_R = dict(
    corner=(7.20, -11.40),
    arm1_end=(2.40, -11.40),
    arm2_end=(7.20, -15.40),
    n1=5,
    n2=3,
    z0=Z_COURT,
    col_h=3.30,
    deck_w=1.88,
)

# ---------------- Giảm Còn Đúng 2 Điện Trấn Ấn Chóp Tháp Bậc (Tả – Hữu) + 2 Đài Tinh Bàn Cổ Tự Âm Sàn ----------------
SHRINES = {
    "LU": dict(cx=-11.90, cy=2.40, z0=Z_T2, w=4.35, col_h=3.55, steps=4, stair_dir="-Y"),
    "RU": dict(cx=12.30, cy=-3.90, z0=Z_T1, w=4.45, col_h=3.65, steps=4, stair_dir="-Y"),
}

ASTROLABE_NODES = {
    "left_t1": dict(cx=-15.10, cy=-5.80, z0=Z_T1, r=2.35),
    "right_court": dict(cx=11.00, cy=-16.40, z0=Z_COURT, r=2.45),
}

# Tâm Đại Trận Đồ Cổ Tự trên sân trước (r = 2,95 m chừa khoảng thở cẩm thạch tuyết sang trọng quanh trận đồ!)
COURTYARD_ARRAY_CENTER = (X_AX, -17.50)
COURTYARD_ARRAY_R = 2.95

# ---------------- Hệ Thống Đèn Lồng Trụ & Đài Lửa Thiêng ----------------
LANTERN_PILLARS: list[tuple[float, float, float]] = [
    (-22.10, -23.40, Z_GROUND),
    (-22.50, -12.60, Z_GROUND),
    (X_AX - 3.95, -23.55, Z_GROUND),
    (X_AX + 3.95, -23.55, Z_GROUND),
    (21.20, -21.20, Z_GROUND),
    (22.30, 15.60, Z_GROUND),
]

SACRED_BEACONS: list[tuple[float, float, float]] = [
    (X_AX - 2.34, -24.38, Z_GROUND + 0.78),
    (X_AX + 2.34, -24.38, Z_GROUND + 0.78),
    (X_AX - 2.34, -13.62, Z_COURT + 0.78),
    (X_AX + 2.34, -13.62, Z_COURT + 0.78),
    (X_AX - 2.24, -6.32, Z_T1 + 0.78),
    (X_AX + 2.24, -6.32, Z_T1 + 0.78),
    (X_AX - 2.14, 0.48, Z_T2 + 0.78),
    (X_AX + 2.14, 0.48, Z_T2 + 0.78),
    (X_AX - 2.14, 3.88, Z_T3 + 0.90),
    (X_AX + 2.14, 3.88, Z_T3 + 0.90),
]

# ---------------- 14 Cây TRELLIS Chuẩn Hóa (đặt ngoài biên khối thành T1–T2 để 0 va chạm!) ----------------
PLANTER_TOP_Z = 0.36

GOLD_TREES: list[tuple[float, float, float, float, float]] = [
    (-19.50, -19.60, PLANTER_TOP_Z, 6.10, 28.0),
    (15.90, -20.60, PLANTER_TOP_Z, 5.60, -32.0),
    (18.60, -16.20, PLANTER_TOP_Z, 5.90, -48.0),
    (21.10, 11.40, PLANTER_TOP_Z, 5.50, -65.0),
    (16.40, 9.20, 6.20, 5.10, -40.0),
]

CRIMSON_MAPLES: list[tuple[float, float, float, float, float]] = [
    (-20.20, -14.80, PLANTER_TOP_Z, 5.20, 42.0),
    (19.60, -10.80, PLANTER_TOP_Z, 5.30, -54.0),
    (-21.20, 1.20, 3.40, 4.70, 18.0),
]

SNOW_PINES: list[tuple[float, float, float, float, float]] = [
    (20.10, 2.60, 3.40, 7.00, -52.0),
    (18.20, 7.00, 5.80, 7.50, -42.0),
    (20.80, 18.60, 2.40, 6.80, -62.0),
    (14.60, 15.20, 8.20, 6.80, -28.0),
    (-16.80, 14.20, 7.80, 6.10, 24.0),
    (-15.80, 20.60, 8.40, 6.20, 12.0),
]


# ---------------- hàm hình học 2D & địa hình núi Tabaoki đóng kín ----------------
def in_poly(x, y, poly):
    x, y = np.asarray(x, float), np.asarray(y, float)
    inside = np.zeros(x.shape, bool)
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        cond = (ay > y) != (by > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            xi = ax + (y - ay) * (bx - ax) / (by - ay)
        inside ^= cond & (x < xi)
    return inside


def dist_seg(x, y, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / max(L2, 1e-9), 0.0, 1.0)
    return np.hypot(x - (ax + t * dx), y - (ay + t * dy)), t


def dist_poly_out(X, Y, poly, pad: float = 0.0):
    """Khoảng cách dương bên ngoài đa giác `poly` mở rộng `pad` (trả về 0 bên trong đa giác + vùng đệm `pad`)."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    inside = in_poly(X, Y, poly)
    d_min = np.full(X.shape, 1e9, dtype=float)
    n = len(poly)
    for i in range(n):
        d_s, _ = dist_seg(X, Y, poly[i], poly[(i + 1) % n])
        d_min = np.minimum(d_min, d_s)
    signed_out = np.where(inside, 0.0, np.maximum(d_min - pad, 0.0))
    return signed_out


def dist_rect_out(X, Y, rect, pad=0.0):
    x0, y0, x1, y1 = rect[0] - pad, rect[1] - pad, rect[2] + pad, rect[3] + pad
    dx = np.maximum(np.maximum(x0 - X, X - x1), 0.0)
    dy = np.maximum(np.maximum(y0 - Y, Y - y1), 0.0)
    return np.hypot(dx, dy)


def fbm(x, y, seed=0, oct_=4, base=0.22):
    rng = np.random.default_rng(seed)
    out = np.zeros_like(x, float)
    amp, tot = 1.0, 0.0
    for k in range(oct_):
        f = base * (2.05 ** k)
        for _ in range(3):
            a = rng.uniform(0.0, 2.0 * math.pi)
            ph = rng.uniform(0.0, 2.0 * math.pi)
            out += amp * np.sin(f * (x * math.cos(a) + y * math.sin(a)) + ph)
            tot += amp
        amp *= 0.54
    return out / tot * 1.55


def voronoi_plates(X, Y, spacing=2.5, seed=17):
    rng = np.random.default_rng(seed)
    gx = np.arange(X0 - spacing, X1 + 2 * spacing, spacing)
    gy = np.arange(Y0 - spacing, Y1 + 2 * spacing, spacing)
    S = np.array([(x + rng.uniform(-0.42, 0.42) * spacing, y + rng.uniform(-0.42, 0.42) * spacing) for x in gx for y in gy])
    pts = np.stack([X.ravel(), Y.ravel()], 1)
    N = len(pts)
    d1 = np.full(N, 1e9)
    d2 = np.full(N, 1e9)
    best = np.zeros(N, int)
    ar = np.arange(N)
    for i0 in range(0, len(S), 128):
        chunk = S[i0:i0 + 128]
        d = ((pts[:, None, :] - chunk[None]) ** 2).sum(-1)
        j = d.argmin(1)
        dm = d[ar, j]
        d[ar, j] = 1e9
        ds = d.min(1)
        second = np.minimum(np.minimum(d2, ds), np.maximum(d1, dm))
        upd = dm < d1
        best[upd] = j[upd] + i0
        d1 = np.minimum(d1, dm)
        d2 = second
    g = np.sqrt(d2) - np.sqrt(d1)
    groove = np.clip(1.0 - g / 0.65, 0.0, 1.0) ** 1.35
    off = rng.normal(0.0, 0.85, len(S))
    tx = rng.normal(0.0, 0.24, len(S))
    ty = rng.normal(0.0, 0.24, len(S))
    return best.reshape(X.shape), off, tx, ty, S, groove.reshape(X.shape)


# Khối núi đá đen Tabaoki ôm khít hai vai sau-phải & sau-trái thành quách (đỉnh chính z ≈ 16,0 m ngang vai vòm vàng!)
MOUNTAIN_PEAKS = [
    (10.80, 6.40, 7.60, 8.40, 17.40, 1.32),        # Đỉnh chính Tabaoki sau-phải đền đỉnh
    (12.60, 16.20, 7.60, 7.20, 14.10, 1.36),       # Sống núi nối ra sau-phải
    (16.20, 4.80, 6.20, 6.00, 10.60, 1.40),       # Vai đá phải sau Shrine_RU
    (17.00, 18.20, 7.00, 6.60, 12.00, 1.40),      # Khối núi góc sau-phải
    (-15.80, 17.80, 7.20, 6.20, 13.40, 1.36),     # Đỉnh phụ sau-trái
    (-17.40, 12.80, 6.40, 6.20, 11.40, 1.40),     # Vai núi sau-trái
]


def mountain_grid(step=0.35):
    """Lưới địa hình núi đá đen Tabaoki ĐÓNG KÍN ôm sát ngoài thành quách T1_POLY (0 giao cắt BVH!)."""
    xs = np.arange(-22.8, 22.8 + 1e-6, step)
    ys = np.arange(-4.5, 24.0 + 1e-6, step)
    X, Y = np.meshgrid(xs, ys)

    Z0 = np.zeros_like(X)
    for cx, cy, rx, ry, h, pw in MOUNTAIN_PEAKS:
        u = np.hypot((X - cx) / rx, (Y - cy) / ry)
        cone = h * np.clip(1.0 - (u ** pw), 0.0, 1.0)
        Z0 = np.maximum(Z0, cone)

    gy, gx = np.gradient(Z0, step)
    slope = np.hypot(gx, gy)
    plate, off, tx, ty, S, groove = voronoi_plates(X, Y, spacing=2.3, seed=23)
    px_c, py_c = S[plate, 0], S[plate, 1]
    amp = np.clip((Z0 - 0.8) / 3.2, 0.0, 1.0) * np.clip((slope - 0.20) / 0.85, 0.25, 1.0)
    dz_plate = np.clip((off[plate] * 0.42 + tx[plate] * (X - px_c) + ty[plate] * (Y - py_c)) * amp, -1.10, 1.10)
    ridge_noise = fbm(X, Y, seed=7, oct_=4, base=0.34) * 0.65 * np.clip((Z0 - 1.0) / 3.8, 0.0, 1.0)
    bench = -0.34 * np.sin(Z0 * 1.45) * np.clip((Z0 - 2.4) / 3.0, 0.0, 1.0)
    Z = Z0 + dz_plate + ridge_noise + bench - 0.55 * groove * amp

    # Thu sườn núi mượt ngoài biên thành quách T1_POLY (vì T3 ⊂ T2 ⊂ T1 nên giữ ngoài T1_POLY + Tháp là 0 BVH overlap 100 %!)
    d_arch = dist_poly_out(X, Y, T1_POLY, pad=1.20)
    for tx_w, ty_w in FORT_VERTS:
        r_tw = TOWER_R + (1.45 if ty_w > 20.0 else 0.95)
        d_arch = np.minimum(d_arch, np.maximum(np.hypot(X - tx_w, Y - ty_w) - r_tw, 0.0))
    for ia, ib in ((4, 0), (1, 2)):
        d_seg, _ = dist_seg(X, Y, FORT_VERTS[ia], FORT_VERTS[ib])
        d_arch = np.minimum(d_arch, np.maximum(d_seg - 1.25, 0.0))
    d_prom_r = dist_rect_out(X, Y, (18.2, 8.2, 23.8, 14.8), 0.3)
    d_arch = np.minimum(d_arch, d_prom_r)

    ramp_arch = np.clip(d_arch / 2.10, 0.0, 1.0) ** 0.80
    Z = np.where((X < 17.5) & (Y < -1.5) & (X > -19.2), 0.0, Z * ramp_arch)

    edge_clear = np.minimum(np.minimum(X - (X0 + 1.2), (X1 - 1.2) - X), np.minimum(Y - (-4.2), (Y1 - 1.2) - Y))
    Z = Z * np.clip(edge_clear / 2.2, 0.0, 1.0)

    for tx_t, ty_t, tz_t, th_t, _trz in (SNOW_PINES + GOLD_TREES + CRIMSON_MAPLES):
        if tz_t == PLANTER_TOP_Z:
            continue
        r_inner = th_t * 0.44 + 0.45
        r_outer = r_inner + 1.35
        r_d = np.hypot(X - tx_t, Y - ty_t)
        cap_z = max(0.0, tz_t - 0.55)
        w_blend = np.clip((r_d - r_inner) / (r_outer - r_inner), 0.0, 1.0)
        Z = np.where(r_d < r_outer, np.minimum(Z, cap_z * (1.0 - w_blend) + Z * w_blend), Z)

    Z = np.where(Z < 0.12, 0.0, Z)
    return dict(xs=xs, ys=ys, X=X, Y=Y, Z=Z, slope=slope, groove=groove)


# ---------------- đồ thị đi bộ liên thông 100 % (walk_graph) ----------------
WALK_STEP = 0.25
WALK_CLEAR = 0.38


def _dilate_bool(mask: np.ndarray, r_cells: int) -> np.ndarray:
    out = mask.copy()
    H_m, W_m = mask.shape
    for dy in range(-r_cells, r_cells + 1):
        for dx in range(-r_cells, r_cells + 1):
            if dx * dx + dy * dy <= r_cells * r_cells:
                y_src0 = max(0, -dy)
                y_src1 = min(H_m, H_m - dy)
                x_src0 = max(0, -dx)
                x_src1 = min(W_m, W_m - dx)
                out[y_src0 + dy:y_src1 + dy, x_src0 + dx:x_src1 + dx] |= mask[y_src0:y_src1, x_src0:x_src1]
    return out


def _components(mask: np.ndarray) -> tuple[np.ndarray, int]:
    lab = np.zeros(mask.shape, dtype=int)
    n = 0
    H_m, W_m = mask.shape
    for j0 in range(H_m):
        for i0 in range(W_m):
            if mask[j0, i0] and not lab[j0, i0]:
                n += 1
                dq = deque([(j0, i0)])
                lab[j0, i0] = n
                while dq:
                    j, i = dq.popleft()
                    for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        jj, ii = j + dj, i + di
                        if 0 <= jj < H_m and 0 <= ii < W_m and mask[jj, ii] and not lab[jj, ii]:
                            lab[jj, ii] = n
                            dq.append((jj, ii))
    return lab, n


def walk_regions(step=WALK_STEP):
    xs = np.arange(X0, X1 + 1e-6, step)
    ys = np.arange(Y0, Y1 + 1e-6, step)
    X, Y = np.meshgrid(xs, ys)
    disc = lambda c, r: np.hypot(X - c[0], Y - c[1]) <= r  # noqa: E731

    forecourt_poly = [FORT_VERTS[0], FORT_VERTS[1], FORT_VERTS[2], FORT_VERTS[4]]
    inside_forecourt = in_poly(X, Y, forecourt_poly)
    t3_m = in_poly(X, Y, T3_POLY)
    t2_m = in_poly(X, Y, T2_POLY) & ~t3_m
    t1_m = in_poly(X, Y, T1_POLY) & ~in_poly(X, Y, T2_POLY) & ~t3_m
    court_m = inside_forecourt & (Y < -9.60) & (Y >= -21.14)
    prom_m = (Y >= Y0 + 0.15) & (Y <= -22.50) & (X >= -20.5) & (X <= 20.5)

    R: dict[str, tuple[float | None, np.ndarray]] = {
        "promenade": (Z_GROUND, prom_m),
        "courtyard": (Z_COURT, court_m),
        "t1": (Z_T1, t1_m),
        "t2": (Z_T2, t2_m),
        "t3": (Z_T3, t3_m),
    }
    for sk, sp in STAIRS.items():
        R[f"stair_{sk}"] = (
            None,
            (X >= sp["x"] - sp["w"] / 2.0) & (X <= sp["x"] + sp["w"] / 2.0) & (Y >= sp["y0"]) & (Y <= sp["y1"]),
        )

    obs_by_reg: dict[str, np.ndarray] = {k: np.zeros(X.shape, dtype=bool) for k in R}
    shrine_reg = {"LU": "t2", "RU": "t1"}
    for sk, sh in SHRINES.items():
        rg = shrine_reg[sk]
        hw_cella = sh["w"] * 0.32
        obs_by_reg[rg] |= (np.abs(X - sh["cx"]) <= hw_cella) & (np.abs(Y - sh["cy"]) <= hw_cella)
    obs_by_reg["t3"] |= disc(LEGACY_CENTER, 1.75)
    for tx_w, ty_w in FORT_VERTS:
        obs_by_reg["courtyard"] |= disc((tx_w, ty_w), TOWER_R + 0.15)
        obs_by_reg["promenade"] |= disc((tx_w, ty_w), TOWER_R + 0.15)
        obs_by_reg["t1"] |= disc((tx_w, ty_w), TOWER_R + 0.15)
    for lx, ly, _ in LANTERN_PILLARS:
        obs_by_reg["promenade"] |= disc((lx, ly), 0.58)

    return xs, ys, X, Y, R, obs_by_reg


def walk_graph():
    xs, ys, X, Y, R, obs_by_reg = walk_regions()
    r_pad = int(round(WALK_CLEAR / WALK_STEP))
    comp_map = {}
    adj: dict[tuple[str, int], set[tuple[str, int]]] = {}

    for k, (_z, m) in R.items():
        walkable = m & (~_dilate_bool(obs_by_reg[k], r_pad) if k in obs_by_reg else m)
        if k.startswith("stair_"):
            walkable = m.copy()
        lab, n_c = _components(walkable)
        comp_map[k] = lab
        for cid in range(1, n_c + 1):
            adj[(k, cid)] = set()

    def comp_at(reg: str, x: float, y: float, radius: float = 1.2):
        lab = comp_map[reg]
        m = (np.hypot(X - x, Y - y) <= radius) & (lab > 0)
        if not np.any(m):
            return None
        vals = lab[m]
        cid = int(np.bincount(vals).argmax())
        return (reg, cid)

    ends = {}
    for sk, sp in STAIRS.items():
        s_reg = f"stair_{sk}"
        sb = comp_at(s_reg, sp["x"], sp["y0"] + 0.35, 0.9)
        st = comp_at(s_reg, sp["x"], sp["y1"] - 0.35, 0.9)
        rb = comp_at(sp["from_reg"], sp["x"], max(Y0 + 0.25, sp["y0"] - 0.45), 1.3)
        rt = comp_at(sp["to_reg"], sp["x"], sp["y1"] + 0.55, 1.3)
        ends[sk] = dict(stair_bottom=sb, stair_top=st, region_bottom=rb, region_top=rt)
        if sb and rb:
            adj[sb].add(rb)
            adj[rb].add(sb)
        if st and rt:
            adj[st].add(rt)
            adj[rt].add(st)

    return dict(adj=adj, comp_at=comp_at, ends=ends, X=X, Y=Y, comp_map=comp_map)


def reachable(g: dict, start: tuple[str, int]) -> set[tuple[str, int]]:
    seen = {start}
    dq = deque([start])
    while dq:
        u = dq.popleft()
        for v in g["adj"].get(u, ()):
            if v not in seen:
                seen.add(v)
                dq.append(v)
    return seen
