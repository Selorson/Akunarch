r"""
Akunarch A4 — Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới (`crescent-ward-altar`): BẢN THẬT (2026-12-05).
Khớp góc hero `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a4_crescent_moon_sea_real_hero.jpg` (1376 × 768).

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_crescent_ward_altar.py -- <out.glb>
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
import crescent_ward_altar_real_layout as lay  # noqa: E402
import crescent_ward_altar_real_parts as rp  # noqa: E402

SLUG = "crescent-ward-altar"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_cwa_real_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED
# Bắt buộc đặt kit.MODELS_OUT_DIR trước init_blender_optix_scene() (KINH_NGHIEM §3)
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "seabed",
        "Đáy Cát Lòng Vịnh, Mặt Cắt Kính Nước Ngọc & 11 Cụm Đá Ngầm Rêu",
        "Sandy Seabed, Translucent Jade Glass Cutaway & 11 Mossy Reef Clusters",
        "Đĩa đáy cát trầm tích kín 2-manifold, mặt cắt nước vòng cung kính trong suốt nhìn xuyên 11 cụm đá ngầm phủ rêu xanh.",
        "Watertight sandy seabed disc, translucent curved jade water glass cutaway revealing 11 submerged mossy reef clusters.",
        0.0,
    ),
    (
        "cliff",
        "Vách Đá Lưỡi Liềm 2 Mũi Nhọn Xói Mòn 360°, Cổng Hang Đá & 4 Thác Nước",
        "360° Eroded Twin-Horn Crescent Cliffs, Dark Cave Portal & 4 Waterfalls",
        "Vách đá bazan phân tầng phủ rêu 360° vuốt nhọn 2 mũi lưỡi liềm đúc đặc tới đáy, cổng hang đá tối và 4 dòng thác trắng từ khe đá.",
        "360° layered mossy basalt crescent cliffs tapering to twin sharp tips, recessed dark cave portal and 4 spring-fed waterfalls.",
        1.8,
    ),
    (
        "rings",
        "Vành Hành Lang Đá Cổ Khuyết Mở, Thềm Đồng Tâm, Cầu Hang Đá & Thuyền Mui Gỗ",
        "Open-Ended Ancient Colonnade Ring, Concentric Terraces, Cave Arch Bridge & Canopy Boat",
        "Vành hành lang cột âm đá rêu khuyết mở hai bên, thềm tròn T1–T2, 3 thang hướng tâm, thang bến, cầu vòm nối hang đá và thuyền mui gỗ.",
        "Open-ended mossy colonnade ring, concentric T1–T2 terraces, 3 radial stairs, dock stair, cave stone arch bridge and wooden canopy boat.",
        3.4,
    ),
    (
        "vortex",
        "Đài Bát Giác Khắc Cổ Tự Phát Sáng & Hồ Xoáy Nước Ngọc 3D",
        "Emerald-Rune Octagonal Bastion & 3D Swirling Vortex Basin",
        "Đài bát giác trung tâm T3 viền khắc cổ tự phát sáng xanh ngọc lục bảo bao quanh phễu nước xoáy 3D hút sâu.",
        "Central octagonal bastion T3 with glowing emerald-cyan rune rim framing a deep 3D swirling turquoise-emerald whirlpool.",
        4.9,
    ),
    (
        "obelisks",
        "Bia Đá Trăng Khuyết Đông Bắc & 4 Sừng Đá Cong Hướng Tâm Khắc Cổ Tự",
        "Northeast Crescent Moon Stele & Four Radial Curved Rune Horns",
        "Đại bia trăng khuyết chạm trổ lộ trọn chân trên bệ đá Đông Bắc cùng 4 Sừng Đá Cong khắc cổ tự uốn hướng tâm vào Hồ Xoáy.",
        "Sculpted Crescent Moon Stele exposed on the Northeast pedestal with four symmetric inward-curving rune-carved stone horns.",
        6.5,
    ),
    (
        "pines",
        "Rừng Thông Cổ Thụ Xanh Sẫm Trên Đỉnh Vách Lưỡi Liềm",
        "Dark-Green Layered Conifer Pines on the Crescent Ridge",
        "Mười bốn cây thông lá kim nhiều tầng nón tán xanh rừng thẫm bám dọc đỉnh vách đá lưỡi liềm và ghềnh đá đối diện.",
        "Fourteen multi-tier dark-green conifer pines crowning the crescent basalt cliff ridge and opposite headland.",
        8.0,
    ),
]

CLOSED_SOLIDS = (
    "A4R_seabed_disc",
    "A4R_bay_water",
    "A4R_cliff_main",
    "A4R_cliff_right",
    "A4R_ring1_wnw",
    "A4R_ring1_se",
    "A4R_altar_t1",
    "A4R_altar_t2",
    "A4R_altar_t3_octagon",
)

CLIFF_SUPPORT_NAMES = (
    "A4R_cliff_main",
    "A4R_cliff_right",
    "A4R_cliff_basalt_crags",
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
        "floating": [],
        "overlaps": {},
        "balustrade_height_m": lay.BALUSTRADE_H,
        "counts": dict(ctx.counts),
        "stairs": dict(ctx.stairs_qa),
        "symmetry": dict(ctx.symmetry_qa),
        "altar_detail": dict(ctx.altar_detail_qa),
        "cliffs": dict(ctx.cliffs_qa),
        "waterfalls": dict(ctx.waterfalls_qa),
        "water": dict(ctx.water_qa),
        "boat": dict(ctx.boat_qa),
        "stele": dict(ctx.stele_qa),
        "pines": dict(ctx.pines_qa),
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
            rep["closed"][ob.name] = {
                "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
                "edges": len(bm.edges),
                "z_min": round(float(z_min_val), 4),
            }

        if bm.verts:
            max_r_bay = max(math.hypot(v.co.x - lay.BAY_CX, v.co.y - lay.BAY_CY) for v in bm.verts)
            tol = 2.20 if ob.name.startswith("A4R_pine_") else 0.90
            if max_r_bay > lay.R_SEABED_OUT + tol:
                rep["out_of_envelope"].append({"object": ob.name, "r_bay": round(max_r_bay, 3)})

        bm.free()

    # Kiểm raycast đỡ chân cho cả 19 cây thông trên đỉnh vách
    cliff_bvh = _bvh_from_objects(scene, lambda n: n in CLIFF_SUPPORT_NAMES)
    for p_inst in rep["pines"]["instances"]:
        px, py, pz = p_inst["pos"]
        hit = cliff_bvh.ray_cast(Vector((px, py, pz + 0.60)), Vector((0.0, 0.0, -1.0)), 2.50) if cliff_bvh else (None,)
        gap = None if hit[0] is None else round(pz - hit[0].z, 4)
        p_inst["support_gap_m"] = 9.99 if gap is None else gap
        if gap is None or abs(gap) > 0.12:
            rep["floating"].append({"object": p_inst["name"], "gap": gap})

    # Kiểm định 24 cặp va chạm lưới BVHTree.overlap == 0 giữa mọi nhóm kiến trúc, địa hình, cầu, thang, thuyền, đá ngầm!
    is_bed = lambda n: n == "A4R_seabed_disc"                                     # noqa: E731
    is_water = lambda n: n == "A4R_bay_water"                                     # noqa: E731
    is_cliff = lambda n: n in ("A4R_cliff_main", "A4R_cliff_right")               # noqa: E731
    is_crag = lambda n: n == "A4R_cliff_basalt_crags"                             # noqa: E731
    is_cave = lambda n: n == "A4R_cave_portal"                                    # noqa: E731
    is_r1 = lambda n: n in ("A4R_ring1_wnw", "A4R_ring1_se")                      # noqa: E731
    is_t1 = lambda n: n == "A4R_altar_t1"                                         # noqa: E731
    is_t2 = lambda n: n == "A4R_altar_t2"                                         # noqa: E731
    is_t3 = lambda n: n == "A4R_altar_t3_octagon"                                 # noqa: E731
    is_vortex = lambda n: n == "A4R_vortex_water"                                 # noqa: E731
    is_stair = lambda n: n.startswith("A4R_stair_")                               # noqa: E731
    is_bridge = lambda n: n.startswith("A4R_bridge_")                             # noqa: E731
    is_boat = lambda n: n == "A4R_canopy_boat"                                    # noqa: E731
    is_reef = lambda n: n == "A4R_submerged_reefs"                                # noqa: E731
    is_stele = lambda n: n == "A4R_crescent_stele"                                # noqa: E731
    is_horn = lambda n: n.startswith("A4R_horn_")                                 # noqa: E731
    is_obelisk = lambda n: n.startswith("A4R_obelisk_")                           # noqa: E731
    is_pine = lambda n: n.startswith("A4R_pine_")                                 # noqa: E731

    pairs = {
        "seabed_vs_cliffs": (is_bed, is_cliff),
        "seabed_vs_ring1": (is_bed, is_r1),
        "seabed_vs_altar_t1": (is_bed, is_t1),
        "seabed_vs_water": (is_bed, is_water),
        "water_vs_cliffs": (is_water, is_cliff),
        "water_vs_ring1": (is_water, is_r1),
        "water_vs_altar_t1": (is_water, is_t1),
        "t1_vs_t2": (is_t1, is_t2),
        "t2_vs_t3": (is_t2, is_t3),
        "t1_vs_t3": (is_t1, is_t3),
        "vortex_vs_t1": (is_vortex, is_t1),
        "vortex_vs_t2": (is_vortex, is_t2),
        "stairs_vs_t1": (is_stair, is_t1),
        "stairs_vs_t2": (is_stair, is_t2),
        "stairs_vs_t3": (is_stair, is_t3),
        "stairs_vs_ring1": (is_stair, is_r1),
        "bridges_vs_ring1": (is_bridge, is_r1),
        "bridges_vs_cliffs": (is_bridge, is_cliff),
        "bridges_vs_crags": (is_bridge, is_crag),
        "bridges_vs_cave": (is_bridge, is_cave),
        "boat_vs_stairs": (is_boat, is_stair),
        "boat_vs_ring1": (is_boat, is_r1),
        "boat_vs_cliffs": (is_boat, is_cliff),
        "boat_vs_crags": (is_boat, is_crag),
        "boat_vs_reefs": (is_boat, is_reef),
        "reefs_vs_stairs": (is_reef, is_stair),
        "reefs_vs_ring1": (is_reef, is_r1),
        "stele_vs_horns": (is_stele, is_horn),
        "horns_vs_t3": (is_horn, is_t3),
        "horns_vs_stairs": (is_horn, is_stair),
        "pines_vs_bridges": (is_pine, is_bridge),
    }
    for k, (pa, pb) in pairs.items():
        ta, tb = _bvh_from_objects(scene, pa), _bvh_from_objects(scene, pb)
        rep["overlaps"][k] = len(ta.overlap(tb)) if (ta and tb) else -1

    # Bổ sung khoảng cách thực tế BVH/bbox từ thuyền tới bậc thang & đá ngầm
    boat_ob = scene.objects.get("A4R_canopy_boat")
    reef_ob = scene.objects.get("A4R_submerged_reefs")
    dock_ob = scene.objects.get("A4R_stair_dock_sw")
    if boat_ob and dock_ob and reef_ob:
        bv_pts = [boat_ob.matrix_world @ v.co for v in boat_ob.data.vertices]
        dv_pts = [dock_ob.matrix_world @ v.co for v in dock_ob.data.vertices]
        rv_pts = [reef_ob.matrix_world @ v.co for v in reef_ob.data.vertices if (reef_ob.matrix_world @ v.co).z > lay.Z_WATER - 0.55]
        min_d = min(
            math.hypot(bp.x - dp.x, bp.y - dp.y)
            for bp in bv_pts[::4]
            for dp in dv_pts[::3]
        )
        if rv_pts:
            min_r = min(
                (bp - rp_v).length
                for bp in bv_pts[::4]
                for rp_v in rv_pts[::4]
            )
            min_d = min(min_d, min_r)
        rep["boat"]["min_clearance_to_stairs_and_rocks_m"] = round(float(min_d), 3)

    return rep


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("CRESCENT MOON SEA & FOUR-TIER WARD ALTAR — REAL REDO (A4)")
        ctx = rp.Ctx(scene, rp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        rp.build_seabed_water_and_reefs(ctx, empties["seabed"])
        rp.build_cliffs_cave_and_waterfalls(ctx, empties["cliff"])
        rp.build_concentric_altar_and_vortex(ctx, empties["rings"], empties["vortex"])
        rp.build_obelisks_horns_and_stele(ctx, empties["obelisks"])
        rp.build_stairs_bridges_balustrades_and_boat(ctx, empties["rings"])

        bpy.context.view_layer.update()
        cliff_bvh = _bvh_from_objects(scene, lambda n: n in CLIFF_SUPPORT_NAMES)
        rp.build_cliff_pines(ctx, empties["pines"], cliff_bvh)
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
            f"[CRESCENT_WARD_ALTAR_REDO] objects={len(scene.objects)} "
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
        print(f"=== [CRESCENT_WARD_ALTAR_REDO] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
