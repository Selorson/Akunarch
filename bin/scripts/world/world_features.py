"""Xưởng Thế Giới Mở, Giai đoạn 2: dữ liệu phủ chi tiết (numpy thuần, tất định, test được không cần Blender).

- Mật độ thực vật theo vùng (thuộc tính đỉnh địa hình `veg_<loài>`, 0..1) -> Geometry Nodes rải cây trong Blender.
- 8 làng + chòi canh (vị trí, hướng nhìn ra đường, chân móng bù dốc), đèn đường, 4 cầu, hồ trên cao, giờ trong ngày.
Tham số thiết kế ở đây; build_world_blend.py chỉ dựng lưới theo dữ liệu này.
"""

from __future__ import annotations

import math

import numpy as np

import world_heightmap as WH
import world_layout as L

SEED = 20261211

# ---------- thực vật ----------
# loài -> mật độ tối đa (cây/m²) khi mặt nạ = 1
BIOMES = {
    "kim": 1 / 22.0,  # lá kim + tùng tuyết: dãy tuyết bắc, đồi tây bắc
    "phong": 1 / 28.0,  # phong đỏ: đồi Kyoto, rừng Nilanda bờ đông đại giang
    "soi": 1 / 36.0,  # sồi/lá rộng tròn: Avalon, cao nguyên Ánh Sáng, đồng giữa
    "rung_mua": 1 / 24.0,  # rừng mưa + dừa: phương nam, bãi bồi hạ lưu
    "bui_kho": 1 / 90.0,  # bụi khô: hoang mạc Khu 9
    "da": 1 / 160.0,  # đá tảng: sườn dốc, bờ đá, rìa tuyết
}
VEG_MAX_SLOPE = math.tan(math.radians(35))
KIM_MAX_SLOPE = math.tan(math.radians(42))  # lá kim bám sườn núi dốc hơn


_GRID: dict = {}


def grid_xy(hm):
    n = hm["h"].shape[0]
    if n not in _GRID:
        axis = np.linspace(-hm["half"], hm["half"], n)
        _GRID[n] = np.meshgrid(axis, axis[::-1])
    return _GRID[n]


def slope(hm):
    gy, gx = np.gradient(hm["h"].astype(np.float64), hm["grid_m"])
    return np.hypot(gx, gy)


def _near(X, Y, cx, cy, r0, r1):
    return 1.0 - WH.smoothstep(r0, r1, np.hypot(X - cx, Y - cy))


def keep_mask(hm, houses, villages=None, max_slope=VEG_MAX_SLOPE):
    """0..1: nơi được mọc cây (đất khô, không đường, không ổ cắm nhà, không khu hầm/hồ thác/làng, dốc ≤ 35°)."""
    X, Y = grid_xy(hm)
    H = hm["h"]
    k = WH.smoothstep(0.8, 2.0, H)
    k = k * (1.0 - WH.smoothstep(0.02, 0.2, WH.dilate(hm["road"], 2)))
    for h in houses:
        if h.kind in ("ground", "coastal"):
            k = k * WH.smoothstep(6.0, 14.0, WH.socket_dist(h, X, Y))
        elif h.kind == "floating":  # chừa lòng hồ núi + mép
            pass
    k = k * ~WH.tunnel_keepout(hm, X, Y, pad=6.0)
    for f in L.WATERFALLS:
        for (cx, cy), r in ((f.lip, 14.0), (f.source, f.pool_r + 6.0)):
            k = k * WH.smoothstep(r, r + 6.0, np.hypot(X - cx, Y - cy))
        if f.lower:
            k = k * WH.smoothstep(f.lower[2] + 2.0, f.lower[2] + 8.0, np.hypot(X - f.lower[0], Y - f.lower[1]))
    tx, ty, tr = L.A5_TARN
    k = k * WH.smoothstep(tr + 2.0, tr + 8.0, np.hypot(X - tx, Y - ty))
    for v in villages or []:
        for b in v["houses"] + [v["tower"]]:
            k = k * WH.smoothstep(b["r"] + 1.0, b["r"] + 5.0, np.hypot(X - b["x"], Y - b["y"]))
    k = k * (1.0 - WH.smoothstep(0.3, 0.55, hm["snow"]))  # không mọc cây trên tuyết/băng
    return k * (slope(hm) <= max_slope)


