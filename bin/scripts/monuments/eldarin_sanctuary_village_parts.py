"""
Bộ hàm dựng Cao Nguyên Ánh Sáng & Thánh Thôn Cổ Thụ Eldarin (A2 `eldarin-sanctuary-village`) —
dùng chung cho BẢN THẬT (`monuments/assemble_eldarin_sanctuary_village.py`)
và BẢN CƠ KHÍ (`clockwork/eldarin_sanctuary_village_mechanism_parts.py`).

Nguồn: `docs/p_all/wave1_design.md` (mục A2, đo trên concept 0,06 m/px, bao 40×40×50 m).
Ground truth 1:1:
  - `concepts/great_houses_locked_3d/concept_house_a2_eldarin_sanctuary_real_hero.jpg`
  - `concepts/great_houses_locked_3d/concept_house_a2_eldarin_sanctuary_clockwork_hero.jpg`

Chống spoil & Luật cứng (L1–L10):
  - Không tượng Eldarin, không Eryndra Lumielle, không biểu tượng Thất Diệp Nhất Chi Hoa.
  - Hoa pha lê ngọc lam trên tán cây đúng concept: emission <= 0,4.
  - Bảng đồng bản cơ khí có viền khắc nhưng KHÔNG chữ.
  - Nhập `.glb` TRELLIS: đặt `rotation_mode = 'XYZ'` TRƯỚC khi xoay, mặt trước lúc nặn hướng -Y;
    chưa có mesh `.glb` trong `parts/` thì dùng hình học sạch để test CPU chạy xanh.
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

SLUG = "eldarin-sanctuary-village"
PROJ_DIR = Path(r"E:\Akunarch\projects\eldarin-sanctuary-village")
REAL_PARTS_DIR = PROJ_DIR / "parts"
CW_PARTS_DIR = PROJ_DIR / "clockwork" / "parts"

# ---------------- Mốc kích thước chuẩn (m, Blender Z-up) ----------------
# Camera xem trước nhìn từ direction = (6.8, -7.6, 4.4) -> góc (+X, -Y) là mũi trước (hồ nước cắt góc),
# (-X, -Y) là cánh trái (làng N1, N2, thông nhỏ), (+X, +Y) là cánh phải (thác lớn, cầu vòm, thác nhỏ, N4),
# (-X, +Y) là đỉnh sau (cổng vòm đá rêu z=14, gốc cổ thụ bạc z=22, ngọn tán z=50).
BASE_HALF = 20.0          # Khối nền 40 × 40 m
Z_BASE_BOT = -2.0         # Đáy khối đá
Z_LAKE_BOT = 0.0          # Đáy hồ góc trước (+X, -Y)
Z_WATER = 2.0             # Mặt hồ / bến thuyền
Z_VILLAGE_LOW = 6.2       # Bậc làng thấp (N2, hàng rào, đường cuội đầu)
Z_VILLAGE_MID = 6.8       # Bậc làng giữa (N3)
Z_VILLAGE_HIGH = 7.8      # Bậc làng trên (N1)
Z_BRIDGE_DECK = 11.6      # Mặt cầu vòm đá & bậc nhà N4 (z=12.0)
Z_PORTAL_PLATFORM = 14.0  # Bậc cổng vòm đá rêu
Z_TREE_ROOT_BASE = 22.0   # Đỉnh vách đá / mặt trống gốc cổ thụ
Z_TREE_APEX = 50.0        # Ngọn tán cổ thụ (Ø 22 m, 9 cụm cầu)

PORTAL_POS = (-10.2, 2.8, Z_PORTAL_PLATFORM)
TREE_POS = (1.6, 9.6, Z_TREE_ROOT_BASE)
CAM_FACING_RZ = math.radians(45.0)  # Mặt trước (-Y) quay về góc camera (+X, -Y)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    is_clockwork: bool = False
    parts_dirs: tuple[Path, ...] = (REAL_PARTS_DIR, CW_PARTS_DIR)


# ---------------- Vật liệu PBR (100% có baseColorTexture, emission <= 0.4) ----------------

def _build_crystal_emissive_material(
    mat_name: str,
    tex_folder: str,
    base_rgb: tuple[float, float, float],
    emit_rgb: tuple[float, float, float],
    emit_strength: float = 0.36,
    rough_scale: float = 0.28,
    metallic: float = 0.12,
) -> bpy.types.Material:
    """Vật liệu PBR có texture đầy đủ kèm emissiveTexture <= 0.4 (tuân thủ nghiêm ngặt L2 & Golden Rule #6)."""
    emit_strength = min(float(emit_strength), 0.39)
    res = 512
    tdir = kit.POLY_DIR / "textures" / tex_folder
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    ao_p = tdir / "AO_2k.jpg"
    ao = kit.load_img_np(ao_p, res, is_data=True)[:, :, :1] if ao_p.exists() else np.ones_like(diff[:, :, :1])
    rough = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    luma = np.mean(diff, axis=2, keepdims=True)
    patina = np.clip(1.0 + (luma / max(1e-4, float(np.mean(luma))) - 1.0) * 0.45, 0.65, 1.35)
    albedo = np.clip(np.array(base_rgb, dtype=np.float32)[None, None, :] * patina * (0.55 + 0.45 * ao), 0.02, 0.98)

    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    glow_mask = np.clip(0.55 + 0.45 * np.sin(xx * math.pi * 6.0) * np.cos(yy * math.pi * 6.0), 0.15, 1.0)[:, :, None]
    emit_arr = np.clip(np.array(emit_rgb, dtype=np.float32)[None, None, :] * glow_mask, 0.0, 1.0)

    r_val = np.clip(rough * rough_scale + 0.08, 0.08, 0.95)
    orm = np.concatenate([np.clip(ao, 0.0, 1.0), r_val, np.full_like(r_val, metallic)], axis=2)

    col_img = kit.save_np_img(albedo, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    emit_img = kit.save_np_img(emit_arr, kit.BAKED_DIR / f"{mat_name}_emit.jpg", is_data=False)
    return kit.make_principled_gltf_material(
        mat_name, col_img, orm_img, nor_img, normal_strength=0.95, emit_img=emit_img, emit_strength=emit_strength
    )


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "cliff_rock": ph("ESV_cliff_rock", "rock_face_03", base_override_linear=(0.24, 0.25, 0.24), contrast=1.45, ao_strength=0.62),
        "moss_rock": ph("ESV_moss_rock", "mossy_rock", base_override_linear=(0.16, 0.28, 0.14), contrast=1.40, ao_strength=0.55),
        "grass_top": ph("ESV_grass_top", "aerial_grass_rock", base_override_linear=(0.18, 0.34, 0.13), contrast=1.30),
        "cobble": ph("ESV_cobble", "mossy_cobblestone", base_override_linear=(0.44, 0.43, 0.39), contrast=1.32),
        "stone_wall": ph("ESV_stone_wall", "mossy_stone_wall", base_override_linear=(0.36, 0.38, 0.34), contrast=1.35),
        "stone_trim": ph("ESV_stone_trim", "large_sandstone_blocks_01", base_override_linear=(0.52, 0.51, 0.46), contrast=1.25),
        "slate_roof": ph("ESV_slate_roof", "grey_roof_tiles_02", base_override_linear=(0.22, 0.26, 0.30), contrast=1.35),
        "plaster": ph("ESV_plaster", "painted_plaster_wall", base_override_linear=(0.68, 0.63, 0.54), contrast=1.15),
        "oak": ph("ESV_oak", "brown_planks_03", base_override_linear=(0.26, 0.17, 0.10), contrast=1.30),
        "cedar": ph("ESV_cedar", "fine_grained_wood", base_override_linear=(0.36, 0.23, 0.14), contrast=1.20),
        "silver_bark": ph("ESV_silver_bark", "bark_willow_02", base_override_linear=(0.64, 0.70, 0.73), contrast=1.42, metallic=0.16, rough_scale=0.68),
        "jade_vein": _build_crystal_emissive_material(
            "ESV_jade_vein", "marble_01", base_rgb=(0.18, 0.80, 0.74), emit_rgb=(0.24, 0.92, 0.84), emit_strength=0.38, rough_scale=0.28, metallic=0.12
        ),
        "canopy_leaf": ph("ESV_canopy_leaf", "mossy_rock", base_override_linear=(0.08, 0.32, 0.28), contrast=1.42),
        "crystal_flower": _build_crystal_emissive_material(
            "ESV_crystal_flower", "marble_01", base_rgb=(0.26, 0.90, 0.86), emit_rgb=(0.32, 0.98, 0.92), emit_strength=0.39, rough_scale=0.20, metallic=0.08
        ),
        "pine_leaf": ph("ESV_pine_leaf", "aerial_grass_rock", base_override_linear=(0.08, 0.24, 0.12), contrast=1.40),
        "lantern_glow": _build_crystal_emissive_material(
            "ESV_lantern_glow", "metal_plate_02", base_rgb=(0.92, 0.64, 0.22), emit_rgb=(0.96, 0.68, 0.24), emit_strength=0.38, rough_scale=0.30, metallic=0.10
        ),
        "brass": ph("ESV_brass", "metal_plate_02", base_override_linear=(0.72, 0.50, 0.18), metallic=0.95, rough_scale=0.55),
        "iron": ph("ESV_iron", "metal_plate_02", base_override_linear=(0.08, 0.08, 0.09), metallic=0.88, rough_scale=0.82),
        "water": kit.build_rippled_water_material(
            "ESV_water", deep_rgb=(0.04, 0.30, 0.34), shallow_rgb=(0.12, 0.58, 0.56), caustic_rgb=(0.24, 0.82, 0.78), roughness=0.20, emit_strength=0.20
        ),
        "waterfall": kit.build_rippled_water_material(
            "ESV_waterfall", deep_rgb=(0.16, 0.58, 0.60), shallow_rgb=(0.52, 0.86, 0.86), caustic_rgb=(0.78, 0.96, 0.96), roughness=0.16, emit_strength=0.26
        ),
    }


# ---------------- Tiện ích hình học & nhập Sculpt TRELLIS.2 ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
    if parent is not None:
        e.parent = parent
    return e


def _finish(ctx: Ctx, bm, name: str, mat: str, parent, uv_scale=0.34, smooth=False, location=(0, 0, 0), rotation=(0, 0, 0)):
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
          r_in: float = 0.0, r_top: float | None = None, rot: float = 0.0, bevel: float = 0.02, uv: float = 0.30):
    obj = kit.add_prism_ring(
        ctx.scene, name, r_out, r_in, z0, z1, sides=sides, bevel=bevel, rot_offset=rot,
        r_outer_top=r_top, r_inner_top=None if r_top is None else (r_in if r_in > 0 else 0.0),
    )
    obj.rotation_mode = "XYZ"
    kit.apply_box_uv_and_mat(obj, ctx.mats[mat], uv_scale=uv)
    if parent is not None:
        obj.parent = parent
    return obj


