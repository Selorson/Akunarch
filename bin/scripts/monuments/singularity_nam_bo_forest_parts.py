"""
Bộ hàm dựng Đại Thụ Dầu Rái, Lòng Hang Vách Đá & Suối 7 Phiến Đá Sừng Nam Bộ
(E2 `singularity-nam-bo-forest`) — dùng chung cho BẢN THẬT (`monuments/assemble_singularity_nam_bo_forest.py`)
và BẢN CƠ KHÍ (`clockwork/singularity_nam_bo_forest_mechanism_parts.py`).

Nguồn: `docs/p_all/wave2_design.md` (mục E2, 0,05 m/px) & `concept_house_e2_nambo_wild_cavern_{real,clockwork}_hero.jpg`.
Đơn vị mét, Blender Z-up, tâm sa bàn tại gốc (44 × 34 m, x ∈ [-22, +22], y ∈ [-17, +17]):
  - Camera sân khấu nhìn từ (+6.8, -7.6, +4.4) về gốc:
    + Góc tiền cảnh gần camera nhất: (+22, -17) — hồ suối ngọc bích vắt qua góc cắt trước.
    + Cạnh cắt trước-trái (y = -17, dài 44 m): lớp đất trầm tích bên trái + lòng suối & 7 phiến đá sừng bên phải.
    + Cạnh cắt trước-phải (x = +22, dài 34 m): lòng suối góc trước + lớp đất trầm tích & thảm dương xỉ bên phải.
    + Giữa-trái tiền cảnh (-4.2, -3.8): Đại thụ Dầu Rái cao 30 m, rễ bạnh Ø 9 m, tán Ø 20 m.
    + Giữa-phải hậu cảnh (+5.2, +0.8..+9.3): Vòm hang đá vôi rộng 12 m, cao 8 m, sâu 8 m, sàn phẳng + bậc đá + 14 nhũ đá
      (tuyệt đối KHÔNG dựng thêm nhà, KHÔNG nhân vật, KHÔNG thiên thạch theo Luật L4).
    + Hậu cảnh (y > +6): Vách đá vôi cao 18 m + 4 đỉnh núi đá vôi nền cao 28–32 m.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
MONUMENTS_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path(r"E:\Akunarch\bin\scripts\monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import _monument_builders as mb  # noqa: E402

SLUG = "singularity-nam-bo-forest"
PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-nam-bo-forest")
REAL_PARTS_DIR = PROJ_DIR / "parts"
CW_PARTS_DIR = PROJ_DIR / "clockwork" / "parts"

# ---------------- mốc kích thước bao (m) ----------------
HALF_X = 22.0              # Rộng sa bàn X = 44 m
HALF_Y = 17.0              # Sâu sa bàn Y = 34 m
Z_BASE_BOT = -4.0          # Đáy khối đất cắt lớp dày 4 m
Z_GROUND = 0.0             # Mặt đất chuẩn quanh bờ suối
Z_CLIFF_TOP = 18.0         # Đỉnh vách đá vôi sau & trái
CAVE_CENTER_X = 5.2        # Tâm ngang miệng hang
CAVE_MOUTH_Y = 0.8         # Mặt trước vòm hang
CAVE_WIDTH = 13.8          # Miệng hang rộng thoáng ~13,8 m không bị vách phải che
CAVE_HEIGHT = 9.2          # Vòm hang cao ~9,2 m lộ rõ nhũ đá / mũi khoan xoắn
CAVE_DEPTH = 8.8           # Lòng hang sâu ~8,8 m
Z_CAVE_FLOOR = 1.65        # Sàn hang phẳng cao hơn mặt suối (bậc đá dẫn xuống thác 1,2 m)
Z_UPPER_STREAM = 1.20      # Cao độ thềm thác bậc 1,2 m
TREE_POS = (-4.2, -3.8, 0.0)
CAM_AZ_RAD = math.radians(41.8)  # Góc xoay quanh +Z để mặt -Y nhìn thẳng về camera (+6.8, -7.6)

# 7 phiến đá sừng đen nhọn (cao 2,7–4,2 m) bắc qua suối tiền cảnh: (x, y, z, rz_deg, scale_len)
HORN_STONES_SPEC = (
    (-2.0, -12.4, -0.32, 34.0, 0.84),
    (0.9, -13.1, -0.35, 36.5, 0.96),
    (3.9, -13.6, -0.38, 39.0, 1.10),
    (7.0, -14.0, -0.40, 41.5, 1.28),
    (10.1, -14.2, -0.38, 44.0, 1.16),
    (13.1, -14.0, -0.35, 46.5, 1.02),
    (16.0, -13.6, -0.32, 48.5, 0.88),
)

# 14 nhũ đá trần hang lớn rõ rệt: (x, y, z_ceil, length, radius_top)
# 6 vị trí đầu (0..5) tương ứng 6 mũi khoan xoắn ở bản cơ khí; 8 vị trí sau (6..13) là nón tĩnh!
STALACTITES_SPEC = (
    # 6 vị trí chính giữa vòm hang cao thoáng
    (1.8, 2.5, 8.35, 3.10, 0.46),
    (3.5, 2.1, 8.75, 3.55, 0.50),
    (5.2, 1.9, 8.95, 4.10, 0.58),
    (6.9, 2.1, 8.75, 3.50, 0.50),
    (8.6, 2.5, 8.30, 3.05, 0.46),
    (5.2, 3.8, 8.65, 3.45, 0.50),
    # 8 nhũ đá phụ / nón tĩnh xen kẽ
    (0.4, 2.4, 7.45, 2.35, 0.35),
    (2.6, 3.7, 8.40, 2.50, 0.36),
    (4.2, 3.2, 8.75, 2.30, 0.33),
    (6.2, 3.2, 8.75, 2.35, 0.34),
    (7.8, 3.7, 8.35, 2.45, 0.36),
    (10.0, 2.5, 7.35, 2.30, 0.34),
    (3.7, 5.0, 8.15, 2.15, 0.32),
    (6.7, 5.0, 8.15, 2.20, 0.32),
)

# 4 đỉnh núi đá vôi hậu cảnh (cao 28–32 m): (x, y, z_base, sx, sy, z_peak, seed)
KARST_PEAKS_SPEC = (
    (-16.2, 8.8, 15.5, 9.2, 8.4, 30.6, 1.7),
    (-1.8, 12.8, 16.0, 10.6, 7.8, 31.4, 3.4),
    (8.8, 13.0, 15.8, 8.8, 7.4, 29.2, 5.1),
    (16.0, 9.2, 14.8, 9.4, 8.2, 31.8, 7.3),
)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    parts_dirs: tuple[Path, ...] = (REAL_PARTS_DIR, CW_PARTS_DIR)


# ---------------- vật liệu PBR (0 khối đá phát sáng theo Luật L2 & L4) ----------------

def _build_clear_stream_water_mat(
    name: str = "SNBF_stream_water_clear",
    deep_rgb: tuple[float, float, float] = (0.05, 0.44, 0.42),
    shallow_rgb: tuple[float, float, float] = (0.20, 0.78, 0.70),
    alpha: float = 0.34,
    emit_strength: float = 0.10,
):
    """Nước suối ngọc bích trong suốt thật sự cho cả Cycles & glTF: 1 Principled BSDF nối thẳng ra Material Output."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.07
    bsdf.inputs["IOR"].default_value = 1.333
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.84
    bsdf.inputs["Alpha"].default_value = alpha
    bsdf.inputs["Emission Strength"].default_value = min(0.45, emit_strength)

    w, h = 128, 128
    img = bpy.data.images.new(f"{name}_tex", width=w, height=h, alpha=False)
    px = [0.0] * (w * h * 4)
    for iy in range(h):
        fy = iy / h
        for ix in range(w):
            fx = ix / w
            rip = 0.5 + 0.5 * math.sin(fx * 10.0 * math.pi + math.sin(fy * 8.0 * math.pi) * 1.5) * math.cos(fy * 10.0 * math.pi)
            t = max(0.0, min(1.0, rip ** 1.3))
            r = deep_rgb[0] + (shallow_rgb[0] - deep_rgb[0]) * t
            g_c = deep_rgb[1] + (shallow_rgb[1] - deep_rgb[1]) * t
            b = deep_rgb[2] + (shallow_rgb[2] - deep_rgb[2]) * t
            idx = (iy * w + ix) * 4
            px[idx], px[idx + 1], px[idx + 2], px[idx + 3] = r, g_c, b, 1.0
    img.pixels = px
    baked_dir = Path(getattr(kit, "BAKED_DIR", PROJ_DIR / "exports"))
    baked_dir.mkdir(parents=True, exist_ok=True)
    tex_path = baked_dir / f"{name}.png"
    img.filepath_raw = str(tex_path)
    img.file_format = "PNG"
    img.save()

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    cave_warm = ph("SNBF_cave_warm_stone", "large_sandstone_blocks_01", base_override_linear=(0.68, 0.48, 0.25), contrast=1.22, ao_strength=0.45)
    if cave_warm.use_nodes:
        for nd in cave_warm.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                nd.inputs["Emission Color"].default_value = (0.72, 0.50, 0.24, 1.0)
                nd.inputs["Emission Strength"].default_value = 0.16
    return {
        "soil_strata": ph("SNBF_soil_strata", "rock_face_03", base_override_linear=(0.24, 0.16, 0.10), contrast=1.45, ao_strength=0.65),
        "soil_sublayer": ph("SNBF_soil_sublayer", "large_sandstone_blocks_01", base_override_linear=(0.34, 0.23, 0.14), contrast=1.35),
        "forest_moss": ph("SNBF_forest_moss", "aerial_grass_rock", base_override_linear=(0.14, 0.28, 0.09), contrast=1.40, ao_strength=0.55),
        "karst_rock": ph("SNBF_karst_rock", "rock_face_03", base_override_linear=(0.35, 0.36, 0.33), contrast=1.45, ao_strength=0.62),
        "karst_moss": ph("SNBF_karst_moss", "aerial_grass_rock", base_override_linear=(0.18, 0.30, 0.11), contrast=1.45, ao_strength=0.55),
        "cave_warm_stone": cave_warm,
        "cave_floor_stone": ph("SNBF_cave_floor_stone", "mossy_cobblestone", base_override_linear=(0.56, 0.40, 0.23), contrast=1.25),
        "horn_basalt": ph("SNBF_horn_basalt", "rock_face_03", base_override_linear=(0.065, 0.070, 0.078), metallic=0.10, rough_scale=0.46, contrast=1.35),
        "stream_water": _build_clear_stream_water_mat("SNBF_stream_water"),
        "water_foam": ph("SNBF_water_foam", "large_sandstone_blocks_01", base_override_linear=(0.84, 0.90, 0.92), rough_scale=0.38, contrast=1.08),
        "river_pebble": ph("SNBF_river_pebble", "mossy_cobblestone", base_override_linear=(0.32, 0.34, 0.31), rough_scale=0.58, contrast=1.35),
        "dau_rai_bark": ph("SNBF_dau_rai_bark", "bark_brown_02", base_override_linear=(0.25, 0.17, 0.11), contrast=1.42, ao_strength=0.60),
        "dau_rai_leaf": ph("SNBF_dau_rai_leaf", "aerial_grass_rock", base_override_linear=(0.10, 0.25, 0.08), contrast=1.38),
        "jungle_leaf": ph("SNBF_jungle_leaf", "aerial_grass_rock", base_override_linear=(0.13, 0.30, 0.10), contrast=1.32),
        "taro_leaf": ph("SNBF_taro_leaf", "aerial_grass_rock", base_override_linear=(0.16, 0.36, 0.12), rough_scale=0.54, contrast=1.28),
        "orchid_purple": ph("SNBF_orchid_purple", "large_sandstone_blocks_01", base_override_linear=(0.48, 0.14, 0.52), rough_scale=0.50, contrast=1.18),
        "vine_wood": ph("SNBF_vine_wood", "aerial_grass_rock", base_override_linear=(0.14, 0.26, 0.09), contrast=1.32),
    }


