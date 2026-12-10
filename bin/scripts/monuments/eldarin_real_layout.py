r"""A2 `eldarin-sanctuary-village` bản thật — bố cục thuần numpy (không bpy), dùng chung cho module dựng, test và công cụ so ảnh.

Bố cục cải tiến tự nhiên (v2 2026-12-05):
- Gò cao nguyên gốc cây mở rộng ôm trọn chân rễ 360°;
- Thềm Cổng vòm (z=10,5 m tại cổng) vuốt liền êm 3,5° sang Thềm giữa (z=11,0 m) tại ngã ba bo tròn tự nhiên (không còn bậc phụ cắt ngang);
- Một nhịp cầu thang đá sườn đồi duy nhất (`STAIRS_MAIN`, dốc 31,0°) nối mượt từ đường làng lên ngã ba Thềm giữa + bậc đá xuống bến gỗ (`STAIRS_DOCK`).
"""

from __future__ import annotations

import math

import numpy as np

HALF = 20.0
Z_BOTTOM = -2.85
Z_BED, Z_WATER = -2.2, 0.0
Z_STREAM, Z_STREAM_BED = 10.0, 9.2
Z_MID, Z_ARCH, Z_PLATEAU = 11.0, 10.5, 16.0
Z_LANDING = 5.95            # cao độ chân nhịp cầu thang đá sườn đồi (dốc êm 30,7°)
Z_DOCK = 0.80

CAM_LOC = np.array([97.7414, -115.5241, 61.8598])
CAM_TARGET = np.array([-1.6796, 1.331, 14.8627])
LENS = 90.0
IMG = 1024

TREE_BASE = (-4.0, 12.0, 19.5)
STAIRS_MAIN = dict(p0=(-9.85, -2.80), p1=(-3.45, 2.70), z0=Z_LANDING, z1=Z_MID, w=2.30, n=22)
STAIRS_DOCK = dict(p0=(2.10, -9.20), p1=(5.58, -9.60), z0=2.72, z1=Z_DOCK, w=2.00, n=9)

STAIRS_X0, STAIRS_X1, STAIRS_Y, STAIRS_HALF_W = STAIRS_MAIN["p0"][0], STAIRS_MAIN["p1"][0], 0.3, 1.18

POLY_LAKE = [(408, 886), (425, 862), (452, 850), (478, 838), (488, 812), (530, 800), (600, 795), (640, 782), (700, 778),
             (745, 790), (770, 805), (748, 830), (736, 856), (562, 948)]
POLY_LOW = [(75, 700), (88, 660), (150, 640), (230, 630), (290, 605), (330, 600), (380, 600), (420, 598), (445, 604),
            (500, 600), (525, 620), (545, 700), (560, 745), (600, 772), (640, 782), (600, 795), (530, 800), (488, 812),
            (478, 838), (452, 850), (425, 862), (400, 846), (330, 828), (230, 778), (160, 742), (100, 712)]
POLY_ARCH = [(285, 560), (283, 470), (300, 440), (440, 440), (470, 495), (500, 520), (500, 545), (470, 560), (420, 548),
             (380, 550), (330, 565)]
POLY_MID = [(470, 560), (500, 540), (560, 538), (620, 545), (630, 560), (630, 600), (610, 608), (560, 603), (500, 600),
            (480, 585)]
POLY_N4 = [(742, 632), (742, 600), (770, 585), (800, 560), (812, 530), (905, 520), (925, 560), (915, 572), (818, 612)]
STREAM_PATH = [(6.9, 17.2), (8.3, 12.0), (9.6, 7.5), (11.0, 4.0), (12.1, 1.4)]
STREAM_HALF_W = 1.9
LOWER_FALLS_Y = 4.85
POOL_C, POOL_R = (6.9, 16.6), 2.9
POLY_PLATEAU = [(430, 0), (980, 0), (980, 420), (880, 420), (840, 420), (800, 420), (760, 440), (720, 462), (650, 470),
                (560, 468), (470, 462), (440, 440), (430, 380)]


