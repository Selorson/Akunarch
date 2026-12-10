"""Sinh heightmap đại lục Akunalia (numpy thuần, tất định theo seed).

Thứ tự: nền lục địa + đồi -> núi phía bắc / cao nguyên -> khắc sông, nội hải -> mở biển trước
nhà ven biển -> đường đất (làm phẳng dọc tuyến) -> "ổ cắm" sa bàn (ưu tiên cao nhất, phẳng tuyệt đối
trong lòng đế để chôn vách cắt). Kết quả: world/data/heightmap_2m.npz (+ ảnh xem nhanh PNG 16-bit).

Chạy: python world_heightmap.py [--out <npz>]
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

import world_layout as L

SEED = 20261210
G_LIP = 1.15  # dốc tối đa mặt bắc sau giới hạn (49°)


# ---------- nhiễu ----------
# Lưới ngẫu nhiên neo theo toạ độ tuyệt đối của bản đồ 9x9 cũ (±1152 m), không theo mép lưới đang
# dựng: nới bản đồ (B0, ledger R38) thì địa hình trong vùng cũ giữ nguyên, phần ngoài lấy luồng ngẫu nhiên riêng.
LEGACY_HALF = 1152.0


def _lattice(cell: float, rng_seed: int, ox: int, oy: int, w: int, h: int) -> np.ndarray:
    lo = int(np.floor(-LEGACY_HALF / cell))
    lw = int(np.floor(LEGACY_HALF / cell)) - lo + 2
    legacy = np.random.default_rng(rng_seed).random((lw, lw)) * 2.0 - 1.0
    if ox >= lo and oy >= lo and ox + w <= lo + lw and oy + h <= lo + lw:
        return legacy[oy - lo : oy - lo + h, ox - lo : ox - lo + w]
    lat = np.random.default_rng(rng_seed + 7919).random((h, w)) * 2.0 - 1.0
    r0, r1 = max(oy, lo), min(oy + h, lo + lw)
    c0, c1 = max(ox, lo), min(ox + w, lo + lw)
    if r0 < r1 and c0 < c1:
        lat[r0 - oy : r1 - oy, c0 - ox : c1 - ox] = legacy[r0 - lo : r1 - lo, c0 - lo : c1 - lo]
    return lat


def _value_noise(xs: np.ndarray, ys: np.ndarray, cell: float, rng_seed: int) -> np.ndarray:
    gx, gy = xs / cell, ys / cell
    x0, y0 = np.floor(gx).astype(np.int64), np.floor(gy).astype(np.int64)
    fx, fy = gx - x0, gy - y0
    ox, oy = int(x0.min()), int(y0.min())
    w, h = int(x0.max()) - ox + 2, int(y0.max()) - oy + 2
    lat = _lattice(cell, rng_seed, ox, oy, w, h)
    ix, iy = x0 - ox, y0 - oy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = lat[iy, ix] + (lat[iy, ix + 1] - lat[iy, ix]) * sx
    b = lat[iy + 1, ix] + (lat[iy + 1, ix + 1] - lat[iy + 1, ix]) * sx
    return a + (b - a) * sy


def fbm(xs, ys, cell, octaves, seed, gain=0.5, ridged=False):
    total = np.zeros_like(xs)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        n = _value_noise(xs, ys, cell / (2**o), seed + o * 101)
        if ridged:
            n = 1.0 - np.abs(n)
            n = n * n
        total += n * amp
        norm += amp
        amp *= gain
    return total / norm


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def carve(H, floor, dist, reach):
    """Hạ địa hình xuống mặt khắc `floor` nhưng chỉ trong `reach` mét quanh vật thể (dist<=0 là lòng)."""
    w = 1.0 - smoothstep(reach * 0.6, reach, dist)
    return H + (np.minimum(H, floor) - H) * w


# ---------- hình học phụ ----------
def catmull_rom(points, step=4.0):
    """Đường cong qua các điểm (centripetal xấp xỉ bằng uniform đủ dùng cho tuyến địa hình)."""
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = (np.array(p, float) for p in pts[i - 1 : i + 3])
        seg = max(2, int(np.linalg.norm(p2 - p1) / step))
        for k in range(seg):
            t = k / seg
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(np.array(points[-1], float))
    return np.array(out)


def dist_to_polyline(X, Y, poly):
    """Khoảng cách tới đường gấp khúc + tham số t (0..1 theo chiều dài)."""
    best = np.full(X.shape, np.inf)
    best_t = np.zeros(X.shape)
    seglen = np.linalg.norm(np.diff(poly, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seglen)])
    total = cum[-1]
    for i in range(len(poly) - 1):
        ax, ay = poly[i]
        bx, by = poly[i + 1]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy or 1e-9
        u = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1)
        d = np.hypot(X - (ax + u * dx), Y - (ay + u * dy))
        m = d < best
        best[m] = d[m]
        best_t[m] = (cum[i] + u[m] * seglen[i]) / total
    return best, best_t


def socket_dist(h: L.House, X, Y, margin=4.0):
    """Khoảng cách Chebyshev (mét) ra ngoài viền đế đã quay; <=0 là trong lòng đế."""
    lx, ly = h.to_local(X, Y)
    hx, hy = h.half_xy
    qx, qy = np.abs(lx) - hx - margin, np.abs(ly) - hy - margin
    # chữ nhật bo tròn: bên ngoài là khoảng cách Euclid -> vành chuyển tiếp tròn, không thành miếng vuông
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)


def pool(H, X, Y, cx, cy, r, level, rim_w=10.0):
    """Hồ trên cao: lòng chảo dưới mực `level` trong bán kính r, bờ đắp cao hơn mặt nước 1,2 m thoải ra rim_w."""
    a, sd = 0.24 * r, SEED + 90 + int(abs(cx) + abs(cy)) % 97
    d = np.hypot(X - cx + a * fbm(X, Y, 0.7 * r, 2, sd), Y - cy + a * fbm(X, Y, 0.7 * r, 2, sd + 1))  # bờ méo, không tròn đều
    bowl = level - 0.4 - 2.6 * (1.0 - np.minimum(d / r, 1.0) ** 2)
    H = np.where(d < r, bowl, H)
    ring = (d >= r) & (d < r + rim_w)
    return np.where(ring, np.maximum(H, level + 0.2 + 1.0 * (1.0 - (d - r) / rim_w)), H)


def box_blur(A, r):
    """Trung bình trượt (2r+1)² bằng tổng tích luỹ, biên lặp mép."""
    out = A
    for ax in (0, 1):
        p = np.pad(out, [(r + 1, r) if a == ax else (0, 0) for a in (0, 1)], mode="edge")
        c = np.cumsum(p, axis=ax)
        out = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return out


def minplus(F, zone, grid_m, g, iters=400):
    """Bao Lipschitz dưới: F'(p) = min_q F(q) + g·|p−q| (chamfer 8 hướng), chỉ trên các hàng có `zone`.
    Với F = 0 ở biển / +big ở đất thì ra khoảng cách tới biển; với F = H thì ra địa hình bị giới hạn dốc ≤ g."""
    rows = np.where(zone.any(axis=1))[0]
    r0, r1 = rows.min(), rows.max() + 1
    big = 1e6
    D = np.array(F[r0:r1], dtype=np.float64)
    g = np.asarray(g, dtype=np.float64)
    g = g[r0:r1] if g.ndim == 2 else g  # dốc cho phép có thể thay đổi theo ô (tính tại ô đích)
    o, dg = g * grid_m, g * grid_m * math.sqrt(2)
    for _ in range(iters):
        p = np.pad(D, 1, constant_values=big)
        nd = np.minimum.reduce([D, p[:-2, 1:-1] + o, p[2:, 1:-1] + o, p[1:-1, :-2] + o, p[1:-1, 2:] + o,
                                p[:-2, :-2] + dg, p[:-2, 2:] + dg, p[2:, :-2] + dg, p[2:, 2:] + dg])
        if np.array_equal(nd, D):
            break
        D = nd
    out = np.array(F, dtype=np.float64)
    out[r0:r1] = D
    return out


def coast_distance(sea, zone, grid_m):
    """Khoảng cách (m) tới biển trong các hàng có `zone`; ngoài zone = +inf."""
    D = minplus(np.where(sea, 0.0, 1e6), zone, grid_m, 1.0)
    return np.where(zone, D, np.inf)


def dilate(m, k):
    out = m.copy()
    for _ in range(k):
        p = np.pad(out, 1, mode="edge")
        out = np.maximum.reduce([p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
    return out


def waterfall(H, X, Y, f: L.Waterfall, keep):
    """Mỏm đá nâng sau mép thác + hồ đầu nguồn + máng tràn + vách rơi thẳng + hồ dưới."""
    lx, ly = f.lip
    fx, fy = f.unit()
    u = (X - lx) * fx + (Y - ly) * fy  # <0 thượng lưu
    v = -(X - lx) * fy + (Y - ly) * fx
    seed = SEED + 60 + int(f.code[1:])
    # mỏm đá kéo dài ngược dòng (elip 1,6:1) để liền vào sườn phía sau, mặt mỏm dốc lên dần 0,3 vào trong
    dl = np.hypot((u + 0.8 * f.ledge_r) / 1.6, v) * (1 + 0.25 * fbm(X, Y, 30, 2, seed + 2))
    rock = f.top_z + 1.5 + 0.3 * np.maximum(-u - 2 * f.pool_r - 8.0, 0.0) + 2.5 * fbm(X, Y, 14, 3, seed, ridged=True)
    front = np.where(np.abs(v) < f.width / 2 + 4.0, u, u + 5.0 * fbm(X, Y, 20, 2, seed + 1))  # mép mỏm khúc khuỷu, riêng mép thác thẳng
    wl = (1.0 - smoothstep(f.ledge_r, f.ledge_r + 22.0, dl)) * (front < 1.0) * keep
    H = H + (np.maximum(H, rock) - H) * wl
    sx, sy = f.source
    H = pool(H, X, Y, sx, sy, f.pool_r, f.top_z)
    notch = (np.abs(v) < f.width / 2 + 0.5) & (u > -5.0) & (u <= 1.0)  # từ mép hồ nguồn (u = −4) tới mép thác
    H = np.where(notch, f.top_z - 0.5, H)
    plunge = 8.0 if f.lower is None else min(12.0, math.hypot(f.lower[0] - lx, f.lower[1] - ly))
    band = (u > 1.0) & (u <= plunge) & (np.abs(v) < f.width / 2 + 8.0)
    H = np.where(band, np.minimum(H, f.bottom_z - 1.0), H)
    if f.lower:
        H = pool(H, X, Y, f.lower[0], f.lower[1], f.lower[2], f.bottom_z)
        H = np.where(band, np.minimum(H, f.bottom_z - 1.0), H)
    return H


def _bilinear(H, x, y, grid_m):
    return sample({"h": H, "grid_m": grid_m, "half": L.HALF}, x, y)


def khu9_tunnel(H, X, Y, grid_m, houses):
    """Hầm Khu 9 (Q5). Sàn dốc thẳng từ mặt đất ở cửa hầm xuống sàn phòng E8B; đoạn đầu đất mỏng -> hào hở
    (khắc địa hình, tường chắn dựng trong Blender), từ cổng hầm trở đi là hành lang ngầm có đất phủ ≥ cover_min."""
    T = L.TUNNEL
    e8b = next(h for h in houses if h.code == "E8B")
    path = np.array(T["path"], float)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    total = float(seg.sum())
    s = np.arange(0.0, total + 1e-6, 2.0)
    if s[-1] < total:
        s = np.append(s, total)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    pts = np.stack([np.interp(s, cum, path[:, 0]), np.interp(s, cum, path[:, 1])], -1)
    H0 = H.copy()
    ground = np.array([_bilinear(H0, x, y, grid_m) for x, y in pts])
    floor = ground[0] + (e8b.base_z - ground[0]) * s / total
    roof = T["height"] + T["slab"] + T["cover_min"]
    portal = int(np.argmax(ground >= floor + roof))
    edge = T["half_w"] + T["wall"]
    if portal > 0:
        op = pts[: portal + 1]
        d, t = dist_to_polyline(X, Y, op)
        fl = np.interp(t * float(s[portal]), s[: portal + 1], floor[: portal + 1])
        before = t < 1.0 - 1e-6  # không khoét qua mặt cổng hầm (để lại mặt đất dựng đứng cho khung cổng)
        # đáy hào thấp hơn mặt sàn bê tông 0,25 m (lưới 2 m nội suy không đâm xuyên sàn)
        H = np.where(before & (d <= edge), fl - 0.25, np.where(before, np.minimum(H, fl - 0.25 + np.maximum(d - edge, 0.0) * 4.0), H))
    cv = pts[portal:]
    d, t = dist_to_polyline(X, Y, cv)
    fl = np.interp(s[portal] + t * (total - s[portal]), s[portal:], floor[portal:])
    w = (1.0 - smoothstep(edge + 2.0, edge + 12.0, d)) * (t > 1e-4)  # không lan ngược qua cổng hầm vào hào
    H = H + (np.maximum(H, fl + roof + 0.2) - H) * w
    wall_top = []
    for i, (x, y) in enumerate(pts[:portal]):
        a = np.arctan2(*(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])[::-1])
        nx, ny = -math.sin(a), math.cos(a)
        g = [_bilinear(H0, x + nx * o, y + ny * o, grid_m) for o in (-edge - 2, -edge, edge, edge + 2)]
        wall_top.append(round(max(g + [floor[i]]) + 0.3, 2))
    samples = [(round(float(x), 2), round(float(y), 2), round(float(f), 3), bool(i < portal)) for i, ((x, y), f) in enumerate(zip(pts, floor))]
    return H, {"samples": samples, "portal": portal, "wall_top": wall_top, **{k: T[k] for k in ("half_w", "wall", "height", "slab", "link", "chamber", "room_pad", "room_height")}, "room": {"center": (e8b.x, e8b.y), "half": e8b.half_xy, "floor": e8b.base_z}}


# ---------- dựng ----------
def build(grid_m: float = L.GRID_M, houses=None) -> dict:
    houses = houses or L.attach_bounds()
    n = int(round(2 * L.HALF / grid_m)) + 1
    axis = np.linspace(-L.HALF, L.HALF, n)
    X, Y = np.meshgrid(axis, axis[::-1])  # hàng 0 = bắc (ảnh nhìn từ trên)

    # 1) lục địa: elip méo + nhiễu bờ
    wx = X + 120 * fbm(X, Y, 480, 3, SEED + 1)
    wy = Y + 120 * fbm(X, Y, 480, 3, SEED + 2)
    ry = np.where(wy > 0, L.NORTH_COAST_RY, 950.0)  # Q6: đẩy bờ bắc ra xa để sườn băng có chỗ thoải
    rho = np.sqrt((wx / 960.0) ** 2 + (wy / ry) ** 2) + 0.10 * fbm(X, Y, 260, 5, SEED + 9)
    s = 1.0 - rho  # >0 đất liền
    # ép đất quanh mọi đế nổi trên mặt đất; nhà ven biển dùng bán kính méo nhiễu (bờ mũi đá tự nhiên, không bán nguyệt)
    warp_x = X + 34 * fbm(X, Y, 70, 3, SEED + 31)
    warp_y = Y + 34 * fbm(X, Y, 70, 3, SEED + 32)
    for hs in houses:
        if hs.kind in ("ground", "coastal"):
            r = math.hypot(*hs.half_xy) + 70
            if hs.kind == "coastal":
                dh = np.hypot(warp_x - hs.x, warp_y - hs.y) / (0.85 + 0.6 * fbm(X, Y, 120, 2, SEED + 33))
            else:
                dh = np.hypot(X - hs.x, Y - hs.y)
            # liên tục qua mép vòng (v1: nhảy 0 -> 0,02 tại dh = r = vách bán nguyệt 6 m ở E6/E8A)
            s = np.maximum(s, 0.1 - 0.112 * dh / r)
    land = smoothstep(0.0, 0.55, s)
    hills = fbm(X, Y, 260, 6, SEED + 3) + 0.6 * fbm(X, Y, 110, 4, SEED + 13, ridged=True) - 0.3
    # bờ liền mạch (không bậc 3,5 m ở mép biển): đất và biển gặp nhau ở +0,3 m
    H = np.where(s > 0, 0.3 + 1.7 * smoothstep(0.0, 0.03, s) + 48.0 * land + 34.0 * hills * smoothstep(0.0, 0.15, s), 0.3 - 31.8 * smoothstep(0.0, -0.12, s))

    # 2) núi phía bắc (ridged) + đỉnh Tabaoki + cao nguyên Eryndor phía đông
    inland = smoothstep(0.0, 0.16, s)  # núi/cao nguyên thoải dần ra bờ, không cắt vách đứng
    north = smoothstep(360, 700, Y) * smoothstep(-1000, -600, X) * smoothstep(1000, 700, X)
    ridge = fbm(X, Y, 340, 6, SEED + 4, ridged=True)
    H += north * (60 + 230 * ridge) * inland
    # 3 đỉnh lùi về nam 60–100 m so với v1 (Q6: chừa chỗ cho sườn băng thoải ra biển), vẫn đứng sau Zyberon/Meru
    for cx, cy, amp, sig in ((330, 770, 240, 120), (-360, 790, 190, 140), (40, 810, 150, 160)):
        H += amp * np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / (2 * sig * sig)) * inland
    H += 38 * np.exp(-((X - 560) ** 2 + (Y + 120) ** 2) / (2 * 260**2)) * inland  # cao nguyên đông
    H += 45 * np.exp(-((X + 220) ** 2 + (Y - 330) ** 2) / (2 * 190**2)) * inland  # cao nguyên ánh sáng
    # Q6: giới hạn dốc tính từ bờ biển nửa bắc — 200 m đầu là bờ băng ≤ 35°, lên cao ≤ 51°, không còn vách đứng
    D = coast_distance(H <= 0.3, Y > 380.0, grid_m)
    cap = np.where(D <= 200.0, 0.3 + 0.65 * D, 130.3 + 1.1 * (D - 200.0))
    wcap = smoothstep(480.0, 640.0, Y)
    H = H + (np.minimum(H, cap + 1.5 * fbm(X, Y, 40, 3, SEED + 7)) - H) * wcap
    # trần chỉ chặn độ cao; làm mịn dải 250–400 m ven bờ để nhiễu đồi không dựng vách nhỏ trên sườn băng
    wband = wcap * (1.0 - smoothstep(320.0, 450.0, D))
    H = H + (box_blur(box_blur(H, 6), 6) - H) * wband

    # 3) đại giang: thung lũng chữ V mềm, đáy dưới mực nước biển
    river = catmull_rom(L.RIVER, 6.0)
    d, t = dist_to_polyline(X, Y, river)
    half_w = 0.5 * (L.RIVER_WIDTH[0] + (L.RIVER_WIDTH[1] - L.RIVER_WIDTH[0]) * t) * (1 + 0.35 * fbm(X, Y, 90, 3, SEED + 11))
    bank = 0.16 + 0.12 * fbm(X, Y, 120, 3, SEED + 12)  # bờ dốc không đều
    bed = -3.0 + np.maximum(0.0, d - half_w) * (bank + 0.22 * smoothstep(20, 160, d - half_w))
    H = carve(H, bed, d - half_w, 170.0)
    # hồ nguồn
    dl = np.hypot(X - L.RIVER[0][0] + 22 * fbm(X, Y, 50, 2, SEED + 14), Y - L.RIVER[0][1] + 22 * fbm(X, Y, 50, 2, SEED + 15)) - 55
    H = carve(H, -3.0 + np.maximum(0, dl) * 0.35, dl, 140.0)

    # 4) nội hải bán nguyệt
    ox, oy, orad = L.CRESCENT["outer"]
    ix, iy, irad = L.CRESCENT["inner"]
    din = orad - np.hypot(X - ox, Y - oy)  # >0 trong đĩa lớn
    dout = np.hypot(X - ix, Y - iy) - irad  # >0 ngoài đĩa nhỏ
    inside = np.minimum(din, dout)
    H = carve(H, -4.0 + np.maximum(0, -inside) * 0.18, -inside, 150.0)

    # 5) vịnh trước mặt các nhà ven biển (Q2): miệng vịnh lệch + bờ méo nhiễu + bãi thoải, không còn nêm/bán nguyệt đều
    n_bay = fbm(X, Y, 55, 3, SEED + 40)
    n_bay2 = fbm(X, Y, 140, 2, SEED + 41)
    for k, hs in enumerate(houses):
        if hs.kind != "coastal":
            continue
        lx, ly = hs.to_local(X, Y)
        hx, hy = hs.half_xy
        fwd = -ly - hy  # mét tính từ mép trước của đế
        skew = 0.45 if k % 2 else -0.45  # mỗi vịnh mở lệch về một phía
        lateral = np.abs(lx + skew * np.maximum(fwd, 0.0)) - hx
        lim = 0.35 * hx + 30.0 + 0.75 * np.maximum(fwd, 0.0) + 45.0 * n_bay2 + 18.0 * n_bay
        q = np.minimum(fwd - 3.0 - 6.0 * n_bay, lim - lateral)  # độ sâu vào trong lòng vịnh (m)
        shore = np.maximum(-4.0 - 0.04 * fwd, 1.2 - 0.32 * q)  # bãi dốc ~18°, tới đáy vịnh
        wr = 1.0 - smoothstep(200.0, 260.0, np.hypot(X - hs.x, Y - hs.y))  # liên tục, không mặt nạ cứng
        H = H + (np.minimum(H, shore) - H) * wr
        # mũi đất đá cong ôm một bên vịnh (bên ngược phía miệng lệch) -> vịnh kín một phía, bờ không đối xứng
        side = -1.0 if skew > 0 else 1.0
        # mũi rộng gắn liền đất bên cạnh nhà, thon dần ra mũi, cong nhẹ vào trong
        arm_l = [(side * (hx + 26), -hy + 30), (side * (hx + 44), -hy - 25), (side * (hx + 30), -hy - 78)]
        a = math.radians(hs.rot_deg)
        arm = catmull_rom([(hs.x + px * math.cos(a) - py * math.sin(a), hs.y + px * math.sin(a) + py * math.cos(a)) for px, py in arm_l], 3.0)
        da, ta = dist_to_polyline(X, Y, arm)
        wa = (36.0 - 22.0 * ta) * (1 + 0.3 * n_bay)
        top = (10.0 - 7.0 * ta) * (1 + 0.35 * n_bay2) + 2.0 * fbm(X, Y, 24, 2, SEED + 44, ridged=True)
        crest = top - 0.75 * np.maximum(da - 0.3 * wa, 0.0)  # sống mũi phẳng, sườn đều ~37° (bậc ≤ 1,5 m/ô + nhiễu)
        H = np.where(da < wa + 30.0, np.maximum(H, crest), H)

    # 5b) lòng chảo + hồ núi dưới Quần Đảo Bay (Q3)
    for hs in houses:
        if hs.kind != "floating":
            continue
        lx, ly = hs.to_local(X, Y)
        hx, hy = hs.half_xy
        sdb = np.hypot(np.maximum(np.abs(lx) - hx - 6.0, 0), np.maximum(np.abs(ly) - hy - 6.0, 0))
        wb = 1.0 - smoothstep(0.0, 22.0, sdb)
        H = H + (np.minimum(H, L.A5_BASIN_Z) - H) * wb
    tx, ty, tr = L.A5_TARN
    H = pool(H, X, Y, tx, ty, tr, L.A5_TARN_LEVEL)

    # 6) đường đất
    road_w = np.zeros_like(H)
    road_h = np.zeros_like(H)
    bridges = []
    by = {hs.code: hs for hs in houses}
    for a, b in L.ROADS:
        ha, hb = by[a], by[b]
        p0, p1 = np.array([ha.x, ha.y]), np.array([hb.x, hb.y])
        mid = (p0 + p1) / 2 + np.array([-(p1 - p0)[1], (p1 - p0)[0]]) * 0.12 * math.sin(sum(map(ord, a + b)) % 7)
        path = catmull_rom([tuple(p0), tuple(mid), tuple(p1)], 4.0)
        keep = np.ones(len(path), bool)
        for hs in (ha, hb):
            keep &= socket_dist(hs, path[:, 0], path[:, 1], margin=2.0) > 0
        path = path[keep]
        if len(path) < 3:
            continue
        ii = np.clip(((L.HALF - path[:, 1]) / grid_m).round().astype(int), 0, n - 1)
        jj = np.clip(((path[:, 0] + L.HALF) / grid_m).round().astype(int), 0, n - 1)
        raw = H[ii, jj]
        k = 9
        sm = np.convolve(np.pad(raw, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="same")[k:-k]
        over_water = raw < 0.8
        # chỗ trũng ngắn (< 4 mẫu = 16 m) không phải sông/hồ -> san đường bình thường, không dựng cầu
        edges = np.flatnonzero(np.diff(np.concatenate([[0], over_water.astype(int), [0]])))
        for a0, a1 in zip(edges[::2], edges[1::2]):
            if a1 - a0 < 4:
                over_water[a0:a1] = False
        if over_water.any():
            idx = np.where(over_water)[0]
            bridges.append({"road": f"{a}-{b}", "from": path[idx[0]].round(1).tolist(), "to": path[idx[-1]].round(1).tolist(), "len_m": float(round(len(idx) * 4.0, 1))})
        sm = np.maximum(sm, 1.2)
        rad = int(10 / grid_m) + 1
        for (px, py), hgt, wet in zip(path, sm, over_water):
            if wet:
                continue
            ci, cj = int(round((L.HALF - py) / grid_m)), int(round((px + L.HALF) / grid_m))
            i0, i1, j0, j1 = max(0, ci - rad), min(n, ci + rad + 1), max(0, cj - rad), min(n, cj + rad + 1)
            dd = np.hypot(X[i0:i1, j0:j1] - px, Y[i0:i1, j0:j1] - py)
            w = 1.0 - smoothstep(3.0, 10.0, dd)
            upd = w > road_w[i0:i1, j0:j1]
            road_w[i0:i1, j0:j1] = np.where(upd, w, road_w[i0:i1, j0:j1])
            road_h[i0:i1, j0:j1] = np.where(upd, hgt, road_h[i0:i1, j0:j1])
    H = H + (road_h - H) * road_w
    road_mask = smoothstep(0.55, 0.9, road_w)

    # 7) ổ cắm sa bàn: lòng đế phẳng tuyệt đối = base_z, vành chuyển tiếp mượt
    mound_snow = np.zeros_like(H)
    for hs in houses:
        if hs.kind not in ("ground", "coastal"):
            continue
        sd = socket_dist(hs, X, Y)
        jitter = hs.pad_falloff * (1 + 0.45 * fbm(X, Y, 45, 3, SEED + 21))
        w = 1.0 - smoothstep(0.0, np.maximum(jitter, 8.0), sd)
        if hs.kind == "coastal":
            lx, ly = hs.to_local(X, Y)
            # phía biển không đắp — tắt dần trong 10 m (v1 cắt cứng tại 4 m làm bậc 2,5–6 m chạy dọc bờ)
            w = np.where(sd <= 0, w, w * (1.0 - smoothstep(2.0, 12.0, -ly - hs.half_xy[1])))
        # trong lòng đế: base_z; ngoài mép đế: gờ đất cao tới viền đế (chôn vách đế nổi), thoải dần ra ngoài
        sd0 = socket_dist(hs, X, Y, margin=hs.socket_margin)  # chừa 1 ô lưới phẳng quanh đế cho nội suy song tuyến
        inner = sd0 <= 0
        # chỉ đế NỔI (đáy >= -0,5 m) mới cần gờ; đế chìm đã chôn vách, rim đo được ở đó là nội dung sát mép
        rim_h = hs.rim_z if hs.gmin[1] > -0.5 else 0.0
        rim = rim_h * (1.0 - smoothstep(0.0, 14.0, sd0))
        target = np.where(inner, hs.base_z, hs.base_z + rim - 0.15)
        H = H + (target - H) * w
        if hs.bury_h > 0:
            # Q4: gò đá ôm kín bệ — cổ gò phẳng 3,5 m ở đúng thềm trên, sườn đá lởm chởm thoải ra ~40 m
            reach = 32.0 * (1 + 0.35 * fbm(X, Y, 60, 3, SEED + 51))
            t_m = smoothstep(3.5, 3.5 + reach, sd0)
            crag = 8.0 * fbm(X, Y, 14, 3, SEED + 52, ridged=True) * np.sin(np.pi * t_m)  # mỏm đá lởm chởm trên sườn gò
            mound = (hs.bury_h + crag) * (1.0 - t_m)
            H = np.where(inner | (t_m >= 1.0), H, np.maximum(H, hs.base_z + mound))
            # tuyết phủ kín cổ gò, xuống sườn thành mảng loang để lộ đá
            patchy = np.maximum(1.0 - smoothstep(0.08, 0.22, t_m), smoothstep(-0.05, 0.25, fbm(X, Y, 22, 3, SEED + 53)))
            mound_snow = np.maximum(mound_snow, np.where(inner, 0.0, smoothstep(0.08, 0.35, 1.0 - t_m) * patchy))
        road_mask = road_mask * (1 - (sd <= 0))

    # 7b) Q6: giới hạn dốc thật (bao Lipschitz) trên mặt bắc, SAU ổ cắm: trần chỉ chặn độ cao, sườn dưới trần vẫn
    # có thể dốc 53°. Nhà trên dãy tuyết giữ nguyên đế; quanh đế là "váy" dốc đều G_LIP thay vì vách đắp.
    wlip = wcap * (1.0 - smoothstep(380.0, 480.0, D))
    lim = minplus(H, Y > 380.0, grid_m, np.where(D <= 210.0, 0.7, G_LIP))  # bờ băng 200 m đầu ≤ 35°
    for hs in houses:
        if hs.kind in ("ground", "coastal") and np.any((wlip > 0) & (socket_dist(hs, X, Y) < 0)):
            sdm = socket_dist(hs, X, Y, margin=hs.socket_margin)
            lim = np.maximum(lim, np.where(sdm <= 0, hs.base_z, hs.base_z - G_LIP * sdm))
    H = H + (lim - H) * wlip  # lim ≥ bao Lipschitz, váy quanh đế có thể đắp lên chỗ trũng

    # 8) thác có nguồn (sau ổ cắm + đường; né đường, test giữ cách ổ cắm ≥ 20 m)
    keep = 1.0 - dilate(road_mask, 4)
    for hs in houses:  # không nâng mỏm thác vào ổ cắm/vành chuyển tiếp của nhà
        if hs.kind in ("ground", "coastal"):
            keep = keep * smoothstep(6.0, 18.0, socket_dist(hs, X, Y))
    for f in L.WATERFALLS:
        H = waterfall(H, X, Y, f, keep)

    # 9) hầm Khu 9: hào hở có tường chắn tới cổng hầm, đoạn ngầm bảo đảm đất phủ trên trần
    H, tunnel = khu9_tunnel(H, X, Y, grid_m, houses)

    # lớp băng tuyết (ngoài tuyết theo cao độ của shader): sườn bắc ra biển (chừa bờ đá) + gò chôn bệ
    north_ice = wband * north * smoothstep(1.0, 5.0, H)  # dải 250–400 m ven bờ bắc, chừa bờ đá dưới 5 m
    north_alt = north * smoothstep(150.0, 205.0, H + 25.0 * fbm(X, Y, 60, 3, SEED + 8))  # tuyết dãy bắc từ ~150 m
    snow = np.clip(np.maximum.reduce([north_ice, mound_snow, north_alt]), 0.0, 1.0)

    return {"h": H.astype(np.float32), "road": road_mask.astype(np.float32), "snow": snow.astype(np.float32), "grid_m": grid_m, "half": L.HALF, "n": n, "bridges": bridges, "river": river, "tunnel": tunnel}


def tunnel_keepout(hm: dict, X, Y, pad: float = 12.0):
    """True trong vùng khu ngầm Khu 9 (hào, hành lang, phòng, buồng) + đệm `pad` m."""
    T = hm["tunnel"]
    pts = np.array([s[:2] for s in T["samples"]] + list(T["link"]) + [T["room"]["center"], T["chamber"]["center"]], float)
    d, _ = dist_to_polyline(X, Y, pts)
    return d < pad + 8.0


def water_mask(hm: dict, cell: int = 2):
    """Ô lưới (bước `cell` điểm) có mặt nước biển/sông ở z=0: đáy < 0,5 m (nới 1 ô) và ngoài khu ngầm Khu 9
    (sàn hầm/phòng nằm dưới mực nước biển nên mặt nước tuyệt đối không được đi qua)."""
    H = hm["h"][::cell, ::cell]
    wet = dilate((H < 0.5).astype(np.float32), 1) > 0
    n = H.shape[0]
    axis = np.linspace(-hm["half"], hm["half"], n)
    X, Y = np.meshgrid(axis, axis[::-1])
    return wet & ~tunnel_keepout(hm, X, Y)


def sample(hm: dict, x: float, y: float) -> float:
    """Cao độ song tuyến tại điểm thế giới (x, y)."""
    g, half, H = hm["grid_m"], hm["half"], hm["h"]
    n = H.shape[0]
    fj = np.clip((x + half) / g, 0, n - 1.0001)
    fi = np.clip((half - y) / g, 0, n - 1.0001)
    j0, i0 = int(fj), int(fi)
    tj, ti = fj - j0, fi - i0
    a = H[i0, j0] * (1 - tj) + H[i0, j0 + 1] * tj
    b = H[i0 + 1, j0] * (1 - tj) + H[i0 + 1, j0 + 1] * tj
    return float(a * (1 - ti) + b * ti)


def save(hm: dict, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, h=hm["h"], road=hm["road"], snow=hm["snow"], river=hm["river"], meta=np.array([hm["grid_m"], hm["half"]], np.float64), tunnel=np.array(json.dumps(hm["tunnel"])), bridges=np.array(json.dumps(hm["bridges"])))
    try:
        from PIL import Image

        H = hm["h"]
        lo, hi = float(H.min()), float(H.max())
        img = ((H - lo) / (hi - lo) * 65535).astype(np.uint16)
        Image.fromarray(img).save(out.with_suffix(".png"))
    except ImportError:
        pass


def load(path: Path) -> dict:
    z = np.load(path)
    g, half = z["meta"]
    return {"h": z["h"], "road": z["road"], "snow": z["snow"], "river": z["river"], "grid_m": float(g), "half": float(half), "tunnel": json.loads(str(z["tunnel"])), "bridges": json.loads(str(z["bridges"]))}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(L.WORLD_DIR / "data" / "heightmap_2m.npz"))
    a = ap.parse_args()
    hm = build()
    save(hm, Path(a.out))
    H = hm["h"]
    print(f"[HEIGHTMAP_OK] {H.shape} min={H.min():.1f} max={H.max():.1f} land={(H > 0).mean() * 100:.1f}% bridges={len(hm['bridges'])}")
    for b in hm["bridges"]:
        print("  cầu", b)
