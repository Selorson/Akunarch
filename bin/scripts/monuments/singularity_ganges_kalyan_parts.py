"""Bộ phận dùng chung cho Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona
(E4-A `singularity-ganges-kalyan` — Bản thật & Bản cơ khí, CMP v2).

Bám sát 1:1 `concept_house_e4a_kalyan_forge_real_hero.jpg` và `wave3_design.md` (Mục E4-A):
- Tọa độ chuẩn theo góc camera isometric `(+X, -Y, +Z)` nhìn về gốc:
  + Bờ sông Hằng + thuyền gỗ 4,5 m (trống không người) + bến bùn đá nằm dọc cạnh trước-trái (`-Y`).
  + Bậc đá xuống bến: trái 8 bậc (`x = -4.15`), phải 6 bậc (`x = +3.85`); máng tôi thép bằng đá (`1,8 × 0,9 × 0,8 m`) sát mép sân.
  + Lán trái (`x = -8.3..-4.45, y = -5.1..+2.55`) & Lán phải (`x = -0.25..+7.65, y = +2.55..+6.25`) tách 2 cánh ôm hai bên thân me,
    mép hiên trước nâng thoáng `z_eave ≈ 3,68 m` trên mặt sân (`z = 5,48 m`), lộ 100% lòng xưởng, 4 giá binh khí, đe gốc cây & thân me xoắn.
  + Cây me cổ thụ (`SGK_tamarind_tree`, cao ~15 m, tán Ø ~15,8 m, thân xoắn to & rễ bạnh vươn rộng) tại góc chữ L (`-1.85, +2.05, 1.80`).
  + Đe sắt phóng lớn ~1,5× trên gốc cây cụt rễ bạnh (`SGK_anvil_stump`, cao ~1,98 m) tại `(-0.55, -0.15, 1.80)` — TUYỆT ĐỐI KHÔNG hộp sắt kín dưới chân đe (L2/L3).
  + Lò nồi kín Ukku phóng lớn ~1,45× (`SGK_ukku_furnace`, vòm Ø ~2,84 m, cao ~2,74 m trên vành gạch đỏ Ø ~4,36 m, cửa lửa quay hướng trước-trái) tại `(+3.30, -0.10, 1.80)`.
  + 4 giá binh khí (`SGK_weapon_rack_0..3`), 10 dụng cụ treo tường, 14 nồi/vò đất nung, 3 khúc gỗ đẽo làm ghế.
- Luật L8: Mọi mesh nhập `.glb` từ TRELLIS.2 ép `rotation_mode = 'XYZ'` TRƯỚC khi gán `rotation_euler`, mặt trước `-Y` quay ra ngoài / về camera.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

for _p in (
    r"E:\Akunarch\bin\scripts\monuments",
    r"E:\Tools-3D\scripts\archived_selorson_monuments",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import _monument_builders as mb  # noqa: E402

SLUG = "singularity-ganges-kalyan"
PROJ_DIR = Path(rf"E:\Akunarch\projects\{SLUG}")
DEFAULT_PARTS_DIRS = (
    PROJ_DIR / "parts",
    PROJ_DIR / "clockwork" / "parts",
)

# Hằng số hình học chủ đạo (m)
BASE_W_X = 17.0          # [-8.5 .. +8.5]
BASE_D_Y = 13.0          # [-6.5 .. +6.5]
Z_BOT = -0.80
Z_WATER = 0.0
Z_LANDING = 0.25
Z_COURT = 1.80
Z_SHED_FLOOR = 1.96
SHED_WALL_H = 3.60       # Đỉnh tường/cột z = 5.56 m -> z_eave ≈ 3.68 m trên mặt sân Z_COURT

TREE_POS = (-1.85, 2.05, Z_COURT)
ANVIL_POS = (-0.55, -0.15, Z_COURT)
FURNACE_POS = (3.30, -0.10, Z_COURT)
TROUGH_POS = (1.35, -2.85, Z_COURT)

# Hướng mặt trước (-Y) nhìn thẳng về góc camera (+X, -Y)
CAM_FACING_RZ = math.radians(45.0)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict = field(default_factory=dict)
    parts_dirs: tuple[Path, ...] = DEFAULT_PARTS_DIRS


# ---------------- Vật liệu PBR (glTF-compliant, có baseColorTexture 100%) ----------------

def _build_emissive_material(
    mat_name: str,
    folder: str,
    base_rgb: tuple[float, float, float],
    emit_rgb: tuple[float, float, float],
    emit_strength: float = 0.48,
    rough_scale: float = 0.45,
    metallic: float = 0.05,
    res: int = 512,
):
    tdir = kit.POLY_DIR / "textures" / folder
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rough = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, 0]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    luma = 0.2126 * diff[:, :, 0] + 0.7152 * diff[:, :, 1] + 0.0722 * diff[:, :, 2]
    mean_l = max(float(luma.mean()), 1e-4)
    mod = np.clip((luma / mean_l - 1.0) * 1.25 + 1.0, 0.40, 1.65)
    col = np.zeros_like(diff)
    emit = np.zeros_like(diff)
    for c in range(3):
        col[:, :, c] = np.clip(base_rgb[c] * mod, 0.0, 1.0)
        emit[:, :, c] = np.clip(emit_rgb[c] * np.clip(mod, 0.65, 1.35), 0.0, 1.0)

    r_ch = np.clip(rough * rough_scale, 0.08, 0.95)
    m_ch = np.full((res, res), metallic, dtype=np.float32)
    ao_ch = np.clip(0.75 + 0.25 * (luma / mean_l), 0.45, 1.0)
    orm = np.stack([ao_ch, r_ch, m_ch], axis=-1)

    col_img = kit.save_np_img(col, kit.BAKED_DIR / f"{mat_name}_Col.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_ORM.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_Nor.jpg", is_data=True)
    emit_img = kit.save_np_img(emit, kit.BAKED_DIR / f"{mat_name}_Emit.jpg", is_data=False)
    return kit.make_principled_gltf_material(
        mat_name, col_img, orm_img, nor_img, normal_strength=0.95, emit_img=emit_img, emit_strength=min(0.50, emit_strength)
    )


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    water_mat = kit.build_rippled_water_material(
        "SGK_river_water",
        deep_rgb=(0.09, 0.22, 0.19),
        shallow_rgb=(0.20, 0.36, 0.31),
        caustic_rgb=(0.38, 0.54, 0.46),
        roughness=0.18,
        emit_strength=0.06,
    )
    if water_mat.use_nodes:
        for nd in water_mat.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                if "Alpha" in nd.inputs:
                    nd.inputs["Alpha"].default_value = 0.78
                if "Transmission Weight" in nd.inputs:
                    nd.inputs["Transmission Weight"].default_value = 0.55
        if hasattr(water_mat, "surface_render_method"):
            water_mat.surface_render_method = "BLENDED"

    return {
        "earth_bank": ph("SGK_earth_bank", "aerial_grass_rock", base_override_linear=(0.28, 0.19, 0.12), contrast=1.48),
        "stone_retaining": ph("SGK_stone_retaining", "mossy_stone_wall", base_override_linear=(0.27, 0.25, 0.21), contrast=1.48),
        "stone_dark": ph("SGK_stone_dark", "rock_face_03", base_override_linear=(0.20, 0.19, 0.17), contrast=1.50),
        "flagstone": ph("SGK_flagstone", "large_sandstone_blocks_01", base_override_linear=(0.40, 0.35, 0.28), contrast=1.32),
        "mud_wall": ph("SGK_mud_wall", "painted_plaster_wall", base_override_linear=(0.49, 0.38, 0.24), contrast=1.38),
        "mud_crack": ph("SGK_mud_crack", "rock_face_03", base_override_linear=(0.24, 0.17, 0.11), contrast=1.45),
        "brick_hearth": ph("SGK_brick_hearth", "large_sandstone_blocks_01", base_override_linear=(0.50, 0.21, 0.13), contrast=1.40),
        "clay_dome": ph("SGK_clay_dome", "painted_plaster_wall", base_override_linear=(0.53, 0.40, 0.26), contrast=1.30),
        "thatch": ph("SGK_thatch", "bark_willow_02", base_override_linear=(0.45, 0.35, 0.20), contrast=1.45),
        "timber": ph("SGK_timber", "brown_planks_03", base_override_linear=(0.23, 0.16, 0.10), contrast=1.35),
        "stump_wood": ph("SGK_stump_wood", "bark_willow_02", base_override_linear=(0.29, 0.21, 0.14), contrast=1.42),
        "boat_wood": ph("SGK_boat_wood", "fine_grained_wood", base_override_linear=(0.29, 0.19, 0.11), contrast=1.28),
        "tamarind_bark": ph("SGK_tamarind_bark", "bark_willow_02", base_override_linear=(0.28, 0.22, 0.16), contrast=1.45),
        "tamarind_leaf": ph("SGK_tamarind_leaf", "mossy_rock", base_override_linear=(0.13, 0.29, 0.11), contrast=1.40),
        "forged_iron": ph("SGK_forged_iron", "metal_plate_02", base_override_linear=(0.11, 0.11, 0.12), metallic=0.86, rough_scale=0.64),
        "wootz_blade": ph("SGK_wootz_blade", "metal_plate_02", base_override_linear=(0.58, 0.60, 0.64), metallic=0.94, rough_scale=0.34),
        "terracotta": ph("SGK_terracotta", "painted_plaster_wall", base_override_linear=(0.45, 0.21, 0.13), contrast=1.28, rough_scale=0.72),
        "rope": ph("SGK_rope", "bark_willow_02", base_override_linear=(0.46, 0.36, 0.22), contrast=1.25),
        "hearth_dark": ph("SGK_hearth_dark", "rock_face_03", base_override_linear=(0.06, 0.05, 0.05), contrast=1.25, rough_scale=0.85),
        "forge_fire": _build_emissive_material(
            "SGK_forge_fire", "rock_face_03", base_rgb=(0.90, 0.32, 0.06), emit_rgb=(0.98, 0.45, 0.09), emit_strength=0.48, rough_scale=0.58
        ),
        "river_water": water_mat,
    }


# ---------------- Tiện ích hình học & nhập Sculpt TRELLIS.2 ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
    e.rotation_mode = "XYZ"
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


def box(ctx: Ctx, name: str, center, size, mat: str, parent, rot=(0, 0, 0), bevel=0.018, uv=0.34):
    obj = kit.add_beveled_box(ctx.scene, name, center, size, ctx.mats[mat], parent, rot_xyz=rot, bevel=bevel, uv_scale=uv)
    obj.rotation_mode = "XYZ"
    return obj


def prism(ctx: Ctx, name: str, sides: int, r_out: float, z0: float, z1: float, mat: str, parent,
          r_in: float = 0.0, r_top: float | None = None, rot: float = 0.0, bevel: float = 0.018, uv: float = 0.30):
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
         seg: int = 32, bevel: float = 0.018, uv: float = 0.30):
    return prism(ctx, name, seg, r_out, z0, z1, mat, parent, r_in=r_in, bevel=bevel, uv=uv)


def lathe(ctx: Ctx, name: str, profile, mat: str, parent, segments=24, location=(0, 0, 0), rotation=(0, 0, 0), uv=0.6, smooth=True):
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
    min_roughness: float = 0.62,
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
    ob.rotation_mode = "XYZ"  # Luật L8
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
            kit.apply_box_uv_and_mat(ob, ctx.mats["stump_wood"], uv_scale=0.38)
        else:
            for m in slots:
                if not m.use_nodes:
                    continue
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        n.inputs["Metallic"].default_value = 0.0
                        n.inputs["Roughness"].default_value = max(n.inputs["Roughness"].default_value, min_roughness)
    ob.name = name
    ob.data.name = name
    return ob


# ---------------- 1. Nền đất gồ ghề + Kè đá xếp chữ L, Sàn lát, Bậc xuống bến, Sông & Thuyền ----------------

def _build_craggy_earth_mass(
    ctx: Ctx,
    name: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    mat: str,
    parent,
    nx: int = 12,
    ny: int = 10,
    nz: int = 6,
    expose_left: bool = False,
    expose_right: bool = False,
    expose_front: bool = False,
    amp: float = 0.16,
) -> bpy.types.Object:
    """Khối bờ đất cắt lớp gồ ghề tự nhiên ở các mặt vách lộ thiên (thay cho hộp phẳng sắc cạnh)."""
    bm = bmesh.new()
    grid = {}
    for ix in range(nx + 1):
        fx = ix / nx
        x = x0 + (x1 - x0) * fx
        for iy in range(ny + 1):
            fy = iy / ny
            y = y0 + (y1 - y0) * fy
            for iz in range(nz + 1):
                fz = iz / nz
                # Chỉ giữ vỏ ngoài hộp để nhẹ lưới
                if 0 < ix < nx and 0 < iy < ny and 0 < iz < nz:
                    continue
                z = z0 + (z1 - z0) * fz
                dx = dy = dz = 0.0
                # Nhiễu địa chất tất định tạo gờ đất lồi lõm ở sườn cắt
                n1 = math.sin(x * 1.45 + y * 1.15 + z * 2.10) * 0.55 + math.cos(x * 2.75 - z * 2.90) * 0.45
                n2 = math.sin(y * 2.35 + z * 3.10 - x * 0.90) * 0.50 + math.cos(y * 3.60 + x * 1.80) * 0.50
                edge_z = math.sin(math.pi * min(1.0, max(0.0, fz)))
                if expose_left and ix == 0 and iz > 0:
                    dx += -amp * (0.45 + 0.55 * n1) * edge_z
                if expose_right and ix == nx and iz > 0:
                    dx += amp * (0.45 + 0.55 * n1) * edge_z
                if expose_front and iy == 0 and iz > 0:
                    dy += -amp * (0.45 + 0.55 * n2) * edge_z
                # Gờ mép trên gồ ghề nhẹ ở rìa ngoài (không đội xuyên sàn lát ở giữa)
                if iz == nz and (
                    (expose_left and ix <= 1) or (expose_right and ix >= nx - 1) or (expose_front and iy <= 1)
                ):
                    dz += 0.07 * n1
                grid[(ix, iy, iz)] = bm.verts.new((x + dx, y + dy, z + dz))

    def add_quad(a, b, c, d):
        bm.faces.new([grid[a], grid[b], grid[c], grid[d]])

    for ix in range(nx):
        for iy in range(ny):
            add_quad((ix, iy, nz), (ix + 1, iy, nz), (ix + 1, iy + 1, nz), (ix, iy + 1, nz))
            add_quad((ix, iy + 1, 0), (ix + 1, iy + 1, 0), (ix + 1, iy, 0), (ix, iy, 0))
    for ix in range(nx):
        for iz in range(nz):
            add_quad((ix, 0, iz), (ix + 1, 0, iz), (ix + 1, 0, iz + 1), (ix, 0, iz + 1))
            add_quad((ix + 1, ny, iz), (ix, ny, iz), (ix, ny, iz + 1), (ix + 1, ny, iz + 1))
    for iy in range(ny):
        for iz in range(nz):
            add_quad((0, iy + 1, iz), (0, iy, iz), (0, iy, iz + 1), (0, iy + 1, iz + 1))
            add_quad((nx, iy, iz), (nx, iy + 1, iz), (nx, iy + 1, iz + 1), (nx, iy, iz + 1))

    return _finish(ctx, bm, name, mat, parent, uv_scale=0.36, smooth=False)


def build_embankment_stairs_and_river(ctx: Ctx, parent) -> bpy.types.Object:
    """Nền đất 17×13 m gồ ghề + kè đá xếp dày dặn + dải nước sông Hằng + 2 cầu thang (8/6 bậc) + thuyền."""
    g = group(ctx, "SGK_embankment_grp", parent)

    # 3 khối đất gồ ghề tự nhiên (được gỡ sạch ở bản Mech bởi DROP_PREFIXES = 'SGK_earth_*')
    _build_craggy_earth_mass(
        ctx, "SGK_earth_main_back", -8.50, 8.50, -2.65, 6.50, Z_BOT, Z_COURT,
        "earth_bank", g, nx=16, ny=10, nz=6, expose_left=True, expose_right=True, expose_front=True, amp=0.18,
    )
    _build_craggy_earth_mass(
        ctx, "SGK_earth_wing_left", -8.50, -4.80, -6.50, -2.55, Z_BOT, Z_COURT,
        "earth_bank", g, nx=8, ny=8, nz=6, expose_left=True, expose_right=True, expose_front=True, amp=0.18,
    )
    _build_craggy_earth_mass(
        ctx, "SGK_earth_wing_right", 4.55, 8.50, -6.50, -2.55, Z_BOT, Z_COURT,
        "earth_bank", g, nx=8, ny=8, nz=6, expose_left=True, expose_right=True, expose_front=True, amp=0.18,
    )
    # Bến đất thấp giữa 2 cầu thang
    box(ctx, "SGK_landing_bank", (-0.10, -3.65, -0.275), (9.45, 2.15, 1.05), "earth_bank", g, bevel=0.04)

    # Kè đá xếp đa tầng gồ ghề dọc mặt cắt trái, phải, chân tường bến và hai bên cầu thang (~40 viên đá lớn nhỏ)
    stone_blocks: list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float], str]] = []
    # Mũi kè góc trái-trước & vách kè cầu thang trái
    for k, (sx, sy, sz, sd, rz) in enumerate((
        (-5.05, -6.25, -0.32, (1.15, 0.78, 0.72), 0.05),
        (-5.00, -6.18, 0.34, (1.02, 0.74, 0.62), -0.04),
        (-4.98, -6.10, 0.96, (0.94, 0.68, 0.58), 0.03),
        (-5.02, -5.35, -0.22, (0.95, 0.96, 0.78), -0.03),
        (-4.96, -5.25, 0.52, (0.88, 0.88, 0.68), 0.04),
        (-4.95, -4.40, 0.45, (0.85, 0.92, 0.95), -0.02),
        (-6.25, -6.42, -0.38, (1.35, 0.48, 0.68), 0.02),
        (-7.65, -6.42, -0.34, (1.50, 0.50, 0.76), -0.03),
        (-6.95, -6.38, 0.24, (1.42, 0.44, 0.52), 0.04),
        (-8.42, -5.50, -0.28, (0.48, 1.65, 0.82), 0.02),
        (-8.42, -3.40, -0.34, (0.46, 1.85, 0.70), -0.03),
    )):
        stone_blocks.append(((sx, sy, sz), sd, (0.02 * ((k % 3) - 1), 0.0, rz), "stone_retaining" if k % 3 else "stone_dark"))

    # Hàng đá hộc xếp 3 tầng dọc cánh trước-phải (y = -6.45, x = +4.8..+8.4)
    for ix in range(5):
        bx = 5.05 + ix * 0.78
        stone_blocks.append(((bx, -6.42, -0.44), (0.76, 0.52, 0.58), (0.02, -0.02, 0.04 * ((ix % 2) * 2 - 1)), "stone_dark" if ix % 2 else "stone_retaining"))
        stone_blocks.append(((bx + 0.12, -6.38, 0.12), (0.72, 0.48, 0.52), (-0.02, 0.02, -0.03), "stone_retaining"))
        if ix >= 2:
            stone_blocks.append(((bx - 0.05, -6.34, 0.62), (0.68, 0.44, 0.44), (0.01, 0.0, 0.03), "stone_dark"))

    # Kè đá xếp 2–3 tầng suốt sườn phải (x = +8.42, y = -6.1..+6.1) đúng concept Real
    for iy in range(11):
        by = -5.85 + iy * 1.16
        stone_blocks.append(((8.44, by, -0.42), (0.50, 1.12, 0.62), (0.0, 0.02, 0.03 * ((iy % 3) - 1)), "stone_retaining" if iy % 2 == 0 else "stone_dark"))
        stone_blocks.append(((8.40, by + 0.22, 0.18), (0.46, 1.06, 0.54), (0.02, -0.02, -0.02), "stone_dark" if iy % 3 == 0 else "stone_retaining"))
        if iy in (0, 1, 2, 7, 8, 9, 10):
            stone_blocks.append(((8.36, by - 0.10, 0.68), (0.42, 0.96, 0.46), (-0.01, 0.02, 0.02), "stone_retaining"))

    # Tường kè đá giữa 2 cầu thang (dưới máng tôi thép) + đá tảng ven bến sông
    for im in range(6):
        mx = -3.05 + im * 1.18
        stone_blocks.append(((mx, -2.66, 0.62), (1.14, 0.44, 0.72), (0.0, 0.0, 0.02 * ((im % 2) * 2 - 1)), "stone_retaining"))
        stone_blocks.append(((mx + 0.10, -2.64, 1.32), (1.10, 0.42, 0.68), (0.0, 0.0, -0.02), "stone_dark" if im % 3 == 0 else "stone_retaining"))
    for rb_x, rb_y, rb_z, rb_s in (
        (-4.55, -4.85, 0.05, (0.58, 0.48, 0.36)),
        (2.65, -4.72, 0.08, (0.62, 0.52, 0.38)),
        (3.35, -4.88, 0.02, (0.54, 0.44, 0.32)),
        (4.55, -5.05, 0.14, (0.72, 0.62, 0.52)),
    ):
        stone_blocks.append(((rb_x, rb_y, rb_z), rb_s, (0.08, -0.06, 0.25), "stone_dark"))

    for idx, (s_pos, s_dim, s_rot, s_mat) in enumerate(stone_blocks):
        box(ctx, f"SGK_retaining_stone_{idx}", s_pos, s_dim, s_mat, g, rot=s_rot, bevel=0.035)

    # Sàn đá lát sân rèn trung tâm (z = 1.80..1.88) + các phiến đá viền mép sân
    box(ctx, "SGK_courtyard_paving", (0.15, 0.35, Z_COURT + 0.03), (16.1, 6.0, 0.08), "flagstone", g, bevel=0.015, uv=0.42)
    box(ctx, "SGK_courtyard_paving_L", (-6.45, -3.85, Z_COURT + 0.03), (3.45, 2.45, 0.08), "flagstone", g, bevel=0.015, uv=0.42)
    box(ctx, "SGK_courtyard_paving_R", (6.45, -3.85, Z_COURT + 0.03), (3.55, 2.45, 0.08), "flagstone", g, bevel=0.015, uv=0.42)

    # Cầu thang trái: đúng 8 bậc xuống bến (từ z=1.80 xuống z=0.25)
    for i in range(8):
        t = i / 7.0
        sy = -2.55 - 1.95 * t
        sz = Z_COURT - 0.10 - (Z_COURT - Z_LANDING - 0.10) * t
        box(ctx, f"SGK_stair_left_{i}", (-4.15, sy, sz), (1.38, 0.36, 0.23), "flagstone", g, bevel=0.018)

    # Cầu thang phải: đúng 6 bậc xuống bến (từ z=1.80 xuống z=0.25)
    for i in range(6):
        t = i / 5.0
        sy = -2.65 - 1.75 * t
        sz = Z_COURT - 0.12 - (Z_COURT - Z_LANDING - 0.12) * t
        box(ctx, f"SGK_stair_right_{i}", (3.85, sy, sz), (1.42, 0.40, 0.27), "flagstone", g, bevel=0.018)

    # Dải nước sông Hằng mặt cắt trước-trái (x = -4.9..+4.8, y = -6.5..-4.65, z = -0.75..0.0)
    box(ctx, "SGK_river_bed", (-0.05, -5.60, -0.76), (9.8, 1.85, 0.12), "earth_bank", g)
    box(ctx, "SGK_river_water", (-0.05, -5.60, -0.36), (9.7, 1.80, 0.72), "river_water", g, bevel=0.015, uv=0.25)

    return g


def build_boat_and_quench_trough(ctx: Ctx, parent) -> bpy.types.Object:
    """Thuyền gỗ 4,5 m trống không nhân vật + dây buộc thuyền + Máng tôi thép bằng đá 1,8×0,9×0,8 m."""
    g = group(ctx, "SGK_boat_trough_grp", parent)

    # Thuyền gỗ 4,5 m neo sát bến sông (TUYỆT ĐỐI KHÔNG NHÂN VẬT)
    boat_g = group(ctx, "SGK_wooden_boat", g)
    bm = bmesh.new()
    n_u, n_v = 16, 8
    L, W, H = 4.55, 1.18, 0.50
    rings = []
    for iu in range(n_u + 1):
        u = (iu / n_u) * 2.0 - 1.0
        w_sc = max(0.04, math.sin(math.acos(max(-0.99, min(0.99, u)))) ** 0.82)
        z_sh = 0.15 * (u * u)
        row = []
        for iv in range(n_v + 1):
            v = (iv / n_v) * 2.0 - 1.0
            row.append(bm.verts.new((u * (L * 0.5), v * (W * 0.5) * w_sc, (v * v) * H + z_sh)))
        rings.append(row)
    for iu in range(n_u):
        for iv in range(n_v):
            bm.faces.new([rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][iv + 1], rings[iu][iv + 1]])
    geom = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    for v in [e for e in geom["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += 0.058
    _finish(ctx, bm, "SGK_wooden_boat_hull", "boat_wood", boat_g, uv_scale=0.6, smooth=True)
    for k, bx in enumerate((-1.05, 0.0, 1.05)):
        box(ctx, f"SGK_wooden_boat_seat_{k}", (bx, 0.0, 0.35), (0.28, 0.90 - 0.10 * abs(bx), 0.055), "timber", boat_g, bevel=0.01)
    boat_g.location = (-0.85, -5.35, Z_WATER + 0.06)
    boat_g.rotation_euler = (0.0, 0.0, math.radians(-9.0))

    # Dây thừng buộc mũi thuyền vào cọc/đá bến
    rope_pts = [
        (1.32, -5.65, 0.39),
        (1.76, -5.45, 0.16),
        (2.22, -5.05, 0.22),
        (2.58, -4.68, 0.34),
    ]
    kit.add_curved_vein_polyline(ctx.scene, "SGK_mooring_rope", rope_pts, 0.038, 0.038, ctx.mats["rope"], g, sides=6, uv_scale=0.8)

    # Máng tôi thép bằng đá (1,85 × 0,95 × 0,84 m) khoét lòng chứa nước
    tx, ty, tz = TROUGH_POS
    tg = group(ctx, "SGK_quench_trough", g)
    box(ctx, "SGK_trough_base", (0, 0, 0.17), (1.88, 0.98, 0.34), "stone_retaining", tg, bevel=0.022)
    box(ctx, "SGK_trough_wall_F", (0, -0.40, 0.56), (1.84, 0.15, 0.54), "flagstone", tg, bevel=0.016)
    box(ctx, "SGK_trough_wall_B", (0, 0.40, 0.56), (1.84, 0.15, 0.54), "flagstone", tg, bevel=0.016)
    box(ctx, "SGK_trough_wall_L", (-0.84, 0, 0.56), (0.15, 0.68, 0.54), "flagstone", tg, bevel=0.016)
    box(ctx, "SGK_trough_wall_R", (0.84, 0, 0.56), (0.15, 0.68, 0.54), "flagstone", tg, bevel=0.016)
    box(ctx, "SGK_trough_water", (0, 0, 0.60), (1.54, 0.66, 0.18), "river_water", tg, bevel=0.01)
    tg.location = (tx, ty, tz)

    return g


# ---------------- 2. Hai Lán Xưởng Rèn Tách 2 Cánh Ôm Thân Me + Mái Tranh Hiên Cao ----------------

ROOF_PIVOT = Vector((-1.2, 1.2, 5.48))


def _build_procedural_thatch_roof_l(ctx: Ctx, name: str, mat_thatch: str = "thatch") -> bpy.types.Object:
    """Fallback mái tranh 2 cánh tách riêng ôm 2 bên thân cây me, z_eave = 5.48 m (~3.68 m trên sân)."""
    inv_rot = Matrix.Rotation(-CAM_FACING_RZ, 4, "Z")
    bm = bmesh.new()

    def add_gable_wing(cx: float, cy: float, length: float, span: float, z_eave: float, ridge_h: float, along_y: bool):
        n_seg = 10
        half_s = span * 0.5
        for i in range(n_seg):
            u0 = -0.5 + i / n_seg
            u1 = -0.5 + (i + 1) / n_seg
            sag0 = -0.04 * math.sin((i / n_seg) * math.pi)
            sag1 = -0.04 * math.sin(((i + 1) / n_seg) * math.pi)
            for sgn in (-1, 1):
                if along_y:
                    p00 = Vector((cx, cy + u0 * length, z_eave + ridge_h + sag0))
                    p10 = Vector((cx, cy + u1 * length, z_eave + ridge_h + sag1))
                    p11 = Vector((cx + sgn * half_s, cy + u1 * length, z_eave + sag1))
                    p01 = Vector((cx + sgn * half_s, cy + u0 * length, z_eave + sag0))
                else:
                    p00 = Vector((cx + u0 * length, cy, z_eave + ridge_h + sag0))
                    p10 = Vector((cx + u1 * length, cy, z_eave + ridge_h + sag1))
                    p11 = Vector((cx + u1 * length, cy + sgn * half_s, z_eave + sag1))
                    p01 = Vector((cx + u0 * length, cy + sgn * half_s, z_eave + sag0))
                pts = [p00, p10, p11, p01] if sgn > 0 else [p01, p11, p10, p00]
                v_top = [bm.verts.new((inv_rot @ (p + Vector((0, 0, 0.22)) - ROOF_PIVOT))) for p in pts]
                v_bot = [bm.verts.new((inv_rot @ (p - ROOF_PIVOT))) for p in pts]
                bm.faces.new(v_top)
                bm.faces.new(list(reversed(v_bot)))
                for k in range(4):
                    kn = (k + 1) % 4
                    bm.faces.new([v_top[k], v_bot[k], v_bot[kn], v_top[kn]])

    add_gable_wing(-6.35, -1.20, 8.05, 4.30, 5.48, 1.26, along_y=True)
    add_gable_wing(3.72, 4.42, 8.20, 4.25, 5.48, 1.26, along_y=False)
    add_gable_wing(-2.35, 4.75, 4.10, 3.15, 5.46, 0.98, along_y=False)

    return _finish(ctx, bm, name, mat_thatch, None, uv_scale=0.35, smooth=False)


def _build_split_trellis_thatch_roof(
    ctx: Ctx,
    roof_glb: Path,
    name: str,
    roof_mat_override: str | None = None,
) -> bpy.types.Object:
    """Trích xuất cánh mái đầu hồi chuẩn từ `e4a_thatch_roof.glb` và bố trí thành 2 cánh mái cao thoáng
    (`z_eave = 5.48 m`, tức ~3.68 m trên mặt sân) ôm hai bên thân cây me, lộ trọn 100% mặt tiền xưởng rèn & đe."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(roof_glb))
    new_objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new_objs if o.type == "MESH"]
    if not meshes:
        return _build_procedural_thatch_roof_l(ctx, name, mat_thatch=roof_mat_override or "thatch")

    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    src = bpy.context.view_layer.objects.active
    bpy.context.view_layer.update()
    src.data.transform(src.matrix_world)
    src.parent = None
    src.matrix_world = Matrix.Identity(4)
    src.rotation_mode = "XYZ"
    for o in new_objs:
        if o is not src:
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(src.users_collection):
        c.objects.unlink(src)
    ctx.scene.collection.objects.link(src)

    _drop_small_islands(src.data, 0.10)
    if len(src.data.polygons) > 22_000:
        mod = src.modifiers.new("decimate", "DECIMATE")
        mod.ratio = 22_000 / len(src.data.polygons)
        me_dec = bpy.data.meshes.new_from_object(src.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        src.modifiers.clear()
        old_me, src.data = src.data, me_dec
        bpy.data.meshes.remove(old_me)

    # Cắt lấy phần cánh mái thẳng có vì kèo đầu hồi mở đẹp nhất (by <= -0.068, bx <= +0.222)
    bm_wing = bmesh.new()
    bm_wing.from_mesh(src.data)
    geom_all = list(bm_wing.verts) + list(bm_wing.edges) + list(bm_wing.faces)
    bmesh.ops.bisect_plane(
        bm_wing, geom=geom_all, plane_co=(0.0, -0.068, 0.0), plane_no=(0.0, 1.0, 0.0), clear_outer=True, use_snap_center=False
    )
    geom_rem = list(bm_wing.verts) + list(bm_wing.edges) + list(bm_wing.faces)
    bmesh.ops.bisect_plane(
        bm_wing, geom=geom_rem, plane_co=(0.222, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0), clear_outer=True, use_snap_center=False
    )
    dead_v = [v for v in bm_wing.verts if not v.link_faces]
    if dead_v:
        bmesh.ops.delete(bm_wing, geom=dead_v, context="VERTS")

    if len(bm_wing.faces) < 200:
        bm_wing.free()
        bpy.data.objects.remove(src, do_unlink=True)
        return _build_procedural_thatch_roof_l(ctx, name, mat_thatch=roof_mat_override or "thatch")

    xs = [v.co.x for v in bm_wing.verts]
    ys = [v.co.y for v in bm_wing.verts]
    zs = [v.co.z for v in bm_wing.verts]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    z_min, z_max = min(zs), max(zs)
    # Đỉnh nóc nằm tại khoảng x ≈ -0.140, hai mép hiên nằm ở x_min & x_max
    x_mid = 0.5 * (x_min + x_max)
    x_span = max(1e-4, x_max - x_min)
    y_mid = 0.5 * (y_min + y_max)
    y_span = max(1e-4, y_max - y_min)
    z_eave_raw = z_min + 0.06 * (z_max - z_min)
    z_span = max(1e-4, z_max - z_eave_raw)

    uv_src = bm_wing.loops.layers.uv.active
    bm_out = bmesh.new()
    uv_dst = bm_out.loops.layers.uv.new("UVMap") if uv_src is not None else None
    inv_rot = Matrix.Rotation(-CAM_FACING_RZ, 4, "Z")

    def append_wing_instance(map_fn):
        v_map = {}
        for v in bm_wing.verts:
            ux = (v.co.x - x_mid) / x_span       # [-0.5 .. +0.5] ngang vì kèo
            uy = (v.co.y - y_mid) / y_span       # [-0.5 .. +0.5] dọc sống nóc (-0.5 là đầu hồi mở)
            uz = (v.co.z - z_eave_raw) / z_span  # 0 tại hiên, 1 tại đỉnh nóc
            pw = map_fn(ux, uy, uz)
            v_map[v] = bm_out.verts.new(inv_rot @ (pw - ROOF_PIVOT))
        for f in bm_wing.faces:
            try:
                nf = bm_out.faces.new([v_map[v] for v in f.verts])
            except ValueError:
                continue
            nf.smooth = f.smooth
            nf.material_index = f.material_index
            if uv_src is not None and uv_dst is not None:
                for l_src, l_dst in zip(f.loops, nf.loops):
                    l_dst[uv_dst].uv = l_src[uv_src].uv.copy()

    # 1. Cánh mái lán trái: che đúng lán trái (x ∈ [-8.55, -4.18], y ∈ [-5.28, +2.72]), đầu hồi mở hướng -Y (y = -5.28),
    #    z_eave = 5.48 m (~3.68 m trên sân Z_COURT), dốc thoải cao 1.28 m (đỉnh z = 6.76 m)
    append_wing_instance(
        lambda ux, uy, uz: Vector((-6.36 + ux * 4.38, -1.28 + uy * 8.00, 5.48 + uz * 1.28))
    )

    # 2. Cánh mái lán phải: tách sang phải thân cây me (x ∈ [-0.38, +7.84], y ∈ [+2.28, +6.58]),
    #    xoay +90° (det = +1 giữ nguyên pháp tuyến) đưa đầu hồi mở (uy = -0.5) ra mặt phải x = +7.84!
    append_wing_instance(
        lambda ux, uy, uz: Vector((3.73 - uy * 8.22, 4.43 + ux * 4.30, 5.48 + uz * 1.28))
    )

    # 3. Mảnh mái lùi khuất phía SAU thân cây me (y ∈ [+3.45, +6.25], x ∈ [-4.45, -0.25]) nối kín hậu lán
    #    mà KHÔNG HỀ chồm ra phía trước thân me hay che đe rèn!
    append_wing_instance(
        lambda ux, uy, uz: Vector((-2.35 - uy * 4.20, 4.85 + ux * 2.85, 5.46 + uz * 1.02))
    )

    bm_wing.free()
    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces)
    out_me = bpy.data.meshes.new(name)
    bm_out.to_mesh(out_me)
    bm_out.free()

    old_data = src.data
    src.data = out_me
    bpy.data.meshes.remove(old_data)
    src.name = name
    src.data.name = name

    if roof_mat_override is not None:
        kit.apply_box_uv_and_mat(src, ctx.mats[roof_mat_override], uv_scale=0.38)
    else:
        slots = list(src.data.materials)
        if not slots or any(s is None for s in slots):
            kit.apply_box_uv_and_mat(src, ctx.mats["thatch"], uv_scale=0.38)
        else:
            for m in slots:
                if not m.use_nodes:
                    continue
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        n.inputs["Metallic"].default_value = 0.0
                        n.inputs["Roughness"].default_value = max(n.inputs["Roughness"].default_value, 0.76)
    return src