def _ss(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def z_low(x, y):
    """Thềm làng thoải êm 2,72 → 4,15 m ở sân làng, dâng mượt lên z=5,95 m tại chân nhịp cầu thang sườn đồi (-9,8; -2,4)."""
    s_left = _ss((-x - 0.65 * y - 6.0) / 22.0)
    lake = _ss((x - 3.2) / 4.8) * _ss((-y - 2.0) / 4.0)
    base = 2.75 - 1.35 * lake + 1.45 * s_left
    d_st = np.hypot(x - (-9.9), y - (-2.4))
    hill = _ss((8.6 - d_st) / 6.4)
    return base * (1.0 - hill) + Z_LANDING * hill


def z_arch(x, y):
    """Thềm Cổng vòm: giữ phẳng 10,50 m quanh chân cổng & bậc bán nguyệt (x <= -13), rồi dâng êm 3,5° lên 11,00 m nối liền Thềm giữa."""
    return Z_ARCH + (Z_MID - Z_ARCH) * _ss((x - (-13.2)) / 7.2)


def z_plateau_vis(x, y):
    """Hàm cao độ gốc dùng riêng khi chiếu ngược biên vùng plateau để ranh giới vách y >= 6,0 giữ nguyên tuyệt đối."""
    d = np.hypot(x - TREE_BASE[0], y - TREE_BASE[1])
    return Z_PLATEAU + (19.6 - Z_PLATEAU) * _ss((7.5 - d) / 6.0)


def z_plateau(x, y):
    """Gò đá rêu gốc cây mở rộng (bán kính 9,2 m) nâng đỡ tự nhiên trọn bộ rễ 360° mà không làm dịch biên vách."""
    d = np.hypot(x - TREE_BASE[0], y - TREE_BASE[1])
    undul = 0.18 * np.sin(0.55 * x + 0.4 * y) * _ss((9.0 - d) / 4.0)
    return Z_PLATEAU + (TREE_BASE[2] - Z_PLATEAU) * _ss((9.2 - d) / 7.4) + undul


REGIONS = [
    ("plateau", POLY_PLATEAU, z_plateau_vis, z_plateau),
    ("mid", POLY_MID, lambda x, y: np.full_like(x, Z_MID), lambda x, y: np.full_like(x, Z_MID)),
    ("n4", POLY_N4, lambda x, y: np.full_like(x, Z_MID), lambda x, y: np.full_like(x, Z_MID)),
    ("arch", POLY_ARCH, lambda x, y: np.full_like(x, Z_ARCH), z_arch),
    ("low", POLY_LOW, z_low, z_low),
    ("lake", POLY_LAKE, lambda x, y: np.full_like(x, Z_WATER), lambda x, y: np.full_like(x, Z_BED)),
]


def _basis():
    fwd = (CAM_TARGET - CAM_LOC) / np.linalg.norm(CAM_TARGET - CAM_LOC)
    r = np.cross(fwd, [0.0, 0.0, 1.0])
    r /= np.linalg.norm(r)
    return fwd, r, np.cross(r, fwd), LENS / 36.0 * IMG


def project(P):
    fwd, r, u, f = _basis()
    v = np.asarray(P, float) - CAM_LOC
    z = v @ fwd
    return np.stack([IMG / 2 + f * (v @ r) / z, IMG / 2 - f * (v @ u) / z], -1)


def on_plane(uv, axis, val):
    fwd, r, u, f = _basis()
    d = fwd * f + r * (uv[0] - IMG / 2) - u * (uv[1] - IMG / 2)
    d = d / np.linalg.norm(d)
    return CAM_LOC + (val - CAM_LOC[axis]) / d[axis] * d


def in_poly(pts, poly):
    x, y = pts[:, 0], pts[:, 1]
    inside = np.zeros(len(pts), bool)
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        cond = (y0 > y) != (y1 > y)
        xi = x0 + (y - y0) * (x1 - x0) / np.where(y1 == y0, 1e-9, (y1 - y0))
        inside ^= cond & (x < xi)
    return inside


def backproject_pixels(uv, zfun, z0, iters=4):
    fwd, r, u, f = _basis()
    d = fwd[None] * f + r[None] * (uv[:, :1] - IMG / 2) - u[None] * (uv[:, 1:2] - IMG / 2)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    z = np.full(len(uv), float(z0))
    for _ in range(iters):
        t = (z - CAM_LOC[2]) / d[:, 2]
        P = CAM_LOC[None] + t[:, None] * d
        z = zfun(P[:, 0], P[:, 1])
    t = (z - CAM_LOC[2]) / d[:, 2]
    return CAM_LOC[None] + t[:, None] * d


def densify(poly, step=2.0):
    out = []
    for i in range(len(poly)):
        a, b = np.array(poly[i], float), np.array(poly[(i + 1) % len(poly)], float)
        k = max(1, int(np.linalg.norm(b - a) / step))
        out += [a + (b - a) * t / k for t in range(k)]
    return np.array(out)


def footprint(poly, zvis):
    uv = densify(poly)
    P = backproject_pixels(uv, zvis, float(zvis(np.zeros(1), np.zeros(1))[0]))
    return P[:, :2]


def dist_to_path(x, y, path):
    d = np.full(np.shape(x), np.inf)
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        vx, vy = bx - ax, by - ay
        denom = max(1e-9, vx * vx + vy * vy)
        t = np.clip(((x - ax) * vx + (y - ay) * vy) / denom, 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * vx, y - ay - t * vy))
    return d


