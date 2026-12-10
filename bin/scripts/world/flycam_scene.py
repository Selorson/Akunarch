"""Sổ bối cảnh Flycam: mọi thứ AI có thể nhắc tới và bộ giải phải né — một nơi sinh duy nhất cho đường chat (MCP),
ô AI trong app và bộ giải.

Phạm vi:
- `world`: địa hình heightmap 2 m, 17 công trình (hộp đã quay), cầu (chia đoạn theo độ vồng + trụ), thác, hồ, hầm Khu 9,
  8 làng (+ từng nhà trong làng làm chướng ngại), vật thể fantasy nếu đã có (`world/data/fantasy_props.json`), và
  **đồ anh tự đặt**: đọc CHỈ-ĐỌC `akunarch.db` (dự án `open_world` -> manifest `chunks.placements`, và bảng cũ
  `world_chunks`), bỏ món tiền tố `world_` vì gói thế giới đã có.
- `project:<slug>` (bản thật) / `project:<slug>:mechanism` (sa bàn cơ khí): hộp bao từng node có tên từ min/max accessor
  POSITION nhân ma trận node (chuẩn glTF, không giải nén Draco/meshopt), mặt sân khấu phẳng, danh sách clip + độ dài.

Toạ độ chung = Blender (X đông, Y bắc, Z lên). glTF (x, y-up, z) -> Blender (x, −z, y).
Mỗi mục: id, name, aliases, kind, center [X,Y,Z], box {c [X,Y], half [hx,hy], rot_deg, z0, z1}, front [fx,fy]|None,
obstacle (bộ giải phải né), subject (AI được chọn làm chủ thể).
"""

from __future__ import annotations

import json
import math
import os
import sqlite3
import unicodedata
from pathlib import Path

import world_layout as L

SCHEMA = "akunarch.flycam_scene.v1"
WORLD_PREFIX = "world_"
VILLAGE_HOUSE_H = 7.5  # nhà làng ~7 m + mái; ước theo bộ kit world_detail (ledger F4)
VILLAGE_TOWER_H = 14.0
FANTASY_JSON = L.WORLD_DIR / "data" / "fantasy_props.json"
WORLD_CACHE = L.WORLD_DIR / "data" / "flycam_scene_world.json"

STYLE_VI = {"da_vom": "đá vòm", "go_tru_da": "gỗ trụ đá"}


def default_db_path() -> Path:
    env = os.environ.get("AKUNARCH_DB_PATH", "").strip()
    if env:
        return Path(env)
    return Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "Akunarch" / "akunarch.db"


def open_db_ro(path: Path) -> sqlite3.Connection:
    """DB sống chỉ được mở chỉ-đọc (AGENTS 3.3): URI mode=ro + query_only."""
    con = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    con.execute("PRAGMA query_only = ON")
    return con


# ---------------- tiện ích ----------------
def fold(s: str) -> str:
    """Bỏ dấu + thường hoá để so tên Việt gõ không dấu."""
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return " ".join("".join(c for c in s if unicodedata.category(c) != "Mn").lower().replace("_", " ").replace("-", " ").split())


def _r(v, n=3):
    return round(float(v), n)


def make_item(id_, name, kind, cx, cy, hx, hy, z0, z1, rot_deg=0.0, front=None, obstacle=True, subject=True, aliases=()):
    return {
        "id": id_,
        "name": name,
        "aliases": [a for a in aliases if a],
        "kind": kind,
        "center": [_r(cx), _r(cy), _r((z0 + z1) / 2)],
        "box": {"c": [_r(cx), _r(cy)], "half": [_r(hx), _r(hy)], "rot_deg": _r(rot_deg), "z0": _r(z0), "z1": _r(z1)},
        "front": [_r(front[0]), _r(front[1])] if front else None,
        "obstacle": obstacle,
        "subject": subject,
    }


