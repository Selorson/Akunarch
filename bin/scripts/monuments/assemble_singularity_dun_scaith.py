"""
Akunarch Wave 3 (E6) — Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối Dún Scáith
(`singularity-dun-scaith`): BẢN THẬT.
Đối chiếu 1:1 với `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e6_dun_scaith_real_hero.jpg`
và đặc tả `E:\\Akunarch\\docs\\p_all\\wave3_design.md` (mục E6).

Chạy tay (CPU draft):
  blender --background --python-exit-code 1 --python assemble_singularity_dun_scaith.py -- E:\\Akunarch\\_archive\\p_all\\scratch\\singularity_dun_scaith_real_v1.glb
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
import singularity_dun_scaith_parts as sds  # noqa: E402

SLUG = "singularity-dun-scaith"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_sds_real_baked_"))
    kit.BAKED_DIR = _TMP_BAKED

# Luật L9: Đặt kit.MODELS_OUT_DIR = OUT_GLB.parent TRƯỚC kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "sea_and_ship",
        "Vịnh biển bão 68×46 m, Bọt sóng trắng & Thuyền dài Celtic 5 m",
        "68×46 m Stormy Sea Base, Crashing Surf & 5 m Celtic Longship",
        "Khối biển Bắc Đại Tây Dương cuộn sóng xuyên qua hẻm vực đá bazan cùng chiến thuyền dài Celtic buồm sọc mang khiên tròn.",
        "Stormy North Atlantic sea cutaway surging through the basalt gorge alongside an empty striped-sail Celtic longship.",
        0.0,
    ),
    (
        "basalt_cliffs",
        "Hai khối đảo cột bazan lục giác (~500 cột), Thảm thạch nam tím & Thang cong 60 bậc",
        "Twin Hexagonal Basalt Cliffs (~500 Columns), Purple Heather & 60-Step Cliff Stairway",
        "Gần năm trăm cột đá bazan lục giác dựng đứng hai bên eo biển, thảm cỏ thạch nam tím bên trái và sáu mươi bậc đá uốn lượn xuống biển.",
        "Nearly five hundred hexagonal basalt columns forming twin sea cliffs, topped with purple heather turf and a 60-step curved cliffside stair.",
        2.2,
    ),
    (
        "gate_and_bridge",
        "Nhà cổng hai tháp vuông răng cưa, Cầu vòm đá 14 m & Cầu rút treo xích",
        "Twin-Tower Gatehouse, 14 m Stone Arch Bridge & Chain-Hoisted Drawbridge",
        "Nhà cổng đôi tháp vuông cổng sắt nối liền nhịp cầu vòm đá mười bốn mét và nhịp cầu rút năm mét có giá gỗ treo xích.",
        "Crenellated twin-tower gatehouse with iron portcullis linked to a 14 m stone arch bridge and a 5 m chain-hoisted drawbridge.",
        4.5,
    ),
    (
        "courtyard_and_spear",
        "Sân lễ đài, Ngọn giáo đỏ Gáe Bulg, Xoáy cổ ngữ xanh tím, 6 Lư lửa & 3 Tháp tròn",
        "Ritual Forecourt, Crimson Gáe Bulg Spear, Blue-Violet Rune Vortex, 6 Braziers & 3 Round Towers",
        "Sân thành răng cưa quy tụ bàn thờ tròn cắm ngọn giáo đỏ và xoáy cổ ngữ xanh tím ở trung tâm, sáu lư lửa cháy rực, bốn cờ đuôi nheo và ba tháp tròn mái nón.",
        "Crenellated forecourt centering on the crimson spear and blue-violet rune vortex altar, flanked by six flaming braziers, four banners, and three conical round towers.",
        6.8,
    ),
    (
        "gothic_keep",
        "Lâu đài chính cửa Gothic năm chóp nón cao 44 m",
        "44 m Five-Spire Gothic Citadel Keep",
        "Đại lâu đài đá đen mang vòm bay và năm chóp nón nhọn vươn lên đỉnh bốn mươi bốn mét giữa sương gió Xứ Bóng Tối.",
        "Dark stone Gothic citadel keep with flying buttresses and five conical slate spires soaring to forty-four meters.",
        9.0,
    ),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("SINGULARITY DUN SCAITH — REAL SCALE (E6)")
        ctx = sds.Ctx(scene, sds.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        sds.build_sea_and_longship(ctx, empties["sea_and_ship"], empties["sea_and_ship"])
        sds.build_basalt_cliffs_and_curved_stairs(ctx, empties["basalt_cliffs"], clockwork_recesses=False)
        sds.build_gatehouse_bridge_and_drawbridge(ctx, empties["gate_and_bridge"], drawbridge_raised_deg=0.0)
        sds.build_fortress_courtyard_and_keep(ctx, empties["courtyard_and_spear"], empties["gothic_keep"])

        # Kiểm định vật liệu PBR, giới hạn emission <= 0.5 (Luật L2 & Quyết định Tác giả) và ngân sách tam giác <= 600.000 (Luật L7)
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

        print(f"[SINGULARITY_DUN_SCAITH] objects={len(scene.objects)} triangles={tris}")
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
            f"=== [SINGULARITY_DUN_SCAITH] EXPORT {OUT_GLB} "
            f"({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ==="
        )
    finally:
        if _TMP_BAKED is not None and _TMP_BAKED.exists():
            shutil.rmtree(_TMP_BAKED, ignore_errors=True)


main()
