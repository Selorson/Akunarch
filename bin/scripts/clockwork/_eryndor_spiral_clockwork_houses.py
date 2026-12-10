r"""
Bộ Kit Chế Tác Đồng Hồ Thượng Tầng cho Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (`_eryndor_spiral_clockwork_houses.py` — `v2`):
1. `build_manifold_gear` & `build_manifold_helical_auger`: Đúc bánh răng đồng hồ (`spoked_6`, `spoked_8`, `floral_6`,
   `ring_hollow`) và mũi khoan trục vít xoắn đôi 2 rãnh (`2-flute double-helix auger`) kín `2-manifold` 100%.
2. `build_mechanized_guildhouse_templates` (`v2`):
   - Khắc phục triệt để dấu góc nghiêng tấm giáp mái (`rot_xyz` ôm phẳng khít `0,000°` theo mặt dốc mái).
   - Mái dốc cao bề thế chuẩn Gothic-Tudor lợp tấm giáp đồng đỏ hun cổ (`copper_roof_armor`) xen dải giáp thép tôi xanh
     (`blued_armor_roof`), sống nóc răng cưa đồng vàng, cửa mái cơ khí (`armored dormers`) và diềm đầu hồi đinh tán đồng.
   - Thân nhà khung Exoskeleton thép gunmetal – panô đồng cổ – nẹp đinh tán đồng ấm + 4 ống thủy lực đồng đỏ góc nhà
     + hộp số bánh răng guồng gió bên hông + gối trục bánh răng hoa thị đầu hồi & tháp ống khói điều tốc đỡ mũi khoan xoay.
3. `build_copper_horological_pine_templates` (`v2`):
   - Dáng thông núi cao thanh thoát (`H = 6,6..8,6 m`), `8` tầng tán sao 12 cánh đồng đỏ cổ – viền răng đồng thau tròn đầy `360°`
     (`xy_aspect >= 0,96`, kín `2-manifold`, `0` tuyết trắng).
"""
from __future__ import annotations

import math
import bmesh
import bpy
from mathutils import Matrix, Vector

import gear_kit_blender as gk
from gear_math import root_radius

MM = 0.001


# ---------------- 1. Tiện Ích BMesh Khép Kín `2-Manifold` Tuyệt Đối ----------------

def finalize_bmesh_object(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    bm: bmesh.types.BMesh,
    mat_names: list[str],
    name: str,
    parent: bpy.types.Object | None,
    uv_scale: float = 0.42,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_mode: str = "QUATERNION",
) -> bpy.types.Object:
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
    R = (
        Matrix.Rotation(rz, 4, "Z")
        @ Matrix.Rotation(ry, 4, "Y")
        @ Matrix.Rotation(rx, 4, "X")
    )
    M = Matrix.Translation(center) @ R @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx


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
    va = [bm.verts.new(M @ Vector((x, y, d0))) for x, y in poly_2d]
    vb = [bm.verts.new(M @ Vector((x, y, d1))) for x, y in poly_2d]
    n = len(poly_2d)
    bm.faces.new(va[::-1]).material_index = mat_cap
    bm.faces.new(vb).material_index = mat_cap
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((va[i], va[j], vb[j], vb[i])).material_index = mat_side


def add_closed_lathe(
    bm: bmesh.types.BMesh,
    M: Matrix,
    profile_rz: list[tuple[float, float]],
    seg: int,
    mat_idx: int,
    smooth: bool = True,
) -> None:
    is_loop = len(profile_rz) >= 3 and math.hypot(profile_rz[0][0] - profile_rz[-1][0], profile_rz[0][1] - profile_rz[-1][1]) < 1e-6
    pts = profile_rz[:-1] if is_loop else profile_rz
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


# ---------------- 2. Bánh Răng Đồng Hồ & Mũi Khoan Trục Vít Xoắn Đôi `2-Manifold` ----------------

def build_manifold_helical_auger(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    name: str,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
    length: float,
    r_core: float,
    r_flute: float,
    n_turns: float = 4.5,
    mat_flute_name: str = "brass_gold",
    mat_core_name: str = "copper_pipe",
    collar_fracs: tuple[float, ...] = (0.24, 0.62),
    n_slices: int = 34,
    seg: int = 16,
) -> bpy.types.Object:
    bm = bmesh.new()
    rings = []
    flute_flags = []
    for iz in range(n_slices + 1):
        t = iz / float(n_slices)
        z = length * t
        if t <= 0.82:
            taper = 1.0 - 0.16 * (t / 0.82)
        else:
            u_tip = (1.0 - t) / 0.18
            taper = 0.84 * max(0.05, u_tip ** 0.78)
        twist = 2.0 * math.pi * n_turns * t
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            c2 = math.cos(2.0 * (ang - twist))
            blade = (max(0.0, c2) ** 1.35) if (0 < iz < n_slices) else 0.0
            r = taper * (r_core + r_flute * blade)
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            f_row.append(blade > 0.28)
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

    for fg in collar_fracs:
        zg = length * fg
        tap_g = 1.0 - 0.16 * min(1.0, fg / 0.82)
        rg_in = tap_g * (r_core + r_flute) + 0.008
        rg_root = rg_in + max(0.025, r_core * 0.30)
        rg_tip = rg_root + max(0.038, r_core * 0.42)
        hh = max(0.035, length * 0.042)
        add_toothed_collar_bm(bm, Matrix.Identity(4), rg_in, rg_root, rg_tip, zg - hh, zg + hh, 12, 0, 1)

    return finalize_bmesh_object(
        scene, mats_dict, bm, [mat_flute_name, mat_core_name], name, parent, uv_scale=1.1, location=location
    )


