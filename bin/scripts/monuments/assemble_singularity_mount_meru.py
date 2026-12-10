r"""
Akunarch E4-B — Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà (`singularity-mount-meru`): BẢN THẬT v2, làm lại từ đầu (Claude, 2026-12-03).
Núi = mạng sống núi + khối granite góc cạnh đặt theo bản đồ đá chiếu ngược concept (thay lưới nón + mặt kẹp của r1–r4).
Khớp góc hero `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e4b_meru_sanctuary_real_hero.jpg` (56×56 m, búp đại tháp ≈ 58,7 m).
Thiết kế & số đo: `E:\Akunarch\docs\redo\e4b_meru_sanctuary\design.md`. Bộ phận: `singularity_mount_meru_real_parts.py`
(bản cơ khí vẫn dùng `singularity_mount_meru_parts.py`, không đụng; bản assemble cũ còn trong git `bb9d87e`).

Chống spoil nghiêm ngặt (L2, L4 & E4-B): KHÔNG chư thần Deva, ngai sen đá, Diệt Thần Tiễn, Đá Vàng, mây sấm sét vàng, nhân vật/binh khí.

Chạy nháp CPU (cờ --allow-missing-sculpts thay chi tiết TRELLIS thiếu bằng khối tạm, chỉ cho nháp):
  blender --background --python-exit-code 1 --python assemble_singularity_mount_meru.py -- [--allow-missing-sculpts] <out.glb>
Ghi kèm `<stem>.parts.json` và `<stem>.qa.json` (khối kín, giao nhau, số đếm, số tam giác — test đọc).
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as mb  # noqa: E402
import _aaa_monument_kit as kit  # noqa: E402
import singularity_mount_meru_real_parts as mp  # noqa: E402

SLUG = "singularity-mount-meru"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_meru_real_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED
# Luật L9: Bắt buộc đặt kit.MODELS_OUT_DIR = OUT_GLB.parent TRƯỚC kit.init_blender_optix_scene()
kit.MODELS_OUT_DIR = OUT_GLB.parent

# 6 cụm từ dưới lên; dir = độ tách dọc (đơn vị sân khấu) khi bấm tách tầng 100%.
PARTS = [
    ("mountain", "Quần Phong Tuyết Sơn Meru (56×56 m, Đỉnh Sau z = 50 m)",
     "Mount Meru Multi-Peak Snow Massif (56×56 m, Rear Peak z = 50 m)",
     "Khối núi tuyết 56×56 m: đỉnh sau 50 m, đỉnh trái 39 m, sống núi gân đá + khe tuyết, vách cột granite đọng tuyết, mặt cắt thấp có vỉa đá và nhũ băng.",
     "56×56 m snow massif with a 50 m rear peak and a 39 m left peak: rock-ribbed ridges and snow couloirs, snow-ledged columnar granite cliffs, a low layered cut face with icicles.", 0.0),
    ("zigzag_stairs", "Cầu Thang Đá Zíc Zắc 6 Đoạn & 3 Chiếu Nghỉ (Rộng 2,4 m)",
     "Six-Flight Zig-Zag Stone Staircase & 3 Landings (2.4 m Wide)",
     "Thang đá bậc xám, má lan can sa thạch có trụ búp: chân núi → miếu thấp → cụm đền trái → sân trước cung điện.",
     "Grey stone steps between golden sandstone parapets with knobbed posts: mountain foot → lower shrine → left cluster → palace forecourt.", 1.8),
    ("lower_shrine", "Miếu Thấp Trước-Phải (z = 13,5 m, Điện Shikhara Có Hiên)",
     "Front-Right Lower Shrine (z = 13.5 m, Porched Shikhara Shrine)",
     "Sân bệ sa thạch có lan can ở cao độ 13,5 m, điện shikhara chạm trổ có hiên cột quay ra lối thang.",
     "Balustraded sandstone terrace at 13.5 m with a richly carved porched shikhara shrine facing the stair.", 3.6),
    ("left_cluster", "Cụm Đền Bậc Trái (z = 23 m, 3 Shikhara, 2 Điện Mái Bậc, 2 Sảnh Cột)",
     "Left Terraced Temple Cluster (z = 23 m, 3 Shikharas, 2 Stepped-Roof Shrines, 2 Halls)",
     "Sân sa thạch trên vai núi trái: 3 tháp shikhara, 2 điện mái tháp bậc, sảnh dài cửa sổ, sảnh mái chạm, chòi chóp góc lan can.",
     "Sandstone terrace on the left shoulder: 3 shikharas, 2 stepped-roof shrines, a long windowed hall, a carved-roof hall and a corner kiosk.", 5.4),
    ("summit_palace_base", "Bệ Cung Điện Đỉnh, 2 Sảnh Cột, Tháp Trước & 7 Chòi (z = 34/37 m)",
     "Summit Palace Plinth, 2 Pillared Halls, Front Tower & 7 Chhatris (z = 34/37 m)",
     "Bệ sa thạch 29,5×18 m: sân trước 34 m, sân trong 37 m, sảnh cột mái tháp bậc, sảnh cánh 2 tầng, tháp trước, 7 chòi với 5 vòm khía múi.",
     "29.5×18 m sandstone plinth: 34 m forecourt, 37 m inner court, stepped-roof pillared hall, two-storey wing, front tower, 7 chhatris with 5 ribbed domes.", 7.2),
    ("summit_palace_crown", "Quần Tháp Shikhara Thượng Điện (Đại Tháp ≈ 58,7 m)",
     "Upper Sanctum Shikhara Crown (Grand Spire ≈ 58.7 m)",
     "Bệ hậu cung 40 m cùng đại tháp shikhara chạm trổ và 5 tháp phụ quanh sân trong.",
     "40 m sanctum podium crowned by the grand carved shikhara and five flanking shikharas around the inner court.", 9.2),
]

CLOSED = ("MM_meru_massif", "MM_shikhara_", "MM_crag_rocks_", "MM_SubBase")
NATURE = ("MM_meru_massif", "MM_crag_rocks_")
BUILDING = ("MM_palace_", "MM_main_sanctum", "MM_summit_sanctums", "MM_mandapa_", "MM_chhatri_", "MM_front_tower",
            "MM_left_", "MM_lower_shrine", "MM_stair_", "MM_shikhara_", "MM_amalaka_dome_")


def qa_report(scene):
    """Khối kín + giao nhau giữa trụ đá và công trình (BVH), ghi cho test."""
    import bmesh
    rep = {"closed": {}, "overlaps": [], "triangles": 0, "out_of_tray": []}
    bvh = {}
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        me.calc_loop_triangles()
        rep["triangles"] += len(me.loop_triangles)
        bm = bmesh.new()
        bm.from_mesh(me)
        if ob.name.startswith(CLOSED):
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
            bad = sum(1 for e in bm.edges if not e.is_manifold)
            rep["closed"][ob.name] = {"non_manifold_edges": bad, "edges": len(bm.edges)}
        bm.transform(ob.matrix_world)
        if ob.name.startswith(BUILDING) and bm.verts:
            ext = max(max(abs(v.co.x), abs(v.co.y)) for v in bm.verts)
            if ext > 28.05:
                rep["out_of_tray"].append({"object": ob.name, "extent": round(ext, 2)})
        bvh[ob.name] = BVHTree.FromBMesh(bm)
        bm.free()
    crags = [n for n in bvh if n.startswith("MM_crag_rocks_")]
    for b in [n for n in bvh if n.startswith(BUILDING)]:
        for c in crags:
            hits = bvh[b].overlap(bvh[c])
            if hits:
                rep["overlaps"].append({"building": b, "nature": c, "pairs": len(hits)})
    rep.update(nature_probe(scene))
    return rep


def nature_probe(scene):
    """Tia thẳng đứng trên lưới 0,5 m qua núi + khối đá (bỏ nhà): tỉ lệ tuyết nhìn từ trên, cao 2 đỉnh."""
    import bmesh
    import numpy as np
    import singularity_mount_meru_real_layout as lay
    from mathutils import Vector
    trees = []
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name.startswith(NATURE):
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bm.transform(ob.matrix_world)
            bm.faces.ensure_lookup_table()
            mats = [ob.material_slots[f.material_index].material.name for f in bm.faces]
            trees.append((BVHTree.FromBMesh(bm), mats))
            bm.free()
    snow = tot = 0
    for y in np.arange(-27.75, 28.0, 0.5):
        for x in np.arange(-27.75, 28.0, 0.5):
            if any(lay._in_poly(np.array(x), np.array(y), lay._grow(p, 1.0)) for p, *_r in lay.COURTS):
                continue
            best = None
            for t, mats in trees:
                loc, _n, idx, _d = t.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)))
                if loc is not None and (best is None or loc.z > best[0]):
                    best = (loc.z, mats[idx])
            if best:
                tot += 1
                snow += "snow" in best[1].lower()

    def top_near(px, py, r=3.0):
        zs = []
        for dx in np.arange(-r, r + 0.01, 0.5):
            for dy in np.arange(-r, r + 0.01, 0.5):
                for t, _m in trees:
                    loc = t.ray_cast(Vector((px + dx, py + dy, 200.0)), Vector((0, 0, -1)))[0]
                    if loc is not None:
                        zs.append(loc.z)
        return round(max(zs), 2)
    return {"snow_plan_frac": round(snow / max(1, tot), 3),
            "peak_rear_z": top_near(*lay.PEAK_REAR[:2]), "peak_left_z": top_near(*lay.PEAK_LEFT[:2])}


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("SINGULARITY MOUNT MERU & VEDIC PALACE — REAL (E4-B redo)")
        ctx = mp.Ctx(scene, mp.build_materials(), allow_missing_sculpts="--allow-missing-sculpts" in sys.argv)
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}
        ctx.blocked = mp.lay.blocked_rects(stair_pad=0.4)

        mp.build_massif(ctx, empties["mountain"])
        mp.build_subbase(ctx, empties["mountain"])
        mp.build_crags(ctx, empties["mountain"])
        mp.build_court_cliffs(ctx, empties["mountain"])
        mp.build_stairs(ctx, empties["zigzag_stairs"])
        mp.build_lower_shrine(ctx, empties["lower_shrine"])
        mp.build_left_cluster(ctx, empties["left_cluster"])
        mp.build_summit(ctx, empties["summit_palace_base"], empties["summit_palace_crown"])
        for src in ctx.sculpts.values():                      # bản gốc mảnh TRELLIS chỉ để nhân bản
            bpy.data.objects.remove(src, do_unlink=True)

        bpy.context.view_layer.update()
        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            slots = list(ob.data.materials)
            if not slots or any(s is None for s in slots):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
        rep = qa_report(scene)
        rep["counts"] = dict(ctx.counts)
        tris = rep["triangles"]
        print(f"[MERU_REAL] objects={len(scene.objects)} triangles={tris} counts={ctx.counts}")
        if tris > 600_000:
            raise RuntimeError(f"Vượt ngân sách tam giác: {tris} > 600000")

        OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=str(OUT_GLB), export_format="GLB", use_visible=True, export_yup=True, export_apply=True,
            export_texcoords=True, export_normals=True, export_tangents=False, export_materials="EXPORT", export_extras=True,
            export_image_format="JPEG", export_jpeg_quality=92,
            export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
            export_draco_position_quantization=14, export_draco_normal_quantization=10, export_draco_texcoord_quantization=12,
        )
        parts_json = [
            {"id": f"part_{pid}", "name_vi": vi, "name_en": en, "summary_vi": svi, "summary_en": sen, "dir": [0, d, 0]}
            for pid, vi, en, svi, sen, d in PARTS
        ]
        OUT_GLB.with_suffix(".parts.json").write_text(json.dumps(parts_json, ensure_ascii=False, indent=2), encoding="utf-8")
        OUT_GLB.with_suffix(".qa.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"=== [MERU_REAL] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
