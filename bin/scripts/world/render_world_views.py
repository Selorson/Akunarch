"""Soát cận cảnh Xưởng Thế Giới Mở: render nhanh các góc đặt sẵn (vịnh, gò Xoáy Ốc, đảo bay + biển mây, thác, làng,
cầu, rừng, sườn băng, hầm Khu 9 theo khung của CAM_FLY_HAM). Ra <out>/view_<tên>.png. Chạy qua run_world_render.py.

blender -b akunalia_world.blend --python render_world_views.py -- --out <dir> [--res 1280x720] [--samples 16]
        [--only ten1,ten2] [--time chieu]
"""

from __future__ import annotations

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_detail as WD  # noqa: E402
import world_heightmap as WH  # noqa: E402
import world_layout as L  # noqa: E402

HM = WH.load(L.WORLD_DIR / "data" / "heightmap_2m.npz")
from build_world_blend import aim, args, camera  # noqa: E402
from render_world_draft import res, set_engine  # noqa: E402

VIEWS = {
    # tên: (vị trí, điểm nhìn, tiêu cự mm) — hoặc ("CAM_FLY_HAM", khung)
    # vị trí (X, Y, z) với z < 0 hiểu là "cao −z mét trên mặt đất/nước" (tránh đặt camera chui dưới đồi)
    "vinh_e6": ((-1060, 110, 70), (-925, 200, 5), 28),
    "vinh_e5": ((-520, -700, 60), (-600, -560, 10), 28),
    "vinh_e8a": ((900, -760, 70), (800, -640, 10), 28),
    "go_xoay_oc": ((520, -230, 120), (620, -120, 70), 32),
    "dao_bay_bien_may": ((420, 300, 180), (600, 480, 130), 26),
    "ho_nui_thac_f3": ((600, 400, 70), (592, 510, 60), 30),
    "thac_f1_cau": ((-40, 560, 45), (-40, 705, 22), 30),
    "thac_f2": ((-40, 430, 85), (-128, 374, 60), 32),
    "lang_nha_san": ((20, -200, -28), (74, -134, 6), 30),
    "lang_phong_do": ((290, 40, 60), (362, 118, 64), 30),
    "lang_tuyet": ((90, 560, 90), (52, 662, 70), 30),
    "cau_a4_e5": ((-430, -200, 45), (-508, -190, 3), 28),
    "rung_kim": ((-300, 470, -60), (-150, 580, 60), 28),
    "rung_mua_e2": ((-60, -720, 70), (-160, -600, 40), 28),
    "suon_bang_bac": ((0, 1320, 320), (0, 900, 120), 26),
    "cua_ham": ((705, -640, 45), (752, -588, 3), 30),
    "ham_doc": ("CAM_FLY_HAM", 250),
    "ham_cong": ("CAM_FLY_HAM", 292),
    "ham_hanh_lang": ("CAM_FLY_HAM", 330),
    "ham_phong": ("CAM_FLY_HAM", 470),
    "ham_buong_laser": ("CAM_FLY_HAM", 570),
}


def main():
    a = args()
    out = Path(a["out"])
    out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    set_engine(scene)
    scene.view_settings.view_transform = "AgX"
    res(scene, a.get("res", "1280x720"))
    scene.eevee.taa_render_samples = int(a.get("samples", "16"))
    scene.render.image_settings.file_format = "PNG"
    if a.get("time"):
        WD.apply_time(scene, a["time"])
    only = set(a["only"].split(",")) if a.get("only") else None
    cam = camera("CAM_SOAT", 28.0)
    for name, v in VIEWS.items():
        if only and name not in only:
            continue
        if v[0] == "CAM_FLY_HAM":
            fly = scene.objects.get("CAM_FLY_HAM")
            if not fly:
                continue
            scene.camera = fly
            scene.frame_set(min(v[1], int(fly.get("frames", v[1]))))
        else:
            scene.frame_set(1)
            pos = list(v[0])
            if pos[2] < 0:
                pos[2] = max(WH.sample(HM, pos[0], pos[1]), 0.0) - pos[2]
            aim(cam, pos, v[1])
            cam.data.lens = v[2]
            scene.camera = cam
        scene.render.filepath = str(out / f"view_{name}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[VIEW] {name}", flush=True)
    print("[RENDER_VIEWS_OK]", flush=True)


if __name__ == "__main__":
    main()
