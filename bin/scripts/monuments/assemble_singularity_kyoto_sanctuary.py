"""
Akunarch E3 — Đền Thần Đạo Ngoại Ô Kyoto Của Miyamoto Okita: BẢN THẬT v3 (28×28×24 m, Claude 2026-11-16).
Khớp góc hero `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e3_kyoto_shrine_real_hero.jpg`.
Thiết kế & số đo: `E:\\Akunarch\\docs\\e3_pilot\\kyoto_v3_design.md`. Bộ phận: `singularity_kyoto_sanctuary_real_parts.py`
(bản cơ khí vẫn dùng `singularity_kyoto_sanctuary_parts.py`, không đụng).

Chạy nháp CPU (cờ --allow-missing-sculpts thay chi tiết TRELLIS chưa có bằng khối tạm, chỉ dùng cho nháp):
  blender --background --python-exit-code 1 --python assemble_singularity_kyoto_sanctuary.py -- [--allow-missing-sculpts] <out.glb>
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
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as mb  # noqa: E402
import _aaa_monument_kit as kit  # noqa: E402
import singularity_kyoto_sanctuary_real_parts as kp  # noqa: E402

SLUG = "singularity-kyoto-sanctuary"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
_OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(OUT_GLB.parent)))
kit.BAKED_DIR = _OWN_TMP_BAKED
# Bắt buộc L9: đặt kit.MODELS_OUT_DIR trước kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    ("base", "Tường kè đá xếp, Lớp đất cắt & Cầu thang 15 bậc", "Ishigaki Retaining Walls, Geological Cutaway & 15-Step Stair",
     "Sa bàn 28×28 m với lớp đất cắt 3 vỉa dày 3,2 m, tường kè đá đa giác và đá khối rêu phong, sân sỏi trên z=5 m, sân lát đá phiến và bậc đá 15 bậc.",
     "28×28 m diorama with a three-layer 3.2 m earth cutaway, moss-clad polygonal and ashlar ishigaki walls, gravel court at z=5 m, flagstone plaza and 15-step stair.", 0.0),
    ("river", "Sông Kamo, Cầu cong đỏ & Thuyền mui gỗ trống", "Kamo Stream, Curved Vermilion Bridge & Empty Canopy Boat",
     "Dòng nước ngọc lam rộng 5 m dọc bờ phải-trước cùng cầu gỗ cong sơn son thếp vàng và thuyền mui gỗ mộc neo trống.",
     "5 m turquoise stream along the front-right bank spanned by a vermilion arched bridge with an empty wooden canopy skiff.", 1.8),
    ("torii", "Cổng Torii đỏ, Dây Shimenawa & Đèn đá Tōrō", "Vermilion Torii Gate, Shimenawa Rope & Stone Tōrō Lanterns",
     "Cổng Torii myōjin sơn son cao 7,2 m treo dây bện shimenawa có 4 tua giấy shide và 1 tua rơm, cùng 3 cây đèn đá tōrō dẫn lối.",
     "7.2 m vermilion myōjin torii hung with a twisted shimenawa rope, four shide paper streamers and one straw tassel, with three stone tōrō lanterns.", 3.6),
    ("haiden", "Bái điện Irimoya-Karahafu & Chōzuya", "Irimoya-Karahafu Haiden & Chōzuya",
     "Bái điện 12,9×9,6 m quay mặt ra sông, cột đen đai vàng, sàn engawa, shoji và chiếu tatami, mái ngói irimoya có đầu hồi chidori và hiên karahafu viền vàng cao tới z=18,2 m; nhà rửa tay chōzuya tre.",
     "12.9×9.6 m worship hall facing the river with black gold-banded pillars, engawa deck, shoji and tatami, under a tiled irimoya roof with a chidori gable and gilded karahafu porch reaching z=18.2 m; bamboo chōzuya.", 5.4),
    ("pagoda", "Đồi rêu sau, Tháp 5 tầng, Phong đỏ & Rừng trúc", "Mossy Rear Hill, Five-Tier Pagoda, Crimson Maple & Bamboo Groves",
     "Đồi rêu sau đỉnh tròn có mỏm đá, tháp 5 tầng đứng trên gò đất chóp đồng sorin vươn tới z≈24 m, cây phong đỏ cổ thụ ôm mỏm đá và 3 khóm trúc.",
     "A round-topped mossy rear hill with rocky crags, the five-tier pagoda standing on its earthen mound with a bronze sorin spire to z≈24 m, an ancient red maple gripping its rock and three bamboo groves.", 7.2),
]


def _build_qa_report(scene: bpy.types.Scene, ctx: kp.Ctx, tris: int) -> dict:
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}
    solids_check = (
        "KY_maple_root_core",
        "KY_maple_trunk_solid",
        "KY_maple_boulder_cluster",
        "KY_maple_surface_roots",
        "KY_riverbank_boulders",
        "KY_riverbank_roots",
        "KY_boat_landing_dock",
        "KY_rear_hill",
        "KY_upper_court",
        "KY_river_water",
    )
    closed: dict[str, dict] = {}
    for nm in solids_check:
        ob = by_name.get(nm)
        if ob is None:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        closed[nm] = {
            "verts": len(bm.verts),
            "faces": len(bm.faces),
            "open_edges": sum(1 for e in bm.edges if e.is_boundary),
            "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
        }
        bm.free()

    # Kiểm tra 36 góc phương vị (mỗi 10° đủ 360°) quanh chân gốc Cây Phong Đỏ:
    # 1) Bắn tia ngang ở sát mặt sân z = 5,03 m và z = 5,14 m từ ngoài hướng vào tâm đế phải trúng lõi/đá đặc (0 khe hở xuyên gầm)
    # 2) Cực tiểu cao độ chân đế trong mỗi quạt góc phải ngập dưới mặt sân z <= 4,88 m
    maple_objs = [
        by_name[k]
        for k in ("KY_maple_root_core", "KY_maple_trunk_solid", "KY_maple_boulder_cluster", "KY_maple_surface_roots", "KY_maple_on_rock_mesh")
        if k in by_name
    ]
    m_bvh = kp._make_bvh_from_objects(maple_objs)
    cx, cy = kp.MAPLE_BASE_C
    gap_sectors: list[str] = []
    sector_min_z = [99.0] * 36
    for k in ("KY_maple_root_core", "KY_maple_boulder_cluster"):
        ob = by_name.get(k)
        if ob is None:
            continue
        mw = ob.matrix_world
        for v in ob.data.vertices:
            wv = mw @ v.co
            si = int(((math.atan2(wv.y - cy, wv.x - cx) + math.pi) / (2.0 * math.pi)) * 36) % 36
            sector_min_z[si] = min(sector_min_z[si], wv.z)

    for si in range(36):
        ang = -math.pi + 2.0 * math.pi * (si + 0.5) / 36.0
        dx, dy = math.cos(ang), math.sin(ang)
        if sector_min_z[si] > kp.Z_COURT - 0.08:
            gap_sectors.append(f"foot_high_{round(math.degrees(ang))}_z={sector_min_z[si]:.3f}")
            continue
        for z_probe in (kp.Z_COURT + 0.03, kp.Z_COURT + 0.14):
            orig = Vector((cx + dx * 5.2, cy + dy * 5.2, z_probe))
            dir_in = Vector((-dx, -dy, 0.0))
            hit, _, _, dist = m_bvh.ray_cast(orig, dir_in, 5.2)
            if hit is None or dist > 3.8:
                gap_sectors.append(f"ray_miss_{round(math.degrees(ang))}_z={z_probe:.2f}")
                break

    # Kiểm BVH overlap giữa các khối đá/rễ mới và các hạng mục bảo toàn (thuyền, cọc neo, cầu đỏ, chōzuya, lầu chuông, torii, đèn đá)
    def single_bvh(ob: bpy.types.Object) -> BVHTree:
        mw = ob.matrix_world
        vs = [mw @ v.co for v in ob.data.vertices]
        ps = [list(p.vertices) for p in ob.data.polygons]
        return BVHTree.FromPolygons(vs, ps)

    new_names = ("KY_maple_root_core", "KY_maple_trunk_solid", "KY_maple_boulder_cluster", "KY_maple_surface_roots", "KY_riverbank_boulders", "KY_riverbank_roots", "KY_boat_landing_dock")
    prop_names = (
        "KY_boat_hull",
        "KY_boat_mooring_pole",
        "KY_bridge_planks",
        "KY_bridge_frame",
        "KY_chozuya_frame",
        "KY_chozuya_basin",
        "KY_belfry_frame",
        "KY_torii_frame",
        "KY_toro0_stone",
        "KY_toro1_stone",
        "KY_toro2_stone",
        "KY_haiden_veranda_floor",
    )
    new_bvhs = {nm: single_bvh(by_name[nm]) for nm in new_names if nm in by_name}
    prop_overlaps: list[str] = []
    for pnm in prop_names:
        if pnm not in by_name:
            continue
        pb = single_bvh(by_name[pnm])
        for nnm, nb in new_bvhs.items():
            if nnm == "KY_boat_landing_dock" and pnm == "KY_boat_mooring_pole":
                continue
            ov = nb.overlap(pb)
            if ov:
                prop_overlaps.append(f"{nnm}<->{pnm}:{len(ov)}")

    # Kiểm 0 mảnh tam giác bị kéo dãn lòi lên ở tầng dưới z < 8,85 m trên KY_maple_on_rock_mesh
    stretched_polys = 0
    mob = by_name.get("KY_maple_on_rock_mesh")
    if mob is not None:
        mw_m = mob.matrix_world
        me_m = mob.data
        for poly in me_m.polygons:
            wcs = [mw_m @ me_m.vertices[vi].co for vi in poly.vertices]
            if max(c.y for c in wcs) > 9.05 and min(c.z for c in wcs) < 8.85:
                elen = max((wcs[i] - wcs[(i + 1) % len(wcs)]).length for i in range(len(wcs)))
                if elen > 0.78:
                    stretched_polys += 1

    # Kiểm mặt nước sông KY_river_water 0 cắt xuyên vào lòng thuyền làm lủng đáy (BVH giao cắt thực tế với hộp lòng thuyền ở cao độ Z_WATER)
    boat_water_inside_hull = 0
    w_ob = by_name.get("KY_river_water")
    b_grp = scene.objects.get("KY_wooden_boat")
    if w_ob is not None and b_grp is not None:
        mw_b = b_grp.matrix_world
        probe_bm = bmesh.new()
        bmesh.ops.create_cube(probe_bm, size=1.0)
        for v in probe_bm.verts:
            v.co = mw_b @ Vector((v.co.x * 1.10, v.co.y * 4.20, 0.12 + v.co.z * 0.10))
        probe_bvh = BVHTree.FromBMesh(probe_bm)
        probe_bm.free()
        mw_w = w_ob.matrix_world
        me_w = w_ob.data
        top_vs = [mw_w @ v.co for v in me_w.vertices]
        top_ps = [list(p.vertices) for p in me_w.polygons if (mw_w @ p.center).z >= kp.Z_WATER - 0.06]
        if top_ps:
            water_top_bvh = BVHTree.FromPolygons(top_vs, top_ps)
            boat_water_inside_hull = len(water_top_bvh.overlap(probe_bvh))

    return {
        "triangles": tris,
        "closed": closed,
        "maple_boulder_count": ctx.qa_stats.get("maple_boulder_count", 0),
        "maple_root_vein_count": ctx.qa_stats.get("maple_root_vein_count", 0),
        "riverbank_stone_count": ctx.qa_stats.get("riverbank_stone_count", 0),
        "riverbank_root_count": ctx.qa_stats.get("riverbank_root_count", 0),
        "maple_stretched_poly_count": stretched_polys,
        "boat_water_inside_hull": boat_water_inside_hull,
        "maple_max_foot_z": round(max(sector_min_z), 4),
        "maple_360_gap_sectors": gap_sectors,
        "prop_bvh_overlaps": prop_overlaps,
    }


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("KYOTO SUBURBAN SHINTO SANCTUARY — REAL SCALE (E3)")
        ctx = kp.Ctx(scene, kp.build_materials(), allow_missing_sculpts="--allow-missing-sculpts" in sys.argv)
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        kp.build_base(ctx, empties["base"])
        kp.build_river(ctx, empties["river"])
        kp.build_torii_and_toro(ctx, empties["torii"])
        kp.build_shrine(ctx, empties["haiden"])
        kp.build_hill_pagoda_flora(ctx, empties["pagoda"])

        bpy.context.view_layer.update()
        tris = 0
        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            slots = list(ob.data.materials)
            if not slots or any(s is None for s in slots):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
            ob.data.calc_loop_triangles()
            tris += len(ob.data.loop_triangles)
        print(f"[SINGULARITY_KYOTO_SANCTUARY] objects={len(scene.objects)} triangles={tris}")
        if tris > 600_000:
            raise RuntimeError(f"Vượt ngân sách tam giác: {tris} > 600000")

        qa_report = _build_qa_report(scene, ctx, tris)
        OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=str(OUT_GLB), export_format="GLB", use_visible=True, export_yup=True, export_apply=True,
            export_texcoords=True, export_normals=True, export_tangents=False, export_materials="EXPORT",
            export_image_format="AUTO", export_jpeg_quality=92,
            export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
            export_draco_position_quantization=14, export_draco_normal_quantization=10, export_draco_texcoord_quantization=12,
        )
        OUT_GLB.with_suffix(".qa.json").write_text(json.dumps(qa_report, ensure_ascii=False, indent=2), encoding="utf-8")
        parts_json = [
            {"id": f"part_{pid}", "name_vi": vi, "name_en": en, "summary_vi": svi, "summary_en": sen, "dir": [0, d, 0]}
            for pid, vi, en, svi, sen, d in PARTS
        ]
        OUT_GLB.with_suffix(".parts.json").write_text(json.dumps(parts_json, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"=== [SINGULARITY_KYOTO_SANCTUARY] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