# ---------------- tiện ích hình học & nạp TRELLIS.2 ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
    e.rotation_mode = "XYZ"
    if parent is not None:
        e.parent = parent
    return e


def _finish(ctx: Ctx, bm, name: str, mat, parent, uv_scale: float = 0.36, smooth: bool = False,
            location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0)) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = smooth
    obj = bpy.data.objects.new(name, mesh)
    obj.rotation_mode = "XYZ"
    obj.location = location
    obj.rotation_euler = rotation
    ctx.scene.collection.objects.link(obj)
    kit.apply_box_uv_and_mat(obj, ctx.mats[mat] if isinstance(mat, str) else mat, uv_scale=uv_scale)
    if parent is not None:
        obj.parent = parent
    return obj


def box(ctx: Ctx, name: str, center, size, mat: str, parent, rot=(0.0, 0.0, 0.0), bevel: float = 0.02, uv: float = 0.36):
    ob = kit.add_beveled_box(ctx.scene, name, center, size, ctx.mats[mat], parent, rot_xyz=rot, bevel=bevel, uv_scale=uv)
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = rot
    return ob


def prism(ctx: Ctx, name: str, sides: int, r_out: float, z0: float, z1: float, mat: str, parent,
          r_in: float = 0.0, r_top: float | None = None, rot: float = 0.0, bevel: float = 0.02, uv: float = 0.34):
    obj = kit.add_prism_ring(
        ctx.scene, name, r_out, r_in, z0, z1, sides=sides, bevel=bevel, rot_offset=rot,
        r_outer_top=r_top, r_inner_top=None if r_top is None else (r_in if r_in > 0 else 0.0),
    )
    obj.rotation_mode = "XYZ"
    kit.apply_box_uv_and_mat(obj, ctx.mats[mat], uv_scale=uv)
    obj.parent = parent
    return obj