def build_forge_sheds(
    ctx: Ctx,
    parent,
    wall_mat: str = "mud_wall",
    post_mat: str = "timber",
    roof_mat_override: str | None = None,
) -> bpy.types.Object:
    """2 lán xưởng rèn chữ L cao thoáng (`z_eave ≈ 3.68 m` trên sân), tách ôm 2 bên thân me + Mái tranh (`SGK_thatch_roof`)."""
    g = group(ctx, "SGK_sheds_grp", parent)
    z_top = Z_SHED_FLOOR + SHED_WALL_H  # 1.96 + 3.60 = 5.56 m
    z_mid = Z_SHED_FLOOR + SHED_WALL_H * 0.5

    # --- Lán Trái (x = -8.30..-4.45, y = -5.10..+2.55) ---
    sh_l = group(ctx, "SGK_shed_left", g)
    box(ctx, "SGK_shed_L_plinth", (-6.38, -1.28, Z_COURT + 0.08), (3.90, 7.65, 0.16), "flagstone", sh_l, bevel=0.02)
    box(ctx, "SGK_shed_L_wall_back", (-8.15, -1.28, z_mid), (0.24, 7.50, SHED_WALL_H), wall_mat, sh_l, bevel=0.02)
    box(ctx, "SGK_shed_L_wall_rear", (-6.38, 2.42, z_mid), (3.65, 0.24, SHED_WALL_H), wall_mat, sh_l, bevel=0.02)

    # Vệt nứt vữa đất sét tự nhiên trên tường lán (chỉ ở bản Real)
    if wall_mat == "mud_wall":
        for ci, (cy, cz, clen, crot) in enumerate((
            (-3.8, 3.9, 1.05, 0.35),
            (-1.9, 4.3, 0.90, -0.42),
            (0.6, 3.7, 1.10, 0.28),
        )):
            box(ctx, f"SGK_mud_crack_L_{ci}", (-8.01, cy, cz), (0.03, 0.04, clen), "mud_crack", sh_l, rot=(crot, 0.0, 0.0))

    l_ys = (-4.95, -2.48, -0.02, 2.38)
    for yi in l_ys:
        for xi in (-8.00, -4.60):
            box(ctx, f"SGK_shed_L_pad_{int(xi*10)}_{int(yi*10)}", (xi, yi, Z_SHED_FLOOR + 0.07), (0.40, 0.40, 0.14), "stone_retaining", sh_l, bevel=0.015)
            box(ctx, f"SGK_shed_L_post_{int(xi*10)}_{int(yi*10)}", (xi, yi, z_mid), (0.23, 0.23, SHED_WALL_H), post_mat, sh_l, bevel=0.015)
        # Xà ngang & ke chống chéo (knee-braces) đỡ hiên cao đúng concept
        box(ctx, f"SGK_shed_L_tie_{int(yi*10)}", (-6.30, yi, z_top - 0.08), (3.62, 0.18, 0.18), post_mat, sh_l, bevel=0.012)
        if yi < 2.2:
            box(ctx, f"SGK_shed_L_braceF_{int(yi*10)}", (-4.60, yi + 0.36, z_top - 0.44), (0.14, 0.14, 0.92), post_mat, sh_l, rot=(-0.72, 0.0, 0.0), bevel=0.01)
        if yi > -4.8:
            box(ctx, f"SGK_shed_L_braceB_{int(yi*10)}", (-4.60, yi - 0.36, z_top - 0.44), (0.14, 0.14, 0.92), post_mat, sh_l, rot=(0.72, 0.0, 0.0), bevel=0.01)
    # Trụ chống đỉnh kèo đầu hồi trước-trái (king-post truss)
    box(ctx, "SGK_shed_L_kingpost", (-6.36, -4.95, z_top + 0.52), (0.18, 0.18, 1.08), post_mat, sh_l, bevel=0.01)
    box(ctx, "SGK_shed_L_plate_F", (-4.60, -1.28, z_top - 0.04), (0.24, 7.65, 0.20), post_mat, sh_l, bevel=0.015)

    # --- Lán Phải (x = -0.25..+7.65, y = +2.55..+6.25, tách thoáng bên phải thân cây me) ---
    sh_r = group(ctx, "SGK_shed_right", g)
    box(ctx, "SGK_shed_R_plinth", (3.70, 4.40, Z_COURT + 0.08), (7.95, 3.75, 0.16), "flagstone", sh_r, bevel=0.02)
    box(ctx, "SGK_shed_R_wall_back", (3.70, 6.12, z_mid), (7.80, 0.24, SHED_WALL_H), wall_mat, sh_r, bevel=0.02)
    box(ctx, "SGK_shed_R_wall_end", (7.52, 4.40, z_mid), (0.24, 3.55, SHED_WALL_H), wall_mat, sh_r, bevel=0.02)
    # Hậu tường góc lùi sâu phía sau thân cây me (y = +6.12, x = -4.55..-0.20)
    box(ctx, "SGK_shed_corner_rear_A", (-2.38, 6.12, z_mid - 0.05), (4.45, 0.24, SHED_WALL_H - 0.10), wall_mat, sh_r, bevel=0.02)
    box(ctx, "SGK_shed_corner_rear_B", (-4.55, 4.30, z_mid - 0.05), (0.24, 3.65, SHED_WALL_H - 0.10), wall_mat, sh_r, bevel=0.02)

    if wall_mat == "mud_wall":
        for ci, (cx, cz, clen, crot) in enumerate((
            (1.2, 4.0, 1.00, -0.32),
            (3.8, 4.2, 0.95, 0.38),
            (6.2, 3.8, 1.05, -0.28),
        )):
            box(ctx, f"SGK_mud_crack_R_{ci}", (cx, 5.98, cz), (0.04, 0.03, clen), "mud_crack", sh_r, rot=(0.0, crot, 0.0))

    r_xs = (-0.10, 2.42, 4.95, 7.45)
    for xi in r_xs:
        for yi in (2.70, 5.98):
            box(ctx, f"SGK_shed_R_pad_{int(xi*10)}_{int(yi*10)}", (xi, yi, Z_SHED_FLOOR + 0.07), (0.40, 0.40, 0.14), "stone_retaining", sh_r, bevel=0.015)
            box(ctx, f"SGK_shed_R_post_{int(xi*10)}_{int(yi*10)}", (xi, yi, z_mid), (0.23, 0.23, SHED_WALL_H), post_mat, sh_r, bevel=0.015)
        box(ctx, f"SGK_shed_R_tie_{int(xi*10)}", (xi, 4.34, z_top - 0.08), (0.18, 3.52, 0.18), post_mat, sh_r, bevel=0.012)
        if xi < 7.3:
            box(ctx, f"SGK_shed_R_braceR_{int(xi*10)}", (xi + 0.36, 2.70, z_top - 0.44), (0.14, 0.14, 0.92), post_mat, sh_r, rot=(0.0, 0.72, 0.0), bevel=0.01)
        if xi > 0.0:
            box(ctx, f"SGK_shed_R_braceL_{int(xi*10)}", (xi - 0.36, 2.70, z_top - 0.44), (0.14, 0.14, 0.92), post_mat, sh_r, rot=(0.0, -0.72, 0.0), bevel=0.01)
    box(ctx, "SGK_shed_R_kingpost", (7.45, 4.42, z_top + 0.52), (0.18, 0.18, 1.08), post_mat, sh_r, bevel=0.01)
    box(ctx, "SGK_shed_R_plate_F", (3.70, 2.70, z_top - 0.04), (7.85, 0.24, 0.20), post_mat, sh_r, bevel=0.015)

    # Mái tranh tách 2 cánh từ TRELLIS `e4a_thatch_roof.glb` (hoặc procedural fallback)
    roof_glb = find_sculpt_path(ctx, ("e4a_thatch_roof.glb", "e4a_thatch_roof_ref.glb", "thatch_roof.glb"))
    if roof_glb is not None:
        roof_ob = _build_split_trellis_thatch_roof(ctx, roof_glb, "SGK_thatch_roof", roof_mat_override=roof_mat_override)
    else:
        roof_ob = _build_procedural_thatch_roof_l(ctx, "SGK_thatch_roof", mat_thatch=roof_mat_override or "thatch")

    roof_ob.rotation_mode = "XYZ"
    roof_ob.location = ROOF_PIVOT
    roof_ob.rotation_euler = (0.0, 0.0, CAM_FACING_RZ)
    roof_ob.parent = g
    return g


