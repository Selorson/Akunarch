"""E4b `singularity-mount-meru` bản thật v2 (làm lại từ đầu 2026-12-03) — bố cục thuần numpy (không bpy), dùng chung cho
module dựng, test và công cụ so ảnh.

Vì sao làm lại (ledger bảng A–D): bản r1–r4 dựng núi bằng 1 lưới cao độ = min/max hàm nón + mặt kẹp phẳng + vỏ bóng → vách tấm
phẳng tối, sườn trơn, trụ đá hộp như bia; hạ dốc thì cụt đỉnh. Bản này:
- Núi = MẠNG SỐNG NÚI: mỗi sống là đường gãy 3D (đỉnh → chân), mặt núi đổ xuống hai bên với độ dốc riêng; lấy max các sống
  → sống sắc, mặt giữa hai sống thành khe tuyết tự nhiên. Mỗi sống chính tự mọc sống nhánh (gân đá) → sườn gân/khe như concept.
- Không kẹp phẳng theo vỏ bóng; mép sa bàn chỉ kẹp mềm trong dải ~2 m (mặt cắt 3–8 m).
- Đá granite là KHỐI riêng (module parts): chỗ đặt lấy từ bản đồ đá chiếu ngược concept (`*_rockmap.npy`), mặt khuất dùng độ dốc.
Mọi vị trí công trình lấy bằng chiếu ngược pixel concept (camera hero giải từ 3 góc đáy sa bàn, RMS 0,1 px) — giữ số đo bản r4
(OVL khớp: 3 cụm đền, 9 chóp, thang 6 đoạn). Toạ độ Blender Z-up, mét; góc trước sa bàn (+28; −28), camera phía +X −Y.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

HALF = 28.0
Z_BOTTOM = 0.0
IMG = 1024
CAM_LOC = np.array([285.1578, -284.7968, 224.892])
CAM_TARGET = np.array([-29.1736, 29.2094, 0.0])
LENS = 200.0
CAM_JSON = Path(r"E:\Akunarch\scratch\redo\e4b_meru_sanctuary\e4b_hero.camera.json")
ROCKMAP = Path(__file__).with_name("singularity_mount_meru_real_rockmap.npy")

_F = LENS / 36.0 * IMG
_FWD = (CAM_TARGET - CAM_LOC) / np.linalg.norm(CAM_TARGET - CAM_LOC)
_R = np.cross(_FWD, [0, 0, 1.0])
_R /= np.linalg.norm(_R)
_U = np.cross(_R, _FWD)


def project(P):
    v = np.asarray(P, float) - CAM_LOC
    z = v @ _FWD
    return np.stack([IMG / 2 + _F * (v @ _R) / z, IMG / 2 - _F * (v @ _U) / z], -1)


def cam_depth(P):
    return (np.asarray(P, float) - CAM_LOC) @ _FWD


def bp(u, v, z):
    """Chiếu ngược pixel (u, v) xuống mặt phẳng cao độ z → (x, y)."""
    d = _FWD * _F + _R * (u - IMG / 2) - _U * (v - IMG / 2)
    t = (z - CAM_LOC[2]) / d[2]
    p = CAM_LOC + t * d
    return float(p[0]), float(p[1])


def px_per_m(x, y, z):
    """Số pixel ảnh hero ứng với 1 m đứng tại (x, y, z)."""
    a, b = project((x, y, z)), project((x, y, z + 1.0))
    return float(abs(a[1] - b[1]))


def face_camera_rz(x, y):
    """Góc quay Z để mặt trước (−Y cục bộ) nhìn về camera hero."""
    dx, dy = CAM_LOC[0] - x, CAM_LOC[1] - y
    return math.atan2(dx, -dy)


# ---------------- cao độ thềm (m) — giữ bản r4 (design.md §2) ----------------
Z_LOWER = 13.5             # sân miếu thấp
Z_LEFT = 23.0              # sân cụm đền trái
Z_FORE = 34.0              # sân trước cung điện
Z_SUMMIT = 37.0            # sân trong cung điện
Z_PODIUM = 40.0            # bệ hậu cung đại tháp

# chóp shikhara: (tên, pixel đỉnh búp, pixel gờ chân chóp, bề ngang px, cao độ nền, cách tính cao chóp)
SPIRES = [
    ("S1", (650, 38), (650, 200), 92, Z_PODIUM, "w"),     # đại tháp chính trên bệ hậu cung
    ("S2", (580, 108), (580, 200), 56, Z_SUMMIT + 1.0, "w"),
    ("S3", (525, 160), (525, 222), 54, Z_SUMMIT, "w"),
    ("S4", (475, 175), (475, 251), 54, Z_SUMMIT, "w"),
    ("S5", (707, 145), (707, 254), 66, Z_SUMMIT, "w"),
    ("S6", (767, 185), (767, 281), 66, Z_SUMMIT, "w"),
    ("L1", (181, 426), (181, 488), 40, Z_LEFT, "f"),
    ("L2", (229, 394), (225, 462), 47, Z_LEFT, "f"),
    ("L3", (354, 502), (354, 556), 54, Z_LEFT - 1.0, "f"),
]
LOWER_SHRINE = ((618, 614), (606, 731), 78)
WALL_FRAC = 0.45          # thân điện cao ≈ 0,45 chiều cao chóp
SPIRE_ASPECT = 0.62       # rộng chân / cao chóp của mảnh TRELLIS #10 sau khi cắt


def spire_place(entry):
    """Pixel → (x, y, z_nền, z_gờ chân chóp, cao chóp, rộng chóp). Vị trí = chiếu ngược pixel ĐỈNH BÚP xuống cao độ đỉnh búp."""
    _n, top, foot, w_px, z_floor, mode = entry
    k = 10.9
    h = (w_px / SPIRE_ASPECT if mode == "w" else foot[1] - top[1]) / k
    zc = z_floor + WALL_FRAC * h
    x, y = bp(top[0], top[1], zc + h)
    k = px_per_m(x, y, zc)
    h = (w_px / SPIRE_ASPECT if mode == "w" else foot[1] - top[1]) / k
    return x, y, z_floor, zc, h, w_px / k


PALACE_RECT = (-9.5, 20.0, -2.5, 0.5, 15.5)       # (x0, x1, y0, y_sân_trước, y1)
INNER_STAIR_X = (-0.9, 11.0)
MANDAPA_C = (4.7, 3.4)
PODIUM_HALF = 4.2
WING_RECT = (14.2, 1.2, 19.6, 8.4)
FRONT_TOWER = (18.0, -0.8, 27.0)
SPIRE_XY = {"S2": (-5.6, 13.2), "S3": (-3.0, 7.8), "S4": (-6.4, 2.9), "L3": (-3.0, -18.0)}
LEFT_RECT = (-17.4, -24.0, -0.3, -8.5)        # góc trái-trước chiếu về pixel (140, 514) — mép vách concept
LEFT_PHAMSANA = [(-15.4, -12.7), (-15.2, -9.2)]
LEFT_HALLS = [((-12.2, -23.6, -6.0, -20.2), "flat"), ((-5.2, -24.4, -1.0, -20.6), "pyramid")]
LEFT_KIOSK = (-12.6, -10.0)
LOWER_RECT = (12.0, -14.5, 23.0, -4.5)
LOWER_SHRINE_C = (19.5, -9.0)


def _rect_poly(r):
    x0, y0, x1, y1 = r
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


SUMMIT_POLY = _rect_poly((PALACE_RECT[0], PALACE_RECT[2], PALACE_RECT[1], PALACE_RECT[4]))
LEFT_POLY = _rect_poly(LEFT_RECT)
LOWER_POLY = _rect_poly(LOWER_RECT)
# (đa giác, cao độ nền dưới bệ, độ dốc vách quanh bệ m/m, vai bằng quanh bệ m)
COURTS = [(SUMMIT_POLY, Z_FORE - 0.6, 2.2, 1.0), (LEFT_POLY, Z_LEFT - 0.6, 2.3, 0.9), (LOWER_POLY, Z_LOWER - 0.6, 1.25, 1.0)]


def spire_xy(entry):
    x, y, zfl, zc, h, w = spire_place(entry)
    if entry[0] in SPIRE_XY:
        x, y = SPIRE_XY[entry[0]]
    return x, y, zfl, zc, h, w


def chhatri_places():
    """(tên concept, (x, y), cao độ chân, rộng, cao cột, mái). Thứ tự = MM_chhatri_0..6; 5 chòi mái vòm mang vòm D1–D5."""
    wx0, wy0, wx1, wy1 = WING_RECT
    z_wing_roof = Z_SUMMIT + 0.6 + 3.4 + 1.2
    tx, ty, _ = FRONT_TOWER
    return [
        ("C1/D5 chòi góc trái", (-7.6, -1.0), Z_FORE, 2.6, 2.4, "dome"),
        ("C2/D4 đỉnh tháp trước", (tx, ty), Z_FORE + 2.5, 3.6, 2.4, "dome"),
        ("D1 chòi mái sảnh cánh (trước)", ((wx0 + wx1) / 2, wy0 + 1.9), z_wing_roof + 2.6 + 1.2, 2.4, 1.6, "dome"),
        ("D2 chòi mái sảnh cánh (sau)", ((wx0 + wx1) / 2, wy1 - 1.9), z_wing_roof + 2.6 + 1.2, 2.4, 1.6, "dome"),
        ("D3 chòi trước tháp S5", (12.4, 8.8), Z_SUMMIT, 3.0, 2.8, "dome"),
        ("C3 chòi mái tháp bậc", (11.2, 5.4), Z_SUMMIT, 2.4, 2.2, "pyramid"),   # lùi 3 m nhường khe thang trong (2026-12-04)
        ("C4 chòi chóp nhỏ", (18.6, 14.0), Z_SUMMIT, 1.9, 2.0, "spire"),
    ]


F5_X = -4.5               # sửa thang 2026-12-04: dời F5 từ −3,0 sang trái để đầu F4 vào sân cụm trái còn lối ≥ 2 m


def flights():
    """6 đoạn thang zíc zắc ((x, y) chân, z chân, (x, y) đỉnh, z đỉnh)."""
    return [
        ((20.2, -25.6), 6.6, (16.8, -25.6), 9.0),
        ((15.1, -23.9), 9.0, (15.1, -21.3), 11.3),
        ((15.1, -17.9), 11.3, (15.1, -14.5), Z_LOWER),
        ((12.0, -10.0), Z_LOWER, (8.6, -10.0), 17.0),
        ((5.2, -10.0), 17.0, (-0.3, -10.0), Z_LEFT),
        ((F5_X, -13.5), Z_LEFT, (F5_X, -2.5), Z_FORE),
    ]


def landings():
    return [((15.1, -25.6), 9.0), ((15.1, -19.6), 11.3), ((6.9, -10.0), 17.0)]


STAIR_FOOT = (19.2, -27.0, 23.4, -24.4)      # sân lát chân thang (x0, y0, x1, y1), trong mép sa bàn

# ---- sửa thang 2026-12-04: thang trong lõm vào bệ sân trong, khe lan can ở miệng mọi đoạn thang ----
FLIGHT_W = 2.4                          # bề ngang bậc thang lớn (flight() bên parts)
RAIL_OUT = FLIGHT_W / 2 + 0.2 + 0.17    # tim thang → mép ngoài má lan can
INNER_STAIR_W = 2.0                     # 2 thang trong sân trước 34 → sân trong 37 (thu hẹp từ 2,2 + má)
INNER_STAIR_RUN = 3.0                   # 10 bậc 0,3 × 0,3 m, xẻ lõm vào bệ sân trong (sân trước chỉ sâu 3 m)


def inner_stairs():
    """2 thang trong: chân ở mép sân trước (y = YF), đỉnh trên sân trong — thân thang nằm trong khe lõm của bệ."""
    yf = PALACE_RECT[3]
    return [((sx, yf), Z_FORE, (sx, yf + INNER_STAIR_RUN), Z_SUMMIT) for sx in INNER_STAIR_X]


def supports():
    """Mặt đỡ đầu/chân thang (x0, y0, x1, y1, z): sân trước, sân trong (sau khe thang), 2 sân cụm, sân chân thang, chiếu nghỉ."""
    X0, X1, Y0, YF, Y1 = PALACE_RECT
    out = [(X0, Y0, X1, YF, Z_FORE), (X0, YF + INNER_STAIR_RUN, X1, Y1, Z_SUMMIT),
           _rect_of(LEFT_POLY) + (Z_LEFT,), _rect_of(LOWER_POLY) + (Z_LOWER,), STAIR_FOOT + (flights()[0][1],)]
    out += [(x - 1.7, y - 1.7, x + 1.7, y + 1.7, z) for (x, y), z in landings()]
    return out


def _mouth(p, a, b, hw, depth=0.6):
    if abs(b[0] - a[0]) > abs(b[1] - a[1]):
        return (p[0] - depth, p[1] - hw, p[0] + depth, p[1] + hw)
    return (p[0] - hw, p[1] - depth, p[0] + hw, p[1] + depth)


def stair_mouths(pad=0.15):
    """Miệng thang phải hở lan can: chữ nhật quanh mỗi đầu/chân, ngang = má lan can + pad, dọc ±0,6 m."""
    out = []
    for a, _za, b, _zb in flights():
        out += [_mouth(p, a, b, RAIL_OUT + pad) for p in (a, b)]
    for a, _za, b, _zb in inner_stairs():
        out += [_mouth(p, a, b, INNER_STAIR_W / 2 + pad) for p in (a, b)]
    return out


def cut_rail(pts, holes):
    """Cắt polyline lan can bỏ phần nằm trong các khe (holes: chữ nhật x0, y0, x1, y1)."""
    out, cur = [], [pts[0]]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        ivs = []
        for r in holes:
            t0, t1, ok = 0.0, 1.0, True
            for p0, d, lo, hi in ((ax, bx - ax, r[0], r[2]), (ay, by - ay, r[1], r[3])):
                if abs(d) < 1e-9:
                    ok = ok and lo <= p0 <= hi
                else:
                    ta, tb = sorted(((lo - p0) / d, (hi - p0) / d))
                    t0, t1 = max(t0, ta), min(t1, tb)
            if ok and t1 > t0:
                ivs.append((t0, t1))
        pt = lambda t: (ax + (bx - ax) * t, ay + (by - ay) * t)
        t = 0.0
        for t0, t1 in sorted(ivs):
            if t1 <= t:
                continue
            if t0 > t:
                cur.append(pt(t0))
            if len(cur) > 1:
                out.append(cur)
            cur, t = [pt(t1)], max(t, t1)
        if t < 1.0:
            cur.append(pt(1.0))
        else:
            cur = [pt(1.0)]
    if len(cur) > 1:
        out.append(cur)
    return out


def court_rails():
    """Lan can mép sân (pts, z, sân) đã cắt khe ở miệng mọi đoạn thang (lỗi anh bắt: lan can bệ chắn đầu F5, F4, F2)."""
    X0, X1, Y0, YF, Y1 = PALACE_RECT
    lx0, ly0, lx1, ly1 = LEFT_RECT
    wx0, wy0, wx1, wy1 = LOWER_RECT
    nh = INNER_STAIR_W / 2 + 0.2
    raw = [([(X0 + 0.3, YF - 0.2), (X0 + 0.3, Y0 + 0.3), (X1 - 0.3, Y0 + 0.3)], Z_FORE, "summit"),
           ([(X1 - 0.3, YF + 0.3), (X1 - 0.3, Y1 - 0.3)], Z_SUMMIT, "summit"),
           ([(X0 + 0.3, Y1 - 0.3), (X0 + 0.3, YF + 0.3)], Z_SUMMIT, "summit"),
           ([(X0 + 0.3, YF + 0.25), (X1 - 0.3, YF + 0.25)], Z_SUMMIT, "summit"),
           ([(lx0 + 0.3, ly1 - 0.3), (lx0 + 0.3, ly0 + 0.3), (lx1 - 0.3, ly0 + 0.3), (lx1 - 0.3, ly1 - 0.3)], Z_LEFT, "left"),
           ([(wx0 + 3.4, wy0 + 0.3), (wx1 - 0.3, wy0 + 0.3), (wx1 - 0.3, wy1 - 0.3)], Z_LOWER, "lower")]
    for sx in INNER_STAIR_X:                                   # má lan can 2 bên khe thang trong (trên mặt bệ sân trong)
        for side in (-1, 1):
            raw.append(([(sx + side * nh, YF + 0.25), (sx + side * nh, YF + INNER_STAIR_RUN)], Z_SUMMIT, "summit"))
    holes = stair_mouths()
    return [(p, z, c) for pts, z, c in raw for p in cut_rail(pts, holes)]


def front_court_obstacles():
    """Vật cản trên sân trước (x0, y0, x1, y1): thân thang trong, chòi đặt trên sân trước, tháp trước, lan can (dày 0,4 m)."""
    out = []
    for a, _za, b, _zb in inner_stairs():
        hw = INNER_STAIR_W / 2 + 0.2
        out.append((min(a[0], b[0]) - hw, min(a[1], b[1]), max(a[0], b[0]) + hw, max(a[1], b[1])))
    for _n, (cx, cy), zc, w, _h, _r in chhatri_places():
        if abs(zc - Z_FORE) < 0.1:
            out.append((cx - w / 2, cy - w / 2, cx + w / 2, cy + w / 2))
    tx, ty, _ = FRONT_TOWER
    out.append((tx - 2.3, ty - 2.3, tx + 2.3, ty + 2.3))
    for pts, z, _c in court_rails():
        if abs(z - Z_FORE) < 0.1:
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                out.append((min(ax, bx) - 0.2, min(ay, by) - 0.2, max(ax, bx) + 0.2, max(ay, by) + 0.2))
    return out


def _rect_of(poly, pad=0.0):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)


def blocked_rects(stair_pad=1.0):
    """Vùng không đặt đá: nền 3 cụm đền (nở 0,8 m), dải thang (nở stair_pad), chiếu nghỉ, tháp trước, sân chân thang."""
    out = [_rect_of(p, 0.8) for p in (SUMMIT_POLY, LEFT_POLY, LOWER_POLY)]
    for (a, _za, b, _zb) in flights():
        out.append((min(a[0], b[0]) - stair_pad - 1.3, min(a[1], b[1]) - stair_pad - 1.3,
                    max(a[0], b[0]) + stair_pad + 1.3, max(a[1], b[1]) + stair_pad + 1.3))
    for c, _z in landings():
        out.append((c[0] - 2.6, c[1] - 2.6, c[0] + 2.6, c[1] + 2.6))
    tx, ty, _ = FRONT_TOWER
    out.append((tx - 3.2, ty - 3.2, tx + 3.2, ty + 3.2))
    x0, y0, x1, y1 = STAIR_FOOT
    out.append((x0 - 0.6, y0 - 0.6, x1 + 0.6, y1 + 0.6))
    return out


# ---------------- nhiễu ----------------
def _ss(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _vnoise(x, y, s):
    """Nhiễu giá trị lưới băm (0..1), nội suy smoothstep."""
    xi, yi = np.floor(x), np.floor(y)
    fx, fy = _ss(x - xi), _ss(y - yi)

    def h(i, j):
        return np.modf(np.abs(np.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453))[0]
    a, b = h(xi, yi), h(xi + 1, yi)
    c, d = h(xi, yi + 1), h(xi + 1, yi + 1)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def fbm(x, y, s, octaves=4, f0=0.11):
    """fbm −1..1 (xoay mỗi tầng để không lộ lưới)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    tot, amp, norm = 0.0, 1.0, 0.0
    ca, sa = math.cos(0.65), math.sin(0.65)
    for k in range(octaves):
        tot = tot + amp * (2.0 * _vnoise(x * f0, y * f0, s + 13.1 * k) - 1.0)
        norm += amp
        x, y = x * ca - y * sa, x * sa + y * ca
        f0 *= 2.03
        amp *= 0.5
    return tot / norm


