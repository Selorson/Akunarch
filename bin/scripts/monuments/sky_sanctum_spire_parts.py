"""
Bộ hàm dựng Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi (A5 `sky-sanctum-spire`) —
dùng chung cho BẢN THẬT (`monuments/assemble_sky_sanctum_spire.py`)
và BẢN CƠ KHÍ (`clockwork/sky_sanctum_spire_mechanism_parts.py`).

Nguồn: `docs/p_all/wave2_design.md` (mục A5, 0,056 m/px) & `concept_house_a5_sky_archipelago_{real,clockwork}_hero.jpg`.
Đơn vị mét, Blender Z-up, tâm tháp đảo chính tại gốc:
  - Camera xem trước nhìn từ (+X, −Y) (−48°):
    + Góc gần camera nhất (−45°): obelisk trước + vách đá lớn (nơi đặt bánh nan Ø 6 m ở bản cơ khí).
    + Nhánh trước-trái (−90° / −Y): cửa gỗ vòm nhọn tháp chính → cầu thang xuống cầu cạn bến 4 nhịp vòm + phi thuyền buồm cánh.
    + Nhánh trước-phải (0° / +X): cầu vòm 3 + 2 xích treo → Đảo vệ tinh 3 (thấp hơn, z = −1.8 m) + bonsai lá ngà.
    + Nhánh sau-phải (+90° / +Y): cầu vòm 2 + 2 xích treo → Đảo vệ tinh 2 (cao vừa, z = +1.0 m) + bonsai lá ngà.
    + Nhánh sau-trái (180° / −X): cầu vòm 1 + 2 xích treo → Đảo vệ tinh 1 (cao nhất, z = +2.4 m) + bonsai lá ngà.
"""

from __future__ import annotations

import colorsys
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

SLUG = "sky-sanctum-spire"
PROJ_DIR = Path(r"E:\Akunarch\projects\sky-sanctum-spire")
REAL_PARTS_DIR = PROJ_DIR / "parts"
CW_PARTS_DIR = PROJ_DIR / "clockwork" / "parts"

# ---------------- mốc kích thước (m) ----------------
MAIN_ISLAND_R = 10.5       # Đảo chính Ø 21 m
Z_MAIN_BOT = -17.0         # Đáy chóp đá đảo chính
Z_DECK = 0.0               # Mặt sàn đảo chính
Z_DAIS_TOP = 0.65          # Đỉnh 3 bậc thềm tròn Ø 11.4 m
TOWER_R = 3.55             # Tháp bát giác Ø 7,1 m bề thế đúng concept
Z_T1_TOP = 8.15            # Đỉnh tầng 1 tháp
Z_T2_TOP = 15.65           # Đỉnh tầng 2 tháp (cao 15 m từ bệ)
Z_CROWN_TOP = 17.10        # Nắp bát giác loe
ARM_CENTER_Z = 22.0        # Tâm hỗn thiên nghi z = 22 m
ARM_OUTER_R = 4.85         # Hỗn thiên nghi Ø 9,7 m
OBELISK_R = 5.98           # Bán kính đặt 4 trụ obelisk góc chéo (đồng tâm với g_ob1..4 ở bản cơ khí)

# Tọa độ 3 đảo vệ tinh: (tên, góc_độ, bán_kính_tâm, z_mặt_trên, đường_kính, chiều_sâu)
SAT_ISLANDS = (
    ("sat_0", 180.0, 17.6, 2.40, 6.8, 8.2),   # Sau-trái (−X)
    ("sat_1", 90.0, 17.0, 1.00, 6.4, 7.8),    # Sau-phải (+Y)
    ("sat_2", 0.0, 17.2, -1.80, 6.6, 8.0),    # Trước-phải (+X)
)


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    parts_dirs: tuple[Path, ...] = (REAL_PARTS_DIR, CW_PARTS_DIR)


# ---------------- vật liệu PBR (pha lê emission <= 0.6 theo Luật L4) ----------------

def _build_rainbow_crystal_material(name: str = "SSS_rainbow_crystal_mat", emit_strength: float = 0.58):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Emission Strength"].default_value = min(0.60, emit_strength)

    w, h = 128, 128
    img = bpy.data.images.new(f"{name}_img", width=w, height=h, alpha=False)
    pixels = [0.0] * (w * h * 4)
    for iy in range(h):
        vy = (iy / (h - 1)) * 2.0 - 1.0
        for ix in range(w):
            vx = (ix / (w - 1)) * 2.0 - 1.0
            # Trải phổ cầu vồng đúng góc concept: trái = tím/chàm, đỉnh = hồng/đỏ, phải = vàng/lục, đáy = ngọc/lam
            ang = ((math.radians(105.0) - math.atan2(vy, vx)) % (2.0 * math.pi)) / (2.0 * math.pi)
            rad = min(1.0, math.hypot(vx, vy))
            sat = max(0.32, min(0.94, 0.42 + 0.58 * (rad ** 0.72)))
            val = max(0.86, min(1.0, 1.0 - 0.10 * rad))
            r, g, b = colorsys.hsv_to_rgb(ang, sat, val)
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
        "cliff_rock": ph("SSS_cliff_rock", "rock_face_03", base_override_linear=(0.28, 0.20, 0.15), contrast=1.42, ao_strength=0.60),
        "moss_top": ph("SSS_moss_top", "aerial_grass_rock", base_override_linear=(0.22, 0.34, 0.14), contrast=1.35, ao_strength=0.50),
        "white_stone": ph("SSS_white_stone", "large_sandstone_blocks_01", base_override_linear=(0.85, 0.83, 0.78), contrast=1.08),
        "white_trim": ph("SSS_white_trim", "large_sandstone_blocks_01", base_override_linear=(0.92, 0.90, 0.86), contrast=1.04),
        "plaza_stone": ph("SSS_plaza_stone", "mossy_cobblestone", base_override_linear=(0.66, 0.65, 0.60), contrast=1.18),
        "stone_trim": ph("SSS_stone_trim", "large_sandstone_blocks_01", base_override_linear=(0.72, 0.69, 0.63), contrast=1.16),
        "brass_gold": ph("SSS_brass_gold", "metal_plate_02", base_override_linear=(0.72, 0.52, 0.21), metallic=0.80, rough_scale=0.44, contrast=1.25),
        "bronze_ring": ph("SSS_bronze_ring", "rusty_metal_03", base_override_linear=(0.58, 0.40, 0.16), metallic=0.82, rough_scale=0.48, contrast=1.28),
        "wood_door": ph("SSS_wood_door", "brown_planks_03", base_override_linear=(0.25, 0.14, 0.07), contrast=1.30),
        "sail_canvas": ph("SSS_sail_canvas", "large_sandstone_blocks_01", base_override_linear=(0.82, 0.74, 0.58), contrast=1.08),
        "iron_chain": ph("SSS_iron_chain", "metal_plate_02", base_override_linear=(0.22, 0.20, 0.18), metallic=0.78, rough_scale=0.56),
        "window_glass": ph("SSS_window_glass", "metal_plate_02", base_override_linear=(0.14, 0.18, 0.23), metallic=0.35, rough_scale=0.22),
        "ivory_bark": ph("SSS_ivory_bark", "bark_brown_02", base_override_linear=(0.38, 0.32, 0.25), contrast=1.25),
        "ivory_leaf": ph("SSS_ivory_leaf", "large_sandstone_blocks_01", base_override_linear=(0.90, 0.87, 0.76), contrast=1.06),
        "cloud": ph("SSS_cloud", "large_sandstone_blocks_01", base_override_linear=(0.92, 0.94, 0.97), contrast=1.02),
        "rainbow_crystal": _build_rainbow_crystal_material("SSS_rainbow_crystal_mat", emit_strength=0.58),
    }


