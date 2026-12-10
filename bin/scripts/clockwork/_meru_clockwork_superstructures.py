r"""
Bộ Kit Chế Tác Đồng Hồ Thượng Tầng cho Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà (`_meru_clockwork_superstructures.py` — `v2`):
1. Primitives BMesh khép kín `2-manifold` 100% (`open_edges == 0`, `non_manifold_edges == 0`).
2. Vành bánh răng hành tinh ôm khít `0` khe hở khí (`4 cm` clearance) quanh rãnh ổ bi thép tôi xanh trên từng tháp Shikhara đóng kín,
   hàng răng đồng vàng nhô sáng rõ `+0,34..+0,55 m` ngoài bóng gờ mái + Chóp Kalasha mũi khoan thiên văn tỉ lệ tinh xảo xoay ngược chiều.
3. Bệ Cung Điện Đỉnh mỏng gọn `2,45 m` để phơi lộ vách núi tinh thể thép bạc sắc cạnh ngay dưới chân đài; Giàn cắt kéo chữ X bản dày hầm hố;
   Cầu thang đồng vàng 6 đoạn chữ Z ôm phía trước khoang hẻm núi bánh răng đúng `1:1` ảnh Concept.
"""
from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import _aaa_monument_kit as kit
import gear_kit_blender as gk
from gear_math import root_radius

MM = 0.001
SCULPT_DIR = Path(r"E:\Akunarch\projects\singularity-mount-meru\parts")

H_CHASSIS = 28.80
Z_CHASSIS_BOT = -5.90
Z_DECK = 6.60
Z_SCALE = 1.155


def z_cw(z_real: float) -> float:
    return Z_DECK + (z_real - Z_DECK) * Z_SCALE


Z_LOWER_CW = round(z_cw(13.5), 2)    # 14.57 m
Z_LEFT_CW = round(z_cw(23.0), 2)     # 25.54 m
Z_FORE_CW = round(z_cw(34.0), 2)     # 38.25 m
Z_SUMMIT_CW = round(z_cw(37.0), 2)   # 41.71 m
Z_PODIUM_CW = round(z_cw(40.0), 2)   # 45.18 m

PALACE_RECT_CW = (-10.6, 21.6, -2.5, 0.7, 16.2)
INNER_STAIR_X_CW = (-1.2, 11.4)
INNER_STAIR_W_CW = 2.10
INNER_STAIR_RUN_CW = 3.10
MANDAPA_C_CW = (4.7, 3.5)
PODIUM_HALF_CW = 4.55
WING_RECT_CW = (15.2, 1.4, 21.0, 9.0)
FRONT_TOWER_CW = (18.2, -0.9, 25.8)

LEFT_RECT_CW = (-23.6, -25.4, -1.0, -9.2)
LOWER_RECT_CW = (12.2, -15.2, 23.2, -4.8)
LOWER_SHRINE_C_CW = (19.4, -9.4)

# (id, idx, x, y, z_floor, wall_h, spire_h, spire_w, hi_res, ring_turns, auger_turns)
# S1 mở rộng bề ngang 9.20 m & cao 16.20 m trên thân điện 5.10 m cho dáng bầu vòm Vệ Đà bề thế đúng 1:1 ảnh Concept!
SHIKHARA_SPECS = [
    ("S1", 0,  4.69,  10.39, Z_PODIUM_CW, 5.10, 16.30, 9.20, True,  +1, -2),
    ("S2", 1, -4.80,  13.20, Z_SUMMIT_CW + 0.8, 3.80,  9.80, 5.40, False, +1, -2),
    ("S3", 2, -3.10,   7.80, Z_SUMMIT_CW, 3.60,  8.90, 5.00, False, -1, +2),
    ("S4", 3, -7.80,   3.10, Z_SUMMIT_CW, 3.60,  8.80, 4.95, False, +1, -2),
    ("S5", 4, 12.80,  13.85, Z_SUMMIT_CW, 4.40, 10.90, 6.15, False, +1, -2),
    ("S6", 5, 18.40,  11.40, Z_SUMMIT_CW, 4.30, 10.60, 5.95, False, -1, +2),
    ("L1", 6, -20.20, -23.00, Z_LEFT_CW,  2.65,  6.45, 3.85, False, +1, -2),
    ("L2", 7, -18.80, -16.80, Z_LEFT_CW,  3.05,  7.25, 4.45, False, -1, +2),
    ("L3", 8,  -3.80, -21.80, Z_LEFT_CW,  2.55,  6.10, 4.10, False, +1, -2),
]

LEFT_PHAMSANA_CW = [(-13.8, -12.6), (-9.2, -12.2)]
LEFT_HALLS_CW = [
    ((-17.2, -24.8, -8.2, -21.0), "flat"),
    ((-13.4, -20.2, -7.8, -16.2), "pyramid"),
]
LEFT_KIOSK_CW = (-22.0, -11.4)

FLIGHT_W_CW = 2.40
RAIL_OUT_CW = FLIGHT_W_CW / 2.0 + 0.38
STAIR_FOOT_CW = (5.4, -26.2, 9.8, -23.2)

X_E3_CW = 3.30
X_LIFT_CW = 7.65
Y_LIFT_CW = -16.00
Y_CW_BLOCK = -10.80
Z_LIFT_BOT = Z_LOWER_CW   # 14.57 m
Z_LIFT_TOP = Z_LEFT_CW    # 25.54 m
Z_SHEAVE_AXLE = 31.35
SHEAVE_R_CABLE = 1.135
Y_SHEAVE_FRONT = round(Y_LIFT_CW + SHEAVE_R_CABLE, 3)   # -14.865 m
Y_SHEAVE_REAR = round(Y_CW_BLOCK - SHEAVE_R_CABLE, 3)   # -11.935 m


def flights_cw() -> list[tuple[tuple[float, float], float, tuple[float, float], float]]:
    """Tuyến vận chuyển Phương Án A 100% vuông góc 90° (`0` vế chéo, `0` cắt chéo trục):
    - Chặng 1 (Thang cuốn Hạ E1 +X -> L1 -> E2 +Y 90°): từ boong thép (6,60 m) -> chiếu nghỉ góc L1 (10,40 m) -> Sân Miếu Thấp (14,57 m).
    - Chặng 2 (Bàn Nâng Đứng Thẳng Đứng 0° + Đối Trọng Ngược Chiều): nâng thẳng đứng từ Hành Lang Đón Hạ (14,57 m) lên Sảnh Chuyển Tiếp L_top (25,54 m).
    - Chặng 3 (Thang cuốn Thượng E3 +Y 90°): từ Sảnh L_top (25,54 m) chạy thẳng 90° vào Sảnh & Đôi Trụ Cổng Đón Thượng Tầng (38,25 m).
    """
    return [
        ((7.20,  -24.40), Z_DECK,      (12.60, -24.40), 10.40),
        ((14.80, -22.40), 10.40,       (14.80, -15.20), Z_LOWER_CW),
        ((X_E3_CW, -14.30), Z_LEFT_CW, (X_E3_CW, -4.65), Z_FORE_CW),
    ]


def landings_cw() -> list[tuple[tuple[float, float], float, tuple[float, float]]]:
    return [
        ((14.30, -24.10), 10.40,       (3.60, 3.40)),   # L1: Chiếu nghỉ góc vuông 90° nối Thang cuốn E1 (+X) -> E2 (+Y)
        ((3.35,  Y_LIFT_CW), Z_LEFT_CW, (4.80, 3.40)),  # L_top: Sảnh chuyển tiếp Bàn Nâng Đứng -> Thang cuốn Thượng E3 (+Y) & Cầu dẫn Đền Trái (-X)
    ]


def inner_stairs_cw():
    yf = PALACE_RECT_CW[3]
    return [((sx, yf), Z_FORE_CW, (sx, yf + INNER_STAIR_RUN_CW), Z_SUMMIT_CW) for sx in INNER_STAIR_X_CW]


def stair_mouth_rects(pad: float = 0.25) -> list[tuple[float, float, float, float, float]]:
    out = []
    hw = RAIL_OUT_CW + pad
    for (ax, ay), za, (bx, by), zb in flights_cw():
        for (px, py), pz in (((ax, ay), za), ((bx, by), zb)):
            if abs(bx - ax) > abs(by - ay) * 1.35:
                out.append((px - 1.15, py - hw, px + 1.15, py + hw, pz))
            else:
                out.append((px - hw, py - 1.15, px + hw, py + 1.15, pz))
    # Mở cổng chính đại sảnh Cung Điện Đỉnh (Y0 = -2.50) thẳng trục Sảnh Thềm & Đôi Trụ Cổng Đón 90° CW_palace_arrival_portico
    out.append((X_E3_CW - 1.50 - pad, -3.20, X_E3_CW + 1.50 + pad, -1.40, Z_FORE_CW))
    # Mở miệng lan can Tây của Sân Miếu Thấp thông sang Hành Lang Đón Bàn Nâng Đứng (z = Z_LOWER_CW)
    out.append((11.50, -13.65 - 1.05 - pad, 13.00, -13.65 + 1.05 + pad, Z_LOWER_CW))
    # Mở miệng lan can Đông của Cụm Đền Trái tại nơi cầu dẫn bản lề CW_scissor_gangway kết nối (y = Y_LIFT_CW)
    out.append((-2.05, Y_LIFT_CW - hw, -0.05, Y_LIFT_CW + hw, Z_LEFT_CW))
    ihw = INNER_STAIR_W_CW * 0.5 + 0.28 + pad
    for (ax, ay), za, (bx, by), zb in inner_stairs_cw():
        out.append((ax - ihw, ay - 0.85, ax + ihw, ay + 0.85, za))
        out.append((bx - ihw, by - 0.85, bx + ihw, by + 0.85, zb))
    return out


def cut_rail_2d(pts: list[tuple[float, float]], z_rail: float, mouths: list[tuple[float, float, float, float, float]]):
    holes = [(x0, y0, x1, y1) for x0, y0, x1, y1, zm in mouths if abs(zm - z_rail) < 0.75]
    out, cur = [], [pts[0]]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        ivs = []
        for r in holes:
            t0, t1, ok = 0.0, 1.0, True
            for p0, d, lo, hi in ((ax, bx - ax, r[0], r[2]), (ay, by - ay, r[1], r[3])):
                if abs(d) < 1e-9:
                    ok = ok and (lo <= p0 <= hi)
                else:
                    ta, tb = sorted(((lo - p0) / d, (hi - p0) / d))
                    t0, t1 = max(t0, ta), min(t1, tb)
            if ok and t1 > t0:
                ivs.append((t0, t1))
        pt = lambda t: (ax + (bx - ax) * t, ay + (by - ay) * t)
        t = 0.0
        for t0, t1 in sorted(ivs):
            if t1 <= t:
                continue
            if t0 > t:
                cur.append(pt(t0))
            if len(cur) > 1:
                out.append(cur)
            cur, t = [pt(t1)], max(t, t1)
        if t < 1.0:
            cur.append(pt(1.0))
        else:
            cur = [pt(1.0)]
    if len(cur) > 1:
        out.append(cur)
    return out


# ---------------- 1. Tiện Ích BMesh Khép Kín `2-Manifold` Tuyệt Đối ----------------