# ---------------- hình học phẳng ----------------
def _in_poly(x, y, poly):
    poly = np.asarray(poly)
    inside = np.zeros(np.shape(x), dtype=bool)
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        c = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1)
        inside ^= c
    return inside


def _poly_dist(x, y, poly):
    """Khoảng cách tới đa giác (0 bên trong)."""
    poly = np.asarray(poly)
    d = np.full(np.shape(x), 1e9)
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ab = b - a
        t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * ab[0], y - a[1] - t * ab[1]))
    return np.where(_in_poly(x, y, poly), 0.0, d)


def _grow(poly, g):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    x0, x1, y0, y1 = min(xs) - g, max(xs) + g, min(ys) - g, max(ys) + g
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ---------------- mạng sống núi ----------------
PEAK_REAR = (-13.5, 11.9, 49.8)     # chiếu ngược pixel đỉnh (497, 88) xuống z 49,8
PEAK_LEFT = (-17.9, -6.9, 38.8)     # pixel (290, 266) xuống z 38,8

# (tên, đường gãy (x, y, z) từ cao xuống thấp, dốc mặt m/m, độ nhô gân nhánh)
RIDGES = [
    ("rear_W", [PEAK_REAR, (-20.0, 15.5, 34.0), (-27.2, 19.0, 8.5)], 1.45, 0.55),
    ("rear_N", [PEAK_REAR, (-11.0, 20.0, 33.0), (-6.0, 27.3, 9.0)], 1.45, 0.55),
    ("rear_E", [PEAK_REAR, (-3.0, 18.0, 37.5), (10.0, 21.0, 27.0), (20.0, 27.3, 7.0)], 1.6, 0.5),
    ("saddle", [PEAK_REAR, (-15.2, 3.0, 32.0), PEAK_LEFT], 1.5, 0.4),
    ("left_W", [PEAK_LEFT, (-23.5, -4.0, 19.0), (-27.3, -8.0, 7.5)], 1.7, 0.55),
    ("left_SW", [PEAK_LEFT, (-21.5, -12.0, 20.0), (-26.5, -21.0, 6.5)], 1.9, 0.5),
    ("pal_FR", [(20.5, -2.8, 32.6), (24.5, -9.0, 20.0), (27.4, -15.0, 8.0)], 1.3, 0.6),
    ("pal_R", [(20.5, 9.0, 32.6), (23.5, 11.5, 19.0), (27.4, 16.0, 7.0)], 1.9, 0.5),
    ("low_F", [(22.5, -14.0, 12.4), (25.5, -21.0, 8.0), (27.0, -26.0, 6.5)], 1.2, 0.4),
]


