r"""
Mô-đun Thượng tầng & Thiết bị Xưởng Rèn Thép Wootz Cơ Khí cho E4-A `singularity-ganges-kalyan` (Chế độ C — Bản tinh chỉnh `r2` khớp khít `1:1` OVL):
1. Ngôi Nhà Xưởng Chữ L nối liền 1 khối (`CW_l_workshop_plinth` `2-manifold`) + Sạp nghỉ ổ rơm góc Tây-Bắc (`CW_straw_sleeping_bunk`),
   cột ống thép gắn vòng đai răng đồng, vách cửa chớp kim loại đồng–thép (`CW_louver_walls`),
   và Mái Giáp Đồng–Thép Dập Gân Nổi Xếp Tầng (`CW_armored_gable_roof` `2-manifold`, giao tuyến chữ L `45°` phẳng nét, `0` caro bàn cờ,
   kèm lá diềm giáp mái xếp lớp + `CW_roof_standing_ribs` + `2` tuabin ống thông khói xoắn đôi `2-manifold`).
2. Bộ Nông Cụ & Dao Rựa Thép Wootz 292 TCN (`0` vũ khí spoil: cuốc bàn, mai đào đất, liềm cắt lúa, cày lưỡi thép Wootz, dao rựa phát nương,
   `1` đe phụ dẹp cổ đại & các chum vò đồng – đất nung).
3. Bệ Rễ Đồng 6 Bắp Bản Rộng Khoét Hở Mặt Trước (`CW_anvil_bronze_pedestal` `2-manifold`, cao bề thế `1,48 m` khớp `OVL`, `0` hộp sắt kín!)
   + Đe Rèn Tay 292 TCN Dáng Dẹp (`CW_anvil_292bce` `2-manifold`) + Vít me thép tôi xanh + Đúng `1` búa rèn tay thủ công (`CW_master_hand_hammer`)
   + Cơ cấu Trục Cam Búa Máy (`CW_hammer_cam_spinner`, `CW_trip_hammer_arm`, `CW_anvil_rocker_link`) & Bánh Đà Cơ Khí.
4. Lò Nung Thép Wootz Vòm Chuông Đồng Đỏ Tán Đinh (`CW_wootz_furnace_dome` `2-manifold`) đặt chuẩn toạ độ `OVL` `(5,55; -0,35)`,
   quay cửa sang trái (`-138°`, `dot = 0,985` hướng thẳng về Đe Rèn 292 TCN & rực lửa đỏ cam ở góc Hero!)
   + Chồng 6 Đĩa Nồi Nấu `Ukku` xoay (`CW_crucible_stack_spinner`) + Dàn 5 Bánh Răng Dẫn Động Đôi Ống Bễ Thổi Lò ở sườn Đông-Bắc lò.
5. Cây Me Cổ Thụ Giáp Đồng Đúc Cổ Tán Đinh (`1,20×` bề thế lộ rõ chạc cành đồng trên bờ nóc như `c2`) & Tán Lá Kép Tròn Đầy `360°`
   (`CW_tamarind_tree`, `0` cành ống phụ rời lơ lửng, `tree_detached_islands == 0`).
"""

from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import _aaa_monument_kit as kit
import singularity_kyoto_sanctuary_real_parts as rkp

Z_COURT = 1.70
Z_SHED = 2.04
Z_EAVE = 6.08
Z_RIDGE = 8.12

SHED_L_X0, SHED_L_X1 = -9.35, -3.35
SHED_L_Y0, SHED_L_Y1 = -7.85, 8.55

SHED_R_X0, SHED_R_X1 = -3.35, 8.12
SHED_R_Y0, SHED_R_Y1 = 4.35, 8.55

TREE_POS = (-1.45, 1.10, Z_COURT)
TREE_SCALE = 1.20
HERO_AZ_DEG = -51.42
HERO_FACING_RZ = math.radians(90.0 + HERO_AZ_DEG)

# Khớp tuyệt đối 1:1 bóng chồng mờ `OVL_mech_r2`: Đe ở (0.35, -3.55), Lò ở (6.10, -0.95)
ANVIL_POS = (0.35, -3.55, Z_COURT)
FURNACE_POS = (6.10, -0.95, Z_COURT)
FURNACE_MOUTH_DEG = -125.0  # Quay sang trái hướng về phía mặt trước Đe (dot >= 0.91) ĐỒNG THỜI rực lửa đỏ cam rõ rệt từ góc Hero!

Z_LANDING_REF = 0.24
REAL_TREE_GLB = Path(r"E:\Akunarch\projects\singularity-ganges-kalyan\parts\e4a_real_tamarind_tree.glb")


def build_double_helix_auger_mesh(
    ctx: rkp.Ctx,
    name: str,
    loc: tuple[float, float, float],
    height: float,
    r_core: float,
    r_flute: float,
    turns: float,
    parent: bpy.types.Object,
    flute_mat: str = "brass_gold",
    core_mat: str = "gunmetal",
) -> bpy.types.Object:
    G = rkp.Geo()
    nz = 28
    ns = 24
    rings = []
    for iz in range(nz + 1):
        u = iz / float(nz)
        z = (u - 0.5) * height
        taper = math.sin(math.pi * min(1.0, max(0.06, u * 0.92 + 0.04))) ** 0.45
        twist = 2.0 * math.pi * turns * u
        ring = []
        for k in range(ns):
            th = 2.0 * math.pi * k / float(ns)
            lobe = max(0.0, math.cos(2.0 * (th - twist))) ** 1.65
            rr = r_core + (r_flute - r_core) * lobe * taper
            ring.append(G.bm.verts.new((rr * math.cos(th), rr * math.sin(th), z)))
        rings.append(ring)
    for iz in range(nz):
        ra, rb = rings[iz], rings[iz + 1]
        for k in range(ns):
            kn = (k + 1) % ns
            G.face([ra[k], ra[kn], rb[kn], rb[k]], flute_mat if (k % 6 in (0, 1, 5)) else core_mat)
    G.face(list(reversed(rings[0])), core_mat)
    G.face(rings[-1], flute_mat)
    G.lathe(
        Matrix.Translation((0.0, 0.0, height * 0.5 + 0.005)),
        [(0.008, 0.0), (r_flute * 0.76, 0.0), (r_flute * 0.42, 0.14), (0.006, 0.24)],
        18,
        flute_mat,
        cap=True,
    )
    ob = G.build(ctx, name, parent, uv=0.65, smooth=True, location=loc)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
    return ob


# ---------------- 1. Ngôi Nhà Xưởng Chữ L Nối Liền 1 Khối & Mái Giáp Đồng–Thép Gân Nổi Xếp Tầng ----------------

