"""
E5 `singularity-samos-olympus` — BỐ CỤC + ĐỊA HÌNH bản thật làm lại (Claude, 2026-12-04). Chỉ numpy, không bpy (test import được).

Khớp góc hero `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e5_olympus_samos_real_hero.jpg` (1024×1024).
Thế giới (Blender Z-up, mét): X phải (ngang mặt tiền đại điện, 0 = TRỤC ĐIỆN), Y vào sâu (trục điện), Z lên, y = 0 = mép trước sa bàn,
mặt biển z = 0. Mọi công trình thẳng trục X/Y (bài học "méo xẹo" 2026-12-04: không xoay kiến trúc so với khay).

Camera hero: giải từ 10 mốc (4 góc khay + 3 cột đại điện + tâm khảm + mép đài phun), lệch ≤ 9 px:
az −52,93° · el 28,0° · cách 169,2 m · ống 81,9 mm · đích (−6,47; 39,16; 10).
Cao độ suy từ vách đứng + ràng buộc cầu thang (chân thang giữa phải sau mép vòng cột ≥ 1 m): sân/rotunda 13,0 · thềm trước điện 22,75 ·
bệ đại điện 26,5 (trục điện x = −2,3) · bệ cổ thụ 24,0. Cột 6,2 m, đỉnh mái 36,8, đỉnh vòm vàng ≈ 42,2; cổ thụ đỉnh ≈ 40,5.
"""

from __future__ import annotations

import math

import numpy as np

# ---------------- camera hero ----------------
CAM_P = (-52.93, 28.0, 169.23, 81.88, -6.47, 39.16)       # az°, el°, D, ống mm, đích x, y
W_IMG = H_IMG = 1024


def _cam():
    az, el, D, lens, tx, ty = CAM_P
    az, el = math.radians(az), math.radians(el)
    T = np.array([tx, ty, 10.0])
    C = T + D * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    f = lens / 36.0 * W_IMG
    fwd = (T - C) / np.linalg.norm(T - C)
    r = np.cross(fwd, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, fwd)
    return C, T, lens, f, fwd, r, u


CAM_LOC, CAM_TARGET, CAM_LENS, _F, _FWD, _R, _U = _cam()


def project(x, y, z):
    """Điểm thế giới → pixel concept (1024²)."""
    v = np.array([x, y, z], float) - CAM_LOC
    zc = v @ _FWD
    return np.array([W_IMG / 2 + _F * (v @ _R) / zc, H_IMG / 2 - _F * (v @ _U) / zc])


def backproject(u, v, z):
    """Pixel concept → (x, y) trên mặt phẳng cao độ z."""
    d = _FWD + _R * (u - W_IMG / 2) / _F - _U * (v - H_IMG / 2) / _F
    t = (z - CAM_LOC[2]) / d[2]
    return tuple(float(c) for c in (CAM_LOC + t * d)[:2])


# ---------------- khay ----------------
Z_SEA = 0.0
Z_WATER_BOT = -1.9
Z_TRAY_BOT = -2.9
TRAY = [(-12.15, 0.0), (9.05, 0.0), (22.1, 10.5), (22.1, 62.0), (14.0, 70.0), (-16.0, 70.0), (-24.25, 62.0), (-24.25, 12.1)]
X0, X1, Y0, Y1 = -24.25, 22.1, 0.0, 70.0

# ---------------- cao độ ----------------
Z_PLAZA = 13.0          # sân exedra + đài phun
Z_ROTUNDA = 13.0
Z_TERRACE = 22.75       # thềm trước đại điện (chân thang giữa, đỉnh thang trái)
Z_TEMPLE = 26.5         # bệ đại điện (mặt stylobate)
X_AX = -2.3             # trục điện (x)
Z_TREE = 24.0           # bệ cổ thụ

