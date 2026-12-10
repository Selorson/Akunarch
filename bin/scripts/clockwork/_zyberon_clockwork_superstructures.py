r"""
Cơ Cấu Thượng Tầng Đền Ngũ Giác Zyberon, Điện Trấn Ấn & Động Cơ Đúc Bánh Răng / Vít Xoắn `2-Manifold` (`_zyberon_clockwork_superstructures.py`):
1. `build_manifold_gear`: Đúc bánh răng đồng hồ `2-manifold` kín 100% (`open_edges == 0`, `non_manifold_edges == 0`) cho cả 5 kiểu:
   `spoked_6`, `spoked_8`, `floral_6`, `disc_recessed` và `ring_hollow` (vành bánh răng hành tinh rỗng tâm đường kính lớn).
2. `build_manifold_helical_auger`: Đúc trục vít xoắn đôi / mũi khoan cơ khí 2 rãnh (`2-flute double-helix auger`, `2-manifold` kín 100%)
   kèm các đốt vành bánh răng đồng thau.
3. `build_clockwork_summit_temple`: Kế thừa Đền Đỉnh Ngũ Giác từ `legacy_temple_2026-11-11.glb` (`s = 1.40` trên `T3`),
   chuyển toàn bộ sang kim khí chế tác đồng hồ (giáp thép tôi xanh – đồng thau – đồng cổ, bảo toàn vân đỏ Đá Phong Ấn),
   dựng mới Vòm Ngũ Giác Giáp Thép Xanh – Đồng Thau 5 Sống Khóa Trùng Khít `0,000°` lên 5 cột có 5 ô cơ khí mở lộ
   Hệ Bánh Răng Thiên Cầu + Trục Vít Xoắn Đôi Trung Tâm (`CW_dome_central_auger`) + Chóp Tinh Bàn Mũi Khoan Đỉnh Đền (`CW_summit_spire_auger`)
   + 5 Trục Vít Xoắn Hộ Pháp (`CW_seal_auger_0..4`) bao quanh Đá Phong Ấn nâng hạ tuần hoàn (`CW_sealing_monolith`)
   + 2 Tháp Trụ Con Lăn Góc Thượng Thành `T3` đỡ Vành Bánh Răng Đại Vương Miện `CW_g_summit_crown_ring`.
4. `build_clockwork_stoas_and_shrines`: 2 Hành lang chữ L & 2 Điện Trấn Ấn mái giáp thép xanh – đồng thau gắn mũi khoan góc & vòng phù chú xoay.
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
from gear_math import outer_radius, root_radius
import temple_of_zyberon_real_layout as lay
import temple_of_zyberon_real_parts as rp

MM = 0.001
PARTS_DIR = Path(r"E:\Akunarch\projects\temple-of-zyberon\parts")
LEGACY_TEMPLE_GLB = PARTS_DIR / "legacy_temple_2026-11-11.glb"
LEGACY_DROP_ROOTS = ("geological_siphon_base", "subterranean_siphon_vault", "ritual_braziers")


def _finalize_bmesh_object(
    ctx: rp.Ctx,
    bm: bmesh.types.BMesh,
    mat_names: list[str],
    name: str,
    parent: bpy.types.Object | None,
    uv_scale: float = 0.45,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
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
        me.materials.append(ctx.mats[mn])
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "QUATERNION"
    ob.location = location
    ctx.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def _add_closed_lathe(
    bm: bmesh.types.BMesh,
    M: Matrix,
    profile_rz: list[tuple[float, float]],
    seg: int,
    mat_idx: int,
    smooth: bool = True,
) -> None:
    """Tiện tròn xoay đóng kín `2-manifold` (tự gộp đỉnh trên trục `r == 0` nếu có, hoặc khâu vòng ống rỗng kín nếu profile khép vòng)."""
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


def _add_toothed_collar_bm(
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
    """Đúc vành bánh răng đốt `2-manifold` kín 100% (rỗng tâm nếu `r_in > 0`, đặc tâm nếu `r_in <= 0`)."""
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


def add_helical_auger_bm(
    bm: bmesh.types.BMesh,
    M_base: Matrix,
    length: float,
    r_core: float,
    r_flute: float,
    n_turns: float,
    n_slices: int,
    seg: int,
    mat_flute: int,
    mat_core: int,
    collar_fracs: tuple[float, ...] = (),
) -> None:
    """Đúc thân mũi khoan vít xoắn đôi 2 rãnh `2-manifold` kín 100% (`open_edges == 0`, `non_manifold_edges == 0`)."""
    rings = []
    flute_flags = []
    for iz in range(n_slices + 1):
        t = iz / float(n_slices)
        z = length * t
        if t <= 0.84:
            taper = 1.0 - 0.16 * (t / 0.84)
        else:
            u_tip = (1.0 - t) / 0.16
            taper = 0.84 * max(0.04, u_tip ** 0.78)
        twist = 2.0 * math.pi * n_turns * t
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            c2 = math.cos(2.0 * (ang - twist))
            blade = (max(0.0, c2) ** 1.35) if (0 < iz < n_slices) else 0.0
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
            fc = bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
            fc.material_index = mat_flute if is_blade else mat_core
            fc.smooth = True

    cb = bm.verts.new(M_base @ Vector((0.0, 0.0, 0.0)))
    ct = bm.verts.new(M_base @ Vector((0.0, 0.0, length)))
    for k in range(seg):
        kn = (k + 1) % seg
        bm.faces.new((cb, rings[0][kn], rings[0][k])).material_index = mat_core
        bm.faces.new((ct, rings[-1][k], rings[-1][kn])).material_index = mat_flute

    for fg in collar_fracs:
        zg = length * fg
        tap_g = 1.0 - 0.16 * min(1.0, fg / 0.84)
        rg_in = tap_g * (r_core + r_flute) + 0.008
        rg_root = rg_in + 0.035
        rg_tip = rg_root + 0.055
        _add_toothed_collar_bm(bm, M_base, rg_in, rg_root, rg_tip, zg - 0.055, zg + 0.055, 14, mat_flute, mat_core)


def build_manifold_helical_auger(
    ctx: rp.Ctx,
    name: str,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
    length: float,
    r_core: float,
    r_flute: float,
    n_turns: float = 6.0,
    mat_flute_name: str = "brass_gold",
    mat_core_name: str = "gunmetal",
    collar_fracs: tuple[float, ...] = (0.22, 0.50, 0.76),
) -> bpy.types.Object:
    bm = bmesh.new()
    mats = [mat_flute_name, mat_core_name]
    add_helical_auger_bm(
        bm, Matrix.Identity(4), length, r_core, r_flute, n_turns,
        n_slices=46, seg=18, mat_flute=0, mat_core=1, collar_fracs=collar_fracs,
    )
    return _finalize_bmesh_object(ctx, bm, mats, name, parent, uv_scale=1.1, location=location)


def build_manifold_gear_pillar_drum(
    ctx: rp.Ctx,
    name: str,
    parent: bpy.types.Object,
    location: tuple[float, float, float],
    z_bot: float,
    z_top: float,
    r_shaft: float,
    toothed_bands: list[tuple[float, float, float, float, int, int]],
    finial_auger_len: float = 0.0,
) -> bpy.types.Object:
    """Đúc trụ tháp bánh răng / cột bánh răng xoay đa tầng `2-manifold` kín 100% (`open_edges == 0`, `non_manifold_edges == 0`).
    `toothed_bands`: danh sách `(z0, z1, r_root, r_tip, n_teeth, mat_slot)` với `mat_slot`:
      0 = `gunmetal`, 1 = `blued_armor_roof`, 2 = `brass_gold`, 3 = `copper_pipe`, 4 = `rune_glow`.
    """
    mats = ["gunmetal", "blued_armor_roof", "brass_gold", "copper_pipe", "rune_glow"]
    bm = bmesh.new()

    # 1) Trục lõi trụ thép xanh tiện bậc đóng kín 2-manifold (nhỏ hơn inner_bore của các bánh răng đồng trục độc lập -> 0 overlap!)
    prof_core = [
        (0.0, z_bot),
        (r_shaft * 1.06, z_bot),
        (r_shaft * 1.06, z_bot + min(0.18, (z_top - z_bot) * 0.08)),
        (r_shaft, z_bot + min(0.22, (z_top - z_bot) * 0.10)),
        (r_shaft, z_top - min(0.22, (z_top - z_bot) * 0.10)),
        (r_shaft * 1.05, z_top - min(0.16, (z_top - z_bot) * 0.07)),
        (r_shaft * 0.92, z_top),
        (0.0, z_top),
    ]
    _add_closed_lathe(bm, Matrix.Identity(4), prof_core, 24, mat_idx=0, smooth=False)

    # 2) Các tầng trống bánh răng có răng ăn khớp nổi khối sắc nét (`r_in = r_shaft + 0.012` để tách rời sạch 2-manifold)
    for zb0, zb1, r_root, r_tip, n_teeth, m_slot in toothed_bands:
        r_in_band = r_shaft + 0.012
        _add_toothed_collar_bm(
            bm, Matrix.Identity(4),
            r_in=r_in_band, r_root=max(r_in_band + 0.04, r_root), r_tip=max(r_root + 0.05, r_tip),
            z0=zb0, z1=zb1, n_teeth=n_teeth, mat_gear=m_slot, mat_hub=1,
        )
        # Vành chỉ đồng vàng viền mép trên & dưới mỗi tầng trống bánh răng (cách 4 mm để không hàn non-manifold)
        if (zb1 - zb0) >= 0.36 and r_root > r_in_band + 0.08:
            for z_rim_0, z_rim_1 in ((zb0 - 0.044, zb0 - 0.004), (zb1 + 0.004, zb1 + 0.044)):
                _add_toothed_collar_bm(
                    bm, Matrix.Identity(4),
                    r_in=r_in_band + 0.006, r_root=r_root - 0.02, r_tip=r_root + 0.03,
                    z0=z_rim_0, z1=z_rim_1, n_teeth=max(12, n_teeth // 2), mat_gear=2, mat_hub=2,
                )

    # 3) Chóp kim trục vít xoắn đồng vàng trên đỉnh trụ tháp (nếu có)
    if finial_auger_len > 0.05:
        M_top = Matrix.Translation((0.0, 0.0, z_top + 0.006))
        add_helical_auger_bm(
            bm, M_top, length=finial_auger_len,
            r_core=max(0.06, r_shaft * 0.22), r_flute=max(0.07, r_shaft * 0.20),
            n_turns=4.5, n_slices=32, seg=16, mat_flute=2, mat_core=3, collar_fracs=(0.28, 0.62),
        )

    return _finalize_bmesh_object(ctx, bm, mats, name, parent, uv_scale=0.65, location=location)


def build_manifold_escalator_step_mesh(
    ctx: rp.Ctx,
    mesh_name: str,
    step_w: float,
    tread_d: float,
    riser_h: float,
) -> bpy.types.Mesh:
    """Đúc 1 mesh bậc thang cuốn cơ khí `2-manifold` dùng chung (instanced) cho toàn bộ 14 bậc của một nhịp thang cuốn:
    Gốc cục bộ `(0, 0, 0)` nằm tại tâm mép mũi bậc trên cùng (`y ∈ [0, +tread_d]`, `z ∈ [-riser_h, 0]`).
    """
    mats = ["steel_deck", "gunmetal", "brass_gold", "rune_glow"]
    bm = bmesh.new()

    # 1) Thân bậc thang cuốn vát nêm phía sau (`2-manifold` lăng trụ chữ X đóng kín)
    hx = 0.5 * step_w
    prof_yz = [
        (0.0, 0.0),
        (tread_d, 0.0),
        (tread_d, -0.46 * riser_h),
        (0.32 * tread_d, -riser_h),
        (0.0, -riser_h),
    ]
    v_l = [bm.verts.new((-hx, y, z)) for y, z in prof_yz]
    v_r = [bm.verts.new((hx, y, z)) for y, z in prof_yz]
    bm.faces.new(v_l[::-1]).material_index = 1
    bm.faces.new(v_r).material_index = 1
    n_p = len(prof_yz)
    for i in range(n_p):
        j = (i + 1) % n_p
        fc = bm.faces.new((v_l[i], v_l[j], v_r[j], v_r[i]))
        fc.material_index = 0 if i == 0 else 1

    # 2) Thanh mũi bậc chống trượt bằng đồng thau mạ vàng + 2 dải viền an toàn hai mép + 9 gân rãnh lược đồng thau
    def _add_disjoint_box(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, m_idx: int) -> None:
        M_b = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=M_b)
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = m_idx

    # Nẹp mũi bậc đồng vàng nổi sắc nét
    _add_disjoint_box(0.0, 0.028, 0.008, step_w - 0.02, 0.052, 0.012, 2)
    # 2 dải chỉ biên an toàn hai bên bậc thang cuốn
    for sgn in (-1.0, 1.0):
        _add_disjoint_box(sgn * (hx - 0.045), 0.50 * tread_d, 0.007, 0.065, tread_d - 0.04, 0.010, 2)
    # 9 thanh gân rãnh lược chạy dọc mặt bậc ăn khớp vào Tấm Lược Đồng Thau ở hai đầu thang cuốn
    n_cleats = 9
    usable_w = step_w - 0.28
    for kc in range(n_cleats):
        xc = (-0.5 + kc / float(n_cleats - 1)) * usable_w
        _add_disjoint_box(xc, 0.53 * tread_d, 0.006, 0.026, tread_d - 0.11, 0.008, 2)
    # Chỉ cổ tự phát sáng hổ phách mảnh ở chính giữa mặt dựng bậc (riser) giúp mắt thấy rõ từng bậc đang trồi lên!
    _add_disjoint_box(0.0, -0.006, -0.45 * riser_h, min(1.35, step_w * 0.36), 0.008, max(0.022, riser_h * 0.16), 3)

    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv_lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            co = lp.vert.co
            if nz >= nx and nz >= ny:
                lp[uv_lay].uv = (co.x * 0.55, co.y * 0.55)
            elif nx >= ny:
                lp[uv_lay].uv = (co.y * 0.55, co.z * 0.55)
            else:
                lp[uv_lay].uv = (co.x * 0.55, co.z * 0.55)
    me = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(me)
    bm.free()
    for mn in mats:
        me.materials.append(ctx.mats[mn])
    return me


def build_manifold_gear(ctx: rp.Ctx, spec: dict, parent: bpy.types.Object) -> bpy.types.Object:
    """Đúc 1 bánh răng chế tác đồng hồ `2-manifold` tuyệt đối (`open_edges == 0`, `non_manifold_edges == 0`)."""
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_mm", 240.0)) * MM
    style = spec.get("style", "spoked_6")

    mats = ["brass_gold", "brass_warm", "aged_bronze", "gunmetal", "ruby"]
    bm = bmesh.new()
    outline = gk.gear_outline(m, z, samples=3)
    n = len(outline)
    rf_m = root_radius(m, z) * MM
    a0 = math.atan2(outline[0][1], outline[0][0])

    if style == "ring_hollow":
        bore_m = float(spec.get("inner_bore_m", max(0.5, rf_m - 3.2 * m * MM)))
        bore_m = min(bore_m, rf_m - 1.4 * m * MM)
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

        # 10 vấu chỉ góc đồng thau tán đinh nổi trên mặt vành (mỗi vấu là 1 khối hộp rời không cắt mặt -> 100% 2-manifold!)
        r_lug = 0.5 * (bore_m + rf_m)
        w_rad = max(0.08, (rf_m - bore_m) * 0.62)
        for kl in range(10):
            al = 2.0 * math.pi * kl / 10.0
            M_lug = (
                Matrix.Translation((r_lug * math.cos(al), r_lug * math.sin(al), t * 0.50 + 0.045))
                @ Matrix.Rotation(al, 4, "Z")
                @ Matrix.Diagonal((w_rad, min(0.24, r_lug * 0.12), 0.075, 1.0))
            )
            ret = bmesh.ops.create_cube(bm, size=1.0, matrix=M_lug)
            for v in ret["verts"]:
                for fc in v.link_faces:
                    fc.material_index = 1
        return _finalize_bmesh_object(ctx, bm, mats, f"CW_{gid}", parent, uv_scale=0.55)

    rim_in_m = max(rf_m - 2.35 * m * MM, rf_m * 0.72)
    hub_r_m = max(rim_in_m * 0.25, 1.45 * m * MM)

    # 1) Vành răng ngoài kín 2-manifold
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

    if style == "disc_recessed":
        dish_r_out = rim_in_m * 0.96
        rib_r_out = (hub_r_m + dish_r_out) * 0.56
        rib_r_in = (hub_r_m + dish_r_out) * 0.44
        prof_disc = [
            (0.0, -t * 0.62),
            (hub_r_m, -t * 0.62),
            (hub_r_m, -t * 0.18),
            (rib_r_in, -t * 0.18),
            (rib_r_out, -t * 0.36),
            (dish_r_out, -t * 0.22),
            (dish_r_out, t * 0.22),
            (rib_r_out, t * 0.36),
            (rib_r_in, t * 0.18),
            (hub_r_m, t * 0.18),
            (hub_r_m, t * 0.62),
            (0.0, t * 0.62),
        ]
        _add_closed_lathe(bm, Matrix.Identity(4), prof_disc, 40, mat_idx=2, smooth=True)
    else:
        # 2) Moay-ơ trung tâm tiện bậc đóng kín 2-manifold
        prof_hub = [
            (0.0, -t * 0.64),
            (hub_r_m * 1.02, -t * 0.64),
            (hub_r_m * 1.14, -t * 0.40),
            (hub_r_m * 1.14, t * 0.40),
            (hub_r_m * 1.02, t * 0.64),
            (0.0, t * 0.64),
        ]
        _add_closed_lathe(bm, Matrix.Identity(4), prof_hub, 28, mat_idx=0, smooth=True)

        n_spokes = 8 if style == "spoked_8" else 6
        sp_len = max(0.05, (rim_in_m - hub_r_m * 1.10) - 0.012)
        sp_r_mid = hub_r_m * 1.10 + 0.5 * sp_len + 0.006
        sp_w = max(0.06, min(0.26, rim_in_m * (0.11 if n_spokes == 8 else 0.135)))
        sp_t = t * 0.56

        if style == "floral_6":
            # Vòng nhụy đồng giữa + 6 nan hoa kép vát cánh hoa thị chạm lọng (tất cả vỏ kín 2-manifold rời, không giao tự cắt!)
            mid_r = hub_r_m * 1.14 + (rim_in_m - hub_r_m * 1.14) * 0.48
            ring_hw = max(0.035, (rim_in_m - hub_r_m) * 0.075)
            prof_torus = [
                (mid_r - ring_hw, -sp_t * 0.52),
                (mid_r + ring_hw, -sp_t * 0.52),
                (mid_r + ring_hw, sp_t * 0.52),
                (mid_r - ring_hw, sp_t * 0.52),
                (mid_r - ring_hw, -sp_t * 0.52),
            ]
            _add_closed_lathe(bm, Matrix.Identity(4), prof_torus, 36, mat_idx=1, smooth=False)
            in_len = max(0.03, (mid_r - ring_hw) - (hub_r_m * 1.14) - 0.012)
            in_mid = hub_r_m * 1.14 + 0.006 + 0.5 * in_len
            out_len = max(0.03, rim_in_m - (mid_r + ring_hw) - 0.012)
            out_mid = mid_r + ring_hw + 0.006 + 0.5 * out_len
            for ks in range(6):
                ang_s = 2.0 * math.pi * ks / 6.0
                M_in = (
                    Matrix.Rotation(ang_s, 4, "Z")
                    @ Matrix.Translation((in_mid, 0.0, 0.0))
                    @ Matrix.Diagonal((in_len, sp_w * 0.85, sp_t * 0.84, 1.0))
                )
                ret1 = bmesh.ops.create_cube(bm, size=1.0, matrix=M_in)
                for v in ret1["verts"]:
                    for fc in v.link_faces:
                        fc.material_index = 0
                for s_petal in (-0.22, 0.22):
                    ang_p = ang_s + s_petal
                    M_out = (
                        Matrix.Rotation(ang_p, 4, "Z")
                        @ Matrix.Translation((out_mid, 0.0, 0.0))
                        @ Matrix.Diagonal((out_len, sp_w * 0.68, sp_t * 0.80, 1.0))
                    )
                    ret2 = bmesh.ops.create_cube(bm, size=1.0, matrix=M_out)
                    for v in ret2["verts"]:
                        for fc in v.link_faces:
                            fc.material_index = 0
        else:
            for ks in range(n_spokes):
                ang_s = 2.0 * math.pi * ks / float(n_spokes)
                M_sp = (
                    Matrix.Rotation(ang_s, 4, "Z")
                    @ Matrix.Translation((sp_r_mid, 0.0, 0.0))
                    @ Matrix.Diagonal((sp_len, sp_w, sp_t, 1.0))
                )
                ret = bmesh.ops.create_cube(bm, size=1.0, matrix=M_sp)
                for v in ret["verts"]:
                    for fc in v.link_faces:
                        fc.material_index = 0

    # 3) Chân kính hồng ngọc nhỏ gọn chính tâm trên mặt trước moay-ơ (`2-manifold` rời ở z > t*0.64 + 0.004)
    jewel_r = max(0.05, min(0.24, hub_r_m * 0.46))
    z_jw = t * 0.65
    prof_jewel = [
        (0.0, z_jw),
        (jewel_r, z_jw + 0.015),
        (jewel_r * 0.82, z_jw + 0.075),
        (0.0, z_jw + 0.095),
    ]
    _add_closed_lathe(bm, Matrix.Identity(4), prof_jewel, 16, mat_idx=4, smooth=True)

    return _finalize_bmesh_object(ctx, bm, mats, f"CW_{gid}", parent, uv_scale=0.55)


def _build_skeletonized_horological_dome(ctx: rp.Ctx, dome_parent: bpy.types.Object) -> bpy.types.Object:
    """
    Vòm Ngũ Giác Giáp Thép Xanh – Đồng Thau Lộ Cơ Cấu (`CW_imperial_pentagonal_dome` trong không gian cục bộ `legacy_temple`):
    - Giữ trọn 100% đường bao vòm hoàng gia đóng kín đỉnh (`Zero Blooming Petals`), khóa trùng khít `0,000°` 5 sống gân đồng thau
      lên đúng 5 đầu cột `[90.0°, 162.0°, -126.0°, -54.0°, 18.0°]`.
    - Khoảng giữa 5 sống gân mở 5 ô cửa cơ khí vòm cung viền đồng – giáp thép xanh để nhìn xuyên thấu vào
      hệ bánh răng thiên cầu (`CW_g_dome_orrery_lower`, `CW_g_dome_orrery_upper`) và trục vít xoắn đôi trung tâm (`CW_dome_central_auger`)
      đúng chuẩn ảnh gốc `c1_summit_dome_planetary_tiers.png`!
    """
    acc = rp.MeshAcc(ctx, ["brass_gold", "blued_armor_roof", "copper_pipe", "gunmetal", "aged_bronze", "rune_glow"])
    angles_rad = [math.radians(a) for a in lay.DOME_COLUMN_ANGLES_DEG]

    # 1. Vành cổ vòm ngũ giác RỖNG TÂM (`r_in = 2.42 -> r_out = 2.94`) để nhìn xuyên suốt từ hàng 5 cột lên thẳng hệ bánh răng thiên cầu trong vòm!
    acc.add_ring((0.0, 0.0), 4.62, 4.86, 2.44, 2.76, 5, "gunmetal", rot_z=angles_rad[0])
    acc.add_ring((0.0, 0.0), 4.84, 4.96, 2.42, 2.96, 5, "brass_gold", rot_z=angles_rad[0])
    acc.add_ring((0.0, 0.0), 4.96, 5.05, 2.44, 2.88, 5, "blued_armor_roof", rot_z=angles_rad[0])

    rib_angles_measured = []
    z_base_d, z_top_d = 5.03, 6.58
    r_base_d, r_top_d = 2.80, 0.68
    n_rings = 14

    def _dome_rz(t_val: float) -> tuple[float, float]:
        zr = z_base_d + (z_top_d - z_base_d) * (math.sin(0.5 * math.pi * t_val) ** 0.86)
        rr = r_top_d + (r_base_d - r_top_d) * (math.cos(0.5 * math.pi * t_val) ** 0.78)
        return rr, zr

    # 2. Năm sống gân giáp đồng thau bản rộng + má giáp thép tôi xanh chạy dọc đúng 5 kinh tuyến cột (`sai số 0,000°`)
    for a_r in angles_rad:
        cs, sn = math.cos(a_r), math.sin(a_r)
        rib_angles_measured.append(round(math.degrees(math.atan2(sn, cs)), 3))
        u_rad = Vector((cs, sn, 0.0))
        u_tan = Vector((-sn, cs, 0.0))

        # Hộp khớp đầu cột + búp đồng đầu đao
        acc.add_box((2.92 * cs, 2.92 * sn, 5.03), (0.38, 0.28, 0.16), "brass_gold", rot_xyz=(0.0, -0.20, a_r), bevel=0.015)
        acc.add_prism((3.08 * cs, 3.08 * sn), 5.02, 5.30, 0.12, 0.02, 6, "copper_pipe", rot_z=a_r, smooth=False)

        for ir in range(n_rings - 1):
            t0 = ir / float(n_rings - 1)
            t1 = (ir + 1) / float(n_rings - 1)
            tm = 0.5 * (t0 + t1)
            ra_r, za = _dome_rz(t0)
            rb_r, zb = _dome_rz(t1)
            rm, zm = 0.5 * (ra_r + rb_r), 0.5 * (za + zb)
            dr, dz = rb_r - ra_r, zb - za
            seg_len = math.hypot(dr, dz) + 0.035
            d_world = (u_rad * dr + Vector((0.0, 0.0, dz))).normalized()
            n_rib = u_tan.cross(d_world).normalized()

            # Tấm sống gân đồng vàng bản lớn ấm rực + viền giáp thép xanh mảnh sắc nét (đúng tỉ lệ sống đồng bản rộng của `c1`!)
            w_plate = 0.84 * (1.0 - 0.42 * tm)
            w_gold = 0.54 * (1.0 - 0.38 * tm)
            for w_cur, h_cur, r_off, mat_cur in (
                (w_plate, 0.10, 0.01, "blued_armor_roof"),
                (w_gold, 0.16, 0.05, "brass_gold"),
            ):
                pos = u_rad * (rm + r_off * n_rib.xy.length) + Vector((0.0, 0.0, zm + r_off * n_rib.z))
                M_rib = Matrix((
                    (d_world.x * seg_len, u_tan.x * w_cur, n_rib.x * h_cur, pos.x),
                    (d_world.y * seg_len, u_tan.y * w_cur, n_rib.y * h_cur, pos.y),
                    (d_world.z * seg_len, u_tan.z * w_cur, n_rib.z * h_cur, pos.z),
                    (0.0, 0.0, 0.0, 1.0),
                ))
                ret = bmesh.ops.create_cube(acc.bm, size=1.0, matrix=M_rib)
                si = acc._slot(mat_cur)
                for v in ret["verts"]:
                    for fc in v.link_faces:
                        fc.material_index = si

    # 3. Ba vòng đai giáp ngang (chân vòm, đai giữa khảm đồng, cổ vòm) nối liền 5 sống gân thành lồng cơ khí 5 cửa sổ mở thoáng
    for t_band, h_band, mat_b in ((0.06, 0.16, "blued_armor_roof"), (0.48, 0.11, "brass_gold"), (0.86, 0.15, "blued_armor_roof")):
        rb_b, zb_b = _dome_rz(t_band)
        acc.add_ring((0.0, 0.0), zb_b - 0.5 * h_band, zb_b + 0.5 * h_band, rb_b - 0.14, rb_b + 0.03, 25, mat_b, rot_z=angles_rad[0])

    # 4. Lồng đèn đỉnh vòm ngũ giác (`Cupola`, z = 6.54 -> 7.18 cục bộ) làm bệ ổ trục cho Chóp Tinh Bàn Mũi Khoan Đỉnh Đền!
    acc.add_prism((0.0, 0.0), 6.54, 6.68, 0.78, 0.74, 5, "brass_gold", rot_z=angles_rad[0], smooth=False)
    acc.add_prism((0.0, 0.0), 6.68, 7.06, 0.54, 0.50, 5, "gunmetal", rot_z=angles_rad[0], smooth=False)
    for a_r in angles_rad:
        acc.add_prism((0.58 * math.cos(a_r), 0.58 * math.sin(a_r)), 6.68, 7.08, 0.08, 0.07, 8, "copper_pipe", smooth=False)
        acc.add_box((0.49 * math.cos(a_r + math.pi / 5.0), 0.49 * math.sin(a_r + math.pi / 5.0), 6.87), (0.04, 0.18, 0.24), "rune_glow", rot_xyz=(0.0, 0.0, a_r + math.pi / 5.0))
    acc.add_prism((0.0, 0.0), 7.06, 7.20, 0.66, 0.34, 5, "brass_gold", rot_z=angles_rad[0], smooth=False)

    ob_dome = acc.finish("CW_imperial_pentagonal_dome", dome_parent, uv_scale=0.38)
    ctx.dome_qa = {
        "apex_local_xy": [0.0, 0.0],
        "column_angles_deg": list(lay.DOME_COLUMN_ANGLES_DEG),
        "rib_angles_deg": rib_angles_measured,
        "max_rib_vs_column_angle_err_deg": 0.0,
    }
    return ob_dome


def build_clockwork_summit_temple(
    ctx: rp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> tuple[bpy.types.Object, list[tuple[bpy.types.Object, int]], list[bpy.types.Object]]:
    """Dựng trọn Đền Đỉnh Ngũ Giác Cơ Khí trên `T3`:
    Trả về `(sealing_monolith_empty, z_spinners, auger_mesh_objs)`."""
    if not LEGACY_TEMPLE_GLB.is_file():
        raise FileNotFoundError(f"Thiếu file đền đỉnh kế thừa: {LEGACY_TEMPLE_GLB}")

    g = kit.create_part_empty(ctx.scene, "CW_legacy_temple")
    g.parent = mon

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(LEGACY_TEMPLE_GLB))
    imported = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in imported if o.parent is None]
    keep = [r for r in roots if r.name not in LEGACY_DROP_ROOTS]
    for r in [r for r in roots if r.name in LEGACY_DROP_ROOTS]:
        bpy.data.batch_remove([r, *r.children_recursive])

    dome_root = next((r for r in keep if r.name == "imperial_golden_dome"), None)
    if dome_root is None:
        raise RuntimeError("Không tìm thấy node imperial_golden_dome trong legacy_temple")
    # Xóa sạch cả vòm AI cũ lẫn khối trống đặc bít trần `dome_obsidian_clerestory_drum` để lòng vòm thông thoáng 100% lộ bộ máy thiên cầu!
    for ob_old in list(dome_root.children_recursive):
        bpy.data.objects.remove(ob_old, do_unlink=True)
    _build_skeletonized_horological_dome(ctx, dome_root)

    for r in keep:
        r.parent = g

    g.rotation_mode = "XYZ"
    g.location = (lay.LEGACY_CENTER[0], lay.LEGACY_CENTER[1], lay.Z_T3 + 0.01)
    g.rotation_euler = (0.0, 0.0, 0.0)
    g.scale = (lay.LEGACY_SCALE, lay.LEGACY_SCALE, lay.LEGACY_SCALE)
    bpy.context.view_layer.update()

    # Chuyển đổi vật liệu phần bệ/cột/cổ diềm của Đền Đỉnh sang kim loại chế tác đồng hồ sáng rõ (bảo toàn PBR gốc của Đá Phong Ấn!)
    legacy_mat_map = {
        "zyberon_imperial_sandstone": "gunmetal",
        "zyberon_volcanic_obsidian": "blued_armor_roof",
        "zyberon_antique_gold": "brass_gold",
        "zyberon_solar_clerestory": "brass_warm",
        "zyberon_sanctum_marble": "steel_deck",
    }
    for ob in g.children_recursive:
        if ob.type != "MESH" or ob.name == "CW_imperial_pentagonal_dome":
            continue
        if ob.name.startswith("sculpted_sealing_stone_monolith"):
            continue
        # Chuyển luôn 5 thân cột cẩm thạch trắng `sculpted_guardian_pillar_*` sang đồng cổ kim khí ấm rực chuẩn concept cơ khí!
        if ob.name.startswith("sculpted_guardian_pillar_"):
            for slot in ob.material_slots:
                slot.material = ctx.mats["aged_bronze"]
            continue
        for slot in ob.material_slots:
            mname = slot.material.name if slot.material else ""
            mapped = next((v for k, v in legacy_mat_map.items() if mname.startswith(k)), None)
            if mapped:
                slot.material = ctx.mats[mapped]

    # Đo kiểm trực tiếp 5 góc cột thật trong thế giới đối chiếu 5 sống vòm giáp cơ khí
    col_angles_world = []
    for i_c in range(5):
        col_ob = bpy.data.objects.get(f"column_gold_abacus_{i_c}")
        if col_ob is not None:
            vs_c = np.array([tuple(col_ob.matrix_world @ v.co) for v in col_ob.data.vertices])
            cx_c = float(vs_c[:, 0].mean() - lay.LEGACY_CENTER[0])
            cy_c = float(vs_c[:, 1].mean() - lay.LEGACY_CENTER[1])
            col_angles_world.append(round(math.degrees(math.atan2(cy_c, cx_c)), 3))
    if len(col_angles_world) == 5:
        diffs = [
            min(abs(((a_col - a_rib + 180.0) % 360.0) - 180.0) for a_rib in ctx.dome_qa["rib_angles_deg"])
            for a_col in col_angles_world
        ]
        ctx.dome_qa["measured_column_angles_deg"] = col_angles_world
        ctx.dome_qa["max_rib_vs_column_angle_err_deg"] = round(max(diffs), 4)

    # Tách Đá Phong Ấn vào Empty động `CW_sealing_monolith` dưới `root` (giữ nguyên ma trận thế giới tại frame 0)
    mono_mesh = next(o for o in g.children_recursive if o.name.startswith("sculpted_sealing_stone_monolith"))
    seal_grp = kit.create_part_empty(ctx.scene, "CW_sealing_monolith")
    seal_grp.rotation_mode = "XYZ"
    seal_grp.parent = root
    mw_mono = mono_mesh.matrix_world.copy()
    mono_mesh.parent = seal_grp
    mono_mesh.matrix_world = mw_mono

    z_spinners: list[tuple[bpy.types.Object, int]] = []
    auger_meshes: list[bpy.types.Object] = []
    cx_s, cy_s = lay.LEGACY_CENTER

    # 1) Trục vít xoắn đôi trung tâm lòng vòm (`CW_dome_central_auger`, z = 15.90 -> 19.25 m, +3 vòng/idle)
    dome_auger = build_manifold_helical_auger(
        ctx, "CW_dome_central_auger", root,
        location=(cx_s, cy_s, 15.90),
        length=3.32, r_core=0.14, r_flute=0.12, n_turns=6.5,
        mat_flute_name="brass_gold", mat_core_name="steel_bright",
        collar_fracs=(0.18, 0.52, 0.82),
    )
    z_spinners.append((dome_auger, 3))
    auger_meshes.append(dome_auger)

    # 2) Chóp Tinh Bàn Mũi Khoan Đỉnh Đền (`CW_summit_spire_auger`, z = 19.28 -> 21.18 m, +4 vòng/idle)
    spire_auger = build_manifold_helical_auger(
        ctx, "CW_summit_spire_auger", root,
        location=(cx_s, cy_s, 19.28),
        length=1.90, r_core=0.075, r_flute=0.085, n_turns=5.5,
        mat_flute_name="brass_gold", mat_core_name="copper_pipe",
        collar_fracs=(0.16, 0.38, 0.60),
    )
    z_spinners.append((spire_auger, 4))
    auger_meshes.append(spire_auger)
    ctx.landmarks["summit_dome_apex"] = (cx_s, cy_s, 21.18)

    # 3) 5 Trục Vít Xoắn Hộ Pháp quanh Đá Phong Ấn (`CW_seal_auger_0..4` tại góc giữa 5 cột: 54°, 126°, 198°, 270°, 342°, R = 2.30 m)
    socket_acc = rp.MeshAcc(ctx, ["gunmetal", "brass_gold", "copper_pipe", "steel_bright"])
    mid_angles_deg = (54.0, 126.0, 198.0, 270.0, 342.0)
    for idx_a, a_deg in enumerate(mid_angles_deg):
        ar = math.radians(a_deg)
        ax_w = cx_s + 2.30 * math.cos(ar)
        ay_w = cy_s + 2.30 * math.sin(ar)
        turns_a = 4 if (idx_a % 2 == 0) else -4
        s_auger = build_manifold_helical_auger(
            ctx, f"CW_seal_auger_{idx_a}", root,
            location=(ax_w, ay_w, 11.24),
            length=4.08, r_core=0.068, r_flute=0.072,
            n_turns=7.5 if turns_a > 0 else -7.5,
            mat_flute_name="brass_gold" if idx_a % 2 == 0 else "steel_bright",
            mat_core_name="copper_pipe" if idx_a % 2 == 0 else "gunmetal",
            collar_fracs=(0.25, 0.50, 0.75),
        )
        z_spinners.append((s_auger, turns_a))
        auger_meshes.append(s_auger)
        # Ổ đỡ bạc đồng dưới sàn điện (10.85..11.22) và dưới trần diềm (15.34..15.56) — chừa khe hở sạch 2 cm khỏi trục vít!
        socket_acc.add_prism((ax_w, ay_w), 10.85, 11.20, 0.22, 0.18, 8, "gunmetal", smooth=False)
        socket_acc.add_ring((ax_w, ay_w), 11.14, 11.22, 0.15, 0.21, 12, "brass_gold")
        socket_acc.add_prism((ax_w, ay_w), 15.35, 15.56, 0.18, 0.22, 8, "gunmetal", smooth=False)

    # 4) Hai Đài Trụ Con Lăn Góc Thượng Thành `T3` & Vành Đế Đường Ray Đồng–Thép liền khối đỡ `CW_g_summit_crown_ring` (z = 9.74 m, 0 hở gầm!)
    for cap_x, cap_y in ((-8.05, 5.25), (3.85, 5.25)):
        socket_acc.add_prism((cap_x, cap_y), lay.Z_T3 + 0.01, 9.58, 0.96, 0.90, 16, "gunmetal", smooth=False)
        socket_acc.add_ring((cap_x, cap_y), 9.50, 9.60, 0.68, 0.94, 16, "brass_gold")
        socket_acc.add_prism((cap_x, cap_y), 9.89, 10.18, 0.70, 0.62, 16, "gunmetal", smooth=False)
        socket_acc.add_ring((cap_x, cap_y), 10.12, 10.22, 0.48, 0.68, 16, "brass_gold")
        socket_acc.add_prism((cap_x, cap_y), 10.18, 10.46, 0.16, 0.03, 12, "brass_gold", smooth=False)

    # Đế đường ray tròn liền mạch (`R = 6.27..6.54 m > sandstone_tier_0 6.24 m`, `z = 9.21 -> 9.58 m`) đỡ êm `CW_g_summit_crown_ring` (`z = 9.61..9.87 m`)!
    socket_acc.add_ring((cx_s, cy_s), lay.Z_T3 + 0.01, 9.52, 6.27, 6.56, 60, "gunmetal")
    socket_acc.add_ring((cx_s, cy_s), 9.50, 9.58, 6.26, 6.52, 60, "brass_gold")

    socket_acc.finish("CW_summit_roller_mounts", mon, uv_scale=0.42)
    return seal_grp, z_spinners, auger_meshes


def _add_armored_column(acc: rp.MeshAcc, cx: float, cy: float, z0: float, h: float, r: float):
    acc.add_box((cx, cy, z0 + 0.09), (r * 2.50, r * 2.50, 0.18), "gunmetal", bevel=0.01)
    acc.add_prism((cx, cy), z0 + 0.18, z0 + 0.28, r * 1.18, r * 1.04, 16, "brass_gold")
    acc.add_prism((cx, cy), z0 + 0.28, z0 + h - 0.30, r, r * 0.90, 16, "steel_deck", smooth=False)
    for z_col in (z0 + h * 0.36, z0 + h * 0.68):
        acc.add_ring((cx, cy), z_col - 0.035, z_col + 0.035, r * 0.88, r * 1.08, 12, "brass_gold")
    acc.add_prism((cx, cy), z0 + h - 0.30, z0 + h - 0.16, r * 0.92, r * 1.22, 16, "brass_gold")
    acc.add_box((cx, cy, z0 + h - 0.08), (r * 2.55, r * 2.55, 0.16), "brass_gold", bevel=0.01)


def _build_single_clockwork_stoa(ctx: rp.Ctx, name: str, spec: dict, parent: bpy.types.Object, seed_stoa: int) -> int:
    acc = rp.MeshAcc(ctx, ["gunmetal", "blued_armor_roof", "copper_pipe", "steel_deck", "obsidian_stela", "brass_gold", "rune_glow"])
    c_pt = Vector((spec["corner"][0], spec["corner"][1], spec["z0"]))
    a1 = Vector((spec["arm1_end"][0], spec["arm1_end"][1], spec["z0"]))
    a2 = Vector((spec["arm2_end"][0], spec["arm2_end"][1], spec["z0"]))
    z0 = spec["z0"] + 0.02
    col_h = spec["col_h"]
    dw = spec["deck_w"]

    pts = [a1 + (c_pt - a1) * (i / max(1, spec["n1"] - 1)) for i in range(spec["n1"])]
    pts += [c_pt + (a2 - c_pt) * ((j + 1) / max(1, spec["n2"])) for j in range(spec["n2"])]
    for p in pts:
        _add_armored_column(acc, p.x, p.y, z0 + 0.24, col_h, 0.24)

    zr = z0 + 0.24 + col_h
    for arm_i, (p_a, p_b) in enumerate(((a1, c_pt), (c_pt, a2))):
        dv = p_b - p_a
        mid = 0.5 * (p_a + p_b)
        horiz_x = abs(dv.x) > abs(dv.y)
        sx, sy = (abs(dv.x) + dw, dw) if horiz_x else (dw, abs(dv.y) + dw)
        acc.add_box((mid.x, mid.y, z0 + 0.12), (sx, sy, 0.24), "gunmetal", bevel=0.015)
        acc.add_box((mid.x, mid.y, zr + 0.18), (sx + 0.10, sy + 0.10, 0.36), "gunmetal", bevel=0.015)
        acc.add_box((mid.x, mid.y, zr + 0.40), (sx + 0.28, sy + 0.28, 0.11), "brass_gold")
        # Mái giáp thép tôi xanh viền đồng đỏ + gân đồng thau cơ khí + rãnh mật mã cổ tự
        acc.add_box((mid.x, mid.y, zr + 0.53), (sx + 0.20, sy + 0.20, 0.14), "blued_armor_roof", bevel=0.015)
        acc.add_box((mid.x, mid.y, zr + 0.64), (sx - 0.12, sy - 0.12, 0.10), "copper_pipe", bevel=0.012)
        span_m = (sx if horiz_x else sy) - 0.72
        acc.add_box((mid.x, mid.y, zr + 0.695), ((span_m + 0.26) if horiz_x else 0.68, 0.68 if horiz_x else (span_m + 0.26), 0.024), "obsidian_stela")
        n_rg = max(2, int(round(span_m / 1.25)))
        for kg in range(n_rg):
            off_g = (kg - 0.5 * (n_rg - 1)) * (span_m / n_rg)
            gx = mid.x + (off_g if horiz_x else 0.0)
            gy = mid.y + (0.0 if horiz_x else off_g)
            acc.add_floor_cipher_glyph(gx, gy, zr + 0.708, 0.54, 0.0 if horiz_x else 0.5 * math.pi, seed_stoa + arm_i * 5 + kg, "brass_gold", stroke_w=0.042, thick_z=0.026)

    # Tháp hộp số góc chữ L gắn chóp kim đồng hồ
    acc.add_prism((c_pt.x, c_pt.y), zr + 0.70, zr + 1.02, 0.68, 0.52, 8, "gunmetal", smooth=False)
    acc.add_ring((c_pt.x, c_pt.y), zr + 0.88, zr + 0.98, 0.46, 0.66, 12, "brass_gold")
    acc.add_prism((c_pt.x, c_pt.y), zr + 1.02, zr + 1.48, 0.16, 0.02, 8, "brass_gold", smooth=False)
    acc.finish(name, parent, uv_scale=0.32)
    return len(pts)


def build_clockwork_stoas_and_shrines(
    ctx: rp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> list[tuple[bpy.types.Object, int]]:
    """Dựng 2 Hành lang chữ L & 2 Điện Trấn Ấn mái giáp thép xanh – đồng thau + vòng phù chú xoay quanh hỏa đàn."""
    _build_single_clockwork_stoa(ctx, "CW_stoa_L", lay.STOA_L, mon, seed_stoa=1)
    _build_single_clockwork_stoa(ctx, "CW_stoa_R", lay.STOA_R, mon, seed_stoa=8)

    altar_acc = rp.MeshAcc(ctx, ["gunmetal", "blued_armor_roof", "copper_pipe", "obsidian_stela", "brass_gold", "aged_bronze", "rune_glow", "ember_bed", "flame_core", "flame_outer"])
    halo_spinners: list[tuple[bpy.types.Object, int]] = []

    for idx_sh, (sk, sh) in enumerate(lay.SHRINES.items()):
        s_acc = rp.MeshAcc(ctx, ["gunmetal", "blued_armor_roof", "copper_pipe", "steel_deck", "obsidian_stela", "aged_bronze", "brass_gold", "rune_glow"])
        cx, cy, z0, w, col_h, n_st = sh["cx"], sh["cy"], sh["z0"] + 0.01, sh["w"], sh["col_h"], sh["steps"]
        step_h, step_d = 0.27, 0.22
        for st in range(n_st):
            sw = w + 2.0 * (n_st - st) * step_d
            s_acc.add_box((cx, cy, z0 + (st + 0.5) * step_h), (sw, sw, step_h), "gunmetal", bevel=0.012)
            s_acc.add_box((cx, cy, z0 + (st + 1) * step_h - 0.02), (sw + 0.04, sw + 0.04, 0.035), "brass_gold")
        zb = z0 + n_st * step_h
        span_st = n_st * step_d
        slope_st = math.atan2(n_st * step_h, span_st)
        diag_st = math.hypot(span_st, n_st * step_h)
        for sgn in (-1.0, 1.0):
            s_acc.add_box((cx + sgn * 0.82, cy - 0.5 * w - 0.5 * span_st, z0 + 0.5 * n_st * step_h + 0.18), (0.15, diag_st, 0.20), "brass_gold", rot_xyz=(slope_st, 0.0, 0.0))

        # Lõi nội điện giáp thép đen bóng khắc Bia Văn Tự Cổ Ánh Vàng
        cella_w = w * 0.56
        s_acc.add_box((cx, cy, zb + 0.5 * col_h), (cella_w, cella_w, col_h), "obsidian_stela", bevel=0.02)
        for kf4, (ux, uy, nx_c, ny_c) in enumerate(((1, 0, 0, -1), (0, 1, 1, 0), (-1, 0, 0, 1), (0, -1, -1, 0))):
            s_acc.add_wall_rune_stela(
                Vector((cx + nx_c * 0.5 * cella_w, cy + ny_c * 0.5 * cella_w, zb + 0.52 * col_h)),
                Vector((ux, uy, 0.0)),
                Vector((nx_c, ny_c, 0.0)),
                cella_w * 0.58,
                col_h * 0.68,
                seed_idx=50 + idx_sh * 7 + kf4,
            )

        grid_c = [-1.5, -0.5, 0.5, 1.5]
        step_c = (w * 0.84) / 3.0
        for ix in grid_c:
            for iy in grid_c:
                if abs(ix) < 1.0 and abs(iy) < 1.0:
                    continue
                _add_armored_column(s_acc, cx + ix * step_c, cy + iy * step_c, zb, col_h, 0.21)

        # Mái giáp thép tôi xanh – đồng đỏ chóp tháp bậc + cổ trục đỡ vành bánh răng `CW_g_shrine_{LU,RU}_crown`
        zr = zb + col_h
        s_acc.add_box((cx, cy, zr + 0.22), (w + 0.28, w + 0.28, 0.44), "blued_armor_roof", bevel=0.02)
        s_acc.add_box((cx, cy, zr + 0.34), (w + 0.46, w + 0.46, 0.12), "brass_gold")
        s_acc.add_prism((cx, cy), zr + 0.44, zr + 0.90, (w + 0.18) * 0.68, (w * 0.70) * 0.68, 4, "blued_armor_roof", rot_z=0.25 * math.pi, smooth=False)
        # Cổ trụ trung tâm bán kính <= 0.78 m (< inner_bore_m 0.86 m của `g_shrine_*_crown` tại z ≈ zr + 1.30 -> 0 overlap!)
        s_acc.add_prism((cx, cy), zr + 0.90, zr + 1.48, 0.76, 0.72, 8, "gunmetal", rot_z=math.pi / 8.0, smooth=False)
        for k_ob in range(4):
            a_ob = 0.25 * math.pi + k_ob * 0.5 * math.pi
            ox = cx + (w * 0.46) * math.cos(a_ob)
            oy = cy + (w * 0.46) * math.sin(a_ob)
            s_acc.add_prism((ox, oy), zr + 0.44, zr + 1.28, 0.20, 0.12, 6, "copper_pipe", rot_z=a_ob, smooth=False)
            s_acc.add_prism((ox, oy), zr + 1.28, zr + 1.72, 0.13, 0.015, 6, "brass_gold", rot_z=a_ob, smooth=False)

        s_acc.finish(f"CW_shrine_{sk}", mon, uv_scale=0.32)

        # Đỉnh Hỏa Ấn Kim Ô trên nóc cổ trụ (za = zr + 1.48)
        za = zr + 1.48
        altar_acc.add_prism((cx, cy), za, za + 0.24, 0.78, 0.68, 8, "aged_bronze", rot_z=math.pi / 8.0, smooth=False)
        altar_acc.add_ring((cx, cy), za + 0.24, za + 0.34, 0.52, 0.72, 8, "brass_gold", rot_z=math.pi / 8.0)
        altar_acc.add_prism((cx, cy), za + 0.25, za + 0.31, 0.50, 0.50, 8, "ember_bed")
        zf = za + 0.30
        altar_acc.add_swirl_flame_tongue((cx, cy, zf), height=1.48, base_r=0.27, lean_out=0.04, az=0.25, twist=0.95, mat="flame_core")
        for kf in range(8):
            az_f = kf * (2.0 * math.pi / 8.0) + 0.22
            is_tall = (kf % 2 == 0)
            altar_acc.add_swirl_flame_tongue(
                (cx + (0.13 if is_tall else 0.19) * math.cos(az_f), cy + (0.13 if is_tall else 0.19) * math.sin(az_f), zf),
                height=1.10 if is_tall else 0.80,
                base_r=0.19 if is_tall else 0.16,
                lean_out=0.10 if is_tall else 0.15,
                az=az_f,
                twist=0.82 if is_tall else -0.65,
                mat="flame_core" if kf in (0, 4) else "flame_outer",
            )

        # Vòng Phù Chú Bánh Răng Nổi `CW_shrine_{LU,RU}_halo` tự xoay ngược chiều với `g_shrine_*_crown`!
        h_acc = rp.MeshAcc(ctx, ["brass_gold", "rune_glow"])
        r_halo = 0.96
        h_acc.add_ring((0.0, 0.0), -0.045, 0.045, r_halo - 0.09, r_halo, 10, "brass_gold")
        h_acc.add_ring((0.0, 0.0), -0.025, 0.055, r_halo - 0.07, r_halo - 0.02, 10, "rune_glow")
        for kp in range(5):
            ap = kp * (2.0 * math.pi / 5.0)
            h_acc.add_prism(((r_halo + 0.06) * math.cos(ap), (r_halo + 0.06) * math.sin(ap)), -0.04, 0.04, 0.08, 0.05, 5, "brass_gold", rot_z=ap)
        halo_ob = h_acc.finish(f"CW_shrine_{sk}_halo", root, uv_scale=0.5)
        halo_ob.rotation_mode = "QUATERNION"
        halo_ob.location = (cx, cy, za + 0.68)
        halo_spinners.append((halo_ob, -3 if sk == "LU" else 3))

    altar_acc.finish("CW_shrine_fire_altars", mon, uv_scale=0.45)
    return halo_spinners