def find_sculpt_path(ctx: Ctx, candidates: tuple[str, ...], keywords: tuple[str, ...] = ()) -> Path | None:
    for d in ctx.parts_dirs:
        if not d.is_dir():
            continue
        for c in candidates:
            p = d / c
            if p.is_file():
                return p
        if keywords:
            for p in sorted(d.glob("*.glb")):
                stem_l = p.stem.lower()
                if any(kw in stem_l for kw in keywords):
                    return p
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
    decimate: float = 0.85,
    max_tris: int | None = None,
    height: float | None = None,
    width: float | None = None,
    depth: float | None = None,
    align_top_z0: bool = False,
    min_island: float = 0.05,
    override_mat: str | None = None,
) -> bpy.types.Object:
    """Nhập mesh TRELLIS.2 (.glb), đặt rotation_mode = 'XYZ' TRƯỚC khi xoay (Luật L8), mặt trước hướng −Y."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"{path.name}: không có mesh nào trong glb.")
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.context.view_layer.update()
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.rotation_mode = "XYZ"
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
    kz = height / max(1e-4, mx.z - mn.z) if height else (width / max(1e-4, mx.x - mn.x) if width else 1.0)
    kx = width / max(1e-4, mx.x - mn.x) if width else kz
    ky = depth / max(1e-4, mx.y - mn.y) if depth else kx
    z_ref = mx.z if align_top_z0 else mn.z
    ob.data.transform(
        Matrix.Diagonal((kx, ky, kz, 1.0))
        @ Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, z_ref)))
    )
    ob.data.calc_loop_triangles()
    cur_tris = len(ob.data.loop_triangles)
    ratio = decimate
    if max_tris is not None and cur_tris > max_tris:
        ratio = min(ratio, max_tris / max(1, cur_tris))
    if 0.02 < ratio < 0.98:
        mod = ob.modifiers.new("decimate", "DECIMATE")
        mod.ratio = ratio
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.clear()
        old, ob.data = ob.data, me
        bpy.data.meshes.remove(old)
    ob.name = ob.data.name = name
    if override_mat is not None:
        kit.apply_box_uv_and_mat(ob, ctx.mats[override_mat], uv_scale=0.42)
    else:
        for slot in ob.data.materials:
            if slot and slot.use_nodes:
                for nd in slot.node_tree.nodes:
                    if nd.type == "BSDF_PRINCIPLED":
                        if float(nd.inputs["Emission Strength"].default_value) > 0.5:
                            nd.inputs["Emission Strength"].default_value = 0.0
    return ob


def _instance_from_template(
    ctx: Ctx,
    template_obj: bpy.types.Object,
    name: str,
    location: tuple[float, float, float],
    rot_xyz: tuple[float, float, float],
    scale_xyz: tuple[float, float, float],
    parent: bpy.types.Object,
    override_mat: str | None = None,
) -> bpy.types.Object:
    """Tạo bản sao dùng chung mesh datablock, đặt rotation_mode = 'XYZ' trước khi xoay (Luật L8)."""
    if template_obj.type == "MESH":
        me = template_obj.data.copy() if override_mat is not None else template_obj.data
        inst = bpy.data.objects.new(name, me)
        inst.rotation_mode = "XYZ"
        inst.location = location
        inst.rotation_euler = rot_xyz
        inst.scale = scale_xyz
        ctx.scene.collection.objects.link(inst)
        if override_mat is not None:
            kit.apply_box_uv_and_mat(inst, ctx.mats[override_mat], uv_scale=0.42)
        inst.parent = parent
        return inst

    # Trường hợp fallback procedural là Empty gom nhiều mesh con
    grp = group(ctx, name, parent)
    grp.location = location
    grp.rotation_euler = rot_xyz
    grp.scale = scale_xyz
    for idx, ch in enumerate(template_obj.children):
        if ch.type != "MESH":
            continue
        me = ch.data.copy() if override_mat is not None else ch.data
        sub = bpy.data.objects.new(f"{name}_m{idx}", me)
        sub.rotation_mode = "XYZ"
        sub.location = tuple(ch.location)
        sub.rotation_euler = tuple(ch.rotation_euler)
        sub.scale = tuple(ch.scale)
        ctx.scene.collection.objects.link(sub)
        if override_mat is not None:
            kit.apply_box_uv_and_mat(sub, ctx.mats[override_mat], uv_scale=0.42)
        sub.parent = grp
    return grp


def _delete_hierarchy(ob: bpy.types.Object):
    for ch in list(ob.children_recursive):
        if ch.name in bpy.data.objects:
            bpy.data.objects.remove(ch, do_unlink=True)
    if ob.name in bpy.data.objects:
        bpy.data.objects.remove(ob, do_unlink=True)


# ---------------- hàm địa hình lòng suối & nền đất ----------------

def stream_bed_depression(x: float, y: float) -> float:
    """Độ lõm lòng suối (m, âm là đào xuống dưới z=0): từ cửa hang (5.2, +0.8) chảy ra hồ tiền cảnh (+22, -17)."""
    # Nhánh trên trước thác (y từ -2.2 đến +1.6): cao hơn, sẽ đắp bậc đá riêng
    if y > -2.0:
        return 0.0
    # Đường tâm dòng suối từ chân thác (5.2, -2.4) mở rộng ra hồ tiền cảnh (9.5, -13.5) -> góc (+22, -17)
    t = max(0.0, min(1.0, (-2.0 - y) / 15.0))
    cx = 5.2 + 5.8 * (t ** 0.85)
    half_w = 3.2 + 9.8 * (t ** 0.90)
    dx = abs(x - cx)
    # Mở rộng sang cả góc phải-trước (+22, -17..-8.5) đúng concept
    in_front_basin = (x > -2.5 and y < -9.5)
    if in_front_basin:
        wx = max(0.0, min(1.0, (x + 2.5) / 3.2))
        wy = max(0.0, min(1.0, (-8.8 - y) / 3.2))
        w_pool = wx * wy
    else:
        w_pool = 0.0
    w_chan = max(0.0, 1.0 - (dx / half_w) ** 2.2)
    w = max(w_chan, w_pool)
    return -1.32 * w


# ---------------- 1. Khối sa bàn cắt lớp đất & bờ rừng ----------------

def build_cutaway_base_and_banks(ctx: Ctx, base_parent) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Khối đất cắt lớp 44 × 34 × 4 m (`SNBF_soil_cutaway`, tách riêng để bản cơ khí thay bằng khung thép)
    và bờ đất rêu rừng (`SNBF_forest_banks`) ôm quanh lòng suối.
    """
    soil_grp = group(ctx, "SNBF_soil_cutaway", base_parent)
    nx, ny = 44, 34
    xs = [-HALF_X + (2.0 * HALF_X) * i / nx for i in range(nx + 1)]
    ys = [-HALF_Y + (2.0 * HALF_Y) * j / ny for j in range(ny + 1)]

    def top_z(x: float, y: float) -> float:
        dep = stream_bed_depression(x, y)
        if dep < -0.08:
            return dep
        # Gợn nhẹ tự nhiên trên mặt đất rừng
        und = 0.22 * math.sin(x * 0.24 + 0.5) * math.cos(y * 0.28 - 0.3)
        # Bờ trái chỗ gốc Dầu Rái hơi cao nhẹ
        root_mound = 0.55 * math.exp(-(((x + 4.2) / 6.2) ** 2 + ((y + 3.8) / 5.5) ** 2))
        return max(-0.05, 0.08 + und + root_mound)

    # Khối đất chính từ Z_BASE_BOT (-4.0 m) lên top_z(x, y)
    bm = bmesh.new()
    top_grid = []
    bot_grid = []
    for j, y in enumerate(ys):
        t_row, b_row = [], []
        for i, x in enumerate(xs):
            zt = top_z(x, y)
            t_row.append(bm.verts.new((x, y, zt)))
            b_row.append(bm.verts.new((x, y, Z_BASE_BOT)))
        top_grid.append(t_row)
        bot_grid.append(b_row)

    for j in range(ny):
        for i in range(nx):
            bm.faces.new([top_grid[j][i], top_grid[j][i + 1], top_grid[j + 1][i + 1], top_grid[j + 1][i]])
            bm.faces.new([bot_grid[j][i], bot_grid[j + 1][i], bot_grid[j + 1][i + 1], bot_grid[j][i + 1]])

    for i in range(nx):
        bm.faces.new([bot_grid[0][i], bot_grid[0][i + 1], top_grid[0][i + 1], top_grid[0][i]])
        bm.faces.new([bot_grid[ny][i + 1], bot_grid[ny][i], top_grid[ny][i], top_grid[ny][i + 1]])
    for j in range(ny):
        bm.faces.new([bot_grid[j + 1][0], bot_grid[j][0], top_grid[j][0], top_grid[j + 1][0]])
        bm.faces.new([bot_grid[j][nx], bot_grid[j + 1][nx], top_grid[j + 1][nx], top_grid[j][nx]])

    _finish(ctx, bm, "SNBF_soil_block", "soil_strata", soil_grp, uv_scale=0.22, smooth=False)

    # 2 dải vỉa đất trầm tích nổi nhẹ trên 2 mặt cắt tiền cảnh (y = -17 và x = +22) đúng concept
    for band_idx, (zb, zt) in enumerate(((-3.15, -2.45), (-1.95, -1.45))):
        bm_s = bmesh.new()
        # Dải mặt trước-trái (y = -17.02, chỉ ở phần đất từ x = -22 đến +22 dưới đáy suối)
        for i in range(nx):
            x0, x1 = xs[i], xs[i + 1]
            w0 = 0.14 * math.sin(x0 * 0.45 + band_idx * 1.7)
            w1 = 0.14 * math.sin(x1 * 0.45 + band_idx * 1.7)
            zt0 = min(top_z(x0, -HALF_Y) - 0.08, zt + w0)
            zt1 = min(top_z(x1, -HALF_Y) - 0.08, zt + w1)
            zb0 = min(zt0 - 0.06, zb + w0)
            zb1 = min(zt1 - 0.06, zb + w1)
            if zt0 > zb0 + 0.08 and zt1 > zb1 + 0.08:
                v0 = bm_s.verts.new((x0, -HALF_Y - 0.03, zb0))
                v1 = bm_s.verts.new((x1, -HALF_Y - 0.03, zb1))
                v2 = bm_s.verts.new((x1, -HALF_Y - 0.03, zt1))
                v3 = bm_s.verts.new((x0, -HALF_Y - 0.03, zt0))
                bm_s.faces.new([v0, v1, v2, v3])
        # Dải mặt trước-phải (x = +22.03)
        for j in range(ny):
            y0, y1 = ys[j], ys[j + 1]
            w0 = 0.14 * math.cos(y0 * 0.42 + band_idx * 1.3)
            w1 = 0.14 * math.cos(y1 * 0.42 + band_idx * 1.3)
            zt0 = min(top_z(HALF_X, y0) - 0.08, zt + w0)
            zt1 = min(top_z(HALF_X, y1) - 0.08, zt + w1)
            zb0 = min(zt0 - 0.06, zb + w0)
            zb1 = min(zt1 - 0.06, zb + w1)
            if zt0 > zb0 + 0.08 and zt1 > zb1 + 0.08:
                v0 = bm_s.verts.new((HALF_X + 0.03, y0, zb0))
                v1 = bm_s.verts.new((HALF_X + 0.03, y1, zb1))
                v2 = bm_s.verts.new((HALF_X + 0.03, y1, zt1))
                v3 = bm_s.verts.new((HALF_X + 0.03, y0, zt0))
                bm_s.faces.new([v0, v1, v2, v3])
        _finish(ctx, bm_s, f"SNBF_strata_band_{band_idx}", "soil_sublayer", soil_grp, uv_scale=0.28, smooth=False)

    # Thảm đất rêu xanh trên mặt bờ rừng & đáy cát cuội lòng suối (`SNBF_forest_banks`, giữ lại ở cả bản cơ khí)
    banks_grp = group(ctx, "SNBF_forest_banks", base_parent)
    bm_m = bmesh.new()
    m_grid = []
    for j, y in enumerate(ys):
        row = []
        for i, x in enumerate(xs):
            zt = top_z(x, y) + 0.03
            row.append(bm_m.verts.new((x, y, zt)))
        m_grid.append(row)
    for j in range(ny):
        for i in range(nx):
            # Chỉ trải thảm rêu trên vùng đất nổi (ngoài lòng suối sâu)
            if all(m_grid[jj][ii].co.z > -0.18 for jj in (j, j + 1) for ii in (i, i + 1)):
                bm_m.faces.new([m_grid[j][i], m_grid[j][i + 1], m_grid[j + 1][i + 1], m_grid[j + 1][i]])
    _finish(ctx, bm_m, "SNBF_moss_carpet", "forest_moss", banks_grp, uv_scale=0.26, smooth=True)

    # Lòng máng đá cuội dưới đáy suối (giữ nước không hở xuống khoang cơ khí)
    bm_b = bmesh.new()
    b_top = []
    b_bot = []
    for j, y in enumerate(ys):
        rt, rb = [], []
        for i, x in enumerate(xs):
            dep = stream_bed_depression(x, y)
            z_bed = dep + 0.01 if dep < -0.04 else 0.02
            rt.append(bm_b.verts.new((x, y, z_bed)))
            rb.append(bm_b.verts.new((x, y, z_bed - 0.22)))
        b_top.append(rt)
        b_bot.append(rb)
    for j in range(ny):
        for i in range(nx):
            if any(stream_bed_depression(xs[ii], ys[jj]) < -0.05 for jj in (j, j + 1) for ii in (i, i + 1)):
                bm_b.faces.new([b_top[j][i], b_top[j][i + 1], b_top[j + 1][i + 1], b_top[j + 1][i]])
                bm_b.faces.new([b_bot[j][i], b_bot[j + 1][i], b_bot[j + 1][i + 1], b_bot[j][i + 1]])
    _finish(ctx, bm_b, "SNBF_stream_basin_liner", "river_pebble", banks_grp, uv_scale=0.32, smooth=True)

    return soil_grp, banks_grp


# ---------------- 2. Vách đá vôi, Vòm hang sàn phẳng + bậc đá, 14 nhũ đá & 4 núi đá vôi nền ----------------

def _build_craggy_block(
    ctx: Ctx,
    name: str,
    center_xy: tuple[float, float],
    z0: float,
    z1: float,
    sx: float,
    sy: float,
    mat: str,
    parent,
    taper: float = 0.86,
    crag: float = 0.08,
    seed: float = 1.0,
    faceted_riveted: bool = False,
    pocket_cut: tuple[float, float, float, float] | None = None,
) -> bpy.types.Object:
    """Khối vách đá vôi hoặc núi đá nhọn; nếu `faceted_riveted=True` thì tạo mặt đa diện sắc cạnh + đinh tán đồng."""
    bm = bmesh.new()
    nx = 4 if faceted_riveted else 7
    ny = 4 if faceted_riveted else 7
    nz = 5 if faceted_riveted else 10
    cx, cy = center_xy
    grid = []
    for iz in range(nz + 1):
        tz = iz / nz
        tp = 1.0 + (taper - 1.0) * (tz ** 0.85)
        layer = []
        for iy in range(ny + 1):
            ty = iy / ny - 0.5
            row = []
            for ix in range(nx + 1):
                tx = ix / nx - 0.5
                px = cx + tx * sx * tp
                py = cy + ty * sy * tp
                pz = z0 + tz * (z1 - z0)
                n1 = mb.fbm3(px * 0.35, py * 0.35, pz * 0.28, seed)
                n2 = mb.fbm3(py * 0.42, px * 0.38, pz * 0.32, seed + 3.7)
                fade = math.sin(tz * math.pi) ** 0.35 if iz < nz else 0.35
                px += n1 * crag * sx * (0.4 + 0.6 * fade)
                py += n2 * crag * sy * (0.4 + 0.6 * fade)
                if 0 < iz < nz:
                    pz += n1 * crag * 0.22 * (z1 - z0)
                elif iz == nz:
                    # Chóp nhọn phân rãnh karst
                    ridge = 1.0 - min(1.0, math.hypot(tx * 1.7, ty * 1.7))
                    pz += ridge * 0.14 * (z1 - z0) + n1 * crag * 0.18 * (z1 - z0)
                if pocket_cut is not None:
                    pk_x, pk_y, pk_z, pk_r = pocket_cut
                    d_xz = math.hypot(px - pk_x, pz - pk_z)
                    if d_xz < pk_r and py < pk_y + 1.4:
                        # Lùi mặt trước vách trái vào phía +Y để lộ trọn nửa ngoài bánh răng lớn g_cliff (Ø 6.0 m)
                        if px > pk_x - 0.35:
                            px = min(px, pk_x - 0.35)
                        else:
                            py = max(py, pk_y + 0.55)
                row.append(bm.verts.new((px, py, pz)))
            layer.append(row)
        grid.append(layer)

    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new([grid[0][iy][ix], grid[0][iy + 1][ix], grid[0][iy + 1][ix + 1], grid[0][iy][ix + 1]])
            bm.faces.new([grid[nz][iy][ix], grid[nz][iy][ix + 1], grid[nz][iy + 1][ix + 1], grid[nz][iy + 1][ix]])
    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new([grid[iz][0][ix], grid[iz][0][ix + 1], grid[iz + 1][0][ix + 1], grid[iz + 1][0][ix]])
            bm.faces.new([grid[iz][ny][ix + 1], grid[iz][ny][ix], grid[iz + 1][ny][ix], grid[iz + 1][ny][ix + 1]])
        for iy in range(ny):
            bm.faces.new([grid[iz][iy + 1][0], grid[iz][iy][0], grid[iz + 1][iy][0], grid[iz + 1][iy + 1][0]])
            bm.faces.new([grid[iz][iy][nx], grid[iz][iy + 1][nx], grid[iz + 1][iy + 1][nx], grid[iz + 1][iy][nx]])

    return _finish(ctx, bm, name, mat, parent, uv_scale=0.20, smooth=not faceted_riveted)


