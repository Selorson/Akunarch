r"""
Akunarch Wave 3 (E4-B) — Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà: BẢN THẬT (56×56×72 m).
1:1 theo `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e4b_meru_sanctuary_real_hero.jpg`.
Thiết kế & số đo: `E:\Akunarch\docs\p_all\wave3_design.md` (mục E4-B). Bộ phận dùng chung: `singularity_mount_meru_parts.py`.

Chống spoil nghiêm ngặt (L2, L4 & E4-B):
  - Tuyệt đối KHÔNG chư thần Deva, KHÔNG ngai sen đá, KHÔNG Diệt Thần Tiễn, KHÔNG Đá Vàng, KHÔNG mây sấm sét vàng, KHÔNG nhân vật/binh khí.

Chạy tay: blender --background --python-exit-code 1 --python assemble_singularity_mount_meru.py -- <out.glb>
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
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as mb  # noqa: E402
import _aaa_monument_kit as kit  # noqa: E402
import singularity_mount_meru_parts as mmp  # noqa: E402

SLUG = "singularity-mount-meru"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akunarch_baked_mount_meru_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED

# Luật L9: Bắt buộc đặt kit.MODELS_OUT_DIR = OUT_GLB.parent TRƯỚC kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

# 6 cụm từ dưới lên; dir = độ tách dọc (đơn vị sân khấu) khi bấm tách tầng 100%.
PARTS = [
    ("mountain", "Quần Phong Tuyết Sơn Meru (56×56 m, Đỉnh Sau z = 70 m)",
     "Mount Meru Multi-Peak Snow Massif (56×56 m, Rear Peak z = 70 m)",
     "Khối núi tuyết Himalaya 56×56 m nhiều đỉnh vách đá lộ sắc cạnh, đỉnh tuyết phía sau vươn cao 70 m.",
     "56×56 m multi-peak Himalayan snow massif with exposed slate cliffs and a 70 m rear snow peak.", 0.0),
    ("zigzag_stairs", "Cầu Thang Đá Zíc Zắc 4 Đoạn & 3 Chiếu Nghỉ (Rộng 2,4 m)",
     "Four-Flight Zig-Zag Stone Staircase & 3 Landings (2.4 m Wide)",
     "Hệ cầu thang đá chạm 4 đoạn zíc zắc và 3 chiếu nghỉ có lan can dẫn từ chân núi lên miếu thấp, cụm đền trái và cung điện đỉnh.",
     "Four-flight zig-zag carved stone staircase with 3 landings ascending from the mountain foot to all three temple terraces.", 1.8),
    ("lower_shrine", "Miếu Thấp Trước-Phải (z = 18 m, 1 Shikhara & 1 Mandapa)",
     "Front-Right Lower Shrine (z = 18 m, 1 Shikhara & 1 Mandapa)",
     "Miếu sa thạch vàng ở cao độ z = 18 m bên sườn trước-phải gồm bệ chạm vedika, tiền đường Mandapa và tháp Shikhara cao 6 m.",
     "Golden sandstone shrine on the front-right crag at z = 18 m with vedika plinth, Mandapa porch and 6 m Shikhara spire.", 3.6),
    ("left_cluster", "Cụm Đền Bậc Trái (12×9 m, z = 30 m, 4 Shikhara)",
     "Left Terraced Temple Cluster (12×9 m, z = 30 m, 4 Shikharas)",
     "Quần thể đền sa thạch vàng 12×9 m trên vai núi trái tại cao độ z = 30 m gồm 4 tháp Shikhara, 2 đình Chhatri, 1 Mandapa và 2 vòm Amalaka.",
     "12×9 m golden sandstone temple terrace on the left shoulder at z = 30 m with 4 Shikharas, 2 Chhatris, 1 Mandapa and 2 Amalaka domes.", 5.4),
    ("summit_palace_base", "Bệ Cung Điện Đỉnh, Tiền Đường Mandapa & 6 Đình Chhatri (z = 48 m)",
     "Summit Palace Plinth, Mandapa Halls & 6 Chhatri Pavilions (z = 48 m)",
     "Bệ đá sa thạch vàng 24×18 m ở cao độ z = 48 m cùng 2 tiền đường Mandapa cột chạm, 6 đình vòm Chhatri và 3 vòm khía múi Amalaka.",
     "24×18 m golden sandstone summit terrace at z = 48 m featuring 2 pillared Mandapa halls, 6 Chhatri pavilions and 3 ribbed Amalaka domes.", 7.2),
    ("summit_palace_crown", "Quần Tháp Shikhara Thượng Điện Nagara (Đỉnh Chính z = 72 m)",
     "Nagara Upper Sanctum Shikhara Crown (Grand Spire z = 72 m)",
     "Hậu cung nâng cao cùng đại tháp Shikhara Nagara chính vươn tới z = 72 m và 6 tháp Shikhara phụ bao quanh.",
     "Elevated sanctum podium crowned by the grand Nagara Shikhara spire reaching z = 72 m and 6 flanking Shikharas.", 9.2),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("SINGULARITY MOUNT MERU & VEDIC PALACE — REAL SCALE (E4-B)")
        ctx = mmp.Ctx(scene, mmp.build_materials(), is_clockwork=False)
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        mmp.build_meru_mountain(ctx, empties["mountain"])
        mmp.build_zigzag_staircase(ctx, empties["zigzag_stairs"])
        mmp.build_all_temples(
            ctx,
            parent_palace=empties["summit_palace_base"],
            parent_left_cluster=empties["left_cluster"],
            parent_lower_shrine=empties["lower_shrine"],
            parent_palace_crown=empties["summit_palace_crown"],
        )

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
        print(f"[SINGULARITY-MOUNT-MERU] objects={len(scene.objects)} triangles={tris}")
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
        print(f"=== [SINGULARITY-MOUNT-MERU] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED and _OWN_TMP_BAKED.exists():
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


main()
