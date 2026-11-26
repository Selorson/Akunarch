r"""
Akunarch Wave 2 (E1-B) — Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh: BẢN THẬT (64×64×48 m).
1:1 theo `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e1_eryndor_spiral_city_real_hero.jpg`.
Thiết kế & số đo: `E:\Akunarch\docs\p_all\wave2_design.md` (mục E1-B). Bộ phận dùng chung: `eryndor_spiral_city_parts.py`
(tái sử dụng CHỈ-ĐỌC `eryndor_parts.py` cho tháp đồng hồ thiên văn P0 trên đỉnh đồi tuyết).

Chạy tay: blender --background --python-exit-code 1 --python assemble_eryndor_spiral_city.py -- <out.glb>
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
import eryndor_spiral_city_parts as esp  # noqa: E402

SLUG = "eryndor-spiral-city"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akunarch_baked_eryndor_city_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED

# Luật L9: Bắt buộc đặt kit.MODELS_OUT_DIR = OUT_GLB.parent TRƯỚC kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

# 6 cụm từ dưới lên; dir = độ tách dọc (đơn vị sân khấu) khi bấm tách tầng 100%.
PARTS = [
    ("base", "Bệ Đá Vuông 64×64 m, Gờ Chỉ 2 Lớp & Rừng Thông Viền Ngoài",
     "64×64 m Square Stone Plinth, Two-Tier Cornice & Outer Snow Pines",
     "Bệ đá vuông 64×64 m cao 5 m có gờ chỉ 2 lớp, bậc thang cổng tiền sảnh và 20 cây thông phủ tuyết ở 4 góc.",
     "64×64 m stone plinth (5 m high) with two-tier cornice molding, entrance steps and 20 snow-covered corner pines.", 0.0),
    ("tier1", "Vành 1 (Ø 50 m), Cổng Vòm Chính, Kênh Băng & 3 Cầu Vòm Đá",
     "Outer Arched Ring (Ø 50 m), Main Portal, Ice Canal & 3 Stone Bridges",
     "Vành tường vòm cuốn ngoài Ø 50 m cao 6 m, cổng vòm chính, kênh băng rộng 4 m với 3 cầu vòm đá và phố khung gỗ hạ thành.",
     "Ø 50 m outer pierced arched wall, grand front portal, 4 m frozen canal spanned by 3 stone arch bridges, and lower half-timbered houses.", 1.8),
    ("tier2", "Vành 2 (Ø 34 m), Đường Dốc Xoắn Giữa & Khu Phố Trung Thành",
     "Middle Arched Ring (Ø 34 m), Mid Spiral Ramp & Mid-City Houses",
     "Vành tường vòm cuốn thứ hai Ø 34 m, đường dốc xoắn lát đá có lan can và dãy nhà gỗ mái tuyết cửa sổ vàng ấm.",
     "Ø 34 m middle arched rotunda wall, sweeping stone spiral ramp with parapets and warm-lit snow-roofed houses.", 3.6),
    ("tier3", "Vành 3 (Ø 20 m) & Khu Phố Thượng Thành Phủ Sương Muối",
     "Inner Arched Ring (Ø 20 m) & Frost-Clad Upper Quarter",
     "Vành tường vòm cuốn trong Ø 20 m nối liền đường dốc xoắn lên chân đồi đỉnh cùng thông tuyết và đèn đường sắt rèn.",
     "Ø 20 m inner arched ring linking the upper spiral ramp to the summit hill, lined with snow pines and wrought-iron lamps.", 5.4),
    ("summit_hill", "Đồi Tuyết Đỉnh & Bệ Tháp Đá Tròn (z = 22 m)",
     "Snowy Summit Hill & Circular Stone Tower Plinth (z = 22 m)",
     "Đồi đá vôi phủ sương tuyết Ø 14 m thu lên bệ tháp tròn có lan can đá tại cao độ z ≈ 21,2–22,0 m.",
     "Ø 14 m snow-draped limestone summit hill rising to a circular stone balustrade terrace at z ≈ 21.2–22.0 m.", 7.0),
    ("clocktower", "Tháp Đồng Hồ Thiên Văn Eryndor (P0, Đỉnh z ≈ 48 m)",
     "Eryndor Astronomical Clocktower (P0, Apex z ≈ 48 m)",
     "Tháp đồng hồ bazan đen và đồng thau cao 26 m ngự trị đỉnh đô thị xoáy ốc, quả cầu thiên văn vươn tới cao độ 48 m.",
     "26 m black basalt and brass astronomical clocktower crowning the spiral city, with its armillary sphere reaching z ≈ 48 m.", 8.8),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("ERYNDOR SPIRAL CITY PANORAMA — REAL SCALE (E1-B)")
        ctx = esp.Ctx(scene, esp.build_materials(), is_clockwork=False)
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        lamp_tpl = esp._build_street_lamp_template(ctx)
        esp.build_square_plinth(ctx, empties["base"])
        esp.build_tier1_and_canal(ctx, empties["tier1"], lamp_tpl)
        esp.build_tier2(ctx, empties["tier2"], lamp_tpl)
        esp.build_tier3(ctx, empties["tier3"], lamp_tpl)
        esp.build_houses_and_pines(ctx, empties["base"], empties["tier1"], empties["tier2"], empties["tier3"])
        esp.build_summit_hill_and_tower(ctx, empties["summit_hill"], empties["clocktower"], lod_ratio=0.40)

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
        print(f"[ERYNDOR-SPIRAL-CITY] objects={len(scene.objects)} triangles={tris}")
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
        print(f"=== [ERYNDOR-SPIRAL-CITY] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED and _OWN_TMP_BAKED.exists():
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


main()