# ---------------- 3. Đe Sắt Phóng Lớn ~1.5×, Lò Ukku Phóng Lớn ~1.45× & Đạo Cụ Rèn ----------------

def _build_procedural_anvil_stump(ctx: Ctx, name: str) -> bpy.types.Object:
    """Đe sắt rèn phóng lớn ~1.5× trên gốc cây cụt rễ bạnh (cao ~1.96 m, rộng ~2.15 m). KHÔNG HỘP SẮT DƯỚI ĐE."""
    bm = bmesh.new()
    n_seg, n_z = 24, 7
    rings = []
    for iz in range(n_z + 1):
        f = iz / n_z
        z = f * 1.18
        base_r = 0.62 + 0.52 * ((1.0 - f) ** 2.2)
        row = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            flare = 1.0 + 0.30 * ((1.0 - f) ** 1.8) * max(0.0, math.cos(a * 6.0))
            row.append(bm.verts.new((base_r * flare * math.cos(a), base_r * flare * math.sin(a), z)))
        rings.append(row)
    for iz in range(n_z):
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new([rings[iz][k], rings[iz][kn], rings[iz + 1][kn], rings[iz + 1][k]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    stump_faces = len(bm.faces)

    def add_box_bm(cx, cy, cz, sx, sy, sz):
        res = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=res["verts"])
        bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=res["verts"])

    add_box_bm(0.0, 0.0, 1.30, 0.78, 0.50, 0.24)
    add_box_bm(0.0, 0.0, 1.56, 0.50, 0.34, 0.28)
    add_box_bm(0.09, 0.0, 1.82, 1.08, 0.42, 0.24)
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.18, radius2=0.03, depth=0.66,
        matrix=Matrix.Translation((-0.72, 0.0, 1.82)) @ Matrix.Rotation(-math.pi / 2, 4, "Y"),
    )

    obj = _finish(ctx, bm, name, "stump_wood", None, uv_scale=0.45, smooth=False)
    obj.data.materials.append(ctx.mats["forged_iron"])
    for idx_f, poly in enumerate(obj.data.polygons):
        if idx_f >= stump_faces:
            poly.material_index = 1
    return obj


