"""
Akunarch Wave 1 (A1) — Đại Quần Thể Đền Ngũ Giác Zyberon & Đỉnh Tuyết Đen Tabaoki: BẢN THẬT (42×42×24 m).
1:1 theo `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_a1_zyberon_tabaoki_complex_real_hero.jpg`.
Thiết kế & số đo: `E:\\Akunarch\\docs\\p_all\\wave1_design.md` (mục A1). Bộ phận dùng chung: `temple_of_zyberon_parts.py`.

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_temple_of_zyberon.py -- <out.glb>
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
import temple_of_zyberon_parts as zp  # noqa: E402

SLUG = "temple-of-zyberon"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_zyberon_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED
# Bắt buộc L9: đặt kit.MODELS_OUT_DIR trước kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    ("base", "Bệ sa bàn & Sân cẩm thạch khảm vàng", "Diorama Plinth & Gold-Inlaid Marble Courtyard",
     "Bệ đá bazan đen 42×42 m viền dải khảm vàng chữ X, mặt sân lát đá cẩm thạch phủ tuyết và 4 đường khảm vàng chéo.",
     "42×42 m black basalt plinth with gold X-lattice inlays, snow-dusted marble courtyard and four diagonal gold paths.", 0.0),
    ("fortress", "Tường thành ngũ giác, 5 tháp góc & Cầu thang ngoài", "Pentagonal Wall, 5 Corner Towers & Grand Entrance Stair",
     "Tường ngoài ngũ giác bán kính 17 m có ô cột âm, 5 tháp góc tròn lỗ châu mai cao 7,5 m và cầu thang chính phía trước-trái.",
     "17 m radius pentagonal fortress wall with recessed arcades, five 7.5 m crenellated round corner towers and the outer entrance stair.", 1.8),
    ("courtyard", "Hành lang cột chữ L & 4 Điện lửa", "L-Shaped Classical Colonnades & Four Fire Shrines",
     "Hai hành lang cột cổ điển chữ L (trái 12 cột, phải 8 cột) mái phẳng viền vàng cùng 4 điện vuông 4 trụ có lư lửa trên nóc.",
     "Two L-shaped classical colonnades (12 left, 8 right columns) with gilded flat roofs and four 4-pillar fire shrines.", 3.4),
    ("terraces", "Nền bậc 3 tầng & 5 Cầu thang trục", "Three Stepped Terraces & Five Axial Stairs",
     "Ba tầng nền đá đen cột ốp tựa lưng vào núi Tabaoki cùng 5 cầu thang trục chính và chéo.",
     "Three stepped black-basalt terraces with engaged pilasters backed against Mount Tabaoki, linked by five axial and diagonal stairs.", 5.0),
    ("mountain", "Đỉnh tuyết đen Tabaoki & Rừng thông tuyết", "Black Snow-Peak Tabaoki & Snow-Laden Pines",
     "Khối núi đá đen Tabaoki phủ tuyết cao 20 m ở góc sau-phải cùng 6 cây thông tuyết dáng tầng, 6 cây thu vàng/đỏ và 26 lư đồng.",
     "20 m snow-draped black basalt peak of Tabaoki in the rear-right with six tiered snow pines, six autumn trees and 26 bronze braziers.", 6.6),
    ("tholos", "Đền Zyberon vòm vàng & Đá phong ấn", "Golden-Domed Zyberon Sanctum & Sealing Stone",
     "Đền Zyberon gốc trên đỉnh T3: bệ ngũ giác 5 cầu thang, hàng cột cẩm thạch đầu vàng, vòm vàng, 5 lư lửa và khối đá phong ấn.",
     "The original Zyberon sanctum atop T3: pentagonal podium with five stairs, gold-capped marble colonnade, golden dome, five braziers and the sealing stone.", 8.2),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("TEMPLE OF ZYBERON & TABAOKI PEAK — REAL SCALE (A1)")
        ctx = zp.Ctx(scene, zp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        zp.build_base_plinth(ctx, empties["base"])
        zp.build_pentagon_wall_and_towers(ctx, empties["fortress"])
        zp.build_outer_stair(ctx, empties["fortress"])
        zp.build_colonnades(ctx, empties["courtyard"])
        zp.build_fire_shrines(ctx, empties["courtyard"])
        zp.build_terraces_and_stairs(ctx, empties["terraces"])
        zp.build_mountain(ctx, empties["mountain"])
        zp.build_sculpt_props(ctx, empties["mountain"])
        zp.build_legacy_temple(ctx, empties["tholos"])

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
        print(f"[TEMPLE_OF_ZYBERON] objects={len(scene.objects)} triangles={tris}")
        if tris > 600_000:
            raise RuntimeError(f"Vượt ngân sách tam giác: {tris} > 600000")

        OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=str(OUT_GLB), export_format="GLB", use_visible=True, export_yup=True, export_apply=True,
            export_texcoords=True, export_normals=True, export_tangents=False, export_materials="EXPORT",
            export_image_format="JPEG", export_jpeg_quality=92,
            export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
            export_draco_position_quantization=14, export_draco_normal_quantization=10, export_draco_texcoord_quantization=12,
        )
        parts_json = [
            {"id": f"part_{pid}", "name_vi": vi, "name_en": en, "summary_vi": svi, "summary_en": sen, "dir": [0, d, 0]}
            for pid, vi, en, svi, sen, d in PARTS
        ]
        OUT_GLB.with_suffix(".parts.json").write_text(json.dumps(parts_json, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"=== [TEMPLE_OF_ZYBERON] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