# ---------------- exedra (sân tròn + vòng cột hình C mở về phía trước) ----------------
PLAZA_C = (-0.3, 19.3)
PLAZA_R = 11.0                      # mép sân (cornice vàng)
LOBE_C, LOBE_R = (-0.4, 9.0), 4.3   # thùy đài phun: tâm bể đo trên concept (pixel 295,672 @ z 13,7 → −0,3; 8,9)
MOSAIC_R = 6.4                      # khảm Mặt Trời 16 tia
EX_R_OUT, EX_R_IN = 10.2, 6.7       # dải mái vòng cột
EX_R_COL = 7.5                      # tâm hàng cột
EX_A0, EX_A1 = math.radians(-31.0), math.radians(195.0)   # cung có mái: từ đầu phải qua phía sau tới đầu trái (226°); đầu trái cắt ngắn 18° để không đụng rotunda
EX_COL_H = 2.9                      # cột (thân + đầu cột)
EX_ROOF_Z = Z_PLAZA + 3.6           # mặt trên dải mái
N_EX_COLS = 26

EXIT_C, EXIT_R = (13.0, 16.0), 4.3      # thềm lối ra phía phải sân (chân thang phải bắt đầu ở đây)

# ---------------- rotunda (trái) ----------------
ROT_C = (-16.4, 21.0)               # dời 3,5 m ra trái–sau khỏi concept để không đụng vòng cột (anh bắt)
ROT_TERRACE_R = 6.8
ROT_DRUM_R = 4.5
ROT_Z0 = Z_ROTUNDA
ROT_LOWER_H = 4.9                   # tầng dưới (cửa vòm cuốn lưới vàng)
ROT_LEDGE_R = 5.0
ROT_UPPER_H = 2.2                   # tầng trên (cửa sổ vòm)
ROT_DOME_R = 4.3

# ---------------- đại điện ----------------
TEMPLE_NCOL_FRONT, TEMPLE_NCOL_SIDE = 6, 10
TEMPLE_COL_DX = 2.3                 # bước cột mặt trước (6 cột → 11,5 m)
TEMPLE_COL_DY = 2.14                # bước cột mặt hông (10 cột → 19,3 m)
TEMPLE_FRONT_Y = 36.3               # hàng cột mặt trước
TEMPLE_COL_H = 6.2
PODIUM = (X_AX - 7.4, 34.6, X_AX + 7.4, 57.5)    # x0, y0, x1, y1 (mặt stylobate z = Z_TEMPLE)
TEMPLE_ROOF_Z0, TEMPLE_RIDGE_Z = 34.6, 36.8   # mép mái / nóc

# ---------------- thang & hành lang ----------------
# (x giữa, y đầu thấp, z đầu thấp, y đầu cao, z đầu cao, bề rộng bậc)
STAIR_CENTRAL = dict(x=X_AX, y0=30.7, z0=22.75, y1=34.6, z1=26.5, w=7.6)       # thềm ban công trước điện → bệ đại điện
STAIR_LEFT = dict(x=-14.2, y0=26.9, z0=13.0, y1=42.8, z1=26.5, w=3.2)          # thềm rotunda (z=13) → lên thẳng hành lang hông trái đại điện (z=26,5, không dùng thang phụ)
STAIR_RIGHT = dict(x=13.0, y0=19.2, z0=13.0, y1=32.6, z1=24.0, w=3.2)          # thềm lối ra bên phải sân → chiếu nghỉ → thẳng vào sân cây cổ thụ
STAIR_TREE_SIDE = dict(y=38.8, x0=X_AX + 7.4, z0=26.5, x1=8.2, z1=24.0, w=4.8) # bậc thang hông phải đại điện (z=26,5) đi thẳng xuống sân cây thần (z=24)
TERRACE_24 = (X_AX - 7.8, 29.6, X_AX + 7.8, 35.2)    # khối thềm đối xứng trước đại điện z = 22,75 (x = -10,1 .. +5,5, tách sạch khỏi thang trái x = -14,2)
TERRACE_BALCONY_Y0 = 28.75                           # ban công đá đua ra trước 0,85 m (z = 22,75, có lan can nhìn xuống quảng trường)
LEFT_GALLERY = (-16.6, 42.3, X_AX - 7.4, 57.5)       # hành lang phẳng bên hông trái đại điện z = 26,5 đón thẳng đỉnh thang trái
APRON_R = (X_AX + 7.4, 34.6, 11.0, 57.5)             # thềm phải đại điện z = 24
LANDING_R = (8.8, 32.2, 16.2, 36.8)                  # chiếu nghỉ cuối thang phải z = 24: liền mặt sân cổ thụ
PLINTH_FRONT = (0.6, 0.3)                            # bậc chân bệ phía trước nhô 0,6 / 0,3 m
PLINTH_SIDE = (0.55, 0.28)                           # bậc chân bệ hai bên gọn
STATUE_POS = {"S1": (X_AX - 6.05, 32.35), "S2": (X_AX + 6.05, 32.35)}  # chính giữa hai cánh ban công trước điện, đối xứng tuyệt đối qua trục thang giữa
STATUE_PED = 1.75                                    # cạnh bệ tượng
TALL_STANDS = []                                     # bỏ 3 cây đèn cao bên hông phải
GATE_COLS = [                                        # 2 trụ cột thắp lửa thu gọn đặt ngay điểm kết thúc hai má thang phải
    (STAIR_RIGHT["x"] - (STAIR_RIGHT["w"] / 2 + 0.31), STAIR_RIGHT["y1"] + 0.36),
    (STAIR_RIGHT["x"] + (STAIR_RIGHT["w"] / 2 + 0.31), STAIR_RIGHT["y1"] + 0.36),
]
GATE_COL_H = 2.85
GATE_COL_R = 0.31

