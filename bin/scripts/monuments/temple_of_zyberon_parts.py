"""
Bộ hàm dựng Đại Quần Thể Đền Ngũ Giác Zyberon & Đỉnh Tuyết Đen Tabaoki (A1 `temple-of-zyberon`)
Dùng chung cho BẢN THẬT (`monuments/assemble_temple_of_zyberon.py`) và BẢN CƠ KHÍ (`clockwork/temple_of_zyberon_mechanism_parts.py`).

Nguồn: `E:\\Akunarch\\docs\\p_all\\wave1_design.md` (mục A1, 0,045 m/px, 42×42×24 m) &
ground truth `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_a1_zyberon_tabaoki_complex_{real,clockwork}_hero.jpg`.
Luật cứng:
- KHÔNG khắc chữ Vương (王) lên cổng hay bậc chính.
- Chống spoil (L2, L4): không tượng Zyberon, không 5 cây thương trọng lực, không hộp phong ấn / lọ bắt linh hồn.
- Khối đá phong ấn trong tholos: đá đen vân đỏ đúng concept, emission <= 0.3, không thêm khối sáng nào khác.
- Vòm tholos 8 sườn cố định (L3, không xòe cánh hoa).
- Nhập `.glb` TRELLIS: đặt `rotation_mode = 'XYZ'` TRƯỚC khi xoay, mặt trước hướng -Y, quay mặt ra ngoài (`test_sculpts_face_outward`).
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
MONUMENTS_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path(r"E:\Akunarch\bin\scripts\monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import _monument_builders as mb  # noqa: E402

SLUG = "temple-of-zyberon"
PROJ_DIR = Path(r"E:\Akunarch\projects") / SLUG
SCULPT_DIRS = (
    PROJ_DIR / "parts",
    PROJ_DIR / "clockwork" / "parts",
)

# ---------------- mốc kích thước (m) ----------------
BASE_SIZE = 42.0
BASE_HALF = 21.0
Z_BASE_BOT = -1.2
Z_GROUND = 0.0

PENT_R = 17.0
Z_WALL_TOP = 5.0
Z_PARAPET_TOP = 6.0
TOWER_R = 1.6          # Ø 3,2 m
Z_TOWER_TOP = 7.5

# Nền bậc 3 tầng (lệch về sau-phải, tựa núi Tabaoki — chừa thoáng trọn mặt sân cho 9 bánh răng sân)
T1_CENTER = (0.0, 4.3)
T1_SIZE = (20.4, 15.4)
Z_T1 = 4.0

T2_CENTER = (0.8, 5.45)
T2_SIZE = (14.8, 12.0)
Z_T2 = 8.0

T3_CENTER = (1.2, 7.6)
T3_R = 5.5             # Ø 11 m
Z_T3 = 11.0

# Tholos trên đỉnh T3
THOLOS_PODIUM_R = 4.5  # Ø 9 m, 3 bậc
Z_THOLOS_FLR = 12.2
THOLOS_COL_R = 3.25
THOLOS_COL_H = 5.0     # 8 cột cao 5 m
Z_THOLOS_RING = 17.2
Z_DOME_BASE = 17.8
DOME_R = 3.75          # Ø 7,5 m
Z_DOME_TOP = 21.3
Z_SPIRE_APEX = 24.0    # đỉnh chóp z ≈ 24 m

# 5 đỉnh tường ngũ giác (bán kính ngoại tiếp ~17 m, bám bố cục concept 3/4)
PENT_VERTS: list[tuple[float, float]] = [
    (2.4, -15.2),     # T0: góc đáy trước-giữa
    (-14.8, -14.2),   # T1: góc trước-trái
    (-15.6, 2.8),     # T2: góc sau-trái
    (-2.2, 16.4),     # T3: góc đỉnh sau
    (15.2, -3.6),     # T4: góc trước-phải
]

# 9 vị trí bánh răng sân (dùng chung toạ độ 1:1 cho mâm lư đồng trên sân và 9 trục s_c1..s_c9 bản cơ khí)
COURTYARD_GEAR_CENTERS: list[tuple[float, float, float]] = [
    (-8.8, -8.8, 1.92),
    (-5.2, -8.8, 1.68),
    (-5.2, -5.68, 1.44),
    (-1.2, -10.2, 1.92),
    (2.4, -10.2, 1.68),
    (2.4, -7.08, 1.44),
    (6.4, -8.8, 1.92),
    (6.4, -5.2, 1.68),
    (9.52, -5.2, 1.44),
]

# 6 cột đèn đồng quanh bệ sa bàn
LAMP_POST_PLACEMENTS: list[tuple[float, float, float]] = [
    (-9.6, -16.6, Z_GROUND),
    (0.2, -16.6, Z_GROUND),
    (-19.2, -13.2, Z_GROUND),
    (-17.8, 0.8, Z_GROUND),
    (11.8, -18.8, Z_GROUND),
    (19.2, 5.2, Z_GROUND),
]

# 6 thông phủ tuyết dáng tầng trên sườn núi đá đen Tabaoki
SNOW_PINE_PLACEMENTS: list[tuple[float, float, float, float]] = [
    (13.2, 2.2, 2.4, 7.6),
    (15.6, 6.4, 3.2, 8.2),
    (18.2, 9.8, 1.8, 6.8),
    (10.8, 13.8, 6.0, 7.4),
    (-3.8, 14.2, 4.5, 6.6),
    (-7.6, 9.6, 3.6, 6.2),
]

# 3 cây lá vàng + 3 cây lá đỏ thẫm
GOLD_TREE_PLACEMENTS: list[tuple[float, float, float, float]] = [
    (7.6, -15.6, Z_GROUND, 6.2),
    (-17.6, -8.8, Z_GROUND, 5.8),
    (17.8, 7.6, 1.2, 5.4),
]

CRIMSON_TREE_PLACEMENTS: list[tuple[float, float, float, float]] = [
    (13.4, -12.2, Z_GROUND, 5.6),
    (-17.2, -3.2, Z_GROUND, 5.2),
    (-11.8, 8.2, 2.2, 4.8),
]


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict


# ---------------- vật liệu PBR ----------------

def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    # Đá phong ấn đen vân đỏ trong tholos: emission <= 0.3 theo đúng L2
    seal_stone = kit.build_masked_rune_stone_material(
        "ZY_seal_stone",
        "rock_face_03",
        stone_linear_rgb=(0.035, 0.028, 0.032),
        rune_core_rgb=(0.75, 0.06, 0.04),
        rune_edge_rgb=(0.95, 0.22, 0.08),
        emit_strength=0.28,
        metallic=0.08,
        rough_bias=0.06,
        res=512,
    )
    return {
        "basalt": ph("ZY_basalt", "castle_wall_slates", base_override_linear=(0.11, 0.12, 0.145), contrast=1.35, ao_strength=0.42, res=512),
        "basalt_trim": ph("ZY_basalt_trim", "old_stone_wall_02", base_override_linear=(0.22, 0.23, 0.265), contrast=1.28, ao_strength=0.35, res=512),
        "mountain_rock": ph("ZY_mountain_rock", "rock_face_03", base_override_linear=(0.075, 0.085, 0.11), contrast=1.55, ao_strength=0.48, res=512),
        "snow": ph("ZY_snow", "marble_01", base_override_linear=(0.94, 0.96, 0.99), metallic=0.0, contrast=1.04, ao_strength=0.12, rough_scale=0.52, rough_bias=0.12, res=512),
        "courtyard_marble": ph("ZY_courtyard_marble", "marble_01", base_override_linear=(0.91, 0.93, 0.97), metallic=0.0, contrast=1.06, ao_strength=0.15, rough_scale=0.46, rough_bias=0.08, res=512),
        "column_marble": ph("ZY_column_marble", "large_sandstone_blocks_01", base_override_linear=(0.74, 0.62, 0.46), contrast=1.18, res=512),
        "gold": ph("ZY_gold", "metal_plate_02", base_override_linear=(0.88, 0.66, 0.24), metallic=0.82, rough_scale=0.40, rough_bias=0.05, contrast=1.15, ao_strength=0.25, res=512),
        "bronze": ph("ZY_bronze", "metal_plate_02", base_override_linear=(0.72, 0.48, 0.18), metallic=0.80, rough_scale=0.44, rough_bias=0.06, contrast=1.18, ao_strength=0.28, res=512),
        "iron": ph("ZY_iron", "metal_plate_02", base_override_linear=(0.08, 0.085, 0.10), metallic=0.85, rough_scale=0.75, res=512),
        "bark": ph("ZY_bark", "bark_brown_02", base_override_linear=(0.14, 0.10, 0.075), contrast=1.25, res=512),
        "pine_green": ph("ZY_pine_green", "aerial_grass_rock", base_override_linear=(0.08, 0.16, 0.11), contrast=1.25, res=512),
        "gold_leaf": ph("ZY_gold_leaf", "mossy_rock", base_override_linear=(0.82, 0.54, 0.14), metallic=0.28, rough_scale=0.60, contrast=1.3, res=512),
        "crimson_leaf": ph("ZY_crimson_leaf", "mossy_rock", base_override_linear=(0.52, 0.07, 0.11), metallic=0.20, rough_scale=0.65, contrast=1.3, res=512),
        "seal_stone": seal_stone,
    }


# ---------------- tiện ích hình học (mẫu chuẩn P0) ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
    if parent is not None:
        e.parent = parent
    return e


def _finish(ctx: Ctx, bm, name: str, mat, parent, uv_scale=0.34, smooth=False, location=(0, 0, 0), rotation=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.rotation_mode = "XYZ"
    obj.location = location
    obj.rotation_euler = rotation
    ctx.scene.collection.objects.link(obj)
    kit.apply_box_uv_and_mat(obj, ctx.mats[mat] if isinstance(mat, str) else mat, uv_scale=uv_scale)
    if parent is not None:
        obj.parent = parent
    return obj


def box(ctx: Ctx, name: str, center, size, mat: str, parent, rot=(0, 0, 0), bevel=0.02, uv=0.34):
    obj = kit.add_beveled_box(ctx.scene, name, center, size, ctx.mats[mat], parent, rot_xyz=rot, bevel=bevel, uv_scale=uv)
    obj.rotation_mode = "XYZ"
    return obj


def prism(ctx: Ctx, name: str, sides: int, r_out: float, z0: float, z1: float, mat: str, parent,
          r_in=0.0, r_top=None, rot=0.0, bevel=0.02, uv=0.3, location=(0.0, 0.0, 0.0)):
    obj = kit.add_prism_ring(
        ctx.scene, name, r_out, r_in, z0, z1, sides=sides, bevel=bevel, rot_offset=rot,
        r_outer_top=r_top, r_inner_top=None if r_top is None else (r_in if r_in > 0 else 0.0),
    )
    obj.rotation_mode = "XYZ"
    obj.location = location
    kit.apply_box_uv_and_mat(obj, ctx.mats[mat], uv_scale=uv)
    if parent is not None:
        obj.parent = parent
    return obj


def lathe(ctx: Ctx, name: str, profile: list[tuple[float, float]], mat: str, parent,
          segments=24, location=(0, 0, 0), rotation=(0, 0, 0), uv=0.6, smooth=True):
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([
                bm.verts.new((r * math.cos(2 * math.pi * k / segments), r * math.sin(2 * math.pi * k / segments), z))
                for k in range(segments)
            ])
    for a, b in zip(rings, rings[1:]):
        for k in range(segments):
            kn = (k + 1) % segments
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new([a[0], b[k], b[kn]])
            elif len(b) == 1:
                bm.faces.new([a[k], b[0], a[kn]])
            else:
                bm.faces.new([a[k], b[k], b[kn], a[kn]])
    return _finish(ctx, bm, name, mat, parent, uv_scale=uv, smooth=smooth, location=location, rotation=rotation)


def find_sculpt_path(candidates: tuple[str, ...]) -> Path | None:
    """Tìm file `.glb` nặn TRELLIS.2 trong `projects/<slug>/parts/` hoặc `clockwork/parts/`."""
    for d in SCULPT_DIRS:
        if not d.is_dir():
            continue
        for c in candidates:
            p = d / c
            if p.is_file():
                return p
        for f in sorted(d.glob("*.glb")):
            low = f.stem.lower()
            if any(k in low for k in candidates):
                return f
    return None


def _drop_small_islands(me, frac: float):
    bm = bmesh.new()
    bm.from_mesh(me)
    seen, islands = set(), []
    for f in bm.faces:
        if f in seen:
            continue
        stack, isl = [f], []
        seen.add(f)
        while stack:
            cur = stack.pop()
            isl.append(cur)
            for e in cur.edges:
                for nb in e.link_faces:
                    if nb not in seen:
                        seen.add(nb)
                        stack.append(nb)
        vs = {v for fc in isl for v in fc.verts}
        lo = Vector((min(v.co.x for v in vs), min(v.co.y for v in vs), min(v.co.z for v in vs)))
        hi = Vector((max(v.co.x for v in vs), max(v.co.y for v in vs), max(v.co.z for v in vs)))
        islands.append(((hi - lo).length, isl))
    if islands:
        big = max(d for d, _ in islands)
        dead = [f for d, isl in islands if d < frac * big for f in isl]
        if dead:
            bmesh.ops.delete(bm, geom=dead, context="FACES")
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
            bm.to_mesh(me)
    bm.free()


def import_sculpt(
    ctx: Ctx,
    path: Path,
    name: str,
    decimate: float,
    height: float | None = None,
    width: float | None = None,
    depth: float | None = None,
    min_island: float = 0.12,
    fallback_mat: str = "bronze",
    max_tris: int | None = None,
) -> bpy.types.Object:
    """Nhập mesh `.glb` TRELLIS.2, đặt `rotation_mode = 'XYZ'` TRƯỚC khi xoay (L8), đáy-giữa tại gốc, mặt trước hướng -Y."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"{path.name}: không có mesh.")
    if len(meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for m in meshes:
            m.select_set(True)
        ctx.scene.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
        ob = ctx.scene.view_layer.objects.active
    else:
        ob = meshes[0]
    bpy.context.view_layer.update()
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.rotation_mode = "XYZ"   # Bắt buộc L8: đặt XYZ trước khi gán rotation_euler
    for o in new:
        if o is not ob and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    ctx.scene.collection.objects.link(ob)
    if min_island > 0:
        _drop_small_islands(ob.data, min_island)
    co = [v.co for v in ob.data.vertices]
    mn = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    mx = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    dz = max(1e-4, mx.z - mn.z)
    dx = max(1e-4, mx.x - mn.x)
    dy = max(1e-4, mx.y - mn.y)
    k = height / dz if height else (width / dx if width else 1.0)
    ky = depth / dy if depth else k
    ob.data.transform(
        Matrix.Diagonal((k, ky, k, 1.0))
        @ Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))
    )
    ob.data.calc_loop_triangles()
    raw_tris = max(1, len(ob.data.loop_triangles))
    eff_ratio = decimate
    if max_tris is not None and raw_tris > max_tris:
        eff_ratio = min(eff_ratio, max_tris / raw_tris)
    if 0.0 < eff_ratio < 0.99:
        mod = ob.modifiers.new("decimate", "DECIMATE")
        mod.ratio = max(0.005, eff_ratio)
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.clear()
        old, ob.data = ob.data, me
        bpy.data.meshes.remove(old)
    # Bảo đảm mọi slot vật liệu đều có baseColorTexture
    has_tex = False
    for m in ob.data.materials:
        if m and m.use_nodes:
            for nd in m.node_tree.nodes:
                if nd.type == "TEX_IMAGE" and nd.image is not None:
                    has_tex = True
    if not has_tex:
        ob.data.materials.clear()
        kit.apply_box_uv_and_mat(ob, ctx.mats[fallback_mat], uv_scale=0.5)
    ob.name = ob.data.name = name
    return ob


