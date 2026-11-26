r"""
Akunarch Wave 1 (A3) — Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda: BẢN THẬT (36x36x30 m).
1:1 theo `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a3_behadona_nilanda_real_hero.jpg`.
Thiết kế & số đo: E:\\Akunarch\\docs\\p_all\\wave1_design.md (mục A3). Bộ phận dùng chung: behadona_nilanda_parts.py.

Chạy tay: blender --background --python-exit-code 1 --python assemble_behadona_nilanda.py -- <out.glb>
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
import behadona_nilanda_parts as bp  # noqa: E402

SLUG = "behadona-nilanda"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akunarch_baked_behadona_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED

# Luật L9: Bắt buộc đặt kit.MODELS_OUT_DIR = OUT_GLB.parent TRƯỚC kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

# 6 cụm từ dưới lên; dir = độ tách dọc (đơn vị sân khấu) khi bấm tách tầng 100%.
PARTS = [
    ("base", "Đế Sa Bàn, Gờ Đá & 40 Trụ Lục Giác", "Diorama Base, Craggy Cliffs & 40 Hex Pillars",
     "Đế sa bàn 36×36 m với vách đá tai mèo phủ rêu xanh và hàng 40 trụ lục giác thép tán đinh viền ngoài.",
     "36×36 m diorama base with mossy craggy cliffs and 40 perimeter riveted hexagonal steel pillars.", 0.0),
    ("bridge_docks", "Cầu Vòm Đá, Đường Lát, Nhà Thủy Tạ & Bến Gỗ", "Stone Arch Bridge, Cobble Paths, Pavilion & Wooden Docks",
     "Cầu vòm đá rêu nhịp 6 m bắc qua sông Behadona, đường đá cuội uốn lượn, nhà thủy tạ ngói lưu ly, hai bến thuyền gỗ và 8 đèn đá cổ 4 tầng.",
     "6 m mossy stone arch bridge over the Behadona River, winding cobblestone paths, glazed-tile ferry pavilion, twin wooden docks and 8 four-tier stone lanterns.", 1.6),
    ("foliage_boat", "Dòng Sông Ngọc, Thuyền Rồng & Rừng Phong Đỏ Nilanda", "Jade River, Dragon Canopy Boat & Red Maple Forest",
     "Khúc sông Behadona nước ngọc bích vờn sương mù, thuyền mui gỗ đầu rồng không người neo giữa dòng và 15 cây phong đỏ Nilanda tán tròn.",
     "Jade-green Behadona River wreathed in mist, an unmanned dragon-prow wooden canopy boat mid-stream, and 15 round-crowned crimson Nilanda maples.", 3.0),
    ("plinth", "Bệ Đá Rêu 2 Cấp, 8 Phù Điêu & Bậc Thang Đôi", "Two-Tier Mossy Plinth, 8 Medallions & Split Staircase",
     "Bệ đá xanh 2 cấp (12,4×12,4 m và 11×11 m) khảm 8 phù điêu tròn trên vách đứng, lan can đá chạm trổ và bậc thang chính tách đôi tại chiếu nghỉ.",
     "Two-tier bluestone plinth (12.4×12.4 m and 11×11 m) with 8 round relief medallions, carved stone balustrades and a split main staircase.", 4.5),
    ("pagoda_lower", "Thân Dưới Bảo Tháp (Tầng Trệt & Lầu 1)", "Pagoda Lower Body (Ground & First Upper Floor)",
     "Tầng trệt 10×10 m cột gỗ lim cửa vòm gỗ chạm, lầu 1 rộng 8×8 m với 4 khung cửa sổ tròn cổ điển.",
     "10×10 m ironwood ground floor with arched portals and an 8×8 m first upper floor featuring 4 circular lattice windows.", 6.2),
    ("pagoda_crown", "Thân Trên, 4 Tầng Mái Lưu Ly, 12 Đèn Lồng & Chóp Hồ Lô", "Upper Floor, 4 Glazed Roof Tiers, 12 Lanterns & Gourd Spire",
     "Lầu 2 rộng 6×6 m với 4 cửa sổ tròn, 4 tầng mái ngói lưu ly xanh 4 đao cong vút treo 12 đèn lồng gỗ và chóp đỉnh hồ lô đồng thau vươn tới 30 m.",
     "6×6 m second upper floor with 4 circular windows, 4 cyan glazed roof tiers with sweeping upturned eaves, 12 hanging lanterns and a 30 m brass gourd spire.", 8.0),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("BEHADONA RIVER, MISTY FERRY & NILANDA MAPLE FOREST — REAL SCALE (A3)")
        ctx = bp.Ctx(scene, bp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        bp.build_diorama_base_and_hex_pillars(ctx, empties["base"])
        bp.build_bridge_paths_and_docks(ctx, empties["bridge_docks"])
        bp.build_river_boat_and_maples(ctx, empties["foliage_boat"])
        bp.build_plinth_and_stairs(ctx, empties["plinth"])
        bp.build_pagoda_lower_body(ctx, empties["pagoda_lower"])
        bp.build_pagoda_upper_and_roofs(ctx, empties["pagoda_crown"], empties["pagoda_lower"])

        # Gắn mái nhà thủy tạ về nhóm bridge_docks để khi tách tầng đi cùng nhà thủy tạ
        pav_roof = bpy.data.objects.get("BN_pavilion_roof")
        if pav_roof is not None:
            pav_roof.parent = empties["bridge_docks"]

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
        print(f"[BEHADONA-NILANDA] objects={len(scene.objects)} triangles={tris}")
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
        print(f"=== [BEHADONA-NILANDA] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED and _OWN_TMP_BAKED.exists():
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


main()