def biome_density(hm, houses, villages=None) -> dict:
    """Mặt nạ 0..1 cho từng loài (tổng ≤ 1 mỗi ô). Rừng loang bằng nhiễu để có trảng trống, bìa rừng tự nhiên."""
    X, Y = grid_xy(hm)
    H, snow = hm["h"], hm["snow"]
    sl = slope(hm)
    patch = WH.smoothstep(-0.12, 0.10, WH.fbm(X, Y, 160, 4, SEED + 1))  # trảng cỏ ~40%
    river_d, _ = WH.dist_to_polyline(X, Y, np.asarray(hm["river"]))
    w = {}
    w["kim"] = np.maximum(WH.smoothstep(330, 470, Y) * (1 - snow) ** 2,  # giới hạn rừng = mép tuyết
                          WH.smoothstep(-560, -760, X) * WH.smoothstep(-40, 160, Y) * 0.8)
    w["phong"] = np.maximum(_near(X, Y, 470, 180, 120, 300), _near(X, Y, 160, 80, 60, 210) * 0.9)
    w["soi"] = np.maximum.reduce([_near(X, Y, -700, 420, 120, 330), _near(X, Y, -200, 330, 90, 260) * 0.55,
                                  WH.smoothstep(-420, -250, Y) * WH.smoothstep(380, 260, Y) * 0.45])
    w["rung_mua"] = np.maximum(WH.smoothstep(-260, -430, Y) * WH.smoothstep(330, 200, X),
                               WH.smoothstep(-80, -260, Y) * (1 - WH.smoothstep(40, 110, river_d)) * WH.smoothstep(14, 6, H) * 0.8)
    w["bui_kho"] = np.maximum(_near(X, Y, 740, -520, 140, 320), WH.smoothstep(420, 560, X) * WH.smoothstep(-280, -420, Y) * 0.7)
    # khu 9 hậu tận thế: không rừng xanh
    desert = w["bui_kho"]
    for b in ("kim", "phong", "soi", "rung_mua"):
        w[b] = w[b] * (1 - desert) * patch
    w["bui_kho"] = desert * WH.smoothstep(-0.3, 0.2, WH.fbm(X, Y, 70, 3, SEED + 2))
    tot = sum(w.values())
    scale = 1.0 / np.maximum(tot, 1.0)
    keep = keep_mask(hm, houses, villages)
    out = {b: (w[b] * scale * keep).astype(np.float32) for b in w}
    out["kim"] = (w["kim"] * scale * keep_mask(hm, houses, villages, KIM_MAX_SLOPE)).astype(np.float32)
    # đá tảng: sườn 22–45°, bờ đá 0,5–4 m, rìa tuyết; không cần đất phẳng nên dùng mặt nạ riêng
    rock_keep = WH.smoothstep(0.6, 1.2, H) * (1.0 - WH.smoothstep(0.02, 0.2, WH.dilate(hm["road"], 2))) * ~WH.tunnel_keepout(hm, X, Y, pad=6.0)
    for h in houses:
        if h.kind in ("ground", "coastal"):
            rock_keep = rock_keep * WH.smoothstep(4.0, 10.0, WH.socket_dist(h, X, Y))
    # (không rải đá trên tuyết: nhìn xa thành chấm đen lơ lửng trên nền trắng)
    out["da"] = (np.maximum(WH.smoothstep(0.4, 0.75, sl) * (1 - WH.smoothstep(0.9, 1.4, sl)), WH.smoothstep(4.5, 1.5, H) * 0.6)
                 * rock_keep * (1.0 - WH.smoothstep(0.15, 0.4, snow))).astype(np.float32)
    return out


def expected_counts(dens: dict, grid_m: float) -> dict:
    return {b: int(dens[b].sum() * grid_m * grid_m * BIOMES[b]) for b in dens}


# ---------- hầm: phần địa hình phải ẩn khi render ----------
def tunnel_hide_mask(hm) -> np.ndarray:
    """1 = đỉnh địa hình nằm trong lòng hào/hành lang (lưới heightmap không có mái hắt nên ô chuyển tiếp ở mặt cổng
    hầm luôn cắt chéo qua lòng hành lang). Vật liệu địa hình dùng làm alpha; sàn/tường bê tông che phần dưới."""
    T = hm["tunnel"]
    X, Y = grid_xy(hm)
    S = np.array([s[:3] for s in T["samples"]], float)
    d, t = WH.dist_to_polyline(X, Y, S[:, :2])
    cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(S[:, :2], axis=0), axis=1))])
    fl = np.interp(t * cum[-1], cum, S[:, 2])
    inside = d <= T["half_w"] + T["wall"] + 0.5
    below_roof = hm["h"] < fl + T["height"] + T["slab"] - 0.05
    return (inside & below_roof).astype(np.float32)