def finalize_bmesh_object(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    bm: bmesh.types.BMesh,
    mat_names: list[str],
    name: str,
    parent: bpy.types.Object | None,
    uv_scale: float = 0.38,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_mode: str = "QUATERNION",
    merge_verts: bool = False,
) -> bpy.types.Object:
    if merge_verts:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv_lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            co = lp.vert.co
            if nz >= nx and nz >= ny:
                lp[uv_lay].uv = (co.x * uv_scale, co.y * uv_scale)
            elif nx >= ny:
                lp[uv_lay].uv = (co.y * uv_scale, co.z * uv_scale)
            else:
                lp[uv_lay].uv = (co.x * uv_scale, co.z * uv_scale)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mn in mat_names:
        me.materials.append(mats_dict[mn])
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = rot_mode
    ob.location = location
    scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def add_disjoint_box(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_idx: int,
    rot_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    rx, ry, rz = rot_xyz
    R = Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
    M = Matrix.Translation(center) @ R @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx
            f.smooth = False


def add_disjoint_beam(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    w: float,
    h: float,
    mat_idx: int,
) -> None:
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    L = d.length
    if L < 1e-4:
        return
    u = d / L
    up = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.96 else Vector((1.0, 0.0, 0.0))
    rx = up.cross(u).normalized()
    ry = u.cross(rx).normalized()
    c = (v0 + v1) * 0.5
    M = Matrix((
        (rx.x * w, ry.x * h, u.x * L, c.x),
        (rx.y * w, ry.y * h, u.y * L, c.y),
        (rx.z * w, ry.z * h, u.z * L, c.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx
            f.smooth = False


def add_disjoint_prism_extrusion(
    bm: bmesh.types.BMesh,
    M: Matrix,
    poly_2d: list[tuple[float, float]],
    d0: float,
    d1: float,
    mat_side: int,
    mat_cap: int | None = None,
) -> None:
    if mat_cap is None:
        mat_cap = mat_side
    area2 = sum(poly_2d[i][0] * poly_2d[(i + 1) % len(poly_2d)][1] - poly_2d[(i + 1) % len(poly_2d)][0] * poly_2d[i][1]
                for i in range(len(poly_2d)))
    pts = list(poly_2d) if area2 >= 0 else list(reversed(poly_2d))
    zlo, zhi = (d0, d1) if d0 < d1 else (d1, d0)
    va = [bm.verts.new(M @ Vector((x, y, zlo))) for x, y in pts]
    vb = [bm.verts.new(M @ Vector((x, y, zhi))) for x, y in pts]
    n = len(pts)
    bm.faces.new(va[::-1]).material_index = mat_cap
    bm.faces.new(vb).material_index = mat_cap
    for i in range(n):
        j = (i + 1) % n
        fc = bm.faces.new((va[i], va[j], vb[j], vb[i]))
        fc.material_index = mat_side
        fc.smooth = False


def add_closed_lathe(
    bm: bmesh.types.BMesh,
    M: Matrix,
    profile_rz: list[tuple[float, float]],
    seg: int,
    mat_idx: int,
    smooth: bool = True,
) -> None:
    is_loop = len(profile_rz) >= 3 and math.hypot(profile_rz[0][0] - profile_rz[-1][0], profile_rz[0][1] - profile_rz[-1][1]) < 1e-6
    pts = profile_rz[:-1] if is_loop else list(profile_rz)
    if not is_loop:
        if pts[0][0] > 1e-5:
            pts = [(0.0, pts[0][1])] + pts
        if pts[-1][0] > 1e-5:
            pts = pts + [(0.0, pts[-1][1])]
    rings: list[list[bmesh.types.BMVert]] = []
    for r, z in pts:
        if r <= 1e-5 and not is_loop:
            rings.append([bm.verts.new(M @ Vector((0.0, 0.0, z)))])
        else:
            rr = max(1e-4, r)
            rings.append([
                bm.verts.new(M @ Vector((rr * math.cos(2.0 * math.pi * k / seg), rr * math.sin(2.0 * math.pi * k / seg), z)))
                for k in range(seg)
            ])
    n_r = len(rings)
    pairs_cnt = n_r if is_loop else (n_r - 1)
    for i in range(pairs_cnt):
        ra = rings[i]
        rb = rings[(i + 1) % n_r]
        if len(ra) == 1 and len(rb) == 1:
            continue
        if len(ra) == 1:
            for k in range(seg):
                kn = (k + 1) % seg
                fc = bm.faces.new((ra[0], rb[kn], rb[k]))
                fc.material_index = mat_idx
                fc.smooth = smooth
        elif len(rb) == 1:
            for k in range(seg):
                kn = (k + 1) % seg
                fc = bm.faces.new((ra[k], ra[kn], rb[0]))
                fc.material_index = mat_idx
                fc.smooth = smooth
        else:
            for k in range(seg):
                kn = (k + 1) % seg
                fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
                fc.material_index = mat_idx
                fc.smooth = smooth


def add_annular_collar_bm(bm: bmesh.types.BMesh, cx: float, cy: float, z0: float, z1: float, r_in: float, r_out: float, seg: int, mat_idx: int) -> None:
    """Đai ổ bi rỗng tâm `2-manifold` ôm khít thân tháp bên dưới/trong vành bánh răng hành tinh (xóa sạch 100% khe hở không khí!)."""
    bo = [bm.verts.new((cx + r_out * math.cos(2 * math.pi * k / seg), cy + r_out * math.sin(2 * math.pi * k / seg), z0)) for k in range(seg)]
    to = [bm.verts.new((cx + r_out * math.cos(2 * math.pi * k / seg), cy + r_out * math.sin(2 * math.pi * k / seg), z1)) for k in range(seg)]
    bi = [bm.verts.new((cx + r_in * math.cos(2 * math.pi * k / seg), cy + r_in * math.sin(2 * math.pi * k / seg), z0)) for k in range(seg)]
    ti = [bm.verts.new((cx + r_in * math.cos(2 * math.pi * k / seg), cy + r_in * math.sin(2 * math.pi * k / seg), z1)) for k in range(seg)]
    for k in range(seg):
        kn = (k + 1) % seg
        bm.faces.new((bo[k], bo[kn], to[kn], to[k])).material_index = mat_idx
        bm.faces.new((bi[kn], bi[k], ti[k], ti[kn])).material_index = mat_idx
        bm.faces.new((to[k], to[kn], ti[kn], ti[k])).material_index = mat_idx
        bm.faces.new((bi[kn], bi[k], bo[k], bo[kn])).material_index = mat_idx


def add_toothed_collar_bm(
    bm: bmesh.types.BMesh,
    M: Matrix,
    r_in: float,
    r_root: float,
    r_tip: float,
    z0: float,
    z1: float,
    n_teeth: int,
    mat_gear: int,
    mat_hub: int,
) -> None:
    n_seg = n_teeth * 4
    out_b, out_t = [], []
    for k in range(n_seg):
        ang = 2.0 * math.pi * k / n_seg
        sub = k % 4
        r = r_tip if sub in (1, 2) else r_root
        if sub in (1, 2):
            ang += (-0.018 if sub == 1 else 0.018) * (2.0 * math.pi / n_teeth)
        px, py = r * math.cos(ang), r * math.sin(ang)
        out_b.append(bm.verts.new(M @ Vector((px, py, z0))))
        out_t.append(bm.verts.new(M @ Vector((px, py, z1))))

    if r_in > 1e-4:
        in_b, in_t = [], []
        for k in range(n_seg):
            ang = 2.0 * math.pi * k / n_seg
            px, py = r_in * math.cos(ang), r_in * math.sin(ang)
            in_b.append(bm.verts.new(M @ Vector((px, py, z0))))
            in_t.append(bm.verts.new(M @ Vector((px, py, z1))))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new((out_b[k], out_b[kn], out_t[kn], out_t[k])).material_index = mat_gear
            bm.faces.new((in_b[kn], in_b[k], in_t[k], in_t[kn])).material_index = mat_hub
            bm.faces.new((in_t[k], out_t[k], out_t[kn], in_t[kn])).material_index = mat_gear
            bm.faces.new((out_b[k], in_b[k], in_b[kn], out_b[kn])).material_index = mat_gear
    else:
        cb = bm.verts.new(M @ Vector((0.0, 0.0, z0)))
        ct = bm.verts.new(M @ Vector((0.0, 0.0, z1)))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new((out_b[k], out_b[kn], out_t[kn], out_t[k])).material_index = mat_gear
            bm.faces.new((cb, out_b[kn], out_b[k])).material_index = mat_hub
            bm.faces.new((ct, out_t[k], out_t[kn])).material_index = mat_hub


def add_u_pipe_bm(
    bm: bmesh.types.BMesh,
    waypoints: list[tuple[float, float, float]],
    radius: float,
    mat_idx: int,
    n_seg: int = 12,
) -> None:
    pts = [Vector(p) for p in waypoints]
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            t_sum = (pts[i] - pts[i - 1]).normalized() + (pts[i + 1] - pts[i]).normalized()
            tan = t_sum.normalized() if t_sum.length > 1e-5 else (pts[i + 1] - pts[i]).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        n1 = tan.cross(up).normalized()
        n2 = tan.cross(n1).normalized()
        rings.append([
            bm.verts.new(p + n1 * (radius * math.cos(2.0 * math.pi * k / n_seg)) + n2 * (radius * math.sin(2.0 * math.pi * k / n_seg)))
            for k in range(n_seg)
        ])
    for a, b in zip(rings, rings[1:]):
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            fc = bm.faces.new((a[k], a[kn], b[kn], b[k]))
            fc.material_index = mat_idx
            fc.smooth = True
    c0 = bm.verts.new(pts[0])
    c1 = bm.verts.new(pts[-1])
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        bm.faces.new((c0, rings[0][kn], rings[0][k])).material_index = mat_idx
        bm.faces.new((c1, rings[-1][k], rings[-1][kn])).material_index = mat_idx


# ---------------- 2. Bánh Răng Đồng Hồ, Chóp Kalasha Mũi Khoan Thiên Văn & Trục Vít Me `2-Manifold` ----------------

def build_manifold_gear(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    spec: dict,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_mm", 260.0)) * MM
    style = spec.get("style", "spoked_6")

    mats = ["brass_gold", "brass_warm", "aged_bronze", "gunmetal"]
    bm = bmesh.new()
    samples_n = 2 if z >= 96 else 3
    outline = gk.gear_outline(m, z, samples=samples_n)
    n = len(outline)
    rf_m = root_radius(m, z) * MM
    a0 = math.atan2(outline[0][1], outline[0][0])

    if style == "pulley_sheave":
        # Puli Ròng Rọc Rãnh Đôi (`2-manifold`): 2 rãnh chữ V tại z_local = ±0.115 m ôm cáp kéo + 8 nan hoa đồng lộ thoáng!
        r_drum = float(spec.get("groove_root_m", 1.28))
        r_flange = float(spec.get("flange_radius_m", 1.48))
        r_in_rim = r_drum - 0.22
        add_annular_collar_bm(bm, 0.0, 0.0, -t * 0.50, t * 0.50, r_in_rim, r_drum, 36, mat_idx=0)
        for zf0, zf1 in ((-t * 0.50, -t * 0.36), (-t * 0.07, t * 0.07), (t * 0.36, t * 0.50)):
            add_annular_collar_bm(bm, 0.0, 0.0, zf0, zf1, r_drum - 0.02, r_flange, 36, mat_idx=2)
        hub_r_p = 0.38
        add_closed_lathe(
            bm, Matrix.Identity(4),
            [(0.0, -t * 0.66), (hub_r_p, -t * 0.66), (hub_r_p * 1.12, -t * 0.42),
             (hub_r_p * 1.12, t * 0.42), (hub_r_p, t * 0.66), (0.0, t * 0.66)],
            20, mat_idx=0, smooth=True,
        )
        sp_len_p = (r_in_rim - hub_r_p * 1.10) - 0.02
        sp_mid_p = hub_r_p * 1.10 + 0.5 * sp_len_p + 0.01
        for ks in range(8):
            ang_s = 2.0 * math.pi * ks / 8.0
            add_disjoint_box(
                bm, (sp_mid_p * math.cos(ang_s), sp_mid_p * math.sin(ang_s), 0.0),
                (sp_len_p, 0.20, t * 0.72), mat_idx=1, rot_xyz=(0.0, 0.0, ang_s),
            )
        return finalize_bmesh_object(scene, mats_dict, bm, mats, f"CW_{gid}", parent, uv_scale=0.52, merge_verts=False)

    if style == "ring_hollow":
        bore_m = float(spec.get("inner_bore_m", max(0.5, rf_m - 3.2 * m * MM)))
        bore_m = min(bore_m, rf_m - 1.20 * m * MM)
        of = [bm.verts.new((x * MM, y * MM, t * 0.50)) for x, y in outline]
        ob = [bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
        inf = [bm.verts.new((bore_m * math.cos(2.0 * math.pi * k / n + a0), bore_m * math.sin(2.0 * math.pi * k / n + a0), t * 0.50)) for k in range(n)]
        inb = [bm.verts.new((bore_m * math.cos(2.0 * math.pi * k / n + a0), bore_m * math.sin(2.0 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((of[k], of[j], inf[j], inf[k])).material_index = 0
            bm.faces.new((ob[j], ob[k], inb[k], inb[j])).material_index = 0
            bm.faces.new((of[j], of[k], ob[k], ob[j])).material_index = 0
            bm.faces.new((inf[k], inf[j], inb[j], inb[k])).material_index = 1

        r_lug = 0.5 * (bore_m + rf_m)
        w_rad = max(0.08, (rf_m - bore_m) * 0.58)
        for kl in range(8):
            al = 2.0 * math.pi * kl / 8.0
            add_disjoint_box(
                bm,
                (r_lug * math.cos(al), r_lug * math.sin(al), t * 0.50 + 0.030),
                (w_rad, min(0.22, r_lug * 0.10), 0.048),
                mat_idx=1,
                rot_xyz=(0.0, 0.0, al),
            )
        return finalize_bmesh_object(scene, mats_dict, bm, mats, f"CW_{gid}", parent, uv_scale=0.52, merge_verts=False)

    is_chunky = bool(spec.get("chunky_stair_gear"))
    rim_in_m = (rf_m * 0.68) if is_chunky else max(rf_m - 2.45 * m * MM, rf_m * 0.70)
    hub_r_m = max(rim_in_m * (0.30 if is_chunky else 0.26), 1.45 * m * MM)

    of = [bm.verts.new((x * MM, y * MM, t * 0.50)) for x, y in outline]
    ob = [bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
    inf = [bm.verts.new((rim_in_m * math.cos(2.0 * math.pi * k / n + a0), rim_in_m * math.sin(2.0 * math.pi * k / n + a0), t * 0.50)) for k in range(n)]
    inb = [bm.verts.new((rim_in_m * math.cos(2.0 * math.pi * k / n + a0), rim_in_m * math.sin(2.0 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((of[k], of[j], inf[j], inf[k])).material_index = 0
        bm.faces.new((ob[j], ob[k], inb[k], inb[j])).material_index = 0
        bm.faces.new((of[j], of[k], ob[k], ob[j])).material_index = 0
        bm.faces.new((inf[k], inf[j], inb[j], inb[k])).material_index = 1

    # Nếu có `heavy_drum` (dành cho đại bánh răng khoang gầm, bánh đà mũi trước & trống thang): đúc trống đồng đặc nhiều bậc bề thế!
    if spec.get("heavy_drum"):
        r_dr = rim_in_m * 0.94
        add_closed_lathe(
            bm, Matrix.Identity(4),
            [(0.0, -t * 0.62), (r_dr, -t * 0.62), (r_dr, -t * 0.35), (r_dr * 0.78, -t * 0.30),
             (r_dr * 0.78, t * 0.30), (r_dr, t * 0.35), (r_dr, t * 0.62), (0.0, t * 0.62)],
            28, mat_idx=2, smooth=True,
        )
    else:
        if is_chunky:
            # Đai gờ mặt bích đôi + vành gia cường đồng tâm giúp hệ bánh răng cầu thang dày dặn, hầm hố 3D từ mọi góc xoay!
            add_annular_collar_bm(bm, 0.0, 0.0, t * 0.505, t * 0.585, rim_in_m * 0.96, rf_m * 0.95, 28, mat_idx=2)
            add_annular_collar_bm(bm, 0.0, 0.0, -t * 0.585, -t * 0.505, rim_in_m * 0.96, rf_m * 0.95, 28, mat_idx=2)
            if rim_in_m > 0.95:
                add_annular_collar_bm(bm, 0.0, 0.0, -t * 0.42, t * 0.42, rim_in_m * 0.50, rim_in_m * 0.62, 24, mat_idx=1)

        prof_hub = [
            (0.0, -t * (0.70 if is_chunky else 0.64)),
            (hub_r_m * 1.04, -t * (0.70 if is_chunky else 0.64)),
            (hub_r_m * 1.16, -t * 0.42),
            (hub_r_m * 1.16, t * 0.42),
            (hub_r_m * 1.04, t * (0.70 if is_chunky else 0.64)),
            (0.0, t * (0.70 if is_chunky else 0.64)),
        ]
        add_closed_lathe(bm, Matrix.Identity(4), prof_hub, 20, mat_idx=0, smooth=True)

        n_spokes = 8 if style == "spoked_8" else 6
        sp_len = max(0.04, (rim_in_m - hub_r_m * 1.12) - 0.016)
        sp_r_mid = hub_r_m * 1.12 + 0.5 * sp_len + 0.008
        sp_w = (
            max(0.16, min(0.66, rim_in_m * 0.22))
            if is_chunky
            else max(0.06, min(0.32, rim_in_m * (0.115 if n_spokes == 8 else 0.14)))
        )
        sp_thk = t * (0.86 if is_chunky else 0.72)
        for ks in range(n_spokes):
            ang_s = 2.0 * math.pi * ks / n_spokes
            add_disjoint_box(
                bm,
                (sp_r_mid * math.cos(ang_s), sp_r_mid * math.sin(ang_s), 0.0),
                (sp_len, sp_w, sp_thk),
                mat_idx=1 if style == "floral_6" else 0,
                rot_xyz=(0.0, 0.0, ang_s),
            )
            if style == "floral_6" and sp_len > 0.25:
                r_fl = hub_r_m * 1.12 + 0.64 * sp_len
                add_disjoint_box(
                    bm,
                    (r_fl * math.cos(ang_s), r_fl * math.sin(ang_s), 0.0),
                    (sp_w * 1.15, sp_w * 1.85, t * (0.90 if is_chunky else 0.78)),
                    mat_idx=0,
                    rot_xyz=(0.0, 0.0, ang_s + math.pi * 0.25),
                )
    return finalize_bmesh_object(scene, mats_dict, bm, mats, f"CW_{gid}", parent, uv_scale=0.52, merge_verts=False)


def build_kalasha_astronomical_auger(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
    length: float,
    r_core: float,
    r_flute: float,
    n_turns: float = 3.0,
) -> bpy.types.Object:
    """Chóp Kalasha mũi khoan thiên văn tỉ lệ tinh xảo Vệ Đà (`2-flute double-helix auger` + bầu Kalasha + đốt bánh răng đồng `2-manifold`)."""
    bm = bmesh.new()
    n_slices = 28
    seg = 16
    rings = []
    flute_flags = []
    for iz in range(n_slices + 1):
        t = iz / float(n_slices)
        z = length * t
        if t <= 0.26:
            u_b = t / 0.26
            taper = 1.0 + 0.55 * math.sin(math.pi * u_b)
        elif t <= 0.78:
            taper = 1.0 - 0.22 * ((t - 0.26) / 0.52)
        else:
            u_tip = (1.0 - t) / 0.22
            taper = 0.78 * max(0.04, u_tip ** 0.75)
        twist = 2.0 * math.pi * n_turns * t
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            c2 = math.cos(2.0 * (ang - twist))
            blade = (max(0.0, c2) ** 1.35) if (0.18 < t < 0.95) else 0.0
            r = taper * r_core + (taper * r_flute * blade)
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            f_row.append(blade > 0.26)
        rings.append(ring)
        flute_flags.append(f_row)

    for iz in range(n_slices):
        ra, rb = rings[iz], rings[iz + 1]
        fa, fb = flute_flags[iz], flute_flags[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            is_blade = (fa[k] and fa[kn]) or (fb[k] and fb[kn])
            fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            fc.material_index = 0 if is_blade else 1
            fc.smooth = True

    cb = bm.verts.new((0.0, 0.0, 0.0))
    ct = bm.verts.new((0.0, 0.0, length))
    for k in range(seg):
        kn = (k + 1) % seg
        bm.faces.new((cb, rings[0][kn], rings[0][k])).material_index = 1
        bm.faces.new((ct, rings[-1][k], rings[-1][kn])).material_index = 0

    for fg in (0.30, 0.62):
        zg = length * fg
        tap_g = 1.0 - 0.22 * max(0.0, min(1.0, (fg - 0.26) / 0.52))
        rg_in = tap_g * (r_core + r_flute) + 0.012
        rg_root = rg_in + max(0.026, r_core * 0.30)
        rg_tip = rg_root + max(0.038, r_core * 0.42)
        hh = max(0.035, length * 0.048)
        add_toothed_collar_bm(bm, Matrix.Identity(4), rg_in, rg_root, rg_tip, zg - hh, zg + hh, 12, 0, 1)

    return finalize_bmesh_object(
        scene, mats_dict, bm, ["brass_gold", "copper_pipe"], name, parent, uv_scale=1.1, location=location, merge_verts=False
    )


def build_manifold_lead_screw(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
    length: float,
    r_core: float = 0.34,
    r_thread: float = 0.15,
    n_turns: float = 18.0,
) -> bpy.types.Object:
    bm = bmesh.new()
    n_slices = 76
    seg = 14
    rings = []
    th_flags = []
    for iz in range(n_slices + 1):
        t = iz / float(n_slices)
        z = length * t
        twist = 2.0 * math.pi * n_turns * t
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            c1 = math.cos(ang - twist)
            ridge = (max(0.0, c1) ** 1.18) if (2 < iz < n_slices - 2) else 0.0
            r = r_core + r_thread * ridge
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            f_row.append(ridge > 0.32)
        rings.append(ring)
        th_flags.append(f_row)

    for iz in range(n_slices):
        ra, rb = rings[iz], rings[iz + 1]
        fa, fb = th_flags[iz], th_flags[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            is_th = (fa[k] and fa[kn]) or (fb[k] and fb[kn])
            fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            fc.material_index = 1 if is_th else 0
            fc.smooth = True

    cb = bm.verts.new((0.0, 0.0, 0.0))
    ct = bm.verts.new((0.0, 0.0, length))
    for k in range(seg):
        kn = (k + 1) % seg
        bm.faces.new((cb, rings[0][kn], rings[0][k])).material_index = 0
        bm.faces.new((ct, rings[-1][k], rings[-1][kn])).material_index = 0

    return finalize_bmesh_object(
        scene, mats_dict, bm, ["steel_bright", "brass_warm"], name, parent, uv_scale=0.85, location=location, merge_verts=False
    )


# ---------------- 3. Mạ Vàng Đồng Kim Khí Cho Phôi TRELLIS Tháp Shikhara Đóng Kín ----------------

def _box_blur_2d(a: np.ndarray, r: int) -> np.ndarray:
    c = np.pad(a.astype(np.float64), ((r + 1, r), (r + 1, r)), mode="edge").cumsum(0).cumsum(1)
    k = 2 * r + 1
    return ((c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)).astype(np.float32)


def _gild_trellis_image_to_pbr(src_img: bpy.types.Image, stem: str) -> bpy.types.Material:
    w, h = src_img.size
    px = np.empty(w * h * 4, np.float32)
    src_img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)

    lum = px[..., :3] @ np.array([0.30, 0.59, 0.11], np.float32)
    valid = lum[lum > 0.03]
    med = float(np.median(valid)) if len(valid) else 0.45
    r = max(16, min(48, w // 32))
    ref = np.maximum(_box_blur_2d(lum, r), 0.80 * med)
    wgt = np.clip((0.76 * ref - lum) / (0.30 * ref + 1e-4), 0.0, 1.0)
    keep = (wgt < 0.05).astype(np.float32)
    den = _box_blur_2d(keep, r) + 1e-4
    rgb = px[..., :3].copy()
    for ch in range(3):
        fill = _box_blur_2d(rgb[..., ch] * keep, r) / den
        rgb[..., ch] += (fill - rgb[..., ch]) * wgt

    clean_lum = rgb @ np.array([0.30, 0.59, 0.11], np.float32)
    norm_l = np.clip(clean_lum / max(0.12, float(np.percentile(clean_lum, 86))), 0.16, 1.16)
    gold_hi = np.array([0.92, 0.69, 0.27], dtype=np.float32)
    bronze_lo = np.array([0.38, 0.25, 0.10], dtype=np.float32)
    t_mix = np.clip((norm_l - 0.20) / 0.88, 0.0, 1.0)[:, :, None]
    gilt_col = np.clip(bronze_lo[None, None, :] * (1.0 - t_mix) + gold_hi[None, None, :] * t_mix, 0.05, 1.0)

    if w > 1024 or h > 1024:
        step = max(1, w // 1024)
        gilt_col = gilt_col[::step, ::step, :]
        norm_l = norm_l[::step, ::step]

    ao = np.clip(0.55 + 0.45 * norm_l, 0.42, 1.0)[:, :, None]
    rough = np.clip(0.44 - 0.14 * norm_l, 0.28, 0.48)[:, :, None]
    met = np.full_like(ao, 0.77)
    orm = np.concatenate([ao, rough, met], axis=2).astype(np.float32)

    gx = np.gradient(norm_l, axis=1) * 1.45
    gy = np.gradient(norm_l, axis=0) * 1.45
    nx = -gx
    ny = -gy
    nz = np.ones_like(nx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nor = np.stack([0.5 + 0.5 * (nx / nlen), 0.5 + 0.5 * (ny / nlen), 0.5 + 0.5 * (nz / nlen)], axis=2).astype(np.float32)

    mat_name = f"CW_{stem}_gilt_brass"
    col_img = kit.save_np_img(gilt_col, kit.BAKED_DIR / f"{mat_name}_basecolor.jpg", is_data=False)
    orm_img = kit.save_np_img(orm, kit.BAKED_DIR / f"{mat_name}_orm.jpg", is_data=True)
    nor_img = kit.save_np_img(nor, kit.BAKED_DIR / f"{mat_name}_normal.jpg", is_data=True)
    return kit.make_principled_gltf_material(mat_name, col_img, orm_img, nor_img, normal_strength=0.80)


def load_gilded_sculpt(scene: bpy.types.Scene, cache: dict[str, bpy.types.Object], stem: str) -> bpy.types.Object:
    if stem in cache:
        return cache[stem]
    path = SCULPT_DIR / f"{stem}.glb"
    if not path.is_file():
        raise FileNotFoundError(f"Thiếu mảnh TRELLIS Bản thật: {path}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new_objs = [o for o in bpy.data.objects if o not in before]
    ob = next(o for o in new_objs if o.type == "MESH")
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    for o in new_objs:
        if o is not ob:
            bpy.data.objects.remove(o, do_unlink=True)

    src_img = None
    for m in ob.data.materials:
        if m and m.use_nodes:
            for nd in m.node_tree.nodes:
                if nd.type == "TEX_IMAGE" and nd.image is not None:
                    src_img = nd.image
                    break
        if src_img is not None:
            break

    if src_img is not None:
        gilt_mat = _gild_trellis_image_to_pbr(src_img, stem)
        ob.data.materials.clear()
        ob.data.materials.append(gilt_mat)

    ob.name = f"_cw_src_{stem}"
    ob.data.name = f"CW_{stem}_mesh"
    if ob.name in scene.collection.objects:
        scene.collection.objects.unlink(ob)
    cache[stem] = ob
    return ob


def place_closed_shikhara_sculpt(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Object],
    idx: int,
    parent: bpy.types.Object,
    x: float,
    y: float,
    zc: float,
    h: float,
    w: float,
    hi: bool = False,
) -> bpy.types.Object:
    src = load_gilded_sculpt(scene, cache, "e4br_spire_hi" if hi else "e4br_spire_lo")
    cp = src.copy()
    cp.name = f"CW_shikhara_{idx}"
    cp.rotation_mode = "XYZ"
    sxy = w / 0.62
    cp.location = (x, y, zc - 0.03 * h)
    cp.rotation_euler = (0.0, 0.0, math.pi * 0.25)
    cp.scale = (sxy, sxy, h)
    cp.parent = parent
    scene.collection.objects.link(cp)
    return cp


# ---------------- 4. Các Chi Tiết Kiến Trúc Vệ Đà Kim Khí Chế Tác Đồng Hồ (`2-Manifold`) ----------------

def add_molded_metal_plinth(
    bm: bmesh.types.BMesh,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    zb: float,
    zt: float,
    mat_wall: int = 0,
    mat_trim: int = 1,
    mat_deck: int = 2,
    cornice: bool = True,
) -> None:
    """Bệ đền vàng đồng chạm nổi nhiều tầng phào chỉ ngang (kapota & vedibandha) đúng chất Cung Điện Vệ Đà."""
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    sx, sy = x1 - x0, y1 - y0
    add_disjoint_box(bm, (cx, cy, 0.5 * (zb + zt)), (sx, sy, zt - zb), mat_wall)
    if cornice:
        add_disjoint_box(bm, (cx, cy, zt - 0.22), (sx + 0.52, sy + 0.52, 0.32), mat_wall)
        add_disjoint_box(bm, (cx, cy, zt - 0.66), (sx + 0.28, sy + 0.28, 0.26), mat_trim)
        if zt - zb >= 1.6:
            add_disjoint_box(bm, (cx, cy, zb + 0.34), (sx + 0.42, sy + 0.42, 0.34), mat_wall)
    add_disjoint_box(bm, (cx, cy, zt + 0.03), (max(0.2, sx - 0.14), max(0.2, sy - 0.14), 0.06), mat_deck)


def add_vedika_balustrade(
    bm: bmesh.types.BMesh,
    pts: list[tuple[float, float]],
    z: float,
    h: float = 1.05,
    step: float = 0.68,
    closed: bool = False,
    mat_rail: int = 0,
    mat_post: int = 1,
) -> None:
    seq = list(pts) + ([pts[0]] if closed else [])
    for (ax, ay), (bx, by) in zip(seq, seq[1:]):
        L = math.hypot(bx - ax, by - ay)
        if L < 0.32:
            continue
        add_disjoint_beam(bm, (ax, ay, z + h - 0.08), (bx, by, z + h - 0.08), 0.30, 0.16, mat_rail)
        add_disjoint_beam(bm, (ax, ay, z + 0.12), (bx, by, z + 0.12), 0.32, 0.22, mat_post)
        k = max(1, int(L / step))
        rz = math.atan2(by - ay, bx - ax)
        for i in range(k + 1):
            t = i / k
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            big = (i % 5 == 0)
            w = 0.34 if big else 0.16
            add_disjoint_box(bm, (x, y, z + 0.5 * h), (w, w, h - 0.08), mat_post if not big else mat_rail, rot_xyz=(0.0, 0.0, rz))
            if big:
                add_closed_lathe(
                    bm,
                    Matrix.Translation((x, y, z + h - 0.02)),
                    [(0.0, 0.0), (0.16, 0.0), (0.19, 0.12), (0.09, 0.28), (0.13, 0.40), (0.0, 0.60)],
                    8,
                    mat_rail,
                    smooth=True,
                )


def add_ribbed_amalaka_dome_bm(
    bm: bmesh.types.BMesh,
    x: float,
    y: float,
    z: float,
    r: float,
    h: float,
    ribs: int = 16,
    mat_dome: int = 0,
    mat_base: int = 1,
    finial: bool = True,
) -> None:
    seg = ribs * 2
    rows = 9
    rings = []
    for k in range(rows):
        t = k / rows
        prof = math.sin(math.acos(min(1.0, t)))
        rr = r * (0.92 * prof + 0.08)
        zz = z + h * t
        ring = []
        for m in range(seg):
            th = 2.0 * math.pi * m / seg
            rib = 1.0 + (0.065 if m % 2 == 0 else -0.025) * (1.0 - t)
            ring.append(bm.verts.new((x + rr * rib * math.cos(th), y + rr * rib * math.sin(th), zz)))
        rings.append(ring)
    top_v = bm.verts.new((x, y, z + h))
    bot_v = bm.verts.new((x, y, z))
    for m in range(seg):
        mn = (m + 1) % seg
        bm.faces.new((bot_v, rings[0][mn], rings[0][m])).material_index = mat_dome
        bm.faces.new((rings[-1][m], rings[-1][mn], top_v)).material_index = mat_dome
    for ra, rb in zip(rings, rings[1:]):
        for m in range(seg):
            mn = (m + 1) % seg
            fc = bm.faces.new((ra[m], ra[mn], rb[mn], rb[m]))
            fc.material_index = mat_dome
            fc.smooth = True
    add_closed_lathe(
        bm, Matrix.Translation((x, y, z - 0.24)),
        [(0.0, 0.0), (r * 1.06, 0.0), (r * 1.10, 0.12), (r * 0.96, 0.24), (0.0, 0.24)],
        seg // 2, mat_base, smooth=True,
    )
    if finial:
        add_closed_lathe(
            bm, Matrix.Translation((x, y, z + h * 0.96)),
            [(0.0, 0.0), (r * 0.20, 0.04), (r * 0.11, 0.24), (r * 0.19, 0.38), (r * 0.07, 0.56), (0.0, 0.62 + r * 0.55)],
            10, mat_dome, smooth=True,
        )


def add_horological_column(bm: bmesh.types.BMesh, x: float, y: float, z0: float, z1: float, r: float = 0.22, mat_col: int = 0, mat_cap: int = 1) -> None:
    add_disjoint_box(bm, (x, y, z0 + 0.15), (r * 2.4, r * 2.4, 0.30), mat_cap)
    add_closed_lathe(
        bm, Matrix.Translation((x, y, z0 + 0.28)),
        [(0.0, 0.0), (r, 0.0), (r * 0.92, (z1 - z0 - 0.56) * 0.55), (r * 1.05, (z1 - z0 - 0.56) * 0.78), (r * 0.90, z1 - z0 - 0.56), (0.0, z1 - z0 - 0.56)],
        10, mat_col, smooth=True,
    )
    add_disjoint_box(bm, (x, y, z1 - 0.15), (r * 2.6, r * 2.6, 0.30), mat_cap)


def add_phamsana_roof_bm(
    bm: bmesh.types.BMesh,
    x: float,
    y: float,
    z: float,
    w: float,
    tiers: int = 6,
    tier_h: float = 0.58,
    mat_brass: int = 0,
    mat_armor: int = 1,
    with_dome: bool = True,
) -> float:
    zz = z
    for k in range(tiers):
        f = 1.0 - k / (tiers + 0.65)
        ww = w * f
        add_disjoint_box(bm, (x, y, zz + tier_h * 0.35), (ww, ww, tier_h * 0.68), mat_brass)
        add_disjoint_box(bm, (x, y, zz + tier_h * 0.84), (ww * 0.86, ww * 0.86, tier_h * 0.30), mat_armor)
        zz += tier_h
    if with_dome:
        r = w * (1.0 - tiers / (tiers + 0.65)) * 0.55 + 0.26
        add_ribbed_amalaka_dome_bm(bm, x, y, zz + 0.12, r, r * 0.82, ribs=12, mat_dome=mat_brass, mat_base=mat_armor)
    return zz


def add_horological_sanctum_bm(
    bm: bmesh.types.BMesh,
    x: float,
    y: float,
    z0: float,
    z1: float,
    w: float,
    mat_brass: int = 0,
    mat_bronze: int = 1,
    mat_armor: int = 2,
    mat_glow: int = 3,
) -> None:
    add_disjoint_box(bm, (x, y, z0 + 0.24), (w + 0.58, w + 0.58, 0.48), mat_brass)
    add_disjoint_box(bm, (x, y, z0 + 0.68), (w + 0.34, w + 0.34, 0.38), mat_bronze)
    body_h = max(0.7, z1 - z0 - 0.86)
    zc_mid = z0 + 0.86 + 0.5 * body_h
    add_disjoint_box(bm, (x, y, zc_mid), (w, w, body_h), mat_brass)
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_disjoint_box(bm, (x + sx * (w * 0.48), y + sy * (w * 0.48), zc_mid), (0.22, 0.22, body_h * 0.96), mat_armor)
    for k in range(4):
        ang = k * math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        ox, oy = sa * (w * 0.5 + 0.14), -ca * (w * 0.5 + 0.14)
        add_disjoint_box(bm, (x + ox, y + oy, zc_mid), (w * 0.44, 0.28, body_h), mat_bronze, rot_xyz=(0.0, 0.0, ang))
        dx, dy = sa * (w * 0.5 + 0.29), -ca * (w * 0.5 + 0.29)
        add_disjoint_box(bm, (x + dx, y + dy, z0 + 0.86 + body_h * 0.36), (w * 0.20, 0.06, body_h * 0.40), mat_glow, rot_xyz=(0.0, 0.0, ang))
    add_disjoint_box(bm, (x, y, z1 - 0.16), (w + 0.44, w + 0.44, 0.32), mat_brass)


def add_pillared_hall_bm(
    bm: bmesh.types.BMesh,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    z0: float,
    h: float,
    roof: str = "flat",
    roof_w: float = 0.82,
    mat_brass: int = 0,
    mat_bronze: int = 1,
    mat_armor: int = 2,
    mat_dark: int = 4,
    with_dome: bool = True,
) -> float:
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    sx, sy = x1 - x0, y1 - y0
    add_disjoint_box(bm, (cx, cy, z0 + 0.28), (sx + 0.52, sy + 0.52, 0.56), mat_brass)
    zc = z0 + 0.56
    nx = max(2, int(sx / 1.60))
    ny = max(2, int(sy / 1.60))
    for i in range(nx + 1):
        for j in range(ny + 1):
            if 0 < i < nx and 0 < j < ny:
                continue
            px = x0 + 0.32 + (sx - 0.64) * i / nx
            py = y0 + 0.32 + (sy - 0.64) * j / ny
            add_horological_column(bm, px, py, zc, zc + h, r=0.21, mat_col=mat_brass, mat_cap=mat_bronze)
    add_disjoint_box(bm, (cx, cy, zc + 0.5 * h), (max(0.6, sx - 1.55), max(0.6, sy - 1.55), h - 0.06), mat_dark)
    zt = zc + h
    add_disjoint_box(bm, (cx, cy, zt + 0.24), (sx, sy, 0.48), mat_brass)
    add_disjoint_box(bm, (cx, cy, zt + 0.54), (sx + 1.05, sy + 1.05, 0.16), mat_bronze)
    add_disjoint_box(bm, (cx, cy, zt + 0.70), (sx + 0.52, sy + 0.52, 0.14), mat_brass)
    if roof == "flat":
        add_disjoint_box(bm, (cx, cy, zt + 0.96), (sx - 0.18, sy - 0.18, 0.48), mat_brass)
        return zt + 1.20
    return add_phamsana_roof_bm(
        bm, cx, cy, zt + 0.76, min(sx, sy) * roof_w, tiers=6, tier_h=0.58,
        mat_brass=mat_brass, mat_armor=mat_bronze, with_dome=with_dome
    )


def build_chhatri_objects(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    idx: int,
    dome_idx: int | None,
    parent: bpy.types.Object,
    cx: float,
    cy: float,
    z0: float,
    w: float,
    col_h: float,
    roof: str = "dome",
) -> bpy.types.Object:
    mat_list = ["brass_gold", "brass_warm", "aged_bronze"]
    bm = bmesh.new()
    hw = 0.5 * w
    add_disjoint_box(bm, (cx, cy, z0 + 0.20), (w + 0.30, w + 0.30, 0.40), 1)
    cols = [(-1, -1), (1, -1), (1, 1), (-1, 1)] + ([(0, -1), (0, 1), (-1, 0), (1, 0)] if w > 2.6 else [])
    for ix, iy in cols:
        add_horological_column(bm, cx + ix * (hw - 0.20), cy + iy * (hw - 0.20), z0 + 0.40, z0 + 0.40 + col_h, r=0.14 + 0.03 * w / 3.0, mat_col=0, mat_cap=1)
    zt = z0 + 0.40 + col_h
    add_disjoint_box(bm, (cx, cy, zt + 0.15), (w, w, 0.30), 0)
    add_disjoint_box(bm, (cx, cy, zt + 0.32), (w + 0.96, w + 0.96, 0.14), 1)
    if roof == "pyramid":
        add_phamsana_roof_bm(bm, cx, cy, zt + 0.40, w * 0.95, tiers=4, tier_h=0.45, mat_brass=0, mat_armor=1, with_dome=True)
    elif roof == "spire":
        add_closed_lathe(
            bm, Matrix.Translation((cx, cy, zt + 0.38)),
            [(0.0, 0.0), (hw * 0.80, 0.0), (hw * 0.74, hw * 0.6), (hw * 0.48, hw * 1.4), (hw * 0.20, hw * 2.0), (0.0, hw * 2.55)],
            8, 0, smooth=True,
        )
    ch_ob = finalize_bmesh_object(scene, mats_dict, bm, mat_list, f"CW_chhatri_{idx}", parent, uv_scale=0.42)
    if roof == "dome" and dome_idx is not None:
        bmd = bmesh.new()
        add_ribbed_amalaka_dome_bm(bmd, cx, cy, zt + 0.64, hw * 0.94, hw * 1.18, ribs=16, mat_dome=0, mat_base=1, finial=True)
        finalize_bmesh_object(scene, mats_dict, bmd, mat_list, f"CW_amalaka_dome_{dome_idx}", ch_ob, uv_scale=0.45)
    return ch_ob


# ---------------- 5. Dựng Quần Thể Thượng Tầng Cung Điện Vệ Đà, Cụm Đền Trái, Miếu Thấp & Thang Đồng ----------------

def build_spire_bearing_collars(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    mon: bpy.types.Object,
    left_mover: bpy.types.Object,
    spec: dict,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Đúc đai ổ bi thép tôi xanh ôm khít thân tháp (tách riêng 3 đai Cụm Đền Trái gắn vào left_mover để nhấp nhô đồng bộ 100%!)."""
    bm_static = bmesh.new()
    bm_left = bmesh.new()
    for g in spec["gears"]:
        if g["style"] != "ring_hollow" or "cornice_radius_m" not in g:
            continue
        cx, cy, cz = g["center_m"]
        r_bore = float(g["inner_bore_m"])
        thk = float(g.get("thickness_mm", 200.0)) * MM
        r_in = max(0.35, r_bore - 0.52)
        r_out = r_bore + 0.14
        target_bm = bm_left if g["id"] in ("g_spire_ring_L1", "g_spire_ring_L2", "g_spire_ring_L3") else bm_static
        add_annular_collar_bm(target_bm, cx, cy, cz - thk * 0.5 - 0.22, cz - thk * 0.5 - 0.03, r_in, r_out, 32, mat_idx=0)
    ob_st = finalize_bmesh_object(scene, mats_dict, bm_static, ["blued_armor_roof"], "CW_planetary_raceways", mon, uv_scale=0.50, merge_verts=False)
    ob_lf = finalize_bmesh_object(scene, mats_dict, bm_left, ["blued_armor_roof"], "CW_left_planetary_raceways", left_mover, uv_scale=0.50, merge_verts=False)
    return ob_st, ob_lf


def build_vedic_summit_palace(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    sculpt_cache: dict[str, bpy.types.Object],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    mouths: list[tuple[float, float, float, float, float]],
) -> tuple[list[tuple[bpy.types.Object, tuple[float, float, float], int]], list[bpy.types.Object]]:
    rotors: list[tuple[bpy.types.Object, tuple[float, float, float], int]] = []
    auger_objs: list[bpy.types.Object] = []
    mat_pal = ["brass_warm", "aged_bronze", "brass_gold", "window_warm", "portal_dark"]

    X0, X1, Y0, YF, Y1 = PALACE_RECT_CW
    # SỬA VÒNG v2: Bệ Cung Điện Đỉnh mỏng gọn 2.45 m (thay vì 7.80 m) để phơi lộ toàn bộ vách núi tinh thể thép bạc phía dưới!
    zb = Z_FORE_CW - 2.45

    bm_pl = bmesh.new()
    add_molded_metal_plinth(bm_pl, X0, Y0, X1, YF, zb, Z_FORE_CW, mat_wall=0, mat_trim=1, mat_deck=1, cornice=True)
    run, nh = INNER_STAIR_RUN_CW, INNER_STAIR_W_CW * 0.5
    add_molded_metal_plinth(bm_pl, X0, YF + run, X1, Y1, zb, Z_SUMMIT_CW, mat_wall=0, mat_trim=1, mat_deck=1, cornice=True)
    xs_seg = [X0] + [v for sx in INNER_STAIR_X_CW for v in (sx - nh, sx + nh)] + [X1]
    for xa, xb in zip(xs_seg[::2], xs_seg[1::2]):
        add_molded_metal_plinth(bm_pl, xa, YF + 0.04, xb, YF + run - 0.04, zb, Z_SUMMIT_CW, mat_wall=0, mat_trim=1, mat_deck=1, cornice=False)
    for sx in INNER_STAIR_X_CW:
        n_st = 10
        for i in range(n_st):
            z_step_top = Z_FORE_CW + (Z_SUMMIT_CW - Z_FORE_CW) * (i + 1) / n_st
            add_disjoint_box(
                bm_pl,
                (sx, YF + run * (i + 0.5) / n_st, 0.5 * (Z_FORE_CW - 0.4 + z_step_top)),
                (2.0 * nh - 0.08, run / n_st - 0.02, z_step_top - (Z_FORE_CW - 0.4)),
                mat_idx=2,
            )
    finalize_bmesh_object(scene, mats_dict, bm_pl, mat_pal, "CW_palace_plinth", mon, uv_scale=0.35, merge_verts=False)

    bm_rl = bmesh.new()
    raw_rails = [
        ([(X0 + 0.35, YF - 0.25), (X0 + 0.35, Y0 + 0.35), (X1 - 0.35, Y0 + 0.35)], Z_FORE_CW),
        ([(X1 - 0.35, YF + 0.35), (X1 - 0.35, Y1 - 0.35)], Z_SUMMIT_CW),
        ([(X0 + 0.35, Y1 - 0.35), (X0 + 0.35, YF + 0.35)], Z_SUMMIT_CW),
        ([(X0 + 0.35, YF + 0.28), (X1 - 0.35, YF + 0.28)], Z_SUMMIT_CW),
    ]
    for sx in INNER_STAIR_X_CW:
        for side in (-1, 1):
            raw_rails.append(([(sx + side * (nh + 0.20), YF + 0.28), (sx + side * (nh + 0.20), YF + run)], Z_SUMMIT_CW))
    for rpts, zr in raw_rails:
        for seg_pts in cut_rail_2d(rpts, zr, mouths):
            add_vedika_balustrade(bm_rl, seg_pts, zr, mat_rail=2, mat_post=0)
    finalize_bmesh_object(scene, mats_dict, bm_rl, mat_pal, "CW_palace_balustrade", mon, uv_scale=0.45, merge_verts=False)

    _, _, x1, y1, *_ = SHIKHARA_SPECS[0]
    ph = PODIUM_HALF_CW
    bm_pod = bmesh.new()
    add_molded_metal_plinth(bm_pod, x1 - ph, y1 - ph, x1 + ph, y1 + ph, Z_SUMMIT_CW - 0.25, Z_PODIUM_CW, mat_wall=0, mat_trim=1, mat_deck=1, cornice=True)
    finalize_bmesh_object(scene, mats_dict, bm_pod, mat_pal, "CW_main_sanctum_podium", mon, uv_scale=0.36, merge_verts=False)

    bm_sanc = bmesh.new()
    for sp_id, idx, sx, sy, zfl, wall_h, sp_h, sp_w, hi_flag, _rt, aug_turns in SHIKHARA_SPECS[:6]:
        zc = zfl + wall_h
        add_horological_sanctum_bm(bm_sanc, sx, sy, zfl, zc, sp_w * 0.90, mat_brass=0, mat_bronze=1, mat_armor=2, mat_glow=3)
        place_closed_shikhara_sculpt(scene, sculpt_cache, idx, mon, sx, sy, zc, sp_h, sp_w, hi=hi_flag)
        # SỬA VÒNG v2/final: Chóp Kalasha mũi khoan thiên văn gọn tinh xảo Vệ Đà đặt khít trên đỉnh chóp (z = zc + 0.973*sp_h -> 0 chồng lấn BVH!)
        z_aug_base = zc + sp_h * 0.973
        aug_len = 2.15 if idx == 0 else 1.45
        r_c = 0.22 if idx == 0 else 0.14
        r_f = 0.19 if idx == 0 else 0.12
        aob = build_kalasha_astronomical_auger(
            scene, mats_dict, f"CW_kalasha_auger_{sp_id}", root, (sx, sy, z_aug_base),
            length=aug_len, r_core=r_c, r_flute=r_f, n_turns=2.5,
        )
        auger_objs.append(aob)
        rotors.append((aob, (0.0, 0.0, 1.0), aug_turns))
    finalize_bmesh_object(scene, mats_dict, bm_sanc, mat_pal, "CW_summit_sanctums", mon, uv_scale=0.38, merge_verts=False)

    mx, my = MANDAPA_C_CW
    bm_m0 = bmesh.new()
    z_m0_top = add_pillared_hall_bm(
        bm_m0, mx - 3.45, my - 3.45, mx + 3.45, my + 3.45, Z_SUMMIT_CW, 3.55,
        roof="pyramid", roof_w=0.78, mat_brass=2, mat_bronze=0, mat_armor=1, mat_dark=4, with_dome=False,
    )
    zr_u = Z_SUMMIT_CW + 0.56 + 3.55 + 0.75
    for ux_s in (-1, 1):
        for uy_s in (-1, 1):
            ux, uy = mx + ux_s * 2.75, my + uy_s * 2.75
            add_disjoint_box(bm_m0, (ux, uy, zr_u + 0.28), (1.24, 1.24, 0.56), 2)
            add_closed_lathe(
                bm_m0, Matrix.Translation((ux, uy, zr_u + 0.56)),
                [(0.0, 0.0), (0.56, 0.0), (0.52, 0.48), (0.36, 1.10), (0.16, 1.60), (0.0, 2.10)],
                8, 2, smooth=True,
            )
    finalize_bmesh_object(scene, mats_dict, bm_m0, mat_pal, "CW_mandapa_0", mon, uv_scale=0.38, merge_verts=False)
    m0_aug = build_kalasha_astronomical_auger(
        scene, mats_dict, "CW_kalasha_auger_mandapa", root, (mx, my, z_m0_top + 0.14),
        length=1.40, r_core=0.13, r_flute=0.11, n_turns=2.5,
    )
    auger_objs.append(m0_aug)
    rotors.append((m0_aug, (0.0, 0.0, 1.0), -2))

    wx0, wy0, wx1, wy1 = WING_RECT_CW
    bm_m1 = bmesh.new()
    zt_w1 = add_pillared_hall_bm(bm_m1, wx0 + 0.4, wy0 + 0.4, wx1 - 0.4, wy1 - 0.4, Z_SUMMIT_CW, 3.40, roof="flat", mat_brass=2, mat_bronze=0, mat_armor=1, mat_dark=4)
    z_wing_roof = add_pillared_hall_bm(bm_m1, wx0 + 0.95, wy0 + 0.95, wx1 - 0.95, wy1 - 0.95, zt_w1 - 0.55, 2.60, roof="flat", mat_brass=2, mat_bronze=0, mat_armor=1, mat_dark=4)
    finalize_bmesh_object(scene, mats_dict, bm_m1, mat_pal, "CW_mandapa_1", mon, uv_scale=0.38, merge_verts=False)

    tx, ty, tzb = FRONT_TOWER_CW
    z_ft_top = Z_FORE_CW + 2.55
    bm_ft = bmesh.new()
    add_disjoint_box(bm_ft, (tx, ty, 0.5 * (tzb + z_ft_top)), (4.50, 4.50, z_ft_top - tzb), 0)
    for zz in np.arange(tzb + 2.6, z_ft_top - 0.25, 3.0):
        add_disjoint_box(bm_ft, (tx, ty, float(zz)), (4.92, 4.92, 0.30), 2)
        if float(zz) + 2.1 <= z_ft_top - 0.35:
            add_disjoint_box(bm_ft, (tx + 2.28, ty, float(zz) + 1.20), (0.08, 0.92, 1.45), 3)
            add_disjoint_box(bm_ft, (tx, ty - 2.28, float(zz) + 1.20), (0.92, 0.08, 1.45), 3)
    finalize_bmesh_object(scene, mats_dict, bm_ft, mat_pal, "CW_front_tower", mon, uv_scale=0.36, merge_verts=False)

    chhatri_specs = [
        ((-8.6, -1.0), Z_FORE_CW, 2.6, 2.4, "dome", 0),
        ((tx, ty), z_ft_top, 3.5, 2.4, "dome", 1),
        ((0.5 * (wx0 + wx1), wy0 + 2.0), z_wing_roof, 2.4, 1.65, "dome", 2),
        ((0.5 * (wx0 + wx1), wy1 - 2.0), z_wing_roof, 2.4, 1.65, "dome", 3),
        ((12.8, 8.8), Z_SUMMIT_CW, 3.0, 2.8, "dome", 4),
        ((11.4, 5.5), Z_SUMMIT_CW, 2.4, 2.2, "pyramid", None),
        ((19.6, 14.6), Z_SUMMIT_CW, 1.9, 2.0, "spire", None),
    ]
    for k, ((cx, cy), zc_h, w_h, ch_h, rf_h, d_idx) in enumerate(chhatri_specs):
        build_chhatri_objects(scene, mats_dict, k, d_idx, mon, cx, cy, zc_h, w_h, ch_h, roof=rf_h)

    # SỬA LỖI #1 (PHƯƠNG ÁN A): Sảnh Thềm Đón Thượng Tầng & Đôi Trụ Cổng Vệ Đà Vuông Góc 90° (`CW_palace_arrival_portico`)
    bm_prt = bmesh.new()
    px_c = X_E3_CW
    prt_x0, prt_x1 = px_c - 2.30, px_c + 2.30       # [1.00, 5.60], rộng 4,60 m cân đối quanh trục Thang cuốn E3
    prt_y0, prt_y1 = -5.15, Y0 - 0.02               # [-5.15, -2.52], tạo thềm bằng 2,15 m trước ngưỡng cửa Cung Điện!
    add_molded_metal_plinth(bm_prt, prt_x0, prt_y0, prt_x1, prt_y1, Z_FORE_CW - 1.85, Z_FORE_CW, mat_wall=0, mat_trim=1, mat_deck=1, cornice=True)
    # Tấm thảm đồng vàng chạm nổi dẫn từ tấm lược đầu thang cuốn E3 (y = -4.35) thẳng qua cổng chính vào Sân Trước
    add_disjoint_box(bm_prt, (px_c, -3.28, Z_FORE_CW + 0.025), (FLIGHT_W_CW + 0.16, 2.18, 0.05), 2)
    # Đôi dầm công-xôn bậc đồng cổ đỡ dưới bụng sảnh đón bám vững vào vách núi
    for sx_cb in (-1.55, +1.55):
        add_disjoint_box(bm_prt, (px_c + sx_cb, -3.65, Z_FORE_CW - 2.35), (0.62, 2.30, 0.96), 1)
        add_disjoint_box(bm_prt, (px_c + sx_cb, -3.30, Z_FORE_CW - 3.10), (0.52, 1.55, 0.72), 1)
    # Lan can Vedika hai bên hông sảnh đón nối liền ra Đôi Trụ Cổng Đón Vệ Đà (Torana Stambhas) cao 3,15 m
    for sgn_x in (-1.0, +1.0):
        rx_s = px_c + sgn_x * 1.92
        add_vedika_balustrade(bm_prt, [(rx_s, -4.85), (rx_s, Y0 + 0.20)], Z_FORE_CW, mat_rail=2, mat_post=0)
        gx_p = px_c + sgn_x * 1.85
        gy_p = Y0 + 0.25
        add_disjoint_box(bm_prt, (gx_p, gy_p, Z_FORE_CW + 0.32), (0.86, 0.86, 0.64), 1)
        add_disjoint_box(bm_prt, (gx_p, gy_p, Z_FORE_CW + 0.72), (0.72, 0.72, 0.18), 2)
        add_horological_column(bm_prt, gx_p, gy_p, Z_FORE_CW + 0.80, Z_FORE_CW + 2.38, r=0.23, mat_col=2, mat_cap=1)
        add_disjoint_box(bm_prt, (gx_p, gy_p, Z_FORE_CW + 2.52), (0.92, 0.92, 0.26), 0)
        add_ribbed_amalaka_dome_bm(bm_prt, gx_p, gy_p, Z_FORE_CW + 2.66, 0.36, 0.56, ribs=12, mat_dome=2, mat_base=1, finial=True)
    finalize_bmesh_object(scene, mats_dict, bm_prt, mat_pal, "CW_palace_arrival_portico", mon, uv_scale=0.42, merge_verts=False)

    return rotors, auger_objs


SCISSOR_BAY_XS = (-19.10, -12.10, -5.10)
SCISSOR_Y_CENTER = -21.60
SCISSOR_Z_BOT = Z_DECK + 1.18            # 7.78 m
SCISSOR_Z_TOP_0 = (Z_LEFT_CW - 1.95) - 0.96  # 22.63 m
SCISSOR_PIV_SPAN = 9.35
GANGWAY_PIVOT = (0.84, Y_LIFT_CW, Z_LEFT_CW + 0.16)
GANGWAY_LEN = 1.76


def build_left_scissor_cluster(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    sculpt_cache: dict[str, bpy.types.Object],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    mouths: list[tuple[float, float, float, float, float]],
    lead_screw_specs: list[dict],
) -> tuple[
    list[tuple[bpy.types.Object, tuple[float, float, float], int]],
    list[bpy.types.Object],
    list[bpy.types.Object],
    dict,
]:
    rotors: list[tuple[bpy.types.Object, tuple[float, float, float], int]] = []
    auger_objs: list[bpy.types.Object] = []
    screw_objs: list[bpy.types.Object] = []
    mat_pal = ["brass_warm", "aged_bronze", "brass_gold", "window_warm", "portal_dark"]

    # Node cha động học `CW_left_platform_mover` nâng hạ nhấp nhô mượt toàn bộ Cụm Đền Trái (±1,18 m = 2,36 m hành trình!)
    left_mover = kit.create_part_empty(scene, "CW_left_platform_mover")
    left_mover.parent = root

    lx0, ly0, lx1, ly1 = LEFT_RECT_CW
    z_plinth_bot = Z_LEFT_CW - 1.95

    bm_lp = bmesh.new()
    add_molded_metal_plinth(bm_lp, lx0, ly0, lx1, ly1, z_plinth_bot, Z_LEFT_CW, mat_wall=0, mat_trim=1, mat_deck=1, cornice=True)
    finalize_bmesh_object(scene, mats_dict, bm_lp, mat_pal, "CW_left_cluster_plinth", left_mover, uv_scale=0.35, merge_verts=False)

    bm_lr = bmesh.new()
    l_pts = [(lx0 + 0.35, ly1 - 0.35), (lx0 + 0.35, ly0 + 0.35), (lx1 - 0.35, ly0 + 0.35), (lx1 - 0.35, ly1 - 0.35)]
    for seg_pts in cut_rail_2d(l_pts, Z_LEFT_CW, mouths):
        add_vedika_balustrade(bm_lr, seg_pts, Z_LEFT_CW, mat_rail=2, mat_post=0)
    finalize_bmesh_object(scene, mats_dict, bm_lr, mat_pal, "CW_left_cluster_balustrade", left_mover, uv_scale=0.45, merge_verts=False)

    # 1. Ray trượt đáy cố định trên boong thép (`CW_scissor_linkage`) & ray trượt đỉnh gắn dưới bệ nhấp nhô (`CW_scissor_top_frame`)
    mat_sc = ["steel_bright", "silver_facet_mid", "brass_gold", "gunmetal"]
    bm_sc_base = bmesh.new()
    bm_sc_top = bmesh.new()
    for y_row in (-24.60, -18.60):
        add_disjoint_box(bm_sc_base, (0.5 * (lx0 + lx1), y_row, Z_DECK + 0.22), (lx1 - lx0 - 0.8, 1.16, 0.40), 3)
        add_disjoint_box(bm_sc_top, (0.5 * (lx0 + lx1), y_row, z_plinth_bot - 0.18), (lx1 - lx0 - 0.8, 1.16, 0.34), 3)
    finalize_bmesh_object(scene, mats_dict, bm_sc_base, mat_sc, "CW_scissor_linkage", mon, uv_scale=0.45, merge_verts=False)
    finalize_bmesh_object(scene, mats_dict, bm_sc_top, mat_sc, "CW_scissor_top_frame", left_mover, uv_scale=0.45, merge_verts=False)

    # 2. Mười hai thanh giàn cắt kéo chữ X co duỗi động học thật (`CW_scissor_arm_b{0..2}_t{0..1}_{p,n}`) — 100% thanh thép cứng không biến dạng!
    h0 = 0.5 * (SCISSOR_Z_TOP_0 - SCISSOR_Z_BOT)
    theta0 = math.asin(h0 / SCISSOR_PIV_SPAN)
    scissor_arms: list[tuple[bpy.types.Object, float, int, int]] = []
    for b_idx, x_bay in enumerate(SCISSOR_BAY_XS):
        for t_idx in (0, 1):
            zc_0 = SCISSOR_Z_BOT + (0.5 + t_idx) * h0
            for slp_tag, sgn_slp, dy_off, mat_arm in (("p", +1, -0.24, 0), ("n", -1, +0.24, 1)):
                bm_arm = bmesh.new()
                for row_dy in (-3.00, +3.00):
                    yc_loc = row_dy + dy_off
                    add_disjoint_box(bm_arm, (0.0, yc_loc, 0.0), (SCISSOR_PIV_SPAN + 0.66, 0.34, 1.08), mat_arm)
                    for px_end in (-0.5 * SCISSOR_PIV_SPAN, 0.0, +0.5 * SCISSOR_PIV_SPAN):
                        add_closed_lathe(
                            bm_arm,
                            Matrix.Translation((px_end, yc_loc, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
                            [(0.0, -0.24), (0.44, -0.24), (0.44, 0.24), (0.0, 0.24)],
                            14, 2, smooth=True,
                        )
                if slp_tag == "p":
                    # Trục đồng ngang nối cứng hàng trước và hàng sau tại tâm khớp chữ X (cách xa 4 vít me >= 1,70 m!)
                    add_closed_lathe(
                        bm_arm,
                        Matrix.Rotation(math.pi * 0.5, 4, "X"),
                        [(0.0, -3.45), (0.30, -3.45), (0.30, 3.45), (0.0, 3.45)],
                        12, 2, smooth=True,
                    )
                arm_ob = finalize_bmesh_object(
                    scene, mats_dict, bm_arm, mat_sc,
                    f"CW_scissor_arm_b{b_idx}_t{t_idx}_{slp_tag}", root,
                    uv_scale=0.45, location=(x_bay, SCISSOR_Y_CENTER, zc_0), merge_verts=False,
                )
                ry_0 = -theta0 if sgn_slp > 0 else +theta0
                arm_ob.rotation_quaternion = Matrix.Rotation(ry_0, 4, "Y").to_quaternion()
                scissor_arms.append((arm_ob, x_bay, t_idx, sgn_slp))

    # Thanh giằng chốt bản lề tầng giữa (`CW_scissor_mid_pins`, dịch chuyển 0,5 * dz(u))
    bm_mid = bmesh.new()
    z_mid_0 = SCISSOR_Z_BOT + h0
    for x_bay in SCISSOR_BAY_XS:
        add_disjoint_beam(bm_mid, (x_bay, -24.60, 0.0), (x_bay, -18.60, 0.0), 0.46, 0.46, 2)
    mid_pins_ob = finalize_bmesh_object(
        scene, mats_dict, bm_mid, mat_sc, "CW_scissor_mid_pins", root,
        uv_scale=0.50, location=(0.0, 0.0, z_mid_0), merge_verts=False,
    )

    # 3. Bốn trục vít me xoắn đứng tự xoay (`CW_lead_screw_0..3`) + 4 ống lồng đai ốc đồng (`CW_lead_screw_sleeves`) trượt lồng khít 0 va chạm!
    bm_slv = bmesh.new()
    for i, sc_cfg in enumerate(lead_screw_specs):
        sx_l, sy_l, sz_l = sc_cfg["base_m"]
        ln_l = float(sc_cfg["length_m"])
        lsob = build_manifold_lead_screw(
            scene, mats_dict, f"CW_lead_screw_{i}", root, (sx_l, sy_l, sz_l),
            length=ln_l, r_core=0.34, r_thread=0.14, n_turns=18.0,
        )
        screw_objs.append(lsob)
        rotors.append((lsob, (0.0, 0.0, 1.0), int(sc_cfg["turns_per_idle"])))
        # Ống lồng đồng cổ rỗng lòng (r_in = 0.56 > r_screw = 0.48 -> khe hở vòng 8 cm tuyệt đối 0 chồng lấn BVH ở mọi biên độ ±1,18 m!)
        add_annular_collar_bm(bm_slv, sx_l, sy_l, z_plinth_bot - 3.15, z_plinth_bot - 0.04, 0.56, 0.78, 18, mat_idx=2)
        add_annular_collar_bm(bm_slv, sx_l, sy_l, z_plinth_bot - 3.15, z_plinth_bot - 2.65, 0.56, 0.96, 8, mat_idx=1)
    finalize_bmesh_object(scene, mats_dict, bm_slv, mat_pal, "CW_lead_screw_sleeves", left_mover, uv_scale=0.55, merge_verts=False)

    # 4. Cầu dẫn bản lề đồng vàng (`CW_scissor_gangway`) nối chiếu nghỉ vách núi cố định vào sàn Cụm Đền Trái nhấp nhô (0 chạm biên ở mọi góc nghiêng!)
    bm_gw = bmesh.new()
    deck_x0, deck_x1 = -1.44, -0.20
    deck_len = deck_x1 - deck_x0
    deck_xc = 0.5 * (deck_x0 + deck_x1)
    add_disjoint_box(bm_gw, (deck_xc, 0.0, -0.06), (deck_len, FLIGHT_W_CW - 0.16, 0.18), 0)
    for kt in range(5):
        xt = deck_x1 - 0.14 - (deck_len - 0.28) * kt / 4.0
        add_disjoint_box(bm_gw, (xt, 0.0, 0.06), (0.14, FLIGHT_W_CW - 0.28, 0.06), 2)
    rail_x0, rail_x1 = -1.24, -0.64
    rail_len = rail_x1 - rail_x0
    rail_xc = 0.5 * (rail_x0 + rail_x1)
    for side_y in (-1.0, +1.0):
        yy = side_y * (FLIGHT_W_CW * 0.5 + 0.08)
        add_disjoint_box(bm_gw, (rail_xc, yy, 0.26), (rail_len, 0.14, 0.48), 1)
        add_disjoint_box(bm_gw, (rail_xc, yy, 0.54), (rail_len + 0.06, 0.20, 0.12), 2)
    gangway_ob = finalize_bmesh_object(
        scene, mats_dict, bm_gw, mat_pal, "CW_scissor_gangway", root,
        uv_scale=0.48, location=GANGWAY_PIVOT, merge_verts=False,
    )

    bm_lsanc = bmesh.new()
    for sp_id, idx, sx, sy, zfl, wall_h, sp_h, sp_w, hi_flag, _rt, aug_turns in SHIKHARA_SPECS[6:9]:
        zc = zfl + wall_h
        add_horological_sanctum_bm(bm_lsanc, sx, sy, zfl, zc, sp_w * 0.90, mat_brass=0, mat_bronze=1, mat_armor=2, mat_glow=3)
        place_closed_shikhara_sculpt(scene, sculpt_cache, idx, left_mover, sx, sy, zc, sp_h, sp_w, hi=hi_flag)
        aob = build_kalasha_astronomical_auger(
            scene, mats_dict, f"CW_kalasha_auger_{sp_id}", root, (sx, sy, zc + sp_h * 0.973),
            length=1.28, r_core=0.12, r_flute=0.10, n_turns=2.5,
        )
        auger_objs.append(aob)
        rotors.append((aob, (0.0, 0.0, 1.0), aug_turns))
    finalize_bmesh_object(scene, mats_dict, bm_lsanc, mat_pal, "CW_left_sanctums", left_mover, uv_scale=0.40, merge_verts=False)

    for k, (px, py) in enumerate(LEFT_PHAMSANA_CW):
        bm_ph = bmesh.new()
        add_horological_sanctum_bm(bm_ph, px, py, Z_LEFT_CW, Z_LEFT_CW + 2.50, 2.90, mat_brass=0, mat_bronze=1, mat_armor=2, mat_glow=3)
        add_phamsana_roof_bm(bm_ph, px, py, Z_LEFT_CW + 2.50, 3.35, tiers=5, tier_h=0.50, mat_brass=2, mat_armor=0, with_dome=True)
        finalize_bmesh_object(scene, mats_dict, bm_ph, mat_pal, f"CW_shikhara_{9 + k}", left_mover, uv_scale=0.42, merge_verts=False)

    for k, (hrect, hroof) in enumerate(LEFT_HALLS_CW):
        bm_lh = bmesh.new()
        add_pillared_hall_bm(bm_lh, *hrect, Z_LEFT_CW, 2.80, roof=hroof, mat_brass=2, mat_bronze=0, mat_armor=1, mat_dark=4)
        finalize_bmesh_object(scene, mats_dict, bm_lh, mat_pal, f"CW_mandapa_{2 + k}", left_mover, uv_scale=0.40, merge_verts=False)

    build_chhatri_objects(scene, mats_dict, 7, None, left_mover, LEFT_KIOSK_CW[0], LEFT_KIOSK_CW[1], Z_LEFT_CW, 1.70, 1.50, roof="spire")

    bob_rig = {
        "left_mover": left_mover,
        "scissor_arms": scissor_arms,
        "mid_pins": mid_pins_ob,
        "z_mid_0": z_mid_0,
        "gangway": gangway_ob,
        "bobbing_gear_ids": {"g_spire_ring_L1", "g_spire_ring_L2", "g_spire_ring_L3", "g_left_under_W", "g_left_under_E"},
        "bobbing_auger_names": {"CW_kalasha_auger_L1", "CW_kalasha_auger_L2", "CW_kalasha_auger_L3"},
    }
    return rotors, auger_objs, screw_objs, bob_rig


def build_lower_shrine_cluster(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    sculpt_cache: dict[str, bpy.types.Object],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    mouths: list[tuple[float, float, float, float, float]],
) -> tuple[tuple[bpy.types.Object, tuple[float, float, float], int], bpy.types.Object]:
    mat_pal = ["brass_warm", "aged_bronze", "brass_gold", "steel_bright"]
    wx0, wy0, wx1, wy1 = LOWER_RECT_CW
    z_low_bot = Z_LOWER_CW - 1.35

    bm_lp = bmesh.new()
    add_molded_metal_plinth(bm_lp, wx0, wy0, wx1, wy1, z_low_bot, Z_LOWER_CW, mat_wall=0, mat_trim=1, mat_deck=1, cornice=True)
    finalize_bmesh_object(scene, mats_dict, bm_lp, mat_pal, "CW_lower_shrine_plinth", mon, uv_scale=0.38, merge_verts=False)

    bm_lr = bmesh.new()
    r_pts = [(wx0 + 0.35, wy1 - 0.35), (wx0 + 0.35, wy0 + 0.35), (wx1 - 0.35, wy0 + 0.35), (wx1 - 0.35, wy1 - 0.35)]
    for seg_pts in cut_rail_2d(r_pts, Z_LOWER_CW, mouths):
        add_vedika_balustrade(bm_lr, seg_pts, Z_LOWER_CW, mat_rail=2, mat_post=0)
    finalize_bmesh_object(scene, mats_dict, bm_lr, mat_pal, "CW_lower_shrine_balustrade", mon, uv_scale=0.45, merge_verts=False)

    bm_arb = bmesh.new()
    for ax_c, ay_c in ((16.50, -12.80), (20.60, -8.40)):
        add_closed_lathe(
            bm_arb,
            Matrix.Translation((ax_c, ay_c, Z_DECK)),
            [(0.0, 0.0), (0.95, 0.0), (0.95, 0.36), (0.44, 0.48), (0.44, z_low_bot - Z_DECK - 0.12), (0.92, z_low_bot - Z_DECK), (0.0, z_low_bot - Z_DECK)],
            18,
            3,
            smooth=True,
        )
    finalize_bmesh_object(scene, mats_dict, bm_arb, mat_pal, "CW_lower_shrine_arbors", mon, uv_scale=0.50, merge_verts=False)

    sx, sy = LOWER_SHRINE_C_CW
    h_sh = 10.20
    src_sh = load_gilded_sculpt(scene, sculpt_cache, "e4br_shrine")
    sh_ob = src_sh.copy()
    sh_ob.name = "CW_shikhara_11"
    sh_ob.rotation_mode = "XYZ"
    sh_ob.location = (sx, sy, Z_LOWER_CW - 0.10)
    sh_ob.rotation_euler = (0.0, 0.0, 0.0)
    sh_ob.scale = (h_sh, h_sh, h_sh)
    sh_ob.parent = mon
    scene.collection.objects.link(sh_ob)

    zs_local = [v.co.z for v in src_sh.data.vertices]
    xs_top = [v.co.x for v in src_sh.data.vertices if v.co.z > max(zs_local) * 0.90]
    ys_top = [v.co.y for v in src_sh.data.vertices if v.co.z > max(zs_local) * 0.90]
    cx_tip = sx + (float(np.mean(xs_top)) if xs_top else 0.0) * h_sh
    cy_tip = sy + (float(np.mean(ys_top)) if ys_top else 0.0) * h_sh
    z_tip = (Z_LOWER_CW - 0.10) + max(zs_local) * h_sh + 0.025

    ls_aug = build_kalasha_astronomical_auger(
        scene, mats_dict, "CW_kalasha_auger_LS", root, (cx_tip, cy_tip, z_tip),
        length=1.45, r_core=0.13, r_flute=0.11, n_turns=2.5,
    )
    return (ls_aug, (0.0, 0.0, 1.0), +2), ls_aug


def build_zigzag_brass_stairs(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> tuple[bpy.types.Object, list[dict]]:
    """Dựng 6 vế khung máng Thang Cuốn Cơ Khí (`CW_zigzag_stairs`, có hộp bụng kín giấu bậc hồi & tấm lược đồng 2 đầu)
    cùng 78 bậc thang cuốn trượt ngang liên tục (`CW_esc_step_f{0..5}_{k}`, dùng chung 1 mesh `2-manifold` tiết kiệm tam giác!)."""
    mat_st = ["brass_gold", "brass_warm", "gunmetal"]
    bm = bmesh.new()

    fx0, fy0, fx1, fy1 = STAIR_FOOT_CW
    add_disjoint_box(bm, (0.5 * (fx0 + fx1), 0.5 * (fy0 + fy1), Z_DECK + 0.16), (fx1 - fx0, fy1 - fy0, 0.32), 1)

    for idx_ld, ((lx, ly), lz, (lsx, lsy)) in enumerate(landings_cw()):
        add_disjoint_box(bm, (lx, ly, lz - 0.38), (lsx, lsy, 0.76), 1)
        add_disjoint_box(bm, (lx, ly, lz + 0.03), (lsx - 0.16, lsy - 0.16, 0.06), 0)
        h_col = max(1.0, (lz - 0.76) - Z_DECK)
        # Đặt trụ đỡ cả L1 và L_top lùi về mép Nam chiếu nghỉ để nhường thoáng không gian dưới bụng thang cuốn E2 & E3!
        cy_col = ly - lsy * 0.34
        add_disjoint_box(bm, (lx, cy_col, Z_DECK + 0.5 * h_col), (0.58, 0.58, h_col), 2)
        if idx_ld == 0:
            # Lan can bảo vệ góc ngoặt vuông 90° tại chiếu nghỉ L1 (cạnh Nam & cạnh Đông)
            add_vedika_balustrade(bm, [(lx - lsx * 0.44, ly - lsy * 0.44), (lx + lsx * 0.44, ly - lsy * 0.44), (lx + lsx * 0.44, ly + lsy * 0.42)], lz, mat_rail=0, mat_post=1)
        elif idx_ld == 1:
            # Lan can bảo vệ mép Nam & đoạn mép Bắc ngoài miệng E3 tại Sảnh Chuyển Tiếp Thượng L_top
            add_vedika_balustrade(bm, [(lx - lsx * 0.45, ly - lsy * 0.44), (lx + lsx * 0.45, ly - lsy * 0.44)], lz, mat_rail=0, mat_post=1)
            add_vedika_balustrade(bm, [(lx - lsx * 0.45, ly + lsy * 0.44), (X_E3_CW - RAIL_OUT_CW - 0.12, ly + lsy * 0.44)], lz, mat_rail=0, mat_post=1)
            add_vedika_balustrade(bm, [(X_E3_CW + RAIL_OUT_CW + 0.12, ly + lsy * 0.44), (lx + lsx * 0.45, ly + lsy * 0.44)], lz, mat_rail=0, mat_post=1)

    # Tạo 1 mesh bậc thang cuốn chuẩn (`2-manifold`, mặt bậc phẳng ngang có gờ lược đồng + cổ bậc đứng đặc)
    bm_step = bmesh.new()
    step_w = FLIGHT_W_CW - 0.14
    add_disjoint_box(bm_step, (0.0, 0.0, -0.05), (0.54, step_w, 0.10), 0)
    for gy_rib in (-0.16, 0.0, +0.16):
        add_disjoint_box(bm_step, (gy_rib, 0.0, 0.015), (0.055, step_w - 0.08, 0.03), 1)
    add_disjoint_box(bm_step, (-0.23, 0.0, -0.24), (0.08, step_w - 0.02, 0.34), 1)
    bmesh.ops.recalc_face_normals(bm_step, faces=bm_step.faces[:])
    uv_s = bm_step.loops.layers.uv.verify()
    for f in bm_step.faces:
        for lp in f.loops:
            lp[uv_s].uv = (lp.vert.co.x * 0.8, lp.vert.co.y * 0.8)
    step_mesh = bpy.data.meshes.new("CW_escalator_step_mesh")
    bm_step.to_mesh(step_mesh)
    bm_step.free()
    step_mesh.materials.append(mats_dict["brass_gold"])
    step_mesh.materials.append(mats_dict["aged_bronze"])

    step_counts = (15, 17, 22)
    escalator_rig: list[dict] = []

    for fi, ((ax, ay), za, (bx, by), zb) in enumerate(flights_cw()):
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        rz = math.atan2(dy, dx)
        ux, uy = dx / L, dy / L
        nx, ny = -uy, ux

        # 1. Hộp bụng máng thang cuốn kín (`2-manifold`, che kín 100% nhánh bậc thang hồi ngầm bên dưới!)
        add_disjoint_beam(bm, (ax, ay, za - 0.56), (bx, by, zb - 0.56), FLIGHT_W_CW + 0.16, 0.72, 2)
        add_disjoint_beam(bm, (ax, ay, za - 0.96), (bx, by, zb - 0.96), 0.76, 0.24, 0)

        # 2. Tấm lược đồng (`comb plates`) bọc kín miệng vào & miệng ra 2 đầu mỗi vế thang cuốn
        for ex_c, ey_c, ez_c in ((ax, ay, za), (bx, by, zb)):
            add_disjoint_box(bm, (ex_c, ey_c, ez_c - 0.14), (0.58, FLIGHT_W_CW + 0.10, 0.34), 0, rot_xyz=(0.0, 0.0, rz))

        # 3. Hai thành má đồng dày, tay vịn cuốn & trụ chóp đầu cầu thang
        for side in (-1.0, 1.0):
            off_x, off_y = nx * side * (FLIGHT_W_CW * 0.5 + 0.21), ny * side * (FLIGHT_W_CW * 0.5 + 0.21)
            add_disjoint_beam(bm, (ax + off_x, ay + off_y, za + 0.18), (bx + off_x, by + off_y, zb + 0.18), 0.42, 1.12, 1)
            add_disjoint_beam(bm, (ax + off_x, ay + off_y, za + 0.80), (bx + off_x, by + off_y, zb + 0.80), 0.46, 0.24, 0)
            for ex, ey, ez in ((ax + off_x, ay + off_y, za), (bx + off_x, by + off_y, zb)):
                add_disjoint_box(bm, (ex, ey, ez + 0.56), (0.44, 0.44, 1.12), 0, rot_xyz=(0.0, 0.0, rz))
                add_closed_lathe(
                    bm, Matrix.Translation((ex, ey, ez + 1.12)),
                    [(0.0, 0.0), (0.20, 0.04), (0.11, 0.26), (0.16, 0.38), (0.0, 0.64)],
                    8, 0, smooth=True,
                )

        # 4. Tạo các bậc thang cuốn chạy vòng khép kín dọc vế thang F{fi+1}
        n_st = step_counts[fi]
        q_step = Matrix.Rotation(rz, 4, "Z").to_quaternion()
        step_objs = []
        for k in range(n_st):
            sob = bpy.data.objects.new(f"CW_esc_step_f{fi}_{k}", step_mesh)
            sob.rotation_mode = "QUATERNION"
            sob.rotation_quaternion = q_step
            sob.parent = root
            scene.collection.objects.link(sob)
            step_objs.append(sob)
        escalator_rig.append({
            "flight_idx": fi,
            "a": (ax, ay, za),
            "b": (bx, by, zb),
            "rz": rz,
            "steps": step_objs,
        })

    truss_ob = finalize_bmesh_object(scene, mats_dict, bm, mat_st, "CW_zigzag_stairs", mon, uv_scale=0.44, merge_verts=False)
    return truss_ob, escalator_rig


def lift_elevation_at(u_periodic: float) -> float:
    """Quỹ đạo tịnh tiến thẳng đứng êm `C¹` có nhịp dừng đón-trả khách tại 2 trạm (`14,57 m <-> 25,54 m`, `seam = 0,000 mm`):
    - u ∈ [0.00, 0.10): dừng đón khách tại Trạm Hạ (14,57 m)
    - u ∈ [0.10, 0.45): nâng êm hình sin lên Trạm Thượng (25,54 m)
    - u ∈ [0.45, 0.60): dừng trả khách tại Sảnh Thượng L_top (25,54 m)
    - u ∈ [0.60, 0.95): hạ êm hình sin về Trạm Hạ (14,57 m)
    - u ∈ [0.95, 1.00]: dừng ổn định tại Trạm Hạ (14,57 m)
    """
    u = u_periodic % 1.0
    if u < 0.10:
        s = 0.0
    elif u < 0.45:
        s = 0.5 * (1.0 - math.cos(math.pi * (u - 0.10) / 0.35))
    elif u < 0.60:
        s = 1.0
    elif u < 0.95:
        s = 0.5 * (1.0 + math.cos(math.pi * (u - 0.60) / 0.35))
    else:
        s = 0.0
    return Z_LIFT_BOT + (Z_LIFT_TOP - Z_LIFT_BOT) * s


def build_vertical_platform_elevator(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> dict:
    """Dựng Chặng 2 (Phương Án A — Sửa triệt để lỗi #2):
    Hệ Thống Bàn Nâng Đứng Thẳng Đứng `0°` + Quả Đối Trọng Ngược Pha + Đôi Puli Ròng Rọc Đỉnh Tháp & Bánh Răng Thanh Răng:
    - Puli ròng rọc treo cao tại `z = 31,35 m` (trên đỉnh lồng nâng cực đại `28,32 m` tới hơn `3,0 m` -> `0%` khả năng đụng puli!).
    - Bàn nâng `3,60 × 3,20 m` luôn phẳng ngang `0°`, trượt thuần thẳng đứng theo 4 cột ray dẫn hướng từ Hành Lang Hạ (14,57 m) lên Sảnh L_top (25,54 m).
    """
    mat_st = ["brass_warm", "aged_bronze", "brass_gold", "gunmetal", "steel_bright"]
    bm_tw = bmesh.new()

    # 1. Hành Lang Đón Hạ (z = 14,57 m) mở rộng phía Tây Sân Miếu Thấp dẫn thẳng vào cửa Đông Bàn Nâng Đứng
    gal_x0, gal_x1 = 9.94, 12.22
    gal_y0, gal_y1 = -17.70, -12.15
    add_molded_metal_plinth(bm_tw, gal_x0, gal_y0, gal_x1, gal_y1, Z_LOWER_CW - 1.22, Z_LOWER_CW, mat_wall=0, mat_trim=1, mat_deck=1, cornice=True)
    # Trụ đỡ góc Nam hành lang đón
    h_gal_col = (Z_LOWER_CW - 1.22) - Z_DECK
    add_disjoint_box(bm_tw, (11.05, -16.95, Z_DECK + 0.5 * h_gal_col), (0.54, 0.54, h_gal_col), 3)
    # Lan can bảo vệ quanh hành lang đón (chừa cửa Đông thông vào Sân Miếu Thấp & cửa Tây bước thẳng vào Bàn Nâng Đứng y ∈ [-17.45, -14.55])
    add_vedika_balustrade(bm_tw, [(12.05, -15.25), (12.05, -17.48), (10.12, -17.48)], Z_LOWER_CW, mat_rail=2, mat_post=0)
    add_vedika_balustrade(bm_tw, [(12.05, -12.35), (10.12, -12.35), (10.12, -14.42)], Z_LOWER_CW, mat_rail=2, mat_post=0)

    # 2. Khung Tháp 4 Cột Dẫn Hướng Bàn Nâng + 2 Cột Ray Đối Trọng Phía Sau + Cầu Đỉnh Tháp Đỡ Đôi Puli (z = 31,35 m)
    col_xs = (X_LIFT_CW - 2.06, X_LIFT_CW + 2.06)     # (5.59, 9.71) -> khe hở >= 8 cm kể cả đai cột 0,36 m với Bàn nâng x ∈ [5.85, 9.45]
    col_ys = (Y_LIFT_CW - 1.84, Y_LIFT_CW + 1.84)     # (-17.84, -14.16) -> khe hở >= 6 cm kể cả đai cột 0,36 m với Bàn nâng y ∈ [-17.60, -14.40]
    z_tw_top = 31.95
    h_tw = z_tw_top - Z_DECK
    for cx_t in col_xs:
        for cy_t in col_ys:
            add_disjoint_box(bm_tw, (cx_t, cy_t, Z_DECK + 0.5 * h_tw), (0.24, 0.24, h_tw), 3)
            add_disjoint_box(bm_tw, (cx_t, cy_t, Z_DECK + 0.25), (0.48, 0.48, 0.50), 1)
            for zb_ring in (14.57, 20.05, 25.54, 30.65):
                add_disjoint_box(bm_tw, (cx_t, cy_t, zb_ring), (0.36, 0.36, 0.22), 2)

    # Hai cột ray dẫn hướng Quả Đối Trọng phía sau (y = Y_CW_BLOCK = -10.80, x = 7.65 ± 1.12 -> khe hở 18 cm với Đối trọng!)
    cw_rail_xs = (X_LIFT_CW - 1.12, X_LIFT_CW + 1.12)
    h_cw_rail = 31.35 - Z_DECK
    for rx_cw in cw_rail_xs:
        add_disjoint_box(bm_tw, (rx_cw, Y_CW_BLOCK, Z_DECK + 0.5 * h_cw_rail), (0.20, 0.22, h_cw_rail), 4)
        add_disjoint_box(bm_tw, (rx_cw, Y_CW_BLOCK, Z_DECK + 0.22), (0.42, 0.42, 0.44), 1)
    # Thanh giằng ngang ở các tầng phía Bắc khung đối trọng (y = Y_CW_BLOCK + 0.62 = -10.18, hoàn toàn ngoài vùng trượt của đối trọng!)
    for zz_br in (11.0, 16.5, 22.0, 27.5, 31.35):
        add_disjoint_beam(bm_tw, (col_xs[0], -10.18, zz_br), (col_xs[1], -10.18, zz_br), 0.24, 0.24, 1)
    for cx_t in col_xs:
        add_disjoint_beam(bm_tw, (cx_t, col_ys[1], 31.35), (cx_t, -10.18, 31.35), 0.32, 0.42, 1)
        add_disjoint_beam(bm_tw, (cx_t, col_ys[0], 31.35), (cx_t, col_ys[1], 31.35), 0.32, 0.42, 1)
        add_disjoint_beam(bm_tw, (cx_t, col_ys[1], 20.05), (cx_t, -10.18, 20.05), 0.22, 0.26, 3)
    add_disjoint_beam(bm_tw, (col_xs[0], col_ys[0], 31.80), (col_xs[1], col_ys[0], 31.80), 0.26, 0.32, 2)

    # Gối ổ trục đồng đỡ 2 Puli Ròng Rọc Đỉnh Tháp (dừng ở x = 7.65 ± 0.42 -> cách may-ơ puli ±0.32 tới 10 cm, 0 va chạm BVH!)
    for sy_sh in (Y_SHEAVE_FRONT, Y_SHEAVE_REAR):
        add_disjoint_beam(bm_tw, (col_xs[0], sy_sh, Z_SHEAVE_AXLE), (X_LIFT_CW - 0.42, sy_sh, Z_SHEAVE_AXLE), 0.30, 0.34, 2)
        add_disjoint_beam(bm_tw, (X_LIFT_CW + 0.42, sy_sh, Z_SHEAVE_AXLE), (col_xs[1], sy_sh, Z_SHEAVE_AXLE), 0.30, 0.34, 2)

    # Gối đỡ Bánh răng Pinion ăn khớp thanh răng sau lưng Bàn nâng (tâm pinion tại (7.65, -13.48, 20.05), dày 320 mm -> may-ơ ±0.23 m)
    y_pinion = -13.48
    z_pinion = 20.05
    add_disjoint_beam(bm_tw, (col_xs[0], -12.50, z_pinion), (col_xs[1], -12.50, z_pinion), 0.26, 0.30, 1)
    for sgn_px in (-1.0, +1.0):
        px_b = X_LIFT_CW + sgn_px * 0.40
        add_disjoint_beam(bm_tw, (px_b, -12.50, z_pinion), (px_b, y_pinion - 0.08, z_pinion), 0.18, 0.24, 2)

    finalize_bmesh_object(scene, mats_dict, bm_tw, mat_st, "CW_lift_tower_and_stations", mon, uv_scale=0.44, merge_verts=False)

    # 3. Bàn Nâng Đứng Vệ Đà (`CW_vertical_lift_platform`, 3,60 × 3,20 m, luôn giữ phẳng ngang `0°`, mở thông cửa Đông & cửa Tây!)
    bm_pl = bmesh.new()
    add_molded_metal_plinth(bm_pl, -1.80, -1.60, +1.80, +1.60, -0.44, 0.0, mat_wall=0, mat_trim=1, mat_deck=1, cornice=False)
    add_disjoint_box(bm_pl, (0.0, 0.0, 0.02), (3.44, 3.04, 0.04), 2)
    # Lan can an toàn cạnh Nam & cạnh Bắc (chừa thoáng 100% cửa Đông đón khách ở 14,57 m & cửa Tây trả khách ở 25,54 m!)
    add_vedika_balustrade(bm_pl, [(-1.62, -1.44), (+1.62, -1.44)], 0.0, mat_rail=2, mat_post=0)
    add_vedika_balustrade(bm_pl, [(-1.62, +1.44), (+1.62, +1.44)], 0.0, mat_rail=2, mat_post=0)
    # 4 cột đồng tiện góc bàn nâng + khung dầm treo đỉnh cao 2,68 m (cách đáy Puli 30,11 m tới > 1,75 m ngay cả ở đỉnh hành trình!)
    for sx_p in (-1.62, +1.62):
        for sy_p in (-1.44, +1.44):
            add_horological_column(bm_pl, sx_p, sy_p, 0.0, 2.46, r=0.11, mat_col=2, mat_cap=1)
        add_disjoint_beam(bm_pl, (sx_p, -1.50, 2.54), (sx_p, +1.50, 2.54), 0.18, 0.18, 1)
    for sy_p in (-1.44, +1.44):
        add_disjoint_beam(bm_pl, (-1.68, sy_p, 2.54), (+1.68, sy_p, 2.54), 0.18, 0.18, 1)
    add_disjoint_beam(bm_pl, (-1.68, 0.0, 2.64), (+1.68, 0.0, 2.64), 0.24, 0.22, 2)
    add_disjoint_box(bm_pl, (0.0, 0.0, 2.74), (0.62, 0.44, 0.16), 2)
    # Thanh răng đồng thẳng đứng gắn sau lưng Bàn nâng (y_loc = +1.67 -> world y = -14.33, cách mũi răng Pinion -14.25 đúng 8 cm!)
    add_disjoint_box(bm_pl, (0.0, +1.64, 1.08), (0.28, 0.10, 2.92), 1)
    for kz_rk in range(16):
        zz_t = -0.26 + kz_rk * 0.18
        add_disjoint_box(bm_pl, (0.0, +1.71, zz_t), (0.26, 0.07, 0.08), 2)

    lift_plat_ob = finalize_bmesh_object(
        scene, mats_dict, bm_pl, mat_st, "CW_vertical_lift_platform", root,
        uv_scale=0.45, location=(X_LIFT_CW, Y_LIFT_CW, Z_LIFT_BOT), merge_verts=False,
    )

    # 4. Quả Đối Trọng Đồng Đúc Khắc Rãnh (`CW_lift_counterweight`, chuyển động ngược chiều cân bằng tải trọng Bàn nâng!)
    bm_cw = bmesh.new()
    add_disjoint_box(bm_cw, (0.0, 0.0, 0.0), (1.58, 0.86, 2.16), 1)
    for kz_c in (-0.72, -0.24, +0.24, +0.72):
        add_disjoint_box(bm_cw, (0.0, 0.0, kz_c), (1.68, 0.94, 0.24), 2)
    add_disjoint_box(bm_cw, (0.0, 0.0, 1.16), (0.58, 0.42, 0.16), 2)
    lift_cw_ob = finalize_bmesh_object(
        scene, mats_dict, bm_cw, mat_st, "CW_lift_counterweight", root,
        uv_scale=0.50, location=(X_LIFT_CW, Y_CW_BLOCK, Z_LIFT_TOP), merge_verts=False,
    )

    # 5. Đôi Puli Ròng Rọc Rãnh Đôi Đỉnh Tháp (`CW_lift_sheave_front`, `CW_lift_sheave_rear`) & Bánh Răng Pinion (`CW_lift_rack_pinion`)
    sheave_front_ob = build_manifold_gear(
        scene, mats_dict,
        {
            "id": "lift_sheave_front", "style": "pulley_sheave",
            "module": 52.0, "teeth": 42, "groove_root_m": 1.08, "flange_radius_m": 1.24, "thickness_mm": 480.0,
        },
        root,
    )
    sheave_rear_ob = build_manifold_gear(
        scene, mats_dict,
        {
            "id": "lift_sheave_rear", "style": "pulley_sheave",
            "module": 52.0, "teeth": 42, "groove_root_m": 1.08, "flange_radius_m": 1.24, "thickness_mm": 480.0,
        },
        root,
    )
    rack_pinion_ob = build_manifold_gear(
        scene, mats_dict,
        {
            "id": "lift_rack_pinion", "style": "spoked_6", "chunky_stair_gear": True,
            "module": 56.0, "teeth": 24, "thickness_mm": 320.0,
        },
        root,
    )
    q_ax_x = gk.axis_matrix((1.0, 0.0, 0.0)).to_quaternion()
    sheave_front_ob.location = (X_LIFT_CW, Y_SHEAVE_FRONT, Z_SHEAVE_AXLE)
    sheave_front_ob.rotation_quaternion = q_ax_x
    sheave_rear_ob.location = (X_LIFT_CW, Y_SHEAVE_REAR, Z_SHEAVE_AXLE)
    sheave_rear_ob.rotation_quaternion = q_ax_x
    rack_pinion_ob.location = (X_LIFT_CW, y_pinion, z_pinion)
    rack_pinion_ob.rotation_quaternion = q_ax_x

    # 6. Cáp Kéo Ròng Rọc Đôi (`CW_lift_haul_cables` vắt qua đỉnh 2 puli + 2 nhánh cáp đứng co giãn chính xác theo Bàn nâng & Đối trọng!)
    cab_xs = (X_LIFT_CW - 0.103, X_LIFT_CW + 0.103)
    bm_top_cab = bmesh.new()
    n_q = 10
    arch_yz: list[tuple[float, float]] = []
    for k in range(n_q + 1):
        a = math.pi - 0.5 * math.pi * (k / n_q)   # từ nhánh Nam (pi) vắt lên đỉnh Puli Trước (pi/2)
        arch_yz.append((Y_SHEAVE_FRONT + SHEAVE_R_CABLE * math.cos(a), Z_SHEAVE_AXLE + SHEAVE_R_CABLE * math.sin(a)))
    for k in range(n_q + 1):
        a = 0.5 * math.pi - 0.5 * math.pi * (k / n_q)  # từ đỉnh Puli Sau (pi/2) vắt xuống nhánh Bắc (0)
        arch_yz.append((Y_SHEAVE_REAR + SHEAVE_R_CABLE * math.cos(a), Z_SHEAVE_AXLE + SHEAVE_R_CABLE * math.sin(a)))
    for xc_w in cab_xs:
        add_u_pipe_bm(bm_top_cab, [(xc_w, y_pt, z_pt) for y_pt, z_pt in arch_yz], radius=0.032, mat_idx=0, n_seg=8)
    finalize_bmesh_object(scene, mats_dict, bm_top_cab, ["steel_bright"], "CW_lift_haul_cables", mon, uv_scale=1.1, merge_verts=False)

    def _build_unit_drop_cable(nm: str, y_drop: float) -> bpy.types.Object:
        bm_d = bmesh.new()
        for dx_c in (-0.103, +0.103):
            add_closed_lathe(
                bm_d, Matrix.Translation((dx_c, 0.0, 0.0)),
                [(0.0, -1.0), (0.032, -1.0), (0.032, 0.0), (0.0, 0.0)],
                8, 0, smooth=True,
            )
        return finalize_bmesh_object(
            scene, mats_dict, bm_d, ["steel_bright"], nm, root,
            uv_scale=1.0, location=(X_LIFT_CW, y_drop, Z_SHEAVE_AXLE - 0.02), merge_verts=False,
        )

    lift_drop_ob = _build_unit_drop_cable("CW_lift_cable_drop", Y_LIFT_CW)
    cw_drop_ob = _build_unit_drop_cable("CW_cw_cable_drop", Y_CW_BLOCK)

    return {
        "platform": lift_plat_ob,
        "counterweight": lift_cw_ob,
        "sheave_front": sheave_front_ob,
        "sheave_rear": sheave_rear_ob,
        "rack_pinion": rack_pinion_ob,
        "lift_cable_drop": lift_drop_ob,
        "cw_cable_drop": cw_drop_ob,
        "r_pinion_pitch": 0.672,
    }


def build_escalator_drive_arbors(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    mon: bpy.types.Object,
    spec: dict,
) -> bpy.types.Object:
    """Đúc các trục gắn đồng cổ & trụ đỡ từ tâm toàn bộ dàn bánh răng truyền động vào vách núi/boong thép (`0` bánh răng lơ lửng!)."""
    bm = bmesh.new()
    for g in spec["gears"]:
        if g["zone"] != "cliff_gorge_train" or g.get("style") == "pulley_sheave":
            continue
        cx, cy, cz = g["center_m"]
        ax = Vector(g["axis"]).normalized()
        thk = float(g.get("thickness_mm", 680.0)) * MM
        p_start = Vector((cx, cy, cz)) - ax * (thk * 0.72 + 0.05)
        if abs(ax.z) > 0.9:
            p_end = Vector((cx, cy, Z_DECK + 0.04))
            add_disjoint_beam(bm, tuple(p_start), tuple(p_end), 0.50, 0.50, 0)
        elif abs(ax.x) > 0.9:
            # Các bánh răng dưới bụng E2 & E3 (axis = +X): tay đỡ ngắn 0,55 m sang bên rồi chống thẳng xuống boong hoặc neo vào vách núi +Y
            p_elbow = p_start - ax * 0.50
            add_disjoint_beam(bm, tuple(p_start), tuple(p_elbow), 0.46, 0.46, 0)
            if cz < 14.0:
                add_disjoint_beam(bm, tuple(p_elbow), (p_elbow.x, p_elbow.y, Z_DECK + 0.04), 0.46, 0.46, 0)
            else:
                add_disjoint_beam(bm, tuple(p_elbow), (p_elbow.x, p_elbow.y + 2.20, p_elbow.z + 0.45), 0.46, 0.46, 0)
        else:
            p_end = p_start - ax * 2.40
            add_disjoint_beam(bm, tuple(p_start), tuple(p_end), 0.52, 0.52, 0)
    return finalize_bmesh_object(scene, mats_dict, bm, ["aged_bronze"], "CW_escalator_arbors", mon, uv_scale=0.55, merge_verts=False)