def _build_procedural_weapon_rack(ctx: Ctx, name: str) -> bpy.types.Object:
    """Giá gỗ chữ A cắm gươm cong & giáo sắt, mặt trước hướng -Y."""
    bm = bmesh.new()

    def add_bar(p0: Vector, p1: Vector, rad: float):
        d = p1 - p0
        length = d.length
        if length < 1e-4:
            return
        mid = (p0 + p1) * 0.5
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=rad, radius2=rad, depth=length, matrix=Matrix.Translation(mid) @ rot)

    for sx in (-0.74, 0.74):
        add_bar(Vector((sx, -0.36, 0.0)), Vector((sx, 0.0, 1.68)), 0.045)
        add_bar(Vector((sx, 0.36, 0.0)), Vector((sx, 0.0, 1.68)), 0.045)
        add_bar(Vector((sx, -0.32, 0.16)), Vector((sx, 0.32, 0.16)), 0.04)
    for hz, hy in ((0.24, -0.28), (0.76, -0.18), (1.24, -0.09), (1.58, 0.0)):
        add_bar(Vector((-0.78, hy, hz)), Vector((0.78, hy, hz)), 0.04)
    wood_faces = len(bm.faces)

    for bx in (-0.52, -0.18, 0.18, 0.52):
        add_bar(Vector((bx, -0.24, 0.18)), Vector((bx + 0.04, -0.10, 1.42)), 0.026)
        add_bar(Vector((bx + 0.08, -0.02, 0.12)), Vector((bx + 0.06, 0.04, 2.28)), 0.020)

    obj = _finish(ctx, bm, name, "timber", None, uv_scale=0.5, smooth=False)
    obj.data.materials.append(ctx.mats["wootz_blade"])
    for idx_f, poly in enumerate(obj.data.polygons):
        if idx_f >= wood_faces:
            poly.material_index = 1
    return obj