# ---------- làng ----------
# (mã, tên, phong cách, điểm mong muốn (X, Y), số nhà)
VILLAGES = [
    ("V1", "Làng Tuyết Chân Đèo", "tuyet", (40.0, 590.0), 9),
    ("V2", "Thôn Đồi Xanh Avalon", "doi_xanh", (-580.0, 360.0), 10),  # B0: đồi quanh (-560, 330) dốc hơn sau nới bản đồ, chỉ còn 5 chỗ dựng nhà (R38)
    ("V3", "Làng Chài Vịnh Bão", "vinh_bao", (-830.0, 270.0), 8),
    ("V4", "Bến Nhà Sàn Behadona", "song", (95.0, -130.0), 10),
    ("V5", "Phố Phong Đỏ", "phong_do", (360.0, 120.0), 9),
    ("V6", "Làng Đá Cao Nguyên Eryndor", "cao_nguyen", (520.0, -190.0), 9),
    ("V7", "Làng Rừng Mưa", "rung_mua", (-60.0, -560.0), 9),
    ("V8", "Trạm Phế Liệu Khu 9", "hoang_mac", (690.0, -390.0), 7),
]
STYLE_SIZE = {  # (rộng, sâu) nhà, mét
    "tuyet": (7.0, 6.0), "doi_xanh": (7.5, 5.5), "vinh_bao": (7.0, 5.0), "song": (7.0, 6.0), "phong_do": (8.0, 6.0),
    "cao_nguyen": (6.5, 6.5), "rung_mua": (6.5, 5.5), "hoang_mac": (6.0, 4.5),
}
MAX_PLINTH = 2.5  # chân móng bù dốc tối đa (m)
STILT_STYLES = ("song", "rung_mua")  # nhà sàn: cột cao tới 3,5 m thay cho móng đá
MAX_STILT = 3.5


def _nearest_road(hm, x, y, r=90.0, thr=0.7):
    X, Y = grid_xy(hm)
    g = hm["grid_m"]
    i0, j0 = int(round((hm["half"] - y) / g)), int(round((x + hm["half"]) / g))
    k = int(r / g)
    sl = (slice(max(0, i0 - k), i0 + k + 1), slice(max(0, j0 - k), j0 + k + 1))
    m = hm["road"][sl] > thr
    if not m.any():
        return None
    xs, ys = X[sl][m], Y[sl][m]
    d = np.hypot(xs - x, ys - y)
    i = int(np.argmin(d))
    return float(xs[i]), float(ys[i])


def _road_near(hm, x, y, r):
    g = hm["grid_m"]
    i0, j0 = int(round((hm["half"] - y) / g)), int(round((x + hm["half"]) / g))
    k = int(math.ceil(r / g))
    return float(hm["road"][max(0, i0 - k) : i0 + k + 1, max(0, j0 - k) : j0 + k + 1].max())


def _ok_site(hm, houses, x, y, w, d, rot, placed, pad=6.0, max_plinth=MAX_PLINTH):
    """Đất khô, không đè đường/ổ cắm/hầm/thác, chân móng ≤ MAX_PLINTH; trả về (z_nền, chân móng) hoặc None."""
    c, s = math.cos(rot), math.sin(rot)
    corners = [(x + px * c - py * s, y + px * s + py * c) for px, py in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2), (0, 0))]
    zs = [WH.sample(hm, cx, cy) for cx, cy in corners]
    if min(zs) < 1.2:
        return None
    if _road_near(hm, x, y, math.hypot(w, d) / 2 + 3.0) > 0.05:
        return None
    r = math.hypot(w, d) / 2
    for p in placed:
        if math.hypot(p["x"] - x, p["y"] - y) < r + p["r"] + pad:
            return None
    for h in houses:
        if h.kind in ("ground", "coastal") and WH.socket_dist(h, np.array(x), np.array(y)) < 22.0 + r:
            return None
    if WH.tunnel_keepout(hm, np.array([x]), np.array([y]), pad=8.0)[0]:
        return None
    for f in L.WATERFALLS:
        if min(math.hypot(x - f.lip[0], y - f.lip[1]), math.hypot(x - f.source[0], y - f.source[1])) < 35.0:
            return None
    z = max(zs) + 0.25
    plinth = z - min(zs) + 0.3
    if plinth > max_plinth:
        return None
    return z, plinth