def catmull_rom_chain(ctrl, step=0.25):
    pts = [np.asarray(p, float) for p in ctrl]
    if len(pts) <= 2:
        a, b = pts[0], pts[-1]
        n = max(2, int(math.ceil(np.linalg.norm(b - a) / step)) + 1)
        return [tuple(map(float, a + (b - a) * (i / (n - 1)))) for i in range(n)]
    ext = [2 * pts[0] - pts[1]] + pts + [2 * pts[-1] - pts[-2]]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]

        def tj(ti, pa, pb):
            return ti + max(1e-3, float(np.linalg.norm(pb - pa)) ** 0.5)

        t0 = 0.0
        t1 = tj(t0, p0, p1)
        t2 = tj(t1, p1, p2)
        t3 = tj(t2, p2, p3)
        seg_len = float(np.linalg.norm(p2 - p1))
        k = max(3, int(math.ceil(seg_len / step)))
        for j in range(k):
            t = t1 + (t2 - t1) * (j / k)
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            c = (t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2
            out.append((float(c[0]), float(c[1])))
    out.append((float(pts[-1][0]), float(pts[-1][1])))
    return out


def _carve_stair_corridor(X, Y, Z, L, spec, recess=0.28, pad0=0.95, pad1=1.05, reg_idx=None):
    """Khoét rãnh dốc sườn đồi êm ái cho nhịp cầu thang đá tự nhiên, pha mượt 2 bên bờ cỏ."""
    x0, y0 = spec["p0"]
    x1, y1 = spec["p1"]
    z0, z1 = spec["z0"], spec["z1"]
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    nx, ny = -uy, ux
    s = (X - x0) * ux + (Y - y0) * uy
    o = np.abs((X - x0) * nx + (Y - y0) * ny)
    hw = spec["w"] / 2 + 0.28
    if pad0 > 0:
        m0 = (s >= -pad0 - 0.65) & (s <= -0.02) & (o <= hw + 0.65)
        ws = _ss((s[m0] - (-pad0 - 0.65)) / 0.65)
        wo = _ss((hw + 0.65 - o[m0]) / 0.55)
        w_b = ws * wo
        Z[m0] = Z[m0] * (1.0 - w_b) + z0 * w_b
        m0_core = (s >= -pad0 * 0.65) & (s <= -0.02) & (o <= hw + 0.22)
        Z[m0_core] = z0
        if reg_idx is not None:
            L[m0_core] = reg_idx
    if pad1 > 0:
        m1 = (s >= ln + 0.02) & (s <= ln + pad1 + 0.65) & (o <= hw + 0.65)
        ws = _ss((ln + pad1 + 0.65 - s[m1]) / 0.65)
        wo = _ss((hw + 0.65 - o[m1]) / 0.55)
        w_b = ws * wo
        Z[m1] = Z[m1] * (1.0 - w_b) + z1 * w_b
        m1_core = (s >= ln + 0.02) & (s <= ln + pad1 * 0.65) & (o <= hw + 0.22)
        Z[m1_core] = z1
        if reg_idx is not None:
            L[m1_core] = reg_idx
    m_ramp = (s > -0.02) & (s < ln + 0.02) & (o <= hw)
    t = np.clip(s / ln, 0.0, 1.0)
    Z[m_ramp] = z0 + (z1 - z0) * t[m_ramp] - recess
    if reg_idx is not None:
        L[m_ramp] = reg_idx


def heightfield(step=0.25):
    n = int(round(2 * HALF / step)) + 1
    xs = np.linspace(-HALF, HALF, n)
    X, Y = np.meshgrid(xs, xs)
    cells = np.stack([X.ravel(), Y.ravel()], -1)
    L = np.full(n * n, -1, int)
    for k in sorted(range(len(REGIONS)), key=lambda k: float(REGIONS[k][2](np.zeros(1), np.zeros(1))[0])):
        _name, poly, zvis, _zgeo = REGIONS[k]
        L[in_poly(cells, footprint(poly, zvis))] = k
    L = L.reshape(n, n)
    Z = np.full((n, n), np.nan)
    for k, (_name, _poly, _zvis, zgeo) in enumerate(REGIONS):
        m = L == k
        Z[m] = zgeo(X[m], Y[m])
    for _ in range(4 * n):
        miss = np.isnan(Z)
        if not miss.any():
            break
        P = np.pad(Z, 1, constant_values=np.nan)
        PL = np.pad(L, 1, constant_values=-1)
        cands = np.stack([P[:-2, 1:-1], P[2:, 1:-1], P[1:-1, :-2], P[1:-1, 2:]])
        lc = np.stack([PL[:-2, 1:-1], PL[2:, 1:-1], PL[1:-1, :-2], PL[1:-1, 2:]])
        best = np.where(np.isnan(cands), np.inf, cands)
        j = best.argmin(0)
        m = miss & np.isfinite(best.min(0))
        L[m] = np.take_along_axis(lc, j[None], 0)[0][m]
        for k, (_name, _poly, _zvis, zgeo) in enumerate(REGIONS):
            mk = m & (L == k)
            Z[mk] = zgeo(X[mk], Y[mk])

    low_k = region_index("low")
    mid_k = region_index("mid")
    arch_k = region_index("arch")
    lake_k = region_index("lake")

    shore = (L == lake_k) & (X > 18.6) & (Y > -4.2)
    Z[shore] = 1.2
    L[shore] = low_k

    # Nối liền dải thảm cỏ êm giữa Thềm Cổng vòm (arch 10,5 m) và Thềm Giữa (mid 11,0 m) tại y ∈ [3.6, 5.4], không để khe sụt hẹp
    plateau_k = region_index("plateau")
    m_bridge_meadow = (L != plateau_k) & (X >= -8.2) & (X <= -4.0) & (Y >= 3.5) & (Y <= 5.4)
    L[m_bridge_meadow] = arch_k
    m_blend_upper = ((L == arch_k) | (L == mid_k)) & (X >= -13.2) & (X <= -3.5) & (Y >= 2.0) & (Y <= 6.2)
    Z[m_blend_upper] = z_arch(X[m_blend_upper], Y[m_blend_upper])

    _carve_stair_corridor(X, Y, Z, L, STAIRS_MAIN, recess=0.28, pad0=1.00, pad1=1.10, reg_idx=mid_k)
    _carve_stair_corridor(X, Y, Z, L, STAIRS_DOCK, recess=0.24, pad0=0.80, pad1=0.30, reg_idx=low_k)

    ux_d, uy_d = 0.9936, -0.1129
    sd = (X - 5.55) * ux_d + (Y - (-9.60)) * uy_d
    od = np.abs(-(X - 5.55) * uy_d + (Y - (-9.60)) * ux_d)
    m_dock_pocket = (L == low_k) & (sd >= -0.05) & (sd <= 2.45) & (od <= 1.65)
    Z[m_dock_pocket] = 0.62

    ch = (dist_to_path(X, Y, STREAM_PATH) < STREAM_HALF_W) | (np.hypot(X - POOL_C[0], Y - POOL_C[1]) < POOL_R)
    ch &= (Z > Z_STREAM_BED) & (Y >= LOWER_FALLS_Y)
    Z[ch] = Z_STREAM_BED
    L[ch] = len(REGIONS)
    return xs, xs.copy(), Z, L


def region_index(name):
    return [r[0] for r in REGIONS].index(name)


def plan_poly(poly_uv, z):
    pts = [on_plane(p, 2, z)[:2] for p in poly_uv]
    return [(float(np.clip(px, -HALF, HALF)), float(np.clip(py, -HALF, HALF))) for px, py in pts]


if __name__ == "__main__":
    xs, ys, Z, L = heightfield()
    for k, (name, *_r) in enumerate(REGIONS):
        print(f"{name:8s} ô={int((L == k).sum()):6d} z∈[{np.nanmin(np.where(L == k, Z, np.nan)):.2f}, {np.nanmax(np.where(L == k, Z, np.nan)):.2f}]")
    print("chưa gán:", int(np.isnan(Z).sum()))
