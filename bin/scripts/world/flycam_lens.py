"""Chuẩn ống kính Flycam (ledger F1): tiêu cự mm full-frame, cảm biến 36 mm NGANG — đúng như Blender
(`sensor_width = 36`, sensor fit ngang). Tệp cũ chỉ có `fov_deg` thì đó là góc NGANG (Blender đã dựng 2 clip cũ
theo kiểu đó). Three.js nhận góc DỌC: đổi bằng `mm_to_vfov(mm, rộng/cao)` trước khi đưa vào PerspectiveCamera.
"""

from __future__ import annotations

import math

SENSOR_W = 36.0
DEFAULT_HFOV = 50.0


def hfov_to_mm(hfov_deg: float) -> float:
    return (SENSOR_W / 2.0) / math.tan(math.radians(hfov_deg) / 2.0)


def mm_to_hfov(mm: float) -> float:
    return math.degrees(2.0 * math.atan((SENSOR_W / 2.0) / mm))


def hfov_to_vfov(hfov_deg: float, aspect: float) -> float:
    return math.degrees(2.0 * math.atan(math.tan(math.radians(hfov_deg) / 2.0) / aspect))


def mm_to_vfov(mm: float, aspect: float) -> float:
    return hfov_to_vfov(mm_to_hfov(mm), aspect)


def frame_lens_mm(frame: dict, default_hfov: float = DEFAULT_HFOV) -> float:
    """Tiêu cự của 1 khung/điểm: `lens_mm` nếu có, không thì `fov_deg` (góc ngang), không nữa thì 50° ngang."""
    if frame.get("lens_mm"):
        return float(frame["lens_mm"])
    return hfov_to_mm(float(frame.get("fov_deg") or default_hfov))


def blender_keys(spec: dict) -> list[dict]:
    """Tệp đường bay (cũ hay mới) -> keyframe cho camera Blender: khung (từ 1), vị trí, điểm nhìn, lens mm, roll độ."""
    keys = []
    for i, f in enumerate(spec["frames"], start=1):
        keys.append({"frame": i, "location": list(f["pos"]), "look": list(f["look"]), "lens": frame_lens_mm(f), "roll_deg": float(f.get("roll_deg", 0.0))})
    return keys