def build_karst_cliffs_and_cavern(
    ctx: Ctx,
    cliffs_parent,
    faceted_riveted: bool = False,
) -> dict[str, bpy.types.Object]:
    """
    Dựng vách đá vôi rêu cao 18 m + vòm hang (rộng 12 m, cao 8 m, sâu 8 m) + sàn hang phẳng & bậc đá
    + 14 nhũ đá trần hang + 4 đỉnh núi đá vôi nền cao 28–32 m.
    """
    cliff_grp = group(ctx, "SNBF_karst_cliffs", cliffs_parent)
    rock_mat = "karst_rock"
    moss_mat = "karst_moss"

    # Vách đá vôi lớn bên trái (x ∈ [-21.8, -8.8], y ∈ [-14.2, +16.8], cao 18 m; lùi góc phải L_front để lộ nửa ngoài bánh răng g_cliff 80T)
    left_blocks = (
        ("L_front", (-17.4, -10.2), -0.3, 17.6, 8.8, 8.2, 0.90, 1.2),
        ("L_mid", (-15.6, -1.8), -0.3, 18.2, 11.8, 9.2, 0.88, 2.5),
        ("L_inner", (-11.6, -2.2), -0.3, 17.4, 5.2, 7.0, 0.88, 3.9),
        ("L_back", (-15.4, 9.2), -0.3, 18.4, 12.4, 14.2, 0.90, 5.2),
    )
    for idx_b, (tag, cxy, z0, z1, sx, sy, tp, sd) in enumerate(left_blocks):
        pocket = (-13.2, -13.75, 8.2, 3.35) if (faceted_riveted and tag == "L_front") else None
        b_mat = ("karst_moss" if idx_b % 2 == 1 else rock_mat) if faceted_riveted else rock_mat
        _build_craggy_block(
            ctx, f"SNBF_cliff_{tag}", cxy, z0, z1, sx, sy, b_mat, cliff_grp,
            taper=tp, crag=0.08, seed=sd, faceted_riveted=faceted_riveted, pocket_cut=pocket,
        )
        if not faceted_riveted:
            _build_craggy_block(
                ctx, f"SNBF_cliff_{tag}_moss", cxy, z1 - 0.65, z1 + 0.35, sx * tp * 0.94, sy * tp * 0.94,
                moss_mat, cliff_grp, taper=0.92, crag=0.06, seed=sd + 0.8, faceted_riveted=False,
            )

    # Hai trụ vách hai bên miệng hang + vách vai phải LÙI SÂU VỀ PHÍA SAU (+Y) để KHÔNG chắn tia nhìn camera (+6.8, -7.6) vào cửa hang rộng 13,8 m!
    arch_pillars = (
        ("cave_pillar_L", (-4.8, 3.8), -0.3, 17.8, 6.0, 8.2, 0.88, 6.4),
        ("cave_pillar_R", (16.2, 6.6), -0.3, 16.8, 6.2, 7.2, 0.86, 7.8),
        ("right_shoulder", (18.8, 3.6), -0.3, 12.0, 5.6, 6.0, 0.82, 9.1),
        ("cave_back_massif", (5.5, 13.4), -0.3, 18.4, 25.0, 7.8, 0.90, 10.4),
    )
    for idx_a, (tag, cxy, z0, z1, sx, sy, tp, sd) in enumerate(arch_pillars):
        a_mat = ("karst_moss" if idx_a % 2 == 1 else rock_mat) if faceted_riveted else rock_mat
        _build_craggy_block(
            ctx, f"SNBF_cliff_{tag}", cxy, z0, z1, sx, sy, a_mat, cliff_grp,
            taper=tp, crag=0.08, seed=sd, faceted_riveted=faceted_riveted,
        )

    # Mái vòm đá tự nhiên bắc qua miệng hang (z từ vòm cong 8.2 m lên đỉnh vách 18.0 m)
    bm_arch = bmesh.new()
    n_arch = 24
    y_front, y_back = CAVE_MOUTH_Y - 0.3, CAVE_MOUTH_Y + 9.2
    ny_a = 8
    rings_in = []
    rings_top = []
    for iy in range(ny_a + 1):
        ty = iy / ny_a
        yy = y_front + ty * (y_back - y_front)
        r_in_row = []
        r_top_row = []
        for ia in range(n_arch + 1):
            ta = ia / n_arch  # 0 = trái (-2.2), 1 = phải (+12.6)
            ang = math.pi * (1.0 - ta)
            rx = (CAVE_WIDTH * 0.5) + 0.6
            rz = CAVE_HEIGHT - 0.2 - 0.55 * ty
            xx_in = CAVE_CENTER_X + rx * math.cos(ang)
            zz_in = max(1.2, 1.0 + rz * math.sin(ang))
            n_crag = mb.fbm3(xx_in * 0.45, yy * 0.45, zz_in * 0.45, seed=12.3)
            if not faceted_riveted:
                xx_in += 0.32 * n_crag
                zz_in += 0.28 * n_crag
            xx_out = CAVE_CENTER_X + (rx + 2.8) * math.cos(ang)
            zz_out = Z_CLIFF_TOP + 0.45 * math.sin(ta * math.pi) + 0.35 * n_crag
            r_in_row.append(bm_arch.verts.new((xx_in, yy, zz_in)))
            r_top_row.append(bm_arch.verts.new((xx_out, yy, zz_out)))
        rings_in.append(r_in_row)
        rings_top.append(r_top_row)

    for iy in range(ny_a):
        for ia in range(n_arch):
            # Trần trong vòm hang
            bm_arch.faces.new([rings_in[iy][ia], rings_in[iy + 1][ia], rings_in[iy + 1][ia + 1], rings_in[iy][ia + 1]])
            # Đỉnh trên vách hang
            bm_arch.faces.new([rings_top[iy][ia], rings_top[iy][ia + 1], rings_top[iy + 1][ia + 1], rings_top[iy + 1][ia]])
        # Nối mép bên trái và phải
        bm_arch.faces.new([rings_in[iy][0], rings_top[iy][0], rings_top[iy + 1][0], rings_in[iy + 1][0]])
        bm_arch.faces.new([rings_in[iy][n_arch], rings_in[iy + 1][n_arch], rings_top[iy + 1][n_arch], rings_top[iy][n_arch]])

    for ia in range(n_arch):
        # Trán vòm mặt trước & mặt sau
        bm_arch.faces.new([rings_in[0][ia], rings_in[0][ia + 1], rings_top[0][ia + 1], rings_top[0][ia]])
        bm_arch.faces.new([rings_in[ny_a][ia + 1], rings_in[ny_a][ia], rings_top[ny_a][ia], rings_top[ny_a][ia + 1]])

    _finish(ctx, bm_arch, "SNBF_cave_arch_crown", rock_mat, cliff_grp, uv_scale=0.22, smooth=not faceted_riveted)

    # Lòng hang ấm áp rộng mở (rx = 7.4 m, cao lên 9.4 m): vách hậu cung cong + SÀN HANG PHẲNG + 3 BẬC ĐÁ tự nhiên (KHÔNG dựng nhà theo L1 & L4)
    cave_grp = group(ctx, "SNBF_cave_interior", cliffs_parent)
    bm_wall = bmesh.new()
    nw_a, nw_z = 22, 8
    w_rows = []
    for iz in range(nw_z + 1):
        fz = iz / nw_z
        zz = 1.0 + fz * 8.4
        row = []
        for ia in range(nw_a + 1):
            ang = math.pi * (ia / nw_a)  # 0 (phải) -> pi (trái) across back (+Y)
            rx = 7.3 * (1.0 - 0.14 * (fz ** 1.6))
            ry = 8.4 * (1.0 - 0.12 * (fz ** 1.6))
            xx = CAVE_CENTER_X + rx * math.cos(ang)
            yy = CAVE_MOUTH_Y + 0.9 + ry * math.sin(ang)
            nv = mb.fbm3(xx * 0.5, yy * 0.5, zz * 0.5, seed=15.1)
            row.append(bm_wall.verts.new((xx + 0.20 * nv, yy + 0.20 * nv, zz)))
        w_rows.append(row)
    for iz in range(nw_z):
        for ia in range(nw_a):
            bm_wall.faces.new([w_rows[iz][ia], w_rows[iz][ia + 1], w_rows[iz + 1][ia + 1], w_rows[iz + 1][ia]])
    _finish(ctx, bm_wall, "SNBF_cave_warm_wall", "cave_warm_stone", cave_grp, uv_scale=0.26, smooth=True)

    # Sàn hang phẳng rộng rãi (`SNBF_cave_floor`)
    box(ctx, "SNBF_cave_floor", (CAVE_CENTER_X, 5.4, Z_CAVE_FLOOR - 0.30), (12.6, 8.0, 0.60), "cave_floor_stone", cave_grp, bevel=0.06, uv=0.30)

    # 3 bậc đá thoải dẫn từ sàn hang (1.65 m) xuống thềm suối đầu nguồn (1.20 m) + bậc gờ hai bên đúng concept
    steps_spec = (
        ("SNBF_cave_step_0", (CAVE_CENTER_X, 1.95, 1.48), (6.8, 0.95, 0.34)),
        ("SNBF_cave_step_1", (CAVE_CENTER_X, 1.15, 1.33), (6.0, 0.95, 0.30)),
        ("SNBF_cave_step_2", (CAVE_CENTER_X, 0.35, 1.18), (5.4, 0.95, 0.26)),
        ("SNBF_cave_ledge_L", (0.9, 3.2, 1.92), (2.8, 3.4, 0.55)),
        ("SNBF_cave_ledge_R", (9.5, 2.8, 1.88), (2.8, 3.6, 0.52)),
    )
    for s_name, s_pos, s_sz in steps_spec:
        box(ctx, s_name, s_pos, s_sz, "cave_floor_stone", cave_grp, bevel=0.05, uv=0.32)

    # 14 nhũ đá trần hang (`SNBF_stalactites` — bản cơ khí sẽ DROP nhóm này để thay bằng 6 mũi khoan xoắn + 8 nón đồng)
    stal_grp = group(ctx, "SNBF_stalactites", cliffs_parent)
    for idx, (sx, sy, sz_top, slen, sr) in enumerate(STALACTITES_SPEC):
        bm_st = bmesh.new()
        n_az, n_rz = 12, 7
        rings = []
        for iz in range(n_rz + 1):
            fz = iz / n_rz  # 0 = gốc trần, 1 = mũi nhọn dưới
            zz = sz_top - fz * slen
            rr = max(0.025, sr * ((1.0 - fz) ** 0.78) * (1.0 + 0.12 * math.sin(fz * 9.0 + idx)))
            ring = []
            for ia in range(n_az):
                a = 2.0 * math.pi * ia / n_az
                flute = 1.0 + 0.10 * math.cos(5.0 * a + idx)
                ring.append(bm_st.verts.new((sx + rr * flute * math.cos(a), sy + rr * flute * math.sin(a), zz)))
            rings.append(ring)
        vt = bm_st.verts.new((sx, sy, sz_top + 0.12))
        vb = bm_st.verts.new((sx, sy, sz_top - slen - 0.04))
        for ia in range(n_az):
            ian = (ia + 1) % n_az
            bm_st.faces.new([vt, rings[0][ian], rings[0][ia]])
            for iz in range(n_rz):
                bm_st.faces.new([rings[iz][ia], rings[iz][ian], rings[iz + 1][ian], rings[iz + 1][ia]])
            bm_st.faces.new([rings[n_rz][ia], rings[n_rz][ian], vb])
        _finish(ctx, bm_st, f"SNBF_stalactite_{idx}", "cave_warm_stone", stal_grp, uv_scale=0.45, smooth=True)

    # 2 măng đá nhỏ mọc trên bệ đá trong lòng hang đúng concept bản thật
    for m_idx, (mx, my, mz, mh, mr) in enumerate(((2.2, 5.4, 1.65, 1.85, 0.36), (7.8, 5.8, 1.65, 1.45, 0.30))):
        prism(ctx, f"SNBF_stalagmite_{m_idx}", 10, mr, mz, mz + mh, "cave_warm_stone", stal_grp, r_top=0.06, bevel=0.02)
        bpy.data.objects[f"SNBF_stalagmite_{m_idx}"].location = (mx, my, 0.0)

    # 4 đỉnh núi đá vôi nền hậu cảnh (cao 28–32 m)
    peaks_grp = group(ctx, "SNBF_karst_peaks", cliffs_parent)
    for p_idx, (px, py, pz0, psx, psy, pz1, psd) in enumerate(KARST_PEAKS_SPEC):
        _build_craggy_block(
            ctx, f"SNBF_karst_peak_{p_idx}", (px, py), pz0, pz1, psx, psy, rock_mat, peaks_grp,
            taper=0.22, crag=0.14, seed=psd, faceted_riveted=faceted_riveted,
        )

    return {
        "cliffs": cliff_grp,
        "cave": cave_grp,
        "stalactites": stal_grp,
        "peaks": peaks_grp,
    }