def build_l_workshop_and_ribbed_armor_roof(
    ctx: rkp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> list[tuple[bpy.types.Object, int]]:
    ws_grp = rkp.group(ctx, "CW_l_workshop_grp", mon)

    # 1.1. Bệ thềm chữ L nguyên khối `2-manifold` (`CW_l_workshop_plinth`, tông đồng hun cổ – gunmetal đầm chắc như Concept!)
    l_poly = [
        (SHED_L_X0, SHED_L_Y0),
        (SHED_L_X1, SHED_L_Y0),
        (SHED_L_X1, SHED_R_Y0),
        (SHED_R_X1, SHED_R_Y0),
        (SHED_R_X1, SHED_R_Y1),
        (SHED_L_X0, SHED_R_Y1),
    ]
    Gp = rkp.Geo()
    Gp.prism(l_poly, Z_COURT - 0.04, Z_SHED, "aged_bronze", top_mat="steel_deck", side_mat="aged_bronze")
    edge_pairs = [
        ((SHED_L_X0, SHED_L_Y0), (SHED_L_X1, SHED_L_Y0)),
        ((SHED_L_X1, SHED_L_Y0), (SHED_L_X1, SHED_R_Y0)),
        ((SHED_L_X1, SHED_R_Y0), (SHED_R_X1, SHED_R_Y0)),
        ((SHED_R_X1, SHED_R_Y0), (SHED_R_X1, SHED_R_Y1)),
    ]
    for (ax, ay), (bx, by) in edge_pairs:
        L = math.hypot(bx - ax, by - ay)
        n_rv = max(3, int(L / 0.42))
        nx, ny = (by - ay) / L, -(bx - ax) / L
        for k in range(n_rv):
            u = (k + 0.5) / n_rv
            rx = ax + (bx - ax) * u + nx * 0.022
            ry = ay + (by - ay) * u + ny * 0.022
            Gp.box((rx, ry, 0.5 * (Z_COURT + Z_SHED)), (0.042, 0.042, 0.042), "brass_gold", c=0.008)
    Gp.build(ctx, "CW_l_workshop_plinth", ws_grp, uv=0.35, smooth=False)

    # 1.2. Cột ống thép sẫm `gunmetal` + vòng đai răng đồng cổ + xà dầm & thanh chống xiên
    Gc = rkp.Geo()
    z_col_top = Z_EAVE - 0.16
    left_cols_y = (-7.45, -3.75, -0.05, 3.65)
    right_cols_x = (0.35, 4.00, 7.65)

    col_positions = (
        [(-8.95, y) for y in left_cols_y]
        + [(-3.65, y) for y in left_cols_y]
        + [(-8.95, 8.15), (-3.65, 8.15)]
        + [(x, 4.65) for x in right_cols_x]
        + [(x, 8.15) for x in right_cols_x]
    )
    for cx, cy in col_positions:
        Gc.box((cx, cy, Z_SHED + 0.12), (0.46, 0.46, 0.22), "aged_bronze", c=0.02)
        # Chân cột ống thép dày hơn ở đoạn dưới giống Concept c1 & c3
        Gc.lathe(
            Matrix.Translation((cx, cy, 0.0)),
            [
                (0.01, Z_SHED + 0.23),
                (0.185, Z_SHED + 0.23),
                (0.185, Z_SHED + 1.05),
                (0.155, Z_SHED + 1.12),
                (0.150, z_col_top - 0.20),
                (0.01, z_col_top - 0.20),
            ],
            20,
            "gunmetal",
            cap=True,
        )
        for zc, rc in ((Z_SHED + 1.08, 0.195), (Z_SHED + 2.32, 0.185), (z_col_top - 0.34, 0.205)):
            Gc.lathe(
                Matrix.Translation((cx, cy, zc)),
                [(0.02, -0.07), (rc, -0.07), (rc * 1.06, -0.025), (rc * 1.06, 0.025), (rc, 0.07), (0.02, 0.07)],
                18,
                "brass_warm",
                cap=True,
            )
            for kt in range(12):
                ang = 2.0 * math.pi * kt / 12.0
                Gc.box(
                    (cx + (rc * 1.08) * math.cos(ang), cy + (rc * 1.08) * math.sin(ang), zc),
                    (0.042, 0.036, 0.10),
                    "brass_gold",
                    rz=ang,
                    c=0.006,
                )
        Gc.box((cx, cy, z_col_top - 0.09), (0.44, 0.44, 0.16), "gunmetal", c=0.018)

    Gc.beam((-8.95, -7.65, z_col_top + 0.08), (-8.95, 8.25, z_col_top + 0.08), 0.26, 0.24, "gunmetal")
    Gc.beam((-3.65, -7.65, z_col_top + 0.08), (-3.65, 8.25, z_col_top + 0.08), 0.26, 0.24, "gunmetal")
    Gc.beam((-8.95, 8.15, z_col_top + 0.08), (7.85, 8.15, z_col_top + 0.08), 0.26, 0.24, "gunmetal")
    Gc.beam((-3.65, 4.65, z_col_top + 0.08), (7.85, 4.65, z_col_top + 0.08), 0.26, 0.24, "gunmetal")

    for y_tr in (-7.45, -3.75, -0.05, 3.65, 8.15):
        Gc.beam((-9.05, y_tr, z_col_top + 0.10), (-3.55, y_tr, z_col_top + 0.10), 0.22, 0.22, "gunmetal")
        Gc.beam((-6.30, y_tr, z_col_top + 0.22), (-6.30, y_tr, Z_RIDGE - 0.28), 0.20, 0.20, "aged_bronze")
        Gc.beam((-3.65, y_tr, z_col_top - 0.95), (-4.45, y_tr, z_col_top + 0.02), 0.12, 0.14, "aged_bronze")
        Gc.beam((-8.95, y_tr, z_col_top - 0.95), (-8.15, y_tr, z_col_top + 0.02), 0.12, 0.14, "aged_bronze")
    for x_tr in (0.35, 4.00, 7.65):
        Gc.beam((x_tr, 4.55, z_col_top + 0.10), (x_tr, 8.25, z_col_top + 0.10), 0.22, 0.22, "gunmetal")
        Gc.beam((x_tr, 6.40, z_col_top + 0.22), (x_tr, 6.40, Z_RIDGE - 0.28), 0.20, 0.20, "aged_bronze")
        Gc.beam((x_tr, 4.65, z_col_top - 0.95), (x_tr, 5.42, z_col_top + 0.02), 0.12, 0.14, "aged_bronze")
        Gc.beam((x_tr, 8.15, z_col_top - 0.95), (x_tr, 7.38, z_col_top + 0.02), 0.12, 0.14, "aged_bronze")

    Gc.lathe(
        Matrix.Translation((-5.15, -0.50, 5.52)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -6.60), (0.065, -6.60), (0.065, 6.60), (0.01, 6.60)],
        14,
        "steel_bright",
        cap=True,
    )
    Gc.lathe(
        Matrix.Translation((3.60, 5.15, 5.52)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
        [(0.01, -3.80), (0.065, -3.80), (0.065, 4.10), (0.01, 4.10)],
        14,
        "steel_bright",
        cap=True,
    )
    Gc.build(ctx, "CW_workshop_columns_and_trusses", ws_grp, uv=0.45, smooth=False)

    # 1.3. Vách Hậu & Vách Hông Cửa Chớp Lá Sách Đồng–Thép (`CW_louver_walls`)
    Gw = rkp.Geo()
    wall_h = z_col_top - (Z_SHED + 0.06)
    z_w_mid = Z_SHED + 0.06 + 0.5 * wall_h
    Gw.box((-9.14, 0.46, z_w_mid), (0.14, 15.72, wall_h), "gunmetal", c=0.015)
    Gw.box((-0.64, 8.34, z_w_mid), (16.96, 0.14, wall_h), "gunmetal", c=0.015)

    n_bays_w = 8
    for bi in range(n_bays_w + 1):
        yb = -7.35 + bi * (15.60 / n_bays_w)
        Gw.box((-9.02, yb, z_w_mid), (0.12, 0.14, wall_h), "aged_bronze", c=0.01)
        Gw.box((-9.26, yb, z_w_mid), (0.08, 0.14, wall_h), "aged_bronze", c=0.01)
    for bi in range(n_bays_w):
        yc = -7.35 + (bi + 0.5) * (15.60 / n_bays_w)
        bw = (15.60 / n_bays_w) - 0.22
        for li in range(12):
            zl = Z_SHED + 0.32 + li * 0.30
            mat_l = "brass_warm" if li in (0, 6, 11) else "aged_bronze"
            Gw.box((-9.03, yc, zl), (0.07, bw, 0.085), mat_l, c=0.008)

    n_bays_n = 9
    for bi in range(n_bays_n + 1):
        xb = -9.00 + bi * (16.75 / n_bays_n)
        Gw.box((xb, 8.22, z_w_mid), (0.14, 0.12, wall_h), "aged_bronze", c=0.01)
        Gw.box((xb, 8.46, z_w_mid), (0.14, 0.08, wall_h), "aged_bronze", c=0.01)
    for bi in range(n_bays_n):
        xc = -9.00 + (bi + 0.5) * (16.75 / n_bays_n)
        bw = (16.75 / n_bays_n) - 0.22
        for li in range(12):
            zl = Z_SHED + 0.32 + li * 0.30
            mat_l = "brass_warm" if li in (0, 6, 11) else "aged_bronze"
            Gw.box((xc, 8.23, zl), (bw, 0.07, 0.085), mat_l, c=0.008)

    for step_k in range(5):
        fr = (step_k + 0.5) / 5.0
        zz = Z_EAVE + fr * (Z_RIDGE - Z_EAVE - 0.15)
        w_span = max(0.6, (1.0 - fr) * 5.4)
        Gw.box((-6.30, 8.34, zz), (w_span, 0.16, 0.34), "aged_bronze", c=0.015)
        w_span_r = max(0.5, (1.0 - fr) * 3.8)
        Gw.box((7.82, 6.40, zz), (0.16, w_span_r, 0.34), "aged_bronze", c=0.015)
    Gw.build(ctx, "CW_louver_walls", ws_grp, uv=0.42, smooth=False)

    # 1.4. Mái Giáp Đồng–Thép Dập Gân Nổi Xếp Tầng (`CW_armored_gable_roof`, `2-manifold` 100%, `0` caro bàn cờ, giao tuyến chữ L `45°` phẳng nét!)
    x_rL, hw_L = -6.35, 3.50
    y_rR, hw_R = 6.45, 2.55
    thick_roof = 0.22

    def roof_dist_norm(x: float, y: float) -> float:
        # Giao tuyến miter 45° mượt tuyệt đối giữa hai cánh mái chữ L (loại bỏ hoàn toàn bậc gấp khúc trên OVERHEAD!)
        uL = abs(x - x_rL) / hw_L if y <= y_rR else math.hypot((x - x_rL) / hw_L, max(0.0, y - y_rR) / hw_R)
        if x <= x_rL and y >= y_rR:
            # Góc ngoài Tây-Bắc: giao tuyến chéo hip từ (x_rL, y_rR) ra (-9.85, 9.00)
            u_hip = max(abs(x - x_rL) / hw_L, abs(y - y_rR) / hw_R)
            return min(1.22, u_hip)
        uL_arm = abs(x - x_rL) / hw_L if y <= (y_rR + 0.05) else 9.0
        uR_arm = abs(y - y_rR) / hw_R if x >= (x_rL - 0.05) else 9.0
        return min(1.22, min(uL_arm, uR_arm))

    def roof_z_top(x: float, y: float) -> float:
        return Z_RIDGE - (Z_RIDGE - Z_EAVE) * roof_dist_norm(x, y)

    xs_grid = np.linspace(-9.85, 8.55, 69)
    ys_grid = np.linspace(-8.25, 9.00, 65)
    nx_g = len(xs_grid) - 1
    ny_g = len(ys_grid) - 1

    def cell_in_l_roof(cx: float, cy: float) -> bool:
        in_left = (-9.86 <= cx <= -2.84) and (-8.26 <= cy <= 9.01)
        in_right = (-6.36 <= cx <= 8.56) and (3.89 <= cy <= 9.01)
        near_trunk = math.hypot(cx - TREE_POS[0], cy - TREE_POS[1]) < 2.15
        return (in_left or in_right) and (not near_trunk)

    active = [[cell_in_l_roof(0.5 * (xs_grid[i] + xs_grid[i + 1]), 0.5 * (ys_grid[j] + ys_grid[j + 1])) for j in range(ny_g)] for i in range(nx_g)]
    for _pass in range(4):
        changed = False
        for i in range(nx_g - 1):
            for j in range(ny_g - 1):
                a00, a10, a01, a11 = active[i][j], active[i + 1][j], active[i][j + 1], active[i + 1][j + 1]
                if (a00 and a11 and not a10 and not a01) or (a10 and a01 and not a00 and not a11):
                    active[i][j] = active[i + 1][j] = active[i][j + 1] = active[i + 1][j + 1] = True
                    changed = True
        if not changed:
            break

    Gr = rkp.Geo()
    v_top, v_bot = {}, {}
    for i in range(nx_g + 1):
        for j in range(ny_g + 1):
            used = any(
                0 <= i + di < nx_g and 0 <= j + dj < ny_g and active[i + di][j + dj]
                for di in (-1, 0) for dj in (-1, 0)
            )
            if not used:
                continue
            xx, yy = float(xs_grid[i]), float(ys_grid[j])
            u_d = roof_dist_norm(xx, yy)
            zz = Z_RIDGE - (Z_RIDGE - Z_EAVE) * u_d
            # 4 Tầng lá giáp chồng bậc ngang sắc nét (giống mái tranh hóa tấm giáp đồng xếp lớp trong Concept c1 & c3!)
            course = u_d * 4.0
            step_lip = 0.055 * (1.0 - (course - math.floor(min(3.99, course))))
            v_top[(i, j)] = Gr.bm.verts.new((xx, yy, zz + step_lip))
            v_bot[(i, j)] = Gr.bm.verts.new((xx, yy, zz - thick_roof))

    for i in range(nx_g):
        for j in range(ny_g):
            if not active[i][j]:
                continue
            t00, t10, t11, t01 = v_top[(i, j)], v_top[(i + 1, j)], v_top[(i + 1, j + 1)], v_top[(i, j + 1)]
            b00, b10, b11, b01 = v_bot[(i, j)], v_bot[(i + 1, j)], v_bot[(i + 1, j + 1)], v_bot[(i, j + 1)]
            cx_c = 0.5 * (xs_grid[i] + xs_grid[i + 1])
            cy_c = 0.5 * (ys_grid[j] + ys_grid[j + 1])
            u_c = roof_dist_norm(cx_c, cy_c)
            # Dải tấm giáp đồng–thép hun cổ xếp bậc liền mạch hài hòa (không kẻ sọc đen gắt)
            course_idx = int(math.floor(min(3.99, u_c * 4.0)))
            mat_top = "copper_armor" if course_idx % 2 == 0 else "aged_bronze"
            Gr.face([t00, t10, t11, t01], mat_top)
            Gr.face([b00, b01, b11, b10], "aged_bronze")

            if j == 0 or not active[i][j - 1]:
                Gr.face([t00, b00, b10, t10], "aged_bronze")
            if j == ny_g - 1 or not active[i][j + 1]:
                Gr.face([t11, b11, b01, t01], "aged_bronze")
            if i == 0 or not active[i - 1][j]:
                Gr.face([t01, b01, b00, t00], "aged_bronze")
            if i == nx_g - 1 or not active[i + 1][j]:
                Gr.face([t10, b10, b11, t11], "aged_bronze")

    Gr.build(ctx, "CW_armored_gable_roof", ws_grp, uv=0.38, smooth=False)

    # 1.5. Dàn Gân Nổi Đứng Bản Rộng Tán Đinh, Bờ Nóc Giáp Đồng & Lá Diềm Giáp Xòe Hiên (`CW_roof_standing_ribs`)
    Grib = rkp.Geo()
    # Bờ nóc giáp đồng tán đinh chia đốt kiểu sống lưng cơ khí đúng c1 & c3
    for seg_i in range(10):
        ya = -8.25 + seg_i * 1.47
        yb = ya + 1.41
        Grib.beam((x_rL, ya, Z_RIDGE + 0.10), (x_rL, yb, Z_RIDGE + 0.10), 0.44, 0.22, "copper_armor" if seg_i % 2 == 0 else "aged_bronze")
        Grib.box((x_rL, yb + 0.03, Z_RIDGE + 0.12), (0.48, 0.08, 0.25), "brass_warm", c=0.015)
    for seg_i in range(10):
        xa = x_rL + seg_i * 1.49
        xb = xa + 1.43
        Grib.beam((xa, y_rR, Z_RIDGE + 0.10), (xb, y_rR, Z_RIDGE + 0.10), 0.44, 0.22, "copper_armor" if seg_i % 2 == 0 else "aged_bronze")
        Grib.box((xb + 0.03, y_rR, Z_RIDGE + 0.12), (0.08, 0.48, 0.25), "brass_warm", c=0.015)
    # Sống giao tuyến góc Tây-Bắc nằm gọn trong đường biên mái
    Grib.beam((x_rL, y_rR, Z_RIDGE + 0.10), (-9.65, 8.85, Z_EAVE + 0.08), 0.28, 0.16, "brass_warm")

    # Dàn gân nổi đứng đồng nhất sắc đồng–thép (`brass_warm`) chạy dọc sườn mái
    for yr in np.linspace(-7.85, 8.45, 15):
        y_f = float(yr)
        Grib.beam((x_rL - 0.20, y_f, roof_z_top(x_rL - 0.20, y_f) + 0.08), (-9.78, y_f, roof_z_top(-9.78, y_f) + 0.08), 0.13, 0.10, "brass_warm")
        if y_f < 3.75 and math.hypot(-2.95 - TREE_POS[0], y_f - TREE_POS[1]) > 2.25:
            Grib.beam((x_rL + 0.20, y_f, roof_z_top(x_rL + 0.20, y_f) + 0.08), (-2.88, y_f, roof_z_top(-2.88, y_f) + 0.08), 0.13, 0.10, "brass_warm")

    for xr in np.linspace(-5.45, 8.25, 13):
        x_f = float(xr)
        Grib.beam((x_f, y_rR + 0.20, roof_z_top(x_f, y_rR + 0.20) + 0.08), (x_f, 8.92, roof_z_top(x_f, 8.92) + 0.08), 0.13, 0.10, "brass_warm")
        if x_f > 0.25:
            Grib.beam((x_f, y_rR - 0.20, roof_z_top(x_f, y_rR - 0.20) + 0.08), (x_f, 3.92, roof_z_top(x_f, 3.92) + 0.08), 0.13, 0.10, "brass_warm")

    # Lá diềm giáp đồng dập nổi xòe dọc riềm hiên mái (tạo đường viền hiên mái mềm mại giàu chi tiết kim khí đúng Concept c1 & c3!)
    for ky, yf_e in enumerate(np.linspace(-8.10, 1.15, 26)):
        if math.hypot(-2.78 - TREE_POS[0], float(yf_e) - TREE_POS[1]) < 2.20:
            continue
        ang_j = 0.07 * ((ky % 3) - 1)
        Grib.beam(
            (-2.96, float(yf_e), Z_EAVE + 0.04),
            (-2.54, float(yf_e) + 0.05 * ((ky % 2) * 2 - 1), Z_EAVE - 0.26),
            0.28,
            0.055,
            "copper_armor" if ky % 2 == 0 else "aged_bronze",
        )
    for ky, yf_w in enumerate(np.linspace(-8.10, 8.75, 34)):
        Grib.beam(
            (-9.76, float(yf_w), Z_EAVE + 0.04),
            (-10.12, float(yf_w), Z_EAVE - 0.24),
            0.34,
            0.055,
            "copper_armor" if ky % 2 == 0 else "aged_bronze",
        )
    for kx, xf_s in enumerate(np.linspace(0.55, 8.40, 22)):
        Grib.beam(
            (float(xf_s), 4.02, Z_EAVE + 0.04),
            (float(xf_s) + 0.04 * ((kx % 2) * 2 - 1), 3.60, Z_EAVE - 0.26),
            0.28,
            0.055,
            "copper_armor" if kx % 2 == 0 else "aged_bronze",
        )

    Grib.box((-6.30, -7.96, 6.82), (1.42, 0.18, 0.42), "gunmetal", c=0.02)
    Grib.box((8.22, 6.10, 6.82), (0.18, 1.42, 0.42), "gunmetal", c=0.02)

    auger_specs = [
        ("CW_roof_exhaust_auger_0", (3.25, 6.45, Z_RIDGE + 0.56), 3),
        ("CW_roof_exhaust_auger_1", (6.15, 6.45, Z_RIDGE + 0.56), -3),
    ]
    for _anm, (ax, ay, _az), _t in auger_specs:
        Grib.lathe(
            Matrix.Translation((ax, ay, Z_RIDGE + 0.04)),
            [(0.02, -0.10), (0.34, -0.10), (0.30, 0.18), (0.35, 0.22), (0.02, 0.22)],
            20,
            "gunmetal",
            cap=True,
        )
    Grib.build(ctx, "CW_roof_standing_ribs", ws_grp, uv=0.45, smooth=False)

    spinners: list[tuple[bpy.types.Object, int]] = []
    for anm, aloc, aturns in auger_specs:
        a_ob = build_double_helix_auger_mesh(
            ctx, anm, aloc, height=0.66, r_core=0.085, r_flute=0.25, turns=1.5, parent=root,
            flute_mat="brass_gold", core_mat="copper_armor",
        )
        spinners.append((a_ob, aturns))

    # 1.6. Sạp Nghỉ Ổ Rơm Góc Trong Tây-Bắc (`CW_straw_sleeping_bunk`)
    Gb = rkp.Geo()
    bx0, by0 = -7.45, 6.85
    Gb.box((bx0, by0, Z_SHED + 0.14), (2.45, 1.55, 0.24), "wood_bronze", c=0.02)
    Gb.box((bx0, by0, Z_SHED + 0.27), (2.52, 1.62, 0.05), "brass_warm", c=0.012)
    for si in range(14):
        sx = bx0 - 0.96 + (si % 7) * 0.32
        sy = by0 - 0.34 + (si // 7) * 0.66
        Gb.box((sx, sy, Z_SHED + 0.35), (0.30, 0.58, 0.11), "brass_patina_tile", rz=0.08 * ((si % 3) - 1), c=0.025)
    Gb.lathe(
        Matrix.Translation((bx0 - 0.88, by0, Z_SHED + 0.44)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -0.52), (0.12, -0.52), (0.12, 0.52), (0.01, 0.52)],
        14,
        "copper_armor",
        cap=True,
    )
    Gb.build(ctx, "CW_straw_sleeping_bunk", ws_grp, uv=0.5, smooth=False)

    return spinners


# ---------------- 2. Bộ Nông Cụ & Dao Rựa Thép Wootz 292 TCN (0 Vũ Khí Spoil!) ----------------

def build_wootz_farm_tools_and_workshop_props(ctx: rkp.Ctx, mon: bpy.types.Object) -> None:
    pr_grp = rkp.group(ctx, "CW_workshop_props_grp", mon)

    rack_specs = [
        ("CW_tool_rack_0", (-8.15, -5.55, Z_SHED), 0.0, 2.25),
        ("CW_tool_rack_1", (-8.15, -2.05, Z_SHED), 0.0, 2.25),
        ("CW_tool_rack_2", (2.15, 7.35, Z_SHED), -math.pi * 0.5, 2.45),
    ]
    for rnm, (rx, ry, rz_b), r_rot, rw in rack_specs:
        Grk = rkp.Geo()
        M = Matrix.Translation((rx, ry, rz_b)) @ Matrix.Rotation(r_rot, 4, "Z")
        for sgn in (-1.0, 1.0):
            yy = sgn * rw * 0.46
            Grk.box((0.0, yy, 0.06), (0.52, 0.14, 0.10), "gunmetal", c=0.015, M=M)
            Grk.beam(M @ Vector((-0.18, yy, 0.10)), M @ Vector((-0.04, yy, 1.58)), 0.08, 0.08, "aged_bronze")
            Grk.beam(M @ Vector((+0.18, yy, 0.10)), M @ Vector((-0.04, yy, 1.58)), 0.08, 0.08, "aged_bronze")
        Grk.beam(M @ Vector((-0.05, -rw * 0.5, 0.58)), M @ Vector((-0.05, rw * 0.5, 0.58)), 0.07, 0.07, "brass_warm")
        Grk.beam(M @ Vector((-0.05, -rw * 0.5, 1.24)), M @ Vector((-0.05, rw * 0.5, 1.24)), 0.07, 0.07, "brass_warm")
        Grk.build(ctx, rnm, pr_grp, uv=0.5, smooth=False)

    for i, (hx, hy) in enumerate(((-8.12, -6.25), (-8.12, -5.55), (-8.12, -4.85))):
        Gh = rkp.Geo()
        Gh.beam((hx + 0.10, hy, Z_SHED + 0.06), (hx - 0.04, hy, Z_SHED + 1.52), 0.046, 0.046, "wood_bronze")
        Gh.box((hx + 0.08, hy, Z_SHED + 1.48), (0.24, 0.19, 0.026), "wootz_blade", c=0.004)
        Gh.box((hx - 0.03, hy, Z_SHED + 1.48), (0.08, 0.08, 0.08), "brass_gold", c=0.01)
        Gh.build(ctx, f"CW_farm_hoe_{i}", pr_grp, uv=0.6, smooth=False)

    for i, (sx, sy) in enumerate(((-8.12, -2.75), (-8.12, -2.05), (-8.12, -1.35))):
        Gs = rkp.Geo()
        Gs.beam((sx + 0.08, sy, Z_SHED + 0.08), (sx - 0.04, sy, Z_SHED + 1.56), 0.045, 0.045, "wood_bronze")
        Gs.box((sx - 0.04, sy, Z_SHED + 1.58), (0.05, 0.16, 0.05), "brass_gold", c=0.008)
        Gs.box((sx + 0.06, sy, Z_SHED + 0.26), (0.024, 0.20, 0.32), "wootz_blade", c=0.005)
        Gs.build(ctx, f"CW_farm_spade_{i}", pr_grp, uv=0.6, smooth=False)

    for i, lx in enumerate((1.35, 2.15, 2.95)):
        Gsk = rkp.Geo()
        Gsk.beam((lx, 7.28, Z_SHED + 0.58), (lx, 7.26, Z_SHED + 0.94), 0.046, 0.046, "wood_bronze")
        arc_pts = [
            (lx + 0.22 * math.sin(u * math.pi * 0.85), 7.25, Z_SHED + 0.94 + 0.28 * (1.0 - math.cos(u * math.pi * 0.85)))
            for u in np.linspace(0.0, 1.0, 8)
        ]
        Gsk.tube(arc_pts, 0.018, 8, "wootz_blade", cap=True)
        Gsk.build(ctx, f"CW_farm_sickle_{i}", pr_grp, uv=0.6, smooth=True)

    for i, bx in enumerate((4.35, 5.05, 5.75)):
        Gbh = rkp.Geo()
        Gbh.beam((bx, 7.75, Z_SHED + 0.92), (bx, 7.75, Z_SHED + 1.24), 0.048, 0.048, "wood_bronze")
        Gbh.box((bx + 0.03, 7.75, Z_SHED + 1.52), (0.09, 0.020, 0.52), "wootz_blade", c=0.004)
        Gbh.box((bx + 0.09, 7.75, Z_SHED + 1.76), (0.11, 0.020, 0.09), "wootz_blade", c=0.004)
        Gbh.build(ctx, f"CW_billhook_{i}", pr_grp, uv=0.6, smooth=False)

    Gpl = rkp.Geo()
    Gpl.beam((-7.85, 1.35, Z_SHED + 0.14), (-6.75, 2.65, Z_SHED + 0.92), 0.09, 0.09, "wood_bronze")
    Gpl.beam((-7.55, 1.72, Z_SHED + 0.12), (-7.55, 1.72, Z_SHED + 1.05), 0.08, 0.08, "wood_bronze")
    Gpl.box((-7.88, 1.28, Z_SHED + 0.12), (0.36, 0.22, 0.05), "wootz_blade", rz=0.65, c=0.008)
    Gpl.build(ctx, "CW_wootz_plow", pr_grp, uv=0.5, smooth=False)

    Gsa = rkp.Geo()
    Gsa.box((-6.35, -3.55, Z_SHED + 0.34), (0.62, 0.56, 0.68), "aged_bronze", c=0.025)
    Gsa.box((-6.35, -3.55, Z_SHED + 0.78), (0.68, 0.38, 0.20), "forged_iron", c=0.022)
    Gsa.build(ctx, "CW_secondary_flat_anvil", pr_grp, uv=0.45, smooth=False)

    Gpots = rkp.Geo()
    pot_list = [
        (-9.18, -8.35, Z_COURT, 0.24, 0.48, "copper_armor"),
        (-8.45, -7.05, Z_SHED, 0.30, 0.62, "aged_bronze"),
        (-7.88, -6.82, Z_SHED, 0.34, 0.74, "copper_armor"),
        (-4.55, 2.85, Z_SHED, 0.32, 0.86, "aged_bronze"),
        (1.65, -5.85, Z_LANDING_REF, 0.30, 0.62, "copper_armor"),
        (6.55, 4.95, Z_SHED, 0.24, 0.48, "brass_warm"),
        (7.15, 5.15, Z_SHED, 0.30, 0.66, "copper_armor"),
        (7.45, 7.25, Z_SHED, 0.28, 0.58, "aged_bronze"),
    ]
    for px, py, pz, pr, ph_p, pmat in pot_list:
        prof = [
            (0.01, 0.0),
            (pr * 0.58, 0.0),
            (pr * 0.96, ph_p * 0.30),
            (pr * 1.00, ph_p * 0.56),
            (pr * 0.64, ph_p * 0.84),
            (pr * 0.74, ph_p * 0.96),
            (0.01, ph_p),
        ]
        Gpots.lathe(Matrix.Translation((px, py, pz)), prof, 18, pmat, cap=True)
    Gpots.build(ctx, "CW_forge_vessels", pr_grp, uv=0.5, smooth=True)


# ---------------- 3. Đe Rèn 292 TCN + Bệ Rễ Đồng 6 Bắp Bản Rộng Khoét Hở + Trục Cam Búa Máy & Bánh Đà ----------------

def build_292bce_anvil_and_camshaft_hammer(
    ctx: rkp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[bpy.types.Object, bpy.types.Object, list[tuple[bpy.types.Object, int]]]:
    ax, ay, az = ANVIL_POS
    av_grp = rkp.group(ctx, "CW_anvil_cam_system_grp", mon)

    # 3.1. Bệ Rễ Đồng 6 Bắp Bản Rộng Khoét Hở Mặt Trước (`CW_anvil_bronze_pedestal` `2-manifold` kín 100%, cao bề thế `1.46 m` khớp OVL!)
    Gped = rkp.Geo()
    z_cap = az + 1.46
    Gped.lathe(
        Matrix.Translation((ax, ay, az)),
        [(0.02, 0.0), (0.98, 0.0), (0.94, 0.045), (0.02, 0.045)],
        28,
        "aged_bronze",
        cap=True,
    )
    Gped.lathe(
        Matrix.Translation((ax, ay, z_cap - 0.12)),
        [(0.02, 0.0), (0.86, 0.0), (0.90, 0.12), (0.02, 0.12)],
        28,
        "copper_armor",
        cap=True,
    )
    # Lòng hốc tròn chữ C (`r_in_w = 0.58 > g_anvil_mid ra = 0.44`, mở rộng cửa trước `[-155°, -25°]` hướng camera Hero!)
    n_arc = 20
    r_in_w, r_out_w = 0.58, 0.74
    a_start, a_end = math.radians(-25.0), math.radians(205.0)
    z_w0, z_w1 = az + 0.050, z_cap - 0.125
    in_bot, in_top, out_bot, out_top = [], [], [], []
    for k in range(n_arc + 1):
        ang = a_start + (a_end - a_start) * (k / float(n_arc))
        ca, sa = math.cos(ang), math.sin(ang)
        in_bot.append(Gped.bm.verts.new((ax + r_in_w * ca, ay + r_in_w * sa, z_w0)))
        in_top.append(Gped.bm.verts.new((ax + r_in_w * ca, ay + r_in_w * sa, z_w1)))
        out_bot.append(Gped.bm.verts.new((ax + r_out_w * ca, ay + r_out_w * sa, z_w0)))
        out_top.append(Gped.bm.verts.new((ax + r_out_w * ca, ay + r_out_w * sa, z_w1)))
    for k in range(n_arc):
        Gped.face([out_bot[k], out_bot[k + 1], out_top[k + 1], out_top[k]], "copper_armor")
        Gped.face([in_bot[k + 1], in_bot[k], in_top[k], in_top[k + 1]], "recess_dark")
        Gped.face([in_top[k], in_top[k + 1], out_top[k + 1], out_top[k]], "brass_warm")
        Gped.face([out_bot[k], out_bot[k + 1], in_bot[k + 1], in_bot[k]], "aged_bronze")
    Gped.face([in_bot[0], out_bot[0], out_top[0], in_top[0]], "brass_warm")
    Gped.face([out_bot[-1], in_bot[-1], in_top[-1], out_top[-1]], "brass_warm")

    # 6 Bắp rễ giáp đồng bản rộng vát đa diện đầm chắc (ôm sát gốc như gốc cổ thụ đồng trong `c2`, KHÔNG mỏng như chân nhện!)
    buttress_angles_deg = (-144.0, -36.0, 12.0, 62.0, 120.0, 170.0)
    for b_deg in buttress_angles_deg:
        ba = math.radians(b_deg)
        ca, sa = math.cos(ba), math.sin(ba)
        tx_p, ty_p = -sa, ca
        rings_b = []
        for s_i in range(7):
            u = s_i / 6.0
            r_in_b = 0.68 + 0.20 * u
            # Đường cong lõm u**1.72 tự nhiên như rễ bạnh cổ thụ đồng trong Concept c2!
            r_out_b = 0.84 + 0.96 * (u ** 1.72)
            hw_b = 0.21 + 0.14 * math.sin(u * math.pi * 0.78)
            zz = (z_cap - 0.10) * (1.0 - u) + (az + 0.01) * u
            sec = [
                (ax + r_in_b * ca - hw_b * 0.85 * tx_p, ay + r_in_b * sa - hw_b * 0.85 * ty_p, zz),
                (ax + r_out_b * ca - hw_b * 0.52 * tx_p, ay + r_out_b * sa - hw_b * 0.52 * ty_p, zz),
                (ax + (r_out_b + 0.06) * ca, ay + (r_out_b + 0.06) * sa, zz + 0.03 * (1.0 - u)),
                (ax + r_out_b * ca + hw_b * 0.52 * tx_p, ay + r_out_b * sa + hw_b * 0.52 * ty_p, zz),
                (ax + r_in_b * ca + hw_b * 0.85 * tx_p, ay + r_in_b * sa + hw_b * 0.85 * ty_p, zz),
            ]
            rings_b.append([Gped.bm.verts.new(p) for p in sec])
        for r_k in range(len(rings_b) - 1):
            ra_b, rb_b = rings_b[r_k], rings_b[r_k + 1]
            for m_k in range(5):
                mn_k = (m_k + 1) % 5
                Gped.face([ra_b[m_k], rb_b[m_k], rb_b[mn_k], ra_b[mn_k]], "copper_armor" if m_k in (1, 2) else "aged_bronze")
        Gped.face(rings_b[0], "brass_warm")
        Gped.face(list(reversed(rings_b[-1])), "aged_bronze")
        for r_i in range(1, 6):
            u = r_i / 6.0
            rr = 0.88 + 0.92 * (u ** 1.28)
            zz = (z_cap - 0.10) * (1.0 - u) + (az + 0.03) * u + 0.03
            Gped.box((ax + rr * ca, ay + rr * sa, zz), (0.048, 0.048, 0.048), "brass_gold", rz=ba, c=0.008)

    for sgn in (-1.0, 1.0):
        Gped.lathe(
            Matrix.Translation((ax + sgn * 0.49, ay - 0.04, az + 0.05)),
            [(0.008, 0.0), (0.036, 0.0), (0.036, 1.26), (0.008, 1.26)],
            12,
            "steel_bright",
            cap=True,
        )
    Gped.build(ctx, "CW_anvil_bronze_pedestal", av_grp, uv=0.46, smooth=False)

    # 3.2. Khối Đe Rèn Tay Thời 292 TCN Dáng Dẹp Bề Thế (`CW_anvil_292bce` `2-manifold` kín 100%, khớp cỡ Concept c2 & 0 sừng máy tiện!)
    Ganv = rkp.Geo()
    M_anv = Matrix.Translation((ax, ay, z_cap + 0.004)) @ Matrix.Rotation(math.radians(-18.0), 4, "Z")
    Ganv.chamfer_box(M_anv @ Matrix.Translation((0.04, 0.0, 0.10)), 0.56, 0.31, 0.10, 0.03, "forged_iron")
    ring_lo = [
        (-0.52, -0.26), (0.58, -0.27), (0.58, 0.27), (-0.52, 0.26), (-0.70, 0.13), (-0.70, -0.13)
    ]
    ring_hi = [
        (-0.58, -0.32), (0.66, -0.33), (0.66, 0.33), (-0.58, 0.32), (-0.88, 0.14), (-0.88, -0.14)
    ]
    vl = [Ganv.bm.verts.new(M_anv @ Vector((px, py, 0.205))) for px, py in ring_lo]
    vh = [Ganv.bm.verts.new(M_anv @ Vector((px, py, 0.465))) for px, py in ring_hi]
    for k in range(len(ring_lo)):
        kn = (k + 1) % len(ring_lo)
        Ganv.face([vl[k], vl[kn], vh[kn], vh[k]], "forged_iron")
    Ganv.face(list(reversed(vl)), "forged_iron")
    Ganv.face(vh, "steel_bright")
    Ganv.build(ctx, "CW_anvil_292bce", av_grp, uv=0.52, smooth=False)

    # 3.3. Đúng `1` Cây Búa Rèn Tay Thủ Công Chất Lượng (`CW_master_hand_hammer`)
    Ghm = rkp.Geo()
    M_hm = Matrix.Translation((ax - 0.48, ay - 0.54, z_cap + 0.055)) @ Matrix.Rotation(math.radians(24.0), 4, "Z")
    Ghm.beam(M_hm @ Vector((-0.28, 0.0, 0.0)), M_hm @ Vector((0.30, 0.0, 0.0)), 0.044, 0.036, "wood_bronze")
    Ghm.box((0.22, 0.0, 0.0), (0.10, 0.21, 0.09), "forged_iron", c=0.015, M=M_hm)
    Ghm.box((0.15, 0.0, 0.0), (0.04, 0.054, 0.046), "brass_gold", c=0.006, M=M_hm)
    Ghm.build(ctx, "CW_master_hand_hammer", av_grp, uv=0.7, smooth=False)

    # 3.4. Trục Vít Me Thép Tôi Xanh Trong Hốc Đe (`CW_anvil_lead_screw_spinner`, `2-manifold`)
    screw_ob = build_double_helix_auger_mesh(
        ctx,
        "CW_anvil_lead_screw_spinner",
        (ax, ay, az + 0.72),
        height=1.14,
        r_core=0.062,
        r_flute=0.128,
        turns=6.0,
        parent=root,
        flute_mat="blued_steel",
        core_mat="steel_bright",
    )

    # 3.5. Khung Giá Đỡ Trục Cam Búa Máy & Bánh Đà Cơ Khí Đặt Gọn Gàng Sườn Phải-Sau Đe (`(1.75, -2.55)`)
    hm_osc_cfg = next(o for o in spec["oscillations"] if o["part"] == "CW_trip_hammer_arm")
    hm_piv = Vector(hm_osc_cfg["pivot_m"])
    hm_amp_deg = float(hm_osc_cfg["amplitude_deg"])

    # Tâm điểm đập chuẩn xác ngay chính giữa mặt bàn đe thép phẳng 292 TCN (`Z_ANVIL_TOP = z_cap + 0.004 + 0.465 = 3.629 m`)
    z_anvil_top = z_cap + 0.004 + 0.465
    anv_rot_rad = math.radians(-18.0)
    strike_x = ax + 0.02 * math.cos(anv_rot_rad)
    strike_y = ay + 0.02 * math.sin(anv_rot_rad)
    dx_arm = strike_x - hm_piv.x
    dy_arm = strike_y - hm_piv.y
    r_strike = math.hypot(dx_arm, dy_arm)
    # Góc hướng ngang `yaw_arm` sao cho trục `-X` cục bộ của đòn búa chỉ thẳng từ chốt trục `(1.75, -2.55)` tới tâm mặt đe `(strike_x, strike_y)`
    yaw_arm = math.atan2(-dy_arm, -dx_arm)
    M_yoke = Matrix.Translation((hm_piv.x, hm_piv.y, 0.0)) @ Matrix.Rotation(yaw_arm, 4, "Z")

    Gst = rkp.Geo()
    for sy in (-3.12, -2.02):
        Gst.box((1.81, sy, az + 0.08), (0.92, 0.14, 0.14), "gunmetal", c=0.018)
        Gst.beam((1.45, sy, az + 0.14), (1.75, sy, az + 1.46), 0.12, 0.11, "gunmetal")
        Gst.beam((2.15, sy, az + 0.14), (1.75, sy, az + 1.46), 0.12, 0.11, "gunmetal")
        Gst.box((1.75, sy, az + 1.42), (0.28, 0.16, 0.24), "brass_warm", c=0.02)
        # Trụ đứng nối lên dầm ngang đỡ gối trục búa máy (nằm ngoài miền Y của bánh đà & bánh răng trục cam -> 0 va chạm!)
        Gst.beam((1.75, sy, az + 1.46), (1.75, sy, 3.40), 0.13, 0.12, "gunmetal")
    # Dầm cầu ngang ở `z = 3.40 m` (cao hơn đỉnh bánh đà `3.28 m` `12 cm` -> 0 va chạm bánh răng) + 2 má gối đỡ đồng xoay đúng góc `yaw_arm`
    Gst.box((1.75, -2.57, 3.40), (0.26, 1.24, 0.12), "gunmetal", c=0.018)
    for sgn_y in (-1.0, 1.0):
        Gst.box((0.0, sgn_y * 0.195, 3.57), (0.26, 0.075, 0.34), "brass_warm", c=0.015, M=M_yoke)
    Gst.lathe(
        Matrix.Translation((hm_piv.x, hm_piv.y, hm_piv.z))
        @ Matrix.Rotation(yaw_arm, 4, "Z")
        @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -0.25), (0.048, -0.25), (0.048, 0.25), (0.01, 0.25)],
        14,
        "steel_bright",
        cap=True,
    )
    Gst.build(ctx, "CW_camshaft_stanchion", av_grp, uv=0.48, smooth=False)

    Gax = rkp.Geo()
    Gax.lathe(
        Matrix.Translation((1.75, -2.54, 2.58)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -0.56), (0.055, -0.56), (0.055, 0.56), (0.01, 0.56)],
        14,
        "steel_bright",
        cap=True,
    )
    Gax.lathe(
        Matrix.Translation((1.98, -2.85, 2.58)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -0.22), (0.06, -0.22), (0.06, 0.22), (0.01, 0.22)],
        14,
        "steel_bright",
        cap=True,
    )
    Gax.build(ctx, "CW_camshaft_axles", av_grp, uv=0.55, smooth=False)

    Gcam = rkp.Geo()
    M_c = Matrix.Rotation(math.pi * 0.5, 4, "X")
    Gcam.lathe(M_c, [(0.01, -0.11), (0.22, -0.11), (0.22, 0.11), (0.01, 0.11)], 24, "brass_gold", cap=True)
    for k_lobe in range(4):
        la = 2.0 * math.pi * k_lobe / 4.0
        Gcam.box((0.24 * math.cos(la), 0.0, 0.24 * math.sin(la)), (0.12, 0.16, 0.09), "brass_warm", c=0.015)
    cam_ob = Gcam.build(ctx, "CW_hammer_cam_spinner", root, uv=0.6, smooth=False, location=(1.75, -2.55, 2.58))
    cam_ob.rotation_mode = "QUATERNION"
    cam_ob.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

    # Dựng `CW_trip_hammer_arm` thẳng trục cục bộ (khi `ang = -hm_amp_deg` sẽ hạ phẳng `0.0°` chạm khít `+4.0 mm` lên mặt bàn đe `z_anvil_top`!)
    z_sole_bot = (z_anvil_top + 0.004) - hm_piv.z  # -0.027 m tại tư thế gõ chạm đe
    Gtha = rkp.Geo()
    Gtha.lathe(
        Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -0.15), (0.115, -0.15), (0.115, 0.15), (0.01, 0.15)],
        18,
        "brass_gold",
        cap=True,
    )
    # Cánh tay đòn trước vươn tới cổ búa & đuôi đòn sau nối thanh truyền cam
    Gtha.beam((0.38, 0.0, -0.06), (-r_strike - 0.03, 0.0, z_sole_bot + 0.26), 0.105, 0.115, "brass_warm")
    Gtha.beam((-0.05, 0.0, 0.07), (-r_strike + 0.04, 0.0, z_sole_bot + 0.33), 0.065, 0.028, "gunmetal")
    Gtha.lathe(
        Matrix.Translation((0.36, 0.0, -0.06)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -0.075), (0.085, -0.075), (0.085, 0.075), (0.01, 0.075)],
        14,
        "brass_gold",
        cap=True,
    )
    # Thân đầu búa sắt rèn + đai đồng cổ búa + tấm mặt đập thép sáng phẳng ngang ở đáy (`z_local ∈ [z_sole_bot, z_sole_bot + 0.032]`)
    Gtha.box((-r_strike, 0.0, z_sole_bot + 0.212), (0.24, 0.22, 0.36), "forged_iron", c=0.022)
    Gtha.box((-r_strike, 0.0, z_sole_bot + 0.255), (0.27, 0.25, 0.08), "brass_gold", c=0.012)
    Gtha.box((-r_strike, 0.0, z_sole_bot + 0.016), (0.20, 0.18, 0.032), "steel_bright", c=0.003)
    hammer_arm_ob = Gtha.build(ctx, "CW_trip_hammer_arm", root, uv=0.5, smooth=False, location=tuple(hm_piv))
    hammer_arm_ob.rotation_mode = "QUATERNION"
    q_hammer_rest = (
        Matrix.Rotation(yaw_arm, 4, "Z") @ Matrix.Rotation(math.radians(hm_amp_deg), 4, "Y")
    ).to_quaternion()
    hammer_arm_ob.rotation_quaternion = q_hammer_rest

    # Thanh truyền dẫn động từ cam 4 vấu `CW_hammer_cam_spinner` lên đuôi đòn búa (`CW_anvil_rocker_link`)
    rk_piv = Vector(next(o["pivot_m"] for o in spec["oscillations"] if o["part"] == "CW_anvil_rocker_link"))
    Grk = rkp.Geo()
    Grk.lathe(
        Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -0.08), (0.095, -0.08), (0.095, 0.08), (0.01, 0.08)],
        16,
        "brass_gold",
        cap=True,
    )
    Grk.beam((0.0, 0.0, 0.0), (-0.31, 0.0, -0.66), 0.09, 0.075, "brass_gold")
    Grk.lathe(
        Matrix.Translation((-0.31, 0.0, -0.66)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -0.075), (0.11, -0.075), (0.11, 0.075), (0.01, 0.075)],
        16,
        "brass_warm",
        cap=True,
    )
    rocker_ob = Grk.build(ctx, "CW_anvil_rocker_link", root, uv=0.6, smooth=False, location=tuple(rk_piv))
    rocker_ob.rotation_mode = "QUATERNION"
    rocker_ob.rotation_quaternion = Matrix.Rotation(yaw_arm, 4, "Z").to_quaternion()

    return hammer_arm_ob, rocker_ob, [(screw_ob, 4), (cam_ob, 1)]


