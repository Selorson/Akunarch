"""
Bộ hàm dựng Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda (A3 `behadona-nilanda`) —
dùng chung cho BẢN THẬT (`monuments/assemble_behadona_nilanda.py`) và BẢN CƠ KHÍ (`clockwork/behadona_nilanda_mechanism_parts.py`).

Nguồn: `docs/p_all/wave1_design.md` (mục A3, 0,04 m/px, sa bàn 36×36×30 m).
Ground truth 1:1:
  - `concepts/great_houses_locked_3d/concept_house_a3_behadona_nilanda_real_hero.jpg`
  - `concepts/great_houses_locked_3d/concept_house_a3_behadona_nilanda_clockwork_hero.jpg`

Chống spoil & Ruling (L1–L10):
  - Không Gorm, không người trên thuyền.
  - Đèn lồng kính bản cơ khí emission ≤ 0,5.
  - Lấy bố cục concept thật, bổ sung hàng 40 trụ lục giác thép tán đinh viền ngoài từ concept cơ khí.
  - Kiểm `parts/` nếu đã có mesh TRELLIS `.glb` thì nạp với `rotation_mode = 'XYZ'` TRƯỚC khi xoay, mặt trước hướng −Y;
    chưa có thì dùng hình học sạch AAA để test CPU chạy xanh.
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

KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
MONUMENTS_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path(r"E:\Akunarch\bin\scripts\monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import _monument_builders as mb  # noqa: E402

PROJECT_DIR = Path(r"E:\Akunarch\projects\behadona-nilanda")
REAL_PARTS_DIR = PROJECT_DIR / "parts"
CW_PARTS_DIR = PROJECT_DIR / "clockwork" / "parts"

# ---------------- Mốc kích thước chuẩn (m, Blender Z-up) ----------------
DIORAMA_HALF = 18.0               # Sa bàn 36 × 36 m
Z_BASE_BOT = -1.6                 # Đáy sa bàn
Z_WATER = 0.25                    # Mặt nước sông Behadona
PAGODA_X, PAGODA_Y = 2.5, 6.8     # Tâm chùa gỗ ở góc sau-phải (nhìn từ camera +X, −Y)
PLINTH_T1_HALF = 6.2              # Bệ đá cấp 1: 12,4 × 12,4 m (z: 0 → 3)
PLINTH_T2_HALF = 5.5              # Bệ đá cấp 2: 11,0 × 11,0 m (z: 3 → 6)
Z_PLINTH_T1 = 3.0
Z_PLINTH_T2 = 6.0

# Thân chùa 3 tầng + 4 lớp mái ngói lưu ly xanh + chóp hồ lô (z đỉnh = 30,0 m)
Z_GROUND_TOP = 10.2               # Trệt 10 × 10 m, cao 4,2 m
Z_FLOOR1_BOT, Z_FLOOR1_TOP = 11.6, 16.6   # Lầu 1: 8 × 8 m
Z_FLOOR2_BOT, Z_FLOOR2_TOP = 17.0, 22.0   # Lầu 2: 6 × 6 m
Z_ROOF_APEX = 26.0                # Đỉnh mái tầng 4
Z_SPIRE_APEX = 30.0               # Đỉnh chóp hồ lô

# Cầu vòm đá, đình bến đò, 2 bến gỗ, thuyền rồng
BRIDGE_X = -6.8
BRIDGE_Y0, BRIDGE_Y1 = -7.2, 0.4  # Nhịp vòm chính 6,0 m (tổng dài 7,6 m qua sông)
PAVILION_POS = (-1.8, -10.2, 0.65)
DOCK_LEFT_POS = (0.8, -8.5, 0.55)
DOCK_RIGHT_POS = (9.2, -1.8, 0.55)
BOAT_REAL_POS = (-0.6, -4.2, Z_WATER)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    is_clockwork: bool = False


# ---------------- Vật liệu PBR (100% có baseColorTexture + ORM + Normal) ----------------

def _build_textured_emissive_mat(
    mat_name: str,
    tex_folder: str,
    base_rgb: tuple[float, float, float],
    emit_rgb: tuple[float, float, float],
    emit_strength: float = 0.38,
    rough_scale: float = 0.45,
    metallic: float = 0.1,
) -> bpy.types.Material:
    """Vật liệu PBR có texture đầy đủ kèm emissiveTexture giới hạn ≤ 0.5 (đúng Luật L2 & Golden Rule #6)."""
    emit_strength = min(float(emit_strength), 0.48)
    tdir = kit.POLY_DIR / "textures" / tex_folder
    res = 512
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    ao_p = tdir / "AO_2k.jpg"
    ao = kit.load_img_np(ao_p, res, is_data=True)[:, :, :1] if ao_p.exists() else np.ones_like(diff[:, :, :1])
    rough = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    luma = np.mean(diff, axis=2, keepdims=True)
    patina = np.clip(1.0 + (luma / max(1e-4, float(np.mean(luma))) - 1.0) * 0.35, 0.72, 1.28)
    col = np.clip(np.array(base_rgb, dtype=np.float32).reshape((1, 1, 3)) * patina * (0.6 + 0.4 * ao), 0.0, 1.0)
    emit_arr = np.clip(np.array(emit_rgb, dtype=np.float32).reshape((1, 1, 3)) * patina, 0.0, 1.0)
    r_val = np.clip(rough * rough_scale + 0.08, 0.08, 0.95)
    orm = np.concatenate([np.clip(ao, 0.0, 1.0), r_val, np.full_like(r_val, metallic)], axis=2)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    emit_img = kit.save_np_img(emit_arr, kit.BAKED_DIR / f"{mat_name}_emit.jpg", is_data=False)
    return kit.make_principled_gltf_material(
        mat_name, col_img, orm_img, nor_img, normal_strength=0.85, emit_img=emit_img, emit_strength=emit_strength
    )


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "stone_moss": ph("BN_stone_moss", "mossy_stone_wall", tint_rgb=(0.76, 0.84, 0.72), contrast=1.25, ao_strength=0.6),
        "stone_trim": ph("BN_stone_trim", "japanese_stone_wall", tint_rgb=(0.82, 0.84, 0.78), contrast=1.2, ao_strength=0.55),
        "cliff_rock": ph("BN_cliff_rock", "mossy_rock", tint_rgb=(0.72, 0.80, 0.68), contrast=1.3, ao_strength=0.65),
        "cobble_path": ph("BN_cobble_path", "mossy_cobblestone", tint_rgb=(0.84, 0.82, 0.76), contrast=1.2),
        "hex_steel": ph("BN_hex_steel", "metal_plate_02", base_override_linear=(0.15, 0.16, 0.17), metallic=0.88,
                        rough_scale=0.72, rough_bias=0.05, contrast=1.35),
        "wood_dark": ph("BN_wood_dark", "brown_planks_03", tint_rgb=(0.56, 0.38, 0.25), contrast=1.15),
        "wood_carved": ph("BN_wood_carved", "fine_grained_wood", tint_rgb=(0.70, 0.46, 0.30), contrast=1.2),
        "tile_jade": ph("BN_tile_jade", "ceramic_roof_01", base_override_linear=(0.07, 0.28, 0.24), metallic=0.08,
                        rough_scale=0.52, rough_bias=0.04, contrast=1.35),
        "brass": ph("BN_brass", "metal_plate_02", base_override_linear=(0.78, 0.54, 0.18), metallic=0.95,
                    rough_scale=0.52, rough_bias=0.04, contrast=1.25),
        "bronze": ph("BN_bronze", "rusty_metal_03", base_override_linear=(0.42, 0.28, 0.12), metallic=0.92,
                     rough_scale=0.65, contrast=1.3),
        "bark": ph("BN_bark", "bark_brown_02", tint_rgb=(0.52, 0.36, 0.26), contrast=1.25),
        "maple_red": ph("BN_maple_red", "coral_ground_02", base_override_linear=(0.52, 0.055, 0.028),
                        rough_scale=0.85, contrast=1.5),
        "maple_orange": ph("BN_maple_orange", "coral_ground_02", base_override_linear=(0.68, 0.16, 0.035),
                           rough_scale=0.85, contrast=1.45),
        "water": kit.build_rippled_water_material(
            "BN_water_jade",
            deep_rgb=(0.03, 0.26, 0.28),
            shallow_rgb=(0.10, 0.54, 0.50),
            caustic_rgb=(0.18, 0.76, 0.70),
            roughness=0.22,
            emit_strength=0.18,
        ),
        "mist": ph("BN_mist", "painted_plaster_wall", base_override_linear=(0.74, 0.84, 0.86), rough_scale=0.9, contrast=0.7),
        "lantern_warm": _build_textured_emissive_mat(
            "BN_lantern_warm",
            "painted_plaster_wall",
            base_rgb=(0.92, 0.68, 0.32),
            emit_rgb=(0.95, 0.66, 0.26),
            emit_strength=0.38,
            rough_scale=0.45,
            metallic=0.05,
        ),
        "lantern_cyan": _build_textured_emissive_mat(
            "BN_lantern_cyan",
            "metal_plate_02",
            base_rgb=(0.18, 0.78, 0.74),
            emit_rgb=(0.22, 0.86, 0.80),
            emit_strength=0.42,
            rough_scale=0.32,
            metallic=0.15,
        ),
    }


