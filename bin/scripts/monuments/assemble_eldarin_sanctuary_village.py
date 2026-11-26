"""
Akunarch Wave 1 (A2) — Cao Nguyên Ánh Sáng & Thánh Thôn Cổ Thụ Eldarin (`eldarin-sanctuary-village`): BẢN THẬT.
1:1 theo `concepts/great_houses_locked_3d/concept_house_a2_eldarin_sanctuary_real_hero.jpg` (40×40×50 m).
Thiết kế & số đo: `E:\\Akunarch\\docs\\p_all\\wave1_design.md` (mục A2). Bộ phận dùng chung: `eldarin_sanctuary_village_parts.py`.

Chạy tay (CPU):
  blender --background --python-exit-code 1 --python E:\\Akunarch\\bin\\scripts\\monuments\\assemble_eldarin_sanctuary_village.py -- <out.glb>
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
import eldarin_sanctuary_village_parts as esv  # noqa: E402

SLUG = "eldarin-sanctuary-village"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())

# Luật L9: đặt kit.MODELS_OUT_DIR về thư mục xuất TRƯỚC khi gọi init_blender_optix_scene()
# và tự xoá thư mục tạm khi xong.
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix=f"akun_{SLUG}_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "cliff_water",
        "Vách đá bậc thang 3 cấp, Hồ ngọc lam & 2 Thác nước",
        "Three-Tiered Cliff, Turquoise Lake & Twin Waterfalls",
        "Khối nền đá 40×40 m có mặt cắt hồ ngọc lam ở góc trước (+X,-Y), 12 mỏm núi đá tai mèo và 2 dòng thác đổ xuống hồ.",
        "40x40 m terraced cliff with cutaway turquoise lake at the front corner, 12 craggy peaks and two cascading waterfalls.",
        0.0,
    ),
    (
        "paths_bridge",
        "Đường cuội uốn, Bậc đá cong, Cầu vòm đá & Bến thuyền",
        "Winding Cobble Path, Curved Stone Stairs, Arch Bridge & Dock",
        "Hệ đường đá cuội uốn lượn nối bến gỗ thuyền neo, 12 bậc đá cong lên cổng vòm và cầu vòm đá 1 nhịp bắc ngang thác lớn.",
        "Winding cobblestone paths linking the timber dock and rowboat, 12 curved stone steps to the portal and a single-span stone arch bridge.",
        2.0,
    ),
    (
        "village",
        "Thánh thôn 4 Nhà khung gỗ mái ngói đá, Hàng rào & Thông nhỏ",
        "Sanctuary Village Timber Houses, Fences & Pines",
        "4 ngôi nhà khung gỗ mái ngói đá (N1 lớn 2 tầng có ống khói, N2 nhỏ trước-trái, N3 giữa có ống khói, N4 sau-phải), 2 hàng rào, 6 thùng gỗ, 4 cây thông nhỏ và 6 đèn lồng.",
        "Four timber-framed slate-roofed village houses with stone chimneys, two wooden fences, six oak barrels, four small pines and six warm lanterns.",
        4.1,
    ),
    (
        "portal",
        "Bệ bậc tròn & Cổng vòm đá rêu 4 đèn lồng",
        "Stepped Dais & Mossy Stone Portal Arch",
        "Bệ đá tròn 3 cấp ở cao độ z=14 m nâng cổng vòm đá rêu cổ kính treo đèn lồng ấm.",
        "Three-stepped circular stone dais at z=14 m supporting the mossy carved portal arch.",
        6.2,
    ),
    (
        "sacred_tree",
        "Cổ thụ bạc xoắn vân ngọc & 9 Cụm tán hoa pha lê ngọc lam",
        "Twisted Silver Sacred Tree & Nine Turquoise Crystal Canopy Clusters",
        "Cổ thụ thần mộc vỏ bạc xoắn vân ngọc lam (rễ trải Ø 16 m, thân Ø 3,5 m) vươn lên đỉnh z=50 m với 9 cụm tán cầu đính hoa pha lê ngọc lam.",
        "Ancient twisted silver-bark sacred tree with sprawling 16 m roots and nine spherical foliage clusters studded with turquoise crystal flowers reaching z=50 m.",
        8.6,
    ),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("ELDARIN SANCTUARY VILLAGE — REAL SCALE (A2)")
        ctx = esv.Ctx(scene, esv.build_materials(), is_clockwork=False)
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        esv.build_cliff_and_water(ctx, empties["cliff_water"])
        esv.build_paths_bridge_and_dock(ctx, empties["paths_bridge"])
        esv.build_village_houses_and_props(ctx, empties["village"])
        esv.build_portal_arch(ctx, empties["portal"])
        esv.build_sacred_tree(ctx, empties["sacred_tree"])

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
        print(f"[ELDARIN_REAL] objects={len(scene.objects)} triangles={tris}")
        if tris > 600_000:
            raise RuntimeError(f"Vượt ngân sách tam giác Bản Thật: {tris} > 600000")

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
            f"=== [ELDARIN_REAL] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ==="
        )
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


main()
