r"""
Akunarch E5 — Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus (`singularity-samos-olympus`): BẢN THẬT, làm lại từ đầu (Claude, 2026-12-04).
Khớp góc hero `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e5_olympus_samos_real_hero.jpg`.
Bộ phận: `singularity_samos_olympus_real_parts.py` + bố cục `singularity_samos_olympus_real_layout.py` (bản cơ khí vẫn dùng
`singularity_samos_olympus_parts.py`, không đụng; bản assemble AGY cũ: `scratch\redo\e5_olympus_samos\old\assemble_samos_olympus.OLD.py`).

Chạy nháp CPU: blender --background --python-exit-code 1 --python assemble_samos_olympus.py -- <out.glb>
Ghi kèm `<stem>.parts.json` và `<stem>.qa.json` (khối kín, vật lơ lửng, đâm xuyên, số đếm, mốc hero — test đọc).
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
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as mb  # noqa: E402
import _aaa_monument_kit as kit  # noqa: E402
import singularity_samos_olympus_real_parts as sp  # noqa: E402
import singularity_samos_olympus_real_layout as lay  # noqa: E402

SLUG = "singularity-samos-olympus"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="akun_samos_real_baked_"))
    kit.BAKED_DIR = _OWN_TMP_BAKED
kit.MODELS_OUT_DIR = OUT_GLB.parent          # Luật L9

PARTS = [
    ("sea_cliff", "Khay Bát Giác, Biển Egee & Núi Cẩm Thạch Pentelic", "Octagonal Tray, Aegean Sea & Pentelic Marble Massif",
     "Khay bát giác 46×70 m khắc diềm chìa khoá Hy Lạp, khối nước ngọc lam trong vắt, núi đá cẩm thạch trắng kem vách đứng, 6 dòng thác và thuyền Trireme trống.",
     "46×70 m octagonal tray with a Greek-key rim, a clear turquoise sea block, cream-white Pentelic marble cliffs, six waterfalls and an empty trireme.", 0.0),
    ("exedra", "Exedra Vòng Cột Hình C, Sân Khảm Mặt Trời 16 Tia & Đài Phun", "C-Shaped Exedra Colonnade, 16-Ray Sunburst Mosaic Plaza & Fountain",
     "Sân tròn Ø 23 m lát cẩm thạch khảm Mặt Trời Helios 16 tia, vòng 26 cột rãnh mở về phía trước, thùy đài phun có tượng thần vàng vô danh.",
     "23 m circular plaza inlaid with a 16-ray gilded Helios sunburst, a 26-column C-shaped colonnade open to the front and a fountain lobe with an anonymous golden deity.", 2.2),
    ("rotunda", "Rotunda Trái 2 Tầng Cửa Vòm & Vòm Bạc Có Sườn", "Left Two-Tier Arched Rotunda & Ribbed Silver Dome",
     "Đền tròn 2 tầng: tầng dưới cửa vòm cuốn lưới vàng, tầng trên cửa sổ vòm, mái vòm bạc 16 sườn và chòi đỉnh.",
     "Two-tier circular tholos: gold-latticed round-arch doors below, arched windows above, a 16-rib silver dome and a small lantern.", 4.4),
    ("stairs_tree", "Ba Thang Đá, Lư Lửa Đồng & Cổ Thụ Hoa Tím", "Three Marble Stairways, Bronze Braziers & Purple-Blossom Tree",
     "Thang giữa, thang trái, thang phải dài thắp lư lửa đồng ba chân; bệ tròn khắc chìa khoá nâng cổ thụ hoa tím trên mỏm đá.",
     "Central, left and long right stairways lined with bronze tripod braziers; a Greek-key drum carrying the purple-blossom tree on its rock.", 6.6),
    ("grand_temple", "Đại Điện Peristyle 6×10 Cột, Phù Điêu Trán Tường & Vòm Vàng", "Summit Peripteral Temple 6×10, Pediment Relief & Golden Dome",
     "Đại điện đỉnh núi 6×10 cột rãnh, trán tường phù điêu mạ vàng, mái ngói cẩm thạch, tượng thần vàng vô danh và vòm vàng có sườn.",
     "Summit peripteral temple of 6×10 fluted columns, gilded pediment relief, marble roof, anonymous golden statues and a ribbed golden dome.", 9.0),
]

CLOSED = ("E5R_sea_water", "E5R_tray_base", "E5R_trireme_hull")
STRAIGHT = ("E5R_temple_podium", "E5R_temple_entablature", "E5R_temple_cella", "E5R_stair_")
SUPPORTS = ("E5R_mountain", "E5R_stair_", "E5R_temple_podium", "E5R_braziers_pedestals", "E5R_tree_plinth",
            "E5R_plaza_cornice_coping", "E5R_fountain", "E5R_terrace_balcony", "E5R_left_gallery")
OFF_TRAY_OK = ("E5R_tray_base", "E5R_tray_rim_band")     # đế + viền khắc lớn hơn khay 0,1–0,16 m có chủ ý


def qa_report(scene):
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    rep = {"closed": {}, "triangles": 0, "unique_triangles": 0, "out_of_tray": [], "floating": [], "axis_aligned": {}, "falls_min_z": {}, "statue_bases": {}}
    seen_mesh = set()
    sup_v, sup_f = [], []
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        me.calc_loop_triangles()
        rep["triangles"] += len(me.loop_triangles)
        if me.name not in seen_mesh:
            seen_mesh.add(me.name)
            rep["unique_triangles"] += len(me.loop_triangles)
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(ob.matrix_world)
        if ob.name.startswith(CLOSED):
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
            rep["closed"][ob.name] = {"non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold), "edges": len(bm.edges)}
        if bm.verts and not ob.name.startswith(OFF_TRAY_OK):
            ext = max(max(lay.X0 - v.co.x, v.co.x - lay.X1, -v.co.y, v.co.y - lay.Y1) for v in bm.verts)
            if ext > 0.05:
                rep["out_of_tray"].append({"object": ob.name, "over": round(ext, 2)})
        if ob.name.startswith(STRAIGHT):              # cạnh ngang song song trục x/y (bài học "méo xẹo" 2026-12-04)
            tot = ok = 0.0
            for e in bm.edges:
                d = e.verts[1].co - e.verts[0].co
                L = d.length
                if L > 0.3 and abs(d.z) < 0.01 * L:
                    tot += L
                    ok += L * (min(abs(d.x), abs(d.y)) < 0.02 * L)
            rep["axis_aligned"][ob.name] = round(ok / max(tot, 1e-9), 3)
        if ob.name.startswith("E5R_fall_") and not ob.name.endswith("_foam") and bm.verts:
            rep["falls_min_z"][ob.name] = round(min(v.co.z for v in bm.verts), 2)
        if ob.name.startswith(SUPPORTS):
            base = len(sup_v)
            sup_v += [v.co.copy() for v in bm.verts]
            sup_f += [[base + v.index for v in f.verts] for f in bm.faces]
        bm.free()
    bvh = BVHTree.FromPolygons(sup_v, sup_f)
    # tượng: đáy (gốc mảnh) phải đứng trên bệ/bậc/thềm (tia xuống từ trên đáy 0,3 m, trúng trong 0,5 m)
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name.startswith("E5R_statue_"):
            p = ob.matrix_world.translation
            hit = bvh.ray_cast(Vector((p.x, p.y, p.z + 0.3)), Vector((0, 0, -1)), 3.0)
            gap = None if hit[0] is None else round(p.z - hit[0].z, 2)
            rep["statue_bases"][ob.name] = gap
            if gap is None or gap > 0.5 or gap < -0.35:
                rep["floating"].append({"object": ob.name, "gap": gap})
    # ---- giao nhau giữa các nhóm (anh 2026-12-04: rotunda đụng vòng cột; thuyền chôn trong vách) ----
    def tree_of(prefixes):
        vs, fs = [], []
        for ob in scene.objects:
            if ob.type == "MESH" and ob.name.startswith(prefixes):
                base_i = len(vs)
                vs += [ob.matrix_world @ v.co for v in ob.data.vertices]
                ob.data.calc_loop_triangles()
                fs += [[base_i + i for i in t.vertices] for t in ob.data.loop_triangles]
        return BVHTree.FromPolygons(vs, fs) if fs else None

    ROT = ("E5R_rotunda_body", "E5R_rotunda_dome", "E5R_rotunda_band")
    EXE = ("E5R_exedra_roof", "E5R_exedra_columns")
    PAIRS = {
        "rotunda_vs_exedra": (ROT, EXE),
        "rotunda_vs_stair_left": (ROT, ("E5R_stair_left",)),
        "rotunda_vs_fountain": (ROT, ("E5R_fountain",)),
        "stair_left_vs_exedra": (("E5R_stair_left",), EXE),
        "stair_central_vs_exedra": (("E5R_stair_central",), EXE),
        "stair_right_vs_exedra": (("E5R_stair_right",), EXE),
        "gate_vs_stair": (("E5R_gate_columns",), ("E5R_stair_right",)),
        "tree_vs_gate": (("E5R_tree_sculpt",), ("E5R_gate_columns",)),
        "ship_vs_mountain": (("E5R_trireme_hull", "E5R_trireme_rig"), ("E5R_mountain",)),
        "ship_vs_crags": (("E5R_trireme_hull", "E5R_trireme_rig"), ("E5R_crags_",)),
        "ship_vs_foam": (("E5R_trireme_hull", "E5R_trireme_rig"), ("E5R_cliff_foam", "E5R_fall_")),
        "ship_vs_fountain_lobe": (("E5R_trireme_hull", "E5R_trireme_rig"), ("E5R_plaza_cornice", "E5R_fountain")),
        "tree_vs_temple": (("E5R_tree_sculpt",), ("E5R_temple_",)),
        "tree_vs_stairs": (("E5R_tree_sculpt",), ("E5R_stair_",)),
        "temple_vs_stairs": (("E5R_temple_columns", "E5R_temple_cella"), ("E5R_stair_",)),
        "balustrade_vs_statues": (("E5R_balustrades",), ("E5R_statue_",)),
        "balustrade_vs_exedra": (("E5R_balustrades", "E5R_terrace_balcony"), EXE),
    }
    rep["overlaps"] = {}
    for k, (pa, pb) in PAIRS.items():
        ta, tb = tree_of(pa), tree_of(pb)
        rep["overlaps"][k] = len(ta.overlap(tb)) if (ta and tb) else -1
    return rep


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("OLYMPUS SAMOS — REAL (E5 redo)")
        ctx = sp.Ctx(scene, sp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}
        sp.build_sea(ctx, empties["sea_cliff"])
        sp.build_mountain(ctx, empties["sea_cliff"])
        for fn, part in (("build_falls", "sea_cliff"), ("build_crags", "sea_cliff"), ("build_ship", "sea_cliff"), ("build_plaza", "exedra"), ("build_rotunda", "rotunda"),
                         ("build_stairs", "stairs_tree"), ("build_tree_pedestal", "stairs_tree"), ("build_upper_terraces_and_balustrades", "stairs_tree"),
                         ("build_braziers_statues", "stairs_tree"), ("build_temple", "grand_temple")):
            if hasattr(sp, fn):
                getattr(sp, fn)(ctx, empties[part])
        bpy.context.view_layer.update()
        for ob in scene.objects:
            if ob.type == "MESH" and (not ob.data.materials or any(s is None for s in ob.data.materials)):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
        rep = qa_report(scene)
        rep["counts"] = dict(ctx.counts)
        rep["landmarks"] = {k: [round(float(c), 3) for c in v] for k, v in ctx.landmarks.items()}
        tris = rep["unique_triangles"]
        print(f"[SAMOS_REAL] objects={len(scene.objects)} triangles={tris} (tổng theo vật {rep['triangles']}) counts={rep['counts']} out={rep['out_of_tray']}")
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
        parts_json = [{"id": f"part_{pid}", "name_vi": vi, "name_en": en, "summary_vi": svi, "summary_en": sen, "dir": [0, d, 0]}
                      for pid, vi, en, svi, sen, d in PARTS]
        OUT_GLB.with_suffix(".parts.json").write_text(json.dumps(parts_json, ensure_ascii=False, indent=2), encoding="utf-8")
        OUT_GLB.with_suffix(".qa.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"=== [SAMOS_REAL] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
