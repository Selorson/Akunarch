"""
Akunarch Wave 2 (E2) — Đại Thụ Dầu Rái, Lòng Hang Vách Đá & Suối 7 Phiến Đá Sừng Nam Bộ
(`singularity-nam-bo-forest`): BẢN THẬT.
Đối chiếu 1:1 với `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e2_nambo_wild_cavern_real_hero.jpg`
và đặc tả `E:\\Akunarch\\docs\\p_all\\wave2_design.md` (mục E2).

Chạy tay (CPU draft):
  blender --background --python-exit-code 1 --python assemble_singularity_nam_bo_forest.py -- E:\\Akunarch\\_archive\\p_all\\scratch\\singularity_nam_bo_forest_real_v1.glb
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

import bpy

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import _aaa_monument_kit as kit  # noqa: E402
import _monument_builders as mb  # noqa: E402
import singularity_nam_bo_forest_parts as snbf  # noqa: E402

SLUG = "singularity-nam-bo-forest"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_snbf_real_baked_"))
    kit.BAKED_DIR = _TMP_BAKED

# Luật L9: Đặt kit.MODELS_OUT_DIR = OUT_GLB.parent TRƯỚC kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "geology_base",
        "Khối sa bàn mặt cắt trầm tích 44×34 m & Bờ đất rêu rừng",
        "44×34 m Geological Strata Cutaway Base & Mossy Forest Banks",
        "Khối địa chất cắt lớp dày 4 m lộ vỉa đất phù sa – đá ong phương Nam và thảm rêu ẩm bao bọc lòng suối đầu nguồn.",
        "Four-meter-thick geological cutaway base exposing Southern alluvial and laterite strata beneath mossy rainforest banks.",
        0.0,
    ),
    (
        "stream_horn_stones",
        "Suối ngọc bích, Thác bậc 1,2 m & Bảy phiến đá sừng đen",
        "Emerald Stream, 1.2 m Stepped Waterfall & Seven Curved Horn Stones",
        "Dòng suối trong vắt đổ qua ghềnh thác bậc 1,2 m rải cuội trơn, bắc ngang bằng bảy phiến đá sừng bazan đen nhẵn cong vểnh.",
        "Crystal-clear turquoise stream cascading down a 1.2 m rocky waterfall over river pebbles, crossed by seven curved black basalt horn stones.",
        2.0,
    ),
    (
        "cavern_cliffs",
        "Vách đá vôi rêu, Lòng hang sàn phẳng bậc đá, 14 Nhũ đá & 4 Đỉnh núi nền",
        "Mossy Karst Cliffs, Stepped Flat Cavern, 14 Stalactites & 4 Karst Peaks",
        "Vách đá vôi cao 18 m khoét vòm hang rộng 12 m có sàn đá phẳng ấm áp cùng bậc đá tự nhiên, 14 nhũ đá rủ và 4 ngọn núi đá vôi cao 32 m.",
        "Eighteen-meter mossy karst cliffs housing a 12 m arched cavern with a flat stone floor, natural steps, 14 stalactites, and four 32 m rear karst peaks.",
        4.2,
    ),
    (
        "dau_rai_tree",
        "Đại thụ Dầu Rái cổ thụ cao 30 m & Bộ rễ bạnh Ø 9 m",
        "30 m Ancient Dipterocarpus Tree & 9 m Buttress Roots",
        "Cội dầu rái đại ngàn vươn cao 30 m tỏa tán lá xanh thẫm Ø 20 m, bộ rễ bạnh khổng lồ Ø 9 m bám chặt bờ suối trước cửa hang.",
        "Monumental 30 m Dipterocarpus alatus ancient tree spreading a 20 m emerald canopy above 9 m buttress roots gripping the stream bank.",
        6.4,
    ),
    (
        "tropical_flora",
        "Thảm ráy lá to, Dương xỉ, Phong lan tím, Cây rừng nền & Dây leo rủ",
        "Giant Taro, Ferns, Purple Orchids, Canopy Trees & Hanging Lianas",
        "Ba mươi bụi ráy lá tim, dương xỉ và phong lan tím rừng già kết hợp mười hai cây tán xanh cùng hai mươi hai dây leo buông rủ.",
        "Thirty lush clusters of elephant-ear taro, ferns, and purple wild orchids paired with twelve jungle canopy trees and twenty-two hanging lianas.",
        8.4,
    ),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("SINGULARITY NAM BO FOREST — REAL SCALE (E2)")
        ctx = snbf.Ctx(scene, snbf.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        snbf.build_cutaway_base_and_banks(ctx, empties["geology_base"])
        snbf.build_stream_waterfall_and_horn_stones(ctx, empties["stream_horn_stones"])
        snbf.build_karst_cliffs_and_cavern(ctx, empties["cavern_cliffs"], faceted_riveted=False)
        snbf.build_ancient_dau_rai_tree(ctx, empties["dau_rai_tree"])
        snbf.build_tropical_flora_canopy_and_vines(ctx, empties["tropical_flora"])

        # Kiểm định vật liệu PBR, giới hạn emission <= 0.5 (Luật L2/L4) và ngân sách tam giác <= 600.000 (Luật L7)
        bpy.context.view_layer.update()
        tris = 0
        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            slots = list(ob.data.materials)
            if not slots or any(s is None for s in slots):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
            for mat in slots:
                if mat.use_nodes:
                    for nd in mat.node_tree.nodes:
                        if nd.type == "BSDF_PRINCIPLED":
                            em = float(nd.inputs["Emission Strength"].default_value)
                            if em > 0.5001:
                                raise RuntimeError(f"Vật liệu '{mat.name}' vượt giới hạn Emission Strength: {em} > 0.5")
            ob.data.calc_loop_triangles()
            tris += len(ob.data.loop_triangles)

        print(f"[SINGULARITY_NAM_BO_FOREST] objects={len(scene.objects)} triangles={tris}")
        if tris > 600_000:
            raise RuntimeError(f"Vượt ngân sách tam giác Bản thật: {tris} > 600000")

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
            {
                "id": f"part_{pid}",
                "name_vi": vi,
                "name_en": en,
                "summary_vi": svi,
                "summary_en": sen,
                "dir": [0, d, 0],
            }
            for pid, vi, en, svi, sen, d in PARTS
        ]
        OUT_GLB.with_suffix(".parts.json").write_text(
            json.dumps(parts_json, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(
            f"=== [SINGULARITY_NAM_BO_FOREST] EXPORT {OUT_GLB} "
            f"({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ==="
        )
    finally:
        if _TMP_BAKED is not None and _TMP_BAKED.exists():
            shutil.rmtree(_TMP_BAKED, ignore_errors=True)


main()