# ---------------- 4. Lò Nung Thép Wootz Vòm Chuông Đồng (Khớp OVL, Cửa Rực Lửa Hướng Đe!) + Đôi Ống Bễ ----------------

def build_wootz_furnace_crucibles_and_bellows(
    ctx: rkp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    spec: dict,
) -> tuple[bpy.types.Object, bpy.types.Object, tuple[bpy.types.Object, int], float]:
    fx, fy, fz = FURNACE_POS
    fn_grp = rkp.group(ctx, "CW_wootz_furnace_system_grp", mon)

    # 4.1. Bệ Tròn Lò Nung Đồng Cổ Tán Đinh (`CW_furnace_hearth`, `2-manifold`)
    Gh = rkp.Geo()
    Gh.lathe(
        Matrix.Translation((fx, fy, fz - 0.02)),
        [(0.02, 0.0), (2.18, 0.0), (2.18, 0.22), (2.06, 0.27), (0.02, 0.27)],
        40,
        "aged_bronze",
        cap=True,
    )
    for kr in range(24):
        ang = 2.0 * math.pi * kr / 24.0
        Gh.box((fx + 2.12 * math.cos(ang), fy + 2.12 * math.sin(ang), fz + 0.18), (0.055, 0.055, 0.055), "brass_gold", rz=ang, c=0.01)
    Gh.build(ctx, "CW_furnace_hearth", fn_grp, uv=0.42, smooth=False)

    # 4.2. Bầu Lò Vòm Chuông Tròn Đầy Tán Đinh (`CW_wootz_furnace_dome`, `2-manifold` kín 100%, phom bụng tròn đúng Concept c3!)
    Gd = rkp.Geo()
    z_base = fz + 0.24
    h_dome = 2.74
    n_az = 60
    n_el = 24
    a_mouth = math.radians(FURNACE_MOUTH_DEG)  # -125°: quay sang trái hướng về phía mặt đứng rèn Đe (dot=0.912) VÀ mở trọn lửa đỏ cam ra góc Hero!
    a_cruc = math.radians(-38.0)               # -38°: khoang chồng 6 nồi nấu Ukku nằm song hành bên phải cửa lửa đúng Concept c3!

    def ang_diff(a: float, b: float) -> float:
        return abs((a - b + math.pi) % (2.0 * math.pi) - math.pi)

    rings_dome = []
    for j in range(n_el + 1):
        v = j / float(n_el)
        zz = z_base + v * h_dome
        # Phom vòm bán cầu bụng căng tròn ở v ∈ [0, 0.78] rồi thắt eo cổ ống khói ở v ∈ [0.78, 1.0] y hệt Concept c3!
        if v < 0.78:
            u = v / 0.78
            r_nom = 1.54 * (math.cos(u * math.pi * 0.43) ** 0.58)
        else:
            u2 = (v - 0.78) / 0.22
            r_base_neck = 1.54 * (math.cos(math.pi * 0.43) ** 0.58)
            r_nom = r_base_neck * (1.0 - 0.46 * math.sin(u2 * math.pi * 0.5))
        r_nom = max(0.28, r_nom)

        ring = []
        for i in range(n_az):
            th = -math.pi + 2.0 * math.pi * i / float(n_az)
            rr = r_nom
            dm = ang_diff(th, a_mouth)
            if dm < 0.40 and v < 0.45:
                arch_v = v / 0.43
                inside = max(0.0, 1.0 - (dm / 0.35) ** 2 - max(0.0, arch_v - 0.44) ** 2 / (0.56 ** 2))
                rr -= 0.78 * (inside ** 0.55)
            dc = ang_diff(th, a_cruc)
            if dc < 0.38 and 0.02 <= v <= 0.46:
                wx = max(0.0, min(1.0, (0.36 - dc) / 0.07))
                wz = max(0.0, min(1.0, min(v - 0.02, 0.46 - v) / 0.07))
                rr -= 0.82 * wx * wz
            ring.append(Gd.bm.verts.new((fx + rr * math.cos(th), fy + rr * math.sin(th), zz)))
        rings_dome.append(ring)

    for j in range(n_el):
        ra, rb = rings_dome[j], rings_dome[j + 1]
        v_mid = (j + 0.5) / float(n_el)
        for i in range(n_az):
            in_next = (i + 1) % n_az
            th_m = -math.pi + 2.0 * math.pi * (i + 0.5) / float(n_az)
            if ang_diff(th_m, a_mouth) < 0.28 and v_mid < 0.38:
                fmat = "hearth_soot"
            elif ang_diff(th_m, a_cruc) < 0.31 and v_mid < 0.43:
                fmat = "recess_dark"
            elif abs(v_mid - 0.48) < 0.035 or abs(v_mid - 0.78) < 0.035:
                fmat = "brass_warm"
            else:
                fmat = "copper_armor"
            Gd.face([ra[i], ra[in_next], rb[in_next], rb[i]], fmat)
    Gd.face(list(reversed(rings_dome[0])), "aged_bronze")
    Gd.face(rings_dome[-1], "hearth_soot")
    Gd.build(ctx, "CW_wootz_furnace_dome", fn_grp, uv=0.46, smooth=True)

    # Gờ vòm cửa lò rực lửa đỏ cam (đặt sát miệng cửa để thấy rõ ngọn lửa bập bùng ở cả góc Hero lẫn Closeup!)
    Gft = rkp.Geo()
    M_mouth = Matrix.Translation((fx, fy, z_base)) @ Matrix.Rotation(a_mouth, 4, "Z")
    n_arch = 13
    arch_pts = [
        (1.44, -0.46 * math.cos(math.pi * k / (n_arch - 1)), 0.06 + 0.98 * math.sin(math.pi * k / (n_arch - 1)))
        for k in range(n_arch)
    ]
    Gft.tube([M_mouth @ Vector(p) for p in arch_pts], 0.13, 12, "aged_bronze", cap=True)
    Gft.box((1.12, 0.0, 0.14), (0.56, 0.58, 0.22), "ember_coal", c=0.05, M=M_mouth)
    for fi, (fy_off, fh, fx_off) in enumerate(((-0.14, 0.58, 1.18), (0.02, 0.74, 1.24), (0.16, 0.52, 1.14))):
        Gft.lathe(
            M_mouth @ Matrix.Translation((fx_off, fy_off, 0.20)),
            [(0.01, 0.0), (0.16, 0.10), (0.11, fh * 0.56), (0.01, fh)],
            10,
            "forge_fire",
            cap=True,
        )
    # Tấm nắp cửa lò đồng dựng bên mép trái-sau miệng lò (+Y cục bộ của M_mouth -> hướng -165°, không bao giờ che lửa ở góc Hero!)
    Gft.box((1.42, 0.68, 0.42), (0.14, 0.46, 0.76), "aged_bronze", rz=0.35, c=0.03, M=M_mouth)

    M_cruc = Matrix.Translation((fx, fy, z_base)) @ Matrix.Rotation(a_cruc, 4, "Z")
    Gft.box((1.42, -0.50, 0.60), (0.16, 0.12, 1.16), "brass_warm", c=0.015, M=M_cruc)
    Gft.box((1.42, +0.50, 0.60), (0.16, 0.12, 1.16), "brass_warm", c=0.015, M=M_cruc)
    Gft.box((1.42, 0.0, 1.20), (0.18, 1.12, 0.12), "brass_gold", c=0.015, M=M_cruc)

    Gft.lathe(
        Matrix.Translation((fx, fy, z_base + h_dome * 0.96)),
        [(0.02, 0.0), (0.38, 0.0), (0.35, 0.12), (0.02, 0.12)],
        24,
        "brass_warm",
        cap=True,
    )
    for m_k in range(8):
        ma = 2.0 * math.pi * m_k / 8.0 + 0.15
        if ang_diff(ma, a_mouth) < 0.36 or ang_diff(ma, a_cruc) < 0.36:
            continue
        for rv_j in range(5):
            vv = 0.22 + rv_j * 0.13
            u = vv / 0.78
            rr = 1.55 * (math.cos(u * math.pi * 0.43) ** 0.58)
            Gft.box((fx + rr * math.cos(ma), fy + rr * math.sin(ma), z_base + vv * h_dome), (0.044, 0.044, 0.044), "brass_gold", rz=ma, c=0.008)
    Gft.build(ctx, "CW_wootz_furnace_trim_and_fire", fn_grp, uv=0.5, smooth=False)

    # 4.3. Chồng 6 Đĩa Nồi Nấu Thép Wootz `Ukku` Xoay (`CW_crucible_stack_spinner`)
    cr_pos = M_cruc @ Vector((1.10, 0.0, 0.05))
    Gcr = rkp.Geo()
    Gcr.lathe(Matrix(), [(0.01, 0.0), (0.065, 0.0), (0.065, 1.10), (0.01, 1.10)], 14, "steel_bright", cap=True)
    for ci in range(6):
        zz = 0.09 + ci * 0.165
        Gcr.lathe(
            Matrix.Translation((0.0, 0.0, zz)),
            [(0.01, 0.0), (0.35, 0.0), (0.40, 0.085), (0.37, 0.115), (0.01, 0.115)],
            22,
            "brass_gold" if ci % 2 == 0 else "copper_armor",
            cap=True,
        )
        for lk in range(3):
            la = ci * 0.55 + lk * (2.0 * math.pi / 3.0)
            Gcr.box((0.40 * math.cos(la), 0.40 * math.sin(la), zz + 0.06), (0.09, 0.07, 0.08), "gunmetal", rz=la, c=0.01)
    cruc_ob = Gcr.build(ctx, "CW_crucible_stack_spinner", root, uv=0.6, smooth=True, location=(cr_pos.x, cr_pos.y, cr_pos.z))
    cruc_ob.rotation_mode = "QUATERNION"
    cruc_ob.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

    # 4.4. Dàn 5 Bánh Răng & Đôi Ống Bễ Thổi Lò Đặt Gọn Bên Sườn Hậu-Đông Bệ Lò (`x = 7.85, y = 1.35 .. 3.50`)
    Gbl = rkp.Geo()
    Gbl.box((7.85, 2.75, fz + 0.10), (1.75, 2.15, 0.18), "gunmetal", c=0.02)
    for py_b in (1.08, 1.62):
        Gbl.beam((7.85, py_b, fz + 0.16), (7.85, py_b, fz + 1.72), 0.14, 0.14, "gunmetal")
        Gbl.box((7.85, py_b, fz + 0.70), (0.24, 0.16, 0.22), "brass_warm", c=0.015)
        Gbl.box((7.85, py_b, fz + 1.56), (0.24, 0.16, 0.22), "brass_warm", c=0.015)

    for bx_b in (7.38, 8.32):
        Gbl.box((bx_b, 2.84, fz + 0.44), (0.72, 1.24, 0.12), "gunmetal", c=0.018)
        for pleat_i in range(4):
            zp = fz + 0.54 + pleat_i * 0.075
            sc_p = 0.94 if pleat_i % 2 == 0 else 1.02
            Gbl.box((bx_b, 2.84, zp), (0.66 * sc_p, 1.14 * sc_p, 0.065), "aged_bronze" if pleat_i % 2 == 0 else "copper_armor", c=0.015)

    pipe_L = [
        (7.38, 2.18, fz + 0.58),
        (7.05, 0.85, fz + 0.58),
        (6.88, -0.15, fz + 0.52),
    ]
    pipe_R = [
        (8.32, 2.18, fz + 0.58),
        (7.65, 0.75, fz + 0.66),
        (7.12, -0.48, fz + 0.54),
    ]
    Gbl.tube(pipe_L, 0.075, 12, "copper_pipe", cap=True)
    Gbl.tube(pipe_R, 0.075, 12, "copper_pipe", cap=True)
    Gbl.lathe(
        Matrix.Translation((7.05, 0.85, fz + 0.72)),
        [(0.01, 0.0), (0.05, 0.0), (0.05, 0.14), (0.12, 0.16), (0.12, 0.24), (0.01, 0.24)],
        16,
        "brass_gold",
        cap=True,
    )
    Gbl.build(ctx, "CW_bellows_blast_pipes", fn_grp, uv=0.5, smooth=True)

    bellows_tops = []
    for part_nm in ("CW_forge_bellows_top_L", "CW_forge_bellows_top_R"):
        piv_b = Vector(next(o["pivot_m"] for o in spec["oscillations"] if o["part"] == part_nm))
        Gbt = rkp.Geo()
        Gbt.lathe(
            Matrix.Rotation(math.pi * 0.5, 4, "Y"),
            [(0.01, -0.34), (0.065, -0.34), (0.065, 0.34), (0.01, 0.34)],
            14,
            "brass_gold",
            cap=True,
        )
        Gbt.box((0.0, -0.58, 0.04), (0.74, 1.24, 0.10), "copper_armor", c=0.02)
        Gbt.box((0.0, -0.58, 0.10), (0.58, 1.02, 0.05), "brass_gold", c=0.012)
        Gbt.beam((0.0, -1.12, 0.02), (0.0, -1.12, -0.26), 0.08, 0.08, "steel_bright")
        bt_ob = Gbt.build(ctx, part_nm, root, uv=0.5, smooth=False, location=tuple(piv_b))
        bt_ob.rotation_mode = "QUATERNION"
        bt_ob.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        bellows_tops.append(bt_ob)

    # Tích vô hướng hướng cửa lò quay về vị trí đứng thao tác rèn trước Đe 292 TCN (đúng công thức test_singularity_ganges_kalyan_real.py!)
    vx = (ANVIL_POS[0] + 0.35) - FURNACE_POS[0]
    vy = (ANVIL_POS[1] - 0.55) - FURNACE_POS[1]
    vl = math.hypot(vx, vy)
    mx, my = math.cos(a_mouth), math.sin(a_mouth)
    mouth_dot = (vx * mx + vy * my) / max(vl, 1e-6)

    return bellows_tops[0], bellows_tops[1], (cruc_ob, 2), round(mouth_dot, 4)


