r"""
Akunarch Wave 4 (E8-C) — Buồng Lõi Laser Cận Cảnh Khu 9: BẢN THẬT (3,20 × 1,90 × 2,50 m).
1:1 theo `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e8_khu9_futuristic_laser_lab_real_hero.jpg`.
Thiết kế & số đo: `E:\Akunarch\docs\p_all\wave4_design.md` (mục E8-C).
Nguồn hàm dùng chung cho E8-B: `khu9_futuristic_laser_lab_parts.build_laser_console`.

Chạy tay: blender --background --python-exit-code 1 --python assemble_khu9_futuristic_laser_lab.py -- <out.glb>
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
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import _aaa_monument_kit as kit  # noqa: E402
import _monument_builders as mb  # noqa: E402
import khu9_futuristic_laser_lab_parts as klp  # noqa: E402

SLUG = "khu9-futuristic-laser-lab"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akunarch_baked_khu9_laser_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED

# Luật L9: Bắt buộc đặt kit.MODELS_OUT_DIR = OUT_GLB.parent TRƯỚC kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    ("desk_hull", "Thân Bàn Cong Hình Hạt Đậu & Gầm 3 Khoang (3,20 × 1,90 × 1,00 m)",
     "Kidney-Shaped Console Hull & Three-Bay Pedestal (3.20 × 1.90 × 1.00 m)",
     "Thân bàn cong hình hạt đậu 3,20 × 1,90 m cao 1,00 m bọc tấm composite đen mờ, gầm 3 khoang kín và cửa sập bảo trì hông trái.",
     "3.20 × 1.90 m kidney-shaped console desk (1.00 m high) in dark composite armor with three enclosed bays and a left maintenance hatch.", 0.0),
    ("laser_chamber", "Bồn Trụ Kính Đứng, Ống Kính Ngang & Mạng Tia Laser Xanh (Đỉnh z = 2,50 m)",
     "Vertical Containment Tank, Horizontal Optical Tube & Cyan Laser Array (z = 2.50 m)",
     "Bồn trụ kính đứng Ø 0,90 m nắp đen giật cấp cao tới z = 2,50 m nối liền ống kính ngang Ø 0,55 m có 3 vòng đai kẹp và 10 tia laser xanh đan chéo.",
     "Ø 0.90 m glass containment cylinder rising to z = 2.50 m linked to a Ø 0.55 m collared optical tube enclosing 10 crisscrossing cyan laser beams.", 0.55),
    ("screens_controls", "Cặp Màn Hình Cong Biểu Đồ Sóng, Màn Nổi Holo & Bàn Phím Trộn",
     "Dual Curved Waveform Screens, Floating Holo Display & Mixer Control Deck",
     "Hộp vòm sau-phải chứa 2 màn hình cong biểu đồ sóng xanh và cột vàng không chữ, màn nổi holo phía trên ống kính và bàn điều khiển thanh trượt.",
     "Rear-right curved hood with dual text-free cyan waveform and amber bar displays, floating holo panel, and brushed-metal fader keypad deck.", 1.05),
    ("props", "Tai Nghe Đệm Cam & Đôi Găng Tay Cơ Khí Đen Đỏ Trên Đệm",
     "Orange-Padded Headset & Articulated Black-Red Mechanical Gloves on Pad",
     "Tai nghe trùm tai đệm cam có cần micro ở thùy trái và đôi găng tay cơ khí đen đỏ có khớp kim loại đặt trên đệm viền cam bên phải.",
     "Orange-cushioned headset with boom mic on the left lobe and a pair of black-and-red articulated mechanical gloves resting on an amber-rimmed pad.", 1.55),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("KHU 9 FUTURISTIC LASER LAB — REAL SCALE (E8-C)")
        ctx = klp.Ctx(scene, klp.build_materials(variant="real"), is_clockwork=False)
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        # Lắp qua đúng hàm dùng chung `build_laser_console` rồi phân cụm vào 4 tầng tách `part_*`
        console_root = klp.build_laser_console(ctx, parent=None, scale=1.0, variant="real")
        bpy.context.view_layer.update()

        routing = {
            "KL_desk_hull_grp": empties["desk_hull"],
            "KL_laser_chamber_grp": empties["laser_chamber"],
            "KL_screens_controls_grp": empties["screens_controls"],
        }
        for ch in list(console_root.children):
            mw = ch.matrix_world.copy()
            if ch.name in routing:
                ch.parent = routing[ch.name]
            else:
                ch.parent = empties["props"]
            ch.matrix_world = mw
        # Đưa KL_holo_screen sang cụm screens_controls cho đồng bộ lúc tách tầng
        holo = bpy.data.objects.get("KL_holo_screen")
        if holo is not None:
            mw = holo.matrix_world.copy()
            holo.parent = empties["screens_controls"]
            holo.matrix_world = mw
        if console_root.name in bpy.data.objects:
            bpy.data.objects.remove(console_root, do_unlink=True)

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
        print(f"[KHU9-LASER-LAB] objects={len(scene.objects)} triangles={tris}")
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
        print(f"=== [KHU9-LASER-LAB] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED and _OWN_TMP_BAKED.exists():
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


main()