# ---------------- tiện ích hình học & nạp TRELLIS.2 ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
    e.rotation_mode = "XYZ"
    if parent is not None:
        e.parent = parent
    return e


def _finish(ctx: Ctx, bm, name, mat, parent, uv_scale=0.38, smooth=False, location=(0, 0, 0), rotation=(0, 0, 0)):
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


def box(ctx: Ctx, name, center, size, mat, parent, rot=(0, 0, 0), bevel=0.02, uv=0.38):
    ob = kit.add_beveled_box(ctx.scene, name, center, size, ctx.mats[mat], parent, rot_xyz=rot, bevel=bevel, uv_scale=uv)
    ob.rotation_mode = "XYZ"
    return ob


def prism(ctx: Ctx, name, sides, r_out, z0, z1, mat, parent, r_in=0.0, r_top=None, rot=0.0, bevel=0.02, uv=0.34):
    obj = kit.add_prism_ring(
        ctx.scene, name, r_out, r_in, z0, z1, sides=sides, bevel=bevel, rot_offset=rot,
        r_outer_top=r_top, r_inner_top=None if r_top is None else (r_in if r_in > 0 else 0.0)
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


def import_sculpt(ctx: Ctx, path: Path, name: str, decimate: float, height: float | None = None,
                  width: float | None = None, depth: float | None = None, align_top_z0: bool = False,
                  min_island: float = 0.08, override_mat: str | None = None) -> bpy.types.Object:
    """Nhập mesh TRELLIS.2 (.glb), ép rotation_mode = 'XYZ' TRƯỚC khi xoay (Luật L8), mặt trước hướng −Y."""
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
    if 0.0 < decimate < 0.99:
        mod = ob.modifiers.new("decimate", "DECIMATE")
        mod.ratio = decimate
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
                        if float(nd.inputs["Emission Strength"].default_value) > 0.6:
                            nd.inputs["Emission Strength"].default_value = 0.5
    return ob


# ---------------- Fallback proxy sạch cho 3 sculpt khi chạy CPU chưa có TRELLIS ----------------

def _build_procedural_island_mesh(ctx: Ctx, name: str, diam: float, depth: float,
                                  rock_mat: str = "cliff_rock", top_mat: str = "moss_top") -> bpy.types.Object:
    """Đảo đá chóp ngược phân tầng phủ cỏ rêu trên đỉnh (mặt trên tại z=0, chóp dưới tại z=-depth, mặt trước −Y)."""
    bm = bmesh.new()
    r_top = diam * 0.5
    n_az, n_z = 36, 14
    rings = []
    for iz in range(n_z + 1):
        fz = iz / n_z  # 0 = đáy nhọn (-depth), 1 = mặt trên (0)
        z = -depth * (1.0 - fz)
        # Dáng chóp ngược phân bậc vách đá
        profile = (fz ** 0.62)
        step_ledge = 0.06 * math.sin(fz * math.pi * 5.0) if 0.15 < fz < 0.95 else 0.0
        rr_base = max(0.18, r_top * (profile + step_ledge))
        ring = []
        for ia in range(n_az):
            a = 2.0 * math.pi * ia / n_az
            ca, sa = math.cos(a), math.sin(a)
            n_val = mb.fbm3(ca * 2.2, sa * 2.2, fz * 3.4, seed=4.7)
            crag = 1.0 + (0.18 * n_val * (1.0 - 0.55 * fz))
            rr = rr_base * crag
            zz = z + (0.25 * n_val if iz < n_z else 0.0)
            ring.append(bm.verts.new((rr * ca, rr * sa, zz)))
        rings.append(ring)

    v_bot = bm.verts.new((0.0, 0.0, -depth - 0.25))
    v_top = bm.verts.new((0.0, 0.0, 0.04))
    for ia in range(n_az):
        ian = (ia + 1) % n_az
        bm.faces.new([v_bot, rings[0][ian], rings[0][ia]])
        bm.faces.new([rings[n_z][ia], rings[n_z][ian], v_top])
    for iz in range(n_z):
        for ia in range(n_az):
            ian = (ia + 1) % n_az
            bm.faces.new([rings[iz][ia], rings[iz][ian], rings[iz + 1][ian], rings[iz + 1][ia]])

    ob = _finish(ctx, bm, name, rock_mat, None, uv_scale=0.28, smooth=False)
    ob.data.materials.append(ctx.mats[top_mat])
    for poly in ob.data.polygons:
        if poly.normal.z > 0.62 and poly.center.z > -depth * 0.18:
            poly.material_index = 1
    return ob


def _build_procedural_bonsai_mesh(ctx: Ctx, name: str, leaf_mat: str = "ivory_leaf") -> bpy.types.Object:
    """Bonsai cổ thụ thân xoắn, tán mây lá trắng ngà (cao 4.8 m, đáy ở z=0, mặt trước −Y)."""
    bm = bmesh.new()
    # Thân uốn lượn
    spine = [
        (0.0, 0.0, 0.0, 0.36),
        (-0.22, -0.05, 0.75, 0.28),
        (0.18, -0.08, 1.55, 0.22),
        (0.05, 0.04, 2.35, 0.16),
        (-0.15, -0.04, 3.15, 0.11),
        (0.0, 0.0, 3.85, 0.07),
    ]
    t_rings = []
    for cx, cy, cz, rad in spine:
        t_rings.append([bm.verts.new((cx + rad * math.cos(2 * math.pi * k / 8), cy + rad * math.sin(2 * math.pi * k / 8), cz)) for k in range(8)])
    bm.faces.new(list(reversed(t_rings[0])))
    bm.faces.new(t_rings[-1])
    for i in range(len(t_rings) - 1):
        for k in range(8):
            kn = (k + 1) % 8
            bm.faces.new([t_rings[i][k], t_rings[i][kn], t_rings[i + 1][kn], t_rings[i + 1][k]])

    # 5 cụm tán lá bonsai dẹt tròn
    pads = [
        (-1.15, -0.15, 2.25, 1.05, 0.42),
        (1.18, -0.10, 2.55, 1.12, 0.45),
        (-0.65, 0.45, 3.30, 0.98, 0.40),
        (0.72, -0.25, 3.55, 0.95, 0.38),
        (0.0, 0.0, 4.25, 1.35, 0.52),
    ]
    for px, py, pz, rx, rz in pads:
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in res["verts"]:
            v.co.x = px + v.co.x * rx
            v.co.y = py + v.co.y * rx * 0.85
            v.co.z = pz + v.co.z * rz

    ob = _finish(ctx, bm, name, leaf_mat, None, uv_scale=0.55, smooth=True)
    ob.data.materials.append(ctx.mats["ivory_bark"])
    for poly in ob.data.polygons:
        if poly.center.z < 1.95 and math.hypot(poly.center.x, poly.center.y) < 0.55:
            poly.material_index = 1
    return ob


def _build_procedural_airship_mesh(ctx: Ctx, name: str) -> bpy.types.Object:
    """Phi thuyền gỗ 2 cột buồm tam giác + đôi cánh màng hai mạn (dài 9.2 m, trống 100% không người theo Luật L4)."""
    bm = bmesh.new()
    # Thân tàu chạy dọc trục X (-4.4 .. +4.4), mặt mạn nhìn ra −Y
    n_x = 14
    rings = []
    for ix in range(n_x + 1):
        u = (ix / n_x) * 2.0 - 1.0
        x = u * 4.4
        w = max(0.08, 1.18 * (1.0 - (u * u) ** 1.4))
        z_bot = 0.15 + 0.55 * (u ** 4)
        z_top = 1.25 + 0.65 * (u ** 4) + (0.35 if u > 0.35 else 0.0)
        pts = [(x, -w * 0.6, z_bot), (x, -w, z_top), (x, w, z_top), (x, w * 0.6, z_bot)]
        rings.append([bm.verts.new(p) for p in pts])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    for ix in range(n_x):
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([rings[ix][k], rings[ix + 1][k], rings[ix + 1][kn], rings[ix][kn]])

    # 2 cột buồm + 2 cánh buồm tam giác + 2 cánh màng hai mạn
    for mx_p, h_m in ((-1.1, 5.2), (1.2, 6.0)):
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.09, radius2=0.04, depth=h_m)
        bmesh.ops.translate(bm, vec=(mx_p, 0.0, 1.2 + h_m * 0.5), verts=res["verts"])
        # Buồm tam giác dày 0.05 m
        for sy in (-0.025, 0.025):
            s_pts = [(mx_p - 1.7, sy, 1.8), (mx_p + 1.5, sy, 2.1), (mx_p + 0.3, sy, 1.2 + h_m * 0.95)]
            vs = [bm.verts.new(p) for p in s_pts]
            bm.faces.new(vs if sy > 0 else list(reversed(vs)))

    for sgn in (-1.0, 1.0):
        w_pts = [
            (-0.8, sgn * 1.05, 0.95),
            (1.4, sgn * 1.05, 0.95),
            (2.2, sgn * 3.45, 0.35),
            (-0.4, sgn * 3.15, 0.25),
        ]
        vw_t = [bm.verts.new((px, py, pz + 0.03)) for px, py, pz in w_pts]
        vw_b = [bm.verts.new((px, py, pz - 0.03)) for px, py, pz in w_pts]
        bm.faces.new(vw_t if sgn > 0 else list(reversed(vw_t)))
        bm.faces.new(list(reversed(vw_b)) if sgn > 0 else vw_b)

    ob = _finish(ctx, bm, name, "wood_door", None, uv_scale=0.45, smooth=False)
    ob.data.materials.append(ctx.mats["sail_canvas"])
    for poly in ob.data.polygons:
        if poly.center.z > 2.0 or abs(poly.center.y) > 1.35:
            poly.material_index = 1
    return ob


