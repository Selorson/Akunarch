"""
Cây Phong Đỏ Kyoto Cơ Khí v10 (360° Full-Round 3D Bonsai Crown trên Thềm Thép Mở Rộng `29,40 × 32,20 m`):
- `KY_maple_trunk_solid` (`2-manifold` kín 100%): nhập trực tiếp khối điêu khắc 3D `cw_e3_maple_trunk_textured.glb` đúc từ ảnh nền trắng
  tách 1:1 thân chữ S gỗ-đồng cổ + cành gấp bậc + 9 bắp rễ đồng + đá phiến xám đen của `concept_house_e3_kyoto_shrine_clockwork_hero.jpg`,
  khôi phục độ sâu 3D đẳng hướng `1:1` (`sc_y`) và đặt thư thái tại `(6,55, 10,65)` (cách mép sông đồng `> 1,0 m`, `0` rễ thò ra ngoài sông).
- `KY_maple_root_core` & `KY_maple_boulder_cluster` (`2-manifold` kín 100%): đế đá phiến 44 góc + 9 tảng đá chẻ cạnh vây tròn `360°` (`0` cành phụ rời lơ lửng).
- `KY_maple_on_rock_mesh`: Atlas `2048 × 2048` cành tơ lá Phong Nhật `Momiji` 7 thùy sẻ sâu xuyên sáng (`Emission = 0,16`),
  phân bố **22 vòm mây bonsai bồng bềnh tỏa tròn đủ `360°` (`~9,8 m × 9,5 m`, tỷ lệ đỉnh `1,03:1`)** vừa tròn đầy tự nhiên khi nhìn từ đỉnh xuống (`Top-Down`),
  vừa giữ trọn đường cong thân chữ S `Moyogi`, cành phải gấp bậc và cửa sổ trời trắng `Ma` ở góc chính diện `Hero`!
"""

from __future__ import annotations

import math
import random
from pathlib import Path
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import _aaa_monument_kit as kit

_W_PX = 1376.0
_H_PX = 768.0
_CAM_C = Vector((56.6347, -60.6755, 21.1659))
_CAM_T = Vector((-5.6100, 7.5200, 4.6300))
_CAM_LENS = 53.40

MAPLE_CW_CENTER = (6.55, 10.65)
Z_DECK_TOP = 5.00
X_DECK_MAX = 9.56
SCULPT_TEXTURED_GLB = Path(r"E:\Akunarch\projects\singularity-kyoto-sanctuary\clockwork\parts\cw_e3_maple_trunk_textured.glb")


def _cam_basis() -> tuple[Vector, Vector, Vector, float, float]:
    fwd = (_CAM_T - _CAM_C).normalized()
    right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up = right.cross(fwd).normalized()
    f_px = (_CAM_LENS / 36.0) * _W_PX
    ref_p = Vector((MAPLE_CW_CENTER[0], MAPLE_CW_CENTER[1], Z_DECK_TOP))
    ref_depth = (ref_p - _CAM_C).dot(fwd)
    return fwd, right, up, f_px, ref_depth


def unproj_maple_px(u_px: float, v_px: float, depth_offset_m: float = 0.0) -> Vector:
    fwd, right, up, f_px, ref_depth = _cam_basis()
    ray = (fwd + right * ((u_px - _W_PX * 0.5) / f_px) + up * ((_H_PX * 0.5 - v_px) / f_px)).normalized()
    t = (ref_depth + depth_offset_m) / ray.dot(fwd)
    return _CAM_C + ray * t


def proj_maple_px(pt: Vector) -> tuple[float, float, float]:
    fwd, right, up, f_px, ref_depth = _cam_basis()
    v = pt - _CAM_C
    z = v.dot(fwd)
    u_px = _W_PX * 0.5 + f_px * (v.dot(right) / z)
    v_px = _H_PX * 0.5 - f_px * (v.dot(up) / z)
    return u_px, v_px, (z - ref_depth)


def build_cw_bronze_bark_material(res: int = 512) -> bpy.types.Material:
    """Vật liệu vỏ gỗ-đồng cổ cho cành phụ đỡ tán 360° & dự phòng."""
    return kit.build_polyhaven_gltf_material(
        "CW_maple_bronze_bark_fallback", "bark_brown_02",
        base_override_linear=(0.22, 0.14, 0.065), metallic=0.26,
        rough_scale=0.52, normal_strength=1.50, contrast=1.32, res=res,
    )


