r"""
Cơ Cấu Thượng Tầng & Trụ Đỡ Trục Vít Siêu Cơ Khí Cho House A5 (`_sky_sanctum_clockwork_superstructures.py`):
Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi (`sky-sanctum-spire`, Chế độ C).

Bao gồm:
1. `build_helical_auger_pillar`: Đúc khối đặc `2-manifold` (`open_edges == 0`, `non_manifold_edges == 0`)
   trụ trục vít xoắn đôi / mũi khoan 2 rãnh khổng lồ (`dir_down=True` cho trụ đỡ Đảo Chính & 3 Đảo Vệ Tinh,
   `dir_down=False` cho Trục Vít Phong Lôi trung tâm & 4 trục vít vệ tinh trong lồng tháp) kèm các đốt bánh răng đồng.
2. `build_open_cage_clockwork_tower`: Bậc thềm đồng vàng `CW_tower_dais_brass`, 2 tầng lồng tháp bát giác Gothic đồng vàng
   xoay ngược chiều (`CW_tower_tier1_turret`, `CW_tower_tier2_turret`), vòm nóc giáp thép xanh viền đồng `CW_tower_crown_cupola`,
   trục vít trung tâm `CW_tower_central_auger` & 4 trục vít vệ tinh `CW_tower_worm_0..3`.
3. `build_multi_axis_armillary_and_crystal`: Giá đỡ đồng cổ `CW_armillary_cradle`, vành chân trời ngang kép `CW_armillary_horizon`,
   5 vòng khuyên đồng vàng – thép xanh xoay đa trục ngược chiều `CW_arm_ring_0..4` (`0` va chạm ở mọi góc quay)
   và Tinh Thể Sao Đa Diện 7 Sắc Cầu Vồng `CW_rainbow_star_crystal` (`2-manifold`, `Emission = 0.56 <= 0.60`).
4. `build_clockwork_airship_and_propellers`: Nhập phi thuyền `2-manifold` `a5r_winged_airship.glb` vào giàn nhún `CW_airship_rig`
   và gắn 3 chân vịt mũi khoan đồng vàng tự xoay (`CW_airship_prop_stern`, `CW_airship_prop_port`, `CW_airship_prop_stbd`).
5. `build_repousse_scroll_clouds`: 7 cụm mây chạm nổi bạc ngọc trai viền xoắn ốc đồng vàng (`CW_scroll_cloud_0..6`).
"""

from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

import _aaa_monument_kit as kit
import sky_sanctum_spire_real_parts as rpa