# ---------------- 1. Đảo chính + 3 đảo vệ tinh + 3 bonsai + 6 cụm mây ----------------

def build_islands_and_clouds(ctx: Ctx, parent_main, parent_sat,
                             island_rock_override: str | None = None,
                             bonsai_leaf_override: str | None = None) -> None:
    isl_glb = find_sculpt_path(ctx, ("a5_floating_island.glb", "floating_island.glb"), keywords=("island",))
    # Đảo chính Ø 21 m, sâu 17 m (đỉnh tại z = 0, mặt trước xoay về hướng camera −45°)
    if isl_glb is not None:
        main_isl = import_sculpt(
            ctx, isl_glb, "SSS_main_island", decimate=0.55, height=17.0, width=21.0, depth=21.0,
            align_top_z0=True, override_mat=island_rock_override
        )
    else:
        main_isl = _build_procedural_island_mesh(
            ctx, "SSS_main_island", diam=21.0, depth=17.0,
            rock_mat=island_rock_override or "cliff_rock",
            top_mat=island_rock_override or "moss_top",
        )
    main_isl.rotation_mode = "XYZ"
    main_isl.location = (0.0, 0.0, Z_DECK)
    main_isl.rotation_euler = (0.0, 0.0, math.radians(-45.0) + math.pi / 2)
    main_isl.parent = parent_main

    # 3 đảo vệ tinh (sau-trái 180°, sau-phải +90°, trước-phải 0°)
    if isl_glb is not None:
        sat_src = import_sculpt(
            ctx, isl_glb, "SSS_sat_island_0", decimate=0.35, height=8.0, width=6.6, depth=6.6,
            align_top_z0=True, override_mat=island_rock_override
        )
    else:
        sat_src = _build_procedural_island_mesh(
            ctx, "SSS_sat_island_0", diam=6.6, depth=8.0,
            rock_mat=island_rock_override or "cliff_rock",
            top_mat=island_rock_override or "moss_top",
        )

    bonsai_glb = find_sculpt_path(ctx, ("a5_ivory_bonsai.glb", "ivory_bonsai.glb"), keywords=("bonsai",))
    if bonsai_glb is not None:
        bon_src = import_sculpt(
            ctx, bonsai_glb, "SSS_bonsai_0", decimate=0.50, height=6.8, width=7.0, depth=6.4,
            override_mat=bonsai_leaf_override
        )
    else:
        bon_src = _build_procedural_bonsai_mesh(ctx, "SSS_bonsai_0", leaf_mat=bonsai_leaf_override or "ivory_leaf")

    for idx, (_tag, ang_deg, rad, z_top, diam, dep) in enumerate(SAT_ISLANDS):
        a = math.radians(ang_deg)
        cx, cy = rad * math.cos(a), rad * math.sin(a)
        isl = sat_src if idx == 0 else sat_src.copy()
        if idx > 0:
            isl.name = f"SSS_sat_island_{idx}"
            ctx.scene.collection.objects.link(isl)
        isl.rotation_mode = "XYZ"
        isl.location = (cx, cy, z_top)
        isl.rotation_euler = (0.0, 0.0, a + math.pi / 2)
        isl.scale = ((diam * 1.08) / 6.6, (diam * 1.08) / 6.6, dep / 8.0)
        isl.parent = parent_sat

        # Mỏm đá rêu gồ ghề tự nhiên phía rìa ngoài đảo vệ tinh (bỏ hoàn toàn khối nón cụt trơn)
        crag_a = a + math.radians(28.0 if idx != 1 else -28.0)
        crag_x = cx + 1.85 * math.cos(crag_a)
        crag_y = cy + 1.85 * math.sin(crag_a)
        crag_ob = mb.add_craggy_megalith(
            ctx.scene,
            f"SSS_sat_crag_{idx}",
            (crag_x, crag_y, z_top + 0.90),
            (2.55, 2.35, 2.95),
            ctx.mats[island_rock_override or "cliff_rock"],
            parent_sat,
            taper_top=0.45,
            crag_amp=0.26,
            seed=3.7 + idx * 2.1,
        )
        crag_ob.rotation_mode = "XYZ"
        # Phiến rêu thấp tự nhiên ôm rễ bonsai
        bx = cx + 0.55 * math.cos(a - math.radians(14.0))
        by = cy + 0.55 * math.sin(a - math.radians(14.0))
        root_mound = mb.add_craggy_megalith(
            ctx.scene,
            f"SSS_sat_moss_ledge_{idx}",
            (bx, by, z_top - 0.10),
            (2.85, 2.65, 0.72),
            ctx.mats[island_rock_override or "moss_top"],
            parent_sat,
            taper_top=0.78,
            crag_amp=0.14,
            seed=8.3 + idx * 1.7,
        )
        root_mound.rotation_mode = "XYZ"

        # Bonsai lá ngà bám trực tiếp lên mỏm đá rêu (quay mặt trước −Y hướng ra ngoài theo bán kính)
        bon = bon_src if idx == 0 else bon_src.copy()
        if idx > 0:
            bon.name = f"SSS_bonsai_{idx}"
            ctx.scene.collection.objects.link(bon)
        bon.rotation_mode = "XYZ"
        bon.location = (bx, by, z_top - 0.08)
        bon_rot_z = math.atan2(by, bx) + math.pi / 2
        bon.rotation_euler = (0.0, 0.0, bon_rot_z)
        bon.parent = parent_sat

        # Đệm tán mây lá trắng ngà (hoặc vàng đồng ở bản cơ khí) dày dặn trên ngọn bonsai để đọc rõ từ xa
        bm_fol = bmesh.new()
        fol_pads = [
            (-1.55, -0.20, 3.85, 1.35, 0.46),
            (1.60, -0.15, 4.20, 1.45, 0.48),
            (-0.85, 0.65, 5.05, 1.25, 0.44),
            (0.95, -0.40, 5.35, 1.22, 0.42),
            (0.05, 0.05, 6.05, 1.65, 0.54),
        ]
        for px, py, pz, rx, rz in fol_pads:
            res = bmesh.ops.create_icosphere(bm_fol, subdivisions=2, radius=1.0)
            for v in res["verts"]:
                n_j = 1.0 + 0.12 * mb.fbm3(v.co.x * 2.1, v.co.y * 2.1, v.co.z * 2.1, seed=idx + 1.5)
                v.co.x = px + v.co.x * rx * n_j
                v.co.y = py + v.co.y * rx * 0.84 * n_j
                v.co.z = pz + v.co.z * rz * n_j
        _finish(
            ctx, bm_fol, f"SSS_bonsai_canopy_{idx}", bonsai_leaf_override or "ivory_leaf", parent_sat,
            uv_scale=0.55, smooth=True, location=(bx, by, z_top - 0.08), rotation=(0.0, 0.0, bon_rot_z)
        )

    # 6 cụm mây bồng bềnh đa tầng (ôm chân cầu cạn bến, chóp đảo chính và 3 đảo vệ tinh)
    cloud_specs = [
        (-1.2, -16.2, -8.3, 1.55),
        (4.8, -9.2, -10.8, 1.35),
        (-16.2, -4.2, -3.6, 1.25),
        (4.5, 13.8, -4.2, 1.25),
        (15.6, -3.2, -7.8, 1.20),
        (-0.8, -3.8, -13.4, 1.45),
    ]
    for ci, (cx, cy, cz, sc) in enumerate(cloud_specs):
        bm_c = bmesh.new()
        puffs = [
            (0.0, 0.0, 0.12, 2.25, 0.82),
            (-1.85, 0.35, -0.10, 1.65, 0.68),
            (1.90, -0.30, -0.08, 1.72, 0.70),
            (-0.75, -1.15, -0.18, 1.45, 0.60),
            (0.85, 1.10, -0.14, 1.50, 0.62),
            (-2.95, -0.25, -0.28, 1.15, 0.48),
            (3.05, 0.20, -0.26, 1.18, 0.50),
        ]
        for px, py, pz, rx, rz in puffs:
            res = bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=1.0)
            for v in res["verts"]:
                v.co.x = (px + v.co.x * rx) * sc
                v.co.y = (py + v.co.y * rx * 0.82) * sc
                v.co.z = (pz + v.co.z * rz) * sc
        _finish(ctx, bm_c, f"SSS_cloud_{ci}", "cloud", parent_main, uv_scale=0.35, smooth=True, location=(cx, cy, cz))