# ---------------- 5. Cây Me Cổ Thụ Giáp Đồng Đúc Cổ `1,20×` & Tán Lá Kép Tròn Đầy `360°` (`0` Cành Phụ Rời!) ----------------

def _mechanize_tree_material_in_memory(tree_ob: bpy.types.Object) -> None:
    if not tree_ob.data.materials:
        return
    src_mat = tree_ob.data.materials[0]
    if src_mat is None or not src_mat.use_nodes:
        return

    mat = src_mat.copy()
    mat.name = "CW_TamarindBronzeAndFoliage"
    tree_ob.data.materials[0] = mat

    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return

    base_img = None
    orm_img = None
    for lk in list(nt.links):
        if lk.to_node == bsdf and lk.to_socket.name == "Base Color" and lk.from_node.type == "TEX_IMAGE":
            base_img = lk.from_node.image
            base_tex_node = lk.from_node
        elif lk.from_node.type == "SEPARATE_COLOR":
            for lk2 in nt.links:
                if lk2.to_node == lk.from_node and lk2.from_node.type == "TEX_IMAGE":
                    orm_img = lk2.from_node.image
                    orm_tex_node = lk2.from_node

    if base_img is None:
        return

    w, h = base_img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    base_img.pixels.foreach_get(px)
    rgba = px.reshape((h, w, 4))
    rgb = rgba[..., :3]

    green_excess = rgb[..., 1] - np.maximum(rgb[..., 0] * 0.98, rgb[..., 2] * 1.12)
    leaf_w = np.clip((green_excess - 0.012) / 0.065, 0.0, 1.0)

    # Vỏ thân – rễ – cành -> Sắc Đồng Đỏ Hun Cổ Đầm Chắc (`metallic = 0.78, rough = 0.30` bóng kim khí sâu đúng Concept c2!)
    luma = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    luma_norm = np.clip((luma / max(float(luma.mean()), 0.18)) * 0.86, 0.16, 1.48)
    bronze_rgb = np.stack([
        np.clip(0.56 * luma_norm + 0.04, 0.0, 1.0),
        np.clip(0.37 * luma_norm + 0.025, 0.0, 1.0),
        np.clip(0.21 * luma_norm + 0.012, 0.0, 1.0),
    ], axis=-1)

    leaf_rgb = np.stack([
        np.clip(rgb[..., 0] * 1.04 + 0.015, 0.0, 1.0),
        np.clip(rgb[..., 1] * 1.10 + 0.025, 0.0, 1.0),
        np.clip(rgb[..., 2] * 0.94, 0.0, 1.0),
    ], axis=-1)

    lw3 = leaf_w[..., None]
    new_rgb = bronze_rgb * (1.0 - lw3) + leaf_rgb * lw3
    new_rgba = np.concatenate([new_rgb, np.ones((h, w, 1), dtype=np.float32)], axis=-1)

    cw_base_path = kit.BAKED_DIR / "CW_tamarind_bronze_foliage_col.jpg"
    im_col = bpy.data.images.new("CW_tamarind_col", width=w, height=h, alpha=False)
    im_col.pixels.foreach_set(np.clip(new_rgba, 0.0, 1.0).ravel())
    im_col.filepath_raw = str(cw_base_path)
    im_col.file_format = "JPEG"
    im_col.save()
    im_col.colorspace_settings.name = "sRGB"
    im_col.pack()
    base_tex_node.image = im_col

    if orm_img is not None:
        ow, oh = orm_img.size
        opx = np.empty(ow * oh * 4, dtype=np.float32)
        orm_img.pixels.foreach_get(opx)
        orm_rgba = opx.reshape((oh, ow, 4))
        ao_ch = np.clip(orm_rgba[..., 0] * 0.88 + 0.12, 0.24, 1.0)
        lw_o = leaf_w if (ow == w and oh == h) else np.zeros((oh, ow), dtype=np.float32)
        rough_ch = 0.30 * (1.0 - lw_o) + 0.80 * lw_o
        met_ch = 0.78 * (1.0 - lw_o) + 0.02 * lw_o
        new_orm = np.stack([ao_ch, rough_ch, met_ch, np.ones_like(ao_ch)], axis=-1)
        cw_orm_path = kit.BAKED_DIR / "CW_tamarind_bronze_foliage_orm.jpg"
        im_orm = bpy.data.images.new("CW_tamarind_orm", width=ow, height=oh, alpha=False)
        im_orm.pixels.foreach_set(np.clip(new_orm, 0.0, 1.0).ravel())
        im_orm.filepath_raw = str(cw_orm_path)
        im_orm.file_format = "JPEG"
        im_orm.save()
        im_orm.colorspace_settings.name = "Non-Color"
        im_orm.pack()
        orm_tex_node.image = im_orm