# ---------------- bệ cổ thụ (phải) ----------------
TREE_C, TREE_R = (14.8, 43.0), 6.95
TREE_DRUM_H = 0.0                                    # mặt sàn sân tròn liền chiếu nghỉ z = 24
TREE_BASE_C, TREE_ROCK_R = (14.8, 43.0), 4.42        # bệ đá 2 tầng cao ~1,86 m đặt đúng tâm sân tròn, cổ thụ thẳng đứng chính giữa bệ

# ---------------- thuyền trireme ----------------
SHIP_BOW, SHIP_STERN = (5.5, 2.5), (13.64, 7.2)
SHIP_LEN = 9.4

# ---------------- chân vách chạm nước (chiếu ngược pixel, z = 0) ----------------
FOOT = [(-24.25, 11.0), (-19.6, 9.5), (-14.5, 9.3), (-11.1, 8.2), (-5.9, 7.2), (-3.5, 5.6), (-0.8, 4.8), (0.4, 5.3),
        (1.7, 6.3), (2.8, 7.8), (6.1, 10.8), (8.9, 12.4), (11.7, 13.9), (12.5, 15.4), (12.4, 17.7), (13.9, 17.8),
        (14.8, 19.2), (16.6, 22.2), (18.8, 25.9), (21.4, 29.2), (22.1, 31.0)]


# ---------------- hình học 2D ----------------
def in_poly(x, y, poly):
    """Điểm trong đa giác (mảng numpy), ray casting."""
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


def dist_poly(x, y, poly):
    """Khoảng cách tới đa giác (0 bên trong)."""
    d = np.full(np.shape(x), 1e9)
    n = len(poly)
    for i in range(n):
        d = np.minimum(d, dist_seg(x, y, poly[i], poly[(i + 1) % n])[0])
    return np.where(in_poly(x, y, poly), 0.0, d)