def _build_ukku_dome_mesh(
    ctx: Ctx,
    name: str,
    dome_mat: str,
    parent,
    cut_crucible_bay: bool = False,
) -> bpy.types.Object:
    """Vòm lò Ukku phóng lớn ~1.45× (Ø 2.84 m, cao 2.74 m). Nếu `cut_crucible_bay=True` (bản Mech),
    khoét hốc chữ nhật sườn phải-trước để lộ trọn chồng đĩa nồi nấu xoay."""
    profile = [
        (1.42, 0.24),
        (1.40, 0.72),
        (1.30, 1.24),
        (1.08, 1.74),
        (0.76, 2.16),
        (0.44, 2.48),
        (0.34, 2.72),
        (0.20, 2.72),
        (0.20, 2.42),
    ]
    n_seg = 40
    bm = bmesh.new()
    # Khoang mở bên phải-trước bản Mech nằm quanh góc -42° (hướng thẳng ra camera (+X, -Y))
    # từ z = 0.24 .. 1.62 m (ring 0..3)
    def in_cutout(seg_i: int, ring_i: int) -> bool:
        if not cut_crucible_bay:
            return False
        ang_deg = (seg_i / n_seg) * 360.0
        if ang_deg > 180.0:
            ang_deg -= 360.0
        return (-68.0 <= ang_deg <= -14.0) and (ring_i < 3)

    rings = []
    for r, z in profile:
        row = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            row.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(row)

    for ri in range(len(profile) - 1):
        for k in range(n_seg):
            if in_cutout(k, ri):
                continue
            kn = (k + 1) % n_seg
            bm.faces.new([rings[ri][k], rings[ri + 1][k], rings[ri + 1][kn], rings[ri][kn]])

    if cut_crucible_bay:
        # Tạo vách dày khoang trong tối phía sau chồng nồi nấu để không hở mặt trái vòm mỏng
        geom_solid = bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.10)
        _ = geom_solid
    else:
        c_bot = bm.verts.new((0.0, 0.0, 0.24))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new([rings[0][kn], rings[0][k], c_bot])

    dead = [v for v in bm.verts if not v.link_faces]
    if dead:
        bmesh.ops.delete(bm, geom=dead, context="VERTS")
    return _finish(ctx, bm, name, dome_mat, parent, uv_scale=0.50, smooth=True)