def _resolve_clockwork_tree_clearance_welded(tree_ob: bpy.types.Object, scene: bpy.types.Scene) -> None:
    obstacles = [
        o for o in scene.objects
        if o.type == "MESH" and o.name in (
            "CW_armored_gable_roof",
            "CW_roof_standing_ribs",
            "CW_l_workshop_plinth",
            "CW_workshop_columns_and_trusses",
            "CW_anvil_bronze_pedestal",
            "CW_anvil_292bce",
        )
    ]
    if not obstacles:
        return

    mw_t = tree_ob.matrix_world
    inv_t = mw_t.inverted()
    tx, ty, tz = TREE_POS

    obs_bvhs = []
    for ob_o in obstacles:
        ob_o.data.calc_loop_triangles()
        mw_o = ob_o.matrix_world
        vs_o = [mw_o @ v.co for v in ob_o.data.vertices]
        fs_o = [tuple(t.vertices) for t in ob_o.data.loop_triangles]
        if fs_o:
            obs_bvhs.append(BVHTree.FromPolygons(vs_o, fs_o))

    tree_ob.data.calc_loop_triangles()
    fs_t = [tuple(t.vertices) for t in tree_ob.data.loop_triangles]

    for _it in range(18):
        vs_t = [mw_t @ v.co for v in tree_ob.data.vertices]
        bvh_t = BVHTree.FromPolygons(vs_t, fs_t)
        hit_tris = set()
        for bvh_o in obs_bvhs:
            ov = bvh_t.overlap(bvh_o)
            if ov:
                for tri_idx, _ in ov:
                    hit_tris.add(tri_idx)
        if not hit_tris:
            break

        pos_groups: dict[tuple[int, int, int], list[int]] = {}
        for vi, v in enumerate(tree_ob.data.vertices):
            key = (int(round(v.co.x * 20000)), int(round(v.co.y * 20000)), int(round(v.co.z * 20000)))
            pos_groups.setdefault(key, []).append(vi)

        hit_keys = set()
        for tri_idx in hit_tris:
            for vi in fs_t[tri_idx]:
                vc = tree_ob.data.vertices[vi].co
                hit_keys.add((int(round(vc.x * 20000)), int(round(vc.y * 20000)), int(round(vc.z * 20000))))

        for k in hit_keys:
            vis = pos_groups[k]
            pw = mw_t @ tree_ob.data.vertices[vis[0]].co
            if pw.z > tz + 2.80:
                pw.z = min(tz + 14.30, pw.z + 0.26)
            else:
                dx_r, dy_r = pw.x - tx, pw.y - ty
                rl = max(1e-4, math.hypot(dx_r, dy_r))
                pw.x -= (dx_r / rl) * 0.16
                pw.y -= (dy_r / rl) * 0.16
                if pw.z < tz + 0.025:
                    pw.z = tz
            nl = inv_t @ pw
            for vi in vis:
                tree_ob.data.vertices[vi].co = nl
        tree_ob.data.update()
        bpy.context.view_layer.update()

    mw_f = tree_ob.matrix_world
    inv_f = mw_f.inverted()
    for v in tree_ob.data.vertices:
        pw = mw_f @ v.co
        if pw.z < tz + 0.02:
            pw.z = tz
            v.co = inv_f @ pw
    tree_ob.data.update()
    bpy.context.view_layer.update()


