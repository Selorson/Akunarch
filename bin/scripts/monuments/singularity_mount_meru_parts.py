r"""
Bộ hàm dựng Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà (E4-B `singularity-mount-meru`) —
dùng chung cho BẢN THẬT (`monuments/assemble_singularity_mount_meru.py`) và BẢN CƠ KHÍ (`clockwork/singularity_mount_meru_mechanism_parts.py`).

Nguồn: `docs/p_all/wave3_design.md` (mục E4-B, sa bàn núi 56×56 m, đỉnh đại tháp Shikhara chính cao nhất toàn cảnh z ≈ 72,2 m,
dãy đỉnh tuyết Himalaya gồ ghề z_ridge ≈ 50–59 m thấp hơn đại tháp vàng).
Ground truth 1:1:
  - `concepts/great_houses_locked_3d/concept_house_e4b_meru_sanctuary_real_hero.jpg`
  - `concepts/great_houses_locked_3d/concept_house_e4b_meru_sanctuary_clockwork_hero.jpg`

Chống spoil nghiêm ngặt (L2, L4 & mục E4-B):
  - Tuyệt đối KHÔNG chư thần Deva, KHÔNG ngai sen đá, KHÔNG Diệt Thần Tiễn (mũi tên), KHÔNG Đá Vàng,
    KHÔNG mây sấm sét vàng, KHÔNG nhân vật hay ngọn giáo/binh khí.
  - Giữ thuần khiết quần thể kiến trúc đền đài Vệ Đà Nagara sa thạch vàng (Real) / đồng mạ vàng (Mech) trên đỉnh tuyết sơn.
  - Kiểm `parts/` nếu đã có mesh TRELLIS `.glb` (`e4b_shikhara_tower.glb`, `e4b_chhatri_pavilion.glb`, `e4b_mandapa_porch.glb`)
    thì nạp với `rotation_mode = 'XYZ'` TRƯỚC khi xoay, mặt trước hướng −Y xoay về phía tiền cảnh/ra ngoài.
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

PROJECT_DIR = Path(r"E:\Akunarch\projects\singularity-mount-meru")
REAL_PARTS_DIR = PROJECT_DIR / "parts"
CW_PARTS_DIR = PROJECT_DIR / "clockwork" / "parts"

# ---------------- Mốc kích thước chuẩn (m, Blender Z-up, camera nhìn từ +X, -Y) ----------------
MOUNT_HALF = 28.0                # Khối núi 56 × 56 m
Z_BASE_BOT = 0.0
Z_CW_BOX_TOP = 7.6               # Đỉnh hộp bệ thép 2 khoang ở bản cơ khí

# Cung điện đỉnh phóng đại ~1,35× (28,6 × 21,6 m tại z = 45,2 m; đại tháp Shikhara chính cao 23,4 m trên hậu cung 48,8 m -> đỉnh z = 72,2 m cao nhất toàn cảnh!)
PALACE_CX, PALACE_CY = -2.0, 6.8
PALACE_W, PALACE_D = 28.6, 21.6
Z_PALACE = 45.2
Z_MAIN_SANCTUM_TOP = 48.8
MAIN_SHIKHARA_H = 23.4           # 48.8 + 23.4 = 72.2 m (đỉnh cao nhất toàn cảnh, vượt hẳn đỉnh núi sau 58,8 m!)
MAIN_SHIKHARA_W = 11.4

# Cụm đền bậc trái phóng đại ~1,35× (15,2 × 11,4 m tại z = 30 m; bản cơ khí khởi đầu z = 26 m rồi giàn cắt kéo nâng +4 m lên 30 m)
LEFT_CX, LEFT_CY = -15.0, -14.0
LEFT_W, LEFT_D = 15.2, 11.4
Z_LEFT_CLUSTER = 30.0
CW_LIFT_MM = 4000.0              # Hành trình nâng +4,0 m trong nhịp 6–22

# Miếu thấp trước-phải phóng đại ~1,35× (8,2 × 7,6 m tại z = 18 m)
SHRINE_CX, SHRINE_CY = 13.5, -11.5
SHRINE_W, SHRINE_D = 8.2, 7.6
Z_LOWER_SHRINE = 18.0

# Đỉnh núi Himalaya nhọn phía sau-trái (z ≈ 58,8 m — thấp hơn đại tháp Shikhara 72,2 m đúng concept!)
REAR_PEAK_XY = (-13.8, 16.5)
Z_REAR_PEAK = 58.8


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    is_clockwork: bool = False


# ---------------- Vật liệu PBR (100% có baseColorTexture + ORM + Normal) ----------------

def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "sandstone_gold": ph(
            "MM_sandstone_gold", "large_sandstone_blocks_01",
            base_override_linear=(0.66, 0.46, 0.20), rough_scale=0.74, contrast=1.30, ao_strength=0.60,
        ),
        "sandstone_carved": ph(
            "MM_sandstone_carved", "old_stone_wall_02",
            base_override_linear=(0.74, 0.53, 0.24), rough_scale=0.70, contrast=1.28, ao_strength=0.58,
        ),
        "sandstone_dark": ph(
            "MM_sandstone_dark", "japanese_stone_wall",
            base_override_linear=(0.48, 0.34, 0.16), rough_scale=0.80, contrast=1.32, ao_strength=0.62,
        ),
        "gold_finial": ph(
            "MM_gold_finial", "metal_plate_02",
            base_override_linear=(0.90, 0.68, 0.24), metallic=0.82, rough_scale=0.32, rough_bias=0.04, contrast=1.2,
        ),
        "mountain_rock": ph(
            "MM_mountain_rock", "rock_face_03",
            base_override_linear=(0.22, 0.25, 0.30), rough_scale=0.88, contrast=1.48, ao_strength=0.70,
        ),
        "cliff_slate": ph(
            "MM_cliff_slate", "cliff_side",
            base_override_linear=(0.17, 0.20, 0.25), rough_scale=0.86, contrast=1.45, ao_strength=0.68,
        ),
        "snow": ph(
            "MM_snow", "painted_plaster_wall",
            base_override_linear=(0.90, 0.93, 0.98), rough_scale=0.74, rough_bias=0.06, contrast=0.72,
        ),
        "stair_stone": ph(
            "MM_stair_stone", "large_sandstone_blocks_01",
            base_override_linear=(0.62, 0.47, 0.26), rough_scale=0.76, contrast=1.25,
        ),
    }


# ---------------- Tiện ích hình học cơ bản ----------------

def group(ctx: Ctx, name: str, parent=None) -> bpy.types.Object:
    e = kit.create_part_empty(ctx.scene, name)
    e.rotation_mode = "XYZ"
    if parent is not None:
        e.parent = parent
    return e


def _finish(ctx: Ctx, bm, name, mat, parent, uv_scale=0.30, smooth=False, location=(0, 0, 0), rotation=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = bool(smooth)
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
          segments: int = 24, location=(0, 0, 0), rotation=(0, 0, 0), uv: float = 0.55, smooth: bool = True):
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


# ---------------- Nạp chi tiết nặn TRELLIS.2 (.glb) + Tinh chỉnh PBR Vàng Sa Thạch / Đồng Vàng ----------------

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


def _style_sculpt_materials(ctx: Ctx, ob: bpy.types.Object):
    """Tăng độ ấm sa thạch vàng chạm khắc (Real) hoặc mạ đồng vàng ánh kim (Mech) trực tiếp trên bản sao texture trong RAM, không đụng file gốc."""
    slots = list(ob.data.materials)
    if not slots or any(s is None for s in slots):
        kit.apply_box_uv_and_mat(ob, ctx.mats["sandstone_gold"], uv_scale=0.35)
        return

    tag = "cw_brass" if ctx.is_clockwork else "real_gold"
    for idx_m, orig_mat in enumerate(slots):
        if orig_mat is None or not orig_mat.use_nodes:
            ob.data.materials[idx_m] = ctx.mats["sandstone_gold"]
            continue
        mat = orig_mat.copy()
        mat.name = f"{ob.name}_{tag}_{idx_m}"
        ob.data.materials[idx_m] = mat

        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        tex_nodes = [n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image is not None]
        if not tex_nodes or bsdf is None:
            ob.data.materials[idx_m] = ctx.mats["sandstone_gold"]
            continue

        # Tìm texture màu gốc (nối vào Base Color hoặc node đầu tiên)
        base_tex = tex_nodes[0]
        for lk in mat.node_tree.links:
            if lk.to_node == bsdf and lk.to_socket.name == "Base Color" and lk.from_node.type == "TEX_IMAGE" and lk.from_node.image is not None:
                base_tex = lk.from_node
                break

        src_img = base_tex.image
        w, h = src_img.size[0], src_img.size[1]
        if w > 0 and h > 0:
            px = np.empty(w * h * 4, dtype=np.float32)
            src_img.pixels.foreach_get(px)
            arr = px.reshape((h, w, 4))
            rgb = arr[:, :, :3]
            lum = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
            mean_l = max(float(lum.mean()), 0.12)
            mod = np.clip((lum / mean_l - 1.0) * 1.38 + 1.0, 0.30, 1.52)

            if ctx.is_clockwork:
                # Đồng thau mạ vàng sáng ấm giữ nguyên rãnh chạm khắc sâu
                target = np.stack([0.95 * mod, 0.78 * mod, 0.38 * mod], axis=-1)
                new_rgb = np.clip(0.18 * rgb + 0.82 * target, 0.03, 1.0)
            else:
                # Sa thạch vàng Vệ Đà Nagara ấm rực dưới nắng tuyết sơn
                target = np.stack([0.90 * mod, 0.70 * mod, 0.38 * mod], axis=-1)
                new_rgb = np.clip(0.32 * rgb + 0.68 * target, 0.04, 1.0)

            out_arr = np.concatenate([new_rgb, np.ones((h, w, 1), dtype=np.float32)], axis=-1)
            boost_img = bpy.data.images.new(f"{ob.name}_{tag}_col_{idx_m}", width=w, height=h, alpha=False)
            boost_img.colorspace_settings.name = "sRGB"
            boost_img.pixels.foreach_set(out_arr.ravel())
            boost_img.pack()
            base_tex.image = boost_img

        # Ngắt liên kết Metallic/Roughness cũ nếu từ ORM tối của TRELLIS để khoá chuẩn độ bóng kim loại/sa thạch
        for sock_name in ("Metallic", "Roughness"):
            sock = bsdf.inputs.get(sock_name)
            if sock is not None:
                for lk in list(sock.links):
                    mat.node_tree.links.remove(lk)
        if ctx.is_clockwork:
            bsdf.inputs["Metallic"].default_value = 0.76
            bsdf.inputs["Roughness"].default_value = 0.30
        else:
            bsdf.inputs["Metallic"].default_value = 0.06
            bsdf.inputs["Roughness"].default_value = 0.56


def import_sculpt(
    ctx: Ctx,
    path: Path,
    name: str,
    max_tris: int = 24000,
    height: float | None = None,
    width: float | None = None,
    depth: float | None = None,
    min_island: float = 0.12,
) -> bpy.types.Object:
    """Nhập mesh TRELLIS `.glb`, chuẩn hoá đáy-giữa về (0,0,0), gán `XYZ` TRƯỚC khi xoay, giữ mặt trước -Y."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"{path.name}: không có mesh khi import.")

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
    ob.rotation_mode = "XYZ"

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
        ky = (depth / sy_len) if depth else kx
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
        ratio = max(0.02, min(0.95, max_tris / float(cur_tris)))
        mod = ob.modifiers.new("decimate", "DECIMATE")
        mod.ratio = ratio
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.clear()
        old, ob.data = ob.data, me
        bpy.data.meshes.remove(old)

    ob.name = ob.data.name = name
    ob.rotation_mode = "XYZ"
    _style_sculpt_materials(ctx, ob)
    return ob


