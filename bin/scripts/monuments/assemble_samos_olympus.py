"""
Akunarch Wave 3 (E5) — Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus: BẢN THẬT (Ø 60 m, cao 64 m).
1:1 theo `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e5_olympus_samos_real_hero.jpg`.
Thiết kế & số đo: `E:\\Akunarch\\docs\\p_all\\wave3_design.md` (mục E5). Bộ phận dùng chung: `singularity_samos_olympus_parts.py`.

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_samos_olympus.py -- --out <out.glb>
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
import singularity_samos_olympus_parts as sp  # noqa: E402

SLUG = "singularity-samos-olympus"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_samos_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED
# Bắt buộc L9: đặt kit.MODELS_OUT_DIR trước kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    ("sea_cliff", "Bệ nước lục giác Ø 60 m, Vách cẩm thạch 40 m, 6 Thác & Thuyền Trireme", "Hexagonal Aegean Sea Base, 40 m Marble Cliff, 6 Waterfalls & Empty Trireme",
     "Bệ biển lục giác Ø 60 m khắc diềm vàng Hy Lạp, núi vách đá cẩm thạch trắng Pentelic cao 40 m, 6 dòng thác ngọc lam và thuyền gỗ Trireme 14 m trống.",
     "60 m hexagonal Aegean sea basin with golden Greek-key trim, 40 m faceted Pentelic marble cliffs, six turquoise waterfalls and an empty 14 m wooden trireme.", 0.0),
    ("exedra", "Exedra vòng cột chữ U Ø 23 m, Sàn khảm Mặt Trời 16 tia & Đài phun", "U-Shaped Exedra Colonnade, 16-Ray Sunburst Mosaic & Fountain",
     "Quảng trường bán nguyệt Ø 23 m lát cẩm thạch khảm Mặt Trời Helios 16 tia, 26 cột rãnh Hy Lạp cổ điển và đài phun Ø 4 m gắn tượng thần vàng vô danh.",
     "23 m semicircular plaza inlaid with a 16-ray gilded Helios sunburst mosaic, 26 fluted classical columns and a 4 m projecting fountain with an anonymous golden deity.", 2.2),
    ("rotunda", "Rotunda trái Ø 9 m cửa vòm cuốn & Vòm bạc", "Left Pierced-Arch Rotunda & Ribbed Silver Dome",
     "Đền tròn Ø 9 m bên cánh trái với hệ vòm cuốn xuyên thủng 2 tầng và mái vòm bạc có sườn nổi.",
     "9 m circular tholos on the left terrace featuring a two-tier pierced round-arch drum and a ribbed silver dome.", 4.4),
    ("stairs_olive", "Hai cầu thang lớn, 10 Lư lửa đồng & Cây ô liu cổ thụ hoa tím", "Grand Stairways, 10 Bronze Fire Braziers & Purple-Blossom Olive Tree",
     "Thang lớn giữa và thang phải dài kèm 10 lư đồng ba chân rực lửa vàng ấm, dẫn lên bệ tròn Ø 6 m khắc vân chìa khoá Hy Lạp nâng cây ô liu cổ thụ hoa tím.",
     "Central and long right marble stairways lined with ten bronze tripod fire braziers, ascending to a 6 m Greek-key pedestal crowned by an ancient purple-blossom olive tree.", 6.6),
    ("grand_temple", "Đại điện Peristyle 18 × 28 m, Phù điêu trán tường & Vòm Vàng Ø 10 m", "Summit Peristyle Temple, Pediment Relief & 10 m Golden Dome",
     "Đại điện đỉnh núi 18 × 28 m với 32 cột rãnh cao 9 m, phù điêu trán tường tam giác mạ vàng, 3 tượng thần vàng vô danh và vòm đồng mạ vàng Ø 10 m vươn tới z ≈ 64 m.",
     "18 × 28 m summit peripteral temple with 32 nine-meter fluted columns, gilded triangular pediment relief, three anonymous golden statues and a 10 m coffered golden dome reaching z ≈ 64 m.", 9.0),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("SAMOS ACADEMY & OLYMPUS GOLDEN PANTHEON — REAL SCALE (E5)")
        ctx = sp.Ctx(scene, sp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        sp.build_hex_sea_base(ctx, empties["sea_cliff"])
        sp.build_marble_cliff(ctx, empties["sea_cliff"])
        sp.build_waterfalls_and_trireme(ctx, empties["sea_cliff"], clockwork_mode=False)
        sp.build_exedra_and_fountain(ctx, empties["exedra"])
        sp.build_left_rotunda(ctx, empties["rotunda"])
        sp.build_stairs_braziers_and_olive(ctx, empties["stairs_olive"], clockwork_mode=False)
        sp.build_grand_temple(ctx, empties["grand_temple"], clockwork_mode=False)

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
        print(f"[SINGULARITY_SAMOS_OLYMPUS] objects={len(scene.objects)} triangles={tris}")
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
        print(f"=== [SINGULARITY_SAMOS_OLYMPUS] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