def tube(ctx: Ctx, name: str, r_in: float, r_out: float, z0: float, z1: float, mat: str, parent,
         seg: int = 36, bevel: float = 0.02, uv: float = 0.30):
    return prism(ctx, name, seg, r_out, z0, z1, mat, parent, r_in=r_in, bevel=bevel, uv=uv)


def lathe(ctx: Ctx, name: str, profile, mat: str, parent, segments=28, location=(0, 0, 0), rotation=(0, 0, 0), uv=0.6, smooth=True):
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


def find_sculpt_path(ctx: Ctx, candidates: tuple[str, ...]) -> Path | None:
    """Tìm mesh TRELLIS.2 `.glb` trong `projects/<slug>/parts/` hoặc `clockwork/parts/`."""
    for d in ctx.parts_dirs:
        if not d.is_dir():
            continue
        for c in candidates:
            p = d / c
            if p.is_file():
                return p
    return None


def _drop_small_islands(me, frac: float = 0.12):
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
        if isl:
            vs = {v for fc in isl for v in fc.verts}
            lo = Vector((min(v.co.x for v in vs), min(v.co.y for v in vs), min(v.co.z for v in vs)))
            hi = Vector((max(v.co.x for v in vs), max(v.co.y for v in vs), max(v.co.z for v in vs)))
            islands.append(((hi - lo).length, isl))
    if len(islands) > 1:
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
    decimate: float = 0.35,
    height: float | None = None,
    width: float | None = None,
    depth: float | None = None,
    center_z: bool = False,
    override_mat: str | None = None,
    max_faces: int = 80_000,
) -> bpy.types.Object:
    """Nhập mesh `.glb` TRELLIS.2, đặt `rotation_mode = 'XYZ'` TRƯỚC khi xoay (Luật L8), mặt trước hướng -Y."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new_objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new_objs if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"Không có mesh trong {path}")
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.context.view_layer.update()
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.rotation_mode = "XYZ"  # Luật L8: đặt TRƯỚC khi gán rotation_euler
    for o in new_objs:
        if o is not ob:
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    ctx.scene.collection.objects.link(ob)

    _drop_small_islands(ob.data, 0.12)
    co = [v.co for v in ob.data.vertices]
    mn = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    mx = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    span_z = max(1e-4, mx.z - mn.z)
    span_x = max(1e-4, mx.x - mn.x)
    span_y = max(1e-4, mx.y - mn.y)
    k = (height / span_z) if height else ((width / span_x) if width else 1.0)
    kx = (width / span_x) if (width and height) else k
    ky = (depth / span_y) if depth else k
    z_ref = 0.5 * (mn.z + mx.z) if center_z else mn.z
    ob.data.transform(
        Matrix.Diagonal((kx, ky, k, 1.0))
        @ Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, z_ref)))
    )
    n_polys = len(ob.data.polygons)
    eff_ratio = min(decimate, max_faces / n_polys) if (max_faces and n_polys > max_faces) else decimate
    if 0.0 < eff_ratio < 0.99 and n_polys > 2500:
        mod = ob.modifiers.new("decimate", "DECIMATE")
        mod.ratio = max(0.02, eff_ratio)
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.clear()
        old, ob.data = ob.data, me
        bpy.data.meshes.remove(old)
    if override_mat is not None:
        kit.apply_box_uv_and_mat(ob, ctx.mats[override_mat], uv_scale=0.38)
    else:
        slots = list(ob.data.materials)
        if not slots or any(s is None for s in slots):
            kit.apply_box_uv_and_mat(ob, ctx.mats["stone_wall"], uv_scale=0.38)
    ob.name = ob.data.name = name
    return ob


# ---------------- 1. Vách đá bậc thang 3 cấp & Hồ ngọc lam + 2 Thác nước ----------------

def build_cliff_and_water(ctx: Ctx, parent) -> bpy.types.Object:
    """Vách đá bậc thang 3 cấp (40×40 m), hồ ngọc lam góc trước (+X,-Y) và 2 thác nước."""
    g = group(ctx, "ESV_cliff_water_grp", parent)

    # Khối đá nền bậc 1 (bậc làng z = -2 -> 7.2, khoét hốc hồ ở góc trước +X,-Y)
    bm = bmesh.new()
    n_grid = 28
    top_grid = []
    bot_grid = []
    for iy in range(n_grid + 1):
        fy = iy / n_grid
        y = -19.2 + 38.4 * fy
        row_t, row_b = [], []
        for ix in range(n_grid + 1):
            fx = ix / n_grid
            x = -19.2 + 38.4 * fx
            # Khoét tròn nhẹ 3 góc ngoài trừ góc trước (+X, -Y) là mặt cắt vuông vức của hồ
            in_lake = (x > 0.5 and y < -2.2)
            if in_lake:
                zt = Z_LAKE_BOT + 0.15 * mb.fbm3(x * 0.25, y * 0.25, 0.5, seed=1.1)
            else:
                # Bậc 1 (làng trái): z ~ 6.2..9.5; Bậc 2 (cổng): z ~ 14.0; Bậc 3 (đỉnh cổ thụ): z ~ 22.0
                z_base = 6.4 + 2.2 * max(0.0, (y + 18.0) / 36.0)
                dist_portal = math.hypot(x - PORTAL_POS[0], y - PORTAL_POS[1])
                if dist_portal < 6.4 or (x < -5.8 and y > 0.5):
                    t_p = max(
                        min(1.0, max(0.0, (6.4 - dist_portal) / 2.4)),
                        min(1.0, max(0.0, (y - 0.5) / 4.2) * max(0.0, (-5.8 - x) / 3.8)),
                    )
                    z_base = max(z_base, z_base * (1.0 - t_p) + (Z_PORTAL_PLATFORM - 0.35) * t_p)
                if x > 2.5 and y > -3.5:
                    t_r = min(1.0, max(0.0, (x - 2.5) / 4.0) * max(0.0, (y + 3.5) / 4.0))
                    z_base = z_base * (1.0 - t_r) + 12.0 * t_r
                dx_tr, dy_tr = x - TREE_POS[0], y - TREE_POS[1]
                ang_tr = math.atan2(dy_tr, dx_tr)
                dist_tree = math.hypot(dx_tr, dy_tr) / (0.86 + 0.22 * abs(math.cos(3.5 * ang_tr + 0.6)))
                if dist_tree < 7.4:
                    t_tr = min(1.0, max(0.0, (7.4 - dist_tree) / 3.4))
                    step_tr = math.floor(t_tr * 4.0) / 4.0 * 0.45 + t_tr * 0.55
                    z_base = z_base * (1.0 - step_tr) + (Z_TREE_ROOT_BASE - 1.2) * step_tr
                # Làm phẳng nhẹ hành lang đường cuội & bậc thang để đá nền không trồi qua đường/bậc
                in_corridor = (-9.2 < x < 3.2 and -15.5 < y < 3.2)
                crag_amp = 0.16 if in_corridor else 0.72
                crag = crag_amp * mb.fbm3(x * 0.28, y * 0.28, z_base * 0.22, seed=2.7)
                zt = z_base + crag
            # Gọt gồ ghề mép vách đá ngoài và hai mặt vách cắt xuống hồ
            edge_x = abs(x) / 19.2
            edge_y = abs(y) / 19.2
            px, py = x, y
            if not (x > 0.4 and y < -2.0):
                n_edge = 0.95 * mb.fbm3(x * 0.24, y * 0.24, 1.3, seed=5.4)
                if edge_x > 0.84 or edge_y > 0.84 or (abs(x - 0.5) < 1.4 and y < -2.0) or (x > 0.5 and abs(y + 2.2) < 1.4):
                    px += n_edge * 0.65
                    py += n_edge * 0.65
            row_t.append(bm.verts.new((px, py, zt)))
            row_b.append(bm.verts.new((px, py, Z_BASE_BOT)))
        top_grid.append(row_t)
        bot_grid.append(row_b)

    for iy in range(n_grid):
        for ix in range(n_grid):
            bm.faces.new([top_grid[iy][ix], top_grid[iy][ix + 1], top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix]])
            bm.faces.new([bot_grid[iy][ix], bot_grid[iy + 1][ix], bot_grid[iy + 1][ix + 1], bot_grid[iy][ix + 1]])
    for ix in range(n_grid):
        bm.faces.new([bot_grid[0][ix], bot_grid[0][ix + 1], top_grid[0][ix + 1], top_grid[0][ix]])
        bm.faces.new([bot_grid[n_grid][ix + 1], bot_grid[n_grid][ix], top_grid[n_grid][ix], top_grid[n_grid][ix + 1]])
    for iy in range(n_grid):
        bm.faces.new([bot_grid[iy + 1][0], bot_grid[iy][0], top_grid[iy][0], top_grid[iy + 1][0]])
        bm.faces.new([bot_grid[iy][n_grid], bot_grid[iy + 1][n_grid], top_grid[iy + 1][n_grid], top_grid[iy][n_grid]])

    cliff_obj = _finish(ctx, bm, "ESV_cliff_terrain", "cliff_rock", g, uv_scale=0.14, smooth=True)
    cliff_obj.data.materials.append(ctx.mats["grass_top"])
    for poly in cliff_obj.data.polygons:
        if poly.normal.z > 0.78 and poly.center.z > 3.5:
            poly.material_index = 1

    # 9 mỏm đá tai mèo vát cạnh sắc nét bao hậu cảnh sau cổ thụ & rìa vách (TUYỆT ĐỐI KHÔNG che cổng vòm hay mọc trong hồ)
    crag_specs = (
        (-16.8, 7.2, 8.5, (4.4, 4.0, 10.5), 1.1),
        (-13.4, 13.2, 10.0, (5.2, 4.8, 13.0), 2.2),
        (-8.2, 15.6, 11.5, (5.8, 5.0, 14.5), 3.3),
        (-1.8, 16.4, 12.5, (6.2, 5.2, 15.5), 4.4),
        (5.2, 15.4, 11.8, (5.8, 5.0, 14.5), 5.5),
        (11.4, 12.8, 10.5, (5.2, 4.6, 13.0), 6.6),
        (15.2, 8.6, 9.2, (4.6, 4.2, 11.2), 7.7),
        (-17.4, -3.2, 3.8, (3.6, 3.6, 6.2), 8.8),
        (15.8, 0.6, 7.2, (3.8, 3.6, 6.8), 9.9),
    )
    for idx, (cx, cy, cz, sz, sd) in enumerate(crag_specs):
        _build_faceted_alpine_crag(ctx, f"ESV_cliff_crag_{idx}", (cx, cy, cz), sz, sd, g)

    # Cụm 14 mỏm vách đá tai mèo phân bậc phủ rêu đỡ trực tiếp bộ rễ bạc (thay trụ đồi tròn nhẵn)
    tx_c, ty_c = TREE_POS[0], TREE_POS[1]
    for r_i in range(14):
        ang_r = 2.0 * math.pi * r_i / 14.0 + 0.18 * (r_i % 2)
        rad_r = 3.2 if r_i < 6 else 5.4
        z_bot_r = 13.0 if r_i < 6 else 10.2
        h_r = (10.2 + 0.6 * (r_i % 3)) if r_i < 6 else (12.0 + 0.8 * (r_i % 2))
        w_r = 4.2 if r_i < 6 else 3.8
        _build_faceted_alpine_crag(
            ctx,
            f"ESV_tree_root_crag_{r_i}",
            (tx_c + rad_r * math.cos(ang_r), ty_c + rad_r * math.sin(ang_r), z_bot_r),
            (w_r, w_r * 0.92, h_r),
            21.0 + r_i * 1.7,
            g,
        )

    # 10 vách đá gồ ghề bám dọc hai mặt cắt vách đá xuống hồ (+X,-Y) & mép sườn trước
    lake_wall_crags = (
        (0.1, -6.2, 0.2, (3.2, 3.4, 7.2), 41.1),
        (0.0, -10.5, 0.2, (3.0, 3.6, 6.8), 42.2),
        (-0.2, -15.0, 0.0, (3.2, 3.4, 6.4), 43.3),
        (4.2, -2.0, 1.5, (3.4, 2.8, 8.8), 44.4),
        (10.2, -1.8, 1.8, (3.6, 3.0, 10.4), 45.5),
        (14.8, -1.9, 1.8, (3.8, 3.2, 10.6), 46.6),
        (17.8, -3.2, 1.2, (3.2, 3.2, 9.5), 47.7),
        (-9.5, -18.2, -1.5, (4.2, 2.6, 8.0), 48.8),
        (-15.5, -17.8, -1.5, (4.0, 2.8, 7.8), 49.9),
        (18.2, 4.8, -1.2, (2.8, 4.2, 12.6), 51.0),
    )
    for lw_i, (lx, ly, lz, lsz, lsd) in enumerate(lake_wall_crags):
        _build_faceted_alpine_crag(ctx, f"ESV_lake_wall_crag_{lw_i}", (lx, ly, lz), lsz, lsd, g)

    # Thành đá cắt góc hồ phía trước (+X, -Y)
    box(ctx, "ESV_lake_rim_front_L", (9.8, -19.1, -0.4), (18.4, 0.6, 3.2), "stone_trim", g)
    box(ctx, "ESV_lake_rim_front_R", (19.1, -10.8, -0.4), (0.6, 16.8, 3.2), "stone_trim", g)

    # Khối nước hồ ngọc lam (mặt cắt góc trước) + hồ thượng nguồn trên cầu
    box(ctx, "ESV_lake_water", (10.0, -11.0, 1.0), (17.8, 15.8, 2.0), "water", g, bevel=0.02, uv=0.18)
    box(ctx, "ESV_upper_pool", (6.8, 2.2, 11.1), (5.6, 7.2, 0.7), "water", g, bevel=0.02, uv=0.22)

    # 2 Thác nước: ESV_waterfall_0 (thác lớn dưới cầu) & ESV_waterfall_1 (thác nhỏ sau-phải)
    wf0_pts = [
        (5.6, -1.8, 11.3),
        (6.0, -3.2, 10.2),
        (6.4, -4.6, 7.6),
        (6.7, -5.8, 4.5),
        (7.0, -6.8, 2.0),
    ]
    _build_waterfall_sheet(ctx, "ESV_waterfall_0", wf0_pts, width=3.4, thick=0.35, parent=g)

    wf1_pts = [
        (8.2, 7.2, 18.0),
        (8.0, 6.0, 16.5),
        (7.7, 4.8, 14.2),
        (7.4, 3.6, 11.3),
    ]
    _build_waterfall_sheet(ctx, "ESV_waterfall_1", wf1_pts, width=2.4, thick=0.28, parent=g)

    return g


def _build_faceted_alpine_crag(
    ctx: Ctx,
    name: str,
    pos: tuple[float, float, float],
    size_xyz: tuple[float, float, float],
    seed: float,
    parent,
) -> bpy.types.Object:
    """Mỏm núi đá tai mèo đa diện vát cạnh sắc nét (thay trụ tròn thô), phủ rêu xanh ở các gờ bậc đỉnh."""
    bm = bmesh.new()
    sx, sy, sz = size_xyz
    n_sides = 7
    n_tiers = 5
    rings = []
    for iz in range(n_tiers + 1):
        f = iz / n_tiers
        z = f * sz
        taper = (1.0 - 0.72 * (f ** 1.25))
        lean_x = 0.12 * sx * math.sin(seed * 1.7 + f * 2.4)
        lean_y = 0.12 * sy * math.cos(seed * 2.3 + f * 2.1)
        row = []
        for k in range(n_sides):
            a = 2.0 * math.pi * k / n_sides + 0.18 * math.sin(seed + iz * 0.9)
            ridge = 0.78 + 0.34 * abs(math.cos(a * 2.5 + seed * 1.3))
            rx = 0.5 * sx * taper * ridge
            ry = 0.5 * sy * taper * ridge
            row.append(bm.verts.new((lean_x + rx * math.cos(a), lean_y + ry * math.sin(a), z)))
        rings.append(row)
    for iz in range(n_tiers):
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            bm.faces.new([rings[iz][k], rings[iz][kn], rings[iz + 1][kn], rings[iz + 1][k]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    obj = _finish(ctx, bm, name, "cliff_rock", parent, uv_scale=0.22, smooth=False, location=pos)
    obj.data.materials.append(ctx.mats["moss_rock"])
    for poly in obj.data.polygons:
        if poly.normal.z > 0.58 and poly.center.z > sz * 0.35:
            poly.material_index = 1
    return obj


def _build_waterfall_sheet(ctx: Ctx, name: str, spine_pts: list[tuple[float, float, float]], width: float, thick: float, parent):
    """Tấm thác nước cong + bọt trắng ở chân thác."""
    bm = bmesh.new()
    n_w = 8
    rings = []
    for x0, y0, z0 in spine_pts:
        row_f, row_b = [], []
        for iw in range(n_w + 1):
            u = (iw / n_w - 0.5) * width
            rip = 0.08 * math.sin(u * 4.5 + z0 * 1.8)
            row_f.append(bm.verts.new((x0 + u * 0.78, y0 - u * 0.62 + rip, z0)))
            row_b.append(bm.verts.new((x0 + u * 0.78 - thick * 0.5, y0 - u * 0.62 + thick * 0.5, z0 - 0.1)))
        rings.append((row_f, row_b))
    for i in range(len(rings) - 1):
        rf0, rb0 = rings[i]
        rf1, rb1 = rings[i + 1]
        for iw in range(n_w):
            bm.faces.new([rf0[iw], rf0[iw + 1], rf1[iw + 1], rf1[iw]])
            bm.faces.new([rb0[iw + 1], rb0[iw], rb1[iw], rb1[iw + 1]])
        bm.faces.new([rb0[0], rf0[0], rf1[0], rb1[0]])
        bm.faces.new([rf0[-1], rb0[-1], rb1[-1], rf1[-1]])
    _finish(ctx, bm, name, "waterfall", parent, uv_scale=0.35, smooth=True)
    bx, by, bz = spine_pts[-1]
    lathe(
        ctx, f"{name}_foam",
        [(0, -0.05), (width * 0.68, -0.05), (width * 0.72, 0.18), (width * 0.45, 0.32), (0, 0.35)],
        "waterfall", parent, segments=20, location=(bx, by, bz),
    )


# ---------------- 2. Đường cuội, Bậc đá cong, Cầu vòm đá, Bến gỗ & Thuyền ----------------

def build_paths_bridge_and_dock(ctx: Ctx, parent) -> bpy.types.Object:
    """Đường cuội uốn, bậc đá cong 12 bậc lên cổng, cầu vòm đá 1 nhịp, bến gỗ & thuyền."""
    g = group(ctx, "ESV_paths_bridge_grp", parent)

    # Đường cuội uốn nổi rõ từ sân làng trước-trái lên ngã ba cầu vòm & nhà N4
    path_pts = [
        (-4.8, -14.2, 6.72),
        (-5.6, -11.2, 7.12),
        (-5.4, -8.0, 7.82),
        (-4.6, -4.8, 8.82),
        (-3.0, -2.3, 9.92),
        (0.5, -2.0, 10.95),
        (2.5, -2.2, 11.62),
    ]
    kit.add_curved_vein_polyline(ctx.scene, "ESV_cobble_path", path_pts, 1.72, 1.45, ctx.mats["cobble"], g, sides=8, uv_scale=0.42)

    path_right_pts = [
        (8.8, -0.2, 11.88),
        (10.8, 0.8, 12.08),
        (12.2, 1.8, 12.25),
    ]
    kit.add_curved_vein_polyline(ctx.scene, "ESV_cobble_path_right", path_right_pts, 1.32, 1.15, ctx.mats["cobble"], g, sides=8, uv_scale=0.42)

    # Bậc đá cong lên cổng vòm (12 bậc đá bản rộng xếp cung chữ S từ đường cuội z=9.8 lên thẳng bệ cổng mới)
    stair_g = group(ctx, "ESV_curved_stair_grp", g)
    n_steps = 12
    for i in range(n_steps):
        t = i / (n_steps - 1)
        ang = math.radians(-48.0 + 84.0 * t)
        sx = -4.2 - 4.8 * t - 0.85 * math.sin(t * math.pi)
        sy = -2.4 + 3.8 * t
        sz = 9.65 + (Z_PORTAL_PLATFORM + 0.10 - 9.65) * t
        st = box(ctx, f"ESV_stair_step_{i}", (sx, sy, sz), (2.35, 0.92, 0.48), "stone_trim", stair_g, rot=(0.0, 0.0, ang), bevel=0.025)
        _ = st

    # Cầu vòm đá 1 nhịp lan can trụ dày dặn bắc qua thác lớn
    bridge_g = group(ctx, "ESV_stone_bridge", g)
    kit.add_stone_arch_bridge_or_gate(
        ctx.scene,
        "ESV_arch_bridge",
        (2.4, -2.4),
        (8.8, -0.4),
        z_foot=9.2,
        z_crown_inner=11.05,
        arch_thickness=0.84,
        deck_width=3.05,
        mat_stone=ctx.mats["stone_wall"],
        mat_trim=ctx.mats["stone_trim"],
        parent=bridge_g,
        n_voussoirs=13,
        with_parapet=True,
    )
    for k in range(4):
        tk = k / 3.0
        bx = 2.4 + (8.8 - 2.4) * tk
        by = -2.4 + (-0.4 - (-2.4)) * tk
        bz = 11.88 + 0.48 * math.sin(tk * math.pi)
        for sgn in (-1, 1):
            box(ctx, f"ESV_bridge_post_{k}_{'L' if sgn < 0 else 'R'}", (bx - 0.38 * sgn, by + 1.32 * sgn, bz + 0.42),
                (0.36, 0.36, 0.88), "stone_trim", bridge_g, bevel=0.02)

    # Bến gỗ (ESV_wooden_dock) + Thuyền gỗ (ESV_wooden_boat) ở bờ hồ trước
    dock_g = group(ctx, "ESV_wooden_dock", g)
    dock_ang = math.radians(-38.0)
    dx0, dy0, dz0 = 2.8, -11.2, Z_WATER + 0.38
    box(ctx, "ESV_dock_deck", (dx0, dy0, dz0), (4.6, 1.85, 0.14), "oak", dock_g, rot=(0, 0, dock_ang), bevel=0.015)
    for i, lx in enumerate((-1.9, -0.6, 0.7, 1.9)):
        for sgn in (-1, 1):
            ly = sgn * 0.78
            wx = dx0 + lx * math.cos(dock_ang) - ly * math.sin(dock_ang)
            wy = dy0 + lx * math.sin(dock_ang) + ly * math.cos(dock_ang)
            prism(ctx, f"ESV_dock_pile_{i}_{'L' if sgn < 0 else 'R'}", 10, 0.12, Z_LAKE_BOT, dz0 + 0.28, "oak", dock_g).location = (wx, wy, 0.0)

    boat_g = _build_wooden_boat(ctx, "ESV_wooden_boat", g)
    boat_g.location = (2.2, -12.9, Z_WATER + 0.08)
    boat_g.rotation_euler = (0.0, 0.0, dock_ang)
    return g


def _build_wooden_boat(ctx: Ctx, name: str, parent) -> bpy.types.Object:
    """Thuyền gỗ mũi nhọn neo cạnh bến."""
    g = group(ctx, name, parent)
    bm = bmesh.new()
    n_u, n_v = 14, 8
    L, W, H = 3.8, 1.25, 0.52
    rings = []
    for iu in range(n_u + 1):
        u = (iu / n_u) * 2.0 - 1.0
        w_scale = max(0.04, math.sin(math.acos(max(-0.99, min(0.99, u)))) ** 0.85)
        z_sheer = 0.14 * (u * u)
        row = []
        for iv in range(n_v + 1):
            v = (iv / n_v) * 2.0 - 1.0
            y = v * (W * 0.5) * w_scale
            z = (v * v) * H + z_sheer
            row.append(bm.verts.new((u * (L * 0.5), y, z)))
        rings.append(row)
    for iu in range(n_u):
        for iv in range(n_v):
            bm.faces.new([rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][iv + 1], rings[iu][iv + 1]])
    geom = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    for v in [e for e in geom["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += 0.06
    _finish(ctx, bm, f"{name}_hull", "cedar", g, uv_scale=0.6, smooth=True)
    for k, bx in enumerate((-0.85, 0.0, 0.85)):
        box(ctx, f"{name}_seat_{k}", (bx, 0.0, 0.36), (0.28, 0.92 - 0.12 * abs(bx), 0.06), "oak", g, bevel=0.01)
    return g


# ---------------- 3. Làng 4 Nhà khung gỗ mái ngói đá + Hàng rào, Thùng gỗ, Thông nhỏ, Đèn lồng ----------------

def _build_timber_house(
    ctx: Ctx,
    name: str,
    pos: tuple[float, float, float],
    size_xyz: tuple[float, float, float],
    roof_h: float,
    rot_z: float,
    parent,
    with_chimney: bool = True,
    with_dormer: bool = False,
    with_porch: bool = False,
    roof_mat: str = "slate_roof",
) -> bpy.types.Object:
    """Nhà khung gỗ mái ngói đá dốc (style Bắc Âu / Fantasy Eldarin đúng concept)."""
    g = group(ctx, name, parent)
    wx, wy, wz = pos
    sx, sy, sz = size_xyz

    # Móng đá + thân tường trát vữa khung gỗ sồi
    box(ctx, f"{name}_plinth", (0, 0, 0.3), (sx + 0.24, sy + 0.24, 0.6), "stone_wall", g, bevel=0.02)
    box(ctx, f"{name}_wall", (0, 0, 0.6 + sz / 2), (sx, sy, sz), "plaster", g, bevel=0.02)

    # Khung dầm gỗ đứng, ngang & chéo
    for sgn_x in (-1, 1):
        for sgn_y in (-1, 1):
            box(ctx, f"{name}_post_{sgn_x > 0}_{sgn_y > 0}", (sgn_x * sx / 2, sgn_y * sy / 2, 0.6 + sz / 2),
                (0.18, 0.18, sz + 0.04), "oak", g, bevel=0.01)
    for z_beam in (0.65, 0.6 + sz * 0.52, 0.6 + sz):
        box(ctx, f"{name}_beam_z_{int(z_beam * 10)}", (0, 0, z_beam), (sx + 0.12, sy + 0.12, 0.14), "oak", g, bevel=0.01)

    # Đầu hồi tam giác trước/sau + Mái dốc 2 mặt
    z_eave = 0.6 + sz
    z_ridge = z_eave + roof_h
    ov_x, ov_y = 0.45, 0.55
    bm_g = bmesh.new()
    for sgn_y in (-1, 1):
        yy = sgn_y * (sy / 2)
        v0 = bm_g.verts.new((-sx / 2, yy, z_eave))
        v1 = bm_g.verts.new((sx / 2, yy, z_eave))
        v2 = bm_g.verts.new((0.0, yy, z_ridge - 0.12))
        bm_g.faces.new([v0, v1, v2] if sgn_y < 0 else [v1, v0, v2])
    _finish(ctx, bm_g, f"{name}_gable", "plaster", g, uv_scale=0.38)

    slope_len = math.hypot(sx / 2 + ov_x, roof_h)
    slope_ang = math.atan2(roof_h, sx / 2 + ov_x)
    for sgn_x, side in ((-1, "L"), (1, "R")):
        cx_r = sgn_x * (sx / 4 + ov_x * 0.38)
        cz_r = z_eave + roof_h * 0.48
        box(
            ctx, f"{name}_roof_{side}", (cx_r, 0.0, cz_r), (slope_len, sy + 2 * ov_y, 0.22),
            roof_mat, g, rot=(0.0, sgn_x * slope_ang, 0.0), bevel=0.02, uv=0.42
        )
        # Diềm gỗ đầu hồi
        for sgn_y, fb in ((-1, "F"), (1, "B")):
            box(
                ctx, f"{name}_barge_{side}_{fb}", (cx_r, sgn_y * (sy / 2 + ov_y - 0.06), cz_r - 0.04),
                (slope_len + 0.08, 0.14, 0.26), "oak", g, rot=(0.0, sgn_x * slope_ang, 0.0), bevel=0.01
            )
    box(ctx, f"{name}_ridge", (0.0, 0.0, z_ridge + 0.06), (0.26, sy + 2 * ov_y + 0.1, 0.24), "stone_trim", g, bevel=0.02)

    # Cửa gỗ & cửa sổ
    box(ctx, f"{name}_door", (0.0, -sy / 2 - 0.04, 1.65), (1.15, 0.14, 2.1), "cedar", g, bevel=0.015)
    box(ctx, f"{name}_door_frame", (0.0, -sy / 2 - 0.06, 1.65), (1.35, 0.18, 2.25), "oak", g, bevel=0.015)
    for sgn_x in (-1, 1):
        box(ctx, f"{name}_win_{'L' if sgn_x < 0 else 'R'}", (sgn_x * sx * 0.30, -sy / 2 - 0.04, 2.1),
            (0.85, 0.12, 1.05), "oak", g, bevel=0.01)

    if with_chimney:
        ch_x = sx * 0.38
        ch_h = roof_h + sz * 0.75 + 1.4
        box(ctx, f"{name}_chimney", (ch_x, 0.15, 0.6 + ch_h / 2), (0.95, 0.95, ch_h), "stone_wall", g, bevel=0.025)
        box(ctx, f"{name}_chimney_cap", (ch_x, 0.15, 0.6 + ch_h + 0.14), (1.18, 1.18, 0.28), "stone_trim", g, bevel=0.02)

    if with_dormer:
        box(ctx, f"{name}_dormer_body", (sx * 0.24, -0.35, z_eave + roof_h * 0.42), (1.45, 1.55, 1.35), "plaster", g, bevel=0.015)
        box(ctx, f"{name}_dormer_roof", (sx * 0.24, -0.35, z_eave + roof_h * 0.42 + 0.85), (1.75, 1.85, 0.45), roof_mat, g, bevel=0.02)

    if with_porch:
        box(ctx, f"{name}_porch_body", (sx * 0.58, -0.2, 1.45), (1.35, sy * 0.58, 1.75), "oak", g, bevel=0.015)
        box(ctx, f"{name}_porch_roof", (sx * 0.60, -0.2, 2.45), (1.65, sy * 0.66, 0.18), roof_mat, g, rot=(0.0, 0.35, 0.0), bevel=0.015)

    g.location = (wx, wy, wz)
    g.rotation_euler = (0.0, 0.0, rot_z)
    return g


def _build_lantern(ctx: Ctx, name: str, pos: tuple[float, float, float], parent, scale: float = 1.32) -> bpy.types.Object:
    """Đèn lồng đá/đồng ánh vàng ấm (emission <= 0.4)."""
    g = group(ctx, name, parent)
    x, y, z = pos
    prism(ctx, f"{name}_base", 6, 0.30 * scale, 0.0, 0.24 * scale, "brass", g)
    prism(ctx, f"{name}_core", 6, 0.24 * scale, 0.24 * scale, 0.82 * scale, "lantern_glow", g)
    prism(ctx, f"{name}_cap", 6, 0.38 * scale, 0.82 * scale, 1.10 * scale, "brass", g, r_top=0.06 * scale)
    g.location = (x, y, z)
    return g


def build_village_houses_and_props(ctx: Ctx, parent, roof_mat: str = "slate_roof", pine_mat: str = "pine_leaf") -> bpy.types.Object:
    """4 nhà khung gỗ mái ngói đá (N1..N4), 2 hàng rào, 6 thùng gỗ, 4 cây thông nhỏ, 6 đèn lồng."""
    g = group(ctx, "ESV_village_grp", parent)

    # N1: Nhà lớn 2 tầng + dormer + ống khói (trái)
    _build_timber_house(
        ctx, "ESV_house_0", (-12.0, -7.2, Z_VILLAGE_HIGH), (5.8, 6.6, 4.2), roof_h=3.4,
        rot_z=math.radians(38.0), parent=g, with_chimney=True, with_dormer=True, roof_mat=roof_mat
    )
    # N2: Nhà nhỏ trước-trái + hiên phụ
    _build_timber_house(
        ctx, "ESV_house_1", (-8.8, -13.0, Z_VILLAGE_LOW), (4.2, 4.8, 3.0), roof_h=2.4,
        rot_z=math.radians(38.0), parent=g, with_chimney=False, with_porch=True, roof_mat=roof_mat
    )
    # N3: Nhà giữa + ống khói (cạnh đường cuội & bến thuyền)
    _build_timber_house(
        ctx, "ESV_house_2", (-1.0, -7.6, Z_VILLAGE_MID), (4.6, 5.2, 3.3), roof_h=2.7,
        rot_z=math.radians(38.0), parent=g, with_chimney=True, with_dormer=False, roof_mat=roof_mat
    )
    # N4: Nhà sau-phải + ống khói (bên phải cầu vòm đá)
    _build_timber_house(
        ctx, "ESV_house_3", (13.0, 3.2, 11.8), (4.2, 4.6, 3.2), roof_h=2.6,
        rot_z=math.radians(-42.0), parent=g, with_chimney=True, with_dormer=False, roof_mat=roof_mat
    )

    # 2 cụm hàng rào gỗ (ESV_fence_0, ESV_fence_1)
    for fi, (fx, fy, fz, fang) in enumerate(((-2.8, -14.2, Z_VILLAGE_LOW, 38.0), (-5.8, -14.8, Z_VILLAGE_LOW, -52.0))):
        fg = group(ctx, f"ESV_fence_{fi}", g)
        for p in (-1.2, 0.0, 1.2):
            box(ctx, f"ESV_fence_{fi}_post_{p}", (p, 0, 0.55), (0.16, 0.16, 1.1), "oak", fg, bevel=0.01)
        for rz in (0.35, 0.78):
            box(ctx, f"ESV_fence_{fi}_rail_{int(rz * 100)}", (0, 0, rz), (2.6, 0.08, 0.12), "oak", fg, bevel=0.01)
        fg.location = (fx, fy, fz)
        fg.rotation_euler = (0.0, 0.0, math.radians(fang))

    # 6 thùng gỗ (ESV_barrel_0..5)
    barrel_locs = (
        (0.8, -9.8, Z_VILLAGE_MID),
        (1.4, -9.3, Z_VILLAGE_MID),
        (0.4, -9.2, Z_VILLAGE_MID),
        (-3.4, -13.6, Z_VILLAGE_LOW),
        (-3.9, -13.2, Z_VILLAGE_LOW),
        (-7.0, -14.2, Z_VILLAGE_LOW),
    )
    for bi, (bx, by, bz) in enumerate(barrel_locs):
        lathe(
            ctx, f"ESV_barrel_{bi}",
            [(0, 0), (0.32, 0), (0.38, 0.42), (0.32, 0.84), (0, 0.84)],
            "oak", g, segments=14, location=(bx, by, bz),
        )

    # 4 cây thông nhỏ bên rìa vách trái (ESV_pine_0..3)
    pine_locs = (
        (-16.2, -12.8, Z_VILLAGE_LOW + 0.5, 1.0),
        (-16.8, -10.4, Z_VILLAGE_HIGH - 0.2, 1.15),
        (-15.2, -14.2, Z_VILLAGE_LOW + 0.2, 0.90),
        (-16.5, -8.0, Z_VILLAGE_HIGH + 0.3, 1.05),
    )
    for pi, (px, py, pz, sc) in enumerate(pine_locs):
        pg = group(ctx, f"ESV_pine_{pi}", g)
        prism(ctx, f"ESV_pine_{pi}_trunk", 8, 0.22 * sc, 0.0, 1.4 * sc, "oak", pg, r_top=0.12 * sc)
        for ti in range(4):
            z0_t = (0.9 + ti * 0.85) * sc
            r_t = (1.35 - ti * 0.26) * sc
            prism(ctx, f"ESV_pine_{pi}_tier_{ti}", 10, r_t, z0_t, z0_t + 1.25 * sc, pine_mat, pg, r_top=0.05)
        pg.location = (px, py, pz)

    # 6 đèn lồng (ESV_lantern_0..5: 4 nổi rõ mặt tiền cổng vòm + 2 dọc đường làng)
    lantern_locs = (
        (PORTAL_POS[0] - 0.95, PORTAL_POS[1] - 2.35, Z_PORTAL_PLATFORM + 3.45),
        (PORTAL_POS[0] + 2.35, PORTAL_POS[1] + 0.95, Z_PORTAL_PLATFORM + 3.45),
        (PORTAL_POS[0] - 0.85, PORTAL_POS[1] - 3.05, Z_PORTAL_PLATFORM + 0.56),
        (PORTAL_POS[0] + 3.05, PORTAL_POS[1] + 0.85, Z_PORTAL_PLATFORM + 0.56),
        (-4.2, -3.2, 9.75),
        (1.8, -3.0, 11.45),
    )
    for li, lpos in enumerate(lantern_locs):
        _build_lantern(ctx, f"ESV_lantern_{li}", lpos, g, scale=1.42 if li < 4 else 1.20)

    return g


# ---------------- 4. Cổng vòm đá rêu 1 cửa + Bệ bậc tròn (z = 14 m) ----------------

def _build_procedural_stone_arch(ctx: Ctx, name: str, mat_main: str = "stone_wall", mat_trim: str = "stone_trim") -> bpy.types.Object:
    """Mesh cổng vòm đá rêu 1 cửa nhìn thẳng mặt trước (-Y), đáy tại z=0, cao 7.2 m, rộng 5.2 m."""
    bm = bmesh.new()
    # 2 trụ cổng + vòm bán nguyệt
    w_outer, w_inner = 2.5, 1.45
    h_spring, h_total = 4.4, 7.2
    depth = 1.35
    n_arc = 18
    outer_pts = [(-w_outer, 0.0), (-w_outer, h_spring)]
    inner_pts = [(-w_inner, 0.0), (-w_inner, h_spring)]
    for i in range(1, n_arc):
        a = math.pi * (1.0 - i / n_arc)
        outer_pts.append((w_outer * math.cos(a), h_spring + (h_total - h_spring) * math.sin(a)))
        inner_pts.append((w_inner * math.cos(a), h_spring + (h_total - h_spring - 0.85) * math.sin(a)))
    outer_pts += [(w_outer, h_spring), (w_outer, 0.0)]
    inner_pts += [(w_inner, h_spring), (w_inner, 0.0)]

    m = len(outer_pts)
    of = [bm.verts.new((x, -depth / 2, z)) for x, z in outer_pts]
    ob = [bm.verts.new((x, depth / 2, z)) for x, z in outer_pts]
    inf = [bm.verts.new((x, -depth / 2, z)) for x, z in inner_pts]
    inb = [bm.verts.new((x, depth / 2, z)) for x, z in inner_pts]
    for k in range(m - 1):
        bm.faces.new([of[k], of[k + 1], inf[k + 1], inf[k]])
        bm.faces.new([ob[k + 1], ob[k], inb[k], inb[k + 1]])
        bm.faces.new([of[k + 1], of[k], ob[k], ob[k + 1]])
        bm.faces.new([inf[k], inf[k + 1], inb[k + 1], inb[k]])
    bm.faces.new([of[0], inf[0], inb[0], ob[0]])
    bm.faces.new([of[-1], ob[-1], inb[-1], inf[-1]])

    obj = _finish(ctx, bm, name, mat_main, None, uv_scale=0.36, smooth=False)
    obj.data.materials.append(ctx.mats[mat_trim])
    for poly in obj.data.polygons:
        if poly.normal.z > 0.65:
            poly.material_index = 1
    return obj


def build_portal_arch(ctx: Ctx, parent, arch_mat_override: str | None = None) -> bpy.types.Object:
    """Bệ bậc tròn 3 cấp + Cổng vòm đá rêu tại (-8.5, 4.2, 14.0), mặt trước (-Y) quay về phía camera (+X, -Y)."""
    g = group(ctx, "ESV_portal_grp", parent)
    px, py, pz = PORTAL_POS

    # Bệ tròn 3 cấp dưới chân cổng vòm
    dais_mat = arch_mat_override or "stone_trim"
    for step_i, (r_s, z0_s, z1_s) in enumerate(((4.4, -0.6, -0.2), (3.8, -0.2, 0.2), (3.2, 0.2, 0.55))):
        d = prism(ctx, f"ESV_arch_dais_{step_i}", 32, r_s, pz + z0_s, pz + z1_s, dais_mat, g, bevel=0.02)
        d.location = (px, py, 0.0)

    arch_glb = find_sculpt_path(
        ctx,
        ("a2_moss_arch_gate.glb", "a2_moss_arch_gate_ref.glb", "eldarin_stone_arch.glb", "eldarin_arch.glb", "eldarin_stone_arch_ref.glb", "esv_stone_arch.glb"),
    )
    if arch_glb is not None:
        arch_ob = import_sculpt(ctx, arch_glb, "ESV_stone_arch", decimate=0.35, height=7.2, width=5.2, depth=1.4, override_mat=arch_mat_override, max_faces=65_000)
    else:
        arch_ob = _build_procedural_stone_arch(ctx, "ESV_stone_arch", mat_main=arch_mat_override or "stone_wall", mat_trim=arch_mat_override or "stone_trim")

    arch_ob.rotation_mode = "XYZ"
    arch_ob.location = (px, py, pz + 0.55)
    arch_ob.rotation_euler = (0.0, 0.0, CAM_FACING_RZ)
    arch_ob.parent = g
    return g


# ---------------- 5. Cổ thụ bạc xoắn vân ngọc & 9 Cụm tán lá cầu hoa pha lê (z = 22 -> 50 m) ----------------

def _build_procedural_tree_trunk(ctx: Ctx, name: str, mat_bark: str = "silver_bark", mat_vein: str = "jade_vein") -> bpy.types.Object:
    """Thân + rễ cổ thụ bạc xoắn vân ngọc (không tán), đáy tại z=0 (tương ứng z=22 m thế giới), cao 21 m, rễ trải Ø 16 m."""
    bm = bmesh.new()

    def add_tube(pts: list[Vector], r0: float, r1: float, sides: int = 10):
        rings = []
        n_p = len(pts)
        for i, p in enumerate(pts):
            tang = (pts[min(n_p - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
            up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
            b1 = tang.cross(up).normalized()
            b2 = tang.cross(b1).normalized()
            f = i / max(1, n_p - 1)
            rad = r0 * (1.0 - f) + r1 * f
            ring = []
            for s in range(sides):
                a = 2.0 * math.pi * s / sides
                flute = 1.0 + 0.14 * math.sin(a * 4.0 + f * 8.0)
                off = (b1 * math.cos(a) + b2 * math.sin(a)) * (rad * flute)
                ring.append(bm.verts.new(p + off))
            rings.append(ring)
        for i in range(n_p - 1):
            for s in range(sides):
                sn = (s + 1) % sides
                bm.faces.new([rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]])
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    # Lõi thân chính xoắn + 6 bẹ thân bạc xoắn quanh lõi từ z=0 lên z=16.5 m
    core_pts = [
        Vector((0.35 * math.sin(f * 3.5), -0.25 * math.cos(f * 3.0), f * 16.5))
        for f in np.linspace(0.0, 1.0, 14)
    ]
    add_tube(core_pts, 2.1, 0.95, sides=14)

    for k in range(6):
        ang0 = 2.0 * math.pi * k / 6.0
        strand_pts = []
        for f in np.linspace(0.0, 1.0, 14):
            a = ang0 + f * 2.4
            rr = (1.65 * (1.0 - 0.52 * f))
            strand_pts.append(Vector((rr * math.cos(a), rr * math.sin(a), f * 15.8)))
        add_tube(strand_pts, 0.72, 0.34, sides=8)

    # 12 rễ cổ thụ trải Ø 16 m bám xuống vách đá (z từ +2.5 xuống -6.5 m cục bộ)
    for r_idx in range(12):
        ang = 2.0 * math.pi * r_idx / 12.0 + 0.15 * math.sin(r_idx * 2.1)
        root_pts = []
        for f in np.linspace(0.0, 1.0, 10):
            rr = 1.5 + 6.4 * (f ** 0.85)
            zz = 2.2 * (1.0 - f) - 5.8 * (f ** 1.6) + 0.45 * math.sin(f * math.pi)
            wiggle = 0.45 * math.sin(f * 5.0 + r_idx)
            tx, ty = -math.sin(ang) * wiggle, math.cos(ang) * wiggle
            root_pts.append(Vector((rr * math.cos(ang) + tx, rr * math.sin(ang) + ty, zz)))
        add_tube(root_pts, 0.68, 0.14, sides=8)

    # 9 cành lớn vươn lên đỡ 9 cụm tán cầu (z từ 11.5 lên 21.0 m cục bộ)
    bough_targets = (
        (0.0, 0.0, 21.5),
        (-5.5, -3.5, 19.2),
        (5.2, -3.8, 19.0),
        (-6.8, 2.2, 18.2),
        (6.8, 2.5, 18.4),
        (-3.2, 5.8, 19.8),
        (3.5, 5.5, 19.5),
        (-7.8, -1.8, 15.8),
        (7.8, -1.5, 15.5),
    )
    for bi, (tx, ty, tz) in enumerate(bough_targets):
        b_pts = []
        for f in np.linspace(0.0, 1.0, 9):
            z0 = 11.2 + (tz - 11.2) * f + 0.8 * math.sin(f * math.pi)
            b_pts.append(Vector((tx * (f ** 1.15), ty * (f ** 1.15), z0)))
        add_tube(b_pts, 0.65, 0.24, sides=8)

    obj = _finish(ctx, bm, name, mat_bark, None, uv_scale=0.28, smooth=True)
    obj.data.materials.append(ctx.mats[mat_vein])
    for idx_p, poly in enumerate(obj.data.polygons):
        if -1.0 < poly.center.z < 15.5 and (idx_p % 9 == 0):
            poly.material_index = 1
    return obj


def _build_procedural_canopy_cluster(ctx: Ctx, name: str, mat_leaf: str = "canopy_leaf", mat_flower: str = "crystal_flower") -> bpy.types.Object:
    """Một cụm tán lá cầu Ø ~6.5 m có hoa pha lê ngọc lam đính mặt ngoài (emission <= 0.4)."""
    bm = bmesh.new()
    # Quả cầu tán lá múi hữu cơ
    res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=3.1)
    for v in res["verts"]:
        th = math.atan2(v.co.y, v.co.x)
        ph = math.atan2(v.co.z, math.hypot(v.co.x, v.co.y))
        lobe = 1.0 + 0.14 * math.sin(th * 5.0) * math.cos(ph * 4.0) + 0.08 * mb.fbm3(v.co.x, v.co.y, v.co.z, seed=3.1)
        v.co.x *= lobe
        v.co.y *= lobe
        v.co.z = v.co.z * 0.84 * lobe + 3.0

    leaf_faces_count = len(bm.faces)
    # 6 bông hoa pha lê 6 cánh trên mặt cụm tán (hướng ra ngoài / -Y)
    flower_dirs = (
        Vector((0.0, -1.0, 0.25)).normalized(),
        Vector((-0.65, -0.65, 0.38)).normalized(),
        Vector((0.65, -0.65, 0.38)).normalized(),
        Vector((0.0, -0.45, 0.88)).normalized(),
        Vector((-0.78, 0.15, 0.58)).normalized(),
        Vector((0.78, 0.15, 0.58)).normalized(),
    )
    for fd in flower_dirs:
        center = Vector((fd.x * 3.05, fd.y * 3.05, 3.0 + fd.z * 2.55))
        up = Vector((0, 0, 1)) if abs(fd.z) < 0.9 else Vector((1, 0, 0))
        t1 = fd.cross(up).normalized()
        t2 = fd.cross(t1).normalized()
        for p_idx in range(6):
            a = 2.0 * math.pi * p_idx / 6.0
            p_dir = (t1 * math.cos(a) + t2 * math.sin(a) + fd * 0.45).normalized()
            p_side = fd.cross(p_dir).normalized()
            v_base = bm.verts.new(center)
            v_l = bm.verts.new(center + p_dir * 0.48 + p_side * 0.22)
            v_r = bm.verts.new(center + p_dir * 0.48 - p_side * 0.22)
            v_tip = bm.verts.new(center + p_dir * 0.95 + fd * 0.18)
            v_top = bm.verts.new(center + p_dir * 0.45 + fd * 0.26)
            bm.faces.new([v_base, v_r, v_top])
            bm.faces.new([v_base, v_top, v_l])
            bm.faces.new([v_r, v_tip, v_top])
            bm.faces.new([v_top, v_tip, v_l])

    obj = _finish(ctx, bm, name, mat_leaf, None, uv_scale=0.35, smooth=True)
    obj.data.materials.append(ctx.mats[mat_flower])
    for idx_f, poly in enumerate(obj.data.polygons):
        if idx_f >= leaf_faces_count:
            poly.material_index = 1
            poly.use_smooth = False
    return obj


# 9 cụm tán cầu (Ø tổng thể ~22 m, đỉnh cụm cao nhất đạt z ≈ 50.0 m)
CANOPY_PLACEMENTS = (
    # (dx, dy, z_world, scale) so với tâm gốc cây TREE_POS = (-1.5, 6.2, 22.0)
    (0.0, 0.0, 42.6, 1.24),      # Cụm đỉnh trung tâm: đỉnh = 42.6 + 6.0 * 1.24 ≈ 50.04 m!
    (-5.4, -3.6, 39.2, 1.08),
    (5.2, -3.8, 39.0, 1.06),
    (-7.2, 1.8, 37.8, 1.05),
    (7.0, 2.0, 38.0, 1.05),
    (-3.4, 5.6, 40.2, 1.10),
    (3.6, 5.4, 40.0, 1.08),
    (-8.4, -2.2, 34.4, 0.92),
    (8.4, -1.8, 34.0, 0.90),
)


def _build_canopy_crystal_bloom_garland(
    ctx: Ctx,
    name: str,
    mat_flower: str,
    parent,
    radius: float = 3.05,
    z_mid: float = 3.0,
) -> bpy.types.Object:
    """Vòng 7 cụm hoa pha lê ngọc lam 6 cánh đính nổi mặt ngoài tán cây (emission <= 0.4), luôn hiện rõ cả khi nạp TRELLIS .glb."""
    bm = bmesh.new()
    flower_dirs = (
        Vector((0.0, -1.0, 0.22)).normalized(),
        Vector((-0.62, -0.68, 0.36)).normalized(),
        Vector((0.62, -0.68, 0.36)).normalized(),
        Vector((0.0, -0.48, 0.86)).normalized(),
        Vector((-0.82, -0.10, 0.56)).normalized(),
        Vector((0.82, -0.10, 0.56)).normalized(),
        Vector((0.0, 0.15, 0.98)).normalized(),
    )
    for fd in flower_dirs:
        center = Vector((fd.x * radius, fd.y * radius, z_mid + fd.z * (radius * 0.86)))
        up = Vector((0, 0, 1)) if abs(fd.z) < 0.9 else Vector((1, 0, 0))
        t1 = fd.cross(up).normalized()
        t2 = fd.cross(t1).normalized()
        for p_idx in range(6):
            a = 2.0 * math.pi * p_idx / 6.0
            p_dir = (t1 * math.cos(a) + t2 * math.sin(a) + fd * 0.42).normalized()
            p_side = fd.cross(p_dir).normalized()
            v_base = bm.verts.new(center)
            v_l = bm.verts.new(center + p_dir * 0.54 + p_side * 0.25)
            v_r = bm.verts.new(center + p_dir * 0.54 - p_side * 0.25)
            v_tip = bm.verts.new(center + p_dir * 1.08 + fd * 0.22)
            v_top = bm.verts.new(center + p_dir * 0.50 + fd * 0.30)
            bm.faces.new([v_base, v_r, v_top])
            bm.faces.new([v_base, v_top, v_l])
            bm.faces.new([v_r, v_tip, v_top])
            bm.faces.new([v_top, v_tip, v_l])
    return _finish(ctx, bm, name, mat_flower, parent, uv_scale=0.45, smooth=False)


def build_sacred_tree(
    ctx: Ctx,
    parent,
    bark_mat_override: str | None = None,
    leaf_mat_override: str | None = None,
    canopy_scale_mult: float = 1.0,
    flower_mat: str = "crystal_flower",
) -> bpy.types.Object:
    """Thân + rễ cổ thụ bạc xoắn vân ngọc (z=22..43 m) & 9 cụm tán lá cầu có hoa pha lê ngọc lam (đỉnh z=50 m)."""
    g = group(ctx, "ESV_sacred_tree_grp", parent)
    tx, ty, tz = TREE_POS

    trunk_glb = find_sculpt_path(
        ctx,
        ("a2_ancient_trunk.glb", "a2_ancient_trunk_ref.glb", "eldarin_tree_trunk.glb", "eldarin_trunk.glb", "eldarin_tree_trunk_ref.glb", "esv_tree_trunk.glb"),
    )
    if trunk_glb is not None:
        trunk_ob = import_sculpt(ctx, trunk_glb, "ESV_tree_trunk", decimate=0.35, height=22.5, width=16.0, override_mat=bark_mat_override, max_faces=85_000)
    else:
        trunk_ob = _build_procedural_tree_trunk(ctx, "ESV_tree_trunk", mat_bark=bark_mat_override or "silver_bark")

    trunk_ob.rotation_mode = "XYZ"
    trunk_ob.location = (tx, ty, tz - (0.0 if ctx.is_clockwork else 1.25))
    trunk_ob.rotation_euler = (0.0, 0.0, CAM_FACING_RZ)
    trunk_ob.parent = g

    # 4 dải vân ngọc lam xoắn nổi bên ngoài thân cổ thụ (hiện rõ cả khi nạp mesh TRELLIS .glb)
    for vi in range(4):
        ang0 = 2.0 * math.pi * vi / 4.0
        v_pts = [
            (
                tx + (1.85 * (1.0 - 0.42 * f)) * math.cos(ang0 + f * 2.6),
                ty + (1.85 * (1.0 - 0.42 * f)) * math.sin(ang0 + f * 2.6),
                tz + 0.6 + f * 15.2,
            )
            for f in np.linspace(0.0, 1.0, 11)
        ]
        kit.add_curved_vein_polyline(ctx.scene, f"ESV_jade_vein_{vi}", v_pts, 0.22, 0.11, ctx.mats["jade_vein"], g, sides=6, uv_scale=0.45)

    canopy_glb = find_sculpt_path(
        ctx,
        ("a2_canopy_cluster.glb", "a2_canopy_cluster_ref.glb", "eldarin_canopy_cluster.glb", "eldarin_canopy.glb", "eldarin_canopy_cluster_ref.glb", "esv_canopy_cluster.glb"),
    )
    if canopy_glb is not None:
        canopy_src = import_sculpt(ctx, canopy_glb, "ESV_canopy_cluster_0", decimate=0.18, height=6.0, width=6.2, override_mat=leaf_mat_override, max_faces=22_000)
    else:
        canopy_src = _build_procedural_canopy_cluster(ctx, "ESV_canopy_cluster_0", mat_leaf=leaf_mat_override or "canopy_leaf")

    bloom_src = _build_canopy_crystal_bloom_garland(ctx, "ESV_crystal_bloom_0", flower_mat, g)

    for i, (dx, dy, cz, sc) in enumerate(CANOPY_PLACEMENTS):
        eff_sc = sc * canopy_scale_mult
        ob = canopy_src if i == 0 else canopy_src.copy()
        if i > 0:
            ob.name = f"ESV_canopy_cluster_{i}"
            ctx.scene.collection.objects.link(ob)
        wx, wy = tx + dx, ty + dy
        # Xoay mặt trước (-Y) hướng ra ngoài từ gốc cây (hoặc về camera với cụm đỉnh i==0)
        rz = CAM_FACING_RZ if math.hypot(dx, dy) < 0.2 else (math.atan2(dy, dx) + math.pi / 2)
        ob.rotation_mode = "XYZ"
        ob.location = (wx, wy, cz)
        ob.rotation_euler = (0.0, 0.0, rz)
        ob.scale = (eff_sc, eff_sc, eff_sc)
        ob.parent = g

        bl = bloom_src if i == 0 else bloom_src.copy()
        if i > 0:
            bl.name = f"ESV_crystal_bloom_{i}"
            ctx.scene.collection.objects.link(bl)
        bl.rotation_mode = "XYZ"
        bl.location = (wx, wy, cz)
        bl.rotation_euler = (0.0, 0.0, rz)
        bl.scale = (eff_sc * 1.03, eff_sc * 1.03, eff_sc * 1.03)
        bl.parent = g

    return g
