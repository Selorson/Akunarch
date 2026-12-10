"""Flycam: điểm chấm trên bản đồ -> đường bay mượt (vị trí, hướng nhìn, tốc độ) + kiểm va chạm.

Đầu vào (JSON): {"name", "duration_sec", "fps", "fov_deg", "min_agl", "min_house_gap",
  "waypoints": [{"pos": [X, Y, Z]} | {"pos": [X, Y], "agl": 40} | {"pos": {"tube_s": m, "h": m}},
                "look": [X, Y, Z] | {"tube_s", "h"}, "t": giây (tuỳ chọn, có ở mọi điểm thì tốc độ theo mốc)], ...}
  tube_s = mét dọc tim hầm Khu 9 tính từ cửa hầm, h = cao trên sàn hầm.
Trong lòng hầm (hào + hành lang + phòng + buồng) bỏ kiểm độ cao trên mặt đất, thay bằng khoảng hở tới vách/trần;
ngoài lòng hầm mà thấp hơn mặt đất = vi phạm (tunnel_violations).
Đầu ra: cùng file + "frames" (toạ độ Blender) + "three_frames" (Three.js Y-up) + "report".
Va chạm: mỗi khung đo độ cao trên mặt đất (heightmap) và khoảng hở tới hộp bao 17 nhà;
khung nào sát quá thì nâng camera lên bằng một "gò" mượt rồi đo lại.

Chạy: python flycam.py <waypoints.json>
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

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


def _pchip(tk, sk, t):
    """Nội suy Hermite đơn điệu (Fritsch–Carlson): quãng đường theo thời gian, vận tốc liên tục, không vượt lố."""
    tk, sk = np.asarray(tk, float), np.asarray(sk, float)
    h = np.diff(tk)
    dl = np.diff(sk) / h
    m = np.zeros_like(sk)
    m[0], m[-1] = dl[0], dl[-1]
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


def solve(spec: dict, hm: dict, houses) -> dict:
    fps = int(spec.get("fps", 24))
    n = max(2, int(round(spec["duration_sec"] * fps)))
    T = hm.get("tunnel")
    wps = spec["waypoints"]
    pos = np.array([_resolve(hm, T, w, "pos") for w in wps], float)
    look = np.array([_resolve(hm, T, w, "look") for w in wps], float)
    per = 200
    dense = centripetal_cr(pos, samples_per_seg=per)
    dense_look = centripetal_cr(look, samples_per_seg=per)
    seg = np.linalg.norm(np.diff(dense, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    if all("t" in w for w in wps):
        # mốc thời gian theo từng điểm: chậm trong hầm, nhanh trên trời; PCHIP giữ vận tốc liên tục
        tk = [float(w["t"]) for w in wps]
        sk = cum[np.arange(len(wps)) * per]
        s_t = _pchip(tk, sk, np.linspace(tk[0], tk[-1], n))
        idx = np.interp(s_t, cum, np.arange(len(dense)))
    else:
        # tham số theo chiều dài cung, dồn tốc ở giữa (ease in/out) -> tốc độ đều, không giật
        s = cum / max(cum[-1], 1e-6)
        u = np.linspace(0, 1, n)
        eased = u * u * (3 - 2 * u)
        eased = 0.25 * u + 0.75 * eased  # không đứng hẳn ở hai đầu
        idx = np.interp(eased, s, np.arange(len(dense)))
    cam = np.stack([np.interp(idx, np.arange(len(dense)), dense[:, k]) for k in range(3)], -1)
    tgt = np.stack([np.interp(idx * (len(dense_look) - 1) / (len(dense) - 1), np.arange(len(dense_look)), dense_look[:, k]) for k in range(3)], -1)

    # điểm nhìn nội suy giữa 2 mục tiêu có thể chui vào sườn đồi -> giữ nó trên mặt đất >= 3 m (trừ khi nhìn trong hầm)
    for t in tgt:
        if tunnel_clearance(T, t) == -math.inf:
            t[2] = max(t[2], max(WH.sample(hm, t[0], t[1]), L.SEA_LEVEL) + 3.0)

    min_agl = float(spec.get("min_agl", 8.0))
    min_gap = float(spec.get("min_house_gap", 5.0))
    in_tun = np.array([tunnel_clearance(T, p) > 0 for p in cam])
    lifted = 0
    for _ in range(6):
        need = np.zeros(n)
        for i, p in enumerate(cam):
            if in_tun[i]:
                continue  # trong lòng hầm: không đo độ cao so với mặt đất phía trên
            g = WH.sample(hm, p[0], p[1])
            water = max(g, L.SEA_LEVEL)
            need[i] = max(need[i], water + min_agl - p[2])
            for h in houses:
                if h.kind == "underground":
                    continue
                if house_gap(h, p) < min_gap:
                    need[i] = max(need[i], h.z_top + min_gap - p[2])
        if need.max() <= 1e-3:
            break
        k = max(3, fps)  # gò nâng trải ~1 giây để không giật
        kernel = np.hanning(2 * k + 1)
        bump = np.array([np.max(need[max(0, i - k) : i + k + 1] * kernel[max(0, k - i) : k + min(n - i, k + 1)]) for i in range(n)])
        cam[:, 2] += np.where(in_tun, 0.0, np.maximum(bump, need))
        lifted += 1
        in_tun = np.array([tunnel_clearance(T, p) > 0 for p in cam])

    out_idx = np.where(~in_tun)[0]
    agl = np.array([cam[i][2] - max(WH.sample(hm, cam[i][0], cam[i][1]), L.SEA_LEVEL) for i in out_idx]) if len(out_idx) else np.array([np.inf])
    violations = int(sum(1 for i in out_idx if cam[i][2] < WH.sample(hm, cam[i][0], cam[i][1]) - 0.3))
    clear_in = [tunnel_clearance(T, cam[i]) for i in np.where(in_tun)[0]]
    occluded = sum(1 for c, t, it in zip(cam, tgt, in_tun) if not it and tunnel_clearance(T, t) == -math.inf and los_blocked(hm, c, t))
    gaps = np.array([min(house_gap(h, cam[i]) for h in houses if h.kind != "underground") for i in out_idx]) if len(out_idx) else np.array([np.inf])
    speed = np.linalg.norm(np.diff(cam, axis=0), axis=1) * fps
    fov = float(spec.get("fov_deg", 50.0))
    frames = [{"pos": [round(float(v), 3) for v in c], "look": [round(float(v), 3) for v in t], "fov_deg": fov} for c, t in zip(cam, tgt)]
    three = [{"pos": [f["pos"][0], f["pos"][2], -f["pos"][1]], "look": [f["look"][0], f["look"][2], -f["look"][1]], "fov_deg": fov} for f in frames]
    out = dict(spec)
    out.update(
        frames=frames,
        three_frames=three,
        report={
            "frames": n,
            "min_agl_m": round(float(agl.min()), 2),
            "min_house_gap_m": round(float(gaps.min()), 2),
            "max_speed_mps": round(float(speed.max()), 1),
            "mean_speed_mps": round(float(speed.mean()), 1),
            "max_accel_mps2": round(float(np.abs(np.diff(speed)).max() * fps), 1) if n > 2 else 0.0,
            "lift_passes": lifted,
            "occluded_frames": occluded,
            "tunnel_frames": int(in_tun.sum()),
            "tunnel_violations": violations,
            "min_tunnel_clear_m": round(float(min(clear_in)), 2) if clear_in else None,
        },
    )
    return out


if __name__ == "__main__":
    path = Path(sys.argv[1])
    spec = json.loads(path.read_text(encoding="utf-8"))
    houses = L.attach_bounds()
    hm = WH.load(L.WORLD_DIR / "data" / "heightmap_2m.npz")
    res = solve(spec, hm, houses)
    path.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("[FLYCAM_OK]", json.dumps(res["report"], ensure_ascii=False))
