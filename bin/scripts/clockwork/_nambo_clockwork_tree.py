r"""
Đại Thụ Dầu Rái Bọc Giáp Đồng Cơ Khí Tán Tròn Đầy 360° (`_nambo_clockwork_tree.py` — Vòng v2 Sắc Sảo 1:1):
- Sửa triệt để các nhược điểm vòng v1:
  1) Thân & bạnh vè rễ: đúc thân gân guốc xẻ rãnh giáp đồng tán đinh dọc (bỏ kiểu đeo 5 vòng tròn bánh rán!),
     10 vè bạnh mỏng cao dạng cánh giáp đồng (`tall blade buttresses`) mọc từ thân `z = 6,8 m` xòe cong uốn chữ S rộng ra bờ ghềnh – mép suối,
     cùng đinh tán đồng nổi dọc sống giáp và 0 hở gầm `360°`.
  2) Tán lá Dầu Rái phân cụm tự nhiên (`Ma`): tăng độ đậm xanh lục bảo nhiệt đới, tách rõ từng chùm lá trên đầu cành
     (không phủ kín thành cục bông súp-lơ tròn!) để lộ nguyên bộ khung xương đại cành giáp đồng và 6 bánh răng hoa thị,
     đồng thời vẫn giữ mặt bằng tròn đầy `360°` (`canopy_xy_aspect ∈ [0,84..1,18]`) khi nhìn từ `OVERHEAD 90°`!
"""

from __future__ import annotations

import math
import random
import bmesh
import bpy
import numpy as np
from mathutils import Vector

import _aaa_monument_kit as kit
import singularity_nam_bo_forest_real_layout as lay

_W_PX = 1376.0
_H_PX = 768.0
_CAM_C = Vector((131.6019, -186.9947, 78.9608))
_CAM_T = Vector((3.2520, -4.6199, 7.5994))
_CAM_LENS = 132.260

TREE_XY = (-4.55, -1.80)


def _cam_basis() -> tuple[Vector, Vector, Vector, float, float]:
    fwd = (_CAM_T - _CAM_C).normalized()
    right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up = right.cross(fwd).normalized()
    f_px = (_CAM_LENS / 36.0) * _W_PX
    ref_p = Vector((TREE_XY[0], TREE_XY[1], 1.15))
    ref_depth = (ref_p - _CAM_C).dot(fwd)
    return fwd, right, up, f_px, ref_depth


def proj_tree_px(pt: Vector) -> tuple[float, float, float]:
    fwd, right, up, f_px, ref_depth = _cam_basis()
    v = pt - _CAM_C
    z = v.dot(fwd)
    u_px = _W_PX * 0.5 + f_px * (v.dot(right) / z)
    v_px = _H_PX * 0.5 - f_px * (v.dot(up) / z)
    return u_px, v_px, (z - ref_depth)