def _seg_z(x, y, a, b, s):
    """Mặt 2 bên 1 đoạn sống a→b: cao độ = z trên sống (nội suy) − s·khoảng cách tới sống."""
    ax, ay, az = a
    bx, by, bz = b
    ux, uy = bx - ax, by - ay
    L2 = ux * ux + uy * uy + 1e-9
    t = np.clip(((x - ax) * ux + (y - ay) * uy) / L2, 0.0, 1.0)
    d = np.hypot(x - ax - t * ux, y - ay - t * uy)
    return az + (bz - az) * t - s * d


_SPURS = None


def spurs():
    """Sống nhánh mọc 2 bên mỗi sống chính (gân đá + khe tuyết giữa các gân): [(a, b, dốc)]. Tất định (seed theo tên)."""
    global _SPURS
    if _SPURS is not None:
        return _SPURS
    out = []
    for name, pts, s, _rib in RIDGES:
        rng = np.random.default_rng(sum(map(ord, name)) * 7919)
        for (ax, ay, az), (bx, by, bz) in zip(pts, pts[1:]):
            L = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / L, (by - ay) / L
            n = max(1, int(L / 3.2))
            for k in range(n):
                t = (k + rng.uniform(0.25, 0.75)) / n
                cx, cy, cz = ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t
                if cz < 13.0:
                    continue
                for side in (-1, 1):
                    if rng.random() < 0.2:
                        continue
                    ang = math.atan2(uy, ux) + side * rng.uniform(1.05, 1.45)        # gần vuông góc, hơi xuôi xuống
                    z0 = cz - rng.uniform(0.2, 0.9)
                    g = s * rng.uniform(0.5, 0.66)                                    # gân dốc thoải hơn mặt → nhô 1,5–3 m (v2a: 0,7 không thấy)
                    Ls = min(16.0, (z0 - 7.0) / g) * rng.uniform(0.45, 0.8)
                    if Ls < 3.0:
                        continue
                    out.append(((cx, cy, z0), (cx + math.cos(ang) * Ls, cy + math.sin(ang) * Ls, z0 - g * Ls), s * 1.05))
    _SPURS = out
    return out


