r"""Dựng BẢN THẬT Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan`) đối chiếu 1:1 với
`E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e4a_kalyan_forge_real_hero.jpg` (1376 × 768).

Bảo toàn nguyên vẹn 100% `singularity_ganges_kalyan_parts.py` cho Bản Cơ Khí (`test_singularity_ganges_kalyan_mechanism*.py`);
Bản thật dùng `singularity_ganges_kalyan_real_layout.py` & `singularity_ganges_kalyan_real_parts.py`.

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_singularity_ganges_kalyan.py -- <out.glb>
Xuất kèm `<stem>.parts.json` và `<stem>.qa.json` (JPEG + Draco, <= 600k tam giác, tuyệt đối không chạy KTX2).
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
import singularity_ganges_kalyan_real_layout as lay  # noqa: E402
import singularity_ganges_kalyan_real_parts as rp  # noqa: E402

SLUG = "singularity-ganges-kalyan"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_e4a_real_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED

# Bắt buộc đặt kit.MODELS_OUT_DIR trước init_blender_optix_scene() (KINH_NGHIEM §3)
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "embankment",
        "Bệ Đất Bồi Kè Đá Ven Sông Hằng, Bến Nước Rải Sỏi & Sân Phiến Đá Sa Thạch",
        "Alluvial Ganges Embankment, Mossy Stone Retaining Walls, Pebbled River & Sandstone Courtyard",
        "Bệ đất bồi phù sa đúc đặc 2-manifold kết hợp kè đá hộc cổ rêu phong, dải nước sông Hằng trong trẻo rải sỏi cuội và mặt sân lát phiến đá sa thạch.",
        "Watertight 2-manifold alluvial earth embankment with mossy stone retaining corners, clear pebbled Ganges river channel and sandstone flagstone courtyard.",
        0.0,
    ),
    (
        "boat_trough",
        "Thuyền Gỗ Nan Hai Đầu Nhọn, Hai Cầu Thang Đá & Bể Đá Nước Tôi Thép",
        "Clinker Wooden River Boat, Twin Stone Staircases & Rectangular Stone Quench Trough",
        "Thuyền gỗ nan hai đầu nhọn buộc dây neo sát bến (0 nhân vật), 2 cầu thang bậc đá sa thạch (8 bậc trái, 6 bậc phải) và bể đá chữ nhật đựng nước tôi thép.",
        "Double-ended clinker wooden river boat moored by rope, 8-step left and 6-step right sandstone staircases, and carved stone quench trough.",
        1.8,
    ),
    (
        "sheds",
        "Nhà Xưởng Chữ L Nối Liền, Ổ Rơm Góc Ngủ & Mái Tranh Đắp Đất Xơ Xác",
        "Unified L-Shaped Mud Workshop, Corner Straw Sleeping Pallet & Weathered Mud-Thatch Roof",
        "Ngôi nhà chữ L nối liền 1 khối khung cột gỗ chống xiên, góc trong trải ổ rơm ngủ mộc mạc, mái tranh trát bùn đất xơ xác có đôi chỗ lủng lộ mè tre.",
        "Single connected L-shaped timber-and-mud house with a rustic corner straw sleeping bed and weathered mud-daubed thatch roof with worn holes exposing bamboo laths.",
        3.8,
    ),
    (
        "forge_props",
        "Lò Bùn Đất Quay Sang Đe, Đe Sắt Gốc Gỗ, Búa Ngoài Sân & Nông Cụ Dao Rựa",
        "Mud-Plastered Furnace Facing Anvil, Stump Anvil, Courtyard Hammers & Village Farm Tools",
        "Lò bầu trét kín bùn đất quay cửa lửa sang trái về phía đe sắt chính, búa tạ & búa tay ngoài sân, 1 đe phụ nhỏ cùng cuốc, liềm, mai và dao rựa dân dã.",
        "Mud-plastered clay furnace facing left toward the main stump anvil, courtyard sledgehammers, single small shed anvil, hoes, sickles, spades and village billhooks.",
        5.8,
    ),
    (
        "tamarind_tree",
        "Đại Thụ Me Cổ Thụ Thân Xoắn Rễ Bạnh Tỏa Tán Che Rợp Xưởng Rèn",
        "Ancient Gnarled Tamarind Tree with Buttress Roots & Spreading Compound Canopy",
        "Cây me cổ thụ thân xoắn gân guốc rễ bạnh lớn bám giữa sân đá, vươn cành tỏa tán lá kép xanh mướt che rợp hai mái nhà tranh.",
        "Ancient gnarled tamarind tree with wide buttress roots anchored on the courtyard stone, spreading its compound green canopy above both thatched roofs.",
        8.2,
    ),
]

CLOSED_SOLIDS = (
    "SGK_embankment_solid",
    "SGK_river_water",
    "SGK_wooden_boat_hull",
    "SGK_quench_trough",
    "SGK_courtyard_paving",
    "SGK_ukku_hearth",
    "SGK_ukku_dome",
    "SGK_shed_L_plinth",
    "SGK_shed_R_plinth",
    "SGK_thatch_roof",
)


def _bvh_from_objects(scene: bpy.types.Scene, predicate) -> BVHTree | None:
    vs, fs = [], []
    for ob in scene.objects:
        if ob.type == "MESH" and predicate(ob.name):
            b0 = len(vs)
            mw = ob.matrix_world
            vs.extend(mw @ v.co for v in ob.data.vertices)
            ob.data.calc_loop_triangles()
            fs.extend([b0 + idx for idx in tri.vertices] for tri in ob.data.loop_triangles)
    return BVHTree.FromPolygons(vs, fs) if fs else None


def build_qa_report(scene: bpy.types.Scene, ctx: rp.Ctx) -> dict:
    wg_info = lay.validate_walk_graph()
    rep = {
        "triangles": 0,
        "unique_triangles": 0,
        "roof_holes": ctx.roof_holes_count,
        "closed": {},
        "out_of_envelope": [],
        "sculpts": dict(ctx.sculpts_qa),
        "overlaps": {},
        "traffic": {
            "walk_connected": wg_info["connected"],
            "walk_nodes": wg_info["node_count"],
            "walk_edges": wg_info["edge_count"],
            "blocked_mouths": [],
        },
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
            rep["closed"][ob.name] = {
                "open_edges": sum(1 for e in bm.edges if len(e.link_faces) == 1),
                "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
                "edges": len(bm.edges),
            }

        if bm.verts:
            max_xy = max(max(abs(v.co.x), abs(v.co.y)) for v in bm.verts)
            if max_xy > lay.ENVELOPE_HALF_XY:
                rep["out_of_envelope"].append({"object": ob.name, "max_xy": round(max_xy, 3)})

        bm.free()

    # Kiểm raycast ngang ở cao độ thắt lưng (z + 0.55 m) tại miệng 2 cầu thang và lối vào 2 gian xưởng
    obstacle_bvh = _bvh_from_objects(
        scene,
        lambda n: n in ("SGK_quench_trough", "SGK_ukku_dome") or n.startswith("SGK_shed_L_post_") or n.startswith("SGK_shed_R_post_") or n.startswith("SGK_retaining_stone_"),
    )
    if obstacle_bvh is not None:
        mouth_checks = (
            ("stair_left_top", Vector((-2.95, lay.Y_RETAINING - 0.35, lay.Z_COURT + 0.55)), Vector((-2.95, lay.Y_RETAINING + 0.55, lay.Z_COURT + 0.55))),
            ("stair_right_top", Vector((6.20, lay.Y_RETAINING - 0.35, lay.Z_COURT + 0.55)), Vector((6.20, lay.Y_RETAINING + 0.55, lay.Z_COURT + 0.55))),
            ("shed_left_entry", Vector((-3.55, -1.45, lay.Z_SHED + 0.65)), Vector((-4.85, -1.45, lay.Z_SHED + 0.65))),
            ("shed_right_entry", Vector((4.15, 2.15, lay.Z_SHED + 0.65)), Vector((4.15, 3.45, lay.Z_SHED + 0.65))),
        )
        for mname, p0, p1 in mouth_checks:
            dv = p1 - p0
            hit = obstacle_bvh.ray_cast(p0, dv.normalized(), dv.length)
            if hit[0] is not None:
                rep["traffic"]["blocked_mouths"].append(mname)

    # Kiểm 15 cặp BVHTree.overlap == 0 giữa thuyền, bờ/bậc/kè/cuội, bể tôi thép, cây me, mái tranh, nhà xưởng, đe & lò Wootz!
    is_boat = lambda n: n == "SGK_wooden_boat_hull" or n.startswith("SGK_wooden_boat_seat_") or n.startswith("SGK_boat_rib_")  # noqa: E731
    is_embank = lambda n: n == "SGK_embankment_solid"                                          # noqa: E731
    is_stairs = lambda n: n.startswith("SGK_stair_left_") or n.startswith("SGK_stair_right_") or n == "SGK_mooring_stone_quay"  # noqa: E731
    is_rstones = lambda n: n.startswith("SGK_retaining_stone_") or n.startswith("SGK_river_pebble_")  # noqa: E731
    is_trough = lambda n: n == "SGK_quench_trough"                                             # noqa: E731
    is_tree = lambda n: n == "SGK_tamarind_tree"                                               # noqa: E731
    is_roof = lambda n: n == "SGK_thatch_roof" or n.startswith("SGK_batten_") or n.startswith("SGK_roof_mud_patch_")  # noqa: E731
    is_shed_frame = lambda n: n.startswith("SGK_shed_L_post_") or n.startswith("SGK_shed_R_post_") or n.endswith("_wall")  # noqa: E731
    is_anvil = lambda n: n == "SGK_anvil_stump"                                                # noqa: E731
    is_furnace = lambda n: n in ("SGK_ukku_hearth", "SGK_ukku_dome")                           # noqa: E731
    is_racks = lambda n: n.startswith("SGK_tool_rack_")                                        # noqa: E731
    is_posts = lambda n: n.startswith("SGK_shed_L_post_") or n.startswith("SGK_shed_R_post_")  # noqa: E731

    pairs = {
        "boat_vs_embankment": (is_boat, is_embank),
        "boat_vs_stairs": (is_boat, is_stairs),
        "boat_vs_retaining_and_pebbles": (is_boat, is_rstones),
        "boat_vs_quench_trough": (is_boat, is_trough),
        "quench_trough_vs_stairs": (is_trough, is_stairs),
        "tamarind_tree_vs_thatch_roof": (is_tree, is_roof),
        "tamarind_tree_vs_shed_frames": (is_tree, is_shed_frame),
        "tamarind_tree_vs_anvil_stump": (is_tree, is_anvil),
        "tamarind_tree_vs_furnace": (is_tree, is_furnace),
        "anvil_stump_vs_furnace": (is_anvil, is_furnace),
        "anvil_stump_vs_shed_frames": (is_anvil, is_shed_frame),
        "furnace_vs_shed_frames": (is_furnace, is_shed_frame),
        "furnace_vs_thatch_roof": (is_furnace, is_roof),
        "furnace_vs_quench_trough": (is_furnace, is_trough),
        "tool_racks_vs_shed_posts": (is_racks, is_posts),
    }

    for k, (pa, pb) in pairs.items():
        ta, tb = _bvh_from_objects(scene, pa), _bvh_from_objects(scene, pb)
        cnt = len(ta.overlap(tb)) if (ta and tb) else 0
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
                        hit_names.append(f"{oa.name}<->{ob_item.name}({len(ba.overlap(bb))})")
            print(f"[OVERLAP_DETAIL] {k} ({cnt}): {hit_names[:12]}")

    return rep


def main() -> None:
    try:
        scene, t0 = kit.init_blender_optix_scene("SINGULARITY GANGES KALYAN — REAL REDO (E4-A)")
        ctx = rp.Ctx(scene=scene, mats=rp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        rp.build_embankment_river_and_courtyard(ctx, empties["embankment"])
        rp.build_boat_stairs_and_trough(ctx, empties["boat_trough"])
        rp.build_forge_sheds_and_thatch(ctx, empties["sheds"])
        rp.build_furnace_weapons_and_props(ctx, empties["forge_props"])
        rp.build_tree_and_main_anvil(ctx, empties["forge_props"], empties["tamarind_tree"])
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
            f"[GANGES_KALYAN_REDO] objects={len(scene.objects)} "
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
        print(f"=== [GANGES_KALYAN_REDO] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