def _seg_box(a, b, half_w):
    (ax, ay), (bx, by) = a, b
    rot = math.degrees(math.atan2(by - ay, bx - ax))
    return (ax + bx) / 2, (ay + by) / 2, math.hypot(bx - ax, by - ay) / 2, half_w, rot


# ---------------- glTF ----------------
def _gl_to_bl(lo, hi):
    """Hộp thẳng trục glTF -> (cx, cy, hx, hy, z0, z1) Blender."""
    return ((lo[0] + hi[0]) / 2, -(lo[2] + hi[2]) / 2, (hi[0] - lo[0]) / 2, (hi[2] - lo[2]) / 2, lo[1], hi[1])


def glb_node_boxes(g: dict) -> list[dict]:
    """Mỗi node: tên, độ sâu, hộp glTF thế giới của lưới riêng (nếu có) và hộp gộp cả cây con."""
    eye = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
    out: dict[int, dict] = {}

    def walk(idx, parent, depth):
        n = g["nodes"][idx]
        m = L._mul(parent, L._node_matrix(n))
        lo, hi = [1e18] * 3, [-1e18] * 3
        own = False
        if "mesh" in n:
            for pr in g["meshes"][n["mesh"]]["primitives"]:
                a = g["accessors"][pr["attributes"]["POSITION"]]
                mn, mx = a["min"], a["max"]
                for c in range(8):
                    v = [mx[0] if c & 1 else mn[0], mx[1] if c & 2 else mn[1], mx[2] if c & 4 else mn[2]]
                    w = [sum(m[r][k] * v[k] for k in range(3)) + m[r][3] for r in range(3)]
                    lo = [min(lo[i], w[i]) for i in range(3)]
                    hi = [max(hi[i], w[i]) for i in range(3)]
                    own = True
        own_box = (list(lo), list(hi)) if own else None
        for ch in n.get("children", []):
            clo, chi = walk(ch, m, depth + 1)
            lo = [min(lo[i], clo[i]) for i in range(3)]
            hi = [max(hi[i], chi[i]) for i in range(3)]
        out[idx] = {"name": n.get("name") or "", "depth": depth, "own": own_box, "tree": (lo, hi)}
        return lo, hi

    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, eye, 0)
    return [out[i] for i in sorted(out)]


def glb_clips(g: dict) -> list[dict]:
    clips = []
    for a in g.get("animations", []):
        dur = 0.0
        for s in a.get("samplers", []):
            acc = g["accessors"][s["input"]]
            dur = max(dur, float((acc.get("max") or [0])[0]))
        clips.append({"name": a.get("name") or f"clip_{len(clips)}", "duration_s": round(dur, 3)})
    return clips


