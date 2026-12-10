r"""
Akunarch A5 — Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi (`sky-sanctum-spire`): BẢN THẬT (2026-12-05).
Đối chiếu 1:1 với `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a5_sky_archipelago_real_hero.jpg` (1376 × 768).

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_sky_sanctum_spire.py -- <out.glb>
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
import sky_sanctum_spire_real_layout as lay  # noqa: E402
import sky_sanctum_spire_real_parts as rp  # noqa: E402

SLUG = "sky-sanctum-spire"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_sss_real_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED

# Bắt buộc đặt kit.MODELS_OUT_DIR trước init_blender_optix_scene() (KINH_NGHIEM §3)
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "main_island",
        "Đảo Chính Chóp Ngược Phân Tầng, Mây Mờ & Sân 4 Trụ Tháp Bút",
        "Stratified Inverted Main Island, Feathered Clouds & Four-Obelisk Plaza",
        "Đảo chính chóp ngược 2-manifold phân tầng địa chất nâu đỏ – rêu xói mòn 360°, mặt đá lát xen cỏ rêu, 4 Trụ Tháp Bút chạm nổi và mây trắng biên mờ.",
        "Watertight 360° stratified reddish-brown and mossy main floating island, flagstone-moss plaza, four carved obelisks and feathered translucent clouds.",
        0.0,
    ),
    (
        "satellites",
        "Ba Đảo Bay Vệ Tinh, Mỏm Đá Rêu & Cổ Thụ Bonsai Trắng Ngà",
        "Three Satellite Floating Islands, Mossy Peaks & Wind-Swept Ivory Bonsais",
        "Ba đảo vệ tinh (Tây Bắc, Đông Bắc, Đông Nam) 2-manifold lệch cao độ, mỗi đảo nâng mỏm đá rêu tựa lưng và cổ thụ bonsai tán trắng ngà uốn gió.",
        "Three staggered 2-manifold satellite islands (NW, NE, SE), each crowned with a mossy backing peak and a wind-swept ivory bonsai tree.",
        2.0,
    ),
    (
        "bridges",
        "Ba Cầu Vòm Đá Xích Treo Catenary & Cầu Cảng 3 Nhịp Vòm Tây Nam",
        "Three Chain-Hung Stepped Arch Bridges & Three-Arch Southwest Viaduct Pier",
        "Ba cầu vòm đá bậc thang treo xích sắt võng catenary sang 3 đảo con, cùng thang lớn hạ xuống Cầu Cảng Vòm Đá 3 Nhịp hướng Tây Nam.",
        "Three stepped stone arch bridges with 3D catenary iron chains, plus grand stairs descending to the 3-arch Southwest viaduct pier.",
        3.6,
    ),
    (
        "airship",
        "Phi Thuyền Buồm Cánh Gỗ Neo Bến Tây Nam",
        "Moored Winged Wooden Airship",
        "Phi thuyền gỗ hai cột buồm tam giác mang đôi cánh màng có gân gỗ neo đậu thoáng sát Cầu Cảng Tây Nam.",
        "Two-masted wooden caravel airship with ribbed membrane wings moored cleanly alongside the Southwest sky pier.",
        5.0,
    ),
    (
        "tower",
        "Tháp Bát Giác Đá Trắng 2 Tầng, Cổng Gỗ Đôi & 15 Cửa Sổ Gothic",
        "Two-Tier White Marble Octagonal Tower, Double Portal & 15 Gothic Lancets",
        "Tháp bát giác 2 tầng đá trắng 16 cột góc soi rãnh viền đồng vàng cổ điển, cửa vòm đôi gỗ hướng Tây Nam và 15 cửa sổ vòm nhọn hoa văn Quatrefoil.",
        "Two-tier white marble octagonal tower with 16 fluted columns, gilded bronze cornices, SW wooden double portal and 15 Gothic tracery windows.",
        6.6,
    ),
    (
        "armillary",
        "Đài Hỗn Thiên Nghi Đồng Vàng & Tinh Thể Sao Đa Diện 7 Sắc Cầu Vồng",
        "Gilded-Bronze Armillary Sphere & Prismatic Rainbow Star Crystal",
        "Đài Hỗn Thiên Nghi gồm vành chân trời kép khắc độ, 5 vòng khuyên đồng-vàng lồng chéo, kim trục thiên văn xuyên chéo và Tinh Thể Sao Đa Diện 7 sắc cầu vồng.",
        "Double-rimmed celestial horizon ring, five crossed bronze-gold bands, diagonal polar arrow and central 7-color prismatic polyhedral star crystal.",
        8.4,
    ),
]

CLOSED_SOLIDS = (
    "A5R_island_main",
    "A5R_island_nw",
    "A5R_island_ne",
    "A5R_island_se",
    "A5R_tower_dais",
    "A5R_tower_core",
    "A5R_pier_viaduct_sw",
    "A5R_rainbow_star_crystal",
)

SAT_SUPPORT_NAMES = (
    "A5R_island_nw",
    "A5R_island_ne",
    "A5R_island_se",
    "A5R_sat_peak_nw",
    "A5R_sat_peak_ne",
    "A5R_sat_peak_se",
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
        "floating_rocks": [],
        "overlaps": {},
        "balustrade_height_m": lay.BALUSTRADE_H,
        "islands": dict(ctx.islands_qa),
        "clouds": dict(ctx.clouds_qa),
        "tower": dict(ctx.tower_qa),
        "obelisks": dict(ctx.obelisks_qa),
        "armillary": dict(ctx.armillary_qa),
        "bridges_and_pier": dict(ctx.bridges_qa),
        "bonsais": dict(ctx.bonsais_qa),
        "airship": dict(ctx.airship_qa),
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
            z_min_val = min((v.co.z for v in bm.verts), default=999.0)
            z_max_val = max((v.co.z for v in bm.verts), default=-999.0)
            rep["closed"][ob.name] = {
                "open_edges": sum(1 for e in bm.edges if len(e.link_faces) == 1),
                "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
                "edges": len(bm.edges),
                "z_min": round(float(z_min_val), 4),
                "z_max": round(float(z_max_val), 4),
            }

        if bm.verts and ob.name != "A5R_clouds_soft":
            max_r = max(math.hypot(v.co.x, v.co.y) for v in bm.verts)
            tol = 3.20 if ob.name.startswith("A5R_bonsai_") else 0.50
            if max_r > lay.ENVELOPE_MAX_R + tol:
                rep["out_of_envelope"].append({"object": ob.name, "max_r": round(max_r, 3)})

        bm.free()

    # Kiểm định tuyệt đối KHÔNG có tảng đá ghềnh nào trôi lơ lửng xa đảo (như lỗi đá nâu trôi ở bản p_all cũ!)
    island_centers = [(0.0, 0.0, lay.R_MAIN_CLIFF_TOP + 2.2)] + [
        (sat.center_xy[0], sat.center_xy[1], sat.r_deck + 2.2) for sat in lay.SATELLITES.values()
    ]
    for crag_nm in ("A5R_island_main_crags", "A5R_sat_crags"):
        cob = scene.objects.get(crag_nm)
        if cob is None:
            continue
        bm_c = bmesh.new()
        bm_c.from_mesh(cob.data)
        bm_c.transform(cob.matrix_world)
        bm_c.verts.ensure_lookup_table()
        seen_v = set()
        for v in bm_c.verts:
            if v.index in seen_v:
                continue
            st = [v]
            seen_v.add(v.index)
            comp = []
            while st:
                a = st.pop()
                comp.append(a.co)
                for e in a.link_edges:
                    b = e.other_vert(a)
                    if b.index not in seen_v:
                        seen_v.add(b.index)
                        st.append(b)
            cx_i = sum(p.x for p in comp) / len(comp)
            cy_i = sum(p.y for p in comp) / len(comp)
            if not any(math.hypot(cx_i - icx, cy_i - icy) <= r_lim for icx, icy, r_lim in island_centers):
                rep["floating_rocks"].append({"mesh": crag_nm, "xy": [round(cx_i, 2), round(cy_i, 2)]})
        bm_c.free()

    # Kiểm định 28 cặp BVHTree.overlap == 0 giữa các nhóm kiến trúc, đảo bay, cầu, thang, cầu cảng, bonsai & phi thuyền!
    is_main_isl = lambda n: n == "A5R_island_main"                                           # noqa: E731
    is_main_crag = lambda n: n == "A5R_island_main_crags"                                    # noqa: E731
    is_sat_isl = lambda n: n in ("A5R_island_nw", "A5R_island_ne", "A5R_island_se")          # noqa: E731
    is_sat_crag = lambda n: n == "A5R_sat_crags"                                             # noqa: E731
    is_sat_peak = lambda n: n.startswith("A5R_sat_peak_")                                    # noqa: E731
    is_flags = lambda n: n == "A5R_plaza_flagstones"                                         # noqa: E731
    is_parapet = lambda n: n == "A5R_plaza_parapet"                                          # noqa: E731
    is_dais = lambda n: n == "A5R_tower_dais"                                                # noqa: E731
    is_twr_core = lambda n: n == "A5R_tower_core"                                            # noqa: E731
    is_obelisk = lambda n: n.startswith("A5R_obelisk_")                                      # noqa: E731
    is_bridge = lambda n: n.startswith("A5R_bridge_")                                        # noqa: E731
    is_chains = lambda n: n.startswith("A5R_chains_")                                        # noqa: E731
    is_sw_stair = lambda n: n == "A5R_stair_sw"                                              # noqa: E731
    is_sw_pier = lambda n: n == "A5R_pier_viaduct_sw"                                        # noqa: E731
    is_airship = lambda n: n == "A5R_winged_airship"                                         # noqa: E731
    is_bonsai = lambda n: n.startswith("A5R_bonsai_")                                        # noqa: E731
    is_arm_cradle = lambda n: n == "A5R_armillary_cradle"                                    # noqa: E731
    is_arm_hor = lambda n: n == "A5R_armillary_horizon"                                      # noqa: E731
    is_arm_rings = lambda n: n == "A5R_armillary_rings"                                      # noqa: E731
    is_arm_arrow = lambda n: n == "A5R_armillary_polar_arrow"                                # noqa: E731
    is_crystal = lambda n: n == "A5R_rainbow_star_crystal"                                   # noqa: E731

    pairs = {
        "dais_vs_main_island": (is_dais, is_main_isl),
        "tower_vs_dais": (is_twr_core, is_dais),
        "tower_vs_main_island": (is_twr_core, is_main_isl),
        "flagstones_vs_main_island": (is_flags, is_main_isl),
        "flagstones_vs_sat_islands": (is_flags, is_sat_isl),
        "parapet_vs_main_island": (is_parapet, is_main_isl),
        "obelisks_vs_main_island": (is_obelisk, is_main_isl),
        "obelisks_vs_dais": (is_obelisk, is_dais),
        "obelisks_vs_parapet": (is_obelisk, is_parapet),
        "bridges_vs_main_island": (is_bridge, is_main_isl),
        "bridges_vs_main_crags": (is_bridge, is_main_crag),
        "bridges_vs_sat_islands": (is_bridge, is_sat_isl),
        "bridges_vs_sat_crags": (is_bridge, is_sat_crag),
        "bridges_vs_parapet": (is_bridge, is_parapet),
        "chains_vs_main_island": (is_chains, is_main_isl),
        "chains_vs_sat_islands": (is_chains, is_sat_isl),
        "sw_stair_vs_main_island": (is_sw_stair, is_main_isl),
        "sw_stair_vs_main_crags": (is_sw_stair, is_main_crag),
        "sw_stair_vs_pier": (is_sw_stair, is_sw_pier),
        "sw_pier_vs_main_island": (is_sw_pier, is_main_isl),
        "sw_pier_vs_main_crags": (is_sw_pier, is_main_crag),
        "airship_vs_pier": (is_airship, is_sw_pier),
        "airship_vs_stair": (is_airship, is_sw_stair),
        "airship_vs_main_island": (is_airship, is_main_isl),
        "airship_vs_main_crags": (is_airship, is_main_crag),
        "bonsais_vs_bridges": (is_bonsai, is_bridge),
        "arm_cradle_vs_tower": (is_arm_cradle, is_twr_core),
        "crystal_vs_arm_rings": (is_crystal, is_arm_rings),
        "crystal_vs_arm_horizon": (is_crystal, is_arm_hor),
        "crystal_vs_polar_arrow": (is_crystal, is_arm_arrow),
    }
    for k, (pa, pb) in pairs.items():
        ta, tb = _bvh_from_objects(scene, pa), _bvh_from_objects(scene, pb)
        rep["overlaps"][k] = len(ta.overlap(tb)) if (ta and tb) else -1

    # Kiểm raycast ngang ở cao độ thắt lưng (z = +0.50 m) từ vành thềm tròn ra cả 4 miệng cầu/thang để cấm tường lan can chắn lối đi!
    para_bvh = _bvh_from_objects(scene, is_parapet)
    blocked_mouths = []
    if para_bvh is not None:
        for m_name, m_deg in (("nw", +135.0), ("ne", +45.0), ("se", -45.0), ("sw", -135.0)):
            mr = math.radians(m_deg)
            ux, uy = math.cos(mr), math.sin(mr)
            orig = Vector((7.5 * ux, 7.5 * uy, lay.Z_PLAZA + 0.50))
            hit = para_bvh.ray_cast(orig, Vector((ux, uy, 0.0)), 6.0)
            if hit[0] is not None:
                blocked_mouths.append(m_name)
    rep["bridges_and_pier"]["blocked_mouths"] = blocked_mouths

    # Đo khoảng hở thực tế 3D từ Phi Thuyền tới Cầu Cảng, Thang Lớn & Vách Đảo Chính
    air_ob = scene.objects.get("A5R_winged_airship")
    pier_ob = scene.objects.get("A5R_pier_viaduct_sw")
    isl_ob = scene.objects.get("A5R_island_main")
    if air_ob and pier_ob and isl_ob:
        a_pts = [air_ob.matrix_world @ v.co for v in list(air_ob.data.vertices)[::8]]
        p_pts = [pier_ob.matrix_world @ v.co for v in list(pier_ob.data.vertices)[::2]]
        i_pts = [isl_ob.matrix_world @ v.co for v in list(isl_ob.data.vertices)[::6]]
        min_dp = min((ap - pp).length for ap in a_pts for pp in p_pts)
        min_di = min((ap - ip).length for ap in a_pts for ip in i_pts)
        rep["airship"]["min_clearance_m"] = round(float(min(min_dp, min_di)), 3)

    return rep


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("SKY ARCHIPELAGO & ARMILLARY STORM SPIRE — REAL REDO (A5)")
        ctx = rp.Ctx(scene, rp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        rp.build_islands_plaza_obelisks_and_clouds(ctx, empties["main_island"], empties["satellites"])
        bpy.context.view_layer.update()
        sat_bvh = _bvh_from_objects(scene, lambda n: n in SAT_SUPPORT_NAMES)
        rp.build_ivory_bonsais(ctx, empties["satellites"], sat_bvh)
        rp.build_octagonal_tower(ctx, empties["tower"])
        rp.build_armillary_and_rainbow_crystal(ctx, empties["armillary"])
        rp.build_bridges_pier_and_airship(ctx, empties["bridges"], empties["airship"])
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
            f"[SKY_SANCTUM_SPIRE_REDO] objects={len(scene.objects)} "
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
        print(f"=== [SKY_SANCTUM_SPIRE_REDO] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
