"""
Akunarch Wave 1 (A4) — Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới (`crescent-ward-altar`): BẢN THẬT.
Đối chiếu 1:1 với `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_a4_crescent_moon_sea_real_hero.jpg`
và đặc tả `E:\\Akunarch\\docs\\p_all\\wave1_design.md` (mục A4).

Chạy tay (CPU draft):
  blender --background --python-exit-code 1 --python assemble_crescent_ward_altar.py -- E:\\Akunarch\\_archive\\p_all\\scratch\\crescent_ward_altar_real_v1.glb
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
import crescent_ward_altar_parts as cwa  # noqa: E402

SLUG = "crescent-ward-altar"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_cwa_real_baked_"))
    kit.BAKED_DIR = _TMP_BAKED

# Luật L5: Đặt kit.MODELS_OUT_DIR = OUT_GLB.parent TRƯỚC kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "seabed",
        "Đĩa đáy ngầm & Mặt nước ngọc bích",
        "Submerged Seabed & Jade Water Cutaway",
        "Đĩa đáy tròn Ø 44 m lộ tầng đá trầm tích, mặt cắt nước ngọc bích trong vắt và 6 khối đá ngầm dưới lòng hồ.",
        "Circular Ø 44 m sedimentary seabed disc, jade-green cutaway water block, and six submerged reef boulders.",
        0.0,
    ),
    (
        "cliff",
        "Vách đá trăng lưỡi liềm, 4 thác nước & Hang vòm",
        "Crescent Cliff, Four Waterfalls & Cave Arch",
        "Vách núi đá phân tầng ôm vòng cung 240° cao 16 m bên trái-sau và mỏm đá 6 m bên phải, 4 thác nước trắng xóa cùng cầu thang treo dẫn vào cửa hang vòm.",
        "Terraced crescent cliff rising 16 m along a 240° arc with a 6 m right headland, four white waterfalls, and a cliffside stair leading into an arched cave.",
        1.8,
    ),
    (
        "rings",
        "Ba vòng kết giới ngoài, Cầu vòm & Thuyền gỗ",
        "Three Outer Ward Rings, Arched Bridge & Wooden Boat",
        "Ba vòng kết giới đồng tâm Ø 30 m, Ø 24 m và Ø 18 m có hành lang cột âm, dải rune ngọc lam, 2 cầu thang chéo xuống bến thuyền gỗ mui cong và cầu đá vòm.",
        "Three concentric ward rings (Ø 30 m, Ø 24 m, Ø 18 m) with recessed colonnades, cyan rune bands, diagonal stairs to a canopy boat dock, and an arched stone bridge.",
        3.4,
    ),
    (
        "vortex",
        "Vòng kết giới thứ 4 & Hồ xoáy bát giác",
        "Fourth Ward Ring & Octagonal Vortex Basin",
        "Bậc bát giác trung tâm Ø 8–9 m bao quanh miệng hồ xoáy 8 bậc xoắn đồng tâm hút nước xuống vực ngầm.",
        "Central octagonal fourth ring (Ø 8–9 m) framing an eight-stepped spiral vortex basin drawing water into the depths.",
        4.9,
    ),
    (
        "obelisks",
        "Cặp trụ thẳng, Sừng đá khắc rune & Bia đá trăng lưỡi liềm",
        "Rune Pillars, Curved Rune Horns & Crescent Stele",
        "Hai trụ đá thẳng vát nhọn cao 8 m, hai sừng đá cong khắc rune ngọc lam cao 9 m uốn vào tâm hồ, và bia đá cổ đỉnh trăng lưỡi liềm cao 9,5 m.",
        "Two 8 m tapered rune pillars, two 9 m inward-curving rune-carved stone horns, and a 9.5 m ancient crescent-crowned stele.",
        6.5,
    ),
    (
        "pines",
        "Rừng thông cổ thụ trên sống núi",
        "Ancient Dark-Green Cliff Pines",
        "Mười lăm cây thông cổ thụ tán xanh thẫm bám dọc sống vách đá trăng lưỡi liềm và mỏm đá đối diện.",
        "Fifteen dark-green ancient pines crowning the crescent cliff ridge and opposite headland.",
        8.0,
    ),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("CRESCENT WARD ALTAR — REAL SCALE (A4)")
        ctx = cwa.Ctx(scene, cwa.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        cwa.build_seabed_and_water(ctx, empties["seabed"])
        cwa.build_crescent_cliff(ctx, empties["cliff"])
        cwa.build_ward_rings(ctx, empties["rings"])
        cwa.build_stairs_and_bridges(ctx, empties["rings"])
        cwa.build_boat(ctx, empties["rings"])
        cwa.build_vortex_basin(ctx, empties["vortex"])
        cwa.build_obelisks_horns_and_stele(ctx, empties["obelisks"])
        cwa.build_pines(ctx, empties["pines"])

        # Kiểm định vật liệu PBR, giới hạn emission <= 0.5 (Luật L2) và ngân sách tam giác <= 600.000 (Luật L7)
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
                                raise RuntimeError(f"Vật liệu '{mat.name}' vượt giới hạn Emission Strength L2: {em} > 0.5")
            ob.data.calc_loop_triangles()
            tris += len(ob.data.loop_triangles)

        print(f"[CRESCENT_WARD_ALTAR] objects={len(scene.objects)} triangles={tris}")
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
            f"=== [CRESCENT_WARD_ALTAR] EXPORT {OUT_GLB} "
            f"({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ==="
        )
    finally:
        if _TMP_BAKED is not None and _TMP_BAKED.exists():
            shutil.rmtree(_TMP_BAKED, ignore_errors=True)


main()