def _join_children_to_single_mesh(ctx: Ctx, root_empty: bpy.types.Object, name: str) -> bpy.types.Object:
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


def build_shikhara_template(ctx: Ctx, name: str = "MM_tpl_shikhara") -> bpy.types.Object:
    """Fallback CPU: Tháp Shikhara Nagara sa thạch vàng cao chuẩn 23,4 m (rộng đáy 11,4 m)."""
    tmp = group(ctx, f"{name}_tmp", None)
    sc_h = MAIN_SHIKHARA_H / 19.5
    sc_w = MAIN_SHIKHARA_W / 8.4
    box(ctx, f"{name}_pitha_0", (0.0, 0.0, 0.55 * sc_h), (8.4 * sc_w, 8.4 * sc_w, 1.10 * sc_h), "sandstone_dark", tmp, bevel=0.04)
    box(ctx, f"{name}_pitha_1", (0.0, 0.0, 1.45 * sc_h), (7.8 * sc_w, 7.8 * sc_w, 0.75 * sc_h), "sandstone_carved", tmp, bevel=0.03)
    box(ctx, f"{name}_jangha_sq", (0.0, 0.0, 3.85 * sc_h), (7.0 * sc_w, 7.0 * sc_w, 4.10 * sc_h), "sandstone_gold", tmp, bevel=0.03)
    box(ctx, f"{name}_ratha_x", (0.0, 0.0, 3.85 * sc_h), (7.75 * sc_w, 4.10 * sc_w, 4.05 * sc_h), "sandstone_carved", tmp, bevel=0.03)
    box(ctx, f"{name}_ratha_y", (0.0, 0.0, 3.85 * sc_h), (4.10 * sc_w, 7.75 * sc_w, 4.05 * sc_h), "sandstone_carved", tmp, bevel=0.03)
    box(ctx, f"{name}_front_niche", (0.0, -3.95 * sc_w, 3.65 * sc_h), (1.75 * sc_w, 0.35 * sc_w, 2.35 * sc_h), "sandstone_dark", tmp, bevel=0.02)
    box(ctx, f"{name}_cornice_varandika", (0.0, 0.0, 6.15 * sc_h), (7.95 * sc_w, 7.95 * sc_w, 0.55 * sc_h), "sandstone_carved", tmp, bevel=0.03)

    bm = bmesh.new()
    n_tiers = 11
    z_start, z_end = 6.40 * sc_h, 16.20 * sc_h
    base_pts_2d = [
        (-1.0, -0.52), (-0.52, -0.52), (-0.52, -1.0),
        (0.52, -1.0), (0.52, -0.52), (1.0, -0.52),
        (1.0, 0.52), (0.52, 0.52), (0.52, 1.0),
        (-0.52, 1.0), (-0.52, 0.52), (-1.0, 0.52),
    ]
    rings = []
    for it in range(n_tiers * 2 + 1):
        u = it / (n_tiers * 2)
        zz = z_start + (z_end - z_start) * u
        taper = (1.0 - 0.64 * (u ** 1.38))
        rib = 1.035 if (it % 2 == 1) else 0.985
        sc = 3.72 * sc_w * taper * rib
        rings.append([bm.verts.new((px * sc, py * sc, zz)) for px, py in base_pts_2d])
    m_pts = len(base_pts_2d)
    for r_a, r_b in zip(rings, rings[1:]):
        for k in range(m_pts):
            kn = (k + 1) % m_pts
            bm.faces.new([r_a[k], r_a[kn], r_b[kn], r_b[k]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    _finish(ctx, bm, f"{name}_rekha_spire", "sandstone_gold", tmp, uv_scale=0.35)

    for ux, uy in ((0.0, -3.15 * sc_w), (0.0, 3.15 * sc_w), (-3.15 * sc_w, 0.0), (3.15 * sc_w, 0.0)):
        uru = prism(ctx, f"{name}_uru_{ux:+.1f}_{uy:+.1f}", 8, 1.15 * sc_w, 6.4 * sc_h, 10.6 * sc_h, "sandstone_carved", tmp, r_top=0.32 * sc_w, bevel=0.02)
        uru.location = (ux, uy, 0.0)

    lathe(ctx, f"{name}_amalaka", [
        (0.0, 16.15 * sc_h), (1.35 * sc_w, 16.15 * sc_h), (1.98 * sc_w, 16.55 * sc_h),
        (2.12 * sc_w, 16.85 * sc_h), (1.92 * sc_w, 17.18 * sc_h), (1.18 * sc_w, 17.42 * sc_h), (0.0, 17.45 * sc_h)
    ], "sandstone_carved", tmp, segments=24)
    lathe(ctx, f"{name}_kalasha", [
        (0.0, 17.42 * sc_h), (0.95 * sc_w, 17.45 * sc_h), (0.52 * sc_w, 17.75 * sc_h),
        (0.82 * sc_w, 18.22 * sc_h), (0.76 * sc_w, 18.55 * sc_h), (0.24 * sc_w, 18.92 * sc_h),
        (0.30 * sc_w, 19.08 * sc_h), (0.0, MAIN_SHIKHARA_H)
    ], "gold_finial", tmp, segments=20)
    return _join_children_to_single_mesh(ctx, tmp, name)


def build_chhatri_template(ctx: Ctx, name: str = "MM_tpl_chhatri") -> bpy.types.Object:
    """Fallback CPU: Đình vòm Chhatri bát giác phóng đại ~1,35× (cao 7,9 m, rộng 5,2 m)."""
    tmp = group(ctx, f"{name}_tmp", None)
    sc = 1.35
    prism(ctx, f"{name}_base", 8, 1.95 * sc, 0.0, 0.58 * sc, "sandstone_dark", tmp, rot=math.pi / 8, bevel=0.02)
    for k in range(8):
        th = math.pi / 8 + k * (math.pi / 4)
        rr = 1.52 * sc
        lathe(ctx, f"{name}_col_{k}", [
            (0.0, 0.58 * sc), (0.22 * sc, 0.58 * sc), (0.16 * sc, 0.92 * sc),
            (0.14 * sc, 2.55 * sc), (0.24 * sc, 2.85 * sc), (0.0, 2.90 * sc)
        ], "sandstone_carved", tmp, segments=10, location=(rr * math.cos(th), rr * math.sin(th), 0.0))
    prism(ctx, f"{name}_chhajja", 8, 2.28 * sc, 2.88 * sc, 3.22 * sc, "sandstone_gold", tmp, r_top=1.88 * sc, rot=math.pi / 8, bevel=0.02)
    lathe(ctx, f"{name}_dome", [
        (0.0, 3.20 * sc), (1.68 * sc, 3.22 * sc), (1.72 * sc, 3.65 * sc),
        (1.48 * sc, 4.25 * sc), (0.95 * sc, 4.78 * sc), (0.35 * sc, 5.08 * sc), (0.0, 5.15 * sc)
    ], "sandstone_gold", tmp, segments=20)
    lathe(ctx, f"{name}_finial", [
        (0.0, 5.12 * sc), (0.26 * sc, 5.15 * sc), (0.16 * sc, 5.38 * sc), (0.22 * sc, 5.55 * sc), (0.0, 5.85 * sc)
    ], "gold_finial", tmp, segments=14)
    return _join_children_to_single_mesh(ctx, tmp, name)


def build_mandapa_template(ctx: Ctx, name: str = "MM_tpl_mandapa") -> bpy.types.Object:
    """Fallback CPU: Tiền đường Mandapa phóng đại ~1,35× (9,7 × 8,6 × 10,0 m), cửa hướng -Y."""
    tmp = group(ctx, f"{name}_tmp", None)
    sc = 1.35
    box(ctx, f"{name}_plinth", (0.0, 0.0, 0.48 * sc), (7.2 * sc, 6.4 * sc, 0.96 * sc), "sandstone_dark", tmp, bevel=0.03)
    box(ctx, f"{name}_front_step", (0.0, -3.55 * sc, 0.26 * sc), (2.8 * sc, 0.85 * sc, 0.52 * sc), "sandstone_carved", tmp, bevel=0.02)
    box(ctx, f"{name}_cella_back", (0.0, 0.85 * sc, 2.35 * sc), (5.4 * sc, 3.8 * sc, 2.80 * sc), "sandstone_gold", tmp, bevel=0.03)
    box(ctx, f"{name}_door_void", (0.0, -1.08 * sc, 2.15 * sc), (1.65 * sc, 0.22 * sc, 2.25 * sc), "sandstone_dark", tmp, bevel=0.01)

    col_xy = [
        (-2.8 * sc, -2.5 * sc), (-1.1 * sc, -2.5 * sc), (1.1 * sc, -2.5 * sc), (2.8 * sc, -2.5 * sc),
        (-2.8 * sc, -0.6 * sc), (2.8 * sc, -0.6 * sc), (-2.8 * sc, 1.4 * sc), (2.8 * sc, 1.4 * sc),
    ]
    for idx, (cx, cy) in enumerate(col_xy):
        lathe(ctx, f"{name}_pillar_{idx}", [
            (0.0, 0.96 * sc), (0.34 * sc, 0.96 * sc), (0.25 * sc, 1.35 * sc),
            (0.22 * sc, 3.25 * sc), (0.36 * sc, 3.65 * sc), (0.0, 3.72 * sc)
        ], "sandstone_carved", tmp, segments=12, location=(cx, cy, 0.0))

    box(ctx, f"{name}_eave", (0.0, 0.0, 3.92 * sc), (7.8 * sc, 7.0 * sc, 0.42 * sc), "sandstone_carved", tmp, bevel=0.03)
    for st in range(6):
        f = st / 5.0
        w = 6.8 * sc * (1.0 - 0.68 * f)
        d = 6.0 * sc * (1.0 - 0.68 * f)
        zz = (4.30 + st * 0.40) * sc
        box(ctx, f"{name}_phamsana_{st}", (0.0, 0.0, zz), (w, d, 0.36 * sc), "sandstone_gold", tmp, bevel=0.02)
    lathe(ctx, f"{name}_kalasha", [
        (0.0, 6.52 * sc), (0.68 * sc, 6.55 * sc), (0.38 * sc, 6.85 * sc), (0.45 * sc, 7.08 * sc), (0.0, 7.45 * sc)
    ], "gold_finial", tmp, segments=16)
    return _join_children_to_single_mesh(ctx, tmp, name)


def build_ribbed_amalaka_dome(
    ctx: Ctx, name: str, center_xyz: tuple[float, float, float], radius: float, parent: bpy.types.Object
) -> bpy.types.Object:
    """Vòm tròn khía múi amalaka sa thạch vàng + chóp kalasha (5 vòm theo danh mục E4-B.2)."""
    cx, cy, cz = center_xyz
    bm = bmesh.new()
    n_u, n_v = 24, 10
    rings = []
    for iv in range(n_v + 1):
        phi = (iv / n_v) * (math.pi * 0.5)
        rr_base = radius * math.cos(phi)
        zz = radius * 0.84 * math.sin(phi)
        if rr_base < 1e-4:
            rings.append([bm.verts.new((0.0, 0.0, zz))])
        else:
            row = []
            for iu in range(n_u):
                ang = 2.0 * math.pi * iu / n_u
                rib = 1.0 + 0.06 * math.cos(12.0 * ang) * math.sin(phi)
                row.append(bm.verts.new((rr_base * rib * math.cos(ang), rr_base * rib * math.sin(ang), zz)))
            rings.append(row)
    for a, b in zip(rings, rings[1:]):
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            if len(b) == 1:
                bm.faces.new([a[iu], b[0], a[iun]])
            else:
                bm.faces.new([a[iu], b[iu], b[iun], a[iun]])
    bm.faces.new(list(reversed(rings[0])))
    dome = _finish(ctx, bm, name, "sandstone_gold", parent, uv_scale=0.42, smooth=True, location=(cx, cy, cz))
    lathe(ctx, f"{name}_finial", [
        (0.0, 0.0), (0.22 * radius, 0.02), (0.14 * radius, 0.22 * radius), (0.0, 0.52 * radius)
    ], "gold_finial", parent, segments=12, location=(cx, cy, cz + radius * 0.82))
    return dome


# ---------------- Địa hình Quần Phong Tuyết Sơn Meru (Real: ~65% Tuyết Trắng Gồ Ghề / Mech: Vách Thép Bạc Đa Diện Sắc Cạnh) ----------------

def _ridge_pyramid(x: float, y: float, px: float, py: float, top_z: float, rx: float, ry: float, star_ribs: int = 5, seed: float = 0.0) -> float:
    """Chóp núi kim tự tháp sống cạnh sắc (không tròn trơn như Gaussian, không bị cắt phẳng đỉnh)."""
    dx = (x - px) / rx
    dy = (y - py) / ry
    ang = math.atan2(dy, dx)
    # Gân sống núi tỏa hình sao tạo hẻm băng & sống đá Himalaya sắc nét
    star = 1.0 - 0.19 * abs(math.cos(star_ribs * 0.5 * ang + seed)) - 0.08 * math.sin((star_ribs + 2) * ang - seed)
    dist = math.hypot(dx, dy) * max(0.62, star)
    if dist >= 1.25:
        return 0.0
    return max(0.0, top_z * ((1.0 - min(1.0, dist / 1.22)) ** 1.12))


def _meru_height(x: float, y: float, is_clockwork: bool) -> float:
    """Độ cao dãy núi Himalaya: toàn bộ đỉnh sườn núi thấp hơn Đại tháp Shikhara (72,2 m), không che mặt tiền cung điện!"""
    peaks = (
        # (px, py, top_z, rx, ry, ribs, seed)
        (REAR_PEAK_XY[0], REAR_PEAK_XY[1], 58.6, 15.2, 13.5, 5, 0.6),   # Đỉnh nhọn sau-trái (58,6 m << 72,2 m!)
        (12.2, 18.8, 51.5, 10.5, 9.2, 5, 1.1),                          # Đỉnh phụ sau-phải (phía sau cung điện, 51,5 m)
        (-1.5, 10.5, 45.6, 19.5, 15.8, 6, 1.4),                         # Khối bệ núi trung tâm đỡ Cung điện đỉnh
        (-20.2, 1.2, 43.5, 10.8, 11.2, 5, 2.2),                         # Sống núi nhọn vai trái-giữa (43,5 m)
        (-21.5, 14.5, 46.5, 9.5, 9.8, 4, 2.9),                          # Vai núi sau-trái
        (16.5, 11.2, 39.5, 11.2, 10.8, 5, 3.5),                         # Mỏm sườn phải-sau (39,5 m < Z_PALACE 45,2 m -> không che cung điện!)
        (18.8, -1.5, 33.8, 10.5, 10.2, 5, 4.1),                         # Mỏm đá sắc sườn phải-giữa (33,8 m)
        (20.5, -11.5, 20.8, 8.8, 8.8, 4, 4.8),                          # Mỏm vai phải-trước (20,8 m)
        (-14.8, -13.2, 29.8, 12.2, 10.8, 5, 5.4),                       # Vai núi đỡ cụm đền bậc trái (29,8 m)
        (12.8, -12.0, 18.2, 9.8, 9.2, 4, 6.0),                          # Vai núi đỡ miếu thấp trước-phải (18,2 m)
        (-1.5, -6.5, 33.5, 12.2, 10.2, 5, 6.7),                         # Sống núi đỡ cầu thang trung tâm
        (6.5, -18.5, 14.2, 10.2, 8.5, 4, 7.3),                          # Sống núi chân cầu thang
    )
    # Gộp mềm giữa đỉnh chính và các vai phụ để liên kết thành dãy núi liền mạch mà vẫn nhọn đỉnh
    vals = sorted((_ridge_pyramid(x, y, *pk) for pk in peaks), reverse=True)
    h = vals[0] + 0.24 * vals[1] + 0.10 * vals[2] + 3.2

    if is_clockwork:
        # Gân đa diện phẳng sắc cạnh (không tròn bầu)
        facet = 2.6 * abs(mb.fbm3(x * 0.09, y * 0.09, 0.9, seed=7.1)) - 1.2
        h += facet
    else:
        # Địa hình Himalaya nhiều tầng gờ băng & khe đá gồ ghề
        crag = (
            3.4 * mb.fbm3(x * 0.10, y * 0.10, 1.3, seed=7.1)
            + 1.6 * mb.fbm3(x * 0.22, y * 0.22, 2.7, seed=3.9)
            + 0.7 * mb.fbm3(x * 0.42, y * 0.42, 4.1, seed=1.7)
        )
        h += crag

    # San thềm đỡ Cung điện đỉnh (z = 44,6 m — thấp hơn Z_PALACE = 45,2 m để kè đá ôm chặt không nhô xuyên sàn)
    w_pal = max(0.0, min(1.0, 1.30 - max(abs(x - PALACE_CX) / 14.2, abs(y - PALACE_CY) / 10.8)))
    if w_pal > 0.0:
        h = h * (1.0 - w_pal) + 44.4 * w_pal

    if not is_clockwork:
        w_left = max(0.0, min(1.0, 1.30 - max(abs(x - LEFT_CX) / 7.8, abs(y - LEFT_CY) / 6.0)))
        if w_left > 0.0:
            h = h * (1.0 - w_left) + 29.2 * w_left
        w_shr = max(0.0, min(1.0, 1.30 - max(abs(x - SHRINE_CX) / 4.4, abs(y - SHRINE_CY) / 4.1)))
        if w_shr > 0.0:
            h = h * (1.0 - w_shr) + 17.4 * w_shr
    else:
        # Bản cơ khí: khoét thoáng 100% vùng giàn cắt kéo trái, vùng chồng đĩa xoay miếu phải, tủ kính trước & hốc 2 bánh răng sườn!
        in_left_lift = (x <= -6.4 and y <= -6.4)
        in_right_tt = (x >= 7.6 and y <= -5.8)
        in_front_prow = (x >= 13.5 and y <= -13.5) or (x - y >= 45.5)
        in_slope_gears = (-6.5 <= x <= 5.5 and -20.5 <= y <= -9.5)
        if in_left_lift or in_right_tt or in_front_prow:
            h = Z_CW_BOX_TOP
        elif in_slope_gears:
            h = min(h, 13.4)
        h = max(h, Z_CW_BOX_TOP)

    edge = max(abs(x), abs(y))
    if not is_clockwork and edge > 23.5:
        t_edge = min(1.0, (edge - 23.5) / 4.5)
        ledge = 3.8 + 2.4 * abs(math.sin(x * 0.28 + y * 0.21))
        h = h * (1.0 - 0.68 * t_edge) + ledge * (0.68 * t_edge)
    elif is_clockwork and edge > 25.0:
        t_edge = min(1.0, (edge - 25.0) / 2.2)
        h = h * (1.0 - 0.78 * t_edge) + Z_CW_BOX_TOP * (0.78 * t_edge)

    return max(2.0 if not is_clockwork else Z_CW_BOX_TOP, min(59.2, h))


def _add_snowy_crag_outcrops(ctx: Ctx, parent: bpy.types.Object):
    """Đắp 18 mỏm đá-tuyết gãy khúc sắc cạnh quanh sườn núi & chân tường kè ở Bản Thật (phủ ~65% tuyết trắng)."""
    crag_specs = (
        # (pos_xyz, size_xyz, seed)
        ((-14.2, 16.2, 42.0), (8.2, 7.6, 17.2), 1.1),     # Đỉnh nhọn Himalaya sau-trái (chạm ~59,2 m)
        ((-20.8, 12.5, 28.0), (7.6, 7.2, 17.5), 1.8),     # Sống răng cưa sau-trái
        ((-21.4, 1.2, 24.0), (7.8, 8.2, 18.5), 2.5),      # Mỏm nhọn vai trái-giữa
        ((-23.5, -7.5, 10.0), (6.5, 6.8, 16.0), 3.2),     # Vách đá dưới cụm đền trái
        ((-18.5, -22.2, 2.0), (7.4, 6.2, 13.5), 3.9),     # Gờ tuyết chân trái
        ((-9.2, -22.8, 2.0), (7.2, 5.8, 12.0), 4.6),      # Gờ đá tuyết trước-trái
        ((1.5, -23.2, 1.8), (6.8, 5.5, 9.8), 5.3),        # Mỏm đá cạnh chân cầu thang
        ((17.2, -21.5, 1.8), (7.2, 6.2, 10.5), 6.0),      # Mỏm tuyết góc trước-phải
        ((21.8, -12.5, 2.5), (6.8, 7.5, 17.5), 6.7),      # Sườn đá dưới miếu phải
        ((19.5, -2.5, 16.0), (8.2, 8.6, 19.5), 7.4),      # Mỏm nhọn sườn phải-giữa (~35,5 m)
        ((16.8, 10.2, 20.0), (8.6, 8.8, 21.0), 8.1),      # Mỏm nhọn sườn phải-sau (~41,0 m)
        ((22.5, 18.2, 4.0), (6.8, 7.2, 18.0), 8.8),       # Góc sau-phải
        ((5.5, 19.5, 18.0), (8.5, 7.2, 21.0), 9.5),       # Lưng núi sau cung điện
        ((-5.5, 20.5, 20.0), (8.8, 6.8, 23.0), 10.2),     # Sườn bắc
        ((6.8, -4.8, 24.0), (6.4, 6.2, 16.5), 10.9),      # Vách đá đỡ góc trước cung điện
        ((-9.5, -4.2, 26.0), (6.2, 5.8, 15.5), 11.6),     # Vách đá bên trái cầu thang trên
        ((3.5, -11.2, 14.0), (5.8, 5.4, 13.5), 12.3),     # Mỏm đá giữa 2 nhịp cầu thang
        ((-23.8, -18.5, 2.0), (5.8, 6.0, 11.5), 13.0),    # Mũi tuyết góc tây-nam
    )
    for idx, (pos, sz, sd) in enumerate(crag_specs):
        rk = mb.add_craggy_megalith(
            ctx.scene, f"MM_himalaya_crag_{idx}", (0.0, 0.0, 0.0), sz,
            ctx.mats["cliff_slate"], parent, taper_top=0.28, crag_amp=0.22, seed=sd,
        )
        rk.rotation_mode = "XYZ"
        rk.location = pos
        rk.rotation_euler = (0.0, 0.0, (sd * 0.85) % (2.0 * math.pi))
        rk.data.materials.append(ctx.mats["snow"])
        for p in rk.data.polygons:
            p.use_smooth = False
            n_crag = 0.20 * mb.fbm3(p.center.x * 0.35, p.center.y * 0.35, p.center.z * 0.30, seed=sd)
            if p.normal.z > 0.32 or (p.normal.z > 0.14 and p.center.z > sz[2] * 0.14 and (p.normal.z + n_crag) > 0.21):
                p.material_index = 1


def _add_clockwork_steel_shards(ctx: Ctx, parent: bpy.types.Object):
    """Đắp các mảng tinh thể vách thép bạc đa diện sắc cạnh thấp hơn đại tháp vàng (thay trụ xám trơn) ở Bản Cơ Khí."""
    shard_specs = (
        # (cx, cy, z0, z1, sides, r_bot, r_top, rot_z, tilt_xy, mat_key)
        (-13.8, 16.2, 7.6, 58.5, 5, 9.2, 0.35, 0.35, (0.05, 0.04), "silver_steel"),
        (-19.5, 11.5, 7.6, 47.0, 4, 7.4, 0.30, 0.82, (-0.06, 0.05), "steel_facet_mid"),
        (-20.5, 1.5, 7.6, 43.0, 5, 7.8, 0.35, 1.15, (0.04, -0.06), "silver_steel"),
        (-14.2, -3.5, 7.6, 36.5, 4, 6.2, 0.40, 0.55, (0.05, -0.04), "steel_facet_mid"),
        (15.8, 11.2, 7.6, 41.5, 5, 8.2, 0.35, 0.95, (-0.05, 0.04), "silver_steel"),
        (18.6, 0.5, 7.6, 36.5, 5, 7.8, 0.35, 0.25, (-0.06, -0.04), "steel_facet_mid"),
        (19.8, -6.5, 7.6, 28.5, 4, 6.4, 0.32, 1.35, (-0.04, 0.06), "silver_steel"),
        (13.2, -2.5, 7.6, 38.5, 5, 6.8, 0.40, 0.68, (0.03, -0.05), "silver_steel"),
        (7.5, -5.8, 7.6, 35.0, 4, 5.8, 0.45, 1.05, (0.05, 0.05), "steel_facet_mid"),
        (5.5, 18.5, 7.6, 44.0, 5, 7.6, 0.40, 0.42, (0.04, 0.06), "steel_facet_mid"),
        (-4.8, 19.2, 7.6, 48.0, 5, 8.0, 0.40, 1.22, (-0.04, 0.05), "silver_steel"),
        (21.5, 8.0, 7.6, 30.5, 4, 5.6, 0.30, 0.78, (-0.05, 0.03), "silver_steel"),
    )
    mat_alt = "steel_facet_mid" if "steel_facet_mid" in ctx.mats else "mountain_rock"
    for idx, (cx, cy, z0, z1, sides, rb, rt, rz, (tx, ty), mk) in enumerate(shard_specs):
        use_mat = mk if mk in ctx.mats else mat_alt
        sh = prism(ctx, f"CW_steel_peak_shard_{idx}", sides, rb, 0.0, z1 - z0, use_mat, parent, r_top=rt, rot=rz, bevel=0.02, uv=0.18)
        sh.location = (cx, cy, z0)
        sh.rotation_euler = (tx, ty, rz)
        for p in sh.data.polygons:
            p.use_smooth = False


def build_meru_mountain(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """
    Khối núi Meru 56×56 m (đỉnh núi sau z ≈ 58,8 m << đỉnh Shikhara chính z ≈ 72,2 m):
      - Bản thật: núi tuyết Himalaya gồ ghề phủ ~65% tuyết trắng sáng xen vách đá hoa cương xám sẫm gãy khúc.
      - Bản cơ khí: khối vách thép bạc đa diện sắc cạnh (origami low-poly, 2 sắc độ bạc tương phản).
    """
    g = group(ctx, "MM_mountain_grp", parent)
    n_grid = 22 if ctx.is_clockwork else 68
    z_skirt_bot = Z_CW_BOX_TOP if ctx.is_clockwork else Z_BASE_BOT
    half_ext = 26.8 if ctx.is_clockwork else MOUNT_HALF

    bm = bmesh.new()
    grid = []
    step = (2.0 * half_ext) / n_grid
    for iy in range(n_grid + 1):
        vy0 = -half_ext + (2.0 * half_ext) * (iy / n_grid)
        row = []
        for ix in range(n_grid + 1):
            vx0 = -half_ext + (2.0 * half_ext) * (ix / n_grid)
            vx, vy = vx0, vy0
            # Ở bản cơ khí, xê dịch bất đối xứng lưới bên trong để tạo mặt cắt tam giác đa diện lớn sắc cạnh (0 trụ tròn!)
            if ctx.is_clockwork and 0 < ix < n_grid and 0 < iy < n_grid:
                vx += 0.34 * step * math.sin(ix * 2.7 + iy * 1.9)
                vy += 0.34 * step * math.cos(ix * 1.8 - iy * 2.5)
            # Cắt vát góc mũi trước (+X, -Y) ở bản cơ khí khớp bệ bát giác vát góc
            if ctx.is_clockwork and (vx - vy > 45.2):
                excess = (vx - vy - 45.2) * 0.5
                vx -= excess
                vy += excess
            zz = _meru_height(vx, vy, ctx.is_clockwork)
            if math.hypot(vx - REAR_PEAK_XY[0], vy - REAR_PEAK_XY[1]) < 1.35:
                zz = max(zz, Z_REAR_PEAK)
            row.append(bm.verts.new((vx, vy, zz)))
        grid.append(row)

    for iy in range(n_grid):
        for ix in range(n_grid):
            v00 = grid[iy][ix]
            v10 = grid[iy][ix + 1]
            v11 = grid[iy + 1][ix + 1]
            v01 = grid[iy + 1][ix]
            if (ix * 3 + iy * 5) % 2 == 0:
                bm.faces.new([v00, v10, v11])
                bm.faces.new([v00, v11, v01])
            else:
                bm.faces.new([v00, v10, v01])
                bm.faces.new([v10, v11, v01])

    perim_top = (
        [grid[0][ix] for ix in range(n_grid)]
        + [grid[iy][n_grid] for iy in range(n_grid)]
        + [grid[n_grid][ix] for ix in range(n_grid, 0, -1)]
        + [grid[iy][0] for iy in range(n_grid, 0, -1)]
    )
    perim_bot = [bm.verts.new((v.co.x, v.co.y, z_skirt_bot)) for v in perim_top]
    m_per = len(perim_top)
    for k in range(m_per):
        kn = (k + 1) % m_per
        bm.faces.new([perim_bot[k], perim_bot[kn], perim_top[kn], perim_top[k]])
    bot_center = bm.verts.new((0.0, 0.0, z_skirt_bot))
    for k in range(m_per):
        kn = (k + 1) % m_per
        bm.faces.new([bot_center, perim_bot[kn], perim_bot[k]])

    mtn_ob = _finish(
        ctx, bm, "MM_meru_massif",
        "mountain_rock", g,
        uv_scale=0.10 if not ctx.is_clockwork else 0.16,
        smooth=False,
    )
    if not ctx.is_clockwork:
        mtn_ob.data.materials.append(ctx.mats["snow"])
        mtn_ob.data.materials.append(ctx.mats["cliff_slate"])
        snow_area = 0.0
        upper_area = 0.0
        for poly in mtn_ob.data.polygons:
            poly.use_smooth = False
            cx_p, cy_p, cz_p = poly.center.x, poly.center.y, poly.center.z
            is_cutaway_rim = (max(abs(cx_p), abs(cy_p)) > 27.65 and abs(poly.normal.z) < 0.25)
            if is_cutaway_rim:
                # Viền băng tuyết rủ sâu ở mép trên mặt cắt sa bàn, phía dưới là vách đá cắt sẫm
                poly.material_index = 1 if cz_p > 2.9 + 1.1 * math.sin(cx_p * 0.4 + cy_p * 0.4) else 2
            elif cz_p < 0.05 and poly.normal.z < -0.8:
                poly.material_index = 2
            else:
                drift = 0.22 * mb.fbm3(cx_p * 0.14, cy_p * 0.14, cz_p * 0.09, seed=9.3)
                alt_bonus = min(0.18, max(0.0, (cz_p - 10.0) * 0.004))
                # Trên sườn núi dốc Himalaya (normal.z ~ 0.15..0.38), phủ ~65-70% tuyết trắng sáng xen ~30-35% vách đá sẫm!
                is_snow = (poly.normal.z > 0.34) or (poly.normal.z > 0.11 and (poly.normal.z + drift + alt_bonus) > 0.22)
                poly.material_index = 1 if is_snow else (0 if poly.normal.x - poly.normal.y > 0.0 else 2)
                upper_area += poly.area
                if is_snow:
                    snow_area += poly.area
        print(f"[MERU-SNOW] upper_snow_ratio={snow_area / max(upper_area, 1e-4):.3f}")

        _add_snowy_crag_outcrops(ctx, g)
        box(ctx, "MM_SubBase", (0.0, 0.0, -0.32), (56.2, 56.2, 0.64), "cliff_slate", g, bevel=0.03, uv=0.20)
    else:
        # Bản cơ khí: phối 2 sắc thép bạc đa diện để từng mặt vát nổi bật ranh giới sáng/tối sắc lẹm
        if "steel_facet_mid" in ctx.mats:
            mtn_ob.data.materials.append(ctx.mats["steel_facet_mid"])
            for idx_p, poly in enumerate(mtn_ob.data.polygons):
                poly.use_smooth = False
                if poly.normal.z > 0.96 and poly.center.z <= Z_CW_BOX_TOP + 0.08:
                    poly.material_index = 1
                elif (poly.normal.x * 0.65 - poly.normal.y * 0.75) < 0.08 and (idx_p % 2 == 0):
                    poly.material_index = 1
        _add_clockwork_steel_shards(ctx, g)
    return g


# ---------------- Bệ Đền Tường Kè Giật Cấp Vững Chãi, Lan Can Chạm & Cầu Thang Chữ Chi Rộng 3,6 m ----------------

def _build_carved_platform(
    ctx: Ctx,
    name: str,
    cx: float,
    cy: float,
    z_top: float,
    width: float,
    depth: float,
    height: float,
    parent: bpy.types.Object,
    deep_buttress_h: float = 0.0,
) -> bpy.types.Object:
    """Bệ đá sa thạch vàng / đồng vàng chạm gờ giật cấp nhiều tầng + tường kè trụ bổ trụ ăn sâu vào sườn núi + lan can vedika."""
    g = group(ctx, f"{name}_grp", parent)
    box(ctx, f"{name}_core", (cx, cy, z_top - 0.5 * height), (width, depth, height), "sandstone_gold", g, bevel=0.04)
    box(ctx, f"{name}_molding_bot", (cx, cy, z_top - height + 0.42), (width + 0.75, depth + 0.75, 0.68), "sandstone_dark", g, bevel=0.03)
    box(ctx, f"{name}_molding_mid", (cx, cy, z_top - 0.5 * height), (width + 0.52, depth + 0.52, 0.48), "sandstone_carved", g, bevel=0.03)
    box(ctx, f"{name}_molding_top", (cx, cy, z_top - 0.26), (width + 0.68, depth + 0.68, 0.52), "sandstone_carved", g, bevel=0.03)

    # Tường kè giật cấp & trụ đá chạm ăn sâu vào vách núi phía dưới thềm đền (như trụ tháp góc phải dưới cung điện trong concept!)
    if deep_buttress_h > 0.5:
        n_steps_b = 3
        dh = deep_buttress_h / n_steps_b
        for sb in range(n_steps_b):
            z_b_top = z_top - height - sb * dh
            grow = 0.55 * (sb + 1)
            box(
                ctx, f"{name}_stepped_wall_{sb}",
                (cx, cy, z_b_top - 0.5 * dh),
                (width + grow, depth + grow, dh + 0.12),
                "sandstone_dark" if sb % 2 else "sandstone_gold", g, bevel=0.04,
            )
        # Các trụ bổ trụ dọc mặt tiền (-Y) và mặt phải (+X) ăn sâu xuống sườn núi
        n_pil_x = max(3, int(round(width / 5.5)))
        for ip in range(n_pil_x):
            px = cx - 0.46 * width + ip * (0.92 * width / max(1, n_pil_x - 1))
            box(
                ctx, f"{name}_front_pilaster_{ip}",
                (px, cy - 0.5 * depth - 0.25, z_top - 0.5 * (height + deep_buttress_h)),
                (1.25, 0.85, height + deep_buttress_h), "sandstone_carved", g, bevel=0.03,
            )
        n_pil_y = max(3, int(round(depth / 5.5)))
        for ip in range(n_pil_y):
            py = cy - 0.44 * depth + ip * (0.88 * depth / max(1, n_pil_y - 1))
            box(
                ctx, f"{name}_right_pilaster_{ip}",
                (cx + 0.5 * width + 0.25, py, z_top - 0.5 * (height + deep_buttress_h)),
                (0.85, 1.25, height + deep_buttress_h), "sandstone_carved", g, bevel=0.03,
            )

    # Lan can chạm vedika cao 1,05 m + trụ góc nổi bật quanh 4 cạnh (chừa lối vào giữa mặt trước -Y)
    par_h = 1.05
    par_z = z_top + 0.5 * par_h
    box(ctx, f"{name}_rail_N", (cx, cy + 0.5 * depth - 0.22, par_z), (width, 0.42, par_h), "sandstone_carved", g, bevel=0.02)
    box(ctx, f"{name}_rail_W", (cx - 0.5 * width + 0.22, cy, par_z), (0.42, depth, par_h), "sandstone_carved", g, bevel=0.02)
    box(ctx, f"{name}_rail_E", (cx + 0.5 * width - 0.22, cy, par_z), (0.42, depth, par_h), "sandstone_carved", g, bevel=0.02)
    gap_front = min(4.2, 0.36 * width)
    seg_w = max(1.4, 0.5 * (width - gap_front))
    box(ctx, f"{name}_rail_SL", (cx - 0.5 * width + 0.5 * seg_w, cy - 0.5 * depth + 0.22, par_z),
        (seg_w, 0.42, par_h), "sandstone_carved", g, bevel=0.02)
    box(ctx, f"{name}_rail_SR", (cx + 0.5 * width - 0.5 * seg_w, cy - 0.5 * depth + 0.22, par_z),
        (seg_w, 0.42, par_h), "sandstone_carved", g, bevel=0.02)

    for ic, (px_c, py_c) in enumerate((
        (cx - 0.5 * width + 0.28, cy - 0.5 * depth + 0.28),
        (cx + 0.5 * width - 0.28, cy - 0.5 * depth + 0.28),
        (cx - 0.5 * gap_front, cy - 0.5 * depth + 0.28),
        (cx + 0.5 * gap_front, cy - 0.5 * depth + 0.28),
        (cx + 0.5 * width - 0.28, cy + 0.5 * depth - 0.28),
    )):
        box(ctx, f"{name}_post_{ic}", (px_c, py_c, z_top + 0.72), (0.68, 0.68, 1.44), "sandstone_gold", g, bevel=0.02)
    return g


def _build_stair_flight(
    ctx: Ctx,
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    width: float,
    n_steps: int,
    parent: bpy.types.Object,
    subwall_drop: float = 3.8,
) -> bpy.types.Object:
    """Đoạn cầu thang đá/đồng rộng 3,6 m có bệ tường đỡ phía dưới (không lơ lửng) + 2 thành lan can chạm khắc & trụ đầu thang."""
    g = group(ctx, f"{name}_grp", parent)
    v0, v1 = Vector(p0), Vector(p1)
    horiz = Vector((v1.x - v0.x, v1.y - v0.y, 0.0))
    run_len = max(horiz.length, 0.1)
    yaw = math.atan2(horiz.y, horiz.x)
    dz_total = v1.z - v0.z

    bm = bmesh.new()
    step_dx = run_len / n_steps
    step_dz = dz_total / n_steps
    hw = 0.5 * width
    rot_z = Matrix.Rotation(yaw, 3, "Z")
    z_floor_min = (Z_CW_BOX_TOP + 0.06) if ctx.is_clockwork else 0.06
    for i in range(n_steps):
        x_a = i * step_dx
        x_b = (i + 1) * step_dx + 0.05
        z_top_i = (i + 1) * step_dz
        z_bot_i = max(z_floor_min - v0.z, min(z_top_i - 0.38, i * step_dz - subwall_drop))
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res["verts"]:
            lx = 0.5 * (x_a + x_b) + v.co.x * (x_b - x_a)
            ly = v.co.y * (2.0 * hw)
            lz = 0.5 * (z_bot_i + z_top_i) + v.co.z * (z_top_i - z_bot_i)
            v.co = v0 + (rot_z @ Vector((lx, ly, lz)))
    _finish(ctx, bm, f"{name}_steps", "stair_stone", g, uv_scale=0.35)

    slope_len = math.hypot(run_len, dz_total)
    pitch = -math.atan2(dz_total, run_len)
    mid = 0.5 * (v0 + v1) + Vector((0.0, 0.0, 0.58))
    perp = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        par = box(
            ctx, f"{name}_cheek_{tag}",
            tuple(mid + perp * (sgn * (hw + 0.24))),
            (slope_len + 0.45, 0.48, 1.18),
            "sandstone_carved", g, rot=(0.0, pitch, yaw), bevel=0.025,
        )
        par.rotation_mode = "XYZ"
        cap = box(
            ctx, f"{name}_railcap_{tag}",
            tuple(mid + Vector((0.0, 0.0, 0.64)) + perp * (sgn * (hw + 0.24))),
            (slope_len + 0.52, 0.60, 0.20),
            "sandstone_gold", g, rot=(0.0, pitch, yaw), bevel=0.02,
        )
        cap.rotation_mode = "XYZ"
        for ep_i, ep in enumerate((v0, v1)):
            box(
                ctx, f"{name}_newel_{tag}_{ep_i}",
                tuple(ep + Vector((0.0, 0.0, 0.78)) + perp * (sgn * (hw + 0.24))),
                (0.72, 0.72, 1.56), "sandstone_gold", g, bevel=0.02,
            )
    return g


def build_zigzag_staircase(ctx: Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """Cầu thang chữ chi 4 đoạn chuyển hướng vuông góc rõ nét + 3 chiếu nghỉ tường kè lớn dẫn từ chân núi -> miếu phải -> đền trái -> cung điện đỉnh."""
    g = group(ctx, "MM_zigzag_stairs_grp", parent)
    w = 3.35
    z_foot = 7.75 if ctx.is_clockwork else 3.60
    drop_low = 1.45 if ctx.is_clockwork else 4.80
    drop_bridge = 0.92 if ctx.is_clockwork else 4.50  # Cầu thang cơ khí dạng cầu dầm thoáng để lộ rõ 2 bánh răng lớn g_sp1, g_sp2 phía sau!

    # 3 chiếu nghỉ bề thế có trụ kè & lan can bao quanh (giữ đúng tên MM_stair_landing_0..2 cho test!)
    landings = (
        ("MM_stair_landing_0", (8.2, -24.4, 11.4), (5.0, 5.0, 3.6 if ctx.is_clockwork else 6.8)),
        ("MM_stair_landing_1", (9.2, -17.2, 18.0), (5.2, 5.2, 3.2 if ctx.is_clockwork else 6.8)),
        ("MM_stair_landing_2", (-7.0, -15.2, 30.0), (5.6, 5.6, 3.0 if ctx.is_clockwork else 7.6)),
    )
    for idx_l, (lname, (lx, ly, lz), (lw, ld, lh)) in enumerate(landings):
        box(ctx, lname, (lx, ly, lz - 0.5 * lh), (lw, ld, lh), "sandstone_carved", g, bevel=0.035)
        box(ctx, f"MM_stair_buttress_trim_{idx_l}", (lx, ly, lz - 0.22), (lw + 0.55, ld + 0.55, 0.44), "sandstone_gold", g, bevel=0.025)
        box(ctx, f"MM_stair_buttress_rail_{idx_l}", (lx, ly - 0.5 * ld + 0.22, lz + 0.52), (lw, 0.42, 1.04), "sandstone_carved", g, bevel=0.02)

    # 4 đoạn cầu thang chữ chi 90° trên góc nhìn isometric: Trái-Lên -> Phải-Lên -> Trái-Lên -> Phải-Lên!
    _build_stair_flight(ctx, "MM_stair_flight_0", (15.4, -25.2, z_foot), (8.8, -24.6, 11.4), w, 14, g, subwall_drop=drop_low)
    _build_stair_flight(ctx, "MM_stair_flight_1", (8.6, -23.6, 11.4), (9.2, -17.8, 18.0), w, 14, g, subwall_drop=drop_low)
    _build_stair_flight(ctx, "MM_stair_flight_2", (8.0, -17.6, 18.0), (-6.6, -16.4, 30.0), w, 24, g, subwall_drop=drop_bridge)
    _build_stair_flight(ctx, "MM_stair_flight_3", (-6.4, -13.8, 30.0), (-1.8, -3.8, Z_PALACE), w, 26, g, subwall_drop=drop_bridge)
    _build_stair_flight(ctx, "MM_stair_branch_shrine", (10.2, -16.8, 18.0), (12.8, -15.2, Z_LOWER_SHRINE), 2.8, 6, g, subwall_drop=1.5)
    return g


# ---------------- Lắp 3 Cụm Đền Phóng Đại ~1,35× (12 Shikhara, 8 Chhatri, 4 Mandapa, 5 Vòm Amalaka) ----------------

def build_all_temples(
    ctx: Ctx,
    parent_palace: bpy.types.Object,
    parent_left_cluster: bpy.types.Object,
    parent_lower_shrine: bpy.types.Object,
    parent_palace_crown: bpy.types.Object | None = None,
):
    """
    Dựng 3 cụm đền Vệ Đà phóng đại ~1,35× theo đúng danh mục E4-B.2 & phản hồi CMP #71:
      - 12 tháp Shikhara (`MM_shikhara_0..11`, trong đó `MM_shikhara_0` cao 23,4 m trên hậu cung 48,8 m -> đỉnh z = 72,2 m!)
      - 8 đình vòm Chhatri (`MM_chhatri_0..7`, mẫu cao 7,9 m rộng 5,3 m)
      - 4 tiền đường Mandapa (`MM_mandapa_0..3`, mẫu cao 10,0 m rộng 9,7 m)
      - 5 vòm tròn khía múi Amalaka (`MM_amalaka_dome_0..4`)
    Ở bản cơ khí, Cụm đền trái dựng ở cao độ cơ sở `z = 26,0 m` để vít me `ls_lift` nâng `+4,0 m` lên đúng `30,0 m`!
    """
    p_shikhara = find_sculpt_path(ctx, ("e4b_shikhara_tower", "shikhara"))
    p_chhatri = find_sculpt_path(ctx, ("e4b_chhatri_pavilion", "chhatri"))
    p_mandapa = find_sculpt_path(ctx, ("e4b_mandapa_porch", "mandapa"))

    tpl_shikhara = (
        import_sculpt(ctx, p_shikhara, "MM_src_shikhara", max_tris=20000, height=MAIN_SHIKHARA_H, width=MAIN_SHIKHARA_W)
        if p_shikhara is not None
        else build_shikhara_template(ctx, "MM_src_shikhara")
    )
    tpl_chhatri = (
        import_sculpt(ctx, p_chhatri, "MM_src_chhatri", max_tris=7000, height=7.9, width=5.3)
        if p_chhatri is not None
        else build_chhatri_template(ctx, "MM_src_chhatri")
    )
    tpl_mandapa = (
        import_sculpt(ctx, p_mandapa, "MM_src_mandapa", max_tris=15000, height=10.0, width=9.7)
        if p_mandapa is not None
        else build_mandapa_template(ctx, "MM_src_mandapa")
    )

    def _spawn(
        tpl: bpy.types.Object, inst_name: str, x: float, y: float, z: float,
        scale: float, rz: float, parent: bpy.types.Object, use_first: bool = False
    ) -> bpy.types.Object:
        if use_first:
            ob = tpl
        else:
            ob = tpl.copy()
            ob.data = tpl.data
            ctx.scene.collection.objects.link(ob)
        ob.name = inst_name
        ob.rotation_mode = "XYZ"
        ob.location = (x, y, z)
        ob.rotation_euler = (0.0, 0.0, rz)
        ob.scale = (scale, scale, scale)
        ob.parent = parent
        return ob

    # 1. CUNG ĐIỆN ĐỈNH (28,6 × 21,6 m tại z = 45,2 m, kè đá/đồng giật cấp sâu 14 m ăn chắc vào sườn núi + tháp trụ góc!)
    crown_parent = parent_palace_crown if parent_palace_crown is not None else parent_palace
    _build_carved_platform(
        ctx, "MM_palace_plinth", PALACE_CX, PALACE_CY, Z_PALACE, PALACE_W, PALACE_D,
        height=6.4, parent=parent_palace, deep_buttress_h=11.5 if not ctx.is_clockwork else 8.8,
    )
    # Tháp trụ góc trước-phải đặc trưng (nhô sâu xuống vách núi đúng 1:1 trong cả 2 ảnh concept!)
    box(ctx, "MM_palace_corner_bastion", (9.2, -1.8, Z_PALACE - 7.8), (6.2, 6.2, 15.6), "sandstone_carved", parent_palace, bevel=0.04)
    for bi in range(3):
        box(ctx, f"MM_palace_bastion_band_{bi}", (9.2, -1.8, Z_PALACE - 2.2 - bi * 4.4), (6.7, 6.7, 0.65), "sandstone_gold", parent_palace, bevel=0.03)

    # Bệ hậu cung nâng cao đến z = 48,8 m dưới Đại tháp Shikhara chính
    box(ctx, "MM_main_sanctum_podium", (-2.0, 10.6, 47.0), (15.8, 12.8, 3.60), "sandstone_carved", crown_parent, bevel=0.04)
    _build_stair_flight(ctx, "MM_palace_inner_stairs", (-2.0, -0.8, Z_PALACE), (-2.0, 2.8, 46.8), 3.8, 7, parent_palace, subwall_drop=1.5)

    # 2. CỤM ĐỀN BẬC TRÁI (15,2 × 11,4 m; z = 30 m bản thật có kè sâu 11 m, z = 26 m lúc hạ ở bản cơ khí trên giàn cắt kéo!)
    z_left = (Z_LEFT_CLUSTER - CW_LIFT_MM * 0.001) if ctx.is_clockwork else Z_LEFT_CLUSTER
    _build_carved_platform(
        ctx, "MM_left_cluster_plinth", LEFT_CX, LEFT_CY, z_left, LEFT_W, LEFT_D,
        height=2.0 if ctx.is_clockwork else 5.6,
        parent=parent_left_cluster,
        deep_buttress_h=0.0 if ctx.is_clockwork else 9.5,
    )

    # 3. MIẾU THẤP TRƯỚC-PHẢI (8,2 × 7,6 m tại z = 18,0 m; bản thật có kè đá sâu, bản cơ khí đặt trên chồng đĩa đồng xoay!)
    _build_carved_platform(
        ctx, "MM_lower_shrine_plinth", SHRINE_CX, SHRINE_CY, Z_LOWER_SHRINE, SHRINE_W, SHRINE_D,
        height=1.5 if ctx.is_clockwork else 4.6,
        parent=parent_lower_shrine,
        deep_buttress_h=0.0 if ctx.is_clockwork else 7.5,
    )

    # --- Đặt 12 Tháp Shikhara (`MM_shikhara_0..11`) phóng đại ~1,35× (rz = 0.0 hoặc +pi/2 hướng thẳng về tiền cảnh!) ---
    shikhara_specs = [
        # Cụm đỉnh (1 chính + 6 phụ = 7)
        (-2.0, 11.0, Z_MAIN_SANCTUM_TOP, 1.00, 0.0, crown_parent),          # #0: Đại tháp chính 23,4 m -> đỉnh z = 72,2 m!
        (-10.8, 11.4, Z_PALACE + 1.4, 0.72, 0.0, crown_parent),             # #1: Phụ lớn sau-trái
        (6.8, 11.4, Z_PALACE + 1.4, 0.72, math.pi * 0.5, crown_parent),     # #2: Phụ lớn sau-phải
        (-12.2, 4.6, Z_PALACE + 0.8, 0.62, 0.0, crown_parent),              # #3: Phụ giữa-trái
        (8.2, 4.6, Z_PALACE + 0.8, 0.62, math.pi * 0.5, crown_parent),      # #4: Phụ giữa-phải
        (-8.2, 8.2, Z_PALACE + 1.8, 0.58, 0.0, crown_parent),               # #5: Phụ kẹp nách trái
        (4.2, 8.2, Z_PALACE + 1.8, 0.58, math.pi * 0.5, crown_parent),      # #6: Phụ kẹp nách phải
        # Cụm đền bậc trái (4 shikhara lớn rõ nét = #7..#10)
        (LEFT_CX - 4.4, LEFT_CY + 2.8, z_left, 0.52, 0.0, parent_left_cluster),
        (LEFT_CX + 0.2, LEFT_CY + 3.0, z_left + 0.5, 0.60, 0.0, parent_left_cluster),
        (LEFT_CX - 4.6, LEFT_CY - 2.6, z_left, 0.44, 0.0, parent_left_cluster),
        (LEFT_CX + 4.6, LEFT_CY - 2.4, z_left, 0.48, math.pi * 0.5, parent_left_cluster),
        # Miếu thấp trước-phải (1 shikhara bề thế cao ~9,8 m = #11)
        (SHRINE_CX + 0.6, SHRINE_CY + 1.0, Z_LOWER_SHRINE, 0.42, 0.0, parent_lower_shrine),
    ]
    assert len(shikhara_specs) == 12
    for i, (x, y, z, sc, rz, par) in enumerate(shikhara_specs):
        _spawn(tpl_shikhara, f"MM_shikhara_{i}", x, y, z, sc, rz, par, use_first=(i == 0))

    # --- Đặt 8 Đình vòm Chhatri (`MM_chhatri_0..7`: 6 ở cung điện đỉnh + 2 ở cụm đền trái) ---
    chhatri_specs = [
        (-13.6, -1.2, Z_PALACE, 1.00, 0.0, parent_palace),
        (9.2, -1.8, Z_PALACE, 1.02, math.pi * 0.5, parent_palace),
        (9.6, 9.8, Z_PALACE, 0.92, math.pi * 0.5, parent_palace),
        (4.8, -1.2, Z_PALACE, 0.90, math.pi * 0.5, parent_palace),
        (-9.0, -1.2, Z_PALACE, 0.90, 0.0, parent_palace),
        (9.4, 3.6, Z_PALACE - 1.2, 0.95, math.pi * 0.5, parent_palace),
        (LEFT_CX + 4.8, LEFT_CY + 2.8, z_left, 0.78, math.pi * 0.5, parent_left_cluster),
        (LEFT_CX - 0.8, LEFT_CY - 3.2, z_left, 0.74, 0.0, parent_left_cluster),
    ]
    assert len(chhatri_specs) == 8
    for i, (x, y, z, sc, rz, par) in enumerate(chhatri_specs):
        _spawn(tpl_chhatri, f"MM_chhatri_{i}", x, y, z, sc, rz, par, use_first=(i == 0))

    # --- Đặt 4 Tiền đường Mandapa (`MM_mandapa_0..3`: 2 ở cung điện đỉnh + 1 ở cụm đền trái + 1 ở miếu phải) ---
    mandapa_specs = [
        (-2.0, 4.2, Z_PALACE + 0.8, 1.05, 0.0, parent_palace),
        (4.2, 2.2, Z_PALACE, 0.78, math.pi * 0.5, parent_palace),
        (LEFT_CX + 0.6, LEFT_CY - 0.4, z_left, 0.66, 0.0, parent_left_cluster),
        (SHRINE_CX - 0.8, SHRINE_CY - 1.2, Z_LOWER_SHRINE, 0.50, 0.0, parent_lower_shrine),
    ]
    assert len(mandapa_specs) == 4
    for i, (x, y, z, sc, rz, par) in enumerate(mandapa_specs):
        _spawn(tpl_mandapa, f"MM_mandapa_{i}", x, y, z, sc, rz, par, use_first=(i == 0))

    # --- Đặt 5 Vòm tròn khía múi Amalaka (`MM_amalaka_dome_0..4`) phóng đại ~1,35× ---
    dome_specs = [
        (2.4, 6.2, Z_PALACE + 4.4, 2.15, parent_palace),
        (6.8, 1.8, Z_PALACE + 3.8, 1.92, parent_palace),
        (-6.6, 2.4, Z_PALACE + 3.8, 1.92, parent_palace),
        (LEFT_CX - 2.0, LEFT_CY + 0.2, z_left + 3.2, 1.50, parent_left_cluster),
        (LEFT_CX + 2.6, LEFT_CY + 0.4, z_left + 3.0, 1.40, parent_left_cluster),
    ]
    for i, (dx, dy, dz, rad, par) in enumerate(dome_specs):
        box(ctx, f"MM_dome_drum_{i}", (dx, dy, dz - 1.55), (rad * 2.1, rad * 2.1, 3.10), "sandstone_carved", par, bevel=0.025)
        build_ribbed_amalaka_dome(ctx, f"MM_amalaka_dome_{i}", (dx, dy, dz), rad, par)
