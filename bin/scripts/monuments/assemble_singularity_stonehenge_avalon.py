r"""
Akunarch E7 — Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge (`singularity-stonehenge-avalon`): BẢN THẬT (2026-12-05).
Đối chiếu 1:1 với `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e7_stonehenge_avalon_real_hero.jpg` (1376 × 768).
Bảo toàn 100% `singularity_stonehenge_avalon_parts.py` cho Bản Cơ Khí; Bản Thật dùng `singularity_stonehenge_avalon_real_layout.py` & `singularity_stonehenge_avalon_real_parts.py`.

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_singularity_stonehenge_avalon.py -- <out.glb>
Xuất kèm `<stem>.parts.json` và `<stem>.qa.json` (bản JPEG + RGBA Draco, tuyệt đối không chạy KTX2).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import shutil
import sys
import tempfile
import time

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import _monument_builders as mb  # noqa: E402
import singularity_stonehenge_avalon_real_layout as lay  # noqa: E402
import singularity_stonehenge_avalon_real_parts as rp  # noqa: E402

SLUG = "singularity-stonehenge-avalon"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_e7_real_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED

# Luật bắt buộc: đặt kit.MODELS_OUT_DIR trước init_blender_optix_scene() (KINH_NGHIEM §3)
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "base_and_runes",
        "Đế Đĩa Tròn Viền Đồng Khắc 96 Cổ Tự Ø 72 m, Đồi Cỏ Rêu & 3 Vòng Trận Đồ",
        "Ø 72 m Bronze-Rim Rune Base, Mossy Salisbury Mound & 3 Glowing Rune Circles",
        "Đế đĩa tròn đúc đặc 2-manifold viền đồng khắc 96 cổ tự phát sáng 360°, đồi cỏ rêu Salisbury và 3 vòng tròn trận đồ cổ tự kỷ hà.",
        "Watertight 2-manifold Ø 72 m bronze-rimmed Elder Futhark base, mossy Salisbury mound and three glowing geometric rune circles.",
        0.0,
    ),
    (
        "celtic_village",
        "Làng Cổ Pháp Sư Celtic Tiền Cảnh (3+1 Nhà Tròn, 2 Nhà Dài, Giếng, Xe, Lán, Rào & Cây)",
        "Foreground Celtic Hamlet (3+1 Conical Roundhouses, 2 Longhouses, Well, Cart, Shed & Walls)",
        "Cụm làng cổ Celtic phía Nam gồm nhà tròn mái nón, nhà chữ nhật mái tranh rơm phủ rêu, giếng đá, xe kéo, lán củi, bờ rào đá và lùm cây cổ thụ.",
        "Southern Celtic hamlet with mossy straw-thatched roundhouses, stone-and-timber longhouses, stone well, wooden cart, firewood shed, dry-stone walls and flanking oaks.",
        2.2,
    ),
    (
        "stonehenge_circle",
        "Đại Vòng Cự Thạch Stonehenge Cổ Đại 360° (35 Trụ Sarsen, 16 Xà Đá, 15 Đá Lam & 10 Đá Đổ)",
        "Ancient Weathered Stonehenge 360° (35 Sarsens, 16 Lintels, 15 Bluestones & 10 Fallen Slabs)",
        "Đại vòng cự thạch Salisbury cổ đại chạy trọn 360° bao bọc Làng Cổ Celtic gồm dải xà đá liên hoàn, cổng đôi, trụ nghiêng, trụ cụt và 10 phiến đá đổ trên cỏ rêu.",
        "Full 360° weathered Salisbury Stonehenge enclosing the Celtic village with linked lintel runs, leaning monoliths, broken stumps and 10 recumbent slabs.",
        4.6,
    ),
    (
        "avalon_oak_and_chest",
        "Đại Thụ Sồi Avalon Khảm Phù Điêu Cổ Tự & Bệ Rương Bát Giác Tinh Thể Lam Ngọc",
        "Patriarch Avalon Oak with Rune Medallion & Root-Cradled Celtic Octagonal Crystal Chest",
        "Đại Thụ Sồi Avalon thân rễ u bướu khảm phù điêu tròn cổ tự vươn tán xanh rậm sau Bệ Rương Đá Bát Giác chạm hoa văn Celtic mở nắp lộ Tinh Thể Đa Diện Lam Ngọc.",
        "Gnarled Avalon Patriarch Oak bearing a circular rune medallion behind the root-cradled carved Celtic octagonal reliquary chest opening upon a faceted ice-sapphire crystal.",
        7.2,
    ),
    (
        "glass_dome",
        "Vòm Bán Cầu Pha Lê Kết Giới Trong Suốt & Trận Đồ Cổ Tự Đỉnh Vòm",
        "Crystal-Clear Ward Hemisphere & Etched Arcane Crown Circle",
        "Vòm bán cầu pha lê mỏng một lớp siêu trong suốt nhìn xuyên thấu nội cảnh, phản xạ rìa Fresnel dịu và vòng trận đồ cổ tự mờ trên chóp vòm.",
        "Single-shell crystal-clear ward hemisphere with gentle Fresnel rim sheen and translucent arcane Elder Futhark magic circle etched across the upper crown.",
        10.2,
    ),
]

CLOSED_SOLIDS = (
    "SSA_base_disc",
    "SSA_dome_base_collar",
    "SSA_ground_turf",
    "SSA_chest_dais",
    "SSA_root_pedestal",
    "SSA_octagon_chest",
    "SSA_chest_lid",
    "SSA_blue_crystal",
    "SSA_oak_root_buttresses",
)


def _bvh_from_objects(scene: bpy.types.Scene, predicate) -> BVHTree | None:
    vs, fs = [], []
    for ob in scene.objects:
        if ob.type == "MESH" and predicate(ob.name):
            b0 = len(vs)
            vs.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
            ob.data.calc_loop_triangles()
            fs.extend([b0 + idx for idx in tri.vertices] for tri in ob.data.loop_triangles)
    return BVHTree.FromPolygons(vs, fs) if fs else None


def build_qa_report(scene: bpy.types.Scene, ctx: rp.Ctx) -> dict:
    rep = {
        "triangles": 0,
        "unique_triangles": 0,
        "closed": {},
        "out_of_envelope": [],
        "overlaps": {},
        "dome": dict(ctx.dome_qa),
        "stonehenge": {},
        "sanctum_chest": dict(ctx.chest_qa),
        "avalon_oak": dict(ctx.oak_qa),
        "village": dict(ctx.village_qa),
        "traffic": {},
    }

    seen_meshes = set()
    stones_open = 0
    stones_nm = 0
    dome_pen_objs = []

    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        me.calc_loop_triangles()
        rep["triangles"] += len(me.loop_triangles)
        if me.name not in seen_meshes:
            seen_meshes.add(me.name)
            rep["unique_triangles"] += len(me.loop_triangles)

        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(ob.matrix_world)

        if ob.name in CLOSED_SOLIDS:
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
            rep["closed"][ob.name] = {
                "open_edges": sum(1 for e in bm.edges if len(e.link_faces) == 1),
                "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
                "edges": len(bm.edges),
                "z_min": round(float(min(v.co.z for v in bm.verts)), 4),
                "z_max": round(float(max(v.co.z for v in bm.verts)), 4),
            }
        elif ob.name.startswith(("SSA_sarsen_", "SSA_bluestone_", "SSA_fallen_stone_")):
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
            stones_open += sum(1 for e in bm.edges if len(e.link_faces) == 1)
            stones_nm += sum(1 for e in bm.edges if not e.is_manifold)

        if bm.verts:
            max_r = max(math.hypot(v.co.x, v.co.y) for v in bm.verts)
            if max_r > lay.ENVELOPE_RADIUS:
                rep["out_of_envelope"].append({"object": ob.name, "max_r": round(max_r, 3)})

            # Kiểm không vật thể nội cảnh nào xuyên ra ngoài vòm pha lê (trừ đế đĩa ngoài & vành đồng chân vòm)
            if ob.name not in ("SSA_base_disc", "SSA_rune_ring_outer", "SSA_dome_base_collar", "SSA_glass_dome"):
                pts_above = [(v.co.x, v.co.y, v.co.z) for v in bm.verts if v.co.z > 2.40]
                if pts_above:
                    import numpy as np
                    arr = np.array(pts_above, dtype=np.float64)
                    m_sig = lay.dome_signed_margin(arr[:, 0], arr[:, 1], arr[:, 2])
                    n_pen = int((m_sig < -0.02).sum())
                    if n_pen > 0:
                        dome_pen_objs.append({"object": ob.name, "pen_verts": n_pen, "min_margin": round(float(m_sig.min()), 3)})

        bm.free()

    rep["dome"]["scene_dome_penetration_objects"] = dome_pen_objs
    # Đo bán kính bao ngoài của toàn bộ nhà Làng Celtic so với Đại Vòng Cự Thạch Ngoại Vi (`R_OUTER_HENGE`) & độ đồng tâm `(0, 0)` của vòng phép!
    max_house_r = 0.0
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name.startswith(("SSA_roundhouse_", "SSA_village_cottage_front", "SSA_rect_house_")):
            for v in ob.data.vertices:
                wv = ob.matrix_world @ v.co
                rr = math.hypot(wv.x, wv.y)
                if rr > max_house_r:
                    max_house_r = rr

    ward_offsets = {}
    for w_nm in ("SSA_rune_ring_sanctum_outer", "SSA_rune_ring_sanctum_mid"):
        w_ob = scene.objects.get(w_nm)
        if w_ob is not None and len(w_ob.data.vertices) > 0:
            wxs = [(w_ob.matrix_world @ v.co).x for v in w_ob.data.vertices]
            wys = [(w_ob.matrix_world @ v.co).y for v in w_ob.data.vertices]
            ward_offsets[w_nm] = round(math.hypot(0.5 * (min(wxs) + max(wxs)), 0.5 * (min(wys) + max(wys))), 4)

    rep["stonehenge"] = {
        "sarsen_pillars": sum(1 for o in scene.objects if o.name.startswith("SSA_sarsen_pillar_")),
        "sarsen_lintels": sum(1 for o in scene.objects if o.name.startswith("SSA_sarsen_lintel_")),
        "bluestones": sum(1 for o in scene.objects if o.name.startswith("SSA_bluestone_")),
        "fallen_stones": sum(1 for o in scene.objects if o.name.startswith("SSA_fallen_stone_")),
        "outer_henge_r_m": lay.R_OUTER_HENGE,
        "max_village_house_r_m": round(max_house_r, 3),
        "ward_center_offsets_m": ward_offsets,
        "stones_open_edges": stones_open,
        "stones_non_manifold_edges": stones_nm,
        "sanctum_rune_rings_count": sum(
            1 for nm in ("SSA_rune_ring_sanctum_outer", "SSA_rune_ring_sanctum_mid", "SSA_rune_ring_inner")
            if scene.objects.get(nm) is not None
        ),
    }

    # Kiểm khóa lỗi mái ngược chữ V (`\/`) cho `SSA_small_shed` và `SSA_stone_well` (sống nóc giữa phải cao hơn diềm mái >= 0,25 m!)
    inverted_roofs = []
    for r_nm, r_sxy, r_yaw_deg, perp_lim in (
        ("SSA_small_shed", lay.SHED_SXY, -26.0, 0.90),
        ("SSA_stone_well", lay.WELL_SXY, +8.0,  0.65),
    ):
        rob = scene.objects.get(r_nm)
        if rob is not None:
            rcwx, rcwy, rcgz = lay.s2w(r_sxy[0], r_sxy[1], lay.terrain_height_sxy(r_sxy[0], r_sxy[1]))
            ryaw = lay.yaw_s2w(math.radians(r_yaw_deg))
            ay = Vector((-math.sin(ryaw), math.cos(ryaw), 0.0))
            ridge_zs, eave_zs = [], []
            for v in rob.data.vertices:
                wv = rob.matrix_world @ v.co
                if wv.z < rcgz + 1.65:
                    continue
                dy_loc = abs((wv.x - rcwx) * ay.x + (wv.y - rcwy) * ay.y)
                if dy_loc < 0.22:
                    ridge_zs.append(wv.z)
                elif dy_loc > perp_lim:
                    eave_zs.append(wv.z)
            if not ridge_zs or not eave_zs or (max(ridge_zs) - max(eave_zs)) < 0.22:
                inverted_roofs.append(r_nm)
    rep["village"]["inverted_roofs"] = inverted_roofs

    # Kiểm gò đất rêu lấp đặc gầm rễ Đại Thụ Sồi Avalon (đỉnh đất tại tâm gốc cao hơn đáy lưới sồi >= 2,0 m)
    oak_ob_ref = scene.objects.get("SSA_avalon_oak")
    oak_mound_top = float(lay.terrain_height_sxy(lay.OAK_SX, lay.OAK_SY))
    oak_base_z = float(oak_ob_ref.location.z) if oak_ob_ref is not None else 0.0
    rep["avalon_oak"]["root_mound_fill_depth_m"] = round(oak_mound_top - oak_base_z, 3)

    # Kiểm 0 lơ lửng cho toàn bộ nhà & phụ trợ Làng Celtic bằng raycast xuống `SSA_ground_turf`
    turf_bvh = _bvh_from_objects(scene, lambda n: n == "SSA_ground_turf")
    floating = []
    if turf_bvh is not None:
        check_prefixes = ("SSA_roundhouse_", "SSA_village_cottage_front", "SSA_rect_house_", "SSA_stone_well", "SSA_wooden_cart", "SSA_small_shed")
        for ob in scene.objects:
            if ob.type == "MESH" and ob.name.startswith(check_prefixes):
                bm_t = bmesh.new()
                bm_t.from_mesh(ob.data)
                bm_t.transform(ob.matrix_world)
                xs = [v.co.x for v in bm_t.verts]
                ys = [v.co.y for v in bm_t.verts]
                z_lo = min(v.co.z for v in bm_t.verts)
                bm_t.free()
                cx_o = 0.5 * (min(xs) + max(xs))
                cy_o = 0.5 * (min(ys) + max(ys))
                hit = turf_bvh.ray_cast(Vector((cx_o, cy_o, z_lo + 4.0)), Vector((0.0, 0.0, -1.0)), 10.0)
                if hit[0] is None or (z_lo - hit[0].z) > 0.08:
                    floating.append({"name": ob.name, "gap_m": round(z_lo - (hit[0].z if hit[0] else -99.0), 3)})
    rep["village"]["floating_structures"] = floating

    # Kiểm raycast ngang tầm thắt lưng (z + 0,55 m) dọc toàn bộ các cạnh `walk_graph` cấm trụ đá/tường rào/nhà chắn đường!
    obs_bvh = _bvh_from_objects(
        scene,
        lambda n: n.startswith(("SSA_sarsen_pillar_", "SSA_bluestone_", "SSA_fallen_stone_", "SSA_fence_", "SSA_stone_well", "SSA_wooden_cart", "SSA_small_shed", "SSA_roundhouse_", "SSA_village_cottage_front", "SSA_rect_house_")),
    )
    nodes_wg, edges_wg = lay.build_walk_graph()
    blocked_edges = []
    if obs_bvh is not None:
        for na, nb in edges_wg:
            pa = Vector(nodes_wg[na]) + Vector((0.0, 0.0, 0.55))
            pb = Vector(nodes_wg[nb]) + Vector((0.0, 0.0, 0.55))
            # Chừa 0,45 m sát ngưỡng cửa đích nếu nút đầu/cuối là cửa nhà
            dv = pb - pa
            L = dv.length
            u = dv.normalized()
            s0 = 0.55 if na.endswith(("_door", "_entry")) else 0.05
            s1 = L - (0.55 if nb.endswith(("_door", "_entry")) else 0.05)
            if s1 > s0:
                hit = obs_bvh.ray_cast(pa + u * s0, u, s1 - s0)
                if hit[0] is not None:
                    blocked_edges.append(f"{na}->{nb}")

    # Đo chiều rộng & chiều cao thông thủy cổng Trilithon tiền cảnh (`pillar 0, 1` + `lintel 0`)
    p0_sx, p0_sy = lay.sanctum_polar_sxy(lay.SARSEN_PILLAR_SPECS[0][1], lay.SARSEN_PILLAR_SPECS[0][2])
    p1_sx, p1_sy = lay.sanctum_polar_sxy(lay.SARSEN_PILLAR_SPECS[1][1], lay.SARSEN_PILLAR_SPECS[1][2])
    c2c = math.hypot(p1_sx - p0_sx, p1_sy - p0_sy)
    clear_w = c2c - 0.5 * (lay.SARSEN_PILLAR_SPECS[0][3] + lay.SARSEN_PILLAR_SPECS[1][3])
    clear_h = min(lay.SARSEN_PILLAR_SPECS[0][5], lay.SARSEN_PILLAR_SPECS[1][5])
    rep["traffic"] = {
        "blocked_walk_edges": blocked_edges,
        "portal_clear_width_m": round(clear_w, 3),
        "portal_clear_height_m": round(clear_h, 3),
    }

    # Kiểm 24 cặp `BVHTree.overlap == 0` giữa các nhóm công trình!
    is_base = lambda n: n == "SSA_base_disc"                                                   # noqa: E731
    is_collar = lambda n: n == "SSA_dome_base_collar"                                          # noqa: E731
    is_turf = lambda n: n == "SSA_ground_turf"                                                 # noqa: E731
    is_dome = lambda n: n == "SSA_glass_dome"                                                  # noqa: E731
    is_pillars = lambda n: n.startswith("SSA_sarsen_pillar_")                                  # noqa: E731
    is_lintels = lambda n: n.startswith("SSA_sarsen_lintel_")                                  # noqa: E731
    is_bluestones = lambda n: n.startswith("SSA_bluestone_")                                   # noqa: E731
    is_fallen = lambda n: n.startswith("SSA_fallen_stone_")                                    # noqa: E731
    is_dais = lambda n: n == "SSA_chest_dais"                                                  # noqa: E731
    is_roots = lambda n: n == "SSA_root_pedestal"                                              # noqa: E731
    is_chest = lambda n: n == "SSA_octagon_chest"                                              # noqa: E731
    is_lid = lambda n: n == "SSA_chest_lid"                                                    # noqa: E731
    is_crystal = lambda n: n == "SSA_blue_crystal"                                             # noqa: E731
    is_oak = lambda n: n in ("SSA_avalon_oak", "SSA_oak_root_buttresses")                      # noqa: E731
    is_round = lambda n: n.startswith("SSA_roundhouse_") or n == "SSA_village_cottage_front"   # noqa: E731
    is_rect = lambda n: n.startswith("SSA_rect_house_")                                        # noqa: E731
    is_fences = lambda n: n.startswith("SSA_fence_")                                           # noqa: E731
    is_props = lambda n: n in ("SSA_stone_well", "SSA_wooden_cart", "SSA_small_shed")          # noqa: E731
    is_ftrees = lambda n: n.startswith("SSA_flank_tree_")                                      # noqa: E731

    pairs = {
        "base_vs_ground_turf": (is_base, is_turf),
        "base_vs_dome_collar": (is_base, is_collar),
        "dome_collar_vs_ground_turf": (is_collar, is_turf),
        "dome_collar_vs_glass_dome": (is_collar, is_dome),
        "glass_dome_vs_avalon_oak": (is_dome, is_oak),
        "glass_dome_vs_sarsen_pillars": (is_dome, is_pillars),
        "glass_dome_vs_sarsen_lintels": (is_dome, is_lintels),
        "glass_dome_vs_flank_trees": (is_dome, is_ftrees),
        "glass_dome_vs_houses": (is_dome, lambda n: is_round(n) or is_rect(n)),
        "sarsen_pillars_vs_lintels": (is_pillars, is_lintels),
        "adjacent_lintels_even_vs_odd": (
            lambda n: is_lintels(n) and (int(n.rsplit("_", 1)[1]) % 2 == 0),
            lambda n: is_lintels(n) and (int(n.rsplit("_", 1)[1]) % 2 == 1),
        ),
        "dome_and_collar_vs_fallen_stones": (lambda n: is_dome(n) or is_collar(n), is_fallen),
        "sarsen_pillars_vs_bluestones": (is_pillars, is_bluestones),
        "standing_stones_vs_fallen_stones": (lambda n: is_pillars(n) or is_bluestones(n) or is_lintels(n), is_fallen),
        "sarsen_pillars_vs_avalon_oak": (is_pillars, is_oak),
        "sarsen_lintels_vs_avalon_oak": (is_lintels, is_oak),
        "bluestones_vs_avalon_oak": (lambda n: is_bluestones(n) or is_fallen(n), is_oak),
        "chest_dais_vs_root_pedestal": (is_dais, is_roots),
        "root_pedestal_vs_octagon_chest": (is_roots, is_chest),
        "octagon_chest_vs_chest_lid": (is_chest, is_lid),
        "octagon_chest_vs_blue_crystal": (is_chest, is_crystal),
        "chest_lid_vs_blue_crystal": (is_lid, is_crystal),
        "avalon_oak_vs_chest_and_lid": (is_oak, lambda n: is_chest(n) or is_lid(n) or is_roots(n)),
        "roundhouses_vs_rect_houses": (is_round, is_rect),
        "houses_vs_fences": (lambda n: is_round(n) or is_rect(n), is_fences),
        "houses_vs_village_props": (lambda n: is_round(n) or is_rect(n), is_props),
        "houses_vs_sarsen_stones": (lambda n: is_round(n) or is_rect(n), lambda n: is_pillars(n) or is_bluestones(n) or is_fallen(n)),
        "fences_vs_sarsen_stones": (is_fences, lambda n: is_pillars(n) or is_bluestones(n) or is_fallen(n)),
        "flank_trees_vs_sarsen_stones": (is_ftrees, lambda n: is_pillars(n) or is_lintels(n) or is_bluestones(n) or is_fallen(n)),
        "houses_vs_flank_trees": (lambda n: is_round(n) or is_rect(n), is_ftrees),
    }
    for k, (pa, pb) in pairs.items():
        ta, tb = _bvh_from_objects(scene, pa), _bvh_from_objects(scene, pb)
        cnt = len(ta.overlap(tb)) if (ta and tb) else -1
        rep["overlaps"][k] = cnt
        if cnt > 0:
            obs_a = [o for o in scene.objects if o.type == "MESH" and pa(o.name)]
            obs_b = [o for o in scene.objects if o.type == "MESH" and pb(o.name)]
            hits = []
            for oa in obs_a:
                ba = _bvh_from_objects(scene, lambda n, t=oa.name: n == t)
                for ob_i in obs_b:
                    bb = _bvh_from_objects(scene, lambda n, t=ob_i.name: n == t)
                    if ba and bb and ba.overlap(bb):
                        hits.append(f"{oa.name}<->{ob_i.name}")
            print(f"[OVERLAP_DETAIL] {k} ({cnt}): {hits[:10]}")

    return rep


def main() -> None:
    try:
        scene, t0 = kit.init_blender_optix_scene("STONEHENGE & AVALON OAK SANCTUARY — REAL REDO (E7)")
        mats, dome_stats = rp.build_materials()
        ctx = rp.Ctx(scene=scene, mats=mats, dome_qa=dome_stats)
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        rp.build_base_terrain_and_runes(ctx, empties["base_and_runes"])
        rp.build_stonehenge_circle(ctx, empties["stonehenge_circle"])
        rp.build_avalon_oak_and_chest(ctx, empties["avalon_oak_and_chest"])
        rp.build_celtic_village(ctx, empties["celtic_village"])
        rp.build_glass_dome(ctx, empties["glass_dome"])
        bpy.context.view_layer.update()

        for ob in scene.objects:
            if ob.type == "MESH":
                slots = list(ob.data.materials)
                if not slots or any(s is None for s in slots):
                    raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
                if len(ob.data.uv_layers) < 1:
                    raise RuntimeError(f"Mesh '{ob.name}' thiếu lớp UV")

        qa = build_qa_report(scene, ctx)
        print(
            f"[STONEHENGE_AVALON_REDO] objects={len(scene.objects)} "
            f"unique_tris={qa['unique_triangles']} inst_tris={qa['triangles']} overlaps={qa['overlaps']}"
        )
        if qa["triangles"] > 600_000:
            raise RuntimeError(f"Vượt ngân sách tam giác Bản thật: {qa['triangles']} > 600000")

        OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=str(OUT_GLB),
            export_format="GLB",
            use_visible=True,
            export_yup=True,
            export_apply=True,
            export_texcoords=True,
            export_normals=True,
            export_tangents=False,
            export_materials="EXPORT",
            export_image_format="AUTO",
            export_jpeg_quality=92,
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
            export_draco_position_quantization=14,
            export_draco_normal_quantization=10,
            export_draco_texcoord_quantization=12,
        )
        parts_json = [
            {"id": f"part_{pid}", "name_vi": vi, "name_en": en, "summary_vi": svi, "summary_en": sen, "dir": [0, d, 0]}
            for pid, vi, en, svi, sen, d in PARTS
        ]
        OUT_GLB.with_suffix(".parts.json").write_text(json.dumps(parts_json, ensure_ascii=False, indent=2), encoding="utf-8")
        OUT_GLB.with_suffix(".qa.json").write_text(json.dumps(qa, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"=== [STONEHENGE_AVALON_REDO] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
