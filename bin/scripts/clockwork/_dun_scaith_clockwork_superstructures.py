r"""
Bộ Kit Chế Tác Đồng Hồ Thượng Tầng & Địa Hình Kim Khí cho Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối Dún Scáith
(`_dun_scaith_clockwork_superstructures.py` — E6 Chế độ C `horological_idle`, Bản Nâng Cấp Hoành Tráng `u1..final`):
1. Mọi khối đặc BMesh khép kín `2-manifold` 100% (`open_edges == 0`, `non_manifold_edges == 0`).
2. 4 Nâng cấp lớn bám sát Bản thật `v8b` & `concept_house_e6_dun_scaith_clockwork_hero.jpg`:
   - Lâu đài Gothic cao vút hoành tráng đúng phân cấp Bản thật `v8b` (`Donjon z = 53,0 m`, `4` tháp góc `40,8 m`,
     tháp vòng ngoài `32,6–38,5 m`, Đại Điện `31,5 → 35,1 m` với `3` tầng cửa sổ vòm nhọn `lancet`, `5` trụ ốp nhọn,
     `6` trụ bay đồng chạm gân 2 tầng, `9` vành bánh răng hành tinh & `8` chóp mũi khoan thép–đồng thon cao xoay ngược chiều).
   - Khu vực 1 (Đảo Trái & Nhà Cổng): bỏ mặt boong chữ nhật dài; tạo hình từ các Đại Trụ Lục Lăng Giật Cấp Khổng Lồ (`Ø 4,5–4,9 m`)
     có nắp giáp đinh tán & rãnh thanh răng âm thân trụ, mũi đá giật cấp vươn ra sau trụ cầu trái, Nhà cổng 2 tháp vuông đỉnh răng cưa
     chuẩn Concept (`0` mũi khoan trên tháp cổng) và Đại tời xích bánh răng ăn khớp đặt sát chân Tháp Cổng Nam.
   - Khu vực 2 (Đảo Phải & Cầu Thang): thay rừng cột nhỏ bằng các Đại Trụ Lục Lăng Khổng Lồ (`Ø 4,4–4,8 m`, đai đồng cổ + rãnh thanh răng
     + `12` đại trụ pít-tông `Ø 3,9–4,1 m` trượt trong cổ dẫn hướng lục lăng) kết hợp Cầu Thang Vòm Cong Điêu Khắc 2 Tầng từ Cổng Vòm Bến Thuyền
     uốn lượn mềm mại lên Sân Lễ Đài, mở thoáng Hầm `6` Đại Bánh Răng ăn khớp vòng chia dưới gầm sân.
   - Hệ thống Bánh Răng 3 Cấp (`36T ↔ 24T ↔ 18T` ăn khớp vòng chia 100%) + Ròng Rọc Puli Rãnh Đôi (`CW_pulley_crown_L/R`, `CW_pulley_boom_L/R`)
     + Palăng Cáp/Xích Đứng 4 Nhánh (`CW_hoist_tackle` thẳng đứng trọng trường `0°`) nâng hạ Cầu Rút góc lớn `26,0°` mượt mà.
"""
from __future__ import annotations

import math
import random
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import gear_kit_blender as gk
from gear_math import root_radius

MM = 0.001

# ---------------- 0. Hằng Số Bố Cục Thẳng Trục Khay (`ROT = 0`, Tỷ Lệ Hoành Tráng Bản Thật `v8b`) ----------------

HX, HY = 34.0, 23.0
Z_BOT = -4.02
Z_DECK_BASE = -3.30
Z_L = 16.60          # Cao độ mặt chính Đảo Trái quanh Nhà Cổng
Z_D = 16.80          # Cao độ mặt cầu kênh biển
Z_C = 16.00          # Sân Lễ Đài Gáe Bulg
Z_K = 19.50          # Thượng Thành Gothic

BRIDGE_Y = 1.00
BRIDGE_W = 4.40
PIER_L_END = -9.00   # Mặt Trụ Cầu Trái giáp kênh biển
PIER_R_START = -2.00 # Mặt Trụ Cầu Phải giáp kênh biển -> Nhịp kênh biển mở thoáng đúng 7.00 m!

COURT = (5.00, -1.50, 27.60, 12.50)
CITADEL = (7.00, 12.50, 26.20, 21.20)
KEEP = (10.00, 13.95, 19.60, 20.55)
ALTAR_XY = (15.40, 4.30)

# Nhà Cổng 2 Tháp Vuông Đảo Trái (đỉnh răng cưa vuông thành sắc cạnh chuẩn Concept & Bản thật — KHÔNG gắn mũi khoan!)
GATE_TOWERS_CW = [
    ((-23.50, -3.95), 4.65, 25.10),
    ((-23.50,  5.95), 4.65, 25.80),
]
GATE_BLOCK_CW = (-25.50, -2.05, -21.50, 4.05)
GATE_TOP_CW = 22.10
GATE_OPEN_W = 3.40
GATE_SPRING_Z = Z_D + 2.80
GATE_MAX_Z = 26.75   # Tính cả răng cưa đỉnh tháp cổng -> Donjon 53.0 m cao vượt +26.25 m (>= 25.0 m)!

CIT_STAIR = (12.80, 9.10, 16.80, 12.50)

# 8 Tháp Tròn Pháo Đài Gothic cao vút hoành tráng đúng phân cấp Bản thật `v8b` (`Donjon 53,0 m > 4 tháp góc 40,8 m > vòng ngoài 32,6..38,5 m`):
# (idx, cx, cy, r, z0, z1, z2_tip, ring_turns, auger_turns, has_cutaway)
ROUND_TOWERS_CW = [
    (0, 14.80, 17.25, 3.40, Z_K,  44.00, 53.00, +1, -2, False),  # Đại Tháp Trung Tâm (Donjon) cao vút 53.0 m!
    (1, 10.00, 13.95, 1.35, Z_K,  36.35, 41.80, -2, +3, False),  # Tháp góc Điện TN (41.8 m)
    (2, 19.60, 13.95, 1.35, Z_K,  36.35, 41.80, +2, -3, False),  # Tháp góc Điện ĐN (41.8 m)
    (3, 10.00, 20.55, 1.35, Z_K,  36.55, 42.00, +2, -3, False),  # Tháp góc Điện TB (42.0 m)
    (4, 19.60, 20.55, 1.35, Z_K,  36.55, 42.00, -2, +3, False),  # Tháp góc Điện ĐB (42.0 m)
    (5, 26.50, 18.40, 2.68, 14.90, 31.00, 38.50, -1, +2, True),  # Tháp Tròn Đại Vách Phải-Sau (38.5 m, mở cửa cắt lộ bánh răng!)
    (6, 27.95,  9.20, 2.52, 14.90, 26.00, 32.60, +1, -2, True),  # Tháp Tròn Đại Vách Phải-Trước (32.6 m, mở cửa cắt lộ bánh răng!)
    (7,  6.50, 12.10, 1.65, 15.80, 29.00, 34.60, -1, +2, False), # Tháp Tròn Góc Thượng Thành Trái (34.6 m)
]

BANNERS_CW = [
    (7.35, 16.90, Z_K + 0.90),
    (8.85, 20.80, Z_K + 0.90),
    (23.50, 20.60, Z_K + 0.90),
]

# 12 Đại Trụ Lục Lăng Cơ Khí Pít-Tông Cỡ Lớn ĐẶT ĐÚNG TÂM Ô LƯỚI TỔ ONG (`R_cell = 2,24 m, r_piston = 1,98 m`, đường kính `~4,0 m`, khít vách 6 trụ lân cận!):
# (idx, cx, cy, r_col, z_base, z_top, n_sides, amp_m, cycles, phase_deg, rack_dir_xy, is_bronze)
PISTON_BASALT_SPECS = [
    # Khu vực 1 — Đảo Trái (5 ô tổ ong viền vách ngoài)
    (0,  -21.34, -16.80, 1.98, -1.95, 14.15, 6, 0.62, 2,   0.0, ( 0.0, -1.0), False),
    (1,  -19.40, -13.44, 1.98, -1.95, 14.65, 6, 0.64, 2,  60.0, ( 1.0,  0.0), True),
    (2,  -31.04,  -6.72, 1.98, -1.95, 14.45, 6, 0.64, 2, 120.0, (-1.0,  0.0), False),
    (3,  -15.52,   6.72, 1.98, -1.95, 14.80, 6, 0.62, 2, 180.0, ( 1.0,  0.0), True),
    (4,  -31.04,  13.44, 1.98, -1.95, 12.90, 6, 0.60, 2, 240.0, (-1.0,  0.0), False),
    # Khu vực 2 — Đảo Phải (7 ô tổ ong giật bậc dọc mũi biển trước cầu thang vòm cong & sườn Đông)
    (5,    3.88, -13.44, 1.96, -1.95,  3.25, 6, 0.58, 2,  30.0, ( 0.0, -1.0), True),
    (6,    7.76, -13.44, 1.98, -1.95,  4.65, 6, 0.62, 2,  85.0, ( 0.0, -1.0), False),
    (7,   11.64, -13.44, 1.98, -1.95,  5.95, 6, 0.64, 2, 140.0, ( 0.0, -1.0), True),
    (8,   15.52, -13.44, 1.98, -1.95,  7.25, 6, 0.64, 2, 195.0, ( 0.0, -1.0), False),
    (9,   19.40, -13.44, 1.98, -1.95,  8.55, 6, 0.64, 2, 250.0, ( 0.0, -1.0), True),
    (10,  23.28, -13.44, 1.98, -1.95,  9.85, 6, 0.62, 2, 305.0, ( 0.0, -1.0), False),
    (11,  31.04,  -6.72, 1.98, -1.95, 13.25, 6, 0.62, 2, 150.0, ( 1.0,  0.0), True),
]

# Hằng số hình học Cầu Rút Liên Kết Bình Hành 4 Khâu (`piv_x == hinge_x = -2.08 m` -> cáp palăng thẳng đứng 0,000° ở mọi góc nâng!)
BASCULE_PIV_X = -2.08
BASCULE_PIV_Z = 23.30
BASCULE_HINGE_X = -2.08
BASCULE_HINGE_Z = Z_D - 0.04   # 16.76 m
BASCULE_ARM_TIP_DX = -6.12     # x_world khi hạ phẳng = -8.20 m
BASCULE_TAIL_DX = 3.48         # x_world đuôi đối trọng khi hạ phẳng = +1.40 m
BASCULE_SWEEP_Y_OFF = 1.52
BASCULE_GEAR_Y_OFF = 2.86


# ---------------- 1. Đường Cong Bezier Cầu Thang Vòm Cong 2 Tầng Khu Vực 2 (`1:1` Concept Gốc) ----------------

def _cubic_bezier(p0, p1, p2, p3, t: float) -> tuple[float, float, float]:
    u = 1.0 - t
    x = (u**3) * p0[0] + 3 * (u**2) * t * p1[0] + 3 * u * (t**2) * p2[0] + (t**3) * p3[0]
    y = (u**3) * p0[1] + 3 * (u**2) * t * p1[1] + 3 * u * (t**2) * p2[1] + (t**3) * p3[1]
    z = p0[2] + (p3[2] - p0[2]) * t
    return (x, y, z)


def curved_stair_flight_a(t: float) -> tuple[float, float, float]:
    """Vế Dưới Uốn Cong (Flight A): từ Cổng Vòm Bến Thuyền `(1,15; -8,85; 2,05)` uốn lượn mềm mại qua sườn trước lên Chiếu Nghỉ Vòng Cua `(21,15; -5,50; 11,15)`."""
    return _cubic_bezier(
        (1.15, -8.85, 2.05),
        (6.80, -10.35, 5.10),
        (14.90, -9.45, 8.15),
        (21.15, -5.50, 11.15),
        t,
    )


def curved_stair_flight_b(t: float) -> tuple[float, float, float]:
    """Vế Trên Uốn Cong (Flight B): từ Chiếu Nghỉ Vòng Cua `(20,10; -3,25; 11,22)` lượn cong chữ S lên miệng Sân Lễ Đài `(6,65; -1,40; 16,00)`."""
    return _cubic_bezier(
        (20.10, -3.25, 11.22),
        (15.30, -3.45, 12.80),
        (10.20, -2.85, 14.40),
        (6.65, -1.40, 16.00),
        t,
    )


def _build_stair_clearance_samples() -> list[tuple[float, float, float, float]]:
    """Danh sách mẫu `(x, y, z, radius_clear)` dọc toàn tuyến Bến Thuyền + Vế Cong A + Chiếu Nghỉ Cua + Vế Cong B."""
    pts: list[tuple[float, float, float, float]] = []
    # Bến thuyền & cổng vòm bến
    for qx in np.linspace(-0.6, 2.4, 5):
        for qy in np.linspace(-9.4, -6.2, 5):
            pts.append((float(qx), float(qy), 1.90, 1.95))
    for i in range(45):
        x, y, z = curved_stair_flight_a(i / 44.0)
        pts.append((x, y, z, 1.85))
    # Chiếu nghỉ vòng cua bên phải
    for ang in np.linspace(-math.pi * 0.6, math.pi * 0.6, 9):
        pts.append((21.25 + 1.2 * math.cos(ang), -4.35 + 1.2 * math.sin(ang), 11.15, 2.15))
    for i in range(35):
        x, y, z = curved_stair_flight_b(i / 34.0)
        pts.append((x, y, z, 1.85))
    return pts


_STAIR_SAMPLES = _build_stair_clearance_samples()


def _curved_stair_cap_z(cx: float, cy: float, r_col: float) -> float:
    """Giới hạn chiều cao đại trụ lục lăng dưới gầm cầu thang vòm cong để nâng đỡ tự nhiên mà `0` bao giờ chạm BVH!"""
    cap = 99.0
    for sx, sy, sz, rc in _STAIR_SAMPLES:
        if math.hypot(cx - sx, cy - sy) < (r_col + rc):
            cap = min(cap, sz - 1.35)
    return cap


# ---------------- 2. Tiện Ích BMesh Khép Kín `2-Manifold` Tuyệt Đối ----------------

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
    area2 = sum(
        poly_2d[i][0] * poly_2d[(i + 1) % len(poly_2d)][1] - poly_2d[(i + 1) % len(poly_2d)][0] * poly_2d[i][1]
        for i in range(len(poly_2d))
    )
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


def add_beveled_column_bm(
    bm: bmesh.types.BMesh,
    poly_xy: list[tuple[float, float]],
    z_bot: float,
    z_top: float,
    tilt_x: float,
    tilt_y: float,
    chamfer: float,
    mat_side: int,
    mat_cap: int,
) -> None:
    if z_top - z_bot < 0.35:
        return
    area2 = sum(
        poly_xy[i][0] * poly_xy[(i + 1) % len(poly_xy)][1] - poly_xy[(i + 1) % len(poly_xy)][0] * poly_xy[i][1]
        for i in range(len(poly_xy))
    )
    pts = list(poly_xy) if area2 >= 0 else list(reversed(poly_xy))
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    ch = min(chamfer, (z_top - z_bot) * 0.22)

    vb = [bm.verts.new((x, y, z_bot)) for x, y in pts]
    vm, vt = [], []
    for x, y in pts:
        dz = tilt_x * (x - cx) + tilt_y * (y - cy)
        zt_v = max(z_bot + 0.25, z_top + dz)
        vm.append(bm.verts.new((x, y, zt_v - ch)))
        vt.append(bm.verts.new((cx + (x - cx) * 0.85, cy + (y - cy) * 0.85, zt_v)))

    n = len(pts)
    bm.faces.new(vb[::-1]).material_index = mat_side
    bm.faces.new(vt).material_index = mat_cap
    for i in range(n):
        j = (i + 1) % n
        f1 = bm.faces.new((vb[i], vb[j], vm[j], vm[i]))
        f1.material_index = mat_side
        f1.smooth = False
        f2 = bm.faces.new((vm[i], vm[j], vt[j], vt[i]))
        f2.material_index = mat_cap
        f2.smooth = False


