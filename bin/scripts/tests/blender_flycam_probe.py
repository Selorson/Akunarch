"""Chạy trong Blender (chỉ DỰNG cảnh, KHÔNG render — R33): dựng camera Flycam từ 1 tệp đường bay bằng đúng hàm
`build_world_blend.flycam`, rồi ghi lens / cảm biến / vị trí / roll / ma trận ở 1 khung ra JSON để test đối chiếu.

blender -b --factory-startup --python blender_flycam_probe.py -- <đường bay.json> <ra.json> <khung (từ 1)>
"""

import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "world"))
import build_world_blend as BW  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1 :]
spec = json.loads(Path(a[0]).read_text(encoding="utf-8"))
frame = int(a[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
cam = BW.flycam(scene, spec)
scene.frame_set(frame)
m = cam.matrix_world
fwd = -m.col[2].xyz.normalized()
up = m.col[1].xyz.normalized()
r = fwd.cross((0.0, 0.0, 1.0)).normalized()
u = r.cross(fwd)
roll = math.degrees(math.atan2(-up.dot(r), up.dot(u)))
Path(a[1]).write_text(json.dumps({
    "frame": frame,
    "lens": cam.data.lens,
    "sensor_width": cam.data.sensor_width,
    "sensor_fit": cam.data.sensor_fit,
    "location": list(m.translation),
    "forward": list(fwd),
    "up": list(up),
    "roll_deg": roll,
    "matrix_world": [list(row) for row in m],
}), encoding="utf-8")
print("[PROBE_OK]", frame)
