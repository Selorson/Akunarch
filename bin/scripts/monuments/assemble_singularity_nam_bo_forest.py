r"""
Akunarch E2 — Đại Thụ Dầu Rái, Nhà Trong Vách Đá & Suối 7 Phiến Đá Sừng Nam Bộ (`singularity-nam-bo-forest`): BẢN THẬT (2026-12-05).
Đối chiếu 1:1 với `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e2_nambo_wild_cavern_real_hero.jpg` (1376 × 768).
Giữ nguyên 100% `singularity_nam_bo_forest_parts.py` cho Bản cơ khí; Bản thật dùng `singularity_nam_bo_forest_real_layout.py` & `singularity_nam_bo_forest_real_parts.py`.

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_singularity_nam_bo_forest.py -- <out.glb>
Xuất kèm `<stem>.parts.json` và `<stem>.qa.json` (bản JPEG Draco <= 600k tam giác, tuyệt đối không chạy KTX2).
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
from mathutils.bvhtree import BVHTree

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import _monument_builders as mb  # noqa: E402
import singularity_nam_bo_forest_real_layout as lay  # noqa: E402
import singularity_nam_bo_forest_real_parts as rp  # noqa: E402

SLUG = "singularity-nam-bo-forest"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_e2_real_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED

# Luật KINH_NGHIEM §3: Đặt kit.MODELS_OUT_DIR trước init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "geology_base",
        "Khối sa bàn mặt cắt trầm tích 44×34 m & Bờ đất rêu rừng",
        "44×34 m Geological Strata Cutaway Base & Mossy Forest Banks",
        "Khối địa chất đúc đặc 2-manifold lộ 4 vỉa mùn rễ cây – phù sa – đá ong – đá gốc phương Nam và bờ ghềnh rêu ẩm.",
        "Watertight 2-manifold 44×34 m cutaway base exposing four Southern geological strata with rootlets and mossy boulder banks.",
        0.0,
    ),
    (
        "stream_horn_stones",
        "Suối ngọc bích, Thác bậc tung bọt & Bảy phiến đá sừng Nam Bộ",
        "Emerald Stream, Frothy Stepped Waterfall & Seven Curved Horn Stones",
        "Dòng suối xanh ngọc trong vắt chảy từ lòng hang qua bậc thác nhỏ ra vũng cạn rải cuội, bắc ngang bằng đúng 7 phiến đá sừng đen bóng.",
        "Crystal-clear turquoise stream cascading over a frothy stepped waterfall into a pebble-strewn lagoon crossed by seven curved black basalt horn stones.",
        2.0,
    ),
    (
        "cavern_cliffs",
        "Vách đá vôi rêu phong, Hang Đá Lớn (Nhũ đá, Măng đá, Tia nắng) & 5 Đỉnh núi nền",
        "Mossy Karst Cliffs, Sunlit Sanctuary Cavern (Stalactites, Stalagmites, God-Rays) & 5 Karst Peaks",
        "Hai cánh núi đá vôi gân guốc 2-manifold khoét sâu Hang Đá Lớn có 20 nhũ đá, giếng trời nghiêng gồ ghề, 5 măng đá dạt sát vách & ổ lá khô trú ẩn tự nhiên đón 5 luồng nắng vàng ấm cùng 5 chóp núi rừng già.",
        "Watertight craggy karst cliffs housing a deep sunlit cavern with 20 stalactites, compact slanted skylight, 5 wall-side stalagmites, natural rock-and-leaf shelter, 5 golden sunbeams and five rear karst peaks.",
        4.2,
    ),
    (
        "dau_rai_tree",
        "Đại thụ Dầu Rái cổ thụ & Bộ rễ bạnh vè bám bờ đá – mép suối",
        "Monumental Ancient Dipterocarpus Tree & Gnarled Buttress Roots",
        "Cội Dầu Rái đại ngàn lệch trái cửa hang vươn tán phân tầng vượt đỉnh núi, bộ rễ bạnh vè gân guốc bám chặt bờ đá sát mép suối.",
        "Monumental Dipterocarpus alatus ancient tree rising above the karst peaks with gnarled buttress roots gripping the rocky stream bank.",
        6.4,
    ),
    (
        "tropical_flora",
        "Bụi môn tai voi lá lớn, Dương xỉ, Phong lan tím hồng, Rừng đỉnh vách & Dây leo rủ",
        "Giant Elephant-Ear Taro, Tropical Ferns, Purple-Pink Orchids, Ridge Canopy & Lianas",
        "Mười bụi môn tai voi gân sáng, mười tám bụi dương xỉ xòe tán, tám cụm phong lan tím hồng hai bờ, rừng nhiệt đới đỉnh vách và dây leo rủ.",
        "Ten giant elephant-ear taro clumps, eighteen arching fern rosettes, eight purple-pink orchid clusters, cliff-top rainforest trees and hanging lianas.",
        8.4,
    ),
]

CLOSED_SOLIDS = (
    "SNBF_soil_cutaway",
    "SNBF_karst_cliffs",
    "SNBF_cave_floor",
    "SNBF_cave_shelter_ledge",
    "SNBF_cave_leaf_bed",
    "SNBF_stream_water",
    "SNBF_upper_stream",
    "SNBF_karst_peak_0",
    "SNBF_karst_peak_1",
    "SNBF_karst_peak_2",
    "SNBF_karst_peak_3",
    "SNBF_karst_peak_4",
    "SNBF_skylight_crags",
    "SNBF_horn_stone_0",
    "SNBF_horn_stone_1",
    "SNBF_horn_stone_2",
    "SNBF_horn_stone_3",
    "SNBF_horn_stone_4",
    "SNBF_horn_stone_5",
    "SNBF_horn_stone_6",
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
        "sculpts": dict(ctx.sculpts_qa),
        "dau_rai": dict(ctx.dau_rai_qa),
        "horn_stones": dict(ctx.horn_stones_qa),
        "cavern": dict(ctx.cavern_qa),
        "flora": dict(ctx.flora_qa),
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
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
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
            max_x = max(abs(v.co.x) for v in bm.verts)
            max_y = max(abs(v.co.y) for v in bm.verts)
            is_flora = ob.name.startswith(("SNBF_canopy_tree_", "SNBF_dau_rai_", "SNBF_taro_", "SNBF_fern_", "SNBF_orchid_", "SNBF_ridge_", "SNBF_mountain_"))
            lim_x = lay.FLORA_ENVELOPE_X if is_flora else lay.SOLID_ENVELOPE_X
            lim_y = lay.FLORA_ENVELOPE_Y if is_flora else lay.SOLID_ENVELOPE_Y
            if max_x > lim_x or max_y > lim_y:
                rep["out_of_envelope"].append({"object": ob.name, "max_x": round(max_x, 3), "max_y": round(max_y, 3)})

        bm.free()

    # Kiểm >= 18 cặp BVHTree.overlap == 0 giữa các nhóm độc lập
    is_soil = lambda n: n == "SNBF_soil_cutaway"                                               # noqa: E731
    is_cliffs = lambda n: n == "SNBF_karst_cliffs"                                             # noqa: E731
    is_peaks = lambda n: n.startswith("SNBF_karst_peak_")                                      # noqa: E731
    is_water = lambda n: n == "SNBF_stream_water"                                              # noqa: E731
    is_uwater = lambda n: n == "SNBF_upper_stream"                                             # noqa: E731
    is_pebbles = lambda n: n == "SNBF_pebbles"                                                 # noqa: E731
    is_horns = lambda n: n.startswith("SNBF_horn_stone_")                                      # noqa: E731
    is_tree = lambda n: n == "SNBF_dau_rai_tree"                                               # noqa: E731
    is_roots = lambda n: n == "SNBF_dau_rai_buttress_roots"                                    # noqa: E731
    is_stalac = lambda n: n.startswith("SNBF_stalactite_")                                     # noqa: E731
    is_stalag = lambda n: n.startswith("SNBF_stalagmite_")                                     # noqa: E731
    is_cfloor = lambda n: n == "SNBF_cave_floor"                                               # noqa: E731
    is_canopy = lambda n: n.startswith("SNBF_canopy_tree_")                                    # noqa: E731
    is_taro = lambda n: n.startswith("SNBF_taro_clump_")                                       # noqa: E731
    is_fern = lambda n: n.startswith("SNBF_fern_clump_")                                       # noqa: E731
    is_orchid = lambda n: n.startswith("SNBF_orchid_cluster_")                                 # noqa: E731

    pairs = {
        "karst_cliffs_vs_soil_cutaway": (is_cliffs, is_soil),
        "karst_cliffs_vs_stream_water": (is_cliffs, is_water),
        "karst_cliffs_vs_upper_stream": (is_cliffs, is_uwater),
        "karst_cliffs_vs_horn_stones": (is_cliffs, is_horns),
        "karst_cliffs_vs_dau_rai_tree": (is_cliffs, is_tree),
        "horn_stones_vs_soil_cutaway": (is_horns, is_soil),
        "horn_stones_vs_pebbles": (is_horns, is_pebbles),
        "horn_stones_vs_dau_rai_tree": (is_horns, is_tree),
        "horn_stones_vs_buttress_roots": (is_horns, is_roots),
        "horn_stones_vs_taro": (is_horns, is_taro),
        "horn_stones_vs_ferns": (is_horns, is_fern),
        "horn_stones_vs_orchids": (is_horns, is_orchid),
        "pebbles_vs_soil_cutaway": (is_pebbles, is_soil),
        "dau_rai_tree_vs_stream_water": (is_tree, is_water),
        "buttress_roots_vs_stream_water": (is_roots, is_water),
        "stalactites_vs_cave_floor": (is_stalac, is_cfloor),
        "stalactites_vs_stalagmites": (is_stalac, is_stalag),
        "stalagmites_vs_stream_water": (is_stalag, is_water),
        "karst_peaks_vs_stream_water": (is_peaks, is_water),
        "canopy_trees_vs_stream_water": (is_canopy, is_water),
    }

    # Kiểm thêm từng cặp kề nhau trong 7 phiến đá sừng (0 chồng lấn nhau!)
    for i in range(6):
        pairs[f"horn_stone_{i}_vs_{i+1}"] = (
            lambda n, k=i: n == f"SNBF_horn_stone_{k}",
            lambda n, k=i + 1: n == f"SNBF_horn_stone_{k}",
        )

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
        scene, t0 = kit.init_blender_optix_scene("SINGULARITY NAM BO FOREST — REAL REDO (E2)")
        ctx = rp.Ctx(scene, rp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        rp.build_geology_base_and_banks(ctx, empties["geology_base"])
        rp.build_ancient_dau_rai_tree(ctx, empties["dau_rai_tree"])
        rp.build_karst_cliffs_cavern_and_peaks(ctx, empties["cavern_cliffs"])
        rp.build_stream_waterfall_and_horn_stones(ctx, empties["stream_horn_stones"])
        rp.build_tropical_flora_canopy_and_vines(ctx, empties["tropical_flora"])
        bpy.context.view_layer.update()

        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            slots = list(ob.data.materials)
            if not slots or any(s is None for s in slots):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
            if len(ob.data.uv_layers) < 1:
                raise RuntimeError(f"Mesh '{ob.name}' thiếu lớp UV")
            for mat in slots:
                if mat.use_nodes:
                    for nd in mat.node_tree.nodes:
                        if nd.type == "BSDF_PRINCIPLED":
                            em = float(nd.inputs["Emission Strength"].default_value)
                            if em > 0.5001:
                                raise RuntimeError(f"Vật liệu '{mat.name}' vượt giới hạn Emission Strength: {em} > 0.5")

        qa = build_qa_report(scene, ctx)
        print(
            f"[SINGULARITY_NAM_BO_FOREST_REDO] objects={len(scene.objects)} "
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
        print(f"=== [SINGULARITY_NAM_BO_FOREST_REDO] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