def build_dau_rai_foliage_sprig_material(res: int = 2048) -> bpy.types.Material:
    """Atlas `2048 × 2048` cành tơ lá Dầu Rái xanh rừng già đậm sâu gân vàng lục (khớp tông lá đậm của `concept_house_e2_nambo_wild_cavern_clockwork_hero.jpg`)."""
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
        bow = 0.014 * half * t * (1.0 - t)
        dist = np.hypot(xx - (x0 + t * dx + nx * bow), yy - (y0 + t * dy + ny * bow))
        m = dist <= w_px * (1.0 - 0.42 * t)
        sub = img[oy:oy + half, ox:ox + half]
        sub[m, :3] = col
        sub[m, 3] = 1.0

    def _draw_dipterocarpus_leaf(
        ox: int, oy: int, cu: float, cv: float, len_u: float, rot: float, base_col: np.ndarray, tip_col: np.ndarray
    ) -> None:
        cx_p, cy_p = cu * half, cv * half
        L_p = len_u * half
        W_p = L_p * 0.44
        pad = int(L_p * 0.72) + 4
        x_lo, x_hi = max(0, int(cx_p) - pad), min(half, int(cx_p) + pad)
        y_lo, y_hi = max(0, int(cy_p) - pad), min(half, int(cy_p) + pad)
        if x_hi <= x_lo or y_hi <= y_lo:
            return
        lx = xx[y_lo:y_hi, x_lo:x_hi] - cx_p
        ly = yy[y_lo:y_hi, x_lo:x_hi] - cy_p
        c_r, s_r = math.cos(rot), math.sin(rot)
        rx = lx * c_r + ly * s_r
        ry = -lx * s_r + ly * c_r + L_p * 0.42

        t_l = ry / max(1.0, L_p)
        prof = np.maximum(0.0, np.sin(np.clip(t_l, 0.0, 1.0) * math.pi)) ** 0.78 * (1.0 - 0.25 * np.clip(t_l, 0.0, 1.0) ** 1.6)
        wave = 1.0 + 0.045 * np.sin(t_l * 16.0)
        half_w = W_p * 0.5 * prof * wave
        mask = (t_l > 0.01) & (t_l < 0.99) & (np.abs(rx) <= half_w)
        if not np.any(mask):
            return

        u_side = np.abs(rx) / np.maximum(1.0, half_w)
        midrib = np.exp(-((rx / (W_p * 0.045 + 0.5)) ** 2))
        pinnate = np.exp(-(((np.sin((t_l - 0.36 * u_side) * 26.0)) / 0.20) ** 2)) * (1.0 - u_side * 0.45)
        vein = np.clip(0.65 * midrib + 0.32 * pinnate, 0.0, 1.0)

        t_grad = np.clip(0.65 * t_l + 0.35 * u_side, 0.0, 1.0)[..., None]
        col = base_col[None, None, :] * (1.0 - t_grad) + tip_col[None, None, :] * t_grad
        vein_col = np.clip(tip_col * 1.25 + np.array([0.03, 0.06, 0.01], np.float32), 0.0, 1.0)
        col = col * (1.0 - 0.35 * vein[..., None]) + vein_col[None, None, :] * (0.35 * vein[..., None])

        sub = img[oy + y_lo:oy + y_hi, ox + x_lo:ox + x_hi]
        sub[mask, :3] = np.clip(col[mask], 0.0, 1.0)
        sub[mask, 3] = 1.0

    # Bảng màu xanh rừng nhiệt đới đậm sâu (tránh xanh cốm nhạt như v1!):
    palettes = [
        [
            (np.array([0.008, 0.048, 0.016], np.float32), np.array([0.020, 0.105, 0.032], np.float32)),
            (np.array([0.012, 0.062, 0.020], np.float32), np.array([0.028, 0.128, 0.038], np.float32)),
        ],
        [
            (np.array([0.016, 0.092, 0.024], np.float32), np.array([0.042, 0.195, 0.048], np.float32)),
            (np.array([0.022, 0.115, 0.028], np.float32), np.array([0.055, 0.230, 0.056], np.float32)),
        ],
        [
            (np.array([0.030, 0.145, 0.034], np.float32), np.array([0.082, 0.295, 0.068], np.float32)),
            (np.array([0.038, 0.172, 0.040], np.float32), np.array([0.105, 0.335, 0.078], np.float32)),
        ],
        [
            (np.array([0.048, 0.200, 0.042], np.float32), np.array([0.135, 0.395, 0.088], np.float32)),
            (np.array([0.060, 0.228, 0.048], np.float32), np.array([0.165, 0.435, 0.098], np.float32)),
        ],
    ]

    leaf_layout = [
        (0.50, 0.88, 0.23,  0.00), (0.33, 0.83, 0.22, -0.52), (0.67, 0.83, 0.22,  0.52),
        (0.19, 0.72, 0.22, -0.92), (0.81, 0.72, 0.22,  0.92), (0.38, 0.71, 0.21, -0.32),
        (0.62, 0.71, 0.21,  0.32), (0.50, 0.68, 0.23,  0.05), (0.15, 0.56, 0.21, -1.14),
        (0.85, 0.56, 0.21,  1.14), (0.29, 0.58, 0.21, -0.68), (0.71, 0.58, 0.21,  0.68),
        (0.42, 0.56, 0.21, -0.24), (0.58, 0.56, 0.21,  0.24), (0.50, 0.52, 0.22, -0.05),
        (0.19, 0.40, 0.20, -1.20), (0.81, 0.40, 0.20,  1.20), (0.35, 0.41, 0.20, -0.48),
        (0.65, 0.41, 0.20,  0.48), (0.50, 0.39, 0.21,  0.04), (0.26, 0.26, 0.19, -1.25),
        (0.74, 0.26, 0.19,  1.25), (0.41, 0.27, 0.19, -0.35), (0.59, 0.27, 0.19,  0.35),
    ]
    twig_col = np.array([0.14, 0.085, 0.038], dtype=np.float32)
    rng = random.Random(20261208)

    for ti, pal in enumerate(palettes):
        ox, oy = (ti % 2) * half, (ti // 2) * half
        _draw_twig(ox, oy, (0.50, 0.03), (0.50, 0.86), half * 0.0070, twig_col)
        for p0, p1 in [
            ((0.50, 0.16), (0.31, 0.25)), ((0.50, 0.18), (0.69, 0.25)),
            ((0.50, 0.29), (0.19, 0.41)), ((0.50, 0.31), (0.81, 0.41)),
            ((0.50, 0.44), (0.13, 0.56)), ((0.50, 0.46), (0.87, 0.56)),
            ((0.50, 0.60), (0.18, 0.74)), ((0.50, 0.62), (0.82, 0.74)),
            ((0.50, 0.74), (0.32, 0.84)), ((0.50, 0.75), (0.68, 0.84)),
        ]:
            _draw_twig(ox, oy, p0, p1, half * 0.0046, twig_col)
        for idx, (cu, cv, sc, ang) in enumerate(leaf_layout):
            bcol, tcol = pal[idx % len(pal)]
            jit = float(rng.uniform(0.92, 1.08))
            _draw_dipterocarpus_leaf(
                ox, oy,
                cu + float(rng.uniform(-0.012, 0.012)),
                cv + float(rng.uniform(-0.012, 0.012)),
                sc * float(rng.uniform(0.94, 1.08)),
                ang + float(rng.uniform(-0.12, 0.12)),
                np.clip(bcol * jit, 0.0, 1.0),
                np.clip(tcol * jit, 0.0, 1.0),
            )
        tile_sub = img[oy:oy + half, ox:ox + half]
        a_m = tile_sub[..., 3] > 0.5
        if np.any(a_m):
            tile_sub[..., :3][~a_m] = tile_sub[..., :3][a_m].mean(axis=0)

    out_path = kit.BAKED_DIR / "CW_dau_rai_sprig_2k_basecolor.png"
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

    mat = bpy.data.materials.new("CW_dau_rai_sprig")
    mat.use_nodes = True
    mat.surface_render_method = "DITHERED"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.76
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.14

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = im
    tex.interpolation = "Linear"
    tex.extension = "CLIP"

    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.44

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_closed_tapered_tube(
    bm: bmesh.types.BMesh,
    pts: list[Vector],
    radii: list[float],
    n_seg: int,
    mat_idx_fn,
    flute_amp: float = 0.0,
    flute_n: int = 8,
    aspect_side: float = 1.0,
) -> None:
    """Đúc ống/lưỡi vè giáp đa giác kín `2-manifold` (`open_edges == 0`).
    `aspect_side < 1.0` tạo tiết diện cánh bạnh vè mỏng cao (`tall buttress fin`) đúng dáng rễ Dầu Rái!"""
    rings = []
    n_pts = len(pts)
    prev_side = Vector((1.0, 0.0, 0.0))
    for i, (p, r) in enumerate(zip(pts, radii)):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        # Ưu tiên giữ `side` nằm ngang để bạnh vè đứng thẳng sắc nét
        horiz_s = Vector((0.0, 0.0, 1.0)).cross(tang)
        if horiz_s.length > 1e-3:
            side = horiz_s.normalized()
        else:
            side = prev_side - tang * prev_side.dot(tang)
            if side.length < 1e-4:
                side = tang.cross(Vector((1.0, 0.0, 0.0)))
            side.normalize()
        prev_side = side
        bnrm = tang.cross(side).normalized()

        ring_v = []
        for k in range(n_seg):
            th = math.tau * k / n_seg
            fl = 1.0 + flute_amp * math.cos(flute_n * th)
            rv = r * fl
            ring_v.append(bm.verts.new(p + side * (math.cos(th) * rv * aspect_side) + bnrm * (math.sin(th) * rv)))
        rings.append(ring_v)

    for i in range(n_pts - 1):
        m_idx = mat_idx_fn(i / max(1, n_pts - 1))
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            f.material_index = m_idx

    t0 = (pts[1] - pts[0]).normalized()
    t1 = (pts[-1] - pts[-2]).normalized()
    v_bot = bm.verts.new(pts[0] - t0 * (radii[0] * 0.25))
    v_top = bm.verts.new(pts[-1] + t1 * (radii[-1] * 0.35))
    m0 = mat_idx_fn(0.0)
    m1 = mat_idx_fn(1.0)
    for k in range(n_seg):
        k2 = (k + 1) % n_seg
        fb = bm.faces.new((rings[0][k2], rings[0][k], v_bot))
        fb.material_index = m0
        ft = bm.faces.new((rings[-1][k], rings[-1][k2], v_top))
        ft.material_index = m1


def build_clockwork_dau_rai_tree_360(
    ctx,
    parent: bpy.types.Object,
    ground_fn,
) -> dict:
    tx, ty = TREE_XY
    gz_center = ground_fn(tx, ty)

    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.verify()

    # 1) Thân chính giáp đồng xẻ 12 múi tấm đứng tán đinh (`smooth=False` trên gờ tấm, bỏ vòng bánh rán nhân tạo!):
    trunk_pts = []
    trunk_rads = []
    for k in range(18):
        t = k / 17.0
        zz = (gz_center - 0.35) + t * (15.80 - (gz_center - 0.35))
        sway_x = 0.24 * math.sin(t * math.pi * 1.1)
        sway_y = -0.18 * math.sin(t * math.pi * 0.9)
        # Bệ gốc loe to uy nghi từ z < 6.5 m như ảnh crop c2!
        flare = 1.0 + 1.05 * ((1.0 - min(1.0, t / 0.42)) ** 2.0)
        plate_step = 1.03 if (k % 3 == 1) else 0.99
        rad = (1.34 * (1.0 - 0.44 * t) * flare) * plate_step
        trunk_pts.append(Vector((tx + sway_x, ty + sway_y, zz)))
        trunk_rads.append(rad)

    _add_closed_tapered_tube(
        bm,
        trunk_pts,
        trunk_rads,
        n_seg=16,
        mat_idx_fn=lambda t: 1 if (int(t * 9) % 3 == 1) else 0,
        flute_amp=0.11,
        flute_n=8,
    )

    # Đinh tán đồng nhỏ dọc các khe ghép tấm giáp thân cây (khối cầu nhỏ 2-manifold rời trong cùng mesh):
    for kz in range(2, 14):
        zz_r = gz_center + kz * 0.92
        rr_r = 1.32 * (1.0 - 0.44 * (kz / 16.0)) * (1.0 + 1.05 * ((1.0 - min(1.0, (kz / 16.0) / 0.42)) ** 2.0))
        for ka in range(8):
            ang_r = math.tau * ka / 8.0
            rp_c = Vector((tx + rr_r * 1.06 * math.cos(ang_r), ty + rr_r * 1.06 * math.sin(ang_r), zz_r))
            ret_rv = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.075)
            for vv in ret_rv["verts"]:
                vv.co = rp_c + vv.co
            bm.faces.ensure_lookup_table()
            for ff in bm.faces[-20:]:
                ff.material_index = 2

    # 2) 12 Cánh Bạnh Vè Rễ Giáp Đồng Mỏng Cao & Rễ Phụ Chẻ Đôi (`aspect_side = 0.36` tạo đúng cánh vè bạnh giáp đồng tán đinh như crop c2!):
    buttress_specs = [
        (-16.0,  6.85, 6.45, 0.72,  0.48),   # Đại vè giáp vươn dài ra sát chân thác cửa hang (crop c2 phải!)
        (-34.0,  6.35, 5.85, 0.66, -0.35),   # Cánh vè chẻ đôi thứ 2 hướng thác suối
        (-56.0,  5.75, 5.45, 0.62,  0.30),   # Cánh vè phải-trước
        (-82.0,  5.35, 5.25, 0.60, -0.26),   # Cánh vè chính diện
        (-106.0, 5.55, 5.45, 0.64,  0.32),   # Cánh vè trái-trước
        (-132.0, 5.85, 5.65, 0.66, -0.36),   # Đại vè trái vươn tới bụi môn tai voi
        (-158.0, 5.15, 4.95, 0.56,  0.24),   # Cánh vè sườn trái
        (+172.0, 4.55, 4.55, 0.52, -0.20),
        (+138.0, 4.45, 4.45, 0.52,  0.22),
        (+96.0,  4.35, 4.35, 0.52, -0.20),
        (+52.0,  4.45, 4.45, 0.52,  0.22),
        (+14.0,  4.85, 4.85, 0.56, -0.24),
    ]
    max_root_gap = -99.0
    for r_idx, (ang_deg, reach_m, h_attach, r_vert, curve_s) in enumerate(buttress_specs):
        ar = math.radians(ang_deg)
        d_xy = Vector((math.cos(ar), math.sin(ar)))
        s_xy = Vector((-d_xy.y, d_xy.x))
        r_pts = []
        r_rads = []
        n_st = 15
        for s_i in range(n_st):
            t = s_i / (n_st - 1)
            dist_r = 0.55 + t * (reach_m - 0.55)
            lat = curve_s * math.sin(t * math.pi * 1.45) * (t ** 0.72)
            wx = tx + d_xy.x * dist_r + s_xy.x * lat
            wy = ty + d_xy.y * dist_r + s_xy.y * lat
            if lay.stream_channel_sdf(wx, wy) < 0.22:
                wx = min(wx, 1.35)
            gz_h = ground_fn(wx, wy)
            # Cánh vè lõm cong hyperbol tự nhiên từ thân (z = h_attach) đáp thoai thoải ra bờ rồi cắm ngập -0.28 m!
            arch_z = (gz_h - 0.24) + (h_attach - (gz_h - 0.24)) * ((1.0 - t) ** 1.85)
            if s_i == n_st - 1:
                arch_z = gz_h - 0.28
                max_root_gap = max(max_root_gap, arch_z - gz_h)
            r_pts.append(Vector((wx, wy, arch_z)))
            r_rads.append(max(0.12, r_vert * (1.0 - 0.72 * (t ** 0.85))))

        _add_closed_tapered_tube(
            bm,
            r_pts,
            r_rads,
            n_seg=10,
            mat_idx_fn=lambda t, ri=r_idx: 2 if (int(t * 8 + ri) % 5 == 2) else (1 if ri % 2 == 0 else 0),
            flute_amp=0.06,
            flute_n=2,
            aspect_side=0.38,
        )

    # 3) 10 Đại Cành Đồng + 12 Nhánh Cấp 2 mọc liền trực tiếp từ đại cành (`0` cành ống giả lơ lửng!), vươn lộ rõ xương cành đồng giữa các khe lá `Ma`:
    bough_specs = [
        (10.80, -152.0, 6.85, 16.90, 0.62, 0.18,  0.55),
        (11.35,  -18.0, 6.65, 16.85, 0.60, 0.18, -0.52),
        (12.90, -116.0, 6.15, 19.35, 0.54, 0.16,  0.42),
        (13.20,  -54.0, 5.95, 19.55, 0.54, 0.16, -0.40),
        (14.55, -168.0, 5.55, 21.15, 0.48, 0.15,  0.35),
        (14.85,  +16.0, 5.65, 21.35, 0.48, 0.15, -0.35),
        (11.90, +145.0, 6.25, 18.25, 0.56, 0.17,  0.45),
        (12.25,  +78.0, 6.35, 18.45, 0.56, 0.17, -0.45),
        (15.25, +112.0, 4.95, 22.15, 0.45, 0.14,  0.30),
        (15.35,  -80.0, 3.25, 23.35, 0.48, 0.14,  0.22),
    ]
    for b_idx, (z_st, az_d, r_xy, z_en, r0, r1, bow) in enumerate(bough_specs):
        ar = math.radians(az_d)
        d_xy = Vector((math.cos(ar), math.sin(ar)))
        s_xy = Vector((-d_xy.y, d_xy.x))
        b_pts = []
        b_rads = []
        # Rút ngắn nhẹ đầu đại cành (`-0.55 m`) để ngọn cành nằm êm trong lòng vòm lá khi nhìn từ OVERHEAD 90°!
        r_xy_trim = max(2.2, r_xy - 0.55)
        for s_i in range(11):
            t = s_i / 10.0
            rr = r_xy_trim * (t ** 0.92)
            zz = z_st + (z_en - 0.45 - z_st) * (t ** 0.84) + 0.50 * math.sin(t * math.pi)
            lat = bow * math.sin(t * math.pi)
            b_pts.append(Vector((tx + d_xy.x * rr + s_xy.x * lat, ty + d_xy.y * rr + s_xy.y * lat, zz)))
            b_rads.append(r0 * (1.0 - t) + r1 * t)
        _add_closed_tapered_tube(
            bm, b_pts, b_rads, n_seg=10,
            mat_idx_fn=lambda t, bi=b_idx: 2 if (int(t * 5 + bi) % 4 == 2) else (1 if bi % 2 == 0 else 0),
        )
        p_fork = b_pts[5]
        ar_sub = ar + (0.48 if b_idx % 2 == 0 else -0.48)
        d_sub = Vector((math.cos(ar_sub), math.sin(ar_sub)))
        sub_pts = [p_fork.lerp(p_fork + Vector((d_sub.x * 1.95, d_sub.y * 1.95, 1.85)), k / 6.0) for k in range(7)]
        sub_rads = [b_rads[5] * 0.78 * (1.0 - 0.65 * (k / 6.0)) for k in range(7)]
        _add_closed_tapered_tube(bm, sub_pts, sub_rads, n_seg=8, mat_idx_fn=lambda _t: 1)

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_lay].uv = (co.x * 0.34, co.y * 0.34)
            elif ax >= ay:
                lp[uv_lay].uv = (co.y * 0.34, co.z * 0.34)
            else:
                lp[uv_lay].uv = (co.x * 0.34, co.z * 0.34)

    me_trunk = bpy.data.meshes.new("CW_dau_rai_armored_trunk_mesh")
    me_trunk.materials.append(ctx.mats["aged_bronze"])
    me_trunk.materials.append(ctx.mats["copper_armor"])
    me_trunk.materials.append(ctx.mats["brass_gold"])
    bm.to_mesh(me_trunk)
    bm.free()
    for p in me_trunk.polygons:
        p.use_smooth = False

    trunk_ob = bpy.data.objects.new("CW_dau_rai_armored_trunk", me_trunk)
    trunk_ob.rotation_mode = "XYZ"
    trunk_ob.parent = parent
    ctx.scene.collection.objects.link(trunk_ob)

    # ---------------- 4. Tán Lá Dầu Rái Phân Tầng Có Khe Trời `Ma` & Tròn Đầy `360°` ----------------
    fwd, right_c, _up_c, _, _ = _cam_basis()
    horiz_fwd = Vector((fwd.x, fwd.y, 0.0)).normalized()
    horiz_right = Vector((right_c.x, right_c.y, 0.0)).normalized()

    def P_ray(dr: float, z_hero: float, s_ray: float) -> Vector:
        return Vector((tx, ty, z_hero)) + horiz_right * dr + fwd * s_ray

    # Tách gọn bán kính từng chùm mây lá (`1.85..2.35 m`) để mở rõ các khe trời `Ma` giữa các tầng cành như ảnh crop c2,
    # đồng thời phân bố đều dọc `s_ray ∈ [-6.0..+6.2 m]` để từ đỉnh `OVERHEAD 90°` vẫn bung tròn `~17,2 × 17,0 m` (`aspect ~ 1.01`)!
    canopy_clouds = [
        # Chóp đỉnh cao phân 3 chùm rõ nét (`z = 21.8..24.1 m`) + bổ sung chùm vòm trung tâm làm mềm lộ đầu cành đồng khi nhìn từ OVERHEAD
        (P_ray(-1.55, 22.75, -0.35), 2.35, 2.25, 1.15, 280, 0.22),
        (P_ray( 1.45, 23.05,  0.25), 2.45, 2.30, 1.18, 290, 0.26),
        (P_ray( 0.05, 22.15, -3.35), 2.25, 2.15, 1.05, 240, 0.24),
        (P_ray( 0.25, 21.85,  3.45), 2.35, 2.25, 1.10, 250, 0.12),

        # Cánh trái trên & dưới + tầng lá thấp ngang hông thân (`z = 11.2..13.5 m` như crop c2!)
        (P_ray(-4.75, 19.65, -0.35), 2.45, 2.25, 1.05, 280, 0.10),
        (P_ray(-4.25, 19.75, -3.25), 2.15, 2.05, 0.95, 220, 0.14),
        (P_ray(-6.15, 16.05, -0.25), 2.50, 2.30, 1.05, 280, 0.06),
        (P_ray(-5.25, 16.25, -3.05), 2.15, 2.05, 0.95, 220, 0.10),
        (P_ray(-3.45, 12.15, -1.15), 2.25, 2.05, 0.96, 250, 0.04),

        # Cánh phải trên & chùm lá vươn thấp qua trán vòm hang (`z = 12.2..14.6 m`, crop c2 `[640..780, 140..380]`)
        (P_ray( 4.85, 18.85,  0.25), 2.45, 2.25, 1.05, 280, 0.22),
        (P_ray( 4.15, 19.05, -3.05), 2.15, 2.05, 0.95, 220, 0.26),
        (P_ray( 3.15, 13.05, -0.95), 2.25, 2.05, 0.96, 250, 0.16),

        # Các chùm tiền cảnh & hậu cảnh tạo vòm 3D tròn `360°`
        (P_ray(-1.85, 18.35, -5.45), 2.10, 2.00, 0.92, 200, 0.22),
        (P_ray( 1.95, 18.25, -5.35), 2.10, 2.00, 0.92, 200, 0.26),
        (P_ray( 0.05, 16.15, -5.95), 1.95, 1.85, 0.88, 180, 0.20),
        (P_ray(-4.15, 17.85,  3.75), 2.25, 2.10, 0.96, 220, 0.04),
        (P_ray( 4.25, 17.75,  3.85), 2.25, 2.10, 0.96, 220, 0.14),
        (P_ray(-1.95, 18.65,  5.75), 2.20, 2.10, 0.95, 210, 0.06),
        (P_ray( 2.05, 18.55,  5.85), 2.20, 2.10, 0.95, 210, 0.12),
        (P_ray( 0.05, 16.25,  6.35), 2.05, 1.95, 0.90, 190, 0.04),
    ]

    rng_f = random.Random(20261208)
    verts_w: list[tuple[float, float, float]] = []
    uvs_list: list[tuple[float, float]] = []
    faces_idx: list[tuple[int, int, int, int]] = []

    sun_dir = Vector((0.62, -0.42, 0.66)).normalized()
    crown_center = Vector((tx, ty, 18.0))
    u_tr, v_tr, _ = proj_tree_px(Vector((tx, ty, 13.5)))

    min_x, max_x = 1e9, -1e9
    min_y, max_y = 1e9, -1e9
    max_z = -1e9

    for pc, rx_c, ry_d, rz_u, n_cards, sun_boost in canopy_clouds:
        for k in range(n_cards):
            az = (k * 2.39996323 + rng_f.uniform(-0.32, 0.32)) % math.tau
            rad = rng_f.uniform(0.82, 1.10) if (k % 5 == 0) else (rng_f.random() ** 0.52)
            layer_h = rng_f.random()
            env = max(0.24, math.sqrt(max(0.0, 1.0 - min(1.0, rad * 0.88) ** 2)))
            z_tana = (-0.42 + 1.42 * layer_h) * env + 0.14 * (1.0 - min(1.0, rad) ** 2)

            pos = (
                pc
                + horiz_right * (math.cos(az) * rx_c * rad)
                + horiz_fwd * (math.sin(az) * ry_d * rad)
                + Vector((0.0, 0.0, rz_u * z_tana))
            )

            u_p, v_p, d_p = proj_tree_px(pos)
            du = u_p - u_tr
            dv = v_p - v_tr
            # Mở rộng cửa sổ `Ma` ở tim chạc cành + 2 khe trời ngang trái/phải để lộ rõ cành đồng & bánh răng hoa thị như crop c2!
            if -62.0 <= du <= 68.0 and -95.0 <= dv <= 58.0 and d_p < 3.20:
                continue
            if -165.0 <= du <= -45.0 and -42.0 <= dv <= -14.0 and d_p < 2.60:
                continue
            if 45.0 <= du <= 175.0 and -55.0 <= dv <= -18.0 and d_p < 2.60:
                continue
            if -42.0 <= du <= 44.0 and 58.0 <= dv <= 240.0 and d_p < 2.10:
                continue

            rel = (pos - crown_center).normalized()
            grade = 0.52 * layer_h + 0.34 * rel.dot(sun_dir) + sun_boost + rng_f.uniform(-0.07, 0.07)
            if layer_h < 0.24 or grade < 0.22:
                tile = 0
            elif grade < 0.56:
                tile = 1
            elif grade < 0.84:
                tile = 2
            else:
                tile = 3

            radial_out = (horiz_right * math.cos(az) + horiz_fwd * math.sin(az)).normalized()
            pitch_sign = 1.0 if (k % 2 == 0) else -0.62
            pitch = math.radians(pitch_sign * rng_f.uniform(22.0, 52.0) + 12.0 * (1.0 - rad))
            card_fwd = (radial_out * math.cos(pitch) + Vector((0.0, 0.0, math.sin(pitch)))).normalized()
            card_side = Vector((0.0, 0.0, 1.0)).cross(card_fwd)
            if card_side.length < 1e-4:
                card_side = horiz_right.copy()
            card_side.normalize()
            roll = math.radians(rng_f.uniform(-42.0, 42.0))
            card_up = card_fwd.cross(card_side).normalized()
            card_side = (card_side * math.cos(roll) + card_up * math.sin(roll)).normalized()

            sz = rng_f.uniform(0.60, 0.90) * (1.05 - 0.14 * min(1.0, rad))
            w_half = sz * 0.60
            h_len = sz * 0.92
            p_base = pos - card_fwd * (h_len * 0.25)
            p_tip = pos + card_fwd * (h_len * 0.75)

            u0 = 0.012 + 0.50 * (tile % 2)
            u1 = 0.488 + 0.50 * (tile % 2)
            v0 = 0.012 + 0.50 * (tile // 2)
            v1 = 0.488 + 0.50 * (tile // 2)

            b0 = len(verts_w)
            for wp in (
                p_base - card_side * (w_half * 0.88),
                p_base + card_side * (w_half * 0.88),
                p_tip + card_side * w_half,
                p_tip - card_side * w_half,
            ):
                verts_w.append((wp.x, wp.y, wp.z))
                min_x = min(min_x, wp.x)
                max_x = max(max_x, wp.x)
                min_y = min(min_y, wp.y)
                max_y = max(max_y, wp.y)
                max_z = max(max_z, wp.z)
            uvs_list.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            faces_idx.append((b0, b0 + 1, b0 + 2, b0 + 3))

    me_can = bpy.data.meshes.new("CW_dau_rai_canopy_360_mesh")
    me_can.from_pydata(verts_w, [], faces_idx)
    me_can.materials.append(ctx.mats["dau_rai_sprig"])
    uv_can = me_can.uv_layers.new(name="UVMap")
    uv_can.data.foreach_set("uv", [c for uv in uvs_list for c in uv])
    for poly in me_can.polygons:
        poly.use_smooth = True
    me_can.update()

    can_ob = bpy.data.objects.new("CW_dau_rai_canopy_360", me_can)
    can_ob.rotation_mode = "XYZ"
    can_ob.parent = parent
    ctx.scene.collection.objects.link(can_ob)

    span_x = float(max_x - min_x)
    span_y = float(max_y - min_y)
    return {
        "trunk_ob": trunk_ob,
        "canopy_ob": can_ob,
        "canopy_span_x_m": round(span_x, 3),
        "canopy_span_y_m": round(span_y, 3),
        "canopy_xy_aspect": round(span_x / max(0.1, span_y), 4),
        "apex_z_m": round(float(max_z), 3),
        "max_root_ground_gap_m": round(float(max_root_gap), 4),
    }
