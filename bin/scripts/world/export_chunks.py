"""Xưởng Thế Giới Mở — cắt đại lục Akunalia thành ô 256 m cho bản chơi realtime (B2, B3, B5).

Đầu ra `world/chunks/akunalia_world.json` đúng khuôn `ProjectManifest.chunks` của Akunarch
(`OpenWorldChunkWorkbench`) và `placements` của Selorson:
- mỗi ô: `heightmap_values` 65×65 (bước 4 m, hàng 0 = bắc = local z −128), lấy THẲNG từ điểm lưới 2 m
  (không nội suy) nên biên 2 ô kề nhau trùng tuyệt đối;
- `placements` 17 nhà: `y` là độ lệch so với mặt đất tại tâm đặt (đúng cách app tính `groundY + relY`),
  nên nhà nổi (A5) và nhà ngầm (E8B/E8C) vẫn ra đúng cao độ tuyệt đối;
- `spawn_points` trước mặt nhà; ô toàn biển sâu bị bỏ (biển là mặt nước của ô kề);
- `tours`: đường bay Flycam đổi sang toạ độ Three.js, thưa còn `tour_fps` khung/giây.

Chạy: python export_chunks.py [--heightmap world/data/heightmap_2m.npz] [--out world/chunks/akunalia_world.json]
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

import world_layout as L

RES = 65  # khớp CHUNK_GRID_RES của Akunarch (workbenches.rs) — 4 m mỗi bước
STEP = int(L.CHUNK / (RES - 1) / L.GRID_M)  # số ô lưới 2 m mỗi bước 4 m = 2
DEEP_SEA = -2.0  # ô mà mọi điểm đều sâu hơn mức này thì bỏ
PLANET = "akunalia"


def chunk_values(H: np.ndarray, half: float, cx: int, cz: int) -> np.ndarray:
    """Lưới 65×65 của ô (cx, cz); hàng r = local z −128 + 4r (z = −Y), cột c = local x −128 + 4c."""
    j0 = int(round((cx * L.CHUNK - L.CHUNK / 2 + half) / L.GRID_M))
    i0 = int(round((half - (-(cz * L.CHUNK - L.CHUNK / 2))) / L.GRID_M))
    return H[i0 : i0 + (RES - 1) * STEP + 1 : STEP, j0 : j0 + (RES - 1) * STEP + 1 : STEP]


def sample_grid_height(values: list[float], res: int, lx: float, lz: float) -> float:
    """Bản Python của `sampleGridHeight` (OpenWorldChunkWorkbench.svelte) — phải khớp từng phép tính."""
    u = max(0.0, min(1.0, (lx + 128) / 256))
    v = max(0.0, min(1.0, (lz + 128) / 256))
    gx, gz = u * (res - 1), v * (res - 1)
    x0, z0 = math.floor(gx), math.floor(gz)
    x1, z1 = min(res - 1, x0 + 1), min(res - 1, z0 + 1)
    fx, fz = gx - x0, gz - z0
    h00, h10 = values[z0 * res + x0], values[z0 * res + x1]
    h01, h11 = values[z1 * res + x0], values[z1 * res + x1]
    hx0 = h00 + (h10 - h00) * fx
    hx1 = h01 + (h11 - h01) * fx
    return round((hx0 + (hx1 - hx0) * fz) * 100) / 100


def chunk_slug(cx: int, cz: int) -> str:
    """`akunalia-xm3-zp2`: dấu viết bằng chữ (m/p) vì bộ lọc slug của app gộp `-`/`_` liền nhau."""
    sx = "m" if cx < 0 else "p"
    sz = "m" if cz < 0 else "p"
    return f"{PLANET}-x{sx}{abs(cx)}-z{sz}{abs(cz)}"


def runtime_glb(slug: str) -> str:
    """App nạp bản runtime (có thể là KTX2), không phải `_master` mà Blender dùng."""
    return str(L.PROJECTS / slug / "clockwork" / f"{slug}.glb")


def placement_for(h: L.House, values: list[float]) -> dict:
    p = h.three_placement()
    ground = sample_grid_height(values, RES, p["x"], p["z"])
    rel = round(p["y_abs"] - ground, 3)
    # app coi |y| < 0,01 là "chưa đặt" và hạ 12 cm; |y| > 4 mà sát đất < 2,5 m thì coi là tuyệt đối
    if abs(rel) < 0.01:
        rel = 0.02
    return {
        # chỉ `title` + `slug`: app coi `label`/`slug_ref` là bí danh của 2 trường này, gửi cả hai là "duplicate field"
        "id": p["id"],
        "slug": h.slug,
        "title": h.name,
        "glb_path": runtime_glb(h.slug),
        "x": p["x"],
        "y": rel,
        "z": p["z"],
        "rot_y_deg": p["rot_y_deg"],
        "scale": 1.0,
    }


def spawn_for(h: L.House) -> tuple[tuple[int, int], dict]:
    """Điểm đứng trước mặt nhà, cách mép đế 30 m, nhìn về nhà — gắn vào ô CHỨA điểm đó (có thể là ô kề).
    Nhà ven biển quay mặt ra biển, nên đứng phía sau (đất liền)."""
    fx, fy = h.front
    if h.kind == "coastal":
        fx, fy = -fx, -fy
    d = h.half_xy[1] + 30.0
    X, Y = h.x + fx * d, h.y + fy * d
    cx, cz = round(X / L.CHUNK), round(-Y / L.CHUNK)
    # Three.js: yaw 0 nhìn −z (bắc), hướng nhìn = (−sin yaw, 0, −cos yaw); nhìn VỀ nhà = −(fx, fy) Blender = (−fx, 0, fy)
    yaw = math.degrees(math.atan2(fx, -fy))
    return (cx, cz), {"id": f"spawn_{h.code.lower()}", "label": f"Trước {h.name}", "x": round(X - cx * L.CHUNK, 2),
                      "y": 1.7, "z": round(-Y - cz * L.CHUNK, 2), "yaw_deg": round(yaw, 1)}


def tour_from(flycam_json: Path, tour_fps: int) -> dict:
    d = json.loads(flycam_json.read_text(encoding="utf-8"))
    fps = int(d.get("fps", 24))
    stride = max(1, round(fps / tour_fps))
    frames = d.get("three_frames") or []
    keep = frames[::stride]
    if frames and keep[-1] is not frames[-1]:
        keep.append(frames[-1])
    return {"id": flycam_json.stem, "name": d.get("name", flycam_json.stem), "fps": fps / stride,
            "fov_deg": d.get("fov_deg", 50.0), "frames": [[*f["pos"], *f["look"]] for f in keep]}


def export(hm: dict, houses: list[L.House], tours: list[Path], tour_fps: int = 12) -> dict:
    H, half = hm["h"], float(hm["half"])
    chunks = []
    by_chunk: dict[tuple[int, int], list[L.House]] = {}
    spawns: dict[tuple[int, int], list[dict]] = {}
    for h in houses:
        by_chunk.setdefault(h.chunk(), []).append(h)
        if h.kind != "underground":
            key, sp = spawn_for(h)
            spawns.setdefault(key, []).append(sp)
    for cz in range(L.CHUNK_MIN, L.CHUNK_MAX + 1):
        for cx in range(L.CHUNK_MIN, L.CHUNK_MAX + 1):
            vals = chunk_values(H, half, cx, cz)
            assert vals.shape == (RES, RES), (cx, cz, vals.shape)
            mine = by_chunk.get((cx, cz), [])
            if float(vals.max()) < DEEP_SEA and not mine and (cx, cz) not in spawns:
                continue
            flat = [round(float(v), 2) for v in vals.ravel()]
            chunks.append({
                "slug": chunk_slug(cx, cz),
                "title": f"Akunalia · ô [{cx}, {cz}]",
                "chunk_x": cx,
                "chunk_z": cz,
                "biome": "akunalia_world",
                "water_level": L.SEA_LEVEL,
                "grid_resolution": RES,
                "heightmap_values": flat,
                "placements": [placement_for(h, flat) for h in mine],
                "spawn_points": spawns.get((cx, cz), []),
                "land_ratio": round(float((vals > L.SEA_LEVEL).mean()), 3),
            })
    return {
        "schema": "akunarch.world_chunks.v1",
        "planet": PLANET,
        "chunk_size_m": L.CHUNK,
        "grid_resolution": RES,
        "chunk_range": [L.CHUNK_MIN, L.CHUNK_MAX],
        "chunks": chunks,
        "tours": [tour_from(p, tour_fps) for p in tours if p.is_file()],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--heightmap", default=str(L.WORLD_DIR / "data" / "heightmap_2m.npz"))
    ap.add_argument("--out", default=str(L.WORLD_DIR / "chunks" / "akunalia_world.json"))
    ap.add_argument("--tour-fps", type=int, default=12)
    a = ap.parse_args()
    d = np.load(a.heightmap)
    hm = {"h": d["h"], "half": L.HALF}
    if d["h"].shape[0] != int(round(2 * L.HALF / L.GRID_M)) + 1:
        raise SystemExit("heightmap không khớp kích thước bản đồ hiện tại — chạy lại world_heightmap.py")
    houses = L.attach_bounds()
    tours = sorted((L.WORLD_DIR / "flycam").glob("*.json"))
    out = export(hm, houses, tours, a.tour_fps)
    p = Path(a.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.part")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(p)
    print(f"[CHUNKS_OK] {p} chunks={len(out['chunks'])} houses={sum(len(c['placements']) for c in out['chunks'])} "
          f"tours={len(out['tours'])} size={p.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
