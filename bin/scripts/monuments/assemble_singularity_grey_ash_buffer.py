"""
Akunarch Wave 4 (E8-A) — Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 Toàn Cảnh:
BẢN THẬT (`70 × 70 m`, cao `52,0 m`, `project_id: 1932`).

1:1 theo `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e8_post_apoc_america_khu9_real_hero.jpg`.
Thiết kế & số đo: `E:\\Akunarch\\docs\\p_all\\wave4_design.md` (mục E8-A).
Bộ phận dùng chung: `singularity_grey_ash_buffer_parts.py`.

Chạy nháp CPU:
  blender --background --python-exit-code 1 --python assemble_singularity_grey_ash_buffer.py -- --out <out.glb>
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
import singularity_grey_ash_buffer_parts as gp  # noqa: E402

SLUG = "singularity-grey-ash-buffer"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_gab_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED
# Bắt buộc L9: đặt kit.MODELS_OUT_DIR trước kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

PARTS = [
    (
        "geological_canyon",
        "Khối đất cắt lớp 70 × 70 m, Hẻm núi đá & Lòng sông khô nứt",
        "70 × 70 m Stratified Cutaway Block, Canyon Cliffs & Cracked Dry Riverbed",
        "Khối địa chất cắt lớp 70 × 70 × 14 m phân tầng đá phiến, vách hẻm núi gồ ghề và dải bùn đất khô nứt dưới đáy sông cạn.",
        "70 × 70 × 14 m stratified sedimentary cutaway block, craggy canyon cliffs and a fissured dry mud riverbed.",
        0.0,
    ),
    (
        "bridge_urban_ruins",
        "Cầu treo đỏ đổ nát 30 m, 2 Tòa chọc trời & Khung nhà cốt thép",
        "30 m Ruined Red Suspension Bridge, Two Skyscraper Ruins & Rebar Frame",
        "Cầu treo thép đỏ 2 trụ cao 30 m nhịp 40 m mặt cầu gãy, hai tòa chọc trời đổ nát cao 33–34,5 m, khung bê tông cốt thép 4 tầng và 8 đống đổ nát.",
        "30 m twin-pylon red suspension bridge with broken 40 m span, two 33–34.5 m ruined skyscrapers, four-story rebar concrete frame and eight rubble piles.",
        2.6,
    ),
    (
        "viaduct_train",
        "Cầu cạn đường sắt 5 trụ, Đoàn tàu Diesel 3 toa 22 m & Vùng trũng",
        "Five-Pier Elevated Railway Viaduct, 22 m Three-Car Diesel Train & Lower Yard",
        "Tuyến cầu cạn 5 trụ H-frame dẫn thẳng vào hầm công sự, đoàn tàu đầu máy diesel kéo 2 toa hàng dài 22 m cùng 4 nhà bê tông nhỏ, 3 xe cơ giới và các cụm thùng hàng.",
        "Five-pier elevated railway viaduct leading into the bunker portal, a 22 m diesel locomotive with two boxcars, four concrete outbuildings, three vehicles and cargo crates.",
        5.2,
    ),
    (
        "khu9_bunker",
        "Công sự bê tông Khu 9, 2 Cửa hầm sọc vàng đen (biển trống), Vòm kính & Sân trực thăng",
        "Khu 9 Concrete Bastions, Blank-Sign Hazard Tunnels, Glass Dome & Helipad",
        "Hệ thống 8 khối bunker bê tông vát dốc, 2 cửa hầm cảnh báo sọc vàng đen gắn biển trống chuẩn Ruling, khối trung tâm bọc giáp thép 24 × 18 × 12 m, vòm kính Ø 7 m và sân trực thăng 9 × 9 m.",
        "Eight sloped concrete bunker bastions, two yellow-black hazard tunnel portals with a blank sign plaque, 24 × 18 × 12 m ribbed armor core, 7 m glass observatory dome and 9 × 9 m helipad.",
        7.8,
    ),
    (
        "radar_turbines",
        "Tháp Ra-đa Chảo Ø 11 m, 3 Cột Ăng-ten 52 m & 2 Tua-bin Gió cánh 14 m",
        "11 m Parabolic Radar Tower, Three 52 m Lattice Antennas & Dual Wind Turbines",
        "Tháp ra-đa trung tâm mang chảo parabol Ø 11 m, 3 cột ăng-ten giàn vươn tới đỉnh z = 52 m và 2 tua-bin gió sải cánh Ø 14 m bên sườn phải.",
        "Central radar tower carrying an 11 m parabolic dish, three lattice radio masts reaching z = 52 m and two 14 m rotor wind turbines on the right plateau.",
        10.5,
    ),
]


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("POST-APOCALYPTIC URBAN RUINS & KHU 9 SCIENCE FORTRESS — REAL SCALE (E8-A)")
        ctx = gp.Ctx(scene, gp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}

        gp.build_geological_cutaway_and_canyon(ctx, empties["geological_canyon"], clockwork_mode=False)
        gp.build_ruined_bridge(ctx, empties["bridge_urban_ruins"])
        gp.build_urban_ruins(ctx, empties["bridge_urban_ruins"], clockwork_mode=False)
        gp.build_viaduct_train_and_props(ctx, empties["viaduct_train"], clockwork_mode=False)
        gp.build_khu9_bunker_and_radar(ctx, empties["khu9_bunker"], clockwork_mode=False)
        gp.build_wind_turbines(ctx, empties["radar_turbines"], clockwork_mode=False)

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
        print(f"[SINGULARITY_GREY_ASH_BUFFER] objects={len(scene.objects)} triangles={tris}")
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
        print(f"=== [SINGULARITY_GREY_ASH_BUFFER] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