# ---------------- 3. Suối ngọc bích, Thác bậc 1,2 m, Đá cuội & 7 Phiến đá sừng ----------------

def _build_procedural_horn_stone(ctx: Ctx, name: str, mat_key: str = "horn_basalt") -> bpy.types.Object:
    """
    Tảng đá sừng đen nhọn vươn cao ~3,25 m (`e2_horn_stone` fallback):
      - Thân đá bazan đen cong vút lên mũi nhọn (+X, +Z = 3.25 m) đúng concept.
      - Mặt trước rộng hướng -Y (đặt rz ~ +34..+49° nhìn thẳng về camera tiền cảnh).
    """
    bm = bmesh.new()
    n_len, n_sec = 22, 12
    rings = []
    for il in range(n_len + 1):
        u = il / n_len  # 0 = chân tảng đá (-X, z=0), 1 = mũi sừng đen nhọn vươn cao (+X, z=3.25)
        x = -0.95 + 2.25 * (u ** 1.15)
        z_curve = 0.08 + 3.12 * (u ** 1.32)
        y_curve = -0.08 * math.sin(u * math.pi)
        end_taper = (1.0 - 0.86 * (u ** 1.28)) * (0.65 + 0.35 * math.sin(min(1.0, u * 2.4) * math.pi * 0.5))
        ry = max(0.05, 0.82 * end_taper)
        rx_off = max(0.05, 0.68 * end_taper)
        ring = []
        for isec in range(n_sec):
            a = 2.0 * math.pi * isec / n_sec
            ridge = 1.0 + 0.14 * math.cos(3.0 * a)
            xx = x + rx_off * ridge * math.sin(a) * 0.45
            yy = y_curve + ry * ridge * math.cos(a)
            zz = z_curve + 0.24 * end_taper * math.sin(a)
            if zz < 0.0:
                zz = 0.0
            ring.append(bm.verts.new((xx, yy, zz)))
        rings.append(ring)

    v_tail = bm.verts.new((-0.95, 0.0, 0.02))
    v_tip = bm.verts.new((1.38, 0.0, 3.28))
    for isec in range(n_sec):
        inext = (isec + 1) % n_sec
        bm.faces.new([v_tail, rings[0][inext], rings[0][isec]])
        for il in range(n_len):
            bm.faces.new([rings[il][isec], rings[il][inext], rings[il + 1][inext], rings[il + 1][isec]])
        bm.faces.new([rings[n_len][isec], rings[n_len][inext], v_tip])

    return _finish(ctx, bm, name, mat_key, None, uv_scale=0.45, smooth=False)