def build_furnace_anvil_and_props(
    ctx: Ctx,
    parent,
    dome_mat: str = "clay_dome",
    cut_crucible_bay: bool = False,
) -> bpy.types.Object:
    """Đe sắt phóng lớn ~1.5× trên gốc cây, Lò Ukku phóng lớn ~1.45×, 4 giá binh khí, 10 dụng cụ tường, 14 vò đất, 3 ghế gỗ."""
    g = group(ctx, "SGK_forge_props_grp", parent)

    # 1. Đe sắt phóng lớn ~1.5× trên gốc cây cụt rễ bạnh (cao ~1.98 m, rộng ~2.22 m; TUYỆT ĐỐI KHÔNG HỘP SẮT KÍN DƯỚI CHÂN ĐE)
    anvil_glb = find_sculpt_path(ctx, ("e4a_anvil_stump.glb", "e4a_anvil_stump_ref.glb", "anvil_stump.glb"))
    if anvil_glb is not None:
        anvil_ob = import_sculpt(
            ctx, anvil_glb, "SGK_anvil_stump", decimate=0.38,
            height=1.98, width=2.22, depth=2.12, max_faces=42_000, min_roughness=0.58,
        )
    else:
        anvil_ob = _build_procedural_anvil_stump(ctx, "SGK_anvil_stump")
    anvil_ob.rotation_mode = "XYZ"
    anvil_ob.location = ANVIL_POS
    anvil_ob.rotation_euler = (0.0, 0.0, CAM_FACING_RZ)
    anvil_ob.parent = g

    # 2. Lò nồi kín Ukku phóng lớn ~1.45× (vòm Ø 2,84 m, cao 2,74 m trên vành gạch đỏ Ø 4,36 m)
    fx, fy, fz = FURNACE_POS
    fg = group(ctx, "SGK_ukku_furnace", g)
    prism(ctx, "SGK_furnace_brick_pad", 36, 2.18, 0.0, 0.24, "brick_hearth", fg, bevel=0.025)
    # Vành gạch đỏ xếp nổi quanh mép bệ lò đúng concept
    for bi in range(24):
        ba = 2.0 * math.pi * bi / 24.0
        box(
            ctx, f"SGK_hearth_rim_brick_{bi}",
            (2.04 * math.cos(ba), 2.04 * math.sin(ba), 0.14),
            (0.28, 0.48, 0.28),
            "brick_hearth" if bi % 3 else "terracotta",
            fg, rot=(0.0, 0.0, ba), bevel=0.02,
        )

    _build_ukku_dome_mesh(ctx, "SGK_furnace_dome", dome_mat, fg, cut_crucible_bay=cut_crucible_bay)

    # Mảng gạch đỏ lộ thiên trên thân vòm đất sườn phải-trước (chỉ bản Real, bám sát 1:1 concept)
    if not cut_crucible_bay:
        for row_i in range(4):
            zz = 0.46 + row_i * 0.20
            r_row = 1.38 - row_i * 0.045
            for col_i in range(4):
                ang = math.radians(-54.0 + col_i * 11.5 + (row_i % 2) * 5.5)
                box(
                    ctx, f"SGK_furnace_brick_patch_{row_i}_{col_i}",
                    (r_row * math.cos(ang), r_row * math.sin(ang), zz),
                    (0.14, 0.25, 0.14),
                    "brick_hearth", fg, rot=(0.0, -0.10, ang), bevel=0.015,
                )

    # Cửa lửa vòm gạch đỏ quay rõ hướng trước-trái (`ang = -104°`, nhìn thẳng sang phía cầu thang/máng tôi như concept)
    mouth_ang = math.radians(-104.0)
    mouth_rz = mouth_ang + math.pi * 0.5
    ux, uy = math.cos(mouth_ang), math.sin(mouth_ang)
    tx_m, ty_m = -uy, ux
    # Hai trụ gạch đỏ + vòm cuốn gạch đỏ quanh miệng lò
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        box(
            ctx, f"SGK_furnace_mouth_jamb_{tag}",
            (1.30 * ux + sgn * 0.50 * tx_m, 1.30 * uy + sgn * 0.50 * ty_m, 0.68),
            (0.26, 0.42, 0.90), "brick_hearth", fg, rot=(0.0, 0.0, mouth_rz), bevel=0.02,
        )
    box(
        ctx, "SGK_furnace_mouth_frame",
        (1.30 * ux, 1.30 * uy, 1.18),
        (1.16, 0.44, 0.28), "brick_hearth", fg, rot=(0.0, 0.0, mouth_rz), bevel=0.02,
    )
    # Hốc tối lòng lò + khối lửa than rực hồng (emission = 0.48 <= 0.50)
    box(
        ctx, "SGK_furnace_hearth_cavity",
        (0.92 * ux, 0.92 * uy, 0.68),
        (0.84, 0.55, 0.88), "hearth_dark", fg, rot=(0.0, 0.0, mouth_rz), bevel=0.02,
    )
    box(
        ctx, "SGK_furnace_fire_core",
        (1.06 * ux, 1.06 * uy, 0.64),
        (0.74, 0.38, 0.76), "forge_fire", fg, rot=(0.0, 0.0, mouth_rz), bevel=0.04,
    )
    # Nắp cửa lò dựng nghiêng bên trái miệng lửa + kìm, búa, ống thổi trên vành gạch đỏ
    box(
        ctx, "SGK_furnace_door_slab",
        (1.22 * ux - 0.88 * tx_m, 1.22 * uy - 0.88 * ty_m, 0.72),
        (0.64, 0.16, 0.98), dome_mat, fg, rot=(0.18, 0.0, mouth_rz + 0.38), bevel=0.025,
    )
    box(ctx, "SGK_hearth_tongs", (0.85, -1.68, 0.28), (1.28, 0.09, 0.06), "forged_iron", fg, rot=(0, 0, 0.45))
    box(ctx, "SGK_hearth_hammer", (1.58, -1.18, 0.30), (0.75, 0.20, 0.15), "forged_iron", fg, rot=(0, 0, -0.35))
    fg.location = (fx, fy, fz)

    # 3. 4 Giá binh khí (`SGK_weapon_rack_0..3`: 2 ở lán trái quay +X, 2 ở lán phải quay -Y, lộ trọn 100% dưới hiên cao)
    rack_glb = find_sculpt_path(ctx, ("e4a_weapon_rack.glb", "e4a_weapon_rack_ref.glb", "weapon_rack.glb"))
    if rack_glb is not None:
        rack_src = import_sculpt(ctx, rack_glb, "SGK_weapon_rack_0", decimate=0.32, height=2.35, width=1.72, max_faces=15_000, min_roughness=0.42)
    else:
        rack_src = _build_procedural_weapon_rack(ctx, "SGK_weapon_rack_0")

    rack_placements = (
        (-7.42, -3.55, Z_SHED_FLOOR, math.radians(90.0)),   # Lán trái 1 -> hướng +X
        (-7.42, -1.05, Z_SHED_FLOOR, math.radians(90.0)),   # Lán trái 2 -> hướng +X
        (2.05, 5.42, Z_SHED_FLOOR, math.radians(0.0)),      # Lán phải 1 -> hướng -Y
        (5.05, 5.42, Z_SHED_FLOOR, math.radians(0.0)),      # Lán phải 2 -> hướng -Y
    )
    for ri, (rx, ry, rz_pos, rz_rot) in enumerate(rack_placements):
        ob = rack_src if ri == 0 else rack_src.copy()
        if ri > 0:
            ob.name = f"SGK_weapon_rack_{ri}"
            ctx.scene.collection.objects.link(ob)
        ob.rotation_mode = "XYZ"
        ob.location = (rx, ry, rz_pos)
        ob.rotation_euler = (0.0, 0.0, rz_rot)
        ob.parent = g

    # 2 đe phụ nhỏ trên đôn gỗ trong lòng 2 lán đúng concept
    for sai, (sax, say) in enumerate(((-5.85, -2.25), (6.15, 3.85))):
        lathe(ctx, f"SGK_side_anvil_block_{sai}", [(0.0, 0.0), (0.30, 0.0), (0.27, 0.62), (0.0, 0.62)], "stump_wood", g, segments=14, location=(sax, say, Z_SHED_FLOOR))
        box(ctx, f"SGK_side_anvil_iron_{sai}", (sax, say, Z_SHED_FLOOR + 0.74), (0.58, 0.24, 0.24), "forged_iron", g, bevel=0.015)

    # 4. 10 Dụng cụ rèn treo tường (`SGK_wall_tool_0..9` — giữ đúng số lượng test_counts)
    for ti in range(10):
        if ti < 5:
            wx, wy, wz = -7.98, 0.35 + ti * 0.44, Z_SHED_FLOOR + 1.85
            wrot = (0.0, 0.0, math.pi / 2)
        else:
            wx, wy, wz = 0.05 + (ti - 5) * 0.44, 5.96, Z_SHED_FLOOR + 1.85
            wrot = (0.0, 0.0, 0.0)
        box(ctx, f"SGK_wall_tool_{ti}", (wx, wy, wz), (0.11, 0.06, 0.66 + (ti % 3) * 0.14), "forged_iron", g, rot=wrot, bevel=0.008)

    # 5. 14 Nồi / vò đất nung (`SGK_pot_0..13` — giữ đúng số lượng 14, không nhắc nồi số 7 bọc sáp)
    pot_locs = (
        (-7.55, -4.55, Z_SHED_FLOOR, 1.15),
        (-7.00, -4.75, Z_SHED_FLOOR, 0.88),
        (-8.05, -5.55, Z_COURT + 0.06, 0.92),
        (-5.55, 1.85, Z_SHED_FLOOR, 1.22),
        (-4.95, 2.05, Z_SHED_FLOOR, 1.00),
        (-3.65, 2.55, Z_COURT + 0.06, 1.18),
        (0.15, -3.18, Z_LANDING + 0.25, 1.05),
        (2.05, -1.65, Z_COURT + 0.24, 0.78),
        (4.65, -1.25, Z_COURT + 0.24, 0.74),
        (5.35, 2.95, Z_SHED_FLOOR, 0.95),
        (5.78, 3.15, Z_SHED_FLOOR, 0.78),
        (6.85, 3.35, Z_SHED_FLOOR, 1.02),
        (6.95, 5.15, Z_SHED_FLOOR, 1.12),
        (3.65, 5.55, Z_SHED_FLOOR, 0.92),
    )
    for pi, (px, py, pz, sc) in enumerate(pot_locs):
        lathe(
            ctx, f"SGK_pot_{pi}",
            [(0.0, 0.0), (0.17 * sc, 0.0), (0.29 * sc, 0.26 * sc), (0.23 * sc, 0.48 * sc), (0.15 * sc, 0.58 * sc), (0.18 * sc, 0.65 * sc), (0.0, 0.65 * sc)],
            "terracotta", g, segments=16, location=(px, py, pz),
        )

    # 6. 3 Khúc gỗ đẽo làm ghế / đôn phụ (`SGK_log_stool_0..2` — giữ đúng số lượng 3)
    stool_locs = (
        (-5.55, -3.25, Z_SHED_FLOOR),
        (-5.45, 0.65, Z_SHED_FLOOR),
        (4.35, 3.65, Z_SHED_FLOOR),
    )
    for si, (sx, sy, sz) in enumerate(stool_locs):
        lathe(
            ctx, f"SGK_log_stool_{si}",
            [(0.0, 0.0), (0.29, 0.0), (0.26, 0.58), (0.0, 0.58)],
            "stump_wood", g, segments=14, location=(sx, sy, sz),
        )

    return g


