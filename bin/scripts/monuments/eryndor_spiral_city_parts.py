r"""
Bộ hàm dựng Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (E1-B `eryndor-spiral-city`) —
dùng chung cho BẢN THẬT (`monuments/assemble_eryndor_spiral_city.py`) và BẢN CƠ KHÍ (`clockwork/eryndor_spiral_city_mechanism_parts.py`).

Nguồn: `docs/p_all/wave2_design.md` (mục E1-B, 0,089 m/px, sa bàn 64×64×48 m).
Ground truth 1:1:
  - `concepts/great_houses_locked_3d/concept_house_e1_eryndor_spiral_city_real_hero.jpg`
  - `concepts/great_houses_locked_3d/concept_house_e1_eryndor_spiral_city_clockwork_hero.jpg`

Chống spoil & Ruling (L1–L10 & mục E1-B.7):
  - Tuyệt đối không Tenka, không thiên thạch đen, không 12 pháp sư, không tĩnh thất ngầm.
  - Tháp đồng hồ thiên văn dùng lại `eryndor_parts.build_*` (P0) ở chế độ CHỈ-ĐỌC, bỏ vách đá vôi, tĩnh thất,
    cầu thang xoắn trong và giếng con lắc trong, decimate LOD ×0,4 để giữ tổng thành phố <= 600.000 tam giác.
  - Đèn đường & cửa sổ sáng ấm giới hạn emission <= 0,5.
  - Kiểm `parts/` nếu đã có mesh TRELLIS `.glb` (`e1b_snow_pine.glb`, `e1b_house_a.glb`, `e1b_house_b.glb`)
    thì nạp với `rotation_mode = 'XYZ'` TRƯỚC khi xoay, mặt trước hướng −Y xoay hướng tâm ra ngoài;
    chưa có thì dùng hình học sạch trên CPU để test chạy xanh 100%.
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
import eryndor_parts as ep  # noqa: E402  # CHỈ-ĐỌC (tuyệt đối không sửa eryndor_parts.py)

PROJECT_DIR = Path(r"E:\Akunarch\projects\eryndor-spiral-city")
REAL_PARTS_DIR = PROJECT_DIR / "parts"
CW_PARTS_DIR = PROJECT_DIR / "clockwork" / "parts"

# ---------------- Mốc kích thước chuẩn (m, Blender Z-up) ----------------
BASE_HALF = 32.0          # Bệ đá vuông 64 × 64 m
Z_BASE_BOT = 0.0          # Đáy bệ chính (có chân đế mỏng tới -0,4 m)
Z_BASE_TOP = 5.0          # Đỉnh bệ đá vuông cao 5 m

R_TIER1 = 25.0            # Vành 1 ngoài: Ø 50 m
Z_TIER1_TOP = 10.6        # Cao ~6 m tính từ chân gờ bệ

R_CANAL_OUT = 21.1        # Kênh băng rộng đúng 4,0 m giữa Vành 1 và Vành 2
R_CANAL_IN = 17.1
Z_CANAL_ICE = 9.95

R_TIER2 = 17.0            # Vành 2 giữa: Ø 34 m
Z_TIER2_TOP = 16.0        # +5,4~6 m

R_TIER3 = 10.0            # Vành 3 trong: Ø 20 m
Z_TIER3_TOP = 19.6        # +3,6~5 m

R_HILL_BASE = 9.4         # Đồi núi tuyết đỉnh Ø ~18,8 m ôm chân tháp
R_TOWER_PLINTH = 5.5      # Bệ tháp tròn Ø ~11,0 m
Z_TOWER_BASE = 22.4       # Chân tháp P0 (cao hơn Vành 3 2,8 m để lộ trọn đồi tuyết / 3 đại bánh răng đồi, đỉnh z ≈ 49,27 m)

GATE_THETA = math.radians(-38.0)  # Cổng vòm chính hướng về mặt tiền camera (+X, -Y)
BRIDGE_THETAS = (
    math.radians(-38.0),   # Cầu vòm chính trước cổng thành
    math.radians(-142.0),  # Cầu vòm bên trái
    math.radians(58.0),    # Cầu vòm bên phải
)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    is_clockwork: bool = False


# ---------------- Vật liệu PBR (100% có baseColorTexture + ORM + Normal, emit <= 0.5) ----------------

def _build_textured_emissive_mat(
    mat_name: str,
    tex_folder: str,
    base_rgb: tuple[float, float, float],
    emit_rgb: tuple[float, float, float],
    emit_strength: float = 0.40,
    rough_scale: float = 0.42,
    metallic: float = 0.08,
) -> bpy.types.Material:
    """Vật liệu PBR có texture đầy đủ kèm emissiveTexture giới hạn <= 0.5 (đúng Luật L2 & Golden Rule #6)."""
    emit_strength = min(float(emit_strength), 0.46)
    tdir = kit.POLY_DIR / "textures" / tex_folder
    res = 512
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    ao_p = tdir / "AO_2k.jpg"
    ao = kit.load_img_np(ao_p, res, is_data=True)[:, :, :1] if ao_p.exists() else np.ones_like(diff[:, :, :1])
    rough = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]

    luma = np.mean(diff, axis=2, keepdims=True)
    patina = np.clip(1.0 + (luma / max(1e-4, float(np.mean(luma))) - 1.0) * 0.32, 0.74, 1.26)
    col = np.clip(np.array(base_rgb, dtype=np.float32).reshape((1, 1, 3)) * patina * (0.62 + 0.38 * ao), 0.0, 1.0)
    emit_arr = np.clip(np.array(emit_rgb, dtype=np.float32).reshape((1, 1, 3)) * patina, 0.0, 1.0)
    r_val = np.clip(rough * rough_scale + 0.08, 0.08, 0.94)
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
        "stone_wall": ph("ES_stone_wall", "castle_wall_slates", base_override_linear=(0.30, 0.31, 0.34), contrast=1.35, ao_strength=0.6),
        "stone_trim": ph("ES_stone_trim", "old_stone_wall_02", base_override_linear=(0.42, 0.43, 0.46), contrast=1.25, ao_strength=0.55),
        "cobble": ph("ES_cobble", "mossy_cobblestone", base_override_linear=(0.36, 0.37, 0.40), contrast=1.3),
        "limestone": ph("ES_limestone", "cliff_side", base_override_linear=(0.24, 0.26, 0.30), contrast=1.45),
        "snow": ph("ES_snow", "painted_plaster_wall", base_override_linear=(0.90, 0.93, 0.97), rough_scale=0.84, rough_bias=0.06, contrast=0.65),
        "ice": kit.build_rippled_water_material(
            "ES_ice_canal",
            deep_rgb=(0.14, 0.34, 0.48),
            shallow_rgb=(0.42, 0.68, 0.82),
            caustic_rgb=(0.72, 0.88, 0.96),
            roughness=0.16,
            emit_strength=0.10,
        ),
        "plaster_warm": ph("ES_plaster_warm", "painted_plaster_wall", base_override_linear=(0.72, 0.66, 0.56), contrast=1.15),
        "timber_dark": ph("ES_timber_dark", "brown_planks_03", tint_rgb=(0.42, 0.28, 0.18), contrast=1.2),
        "slate_roof": ph("ES_slate_roof", "grey_roof_tiles_02", tint_rgb=(0.32, 0.35, 0.40), contrast=1.18),
        "pine_bark": ph("ES_pine_bark", "bark_brown_02", tint_rgb=(0.44, 0.30, 0.20), contrast=1.25),
        "pine_needle": ph("ES_pine_needle", "mossy_rock", base_override_linear=(0.06, 0.17, 0.11), rough_scale=0.9, contrast=1.4),
        "iron": ph("ES_iron", "metal_plate_02", base_override_linear=(0.08, 0.085, 0.095), metallic=0.86, rough_scale=0.82),
        "brass": ph("ES_brass", "metal_plate_02", base_override_linear=(0.76, 0.54, 0.19), metallic=0.95, rough_scale=0.52),
        "window_warm": _build_textured_emissive_mat(
            "ES_window_warm",
            "painted_plaster_wall",
            base_rgb=(0.94, 0.68, 0.28),
            emit_rgb=(0.96, 0.66, 0.24),
            emit_strength=0.42,
            rough_scale=0.38,
            metallic=0.06,
        ),
    }


# ---------------- Tiện ích hình học cơ bản ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
    e.rotation_mode = "XYZ"
    if parent is not None:
        e.parent = parent
    return e


def _finish(ctx: Ctx, bm, name, mat, parent, uv_scale=0.32, smooth=False, location=(0, 0, 0), rotation=(0, 0, 0)):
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


def box(ctx: Ctx, name: str, center, size, mat: str, parent, rot=(0, 0, 0), bevel=0.02, uv=0.32):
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


def lathe(ctx: Ctx, name: str, profile: list[tuple[float, float]], mat: str, parent,
          segments: int = 24, location=(0, 0, 0), rotation=(0, 0, 0), uv: float = 0.6, smooth: bool = True):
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


# ---------------- Nạp chi tiết nặn TRELLIS.2 (.glb) + Fallback CPU ----------------

def _drop_small_islands(me: bpy.types.Mesh, frac: float):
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