# ---------------- 2. Sàn đá + bậc thềm tròn Ø11m + 4 Obelisk góc ----------------

def build_plaza_and_obelisks(ctx: Ctx, parent) -> bpy.types.Object:
    g = group(ctx, "SSS_plaza_grp", parent)
    # Sàn lát đá đảo chính (SSS_plaza_stone — bản cơ khí DROP thay bằng sàn đồng + rãnh bánh răng)
    plaza = group(ctx, "SSS_plaza_stone", g)
    prism(ctx, "SSS_plaza_disc", 48, 9.75, Z_DECK - 0.12, Z_DECK + 0.14, "plaza_stone", plaza, bevel=0.02)
    prism(ctx, "SSS_plaza_curb", 48, 10.30, Z_DECK - 0.18, Z_DECK + 0.22, "stone_trim", plaza, r_in=9.65, bevel=0.02)

    # 3 bậc thềm tròn trắng quanh chân tháp (bản cơ khí có thể DROP SSS_tower_dais để lộ g_tr 160T)
    dais = group(ctx, "SSS_tower_dais", g)
    for k, (rr, z0, z1) in enumerate(((5.75, 0.14, 0.31), (5.20, 0.31, 0.48), (4.65, 0.48, Z_DAIS_TOP))):
        prism(ctx, f"SSS_dais_step_{k}", 48, rr, z0, z1, "white_stone", dais, bevel=0.015)

    # 4 Obelisk ở 4 góc chéo (-45°, +45°, +135°, -135°, r = OBELISK_R = 5.98 m)
    for idx, ang_deg in enumerate((-45.0, 45.0, 135.0, -135.0)):
        og = group(ctx, f"SSS_obelisk_{idx}", g)
        a = math.radians(ang_deg)
        ox, oy = OBELISK_R * math.cos(a), OBELISK_R * math.sin(a)
        box(ctx, f"SSS_obelisk_{idx}_base", (ox, oy, 0.48), (1.36, 1.36, 0.68), "stone_trim", og, rot=(0, 0, a))
        sh = prism(ctx, f"SSS_obelisk_{idx}_shaft", 4, 0.68, 0.82, 4.45, "white_stone", og, r_top=0.40, rot=a + math.pi / 4, bevel=0.02)
        sh.location = (ox, oy, 0.0)
        tip = prism(ctx, f"SSS_obelisk_{idx}_tip", 4, 0.40, 4.45, 5.18, "brass_gold", og, r_top=0.03, rot=a + math.pi / 4, bevel=0.01)
        tip.location = (ox, oy, 0.0)
    return g


# ---------------- 3. Tháp bát giác 2 tầng trắng + 16 cửa sổ lancet vòm nhọn + cửa gỗ + nắp loe ----------------

def _pointed_lancet_profile(half_w: float, z_bot: float, z_spring: float, z_apex: float, n_arc: int = 7) -> list[tuple[float, float]]:
    """Biên dạng 2D (y, z) khép kín cho ô cửa sổ vòm nhọn Gothic (nằm trong mặt YZ, pháp tuyến hướng +X)."""
    pts: list[tuple[float, float]] = [(-half_w, z_bot), (half_w, z_bot)]
    arch_h = max(0.25, z_apex - z_spring)
    # Nửa phải đi từ (+half_w, z_spring) lên đỉnh (0, z_apex)
    for i in range(n_arc + 1):
        t = i / n_arc
        yy = half_w * math.cos(t * math.pi * 0.5)
        zz = z_spring + arch_h * (math.sin(t * math.pi * 0.5) ** 0.85)
        pts.append((yy, zz))
    # Nửa trái đi từ đỉnh xuống (-half_w, z_spring)
    for i in range(1, n_arc + 1):
        t = i / n_arc
        yy = -half_w * math.sin(t * math.pi * 0.5)
        zz = z_spring + arch_h * (math.cos(t * math.pi * 0.5) ** 0.85)
        pts.append((yy, zz))
    return pts


def _extrude_yz_ring(bm: bmesh.types.BMesh, outer_pts: list[tuple[float, float]],
                     inner_pts: list[tuple[float, float]], x0: float, x1: float) -> None:
    n = len(outer_pts)
    of = [bm.verts.new((x1, y, z)) for y, z in outer_pts]
    ob = [bm.verts.new((x0, y, z)) for y, z in outer_pts]
    inf = [bm.verts.new((x1, y, z)) for y, z in inner_pts]
    inb = [bm.verts.new((x0, y, z)) for y, z in inner_pts]
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new([of[k], of[kn], inf[kn], inf[k]])
        bm.faces.new([ob[kn], ob[k], inb[k], inb[kn]])
        bm.faces.new([of[kn], of[k], ob[k], ob[kn]])
        bm.faces.new([inf[k], inf[kn], inb[kn], inb[k]])