def place_outward_instances(ctx: Ctx, src: bpy.types.Object, placements: list[tuple], parent, prefix: str, mat_override=None):
    """Đặt các bản sao dùng chung mesh (hoặc đổi vật liệu) quay mặt trước (-Y) hướng thẳng ra ngoài tâm (0,0)."""
    out = []
    mesh_data = src.data
    if mat_override is not None:
        mesh_data = src.data.copy()
        mesh_data.materials.clear()
        mesh_data.materials.append(ctx.mats[mat_override] if isinstance(mat_override, str) else mat_override)
    for i, item in enumerate(placements):
        x, y, z = item[0], item[1], item[2]
        sc = item[3] if len(item) > 3 else 1.0
        if i == 0 and src.parent is None:
            ob = src
            ob.data = mesh_data
            ob.name = f"{prefix}_{i}"
        else:
            ob = bpy.data.objects.new(f"{prefix}_{i}", mesh_data)
            ctx.scene.collection.objects.link(ob)
        ob.rotation_mode = "XYZ"   # L8: đặt XYZ trước khi xoay
        rz = math.atan2(y, x) + math.pi / 2.0
        ob.location = (x, y, z)
        ob.rotation_euler = (0.0, 0.0, rz)
        ob.scale = (sc, sc, sc)
        if parent is not None:
            ob.parent = parent
        out.append(ob)
    return out