def find_sculpt_path(ctx: Ctx, stems: tuple[str, ...]) -> Path | None:
    """Tìm mesh TRELLIS `.glb` trong `parts/` hoặc `clockwork/parts/` theo các tên gợi ý."""
    dirs = (CW_PARTS_DIR, REAL_PARTS_DIR) if ctx.is_clockwork else (REAL_PARTS_DIR, CW_PARTS_DIR)
    for d in dirs:
        if not d.is_dir():
            continue
        for st in stems:
            exact = d / f"{st}.glb"
            if exact.is_file():
                return exact
        for p in sorted(d.glob("*.glb")):
            low = p.stem.lower()
            if any(st.lower() in low for st in stems):
                return p
    return None


def import_sculpt(
    ctx: Ctx,
    path: Path,
    name: str,
    max_tris: int = 5500,
    height: float | None = None,
    width: float | None = None,
    depth: float | None = None,
    min_island: float = 0.12,
) -> bpy.types.Object:
    """
    Nhập 1 mesh nặn (.glb TRELLIS.2), chuẩn hoá đáy-giữa về gốc (0, 0, 0),
    ép `rotation_mode = 'XYZ'` TRƯỚC khi xoay (Luật L6), giữ mặt trước hướng -Y,
    và decimate theo `max_tris` để kiểm soát chặt tổng tam giác khi nhân bản nhiều instance.
    """
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"{path.name}: không tìm thấy mesh nào khi import.")

    if len(meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for m in meshes:
            m.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
    else:
        ob = meshes[0]

    bpy.context.view_layer.update()
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.rotation_mode = "XYZ"  # Luật L6: gán XYZ trước mọi phép gán rotation_euler

    for o in list(new):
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
    sx_len = max(mx.x - mn.x, 1e-4)
    sy_len = max(mx.y - mn.y, 1e-4)
    sz_len = max(mx.z - mn.z, 1e-4)

    if height is not None and width is not None:
        kx = width / sx_len
        kz = height / sz_len
        ky = (depth / sy_len) if depth else 0.5 * (kx + kz)
    elif height is not None:
        k = height / sz_len
        kx = kz = k
        ky = (depth / sy_len) if depth else k
    elif width is not None:
        k = width / sx_len
        kx = kz = k
        ky = (depth / sy_len) if depth else k
    else:
        kx = ky = kz = 1.0

    ob.data.transform(
        Matrix.Diagonal((kx, ky, kz, 1.0))
        @ Matrix.Translation(-Vector(((mn.x + mx.x) * 0.5, (mn.y + mx.y) * 0.5, mn.z)))
    )

    ob.data.calc_loop_triangles()
    cur_tris = len(ob.data.loop_triangles)
    if cur_tris > max_tris:
        ratio = max(0.015, min(0.95, max_tris / float(cur_tris)))
        mod = ob.modifiers.new("decimate", "DECIMATE")
        mod.ratio = ratio
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.clear()
        old, ob.data = ob.data, me
        bpy.data.meshes.remove(old)

    ob.name = ob.data.name = name
    ob.rotation_mode = "XYZ"
    if ctx.is_clockwork:
        _retint_sculpt_copper_bronze(ob, name)
    return ob


def _retint_sculpt_copper_bronze(ob: bpy.types.Object, tag_name: str):
    """
    Chuyển toàn bộ texture của mesh TRELLIS (nhà khung gỗ & cây thông) ở bản cơ khí
    từ tuyết trắng sang đồng đỏ ấm / đồng thau cổ (giữ 100% chi tiết chạm khắc & cửa sổ vàng ấm, 0 tuyết trắng).
    """
    is_pine = "pine" in tag_name.lower()
    baked_dir = getattr(kit, "BAKED_DIR", PROJECT_DIR / "clockwork")
    new_mats = []
    for mi, orig_mat in enumerate(list(ob.data.materials)):
        if orig_mat is None or not orig_mat.use_nodes:
            new_mats.append(orig_mat)
            continue
        mat = orig_mat.copy()
        mat.name = f"{tag_name}_cw_mat_{mi}"
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Metallic"].default_value = 0.80 if is_pine else 0.74
            bsdf.inputs["Roughness"].default_value = 0.34 if is_pine else 0.38
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = min(0.42, float(bsdf.inputs["Emission Strength"].default_value))
            # Tìm node ảnh nối vào Base Color
            b_in = bsdf.inputs["Base Color"]
            tex_node = b_in.links[0].from_node if b_in.is_linked else None
            if tex_node is not None and tex_node.type == "TEX_IMAGE" and tex_node.image is not None:
                src_img = tex_node.image
                w, h = src_img.size
                if w > 0 and h > 0:
                    px = np.empty(w * h * 4, dtype=np.float32)
                    src_img.pixels.foreach_get(px)
                    arr = px.reshape((h, w, 4))
                    rgb = arr[:, :, :3]
                    luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
                    sat = np.max(rgb, axis=2) - np.min(rgb, axis=2)
                    if is_pine:
                        # Toàn bộ tán thông & lớp tuyết -> đồng đỏ / đồng vàng ấm ánh kim
                        out_r = np.clip(0.24 + 0.62 * luma, 0.08, 0.92)
                        out_g = np.clip(0.10 + 0.31 * luma, 0.04, 0.52)
                        out_b = np.clip(0.04 + 0.11 * luma, 0.02, 0.20)
                    else:
                        # Giữ cửa sổ cam ấm; đổi mái tuyết trắng -> ngói đồng đỏ ấm; tường/khung gỗ -> đồng cổ & đồng vàng
                        warm_win = (rgb[:, :, 0] > 0.58) & ((rgb[:, :, 0] - rgb[:, :, 2]) > 0.24)
                        snow_mask = (luma > 0.44) & (sat < 0.24) & (~warm_win)
                        out_r = np.where(snow_mask, 0.42 + 0.38 * luma, 0.18 + 0.56 * luma)
                        out_g = np.where(snow_mask, 0.15 + 0.18 * luma, 0.11 + 0.38 * luma)
                        out_b = np.where(snow_mask, 0.06 + 0.07 * luma, 0.05 + 0.14 * luma)
                        out_r = np.where(warm_win, 0.95, np.clip(out_r, 0.06, 0.92))
                        out_g = np.where(warm_win, 0.65, np.clip(out_g, 0.04, 0.68))
                        out_b = np.where(warm_win, 0.22, np.clip(out_b, 0.02, 0.28))
                    arr[:, :, 0] = out_r
                    arr[:, :, 1] = out_g
                    arr[:, :, 2] = out_b
                    out_path = Path(baked_dir) / f"{tag_name}_cw_copper_{mi}.png"
                    out_path.parent.mkdir(parents=True, exist_ok=True)
                    new_img = bpy.data.images.new(out_path.name, width=w, height=h, alpha=True)
                    new_img.pixels.foreach_set(arr.ravel())
                    new_img.filepath_raw = str(out_path)
                    new_img.file_format = "PNG"
                    new_img.save()
                    tex_node.image = new_img
            # Xoá các node ảnh ORM có metallic=0 của TRELLIS để Principled dùng độ bóng kim loại đồng
            for lk in list(bsdf.inputs["Metallic"].links):
                nt.links.remove(lk)
            for lk in list(bsdf.inputs["Roughness"].links):
                nt.links.remove(lk)
        new_mats.append(mat)
    ob.data.materials.clear()
    for m in new_mats:
        ob.data.materials.append(m)


def _join_children_to_single_mesh(ctx: Ctx, root_empty: bpy.types.Object, name: str) -> bpy.types.Object:
    """Gộp các mảnh của 1 mẫu template CPU thành 1 object duy nhất (gốc tại 0,0,0, mặt trước hướng -Y, XYZ)."""
    bpy.context.view_layer.update()
    meshes = [ch for ch in root_empty.children_recursive if ch.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    ob.rotation_mode = "XYZ"
    ob.name = ob.data.name = name
    for ch in list(root_empty.children_recursive):
        if ch.name in bpy.data.objects:
            bpy.data.objects.remove(ch, do_unlink=True)
    if root_empty.name in bpy.data.objects:
        bpy.data.objects.remove(root_empty, do_unlink=True)
    return ob


def build_snow_pine_template(ctx: Ctx, name: str = "ES_tpl_snow_pine") -> bpy.types.Object:
    """Fallback CPU: Thông phủ tuyết cao ~5,2 m (hoặc thông đồng đỏ ở bản cơ khí), đáy tại z=0, mặt trước -Y."""
    tmp = group(ctx, f"{name}_tmp", None)
    lathe(ctx, f"{name}_trunk", [(0.0, 0.0), (0.34, 0.0), (0.24, 1.3), (0.14, 4.4), (0.0, 4.8)], "pine_bark", tmp, segments=10)
    tiers = (
        (1.05, 1.95, 2.75),
        (1.90, 1.62, 3.55),
        (2.75, 1.26, 4.30),
        (3.55, 0.88, 4.95),
        (4.25, 0.50, 5.35),
    )
    for idx, (z0, rad, z1) in enumerate(tiers):
        prism(ctx, f"{name}_cone_{idx}", 9, rad, z0, z1, "pine_needle", tmp, r_top=0.06, rot=idx * 0.25, bevel=0.02)
        if not ctx.is_clockwork:
            prism(ctx, f"{name}_snow_{idx}", 9, rad * 0.94, z0 + (z1 - z0) * 0.34, z1 + 0.04, "snow", tmp,
                  r_top=0.05, rot=idx * 0.25 + 0.08, bevel=0.02)
    return _join_children_to_single_mesh(ctx, tmp, name)


def build_house_a_template(ctx: Ctx, name: str = "ES_tpl_house_a") -> bpy.types.Object:
    """Fallback CPU: Nhà khung gỗ 2 tầng bề ngang rộng (4,4×3,8×4,8 m), mái dốc phủ tuyết, cửa sổ sáng ấm ở mặt -Y."""
    tmp = group(ctx, f"{name}_tmp", None)
    box(ctx, f"{name}_plinth", (0.0, 0.0, 0.35), (4.4, 3.8, 0.70), "stone_wall", tmp, bevel=0.03)
    box(ctx, f"{name}_f1", (0.0, 0.0, 1.55), (4.2, 3.6, 1.70), "plaster_warm", tmp, bevel=0.02)
    box(ctx, f"{name}_f2", (0.0, -0.08, 3.05), (4.45, 3.85, 1.35), "plaster_warm", tmp, bevel=0.02)
    # Khung gỗ sẫm mặt trước (-Y) & gờ ngang
    box(ctx, f"{name}_beam_mid", (0.0, 0.0, 2.40), (4.52, 3.92, 0.14), "timber_dark", tmp, bevel=0.01)
    for sx in (-1.95, -0.65, 0.65, 1.95):
        box(ctx, f"{name}_post_{sx:+.2f}", (sx, -1.92, 2.25), (0.14, 0.12, 2.95), "timber_dark", tmp, bevel=0.01)
    # Cửa gỗ + 4 cửa sổ sáng ấm hướng về -Y (mặt trước chuẩn)
    box(ctx, f"{name}_door", (0.0, -1.82, 1.18), (0.82, 0.10, 1.45), "timber_dark", tmp, bevel=0.01)
    for wx in (-1.32, 1.32):
        box(ctx, f"{name}_win1_{wx:+.1f}", (wx, -1.82, 1.55), (0.72, 0.08, 0.78), "window_warm", tmp, bevel=0.01)
    for wx in (-1.28, 0.0, 1.28):
        box(ctx, f"{name}_win2_{wx:+.1f}", (wx, -1.94, 3.05), (0.68, 0.08, 0.76), "window_warm", tmp, bevel=0.01)
    # Mái dốc đôi + lớp tuyết phủ + ống khói đá
    bm = bmesh.new()
    hw, hd, z_eave, z_ridge = 2.45, 2.15, 3.68, 5.05
    pts = [
        (-hw, -hd, z_eave), (hw, -hd, z_eave),
        (hw, 0.0, z_ridge), (-hw, 0.0, z_ridge),
        (-hw, hd, z_eave), (hw, hd, z_eave),
    ]
    vs = [bm.verts.new(p) for p in pts]
    bm.faces.new([vs[0], vs[1], vs[2], vs[3]])
    bm.faces.new([vs[3], vs[2], vs[5], vs[4]])
    bm.faces.new([vs[0], vs[4], vs[5], vs[1]])
    bm.faces.new([vs[0], vs[3], vs[4]])
    bm.faces.new([vs[1], vs[5], vs[2]])
    _finish(ctx, bm, f"{name}_roof", "slate_roof", tmp, uv_scale=0.45)
    if not ctx.is_clockwork:
        box(ctx, f"{name}_snow_f", (0.0, -1.05, 4.44), (4.82, 2.15, 0.16), "snow", tmp, rot=(0.56, 0.0, 0.0), bevel=0.03)
        box(ctx, f"{name}_snow_b", (0.0, 1.05, 4.44), (4.82, 2.15, 0.16), "snow", tmp, rot=(-0.56, 0.0, 0.0), bevel=0.03)
    box(ctx, f"{name}_chimney", (1.45, 0.65, 4.75), (0.55, 0.55, 1.35), "stone_trim", tmp, bevel=0.02)
    return _join_children_to_single_mesh(ctx, tmp, name)


def build_house_b_template(ctx: Ctx, name: str = "ES_tpl_house_b") -> bpy.types.Object:
    """Fallback CPU: Nhà khung gỗ 3 tầng cao hẹp đầu hồi nhọn hướng -Y (3,2×3,8×6,6 m), cửa sổ vàng ấm."""
    tmp = group(ctx, f"{name}_tmp", None)
    box(ctx, f"{name}_plinth", (0.0, 0.0, 0.40), (3.2, 3.8, 0.80), "stone_wall", tmp, bevel=0.03)
    box(ctx, f"{name}_f1", (0.0, 0.0, 1.65), (3.0, 3.6, 1.70), "plaster_warm", tmp, bevel=0.02)
    box(ctx, f"{name}_f2", (0.0, -0.06, 3.20), (3.18, 3.75, 1.45), "plaster_warm", tmp, bevel=0.02)
    box(ctx, f"{name}_f3", (0.0, -0.12, 4.55), (3.32, 3.90, 1.30), "plaster_warm", tmp, bevel=0.02)
    for zz in (2.48, 3.92, 5.18):
        box(ctx, f"{name}_belt_{zz:.2f}", (0.0, -0.06, zz), (3.40, 3.98, 0.12), "timber_dark", tmp, bevel=0.01)
    # Cửa chính & cửa sổ 3 tầng ở mặt trước (-Y)
    box(ctx, f"{name}_door", (-0.55, -1.82, 1.25), (0.76, 0.10, 1.48), "timber_dark", tmp, bevel=0.01)
    box(ctx, f"{name}_win1", (0.68, -1.82, 1.58), (0.72, 0.08, 0.78), "window_warm", tmp, bevel=0.01)
    for wx in (-0.75, 0.75):
        box(ctx, f"{name}_win2_{wx:+.2f}", (wx, -1.94, 3.22), (0.66, 0.08, 0.82), "window_warm", tmp, bevel=0.01)
        box(ctx, f"{name}_win3_{wx:+.2f}", (wx, -2.08, 4.55), (0.62, 0.08, 0.78), "window_warm", tmp, bevel=0.01)
    # Đầu hồi nhọn hướng dọc trục Y (mặt tam giác nhọn nhìn thẳng ra -Y)
    bm = bmesh.new()
    hw, hd, z_eave, z_ridge = 1.85, 2.15, 5.18, 6.85
    pts = [
        (-hw, -hd, z_eave), (0.0, -hd, z_ridge), (hw, -hd, z_eave),
        (-hw, hd, z_eave), (0.0, hd, z_ridge), (hw, hd, z_eave),
    ]
    vs = [bm.verts.new(p) for p in pts]
    bm.faces.new([vs[0], vs[1], vs[2]])
    bm.faces.new([vs[5], vs[4], vs[3]])
    bm.faces.new([vs[0], vs[3], vs[4], vs[1]])
    bm.faces.new([vs[1], vs[4], vs[5], vs[2]])
    bm.faces.new([vs[0], vs[2], vs[5], vs[3]])
    _finish(ctx, bm, f"{name}_gable_roof", "slate_roof", tmp, uv_scale=0.45)
    box(ctx, f"{name}_attic_win", (0.0, -2.16, 5.75), (0.48, 0.08, 0.56), "window_warm", tmp, bevel=0.01)
    if not ctx.is_clockwork:
        box(ctx, f"{name}_snow_l", (-0.95, 0.0, 6.08), (2.05, 4.35, 0.14), "snow", tmp, rot=(0.0, -0.72, 0.0), bevel=0.03)
        box(ctx, f"{name}_snow_r", (0.95, 0.0, 6.08), (2.05, 4.35, 0.14), "snow", tmp, rot=(0.0, 0.72, 0.0), bevel=0.03)
    return _join_children_to_single_mesh(ctx, tmp, name)


# ---------------- Kiến trúc vòng thành vòm cuốn, đường dốc xoắn, cầu & đèn đường ----------------

def _build_pierced_arched_ring(
    ctx: Ctx,
    name: str,
    r_out: float,
    wall_thick: float,
    z0: float,
    z1: float,
    n_arches: int,
    parent: bpy.types.Object,
    skip_thetas: tuple[tuple[float, float], ...] = (),
):
    """
    Tường thành tròn có vòm cuốn xuyên thủng thật bằng bmesh (không dùng boolean chậm hay khối đặc giả):
    mỗi nhịp gồm 2 trụ pier và vòm bán nguyệt phía trên, kèm phào gờ đầu tường.
    """
    bm = bmesh.new()
    r_in = r_out - wall_thick
    h = z1 - z0
    arch_spring_z = z0 + h * 0.54
    arch_top_z = z0 + h * 0.84
    dth = 2.0 * math.pi / n_arches

    def _add_arc_band(a0: float, a1: float, zb: float, zt: float, ro: float, ri: float, n_sub: int = 3):
        ring_b_out, ring_b_in, ring_t_out, ring_t_in = [], [], [], []
        for s in range(n_sub + 1):
            ang = a0 + (a1 - a0) * (s / n_sub)
            ca, sa = math.cos(ang), math.sin(ang)
            ring_b_out.append(bm.verts.new((ro * ca, ro * sa, zb)))
            ring_b_in.append(bm.verts.new((ri * ca, ri * sa, zb)))
            ring_t_out.append(bm.verts.new((ro * ca, ro * sa, zt)))
            ring_t_in.append(bm.verts.new((ri * ca, ri * sa, zt)))
        for s in range(n_sub):
            bm.faces.new([ring_b_out[s], ring_b_out[s + 1], ring_t_out[s + 1], ring_t_out[s]])
            bm.faces.new([ring_b_in[s + 1], ring_b_in[s], ring_t_in[s], ring_t_in[s + 1]])
            bm.faces.new([ring_t_out[s], ring_t_out[s + 1], ring_t_in[s + 1], ring_t_in[s]])
            bm.faces.new([ring_b_in[s], ring_b_in[s + 1], ring_b_out[s + 1], ring_b_out[s]])
        bm.faces.new([ring_b_in[0], ring_b_out[0], ring_t_out[0], ring_t_in[0]])
        bm.faces.new([ring_b_out[-1], ring_b_in[-1], ring_t_in[-1], ring_t_out[-1]])

    for i in range(n_arches):
        th_c = i * dth
        # Kiểm tra nếu ô này nhường chỗ cho cổng chính hoặc đường dốc xoắn
        skipped = False
        for st_lo, st_hi in skip_thetas:
            diff = math.atan2(math.sin(th_c - 0.5 * (st_lo + st_hi)), math.cos(th_c - 0.5 * (st_lo + st_hi)))
            if abs(diff) <= 0.5 * (st_hi - st_lo):
                skipped = True
                break
        if skipped:
            continue

        th0 = th_c - 0.5 * dth
        th1 = th_c + 0.5 * dth
        pier_frac = 0.21
        open_a0 = th0 + dth * pier_frac
        open_a1 = th1 - dth * pier_frac

        # 2 trụ đá hai bên ô vòm (từ z0 tới arch_spring_z)
        _add_arc_band(th0, open_a0, z0, arch_spring_z, r_out, r_in, n_sub=1)
        _add_arc_band(open_a1, th1, z0, arch_spring_z, r_out, r_in, n_sub=1)

        # Vòm cuốn phía trên (từ arch_spring_z tới z1, đáy cuốn cong bán nguyệt tới arch_top_z)
        n_arch_seg = 8
        vo_bot, vi_bot, vo_top, vi_top = [], [], [], []
        for k in range(n_arch_seg + 1):
            t = k / n_arch_seg
            ang = th0 + (th1 - th0) * t
            ca, sa = math.cos(ang), math.sin(ang)
            if open_a0 <= ang <= open_a1:
                u = (ang - open_a0) / max(open_a1 - open_a0, 1e-5)
                zb = arch_spring_z + (arch_top_z - arch_spring_z) * math.sin(math.pi * u)
            else:
                zb = arch_spring_z
            vo_bot.append(bm.verts.new((r_out * ca, r_out * sa, zb)))
            vi_bot.append(bm.verts.new((r_in * ca, r_in * sa, zb)))
            vo_top.append(bm.verts.new((r_out * ca, r_out * sa, z1)))
            vi_top.append(bm.verts.new((r_in * ca, r_in * sa, z1)))
        for k in range(n_arch_seg):
            bm.faces.new([vo_bot[k], vo_bot[k + 1], vo_top[k + 1], vo_top[k]])
            bm.faces.new([vi_bot[k + 1], vi_bot[k], vi_top[k], vi_top[k + 1]])
            bm.faces.new([vo_top[k], vo_top[k + 1], vi_top[k + 1], vi_top[k]])
            bm.faces.new([vi_bot[k], vi_bot[k + 1], vo_bot[k + 1], vo_bot[k]])
        bm.faces.new([vi_bot[0], vo_bot[0], vo_top[0], vi_top[0]])
        bm.faces.new([vo_bot[-1], vi_bot[-1], vi_top[-1], vo_top[-1]])

    wall_obj = _finish(ctx, bm, name, "stone_wall", parent, uv_scale=0.28, smooth=False)
    # Gờ phào đá trên đỉnh tường vòm + lan can chắn
    prism(ctx, f"{name}_cornice", max(48, n_arches * 2), r_out + 0.28, z1 - 0.26, z1 + 0.14, "stone_trim",
          parent, r_in=r_in - 0.12, bevel=0.02, uv=0.35)
    prism(ctx, f"{name}_parapet", max(48, n_arches * 2), r_out + 0.16, z1 + 0.14, z1 + 0.86, "stone_trim",
          parent, r_in=r_out - 0.26, bevel=0.02, uv=0.35)
    return wall_obj


def _build_spiral_ramp_arc(
    ctx: Ctx,
    name: str,
    th0: float,
    th1: float,
    r0: float,
    r1: float,
    z0: float,
    z1: float,
    width: float,
    parent: bpy.types.Object,
    n_steps: int = 28,
):
    """Đường dốc xoắn lát đá nối giữa hai cao độ, có thành lan can đá hai bên (quét xoắn mượt)."""
    grp = group(ctx, f"{name}_grp", parent)
    bm_road = bmesh.new()
    bm_par = bmesh.new()
    slab_h = 0.55
    par_w = 0.28
    par_h = 0.78

    road_rings = []
    par_in_rings = []
    par_out_rings = []
    for i in range(n_steps + 1):
        t = i / n_steps
        th = th0 + (th1 - th0) * t
        rc = r0 + (r1 - r0) * t
        zc = z0 + (z1 - z0) * t
        ca, sa = math.cos(th), math.sin(th)
        ri, ro = rc - 0.5 * width, rc + 0.5 * width

        road_rings.append([
            bm_road.verts.new((ri * ca, ri * sa, zc - slab_h)),
            bm_road.verts.new((ro * ca, ro * sa, zc - slab_h)),
            bm_road.verts.new((ro * ca, ro * sa, zc)),
            bm_road.verts.new((ri * ca, ri * sa, zc)),
        ])
        par_in_rings.append([
            bm_par.verts.new((ri * ca, ri * sa, zc)),
            bm_par.verts.new(((ri + par_w) * ca, (ri + par_w) * sa, zc)),
            bm_par.verts.new(((ri + par_w) * ca, (ri + par_w) * sa, zc + par_h)),
            bm_par.verts.new((ri * ca, ri * sa, zc + par_h)),
        ])
        par_out_rings.append([
            bm_par.verts.new(((ro - par_w) * ca, (ro - par_w) * sa, zc)),
            bm_par.verts.new((ro * ca, ro * sa, zc)),
            bm_par.verts.new((ro * ca, ro * sa, zc + par_h)),
            bm_par.verts.new(((ro - par_w) * ca, (ro - par_w) * sa, zc + par_h)),
        ])

    def _skin_quad_tube(bm_target, rings):
        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                bm_target.faces.new([a[k], b[k], b[kn], a[kn]])
        bm_target.faces.new([rings[0][3], rings[0][2], rings[0][1], rings[0][0]])
        bm_target.faces.new([rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]])

    _skin_quad_tube(bm_road, road_rings)
    _skin_quad_tube(bm_par, par_in_rings)
    _skin_quad_tube(bm_par, par_out_rings)

    _finish(ctx, bm_road, f"{name}_deck", "cobble", grp, uv_scale=0.36)
    _finish(ctx, bm_par, f"{name}_parapets", "stone_trim", grp, uv_scale=0.38)
    return grp


def _build_canal_stone_arch_bridge(
    ctx: Ctx,
    name: str,
    theta: float,
    r_in: float,
    r_out: float,
    z_water: float,
    parent: bpy.types.Object,
):
    """Cầu vòm đá nhỏ bắc hướng tâm qua kênh băng rộng 4 m (vòm cuốn thật + thành cầu đá)."""
    g = group(ctx, name, parent)
    span = r_out - r_in + 0.9
    rc = 0.5 * (r_in + r_out)
    bw = 2.6
    bm = bmesh.new()
    n_seg = 14
    front_bot, front_top, back_bot, back_top = [], [], [], []
    for i in range(n_seg + 1):
        t = i / n_seg
        x_loc = -0.5 * span + span * t
        arch_u = max(0.0, 1.0 - ((t - 0.5) / 0.38) ** 2)
        zb = z_water + 0.05 + 1.15 * math.sqrt(arch_u) if abs(t - 0.5) < 0.38 else z_water - 0.15
        zt = z_water + 1.02 + 0.58 * math.sin(math.pi * t)
        front_bot.append(bm.verts.new((x_loc, -0.5 * bw, zb)))
        front_top.append(bm.verts.new((x_loc, -0.5 * bw, zt)))
        back_bot.append(bm.verts.new((x_loc, 0.5 * bw, zb)))
        back_top.append(bm.verts.new((x_loc, 0.5 * bw, zt)))
    for i in range(n_seg):
        bm.faces.new([front_bot[i], front_bot[i + 1], front_top[i + 1], front_top[i]])
        bm.faces.new([back_bot[i + 1], back_bot[i], back_top[i], back_top[i + 1]])
        bm.faces.new([front_top[i], front_top[i + 1], back_top[i + 1], back_top[i]])
        bm.faces.new([back_bot[i], back_bot[i + 1], front_bot[i + 1], front_bot[i]])
    bm.faces.new([back_bot[0], front_bot[0], front_top[0], back_top[0]])
    bm.faces.new([front_bot[-1], back_bot[-1], back_top[-1], front_top[-1]])
    body = _finish(ctx, bm, f"{name}_arch", "stone_trim", g, uv_scale=0.40)
    body.location = (rc * math.cos(theta), rc * math.sin(theta), 0.0)
    body.rotation_euler = (0.0, 0.0, theta)

    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        par = box(
            ctx, f"{name}_parapet_{tag}",
            (0.0, 0.0, 0.0), (span, 0.24, 0.58), "stone_wall", g, bevel=0.02,
        )
        off = Vector((rc, sgn * (0.5 * bw - 0.12), z_water + 1.62))
        off.rotate(Matrix.Rotation(theta, 3, "Z"))
        par.location = tuple(off)
        par.rotation_euler = (0.0, 0.0, theta)
    return g


def _build_street_lamp_template(ctx: Ctx, name: str = "ES_tpl_street_lamp") -> bpy.types.Object:
    """Đèn đường sắt rèn cổ điển cao 3,1 m kèm lồng kính vàng ấm (emission <= 0.46)."""
    tmp = group(ctx, f"{name}_tmp", None)
    lathe(ctx, f"{name}_post", [
        (0.0, 0.0), (0.18, 0.0), (0.15, 0.35), (0.07, 0.55), (0.055, 2.45), (0.13, 2.55), (0.0, 2.58)
    ], "iron", tmp, segments=10)
    prism(ctx, f"{name}_lantern_glass", 6, 0.19, 2.58, 3.00, "window_warm", tmp, bevel=0.01)
    prism(ctx, f"{name}_lantern_cap", 6, 0.25, 3.00, 3.22, "iron", tmp, r_top=0.02, bevel=0.01)
    return _join_children_to_single_mesh(ctx, tmp, name)


# ---------------- Các cụm lắp ráp chính ----------------

def build_square_plinth(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """
    Bệ đá vuông 64 × 64 m, cao 5 m (z: 0 -> 5 m), có gờ chỉ 2 lớp và bậc thang cổng chính mặt trước.
    Ở bản cơ khí (`ctx.is_clockwork=True`), toàn bộ tấm/vách đặc quanh 4 mặt bệ được lược bỏ hoàn toàn
    để khung giàn thép hở 4 mặt phơi lộ 100% 16 đại bánh răng và đường ống đồng đỏ!
    """
    g = group(ctx, "ES_base_plinth_grp", parent)
    # Khối lõi đặc (sẽ bị _drop("ES_base_core") tháo bỏ ở bản cơ khí)
    box(ctx, "ES_base_core", (0.0, 0.0, 2.35), (64.0, 64.0, 4.70), "stone_wall", g, bevel=0.05, uv=0.20)

    if not ctx.is_clockwork:
        box(ctx, "ES_base_footer", (0.0, 0.0, -0.20), (65.2, 65.2, 0.40), "stone_trim", g, bevel=0.04, uv=0.22)
        # Gờ chỉ lớp 1 (z = 2,55 m) & gờ chỉ lớp 2 trên đỉnh (z = 4,70 -> 5,00 m)
        box(ctx, "ES_base_molding_mid", (0.0, 0.0, 2.55), (64.7, 64.7, 0.38), "stone_trim", g, bevel=0.03, uv=0.25)
        box(ctx, "ES_base_cornice_low", (0.0, 0.0, 4.68), (64.8, 64.8, 0.28), "stone_trim", g, bevel=0.03, uv=0.25)
        box(ctx, "ES_base_cornice_top", (0.0, 0.0, 4.92), (65.4, 65.4, 0.22), "stone_trim", g, bevel=0.03, uv=0.25)

        # 4 trụ góc đá lớn + các bổ trụ dọc 4 cạnh
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                box(ctx, f"ES_base_corner_pier_{int(sx)}_{int(sy)}",
                    (sx * 31.5, sy * 31.5, 2.45), (1.8, 1.8, 4.95), "stone_trim", g, bevel=0.04, uv=0.28)
        for side_idx, (dx, dy) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
            for k in (-20.0, -10.0, 0.0, 10.0, 20.0):
                px = dx * 32.05 + dy * k
                py = dy * 32.05 + dx * k
                sz = (0.55, 1.15, 4.55) if dx != 0 else (1.15, 0.55, 4.55)
                box(ctx, f"ES_base_pilaster_{side_idx}_{int(k)}", (px, py, 2.32), sz, "stone_trim", g, bevel=0.03)

        # Lớp tuyết phủ dày mặt trên bệ 64×64 m (ngoài vòng thành Vành 1 Ø 50 m)
        bm = bmesh.new()
        n_grid = 28
        verts = []
        for iy in range(n_grid + 1):
            vy = -31.8 + 63.6 * (iy / n_grid)
            row = []
            for ix in range(n_grid + 1):
                vx = -31.8 + 63.6 * (ix / n_grid)
                rr = math.hypot(vx, vy)
                drift = 0.34 * max(0.0, (rr - 24.2) / 15.0) * (0.65 + 0.35 * mb.fbm3(vx * 0.14, vy * 0.14, 1.1, seed=3.1))
                zz = Z_BASE_TOP + 0.10 + drift
                row.append(bm.verts.new((vx, vy, zz)))
            verts.append(row)
        for iy in range(n_grid):
            for ix in range(n_grid):
                bm.faces.new([verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]])
        _finish(ctx, bm, "ES_base_snow_cap", "snow", g, uv_scale=0.14, smooth=True)

    # Bậc thang đá dẫn vào cổng vòm chính ở hướng GATE_THETA
    n_dir = Vector((math.cos(GATE_THETA), math.sin(GATE_THETA), 0.0))
    for st in range(6):
        r_step = R_TIER1 + 3.4 - st * 0.52
        z_step = Z_BASE_TOP + 0.15 + st * 0.14
        step_ob = box(
            ctx, f"ES_front_gate_step_{st}",
            (r_step * n_dir.x, r_step * n_dir.y, z_step),
            (0.62, 5.4 - st * 0.15, 0.28),
            "stone_trim", g, rot=(0.0, 0.0, GATE_THETA), bevel=0.02,
        )
        step_ob.rotation_mode = "XYZ"
    return g


def build_tier1_and_canal(ctx: Ctx, parent: bpy.types.Object, lamp_tpl: bpy.types.Object) -> bpy.types.Object:
    """
    Vành 1 (Ø 50 m, cao ~6 m), cổng vòm chính mặt trước, thềm phố ngoài, kênh băng rộng 4 m,
    3 cầu vòm đá bắc qua kênh, đoạn đầu đường dốc xoắn và 8 đèn đường.
    """
    g = group(ctx, "ES_tier1_grp", parent)
    # Tường vòm cuốn Vành 1 (36 nhịp vòm, chừa nhịp cổng chính ở GATE_THETA)
    _build_pierced_arched_ring(
        ctx, "ES_tier1_wall", R_TIER1, 1.35, Z_BASE_TOP, Z_TIER1_TOP, 36, g,
        skip_thetas=((GATE_THETA - 0.13, GATE_THETA + 0.13),),
    )

    # Khối mặt thềm Vành 1 (vòng ngoài kênh: R = 21,1 -> 24,8 m) + bờ kè kênh trong
    prism(ctx, "ES_tier1_terrace", 64, R_TIER1 - 0.25, Z_BASE_TOP + 0.1, Z_TIER1_TOP, "cobble", g,
          r_in=R_CANAL_OUT, bevel=0.02, uv=0.22)
    prism(ctx, "ES_canal_bed", 64, R_CANAL_OUT + 0.15, Z_BASE_TOP + 0.1, Z_CANAL_ICE - 0.35, "stone_wall", g,
          r_in=R_TIER2 - 0.2, bevel=0.01, uv=0.24)
    prism(ctx, "ES_canal_quay_outer", 64, R_CANAL_OUT + 0.28, Z_CANAL_ICE - 0.35, Z_TIER1_TOP + 0.32, "stone_trim", g,
          r_in=R_CANAL_OUT - 0.05, bevel=0.02)
    prism(ctx, "ES_canal_quay_inner", 64, R_CANAL_IN + 0.05, Z_CANAL_ICE - 0.35, Z_TIER1_TOP + 0.35, "stone_trim", g,
          r_in=R_CANAL_IN - 0.28, bevel=0.02)

    if not ctx.is_clockwork:
        # Tấm băng đóng băng trên kênh rộng 4 m + vành tuyết mỏng trên thềm Vành 1
        prism(ctx, "ES_ice_canal", 64, R_CANAL_OUT, Z_CANAL_ICE - 0.12, Z_CANAL_ICE, "ice", g,
              r_in=R_CANAL_IN, bevel=0.005, uv=0.18)
        prism(ctx, "ES_tier1_snow", 64, R_TIER1 - 0.35, Z_TIER1_TOP, Z_TIER1_TOP + 0.10, "snow", g,
              r_in=R_CANAL_OUT + 0.25, bevel=0.01, uv=0.18)
    else:
        # Bản cơ khí: bỏ băng, thay bằng lòng máng kim loại có 36 gờ sườn đồng hướng tâm
        prism(ctx, "ES_canal_metal_trough", 64, R_CANAL_OUT, Z_CANAL_ICE - 0.22, Z_CANAL_ICE - 0.06, "stone_wall", g,
              r_in=R_CANAL_IN, bevel=0.005, uv=0.25)
        bm_ribs = bmesh.new()
        rc_mid = 0.5 * (R_CANAL_OUT + R_CANAL_IN)
        rw = R_CANAL_OUT - R_CANAL_IN
        for i in range(36):
            th = 2.0 * math.pi * i / 36.0
            res = bmesh.ops.create_cube(bm_ribs, size=1.0)
            rot_m = Matrix.Rotation(th, 3, "Z")
            for v in res["verts"]:
                loc = Vector((rc_mid + v.co.x * rw, v.co.y * 0.18, Z_CANAL_ICE - 0.02 + v.co.z * 0.14))
                v.co = rot_m @ loc
        _finish(ctx, bm_ribs, "ES_canal_trough_ribs", "brass", g, uv_scale=0.6)

    # Cổng vòm đá cuốn tối có cầu đá dẫn vào ở mặt trước Vành 1 (bỏ hẳn tấm phát sáng vàng chữ nhật ở v1!)
    portal_g = group(ctx, "ES_front_portal", g)
    ca_g, sa_g = math.cos(GATE_THETA), math.sin(GATE_THETA)
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        th_p = GATE_THETA + sgn * 0.105
        box(ctx, f"ES_portal_tower_{tag}",
            ((R_TIER1 + 0.45) * math.cos(th_p), (R_TIER1 + 0.45) * math.sin(th_p), Z_BASE_TOP + 3.20),
            (1.95, 1.65, 6.40), "stone_wall", portal_g, rot=(0.0, 0.0, th_p), bevel=0.04)
    # Vòm cuốn đá bán nguyệt + hốc hầm cổng đá tối sâu bên trong
    bm_gate = bmesh.new()
    n_ga = 14
    w_half, arch_r, z_spr, z_top_g = 1.95, 1.95, Z_BASE_TOP + 2.85, Z_TIER1_TOP + 1.05
    xf, xb = 1.45, -1.45
    vf_in, vf_out, vb_in, vb_out = [], [], [], []
    for k in range(n_ga + 1):
        ang = math.pi * (k / n_ga)
        yy = -arch_r * math.cos(ang)
        zz = z_spr + arch_r * math.sin(ang)
        yy_o = -(arch_r + 0.85) * math.cos(ang)
        vf_in.append(bm_gate.verts.new((xf, yy, zz)))
        vf_out.append(bm_gate.verts.new((xf, yy_o, z_top_g)))
        vb_in.append(bm_gate.verts.new((xb, yy, zz)))
        vb_out.append(bm_gate.verts.new((xb, yy_o, z_top_g)))
    for k in range(n_ga):
        bm_gate.faces.new([vf_in[k], vf_in[k + 1], vf_out[k + 1], vf_out[k]])
        bm_gate.faces.new([vb_in[k + 1], vb_in[k], vb_out[k], vb_out[k + 1]])
        bm_gate.faces.new([vf_out[k], vf_out[k + 1], vb_out[k + 1], vb_out[k]])
        bm_gate.faces.new([vb_in[k], vb_in[k + 1], vf_in[k + 1], vf_in[k]])
    arch_ob = _finish(ctx, bm_gate, "ES_portal_arch_vault", "stone_trim", portal_g, uv_scale=0.36)
    arch_ob.location = (R_TIER1 * ca_g, R_TIER1 * sa_g, 0.0)
    arch_ob.rotation_euler = (0.0, 0.0, GATE_THETA)
    # Hốc lòng cổng tối tự nhiên + cầu dẫn đá có lan can hai bên nối từ mặt bệ vào thẳng vòm cổng
    box(ctx, "ES_portal_shadow_recess",
        ((R_TIER1 - 1.05) * ca_g, (R_TIER1 - 1.05) * sa_g, Z_BASE_TOP + 2.40),
        (0.45, 3.80, 4.60), "iron", portal_g, rot=(0.0, 0.0, GATE_THETA), bevel=0.02)
    box(ctx, "ES_portal_entry_bridge_deck",
        ((R_TIER1 + 2.35) * ca_g, (R_TIER1 + 2.35) * sa_g, Z_BASE_TOP + 0.55),
        (4.60, 4.20, 0.65), "cobble", portal_g, rot=(0.0, 0.0, GATE_THETA), bevel=0.03)
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        off_p = Vector(((R_TIER1 + 2.35), sgn * 1.95, Z_BASE_TOP + 1.18))
        off_p.rotate(Matrix.Rotation(GATE_THETA, 3, "Z"))
        box(ctx, f"ES_portal_entry_parapet_{tag}", tuple(off_p), (4.60, 0.34, 0.72),
            "stone_trim", portal_g, rot=(0.0, 0.0, GATE_THETA), bevel=0.02)

    # 3 cầu vòm đá bắc qua kênh băng
    for idx, b_th in enumerate(BRIDGE_THETAS):
        _build_canal_stone_arch_bridge(ctx, f"ES_canal_bridge_{idx}", b_th, R_CANAL_IN, R_CANAL_OUT, Z_CANAL_ICE, g)

    # Đoạn 1 đường dốc xoắn từ cổng chính (z = 5,8 m) lên mặt thềm Vành 1 (z = 10,6 m)
    _build_spiral_ramp_arc(
        ctx, "ES_spiral_ramp_t1",
        GATE_THETA + 0.16, GATE_THETA + 1.55,
        R_TIER1 - 1.55, R_TIER1 - 1.85,
        Z_BASE_TOP + 0.85, Z_TIER1_TOP + 0.02,
        width=2.5, parent=g, n_steps=24,
    )

    # 8 đèn đường dọc cầu & Vành 1 (dùng chính lamp_tpl làm ES_street_lamp_0 để không thừa object gốc ở 0,0,0)
    for i in range(8):
        th = GATE_THETA + 0.22 + i * (2.0 * math.pi / 8.0)
        rad = R_CANAL_OUT + 0.42
        if i == 0:
            ob = lamp_tpl
        else:
            ob = lamp_tpl.copy()
            ob.data = lamp_tpl.data
            ctx.scene.collection.objects.link(ob)
        ob.name = f"ES_street_lamp_{i}"
        ob.rotation_mode = "XYZ"
        ob.location = (rad * math.cos(th), rad * math.sin(th), Z_TIER1_TOP)
        ob.rotation_euler = (0.0, 0.0, th + math.pi * 0.5)
        ob.parent = g
    return g


def build_tier2(ctx: Ctx, parent: bpy.types.Object, lamp_tpl: bpy.types.Object) -> bpy.types.Object:
    """Vành 2 giữa (Ø 34 m, R = 17 m, z: 10,5 -> 16,0 m), đường dốc xoắn giữa & 7 đèn đường."""
    g = group(ctx, "ES_tier2_grp", parent)
    ramp_entry_th = GATE_THETA + 2.05
    _build_pierced_arched_ring(
        ctx, "ES_tier2_wall", R_TIER2, 1.25, Z_TIER1_TOP - 0.15, Z_TIER2_TOP, 28, g,
        skip_thetas=((ramp_entry_th - 0.16, ramp_entry_th + 0.16),),
    )
    prism(ctx, "ES_tier2_terrace", 56, R_TIER2 - 0.25, Z_TIER1_TOP - 0.10, Z_TIER2_TOP, "cobble", g,
          r_in=R_TIER3 - 0.25, bevel=0.02, uv=0.22)
    if not ctx.is_clockwork:
        prism(ctx, "ES_tier2_snow", 56, R_TIER2 - 0.35, Z_TIER2_TOP, Z_TIER2_TOP + 0.10, "snow", g,
              r_in=R_TIER3 + 0.15, bevel=0.01, uv=0.18)

    # Đường dốc xoắn từ bờ trong kênh Vành 1 (z = 10,6 m) lên mặt thềm Vành 2 (z = 16,0 m)
    _build_spiral_ramp_arc(
        ctx, "ES_spiral_ramp_t2",
        ramp_entry_th, ramp_entry_th + 1.85,
        R_TIER2 - 1.40, R_TIER2 - 1.65,
        Z_TIER1_TOP + 0.15, Z_TIER2_TOP + 0.02,
        width=2.3, parent=g, n_steps=24,
    )

    for j in range(7):
        idx = 8 + j
        th = -0.35 + j * (2.0 * math.pi / 7.0)
        rad = R_TIER2 - 0.75
        ob = lamp_tpl.copy()
        ob.data = lamp_tpl.data
        ob.name = f"ES_street_lamp_{idx}"
        ob.rotation_mode = "XYZ"
        ob.location = (rad * math.cos(th), rad * math.sin(th), Z_TIER2_TOP)
        ob.rotation_euler = (0.0, 0.0, th + math.pi * 0.5)
        ctx.scene.collection.objects.link(ob)
        ob.parent = g
    return g


def build_tier3(ctx: Ctx, parent: bpy.types.Object, lamp_tpl: bpy.types.Object) -> bpy.types.Object:
    """Vành 3 trong (Ø 20 m, R = 10 m, z: 15,9 -> 19,6 m), đường dốc xoắn lên bệ tháp & 5 đèn đường."""
    g = group(ctx, "ES_tier3_grp", parent)
    ramp_entry_th = GATE_THETA + 4.10
    _build_pierced_arched_ring(
        ctx, "ES_tier3_wall", R_TIER3, 1.15, Z_TIER2_TOP - 0.15, Z_TIER3_TOP, 20, g,
        skip_thetas=((ramp_entry_th - 0.22, ramp_entry_th + 0.22),),
    )
    prism(ctx, "ES_tier3_terrace", 48, R_TIER3 - 0.22, Z_TIER2_TOP - 0.10, Z_TIER3_TOP, "cobble", g,
          r_in=3.8, bevel=0.02, uv=0.22)
    if not ctx.is_clockwork:
        prism(ctx, "ES_tier3_snow", 48, R_TIER3 - 0.32, Z_TIER3_TOP, Z_TIER3_TOP + 0.10, "snow", g,
              r_in=R_TOWER_PLINTH, bevel=0.01, uv=0.18)

    # Đường dốc xoắn cuối từ Vành 2 (z = 16,0 m) lên Vành 3 (z = 19,6 m) và bậc dẫn lên bệ tháp (z = 21,2 m)
    _build_spiral_ramp_arc(
        ctx, "ES_spiral_ramp_t3",
        ramp_entry_th, ramp_entry_th + 1.95,
        R_TIER3 - 1.25, R_TOWER_PLINTH + 1.25,
        Z_TIER2_TOP + 0.15, Z_TIER3_TOP + 0.02,
        width=2.1, parent=g, n_steps=22,
    )
    _build_spiral_ramp_arc(
        ctx, "ES_spiral_ramp_summit",
        -1.15, -0.12,
        R_TOWER_PLINTH + 1.45, R_TOWER_PLINTH + 0.45,
        Z_TIER3_TOP + 0.02, Z_TOWER_BASE + 0.05,
        width=2.0, parent=g, n_steps=14,
    )

    for j in range(5):
        idx = 15 + j
        th = 0.20 + j * (2.0 * math.pi / 5.0)
        rad = R_TIER3 - 0.68
        ob = lamp_tpl.copy()
        ob.data = lamp_tpl.data
        ob.name = f"ES_street_lamp_{idx}"
        ob.rotation_mode = "XYZ"
        ob.location = (rad * math.cos(th), rad * math.sin(th), Z_TIER3_TOP)
        ob.rotation_euler = (0.0, 0.0, th + math.pi * 0.5)
        ctx.scene.collection.objects.link(ob)
        ob.parent = g
    return g


def build_houses_and_pines(
    ctx: Ctx,
    parent_base: bpy.types.Object,
    parent_t1: bpy.types.Object,
    parent_t2: bpy.types.Object,
    parent_t3: bpy.types.Object,
):
    """
    Nhân bản 3 mẫu chi tiết TRELLIS.2 (hoặc fallback CPU sạch):
      - `e1b_house_a`: 14 căn nhà 2 tầng bề ngang rộng (`ES_house_a_0..13`)
      - `e1b_house_b`: 12 căn nhà 3 tầng đầu hồi nhọn (`ES_house_b_0..11`) -> tổng 26 căn nhà
      - `e1b_snow_pine`: 45 cây thông phủ tuyết (`ES_snow_pine_0..44`) ở 4 góc bệ & 3 vành phố
    Toàn bộ đều gán `rotation_mode = 'XYZ'` trước khi xoay và đặt `rz = atan2(y, x) + pi/2` để mặt `-Y` hướng tâm ra ngoài!
    """
    p_house_a = find_sculpt_path(ctx, ("e1b_house_a", "house_a"))
    p_house_b = find_sculpt_path(ctx, ("e1b_house_b", "house_b"))
    p_pine = find_sculpt_path(ctx, ("e1b_snow_pine", "snow_pine"))

    ha_max = 2800 if ctx.is_clockwork else 4200
    hb_max = 2800 if ctx.is_clockwork else 4200
    pine_max = 1400 if ctx.is_clockwork else 2400

    tpl_ha = (
        import_sculpt(ctx, p_house_a, "ES_src_house_a", max_tris=ha_max, height=8.6, width=7.8, depth=6.6)
        if p_house_a is not None
        else build_house_a_template(ctx, "ES_src_house_a")
    )
    tpl_hb = (
        import_sculpt(ctx, p_house_b, "ES_src_house_b", max_tris=hb_max, height=10.8, width=6.0, depth=6.6)
        if p_house_b is not None
        else build_house_b_template(ctx, "ES_src_house_b")
    )
    tpl_pine = (
        import_sculpt(ctx, p_pine, "ES_src_snow_pine", max_tris=pine_max, height=9.4, width=5.4, depth=5.4)
        if p_pine is not None
        else build_snow_pine_template(ctx, "ES_src_snow_pine")
    )

    def _spawn(tpl: bpy.types.Object, inst_name: str, x: float, y: float, z: float, scale: float, parent: bpy.types.Object,
               use_first: bool = False) -> bpy.types.Object:
        if use_first:
            ob = tpl
        else:
            ob = tpl.copy()
            ob.data = tpl.data
            ctx.scene.collection.objects.link(ob)
        ob.name = inst_name
        ob.rotation_mode = "XYZ"
        rz = math.atan2(y, x) + math.pi * 0.5  # Mặt trước local -Y quay đúng hướng bán kính ra ngoài
        ob.location = (x, y, z)
        ob.rotation_euler = (0.0, 0.0, rz)
        ob.scale = (scale, scale, scale)
        ob.parent = parent
        return ob

    # --- 14 căn House A (4 căn dãy ngoài mặt bệ + 4 căn Vành 1 + 4 căn Vành 2 + 2 căn Vành 3) ---
    ha_specs: list[tuple[float, float, float, float, bpy.types.Object]] = []
    for deg, sc in ((-152.0, 1.02), (172.0, 0.98), (18.0, 1.00), (54.0, 1.04)):
        th = math.radians(deg)
        ha_specs.append((27.60 * math.cos(th), 27.60 * math.sin(th), Z_BASE_TOP, sc, parent_base))
    for deg, sc in ((-82.0, 0.98), (-12.0, 0.96), (92.0, 1.00), (-158.0, 0.96)):
        th = math.radians(deg)
        ha_specs.append((22.65 * math.cos(th), 22.65 * math.sin(th), Z_TIER1_TOP, sc, parent_t1))
    for deg, sc in ((-64.0, 0.96), (-14.0, 0.98), (58.0, 0.94), (-122.0, 0.95)):
        th = math.radians(deg)
        ha_specs.append((13.65 * math.cos(th), 13.65 * math.sin(th), Z_TIER2_TOP, sc, parent_t2))
    for deg, sc in ((-74.0, 0.84), (138.0, 0.84)):
        th = math.radians(deg)
        ha_specs.append((8.25 * math.cos(th), 8.25 * math.sin(th), Z_TIER3_TOP, sc, parent_t3))

    for i, (x, y, z, sc, par) in enumerate(ha_specs):
        _spawn(tpl_ha, f"ES_house_a_{i}", x, y, z, sc, par, use_first=(i == 0))

    # --- 12 căn House B (4 căn dãy ngoài mặt bệ + 4 căn Vành 1 + 3 căn Vành 2 + 1 căn Vành 3) ---
    hb_specs: list[tuple[float, float, float, float, bpy.types.Object]] = []
    for deg, sc in ((-168.0, 1.00), (154.0, 0.98), (36.0, 1.02), (72.0, 0.98)):
        th = math.radians(deg)
        hb_specs.append((27.80 * math.cos(th), 27.80 * math.sin(th), Z_BASE_TOP, sc, parent_base))
    for deg, sc in ((-106.0, 1.00), (8.0, 0.98), (118.0, 0.98), (-132.0, 0.96)):
        th = math.radians(deg)
        hb_specs.append((22.85 * math.cos(th), 22.85 * math.sin(th), Z_TIER1_TOP, sc, parent_t1))
    for deg, sc in ((-38.0, 0.98), (22.0, 0.96), (126.0, 0.94)):
        th = math.radians(deg)
        hb_specs.append((13.85 * math.cos(th), 13.85 * math.sin(th), Z_TIER2_TOP, sc, parent_t2))
    for deg, sc in ((-24.0, 0.82),):
        th = math.radians(deg)
        hb_specs.append((8.35 * math.cos(th), 8.35 * math.sin(th), Z_TIER3_TOP, sc, parent_t3))

    for i, (x, y, z, sc, par) in enumerate(hb_specs):
        _spawn(tpl_hb, f"ES_house_b_{i}", x, y, z, sc, par, use_first=(i == 0))

    # --- 45 cây thông cao 8–11 m tạo cụm rừng rậm ở 4 góc bệ (đặc biệt cụm góc tiền cảnh +X,-Y) & các kẽ kênh/vành ---
    pine_specs: list[tuple[float, float, float, float, bpy.types.Object]] = []
    # 1) 7 cây thông rậm ở góc phải (+X, -Y)
    for px, py, sc in (
        (29.4, -29.4, 1.12), (26.2, -29.8, 1.06), (29.8, -25.8, 1.08), (23.0, -28.8, 0.98),
        (28.8, -22.2, 1.02), (19.6, -29.2, 0.94), (25.4, -25.4, 1.08),
    ):
        pine_specs.append((px, py, Z_BASE_TOP + 0.05, sc, parent_base))
    # 2) 9 cây thông rậm ở đúng mũi góc tiền cảnh chính diện camera (-X, -Y)!
    for px, py, sc in (
        (-29.1, -29.1, 1.12), (-25.8, -29.3, 1.06), (-29.3, -25.8, 1.06), (-22.4, -28.8, 1.02),
        (-28.8, -22.2, 1.02), (-25.4, -25.4, 1.10), (-19.2, -29.0, 0.96), (-29.0, -19.0, 0.96),
        (-22.8, -25.6, 0.98),
    ):
        pine_specs.append((px, py, Z_BASE_TOP + 0.05, sc, parent_base))
    # 3) 6 cây góc sau-phải (+X, +Y)
    for px, py, sc in (
        (29.4, 29.4, 1.12), (25.8, 29.6, 1.04), (29.6, 25.4, 1.06), (22.2, 28.8, 0.96),
        (28.8, 21.8, 0.98), (25.2, 25.2, 1.06),
    ):
        pine_specs.append((px, py, Z_BASE_TOP + 0.05, sc, parent_base))
    # 4) 4 cây góc trái (-X, +Y)
    for px, py, sc in ((-29.2, 29.2, 1.10), (-25.4, 29.4, 1.00), (-29.4, 25.4, 1.02), (-25.2, 25.2, 0.96)):
        pine_specs.append((px, py, Z_BASE_TOP + 0.05, sc, parent_base))

    # 5) 9 cây dọc bờ kênh băng & Vành 1 (tập trung cụm tiền cảnh trái -65°..-125° & tiền cảnh phải -24°..+32°)
    for deg, rad, sc in (
        (-62.0, 23.6, 0.92), (-74.0, 16.5, 0.90), (-94.0, 23.8, 0.94),
        (-116.0, 16.5, 0.88), (-142.0, 23.8, 0.90), (-24.0, 23.6, 0.92),
        (24.0, 23.8, 0.90), (74.0, 23.8, 0.92), (144.0, 23.8, 0.90),
    ):
        th = math.radians(deg)
        pine_specs.append((rad * math.cos(th), rad * math.sin(th), Z_TIER1_TOP, sc, parent_t1))

    # 6) 6 cây trên Vành 2
    for deg, sc in ((-84.0, 0.88), (-52.0, 0.84), (-2.0, 0.86), (40.0, 0.88), (96.0, 0.85), (-148.0, 0.86)):
        th = math.radians(deg)
        pine_specs.append((15.35 * math.cos(th), 15.35 * math.sin(th), Z_TIER2_TOP, sc, parent_t2))

    # 7) 4 cây quanh chân đồi / bệ tháp Vành 3
    for deg, sc in ((-108.0, 0.80), (-48.0, 0.78), (18.0, 0.82), (76.0, 0.80)):
        th = math.radians(deg)
        pine_specs.append((9.10 * math.cos(th), 9.10 * math.sin(th), Z_TIER3_TOP, sc, parent_t3))

    assert len(pine_specs) == 45, f"Cần đúng 45 cây thông, hiện có {len(pine_specs)}"
    for i, (x, y, z, sc, par) in enumerate(pine_specs):
        _spawn(tpl_pine, f"ES_snow_pine_{i}", x, y, z, sc, par, use_first=(i == 0))


def build_summit_hill_and_tower(
    ctx: Ctx,
    parent_hill: bpy.types.Object,
    parent_tower: bpy.types.Object,
    tower_mats: dict | None = None,
    lod_ratio: float = 0.40,
) -> bpy.types.Object:
    """
    Đồi tuyết đỉnh (Ø ~14,4 m thu về bệ tháp tròn Ø ~11,2 m tại z = 21,2 m — thuần bmesh + fbm3, 0 dùng Cycles!)
    và Tháp Đồng Hồ Thiên Văn Eryndor P0 (tái sử dụng CHỈ-ĐỌC từ `eryndor_parts.py`, bỏ vách đá, bỏ tĩnh thất,
    bỏ cầu thang xoắn & giếng con lắc trong, áp LOD ×0,4 theo Ruling E1-B.7; đỉnh vươn tới z ≈ 48,1 m).
    """
    hill_g = group(ctx, "ES_summit_hill_grp", parent_hill)

    if not ctx.is_clockwork:
        # Đồi núi đá phủ tuyết trắng rực (Ø ~18,8 m) ôm quanh chân Tháp P0 + mỏm núi tuyết cao tới z ≈ 32 m phía sau-phải (+X, +Y)!
        n_a, n_z = 84, 22
        bm = bmesh.new()
        peak_th = math.radians(24.0)  # Hướng sau-phải (+X, +Y) ló đúng vai phải Tháp P0 dưới góc camera (-X, -Y)
        rings = []
        for iz in range(n_z):
            f = iz / (n_z - 1)  # f = 0 ở chóp/cổ cao, f = 1 ở chân đồi (z = 19,20 m)
            row = []
            for ia in range(n_a):
                th = 2.0 * math.pi * ia / n_a
                d_peak = abs(math.atan2(math.sin(th - peak_th), math.cos(th - peak_th)))
                peak_w = max(0.0, math.cos(min(math.pi * 0.5, d_peak / 1.05))) ** 1.6
                # Phía trước/trái cao tới z = 23,0 m ôm chân tháp; mỏm núi sau-phải vươn cao tới z = 32,0 m
                z_top_local = 22.85 + 9.15 * peak_w
                z = z_top_local - (z_top_local - 19.20) * f
                r_top_local = (R_TOWER_PLINTH - 0.15) if peak_w < 0.2 else (4.25 + 1.35 * (1.0 - peak_w))
                r_bot_local = R_HILL_BASE + 0.55 * peak_w
                base_r = r_top_local + (r_bot_local - r_top_local) * (f ** 0.76)
                ridge = abs(math.sin(th * 7.0 + 0.6)) * 0.55 + 0.85 * mb.fbm3(math.cos(th) * 2.6, math.sin(th) * 2.6, z * 0.28, seed=5.4)
                rr = base_r + ridge * (0.20 + 0.80 * math.sin(math.pi * min(1.0, f * 1.1)))
                zz = z + 0.35 * ridge * (1.0 - f)
                row.append(bm.verts.new((rr * math.cos(th), rr * math.sin(th), zz)))
            rings.append(row)
        top_c = bm.verts.new((1.8 * math.cos(peak_th), 1.8 * math.sin(peak_th), 23.20))
        bot_c = bm.verts.new((0.0, 0.0, 19.20))
        for ia in range(n_a):
            ian = (ia + 1) % n_a
            bm.faces.new([top_c, rings[0][ia], rings[0][ian]])
            for iz in range(n_z - 1):
                bm.faces.new([rings[iz][ia], rings[iz + 1][ia], rings[iz + 1][ian], rings[iz][ian]])
            bm.faces.new([bot_c, rings[-1][ian], rings[-1][ia]])
        hill_ob = _finish(ctx, bm, "ES_summit_snow_hill", "limestone", hill_g, uv_scale=0.18, smooth=False)
        hill_ob.data.materials.append(ctx.mats["snow"])
        for poly in hill_ob.data.polygons:
            # Phủ tuyết trắng sáng trên phần lớn sườn đồi & sống núi, lộ vách đá xám sẫm ở các mặt dựng đứng
            poly.material_index = 1 if poly.normal.z > 0.34 else 0

    # Bệ tháp tròn (thu gọn ở bản cơ khí R = 4,85 m để phơi lộ 100% 3 đại bánh răng đồi Ø 6,1–9,1 m bên dưới!)
    ter_r = 4.85 if ctx.is_clockwork else (R_TOWER_PLINTH + 0.55)
    prism(ctx, "ES_tower_terrace_slab", 48, ter_r, Z_TOWER_BASE - 0.26, Z_TOWER_BASE + 0.05,
          "stone_trim", hill_g, bevel=0.03, uv=0.28)
    prism(ctx, "ES_tower_terrace_parapet", 48, ter_r - 0.03, Z_TOWER_BASE + 0.05, Z_TOWER_BASE + 0.68,
          "stone_wall", hill_g, r_in=ter_r - 0.34, bevel=0.02, uv=0.32)

    # Tái sử dụng CHỈ-ĐỌC Tháp Eryndor P0 tại gốc (0,0,0) rồi dịch empty gốc lên Z_TOWER_BASE = 21,2 m
    er_mats = tower_mats if tower_mats is not None else ep.build_materials()
    er_ctx = ep.Ctx(ctx.scene, er_mats)
    tower_root = ep.group(er_ctx, "ES_p0_tower_root", parent_tower)
    tower_root.rotation_mode = "XYZ"

    before_tower = set(bpy.data.objects)
    ep.build_base_octagon(er_ctx, tower_root)
    ep.build_buttresses(er_ctx, tower_root)
    ep.build_entrance(er_ctx, tower_root)
    ep.build_lancet_windows(er_ctx, tower_root)
    ep.build_parapet(er_ctx, tower_root)
    ep.build_upper_body(er_ctx, tower_root)
    ep.build_clock_face(er_ctx, tower_root)
    ep.build_belfry(er_ctx, tower_root)
    ep.build_pinnacles(er_ctx, tower_root)
    ep.build_spire(er_ctx, tower_root)
    ep.build_armillary(er_ctx, tower_root)
    # BỎ: build_cliff, build_sanctuary, build_spiral_stair, build_shaft_and_pendulum (đúng Ruling E1-B.7 & chống spoil)

    tower_meshes = [o for o in bpy.data.objects if o not in before_tower and o.type == "MESH"]
    for o in tower_meshes:
        o.rotation_mode = "XYZ"
        if lod_ratio < 0.99 and len(o.data.polygons) > 220 and not o.name.startswith("ER_numeral_"):
            mod = o.modifiers.new("lod_p0", "DECIMATE")
            mod.ratio = lod_ratio
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            o.modifiers.clear()
            old, o.data = o.data, me
            bpy.data.meshes.remove(old)

    # Dịch cả tháp P0 lên cao độ z = 21,2 m (ngưỡng cửa z = 22,2 m, đỉnh hồn thiên nghi z ≈ 48,07 m)
    tower_root.location = (0.0, 0.0, Z_TOWER_BASE)
    return tower_root