def _extrude_yz_plate(bm: bmesh.types.BMesh, pts: list[tuple[float, float]], x0: float, x1: float) -> None:
    vf = [bm.verts.new((x1, y, z)) for y, z in pts]
    vb = [bm.verts.new((x0, y, z)) for y, z in pts]
    bm.faces.new(vf)
    bm.faces.new(list(reversed(vb)))
    n = len(pts)
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new([vf[kn], vf[k], vb[k], vb[kn]])


def _build_gothic_lancet_window(ctx: Ctx, wg: bpy.types.Object, w_idx: int,
                                cx: float, cy: float, zm: float, w_win: float, h_win: float, ang_rad: float) -> None:
    """Dựng 1 ô cửa sổ lancet vòm nhọn Gothic có gờ đá trắng + kính sẫm + nan hoa văn trắng nổi rõ."""
    trim_mat = "white_trim" if "white_trim" in ctx.mats else "stone_trim"
    hw_out = w_win * 0.5
    hw_in = hw_out - 0.15
    z_bot_out = -h_win * 0.5
    z_apex_out = h_win * 0.5
    z_spring = z_apex_out - min(h_win * 0.34, w_win * 0.72)

    # 1. Khung gờ vòm nhọn đá trắng + bệ cửa sổ nhô ra ngoài mặt tường
    bm_fr = bmesh.new()
    outer_p = _pointed_lancet_profile(hw_out, z_bot_out, z_spring, z_apex_out, n_arc=8)
    inner_p = _pointed_lancet_profile(hw_in, z_bot_out + 0.14, z_spring - 0.04, z_apex_out - 0.16, n_arc=8)
    _extrude_yz_ring(bm_fr, outer_p, inner_p, -0.08, 0.11)
    # Bệ cửa sổ (sill)
    sill = bmesh.ops.create_cube(bm_fr, size=1.0)
    for v in sill["verts"]:
        v.co.x = 0.03 + v.co.x * 0.24
        v.co.y = v.co.y * (w_win + 0.24)
        v.co.z = (z_bot_out - 0.06) + v.co.z * 0.14
    _finish(ctx, bm_fr, f"SSS_lancet_{w_idx}_frame", trim_mat, wg, uv_scale=0.5, smooth=False,
            location=(cx, cy, zm), rotation=(0.0, 0.0, ang_rad))

    # 2. Mặt kính sẫm hình vòm nhọn lùi sâu bên trong khung
    bm_gl = bmesh.new()
    glass_p = _pointed_lancet_profile(hw_in + 0.02, z_bot_out + 0.12, z_spring - 0.04, z_apex_out - 0.14, n_arc=8)
    _extrude_yz_plate(bm_gl, glass_p, -0.05, 0.02)
    _finish(ctx, bm_gl, f"SSS_lancet_{w_idx}_glass", "window_glass", wg, uv_scale=0.6, smooth=False,
            location=(cx, cy, zm), rotation=(0.0, 0.0, ang_rad))

    # 3. Nan cửa trắng Gothic (song đứng giữa + 2 song phụ + 2 thanh ngang + chữ Y vòm nhọn trên đỉnh)
    bm_tr = bmesh.new()
    body_h = (z_spring - 0.05) - (z_bot_out + 0.14)
    body_mid_z = 0.5 * ((z_spring - 0.05) + (z_bot_out + 0.14))
    bars = [
        # (y_c, z_c, sy, sz, tilt_x)
        (0.0, body_mid_z + 0.12, 0.075, body_h + 0.28, 0.0),
        (-hw_in * 0.48, body_mid_z, 0.055, body_h, 0.0),
        (hw_in * 0.48, body_mid_z, 0.055, body_h, 0.0),
        (0.0, z_bot_out + 0.14 + body_h * 0.50, hw_in * 1.96, 0.065, 0.0),
        (0.0, z_spring - 0.06, hw_in * 1.94, 0.065, 0.0),
        # Hai nhánh vòm chữ Y ở phần chóp lancet
        (-hw_in * 0.26, z_spring + 0.24, 0.060, 0.62, math.radians(-32.0)),
        (hw_in * 0.26, z_spring + 0.24, 0.060, 0.62, math.radians(32.0)),
    ]
    for yc, zc, sy, sz, tilt in bars:
        cb = bmesh.ops.create_cube(bm_tr, size=1.0)
        rot_m = Matrix.Rotation(tilt, 3, "X")
        for v in cb["verts"]:
            p = Vector((v.co.x * 0.09, v.co.y * sy, v.co.z * sz))
            p = rot_m @ p
            v.co = Vector((0.055 + p.x, yc + p.y, zc + p.z))
    _finish(ctx, bm_tr, f"SSS_lancet_{w_idx}_mullion", trim_mat, wg, uv_scale=0.6, smooth=False,
            location=(cx, cy, zm), rotation=(0.0, 0.0, ang_rad))


def build_octagonal_tower(ctx: Ctx, parent) -> bpy.types.Object:
    g = group(ctx, "SSS_tower_grp", parent)
    rot8 = math.radians(22.5)  # để 8 mặt phẳng quay đúng ra 0°, 45°, 90°, ..., −90°

    # Tường trắng 2 tầng (bản cơ khí DROP SSS_tower_walls để lộ lồng 8 trụ đồng + vít xoắn)
    walls = group(ctx, "SSS_tower_walls", g)
    prism(ctx, "SSS_tower_wall_t1", 8, TOWER_R, Z_DAIS_TOP, Z_T1_TOP, "white_stone", walls, r_in=2.75, rot=rot8, bevel=0.02)
    prism(ctx, "SSS_tower_wall_t2", 8, TOWER_R - 0.14, Z_T1_TOP, Z_T2_TOP, "white_stone", walls, r_in=2.62, rot=rot8, bevel=0.02)

    # 8 trụ góc đồng + 3 gờ đồng ngang (giữ lại cả ở bản thật và đồng bộ bản cơ khí)
    trim = group(ctx, "SSS_tower_trim", g)
    for k in range(8):
        ak = rot8 + k * math.pi / 4
        px, py = (TOWER_R + 0.05) * math.cos(ak), (TOWER_R + 0.05) * math.sin(ak)
        col = prism(ctx, f"SSS_tower_pilaster_{k}", 8, 0.24, Z_DAIS_TOP, Z_T2_TOP, "brass_gold", trim, rot=ak, bevel=0.012)
        col.location = (px, py, 0.0)
    for bi, (zb, ro_b) in enumerate(((Z_DAIS_TOP + 0.20, TOWER_R + 0.26), (Z_T1_TOP, TOWER_R + 0.30), (Z_T2_TOP - 0.16, TOWER_R + 0.28))):
        prism(ctx, f"SSS_tower_band_{bi}", 8, ro_b, zb - 0.20, zb + 0.20, "brass_gold", trim, r_in=2.55, rot=rot8, bevel=0.02)

    # Cửa gỗ vòm nhọn Gothic ở mặt −90° (−Y, tầng 1)
    ent = group(ctx, "SSS_entrance", walls)
    apothem_t1 = TOWER_R * math.cos(math.radians(22.5))
    door_ang = math.radians(-90.0)
    bm_df = bmesh.new()
    d_out = _pointed_lancet_profile(1.12, 0.0, 2.35, 3.65, n_arc=8)
    d_in = _pointed_lancet_profile(0.84, 0.0, 2.25, 3.35, n_arc=8)
    _extrude_yz_ring(bm_df, d_out, d_in, -0.10, 0.18)
    _finish(ctx, bm_df, "SSS_door_frame", "brass_gold", ent, uv_scale=0.45, smooth=False,
            location=(0.0, -apothem_t1 - 0.04, Z_DAIS_TOP + 0.02), rotation=(0.0, 0.0, door_ang))
    bm_dl = bmesh.new()
    _extrude_yz_plate(bm_dl, d_in, -0.06, 0.06)
    _finish(ctx, bm_dl, "SSS_door_leaf", "wood_door", ent, uv_scale=0.45, smooth=False,
            location=(0.0, -apothem_t1 - 0.04, Z_DAIS_TOP + 0.02), rotation=(0.0, 0.0, door_ang))

    # 16 cửa sổ lancet vòm nhọn có nan trắng (8 mặt × 2 tầng; riêng mặt −90° tầng 1 đặt ô lancet phía trên vòm cửa)
    lancets = group(ctx, "SSS_lancets_grp", walls)
    apothem_t2 = (TOWER_R - 0.14) * math.cos(math.radians(22.5))
    w_idx = 0
    for tier, (apothem, z_mid, w_win, h_win) in enumerate(((apothem_t1, 4.65, 1.58, 4.25), (apothem_t2, 11.90, 1.54, 4.35))):
        for k in range(8):
            ang_deg = -90.0 + k * 45.0
            a = math.radians(ang_deg)
            zm = 6.25 if (tier == 0 and k == 0) else z_mid
            hw = 2.25 if (tier == 0 and k == 0) else h_win
            ww = 1.32 if (tier == 0 and k == 0) else w_win
            wg = group(ctx, f"SSS_lancet_{w_idx}", lancets)
            nx, ny = math.cos(a), math.sin(a)
            cx, cy = (apothem + 0.02) * nx, (apothem + 0.02) * ny
            _build_gothic_lancet_window(ctx, wg, w_idx, cx, cy, zm, ww, hw, a)
            w_idx += 1

    # Nắp bát giác loe z = 15.65 -> 17.10 + lan can đỉnh tháp (GIỮ ở cả bản thật & bản cơ khí)
    crown = group(ctx, "SSS_tower_crown", g)
    prism(ctx, "SSS_crown_flare", 8, TOWER_R - 0.06, Z_T2_TOP, Z_CROWN_TOP - 0.36, "brass_gold", crown, r_top=4.35, rot=rot8, bevel=0.025)
    prism(ctx, "SSS_crown_deck", 8, 4.44, Z_CROWN_TOP - 0.36, Z_CROWN_TOP, "white_stone", crown, rot=rot8, bevel=0.02)
    prism(ctx, "SSS_crown_parapet", 8, 4.40, Z_CROWN_TOP, Z_CROWN_TOP + 0.58, "stone_trim", crown, r_in=4.05, rot=rot8, bevel=0.015)
    return g


