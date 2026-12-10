r"""
Akunarch A3 — Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda (`behadona-nilanda`): BẢN THẬT (2026-12-04).
Khớp góc hero `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a3_behadona_nilanda_real_hero.jpg` (1024 × 1024).

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_behadona_nilanda.py -- <out.glb>
Xuất kèm `<stem>.parts.json` và `<stem>.qa.json` (bản JPEG Draco, tuyệt đối không chạy KTX2).
"""

from __future__ import annotations

import json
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
import behadona_nilanda_real_layout as lay  # noqa: E402
import behadona_nilanda_real_parts as rp  # noqa: E402

SLUG = "behadona-nilanda"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(OUT_GLB.parent)))
    kit.BAKED_DIR = _OWN_TMP_BAKED
kit.MODELS_OUT_DIR = OUT_GLB.parent  # Bắt buộc L9 trước init_blender_optix_scene()

PARTS = [
    ("base", "Sa Bàn Ghềnh Đá Xói Mòn 360° & Tuyến Đường Đá Cổ Vòng Quanh Tháp", "Solid 360° Eroded Gorge Diorama & Looping Flagstone Promenade",
     "Khay sa bàn 45×45 m đúc đặc kín 360°, hai bên bờ sông xói mòn ghềnh đá rêu tự nhiên và đường lát phiến đá cổ uốn vòng quanh tòa tháp.",
     "Closed 45×45 m 360° diorama with naturally eroded mossy riverbanks on both shores and a curving flagstone promenade looping around the pagoda.", 0.0),
    ("bridge_docks", "Cầu Vòm Đá Rêu, Đình Thủy Tạ, 2 Bến Đậu Gỗ Nhô Ra Sông & 9 Đèn Đá", "Mossy Stone Arch Bridge, Ferry Pavilion, Twin River Piers & 9 Lanterns",
     "Cầu vòm đá cổ chạm mây xoắn, Đình Thủy Tạ mái lưu ly khóa cột 0,0°, bến gỗ Nam vươn 4,2 m ra sông đón đò, bến gỗ Đông và 9 đèn đá cổ.",
     "Carved cloud-scroll stone arch bridge, column-locked glazed Ferry Pavilion, 4.2 m South wooden river landing pier, East pier and 9 stone lanterns.", 1.6),
    ("foliage_boat", "Đại Giang Behadona, Thuyền Đầu Rồng & 18 Cây Phong Nilanda", "Jade Behadona River, Dragon Canopy Boat & 18 Nilanda Maples",
     "Dòng sông Behadona xanh ngọc bích có mặt cắt kính hai rìa, thuyền đầu rồng treo đèn ngọc nổi thoáng và 18 cổ thụ phong thu Nilanda.",
     "Translucent jade Behadona River with glass cutaways, lantern-hung dragon canopy boat and 18 crimson-autumn Nilanda maples.", 3.2),
    ("plinth", "Đế Bảo Lầu Tu-Di Rêu Phong 2 Cấp T2 ⊂ T1, Hốc Vòm Nước, 8 Thang & Lan Can", "Moss-Draped 2-Tier Sumeru Bastion, Water Grotto, 8 Stairs & Balustrades",
     "Đế đá rêu phong cổ kính 2 cấp T2 ⊂ T1 giật phào Tu-Di, hốc vòm đá cổ sát nước, 8 phù điêu tròn, 8 cầu thang liền mạch và lan can 0,90 m.",
     "Ancient moss-draped 2-tier Sumeru stone bastion T2 ⊂ T1, waterline grotto arches, 8 medallions, 8 unbroken staircases and 0.90 m balustrades.", 4.8),
    ("pagoda_lower", "Thân Dưới Bảo Lầu (Chính Điện, 4 Hiên Dực Lầu & Lầu 2)", "Pagoda Lower Halls, Cross Wing Porches & Second-Floor Gallery",
     "Chính điện gỗ lim Tầng 1 kèm Tiền/Hậu Hiên & Tả/Hữu Dực Lầu mái ngói lưu ly xanh cùng hành lang Lầu 2 treo hoành phi chữ vàng.",
     "Ironwood Ground Hall with four cross wing/porch pavilions, cyan-jade glazed roof and cantilevered Second-Floor gallery with gilded plaque.", 6.4),
    ("pagoda_crown", "Thượng Các Lầu 3, Mái Đỉnh Yết Sơn Chữ Thập, 16 Đèn Lồng & Chóp Đồng", "Third-Floor Pavilion, Cross-Gable Crown Roof, 16 Lanterns & Bronze Spire",
     "Thượng các Lầu 3, mái lưu ly Lầu 2–3 đỉnh chữ thập 4 đầu hồi khóa cột 0,000°, 16 đèn lồng lụa vàng ấm và chóp Tướng Luân 22,4 m.",
     "Third-floor gallery, column-locked cross-gable Xieshan glazed crown roof, 16 warm silk hanging lanterns and 22.4 m bronze finial spire.", 8.2),
]

