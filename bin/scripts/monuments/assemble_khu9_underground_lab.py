r"""
Kịch bản Blender 5.2 dựng BẢN THẬT Tổ Hợp Phòng Thí Nghiệm Ngầm Khu 9
(Wave 4 E8-B `khu9-underground-lab`, project_id: 1933).

Cách chạy (CPU nháp JPEG sạch, 0 chạy GPU bake, 0 chạy KTX2):
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python-exit-code 1 ^
    --python "E:\Akunarch\bin\scripts\monuments\assemble_khu9_underground_lab.py" -- ^
    "E:\Akunarch\_archive\p_all\scratch\khu9_underground_lab_real_v1.glb"
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import time
from pathlib import Path

import bpy

KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
MONUMENTS_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path(r"E:\Akunarch\bin\scripts\monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import khu9_underground_lab_parts as ulp  # noqa: E402

DEFAULT_OUT = Path(r"E:\Akunarch\_archive\p_all\scratch\khu9_underground_lab_real_v1.glb")


def _parse_out_glb(argv: list[str]) -> Path:
    if "--" in argv:
        tail = [a for a in argv[argv.index("--") + 1:] if not a.startswith("-")]
        if tail:
            return Path(tail[0]).resolve()
    return DEFAULT_OUT.resolve()


def main():
    t0 = time.time()
    out_glb = _parse_out_glb(sys.argv)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    tmp_baked = Path(tempfile.mkdtemp(prefix="ul_real_tex_", dir=str(out_glb.parent)))

    try:
        print("=== STARTING BLENDER 5.2 AAA HYBRID ASSEMBLY: KHU 9 UNDERGROUND LAB — REAL SCALE (E8-B) ===")
        # BẮT BUỘC đặt `kit.MODELS_OUT_DIR = out_glb.parent` TRƯỚC `kit.init_blender_optix_scene()`
        kit.MODELS_OUT_DIR = out_glb.parent
        kit.BAKED_DIR = tmp_baked
        kit.init_blender_optix_scene("KHU 9 UNDERGROUND LAB — REAL SCALE (E8-B)")

        scene = bpy.context.scene
        ulp.build_full_underground_lab_real(scene)
        bpy.context.view_layer.update()

        meshes = [o for o in scene.objects if o.type == "MESH"]
        tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
        print(f"[KHU9-UNDERGROUND-LAB] objects={len(scene.objects)} meshes={len(meshes)} triangles={tris}")
        if tris > 600_000:
            raise RuntimeError(f"Vượt ngân sách 600.000 tam giác của bản thật: {tris}")

        bpy.ops.export_scene.gltf(
            filepath=str(out_glb),
            export_format="GLB",
            export_image_format="JPEG",
            export_jpeg_quality=88,
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
            export_yup=True,
            export_apply=False,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
        )
        sz_mb = out_glb.stat().st_size / (1024 * 1024)
        print(f"=== [KHU9-UNDERGROUND-LAB] EXPORT {out_glb} ({sz_mb:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        shutil.rmtree(tmp_baked, ignore_errors=True)


if __name__ == "__main__":
    main()