def rect_poly(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def disc_poly(c, r, n=48):
    return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def fbm(x, y, seed=0, oct_=4, base=0.2):
    """Nhiễu giá trị mượt (tổng sin tần số/pha ngẫu nhiên), ~[-1, 1]."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(x, float)
    amp, tot = 1.0, 0.0
    for k in range(oct_):
        f = base * (2.1 ** k)
        for _ in range(3):
            a = rng.uniform(0, 2 * math.pi)
            ph = rng.uniform(0, 2 * math.pi)
            out += amp * np.sin(f * (x * math.cos(a) + y * math.sin(a)) + ph)
            tot += amp
        amp *= 0.55
    return out / tot * 1.6


# ---------------- địa hình ----------------
# vùng cao độ: (tên, loại, tham số, z, độ dốc chân vách m/m, vật liệu "sàn" hay None)
def _regions():
    foot_in = [(x, y) for x, y in FOOT]
    return [
        # khối núi nền (chân = đường chạm nước FOOT, nâng 9 m, dốc 3 m/m → chân cách đa giác 3 m)
        ("mass", "poly", _mass_poly(), 9.0, 3.0, None),
        ("right_body", "poly", [(19.0, 33.0), (20.3, 33.0), (20.3, 50), (19.0, 50)], 20.0, 2.8, None),
        ("plaza", "disc", (PLAZA_C, PLAZA_R), Z_PLAZA, 9.0, "floor"),
        ("lobe", "disc", (LOBE_C, LOBE_R), Z_PLAZA, 9.0, "floor"),
        ("rotunda", "disc", (ROT_C, ROT_TERRACE_R), Z_ROTUNDA, 9.0, "floor"),
        ("terrace24", "poly", rect_poly(*TERRACE_24), Z_TERRACE, 2.6, "floor", 9.0),
        ("left_gallery", "poly", rect_poly(*LEFT_GALLERY), Z_TEMPLE, 3.6, "floor"),
        ("apron_r", "poly", rect_poly(*APRON_R), Z_TREE, 4.0, "floor"),
        ("landing_r", "poly", rect_poly(*LANDING_R), Z_TREE, 4.0, "floor"),
        ("exit", "disc", (EXIT_C, EXIT_R), Z_PLAZA, 9.0, "floor"),
        ("podium", "poly", rect_poly(*PODIUM), Z_TEMPLE, 9.0, "floor"),
        ("tree", "disc", (TREE_C, TREE_R), Z_TREE, 4.0, "floor"),
    ]


def _mass_poly():
    """Khối núi nền: chân = FOOT (trước), 3 cạnh sau/trái/phải thụt vào ≥ 4 m so với mép khay để chân núi chạm nước (không cắt phẳng ở mép)."""
    pts = [(x, y + 3.0) for x, y in FOOT[1:-3]]
    pts = [(-20.0, 13.0)] + pts
    return pts + [(19.3, 33.0), (19.3, 60.0), (14.5, 65.5), (-15.0, 65.5), (-20.0, 60.0)]


RIDGES = [  # sườn nghiêng tuyến tính (x, y0, z0, y1, z1, nửa rộng, dốc chân): lưng núi hạ dần ra mép sau
    ("rear_slope", -1.0, 54.0, 21.0, 63.5, 7.0, 13.0, 1.8),
]

STRIPS = [  # thang: dải tuyến tính (x, y0, z0, y1, z1, nửa rộng ép phẳng)
    ("stair_c", STAIR_CENTRAL["x"], STAIR_CENTRAL["y0"], STAIR_CENTRAL["z0"], STAIR_CENTRAL["y1"], STAIR_CENTRAL["z1"], STAIR_CENTRAL["w"] / 2 + 0.7),
    ("stair_l", STAIR_LEFT["x"], STAIR_LEFT["y0"], STAIR_LEFT["z0"], STAIR_LEFT["y1"], STAIR_LEFT["z1"], STAIR_LEFT["w"] / 2 + 0.6),
    ("stair_r", STAIR_RIGHT["x"], STAIR_RIGHT["y0"], STAIR_RIGHT["z0"], STAIR_RIGHT["y1"], STAIR_RIGHT["z1"], STAIR_RIGHT["w"] / 2 + 0.6),
]


def macro_height(X, Y):
    """Cao độ vĩ mô: max các vùng (mỗi vùng = z − dốc × khoảng cách tới vùng). Trả (Z, mã vùng sàn)."""
    Z = np.full(X.shape, -9.0)
    floor = np.zeros(X.shape, bool)
    for reg in _regions():
        name, kind, par, z, m, flr = reg[:6]
        mf = reg[6] if len(reg) > 6 else None
        if kind == "disc":
            c, r = par
            d = np.maximum(np.hypot(X - c[0], Y - c[1]) - r, 0.0)
        else:
            d = dist_poly(X, Y, par)
        h = z - m * d
        if mf is not None:                      # vách trước (phía y nhỏ) dốc hơn các phía khác (chữ nhật)
            ys_ = [p_[1] for p_ in par]
            xs_ = [p_[0] for p_ in par]
            dyf = np.maximum(min(ys_) - Y, 0.0)
            dxs = np.maximum(np.maximum(min(xs_) - X, X - max(xs_)), 0.0)
            dyb = np.maximum(Y - max(ys_), 0.0)
            h = z - mf * dyf - m * np.hypot(dxs, dyb)
        if flr:
            floor |= (d <= 0.0) & (h >= Z - 1e-6)
        Z = np.maximum(Z, h)
    for name, x, ya, za, yb, zb, hw, m in RIDGES:
        dd, t = dist_seg(X, Y, (x, ya), (x, yb))
        z = za + (zb - za) * t
        d = np.maximum(dd - hw, 0.0)
        Z = np.maximum(Z, z - m * d)
    for name, x, ya, za, yb, zb, hw in STRIPS:
        t = np.clip((Y - ya) / (yb - ya), 0.0, 1.0)
        z = za + (zb - za) * t
        d = np.hypot(np.maximum(np.abs(X - x) - hw, 0.0), np.maximum(ya - Y, Y - yb).clip(0.0))
        h = z - (9.0 if name == "stair_c" else 4.0) * d
        Z = np.maximum(Z, h)
    return Z, floor


def voronoi_plates(X, Y, spacing=2.7, seed=5):
    """Mã tấm Voronoi + (lệch cao độ, nghiêng x, nghiêng y, tâm) mỗi tấm + `groove` (0..1, 1 = đúng đường nứt giữa 2 tấm)."""
    rng = np.random.default_rng(seed)
    gx = np.arange(X0 - spacing, X1 + 2 * spacing, spacing)
    gy = np.arange(Y0 - spacing, Y1 + 2 * spacing, spacing)
    S = np.array([(x + rng.uniform(-0.45, 0.45) * spacing, y + rng.uniform(-0.45, 0.45) * spacing) for x in gx for y in gy])
    pts = np.stack([X.ravel(), Y.ravel()], 1)
    N = len(pts)
    d1 = np.full(N, 1e9)
    d2 = np.full(N, 1e9)
    best = np.zeros(N, int)
    ar = np.arange(N)
    for i0 in range(0, len(S), 120):
        chunk = S[i0:i0 + 120]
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
    groove = np.clip(1.0 - g / 0.7, 0.0, 1.0) ** 1.4
    off = rng.normal(0, 1.0, len(S))
    tx = rng.normal(0, 0.22, len(S))
    ty = rng.normal(0, 0.22, len(S))
    return best.reshape(X.shape), off, tx, ty, S, groove.reshape(X.shape)


def terrain_grid(step=0.3):
    """Lưới cao độ KÍN: `Z` (cao độ cuối: vĩ mô + tấm đá), `floor` (ô sàn), `plate` (mã tấm), `cliff` (độ dốc)."""
    xs = np.arange(X0, X1 + 1e-6, step)
    ys = np.arange(Y0, Y1 + 1e-6, step)
    X, Y = np.meshgrid(xs, ys)
    Z0, floor = macro_height(X, Y)
    # độ dốc vĩ mô
    gy, gx = np.gradient(Z0, step)
    slope = np.hypot(gx, gy)
    plate, off, tx, ty, S, groove = voronoi_plates(X, Y)
    cx, cy = S[plate, 0], S[plate, 1]
    amp = np.clip((slope - 0.45) / 1.0, 0.0, 1.0)                  # chỉ nơi dốc mới có tấm lệch
    flat_keep = floor | (Z0 <= 0.05)
    dz = np.clip((off[plate] * 0.32 + tx[plate] * (X - cx) + ty[plate] * (Y - cy)) * amp, -0.9, 0.9)
    n1 = fbm(X, Y, 3, 4, 0.55) * 0.30 * np.clip(slope, 0, 1.2)     # nhiễu mịn trên dốc
    macro = fbm(X, Y, 11, 3, 0.20) * 1.5 * np.clip((Z0 - 2.0) / 6.0, 0, 1)    # gò đồi vĩ mô trên khối núi
    gr_amp = np.clip((slope - 0.25) / 0.8, 0.0, 1.0)
    Z = np.where(flat_keep, Z0, Z0 + dz + n1 + macro - 0.55 * groove * gr_amp)
    Z = np.where(Z0 <= 0.05, np.minimum(Z0, Z), Z)
    # giữ trong khay (lùi 0,9 m cách mép) và chân vách tại mặt nước
    inside = in_poly(X, Y, TRAY)
    edge_d = _edge_dist(X, Y)
    Z = np.where(inside & (edge_d > 0.9), Z, np.where(inside, np.minimum(Z, np.maximum(Z * (edge_d / 0.9), 0.0)), 0.0))
    for name, x, ya, za, yb, zb, hw in STRIPS:                      # lòng thang: thấp hơn mặt bậc 0,3 m để bậc đá lộ ra
        t = np.clip((Y - ya) / (yb - ya), 0.0, 1.0)
        core = (np.abs(X - x) <= hw) & (Y >= ya) & (Y <= yb)
        Z = np.where(core, za + (zb - za) * t - 0.3, Z)
    Z = np.where(Z < 0.04, 0.0, Z)
    tone = fbm(X * 0.7 + Z * 1.1, Y * 0.7 - Z * 0.9, 21, 3, 0.2)                                  # nhiễu thấp tần → mảng kem/trắng liền
    return dict(xs=xs, ys=ys, X=X, Y=Y, Z=Z, Z0=Z0, floor=floor, plate=plate, slope=slope, tone=tone, groove=groove * np.clip((slope - 0.25) / 0.8, 0.0, 1.0))


def _edge_dist(X, Y):
    d = np.full(X.shape, 1e9)
    n = len(TRAY)
    for i in range(n):
        d = np.minimum(d, dist_seg(X, Y, TRAY[i], TRAY[(i + 1) % n])[0])
    return d


# ---------------- đồ thị đi bộ (anh 2026-12-04: "người ta sử dụng cầu thang đó thế nào?") ----------------
WALK_STEP = 0.25
WALK_CLEAR = 0.45          # nửa bề rộng người đi (m): ô sát vật cản trong 0,45 m không đi được


def _grid(step=WALK_STEP):
    xs = np.arange(X0, X1 + 1e-6, step)
    ys = np.arange(Y0, Y1 + 1e-6, step)
    X, Y = np.meshgrid(xs, ys)
    return xs, ys, X, Y


def walk_regions(step=WALK_STEP):
    """Các vùng đi được (mặt phẳng cao độ z) + vật cản chân đế. Trả (X, Y, {tên: (z, mask)}, mask_vật_cản_theo_vùng)."""
    xs, ys, X, Y = _grid(step)
    disc = lambda c, r: np.hypot(X - c[0], Y - c[1]) <= r        # noqa: E731
    rect = lambda r_: (X >= r_[0]) & (X <= r_[2]) & (Y >= r_[1]) & (Y <= r_[3])   # noqa: E731
    px0, py0, px1, py1 = PODIUM
    fa, _ = PLINTH_FRONT
    sa, _ = PLINTH_SIDE
    pod_core = (X >= px0 - sa) & (X <= px1 + sa) & (Y >= py0 - fa) & (Y <= py1 + sa)
    lg_mask = rect(LEFT_GALLERY)
    pod_foot = pod_core | lg_mask
    terrace_full = (X >= TERRACE_24[0]) & (X <= TERRACE_24[2]) & (Y >= TERRACE_BALCONY_Y0) & (Y <= TERRACE_24[3])
    R = {
        "plaza": (Z_PLAZA, disc(PLAZA_C, PLAZA_R) | disc(LOBE_C, LOBE_R)),
        "rotunda": (Z_ROTUNDA, disc(ROT_C, ROT_TERRACE_R)),
        "exit": (Z_PLAZA, disc(EXIT_C, EXIT_R)),
        "terrace": (Z_TERRACE, terrace_full & ~pod_foot),
        "podium": (Z_TEMPLE, pod_foot),
        "apron": (Z_TREE, (rect(APRON_R) | rect(LANDING_R)) & ~pod_foot),
        "tree": (Z_TREE, disc(TREE_C, TREE_R)),
    }
    for key, sp in (("central", STAIR_CENTRAL), ("left", STAIR_LEFT), ("right", STAIR_RIGHT)):
        R["stair_" + key] = (None, (X >= sp["x"] - sp["w"] / 2) & (X <= sp["x"] + sp["w"] / 2) & (Y >= sp["y0"]) & (Y <= sp["y1"]))
    ts = STAIR_TREE_SIDE
    R["stair_tree_side"] = (None, (X >= ts["x0"]) & (X <= ts["x1"]) & (Y >= ts["y"] - ts["w"] / 2) & (Y <= ts["y"] + ts["w"] / 2))
    # vật cản (cạnh/đĩa) — chỉ trừ vào vùng chứa nó
    obs = np.zeros(X.shape, bool)
    for nm, (x, y) in STATUE_POS.items():
        h = STATUE_PED / 2 + 0.1
        obs |= (np.abs(X - x) <= h) & (np.abs(Y - y) <= h)
    for x, y in TALL_STANDS:
        obs |= disc((x, y), 0.8)
    for x, y in GATE_COLS:
        obs |= disc((x, y), 0.55)
    ex, ey = PLAZA_C
    for k in range(N_EX_COLS):
        a = EX_A0 + (EX_A1 - EX_A0) * k / (N_EX_COLS - 1)
        obs |= disc((ex + EX_R_COL * math.cos(a), ey + EX_R_COL * math.sin(a)), 0.4)
    obs |= disc(ROT_C, ROT_DRUM_R + 0.5)
    obs |= disc(LOBE_C, 3.75)
    obs |= disc(TREE_BASE_C, TREE_ROCK_R)
    xs_ = [X_AX + (i - (TEMPLE_NCOL_FRONT - 1) / 2) * TEMPLE_COL_DX for i in range(TEMPLE_NCOL_FRONT)]
    ys_ = [TEMPLE_FRONT_Y + j * TEMPLE_COL_DY for j in range(TEMPLE_NCOL_SIDE)]
    for x in xs_:
        for y in (ys_[0], ys_[-1]):
            obs |= disc((x, y), 0.58)
    for y in ys_[1:-1]:
        for x in (xs_[0], xs_[-1]):
            obs |= disc((x, y), 0.58)
    obs |= (X >= X_AX - 3.9) & (X <= X_AX + 3.9) & (Y >= ys_[0] + 2.6) & (Y <= ys_[-1] - 2.6)   # cella
    return X, Y, R, obs


def _dilate(mask, r):
    out = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out |= np.roll(mask, (dy, dx), (0, 1))
    return out


def _components(mask):
    from collections import deque
    lab = np.zeros(mask.shape, int)
    n = 0
    H, W = mask.shape
    for j0 in range(H):
        for i0 in range(W):
            if mask[j0, i0] and not lab[j0, i0]:
                n += 1
                dq = deque([(j0, i0)])
                lab[j0, i0] = n
                while dq:
                    j, i = dq.popleft()
                    for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        jj, ii = j + dj, i + di
                        if 0 <= jj < H and 0 <= ii < W and mask[jj, ii] and not lab[jj, ii]:
                            lab[jj, ii] = n
                            dq.append((jj, ii))
    return lab, n


def walk_graph():
    """Đồ thị liên thông: nút = (vùng, thành phần liên thông sau khi trừ vật cản và chừa 0,45 m); cạnh = (a) hai vùng cùng mặt phẳng chạm nhau,
    (b) thang nối chân thang ↔ vùng cùng cao độ, đỉnh thang ↔ vùng cùng cao độ (≤ 1,0 m tới đầu thang). Trả dict hữu ích cho test."""
    X, Y, R, obs = walk_regions()
    step = WALK_STEP
    bad = _dilate(obs, int(round(WALK_CLEAR / step)))
    comp = {}
    labs = {}
    for k, (z, m) in R.items():
        mk = m & ~bad
        # mép vùng: đi được cả sát mép (không lùi 0,45 m khỏi mép sàn) — chỉ trừ vật cản
        lab, n = _components(mk)
        labs[k] = lab
        for c in range(1, n + 1):
            comp[(k, c)] = int((lab == c).sum())
    def comp_at(k, x, y, r=1.0):
        lab = labs[k]
        d = np.hypot(X - x, Y - y)
        cand = np.where((lab > 0) & (d <= r), d, 1e9)
        if cand.min() > 1e8:
            return None
        j, i = np.unravel_index(np.argmin(cand), cand.shape)
        return (k, int(lab[j, i]))
    edges = set()
    same_level = [("plaza", "rotunda"), ("plaza", "exit"), ("apron", "tree")]
    for a, b in same_level:
        la, lb = labs[a], labs[b]
        da = _dilate(la > 0, 1)
        touch = da & (lb > 0)
        for c in np.unique(lb[touch]):
            for c2 in np.unique(la[_dilate(lb == c, 1) & (la > 0)]):
                edges.add(((a, int(c2)), (b, int(c))))
    stairs = {
        "central": (STAIR_CENTRAL, "terrace", "podium"),
        "left": (STAIR_LEFT, "rotunda", "podium"),
        "right": (STAIR_RIGHT, "exit", "apron"),
    }
    ends = {}
    for key, (sp, rb, rt) in stairs.items():
        sk = "stair_" + key
        s_bot = comp_at(sk, sp["x"], sp["y0"] + 0.4)
        s_top = comp_at(sk, sp["x"], sp["y1"] - 0.4)
        r_bot = comp_at(rb, sp["x"], sp["y0"], 1.4)
        r_top = comp_at(rt, sp["x"], sp["y1"], 1.4)
        ends[key] = dict(stair_bottom=s_bot, stair_top=s_top, region_bottom=r_bot, region_top=r_top)
        for a, b in ((s_bot, r_bot), (s_top, r_top), (s_bot, s_top)):
            if a and b:
                edges.add((a, b))
    # thang ngang hông phải đại điện (x0 cao z=26,5 → x1 thấp z=24,0 xuống sân cây thần)
    ts = STAIR_TREE_SIDE
    s_top_t = comp_at("stair_tree_side", ts["x0"] + 0.4, ts["y"])
    s_bot_t = comp_at("stair_tree_side", ts["x1"] - 0.4, ts["y"])
    r_top_t = comp_at("podium", ts["x0"], ts["y"], 1.6)
    r_bot_t = comp_at("apron", ts["x1"], ts["y"], 1.6)
    ends["tree_side"] = dict(stair_bottom=s_bot_t, stair_top=s_top_t, region_bottom=r_bot_t, region_top=r_top_t)
    for a, b in ((s_bot_t, r_bot_t), (s_top_t, r_top_t), (s_bot_t, s_top_t)):
        if a and b:
            edges.add((a, b))
    return dict(X=X, Y=Y, R=R, labs=labs, comp=comp, edges=edges, ends=ends, comp_at=comp_at)


def reachable(graph, start):
    adj = {}
    for a, b in graph["edges"]:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    seen, stack = {start}, [start]
    while stack:
        n = stack.pop()
        for m in adj.get(n, ()):
            if m not in seen:
                seen.add(m)
                stack.append(m)
    return seen