def build_manifold_gear(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
    spec: dict,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_mm", 220.0)) * MM
    style = spec.get("style", "spoked_6")

    mats = ["brass_gold", "brass_warm", "aged_bronze", "gunmetal"]
    bm = bmesh.new()
    samples_n = 2 if z >= 120 else 3
    outline = gk.gear_outline(m, z, samples=samples_n)
    n = len(outline)
    rf_m = root_radius(m, z) * MM
    a0 = math.atan2(outline[0][1], outline[0][0])

    if style == "ring_hollow":
        bore_m = float(spec.get("inner_bore_m", max(0.5, rf_m - 3.2 * m * MM)))
        bore_m = min(bore_m, rf_m - 1.35 * m * MM)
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
        for kl in range(12):
            al = 2.0 * math.pi * kl / 12.0
            add_disjoint_box(
                bm,
                (r_lug * math.cos(al), r_lug * math.sin(al), t * 0.50 + 0.036),
                (w_rad, min(0.24, r_lug * 0.09), 0.056),
                mat_idx=1,
                rot_xyz=(0.0, 0.0, al),
            )
        return finalize_bmesh_object(scene, mats_dict, bm, mats, f"CW_{gid}", parent, uv_scale=0.55)

    rim_in_m = max(rf_m - 2.35 * m * MM, rf_m * 0.72)
    hub_r_m = max(rim_in_m * 0.25, 1.45 * m * MM)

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

    prof_hub = [
        (0.0, -t * 0.64),
        (hub_r_m * 1.02, -t * 0.64),
        (hub_r_m * 1.14, -t * 0.40),
        (hub_r_m * 1.14, t * 0.40),
        (hub_r_m * 1.02, t * 0.64),
        (0.0, t * 0.64),
    ]
    add_closed_lathe(bm, Matrix.Identity(4), prof_hub, 24, mat_idx=0, smooth=True)

    n_spokes = 8 if style == "spoked_8" else 6
    sp_len = max(0.04, (rim_in_m - hub_r_m * 1.10) - 0.012)
    sp_r_mid = hub_r_m * 1.10 + 0.5 * sp_len + 0.006
    sp_w = max(0.05, min(0.25, rim_in_m * (0.11 if n_spokes == 8 else 0.135)))
    sp_t = t * 0.56

    if style == "floral_6":
        mid_r = hub_r_m * 1.14 + (rim_in_m - hub_r_m * 1.14) * 0.48
        ring_hw = max(0.030, (rim_in_m - hub_r_m) * 0.075)
        prof_torus = [
            (mid_r - ring_hw, -sp_t * 0.52),
            (mid_r + ring_hw, -sp_t * 0.52),
            (mid_r + ring_hw, sp_t * 0.52),
            (mid_r - ring_hw, sp_t * 0.52),
            (mid_r - ring_hw, -sp_t * 0.52),
        ]
        add_closed_lathe(bm, Matrix.Identity(4), prof_torus, 32, mat_idx=1, smooth=False)
        in_len = max(0.025, (mid_r - ring_hw) - (hub_r_m * 1.14) - 0.010)
        in_mid = hub_r_m * 1.14 + 0.005 + 0.5 * in_len
        out_len = max(0.025, rim_in_m - (mid_r + ring_hw) - 0.010)
        out_mid = mid_r + ring_hw + 0.005 + 0.5 * out_len
        for ks in range(6):
            ang_s = 2.0 * math.pi * ks / 6.0
            add_disjoint_box(
                bm,
                (in_mid * math.cos(ang_s), in_mid * math.sin(ang_s), 0.0),
                (in_len, sp_w * 0.85, sp_t * 0.84),
                mat_idx=0,
                rot_xyz=(0.0, 0.0, ang_s),
            )
            for s_petal in (-0.22, 0.22):
                ang_p = ang_s + s_petal
                add_disjoint_box(
                    bm,
                    (out_mid * math.cos(ang_p), out_mid * math.sin(ang_p), 0.0),
                    (out_len, sp_w * 0.68, sp_t * 0.80),
                    mat_idx=0,
                    rot_xyz=(0.0, 0.0, ang_p),
                )
    else:
        for ks in range(n_spokes):
            ang_s = 2.0 * math.pi * ks / float(n_spokes)
            add_disjoint_box(
                bm,
                (sp_r_mid * math.cos(ang_s), sp_r_mid * math.sin(ang_s), 0.0),
                (sp_len, sp_w, sp_t),
                mat_idx=0,
                rot_xyz=(0.0, 0.0, ang_s),
            )

    cap_r = max(0.04, min(0.22, hub_r_m * 0.48))
    z_cp = t * 0.65
    add_closed_lathe(
        bm,
        Matrix.Identity(4),
        [(0.0, z_cp), (cap_r, z_cp + 0.012), (cap_r * 0.78, z_cp + 0.065), (0.0, z_cp + 0.082)],
        16,
        mat_idx=3,
        smooth=True,
    )
    return finalize_bmesh_object(scene, mats_dict, bm, mats, f"CW_{gid}", parent, uv_scale=0.55)


# ---------------- 3. Bộ 4 Kiểu Nhà Phố Cổ Cơ Khí Chế Tác Đồng Hồ (`Horological Automaton Guildhouses` — `v2`) ----------------
# Slot vật liệu cố định:
#   0: gunmetal           (vách thép gunmetal xám đen ấm)
#   1: copper_roof_armor  (tấm giáp mái đồng đỏ hun cổ chủ đạo — hài hòa với Concept nhưng bóng sắc cơ khí!)
#   2: brass_warm         (khung xương I-beam đồng thau đinh tán, diềm mái, sống nóc răng cưa, nan tinh bàn)
#   3: blued_armor_roof   (dải giáp mái thép tôi xanh xen tầng & khung cửa mái cơ khí)
#   4: aged_bronze        (đế máy vát cạnh & panô đồng cổ)
#   5: window_warm        (cửa sổ chia đố đồng hồ phát sáng hổ phách ấm 0,44)

HOUSE_MAT_SLOTS = ["gunmetal", "copper_roof_armor", "brass_warm", "blued_armor_roof", "aged_bronze", "window_warm"]


def _add_armored_gable_roof_along_y(
    bm: bmesh.types.BMesh,
    cx: float,
    hw: float,
    y0: float,
    y1: float,
    z_eave: float,
    z_ridge: float,
    include_toothed_crest: bool = True,
) -> None:
    """
    Mái hai dốc đầu hồi nhìn ra trục Y (`y0` mặt trước, `y1` mặt sau):
    `rot_y = +sgn * slope_ang` (đã kiểm định vector pháp tuyến: ôm phẳng tuyệt đối `0,000°` trên cả 2 mặt dốc trái/phải!).
    """
    M_y = Matrix.Translation((cx, 0.0, 0.0)) @ Matrix.Rotation(-0.5 * math.pi, 4, "X")
    poly_gable = [(-hw, -z_eave), (hw, -z_eave), (0.0, -z_ridge)]
    add_disjoint_prism_extrusion(bm, M_y, poly_gable, y0, y1, mat_side=1, mat_cap=0)

    slope_len = math.hypot(hw, z_ridge - z_eave)
    slope_ang = math.atan2(z_ridge - z_eave, hw)
    depth_y = y1 - y0
    cy = 0.5 * (y0 + y1)

    n_courses = 5
    for sgn in (-1.0, 1.0):
        # Vector pháp tuyến ra ngoài mái là (sgn * sin(a), 0, cos(a))
        nx_n, nz_n = sgn * math.sin(slope_ang), math.cos(slope_ang)
        for ic in range(n_courses):
            u0 = ic / float(n_courses)
            u1 = min(1.0, (ic + 0.94) / float(n_courses))
            um = 0.5 * (u0 + u1)
            plate_w = slope_len * (u1 - u0)
            off_n = 0.035 + 0.014 * (n_courses - ic)
            px = cx + sgn * hw * (1.0 - um) + nx_n * off_n
            pz = z_eave + (z_ridge - z_eave) * um + nz_n * off_n
            m_plate = 3 if (ic in (1, 3)) else 1
            add_disjoint_box(
                bm,
                (px, cy, pz),
                (plate_w, depth_y + 0.16, 0.048),
                mat_idx=m_plate,
                rot_xyz=(0.0, sgn * slope_ang, 0.0),
            )
        n_ribs = max(3, int(round(depth_y / 0.95)))
        for ir in range(n_ribs):
            ry = (y0 + 0.08) + (depth_y - 0.16) * (ir / float(max(1, n_ribs - 1)))
            px_m = cx + sgn * 0.5 * hw + nx_n * 0.095
            pz_m = 0.5 * (z_eave + z_ridge) + nz_n * 0.095
            add_disjoint_box(
                bm,
                (px_m, ry, pz_m),
                (slope_len + 0.08, 0.068, 0.055),
                mat_idx=2,
                rot_xyz=(0.0, sgn * slope_ang, 0.0),
            )

    # Diềm đầu hồi đồng thau đinh tán ôm khít mép mái
    for y_end in (y0 - 0.032, y1 + 0.032):
        for sgn in (-1.0, 1.0):
            nx_n, nz_n = sgn * math.sin(slope_ang), math.cos(slope_ang)
            add_disjoint_box(
                bm,
                (cx + sgn * 0.5 * hw + nx_n * 0.06, y_end, 0.5 * (z_eave + z_ridge) + nz_n * 0.06),
                (slope_len + 0.14, 0.07, 0.13),
                mat_idx=2,
                rot_xyz=(0.0, sgn * slope_ang, 0.0),
            )

    add_disjoint_box(bm, (cx, cy, z_ridge + 0.08), (0.17, depth_y + 0.18, 0.13), mat_idx=2)
    if include_toothed_crest:
        n_teeth = max(4, int(round(depth_y / 0.34)))
        for kt in range(n_teeth):
            ty = (y0 + 0.18) + (depth_y - 0.36) * (kt / float(max(1, n_teeth - 1)))
            add_disjoint_box(bm, (cx, ty, z_ridge + 0.18), (0.09, 0.15, 0.10), mat_idx=2)


def _add_armored_gable_roof_along_x(
    bm: bmesh.types.BMesh,
    cy: float,
    hd: float,
    x0: float,
    x1: float,
    z_eave: float,
    z_ridge: float,
) -> None:
    """
    Mái hai dốc chạy ngang dọc trục X (`x0 .. x1`):
    `rot_x = -sgn * slope_ang` (ôm phẳng tuyệt đối `0,000°` theo cả mặt dốc trước `-Y` và sau `+Y`!).
    """
    M_x = Matrix.Translation((0.0, cy, 0.0)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y")
    poly_g = [(-z_eave, -hd), (-z_eave, hd), (-z_ridge, 0.0)]
    add_disjoint_prism_extrusion(bm, M_x, poly_g, x0, x1, mat_side=1, mat_cap=0)

    slope_len = math.hypot(hd, z_ridge - z_eave)
    slope_ang = math.atan2(z_ridge - z_eave, hd)
    width_x = x1 - x0
    cx = 0.5 * (x0 + x1)

    n_courses = 5
    for sgn in (-1.0, 1.0):
        ny_n, nz_n = sgn * math.sin(slope_ang), math.cos(slope_ang)
        for ic in range(n_courses):
            u0 = ic / float(n_courses)
            u1 = min(1.0, (ic + 0.94) / float(n_courses))
            um = 0.5 * (u0 + u1)
            plate_d = slope_len * (u1 - u0)
            off_n = 0.035 + 0.014 * (n_courses - ic)
            py = cy + sgn * hd * (1.0 - um) + ny_n * off_n
            pz = z_eave + (z_ridge - z_eave) * um + nz_n * off_n
            m_plate = 3 if (ic in (1, 3)) else 1
            add_disjoint_box(
                bm,
                (cx, py, pz),
                (width_x + 0.16, plate_d, 0.048),
                mat_idx=m_plate,
                rot_xyz=(-sgn * slope_ang, 0.0, 0.0),
            )
        n_ribs = max(3, int(round(width_x / 0.95)))
        for ir in range(n_ribs):
            rx = (x0 + 0.08) + (width_x - 0.16) * (ir / float(max(1, n_ribs - 1)))
            add_disjoint_box(
                bm,
                (rx, cy + sgn * 0.5 * hd + ny_n * 0.095, 0.5 * (z_eave + z_ridge) + nz_n * 0.095),
                (0.068, slope_len + 0.08, 0.055),
                mat_idx=2,
                rot_xyz=(-sgn * slope_ang, 0.0, 0.0),
            )

    for x_end in (x0 - 0.032, x1 + 0.032):
        for sgn in (-1.0, 1.0):
            ny_n, nz_n = sgn * math.sin(slope_ang), math.cos(slope_ang)
            add_disjoint_box(
                bm,
                (x_end, cy + sgn * 0.5 * hd + ny_n * 0.06, 0.5 * (z_eave + z_ridge) + nz_n * 0.06),
                (0.07, slope_len + 0.14, 0.13),
                mat_idx=2,
                rot_xyz=(-sgn * slope_ang, 0.0, 0.0),
            )
    add_disjoint_box(bm, (cx, cy, z_ridge + 0.08), (width_x + 0.18, 0.17, 0.13), mat_idx=2)
    n_teeth = max(4, int(round(width_x / 0.36)))
    for kt in range(n_teeth):
        tx = (x0 + 0.18) + (width_x - 0.36) * (kt / float(max(1, n_teeth - 1)))
        add_disjoint_box(bm, (tx, cy, z_ridge + 0.18), (0.15, 0.09, 0.10), mat_idx=2)


def _add_horological_window(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    w: float,
    h: float,
    facing_axis: str,
) -> None:
    cx, cy, cz = center
    if facing_axis in ("-Y", "+Y"):
        sgn = -1.0 if facing_axis == "-Y" else 1.0
        add_disjoint_box(bm, (cx, cy + sgn * 0.024, cz), (w + 0.14, 0.055, h + 0.14), mat_idx=4)
        add_disjoint_box(bm, (cx, cy + sgn * 0.042, cz + 0.5 * h + 0.10), (w + 0.22, 0.085, 0.075), mat_idx=2)
        add_disjoint_box(bm, (cx, cy + sgn * 0.040, cz - 0.5 * h - 0.08), (w + 0.20, 0.080, 0.055), mat_idx=2)
        add_disjoint_box(bm, (cx, cy + sgn * 0.054, cz), (w, 0.026, h), mat_idx=5)
        add_disjoint_box(bm, (cx, cy + sgn * 0.070, cz), (0.042, 0.024, h + 0.03), mat_idx=2)
        add_disjoint_box(bm, (cx, cy + sgn * 0.070, cz), (w + 0.03, 0.024, 0.042), mat_idx=2)
        M_ring = Matrix.Translation((cx, cy + sgn * 0.072, cz)) @ Matrix.Rotation(-sgn * 0.5 * math.pi, 4, "X")
        add_closed_lathe(bm, M_ring, [(0.0, 0.0), (0.11, 0.0), (0.11, 0.018), (0.0, 0.018)], 12, mat_idx=2, smooth=False)
    else:
        sgn = -1.0 if facing_axis == "-X" else 1.0
        add_disjoint_box(bm, (cx + sgn * 0.024, cy, cz), (0.055, w + 0.14, h + 0.14), mat_idx=4)
        add_disjoint_box(bm, (cx + sgn * 0.042, cy, cz + 0.5 * h + 0.10), (0.085, w + 0.22, 0.075), mat_idx=2)
        add_disjoint_box(bm, (cx + sgn * 0.040, cy, cz - 0.5 * h - 0.08), (0.080, w + 0.20, 0.055), mat_idx=2)
        add_disjoint_box(bm, (cx + sgn * 0.054, cy, cz), (0.026, w, h), mat_idx=5)
        add_disjoint_box(bm, (cx + sgn * 0.070, cy, cz), (0.024, 0.042, h + 0.03), mat_idx=2)
        add_disjoint_box(bm, (cx + sgn * 0.070, cy, cz), (0.024, w + 0.03, 0.042), mat_idx=2)


def _add_exoskeleton_body_and_pipes(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    w: float,
    d: float,
    z0: float,
    z1: float,
    belt_zs: tuple[float, ...],
) -> None:
    add_disjoint_box(bm, (cx, cy, 0.5 * (-0.04 + z0 + 0.46)), (w + 0.22, d + 0.22, z0 + 0.46 + 0.04), mat_idx=4)
    add_disjoint_box(bm, (cx, cy, z0 + 0.49), (w + 0.28, d + 0.28, 0.07), mat_idx=2)
    h_body = z1 - (z0 + 0.50)
    add_disjoint_box(bm, (cx, cy, z0 + 0.50 + 0.5 * h_body), (w, d, h_body), mat_idx=0)

    hw, hd = 0.5 * w, 0.5 * d
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_disjoint_box(
                bm,
                (cx + sx * (hw + 0.015), cy + sy * (hd + 0.015), z0 + 0.50 + 0.5 * h_body),
                (0.14, 0.14, h_body + 0.04),
                mat_idx=4,
            )
            M_pipe = Matrix.Translation((cx + sx * (hw + 0.11), cy + sy * (hd - 0.15), 0.0))
            add_closed_lathe(
                bm, M_pipe,
                [(0.0, z0 + 0.30), (0.065, z0 + 0.30), (0.065, z1 - 0.08), (0.0, z1 - 0.08)],
                12, mat_idx=1, smooth=True,
            )
            for zf in belt_zs:
                add_closed_lathe(
                    bm, M_pipe,
                    [(0.0, zf - 0.045), (0.10, zf - 0.045), (0.10, zf + 0.045), (0.0, zf + 0.045)],
                    12, mat_idx=2, smooth=False,
                )

    for zb in belt_zs:
        add_disjoint_box(bm, (cx, cy, zb), (w + 0.18, d + 0.18, 0.10), mat_idx=4)
        add_disjoint_box(bm, (cx, cy, zb + 0.055), (w + 0.23, d + 0.23, 0.048), mat_idx=2)

    # Hệ con sơn cơ khí đỡ tầng lầu (`jetty corbels`) + thanh giằng chéo đồng vàng & mặt đồng hồ khí áp kế trên mặt tiền!
    zb0 = belt_zs[0]
    for sy_f in (-1.0, 1.0):
        for fx in (-0.36 * w, -0.14 * w, +0.14 * w, +0.36 * w):
            add_disjoint_box(bm, (cx + fx, cy + sy_f * (hd + 0.055), zb0 - 0.14), (0.09, 0.11, 0.22), mat_idx=2)
    for x_p in (-0.32 * w, 0.32 * w):
        add_disjoint_box(bm, (cx + x_p, cy - hd - 0.020, z0 + 0.50 + 0.5 * h_body), (0.095, 0.055, h_body), mat_idx=4)
        add_disjoint_box(bm, (cx + x_p, cy - hd - 0.048, z0 + 0.50 + 0.5 * h_body), (0.042, 0.025, h_body - 0.08), mat_idx=2)

    # Giằng chéo đồng hồ chữ V/X ở mặt tiền tầng trên & mặt số đồng hồ phụ chính tâm giữa 2 cửa sổ
    if len(belt_zs) >= 2:
        zm_up = 0.5 * (belt_zs[0] + belt_zs[1])
        h_up = max(0.55, belt_zs[1] - belt_zs[0] - 0.22)
        M_dial = Matrix.Translation((cx, cy - hd - 0.028, zm_up)) @ Matrix.Rotation(0.5 * math.pi, 4, "X")
        add_closed_lathe(bm, M_dial, [(0.0, 0.0), (0.28, 0.0), (0.28, 0.036), (0.0, 0.036)], 16, mat_idx=4, smooth=False)
        add_toothed_collar_bm(bm, M_dial, 0.14, 0.25, 0.31, 0.038, 0.066, 14, 2, 1)
        for s_br in (-1.0, 1.0):
            add_disjoint_box(
                bm,
                (cx + s_br * 0.16 * w, cy - hd - 0.024, zm_up),
                (0.58, 0.036, 0.052),
                mat_idx=2,
                rot_xyz=(0.0, s_br * 0.58, 0.0),
            )
        # Giằng chéo hai hông nhà
        for sx_h in (-1.0, 1.0):
            for s_br in (-1.0, 1.0):
                add_disjoint_box(
                    bm,
                    (cx + sx_h * (hw + 0.024), cy + s_br * 0.22 * d, zm_up),
                    (0.036, 0.72, 0.052),
                    mat_idx=2,
                    rot_xyz=(s_br * 0.56, 0.0, 0.0),
                )

    # Cửa chính giáp thép tôi xanh viền đinh tán đồng + khoá bánh răng đồng vàng chính tâm
    add_disjoint_box(bm, (cx, cy - hd - 0.036, z0 + 1.18), (0.94, 0.09, 1.42), mat_idx=4)
    add_disjoint_box(bm, (cx, cy - hd - 0.052, z0 + 1.92), (1.06, 0.11, 0.09), mat_idx=2)
    add_disjoint_box(bm, (cx, cy - hd - 0.070, z0 + 1.15), (0.74, 0.06, 1.26), mat_idx=3)
    M_lock = Matrix.Translation((cx, cy - hd - 0.098, z0 + 1.22)) @ Matrix.Rotation(0.5 * math.pi, 4, "X")
    add_toothed_collar_bm(bm, M_lock, 0.05, 0.13, 0.17, 0.0, 0.026, 10, 2, 1)


def _add_governor_chimney_turret(
    bm: bmesh.types.BMesh,
    ax: float,
    ay: float,
    z_bot: float,
    z_top_socket: float,
) -> None:
    M = Matrix.Translation((ax, ay, 0.0))
    z_cap = z_top_socket - 0.045
    prof = [
        (0.0, z_bot),
        (0.36, z_bot),
        (0.36, z_bot + 0.55),
        (0.28, z_bot + 0.62),
        (0.28, z_cap - 0.24),
        (0.34, z_cap - 0.18),
        (0.34, z_cap),
        (0.0, z_cap),
    ]
    add_closed_lathe(bm, M, prof, 8, mat_idx=0, smooth=False)
    add_toothed_collar_bm(bm, M, 0.29, 0.37, 0.45, z_cap - 0.38, z_cap - 0.22, 12, 2, 4)


def _add_gable_gear_arbor_socket(bm: bmesh.types.BMesh, gx: float, y_wall: float, y_gear: float, gz: float) -> None:
    y_stop = y_gear + 0.145
    if y_stop < y_wall - 0.02:
        M_arb = Matrix.Translation((gx, 0.0, gz)) @ Matrix.Rotation(-0.5 * math.pi, 4, "X")
        add_closed_lathe(
            bm, M_arb,
            [(0.0, y_stop), (0.11, y_stop), (0.11, y_wall + 0.02), (0.0, y_wall + 0.02)],
            14, mat_idx=2, smooth=True,
        )
        # Vành mặt số đồng cổ ôm sau lưng bánh răng đầu hồi
        add_closed_lathe(
            bm, M_arb,
            [(0.0, y_wall - 0.05), (0.54, y_wall - 0.05), (0.54, y_wall + 0.01), (0.0, y_wall + 0.01)],
            20, mat_idx=4, smooth=False,
        )


def _add_side_flywheel_governor(bm: bmesh.types.BMesh, x_wall: float, sgn_x: float, cy: float, cz: float) -> None:
    M_side = Matrix.Translation((0.0, cy, cz)) @ Matrix.Rotation(sgn_x * 0.5 * math.pi, 4, "Y")
    z0 = abs(x_wall) - 0.02
    add_closed_lathe(
        bm, M_side,
        [(0.0, z0), (0.50, z0), (0.50, z0 + 0.11), (0.0, z0 + 0.11)],
        18, mat_idx=4, smooth=False,
    )
    add_toothed_collar_bm(bm, M_side, 0.18, 0.52, 0.64, z0 + 0.12, z0 + 0.22, 16, 2, 1)


def build_mechanized_guildhouse_templates(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
) -> dict[int, bpy.types.Mesh]:
    templates: dict[int, bpy.types.Mesh] = {}

    # ---- Variant 0: Xưởng Đồng Hồ Mái Dốc Đôi + 2 Cửa Mái Giáp + Đầu Hồi Bánh Răng ----
    bm0 = bmesh.new()
    _add_exoskeleton_body_and_pipes(bm0, 0.0, 0.0, 4.40, 3.44, 0.0, 3.68, (1.92, 3.58))
    _add_armored_gable_roof_along_x(bm0, 0.0, 1.92, -2.34, 2.34, 3.64, 5.58)
    _add_armored_gable_roof_along_y(bm0, 0.0, 1.24, -1.78, 0.15, 3.64, 5.32, include_toothed_crest=False)
    _add_gable_gear_arbor_socket(bm0, 0.0, -1.74, -2.06, 4.24)
    for sx in (-1.46, 1.46):
        add_disjoint_box(bm0, (sx, -1.24, 4.30), (0.72, 0.72, 0.72), mat_idx=0)
        _add_armored_gable_roof_along_y(bm0, sx, 0.48, -1.66, -0.78, 4.56, 5.06, include_toothed_crest=False)
        _add_horological_window(bm0, (sx, -1.62, 4.28), 0.38, 0.42, "-Y")
    for wx in (-1.38, 1.38):
        _add_horological_window(bm0, (wx, -1.72, 1.35), 0.68, 0.76, "-Y")
        _add_horological_window(bm0, (wx, -1.72, 2.78), 0.68, 0.78, "-Y")
        _add_horological_window(bm0, (wx, +1.72, 2.78), 0.68, 0.78, "+Y")
    _add_horological_window(bm0, (0.0, +1.72, 1.45), 0.84, 0.80, "+Y")
    _add_side_flywheel_governor(bm0, -2.20, -1.0, 0.0, 2.65)
    _add_horological_window(bm0, (+2.20, 0.0, 2.75), 0.74, 0.78, "+X")
    _add_governor_chimney_turret(bm0, 1.35, 0.58, 3.80, 5.62)
    ob0 = finalize_bmesh_object(scene, mats_dict, bm0, HOUSE_MAT_SLOTS, "_tpl_cw_house_0", None)
    templates[0] = ob0.data
    bpy.data.objects.remove(ob0, do_unlink=True)

    # ---- Variant 1: Hội Quán Đầu Hồi Cao Nhọn Gothic-Astrolabe ----
    bm1 = bmesh.new()
    _add_exoskeleton_body_and_pipes(bm1, 0.0, 0.0, 3.44, 3.74, 0.0, 4.22, (1.88, 3.12, 4.14))
    _add_armored_gable_roof_along_y(bm1, 0.0, 1.92, -1.88, 1.88, 4.18, 6.68)
    _add_gable_gear_arbor_socket(bm1, 0.0, -1.86, -2.18, 4.92)
    for wx in (-0.86, 0.86):
        _add_horological_window(bm1, (wx, -1.87, 2.52), 0.58, 0.76, "-Y")
        _add_horological_window(bm1, (wx, -1.87, 3.62), 0.56, 0.72, "-Y")
        _add_horological_window(bm1, (wx, +1.87, 2.52), 0.58, 0.76, "+Y")
        _add_horological_window(bm1, (wx, +1.87, 3.62), 0.56, 0.72, "+Y")
    _add_horological_window(bm1, (0.92, -1.87, 1.32), 0.62, 0.74, "-Y")
    for sy_w in (-0.85, 0.85):
        _add_horological_window(bm1, (-1.72, sy_w, 2.65), 0.62, 0.76, "-X")
        _add_horological_window(bm1, (+1.72, sy_w, 2.65), 0.62, 0.76, "+X")
    _add_side_flywheel_governor(bm1, +1.72, +1.0, 0.0, 1.55)
    _add_governor_chimney_turret(bm1, -1.05, 0.62, 4.30, 6.24)
    ob1 = finalize_bmesh_object(scene, mats_dict, bm1, HOUSE_MAT_SLOTS, "_tpl_cw_house_1", None)
    templates[1] = ob1.data
    bpy.data.objects.remove(ob1, do_unlink=True)

    # ---- Variant 2: Dinh Thự Chữ L Điêu Khắc Cơ Khí + Tháp Trụ Mũi Khoan ----
    bm2 = bmesh.new()
    _add_exoskeleton_body_and_pipes(bm2, 0.15, 0.22, 4.34, 3.18, 0.0, 3.74, (1.92, 3.66))
    _add_armored_gable_roof_along_x(bm2, 0.22, 1.78, -2.16, 2.46, 3.70, 5.56)
    _add_exoskeleton_body_and_pipes(bm2, -0.65, -0.45, 2.62, 2.84, 0.0, 3.92, (1.92, 3.84))
    _add_armored_gable_roof_along_y(bm2, -0.65, 1.48, -1.86, 1.02, 3.88, 5.88)
    _add_gable_gear_arbor_socket(bm2, -0.65, -1.86, -2.14, 4.52)
    for wx in (-1.22, -0.08):
        _add_horological_window(bm2, (wx, -1.87, 2.78), 0.54, 0.74, "-Y")
    _add_horological_window(bm2, (1.35, -1.37, 2.72), 0.68, 0.76, "-Y")
    _add_horological_window(bm2, (1.35, -1.37, 1.35), 0.68, 0.72, "-Y")
    _add_horological_window(bm2, (0.20, +1.81, 2.75), 0.92, 0.78, "+Y")
    _add_governor_chimney_turret(bm2, 1.42, -0.45, 3.80, 5.82)
    _add_side_flywheel_governor(bm2, -2.02, -1.0, 0.25, 2.60)
    ob2 = finalize_bmesh_object(scene, mats_dict, bm2, HOUSE_MAT_SLOTS, "_tpl_cw_house_2", None)
    templates[2] = ob2.data
    bpy.data.objects.remove(ob2, do_unlink=True)

    # ---- Variant 3: Tháp Canh Gác Cổng Hầm Bọc Giáp Đồng – Thép ----
    bm3 = bmesh.new()
    _add_exoskeleton_body_and_pipes(bm3, 0.0, 0.0, 3.30, 3.20, 0.0, 3.62, (1.82, 3.52))
    _add_armored_gable_roof_along_y(bm3, 0.0, 1.82, -1.62, 1.62, 3.58, 5.46)
    _add_gable_gear_arbor_socket(bm3, 0.0, -1.60, -1.90, 4.08)
    for wx in (-0.82, 0.82):
        _add_horological_window(bm3, (wx, -1.60, 2.56), 0.54, 0.72, "-Y")
        _add_horological_window(bm3, (wx, +1.60, 2.56), 0.54, 0.72, "+Y")
    _add_horological_window(bm3, (-1.65, 0.0, 2.56), 0.66, 0.74, "-X")
    _add_horological_window(bm3, (+1.65, 0.0, 2.56), 0.66, 0.74, "+X")
    _add_governor_chimney_turret(bm3, 0.00, 0.00, 3.70, 5.92)
    ob3 = finalize_bmesh_object(scene, mats_dict, bm3, HOUSE_MAT_SLOTS, "_tpl_cw_house_3", None)
    templates[3] = ob3.data
    bpy.data.objects.remove(ob3, do_unlink=True)

    return templates


# ---------------- 4. Bộ 3 Biến Thể Thông Đồng Cổ – Viền Răng Đồng Thau Thanh Thoát Tròn Đầy `360°` (`v2`) ----------------

PINE_MAT_SLOTS = ["pine_copper_dark", "brass_warm", "aged_bronze", "gunmetal"]


def build_copper_horological_pine_templates(
    scene: bpy.types.Scene,
    mats_dict: dict[str, bpy.types.Material],
) -> dict[int, bpy.types.Mesh]:
    """Đúc 3 biến thể Thông Đồng Cổ 8 tầng tán sao 12 cánh lệch pha tự nhiên (`H = 6.6..8.6 m`, `xy_aspect >= 0.96`, `2-manifold`)."""
    templates: dict[int, bpy.types.Mesh] = {}
    cfgs = {
        0: (6.55, 1.48, 7),
        1: (7.65, 1.66, 8),
        2: (8.65, 1.84, 9),
    }
    for var, (h_tot, r_base, n_tiers) in cfgs.items():
        bm = bmesh.new()
        add_closed_lathe(
            bm, Matrix.Identity(4),
            [(0.0, -0.18), (0.64, -0.18), (0.64, 0.16), (0.48, 0.24), (0.0, 0.24)],
            8, mat_idx=3, smooth=False,
        )
        add_toothed_collar_bm(bm, Matrix.Identity(4), 0.34, 0.65, 0.76, 0.03, 0.15, 14, 1, 2)
        add_closed_lathe(
            bm, Matrix.Identity(4),
            [(0.0, 0.20), (0.28, 0.20), (0.16, h_tot * 0.85), (0.0, h_tot * 0.92)],
            10, mat_idx=2, smooth=True,
        )

        n_seg = 24
        for it in range(n_tiers):
            u = it / float(n_tiers - 1)
            z0 = 0.85 + u * (h_tot * 0.72)
            z1 = z0 + (h_tot - 0.85) * (0.28 - 0.08 * u)
            rad = r_base * ((1.0 - 0.74 * u) ** 0.92)
            twist = it * (math.pi / 12.0)

            bot_ring = []
            mid_ring = []
            for k in range(n_seg):
                ang = 2.0 * math.pi * k / float(n_seg) + twist
                is_tip = (k % 2 == 0)
                rb = rad * (1.14 if is_tip else 0.74)
                rm = rad * (0.54 if is_tip else 0.42)
                zb_pt = z0 - (0.08 if is_tip else -0.04)
                bot_ring.append(bm.verts.new((rb * math.cos(ang), rb * math.sin(ang), zb_pt)))
                mid_ring.append(bm.verts.new((rm * math.cos(ang), rm * math.sin(ang), 0.54 * z0 + 0.46 * z1)))
            v_bot_c = bm.verts.new((0.0, 0.0, z0 + 0.10))
            v_top_c = bm.verts.new((0.0, 0.0, z1))
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                bm.faces.new((v_bot_c, bot_ring[kn], bot_ring[k])).material_index = 2
                fc1 = bm.faces.new((bot_ring[k], bot_ring[kn], mid_ring[kn], mid_ring[k]))
                fc1.material_index = 0 if (it + k) % 4 != 0 else 2
                fc1.smooth = False
                fc2 = bm.faces.new((mid_ring[k], mid_ring[kn], v_top_c))
                fc2.material_index = 0
                fc2.smooth = False

            if it in (0, 2, 4):
                add_toothed_collar_bm(
                    bm, Matrix.Identity(4),
                    rad * 0.48, rad * 0.62, rad * 0.72,
                    z0 - 0.09, z0 - 0.02, 12, 1, 2,
                )

        add_closed_lathe(
            bm, Matrix.Identity(4),
            [(0.0, h_tot - 0.08), (0.12, h_tot + 0.06), (0.04, h_tot + 0.36), (0.0, h_tot + 0.50)],
            10, mat_idx=1, smooth=True,
        )
        ob = finalize_bmesh_object(scene, mats_dict, bm, PINE_MAT_SLOTS, f"_tpl_cw_pine_{var}", None, uv_scale=0.55)
        templates[var] = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)

    return templates