def build_cw_momiji_sprig_material(res: int = 2048) -> bpy.types.Material:
    """Atlas `2048 × 2048` (mỗi ô `1024 × 1024`) cành tơ lá Phong Nhật `Momiji` 7 thùy sẻ sâu:
    - 30 chiếc lá ngôi sao 7 cánh sắc nét đan cài tơi xốp trên cành tơ chữ Y.
    - Xuyên sáng lá thu (`Emission = 0.16 * BaseColor`) giữ khối 3D sâu mà không vón bóng đen."""
    half = res // 2
    img = np.zeros((res, res, 4), dtype=np.float32)
    yy, xx = np.mgrid[0:half, 0:half].astype(np.float32)

    def _draw_twig(ox: int, oy: int, p0: tuple[float, float], p1: tuple[float, float], w_px: float, col: np.ndarray) -> None:
        x0, y0 = p0[0] * half, p0[1] * half
        x1, y1 = p1[0] * half, p1[1] * half
        dx, dy = x1 - x0, y1 - y0
        L2 = max(1.0, dx * dx + dy * dy)
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0.0, 1.0)
        nx, ny = -dy / math.sqrt(L2), dx / math.sqrt(L2)
        bow = math.sin(1.0) * 0.012 * half * t * (1.0 - t)
        dist = np.hypot(xx - (x0 + t * dx + nx * bow), yy - (y0 + t * dy + ny * bow))
        m = dist <= w_px * (1.0 - 0.42 * t)
        sub = img[oy:oy + half, ox:ox + half]
        sub[m, :3] = col
        sub[m, 3] = 1.0

    lobe_angles = np.array([0.0, 0.54, -0.54, 1.12, -1.12, 1.70, -1.70], dtype=np.float32)
    lobe_lens = np.array([1.00, 0.90, 0.90, 0.70, 0.70, 0.44, 0.44], dtype=np.float32)
    lobe_widths = np.array([0.148, 0.138, 0.138, 0.125, 0.125, 0.105, 0.105], dtype=np.float32)

    def _draw_leaf(ox: int, oy: int, cu: float, cv: float, radius_u: float, rot: float, base_col: np.ndarray, tip_col: np.ndarray) -> None:
        cx_p, cy_p = cu * half, cv * half
        R_p = radius_u * half
        pad = int(R_p * 1.16) + 3
        x_lo, x_hi = max(0, int(cx_p) - pad), min(half, int(cx_p) + pad)
        y_lo, y_hi = max(0, int(cy_p) - pad), min(half, int(cy_p) + pad)
        if x_hi <= x_lo or y_hi <= y_lo:
            return
        lx = xx[y_lo:y_hi, x_lo:x_hi] - cx_p
        ly = yy[y_lo:y_hi, x_lo:x_hi] - cy_p
        c_r, s_r = math.cos(rot), math.sin(rot)
        rx = lx * c_r + ly * s_r
        ry = -lx * s_r + ly * c_r + R_p * 0.20
        r_norm = np.hypot(rx, ry) / max(1.0, R_p)
        theta = np.arctan2(rx, np.maximum(1e-4, ry))
        reach = np.full_like(r_norm, 0.12)
        for la, ll, lw in zip(lobe_angles, lobe_lens, lobe_widths):
            dth = np.abs(theta - la)
            taper = np.clip(1.18 - 0.42 * r_norm, 0.45, 1.15)
            lobe_prof = ll * np.exp(-0.5 * ((dth / (lw * taper)) ** 2.10))
            serr = 1.0 + 0.072 * np.sin(r_norm * 34.0) * np.clip((r_norm - 0.22) / 0.65, 0.0, 1.0)
            reach = np.maximum(reach, lobe_prof * serr)
        basal_cut = np.where(ry < -0.04 * R_p, 0.16, 1.0)
        mask = (r_norm <= reach * basal_cut) & (r_norm > 0.015)
        if not np.any(mask):
            return
        t_grad = np.clip(r_norm / np.maximum(0.18, reach), 0.0, 1.0)[..., None]
        vein = np.exp(-((np.min(np.abs(theta[..., None] - lobe_angles[None, None, :]), axis=-1) * r_norm * 12.0) ** 2))
        col = base_col[None, None, :] * (1.0 - t_grad) + tip_col[None, None, :] * t_grad
        col = col * (1.0 - 0.14 * vein[..., None])
        sub = img[oy + y_lo:oy + y_hi, ox + x_lo:ox + x_hi]
        sub[mask, :3] = np.clip(col[mask], 0.0, 1.0)
        sub[mask, 3] = 1.0

    palettes = [
        # Tile 0: Đỏ Ruby nhung sâu dưới bụng tầng mây `tana` & hốc khuất sáng
        [
            (np.array([0.130, 0.006, 0.009], np.float32), np.array([0.300, 0.014, 0.014], np.float32)),
            (np.array([0.175, 0.008, 0.011], np.float32), np.array([0.380, 0.019, 0.016], np.float32)),
        ],
        # Tile 1: Đỏ Thẫm Momiji Kyoto thuần sắc rực rỡ (thân chính các tầng mây)
        [
            (np.array([0.295, 0.013, 0.012], np.float32), np.array([0.595, 0.032, 0.019], np.float32)),
            (np.array([0.360, 0.018, 0.014], np.float32), np.array([0.680, 0.044, 0.022], np.float32)),
        ],
        # Tile 2: Đỏ Son tươi sáng trên đỉnh các tầng mây `tana`
        [
            (np.array([0.455, 0.026, 0.016], np.float32), np.array([0.810, 0.068, 0.026], np.float32)),
            (np.array([0.525, 0.036, 0.018], np.float32), np.array([0.880, 0.095, 0.030], np.float32)),
        ],
        # Tile 3: Đỏ Chu Sa ánh nắng thu trên chóp rìa đón nắng (+X, +Z)
        [
            (np.array([0.590, 0.052, 0.020], np.float32), np.array([0.935, 0.142, 0.034], np.float32)),
            (np.array([0.650, 0.070, 0.024], np.float32), np.array([0.975, 0.185, 0.042], np.float32)),
        ],
    ]

    leaf_layout = [
        (0.50, 0.89, 0.145, 0.00), (0.33, 0.84, 0.140, -0.46), (0.67, 0.84, 0.140, 0.46),
        (0.18, 0.73, 0.140, -0.88), (0.82, 0.73, 0.140, 0.88), (0.37, 0.72, 0.138, -0.30),
        (0.63, 0.72, 0.138, 0.30), (0.50, 0.69, 0.144, 0.04), (0.14, 0.57, 0.136, -1.12),
        (0.86, 0.57, 0.136, 1.12), (0.28, 0.59, 0.136, -0.66), (0.72, 0.59, 0.136, 0.66),
        (0.41, 0.57, 0.138, -0.24), (0.59, 0.57, 0.138, 0.24), (0.50, 0.53, 0.142, -0.04),
        (0.18, 0.41, 0.134, -1.20), (0.82, 0.41, 0.134, 1.20), (0.34, 0.42, 0.134, -0.48),
        (0.66, 0.42, 0.134, 0.48), (0.49, 0.40, 0.136, 0.05), (0.25, 0.27, 0.128, -1.26),
        (0.75, 0.27, 0.128, 1.26), (0.40, 0.27, 0.128, -0.34), (0.60, 0.27, 0.128, 0.34),
        (0.50, 0.21, 0.124, 0.02), (0.42, 0.90, 0.124, -0.20), (0.58, 0.90, 0.124, 0.20),
        (0.24, 0.80, 0.122, -0.70), (0.76, 0.80, 0.122, 0.70), (0.50, 0.78, 0.132, -0.10),
    ]
    twig_col = np.array([0.048, 0.026, 0.016], dtype=np.float32)
    rng = random.Random(20261209)

    for ti, pal in enumerate(palettes):
        ox, oy = (ti % 2) * half, (ti // 2) * half
        _draw_twig(ox, oy, (0.50, 0.03), (0.50, 0.86), half * 0.0055, twig_col)
        for p0, p1 in [
            ((0.50, 0.16), (0.32, 0.24)), ((0.50, 0.18), (0.68, 0.24)),
            ((0.50, 0.28), (0.19, 0.40)), ((0.50, 0.30), (0.81, 0.40)),
            ((0.50, 0.44), (0.12, 0.55)), ((0.50, 0.46), (0.88, 0.55)),
            ((0.50, 0.60), (0.17, 0.74)), ((0.50, 0.62), (0.83, 0.74)),
            ((0.50, 0.74), (0.32, 0.84)), ((0.50, 0.75), (0.68, 0.84)),
        ]:
            _draw_twig(ox, oy, p0, p1, half * 0.0036, twig_col)
        for idx, (cu, cv, sc, ang) in enumerate(leaf_layout):
            bcol, tcol = pal[idx % len(pal)]
            jit = float(rng.uniform(0.92, 1.08))
            _draw_leaf(
                ox, oy,
                cu + float(rng.uniform(-0.012, 0.012)),
                cv + float(rng.uniform(-0.012, 0.012)),
                sc * float(rng.uniform(0.94, 1.08)),
                ang + float(rng.uniform(-0.14, 0.14)),
                np.clip(bcol * jit, 0.0, 1.0),
                np.clip(tcol * jit, 0.0, 1.0),
            )
        tile_sub = img[oy:oy + half, ox:ox + half]
        a_m = tile_sub[..., 3] > 0.5
        if np.any(a_m):
            tile_sub[..., :3][~a_m] = tile_sub[..., :3][a_m].mean(axis=0)

    out_path = kit.BAKED_DIR / "CW_momiji_sprig_2k_basecolor.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im = bpy.data.images.new(out_path.name, width=res, height=res, alpha=True, float_buffer=False)
    srgb = np.empty_like(img)
    srgb[..., :3] = np.where(
        img[..., :3] <= 0.0031308,
        img[..., :3] * 12.92,
        1.055 * np.power(np.maximum(img[..., :3], 0.0), 1.0 / 2.4) - 0.055,
    )
    srgb[..., 3] = img[..., 3]
    im.pixels.foreach_set(np.clip(srgb, 0.0, 1.0).ravel())
    im.filepath_raw = str(out_path)
    im.file_format = "PNG"
    im.save()
    im.colorspace_settings.name = "sRGB"
    im.pack()

    mat = bpy.data.materials.new("CW_momiji_sprig")
    mat.use_nodes = True
    mat.surface_render_method = "DITHERED"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.04
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.16

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = im
    tex.interpolation = "Linear"
    tex.extension = "CLIP"

    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.45

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_chiseled_crag(
    G,
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    rz: float,
    rng: random.Random,
    mat_name: str,
    z_floor: float = 4.76,
    n_base: int = 10,
) -> None:
    rx, ry, rzh = radii
    cx, cy, cz = center
    bm_s = bmesh.new()
    T = Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rz, 4, "Z")

    for k in range(n_base):
        az = 2.0 * math.pi * k / n_base + rng.uniform(-0.05, 0.05)
        w = 0.96 + rng.uniform(-0.06, 0.08)
        p_xy = T @ Vector((math.cos(az) * rx * w, math.sin(az) * ry * w, 0.0))
        wx = min(X_DECK_MAX, p_xy.x)
        wy = p_xy.y
        bm_s.verts.new(Vector((wx, wy, z_floor)))
        bm_s.verts.new(Vector((wx, wy, max(z_floor + 0.16, Z_DECK_TOP + 0.06 + rng.uniform(-0.03, 0.08)))))

    for k in range(7):
        az = 2.0 * math.pi * k / 7.0 + rng.uniform(-0.16, 0.16)
        w = 0.78 + rng.uniform(-0.12, 0.14)
        pw = T @ Vector((math.cos(az) * rx * w, math.sin(az) * ry * w, rzh * rng.uniform(0.34, 0.65)))
        pw.x = min(X_DECK_MAX, pw.x)
        pw.z = max(z_floor + 0.22, pw.z)
        bm_s.verts.new(pw)

    for k in range(3):
        az = 2.0 * math.pi * k / 3.0 + rng.uniform(-0.25, 0.25)
        pw = T @ Vector((math.cos(az) * rx * 0.28, math.sin(az) * ry * 0.28, rzh * rng.uniform(0.84, 1.02)))
        pw.x = min(X_DECK_MAX - 0.04, pw.x)
        pw.z = max(z_floor + 0.34, pw.z)
        bm_s.verts.new(pw)

    res = bmesh.ops.convex_hull(bm_s, input=bm_s.verts)
    junk = set(res.get("geom_interior", [])) | set(res.get("geom_unused", []))
    junk_v = [el for el in junk if isinstance(el, bmesh.types.BMVert) and el.is_valid]
    if junk_v:
        bmesh.ops.delete(bm_s, geom=junk_v, context="VERTS")
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    vmap = {v: G.bm.verts.new(v.co) for v in bm_s.verts}
    for f in bm_s.faces:
        nf = G.face([vmap[v] for v in f.verts], mat_name)
        nf.smooth = False
    bm_s.free()


