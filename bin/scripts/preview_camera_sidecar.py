"""Đọc file camera đi kèm `.glb` (`<stem>.camera.json`) cho `render_glb_preview_card.py`.

Dùng để render góc khớp concept (camera dò từ ảnh concept), nền sáng và HDRI ngoài trời qua chính hàng đợi
`render_preview_card` mà không phải sửa Rust. Không có file → None → giữ nguyên khung 3/4 tự động cũ.

Khoá: cam_loc [x,y,z], target [x,y,z], lens (mm, cảm biến 36 mm ngang) — toạ độ Blender Z-up.
Tuỳ chọn: width/height (1024), background ("#rrggbb" hoặc [r,g,b] sRGB, mặc định trắng),
hdri (đường dẫn .exr/.hdr), hdri_strength (1.0), sun {rot_deg [x,y,z], energy, color [r,g,b]}, samples.
"""

from __future__ import annotations

import json
from pathlib import Path


def _rgb(v) -> list[float]:
    if isinstance(v, str):
        h = v.lstrip("#")
        if len(h) != 6:
            raise ValueError(f"Màu nền sai: {v}")
        return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return [float(c) for c in v][:3]


def load_camera_sidecar(glb_path) -> dict | None:
    glb = Path(glb_path)
    candidates = [glb.with_name(f"{glb.stem}.camera.json")]
    if glb.parent.name == "_master":
        candidates.append(glb.parent.parent / f"{glb.stem}.camera.json")
    path = next((c for c in candidates if c.is_file()), None)
    if path is None:
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    for key in ("cam_loc", "target", "lens"):
        if key not in raw:
            raise ValueError(f"{path.name}: thiếu khoá '{key}'")
    hdri = raw.get("hdri")
    if hdri and not Path(hdri).is_file():
        raise ValueError(f"{path.name}: không thấy HDRI {hdri}")
    return {
        "cam_loc": [float(c) for c in raw["cam_loc"]],
        "target": [float(c) for c in raw["target"]],
        "lens": max(10.0, min(250.0, float(raw["lens"]))),
        "width": max(180, min(8192, int(raw.get("width", 1024)))),
        "height": max(180, min(8192, int(raw.get("height", 1024)))),
        "background": _rgb(raw.get("background", [1.0, 1.0, 1.0])),
        "hdri": hdri or None,
        "hdri_strength": max(0.0, min(20.0, float(raw.get("hdri_strength", 1.0)))),
        "sun": raw.get("sun"),
        "samples": raw.get("samples"),
    }