def project_scene_from_glb(glb: Path, slug: str, title: str = "", parts: list | None = None, scope: str = "") -> dict:
    g = L.read_glb_json(Path(glb))
    nodes = glb_node_boxes(g)
    items = []
    lo, hi = [1e18] * 3, [-1e18] * 3
    seen: dict[str, int] = {}
    for nd in nodes:
        tlo, thi = nd["tree"]
        if tlo[0] > thi[0]:
            continue
        lo = [min(lo[i], tlo[i]) for i in range(3)]
        hi = [max(hi[i], thi[i]) for i in range(3)]
        if not nd["name"]:
            continue
        k = seen.get(nd["name"], 0)
        seen[nd["name"]] = k + 1
        nid = f"node:{nd['name']}" + (f"#{k}" if k else "")
        box = nd["own"] or nd["tree"]
        cx, cy, hx, hy, z0, z1 = _gl_to_bl(*box)
        # lưới riêng = chướng ngại; node nhóm chỉ là chủ thể (hộp gộp chặn cả khoảng trống giữa các con)
        items.append(make_item(nid, nd["name"], "node", cx, cy, hx, hy, z0, z1, obstacle=bool(nd["own"]), subject=nd["depth"] <= 3))
        items[-1]["depth"] = nd["depth"]
    if lo[0] > hi[0]:
        raise ValueError(f"{glb}: không có lưới nào")
    cx, cy, hx, hy, z0, z1 = _gl_to_bl(lo, hi)
    diag = math.dist(lo, hi)
    model = make_item("model", title or slug, "model", cx, cy, hx, hy, z0, z1, front=(0.0, -1.0), obstacle=False, aliases=[slug, "toàn bộ mô hình"])
    items.insert(0, model)
    for p in parts or []:  # bộ phận đặt tên trong manifest: gắn tên Việt cho node cùng id
        it = next((x for x in items if x["id"] in (f"node:{p.get('id')}", f"node:{p.get('id')}#0")), None)
        if it:
            it["name"] = p.get("name_vi") or it["name"]
            it["aliases"] = [a for a in (p.get("id"), p.get("name_en")) if a]
    return {
        "schema": SCHEMA,
        "scope": scope or f"project:{slug}",
        "glb": str(glb),
        "ground": {"type": "plane", "z": _r(min(0.0, z0) if z0 > -0.05 else z0)},
        "items": items,
        "clips": glb_clips(g),
        "depth": {"near": _r(max(0.05, diag * 0.01)), "far": _r(2 * diag)},
        "defaults": {"min_agl": _r(min(8.0, max(0.2, 0.02 * diag))), "min_gap": _r(min(6.0, max(0.1, 0.03 * diag))), "scale_m": _r(diag)},
        "extent": {"min": [_r(cx - hx), _r(cy - hy), _r(z0)], "max": [_r(cx + hx), _r(cy + hy), _r(z1)]},
    }


def project_scene(slug: str, mechanism: bool = False) -> dict:
    man = json.loads((L.PROJECTS / slug / "project.akun.json").read_text(encoding="utf-8"))
    cw = man.get("clockwork") or {}
    key = "mechanism_glb_path" if mechanism else "glb_path"
    glb = cw.get(key)
    if not glb:
        raise ValueError(f"dự án {slug} không có {'sa bàn cơ khí' if mechanism else 'mô hình'} (clockwork.{key})")
    p = Path(glb)
    scope = f"project:{slug}" + (":mechanism" if mechanism else "")
    return project_scene_from_glb(p, slug, man.get("title", slug), cw.get("parts"), scope)


# ---------------- thế giới ----------------
def _placement_base_z(hm, X, Y, raw_y) -> float:
    """Cùng quy tắc `placementWorldY` của app (groundY + relY), mặt đất lấy từ heightmap 2 m."""
    import world_heightmap as WH

    g = WH.sample(hm, X, Y)
    raw = float(raw_y) if raw_y is not None and math.isfinite(float(raw_y)) else -0.12
    if abs(raw) < 0.01:
        rel = -0.12
    elif abs(raw) > 4.0 and abs(raw - g) < 2.5:
        rel = raw - g
    else:
        rel = raw
    return g + rel


def user_item(hm, pl: dict, chunk_x: int, chunk_z: int) -> dict | None:
    pid = str(pl.get("id") or "")
    glb = pl.get("glb_path") or pl.get("model_path") or ""
    if not pid or pid.startswith(WORLD_PREFIX) or not glb or not Path(glb).is_file():
        return None
    lo, hi, _ = L.glb_bounds(Path(glb))
    s = max(0.05, float(pl.get("scale") or 1.0))
    rot = float(pl.get("rot_y_deg") or 0.0)
    ox = chunk_x * L.CHUNK + float(pl.get("x") or 0.0)
    oy = -(chunk_z * L.CHUNK + float(pl.get("z") or 0.0))
    lx, ly = (lo[0] + hi[0]) / 2 * s, -(lo[2] + hi[2]) / 2 * s
    a = math.radians(rot)
    cx, cy = ox + lx * math.cos(a) - ly * math.sin(a), oy + lx * math.sin(a) + ly * math.cos(a)
    base = _placement_base_z(hm, ox, oy, pl.get("y"))
    name = pl.get("title") or pl.get("label") or pid
    return make_item(f"user:{pid}", name, "user", cx, cy, (hi[0] - lo[0]) / 2 * s, (hi[2] - lo[2]) / 2 * s,
                     base + lo[1] * s, base + hi[1] * s, rot_deg=rot, aliases=[pid, "đồ anh đặt"])