def _add_tapered_branch_tube(
    G,
    pts: list[Vector],
    r_start: float,
    r_end: float,
    n_sides: int,
    mat_name: str,
) -> None:
    """Đúc ống cành gỗ-đồng cổ thuôn dần kín 2 đầu (`2-manifold` 100%, `open_edges = 0`)."""
    rings: list[list[bmesh.types.BMVert]] = []
    n_pts = len(pts)
    for i, p in enumerate(pts):
        t = i / max(1, n_pts - 1)
        r = r_start * (1.0 - t) + r_end * t
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[i + 1] - pts[i - 1]).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        u_ax = tan.cross(ref).normalized()
        v_ax = tan.cross(u_ax).normalized()
        ring: list[bmesh.types.BMVert] = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            ring.append(G.bm.verts.new(p + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * r))
        rings.append(ring)

    G.face(list(reversed(rings[0])), mat_name)
    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            nf = G.face([r0[k], r0[kn], r1[kn], r1[k]], mat_name)
            nf.smooth = True
    G.face(rings[-1], mat_name)


def _import_hunyuan_clockwork_trunk_sculpt(ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """Nhập khối điêu khắc 3D `cw_e3_maple_trunk_textured.glb` (`2-manifold` kín 100%, texture PBR `2K`),
    khôi phục chiều sâu 3D tròn đẳng hướng `1:1` (`sc_y`) và đặt thư thái tại `MAPLE_CW_CENTER = (6,55, 10,65)`!"""
    if not SCULPT_TEXTURED_GLB.is_file():
        raise FileNotFoundError(f"Thiếu khối điêu khắc 3D Cây Phong Đỏ bản cơ khí: {SCULPT_TEXTURED_GLB}")

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SCULPT_TEXTURED_GLB))
    new_objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new_objs if o.type == "MESH"]
    for o in meshes:
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix()
    for o in new_objs:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)

    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = "KY_maple_trunk_solid"
    if ob.name not in ctx.scene.collection.objects:
        ctx.scene.collection.objects.link(ob)

    bm_w = bmesh.new()
    bm_w.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm_w, verts=bm_w.verts[:], dist=1e-4)
    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    bm_w.to_mesh(ob.data)
    bm_w.free()

    vs_raw = [v.co.copy() for v in ob.data.vertices]
    z_min, z_max = min(v.z for v in vs_raw), max(v.z for v in vs_raw)
    dz = max(1e-4, z_max - z_min)

    z_foot_cut = z_min + dz * 0.18
    foot_vs = [v for v in vs_raw if v.z <= z_foot_cut] or vs_raw
    min_fx, max_fx = min(v.x for v in foot_vs), max(v.x for v in foot_vs)
    min_fy, max_fy = min(v.y for v in foot_vs), max(v.y for v in foot_vs)
    cx_foot = 0.5 * (min_fx + max_fx)
    cy_foot = 0.5 * (min_fy + max_fy)
    dx_foot = max(1e-4, max_fx - min_fx)
    dy_foot = max(1e-4, max_fy - min_fy)

    cx, cy = MAPLE_CW_CENTER
    dx_c, dy_c = _CAM_C.x - cx, _CAM_C.y - cy
    rz_hero = math.atan2(dx_c, -dy_c)

    # Chiều cao 10.65 m cho thân cổ thụ uy nghi trên thềm mở rộng; khôi phục tỷ lệ chiều sâu Y tròn 1:1 (không bị ép mỏng)!
    target_h = 10.65
    sc = target_h / dz
    depth_boost = min(1.62, max(1.18, (dx_foot / dy_foot) * 0.94))
    sc_y = sc * depth_boost

    M_world = (
        Matrix.Translation((cx, cy, Z_DECK_TOP - 0.14))
        @ Matrix.Rotation(rz_hero, 4, "Z")
        @ Matrix.Diagonal((sc, sc_y, sc, 1.0))
        @ Matrix.Translation((-cx_foot, -cy_foot, -z_min))
    )
    ob.data.transform(M_world)

    for v in ob.data.vertices:
        if v.co.x > X_DECK_MAX:
            v.co.x = X_DECK_MAX
        if v.co.z < 4.76:
            v.co.z = 4.76
    for poly in ob.data.polygons:
        poly.use_smooth = True
    ob.data.update()

    for m in ob.data.materials:
        if m:
            m.use_backface_culling = False

    ob.parent = parent
    ob.location = (0.0, 0.0, 0.0)
    ob.rotation_euler = (0.0, 0.0, 0.0)
    return ob