EDGE_Z = {0: 5.6, 1: 6.5, 2: 6.5, 3: 6.0}    # cao mặt cắt từng cạnh: 0 y=−H (trái ảnh), 1 x=+H (phải ảnh), 2 y=+H, 3 x=−H
APRON_Z = 4.0


def edge_cap(x, y):
    """Trần cao độ gần mép: mép cắt 3–8 m (EDGE_Z ± nhiễu), dâng 2,6 m/m + 0,3·d² vào trong — chỉ tác dụng trong dải ~2–3 m
    (không cắt cụt đỉnh như kẹp tuyến tính bản r2: đỉnh sau cách mép 14,5 m)."""
    n = 1.6 * fbm(x * 0.9, y * 0.9, 3.3, 3, 0.18)
    ds = [y + HALF, HALF - x, HALF - y, x + HALF]
    caps = [EDGE_Z[k] + n + 2.6 * d + 0.3 * d * d for k, d in enumerate(ds)]
    return np.minimum.reduce(caps)


def _smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def _smax(a, b, k):
    return -_smin(-a, -b, k)


def _massif_base(x, y):
    """Mặt núi trơn: max(nền, mặt các sống chính + sống nhánh + vách quanh bệ)."""
    z = APRON_Z + 1.2 * fbm(x, y, 0.3, 3, 0.09)
    for _n, pts, s, _rib in RIDGES:
        for a, b in zip(pts, pts[1:]):
            z = _smax(z, _seg_z(x, y, a, b, s), 0.35)
    for a, b, s in spurs():
        z = _smax(z, _seg_z(x, y, a, b, s), 0.5)
    for poly, zc, s, sh in COURTS:
        d = _poly_dist(x, y, poly)
        z = _smax(z, zc - 0.5 * _ss(d / sh) - s * np.maximum(d - sh, 0.0), 0.3)
    return z