# ---------------- 4. Cây Me Cổ Thụ Thân Xoắn Lớn & Rễ Bạnh (`SGK_tamarind_tree`) ----------------

def _build_procedural_tamarind_tree(
    ctx: Ctx,
    name: str,
    mat_bark: str = "tamarind_bark",
    mat_leaf: str = "tamarind_leaf",
) -> bpy.types.Object:
    """Cây me cổ thụ thân xoắn to Ø ~2,2 m, rễ bạnh bò rộng, cao ~14,8 m, tán rộng Ø ~15,8 m."""
    bm = bmesh.new()

    def add_branch_tube(pts: list[Vector], r0: float, r1: float, sides: int = 10):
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
                flute = 1.0 + 0.16 * math.sin(a * 4.0 + f * 6.0)
                ring.append(bm.verts.new(p + (b1 * math.cos(a) + b2 * math.sin(a)) * (rad * flute)))
            rings.append(ring)
        for i in range(n_p - 1):
            for s in range(sides):
                sn = (s + 1) % sides
                bm.faces.new([rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]])
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    add_branch_tube([Vector((0.22 * math.sin(f * 3.0), -0.18 * math.cos(f * 2.5), f * 7.4)) for f in np.linspace(0, 1, 10)], 1.28, 0.72, sides=12)
    for r_i in range(9):
        ang = 2.0 * math.pi * r_i / 9.0
        r_pts = [Vector(((0.85 + 2.65 * f) * math.cos(ang), (0.85 + 2.65 * f) * math.sin(ang), 1.55 * ((1.0 - f) ** 1.65))) for f in np.linspace(0, 1, 7)]
        add_branch_tube(r_pts, 0.46, 0.10, sides=8)

    boughs = (
        (-4.2, -2.8, 11.2),
        (4.1, -2.7, 11.0),
        (-4.6, 2.2, 11.6),
        (4.5, 2.4, 11.4),
        (-1.8, 4.2, 12.2),
        (1.9, -4.1, 10.8),
        (0.0, 0.0, 12.8),
    )
    for bx, by, bz in boughs:
        b_pts = [Vector((bx * (f ** 1.15), by * (f ** 1.15), 4.8 + (bz - 4.8) * f + 0.55 * math.sin(f * math.pi))) for f in np.linspace(0, 1, 8)]
        add_branch_tube(b_pts, 0.54, 0.18, sides=8)

    bark_faces = len(bm.faces)

    foliage_pods = boughs + ((-5.0, -0.3, 10.0), (5.0, -0.2, 9.9))
    for fx, fy, fz in foliage_pods:
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=2.05)
        for v in res["verts"]:
            v.co.x = v.co.x * 1.20 + fx
            v.co.y = v.co.y * 1.20 + fy
            v.co.z = v.co.z * 0.65 + fz + 0.42

    obj = _finish(ctx, bm, name, mat_bark, None, uv_scale=0.35, smooth=True)
    obj.data.materials.append(ctx.mats[mat_leaf])
    for idx_f, poly in enumerate(obj.data.polygons):
        if idx_f >= bark_faces:
            poly.material_index = 1
    return obj