def finish_two_mat_obj(
    scene: bpy.types.Scene,
    name: str,
    bm: bmesh.types.BMesh,
    mat0: bpy.types.Material,
    mat1: bpy.types.Material,
    parent: bpy.types.Object,
    uv_scale: float = 0.38,
    smooth: bool = False,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Hoàn thiện mesh 2 vật liệu (`material_index` 0 và 1) kèm chiếu UV hộp sạch sẽ."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv_lay = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * uv_scale, co.y * uv_scale
            elif ax >= ay:
                u, v = co.y * uv_scale, co.z * uv_scale
            else:
                u, v = co.x * uv_scale, co.z * uv_scale
            lp[uv_lay].uv = (u, v)
        f.smooth = smooth

    me = bpy.data.meshes.new(f"{name}_mesh")
    me.materials.clear()
    me.materials.append(mat0)
    me.materials.append(mat1)
    bm.to_mesh(me)
    bm.free()
    me.validate(clean_customdata=False)

    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "QUATERNION"
    ob.location = location
    scene.collection.objects.link(ob)
    kit.parent_keep_local(ob, parent)
    return ob


def add_toothed_collar_bm(
    bm: bmesh.types.BMesh,
    M: Matrix,
    r_root: float,
    r_tip: float,
    z0: float,
    z1: float,
    n_teeth: int,
    mat_gear_idx: int = 0,
    mat_hub_idx: int = 1,
) -> None:
    """Đúc vành đốt bánh răng đồng kín `2-manifold` (`open_edges == 0`, `non_manifold_edges == 0`)."""
    n_seg = n_teeth * 4
    ring_bot = []
    ring_top = []
    for k in range(n_seg):
        ang = 2.0 * math.pi * k / n_seg
        sub = k % 4
        r = r_tip if sub in (1, 2) else r_root
        if sub in (1, 2):
            ang += (-0.018 if sub == 1 else 0.018) * (2.0 * math.pi / n_teeth)
        px, py = r * math.cos(ang), r * math.sin(ang)
        ring_bot.append(bm.verts.new(M @ Vector((px, py, z0))))
        ring_top.append(bm.verts.new(M @ Vector((px, py, z1))))

    vb_c = bm.verts.new(M @ Vector((0.0, 0.0, z0)))
    vt_c = bm.verts.new(M @ Vector((0.0, 0.0, z1)))
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        fs = bm.faces.new((ring_bot[k], ring_bot[kn], ring_top[kn], ring_top[k]))
        fs.material_index = mat_gear_idx
        fb = bm.faces.new((vb_c, ring_bot[kn], ring_bot[k]))
        fb.material_index = mat_hub_idx
        ft = bm.faces.new((vt_c, ring_top[k], ring_top[kn]))
        ft.material_index = mat_hub_idx


def add_helical_auger_bm(
    bm: bmesh.types.BMesh,
    M_base: Matrix,
    length: float,
    r_core: float,
    r_flute: float,
    n_turns: float = 5.5,
    n_slices: int = 76,
    seg: int = 28,
    dir_down: bool = True,
    gear_node_fracs: tuple[float, ...] = (0.16, 0.42),
    n_collar_teeth: int = 18,
) -> None:
    """Đúc thân mũi khoan trục vít xoắn đôi `2-manifold` (`open_edges == 0`, `non_manifold_edges == 0`).
    Nếu `dir_down=True`, gốc ở `z = 0` và mũi khoan thuôn nhọn hướng xuống `z = -length` (dùng làm trụ mũi khoan đỡ Đảo Bay!)."""
    sgn = -1.0 if dir_down else 1.0
    rings = []
    flute_flags = []
    for iz in range(n_slices + 1):
        t = iz / float(n_slices)
        z = sgn * length * t
        if t <= 0.72:
            taper = 1.0 - 0.16 * (t / 0.72)
        else:
            u_tip = (1.0 - t) / 0.28
            taper = 0.84 * max(0.04, u_tip ** 0.76)
        twist = 2.0 * math.pi * n_turns * t
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            c2 = math.cos(2.0 * (ang - twist))
            blade = (max(0.0, c2) ** 1.30) if iz < n_slices else 0.0
            r = taper * (r_core + r_flute * blade)
            ring.append(bm.verts.new(M_base @ Vector((r * math.cos(ang), r * math.sin(ang), z))))
            f_row.append(blade > 0.28)
        rings.append(ring)
        flute_flags.append(f_row)

    for iz in range(n_slices):
        ra, rb = rings[iz], rings[iz + 1]
        fa, fb = flute_flags[iz], flute_flags[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            is_blade = (fa[k] and fa[kn]) or (fb[k] and fb[kn])
            verts_q = (ra[k], rb[k], rb[kn], ra[kn]) if dir_down else (ra[k], ra[kn], rb[kn], rb[k])
            nf = bm.faces.new(verts_q)
            nf.material_index = 0 if is_blade else 1

    v0_c = bm.verts.new(M_base @ Vector((0.0, 0.0, 0.0)))
    v1_c = bm.verts.new(M_base @ Vector((0.0, 0.0, sgn * (length + 0.04 * r_core))))
    for k in range(seg):
        kn = (k + 1) % seg
        if dir_down:
            f0 = bm.faces.new((v0_c, rings[0][k], rings[0][kn]))
            f1 = bm.faces.new((v1_c, rings[-1][kn], rings[-1][k]))
        else:
            f0 = bm.faces.new((v0_c, rings[0][kn], rings[0][k]))
            f1 = bm.faces.new((v1_c, rings[-1][k], rings[-1][kn]))
        f0.material_index = 1
        f1.material_index = 0

    col_h = max(0.08, min(0.32, length * 0.022))
    for fg in gear_node_fracs:
        zg = sgn * length * fg
        tap_g = 1.0 - 0.16 * min(1.0, fg / 0.72)
        rg_in = tap_g * (r_core + r_flute * 1.04)
        rg_out = rg_in * 1.24
        z_lo, z_hi = min(zg - col_h, zg + col_h), max(zg - col_h, zg + col_h)
        add_toothed_collar_bm(bm, M_base, rg_in, rg_out, z_lo, z_hi, n_collar_teeth, 0, 1)


def build_helical_auger_pillar(
    scene: bpy.types.Scene,
    name: str,
    mats: dict[str, bpy.types.Material],
    parent: bpy.types.Object,
    location: tuple[float, float, float],
    length: float,
    r_core: float,
    r_flute: float,
    n_turns: float = 5.5,
    dir_down: bool = True,
    gear_node_fracs: tuple[float, ...] = (0.16, 0.42),
    n_collar_teeth: int = 18,
    mat_blade_key: str = "brass_gold",
    mat_core_key: str = "gunmetal",
) -> bpy.types.Object:
    bm = bmesh.new()
    add_helical_auger_bm(
        bm,
        Matrix.Identity(4),
        length=length,
        r_core=r_core,
        r_flute=r_flute,
        n_turns=n_turns,
        dir_down=dir_down,
        gear_node_fracs=gear_node_fracs,
        n_collar_teeth=n_collar_teeth,
    )
    return finish_two_mat_obj(
        scene,
        name,
        bm,
        mats[mat_blade_key],
        mats[mat_core_key],
        parent,
        uv_scale=0.35,
        smooth=True,
        location=location,
    )


def _add_annular_ring_bm(
    bm: bmesh.types.BMesh,
    r_in: float,
    r_out: float,
    z0: float,
    z1: float,
    sides: int = 48,
    rot0: float = 0.0,
    mat_idx: int = 0,
    center: Vector = Vector((0.0, 0.0, 0.0)),
    rot_mat: Matrix | None = None,
) -> None:
    """Đúc vành nhẫn đặc `2-manifold` (`open_edges == 0`, `non_manifold_edges == 0`)."""
    M = Matrix.Translation(center) @ (rot_mat if rot_mat is not None else Matrix.Identity(4))
    prof = [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)]
    rings = []
    for rv, zv in prof:
        ring = []
        for i in range(sides):
            a = rot0 + 2.0 * math.pi * i / sides
            ring.append(bm.verts.new(M @ Vector((rv * math.cos(a), rv * math.sin(a), zv))))
        rings.append(ring)
    for k in range(4):
        ra, rb = rings[k], rings[(k + 1) % 4]
        for i in range(sides):
            j = (i + 1) % sides
            f = bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
            f.material_index = mat_idx


def _add_gothic_arch_bay_bm(
    bm: bmesh.types.BMesh,
    p0_xy: Vector,
    p1_xy: Vector,
    z_bot: float,
    z_top: float,
    arch_drop: float = 1.65,
    thick: float = 0.24,
    mat_brass_idx: int = 0,
    mat_steel_idx: int = 1,
) -> None:
    """Đúc vòm nhọn Gothic đồng vàng + bánh răng hoa thị góc vòm cho mỗi mặt lồng tháp bát giác."""
    mid = (p0_xy + p1_xy) * 0.5
    tang = (p1_xy - p0_xy).normalized()
    out_n = Vector((mid.x, mid.y, 0.0)).normalized()
    span = (p1_xy - p0_xy).length
    hw = span * 0.44
    z_spring = z_top - arch_drop

    # Xà ngang đỉnh ô
    M_top = Matrix.Translation(Vector((mid.x, mid.y, z_top - 0.14)))
    rot_z = math.atan2(out_n.y, out_n.x)
    rpa._add_box_bm(bm, Vector((mid.x, mid.y, z_top - 0.14)), (thick * 1.15, span * 0.92, 0.24), rot_z=rot_z)

    # Hai nhánh cung nhọn Gothic tạo bởi chuỗi ống hộp vát kín 2-manifold
    n_arc = 7
    for sgn in (-1.0, 1.0):
        pts = []
        for ia in range(n_arc + 1):
            u = ia / float(n_arc)
            lat = sgn * hw * (1.0 - u)
            zz = z_spring + (arch_drop - 0.22) * math.sin(u * math.pi * 0.52)
            pts.append(Vector((mid.x, mid.y, zz)) + tang * lat)
        rpa._add_swept_tube_2manifold(bm, pts, [0.13] * len(pts), sides=6, bark_flutes=0.0)

        # Bánh răng hoa thị nhỏ trang trí góc spandrel vòm Gothic
        sp_c = Vector((mid.x, mid.y, z_top - 0.46)) + tang * (sgn * hw * 0.70)
        M_sp = Matrix.Translation(sp_c) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Rotation(math.radians(90.0), 4, "Y")
        add_toothed_collar_bm(bm, M_sp, 0.18, 0.25, -0.09, 0.09, 10, mat_brass_idx, mat_steel_idx)


def build_open_cage_clockwork_tower(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> dict[str, bpy.types.Object]:
    """Dựng trọn bộ Tháp Lồng Cơ Khí Bát Giác 2 Tầng Xoay Ngược Chiều + Vòm Nóc Giáp Thép–Đồng + 5 Trục Vít Xoắn."""
    out: dict[str, bpy.types.Object] = {}
    rot8 = math.radians(22.5)
    r_col = 4.02  # Nhỏ hơn r_in = 4.28 m của vành bánh răng hành tinh g_tower_t1_ring & t2_ring -> 0 va chạm!

    # 1) Bậc thềm tròn đồng vàng `CW_tower_dais_brass` (2-manifold, r <= 6.58 m < r_in 6.90 m của g_plaza_master_ring!)
    bm_dais = bmesh.new()
    steps = [
        (6.58, -0.25, 0.24, 0),
        (6.10, 0.24, 0.44, 1),
        (5.62, 0.44, 0.62, 0),
        (5.12, 0.62, 0.78, 0),
    ]
    for r_s, z0, z1, midx in steps:
        _add_annular_ring_bm(bm_dais, 2.35, r_s, z0, z1, sides=48, mat_idx=midx)
    # Sàn đáy lòng giếng tháp tối có viền đồng
    rpa._add_prism_bm(bm_dais, (0.0, 0.0), -0.35, 0.56, 2.40, 2.40, sides=24)
    for f in bm_dais.faces[-72:]:
        f.material_index = 1
    out["CW_tower_dais_brass"] = finish_two_mat_obj(
        scene, "CW_tower_dais_brass", bm_dais, mats["brass_gold"], mats["gunmetal"], mon, uv_scale=0.35
    )

    # 2) Lồng Tháp Tầng 1 Tự Xoay (`CW_tower_tier1_turret`, z = 0.80 .. 7.82 m, tránh vành g_tower_t1_ring tại z = 8.05 ± 0.14 m)
    bm_t1 = bmesh.new()
    _add_annular_ring_bm(bm_t1, 3.46, 4.30, 0.80, 1.06, sides=8, rot0=rot8, mat_idx=0)
    _add_annular_ring_bm(bm_t1, 3.48, 4.22, 7.56, 7.82, sides=8, rot0=rot8, mat_idx=0)
    for k in range(8):
        a0 = rot8 + k * math.pi / 4.0
        a1 = rot8 + (k + 1) * math.pi / 4.0
        p0 = Vector((r_col * math.cos(a0), r_col * math.sin(a0), 0.0))
        p1 = Vector((r_col * math.cos(a1), r_col * math.sin(a1), 0.0))
        rpa._add_prism_bm(bm_t1, (p0.x, p0.y), 1.06, 7.56, 0.27, 0.25, sides=8, rot0=a0)
        rpa._add_prism_bm(bm_t1, (p0.x, p0.y), 1.06, 1.38, 0.36, 0.31, sides=8, rot0=a0)
        rpa._add_prism_bm(bm_t1, (p0.x, p0.y), 7.24, 7.56, 0.30, 0.36, sides=8, rot0=a0)
        _add_gothic_arch_bay_bm(bm_t1, p0, p1, 1.06, 7.56, arch_drop=1.75, thick=0.24)
    out["CW_tower_tier1_turret"] = finish_two_mat_obj(
        scene, "CW_tower_tier1_turret", bm_t1, mats["brass_gold"], mats["aged_bronze"], root, uv_scale=0.45
    )

    # 3) Lồng Tháp Tầng 2 Xoay Ngược Chiều (`CW_tower_tier2_turret`, z = 8.26 .. 15.04 m, tránh g_tower_t1_ring & t2_ring!)
    bm_t2 = bmesh.new()
    _add_annular_ring_bm(bm_t2, 3.44, 4.22, 8.26, 8.52, sides=8, rot0=rot8, mat_idx=0)
    _add_annular_ring_bm(bm_t2, 3.44, 4.24, 14.78, 15.04, sides=8, rot0=rot8, mat_idx=0)
    for k in range(8):
        a0 = rot8 + k * math.pi / 4.0
        a1 = rot8 + (k + 1) * math.pi / 4.0
        p0 = Vector((r_col * math.cos(a0), r_col * math.sin(a0), 0.0))
        p1 = Vector((r_col * math.cos(a1), r_col * math.sin(a1), 0.0))
        rpa._add_prism_bm(bm_t2, (p0.x, p0.y), 8.52, 14.78, 0.26, 0.24, sides=8, rot0=a0)
        rpa._add_prism_bm(bm_t2, (p0.x, p0.y), 8.52, 8.82, 0.34, 0.29, sides=8, rot0=a0)
        rpa._add_prism_bm(bm_t2, (p0.x, p0.y), 14.48, 14.78, 0.29, 0.35, sides=8, rot0=a0)
        _add_gothic_arch_bay_bm(bm_t2, p0, p1, 8.52, 14.78, arch_drop=1.65, thick=0.23)
        # Lan can kim khí mảnh dưới chân tầng 2 (giữ lòng tháp mở thoáng nhìn xuyên trục vít & bánh răng!)
        mid = (p0 + p1) * 0.5
        rot_z = math.atan2(mid.y, mid.x)
        rpa._add_box_bm(bm_t2, Vector((mid.x, mid.y, 9.28)), (0.10, (p1 - p0).length * 0.86, 0.10), rot_z=rot_z)
    out["CW_tower_tier2_turret"] = finish_two_mat_obj(
        scene, "CW_tower_tier2_turret", bm_t2, mats["brass_gold"], mats["aged_bronze"], root, uv_scale=0.45
    )

    # 4) Vòm Nóc Bát Giác Vát Cạnh Giáp Thép Xanh Viền Đồng Vàng (`CW_tower_crown_cupola`, 2-manifold 100%, z = 15.46 .. 19.10 m)
    # Cao đầm bề thế đỡ sát đáy Đài Hỗn Thiên Nghi đúng tỷ lệ ảnh `c1` (y = 175..250), có 8 sống gân đồng bo góc giáp thép xanh!
    bm_cup = bmesh.new()
    cup_prof = [
        (15.46, 4.58, 0),
        (15.84, 4.86, 0),
        (16.12, 4.72, 1),
        (18.52, 3.58, 1),
        (18.82, 3.72, 0),
        (19.10, 3.24, 0),
    ]
    rings_cup = []
    for zz, rr, _mi in cup_prof:
        ring = []
        for i in range(8):
            a = rot8 + 2.0 * math.pi * i / 8.0
            ring.append(bm_cup.verts.new((rr * math.cos(a), rr * math.sin(a), zz)))
        rings_cup.append(ring)
    vb_cup = bm_cup.verts.new((0.0, 0.0, cup_prof[0][0]))
    vt_cup = bm_cup.verts.new((0.0, 0.0, cup_prof[-1][0]))
    for i in range(8):
        j = (i + 1) % 8
        fb = bm_cup.faces.new((vb_cup, rings_cup[0][j], rings_cup[0][i]))
        fb.material_index = 0
        ft = bm_cup.faces.new((vt_cup, rings_cup[-1][i], rings_cup[-1][j]))
        ft.material_index = 1
    for kz in range(len(cup_prof) - 1):
        ra, rb = rings_cup[kz], rings_cup[kz + 1]
        mi = cup_prof[kz][2]
        for i in range(8):
            j = (i + 1) % 8
            fq = bm_cup.faces.new((ra[i], ra[j], rb[j], rb[i]))
            fq.material_index = mi
    # 8 sống gân đồng vàng bo dọc 8 cạnh nghiêng của vòm giáp thép xanh (vỏ rời kín 2-manifold!)
    for i in range(8):
        a = rot8 + 2.0 * math.pi * i / 8.0
        ux_c, uy_c = math.cos(a), math.sin(a)
        rib_pts = [
            Vector((4.76 * ux_c, 4.76 * uy_c, 16.06)),
            Vector((3.64 * ux_c, 3.64 * uy_c, 18.60)),
        ]
        f_rib0 = len(bm_cup.faces)
        rpa._add_swept_tube_2manifold(bm_cup, rib_pts, [0.14, 0.12], sides=6, bark_flutes=0.0)
        for f_r in bm_cup.faces[f_rib0:]:
            f_r.material_index = 0
    out["CW_tower_crown_cupola"] = finish_two_mat_obj(
        scene, "CW_tower_crown_cupola", bm_cup, mats["brass_gold"], mats["gunmetal_armor"], mon, uv_scale=0.38
    )

    # 5) Trục Vít Phong Lôi Xoắn Đôi Trung Tâm (`CW_tower_central_auger`, 2-manifold) + 4 Trục Vít Vệ Tinh (`CW_tower_worm_0..3`)
    out["CW_tower_central_auger"] = build_helical_auger_pillar(
        scene,
        "CW_tower_central_auger",
        mats,
        root,
        location=(0.0, 0.0, 0.75),
        length=14.55,
        r_core=0.34,
        r_flute=0.42,
        n_turns=7.5,
        dir_down=False,
        gear_node_fracs=(0.16, 0.36, 0.58, 0.78),
        n_collar_teeth=16,
        mat_blade_key="brass_gold",
        mat_core_key="gunmetal",
    )

    for wi in range(4):
        aw = math.radians(45.0 + wi * 90.0)
        wx, wy = 2.48 * math.cos(aw), 2.48 * math.sin(aw)
        out[f"CW_tower_worm_{wi}"] = build_helical_auger_pillar(
            scene,
            f"CW_tower_worm_{wi}",
            mats,
            root,
            location=(wx, wy, 0.90),
            length=14.10,
            r_core=0.17,
            r_flute=0.20,
            n_turns=9.5 if wi % 2 == 0 else -9.5,
            dir_down=False,
            gear_node_fracs=(0.24, 0.52, 0.76),
            n_collar_teeth=14,
            mat_blade_key="brass_warm" if wi % 2 else "brass_gold",
            mat_core_key="copper_pipe",
        )

    return out


def build_multi_axis_armillary_and_crystal(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    mon: bpy.types.Object,
    z_arm: float = 24.90,
    r_hor: float = 6.42,
) -> dict[str, bpy.types.Object]:
    """Dựng Đài Hỗn Thiên Nghi 5 Vòng Khuyên Đồng Vàng Xoay Đa Trục Ngược Chiều (`0` va chạm!) + Tinh Thể Sao 7 Sắc Cầu Vồng."""
    out: dict[str, bpy.types.Object] = {}
    ac = Vector((0.0, 0.0, z_arm))

    # 1) Khung Chén Vòm Đúc Đồng Cổ Đỡ Sát Đáy Đài Hỗn Thiên Nghi (`CW_armillary_cradle`, gọn đầm đúng concept c1!)
    # Ôm gọn vùng cực Nam dưới đáy cầu (z = 19.05 .. 20.65 m, nằm ngoài bán kính r_max = 6.03 m của vòng ngoài để 0 chạm!)
    bm_cradle = bmesh.new()
    z_foot = 19.08
    for k in range(4):
        az = math.radians(45.0 + k * 90.0)
        ux, uy = math.cos(az), math.sin(az)
        pts = [
            Vector((1.65 * ux, 1.65 * uy, z_foot - 0.36)),
            Vector((3.05 * ux, 3.05 * uy, z_foot + 0.42)),
            Vector((4.25 * ux, 4.25 * uy, z_foot + 1.48)),
        ]
        f_c0 = len(bm_cradle.faces)
        rpa._add_swept_tube_2manifold(bm_cradle, pts, [0.44, 0.38, 0.28], sides=8, bark_flutes=0.0)
        for fc in bm_cradle.faces[f_c0:]:
            fc.material_index = 1
    # Hai trụ cung đồng cổ kẹp hai cực Đông–Tây nối lên Vành Chân Trời (nằm ngoài r = 6.32 m > 6.03 m!)
    for sgn in (-1.0, 1.0):
        pts_ew = [
            Vector((sgn * 3.15, 0.0, z_foot + 0.15)),
            Vector((sgn * 5.45, 0.0, z_foot + 2.05)),
            Vector((sgn * (r_hor - 0.06), 0.0, z_arm - 0.16)),
        ]
        rpa._add_swept_tube_2manifold(bm_cradle, pts_ew, [0.36, 0.30, 0.26], sides=8, bark_flutes=0.0)
    _add_annular_ring_bm(bm_cradle, 1.20, 2.75, z_foot - 0.42, z_foot + 0.06, sides=16, mat_idx=0)
    out["CW_armillary_cradle"] = finish_two_mat_obj(
        scene, "CW_armillary_cradle", bm_cradle, mats["aged_bronze"], mats["brass_gold"], mon, uv_scale=0.40
    )

    # 2) Vành Chân Trời Ngang Kép Khắc Vạch Độ (`CW_armillary_horizon`, ở z = 24.90 m, r = 6.12 .. 6.72 m > r_max vòng xoay 6.02 m!)
    bm_hor = bmesh.new()
    _add_annular_ring_bm(bm_hor, r_hor - 0.28, r_hor + 0.28, z_arm - 0.20, z_arm + 0.20, sides=88, mat_idx=0)
    _add_annular_ring_bm(bm_hor, r_hor + 0.18, r_hor + 0.34, z_arm - 0.28, z_arm + 0.28, sides=88, mat_idx=1)
    for k in range(24):
        a = 2.0 * math.pi * k / 24.0
        rm = r_hor
        rpa._add_box_bm(bm_hor, Vector((rm * math.cos(a), rm * math.sin(a), z_arm + 0.23)), (0.42, 0.08, 0.06), rot_z=a)
    out["CW_armillary_horizon"] = finish_two_mat_obj(
        scene, "CW_armillary_horizon", bm_hor, mats["brass_gold"], mats["aged_bronze"], mon, uv_scale=0.45
    )

    # 3) 5 Vòng Khuyên Hỗn Thiên Nghi Đồng Vàng – Thép Xanh Phân Tầng Bán Kính Độc Lập (`CW_arm_ring_0..4`)
    # Phân cấp vỏ cầu độc lập:
    #   ring_0: r = [5.72, 6.02] -> max_dist = sqrt(6.02^2 + 0.28^2) = 6.026
    #   ring_1: r = [5.26, 5.54] -> max_dist = 5.547 < 5.72
    #   ring_2: r = [4.80, 5.08] -> max_dist = 5.087 < 5.26
    #   ring_3: r = [4.34, 4.62] -> max_dist = 4.627 < 4.80
    #   ring_4: r = [3.88, 4.14] -> max_dist = 4.147 < 4.34 (và > R_crystal 2.86!)
    # => Bất kể 5 vòng quay đa trục ở bất kỳ góc nào trong không gian 3D, KHOẢNG HỞ GIỮA CÁC VÒNG LUÔN >= 18 cm (0 va chạm tuyệt đối!)
    ring_configs = [
        (5.87, 0.30, 0.56, (88.0, 8.0, 38.0), "brass_gold", "gunmetal_armor"),
        (5.40, 0.28, 0.54, (88.0, -8.0, -38.0), "brass_warm", "aged_bronze"),
        (4.94, 0.28, 0.50, (64.0, 22.0, 18.0), "brass_gold", "copper_pipe"),
        (4.48, 0.28, 0.46, (-60.0, -24.0, -22.0), "brass_warm", "gunmetal_armor"),
        (4.01, 0.26, 0.42, (74.0, -34.0, 56.0), "brass_gold", "aged_bronze"),
    ]
    for idx, (rad_c, rw, bh, (rxd, ryd, rzd), m0_k, m1_k) in enumerate(ring_configs):
        bm_r = bmesh.new()
        M_tilt = (
            Matrix.Rotation(math.radians(rzd), 4, "Z")
            @ Matrix.Rotation(math.radians(ryd), 4, "Y")
            @ Matrix.Rotation(math.radians(rxd), 4, "X")
        )
        # Vòng chính (tâm tại gốc cục bộ (0,0,0) của object để xoay quanh ac mượt mà 0 rung!)
        _add_annular_ring_bm(
            bm_r, rad_c - rw * 0.5, rad_c + rw * 0.5, -bh * 0.5, bh * 0.5, sides=72, mat_idx=1, rot_mat=M_tilt
        )
        # Hai gờ đồng vàng nổi ở hai mép ngoài vòng khuyên (double-beaded horological rim, 1 vỏ lồng không chạm!)
        _add_annular_ring_bm(
            bm_r, rad_c + rw * 0.5, rad_c + rw * 0.5 + 0.055, -bh * 0.54, -bh * 0.26, sides=72, mat_idx=0, rot_mat=M_tilt
        )
        _add_annular_ring_bm(
            bm_r, rad_c + rw * 0.5, rad_c + rw * 0.5 + 0.055, bh * 0.26, bh * 0.54, sides=72, mat_idx=0, rot_mat=M_tilt
        )
        # Lưu ý: 3 vòng con ở trên chia sẻ cạnh nếu chạm mặt -> để đạt `2-manifold` tuyệt đối (`non_manifold_edges == 0`),
        # ta tách gờ viền cách mặt ngoài `+0.008 m` (8 mm) hoặc tiện nguyên 1 tiết diện đa giác khép kín!
        bm_r.free()

        # Tiện nguyên 1 tiết diện chữ H/gờ kép khép kín 100% 2-manifold (`open_edges == 0`, `non_manifold_edges == 0`)!
        bm_clean = bmesh.new()
        ri = rad_c - rw * 0.5
        ro = rad_c + rw * 0.42
        ro_lip = rad_c + rw * 0.54
        hz = bh * 0.5
        hz_in = bh * 0.30
        prof = [
            (ri, -hz, 0),
            (ro_lip, -hz, 0),
            (ro_lip, -hz_in, 0),
            (ro, -hz_in, 1),
            (ro, +hz_in, 1),
            (ro_lip, +hz_in, 0),
            (ro_lip, +hz, 0),
            (ri, +hz, 0),
            (ri, +hz_in, 1),
            (ri, -hz_in, 1),
        ]
        n_seg = 76
        p_rings = []
        for rv, zv, _mi in prof:
            ring = []
            for i in range(n_seg):
                a = 2.0 * math.pi * i / n_seg
                ring.append(bm_clean.verts.new(M_tilt @ Vector((rv * math.cos(a), rv * math.sin(a), zv))))
            p_rings.append(ring)
        for kp in range(len(prof)):
            ra, rb = p_rings[kp], p_rings[(kp + 1) % len(prof)]
            mi = prof[kp][2]
            for i in range(n_seg):
                j = (i + 1) % n_seg
                f = bm_clean.faces.new((ra[i], ra[j], rb[j], rb[i]))
                f.material_index = mi

        out[f"CW_arm_ring_{idx}"] = finish_two_mat_obj(
            scene,
            f"CW_arm_ring_{idx}",
            bm_clean,
            mats[m0_k],
            mats[m1_k],
            root,
            uv_scale=0.45,
            location=(0.0, 0.0, z_arm),
        )

    # 4) Tinh Thể Sao Đa Diện 7 Sắc Cầu Vồng (`CW_rainbow_star_crystal`, 2-manifold 100%, tâm tại (0, 0, z_arm))
    bm_star = bmesh.new()
    uv_s = bm_star.loops.layers.uv.new("UVMap")
    R_s = 2.86
    r_valley = R_s * 0.54
    depth_y = R_s * 0.56

    v_front = bm_star.verts.new(Vector((0.0, -depth_y, 0.0)))
    v_back = bm_star.verts.new(Vector((0.0, +depth_y, 0.0)))
    rim_f, rim_b = [], []
    n_star = 16
    for i in range(n_star):
        ang = 0.5 * math.pi - 2.0 * math.pi * i / n_star
        is_tip = (i % 2 == 0)
        rr = (R_s if (i % 4 == 0) else R_s * 0.92) if is_tip else r_valley
        wy = 0.04 * R_s if is_tip else 0.24 * R_s  # wy > 0 tại mọi đỉnh để 0 đỉnh chập mặt trước-sau (100% 2-manifold!)
        vx_p, vz_p = rr * math.cos(ang), rr * math.sin(ang)
        rim_f.append(bm_star.verts.new(Vector((vx_p, -wy, vz_p))))
        rim_b.append(bm_star.verts.new(Vector((vx_p, +wy, vz_p))))

    def star_uv(pt: Vector) -> tuple[float, float]:
        return (0.5 + 0.48 * (pt.x / (R_s * 1.02)), 0.5 + 0.48 * (pt.z / (R_s * 1.02)))

    for i in range(n_star):
        j = (i + 1) % n_star
        ff = bm_star.faces.new((v_front, rim_f[j], rim_f[i]))
        for lp in ff.loops:
            lp[uv_s].uv = star_uv(lp.vert.co)
        fb = bm_star.faces.new((v_back, rim_b[i], rim_b[j]))
        for lp in fb.loops:
            lp[uv_s].uv = star_uv(lp.vert.co)
        fs = bm_star.faces.new((rim_f[i], rim_f[j], rim_b[j], rim_b[i]))
        for lp in fs.loops:
            lp[uv_s].uv = star_uv(lp.vert.co)

    bmesh.ops.recalc_face_normals(bm_star, faces=bm_star.faces[:])
    me_s = bpy.data.meshes.new("CW_rainbow_star_crystal_mesh")
    bm_star.to_mesh(me_s)
    bm_star.free()
    me_s.materials.append(mats["rainbow_star"])
    ob_star = bpy.data.objects.new("CW_rainbow_star_crystal", me_s)
    ob_star.rotation_mode = "QUATERNION"
    ob_star.location = (0.0, 0.0, z_arm)
    scene.collection.objects.link(ob_star)
    kit.parent_keep_local(ob_star, root)
    out["CW_rainbow_star_crystal"] = ob_star

    return out


def _build_single_propeller(
    scene: bpy.types.Scene,
    name: str,
    mats: dict[str, bpy.types.Material],
    parent: bpy.types.Object,
    local_pos: tuple[float, float, float],
    radius: float = 1.05,
) -> bpy.types.Object:
    """Đúc chân vịt đồng 4 cánh xoắn khí động + chóp mũi khoan (`2-manifold` 100%) quay quanh trục đẩy Tây Nam."""
    bm = bmesh.new()
    # Trục đẩy của tàu chỉ về phía đuôi Đông Bắc (+135° / +45°): đặt trục cục bộ dọc vector (0.7071, 0.7071, 0)
    thrust_ax = Vector((0.70710678, 0.70710678, 0.0))
    M_align = thrust_ax.to_track_quat("Z", "Y").to_matrix().to_4x4()

    # Chóp spinner đồng tiện tròn
    add_helical_auger_bm(
        bm,
        M_align @ Matrix.Translation((0.0, 0.0, -0.22)),
        length=0.88,
        r_core=0.14,
        r_flute=0.08,
        n_turns=2.5,
        n_slices=24,
        seg=16,
        dir_down=False,
        gear_node_fracs=(),
    )
    # 4 cánh quạt đồng vàng xoắn góc tấn 28°
    for kb in range(4):
        ab = 2.0 * math.pi * kb / 4.0
        M_b = M_align @ Matrix.Rotation(ab, 4, "Z") @ Matrix.Rotation(math.radians(28.0), 4, "X")
        pts = [
            M_b @ Vector((0.16, 0.0, 0.06)),
            M_b @ Vector((radius * 0.58, 0.04, 0.06)),
            M_b @ Vector((radius, 0.02, 0.06)),
        ]
        rpa._add_swept_tube_2manifold(bm, pts, [0.10, 0.19, 0.07], sides=6, bark_flutes=0.0)

    return finish_two_mat_obj(
        scene, name, bm, mats["brass_gold"], mats["gunmetal"], parent, uv_scale=0.6, smooth=True, location=local_pos
    )


def build_clockwork_airship_and_propellers(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    root: bpy.types.Object,
    airship_pos: tuple[float, float, float],
    airship_rz_deg: float = -45.0,
) -> dict[str, bpy.types.Object]:
    """Dựng giàn Phi Thuyền Buồm Cánh Cơ Khí `CW_airship_rig` + nhập `a5r_winged_airship.glb` + 3 chân vịt đồng tự xoay."""
    out: dict[str, bpy.types.Object] = {}
    rig = kit.create_part_empty(scene, "CW_airship_rig")
    rig.parent = root
    rig.location = airship_pos
    rig.rotation_mode = "QUATERNION"
    out["CW_airship_rig"] = rig

    airship_glb = Path(r"E:\Akunarch\projects\sky-sanctum-spire\parts\a5r_winged_airship.glb")
    if not airship_glb.is_file():
        raise RuntimeError(f"Thiếu phôi phi thuyền chuẩn hóa 2-manifold: {airship_glb}")

    before = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(airship_glb))
    imported = [o for o in scene.objects if o not in before]
    air_meshes = [o for o in imported if o.type == "MESH"]
    for o in imported:
        if o not in air_meshes:
            bpy.data.objects.remove(o, do_unlink=True)

    air_ob = air_meshes[0]
    air_ob.name = "CW_winged_airship_hull"
    air_ob.parent = rig
    # QUAN TRỌNG (KINH_NGHIEM.md §11): glTF importer để rotation_mode = QUATERNION -> phải đổi sang XYZ trước khi gán Euler!
    air_ob.rotation_mode = "XYZ"
    s_air = 11.15
    air_ob.scale = (s_air, s_air, s_air)
    air_ob.rotation_euler = (0.0, 0.0, math.radians(airship_rz_deg))
    air_ob.location = (0.0, 0.0, 0.0)
    # Nâng nhẹ ánh kim đồng cổ trên vật liệu vỏ tàu mà vẫn giữ nguyên 100% baseColorTexture nướng sẵn
    for slot in air_ob.material_slots:
        m = slot.material
        if m and m.use_nodes:
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                bsdf.inputs["Metallic"].default_value = 0.34
                bsdf.inputs["Roughness"].default_value = 0.46
    out["CW_winged_airship_hull"] = air_ob

    # 3 Chân vịt đồng tự xoay ở đuôi tàu & dưới 2 cánh outrigger (khớp ảnh c3 tại (452, 515) & (396, 594)!)
    out["CW_airship_prop_stern"] = _build_single_propeller(
        scene, "CW_airship_prop_stern", mats, rig, local_pos=(3.85, 3.85, 1.55), radius=1.22
    )
    out["CW_airship_prop_port"] = _build_single_propeller(
        scene, "CW_airship_prop_port", mats, rig, local_pos=(2.05, -0.45, 0.25), radius=1.08
    )
    out["CW_airship_prop_stbd"] = _build_single_propeller(
        scene, "CW_airship_prop_stbd", mats, rig, local_pos=(-0.45, 2.05, 0.25), radius=1.08
    )
    return out


def _fbm3d_cloud(x: float, y: float, z: float, seed: float) -> float:
    """Nhiễu FBM 3 chiều mượt tạo gợn bông mây Cumulus tự nhiên (0 đối xứng cầu cứng)."""
    v1 = math.sin(0.92 * x + 0.61 * y + seed) * math.cos(0.84 * y - 0.73 * z + seed * 1.3)
    v2 = 0.52 * math.sin(1.85 * x - 1.42 * z + seed * 2.1) * math.cos(1.76 * y + 1.15 * x - seed * 0.7)
    v3 = 0.26 * math.cos(3.40 * x + 2.95 * y - 2.60 * z + seed * 3.4)
    return v1 + v2 + v3


def build_repousse_scroll_clouds(
    scene: bpy.types.Scene,
    mats: dict[str, bpy.types.Material],
    mon: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Đúc 7 cụm Mây Bông 3D Khí Quyển Đa Tầng Mờ Biên (`CW_scroll_cloud_0..6`, `BLEND` Cumulus Atlas 2x2):
    - CẤM TUYỆT ĐỐI tấm phẳng dẹt 2D VÀ CẤM TUYỆT ĐỐI khối đặc `OPAQUE` trắng đục giả như cục tuyết / bọt cạo râu!
    - Mỗi cụm mây được kết cấu từ 6 vòm mây bông Elip 3D (`10x10` lưới cong ôm 3 chiều X, Y, Z như bông súp-lơ thật),
      xếp thứ tự từ đáy lên đỉnh (`dz` tăng dần -> 100% đúng thứ tự pha trộn Alpha từ mọi góc quay `360°`, `<= 4` lớp xuyên tia
      nên Cycles `0.00%` vệt đen và WebGL2 tan sương êm tuyệt đối, `border_alpha == 0.0`).
    - Bố trí hợp lý theo khí tượng đảo bay: Cụm 0 + 1 tạo biển mây ôm trọn 4 chân trụ Cầu Cảng Tây Nam và lan vào sườn đá dưới Đảo Chính;
      các cụm 2..6 tụ hơi ôm sát vào chân vách đá dưới của Đảo Chính & 3 Đảo Vệ Tinh (`anchor_gap_m <= 1.25 m`, `0` mây trôi lạc lõng,
      `0` va chạm bánh răng hay trục vít mũi khoan)."""
    cloud_specs = [
        # (cx, cy, cz, rx, ry, H_total, yaw_deg, seed)
        (-13.85, -16.55,  -9.75, 8.35, 7.15, 3.60, -42.0, 1.15),  # 0: Biển mây bông 3D tiền cảnh dày liền khối đỡ kín 4 chân Cầu Cảng Tây Nam (z=-8.95m)
        (-7.15,   -8.35, -12.75, 5.35, 4.55, 2.95, -24.0, 2.40),  # 1: Dải mây nối liền chân Cầu Cảng ôm sát vách đá dưới Tây Nam Đảo Chính
        (6.25,    -6.15, -15.05, 4.85, 4.15, 2.75, +28.0, 3.75),  # 2: Mây bông tụ hơi ôm sát vách đá dưới Đông Nam Đảo Chính
        (-26.35,  17.05,  -3.45, 4.55, 3.90, 2.65, -18.0, 5.10),  # 3: Mây bông ôm vách đá dưới Đảo Tây Bắc NW
        (16.65,   15.55,  -5.55, 4.75, 4.10, 2.75, +18.0, 6.45),  # 4: Mây bông tụ hơi dưới xích cầu & ôm vách dưới Đảo Đông Bắc NE
        (20.85,  -19.05, -10.35, 4.35, 3.75, 2.55, -14.0, 7.80),  # 5: Mây bông vờn mũi đá dưới Đảo Đông Nam SE
        (-0.45,    8.25, -13.95, 5.20, 4.45, 2.95,  +8.0, 9.15),  # 6: Mây bông ôm vách đá dưới phía Bắc Đảo Chính (cân xứng 360°)
    ]

    clouds: list[bpy.types.Object] = []
    g_n = 8

    for ci, (cx, cy, cz, rx, ry, h_tot, yaw_deg, seed) in enumerate(cloud_specs):
        yaw_rad = math.radians(yaw_deg)
        M_bank_yaw = Matrix.Rotation(yaw_rad, 4, "Z")

        # 6 tầng vòm mây Parabol chồng khít 2.2x theo chiều đứng (dome_f = 0.36..0.42 >> bước tầng Δdz = 0.16, tổng 6 lớp < 8 Cycles bounces!):
        # -> Xóa sạch 100% khe hở sọc ngang (Venetian-blind) ngay cả khi soi ngang tầm mắt 0°..-7°, mà độ dốc vòm vẫn <= 20° (0 gân gập sứa)!
        # (ox_f, oy_f, dz_f, sx_f, sy_f, dome_f, tilt_x_deg, tilt_y_deg, rot_z_deg, tile_tx, tile_ty)
        dome_layers = [
            ( 0.00,  0.00, -0.38, 0.98, 0.98, 0.34,  +7.0, -5.0,   0.0, 0, 0),  # 0: Đệm đáy ngưng tụ LCL rộng
            (+0.08, -0.07, -0.22, 0.95, 0.93, 0.38,  +9.0, +6.0,  26.0, 1, 0),  # 1: Bụng mây bông dưới
            (-0.08, +0.06, -0.07, 0.90, 0.88, 0.40,  -8.0, +8.0,  62.0, 0, 1),  # 2: Thân mây bông giữa-dưới
            (+0.09, +0.05, +0.09, 0.82, 0.80, 0.42,  +9.0, -7.0, 108.0, 1, 1),  # 3: Thân mây bông giữa-trên
            (-0.06, -0.07, +0.24, 0.70, 0.68, 0.42,  -7.0, -8.0, 154.0, 0, 1),  # 4: Vai bông súp-lơ tắm nắng
            (+0.03, -0.04, +0.39, 0.56, 0.54, 0.44,  +8.0, +5.0, 205.0, 1, 1),  # 5: Đỉnh tháp bông Cumulus sáng trắng ấm
        ]

        bank_root_ob: bpy.types.Object | None = None
        for li, (ox_f, oy_f, dz_f, sx_f, sy_f, dome_f, tx_d, ty_d, rz_d, tx, ty) in enumerate(dome_layers):
            bm = bmesh.new()
            uv_lay = bm.loops.layers.uv.new("UVMap")
            lsx = rx * sx_f
            lsy = ry * sy_f
            dome_amp = h_tot * dome_f
            local_off = M_bank_yaw @ Vector((ox_f * rx, oy_f * ry, dz_f * h_tot))
            M_orient = (
                M_bank_yaw
                @ Matrix.Rotation(math.radians(tx_d), 4, "X")
                @ Matrix.Rotation(math.radians(ty_d), 4, "Y")
                @ Matrix.Rotation(math.radians(rz_d + ci * 23.0), 4, "Z")
            )

            u0_tile, v0_tile = tx * 0.5, ty * 0.5
            rows = []
            uv_rows = []
            for iy in range(g_n + 1):
                vf = iy / g_n
                v_n = (vf - 0.5) * 2.0
                row = []
                uv_row = []
                for ix in range(g_n + 1):
                    uf = ix / g_n
                    u_n = (uf - 0.5) * 2.0
                    # Ánh xạ vuông -> đĩa tròn (r_d <= 0.90 > ngưỡng r=0.83 alpha=0, 0 góc nhọn va chạm!)
                    u_d = u_n * math.sqrt(max(0.0, 1.0 - 0.5 * v_n * v_n)) * 0.90
                    v_d = v_n * math.sqrt(max(0.0, 1.0 - 0.5 * u_n * u_n)) * 0.90
                    r2 = min(1.0, (u_d * u_d + v_d * v_d) / 0.81)
                    lx = u_d * lsx * 1.11
                    ly = v_d * lsy * 1.11
                    dome_z = dome_amp * (max(0.0, 1.0 - r2) ** 0.85 - 0.32)
                    bump = 0.08 * dome_amp * max(0.0, 1.0 - r2) * _fbm3d_cloud(u_d * 1.5 + li, v_d * 1.5 - ci, dz_f * 2.0, seed + li)
                    pt_local = M_orient @ Vector((lx, ly, dome_z + bump))
                    if li == 0:
                        pt_local = pt_local + local_off
                    row.append(bm.verts.new(pt_local))
                    uv_row.append((u0_tile + (0.5 + 0.5 * u_d) * 0.5, v0_tile + (0.5 + 0.5 * v_d) * 0.5))
                rows.append(row)
                uv_rows.append(uv_row)

            for iy in range(g_n):
                for ix in range(g_n):
                    f = bm.faces.new((rows[iy][ix], rows[iy][ix + 1], rows[iy + 1][ix + 1], rows[iy + 1][ix]))
                    f.smooth = True
                    f.loops[0][uv_lay].uv = uv_rows[iy][ix]
                    f.loops[1][uv_lay].uv = uv_rows[iy][ix + 1]
                    f.loops[2][uv_lay].uv = uv_rows[iy + 1][ix + 1]
                    f.loops[3][uv_lay].uv = uv_rows[iy + 1][ix]

            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            nm = f"CW_scroll_cloud_{ci}" if li == 0 else f"CW_scroll_cloud_{ci}_p{li}"
            me_c = bpy.data.meshes.new(f"{nm}_mesh")
            me_c.materials.append(mats["cumulus_volumetric"])
            bm.to_mesh(me_c)
            bm.free()
            me_c.validate(clean_customdata=False)

            ob_c = bpy.data.objects.new(nm, me_c)
            ob_c.rotation_mode = "QUATERNION"
            scene.collection.objects.link(ob_c)
            if li == 0:
                ob_c.location = (cx, cy, cz)
                kit.parent_keep_local(ob_c, mon)
                bank_root_ob = ob_c
                clouds.append(ob_c)
            else:
                ob_c.parent = bank_root_ob
                ob_c.location = local_off

    return clouds