def couloirs(x, y, zb, e=0.6):
    """Rãnh khe tuyết + gân chạy XUÔI DỐC (v2b: mặt giữa các sống vẫn phẳng): nhiễu gờ dị hướng trong hệ toạ độ quay theo
    hướng dốc — dày theo phương ngang dốc (bước ~3,5 m), dài theo phương xuôi dốc (~14 m). Chỉ trên sườn dốc."""
    gx = (_massif_base(x + e, y) - _massif_base(x - e, y)) / (2 * e)
    gy = (_massif_base(x, y + e) - _massif_base(x, y - e)) / (2 * e)
    S = np.hypot(gx, gy)
    th = np.arctan2(gy, gx)
    c = -np.sin(th) * x + np.cos(th) * y
    a = np.cos(th) * x + np.sin(th) * y
    n = 1.0 - np.abs(2.0 * _vnoise(c * 0.22 + 0.37 * fbm(x, y, 3.1, 2, 0.2), a * 0.07, 5.2) - 1.0)
    n2 = 1.0 - np.abs(2.0 * _vnoise(c * 0.61, a * 0.13, 8.9) - 1.0)
    return (1.7 * (n * n - 0.4) + 0.6 * (n2 * n2 - 0.4)) * _ss((S - 0.5) / 0.8)


