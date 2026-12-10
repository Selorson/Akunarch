r"""
Akunarch A2 — Cao Nguyên Ánh Sáng & Thánh Thôn Cổ Thụ Eldarin (`eldarin-sanctuary-village`): BẢN THẬT (Tinh chỉnh cục bộ v2 2026-12-05).
Khớp góc hero `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a2_eldarin_sanctuary_real_hero.jpg` (40×40×44 m).
Bộ phận: `eldarin_sanctuary_village_real_parts.py` (bản cơ khí vẫn dùng `eldarin_sanctuary_village_parts.py`, không đụng).
"""

from __future__ import annotations

import json
import math
import shutil
import sys
import tempfile
import time
from collections import deque
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as mb  # noqa: E402
import _aaa_monument_kit as kit  # noqa: E402
import eldarin_sanctuary_village_real_parts as ep  # noqa: E402

SLUG = "eldarin-sanctuary-village"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(OUT_GLB.parent)))
    kit.BAKED_DIR = _OWN_TMP_BAKED
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    ("cliff_water", "Khối nền đá granite, Hồ ngọc lam & 2 Thác nước", "Granite Plateau, Turquoise Lake & Twin Waterfalls",
     "Sa bàn 40×40 m vách đá granite khối tròn xếp chồng, mặt cắt hồ ngọc lam trên tấm đá ở góc trước, suối thềm giữa đổ thành 2 thác.",
     "40×40 m plateau of stacked rounded granite boulders with a turquoise lake cut-away on a stone slab at the front corner and a terrace stream falling in two cascades.", 0.0),
    ("paths_bridge", "Đường đá cuội suối, Cầu thang đá sườn đồi, Cầu vòm & Bến gỗ", "Natural River-Cobble Paths, Hillside Stone Stairway, Arch Bridge & Timber Dock",
     "Đường đá cuội suối đa giác khít mạch uốn mềm có gờ đá viền và ngã ba bo tròn tự nhiên, cầu thang đá phiến sườn đồi êm ái, cầu vòm đá và bến đậu thuyền 6 cọc gỗ.",
     "Smoothly curving river-cobble paths with rounded forks, a natural hillside stone stairway, a stone arch bridge and a six-post timber dock.", 2.0),
    ("village", "2 Nhà khung gỗ mái đá cân đối & Khuôn viên thềm làng thoáng đẹp", "Two Balanced Timber-Framed Slate Cottages & Decorated Village Terrace",
     "2 căn nhà khung gỗ mái đá phiến cân đối (nhà chính thềm làng có sảnh hiên + cửa mái, nhà gác cầu thềm đông), khuôn viên thoáng đãng với cây xanh nhỏ, đá rêu, hoa cỏ và hàng rào gỗ mộc.",
     "Two balanced timber-framed slate cottages and an airy village terrace graced with small trees, mossy boulders, wildflowers and rustic wooden fences.", 4.1),
    ("portal", "Cổng vòm nhọn đá rêu & Đèn lồng treo tâm vòm", "Mossy Pointed Stone Arch & Center-Hung Lantern",
     "Cổng vòm nhọn 2 trụ đá khối trên 3 bậc tròn ở thềm z=10,5 m với đúng 1 đèn lồng sắt lớn treo chính giữa đỉnh vòm thả xuống.",
     "Pointed mossy stone arch on three round steps at z=10.5 m with a single central keystone-hung lantern.", 6.2),
    ("sacred_tree", "Đại Cổ Thụ Ánh Sáng, Quần thể đá rêu gốc 360° & Núi đá sau", "Sacred Tree of Light, 360° Root Boulders & Rear Crags",
     "Đại Cổ Thụ thân bện bạc vân ngọc lam vươn tới z≈44 m, bộ rễ liền mạch 360° bám chặt quần thể đá rêu gốc cây và rủ xuống vách trước lẫn lưng núi sau; 8 mỏm granite phía sau.",
     "Ancient braided silver-bark tree veined in turquoise to z≈44 m with seamless 360° roots gripping mossy base boulders and draping down the cliff, backed by eight granite crags.", 8.6),
]