def add_colossal_armored_hex_monolith_bm(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    r_col: float,
    z_bot: float,
    z_top: float,
    rot_z: float,
    mat_body: int,
    mat_trim: int,
    mat_cap_plate: int,
    rack_dir_xy: tuple[float, float] | None = None,
    add_collar_bands: bool = True,
) -> None:
    """Đại Trụ Lục Lăng Giáp Cơ Khí Khổng Lồ (`Ø 4,3–4,9 m`, `2-manifold` 100%, cực ngầu đúng Concept gốc):
    - Thân lục lăng vát mép vương miện lớn (`chamfer = 0,34 m`) phối thép `gunmetal` / `blued_steel` & gờ đồng cổ trầm.
    - Nắp giáp lục lăng giật cấp (`0,66 × r_col`) nổi trên đỉnh kèm đinh tán góc.
    - Đai khóa lục lăng đồng cổ ôm ngang thân & rãnh dẫn hướng thanh răng đồng vàng (`vertical brass rack channel`) trên mặt hướng ra biển!
    """
    if z_top - z_bot < 0.80:
        return
    poly_main = [
        (cx + r_col * math.cos(rot_z + 2.0 * math.pi * k / 6.0),
         cy + r_col * math.sin(rot_z + 2.0 * math.pi * k / 6.0))
        for k in range(6)
    ]
    # Mặt đỉnh lục lăng rộng phẳng sắc lẹm tông thép xám xanh / gunmetal (không đắp lục giác nâu nhỏ lốm đốm trên đỉnh!)
    add_beveled_column_bm(bm, poly_main, z_bot, z_top, 0.0, 0.0, 0.26, mat_body, mat_cap_plate)

    # Đai khóa lục lăng đồng cổ mảnh ôm ngang thân trụ cao
    h_tot = z_top - z_bot
    if add_collar_bands and h_tot > 7.5:
        for z_band in ([z_top - 4.2] if h_tot <= 12.5 else [z_top - 4.0, z_top - 9.2]):
            if z_band > z_bot + 1.2:
                r_b = r_col * 1.018
                poly_b = [
                    (cx + r_b * math.cos(rot_z + 2.0 * math.pi * k / 6.0),
                     cy + r_b * math.sin(rot_z + 2.0 * math.pi * k / 6.0))
                    for k in range(6)
                ]
                add_beveled_column_bm(bm, poly_b, z_band - 0.14, z_band + 0.14, 0.0, 0.0, 0.03, mat_trim, mat_trim)

    # Rãnh dẫn hướng thép & thanh răng đồng chạy dọc mặt vách ngoài của đại trụ lục lăng!
    if rack_dir_xy is not None and h_tot > 4.2:
        dn = max(1e-4, math.hypot(rack_dir_xy[0], rack_dir_xy[1]))
        ux, uy = rack_dir_xy[0] / dn, rack_dir_xy[1] / dn
        ang_r = math.atan2(uy, ux)
        # Khoảng cách từ tâm lục giác tới tâm mặt phẳng gần hướng (ux, uy) là r_apothem = r_col * cos(30°)
        r_face = r_col * 0.875
        h_rk = min(11.5, h_tot - 2.0)
        z_mid_rk = z_top - 0.85 - 0.5 * h_rk
        # Hai thanh ray má dẫn hướng thép xanh hai bên + thanh đế đồng ở giữa + hàng răng đồng vàng
        tx, ty = -uy, ux
        for s_cheek in (-1, 1):
            add_disjoint_box(
                bm,
                (cx + ux * (r_face + 0.08) + tx * (s_cheek * 0.34), cy + uy * (r_face + 0.08) + ty * (s_cheek * 0.34), z_mid_rk),
                (0.22, 0.16, h_rk),
                mat_idx=1,
                rot_xyz=(0.0, 0.0, ang_r),
            )
        add_disjoint_box(
            bm,
            (cx + ux * (r_face + 0.04), cy + uy * (r_face + 0.04), z_mid_rk),
            (0.14, 0.48, h_rk - 0.12),
            mat_idx=3,
            rot_xyz=(0.0, 0.0, ang_r),
        )
        n_teeth = min(16, max(5, int(h_rk / 0.58)))
        z_r0 = z_mid_rk - 0.5 * h_rk + 0.35
        for kt in range(n_teeth):
            zt_t = z_r0 + (h_rk - 0.70) * kt / max(1, n_teeth - 1)
            add_disjoint_box(
                bm,
                (cx + ux * (r_face + 0.15), cy + uy * (r_face + 0.15), zt_t),
                (0.16, 0.42, 0.22),
                mat_idx=4,
                rot_xyz=(0.0, 0.0, ang_r),
            )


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
) -> None:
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


def add_chain_run_bm(bm: bmesh.types.BMesh, p_start: Vector, p_end: Vector, n_links: int, mat_idx: int) -> None:
    diff_v = p_end - p_start
    if diff_v.length < 1e-3:
        return
    seg_l = diff_v.length / n_links
    u_dir = diff_v.normalized()
    s_perp = u_dir.cross(Vector((0.0, 1.0, 0.0)))
    if s_perp.length < 1e-4:
        s_perp = u_dir.cross(Vector((1.0, 0.0, 0.0)))
    s_perp.normalize()
    t_perp = u_dir.cross(s_perp).normalized()
    for lk in range(n_links):
        c_pt = p_start + diff_v * ((lk + 0.5) / n_links)
        ax1 = s_perp if (lk % 2 == 0) else t_perp
        for sgn in (-1, 1):
            a_p = c_pt - u_dir * (seg_l * 0.56) + ax1 * (sgn * 0.048)
            b_p = c_pt + u_dir * (seg_l * 0.56) + ax1 * (sgn * 0.048)
            add_disjoint_beam(bm, tuple(a_p), tuple(b_p), 0.046, 0.046, mat_idx)


def add_gothic_lancet_window_bm(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z0: float,
    w: float,
    h: float,
    face_axis: str,
    mat_frame: int,
    mat_glass: int,
) -> None:
    """Cửa sổ vòm nhọn Gothic có khung viền đồng vàng & lòng thép sẫm (`2-manifold` 100%)."""
    hw = w * 0.5
    arch_z = max(w * 0.6, h - w * 0.72)
    prof_out = [(-hw - 0.10, -0.06), (hw + 0.10, -0.06), (hw + 0.10, arch_z), (0.0, h + 0.14), (-hw - 0.10, arch_z)]
    prof_in = [(-hw, 0.02), (hw, 0.02), (hw, arch_z - 0.04), (0.0, h), (-hw, arch_z - 0.04)]
    if face_axis == "Y":
        M = Matrix((
            (1.0, 0.0, 0.0, cx),
            (0.0, 0.0, 1.0, cy),
            (0.0, 1.0, 0.0, z0),
            (0.0, 0.0, 0.0, 1.0),
        ))
    else:
        M = Matrix((
            (0.0, 0.0, 1.0, cx),
            (1.0, 0.0, 0.0, cy),
            (0.0, 1.0, 0.0, z0),
            (0.0, 0.0, 0.0, 1.0),
        ))
    add_disjoint_prism_extrusion(bm, M, prof_out, -0.08, 0.08, mat_frame, mat_frame)
    add_disjoint_prism_extrusion(bm, M, prof_in, -0.13, 0.13, mat_glass, mat_glass)


# ---------------- 3. Bánh Răng Đồng Hồ, Bánh Ròng Rọc Rãnh Đôi & Chóp Mũi Khoan Thon Cao (`2-Manifold`) ----------------

def build_manifold_gear(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    spec: dict,
    parent: bpy.types.Object,
    name_prefix: str = "CW_",
) -> bpy.types.Object:
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_mm", 260.0)) * MM
    style = spec.get("style", "spoked_6")
    metal_theme = spec.get("metal_theme", "brass")

    if metal_theme == "steel_bronze":
        mats = ["steel_brushed", "brass_gold", "blued_steel", "aged_bronze"]
    else:
        mats = ["brass_gold", "brass_warm", "aged_bronze", "blued_steel"]

    bm = bmesh.new()
    samples_n = 2 if z >= 88 else 3
    outline = gk.gear_outline(m, z, samples=samples_n)
    n = len(outline)
    rf_m = root_radius(m, z) * MM
    a0 = math.atan2(outline[0][1], outline[0][0])

    if style == "ring_hollow":
        bore_m = float(spec.get("inner_bore_m", max(0.5, rf_m - 3.0 * m * MM)))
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
        for kl in range(8):
            al = 2.0 * math.pi * kl / 8.0
            add_disjoint_box(
                bm,
                (r_lug * math.cos(al), r_lug * math.sin(al), t * 0.50 + 0.026),
                (w_rad, min(0.20, r_lug * 0.10), 0.042),
                mat_idx=1,
                rot_xyz=(0.0, 0.0, al),
            )
        return finalize_bmesh_object(scene, mats_dict, bm, mats, f"{name_prefix}{gid}", parent, uv_scale=0.52)

    is_chunky = bool(spec.get("chunky"))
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
            add_annular_collar_bm(bm, 0.0, 0.0, t * 0.505, t * 0.585, rim_in_m * 0.96, rf_m * 0.95, 24, mat_idx=2)
            add_annular_collar_bm(bm, 0.0, 0.0, -t * 0.585, -t * 0.505, rim_in_m * 0.96, rf_m * 0.95, 24, mat_idx=2)

        prof_hub = [
            (0.0, -t * 0.66),
            (hub_r_m * 1.04, -t * 0.66),
            (hub_r_m * 1.15, -t * 0.40),
            (hub_r_m * 1.15, t * 0.40),
            (hub_r_m * 1.04, t * 0.66),
            (0.0, t * 0.66),
        ]
        add_closed_lathe(bm, Matrix.Identity(4), prof_hub, 18, mat_idx=0, smooth=True)

        n_spokes = 8 if style == "spoked_8" else 6
        sp_len = max(0.04, (rim_in_m - hub_r_m * 1.12) - 0.016)
        sp_r_mid = hub_r_m * 1.12 + 0.5 * sp_len + 0.008
        sp_w = max(0.07, min(0.36, rim_in_m * (0.12 if n_spokes == 8 else 0.15)))
        sp_thk = t * (0.82 if is_chunky else 0.70)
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
                r_fl = hub_r_m * 1.12 + 0.62 * sp_len
                add_disjoint_box(
                    bm,
                    (r_fl * math.cos(ang_s), r_fl * math.sin(ang_s), 0.0),
                    (sp_w * 1.15, sp_w * 1.80, t * 0.76),
                    mat_idx=0,
                    rot_xyz=(0.0, 0.0, ang_s + math.pi * 0.25),
                )
    return finalize_bmesh_object(scene, mats_dict, bm, mats, f"{name_prefix}{gid}", parent, uv_scale=0.52)


def build_grooved_pulley_sheave(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    radius_m: float,
    width_m: float = 0.24,
    n_spokes: int = 6,
) -> bpy.types.Object:
    """Bánh Ròng Rọc Puli Đồng Rãnh Đôi (`2-manifold` 100%, trục cục bộ dọc `+Y` để xoay quanh trục Y của cầu rút!)."""
    mats = ["brass_gold", "aged_bronze", "steel_brushed"]
    bm = bmesh.new()
    M_y = Matrix.Rotation(math.pi * 0.5, 4, "X")
    r_in = radius_m * 0.68
    r_groove = radius_m * 0.87
    hw = width_m * 0.5
    # Vành ròng rọc 2 rãnh chữ V sâu
    prof_rim = [
        (r_in, -hw),
        (radius_m, -hw),
        (radius_m, -hw * 0.65),
        (r_groove, -hw * 0.34),
        (radius_m * 0.98, 0.0),
        (r_groove, hw * 0.34),
        (radius_m, hw * 0.65),
        (radius_m, hw),
        (r_in, hw),
        (r_in, -hw),
    ]
    add_closed_lathe(bm, M_y, prof_rim, 28, 0, smooth=True)
    # Moay-ơ thép & 6 nan hoa đồng vàng (nhìn thấy quay rõ mồn một!)
    r_hub = radius_m * 0.26
    add_closed_lathe(bm, M_y, [(0.0, -hw * 1.25), (r_hub, -hw * 1.25), (r_hub, hw * 1.25), (0.0, hw * 1.25)], 18, 2, smooth=True)
    sp_len = max(0.05, r_in - r_hub * 0.92)
    sp_mid = r_hub * 0.92 + 0.5 * sp_len
    for ks in range(n_spokes):
        ang = 2.0 * math.pi * ks / n_spokes
        add_disjoint_box(
            bm,
            (sp_mid * math.cos(ang), 0.0, sp_mid * math.sin(ang)),
            (sp_len, width_m * 0.55, max(0.06, radius_m * 0.13)),
            mat_idx=1,
            rot_xyz=(0.0, -ang, 0.0),
        )
    return finalize_bmesh_object(scene, mats_dict, bm, mats, name, parent, uv_scale=0.6)