def read_user_placements(db_path: Path) -> list[tuple[dict, int, int]]:
    """(placement, chunk_x, chunk_z) anh tự đặt: dự án open_world (manifest) + bảng cũ world_chunks. Chỉ-đọc."""
    if not Path(db_path).is_file():
        return []
    out = []
    con = open_db_ro(db_path)
    try:
        tables = {n for (n,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "projects" in tables:
            for (folder,) in con.execute("SELECT folder_path FROM projects WHERE kind = 'open_world'"):
                mp = Path(folder) / "project.akun.json"
                if not mp.is_file():
                    continue
                man = json.loads(mp.read_text(encoding="utf-8"))
                for pl in (man.get("chunks") or {}).get("placements") or []:
                    out.append((pl, int(man.get("chunk_x") or 0), int(man.get("chunk_z") or 0)))
        if "world_chunks" in tables:
            for cx, cz, pj in con.execute("SELECT chunk_x, chunk_z, placements_json FROM world_chunks WHERE planet = 'akunalia'"):
                for pl in json.loads(pj or "[]"):
                    out.append((pl, int(cx), int(cz)))
    finally:
        con.close()
    return out


def world_scene(hm, houses, db_path: Path | None = None) -> dict:
    import world_features as F

    items = []
    for h in houses:
        items.append(make_item(h.code.lower(), h.name, "house", h.x, h.y, *h.half_xy, h.z_bottom, h.z_top, rot_deg=h.rot_deg,
                               front=h.front, obstacle=h.kind != "underground", aliases=[h.code, h.slug, h.region]))
    # hầm Khu 9: cửa hầm (mốc, bộ giải đo khoảng hở riêng trong lòng hầm)
    import world_heightmap as WH

    px, py = L.TUNNEL["path"][0]
    gz = WH.sample(hm, px, py)
    items.append(make_item("ham_khu9", "Cửa Hầm Khu 9", "tunnel", px, py, 4.0, 4.0, gz - 6.0, gz + 4.0, obstacle=False,
                           aliases=["hầm khu 9", "đường hầm", "cửa hầm"], front=(0.0, -1.0)))
    # cầu: mục chủ thể + đoạn mặt cầu theo độ vồng + trụ (chướng ngại); gầm cầu để trống bay qua được
    for br in F.bridge_specs(hm):
        a, b = br["a"], br["b"]
        cx, cy, hl, hw, rot = _seg_box(a, b, br["width"] / 2 + 0.6)
        name = f"Cầu {STYLE_VI.get(br['style'], br['style'])} {br['road'].replace('-', '–')}"
        dz = [float(F.deck_z(br, t)) for t in (0.0, 0.5, 1.0)]
        rid = f"cau_{br['road'].lower().replace('-', '_')}"
        items.append(make_item(rid, name, "bridge", cx, cy, hl, hw, min(dz) - 1.2, max(dz) + 1.4, rot_deg=rot, obstacle=False,
                               aliases=[br["road"], "cây cầu"]))
        n = 8
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            p0 = [a[i] + (b[i] - a[i]) * t0 for i in range(2)]
            p1 = [a[i] + (b[i] - a[i]) * t1 for i in range(2)]
            sx, sy, sl, sw, srot = _seg_box(p0, p1, br["width"] / 2 + 0.6)
            zs = [float(F.deck_z(br, t)) for t in (t0, (t0 + t1) / 2, t1)]
            items.append(make_item(f"{rid}#mat{k}", name, "bridge_deck", sx, sy, sl, sw, min(zs) - 1.2, max(zs) + 1.4, rot_deg=srot, subject=False))
        for k, pr in enumerate(br["piers"]):
            items.append(make_item(f"{rid}#tru{k}", name, "pier", pr["x"], pr["y"], 2.0, 2.0, pr["bed"], float(F.deck_z(br, pr["t"])) - 1.0,
                                   rot_deg=rot, subject=False))
    # thác: màn nước tại mép thác (chướng ngại) + hồ đầu nguồn / hồ dưới (mốc)
    for f in L.WATERFALLS:
        fx, fy = f.unit()
        rot = math.degrees(math.atan2(-fx, fy))  # bề rộng màn nước vuông góc hướng chảy
        items.append(make_item(f"thac_{f.code.lower()}", f.name, "waterfall", f.lip[0], f.lip[1], f.width / 2 + 1.0, 4.0, f.bottom_z, f.top_z + 2.0,
                               rot_deg=rot, front=(fx, fy), aliases=[f.code, "thác"]))
    names = {"F1_nguon": "Hồ đầu nguồn Thác Hồ Nguồn", "F2_nguon": "Hồ đầu nguồn Thác Cao Nguyên", "F3_nguon": "Hồ đầu nguồn Thác Dưới Đảo Bay",
             "F2_duoi": "Hồ dưới Thác Cao Nguyên", "A5_ho_nui": "Hồ Núi dưới Đảo Bay"}
    for p in F.pools():
        items.append(make_item(f"ho_{p['name'].lower()}", names.get(p["name"], p["name"]), "pool", p["x"], p["y"], p["r"], p["r"], p["level"] - 2, p["level"],
                               obstacle=False, aliases=[p["name"], "hồ"]))
    rx, ry = L.RIVER[0]
    items.append(make_item("ho_nguon", "Hồ Nguồn Đại Giang", "lake", rx, ry, 40, 40, -2.0, 0.0, obstacle=False, aliases=["hồ nguồn", "nguồn sông"]))
    rx, ry = L.RIVER[5]
    items.append(make_item("dai_giang", "Đại Giang Behadona", "river", rx, ry, 45, 45, -3.0, 0.0, obstacle=False, aliases=["sông", "đại giang"]))
    ox, oy, orr = L.CRESCENT["outer"]
    items.append(make_item("noi_hai", "Nội Hải Bán Nguyệt", "lake", ox, oy, orr, orr, -3.0, 0.0, obstacle=False, aliases=["hồ bán nguyệt", "nội hải"]))
    cs = L.CLOUD_SEA
    items.append(make_item("bien_may", "Biển Mây dưới Đảo Bay", "cloud", *cs["center"], cs["radius"], cs["radius"], cs["z0"], cs["z1"], obstacle=False,
                           aliases=["biển mây", "mây"]))
    # làng: mốc làng + từng nhà/tháp canh làm chướng ngại (không vào prompt)
    for v in F.place_villages(hm, houses):
        vx, vy = v["center"]
        homes = v["houses"] + ([v["tower"]] if v.get("tower") else [])
        zs = [hh["z"] for hh in homes] or [WH.sample(hm, vx, vy)]
        items.append(make_item(f"lang_{v['code'].lower()}", v["name"], "village", vx, vy, 60, 60, min(zs), max(zs) + VILLAGE_HOUSE_H, obstacle=False,
                               aliases=[v["code"], "làng"]))
        for k, hh in enumerate(homes):
            top = VILLAGE_TOWER_H if hh is v.get("tower") else VILLAGE_HOUSE_H
            items.append(make_item(f"vh:{v['code'].lower()}#{k}", v["name"], "village_house", hh["x"], hh["y"], hh["w"] / 2 + 0.5, hh["d"] / 2 + 0.5,
                                   hh["z"] - 0.5, hh["z"] + hh.get("plinth", 0.0) + top, rot_deg=math.degrees(hh.get("rot", 0.0)), subject=False))
    if FANTASY_JSON.is_file():  # vật thể fantasy (khi đã đúc + đặt): cùng khuôn placement của ô
        for pl in json.loads(FANTASY_JSON.read_text(encoding="utf-8")).get("placements", []):
            it = user_item(hm, {**pl, "id": "fx_" + str(pl.get("id", ""))}, int(pl.get("chunk_x", 0)), int(pl.get("chunk_z", 0)))
            if it:
                it["kind"] = "fantasy"
                items.append(it)
    for pl, cx, cz in read_user_placements(db_path or default_db_path()):
        it = user_item(hm, pl, cx, cz)
        if it and all(x["id"] != it["id"] for x in items):
            items.append(it)
    return {
        "schema": SCHEMA,
        "scope": "world",
        "ground": {"type": "heightmap", "path": str(L.WORLD_DIR / "data" / "heightmap_2m.npz"), "sea_level": L.SEA_LEVEL},
        "items": items,
        "clips": [],
        "depth": {"near": 5.0, "far": 1500.0},
        "defaults": {"min_agl": 8.0, "min_gap": 5.0, "scale_m": 2 * L.HALF},
        "extent": {"min": [-L.HALF, -L.HALF, -20.0], "max": [L.HALF, L.HALF, 600.0]},
    }


def load_scene(scope: str, db_path: Path | None = None, hm=None, houses=None) -> dict:
    """`world` | `project:<slug>` | `project:<slug>:mechanism`."""
    if scope == "world":
        import world_heightmap as WH

        houses = houses or L.attach_bounds()
        hm = hm or WH.load(L.WORLD_DIR / "data" / "heightmap_2m.npz")
        return world_scene(hm, houses, db_path)
    if scope.startswith("project:"):
        rest = scope.split(":", 1)[1]
        slug, _, var = rest.partition(":")
        return project_scene(slug, mechanism=var == "mechanism")
    raise ValueError(f"phạm vi lạ: {scope!r} (cần world | project:<slug>[:mechanism])")


# ---------------- tra cứu + bản rút gọn cho prompt ----------------
def find_item(scene: dict, key) -> dict | None:
    if not isinstance(key, str) or not key.strip():
        return None
    k = fold(key)
    cands = [it for it in scene["items"] if it.get("subject", True)]
    for it in cands:
        if fold(it["id"]) == k:
            return it
    for it in cands:
        if fold(it["name"]) == k or any(fold(a) == k for a in it.get("aliases", [])):
            return it
    for it in cands:  # chứa nhau: "thap eryndor" khớp "Tháp Đồng Hồ Eryndor" thì cần đủ mọi từ
        words = k.split()
        hay = fold(it["name"] + " " + " ".join(it.get("aliases", [])))
        if words and all(w in hay.split() for w in words):
            return it
    return None


def brief(scene: dict, max_nodes: int = 40) -> dict:
    """Bản rút gọn đưa vào prompt AI: tên, tâm, cỡ (rộng, sâu, cao), mặt chính, loại."""
    subs = [it for it in scene["items"] if it.get("subject", True)]
    if scene["scope"] != "world":
        model = [it for it in subs if it["kind"] == "model"]
        nodes = sorted((it for it in subs if it["kind"] == "node"), key=lambda it: -(it["box"]["half"][0] * it["box"]["half"][1] * (it["box"]["z1"] - it["box"]["z0"])))
        subs = model + nodes[:max_nodes]
    out = []
    for it in subs:
        b = it["box"]
        s = {"id": it["id"], "name": it["name"], "kind": it["kind"], "center": [round(v, 1) for v in it["center"]],
             "size": [round(2 * b["half"][0], 1), round(2 * b["half"][1], 1), round(b["z1"] - b["z0"], 1)], "front": it["front"]}
        if it.get("aliases"):
            s["aliases"] = it["aliases"][:3]
        out.append(s)
    return {"scope": scene["scope"], "subjects": out, "clips": scene.get("clips", []), "defaults": scene.get("defaults", {}),
            "ground": scene["ground"]["type"]}
