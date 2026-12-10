"""Flycam: điểm bay -> đường bay mượt (vị trí, hướng nhìn, tiêu cự, roll, tốc độ) + né va chạm + chấm luật quay.

Đầu vào (JSON, điểm bay thô — cách cũ vẫn chạy): {"name", "duration_sec", "fps", "fov_deg" | "lens_mm", "min_agl", "min_house_gap",
  "waypoints": [{"pos": [X, Y, Z]} | {"pos": [X, Y], "agl": 40} | {"pos": {"tube_s": m, "h": m}},
                "look": [X, Y, Z] | {"tube_s", "h"}, "t": giây (tuỳ chọn), "lens_mm"/"fov_deg", "roll_deg", "pin": N], ...}
  tube_s = mét dọc tim hầm Khu 9 tính từ cửa hầm, h = cao trên sàn hầm.
Thêm (bản đặt hàng theo công thức bung ra, flycam_recipes.py): "aim" = khoá chủ thể theo chỉ số điểm bay
  [{"w", "point", "screen": [x, y] (−1..1), "id", "name", "radius"}] (bộ giải tự quay máy giữ chủ thể đúng chỗ),
  "timing": {"hold": [giây đầu, giây cuối], "curve": smooth|steady|accelerate|decelerate}, "lens_keep_size" (dolly zoom),
  "roll_intent", "min_agl_water", "occlusion_ok_until_s".
Trong lòng hầm (hào + hành lang + phòng + buồng) bỏ kiểm độ cao trên mặt đất, thay bằng khoảng hở tới vách/trần;
ngoài lòng hầm mà thấp hơn mặt đất = vi phạm (tunnel_violations).
Đầu ra: "frames" (toạ độ Blender, có lens_mm + roll_deg từng khung; fov_deg = góc NGANG để tương thích) + "three_frames"
(Three.js Y-up) + "report" + "violations" (cứng: xuyên khối, bị che, chủ thể ra khung; mềm: chân trời, quá nhanh, giật, thiếu nhịp giữ).
Va chạm: chướng ngại từ sổ bối cảnh (flycam_scene.py) lọc theo lưới 64 m; khung nào sát quá thì nâng máy bằng một "gò" mượt.

Chạy: python flycam.py <waypoints.json>                         (cách cũ: ghi đè tệp, chướng ngại = 17 nhà)
      python flycam.py scene <world|project:slug[:mechanism]> [--brief] [--out f.json]
      python flycam.py solve <orders.json> --scope <...> [--out f.json] [--save] [--id x] [--save-dir d]
      python flycam.py recipes | list --scope <...> | prompt --scope <...> --text "..." --seconds 8 [--current f] [--violations f]
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

import flycam_lens as LENS
import world_heightmap as WH
import world_layout as L


def centripetal_cr(points: np.ndarray, samples_per_seg: int = 200) -> np.ndarray:
    """Catmull-Rom centripetal (alpha=0.5): không vòng lố, không tự cắt ở góc gắt."""
    P = np.vstack([2 * points[0] - points[1], points, 2 * points[-1] - points[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-6) ** 0.5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-6) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-6) ** 0.5
        for t in np.linspace(t1, t2, samples_per_seg, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(points[-1])
    return np.array(out)


def house_gap(h: L.House, p) -> float:
    """Khoảng cách 3D từ điểm tới hộp bao (đã quay) của một nhà; âm/0 = chạm."""
    lx, ly = h.to_local(p[0], p[1])
    hx, hy = h.half_xy
    dx = max(abs(lx) - hx, 0.0)
    dy = max(abs(ly) - hy, 0.0)
    dz = max(h.z_bottom - p[2], p[2] - h.z_top, 0.0)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def los_blocked(hm: dict, cam, look, samples: int = 48) -> bool:
    """Đất chắn giữa camera và điểm nhìn (bỏ 5% hai đầu để không tính chính mặt đất nơi điểm nhìn)."""
    for u in np.linspace(0.05, 0.95, samples):
        p = cam + (look - cam) * u
        if WH.sample(hm, p[0], p[1]) > p[2] + 0.5:
            return True
    return False


def _box_clear(p, center, half, z0, z1):
    """Khoảng hở tới mặt gần nhất của hộp thẳng trục (dương = bên trong)."""
    return min(half[0] - abs(p[0] - center[0]), half[1] - abs(p[1] - center[1]), p[2] - z0, z1 - p[2])


def _seg_clear(p, a, b, half_w, z0, z1):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    u = float(np.clip(np.dot(np.asarray(p[:2]) - a, d) / max(np.dot(d, d), 1e-9), 0.0, 1.0))
    lat = float(np.linalg.norm(np.asarray(p[:2]) - (a + u * d)))
    return min(half_w - lat, p[2] - z0, z1 - p[2])


def tunnel_clearance(T: dict | None, p) -> float:
    """Khoảng hở (m) trong lòng khu ngầm Khu 9: hào hở + hành lang + phòng E8B + đoạn nối + buồng laser.
    Dương = camera đang trong lòng hầm; −inf = ngoài khu ngầm. Hào hở không có trần nhưng chỉ tính tới đỉnh tường + 2 m."""
    if not T:
        return -math.inf
    best = -math.inf
    S = T["samples"]
    for i in range(len(S) - 1):
        a, b = S[i], S[i + 1]
        ab = np.array(b[:2]) - np.array(a[:2])
        u = float(np.clip(np.dot(np.asarray(p[:2]) - np.array(a[:2]), ab) / max(np.dot(ab, ab), 1e-9), 0.0, 1.0))
        lat = float(np.linalg.norm(np.asarray(p[:2]) - (np.array(a[:2]) + u * ab)))
        if lat > T["half_w"] + 1.0:
            continue
        fl = a[2] + u * (b[2] - a[2])
        if a[3]:
            top = T["wall_top"][i] + 2.0
            c = min(T["half_w"] - lat, p[2] - fl) if p[2] <= top else -math.inf
        else:
            c = min(T["half_w"] - lat, p[2] - fl, fl + T["height"] - p[2])
        best = max(best, c)
    r = T["room"]
    pad = T["room_pad"]
    best = max(best, _box_clear(p, r["center"], (r["half"][0] + pad, r["half"][1] + pad), r["floor"], r["floor"] + T["room_height"]))
    best = max(best, _seg_clear(p, T["link"][0], T["link"][1], 1.6, r["floor"], r["floor"] + 3.4))
    ch = T["chamber"]
    best = max(best, _box_clear(p, ch["center"], ch["half"], r["floor"], r["floor"] + ch["height"]))
    return best if best > 0 else -math.inf


def _tube_point(T: dict, s: float, h: float) -> list[float]:
    """Điểm trên tim hầm cách cửa hầm s mét (dọc mặt bằng), cao h mét trên sàn."""
    S = np.array([x[:3] for x in T["samples"]], float)
    cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(S[:, :2], axis=0), axis=1))])
    return [float(np.interp(s, cum, S[:, k])) for k in range(2)] + [float(np.interp(s, cum, S[:, 2])) + h]


def _pchip(tk, sk, t, zero_ends: bool = False):
    """Nội suy Hermite đơn điệu (Fritsch–Carlson): quãng đường theo thời gian, vận tốc liên tục, không vượt lố."""
    tk, sk = np.asarray(tk, float), np.asarray(sk, float)
    h = np.diff(tk)
    dl = np.diff(sk) / h
    m = np.zeros_like(sk)
    m[0], m[-1] = (0.0, 0.0) if zero_ends else (dl[0], dl[-1])
    for k in range(1, len(sk) - 1):
        if dl[k - 1] * dl[k] > 0:
            w1, w2 = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
            m[k] = (w1 + w2) / (w1 / dl[k - 1] + w2 / dl[k])
    i = np.clip(np.searchsorted(tk, t, side="right") - 1, 0, len(h) - 1)
    x = (t - tk[i]) / h[i]
    h00, h10, h01, h11 = 2 * x**3 - 3 * x**2 + 1, x**3 - 2 * x**2 + x, -2 * x**3 + 3 * x**2, x**3 - x**2
    return h00 * sk[i] + h10 * h[i] * m[i] + h01 * sk[i + 1] + h11 * h[i] * m[i + 1]


def _resolve(hm, T, w: dict, key: str) -> list[float]:
    v = w[key]
    if isinstance(v, dict):  # {"tube_s": mét từ cửa hầm, "h": cao trên sàn}
        return _tube_point(T, float(v["tube_s"]), float(v.get("h", 2.2)))
    p = list(v)
    if len(p) == 2:
        p.append(WH.sample(hm, p[0], p[1]) + float(w.get("agl", 40.0)))
    return p


# ======================= Bối cảnh va chạm chung (thế giới hoặc dự án lẻ) =======================
class Box:
    """Hộp có quay quanh trục đứng (toạ độ Blender) — nhà, cầu, đồ anh đặt, node của .glb."""

    __slots__ = ("id", "name", "kind", "cx", "cy", "c", "s", "hx", "hy", "z0", "z1", "rxy")

    def __init__(self, id_, name, kind, cx, cy, hx, hy, z0, z1, rot_deg=0.0):
        self.id, self.name, self.kind = id_, name, kind
        self.cx, self.cy, self.hx, self.hy, self.z0, self.z1 = float(cx), float(cy), float(hx), float(hy), float(z0), float(z1)
        a = math.radians(rot_deg)
        self.c, self.s = math.cos(a), math.sin(a)
        self.rxy = math.hypot(self.hx, self.hy)

    @classmethod
    def from_item(cls, it: dict) -> "Box":
        b = it["box"]
        return cls(it["id"], it["name"], it["kind"], b["c"][0], b["c"][1], b["half"][0], b["half"][1], b["z0"], b["z1"], b.get("rot_deg", 0.0))

    @classmethod
    def from_house(cls, h: L.House) -> "Box":
        return cls(h.code.lower(), h.name, "house", h.x, h.y, *h.half_xy, h.z_bottom, h.z_top, h.rot_deg)

    def local(self, x, y):
        dx, dy = x - self.cx, y - self.cy
        return dx * self.c + dy * self.s, -dx * self.s + dy * self.c

    def gap(self, p) -> float:
        """Khoảng cách 3D tới hộp; 0 = chạm/ở trong (cùng công thức `house_gap`)."""
        lx, ly = self.local(p[0], p[1])
        dx = max(abs(lx) - self.hx, 0.0)
        dy = max(abs(ly) - self.hy, 0.0)
        dz = max(self.z0 - p[2], p[2] - self.z1, 0.0)
        return math.sqrt(dx * dx + dy * dy + dz * dz)

    def contains(self, p, pad: float = 0.0) -> bool:
        lx, ly = self.local(p[0], p[1])
        return abs(lx) <= self.hx + pad and abs(ly) <= self.hy + pad and self.z0 - pad <= p[2] <= self.z1 + pad

    def seg_hits(self, a, b) -> bool:
        """Đoạn a->b cắt hộp (phương pháp tấm chắn trong khung hộp)."""
        la, lb = self.local(a[0], a[1]), self.local(b[0], b[1])
        p0 = (la[0], la[1], a[2])
        d = (lb[0] - la[0], lb[1] - la[1], b[2] - a[2])
        lo, hi = 0.0, 1.0
        for k, (mn, mx) in enumerate(((-self.hx, self.hx), (-self.hy, self.hy), (self.z0, self.z1))):
            if abs(d[k]) < 1e-12:
                if p0[k] < mn or p0[k] > mx:
                    return False
                continue
            t1, t2 = (mn - p0[k]) / d[k], (mx - p0[k]) / d[k]
            if t1 > t2:
                t1, t2 = t2, t1
            lo, hi = max(lo, t1), min(hi, t2)
            if lo > hi:
                return False
        return True


class Ctx:
    """Mặt đất (heightmap thế giới hoặc mặt phẳng sân khấu) + chướng ngại lọc theo lưới (mặc định ô 64 m)."""

    def __init__(self, hm=None, plane_z=None, boxes=(), cell=64.0, defaults=None, scope="world", occluder_min_h=10.0):
        self.hm = hm
        self.plane_z = plane_z
        self.tunnel = hm.get("tunnel") if hm else None
        self.boxes = list(boxes)
        self.cell = float(cell)
        self.defaults = defaults or {}
        self.scope = scope
        self.grid: dict[tuple[int, int], list[Box]] = {}
        for b in self.boxes:
            i0, i1 = math.floor((b.cx - b.rxy) / self.cell), math.floor((b.cx + b.rxy) / self.cell)
            j0, j1 = math.floor((b.cy - b.rxy) / self.cell), math.floor((b.cy + b.rxy) / self.cell)
            for i in range(i0, i1 + 1):
                for j in range(j0, j1 + 1):
                    self.grid.setdefault((i, j), []).append(b)
        # vật che chủ thể: chỉ khối lớn (nhà, đồ đặt, thác); lưới con của dự án lẻ che nhau là chuyện thường
        self.occluders = [b for b in self.boxes if hm is not None and b.z1 - b.z0 >= occluder_min_h and b.kind in ("house", "user", "fantasy", "waterfall")]

    @classmethod
    def from_houses(cls, hm, houses) -> "Ctx":
        return cls(hm=hm, boxes=[Box.from_house(h) for h in houses if h.kind != "underground"], defaults={"min_agl": 8.0, "min_gap": 5.0, "max_accel": 15.0})

    @classmethod
    def from_scene(cls, scene: dict, hm=None) -> "Ctx":
        boxes = [Box.from_item(it) for it in scene["items"] if it.get("obstacle")]
        d = dict(scene.get("defaults", {}))
        if scene["ground"]["type"] == "heightmap":
            if hm is None:
                hm = WH.load(Path(scene["ground"]["path"]))
            d.setdefault("max_accel", 15.0)
            return cls(hm=hm, boxes=boxes, defaults=d, scope=scene["scope"])
        scale = float(d.get("scale_m", 50.0))
        d.setdefault("max_accel", max(2.0, 0.5 * scale))
        return cls(plane_z=float(scene["ground"]["z"]), boxes=boxes, cell=max(0.5, scale / 16.0), defaults=d, scope=scene["scope"])

    # --- mặt đất ---
    def ground(self, x, y) -> float:
        return WH.sample(self.hm, x, y) if self.hm is not None else self.plane_z

    def floor(self, x, y) -> float:
        """Mặt cứng gần nhất phía dưới: thế giới tính cả mặt nước biển."""
        g = self.ground(x, y)
        return max(g, L.SEA_LEVEL) if self.hm is not None else g

    def is_water(self, x, y) -> bool:
        return self.hm is not None and self.ground(x, y) < L.SEA_LEVEL - 0.2

    # --- chướng ngại ---
    def near(self, p, r: float):
        i0, i1 = math.floor((p[0] - r) / self.cell), math.floor((p[0] + r) / self.cell)
        j0, j1 = math.floor((p[1] - r) / self.cell), math.floor((p[1] + r) / self.cell)
        if i0 == i1 and j0 == j1:
            return self.grid.get((i0, j0), ())
        seen, out = set(), []
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                for b in self.grid.get((i, j), ()):
                    if id(b) not in seen:
                        seen.add(id(b))
                        out.append(b)
        return out

    def min_gap(self, p, r: float = 200.0):
        best, who = math.inf, None
        for b in self.near(p, r):
            g = b.gap(p)
            if g < best:
                best, who = g, b
        return best, who

    def blocker(self, cam, tgt, skip_ids=()) -> str | None:
        """Cái che tầm nhìn từ máy tới chủ thể: 'đồi' (địa hình) hoặc tên khối; None = thông."""
        if self.hm is not None and los_blocked(self.hm, np.asarray(cam), np.asarray(tgt)):
            return "đồi"
        for b in self.occluders:
            if b.id in skip_ids or b.contains(tgt, pad=1.0) or b.contains(cam):
                continue
            if b.seg_hits(cam, tgt):
                return b.name
        return None


def _resolve_ctx(ctx: Ctx, w: dict, key: str) -> list[float]:
    v = w[key]
    if isinstance(v, dict):
        return _tube_point(ctx.tunnel, float(v["tube_s"]), float(v.get("h", 2.2)))
    p = [float(x) for x in v]
    if len(p) == 2:
        p.append(ctx.ground(p[0], p[1]) + float(w.get("agl", 40.0)))
    return p


# ======================= Thời gian, ống kính, khung hình =======================
def _profile(u, ramp_in: float, ramp_out: float):
    """Tiến độ 0..1 theo thời gian 0..1: vận tốc dạng thang, hai sườn cos (gia tốc liên tục, đầu/cuối vận tốc 0)."""
    u = np.clip(np.asarray(u, float), 0, 1)
    a, b = max(ramp_in, 1e-3), max(ramp_out, 1e-3)
    m = 1.0 - a - b
    if m < 0:
        a, b, m = a / (a + b), b / (a + b), 0.0
    vmax = 1.0 / (a / 2 + m + b / 2)

    def S(t):
        if t <= a:
            return vmax * (t / 2 - a / (2 * math.pi) * math.sin(math.pi * t / a))
        if t <= a + m:
            return vmax * (a / 2 + (t - a))
        q = t - a - m
        return vmax * (a / 2 + m + q / 2 + b / (2 * math.pi) * math.sin(math.pi * q / b))

    return np.array([S(x) for x in u])


CURVES = {"smooth": (0.5, 0.5), "steady": (0.2, 0.2), "accelerate": (0.45, 0.5), "decelerate": (0.5, 0.45)}
ASPECT = 16 / 9
# gia tốc ngang a ở khoảng cách d làm hướng nhìn tới chủ thể đổi a/d rad/s²: trên màn hình "giật" là cái đó, không phải m/s².
# 0,15 rad/s² ≈ 8,6°/s² (sườn cos lên 30°/s trong 1 s đã cần ~47°/s²) -> trần = max(trần gốc, 0,15 × d)
JERK_ANG = 0.15


def _accel_cap(ctx, spec: dict, dist: float) -> float:
    base = float(spec.get("max_accel", ctx.defaults.get("max_accel", 15.0)))
    return max(base, JERK_ANG * dist)


def _aim_dist(pos: np.ndarray, aim: list) -> np.ndarray:
    pts = np.array([k["point"] for k in aim], float)
    return np.linalg.norm(pos[:, None, :] - pts[None, :, :], axis=2).min(axis=1)


def _smooth_keys(w, keys, field):
    """Nội suy khoá theo chỉ số điểm bay w (smoothstep giữa 2 khoá liền kề)."""
    ws = np.array([k["w"] for k in keys], float)
    vals = np.array([k[field] for k in keys], float)
    if len(keys) == 1:
        return np.repeat(vals[:1], len(w), axis=0)
    i = np.clip(np.searchsorted(ws, w, side="right") - 1, 0, len(ws) - 2)
    t = np.clip((w - ws[i]) / np.maximum(ws[i + 1] - ws[i], 1e-9), 0, 1)
    t = t * t * (3 - 2 * t)
    return vals[i] + (vals[i + 1] - vals[i]) * t[:, None] if vals.ndim == 2 else vals[i] + (vals[i + 1] - vals[i]) * t


def _blend_pos(w, keys):
    """(chỉ số khoá trái, hệ số 0..1 sang khoá phải) cho từng khung."""
    ws = np.array([k["w"] for k in keys], float)
    if len(keys) == 1:
        return np.zeros(len(w), int), np.zeros(len(w))
    i = np.clip(np.searchsorted(ws, w, side="right") - 1, 0, len(ws) - 2)
    return i, np.clip((w - ws[i]) / np.maximum(ws[i + 1] - ws[i], 1e-9), 0, 1)


def _dominant_key(w, keys):
    ws = np.array([k["w"] for k in keys], float)
    mids = (ws[:-1] + ws[1:]) / 2 if len(ws) > 1 else np.array([])
    return np.searchsorted(mids, w, side="right")


def frame_basis(pos, look, roll_deg):
    f = np.asarray(look, float) - np.asarray(pos, float)
    f /= max(np.linalg.norm(f), 1e-9)
    r = np.cross(f, [0.0, 0.0, 1.0])
    nr = np.linalg.norm(r)
    r = r / nr if nr > 1e-9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(r, f)
    a = math.radians(roll_deg)
    return f, math.cos(a) * r + math.sin(a) * u, -math.sin(a) * r + math.cos(a) * u


def project_point(frame: dict, P, aspect: float = ASPECT):
    """Toạ độ chuẩn hoá (−1..1, x phải, y lên) của điểm P trong khung (cảm biến 36 mm ngang như Blender)."""
    f, r, u = frame_basis(frame["pos"], frame["look"], frame.get("roll_deg", 0.0))
    v = np.asarray(P, float) - np.asarray(frame["pos"], float)
    z = float(np.dot(v, f))
    if z <= 1e-6:
        return math.inf, math.inf
    th = (LENS.SENSOR_W / 2) / LENS.frame_lens_mm(frame)
    return float(np.dot(v, r) / z / th), float(np.dot(v, u) / z / (th / aspect))


def aim_forward(cam, S, screen, lens_mm, roll_deg, aspect: float = ASPECT):
    """Hướng nhìn (giữ chân trời thẳng trước khi roll) để điểm S rơi đúng toạ độ màn hình `screen` — lời giải đóng."""
    th = (LENS.SENSOR_W / 2) / np.asarray(lens_mm, float)
    a = screen[:, 0] * th
    b = screen[:, 1] * th / aspect
    rr = np.radians(roll_deg)
    a0 = a * np.cos(rr) - b * np.sin(rr)
    b0 = a * np.sin(rr) + b * np.cos(rr)
    n = np.sqrt(a0 * a0 + b0 * b0 + 1)
    a1, b1, f1 = a0 / n, b0 / n, 1 / n
    v = S - cam
    v = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    A = np.sqrt(b1 * b1 + f1 * f1)
    th_ = np.arcsin(np.clip(v[:, 2] / A, -1, 1)) - np.arctan2(b1, f1)
    th_ = np.clip(th_, -math.radians(89.0), math.radians(89.0))
    p = f1 * np.cos(th_) - b1 * np.sin(th_)
    psi = np.arctan2(v[:, 1], v[:, 0]) + np.arctan2(a1, p)
    return np.stack([np.cos(th_) * np.cos(psi), np.cos(th_) * np.sin(psi), np.sin(th_)], -1)


# ======================= Chấm luật quay (1.7) =======================
def _fmt(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def _ranges(mask):
    out, start = [], None
    for i, m in enumerate(list(mask) + [False]):
        if m and start is None:
            start = i
        elif not m and start is not None:
            out.append((start, i - 1))
            start = None
    return out


def _violation(rule, hard, f0, f1, fps, text, pins_t=()):
    t0, t1 = f0 / fps, f1 / fps
    pin = next((n for n, tp in pins_t if t0 - 1.0 <= tp <= t1 + 1.0), None)
    msg = f"giây {_fmt(t0)}–{_fmt(t1)}: {text}" + (f" (do điểm ghim số {pin})" if pin else "")
    return {"rule": rule, "hard": hard, "f0": int(f0), "f1": int(f1), "t0": round(t0, 2), "t1": round(t1, 2), "msg": msg, "pin": pin}


# ======================= Bộ giải chung =======================
def solve_spec(spec: dict, ctx: Ctx) -> dict:
    """Điểm bay (thô hoặc bung từ công thức) -> khung hình + báo cáo + vi phạm luật quay."""
    fps = int(spec.get("fps", 24))
    dur = float(spec["duration_sec"])
    n = max(2, int(round(dur * fps)))
    T = ctx.tunnel
    wps = spec["waypoints"]
    nw = len(wps)
    if nw < 2:
        raise ValueError("cần ít nhất 2 điểm bay")
    aim = spec.get("aim") or None
    check = aim or spec.get("subject_check") or None
    has_look = all("look" in w for w in wps)
    if not has_look and not aim:
        raise ValueError("mỗi điểm bay cần 'look' hoặc bản đặt có 'aim' (chủ thể)")
    pos = np.array([_resolve_ctx(ctx, w, "pos") for w in wps], float)
    per = 200
    dense = centripetal_cr(pos, samples_per_seg=per)
    seg = np.linalg.norm(np.diff(dense, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    timing = spec.get("timing")
    hs, he = (timing.get("hold", [0.0, 0.0]) if timing else (0.0, 0.0))
    if all("t" in w for w in wps):
        tk = [float(w["t"]) for w in wps]
        sk = cum[np.arange(nw) * per]
        if timing:  # khung ngoài [t đầu, t cuối] đứng yên = nhịp giữ; vận tốc 0 ở hai mép để không giật
            s_t = _pchip(tk, sk, np.clip(np.linspace(0, dur, n), tk[0], tk[-1]), zero_ends=True)
        else:
            s_t = _pchip(tk, sk, np.linspace(tk[0], tk[-1], n))
        idx = np.interp(s_t, cum, np.arange(len(dense)))
    elif timing:
        ri, ro = CURVES.get(timing.get("curve", "smooth"), CURVES["smooth"])
        tt = np.linspace(0, dur, n)
        move = max(dur - hs - he, 1e-6)
        # sườn tốc quá gắt cho quãng dài (vd "steady" 128 m trong 5 s = 51 m/s²): nới sườn về phía 0,5 tới khi đỉnh gia tốc
        # pi*L/(2*r*(1-r)*T^2) lọt trần chấm (theo khoảng cách gần nhất tới chủ thể); hết nới được thì giữ 0,5
        cap = _accel_cap(ctx, spec, float(np.min(_aim_dist(pos, aim))) if aim else 0.0)
        need = math.pi * cum[-1] / (2 * 0.85 * cap * move * move)  # chừa 15 % vì quãng dày đặc + khoảng cách đổi dọc đường
        r_min = 0.5 if need >= 0.25 else (1 - math.sqrt(1 - 4 * need)) / 2
        ri, ro = max(ri, r_min), max(ro, r_min)
        prog = _profile((tt - hs) / move, ri, ro)
        # "slow" từng điểm (vd trong hầm = 3): thời gian mỗi mét tỉ lệ độ chậm, làm mượt ~1 chặng để không giật khi đổi nhịp
        slow = np.interp(np.arange(len(dense)) / per, np.arange(nw), [float(w.get("slow", 1.0)) for w in wps])
        if np.ptp(slow) > 1e-6:
            kk = per
            win = np.hanning(2 * kk + 1)
            slow = np.convolve(np.pad(slow, kk, mode="edge"), win / win.sum(), mode="same")[kk:-kk]
        tau = np.concatenate([[0], np.cumsum(seg * slow[:-1])])
        idx = np.interp(prog * tau[-1], tau, np.arange(len(dense)))
    else:
        # tham số theo chiều dài cung, dồn tốc ở giữa (ease in/out) -> tốc độ đều, không giật
        s = cum / max(cum[-1], 1e-6)
        u = np.linspace(0, 1, n)
        eased = u * u * (3 - 2 * u)
        eased = 0.25 * u + 0.75 * eased  # không đứng hẳn ở hai đầu
        idx = np.interp(eased, s, np.arange(len(dense)))
    cam = np.stack([np.interp(idx, np.arange(len(dense)), dense[:, k]) for k in range(3)], -1)
    wpi = np.clip(idx / per, 0, nw - 1)

    def_lens = float(spec["lens_mm"]) if spec.get("lens_mm") else LENS.hfov_to_mm(float(spec.get("fov_deg", 50.0)))
    lens_wp = [float(w["lens_mm"]) if w.get("lens_mm") else (LENS.hfov_to_mm(float(w["fov_deg"])) if w.get("fov_deg") else def_lens) for w in wps]
    roll_wp = [float(w.get("roll_deg", 0.0)) for w in wps]
    lens = _pchip(np.arange(nw), lens_wp, wpi) if len(set(lens_wp)) > 1 else np.full(n, lens_wp[0])
    roll = _pchip(np.arange(nw), roll_wp, wpi) if len(set(roll_wp)) > 1 else np.full(n, roll_wp[0])

    tgt = None
    if has_look:
        look = np.array([_resolve_ctx(ctx, w, "look") for w in wps], float)
        dense_look = centripetal_cr(look, samples_per_seg=per)
        tgt = np.stack([np.interp(idx * (len(dense_look) - 1) / (len(dense) - 1), np.arange(len(dense_look)), dense_look[:, k]) for k in range(3)], -1)
        # điểm nhìn nội suy giữa 2 mục tiêu có thể chui vào sườn đồi -> giữ nó trên mặt đất >= 3 m (trừ khi nhìn trong hầm)
        if ctx.hm is not None:
            for t in tgt:
                if tunnel_clearance(T, t) == -math.inf:
                    t[2] = max(t[2], max(WH.sample(ctx.hm, t[0], t[1]), L.SEA_LEVEL) + 3.0)

    dflt = ctx.defaults
    min_agl = float(spec.get("min_agl", dflt.get("min_agl", 8.0)))
    min_gap = float(spec.get("min_house_gap", dflt.get("min_gap", 5.0)))
    agl_water = float(spec.get("min_agl_water", min_agl))
    in_tun = np.array([tunnel_clearance(T, p) > 0 for p in cam])
    lifted = 0
    for _ in range(0 if spec.get("no_lift") else 6):
        need = np.zeros(n)
        for i, p in enumerate(cam):
            if in_tun[i]:
                continue  # trong lòng hầm: không đo độ cao so với mặt đất phía trên
            req = agl_water if ctx.is_water(p[0], p[1]) else min_agl
            need[i] = max(need[i], ctx.floor(p[0], p[1]) + req - p[2])
            for b in ctx.near(p, min_gap):
                if b.gap(p) < min_gap:
                    need[i] = max(need[i], b.z1 + min_gap - p[2])
        if need.max() <= 1e-3:
            break
        # gò nâng trải rộng theo độ cao phải nâng: gò cos cao h, rộng T có đỉnh gia tốc 2π²h/T² -> giữ ~<= 8 m/s² nếu cú máy đủ dài
        k = max(3, fps, min(n // 3, int(fps * math.pi * math.sqrt(max(float(need.max()), 0.0) / 4.0) / 2)))
        kernel = np.hanning(2 * k + 1)
        bump = np.array([np.max(need[max(0, i - k) : i + k + 1] * kernel[max(0, k - i) : k + min(n - i, k + 1)]) for i in range(n)])
        lift = np.maximum(bump, need)
        if in_tun.any():  # GĐ5 (s07): gò nâng cắt cụt ở miệng hầm làm máy rơi 6 m trong 1 khung -> thoải về 0 trong ~2,5 s trước hầm
            ti = np.where(in_tun)[0]
            gap_f = np.min(np.abs(np.arange(n)[:, None] - ti[None, :]), axis=1)
            lift = lift * np.clip(gap_f / (2.5 * fps), 0.0, 1.0)
        cam[:, 2] += np.where(in_tun, 0.0, lift)
        lifted += 1
        in_tun = np.array([tunnel_clearance(T, p) > 0 for p in cam])

    # chủ thể theo từng khung (khoá theo chỉ số điểm bay, chuyển mượt giữa các chủ thể của cú máy dài)
    S = scr = rad = dom = None
    if check:
        keys = sorted(check, key=lambda k: k["w"])
        S = _smooth_keys(wpi, keys, "point")
        scr = _smooth_keys(wpi, [{**k, "screen": k.get("screen", [0, 0])} for k in keys], "screen")
        rad = _smooth_keys(wpi, [{**k, "radius": k.get("radius", 10.0)} for k in keys], "radius")
        dom = [keys[j] for j in _dominant_key(wpi, keys)]
        bi, bt = _blend_pos(wpi, keys)
        # đang chuyển điểm nhìn giữa 2 chủ thể khác nhau: điểm nhìn là điểm lơ lửng, không phải chủ thể để "bị che"
        moving_eye = np.array([len(keys) > 1 and keys[a].get("id") != keys[min(a + 1, len(keys) - 1)].get("id") and 0.15 < t < 0.85 for a, t in zip(bi, bt)])
        if ctx.hm is not None:
            for i in np.where(moving_eye)[0]:
                if tunnel_clearance(T, S[i]) == -math.inf:
                    S[i][2] = max(S[i][2], ctx.floor(S[i][0], S[i][1]) + 3.0)
    if aim and spec.get("lens_keep_size"):  # dolly zoom: tiêu cự tỉ lệ khoảng cách -> cỡ chủ thể đứng yên
        d = np.linalg.norm(S - cam, axis=1)
        lens = lens[0] * d / max(d[0], 1e-6)
    if aim:
        fwd = aim_forward(cam, S, scr, lens, roll)
        dist = np.maximum(np.linalg.norm(S - cam, axis=1), 1.0)
        tgt = cam + fwd * dist[:, None]

    frames = [{"pos": [round(float(v), 3) for v in c], "look": [round(float(v), 3) for v in t], "fov_deg": round(LENS.mm_to_hfov(float(lm)), 3),
               "lens_mm": round(float(lm), 3), "roll_deg": round(float(rl), 3)} for c, t, lm, rl in zip(cam, tgt, lens, roll)]
    three = [{"pos": [f["pos"][0], f["pos"][2], -f["pos"][1]], "look": [f["look"][0], f["look"][2], -f["look"][1]], "fov_deg": f["fov_deg"],
              "lens_mm": f["lens_mm"], "roll_deg": f["roll_deg"]} for f in frames]

    # ---------- đo + chấm luật ----------
    out_idx = np.where(~in_tun)[0]
    floors = np.array([ctx.floor(cam[i][0], cam[i][1]) for i in range(n)])
    agl = np.array([cam[i][2] - floors[i] for i in out_idx]) if len(out_idx) else np.array([np.inf])
    tunnel_viol = int(sum(1 for i in out_idx if ctx.hm is not None and cam[i][2] < ctx.ground(cam[i][0], cam[i][1]) - 0.3))
    clear_in = [tunnel_clearance(T, cam[i]) for i in np.where(in_tun)[0]]
    gaps, gap_box = [], []
    for i in range(n):
        if in_tun[i]:
            gaps.append(math.inf)
            gap_box.append(None)
            continue
        g, b = ctx.min_gap(cam[i])
        gaps.append(g)
        gap_box.append(b)
    gaps = np.array(gaps)
    speed = np.linalg.norm(np.diff(cam, axis=0), axis=1) * fps
    accel = np.abs(np.diff(speed)) * fps if n > 2 else np.zeros(1)
    fw = np.array([frame_basis(f["pos"], f["look"], 0.0)[0] for f in frames])
    ang = np.degrees(np.arccos(np.clip(np.sum(fw[1:] * fw[:-1], axis=1), -1, 1))) * fps
    dl = np.abs(np.diff(lens)) * fps
    dr = np.abs(np.diff(roll)) * fps
    still = (speed <= 0.02 * max(speed.max(), 1e-6) + 1e-3) & (ang < 0.5) & (dl < 0.05) & (dr < 0.05)
    hold_s = int(np.argmin(still)) if not still.all() else n - 1
    hold_e = int(np.argmin(still[::-1])) if not still.all() else n - 1

    pins_t = []
    for k, w in enumerate(wps):
        if w.get("pin"):
            pins_t.append((int(w["pin"]), float(np.argmin(np.abs(wpi - k))) / fps))
    V = []
    pen = np.array([(not in_tun[i]) and (cam[i][2] - floors[i] < min(0.3, 0.5 * min_agl) or gaps[i] < 0.3) for i in range(n)])
    if ctx.hm is not None:
        pen |= np.array([(not in_tun[i]) and cam[i][2] < ctx.ground(cam[i][0], cam[i][1]) - 0.3 for i in range(n)])
    for f0, f1 in _ranges(pen):
        names = {gap_box[i].name for i in range(f0, f1 + 1) if gaps[i] < 0.3 and gap_box[i] is not None}
        what = "máy xuyên " + ", ".join(sorted(names)) if names else "máy chui xuống đất/mặt nước"
        V.append(_violation("collision", True, f0, f1, fps, what, pins_t))
    near_mask = (gaps < min_gap - 0.05) & ~pen & ~in_tun
    for f0, f1 in _ranges(near_mask):
        V.append(_violation("too_close", False, f0, f1, fps, f"máy sát {gap_box[f0].name if gap_box[f0] else 'khối'} hơn {_fmt(min_gap)} m", pins_t))

    occluded = 0
    in_frame_pct = framing_err = None
    if check:
        xy = np.array([project_point(f, s) for f, s in zip(frames, S)])
        inside = np.isfinite(xy[:, 0]) & (np.abs(xy[:, 0]) <= 0.97) & (np.abs(xy[:, 1]) <= 0.97)
        in_frame_pct = round(100.0 * inside.mean(), 2)
        for f0, f1 in _ranges(~inside):
            V.append(_violation("out_of_frame", True, f0, f1, fps, f"{dom[f0]['name']} trôi ra ngoài khung", pins_t))
        if aim:
            err = np.where(np.isfinite(xy[:, 0]), np.hypot(xy[:, 0] - scr[:, 0], (xy[:, 1] - scr[:, 1]) / ASPECT) / 2 * 100, 100.0)
            framing_err = round(float(err.max()), 2)
            for f0, f1 in _ranges(err > 5.0):
                V.append(_violation("framing", False, f0, f1, fps, f"{dom[f0]['name']} lệch khỏi điểm đặt {_fmt(err[f0:f1 + 1].max())}% bề ngang", pins_t))
        ok_until = float(spec.get("occlusion_ok_until_s", 0.0))
        blk = [None] * n
        for i in range(n):
            if in_tun[i] or i / fps < ok_until or moving_eye[i] or tunnel_clearance(T, S[i]) > 0:
                continue
            blk[i] = ctx.blocker(cam[i], S[i], skip_ids={dom[i].get("id")})
        occ = np.array([b is not None for b in blk])
        occluded = int(occ.sum())
        for f0, f1 in _ranges(occ):
            V.append(_violation("occluded", True, f0, f1, fps, f"{blk[f0]} che {dom[f0]['name']}", pins_t))
        # lia quá nhanh so với cỡ chủ thể trên màn hình (vật càng lớn đi càng chậm)
        th = (LENS.SENSOR_W / 2) / lens
        d = np.maximum(np.linalg.norm(S - cam, axis=1), 1e-6)
        frac = np.tan(np.arcsin(np.clip(rad / d, 0, 0.99))) / (th / ASPECT)
        cap = np.where(frac[:-1] > 0.5, 30.0, 45.0)
    else:
        if ctx.hm is not None:
            occluded = sum(1 for c, t, it in zip(cam, tgt, in_tun) if not it and tunnel_clearance(T, t) == -math.inf and los_blocked(ctx.hm, c, t))
        cap = np.full(max(1, n - 1), 45.0)
    for f0, f1 in _ranges(ang > cap):
        V.append(_violation("too_fast", False, f0, f1 + 1, fps, f"lia quá nhanh ({_fmt(ang[f0:f1 + 1].max())}°/s, trần {cap[f0]:.0f}°/s với chủ thể cỡ này)", pins_t))
    if not spec.get("roll_intent"):
        for f0, f1 in _ranges(np.abs(roll) > 0.5):
            V.append(_violation("horizon", False, f0, f1, fps, f"chân trời nghiêng {_fmt(np.abs(roll[f0:f1 + 1]).max())}° ngoài ý đồ", pins_t))
    d_subj = np.linalg.norm(S - cam, axis=1)[1:-1] if check and n > 2 else np.zeros(len(accel))
    acc_cap = np.array([_accel_cap(ctx, spec, float(x)) for x in d_subj]) if n > 2 else np.full(1, _accel_cap(ctx, spec, 0.0))
    for f0, f1 in _ranges(accel > acc_cap):
        V.append(_violation("jerky", False, f0, f1 + 2, fps, f"giật (gia tốc {_fmt(accel[f0:f1 + 1].max())} m/s², trần {_fmt(acc_cap[f0])} ở {_fmt(d_subj[f0] if check else 0)} m)", pins_t))
    if hold_s / fps < 0.4:
        V.append(_violation("no_hold", False, 0, hold_s, fps, f"thiếu nhịp giữ đầu cảnh ({_fmt(hold_s / fps)} s, cần ~0,5 s)"))
    if hold_e / fps < 0.4:
        V.append(_violation("no_hold", False, n - 1 - hold_e, n - 1, fps, f"thiếu nhịp giữ cuối cảnh ({_fmt(hold_e / fps)} s, cần ~0,5 s)"))
    V.sort(key=lambda v: (not v["hard"], v["f0"]))

    fin = lambda x, cap_=999.0: round(float(min(x, cap_)), 2)  # noqa: E731
    out = dict(spec)
    out.update(
        frames=frames,
        three_frames=three,
        violations=V,
        report={
            "frames": n,
            "min_agl_m": fin(agl.min()),
            "min_house_gap_m": fin(gaps[~in_tun].min()) if (~in_tun).any() else 999.0,
            "max_speed_mps": round(float(speed.max()), 1),
            "mean_speed_mps": round(float(speed.mean()), 1),
            "max_accel_mps2": round(float(accel.max()), 1) if n > 2 else 0.0,
            "lift_passes": lifted,
            "occluded_frames": int(occluded),
            "tunnel_frames": int(in_tun.sum()),
            "tunnel_violations": tunnel_viol,
            "min_tunnel_clear_m": round(float(min(clear_in)), 2) if clear_in else None,
            "penetrating_frames": int(pen.sum()),
            "subject_in_frame_pct": in_frame_pct,
            "framing_err_pct": framing_err,
            "max_horizon_roll_deg": round(float(np.abs(roll).max()), 3),
            "max_screen_speed_degps": round(float(ang.max()), 1),
            "hold_start_s": round(hold_s / fps, 2),
            "hold_end_s": round(hold_e / fps, 2),
            "lens_mm_range": [round(float(lens.min()), 2), round(float(lens.max()), 2)],
            "hard_violations": sum(1 for v in V if v["hard"]),
            "soft_violations": sum(1 for v in V if not v["hard"]),
        },
    )
    return out


def solve(spec: dict, hm: dict, houses) -> dict:
    """Cách gọi cũ (điểm bay thô, chướng ngại = 17 nhà)."""
    return solve_spec(spec, Ctx.from_houses(hm, houses))



# ======================= Lưu đường bay (thiết kế 5.8) + lệnh dòng lệnh (1.9) =======================
FILE_SCHEMA = "akunarch.flycam.v2"


def flycam_dir(scope: str) -> Path:
    """Thế giới mở: world/flycam/ (chung 2 đường bay cũ); dự án lẻ: projects/<slug>/flycam/."""
    if scope == "world":
        return L.WORLD_DIR / "flycam"
    if scope.startswith("project:"):
        return L.PROJECTS / scope.split(":")[1] / "flycam"
    raise ValueError(f"phạm vi lạ: {scope!r}")


def safe_id(s: str) -> str:
    import flycam_scene as SC

    out = "".join(c if c.isalnum() else "-" for c in SC.fold(s or "duong-bay"))
    out = "-".join(x for x in out.split("-") if x)[:60]
    return out or "duong-bay"


def save_result(res: dict, path: Path, *, fid: str, name: str = "", prompt: str = "", ai: dict | None = None) -> Path:
    import datetime as _dt

    now = _dt.datetime.now().astimezone().isoformat(timespec="seconds")
    old = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    d = dict(res)
    d.update(schema=FILE_SCHEMA, id=fid, name=name or res.get("name") or fid, prompt=prompt or old.get("prompt", ""), ai=ai or old.get("ai") or {},
             created_at=old.get("created_at", now), updated_at=now)
    if d.get("frames"):
        d["fov_deg"] = d["frames"][0]["fov_deg"]  # tương thích export_chunks / Selorson cũ
        d["lens_mm"] = d["frames"][0]["lens_mm"]
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    return path


def list_saved(folder: Path) -> list[dict]:
    out = []
    for f in sorted(folder.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        out.append({"id": f.stem, "path": str(f), "name": d.get("name", f.stem), "duration_sec": d.get("duration_sec"),
                    "recipe": (d.get("recipe") or {}).get("id"), "prompt": d.get("prompt", ""), "updated_at": d.get("updated_at"),
                    "frames": len(d.get("frames") or []), "hard_violations": (d.get("report") or {}).get("hard_violations")})
    return out


def _arg(argv, key, default=None):
    return argv[argv.index(key) + 1] if key in argv and argv.index(key) + 1 < len(argv) else default


def _emit(obj, out: str | None):
    txt = json.dumps(obj, ensure_ascii=False, indent=1)
    if out:
        Path(out).write_text(txt, encoding="utf-8")
    else:
        print(txt)


def _load_ctx(scope: str, db: str | None):
    import flycam_scene as SC

    scene = SC.load_scene(scope, db_path=Path(db) if db else None)
    return scene, Ctx.from_scene(scene)


def main(argv: list[str]) -> int:
    import time as _time

    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
    if not argv:
        print(__doc__)
        return 2
    cmd = argv[0]
    out = _arg(argv, "--out")
    db = _arg(argv, "--db")
    if cmd == "scene":
        import flycam_scene as SC

        scene = SC.load_scene(argv[1], db_path=Path(db) if db else None)
        _emit(SC.brief(scene) if "--brief" in argv else scene, out)
        print("[FLYCAM_OK]", json.dumps({"items": len(scene["items"])}))
        return 0
    if cmd == "recipes":
        import flycam_recipes as R

        _emit(R.library(), out)
        print("[FLYCAM_OK]", json.dumps({"recipes": len(R.RECIPES)}))
        return 0
    if cmd == "prompt":
        import flycam_recipes as R
        import flycam_scene as SC

        scope = _arg(argv, "--scope", "world")
        scene = SC.load_scene(scope, db_path=Path(db) if db else None)
        cur = _arg(argv, "--current")
        vio = _arg(argv, "--violations")
        d = R.ai_prompt(scene, _arg(argv, "--text", ""), float(_arg(argv, "--seconds", "8")),
                        current=json.loads(Path(cur).read_text(encoding="utf-8")) if cur else None,
                        violations=json.loads(Path(vio).read_text(encoding="utf-8")) if vio else None)
        _emit(d, out)
        print("[FLYCAM_OK]", json.dumps({"mode": d["mode"], "chars": len(d["system"]) + len(d["user"])}))
        return 0
    if cmd == "list":
        scope = _arg(argv, "--scope", "world")
        folder = Path(_arg(argv, "--save-dir") or flycam_dir(scope))
        items = list_saved(folder)
        _emit(items, out)
        print("[FLYCAM_OK]", json.dumps({"count": len(items)}))
        return 0
    if cmd == "solve":
        import flycam_recipes as R

        t0 = _time.perf_counter()
        scope = _arg(argv, "--scope", "world")
        src = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        meta = src if isinstance(src, dict) else {}
        opts = src if isinstance(src, list) else (src.get("options") if "options" in src else [src])
        scene, ctx = _load_ctx(scope, db)
        results, saved = [], []
        fid = safe_id(_arg(argv, "--id") or meta.get("id") or meta.get("name") or "duong-bay")
        folder = Path(_arg(argv, "--save-dir") or flycam_dir(scope))
        for k, o in enumerate(opts, start=1):
            try:
                if isinstance(o, dict) and "recipe" in o:
                    r = R.solve_order(o, scene, ctx)
                else:  # đường bay thô (tệp cũ / điểm kéo tay không theo công thức)
                    r = solve_spec({kk: vv for kk, vv in o.items() if kk not in ("frames", "three_frames", "report", "violations")}, ctx)
                    r["scope"] = scope
            except (ValueError, KeyError) as e:
                results.append({"error": str(e), "option": k})
                continue
            results.append(r)
            if "--save" in argv:
                name = meta.get("name") or (r.get("order") or {}).get("title") or fid
                sid = fid if len(opts) == 1 else f"{fid}-pa{k}"
                saved.append(str(save_result(r, folder / f"{sid}.json", fid=sid, name=f"{name} · PA{k}" if len(opts) > 1 else name,
                                             prompt=meta.get("prompt", ""), ai=meta.get("ai"))))
        _emit({"scope": scope, "results": results, "saved": saved}, out)
        summ = [{"recipe": (r.get("recipe") or {}).get("id"), "hard": r["report"]["hard_violations"], "soft": r["report"]["soft_violations"]} if "report" in r else {"error": r["error"]} for r in results]
        print("[FLYCAM_OK]", json.dumps({"seconds": round(_time.perf_counter() - t0, 2), "results": summ, "saved": len(saved)}, ensure_ascii=False))
        return 0
    # cách gọi cũ: python flycam.py <waypoints.json> — ghi đè tệp, chướng ngại = 17 nhà
    path = Path(cmd)
    spec = json.loads(path.read_text(encoding="utf-8"))
    houses = L.attach_bounds()
    hm = WH.load(L.WORLD_DIR / "data" / "heightmap_2m.npz")
    res = solve(spec, hm, houses)
    path.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("[FLYCAM_OK]", json.dumps(res["report"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