def place_villages(hm, houses) -> list[dict]:
    out = []
    taken: list[dict] = []
    for k, (code, name, style, target, n) in enumerate(VILLAGES):
        center = _nearest_road(hm, *target) or target
        rng = np.random.default_rng(SEED + 100 + k)
        w0, d0 = STYLE_SIZE[style]
        homes = []
        cap = MAX_STILT if style in STILT_STYLES else MAX_PLINTH
        for _ in range(1600):
            if len(homes) >= n:
                break
            a = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(10.0, 80.0)
            x, y = center[0] + rr * math.cos(a), center[1] + rr * math.sin(a)
            w, d = w0 * rng.uniform(0.85, 1.2), d0 * rng.uniform(0.85, 1.15)
            rp = _nearest_road(hm, x, y, r=40.0, thr=0.8)
            # cửa ở mặt −Y cục bộ: R(rot)·(0, −1) = (sin rot, −cos rot) phải chỉ về đường
            rot = math.atan2(rp[0] - x, -(rp[1] - y)) if rp else float(rng.uniform(0, 2 * math.pi))
            site = _ok_site(hm, houses, x, y, w, d, rot, taken + homes, max_plinth=cap)
            if site:
                homes.append({"x": round(x, 2), "y": round(y, 2), "z": round(site[0], 3), "plinth": round(site[1], 3), "rot": round(rot, 4),
                              "w": round(w, 2), "d": round(d, 2), "r": math.hypot(w, d) / 2, "variant": int(rng.integers(0, 3))})
        tower = None
        for _ in range(400):
            a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(25.0, 75.0)
            x, y = center[0] + rr * math.cos(a), center[1] + rr * math.sin(a)
            site = _ok_site(hm, houses, x, y, 4.0, 4.0, 0.0, taken + homes)
            if site:
                tower = {"x": round(x, 2), "y": round(y, 2), "z": round(site[0], 3), "plinth": round(site[1], 3), "rot": 0.0, "w": 4.0, "d": 4.0, "r": 2.9, "variant": 0}
                break
        v = {"code": code, "name": name, "style": style, "center": (round(center[0], 2), round(center[1], 2)), "houses": homes, "tower": tower}
        v["lamps"] = village_lamps(hm, v)
        taken += homes + ([tower] if tower else [])
        out.append(v)
    return out


def village_lamps(hm, v, r=80.0, spacing=24.0) -> list[dict]:
    """Đèn ở lề đường (ô đường mức 0,15–0,45 = vai đường ~4–6 m từ tim) trong bán kính làng, cách nhau ≥ spacing."""
    X, Y = grid_xy(hm)
    cx, cy = v["center"]
    m = (hm["road"] > 0.15) & (hm["road"] < 0.45) & (np.hypot(X - cx, Y - cy) < r) & (hm["h"] > 1.0)
    xs, ys = X[m], Y[m]
    order = np.argsort(np.hypot(xs - cx, ys - cy))
    lamps = []
    for i in order:
        x, y = float(xs[i]), float(ys[i])
        if all(math.hypot(x - l["x"], y - l["y"]) >= spacing for l in lamps) and all(math.hypot(x - b["x"], y - b["y"]) > b["r"] + 1.5 for b in v["houses"]):
            lamps.append({"x": round(x, 2), "y": round(y, 2), "z": round(WH.sample(hm, x, y), 3)})
    return lamps


# ---------- cầu ----------
BRIDGE_STYLE = {"A4-E5": "da_vom", "E4A-E1A": "da_vom", "A3-E3": "go_tru_da", "A1-E4B": "go_tru_da"}
BRIDGE_CLEARANCE = 3.5  # m trên mặt nước


