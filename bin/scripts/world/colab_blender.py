"""Phần chạy BÊN TRONG Blender cho chế độ render Thế Giới Mở trên Trạm Mây Colab (colab_render_plan.md).

--task deps   (máy nhà, chỉ CPU, chỉ đọc): liệt kê mọi tệp ngoài mà akunalia_world.blend cần (cache nhà link,
              texture Poly Haven, tex1k...) để colab_pack.py đóng gói. Không render, không lưu .blend.
  blender -b --factory-startup E:\\Akunarch\\world\\akunalia_world.blend --python colab_blender.py -- --task deps --out deps.json
--task probe  (Colab): render 1 khung Eevee 64×64 trên cảnh trống, ghi GPU thật đang vẽ (NVIDIA hay llvmpipe).
  blender -b --factory-startup [--gpu-backend vulkan] --python colab_blender.py -- --task probe --out probe.json
--task render (Colab): nắn đường dẫn tệp về gốc gói (--root), dừng nếu còn thiếu tệp, rồi gọi render_world_draft
              (hoặc render_world_views với --script views); các cờ còn lại chuyển thẳng cho script đó.
  blender -b <root>/Akunarch/world/akunalia_world.blend --python colab_blender.py -- --task render --root <root> --out <dir> ...
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_world_blend import args  # noqa: E402

WIN_ABS = re.compile(r"^[A-Za-z]:[\\/](.*)$")


def task_deps(out: Path):
    absolute = sorted(set(bpy.utils.blend_paths(absolute=True, packed=False, local=False)))
    raw = sorted(set(bpy.utils.blend_paths(absolute=False, packed=False, local=False)))
    rep = {
        "blend": bpy.data.filepath,
        "files": absolute,
        "stored_absolute": [p for p in raw if not p.startswith("//")],  # sẽ phải nắn trên Colab
        "libraries": [bpy.path.abspath(lib.filepath) for lib in bpy.data.libraries],
        "missing": [p for p in absolute if not os.path.exists(p)],
    }
    out.write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"[DEPS] files={len(absolute)} stored_absolute={len(rep['stored_absolute'])} missing={len(rep['missing'])}", flush=True)


def task_probe(out: Path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_cube_add()
    bpy.ops.object.light_add(type="SUN")
    bpy.ops.object.camera_add(location=(4, -4, 3), rotation=(1.1, 0, 0.8))
    scene.camera = bpy.context.object
    ids = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = next(e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in ids)
    scene.render.resolution_x = scene.render.resolution_y = 64
    scene.render.filepath = str(out.with_suffix(".png"))
    rep = {"engine": scene.render.engine, "ok": False}
    try:
        bpy.ops.render.render(write_still=True)
        import gpu

        rep.update(ok=True, vendor=gpu.platform.vendor_get(), renderer=gpu.platform.renderer_get(), version=gpu.platform.version_get())
        if hasattr(gpu.platform, "backend_type_get"):
            rep["backend"] = gpu.platform.backend_type_get()
    except Exception as e:  # noqa: BLE001 — probe phải luôn ghi kết quả để job chọn backend khác
        rep["error"] = repr(e)
    out.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("[PROBE]", json.dumps(rep), flush=True)


def fixed_path(raw: str, root: Path, lib=None) -> str | None:
    """Đường dẫn dùng được trên Colab cho 1 tệp; None nếu đã đúng sẵn, "" nếu không tìm ra."""
    if os.path.exists(bpy.path.abspath(raw, library=lib)):
        return None
    cands = []
    if raw.startswith("//"):  # tương đối lưu từ Windows: //..\..\Tools-3D\...
        cands.append(bpy.path.abspath(raw.replace("\\", "/"), library=lib))
    m = WIN_ABS.match(raw)
    if m:  # tuyệt đối E:\X → <root>/X
        cands.append(str(root / m.group(1).replace("\\", "/")))
    return next((os.path.normpath(c) for c in cands if os.path.exists(c)), "")


def relink(root: Path) -> list[str]:
    missing = []
    for lib in bpy.data.libraries:
        p = fixed_path(lib.filepath, root)
        if p:
            lib.filepath = p
            lib.reload()
        elif p == "":
            missing.append(lib.filepath)
    for img in bpy.data.images:
        if img.library or img.packed_file or img.source not in {"FILE", "SEQUENCE", "TILED"} or not img.filepath:
            continue
        p = fixed_path(img.filepath, root)
        if p:
            img.filepath = p
            img.reload()
        elif p == "":
            missing.append(img.filepath)
    missing += [p for p in bpy.utils.blend_paths(absolute=True, packed=False, local=False) if not os.path.exists(p)]
    return sorted(set(missing))


def task_render(a: dict):
    root = Path(a["root"])
    missing = relink(root)
    if missing:  # thà dừng còn hơn tốn CU render ra texture hồng
        print("[MISSING]", json.dumps(missing, ensure_ascii=False), flush=True)
        raise RuntimeError(f"thiếu {len(missing)} tệp sau khi nắn đường dẫn")
    import world_layout as L

    L.AKUNARCH = root / "Akunarch"  # world_layout ghi cứng E:\Akunarch; vá trước khi các module khác đọc
    L.WORLD_DIR = L.AKUNARCH / "world"
    if a.get("script") == "views":
        import render_world_views as R
    else:
        import render_world_draft as R

        R.FFMPEG = Path(shutil.which("ffmpeg") or "ffmpeg")
    R.main()


def main():
    a = args()
    task = a.get("task")
    if task == "deps":
        task_deps(Path(a["out"]))
    elif task == "probe":
        task_probe(Path(a["out"]))
    elif task == "render":
        task_render(a)
    else:
        raise SystemExit(f"--task deps|probe|render, nhận: {task!r}")


if __name__ == "__main__":
    main()