# ---------------- 4. Hỗn thiên nghi 5 vòng Ø9,7m + mũi tên + Pha lê 7 cánh cầu vồng ----------------

def _make_torus_ring(ctx: Ctx, name: str, radius: float, tube_w: float, tube_h: float,
                     mat: str, parent, tilt_xyz=(0.0, 0.0, 0.0)) -> bpy.types.Object:
    """Dựng 1 vòng đai đồng dẹt chữ nhật quanh gốc của parent."""
    bm = bmesh.new()
    n_seg = 64
    r_in, r_out = radius - tube_w * 0.5, radius + tube_w * 0.5
    hz = tube_h * 0.5
    rings = []
    for k in range(n_seg):
        a = 2.0 * math.pi * k / n_seg
        ca, sa = math.cos(a), math.sin(a)
        pts = [
            (r_in * ca, r_in * sa, -hz),
            (r_out * ca, r_out * sa, -hz),
            (r_out * ca, r_out * sa, hz),
            (r_in * ca, r_in * sa, hz),
        ]
        rings.append([bm.verts.new(p) for p in pts])
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new([rings[k][j], rings[kn][j], rings[kn][jn], rings[k][jn]])
    return _finish(ctx, bm, name, mat, parent, uv_scale=0.45, smooth=True,
                   location=(0.0, 0.0, ARM_CENTER_Z), rotation=tilt_xyz)


def build_armillary_and_crystal(ctx: Ctx, parent) -> bpy.types.Object:
    """Hỗn thiên nghi 5 vòng đồng (Ø 9,7 m, tâm z=22 m) + mũi tên trục + pha lê sao 7 cánh cầu vồng (emission <= 0.6)."""
    g = group(ctx, "SSS_armillary_grp", parent)

    # 4 chân giá đồng cong đỡ vành chân trời từ đỉnh tháp (z = 17.10) lên tâm hỗn thiên nghi
    for k in range(4):
        a = math.radians(45.0 + k * 90.0)
        p0 = Vector((3.65 * math.cos(a), 3.65 * math.sin(a), Z_CROWN_TOP))
        p1 = Vector((ARM_OUTER_R * math.cos(a), ARM_OUTER_R * math.sin(a), ARM_CENTER_Z - 0.15))
        mid = (p0 + p1) * 0.5
        d = p1 - p0
        st = box(ctx, f"SSS_arm_strut_{k}", tuple(mid), (0.30, 0.30, d.length), "bronze_ring", g, bevel=0.02)
        st.rotation_euler = d.to_track_quat("Z", "Y").to_euler("XYZ")

    # Vành chân trời ngang cố định (Ø 9,7 m) bản dày rõ nét
    _make_torus_ring(ctx, "SSS_arm_horizon_band", ARM_OUTER_R, 0.72, 0.38, "bronze_ring", g, tilt_xyz=(0.0, 0.0, 0.0))

    # 5 vòng hỗn thiên nghi lồng nhau (SSS_arm_ring_0..4 — bản cơ khí tách thành 5 cụm quay)
    ring_specs = [
        ("SSS_arm_ring_0", 4.42, 0.36, 0.42, (math.radians(90.0), 0.0, math.radians(15.0))),
        ("SSS_arm_ring_1", 4.06, 0.34, 0.38, (math.radians(90.0), 0.0, math.radians(105.0))),
        ("SSS_arm_ring_2", 3.70, 0.32, 0.34, (math.radians(52.0), math.radians(24.0), math.radians(-30.0))),
        ("SSS_arm_ring_3", 3.34, 0.30, 0.32, (math.radians(-48.0), math.radians(28.0), math.radians(40.0))),
        ("SSS_arm_ring_4", 2.98, 0.28, 0.30, (math.radians(26.0), math.radians(-32.0), math.radians(12.0))),
    ]
    for rname, rad, tw, th, tilt in ring_specs:
        _make_torus_ring(ctx, rname, rad, tw, th, "brass_gold", g, tilt_xyz=tilt)

    # Mũi tên thiên cực xuyên chéo qua hỗn thiên nghi (đỉnh vươn tới z ≈ 27.1 m)
    arrow_dir = Vector((0.36, 0.32, 0.876)).normalized()
    p_tail = Vector((0.0, 0.0, ARM_CENTER_Z)) - arrow_dir * 4.9
    p_head = Vector((0.0, 0.0, ARM_CENTER_Z)) + arrow_dir * 5.7
    shaft_mid = (p_tail + p_head) * 0.5
    ar_sh = box(ctx, "SSS_arm_arrow_shaft", tuple(shaft_mid), (0.14, 0.14, (p_head - p_tail).length), "brass_gold", g, bevel=0.01)
    ar_sh.rotation_euler = arrow_dir.to_track_quat("Z", "Y").to_euler("XYZ")
    ar_tip = prism(ctx, "SSS_arm_arrow_tip", 6, 0.30, 0.0, 0.95, "brass_gold", g, r_top=0.01, bevel=0.008)
    ar_tip.location = tuple(p_head - arrow_dir * 0.2)
    ar_tip.rotation_euler = arrow_dir.to_track_quat("Z", "Y").to_euler("XYZ")

    # Viên pha lê sao 7 cánh 3D bản rộng (Ø 4,44 m) sắc cầu vồng ở tâm (0, 0, 22.0) — không chữ, emission <= 0.6 (Luật L4)
    # Quay +41.8° quanh Z để mặt trước (-Y cục bộ) nhìn thẳng trực diện vào camera mặt tiền (+X, -Y, -48.2°)
    bm = bmesh.new()
    r_outer, r_valley, half_depth = 2.22, 1.04, 0.96
    v_front = bm.verts.new((0.0, -half_depth, 0.0))
    v_back = bm.verts.new((0.0, half_depth, 0.0))
    ring_f = []
    ring_b = []
    for i in range(14):
        ang = math.pi / 2 + i * (2.0 * math.pi / 14.0)
        rr = r_outer if (i % 2 == 0) else r_valley
        zf = 0.24 if (i % 2 == 0) else 0.14
        ring_f.append(bm.verts.new((rr * math.cos(ang), -zf, rr * math.sin(ang))))
        ring_b.append(bm.verts.new((rr * math.cos(ang), zf, rr * math.sin(ang))))
    for i in range(14):
        inext = (i + 1) % 14
        bm.faces.new([v_front, ring_f[inext], ring_f[i]])
        bm.faces.new([v_back, ring_b[i], ring_b[inext]])
        bm.faces.new([ring_f[i], ring_f[inext], ring_b[inext], ring_b[i]])

    crys = _finish(
        ctx, bm, "SSS_rainbow_crystal", "rainbow_crystal", g, uv_scale=0.25, smooth=False,
        location=(0.0, 0.0, ARM_CENTER_Z), rotation=(0.0, 0.0, math.radians(41.8))
    )
    # Gán UV phẳng trực diện theo mặt XZ cục bộ (đã xoay đối diện camera) để 7 cánh sao hiển thị trọn phổ cầu vồng
    uv_layer = crys.data.uv_layers.active.data
    for poly in crys.data.polygons:
        for li in poly.loop_indices:
            co = crys.data.vertices[crys.data.loops[li].vertex_index].co
            uv_layer[li].uv = (0.5 + co.x / (2.15 * r_outer), 0.5 + co.z / (2.15 * r_outer))
    return g