def bridge_specs(hm) -> list[dict]:
    """Mỗi cầu: 2 mố trên bờ (nối 10 m vào đường), mặt cầu vồng nhẹ, đủ tĩnh không; trụ cách ~22 m."""
    out = []
    for b in hm["bridges"]:
        p0, p1 = np.array(b["from"], float), np.array(b["to"], float)
        u = (p1 - p0) / max(np.linalg.norm(p1 - p0), 1e-6)
        a0, a1 = p0 - u * 10.0, p1 + u * 10.0
        z0, z1 = WH.sample(hm, *a0), WH.sample(hm, *a1)
        span = float(np.linalg.norm(a1 - a0))
        # độ vồng nhỏ nhất để mọi điểm trên mặt nước đạt tĩnh không (+0,2 m dư), tối thiểu 1,5 m cho dáng cầu
        ts = np.linspace(0.01, 0.99, 197)
        wet = np.array([WH.sample(hm, *(a0 + (a1 - a0) * t)) < 0.0 for t in ts])
        need = (BRIDGE_CLEARANCE + 0.2 - (z0 + (z1 - z0) * ts)) / np.sin(np.pi * ts)
        camber = max(1.5, float(need[wet].max()) if wet.any() else 0.0)
        n_piers = max(1, int(round(span / 22.0)) - 1)
        piers = []
        for k in range(1, n_piers + 1):
            t = k / (n_piers + 1)
            q = a0 + (a1 - a0) * t
            piers.append({"x": round(float(q[0]), 2), "y": round(float(q[1]), 2), "t": round(t, 4), "bed": round(WH.sample(hm, *q), 2)})
        out.append({"road": b["road"], "style": BRIDGE_STYLE.get(b["road"], "da_vom"), "a": [round(float(v), 2) for v in a0], "b": [round(float(v), 2) for v in a1],
                    "z0": round(z0, 3), "z1": round(z1, 3), "camber": round(camber, 2), "span": round(span, 1), "width": 6.0, "piers": piers})
    return out


def deck_z(br: dict, t):
    return br["z0"] + (br["z1"] - br["z0"]) * t + br["camber"] * np.sin(np.pi * np.asarray(t))


def bridge_lamps(brs) -> list[dict]:
    lamps = []
    for br in brs:
        a, b = np.array(br["a"]), np.array(br["b"])
        u = (b - a) / np.linalg.norm(b - a)
        nrm = np.array([-u[1], u[0]])
        for t in (0.0, 1.0):
            p = a + (b - a) * t
            for sgn in (-1, 1):
                q = p + nrm * sgn * (br["width"] / 2 + 0.4)
                lamps.append({"x": round(float(q[0]), 2), "y": round(float(q[1]), 2), "z": round(float(deck_z(br, t)), 3), "bridge": br["road"]})
    return lamps


# ---------- hồ trên cao (mặt nước riêng, không chung mực biển) ----------
def pools() -> list[dict]:
    out = [{"name": f"{f.code}_nguon", "x": f.source[0], "y": f.source[1], "r": f.pool_r, "level": f.top_z} for f in L.WATERFALLS]
    out += [{"name": f"{f.code}_duoi", "x": f.lower[0], "y": f.lower[1], "r": f.lower[2], "level": f.bottom_z} for f in L.WATERFALLS if f.lower]
    tx, ty, tr = L.A5_TARN
    out.append({"name": "A5_ho_nui", "x": tx, "y": ty, "r": tr, "level": L.A5_TARN_LEVEL})
    return out


# ---------- giờ trong ngày (một hệ sáng chung) ----------
TIME_PRESETS = {
    # cao độ mặt trời / phương vị (độ, đo từ +Y theo chiều kim đồng hồ), màu + năng lượng nắng, độ sáng trời, đèn bật
    "sang": {"elev": 14.0, "azim": 110.0, "sun_rgb": (1.0, 0.86, 0.70), "sun_energy": 3.2, "sky": 0.30, "haze": (0.70, 0.74, 0.82), "lamps": 0.0},
    "trua": {"elev": 58.0, "azim": 170.0, "sun_rgb": (1.0, 0.97, 0.92), "sun_energy": 4.6, "sky": 0.38, "haze": (0.60, 0.70, 0.84), "lamps": 0.0},
    "chieu": {"elev": 24.0, "azim": 225.0, "sun_rgb": (1.0, 0.93, 0.82), "sun_energy": 4.0, "sky": 0.35, "haze": (0.58, 0.68, 0.82), "lamps": 0.0},
    "hoang_hon": {"elev": 4.0, "azim": 255.0, "sun_rgb": (1.0, 0.52, 0.28), "sun_energy": 2.6, "sky": 0.22, "haze": (0.80, 0.55, 0.42), "lamps": 0.6},
    "dem": {"elev": 36.0, "azim": 200.0, "sun_rgb": (0.55, 0.66, 1.0), "sun_energy": 0.14, "sky": 0.015, "haze": (0.05, 0.07, 0.12), "lamps": 1.0},
}
DEFAULT_TIME = "chieu"  # trùng ánh sáng Giai đoạn 1 (24°, 225°)


def sun_vector(elev_deg: float, azim_deg: float) -> tuple[float, float, float]:
    """Hướng TỪ mặt đất TỚI mặt trời (X đông, Y bắc, Z lên); phương vị đo từ bắc theo chiều kim đồng hồ."""
    e, a = math.radians(elev_deg), math.radians(azim_deg)
    return (math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))
