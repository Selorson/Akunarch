r"""
Akunarch A1 — Đại Quần Thể Đền Ngũ Giác Zyberon & Đỉnh Tuyết Đen Tabaoki (`temple-of-zyberon`): BẢN THẬT v2 (2026-12-04).
Khớp góc hero `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a1_zyberon_tabaoki_complex_real_hero.jpg` (1376 × 768)
kèm nâng cấp Đại Trận Đồ Mật Mã Cổ Tự, Vòm Đỉnh 5 Sống Trùng Khít 5 Cột & Thành Quách Hậu Chẩm Đúc Đặc Kín 360°.

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_temple_of_zyberon.py -- <out.glb>
Xuất kèm `<stem>.parts.json` và `<stem>.qa.json`.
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
import temple_of_zyberon_real_layout as lay  # noqa: E402
import temple_of_zyberon_real_parts as zp  # noqa: E402

SLUG = "temple-of-zyberon"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_zyberon_real_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED
kit.MODELS_OUT_DIR = OUT_GLB.parent  # Bắt buộc L9 trước init_blender_optix_scene()

PARTS = [
    ("base", "Bệ Sa Bàn & Sân Đại Trận Đồ Mật Mã Cổ Tự", "Obsidian Plinth & Grand Cipher-Array Courtyard",
     "Khay sa bàn 48×50 m đóng kín, sân cẩm thạch vân Carrara khảm Đại Trận Đồ Ngũ Giác – Thập Phương, 2 Đài Tinh Bàn và chuỗi Bia Mật Mã Cổ Tự.",
     "Closed 48×50 m plinth, Carrara snow courtyard inlaid with the Pentagonal–Decagonal Sealing Array, two Astrolabe Cipher Nodes and archaic rune conduits.", 0.0),
    ("fortress", "Tường Tiền Thành Cổ Tự, 4 Tháp Góc & Tháp Hậu Chẩm 10,6 m", "Rune-Inscribed Curtain Walls, Bastions & 10.6 m Rear Seal-Keep",
     "Tường tiền thành đá đen khắc ô bia văn tự cổ phát sáng, 4 tháp góc bát giác khóa cứng mặt tiền và Tháp Hậu Chẩm Phong Ấn cao 10,65 m trấn hậu.",
     "Battered black-basalt curtain walls with glowing rune stelae, four octagonal bastions and a towering 10.65 m Rear Seal-Keep anchoring the citadel.", 1.8),
    ("courtyard", "Hành Lang Chữ L & Song Điện Trấn Ấn Chóp Tháp Bậc", "Gilded-Bronze Stoas & Twin Spire-Crowned Seal-Sanctums",
     "Hai hành lang chữ L mái đồng mạ vàng khảm cổ tự (12 + 8 cột) và 2 Điện Trấn Ấn chóp tháp bậc đá đen – kim ô mang vòng phù chú hỏa đàn.",
     "Two L-shaped gilded-bronze stoas (12 + 8 columns) and two peripteral Seal-Sanctums crowned with stepped obsidian-gold spires and haloed sacred flames.", 3.5),
    ("terraces", "Thành Quách 3 Tầng Đúc Đặc Kín 360°, Trụ Vát & 4 Thang Chính", "Solid 3-Tier Rune Citadel, Buttresses & Four Axial Stairways",
     "Ba tầng thành quách T3 ⊂ T2 ⊂ T1 đúc đặc từ cốt nền bao bọc kín 360° có trụ chống vát, bia văn tự cổ ma mị, 4 thang trục chính và lan can khép kín.",
     "Three grounded monolithic citadel tiers T3 ⊂ T2 ⊂ T1 enclosing 360° with battered buttresses, glowing rune stelae, four axial stairs and full balustrades.", 5.2),
    ("mountain", "Đỉnh Tuyết Đen Tabaoki, Rừng Tùng Tuyết & Đài Đăng Kim Ô", "Mount Tabaoki Black Snow-Peak, TRELLIS Flora & Gilded Beacons",
     "Khối núi đá đen Tabaoki tấm Voronoi đóng kín phủ tuyết, 14 cây TRELLIS chuẩn hóa lộ trọn gốc cùng 6 trụ đăng bát giác và 10 đài lửa kim ô.",
     "Closed Voronoi black-basalt massif of Mount Tabaoki with snow drifts, 14 normalized TRELLIS trees with exposed roots, lantern pillars and filigree beacons.", 6.9),
    ("tholos", "Đại Đền Vòm Ngũ Giác 5 Sống Chuẩn Cột & Đá Phong Ấn", "Five-Ribbed Coaxial Golden Sanctum & Crimson Sealing Stone",
     "Đền đỉnh Zyberon trên T3: vòm vàng 5 sống gân khóa trùng khít 0,000° lên đúng 5 đầu cột cẩm thạch, bệ ngũ giác 5 thang và Đá Phong Ấn.",
     "Canonical summit Zyberon sanctum atop T3: five-ribbed golden dome locked 0.000° over the five columns, pentagonal podium and the Sealing Stone.", 8.6),
]

CLOSED_SOLIDS = (
    "A1R_tray_base", "A1R_outer_promenade", "A1R_courtyard_floor", "A1R_mountain_mass",
    "A1R_terrace_1", "A1R_terrace_2", "A1R_terrace_3",
)
STRAIGHT_ARCH = (
    "A1R_terrace_1", "A1R_terrace_2", "A1R_terrace_3",
    "A1R_stoa_L", "A1R_stoa_R",
    "A1R_shrine_LU", "A1R_shrine_RU",
    "A1R_stair_outer", "A1R_stair_c1", "A1R_stair_c2", "A1R_stair_c3",
    "A1R_fort_wall_0",
)
SUPPORT_SURFACES = (
    "A1R_outer_promenade", "A1R_planters_and_trim", "A1R_courtyard_floor",
    "A1R_terrace_1", "A1R_terrace_2", "A1R_terrace_3", "A1R_tree_ledges",
)


def build_qa_report(scene: bpy.types.Scene, ctx: zp.Ctx) -> dict:
    rep = {
        "triangles": 0,
        "unique_triangles": 0,
        "closed": {},
        "out_of_tray": [],
        "axis_aligned": {},
        "floating": [],
        "overlaps": {},
        "balustrade_height_m": zp.BALUSTRADE_H,
        "counts": dict(ctx.counts),
        "landmarks": {k: [round(float(c), 3) for c in v] for k, v in ctx.landmarks.items()},
        "stairs": dict(ctx.stairs_qa),
        "trees": ctx.trees_qa,
        "legacy_temple": dict(ctx.legacy_qa),
        "dome": dict(ctx.dome_qa),
        "citadel": dict(ctx.citadel_qa),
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
            rep["closed"][ob.name] = {
                "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
                "edges": len(bm.edges),
            }

        if bm.verts:
            tol = 2.40 if ob.name.startswith(("A1R_gold_tree_", "A1R_crimson_maple_", "A1R_snow_pine_")) else 0.08
            over = max(max(lay.X0 - v.co.x, v.co.x - lay.X1, lay.Y0 - v.co.y, v.co.y - lay.Y1) for v in bm.verts)
            if over > tol:
                rep["out_of_tray"].append({"object": ob.name, "over": round(over, 3)})

        if ob.name in STRAIGHT_ARCH:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            tot = ok = 0.0
            for e in bm.edges:
                if len(e.link_faces) == 2:
                    nz0, nz1 = abs(e.link_faces[0].normal.z), abs(e.link_faces[1].normal.z)
                    # Bỏ qua đường chéo nội bộ tam giác hóa trên cùng 1 mặt phẳng ngang
                    if nz0 > 0.92 and nz1 > 0.92:
                        continue
                d = e.verts[1].co - e.verts[0].co
                L = d.length
                if L > 1.35 and abs(d.z) < 0.01 * L:
                    tot += L
                    if min(abs(d.x), abs(d.y)) < 0.02 * L:
                        ok += L
            rep["axis_aligned"][ob.name] = round(ok / max(tot, 1e-9), 4)

        if ob.name.startswith(SUPPORT_SURFACES) and not ob.name.endswith("_facade"):
            base = len(sup_v)
            sup_v.extend(v.co.copy() for v in bm.verts)
            sup_f.extend([base + v.index for v in f.verts] for f in bm.faces)

        bm.free()

    sup_bvh = BVHTree.FromPolygons(sup_v, sup_f)

    for inst in rep["trees"]["instances"]:
        px, py, pz = inst["pos"]
        hit = sup_bvh.ray_cast(Vector((px, py, pz + 0.25)), Vector((0.0, 0.0, -1.0)), 1.5)
        gap = None if hit[0] is None else round(pz - hit[0].z, 3)
        inst["support_gap"] = 9.99 if gap is None else gap
        if gap is None or abs(gap) > 0.08:
            rep["floating"].append({"object": inst["name"], "gap": gap})

    for sk, sh in lay.SHRINES.items():
        hit = sup_bvh.ray_cast(Vector((sh["cx"], sh["cy"], sh["z0"] + 0.3)), Vector((0.0, 0.0, -1.0)), 1.2)
        gap = None if hit[0] is None else round(sh["z0"] - hit[0].z, 3)
        if gap is None or abs(gap) > 0.08:
            rep["floating"].append({"object": f"A1R_shrine_{sk}", "gap": gap})

    legacy_root = bpy.data.objects.get("A1R_legacy_temple")
    legacy_meshes = set()
    if legacy_root is not None:
        legacy_meshes = {o.name for o in legacy_root.children_recursive if o.type == "MESH"}

    def bvh_for(predicate):
        vs, fs = [], []
        for ob in scene.objects:
            if ob.type == "MESH" and predicate(ob.name):
                b0 = len(vs)
                vs.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
                ob.data.calc_loop_triangles()
                fs.extend([b0 + idx for idx in tri.vertices] for tri in ob.data.loop_triangles)
        return BVHTree.FromPolygons(vs, fs) if fs else None

    is_tree = lambda n: n.startswith(("A1R_gold_tree_", "A1R_crimson_maple_", "A1R_snow_pine_"))          # noqa: E731
    is_stair = lambda n: n.startswith("A1R_stair_")                                                        # noqa: E731
    is_stoa = lambda n: n in ("A1R_stoa_L", "A1R_stoa_R")                                                  # noqa: E731
    is_shrine = lambda n: n.startswith("A1R_shrine_")                                                      # noqa: E731
    is_t1 = lambda n: n in ("A1R_terrace_1", "A1R_terrace_1_facade")                                       # noqa: E731
    is_t2 = lambda n: n in ("A1R_terrace_2", "A1R_terrace_2_facade")                                       # noqa: E731
    is_t3 = lambda n: n in ("A1R_terrace_3", "A1R_terrace_3_facade")                                       # noqa: E731
    is_terr = lambda n: is_t1(n) or is_t2(n) or is_t3(n)                                                   # noqa: E731
    is_fort = lambda n: n.startswith(("A1R_fort_wall_", "A1R_bastion_tower_"))                             # noqa: E731
    is_mtn = lambda n: n in ("A1R_mountain_mass", "A1R_mountain_snow")                                     # noqa: E731
    is_crag = lambda n: n == "A1R_mountain_crags"                                                          # noqa: E731
    is_bal = lambda n: n == "A1R_balustrades"                                                              # noqa: E731
    is_court = lambda n: n == "A1R_courtyard_floor"                                                        # noqa: E731
    is_leg = lambda n: n in legacy_meshes                                                                  # noqa: E731

    pairs = {
        "t1_vs_t2": (lambda n: n == "A1R_terrace_1", lambda n: n == "A1R_terrace_2"),
        "t2_vs_t3": (lambda n: n == "A1R_terrace_2", lambda n: n == "A1R_terrace_3"),
        "stairs_vs_courtyard": (is_stair, is_court),
        "stairs_vs_fortress": (is_stair, is_fort),
        "stairs_vs_stoas": (is_stair, is_stoa),
        "stairs_vs_shrines": (is_stair, is_shrine),
        "stairs_vs_terraces": (is_stair, is_terr),
        "stairs_vs_balustrades": (is_stair, is_bal),
        "stairs_vs_legacy_temple": (is_stair, is_leg),
        "stoas_vs_shrines": (is_stoa, is_shrine),
        "stoas_vs_terraces": (is_stoa, is_terr),
        "stoas_vs_fortress": (is_stoa, is_fort),
        "shrines_vs_balustrades": (is_shrine, is_bal),
        "balustrades_vs_fortress": (is_bal, is_fort),
        "mountain_vs_terraces": (is_mtn, is_terr),
        "mountain_vs_legacy_temple": (is_mtn, is_leg),
        "mountain_vs_shrines": (is_mtn, is_shrine),
        "crags_vs_terraces": (is_crag, is_terr),
        "trees_vs_mountain": (is_tree, is_mtn),
        "trees_vs_crags": (is_tree, is_crag),
        "trees_vs_terraces": (is_tree, is_terr),
        "trees_vs_shrines": (is_tree, is_shrine),
    }
    for k, (pa, pb) in pairs.items():
        ta, tb = bvh_for(pa), bvh_for(pb)
        rep["overlaps"][k] = len(ta.overlap(tb)) if (ta and tb) else -1

    return rep


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("TEMPLE OF ZYBERON & TABAOKI PEAK — REAL REDO V2 (A1)")
        ctx = zp.Ctx(scene, zp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        zp.build_base_and_courtyard(ctx, empties["base"])
        zp.build_fortress_walls_and_towers(ctx, empties["fortress"])
        zp.build_stoas_and_shrines(ctx, empties["courtyard"])
        zp.build_terraces_stairs_and_balustrades(ctx, empties["terraces"])
        zp.build_mountain(ctx, empties["mountain"])
        zp.build_lanterns_and_sacred_beacons(ctx, empties["mountain"])
        zp.build_trees(ctx, empties["mountain"])
        zp.build_legacy_summit_temple(ctx, empties["tholos"])

        bpy.context.view_layer.update()
        for ob in scene.objects:
            if ob.type == "MESH":
                slots = list(ob.data.materials)
                if not slots or any(s is None for s in slots):
                    raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")

        qa = build_qa_report(scene, ctx)
        tris = qa["unique_triangles"]
        print(f"[ZYBERON_REAL_REDO_V2] objects={len(scene.objects)} unique_tris={tris} (instanced_tris={qa['triangles']}) overlaps={qa['overlaps']}")
        if tris > 600_000:
            raise RuntimeError(f"Vượt ngân sách tam giác: {tris} > 600000")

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
        print(f"=== [ZYBERON_REAL_REDO_V2] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