# ---------------- Tiện ích hình học cơ bản (mẫu EP) ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
    e.rotation_mode = "XYZ"
    if parent is not None:
        e.parent = parent
    return e


def _finish(ctx: Ctx, bm, name, mat, parent, uv_scale=0.34, smooth=False, location=(0, 0, 0), rotation=(0, 0, 0)):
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
          r_in: float = 0.0, r_top: float | None = None, rot: float = 0.0, bevel: float = 0.02, uv: float = 0.32):
    obj = kit.add_prism_ring(
        ctx.scene, name, r_out, r_in, z0, z1, sides=sides, bevel=bevel, rot_offset=rot,
        r_outer_top=r_top, r_inner_top=None if r_top is None else (r_in if r_in > 0 else 0.0),
    )
    obj.rotation_mode = "XYZ"
    kit.apply_box_uv_and_mat(obj, ctx.mats[mat], uv_scale=uv)
    if parent is not None:
        obj.parent = parent
    return obj


def lathe(ctx: Ctx, name: str, profile: list[tuple[float, float]], mat: str, parent,
          segments: int = 28, location=(0, 0, 0), rotation=(0, 0, 0), uv: float = 0.6, smooth: bool = True):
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


def band_ring(ctx: Ctx, name: str, radius: float, width: float, thick: float, mat: str, parent,
              segments: int = 48, location=(0, 0, 0), rotation=(0, 0, 0)):
    bm = bmesh.new()
    loops = []
    for rr, zz in (
        (radius - width / 2, -thick / 2),
        (radius + width / 2, -thick / 2),
        (radius + width / 2, thick / 2),
        (radius - width / 2, thick / 2),
    ):
        loops.append([
            bm.verts.new((rr * math.cos(2 * math.pi * k / segments), rr * math.sin(2 * math.pi * k / segments), zz))
            for k in range(segments)
        ])
    for i in range(4):
        a, b = loops[i], loops[(i + 1) % 4]
        for k in range(segments):
            kn = (k + 1) % segments
            bm.faces.new([a[k], a[kn], b[kn], b[k]])
    return _finish(ctx, bm, name, mat, parent, uv_scale=1.0, smooth=True, location=location, rotation=rotation)