# ---------------- 1. Bệ sa bàn vuông 42×42 m + thềm tuyết trắng + sân cẩm thạch tuyết + dải khảm vàng ----------------

def build_base_plinth(ctx: Ctx, parent) -> bpy.types.Object:
    g = group(ctx, "ZY_base_grp", parent)
    # Đế hộp dưới của bệ sa bàn vuông 42×42 m (z = -1.20 → -0.52 m để lòng sân 0 → -0.52 m thông thoáng cho bộ máy cơ khí)
    box(ctx, "ZY_base_plinth", (0.0, 0.0, -0.86), (BASE_SIZE, BASE_SIZE, 0.68), "basalt", g, bevel=0.04, uv=0.22)
    rim_t = 0.44
    for tag, rc, rsz in (
        ("S", (0.0, -BASE_HALF + 0.5 * rim_t, -0.26), (BASE_SIZE, rim_t, 0.52)),
        ("N", (0.0, BASE_HALF - 0.5 * rim_t, -0.26), (BASE_SIZE, rim_t, 0.52)),
        ("W", (-BASE_HALF + 0.5 * rim_t, 0.0, -0.26), (rim_t, BASE_SIZE - 2.0 * rim_t, 0.52)),
        ("E", (BASE_HALF - 0.5 * rim_t, 0.0, -0.26), (rim_t, BASE_SIZE - 2.0 * rim_t, 0.52)),
    ):
        box(ctx, f"ZY_base_plinth_rim_{tag}", rc, rsz, "basalt", g, bevel=0.02, uv=0.22)
    box(ctx, "ZY_base_plinth_lip", (0.0, -BASE_HALF - 0.06, -0.04), (BASE_SIZE + 0.32, 0.24, 0.10), "basalt_trim", g, bevel=0.015)
    box(ctx, "ZY_base_plinth_lip_N", (0.0, BASE_HALF + 0.06, -0.04), (BASE_SIZE + 0.32, 0.24, 0.10), "basalt_trim", g, bevel=0.015)
    box(ctx, "ZY_base_plinth_lip_W", (-BASE_HALF - 0.06, 0.0, -0.04), (0.24, BASE_SIZE + 0.32, 0.10), "basalt_trim", g, bevel=0.015)
    box(ctx, "ZY_base_plinth_lip_E", (BASE_HALF + 0.06, 0.0, -0.04), (0.24, BASE_SIZE + 0.32, 0.10), "basalt_trim", g, bevel=0.015)
    box(ctx, "ZY_base_plinth_foot", (0.0, 0.0, -1.16), (BASE_SIZE + 0.5, BASE_SIZE + 0.5, 0.12), "gold", g, bevel=0.02)

    # Thềm cẩm thạch trắng phủ tuyết quanh chân tường ngoài (Bản cơ khí bỏ `ZY_outer_snow_apron` để thay thềm đá phiến cơ khí)
    snow_apron_g = group(ctx, "ZY_outer_snow_apron", g)
    box(ctx, "ZY_outer_snow_slab", (0.0, 0.0, -0.25), (BASE_SIZE - 0.72, BASE_SIZE - 0.72, 0.52),
        "snow", snow_apron_g, bevel=0.02, uv=0.16)
    for idx_t, (tx, ty, tz, _th) in enumerate(GOLD_TREE_PLACEMENTS + CRIMSON_TREE_PLACEMENTS):
        if tz <= 0.1:
            box(ctx, f"ZY_tree_planter_{idx_t}", (tx, ty, 0.14), (2.7, 2.7, 0.28), "basalt_trim", snow_apron_g, bevel=0.02)
            box(ctx, f"ZY_tree_planter_snow_{idx_t}", (tx, ty, 0.29), (2.25, 2.25, 0.06), "snow", snow_apron_g, bevel=0.01)

    # Mặt lát cẩm thạch trắng phủ tuyết trong sân ngũ giác (tam giác hoá ngược chiều kim đồng hồ để pháp tuyến đỉnh luôn +Z hướng lên!)
    ccw_pent = list(reversed(PENT_VERTS))
    bm = bmesh.new()
    z_bot, z_top = -0.46, 0.055
    v_bot = [bm.verts.new((x * 0.97, y * 0.97, z_bot)) for x, y in ccw_pent]
    v_top = [bm.verts.new((x * 0.97, y * 0.97, z_top)) for x, y in ccw_pent]
    c_bot = bm.verts.new((-0.5, -1.5, z_bot))
    c_top = bm.verts.new((-0.5, -1.5, z_top))
    for k in range(5):
        kn = (k + 1) % 5
        bm.faces.new([c_top, v_top[k], v_top[kn]])
        bm.faces.new([c_bot, v_bot[kn], v_bot[k]])
        bm.faces.new([v_bot[k], v_bot[kn], v_top[kn], v_top[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for fc in bm.faces:
        if fc.calc_center_median().z > 0.04 and fc.normal.z < 0.0:
            fc.normal_flip()
    _finish(ctx, bm, "ZY_courtyard_paving", "courtyard_marble", g, uv_scale=0.16)

    # 2 dải khảm vàng hoa văn chữ X viền ở thềm trước-trái & trước-phải (hai bên cầu thang ngoài)
    inlay_specs = [
        ("ZY_gold_inlay_strip_0", (-13.6, -18.0, 0.04), (9.2, 2.2, 0.06), 0.068),
        ("ZY_gold_inlay_strip_1", (3.6, -18.2, 0.04), (10.4, 2.2, 0.06), -0.05),
    ]
    for sname, center, sz, rz in inlay_specs:
        sg = group(ctx, sname, g)
        box(ctx, f"{sname}_slab", center, sz, "basalt", sg, rot=(0, 0, rz), bevel=0.01)
        box(ctx, f"{sname}_border", (center[0], center[1], center[2] - 0.01), (sz[0] + 0.22, sz[1] + 0.22, 0.04),
            "gold", sg, rot=(0, 0, rz), bevel=0.008)
        n_cells = 5
        cell_w = (sz[0] - 0.5) / n_cells
        for ic in range(n_cells):
            dx = -0.5 * (sz[0] - 0.5) + (ic + 0.5) * cell_w
            cx = center[0] + dx * math.cos(rz)
            cy = center[1] + dx * math.sin(rz)
            for sgn in (-1, 1):
                box(ctx, f"{sname}_x_{ic}_{'a' if sgn < 0 else 'b'}", (cx, cy, center[2] + 0.032),
                    (cell_w * 0.92, 0.09, 0.025), "gold", sg, rot=(0, 0, rz + sgn * 0.42), bevel=0.005)

    # 4 dải đường đá đen viền khảm vàng chéo nổi bật trên nền tuyết trắng của sân (Bản cơ khí nằm trong DROP)
    gold_paths = [
        ((-3.6, -10.6, 0.07), (1.55, 6.2, 0.04), 0.34),
        ((-7.6, -8.2, 0.07), (1.10, 10.6, 0.04), -0.62),
        ((2.2, -8.6, 0.07), (1.10, 10.6, 0.04), 0.66),
        ((6.8, -7.2, 0.07), (1.05, 8.8, 0.04), -0.35),
    ]
    for i, (c, sz, rz) in enumerate(gold_paths):
        pg = group(ctx, f"ZY_gold_path_{i}", g)
        box(ctx, f"ZY_gold_path_core_{i}", c, sz, "basalt", pg, rot=(0, 0, rz), bevel=0.008)
        nx, ny = math.cos(rz), math.sin(rz)
        for sgn, tag in ((-1.0, "L"), (1.0, "R")):
            off = sgn * (0.5 * sz[0] + 0.07)
            box(ctx, f"ZY_gold_path_trim_{i}_{tag}", (c[0] + off * nx, c[1] + off * ny, c[2] + 0.008),
                (0.14, sz[1] + 0.08, 0.045), "gold", pg, rot=(0, 0, rz), bevel=0.005)
    return g


# ---------------- 2. Tường ngoài ngũ giác + 5 tháp góc tròn + Cầu thang ngoài ----------------

def _build_wall_segment_with_arcade(
    ctx: Ctx, name: str, p0: tuple[float, float], p1: tuple[float, float], parent,
    z0=0.0, z1=Z_WALL_TOP, z_par=Z_PARAPET_TOP, thick=1.35, gate_gap: tuple[float, float] | None = None,
):
    seg_grp = group(ctx, name, parent)
    v0, v1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
    d = v1 - v0
    L = d.length
    ang = math.atan2(d.y, d.x)
    u = d.normalized()

    def build_span(sub_name: str, s0: float, s1: float):
        span_len = s1 - s0
        if span_len < 0.8:
            return
        mid = v0 + u * (0.5 * (s0 + s1))
        # Thân tường chính
        box(ctx, f"{sub_name}_body", (mid.x, mid.y, 0.5 * (z0 + z1)), (span_len, thick, z1 - z0),
            "basalt", seg_grp, rot=(0, 0, ang), bevel=0.025)
        # Gờ vàng đỉnh tường + lan can
        box(ctx, f"{sub_name}_cornice", (mid.x, mid.y, z1 + 0.08), (span_len + 0.1, thick + 0.24, 0.18),
            "gold", seg_grp, rot=(0, 0, ang), bevel=0.015)
        for side_s, tag in ((-1.0, "out"), (1.0, "in")):
            n_off = Vector((-u.y * side_s, u.x * side_s, 0.0)) * (0.5 * thick - 0.14)
            pm = mid + n_off
            box(ctx, f"{sub_name}_parapet_{tag}", (pm.x, pm.y, 0.5 * (z1 + z_par)),
                (span_len, 0.26, z_par - z1), "basalt_trim", seg_grp, rot=(0, 0, ang), bevel=0.015)
        # Cột âm (pilasters) dọc mặt tường tạo ô cột âm đúng concept
        n_bays = max(2, int(span_len / 2.2))
        for ib in range(n_bays + 1):
            pos = v0 + u * (s0 + span_len * (ib / n_bays))
            box(ctx, f"{sub_name}_pilaster_{ib}", (pos.x, pos.y, 0.5 * (z0 + z1)),
                (0.38, thick + 0.28, z1 - z0 - 0.15), "basalt_trim", seg_grp, rot=(0, 0, ang), bevel=0.015)

    if gate_gap is not None:
        g0, g1 = gate_gap
        build_span(f"{name}_L", 0.0, g0)
        build_span(f"{name}_R", g1, L)
        # Trụ cổng hai bên cầu thang ngoài (KHÔNG khắc chữ Vương 王)
        for s_pos, tag in ((g0, "pierL"), (g1, "pierR")):
            pp = v0 + u * s_pos
            box(ctx, f"{name}_{tag}", (pp.x, pp.y, 0.5 * (z0 + z_par + 0.5)), (1.15, thick + 0.45, z_par - z0 + 0.5),
                "basalt_trim", seg_grp, rot=(0, 0, ang), bevel=0.025)
            box(ctx, f"{name}_{tag}_cap", (pp.x, pp.y, z_par + 0.58), (1.32, thick + 0.62, 0.18),
                "gold", seg_grp, rot=(0, 0, ang), bevel=0.015)
    else:
        build_span(name, 0.0, L)
    return seg_grp


def build_pentagon_wall_and_towers(ctx: Ctx, parent) -> bpy.types.Object:
    g = group(ctx, "ZY_pentagon_grp", parent)
    # 5 cạnh tường ngũ giác (cạnh 0 nối T1 -> T0 có cổng cầu thang ngoài)
    wall_pairs = [
        (PENT_VERTS[1], PENT_VERTS[0], (6.2, 11.2)),
        (PENT_VERTS[0], PENT_VERTS[4], None),
        (PENT_VERTS[4], PENT_VERTS[3], None),
        (PENT_VERTS[3], PENT_VERTS[2], None),
        (PENT_VERTS[2], PENT_VERTS[1], None),
    ]
    for i, (p0, p1, gap) in enumerate(wall_pairs):
        _build_wall_segment_with_arcade(ctx, f"ZY_pentagon_wall_{i}", p0, p1, g, gate_gap=gap)

    # 5 tháp góc tròn Ø 3,2 m, cao 7,5 m, có lỗ châu mai
    for i, (tx, ty) in enumerate(PENT_VERTS):
        tg = group(ctx, f"ZY_corner_tower_{i}", g)
        prism(ctx, f"ZY_corner_tower_{i}_base", 16, TOWER_R * 1.12, 0.0, 1.2, "basalt_trim", tg, bevel=0.02, location=(tx, ty, 0.0))
        prism(ctx, f"ZY_corner_tower_{i}_shaft", 16, TOWER_R, 1.2, Z_TOWER_TOP - 0.65, "basalt", tg, bevel=0.02, location=(tx, ty, 0.0))
        prism(ctx, f"ZY_corner_tower_{i}_ring", 16, TOWER_R * 1.08, Z_TOWER_TOP - 0.65, Z_TOWER_TOP - 0.42, "gold", tg, bevel=0.015, location=(tx, ty, 0.0))
        prism(ctx, f"ZY_corner_tower_{i}_crown", 16, TOWER_R * 1.05, Z_TOWER_TOP - 0.42, Z_TOWER_TOP, "basalt_trim", tg, r_in=TOWER_R * 0.78, bevel=0.015, location=(tx, ty, 0.0))
        for m in range(8):
            a = 2.0 * math.pi * m / 8.0
            mx = tx + (TOWER_R * 0.92) * math.cos(a)
            my = ty + (TOWER_R * 0.92) * math.sin(a)
            box(ctx, f"ZY_corner_tower_{i}_merlon_{m}", (mx, my, Z_TOWER_TOP + 0.22), (0.34, 0.52, 0.44),
                "basalt_trim", tg, rot=(0, 0, a), bevel=0.01)
    return g


def build_flight_of_stairs(
    ctx: Ctx, name: str, p_start: tuple[float, float, float], p_end: tuple[float, float, float],
    width: float, n_steps: int, parent, mat_step="basalt_trim", mat_cheek="basalt", mat_trim="gold",
) -> bpy.types.Object:
    sg = group(ctx, name, parent)
    v0, v1 = Vector(p_start), Vector(p_end)
    dv = v1 - v0
    horiz = Vector((dv.x, dv.y, 0.0))
    run = max(0.2, horiz.length)
    rise = dv.z
    ang = math.atan2(dv.y, dv.x)
    u = horiz.normalized()
    n_perp = Vector((-u.y, u.x, 0.0))
    step_run = run / n_steps
    step_rise = rise / n_steps

    for k in range(n_steps):
        f = (k + 0.5) / n_steps
        pos = v0 + u * (f * run)
        z_top = v0.z + (k + 1) * step_rise
        h_k = z_top - v0.z
        box(ctx, f"{name}_step_{k}", (pos.x, pos.y, v0.z + 0.5 * h_k),
            (step_run * 1.05, width, max(0.12, h_k)), mat_step, sg, rot=(0, 0, ang), bevel=0.01)

    # Hai má thang (cheek walls) + viền vàng
    slope = math.atan2(rise, run)
    diag = math.hypot(run, rise)
    mid = 0.5 * (v0 + v1)
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        off = n_perp * (sgn * (0.5 * width + 0.22))
        box(ctx, f"{name}_cheek_{tag}", (mid.x + off.x, mid.y + off.y, mid.z + 0.18),
            (diag + 0.3, 0.42, 0.65), mat_cheek, sg, rot=(0.0, -slope, ang), bevel=0.015)
        box(ctx, f"{name}_cheek_gold_{tag}", (mid.x + off.x, mid.y + off.y, mid.z + 0.54),
            (diag + 0.34, 0.48, 0.10), mat_trim, sg, rot=(0.0, -slope, ang), bevel=0.008)
    return sg


def build_outer_stair(ctx: Ctx, parent) -> bpy.types.Object:
    """Cầu thang ngoài lên sân (trước-trái), tuyệt đối KHÔNG khắc chữ Vương (王)."""
    return build_flight_of_stairs(
        ctx, "ZY_outer_stair",
        p_start=(-5.8, -19.6, 0.0),
        p_end=(-5.2, -13.2, 1.4),
        width=4.2,
        n_steps=14,
        parent=parent,
    )


# ---------------- 3. Hành lang cột chữ L (trái 12 cột, phải 8 cột) + 4 Điện lửa ----------------

def _build_l_colonnade(
    ctx: Ctx, name: str, corner_xy: tuple[float, float], arm1_end: tuple[float, float], arm2_end: tuple[float, float],
    n1: int, n2: int, z0: float, col_h: float, col_idx_start: int, parent,
) -> int:
    cg = group(ctx, name, parent)
    c_pt = Vector((corner_xy[0], corner_xy[1], z0))
    a1 = Vector((arm1_end[0], arm1_end[1], z0))
    a2 = Vector((arm2_end[0], arm2_end[1], z0))

    pts = [a1 + (c_pt - a1) * (i / max(1, n1 - 1)) for i in range(n1)]
    pts += [c_pt + (a2 - c_pt) * ((j + 1) / max(1, n2)) for j in range(n2)]

    idx = col_idx_start
    for p in pts:
        # Dùng cột rãnh cổ điển nhưng đặt trực tiếp ở toạ độ Blender world
        col = mb.add_fluted_classical_column(
            ctx.scene, f"ZY_colonnade_col_{idx}", (0.0, 0.0, 0.0), col_h, 0.26,
            ctx.mats["column_marble"], ctx.mats["gold"], cg, n_flutes=16,
        )
        col.rotation_mode = "XYZ"
        col.location = (p.x, p.y, z0)
        col.rotation_euler = (0.0, 0.0, 0.0)
        neck = bpy.data.objects.get(f"ZY_colonnade_col_{idx}_gold_neck")
        if neck is not None:
            neck.location = (p.x, p.y, z0)
        idx += 1

    # Mái phẳng chữ L + viền vàng
    for arm_tag, p_a, p_b in (("arm1", a1, c_pt), ("arm2", c_pt, a2)):
        dv = p_b - p_a
        L = dv.length + 1.4
        ang = math.atan2(dv.y, dv.x)
        mid = 0.5 * (p_a + p_b)
        box(ctx, f"{name}_plinth_{arm_tag}", (mid.x, mid.y, z0 + 0.18), (L, 2.2, 0.36),
            "basalt_trim", cg, rot=(0, 0, ang), bevel=0.015)
        box(ctx, f"{name}_roof_{arm_tag}", (mid.x, mid.y, z0 + col_h + 0.38), (L + 0.2, 2.4, 0.48),
            "basalt", cg, rot=(0, 0, ang), bevel=0.02)
        box(ctx, f"{name}_trim_{arm_tag}", (mid.x, mid.y, z0 + col_h + 0.68), (L + 0.35, 2.55, 0.16),
            "gold", cg, rot=(0, 0, ang), bevel=0.01)
    return idx


def build_colonnades(ctx: Ctx, parent) -> bpy.types.Object:
    g = group(ctx, "ZY_colonnades_grp", parent)
    # Hành lang chữ L bên trái: 12 cột (7 + 5), ôm dọc tường trái & rìa trái T1
    nxt = _build_l_colonnade(
        ctx, "ZY_colonnade_L",
        corner_xy=(-12.8, -2.0),
        arm1_end=(-12.4, -10.8),
        arm2_end=(-6.2, -1.8),
        n1=7, n2=5, z0=0.05, col_h=3.4, col_idx_start=0, parent=g,
    )
    # Hành lang chữ L bên phải: 8 cột (5 + 3), ôm sát rìa trước-phải T1 để mở thoáng trọn 9 bánh sân
    _build_l_colonnade(
        ctx, "ZY_colonnade_R",
        corner_xy=(7.8, -2.0),
        arm1_end=(2.4, -2.9),
        arm2_end=(11.4, -2.6),
        n1=5, n2=3, z0=0.05, col_h=3.4, col_idx_start=nxt, parent=g,
    )
    return g


def build_fire_shrines(ctx: Ctx, parent) -> bpy.types.Object:
    """4 Điện vuông 4 trụ, mái phẳng (2 trái, 2 phải đúng concept, không che mặt sân); anh bỏ lư lửa trên nóc 2026-11-16."""
    g = group(ctx, "ZY_fire_shrines_grp", parent)
    specs = [
        ("ZY_fire_shrine_0", (-11.6, 1.4, 2.2), 3.6, 3.8, 0.08),
        ("ZY_fire_shrine_1", (-8.2, 6.4, 4.2), 4.6, 4.4, 0.08),
        ("ZY_fire_shrine_2", (11.6, -1.4, 2.2), 3.8, 3.8, -0.08),
        ("ZY_fire_shrine_3", (9.4, 3.6, 4.2), 4.8, 4.4, -0.08),
    ]
    for i, (sname, (cx, cy, z0), w, h, rz) in enumerate(specs):
        sg = group(ctx, sname, g)
        # Bệ bậc 3 cấp
        for st in range(3):
            sw = w + (3 - st) * 0.65
            box(ctx, f"{sname}_step_{st}", (cx, cy, z0 + (st + 0.5) * 0.32), (sw, sw, 0.32),
                "basalt_trim", sg, rot=(0, 0, rz), bevel=0.015)
        zb = z0 + 0.96
        # Lõi điện tối + 4 trụ góc vuông
        box(ctx, f"{sname}_core", (cx, cy, zb + 0.5 * h), (w * 0.58, w * 0.58, h),
            "basalt", sg, rot=(0, 0, rz), bevel=0.02)
        half = 0.42 * w
        for ip, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            dx = sx * half * math.cos(rz) - sy * half * math.sin(rz)
            dy = sx * half * math.sin(rz) + sy * half * math.cos(rz)
            box(ctx, f"{sname}_pillar_{ip}", (cx + dx, cy + dy, zb + 0.5 * h), (0.52, 0.52, h),
                "basalt_trim", sg, rot=(0, 0, rz), bevel=0.015)
            box(ctx, f"{sname}_cap_{ip}", (cx + dx, cy + dy, zb + h - 0.12), (0.66, 0.66, 0.22),
                "gold", sg, rot=(0, 0, rz), bevel=0.01)
        # Mái phẳng viền vàng
        zr = zb + h
        box(ctx, f"{sname}_roof", (cx, cy, zr + 0.32), (w + 0.45, w + 0.45, 0.64),
            "basalt", sg, rot=(0, 0, rz), bevel=0.02)
        box(ctx, f"{sname}_frieze", (cx, cy, zr + 0.42), (w + 0.58, w + 0.58, 0.18),
            "gold", sg, rot=(0, 0, rz), bevel=0.01)
    return g


# ---------------- 4. Nền bậc 3 tầng (T1, T2, T3) + 5 Cầu thang ----------------

def build_terraces_and_stairs(ctx: Ctx, parent) -> bpy.types.Object:
    g = group(ctx, "ZY_terraces_grp", parent)

    # Tầng T1: 20.4×15.4 m (y = -3.4 → +12.0), z 0 → 4. Lùi thân ZY_t1_body 0.72 m sau ZY_t1_front_wall để bản cơ khí mở hốc bánh răng T1
    t1g = group(ctx, "ZY_terrace_1", g)
    yf1 = T1_CENTER[1] - 0.5 * T1_SIZE[1]
    box(ctx, "ZY_t1_body", (T1_CENTER[0], T1_CENTER[1] + 0.36, 0.5 * Z_T1), (T1_SIZE[0], T1_SIZE[1] - 0.72, Z_T1), "basalt", t1g, bevel=0.03)
    t1_fw = group(ctx, "ZY_t1_front_wall", t1g)
    box(ctx, "ZY_t1_front_wall_slab", (T1_CENTER[0], yf1 + 0.36, 0.5 * Z_T1), (T1_SIZE[0], 0.72, Z_T1), "basalt", t1_fw, bevel=0.025)
    for k in range(9):
        px = T1_CENTER[0] - 0.45 * T1_SIZE[0] + k * (0.9 * T1_SIZE[0] / 8.0)
        box(ctx, f"ZY_t1_pilaster_{k}", (px, yf1 - 0.08, 0.5 * Z_T1),
            (0.45, 0.36, Z_T1 - 0.1), "basalt_trim", t1_fw, bevel=0.015)
    box(ctx, "ZY_t1_top_snow", (T1_CENTER[0], T1_CENTER[1], Z_T1 + 0.03), (T1_SIZE[0] - 0.4, T1_SIZE[1] - 0.4, 0.06), "courtyard_marble", t1_fw, bevel=0.01)
    box(ctx, "ZY_t1_cornice", (T1_CENTER[0], T1_CENTER[1], Z_T1 + 0.08), (T1_SIZE[0] + 0.35, T1_SIZE[1] + 0.35, 0.18), "gold", t1g, bevel=0.015)
    box(ctx, "ZY_t1_balustrade", (T1_CENTER[0], yf1 + 0.25, Z_T1 + 0.45),
        (T1_SIZE[0], 0.35, 0.65), "basalt_trim", t1g, bevel=0.015)

    # Tầng T2: 14.8×12.0 m (y = -0.55 → +11.45), z 4 → 8. Lùi thân ZY_t2_body 0.68 m sau ZY_t2_front_wall để lộ cụm bánh răng T2
    t2g = group(ctx, "ZY_terrace_2", g)
    yf2 = T2_CENTER[1] - 0.5 * T2_SIZE[1]
    box(ctx, "ZY_t2_body", (T2_CENTER[0], T2_CENTER[1] + 0.34, 0.5 * (Z_T1 + Z_T2)), (T2_SIZE[0], T2_SIZE[1] - 0.68, Z_T2 - Z_T1), "basalt", t2g, bevel=0.03)
    t2_fw = group(ctx, "ZY_t2_front_wall", t2g)
    box(ctx, "ZY_t2_front_wall_slab", (T2_CENTER[0], yf2 + 0.34, 0.5 * (Z_T1 + Z_T2)), (T2_SIZE[0], 0.68, Z_T2 - Z_T1), "basalt", t2_fw, bevel=0.025)
    for k in range(7):
        px = T2_CENTER[0] - 0.44 * T2_SIZE[0] + k * (0.88 * T2_SIZE[0] / 6.0)
        box(ctx, f"ZY_t2_pilaster_{k}", (px, yf2 - 0.08, 0.5 * (Z_T1 + Z_T2)),
            (0.42, 0.34, Z_T2 - Z_T1 - 0.1), "basalt_trim", t2_fw, bevel=0.015)
    box(ctx, "ZY_t2_top_snow", (T2_CENTER[0], T2_CENTER[1], Z_T2 + 0.03), (T2_SIZE[0] - 0.4, T2_SIZE[1] - 0.4, 0.06), "courtyard_marble", t2_fw, bevel=0.01)
    box(ctx, "ZY_t2_cornice", (T2_CENTER[0], T2_CENTER[1], Z_T2 + 0.08), (T2_SIZE[0] + 0.32, T2_SIZE[1] + 0.32, 0.18), "gold", t2g, bevel=0.015)
    box(ctx, "ZY_t2_balustrade", (T2_CENTER[0], yf2 + 0.25, Z_T2 + 0.45),
        (T2_SIZE[0], 0.35, 0.65), "basalt_trim", t2g, bevel=0.015)

    # Tầng T3 tròn Ø 11 m, z 8 → 11
    t3g = group(ctx, "ZY_terrace_3", g)
    prism(ctx, "ZY_t3_drum", 24, T3_R, Z_T2, Z_T3, "basalt", t3g, bevel=0.025, location=(T3_CENTER[0], T3_CENTER[1], 0.0))
    prism(ctx, "ZY_t3_cornice", 24, T3_R + 0.22, Z_T3 - 0.12, Z_T3 + 0.12, "gold", t3g, bevel=0.015, location=(T3_CENTER[0], T3_CENTER[1], 0.0))
    prism(ctx, "ZY_t3_parapet", 24, T3_R + 0.08, Z_T3 + 0.12, Z_T3 + 0.52, "basalt_trim", t3g, r_in=T3_R - 0.28, bevel=0.015, location=(T3_CENTER[0], T3_CENTER[1], 0.0))

    # 5 Cầu thang nằm gọn trong hành lang trung tâm (không đè lên bất kỳ bánh răng sân nào)
    build_flight_of_stairs(ctx, "ZY_stair_0", (-1.5, -7.8, 0.05), (-1.1, -3.4, Z_T1), 2.8, 14, g)
    build_flight_of_stairs(ctx, "ZY_stair_1", (-3.3, -4.6, 0.05), (-1.7, -3.4, Z_T1), 1.7, 11, g)
    build_flight_of_stairs(ctx, "ZY_stair_2", (0.5, -4.9, 0.05), (-0.5, -3.4, Z_T1), 1.7, 11, g)
    build_flight_of_stairs(ctx, "ZY_stair_3", (-0.6, -3.1, Z_T1), (0.2, -0.55, Z_T2), 3.0, 13, g)
    build_flight_of_stairs(ctx, "ZY_stair_4", (0.4, -0.2, Z_T2), (1.0, 2.3, Z_T3), 2.9, 12, g)
    return g


# ---------------- 5. Tholos (bệ 3 bậc, 8 cột, vòm 8 sườn cố định, chóp z=24) & Đá phong ấn ----------------

def build_tholos_and_seal(ctx: Ctx, parent) -> bpy.types.Object:
    g = group(ctx, "ZY_tholos_grp", parent)
    tx, ty = T3_CENTER

    # Bệ tròn 3 bậc Ø 9 m (z = 11.0 → 12.2 m)
    base_g = group(ctx, "ZY_tholos_base", g)
    for st, (rr, z0, z1) in enumerate(((4.5, 11.0, 11.4), (4.1, 11.4, 11.8), (3.7, 11.8, Z_THOLOS_FLR))):
        prism(ctx, f"ZY_tholos_step_{st}", 24, rr, z0, z1, "basalt_trim", base_g, bevel=0.018, location=(tx, ty, 0.0))
    prism(ctx, "ZY_tholos_floor_gold", 24, 3.75, Z_THOLOS_FLR - 0.05, Z_THOLOS_FLR + 0.04, "gold", base_g, bevel=0.01, location=(tx, ty, 0.0))

    # 8 cột cổ điển cao 5 m (z = 12.2 → 17.2 m)
    for k in range(8):
        ang = (k + 0.5) * (2.0 * math.pi / 8.0)
        cx = tx + THOLOS_COL_R * math.cos(ang)
        cy = ty + THOLOS_COL_R * math.sin(ang)
        col = mb.add_fluted_classical_column(
            ctx.scene, f"ZY_tholos_col_{k}", (0.0, 0.0, 0.0), THOLOS_COL_H, 0.36,
            ctx.mats["column_marble"], ctx.mats["gold"], g, n_flutes=16,
        )
        col.rotation_mode = "XYZ"
        col.location = (cx, cy, Z_THOLOS_FLR)
        col.rotation_euler = (0.0, 0.0, 0.0)
        neck = bpy.data.objects.get(f"ZY_tholos_col_{k}_gold_neck")
        if neck is not None:
            neck.location = (cx, cy, Z_THOLOS_FLR)

    # Vành diềm cổ vòm
    prism(ctx, "ZY_tholos_architrave", 24, DOME_R, Z_THOLOS_RING, Z_DOME_BASE, "gold", g, r_in=DOME_R - 0.55, bevel=0.02, location=(tx, ty, 0.0))

    # Vỏ vòm vàng đặc Ø 7,5 m (Bản cơ khí bỏ `ZY_tholos_dome_shell` để giữ vòm khung 8 sườn hở cố định)
    bm_d = bmesh.new()
    n_az, n_el = 32, 12
    rings = []
    for ie in range(n_el):
        phi = (ie / n_el) * (math.pi * 0.48)
        rr = DOME_R * math.cos(phi)
        zz = Z_DOME_BASE + (Z_DOME_TOP - Z_DOME_BASE) * math.sin(phi)
        rings.append([bm_d.verts.new((tx + rr * math.cos(2 * math.pi * ia / n_az), ty + rr * math.sin(2 * math.pi * ia / n_az), zz)) for ia in range(n_az)])
    v_top = bm_d.verts.new((tx, ty, Z_DOME_TOP))
    v_bot = bm_d.verts.new((tx, ty, Z_DOME_BASE))
    for ia in range(n_az):
        ian = (ia + 1) % n_az
        bm_d.faces.new([v_bot, rings[0][ian], rings[0][ia]])
        bm_d.faces.new([rings[-1][ia], rings[-1][ian], v_top])
    for ie in range(n_el - 1):
        for ia in range(n_az):
            ian = (ia + 1) % n_az
            bm_d.faces.new([rings[ie][ia], rings[ie][ian], rings[ie + 1][ian], rings[ie + 1][ia]])
    _finish(ctx, bm_d, "ZY_tholos_dome_shell", "gold", g, uv_scale=0.45, smooth=True)

    # 8 sườn vòm vàng cố định (L3: không xòe cánh hoa, giữ nguyên ở cả bản thật và bản cơ khí)
    dome_ribs_g = group(ctx, "ZY_tholos_dome", g)
    prism(ctx, "ZY_tholos_dome_ring_bot", 24, DOME_R + 0.10, Z_DOME_BASE - 0.08, Z_DOME_BASE + 0.14, "gold", dome_ribs_g, r_in=DOME_R - 0.35, bevel=0.015, location=(tx, ty, 0.0))
    prism(ctx, "ZY_tholos_dome_ring_top", 16, 1.05, Z_DOME_TOP - 0.18, Z_DOME_TOP + 0.12, "gold", dome_ribs_g, r_in=0.55, bevel=0.012, location=(tx, ty, 0.0))
    for ir in range(8):
        ang = ir * (2.0 * math.pi / 8.0)
        pts = []
        for k in range(10):
            phi = (k / 9.0) * (math.pi * 0.46)
            rr = (DOME_R + 0.08) * math.cos(phi)
            zz = Z_DOME_BASE + (Z_DOME_TOP - Z_DOME_BASE + 0.06) * math.sin(phi)
            pts.append((tx + rr * math.cos(ang), ty + rr * math.sin(ang), zz))
        kit.add_curved_vein_polyline(ctx.scene, f"ZY_tholos_rib_{ir}", pts, 0.16, 0.11, ctx.mats["gold"], dome_ribs_g, sides=8, uv_scale=0.5)

    # Chóp nhọn đỉnh z = 24,0 m
    lathe(
        ctx, "ZY_tholos_spire",
        [
            (0.0, Z_DOME_TOP),
            (0.95, Z_DOME_TOP),
            (0.85, 21.8),
            (0.55, 22.3),
            (0.65, 22.5),
            (0.22, 23.3),
            (0.0, Z_SPIRE_APEX),
        ],
        "gold", g, segments=16, location=(tx, ty, 0.0),
    )

    # Khối đá phong ấn trong tholos (cao 3,2 m, đá đen vân đỏ emission <= 0.3)
    seal = mb.add_craggy_megalith(
        ctx.scene, "ZY_sealing_stone", (0.0, 0.0, 0.0), (1.45, 1.35, 3.2),
        ctx.mats["seal_stone"], g, taper_top=0.68, crag_amp=0.07, seed=3.7,
    )
    seal.rotation_mode = "XYZ"
    seal.location = (tx, ty, Z_THOLOS_FLR + 0.25)
    seal.rotation_euler = (0.0, 0.0, 0.0)
    prism(ctx, "ZY_sealing_pedestal", 8, 1.25, Z_THOLOS_FLR, Z_THOLOS_FLR + 0.35, "bronze", g, bevel=0.02, location=(tx, ty, 0.0))
    prism(ctx, "ZY_sealing_collar", 8, 0.82, Z_THOLOS_FLR + 1.65, Z_THOLOS_FLR + 1.92, "bronze", g, r_in=0.52, bevel=0.015, location=(tx, ty, 0.0))
    return g


# ---------------- 5B. Đền Zyberon cũ (11/11) lắp lên đỉnh T3 thay tholos (anh chốt 2026-11-16) ----------------

LEGACY_TEMPLE_GLB = PROJ_DIR / "parts" / "legacy_temple_2026-11-11.glb"
LEGACY_DROP_ROOTS = ("geological_siphon_base", "subterranean_siphon_vault", "ritual_braziers")  # đá đế, hầm ngầm & 5 lư (anh bỏ hết lư 2026-11-16)
LEGACY_FIT_R = 5.15   # bán kính tối đa trên T3 (lan can trong r = 5.22 m)


def build_legacy_temple(ctx: Ctx, parent) -> bpy.types.Object:
    """Nhập đền cũ (bệ ngũ giác 5 cầu thang, hàng cột, vòm vàng, đá phong ấn), bỏ đá đế + 5 lư, đặt giữa T3.

    Đền cũ có cầu thang trên cả 5 mặt, một mặt quay đúng -Y về trục `ZY_stair_4` nên không xoay.
    """
    g = group(ctx, "ZY_legacy_temple", parent)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(LEGACY_TEMPLE_GLB))
    imported = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in imported if o.parent is None]
    names = {r.name for r in roots}
    missing = set(LEGACY_DROP_ROOTS) - names
    if missing:
        raise RuntimeError(f"Đền cũ thiếu nhóm cần bỏ: {sorted(missing)}")
    keep = [r for r in roots if r.name not in LEGACY_DROP_ROOTS]
    for r in [r for r in roots if r.name in LEGACY_DROP_ROOTS]:
        bpy.data.batch_remove([r, *r.children_recursive])
    for r in keep:
        r.parent = g
    bpy.context.view_layer.update()
    r_max = 0.0
    for r in keep:
        for ob in [r, *r.children_recursive]:
            if ob.type == "MESH":
                for v in ob.data.vertices:
                    w = ob.matrix_world @ v.co
                    r_max = max(r_max, math.hypot(w.x, w.y))
    s = LEGACY_FIT_R / r_max
    g.location = (T3_CENTER[0], T3_CENTER[1], Z_T3)
    g.scale = (s, s, s)
    print(f"[LEGACY_TEMPLE] r_max={r_max:.3f} m scale={s:.3f}")
    return g


# ---------------- 6. Cụm vách núi đá bazan đen Tabaoki sắc cạnh phủ dải tuyết trắng tự nhiên ----------------

def _build_faceted_alpine_peak(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    height: float,
    rot_z: float,
    seed: float,
    snow_bm: bmesh.types.BMesh | None = None,
):
    """Tạo một mỏm vách đá bazan đen vát cạnh địa chất sắc lẹm + lớp mũ tuyết 3D ôm tự nhiên trên sống đá."""
    n_a, n_z = 14, 7
    cs, sn = math.cos(rot_z), math.sin(rot_z)
    rings = []
    # Đỉnh sống đá hơi lệch để tạo vách dựng đứng sắc cạnh đúng dáng núi tuyết Tabaoki
    ridge_dx = 0.18 * rx * math.cos(seed * 1.7)
    ridge_dy = 0.18 * ry * math.sin(seed * 2.1)
    for iz in range(n_z):
        f = iz / (n_z - 1)  # 0 = gần đỉnh, 1 = chân núi
        z_lvl = height * (1.0 - f ** 0.86)
        row = []
        for ia in range(n_a):
            th = 2.0 * math.pi * ia / n_a
            # Gấp nếp sống đá sắc cạnh (dihedral ridges) xen kẽ rãnh sâu
            rib = 1.0 + 0.28 * math.cos(3.0 * th + seed) - 0.16 * abs(math.sin(2.5 * th - seed * 0.7))
            noise = mb.fbm3(math.cos(th) * 1.9 + seed, math.sin(th) * 1.9, f * 2.6, seed=seed)
            step_shelf = 0.10 * math.sin(f * math.pi * 3.0)
            rad_f = (0.10 + 0.90 * (f ** 0.76) + step_shelf) * rib * (1.0 + 0.18 * noise)
            lx = ridge_dx * (1.0 - f) + rx * rad_f * math.cos(th)
            ly = ridge_dy * (1.0 - f) + ry * rad_f * math.sin(th)
            wx = max(-BASE_HALF + 0.55, min(BASE_HALF - 0.55, cx + lx * cs - ly * sn))
            wy = max(-BASE_HALF + 0.55, min(BASE_HALF - 0.55, cy + lx * sn + ly * cs))
            wz = max(0.0, z_lvl + (0.45 * noise * (1.0 - 0.65 * f) if iz < n_z - 1 else 0.0))
            row.append(bm.verts.new((wx, wy, wz)))
        rings.append(row)
    top_x = max(-BASE_HALF + 0.8, min(BASE_HALF - 0.8, cx + ridge_dx * cs - ridge_dy * sn))
    top_y = max(-BASE_HALF + 0.8, min(BASE_HALF - 0.8, cy + ridge_dx * sn + ridge_dy * cs))
    v_top = bm.verts.new((top_x, top_y, height))
    v_bot = bm.verts.new((cx, cy, 0.0))
    created_faces = []
    for ia in range(n_a):
        ian = (ia + 1) % n_a
        created_faces.append(bm.faces.new([v_top, rings[0][ia], rings[0][ian]]))
        created_faces.append(bm.faces.new([v_bot, rings[-1][ian], rings[-1][ia]]))
        for iz in range(n_z - 1):
            # Chia chéo thành tam giác phẳng để tạo mảng vách đá vát cạnh sắc lẹm
            v00, v10 = rings[iz][ia], rings[iz + 1][ia]
            v11, v01 = rings[iz + 1][ian], rings[iz][ian]
            if (ia + iz) % 2 == 0:
                created_faces.append(bm.faces.new([v00, v10, v11]))
                created_faces.append(bm.faces.new([v00, v11, v01]))
            else:
                created_faces.append(bm.faces.new([v00, v10, v01]))
                created_faces.append(bm.faces.new([v10, v11, v01]))
    bmesh.ops.recalc_face_normals(bm, faces=created_faces)

    # Đắp dải tuyết trắng 3D tự nhiên phủ liền mạch trên sống đá & các bậc đá nghiêng hướng lên
    if snow_bm is not None:
        for fc in created_faces:
            cen = fc.calc_center_median()
            # Tuyết bám dày ở chóp & sống đá nghiêng hướng lên (normal.z > 0.34) hoặc sườn sau-phải
            if cen.z > 1.8 and (fc.normal.z > 0.34 or (cen.z > height * 0.68 and fc.normal.z > 0.16)):
                thick = 0.18 + 0.16 * max(0.0, fc.normal.z)
                pts_b = [v.co.copy() - Vector((0.0, 0.0, 0.03)) for v in fc.verts]
                pts_t = [v.co.copy() + fc.normal * (thick * 0.45) + Vector((0.0, 0.0, thick)) for v in fc.verts]
                vb = [snow_bm.verts.new(p) for p in pts_b]
                vt = [snow_bm.verts.new(p) for p in pts_t]
                snow_bm.faces.new(vt)
                snow_bm.faces.new(list(reversed(vb)))
                m_v = len(vb)
                for k in range(m_v):
                    kn = (k + 1) % m_v
                    snow_bm.faces.new([vb[k], vb[kn], vt[kn], vt[k]])


def build_mountain(ctx: Ctx, parent) -> bpy.types.Object:
    g = group(ctx, "ZY_mountain_grp", parent)
    bm_rock = bmesh.new()
    bm_snow = bmesh.new()

    # Sống núi chính Tabaoki ôm vòng sau lưng Tholos (đỉnh cao nhất 17.8 m thấp hơn vòm vàng Tholos z=17.8..24 m đúng concept!)
    _build_faceted_alpine_peak(bm_rock, 7.8, 13.2, 6.8, 5.6, 17.8, rot_z=0.35, seed=2.1, snow_bm=bm_snow)
    _build_faceted_alpine_peak(bm_rock, 2.2, 14.8, 6.2, 4.6, 16.2, rot_z=-0.22, seed=4.3, snow_bm=bm_snow)
    _finish(ctx, bm_rock, "ZY_mountain_mass", "mountain_rock", g, uv_scale=0.16, smooth=False)

    # Chuỗi 8 vách đá bazan đen sắc cạnh xếp bậc ôm dọc lưng sau-trái sang sườn phải
    crag_specs = [
        ((-6.8, 11.8), (4.6, 3.8), 11.4, -0.45, 1.3),
        ((-2.6, 15.0), (5.0, 4.0), 14.2, -0.18, 2.7),
        ((12.4, 12.6), (5.6, 4.8), 15.6, 0.42, 3.9),
        ((13.8, 7.6), (5.4, 4.6), 13.4, 0.68, 5.1),
        ((15.4, 2.8), (4.8, 4.2), 10.2, 0.92, 6.4),
        ((16.4, -1.8), (4.2, 3.8), 6.8, 1.15, 7.8),
        ((9.8, 8.6), (4.8, 4.2), 13.8, 0.25, 8.9),
        ((17.6, 8.8), (3.8, 3.6), 7.6, 0.55, 10.2),
    ]
    for i, ((cx, cy), (rx, ry), h, rz, sd) in enumerate(crag_specs):
        bm_c = bmesh.new()
        _build_faceted_alpine_peak(bm_c, cx, cy, rx, ry, h, rot_z=rz, seed=sd, snow_bm=bm_snow)
        _finish(ctx, bm_c, f"ZY_mountain_crag_{i}", "mountain_rock", g, uv_scale=0.18, smooth=False)

    # Dải tuyết trắng tự nhiên phủ trên sống núi & gờ đá (Bản cơ khí đưa vào DROP để giữ khối đá vát cạnh cơ khí sạch)
    bmesh.ops.recalc_face_normals(bm_snow, faces=bm_snow.faces)
    _finish(ctx, bm_snow, "ZY_mountain_snow_drifts", "snow", g, uv_scale=0.22, smooth=True)
    return g


# ---------------- 7. Chi tiết nặn TRELLIS.2 (Lư đồng, Cột đèn, Thông tuyết, Cây thu vàng/đỏ) ----------------

def _fallback_snow_pine_mesh(ctx: Ctx, name: str, height: float = 7.2) -> bpy.types.Object:
    """Hình học sạch cho Thông phủ tuyết dáng tầng (đáy tại z=0, mặt trước hướng -Y)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.35, radius2=0.08, depth=height * 0.85,
                          matrix=Matrix.Translation((0, 0, height * 0.425)))
    for t in range(5):
        f = t / 4.0
        z0 = height * (0.18 + 0.16 * t)
        r_b = height * 0.28 * (1.0 - 0.62 * f)
        h_t = height * 0.22 * (1.0 - 0.35 * f)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=r_b, radius2=0.04, depth=h_t,
                              matrix=Matrix.Translation((0, 0, z0 + 0.5 * h_t)))
    ob = _finish(ctx, bm, name, "pine_green", None, uv_scale=0.35, smooth=True)
    ob.data.materials.append(ctx.mats["snow"])
    for poly in ob.data.polygons:
        poly.material_index = 1 if poly.normal.z > 0.45 and poly.center.z > height * 0.22 else 0
    ob.rotation_mode = "XYZ"
    return ob


def _fallback_autumn_tree_mesh(ctx: Ctx, name: str, height: float = 5.8, leaf_mat: str = "gold_leaf") -> bpy.types.Object:
    """Hình học sạch cho Cây lá kim loại thu vàng/đỏ (đáy tại z=0, mặt trước hướng -Y)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.42, radius2=0.14, depth=height * 0.58,
                          matrix=Matrix.Translation((0, 0, height * 0.29)))
    clusters = [
        (0.0, 0.0, height * 0.72, height * 0.34),
        (-height * 0.22, -height * 0.08, height * 0.58, height * 0.24),
        (height * 0.22, -height * 0.06, height * 0.60, height * 0.24),
        (-height * 0.14, height * 0.16, height * 0.66, height * 0.22),
        (height * 0.16, height * 0.14, height * 0.64, height * 0.22),
    ]
    for cx, cy, cz, cr in clusters:
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=cr)
        for v in res["verts"]:
            v.co.z *= 0.72
            v.co += Vector((cx, cy, cz))
    ob = _finish(ctx, bm, name, leaf_mat, None, uv_scale=0.4, smooth=True)
    ob.data.materials.append(ctx.mats["bark"])
    for poly in ob.data.polygons:
        poly.material_index = 1 if poly.center.z < height * 0.42 else 0
    ob.rotation_mode = "XYZ"
    return ob