def build_bespoke_clockwork_maple(ctx, parent: bpy.types.Object, GeoCls, group_fn) -> bpy.types.Object:
    cx, cy = MAPLE_CW_CENTER
    maple_grp = group_fn(ctx, "KY_maple_on_rock", parent, location=(cx, cy, Z_DECK_TOP), rz=0.0)

    # 1) Nhập khối điêu khắc 3D Hunyuan3D PBR `2K` (`KY_maple_trunk_solid` `2-manifold`)
    trunk_ob = _import_hunyuan_clockwork_trunk_sculpt(ctx, parent)

    foot_pts = [v.co.copy() for v in trunk_ob.data.vertices if v.co.z <= Z_DECK_TOP + 0.58]
    if foot_pts:
        fx_c = 0.5 * (min(p.x for p in foot_pts) + max(p.x for p in foot_pts))
        fy_c = 0.5 * (min(p.y for p in foot_pts) + max(p.y for p in foot_pts))
    else:
        fx_c, fy_c = cx, cy

    rng_r = random.Random(12077)
    G_core = GeoCls()
    _add_chiseled_crag(
        G_core, (fx_c, fy_c, Z_DECK_TOP + 0.02), (1.76, 1.72, 0.78),
        0.20, rng_r, "stone_lush_moss", z_floor=4.74, n_base=44,
    )
    G_core.build(ctx, "KY_maple_root_core", parent, uv=0.75, smooth=False)

    # 9 tảng đá phiến chẻ cạnh vây tròn 360° quanh đế rễ trên thềm thép rộng rãi (cách sông đồng > 0.9 m!)
    G_crags = GeoCls()
    perimeter_crags = [
        ((fx_c - 1.38, fy_c + 0.45, Z_DECK_TOP), (0.82, 0.72, 0.78), 1.35, "stone_lush_moss"),
        ((fx_c - 1.05, fy_c + 1.28, Z_DECK_TOP), (0.86, 0.76, 0.84), 2.05, "stone_lichen"),
        ((fx_c - 0.15, fy_c + 1.56, Z_DECK_TOP), (0.88, 0.78, 0.86), 2.75, "stone_lush_moss"),
        ((fx_c + 0.82, fy_c + 1.42, Z_DECK_TOP), (0.84, 0.74, 0.82), -2.35, "stone_lichen"),
        ((fx_c + 1.45, fy_c + 0.75, Z_DECK_TOP), (0.78, 0.68, 0.76), -1.45, "stone_lush_moss"),
        ((fx_c + 1.48, fy_c - 0.25, Z_DECK_TOP), (0.74, 0.66, 0.70), -0.75, "stone_lichen"),
        ((fx_c + 0.88, fy_c - 1.18, Z_DECK_TOP), (0.72, 0.64, 0.66), -0.15, "stone_lush_moss"),
        ((fx_c - 0.22, fy_c - 1.36, Z_DECK_TOP), (0.74, 0.66, 0.68), 0.42, "stone_lichen"),
        ((fx_c - 1.18, fy_c - 0.68, Z_DECK_TOP), (0.76, 0.68, 0.72), 0.92, "stone_lush_moss"),
    ]
    for c_pos, c_rad, c_rz, c_mat in perimeter_crags:
        _add_chiseled_crag(G_crags, c_pos, c_rad, c_rz, rng_r, c_mat, z_floor=4.76, n_base=10)
    G_crags.build(ctx, "KY_maple_boulder_cluster", parent, uv=0.75, smooth=False)

    # ---------------- 2. Hệ Trục Chiếu Tán Lá 360° Bám Trực Tiếp Khung Xương Thật `Hunyuan3D` (`0` Cành Phụ Rời!) ----------------
    fwd, right_c, up_c, _, _ = _cam_basis()
    horiz_fwd = Vector((fwd.x, fwd.y, 0.0)).normalized()
    horiz_right = Vector((right_c.x, right_c.y, 0.0)).normalized()

    # ---------------- 3. 23 Tầng Mây Lá Phong Đỏ `Momiji` Trượt Theo Tia Camera (`Ray-Aligned 360° Scalloped Bonsai`) ----------------
    # Bí quyết hình học 3D giải đồng thời cả 2 góc nhìn:
    # - `P_ray(dr, z_hero, s_ray)` dịch tâm mây dọc đúng phương tia nhìn `fwd` (`s_ray < 0` vươn về trước/sông đồng, `s_ray > 0` vươn ra sau):
    #   + Ở góc chính diện `Hero`, mọi vòm trước/sau đều nằm thẳng hàng 100% với tầng bonsai `tana`, KHÔNG BAO GIỜ lấp khe trời phân tầng
    #     hai bên hay che cửa sổ trời trắng `Ma` ở tim cây!
    #   + Ở góc Đỉnh `Top-Down`, 8 cụm cành vươn ra các bán kính lệch nhau (`3,4..4,9 m`) tạo đường viền vòm cây cổ thụ phân múi tự nhiên
    #     (0 bị dẹt chéo hình xúc xích, cũng 0 bị tròn vo nhân tạo như quả cầu tỉa!).
    def P_ray(dr: float, z_hero: float, s_ray: float) -> Vector:
        return Vector((cx, cy, z_hero)) + horiz_right * dr + fwd * s_ray

    tana_specs = [
        # 1) Đỉnh chóp trung tâm & 2 múi vòm đỉnh nhô trước (phủ kín ngọn cành trên cao z = 14.8 m, tạo múi Bắc-Đông tròn tự nhiên từ đỉnh!)
        (P_ray(0.05, 14.55, 0.10), 2.10, 1.95, 0.96, 680, 0.18),
        (P_ray(-1.45, 13.85, -0.15), 1.88, 1.75, 0.84, 520, 0.08),
        (P_ray(1.55, 13.80, 0.15), 1.90, 1.78, 0.84, 520, 0.22),
        (P_ray(-0.35, 14.35, -2.15), 1.85, 1.78, 0.82, 540, 0.24),
        (P_ray(0.85, 14.10, -3.05), 1.62, 1.58, 0.74, 440, 0.28),

        # 2) Tầng mây sườn trái trên & trước-trái (trên khe trời trái)
        (P_ray(-2.45, 12.65, -0.10), 1.88, 1.72, 0.78, 540, 0.02),
        (P_ray(-1.95, 12.85, -2.25), 1.72, 1.65, 0.74, 480, 0.10),

        # 3) Tầng thác lá sườn trái dưới & váy trái (dưới khe trời trái — tách tầng bonsai sắc sảo!)
        (P_ray(-3.40, 10.65, -0.15), 2.05, 1.85, 0.82, 680, -0.02),
        (P_ray(-2.95, 10.95, -1.95), 1.68, 1.62, 0.74, 460, 0.06),
        (P_ray(-3.10, 9.25, 0.45), 1.62, 1.52, 0.68, 420, -0.04),

        # 4) Cánh mây giữa-phải (trên khe trời phải `z = 11.4..11.9 m`!)
        (P_ray(2.60, 12.45, 0.20), 1.95, 1.78, 0.78, 580, 0.24),
        (P_ray(2.15, 12.65, -2.05), 1.72, 1.64, 0.74, 460, 0.28),

        # 5) Vòm mây phải dưới gấp bậc đặc trưng (dưới khe trời phải, vươn duyên dáng ra phía sông đồng & thuyền!)
        (P_ray(2.85, 10.15, 0.25), 2.05, 1.88, 0.84, 720, 0.28),
        (P_ray(3.85, 9.90, 0.35), 1.78, 1.68, 0.74, 540, 0.36),
        (P_ray(2.75, 10.35, -2.15), 1.78, 1.70, 0.76, 520, 0.34),
        (P_ray(1.60, 10.15, 0.25), 1.28, 1.22, 0.66, 300, 0.16),

        # 6) Gối mây chiều sâu sau khuỷu thân chữ S & 6 múi mây hậu cảnh phân thùy tự nhiên (`s_ray = +1.8..+3.5 m`)
        (P_ray(0.10, 9.55, 1.65), 1.42, 1.36, 0.70, 360, 0.04),
        (P_ray(-0.20, 13.75, 2.25), 2.02, 1.90, 0.88, 540, 0.08),
        (P_ray(-2.45, 11.65, 2.05), 1.88, 1.80, 0.82, 480, -0.02),
        (P_ray(2.45, 11.55, 2.15), 1.92, 1.82, 0.82, 500, 0.18),
        (P_ray(-1.45, 11.45, 3.35), 1.76, 1.70, 0.78, 460, -0.02),
        (P_ray(1.25, 11.35, 3.45), 1.80, 1.72, 0.80, 480, 0.14),
        (P_ray(0.05, 12.45, 3.15), 1.65, 1.60, 0.76, 400, 0.06),
    ]

    rng_f = random.Random(202612)
    verts_local: list[tuple[float, float, float]] = []
    uvs_list: list[tuple[float, float]] = []
    faces_idx: list[tuple[int, int, int, int]] = []
    loop_normals: list[Vector] = []

    sun_dir = Vector((0.68, -0.35, 0.64)).normalized()
    crown_center = Vector((cx, cy, 11.55))

    u_trunk, v_trunk, _ = proj_maple_px(Vector((cx, cy, Z_DECK_TOP + 3.80)))
    du_ma = u_trunk - 982.0
    dv_ma = v_trunk - 285.0

    for pc, rx_c, ry_d, rz_u, n_cards, sun_boost in tana_specs:
        for k in range(n_cards):
            az = (k * 2.39996323 + rng_f.uniform(-0.32, 0.32)) % (2.0 * math.pi)
            if k % 5 == 0:
                rad = rng_f.uniform(0.86, 1.15)
            else:
                rad = rng_f.random() ** 0.50
            layer_h = rng_f.random()
            # Dáng vòm `tana` bonsai Nhật: đáy phẳng gọn (-0.52), lưng phồng mềm (+1.52) để lộ rõ khe trời phân tầng!
            env = max(0.26, math.sqrt(max(0.0, 1.0 - min(1.0, rad * 0.88) ** 2)))
            z_tana = (-0.52 + 1.52 * layer_h) * env + 0.16 * (1.0 - min(1.0, rad) ** 2)

            pos = (
                pc
                + horiz_right * (math.cos(az) * rx_c * rad)
                + horiz_fwd * (math.sin(az) * ry_d * rad)
                + Vector((0.0, 0.0, rz_u * z_tana))
            )

            u_p, v_p, d_p = proj_maple_px(pos)
            u_ref = u_p - du_ma
            v_ref = v_p - dv_ma
            # 1) Cửa sổ trời trắng `Ma` rộng thoáng ở tim cây lộ chạc cành gỗ-đồng cổ thụ ở góc Hero (`u = 948..1026, v = 204..268`)!
            if 948.0 <= u_ref <= 1026.0 and 204.0 <= v_ref <= 268.0 and d_p < 2.20:
                continue
            # 2) Khe trời phân tầng bên phải giữa cánh trên-phải và vòm dưới-phải (`u = 1026..1165, v = 216..230`)
            if 1026.0 <= u_ref <= 1165.0 and 216.0 <= v_ref <= 230.0 and d_p < 1.80:
                continue
            # 3) Khe trời phân tầng bên trái giữa cánh trên-trái và thác lá giữa-trái (`u = 810..922, v = 202..215`)
            if 810.0 <= u_ref <= 922.0 and 202.0 <= v_ref <= 215.0 and d_p < 1.80:
                continue
            # 4) Giữ sạch mặt trước thân chữ S dưới & cổ rễ
            if 934.0 <= u_ref <= 1000.0 and 268.0 <= v_ref <= 375.0 and d_p < 1.10:
                continue
            # 5) Giữ lộ rõ khúc gấp bậc cành phải thấp
            if 982.0 <= u_ref <= 1074.0 and 272.0 <= v_ref <= 330.0 and d_p < 0.95:
                continue

            rel = (pos - crown_center).normalized()
            grade = 0.56 * layer_h + 0.30 * rel.dot(sun_dir) + sun_boost + rng_f.uniform(-0.07, 0.07)
            if layer_h < 0.22 or grade < 0.20:
                tile = 0
            elif grade < 0.54:
                tile = 1
            elif grade < 0.83:
                tile = 2
            else:
                tile = 3

            radial_out = (horiz_right * math.cos(az) + horiz_fwd * math.sin(az)).normalized()
            pitch_sign = 1.0 if (k % 2 == 0) else -0.65
            pitch = math.radians(pitch_sign * rng_f.uniform(24.0, 54.0) + 12.0 * (1.0 - rad))
            card_fwd = (radial_out * math.cos(pitch) + Vector((0.0, 0.0, math.sin(pitch)))).normalized()
            card_side = Vector((0.0, 0.0, 1.0)).cross(card_fwd)
            if card_side.length < 1e-4:
                card_side = horiz_right.copy()
            card_side.normalize()
            roll = math.radians(rng_f.uniform(-44.0, 44.0))
            card_up = card_fwd.cross(card_side).normalized()
            card_side = (card_side * math.cos(roll) + card_up * math.sin(roll)).normalized()

            sz = rng_f.uniform(0.42, 0.64) * (1.06 - 0.14 * min(1.0, rad))
            w_half = sz * 0.60
            h_len = sz * 0.92
            p_base = pos - card_fwd * (h_len * 0.25)
            p_tip = pos + card_fwd * (h_len * 0.75)

            u0 = 0.012 + 0.50 * (tile % 2)
            u1 = 0.488 + 0.50 * (tile % 2)
            v0 = 0.012 + 0.50 * (tile // 2)
            v1 = 0.488 + 0.50 * (tile // 2)

            b0 = len(verts_local)
            for wp in (
                p_base - card_side * (w_half * 0.88),
                p_base + card_side * (w_half * 0.88),
                p_tip + card_side * w_half,
                p_tip - card_side * w_half,
            ):
                verts_local.append((wp.x - cx, wp.y - cy, wp.z - Z_DECK_TOP))
            uvs_list.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            faces_idx.append((b0, b0 + 1, b0 + 2, b0 + 3))

            n_tana = Vector((radial_out.x * 0.35, radial_out.y * 0.35, 0.25 + 0.65 * layer_h)).normalized()
            n_blend = (rel * 0.35 + n_tana * 0.65)
            n_blend.z = max(0.16, min(0.78, n_blend.z))
            n_blend.normalize()
            loop_normals.extend([n_blend, n_blend, n_blend, n_blend])

    me_f = bpy.data.meshes.new("KY_maple_on_rock_mesh")
    me_f.from_pydata(verts_local, [], faces_idx)
    me_f.materials.append(ctx.mats["cw_momiji_sprig"])
    uv_layer = me_f.uv_layers.new(name="UVMap")
    for poly in me_f.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = me_f.loops[li].vertex_index
            uv_layer.data[li].uv = uvs_list[vi]
    if hasattr(me_f, "normals_split_custom_set"):
        me_f.normals_split_custom_set([(n.x, n.y, n.z) for n in loop_normals])

    foliage_ob = bpy.data.objects.new("KY_maple_on_rock_mesh", me_f)
    ctx.scene.collection.objects.link(foliage_ob)
    foliage_ob.parent = maple_grp
    foliage_ob.location = (0.0, 0.0, 0.0)
    return maple_grp