# ---------------- Nhập mesh TRELLIS.2 (.glb) & Khoét tường (L8) ----------------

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
    if not islands:
        bm.free()
        return
    big = max(d for d, _ in islands)
    dead = [f for d, isl in islands if d < frac * big for f in isl]
    if dead:
        bmesh.ops.delete(bm, geom=dead, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(me)
    bm.free()


def silhouette_opening(me, margin: float, bins: int = 48) -> list[tuple[float, float]]:
    """Dáng nhìn thẳng của mesh (đáy tại z=0, đối xứng quanh x=0) để khoét tường không hở khe."""
    top = max((v.co.z for v in me.vertices), default=1.0)
    hw = [0.0] * bins
    for v in me.vertices:
        i = min(max(int(v.co.z / max(top, 1e-4) * bins), 0), bins - 1)
        hw[i] = max(hw[i], abs(v.co.x))
    hw = [min(hw[max(i - 1, 0): i + 2]) for i in range(bins)]
    pts = [(w - margin, (i + 0.5) / bins * top) for i, w in enumerate(hw) if w - margin > 0.02]
    if not pts:
        pts = [(0.2, 0.1 * top), (0.2, 0.9 * top)]
    return [(-w, z) for w, z in pts] + [(w, z) for w, z in reversed(pts)] + [(-pts[0][0], pts[0][1])]


def find_sculpt_path(candidates: list[str], is_clockwork: bool = False) -> Path | None:
    """Tìm file .glb TRELLIS trong `parts/` hoặc `clockwork/parts/` theo tên chính xác hoặc từ khoá."""
    dirs = [CW_PARTS_DIR, REAL_PARTS_DIR] if is_clockwork else [REAL_PARTS_DIR, CW_PARTS_DIR]
    for d in dirs:
        if not d.is_dir():
            continue
        for c in candidates:
            exact = d / (c if c.endswith(".glb") else f"{c}.glb")
            if exact.is_file():
                return exact
        for glb in sorted(d.glob("*.glb")):
            stem = glb.stem.lower()
            if any(c.lower().replace(".glb", "") in stem for c in candidates):
                return glb
    return None


def import_sculpt(
    ctx: Ctx,
    path: Path,
    name: str,
    decimate: float = 0.35,
    height: float | None = None,
    width: float | None = None,
    depth: float | None = None,
    min_island: float = 0.05,
    fallback_mat: str = "stone_trim",
) -> bpy.types.Object:
    """Nhập mesh .glb TRELLIS.2, đặt rotation_mode = 'XYZ' TRƯỚC khi xoay (L8), chuẩn hoá đáy-giữa về gốc, mặt trước −Y."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new_objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new_objs if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"{path.name}: không có mesh nào trong glb.")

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
    # Luật L8: BẮT BUỘC đặt rotation_mode = 'XYZ' trước khi gán rotation_euler
    ob.rotation_mode = "XYZ"

    for o in new_objs:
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
    sx = max(mx.x - mn.x, 1e-4)
    sy = max(mx.y - mn.y, 1e-4)
    sz = max(mx.z - mn.z, 1e-4)

    if height and width:
        kx, kz = width / sx, height / sz
        ky = (depth / sy) if depth else kx
    elif height:
        kx = kz = height / sz
        ky = (depth / sy) if depth else kx
    elif width:
        kx = kz = width / sx
        ky = (depth / sy) if depth else kx
    else:
        kx = ky = kz = 1.0

    ob.data.transform(
        Matrix.Diagonal((kx, ky, kz, 1.0))
        @ Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))
    )
    if 0.0 < decimate < 0.999 and len(ob.data.polygons) > 800:
        mod = ob.modifiers.new("decimate", "DECIMATE")
        mod.ratio = decimate
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.clear()
        old, ob.data = ob.data, me
        bpy.data.meshes.remove(old)

    # Bảo đảm mọi material trên mesh TRELLIS đều có baseColorTexture hợp lệ
    has_valid_tex = False
    for m in ob.data.materials:
        if m and m.use_nodes:
            for nd in m.node_tree.nodes:
                if nd.type == "TEX_IMAGE" and nd.image is not None:
                    has_valid_tex = True
    if not ob.data.materials or not has_valid_tex or ctx.is_clockwork:
        kit.apply_box_uv_and_mat(ob, ctx.mats[fallback_mat], uv_scale=0.5)

    ob.name = ob.data.name = name
    ob.rotation_mode = "XYZ"
    return ob


def place_sculpt_instances(
    ctx: Ctx,
    src: bpy.types.Object,
    name_prefix: str,
    placements: list[tuple[tuple[float, float, float], float, tuple[float, float, float]]],
    parent: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Đặt các bản instance từ mesh gốc `src` (đã có rotation_mode = 'XYZ', mặt trước −Y)."""
    out = []
    for i, (loc, rz, sc) in enumerate(placements):
        ob = src if i == 0 else src.copy()
        ob.name = f"{name_prefix}_{i}" if len(placements) > 1 else name_prefix
        if i > 0:
            ctx.scene.collection.objects.link(ob)
        ob.rotation_mode = "XYZ"
        ob.location = loc
        ob.rotation_euler = (0.0, 0.0, float(rz))
        ob.scale = sc if isinstance(sc, tuple) else (sc, sc, sc)
        ob.parent = parent
        out.append(ob)
    return out


# ---------------- 4 Mẫu Hình Học Sạch AAA (Fallback khi chưa có TRELLIS .glb & để xuất ảnh ref) ----------------

def build_pagoda_roof_template(ctx: Ctx, name: str = "BN_roof_tier_src", span: float = 12.6, height: float = 2.8) -> bpy.types.Object:
    """Một tầng mái chùa ngói lưu ly xanh 4 đao cong (tâm đáy tại gốc, mặt trước hướng −Y)."""
    bm = bmesh.new()
    n_grid = 16
    half = span * 0.5
    top_half = span * 0.20

    # Tạo mặt mái cong võng Á Đông + 4 góc đao cong vút lên
    verts_top = []
    verts_bot = []
    thick = 0.22
    for iy in range(n_grid + 1):
        v = (iy / n_grid) * 2.0 - 1.0
        row_t, row_b = [], []
        for ix in range(n_grid + 1):
            u = (ix / n_grid) * 2.0 - 1.0
            r_cheb = max(abs(u), abs(v))
            r_eucl = math.hypot(u, v)
            # Độ dốc mái từ đỉnh (r_cheb <= top_half/half) xuống diềm mái (r_cheb = 1)
            t_slope = max(0.0, (r_cheb - 0.22) / 0.78)
            z_base = height * ((1.0 - t_slope) ** 1.55)
            # Độ vểnh đầu đao ở 4 góc (khi cả |u| và |v| đều lớn)
            corner_f = max(0.0, (abs(u) * abs(v) - 0.36) / 0.64) ** 1.4
            flare_xy = 1.0 + 0.14 * corner_f
            z_upturn = height * 0.46 * corner_f
            # Sóng ngói ống dọc theo mái
            tile_rib = 0.035 * math.cos(u * math.pi * 14.0) * math.cos(v * math.pi * 14.0) * (1.0 - 0.4 * corner_f)
            px = u * half * flare_xy
            py = v * half * flare_xy
            pz = z_base + z_upturn + tile_rib
            row_t.append(bm.verts.new((px, py, pz)))
            row_b.append(bm.verts.new((px * 0.985, py * 0.985, pz - thick)))
        verts_top.append(row_t)
        verts_bot.append(row_b)

    for iy in range(n_grid):
        for ix in range(n_grid):
            bm.faces.new([verts_top[iy][ix], verts_top[iy][ix + 1], verts_top[iy + 1][ix + 1], verts_top[iy + 1][ix]])
            bm.faces.new([verts_bot[iy][ix], verts_bot[iy + 1][ix], verts_bot[iy + 1][ix + 1], verts_bot[iy][ix + 1]])

    # Viền diềm mái 4 cạnh
    for i in range(n_grid):
        bm.faces.new([verts_top[0][i], verts_bot[0][i], verts_bot[0][i + 1], verts_top[0][i + 1]])
        bm.faces.new([verts_top[n_grid][i + 1], verts_bot[n_grid][i + 1], verts_bot[n_grid][i], verts_top[n_grid][i]])
        bm.faces.new([verts_top[i + 1][0], verts_bot[i + 1][0], verts_bot[i][0], verts_top[i][0]])
        bm.faces.new([verts_top[i][n_grid], verts_bot[i][n_grid], verts_bot[i + 1][n_grid], verts_top[i + 1][n_grid]])

    # 4 sống mái đao nổi (hip ridges) từ 4 góc vào cổ mái
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            pts = []
            for k in range(9):
                tk = 0.20 + 0.80 * (k / 8.0)
                cf = max(0.0, (tk * tk - 0.36) / 0.64) ** 1.4
                fl = 1.0 + 0.15 * cf
                ts = max(0.0, (tk - 0.22) / 0.78)
                zz = height * ((1.0 - ts) ** 1.55) + height * 0.48 * cf + 0.08
                pts.append(Vector((sx * tk * half * fl, sy * tk * half * fl, zz)))
            for k in range(len(pts) - 1):
                p0, p1 = pts[k], pts[k + 1]
                w_r = 0.14 * (1.0 - 0.25 * (k / 8.0))
                h_r = 0.16
                perp = Vector((-sy, sx, 0)).normalized() * w_r
                up = Vector((0, 0, h_r))
                q0 = [bm.verts.new(p0 - perp), bm.verts.new(p0 + perp), bm.verts.new(p0 + perp + up), bm.verts.new(p0 - perp + up)]
                q1 = [bm.verts.new(p1 - perp), bm.verts.new(p1 + perp), bm.verts.new(p1 + perp + up), bm.verts.new(p1 - perp + up)]
                for s in range(4):
                    sn = (s + 1) % 4
                    bm.faces.new([q0[s], q0[sn], q1[sn], q1[s]])

    obj = _finish(ctx, bm, name, "tile_jade", None, uv_scale=0.36, smooth=True)
    obj.rotation_mode = "XYZ"
    return obj


def build_maple_tree_template(ctx: Ctx, name: str = "BN_maple_tree_src", height: float = 6.2, mat_leaf: str = "maple_red") -> bpy.types.Object:
    """Cây phong cổ thụ tán tròn nhiều tầng (tâm gốc tại (0,0,0), mặt trước hướng −Y)."""
    bm = bmesh.new()

    def add_tube(pts: list[Vector], r0: float, r1: float, sides: int = 7):
        rings = []
        n = len(pts)
        for i, p in enumerate(pts):
            tang = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            up = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
            b1 = tang.cross(up).normalized()
            b2 = tang.cross(b1).normalized()
            rad = r0 + (r1 - r0) * (i / max(1, n - 1))
            ring = [bm.verts.new(p + (b1 * math.cos(2 * math.pi * s / sides) + b2 * math.sin(2 * math.pi * s / sides)) * rad)
                    for s in range(sides)]
            rings.append(ring)
        for i in range(n - 1):
            for s in range(sides):
                sn = (s + 1) % sides
                bm.faces.new([rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]])
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    # Thân chính + rễ + 5 nhánh lớn
    trunk_pts = [
        Vector((0.0, 0.0, 0.0)),
        Vector((0.06, -0.05, height * 0.16)),
        Vector((-0.08, 0.04, height * 0.34)),
        Vector((0.04, -0.03, height * 0.52)),
        Vector((0.0, 0.0, height * 0.68)),
    ]
    add_tube(trunk_pts, height * 0.075, height * 0.038, sides=8)

    branch_specs = [
        ([Vector((0.0, 0.0, height * 0.36)), Vector((-height * 0.18, -height * 0.10, height * 0.50)), Vector((-height * 0.30, -height * 0.14, height * 0.62))], 0.038, 0.018),
        ([Vector((0.0, 0.0, height * 0.38)), Vector((height * 0.19, -height * 0.08, height * 0.52)), Vector((height * 0.31, -height * 0.12, height * 0.64))], 0.038, 0.018),
        ([Vector((0.0, 0.0, height * 0.42)), Vector((-height * 0.14, height * 0.16, height * 0.58)), Vector((-height * 0.24, height * 0.24, height * 0.70))], 0.034, 0.016),
        ([Vector((0.0, 0.0, height * 0.44)), Vector((height * 0.15, height * 0.15, height * 0.60)), Vector((height * 0.25, height * 0.22, height * 0.72))], 0.034, 0.016),
        ([Vector((0.0, 0.0, height * 0.50)), Vector((0.0, -height * 0.12, height * 0.66)), Vector((0.0, -height * 0.18, height * 0.78))], 0.032, 0.015),
    ]
    for bpts, br0, br1 in branch_specs:
        add_tube(bpts, height * br0, height * br1, sides=6)

    n_bark_faces = len(bm.faces)

    # 9 cụm tán lá phong tròn xếp tầng tự nhiên
    canopy_blobs = [
        ((0.0, 0.0, height * 0.84), (height * 0.34, height * 0.32, height * 0.20), 1.1),
        ((-height * 0.26, -height * 0.12, height * 0.66), (height * 0.26, height * 0.24, height * 0.16), 2.3),
        ((height * 0.27, -height * 0.10, height * 0.68), (height * 0.26, height * 0.24, height * 0.16), 3.7),
        ((-height * 0.20, height * 0.18, height * 0.72), (height * 0.25, height * 0.24, height * 0.16), 4.9),
        ((height * 0.21, height * 0.18, height * 0.74), (height * 0.25, height * 0.24, height * 0.16), 6.1),
        ((0.0, -height * 0.20, height * 0.62), (height * 0.24, height * 0.22, height * 0.15), 7.4),
        ((-height * 0.14, -height * 0.04, height * 0.78), (height * 0.24, height * 0.22, height * 0.16), 8.8),
        ((height * 0.14, 0.04, height * 0.79), (height * 0.24, height * 0.22, height * 0.16), 10.2),
        ((0.0, height * 0.14, height * 0.80), (height * 0.24, height * 0.22, height * 0.15), 11.5),
    ]
    for center, radii, seed in canopy_blobs:
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        cx, cy, cz = center
        rx, ry, rz = radii
        for v in res["verts"]:
            p = v.co
            flutter = 1.0 + 0.16 * mb.fbm3(p.x * 3.2, p.y * 3.2, p.z * 3.2, seed=seed)
            v.co = Vector((cx + p.x * rx * flutter, cy + p.y * ry * flutter, cz + p.z * rz * flutter))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(obj)
    kit.apply_box_uv_and_mat(obj, ctx.mats["bark"], uv_scale=0.55)
    obj.data.materials.append(ctx.mats[mat_leaf])
    for idx, poly in enumerate(obj.data.polygons):
        poly.use_smooth = True
        poly.material_index = 0 if idx < n_bark_faces else 1
    return obj


