"""
Bộ hàm dựng Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối Dún Scáith
(E6 `singularity-dun-scaith`) — dùng chung cho BẢN THẬT (`monuments/assemble_singularity_dun_scaith.py`)
và BẢN CƠ KHÍ (`clockwork/singularity_dun_scaith_mechanism_parts.py`).

Nguồn: `docs/p_all/wave3_design.md` (mục E6, 0,063 m/px) & `concept_house_e6_dun_scaith_{real,clockwork}_hero.jpg`.
Bản v2 (CMP vòng 1):
  - Đa sắc độ đá bazan xám-nâu phong hoá tự nhiên `(0.21..0.34)` trên 4 mesh lục giác phân tầng cao độ.
  - Dải bọt sóng biển trắng xoá uốn lượn dọc hai chân vách đá bazan, quanh trụ cầu vòm và rẽ sóng mũi thuyền dài Celtic (`~1,6×`, dài `8,4 m`, xoay chuẩn trục sống thuyền để nổi rõ đầu rồng, khiên tròn & buồm kẻ sọc).
  - Đường dốc / bậc thang đá cong rộng `2,5 m` có tường kè vòm & lan can đá xám sáng ôm nổi bật mặt trước vách phải (dọn sạch cột bazan chắn tầm nhìn phía trước).
  - Phóng bề thế Lâu đài chính cửa Gothic 5 chóp nón (`16,2 × 15,0 × 23,8 m`, kèm 6 trụ bay `flying buttress` & tháp nón phụ) và Nhà cổng 2 tháp vuông (`16,9 × 6,8 × 17,6 m`); tăng kích thước & ánh lửa cam ấm (`emit = 0,49 <= 0,50`) cho 6 lư lửa sân lễ đài.
  - Giữ cố định ngọn giáo đỏ `Gáe Bulg` & xoáy cổ ngữ xanh tím (`SDS_spear_and_vortex`, `emission <= 0.50`) theo Quyết định Tác giả.
"""

from __future__ import annotations

import math
import random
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

SLUG = "singularity-dun-scaith"
PROJ_DIR = Path(r"E:\Akunarch\projects\singularity-dun-scaith")
REAL_PARTS_DIR = PROJ_DIR / "parts"
CW_PARTS_DIR = PROJ_DIR / "clockwork" / "parts"

# ---------------- mốc kích thước bao (m) ----------------
HALF_X = 34.0              # Bệ biển X = 68 m
HALF_Y = 23.0              # Bệ biển Y = 46 m
Z_SEA_BOT = -3.0           # Đáy mặt cắt nước biển
Z_SEA_SURF = 0.0           # Mặt biển chuẩn
Z_LEFT_TOP = 18.8          # Đỉnh khối vách bazan trái
Z_COURTYARD = 18.0         # Cao độ sân lễ đài khối phải
Z_CITADEL = 22.2           # Nền lâu đài Gothic tầng trên
Z_KEEP_APEX = 46.0         # Đỉnh chóp nón cao nhất lâu đài chính (~46 m, tổng span Z = 49 m <= 52 m)
ALTAR_CENTER = (16.0, -4.2, Z_COURTYARD)
KEEP_POS = (17.8, 8.8, Z_CITADEL)
GATEHOUSE_POS = (-20.6, -4.6, Z_LEFT_TOP)
LONGSHIP_POS = (-6.2, -9.6, 0.18)
CAM_AZ_RAD = math.radians(41.8)  # Hướng mặt -Y nhìn thẳng về camera (+6.8, -7.6)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    parts_dirs: tuple[Path, ...] = (REAL_PARTS_DIR, CW_PARTS_DIR)


# ---------------- vật liệu PBR (emission <= 0.5 theo Luật L2 & Quyết định Tác giả) ----------------