def massif_z(x, y, taper=True):
    """Mặt núi (trước khi lát sân + lòng thang): mặt trơn + khe/gân xuôi dốc + nhiễu nhỏ + vuốt mép (taper=False: chưa vuốt)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = _massif_base(x, y)
    z = z + couloirs(x, y, z) + 1.0 * fbm(x, y, 2.2, 4, 0.1) + 0.5 * fbm(x * 2.0, y * 2.0, 9.4, 3, 0.15)
    if not taper:
        return z
    # vuốt về mép sa bàn: trong dải 7 m núi hạ dần về cao mặt cắt (v2a: kẹp mép 2,6 m/m tạo vành vách đứng 51 % số ô > 70°)
    de = np.minimum(np.minimum(x + HALF, HALF - x), np.minimum(y + HALF, HALF - y))
    ez = edge_cap(x, y) - 2.6 * de - 0.3 * de * de
    t = _ss(de / 7.0) ** 0.8
    return np.minimum(z, ez + (z - ez) * t + 2.2 * de)


STAIR_HW = 1.65            # nửa bề ngang lòng thang (bậc 2,4 m + 2 má lan can)
BED_DROP = 0.5             # mặt lòng thang dưới mũi bậc


def _seg_bed(x, y, a, za, b, zb):
    ax, ay = a
    ux, uy = b[0] - ax, b[1] - ay
    L2 = ux * ux + uy * uy
    t = np.clip(((x - ax) * ux + (y - ay) * uy) / L2, 0.0, 1.0)
    return np.hypot(x - ax - t * ux, y - ay - t * uy), za + (zb - za) * t


def stair_bed(x, y, z):
    """Thang bám sống đá: đắp bờ hẹp dốc 2:1 dưới thang, xẻ taluy 2,5:1 nơi thang chạy vào sườn — lòng phẳng theo bậc."""
    beds = [_seg_bed(x, y, a, za, b, zb) for a, za, b, zb in flights()]
    for (cx, cy), zl in landings():
        d = np.maximum(np.maximum(np.abs(x - cx), np.abs(y - cy)) - 1.7 + STAIR_HW, 0.0)
        beds.append((d, np.full_like(x, zl)))
    x0, y0, x1, y1 = STAIR_FOOT
    d = np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0), np.maximum(np.maximum(y0 - y, y - y1), 0))
    beds.append((d + STAIR_HW, np.full_like(x, flights()[0][1])))
    for d, zs in beds:
        e = np.maximum(d - STAIR_HW, 0.0)
        z = np.maximum(z, np.where(d < STAIR_HW + 3.0, zs - BED_DROP - 2.0 * e, -1e9))
    for d, zs in beds:
        e = np.maximum(d - STAIR_HW, 0.0)
        z = np.minimum(z, zs - BED_DROP + 2.5 * e)
    return z


def terrain_z(x, y):
    """Mặt địa hình cuối: núi → lòng thang → kẹp mềm mép sa bàn → nền phẳng dưới 3 bệ."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = massif_z(x, y)
    z = stair_bed(x, y, z)
    z = _smin(z, edge_cap(x, y), 0.8)
    # sau-phải cung điện: concept tụt vách đá tối ngay sau góc (20; 15,5) — viền núi u 850–925 thấp hơn mặt nón bệ 40–70 px
    d = (x + y - 35.5) / math.sqrt(2.0)                     # âm phía trong → trần cao, không chạm đỉnh
    z = _smin(z, Z_FORE - 0.6 - 2.6 * d + 1.2 * fbm(x, y, 8.1, 3, 0.3), 1.0)
    for poly, zc, _s, _sh in COURTS:
        z = np.where(_in_poly(x, y, _grow(poly, 0.6)), zc, z)
    return np.maximum(z, 3.2)


def edge_forced(x, y):
    """Ruling R6: True nơi ràng buộc mép cắt 3–8 m (vuốt/kẹp mép, mặt cắt sau-phải cung điện) hạ núi > 0,5 m — dốc ở đó là bắt buộc
    (đỉnh sau 49,8 m cách mép sau 14,5 m, cung điện cách mép phải 8 m)."""
    return massif_z(x, y, taper=False) - terrain_z(x, y) > 0.5


