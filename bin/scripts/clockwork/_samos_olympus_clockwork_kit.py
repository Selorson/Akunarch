r"""
Bộ Kit Chế Tác Đồng Hồ Toàn Diện cho House E5 — Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus
(`_samos_olympus_clockwork_kit.py` — Chế độ C `horological_idle`, `8,0 s @ 24 fps`, `0,000° / 0,000 mm` giật).

Bám sát 1:1 tinh thần & bố cục `concept_house_e5_olympus_samos_clockwork_hero.jpg` (1024 × 1024, RMS camera = 5,49 px <= 6,0 px)
và kế thừa tinh hoa mạng đi bộ & kiến trúc của Bản thật (`v7b`):
1. Hai Bể Biển Sóng Đồng Samos bậc thang trực giao (`CW_samos_sea_frame` + `CW_samos_sea_glass` `2-manifold`)
   + 6 dải sóng đồng vàng uốn lượn chuyển động (`CW_samos_wave_L0..2`, `CW_samos_wave_R0..2` `2-manifold`)
   + 4 guồng nước đồng 8 nan dưới 4 thác ngọc lam + Thuyền chiến đồng Trireme dập dềnh & 2 hàng mái chèo quạt nước.
2. Khung máy thép phay xước bắt ốc (`CW_chassis_body` `2-manifold`, `0` chia ô gạch) + 4 bảng đồng trơn (`0` chữ)
   + Giàn cắt kéo chữ X thép tôi xanh (`CW_scissor_linkage`) + 7 Trục vít me xoắn (`3` ngang + `4` trục vít thẳng đứng nâng núi).
3. Khối Núi Thép Bạc Đa Diện Phay Xước (`CW_olympus_metal_massif` `2-manifold`, `smooth = False`) khoét hốc sạch 100% quanh bánh răng.
4. Quảng trường Sao Mặt Trời Học viện Pythagoras (`CW_pythagoras_sunburst_rotor` 16 tia xoay ngược chiều vành độ `CW_g_pythagoras_plaza_ring`),
   vòng 26 cột Exedra, đài phun Hải Mã vàng, dàn bánh răng cầu thang phải bản dày & Rotunda 2 tầng vòm bạc 16 sườn đóng kín.
5. Trống cơ khí khắc chìa khóa vàng 2 tầng + Cổ thụ hoa tím dây bạc tròn đầy `360°` (`canopy_xy_aspect >= 0,92`, `0` ống cành phụ giả).
6. Đại Điện Vòm Vàng Olympus `6 × 10` cột (`20` cột rãnh đồng vàng + `8` trụ cột trục vít xoắn đôi tự xoay), `5 + 3` bánh răng trán tường ăn khớp,
   mái giáp đồng phay đứng đóng kín, Mái Vòm Vàng `20` sườn đóng kín khắc bản đồ sao (`Zero Blooming Petals`, `Zero Forced Crystals`),
   `2` vành bánh răng thiên văn đồng vàng xoay ngược chiều quanh chân vòm + Chóp cơ khí mũi khoan thiên văn tự xoay.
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
import gear_kit_blender as gk
from gear_math import outer_radius, root_radius

MM = 0.001
SCULPT_DIR = Path(r"E:\Akunarch\projects\singularity-samos-olympus\parts")

# ---------------- Hằng số Hình học 3D Đã Giải Từ `camfit_mech.py` (RMS = 5,49 px) ----------------
X_AX = -2.30
YF = 36.30
YB = 55.56
HALF_COL_X = 6.20
NCOL_FRONT = 6
NCOL_SIDE = 10

Z_SEA = 0.00
Z_SEA_BOT = -3.32
Z_DECK = 2.15

Z_PLAZA = 12.10
PLAZA_C = (-0.20, 19.10)
PLAZA_R = 10.90
LOBE_C = (0.15, 9.95)
LOBE_R = 4.30
EX_R_OUT, EX_R_IN, EX_R_COL = 10.15, 6.65, 7.45
EX_A0, EX_A1 = math.radians(-33.0), math.radians(193.0)
EX_COL_H = 3.00
N_EX_COLS = 26

ROT_C = (-17.80, 22.10)
ROT_TERRACE_R = 6.65
ROT_DRUM_R = 4.45
ROT_LOWER_H = 4.85
ROT_UPPER_H = 2.20
ROT_DOME_R = 4.25

EXIT_C, EXIT_R = (12.60, 17.60), 4.25

Z_TERRACE = 23.85
Z_TREE = 25.15
Z_TEMPLE = 27.65

PODIUM = (X_AX - 7.55, 34.70, X_AX + 7.55, 57.40)
TERRACE_RECT = (X_AX - 8.10, 29.00, X_AX + 8.10, 35.10)
LEFT_GALLERY = (-16.80, 42.20, PODIUM[0], 57.40)
APRON_R = (PODIUM[2], 34.70, 11.20, 57.40)
LANDING_R = (8.80, 35.10, 16.30, 41.20)

TREE_C = (15.40, 44.50)
TREE_R = 6.95
TREE_DRUM_R = 3.82
TREE_DRUM_TOP_H = 2.45

STAIR_CENTRAL = dict(x=X_AX, y0=30.65, z0=Z_TERRACE, y1=34.70, z1=Z_TEMPLE, w=7.50)
STAIR_LEFT = dict(x=-14.40, y0=27.60, z0=Z_PLAZA, y1=42.60, z1=Z_TEMPLE, w=3.20)
STAIR_RIGHT = dict(x=12.80, y0=20.40, z0=Z_PLAZA, y1=35.10, z1=Z_TREE, w=3.20)
STAIR_TREE_SIDE = dict(y=39.60, x0=PODIUM[2], z0=Z_TEMPLE, x1=8.60, z1=Z_TREE, w=4.60)

STATUE_POS = {"S1": (X_AX - 6.15, 32.25), "S2": (X_AX + 6.15, 32.25)}
GATE_COLS = [
    (STAIR_RIGHT["x"] - (STAIR_RIGHT["w"] * 0.5 + 0.34), STAIR_RIGHT["y1"] + 0.38),
    (STAIR_RIGHT["x"] + (STAIR_RIGHT["w"] * 0.5 + 0.34), STAIR_RIGHT["y1"] + 0.38),
]

Y_DOME = 47.40
R_PANTHEON_DRUM = 5.35
R_PANTHEON_DOME = 5.55
H_PANTHEON_DOME = 4.10

# Toạ độ 2 Bể Biển Sóng Đồng Samos bậc thang trực giao (khớp camfit_mech_overlay.png):
SEA_XL0 = -16.10
SEA_XL1 = 12.70
SEA_YL0 = 0.78
SEA_XR1 = 23.10
SEA_YR0 = 18.60
SEA_YR1 = 45.60

SHIP_CENTER = (17.95, 32.80)
SHIP_LEN = 12.20
SHIP_YAW = math.radians(93.5)   # Mũi hướng về trước (-Y: -86.5° hay stern->bow: đặt bow tại -Y)

# Camera Hero vector tia nhìn (để kiểm tán cây & hướng đối diện)
HERO_CAM_LOC = Vector((118.773, -101.077, 108.369))
HERO_CAM_TGT = Vector((-1.247, 34.016, 12.965))
HERO_FWD = (HERO_CAM_TGT - HERO_CAM_LOC).normalized()


# ==============================================================================
# 1. TIỆN ÍCH BMESH KHÉP KÍN `2-MANIFOLD` TUYỆT ĐỐI (`open_edges == 0`)
# ==============================================================================

def finalize_bmesh_object(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    bm: bmesh.types.BMesh,
    mat_names: list[str],
    name: str,
    parent: bpy.types.Object | None,
    uv_scale: float = 0.36,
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


def add_disjoint_prism(
    bm: bmesh.types.BMesh,
    poly_2d: list[tuple[float, float]],
    z0: float,
    z1: float,
    mat_side: int,
    mat_top: int | None = None,
    mat_bot: int | None = None,
    M: Matrix | None = None,
) -> list[bmesh.types.BMFace]:
    if mat_top is None:
        mat_top = mat_side
    if mat_bot is None:
        mat_bot = mat_side
    area2 = sum(
        poly_2d[i][0] * poly_2d[(i + 1) % len(poly_2d)][1] - poly_2d[(i + 1) % len(poly_2d)][0] * poly_2d[i][1]
        for i in range(len(poly_2d))
    )
    pts = list(poly_2d) if area2 >= 0 else list(reversed(poly_2d))
    zlo, zhi = (z0, z1) if z0 < z1 else (z1, z0)
    xf = M if M is not None else Matrix.Identity(4)
    va = [bm.verts.new(xf @ Vector((x, y, zlo))) for x, y in pts]
    vb = [bm.verts.new(xf @ Vector((x, y, zhi))) for x, y in pts]
    n = len(pts)
    f_bot = bm.faces.new(va[::-1])
    f_bot.material_index = mat_bot
    f_top = bm.faces.new(vb)
    f_top.material_index = mat_top
    created = [f_bot, f_top]
    for i in range(n):
        j = (i + 1) % n
        fc = bm.faces.new((va[i], va[j], vb[j], vb[i]))
        fc.material_index = mat_side
        fc.smooth = False
        created.append(fc)
    # Triangulate nắp đa giác lõm để không bị lật mặt
    bmesh.ops.triangulate(bm, faces=[f_bot, f_top])
    return created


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


def add_annular_collar_bm(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    r_in: float,
    r_out: float,
    seg: int,
    mat_idx: int,
    smooth: bool = True,
) -> None:
    bo = [bm.verts.new((cx + r_out * math.cos(2 * math.pi * k / seg), cy + r_out * math.sin(2 * math.pi * k / seg), z0)) for k in range(seg)]
    to = [bm.verts.new((cx + r_out * math.cos(2 * math.pi * k / seg), cy + r_out * math.sin(2 * math.pi * k / seg), z1)) for k in range(seg)]
    bi = [bm.verts.new((cx + r_in * math.cos(2 * math.pi * k / seg), cy + r_in * math.sin(2 * math.pi * k / seg), z0)) for k in range(seg)]
    ti = [bm.verts.new((cx + r_in * math.cos(2 * math.pi * k / seg), cy + r_in * math.sin(2 * math.pi * k / seg), z1)) for k in range(seg)]
    for k in range(seg):
        kn = (k + 1) % seg
        for quad in ((bo[k], bo[kn], to[kn], to[k]), (bi[kn], bi[k], ti[k], ti[kn]), (to[k], to[kn], ti[kn], ti[k]), (bi[kn], bi[k], bo[k], bo[kn])):
            fc = bm.faces.new(quad)
            fc.material_index = mat_idx
            fc.smooth = smooth


def add_arc_solid_bm(
    bm: bmesh.types.BMesh,
    center_xy: tuple[float, float],
    r_in: float,
    r_out: float,
    a0: float,
    a1: float,
    z0: float,
    z1: float,
    n_seg: int,
    mat_side: int,
    mat_top: int | None = None,
) -> None:
    if mat_top is None:
        mat_top = mat_side
    cx, cy = center_xy
    vo0, vo1, vi0, vi1 = [], [], [], []
    for k in range(n_seg + 1):
        a = a0 + (a1 - a0) * k / float(n_seg)
        ca, sa = math.cos(a), math.sin(a)
        vo0.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z0)))
        vo1.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z1)))
        vi0.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z0)))
        vi1.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z1)))
    for k in range(n_seg):
        bm.faces.new((vo0[k], vo0[k + 1], vo1[k + 1], vo1[k])).material_index = mat_side
        bm.faces.new((vi0[k + 1], vi0[k], vi1[k], vi1[k + 1])).material_index = mat_side
        bm.faces.new((vo1[k], vo1[k + 1], vi1[k + 1], vi1[k])).material_index = mat_top
        bm.faces.new((vo0[k + 1], vo0[k], vi0[k], vi0[k + 1])).material_index = mat_side
    bm.faces.new((vo0[0], vo1[0], vi1[0], vi0[0])).material_index = mat_side
    bm.faces.new((vo0[n_seg], vi0[n_seg], vi1[n_seg], vo1[n_seg])).material_index = mat_side


def add_arc_profile_bm(
    bm: bmesh.types.BMesh,
    center_xy: tuple[float, float],
    a0: float,
    a1: float,
    profile_rz: list[tuple[float, float]],
    n_seg: int,
    mat_edges: list[int] | int,
    mat_cap: int | None = None,
    smooth: bool = False,
) -> None:
    """Quét tiết diện đa giác kín `(r, z)` dọc cung `[a0, a1]` quanh `center_xy` (`2-manifold` tuyệt đối, có 2 nắp đầu hồi)."""
    area2 = sum(
        profile_rz[i][0] * profile_rz[(i + 1) % len(profile_rz)][1]
        - profile_rz[(i + 1) % len(profile_rz)][0] * profile_rz[i][1]
        for i in range(len(profile_rz))
    )
    pts = list(profile_rz) if area2 > 0 else list(reversed(profile_rz))
    m = len(pts)
    if isinstance(mat_edges, int):
        edge_mats = [mat_edges] * m
    else:
        edge_mats = list(mat_edges) if area2 > 0 else list(reversed(mat_edges))
    cap_m = edge_mats[0] if mat_cap is None else mat_cap

    cx, cy = center_xy
    rings: list[list[bmesh.types.BMVert]] = []
    for k in range(n_seg + 1):
        a = a0 + (a1 - a0) * k / float(n_seg)
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((cx + r * ca, cy + r * sa, z)) for r, z in pts])

    sgn_a = 1 if (a1 >= a0) else -1
    for k in range(n_seg):
        ra, rb = rings[k], rings[k + 1]
        for i in range(m):
            j = (i + 1) % m
            quad = (ra[i], ra[j], rb[j], rb[i]) if sgn_a < 0 else (ra[j], ra[i], rb[i], rb[j])
            fc = bm.faces.new(quad)
            fc.material_index = edge_mats[i % len(edge_mats)]
            fc.smooth = smooth

    f_start = bm.faces.new(rings[0] if sgn_a > 0 else rings[0][::-1])
    f_start.material_index = cap_m
    f_end = bm.faces.new(rings[-1][::-1] if sgn_a > 0 else rings[-1])
    f_end.material_index = cap_m
    bmesh.ops.triangulate(bm, faces=[f_start, f_end])


def add_curved_3d_greek_key_band_bm(
    bm: bmesh.types.BMesh,
    center_xy: tuple[float, float],
    r_base: float,
    dr: float,
    z0: float,
    z1: float,
    n_units: int,
    mat_idx: int,
) -> int:
    """Đúc nổi 3D họa tiết Chìa Khóa Hy Lạp (`Greek-Key Meander` xoắn ốc cổ điển `2-manifold`) ôm quanh thân chậu/trống đồng!"""
    cx, cy = center_xy
    h = z1 - z0
    bar_z = h * 0.145
    faces_before = len(bm.faces)

    # Hai đường viền chạy suốt trên & dưới dải hoa văn chìa khóa
    add_annular_collar_bm(bm, cx, cy, z0, z0 + bar_z, r_base - 0.02, r_base + dr, max(36, n_units * 3), mat_idx=mat_idx, smooth=False)
    add_annular_collar_bm(bm, cx, cy, z1 - bar_z, z1, r_base - 0.02, r_base + dr, max(36, n_units * 3), mat_idx=mat_idx, smooth=False)

    d_ang = 2.0 * math.pi / float(n_units)
    r_mid = r_base + 0.45 * dr
    thk_r = dr + 0.04
    arc_unit = r_mid * d_ang
    bar_u = min(bar_z * 1.05, arc_unit * 0.155)

    # Mỗi ô [0..1] x [0..1] (u theo góc, v theo chiều cao giữa 2 đường viền) vẽ móc xoắn ốc Meander 5 nét rời nhau 100% 2-manifold:
    z_in0 = z0 + bar_z + 0.02 * h
    z_in1 = z1 - bar_z - 0.02 * h
    hz = z_in1 - z_in0
    # Các đoạn hình chữ nhật con (u_center, u_len_frac, z_center_frac, z_len_frac) của móc Meander chuẩn Hy Lạp:
    segs_uv = [
        (0.14, 0.16, 0.42, 0.84),  # cột đứng trái mọc từ viền dưới lên 84%
        (0.46, 0.64, 0.78, 0.18),  # xà ngang trên chạy sang phải
        (0.76, 0.16, 0.50, 0.58),  # cột đứng phải thả xuống
        (0.57, 0.38, 0.26, 0.18),  # móc ngang dưới quay ngược vào tâm
        (0.42, 0.16, 0.44, 0.26),  # mấu khóa đứng giữa tâm xoắn ốc
    ]
    for ku in range(n_units):
        a_start = ku * d_ang
        for uc, ul, vc, vl in segs_uv:
            ang = a_start + uc * d_ang
            px = cx + r_mid * math.cos(ang)
            py = cy + r_mid * math.sin(ang)
            pz = z_in0 + vc * hz
            w_tan = max(bar_u, ul * arc_unit)
            h_ver = max(bar_z * 0.85, vl * hz)
            add_disjoint_box(bm, (px, py, pz), (thk_r, w_tan, h_ver), mat_idx=mat_idx, rot_xyz=(0.0, 0.0, ang))
    return len(bm.faces) - faces_before


def add_slotted_screw_bm(bm: bmesh.types.BMesh, x: float, y: float, z: float, r: float, mat_head: int, mat_slot: int) -> None:
    add_closed_lathe(
        bm, Matrix.Translation((x, y, z)),
        [(0.0, 0.0), (r, 0.0), (r, 0.14 * r), (0.82 * r, 0.24 * r), (0.0, 0.26 * r)],
        12, mat_idx=mat_head, smooth=False,
    )
    add_disjoint_box(bm, (x, y, z + 0.25 * r), (1.55 * r, 0.24 * r, 0.10 * r), mat_idx=mat_slot, rot_xyz=(0.0, 0.0, 0.65))


def add_fluted_column_bm(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z0: float,
    h: float,
    r: float,
    mat_shaft: int,
    mat_cap: int,
    flutes: int = 10,
) -> None:
    M = Matrix.Translation((cx, cy, z0))
    # Đế cột tròn bậc Attic (2-manifold)
    add_closed_lathe(
        bm, M,
        [(0.0, 0.0), (1.30 * r, 0.0), (1.30 * r, 0.045 * h), (1.14 * r, 0.065 * h), (1.05 * r, 0.095 * h), (0.0, 0.095 * h)],
        16, mat_idx=mat_cap, smooth=True,
    )
    # Thân cột rãnh khép kín 2 nắp
    n = flutes * 2
    k_rings = 5
    rings = []
    for q in range(k_rings + 1):
        t = q / float(k_rings)
        zz = 0.090 * h + 0.775 * h * t
        rs = r * (1.0 - 0.11 * t + 0.03 * math.sin(math.pi * t))
        ring = []
        for k in range(n):
            rk = rs * (1.0 if k % 2 == 0 else 0.89)
            ang = 2.0 * math.pi * k / float(n)
            ring.append(bm.verts.new((cx + rk * math.cos(ang), cy + rk * math.sin(ang), z0 + zz)))
        rings.append(ring)
    for ra, rb in zip(rings, rings[1:]):
        for k in range(n):
            kn = (k + 1) % n
            fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            fc.material_index = mat_shaft
            fc.smooth = False
    cb = bm.verts.new((cx, cy, z0 + 0.090 * h))
    ct = bm.verts.new((cx, cy, z0 + 0.865 * h))
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new((cb, rings[0][kn], rings[0][k])).material_index = mat_shaft
        bm.faces.new((ct, rings[-1][k], rings[-1][kn])).material_index = mat_shaft
    # Đầu cột loe Echinus + bàn vuông Abacus
    add_closed_lathe(
        bm, M,
        [(0.0, 0.860 * h), (0.94 * r, 0.860 * h), (1.14 * r, 0.905 * h), (1.34 * r, 0.950 * h), (0.0, 0.950 * h)],
        16, mat_idx=mat_cap, smooth=True,
    )
    add_disjoint_box(bm, (cx, cy, z0 + 0.975 * h), (2.85 * r, 2.85 * r, 0.052 * h), mat_idx=mat_cap)


# ==============================================================================
# 2. BẢNG VẬT LIỆU PBR KIM KHÍ CHẾ TÁC ĐỒNG HỒ SÁNG RÕ (`metallic <= 0,84`)
# ==============================================================================

def _build_seamless_brushed_metal(
    name: str,
    base_lo: tuple[float, float, float],
    base_hi: tuple[float, float, float],
    metallic: float,
    rough_base: float,
    rough_var: float = 0.06,
    res: int = 512,
    emit_boost: float = 0.0,
) -> bpy.types.Material:
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    rng = np.random.default_rng(abs(hash(name)) % 100000)

    brush = np.zeros_like(x)
    for freq_y, freq_x, amp in ((1, 1, 0.28), (2, 1, 0.18), (1, 3, 0.16), (3, 2, 0.14), (5, 7, 0.08)):
        ph = rng.uniform(0.0, tau)
        brush += amp * np.sin(tau * (freq_x * x + freq_y * y) + ph + 0.4 * np.cos(tau * (freq_y * x - freq_x * y)))
    brush = (brush - brush.min()) / (np.ptp(brush) + 1e-6)

    c0 = np.array(base_lo, dtype=np.float32)
    c1 = np.array(base_hi, dtype=np.float32)
    col = c0[None, None, :] * (1.0 - brush[..., None]) + c1[None, None, :] * brush[..., None]

    ao = np.clip(0.90 + 0.10 * brush, 0.85, 1.0).astype(np.float32)
    rough = np.clip(rough_base + rough_var * (0.5 - brush), 0.16, 0.85).astype(np.float32)
    met = np.full((res, res), min(0.84, metallic), dtype=np.float32)
    orm = np.stack([ao, rough, met], axis=-1).astype(np.float32)

    gx = (np.roll(brush, -1, axis=1) - np.roll(brush, 1, axis=1)) * 0.26
    gy = (np.roll(brush, -1, axis=0) - np.roll(brush, 1, axis=0)) * 0.14
    nor = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    nor_01 = (0.5 + 0.5 * nor).astype(np.float32)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor_01, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    if emit_boost > 0.0:
        ei = kit.save_np_img(np.clip(col * 0.85, 0.0, 1.0), kit.BAKED_DIR / f"{name}_emit.jpg")
        return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.32, emit_img=ei, emit_strength=emit_boost)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.32)


def _build_engraved_celestial_gold_dome_mat(name: str = "CW_celestial_gold_dome") -> bpy.types.Material:
    """Vật liệu Vòm Vàng Khắc Bản Đồ Thiên Văn Hy Lạp (ô kinh vĩ tuyến đồng thau – bạc ấm như c4_olympus_pantheon_golden_dome.png)."""
    res = 1024
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    grid_u = np.abs(np.sin(tau * 10.0 * x))
    grid_v = np.abs(np.sin(tau * 6.0 * y))
    rings_astro = np.abs(np.sin(tau * 3.0 * np.hypot(x - 0.5, y - 0.5)))
    line_mask = np.clip((0.12 - np.minimum(grid_u, grid_v)) / 0.12, 0.0, 1.0)
    astro_mask = np.clip((0.09 - rings_astro) / 0.09, 0.0, 1.0) * 0.65
    pat = np.clip(line_mask + astro_mask, 0.0, 1.0)

    warm_silver_gold = np.array((0.68, 0.62, 0.46), dtype=np.float32)
    rich_gold = np.array((0.92, 0.70, 0.26), dtype=np.float32)
    swirl = 0.5 + 0.5 * np.sin(tau * (4.0 * x + 3.0 * y) + 1.2 * np.cos(tau * 5.0 * x))
    panel_col = warm_silver_gold * (0.65 + 0.35 * swirl[..., None]) * 0.82 + rich_gold * 0.26
    col = panel_col * (1.0 - pat[..., None]) + rich_gold[None, None, :] * pat[..., None]

    ao = np.clip(0.88 + 0.12 * pat, 0.82, 1.0).astype(np.float32)
    rough = np.clip(0.32 - 0.08 * pat + 0.04 * swirl, 0.20, 0.42).astype(np.float32)
    met = np.full((res, res), 0.82, dtype=np.float32)
    orm = np.stack([ao, rough, met], axis=-1).astype(np.float32)

    h_map = pat * 0.75 + swirl * 0.25
    gx = (np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)) * 0.85
    gy = (np.roll(h_map, -1, axis=0) - np.roll(h_map, 1, axis=0)) * 0.85
    nor = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)

    ci = kit.save_np_img(col.astype(np.float32), kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img((0.5 + 0.5 * nor).astype(np.float32), kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.65)


def _build_meander_metallic_mat(name: str, png_stem: str) -> bpy.types.Material:
    path = SCULPT_DIR / f"{png_stem}.png"
    img = bpy.data.images.load(str(path), check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    rgb = px.reshape(h, w, 4)[..., :3].copy()
    lum = rgb.mean(axis=-1)
    hi = np.clip((lum - lum.min()) / (np.ptp(lum) + 1e-6), 0.0, 1.0)
    dark_bronze = np.array((0.18, 0.13, 0.07), dtype=np.float32)
    bright_gold = np.array((0.92, 0.69, 0.25), dtype=np.float32)
    col = dark_bronze[None, None, :] * (1.0 - hi[..., None]) + bright_gold[None, None, :] * hi[..., None]
    orm = np.stack([
        np.clip(0.82 + 0.18 * hi, 0.80, 1.0),
        np.clip(0.40 - 0.14 * hi, 0.22, 0.45),
        np.full_like(hi, 0.80),
    ], axis=-1).astype(np.float32)
    gx = (np.roll(hi, -1, axis=1) - np.roll(hi, 1, axis=1)) * 1.3
    gy = (np.roll(hi, -1, axis=0) - np.roll(hi, 1, axis=0)) * 1.3
    nor = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    ci = kit.save_np_img(col.astype(np.float32), kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img((0.5 + 0.5 * nor).astype(np.float32), kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.75)


def _build_sea_glass_material(name: str = "CW_samos_turquoise_glass") -> bpy.types.Material:
    """Khối kính biển ngọc lam sâu mượt mà (`0` vân caro lặp ô!), chuyển sắc êm dịu như khối thủy tinh cắt cạnh trong Concept."""
    res = 512
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    swell = (
        0.50
        + 0.24 * np.sin(tau * (1.0 * x + 1.0 * y) + 0.6 * np.sin(tau * x))
        + 0.16 * np.cos(tau * (2.0 * x - 1.0 * y) + 0.5 * np.cos(tau * y))
    )
    swell = np.clip(swell, 0.0, 1.0)
    deep = np.array((0.045, 0.23, 0.32), dtype=np.float32)
    shal = np.array((0.16, 0.48, 0.56), dtype=np.float32)
    col = deep[None, None, :] * (1.0 - swell[..., None]) + shal[None, None, :] * swell[..., None]
    orm = np.stack([np.ones_like(x), np.full_like(x, 0.09), np.full_like(x, 0.10)], axis=-1).astype(np.float32)
    gx = (np.roll(swell, -1, axis=1) - np.roll(swell, 1, axis=1)) * 0.25
    gy = (np.roll(swell, -1, axis=0) - np.roll(swell, 1, axis=0)) * 0.25
    nor = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    ci = kit.save_np_img(col.astype(np.float32), kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img((0.5 + 0.5 * nor).astype(np.float32), kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img((col * 0.26).astype(np.float32), kit.BAKED_DIR / f"{name}_emit.jpg")
    mat = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.22, emit_img=ei, emit_strength=0.15)
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.82
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = 0.72
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.14
    mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else getattr(mat, "surface_render_method", "BLENDED")
    return mat


def _build_falls_azure_material(name: str = "CW_falls_azure") -> bpy.types.Material:
    res = 512
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    rng = np.random.default_rng(17)
    streak = np.zeros_like(x)
    for k in range(1, 16):
        ph1, ph2 = rng.uniform(0.0, tau, 2)
        streak += (1.0 / (k ** 0.7)) * np.sin(tau * k * x + ph1 + 0.30 * np.sin(tau * y + ph2))
    streak = (streak - streak.min()) / (np.ptp(streak) + 1e-6)
    deep = np.array((0.05, 0.36, 0.68), np.float32)
    light = np.array((0.28, 0.78, 0.96), np.float32)
    white = np.array((0.92, 0.98, 1.00), np.float32)
    mid = np.clip(streak / 0.58, 0.0, 1.0)[..., None]
    foam = (np.clip((streak - 0.52) / 0.38, 0.0, 1.0) ** 1.15)[..., None]
    col = (deep[None, None] * (1.0 - mid) + light[None, None] * mid) * (1.0 - 0.72 * foam) + white[None, None] * (0.72 * foam)
    orm = np.stack([np.ones_like(x), (0.18 + 0.24 * foam[..., 0]), np.full_like(x, 0.05)], axis=-1).astype(np.float32)
    gx = (np.roll(streak, -1, 1) - np.roll(streak, 1, 1)) * 2.2
    nor = np.stack([-gx, np.zeros_like(gx), np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    ci = kit.save_np_img(col.astype(np.float32), kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img((0.5 + 0.5 * nor).astype(np.float32), kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img((col * 0.34).astype(np.float32), kit.BAKED_DIR / f"{name}_emit.jpg")
    mat = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.55, emit_img=ei, emit_strength=0.24)
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.62
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = 0.78
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.18
    mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else getattr(mat, "surface_render_method", "BLENDED")
    return mat


def _build_flame_material(name: str = "CW_brazier_flame") -> bpy.types.Material:
    return _build_seamless_brushed_metal(
        name, (0.85, 0.34, 0.05), (1.00, 0.74, 0.22), metallic=0.15, rough_base=0.35, res=256, emit_boost=0.48
    )


def _build_helical_root_metal_mat(name: str = "CW_helical_tree_metal") -> bpy.types.Material:
    """Vật liệu kim loại đúc bạc sáng phay xước khảm vân tím thạch anh xoắn liền khối theo bạnh thân cây (`0` răng cưa biên tứ giác!)."""
    res = 512
    v, u = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    # 8 múi thớ kim loại xoắn ốc dọc bạnh gốc (tuần hoàn 100% theo u ∈ [0, 1), đồng bộ với 8 múi hình học 3D)
    hel1 = np.cos(tau * (8.0 * u - 0.85 * v) + 0.40 * np.sin(tau * 3.0 * u))
    hel2 = np.sin(tau * (16.0 * u - 1.70 * v) + 0.55 * np.cos(tau * 2.0 * u))
    fine = 0.5 + 0.28 * np.sin(tau * (32.0 * u - 3.0 * v)) + 0.22 * np.cos(tau * (48.0 * u - 5.0 * v))
    ridge = np.clip(0.54 + 0.32 * hel1 + 0.14 * hel2, 0.0, 1.0)
    vein_primary = np.clip((-hel1 - 0.34) / 0.46, 0.0, 1.0) ** 1.30
    vein_sec = np.clip((-hel2 - 0.56) / 0.38, 0.0, 1.0) ** 1.40 * 0.55
    vein_mask = np.clip(vein_primary + vein_sec, 0.0, 1.0) * np.clip(0.32 + 2.4 * v, 0.0, 1.0)

    sil_lo = np.array((0.34, 0.35, 0.40), dtype=np.float32)
    sil_hi = np.array((0.88, 0.90, 0.95), dtype=np.float32)
    vio_col = np.array((0.54, 0.11, 0.95), dtype=np.float32)

    sh = np.clip(0.68 * ridge + 0.32 * fine, 0.0, 1.0)[..., None]
    col = sil_lo[None, None, :] * (1.0 - sh) + sil_hi[None, None, :] * sh
    vm = (0.88 * vein_mask)[..., None]
    col = col * (1.0 - vm) + vio_col[None, None, :] * vm

    met = (0.80 * (1.0 - 0.36 * vein_mask)).astype(np.float32)
    rough = np.clip(0.31 - 0.10 * ridge + 0.04 * fine, 0.18, 0.42).astype(np.float32)
    ao = np.clip(0.80 + 0.20 * ridge, 0.75, 1.0).astype(np.float32)
    orm = np.stack([ao, rough, met], axis=-1).astype(np.float32)

    h_map = 0.72 * ridge + 0.28 * fine
    gx = (np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)) * 2.2
    gy = (np.roll(h_map, -1, axis=0) - np.roll(h_map, 1, axis=0)) * 2.2
    nor = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)

    ci = kit.save_np_img(col.astype(np.float32), kit.BAKED_DIR / f"{name}_base.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img((0.5 + 0.5 * nor).astype(np.float32), kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    ei = kit.save_np_img((col * (0.22 + 0.78 * vein_mask[..., None])).astype(np.float32), kit.BAKED_DIR / f"{name}_emit.jpg")
    return kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.68, emit_img=ei, emit_strength=0.24)


def build_horological_materials() -> dict[str, bpy.types.Material]:
    return {
        "brass_gold": _build_seamless_brushed_metal("CW_brass_gold", (0.64, 0.45, 0.14), (0.96, 0.75, 0.30), metallic=0.82, rough_base=0.25),
        "brass_warm": _build_seamless_brushed_metal("CW_brass_warm", (0.50, 0.35, 0.12), (0.84, 0.62, 0.23), metallic=0.80, rough_base=0.30),
        "aged_bronze": _build_seamless_brushed_metal("CW_aged_bronze", (0.20, 0.14, 0.08), (0.40, 0.30, 0.18), metallic=0.76, rough_base=0.36),
        "copper_pipe": _build_seamless_brushed_metal("CW_copper_pipe", (0.56, 0.26, 0.13), (0.88, 0.46, 0.24), metallic=0.82, rough_base=0.28),
        "silver_bright": _build_seamless_brushed_metal("CW_silver_bright", (0.52, 0.54, 0.58), (0.82, 0.85, 0.89), metallic=0.80, rough_base=0.27),
        "silver_facet_hi": _build_seamless_brushed_metal("CW_silver_facet_hi", (0.55, 0.57, 0.61), (0.85, 0.87, 0.91), metallic=0.78, rough_base=0.29),
        "silver_facet_mid": _build_seamless_brushed_metal("CW_silver_facet_mid", (0.31, 0.33, 0.37), (0.54, 0.57, 0.62), metallic=0.76, rough_base=0.34),
        "silver_facet_dark": _build_seamless_brushed_metal("CW_silver_facet_dark", (0.13, 0.15, 0.18), (0.27, 0.30, 0.35), metallic=0.75, rough_base=0.39),
        "gunmetal": _build_seamless_brushed_metal("CW_gunmetal", (0.075, 0.088, 0.112), (0.175, 0.195, 0.235), metallic=0.76, rough_base=0.40),
        "blued_steel": _build_seamless_brushed_metal("CW_blued_steel", (0.065, 0.105, 0.185), (0.165, 0.245, 0.385), metallic=0.78, rough_base=0.34),
        "sail_metal": _build_seamless_brushed_metal("CW_sail_metal", (0.66, 0.64, 0.58), (0.88, 0.86, 0.80), metallic=0.45, rough_base=0.44),
        "celestial_dome": _build_engraved_celestial_gold_dome_mat("CW_celestial_gold_dome"),
        "meander_gold": _build_meander_metallic_mat("CW_meander_gold", "e5r_meander_gold"),
        "sea_glass": _build_sea_glass_material("CW_samos_turquoise_glass"),
        "falls_azure": _build_falls_azure_material("CW_falls_azure"),
        "foam_pearl": _build_seamless_brushed_metal("CW_foam_pearl", (0.72, 0.88, 0.92), (0.95, 0.99, 1.00), metallic=0.22, rough_base=0.32, emit_boost=0.22),
        "flame": _build_flame_material("CW_brazier_flame"),
        "violet_vein": _build_seamless_brushed_metal("CW_violet_amethyst_vein", (0.34, 0.08, 0.68), (0.68, 0.26, 0.98), metallic=0.48, rough_base=0.28, res=256, emit_boost=0.38),
        "helical_root_metal": _build_helical_root_metal_mat("CW_helical_tree_metal"),
    }


# ==============================================================================
# 3. BÁNH RĂNG ĐỒNG HỒ, GUỒNG NƯỚC, TRỤ CỘT TRỤC VÍT, TRỤC VÍT ME & CHÓP MŨI KHOAN `2-MANIFOLD`
# ==============================================================================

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
    samples_n = 2 if z >= 88 else 3
    outline = gk.gear_outline(m, z, samples=samples_n)
    n = len(outline)
    rf_m = root_radius(m, z) * MM
    a0 = math.atan2(outline[0][1], outline[0][0])

    if style == "waterwheel_8":
        # Guồng nước đồng Samos 8 nan hoa + vành đôi + 16 máng gầu múc nước đồng (`2-manifold` 100%)
        r_out = outer_radius(m, z) * MM
        r_rim_in = r_out * 0.78
        w_side = t * 0.20
        z_fl = t * 0.50
        for z_a, z_b in ((-z_fl, -z_fl + w_side), (z_fl - w_side, z_fl)):
            add_annular_collar_bm(bm, 0.0, 0.0, z_a, z_b, r_rim_in, r_out, 36, mat_idx=0)
        hub_r = max(0.30, r_out * 0.18)
        add_closed_lathe(
            bm, Matrix.Identity(4),
            [(0.0, -z_fl * 1.15), (hub_r, -z_fl * 1.15), (hub_r * 1.12, -z_fl * 0.6),
             (hub_r * 1.12, z_fl * 0.6), (hub_r, z_fl * 1.15), (0.0, z_fl * 1.15)],
            18, mat_idx=1, smooth=True,
        )
        sp_len = (r_rim_in - hub_r * 1.05) + 0.02
        sp_mid = hub_r * 1.05 + 0.5 * sp_len - 0.01
        for ks in range(8):
            ang = 2.0 * math.pi * ks / 8.0
            for z_sp in (-z_fl + 0.5 * w_side, z_fl - 0.5 * w_side):
                add_disjoint_box(
                    bm, (sp_mid * math.cos(ang), sp_mid * math.sin(ang), z_sp),
                    (sp_len, max(0.11, r_out * 0.055), w_side * 0.86), mat_idx=1, rot_xyz=(0.0, 0.0, ang),
                )
        n_pad = 16
        r_pad = 0.5 * (r_rim_in + r_out)
        w_pad = (z_fl - w_side) * 1.92
        for kp in range(n_pad):
            ang = 2.0 * math.pi * kp / float(n_pad)
            add_disjoint_box(
                bm, (r_pad * math.cos(ang), r_pad * math.sin(ang), 0.0),
                ((r_out - r_rim_in) * 0.86, 0.09, w_pad), mat_idx=2, rot_xyz=(0.0, 0.0, ang + 0.22),
            )
        return finalize_bmesh_object(scene, mats_dict, bm, mats, f"CW_{gid}", parent, uv_scale=0.48, merge_verts=False)

    if style == "ring_hollow":
        bore_m = float(spec.get("inner_bore_m", max(0.5, rf_m - 3.2 * m * MM)))
        bore_m = min(bore_m, rf_m - 1.15 * m * MM)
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
        w_rad = max(0.08, (rf_m - bore_m) * 0.56)
        for kl in range(12):
            al = 2.0 * math.pi * kl / 12.0
            add_disjoint_box(
                bm, (r_lug * math.cos(al), r_lug * math.sin(al), t * 0.50 + 0.025),
                (w_rad, min(0.20, r_lug * 0.08), 0.042), mat_idx=1, rot_xyz=(0.0, 0.0, al),
            )
        return finalize_bmesh_object(scene, mats_dict, bm, mats, f"CW_{gid}", parent, uv_scale=0.52, merge_verts=False)

    is_chunky = bool(spec.get("chunky_gear"))
    rim_in_m = (rf_m * 0.68) if is_chunky else max(rf_m - 2.4 * m * MM, rf_m * 0.70)
    hub_r_m = max(rim_in_m * (0.29 if is_chunky else 0.25), 1.40 * m * MM)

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

    if spec.get("heavy_drum"):
        r_dr = rim_in_m * 0.94
        add_closed_lathe(
            bm, Matrix.Identity(4),
            [(0.0, -t * 0.60), (r_dr, -t * 0.60), (r_dr, -t * 0.34), (r_dr * 0.78, -t * 0.28),
             (r_dr * 0.78, t * 0.28), (r_dr, t * 0.34), (r_dr, t * 0.60), (0.0, t * 0.60)],
            24, mat_idx=2, smooth=True,
        )
    else:
        if is_chunky:
            add_annular_collar_bm(bm, 0.0, 0.0, t * 0.505, t * 0.58, rim_in_m * 0.96, rf_m * 0.95, 24, mat_idx=2)
            add_annular_collar_bm(bm, 0.0, 0.0, -t * 0.58, -t * 0.505, rim_in_m * 0.96, rf_m * 0.95, 24, mat_idx=2)
        prof_hub = [
            (0.0, -t * 0.64), (hub_r_m * 1.04, -t * 0.64), (hub_r_m * 1.15, -t * 0.40),
            (hub_r_m * 1.15, t * 0.40), (hub_r_m * 1.04, t * 0.64), (0.0, t * 0.64),
        ]
        add_closed_lathe(bm, Matrix.Identity(4), prof_hub, 18, mat_idx=0, smooth=True)
        n_spokes = 4 if style == "cross_4" else (8 if style == "spoked_8" else 6)
        sp_len = max(0.04, (rim_in_m - hub_r_m * 1.10) - 0.015)
        sp_mid = hub_r_m * 1.10 + 0.5 * sp_len + 0.007
        sp_w = max(0.07, min(0.45, rim_in_m * (0.19 if is_chunky else 0.14)))
        for ks in range(n_spokes):
            ang_s = 2.0 * math.pi * ks / float(n_spokes)
            add_disjoint_box(
                bm, (sp_mid * math.cos(ang_s), sp_mid * math.sin(ang_s), 0.0),
                (sp_len, sp_w, t * (0.84 if is_chunky else 0.72)),
                mat_idx=1 if style == "floral_6" else 0,
                rot_xyz=(0.0, 0.0, ang_s),
            )
            if style == "floral_6" and sp_len > 0.22:
                r_fl = hub_r_m * 1.10 + 0.62 * sp_len
                add_disjoint_box(
                    bm, (r_fl * math.cos(ang_s), r_fl * math.sin(ang_s), 0.0),
                    (sp_w * 1.15, sp_w * 1.75, t * 0.78), mat_idx=0, rot_xyz=(0.0, 0.0, ang_s + math.pi * 0.25),
                )
    return finalize_bmesh_object(scene, mats_dict, bm, mats, f"CW_{gid}", parent, uv_scale=0.52, merge_verts=False)


def build_helical_screw_shaft(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    origin_m: tuple[float, float, float],
    axis: tuple[float, float, float],
    length_m: float,
    r_core: float,
    r_thread: float,
    n_turns: float = 5.5,
    double_helix: bool = True,
    mat_pair: tuple[str, str] = ("brass_gold", "aged_bronze"),
) -> bpy.types.Object:
    """Trục vít me / Trụ cột trục vít xoắn đôi `2-manifold` (trục cục bộ +Z từ 0 đến length_m, đóng nắp 2 đầu 100%)."""
    bm = bmesh.new()
    n_slices = max(28, int(round(n_turns * 7)))
    seg = 20
    rings = []
    thread_flags = []
    freq = 2.0 if double_helix else 1.0
    for iz in range(n_slices + 1):
        t = iz / float(n_slices)
        z = length_m * t
        env = min(1.0, t / 0.07, (1.0 - t) / 0.07)
        twist = 2.0 * math.pi * n_turns * t
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            wave = math.cos(freq * (ang - twist))
            crest = (max(0.0, wave) ** 1.25) * env
            r = r_core + r_thread * crest
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            f_row.append(crest > 0.25)
        rings.append(ring)
        thread_flags.append(f_row)

    for iz in range(n_slices):
        ra, rb = rings[iz], rings[iz + 1]
        fa, fb = thread_flags[iz], thread_flags[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            is_crest = (fa[k] and fa[kn]) or (fb[k] and fb[kn])
            fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            fc.material_index = 0 if is_crest else 1
            fc.smooth = True

    cb = bm.verts.new((0.0, 0.0, 0.0))
    ct = bm.verts.new((0.0, 0.0, length_m))
    for k in range(seg):
        kn = (k + 1) % seg
        bm.faces.new((cb, rings[0][kn], rings[0][k])).material_index = 1
        bm.faces.new((ct, rings[-1][k], rings[-1][kn])).material_index = 1

    ob = finalize_bmesh_object(scene, mats_dict, bm, [mat_pair[0], mat_pair[1]], name, parent, uv_scale=0.55)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = gk.axis_matrix(axis).to_quaternion()
    ob.location = Vector(origin_m)
    return ob


def build_horological_finial_auger(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
    length_m: float,
    r_core: float,
    r_flute: float,
    n_turns: float = 3.0,
) -> bpy.types.Object:
    """Chóp cơ khí mũi khoan thiên văn xoắn đôi `2-manifold` trên đỉnh Vòm Vàng Olympus & Vòm Bạc Rotunda."""
    bm = bmesh.new()
    n_slices = 28
    seg = 18
    rings = []
    flute_flags = []
    for iz in range(n_slices + 1):
        t = iz / float(n_slices)
        z = length_m * t
        if t <= 0.25:
            taper = 1.0 + 0.52 * math.sin(math.pi * (t / 0.25))
        elif t <= 0.78:
            taper = 1.0 - 0.24 * ((t - 0.25) / 0.53)
        else:
            taper = 0.76 * max(0.04, ((1.0 - t) / 0.22) ** 0.75)
        twist = 2.0 * math.pi * n_turns * t
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            blade = (max(0.0, math.cos(2.0 * (ang - twist))) ** 1.30) if (0.16 < t < 0.95) else 0.0
            r = taper * r_core + taper * r_flute * blade
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            f_row.append(blade > 0.25)
        rings.append(ring)
        flute_flags.append(f_row)

    for iz in range(n_slices):
        ra, rb = rings[iz], rings[iz + 1]
        fa, fb = flute_flags[iz], flute_flags[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            fc.material_index = 0 if ((fa[k] and fa[kn]) or (fb[k] and fb[kn])) else 1
            fc.smooth = True

    cb = bm.verts.new((0.0, 0.0, 0.0))
    ct = bm.verts.new((0.0, 0.0, length_m))
    for k in range(seg):
        kn = (k + 1) % seg
        bm.faces.new((cb, rings[0][kn], rings[0][k])).material_index = 1
        bm.faces.new((ct, rings[-1][k], rings[-1][kn])).material_index = 0

    # Vòng khía bánh răng đồng ôm bầu chóp (`2-manifold` disjoint island)
    add_annular_collar_bm(bm, 0.0, 0.0, length_m * 0.10, length_m * 0.20, r_core * 1.15, (r_core + r_flute) * 1.38, 20, mat_idx=0, smooth=False)
    return finalize_bmesh_object(scene, mats_dict, bm, ["brass_gold", "aged_bronze"], name, parent, uv_scale=0.60, location=location)


def build_sinuous_bronze_wave_ribbon(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    center_xyz: tuple[float, float, float],
    span_x: float,
    span_y: float,
    yaw_rad: float,
    n_crests: int = 5,
    seed: int = 1,
) -> bpy.types.Object:
    """Dải sóng đồng vàng chạm nổi bản rộng nhiều lớp song song uốn lượn chữ S (`2-manifold`) phủ dày mặt biển ngọc Samos."""
    bm = bmesh.new()
    nx_s = 34
    for cr in range(n_crests):
        y_off = (cr - 0.5 * (n_crests - 1)) * (span_y / max(1, n_crests))
        w_half = 0.38 + 0.08 * (cr % 2)
        h_half = 0.16 + 0.05 * ((cr + 1) % 2)
        ph = seed * 0.95 + cr * 0.55
        pts_c = []
        for i in range(nx_s + 1):
            u = i / float(nx_s)
            lx = (u - 0.5) * span_x
            taper = math.sin(math.pi * max(0.05, min(0.95, u))) ** 0.55
            ly = y_off + 1.15 * math.sin(2.0 * math.pi * 1.65 * u + ph) + 0.35 * math.cos(2.0 * math.pi * 3.0 * u + ph)
            lz = 0.18 * math.sin(2.0 * math.pi * 2.2 * u + ph * 0.8) * taper
            pts_c.append((lx, ly, lz, w_half * (0.42 + 0.58 * taper), h_half * (0.45 + 0.55 * taper)))

        rings = []
        for i, (lx, ly, lz, rw, rh) in enumerate(pts_c):
            if i == 0:
                tx, ty = pts_c[1][0] - lx, pts_c[1][1] - ly
            elif i == len(pts_c) - 1:
                tx, ty = lx - pts_c[-2][0], ly - pts_c[-2][1]
            else:
                tx, ty = pts_c[i + 1][0] - pts_c[i - 1][0], pts_c[i + 1][1] - pts_c[i - 1][1]
            tl = max(1e-5, math.hypot(tx, ty))
            nx_v, ny_v = -ty / tl, tx / tl
            ring = []
            for sx, sz in ((-1.0, -0.45), (1.0, -0.45), (0.82, 0.42), (0.0, 1.05), (-0.82, 0.42)):
                ring.append(bm.verts.new((lx + nx_v * rw * sx, ly + ny_v * rw * sx, lz + rh * sz)))
            rings.append(ring)

        n_prof = len(rings[0])
        for ra, rb in zip(rings, rings[1:]):
            for k in range(n_prof):
                kn = (k + 1) % n_prof
                fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
                fc.material_index = 0 if k in (1, 2, 3) else 1
                fc.smooth = True
        c0 = bm.verts.new((pts_c[0][0], pts_c[0][1], pts_c[0][2]))
        c1 = bm.verts.new((pts_c[-1][0], pts_c[-1][1], pts_c[-1][2]))
        for k in range(n_prof):
            kn = (k + 1) % n_prof
            bm.faces.new((c0, rings[0][kn], rings[0][k])).material_index = 1
            bm.faces.new((c1, rings[-1][k], rings[-1][kn])).material_index = 1

    ob = finalize_bmesh_object(scene, mats_dict, bm, ["brass_gold", "brass_warm"], name, parent, uv_scale=0.45)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Matrix.Rotation(yaw_rad, 4, "Z").to_quaternion()
    ob.location = Vector(center_xyz)
    return ob


def add_arched_lattice_window_bm(
    bm: bmesh.types.BMesh,
    center_xy: tuple[float, float],
    radius: float,
    ang_rad: float,
    z0: float,
    width: float,
    height: float,
    mat_frame: int,
    mat_dark: int,
    mat_gold: int,
) -> None:
    """Cửa vòm cuốn Hy Lạp `2-manifold` áp mặt trụ: khung vòm bạc nổi + lòng hốc thép sẫm + song lưới đồng hồ vàng tinh xảo!"""
    rad = Vector((math.cos(ang_rad), math.sin(ang_rad), 0.0))
    tan = Vector((-math.sin(ang_rad), math.cos(ang_rad), 0.0))
    orig = Vector((center_xy[0], center_xy[1], 0.0)) + rad * radius
    hw = 0.5 * width
    h_rect = max(0.25, height - hw)

    def _arch_2d(w_h: float, h_r: float, n_arc: int = 8) -> list[tuple[float, float]]:
        pts = [(-w_h, 0.0), (w_h, 0.0), (w_h, h_r)]
        for i in range(1, n_arc):
            th = math.pi * i / float(n_arc)
            pts.append((w_h * math.cos(th), h_r + w_h * math.sin(th)))
        pts.append((-w_h, h_r))
        return pts

    # (a) Khung viền bạc bao quanh cửa vòm & lòng cửa thép tối (`2-manifold` prism extrusions dọc pháp tuyến rad)
    M_win = Matrix((
        (tan.x, 0.0, rad.x, orig.x),
        (tan.y, 0.0, rad.y, orig.y),
        (0.0,   1.0, 0.0,   z0),
        (0.0,   0.0, 0.0,   1.0),
    ))
    add_disjoint_prism(bm, _arch_2d(hw + 0.14, h_rect, 8), -0.04, 0.09, mat_side=mat_frame, mat_top=mat_frame, mat_bot=mat_frame, M=M_win)
    add_disjoint_prism(bm, _arch_2d(hw, h_rect, 8), 0.02, 0.13, mat_side=mat_dark, mat_top=mat_dark, mat_bot=mat_dark, M=M_win)

    # (b) Song cửa lưới vàng đồng hồ (2 thanh đứng + 3 thanh ngang)
    for u_bar in (-0.36 * hw, 0.36 * hw):
        p_b = orig + tan * u_bar + rad * 0.14 + Vector((0.0, 0.0, z0 + 0.05))
        p_t = orig + tan * u_bar + rad * 0.14 + Vector((0.0, 0.0, z0 + h_rect + 0.72 * hw))
        add_disjoint_beam(bm, tuple(p_b), tuple(p_t), 0.055, 0.055, mat_idx=mat_gold)
    for v_frac in (0.30, 0.58, 0.84):
        zv = z0 + height * v_frac
        span_u = hw * (0.92 if zv <= z0 + h_rect else max(0.35, math.sqrt(max(0.05, 1.0 - ((zv - (z0 + h_rect)) / hw) ** 2))))
        p_l = orig - tan * span_u + rad * 0.145 + Vector((0.0, 0.0, zv))
        p_r = orig + tan * span_u + rad * 0.145 + Vector((0.0, 0.0, zv))
        add_disjoint_beam(bm, tuple(p_l), tuple(p_r), 0.055, 0.055, mat_idx=mat_gold)