def build_conical_gothic_auger(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
    r_base: float,
    total_h: float,
    n_flutes: int = 4,
    n_turns: float = 2.0,
) -> bpy.types.Object:
    """Chóp Nón Mũi Khoan Thép–Đồng Pháo Đài Gothic Thon Cao Hoành Tráng (`2-manifold` 100%, `0` răng cưa):
    - Chiều cao tổng `total_h = z2 - (z1 + 0.04)` khớp chính xác cao độ Bản thật `v8b` (`Donjon 53,0 m`!).
    """
    bm = bmesh.new()
    cone_h = total_h * 0.84
    finial_h = total_h - cone_h
    n_slices = 36
    cols_per_flute = 8
    seg = n_flutes * cols_per_flute
    rings = []

    for iz in range(n_slices + 1):
        u = iz / float(n_slices)
        z = total_h * u
        if u <= (cone_h / total_h):
            tc = u / (cone_h / total_h)
            flare = 1.05 - 0.05 * min(1.0, tc / 0.10)
            r_env = r_base * flare * ((1.0 - 0.90 * tc) ** 0.96)
            groove_depth = 0.115 * math.sin(math.pi * min(1.0, tc * 1.04))
        else:
            tf = min(1.0, max(0.0, (u - cone_h / total_h) / max(1e-4, finial_h / total_h)))
            r_env = r_base * 0.10 * max(0.030, max(0.0, 1.0 - tf) ** 0.85)
            groove_depth = 0.16 * max(0.0, 1.0 - tf)

        twist = 2.0 * math.pi * n_turns * u
        ring = []
        for k in range(seg):
            ang_local = 2.0 * math.pi * k / float(seg)
            ang_world = ang_local + twist
            sub = k % cols_per_flute
            if sub in (0, 1, 2, 3, 4):
                prof = 1.0 + 0.24 * groove_depth * math.sin(math.pi * (sub + 0.5) / 5.0)
            else:
                g_u = (sub - 4.5) / 3.0
                prof = 1.0 - groove_depth * math.sin(math.pi * g_u)
            r = r_env * prof
            ring.append(bm.verts.new((r * math.cos(ang_world), r * math.sin(ang_world), z)))
        rings.append(ring)

    for iz in range(n_slices):
        ra, rb = rings[iz], rings[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            sub = k % cols_per_flute
            is_brass = (sub in (0, 1, 2, 3, 4)) or (iz <= 1)
            fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            fc.material_index = 0 if is_brass else 1
            fc.smooth = True

    cb = bm.verts.new((0.0, 0.0, 0.0))
    ct = bm.verts.new((0.0, 0.0, total_h))
    for k in range(seg):
        kn = (k + 1) % seg
        bm.faces.new((cb, rings[0][kn], rings[0][k])).material_index = 1
        bm.faces.new((ct, rings[-1][k], rings[-1][kn])).material_index = 0

    for frac_c, n_t in ((0.06, 22), (0.54, 16)):
        zc = cone_h * frac_c
        rc_env = r_base * ((1.0 - 0.90 * frac_c) ** 0.96)
        r_in_c = rc_env * 1.015
        r_rt_c = r_in_c + max(0.035, r_base * 0.030)
        r_tp_c = r_rt_c + max(0.050, r_base * 0.038)
        hh = max(0.045, cone_h * 0.018)
        add_toothed_collar_bm(bm, Matrix.Identity(4), r_in_c, r_rt_c, r_tp_c, zc - hh, zc + hh, n_t, 0, 2)

    return finalize_bmesh_object(
        scene, mats_dict, bm, ["brass_gold", "blued_steel", "steel_brushed"], name, parent, uv_scale=0.65, location=location
    )


# ---------------- 4. Hệ Sóng Bão Đồng–Thép Nhấp Nhô & Chiến Thuyền Viking Cơ Khí ----------------

def build_storm_wave_ribbons(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    spec: dict,
) -> list[bpy.types.Object]:
    wave_objs: list[bpy.types.Object] = []
    mat_list = ["steel_silver", "blued_steel", "brass_warm", "aged_bronze"]

    for w_spec in spec["storm_waves"]:
        wid = w_spec["id"]
        idx = int(w_spec["index"])
        bm = bmesh.new()
        mat_top = idx % 3
        mat_side = 3 if (idx % 2 == 0) else 1

        if w_spec["orientation"] == "front_bay":
            x0, x1 = float(w_spec["x_range"][0]), float(w_spec["x_range"][1])
            yc = float(w_spec["y_center"])
            half_w = float(w_spec["half_width"])
            z_base = -0.52
            n_seg = 68
            rings = []
            for i in range(n_seg + 1):
                u = i / float(n_seg)
                x = x0 + (x1 - x0) * u
                sway_amp = 0.04 if idx == 0 else 0.16
                sway_y = sway_amp * math.sin(0.34 * x + idx * 0.95)
                crest_z = 0.80 + 0.42 * math.sin(0.48 * x + idx * 0.90) + 0.18 * math.cos(0.95 * x - idx * 0.65)
                taper_end = math.sin(math.pi * min(1.0, max(0.06, u))) ** 0.22 if (u < 0.06 or u > 0.94) else 1.0
                zt = z_base + max(0.48, crest_z * taper_end)
                yl = yc + sway_y - half_w
                yr = yc + sway_y + half_w
                ym = yc + sway_y
                rings.append([
                    bm.verts.new((x, yl, z_base)),
                    bm.verts.new((x, yr, z_base)),
                    bm.verts.new((x, yr - half_w * 0.16, zt - 0.14)),
                    bm.verts.new((x, ym - half_w * 0.10, zt + 0.15)),
                    bm.verts.new((x, yl + half_w * 0.16, zt - 0.10)),
                ])
        else:
            y0, y1 = float(w_spec["y_range"][0]), float(w_spec["y_range"][1])
            xc = float(w_spec["x_center"])
            half_w = float(w_spec["half_width"])
            z_base = -0.52
            n_seg = 56
            rings = []
            for i in range(n_seg + 1):
                u = i / float(n_seg)
                y = y0 + (y1 - y0) * u
                sway_x = 0.16 * math.sin(0.36 * y + idx * 0.92)
                crest_z = 0.74 + 0.36 * math.sin(0.50 * y - idx * 0.85) + 0.16 * math.cos(1.02 * y + idx * 0.5)
                zt = z_base + max(0.46, crest_z)
                xl = xc + sway_x - half_w
                xr = xc + sway_x + half_w
                xm = xc + sway_x
                rings.append([
                    bm.verts.new((xl, y, z_base)),
                    bm.verts.new((xr, y, z_base)),
                    bm.verts.new((xr - half_w * 0.16, y, zt - 0.12)),
                    bm.verts.new((xm, y, zt + 0.14)),
                    bm.verts.new((xl + half_w * 0.16, y, zt - 0.12)),
                ])

        m_prof = 5
        for a, b in zip(rings, rings[1:]):
            for k in range(m_prof):
                kn = (k + 1) % m_prof
                fc = bm.faces.new((a[k], a[kn], b[kn], b[k]))
                fc.material_index = mat_top if k in (2, 3) else mat_side
                fc.smooth = (k in (2, 3))
        bm.faces.new(rings[0][::-1]).material_index = mat_side
        bm.faces.new(rings[-1]).material_index = mat_side

        wob = finalize_bmesh_object(scene, mats, bm, mat_list, wid, root, uv_scale=0.32)
        wave_objs.append(wob)
    return wave_objs


def build_mechanized_longship(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    spec: dict,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    sm = spec["longship_motion"]
    cx, cy, cz = sm["base_loc_m"]
    hd_rad = math.radians(float(sm["heading_deg"]))

    mat_list = ["aged_bronze", "brass_gold", "blued_steel", "steel_silver"]
    bm = bmesh.new()
    L, B = 8.80, 1.28
    secs = []
    for i in range(15):
        s = -L * 0.5 + L * i / 14.0
        t = abs(2.0 * s / L)
        b = B * (max(0.05, 1.0 - t ** 2.2) ** 0.70)
        zg = 0.72 + 0.52 * (t ** 3)
        zk = -0.34 + 0.28 * (t ** 2)
        ring_yz = [
            (b, zg),
            (b * 0.92, 0.5 * (zg + zk) + 0.14),
            (b * 0.54, zk + 0.07),
            (0.0, zk),
            (-b * 0.54, zk + 0.07),
            (-b * 0.92, 0.5 * (zg + zk) + 0.14),
            (-b, zg),
        ]
        secs.append([bm.verts.new((s, yy, zz)) for yy, zz in ring_yz])

    n_p = len(secs[0])
    for ra, rb in zip(secs, secs[1:]):
        for k in range(n_p):
            kn = (k + 1) % n_p
            fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            fc.material_index = 2 if k == (n_p - 1) else (1 if k in (0, 5) else 0)
            fc.smooth = (k != n_p - 1)
    bm.faces.new(secs[0][::-1]).material_index = 0
    bm.faces.new(secs[-1]).material_index = 0

    for end_s in (-1, 1):
        pts_stem = [
            (end_s * (L * 0.48), 0.0, 1.10),
            (end_s * (L * 0.54), 0.0, 1.72),
            (end_s * (L * 0.56), 0.0, 2.38),
            (end_s * (L * 0.51), 0.0, 2.86),
        ]
        for pa, pb in zip(pts_stem, pts_stem[1:]):
            add_disjoint_beam(bm, pa, pb, 0.20, 0.24, 1)
        add_disjoint_box(bm, (end_s * (L * 0.50), 0.0, 2.95), (0.44, 0.22, 0.30), 1)

    for side in (-1, 1):
        for i in range(7):
            s = -2.65 + 0.88 * i
            b = B * ((1.0 - abs(2.0 * s / L) ** 2.2) ** 0.70)
            Ms = Matrix.Translation((s, side * (b + 0.05), 0.78)) @ Matrix.Rotation(-side * math.pi * 0.5, 4, "X")
            add_closed_lathe(bm, Ms, [(0.0, 0.0), (0.35, 0.0), (0.35, 0.05), (0.14, 0.10), (0.0, 0.13)], 12, 1 if i % 2 == 0 else 2)

    add_closed_lathe(bm, Matrix.Translation((0.25, 0.0, 0.58)), [(0.0, 0.0), (0.13, 0.0), (0.09, 6.45), (0.0, 6.75)], 10, 1)
    add_disjoint_beam(bm, (0.40, -2.45, 5.85), (0.40, 2.45, 5.85), 0.14, 0.14, 1)
    for k in range(7):
        y0 = -2.28 + 4.56 * k / 7.0
        y1 = -2.28 + 4.56 * (k + 1) / 7.0
        ym = 0.5 * (y0 + y1)
        bulge = 0.38 * (1.0 - (ym / 2.35) ** 2)
        add_disjoint_box(bm, (0.55 + bulge, ym, 3.95), (0.07, (y1 - y0) - 0.02, 3.60), 3 if k % 2 == 0 else 1)

    ship_ob = finalize_bmesh_object(scene, mats, bm, mat_list, "CW_longship", root, uv_scale=0.55, location=(cx, cy, cz))
    ship_ob.rotation_quaternion = Matrix.Rotation(hd_rad, 4, "Z").to_quaternion()

    oar_objs = []
    for side, s_lbl in ((-1, "R"), (1, "L")):
        bmo = bmesh.new()
        piv_y = side * 1.08
        piv_z = 0.72
        add_disjoint_box(bmo, (0.0, 0.0, 0.0), (4.60, 0.09, 0.09), 1)
        for i in range(6):
            sx = -2.15 + 0.86 * i
            p_in = (sx, -side * 0.15, 0.12)
            p_out = (sx - 0.18, side * 1.75, -0.58)
            add_disjoint_beam(bmo, p_in, p_out, 0.065, 0.065, 1)
            add_disjoint_box(bmo, (sx - 0.22, side * 1.88, -0.63), (0.22, 0.42, 0.045), 3, rot_xyz=(side * 0.36, 0.0, 0.0))
        oob = finalize_bmesh_object(scene, mats, bmo, mat_list, f"CW_longship_oars_{s_lbl}", ship_ob, uv_scale=0.65, location=(0.0, piv_y, piv_z))
        oar_objs.append(oob)

    return ship_ob, oar_objs[0], oar_objs[1]


# ---------------- 5. Khu Vực 1 & Khu Vực 2: Đại Trụ Lục Lăng Khổng Lồ Giật Cấp, 12 Đại Trụ Pít-Tông & 2 Hốc Tủ Ăn Khớp ----------------

def _near_piston_slot(x: float, y: float, r_static: float) -> bool:
    for p in PISTON_BASALT_SPECS:
        # Lưới tổ ong chuẩn `R_cell = 2.24 m` có tâm cách nhau `3.88 m`; chỉ bỏ đúng ô tâm của chính đại trụ pít-tông (`dist < 1.25 m`)!
        if math.hypot(x - p[1], y - p[2]) < 1.25:
            return True
    return False


def build_chassis_and_mechanized_islands(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[list[bpy.types.Object], list[float]]:
    """Dựng Khu vực 1 & Khu vực 2 bằng hệ Đại Trụ Lục Lăng Giật Cấp Cỡ Lớn (`r = 2,16..2,42 m`, ít hơn nhưng to gấp ~2,5× & cực ngầu!):
    - Bỏ hẳn sàn đường băng phẳng chữ nhật trên Đảo Trái; chính các đỉnh Đại Trụ Lục Lăng Giật Cấp ghép khít tạo mặt đảo Khu vực 1
      kèm mũi đá lục lăng vươn sang phải phía sau Trụ Cầu Trái (`x -> -13,0 m`) đúng `1:1` bản gốc Concept cơ khí!
    - Khu vực 2 gồm các Đại Trụ Lục Lăng khổng lồ giật bậc từ sóng biển lên vách thành, nẹp đai đồng cổ & rãnh thanh răng cơ khí,
      kết hợp `12` Đại Trụ Lục Lăng Pít-Tông trượt trong cổ dẫn hướng lục lăng đồng (`CW_piston_guide_collars`).
    """
    mat_metals = ["gunmetal", "blued_steel", "steel_brushed", "aged_bronze", "brass_warm", "brass_gold", "sapphire_dial"]

    # 1. Đế sàn `CW_chassis_body` + `CW_blank_plaques`
    bmc = bmesh.new()
    add_disjoint_box(bmc, (0.0, 0.0, 0.5 * (Z_BOT + Z_DECK_BASE)), (2.0 * HX, 2.0 * HY, Z_DECK_BASE - Z_BOT), 0)
    add_disjoint_box(bmc, (6.50, -22.74, -2.55), (52.60, 0.52, 1.56), 3)
    add_disjoint_box(bmc, (6.50, -22.74, -1.70), (52.70, 0.58, 0.18), 4)
    for sy in (-1, 1):
        add_disjoint_box(bmc, (0.0, sy * (HY - 0.16), Z_BOT + 0.22), (2.0 * HX + 0.08, 0.34, 0.44), 3)
    for sx in (-1, 1):
        add_disjoint_box(bmc, (sx * (HX - 0.16), 0.0, Z_BOT + 0.22), (0.34, 2.0 * HY - 0.64, 0.44), 3)
    finalize_bmesh_object(scene, mats, bmc, mat_metals, "CW_chassis_body", mon, uv_scale=0.25)

    bmp = bmesh.new()
    for px, py, rz_p in ((6.5, -23.03, 0.0), (0.0, 23.03, 0.0), (-34.03, 0.0, math.pi * 0.5), (34.03, -8.0, math.pi * 0.5)):
        add_disjoint_box(bmp, (px, py, Z_BOT + 0.36), (4.20, 0.10, 0.46), 5, rot_xyz=(0.0, 0.0, rz_p))
    finalize_bmesh_object(scene, mats, bmp, mat_metals, "CW_blank_plaques", mon, uv_scale=0.6)

    # 2. LƯỚI TỔ ONG ĐẠI TRỤ LỤC LĂNG KHÍT MẠCH 100% (`R_cell = 2,24 m -> dx = 3,880 m, dy = 3,360 m, r_col = 2,165 m` -> `0` lỗ thủng mặt bằng!)
    rng = random.Random(608)
    bm_l = bmesh.new()
    bm_r = bmesh.new()
    static_radii: list[float] = []

    # Lõi thép tối lùi sâu khóa kín khe mạch tổ ong (chừa rỗng hoàn toàn cho 2 hốc tủ, hầm bánh răng & 12 ô pít-tông!)
    add_disjoint_box(bm_l, (-25.2, 0.0, 0.5 * (Z_DECK_BASE + 12.6)), (5.8, 17.6, 12.6 - Z_DECK_BASE), 0)
    add_disjoint_box(bm_r, (16.8, 12.2, 0.5 * (Z_DECK_BASE + 13.5)), (15.0, 12.6, 13.5 - Z_DECK_BASE), 0)

    r_cell = 2.24
    dx_hex = math.sqrt(3.0) * r_cell
    dy_hex = 1.5 * r_cell
    r_col = 2.165
    rot_hex = math.pi / 6.0

    for row in range(13):
        cy = round(-20.16 + row * dy_hex, 4)
        x_start = -31.04 + (0.5 * dx_hex if (row % 2 == 1) else 0.0)
        for col in range(17):
            cx = round(x_start + col * dx_hex, 4)
            if abs(cx) + r_col > HX - 0.15 or abs(cy) + r_col > HY - 0.15:
                continue
            if _near_piston_slot(cx, cy, r_col):
                continue

            m_body = rng.choice((0, 0, 1, 1, 1, 2))
            m_trim = 3
            m_cap = 2 if m_body == 1 else (1 if m_body == 0 else 2)

            # --- KHU VỰC 1: ĐẢO TRÁI TỔ ONG GIẬT CẤP LIỀN KHỐI (`0` khe hở sàn!) ---
            in_left_main = (-31.5 <= cx <= -19.0 and -20.5 <= cy <= 13.6)
            in_left_spur = (-19.0 < cx <= -13.4 and 3.2 <= cy <= 13.6)
            in_left_back = (-29.5 <= cx <= -19.0 and 13.6 < cy <= 17.0)

            if in_left_main or in_left_spur or in_left_back:
                # Chừa khoang Hốc Tủ Cửa Chớp Trái (`row == 0, col in (0, 1, 2)`)
                if cy <= -19.5 and cx <= -22.5:
                    continue
                # Chừa khối trụ đường cầu trái (`cx >= -18.0, y ∈ [-3.0, 4.0]`) nơi đã có `CW_twin_channel_piers` & `g_pierL_0..2`
                if cx >= -18.0 and -3.0 <= cy <= 4.0:
                    continue

                if cx >= -20.0 and -1.0 <= cy <= 3.6:
                    zt_l = 15.65
                    rack_d = None
                elif in_left_spur:
                    zt_l = 15.95 - 0.25 * max(0.0, cx - (-17.5)) + rng.uniform(-0.20, 0.20)
                    rack_d = (1.0, 0.0) if cx > -16.0 else None
                elif in_left_back:
                    zt_l = 13.60 - 0.45 * max(0.0, cy - 13.6)
                    rack_d = (0.0, 1.0)
                else:
                    near_gate = (-28.0 <= cx <= -19.2 and -8.2 <= cy <= 9.2)
                    if near_gate:
                        zt_l = Z_L - rng.uniform(0.08, 0.20)
                        rack_d = (1.0, 0.0) if cx > -20.0 else None
                    else:
                        d_rim = min(cx - (-31.2), -19.2 - cx, cy - (-20.2), 13.6 - cy)
                        zt_l = min(Z_L - 0.14, 14.45 + max(0.0, d_rim) * 0.48 + rng.uniform(-0.28, 0.25))
                        rack_d = (-1.0, 0.0) if cx < -29.5 else ((1.0, 0.0) if cx > -20.5 else (0.0, -1.0))

                add_colossal_armored_hex_monolith_bm(
                    bm_l, cx, cy, r_col, Z_DECK_BASE, zt_l, rot_hex, m_body, m_trim, m_cap, rack_dir_xy=rack_d
                )
                static_radii.append(r_col)
                continue

            # --- KHU VỰC 2: ĐẢO PHẢI TỔ ONG ĐẠI TRỤ LỤC LĂNG LIỀN KHỐI DƯỚI CẦU THANG VÒM CONG ---
            in_right = (cx >= 1.8 and cy >= -13.6) and not (cx < 3.6 and cy < -7.5)
            if in_right:
                # Chừa đúng khoang Hốc Tủ Cửa Chớp Phải (`x >= 28.5, y ∈ [2.7, 16.9]`)
                if cx + r_col >= 28.45 and (cy + r_col >= 2.65 and cy - r_col <= 16.95):
                    continue
                # Chừa khoang Hầm 6 Đại Bánh Răng dưới gầm Sân Lễ Đài (`x ∈ [6.6, 24.4], y ∈ [-3.6, 3.6]`)
                if 6.6 <= cx <= 24.4 and -3.6 <= cy <= 3.6:
                    continue
                # Bỏ lõi sâu khuất hẳn bên dưới lòng Sân Lễ Đài & Thượng Thành (`6.4 <= cx <= 26.2 and 0.2 <= cy <= 19.8`) để giữ tổng trụ gọn `<= 60`
                if 6.4 <= cx <= 26.2 and 0.2 <= cy <= 19.8:
                    continue
                # Chừa mặt trước đường cầu phải nơi có `g_pierR_0..2`
                if cx <= 5.8 and -3.2 <= cy <= 4.0:
                    continue

                sc_z = _curved_stair_cap_z(cx, cy, r_col)
                d_front = cy - (-13.6)
                d_right = 31.2 - cx
                d_edge_r = min(d_front, d_right, 20.4 - cy, cx - 1.8)
                base_h = min(14.55, 4.10 + max(0.0, d_edge_r) * 1.38 + rng.uniform(-0.35, 0.45))

                if 5.2 <= cx <= 27.6 and -1.4 <= cy <= 21.0:
                    base_h = min(base_h, 14.55)

                if 7.2 <= cx <= 21.5 and -8.6 <= cy <= -2.4:
                    base_h = min(base_h, 7.5 + 0.16 * (cx - 7.2))

                zt_r = min(sc_z, base_h)
                if zt_r > Z_DECK_BASE + 1.35:
                    rack_r = (0.0, -1.0) if cy < -6.0 else ((1.0, 0.0) if cx > 27.5 else None)
                    add_colossal_armored_hex_monolith_bm(
                        bm_r, cx, cy, r_col, Z_DECK_BASE, zt_r, rot_hex, m_body, m_trim, m_cap, rack_dir_xy=rack_r
                    )
                    static_radii.append(r_col)
                continue

    finalize_bmesh_object(scene, mats, bm_l, mat_metals, "CW_basalt_cliff_left", mon, uv_scale=0.32)
    finalize_bmesh_object(scene, mats, bm_r, mat_metals, "CW_basalt_cliff_right", mon, uv_scale=0.32)

    # 3. Cổ dẫn hướng lục lăng đồng cổ ôm chân 12 Đại Trụ Pít-Tông (`CW_piston_guide_collars`, khe hở an toàn `+12 cm` `0` chạm BVH!)
    bm_gc = bmesh.new()
    for p_sp in spec["piston_basalts"]:
        px_c, py_c = p_sp["xy_m"]
        rc_p = float(p_sp["radius_m"])
        r_in_g = rc_p + 0.12
        r_out_g = rc_p + 0.34
        z_g0, z_g1 = Z_DECK_BASE, Z_DECK_BASE + 0.72
        rot_g = math.pi / 6.0
        in_pts = [(px_c + r_in_g * math.cos(rot_g + 2 * math.pi * k / 6), py_c + r_in_g * math.sin(rot_g + 2 * math.pi * k / 6)) for k in range(6)]
        out_pts = [(px_c + r_out_g * math.cos(rot_g + 2 * math.pi * k / 6), py_c + r_out_g * math.sin(rot_g + 2 * math.pi * k / 6)) for k in range(6)]
        bi = [bm_gc.verts.new((*in_pts[k], z_g0)) for k in range(6)]
        ti = [bm_gc.verts.new((*in_pts[k], z_g1)) for k in range(6)]
        bo = [bm_gc.verts.new((*out_pts[k], z_g0)) for k in range(6)]
        to = [bm_gc.verts.new((*out_pts[k], z_g1)) for k in range(6)]
        for k in range(6):
            kn = (k + 1) % 6
            bm_gc.faces.new((bo[k], bo[kn], to[kn], to[k])).material_index = 3
            bm_gc.faces.new((bi[kn], bi[k], ti[k], ti[kn])).material_index = 0
            bm_gc.faces.new((to[k], to[kn], ti[kn], ti[k])).material_index = 4
            bm_gc.faces.new((bi[kn], bi[k], bo[k], bo[kn])).material_index = 3
    finalize_bmesh_object(scene, mats, bm_gc, mat_metals, "CW_piston_guide_collars", mon, uv_scale=0.42)

    # 4. Hai Hốc Tủ Cửa Chớp Bánh Răng Mở Cánh (`CW_left_shutter_cabinet` & `CW_right_shutter_cabinet`)
    bm_cl = bmesh.new()
    add_disjoint_box(bm_cl, (-27.35, -19.25, 5.85), (7.60, 0.44, 11.40), 0)
    add_disjoint_box(bm_cl, (-31.05, -20.55, 5.85), (0.54, 2.35, 11.40), 1)
    add_disjoint_box(bm_cl, (-23.65, -20.55, 5.85), (0.54, 2.35, 11.40), 1)
    add_disjoint_box(bm_cl, (-27.35, -20.55, 11.45), (8.00, 2.45, 0.56), 3)
    add_disjoint_box(bm_cl, (-27.35, -20.55, 0.25), (8.00, 2.45, 0.52), 3)
    M_dial_l = Matrix.Translation((-27.35, -19.58, 5.55)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    add_closed_lathe(bm_cl, M_dial_l, [(2.75, -0.06), (3.22, -0.06), (3.22, 0.06), (2.75, 0.06), (2.75, -0.06)], 28, 6)
    add_disjoint_box(bm_cl, (-32.20, -22.15, 5.85), (2.40, 0.24, 10.80), 1, rot_xyz=(0.0, 0.0, math.radians(-24.0)))
    add_disjoint_box(bm_cl, (-32.20, -22.28, 5.85), (1.80, 0.08, 3.20), 3, rot_xyz=(0.0, 0.0, math.radians(-24.0)))
    add_disjoint_box(bm_cl, (-22.95, -22.45, 5.85), (2.40, 0.24, 10.80), 1, rot_xyz=(0.0, 0.0, math.radians(66.0)))
    add_disjoint_box(bm_cl, (-23.08, -22.45, 5.85), (1.80, 0.08, 3.20), 3, rot_xyz=(0.0, 0.0, math.radians(66.0)))
    finalize_bmesh_object(scene, mats, bm_cl, mat_metals, "CW_left_shutter_cabinet", mon, uv_scale=0.38)

    bm_cr = bmesh.new()
    add_disjoint_box(bm_cr, (28.75, 9.80, 6.45), (0.44, 13.80, 16.20), 0)
    add_disjoint_box(bm_cr, (30.15, 3.00, 6.45), (2.55, 0.56, 16.20), 1)
    add_disjoint_box(bm_cr, (30.15, 16.60, 6.45), (2.55, 0.56, 16.20), 1)
    add_disjoint_box(bm_cr, (30.15, 9.80, 14.48), (2.65, 14.20, 0.56), 3)
    add_disjoint_box(bm_cr, (30.15, 9.80, -1.55), (2.65, 14.20, 0.52), 3)
    M_dial_r = Matrix.Translation((29.08, 9.80, 6.10)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
    add_closed_lathe(bm_cr, M_dial_r, [(3.80, -0.06), (4.32, -0.06), (4.32, 0.06), (3.80, 0.06), (3.80, -0.06)], 32, 6)
    add_disjoint_box(bm_cr, (32.15, 1.80, 6.45), (0.26, 2.85, 15.20), 1, rot_xyz=(0.0, 0.0, math.radians(-24.0)))
    add_disjoint_box(bm_cr, (32.28, 1.80, 6.45), (0.08, 2.15, 4.10), 3, rot_xyz=(0.0, 0.0, math.radians(-24.0)))
    add_disjoint_box(bm_cr, (32.25, 17.95, 6.45), (0.26, 2.85, 15.20), 1, rot_xyz=(0.0, 0.0, math.radians(26.0)))
    add_disjoint_box(bm_cr, (32.38, 17.95, 6.45), (0.08, 2.15, 4.10), 3, rot_xyz=(0.0, 0.0, math.radians(26.0)))
    finalize_bmesh_object(scene, mats, bm_cr, mat_metals, "CW_right_shutter_cabinet", mon, uv_scale=0.38)

    # 5. 12 Đại Trụ Lục Lăng Cơ Khí Pít-Tông Cỡ Lớn (`CW_piston_basalt_0..11`, đường kính `~4,0 m`, cực ngầu!)
    piston_objs: list[bpy.types.Object] = []
    for p_sp in spec["piston_basalts"]:
        pid = p_sp["id"]
        cx, cy = p_sp["xy_m"]
        r_c = float(p_sp["radius_m"])
        zb, zt = float(p_sp["z_bot_m"]), float(p_sp["z_top_m"])
        rx_d, ry_d = p_sp["rack_dir_xy"]
        is_br = bool(p_sp["is_bronze"])

        bmp_col = bmesh.new()
        add_colossal_armored_hex_monolith_bm(
            bmp_col,
            0.0,
            0.0,
            r_c,
            zb,
            zt,
            math.pi / 6.0,
            mat_body=1 if not is_br else 0,
            mat_trim=3,
            mat_cap_plate=2 if is_br else 1,
            rack_dir_xy=(float(rx_d), float(ry_d)),
            add_collar_bands=True,
        )
        pob = finalize_bmesh_object(scene, mats, bmp_col, mat_metals, pid, root, uv_scale=0.36, location=(cx, cy, 0.0))
        piston_objs.append(pob)

    return piston_objs, static_radii


# ---------------- 6. Nhà Cổng Chuẩn Concept, Hai Trụ Cầu 7,0 m & Hệ Bánh Răng – Ròng Rọc Nâng Hạ Cầu 26° ----------------

def build_gatehouse_twin_piers_and_bascule_drawbridge(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> dict[str, bpy.types.Object]:
    """Khu vực 1 Nhà Cổng & Cầu Rút Nâng Cấp Truyền Động Ăn Khớp 100%:
    - `CW_gatehouse`: 2 tháp vuông đỉnh răng cưa + con-sơn machicolation chuẩn Concept (`0` mũi khoan trên tháp cổng!),
      song chắn sắt `portcullis`, cờ hiệu dọc hai bên cổng và bệ rãnh đồng đặt Đại tời xích sát chân Tháp Cổng Nam.
    - `CW_twin_channel_piers`: Hai Trụ Cầu Kênh Biển kẹp nhịp biển mở `7,00 m` (`x = -9,00 .. -2,00 m`), mở hốc vòm lộ chuỗi bánh răng ăn khớp.
    - `CW_bascule_tower` + Dàn `6` bánh răng tời 3 cấp ăn khớp vòng chia (`CW_bascule_bull_L/R 36T` ↔ `CW_bascule_idler_L/R 24T` ↔ `CW_bascule_pinion_L/R 18T`)
      + `4` Bánh Ròng Rọc Puli Rãnh Đôi (`CW_pulley_crown_L/R`, `CW_pulley_boom_L/R`) + Palăng Cáp Đứng 4 Nhánh (`CW_hoist_tackle`)
      nâng hạ `CW_drawbridge_leaf` & `CW_bascule_beams` lên góc lớn `26,0°` đẹp mắt, mượt `0` va chạm!
    """
    mat_metals = ["gunmetal", "blued_steel", "steel_brushed", "aged_bronze", "brass_warm", "brass_gold"]

    # --- A. Nhà Cổng 2 Tháp Vuông Răng Cưa Chuẩn Concept (`CW_gatehouse`) ---
    bmg = bmesh.new()
    for (tx, ty), sz, z1 in GATE_TOWERS_CW:
        z_t0 = Z_L - 1.20
        add_disjoint_box(bmg, (tx, ty, 0.5 * (z_t0 + z1)), (sz, sz, z1 - z_t0), 1)
        # Chân đá giáp thép sẫm + gờ chỉ ngang thân + gờ đội machicolation đồng cổ
        add_disjoint_box(bmg, (tx, ty, Z_L + 1.35), (sz + 0.16, sz + 0.16, 2.70), 0)
        add_disjoint_box(bmg, (tx, ty, Z_L + 4.80), (sz + 0.22, sz + 0.22, 0.30), 3)
        add_disjoint_box(bmg, (tx, ty, z1 - 0.34), (sz + 0.54, sz + 0.54, 0.68), 3)
        # Hàng con-sơn (machicolation corbels) đỡ dưới lan can răng cưa đỉnh tháp cổng
        for side_c in range(4):
            for q_off in (-1.65, -0.55, 0.55, 1.65):
                if side_c == 0:
                    cx_c, cy_c = tx + q_off, ty - sz * 0.5 - 0.12
                elif side_c == 1:
                    cx_c, cy_c = tx + q_off, ty + sz * 0.5 + 0.12
                elif side_c == 2:
                    cx_c, cy_c = tx - sz * 0.5 - 0.12, ty + q_off
                else:
                    cx_c, cy_c = tx + sz * 0.5 + 0.12, ty + q_off
                add_disjoint_box(bmg, (cx_c, cy_c, z1 - 0.92), (0.30, 0.30, 0.54), 3)
        # Nẹp góc đồng cổ tán đinh & khe bắn đứng trên mặt tiền
        for sx in (-1, 1):
            for sy in (-1, 1):
                add_disjoint_box(bmg, (tx + sx * (sz * 0.5 - 0.12), ty + sy * (sz * 0.5 - 0.12), 0.5 * (Z_L + z1 - 0.68)), (0.34, 0.34, z1 - 0.68 - Z_L), 3)
        for zz_sl in (Z_L + 3.1, Z_L + 6.4):
            if zz_sl < z1 - 1.4:
                add_disjoint_box(bmg, (tx, ty - sz * 0.5 - 0.02, zz_sl), (0.28, 0.14, 1.35), 0)
                add_disjoint_box(bmg, (tx + sz * 0.5 + 0.02, ty, zz_sl), (0.14, 0.28, 1.35), 0)
        # Sân thượng phẳng bọc thép + răng cưa vuông vức 4 cạnh (KHÔNG có chóp mũi khoan vàng!)
        hs = sz * 0.5 + 0.16
        for side_i in range(4):
            for m_k in (-1.50, 0.0, 1.50):
                if side_i == 0:
                    px, py, sx_m, sy_m = tx + m_k, ty - hs, 0.92, 0.44
                elif side_i == 1:
                    px, py, sx_m, sy_m = tx + m_k, ty + hs, 0.92, 0.44
                elif side_i == 2:
                    px, py, sx_m, sy_m = tx - hs, ty + m_k, 0.44, 0.92
                else:
                    px, py, sx_m, sy_m = tx + hs, ty + m_k, 0.44, 0.92
                add_disjoint_box(bmg, (px, py, z1 + 0.48), (sx_m, sy_m, 0.96), 1)
                add_disjoint_box(bmg, (px, py, z1 + 1.00), (sx_m + 0.08, sy_m + 0.08, 0.12), 3)

    # Khối cổng vòm xuyên suốt `3,4 × 4,7 m` (`gate_passable == True`) + Mái dốc giáp đồng cổ giữa 2 tháp + Cờ hiệu dọc & Song chắn sắt!
    x0, y0, x1, y1 = GATE_BLOCK_CW
    r_arch = GATE_OPEN_W * 0.5
    prof_gate = [(y0, Z_L - 0.8), (BRIDGE_Y - r_arch, Z_L - 0.8), (BRIDGE_Y - r_arch, GATE_SPRING_Z)]
    for k in range(1, 16):
        ang = math.pi * k / 16.0
        prof_gate.append((BRIDGE_Y - r_arch * math.cos(ang), GATE_SPRING_Z + r_arch * math.sin(ang)))
    prof_gate += [(BRIDGE_Y + r_arch, GATE_SPRING_Z), (BRIDGE_Y + r_arch, Z_L - 0.8), (y1, Z_L - 0.8), (y1, GATE_TOP_CW), (y0, GATE_TOP_CW)]
    M_gb = Matrix(((0.0, 0.0, 1.0, 0.0), (1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    add_disjoint_prism_extrusion(bmg, M_gb, prof_gate, x0, x1, 1, 1)

    M_gr = Matrix(((1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    add_disjoint_prism_extrusion(bmg, M_gr, [(-25.65, GATE_TOP_CW), (-21.35, GATE_TOP_CW), (-23.50, GATE_TOP_CW + 2.20)], y0 + 0.20, y1 - 0.20, 3, 1)
    # Chân song chắn sắt portcullis treo ở đỉnh vòm (cao > 20,7 m nên không cản 9 tia kiểm tra `z = 17,4..19,2 m`!)
    for i_p in range(5):
        add_disjoint_box(bmg, (-21.55, BRIDGE_Y - 1.12 + 0.56 * i_p, GATE_SPRING_Z + r_arch - 0.22), (0.10, 0.10, 0.85), 2)
    # Hai cờ hiệu giáp đồng treo dọc hai bên mặt tiền Tháp Cổng đúng `1:1` ảnh Concept!
    for ty_bn in (-3.95, 5.95):
        add_disjoint_box(bmg, (-21.12, ty_bn, Z_L + 4.30), (0.08, 0.92, 2.85), 3)

    # Bệ rãnh cơ khí & Khung giá chữ A đặt sát ngay mặt trước Tháp Cổng Nam (`(-23.55, -7.55, 17.85)`) kèm dây xích kéo thẳng vào lỗ tời tháp!
    wx_g, wy_g, wz_g = -23.55, -7.55, Z_L + 1.28
    add_disjoint_box(bmg, (wx_g, -8.35, Z_L - 0.10), (3.40, 4.60, 0.52), 0)
    add_disjoint_box(bmg, (wx_g, -8.85, Z_L + 0.20), (1.10, 3.40, 0.14), 3)
    for dx_f in (-0.92, 0.92):
        add_disjoint_beam(bmg, (wx_g + dx_f, wy_g - 0.95, Z_L + 0.15), (wx_g + dx_f, wy_g, wz_g + 0.20), 0.26, 0.30, 0)
        add_disjoint_beam(bmg, (wx_g + dx_f, wy_g + 0.95, Z_L + 0.15), (wx_g + dx_f, wy_g, wz_g + 0.20), 0.26, 0.30, 0)
    add_chain_run_bm(bmg, Vector((wx_g, wy_g + 0.55, wz_g + 0.45)), Vector((wx_g, -6.28, wz_g + 1.15)), 8, 2)

    # Đường lát giáp thép–đồng dẫn xuyên qua cổng
    add_disjoint_box(bmg, (-26.40, BRIDGE_Y, Z_D - 0.18), (9.80, 3.35, 0.36), 2)
    finalize_bmesh_object(scene, mats, bmg, mat_metals, "CW_gatehouse", mon, uv_scale=0.36)

    # Đại Trống Tời Xích trước Tháp Cổng Nam (`CW_gate_winch_drum`, đồng trục với `g_gate_winch_0` tại `x = -22.35`!)
    bm_gwd = bmesh.new()
    M_x = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    add_closed_lathe(bm_gwd, M_x, [(0.0, -0.76), (0.68, -0.76), (0.68, 0.76), (0.0, 0.76)], 22, 2)
    for wr in range(-3, 4):
        zc_w = wr * 0.20
        add_closed_lathe(
            bm_gwd, M_x,
            [(0.67, zc_w - 0.042), (0.80, zc_w - 0.042), (0.80, zc_w + 0.042), (0.67, zc_w + 0.042), (0.67, zc_w - 0.042)],
            20, 4,
        )
    gate_drum_ob = finalize_bmesh_object(scene, mats, bm_gwd, mat_metals, "CW_gate_winch_drum", root, uv_scale=0.6, location=(wx_g, wy_g, wz_g))

    # --- B. Hai Trụ Cầu Kênh Biển Kẹp Nhịp Mở `7,00 m` (`CW_twin_channel_piers`, `x = -9,00 .. -2,00 m`) ---
    bmp_br = bmesh.new()
    hw = BRIDGE_W * 0.5
    seat_z = Z_D - 0.42

    # 1) Đường cầu & Trụ Cầu Trái (`x = -21.5 -> -9.00 m`, mở khoang mặt trước `y = -1.52` cho 3 bánh răng `g_pierL_0..2` ăn khớp!)
    add_disjoint_box(bmp_br, (-15.30, BRIDGE_Y, Z_D - 0.45), (12.60, BRIDGE_W, 0.90), 1)
    add_disjoint_box(bmp_br, (-10.25, BRIDGE_Y, 0.5 * (Z_DECK_BASE + seat_z)), (2.50, BRIDGE_W + 0.36, seat_z - Z_DECK_BASE), 0)
    for zb_band in (4.5, 9.2, 13.8):
        add_disjoint_box(bmp_br, (-10.25, BRIDGE_Y, zb_band), (2.66, BRIDGE_W + 0.52, 0.36), 3)
    add_disjoint_box(bmp_br, (-14.80, BRIDGE_Y + 0.85, 0.5 * (2.50 + Z_D - 0.90)), (6.80, 2.30, (Z_D - 0.90) - 2.50), 0)
    # Thanh vòm đồng nách cầu trái đỡ dưới sàn cầu (đặt ở `y = BRIDGE_Y - hw + 0.08 = -1.12` phía sau mặt bánh răng `y = -1.55`!)
    add_disjoint_beam(bmp_br, (-18.8, BRIDGE_Y - hw + 0.18, 9.2), (-11.4, BRIDGE_Y - hw + 0.18, 15.6), 0.36, 0.44, 3)
    for side in (-1, 1):
        add_disjoint_box(bmp_br, (-9.55, BRIDGE_Y + side * (hw + 0.18), Z_D + 0.72), (0.88, 0.82, 1.75), 3)
        add_disjoint_box(bmp_br, (-15.50, BRIDGE_Y + side * (hw - 0.24), Z_D + 0.46), (11.00, 0.36, 0.92), 1)

    # 2) Trụ Cầu Phải & Đường Dẫn Vào Sân Lễ Đài (`x = -2.00 -> +5.00 m`, mở mặt trước cho chuỗi `g_pierR_0..2` ăn khớp!)
    add_disjoint_box(bmp_br, (1.50, BRIDGE_Y, Z_D - 0.45), (7.00, BRIDGE_W, 0.90), 1)
    add_disjoint_box(bmp_br, (-0.75, BRIDGE_Y, 0.5 * (Z_DECK_BASE + seat_z)), (2.50, BRIDGE_W + 1.56, seat_z - Z_DECK_BASE), 0)
    for zb_band in (4.5, 9.2, 13.8):
        add_disjoint_box(bmp_br, (-0.75, BRIDGE_Y, zb_band), (2.66, BRIDGE_W + 1.72, 0.36), 3)
    add_disjoint_box(bmp_br, (2.60, BRIDGE_Y + 0.85, 0.5 * (2.50 + Z_D - 0.90)), (4.50, 2.30, (Z_D - 0.90) - 2.50), 0)
    for side in (-1, 1):
        add_disjoint_box(bmp_br, (2.85, BRIDGE_Y + side * (hw - 0.24), Z_D + 0.46), (4.05, 0.36, 0.92), 1)
    for st_i in range(4):
        st_top = Z_D - 0.20 * st_i
        st_x = 5.18 + 0.36 * st_i
        add_disjoint_box(bmp_br, (st_x, BRIDGE_Y, 0.5 * (Z_C + st_top)), (0.35, 3.80, st_top - Z_C), 4 if st_i == 0 else 2)
    finalize_bmesh_object(scene, mats, bmp_br, mat_metals, "CW_twin_channel_piers", mon, uv_scale=0.35)

    # --- C. Tháp Cầu Rút Đối Trọng 4 Trụ Giằng Chữ X Cao Bề Thế (`CW_bascule_tower`) + Gối Trục Dàn Bánh Răng 3 Cấp ---
    bmt = bmesh.new()
    u_front = -1.56
    u_rear = 0.44
    u_mid = 0.5 * (u_front + u_rear)
    post_y_off = 2.38
    z_base = Z_D + 0.05
    z_eave = 25.60       # Đỉnh khung tháp cao 25.6 m cho phép cần vọt ở 23.3 m nâng góc lớn 26.0° hoàn toàn thoáng 100%!
    z_ridge = 27.55

    for side in (-1, 1):
        vy = BRIDGE_Y + side * post_y_off
        for ux in (u_front, u_rear):
            add_disjoint_box(bmt, (ux, vy, 0.5 * (Z_D - 0.6 + z_eave)), (0.54, 0.54, z_eave - (Z_D - 0.6)), 0)
            for zb_i in (z_base + 1.65, z_base + 3.55, z_base + 5.45, z_eave - 0.40):
                add_disjoint_box(bmt, (ux, vy, zb_i), (0.62, 0.62, 0.14), 3)
        for zg in (z_base + 1.75, z_base + 3.65, z_base + 5.55, z_eave - 0.24):
            add_disjoint_box(bmt, (u_mid, vy, zg), (u_rear - u_front + 0.46, 0.40, 0.32), 1)
        for z_xa, z_xb in ((z_base + 0.25, z_base + 1.65), (z_base + 1.88, z_base + 3.52), (z_base + 3.78, z_base + 5.42)):
            add_disjoint_beam(bmt, (u_front + 0.16, vy, z_xa), (u_rear - 0.16, vy, z_xb), 0.18, 0.20, 3)
            add_disjoint_beam(bmt, (u_rear - 0.16, vy, z_xa), (u_front + 0.16, vy, z_xb), 0.18, 0.20, 3)
        # Tay đòn công-xôn thép đỡ Trục Chính Cần Vọt (`BASCULE_PIV_X = -2.08, z = 23.30`) & 3 chốt trục ngắn bên ngoài (`y = vy + side*0.18`) cho 3 bánh răng ăn khớp!
        add_disjoint_box(bmt, (-1.82, vy, BASCULE_PIV_Z), (0.72, 0.42, 0.48), 1)
        for ax_gx, ax_gz in ((-2.08, 23.30), (-1.038, 21.967), (-0.374, 20.982)):
            add_disjoint_box(bmt, (ax_gx, vy + side * 0.18, ax_gz), (0.24, 0.24, 0.24), 2)
        # Gối đỡ Puli Ròng Rọc Đỉnh Tháp (`CW_pulley_crown_L/R` tại `(-1.62, BRIDGE_Y + side*1.82, 24.05)` thẳng mặt phẳng với Trống Tời!)
        add_disjoint_box(bmt, (u_front, BRIDGE_Y + side * 2.16, 24.05), (0.34, 0.20, 0.34), 3)
        # Dây cáp thép kéo căng từ Trống Tời (`(-0.374, vy_drum, 20.982)`) lên Ròng Rọc Đỉnh Tháp (`(-1.62, vy_drum, 24.05)`) — chừa hở 8 cm ở 2 đầu để 0 chạm BVH!
        vy_dr = BRIDGE_Y + side * 1.82
        add_disjoint_beam(bmt, (-0.58, vy_dr, 21.48), (-1.24, vy_dr, 23.36), 0.055, 0.055, 2)

    for ux in (u_front, u_rear):
        add_disjoint_box(bmt, (ux, BRIDGE_Y, z_eave + 0.08), (0.56, post_y_off * 2.0 + 0.72, 0.46), 1)
    roof_pts_t = [(BRIDGE_Y - post_y_off - 0.58, z_eave + 0.24), (BRIDGE_Y + post_y_off + 0.58, z_eave + 0.24), (BRIDGE_Y, z_ridge)]
    add_disjoint_prism_extrusion(bmt, M_gb, roof_pts_t, u_front - 0.58, u_rear + 0.58, 3, 1)
    add_disjoint_box(bmt, (u_mid, BRIDGE_Y, z_ridge + 0.12), (u_rear - u_front + 1.28, 0.28, 0.24), 4)
    finalize_bmesh_object(scene, mats, bmt, mat_metals, "CW_bascule_tower", mon, uv_scale=0.38)

    # --- D. Dàn `6` Bánh Răng Tời 3 Cấp Ăn Khớp Vòng Chia (`36T ↔ 24T ↔ 18T` × 2 bên) + `2` Trống Tời + `4` Ròng Rọc Puli Rãnh Đôi ---
    bgp = spec["bascule_gears_and_pulleys"]
    tower_gear_objs: dict[str, bpy.types.Object] = {}
    for tg_spec in bgp["meshed_tower_gears"]:
        gob = build_manifold_gear(scene, mats, tg_spec, root, name_prefix="")
        tower_gear_objs[tg_spec["id"]] = gob

    draw_drums: dict[str, bpy.types.Object] = {}
    crown_pulleys: dict[str, bpy.types.Object] = {}
    boom_pulleys: dict[str, bpy.types.Object] = {}

    for side, lbl in ((-1, "R"), (1, "L")):
        # Trống tời xích đồng trục với bánh răng Pinion 18T `(-0.374, BRIDGE_Y + side*1.98, 20.982)` (nằm gọn bên trong trụ tháp, `0` chạm!)
        bmdr = bmesh.new()
        M_ya = Matrix.Rotation(math.pi * 0.5, 4, "X")
        add_closed_lathe(bmdr, M_ya, [(0.0, -0.26), (0.34, -0.26), (0.34, 0.26), (0.0, 0.26)], 18, 4)
        for wr_d in (-0.16, 0.0, 0.16):
            add_closed_lathe(bmdr, M_ya, [(0.33, wr_d - 0.03), (0.41, wr_d - 0.03), (0.41, wr_d + 0.03), (0.33, wr_d + 0.03), (0.33, wr_d - 0.03)], 16, 5)
        dob = finalize_bmesh_object(
            scene, mats, bmdr, mat_metals, f"CW_draw_winch_drum_{lbl}", root, uv_scale=0.6,
            location=(-0.374, BRIDGE_Y + side * 1.82, 20.982),
        )
        draw_drums[lbl] = dob

        # Bánh Ròng Rọc Puli Rãnh Đôi Đỉnh Tháp (`CW_pulley_crown_L/R`, Ø 1.12 m, đồng phẳng với Trống Tời!)
        cp_ob = build_grooved_pulley_sheave(scene, mats, f"CW_pulley_crown_{lbl}", root, radius_m=0.56, width_m=0.22)
        cp_ob.location = Vector((-1.62, BRIDGE_Y + side * 1.82, 24.05))
        crown_pulleys[lbl] = cp_ob

        # Bánh Ròng Rọc Puli Rãnh Đôi Mũi Cần Vọt (`CW_pulley_boom_L/R`, Ø 1.04 m — vừa di chuyển theo mũi cần vọt vừa tự quay cuốn cáp!)
        bp_ob = build_grooved_pulley_sheave(scene, mats, f"CW_pulley_boom_{lbl}", root, radius_m=0.52, width_m=0.22)
        bp_ob.location = Vector((BASCULE_PIV_X + BASCULE_ARM_TIP_DX, BRIDGE_Y + side * BASCULE_SWEEP_Y_OFF, BASCULE_PIV_Z))
        boom_pulleys[lbl] = bp_ob

    # --- E. Cặp Cần Vọt Đối Trọng (`CW_bascule_beams`), Đối Trọng (`CW_bascule_counterweights`), Sàn Cầu Rút (`CW_drawbridge_leaf`) & Palăng Cáp Đứng 4 Nhánh (`CW_hoist_tackle`) ---
    bmb = bmesh.new()
    for side in (-1, 1):
        ly = side * BASCULE_SWEEP_Y_OFF
        # Đòn cần vọt chính nối từ Đuôi Đối Trọng (`+3.48 m`) qua Trục Chính (`0.0`) vươn ra Mũi Puli Kênh Biển (`-6.12 m`, cao ngang `dz = 0` để tạo hình bình hành chuẩn 100%!)
        add_disjoint_beam(bmb, (BASCULE_TAIL_DX, ly, 0.0), (0.0, ly, 0.0), 0.30, 0.42, 3)
        add_disjoint_beam(bmb, (0.0, ly, 0.0), (BASCULE_ARM_TIP_DX + 0.45, ly, 0.0), 0.28, 0.38, 3)
        # Cặp má càng thép chữ U ở mũi cần vọt ôm quanh ròng rọc `CW_pulley_boom` (khe hở rộng `0.36 m` > bề dày puli `0.22 m` -> `0` chạm!)
        for s_jaw in (-0.21, 0.21):
            add_disjoint_box(bmb, (BASCULE_ARM_TIP_DX + 0.18, ly + s_jaw, 0.0), (0.76, 0.08, 0.34), 1)
        # Trụ giằng thép king-post & cáp giằng chịu kéo trên lưng đòn cần vọt
        add_disjoint_box(bmb, (0.0, ly, 0.56), (0.16, 0.16, 0.88), 5)
        add_disjoint_beam(bmb, (BASCULE_ARM_TIP_DX + 0.50, ly, 0.16), (0.0, ly, 0.96), 0.07, 0.07, 5)
        add_disjoint_beam(bmb, (0.0, ly, 0.96), (BASCULE_TAIL_DX - 0.15, ly, 0.16), 0.07, 0.07, 5)
    for t_sp in (0.42, 0.82):
        add_disjoint_beam(bmb, (BASCULE_ARM_TIP_DX * t_sp, -BASCULE_SWEEP_Y_OFF, 0.0), (BASCULE_ARM_TIP_DX * t_sp, BASCULE_SWEEP_Y_OFF, 0.0), 0.20, 0.20, 4)
    add_disjoint_beam(bmb, (BASCULE_TAIL_DX, -BASCULE_SWEEP_Y_OFF - 0.16, 0.0), (BASCULE_TAIL_DX, BASCULE_SWEEP_Y_OFF + 0.16, 0.0), 0.26, 0.30, 4)
    basc_beams_ob = finalize_bmesh_object(
        scene, mats, bmb, mat_metals, "CW_bascule_beams", root, uv_scale=0.45,
        location=(BASCULE_PIV_X, BRIDGE_Y, BASCULE_PIV_Z),
    )

    # Khối Đối Trọng Thép Đai Đồng treo thẳng đứng ở đuôi cần (`CW_bascule_counterweights`, luôn thẳng đứng trọng trường `0°`!)
    bmcw = bmesh.new()
    for side in (-1, 1):
        ly = side * BASCULE_SWEEP_Y_OFF
        add_chain_run_bm(bmcw, Vector((0.0, ly, -0.22)), Vector((0.0, ly, -1.25)), 10, 2)
        add_disjoint_box(bmcw, (0.0, ly, -1.78), (0.94, 0.78, 0.98), 0)
        add_disjoint_box(bmcw, (0.0, ly, -1.78), (1.02, 0.84, 0.14), 5)
        add_disjoint_box(bmcw, (0.0, ly, -1.78), (0.14, 0.84, 1.04), 5)
    basc_cw_ob = finalize_bmesh_object(
        scene, mats, bmcw, mat_metals, "CW_bascule_counterweights", root, uv_scale=0.48,
        location=(BASCULE_PIV_X + BASCULE_TAIL_DX, BRIDGE_Y, BASCULE_PIV_Z),
    )

    # Sàn Cầu Rút Giàn Thép–Đồng (`CW_drawbridge_leaf`, `x_local ∈ [-6.78, -0.16]` từ `hinge_x = -2.08` -> vươn qua kênh 7m tới `-8.86 m`, `0` đụng 2 trụ cầu ở mọi góc nâng 0°..26°!)
    leaf_x0 = -6.78
    leaf_x1 = -0.16
    leaf_len = leaf_x1 - leaf_x0
    leaf_mid = 0.5 * (leaf_x0 + leaf_x1)
    leaf_w = 3.28
    bml = bmesh.new()
    for dy_g in (-1.40, -0.48, 0.48, 1.40):
        add_disjoint_box(bml, (leaf_mid, dy_g, -0.06), (leaf_len, 0.22, 0.18), 1)
    for side in (-1, 1):
        ly_st = side * 1.40
        add_disjoint_box(bml, (leaf_mid, ly_st, -0.58), (2.70, 0.20, 0.20), 3)
        add_disjoint_beam(bml, (leaf_x0 + 0.55, ly_st, -0.10), (leaf_mid - 1.32, ly_st, -0.58), 0.20, 0.20, 3)
        add_disjoint_beam(bml, (leaf_x1 - 0.35, ly_st, -0.10), (leaf_mid + 1.32, ly_st, -0.58), 0.20, 0.20, 3)
    n_pl = 22
    pitch_pl = leaf_len / n_pl
    for i in range(n_pl):
        px_l = leaf_x1 - (i + 0.5) * pitch_pl
        add_disjoint_box(bml, (px_l, 0.0, 0.07), (pitch_pl - 0.02, leaf_w, 0.08), 3 if i % 2 == 0 else 2)
    for side in (-1, 1):
        ly_c = side * (leaf_w * 0.5 - 0.13)
        add_disjoint_box(bml, (leaf_mid, ly_c, 0.20), (leaf_len, 0.22, 0.16), 4)
        add_disjoint_box(bml, (leaf_mid, ly_c, 0.80), (leaf_len - 0.24, 0.16, 0.12), 4)
        for kp in range(6):
            px_p = leaf_x1 - 0.35 - (leaf_len - 0.75) * kp / 5.0
            add_disjoint_box(bml, (px_p, ly_c, 0.50), (0.16, 0.18, 0.52), 1)
        # Tai móc sắt ở đúng `x_local = BASCULE_ARM_TIP_DX = -6.12 m` đón thẳng Cụm Palăng Ròng Rọc Đứng!
        add_disjoint_box(bml, (BASCULE_ARM_TIP_DX, side * BASCULE_SWEEP_Y_OFF, 0.34), (0.34, 0.22, 0.48), 5)

    leaf_ob = finalize_bmesh_object(
        scene, mats, bml, mat_metals, "CW_drawbridge_leaf", root, uv_scale=0.45,
        location=(BASCULE_HINGE_X, BRIDGE_Y, BASCULE_HINGE_Z),
    )

    # Cụm Palăng Ròng Rọc Cáp/Xích Đứng 4 Nhánh (`CW_hoist_tackle`):
    # Đặt gốc tại `(BASCULE_HINGE_X + BASCULE_ARM_TIP_DX, BRIDGE_Y, BASCULE_HINGE_Z)`.
    # Vì `piv_x == hinge_x` và cùng bán kính tay đòn `-6.12 m`, khoảng cách thẳng đứng từ mặt sàn cầu tới tâm ròng rọc mũi cần vọt
    # LUÔN BẰNG `H_span = BASCULE_PIV_Z - BASCULE_HINGE_Z = 6.54 m` và LUÔN THẲNG ĐỨNG 0,000° ở mọi góc nâng cầu 0°..26°!
    h_span = BASCULE_PIV_Z - BASCULE_HINGE_Z   # 6.54 m
    bm_ht = bmesh.new()
    M_pul = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for side in (-1, 1):
        ly = side * BASCULE_SWEEP_Y_OFF
        # Cụm Puli dưới (Snatch Block) gắn đồng vàng + bánh ròng rọc dưới Ø 0.72 m ở `z = +0.92 m`
        add_disjoint_box(bm_ht, (0.0, ly, 0.92), (0.48, 0.28, 0.68), 3)
        add_closed_lathe(bm_ht, Matrix.Translation((0.0, ly, 0.92)) @ M_pul, [(0.0, -0.09), (0.36, -0.09), (0.36, 0.09), (0.0, 0.09)], 18, 5)
        # 2 Nhánh cáp thép song song + 1 tuyến xích mắt xích 3D ở giữa căng thẳng tắp từ cụm Puli dưới (`z = 1.26 m`) lên ôm sát hai má ròng rọc trên (`z = h_span - 0.56 = 5.98 m`)!
        for dx_cab in (-0.36, 0.36):
            add_disjoint_beam(bm_ht, (dx_cab, ly, 0.95), (dx_cab, ly, h_span - 0.15), 0.055, 0.055, 2)
        add_chain_run_bm(bm_ht, Vector((0.0, ly, 1.28)), Vector((0.0, ly, h_span - 0.58)), 16, 4)

    hoist_tackle_ob = finalize_bmesh_object(
        scene, mats, bm_ht, mat_metals, "CW_hoist_tackle", root, uv_scale=0.5,
        location=(BASCULE_HINGE_X + BASCULE_ARM_TIP_DX, BRIDGE_Y, BASCULE_HINGE_Z),
    )

    return {
        "gate_drum": gate_drum_ob,
        "draw_drum_L": draw_drums["L"],
        "draw_drum_R": draw_drums["R"],
        "pulley_crown_L": crown_pulleys["L"],
        "pulley_crown_R": crown_pulleys["R"],
        "pulley_boom_L": boom_pulleys["L"],
        "pulley_boom_R": boom_pulleys["R"],
        "tower_gears": tower_gear_objs,
        "beams": basc_beams_ob,
        "counterweights": basc_cw_ob,
        "leaf": leaf_ob,
        "hoist_tackle": hoist_tackle_ob,
    }


# ---------------- 7. Cầu Thang Vòm Cong 2 Tầng Khu Vực 2, Sân Lễ Đài Thoáng Sạch & Lâu Đài Gothic Cao Vút `53,0 m` ----------------

def stair_mouth_rects_e6() -> list[tuple[float, float, float, float, float]]:
    return [
        (4.10, BRIDGE_Y - 2.35, 6.20, BRIDGE_Y + 2.35, Z_C),
        (5.10, -2.35, 8.20, -0.55, Z_C),
        (12.65, 11.65, 16.95, 13.35, Z_K),
    ]


def _add_curved_viaduct_flight_bm(
    bm: bmesh.types.BMesh,
    curve_fn: callable,
    n_steps: int,
    width: float,
    arch_interval: int = 5,
) -> None:
    """Dựng vế cầu thang vòm cong điêu khắc bằng đồng cổ – thép phay xước – tay vịn đồng vàng + vòng khuyên con-sơn dưới bụng dầm!"""
    hw = width * 0.5
    pts = [curve_fn(i / float(n_steps)) for i in range(n_steps + 1)]

    for i in range(n_steps):
        p0 = Vector(pts[i])
        p1 = Vector(pts[i + 1])
        pm = (p0 + p1) * 0.5
        d = p1 - p0
        ang_z = math.atan2(d.y, d.x)
        step_len = max(0.32, math.hypot(d.x, d.y) + 0.06)
        nx_perp, ny_perp = -math.sin(ang_z), math.cos(ang_z)

        # Mặt bậc thang khía đồng–thép
        add_disjoint_box(bm, (pm.x, pm.y, p1.z - 0.08), (step_len, width, 0.16), 4 if i % 2 == 0 else 2, rot_xyz=(0.0, 0.0, ang_z))

        # Hai dầm má thang cong liên hoàn + thanh răng đồng dưới bụng dầm + lan can tay vịn đồng vàng
        for side in (-1, 1):
            off = side * (hw + 0.13)
            q0 = (p0.x + nx_perp * off, p0.y + ny_perp * off, p0.z - 0.18)
            q1 = (p1.x + nx_perp * off, p1.y + ny_perp * off, p1.z - 0.18)
            add_disjoint_beam(bm, q0, q1, 0.22, 0.44, 3)
            r0 = (p0.x + nx_perp * off, p0.y + ny_perp * off, p0.z + 0.92)
            r1 = (p1.x + nx_perp * off, p1.y + ny_perp * off, p1.z + 0.92)
            add_disjoint_beam(bm, r0, r1, 0.10, 0.10, 5)
            if i % 3 == 0:
                add_disjoint_box(bm, (q0[0], q0[1], p0.z + 0.44), (0.11, 0.11, 0.92), 4, rot_xyz=(0.0, 0.0, ang_z))

        # Con-sơn vòm đồng & vòng khuyên cơ khí chạm lọng dưới bụng cầu thang (đúng chất viaduct của ảnh Concept!)
        if i > 1 and i < n_steps - 1 and (i % arch_interval == 2):
            add_disjoint_box(bm, (pm.x, pm.y, p1.z - 0.88), (0.34, width + 0.24, 1.35), 3, rot_xyz=(0.0, 0.0, ang_z))
            # Vòng khuyên đồng trang trí mặt ngoài gầm thang
            ox_r = pm.x - nx_perp * (hw + 0.10)
            oy_r = pm.y - ny_perp * (hw + 0.10)
            M_ring = Matrix.Translation((ox_r, oy_r, p1.z - 0.85)) @ Matrix.Rotation(ang_z, 4, "Z") @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            add_closed_lathe(bm, M_ring, [(0.32, -0.07), (0.48, -0.07), (0.48, 0.07), (0.32, 0.07), (0.32, -0.07)], 18, 5)


def build_stairs_courtyard_and_gothic_keep(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[list[tuple[bpy.types.Object, int]], bpy.types.Object]:
    mat_metals = ["gunmetal", "blued_steel", "steel_brushed", "aged_bronze", "brass_warm", "brass_gold", "crimson_spear"]

    # --- 1. Khu Vực 2: Cổng Vòm Bến Thuyền & Tuyến Cầu Thang Vòm Cong Điêu Khắc 2 Tầng (`CW_zigzag_stairs`) ---
    bms = bmesh.new()
    # Bến thuyền bán nguyệt & Tháp Cổng Vòm Bến Thuyền (`(0.95, -7.25, z = 2.00 m)` khớp `1:1` góc dưới-trái Khu vực 2 trong Concept gốc!)
    M_quay = Matrix.Translation((1.05, -8.35, 0.0))
    add_closed_lathe(bms, M_quay, [(0.0, Z_DECK_BASE), (2.05, Z_DECK_BASE), (2.05, 1.98), (0.0, 1.98)], 12, 0, smooth=False)
    add_closed_lathe(bms, M_quay, [(0.0, 1.98), (2.14, 1.98), (2.14, 2.12), (0.0, 2.12)], 12, 3, smooth=False)
    # Tháp cổng vòm nhỏ bằng thép–đồng ở bến thuyền (`x ∈ [-0.15, 2.25], y ∈ [-7.45, -5.85], z = 2.0 -> 5.8 m` có cửa vòm mở ra bến!)
    add_disjoint_box(bms, (0.15, -6.70, 3.85), (0.62, 1.50, 3.70), 1)
    add_disjoint_box(bms, (1.95, -6.70, 3.85), (0.62, 1.50, 3.70), 1)
    add_disjoint_box(bms, (1.05, -6.70, 5.45), (2.46, 1.62, 0.85), 3)
    add_disjoint_box(bms, (1.05, -6.70, 6.02), (2.60, 1.74, 0.28), 4)

    # Vế Dưới Uốn Cong (Flight A — 28 bậc cong mềm mại) + Vế Trên Uốn Cong (Flight B — 18 bậc cong chữ S)
    _add_curved_viaduct_flight_bm(bms, curved_stair_flight_a, n_steps=28, width=2.28, arch_interval=5)
    _add_curved_viaduct_flight_bm(bms, curved_stair_flight_b, n_steps=18, width=2.24, arch_interval=4)

    # Chiếu Nghỉ Vòng Cua Lục Giác Gọn Đẹp (`(21.10, -4.35, z = 11.18 m)` — xóa bỏ hoàn toàn tấm ván vuông thô kệch cũ!)
    M_turn = Matrix.Translation((21.10, -4.35, 0.0)) @ Matrix.Rotation(math.pi / 6.0, 4, "Z")
    add_closed_lathe(bms, M_turn, [(0.0, 10.45), (2.25, 10.45), (2.35, 11.18), (0.0, 11.18)], 6, 1, smooth=False)
    add_closed_lathe(bms, M_turn, [(0.0, 11.18), (2.42, 11.18), (2.42, 11.30), (0.0, 11.30)], 6, 3, smooth=False)
    # Lan can đồng ôm vòng cua bên phải chiếu nghỉ
    for ka_r in range(4):
        a0_r = math.radians(-68.0 + 34.0 * ka_r)
        a1_r = math.radians(-68.0 + 34.0 * (ka_r + 1))
        p_ra = (21.10 + 2.15 * math.cos(a0_r), -4.35 + 2.15 * math.sin(a0_r), 11.75)
        p_rb = (21.10 + 2.15 * math.cos(a1_r), -4.35 + 2.15 * math.sin(a1_r), 11.75)
        add_disjoint_beam(bms, p_ra, p_rb, 0.18, 0.88, 3)

    # Thềm đón ngắn nối đỉnh Vế Cong B vào miệng Sân Lễ Đài (`(6.65, -1.10, z = 16.00 m)`)
    add_disjoint_box(bms, (6.65, -1.25, Z_C - 0.32), (2.50, 1.35, 0.64), 1)
    add_disjoint_box(bms, (6.65, -1.25, Z_C + 0.03), (2.56, 1.40, 0.06), 4)
    finalize_bmesh_object(scene, mats, bms, mat_metals, "CW_zigzag_stairs", mon, uv_scale=0.40)

    # --- 2. Sân Lễ Đài Mở Hầm 6 Đại Bánh Răng Ăn Khớp & Thượng Thành Gothic (`CW_court_citadel`) ---
    bmf = bmesh.new()
    cx0, cy0, cx1, cy1 = COURT
    ax_c, ay_c = ALTAR_XY
    r_well = 5.05
    add_disjoint_box(bmf, (0.5 * (cx0 + (ax_c - r_well)), 0.5 * (cy0 + cy1), 15.38), ((ax_c - r_well) - cx0, cy1 - cy0, 1.24), 1)
    add_disjoint_box(bmf, (0.5 * ((ax_c + r_well) + cx1), 0.5 * (cy0 + cy1), 15.38), (cx1 - (ax_c + r_well), cy1 - cy0, 1.24), 1)
    add_disjoint_box(bmf, (ax_c, 0.5 * (cy0 + (ay_c - r_well)), 15.38), (2.0 * r_well, (ay_c - r_well) - cy0, 1.24), 1)
    add_disjoint_box(bmf, (ax_c, 0.5 * ((ay_c + r_well) + cy1), 15.38), (2.0 * r_well, cy1 - (ay_c + r_well), 1.24), 1)
    add_disjoint_box(bmf, (ax_c, ay_c, 15.52), (2.0 * r_well + 0.20, 2.0 * r_well + 0.20, 0.38), 0)
    add_annular_collar_bm(bmf, ax_c, ay_c, 15.72, Z_C + 0.14, 4.98, 5.42, 40, 4)

    # Trụ biên & vách hậu hầm đại bánh răng dưới gầm Sân Lễ Đài (mở toang cửa hầm `x = 8.4 .. 22.8 m`, vách hậu lùi về `y = +1.85 m` cách `g_vault` `> 2.2 m`!)
    add_disjoint_box(bmf, (6.65, 0.5 * (cy0 + cy1), 8.50), (3.30, cy1 - cy0, 12.50), 0)
    add_disjoint_box(bmf, (25.65, 0.5 * (cy0 + cy1), 8.50), (5.70, cy1 - cy0, 12.50), 0)
    add_disjoint_box(bmf, (15.60, 7.15, 8.50), (14.60, 10.50, 12.50), 0)
    # Chân kính Hồng Ngọc lớn trên trụ phải hầm bánh răng (`(23.25, -1.28, 12.15)` đúng vị trí cạnh vòng cua cầu thang trong Concept!)
    M_jwl = Matrix.Translation((23.25, -1.28, 12.15)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    add_closed_lathe(bmf, M_jwl, [(0.0, -0.14), (0.82, -0.14), (0.82, 0.10), (0.0, 0.10)], 20, 5)
    add_closed_lathe(bmf, M_jwl, [(0.0, 0.10), (0.58, 0.10), (0.50, 0.26), (0.0, 0.32)], 20, 6)

    # Thượng Thành (`CITADEL`, `z = 2.0 -> 19.50 m`) kèm dãy cửa sổ vòm nhọn Gothic dọc tường chắn mặt trước!
    ux0, uy0, ux1, uy1 = CITADEL
    add_disjoint_box(bmf, (0.5 * (ux0 + ux1), 0.5 * (uy0 + uy1), 0.5 * (2.0 + Z_K)), (ux1 - ux0, uy1 - uy0, Z_K - 2.0), 1)
    add_disjoint_box(bmf, (0.5 * (ux0 + ux1), uy0 - 0.14, Z_K - 0.42), (ux1 - ux0 + 0.24, 0.34, 0.36), 3)
    for lx_w in (9.6, 11.4, 18.2, 20.4, 22.6):
        add_gothic_lancet_window_bm(bmf, lx_w, uy0 - 0.02, Z_C + 0.75, 0.72, 1.95, "Y", 3, 0)

    def _add_crenel_segment(p0_xy, p1_xy, z_fl, h_w=0.95, t_w=0.50):
        L_seg = math.hypot(p1_xy[0] - p0_xy[0], p1_xy[1] - p0_xy[1])
        if L_seg < 0.55:
            return
        rz_s = math.atan2(p1_xy[1] - p0_xy[1], p1_xy[0] - p0_xy[0])
        mx, my = 0.5 * (p0_xy[0] + p1_xy[0]), 0.5 * (p0_xy[1] + p1_xy[1])
        add_disjoint_box(bmf, (mx, my, z_fl + h_w * 0.5), (L_seg, t_w, h_w), 1, rot_xyz=(0.0, 0.0, rz_s))
        n_m = max(1, int(L_seg / 1.35))
        for im in range(n_m):
            s = (im + 0.5) / n_m
            px_m = p0_xy[0] + (p1_xy[0] - p0_xy[0]) * s
            py_m = p0_xy[1] + (p1_xy[1] - p0_xy[1]) * s
            add_disjoint_box(bmf, (px_m, py_m, z_fl + h_w + 0.28), (L_seg / n_m * 0.56, t_w + 0.08, 0.56), 3, rot_xyz=(0.0, 0.0, rz_s))

    _add_crenel_segment((cx0 + 0.30, 3.65), (cx0 + 0.30, 10.60), Z_C)
    _add_crenel_segment((8.45, cy0 + 0.30), (cx1 - 0.30, cy0 + 0.30), Z_C)
    _add_crenel_segment((cx1 - 0.30, cy0 + 0.30), (cx1 - 0.30, 6.40), Z_C)

    _add_crenel_segment((9.65, uy0 + 0.30), (12.40, uy0 + 0.30), Z_K)
    _add_crenel_segment((17.20, uy0 + 0.30), (23.60, uy0 + 0.30), Z_K)
    _add_crenel_segment((ux0 + 0.30, 15.20), (ux0 + 0.30, uy1 - 0.30), Z_K)
    _add_crenel_segment((ux0 + 0.30, uy1 - 0.30), (23.60, uy1 - 0.30), Z_K)

    sx0, sy0, sx1, sy1 = CIT_STAIR
    for i in range(11):
        zt_c = Z_C + (Z_K - Z_C) * (i + 1) / 11.0
        vy_c = sy0 + (sy1 - sy0) * (i + 0.5) / 11.0
        add_disjoint_box(bmf, (0.5 * (sx0 + sx1), vy_c, 0.5 * (Z_C + zt_c)), (sx1 - sx0, (sy1 - sy0) / 11.0 + 0.02, zt_c - Z_C), 4 if i % 2 == 0 else 2)
    for s_side in (sx0 - 0.24, sx1 + 0.24):
        add_disjoint_beam(bmf, (s_side, sy0, Z_C + 0.45), (s_side, sy1, Z_K + 0.45), 0.42, 0.85, 3)

    finalize_bmesh_object(scene, mats, bmf, mat_metals, "CW_court_citadel", mon, uv_scale=0.35)

    # Con lắc đồng hồ lớn trong hầm dưới Sân Lễ Đài (`CW_pendulum`, đặt ở `y = -1.42` phía trước mặt phẳng bánh răng hầm `y = -0.55`!)
    bmp_pd = bmesh.new()
    add_disjoint_box(bmp_pd, (0.0, 0.0, -1.85), (0.14, 0.10, 3.70), 4)
    M_bob = Matrix.Translation((0.0, 0.0, -3.85)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    add_closed_lathe(bmp_pd, M_bob, [(0.0, -0.14), (0.78, -0.14), (0.86, 0.0), (0.78, 0.14), (0.0, 0.14)], 24, 5)
    pendulum_ob = finalize_bmesh_object(scene, mats, bmp_pd, mat_metals, "CW_pendulum", root, uv_scale=0.55, location=(22.05, -1.42, 14.35))

    # Bệ thờ lục giác kim khí & Ngọn thương đỏ `Gáe Bulg` độc tôn (`0` chậu lửa, `0` rắn/xoáy tím, `0` cầu chàm!)
    bma = bmesh.new()
    add_closed_lathe(
        bma, Matrix.Translation((ax_c, ay_c, 15.72)),
        [(0.0, 0.0), (1.75, 0.0), (1.75, 0.46), (1.30, 0.46), (1.30, 0.84), (0.88, 0.84), (0.88, 1.20), (0.0, 1.20)],
        6, 0, smooth=False,
    )
    add_annular_collar_bm(bma, ax_c, ay_c, 16.56, 16.68, 0.90, 1.34, 6, 5)
    finalize_bmesh_object(scene, mats, bma, mat_metals, "CW_altar", mon, uv_scale=0.5)

    bm_sp = bmesh.new()
    z_sp0 = 16.92
    add_closed_lathe(
        bm_sp, Matrix.Translation((ax_c, ay_c, z_sp0)),
        [(0.0, 0.0), (0.11, 0.0), (0.095, 4.65), (0.19, 4.75), (0.35, 5.05), (0.20, 5.80), (0.0, 6.75)],
        12, 6, smooth=True,
    )
    add_annular_collar_bm(bm_sp, ax_c, ay_c, z_sp0 + 4.52, z_sp0 + 4.72, 0.09, 0.21, 12, 5)
    for sgn_b in (-1, 1):
        add_disjoint_beam(bm_sp, (ax_c, ay_c, z_sp0 + 5.15), (ax_c + sgn_b * 0.52, ay_c, z_sp0 + 4.65), 0.09, 0.15, 6)
        add_disjoint_beam(bm_sp, (ax_c, ay_c, z_sp0 + 5.55), (ax_c + sgn_b * 0.38, ay_c, z_sp0 + 5.18), 0.08, 0.12, 6)
    finalize_bmesh_object(scene, mats, bm_sp, mat_metals, "CW_gae_bulg_spear", mon, uv_scale=0.8)

    # --- 3. Đại Điện Gothic Hoành Tráng Cao Vút Đúng Chuẩn Bản Thật `v8b` (`zt = 31,50 m → ridge = 35,10 m`, `CW_keep_hall`) ---
    bmk = bmesh.new()
    kx0, ky0, kx1, ky1 = KEEP
    zt_keep = 31.50
    z_ridge_k = 35.10
    k_mid_x = 0.5 * (kx0 + kx1)   # 14.80
    add_disjoint_box(bmk, (k_mid_x, 0.5 * (ky0 + ky1), 0.5 * (Z_K + zt_keep)), (kx1 - kx0, ky1 - ky0, zt_keep - Z_K), 1)
    add_disjoint_box(bmk, (k_mid_x, 0.5 * (ky0 + ky1), Z_K + 6.80), (kx1 - kx0 + 0.28, ky1 - ky0 + 0.28, 0.34), 3)
    add_disjoint_box(bmk, (k_mid_x, 0.5 * (ky0 + ky1), zt_keep - 0.22), (kx1 - kx0 + 0.44, ky1 - ky0 + 0.44, 0.44), 3)

    # 4 Trụ ốp Gothic mặt tiền (chừa trục giữa `i_p == 2` cho Đại Cổng Vòm Nhọn & Cửa Sổ Hoa Hồng `g_keep_rose`!)
    for i_p in range(5):
        if i_p == 2:
            continue
        px_pil = kx0 + 0.70 + (kx1 - kx0 - 1.40) * i_p / 4.0
        add_disjoint_box(bmk, (px_pil, ky0 - 0.32, 0.5 * (Z_K + zt_keep - 1.5)), (0.66, 0.66, zt_keep - 1.5 - Z_K), 0)
        add_closed_lathe(
            bmk, Matrix.Translation((px_pil, ky0 - 0.32, zt_keep - 1.5)),
            [(0.0, 0.0), (0.42, 0.0), (0.42, 0.48), (0.28, 0.62), (0.0, 2.45)],
            6, 4, smooth=False,
        )

    # 3 Tầng cửa sổ vòm nhọn Gothic (`lancet`) mặt tiền & mặt Đông `+X` + Đại Cổng Vòm Nhọn `4,6 m`!
    for i_l in range(4):
        if i_l in (1, 2):
            continue
        ux_l = kx0 + 0.70 + (kx1 - kx0 - 1.40) * (i_l + 0.5) / 4.0
        add_gothic_lancet_window_bm(bmk, ux_l, ky0 - 0.02, Z_K + 3.40, 0.86, 3.10, "Y", 4, 0)
        add_gothic_lancet_window_bm(bmk, ux_l, ky0 - 0.02, Z_K + 7.60, 0.72, 2.50, "Y", 4, 0)
    for j_l in range(3):
        vy_l = ky0 + (ky1 - ky0) * (j_l + 0.5) / 3.0
        add_gothic_lancet_window_bm(bmk, kx1 + 0.02, vy_l, Z_K + 3.80, 0.80, 3.20, "X", 4, 0)
        add_gothic_lancet_window_bm(bmk, kx1 + 0.02, vy_l, Z_K + 8.10, 0.68, 2.30, "X", 4, 0)
    add_gothic_lancet_window_bm(bmk, k_mid_x, ky0 - 0.30, Z_K + 0.05, 2.25, 4.95, "Y", 4, 0)
    # Trụ giữa & bản lề đồng chạm gân trên cánh cửa đại sảnh cổng vòm Gothic
    add_disjoint_box(bmk, (k_mid_x, ky0 - 0.36, Z_K + 1.85), (0.14, 0.12, 3.60), 5)
    for zz_hg in (Z_K + 1.15, Z_K + 2.45):
        add_disjoint_box(bmk, (k_mid_x, ky0 - 0.36, zz_hg), (1.75, 0.10, 0.12), 4)

    # Mái dốc đôi giáp thép–đồng cao `35,10 m` + Đầu hồi nhọn mặt tiền Gothic cao `34,40 m` (mặt thép xanh `1` + gờ diềm đồng `4` nổi rõ cổng vòm!)
    M_kr = Matrix(((0.0, 0.0, 1.0, 0.0), (1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    add_disjoint_prism_extrusion(bmk, M_kr, [(ky0 - 0.24, zt_keep), (ky1 + 0.24, zt_keep), (0.5 * (ky0 + ky1), z_ridge_k)], kx0 - 0.20, kx1 + 0.20, 3, 1)
    M_gable = Matrix(((1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    add_disjoint_prism_extrusion(bmk, M_gable, [(k_mid_x - 2.38, Z_K), (k_mid_x + 2.38, Z_K), (k_mid_x, 34.40)], ky0 - 0.22, ky0 + 0.52, 3, 1)
    for s_gb in (-1, 1):
        add_disjoint_beam(bmk, (k_mid_x + s_gb * 2.42, ky0 - 0.26, Z_K + 0.15), (k_mid_x, ky0 - 0.26, 34.48), 0.22, 0.26, 4)

    # 6 Đại Trụ Bay Đồng Vàng Chạm Gân 2 Tầng (`Soaring 2-Tier Ribbed Brass Flying Buttresses`, vươn cao tới `z = 29,6 m`!)
    for side_fb in (-1, 1):
        x_wall = k_mid_x + side_fb * 4.80
        x_pier = k_mid_x + side_fb * 7.05
        for wy_fb in (16.10, 18.85):
            add_disjoint_box(bmk, (x_pier, wy_fb, Z_K + 3.80), (0.82, 0.82, 7.60), 3)
            add_closed_lathe(bmk, Matrix.Translation((x_pier, wy_fb, Z_K + 7.60)), [(0.0, 0.0), (0.48, 0.0), (0.0, 1.85)], 6, 4, smooth=False)
            add_disjoint_beam(bmk, (x_pier, wy_fb, Z_K + 4.40), (x_wall, wy_fb, Z_K + 6.90), 0.32, 0.40, 5)
            add_disjoint_beam(bmk, (x_pier, wy_fb, Z_K + 6.80), (x_wall, wy_fb, Z_K + 9.60), 0.32, 0.40, 5)
        add_disjoint_beam(bmk, (k_mid_x + side_fb * 3.65, ky0 - 1.05, Z_K + 0.65), (k_mid_x + side_fb * 2.15, ky0 - 0.10, Z_K + 6.40), 0.34, 0.42, 5)

    finalize_bmesh_object(scene, mats, bmk, mat_metals, "CW_keep_hall", mon, uv_scale=0.36)

    for kb, (bx_b, by_b, bz_b) in enumerate(BANNERS_CW):
        bmbn = bmesh.new()
        add_closed_lathe(bmbn, Matrix.Translation((bx_b, by_b, bz_b - 0.90)), [(0.0, 0.0), (0.12, 0.0), (0.08, 8.20), (0.0, 8.65)], 8, 2)
        add_disjoint_box(bmbn, (bx_b, by_b, bz_b + 7.05), (1.46, 0.09, 0.09), 5)
        add_disjoint_box(bmbn, (bx_b, by_b, bz_b + 5.10), (1.26, 0.06, 3.70), 3)
        finalize_bmesh_object(scene, mats, bmbn, mat_metals, f"CW_banner_{kb}", mon, uv_scale=0.5)

    # --- 4. Quần `8` Tháp Tròn Gothic Cao Vút (`Donjon 53,0 m`) + `9` Vành Bánh Răng Hành Tinh & `8` Mũi Khoan Thon Cao ---
    bm_race = bmesh.new()
    gothic_augers: list[tuple[bpy.types.Object, int]] = []
    gear_by_id = {g["id"]: g for g in spec["gears"]}

    for idx, tx, ty, r_t, z0, z1, z2, _r_turns, a_turns, has_cutaway in ROUND_TOWERS_CW:
        bmtw = bmesh.new()
        if has_cutaway:
            z_cut0 = z1 - 5.60
            z_cut1 = z1 - 1.65
            add_closed_lathe(bmtw, Matrix.Translation((tx, ty, 0.0)), [(0.0, z0), (r_t, z0), (r_t, z_cut0), (0.0, z_cut0)], 24, 1)
            add_closed_lathe(bmtw, Matrix.Translation((tx, ty, 0.0)), [(0.0, z_cut1), (r_t, z_cut1), (r_t * 1.10, z1 - 0.48), (r_t * 1.10, z1 - 0.05), (0.0, z1 - 0.05)], 24, 1)
            ang_start = math.radians(-22.0)
            ang_end = math.radians(222.0)
            n_arc = 16
            r_in_w = r_t - 0.44
            c_poly = [
                (tx + r_t * math.cos(ang_start + (ang_end - ang_start) * ka / n_arc),
                 ty + r_t * math.sin(ang_start + (ang_end - ang_start) * ka / n_arc))
                for ka in range(n_arc + 1)
            ] + [
                (tx + r_in_w * math.cos(ang_end - (ang_end - ang_start) * ka / n_arc),
                 ty + r_in_w * math.sin(ang_end - (ang_end - ang_start) * ka / n_arc))
                for ka in range(n_arc + 1)
            ]
            add_disjoint_prism_extrusion(bmtw, Matrix.Identity(4), c_poly, z_cut0 - 0.02, z_cut1 + 0.02, 1, 3)
            for ang_p in (ang_start, ang_end):
                px_c = tx + (r_t - 0.20) * math.cos(ang_p)
                py_c = ty + (r_t - 0.20) * math.sin(ang_p)
                add_disjoint_box(bmtw, (px_c, py_c, 0.5 * (z_cut0 + z_cut1)), (0.34, 0.34, z_cut1 - z_cut0), 4, rot_xyz=(0.0, 0.0, ang_p))
        else:
            add_closed_lathe(
                bmtw, Matrix.Translation((tx, ty, 0.0)),
                [(0.0, z0), (r_t, z0), (r_t, z1 - 0.95), (r_t * 1.10, z1 - 0.45), (r_t * 1.10, z1 - 0.05), (0.0, z1 - 0.05)],
                24, 1,
            )

        # Gờ đai đồng ngang thân tháp cao + hàng con-sơn machicolation + khe cửa sổ đứng Gothic
        for zb_ring in (z0 + (z1 - z0) * 0.42, z0 + (z1 - z0) * 0.68):
            if not (has_cutaway and (z1 - 5.8 <= zb_ring <= z1 - 1.5)):
                add_annular_collar_bm(bmtw, tx, ty, zb_ring - 0.14, zb_ring + 0.14, r_t * 0.96, r_t * 1.045, 24, 3)

        n_cb = max(8, int(2.0 * math.pi * r_t / 0.82))
        for kc in range(n_cb):
            ac = 2.0 * math.pi * kc / n_cb
            add_disjoint_box(
                bmtw, (tx + (r_t + 0.08) * math.cos(ac), ty + (r_t + 0.08) * math.sin(ac), z1 - 0.76),
                (0.26, 0.22, 0.42), 3, rot_xyz=(0.0, 0.0, ac),
            )

        # Cửa sổ khe đứng hướng camera + 14 gân vòm Gothic uy nghi trên Đại Tháp Donjon (`idx == 0`)
        face_ang = -math.pi * 0.5 - math.radians(38.0)
        for zz_w in np.arange(max(Z_K + 3.0, z0 + 3.5), z1 - 2.6, 4.2):
            if has_cutaway and (z1 - 6.0 <= zz_w <= z1 - 1.4):
                continue
            if idx == 0 and (35.5 <= zz_w <= 38.2):
                continue
            for da_w in (-0.45, 0.30):
                aw = face_ang + da_w
                add_disjoint_box(bmtw, (tx + r_t * math.cos(aw), ty + r_t * math.sin(aw), float(zz_w)), (0.18, 0.36, 1.35), 0, rot_xyz=(0.0, 0.0, aw))

        if idx == 0:
            for kr_d in range(14):
                ad = 2.0 * math.pi * kr_d / 14.0
                add_disjoint_box(
                    bmtw, (tx + (r_t + 0.06) * math.cos(ad), ty + (r_t + 0.06) * math.sin(ad), 39.85),
                    (0.16, 0.22, 4.10), 3, rot_xyz=(0.0, 0.0, ad),
                )
        finalize_bmesh_object(scene, mats, bmtw, mat_metals, f"CW_round_tower_{idx}", mon, uv_scale=0.38)

        rg = gear_by_id[f"g_tower_ring_{idx}"]
        zr = float(rg["center_m"][2])
        thk_m = float(rg["thickness_mm"]) * MM
        r_race_out = float(rg["inner_bore_m"]) + 0.22
        add_annular_collar_bm(bm_race, tx, ty, zr - 0.5 * thk_m - 0.24, zr - 0.5 * thk_m - 0.04, r_t + 0.02, r_race_out, 28, 0)
        if idx == 0:
            rg_w = gear_by_id["g_donjon_waist_ring"]
            zrw = float(rg_w["center_m"][2])
            thk_w = float(rg_w["thickness_mm"]) * MM
            add_annular_collar_bm(bm_race, tx, ty, zrw - 0.5 * thk_w - 0.24, zrw - 0.5 * thk_w - 0.04, r_t + 0.03, r_t + 0.34, 28, 0)

        total_h_auger = max(4.2, z2 - (z1 + 0.04))
        aug_ob = build_conical_gothic_auger(
            scene, mats, f"CW_gothic_auger_{idx}", root,
            location=(tx, ty, z1 + 0.04),
            r_base=r_t * 1.15,
            total_h=total_h_auger,
            n_flutes=4,
            n_turns=2.35 if idx == 0 else 2.10,
        )
        gothic_augers.append((aug_ob, a_turns))

    finalize_bmesh_object(scene, mats, bm_race, mat_metals, "CW_planetary_raceways", mon, uv_scale=0.45)
    return gothic_augers, pendulum_ob
