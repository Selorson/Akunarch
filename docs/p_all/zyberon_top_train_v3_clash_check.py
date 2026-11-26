"""Kiểm va chạm chuỗi bánh răng đỉnh A1 v3 với BẢN THẬT đã lắp đền cũ (BVH overlap, chỉ đọc, không render).

Chạy (CPU, ~20 s):
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --factory-startup ^
      --python E:\\Akunarch\\docs\\p_all\\zyberon_top_train_v3_clash_check.py

Dựng khối bao của vành g_ring, bánh g_trp, trục s_tr, vít me ls_seal, 12 vấu vành, 8 con lăn và đá phong ấn nâng
0,6 m; bỏ ZY_t3_parapet, khoét rãnh vành vào ZY_mountain_mass + má phải ZY_stair_4 rồi in mọi mảnh còn chạm.
Kết quả 2026-11-16 (Claude): chỉ còn các lỗ xuyên được phép (trục qua sàn T2, vít me qua bệ & bàn thờ, đá chạm xích).
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

REAL_GLB = r"E:\Akunarch\projects\temple-of-zyberon\temple-of-zyberon.glb"
T = Vector((1.2, 7.6, 0.0))
THETA = -135.0                       # phương vị trục đứng s_tr (trước-trái)
CUT = (5.10, 5.56, 11.29, 11.65)     # rãnh vành: r0, r1, z0, z1
CUT_TARGETS = ("ZY_mountain_mass", "ZY_stair_4_cheek_R", "ZY_stair_4_cheek_gold_R")
DROPPED = ("ZY_t3_parapet",)
ROLLER_AZ = (-170, -120, -45, -15, 5, 105, 135, 165)
# xuyên được phép: trục đi vào thân/sàn (lỗ trục), vít me qua bệ & bàn thờ, đá phong ấn ôm đầu xích
ALLOWED = {
    "s_tr": {"ZY_t2_body", "ZY_t2_cornice", "ZY_t2_top_snow"},
    "s_ls": {"ZY_t3_cornice", "ZY_t3_drum", "sanctum_marble_floor", "sandstone_tier_0", "sandstone_tier_1",
             "sandstone_tier_2", "sandstone_tier_3", "sandstone_tier_4", "sealing_altar_gold_collar",
             "sealing_altar_obsidian_base"},
    "seal_stone+0.6": {f"containment_catenary_chain_{i}" for i in range(5)},
}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=REAL_GLB)
u = Vector((math.cos(math.radians(THETA)), math.sin(math.radians(THETA)), 0.0))


def annulus(r0, r1, z0, z1, c, seg=96):
    bm = bmesh.new()
    if r0 <= 0:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r1, depth=z1 - z0)
        bmesh.ops.translate(bm, vec=Vector((c.x, c.y, (z0 + z1) / 2)), verts=bm.verts)
    else:
        rings = [[bm.verts.new((c.x + r * math.cos(2 * math.pi * k / seg), c.y + r * math.sin(2 * math.pi * k / seg), z))
                  for k in range(seg)] for r in (r0, r1) for z in (z0, z1)]
        ib, it, ob, ot = rings
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new([ob[k], ob[j], ot[j], ot[k]])
            bm.faces.new([ib[j], ib[k], it[k], it[j]])
            bm.faces.new([it[k], ot[k], ot[j], it[j]])
            bm.faces.new([ib[j], ob[j], ob[k], ib[k]])
    return bm


def as_object(bm, name):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def tree_of_bm(bm):
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


# 1. bỏ lan can T3, khoét rãnh vành
for n in DROPPED:
    bpy.data.objects.remove(bpy.data.objects[n])
cutter = as_object(annulus(CUT[0], CUT[1], CUT[2], CUT[3], T, 128), "CW_ring_channel_cutter")
for n in CUT_TARGETS:
    ob = bpy.data.objects[n]
    mod = ob.modifiers.new("ring_channel", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cutter
    with bpy.context.temp_override(object=ob, active_object=ob):
        bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.data.objects.remove(cutter)

# 2. khối bao bộ máy mới
dg = bpy.context.evaluated_depsgraph_get()
pin = T + u * 5.88
probes = {
    "g_ring": annulus(5.193, 5.46, 11.34, 11.50, T),
    "tholos_ring_lugs": annulus(5.23, 5.43, 11.50, 11.60, T),
    "g_trp": annulus(0, 0.54, 11.33, 11.51, pin),
    "s_tr": annulus(0, 0.07, 5.45, 11.62, pin, 24),
    "s_ls": annulus(0, 0.075, 10.45, 13.40, T, 24),
}
for az in ROLLER_AZ:
    probes[f"roller_{az}"] = annulus(0, 0.11, 11.13, 11.32, T + Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0)) * 5.33, 24)
stone = next(o for o in bpy.data.objects if o.name.startswith("sculpted_sealing_stone_monolith"))
bm = bmesh.new()
bm.from_object(stone, dg)
bm.transform(Matrix.Translation((0, 0, 0.6)) @ stone.matrix_world)
probes["seal_stone+0.6"] = bm

trees = {}
for ob in bpy.data.objects:
    if ob.type == "MESH" and len(ob.data.polygons) and ob is not stone:
        b = bmesh.new()
        b.from_object(ob, dg)
        b.transform(ob.matrix_world)
        trees[ob.name] = tree_of_bm(b)

bad = 0
for name, bm in probes.items():
    t = tree_of_bm(bm)
    hits = sorted(n for n, tr in trees.items() if t.overlap(tr))
    extra = [h for h in hits if h not in ALLOWED.get(name, set())]
    bad += len(extra)
    print(f"[CLASH] {name:18s} {'OK' if not extra else 'CHẠM ' + ', '.join(extra)}")
print(f"[CLASH] tổng mảnh chạm ngoài danh sách được phép: {bad}")
