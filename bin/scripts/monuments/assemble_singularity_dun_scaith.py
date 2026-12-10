r"""
Akunarch E6 — Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối Dún Scáith (`singularity-dun-scaith`): BẢN THẬT, làm lại từ đầu (Claude, 2026-12-04).
Khớp góc hero `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e6_dun_scaith_real_hero.jpg`.
Bộ phận: `singularity_dun_scaith_real_parts.py` (bản cơ khí vẫn dùng `singularity_dun_scaith_parts.py`, không đụng;
bản assemble AGY cũ: `scratch\redo\e6_dun_scaith\assemble_singularity_dun_scaith.OLD.py`).

Chạy nháp CPU: blender --background --python-exit-code 1 --python assemble_singularity_dun_scaith.py -- <out.glb>
Ghi kèm `<stem>.parts.json` và `<stem>.qa.json` (khối kín, vật lơ lửng, lòi sa bàn, số đếm, mốc hero — test đọc).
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
import singularity_dun_scaith_real_parts as dp  # noqa: E402

SLUG = "singularity-dun-scaith"
OUT_GLB = mb.resolve_out_glb(SLUG, globals())
_OWN_TMP_BAKED: Path | None = None
if globals().get("AKUNARCH_BAKED_DIR"):
    kit.BAKED_DIR = Path(globals()["AKUNARCH_BAKED_DIR"])
else:
    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
    _OWN_TMP_BAKED = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(OUT_GLB.parent)))
    kit.BAKED_DIR = _OWN_TMP_BAKED
kit.MODELS_OUT_DIR = OUT_GLB.parent          # Luật L9

PARTS = [
    ("sea", "Vịnh Biển Bão & Bệ Mặt Cắt (68×46 m)", "Storm Bay & Cutaway Base (68×46 m)",
     "Khối nước biển xanh thẫm cắt thẳng ở mép sa bàn, bọt sóng trắng quanh chân đảo, đáy cát sẫm.",
     "Dark teal sea block cut clean at the tray edge, white surf around the island feet, dark seabed.", 0.0),
    ("islands", "Hai Đảo Vách Đá Bazan Đa Giác, Gờ Phong Hóa & Đảo Cỏ Bắc Âu",
     "Twin Fractured Basalt Cliff Islands, Weathered Rim & Nordic Heather Moor",
     "Vách đá tự nhiên kết hợp thớ đá bazan đa giác to nhỏ gãy vát nghiêng/sứt bậc, khối đá đen gãy góc lớn ở mũi dốc phải, mảnh đá bể sát mép sóng, gờ đất đá vàng nâu phong hóa và thảm cỏ hoang Bắc Âu xanh rêu trầm pha vàng úa cùng vạt hoa thạch nam tím trầm.",
     "Natural cliff terrain with multi-scale fractured polygonal basalt ribs, massive angular black crags at the right slope toe, shattered surf rocks, weathered ochre cliff rim, mottled Nordic coastal turf and natural muted purple heather drifts.", 1.5),
    ("ship", "Thuyền Dài Viking Buồm Sọc", "Striped-Sail Viking Longship",
     "Thuyền dài mũi đuôi cong vút, 14 khiên tròn dọc mạn, buồm vuông sọc trắng đỏ.",
     "Longship with curled stem and stern, 14 round shields along the gunwales and a red-white striped square sail.", 2.5),
    ("gate_bridge", "Nhà Cổng 2 Tháp, Hai Trụ Cầu Đá Kênh Biển & Tháp Cầu Rút Đối Trọng",
     "Twin-Tower Gatehouse, Twin Channel Stone Piers & Counterweight Bascule Drawbridge",
     "Hai tháp vuông răng cưa trên đảo trái, 2 trụ cầu đá kẹp hai bờ kênh biển cách nhau 7,0 m; trên trụ cầu phải dựng tháp giàn gỗ sồi 4 trụ giằng chữ X lợp mái đá phiến cùng cặp cần vọt đối trọng đá đai sắt thả sàn cầu gỗ gác sang trụ cầu trái.",
     "Two crenellated gate towers on the left island and two massive stone piers flanking a 7.0 m sea strait; on the right pier stands a four-post X-braced oak bastion with a slate gable roof and twin stone-counterweighted bascule beams spanning the timber deck to the left pier.", 4.0),
    ("fortress", "Sân Lễ Đài, Thang Zíc Zắc & Tháp Tròn Mọc Từ Vách", "Ritual Courtyard, Zig-Zag Stairs & Cliff-Rising Round Towers",
     "Sân lễ đài 16 m có lan can răng cưa, bệ thờ đá cắm ngọn thương đỏ; thang 2 đoạn từ bến biển lên; 2 tháp tròn chóp nón mọc từ vách bazan.",
     "Crenellated 16 m courtyard with a stone altar bearing the crimson spear; a two-flight stair from the sea landing; two cone-roofed round towers rising from the basalt cliff.", 5.5),
    ("keep", "Thượng Thành & Điện Gothic 5 Chóp Nón (Chóp ≈ 39,5 m)", "Upper Citadel & Five-Spired Gothic Keep (Spire ≈ 39.5 m)",
     "Thượng thành 19,5 m, điện Gothic cửa vòm nhọn và cửa sổ lancet, tháp tròn giữa chóp nón cao nhất, 4 tháp góc, 3 cờ.",
     "19.5 m upper citadel, Gothic keep with pointed portal and lancet windows, a tall central cone-roofed tower, four corner turrets and three banners.", 7.0),
]

CLOSED = ("DS_basalt_", "DS_cliff_core_", "DS_black_crags_", "DS_rubble", "DS_grass_cap", "DS_sea_water", "DS_cone_", "DS_longship", "DS_bridge")
STRAIGHT = ("DS_court_citadel", "DS_gate_", "DS_keep_hall", "DS_bridge", "DS_stairs")
FLOAT_CHECK = ("DS_rubble", "DS_black_crags_", "DS_gate_", "DS_bridge", "DS_drawbridge", "DS_court_citadel", "DS_keep_hall", "DS_round_tower_", "DS_cone_",
               "DS_banner_", "DS_altar", "DS_stairs", "DS_longship", "DS_heather", "DS_wild_grass", "DS_grass_cap")


def qa_report(scene):
    import bmesh
    rep = {"closed": {}, "floating": [], "triangles": 0, "out_of_tray": [], "axis_aligned": {}}
    bvh, verts = {}, {}
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        me.calc_loop_triangles()
        rep["triangles"] += len(me.loop_triangles)
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(ob.matrix_world)
        if ob.name.startswith(CLOSED):
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
            rep["closed"][ob.name] = {"non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold), "edges": len(bm.edges)}
        if bm.verts:
            ext = max(max(abs(v.co.x) - dp.HX, abs(v.co.y) - dp.HY) for v in bm.verts)
            if ext > 0.05:
                rep["out_of_tray"].append({"object": ob.name, "over": round(ext, 2)})
        if ob.name.startswith(STRAIGHT):              # tỉ lệ (theo chiều dài) cạnh ngang song song trục x/y — anh bắt "méo" 2026-12-04
            tot = ok = 0.0
            for e in bm.edges:
                d = e.verts[1].co - e.verts[0].co
                L = d.length
                if L > 0.3 and abs(d.z) < 0.01 * L:
                    tot += L
                    ok += L * (min(abs(d.x), abs(d.y)) < 0.02 * L)
            rep["axis_aligned"][ob.name] = round(ok / max(tot, 1e-9), 3)
        verts[ob.name] = [v.co.copy() for v in bm.verts]
        bvh[ob.name] = BVHTree.FromBMesh(bm)
        bm.free()
    # lối qua cổng thông suốt (anh bắt 2026-12-04: cổng bịt 2 đầu): tia ngang qua lỗ cổng ở 3 cao độ, 3 vị trí ngang
    from mathutils import Vector
    rep["gate_passable"] = True
    for dy in (-1.0, 0.0, 1.0):
        for dz in (0.6, 1.8, 3.2):
            o = Vector((dp.GATE_BLOCK[0] - 3.0, dp.BRIDGE_V + dy, dp.Z_D + dz))
            for nm in ("DS_gate_block", "DS_gate_tower_0", "DS_gate_tower_1"):
                hit = bvh[nm].ray_cast(o, Vector((1, 0, 0)), dp.GATE_BLOCK[2] - dp.GATE_BLOCK[0] + 6.0)
                if hit[0] is not None:
                    rep["gate_passable"] = False
    # kiểm lòng bậc thang zíc-zắc thông thoáng (không có vách đá / thớ bazan đâm xuyên mặt bậc)
    rock_names = [n for n in bvh if n.startswith(("DS_basalt_", "DS_cliff_core_", "DS_black_crags_", "DS_rubble"))]
    stair_clear = True
    for (a, za, b, zb) in (dp.FLIGHT_A, dp.FLIGHT_B):
        for k in range(1, 14):
            t = k / 14.0
            uu = a[0] + (b[0] - a[0]) * t
            zz = za + (zb - za) * t + 0.12
            p = Vector((*dp.W(uu, a[1]), zz))
            for rn in rock_names:
                hit = bvh[rn].ray_cast(p, Vector((0, 0, 1)), 2.2)
                if hit[0] is not None:
                    stair_clear = False
    for u0, v0, u1, v1, zl in (dp.LANDING_1, dp.LANDING_2, dp.QUAY):
        p = Vector((*dp.W((u0 + u1) / 2, (v0 + v1) / 2), zl + 0.12))
        for rn in rock_names:
            if bvh[rn].ray_cast(p, Vector((0, 0, 1)), 2.2)[0] is not None:
                stair_clear = False
    rep["stair_clear"] = stair_clear
    # kiểm tra logic cơ học thật của Tháp Cầu Rút Đối Trọng bắc qua 2 Trụ Cầu Đá trên Kênh Biển (anh chỉ 2026-12-05):
    # (1) Khoảng kênh biển giữa 2 trụ cầu đá (x ∈ [-8.2, -2.8]) mở toang thẳng từ mặt cầu 16.8 m xuống mặt nước biển (z ~ 0 m), 0 vướng đá cầu!
    chasm_open = True
    for xu in (-7.5, -5.5, -3.5):
        for dy_c in (-2.05, 2.05):
            o_ch = Vector((*dp.W(xu, dp.BRIDGE_V + dy_c), dp.Z_D - 0.05))
            for bn in ("DS_bridge", "DS_bridge_trim"):
                if bvh[bn].ray_cast(o_ch, Vector((0, 0, -1)), 15.5)[0] is not None:
                    chasm_open = False
    # (2) Thông thủy cao >= 4.2 m xuyên suốt lòng ván cầu gỗ & Tháp Giàn Gỗ 4 Trụ vào thẳng Sân Lễ Đài
    headroom_clear = True
    for dy_h in (-0.9, 0.0, 0.9):
        for dz_h in (0.8, 2.2, 3.8):
            o_h = Vector((*dp.W(-10.5, dp.BRIDGE_V + dy_h), dp.Z_D + dz_h))
            if bvh["DS_drawbridge"].ray_cast(o_h, Vector((1, 0, 0)), 15.0)[0] is not None:
                headroom_clear = False
    # (3) Đỉnh mái Tháp Gỗ 4 Trụ đặt vững trên Trụ Cầu Phải (x ∈ [-2.5, 1.5]), sàn gỗ bắc trọn nhịp kênh từ Trụ Phải (-1.82) sang Trụ Trái (-9.26)
    db_vs = verts.get("DS_drawbridge", [])
    ridge_u = [dp.Lc(v.x, v.y)[0] for v in db_vs if v.z > dp.Z_D + 7.8]
    deck_u = [dp.Lc(v.x, v.y)[0] for v in db_vs if dp.Z_D - 0.35 < v.z < dp.Z_D + 0.25]
    rep["drawbridge_qa"] = {
        "chasm_open": chasm_open,
        "headroom_clear": headroom_clear,
        "gallows_fortress_side": bool(ridge_u and -2.5 < min(ridge_u) and max(ridge_u) < 1.8),
        "leaf_spans_chasm": bool(deck_u and min(deck_u) < -9.05 and max(deck_u) > -2.0),
    }
    # vật lơ lửng (bài học Meru): điểm đáy của vật phải sát (≤ 0,9 m) mặt một vật khác, trừ vật chạm đáy sa bàn
    for name, vs in verts.items():
        if not name.startswith(FLOAT_CHECK) or not vs:
            continue
        zmin = min(v.z for v in vs)
        if zmin <= dp.Z_BOT + 0.1:
            continue
        low = [v for v in vs if v.z < zmin + 0.05]
        low = low[:: max(1, len(low) // 24)]
        ok = sum(1 for p in low if any(t.find_nearest(p, 0.9)[0] is not None for n, t in bvh.items() if n != name))
        if ok < 0.5 * len(low):
            rep["floating"].append({"object": name, "zmin": round(zmin, 2), "supported": f"{ok}/{len(low)}"})
    return rep


def main():
    try:
        scene, t0 = kit.init_blender_optix_scene("DUN SCAITH STORM BAY FORTRESS — REAL (E6 redo)")
        ctx = dp.Ctx(scene, dp.build_materials())
        empties = {pid: kit.create_part_empty(scene, f"part_{pid}") for pid, *_ in PARTS}
        dp.build_sea(ctx, empties["sea"])
        dp.build_islands(ctx, empties["islands"])
        dp.build_longship(ctx, empties["ship"])
        dp.build_gatehouse(ctx, empties["gate_bridge"])
        dp.build_bridge(ctx, empties["gate_bridge"])
        dp.build_fortress(ctx, empties["fortress"], empties["keep"])
        dp.build_stairs(ctx, empties["fortress"])
        dp.build_court_props(ctx, empties["fortress"])
        bpy.context.view_layer.update()
        for ob in scene.objects:
            if ob.type == "MESH" and (not ob.data.materials or any(s is None for s in ob.data.materials)):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
        rep = qa_report(scene)
        rep["counts"] = dict(ctx.counts)
        rep["counts"]["cones"] = sum(1 for o in scene.objects if o.name.startswith("DS_cone_"))
        has_brazier = any(o.name.startswith("DS_brazier_") for o in scene.objects)
        has_orb_or_fire = any(
            m is not None and any(tag in m.name.lower() for tag in ("_orb", "_fire"))
            for o in scene.objects if o.type == "MESH" for m in o.data.materials
        )
        rep["no_braziers_or_indigo_orb"] = (not has_brazier) and (not has_orb_or_fire)
        rep["basalt_qa"] = dict(getattr(ctx, "basalt_qa", {}))
        rep["left_island_qa"] = dict(getattr(ctx, "left_island_qa", {}))
        rep["landmarks"] = {k: [round(float(c), 3) for c in v] for k, v in ctx.landmarks.items()}
        tris = rep["triangles"]
        print(f"[DUN_SCAITH_REAL] objects={len(scene.objects)} triangles={tris} counts={rep['counts']} floating={rep['floating']} out={rep['out_of_tray']}")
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
        print(f"=== [DUN_SCAITH_REAL] EXPORT {OUT_GLB} ({OUT_GLB.stat().st_size / 1048576:.2f} MB) in {time.time() - t0:.1f}s ===")
    finally:
        if _OWN_TMP_BAKED is not None:
            shutil.rmtree(_OWN_TMP_BAKED, ignore_errors=True)


if __name__ == "__main__":
    main()
