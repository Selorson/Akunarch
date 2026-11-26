"""
Dựng BẢN THẬT Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge
(E7 `singularity-stonehenge-avalon`, Ø 72 m × cao 34 m) theo `concept_house_e7_stonehenge_avalon_real_hero.jpg`.

Chạy:
  blender --background --python assemble_singularity_stonehenge_avalon.py -- <out.glb>
"""

from __future__ import annotations

import atexit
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

import singularity_stonehenge_avalon_parts as sp  # noqa: E402

kit = sp.kit

PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-stonehenge-avalon\clockwork")
DEFAULT_OUT = PROJ_DIR / "_master" / "singularity-stonehenge-avalon.glb"
OUT_GLB = Path(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else DEFAULT_OUT

# Luật bắt buộc: đặt kit.MODELS_OUT_DIR TRƯỚC kit.init_blender_optix_scene() và tự xoá thư mục bake tạm
kit.MODELS_OUT_DIR = OUT_GLB.parent
_OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_stonehenge_avalon_real_"))
kit.BAKED_DIR = _OWN_TMP_BAKED
atexit.register(lambda: shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True))


def build_all(scene) -> tuple[sp.Ctx, list[dict]]:
    ctx = sp.Ctx(scene=scene, mats=sp.build_materials())
    manifest = []

    steps = [
        ("part_base_and_runes", "Đĩa đế Ø 72 m, gò cỏ & 2 vòng cổ ngữ phát sáng", sp.build_base_and_rune_rings),
        ("part_stonehenge_circle", "Vòng cự thạch Stonehenge Ø 30 m (14 trụ sarsen & 6 đá ngang cong)", sp.build_stonehenge_circle),
        ("part_avalon_oak_and_chest", "Đại thụ sồi Avalon cao 24 m & rương bát giác tinh thể lam", lambda c, g: sp.build_avalon_oak_and_chest(c, g, articulated_chest=False)),
        ("part_celtic_village", "Ngôi làng pháp sư Celtic (3 nhà tròn mái nón, 2 nhà chữ nhật, lán, giếng, xe kéo)", sp.build_celtic_village),
        ("part_glass_dome", "Vòm kính bán cầu mỏng Ø 68 m cao 32 m", sp.build_glass_dome),
    ]
    for pid, label_vi, fn in steps:
        grp = sp.group(ctx, pid)
        fn(ctx, grp)
        manifest.append({"id": pid, "label_vi": label_vi})
    return ctx, manifest


def main() -> None:
    t0 = time.time()
    try:
        OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
        scene, t0 = kit.init_blender_optix_scene("SINGULARITY STONEHENGE AVALON — REAL SCALE (E7)")
        _, manifest = build_all(scene)

        bpy.context.view_layer.update()
        meshes = [o for o in scene.objects if o.type == "MESH"]
        tris = 0
        for o in meshes:
            slots = list(o.data.materials)
            if not slots or any(s is None for s in slots):
                raise RuntimeError(f"Mesh '{o.name}' thiếu vật liệu PBR")
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
        if tris > 600_000:
            raise RuntimeError(f"Vượt ngân sách 600.000 tam giác: {tris}")
        print(f"[STONEHENGE_AVALON_REAL] objects={len(scene.objects)} triangles={tris}")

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
        OUT_GLB.with_suffix(".parts.json").write_text(
            json.dumps({"slug": "singularity-stonehenge-avalon", "parts": manifest}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(
            f"=== [STONEHENGE_AVALON_REAL] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