def build_sculpt_props(ctx: Ctx, parent, tree_leaf_override: str | None = None) -> bpy.types.Object:
    """Nạp 2 chi tiết TRELLIS.2 (thông, cây thu) nếu đã có trong `parts/` (hoặc dùng hình học sạch tạm), quay mặt trước (-Y) ra ngoài."""
    g = group(ctx, "ZY_props_grp", parent)

    # 1. 6 Cột đèn đồng quanh bệ
    for i, (lx, ly, lz) in enumerate(LAMP_POST_PLACEMENTS):
        lg = lathe(
            ctx, f"ZY_lamp_post_{i}",
            [(0.0, 0.0), (0.42, 0.0), (0.36, 0.35), (0.16, 0.6), (0.14, 3.2), (0.34, 3.4), (0.30, 4.1), (0.0, 4.45)],
            "gold", g, segments=12, location=(lx, ly, lz),
        )
        lg.rotation_mode = "XYZ"
        lg.rotation_euler = (0.0, 0.0, math.atan2(ly, lx) + math.pi / 2.0)

    # 2. 6 Thông phủ tuyết dáng tầng (giữ nguyên PBR tự nhiên ở cả bản thật và cơ khí theo Ruling A1.7)
    pine_glb = find_sculpt_path(("a1_snow_pine.glb", "zyberon_snow_pine.glb", "snow_pine"))
    if pine_glb is not None:
        src_pine = import_sculpt(ctx, pine_glb, "ZY_snow_pine_0", decimate=0.12, height=7.4, fallback_mat="pine_green", max_tris=11000)
    else:
        src_pine = _fallback_snow_pine_mesh(ctx, "ZY_snow_pine_0", height=7.4)
    pine_places = [(x, y, z, h / 7.4) for x, y, z, h in SNOW_PINE_PLACEMENTS]
    place_outward_instances(ctx, src_pine, pine_places, g, "ZY_snow_pine")

    # 3. 3 Cây lá vàng + 3 Cây lá đỏ thẫm (dùng chung mesh, đổi màu tán đỏ thẫm cho cây đỏ)
    gold_glb = find_sculpt_path(("a1_gold_autumn_tree.glb", "zyberon_golden_tree.glb", "gold_autumn_tree"))
    if gold_glb is not None:
        src_gold = import_sculpt(ctx, gold_glb, "ZY_gold_tree_0", decimate=0.12, height=6.0, fallback_mat="gold_leaf", max_tris=11000)
    else:
        src_gold = _fallback_autumn_tree_mesh(ctx, "ZY_gold_tree_0", height=6.0, leaf_mat=tree_leaf_override or "gold_leaf")
    gold_places = [(x, y, z, h / 6.0) for x, y, z, h in GOLD_TREE_PLACEMENTS]
    crimson_places = [(x, y, z, h / 6.0) for x, y, z, h in CRIMSON_TREE_PLACEMENTS]
    place_outward_instances(ctx, src_gold, gold_places, g, "ZY_gold_tree", mat_override=None if gold_glb is not None else tree_leaf_override)
    place_outward_instances(ctx, src_gold, crimson_places, g, "ZY_crimson_tree", mat_override=tree_leaf_override or "crimson_leaf")
    return g