def _build_emissive_tex_mat(
    name: str,
    rgb_inner: tuple[float, float, float],
    rgb_outer: tuple[float, float, float],
    emit_strength: float = 0.42,
    swirl: bool = True,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.12
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Emission Strength"].default_value = min(0.50, emit_strength)

    w, h = 128, 128
    img = bpy.data.images.new(f"{name}_img", width=w, height=h, alpha=False)
    pixels = [0.0] * (w * h * 4)
    for iy in range(h):
        vy = (iy / (h - 1)) * 2.0 - 1.0
        for ix in range(w):
            vx = (ix / (w - 1)) * 2.0 - 1.0
            rad = min(1.0, math.hypot(vx, vy))
            ang = math.atan2(vy, vx)
            wave = 0.5 + 0.5 * math.sin(3.0 * ang - 7.5 * rad) if swirl else (1.0 - rad)
            t = max(0.0, min(1.0, 0.65 * wave + 0.35 * (1.0 - rad)))
            r = rgb_outer[0] * (1.0 - t) + rgb_inner[0] * t
            g = rgb_outer[1] * (1.0 - t) + rgb_inner[1] * t
            b = rgb_outer[2] * (1.0 - t) + rgb_inner[2] * t
            idx = (iy * w + ix) * 4
            pixels[idx] = r
            pixels[idx + 1] = g
            pixels[idx + 2] = b
            pixels[idx + 3] = 1.0
    img.pixels = pixels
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
    return {
        # 4 sắc độ đá bazan xám-nâu phong hoá tự nhiên (từ chân vách ướt tới đỉnh cột phong hoá sáng)
        "basalt_hex": ph("SDS_basalt_hex", "rock_face_03", base_override_linear=(0.22, 0.21, 0.195), contrast=1.38, ao_strength=0.55),
        "basalt_mid": ph("SDS_basalt_mid", "rock_face_03", base_override_linear=(0.27, 0.255, 0.235), contrast=1.35, ao_strength=0.52),
        "basalt_warm": ph("SDS_basalt_warm", "old_stone_wall_02", base_override_linear=(0.30, 0.28, 0.25), contrast=1.32, ao_strength=0.50),
        "basalt_light": ph("SDS_basalt_light", "rock_face_03", base_override_linear=(0.335, 0.315, 0.285), contrast=1.30, ao_strength=0.48),
        "basalt_dark": ph("SDS_basalt_dark", "rock_face_03", base_override_linear=(0.17, 0.165, 0.155), contrast=1.42, ao_strength=0.58),
        "fort_stone": ph("SDS_fort_stone", "castle_wall_slates", base_override_linear=(0.29, 0.285, 0.28), contrast=1.38, ao_strength=0.54),
        "fort_trim": ph("SDS_fort_trim", "old_stone_wall_02", base_override_linear=(0.38, 0.37, 0.35), contrast=1.28),
        "stair_stone": ph("SDS_stair_stone", "large_sandstone_blocks_01", base_override_linear=(0.42, 0.40, 0.37), contrast=1.25),
        "slate_cone": ph("SDS_slate_cone", "grey_roof_tiles_02", base_override_linear=(0.19, 0.22, 0.26), contrast=1.32),
        "courtyard_flag": ph("SDS_courtyard_flag", "mossy_cobblestone", base_override_linear=(0.32, 0.31, 0.295), contrast=1.32),
        "turf_grass": ph("SDS_turf_grass", "aerial_grass_rock", base_override_linear=(0.17, 0.28, 0.10), contrast=1.35, ao_strength=0.50),
        "heather_purple": ph("SDS_heather_purple", "large_sandstone_blocks_01", base_override_linear=(0.38, 0.18, 0.36), contrast=1.22),
        "storm_sea": ph("SDS_storm_sea", "metal_plate_02", base_override_linear=(0.06, 0.24, 0.28), metallic=0.18, rough_scale=0.22, contrast=1.18),
        "sea_foam": ph("SDS_sea_foam", "large_sandstone_blocks_01", base_override_linear=(0.88, 0.91, 0.93), rough_scale=0.42, contrast=1.08),
        "dark_timber": ph("SDS_dark_timber", "brown_planks_03", base_override_linear=(0.18, 0.115, 0.075), contrast=1.35),
        "sail_stripe": ph("SDS_sail_stripe", "large_sandstone_blocks_01", base_override_linear=(0.66, 0.60, 0.50), contrast=1.22),
        "iron_dark": ph("SDS_iron_dark", "metal_plate_02", base_override_linear=(0.12, 0.125, 0.14), metallic=0.84, rough_scale=0.56),
        "bronze_brazier": ph("SDS_bronze_brazier", "rusty_metal_03", base_override_linear=(0.44, 0.28, 0.12), metallic=0.82, rough_scale=0.48),
        "banner_cloth": ph("SDS_banner_cloth", "brown_planks_03", base_override_linear=(0.32, 0.16, 0.11), rough_scale=0.76, contrast=1.18),
        "crimson_spear": _build_emissive_tex_mat("SDS_crimson_spear_mat", (0.82, 0.07, 0.09), (0.40, 0.02, 0.03), emit_strength=0.40, swirl=False),
        "rune_vortex": _build_emissive_tex_mat("SDS_rune_vortex_mat", (0.40, 0.32, 0.94), (0.12, 0.09, 0.42), emit_strength=0.46, swirl=True),
        "brazier_fire": _build_emissive_tex_mat("SDS_brazier_fire_mat", (1.00, 0.62, 0.14), (0.76, 0.22, 0.03), emit_strength=0.49, swirl=False),
        "fire_glow_pool": _build_emissive_tex_mat("SDS_fire_glow_pool_mat", (0.82, 0.40, 0.10), (0.34, 0.16, 0.06), emit_strength=0.34, swirl=False),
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
    if parent is not None:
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
    mesh_pre_rot_z: float = 0.0,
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
    if abs(mesh_pre_rot_z) > 1e-6:
        ob.data.transform(Matrix.Rotation(mesh_pre_rot_z, 4, "Z"))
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
                            nd.inputs["Emission Strength"].default_value = 0.45
    return ob


# ---------------- đường cong cầu thang vách phải dùng chung ----------------

def cliff_stair_point(t: float) -> Vector:
    """Đường spline cầu thang/dốc cong ôm nổi bật mặt trước vách phải từ cổng sân (5.6, -6.2, 18.0)
    vòng rộng ra mặt tiền (15.0, -15.4, 9.8) rồi lượn xuống bến đá (2.2, -16.8, 1.05)."""
    if t < 0.5:
        u = t / 0.5
        x = (1.0 - u) ** 2 * 5.6 + 2.0 * (1.0 - u) * u * 10.6 + (u ** 2) * 15.0
        y = (1.0 - u) ** 2 * (-6.2) + 2.0 * (1.0 - u) * u * (-13.2) + (u ** 2) * (-15.4)
    else:
        u = (t - 0.5) / 0.5
        x = (1.0 - u) ** 2 * 15.0 + 2.0 * (1.0 - u) * u * 10.2 + (u ** 2) * 2.2
        y = (1.0 - u) ** 2 * (-15.4) + 2.0 * (1.0 - u) * u * (-17.8) + (u ** 2) * (-16.8)
    z = Z_COURTYARD * (1.0 - t) + 1.05 * t
    return Vector((x, y, z))


# ---------------- 1. Bệ biển bão 68 × 46 m, Bọt sóng trắng xoá & Thuyền dài Celtic 8,4 m ----------------

def _build_procedural_longship(ctx: Ctx, name: str, parent) -> bpy.types.Object:
    """Thuyền dài Celtic 8,4 m (`e6_celtic_longship` fallback, mặt trước mạn thuyền hướng -Y, trống người theo L4)."""
    ship_grp = group(ctx, name, parent)
    bm_h = bmesh.new()
    n_len = 18
    keel_pts = []
    gunwale_L, gunwale_R = [], []
    for i in range(n_len + 1):
        u = i / n_len
        x = -4.20 + 8.40 * u
        end_rise = 1.35 * (abs(2.0 * u - 1.0) ** 3.2)
        beam = 1.02 * math.sin(max(0.03, min(0.97, u)) * math.pi) ** 0.58
        keel_pts.append(bm_h.verts.new((x, 0.0, 0.06 + end_rise * 0.55)))
        gunwale_L.append(bm_h.verts.new((x, -beam, 0.86 + end_rise)))
        gunwale_R.append(bm_h.verts.new((x, beam, 0.86 + end_rise)))

    for i in range(n_len):
        bm_h.faces.new([keel_pts[i], keel_pts[i + 1], gunwale_L[i + 1], gunwale_L[i]])
        bm_h.faces.new([keel_pts[i + 1], keel_pts[i], gunwale_R[i], gunwale_R[i + 1]])
        bm_h.faces.new([gunwale_L[i], gunwale_L[i + 1], gunwale_R[i + 1], gunwale_R[i]])
    _finish(ctx, bm_h, f"{name}_hull", "dark_timber", ship_grp, uv_scale=0.5, smooth=True)

    box(ctx, f"{name}_mast", (0.0, 0.0, 2.90), (0.16, 0.16, 5.10), "dark_timber", ship_grp, bevel=0.015)
    box(ctx, f"{name}_yard", (0.0, -0.10, 4.85), (4.30, 0.12, 0.12), "dark_timber", ship_grp, bevel=0.015)
    box(ctx, f"{name}_prow_dragon", (4.30, 0.0, 2.65), (0.58, 0.26, 1.15), "dark_timber", ship_grp, rot=(0.0, 0.25, 0.0), bevel=0.03)
    box(ctx, f"{name}_sail", (0.0, -0.26, 3.25), (3.95, 0.12, 3.10), "sail_stripe", ship_grp, rot=(0.08, 0.0, 0.0), bevel=0.02)

    for s_i in range(9):
        sx = -2.60 + 0.65 * s_i
        sh_f = prism(ctx, f"{name}_shield_{s_i}", 12, 0.30, -0.04, 0.04, "bronze_brazier", ship_grp, bevel=0.01)
        sh_f.location = (sx, -0.92, 0.90)
        sh_f.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        box(ctx, f"{name}_oar_{s_i}", (sx, -1.48, 0.38), (0.06, 1.65, 0.07), "dark_timber", ship_grp, rot=(0.38, 0.0, 0.25), bevel=0.005)
    return ship_grp


def _add_foam_ribbon(
    ctx: Ctx,
    parent,
    name: str,
    pts_xy: list[tuple[float, float]],
    half_w: float,
    wave_fn,
    thickness: float = 0.26,
    crest_boost: float = 0.22,
) -> bpy.types.Object:
    """Dựng dải bọt sóng trắng xoá uốn lượn bám sát mặt sóng biển chân vách đá / mũi thuyền."""
    bm = bmesh.new()
    dense: list[Vector] = []
    for k in range(len(pts_xy) - 1):
        p0 = Vector((pts_xy[k][0], pts_xy[k][1], 0.0))
        p1 = Vector((pts_xy[k + 1][0], pts_xy[k + 1][1], 0.0))
        sub_n = max(4, int((p1 - p0).length / 0.85))
        for s in range(sub_n):
            if k > 0 and s == 0:
                continue
            u = s / sub_n
            dense.append(p0.lerp(p1, u))
    dense.append(Vector((pts_xy[-1][0], pts_xy[-1][1], 0.0)))

    rings = []
    n_tot = len(dense)
    for idx, p in enumerate(dense):
        if idx == 0:
            tg = (dense[1] - dense[0]).normalized()
        elif idx == n_tot - 1:
            tg = (dense[-1] - dense[-2]).normalized()
        else:
            tg = (dense[idx + 1] - dense[idx - 1]).normalized()
        nrm = Vector((-tg.y, tg.x, 0.0))
        t_end = math.sin(math.pi * min(0.96, max(0.04, idx / max(1, n_tot - 1)))) ** 0.38
        w_cur = half_w * (0.65 + 0.55 * t_end) * (1.0 + 0.22 * math.sin(idx * 1.35))
        zc = wave_fn(p.x, p.y) + crest_boost + 0.10 * math.sin(idx * 1.8)
        li = bm.verts.new((p.x - nrm.x * w_cur, p.y - nrm.y * w_cur, zc - 0.10))
        mid_t = bm.verts.new((p.x, p.y, zc + thickness * 0.72))
        ro = bm.verts.new((p.x + nrm.x * w_cur, p.y + nrm.y * w_cur, zc - 0.12))
        bot_m = bm.verts.new((p.x, p.y, zc - thickness))
        rings.append((li, mid_t, ro, bot_m))

    for i in range(len(rings) - 1):
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[i + 1]
        bm.faces.new([a0, b0, b1, a1])
        bm.faces.new([a1, b1, b2, a2])
        bm.faces.new([a2, b2, b3, a3])
        bm.faces.new([a3, b3, b0, a0])
    bm.faces.new([rings[0][0], rings[0][1], rings[0][2], rings[0][3]])
    bm.faces.new([rings[-1][3], rings[-1][2], rings[-1][1], rings[-1][0]])
    return _finish(ctx, bm, name, "sea_foam", parent, uv_scale=0.28, smooth=True)


def build_sea_and_longship(ctx: Ctx, sea_parent, ship_parent=None) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Dựng khối biển động 68 × 46 m (`SDS_storm_sea`), dải bọt sóng trắng xoá & thuyền dài Celtic 8,4 m."""
    sea_grp = group(ctx, "SDS_storm_sea", sea_parent)
    nx, ny = 52, 36
    xs = [-22.5 + (HALF_X - (-22.5)) * i / nx for i in range(nx + 1)]
    ys = [-HALF_Y + (2.0 * HALF_Y) * j / ny for j in range(ny + 1)]

    def wave_z(x: float, y: float) -> float:
        swell1 = 0.46 * math.sin(x * 0.26 + y * 0.31)
        swell2 = 0.26 * math.cos(x * 0.52 - y * 0.44 + 1.1)
        chop = 0.12 * math.sin(x * 1.15 + y * 0.95)
        return Z_SEA_SURF + swell1 + swell2 + chop

    bm_s = bmesh.new()
    t_grid, b_grid = [], []
    for y in ys:
        rt, rb = [], []
        for x in xs:
            rt.append(bm_s.verts.new((x, y, wave_z(x, y))))
            rb.append(bm_s.verts.new((x, y, Z_SEA_BOT)))
        t_grid.append(rt)
        b_grid.append(rb)

    for j in range(ny):
        for i in range(nx):
            bm_s.faces.new([t_grid[j][i], t_grid[j][i + 1], t_grid[j + 1][i + 1], t_grid[j + 1][i]])
            bm_s.faces.new([b_grid[j][i], b_grid[j + 1][i], b_grid[j + 1][i + 1], b_grid[j][i + 1]])
    for i in range(nx):
        bm_s.faces.new([b_grid[0][i], b_grid[0][i + 1], t_grid[0][i + 1], t_grid[0][i]])
        bm_s.faces.new([b_grid[ny][i + 1], b_grid[ny][i], t_grid[ny][i], t_grid[ny][i + 1]])
    for j in range(ny):
        bm_s.faces.new([b_grid[j + 1][0], b_grid[j][0], t_grid[j][0], t_grid[j + 1][0]])
        bm_s.faces.new([b_grid[j][nx], b_grid[j + 1][nx], t_grid[j + 1][nx], t_grid[j][nx]])

    _finish(ctx, bm_s, "SDS_sea_volume", "storm_sea", sea_grp, uv_scale=0.16, smooth=True)

    # Dải bọt sóng biển trắng xoá đập dọc chân hai vách đá bazan, trụ cầu & mũi thuyền dài Celtic
    foam_ribbons = (
        # Chân vách bazan đảo trái dọc eo biển và mũi trước-trái
        ("SDS_sea_foam_left_cliff", [(-21.5, -22.2), (-15.2, -21.0), (-11.6, -16.8), (-11.0, -10.2), (-10.8, -3.5), (-11.2, 4.2)], 1.35, 0.26),
        ("SDS_sea_foam_left_surge", [(-18.2, -21.8), (-12.8, -18.4), (-10.0, -12.6), (-9.8, -6.2)], 0.85, 0.34),
        # Chân vách bazan đảo phải, bến cầu thang cong & mặt tiền vách phải
        ("SDS_sea_foam_right_cliff", [(2.2, 4.0), (1.8, -3.5), (1.8, -10.8), (2.2, -16.8), (8.8, -17.6), (17.5, -16.8), (27.5, -16.2), (32.8, -14.8)], 1.45, 0.28),
        ("SDS_sea_foam_right_surge", [(1.0, -12.4), (3.2, -17.8), (11.2, -18.6), (21.5, -17.8)], 0.92, 0.35),
        # Sóng bạc đầu giữa eo biển và rẽ sóng chữ V quanh thuyền dài Celtic (-6.2, -9.6)
        ("SDS_sea_foam_ship_wake_F", [(-2.6, -6.2), (-5.2, -9.2), (-8.8, -12.6), (-12.4, -15.2)], 0.95, 0.30),
        ("SDS_sea_foam_ship_wake_B", [(-3.4, -5.4), (-6.8, -8.2), (-9.8, -11.0)], 0.78, 0.28),
        ("SDS_sea_foam_strait_crest", [(-6.5, -18.8), (-4.2, -15.2), (-1.8, -12.8)], 0.88, 0.24),
    )
    for r_name, r_pts, r_hw, r_boost in foam_ribbons:
        _add_foam_ribbon(ctx, sea_grp, r_name, r_pts, r_hw, wave_z, thickness=0.28, crest_boost=r_boost)

    # Thuyền dài Celtic phóng to ~1,6× (`8,4 × 3,1 × 5,6 m`, xoay sống thuyền về trục X để mạn khiên + buồm kẻ sọc + đầu rồng hướng thẳng camera -Y!)
    target_parent = ship_parent if ship_parent is not None else sea_parent
    ship_glb = find_sculpt_path(ctx, ("e6_celtic_longship.glb",), ("longship", "ship"))
    if ship_glb is not None:
        ship = import_sculpt(
            ctx, ship_glb, "SDS_celtic_longship", decimate=0.80, max_tris=26_000,
            width=8.4, depth=3.1, height=5.6, mesh_pre_rot_z=-math.pi * 0.5,
        )
        ship.rotation_mode = "XYZ"
        ship.location = LONGSHIP_POS
        ship.rotation_euler = (0.0, 0.0, CAM_AZ_RAD)
        ship.parent = target_parent
    else:
        ship = _build_procedural_longship(ctx, "SDS_celtic_longship", target_parent)
        ship.rotation_mode = "XYZ"
        ship.location = LONGSHIP_POS
        ship.rotation_euler = (0.0, 0.0, CAM_AZ_RAD)
    ship["is_sculpt"] = True
    ship["sculpt_kind"] = "e6_celtic_longship"

    return sea_grp, ship


# ---------------- 2. Hai khối vách cột bazan lục giác (~500 cột đa sắc độ) + Cầu thang cong 2,5 m ----------------

def build_basalt_cliffs_and_curved_stairs(
    ctx: Ctx,
    cliffs_parent,
    clockwork_recesses: bool = False,
) -> dict[str, bpy.types.Object]:
    """
    Dựng ~500 cột bazan lục giác đa sắc độ/đa cao độ ở 2 khối đảo trái & phải,
    thảm cỏ + thạch nam tím khối trái (`SDS_heather_turf`) và cầu thang cong rộng 2,5 m ôm mặt trước vách phải.
    Nếu `clockwork_recesses=True`, khoét thoáng 2 hốc cửa chớp lớn hai bên sườn + hốc gầm cầu thang/sân lễ đài!
    """
    basalt_grp = group(ctx, "SDS_basalt_columns", cliffs_parent)

    # 4 mesh lăng trụ lục giác dùng chung với 4 sắc độ đá bazan phong hoá khác nhau để nổi rõ từng cạnh cột!
    tone_keys = ["basalt_hex", "basalt_mid", "basalt_warm", "basalt_light"]
    hex_meshes = []
    for t_idx, m_key in enumerate(tone_keys):
        m_use = m_key if m_key in ctx.mats else "basalt_hex"
        tpl = prism(ctx, f"_tpl_hex_col_{t_idx}", 6, 1.0, 0.0, 1.0, m_use, None, bevel=0.042)
        hex_meshes.append(tpl.data)
        bpy.data.objects.remove(tpl, do_unlink=True)

    # Mẫu đường cầu thang để tự động hạ thấp các cột bazan nằm dưới hoặc chắn phía trước cầu thang!
    stair_samples = [cliff_stair_point(k / 80.0) for k in range(81)]

    rng = random.Random(1931)
    dx_step = 1.95
    dy_step = 1.69
    col_idx = 0

    def _spawn_hex(cx: float, cy: float, z_bot: float, z_top: float, edge_d: float = 0.5):
        nonlocal col_idx
        if z_top <= z_bot + 0.4:
            return
        # Phân phối sắc độ tự nhiên theo cao độ + nhiễu vị trí
        h_ratio = max(0.0, min(1.0, (z_top - 2.0) / 16.5))
        tone_pick = min(3, max(0, int(h_ratio * 2.4 + rng.uniform(-0.65, 1.15) + (0.45 if edge_d > 0.72 else 0.0))))
        ob = bpy.data.objects.new(f"SDS_hex_col_{col_idx}", hex_meshes[tone_pick])
        ob.rotation_mode = "XYZ"
        ob.location = (cx, cy, z_bot)
        ob.rotation_euler = (0.0, 0.0, math.radians(30.0))
        r_xy = 1.15 + rng.uniform(-0.05, 0.06)
        ob.scale = (r_xy, r_xy, z_top - z_bot)
        ctx.scene.collection.objects.link(ob)
        ob.parent = basalt_grp
        col_idx += 1

    # --- Khối vách bazan TRÁI: x ∈ [-33.2, -11.6], y ∈ [-22.2, +5.8], cao 18,8 m ---
    row = 0
    y = -22.0
    while y <= 5.8:
        x_off = (dx_step * 0.5) if (row % 2) else 0.0
        x = -33.2 + x_off
        while x <= -11.6:
            nx_d = abs(x - (-22.0)) / 11.4
            ny_d = abs(y - (-8.0)) / 14.2
            edge_d = max(nx_d, ny_d)
            if edge_d <= 1.04:
                if edge_d < 0.64:
                    zt = Z_LEFT_TOP - rng.uniform(0.0, 0.35)
                else:
                    fall = (edge_d - 0.64) / 0.40
                    step_q = round((1.0 - 0.82 * (fall ** 1.25)) * 7.0) / 7.0
                    zt = max(1.8, Z_LEFT_TOP * step_q + rng.uniform(-1.35, 1.35))
                # Ở bản cơ khí: khoét thoáng hốc cửa sổ chữ nhật lớn sườn trước-trái (x ∈ [-30.8, -20.6], y <= -18.4, z ∈ [2.8, 15.6])
                if clockwork_recesses and (-31.0 <= x <= -20.4) and (y <= -18.2):
                    _spawn_hex(x, y, Z_SEA_BOT, 2.7, edge_d)
                    if zt > 15.7:
                        _spawn_hex(x, y, 15.7, zt, edge_d)
                else:
                    _spawn_hex(x, y, Z_SEA_BOT, zt, edge_d)
            x += dx_step
        y += dy_step
        row += 1

    # --- Khối vách bazan PHẢI: x ∈ [+2.8, +32.6], y ∈ [-16.2, +18.2], cao 18,0 m ---
    row = 0
    y = -16.2
    while y <= 18.2:
        x_off = (dx_step * 0.5) if (row % 2) else 0.0
        x = 2.8 + x_off
        while x <= 32.6:
            nx_d = abs(x - 17.8) / 15.0
            ny_d = abs(y - 1.2) / 17.4
            edge_d = max(nx_d, ny_d)
            if edge_d <= 1.04:
                if edge_d < 0.66:
                    zt = Z_COURTYARD - rng.uniform(0.0, 0.32)
                else:
                    fall = (edge_d - 0.66) / 0.38
                    step_q = round((1.0 - 0.84 * (fall ** 1.22)) * 7.0) / 7.0
                    zt = max(1.8, Z_COURTYARD * step_q + rng.uniform(-1.35, 1.35))

                # Hạ thấp cột bazan nằm dưới hoặc chắn mặt tiền đường dốc cầu thang cong (x ∈ [1.8, 17.2], y <= -5.0)
                if 1.6 <= x <= 17.5 and y <= -4.8:
                    best_d = 999.0
                    best_sp = None
                    for sp in stair_samples:
                        d_xy = math.hypot(x - sp.x, y - sp.y)
                        if d_xy < best_d:
                            best_d = d_xy
                            best_sp = sp
                    if best_sp is not None:
                        if best_d < 2.25:
                            zt = min(zt, max(0.8, best_sp.z - 0.65))
                        elif y < best_sp.y + 1.2 and best_d < 5.6:
                            zt = min(zt, max(1.2, best_sp.z - 3.2))

                # Ở bản cơ khí: khoét hốc cửa chớp lớn sườn phải (x >= 28.4, y ∈ [-5.8, +5.2], z ∈ [2.8, 15.0])
                # VÀ khoét hốc gầm sân lễ đài / cầu thang đồng (x ∈ [8.4, 18.8], y <= -10.6, z ∈ [7.8, 16.8]) lộ bánh răng `g_st1..3`!
                if clockwork_recesses and (x >= 28.2) and (-6.0 <= y <= 5.4):
                    _spawn_hex(x, y, Z_SEA_BOT, 2.7, edge_d)
                    if zt > 15.1:
                        _spawn_hex(x, y, 15.1, zt, edge_d)
                elif clockwork_recesses and (8.2 <= x <= 19.0) and (y <= -10.5):
                    _spawn_hex(x, y, Z_SEA_BOT, min(zt, 7.6), edge_d)
                    if zt > 16.9:
                        _spawn_hex(x, y, 16.9, zt, edge_d)
                else:
                    _spawn_hex(x, y, Z_SEA_BOT, zt, edge_d)
            x += dx_step
        y += dy_step
        row += 1

    # Lõi đá đặc bên trong hai đảo bazan (lùi mặt trước đảo phải để không lấp hốc bánh răng gầm sân)
    box(ctx, "SDS_left_island_core", (-22.0, -7.2, 7.6), (16.4, 18.8, 20.8), "basalt_dark", basalt_grp, bevel=0.08)
    box(ctx, "SDS_right_island_core", (18.0, 3.0, 7.4), (21.2, 22.0, 20.4), "basalt_dark", basalt_grp, bevel=0.08)

    # Mặt cỏ xanh + bụi thạch nam tím trên đỉnh khối vách trái (`SDS_heather_turf`, bản cơ khí DROP)
    turf_grp = group(ctx, "SDS_heather_turf", cliffs_parent)
    box(ctx, "SDS_left_grass_cap", (-22.0, -7.8, Z_LEFT_TOP - 0.12), (18.2, 21.4, 0.44), "turf_grass", turf_grp, bevel=0.12)
    heather_tpl = prism(ctx, "_tpl_heather", 8, 0.68, 0.0, 0.34, "heather_purple", None, r_top=0.40, bevel=0.06)
    heather_mesh = heather_tpl.data
    bpy.data.objects.remove(heather_tpl, do_unlink=True)
    for h_i in range(34):
        hx = -30.6 + (h_i % 8) * 2.40 + rng.uniform(-0.4, 0.4)
        hy = -18.0 + (h_i // 8) * 5.6 + rng.uniform(-0.6, 0.6)
        if abs(hx - GATEHOUSE_POS[0]) < 8.6 and abs(hy - GATEHOUSE_POS[1]) < 5.2:
            hy -= 6.8
        hob = bpy.data.objects.new(f"SDS_heather_patch_{h_i}", heather_mesh)
        hob.rotation_mode = "XYZ"
        hob.location = (hx, max(-18.6, min(4.4, hy)), Z_LEFT_TOP + 0.08)
        sc = 0.85 + 0.65 * rng.random()
        hob.scale = (sc * 1.3, sc, 0.90)
        ctx.scene.collection.objects.link(hob)
        hob.parent = turf_grp

    # Cầu thang đá cong rộng 2,5 m (~64 bậc đá sáng + tường kè & lan can răng cưa nổi bật mặt trước vách phải)
    stairs_grp = group(ctx, "SDS_cliff_stairs", cliffs_parent)
    if not clockwork_recesses:
        n_steps = 64
        bm_treads = bmesh.new()
        bm_wall = bmesh.new()
        w_half = 1.25
        for s_i in range(n_steps):
            t0 = s_i / n_steps
            t1 = (s_i + 1) / n_steps
            p0 = cliff_stair_point(t0)
            p1 = cliff_stair_point(t1)
            tang = p1 - p0
            tang_xy = Vector((tang.x, tang.y, 0.0)).normalized()
            nrm_out = Vector((tang_xy.y, -tang_xy.x, 0.0))
            if nrm_out.y > 0.15:
                nrm_out = -nrm_out

            # Bậc thang đá xám sáng
            pts_top = [
                p0 - nrm_out * w_half,
                p0 + nrm_out * w_half,
                Vector((p1.x, p1.y, p0.z)) + nrm_out * w_half,
                Vector((p1.x, p1.y, p0.z)) - nrm_out * w_half,
            ]
            pts_bot = [Vector((v.x, v.y, p0.z - 0.42)) for v in pts_top]
            vt = [bm_treads.verts.new(v) for v in pts_top]
            vb = [bm_treads.verts.new(v) for v in pts_bot]
            bm_treads.faces.new(vt)
            bm_treads.faces.new(list(reversed(vb)))
            for k in range(4):
                kn = (k + 1) % 4
                bm_treads.faces.new([vb[k], vb[kn], vt[kn], vt[k]])

            # Tường kè đá dưới gầm bậc + thành lan can đá xám sáng cao 1,05 m (có trụ merlon mỗi 6 bậc)
            z_sup = max(0.2, p0.z - (2.6 if s_i % 8 in (3, 4) else 4.2))
            wb_pts = [
                Vector((p0.x, p0.y, z_sup)) - nrm_out * (w_half * 0.85),
                Vector((p0.x, p0.y, z_sup)) + nrm_out * (w_half + 0.28),
                Vector((p1.x, p1.y, z_sup)) + nrm_out * (w_half + 0.28),
                Vector((p1.x, p1.y, z_sup)) - nrm_out * (w_half * 0.85),
            ]
            wt_pts = [
                Vector((p0.x, p0.y, p0.z - 0.38)) - nrm_out * (w_half * 0.85),
                Vector((p0.x, p0.y, p0.z - 0.38)) + nrm_out * (w_half + 0.28),
                Vector((p1.x, p1.y, p0.z - 0.38)) + nrm_out * (w_half + 0.28),
                Vector((p1.x, p1.y, p0.z - 0.38)) - nrm_out * (w_half * 0.85),
            ]
            w_b = [bm_wall.verts.new(v) for v in wb_pts]
            w_t = [bm_wall.verts.new(v) for v in wt_pts]
            bm_wall.faces.new(w_t)
            bm_wall.faces.new(list(reversed(w_b)))
            for k in range(4):
                kn = (k + 1) % 4
                bm_wall.faces.new([w_b[k], w_b[kn], w_t[kn], w_t[k]])

            par_h = 1.32 if (s_i % 6 == 0) else 0.96
            p_out0 = p0 + nrm_out * (w_half - 0.08)
            p_out1 = p1 + nrm_out * (w_half - 0.08)
            pb = [
                bm_treads.verts.new(Vector((p_out0.x, p_out0.y, p0.z - 0.35))),
                bm_treads.verts.new(Vector((p_out0.x, p_out0.y, p0.z - 0.35)) + nrm_out * 0.38),
                bm_treads.verts.new(Vector((p_out1.x, p_out1.y, p0.z - 0.35)) + nrm_out * 0.38),
                bm_treads.verts.new(Vector((p_out1.x, p_out1.y, p0.z - 0.35))),
            ]
            pt = [bm_treads.verts.new(Vector((v.co.x, v.co.y, p0.z + par_h))) for v in pb]
            bm_treads.faces.new(pt)
            for k in range(4):
                kn = (k + 1) % 4
                bm_treads.faces.new([pb[k], pb[kn], pt[kn], pt[k]])

        _finish(ctx, bm_treads, "SDS_curved_stair_mesh", "stair_stone" if "stair_stone" in ctx.mats else "fort_trim", stairs_grp, uv_scale=0.28, smooth=False)
        _finish(ctx, bm_wall, "SDS_curved_stair_retaining", "fort_stone", stairs_grp, uv_scale=0.30, smooth=False)
        # Bến đá vuông cuối chân cầu thang sát mép sóng trắng
        box(ctx, "SDS_stair_sea_landing", (2.1, -17.0, 0.72), (3.4, 3.2, 1.35), "fort_trim", stairs_grp, bevel=0.04)

    return {
        "basalt": basalt_grp,
        "turf": turf_grp,
        "stairs": stairs_grp,
        "hex_count": col_idx,
    }


# ---------------- 3. Nhà cổng 2 tháp vuông (~1,25×), Cầu vòm đá 14 m & Cầu rút 5 m ----------------

def _build_procedural_gatehouse(ctx: Ctx, name: str, parent) -> bpy.types.Object:
    """Nhà cổng 2 tháp vuông răng cưa cao 17,6 m (`e6_gatehouse_twin_towers` fallback, mặt trước -Y)."""
    gh = group(ctx, name, parent)
    for side, sx in (("L", -5.6), ("R", 5.6)):
        box(ctx, f"{name}_twr_{side}_base", (sx, 0.0, 2.8), (5.8, 5.8, 5.6), "fort_stone", gh, bevel=0.04)
        box(ctx, f"{name}_twr_{side}_body", (sx, 0.0, 10.0), (5.2, 5.2, 9.2), "fort_stone", gh, bevel=0.04)
        box(ctx, f"{name}_twr_{side}_crown", (sx, 0.0, 15.4), (5.8, 5.8, 1.8), "fort_trim", gh, bevel=0.03)
        for mx in (-2.1, 0.0, 2.1):
            for my in (-2.4, 2.4):
                box(ctx, f"{name}_merlon_{side}_{mx}_{my}", (sx + mx, my, 16.85), (1.05, 0.65, 1.05), "fort_trim", gh, bevel=0.02)

    box(ctx, f"{name}_center_wall_L", (-1.95, 0.0, 5.5), (1.8, 4.5, 11.0), "fort_stone", gh, bevel=0.03)
    box(ctx, f"{name}_center_wall_R", (1.95, 0.0, 5.5), (1.8, 4.5, 11.0), "fort_stone", gh, bevel=0.03)
    box(ctx, f"{name}_center_lintel", (0.0, 0.0, 8.5), (5.6, 4.5, 5.0), "fort_stone", gh, bevel=0.03)
    box(ctx, f"{name}_center_roof", (0.0, 0.0, 11.8), (5.8, 4.9, 1.8), "slate_cone", gh, bevel=0.04)
    for bar_i in range(5):
        bx = -1.0 + 0.50 * bar_i
        box(ctx, f"{name}_portcullis_v_{bar_i}", (bx, -1.95, 3.1), (0.09, 0.09, 5.8), "iron_dark", gh, bevel=0.008)
    for h_i in range(4):
        bz = 1.5 + 1.25 * h_i
        box(ctx, f"{name}_portcullis_h_{h_i}", (0.0, -1.95, bz), (2.4, 0.09, 0.09), "iron_dark", gh, bevel=0.008)
    return gh


def build_gatehouse_bridge_and_drawbridge(
    ctx: Ctx,
    bridge_parent,
    drawbridge_raised_deg: float = 0.0,
) -> dict[str, bpy.types.Object]:
    """
    Dựng Nhà cổng 2 tháp vuông phóng to ~1,26× (`16,9 × 6,8 × 17,6 m`, `SDS_gatehouse`),
    Cầu vòm đá 1 nhịp dài 14 m (`SDS_arch_bridge`), Khung giá treo cao 6,5 m (`SDS_drawbridge_gantry`)
    và Cầu rút dài 5 m (`SDS_drawbridge`).
    """
    # 1) Nhà cổng 2 tháp vuông (`SDS_gatehouse`) phóng bề thế ~1,26× ngự trên mỏm thành trái
    gh_glb = find_sculpt_path(ctx, ("e6_gatehouse_twin_towers.glb",), ("gatehouse", "twin_towers"))
    if gh_glb is not None:
        gh = import_sculpt(
            ctx, gh_glb, "SDS_gatehouse", decimate=0.80, max_tris=46_000,
            width=16.9, depth=6.8, height=17.6,
        )
        gh.rotation_mode = "XYZ"
        gh.location = GATEHOUSE_POS
        gh.rotation_euler = (0.0, 0.0, math.radians(48.0))
        gh.parent = bridge_parent
    else:
        gh = _build_procedural_gatehouse(ctx, "SDS_gatehouse", bridge_parent)
        gh.rotation_mode = "XYZ"
        gh.location = GATEHOUSE_POS
        gh.rotation_euler = (0.0, 0.0, math.radians(48.0))
    gh["is_sculpt"] = True
    gh["sculpt_kind"] = "e6_gatehouse_twin_towers"

    # Bệ thành đá giật cấp + tường cánh ôm chân nhà cổng trên đỉnh đảo trái
    gh_plinth = group(ctx, "SDS_gatehouse_bastion", bridge_parent)
    box(ctx, "SDS_gatehouse_plinth", (GATEHOUSE_POS[0], GATEHOUSE_POS[1], Z_LEFT_TOP + 0.35), (18.2, 8.2, 0.85), "fort_trim", gh_plinth, rot=(0.0, 0.0, math.radians(48.0)), bevel=0.04)
    box(ctx, "SDS_left_approach_road", (-15.8, -4.5, Z_LEFT_TOP + 0.16), (8.2, 4.6, 0.38), "courtyard_flag", gh_plinth, bevel=0.03)

    # 2) Cầu vòm đá 1 nhịp dài 14 m nối từ x = -12.6 đến x = +1.4 tại y = -4.5, mặt đường z = 18.0 m
    br_grp = group(ctx, "SDS_arch_bridge", bridge_parent)
    y_br = -4.5
    w_br = 4.4
    box(ctx, "SDS_bridge_pier_L", (-11.6, y_br, 8.2), (2.8, w_br + 0.6, 19.6), "fort_stone", br_grp, bevel=0.05)
    box(ctx, "SDS_bridge_pier_R", (0.8, y_br, 8.2), (2.4, w_br + 0.6, 19.6), "fort_stone", br_grp, bevel=0.05)

    bm_a = bmesh.new()
    n_seg = 24
    cx_a = -5.4
    rx_a = 5.3
    z_spring = 10.6
    rz_a = 6.2
    in_L, in_R, top_L, top_R = [], [], [], []
    for i in range(n_seg + 1):
        ang = math.pi * (1.0 - i / n_seg)
        xx = cx_a + rx_a * math.cos(ang)
        zz = z_spring + rz_a * math.sin(ang)
        in_L.append(bm_a.verts.new((xx, y_br - w_br * 0.5, zz)))
        in_R.append(bm_a.verts.new((xx, y_br + w_br * 0.5, zz)))
        top_L.append(bm_a.verts.new((xx, y_br - w_br * 0.5, Z_COURTYARD)))
        top_R.append(bm_a.verts.new((xx, y_br + w_br * 0.5, Z_COURTYARD)))
    for i in range(n_seg):
        bm_a.faces.new([in_L[i], in_L[i + 1], top_L[i + 1], top_L[i]])
        bm_a.faces.new([in_R[i + 1], in_R[i], top_R[i], top_R[i + 1]])
        bm_a.faces.new([in_L[i + 1], in_L[i], in_R[i], in_R[i + 1]])
        bm_a.faces.new([top_L[i], top_L[i + 1], top_R[i + 1], top_R[i]])
    arch_span = _finish(ctx, bm_a, "SDS_bridge_arch_span", "fort_stone", br_grp, uv_scale=0.26, smooth=False)

    box(ctx, "SDS_bridge_deck", (-5.6, y_br, Z_COURTYARD + 0.14), (14.4, w_br, 0.30), "courtyard_flag", br_grp, bevel=0.03)
    for tag, py in (("front", y_br - w_br * 0.5 + 0.24), ("back", y_br + w_br * 0.5 - 0.24)):
        box(ctx, f"SDS_bridge_parapet_{tag}", (-5.6, py, Z_COURTYARD + 0.78), (14.4, 0.44, 1.04), "fort_trim", br_grp, bevel=0.03)

    # 3) Khung giá treo cầu rút cao 6,4 m tại x = +1.4 (`SDS_drawbridge_gantry`) + Cầu rút 5 m (`SDS_drawbridge`)
    gantry_grp = group(ctx, "SDS_drawbridge_gantry", bridge_parent)
    for tag, py in (("F", y_br - 1.92), ("B", y_br + 1.92)):
        box(ctx, f"SDS_gantry_post_{tag}", (1.4, py, Z_COURTYARD + 3.2), (0.56, 0.56, 6.4), "dark_timber", gantry_grp, bevel=0.02)
    box(ctx, "SDS_gantry_crossbeam", (1.4, y_br, Z_COURTYARD + 6.25), (0.68, 4.50, 0.60), "dark_timber", gantry_grp, bevel=0.02)

    pivot_w = Vector((6.4, y_br, Z_COURTYARD + 0.05))
    draw_grp = group(ctx, "SDS_drawbridge", bridge_parent)
    draw_grp.location = (0.0, 0.0, 0.0)
    box(ctx, "SDS_drawbridge_leaf", (3.9, y_br, Z_COURTYARD + 0.08), (5.0, 3.65, 0.30), "dark_timber", draw_grp, bevel=0.02)
    for s_tag, py in (("F", y_br - 1.70), ("B", y_br + 1.70)):
        box(ctx, f"SDS_drawbridge_beam_{s_tag}", (3.9, py, Z_COURTYARD + 0.28), (5.0, 0.26, 0.30), "iron_dark", draw_grp, bevel=0.015)

    chains_grp = group(ctx, "SDS_drawbridge_chains", bridge_parent)
    for c_idx, py in enumerate((y_br - 1.65, y_br + 1.65)):
        pa = Vector((1.55, py, Z_COURTYARD + 6.00))
        pb = Vector((2.15, py, Z_COURTYARD + 0.36))
        if abs(drawbridge_raised_deg) > 1e-3:
            rot_m = Matrix.Translation(pivot_w) @ Matrix.Rotation(math.radians(drawbridge_raised_deg), 4, "Y") @ Matrix.Translation(-pivot_w)
            pb = rot_m @ pb
        mid = (pa + pb) * 0.5
        d = pb - pa
        ch = box(ctx, f"SDS_drawbridge_chain_{c_idx}", tuple(mid), (0.10, 0.10, d.length), "iron_dark", chains_grp, bevel=0.01)
        ch.rotation_euler = d.to_track_quat("Z", "Y").to_euler("XYZ")

    if abs(drawbridge_raised_deg) > 1e-3:
        draw_grp.matrix_basis = (
            Matrix.Translation(pivot_w)
            @ Matrix.Rotation(math.radians(drawbridge_raised_deg), 4, "Y")
            @ Matrix.Translation(-pivot_w)
        )

    return {
        "gatehouse": gh,
        "bridge": br_grp,
        "arch_span": arch_span,
        "gantry": gantry_grp,
        "drawbridge": draw_grp,
        "chains": chains_grp,
    }


# ---------------- 4. Sân lễ đài, Giáo đỏ Gáe Bulg + Xoáy xanh tím, 6 Lư lửa rực ấm, 3 Tháp tròn, 4 Cờ & Lâu đài Gothic (~1,28×) ----------------

def _build_procedural_gothic_keep(ctx: Ctx, name: str, parent, cone_mat: str = "slate_cone") -> bpy.types.Object:
    """Lâu đài chính cửa Gothic 5 chóp nón cao 23,8 m (`e6_gothic_keep` fallback, mặt trước -Y)."""
    keep = group(ctx, name, parent)
    box(ctx, f"{name}_lower_hall", (0.0, 0.0, 5.2), (13.6, 12.6, 10.4), "fort_stone", keep, bevel=0.05)
    box(ctx, f"{name}_parapet_belt", (0.0, 0.0, 10.8), (14.4, 13.4, 1.0), "fort_trim", keep, bevel=0.03)
    box(ctx, f"{name}_central_donjon", (0.0, 0.2, 14.6), (7.4, 7.4, 9.6), "fort_stone", keep, bevel=0.04)

    box(ctx, f"{name}_gothic_porch", (0.0, -6.2, 4.4), (5.6, 2.8, 8.8), "fort_trim", keep, bevel=0.03)
    prism(ctx, f"{name}_porch_gable", 3, 3.2, 8.6, 11.4, cone_mat, keep, rot=math.radians(30.0), bevel=0.02).location = (0.0, -6.2, 0.0)
    box(ctx, f"{name}_gothic_door", (0.0, -7.55, 2.8), (2.4, 0.30, 5.2), "dark_timber", keep, bevel=0.02)

    c_main = prism(ctx, f"{name}_spire_main", 18, 4.35, 18.2, 23.8, cone_mat, keep, r_top=0.08, bevel=0.02)
    c_main.location = (0.0, 0.2, 0.0)

    sub_turrets = (
        ("FL", -3.8, -3.2, 12.4, 17.6, 1.72, 21.4),
        ("FR", 3.8, -3.2, 12.4, 17.6, 1.72, 21.4),
        ("BL", -5.6, 4.0, 9.6, 15.8, 2.75, 20.4),
        ("BR", 5.6, 4.0, 9.6, 15.8, 2.75, 20.4),
    )
    for tag, tx, ty, zb, zt, rad, z_apex in sub_turrets:
        prism(ctx, f"{name}_turret_{tag}", 14, rad, zb, zt, "fort_stone", keep, bevel=0.02).location = (tx, ty, 0.0)
        prism(ctx, f"{name}_spire_{tag}", 14, rad * 1.15, zt, z_apex, cone_mat, keep, r_top=0.06, bevel=0.02).location = (tx, ty, 0.0)

    return keep


def _build_keep_flying_buttresses_and_turrets(
    ctx: Ctx,
    parent,
    cone_mat_key: str,
    flyer_mat_key: str = "fort_trim",
) -> bpy.types.Object:
    """Dựng hệ 6 trụ bay vòm cuốn `flying buttress` + 2 tháp chóp nón kề hông ôm quanh chân Lâu đài Gothic phóng đại."""
    butt_grp = group(ctx, "SDS_keep_buttress_ring", parent)
    butt_grp.location = KEEP_POS
    butt_grp.rotation_euler = (0.0, 0.0, CAM_AZ_RAD)

    # 6 trụ bay hướng tâm ôm hai hông & mặt trước-bên lâu đài chính
    buttress_specs = (
        (-8.2, -3.4, 0.0),
        (8.2, -3.4, math.pi),
        (-8.4, 2.2, -0.18),
        (8.4, 2.2, math.pi + 0.18),
        (-5.6, -7.2, 1.12),
        (5.6, -7.2, math.pi - 1.12),
    )
    for b_i, (bx, by, yaw) in enumerate(buttress_specs):
        p_sub = group(ctx, f"SDS_flying_buttress_{b_i}", butt_grp)
        p_sub.location = (bx, by, 0.0)
        p_sub.rotation_euler = (0.0, 0.0, yaw)
        # Trụ đá ngoài + chóp tháp kim + thanh vòm bay nghiêng nối vào tường lâu đài
        box(ctx, f"SDS_fb_pier_{b_i}", (0.0, 0.0, 4.4), (1.35, 1.55, 8.8), "fort_stone", p_sub, bevel=0.03)
        prism(ctx, f"SDS_fb_pinnacle_{b_i}", 8, 0.82, 8.8, 11.4, cone_mat_key, p_sub, r_top=0.06, bevel=0.02)
        box(ctx, f"SDS_fb_flyer_low_{b_i}", (1.55, 0.0, 6.4), (3.4, 0.62, 0.72), flyer_mat_key, p_sub, rot=(0.0, -0.44, 0.0), bevel=0.02)
        box(ctx, f"SDS_fb_flyer_high_{b_i}", (1.65, 0.0, 9.6), (3.6, 0.56, 0.68), flyer_mat_key, p_sub, rot=(0.0, -0.48, 0.0), bevel=0.02)

    # 2 tháp phụ tròn mái nón kề hông trước-trái & trước-phải lâu đài tạo quần thể thành quách đồ sộ
    for s_tag, sx, sy in (("L", -7.4, -0.6), ("R", 7.4, -0.6)):
        prism(ctx, f"SDS_keep_flank_twr_{s_tag}", 14, 1.85, 0.0, 11.8, "fort_stone", butt_grp, bevel=0.03).location = (sx, sy, 0.0)
        prism(ctx, f"SDS_keep_flank_collar_{s_tag}", 14, 2.02, 11.4, 12.2, flyer_mat_key, butt_grp, bevel=0.02).location = (sx, sy, 0.0)
        prism(ctx, f"SDS_keep_flank_cone_{s_tag}", 14, 2.18, 12.2, 16.4, cone_mat_key, butt_grp, r_top=0.07, bevel=0.02).location = (sx, sy, 0.0)

    return butt_grp


def build_fortress_courtyard_and_keep(
    ctx: Ctx,
    fort_parent,
    keep_parent,
    cone_mat_key: str = "slate_cone",
) -> dict[str, bpy.types.Object]:
    """
    Dựng Sân lễ đài 19 × 15 m (z = 18 m), Tường thành răng cưa, 3 Tháp tròn mái nón,
    Bàn thờ tròn (`SDS_ritual_altar`), **Ngọn giáo đỏ `Gáe Bulg` & Xoáy cổ ngữ xanh tím** (`SDS_spear_and_vortex`),
    6 Lư lửa đồng rực ấm, 4 Cờ đuôi nheo trơn và Lâu đài chính cửa Gothic 5 chóp nón phóng đại (`SDS_gothic_keep`).
    """
    court_grp = group(ctx, "SDS_fortress_courtyard", fort_parent)

    # Sân lễ đài trước + Nền thành trên mở rộng cho lâu đài phóng đại + Bậc thang trung tâm
    box(ctx, "SDS_forecourt_slab", (16.0, -3.8, Z_COURTYARD - 0.45), (19.4, 14.8, 0.95), "courtyard_flag", court_grp, bevel=0.04)
    box(ctx, "SDS_upper_bailey_slab", (17.8, 8.8, Z_CITADEL - 2.2), (21.6, 16.2, 4.4), "fort_stone", court_grp, bevel=0.05)
    for st_i in range(9):
        sz = Z_COURTYARD + 0.24 + st_i * 0.46
        sy = 0.8 + st_i * 0.34
        box(ctx, f"SDS_citadel_step_{st_i}", (16.4, sy, sz), (4.8, 0.50, 0.48), "fort_trim", court_grp, bevel=0.02)

    # Hệ tường thành răng cưa bao quanh sân lễ đài & thành trên
    walls = (
        ("front", (16.0, -11.0, Z_COURTYARD + 0.98), (19.4, 0.90, 1.96)),
        ("left_front", (6.7, -7.8, Z_COURTYARD + 0.98), (0.90, 6.4, 1.96)),
        ("right_side", (25.4, -3.8, Z_COURTYARD + 0.98), (0.90, 14.6, 1.96)),
        ("upper_left", (7.4, 8.8, Z_CITADEL + 1.10), (0.95, 15.8, 2.20)),
        ("upper_right", (28.2, 8.8, Z_CITADEL + 1.10), (0.95, 15.8, 2.20)),
        ("upper_back", (17.8, 16.6, Z_CITADEL + 1.10), (21.6, 0.95, 2.20)),
    )
    for w_tag, w_pos, w_sz in walls:
        box(ctx, f"SDS_wall_{w_tag}", w_pos, w_sz, "fort_stone", court_grp, bevel=0.03)
    # Răng cưa tường mặt tiền sân lễ đài để nổi rõ khối pháo đài
    for m_i in range(9):
        mx = 8.0 + m_i * 2.0
        box(ctx, f"SDS_front_merlon_{m_i}", (mx, -11.0, Z_COURTYARD + 2.28), (1.05, 0.96, 0.68), "fort_trim", court_grp, bevel=0.02)

    # 3 Tháp tròn mái nón phóng bề thế (`SDS_round_tower_0..2`)
    round_towers_spec = (
        (25.6, -6.2, Z_COURTYARD - 2.2, 2.35, 13.8),  # Góc trước-phải sân lễ đài
        (27.0, 3.8, Z_CITADEL - 2.5, 2.30, 14.2),     # Góc giữa-phải thành trên (ôm bánh g_twr ở x = 28.65)
        (8.0, 13.4, Z_CITADEL - 2.0, 2.35, 14.0),     # Góc sau-trái thành trên
    )
    for rt_i, (rx, ry, rz0, r_tw, h_tot) in enumerate(round_towers_spec):
        tw_g = group(ctx, f"SDS_round_tower_{rt_i}", court_grp)
        h_body = h_tot * 0.70
        prism(ctx, f"SDS_rt_body_{rt_i}", 18, r_tw, rz0, rz0 + h_body, "fort_stone", tw_g, bevel=0.03).location = (rx, ry, 0.0)
        prism(ctx, f"SDS_rt_collar_{rt_i}", 18, r_tw * 1.10, rz0 + h_body - 0.25, rz0 + h_body + 0.65, "fort_trim", tw_g, bevel=0.02).location = (rx, ry, 0.0)
        prism(ctx, f"SDS_rt_cone_{rt_i}", 18, r_tw * 1.20, rz0 + h_body + 0.65, rz0 + h_tot, cone_mat_key, tw_g, r_top=0.08, bevel=0.02).location = (rx, ry, 0.0)

    # Bàn thờ đá tròn (`SDS_ritual_altar`, tách riêng để bản cơ khí DROP và thay bằng 3 vành mặt số xoay!)
    ax, ay, az = ALTAR_CENTER
    altar_grp = group(ctx, "SDS_ritual_altar", court_grp)
    prism(ctx, "SDS_altar_step_0", 24, 3.10, az, az + 0.30, "fort_trim", altar_grp, bevel=0.02).location = (ax, ay, 0.0)
    prism(ctx, "SDS_altar_step_1", 24, 2.25, az + 0.30, az + 0.62, "fort_stone", altar_grp, bevel=0.02).location = (ax, ay, 0.0)
    prism(ctx, "SDS_altar_pedestal", 16, 1.05, az + 0.62, az + 1.02, "fort_trim", altar_grp, bevel=0.02).location = (ax, ay, 0.0)

    # **QUYẾT ĐỊNH TÁC GIẢ BẮT BUỘC GIỮ Ở CẢ 2 BẢN**: Ngọn giáo đỏ `Gáe Bulg` & Xoáy cổ ngữ xanh tím (`SDS_spear_and_vortex`)
    spear_grp = group(ctx, "SDS_spear_and_vortex", court_grp)
    prism(ctx, "SDS_red_spear_shaft", 10, 0.085, az + 0.75, az + 4.65, "crimson_spear", spear_grp, bevel=0.008).location = (ax, ay, 0.0)
    prism(ctx, "SDS_red_spear_head", 4, 0.30, az + 4.55, az + 5.75, "crimson_spear", spear_grp, r_top=0.02, bevel=0.01).location = (ax, ay, 0.0)
    for barb_i, bz in enumerate((az + 4.50, az + 4.82)):
        box(ctx, f"SDS_red_spear_barb_{barb_i}", (ax, ay, bz), (0.65 - 0.14 * barb_i, 0.11, 0.16), "crimson_spear", spear_grp, rot=(0.0, 0.28, 0.4), bevel=0.01)

    bm_vx = bmesh.new()
    n_sp = 44
    pts_in_t, pts_out_t, pts_in_b, pts_out_b = [], [], [], []
    for i in range(n_sp + 1):
        t = i / n_sp
        ang = t * 3.8 * math.pi
        rad = 0.30 + 1.85 * (t ** 0.85)
        zz = az + 1.12 - 0.34 * t + 0.11 * math.sin(ang * 2.0)
        xi, yi = ax + (rad - 0.22) * math.cos(ang), ay + (rad - 0.22) * math.sin(ang)
        xo, yo = ax + (rad + 0.22) * math.cos(ang), ay + (rad + 0.22) * math.sin(ang)
        pts_in_t.append(bm_vx.verts.new((xi, yi, zz + 0.035)))
        pts_out_t.append(bm_vx.verts.new((xo, yo, zz + 0.075)))
        pts_in_b.append(bm_vx.verts.new((xi, yi, zz - 0.035)))
        pts_out_b.append(bm_vx.verts.new((xo, yo, zz + 0.015)))
    for i in range(n_sp):
        bm_vx.faces.new([pts_in_t[i], pts_out_t[i], pts_out_t[i + 1], pts_in_t[i + 1]])
        bm_vx.faces.new([pts_out_b[i], pts_in_b[i], pts_in_b[i + 1], pts_out_b[i + 1]])
        bm_vx.faces.new([pts_in_b[i], pts_in_t[i], pts_in_t[i + 1], pts_in_b[i + 1]])
        bm_vx.faces.new([pts_out_t[i], pts_out_b[i], pts_out_b[i + 1], pts_out_t[i + 1]])
    bm_vx.faces.new([pts_in_b[0], pts_out_b[0], pts_out_t[0], pts_in_t[0]])
    bm_vx.faces.new([pts_in_t[n_sp], pts_out_t[n_sp], pts_out_b[n_sp], pts_in_b[n_sp]])
    _finish(ctx, bm_vx, "SDS_blue_violet_vortex", "rune_vortex", spear_grp, uv_scale=0.35, smooth=True)

    # 6 Lư lửa đồng phóng lớn (~1,55×) + ngọn lửa cam rực đa lưỡi + quầng ánh lửa ấm trên sàn sân lễ đài (`SDS_brazier_0..5`)
    brazier_positions = (
        (10.0, -8.8, Z_COURTYARD),
        (21.6, -8.8, Z_COURTYARD),
        (10.0, -0.4, Z_COURTYARD),
        (22.8, -0.6, Z_COURTYARD),
        (9.6, 3.6, Z_CITADEL),
        (26.0, 3.6, Z_CITADEL),
    )
    for b_i, (bx, by, bz) in enumerate(brazier_positions):
        bz_g = group(ctx, f"SDS_brazier_{b_i}", court_grp)
        prism(ctx, f"SDS_brazier_ped_{b_i}", 8, 0.56, bz, bz + 0.96, "bronze_brazier", bz_g, r_top=0.34, bevel=0.025).location = (bx, by, 0.0)
        prism(ctx, f"SDS_brazier_bowl_{b_i}", 14, 0.48, bz + 0.94, bz + 1.52, "bronze_brazier", bz_g, r_top=1.04, bevel=0.025).location = (bx, by, 0.0)
        # Than hồng rực miệng chậu + 3 lưỡi lửa cam ấm (`emit = 0.49 <= 0.50`) + quầng sáng ấm dưới chân chậu
        prism(ctx, f"SDS_brazier_embers_{b_i}", 12, 0.92, bz + 1.44, bz + 1.62, "brazier_fire", bz_g, r_top=0.82, bevel=0.02).location = (bx, by, 0.0)
        prism(ctx, f"SDS_brazier_flame_{b_i}", 8, 0.78, bz + 1.52, bz + 3.05, "brazier_fire", bz_g, r_top=0.08, bevel=0.02).location = (bx, by, 0.0)
        for fl_k, (ox, oy, fh, rot_x) in enumerate(((-0.28, -0.18, 2.55, 0.16), (0.28, 0.16, 2.65, -0.15))):
            fl_sub = prism(ctx, f"SDS_brazier_tongue_{b_i}_{fl_k}", 6, 0.44, 0.0, fh - 1.48, "brazier_fire", bz_g, r_top=0.05, bevel=0.015)
            fl_sub.location = (bx + ox, by + oy, bz + 1.50)
            fl_sub.rotation_euler = (rot_x, -rot_x * 0.8, fl_k * 1.2)
        if "fire_glow_pool" in ctx.mats and b_i < 4:
            prism(ctx, f"SDS_brazier_glow_{b_i}", 18, 2.15, bz + 0.01, bz + 0.04, "fire_glow_pool", bz_g, r_in=0.52, bevel=0.005).location = (bx, by, 0.0)

    # 4 Cờ đuôi nheo trơn không huy hiệu nhân vật (`SDS_banner_0..3`)
    banner_positions = (
        (8.6, 2.6, Z_CITADEL + 1.9),
        (11.8, 6.2, Z_CITADEL + 1.9),
        (24.4, 6.2, Z_CITADEL + 1.9),
        (27.2, 2.6, Z_CITADEL + 1.9),
    )
    for bn_i, (px, py, pz) in enumerate(banner_positions):
        bn_g = group(ctx, f"SDS_banner_{bn_i}", court_grp)
        prism(ctx, f"SDS_banner_pole_{bn_i}", 8, 0.07, pz, pz + 6.2, "iron_dark", bn_g, bevel=0.005).location = (px, py, 0.0)
        box(ctx, f"SDS_banner_cross_{bn_i}", (px, py, pz + 5.65), (1.30, 0.07, 0.07), "iron_dark", bn_g, bevel=0.005)
        box(ctx, f"SDS_banner_pennant_{bn_i}", (px, py, pz + 3.85), (1.10, 0.06, 3.5), "banner_cloth", bn_g, rot=(0.0, 0.0, CAM_AZ_RAD), bevel=0.01)

    # Lâu đài chính cửa Gothic 5 chóp nón phóng đại ~1,28× (`16,2 × 15,0 × 23,8 m`, đỉnh z = 46,0 m) + vòng trụ bay `flying buttress`
    keep_glb = find_sculpt_path(ctx, ("e6_gothic_keep.glb",), ("gothic_keep", "keep"))
    if keep_glb is not None:
        keep_ob = import_sculpt(
            ctx, keep_glb, "SDS_gothic_keep", decimate=0.78, max_tris=90_000,
            height=23.8, width=16.2, depth=15.0,
        )
        keep_ob.rotation_mode = "XYZ"
        keep_ob.location = KEEP_POS
        keep_ob.rotation_euler = (0.0, 0.0, CAM_AZ_RAD)
        keep_ob.parent = keep_parent
    else:
        keep_ob = _build_procedural_gothic_keep(ctx, "SDS_gothic_keep", keep_parent, cone_mat=cone_mat_key)
        keep_ob.rotation_mode = "XYZ"
        keep_ob.location = KEEP_POS
        keep_ob.rotation_euler = (0.0, 0.0, CAM_AZ_RAD)
    keep_ob["is_sculpt"] = True
    keep_ob["sculpt_kind"] = "e6_gothic_keep"

    butt_grp = _build_keep_flying_buttresses_and_turrets(
        ctx, keep_parent, cone_mat_key=cone_mat_key,
        flyer_mat_key="brass_gold" if cone_mat_key == "brass_gold" and "brass_gold" in ctx.mats else "fort_trim",
    )

    return {
        "courtyard": court_grp,
        "altar": altar_grp,
        "spear": spear_grp,
        "keep": keep_ob,
        "keep_buttresses": butt_grp,
    }
