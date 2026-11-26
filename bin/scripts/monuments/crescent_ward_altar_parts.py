"""
Bộ hàm dựng Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới (A4 `crescent-ward-altar`) —
dùng chung cho BẢN THẬT (`monuments/assemble_crescent_ward_altar.py`)
và BẢN CƠ KHÍ (`clockwork/crescent_ward_altar_mechanism_parts.py`).

Nguồn: `docs/p_all/wave1_design.md` (mục A4, đo trên concept 0,042 m/px). Đơn vị mét, Blender Z-up, tâm hồ xoáy tại gốc.
Hệ trục khớp 1:1 với camera xem trước `direction = (6.8, -7.6, 4.4)`:
  - Mặt cắt nước mở về phía trước (−45°, tức +X,−Y).
  - Cầu thang xuống bến thuyền + thuyền mui ở −Y (−90°, trước-trái).
  - Cầu thang + cầu vòm nối sang vách phải ở +X (0°, trước-phải).
  - Cầu thang treo bám vách + hang vòm ở −X (180°, sau-trái).
  - Bia đá trăng lưỡi liềm ở +Y (+90°, sau-phải), quay mặt trước về −Y.
  - 2 trụ thẳng khắc rune ở −45° (trước) và +135° (sau).
  - 2 sừng đá cong khắc rune ở −135° (trái) và +45° (phải), uốn vào tâm hồ xoáy.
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

SLUG = "crescent-ward-altar"
PROJ_DIR = Path(r"E:\Akunarch\projects\crescent-ward-altar")
REAL_PARTS_DIR = PROJ_DIR / "parts"
CW_PARTS_DIR = PROJ_DIR / "clockwork" / "parts"

# ---------------- mốc kích thước (m) ----------------
DISC_R = 22.0          # Đĩa đáy tròn Ø 44 m
Z_DISC_BOT = -2.0      # Đáy đĩa dày 2 m
Z_WATER = 0.0          # Mặt nước hồ
RING1_RO, RING1_RI, Z_RING1 = 15.0, 12.4, 1.35   # Vòng 1 ngoài Ø 30 m (đứt 4 cung)
RING2_RO, RING2_RI, Z_RING2 = 12.0, 9.2, 2.05    # Vòng 2 Ø 24 m
RING3_RO, RING3_RI, Z_RING3 = 9.0, 5.0, 2.75     # Vòng 3 Ø 18 m
OCT_RO, OCT_RI, Z_OCT = 4.5, 3.4, 3.55           # Vòng 4 / Hồ xoáy bát giác Ø 8–9 m


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    parts_dirs: tuple[Path, ...] = (REAL_PARTS_DIR, CW_PARTS_DIR)


# ---------------- vật liệu (emission <= 0.5 theo Luật L2) ----------------

def _build_clear_turquoise_water_mat(
    name: str = "CWA_clear_water",
    deep_rgb: tuple[float, float, float] = (0.06, 0.46, 0.48),
    shallow_rgb: tuple[float, float, float] = (0.24, 0.82, 0.76),
    alpha: float = 0.28,
    emit_strength: float = 0.14,
):
    """Mặt nước/kính ngọc trong suốt thật sự cho cả Cycles & glTF: 1 Principled BSDF nối thẳng ra Material Output."""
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
        bsdf.inputs["Transmission Weight"].default_value = 0.85
    bsdf.inputs["Alpha"].default_value = alpha
    bsdf.inputs["Emission Strength"].default_value = min(0.50, emit_strength)

    w, h = 128, 128
    img = bpy.data.images.new(f"{name}_tex", width=w, height=h, alpha=False)
    px = [0.0] * (w * h * 4)
    for iy in range(h):
        fy = iy / h
        for ix in range(w):
            fx = ix / w
            rip = 0.5 + 0.5 * math.sin(fx * 12.0 * math.pi + math.sin(fy * 8.0 * math.pi) * 1.6) * math.cos(fy * 10.0 * math.pi)
            t = max(0.0, min(1.0, rip ** 1.35))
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
    return {
        "basalt": ph("CWA_basalt", "rock_face_03", base_override_linear=(0.24, 0.25, 0.23), contrast=1.38, ao_strength=0.55),
        "moss_rock": ph("CWA_moss_rock", "mossy_rock", base_override_linear=(0.28, 0.38, 0.24), contrast=1.35, ao_strength=0.50),
        "moss_wall": ph("CWA_moss_wall", "mossy_stone_wall", base_override_linear=(0.48, 0.45, 0.34), contrast=1.22, ao_strength=0.48),
        "stone_trim": ph("CWA_stone_trim", "large_sandstone_blocks_01", base_override_linear=(0.64, 0.59, 0.45), contrast=1.15),
        "cobble": ph("CWA_cobble", "mossy_cobblestone", base_override_linear=(0.46, 0.44, 0.33), contrast=1.22),
        "sand": ph("CWA_sand", "aerial_sand", base_override_linear=(0.68, 0.61, 0.44), contrast=1.12),
        "water": _build_clear_turquoise_water_mat(
            "CWA_water",
            deep_rgb=(0.07, 0.52, 0.50),
            shallow_rgb=(0.24, 0.84, 0.76),
            alpha=0.28,
            emit_strength=0.14,
        ),
        "vortex_water": kit.build_rippled_water_material(
            "CWA_vortex_water",
            deep_rgb=(0.12, 0.62, 0.68),
            shallow_rgb=(0.42, 0.94, 0.94),
            caustic_rgb=(0.82, 1.00, 0.99),
            roughness=0.10,
            emit_strength=0.48,
        ),
        "foam": kit.build_rippled_water_material(
            "CWA_waterfall",
            deep_rgb=(0.38, 0.78, 0.76),
            shallow_rgb=(0.76, 0.96, 0.94),
            caustic_rgb=(0.92, 1.00, 0.99),
            roughness=0.20,
            emit_strength=0.38,
        ),
        "rune_stone": kit.build_masked_rune_stone_material(
            "CWA_rune_stone",
            "mossy_stone_wall",
            stone_linear_rgb=(0.36, 0.34, 0.26),
            rune_core_rgb=(0.12, 0.96, 0.72),
            rune_edge_rgb=(0.52, 1.0, 0.88),
            emit_strength=0.46,
            metallic=0.06,
        ),
        "rune_glow": kit.build_emissive_vein_material(
            "CWA_rune_glow",
            core_rgb=(0.12, 0.96, 0.72),
            edge_rgb=(0.52, 1.0, 0.88),
            dark_rib_rgb=(0.18, 0.22, 0.18),
            strength=0.46,
            roughness=0.24,
            metallic=0.12,
        ),
        "jade_bronze": ph("CWA_jade_bronze", "green_metal_rust", base_override_linear=(0.22, 0.36, 0.28),
                          metallic=0.62, rough_scale=0.52, contrast=1.32),
        "wood_dark": ph("CWA_wood_dark", "brown_planks_03", base_override_linear=(0.24, 0.15, 0.09), contrast=1.25),
        "wood_canopy": ph("CWA_wood_canopy", "fine_grained_wood", base_override_linear=(0.48, 0.35, 0.20), contrast=1.18),
        "bark": ph("CWA_bark", "bark_brown_02", base_override_linear=(0.18, 0.12, 0.08), contrast=1.35),
        "pine": ph("CWA_pine", "aerial_grass_rock", base_override_linear=(0.08, 0.22, 0.11), contrast=1.45, ao_strength=0.52),
    }


# ---------------- tiện ích hình học ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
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


def arc_ring_sector(ctx: Ctx, name: str, r_out: float, r_in: float, z0: float, z1: float,
                    ang0_deg: float, ang1_deg: float, mat: str, parent, n_seg: int = 24,
                    colonnade_bays: int = 0, uv: float = 0.35) -> bpy.types.Object:
    """Dựng cung vành khuyên từ ang0_deg tới ang1_deg; nếu colonnade_bays > 0 thì tạo gờ hành lang cột âm mặt ngoài."""
    bm = bmesh.new()
    a0, a1 = math.radians(ang0_deg), math.radians(ang1_deg)
    angs = [a0 + (a1 - a0) * k / n_seg for k in range(n_seg + 1)]
    ob_v, ot_v, ib_v, it_v = [], [], [], []
    for k, a in enumerate(angs):
        ro = r_out
        if colonnade_bays > 0 and 0 < k < n_seg:
            bay_phase = math.sin((k / n_seg) * colonnade_bays * math.pi)
            if abs(bay_phase) > 0.35:
                ro = r_out - 0.18
        ob_v.append(bm.verts.new((ro * math.cos(a), ro * math.sin(a), z0)))
        ot_v.append(bm.verts.new((r_out * math.cos(a), r_out * math.sin(a), z1)))
        ib_v.append(bm.verts.new((r_in * math.cos(a), r_in * math.sin(a), z0)))
        it_v.append(bm.verts.new((r_in * math.cos(a), r_in * math.sin(a), z1)))
    for k in range(n_seg):
        bm.faces.new([ob_v[k], ob_v[k + 1], ot_v[k + 1], ot_v[k]])
        bm.faces.new([it_v[k], it_v[k + 1], ib_v[k + 1], ib_v[k]])
        bm.faces.new([ot_v[k], ot_v[k + 1], it_v[k + 1], it_v[k]])
        bm.faces.new([ib_v[k], ib_v[k + 1], ob_v[k + 1], ob_v[k]])
    bm.faces.new([ib_v[0], ob_v[0], ot_v[0], it_v[0]])
    bm.faces.new([ob_v[-1], ib_v[-1], it_v[-1], ot_v[-1]])
    return _finish(ctx, bm, name, mat, parent, uv_scale=uv, smooth=False)


# ---------------- nạp mesh TRELLIS.2 hoặc fallback hình học sạch ----------------

def find_sculpt_path(ctx: Ctx, candidates: tuple[str, ...], keywords: tuple[str, ...] = ()) -> Path | None:
    """Tìm mesh TRELLIS.2 (.glb) trong projects/<slug>/parts/ và projects/<slug>/clockwork/parts/."""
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


_find_sculpt_file = find_sculpt_path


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
                  width: float | None = None, depth: float | None = None, min_island: float = 0.08,
                  override_mat: str | None = None) -> bpy.types.Object:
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
    mz_max = max(c.z for c in co)
    kz = height / max(1e-4, mz_max - mn.z) if height else (width / max(1e-4, mx.x - mn.x) if width else 1.0)
    kx = width / max(1e-4, mx.x - mn.x) if width else kz
    ky = depth / max(1e-4, mx.y - mn.y) if depth else kx
    ob.data.transform(
        Matrix.Diagonal((kx, ky, kz, 1.0))
        @ Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))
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
        kit.apply_box_uv_and_mat(ob, ctx.mats[override_mat], uv_scale=0.45)
    else:
        for slot in ob.data.materials:
            if slot and slot.use_nodes:
                for nd in slot.node_tree.nodes:
                    if nd.type == "BSDF_PRINCIPLED":
                        if float(nd.inputs["Emission Strength"].default_value) > 0.5:
                            nd.inputs["Emission Strength"].default_value = 0.45
    return ob


# ---------------- 1. Đĩa đáy + mặt cắt nước + 6 đá ngầm ----------------

def build_seabed_and_water(ctx: Ctx, parent) -> bpy.types.Object:
    """Đĩa đáy tròn Ø 44 m, dày 2 m + dải cát vàng tiền cảnh + mặt cắt nước ngọc trong + 6 khối đá ngầm dưới đáy."""
    g = group(ctx, "CWA_seabed_grp", parent)
    # Đĩa đáy cát sáng & gờ bãi cát nông tiền cảnh (CWA_seabed)
    prism(ctx, "CWA_seabed", 64, DISC_R, Z_DISC_BOT, -0.42, "sand", g, bevel=0.04, uv=0.16)
    arc_ring_sector(ctx, "CWA_sand_shoal_front", DISC_R - 0.12, 14.6, -1.25, -0.10,
                    -114.0, -14.0, "sand", g, n_seg=28, uv=0.22)
    prism(ctx, "CWA_seabed_rim", 64, DISC_R + 0.15, Z_DISC_BOT - 0.15, -1.18, "basalt", g, r_in=DISC_R - 0.95, bevel=0.03, uv=0.22)

    # Mặt nước ngọc bích trong suốt thật sự (Principled BSDF nối thẳng Output, alpha=0.28, transmission=0.85)
    prism(ctx, "CWA_water_surface", 64, DISC_R - 0.06, -0.06, Z_WATER + 0.02, "water", g, r_in=OCT_RI, bevel=0.008, uv=0.12)
    arc_ring_sector(ctx, "CWA_water_cutaway", DISC_R + 0.02, DISC_R - 0.32, -1.18, Z_WATER + 0.02,
                    -132.0, -34.0, "water", g, n_seg=28, uv=0.25)

    # 6 khối đá ngầm rêu lớn nổi rõ dưới làn nước ngọc trong suốt ở tiền cảnh (−122° .. −38°)
    reef_specs = [
        (-12.2, -14.0, -0.62, (3.8, 2.8, 1.15), 0.3),
        (-6.4, -17.2, -0.58, (4.4, 3.2, 1.25), 1.1),
        (0.6, -18.0, -0.56, (4.2, 3.0, 1.22), 2.0),
        (7.2, -16.2, -0.58, (4.6, 3.4, 1.26), 2.8),
        (12.2, -12.4, -0.60, (3.6, 2.8, 1.18), 3.7),
        (-2.4, -13.6, -0.64, (3.4, 2.6, 1.08), 4.5),
    ]
    for i, (rx, ry, rz, sz, seed) in enumerate(reef_specs):
        rk = mb.add_craggy_megalith(
            ctx.scene, f"CWA_reef_rock_{i}", (0, 0, 0), sz, ctx.mats["moss_rock"], g,
            taper_top=0.70, crag_amp=0.14, seed=seed
        )
        rk.rotation_mode = "XYZ"
        rk.location = (rx, ry, rz)
        rk.rotation_euler = (0.0, 0.0, seed)
    return g


# ---------------- 2. Vách lưỡi liềm thấp ôm tròn chu vi (−134° .. −36° mở trống mặt tiền) + hang vòm + cầu thang + 4 thác ----------------

def _build_crescent_cliff_arm(ctx: Ctx, name: str, ang_start_deg: float, ang_end_deg: float,
                              r_mid: float, half_w_max: float, z_peak: float,
                              tip_overhang_r: float, tip_z: float, parent, seed: float) -> bpy.types.Object:
    """Dựng cánh vách đá lưỡi liềm uốn mượt liên tục dọc mép ngoài, thấp hơn Bia Nguyệt Thần trung tâm, vuốt nhọn thành sừng trăng."""
    bm = bmesh.new()
    n_u, n_v = 52, 14
    a0, a1 = math.radians(ang_start_deg), math.radians(ang_end_deg)
    rings = []
    for iu in range(n_u + 1):
        u = iu / n_u  # 0 = chân đầu vách bên vịnh trước, 1 = mũi sừng trăng lưỡi liềm
        ang = a0 + (a1 - a0) * u
        env = math.sin(u * math.pi) ** 0.58
        hw = max(0.05, half_w_max * env * (1.0 - 0.52 * (u ** 1.8)))
        rc = r_mid - (r_mid - tip_overhang_r) * (u ** 2.1)
        # Chân vách bám đáy đĩa từ u=0..0.64 rồi vót bổng lên tạo sừng trăng thanh thoát ở cuối cung
        z_bot = Z_DISC_BOT if u < 0.64 else Z_DISC_BOT + (tip_z - 0.35 - Z_DISC_BOT) * (((u - 0.64) / 0.36) ** 1.35)
        peak_curve = math.sin(min(1.0, u * 1.12) * math.pi * 0.86) ** 0.65
        z_top = 2.1 + (z_peak - 2.1) * peak_curve
        if u > 0.64:
            t_tip = (u - 0.64) / 0.36
            z_top = z_top * (1.0 - t_tip) + (tip_z + 0.25 * (1.0 - t_tip)) * t_tip
        z_top = max(z_bot + 0.18, z_top)

        ring = []
        for iv in range(n_v):
            phi = 2.0 * math.pi * iv / n_v
            z_f = 0.5 + 0.5 * math.sin(phi)
            strata = 0.16 * math.sin(z_f * 4.0 * math.pi + iu * 0.45) * env * (1.0 - u ** 2)
            zz = z_bot + (z_top - z_bot) * z_f
            taper_r = 1.0 - 0.30 * z_f
            rr_off = hw * math.cos(phi) * taper_r + strata
            x0 = (rc + rr_off) * math.cos(ang)
            y0 = (rc + rr_off) * math.sin(ang)
            crag = mb.fbm3(x0 * 0.28, y0 * 0.28, zz * 0.32, seed=seed) * 0.72 * env * (1.0 - 0.78 * (u ** 2.2))
            rr = rc + rr_off + crag
            ring.append(bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), zz + 0.16 * crag * (z_f > 0.65))))
        rings.append(ring)

    for iu in range(n_u):
        for iv in range(n_v):
            ivn = (iv + 1) % n_v
            bm.faces.new([rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][ivn], rings[iu][ivn]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    obj = _finish(ctx, bm, name, "basalt", parent, uv_scale=0.18, smooth=False)
    obj.data.materials.append(ctx.mats["moss_rock"])
    for p in obj.data.polygons:
        p.material_index = 1 if p.normal.z > 0.52 and p.center.z > 1.8 else 0
    return obj


def build_crescent_cliff(ctx: Ctx, parent) -> bpy.types.Object:
    """Vách lưỡi liềm thấp vừa phải (z_peak ≈ 9.6 m, nhường đỉnh cao nhất ~17.3 m cho Bia Nguyệt Thần), ôm tròn liên tục:
    - Cánh lớn trái-hậu (−134° -> −308° tức +52°): cao cực đại 9.6 m ở 170°, vươn mũi sừng trăng mảnh qua sau bia đá ở z ≈ 6.4 m.
    - Cánh phải (−36° -> +42°): liền mạch dọc vành phải, cao vừa 7.2 m rồi vuốt nhọn mượt ở +42° (không đứt thành trụ rời).
    """
    g = group(ctx, "CWA_cliff_grp", parent)
    # Cánh cát tiền cảnh khớp đúng khoảng mở vịnh −132° .. −34°
    shoal = bpy.data.objects.get("CWA_sand_shoal_front")
    if shoal is not None:
        bpy.data.objects.remove(shoal, do_unlink=True)
    seabed_grp = bpy.data.objects.get("CWA_seabed_grp") or g
    arc_ring_sector(ctx, "CWA_sand_shoal_front", DISC_R - 0.12, 15.2, -1.25, -0.10,
                    -132.0, -34.0, "sand", seabed_grp, n_seg=28, uv=0.22)

    _build_crescent_cliff_arm(
        ctx, "CWA_crescent_cliff_main", -134.0, -308.0,
        r_mid=20.0, half_w_max=2.65, z_peak=9.6, tip_overhang_r=18.2, tip_z=6.4, parent=g, seed=1.7
    )
    _build_crescent_cliff_arm(
        ctx, "CWA_crescent_cliff_right", -36.0, 42.0,
        r_mid=20.1, half_w_max=2.15, z_peak=7.2, tip_overhang_r=19.2, tip_z=4.6, parent=g, seed=5.3
    )

    # Các bậc tảng đá thấp bè ngang ôm liền sườn vách (cao <= 8.8 m, tuyệt đối không dựng thành cột chọc trời)
    crag_grp = group(ctx, "CWA_cliff_rock_blocks", g)
    left_crags = [
        (-132.0, 20.2, 1.5, (4.2, 3.2, 3.4), 1.1),
        (-145.0, 19.8, 2.4, (4.8, 3.5, 5.2), 1.8),
        (-160.0, 19.6, 3.2, (5.2, 3.6, 6.6), 2.5),
        (-176.0, 19.6, 3.6, (5.4, 3.6, 7.4), 3.2),
        (168.0, 19.6, 3.8, (5.4, 3.6, 7.8), 3.9),
        (152.0, 19.5, 3.5, (5.0, 3.4, 7.2), 4.6),
        (136.0, 19.4, 3.4, (4.6, 3.2, 6.4), 5.3),
        (118.0, 19.2, 4.2, (4.2, 2.8, 5.0), 6.0),
    ]
    right_crags = [
        (-32.0, 20.3, 1.4, (4.2, 3.0, 3.2), 9.1),
        (-18.0, 20.2, 2.1, (4.8, 3.2, 4.6), 9.8),
        (-4.0, 20.1, 2.6, (5.0, 3.2, 5.6), 10.5),
        (10.0, 20.1, 2.8, (4.8, 3.1, 5.8), 11.2),
        (24.0, 19.9, 2.6, (4.4, 2.8, 4.8), 11.9),
    ]
    for ci, (c_deg, c_rad, cz, c_sz, c_seed) in enumerate(left_crags + right_crags):
        ca = math.radians(c_deg)
        mat_k = "moss_rock" if ci % 2 == 0 else "basalt"
        cr = mb.add_craggy_megalith(
            ctx.scene, f"CWA_cliff_crag_{ci}", (0, 0, 0), c_sz, ctx.mats[mat_k], crag_grp,
            taper_top=0.82, crag_amp=0.14, seed=c_seed
        )
        cr.rotation_mode = "XYZ"
        cr.location = (c_rad * math.cos(ca), c_rad * math.sin(ca), cz)
        cr.rotation_euler = (0.04 * math.sin(c_seed), -0.06, ca + math.pi * 0.5)

    # Hang vòm trong vách trái-sau (góc 172°, cao độ sàn hang z = 4.6 m vừa khít vách cao 9.6 m)
    cave_ang = math.radians(172.0)
    cx, cy = 17.6 * math.cos(cave_ang), 17.6 * math.sin(cave_ang)
    tx, ty = -math.sin(cave_ang), math.cos(cave_ang)
    kit.add_stone_arch_bridge_or_gate(
        ctx.scene, "CWA_cave_arch",
        (cx - tx * 1.75, cy - ty * 1.75),
        (cx + tx * 1.75, cy + ty * 1.75),
        z_foot=4.5, z_crown_inner=7.1, arch_thickness=0.55, deck_width=1.6,
        mat_stone=ctx.mats["moss_wall"], mat_trim=ctx.mats["stone_trim"],
        parent=g, n_voussoirs=9, with_parapet=False
    )
    box(ctx, "CWA_cave_hollow", (cx * 1.04, cy * 1.04, 5.8), (1.4, 2.9, 2.6), "basalt", g, rot=(0, 0, cave_ang))

    # Cầu thang treo bám vách dẫn từ Vòng 2 (r=11.6, z=2.05) lên cửa hang vòm (r=17.3, z=4.55)
    stair_grp = group(ctx, "CWA_cliff_stair", g)
    n_steps = 16
    p0 = Vector((11.6 * math.cos(cave_ang), 11.6 * math.sin(cave_ang), Z_RING2))
    p1 = Vector((17.3 * math.cos(cave_ang), 17.3 * math.sin(cave_ang), 4.55))
    for i in range(n_steps):
        f = (i + 0.5) / n_steps
        p = p0.lerp(p1, f) + Vector((0, 0, 0.28 * math.sin(f * math.pi)))
        box(ctx, f"CWA_cliff_step_{i}", tuple(p), (0.40, 2.05, 0.22), "stone_trim", stair_grp, rot=(0, 0, cave_ang))
    kit.add_stone_arch_bridge_or_gate(
        ctx.scene, "CWA_cliff_stair_arch",
        (p0.x, p0.y), (p1.x, p1.y),
        z_foot=0.15, z_crown_inner=2.95, arch_thickness=0.50, deck_width=2.2,
        mat_stone=ctx.mats["moss_wall"], mat_trim=ctx.mats["stone_trim"],
        parent=stair_grp, n_voussoirs=9, with_parapet=True
    )

    # 4 thác nước trên vách trái (góc −166°, −152°, −139°, +156°)
    wf_angles = (-166.0, -152.0, -139.0, 156.0)
    wf_heights = (6.6, 7.2, 5.2, 6.4)
    for wi, (wa_deg, wh) in enumerate(zip(wf_angles, wf_heights)):
        wa = math.radians(wa_deg)
        bm_w = bmesh.new()
        n_wz = 12
        rows = []
        for iz in range(n_wz + 1):
            fz = iz / n_wz
            zz = wh * (1.0 - fz)
            r_w = 17.6 - 1.45 * (fz ** 0.65)
            w_half = 0.45 + 0.35 * fz
            tx_w, ty_w = -math.sin(wa), math.cos(wa)
            cx_w, cy_w = r_w * math.cos(wa), r_w * math.sin(wa)
            row = []
            for side in (-1.0, -0.33, 0.33, 1.0):
                arch_bulge = 0.14 * (1.0 - side * side) * math.sin(fz * math.pi)
                px = cx_w + tx_w * (side * w_half) - math.cos(wa) * arch_bulge
                py = cy_w + ty_w * (side * w_half) - math.sin(wa) * arch_bulge
                row.append(bm_w.verts.new((px, py, zz)))
            rows.append(row)
        for iz in range(n_wz):
            for k in range(3):
                bm_w.faces.new([rows[iz][k], rows[iz][k + 1], rows[iz + 1][k + 1], rows[iz + 1][k]])
        _finish(ctx, bm_w, f"CWA_waterfall_{wi}", "foam", g, uv_scale=0.45, smooth=True)
        r_sp = 16.1
        prism(ctx, f"CWA_waterfall_splash_{wi}", 16, 1.15, Z_WATER - 0.02, Z_WATER + 0.08, "foam", g, bevel=0.01)
        bpy.data.objects[f"CWA_waterfall_splash_{wi}"].location = (r_sp * math.cos(wa), r_sp * math.sin(wa), 0.0)
    return g


# ---------------- 3. Đài 4 vòng kết giới + cầu thang chéo + cầu cong + thuyền mui ----------------

def build_ward_rings(ctx: Ctx, parent) -> bpy.types.Object:
    """4 vòng kết giới đồng tâm: Vòng 1 Ø30m đứt 4 cung có hành lang cột âm, Vòng 2 Ø24m, Vòng 3 Ø18m + dải rune."""
    g = group(ctx, "CWA_rings_grp", parent)

    # Vòng 1 (ngoài cùng Ø 30 m, đứt 4 cung như concept, mặt ngoài có ô hành lang cột âm)
    r1_grp = group(ctx, "CWA_ward_ring_1", g)
    arcs_r1 = [
        (-172.0, -96.0, 10),   # cung trái-trước
        (-84.0, -8.0, 10),     # cung trước
        (8.0, 56.0, 7),        # cung phải
        (112.0, 164.0, 7),     # cung sau-trái
    ]
    for idx, (a0, a1, bays) in enumerate(arcs_r1):
        arc_ring_sector(ctx, f"CWA_ring1_arc_{idx}", RING1_RO, RING1_RI, -0.35, Z_RING1, a0, a1,
                        "moss_wall", r1_grp, n_seg=28, colonnade_bays=bays, uv=0.32)
        arc_ring_sector(ctx, f"CWA_ring1_cap_{idx}", RING1_RO + 0.16, RING1_RI - 0.12, Z_RING1, Z_RING1 + 0.18,
                        a0 - 0.5, a1 + 0.5, "stone_trim", r1_grp, n_seg=28, uv=0.35)
        arc_ring_sector(ctx, f"CWA_ring1_rune_{idx}", RING1_RO - 0.95, RING1_RI + 0.95, Z_RING1 + 0.18, Z_RING1 + 0.22,
                        a0 + 2.0, a1 - 2.0, "rune_stone", r1_grp, n_seg=24, uv=0.45)

    # Vòng 2 (Ø 24 m, tròn kín, mặt trên đá vôi rêu ấm áp kèm rãnh cổ ngữ xanh mảnh ở giữa)
    r2_grp = group(ctx, "CWA_ward_ring_2", g)
    arc_ring_sector(ctx, "CWA_ring2_body", RING2_RO, RING2_RI, -0.35, Z_RING2, 0.0, 360.0,
                    "moss_wall", r2_grp, n_seg=64, colonnade_bays=32, uv=0.32)
    prism(ctx, "CWA_ring2_cap", 64, RING2_RO + 0.14, Z_RING2, Z_RING2 + 0.16, "stone_trim", r2_grp, r_in=RING2_RI - 0.10)
    prism(ctx, "CWA_ring2_rune", 64, RING2_RO - 1.05, Z_RING2 + 0.16, Z_RING2 + 0.20, "rune_stone", r2_grp, r_in=RING2_RI + 1.05)

    # Vòng 3 (Ø 18 m, tròn kín, bệ đỡ 2 sừng, 2 trụ, bia đá)
    r3_grp = group(ctx, "CWA_ward_ring_3", g)
    arc_ring_sector(ctx, "CWA_ring3_body", RING3_RO, RING3_RI, -0.35, Z_RING3, 0.0, 360.0,
                    "moss_wall", r3_grp, n_seg=64, colonnade_bays=24, uv=0.32)
    prism(ctx, "CWA_ring3_cap", 64, RING3_RO + 0.14, Z_RING3, Z_RING3 + 0.16, "stone_trim", r3_grp, r_in=RING3_RI - 0.10)
    prism(ctx, "CWA_ring3_rune", 64, RING3_RO - 1.35, Z_RING3 + 0.16, Z_RING3 + 0.20, "rune_stone", r3_grp, r_in=RING3_RI + 1.35)

    return g


def build_stairs_and_bridges(ctx: Ctx, parent) -> bpy.types.Object:
    """2 cầu thang chéo từ hồ xoáy bát giác xuống (−90° và 0°) + 2 cầu cong nối vòng."""
    g = group(ctx, "CWA_bridges_grp", parent)
    # 2 cầu thang hướng −90° (trước-trái, xuống bến thuyền) và 0° (trước-phải, ra cầu vòm)
    for idx, ang_deg in enumerate((-90.0, 0.0)):
        sg = group(ctx, f"CWA_diag_stair_{idx}", g)
        a = math.radians(ang_deg)
        nx, ny = math.cos(a), math.sin(a)
        tx, ty = -ny, nx
        # Đoạn 1: từ hồ xoáy (r=4.2, z=3.55) xuống Vòng 2 (r=10.5, z=2.15)
        n_st = 14
        for k in range(n_st):
            f = (k + 0.5) / n_st
            rr = 4.2 + (10.5 - 4.2) * f
            zz = Z_OCT - (Z_OCT - Z_RING2) * f
            box(ctx, f"CWA_dstep_{idx}_{k}", (rr * nx, rr * ny, zz - 0.12), (0.48, 2.2, 0.24),
                "stone_trim", sg, rot=(0, 0, a))
        for sgn in (-1, 1):
            p_mid = Vector((7.35 * nx + sgn * 1.15 * tx, 7.35 * ny + sgn * 1.15 * ty, 0.5 * (Z_OCT + Z_RING2) + 0.25))
            box(ctx, f"CWA_drail_{idx}_{'LR'[sgn > 0]}", tuple(p_mid), (6.5, 0.24, 0.45),
                "stone_trim", sg, rot=(0, 0.22, a))

    # Cầu thang xuống bến thuyền ở −90° (từ Vòng 1 r=14.8, z=1.5 xuống mặt nước r=16.8, z=0.1)
    dock_grp = group(ctx, "CWA_dock_stair", g)
    for k in range(8):
        f = (k + 0.5) / 8.0
        rr = 12.2 + (16.6 - 12.2) * f
        zz = Z_RING1 + 0.15 - (Z_RING1 + 0.05) * f
        box(ctx, f"CWA_dock_step_{k}", (0.0, -rr, zz), (2.4, 0.58, 0.22), "stone_trim", dock_grp)

    # 2 cầu cong vòm đá nối vòng:
    # Cầu 0 (ở góc −4° trước-phải: nối từ Vòng 2 r=11.2 vắt qua Vòng 1 ra chân vách phải r=17.4)
    # Cầu 1 (ở góc −88° nối Vòng 2 sang Vòng 1)
    bridge_specs = [
        ("CWA_arch_bridge_0", -4.0, 11.2, 17.5, Z_RING2, 2.95, 2.3),
        ("CWA_arch_bridge_1", -90.0, 10.2, 14.2, Z_RING1, 2.35, 2.3),
    ]
    for bname, ang_deg, r0, r1, z_f, z_cr, w_b in bridge_specs:
        bg = group(ctx, bname, g)
        a = math.radians(ang_deg)
        kit.add_stone_arch_bridge_or_gate(
            ctx.scene, bname,
            (r0 * math.cos(a), r0 * math.sin(a)),
            (r1 * math.cos(a), r1 * math.sin(a)),
            z_foot=z_f - 0.3, z_crown_inner=z_cr, arch_thickness=0.48, deck_width=w_b,
            mat_stone=ctx.mats["moss_wall"], mat_trim=ctx.mats["stone_trim"],
            parent=bg, n_voussoirs=9, with_parapet=True
        )
    return g


def build_boat(ctx: Ctx, parent) -> bpy.types.Object:
    """Thuyền mui gỗ dài 8 m, rộng 2,0 m đậu tại mặt nước trước-trái (gần bậc thang −90°)."""
    g = group(ctx, "CWA_boat", parent)
    # Dựng thuyền dọc trục X tại gốc rồi đặt ra bến (−6.2, −16.0, Z_WATER + 0.08) xoay −32°
    bm = bmesh.new()
    n_x = 16
    half_l = 4.0
    rings = []
    for ix in range(n_x + 1):
        u = (ix / n_x) * 2.0 - 1.0  # -1..+1
        x = u * half_l
        # Thân thuyền thu nhọn 2 mũi, mũi cong vểnh lên
        w = max(0.06, 1.02 * (1.0 - (u * u) ** 1.35))
        sheer = 0.42 * (u ** 4)
        z_keel = -0.18 + 0.28 * (u ** 4)
        z_gun = 0.36 + sheer
        pts = [
            (x, -w * 0.65, z_keel),
            (x, -w, z_gun),
            (x, -w * 0.88, z_gun + 0.06),
            (x, w * 0.88, z_gun + 0.06),
            (x, w, z_gun),
            (x, w * 0.65, z_keel),
        ]
        rings.append([bm.verts.new(p) for p in pts])
    for ix in range(n_x):
        for k in range(6):
            kn = (k + 1) % 6
            bm.faces.new([rings[ix][k], rings[ix + 1][k], rings[ix + 1][kn], rings[ix][kn]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    _finish(ctx, bm, "CWA_boat_hull", "wood_dark", g, uv_scale=0.5, smooth=False)

    # Sàn gỗ + 4 thanh ngang
    box(ctx, "CWA_boat_deck", (0, 0, 0.14), (6.2, 1.65, 0.08), "wood_dark", g, bevel=0.01)
    for k in range(5):
        box(ctx, f"CWA_boat_thwart_{k}", (-2.2 + k * 1.1, 0, 0.26), (0.22, 1.75, 0.06), "wood_dark", g, bevel=0.01)

    # Mui thuyền vòm cong (CWA_boat_canopy — bản cơ khí sẽ thay bằng mái đình đồng)
    bm_c = bmesh.new()
    n_cx, n_ca = 10, 12
    c_rings = []
    for ix in range(n_cx + 1):
        xx = -1.35 + 2.70 * (ix / n_cx)
        row = []
        for ia in range(n_ca + 1):
            a = math.pi * (ia / n_ca)
            yy = 0.92 * math.cos(a)
            zz = 0.38 + 0.95 * math.sin(a)
            row.append(bm_c.verts.new((xx, yy, zz)))
        c_rings.append(row)
    for ix in range(n_cx):
        for ia in range(n_ca):
            bm_c.faces.new([c_rings[ix][ia], c_rings[ix + 1][ia], c_rings[ix + 1][ia + 1], c_rings[ix][ia + 1]])
    geom = bmesh.ops.extrude_face_region(bm_c, geom=list(bm_c.faces))
    for v in [e for e in geom["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += 0.06
    _finish(ctx, bm_c, "CWA_boat_canopy", "wood_canopy", g, uv_scale=0.6, smooth=True)

    g.rotation_mode = "XYZ"
    g.location = (-5.8, -15.8, Z_WATER + 0.06)
    g.rotation_euler = (0.0, 0.0, math.radians(-34.0))
    return g


# ---------------- 4. Hồ xoáy bát giác trung tâm ----------------

def build_vortex_basin(ctx: Ctx, parent) -> bpy.types.Object:
    """Hồ xoáy bát giác Ø 8–9 m ở tâm + mặt nước xoáy sâu hình phễu (CWA_vortex_water)."""
    g = group(ctx, "CWA_vortex_basin", parent)
    rot8 = math.radians(22.5)
    prism(ctx, "CWA_octagon_wall", 8, OCT_RO, -0.35, Z_OCT, "moss_wall", g, r_in=OCT_RI, rot=rot8, bevel=0.03)
    prism(ctx, "CWA_octagon_cap", 8, OCT_RO + 0.18, Z_OCT, Z_OCT + 0.22, "stone_trim", g, r_in=OCT_RI - 0.12, rot=rot8, bevel=0.025)
    prism(ctx, "CWA_octagon_rune_rim", 8, OCT_RO - 0.12, Z_OCT + 0.22, Z_OCT + 0.26, "rune_stone", g, r_in=OCT_RI + 0.12, rot=rot8, bevel=0.01)

    # Mặt nước xoáy hình phễu (CWA_vortex_water — bản cơ khí sẽ DROP để thay bằng đĩa xoắn ốc nhiều lá quay tại chỗ)
    bm = bmesh.new()
    n_r, n_a = 18, 48
    rings = []
    for ir in range(n_r + 1):
        fr = ir / n_r  # 0 = mép trong hồ bát giác, 1 = tâm xoáy
        rr = max(0.08, (OCT_RI - 0.05) * (1.0 - fr))
        zz = (Z_OCT - 0.18) - 2.15 * (fr ** 1.85)
        twist = 3.2 * fr
        ring = []
        for ia in range(n_a):
            a = 2.0 * math.pi * ia / n_a + twist
            wave = 0.09 * math.sin(ia * 6 - fr * 12.0) * (1.0 - 0.3 * fr)
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), zz + wave)))
        rings.append(ring)
    v_bot = bm.verts.new((0.0, 0.0, Z_OCT - 2.45))
    for ir in range(n_r):
        for ia in range(n_a):
            ian = (ia + 1) % n_a
            bm.faces.new([rings[ir][ia], rings[ir + 1][ia], rings[ir + 1][ian], rings[ir][ian]])
    for ia in range(n_a):
        bm.faces.new([rings[-1][ia], v_bot, rings[-1][(ia + 1) % n_a]])
    _finish(ctx, bm, "CWA_vortex_water", "vortex_water", g, uv_scale=0.22, smooth=True)
    return g


# ---------------- 5. Trụ thẳng khắc rune + Sừng cong khắc rune + Bia đá trăng lưỡi liềm ----------------

def _build_procedural_horn_mesh(ctx: Ctx, name: str, mat_main: str = "moss_wall") -> bpy.types.Object:
    """Dựng 1 mesh sừng đá cong khắc rune hợp nhất (đáy ở z=0, mặt trước khắc chữ rune hướng −Y, ngọn uốn vào +Y)."""
    bm = bmesh.new()
    # Đế bát giác 2 bậc (z = 0..1.25 m)
    for r_b, z0, z1 in ((1.15, 0.0, 0.55), (0.92, 0.55, 1.25)):
        verts_b = [bm.verts.new((r_b * math.cos(2 * math.pi * k / 8), r_b * math.sin(2 * math.pi * k / 8), z0)) for k in range(8)]
        verts_t = [bm.verts.new((r_b * 0.92 * math.cos(2 * math.pi * k / 8), r_b * 0.92 * math.sin(2 * math.pi * k / 8), z1)) for k in range(8)]
        bm.faces.new(list(reversed(verts_b)))
        bm.faces.new(verts_t)
        for k in range(8):
            kn = (k + 1) % 8
            bm.faces.new([verts_b[k], verts_b[kn], verts_t[kn], verts_t[k]])

    # Thân sừng cong (z = 1.20..9.00 m), mặt rune hướng −Y, đỉnh uốn về +Y (vào tâm hồ xoáy)
    n_seg, n_s = 28, 16
    rings = []
    for i in range(n_seg + 1):
        t = i / n_seg
        # Uốn về +Y (vào tâm hồ) tới 2.2 m ở ngọn
        p = Vector((0.0, 2.25 * (t ** 1.75) - 0.25 * math.sin(t * math.pi), 1.20 + 7.80 * t))
        rad = 0.72 * ((1.0 - t) ** 0.82) + 0.02 * (1.0 - t)
        ring = []
        for s in range(n_s):
            phi = 2.0 * math.pi * s / n_s
            groove = -0.06 * (max(0.0, -math.sin(phi)) ** 4) * math.sin(t * math.pi)
            rr = max(0.015, rad + groove)
            ring.append(bm.verts.new((p.x + rr * math.cos(phi), p.y + rr * math.sin(phi), p.z)))
        rings.append(ring)
    for i in range(n_seg):
        for s in range(n_s):
            sn = (s + 1) % n_s
            bm.faces.new([rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    ob = _finish(ctx, bm, name, mat_main, None, uv_scale=0.38, smooth=True)
    ob.data.materials.append(ctx.mats["rune_stone"])
    for poly in ob.data.polygons:
        if poly.center.z > 1.5 and poly.normal.y < -0.55 and abs(poly.center.x) < 0.26:
            poly.material_index = 1
    return ob


def _build_procedural_stele_mesh(ctx: Ctx, name: str, mat_main: str = "moss_wall") -> bpy.types.Object:
    """Dựng 1 mesh bia đá chạm hoa văn đỉnh trăng lưỡi liềm hợp nhất (4 x 1 x 9.5 m, đáy ở z=0, mặt trước hướng −Y)."""
    bm = bmesh.new()
    # 1. Đế 2 bậc (z = 0..1.35)
    for sx, sy, z0, z1 in ((4.0, 1.35, 0.0, 0.65), (3.55, 1.12, 0.65, 1.35)):
        b0 = [bm.verts.new(p) for p in ((-sx / 2, -sy / 2, z0), (sx / 2, -sy / 2, z0), (sx / 2, sy / 2, z0), (-sx / 2, sy / 2, z0))]
        b1 = [bm.verts.new(p) for p in ((-sx / 2, -sy / 2, z1), (sx / 2, -sy / 2, z1), (sx / 2, sy / 2, z1), (-sx / 2, sy / 2, z1))]
        bm.faces.new(list(reversed(b0)))
        bm.faces.new(b1)
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([b0[k], b0[kn], b1[kn], b1[k]])

    # 2. Thân bia đá chạm (z = 1.35..7.65)
    nx, ny, nz = 10, 4, 14
    sx, sy, sz = 3.25, 0.86, 6.30
    grid = []
    for iz in range(nz + 1):
        tz = iz / nz
        tx_tap = 1.0 - 0.08 * tz
        layer = []
        for iy in range(ny + 1):
            ty = iy / ny - 0.5
            row = []
            for ix in range(nx + 1):
                tx = ix / nx - 0.5
                px = tx * sx * tx_tap
                py = ty * sy * (1.0 - 0.08 * tz)
                pz = 1.35 + tz * sz + (0.35 * math.cos(tx * math.pi) if iz == nz else 0.0)
                # Hốc phù điêu & bảng rune ở mặt trước
                if iy == 0 and 0.15 < tz < 0.85 and abs(tx) < 0.34:
                    py += 0.09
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

    # 3. Đỉnh trăng lưỡi liềm (z = 7.75..9.50)
    cres_z, R_out = 8.60, 0.96
    n_seg, n_r = 28, 10
    c_rings = []
    for iseg in range(n_seg + 1):
        u = (iseg / n_seg) * 2.0 - 1.0
        ang = math.radians(-215.0 + (iseg / n_seg) * 250.0)
        w_t = 0.32 * ((1.0 - u * u) ** 0.72)
        cx, cz = R_out * math.cos(ang), cres_z + R_out * math.sin(ang)
        nx_c, nz_c = math.cos(ang), math.sin(ang)
        ring = []
        for ir in range(n_r):
            phi = 2.0 * math.pi * ir / n_r
            dr = -w_t * (1.0 - math.cos(phi)) * 0.85
            dy = w_t * 0.70 * math.sin(phi)
            ring.append(bm.verts.new((cx + nx_c * dr, dy, cz + nz_c * dr)))
        c_rings.append(ring)
    for iseg in range(n_seg):
        for ir in range(n_r):
            irn = (ir + 1) % n_r
            bm.faces.new([c_rings[iseg][ir], c_rings[iseg][irn], c_rings[iseg + 1][irn], c_rings[iseg + 1][ir]])

    ob = _finish(ctx, bm, name, mat_main, None, uv_scale=0.36, smooth=True)
    ob.data.materials.append(ctx.mats["rune_stone"])
    ob.data.materials.append(ctx.mats["jade_bronze"])
    for poly in ob.data.polygons:
        if poly.center.z > 7.75:
            poly.material_index = 2
        elif 2.1 < poly.center.z < 6.8 and abs(poly.center.x) < 1.05 and abs(poly.normal.y) > 0.65:
            poly.material_index = 1
    return ob


def _build_procedural_pine_mesh(ctx: Ctx, name: str, mat_foliage: str = "pine") -> bpy.types.Object:
    """Dựng 1 mesh cây thông xanh đậm 7 tầng hợp nhất (cao 7.5 m, đáy ở z=0, mặt trước hướng −Y)."""
    bm = bmesh.new()
    # Thân gỗ (z = 0..6.8 m)
    for iz in range(8):
        z0, z1 = iz * 0.85, (iz + 1) * 0.85
        r0 = 0.28 * (1.0 - iz / 9.0)
        r1 = 0.28 * (1.0 - (iz + 1) / 9.0)
        vb = [bm.verts.new((r0 * math.cos(2 * math.pi * k / 8), r0 * math.sin(2 * math.pi * k / 8), z0)) for k in range(8)]
        vt = [bm.verts.new((r1 * math.cos(2 * math.pi * k / 8), r1 * math.sin(2 * math.pi * k / 8), z1)) for k in range(8)]
        if iz == 0:
            bm.faces.new(list(reversed(vb)))
        if iz == 7:
            bm.faces.new(vt)
        for k in range(8):
            kn = (k + 1) % 8
            bm.faces.new([vb[k], vb[kn], vt[kn], vt[k]])

    # 7 tầng tán lá thông hình nón xếp lớp
    for ti in range(7):
        ft = ti / 6.0
        z_b = 1.10 + ti * 0.82
        h_t = 1.55 * (1.0 - 0.46 * ft)
        r_t = 1.85 * (1.0 - 0.66 * ft)
        n_az = 14
        vb = []
        for ia in range(n_az):
            a = 2.0 * math.pi * ia / n_az + ti * 0.4
            rr = r_t * (1.0 + 0.16 * math.cos(a * 7))
            vb.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z_b)))
        v_top = bm.verts.new((0.0, 0.0, z_b + h_t))
        v_bot = bm.verts.new((0.0, 0.0, z_b + 0.12))
        for ia in range(n_az):
            ian = (ia + 1) % n_az
            bm.faces.new([vb[ia], vb[ian], v_top])
            bm.faces.new([v_bot, vb[ian], vb[ia]])

    ob = _finish(ctx, bm, name, mat_foliage, None, uv_scale=0.55, smooth=True)
    ob.data.materials.append(ctx.mats["bark"])
    for poly in ob.data.polygons:
        if math.hypot(poly.center.x, poly.center.y) < 0.30 and poly.center.z < 2.2:
            poly.material_index = 1
    return ob


def build_obelisks_horns_and_stele(ctx: Ctx, parent, stele_mat_override: str | None = None,
                                   horn_mat_override: str | None = None) -> bpy.types.Object:
    """2 trụ thẳng khắc rune (cao 8 m) + 2 sừng đá cong khắc rune (cao 9 m) + 1 bia đá trăng lưỡi liềm (cao 9,5 m)."""
    g = group(ctx, "CWA_obelisks_grp", parent)

    # 1. 2 trụ thẳng khắc rune ở −45° (trước) và +135° (sau) trên Vòng 3 (r = 6.2 m, z0 = Z_RING3)
    for idx, ang_deg in enumerate((-45.0, 135.0)):
        pg = group(ctx, f"CWA_pillar_{idx}", g)
        a = math.radians(ang_deg)
        px, py = 6.2 * math.cos(a), 6.2 * math.sin(a)
        # Đế trụ
        box(ctx, f"CWA_pillar_{idx}_base", (px, py, Z_RING3 + 0.35), (1.65, 1.65, 0.70), "stone_trim", pg, rot=(0, 0, a))
        # Thân trụ vát nhọn cao 8 m
        sh = prism(ctx, f"CWA_pillar_{idx}_shaft", 4, 0.82, Z_RING3 + 0.70, Z_RING3 + 7.45,
                   "rune_stone", pg, r_top=0.46, rot=a + math.pi / 4, bevel=0.025)
        sh.location = (px, py, 0.0)
        # Chóp nhọn obelisk
        tip = prism(ctx, f"CWA_pillar_{idx}_tip", 4, 0.46, Z_RING3 + 7.45, Z_RING3 + 8.15,
                    "stone_trim", pg, r_top=0.04, rot=a + math.pi / 4, bevel=0.01)
        tip.location = (px, py, 0.0)

    # 2. 2 sừng đá cong khắc rune kẹp hai bên hồ xoáy bát giác (−148° bên trái và +26° bên phải, r = 6.1 m, z0 = Z_RING3)
    horn_glb = find_sculpt_path(
        ctx,
        ("a4_rune_curved_horn.glb", "crescent_horn.glb", "cwa_rune_horn.glb", "crescent_horn_ref.glb"),
        keywords=("horn", "sung"),
    )
    if horn_glb is not None:
        # Mesh TRELLIS a4_rune_curved_horn.glb cong theo mặt phẳng X-Z (bụng lồi -X, mũi cong vào +X) và mỏng theo Y;
        # scale dày đặn (width=3.85, depth=1.72, height=9.2) rồi xoay đỉnh dữ liệu +90° quanh Z để bụng sừng hướng ra -Y
        # và mũi nhọn uốn cong vào +Y (ôm thẳng vào tâm hồ xoáy bát giác!) mà local -Y của object vẫn hướng ra ngoài!
        horn_src = import_sculpt(
            ctx, horn_glb, "CWA_horn_0", decimate=0.35, height=9.2, width=3.85, depth=1.72,
            override_mat=horn_mat_override,
        )
        horn_src.data.transform(Matrix.Rotation(math.pi * 0.5, 4, "Z"))
    else:
        horn_src = _build_procedural_horn_mesh(ctx, "CWA_horn_0", mat_main=horn_mat_override or "moss_wall")

    for idx, ang_deg in enumerate((-148.0, 26.0)):
        a = math.radians(ang_deg)
        ob = horn_src if idx == 0 else horn_src.copy()
        if idx > 0:
            ob.name = f"CWA_horn_{idx}"
            ctx.scene.collection.objects.link(ob)
        ob.rotation_mode = "XYZ"
        ob.location = (6.15 * math.cos(a), 6.15 * math.sin(a), Z_RING3)
        # Mặt trước local (−Y) quay ra pháp tuyến ngoài công trình (dot = 1.00 > 0.90), mũi (+Y) ôm vào tâm hồ xoáy!
        ob.rotation_euler = (0.0, 0.0, a + math.pi / 2)
        ob.parent = g
        # Bệ bát giác đỡ chân sừng & dải mạch cổ ngữ xanh ngọc nổi dọc 2 bên sừng để thấy rõ chữ rune từ camera
        prism(ctx, f"CWA_horn_pedestal_{idx}", 8, 1.32, Z_RING3, Z_RING3 + 0.58, "stone_trim", g, r_top=1.08, rot=a, bevel=0.02).location = (
            6.15 * math.cos(a), 6.15 * math.sin(a), 0.0
        )
        for r_step in range(5):
            ft = (r_step + 0.5) / 5.0
            r_inw = 6.15 - 1.85 * (ft ** 1.55)
            zz_r = Z_RING3 + 1.35 + 6.4 * ft
            box(
                ctx, f"CWA_horn_rune_band_{idx}_{r_step}",
                (r_inw * math.cos(a), r_inw * math.sin(a), zz_r),
                (0.96 * (1.0 - 0.55 * ft), 0.72 * (1.0 - 0.50 * ft), 0.24),
                "rune_glow", g, rot=(0.0, -0.32 * ft, a), bevel=0.015,
            )

    # 3. Bia đá Nguyệt Thần đỉnh trăng lưỡi liềm ở chính hậu tâm nhìn từ camera (+114°, r = 8.0 m) — đỉnh cao nhất ~17.3 m!
    stele_ang = math.radians(114.0)
    sx_p, sy_p = 8.0 * math.cos(stele_ang), 8.0 * math.sin(stele_ang)
    box(ctx, "CWA_stele_plinth", (sx_p, sy_p, Z_RING3 + 0.55), (2.25, 6.60, 1.15), "stone_trim", g, rot=(0.0, 0.0, stele_ang), bevel=0.03)

    stele_glb = find_sculpt_path(
        ctx,
        ("a4_crescent_stele.glb", "crescent_stele.glb", "cwa_crescent_stele.glb", "crescent_stele_ref.glb"),
        keywords=("stele", "bia"),
    )
    if stele_glb is not None:
        stele_ob = import_sculpt(ctx, stele_glb, "CWA_stele", decimate=0.45, height=13.5, width=6.1, depth=1.65,
                                 override_mat=stele_mat_override)
    else:
        stele_ob = _build_procedural_stele_mesh(ctx, "CWA_stele", mat_main=stele_mat_override or "moss_wall")

    stele_ob.rotation_mode = "XYZ"
    stele_ob.location = (sx_p, sy_p, Z_RING3 + 1.10)
    stele_ob.rotation_euler = (0.0, 0.0, stele_ang + math.pi / 2)
    stele_ob.parent = g
    return g


# ---------------- 6. 15 cây thông xanh đậm trên sống vách thấp ----------------

PINE_PLACEMENTS = (
    # 14 cây trên sống vách lưỡi liềm trái-sau (cao độ chân 4.0..8.8 m để ngọn thông <= 14.5 m, thấp hơn đỉnh Bia Nguyệt Thần 17.3 m)
    (-132.0, 19.6, 4.0, 0.78),
    (-140.0, 19.9, 5.4, 0.86),
    (-148.0, 19.5, 6.4, 0.82),
    (-156.0, 20.0, 7.4, 0.90),
    (-164.0, 19.4, 8.0, 0.80),
    (-172.0, 20.1, 8.6, 0.92),
    (180.0, 19.6, 8.8, 0.84),
    (170.0, 20.0, 8.9, 0.88),
    (160.0, 19.5, 8.6, 0.80),
    (150.0, 19.8, 8.2, 0.84),
    (140.0, 19.4, 7.6, 0.76),
    (-136.0, 18.5, 3.6, 0.70),
    (-152.0, 18.6, 5.2, 0.74),
    (-168.0, 18.6, 6.2, 0.75),
    (22.0, 19.2, 5.4, 0.78),
)


def build_pines(ctx: Ctx, parent, foliage_mat_override: str | None = None) -> bpy.types.Object:
    """15 cây thông xanh đậm (instance chung 1 mesh) trên vách đá lưỡi liềm."""
    g = group(ctx, "CWA_pines_grp", parent)
    pine_glb = find_sculpt_path(
        ctx,
        ("a4_dark_green_pine.glb", "crescent_pine.glb", "cwa_pine_tree.glb", "crescent_pine_ref.glb"),
        keywords=("pine", "tree", "thong"),
    )
    if pine_glb is not None:
        src = import_sculpt(ctx, pine_glb, "CWA_pine_0", decimate=0.22, height=7.5, override_mat=foliage_mat_override)
    else:
        src = _build_procedural_pine_mesh(ctx, "CWA_pine_0", mat_foliage=foliage_mat_override or "pine")

    for i, (ang_deg, rad, z0, sc) in enumerate(PINE_PLACEMENTS):
        a = math.radians(ang_deg)
        ob = src if i == 0 else src.copy()
        if i > 0:
            ob.name = f"CWA_pine_{i}"
            ctx.scene.collection.objects.link(ob)
        ob.rotation_mode = "XYZ"
        ob.location = (rad * math.cos(a), rad * math.sin(a), z0)
        ob.rotation_euler = (0.0, 0.0, a + math.pi / 2)
        ob.scale = (sc, sc, sc)
        ob.parent = g
    return g
