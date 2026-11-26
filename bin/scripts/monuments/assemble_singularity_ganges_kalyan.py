"""
Dựng BẢN THẬT Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan`, ~17×13×16 m) theo `concept_house_e4a_kalyan_forge_real_hero.jpg`.

Chạy:
  blender --background --python assemble_singularity_ganges_kalyan.py -- <out.glb>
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

for _p in (
    r"E:\Akunarch\bin\scripts\monuments",
    r"E:\Tools-3D\scripts\archived_selorson_monuments",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import singularity_ganges_kalyan_parts as kp  # noqa: E402

PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-ganges-kalyan\clockwork")
DEFAULT_OUT = PROJ_DIR / "_master" / "singularity-ganges-kalyan.glb"
OUT_GLB = Path(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else DEFAULT_OUT

# Luật bắt buộc: đặt kit.MODELS_OUT_DIR TRƯỚC kit.init_blender_optix_scene() và tự xoá thư mục bake tạm
kit.MODELS_OUT_DIR = OUT_GLB.parent
_OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_ganges_kalyan_real_"))
kit.BAKED_DIR = _OWN_TMP_BAKED
atexit.register(lambda: shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True))


def build_all(scene) -> tuple[kp.Ctx, list[dict]]:
    ctx = kp.Ctx(scene=scene, mats=kp.build_materials())
    parts = [
        ("part_embankment", "Nền đất 17×13 m, kè đá xếp, bến sông & 2 cầu thang 8/6 bậc", kp.build_embankment_stairs_and_river),
        ("part_boat_trough", "Thuyền gỗ 4,5 m trống không người, dây buộc & máng tôi đá", kp.build_boat_and_quench_trough),
        ("part_sheds", "Hai lán xưởng rèn chữ L tường đất sét nứt & mái tranh", kp.build_forge_sheds),
        ("part_forge_props", "Đe trên gốc cây, lò Ukku vòm đất, 4 giá binh khí & 14 vò đất", kp.build_furnace_anvil_and_props),
        ("part_tamarind_tree", "Cây me cổ thụ thân xoắn cao 14 m, tán rộng Ø 16 m", kp.build_tamarind_tree),
    ]
    manifest = []
    for pid, label_vi, fn in parts:
        grp = kp.group(ctx, pid)
        fn(ctx, grp)
        manifest.append({"id": pid, "label_vi": label_vi})
    return ctx, manifest


def main() -> None:
    t0 = time.time()
    try:
        OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
        scene, t0 = kit.init_blender_optix_scene("SINGULARITY GANGES KALYAN — REAL SCALE (E4-A)")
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
        print(f"[GANGES_KALYAN_REAL] objects={len(scene.objects)} triangles={tris}")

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
            json.dumps({"slug": "singularity-ganges-kalyan", "parts": manifest}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(
            f"=== [GANGES_KALYAN_REAL] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