# ---------------- mặt TẤM ĐÁ Voronoi (v3, anh chốt phương án 1 sau v2d) ----------------
# v2: lưới trơn + khối đá rời → sườn trơn cắm đá như bia. v3: chính mặt núi ghép từ các tấm đá: mỗi ô Voronoi (bước ~2,9 m, dẹt theo
# phương xuôi dốc → gờ chạy ngang sườn) là 1 mặt nghiêng THOẢI hơn sườn (k = 0,3–0,7 độ dốc sườn) → mặt tấm đọng tuyết, mép dưới
# tấm nhô thành bậc đá đứng (rise ≈ (1 − k)·dốc·bề sâu ô ≈ 1–3 m), ranh giới dọc giữa 2 tấm lệch cao thành khe nứt đứng.
# Biên độ theo bản đồ đá concept (vùng đá: tấm to, bậc cao; vùng tuyết: gợn nhẹ) và 0 trên sân, lòng thang.
FACET_SP = 2.9


def _facet_seeds():
    rng = np.random.default_rng(4242)
    n = int(2 * HALF / FACET_SP) + 3
    g = (np.arange(n) - 1) * FACET_SP - HALF
    SX, SY = np.meshgrid(g, g)                         # [j, i]
    SX = SX + rng.uniform(-0.42, 0.42, SX.shape) * FACET_SP
    SY = SY + rng.uniform(-0.42, 0.42, SY.shape) * FACET_SP
    K = rng.uniform(0.15, 0.6, SX.shape)               # độ dốc mặt tấm / độ dốc sườn
    OFF = rng.uniform(-0.5, 0.5, SX.shape)             # lệch cao tấm (m, trước biên độ)
    return g, SX, SY, K, OFF


def terrain_rockness(X, Y, Z, S):
    """Tỉ lệ đá 0..1 trên lưới: concept (chiếu + z-buffer) nơi nhìn thấy, độ dốc nơi khuất; làm mịn 5×5."""
    zb = zbuffer(X, Y, Z)
    rk = concept_rock(np.stack([X.ravel(), Y.ravel(), Z.ravel()], -1), zb).reshape(X.shape)
    fb = np.clip((S - 1.0) / 1.0, 0, 1) * 0.8
    R = np.where(np.isnan(rk), fb, rk)
    k = 2
    pad = np.pad(R, k, mode="edge")
    return sum(pad[k + dj:k + dj + R.shape[0], k + di:k + di + R.shape[1]] for dj in range(-k, k + 1) for di in range(-k, k + 1)) / (2 * k + 1) ** 2


def facet_mask(X, Y):
    """0 trên sân (nở 1 m, mờ dần 1,5 m) và lòng thang/chiếu nghỉ/sân chân thang; 1 nơi khác."""
    m = np.ones_like(X)
    for poly, *_r in COURTS:
        m = np.minimum(m, _ss((_poly_dist(X, Y, _grow(poly, 1.0)) - 0.0) / 1.5))
    for a, za, b, zb in flights():
        d, _ = _seg_bed(X, Y, a, za, b, zb)
        m = np.minimum(m, _ss((d - STAIR_HW - 0.3) / 1.2))
    for (cx, cy), _z in landings():
        d = np.maximum(np.abs(X - cx), np.abs(Y - cy)) - 1.7
        m = np.minimum(m, _ss((d - 0.3) / 1.2))
    x0, y0, x1, y1 = STAIR_FOOT
    d = np.hypot(np.maximum(np.maximum(x0 - X, X - x1), 0), np.maximum(np.maximum(y0 - Y, Y - y1), 0))
    return np.minimum(m, _ss((d - 0.3) / 1.2))


def terrain_grid(step=0.25):
    """Lưới cao độ cuối (v3): mặt trơn `terrain_z` + tấm đá Voronoi. Trả dict X, Y, Z, Zb (mặt trơn), S (dốc trơn), R (độ đá),
    cell (chỉ số tấm gần nhất)."""
    n = int(round(2 * HALF / step)) + 1
    xs = np.linspace(-HALF, HALF, n)
    X, Y = np.meshgrid(xs, xs)
    Zb = terrain_z(X, Y)
    gy, gx = np.gradient(Zb, step)
    S = np.hypot(gx, gy)
    R = terrain_rockness(X, Y, Zb, S)
    g, SX, SY, K, OFF = _facet_seeds()
    ci = np.clip(np.floor((X + HALF) / FACET_SP).astype(int) + 1, 1, len(g) - 2)
    cj = np.clip(np.floor((Y + HALF) / FACET_SP).astype(int) + 1, 1, len(g) - 2)
    ux = np.where(S > 1e-3, gx / np.maximum(S, 1e-3), 1.0)
    uy = np.where(S > 1e-3, gy / np.maximum(S, 1e-3), 0.0)
    D = []
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            jj, ii = cj + dj, ci + di
            dx, dy = X - SX[jj, ii], Y - SY[jj, ii]
            a = dx * ux + dy * uy                         # dọc hướng dốc
            c = -dx * uy + dy * ux
            D.append((np.hypot(2.2 * a, c), (K[jj, ii] - 1.0) * (gx * dx + gy * dy) + OFF[jj, ii] * (0.6 + 0.4 * S), jj * 1000 + ii))
    dist = np.stack([d[0] for d in D])
    dev = np.stack([d[1] for d in D])
    ids = np.stack([d[2] for d in D])
    o = np.argsort(dist, 0)
    d1 = np.take_along_axis(dist, o[:1], 0)[0]
    d2 = np.take_along_axis(dist, o[1:2], 0)[0]
    v1 = np.take_along_axis(dev, o[:1], 0)[0]
    v2 = np.take_along_axis(dev, o[1:2], 0)[0]
    t = 0.5 + 0.5 * _ss((d2 - d1) / 0.55)
    dv = np.clip(t * v1 + (1 - t) * v2, -2.6, 2.6)               # v3b: ±4 m tạo gai răng cưa mảnh trên viền núi
    amp = _ss((S - 0.3) / 0.6) * np.clip(0.55 + 0.9 * R, 0, 1.2) * facet_mask(X, Y)
    de = np.minimum(np.minimum(X + HALF, HALF - X), np.minimum(Y + HALF, HALF - Y))
    amp = amp * _ss(de / 0.8)                              # mép cắt sa bàn liền mạch
    Z = np.maximum(Zb + amp * dv, 3.0)
    return dict(xs=xs, X=X, Y=Y, Z=Z, Zb=Zb, S=S, R=R, amp=amp, cell=np.take_along_axis(ids, o[:1], 0)[0])