# ---------------- 5. 3 cầu nối đảo vệ tinh + cầu cạn bến 4 nhịp sàn phẳng + xích treo + phi thuyền ----------------

def _build_hanging_chain(ctx: Ctx, name: str, p0: Vector, p1: Vector, sag: float, parent) -> bpy.types.Object:
    bm = bmesh.new()
    n_links = 22
    chord = (p1 - p0)
    tang_xy = Vector((chord.x, chord.y, 0.0)).normalized() if math.hypot(chord.x, chord.y) > 1e-4 else Vector((1.0, 0.0, 0.0))
    z_rot = math.atan2(tang_xy.y, tang_xy.x)
    for i in range(n_links):
        fm = (i + 0.5) / n_links
        pm = p0.lerp(p1, fm)
        pm.z -= sag * 4.0 * fm * (1.0 - fm)
        # Dựng từng mắt xích rỗng đan vuông góc xen kẽ, bản dày Ø 0.42 m để nổi rõ từ khoảng cách toàn cảnh
        r_maj_x, r_maj_z, r_tube = 0.24, 0.15, 0.055
        rot_link = Matrix.Rotation(z_rot, 3, "Z") @ Matrix.Rotation((math.pi * 0.5) if (i % 2) else 0.0, 3, "X")
        n_u, n_v = 10, 6
        ring_vs = []
        for iu in range(n_u):
            au = 2.0 * math.pi * iu / n_u
            cu, su = math.cos(au), math.sin(au)
            c_pt = Vector((r_maj_x * cu, 0.0, r_maj_z * su))
            rad_dir = Vector((cu, 0.0, su)).normalized()
            row = []
            for iv in range(n_v):
                av = 2.0 * math.pi * iv / n_v
                off = rad_dir * (r_tube * math.cos(av)) + Vector((0.0, r_tube * math.sin(av), 0.0))
                row.append(bm.verts.new(pm + (rot_link @ (c_pt + off))))
            ring_vs.append(row)
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            for iv in range(n_v):
                ivn = (iv + 1) % n_v
                bm.faces.new([ring_vs[iu][iv], ring_vs[iun][iv], ring_vs[iun][ivn], ring_vs[iu][ivn]])
    return _finish(ctx, bm, name, "iron_chain", parent, uv_scale=1.2, smooth=False)


def _build_viaduct_arch_portal(ctx: Ctx, name: str, x_center: float, y0: float, y1: float,
                               z_deck_bot: float, z_foot: float, mat: str, parent) -> bpy.types.Object:
    """Dựng 1 vòm trụ cao mảnh dưới sàn cầu cạn (y0 -> y1, y0 > y1 dọc -Y) bằng bmesh sạch 100%, không bị lật ngược."""
    bm = bmesh.new()
    ym = 0.5 * (y0 + y1)
    span = abs(y0 - y1)
    col_w = 0.44
    r_arch = max(0.42, span * 0.5 - col_w * 0.5)
    z_crown = z_deck_bot - 0.24
    z_spring = z_crown - r_arch
    hx = 0.22

    # Đảm bảo y_hi > y_lo
    y_hi, y_lo = max(y0, y1), min(y0, y1)
    # Biên dạng mặt bên (y, z) của nửa nhịp vòm + 2 chân cột cao mảnh từ z_foot lên z_deck_bot
    prof: list[tuple[float, float]] = [
        (y_lo, z_foot),
        (y_lo + col_w * 0.5, z_foot),
        (y_lo + col_w * 0.5, z_spring),
    ]
    n_arc = 10
    for k in range(1, n_arc):
        ang = math.pi * (1.0 - k / n_arc)  # từ pi (y_lo) sang 0 (y_hi)
        prof.append((ym + r_arch * math.cos(ang), z_spring + r_arch * math.sin(ang)))
    prof.extend([
        (y_hi - col_w * 0.5, z_spring),
        (y_hi - col_w * 0.5, z_foot),
        (y_hi, z_foot),
        (y_hi, z_deck_bot),
        (y_lo, z_deck_bot),
    ])

    vf = [bm.verts.new((x_center + hx, py, pz)) for py, pz in prof]
    vb = [bm.verts.new((x_center - hx, py, pz)) for py, pz in prof]
    bm.faces.new(vf)
    bm.faces.new(list(reversed(vb)))
    n = len(prof)
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new([vf[kn], vf[k], vb[k], vb[kn]])
    return _finish(ctx, bm, name, mat, parent, uv_scale=0.42, smooth=False)


