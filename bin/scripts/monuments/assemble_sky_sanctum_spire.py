"""
Akunarch Wave 2 (A5) — Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi (`sky-sanctum-spire`): BẢN THẬT.
Đối chiếu 1:1 với `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_a5_sky_archipelago_real_hero.jpg`
và đặc tả `E:\\Akunarch\\docs\\p_all\\wave2_design.md` (mục A5).

Chạy tay (CPU draft):
  blender --background --python-exit-code 1 --python assemble_sky_sanctum_spire.py -- E:\\Akunarch\\_archive\\p_all\\scratch\\sky_sanctum_spire_real_v1.glb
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
import sky_sanctum_spire_parts as sss  # noqa: E402

SLUG = "sky-sanctum-spire"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_sss_real_baked_"))
    kit.BAKED_DIR = _TMP_BAKED

# Luật L5: Đặt kit.MODELS_OUT_DIR = OUT_GLB.parent TRƯỚC kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "main_island",
        "Đảo chính chóp ngược, Mây nổi & Sàn 4 Obelisk",
        "Inverted Main Floating Island, Clouds & Four-Obelisk Plaza",
        "Khối đảo đá chóp ngược Ø 21 m sâu 17 m phủ thảm cỏ xanh, 6 cụm mây bồng bềnh, bậc thềm tròn Ø 11 m và 4 cột đá obelisk canh giữ bốn phương.",
        "Inverted craggy Ø 21 m floating island plunging 17 m into six drifting cloud clusters, topped by a circular dais and four corner obelisks.",
        0.0,
    ),
    (
        "satellites",
        "Ba đảo vệ tinh & Cổ thụ Bonsai lá ngà",
        "Three Satellite Floating Islands & Ivory Bonsais",
        "Ba đảo đá lơ lửng ở ba hướng lệch cao độ, mỗi đảo nâng một mỏm đá rêu phong và một cội bonsai cổ thụ tán lá trắng ngà.",
        "Three satellite floating islands at staggered elevations, each crowned with a mossy crag and an ancient ivory-leaved bonsai tree.",
        2.0,
    ),
    (
        "bridges",
        "Ba cầu đá xích treo & Cầu cạn bến 4 nhịp vòm",
        "Three Chain-Hung Stone Bridges & Four-Arch Viaduct Pier",
        "Ba nhịp cầu vòm đá có bậc thang cùng 6 sợi xích sắt treo nối ra đảo vệ tinh, và bậc thang trước dẫn xuống cầu cạn bến tàu 4 nhịp vòm.",
        "Three stepped stone arch bridges with six catenary chains linking the satellite islands, plus front stairs descending to a four-arch viaduct pier.",
        3.6,
    ),
    (
        "airship",
        "Phi thuyền gỗ buồm cánh neo bến",
        "Moored Winged Wooden Airship",
        "Phi thuyền gỗ hai cột buồm tam giác mang đôi cánh màng căng gió neo đậu yên bình bên cầu cạn bến mây.",
        "Empty two-masted wooden airship with triangular sails and lateral membrane wings moored beside the sky pier.",
        5.0,
    ),
    (
        "tower",
        "Tháp bát giác trắng 2 tầng & Nắp loe viền đồng",
        "Two-Tier White Octagonal Tower & Flared Brass Crown",
        "Tháp đá trắng bát giác cao 15 m nẹp 8 trụ góc và 3 đai đồng vàng, mở cửa gỗ vòm nhọn cùng 16 ô cửa sổ lancet có song.",
        "Fifteen-meter white octagonal tower framed by eight brass pilasters, three cornice bands, a pointed wooden portal, and sixteen lancet windows.",
        6.6,
    ),
    (
        "armillary",
        "Hỗn thiên nghi 5 vòng & Tinh thể sao bảy cánh",
        "Five-Ring Armillary Sphere & Seven-Pointed Prismatic Crystal",
        "Hỗn thiên nghi bằng đồng đường kính 9,7 m gồm vành chân trời, 5 vòng xoay lồng nhau, mũi tên thiên cực và viên tinh thể sao bảy cánh sắc cầu vồng ở tâm.",
        "A 9.7 m brass armillary sphere with five nested rings, a polar arrow, and a central seven-pointed rainbow crystal.",
        8.4,
    ),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("SKY SANCTUM SPIRE — REAL SCALE (A5)")
        ctx = sss.Ctx(scene, sss.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        sss.build_islands_and_clouds(ctx, empties["main_island"], empties["satellites"])
        sss.build_plaza_and_obelisks(ctx, empties["main_island"])
        sss.build_bridges_dock_and_airship(ctx, empties["bridges"], empties["airship"])
        sss.build_octagonal_tower(ctx, empties["tower"])
        sss.build_armillary_and_crystal(ctx, empties["armillary"])

        # Kiểm định vật liệu PBR, giới hạn emission <= 0.6 (Luật L4) và ngân sách tam giác <= 600.000 (Luật L7)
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
                            if em > 0.6001:
                                raise RuntimeError(f"Vật liệu '{mat.name}' vượt giới hạn Emission Strength L4: {em} > 0.6")
            ob.data.calc_loop_triangles()
            tris += len(ob.data.loop_triangles)

        print(f"[SKY_SANCTUM_SPIRE] objects={len(scene.objects)} triangles={tris}")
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
            f"=== [SKY_SANCTUM_SPIRE] EXPORT {OUT_GLB} "
            f"({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ==="
        )
    finally:
        if _TMP_BAKED is not None and _TMP_BAKED.exists():
            shutil.rmtree(_TMP_BAKED, ignore_errors=True)


main()
