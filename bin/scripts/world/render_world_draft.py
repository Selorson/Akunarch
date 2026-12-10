"""Render bản nháp Xưởng Thế Giới Mở từ akunalia_world.blend (Eevee, GPU).

Ra: overview_<tên>.png cho 4 camera CAM_OV_*, flycam_beauty.mp4 + flycam_depth.mp4 (độ sâu mét,
gần = sáng, thang log tới --depth-far) + flycam_depth_mid.png 16-bit. Thư mục tạm tự xoá.

Chạy (qua run_world_render.py để kiểm GPU trước):
  blender -b akunalia_world.blend --python render_world_draft.py -- --out <dir> [--stills 1] [--clip 1]
      [--res 1920x1080] [--clip-res 1280x720] [--samples 32] [--clip-samples 16] [--depth-far 1500]
      [--fly CAM_FLY|CAM_FLY_HAM] [--prefix flycam] [--time sang|trua|chieu|hoang_hon|dem]
      [--cams nam,dong] [--frames 292:315] [--keep-frames 1]   (đoạn khung + giữ PNG: chạy thử trên Colab)
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_world_blend import args  # noqa: E402
import world_detail as WD  # noqa: E402

FFMPEG = Path.home() / ".local" / "bin" / "ffmpeg.exe"


def set_engine(scene):
    ids = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = next(e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in ids)
    ee = scene.eevee
    for prop, val in (("volumetric_end", 3500.0), ("volumetric_start", 1.0), ("volumetric_tile_size", "8"), ("use_shadows", True), ("shadow_ray_count", 1), ("use_raytracing", True)):
        if hasattr(ee, prop):
            try:
                setattr(ee, prop, val)
            except (TypeError, AttributeError):
                pass


def res(scene, s: str):
    w, h = (int(v) for v in s.lower().split("x"))
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100


def encode(frames_glob: str, fps: int, out: Path, gray: bool = False, start: int = 1):
    cmd = [str(FFMPEG), "-y", "-loglevel", "error", "-framerate", str(fps), "-start_number", str(start), "-i", frames_glob, "-c:v", "libx264", "-crf", "16", "-pix_fmt", "gray" if gray else "yuv420p", "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr)


def depth_override() -> bpy.types.Material:
    m = bpy.data.materials.new("M_DepthOverride")
    m.use_nodes = True
    N, Ln = m.node_tree.nodes, m.node_tree.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    cam = N.new("ShaderNodeCameraData")
    lg = N.new("ShaderNodeMath")
    lg.operation = "LOGARITHM"
    lg.inputs[1].default_value = math.e
    add = N.new("ShaderNodeMath")
    add.operation = "ADD"
    add.inputs[1].default_value = 1.0
    Ln.new(cam.outputs["View Distance"], add.inputs[0])
    Ln.new(add.outputs[0], lg.inputs[0])
    far = float(args().get("depth-far", "1500"))
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = math.log(1 + 5.0)  # gần hơn 5 m = trắng
    mr.inputs["From Max"].default_value = math.log(1 + far)
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    Ln.new(lg.outputs[0], mr.inputs["Value"])
    Ln.new(mr.outputs["Result"], em.inputs["Color"])
    Ln.new(em.outputs[0], out.inputs["Surface"])
    return m


def main():
    a = args()
    out = Path(a["out"])
    out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    set_engine(scene)
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    scene.render.image_settings.file_format = "PNG"
    if a.get("time"):
        WD.apply_time(scene, a["time"])
    if a.get("no-volume") == "1" and scene.world:
        for lk in [lk for lk in scene.world.node_tree.links if lk.to_socket.name == "Volume"]:
            scene.world.node_tree.links.remove(lk)
    if "cams" in a:
        keep = set(a["cams"].split(","))
        for o in [o for o in scene.objects if o.name.startswith("CAM_OV_") and o.name[7:].lower() not in keep]:
            bpy.data.objects.remove(o)

    if a.get("stills", "1") == "1":
        res(scene, a.get("res", "1920x1080"))
        scene.eevee.taa_render_samples = int(a.get("samples", "32"))
        scene.frame_set(1)
        for cam in sorted((o for o in scene.objects if o.type == "CAMERA" and o.name.startswith("CAM_OV_")), key=lambda o: o.name):
            scene.camera = cam
            scene.render.filepath = str(out / f"overview_{cam.name[7:].lower()}.png")
            bpy.ops.render.render(write_still=True)
            print(f"[STILL] {scene.render.filepath}", flush=True)

    fly = scene.objects.get(a.get("fly", "CAM_FLY"))
    pre = a.get("prefix", "flycam")
    if a.get("clip", "1") == "1" and fly:
        scene.camera = fly
        scene.frame_start, scene.frame_end = 1, int(fly.get("frames", scene.frame_end))
        if a.get("frames"):  # đoạn a:b của clip (ffmpeg cần -start_number khi a > 5)
            scene.frame_start, scene.frame_end = (int(v) for v in a["frames"].split(":"))
        res(scene, a.get("clip-res", "1280x720"))
        scene.eevee.taa_render_samples = int(a.get("clip-samples", "16"))
        tmp = Path(tempfile.mkdtemp(prefix="akun_world_"))
        try:
            scene.render.filepath = str(tmp / "b_")
            bpy.ops.render.render(animation=True)
            encode(str(tmp / "b_%04d.png"), scene.render.fps, out / f"{pre}_beauty.mp4", start=scene.frame_start)
            if a.get("keep-frames") == "1":
                keep = out / f"{pre}_frames"
                keep.mkdir(exist_ok=True)
                for p in sorted(tmp.glob("b_*.png")):
                    shutil.copy2(p, keep / f"{pre}_{p.stem[2:]}.png")
            print("[CLIP] beauty", flush=True)
            # depth: phủ vật liệu khoảng cách camera, tắt trời/sương, hiển thị tuyến tính
            vl = scene.view_layers[0]
            vl.material_override = depth_override()
            w = bpy.data.worlds.new("W_Black")
            w.use_nodes = True
            next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = (0, 0, 0, 1)
            scene.world = w
            scene.view_settings.view_transform = "Standard"
            scene.view_settings.look = "None"
            scene.eevee.taa_render_samples = 1
            scene.render.image_settings.color_mode = "BW"
            scene.render.filepath = str(tmp / "d_")
            bpy.ops.render.render(animation=True)
            encode(str(tmp / "d_%04d.png"), scene.render.fps, out / f"{pre}_depth.mp4", gray=True, start=scene.frame_start)
            mid = (scene.frame_start + scene.frame_end) // 2
            scene.render.image_settings.color_depth = "16"
            scene.frame_set(mid)
            scene.render.filepath = str(out / f"{pre}_depth_mid.png")
            bpy.ops.render.render(write_still=True)
            print("[CLIP] depth", flush=True)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print("[RENDER_WORLD_OK]", flush=True)


if __name__ == "__main__":
    main()
