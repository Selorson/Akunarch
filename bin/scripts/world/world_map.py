"""Vẽ bản đồ nhìn từ trên của đại lục (PIL): địa hình tô màu + bóng đổ, sông/biển, đường, cầu,
đế 17 nhà (đúng kích thước & hướng), lưới ô 256 m, thước tỷ lệ, đường Flycam, bảng ngân sách.

Chạy: python world_map.py [--flycam <json>] [--out <png>]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import world_heightmap as WH
import world_layout as L

FONT = r"C:\Windows\Fonts\segoeui.ttf"
FONT_B = r"C:\Windows\Fonts\segoeuib.ttf"

REGION_COLORS = {
    "Dãy Tuyết Bắc": (235, 240, 250), "Cao Nguyên Mây": (200, 225, 255), "Đồi Xanh Tây Bắc": (150, 210, 120),
    "Vịnh Bão Tây": (120, 150, 190), "Cao Nguyên Ánh Sáng": (255, 230, 140), "Đại Giang Behadona": (240, 120, 90),
    "Nội Hải Bán Nguyệt": (130, 210, 230), "Đồi Phong Đông": (230, 90, 90), "Hạ Lưu Đại Giang": (220, 160, 90),
    "Cao Nguyên Eryndor": (210, 180, 120), "Rừng Mưa Phương Nam": (80, 180, 90), "Bán Đảo Tây Nam": (250, 250, 235),
    "Hoang Mạc Khu 9": (170, 160, 150),
}


def colorize(H: np.ndarray, road: np.ndarray, grid_m: float) -> np.ndarray:
    stops = [(-32, (14, 40, 70)), (-4, (36, 92, 128)), (0, (60, 130, 150)), (0.01, (214, 200, 150)), (6, (120, 160, 90)),
             (40, (95, 140, 70)), (90, (120, 120, 85)), (170, (130, 115, 100)), (260, (165, 160, 155)), (340, (240, 242, 248)), (520, (255, 255, 255))]
    zs = np.array([s[0] for s in stops], float)
    cs = np.array([s[1] for s in stops], float)
    rgb = np.stack([np.interp(H, zs, cs[:, k]) for k in range(3)], -1)
    gy, gx = np.gradient(H, grid_m)
    shade = np.clip(0.75 + (-gx * 0.7 + gy * 0.7) * 0.9, 0.35, 1.25)  # nắng tây bắc
    land = H > 0
    rgb[land] *= shade[land, None]
    rgb = rgb * (1 - road[..., None] * 0.85) + np.array([170, 130, 85]) * road[..., None] * 0.85
    return np.clip(rgb, 0, 255).astype(np.uint8)


def render_map(hm: dict, houses, flycam: dict | None, out: Path, budget_lines: list[str], extra_flycams=(), title="Đại lục Akunalia — Bố cục v3 (nới bản đồ B0)") -> None:
    H, g, half = hm["h"], hm["grid_m"], hm["half"]
    n = H.shape[0]
    px = 1600
    rgb = colorize(H, hm["road"], g).astype(np.float32)
    if "snow" in hm:  # băng tuyết (sườn bắc + gò chôn bệ Xoáy Ốc)
        sn = hm["snow"][..., None] * 0.75
        rgb = rgb * (1 - sn) + np.array([226, 236, 250]) * sn
    base = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize((px, px), Image.LANCZOS)
    sc = px / (2 * half)  # px mỗi mét

    def P(x, y):
        return ((x + half) * sc, (half - y) * sc)

    panel_w = 760
    img = Image.new("RGB", (px + panel_w, px), (18, 22, 30))
    img.paste(base, (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    f12, f14, f16 = (ImageFont.truetype(FONT, s) for s in (13, 15, 17))
    fb18, fb26 = ImageFont.truetype(FONT_B, 19), ImageFont.truetype(FONT_B, 28)

    # lưới ô 256 m
    for c in range(L.CHUNK_MIN, L.CHUNK_MAX + 2):
        v = c * L.CHUNK - L.CHUNK / 2
        d.line([P(v, -half), P(v, half)], fill=(255, 255, 255, 46), width=1)
        d.line([P(-half, v), P(half, v)], fill=(255, 255, 255, 46), width=1)
    for c in range(L.CHUNK_MIN, L.CHUNK_MAX + 1):
        x, _ = P(c * L.CHUNK, 0)
        _, y = P(0, -c * L.CHUNK)
        d.text((x - 8, 4), f"{c}", font=f12, fill=(255, 255, 255, 150))
        d.text((4, y - 8), f"{c}", font=f12, fill=(255, 255, 255, 150))
    d.text((24, 4), "chunk_x →", font=f12, fill=(255, 255, 255, 150))

    # sông (đường tâm)
    rv = hm["river"]
    d.line([P(x, y) for x, y in rv], fill=(120, 200, 255, 170), width=2)

    # đế nhà
    for h in houses:
        col = REGION_COLORS.get(h.region, (255, 255, 255))
        poly = [P(x, y) for x, y in h.corners()]
        if h.kind == "underground":
            d.polygon(poly, outline=(255, 120, 60, 255), fill=(255, 120, 60, 60))
        elif h.kind == "floating":
            d.polygon(poly, outline=(140, 200, 255, 255), fill=(140, 200, 255, 70))
            d.line(poly + [poly[0]], fill=(140, 200, 255, 255), width=1)
        else:
            d.polygon(poly, outline=(20, 20, 20, 255), fill=col + (215,))
        fx, fy = h.front
        cx, cy = P(h.x, h.y)
        d.line([(cx, cy), (cx + fx * 26, cy - fy * 26)], fill=(255, 40, 40, 230), width=3)  # mặt chính
        label = f"{h.code} · {h.name}"
        off = {"E8B": (14, 10), "E8C": (-170, 10)}.get(h.code, (16, -26))
        tx, ty = cx + off[0], cy + off[1]
        d.text((tx, ty), label, font=f14, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
        sx, sy = h.size_xy
        d.text((tx, ty + 17), f"{sx:.0f}×{sy:.0f} m · z {h.base_z:.0f} m", font=f12, fill=(230, 230, 230), stroke_width=2, stroke_fill=(0, 0, 0))

    # hầm Khu 9 (hào hở cam đậm, đoạn ngầm cam nét đứt) + thác
    if hm.get("tunnel"):
        S = hm["tunnel"]["samples"]
        d.line([P(s[0], s[1]) for s in S if s[3]], fill=(255, 150, 40, 255), width=4)
        cov = [P(s[0], s[1]) for s in S if not s[3]] + [P(*hm["tunnel"]["link"][1])]
        for a, b in zip(cov[::2], cov[1::2]):
            d.line([a, b], fill=(255, 150, 40, 255), width=3)
        x, y = P(S[0][0], S[0][1])
        d.text((x - 120, y + 6), "Cửa hầm Khu 9", font=f14, fill=(255, 190, 110), stroke_width=3, stroke_fill=(0, 0, 0))
    for f in L.WATERFALLS:
        x, y = P(*f.lip)
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(120, 230, 255, 255), outline=(0, 0, 0))
        d.text((x + 9, y - 9), f"{f.code} {f.name} ({f.top_z - f.bottom_z:.0f} m)", font=f12, fill=(170, 240, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    for fc in extra_flycams:
        d.line([P(fr["pos"][0], fr["pos"][1]) for fr in fc["frames"]], fill=(255, 230, 0, 255), width=3)

    # flycam
    if flycam:
        pts = [P(f["pos"][0], f["pos"][1]) for f in flycam["frames"]]
        d.line(pts, fill=(255, 0, 220, 255), width=4)
        for wp in flycam["waypoints"]:
            x, y = P(wp["pos"][0], wp["pos"][1])
            d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(255, 0, 220, 255), outline=(0, 0, 0))
        x, y = pts[0]
        d.text((x - 60, y + 8), "Flycam thử: điểm đầu", font=f14, fill=(255, 120, 240), stroke_width=3, stroke_fill=(0, 0, 0))

    # thước tỷ lệ + mũi tên bắc
    x0, y0 = 40, px - 50
    d.rectangle([x0, y0, x0 + 500 * sc, y0 + 8], fill=(255, 255, 255))
    d.rectangle([x0 + 250 * sc, y0, x0 + 500 * sc, y0 + 8], fill=(30, 30, 30))
    d.text((x0, y0 - 22), "0          250          500 m", font=f14, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    d.polygon([(px - 50, 40), (px - 62, 72), (px - 38, 72)], fill=(255, 255, 255))
    d.text((px - 56, 76), "B", font=fb18, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))

    # bảng bên phải
    X0 = px + 28
    d.text((X0, 24), title, font=fb26, fill=(255, 225, 150))
    yy = 70
    for ln in budget_lines:
        bold = ln.startswith("#")
        d.text((X0, yy), ln.lstrip("# "), font=fb18 if bold else f14, fill=(255, 225, 150) if bold else (225, 230, 240))
        yy += 26 if bold else 20
    yy += 8
    d.text((X0, yy), "Vùng", font=fb18, fill=(255, 225, 150))
    yy += 26
    for name, col in REGION_COLORS.items():
        d.rectangle([X0, yy + 3, X0 + 16, yy + 17], fill=col, outline=(0, 0, 0))
        d.text((X0 + 24, yy), name, font=f14, fill=(225, 230, 240))
        yy += 20
    yy += 6
    for txt, col in (("vạch đỏ = hướng mặt chính", (255, 60, 60)), ("cam = phòng ngầm / hầm Khu 9", (255, 120, 60)), ("xanh nhạt = đảo bay", (140, 200, 255)), ("tím = Flycam Eryndor", (255, 0, 220)), ("vàng = Flycam chui hầm Khu 9", (255, 230, 0)), ("chấm xanh = thác (độ cao rơi)", (120, 230, 255)), ("trắng xanh = băng tuyết", (226, 236, 250)), ("nâu = đường đất", (170, 130, 85))):
        d.text((X0, yy), "■ " + txt, font=f14, fill=col)
        yy += 20
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)


def budget(houses, hm) -> list[str]:
    tot_tris = sum(h.tris for h in houses)
    tot_mb = sum(Path(h.glb).stat().st_size for h in houses) / 1e6
    # cửa sổ realtime 5x5 ô (bán kính 2) nặng nhất
    worst, where = 0, (0, 0)
    for cx in range(L.CHUNK_MIN, L.CHUNK_MAX + 1):
        for cz in range(L.CHUNK_MIN, L.CHUNK_MAX + 1):
            t = sum(h.tris for h in houses if abs(h.chunk()[0] - cx) <= 2 and abs(h.chunk()[1] - cz) <= 2)
            if t > worst:
                worst, where = t, (cx, cz)
    chunk_tris = 128 * 128 * 2
    H = hm["h"]
    return [
        "# Tỷ lệ",
        f"{2 * L.HALF:,.0f} × {2 * L.HALF:,.0f} m = {L.CHUNK_MAX - L.CHUNK_MIN + 1} × {L.CHUNK_MAX - L.CHUNK_MIN + 1} ô 256 m (ô [0,0] ở tâm)".replace(",", "."),
        f"Lưới cao độ 2 m ({H.shape[0]}²), mỗi ô xuất 65×65 cho app (bước 4 m)",
        f"Đất liền {(H > 0).mean() * 100:.0f}% · đáy biển {H.min():.0f} m · đỉnh {H.max():.0f} m",
        f"17 nhà bản thật = {tot_tris / 1e6:.2f} triệu tam giác, {tot_mb:.0f} MB GLB",
        "# Ngân sách bản gốc Blender (render offline)",
        f"Địa hình nháp 2 m: {2 * (H.shape[0] - 1) ** 2 / 1e6:.2f} tr tam giác",
        "Cây/đá/cỏ: Geometry Nodes instance (≈0 RAM thêm)",
        "Trần VRAM render: ≤ 12 GB / 16 GB (đo ở bản nháp)",
        "# Ngân sách bản chơi realtime (Three.js)",
        f"Địa hình: {chunk_tris / 1000:.0f}k tam giác/ô × 25 ô = {25 * chunk_tris / 1e6:.2f} tr",
        f"Nhà trong cửa sổ 5×5 ô nặng nhất {where}: {worst / 1e6:.2f} tr",
        "Thực vật instanced + LOD xa: ≤ 0,5 tr",
        "Mục tiêu khung hình: ≤ 3 tr tam giác, ≤ 2 GB VRAM (KTX2)",
    ]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--heightmap", default=str(L.WORLD_DIR / "data" / "heightmap_2m.npz"))
    ap.add_argument("--flycam", default=str(L.WORLD_DIR / "flycam" / "eryndor_test.json"))
    ap.add_argument("--extra-flycam", action="append", default=[str(L.WORLD_DIR / "flycam" / "khu9_ham.json")])
    ap.add_argument("--out", default=str(L.DOCS_DIR / "ban_do_tong_the_v3.png"))
    a = ap.parse_args()
    houses = L.attach_bounds()
    hm = WH.load(Path(a.heightmap))
    fc = json.loads(Path(a.flycam).read_text(encoding="utf-8")) if Path(a.flycam).is_file() else None
    extra = [json.loads(Path(p).read_text(encoding="utf-8")) for p in a.extra_flycam if Path(p).is_file()]
    render_map(hm, houses, fc, Path(a.out), budget(houses, hm), extra)
    print(f"[MAP_OK] {a.out}")
