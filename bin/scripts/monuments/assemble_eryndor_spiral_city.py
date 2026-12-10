r"""
Akunarch E1-B — Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (`eryndor-spiral-city`): BẢN THẬT (2026-12-05).
Đối chiếu 1:1 với `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e1_eryndor_spiral_city_real_hero.jpg` (1376 × 768).
Giữ nguyên 100% `eryndor_spiral_city_parts.py` cho bản cơ khí; Bản thật dùng `eryndor_spiral_city_real_layout.py` & `eryndor_spiral_city_real_parts.py`.

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_eryndor_spiral_city.py -- <out.glb>
Xuất kèm `<stem>.parts.json` và `<stem>.qa.json` (bản JPEG Draco, tuyệt đối không chạy KTX2).
"""
from __future__ import annotations

import json
import math
import shutil
import sys
import tempfile
import time
from pathlib import Path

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
import eryndor_spiral_city_real_layout as lay  # noqa: E402
import eryndor_spiral_city_real_parts as rp  # noqa: E402

SLUG = "eryndor-spiral-city"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
_OWN_TMP_BAKED: Path | None = Path(tempfile.mkdtemp(prefix="_tmp_e1b_baked_", dir=str(OUT_GLB.parent)))
kit.BAKED_DIR = _OWN_TMP_BAKED

# Bắt buộc đặt kit.MODELS_OUT_DIR trước init_blender_optix_scene() (KINH_NGHIEM §3)
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "base",
        "Bệ Đá Vuông Vát Gờ Cổ Điển 64×64 m, Thảm Tuyết & Rừng Thông 4 Góc",
        "64×64 m Classical Chamfered Stone Plinth, Snowbanks & Four-Corner Pine Groves",
        "Bệ sa bàn đá vuông đúc đặc 2-manifold vát gờ 3 bậc cổ điển, thảm tuyết mùa đông và 4 cụm rừng thông tuyết tách lối đón 4 cầu Tứ Phương.",
        "Watertight 2-manifold 64×64 m classical stone plinth, sculpted winter snowbanks and four corner snow-pine groves framing the cardinal approaches.",
        0.0,
    ),
    (
        "tier1",
        "Tường Thành 36 Vòm Mù, Hào Băng, 4 Cầu – 4 Cổng Đá Sát Chân Núi – 4 Nhà Canh Gác",
        "36-Arch Curtain Wall, Frozen Canal, 4 Bridges, 4 Mountain-Foot Portals & Guardhouses",
        "Tường thành phòng thủ 36 vòm mù mịn, hào băng xanh ngọc 36 tảng băng trôi, 4 cầu vòm đá dẫn thẳng vào 4 cổng hầm tạc sát vách núi đá đen kèm 4 Nhà Canh Gác và xóm chân núi.",
        "36-arch defensive wall, frozen turquoise canal with 36 ice floes, 4 stone bridges leading straight into 4 mountain-foot tunnel portals with 4 guardhouses and sparse foothill cottages.",
        1.8,
    ),
    (
        "tier2",
        "Đường Bậc Đá Xoắn Ốc Tự Nhiên Bám Triền Núi (`1,53 vòng` CCW) & Nhà Nép Triền Đá",
        "Natural Winding Mountain Stone Trail (`1.53` CCW Turns) & Cliffside Dwellings",
        "Đường bậc đá phiến thô mộc uốn xoắn ốc 1,53 vòng ngược chiều kim đồng hồ bám theo địa hình sườn núi tự nhiên từ chân núi lên thẳng cổng Sân Đỉnh.",
        "Rough-hewn mountain stone trail winding 1.53 counter-clockwise turns along natural rocky shelves from the foothills directly onto the summit plaza.",
        3.6,
    ),
    (
        "tier3",
        "Các Kệ Đá Đen Triền Cao, Cụm Nhà Gỗ Sườn Tuyết & Rừng Thông Núi Cao",
        "Upper Basalt Crag Ledges, Snow-Slope Cottages & Alpine Snow Pines",
        "Các ngôi nhà gỗ khung đen ẩn mình thưa thoáng trên kệ đá bazan đen gồ ghề dọc triền núi cao cùng rặng thông tuyết Đông Bắc.",
        "Sparse half-timbered cottages nestled on rugged dark-basalt crag ledges along the upper mountain slopes with Northeast alpine snow pines.",
        5.4,
    ),
    (
        "summit_hill",
        "Đỉnh Núi Đá Phủ Tuyết Trắng & Sân Tròn Lan Can Đá (z = 29,5 m)",
        "Craggy Snow-Clad Summit Mountain & Circular Stone-Balustraded Plaza (z = 29.5 m)",
        "Khối núi đá gồ ghề phủ tuyết trắng vươn đỉnh cao phía Đông Bắc ôm trọn sân tròn lát đá cuội có lan can đá và đôi đèn chùm sắt rèn.",
        "Watertight craggy snow-blanketed alpine mountain with a tall Northeast snow peak cradling the circular stone-balustraded summit plaza.",
        7.2,
    ),
    (
        "clocktower",
        "Tháp Đồng Hồ Thiên Văn Gothic Eryndor & Đài Hỗn Thiên Nghi Vàng Đồng",
        "Gothic Eryndor Astronomical Clocktower & Gilded-Bronze Armillary Sphere",
        "Tháp Đồng Hồ Thiên Văn Eryndor đá bazan đen có mặt đồng hồ vàng đồng lớn hướng Đông Nam (vòng hoàng đạo đồng tâm tuyệt đối) và Đài Hỗn Thiên Nghi 5 vòng.",
        "Black-basalt Gothic Eryndor Astronomical Clocktower featuring a concentric gilded-brass Southeast dial and a five-ring armillary sphere.",
        9.0,
    ),
]

