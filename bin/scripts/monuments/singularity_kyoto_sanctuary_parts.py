"""
Bộ hàm dựng Đền Thần Đạo Ngoại Ô Kyoto Của Miyamoto Okita (Wave 2 — E3 `singularity-kyoto-sanctuary` — CMP v2)
Dùng chung cho BẢN THẬT (`monuments/assemble_singularity_kyoto_sanctuary.py`) và BẢN CƠ KHÍ (`clockwork/singularity_kyoto_sanctuary_mechanism_parts.py`).

Nguồn:
- Thiết kế & số đo: `E:\\Akunarch\\docs\\p_all\\wave2_design.md` (mục E3, 0,03 m/px, 28×28×24 m)
- Ground truth: `E:\\Akunarch\\concepts\\great_houses_locked_3d\\concept_house_e3_kyoto_shrine_{real,clockwork}_hero.jpg`

Luật cứng:
- Chống spoil (L2, L4): thuyền mui gỗ trên sông trống hoàn toàn (KHÔNG nhân vật, KHÔNG "thần đồng mắt đỏ", KHÔNG kiếm, KHÔNG thúng hồng).
- Nhập `.glb` TRELLIS: ép `rotation_mode = 'XYZ'` TRƯỚC khi gán `rotation_euler` (L8), mặt trước hướng `-Y`, kèm trần `max_tris` tự động để tổng tam giác luôn nằm gọn trong ngân sách (`<= 600.000` Real, `<= 900.000` Clockwork).
- Bái điện (`Haiden`): mặt tiền sảnh chính + mái cong `karahafu` (`e3_haiden_roof.glb`) + hiên bậc tam cấp quay thẳng về phía trước (`-Y`, nhìn thẳng ra cổng `Torii` đỏ & cầu thang đá 14 bậc); ở bản Cơ khí mở rộng 2 ô cửa `shoji` mặt trước để lộ trọn 2 đại bánh răng nan hoa đồng vàng sáng (`g_h1, g_h2`).
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

MONUMENTS_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path(r"E:\Akunarch\bin\scripts\monuments")
if str(MONUMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(MONUMENTS_DIR))

import _monument_builders as mb  # noqa: E402
import _aaa_monument_kit as kit  # noqa: E402

SLUG = "singularity-kyoto-sanctuary"
PROJ_DIR = Path(r"E:\Akunarch\projects") / SLUG
SCULPT_DIRS = (
    PROJ_DIR / "parts",
    PROJ_DIR / "clockwork" / "parts",
)

# ---------------- mốc kích thước (m) ----------------
BASE_SIZE = 28.0
BASE_HALF = 14.0
Z_BASE_BOT = -2.0
Z_RIVER_BED = 0.20
Z_WATER_TOP = 1.55
Z_LOWER_PLAZA = 2.00
Z_UPPER_COURT = 6.00
Z_PAGODA_TERRACE = 10.00
Z_HAIDEN_RIDGE = 16.25
Z_HILL_PEAK = 18.00
Z_PAGODA_APEX = 24.00

# Tọa độ Bái điện (13.6 m rộng theo X × 8.8 m sâu theo Y, mặt tiền karahafu + bậc gỗ hướng -Y về Torii & cầu thang!)
HAIDEN_CENTER = (-4.0, 1.4)
HAIDEN_WIDTH_X = 13.6
HAIDEN_DEPTH_Y = 8.8
Z_HAIDEN_PODIUM = 6.72
Z_HAIDEN_FLOOR = 7.05
Z_HAIDEN_EAVE = 10.75

# Tọa độ Tháp 5 tầng & Cây phong cổ thụ (phóng đại ~1,65× cao 13,6 m vươn tán đỏ cam rực rỡ giữa tháp & mép phải)
PAGODA_POS = (-2.6, 10.2, Z_PAGODA_TERRACE)
PAGODA_HEIGHT = 14.0
MAPLE_POS = (4.8, 7.2, Z_UPPER_COURT - 0.35)
MAPLE_HEIGHT = 13.6
MAPLE_WIDTH = 11.4
MAPLE_DEPTH = 10.4

# Tọa độ Sông, Cầu đỏ & Thuyền gỗ trống
RIVER_X0 = 8.4
RIVER_X1 = 13.5
BRIDGE_CENTER = (10.95, -7.8)
BOAT_POS = (11.0, 3.8, Z_WATER_TOP - 0.06)

# Tọa độ Torii, Chōzuya, Lầu chuông
TORII_POS = (4.2, -8.8, Z_LOWER_PLAZA)
TORII_RZ = -0.32
CHOZUYA_POS = (4.8, -2.4, Z_UPPER_COURT)
BELFRY_POS = (4.3, 2.3, Z_UPPER_COURT)

# 5 Đèn đá tōrō (x, y, z) — quay mặt trước (-Y) hướng ra ngoài từ tâm (0, 0)
TORO_PLACEMENTS: list[tuple[float, float, float]] = [
    (3.5, -11.5, Z_LOWER_PLAZA),
    (6.5, -6.5, Z_LOWER_PLAZA),
    (-10.8, -8.6, Z_UPPER_COURT),
    (-0.4, -4.5, Z_UPPER_COURT),
    (1.2, 8.2, 6.8),
]


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict


# ---------------- vật liệu PBR ----------------

def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    lantern_glow = kit.build_emissive_vein_material(
        "KY_lantern_glow",
        core_rgb=(1.0, 0.82, 0.45),
        edge_rgb=(0.95, 0.65, 0.25),
        dark_rib_rgb=(0.22, 0.15, 0.08),
        strength=0.30,
        roughness=0.45,
        metallic=0.05,
    )
    return {
        "soil_dark": ph("KY_soil_dark", "bark_brown_02", base_override_linear=(0.14, 0.10, 0.065), contrast=1.35, res=512),
        "soil_mid": ph("KY_soil_mid", "rock_face_03", base_override_linear=(0.28, 0.20, 0.13), contrast=1.3, res=512),
        "stone_wall": ph("KY_stone_wall", "old_stone_wall_02", base_override_linear=(0.42, 0.42, 0.37), contrast=1.42, ao_strength=0.68, res=512),
        "granite": ph("KY_granite", "rock_face_03", base_override_linear=(0.54, 0.54, 0.50), contrast=1.25, res=512),
        "gravel": ph("KY_gravel", "large_sandstone_blocks_01", base_override_linear=(0.68, 0.62, 0.52), contrast=1.15, rough_scale=0.88, res=512),
        "moss_grass": ph("KY_moss_grass", "mossy_rock", base_override_linear=(0.18, 0.34, 0.11), contrast=1.35, res=512),
        "hill_rock": ph("KY_hill_rock", "rock_face_03", base_override_linear=(0.30, 0.32, 0.28), contrast=1.42, res=512),
        "hinoki_dark": ph("KY_hinoki_dark", "bark_brown_02", base_override_linear=(0.16, 0.10, 0.06), contrast=1.28, rough_scale=0.72, res=512),
        "cedar_warm": ph("KY_cedar_warm", "bark_brown_02", base_override_linear=(0.36, 0.23, 0.12), contrast=1.2, rough_scale=0.70, res=512),
        "bamboo_green": ph("KY_bamboo_green", "aerial_grass_rock", base_override_linear=(0.22, 0.40, 0.12), metallic=0.04, rough_scale=0.52, contrast=1.2, res=512),
        "bamboo_leaf": ph("KY_bamboo_leaf", "aerial_grass_rock", base_override_linear=(0.25, 0.48, 0.14), metallic=0.02, rough_scale=0.58, contrast=1.25, res=512),
        "bamboo_gold": ph("KY_bamboo_gold", "large_sandstone_blocks_01", base_override_linear=(0.72, 0.56, 0.26), rough_scale=0.62, contrast=1.2, res=512),
        "shoji_cream": ph("KY_shoji_cream", "marble_01", base_override_linear=(0.86, 0.80, 0.68), contrast=1.05, rough_scale=0.82, res=512),
        "tatami": ph("KY_tatami", "large_sandstone_blocks_01", base_override_linear=(0.62, 0.56, 0.34), contrast=1.15, res=512),
        "roof_tile": ph("KY_roof_tile", "castle_wall_slates", base_override_linear=(0.16, 0.18, 0.21), metallic=0.20, rough_scale=0.52, contrast=1.45, res=512),
        "vermilion": ph("KY_vermilion", "rusty_metal_sheet", base_override_linear=(0.66, 0.13, 0.07), metallic=0.08, rough_scale=0.48, contrast=1.25, res=512),
        "gold": ph("KY_gold", "metal_plate_02", base_override_linear=(0.84, 0.62, 0.22), metallic=0.80, rough_scale=0.36, contrast=1.25, res=512),
        "bronze": ph("KY_bronze", "rusty_metal_03", base_override_linear=(0.38, 0.27, 0.14), metallic=0.78, rough_scale=0.52, contrast=1.32, res=512),
        "maple_red": ph("KY_maple_red", "mossy_rock", base_override_linear=(0.72, 0.14, 0.05), contrast=1.42, rough_scale=0.68, res=512),
        "water": kit.build_rippled_water_material(
            "KY_water_rippled",
            deep_rgb=(0.06, 0.32, 0.36),
            shallow_rgb=(0.18, 0.60, 0.60),
            caustic_rgb=(0.42, 0.84, 0.82),
            roughness=0.18,
            emit_strength=0.18,
        ),
        "water_foam": kit.build_rippled_water_material(
            "KY_water_foam",
            deep_rgb=(0.36, 0.72, 0.74),
            shallow_rgb=(0.72, 0.92, 0.92),
            caustic_rgb=(0.90, 0.98, 0.98),
            roughness=0.22,
            emit_strength=0.24,
        ),
        "shimenawa": ph("KY_shimenawa", "large_sandstone_blocks_01", base_override_linear=(0.72, 0.58, 0.28), contrast=1.3, res=512),
        "white_paper": ph("KY_white_paper", "marble_01", base_override_linear=(0.92, 0.92, 0.90), contrast=1.02, rough_scale=0.75, res=512),
        "lantern_glow": lantern_glow,
    }


# ---------------- tiện ích hình học ----------------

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


def box(ctx: Ctx, name: str, center, size, mat: str, parent, rot=(0, 0, 0), bevel=0.018, uv=0.34):
    obj = kit.add_beveled_box(ctx.scene, name, center, size, ctx.mats[mat], parent, rot_xyz=rot, bevel=bevel, uv_scale=uv)
    obj.rotation_mode = "XYZ"
    return obj


def prism(ctx: Ctx, name: str, sides: int, r_out: float, z0: float, z1: float, mat: str, parent,
          r_in=0.0, r_top=None, rot=0.0, bevel=0.015, uv=0.32, location=(0.0, 0.0, 0.0)):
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
          segments=20, location=(0, 0, 0), rotation=(0, 0, 0), uv=0.6, smooth=True):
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
    """Tìm mesh `.glb` nặn TRELLIS.2 trong `projects/singularity-kyoto-sanctuary/parts/` hoặc `clockwork/parts/`."""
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


def _boost_sculpt_materials(ob: bpy.types.Object, mode: str) -> None:
    """Nâng độ rực của lá phong đỏ cam hoặc mái ngói viền vàng trên bản sao vật liệu/ảnh tạm (không đụng file gốc)."""
    for slot_i, old_mat in enumerate(list(ob.data.materials)):
        if not old_mat or not old_mat.use_nodes:
            continue
        mat = old_mat.copy()
        mat.name = f"{ob.name}_{mode}_mat_{slot_i}"
        ob.data.materials[slot_i] = mat
        for nd in mat.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                if "Metallic" in nd.inputs and mode == "maple":
                    nd.inputs["Metallic"].default_value = 0.0
                if "Roughness" in nd.inputs:
                    nd.inputs["Roughness"].default_value = 0.54 if mode == "maple" else 0.46
            elif nd.type == "TEX_IMAGE" and nd.image is not None:
                inp_links = [lk for lk in mat.node_tree.links if lk.from_node == nd]
                is_base = any("Base Color" in lk.to_socket.name for lk in inp_links)
                if not is_base:
                    continue
                img = nd.image
                w, h = img.size[0], img.size[1]
                if w <= 0 or h <= 0:
                    continue
                arr = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, img.channels))
                rgb = arr[:, :, :3].copy()
                if mode == "maple":
                    # Phân tách vùng tán lá phong đỏ cam (R trội hơn G, B) và vùng đá rêu xám xanh
                    red_mask = (rgb[:, :, 0] > rgb[:, :, 1] * 1.12) & (rgb[:, :, 0] > rgb[:, :, 2] * 1.20)
                    rgb[red_mask, 0] = np.clip(rgb[red_mask, 0] * 1.68 + 0.08, 0.0, 0.98)
                    rgb[red_mask, 1] = np.clip(rgb[red_mask, 1] * 1.24 + 0.02, 0.0, 0.56)
                    rgb[red_mask, 2] = np.clip(rgb[red_mask, 2] * 0.78, 0.0, 0.25)
                    rock_mask = ~red_mask
                    rgb[rock_mask] = np.clip(rgb[rock_mask] * 1.32 + 0.03, 0.0, 0.95)
                elif mode == "roof":
                    rgb = np.clip(rgb * 1.35 + 0.025, 0.0, 0.98)
                new_img = kit.save_np_img(rgb, kit.BAKED_DIR / f"{ob.name}_{mode}_{slot_i}_col.jpg", is_data=False)
                nd.image = new_img


def import_sculpt(
    ctx: Ctx,
    path: Path,
    name: str,
    decimate: float,
    height: float | None = None,
    width: float | None = None,
    depth: float | None = None,
    min_island: float = 0.10,
    fallback_mat: str = "granite",
    max_tris: int | None = None,
    color_boost: str | None = None,
) -> bpy.types.Object:
    """Nhập mesh `.glb` TRELLIS.2, đặt `rotation_mode = 'XYZ'` TRƯỚC khi xoay (L8), đáy-giữa tại gốc, mặt trước hướng `-Y`."""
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
    kx = width / dx if width else (height / dz if height else 1.0)
    kz = height / dz if height else kx
    ky = depth / dy if depth else (kx if width is None else min(kx, kz))
    ob.data.transform(
        Matrix.Diagonal((kx, ky, kz, 1.0))
        @ Matrix.Translation(-Vector(((mn.x + mx.x) / 2.0, (mn.y + mx.y) / 2.0, mn.z)))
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
    if has_tex and color_boost:
        _boost_sculpt_materials(ob, color_boost)
    return ob


def place_outward_instances(ctx: Ctx, src: bpy.types.Object, placements: list[tuple], parent, prefix: str, mat_override=None):
    """Đặt các bản sao dùng chung mesh quay mặt trước (-Y) hướng thẳng ra ngoài tâm (0, 0)."""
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
        ob.rotation_mode = "XYZ"   # L8
        rz = math.atan2(y, x) + math.pi / 2.0
        ob.location = (x, y, z)
        ob.rotation_euler = (0.0, 0.0, rz)
        ob.scale = (sc, sc, sc)
        if parent is not None:
            ob.parent = parent
        out.append(ob)
    return out


def _add_mossy_rock_outcrop(ctx: Ctx, name: str, pos: tuple[float, float, float], size_xyz: tuple[float, float, float], seed: float, parent) -> bpy.types.Object:
    """Tảng đá tảng tự nhiên gồ ghề phủ rêu xanh ở mặt đỉnh (dùng cho chân tường kè ishigaki & hai bờ suối)."""
    rk = mb.add_craggy_megalith(
        ctx.scene,
        name,
        (0.0, 0.0, 0.0),
        size_xyz,
        ctx.mats["hill_rock"],
        parent,
        taper_top=0.58,
        crag_amp=0.16,
        seed=seed,
    )
    rk.rotation_mode = "XYZ"
    rk.location = pos
    rk.rotation_euler = (0.0, 0.0, (seed * 0.73) % (2.0 * math.pi))
    rk.data.materials.append(ctx.mats["moss_grass"])
    for poly in rk.data.polygons:
        if poly.normal.z > 0.46 and poly.center.z > size_xyz[2] * 0.25:
            poly.material_index = 1
    return rk


# ---------------- 1. Tường kè đá xếp + Lớp đất cắt 2 m + Cầu thang 14 bậc + Sân trên/dưới ----------------

def _add_ashlar_wall_strip(bm, p0: tuple[float, float], p1: tuple[float, float], z0: float, z1: float, thickness: float = 0.55):
    """Tạo mảng đá tảng xếp mạch so le (`ishigaki`) dọc đoạn thẳng `p0 -> p1` từ `z0` lên `z1`."""
    v0, v1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
    seg = v1 - v0
    length = seg.length
    if length < 0.2 or z1 <= z0 + 0.1:
        return
    tangent = seg / length
    normal = Vector((tangent.y, -tangent.x, 0.0))
    n_rows = max(2, int(round((z1 - z0) / 0.62)))
    dz = (z1 - z0) / n_rows
    for ir in range(n_rows):
        za = z0 + ir * dz + 0.015
        zb = za + dz - 0.03
        batter_a = (1.0 - ir / n_rows) * 0.18
        batter_b = (1.0 - (ir + 1) / n_rows) * 0.18
        n_cols = max(2, int(round(length / 1.10)))
        for ic in range(n_cols):
            u0 = (ic + (0.28 if ir % 2 else 0.0)) / n_cols
            u1 = (ic + 1.0 + (0.28 if ir % 2 else 0.0)) / n_cols
            u0 = max(0.0, min(1.0, u0))
            u1 = max(0.0, min(1.0, u1))
            if u1 - u0 < 0.04:
                continue
            ua = u0 * length + 0.025
            ub = u1 * length - 0.025
            if ub <= ua:
                continue
            jit = 0.055 * math.sin(ir * 3.1 + ic * 1.9)
            a_out = v0 + tangent * ua + normal * (batter_a + jit)
            b_out = v0 + tangent * ub + normal * (batter_a - jit)
            a_top_out = v0 + tangent * ua + normal * (batter_b + jit * 0.5)
            b_top_out = v0 + tangent * ub + normal * (batter_b - jit * 0.5)
            a_in = v0 + tangent * ua - normal * thickness
            b_in = v0 + tangent * ub - normal * thickness
            verts = [
                bm.verts.new((a_out.x, a_out.y, za)),
                bm.verts.new((b_out.x, b_out.y, za)),
                bm.verts.new((b_in.x, b_in.y, za)),
                bm.verts.new((a_in.x, a_in.y, za)),
                bm.verts.new((a_top_out.x, a_top_out.y, zb)),
                bm.verts.new((b_top_out.x, b_top_out.y, zb)),
                bm.verts.new((b_in.x, b_in.y, zb)),
                bm.verts.new((a_in.x, a_in.y, zb)),
            ]
            bm.faces.new([verts[3], verts[2], verts[1], verts[0]])
            bm.faces.new([verts[4], verts[5], verts[6], verts[7]])
            bm.faces.new([verts[0], verts[1], verts[5], verts[4]])
            bm.faces.new([verts[1], verts[2], verts[6], verts[5]])
            bm.faces.new([verts[2], verts[3], verts[7], verts[6]])
            bm.faces.new([verts[3], verts[0], verts[4], verts[7]])


def build_base_and_terraces(ctx: Ctx, parent) -> bpy.types.Object:
    """Dựng lớp đất cắt 2 m (`28×28 m`), tường kè đá xếp rêu phong, sân dưới (`z=2`), sân trên (`z=6`) và cầu thang 14 bậc."""
    g = group(ctx, "KY_base_grp", parent)

    # 1. Lớp đất cắt địa chất 2 m ở đáy (Bản cơ khí nằm trong DROP để thay bằng hộp thép tán đinh)
    cut_g = group(ctx, "KY_earth_cutaway_grp", g)
    box(ctx, "KY_geo_soil_base", (0.0, 0.0, -1.55), (BASE_SIZE, BASE_SIZE, 0.90), "soil_dark", cut_g, bevel=0.04, uv=0.22)
    box(ctx, "KY_geo_strata_mid", (0.0, 0.0, -0.78), (BASE_SIZE - 0.12, BASE_SIZE - 0.12, 0.68), "soil_mid", cut_g, bevel=0.03, uv=0.24)
    box(ctx, "KY_geo_strata_top", (0.0, 0.0, -0.22), (BASE_SIZE - 0.04, BASE_SIZE - 0.04, 0.46), "soil_dark", cut_g, bevel=0.03, uv=0.24)

    # 2. Khối lõi nền & Tường kè đá xếp ishigaki + Gờ đá tảng rêu phong tự nhiên (Bản cơ khí bỏ KY_retaining_wall_grp)
    wall_g = group(ctx, "KY_retaining_wall_grp", g)
    box(ctx, "KY_lower_terrace_core", (-2.8, -9.6, 1.0), (22.0, 8.4, 2.0), "stone_wall", wall_g, bevel=0.03)
    box(ctx, "KY_upper_terrace_core_main", (-2.9, 4.3, 3.0), (22.0, 19.2, 6.0), "stone_wall", wall_g, bevel=0.03)
    box(ctx, "KY_upper_terrace_core_left", (-10.3, -9.6, 3.0), (7.0, 8.4, 6.0), "stone_wall", wall_g, bevel=0.03)

    bm_stones = bmesh.new()
    # Mặt trái-trước (y = -13.8): đoạn cao z=0..6 bên trái + mảng tường nghiêng theo cầu thang + đoạn thấp z=0..2 trước Torii
    _add_ashlar_wall_strip(bm_stones, (-13.8, -13.8), (-6.6, -13.8), 0.0, Z_UPPER_COURT)
    for st_seg in range(6):
        xa = -6.6 + st_seg * (7.6 / 6.0)
        xb = xa + (7.6 / 6.0)
        z_top_seg = Z_UPPER_COURT - (st_seg + 0.5) * ((Z_UPPER_COURT - Z_LOWER_PLAZA) / 6.0)
        _add_ashlar_wall_strip(bm_stones, (xa, -13.8), (xb, -13.8), 0.0, z_top_seg)
    _add_ashlar_wall_strip(bm_stones, (1.0, -13.8), (8.3, -13.8), 0.0, Z_LOWER_PLAZA)
    # Tường kè ngăn sân dưới và sân trên (sau Torii, y = -5.3) + dọc bờ sông (x = 8.2)
    _add_ashlar_wall_strip(bm_stones, (-6.6, -5.3), (8.2, -5.3), Z_LOWER_PLAZA, Z_UPPER_COURT)
    _add_ashlar_wall_strip(bm_stones, (8.2, -5.3), (8.2, 13.8), Z_RIVER_BED, Z_UPPER_COURT)
    # Hai mặt lưng (x = -13.8 và y = +13.8)
    _add_ashlar_wall_strip(bm_stones, (-13.8, 13.8), (-13.8, -13.8), 0.0, Z_UPPER_COURT)
    _add_ashlar_wall_strip(bm_stones, (8.2, 13.8), (-13.8, 13.8), 0.0, Z_UPPER_COURT)
    ashlar_ob = _finish(ctx, bm_stones, "KY_ashlar_retaining_stones", "stone_wall", wall_g, uv_scale=0.32)
    ashlar_ob.data.materials.append(ctx.mats["moss_grass"])
    for idx_p, poly in enumerate(ashlar_ob.data.polygons):
        if poly.normal.z > 0.78 and (idx_p % 3 == 0):
            poly.material_index = 1

    # Viền rêu cỏ trên đỉnh tường kè & sân cỏ tự nhiên quanh Torii
    box(ctx, "KY_moss_lip_left", (-10.3, -9.6, Z_UPPER_COURT + 0.04), (7.1, 8.5, 0.10), "moss_grass", wall_g, bevel=0.02)
    box(ctx, "KY_moss_lip_lower", (4.6, -9.6, Z_LOWER_PLAZA + 0.03), (7.5, 8.5, 0.08), "moss_grass", wall_g, bevel=0.02)
    box(ctx, "KY_moss_strip_edge_R", (7.65, 3.8, Z_UPPER_COURT + 0.04), (1.1, 18.0, 0.10), "moss_grass", wall_g, bevel=0.02)

    # 16 tảng đá rêu gồ ghề dọc chân tường kè ishigaki, hai bên bậc thang & góc kè bờ suối (bản Real)
    ishigaki_boulders = [
        ((-12.8, -13.5, 0.0), (1.9, 1.3, 1.6), 11.1),
        ((-9.8, -13.5, 0.0), (2.1, 1.3, 1.8), 12.3),
        ((-6.8, -13.4, 0.0), (1.8, 1.4, 2.2), 13.5),
        ((-4.2, -13.4, 0.0), (1.7, 1.3, 1.7), 14.7),
        ((-1.4, -13.4, 0.0), (1.6, 1.2, 1.4), 15.9),
        ((1.8, -12.6, Z_LOWER_PLAZA - 0.1), (1.5, 1.3, 1.1), 17.1),
        ((-5.8, -12.4, 3.4), (1.4, 1.1, 1.5), 18.3),
        ((-2.2, -12.4, 2.2), (1.3, 1.1, 1.3), 19.5),
        ((-4.6, -8.3, 3.8), (1.5, 1.3, 1.7), 20.7),
        ((-1.2, -8.2, 2.4), (1.6, 1.3, 1.6), 21.9),
        ((1.8, -5.8, Z_LOWER_PLAZA), (1.8, 1.4, 1.9), 23.1),
        ((6.8, -5.6, Z_LOWER_PLAZA), (1.9, 1.5, 2.2), 24.3),
        ((8.0, -3.6, 1.2), (1.8, 1.6, 2.8), 25.5),
        ((8.1, 1.2, 1.2), (1.9, 1.8, 2.6), 26.7),
        ((8.1, 6.4, 1.3), (2.2, 2.2, 3.4), 27.9),
        ((8.0, 10.8, 1.4), (2.5, 2.4, 4.2), 29.1),
    ]
    for bi, (bpos, bsz, bsd) in enumerate(ishigaki_boulders):
        _add_mossy_rock_outcrop(ctx, f"KY_ishigaki_boulder_{bi}", bpos, bsz, bsd, wall_g)

    # 3. Mặt sân sỏi trên (`z = 6.0 m`), sân dưới (`z = 2.0 m`) & Đường lát đá (GIỮ ở bản cơ khí)
    box(ctx, "KY_upper_courtyard_deck", (-2.8, 4.3, Z_UPPER_COURT - 0.06), (21.8, 19.0, 0.16), "gravel", g, bevel=0.02, uv=0.18)
    box(ctx, "KY_upper_left_deck", (-10.3, -9.6, Z_UPPER_COURT - 0.06), (6.8, 8.2, 0.16), "gravel", g, bevel=0.02, uv=0.18)
    box(ctx, "KY_lower_plaza_deck", (4.6, -9.6, Z_LOWER_PLAZA - 0.06), (7.4, 8.2, 0.14), "granite", g, bevel=0.02, uv=0.22)

    # Đường lát đá phiến từ cầu đỏ -> qua Torii -> chân cầu thang 14 bậc -> dẫn thẳng vào hiên bậc gỗ mặt trước (-Y) của Bái điện!
    bm_path = bmesh.new()
    lower_stones = [
        (7.4, -7.8, 1.1, 0.9), (6.1, -8.1, 1.0, 0.85), (4.9, -8.5, 1.05, 0.9),
        (3.6, -9.0, 1.1, 0.9), (2.4, -9.6, 1.05, 0.85), (1.3, -10.2, 1.0, 0.9),
        (4.2, -10.4, 0.9, 0.8), (4.5, -11.6, 0.9, 0.8),
    ]
    upper_stones = [
        (-6.6, -8.4, 1.3, 1.1), (-5.8, -7.0, 1.3, 1.1), (-4.9, -5.8, 1.4, 1.1),
        (-4.0, -4.8, 1.8, 1.2), (-2.2, -4.4, 1.2, 1.0), (-0.4, -3.9, 1.2, 1.0),
        (1.4, -3.4, 1.2, 1.0), (3.0, -2.8, 1.3, 1.1),
    ]
    for sx, sy, sw, sd in lower_stones:
        res = bmesh.ops.create_cube(bm_path, size=1.0)
        bmesh.ops.scale(bm_path, vec=(sw, sd, 0.08), verts=res["verts"])
        bmesh.ops.translate(bm_path, vec=(sx, sy, Z_LOWER_PLAZA + 0.05), verts=res["verts"])
    for sx, sy, sw, sd in upper_stones:
        res = bmesh.ops.create_cube(bm_path, size=1.0)
        bmesh.ops.scale(bm_path, vec=(sw, sd, 0.08), verts=res["verts"])
        bmesh.ops.translate(bm_path, vec=(sx, sy, Z_UPPER_COURT + 0.05), verts=res["verts"])
    _finish(ctx, bm_path, "KY_stepping_stones", "granite", g, uv_scale=0.45)

    # 4. Cầu thang đá trái 14 bậc (`z = 2.0 → 6.0 m`, từ `x = +1.0` lên `x = -6.6`, tại `y = -10.4`)
    stair_g = group(ctx, "KY_left_stair_grp", g)
    n_steps = 14
    x_bot, x_top = 1.0, -6.6
    y_st, st_w = -10.4, 3.2
    dx = (x_top - x_bot) / n_steps
    dz = (Z_UPPER_COURT - Z_LOWER_PLAZA) / n_steps
    bm_st = bmesh.new()
    for i in range(n_steps):
        xa = x_bot + i * dx
        xb = xa + dx * 1.06
        zb = Z_LOWER_PLAZA + (i + 1) * dz
        za = Z_LOWER_PLAZA
        res = bmesh.ops.create_cube(bm_st, size=1.0)
        bmesh.ops.scale(bm_st, vec=(abs(xb - xa), st_w, zb - za), verts=res["verts"])
        bmesh.ops.translate(bm_st, vec=((xa + xb) / 2.0, y_st, (za + zb) / 2.0), verts=res["verts"])
    _finish(ctx, bm_st, "KY_left_stair_steps", "granite", stair_g, uv_scale=0.38)
    slope_len = math.hypot(x_top - x_bot, Z_UPPER_COURT - Z_LOWER_PLAZA) + 0.5
    slope_ang = math.atan2(Z_UPPER_COURT - Z_LOWER_PLAZA, abs(x_top - x_bot))
    for si, sy in enumerate((y_st - st_w / 2.0 - 0.24, y_st + st_w / 2.0 + 0.24)):
        box(
            ctx, f"KY_left_stair_cheek_{si}",
            ((x_bot + x_top) / 2.0, sy, (Z_LOWER_PLAZA + Z_UPPER_COURT) / 2.0 + 0.15),
            (slope_len, 0.44, 0.72), "granite", stair_g, rot=(0.0, slope_ang, 0.0), bevel=0.02,
        )
    return g


# ---------------- 2. Sông Kamo trước-phải, Cầu cong đỏ & Thuyền mui gỗ trống ----------------

def build_river_bridge_and_boat(ctx: Ctx, parent) -> bpy.types.Object:
    g = group(ctx, "KY_river_grp", parent)

    # Đáy sông & Bờ đá phải
    box(ctx, "KY_river_bed", (11.1, 0.0, -0.02), (5.8, BASE_SIZE - 0.2, 0.44), "granite", g, bevel=0.02)
    box(ctx, "KY_river_outer_bank", (13.72, 0.0, 0.95), (0.56, BASE_SIZE - 0.1, 1.90), "stone_wall", g, bevel=0.02)

    # Mặt nước sông ngọc lam + ghềnh đá rêu hai bờ suối/thác phải (Bản cơ khí bỏ KY_natural_river_grp để thay 3 lớp sóng đồng vàng)
    water_g = group(ctx, "KY_natural_river_grp", g)
    box(ctx, "KY_river_water", (10.95, 0.0, (Z_RIVER_BED + Z_WATER_TOP) / 2.0), (5.0, BASE_SIZE - 0.4, Z_WATER_TOP - Z_RIVER_BED),
        "water", water_g, bevel=0.02, uv=0.18)

    # Bọt sóng & dòng thác ghềnh nhỏ đổ từ vách đá góc sau-phải xuống suối
    cascade_pts = [
        (8.4, 11.4, 4.8),
        (9.0, 11.0, 3.4),
        (9.6, 10.6, 2.1),
        (10.1, 10.2, 1.56),
    ]
    kit.add_curved_vein_polyline(ctx.scene, "KY_river_cascade_stream", cascade_pts, 0.65, 0.85, ctx.mats["water_foam"], water_g, sides=8)
    for fi, (fx, fy) in enumerate(((9.8, -11.4), (10.6, -8.8), (10.2, 10.0))):
        lathe(
            ctx, f"KY_river_foam_ring_{fi}",
            [(0.0, 0.0), (0.95, 0.0), (1.15, 0.06), (0.55, 0.11), (0.0, 0.12)],
            "water_foam", water_g, segments=16, location=(fx, fy, Z_WATER_TOP - 0.02),
        )

    boulder_specs = [
        ((8.7, -12.4, 1.0), (1.8, 1.6, 1.6), 1.1),
        ((9.3, -10.4, 1.0), (1.5, 1.4, 1.4), 1.7),
        ((13.1, -11.6, 1.0), (1.7, 1.8, 1.7), 2.3),
        ((13.2, -5.2, 1.0), (1.5, 1.9, 1.6), 2.9),
        ((8.7, -2.5, 1.1), (1.8, 1.6, 1.8), 3.5),
        ((8.8, 2.2, 1.1), (1.7, 1.8, 1.9), 4.1),
        ((13.2, 1.4, 1.0), (1.5, 2.0, 1.6), 4.4),
        ((13.2, 7.8, 1.2), (1.8, 2.2, 2.2), 4.7),
        ((9.1, 8.8, 1.2), (2.0, 2.0, 2.5), 5.3),
        ((12.7, 11.8, 1.3), (2.3, 2.4, 3.1), 5.9),
    ]
    for i, (bpos, bsz, sd) in enumerate(boulder_specs):
        _add_mossy_rock_outcrop(ctx, f"KY_river_boulder_{i}", bpos, bsz, sd, water_g)

    # Cầu cong đỏ (`KY_red_bridge`: bắc ngang sông theo trục X tại y = -7.8, nhịp 5.4 m)
    br_g = group(ctx, "KY_red_bridge_grp", g)
    bx0, bx1 = 8.15, 13.55
    by = BRIDGE_CENTER[1]
    bw = 2.1
    n_planks = 18
    bm_deck = bmesh.new()
    arch_pts_l, arch_pts_r, rail_pts_l, rail_pts_r = [], [], [], []
    for i in range(n_planks + 1):
        u = i / n_planks
        px = bx0 + u * (bx1 - bx0)
        pz = 2.05 + 0.88 * math.sin(math.pi * u)
        arch_pts_l.append((px, by - bw / 2.0, pz - 0.12))
        arch_pts_r.append((px, by + bw / 2.0, pz - 0.12))
        rail_pts_l.append((px, by - bw / 2.0, pz + 0.78))
        rail_pts_r.append((px, by + bw / 2.0, pz + 0.78))
        if i < n_planks:
            u_mid = (i + 0.5) / n_planks
            mx = bx0 + u_mid * (bx1 - bx0)
            mz = 2.05 + 0.88 * math.sin(math.pi * u_mid)
            slope = math.atan2(0.88 * math.pi * math.cos(math.pi * u_mid), bx1 - bx0)
            res = bmesh.ops.create_cube(bm_deck, size=1.0)
            bmesh.ops.scale(bm_deck, vec=((bx1 - bx0) / n_planks * 0.92, bw, 0.09), verts=res["verts"])
            bmesh.ops.rotate(bm_deck, cent=(0, 0, 0), matrix=Matrix.Rotation(-slope, 3, "Y"), verts=res["verts"])
            bmesh.ops.translate(bm_deck, vec=(mx, by, mz), verts=res["verts"])
    _finish(ctx, bm_deck, "KY_bridge_planks", "cedar_warm", br_g, uv_scale=0.45)

    kit.add_curved_vein_polyline(ctx.scene, "KY_bridge_arch_L", arch_pts_l, 0.14, 0.14, ctx.mats["vermilion"], br_g, sides=8)
    kit.add_curved_vein_polyline(ctx.scene, "KY_bridge_arch_R", arch_pts_r, 0.14, 0.14, ctx.mats["vermilion"], br_g, sides=8)
    kit.add_curved_vein_polyline(ctx.scene, "KY_bridge_rail_L", rail_pts_l, 0.07, 0.07, ctx.mats["vermilion"], br_g, sides=8)
    kit.add_curved_vein_polyline(ctx.scene, "KY_bridge_rail_R", rail_pts_r, 0.07, 0.07, ctx.mats["vermilion"], br_g, sides=8)

    for ip, u in enumerate((0.0, 0.33, 0.67, 1.0)):
        px = bx0 + u * (bx1 - bx0)
        pz = 2.05 + 0.88 * math.sin(math.pi * u)
        for si, sy in enumerate((by - bw / 2.0, by + bw / 2.0)):
            box(ctx, f"KY_bridge_post_{ip}_{si}", (px, sy, pz + 0.42), (0.13, 0.13, 0.95), "vermilion", br_g, bevel=0.01)
            lathe(ctx, f"KY_bridge_giboshi_{ip}_{si}",
                  [(0.0, 0.0), (0.08, 0.0), (0.09, 0.08), (0.05, 0.16), (0.0, 0.22)],
                  "gold", br_g, segments=12, location=(px, sy, pz + 0.90))

    # Thuyền mui gỗ TRỐNG HOÀN TOÀN (`KY_wooden_boat` — L2/L4: không nhân vật, không kiếm, không thúng hồng)
    boat_g = group(ctx, "KY_wooden_boat", g)
    bx, by_b, bz = BOAT_POS
    bm_hull = bmesh.new()
    hull_stations = [
        (-2.85, 0.06, 0.58, 0.62),
        (-2.10, 0.48, 0.02, 0.46),
        (-1.10, 0.76, -0.10, 0.38),
        (0.00, 0.80, -0.12, 0.36),
        (1.10, 0.76, -0.10, 0.38),
        (2.10, 0.48, 0.02, 0.46),
        (2.85, 0.06, 0.62, 0.66),
    ]
    rings = []
    for sy_off, hw, z_keel, z_gun in hull_stations:
        pts = [
            (-hw, sy_off, z_gun),
            (-hw * 0.72, sy_off, z_keel),
            (hw * 0.72, sy_off, z_keel),
            (hw, sy_off, z_gun),
            (hw * 0.84, sy_off, z_gun),
            (hw * 0.60, sy_off, z_keel + 0.09),
            (-hw * 0.60, sy_off, z_keel + 0.09),
            (-hw * 0.84, sy_off, z_gun),
        ]
        rings.append([bm_hull.verts.new((bx + x, by_b + y, bz + z)) for x, y, z in pts])
    for a, b in zip(rings, rings[1:]):
        for k in range(len(a)):
            kn = (k + 1) % len(a)
            bm_hull.faces.new([a[k], b[k], b[kn], a[kn]])
    for end_r, rev in ((rings[0], True), (rings[-1], False)):
        seq = list(reversed(end_r)) if rev else end_r
        bm_hull.faces.new(seq)
    _finish(ctx, bm_hull, "KY_boat_hull", "cedar_warm", boat_g, uv_scale=0.4)

    for ti, ty in enumerate((-1.3, 0.0, 1.3)):
        box(ctx, f"KY_boat_thwart_{ti}", (bx, by_b + ty, bz + 0.24), (1.28, 0.28, 0.06), "cedar_warm", boat_g, bevel=0.008)
    for pi, (px, py) in enumerate(((-0.56, -1.35), (0.56, -1.35), (-0.56, 1.35), (0.56, 1.35))):
        box(ctx, f"KY_boat_post_{pi}", (bx + px, by_b + py, bz + 0.76), (0.07, 0.07, 0.96), "hinoki_dark", boat_g, bevel=0.006)
    for si, sgn in enumerate((-1, 1)):
        box(ctx, f"KY_boat_canopy_slope_{si}", (bx + sgn * 0.38, by_b, bz + 1.34), (0.86, 3.10, 0.06),
            "cedar_warm", boat_g, rot=(0.0, sgn * 0.30, 0.0), bevel=0.008)
    box(ctx, "KY_boat_canopy_ridge", (bx, by_b, bz + 1.48), (0.14, 3.16, 0.08), "hinoki_dark", boat_g, bevel=0.008)
    return g


# ---------------- 3. Cổng Torii đỏ (6,6 × 6 m) + dây Shimenawa + 4 tua giấy trắng ----------------

def build_torii(ctx: Ctx, parent) -> bpy.types.Object:
    g = group(ctx, "KY_torii_grp", parent)
    g.rotation_mode = "XYZ"
    g.location = TORII_POS
    g.rotation_euler = (0.0, 0.0, TORII_RZ)

    col_span = 4.2
    h_col = 6.15
    for si, sgn in enumerate((-1, 1)):
        px = sgn * (col_span / 2.0)
        prism(ctx, f"KY_torii_pedestal_{si}", 16, 0.44, 0.0, 0.58, "stone_wall", g, r_top=0.38, bevel=0.02, location=(px, 0.0, 0.0))
        prism(ctx, f"KY_torii_pillar_{si}", 18, 0.31, 0.55, h_col, "vermilion", g, r_top=0.26, bevel=0.01, location=(px, 0.0, 0.0))

    box(ctx, "KY_torii_nuki", (0.0, 0.0, 4.95), (5.6, 0.24, 0.34), "vermilion", g, bevel=0.015)
    box(ctx, "KY_torii_gakuzuka", (0.0, 0.0, 5.55), (0.28, 0.22, 0.92), "vermilion", g, bevel=0.015)
    box(ctx, "KY_torii_tablet", (0.0, -0.14, 5.55), (0.68, 0.08, 0.88), "hinoki_dark", g, bevel=0.01)
    box(ctx, "KY_torii_tablet_rim", (0.0, -0.16, 5.55), (0.76, 0.05, 0.96), "gold", g, bevel=0.008)

    kasagi_pts, cap_pts = [], []
    for i in range(15):
        u = -1.0 + 2.0 * i / 14.0
        kx = u * 3.25
        kz = 6.12 + 0.36 * (u ** 4)
        kasagi_pts.append((kx, 0.0, kz))
        cap_pts.append((kx * 1.01, 0.0, kz + 0.16))
    kit.add_curved_vein_polyline(ctx.scene, "KY_torii_shimaki", kasagi_pts, 0.22, 0.22, ctx.mats["vermilion"], g, sides=8)
    kit.add_curved_vein_polyline(ctx.scene, "KY_torii_kasagi_cap", cap_pts, 0.27, 0.16, ctx.mats["roof_tile"], g, sides=8)

    rope_pts = []
    for i in range(13):
        u = -1.0 + 2.0 * i / 12.0
        rx = u * 2.15
        rz = 4.68 - 0.42 * (1.0 - u * u)
        rope_pts.append((rx, -0.18, rz))
    kit.add_curved_vein_polyline(ctx.scene, "KY_torii_shimenawa", rope_pts, 0.16, 0.13, ctx.mats["shimenawa"], g, sides=10)

    for ti, u in enumerate((-0.55, -0.18, 0.18, 0.55)):
        tx = u * 2.15
        tz = 4.68 - 0.42 * (1.0 - u * u)
        for zi in range(3):
            box(
                ctx, f"KY_torii_shide_{ti}_{zi}",
                (tx + (0.05 if zi % 2 else -0.05), -0.20, tz - 0.22 - zi * 0.20),
                (0.18, 0.02, 0.24), "white_paper", g, rot=(0.0, 0.25 if zi % 2 else -0.25, 0.0), bevel=0.003,
            )
    return g


# ---------------- 4. Bái điện (Haiden 13.6×8.8 m, mặt tiền hướng -Y), Chōzuya & Lầu chuông ----------------

def _fallback_haiden_roof_mesh(ctx: Ctx, name: str, width: float = 14.2, depth: float = 9.4, height: float = 5.55) -> bpy.types.Object:
    """Mái Bái điện `irimoya + karahafu` viền vàng (đáy tại z=0, rộng theo X, sâu theo Y, mặt trước karahafu hướng `-Y`)."""
    bm = bmesh.new()
    hw, hd = width / 2.0, depth / 2.0
    hip_w, hip_d = hw * 0.64, hd * 0.54
    z_mid = height * 0.48
    z_top = height
    v_eave = [
        bm.verts.new((-hw, -hd, 0.0)),
        bm.verts.new((hw, -hd, 0.0)),
        bm.verts.new((hw, hd, 0.0)),
        bm.verts.new((-hw, hd, 0.0)),
    ]
    v_mid = [
        bm.verts.new((-hip_w, -hip_d, z_mid)),
        bm.verts.new((hip_w, -hip_d, z_mid)),
        bm.verts.new((hip_w, hip_d, z_mid)),
        bm.verts.new((-hip_w, hip_d, z_mid)),
    ]
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new([v_eave[k], v_eave[kn], v_mid[kn], v_mid[k]])
    bm.faces.new(list(reversed(v_eave)))
    v_ridge_l = bm.verts.new((-hip_w * 0.92, 0.0, z_top))
    v_ridge_r = bm.verts.new((hip_w * 0.92, 0.0, z_top))
    bm.faces.new([v_mid[0], v_mid[1], v_ridge_r, v_ridge_l])
    bm.faces.new([v_mid[2], v_mid[3], v_ridge_l, v_ridge_r])
    bm.faces.new([v_mid[3], v_mid[0], v_ridge_l])
    bm.faces.new([v_mid[1], v_mid[2], v_ridge_r])

    fg_w = width * 0.28
    v_fg_l = bm.verts.new((-fg_w, -hd * 0.92, z_mid * 0.45))
    v_fg_r = bm.verts.new((fg_w, -hd * 0.92, z_mid * 0.45))
    v_fg_top = bm.verts.new((0.0, -hd * 0.62, z_top * 0.94))
    v_fg_back_l = bm.verts.new((-fg_w, -0.2, z_mid * 0.85))
    v_fg_back_r = bm.verts.new((fg_w, -0.2, z_mid * 0.85))
    v_fg_back_top = bm.verts.new((0.0, 0.0, z_top * 0.96))
    bm.faces.new([v_fg_l, v_fg_r, v_fg_top])
    bm.faces.new([v_fg_l, v_fg_top, v_fg_back_top, v_fg_back_l])
    bm.faces.new([v_fg_top, v_fg_r, v_fg_back_r, v_fg_back_top])

    kw = width * 0.22
    ky0, ky1 = -hd * 1.18, -hd * 0.55
    n_k = 12
    front_arc, back_arc = [], []
    for ik in range(n_k + 1):
        u = -1.0 + 2.0 * ik / n_k
        kx = u * kw
        kz = 0.15 + 1.05 * (math.cos(u * math.pi / 2.0) ** 1.4)
        front_arc.append(bm.verts.new((kx, ky0, kz)))
        back_arc.append(bm.verts.new((kx, ky1, kz + 0.35)))
    for ik in range(n_k):
        bm.faces.new([front_arc[ik], front_arc[ik + 1], back_arc[ik + 1], back_arc[ik]])

    ob = _finish(ctx, bm, name, "roof_tile", None, uv_scale=0.35, smooth=False)
    ob.data.materials.append(ctx.mats["gold"])
    for poly in ob.data.polygons:
        if poly.normal.y < -0.75 and poly.center.z > z_mid * 0.5:
            poly.material_index = 1
    ob.rotation_mode = "XYZ"
    return ob


def build_haiden_chozuya_belfry(ctx: Ctx, parent, clockwork_front_open: bool = False) -> bpy.types.Object:
    g = group(ctx, "KY_shrine_buildings_grp", parent)
    hx, hy = HAIDEN_CENTER

    # 1. Bái điện (`13.6 m` ngang theo X × `8.8 m` sâu theo Y, mặt tiền karahafu + bậc gỗ nhìn thẳng ra `-Y` về Torii & cầu thang!)
    hd_g = group(ctx, "KY_haiden_grp", g)
    box(ctx, "KY_haiden_stone_podium", (hx, hy, (Z_UPPER_COURT + Z_HAIDEN_PODIUM) / 2.0),
        (HAIDEN_WIDTH_X - 0.6, HAIDEN_DEPTH_Y - 0.6, Z_HAIDEN_PODIUM - Z_UPPER_COURT), "granite", hd_g, bevel=0.025)
    box(ctx, "KY_haiden_veranda_floor", (hx, hy, (Z_HAIDEN_PODIUM + Z_HAIDEN_FLOOR) / 2.0),
        (HAIDEN_WIDTH_X + 0.6, HAIDEN_DEPTH_Y + 0.6, Z_HAIDEN_FLOOR - Z_HAIDEN_PODIUM), "hinoki_dark", hd_g, bevel=0.02)
    box(ctx, "KY_haiden_tatami_floor", (hx, hy + 0.25, Z_HAIDEN_FLOOR + 0.04),
        (HAIDEN_WIDTH_X - 2.2, HAIDEN_DEPTH_Y - 2.2, 0.08), "tatami", hd_g, bevel=0.01)

    # 4 bậc gỗ tam cấp hiên trước hướng thẳng về `-Y` (cổng Torii đỏ & cầu thang đá)
    for si in range(4):
        sy = hy - HAIDEN_DEPTH_Y / 2.0 - 0.35 - si * 0.32
        sz = Z_HAIDEN_FLOOR - (si + 0.5) * ((Z_HAIDEN_FLOOR - Z_UPPER_COURT) / 4.0)
        box(ctx, f"KY_haiden_front_step_{si}", (hx, sy, (Z_UPPER_COURT + sz) / 2.0),
            (3.9, 0.36, sz - Z_UPPER_COURT + 0.08), "hinoki_dark", hd_g, bevel=0.01)

    # Lan can hiên gỗ engawa (mở giữa mặt trước -Y cho bậc lên xuống)
    vx0, vx1 = hx - HAIDEN_WIDTH_X / 2.0 - 0.2, hx + HAIDEN_WIDTH_X / 2.0 + 0.2
    vy0, vy1 = hy - HAIDEN_DEPTH_Y / 2.0 - 0.2, hy + HAIDEN_DEPTH_Y / 2.0 + 0.2
    box(ctx, "KY_haiden_rail_left", (vx0, hy, Z_HAIDEN_FLOOR + 0.48), (0.09, HAIDEN_DEPTH_Y + 0.4, 0.09), "hinoki_dark", hd_g, bevel=0.008)
    box(ctx, "KY_haiden_rail_right", (vx1, hy, Z_HAIDEN_FLOOR + 0.48), (0.09, HAIDEN_DEPTH_Y + 0.4, 0.09), "hinoki_dark", hd_g, bevel=0.008)
    box(ctx, "KY_haiden_rail_front_L", (hx - 4.45, vy0, Z_HAIDEN_FLOOR + 0.48), (4.9, 0.09, 0.09), "hinoki_dark", hd_g, bevel=0.008)
    box(ctx, "KY_haiden_rail_front_R", (hx + 4.45, vy0, Z_HAIDEN_FLOOR + 0.48), (4.9, 0.09, 0.09), "hinoki_dark", hd_g, bevel=0.008)

    # Hệ cột gỗ tròn bọc đai vàng chân cột (chừa thoáng trọn tầm nhìn vào 2 khoang giữa x = hx ± 1.45)
    col_xs = [hx - 5.6, hx - 2.9, hx, hx + 2.9, hx + 5.6]
    col_ys = [hy + 3.4, hy + 0.2, hy - 3.05, hy - 4.25]
    col_idx = 0
    for cy in col_ys:
        for cx in col_xs:
            # Hàng cột hiên karahafu (hy - 4.25) chỉ đặt đúng 2 cột đỡ mái hiên tại hx ± 2.9 để không che 2 bánh răng g_h1/g_h2!
            if cy < hy - 3.5 and abs(abs(cx - hx) - 2.9) > 0.25:
                continue
            prism(ctx, f"KY_haiden_col_{col_idx}", 14, 0.19, Z_HAIDEN_FLOOR, Z_HAIDEN_EAVE,
                  "hinoki_dark", hd_g, bevel=0.008, location=(cx, cy, 0.0))
            prism(ctx, f"KY_haiden_col_gold_{col_idx}", 14, 0.21, Z_HAIDEN_FLOOR, Z_HAIDEN_FLOOR + 0.28,
                  "gold", hd_g, bevel=0.006, location=(cx, cy, 0.0))
            col_idx += 1

    # Vách shoji trắng ngà mặt trước `-Y`: Bản cơ khí mở toang 2 ô cửa giữa (`bi in (1, 2)`) lộ rõ 2 đại bánh răng vàng `g_h1, g_h2`!
    wall_y_front = hy - 3.05
    z_shoji_mid = (Z_HAIDEN_FLOOR + Z_HAIDEN_EAVE - 0.42) / 2.0
    h_shoji = Z_HAIDEN_EAVE - Z_HAIDEN_FLOOR - 0.52
    for bi, bx_panel in enumerate((hx - 4.25, hx - 1.45, hx + 1.45, hx + 4.25)):
        pname = f"KY_haiden_shoji_front_mid_{bi - 1}" if bi in (1, 2) else f"KY_haiden_shoji_front_side_{bi}"
        if clockwork_front_open and bi in (1, 2):
            continue
        box(ctx, pname, (bx_panel, wall_y_front, z_shoji_mid),
            (2.55, 0.14, h_shoji), "shoji_cream", hd_g, bevel=0.008)
        # Nan gỗ khung cửa shoji để tường không trơn phẳng
        for kz in (-0.75, 0.0, 0.75):
            box(ctx, f"{pname}_muntin_{kz:+.2f}", (bx_panel, wall_y_front - 0.075, z_shoji_mid + kz),
                (2.56, 0.03, 0.05), "hinoki_dark", hd_g, bevel=0.003)

    # Vách hông trái (-X), phải (+X) và lưng (+Y)
    box(ctx, "KY_haiden_shoji_left", (hx - 5.55, hy + 0.2, z_shoji_mid),
        (0.16, 6.4, h_shoji), "shoji_cream", hd_g, bevel=0.008)
    if clockwork_front_open:
        # Ở bản cơ khí, mở thêm nửa trước hông phải (+X) để ánh sáng studio chiếu xiên thẳng vào 2 bánh răng vàng trong điện!
        box(ctx, "KY_haiden_shoji_right", (hx + 5.55, hy + 1.85, z_shoji_mid),
            (0.16, 3.1, h_shoji), "shoji_cream", hd_g, bevel=0.008)
    else:
        box(ctx, "KY_haiden_shoji_right", (hx + 5.55, hy + 0.2, z_shoji_mid),
            (0.16, 6.4, h_shoji), "shoji_cream", hd_g, bevel=0.008)
    box(ctx, "KY_haiden_shoji_back", (hx, hy + 3.35, z_shoji_mid),
        (11.1, 0.16, h_shoji), "shoji_cream" if clockwork_front_open else "hinoki_dark", hd_g, bevel=0.008)
    box(ctx, "KY_haiden_eave_beam", (hx, hy - 0.2, Z_HAIDEN_EAVE - 0.18),
        (HAIDEN_WIDTH_X - 1.0, HAIDEN_DEPTH_Y - 0.8, 0.36), "hinoki_dark", hd_g, bevel=0.015)

    # Mái Bái điện (`KY_haiden_roof` — nạp `e3_haiden_roof.glb` với `rotation_euler = (0, 0, 0)` để mặt trước `-Y` karahafu nhìn thẳng về Torii!)
    roof_glb = find_sculpt_path(("e3_haiden_roof.glb", "haiden_roof"))
    if roof_glb is not None:
        roof_ob = import_sculpt(
            ctx, roof_glb, "KY_haiden_roof", decimate=0.22,
            height=Z_HAIDEN_RIDGE - Z_HAIDEN_EAVE + 0.35, width=HAIDEN_WIDTH_X + 0.8, depth=HAIDEN_DEPTH_Y + 0.8,
            fallback_mat="roof_tile", max_tris=75000, color_boost="roof",
        )
    else:
        roof_ob = _fallback_haiden_roof_mesh(
            ctx, "KY_haiden_roof", width=HAIDEN_WIDTH_X + 0.8, depth=HAIDEN_DEPTH_Y + 0.8,
            height=Z_HAIDEN_RIDGE - Z_HAIDEN_EAVE + 0.35,
        )
    roof_ob.rotation_mode = "XYZ"   # L8
    roof_ob.location = (hx, hy - 0.35, Z_HAIDEN_EAVE - 0.20)
    roof_ob.rotation_euler = (0.0, 0.0, 0.0)   # Mặt trước karahafu (-Y) nhìn thẳng về cổng Torii đỏ & cầu thang đá phía trước (-Y)!
    roof_ob.parent = hd_g

    # 2. Chōzuya (nhà rửa tay mái tre vàng + bồn đá)
    cz_g = group(ctx, "KY_chozuya_grp", g)
    cx, cy, cz = CHOZUYA_POS
    box(ctx, "KY_chozuya_base", (cx, cy, cz + 0.10), (3.1, 2.5, 0.20), "granite", cz_g, bevel=0.015)
    box(ctx, "KY_chozuya_basin", (cx, cy, cz + 0.55), (1.15, 0.85, 0.72), "granite", cz_g, bevel=0.02)
    box(ctx, "KY_chozuya_basin_water", (cx, cy, cz + 0.88), (0.88, 0.60, 0.08), "water", cz_g, bevel=0.005)
    for pi, (dx, dy) in enumerate(((-1.25, -0.95), (1.25, -0.95), (-1.25, 0.95), (1.25, 0.95))):
        prism(ctx, f"KY_chozuya_post_{pi}", 10, 0.09, cz + 0.18, cz + 2.25, "bamboo_gold", cz_g, bevel=0.005, location=(cx + dx, cy + dy, 0.0))
    box(ctx, "KY_chozuya_fence_L", (cx, cy - 0.95, cz + 0.52), (2.4, 0.06, 0.65), "bamboo_gold", cz_g, bevel=0.005)
    box(ctx, "KY_chozuya_fence_R", (cx, cy + 0.95, cz + 0.52), (2.4, 0.06, 0.65), "bamboo_gold", cz_g, bevel=0.005)
    box(ctx, "KY_chozuya_fence_B", (cx - 1.25, cy, cz + 0.52), (0.06, 1.85, 0.65), "bamboo_gold", cz_g, bevel=0.005)
    for si, sgn in enumerate((-1, 1)):
        box(ctx, f"KY_chozuya_roof_{si}", (cx + sgn * 0.72, cy, cz + 2.52), (1.72, 2.95, 0.10),
            "bamboo_gold", cz_g, rot=(0.0, sgn * 0.42, 0.0), bevel=0.01)
    box(ctx, "KY_chozuya_ridge", (cx, cy, cz + 2.86), (0.18, 3.02, 0.12), "bamboo_gold", cz_g, bevel=0.01)

    # 3. Lầu chuông nhỏ (`KY_belfry_grp`) cạnh phải Bái điện
    bf_g = group(ctx, "KY_belfry_grp", g)
    bx, by, bz = BELFRY_POS
    prism(ctx, "KY_belfry_base", 4, 1.85, bz, bz + 0.55, "granite", bf_g, r_top=1.65, rot=math.pi / 4.0, bevel=0.02, location=(bx, by, 0.0))
    for pi, (dx, dy) in enumerate(((-0.92, -0.92), (0.92, -0.92), (-0.92, 0.92), (0.92, 0.92))):
        prism(ctx, f"KY_belfry_post_{pi}", 12, 0.11, bz + 0.52, bz + 2.65, "hinoki_dark", bf_g, bevel=0.006, location=(bx + dx, by + dy, 0.0))
    box(ctx, "KY_belfry_skirt_L", (bx, by - 0.92, bz + 0.85), (1.9, 0.08, 0.62), "cedar_warm", bf_g, bevel=0.006)
    box(ctx, "KY_belfry_skirt_F", (bx + 0.92, by, bz + 0.85), (0.08, 1.9, 0.62), "cedar_warm", bf_g, bevel=0.006)
    lathe(
        ctx, "KY_belfry_bell",
        [(0.0, 0.0), (0.42, 0.0), (0.44, 0.25), (0.40, 0.72), (0.28, 0.95), (0.12, 1.05), (0.0, 1.10)],
        "bronze", bf_g, segments=18, location=(bx, by, bz + 1.25),
    )
    prism(ctx, "KY_belfry_roof_lower", 4, 2.35, bz + 2.58, bz + 3.35, "roof_tile", bf_g, r_top=0.85, rot=math.pi / 4.0, bevel=0.015, location=(bx, by, 0.0))
    prism(ctx, "KY_belfry_roof_cap", 4, 0.92, bz + 3.32, bz + 3.95, "roof_tile", bf_g, r_top=0.08, rot=math.pi / 4.0, bevel=0.01, location=(bx, by, 0.0))
    return g


# ---------------- 5. Đồi rêu sau, Bậc lên tháp, Tháp 5 tầng, Cây phong đỏ (~1.65x), Đèn đá tōrō & Rừng trúc lá mảnh ----------------

def _fallback_pagoda_mesh(ctx: Ctx, name: str, height: float = PAGODA_HEIGHT) -> bpy.types.Object:
    """Tháp gỗ 5 tầng mái ngói + chóp đồng `sorin` 3 m (đáy tại z=0, mặt trước hướng `-Y`)."""
    bm = bmesh.new()
    res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(4.6, 4.6, 0.65), verts=res["verts"])
    bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.325), verts=res["verts"])
    body_h = height - 3.0
    z_cur = 0.65
    tier_h = (body_h - 0.65) / 5.0
    for t in range(5):
        scale_f = 1.0 - t * 0.095
        core_w = 2.75 * scale_f
        eave_w = 4.85 * scale_f
        rc = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(core_w, core_w, tier_h * 0.56), verts=rc["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0, z_cur + tier_h * 0.28), verts=rc["verts"])
        za = z_cur + tier_h * 0.50
        zb = z_cur + tier_h * 1.02
        hw0, hw1 = eave_w / 2.0, (core_w * 0.82) / 2.0
        v_bot = [bm.verts.new((-hw0, -hw0, za)), bm.verts.new((hw0, -hw0, za)), bm.verts.new((hw0, hw0, za)), bm.verts.new((-hw0, hw0, za))]
        v_top = [bm.verts.new((-hw1, -hw1, zb)), bm.verts.new((hw1, -hw1, zb)), bm.verts.new((hw1, hw1, zb)), bm.verts.new((-hw1, hw1, zb))]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([v_bot[k], v_bot[kn], v_top[kn], v_top[k]])
        bm.faces.new(list(reversed(v_bot)))
        bm.faces.new(v_top)
        z_cur += tier_h
    rc_mast = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.14, radius2=0.04, depth=3.05)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, height - 1.525), verts=rc_mast["verts"])
    for ir in range(9):
        zr = body_h + 0.35 + ir * 0.24
        rr = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.28 - ir * 0.015, radius2=0.28 - ir * 0.015, depth=0.05)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, zr), verts=rr["verts"])

    ob = _finish(ctx, bm, name, "roof_tile", None, uv_scale=0.38, smooth=False)
    ob.data.materials.append(ctx.mats["hinoki_dark"])
    ob.data.materials.append(ctx.mats["bronze"])
    for poly in ob.data.polygons:
        if poly.center.z > body_h + 0.05:
            poly.material_index = 2
        elif abs(poly.normal.z) < 0.25:
            poly.material_index = 1
    ob.rotation_mode = "XYZ"
    return ob


def _fallback_maple_on_rock_mesh(ctx: Ctx, name: str, height: float = MAPLE_HEIGHT) -> bpy.types.Object:
    """Cây phong đỏ cổ thụ uốn lượn bám trên mỏm đá rêu (đáy tại z=0, mặt trước hướng `-Y`)."""
    bm = bmesh.new()
    for rx, ry, rz, rr in ((0.0, 0.0, 1.3, 2.2), (-1.3, -0.6, 0.9, 1.5), (1.4, 0.5, 1.0, 1.6), (0.3, -1.2, 0.8, 1.35)):
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rr)
        for v in res["verts"]:
            v.co.z = max(0.0, v.co.z * 0.72 + rz)
            v.co.x += rx
            v.co.y += ry
    trunk_pts = [(0.0, 0.0, 1.6), (-0.65, -0.25, 3.8), (0.40, 0.15, 6.2), (-0.30, -0.15, 8.4), (0.15, 0.0, 10.2)]
    for (x0, y0, z0), (x1, y1, z1) in zip(trunk_pts, trunk_pts[1:]):
        seg = Vector((x1 - x0, y1 - y0, z1 - z0))
        rc = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.60, radius2=0.38, depth=seg.length + 0.25)
        rot = seg.to_track_quat("Z", "Y").to_matrix()
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot, verts=rc["verts"])
        bmesh.ops.translate(bm, vec=((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0), verts=rc["verts"])
    canopy = [
        (0.0, 0.0, height - 1.5, 3.6),
        (-2.8, -0.9, height - 3.0, 2.9),
        (2.9, 0.8, height - 2.8, 3.0),
        (-1.8, 2.1, height - 2.4, 2.7),
        (1.9, -2.0, height - 3.5, 2.6),
        (0.0, -2.6, height - 4.2, 2.3),
    ]
    for cx, cy, cz, cr in canopy:
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=cr)
        for v in res["verts"]:
            v.co.z *= 0.52
            v.co += Vector((cx, cy, cz))

    ob = _finish(ctx, bm, name, "maple_red", None, uv_scale=0.38, smooth=True)
    ob.data.materials.append(ctx.mats["hinoki_dark"])
    ob.data.materials.append(ctx.mats["hill_rock"])
    for poly in ob.data.polygons:
        if poly.center.z < 2.6:
            poly.material_index = 2
        elif poly.center.z < height - 5.0:
            poly.material_index = 1
    ob.rotation_mode = "XYZ"
    return ob


def _fallback_toro_lantern_mesh(ctx: Ctx, name: str, height: float = 2.15) -> bpy.types.Object:
    """Đèn đá tōrō lục giác truyền thống (đáy tại z=0, mặt trước hướng `-Y`)."""
    prof = [
        (0.0, 0.0),
        (0.46, 0.0),
        (0.42, 0.22),
        (0.20, 0.34),
        (0.18, 1.05),
        (0.42, 1.20),
        (0.32, 1.28),
        (0.30, 1.62),
        (0.58, 1.68),
        (0.32, 1.92),
        (0.14, 2.02),
        (0.0, height),
    ]
    ob = lathe(ctx, name, prof, "granite", None, segments=6, smooth=False)
    ob.data.materials.append(ctx.mats["lantern_glow"])
    for poly in ob.data.polygons:
        if 1.28 <= poly.center.z <= 1.62:
            poly.material_index = 1
    ob.rotation_mode = "XYZ"
    return ob


def _build_bamboo_grove(
    ctx: Ctx,
    name: str,
    origin: tuple[float, float, float],
    count: int,
    spread: float,
    culm_mat: str,
    leaf_mat: str,
    parent,
    seed: float = 1.0,
) -> bpy.types.Object:
    """Cụm trúc tự nhiên: thân trúc có mắt đốt + các chùm lá tre thon nhọn đan tầng mềm mại (thay đĩa tròn dẹt)."""
    bm = bmesh.new()
    ox, oy, oz = origin
    culm_faces: list = []
    leaf_faces: list = []

    for i in range(count):
        ang = i * 2.39996 + seed
        rad = spread * math.sqrt((i + 0.35) / count)
        bx = ox + rad * math.cos(ang)
        by = oy + rad * math.sin(ang)
        h = 7.4 + 3.0 * (0.5 + 0.5 * math.sin(i * 1.7 + seed))
        lean_dir = Vector((math.cos(ang + 0.3), math.sin(ang + 0.3), 0.0))
        lean_amp = 0.52 + 0.25 * (rad / max(0.5, spread))

        # Thân trúc uốn cong nhẹ 5 đốt từ gốc lên ngọn
        n_seg_h = 5
        rings = []
        for ks in range(n_seg_h + 1):
            f = ks / n_seg_h
            pz = oz + f * h
            curve = lean_amp * (f ** 1.65)
            cx_s = bx + lean_dir.x * curve
            cy_s = by + lean_dir.y * curve
            r_culm = 0.072 * (1.0 - 0.52 * f)
            ring = [
                bm.verts.new((cx_s + r_culm * math.cos(2.0 * math.pi * s / 7), cy_s + r_culm * math.sin(2.0 * math.pi * s / 7), pz))
                for s in range(7)
            ]
            rings.append(ring)
        for ks in range(n_seg_h):
            for s in range(7):
                sn = (s + 1) % 7
                culm_faces.append(bm.faces.new([rings[ks][s], rings[ks][sn], rings[ks + 1][sn], rings[ks + 1][s]]))
        culm_faces.append(bm.faces.new(rings[-1]))

        # Chùm lá tre thon mảnh đan tầng tự nhiên từ 52% đến 100% chiều cao thân trúc
        for wi in range(6):
            wf = 0.52 + 0.095 * wi
            wz = oz + wf * h
            wcurve = lean_amp * (wf ** 1.65)
            wx = bx + lean_dir.x * wcurve
            wy = by + lean_dir.y * wcurve
            n_blades = 7
            for bi_l in range(n_blades):
                ba = ang + wi * 1.15 + bi_l * (2.0 * math.pi / n_blades)
                dir_xy = Vector((math.cos(ba), math.sin(ba), 0.0))
                side_xy = Vector((-dir_xy.y, dir_xy.x, 0.0))
                blade_len = (0.78 + 0.24 * ((bi_l + wi) % 3) * 0.5) * (1.08 - 0.22 * (wi / 5.0))
                blade_w = 0.068
                droop = -0.18 - 0.12 * ((bi_l % 2) * 0.6)
                twig = Vector((wx, wy, wz)) + dir_xy * 0.10 + Vector((0.0, 0.0, 0.06))
                mid_pt = twig + dir_xy * (blade_len * 0.46) + Vector((0.0, 0.0, 0.08))
                tip_pt = twig + dir_xy * blade_len + Vector((0.0, 0.0, droop))
                v0 = bm.verts.new(twig)
                v_l = bm.verts.new(mid_pt + side_xy * blade_w)
                v_r = bm.verts.new(mid_pt - side_xy * blade_w)
                v_tip = bm.verts.new(tip_pt)
                # Mặt trên & mặt dưới mảnh để lá tre nhìn rõ từ mọi góc mà không bị backface mất nét
                leaf_faces.append(bm.faces.new([v0, v_r, v_tip, v_l]))
                v0_b = bm.verts.new(twig - Vector((0.0, 0.0, 0.008)))
                v_l_b = bm.verts.new(mid_pt + side_xy * blade_w - Vector((0.0, 0.0, 0.008)))
                v_r_b = bm.verts.new(mid_pt - side_xy * blade_w - Vector((0.0, 0.0, 0.008)))
                v_tip_b = bm.verts.new(tip_pt - Vector((0.0, 0.0, 0.008)))
                leaf_faces.append(bm.faces.new([v0_b, v_l_b, v_tip_b, v_r_b]))

    n_culm = len(culm_faces)
    ob = _finish(ctx, bm, name, culm_mat, parent, uv_scale=0.5, smooth=False)
    ob.data.materials.append(ctx.mats[leaf_mat])
    for idx_f, poly in enumerate(ob.data.polygons):
        if idx_f >= n_culm:
            poly.material_index = 1
    return ob


def build_hill_pagoda_and_flora(ctx: Ctx, parent, bamboo_metallic: bool = False) -> bpy.types.Object:
    g = group(ctx, "KY_nature_pagoda_grp", parent)

    # 1. Đồi rêu phía sau cao 12 m trên sân z=6 (`z = 6 → 18 m`) + 2 cụm tre sườn đồi
    # (Bản cơ khí đưa `KY_rear_hill_grp` vào `DROP` để thay bằng bệ bậc thang cơ khí theo đúng Ruling E3.7!)
    hill_g = group(ctx, "KY_rear_hill_grp", g)
    hill_peaks = [
        ((-8.6, 9.8, Z_UPPER_COURT), (8.8, 7.6, 12.0), 2.1),
        ((-11.2, 5.2, Z_UPPER_COURT), (5.6, 6.2, 8.6), 3.4),
        ((-4.2, 11.4, Z_UPPER_COURT), (6.4, 5.0, 7.2), 4.8),
        ((-11.8, -0.6, Z_UPPER_COURT), (3.8, 4.8, 4.4), 6.2),
    ]
    for i, (hpos, hsz, sd) in enumerate(hill_peaks):
        hp = mb.add_craggy_megalith(
            ctx.scene, f"KY_moss_hill_peak_{i}", (0.0, 0.0, 0.0), hsz,
            ctx.mats["hill_rock"], hill_g, taper_top=0.48, crag_amp=0.14, seed=sd,
        )
        hp.rotation_mode = "XYZ"
        hp.location = hpos
        hp.rotation_euler = (0.0, 0.0, i * 0.6)
        hp.data.materials.append(ctx.mats["moss_grass"])
        for poly in hp.data.polygons:
            poly.material_index = 1 if poly.normal.z > 0.42 else 0

    box(ctx, "KY_pagoda_hill_terrace", (-2.4, 10.2, (Z_UPPER_COURT + Z_PAGODA_TERRACE) / 2.0),
        (6.4, 6.2, Z_PAGODA_TERRACE - Z_UPPER_COURT), "stone_wall", hill_g, bevel=0.03)
    for si in range(10):
        sy = 6.0 + si * 0.32
        sz = Z_UPPER_COURT + (si + 1) * ((Z_PAGODA_TERRACE - Z_UPPER_COURT) / 10.0)
        box(ctx, f"KY_pagoda_hill_step_{si}", (-0.6, sy, (Z_UPPER_COURT + sz) / 2.0),
            (2.2, 0.36, sz - Z_UPPER_COURT), "granite", hill_g, bevel=0.015)

    # 2 cụm tre trên đồi sau (thuộc hill_g — tổng 3 cụm = 16 + 14 + 12 = 42 cây tre lá mảnh tự nhiên)
    _build_bamboo_grove(ctx, "KY_bamboo_grove_hill_mid", (-6.4, 9.4, 9.2), 14, 2.2,
                        "bamboo_green", "bamboo_leaf", hill_g, seed=2.5)
    _build_bamboo_grove(ctx, "KY_bamboo_grove_hill_right", (2.0, 11.6, 6.4), 12, 1.9,
                        "bamboo_green", "bamboo_leaf", hill_g, seed=4.9)

    # 2. Cụm tre góc trước-trái (GIỮ ở cả bản thật và bản cơ khí; bản cơ khí đổi sang tre vàng-đồng sáng)
    culm_mat = "gold" if bamboo_metallic else "bamboo_green"
    leaf_mat = "bamboo_gold" if bamboo_metallic else "bamboo_leaf"
    _build_bamboo_grove(ctx, "KY_bamboo_grove_left", (-11.1, -10.1, Z_UPPER_COURT), 16, 1.75,
                        culm_mat, leaf_mat, g, seed=1.1)

    # 3. Tháp gỗ 5 tầng (`KY_pagoda`: đứng tại `PAGODA_POS`, cao 14 m → đỉnh chạm `z = 24.0 m`)
    pagoda_glb = find_sculpt_path(("e3_five_tier_pagoda.glb", "five_tier_pagoda", "pagoda"))
    if pagoda_glb is not None:
        pagoda_ob = import_sculpt(
            ctx, pagoda_glb, "KY_pagoda", decimate=0.20, height=PAGODA_HEIGHT,
            fallback_mat="roof_tile", max_tris=60000, color_boost="roof",
        )
    else:
        pagoda_ob = _fallback_pagoda_mesh(ctx, "KY_pagoda", height=PAGODA_HEIGHT)
    pagoda_ob.rotation_mode = "XYZ"   # L8
    pagoda_ob.location = PAGODA_POS
    pagoda_ob.rotation_euler = (0.0, 0.0, math.pi / 2.0)   # mặt trước -Y xoay +90° hướng thẳng ra +X (phía sân & sông)
    pagoda_ob.parent = g

    # 4. Cây phong đỏ cổ thụ trên mỏm đá (`KY_maple_on_rock` — phóng đại ~1,65× cao 13,6 m, rộng 11,4 m rực rỡ giữa tháp & mép phải!)
    maple_glb = find_sculpt_path(("e3_maple_on_rock.glb", "maple_on_rock", "maple"))
    if maple_glb is not None:
        maple_ob = import_sculpt(
            ctx, maple_glb, "KY_maple_on_rock", decimate=0.24,
            height=MAPLE_HEIGHT, width=MAPLE_WIDTH, depth=MAPLE_DEPTH,
            fallback_mat="maple_red", max_tris=68000, color_boost="maple",
        )
    else:
        maple_ob = _fallback_maple_on_rock_mesh(ctx, "KY_maple_on_rock", height=MAPLE_HEIGHT)
    maple_ob.rotation_mode = "XYZ"   # L8
    maple_ob.location = MAPLE_POS
    maple_ob.rotation_euler = (0.0, 0.0, math.atan2(MAPLE_POS[1], MAPLE_POS[0]) + math.pi / 2.0)
    maple_ob.parent = g

    # 5. 5 Đèn đá tōrō (`KY_toro_lantern_0..4`) quay mặt trước (-Y) hướng thẳng ra ngoài từ gốc
    toro_glb = find_sculpt_path(("e3_toro_lantern.glb", "toro_lantern", "toro"))
    if toro_glb is not None:
        src_toro = import_sculpt(
            ctx, toro_glb, "KY_toro_lantern_0", decimate=0.06, height=2.15,
            fallback_mat="granite", max_tris=4000,
        )
    else:
        src_toro = _fallback_toro_lantern_mesh(ctx, "KY_toro_lantern_0", height=2.15)
    place_outward_instances(ctx, src_toro, TORO_PLACEMENTS, g, "KY_toro_lantern")

    return g
