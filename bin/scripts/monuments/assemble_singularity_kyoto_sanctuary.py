"""
Akunarch E3 — Đền Thần Đạo Ngoại Ô Kyoto Của Miyamoto Okita: BẢN THẬT v3 (28×28×24 m, Claude 2026-11-16).
Khớp góc hero `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e3_kyoto_shrine_real_hero.jpg`.
Thiết kế & số đo: `E:\\Akunarch\\docs\\e3_pilot\\kyoto_v3_design.md`. Bộ phận: `singularity_kyoto_sanctuary_real_parts.py`
(bản cơ khí vẫn dùng `singularity_kyoto_sanctuary_parts.py`, không đụng).

Chạy nháp CPU (cờ --allow-missing-sculpts thay chi tiết TRELLIS chưa có bằng khối tạm, chỉ dùng cho nháp):
  blender --background --python-exit-code 1 --python assemble_singularity_kyoto_sanctuary.py -- [--allow-missing-sculpts] <out.glb>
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
import singularity_kyoto_sanctuary_real_parts as kp  # noqa: E402

SLUG = "singularity-kyoto-sanctuary"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_kyoto_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED
# Bắt buộc L9: đặt kit.MODELS_OUT_DIR trước kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    ("base", "Tường kè đá xếp, Lớp đất cắt & Cầu thang 15 bậc", "Ishigaki Retaining Walls, Geological Cutaway & 15-Step Stair",
     "Sa bàn 28×28 m với lớp đất cắt 3 vỉa dày 3,2 m, tường kè đá đa giác và đá khối rêu phong, sân sỏi trên z=5 m, sân lát đá phiến và bậc đá 15 bậc.",
     "28×28 m diorama with a three-layer 3.2 m earth cutaway, moss-clad polygonal and ashlar ishigaki walls, gravel court at z=5 m, flagstone plaza and 15-step stair.", 0.0),
    ("river", "Sông Kamo, Cầu cong đỏ & Thuyền mui gỗ trống", "Kamo Stream, Curved Vermilion Bridge & Empty Canopy Boat",
     "Dòng nước ngọc lam rộng 5 m dọc bờ phải-trước cùng cầu gỗ cong sơn son thếp vàng và thuyền mui gỗ mộc neo trống.",
     "5 m turquoise stream along the front-right bank spanned by a vermilion arched bridge with an empty wooden canopy skiff.", 1.8),
    ("torii", "Cổng Torii đỏ, Dây Shimenawa & Đèn đá Tōrō", "Vermilion Torii Gate, Shimenawa Rope & Stone Tōrō Lanterns",
     "Cổng Torii myōjin sơn son cao 7,2 m treo dây bện shimenawa có 4 tua giấy shide và 1 tua rơm, cùng 3 cây đèn đá tōrō dẫn lối.",
     "7.2 m vermilion myōjin torii hung with a twisted shimenawa rope, four shide paper streamers and one straw tassel, with three stone tōrō lanterns.", 3.6),
    ("haiden", "Bái điện Irimoya-Karahafu, Chōzuya & Lầu chuông", "Irimoya-Karahafu Haiden, Chōzuya & Temple Belfry",
     "Bái điện 12,9×9,6 m quay mặt ra sông, cột đen đai vàng, sàn engawa, shoji và chiếu tatami, mái ngói irimoya có đầu hồi chidori và hiên karahafu viền vàng cao tới z=18,2 m; nhà rửa tay chōzuya tre và lầu chuông váy gỗ.",
     "12.9×9.6 m worship hall facing the river with black gold-banded pillars, engawa deck, shoji and tatami, under a tiled irimoya roof with a chidori gable and gilded karahafu porch reaching z=18.2 m; bamboo chōzuya and hakama belfry.", 5.4),
    ("pagoda", "Đồi rêu sau, Tháp 5 tầng, Phong đỏ & Rừng trúc", "Mossy Rear Hill, Five-Tier Pagoda, Crimson Maple & Bamboo Groves",
     "Đồi rêu sau đỉnh tròn có mỏm đá, tháp 5 tầng đứng trên gò đất chóp đồng sorin vươn tới z≈24 m, cây phong đỏ cổ thụ ôm mỏm đá và 3 khóm trúc.",
     "A round-topped mossy rear hill with rocky crags, the five-tier pagoda standing on its earthen mound with a bronze sorin spire to z≈24 m, an ancient red maple gripping its rock and three bamboo groves.", 7.2),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("KYOTO SUBURBAN SHINTO SANCTUARY — REAL SCALE (E3)")
        ctx = kp.Ctx(scene, kp.build_materials(), allow_missing_sculpts="--allow-missing-sculpts" in sys.argv)
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        kp.build_base(ctx, empties["base"])
        kp.build_river(ctx, empties["river"])
        kp.build_torii_and_toro(ctx, empties["torii"])
        kp.build_shrine(ctx, empties["haiden"])
        kp.build_hill_pagoda_flora(ctx, empties["pagoda"])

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
        print(f"[SINGULARITY_KYOTO_SANCTUARY] objects={len(scene.objects)} triangles={tris}")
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
        print(f"=== [SINGULARITY_KYOTO_SANCTUARY] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