def build_clockwork_tamarind_tree_360(ctx: rkp.Ctx, mon: bpy.types.Object) -> dict:
    tr_grp = rkp.group(ctx, "CW_tamarind_tree_grp", mon)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(REAL_TREE_GLB))
    new_objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new_objs if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    tree_ob = bpy.context.view_layer.objects.active
    bpy.context.view_layer.update()
    tree_ob.data.transform(Matrix.Scale(TREE_SCALE, 4) @ tree_ob.matrix_world)
    tree_ob.parent = None
    tree_ob.matrix_world = Matrix.Identity(4)
    tree_ob.rotation_mode = "XYZ"
    for o in new_objs:
        if o is not tree_ob:
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(tree_ob.users_collection):
        c.objects.unlink(tree_ob)
    ctx.scene.collection.objects.link(tree_ob)

    tree_ob.name = "CW_tamarind_tree"
    tree_ob.data.name = "CW_tamarind_tree"
    tree_ob.parent = tr_grp
    tree_ob.location = TREE_POS
    tree_ob.rotation_euler = (0.0, 0.0, HERO_FACING_RZ)
    bpy.context.view_layer.update()

    _mechanize_tree_material_in_memory(tree_ob)
    _resolve_clockwork_tree_clearance_welded(tree_ob, ctx.scene)

    # Đai đồng tán đinh ôm BÓ SÁT (`median` thay vì `max` để không bao giờ hở vành!) + Yên hộp số chạc cây đỡ `g_tree_crotch_0/1`
    Gcol = rkp.Geo()
    mw_t = tree_ob.matrix_world
    tx, ty, tz = TREE_POS
    world_vs = [mw_t @ v.co for v in tree_ob.data.vertices]

    for z_rel in (1.35, 2.55, 3.75):
        z_w = tz + z_rel
        band_pts = [p for p in world_vs if abs(p.z - z_w) < 0.16 and math.hypot(p.x - tx, p.y - ty) < 2.40]
        if len(band_pts) < 16:
            continue
        cx = sum(p.x for p in band_pts) / len(band_pts)
        cy = sum(p.y for p in band_pts) / len(band_pts)
        n_sec = 28
        sec_r = []
        for s in range(n_sec):
            a0 = -math.pi + 2.0 * math.pi * s / n_sec
            in_sec = sorted(
                math.hypot(p.x - cx, p.y - cy)
                for p in band_pts
                if abs(((math.atan2(p.y - cy, p.x - cx) - a0 + math.pi) % (2.0 * math.pi)) - math.pi) < (math.pi / 9.0)
            )
            # Lấy phân vị 78% ôm sát vào thịt vỏ cây, tuyệt đối không phình rộng ngoài rãnh thân!
            r_fit = in_sec[int(0.78 * (len(in_sec) - 1))] if in_sec else 0.95
            sec_r.append(r_fit)
        smooth_r = [0.25 * sec_r[(s - 1) % n_sec] + 0.50 * sec_r[s] + 0.25 * sec_r[(s + 1) % n_sec] for s in range(n_sec)]
        h_band = 0.055
        in_lo, in_hi, out_lo, out_hi = [], [], [], []
        for s in range(n_sec):
            aa = -math.pi + 2.0 * math.pi * s / n_sec
            ca, sa = math.cos(aa), math.sin(aa)
            ri = max(0.20, smooth_r[s] - 0.12)
            ro = smooth_r[s] + 0.018
            in_lo.append(Gcol.bm.verts.new((cx + ri * ca, cy + ri * sa, z_w - h_band)))
            in_hi.append(Gcol.bm.verts.new((cx + ri * ca, cy + ri * sa, z_w + h_band)))
            out_lo.append(Gcol.bm.verts.new((cx + ro * ca, cy + ro * sa, z_w - h_band)))
            out_hi.append(Gcol.bm.verts.new((cx + ro * ca, cy + ro * sa, z_w + h_band)))
            if s % 2 == 0:
                Gcol.box((cx + (ro + 0.014) * ca, cy + (ro + 0.014) * sa, z_w), (0.042, 0.042, 0.042), "brass_gold", rz=aa, c=0.008)
        for s in range(n_sec):
            sn = (s + 1) % n_sec
            Gcol.face([out_lo[s], out_lo[sn], out_hi[sn], out_hi[s]], "copper_armor")
            Gcol.face([in_lo[sn], in_lo[s], in_hi[s], in_hi[sn]], "aged_bronze")
            Gcol.face([in_hi[s], in_hi[sn], out_hi[sn], out_hi[s]], "brass_warm")
            Gcol.face([out_lo[s], out_lo[sn], in_lo[sn], in_lo[s]], "aged_bronze")

    # Gối ổ trục đồng gắn chặt từ lõi thân ra đỡ cặp bánh răng chạc cây `g_tree_crotch_0/1` (`0` lơ lửng!)
    Gcol.beam((-1.45, 0.72, 5.85), (-1.18, 0.14, 5.85), 0.16, 0.16, "aged_bronze")
    Gcol.beam((-1.25, 0.88, 6.18), (-0.82, 0.46, 6.18), 0.14, 0.14, "aged_bronze")
    Gcol.build(ctx, "CW_tree_riveted_collars", tr_grp, uv=0.55, smooth=False)

    bm_chk = bmesh.new()
    bm_chk.from_mesh(tree_ob.data)
    bm_chk.transform(mw_t)
    bmesh.ops.remove_doubles(bm_chk, verts=bm_chk.verts[:], dist=1e-4)
    open_e = sum(1 for e in bm_chk.edges if len(e.link_faces) == 1)
    visited = set()
    islands = 0
    for v0 in bm_chk.verts:
        if v0.index in visited:
            continue
        islands += 1
        st = [v0]
        visited.add(v0.index)
        while st:
            cur = st.pop()
            for ed in cur.link_edges:
                nb = ed.other_vert(cur)
                if nb.index not in visited:
                    visited.add(nb.index)
                    st.append(nb)
    zs_all = [v.co.z for v in bm_chk.verts]
    z_lo_t, z_hi_t = min(zs_all), max(zs_all)
    z_canopy_cut = z_lo_t + 0.48 * (z_hi_t - z_lo_t)
    canopy_vs = [v.co for v in bm_chk.verts if v.co.z >= z_canopy_cut]
    bm_chk.free()

    span_x = max(v.x for v in canopy_vs) - min(v.x for v in canopy_vs)
    span_y = max(v.y for v in canopy_vs) - min(v.y for v in canopy_vs)
    aspect = min(span_x, span_y) / max(span_x, span_y, 1e-6)

    return {
        "tree_open_edges": open_e,
        "tree_detached_islands": max(0, islands - 1),
        "canopy_span_x_m": round(float(span_x), 3),
        "canopy_span_y_m": round(float(span_y), 3),
        "canopy_xy_aspect": round(float(aspect), 4),
    }