def build_stream_waterfall_and_horn_stones(
    ctx: Ctx,
    stream_parent,
    horn_mat_override: str | None = None,
) -> dict[str, bpy.types.Object]:
    """Dựng hồ suối ngọc bích, thác bậc 1,2 m có bọt trắng, cuội lòng suối và 7 phiến đá sừng."""
    water_grp = group(ctx, "SNBF_stream_water", stream_parent)

    # Khối nước hồ suối tiền cảnh có mặt cắt đứng trong trẻo dọc cạnh cắt trước
    nx, ny = 36, 26
    xs = [-3.5 + (HALF_X - 0.08 + 3.5) * i / nx for i in range(nx + 1)]
    ys = [-HALF_Y + 0.08 + (15.2) * j / ny for j in range(ny + 1)]
    bm_w = bmesh.new()
    w_top, w_bot = [], []
    z_surf = -0.10
    for j, y in enumerate(ys):
        rt, rb = [], []
        for i, x in enumerate(xs):
            dep = stream_bed_depression(x, y)
            ripple = 0.025 * math.sin(x * 1.3 + y * 1.1)
            zt = z_surf + ripple
            zb = min(zt - 0.06, dep + 0.03)
            rt.append(bm_w.verts.new((x, y, zt)))
            rb.append(bm_w.verts.new((x, y, zb)))
        w_top.append(rt)
        w_bot.append(rb)

    active = [[stream_bed_depression(xs[i], ys[j]) < -0.14 for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            if active[j][i] or active[j + 1][i] or active[j][i + 1] or active[j + 1][i + 1]:
                bm_w.faces.new([w_top[j][i], w_top[j][i + 1], w_top[j + 1][i + 1], w_top[j + 1][i]])
                bm_w.faces.new([w_bot[j][i], w_bot[j + 1][i], w_bot[j + 1][i + 1], w_bot[j][i + 1]])
    # Đóng mặt cắt đứng của khối nước ở biên trước-trái (j=0) và biên trước-phải (i=nx)
    for i in range(nx):
        if active[0][i] or active[0][i + 1]:
            bm_w.faces.new([w_bot[0][i], w_bot[0][i + 1], w_top[0][i + 1], w_top[0][i]])
    for j in range(ny):
        if active[j][nx] or active[j + 1][nx]:
            bm_w.faces.new([w_bot[j][nx], w_bot[j + 1][nx], w_top[j + 1][nx], w_top[j][nx]])
    _finish(ctx, bm_w, "SNBF_lower_stream_pool", "stream_water", water_grp, uv_scale=0.25, smooth=True)

    # Khúc suối thượng nguồn từ chân bậc đá cửa hang ra mép thác bậc 1,2 m
    box(ctx, "SNBF_upper_stream_bed", (CAVE_CENTER_X, -0.95, 0.55), (5.8, 2.8, 1.15), "karst_rock", water_grp, bevel=0.08)
    box(ctx, "SNBF_upper_stream_water", (CAVE_CENTER_X, -0.95, Z_UPPER_STREAM - 0.04), (4.8, 2.5, 0.14), "stream_water", water_grp, bevel=0.03)

    # Thác nước bậc 1,2 m (dải nước đổ + bọt trắng + tảng đá ghềnh thác hai bên)
    wf_grp = group(ctx, "SNBF_waterfall", stream_parent)
    for k, x_off in enumerate((-1.45, -0.50, 0.45, 1.40)):
        w_curtain = box(
            ctx, f"SNBF_waterfall_sheet_{k}",
            (CAVE_CENTER_X + x_off, -2.28, 0.55),
            (0.86, 0.36, 1.32),
            "water_foam" if k in (1, 2) else "stream_water",
            wf_grp,
            rot=(math.radians(16.0), 0.0, 0.0),
            bevel=0.05,
        )
        _ = w_curtain
        foam = prism(ctx, f"SNBF_waterfall_foam_{k}", 12, 0.68, -0.10, 0.06, "water_foam", wf_grp, bevel=0.03)
        foam.location = (CAVE_CENTER_X + x_off, -2.65, 0.0)

    # Tảng đá tảng kẹp hai bên ghềnh thác
    boulder_specs = (
        (2.4, -2.1, 0.45, (1.6, 1.4, 1.3), 0.2),
        (3.2, -2.9, 0.20, (1.2, 1.1, 0.85), 0.7),
        (7.9, -2.0, 0.48, (1.7, 1.5, 1.35), -0.3),
        (7.1, -2.9, 0.22, (1.25, 1.1, 0.88), -0.8),
        (1.6, -4.4, 0.05, (1.3, 1.0, 0.65), 0.4),
        (8.6, -4.6, 0.05, (1.4, 1.1, 0.70), -0.5),
    )
    for b_idx, (bx, by, bz, bsz, brz) in enumerate(boulder_specs):
        box(ctx, f"SNBF_stream_boulder_{b_idx}", (bx, by, bz), bsz, "karst_rock", wf_grp, rot=(0.08, -0.05, brz), bevel=0.18)

    # Đá cuội rải dọc bờ cạn và sát mép cắt trước lòng suối (`SNBF_pebbles`)
    peb_grp = group(ctx, "SNBF_pebbles", stream_parent)
    peb_template = prism(ctx, "_tmp_pebble", 10, 0.28, 0.0, 0.18, "river_pebble", None, r_top=0.18, bevel=0.05)
    for p_i in range(42):
        frac = p_i / 41.0
        px = -2.2 + 23.2 * frac + 0.55 * math.sin(p_i * 2.7)
        py = -16.2 + 2.8 * (0.5 + 0.5 * math.cos(p_i * 3.9))
        dep = stream_bed_depression(px, py)
        pz = min(-0.22, dep + 0.02)
        sc = 0.75 + 0.55 * (0.5 + 0.5 * math.sin(p_i * 5.1))
        _instance_from_template(
            ctx, peb_template, f"SNBF_pebble_{p_i}",
            (px, py, pz), (0.0, 0.0, (p_i * 0.67) % (2.0 * math.pi)), (sc * 1.25, sc * 0.95, sc * 0.75), peb_grp,
        )
    _delete_hierarchy(peb_template)

    # 7 Tảng đá sừng đen nhọn lớn (cao 2,7–4,2 m, tự nạp `e2_horn_stone.glb` từ parts/)
    horns_grp = group(ctx, "SNBF_horn_stones", stream_parent)
    horn_glb = find_sculpt_path(ctx, ("e2_horn_stone.glb",), ("horn_stone", "horn"))
    if horn_glb is not None:
        horn_tpl = import_sculpt(
            ctx, horn_glb, "_tpl_horn_stone", decimate=0.90, max_tris=4_200,
            width=2.65, depth=1.65, height=3.25, override_mat=horn_mat_override,
        )
    else:
        horn_tpl = _build_procedural_horn_stone(ctx, "_tpl_horn_stone", mat_key=horn_mat_override or "horn_basalt")

    for h_idx, (hx, hy, hz, h_rz_deg, h_sc) in enumerate(HORN_STONES_SPEC):
        inst = _instance_from_template(
            ctx,
            horn_tpl,
            f"SNBF_horn_stone_{h_idx}",
            (hx, hy, hz),
            (0.0, 0.0, math.radians(h_rz_deg)),
            (h_sc, h_sc, h_sc),
            horns_grp,
        )
        inst["is_sculpt"] = True
        inst["sculpt_kind"] = "e2_horn_stone"

    _delete_hierarchy(horn_tpl)
    return {
        "water": water_grp,
        "waterfall": wf_grp,
        "pebbles": peb_grp,
        "horn_stones": horns_grp,
    }


# ---------------- 4. Đại thụ Dầu Rái cổ thụ rễ bạnh cao 30 m ----------------

def _add_tapered_tube(bm: bmesh.BMesh, pts: list[Vector], radii: list[float], sides: int = 10):
    rings = []
    for idx, (pt, rad) in enumerate(zip(pts, radii)):
        if idx < len(pts) - 1:
            tang = (pts[idx + 1] - pt).normalized()
        else:
            tang = (pt - pts[idx - 1]).normalized()
        up_ref = Vector((1.0, 0.0, 0.0)) if abs(tang.z) > 0.92 else Vector((0.0, 0.0, 1.0))
        u_ax = tang.cross(up_ref).normalized()
        v_ax = tang.cross(u_ax).normalized()
        ring = [bm.verts.new(pt + (u_ax * math.cos(2.0 * math.pi * k / sides) + v_ax * math.sin(2.0 * math.pi * k / sides)) * rad)
                for k in range(sides)]
        rings.append(ring)
    c0 = bm.verts.new(pts[0])
    c1 = bm.verts.new(pts[-1])
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new([c0, rings[0][kn], rings[0][k]])
        for r_i in range(len(rings) - 1):
            bm.faces.new([rings[r_i][k], rings[r_i][kn], rings[r_i + 1][kn], rings[r_i + 1][k]])
        bm.faces.new([rings[-1][k], rings[-1][kn], c1])


def _add_foliage_dome(bm: bmesh.BMesh, center: Vector, rx: float, ry: float, rz: float, n_az: int = 12, n_el: int = 6, seed: float = 0.0):
    rings = []
    for ie in range(1, n_el):
        el = -0.38 * math.pi + (0.88 * math.pi) * (ie / n_el)
        cel, sel = math.cos(el), math.sin(el)
        ring = []
        for ia in range(n_az):
            az = 2.0 * math.pi * ia / n_az
            lobe = 1.0 + 0.16 * math.sin(3.0 * az + seed) * cel + 0.10 * math.cos(5.0 * az - seed)
            ring.append(bm.verts.new((
                center.x + rx * cel * math.cos(az) * lobe,
                center.y + ry * cel * math.sin(az) * lobe,
                center.z + rz * sel * (1.0 + 0.08 * math.sin(2.0 * az + seed)),
            )))
        rings.append(ring)
    vb = bm.verts.new((center.x, center.y, center.z - rz * 0.72))
    vt = bm.verts.new((center.x, center.y, center.z + rz * 1.04))
    for ia in range(n_az):
        ian = (ia + 1) % n_az
        bm.faces.new([vb, rings[0][ian], rings[0][ia]])
        for ie in range(len(rings) - 1):
            bm.faces.new([rings[ie][ia], rings[ie][ian], rings[ie + 1][ian], rings[ie + 1][ia]])
        bm.faces.new([rings[-1][ia], rings[-1][ian], vt])


def _build_procedural_dau_rai(ctx: Ctx, name: str, parent) -> bpy.types.Object:
    """Cây Dầu Rái cổ thụ cao 30 m, thân Ø 2,4 m, 9 rễ bạnh Ø 9,2 m, tán Ø 20 m phân tầng xanh thẫm."""
    tree_grp = group(ctx, name, parent)
    bm_wood = bmesh.new()

    # Thân chính có rãnh bạnh tự nhiên từ z=0 lên z=17.5 m
    n_az, n_z = 20, 16
    trunk_rings = []
    for iz in range(n_z + 1):
        fz = iz / n_z
        zz = fz * 17.5
        buttress_flare = 2.4 * ((1.0 - min(1.0, fz / 0.34)) ** 2.2)
        base_r = 1.22 * (1.0 - 0.36 * fz)
        ring = []
        for ia in range(n_az):
            a = 2.0 * math.pi * ia / n_az
            rib = max(0.0, math.cos(8.0 * a + 0.4 * math.sin(fz * 4.0))) ** 1.8
            rr = base_r + buttress_flare * (0.28 + 0.72 * rib)
            lean_x = 0.35 * math.sin(fz * math.pi)
            ring.append(bm_wood.verts.new((lean_x + rr * math.cos(a), rr * math.sin(a), zz)))
        trunk_rings.append(ring)

    v_bot = bm_wood.verts.new((0.0, 0.0, -0.25))
    v_top = bm_wood.verts.new((0.1, 0.0, 17.8))
    for ia in range(n_az):
        ian = (ia + 1) % n_az
        bm_wood.faces.new([v_bot, trunk_rings[0][ian], trunk_rings[0][ia]])
        for iz in range(n_z):
            bm_wood.faces.new([trunk_rings[iz][ia], trunk_rings[iz][ian], trunk_rings[iz + 1][ian], trunk_rings[iz + 1][ia]])
        bm_wood.faces.new([trunk_rings[n_z][ia], trunk_rings[n_z][ian], v_top])

    # 9 cánh rễ bạnh bò dài ra Ø 9,4 m bám chặt bờ đất & mép suối
    for r_i in range(9):
        ang = 2.0 * math.pi * r_i / 9.0 + 0.18
        ca, sa = math.cos(ang), math.sin(ang)
        r_len = 4.3 + 0.55 * math.sin(r_i * 2.1)
        pts = [
            Vector((0.9 * ca, 0.9 * sa, 4.6)),
            Vector((2.1 * ca - 0.2 * sa, 2.1 * sa + 0.2 * ca, 2.1)),
            Vector((3.4 * ca + 0.25 * sa, 3.4 * sa - 0.25 * ca, 0.65)),
            Vector((r_len * ca, r_len * sa, -0.18)),
        ]
        _add_tapered_tube(bm_wood, pts, [0.58, 0.46, 0.32, 0.14], sides=8)

    # 7 cành đại vươn rộng nâng tầng tán 20 m lên đỉnh 30 m
    boughs = (
        ([Vector((0.1, 0.0, 15.8)), Vector((-3.6, -2.2, 19.6)), Vector((-6.8, -3.5, 23.2))], [0.68, 0.44, 0.20]),
        ([Vector((0.1, 0.0, 16.2)), Vector((3.8, -2.0, 20.2)), Vector((7.2, -3.0, 23.8))], [0.66, 0.42, 0.18]),
        ([Vector((0.1, 0.0, 16.5)), Vector((-2.8, 3.4, 21.0)), Vector((-5.6, 5.8, 24.8))], [0.64, 0.40, 0.18]),
        ([Vector((0.1, 0.0, 16.8)), Vector((3.2, 3.2, 21.4)), Vector((6.0, 5.4, 25.2))], [0.64, 0.40, 0.18]),
        ([Vector((0.0, 0.0, 17.2)), Vector((-1.4, -0.8, 23.5)), Vector((-2.2, -1.2, 27.6))], [0.62, 0.38, 0.16]),
        ([Vector((0.0, 0.0, 17.2)), Vector((1.6, 0.9, 24.0)), Vector((2.0, 1.2, 28.0))], [0.60, 0.36, 0.15]),
        ([Vector((0.0, 0.0, 12.6)), Vector((-4.2, -1.2, 14.8)), Vector((-6.5, -1.8, 16.2))], [0.46, 0.30, 0.14]),
    )
    for b_pts, b_rads in boughs:
        _add_tapered_tube(bm_wood, b_pts, b_rads, sides=8)

    _finish(ctx, bm_wood, f"{name}_trunk", "dau_rai_bark", tree_grp, uv_scale=0.32, smooth=True)

    # Tán lá xanh thẫm nhiều tầng (tổng cao 30,2 m, rộng Ø 20 m đúng concept & e2_dau_rai_tree.png)
    bm_leaf = bmesh.new()
    canopy_clusters = (
        (Vector((0.0, 0.0, 28.5)), 4.6, 4.2, 2.0, 1.0),
        (Vector((-2.6, -1.4, 27.2)), 4.2, 3.8, 1.9, 2.1),
        (Vector((2.5, 1.2, 27.4)), 4.2, 3.8, 1.9, 3.2),
        (Vector((-6.6, -3.4, 23.6)), 4.4, 3.8, 1.8, 4.3),
        (Vector((7.0, -2.8, 24.0)), 4.4, 3.8, 1.8, 5.4),
        (Vector((-5.4, 5.4, 25.0)), 4.3, 3.9, 1.8, 6.5),
        (Vector((5.8, 5.0, 25.4)), 4.3, 3.9, 1.8, 7.6),
        (Vector((-6.4, -1.8, 16.6)), 3.8, 3.4, 1.6, 8.7),
        (Vector((4.8, -2.6, 17.8)), 3.6, 3.2, 1.5, 9.8),
        (Vector((0.2, -3.4, 20.6)), 4.0, 3.5, 1.7, 10.9),
        (Vector((-0.4, 3.8, 21.6)), 4.2, 3.6, 1.7, 12.0),
    )
    for c_pos, rx, ry, rz, sd in canopy_clusters:
        _add_foliage_dome(bm_leaf, c_pos, rx, ry, rz, n_az=12, n_el=6, seed=sd)
    _finish(ctx, bm_leaf, f"{name}_canopy", "dau_rai_leaf", tree_grp, uv_scale=0.35, smooth=True)
    return tree_grp


def build_ancient_dau_rai_tree(ctx: Ctx, tree_parent) -> bpy.types.Object:
    """Nạp `e2_dau_rai_tree.glb` từ `parts/` nếu có (xoay XYZ mặt -Y về camera), ngược lại dựng procedural 30 m."""
    glb_path = find_sculpt_path(ctx, ("e2_dau_rai_tree.glb",), ("dau_rai",))
    if glb_path is not None:
        ob = import_sculpt(
            ctx, glb_path, "SNBF_dau_rai_tree", decimate=0.85, max_tris=115_000,
            height=30.2, width=20.0, depth=19.5,
        )
        ob.rotation_mode = "XYZ"
        ob.location = TREE_POS
        ob.rotation_euler = (0.0, 0.0, CAM_AZ_RAD)
        ob.parent = tree_parent
    else:
        ob = _build_procedural_dau_rai(ctx, "SNBF_dau_rai_tree", tree_parent)
        ob.rotation_mode = "XYZ"
        ob.location = TREE_POS
        ob.rotation_euler = (0.0, 0.0, CAM_AZ_RAD)
    ob["is_sculpt"] = True
    ob["sculpt_kind"] = "e2_dau_rai_tree"
    return ob


# ---------------- 5. Thảm ráy + dương xỉ + lan tím (~30), Cây rừng nền (~12) & Dây leo rủ (~22) ----------------

def _build_procedural_fern_orchid(ctx: Ctx, name: str) -> bpy.types.Object:
    """Bụi ráy lá to hình tim + dương xỉ xòe + nhành phong lan tím (`e2_tropical_fern_orchid` fallback, mặt trước -Y)."""
    grp = group(ctx, name, None)
    bm_leaf = bmesh.new()
    # 5 tàu lá ráy to hình tim nghiêng xòe về phía trước (-Y) & hai bên
    taro_specs = (
        (-0.45, -0.35, 1.45, 0.55, 0.42),
        (0.42, -0.38, 1.52, -0.50, 0.40),
        (0.0, -0.15, 1.78, 0.05, 0.30),
        (-0.68, 0.15, 1.25, 0.95, 0.48),
        (0.66, 0.18, 1.28, -0.92, 0.48),
    )
    for tx, ty, th, yaw, tilt in taro_specs:
        _add_tapered_tube(bm_leaf, [Vector((0.0, 0.0, 0.0)), Vector((tx * 0.6, ty * 0.6, th * 0.65)), Vector((tx, ty, th))], [0.045, 0.032, 0.020], sides=5)
        rot_m = Euler((tilt, 0.0, yaw), "XYZ").to_matrix()
        tip = Vector((tx, ty, th))
        # Bản lá ráy hình mũi tên / trái tim
        local_pts = [
            Vector((0.0, 0.18, 0.02)),
            Vector((-0.34, 0.32, 0.05)),
            Vector((-0.42, -0.15, 0.0)),
            Vector((0.0, -0.78, -0.12)),
            Vector((0.42, -0.15, 0.0)),
            Vector((0.34, 0.32, 0.05)),
        ]
        vc = bm_leaf.verts.new(tip + rot_m @ Vector((0.0, -0.15, 0.02)))
        ring = [bm_leaf.verts.new(tip + rot_m @ lp) for lp in local_pts]
        for i in range(len(ring)):
            bm_leaf.faces.new([vc, ring[i], ring[(i + 1) % len(ring)]])

    # 8 tàu dương xỉ uốn cong xòe xung quanh gốc
    for f_i in range(8):
        az = -math.pi * 0.5 + (f_i - 3.5) * 0.42
        ca, sa = math.cos(az), math.sin(az)
        v0 = bm_leaf.verts.new((0.08 * ca, 0.08 * sa, 0.12))
        v1 = bm_leaf.verts.new((0.65 * ca - 0.16 * sa, 0.65 * sa + 0.16 * ca, 0.72))
        v2 = bm_leaf.verts.new((1.18 * ca, 1.18 * sa, 0.52))
        v3 = bm_leaf.verts.new((0.65 * ca + 0.16 * sa, 0.65 * sa - 0.16 * ca, 0.72))
        bm_leaf.faces.new([v0, v1, v2, v3])

    _finish(ctx, bm_leaf, f"{name}_foliage", "taro_leaf", grp, uv_scale=0.5, smooth=True)

    # Chùm hoa phong lan tím rủ ở mặt trước (-Y)
    bm_orc = bmesh.new()
    for o_i in range(5):
        ox = -0.36 + 0.18 * o_i
        oy = -0.52 - 0.08 * (o_i % 2)
        oz = 0.48 + 0.12 * math.sin(o_i * 1.4)
        _add_foliage_dome(bm_orc, Vector((ox, oy, oz)), 0.13, 0.13, 0.11, n_az=6, n_el=3, seed=o_i)
    _finish(ctx, bm_orc, f"{name}_orchids", "orchid_purple", grp, uv_scale=0.6, smooth=True)
    return grp


def _build_procedural_canopy_tree(ctx: Ctx, name: str) -> bpy.types.Object:
    """Cây rừng nhiệt đới nền cao ~7,5 m (`e2_jungle_canopy_tree` fallback, mặt trước -Y)."""
    grp = group(ctx, name, None)
    bm_t = bmesh.new()
    _add_tapered_tube(bm_t, [Vector((0.0, 0.0, 0.0)), Vector((0.0, -0.1, 2.4)), Vector((0.0, 0.0, 4.4))], [0.34, 0.22, 0.12], sides=7)
    for b_ang in (-2.2, -0.8, 0.7, 2.1):
        ca, sa = math.cos(b_ang), math.sin(b_ang)
        _add_tapered_tube(bm_t, [Vector((0.0, 0.0, 3.4)), Vector((1.5 * ca, 1.5 * sa, 5.2))], [0.14, 0.06], sides=5)
    _finish(ctx, bm_t, f"{name}_trunk", "dau_rai_bark", grp, uv_scale=0.4, smooth=True)

    bm_c = bmesh.new()
    for cx, cy, cz, rx, rz, sd in (
        (0.0, -0.2, 6.2, 2.6, 1.45, 1.0),
        (-1.5, -0.5, 5.4, 2.0, 1.20, 2.2),
        (1.5, -0.4, 5.5, 2.0, 1.20, 3.4),
        (0.0, 1.3, 5.6, 2.1, 1.25, 4.6),
    ):
        _add_foliage_dome(bm_c, Vector((cx, cy, cz)), rx, rx * 0.92, rz, n_az=10, n_el=5, seed=sd)
    _finish(ctx, bm_c, f"{name}_crown", "jungle_leaf", grp, uv_scale=0.4, smooth=True)
    return grp


def build_tropical_flora_canopy_and_vines(ctx: Ctx, flora_parent) -> dict[str, bpy.types.Object]:
    """Dựng 30 bụi ráy/dương xỉ/lan tím, 12 cây rừng nền và 22 dây leo rủ vách đá."""
    # 1) 30 bụi ráy lá to + dương xỉ + lan tím phóng to rõ ở tiền cảnh (`SNBF_fern_orchid_0..29`)
    ferns_grp = group(ctx, "SNBF_fern_orchids", flora_parent)
    fern_glb = find_sculpt_path(ctx, ("e2_tropical_fern_orchid.glb",), ("fern", "orchid"))
    if fern_glb is not None:
        fern_tpl = import_sculpt(
            ctx, fern_glb, "_tpl_fern_orchid", decimate=0.78, max_tris=4_800,
            height=3.45, width=3.80, depth=3.45,
        )
    else:
        fern_tpl = _build_procedural_fern_orchid(ctx, "_tpl_fern_orchid")

    # 30 tọa độ phủ dày đặc góc trái-trước tiền cảnh, quanh rễ Dầu Rái và bờ phải đúng concept (tránh che cửa hang!)
    fern_positions = (
        # Cụm lớn bờ trái tiền cảnh & chân vách trái (15 bụi phóng to 1.25–1.65x)
        (-19.6, -14.8, 0.12, 1.58), (-17.0, -15.2, 0.10, 1.65), (-14.4, -14.6, 0.12, 1.62),
        (-11.8, -14.1, 0.14, 1.56), (-9.2, -13.5, 0.12, 1.48), (-6.8, -12.6, 0.10, 1.42),
        (-4.4, -11.6, 0.08, 1.35), (-18.6, -11.6, 0.22, 1.46), (-15.4, -11.2, 0.20, 1.40),
        (-12.2, -10.4, 0.22, 1.34), (-9.0, -9.5, 0.24, 1.30), (-6.6, -8.6, 0.28, 1.26),
        (-2.2, -9.6, 0.08, 1.28), (-0.4, -7.8, 0.06, 1.20), (-8.4, -5.8, 0.30, 1.24),
        # Bờ phải tiền cảnh (15 bụi thấp/xòe dọc bờ suối phải, chừa thoáng hành lang nhìn vào cửa hang!)
        (13.2, -10.8, 0.10, 1.45), (15.8, -11.2, 0.12, 1.52), (18.4, -10.8, 0.12, 1.48),
        (20.0, -8.8, 0.16, 1.42), (18.0, -8.2, 0.16, 1.36), (15.4, -8.0, 0.16, 1.32),
        (19.8, -5.8, 0.22, 1.34), (17.6, -5.4, 0.20, 1.26), (19.8, -2.8, 0.26, 1.28),
        (19.8, 0.4, 0.32, 1.22), (19.8, 3.8, 0.36, 1.18), (16.4, 0.2, 0.28, 1.16),
        (13.6, 1.8, 0.30, 1.12), (-1.2, -5.2, 0.20, 1.18), (-19.8, -8.4, 0.26, 1.40),
    )
    for f_idx, (fx, fy, fz, fsc) in enumerate(fern_positions):
        yaw = CAM_AZ_RAD + 0.22 * math.sin(f_idx * 1.9)
        inst = _instance_from_template(
            ctx, fern_tpl, f"SNBF_fern_orchid_{f_idx}",
            (fx, fy, fz), (0.0, 0.0, yaw), (fsc, fsc, fsc), ferns_grp,
        )
        inst["is_sculpt"] = True
        inst["sculpt_kind"] = "e2_tropical_fern_orchid"
    _delete_hierarchy(fern_tpl)

    # 2) 12 Cây rừng nhiệt đới tán xanh nền (`SNBF_canopy_tree_0..11`, dời khỏi hành lang nhìn vào cửa hang!)
    trees_grp = group(ctx, "SNBF_canopy_trees", flora_parent)
    tree_glb = find_sculpt_path(ctx, ("e2_jungle_canopy_tree.glb",), ("canopy_tree", "jungle_canopy"))
    if tree_glb is not None:
        tree_tpl = import_sculpt(
            ctx, tree_glb, "_tpl_canopy_tree", decimate=0.80, max_tris=10_500,
            height=7.8, width=6.4, depth=6.2,
        )
    else:
        tree_tpl = _build_procedural_canopy_tree(ctx, "_tpl_canopy_tree")

    canopy_specs = (
        # Trên đỉnh vách trái
        (-18.6, -9.2, 17.3, 1.15), (-14.2, -5.6, 17.8, 1.22), (-17.5, 1.2, 17.9, 1.18),
        (-12.2, 4.8, 17.6, 1.12), (-9.6, -1.8, 17.2, 1.05),
        # Trên đỉnh vòm hang & sườn núi sau
        (1.4, 8.8, 17.8, 1.18), (6.8, 9.0, 17.9, 1.22), (12.2, 8.2, 17.4, 1.18),
        # Trên vách vai phải lùi sau & mép phải ngoài (0 cây chắn trước cửa hang!)
        (16.6, 6.2, 16.4, 1.12), (18.8, 3.8, 11.8, 1.06),
        (19.6, -9.4, 0.25, 1.02), (20.2, -1.8, 0.42, 0.96),
    )
    for t_idx, (tx, ty, tz, tsc) in enumerate(canopy_specs):
        yaw = CAM_AZ_RAD + 0.25 * math.cos(t_idx * 2.3)
        inst = _instance_from_template(
            ctx, tree_tpl, f"SNBF_canopy_tree_{t_idx}",
            (tx, ty, tz), (0.0, 0.0, yaw), (tsc, tsc, tsc), trees_grp,
        )
        inst["is_sculpt"] = True
        inst["sculpt_kind"] = "e2_jungle_canopy_tree"
    _delete_hierarchy(tree_tpl)

    # 3) 34 Dây leo rừng già dày đặc rủ dọc trán vòm hang & vách đá (`SNBF_vine_0..33`)
    vines_grp = group(ctx, "SNBF_vines", flora_parent)
    vine_anchors = (
        # Vách trái (10 dây)
        (-20.2, -13.8, 17.4, 11.5), (-18.4, -14.0, 17.5, 13.0), (-16.2, -13.9, 17.4, 10.5),
        (-10.2, -11.8, 17.1, 8.6), (-12.2, -11.2, 17.2, 9.4), (-10.8, -7.5, 17.0, 9.8),
        (-21.2, -7.2, 17.2, 11.0), (-21.0, -2.4, 17.6, 10.2), (-15.0, -6.2, 17.8, 8.5),
        (-9.4, -5.2, 16.8, 8.8),
        # Trán vòm hang dày đặc (20 dây rủ viền vòm hang, chừa thông thoáng lòng vòm z < 7.8 m để thấy trọn nhũ đá / mũi khoan!)
        (-1.6, 0.45, 14.8, 8.6), (-0.8, 0.42, 15.6, 8.2), (0.0, 0.40, 16.2, 7.6),
        (0.9, 0.38, 16.8, 7.2), (1.8, 0.36, 17.2, 7.0), (2.6, 0.35, 17.5, 6.8),
        (3.4, 0.34, 17.7, 6.9), (4.2, 0.34, 17.8, 6.6), (4.9, 0.34, 17.9, 6.7),
        (5.6, 0.34, 17.9, 6.6), (6.3, 0.34, 17.8, 6.8), (7.1, 0.35, 17.7, 6.7),
        (7.9, 0.36, 17.5, 6.9), (8.7, 0.38, 17.2, 7.0), (9.5, 0.40, 16.8, 7.2),
        (10.3, 0.42, 16.2, 7.5), (11.1, 0.45, 15.6, 8.0), (11.9, 0.48, 15.0, 8.6),
        (-2.3, 0.52, 14.2, 9.2), (12.6, 0.55, 14.4, 9.0),
        # Vách vai phải (4 dây)
        (15.6, 2.8, 15.5, 8.8), (17.4, 0.6, 11.8, 7.4),
        (19.2, 0.8, 11.6, 7.2), (20.6, 2.4, 11.5, 7.6),
    )
    for v_idx, (vx, vy, vz_top, v_len) in enumerate(vine_anchors):
        bm_v = bmesh.new()
        pts = []
        rads = []
        n_seg = 7
        for s_i in range(n_seg + 1):
            fs = s_i / n_seg
            sway_x = 0.28 * math.sin(fs * math.pi * 2.2 + v_idx)
            sway_y = -0.22 * math.sin(fs * math.pi)
            pts.append(Vector((vx + sway_x, vy + sway_y, vz_top - fs * v_len)))
            rads.append(0.115 * (1.0 - 0.52 * fs))
        _add_tapered_tube(bm_v, pts, rads, sides=5)
        for lf_f in (0.35, 0.65, 0.88):
            lp = Vector((vx + 0.28 * math.sin(lf_f * math.pi * 2.2 + v_idx), vy - 0.22 * math.sin(lf_f * math.pi), vz_top - lf_f * v_len))
            _add_foliage_dome(bm_v, lp, 0.28, 0.24, 0.34, n_az=6, n_el=3, seed=v_idx + lf_f)
        _finish(ctx, bm_v, f"SNBF_vine_{v_idx}", "vine_wood", vines_grp, uv_scale=0.6, smooth=True)

    return {
        "ferns": ferns_grp,
        "canopy_trees": trees_grp,
        "vines": vines_grp,
    }
