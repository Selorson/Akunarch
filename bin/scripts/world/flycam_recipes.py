"""Thư viện công thức quay Flycam (thiết kế mục 5.3) + bản đặt hàng (khuôn chung cho đường chat MCP và ô AI trong app).

Mỗi công thức là một MẪU CÓ THAM SỐ tính theo chủ thể (không phải đường bay cố định): hàm (chủ thể, số giây, tham số,
bối cảnh) -> vài ứng viên điểm bay (xếp tốt trước) + tiêu cự/roll + đường cong tốc độ + chỗ đặt chủ thể trên màn hình.
`solve_order` thử lần lượt tối đa 3 ứng viên, giữ bản ít vi phạm cứng nhất (bộ giải "tự sửa trước" — thiết kế 8.1).

Bản đặt hàng: {"recipe", "subject": id | [id, ...], "duration_sec", "params"?, "pins"?: [{"u": 0..1, "pos": [X,Y,Z]}],
"title"?, "intent"?}. Ghim = điểm tuyệt đối thay điểm công thức gần nhất theo tiến độ `u` (thiết kế 8.2).
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

import flycam as FC
import flycam_scene as SC

SCHEMA_PATH = Path(__file__).resolve().parent / "flycam_order.schema.json"
FPS = 24
DUR_MIN, DUR_MAX = 2.0, 120.0

RULES_VI = [
    "Chân trời luôn thẳng (trừ công thức có xoay máy chủ ý: nhìn thẳng từ trên xuống).",
    "Chủ thể nằm trong khung suốt cú máy, đúng chỗ công thức đặt (đường 1/3, hoặc giữa khung khi đối xứng); bộ giải tự quay máy giữ chủ thể.",
    "Tốc độ lia có trần: ≤ 45°/s, chủ thể chiếm hơn nửa khung thì ≤ 30°/s (vật càng lớn đi càng chậm); gia tốc mượt, không giật.",
    "Nhịp giữ ~0,5 s ở đầu và cuối cảnh.",
    "Không để đất/nhà che chủ thể, không xuyên đất/nhà/đồ vật; trong hầm Khu 9 giữ khoảng hở tới vách/trần.",
    "Khung xem có khung cine 2,39:1 + lưới 1/3; tệp xuất vẫn 16:9.",
    "3 phương án phải dùng 3 công thức KHÁC nhau; tham số trong giới hạn; số giây đúng như anh đặt.",
]


def P(default, lo, hi, vi):
    return {"default": default, "min": lo, "max": hi, "vi": vi}


@dataclass
class Recipe:
    id: str
    name_vi: str
    feel_vi: str
    inspiration: str
    dur: tuple  # (min, max, gợi ý)
    params: dict
    build: Callable
    multi: bool = False  # cần ≥ 2 chủ thể


# ---------------- chủ thể ----------------
class Subj:
    def __init__(self, it: dict):
        b = it["box"]
        self.id, self.name, self.kind = it["id"], it["name"], it["kind"]
        self.xy = np.array(b["c"], float)
        self.hx, self.hy = b["half"]
        self.base, self.top = float(b["z0"]), float(b["z1"])
        self.H = max(self.top - self.base, 0.5)
        self.mid = (self.base + self.top) / 2
        self.R = math.hypot(self.hx, self.hy)
        self.size = max(self.R, 0.5 * self.H, 1.0)
        self.radius = 0.5 * math.sqrt((2 * self.hx) ** 2 + (2 * self.hy) ** 2 + self.H**2)
        self.front = np.array(it["front"], float) if it.get("front") else None

    def point(self, frac: float = 0.5) -> list[float]:
        xy = self.xy
        if self.kind == "waterfall" and self.front is not None:  # tâm hộp thác nằm trong vách đá: nhắm vào mặt nước phía trước
            xy = xy + self.front * min(self.hx, self.hy)
        return [float(xy[0]), float(xy[1]), self.base + frac * self.H]

    def key(self, w=0.0, screen=(0.0, 0.0), frac=0.5) -> dict:
        return {"w": float(w), "point": self.point(frac), "screen": [float(screen[0]), float(screen[1])], "id": self.id, "name": self.name, "radius": self.radius}

    def front_bearing(self) -> float:
        if self.front is None:
            return -90.0
        return math.degrees(math.atan2(self.front[1], self.front[0]))


def d2(b_deg: float) -> np.ndarray:
    a = math.radians(b_deg)
    return np.array([math.cos(a), math.sin(a)])


def at(S: Subj, b_deg: float, dist: float, z: float) -> list[float]:
    p = S.xy + d2(b_deg) * dist
    return [float(p[0]), float(p[1]), float(z)]


def dflt(ctx: FC.Ctx, key: str, fallback: float) -> float:
    return float(ctx.defaults.get(key, fallback))


def score_path(ctx: FC.Ctx, S: Subj, pts, min_agl: float, aim_frac=0.5, allow_block_until=0.0, front_pref: float | None = None) -> float:
    """Chấm nhanh 1 ứng viên trên đường gấp khúc (không giải đầy đủ): bị che, phải nâng, sát khối."""
    pts = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)]) / max(seg.sum(), 1e-6)
    tgt = np.array(S.point(aim_frac))
    sc = 0.0
    gap = dflt(ctx, "min_gap", 5.0)
    for u in np.linspace(0, 1, 20):
        p = np.array([np.interp(u, cum, pts[:, k]) for k in range(3)])
        if u >= allow_block_until and ctx.blocker(p, tgt, skip_ids={S.id}) is not None:
            sc += 3.0
        lack = ctx.floor(p[0], p[1]) + min_agl - p[2]
        if lack > 0:
            sc += 0.3 + lack / S.size
        g, _ = ctx.min_gap(p, gap + 1)
        if g < gap:
            sc += 1.0
    if front_pref is not None:
        sc += front_pref
    return sc


def env_floor(ctx: FC.Ctx, a, b, n: int = 16) -> float:
    """Mặt cứng cao nhất dọc đoạn a->b (mặt bằng) — để bay thấp bám bao địa hình thay vì để bộ giải nâng gò."""
    a, b = np.asarray(a[:2], float), np.asarray(b[:2], float)
    return max(ctx.floor(*(a + (b - a) * u)) for u in np.linspace(0, 1, n))


def densify(ctx: FC.Ctx, pts: list, step: float, clear: float) -> tuple[list, list]:
    """Chia chặng dài thành điểm cách <= step (z không thấp hơn bao địa hình + clear). Trả (điểm mới, chỉ số cũ -> mới)."""
    out, idx = [pts[0]], [0]
    for a, b in zip(pts[:-1], pts[1:]):
        if isinstance(a, dict) or isinstance(b, dict):
            out.append(b)
            idx.append(len(out) - 1)
            continue
        d = math.dist(a[:2], b[:2])
        k = int(d // step)
        for j in range(1, k + 1):
            u = j / (k + 1)
            q = [a[i] + (b[i] - a[i]) * u for i in range(3)]
            lo = [a[i] + (b[i] - a[i]) * max(0, u - 0.5 / (k + 1)) for i in range(2)]
            hi = [a[i] + (b[i] - a[i]) * min(1, u + 0.5 / (k + 1)) for i in range(2)]
            q[2] = max(q[2], env_floor(ctx, lo, hi, 8) + clear)
            out.append(q)
        out.append(b)
        idx.append(len(out) - 1)
    return out, idx


def raise_for_los(ctx: FC.Ctx, pts: list, keys: list, upto: int | None = None, step: float = 10.0, cap: float = 250.0) -> None:
    """Đoạn bay nào bị đồi/khối che chủ thể đang nhìn (khoá gần nhất theo chỉ số) thì nâng 2 đầu đoạn tới khi thấy
    (kiểm cả điểm giữa đoạn, vì nâng riêng điểm bay thì đoạn nối vẫn có thể chui sau sườn núi). Chỉ xét pts[:upto]."""
    ws = np.array([k["w"] for k in keys], float)
    n = len(pts) if upto is None else upto

    def tgt_at(w):
        k = keys[int(np.argmin(np.abs(ws - w)))]
        return np.array(k["point"], float), k.get("id")

    for j in range(n):
        if isinstance(pts[j], dict):
            continue
        for u in ((0.0, 0.33, 0.66) if j + 1 < n and not isinstance(pts[j + 1], dict) else (0.0,)):
            up = 0.0
            while up < cap:
                a_, b_ = np.array(pts[j], float), np.array(pts[j + 1] if u else pts[j], float)
                q = a_ + (b_ - a_) * u
                tgt, sid = tgt_at(j + u)
                if ctx.blocker(q, tgt, skip_ids={sid}) is None:
                    break
                pts[j][2] += step
                if u:
                    pts[j + 1][2] += step
                up += step


CINE = 2.39


def fit_dist(S: "Subj", lens_mm: float, frac: float = 0.72, height: float | None = None) -> float:
    """Khoảng cách (từ tâm chủ thể) để CẢ KHỐI lọt khung cine 2,39:1: cao chiếm <= frac chiều cao khung cine,
    rộng không tràn mép khi đứng đường 1/3 (GĐ5: vòng ôm/dolly cũ đứng 44 m cắt mất đỉnh tháp 33 m)."""
    th = 18.0 / lens_mm  # tan nửa góc ngang (cảm biến 36 mm)
    tv = th / CINE  # tan nửa góc dọc của khung cine
    h = S.H if height is None else height
    return max(h / (2 * frac * tv), S.R / (0.6 * frac * th))


def ranked(cands: list[tuple[float, dict]], k: int = 3) -> list[dict]:
    return [c for _, c in sorted(cands, key=lambda x: x[0])[:k]]


def behind_penalty(S: Subj, b: float, w: float = 1.5) -> float:
    if S.front is None:
        return 0.0
    return w * max(0.0, -float(np.dot(d2(b), S.front)))


def holds(dur: float) -> list[float]:
    h = 0.5 if dur >= 4 else 0.3
    return [h, h]


def max_travel(ctx: FC.Ctx, dur: float, d_near: float) -> float:
    """Quãng thẳng dài nhất đi được trong cú máy mà không giật: sườn mượt nhất có đỉnh gia tốc 2*pi*L/T^2 (máy dolly/cẩu thật cũng vậy)."""
    move = dur - sum(holds(dur))
    return 0.85 * FC._accel_cap(ctx, {}, d_near) * move * move / (2 * math.pi)


def base_spec(pts, keys, dur, curve="smooth", lens=35.0, **extra) -> dict:
    return {"waypoints": [{"pos": [round(float(v), 3) for v in p]} for p in pts], "aim": keys, "timing": {"hold": holds(dur), "curve": curve},
            "lens_mm": lens, **extra}


# ---------------- 10 công thức ----------------
def b_orbit(subs, dur, p, ctx):
    S = subs[0]
    r = max(p["radius_k"] * S.size + S.R, fit_dist(S, p["lens_mm"]))
    dirn = 1 if p["direction"] >= 0 else -1
    nseg = max(2, math.ceil(p["arc_deg"] / 30))
    # GĐ5 (s10): vòng 360° trong 12 s là lia ~63°/s dù bộ giải mượt cỡ nào -> nói rõ số giây hợp với trần 30°/s
    move = dur - sum(holds(dur))
    need = math.ceil(1.25 * p["arc_deg"] / 30.0 + sum(holds(dur)))
    notes = [f"arc_deg: vòng {p['arc_deg']:g}° trong {dur:g} s lia quá nhanh cho vòng ôm trang trọng; nên ≥ {need} s hoặc giảm góc vòng"] if 1.25 * p["arc_deg"] / move > 30.0 else []
    fb = S.front_bearing()
    starts = [fb + p["start_deg"]] if p["auto_start"] < 0.5 else [fb + p["start_deg"] + a for a in range(-180, 180, 20)]
    elevs = [p["elev_deg"]] + ([e for e in (p["elev_deg"] + 12, p["elev_deg"] + 25) if e <= 60] if p["auto_start"] >= 0.5 else [])
    cands = []
    for el in elevs:  # bị đồi che thì nâng góc ngẩng (phạt nhẹ khi lệch góc đặt hàng)
        z = S.mid + r * math.tan(math.radians(el))
        for b0 in starts:
            pts = [at(S, b0 + dirn * p["arc_deg"] * i / nseg, r, z) for i in range(nseg + 1)]
            mid_b = b0 + dirn * p["arc_deg"] / 2
            s = score_path(ctx, S, pts, dflt(ctx, "min_agl", 8), front_pref=behind_penalty(S, mid_b) + 0.002 * abs(((b0 - fb - p["start_deg"]) + 180) % 360 - 180) + 0.04 * (el - p["elev_deg"]))
            cands.append((s, base_spec(pts, [S.key(0, (-dirn / 3, 0))], dur, "steady", p["lens_mm"], notes=notes)))
    return ranked(cands)


def b_hero_reveal(subs, dur, p, ctx):
    S = subs[0]
    D = max(p["dist_k"] * S.size + S.R, 1.15 * fit_dist(S, p["lens_mm"]))
    agl = dflt(ctx, "min_agl", 8)
    tgt = np.array(S.point(0.6))
    cands = []
    for b in np.arange(0, 360, 10.0):
        p0 = np.array(at(S, b, D, 0))
        p0[2] = ctx.floor(p0[0], p0[1]) + agl + 2.0
        if ctx.blocker(p0, tgt, skip_ids={S.id}) is None:
            continue
        fwd = -d2(b) * 0.15 * D
        pe = p0.copy()
        pe[:2] += fwd
        zv = None
        for z in np.arange(p0[2], S.top + 4 * S.size, max(1.0, 0.05 * S.size)):
            pe[2] = z
            if ctx.blocker(pe, tgt, skip_ids={S.id}) is None:
                zv = z
                break
        if zv is None:
            continue
        ze = zv + 0.35 * S.H + 0.15 * S.size
        pm = (p0 + pe) / 2
        pm[2] = p0[2] + 0.3 * (ze - p0[2])
        pe[2] = ze
        pts = [p0, pm, pe]
        s = score_path(ctx, S, pts, agl, aim_frac=0.6, allow_block_until=0.6) + behind_penalty(S, b, 0.8) + 0.002 * (ze - p0[2])
        hs, he = holds(dur)
        cands.append((s, base_spec(pts, [S.key(0, (0, 0), 0.6)], dur, "smooth", p["lens_mm"], occlusion_ok_until_s=hs + 0.7 * (dur - hs - he))))
    if not cands:  # không có vật che (sân khấu phẳng): cẩu máy từ sát đất lên, tiền cảnh là chân công trình
        b = S.front_bearing()
        p0 = at(S, b, D, 0)
        p0[2] = ctx.floor(p0[0], p0[1]) + agl + 0.02 * S.size
        pe = at(S, b, 0.85 * D, S.top + 0.5 * S.H)
        pm = [(a + c) / 2 for a, c in zip(p0, pe)]
        cands.append((0.0, base_spec([p0, pm, pe], [S.key(0, (0, 0), 0.6)], dur, "smooth", p["lens_mm"])))
    return ranked(cands)


def b_symmetric_push(subs, dur, p, ctx):
    S = subs[0]
    fb = S.front_bearing()
    z = S.base + p["height_frac"] * S.H
    d0, d1 = max(p["start_k"] * S.size + S.R, 1.1 * fit_dist(S, p["lens_mm"])), p["end_k"] * S.size + S.R
    d0_ok = d1 + max_travel(ctx, dur, d1)
    notes = [f"start_k: quãng đẩy {d0 - d1:.0f} m quá dài cho {dur:g} s, rút còn {d0_ok - d1:.0f} m để không giật (muốn đẩy xa hơn thì tăng số giây)"] if d0 > d0_ok + 0.5 else []
    d0 = min(d0, d0_ok)
    # GĐ5 (Pha): cuối cú đẩy không chứa trọn chủ thể thì điểm tụ dời dần lên phần trên (gương mặt / đỉnh) — bản cũ nhắm tâm, cắt đầu
    tv = 18.0 / p["lens_mm"] / CINE
    f_end = (max(S.mid, S.top - 0.8 * d1 * tv) - S.base) / S.H
    keys = [S.key(0, (0, 0))] + ([S.key(2, (0, 0), f_end)] if f_end > 0.52 else [])
    cands = []
    for k, b in enumerate((fb, fb + 90, fb - 90, fb + 180)):
        pts = [at(S, b, d0, z), at(S, b, (d0 + d1) / 2, z), at(S, b, d1, z)]
        cands.append((score_path(ctx, S, pts, dflt(ctx, "min_agl", 8)) + 0.4 * k, base_spec(pts, keys, dur, "steady", p["lens_mm"], notes=notes)))
    return ranked(cands)


def b_low_giant(subs, dur, p, ctx):
    S = subs[0]
    d = p["dist_k"] * S.size + S.R
    low = max(p["low_m"] if ctx.hm is not None else 0.04 * S.H, 0.05)
    dirn = 1 if p["direction"] >= 0 else -1
    fb = S.front_bearing()
    cands = []
    for b0 in [fb + a for a in range(-120, 121, 20)]:
        pts = []
        for i in range(3):
            q = at(S, b0 + dirn * p["drift_deg"] * i / 2, d, 0)
            q[2] = ctx.floor(q[0], q[1]) + low
            pts.append(q)
        s = score_path(ctx, S, pts, low * 0.8, aim_frac=p["aim_frac"]) + behind_penalty(S, b0, 0.6)
        cands.append((s, base_spec(pts, [S.key(0, (-dirn / 3, 0.25), p["aim_frac"])], dur, "steady", p["lens_mm"], min_agl=low * 0.8, min_agl_water=low * 0.8)))
    return ranked(cands)


def b_skim_rise(subs, dur, p, ctx):
    S = subs[0]
    D = p["dist_k"] * S.size + S.R
    hs, he = holds(dur)
    vmax = 28.0 if ctx.hm is not None else 1.2 * S.size
    D = min(D, S.R + vmax * (dur - hs - he) / 1.9 * 0.7)  # đỉnh tốc ≈ 1,9 × trung bình: giữ <= ~28 m/s để phanh cuối không giật
    low = p["low_m"] if ctx.hm is not None else max(0.05 * S.H, 0.05)
    # GĐ5: dừng lướt ở khoảng nhìn trọn chủ thể rồi vút lên tới độ cao còn thấy chân trời (chúc <= 18°) — bản cũ vút ngay sát
    # tháp, cuối cú máy chúc 47° nhìn nóc tháp
    d_end = min(max(S.R + 1.6 * S.size, 0.8 * fit_dist(S, p["lens_mm"])), S.R + 0.6 * (D - S.R))
    z_up = min(S.top + p["rise_k"] * S.H, S.mid + math.tan(math.radians(18)) * d_end)
    cands = []
    for b in np.arange(0, 360, 15.0):
        fr = [1.0, 0.75, 0.5, 0.25]  # chặng lướt thấp: bám bao địa hình từng đoạn
        xy = [at(S, b, d_end + (D - d_end) * f, 0) for f in fr]
        pts = []
        for i, q in enumerate(xy):
            lo = xy[max(0, i - 1)]
            hi = xy[min(len(xy) - 1, i + 1)]
            q[2] = max(env_floor(ctx, lo, q), env_floor(ctx, q, hi)) + low
            pts.append(q)
        c = at(S, b, d_end + (D - d_end) * 0.1, 0)
        c[2] = max(pts[-1][2], env_floor(ctx, pts[-1], c) + low) + 0.35 * max(0.0, z_up - pts[-1][2])
        pts.append(c)
        pts.append(at(S, b, d_end, max(z_up, c[2] + 0.2 * S.H)))
        wet = sum(1 for q in xy if ctx.is_water(q[0], q[1]))
        bumpy = sum(max(0.0, q[2] - pts[0][2]) for q in pts[:4]) / (4 * S.size)
        s = score_path(ctx, S, pts, low * 0.8) + bumpy - 0.25 * wet + behind_penalty(S, b, 0.4)
        cands.append((s, base_spec(pts, [S.key(0, (0, 0))], dur, "accelerate", p["lens_mm"], min_agl=low * 0.8, min_agl_water=low * 0.8)))
    return ranked(cands)


def b_pull_back_reveal(subs, dur, p, ctx):
    S = subs[0]
    fb = S.front_bearing()
    cands = []
    # GĐ5: làng trên cao nguyên gợn sóng / thác lọt trong vách -> điểm đầu lưng chừng thân hay bị đồi che; thử thêm
    # vòng 8 hướng + điểm đầu cao ngang đỉnh (vẫn "sát chi tiết", nhìn chếch xuống)
    bears = (fb, fb + 35, fb - 35, fb + 90, fb - 90, fb + 135, fb - 135, fb + 180)
    # dự án lẻ: kéo lùi từ một bộ phận thì kết ở khoảng nhìn TRỌN mô hình, điểm nhìn chuyển dần sang tâm mô hình (s11: bánh răng lõi
    # -> cả cỗ máy; bản cũ kết ở khoảng hợp bánh răng, cắt nửa trên tháp)
    W = getattr(ctx, "whole", None)
    W = W if W is not None and W.id != S.id and W.radius > 1.5 * S.radius else None
    end_d = max(S.R + p["end_k"] * S.size, 1.3 * fit_dist(S, p["lens_mm"]))
    end_z = S.top + p["rise_k"] * S.size
    keys = [S.key(0, (0, 0))]
    if W is not None:
        end_d = max(end_d, 1.15 * fit_dist(W, p["lens_mm"]) + float(np.linalg.norm(W.xy - S.xy)))
        end_z = max(end_z, W.mid + 0.15 * W.H)
        keys.append(W.key(2, (0, 0)))
    for k, (b, z0) in enumerate((b, z) for z in (S.base + 0.55 * S.H, S.top + 0.25 * S.size) for b in bears):
        p0 = at(S, b, S.R + p["start_k"] * S.size, z0)
        p1 = at(S, b, 0.5 * (S.R + p["start_k"] * S.size + end_d), max(z0, 0.5 * (z0 + end_z)))
        p2 = at(S, b, end_d, max(z0, end_z))
        pts = [p0, p1, p2]
        cands.append((score_path(ctx, S, pts, dflt(ctx, "min_agl", 8)) + 0.3 * min(k, 5), base_spec(pts, keys, dur, "smooth", p["lens_mm"])))
    return ranked(cands)


def b_dolly_zoom(subs, dur, p, ctx):
    S = subs[0]
    fb = S.front_bearing()
    d0 = max(S.R + p["start_k"] * S.size, fit_dist(S, p["lens_start"]))
    ratio = min(p["ratio"], 1 + max_travel(ctx, dur, d0) / d0)
    notes = [f"ratio: {p['ratio']:g} quá gắt cho {dur:g} s, kẹp về {ratio:.2f} để không giật (muốn lùi xa hơn thì tăng số giây)"] if ratio < p["ratio"] - 1e-3 else []
    d1 = d0 * ratio
    cands = []
    for k, b in enumerate((fb, fb + 45, fb - 45, fb + 90, fb - 90, fb + 180)):
        z0 = max(S.base + 0.45 * S.H, ctx.floor(*at(S, b, d0, 0)[:2]) + dflt(ctx, "min_agl", 8))
        z1 = max(z0, ctx.floor(*at(S, b, d1, 0)[:2]) + dflt(ctx, "min_agl", 8))
        pts = [at(S, b, d0, z0), at(S, b, (d0 + d1) / 2, (z0 + z1) / 2), at(S, b, d1, z1)]
        spec = base_spec(pts, [S.key(0, (0, 0))], dur, "steady", p["lens_start"], lens_keep_size=True, notes=notes)
        cands.append((score_path(ctx, S, pts, dflt(ctx, "min_agl", 8)) + 0.3 * k, spec))
    return ranked(cands)


def b_top_down_spin(subs, dur, p, ctx):
    S = subs[0]
    h = max(S.top + p["height_k"] * S.size, S.mid + fit_dist(S, p["lens_mm"], height=2 * S.R))
    fb = S.front_bearing()
    off = (h - S.mid) * math.tan(math.radians(90 - p["pitch_deg"]))
    p0 = at(S, fb, off, h)
    p1 = at(S, fb, off * 0.9, h - p["descend_frac"] * (h - S.top))
    spec = base_spec([p0, p1], [S.key(0, (0, 0))], dur, "smooth", p["lens_mm"], roll_intent=True)
    spec["waypoints"][0]["roll_deg"] = 0.0
    spec["waypoints"][1]["roll_deg"] = float(p["spin_deg"])
    return [spec]


def _tunnel_tail(ctx: FC.Ctx):
    """Chặng chui hầm Khu 9 (R24) sau khi tới gần cửa hầm: điểm bay + điểm nhìn theo tim hầm."""
    T = ctx.tunnel
    S0 = np.array(T["samples"][0][:2], float)
    S1 = np.array(T["samples"][3][:2], float)
    out_dir = (S0 - S1) / np.linalg.norm(S0 - S1)
    g = ctx.ground(*S0)
    pos = [[*(S0 + out_dir * 60), g + 45.0], [*(S0 + out_dir * 22), g + 12.0], {"tube_s": 2, "h": 3.0}, {"tube_s": 36, "h": 2.2}, {"tube_s": 70, "h": 2.2},
           {"tube_s": 104, "h": 2.4}, [741.5, -481.5, -5.6], [749.5, -481.0, -5.9], [753.9, -481.0, -5.6]]
    look = [{"tube_s": 0, "h": 1.5}, {"tube_s": 14, "h": 1.5}, {"tube_s": 24, "h": 1.5}, {"tube_s": 60, "h": 2.0}, {"tube_s": 100, "h": 2.0},
            [757.0, -481.0, -6.5], [757.0, -481.0, -6.5], [757.5, -481.0, -6.6], [758.0, -481.0, -6.7]]  # cuối hầm nhìn xa vào buồng laser (GĐ5: nhìn 4–7 m trước mặt làm lượn góc thành quất máy 99–177°/s)
    speed = [1, 1, 3, 3, 3, 8, 8, 4, 3]  # trong hầm đi chậm gấp 3; góc quặt vào phòng thí nghiệm chậm gấp 8 (GĐ5: 177°/s)
    return pos, look, speed


def _long_take_one(subs, dur, p, ctx, side_pref: float, hk: float):
    # GĐ5: "phế tích -> cửa hầm -> phòng thí nghiệm" — chủ thể dưới đất (phòng thí nghiệm, buồng laser) chỉ tới được bằng
    # chặng hầm (chặng hầm kết ở buồng laser); bản cũ chỉ nhận ham_khu9 đứng cuối, còn lại cố "nâng cho thấy" tới 548 m
    under = [S for S in subs if ctx.hm is not None and S.id != "ham_khu9" and S.top < ctx.ground(*S.xy) - 0.5]
    tun = ctx.tunnel is not None and (any(S.id == "ham_khu9" for S in subs) or bool(under))
    land = [S for S in subs if S.id != "ham_khu9" and S not in under] if tun else subs
    pts, wsub = [], []
    tail_entry = None
    if tun:
        T = ctx.tunnel
        s0, s3 = np.array(T["samples"][0][:2], float), np.array(T["samples"][3][:2], float)
        tail_entry = s0 + (s0 - s3) / np.linalg.norm(s0 - s3) * 60
    stops = [S.xy for S in land] + ([tail_entry] if tun else [])
    for i, S in enumerate(land):
        prev = stops[i - 1] if i > 0 else None
        nxt = stops[i + 1] if i + 1 < len(stops) else None
        if prev is not None and nxt is not None:
            t = nxt - prev
        elif nxt is not None:
            t = nxt - S.xy
        elif prev is not None:
            t = S.xy - prev
        else:
            t = -d2(S.front_bearing())
        t = t / max(np.linalg.norm(t), 1e-6)
        perp = np.array([-t[1], t[0]])
        sgn = side_pref
        if abs(sgn) < 0.5:  # tự chọn phía lướt: phía mà đường thẳng nơi trước -> nơi sau đi qua (ít bẻ lái nhất)
            ref = (prev + nxt) / 2 if prev is not None and nxt is not None else (prev if prev is not None else nxt)
            sgn = 1.0 if ref is None or np.dot(perp, ref - S.xy) >= 0 else -1.0
        view = S.xy + perp * (1.0 if sgn > 0 else -1.0) * (S.R + p["pass_k"] * S.size)
        z = S.top + hk * S.size
        if i == 0:  # mở cảnh: từ xa phía sau theo đúng hướng đi
            q = view - t * (S.R + 2.6 * S.size)
            pts.append([float(q[0]), float(q[1]), z + 0.4 * S.size])
        pts.append([float(view[0]), float(view[1]), z])
        wsub.append(len(pts) - 1)
    mouth_w = None
    if tun and pts:
        # GĐ5 (s07): nơi trước ở phía bên kia miệng hầm thì vòng cung qua hông miệng hầm, mắt khoá miệng hầm — bản cũ bay vượt
        # qua miệng hầm 60 m rồi quay đầu chữ U, điểm nhìn lật 165° (87°/s)
        T = ctx.tunnel
        s0, s3 = np.array(T["samples"][0][:2], float), np.array(T["samples"][3][:2], float)
        out = (s0 - s3) / np.linalg.norm(s0 - s3)
        rel = np.array(pts[-1][:2], float) - s0
        if np.dot(rel, out) < 30.0:
            perp = np.array([-out[1], out[0]])
            sg = 1.0 if np.dot(rel, perp) >= 0 else -1.0
            q = s0 + perp * sg * 70.0 + out * 25.0
            pts.append([float(q[0]), float(q[1]), max(ctx.ground(*s0) + 50.0, env_floor(ctx, pts[-1], q) + 30.0)])
            mouth_w = len(pts) - 1
    # GĐ5 (s07): quãng ngoài trời + hầm (hầm tính chậm gấp 3) vượt ~35 m/s thì bỏ đoạn mở cảnh lùi xa phía sau nơi đầu
    # (bản cũ 75–78 m/s = 270 km/h, quất máy khi lướt sát phế tích); vẫn vượt thì ghi chú nên tăng số giây
    notes = []
    def _need_v():
        L = sum(math.dist(a, b) for a, b in zip(pts[:-1], pts[1:])) + (60.0 + 3 * 110.0 + 8 * 15.0 if tun else 0.0)
        return L / max(dur - sum(holds(dur)), 1e-6)
    if land and len(wsub) and wsub[0] == 1 and _need_v() > 35.0:
        pts.pop(0)
        wsub = [w - 1 for w in wsub]
        mouth_w = None if mouth_w is None else mouth_w - 1
    if _need_v() > 35.0:
        need_s = (dur - sum(holds(dur))) * _need_v() / 35.0 + sum(holds(dur))
        notes.append(f"quãng đường dài cho {dur:g} s (cần ~{_need_v():.0f} m/s); nên tăng lên ~{math.ceil(need_s)} s cho cú máy dài thong thả")
    slow = [1.0] * len(pts)
    looks_tail = []
    if tun:
        tpos, tlook, tspeed = _tunnel_tail(ctx)
        pts += tpos
        slow += tspeed
        looks_tail = tlook
    step = 80.0 if ctx.hm is not None else max(2.0 * min(S.size for S in land), 1.0)
    dense, remap = densify(ctx, pts, step, dflt(ctx, "min_agl", 8) * 3)
    sl = []
    for j in range(len(pts) - 1):
        sl += [slow[j]] * (remap[j + 1] - remap[j])
    sl.append(slow[-1])
    keys = []
    for i, S in enumerate(land):
        w = remap[wsub[i]]
        keys += [S.key(max(0, w - 0.5)), S.key(w + 0.1)]  # chuyển sang nơi kế tiếp trải gần hết chặng, không quất máy
    if tun:
        t0 = len(pts) - len(looks_tail)
        base = remap[t0]
        keys = [k for k in keys if k["w"] < base - 1.0]
        if mouth_w is not None:
            keys = [k for k in keys if k["w"] < remap[mouth_w] - 0.5]
            g0 = FC._resolve_ctx(ctx, {"p": {"tube_s": 0, "h": 1.5}}, "p")
            keys.append({"w": remap[mouth_w], "point": g0, "screen": [0, 0], "id": "ham_khu9", "name": "Cửa Hầm Khu 9", "radius": 4.0})
        for j, lk in enumerate(looks_tail):
            q = FC._resolve_ctx(ctx, {"p": lk}, "p")
            keys.append({"w": remap[t0 + j], "point": q, "screen": [0, 0], "id": "ham_khu9", "name": "Hầm Khu 9", "radius": 4.0})
    keys = sorted(keys, key=lambda k: k["w"])
    raise_for_los(ctx, dense, keys, upto=remap[len(pts) - len(looks_tail)] - 1 if tun else None)
    spec = {"waypoints": [{"pos": q, "slow": v} for q, v in zip(dense, sl)], "aim": keys, "timing": {"hold": holds(dur), "curve": "steady"}, "lens_mm": p["lens_mm"],
            "notes": notes}
    if tun:
        spec["min_agl"] = 2.5
    return spec


def b_long_take(subs, dur, p, ctx):
    out = [_long_take_one(subs, dur, p, ctx, p["side"], p["height_k"])]
    if abs(p["side"]) < 0.5:
        out.append(_long_take_one(subs, dur, p, ctx, 0.0, p["height_k"] * 2 + 0.5))
        out.append(_long_take_one(subs, dur, p, ctx, -1.0, p["height_k"] + 0.3))
    return out


def b_parallax_truck(subs, dur, p, ctx):
    S = subs[0]
    D = max(p["dist_k"] * S.size + S.R, fit_dist(S, p["lens_mm"]))
    Lt = p["truck_k"] * D
    dirn = 1 if p["direction"] >= 0 else -1
    fg_kinds = ("village_house", "pier", "user", "fantasy", "house", "node", "waterfall")
    fgs = [b for b in ctx.boxes if b.kind in fg_kinds and b.id != S.id and not b.id.startswith(S.id + "#")]
    cands = []
    for b in np.arange(0, 360, 15.0):
        c0 = S.xy + d2(b) * D
        z = max(S.mid + 0.12 * D, ctx.floor(*c0) + dflt(ctx, "min_agl", 8) + 2)
        t = np.array([-d2(b)[1], d2(b)[0]]) * dirn
        pts = [[*(c0 - t * Lt / 2), z], [*c0, z], [*(c0 + t * Lt / 2), z]]
        view = S.xy - c0
        dl = np.linalg.norm(view)
        fg = 0
        for o in fgs:
            q = np.array([o.cx, o.cy]) - c0
            depth = float(np.dot(q, view / dl)) / dl
            lat = abs(float(view[0] * q[1] - view[1] * q[0])) / dl
            if 0.08 <= depth <= 0.5 and lat <= 0.6 * Lt and o.z1 > z - 0.5 * D * depth:
                fg = 1
                break
        s = score_path(ctx, S, pts, dflt(ctx, "min_agl", 8)) - 0.8 * fg + behind_penalty(S, b, 0.5)
        cands.append((s, base_spec(pts, [S.key(0, (-dirn / 3, 0))], dur, "steady", p["lens_mm"])))
    return ranked(cands)


RECIPES: dict[str, Recipe] = {
    r.id: r
    for r in [
        Recipe("hero_reveal", "Hé lộ đại cảnh", "Thành trì hiện dần sau sườn núi, choáng ngợp kiểu sử thi",
               "Peter Jackson (Minas Tirith), David Lean", (5, 20, 8),
               {"dist_k": P(5.0, 2.5, 12.0, "xa chủ thể (× cỡ)"), "lens_mm": P(40.0, 24.0, 85.0, "tiêu cự mm")}, b_hero_reveal),
        Recipe("orbit", "Vòng ôm chậm", "Khối công trình hiện rõ ba chiều, trang trọng",
               "Denis Villeneuve, vòng ôm chậm của Michael Mann", (6, 30, 10),
               {"arc_deg": P(90.0, 20.0, 360.0, "góc vòng"), "radius_k": P(1.8, 0.8, 6.0, "bán kính (× cỡ)"), "elev_deg": P(15.0, -5.0, 60.0, "góc ngẩng máy"),
                "direction": P(1.0, -1.0, 1.0, "1 ngược kim đồng hồ, -1 xuôi"), "start_deg": P(-45.0, -180.0, 180.0, "góc bắt đầu so với mặt chính"),
                "auto_start": P(1.0, 0.0, 1.0, "1 = tự chọn góc bắt đầu thoáng nhất"), "lens_mm": P(35.0, 18.0, 85.0, "tiêu cự mm")}, b_orbit),
        Recipe("symmetric_push", "Đẩy máy đối xứng một điểm tụ", "Trang nghiêm, căng, bị hút vào tâm",
               "Stanley Kubrick, Wes Anderson", (5, 20, 8),
               {"start_k": P(4.0, 2.0, 10.0, "xa lúc đầu (× cỡ)"), "end_k": P(1.6, 0.6, 5.0, "xa lúc cuối (× cỡ)"), "height_frac": P(0.35, 0.05, 1.2, "cao máy (phần chiều cao chủ thể)"),
                "lens_mm": P(28.0, 18.0, 50.0, "tiêu cự mm")}, b_symmetric_push),
        Recipe("low_giant", "Máy thấp ngước lên khối khổng lồ", "Thấy mình nhỏ bé trước công trình, đi thật chậm",
               "Denis Villeneuve (Dune), Orson Welles", (5, 20, 8),
               {"dist_k": P(0.6, 0.2, 2.5, "xa chân công trình (× cỡ)"), "low_m": P(2.5, 1.5, 8.0, "cao máy trên mặt đất (m, thế giới)"),
                "drift_deg": P(12.0, 0.0, 40.0, "trôi vòng thật chậm (độ)"), "aim_frac": P(0.75, 0.4, 1.0, "điểm nhìn trên thân (phần chiều cao)"),
                "direction": P(1.0, -1.0, 1.0, "hướng trôi"), "lens_mm": P(20.0, 14.0, 35.0, "tiêu cự mm")}, b_low_giant),
        Recipe("skim_rise", "Lướt sát mặt nước/đất rồi vút lên", "Phấn khích, mở cảnh",
               "Christopher Nolan (Interstellar), cú drone mở phim", (5, 20, 8),
               {"dist_k": P(5.0, 3.0, 15.0, "quãng lướt (× cỡ)"), "low_m": P(3.0, 1.5, 10.0, "cao lướt (m, thế giới)"),
                "rise_k": P(0.8, 0.2, 3.0, "vút lên trên đỉnh (× chiều cao)"), "lens_mm": P(28.0, 18.0, 50.0, "tiêu cự mm")}, b_skim_rise),
        Recipe("pull_back_reveal", "Kéo lùi hé lộ quy mô", "Từ một chi tiết mở ra toàn cảnh",
               "Steven Spielberg, Sergio Leone", (5, 25, 10),
               {"start_k": P(0.4, 0.15, 1.5, "sát chi tiết lúc đầu (× cỡ)"), "end_k": P(6.0, 2.5, 14.0, "xa lúc cuối (× cỡ)"),
                "rise_k": P(1.5, 0.2, 5.0, "lên cao lúc cuối (× cỡ)"), "lens_mm": P(35.0, 18.0, 70.0, "tiêu cự mm")}, b_pull_back_reveal),
        Recipe("dolly_zoom", "Dolly zoom (máy lùi, ống kính dí vào)", "Choáng, bất an, thế giới như sụp quanh chủ thể",
               "Alfred Hitchcock (Vertigo), Steven Spielberg (Jaws)", (3, 12, 6),
               {"start_k": P(1.0, 0.4, 3.0, "xa lúc đầu (× cỡ)"), "ratio": P(2.2, 1.4, 4.0, "lùi gấp mấy lần"), "lens_start": P(20.0, 14.0, 35.0, "tiêu cự đầu mm")},
               b_dolly_zoom),
        Recipe("top_down_spin", "Nhìn thẳng từ trên xuống, xoay chậm", "Góc nhìn thần thánh, định mệnh",
               "Martin Scorsese, Wes Anderson (góc nhìn của Chúa)", (5, 20, 10),
               {"height_k": P(2.5, 1.0, 8.0, "cao trên đỉnh (× cỡ)"), "pitch_deg": P(82.0, 70.0, 86.0, "chúc xuống (độ)"),
                "spin_deg": P(40.0, 10.0, 120.0, "xoay khung (độ)"), "descend_frac": P(0.15, 0.0, 0.5, "hạ dần"), "lens_mm": P(28.0, 18.0, 50.0, "tiêu cự mm")},
               b_top_down_spin),
        Recipe("long_take", "Một cú máy dài không cắt qua nhiều nơi", "Liền mạch, nhập vai, đi xuyên nhiều nơi (kể cả chui hầm Khu 9)",
               "Alfonso Cuarón, Sam Mendes (1917)", (12, 120, 30),
               {"pass_k": P(2.2, 0.8, 5.0, "lướt qua mỗi nơi cách (× cỡ)"), "height_k": P(0.5, 0.1, 3.0, "cao trên đỉnh mỗi nơi (× cỡ)"),
                "side": P(0.0, -1.0, 1.0, "lướt bên trái (-1), phải (1), 0 = tự chọn phía gần nơi kế tiếp"), "lens_mm": P(30.0, 18.0, 50.0, "tiêu cự mm")}, b_long_take, multi=True),
        Recipe("parallax_truck", "Đi ngang có tiền cảnh lướt qua", "Chiều sâu thị sai, như nhìn trộm qua tiền cảnh",
               "Akira Kurosawa, Terrence Malick", (5, 20, 8),
               {"dist_k": P(3.0, 1.5, 8.0, "xa chủ thể (× cỡ)"), "truck_k": P(0.45, 0.15, 1.0, "quãng đi ngang (× khoảng cách)"),
                "direction": P(1.0, -1.0, 1.0, "sang phải (1) hay trái (-1)"), "lens_mm": P(50.0, 28.0, 100.0, "tiêu cự mm")}, b_parallax_truck),
    ]
}


# ---------------- bản đặt hàng ----------------
def schema() -> dict:
    order = {
        "type": "object",
        "required": ["recipe", "subject", "duration_sec"],
        "additionalProperties": False,
        "properties": {
            "recipe": {"enum": list(RECIPES)},
            "subject": {"oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 8}]},
            "duration_sec": {"type": "number", "minimum": DUR_MIN, "maximum": DUR_MAX},
            "params": {"type": "object", "additionalProperties": {"type": "number"}},
            "pins": {"type": "array", "items": {"type": "object", "required": ["u", "pos"], "additionalProperties": False,
                                                "properties": {"u": {"type": "number", "minimum": 0, "maximum": 1},
                                                               "pos": {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}}}},
            "title": {"type": "string"},
            "intent": {"type": "string"},
        },
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "akunarch.flycam_plan.v1",
        "title": "Flycam: 1–3 bản đặt hàng (phương án) cho một cú máy",
        "type": "object",
        "required": ["options"],
        "additionalProperties": False,
        "properties": {"options": {"type": "array", "minItems": 1, "maxItems": 3, "items": {"$ref": "#/$defs/order"}}},
        "$defs": {"order": order},
    }


def library() -> dict:
    return {
        "recipes": [{"id": r.id, "name_vi": r.name_vi, "feel_vi": r.feel_vi, "inspiration": r.inspiration,
                     "duration": {"min": r.dur[0], "max": r.dur[1], "default": r.dur[2]}, "subjects": "≥ 2 (theo thứ tự đi qua)" if r.multi else "1",
                     "params": r.params} for r in RECIPES.values()],
        "rules": RULES_VI,
        "order_schema": schema(),
    }


def validate_order(order: dict, scene: dict) -> tuple[list[str], dict]:
    """Lỗi (tiếng Việt) + bản đặt hàng đã chuẩn hoá (tham số đủ mặc định, kẹp giới hạn, ghi chú các chỗ kẹp)."""
    errs, notes = [], []
    o = copy.deepcopy(order) if isinstance(order, dict) else {}
    rid = o.get("recipe")
    rec = RECIPES.get(rid)
    if not rec:
        errs.append(f"công thức '{rid}' không có trong thư viện (có: {', '.join(RECIPES)})")
    subj = o.get("subject")
    subs = subj if isinstance(subj, list) else [subj]
    for s in subs:
        if SC.find_item(scene, s) is None:
            errs.append(f"không tìm thấy chủ thể '{s}' trong sổ bối cảnh")
    if rec and rec.multi and len(subs) < 2:
        errs.append(f"công thức '{rid}' cần ít nhất 2 chủ thể theo thứ tự đi qua")
    try:
        dur = float(o.get("duration_sec"))
        if not (DUR_MIN <= dur <= DUR_MAX):
            raise ValueError
    except (TypeError, ValueError):
        errs.append(f"số giây phải từ {DUR_MIN:g} đến {DUR_MAX:g} (nhận {o.get('duration_sec')!r})")
    pins = o.get("pins") or []
    for k, pn in enumerate(pins, start=1):
        if not (isinstance(pn, dict) and isinstance(pn.get("u"), (int, float)) and 0 <= pn["u"] <= 1 and isinstance(pn.get("pos"), list) and len(pn["pos"]) == 3):
            errs.append(f"điểm ghim số {k} sai khuôn (cần u 0..1 và pos [X, Y, Z])")
    params = {}
    if rec:
        given = o.get("params") or {}
        for k in given:
            if k not in rec.params:
                notes.append(f"bỏ tham số lạ '{k}'")
        for k, spec in rec.params.items():
            v = given.get(k, spec["default"])
            try:
                v = float(v)
            except (TypeError, ValueError):
                notes.append(f"{k}: giá trị {v!r} không phải số, dùng mặc định {spec['default']}")
                v = spec["default"]
            c = min(max(v, spec["min"]), spec["max"])
            if c != v:
                notes.append(f"{k}: {v:g} ngoài giới hạn {spec['min']:g}–{spec['max']:g}, kẹp về {c:g}")
            params[k] = c
    o["params"] = params
    o["notes"] = notes
    return errs, o


def _with_u(spec: dict, ctx: FC.Ctx) -> dict:
    rp = np.array([FC._resolve_ctx(ctx, w, "pos") for w in spec["waypoints"]], float)
    seg = np.linalg.norm(np.diff(rp, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)]) / max(seg.sum(), 1e-6)
    for w, u in zip(spec["waypoints"], cum):
        w["u"] = round(float(u), 4)
    return spec


def pin_waypoints(spec: dict, pins: list) -> dict:
    """Ghim thay điểm công thức gần nhất theo tiến độ u (trong nửa khoảng cách 2 điểm), không thì chèn thêm."""
    wps = spec["waypoints"]
    for n, pn in enumerate(pins or [], start=1):
        us = [w["u"] for w in wps]
        half = 0.5 / max(len(wps) - 1, 1)
        j = int(np.argmin([abs(u - pn["u"]) for u in us]))
        new = {"pos": [float(v) for v in pn["pos"]], "u": float(pn["u"]), "pin": n}
        if abs(us[j] - pn["u"]) <= half and not wps[j].get("pin"):
            for k in ("look", "lens_mm", "roll_deg", "t"):
                if k in wps[j]:
                    new[k] = wps[j][k]
            wps[j] = new
        else:
            k = int(np.searchsorted(us, pn["u"]))
            if "t" in wps[0]:
                new["t"] = float(np.interp(pn["u"], us, [w["t"] for w in wps]))
            wps.insert(k, new)
    return spec


def solve_order(order: dict, scene: dict, ctx: FC.Ctx, fps: int = FPS) -> dict:
    errs, o = validate_order(order, scene)
    if errs:
        raise ValueError("; ".join(errs))
    rec = RECIPES[o["recipe"]]
    names = o["subject"] if isinstance(o["subject"], list) else [o["subject"]]
    subs = [Subj(SC.find_item(scene, s)) for s in (names if rec.multi else names[:1])]
    dur = float(o["duration_sec"])
    whole = SC.find_item(scene, "model") if ctx.hm is None else None
    ctx.whole = Subj(whole) if whole else None
    best = None
    for k, spec in enumerate(rec.build(subs, dur, o["params"], ctx)[:3]):
        spec = pin_waypoints(_with_u(spec, ctx), o.get("pins"))
        spec.update(duration_sec=dur, fps=fps)
        res = FC.solve_spec(spec, ctx)
        rank = (res["report"]["hard_violations"], res["report"]["soft_violations"])
        if best is None or rank < best[0]:
            best = (rank, res, k, spec.get("notes", []))
        if rank == (0, 0):  # sạch hẳn thì thôi; còn vi phạm mềm thì thử tiếp ứng viên sau (GĐ5: mỗi lần giải 0,1–0,6 s)
            break
    _, res, k, extra = best
    o["notes"] = o["notes"] + list(extra)
    res["order"] = o
    res["recipe"] = {"id": rec.id, "name_vi": rec.name_vi, "feel_vi": rec.feel_vi, "candidate": k}
    res["scope"] = scene["scope"]
    res["subjects"] = [{"id": s.id, "name": s.name} for s in subs]
    return res


def solve_orders(orders: list, scene: dict, ctx: FC.Ctx) -> list[dict]:
    return [solve_order(o, scene, ctx) for o in orders]


def write_schema(path: Path = SCHEMA_PATH) -> Path:
    path.write_text(json.dumps(schema(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


# ---------------- prompt cho ô "🎬 Tả cảnh bay" (đường 2: AI dòng lệnh) ----------------
def _subject_lines(scene: dict) -> list[str]:
    out = []
    for s in SC.brief(scene)["subjects"]:
        fr = f" | mặt chính ({s['front'][0]:g},{s['front'][1]:g})" if s.get("front") else ""
        al = f" ({', '.join(s['aliases'])})" if s.get("aliases") else ""
        c = s["center"]
        out.append(f"- {s['id']} | {s['name']}{al} | {s['kind']} | tâm ({c[0]:g}, {c[1]:g}, {c[2]:g}) | cỡ {s['size'][0]:g}×{s['size'][1]:g}×{s['size'][2]:g} m{fr}")
    return out


def _recipe_lines() -> list[str]:
    out = []
    for r in RECIPES.values():
        ps = "; ".join(f"{k}={v['default']:g} [{v['min']:g}..{v['max']:g}] {v['vi']}" for k, v in r.params.items())
        out.append(f"- {r.id} — {r.name_vi}: {r.feel_vi} (cảm hứng {r.inspiration}; gợi ý {r.dur[0]:g}–{r.dur[1]:g} s; chủ thể {'≥ 2 theo thứ tự đi qua' if r.multi else '1'}). Tham số: {ps}")
    return out


def ai_prompt(scene: dict, text: str, seconds: float, current: dict | None = None, violations: list | None = None) -> dict:
    """{system, user, schema, mode}: AI CHỈ trả JSON {"options": [...]} đúng khuôn; app tự chạy bộ giải."""
    mode = "revise" if current else "plan"
    clips = scene.get("clips") or []
    system = "\n".join([
        "Em là nhiếp ảnh gia (DP) của một đạo diễn phim, quay trong thế giới 3D Akunarch. Đạo diễn tả cảnh bằng lời; em trình phương án cú máy",
        "bằng BẢN ĐẶT HÀNG theo thư viện công thức quay bên dưới (bộ giải tự tính đường bay, né va chạm, giữ khung — em không tính toạ độ).",
        "CHỈ trả về JSON đúng khuôn {\"options\": [bản đặt hàng, ...]}, không kèm chữ nào khác.",
        "Bản đặt hàng: {\"recipe\": id công thức, \"subject\": id chủ thể (hoặc mảng id theo thứ tự đi qua cho long_take), \"duration_sec\": số giây,",
        " \"params\": {tham số trong giới hạn}, \"title\": tên Việt ngắn cho phương án, \"intent\": 1 câu vì sao chọn cách quay này}.",
        "Khi lập kế hoạch mới: đúng 3 phương án dùng 3 công thức KHÁC nhau, hợp ý cảnh nhất; khi sửa: 1 phương án.",
        "",
        "LUẬT QUAY (bộ giải tự chấm, phạm luật cứng sẽ bị gửi trả lại):",
        *[f"- {x}" for x in RULES_VI],
        "",
        f"THƯ VIỆN CÔNG THỨC ({len(RECIPES)}):",
        *_recipe_lines(),
        "",
        f"SỔ BỐI CẢNH ({scene['scope']}) — chỉ dùng id trong danh sách này làm chủ thể:",
        *_subject_lines(scene),
        *([f"Clip chuyển động của mô hình: {', '.join(c['name'] + ' ' + format(c['duration_s'], 'g') + ' s' for c in clips)} (chạy theo thanh tua)."] if clips else []),
    ])
    lines = [f"Câu tả của đạo diễn: {text.strip()}", f"Số giây BẮT BUỘC: {seconds:g} (duration_sec = {seconds:g})."]
    if current:
        lines.append("Đang sửa phương án đã chọn (giữ công thức trừ khi đạo diễn đòi đổi; chỉnh tham số/chủ thể theo câu tả):")
        lines.append(json.dumps(current.get("order", {}), ensure_ascii=False))
        if current.get("pins"):
            lines.append(f"Có {len(current['pins'])} điểm ghim đạo diễn kéo tay (toạ độ tuyệt đối, bộ giải giữ nguyên, em KHÔNG cần ghi lại vào JSON): "
                         + json.dumps(current["pins"], ensure_ascii=False))
    if violations:
        lines.append("Lần trước bộ giải báo vi phạm cứng, hãy sửa bản đặt hàng (đổi tham số, góc, chủ thể hoặc công thức) để hết lỗi:")
        lines += [f"- {v}" for v in violations]
    lines.append("Trả về đúng " + ("1 phương án đã sửa." if current else "3 phương án."))
    # khuôn gửi CLI không mang "$schema"/"$id": bộ kiểm của Claude CLI coi địa chỉ meta-schema là $ref lạ và từ chối
    ai_schema = {k: v for k, v in schema().items() if k not in ("$schema", "$id")}
    return {"mode": mode, "system": system, "user": "\n".join(lines), "schema": ai_schema}