def build_bridges_dock_and_airship(ctx: Ctx, parent_bridges, parent_airship) -> None:
    # 3 cầu đá có bậc & lan can nối đảo chính ra 3 đảo vệ tinh + 6 xích treo (2 xích dưới mỗi cầu)
    chain_idx = 0
    for idx, (_tag, ang_deg, rad, z_top, diam, _dep) in enumerate(SAT_ISLANDS):
        bg = group(ctx, f"SSS_bridge_{idx}", parent_bridges)
        a = math.radians(ang_deg)
        nx, ny = math.cos(a), math.sin(a)
        tx, ty = -ny, nx
        r_start = 9.35
        r_end = rad - diam * 0.44
        p_s = (r_start * nx, r_start * ny)
        p_e = (r_end * nx, r_end * ny)
        z_s = Z_DECK + 0.14
        z_e = z_top + 0.05
        z_mid = 0.5 * (z_s + z_e)
        kit.add_stone_arch_bridge_or_gate(
            ctx.scene, f"SSS_bridge_{idx}_arch", p_s, p_e,
            z_foot=min(z_s, z_e) - 1.85, z_crown_inner=z_mid - 0.15,
            arch_thickness=0.48, deck_width=2.45,
            mat_stone=ctx.mats["white_stone"], mat_trim=ctx.mats["stone_trim"],
            parent=bg, n_voussoirs=9, with_parapet=False,
        )
        # Bậc thang trên mặt cầu + 2 dải lan can đá có trụ đầu cầu (SSS_bridge_{idx}_parapet — bản cơ khí DROP thay giàn đồng)
        n_st = 14
        for k in range(n_st):
            f = (k + 0.5) / n_st
            rr = r_start + (r_end - r_start) * f
            zz = z_s + (z_e - z_s) * f
            box(ctx, f"SSS_bridge_{idx}_step_{k}", (rr * nx, rr * ny, zz + 0.12), (0.50, 2.25, 0.20),
                "white_stone", bg, rot=(0, 0, a), bevel=0.01)

        par_grp = group(ctx, f"SSS_bridge_{idx}_parapet", bg)
        span = r_end - r_start
        slope = -math.atan2(z_e - z_s, span)
        rm = 0.5 * (r_start + r_end)
        for sgn, side in ((-1, "L"), (1, "R")):
            px = rm * nx + sgn * 1.14 * tx
            py = rm * ny + sgn * 1.14 * ty
            box(ctx, f"SSS_bridge_{idx}_rail_{side}", (px, py, z_mid + 0.54), (span, 0.24, 0.64),
                "stone_trim", par_grp, rot=(0.0, slope, a), bevel=0.015)
            for end_i, (re, ze) in enumerate(((r_start, z_s), (r_end, z_e))):
                box(ctx, f"SSS_bridge_{idx}_post_{side}_{end_i}",
                    (re * nx + sgn * 1.14 * tx, re * ny + sgn * 1.14 * ty, ze + 0.58),
                    (0.42, 0.42, 0.95), "white_stone", par_grp, rot=(0.0, 0.0, a), bevel=0.015)

        # 2 xích sắt lớn treo rủ rõ nét dưới gầm cầu nối vào sườn đá hai đảo
        for sgn in (-1, 1):
            c_p0 = Vector(((r_start - 0.5) * nx + sgn * 1.05 * tx, (r_start - 0.5) * ny + sgn * 1.05 * ty, z_s - 1.15))
            c_p1 = Vector(((r_end + 0.4) * nx + sgn * 1.05 * tx, (r_end + 0.4) * ny + sgn * 1.05 * ty, z_e - 1.15))
            _build_hanging_chain(ctx, f"SSS_chain_{chain_idx}", c_p0, c_p1, sag=2.15, parent=bg)
            chain_idx += 1

    # Cầu thang trước-trái (−90° / −Y) nối liền mạch xuống Cầu cạn bến sàn phẳng 4 nhịp trụ vòm cao mảnh
    dock_grp = group(ctx, "SSS_dock_viaduct", parent_bridges)
    y_st_top, y_st_bot = -9.15, -13.10
    z_st_top, z_deck = 0.16, -2.02
    n_dock_steps = 14
    for k in range(n_dock_steps):
        f = (k + 0.5) / n_dock_steps
        yy = y_st_top + (y_st_bot - y_st_top) * f
        zz = z_st_top + (z_deck - z_st_top) * f
        box(ctx, f"SSS_dock_step_{k}", (0.0, yy, zz), (2.85, 0.34, 0.22), "white_stone", dock_grp, bevel=0.01)
    # Tường lan can dốc hai bên cầu thang trước-trái
    st_len = math.hypot(y_st_bot - y_st_top, z_deck - z_st_top)
    st_slope = math.atan2(z_st_top - z_deck, abs(y_st_bot - y_st_top))
    for sgn, side in ((-1, "L"), (1, "R")):
        box(ctx, f"SSS_dock_stair_rail_{side}", (sgn * 1.54, 0.5 * (y_st_top + y_st_bot), 0.5 * (z_st_top + z_deck) + 0.42),
            (0.28, st_len, 0.68), "stone_trim", dock_grp, rot=(-st_slope, 0.0, 0.0), bevel=0.015)

    # Sàn phẳng cầu cạn bến nối liền chân cầu thang từ y = -13.0 tới y = -21.8 (cao độ z = -2.02 m) + sàn mũi neo rộng
    z_deck_bot = z_deck - 0.30
    box(ctx, "SSS_viaduct_deck_slab", (0.0, -17.40, z_deck - 0.15), (3.18, 8.80, 0.30), "white_stone", dock_grp, bevel=0.018)
    box(ctx, "SSS_viaduct_dock_head", (-0.35, -20.85, z_deck - 0.14), (3.85, 2.35, 0.32), "white_stone", dock_grp, bevel=0.018)
    # Gờ lan can thấp + 4 trụ bích neo tàu trên mặt sàn cầu cạn
    for sgn, side in ((-1, "L"), (1, "R")):
        box(ctx, f"SSS_viaduct_curb_{side}", (sgn * 1.46, -16.35, z_deck + 0.22), (0.24, 6.60, 0.46), "stone_trim", dock_grp, bevel=0.012)
    for b_i, (bx_p, by_p) in enumerate(((-2.05, -20.0), (-2.05, -21.6), (1.35, -20.0), (1.35, -21.6))):
        box(ctx, f"SSS_viaduct_bollard_{b_i}", (bx_p, by_p, z_deck + 0.34), (0.36, 0.36, 0.68), "brass_gold", dock_grp, bevel=0.012)

    # 4 nhịp trụ vòm cao mảnh đỡ dưới sàn phẳng từ y = -13.0 tới y = -21.8 (chân trụ cắm sâu vào mây ở z = -7.6 .. -8.9 m)
    span_len = 2.20
    for span_i in range(4):
        sp_grp = group(ctx, f"SSS_viaduct_span_{span_i}", dock_grp)
        y0 = -13.00 - span_i * span_len
        y1 = y0 - span_len
        z_foot = -7.55 - span_i * 0.42
        for sgn, side in ((-1, "L"), (1, "R")):
            _build_viaduct_arch_portal(
                ctx, f"SSS_viaduct_arch_{span_i}_{side}", sgn * 1.32, y0, y1,
                z_deck_bot=z_deck_bot, z_foot=z_foot, mat="white_stone", parent=sp_grp
            )
        # Dầm ngang liên kết 2 chân trụ trái-phải ở đáy vòm
        box(ctx, f"SSS_viaduct_tie_{span_i}", (0.0, y1 + 0.22, z_deck_bot - 1.15), (2.45, 0.36, 0.32), "stone_trim", sp_grp, bevel=0.01)

    # 2 xích sắt treo dưới gầm cầu cạn neo ngược vào vách đá đảo chính (đặt tên SSS_viaduct_chain_* để giữ SSS_chain_* == 6)
    for vc_i, sgn in enumerate((-1, 1)):
        _build_hanging_chain(
            ctx, f"SSS_viaduct_chain_{vc_i}",
            Vector((sgn * 1.32, -19.4, z_deck_bot - 1.35)),
            Vector((sgn * 1.75, -9.6, -5.60)),
            sag=1.55,
            parent=dock_grp,
        )

    # Phi thuyền buồm cánh đậu sát mạn trái cầu cạn bến (trống 100% không người theo Luật L4, mặt trước −Y hướng ra ngoài)
    ship_glb = find_sculpt_path(ctx, ("a5_winged_airship.glb", "winged_airship.glb"), keywords=("airship", "ship"))
    if ship_glb is not None:
        ship = import_sculpt(ctx, ship_glb, "SSS_airship", decimate=0.50, width=9.6)
    else:
        ship = _build_procedural_airship_mesh(ctx, "SSS_airship")
    sx, sy, sz = -5.0, -18.8, -2.45
    ship.rotation_mode = "XYZ"
    ship.location = (sx, sy, sz)
    ship.rotation_euler = (0.0, 0.0, math.atan2(sy, sx) + math.pi / 2)
    ship.parent = parent_airship
