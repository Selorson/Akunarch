r"""
Akunarch E8-A — Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh (`singularity-grey-ash-buffer`):
BẢN THẬT (`70 × 70 m`, 2026-12-05).

Đối chiếu 1:1 với `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e8_post_apoc_america_khu9_real_hero.jpg` (1024 × 1024).
Giữ nguyên 100% `singularity_grey_ash_buffer_parts.py` cho Bản cơ khí;
Bản thật dùng `singularity_grey_ash_buffer_real_layout.py` & `singularity_grey_ash_buffer_real_parts.py`.

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_singularity_grey_ash_buffer.py -- --out <out.glb>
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
import singularity_grey_ash_buffer_real_layout as lay  # noqa: E402
import singularity_grey_ash_buffer_real_parts as rp  # noqa: E402

SLUG = "singularity-grey-ash-buffer"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_e8a_real_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED

# Bắt buộc đặt kit.MODELS_OUT_DIR trước init_blender_optix_scene() (KINH_NGHIEM §3)
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "geological_canyon",
        "Bệ Địa Chất Xám Tro 70×70 m & Hệ Hẻm Vực Đứt Gãy Chữ Y Chia Đôi Hoàn Toàn",
        "70×70 m Ash-Grey Stratified Block & Full-Severance Y-Rift Dry River Canyon",
        "Khối địa chất 70×70 m đúc đặc 2-manifold bị chia cắt hoàn toàn bởi Sông Khô Chính và Khe Vực Đứt Gãy Bắc (0 cầu đất nối tắt), đất nứt chân chim, mỏm đá 9 cạnh & hố pháo kích.",
        "Watertight 2-manifold 70×70 m ash-grey block completely severed edge-to-edge by a Y-shaped dry river canyon and north fault gorge, with mud cracks and shell craters.",
        0.0,
    ),
    (
        "bridge_urban_ruins",
        "Cầu Treo Đỏ Golden Gate, Cầu Giàn Thép Công Binh & Phế Tích Cao Ốc Bị Tàn Phá",
        "Red Golden-Gate Suspension Bridge, Bailey Truss Bridge & War-Shattered Skyscrapers",
        "Cầu treo thép đỏ 2 trụ chữ H vượt vuông góc sông khô vào Cổng Tây, cầu giàn thép công binh vượt khe vực Bắc, 2 cao ốc cháy nổ, nhà bê tông 7 tầng sập mái và bãi phế tích ngổn ngang.",
        "Twin-H-pylon red suspension bridge spanning the river chasm, military steel truss bridge over the north gorge, blast-scarred skyscrapers, bombed 7-story rebar frame and debris field.",
        2.6,
    ),
    (
        "viaduct_train",
        "Cầu Cạn Đường Sắt 5 Trụ Chữ H, Tàu Bọc Thép & Phòng Tuyến Hỏa Lực 2 Tầng Tường Chắn",
        "Five-Pier Railway Viaduct, Armored Train & Two-Tier Blast-Wall Defense Line",
        "Cầu cạn 5 trụ chữ H nâng đoàn tàu bọc thép 3 toa vào hầm trên; bên dưới là tường chắn lỗ châu mai tích hợp lô cốt 8 cạnh nhô trước tường và đài tháp bê tông nâng pháo ZU-23 vượt tường.",
        "Five-pier concrete viaduct carrying a 3-car armored war-train above a firing-slit blast wall with an integrated forward casemate pillbox and an elevated ZU-23 concrete flak tower.",
        5.2,
    ),
    (
        "khu9_bunker",
        "Thành Lũy Khu 9, Boong-ke Giáp Thép Đen, Khẩu Đội Tên Lửa Phòng Không SAM & Bãi Đáp H",
        "Khu 9 Bastions, Ribbed Armor Core, Layered SAM & Pantsir Air-Defense Network & H-Helipad",
        "Đại thành lũy bê tông xám chì kèm giàn giáo & cẩu công binh, boong-ke giáp thép đen, 2 bệ phóng tên lửa phòng không 4 ống nghiêng 40°, tổ hợp Pantsir 12 ống, ụ CIWS Phalanx và bãi đáp H.",
        "Gritty gunmetal bastions with wartime scaffolding and crane, ribbed dark-armor core, dual quad-canister SAM launchers, Pantsir gun-missile turret, CIWS Phalanx and H-helipad.",
        7.8,
    ),
    (
        "radar_turbines",
        "Tháp Chỉ Huy Rada Chảo Ø 14,0 m, Đài Rada Mảng Pha Phòng Không, 3 Giàn Ăng-ten & 2 Tua-bin Gió",
        "14.0 m Parabolic Radar Command Tower, Phased-Array SAM Radar, Lattice Masts & Wind Turbines",
        "Tháp chỉ huy rada bọc giáp nâng chảo parabol Ø 14,0 m, đài rada mảng pha điều khiển hỏa lực phòng không trên thượng đài Đông, 3 giàn ăng-ten viễn thông và 2 tua-bin điện gió.",
        "Dark armored radar tower carrying a 14.0 m parabolic dish, phased-array air-defense engagement radar, three lattice telecom masts and two battle-weathered wind turbines.",
        10.5,
    ),
]

CLOSED_SOLIDS = (
    "GAB_cutaway_geological_block",
    "GAB_skyscraper_spire",
    "GAB_skyscraper_artdeco",
    "GAB_armored_core",
    "GAB_radar_pedestal",
    "GAB_railway_viaduct_deck",
    "GAB_diesel_train",
    "GAB_turbine_tower_1",
    "GAB_turbine_tower_2",
)

SUPPORT_SURFACES = (
    "GAB_cutaway_geological_block",
    "GAB_flak_watchtower",
    "GAB_bunker_bastion_0",
    "GAB_bunker_bastion_1",
    "GAB_bunker_bastion_2",
    "GAB_bunker_bastion_6",
    "GAB_bunker_bastion_8",
    "GAB_bunker_bastion_9",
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
        "parapet_height_m": lay.PARAPET_H,
        "parts_norm": dict(ctx.parts_norm_qa),
        "fortress": dict(ctx.fortress_qa),
        "traffic": dict(ctx.traffic_qa),
        "train": dict(ctx.train_qa),
        "grounding": {},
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

    # Kiểm 0 lơ lửng cho nhà trạm gác, xe cơ giới, đống đổ nát & 2 tua-bin bằng raycast xuống mặt đỡ!
    sup_bvh = _bvh_from_objects(scene, lambda n: n in SUPPORT_SURFACES)
    floating_items = []
    if sup_bvh is not None:
        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            if ob.name.startswith((
                "GAB_shack_", "GAB_vehicle_", "GAB_rubble_pile_", "GAB_turbine_tower_",
                "GAB_pillbox_", "GAB_gun_turret_", "GAB_flak_watchtower",
                "GAB_sam_launcher_", "GAB_sam_radar_unit",
            )):
                # Tìm đáy thế giới của vật thể
                wv = [ob.matrix_world @ v.co for v in ob.data.vertices]
                z_bot = min(p.z for p in wv)
                cx_w = sum(p.x for p in wv) / len(wv)
                cy_w = sum(p.y for p in wv) / len(wv)
                hit = sup_bvh.ray_cast(Vector((cx_w, cy_w, z_bot + 0.60)), Vector((0.0, 0.0, -1.0)), 2.20)
                gap = (z_bot - hit[0].z) if hit[0] is not None else 9.9
                if gap > 0.45 or gap < -0.55:
                    floating_items.append({"name": ob.name, "gap_m": round(gap, 3)})
    rep["grounding"]["floating_items"] = floating_items

    # Kiểm raycast ngang qua miệng cầu treo, cổng trái, chân dốc boong-ke & cổng tường chắn dưới
    obs_bvh = _bvh_from_objects(
        scene,
        lambda n: n.startswith("GAB_bunker_bastion_") or n == "GAB_blast_wall",
    )
    blocked_mouths = []
    if obs_bvh is not None:
        mouth_rays = [
            ("west_gate_passage", Vector((-4.2, -1.4, 22.65)), Vector((-4.2, 3.2, 22.65))),
            ("lower_blast_wall_gate", Vector((21.4, -8.2, 8.65)), Vector((21.4, -4.8, 8.65))),
            ("upper_rail_tunnel_approach", Vector((15.6, 8.8, 16.5)), Vector((15.6, 10.8, 16.5))),
        ]
        for mname, p0, p1 in mouth_rays:
            dv = p1 - p0
            hit = obs_bvh.ray_cast(p0, dv.normalized(), dv.length)
            if hit[0] is not None:
                blocked_mouths.append(mname)
    rep["traffic"]["blocked_mouths"] = blocked_mouths

    # Kiểm toán học đường ngắm bắn & góc phóng tên lửa 3D (`blocked_firing_arcs == []` — 0 lô cốt/ụ súng bị tường hay nhà che mắt!)
    los_bvh = _bvh_from_objects(
        scene,
        lambda n: (
            n in ("GAB_cutaway_geological_block", "GAB_blast_wall", "GAB_flak_watchtower", "GAB_railway_viaduct_deck", "GAB_armored_core", "GAB_west_fortress_gate")
            or n.startswith(("GAB_shack_", "GAB_bunker_bastion_", "GAB_rail_pier_"))
        ),
    )
    blocked_arcs = []
    if los_bvh is not None:
        arc_checks: list[tuple[str, Vector, Vector, float]] = []
        # 1. 3 Lô cốt 8 cạnh: tia bắn ngang từ đầu nòng đại liên ra 15 m phía trước
        for idx_p, (px_b, py_b, _pz, pr_b, ph_b, aim_deg, _cup) in enumerate(lay.PILLBOX_SPECS):
            zb_p = lay.terrain_height_at(px_b, py_b) + 0.015
            ay_r = math.radians(aim_deg)
            f_p = Vector((math.cos(ay_r), math.sin(ay_r), 0.0))
            muz_p = Vector((px_b, py_b, zb_p + ph_b * 0.56)) + f_p * (pr_b * 0.88 + 1.25)
            arc_checks.append((f"pillbox_{idx_p}_sightline", muz_p, (f_p + Vector((0.0, 0.0, 0.03))).normalized(), 15.0))

        # 2. Ụ ZU-23-2 trên đài cao điểm sau tường chắn: kiểm CẢ tia chúc xuống bắn vượt tường chắn LẪN tia ngóc bắn phòng không!
        gx0, gy0, gz0, _gk0, ga0 = lay.GUN_TURRET_SPECS[0]
        fg0 = Vector((math.cos(math.radians(ga0)), math.sin(math.radians(ga0)), 0.0))
        ug = Vector((0.0, 0.0, 1.0))
        el0 = (fg0 + ug * 0.32).normalized()
        muz_zu_aa = Vector((gx0, gy0, gz0 + 1.24)) + el0 * 2.55
        muz_zu_low = Vector((gx0, gy0, gz0 + 1.24)) + fg0 * 1.95
        arc_checks.append(("zu23_over_blast_wall_low_fire", muz_zu_low, (fg0 - ug * 0.08).normalized(), 18.0))
        arc_checks.append(("zu23_skyward_aa_fire", muz_zu_aa, el0, 24.0))

        # 3. CIWS Phalanx (+32°), Tháp đại liên Bắc & Pháo 105mm trung tâm
        for idx_g in (1, 2, 3):
            gxt, gyt, gzt, gkind, gaim = lay.GUN_TURRET_SPECS[idx_g]
            fgt = Vector((math.cos(math.radians(gaim)), math.sin(math.radians(gaim)), 0.0))
            if gkind == "ciws_gatling":
                d_gt = (fgt + ug * 0.62).normalized()
                m_gt = Vector((gxt, gyt, gzt + 1.50)) + fgt * 0.46 + d_gt * 1.85
                arc_checks.append(("ciws_phalanx_sky_arc", m_gt, d_gt, 26.0))
            elif gkind == "twin_mg_cupola":
                m_gt = Vector((gxt, gyt, gzt + 0.96)) + fgt * 2.25
                arc_checks.append(("twin_mg_north_bridge_arc", m_gt, fgt, 14.0))
            else:
                d_gt = (fgt + ug * 0.06).normalized()
                m_gt = Vector((gxt, gyt, gzt + 1.12)) + fgt * 0.92 + d_gt * 3.55
                arc_checks.append(("cannon_105mm_arc", m_gt, d_gt, 20.0))

        # 4. Tổ hợp Pantsir-S1 trên sàn Hầm Trên (+36°) & 2 Khẩu đội SAM tầm cao (+40°/+42°)
        tyaw_a = math.radians(-38.0)
        fwd_aa = Vector((math.sin(tyaw_a), -math.cos(tyaw_a), 0.0))
        el_aa = (fwd_aa + ug * 0.72).normalized()
        m_aa = Vector((18.8, 15.45, lay.Z_FORTRESS_RIGHT_DECK + 0.05 + 1.48)) + fwd_aa * 0.72 + el_aa * 3.50
        arc_checks.append(("pantsir_aa_sky_arc", m_aa, el_aa, 28.0))

        for idx_sm, (smx, smy, _smz, sm_yaw, sm_el) in enumerate(lay.SAM_LAUNCHER_SPECS):
            zb_sm = lay.terrain_height_at(smx, smy) + 0.015
            yr_s, el_s = math.radians(sm_yaw), math.radians(sm_el)
            f_s = Vector((math.cos(yr_s), math.sin(yr_s), 0.0))
            d_s = (f_s * math.cos(el_s) + ug * math.sin(el_s)).normalized()
            m_s = Vector((smx, smy, zb_sm + 2.25)) + d_s * 3.95
            arc_checks.append((f"sam_launcher_{idx_sm}_launch_cone", m_s, d_s, 30.0))

        for aname, orig_a, dir_a, dist_a in arc_checks:
            hit_a = los_bvh.ray_cast(orig_a, dir_a, dist_a)
            if hit_a[0] is not None:
                blocked_arcs.append({"arc": aname, "hit_dist_m": round((hit_a[0] - orig_a).length, 2), "hit_pt": [round(c, 2) for c in hit_a[0]]})
    rep["fortress"]["blocked_firing_arcs"] = blocked_arcs
    rep["fortress"]["air_defense_units"] = 5  # 2 SAM Launchers + 1 SAM Phased-Array Radar + 1 Pantsir Hybrid + 1 CIWS Phalanx (+ ZU-23 Flak Tower)

    # Đo kiểm toán học hẻm vực chữ Y chia cắt 100% từ mép sang mép (0 cầu đất nối tắt!)
    main_zs = []
    for k_s in range(len(lay.MAIN_RIVER_PTS) - 1):
        p_a, p_b = lay.MAIN_RIVER_PTS[k_s], lay.MAIN_RIVER_PTS[k_s + 1]
        for u_s in (0.15, 0.50, 0.85):
            xx_s = float(min(34.8, max(-34.8, p_a[0] + (p_b[0] - p_a[0]) * u_s)))
            yy_s = float(min(34.8, max(-34.8, p_a[1] + (p_b[1] - p_a[1]) * u_s)))
            # Tránh đúng tâm chân Trụ 1 cầu treo
            p1_c = lay.bridge_point(lay.BRIDGE_T1)
            if math.hypot(xx_s - p1_c[0], yy_s - p1_c[1]) > 3.2:
                main_zs.append(lay.terrain_height_at(xx_s, yy_s))
    rift_zs = []
    for k_s in range(len(lay.NORTH_RIFT_PTS) - 1):
        p_a, p_b = lay.NORTH_RIFT_PTS[k_s], lay.NORTH_RIFT_PTS[k_s + 1]
        for u_s in (0.15, 0.50, 0.85):
            xx_s = float(min(34.8, max(-34.8, p_a[0] + (p_b[0] - p_a[0]) * u_s)))
            yy_s = float(min(34.8, max(-34.8, p_a[1] + (p_b[1] - p_a[1]) * u_s)))
            rift_zs.append(lay.terrain_height_at(xx_s, yy_s))
    rep["geology"] = {
        "main_river_max_floor_z": round(max(main_zs), 3),
        "north_rift_max_floor_z": round(max(rift_zs), 3),
        "sw_island_pad_z": round(lay.terrain_height_at(*lay.REBAR_FRAME_XY), 3),
        "nw_island_pad_z": round(lay.terrain_height_at(*lay.SKYSCRAPER_SPIRE_XY), 3),
        "khu9_courtyard_z": round(lay.terrain_height_at(0.0, 12.0), 3),
    }

    # Kiểm 30 cặp BVHTree.overlap == 0 giữa các nhóm kiến trúc, cầu, tàu, hầm, công trường, ụ pháo, rada & tua-bin!
    is_geo = lambda n: n == "GAB_cutaway_geological_block"                                # noqa: E731
    is_riv = lambda n: n in ("GAB_dry_riverbed", "GAB_cliff_outcrops")                    # noqa: E731
    is_spire = lambda n: n == "GAB_skyscraper_spire"                                      # noqa: E731
    is_artdeco = lambda n: n == "GAB_skyscraper_artdeco"                                  # noqa: E731
    is_rebar = lambda n: n in ("GAB_rebar_frame_left", "GAB_ruined_steel_midrise")        # noqa: E731
    is_rubble = lambda n: n.startswith("GAB_rubble_pile_")                                # noqa: E731
    is_bridge = lambda n: n.startswith("GAB_bridge_")                                     # noqa: E731
    is_ntruss = lambda n: n == "GAB_north_rift_truss_bridge"                              # noqa: E731
    is_viaduct = lambda n: n == "GAB_railway_viaduct_deck"                                # noqa: E731
    is_piers = lambda n: n.startswith("GAB_rail_pier_")                                   # noqa: E731
    is_train = lambda n: n == "GAB_diesel_train"                                          # noqa: E731
    is_portals = lambda n: "portal" in n or n == "GAB_tunnel_sign_blank"                  # noqa: E731
    is_bastions = lambda n: n.startswith("GAB_bunker_bastion_")                           # noqa: E731
    is_rig = lambda n: n == "GAB_fortress_construction_rig"                               # noqa: E731
    is_aatur = lambda n: n == "GAB_fortress_aa_turret" or n.startswith("GAB_gun_turret_")  # noqa: E731
    is_pillbox = lambda n: n.startswith("GAB_pillbox_")                                   # noqa: E731
    is_flaktwr = lambda n: n == "GAB_flak_watchtower"                                     # noqa: E731
    is_sam = lambda n: n.startswith("GAB_sam_launcher_") or n == "GAB_sam_radar_unit"     # noqa: E731
    is_crates = lambda n: n.startswith("GAB_crate_cluster_")                              # noqa: E731
    is_core = lambda n: n == "GAB_armored_core"                                           # noqa: E731
    is_ramp = lambda n: n == "GAB_core_front_ramp"                                        # noqa: E731
    is_dome = lambda n: n in ("GAB_observatory_dome", "GAB_observatory_drum_frame")       # noqa: E731
    is_heli = lambda n: n == "GAB_helipad_deck"                                           # noqa: E731
    is_radar_ped = lambda n: n == "GAB_radar_pedestal"                                    # noqa: E731
    is_radar_dish = lambda n: n in ("GAB_radar_dish", "GAB_radar_feed_horn")              # noqa: E731
    is_masts = lambda n: n.startswith("GAB_antenna_mast_")                                # noqa: E731
    is_turbines = lambda n: n.startswith("GAB_turbine_tower_")                            # noqa: E731
    is_shacks = lambda n: n.startswith("GAB_shack_")                                      # noqa: E731
    is_vehicles = lambda n: n.startswith("GAB_vehicle_")                                  # noqa: E731
    is_blast = lambda n: n == "GAB_blast_wall"                                            # noqa: E731

    pairs = {
        "geo_vs_skyscrapers": (is_geo, lambda n: is_spire(n) or is_artdeco(n)),
        "geo_vs_viaduct_deck": (is_geo, is_viaduct),
        "geo_vs_rail_piers": (is_geo, is_piers),
        "geo_vs_shacks": (is_geo, is_shacks),
        "geo_vs_turbines": (is_geo, is_turbines),
        "spire_vs_artdeco": (is_spire, is_artdeco),
        "skyscrapers_vs_bridge": (lambda n: is_spire(n) or is_artdeco(n), is_bridge),
        "skyscrapers_vs_rubble": (lambda n: is_spire(n) or is_artdeco(n), is_rubble),
        "north_truss_vs_skyscrapers": (is_ntruss, lambda n: is_spire(n) or is_artdeco(n) or is_rebar(n)),
        "north_truss_vs_bastions": (is_ntruss, is_bastions),
        "rebar_vs_bridge": (is_rebar, is_bridge),
        "bridge_vs_viaduct": (is_bridge, is_viaduct),
        "bridge_vs_river_boulders": (is_bridge, is_riv),
        "viaduct_deck_vs_piers": (is_viaduct, is_piers),
        "train_vs_viaduct_deck": (is_train, is_viaduct),
        "train_vs_portals": (is_train, is_portals),
        "viaduct_vs_shacks": (is_viaduct, is_shacks),
        "blast_wall_vs_viaduct": (is_blast, lambda n: is_viaduct(n) or is_piers(n)),
        "blast_wall_vs_shacks": (is_blast, is_shacks),
        "blast_wall_vs_vehicles": (is_blast, is_vehicles),
        "bastions_vs_portals": (is_bastions, is_portals),
        "bastions_vs_armored_core": (is_bastions, is_core),
        "construction_rig_vs_bastions": (is_rig, is_bastions),
        "construction_rig_vs_core": (is_rig, is_core),
        "aa_turret_vs_shacks": (is_aatur, is_shacks),
        "turrets_vs_bastions": (is_aatur, is_bastions),
        "turrets_vs_flak_tower": (is_aatur, is_flaktwr),
        "flak_tower_vs_blast_and_shacks": (is_flaktwr, lambda n: is_blast(n) or is_shacks(n) or is_vehicles(n)),
        "sam_vs_bastions_and_core": (is_sam, lambda n: is_bastions(n) or is_core(n) or is_dome(n) or is_heli(n) or is_turbines(n) or is_shacks(n) or is_crates(n) or is_aatur(n)),
        "helipad_vs_shacks": (is_heli, is_shacks),
        "pillboxes_vs_bastions": (is_pillbox, lambda n: is_bastions(n) or n == "GAB_west_fortress_gate"),
        "pillboxes_vs_blast_wall": (is_pillbox, lambda n: is_blast(n) or is_viaduct(n) or is_piers(n)),
        "pillboxes_vs_shacks": (is_pillbox, is_shacks),
        "vehicles_vs_props": (is_vehicles, lambda n: is_shacks(n) or is_crates(n) or is_pillbox(n) or is_aatur(n) or is_rig(n)),
        "armored_core_vs_ramp": (is_core, is_ramp),
        "armored_core_vs_dome": (is_core, is_dome),
        "armored_core_vs_helipad": (is_core, is_heli),
        "armored_core_vs_radar_pedestal": (is_core, is_radar_ped),
        "radar_dish_vs_pedestal": (is_radar_dish, is_radar_ped),
        "radar_dish_vs_masts": (is_radar_dish, is_masts),
        "turbines_vs_helipad": (is_turbines, is_heli),
        "turbines_vs_bastions": (is_turbines, is_bastions),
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

    return rep


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("POST-APOCALYPTIC URBAN RUINS & KHU 9 SCIENCE FORTRESS — REAL REDO (E8-A)")
        mats, has_h = rp.build_materials()
        ctx = rp.Ctx(scene, mats)
        ctx.fortress_qa["helipad_has_h_mark"] = has_h
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        rp.build_geological_canyon_and_roads(ctx, empties["geological_canyon"])
        rp._build_skyscraper_spire(ctx, empties["bridge_urban_ruins"])
        rp._build_skyscraper_artdeco(ctx, empties["bridge_urban_ruins"])
        rp._build_secondary_urban_ruins_and_rubble(ctx, empties["bridge_urban_ruins"])
        rp.build_suspension_bridge(ctx, empties["bridge_urban_ruins"])
        rp.build_viaduct_train_tunnels_and_yard(ctx, empties["viaduct_train"], empties["khu9_bunker"])
        rp.build_khu9_fortress_radar_and_turbines(ctx, empties["khu9_bunker"], empties["radar_turbines"])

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
            f"[E8A_GREY_ASH_REDO] objects={len(scene.objects)} "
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
        print(f"=== [E8A_GREY_ASH_REDO] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