def rock_faces(Z, Zb, step, X=None, Y=None):
    """Phân vật liệu theo pháp tuyến (v3): mặt đứng hơn sườn trơn rõ rệt (bậc/khe giữa các tấm) hoặc rất dốc → đá; còn lại tuyết.
    Vệt tuyết bám trên bậc đá theo nhiễu (concept: tuyết bám cả vách). Trả mảng bool theo đỉnh lưới."""
    gy, gx = np.gradient(Z, step)
    nz = 1.0 / np.sqrt(1.0 + gx * gx + gy * gy)
    by, bx = np.gradient(Zb, step)
    nzb = 1.0 / np.sqrt(1.0 + bx * bx + by * by)
    rock = (nz < nzb - 0.13) | (nz < 0.17)          # v3a: mọi mặt dốc (nz < 0,3) là đá → đá 53 % vs concept 36 %
    if X is not None:
        n = fbm(X * 1.3 + Z * 0.5, Y * 1.3 - Z * 0.6, 7.7, 3, 0.25)
        rock &= ~(n > 0.32)
    return rock


# ---------------- bản đồ đá chiếu ngược concept ----------------
_RM = None


def rockmap():
    global _RM
    if _RM is None:
        _RM = np.load(ROCKMAP)
    return _RM


def concept_rock(P, zbuf=None, tol=1.2):
    """Điểm 3D (N, 3) → tỉ lệ đá 0..1 trong concept tại pixel chiếu; NaN nếu khuất (zbuf), ngoài ảnh hay pixel không biết."""
    P = np.asarray(P, float).reshape(-1, 3)
    uv = project(P)
    u = np.round(uv[:, 0]).astype(int)
    v = np.round(uv[:, 1]).astype(int)
    ok = (u >= 0) & (u < IMG) & (v >= 0) & (v < IMG)
    uc, vc = np.clip(u, 0, IMG - 1), np.clip(v, 0, IMG - 1)
    val = rockmap()[vc, uc].astype(float)
    ok &= val < 255
    if zbuf is not None:
        ok &= cam_depth(P) <= zbuf[vc, uc] + tol
    out = np.full(len(P), np.nan)
    out[ok] = val[ok] / 200.0
    return out


def zbuffer(X, Y, Z, splat=3):
    """Độ sâu camera nhỏ nhất theo pixel ảnh hero của lưới cao độ (splat ô vuông `splat` px)."""
    P = np.stack([np.ravel(X), np.ravel(Y), np.ravel(Z)], -1)
    uv = project(P)
    dep = cam_depth(P)
    zb = np.full((IMG, IMG), np.inf)
    u0 = np.round(uv[:, 0]).astype(int)
    v0 = np.round(uv[:, 1]).astype(int)
    for du in range(-(splat // 2), splat // 2 + 1):
        for dv in range(-(splat // 2), splat // 2 + 1):
            u, v = u0 + du, v0 + dv
            ok = (u >= 0) & (u < IMG) & (v >= 0) & (v < IMG)
            np.minimum.at(zb, (v[ok], u[ok]), dep[ok])
    return zb


def silhouette_top():
    """Đường viền trên của khối núi trong concept theo cột ảnh (v_top[u]) — chỉ để KIỂM, không kẹp địa hình."""
    import json
    return np.array(json.loads(Path(__file__).with_name("singularity_mount_meru_real_silhouette.json").read_text()), float)


if __name__ == "__main__":
    xs = np.linspace(-HALF, HALF, 161)
    X, Y = np.meshgrid(xs, xs)
    Z = terrain_z(X, Y)
    print(f"z ∈ [{Z.min():.1f}, {Z.max():.1f}] · sống nhánh {len(spurs())}")
    for nm, (px, py, pz) in (("đỉnh sau", PEAK_REAR), ("đỉnh trái", PEAK_LEFT)):
        print(nm, round(float(terrain_z(np.array(px), np.array(py))), 2), "/", pz)
    e = np.concatenate([Z[0], Z[-1], Z[:, 0], Z[:, -1]])
    print(f"mép sa bàn z ∈ [{e.min():.1f}, {e.max():.1f}], trung bình {e.mean():.1f}")