def _split_trellis_tree_bark_to_bronze(tree_ob: bpy.types.Object, bronze_mat: bpy.types.Material) -> None:
    """Bản Mech: bọc đồng mờ ấm cho thân, rễ bạnh & cành lớn của `e4a_tamarind_tree.glb` dựa theo màu UV,
    giữ NGUYÊN tán lá xanh tự nhiên không bóng gương đúng concept Clockwork."""
    me = tree_ob.data
    if not me.materials or not me.uv_layers.active:
        return
    base_mat = me.materials[0]
    if base_mat is None or not base_mat.use_nodes:
        return
    # Đảm bảo lá cây tự nhiên ở slot 0 hoàn toàn mờ tự nhiên, không bóng gương
    img = None
    for nd in base_mat.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            nd.inputs["Metallic"].default_value = 0.0
            nd.inputs["Roughness"].default_value = 0.74
        elif nd.type == "TEX_IMAGE" and nd.image is not None and img is None:
            img = nd.image

    me.materials.append(bronze_mat)
    bronze_slot = len(me.materials) - 1

    w = h = 0
    px = None
    if img is not None and img.size[0] > 0 and img.size[1] > 0:
        w, h = img.size[0], img.size[1]
        px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))

    uv_data = me.uv_layers.active.data
    verts = me.vertices
    for poly in me.polygons:
        cz = sum(verts[vi].co.z for vi in poly.vertices) / len(poly.vertices)
        cr = math.hypot(
            sum(verts[vi].co.x for vi in poly.vertices) / len(poly.vertices),
            sum(verts[vi].co.y for vi in poly.vertices) / len(poly.vertices),
        )
        # Thân chính & rễ bạnh (cz < 4.6 m) luôn bọc đồng
        if cz < 4.6:
            poly.material_index = bronze_slot
            continue
        if px is not None:
            u = sum(uv_data[li].uv.x for li in poly.loop_indices) / len(poly.loop_indices)
            v = sum(uv_data[li].uv.y for li in poly.loop_indices) / len(poly.loop_indices)
            ix = min(w - 1, max(0, int((u % 1.0) * w)))
            iy = min(h - 1, max(0, int((v % 1.0) * h)))
            r_c, g_c, b_c = float(px[iy, ix, 0]), float(px[iy, ix, 1]), float(px[iy, ix, 2])
            # Tán lá có kênh Green trội hơn Red & Blue rõ rệt -> giữ slot 0 lá xanh mờ
            is_leaf = (g_c > r_c * 1.05 and g_c > b_c * 1.12)
            if not is_leaf and (cz < 9.2 or cr < 3.6):
                poly.material_index = bronze_slot
        elif cz < 6.8 and cr < 2.8:
            poly.material_index = bronze_slot


def build_tamarind_tree(
    ctx: Ctx,
    parent,
    bark_mat_override: str | None = None,
) -> bpy.types.Object:
    """Cây me cổ thụ đặt tại góc chữ L `(-1.85, 2.05, 1.80)`, thân xoắn to & rễ bạnh vươn rộng, tán Ø ~15,8 m."""
    g = group(ctx, "SGK_tamarind_grp", parent)
    tree_glb = find_sculpt_path(ctx, ("e4a_tamarind_tree.glb", "e4a_tamarind_tree_ref.glb", "tamarind_tree.glb"))
    if tree_glb is not None:
        # Luôn giữ texture lá tự nhiên khi nạp (`override_mat=None`), sau đó nở to thân + rễ bạnh
        tree_ob = import_sculpt(
            ctx, tree_glb, "SGK_tamarind_tree", decimate=0.40,
            height=15.0, width=15.8, depth=15.4, override_mat=None, max_faces=140_000, min_roughness=0.70,
        )
        # Phình to thân xoắn chính (~1.42×) và rễ bạnh (~1.68×) ở tầng dưới z < 7.4 m mà không vượt AABB tán trên
        for v in tree_ob.data.vertices:
            if v.co.z < 7.4:
                tz = max(0.0, min(1.0, 1.0 - v.co.z / 7.4))
                flare = 1.0 + 0.68 * (tz ** 1.32)
                v.co.x *= flare
                v.co.y *= flare
        tree_ob.data.update()
        if bark_mat_override is not None and bark_mat_override in ctx.mats:
            _split_trellis_tree_bark_to_bronze(tree_ob, ctx.mats[bark_mat_override])
    else:
        tree_ob = _build_procedural_tamarind_tree(ctx, "SGK_tamarind_tree", mat_bark=bark_mat_override or "tamarind_bark")

    tree_ob.rotation_mode = "XYZ"
    tree_ob.location = TREE_POS
    tree_ob.rotation_euler = (0.0, 0.0, CAM_FACING_RZ)
    tree_ob.parent = g
    return g