def _compute_walk_graph(ctx):
    segs = []
    for pts, _w in ctx.paths:
        segs.append((pts[0], pts[-1]))
        for a, b in zip(pts[::4], pts[4::4]):
            segs.append((a, b))
        segs.append((pts[(len(pts) - 1) // 4 * 4], pts[-1]))
    for sp in (ep.STAIRS_MAIN, ep.STAIRS_DOCK):
        segs.append((sp["p0"], sp["p1"]))
    segs.append((ep.BRIDGE["a"], ep.BRIDGE["b"]))

    pts_list = []

    def nid(p, tol=0.85):
        for i, q in enumerate(pts_list):
            if math.hypot(p[0] - q[0], p[1] - q[1]) <= tol:
                return i
        pts_list.append(tuple(p))
        return len(pts_list) - 1

    adj = {}
    for a, b in segs:
        ia, ib = nid(a), nid(b)
        adj.setdefault(ia, set()).add(ib)
        adj.setdefault(ib, set()).add(ia)

    start_id = nid(ctx.key_nodes["dock"], tol=0.85)
    seen = {start_id}
    q = deque([start_id])
    while q:
        u = q.popleft()
        for v in adj.get(u, ()):
            if v not in seen:
                seen.add(v)
                q.append(v)

    reachable = []
    for k, pos in ctx.key_nodes.items():
        if nid(pos, tol=0.85) in seen:
            reachable.append(k)
    return {
        "connected": len(reachable) == len(ctx.key_nodes),
        "reachable": sorted(reachable),
        "nodes": len(pts_list),
    }


def _stair_flight_qa(ctx, spec, connect_pts):
    x0, y0 = spec["p0"]
    x1, y1 = spec["p1"]
    z0, z1 = float(spec["z0"]), float(spec["z1"])
    n = int(spec["n"])
    L = math.hypot(x1 - x0, y1 - y0)
    dz = abs(z1 - z0)
    slope_deg = math.degrees(math.atan2(dz, L))
    riser_m = dz / n
    tread_m = L / n
    exposed = 0
    for i in range(n):
        t_mid = (i + 0.5) / n
        xm = x0 + (x1 - x0) * t_mid
        ym = y0 + (y1 - y0) * t_mid
        zt = (z0 + riser_m * (i + 1)) if z1 >= z0 else (z0 - riser_m * i)
        if zt > ep.zf(ctx, xm, ym) + 0.06:
            exposed += 1
    p_a, z_a, p_b, z_b = connect_pts
    gap_xy = max(math.hypot(x0 - p_a[0], y0 - p_a[1]), math.hypot(x1 - p_b[0], y1 - p_b[1]))
    gap_z = max(abs(z0 - z_a), abs(z1 - z_b))
    return {
        "slope_deg": round(slope_deg, 2),
        "riser_m": round(riser_m, 4),
        "tread_m": round(tread_m, 4),
        "total_steps": n,
        "exposed_steps": exposed,
        "end_gap_xy_m": round(gap_xy, 4),
        "end_gap_z_m": round(gap_z, 4),
    }


def _compute_tree_root_qa(scene, ctx):
    """Kiểm định 360° chân rễ Đại Cổ Thụ: 0 mảnh vụn rời dưới thấp, 0 lưỡi đá thừa mặt sau, 0 khe hở gầm trên cả 24 quạt góc."""
    ob = scene.objects["A2R_sacred_tree"]
    tx, ty, _ = ep.lay.TREE_BASE
    vs_w = np.array([list(ob.matrix_world @ v.co) for v in ob.data.vertices], dtype=np.float64)

    # 1) Kiểm lưỡi đá thừa mặt sau (y > 15.5, r > 4.6, z < 23.0)
    r_all = np.hypot(vs_w[:, 0] - tx, vs_w[:, 1] - ty)
    back_shard = int(np.sum((vs_w[:, 2] < 23.0) & (vs_w[:, 1] > 15.5) & (r_all > 4.65)))

    # 2) Kiểm đảo lưới rời ở vùng thấp z < 25.0 bằng KDTree 6mm (không lệch biên làm tròn)
    from mathutils.kdtree import KDTree
    kd = KDTree(len(vs_w))
    for idx_v, co in enumerate(vs_w):
        kd.insert(co, idx_v)
    kd.balance()
    adj: list[list[int]] = [[] for _ in range(len(vs_w))]
    for idx_v, co in enumerate(vs_w):
        for (_c, j_idx, _d) in kd.find_range(co, 6e-3):
            if j_idx != idx_v:
                adj[idx_v].append(j_idx)
    for e in ob.data.edges:
        ia, ib = e.vertices[0], e.vertices[1]
        adj[ia].append(ib)
        adj[ib].append(ia)
    visited = [False] * len(vs_w)
    comps = []
    for i in range(len(vs_w)):
        if visited[i]:
            continue
        st = [i]
        visited[i] = True
        comp = [i]
        while st:
            u = st.pop()
            for w_i in adj[u]:
                if not visited[w_i]:
                    visited[w_i] = True
                    comp.append(w_i)
                    st.append(w_i)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    detached_low = sum(1 for c in comps[1:] if float(vs_w[c, 2].max()) < 25.0)

    # 3) Kiểm hở gầm trên 24 quạt góc (mỗi quạt 15°) quanh 360°
    low_vs = vs_w[vs_w[:, 2] < 22.8]
    angs = np.degrees(np.arctan2(low_vs[:, 1] - ty, low_vs[:, 0] - tx))
    max_gap = -9.9
    for s_idx in range(24):
        a0 = -180.0 + s_idx * 15.0
        m = (angs >= a0) & (angs < a0 + 15.0)
        if not np.any(m):
            continue
        sub = low_vs[m]
        j_min = int(np.argmin(sub[:, 2]))
        vx, vy, vz = float(sub[j_min, 0]), float(sub[j_min, 1]), float(sub[j_min, 2])
        zg = ep.zf(ctx, vx, vy)
        max_gap = max(max_gap, vz - zg)

    return {
        "detached_low_islands": detached_low,
        "back_shard_verts": back_shard,
        "max_360_gap_m": round(max(0.0, max_gap), 4),
        "front_cliff_roots": getattr(ctx, "front_cliff_roots", 0),
        "back_roots": getattr(ctx, "back_roots", 0),
        "base_boulders": getattr(ctx, "n_base_boulders", 0),
    }


def qa_report(scene, ctx):
    import bmesh
    rep = {"closed": {}, "overlaps": [], "triangles": 0}
    closed_prefix = (
        "A2R_terrain", "A2R_cliff_rocks_", "A2R_rear_peaks", "A2R_bridge_body",
        "A2R_lake_water", "A2R_stream_water", "A2R_garden_moss_rocks", "A2R_tree_base_boulders",
    )
    bvh = {}
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        ob.data.calc_loop_triangles()
        rep["triangles"] += len(ob.data.loop_triangles)
        if ob.name.startswith(closed_prefix):
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            rep["closed"][ob.name] = all(e.is_manifold for e in bm.edges)
            bm.free()
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        bvh[ob.name] = BVHTree.FromBMesh(bm)
        bm.free()

    buildings = [n for n in bvh if n.startswith(("A2R_house_", "A2R_bridge_", "A2R_arch_"))]
    nature = [n for n in bvh if n.startswith(("A2R_rear_peaks", "A2R_cliff_rocks_", "A2R_sacred_tree", "A2R_tree_roots", "A2R_tree_base_boulders"))]
    for b in buildings:
        for nname in nature:
            hits = bvh[b].overlap(bvh[nname])
            if hits:
                rep["overlaps"].append({"building": b, "nature": nname, "pairs": len(hits)})

    bodies = [n for n in bvh if n.startswith("A2R_house_") and n.endswith("_body")]
    rep["path_house_overlaps"] = [
        {"house": b, "pairs": len(bvh[b].overlap(bvh["A2R_cobble_paths"]))}
        for b in bodies if bvh[b].overlap(bvh["A2R_cobble_paths"])
    ]

    decor_names = [
        n for n in bvh
        if n in (
            "A2R_wooden_fence", "A2R_wooden_crates", "A2R_barrels", "A2R_pines",
            "A2R_village_trees", "A2R_garden_moss_rocks", "A2R_village_lanterns", "A2R_flower_bushes",
        )
    ]
    walk_meshes = [n for n in ("A2R_cobble_paths", "A2R_stone_stairs", "A2R_dock_stairs") if n in bvh]
    decor_hits = []
    for dn in decor_names:
        for wn in walk_meshes:
            hits = bvh[dn].overlap(bvh[wn])
            if hits:
                decor_hits.append({"decor": dn, "walkway": wn, "pairs": len(hits)})
    rep["decor_path_overlaps"] = decor_hits

    h_metrics = {}
    for k, h in ep.HOUSES.items():
        cx, cy = h["c"]
        rz = h["rz"]
        w, d = h["w"], h["d"]
        z_base_bot = h["z"] - 1.55
        max_gap = 0.0
        for sx in (-w / 2, w / 2):
            for sy in (-d / 2, d / 2):
                wx = cx + sx * math.cos(rz) - sy * math.sin(rz)
                wy = cy + sx * math.sin(rz) + sy * math.cos(rz)
                zg = ep.zf(ctx, wx, wy)
                max_gap = max(max_gap, z_base_bot - zg)
        h_metrics[k] = {
            "w": w, "d": d, "wall": h["wall"], "rise": h["rise"],
            "rise_over_w": round(h["rise"] / w, 4),
            "ground_gap_m": round(max(0.0, max_gap), 4),
        }
    rep["house_metrics"] = h_metrics

    max_turn = 0.0
    for pts, _w in ctx.paths:
        for a, b, c in zip(pts, pts[1:], pts[2:]):
            v1 = Vector((b[0] - a[0], b[1] - a[1], 0.0))
            v2 = Vector((c[0] - b[0], c[1] - b[1], 0.0))
            if v1.length > 1e-5 and v2.length > 1e-5:
                max_turn = max(max_turn, math.degrees(v1.angle(v2)))

    curb_ob = scene.objects["A2R_path_curbs"]
    curb_pts = [(curb_ob.matrix_world @ v.co)[:2] for v in curb_ob.data.vertices]
    critical_cores = [
        ("dock_stairs_top", ep.STAIRS_DOCK["p0"], 0.65),
        ("main_stairs_bot", ep.STAIRS_MAIN["p0"], 0.72),
        ("main_stairs_top", ep.STAIRS_MAIN["p1"], 0.75),
        ("bridge_west", ep.BRIDGE["a"], 0.85),
        ("bridge_east", ep.BRIDGE["b"], 0.85),
    ]
    blocked_mouths = [
        mname for mname, (mx, my), mr in critical_cores
        if any(math.hypot(px - mx, py - my) < mr for px, py in curb_pts)
    ]

    cob_img = next(
        n.image for n in ctx.mats["cobble"].node_tree.nodes
        if n.type == "TEX_IMAGE" and n.image is not None and "basecolor" in n.image.name.lower()
    )
    px_arr = np.asarray(cob_img.pixels[:], dtype=np.float32).reshape(-1, 4)[:, :3]
    rep["path_metrics"] = {
        "max_turn_deg": round(max_turn, 2),
        "curb_stones": ctx.curb_count,
        "max_curb_gap_m": round(ctx.max_curb_gap_m, 4),
        "cobble_mean_luma": round(float(px_arr.mean()), 4),
        "blocked_mouths": blocked_mouths,
    }

    p_main = ctx.paths[0][0]
    p_upper = ctx.paths[3][0]
    rep["stair_metrics"] = {
        "dock": _stair_flight_qa(
            ctx, ep.STAIRS_DOCK,
            (p_main[0], ep.zf(ctx, *p_main[0]), ep.DOCK["a"], ep.DOCK["z"]),
        ),
        "main": _stair_flight_qa(
            ctx, ep.STAIRS_MAIN,
            (p_main[-1], ep.zf(ctx, *p_main[-1]), p_upper[0], ep.zf(ctx, *p_upper[0])),
        ),
    }
    rep["walk_graph"] = _compute_walk_graph(ctx)
    rep["tree_root_metrics"] = _compute_tree_root_qa(scene, ctx)
    return rep


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("ELDARIN HIGHLAND SANCTUARY VILLAGE — REAL (A2 refined v2)")
        ctx = ep.Ctx(scene, ep.build_materials(), allow_missing_sculpts="--allow-missing-sculpts" in sys.argv)
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        ep.build_terrain(ctx, empties["cliff_water"])
        ep.layout_items(ctx)
        ep.build_water(ctx, empties["cliff_water"])
        _g, ctx.n_cliff_rocks = ep.build_cliff_rocks(ctx, empties["cliff_water"])
        ep.build_stairs(ctx, empties["paths_bridge"])
        ep.build_paths(ctx, empties["paths_bridge"])
        ep.build_bridge(ctx, empties["paths_bridge"])
        ep.build_dock_boat(ctx, empties["paths_bridge"])
        ep.build_house(ctx, "N1", empties["village"], ep.n1_extra)
        ep.build_house(ctx, "N2", empties["village"], ep.n2_extra)
        ep.build_props(ctx, empties["village"])
        ep.build_arch_gate(ctx, empties["portal"])
        ep.build_arch_wall(ctx, empties["portal"])
        if ctx.lantern_spots:
            ep.build_standing_lanterns(ctx, empties["portal"], ctx.lantern_spots)
        ep.build_peaks(ctx, empties["sacred_tree"])
        ep.build_tree(ctx, empties["sacred_tree"])

        bpy.context.view_layer.update()
        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            slots = list(ob.data.materials)
            if not slots or any(s is None for s in slots):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")

        rep = qa_report(scene, ctx)
        rep["counts"] = {
            "houses": len(ep.HOUSES),
            "chimneys": 2,
            "arch_hanging_lanterns": 1,
            "lanterns": 1 + len(ctx.lantern_spots),
            "village_lanterns": len(ctx.village_lanterns),
            "pines": len(ep.PINES),
            "village_trees": len(ep.VILLAGE_TREES),
            "garden_rocks": len(ctx.garden_rocks) * 2,
            "dock_posts": 6,
            "rowboats": 0,
            "bridge_ball_posts": 4,
            "arch_steps": 3,
            "stairs_steps": ep.STAIRS_MAIN["n"],
            "dock_steps": ep.STAIRS_DOCK["n"],
            "falls": 2,
            "peaks": len(ctx.peaks),
            "cliff_rocks": ctx.n_cliff_rocks,
        }
        rep["paths"] = [[list(map(float, p)) for p in pts] for pts, _w in ctx.paths]
        rep["bridge_ends"] = [list(ep.BRIDGE["a"]), list(ep.BRIDGE["b"])]

        sw = scene.objects["A2R_stream_water"]
        cx, cy, dx, dy = ctx.stream_cut
        rep["stream_past_lip_m"] = max(
            0.0,
            max(((sw.matrix_world @ v.co).x - ctx.lip[0]) * dx + ((sw.matrix_world @ v.co).y - ctx.lip[1]) * dy for v in sw.data.vertices),
        )
        rep["lower_falls_mouth"] = list(ctx.lower_falls_mouth)

        uf = scene.objects["A2R_upper_falls"]
        _fwd, cam_r, _u, _f = ep.lay._basis()
        er = (cam_r[0], cam_r[1]) / np.hypot(cam_r[0], cam_r[1])
        vs = np.array([(uf.matrix_world @ v.co)[:2] for v in uf.data.vertices])
        along = vs @ er
        across = vs @ np.array([-er[1], er[0]])
        rep["upper_falls_facing"] = float(np.ptp(along) / max(1e-6, np.ptp(across)))
        rep["stairs_exposed"] = rep["stair_metrics"]["main"]["exposed_steps"]

        tris = rep["triangles"]
        print(f"[ELDARIN_REAL] objects={len(scene.objects)} triangles={tris}")
        if tris > 600_000:
            raise RuntimeError(f"Vượt ngân sách tam giác: {tris} > 600000")

        bpy.ops.export_scene.gltf(
            filepath=str(OUT_GLB), export_format="GLB", use_visible=True, export_yup=True, export_apply=True,
            export_texcoords=True, export_normals=True, export_tangents=False, export_materials="EXPORT", export_extras=True,
            export_image_format="JPEG", export_jpeg_quality=92,
            export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
            export_draco_position_quantization=14, export_draco_normal_quantization=10, export_draco_texcoord_quantization=12,
        )
        parts_json = [
            {"id": f"part_{pid}", "name_vi": vi, "name_en": en, "summary_vi": svi, "summary_en": sen, "dir": [0, d, 0]}
            for pid, vi, en, svi, sen, d in PARTS
        ]
        OUT_GLB.with_suffix(".parts.json").write_text(json.dumps(parts_json, ensure_ascii=False, indent=2), encoding="utf-8")
        OUT_GLB.with_suffix(".qa.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"=== [ELDARIN_REAL] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