CLOSED_SOLIDS = (
    "ESR_plinth_solid",
    "ESR_plinth_snow",
    "ESR_outer_curtain_wall",
    "ESR_frozen_canal",
    "ESR_lower_terrace_wall",
    "ESR_mountain_trail",
    "ESR_summit_mountain",
    "ESR_summit_plaza",
)

SUPPORT_SURFACES = (
    "ESR_plinth_solid",
    "ESR_plinth_snow",
    "ESR_outer_curtain_wall",
    "ESR_lower_terrace_wall",
    "ESR_foothill_snow_meadows",
    "ESR_cliff_foundations",
    "ESR_mountain_trail",
    "ESR_summit_mountain",
    "ESR_summit_plaza",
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
        "balustrade_height_m": lay.BALUSTRADE_H,
        "walls_and_canal": dict(ctx.walls_qa),
        "houses": dict(ctx.houses_qa),
        "pines": dict(ctx.pines_qa),
        "traffic": dict(ctx.traffic_qa),
        "clocktower": dict(ctx.clocktower_qa),
    }

    seen_meshes = set()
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
            z_min_v = min((v.co.z for v in bm.verts), default=999.0)
            z_max_v = max((v.co.z for v in bm.verts), default=-999.0)
            rep["closed"][ob.name] = {
                "open_edges": sum(1 for e in bm.edges if len(e.link_faces) == 1),
                "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
                "edges": len(bm.edges),
                "z_min": round(float(z_min_v), 4),
                "z_max": round(float(z_max_v), 4),
            }

        if bm.verts:
            max_xy = max(max(abs(v.co.x), abs(v.co.y)) for v in bm.verts)
            if max_xy > lay.ENVELOPE_HALF_XY:
                rep["out_of_envelope"].append({"object": ob.name, "max_xy": round(max_xy, 3)})

        bm.free()

    # Kiểm 0 lơ lửng cho toàn bộ 28 căn nhà Tudor & 56 cây thông tuyết bằng raycast thẳng xuống tập bề mặt đỡ!
    sup_bvh = _bvh_from_objects(scene, lambda n: n in SUPPORT_SURFACES)
    floating_houses = []
    floating_pines = []
    if sup_bvh is not None:
        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            if ob.name.startswith(("ESR_tudor_house_", "ESR_guardhouse_")):
                orig = ob.location + Vector((0.0, 0.0, 0.35))
                hit = sup_bvh.ray_cast(orig, Vector((0.0, 0.0, -1.0)), 1.50)
                gap = (ob.location.z - hit[0].z) if hit[0] is not None else 9.9
                if abs(gap) > 0.45:
                    floating_houses.append({"name": ob.name, "gap_m": round(gap, 3)})
            elif ob.name.startswith("ESR_snow_pine_"):
                orig = ob.location + Vector((0.0, 0.0, 0.45))
                hit = sup_bvh.ray_cast(orig, Vector((0.0, 0.0, -1.0)), 2.20)
                gap = (ob.location.z - hit[0].z) if hit[0] is not None else 9.9
                if abs(gap) > 0.65:
                    floating_pines.append({"name": ob.name, "gap_m": round(gap, 3)})
    rep["houses"]["floating_houses"] = floating_houses
    rep["pines"]["floating_pines"] = floating_pines

    # Kiểm raycast ngang ở cao độ thắt lưng (z + 0.45 m) qua toàn bộ miệng cầu, cổng & lối lên sân đỉnh để cấm lan can chắn ngang!
    bal_bvh = _bvh_from_objects(
        scene,
        lambda n: n in ("ESR_outer_balustrade", "ESR_lower_quay_curb", "ESR_summit_balustrade"),
    )
    blocked_mouths = []
    if bal_bvh is not None:
        mouth_rays = [
            # (tên, r_start, r_end, deg, z_base) — đủ 4 trục Đông · Tây · Nam · Bắc + cổng Sân Đỉnh!
            ("bridge_south_outer", 29.5, 27.6, -45.0,  lay.Z_OUTER_WALK),
            ("bridge_south_inner", 25.2, 23.4, -45.0,  lay.Z_LOWER_QUAY),
            ("bridge_east_outer",  29.5, 27.6, +45.0,  lay.Z_OUTER_WALK),
            ("bridge_east_inner",  25.2, 23.4, +45.0,  lay.Z_LOWER_QUAY),
            ("bridge_north_outer", 29.5, 27.6, +135.0, lay.Z_OUTER_WALK),
            ("bridge_north_inner", 25.2, 23.4, +135.0, lay.Z_LOWER_QUAY),
            ("bridge_west_outer",  29.5, 27.6, -135.0, lay.Z_OUTER_WALK),
            ("bridge_west_inner",  25.2, 23.4, -135.0, lay.Z_LOWER_QUAY),
            ("summit_entry_se",    9.1,  7.0,  lay.SUMMIT_ENTRY_DEG, lay.Z_SUMMIT_PLAZA),
        ]
        for mname, r0_m, r1_m, mdeg, zb_m in mouth_rays:
            mth = math.radians(mdeg)
            p0 = Vector((r0_m * math.cos(mth), r0_m * math.sin(mth), zb_m + 0.42))
            p1 = Vector((r1_m * math.cos(mth), r1_m * math.sin(mth), zb_m + 0.42))
            dv = p1 - p0
            hit = bal_bvh.ray_cast(p0, dv.normalized(), dv.length)
            if hit[0] is not None:
                blocked_mouths.append(mname)
    rep["traffic"]["blocked_mouths"] = blocked_mouths

    # Kiểm 24 cặp BVHTree.overlap == 0 giữa các nhóm kiến trúc, cầu, băng, nhà, thông, núi & Tháp Đồng Hồ P0!
    is_plinth = lambda n: n == "ESR_plinth_solid"                                           # noqa: E731
    is_psnow = lambda n: n == "ESR_plinth_snow"                                             # noqa: E731
    is_owall = lambda n: n == "ESR_outer_curtain_wall"                                      # noqa: E731
    is_canal = lambda n: n == "ESR_frozen_canal"                                            # noqa: E731
    is_floes = lambda n: n == "ESR_ice_floes"                                               # noqa: E731
    is_bridges = lambda n: n.startswith("ESR_bridge_")                                      # noqa: E731
    is_lwall = lambda n: n == "ESR_lower_terrace_wall"                                      # noqa: E731
    is_crags = lambda n: n == "ESR_dark_rock_crags"                                         # noqa: E731
    is_houses = lambda n: n.startswith(("ESR_tudor_house_", "ESR_guardhouse_"))             # noqa: E731
    is_pines = lambda n: n.startswith("ESR_snow_pine_")                                     # noqa: E731
    is_lamps = lambda n: n.startswith("ESR_street_lamp_")                                   # noqa: E731
    is_ladders = lambda n: n.startswith("ESR_house_ladder_")                                # noqa: E731
    is_trail = lambda n: n == "ESR_mountain_trail"                                          # noqa: E731
    is_mtn = lambda n: n == "ESR_summit_mountain"                                           # noqa: E731
    is_splaza = lambda n: n == "ESR_summit_plaza"                                           # noqa: E731
    is_sbal = lambda n: n == "ESR_summit_balustrade"                                        # noqa: E731
    is_tower = lambda n: n.startswith("ER_")                                                # noqa: E731

    pairs = {
        "plinth_vs_plinth_snow": (is_plinth, is_psnow),
        "outer_wall_vs_plinth_snow": (is_owall, is_psnow),
        "canal_vs_outer_wall": (is_canal, is_owall),
        "canal_vs_lower_wall": (is_canal, is_lwall),
        "ice_floes_vs_bridges": (is_floes, is_bridges),
        "ice_floes_vs_outer_wall": (is_floes, is_owall),
        "ice_floes_vs_lower_wall": (is_floes, is_lwall),
        "bridges_vs_canal_ice": (is_bridges, is_canal),
        "bridges_vs_outer_wall": (is_bridges, is_owall),
        "bridges_vs_lower_wall": (is_bridges, is_lwall),
        "houses_vs_outer_wall": (is_houses, is_owall),
        "houses_vs_bridges": (is_houses, is_bridges),
        "houses_vs_canal": (is_houses, is_canal),
        "houses_vs_summit_mountain": (is_houses, is_mtn),
        "houses_vs_summit_plaza": (is_houses, is_splaza),
        "houses_vs_crags": (is_houses, is_crags),
        "pines_vs_bridges": (is_pines, is_bridges),
        "pines_vs_canal": (is_pines, is_canal),
        "pines_vs_houses": (is_pines, is_houses),
        "pines_vs_crags": (is_pines, is_crags),
        "lamps_vs_houses": (is_lamps, is_houses),
        "lamps_vs_pines": (is_lamps, is_pines),
        "ladders_vs_houses": (is_ladders, is_houses),
        "ladders_vs_mountain": (is_ladders, is_mtn),
        "ladders_vs_pines": (is_ladders, is_pines),
        "ladders_vs_lamps": (is_ladders, is_lamps),
        "mountain_trail_vs_houses": (is_trail, is_houses),
        "mountain_trail_vs_pines": (is_trail, is_pines),
        "mountain_trail_vs_crags": (is_trail, is_crags),
        "mountain_trail_vs_tower": (is_trail, is_tower),
        "tower_vs_summit_plaza": (is_tower, is_splaza),
        "tower_vs_summit_mountain": (is_tower, is_mtn),
        "tower_vs_summit_balustrade": (is_tower, is_sbal),
    }
    for k, (pa, pb) in pairs.items():
        ta, tb = _bvh_from_objects(scene, pa), _bvh_from_objects(scene, pb)
        cnt = len(ta.overlap(tb)) if (ta and tb) else -1
        rep["overlaps"][k] = cnt
        if cnt > 0:
            obs_a = [o for o in scene.objects if o.type == "MESH" and pa(o.name)]
            obs_b = [o for o in scene.objects if o.type == "MESH" and pb(o.name)]
            hit_names = []
            for oa in obs_a:
                ba = _bvh_from_objects(scene, lambda n, target=oa.name: n == target)
                for ob_item in obs_b:
                    bb = _bvh_from_objects(scene, lambda n, target=ob_item.name: n == target)
                    if ba and bb and ba.overlap(bb):
                        hit_names.append(f"{oa.name}<->{ob_item.name}")
            print(f"[OVERLAP_DETAIL] {k} ({cnt}): {hit_names[:12]}")

    # Kiểm toán học 100 điểm dọc tuyến đường xoắn ốc: CẤM TUYỆT ĐỐI khe hở giữa lòng đường và vách núi phía trong!
    mtn_bvh_q = _bvh_from_objects(scene, lambda n: n in ("ESR_summit_mountain", "ESR_summit_plaza"))
    trail_bvh_q = _bvh_from_objects(scene, lambda n: n == "ESR_mountain_trail")
    inner_gap_pts = []
    outer_under_gap_pts = []
    if mtn_bvh_q and trail_bvh_q:
        for ks in range(100):
            u_q = 0.02 + 0.96 * (ks / 99)
            ph_q, r_q, z_q = lay.trail_pose(u_q)
            th_q = math.radians(ph_q)
            ca_q, sa_q = math.cos(th_q), math.sin(th_q)
            # Tia ngang hướng vào tâm núi từ khoảng không trên mặt đường đi bộ (`r_q + 0.25m, z_q + 0.12m`) phải bắn trúng vách núi/tường sân đỉnh ngay trong <= 1.65m (trước khi hết bề rộng đường `r_in_t = r_q - 2.15m`)!
            p_ray = Vector(((r_q + 0.25) * ca_q, (r_q + 0.25) * sa_q, z_q + 0.12))
            d_in = Vector((-ca_q, -sa_q, 0.0))
            hm_in = mtn_bvh_q.ray_cast(p_ray, d_in, 2.25)
            if u_q < 0.94 and hm_in[0] is None:
                inner_gap_pts.append(round(u_q, 3))
            # Tại mép ngoài `r_q + 0.98m`: tia bắn thẳng từ dưới gầm đường phải nằm dưới bề mặt vai núi/sân nền -> 0 khe hở gầm ngoài!
            if not (lay.ang_diff_deg(ph_q, -135.0) < 9.5 and u_q < 0.25):
                zb_q = lay.trail_bedrock_bot_z(u_q)
                if zb_q > lay.Z_LOWER_QUAY + 0.05:
                    hm_out = mtn_bvh_q.ray_cast(Vector(((r_q + 0.98) * ca_q, (r_q + 0.98) * sa_q, z_q + 1.0)), Vector((0.0, 0.0, -1.0)), 6.0)
                    if hm_out[0] is None or hm_out[0].z < zb_q + 0.05:
                        outer_under_gap_pts.append(round(u_q, 3))
    rep["traffic"]["inner_cliff_gap_samples"] = inner_gap_pts
    rep["traffic"]["outer_under_gap_samples"] = outer_under_gap_pts

    # Đo khoảng rộng đi bộ tối thiểu còn lại trên đường xoắn ốc bên ngoài chân 5 thang leo (cấm thang chắn đường đi!)
    min_road_clear = 9.9
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name.startswith("ESR_house_ladder_"):
            vs_w = [ob.matrix_world @ v.co for v in ob.data.vertices]
            z_lo_l = min(v.z for v in vs_w)
            foot_vs = [v for v in vs_w if v.z <= z_lo_l + 0.40]
            r_max_f = max(math.hypot(v.x, v.y) for v in foot_vs)
            deg_f = math.degrees(math.atan2(sum(v.y for v in foot_vs) / len(foot_vs), sum(v.x for v in foot_vs) / len(foot_vs)))
            for kt_q in (-1, 0, 1):
                ph_f = deg_f + 360.0 * kt_q
                if lay.PHI_TRAIL_START <= ph_f <= lay.PHI_TRAIL_END:
                    u_f = (ph_f - lay.PHI_TRAIL_START) / (lay.PHI_TRAIL_END - lay.PHI_TRAIL_START)
                    _, rt_f, zt_f = lay.trail_pose(u_f)
                    if abs(zt_f - z_lo_l) <= 1.5:
                        r_rail_f = rt_f + 0.89
                        min_road_clear = min(min_road_clear, r_rail_f - r_max_f)
    rep["traffic"]["min_road_pass_width_m"] = round(float(min_road_clear), 3)

    return rep


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("ERYNDOR SPIRAL CITY PANORAMA — REAL REDO (E1-B)")
        ctx = rp.Ctx(scene, rp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        rp.build_plinth_and_snow(ctx, empties["base"])
        rp.build_outer_wall_canal_and_bridges(ctx, empties["tier1"])
        rp.build_spiral_city_tiers_and_portals(
            ctx, empties["base"], empties["tier1"], empties["tier2"], empties["tier3"]
        )
        rp.build_summit_mountain_plaza_and_clocktower(ctx, empties["summit_hill"], empties["clocktower"])
        rp.build_houses_pines_and_lamps(ctx, empties)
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
            f"[ERYNDOR_SPIRAL_CITY_REDO] objects={len(scene.objects)} "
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
            export_image_format="JPEG",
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
        print(f"=== [ERYNDOR_SPIRAL_CITY_REDO] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