def build_dragon_boat_template(ctx: Ctx, name: str = "BN_dragon_boat", length: float = 7.5, width: float = 1.8) -> bpy.types.Object:
    """Thuyền mui gỗ đầu rồng có đèn lồng (dài 7,5 m theo X, rộng 1,8 m theo Y, mặt bên nhìn thẳng hướng −Y, không người)."""
    bm = bmesh.new()
    hl = length * 0.5
    hw = width * 0.5

    # 1. Thân thuyền cong (lườn + be mạn + mũi & lái vểnh cao)
    n_x, n_s = 24, 10
    hull_rings = []
    for ix in range(n_x + 1):
        u = (ix / n_x) * 2.0 - 1.0   # -1 (lái) -> +1 (mũi)
        x = u * hl
        w_prof = max(0.06, math.sin(math.acos(max(-0.99, min(0.99, u)))) ** 0.78)
        z_sheer = 0.58 * (abs(u) ** 2.2)
        z_keel = 0.28 * (abs(u) ** 2.6)
        ring = []
        for iseg in range(n_s + 1):
            ang = -math.pi * 0.5 + math.pi * (iseg / n_s)   # từ mạn −Y qua đáy sang mạn +Y
            sy = math.sin(ang) * hw * w_prof
            cz = z_keel + (0.48 + z_sheer - z_keel) * (abs(math.sin(ang)) ** 1.25)
            ring.append(bm.verts.new((x, sy, cz)))
        hull_rings.append(ring)

    for ix in range(n_x):
        for iseg in range(n_s):
            bm.faces.new([hull_rings[ix][iseg], hull_rings[ix + 1][iseg], hull_rings[ix + 1][iseg + 1], hull_rings[ix][iseg + 1]])
        # Mặt sàn gỗ trong lòng thuyền
        bm.faces.new([hull_rings[ix][0], hull_rings[ix][n_s], hull_rings[ix + 1][n_s], hull_rings[ix + 1][0]])

    # 2. Đầu rồng chạm gỗ ở mũi (+X) vươn lên giữ đèn lồng + đuôi phượng ở lái (-X)
    prow_pts = [
        (hl * 0.78, 0.0, 0.62, 0.22),
        (hl * 0.90, 0.0, 0.98, 0.19),
        (hl * 0.98, 0.0, 1.45, 0.16),
        (hl * 1.03, 0.0, 1.82, 0.20),   # Đầu rồng
        (hl * 1.10, 0.0, 1.72, 0.12),   # Hàm rồng ngậm móc đèn
    ]
    p_rings = []
    for px, py, pz, pr in prow_pts:
        p_rings.append([
            bm.verts.new((px + pr * 0.3 * math.cos(2 * math.pi * k / 8), py + pr * math.sin(2 * math.pi * k / 8), pz + pr * 0.7 * math.cos(2 * math.pi * k / 8)))
            for k in range(8)
        ])
    for a, b in zip(p_rings, p_rings[1:]):
        for k in range(8):
            kn = (k + 1) % 8
            bm.faces.new([a[k], b[k], b[kn], a[kn]])

    stern_pts = [
        (-hl * 0.80, 0.0, 0.60, 0.20),
        (-hl * 0.94, 0.0, 1.05, 0.15),
        (-hl * 1.04, 0.0, 1.48, 0.09),
    ]
    s_rings = []
    for px, py, pz, pr in stern_pts:
        s_rings.append([
            bm.verts.new((px, py + pr * math.sin(2 * math.pi * k / 8), pz + pr * math.cos(2 * math.pi * k / 8)))
            for k in range(8)
        ])
    for a, b in zip(s_rings, s_rings[1:]):
        for k in range(8):
            kn = (k + 1) % 8
            bm.faces.new([a[k], b[k], b[kn], a[kn]])

    # 2 mái chèo gác dọc hai bên mạn thuyền
    for sy in (-1.0, 1.0):
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res["verts"]:
            v.co = Vector((-0.8 + v.co.x * 2.4, sy * (hw * 0.92 + v.co.y * 0.06), 0.56 + v.co.z * 0.05))

    n_hull_faces = len(bm.faces)

    # 3. Mui thuyền vòm cong ở giữa (x từ -1.35 đến +1.15)
    canopy_nx, canopy_na = 10, 12
    c_rings = []
    for ix in range(canopy_nx + 1):
        cx = -1.35 + 2.50 * (ix / canopy_nx)
        ring = []
        for ia in range(canopy_na + 1):
            ang = math.pi * (ia / canopy_na)
            cy = math.cos(ang) * (hw * 0.84)
            cz = 0.52 + math.sin(ang) * 1.05
            ring.append(bm.verts.new((cx, cy, cz)))
        c_rings.append(ring)
    for ix in range(canopy_nx):
        for ia in range(canopy_na):
            bm.faces.new([c_rings[ix][ia], c_rings[ix + 1][ia], c_rings[ix + 1][ia + 1], c_rings[ix][ia + 1]])

    n_canopy_faces = len(bm.faces)

    # 4. Đèn lồng treo ở mũi rồng (và 1 đèn ấm trong mui thuyền)
    lantern_centers = [(hl * 1.08, 0.0, 1.22, 0.24, 0.38)]
    if ctx.is_clockwork:
        # Bản cơ khí có lồng đèn kính xanh ngọc lớn ở mũi trước mui
        lantern_centers.append((1.55, 0.0, 1.15, 0.48, 0.85))
    else:
        lantern_centers.append((0.95, 0.0, 0.82, 0.22, 0.35))

    for lx, ly, lz, lr, lh in lantern_centers:
        res = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0)
        for v in res["verts"]:
            v.co = Vector((lx + v.co.x * lr, ly + v.co.y * lr, lz + v.co.z * (lh * 0.5)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(obj)
    hull_mat = ctx.mats["brass"] if ctx.is_clockwork else ctx.mats["wood_dark"]
    canopy_mat = ctx.mats["bronze"] if ctx.is_clockwork else ctx.mats["wood_carved"]
    lant_mat = ctx.mats["lantern_cyan"] if ctx.is_clockwork else ctx.mats["lantern_warm"]
    kit.apply_box_uv_and_mat(obj, hull_mat, uv_scale=0.5)
    obj.data.materials.append(canopy_mat)
    obj.data.materials.append(lant_mat)
    for idx, poly in enumerate(obj.data.polygons):
        poly.use_smooth = True
        if idx < n_hull_faces:
            poly.material_index = 0
        elif idx < n_canopy_faces:
            poly.material_index = 1
        else:
            poly.material_index = 2
    return obj


def build_stone_lantern_template(ctx: Ctx, name: str = "BN_stone_lantern_src", height: float = 2.2) -> bpy.types.Object:
    """Đèn đá cổ 4 tầng (tâm đáy tại gốc, cao 2,2 m, mặt trước hướng −Y)."""
    s = height / 2.2
    profile = [
        (0.0, 0.0),
        (0.46 * s, 0.0),
        (0.42 * s, 0.22 * s),
        (0.32 * s, 0.38 * s),   # Tầng 1: Đế lục giác chạm sen
        (0.18 * s, 0.45 * s),
        (0.15 * s, 1.15 * s),   # Tầng 2: Trụ đèn
        (0.34 * s, 1.24 * s),   # Bệ đỡ lồng đèn
        (0.28 * s, 1.30 * s),
        (0.28 * s, 1.65 * s),   # Tầng 3: Lồng đèn
        (0.52 * s, 1.72 * s),   # Tầng 4: Mái đá 6 đao cong
        (0.38 * s, 1.88 * s),
        (0.16 * s, 1.98 * s),
        (0.19 * s, 2.06 * s),   # Chóp bảo châu
        (0.0, 2.20 * s),
    ]
    obj = lathe(ctx, name, profile, "stone_trim", None, segments=6, uv=0.65, smooth=False)
    obj.rotation_mode = "XYZ"
    return obj


# ---------------- Các cụm kiến trúc & cảnh quan chính ----------------

def build_diorama_base_and_hex_pillars(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """Nền sa bàn 36×36 m, địa hình hai bờ sông + hàng 40 trụ lục giác thép tán đinh bao quanh viền ngoài."""
    g = group(ctx, "BN_base_grp", parent)

    # Đế đáy sa bàn dưới mặt nước
    box(ctx, "BN_SubBase", (0.0, 0.0, (Z_BASE_BOT + 0.05) * 0.5), (35.2, 35.2, 0.05 - Z_BASE_BOT), "hex_steel", g, bevel=0.04)

    # Bờ Bắc / Sau-Phải (đỡ bệ chùa, đồi phong sau-trái và bờ phải)
    box(ctx, "BN_Bank_NorthEast", (2.2, 7.6, 0.9), (26.0, 16.5, 1.8), "stone_moss", g, bevel=0.08)
    box(ctx, "BN_Bank_NorthWestHill", (-10.2, 9.2, 1.9), (12.5, 13.0, 3.8), "cliff_rock", g, bevel=0.12)
    box(ctx, "BN_Bank_EastTerrace", (12.0, 4.8, 1.3), (8.5, 16.0, 2.6), "cliff_rock", g, bevel=0.10)

    # Bờ Nam / Trước-Trái (đỡ đường đá lát cong, đình bến đò và rừng phong tiền cảnh)
    box(ctx, "BN_Bank_SouthWest", (-5.5, -12.4, 0.85), (21.0, 8.8, 1.7), "stone_moss", g, bevel=0.08)
    box(ctx, "BN_Bank_SouthWestHill", (-12.0, -11.5, 1.45), (9.5, 9.2, 2.9), "cliff_rock", g, bevel=0.10)
    box(ctx, "BN_Bank_SouthPoint", (2.2, -13.2, 0.75), (9.0, 6.8, 1.5), "cliff_rock", g, bevel=0.08)

    # Các mỏm đá rêu tự nhiên dọc hai bờ sông (bản cơ khí đổi sang đá đa diện kim loại qua bộ vật liệu)
    rock_specs = [
        ((-13.5, 5.2, 0.0), (4.2, 3.8, 4.2), 1.1),
        ((-9.2, 4.0, 0.0), (3.6, 3.2, 3.4), 2.2),
        ((-4.2, 2.2, 0.0), (3.2, 2.8, 2.8), 3.3),
        ((9.5, 1.8, 0.0), (3.8, 3.4, 3.2), 4.4),
        ((13.2, -0.8, 0.0), (4.4, 3.8, 3.8), 5.5),
        ((-13.8, -6.8, 0.0), (3.8, 3.4, 3.0), 6.6),
        ((-9.8, -8.2, 0.0), (3.2, 2.8, 2.5), 7.7),
        ((4.8, -10.8, 0.0), (3.6, 3.2, 2.6), 8.8),
        ((12.8, 10.5, 0.0), (4.5, 4.2, 4.4), 9.9),
        ((-12.5, 12.2, 0.0), (4.8, 4.4, 4.8), 10.5),
    ]
    for i, (pos, sz, sd) in enumerate(rock_specs):
        r_ob = mb.add_craggy_megalith(
            ctx.scene, f"BN_cliff_rock_{i}", pos, sz, ctx.mats["cliff_rock"], g,
            taper_top=0.78, crag_amp=0.06, seed=sd,
        )
        r_ob.location = pos
        r_ob.rotation_mode = "XYZ"
        r_ob.rotation_euler = (0.0, 0.0, sd * 0.7)

    # Hàng đúng 40 trụ lục giác thép tán đinh bao quanh viền ngoài sa bàn (Ruling bắt buộc)
    # Phân bố dọc 4 cạnh viền ngoài, chừa cửa sông vào (-X) và cửa sông ra (+X, y ≈ -4.2)
    hex_positions: list[tuple[float, float, float]] = []
    # Cạnh trước-trái (y = -17.0, x từ -16.5 đến +9.5): 12 trụ
    for i in range(12):
        px = -16.5 + i * (26.0 / 11.0)
        pz = 3.2 + 0.9 * math.sin(i * 0.65)
        hex_positions.append((px, -17.0, pz))
    # Cạnh sau-trái (x = -17.0, y từ -15.0 đến +16.0, chừa khe sông y in [-3.5, +1.5]): 10 trụ
    for i, py in enumerate([-15.0, -12.5, -10.0, -7.5, -5.2, 3.8, 6.8, 9.8, 12.8, 15.8]):
        pz = 3.6 + 1.2 * (py > 0) + 0.5 * math.cos(i)
        hex_positions.append((-17.0, py, pz))
    # Cạnh sau-phải (y = +17.0, x từ -14.0 đến +16.0): 10 trụ
    for i in range(10):
        px = -14.0 + i * (30.0 / 9.0)
        pz = 4.2 + 0.8 * math.sin(i * 0.8)
        hex_positions.append((px, 17.0, pz))
    # Cạnh trước-phải (x = +17.0, y từ -1.0 đến +15.0, chừa cửa sông ra ở y < -1.5): 8 trụ
    for i in range(8):
        py = -0.5 + i * (15.5 / 7.0)
        pz = 3.5 + 0.9 * math.cos(i * 0.7)
        hex_positions.append((17.0, py, pz))

    assert len(hex_positions) == 40
    rivet_bm = bmesh.new()
    for idx, (hx, hy, hz) in enumerate(hex_positions):
        p = prism(ctx, f"BN_hex_pillar_{idx}", 6, 1.12, Z_BASE_BOT, hz, "hex_steel", g, r_top=0.96, bevel=0.03)
        p.location = (hx, hy, 0.0)
        # Đinh tán trên 6 mặt đỉnh trụ
        for s in range(6):
            ang = s * math.pi / 3.0 + math.pi / 6.0
            rx = hx + 0.95 * math.cos(ang)
            ry = hy + 0.95 * math.sin(ang)
            for dz in (hz - 0.35, hz - 0.85):
                res = bmesh.ops.create_uvsphere(rivet_bm, u_segments=6, v_segments=4, radius=0.055)
                bmesh.ops.translate(rivet_bm, vec=Vector((rx, ry, dz)), verts=res["verts"])
    _finish(ctx, rivet_bm, "BN_hex_pillar_rivets", "brass", g, uv_scale=1.5, smooth=True)
    return g


def build_plinth_and_stairs(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """Bệ chùa đá rêu 2 cấp (12×12 m, z: 0→6 m) + phù điêu tròn + cầu thang đôi trước + cầu thang phải."""
    g = group(ctx, "BN_plinth_grp", parent)
    px, py = PAGODA_X, PAGODA_Y

    # Cấp 1 (z: 0 → 3.0)
    box(ctx, "BN_plinth_t1", (px, py, 1.5), (12.4, 12.4, 3.0), "stone_moss", g, bevel=0.05)
    box(ctx, "BN_plinth_t1_cornice", (px, py, 2.95), (12.8, 12.8, 0.28), "stone_trim", g, bevel=0.03)

    # Cấp 2 (z: 3.0 → 6.0)
    box(ctx, "BN_plinth_t2", (px, py, 4.5), (11.0, 11.0, 3.0), "stone_moss", g, bevel=0.05)
    box(ctx, "BN_plinth_t2_cornice", (px, py, 5.95), (11.4, 11.4, 0.28), "stone_trim", g, bevel=0.03)

    # Trụ góc ốp 2 tầng bệ + 8 phù điêu tròn chạm nổi trên mặt bệ
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        box(ctx, f"BN_plinth_pilaster_t1_{k}", (px + sx * 6.05, py + sy * 6.05, 1.5), (0.85, 0.85, 3.0), "stone_trim", g, bevel=0.03)
        box(ctx, f"BN_plinth_pilaster_t2_{k}", (px + sx * 5.35, py + sy * 5.35, 4.5), (0.75, 0.75, 3.0), "stone_trim", g, bevel=0.03)

    med_idx = 0
    for face_xy, rot_z in (
        ((px - 3.2, py - 5.55, 4.5), 0.0),
        ((px + 3.2, py - 5.55, 4.5), 0.0),
        ((px + 5.55, py - 3.2, 4.5), math.pi / 2),
        ((px + 5.55, py + 3.2, 4.5), math.pi / 2),
        ((px - 3.6, py - 6.25, 1.5), 0.0),
        ((px + 3.6, py - 6.25, 1.5), 0.0),
        ((px + 6.25, py - 3.6, 1.5), math.pi / 2),
        ((px + 6.25, py + 3.6, 1.5), math.pi / 2),
    ):
        med = band_ring(ctx, f"BN_plinth_medallion_{med_idx}", 0.62, 0.22, 0.14, "stone_trim", g, segments=24,
                        location=face_xy, rotation=(math.pi / 2, 0.0, rot_z))
        _ = med
        med_idx += 1

    # Lan can đá quanh sân thượng chùa (z: 6.0 → 6.85)
    bal_g = group(ctx, "BN_plinth_balustrade", g)
    for k, (cx, cy, sx, sy) in enumerate([
        (px - 3.6, py - 5.4, 3.6, 0.22),
        (px + 3.6, py - 5.4, 3.6, 0.22),
        (px - 5.4, py, 0.22, 10.8),
        (px, py + 5.4, 10.8, 0.22),
        (px + 5.4, py - 3.6, 0.22, 3.6),
        (px + 5.4, py + 3.6, 0.22, 3.6),
    ]):
        box(ctx, f"BN_plinth_rail_{k}", (cx, cy, 6.42), (sx, sy, 0.72), "stone_trim", bal_g, bevel=0.02)

    # 1. Cầu thang đôi mặt trước (−Y): nhánh trên từ sân chùa (z=6.0) xuống chiếu nghỉ vuông (z=2.6),
    #    rồi tách 2 nhánh dưới (1 nhánh thẳng −Y xuống sông, 1 nhánh rẽ phải +X xuống sông) đúng 1:1 concept!
    st_front = group(ctx, "BN_stair_front_grp", g)
    land_x, land_y, land_z = px, py - 8.2, 2.5
    box(ctx, "BN_stair_landing", (land_x, land_y, land_z * 0.5), (3.6, 3.6, land_z), "stone_moss", st_front, bevel=0.04)
    box(ctx, "BN_stair_landing_cap", (land_x, land_y, land_z + 0.08), (3.8, 3.8, 0.18), "stone_trim", st_front, bevel=0.02)

    # Nhánh trên (14 bậc từ y = py - 5.5, z = 6.0 xuống y = land_y + 1.8, z = 2.6)
    n_up = 14
    y_u0, y_u1 = py - 5.5, land_y + 1.8
    for i in range(n_up):
        t = (i + 0.5) / n_up
        sy = y_u0 + (y_u1 - y_u0) * t
        sz = 6.0 - (6.0 - (land_z + 0.1)) * t
        box(ctx, f"BN_stair_up_step_{i}", (px, sy, sz * 0.5), (2.8, abs(y_u1 - y_u0) / n_up * 1.08, sz), "stone_trim", st_front, bevel=0.015)
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        box(ctx, f"BN_stair_up_cheek_{side}", (px + sgn * 1.55, 0.5 * (y_u0 + y_u1), 4.65),
            (0.32, abs(y_u1 - y_u0) + 0.3, 0.95), "stone_trim", st_front, rot=(-0.55, 0.0, 0.0), bevel=0.02)

    # Nhánh dưới 1 (đi thẳng −Y xuống mặt nước sông, 10 bậc)
    n_low = 10
    y_l0, y_l1 = land_y - 1.8, land_y - 4.4
    for i in range(n_low):
        t = (i + 0.5) / n_low
        sy = y_l0 + (y_l1 - y_l0) * t
        sz = (land_z + 0.05) * (1.0 - t) + 0.22
        box(ctx, f"BN_stair_lowA_step_{i}", (land_x, sy, sz * 0.5), (2.6, abs(y_l1 - y_l0) / n_low * 1.08, sz), "stone_trim", st_front, bevel=0.015)
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        box(ctx, f"BN_stair_lowA_cheek_{side}", (land_x + sgn * 1.42, 0.5 * (y_l0 + y_l1), 1.55),
            (0.28, abs(y_l1 - y_l0) + 0.2, 0.75), "stone_trim", st_front, rot=(-0.62, 0.0, 0.0), bevel=0.02)

    # Nhánh dưới 2 (rẽ phải +X xuống mặt nước sông, 10 bậc)
    x_r0, x_r1 = land_x + 1.8, land_x + 4.4
    for i in range(n_low):
        t = (i + 0.5) / n_low
        sx = x_r0 + (x_r1 - x_r0) * t
        sz = (land_z + 0.05) * (1.0 - t) + 0.22
        box(ctx, f"BN_stair_lowB_step_{i}", (sx, land_y, sz * 0.5), (abs(x_r1 - x_r0) / n_low * 1.08, 2.6, sz), "stone_trim", st_front, bevel=0.015)
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        box(ctx, f"BN_stair_lowB_cheek_{side}", (0.5 * (x_r0 + x_r1), land_y + sgn * 1.42, 1.55),
            (abs(x_r1 - x_r0) + 0.2, 0.28, 0.75), "stone_trim", st_front, rot=(0.0, 0.62, 0.0), bevel=0.02)

    # 2. Cầu thang bên phải (+X của bệ chùa xuống đường đá lát bờ phải, 12 bậc)
    st_right = group(ctx, "BN_stair_right_grp", g)
    xr_0, xr_1 = px + 5.5, px + 8.8
    for i in range(12):
        t = (i + 0.5) / 12.0
        sx = xr_0 + (xr_1 - xr_0) * t
        sz = 6.0 - 3.4 * t
        box(ctx, f"BN_stair_right_step_{i}", (sx, py, sz * 0.5), (abs(xr_1 - xr_0) / 12.0 * 1.08, 2.4, sz), "stone_trim", st_right, bevel=0.015)
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        box(ctx, f"BN_stair_right_cheek_{side}", (0.5 * (xr_0 + xr_1), py + sgn * 1.32, 4.5),
            (abs(xr_1 - xr_0) + 0.2, 0.28, 0.8), "stone_trim", st_right, rot=(0.0, 0.58, 0.0), bevel=0.02)
    return g


def build_pagoda_lower_body(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """Thân chùa tầng trệt (10×10 m, z: 6→10,2) + lầu 1 (8×8 m, z: 11,6→16,6) + cột gỗ + cửa bức bàn."""
    g = group(ctx, "BN_pagoda_lower_grp", parent)
    px, py = PAGODA_X, PAGODA_Y

    # Sàn gỗ tầng trệt + lõi vách gỗ tầng trệt
    box(ctx, "BN_ground_floor", (px, py, 6.18), (10.2, 10.2, 0.36), "wood_dark", g, bevel=0.02)
    box(ctx, "BN_ground_core", (px, py, 8.2), (8.2, 8.2, 3.8), "wood_carved", g, bevel=0.03)
    # Cửa chính tầng trệt (rộng 2,8 m, cao 2,8 m ở mặt −Y)
    box(ctx, "BN_ground_door_frame", (px, py - 4.15, 7.65), (3.1, 0.28, 2.9), "wood_dark", g, bevel=0.02)
    box(ctx, "BN_ground_door_leaf_L", (px - 0.68, py - 4.12, 7.60), (1.28, 0.14, 2.65), "wood_carved", g, bevel=0.015)
    box(ctx, "BN_ground_door_leaf_R", (px + 0.68, py - 4.12, 7.60), (1.28, 0.14, 2.65), "wood_carved", g, bevel=0.015)

    # 16 cột gỗ tròn quanh tầng trệt (10 × 10 m)
    col_coords_10 = [(-4.8, -4.8), (-1.6, -4.8), (1.6, -4.8), (4.8, -4.8),
                     (4.8, -1.6), (4.8, 1.6), (4.8, 4.8), (1.6, 4.8),
                     (-1.6, 4.8), (-4.8, 4.8), (-4.8, 1.6), (-4.8, -1.6),
                     (-3.2, -5.4), (-1.6, -5.4), (1.6, -5.4), (3.2, -5.4)]
    for i, (dx, dy) in enumerate(col_coords_10):
        c = prism(ctx, f"BN_ground_col_{i}", 12, 0.24, 6.2, 10.1, "wood_dark", g, bevel=0.01)
        c.location = (px + dx, py + dy, 0.0)

    # Lầu 1 (8 × 8 m, z: 11.6 → 16.6) + lan can gỗ quanh hành lang
    box(ctx, "BN_floor1_deck", (px, py, 12.1), (8.8, 8.8, 0.35), "wood_dark", g, bevel=0.02)
    box(ctx, "BN_floor1_core", (px, py, 14.35), (6.8, 6.8, 4.3), "wood_carved", g, bevel=0.03)
    for k, (cx, cy, sx, sy) in enumerate([
        (px, py - 4.2, 8.4, 0.18),
        (px, py + 4.2, 8.4, 0.18),
        (px - 4.2, py, 0.18, 8.4),
        (px + 4.2, py, 0.18, 8.4),
    ]):
        box(ctx, f"BN_floor1_rail_{k}", (cx, cy, 12.6), (sx, sy, 0.68), "wood_carved", g, bevel=0.015)

    col_coords_8 = [(-3.8, -3.8), (-1.3, -3.8), (1.3, -3.8), (3.8, -3.8),
                    (3.8, -1.3), (3.8, 1.3), (3.8, 3.8), (1.3, 3.8),
                    (-1.3, 3.8), (-3.8, 3.8), (-3.8, 1.3), (-3.8, -1.3)]
    for i, (dx, dy) in enumerate(col_coords_8):
        c = prism(ctx, f"BN_floor1_col_{i}", 12, 0.21, 12.1, 16.5, "wood_dark", g, bevel=0.01)
        c.location = (px + dx, py + dy, 0.0)

    # 4 ô cửa sổ tròn chạm gỗ ở lầu 1 (2 mặt chính −Y và +X, mỗi mặt 2 cửa sổ)
    for i, (wx, wy, rz) in enumerate([
        (px - 1.6, py - 3.45, 0.0),
        (px + 1.6, py - 3.45, 0.0),
        (px + 3.45, py - 1.6, math.pi / 2),
        (px + 3.45, py + 1.6, math.pi / 2),
    ]):
        band_ring(ctx, f"BN_floor1_win_{i}", 0.65, 0.18, 0.14, "brass", g, segments=20,
                  location=(wx, wy, 14.35), rotation=(math.pi / 2, 0.0, rz))
    return g


def build_pagoda_upper_and_roofs(ctx: Ctx, parent: bpy.types.Object, lower_parent: bpy.types.Object | None = None) -> bpy.types.Object:
    """Lầu 2 (6×6 m, z: 17→22) + 4 lớp mái ngói lưu ly xanh + 12 đèn lồng đầu đao + chóp tháp hồ lô (z=30 m)."""
    g = group(ctx, "BN_pagoda_crown_grp", parent)
    low_g = lower_parent if lower_parent is not None else g
    px, py = PAGODA_X, PAGODA_Y

    # Lầu 2 (6 × 6 m, z: 17.0 → 22.0)
    box(ctx, "BN_floor2_deck", (px, py, 17.3), (6.8, 6.8, 0.32), "wood_dark", g, bevel=0.02)
    box(ctx, "BN_floor2_core", (px, py, 19.6), (5.2, 5.2, 4.4), "wood_carved", g, bevel=0.03)
    for k, (cx, cy, sx, sy) in enumerate([
        (px, py - 3.2, 6.4, 0.16),
        (px, py + 3.2, 6.4, 0.16),
        (px - 3.2, py, 0.16, 6.4),
        (px + 3.2, py, 0.16, 6.4),
    ]):
        box(ctx, f"BN_floor2_rail_{k}", (cx, cy, 17.75), (sx, sy, 0.62), "wood_carved", g, bevel=0.015)

    for i, (dx, dy) in enumerate([(-2.8, -2.8), (0.0, -2.8), (2.8, -2.8), (2.8, 0.0), (2.8, 2.8), (0.0, 2.8), (-2.8, 2.8), (-2.8, 0.0)]):
        c = prism(ctx, f"BN_floor2_col_{i}", 12, 0.18, 17.3, 21.8, "wood_dark", g, bevel=0.01)
        c.location = (px + dx, py + dy, 0.0)

    # 4 ô cửa sổ tròn ở lầu 2 (2 mặt chính −Y và +X, mỗi mặt 2 cửa sổ)
    for i, (wx, wy, rz) in enumerate([
        (px - 1.2, py - 2.65, 0.0),
        (px + 1.2, py - 2.65, 0.0),
        (px + 2.65, py - 1.2, math.pi / 2),
        (px + 2.65, py + 1.2, math.pi / 2),
    ]):
        band_ring(ctx, f"BN_floor2_win_{i}", 0.55, 0.16, 0.14, "brass", g, segments=20,
                  location=(wx, wy, 19.55), rotation=(math.pi / 2, 0.0, rz))

    # 4 lớp mái chùa (kiểm `parts/` nếu đã có mesh TRELLIS `.glb` thì nạp với rotation_mode = 'XYZ', mặt trước −Y)
    roof_glb = find_sculpt_path(["a3_pagoda_roof_tier", "behadona_pagoda_roof", "pagoda_roof", "roof_tier", "roof"], ctx.is_clockwork)
    if roof_glb is not None:
        roof_src = import_sculpt(ctx, roof_glb, "BN_roof_tier_0", decimate=0.15, width=13.8, depth=13.8, height=2.6, fallback_mat="tile_jade")
    else:
        roof_src = build_pagoda_roof_template(ctx, "BN_roof_tier_0", span=13.8, height=2.6)

    # Đặt 4 tầng mái chùa (2 tầng dưới gắn vào cụm pagoda_lower nếu có, 2 tầng trên gắn vào pagoda_crown)
    tier_specs = [
        ("BN_roof_tier_0", (px, py, 8.9), (1.00, 1.00, 1.00), low_g),
        ("BN_roof_tier_1", (px, py, 11.2), (0.88, 0.88, 1.05), low_g),
        ("BN_roof_tier_2", (px, py, 16.3), (0.75, 0.75, 1.08), g),
        ("BN_roof_tier_3", (px, py, 21.5), (0.62, 0.62, 1.72), g),
    ]
    for idx, (rname, rloc, rscale, rpar) in enumerate(tier_specs):
        ob = roof_src if idx == 0 else roof_src.copy()
        ob.name = rname
        if idx > 0:
            ctx.scene.collection.objects.link(ob)
        ob.rotation_mode = "XYZ"
        ob.location = rloc
        ob.rotation_euler = (0.0, 0.0, 0.0)   # Mặt trước −Y hướng thẳng về phía sông / camera
        ob.scale = rscale
        ob.parent = rpar

    # Đình bến đò dùng chung mẫu mái chùa scale nhỏ (rộng ~4.4 m)
    pav_roof = roof_src.copy()
    pav_roof.name = "BN_pavilion_roof"
    ctx.scene.collection.objects.link(pav_roof)
    pav_roof.rotation_mode = "XYZ"
    pav_roof.location = (PAVILION_POS[0], PAVILION_POS[1], PAVILION_POS[2] + 2.35)
    pav_roof.rotation_euler = (0.0, 0.0, 0.0)
    pav_roof.scale = (0.33, 0.33, 0.68)
    pav_roof.parent = g

    # 12 đèn lồng treo ở 4 đầu đao của 3 tầng mái (tier 0, 1, 2)
    lant_idx = 0
    for tier_z, half_eave, tpar in ((9.3, 6.8, low_g), (11.7, 6.0, low_g), (16.8, 5.1, g)):
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                lx, ly = px + sx * half_eave, py + sy * half_eave
                l_ob = lathe(
                    ctx,
                    f"BN_eave_lantern_{lant_idx}",
                    [(0.0, -0.35), (0.18, -0.28), (0.24, 0.0), (0.18, 0.28), (0.0, 0.35)],
                    "lantern_cyan" if ctx.is_clockwork else "lantern_warm",
                    tpar,
                    segments=12,
                    location=(lx, ly, tier_z),
                )
                l_ob.rotation_mode = "XYZ"
                lant_idx += 1

    # Chóp tháp hồ lô + 7 vòng tướng luân (z: 25.5 → 30.0 m)
    spire_profile = [
        (0.0, 0.0),
        (0.95, 0.0),
        (0.82, 0.35),
        (0.45, 0.65),
        (0.68, 1.15),   # Bầu hồ lô dưới
        (0.28, 1.65),
        (0.48, 2.05),   # Bầu hồ lô trên
        (0.18, 2.45),
        (0.36, 2.65),   # Vòng tướng luân
        (0.14, 2.85),
        (0.32, 3.05),
        (0.12, 3.25),
        (0.28, 3.45),
        (0.10, 3.65),
        (0.22, 3.85),
        (0.06, 4.15),
        (0.0, 4.50),    # Đỉnh z = 25.5 + 4.5 = 30.0 m
    ]
    lathe(ctx, "BN_spire_finial", spire_profile, "brass", g, segments=24, location=(px, py, 25.5))
    return g


def build_bridge_paths_and_docks(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """Cầu vòm đá lan can gỗ, 2 đường đá lát cong, đình bến đò, 2 bến gỗ và 8 đèn đá cổ 4 tầng."""
    g = group(ctx, "BN_bridge_paths_grp", parent)

    # 1. Cầu vòm đá bắc qua sông (nhịp 6 m, cao lòng 3 m)
    br_g = group(ctx, "BN_arch_bridge", g)
    kit.add_stone_arch_bridge_or_gate(
        ctx.scene,
        "BN_bridge_arch",
        (BRIDGE_X, BRIDGE_Y0),
        (BRIDGE_X, BRIDGE_Y1),
        z_foot=0.4,
        z_crown_inner=3.35,
        arch_thickness=0.58,
        deck_width=3.2,
        mat_stone=ctx.mats["stone_moss"],
        mat_trim=ctx.mats["stone_trim"],
        parent=br_g,
        n_voussoirs=13,
        with_parapet=True,
    )
    # Trụ lan can cầu vòm (7 cặp trụ dọc hai bên thành cầu)
    for k in range(7):
        tk = -1.0 + 2.0 * (k / 6.0)
        by = 0.5 * (BRIDGE_Y0 + BRIDGE_Y1) + tk * 3.5
        bz = 0.4 + 2.95 * (1.0 - tk * tk) + 0.72
        for sgn in (-1.0, 1.0):
            box(ctx, f"BN_bridge_post_{k}_{'L' if sgn < 0 else 'R'}",
                (BRIDGE_X + sgn * 1.45, by, bz + 0.35), (0.22, 0.22, 0.75), "wood_dark", br_g, bevel=0.02)

    # 2. Hai tuyến đường đá lát cong + lan can gỗ
    path_l_pts = [
        (-13.8, -13.2, 1.85),
        (-10.5, -10.8, 1.95),
        (-7.8, -8.5, 2.05),
        (BRIDGE_X, BRIDGE_Y0 - 0.5, 2.15),
    ]
    path_l_north_pts = [
        (BRIDGE_X, BRIDGE_Y1 + 0.5, 2.15),
        (-6.2, 3.2, 2.45),
        (-4.5, 5.8, 2.85),
        (-2.8, 6.8, 3.05),
    ]
    path_l_branch_pts = [
        (-7.8, -8.5, 2.00),
        (-5.2, -9.5, 1.35),
        (-2.8, -10.0, 0.85),
    ]
    path_r_pts = [
        (PAGODA_X + 8.8, PAGODA_Y, 2.65),
        (11.8, 4.2, 2.25),
        (11.2, 1.2, 1.55),
        (9.6, -1.0, 0.85),
    ]
    for p_name, pts in (
        ("BN_path_left_south", path_l_pts),
        ("BN_path_left_north", path_l_north_pts),
        ("BN_path_left_ferry", path_l_branch_pts),
        ("BN_path_right", path_r_pts),
    ):
        kit.add_curved_vein_polyline(ctx.scene, p_name, pts, 1.15, 1.05, ctx.mats["cobble_path"], g, sides=6, uv_scale=0.45)

    # 3. Đình bến đò bờ trái (4 cột gỗ + sàn + lan can; mái đã gắn ở build_pagoda_upper_and_roofs)
    pav_g = group(ctx, "BN_ferry_pavilion", g)
    px0, py0, pz0 = PAVILION_POS
    box(ctx, "BN_pavilion_floor", (px0, py0, pz0), (3.6, 3.6, 0.35), "stone_trim", pav_g, bevel=0.03)
    for i, (sx, sy) in enumerate(((-1.4, -1.4), (1.4, -1.4), (1.4, 1.4), (-1.4, 1.4))):
        c = prism(ctx, f"BN_pavilion_col_{i}", 10, 0.16, pz0 + 0.15, pz0 + 2.55, "wood_dark", pav_g, bevel=0.01)
        c.location = (px0 + sx, py0 + sy, 0.0)

    # 4. Hai bến gỗ (bến trái cạnh đình bến đò, bến phải dưới chân thang phải)
    for d_name, (dx, dy, dz) in (("BN_dock_left", DOCK_LEFT_POS), ("BN_dock_right", DOCK_RIGHT_POS)):
        dg = group(ctx, d_name, g)
        box(ctx, f"{d_name}_deck", (dx, dy, dz), (3.2, 2.2, 0.18), "wood_dark", dg, bevel=0.02)
        for i, (ox, oy) in enumerate(((-1.3, -0.85), (0.0, -0.85), (1.3, -0.85), (-1.3, 0.85), (0.0, 0.85), (1.3, 0.85))):
            post = prism(ctx, f"{d_name}_pile_{i}", 8, 0.12, -0.4, dz + 0.35, "wood_dark", dg, bevel=0.01)
            post.location = (dx + ox, dy + oy, 0.0)

    # 5. Tám đèn đá cổ 4 tầng (kiểm `parts/` nếu có mesh TRELLIS `.glb` thì nạp với rotation_mode = 'XYZ', mặt trước −Y)
    lantern_glb = find_sculpt_path(["a3_stone_lantern", "behadona_stone_lantern", "stone_lantern", "lantern"], ctx.is_clockwork)
    if lantern_glb is not None:
        lant_src = import_sculpt(ctx, lantern_glb, "BN_stone_lantern_0", decimate=0.10, height=2.2, fallback_mat="stone_trim")
    else:
        lant_src = build_stone_lantern_template(ctx, "BN_stone_lantern_0", height=2.2)

    lantern_coords = [
        (PAGODA_X - 1.75, PAGODA_Y - 8.2, 2.58),   # 0: Chiếu nghỉ thang đôi (trái)
        (PAGODA_X + 1.75, PAGODA_Y - 8.2, 2.58),   # 1: Chiếu nghỉ thang đôi (phải)
        (BRIDGE_X - 1.75, BRIDGE_Y0 - 0.3, 2.05),  # 2: Đầu cầu Nam (trái)
        (BRIDGE_X + 1.75, BRIDGE_Y0 - 0.3, 2.05),  # 3: Đầu cầu Nam (phải)
        (BRIDGE_X - 1.75, BRIDGE_Y1 + 0.3, 2.15),  # 4: Đầu cầu Bắc (trái)
        (BRIDGE_X + 1.75, BRIDGE_Y1 + 0.3, 2.15),  # 5: Đầu cầu Bắc (phải)
        (PAVILION_POS[0] - 2.1, PAVILION_POS[1] + 0.6, 0.85),  # 6: Cạnh đình bến đò
        (DOCK_RIGHT_POS[0] - 0.8, DOCK_RIGHT_POS[1] + 1.6, 1.15),  # 7: Đầu bến gỗ phải
    ]
    lantern_placements = [
        (loc, math.atan2(loc[1], loc[0]) + math.pi / 2.0, (1.0, 1.0, 1.0))
        for loc in lantern_coords
    ]
    place_sculpt_instances(ctx, lant_src, "BN_stone_lantern", lantern_placements, g)
    return g


def build_river_boat_and_maples(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """Sông Behadona ngọc lam + sương mù + lá phong trôi + thuyền mui đầu rồng + 15 cây phong đỏ."""
    g = group(ctx, "BN_foliage_boat_grp", parent)

    # 1. Mặt nước sông Behadona (kèm khối mặt cắt nước ngọc ở mép sa bàn)
    if not ctx.is_clockwork:
        box(ctx, "BN_river_main", (0.0, -4.2, Z_WATER - 0.45), (34.8, 9.6, 0.90), "water", g, bevel=0.02, uv=0.12)
        box(ctx, "BN_river_inlet", (-12.5, 0.8, Z_WATER - 0.45), (9.6, 8.2, 0.90), "water", g, bevel=0.02, uv=0.12)
        # Dải sương mù mỏng quanh chân thang chùa
        for i, (mx, my, sx, sy) in enumerate([
            (PAGODA_X, -4.6, 8.5, 3.2),
            (PAGODA_X + 4.2, -2.0, 5.5, 3.0),
            (-3.5, -3.5, 6.2, 2.8),
        ]):
            box(ctx, f"BN_mist_{i}", (mx, my, Z_WATER + 0.08 + i * 0.03), (sx, sy, 0.04), "mist", g, bevel=0.005)

        # Cụm lá phong đỏ trôi trên mặt sông
        leaves_bm = bmesh.new()
        for i in range(36):
            lx = -13.0 + (i * 0.79) % 27.0
            ly = -7.2 + 5.6 * math.sin(i * 1.73)
            res = bmesh.ops.create_grid(leaves_bm, x_segments=1, y_segments=1, size=0.14)
            bmesh.ops.translate(leaves_bm, vec=Vector((lx, ly, Z_WATER + 0.02)), verts=res["verts"])
        _finish(ctx, leaves_bm, "BN_floating_leaves", "maple_red", g, uv_scale=2.0)

    # 2. Thuyền mui gỗ đầu rồng có đèn lồng (1 chiếc, 7.5 × 1.8 m, không người, không Gorm)
    boat_glb = find_sculpt_path(["a3_dragon_canopy_boat", "behadona_dragon_boat", "dragon_boat", "canopy_boat", "boat"], ctx.is_clockwork)
    if boat_glb is not None:
        boat = import_sculpt(ctx, boat_glb, "BN_dragon_boat", decimate=0.25, width=7.5, depth=1.8, height=2.2, fallback_mat="wood_carved")
    else:
        boat = build_dragon_boat_template(ctx, "BN_dragon_boat", length=7.5, width=1.8)
    boat.rotation_mode = "XYZ"
    boat.location = BOAT_REAL_POS
    boat.rotation_euler = (0.0, 0.0, 0.0)   # Mặt trước −Y hướng về phía camera trước (−Y)
    boat.parent = g

    # 3. 15 Cây phong đỏ/cam (kiểm `parts/` nếu có mesh TRELLIS `.glb` thì nạp với rotation_mode = 'XYZ', mặt trước −Y)
    maple_glb = find_sculpt_path(["a3_red_maple_tree", "behadona_maple_tree", "red_maple_tree", "maple_tree", "maple"], ctx.is_clockwork)
    if maple_glb is not None:
        maple_src = import_sculpt(ctx, maple_glb, "BN_maple_tree_0", decimate=0.08, height=6.4, fallback_mat="maple_red")
    else:
        maple_src = build_maple_tree_template(ctx, "BN_maple_tree_0", height=6.4, mat_leaf="maple_red")

    maple_coords_and_scale = [
        # Cụm đồi sau-trái (5 cây)
        ((-13.2, 11.8, 3.8), 1.12),
        ((-9.6, 12.6, 3.8), 1.05),
        ((-6.2, 11.4, 3.2), 0.96),
        ((-12.8, 7.8, 3.6), 1.02),
        ((-8.4, 8.6, 3.5), 0.92),
        # Cụm tiền cảnh trước-trái (5 cây)
        ((-14.2, -9.8, 2.8), 1.06),
        ((-13.5, -13.8, 2.6), 0.98),
        ((-9.8, -13.6, 1.7), 1.04),
        ((-5.8, -14.0, 1.7), 0.94),
        ((1.8, -13.8, 1.5), 0.90),
        # Cụm sau-phải cạnh chùa (3 cây)
        ((11.5, 12.2, 2.6), 1.10),
        ((13.6, 8.4, 2.6), 1.02),
        ((13.4, 4.2, 2.5), 0.95),
        # Cụm trước-phải trên mỏm đá bến đò (2 cây)
        ((13.5, -1.2, 2.8), 0.96),
        ((11.2, -4.8, 1.8), 0.86),
    ]
    assert len(maple_coords_and_scale) == 15
    maple_placements = [
        (loc, math.atan2(loc[1], loc[0]) + math.pi / 2.0, (sc, sc, sc))
        for loc, sc in maple_coords_and_scale
    ]
    place_sculpt_instances(ctx, maple_src, "BN_maple_tree", maple_placements, g)
    return g