CLOSED_SOLIDS = (
    "A3R_tray_base",
    "A3R_river_water",
    "A3R_south_terrain",
    "A3R_north_east_terrain",
    "A3R_bastion_t1",
    "A3R_bastion_t2",
)

STRAIGHT_ARCH = (
    "A3R_bastion_t1",
    "A3R_bastion_t2",
    "A3R_pagoda_l1",
    "A3R_pagoda_l2",
    "A3R_pagoda_l3",
    "A3R_ferry_pavilion",
    "A3R_south_dock",
    "A3R_east_dock",
    "A3R_stone_bridge",
    "A3R_stair_main_upper",
    "A3R_stair_water_front",
    "A3R_stair_water_cove",
    "A3R_stair_west_plinth",
    "A3R_stair_east_plinth",
    "A3R_stair_east_dock",
    "A3R_stair_south_garden",
    "A3R_stair_south_dock",
)

SUPPORT_SURFACES = (
    "A3R_south_terrain",
    "A3R_north_east_terrain",
    "A3R_walkways_flagstone",
    "A3R_bastion_t1",
    "A3R_bastion_t2",
)


def build_qa_report(scene: bpy.types.Scene, ctx: rp.Ctx) -> dict:
    rep = {
        "triangles": 0,
        "unique_triangles": 0,
        "closed": {},
        "out_of_tray": [],
        "axis_aligned": {},
        "floating": [],
        "overlaps": {},
        "balustrade_height_m": lay.BALUSTRADE_H,
        "counts": dict(ctx.counts),
        "stairs": dict(ctx.stairs_qa),
        "roofs": dict(ctx.roofs_qa),
        "bastion": dict(ctx.bastion_qa),
        "eroded_banks": dict(ctx.eroded_banks_qa),
        "walkway": dict(ctx.walkway_qa),
        "docks": dict(ctx.docks_qa),
        "fallen_leaves": dict(ctx.fallen_leaves_qa),
        "sculpts": ctx.sculpts_qa,
    }

    seen_meshes = set()
    sup_v, sup_f = [], []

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
            z_min_val = min(v.co.z for v in bm.verts) if bm.verts else 999.0
            rep["closed"][ob.name] = {
                "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
                "edges": len(bm.edges),
                "z_min": round(float(z_min_val), 4),
            }

        if bm.verts:
            tol = 3.20 if ob.name.startswith("A3R_maple_") else 0.12
            over = max(max(lay.X0 - v.co.x, v.co.x - lay.X1, lay.Y0 - v.co.y, v.co.y - lay.Y1) for v in bm.verts)
            if over > tol:
                rep["out_of_tray"].append({"object": ob.name, "over": round(over, 3)})

        if ob.name in STRAIGHT_ARCH:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            tot = ok = 0.0
            for e in bm.edges:
                if len(e.link_faces) == 2:
                    nz0, nz1 = abs(e.link_faces[0].normal.z), abs(e.link_faces[1].normal.z)
                    if nz0 > 0.92 and nz1 > 0.92:
                        continue
                d = e.verts[1].co - e.verts[0].co
                L = d.length
                if L > 1.10 and abs(d.z) < 0.015 * L:
                    tot += L
                    if min(abs(d.x), abs(d.y)) < 0.02 * L:
                        ok += L
            rep["axis_aligned"][ob.name] = round(ok / max(tot, 1e-9), 4) if tot > 0 else 1.0

        if ob.name in SUPPORT_SURFACES:
            base = len(sup_v)
            sup_v.extend(v.co.copy() for v in bm.verts)
            sup_f.extend([base + v.index for v in f.verts] for f in bm.faces)

        bm.free()

    sup_bvh = BVHTree.FromPolygons(sup_v, sup_f)

    # Kiểm raycast đỡ chân toàn bộ 16 cây phong & 9 đèn đá
    for grp_key in ("tree_instances", "lantern_instances"):
        for inst in rep["sculpts"][grp_key]:
            px, py, pz = inst["pos"]
            hit = sup_bvh.ray_cast(Vector((px, py, pz + 0.30)), Vector((0.0, 0.0, -1.0)), 1.50)
            gap = None if hit[0] is None else round(pz - hit[0].z, 4)
            inst["support_gap"] = 9.99 if gap is None else gap
            if gap is None or abs(gap) > 0.08:
                rep["floating"].append({"object": inst["name"], "gap": gap})

    def bvh_for(predicate):
        vs, fs = [], []
        for ob in scene.objects:
            if ob.type == "MESH" and predicate(ob.name):
                b0 = len(vs)
                vs.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
                ob.data.calc_loop_triangles()
                fs.extend([b0 + idx for idx in tri.vertices] for tri in ob.data.loop_triangles)
        return BVHTree.FromPolygons(vs, fs) if fs else None

    is_t1 = lambda n: n == "A3R_bastion_t1"                          # noqa: E731
    is_t2 = lambda n: n == "A3R_bastion_t2"                          # noqa: E731
    is_bast = lambda n: is_t1(n) or is_t2(n)                         # noqa: E731
    is_terr = lambda n: n in ("A3R_south_terrain", "A3R_north_east_terrain")  # noqa: E731
    is_river = lambda n: n == "A3R_river_water"                      # noqa: E731
    is_tray = lambda n: n == "A3R_tray_base"                         # noqa: E731
    is_stair = lambda n: n.startswith("A3R_stair_")                  # noqa: E731
    is_dock = lambda n: n in ("A3R_south_dock", "A3R_east_dock")     # noqa: E731
    is_bridge = lambda n: n == "A3R_stone_bridge"                    # noqa: E731
    is_pav = lambda n: n in ("A3R_ferry_pavilion", "A3R_ferry_pavilion_roof")  # noqa: E731
    is_pag_body = lambda n: n in ("A3R_pagoda_l1", "A3R_pagoda_l2", "A3R_pagoda_l3")  # noqa: E731
    is_bal = lambda n: n == "A3R_balustrades"                        # noqa: E731
    is_boat = lambda n: n == "A3R_dragon_boat"                       # noqa: E731
    is_tree = lambda n: n.startswith("A3R_maple_")                   # noqa: E731
    is_lant = lambda n: n.startswith("A3R_lantern_")                 # noqa: E731
    is_crag = lambda n: n == "A3R_mountain_crags"                    # noqa: E731

    pairs = {
        "tray_vs_terrains": (is_tray, is_terr),
        "tray_vs_bastions": (is_tray, is_bast),
        "tray_vs_river": (is_tray, is_river),
        "t1_vs_t2": (is_t1, is_t2),
        "terrains_vs_bastions": (is_terr, is_bast),
        "terrains_vs_river": (is_terr, is_river),
        "bastions_vs_river": (is_bast, is_river),
        "stairs_vs_bastions": (is_stair, is_bast),
        "stairs_vs_terrains": (is_stair, is_terr),
        "stairs_vs_docks": (is_stair, is_dock),
        "stairs_vs_balustrades": (is_stair, is_bal),
        "pagoda_vs_terrains": (is_pag_body, is_terr),
        "bridge_vs_bastions": (is_bridge, is_bast),
        "pavilion_vs_docks": (is_pav, is_dock),
        "boat_vs_terrains": (is_boat, is_terr),
        "boat_vs_crags": (is_boat, is_crag),
        "boat_vs_stairs": (is_boat, is_stair),
        "boat_vs_docks": (is_boat, is_dock),
        "boat_vs_bridge": (is_boat, is_bridge),
        "stairs_vs_crags": (is_stair, is_crag),
        "docks_vs_crags": (is_dock, is_crag),
        "trees_vs_pagoda": (is_tree, is_pag_body),
        "trees_vs_bridge": (is_tree, is_bridge),
        "lanterns_vs_stairs": (is_lant, is_stair),
    }
    for k, (pa, pb) in pairs.items():
        ta, tb = bvh_for(pa), bvh_for(pb)
        rep["overlaps"][k] = len(ta.overlap(tb)) if (ta and tb) else -1

    return rep


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("BEHADONA RIVER, MISTY FERRY & NILANDA MAPLE FOREST — REAL REDO (A3)")
        ctx = rp.Ctx(scene, rp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        rp.build_base_river_and_terrains(ctx, empties["base"], empties["foliage_boat"])
        rp.build_bastions_stairs_and_balustrades(ctx, empties["plinth"], empties["bridge_docks"])
        rp.build_bridge_pavilion_and_docks(ctx, empties["bridge_docks"])
        rp.build_pagoda(ctx, empties["pagoda_lower"], empties["pagoda_crown"])
        rp.build_sculpts_boat_maples_and_lanterns(ctx, empties["foliage_boat"], empties["bridge_docks"])
        rp.build_fallen_maple_leaves_and_river_drift(ctx, empties["foliage_boat"])

        bpy.context.view_layer.update()
        for ob in scene.objects:
            if ob.type == "MESH":
                slots = list(ob.data.materials)
                if not slots or any(s is None for s in slots):
                    raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")

        qa = build_qa_report(scene, ctx)
        print(f"[BEHADONA_REAL_REDO] objects={len(scene.objects)} unique_tris={qa['unique_triangles']} inst_tris={qa['triangles']} overlaps={qa['overlaps']}")
        if qa["triangles"] > 600_000:
            raise RuntimeError(f"Vượt ngân sách tam giác: {qa['triangles']} > 600000")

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
        print(f"=== [BEHADONA_REAL_REDO] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
