r"""
Thượng tầng & Địa hình Cơ khí hóa Đồng bộ cho House E2 Nam Bộ (`_nambo_clockwork_superstructures.py`):
- Bám sát 1:1 ảnh Concept `concept_house_e2_nambo_wild_cavern_clockwork_hero.jpg`:
  1) **Vách Hang & 5 Đỉnh Núi Giáp Đa Diện Phẳng Cắt Mặt Chẻ Địa Chất Tán Đinh (`CW_armored_karst_cliffs`, `CW_armored_cliff_plates`, `CW_armored_karst_peak_0..4`):**
     - Lõi khối vách hang `CW_armored_karst_cliffs` đúc kín `2-manifold` (`open_edges == 0`, `non_manifold_edges == 0`), khoét chính xác:
       + Lòng Hang Đá Lớn sâu ấm + hốc đại bánh răng vách trái Đại Thụ (`(-9,95; -5,15; 7,35)`),
       + **Giếng Trời Xiên `~35,3°`** theo chiều nắng (`SKYLIGHT_CEIL_PT -> SKYLIGHT_RIM_PT`, `0` tròn, `0` thẳng đứng!) kèm mỏm răng giáp kim khí `CW_skylight_armor_crags` (`2-manifold`) neo chặt vào lòng giếng bằng raycast!
     - Toàn bộ mặt ngoài vách trái, trán vòm cửa hang, vách phải & hậu cảnh được ốp kín 100% bằng hệ **Khối Đá Giáp Đa Diện Phẳng Cắt Mặt Chẻ (`Planar Half-Space Cleaved Polyhedral Armor Boulders` — ngũ giác, lục giác thuôn, kim cương, hình thang phẳng sắc cạnh)** trong `CW_armored_cliff_plates`, có gờ khe ghép thép sẫm mảnh và hàng đinh tán đồng cổ chìm tinh tế chạy song song sát mọi cạnh đa giác!
     - **5 Cụm Núi Giáp Sống Dao & Vát Đỉnh Nghiêng (`CW_armored_karst_peak_0..4` kín `2-manifold`)**: Đúc bằng phép cắt nửa không gian phẳng chính xác (`bisect_plane` `2-manifold`) tạo các đỉnh núi sống dao nhọn cạnh & chóp vát nghiêng đón nắng (`0` nắp bàn ngang đen trên đỉnh, `0` chóp nón nhọn tròn, `0` sọc rạp xiếc!), chia tấm giáp dọc có đinh tán song song mép khớp 1:1 với 3 ảnh cắt tham chiếu!
  2) **Lòng Hang Đá Lớn Ánh Vàng Ấm & 14 Mũi Khoan Vít Xoắn Đôi Thạch Nhũ (`CW_ceiling_auger_0..13` `2-manifold`):**
     - Sàn đồng phay mịn ấm (`CW_cave_brass_floor` `2-manifold`), thềm đá-đồng trú ẩn chắn gió tự nhiên (`CW_cave_shelter_ledge` `2-manifold`, chống spoil L4 `0` nhà gỗ / `0` nhân vật), 4 trụ đồng cơ khí đỡ vòm & bánh răng vách (`CW_cave_pillars_and_arches`), và 5 chùm tia nắng vàng chiếu xiên `~35,3°` (`CW_cave_sunbeams`).
     - 14 Mũi khoan vít xoắn đôi hình nón (`2-flute tapered double-helix auger` `2-manifold`) neo sâu bầu chân `+0,26 m` vào vòm trần đặc dày `>= 1,25 m` bằng kiểm tra raycast kép `+Z / -Z` (`floating_augers == []`, `top_exposed_augers == []`).
  3) **Thảm Thực Vật Rừng Nhiệt Đới Nam Bộ Xanh Tươi Tương Phản Kim Khí.**
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import singularity_nam_bo_forest_real_layout as lay
import singularity_nam_bo_forest_real_parts as rp

PARTS_DIR = Path(r"E:\Akunarch\projects\singularity-nam-bo-forest\parts")


def cw_ground_height(x: float, y: float) -> float:
    """Cao độ mặt sàn bờ thép/đồng trên hộp bệ cơ khí E2 (khớp khít mặt cắt khay suối & gờ hộp bệ)."""
    sdf = lay.stream_channel_sdf(x, y)
    und = 0.045 * math.sin(0.32 * x + 0.25 * y) + 0.030 * math.cos(0.55 * x - 0.42 * y)
    if sdf < 0.0:
        t_d = float(np.clip(-sdf / 1.15, 0.0, 1.0))
        t_d = t_d * t_d * (3.0 - 2.0 * t_d)
        step_t = float(np.clip((y - 1.35) / 1.00, 0.0, 1.0))
        step_t = step_t * step_t * (3.0 - 2.0 * step_t)
        bed_z = -0.64 * (1.0 - step_t) + 0.56 * step_t
        lip_z = 0.22 * (1.0 - step_t) + 1.10 * step_t
        return float(lip_z * (1.0 - t_d) + (bed_z + 0.02 * und) * t_d)

    t_b = float(np.clip(sdf / 2.0, 0.0, 1.0))
    t_b = t_b * t_b * (3.0 - 2.0 * t_b)
    step_y = float(np.clip((y + 4.0) / 12.0, 0.0, 1.0))
    right_shelf = 0.45 * float(np.clip((x - 11.5) / 7.5, 0.0, 1.0)) * float(np.clip((y + 1.5) / 5.5, 0.0, 1.0))
    d_tree = math.hypot(x - lay.DAU_RAI_XY[0], y - lay.DAU_RAI_XY[1])
    tree_mound = 0.38 * math.exp(-((d_tree / 4.2) ** 2))
    return float(0.26 + 0.72 * t_b + 0.42 * step_y + right_shelf + tree_mound + und)


def _bm_to_obj(
    scene: bpy.types.Scene,
    name: str,
    bm: bmesh.types.BMesh,
    parent: bpy.types.Object,
    mats: list[bpy.types.Material],
    smooth: bool = True,
) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_mesh")
    for m in mats:
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "XYZ"
    ob.parent = parent
    scene.collection.objects.link(ob)
    return ob


def _uv_box(bm: bmesh.types.BMesh, scale: float = 0.25) -> None:
    uv_lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_lay].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                lp[uv_lay].uv = (co.y * scale, co.z * scale)
            else:
                lp[uv_lay].uv = (co.x * scale, co.z * scale)


# ==============================================================================
# ĐỘNG CƠ ĐÚC ĐA DIỆN PHẲNG CẮT NỬA KHÔNG GIAN (`PLANAR HALF-SPACE POLYHEDRA`)
# KÈM GỜ GHÉP THÉP MẢNH & ĐINH TÁN SONG SONG MỌI CẠNH N-GIÁC (`2-MANIFOLD` 100%)
# ==============================================================================
# Quy ước `material_index`:
#   0: gunmetal_armor  (mặt giáp xám thép sẫm khuất sáng)
#   1: pewter_armor    (mặt giáp đồng-thiếc trung gian)
#   2: bronze_armor    (mặt giáp đồng-thiếc sáng đón nắng ấm)
#   3: seam_iron       (gờ khe nẹp ghép tấm thép sẫm)
#   4: rivet_bronze    (mũ đinh tán đồng sắt cổ tinh tế dọc mép tấm giáp)


def _pick_mountain_panel_mat(normal: Vector, tone_bias: int = 0) -> int:
    """Phân tách tương phản 2 sắc sườn núi hậu cảnh đúng 1:1 ảnh gốc:
    - Sườn nghiêng sang trái (`normal.x < 0.05`): xám thép đá phiến trầm (`0: gunmetal_armor`).
    - Sườn trung gian / hơi chếch (`0.05 <= normal.x < 0.26`): đồng thiếc trầm (`1: pewter_armor`).
    - Sườn nghiêng sang phải đón nắng (`normal.x >= 0.26`): đồng thiếc sáng ấm (`2: bronze_armor`)."""
    if normal.x >= 0.24:
        return 2
    if normal.x >= 0.04:
        return 1 if (tone_bias % 2 == 0) else 2
    return 0


def _pick_cliff_panel_mat(normal: Vector, tone_bias: int = 0) -> int:
    """Phối sắc độ thép dầu trầm & đồng cổ sâu cho Vách Hang & Vòm Trán Hang (để ánh vàng lòng hang, bánh răng và tán cây xanh nổi bật đúng ảnh Concept!):
    - `0: cliff_gunmetal` (thép xám đen chủ đạo trên vách & trán vòm hang)
    - `1: cliff_dark_bronze` (đồng hun sẫm trung gian)
    - `2: cliff_warm_bronze` (mảng đồng cổ ấm bắt nắng điểm xuyết ở các diện vát nghiêng sang phải)."""
    if normal.x > 0.36 and normal.z > -0.25:
        return 2 if (tone_bias % 2 == 0) else 1
    if normal.x > 0.06 or (tone_bias % 3 == 2 and normal.z < 0.15):
        return 1
    return 0


def _add_seam_beam_closed(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    out_nrm: Vector,
    width: float = 0.056,
    height: float = 0.022,
    mat_idx: int = 3,
) -> None:
    d = p1 - p0
    ln = d.length
    if ln < 0.16:
        return
    t = d / ln
    n = out_nrm.normalized()
    s = t.cross(n)
    if s.length < 1e-4:
        ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        s = t.cross(ref)
    s.normalize()
    hw = 0.5 * width
    c_off = [(-hw, -0.020), (+hw, -0.020), (+hw, +height), (-hw, +height)]
    ra = [bm.verts.new(p0 + s * cx + n * cz) for cx, cz in c_off]
    rb = [bm.verts.new(p1 + s * cx + n * cz) for cx, cz in c_off]
    for q in (
        (ra[3], ra[2], ra[1], ra[0]),
        (rb[0], rb[1], rb[2], rb[3]),
        (ra[0], ra[1], rb[1], rb[0]),
        (ra[1], ra[2], rb[2], rb[1]),
        (ra[2], ra[3], rb[3], rb[2]),
        (ra[3], ra[0], rb[0], rb[3]),
    ):
        f = bm.faces.new(q)
        f.material_index = mat_idx


def _add_rivet_stud_closed(
    bm: bmesh.types.BMesh,
    pos: Vector,
    out_nrm: Vector,
    radius: float = 0.046,
    height: float = 0.030,
    mat_idx: int = 4,
) -> None:
    n = out_nrm.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    t1 = n.cross(ref).normalized()
    t2 = n.cross(t1).normalized()
    n_s = 6
    r_base = [
        bm.verts.new(pos - n * 0.014 + (t1 * math.cos(math.tau * k / n_s) + t2 * math.sin(math.tau * k / n_s)) * radius)
        for k in range(n_s)
    ]
    r_crown = [
        bm.verts.new(pos + n * (height * 0.68) + (t1 * math.cos(math.tau * k / n_s) + t2 * math.sin(math.tau * k / n_s)) * (radius * 0.55))
        for k in range(n_s)
    ]
    v_bot = bm.verts.new(pos - n * 0.018)
    v_top = bm.verts.new(pos + n * height)
    for k in range(n_s):
        k2 = (k + 1) % n_s
        f1 = bm.faces.new((r_base[k], r_base[k2], r_crown[k2], r_crown[k]))
        f2 = bm.faces.new((r_base[k2], r_base[k], v_bot))
        f3 = bm.faces.new((r_crown[k], r_crown[k2], v_top))
        f1.material_index = f2.material_index = f3.material_index = mat_idx


def _decorate_ngon_seams_and_rivets(
    bm_decor: bmesh.types.BMesh,
    poly_pts: list[Vector],
    out_nrm: Vector,
    rivet_radius: float = 0.046,
    rivet_spacing: float = 0.56,
    inset_m: float = 0.17,
    seam_width: float = 0.056,
    subdivide_wide_m: float = 0.0,
) -> None:
    """Viền gờ nẹp mảnh quanh toàn bộ N cạnh của một mặt đa giác phẳng bất kỳ (tam giác, tứ giác, ngũ giác, lục giác)
    và đóng hàng đinh tán chạy song song bên trong từng cạnh (kèm đường ghép chia đôi tấm lớn nếu `subdivide_wide_m > 0`)!"""
    m = len(poly_pts)
    if m < 3:
        return
    nrm = out_nrm.normalized()
    if nrm.z < -0.68:
        return

    center = sum(poly_pts, Vector((0.0, 0.0, 0.0))) / float(m)
    perim = sum((poly_pts[(k + 1) % m] - poly_pts[k]).length for k in range(m))
    if perim < 1.85:
        return

    # 1) Viền gờ nẹp thép mảnh quanh chu vi đa giác
    for k in range(m):
        _add_seam_beam_closed(bm_decor, poly_pts[k], poly_pts[(k + 1) % m], nrm, width=seam_width, height=0.022, mat_idx=3)

    # 2) Lùi từng cạnh song song vào trong một khoảng `inset_m` để hàng đinh tán luôn thẳng hàng song song sát mép tấm giáp!
    in_pts: list[Vector] = []
    for k in range(m):
        p_prev = poly_pts[(k - 1) % m]
        p_curr = poly_pts[k]
        p_next = poly_pts[(k + 1) % m]
        e1 = (p_curr - p_prev)
        e2 = (p_next - p_curr)
        if e1.length < 1e-4 or e2.length < 1e-4:
            in_pts.append(p_curr.lerp(center, 0.15))
            continue
        n1_in = nrm.cross(e1.normalized()).normalized()
        n2_in = nrm.cross(e2.normalized()).normalized()
        if (center - p_curr).dot(n1_in) < 0.0:
            n1_in = -n1_in
        if (center - p_curr).dot(n2_in) < 0.0:
            n2_in = -n2_in
        bis = n1_in + n2_in
        if bis.length < 0.25:
            off_v = (center - p_curr).normalized() * inset_m
        else:
            bis.normalize()
            cos_half = max(0.42, bis.dot(n1_in))
            off_v = bis * min(inset_m / cos_half, (center - p_curr).length * 0.42)
        in_pts.append(p_curr + off_v)

    placed_pts: list[Vector] = []

    def _place_rivet_row(a: Vector, b: Vector) -> None:
        seg_len = (b - a).length
        if seg_len < 0.30:
            return
        n_riv = max(2, min(11, int(round(seg_len / rivet_spacing)) + 1))
        for ri in range(n_riv):
            u = ri / float(n_riv - 1)
            rp_pt = a.lerp(b, u)
            if any((rp_pt - old).length < rivet_radius * 2.3 for old in placed_pts):
                continue
            placed_pts.append(rp_pt)
            _add_rivet_stud_closed(bm_decor, rp_pt, nrm, radius=rivet_radius, height=rivet_radius * 0.65, mat_idx=4)

    for k in range(m):
        _place_rivet_row(in_pts[k], in_pts[(k + 1) % m])

    # 3) Nếu tấm giáp núi rộng (`subdivide_wide_m > 0`), kẻ thêm 1 đường ghép tấm dọc/ngang kèm 2 hàng đinh tán song song hai bên khe ghép!
    if subdivide_wide_m > 0.0 and m >= 4:
        longest_idx = max(range(m), key=lambda k: (poly_pts[(k + 1) % m] - poly_pts[k]).length)
        opp_idx = (longest_idx + m // 2) % m
        e_long = (poly_pts[(longest_idx + 1) % m] - poly_pts[longest_idx]).length
        if e_long >= subdivide_wide_m:
            m1 = poly_pts[longest_idx].lerp(poly_pts[(longest_idx + 1) % m], 0.50)
            m2 = poly_pts[opp_idx].lerp(poly_pts[(opp_idx + 1) % m], 0.50)
            if (m2 - m1).length > 1.2:
                _add_seam_beam_closed(bm_decor, m1, m2, nrm, width=seam_width * 0.9, height=0.020, mat_idx=3)
                t_dir = (m2 - m1).normalized()
                lat = nrm.cross(t_dir).normalized() * (inset_m * 0.85)
                a_in = m1.lerp(m2, 0.08)
                b_in = m1.lerp(m2, 0.92)
                _place_rivet_row(a_in + lat, b_in + lat)
                _place_rivet_row(a_in - lat, b_in - lat)


def _bisect_close_convex(bm_blk: bmesh.types.BMesh, plane_co: Vector, plane_no: Vector) -> None:
    """Cắt khối đa diện lồi bằng mặt phẳng `(plane_co, plane_no)` (loại bỏ nửa ngoài `+plane_no`) và vá nắp phẳng chính xác 100% `2-manifold`."""
    n = plane_no.normalized()
    bmesh.ops.bisect_plane(
        bm_blk,
        geom=bm_blk.verts[:] + bm_blk.edges[:] + bm_blk.faces[:],
        dist=1e-5,
        plane_co=plane_co,
        plane_no=n,
        clear_outer=True,
        clear_inner=False,
    )
    b_verts = [v for v in bm_blk.verts if v.is_boundary]
    if len(b_verts) >= 3:
        c = sum((v.co for v in b_verts), Vector((0.0, 0.0, 0.0))) / float(len(b_verts))
        ref = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        t1 = ref.cross(n).normalized()
        t2 = n.cross(t1).normalized()
        b_verts.sort(key=lambda v: math.atan2((v.co - c).dot(t2), (v.co - c).dot(t1)))
        try:
            bm_blk.faces.new(b_verts)
        except ValueError:
            pass


def _append_blk_to_target(
    bm_blk: bmesh.types.BMesh,
    bm_target: bmesh.types.BMesh,
    bm_decor: bmesh.types.BMesh,
    tone_bias: int,
    rivet_radius: float,
    rivet_spacing: float,
    inset_m: float,
    seam_width: float,
    subdivide_wide_m: float = 0.0,
    max_decor_y_nrm: float = 0.85,
    is_mountain: bool = False,
) -> None:
    if len(bm_blk.verts) < 4 or len(bm_blk.faces) < 4:
        bm_blk.free()
        return
    bmesh.ops.recalc_face_normals(bm_blk, faces=bm_blk.faces[:])
    v_map: dict[int, bmesh.types.BMVert] = {}
    for v in bm_blk.verts:
        p = v.co.copy()
        p.x = float(np.clip(p.x, -lay.HALF_X + 0.14, lay.HALF_X - 0.14))
        p.y = float(np.clip(p.y, -lay.HALF_Y + 0.14, lay.HALF_Y - 0.14))
        v_map[v.index] = bm_target.verts.new(p)

    for f in bm_blk.faces:
        fn = f.normal.copy()
        pts = [v_map[v.index].co.copy() for v in f.verts]
        nf = bm_target.faces.new([v_map[v.index] for v in f.verts])
        nf.material_index = _pick_mountain_panel_mat(fn, tone_bias) if is_mountain else _pick_cliff_panel_mat(fn, tone_bias)
        if fn.y <= max_decor_y_nrm and fn.z > -0.62:
            _decorate_ngon_seams_and_rivets(
                bm_decor,
                pts,
                fn,
                rivet_radius=rivet_radius,
                rivet_spacing=rivet_spacing,
                inset_m=inset_m,
                seam_width=seam_width,
                subdivide_wide_m=subdivide_wide_m,
            )
    bm_blk.free()


def _add_faceted_armor_boulder(
    bm_target: bmesh.types.BMesh,
    bm_decor: bmesh.types.BMesh,
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    yaw_out_deg: float,
    seed: float,
    tone_bias: int = 0,
) -> None:
    """Đúc Tảng Vách Đá Giáp Đa Diện Phẳng Cắt Mặt Chẻ (`Planar-Cleaved Polygonal Armor Boulder` `2-manifold` 100%):
    Sinh chính xác các mặt ngũ giác, lục giác thuôn (coffin-hexagon), hình kim cương & hình thang phẳng góc cạnh như `mtn_left_peaks_and_cliff.png` & `mtn_right_peaks_and_cliff.png`!"""
    rng = random.Random(int(round(seed * 1009)))
    cx, cy, cz = center
    rx, ry, rz = radii
    T = Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(math.radians(yaw_out_deg), 4, "Z")

    bm_blk = bmesh.new()
    ret = bmesh.ops.create_cube(bm_blk, size=2.0)
    for v in ret["verts"]:
        v.co = T @ Vector((v.co.x * rx * 1.18, v.co.y * ry * 1.18, v.co.z * rz * 1.18))

    # Hệ 10 mặt phẳng chẻ địa chất trong hệ tọa độ cục bộ (+X hướng ra ngoài mặt vách, ±Y ngang vách, ±Z cao độ):
    local_planes = [
        # Mặt phẳng chính diện hơi nghiêng tạo diện lục giác/ngũ giác lớn
        (Vector((+0.96, rng.uniform(-0.18, 0.18), rng.uniform(-0.14, 0.18))), rx * rng.uniform(0.84, 0.94)),
        # Hai mặt vát má trái & má phải (tạo biên thuôn hai bên)
        (Vector((+0.64, -0.74, rng.uniform(-0.15, 0.16))), (0.62 * rx + 0.68 * ry) * rng.uniform(0.88, 0.98)),
        (Vector((+0.64, +0.74, rng.uniform(-0.15, 0.16))), (0.62 * rx + 0.68 * ry) * rng.uniform(0.88, 0.98)),
        # Mặt vát vai trên & vát gầm dưới mặt ngoài (tạo dáng lục giác quan tài / kim cương đặc trưng!)
        (Vector((+0.58, rng.uniform(-0.24, 0.24), +0.78)), (0.52 * rx + 0.72 * rz) * rng.uniform(0.86, 0.96)),
        (Vector((+0.56, rng.uniform(-0.24, 0.24), -0.80)), (0.52 * rx + 0.74 * rz) * rng.uniform(0.86, 0.96)),
        # Hai mặt vát vai góc trên-trái & trên-phải
        (Vector((+0.34, -0.56, +0.75)), (0.30 * rx + 0.50 * ry + 0.68 * rz) * rng.uniform(0.90, 1.00)),
        (Vector((+0.34, +0.56, +0.75)), (0.30 * rx + 0.50 * ry + 0.68 * rz) * rng.uniform(0.90, 1.00)),
        # Hai mặt hông ghép khít với tảng bên cạnh + mặt đỉnh vát nhẹ
        (Vector((-0.12, -0.98, rng.uniform(-0.12, 0.14))), ry * 0.96),
        (Vector((-0.12, +0.98, rng.uniform(-0.12, 0.14))), ry * 0.96),
        (Vector((rng.uniform(-0.16, 0.12), rng.uniform(-0.16, 0.16), +0.98)), rz * 0.96),
        (Vector((rng.uniform(-0.10, 0.10), 0.0, -0.99)), rz * 0.98),
        (Vector((-0.98, 0.0, 0.0)), rx * 0.95),
    ]
    R3 = T.to_3x3()
    c_vec = Vector((cx, cy, cz))
    for n_loc, dist_loc in local_planes:
        nu = n_loc.normalized()
        wn = (R3 @ nu).normalized()
        wp = c_vec + wn * dist_loc
        _bisect_close_convex(bm_blk, wp, wn)

    _append_blk_to_target(
        bm_blk,
        bm_target,
        bm_decor,
        tone_bias=tone_bias,
        rivet_radius=0.045,
        rivet_spacing=0.52,
        inset_m=0.16,
        seam_width=0.042,
        subdivide_wide_m=0.0,
        max_decor_y_nrm=0.88,
        is_mountain=False,
    )


def _add_karst_wedge_spire(
    bm_peak: bmesh.types.BMesh,
    bm_decor: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z_base: float,
    z_apex: float,
    rx: float,
    ry: float,
    yaw_deg: float,
    ridge_style: str = "knife_ridge",
    chisel_tilt_deg: float = 36.0,
    apex_shift_x: float = 0.0,
    tone_bias: int = 0,
) -> None:
    """Đúc Khối Đỉnh Núi Đá Vôi Bọc Giáp Sống Dao Sắc Lẹm (`Planar Wedge-Ridge Spire` `2-manifold` 100%):
    - TUYỆT ĐỐI 0 CÓ NẮP BÀN NGANG ĐEN TRÊN ĐỈNH (`0` flat horizontal roof lid)!
    - Hai sườn giáp trái (xám thép khuất bóng) và sườn giáp phải (vàng kem đồng-thiếc đón nắng) giao nhau trực tiếp
      tạo thành **sống núi nghiêng sắc như lưỡi rìu (`knife_ridge`)** hoặc **lưỡi đục vát chéo đón nắng (`chisel_wedge` / `pointed_gable`)**
      đúng 1:1 với `mtn_left_peaks_and_cliff.png`, `mtn_center_peaks_and_arch.png`, `mtn_right_peaks_and_cliff.png`!"""
    h = max(2.5, z_apex - z_base)
    T = Matrix.Translation(Vector((cx, cy, z_base))) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
    R3 = T.to_3x3()
    origin_w = Vector((cx, cy, z_base))

    bm_blk = bmesh.new()
    ret = bmesh.ops.create_cube(bm_blk, size=2.0)
    for v in ret["verts"]:
        v.co = T @ Vector((v.co.x * rx * 1.35, v.co.y * ry * 1.35, (v.co.z + 1.0) * 0.5 * (h * 1.25)))

    def _cut_plane_through_local(pt_loc: tuple[float, float, float], nrm_loc: tuple[float, float, float]) -> None:
        wp = T @ Vector(pt_loc)
        wn = (R3 @ Vector(nrm_loc).normalized()).normalized()
        _bisect_close_convex(bm_blk, wp, wn)

    # Đáy bằng tại z_loc = 0
    _cut_plane_through_local((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))

    # Hai sườn chính trái (-X) và phải (+X) hội tụ thẳng lên đỉnh `(apex_shift_x, 0, h)` -> TỰ ĐỘNG KHÉP SỐNG DAO NHỌN 0 NẮP NGANG!
    dx_L = rx + apex_shift_x
    dx_R = rx - apex_shift_x
    _cut_plane_through_local((apex_shift_x, 0.0, h), (-h, -0.16 * h, dx_L))
    _cut_plane_through_local((apex_shift_x, 0.0, h), (+h, -0.14 * h, dx_R))

    # Hai diện vát mặt tiền trái & mặt tiền phải tạo sống gân trước sắc nét chạy từ đỉnh xuống chân núi (đúng Center Peak 2 & Peak 1!):
    _cut_plane_through_local((apex_shift_x, -0.12 * ry, h), (-0.52 * h, -0.88 * h, 0.86 * ry))
    _cut_plane_through_local((apex_shift_x, -0.12 * ry, h), (+0.48 * h, -0.88 * h, 0.88 * ry))

    # Hai sườn lưng phía sau (khép kín đẹp từ góc xoay 90°/180°/270° & OVERHEAD):
    _cut_plane_through_local((apex_shift_x, +0.18 * ry, h), (-0.42 * h, +0.90 * h, 0.88 * ry))
    _cut_plane_through_local((apex_shift_x, +0.18 * ry, h), (+0.42 * h, +0.90 * h, 0.88 * ry))

    # Tùy biến tạo hình đỉnh theo đúng từng ngọn trên ảnh Concept:
    if ridge_style == "pointed_gable":
        # Chóp tam giác nhọn sắc (như mỏm giáp trước Peak 0, Peak 1 và đỉnh chính Center Peak 2!):
        _cut_plane_through_local((apex_shift_x, 0.0, h), (0.0, -h, 0.78 * ry))
        _cut_plane_through_local((apex_shift_x, 0.0, h), (0.0, +h, 0.82 * ry))
    elif ridge_style == "chisel_left":
        # Lưỡi đục vát nghiêng chéo sang phải-trước đón nắng (như Peak 0 & tháp phải Peak 4 — 0 bao giờ nằm ngang!):
        ang = math.radians(chisel_tilt_deg)
        _cut_plane_through_local((apex_shift_x, 0.0, h * 0.96), (+math.sin(ang), -0.45 * math.sin(ang), math.cos(ang)))
    elif ridge_style == "chisel_right":
        ang = math.radians(chisel_tilt_deg)
        _cut_plane_through_local((apex_shift_x, 0.0, h * 0.96), (-math.sin(ang), -0.45 * math.sin(ang), math.cos(ang)))

    # Thêm 2 diện vát chân hông để chân núi đa giác vững chãi
    _cut_plane_through_local((-rx * 0.96, 0.0, h * 0.25), (-0.94, -0.22, 0.22))
    _cut_plane_through_local((+rx * 0.96, 0.0, h * 0.25), (+0.94, -0.20, 0.22))

    _append_blk_to_target(
        bm_blk,
        bm_peak,
        bm_decor,
        tone_bias=tone_bias,
        rivet_radius=0.052,
        rivet_spacing=0.64,
        inset_m=0.20,
        seam_width=0.048,
        subdivide_wide_m=3.8,
        max_decor_y_nrm=0.55,
        is_mountain=True,
    )


def build_tapered_double_helix_auger_mesh(
    name: str,
    length_m: float,
    rad_top_m: float,
    turns: float,
    mats: list[bpy.types.Material],
) -> bpy.types.Mesh:
    """Đúc Mũi Khoan Vít Xoắn Đôi Hình Nón Thạch Nhũ (`2-flute tapered double-helix auger`) kín `2-manifold` 100% (`open_edges == 0`)."""
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.verify()
    n_rings = 28
    n_seg = 24
    rings = []

    for r_i in range(n_rings):
        t = r_i / (n_rings - 1)
        zz = -t * length_m
        if t < 0.12:
            env = 1.12 - 0.12 * (t / 0.12)
            flute_depth = 0.04 * (t / 0.12)
        else:
            ts = (t - 0.12) / 0.88
            env = max(0.035, (1.0 - 0.94 * ts) ** 0.82)
            flute_depth = 0.34 * math.sin(min(1.0, ts * 1.12) * math.pi * 0.88)

        twist = math.tau * turns * t
        ring_vs = []
        for k in range(n_seg):
            th = math.tau * k / n_seg
            ridge = math.cos(2.0 * (th - twist))
            step_groove = 1.0 + 0.08 * math.cos(14.0 * math.pi * t)
            rad = rad_top_m * env * (1.0 + flute_depth * (0.45 * ridge + 0.55 * max(0.0, ridge) ** 1.6)) * step_groove
            ring_vs.append(bm.verts.new((rad * math.cos(th), rad * math.sin(th), zz)))
        rings.append(ring_vs)

    for r_i in range(n_rings - 1):
        t_mid = (r_i + 0.5) / (n_rings - 1)
        m_idx = 1 if (t_mid < 0.14 or int(t_mid * 12) % 3 == 0) else 0
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            f = bm.faces.new((rings[r_i][k], rings[r_i + 1][k], rings[r_i + 1][k2], rings[r_i][k2]))
            f.material_index = m_idx
            u0, u1 = k / n_seg, (k + 1) / n_seg
            v0, v1 = r_i / (n_rings - 1), (r_i + 1) / (n_rings - 1)
            for lp, uv_c in zip(f.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                lp[uv_lay].uv = uv_c

    v_top = bm.verts.new((0.0, 0.0, +0.06))
    v_tip = bm.verts.new((0.0, 0.0, -length_m - 0.08))
    for k in range(n_seg):
        k2 = (k + 1) % n_seg
        ft = bm.faces.new((rings[0][k], rings[0][k2], v_top))
        ft.material_index = 1
        fb = bm.faces.new((rings[-1][k2], rings[-1][k], v_tip))
        fb.material_index = 1

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    for m in mats:
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    return me


def build_armored_cavern_skylight_augers_and_peaks(
    ctx,
    root: bpy.types.Object,
    parent: bpy.types.Object,
    trunk_ob: bpy.types.Object,
    spec: dict,
) -> tuple[list[tuple[bpy.types.Object, int]], dict]:
    scene = ctx.scene
    mats = ctx.mats

    # ---------------- 1. Khối Lõi Vách Hang & Trần Giếng Trời Đúc Đặc `2-manifold` ----------------
    bm_raw = bmesh.new()
    left_blocks = [
        (-17.2, -10.2, 6.4, 3.0, 3.1, 6.6, 1.1,  18.0),
        (-13.6,  -8.0, 6.5, 3.2, 3.1, 6.7, 2.3, -14.0),
        (-10.2,  -5.6, 6.4, 3.1, 3.2, 6.6, 3.7,  24.0),
        (-17.6,  -4.0, 6.8, 3.0, 4.0, 7.0, 4.5,  -8.0),
        (-13.8,  -1.8, 6.8, 3.6, 4.0, 7.0, 5.2,  31.0),
        (-17.4,  +4.5, 7.0, 3.2, 4.4, 7.2, 6.1,  12.0),
        (-12.6,  +6.5, 7.0, 4.0, 4.4, 7.2, 7.4, -22.0),
        (-16.8, +11.6, 7.0, 3.5, 3.6, 7.2, 8.2,  16.0),
        (-11.2, +12.0, 7.0, 4.2, 3.5, 7.2, 9.0,  -6.0),
    ]
    center_blocks = [
        (-5.2,  +9.6, 7.2, 5.4, 5.2, 7.4, 10.1,  10.0),
        (+1.2, +10.8, 7.4, 6.0, 5.0, 7.6, 11.3, -12.0),
        (+7.5, +10.4, 7.2, 5.4, 5.0, 7.4, 12.5,  15.0),
        (-1.2,  +3.8, 9.7, 4.0, 3.0, 3.0, 12.9,  -8.0),
        (+2.4,  +2.9, 10.3, 4.3, 2.8, 2.7, 13.2,   6.0),
        (+6.2,  +2.8, 10.2, 4.3, 2.8, 2.7, 14.4,  -9.0),
        (+9.0,  +3.2,  9.3, 3.2, 2.8, 3.1, 14.9,  12.0),
    ]
    right_blocks = [
        (+11.8,  +3.0, 6.2, 3.2, 3.0, 6.4, 15.1, -18.0),
        (+15.4,  +3.0, 6.4, 3.4, 3.1, 6.6, 16.3,  22.0),
        (+17.8,  +5.2, 6.5, 2.7, 3.8, 6.7, 17.2, -11.0),
        (+13.8,  +8.2, 6.8, 4.2, 4.0, 7.0, 18.4,  14.0),
        (+16.0, +12.2, 6.7, 4.2, 3.5, 6.9, 19.0,  -9.0),
        (+17.8,  +1.2, 4.3, 2.0, 2.2, 4.4, 20.1,  26.0),
    ]
    for cx, cy, cz, rx, ry, rz, sd, yw in (left_blocks + center_blocks + right_blocks):
        rp._add_faceted_karst_block(bm_raw, (cx, cy, cz), (rx, ry, rz), sd, yaw_deg=yw, flare_base=(cz <= 10.0))

    me_raw = bpy.data.meshes.new("_tmp_cw_karst_raw")
    bm_raw.to_mesh(me_raw)
    bm_raw.free()
    ob_cliffs = bpy.data.objects.new("CW_armored_karst_cliffs", me_raw)
    scene.collection.objects.link(ob_cliffs)

    bm_cut = bmesh.new()
    for t_s in np.linspace(-0.22, 1.0, 11):
        ux = 5.8 * (1.0 - t_s) + (-0.5) * t_s
        uy = -1.2 * (1.0 - t_s) + 8.6 * t_s
        w_r = 5.15 * (1.0 - 0.24 * max(0.0, t_s) ** 1.4)
        h_r = 4.55 * (1.0 - 0.18 * max(0.0, t_s) ** 1.5)
        cz_c = 5.10 - 0.25 * max(0.0, t_s)
        rp._add_faceted_karst_block(bm_cut, (float(ux), float(uy), float(cz_c)), (float(w_r), 2.8, float(h_r)), 31.0 + t_s * 3.0, flare_base=False)

    rp._add_faceted_karst_block(bm_cut, (-10.15, -5.85, 7.25), (4.25, 4.55, 3.50), 48.0, yaw_deg=26.0, flare_base=False)

    sk_c = Vector(lay.SKYLIGHT_CEIL_PT)
    sk_r = Vector(lay.SKYLIGHT_RIM_PT)
    sk_vec = sk_r - sk_c
    for k_sk, t_sk in enumerate(np.linspace(-0.28, 1.40, 13)):
        pt_sk = sk_c + sk_vec * float(t_sk)
        jog_x = 0.22 * math.sin(k_sk * 1.6 + 0.5)
        jog_y = 0.24 * math.cos(k_sk * 1.9 - 0.3)
        flare_top = 1.0 + 0.16 * max(0.0, float(t_sk) - 0.55)
        rp._add_faceted_karst_block(
            bm_cut,
            (pt_sk.x + jog_x, pt_sk.y + jog_y, pt_sk.z),
            (1.12 * flare_top, 0.68 * flare_top, 0.96),
            55.0 + k_sk * 4.7,
            yaw_deg=-32.0 + 14.0 * math.sin(k_sk),
            flare_base=False,
        )
        rp._add_faceted_karst_block(
            bm_cut,
            (pt_sk.x - 0.28 + 0.16 * math.cos(k_sk), pt_sk.y + 0.35 * math.sin(k_sk * 1.3 + 0.8), pt_sk.z + 0.10),
            (0.76 * flare_top, 0.54 * flare_top, 0.88),
            79.0 + k_sk * 5.3,
            yaw_deg=42.0 - 16.0 * math.cos(k_sk),
            flare_base=False,
        )

    bpy.context.view_layer.update()
    mw_tr = trunk_ob.matrix_world
    occ_cells: dict[tuple[int, int, int], Vector] = {}
    for v_dr in trunk_ob.data.vertices:
        wp_dr = mw_tr @ v_dr.co
        if wp_dr.z < 2.2:
            continue
        kc = (int(math.floor(wp_dr.x / 1.10)), int(math.floor(wp_dr.y / 1.10)), int(math.floor(wp_dr.z / 1.10)))
        if kc not in occ_cells:
            occ_cells[kc] = wp_dr.copy()
    for wp_cell in occ_cells.values():
        ret_sp = bmesh.ops.create_icosphere(bm_cut, subdivisions=1, radius=1.15)
        bmesh.ops.translate(bm_cut, verts=ret_sp["verts"], vec=wp_cell)

    ret_bot = bmesh.ops.create_cube(bm_cut, size=1.0)
    for v in ret_bot["verts"]:
        v.co = Vector((v.co.x * 52.0, v.co.y * 42.0, -6.0 + (v.co.z + 0.5) * 8.20))

    me_cut = bpy.data.meshes.new("_tmp_cw_cave_cutter")
    bm_cut.to_mesh(me_cut)
    bm_cut.free()
    ob_cut = bpy.data.objects.new("_tmp_cw_cave_cutter", me_cut)
    scene.collection.objects.link(ob_cut)

    bpy.context.view_layer.objects.active = ob_cliffs
    ob_cliffs.select_set(True)
    m1 = ob_cliffs.modifiers.new("Rem1", "REMESH")
    m1.mode = "VOXEL"
    m1.voxel_size = 0.30
    bpy.ops.object.modifier_apply(modifier=m1.name)

    bpy.context.view_layer.objects.active = ob_cut
    mc = ob_cut.modifiers.new("RemC", "REMESH")
    mc.mode = "VOXEL"
    mc.voxel_size = 0.30
    bpy.ops.object.modifier_apply(modifier=mc.name)

    bpy.context.view_layer.objects.active = ob_cliffs
    mb = ob_cliffs.modifiers.new("CaveCut", "BOOLEAN")
    mb.operation = "DIFFERENCE"
    mb.solver = "FLOAT"
    mb.object = ob_cut
    bpy.ops.object.modifier_apply(modifier=mb.name)
    bpy.data.objects.remove(ob_cut, do_unlink=True)
    bpy.data.meshes.remove(me_cut)

    m2 = ob_cliffs.modifiers.new("Rem2", "REMESH")
    m2.mode = "VOXEL"
    m2.voxel_size = 0.29
    bpy.ops.object.modifier_apply(modifier=m2.name)

    md = ob_cliffs.modifiers.new("DecKarst", "DECIMATE")
    md.decimate_type = "COLLAPSE"
    md.ratio = min(1.0, 3800.0 / max(len(ob_cliffs.data.polygons), 1))
    bpy.ops.object.modifier_apply(modifier=md.name)

    bm_k = bmesh.new()
    bm_k.from_mesh(ob_cliffs.data)
    bmesh.ops.triangulate(bm_k, faces=bm_k.faces[:])
    bmesh.ops.recalc_face_normals(bm_k, faces=bm_k.faces[:])

    for v in bm_k.verts:
        p = v.co.copy()
        p.x = float(np.clip(p.x, -lay.HALF_X + 0.55, lay.HALF_X - 0.55))
        p.y = float(np.clip(p.y, -lay.HALF_Y + 0.55, lay.HALF_Y - 0.55))
        gz_loc = max(cw_ground_height(p.x, p.y), 1.15)
        if v.co.z <= 2.50:
            p.z = gz_loc - 0.12
        else:
            p.z = max(gz_loc - 0.08, float(p.z))
        v.co = p

    uv_k = bm_k.loops.layers.uv.verify()
    for f in bm_k.faces:
        fc = f.calc_center_median()
        fn = f.normal
        ax, ay, az = abs(fn.x), abs(fn.y), abs(fn.z)
        in_cave = lay.is_in_cavern_footprint(fc.x, fc.y)
        d_sky = lay.skylight_shaft_distance(fc.x, fc.y, fc.z)
        if d_sky < 1.85 and 8.2 < fc.z < 13.6:
            f.material_index = 2 if (fn.x < -0.10 and fc.z < 11.8) else 0
        elif in_cave > 0.38 and fc.y > 2.15 and fc.z < 10.2 and fn.z < 0.32:
            f.material_index = 2
        elif fn.z > 0.62 and fc.z > 6.5 and fc.y > 4.6 and not lay.is_near_skylight_mouth_xy(fc.x, fc.y, margin=0.25):
            # CHỈ trải thảm cỏ sâu phía sau trán vòm hang (`y > 4.6`), TUYỆT ĐỐI 0 để lộ gò cỏ xanh trơn trên trán hang!
            f.material_index = 3
        else:
            f.material_index = 0
        sc_u = 0.20
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_k].uv = (co.x * sc_u, co.y * sc_u)
            elif ax >= ay:
                lp[uv_k].uv = (co.y * sc_u, co.z * sc_u)
            else:
                lp[uv_k].uv = (co.x * sc_u, co.z * sc_u)

    bmesh.ops.recalc_face_normals(bm_k, faces=bm_k.faces[:])
    ob_cliffs.data.materials.clear()
    ob_cliffs.data.materials.append(mats["gunmetal_armor"])
    ob_cliffs.data.materials.append(mats["pewter_armor"])
    ob_cliffs.data.materials.append(mats["cave_brass_warm"])
    ob_cliffs.data.materials.append(mats["forest_turf"])
    bm_k.to_mesh(ob_cliffs.data)
    bm_k.free()
    for p in ob_cliffs.data.polygons:
        p.use_smooth = False
    ob_cliffs.parent = parent

    # ---------------- 2. Hệ Tảng Vách Đá Giáp Đa Diện Phẳng Cắt Mặt Chẻ Tán Đinh 1:1 (`CW_armored_cliff_plates`) ----------------
    bm_pl = bmesh.new()
    bm_decor = bmesh.new()

    # A) Vách Giáp Cánh Trái (các tảng lục giác quan tài, ngũ giác & kim cương chẻ mặt phẳng đan cài tự nhiên như `mtn_left_peaks_and_cliff.png`!):
    left_boulders = [
        # (center_xyz, radii_xyz, yaw_out_deg, seed, tone_bias)
        ((-20.3, -14.2,  3.2), (2.2, 2.3, 3.2), -128.0, 11.3, 0),
        ((-20.2, -14.0,  9.4), (2.1, 2.2, 3.8), -122.0, 12.7, 1),
        ((-17.4, -13.6,  2.8), (2.2, 2.3, 2.9), -104.0, 14.1, 2),  # Tảng kim cương đồng sáng dưới chân vách trái!
        ((-17.2, -13.3,  8.8), (2.1, 2.2, 4.2),  -98.0, 15.6, 1),  # Tảng lục giác thuôn lớn (coffin-hexagon) giữa-trên vách trái!
        ((-14.3, -11.6,  3.1), (2.1, 2.2, 3.1),  -82.0, 17.2, 0),
        ((-14.0, -11.3,  9.2), (2.1, 2.2, 3.9),  -76.0, 18.8, 1),
        ((-12.4, -10.0,  3.4), (1.9, 2.0, 3.2),  -66.0, 19.5, 1),  # Lấp kín khe tối bên trái hốc bánh răng!
        ((-12.1,  -9.5,  9.6), (1.9, 2.0, 3.5),  -64.0, 20.4, 0),
        # Khung vòm đá giáp quanh hốc 3 Đại bánh răng vách trái (`z ∈ [4.9..9.4]` ở `(-9.95, -5.15)` mở thoáng sắc nét!):
        ((-10.6,  -8.2,  2.6), (1.8, 2.1, 2.3),  -56.0, 21.3, 2),
        ((-10.4,  -7.6, 11.3), (2.0, 2.2, 2.0),  -55.0, 22.7, 1),
        (( -7.8,  -5.4,  2.8), (1.7, 1.9, 2.4),  -48.0, 23.9, 1),
        (( -7.6,  -4.8, 11.1), (1.8, 2.0, 2.0),  -48.0, 25.1, 2),
        # Sườn ngoài cánh trái (`x ≈ -20.5, y = -9.8 .. +13.5`):
        ((-20.4,  -9.6,  3.6), (2.0, 2.6, 3.6),  180.0, 26.4, 1),
        ((-20.3,  -9.4,  9.8), (1.9, 2.5, 3.6),  176.0, 27.8, 0),
        ((-20.4,  -4.6,  3.8), (2.0, 2.7, 3.8), -176.0, 29.1, 2),
        ((-20.3,  -4.4, 10.0), (1.9, 2.6, 3.5),  180.0, 30.5, 1),
        ((-20.4,  +0.6,  3.8), (2.0, 2.7, 3.8),  178.0, 31.9, 0),
        ((-20.3,  +0.8, 10.0), (1.9, 2.6, 3.5), -178.0, 33.2, 2),
        ((-20.3,  +5.8,  3.9), (2.0, 2.7, 3.9),  180.0, 34.6, 1),
        ((-20.2,  +6.0, 10.1), (1.9, 2.6, 3.4),  175.0, 35.8, 0),
        ((-20.2, +10.8,  3.9), (2.0, 2.6, 3.9),  174.0, 37.1, 2),
        ((-20.1, +11.0, 10.0), (1.9, 2.5, 3.4),  172.0, 38.4, 1),
    ]
    for b_args in left_boulders:
        _add_faceted_armor_boulder(bm_pl, bm_decor, *b_args)

    # B) Vòm Trán Cửa Hang Đá Giáp Đa Diện Liền Mạch (`mtn_center_peaks_and_arch.png` — cao phủ kín tới `z = 13,5 m`, 0 lộ gò cỏ xanh hay khe đá đen!):
    arch_boulders = [
        (( -1.0, +1.55, 10.4), (2.1, 2.0, 2.2),  -78.0, 41.2, 1),
        (( +1.4, +1.15, 11.4), (2.2, 2.1, 2.1),  -86.0, 42.6, 1),
        (( +4.1, +0.95, 11.8), (2.4, 2.2, 2.0),  -91.0, 43.9, 1),
        (( +6.8, +1.10, 11.4), (2.3, 2.1, 2.1),  -96.0, 45.3, 0),
        (( +9.1, +1.35, 10.2), (2.2, 2.1, 2.3),  -84.0, 46.7, 1),
        # Lấp kín hoàn toàn trụ vòm bên phải cửa hang từ chân lên trán vòm (`x = +10.2..+11.6, z = 1.0..9.2`):
        ((+10.3, +1.60,  7.2), (2.1, 2.1, 2.5),  -78.0, 48.1, 0),
        ((+10.9, +1.70,  3.4), (2.1, 2.1, 2.6),  -74.0, 49.5, 1),
        # Lớp đá giáp mái nghiêng phủ trên đỉnh trán vòm (`y = +2.8..+3.6, z = 11.8..13.5`) ăn liền vào chân rặng cây rừng!
        (( +0.6, +3.05, 12.1), (2.4, 2.0, 1.6),  -85.0, 50.8, 1),
        (( +4.2, +2.85, 12.4), (2.6, 2.1, 1.6),  -90.0, 52.1, 1),
        (( +7.8, +2.95, 12.0), (2.4, 2.0, 1.6),  -94.0, 53.4, 0),
    ]
    for b_args in arch_boulders:
        _add_faceted_armor_boulder(bm_pl, bm_decor, *b_args)

    # C) Pháo Đài Vách Giáp Cánh Phải & Mặt Sau 360° (`mtn_right_peaks_and_cliff.png` — phủ kín 100% chân vách phải, 0 lộ mỏm đá đen!):
    right_and_rear_boulders = [
        ((+13.2,  +1.2,  3.4), (2.2, 2.2, 3.2),  -70.0, 55.2, 1),
        ((+13.3,  +1.4,  9.2), (2.1, 2.1, 3.4),  -68.0, 56.6, 0),
        ((+15.6,  +0.7,  3.2), (2.2, 2.2, 3.1),  -56.0, 57.9, 1),
        ((+16.2,  +1.0,  9.0), (2.2, 2.2, 3.4),  -52.0, 59.3, 2),
        ((+18.6,  +0.6,  3.1), (2.2, 2.2, 3.0),  -36.0, 60.7, 2),
        ((+19.4,  +1.8,  9.2), (2.1, 2.2, 3.5),  -26.0, 62.1, 2),
        ((+20.2,  +3.4,  3.5), (2.0, 2.4, 3.4),   -8.0, 63.4, 2),
        # Sườn phải chạy dọc `x ≈ +20.2`:
        ((+20.2,  +6.6,  3.6), (2.0, 2.5, 3.5),    0.0, 64.8, 2),
        ((+20.0,  +6.4,  9.6), (1.9, 2.4, 3.4),   +4.0, 66.2, 1),
        ((+20.2, +10.6,  3.7), (2.0, 2.5, 3.6),    0.0, 67.5, 1),
        ((+20.0, +10.5,  9.7), (1.9, 2.4, 3.4),   -4.0, 68.9, 2),
        ((+20.0, +14.0,  3.7), (2.0, 2.3, 3.6),  +14.0, 70.3, 1),
        ((+19.8, +13.9,  9.7), (1.9, 2.2, 3.3),  +14.0, 71.6, 2),
        # Mặt hậu `y ≈ +15.2` khép kín 360°:
        ((+16.2, +15.2,  3.8), (2.0, 2.8, 3.7),  +88.0, 73.0, 1),
        ((+16.0, +15.0,  9.8), (1.9, 2.7, 3.4),  +92.0, 74.4, 2),
        ((+11.0, +15.3,  3.9), (2.0, 2.9, 3.8),  +90.0, 75.8, 0),
        ((+10.8, +15.1,  9.9), (1.9, 2.8, 3.4),  +86.0, 77.1, 1),
        (( +5.4, +15.3,  3.9), (2.0, 3.0, 3.8),  +92.0, 78.5, 2),
        (( +5.4, +15.1,  9.9), (1.9, 2.9, 3.5),  +88.0, 79.9, 0),
        (( -0.4, +15.3,  3.9), (2.0, 3.0, 3.8),  +90.0, 81.2, 1),
        (( -0.4, +15.1,  9.9), (1.9, 2.9, 3.5),  +94.0, 82.6, 2),
        (( -6.2, +15.3,  3.9), (2.0, 3.0, 3.8),  +88.0, 84.0, 0),
        (( -6.2, +15.1,  9.9), (1.9, 2.9, 3.4),  +90.0, 85.3, 1),
        ((-12.0, +15.2,  3.8), (2.0, 2.9, 3.7),  +92.0, 86.7, 2),
        ((-12.0, +15.0,  9.8), (1.9, 2.8, 3.4),  +88.0, 88.1, 0),
        ((-17.2, +15.0,  3.8), (2.0, 2.7, 3.7), +116.0, 89.4, 1),
        ((-17.0, +14.8,  9.7), (1.9, 2.6, 3.4), +114.0, 90.8, 2),
    ]
    for b_args in right_and_rear_boulders:
        _add_faceted_armor_boulder(bm_pl, bm_decor, *b_args)

    # ---------------- 3. Dãy 5 Cụm Núi Giáp Sống Dao & Vát Đỉnh Nghiêng Tán Đinh 1:1 (`CW_armored_karst_peak_0..4` kín `2-manifold`) ----------------
    # TUYỆT ĐỐI 0 NẮP BÀN NGANG ĐEN! Mỗi cụm núi là tổ hợp các khối lăng trụ sống dao (`knife_ridge`, `pointed_gable`, `chisel_left/right`)
    # có sườn trái xám thép sâu và sườn phải đồng-thiếc sáng đón nắng rực rỡ khớp 1:1 với 3 vùng cắt tham chiếu!
    peak_objs: list[bpy.types.Object] = []
    peak_massifs = [
        # Peak 0: Cụm Núi Giáp Đỉnh Đôi Vát Lõm Chữ V & Mỏm Giáp Nhọn Cánh Trái (`mtn_left_peaks_and_cliff.png` `u = 185..320`)
        [
            # Hai khối lớn giao quyện liền khối tạo đỉnh chữ V vát rộng vững chãi (0 bị tách khe dọc giữa hai tháp!):
            (-19.0,  -8.1, 8.6, 21.10, 4.8, 4.2, -34.0, "chisel_left",   36.0, -0.30, 1),
            (-18.1,  -7.4, 8.6, 21.25, 4.6, 4.1, -30.0, "chisel_right",  34.0, +0.25, 2),
            (-17.8, -11.0, 8.8, 17.85, 3.5, 3.1, -42.0, "pointed_gable", 35.0,  0.00, 1),
            (-20.1, -10.4, 8.8, 16.65, 3.4, 3.4, -26.0, "chisel_right",  32.0, -0.20, 1),
            (-17.1,  -4.6, 8.6, 18.35, 3.6, 3.3, -34.0, "knife_ridge",   35.0, +0.15, 2),
        ],
        # Peak 1: Cụm Núi Giáp Chóp Tam Giác Sườn Phải Đón Nắng Sáng Rực (`mtn_left_peaks_and_cliff.png` `u = 335..430`)
        [
            (-17.5,  -0.8, 8.6, 19.65, 4.9, 4.4, -38.0, "pointed_gable", 36.0, -0.35, 2),
            (-18.7,  -2.6, 8.6, 18.10, 3.5, 3.2, -36.0, "knife_ridge",   36.0, -0.20, 1),
            (-15.0,  +4.4, 8.6, 18.00, 4.5, 3.8, -28.0, "pointed_gable", 35.0,  0.00, 2),
        ],
        # Peak 2: Cụm Dãy Núi Giáp Sống Dao Tam Giác Xếp Tầng Trung Tâm Sau Vòm Hang (`mtn_center_peaks_and_arch.png` `u = 730..895`)
        [
            ( -3.2, +13.6, 8.4, 19.75, 5.5, 4.2, -26.0, "pointed_gable", 36.0, -0.25, 2),  # Đỉnh tam giác sống dao chính sáng rực mặt phải!
            ( -5.7, +13.2, 8.4, 18.55, 4.5, 3.8, -28.0, "pointed_gable", 36.0, -0.30, 1),  # Sống tam giác song song bên trái
            ( -2.4, +11.4, 8.6, 17.75, 3.9, 3.2, -24.0, "pointed_gable", 36.0, +0.10, 2),  # Sống tam giác đón nắng lồng mặt tiền!
            ( -0.1, +13.7, 8.4, 18.25, 4.1, 3.6, -22.0, "knife_ridge",   35.0, +0.15, 1),  # Bậc sống phải
            ( +2.5, +13.1, 8.4, 17.15, 4.4, 3.6, -18.0, "chisel_left",   34.0,  0.00, 2),  # Đỉnh đa giác vát bên phải rừng cây
        ],
        # Peak 3: Cụm Núi Giáp Sống Vát Chéo Phải-Giữa (`mtn_right_peaks_and_cliff.png` mép trái `u = 940..1010`)
        [
            ( +7.3, +13.6, 8.4, 19.65, 4.7, 3.9, -28.0, "chisel_left",   40.0, -0.20, 2),
            ( +4.9, +13.8, 8.4, 17.05, 3.7, 3.4, -22.0, "knife_ridge",   35.0,  0.00, 1),
        ],
        # Peak 4: Cụm Song Đỉnh Núi Giáp Vát Lưỡi Đục & Tấm Giáp Lồng Cánh Phải (`mtn_right_peaks_and_cliff.png` `u = 1015..1185`)
        [
            (+11.4, +13.2, 8.4, 21.65, 4.8, 4.1, -32.0, "chisel_left",   42.0, -0.20, 1),  # Đỉnh giáp lớn vát nghiêng bên trái (u=1046)
            (+13.9, +11.8, 8.4, 21.40, 4.4, 3.9, -36.0, "chisel_left",   38.0, +0.15, 2),  # Đỉnh giáp vát nghiêng mặt phải sáng rực (u=1076)
            (+12.6,  +9.3, 8.6, 18.55, 4.2, 3.4, -34.0, "chisel_right",  36.0,  0.00, 1),  # Tấm giáp hình thang nghiêng lồng phía trước!
            (+16.4, +10.2, 8.4, 18.85, 3.9, 3.5, -38.0, "pointed_gable", 38.0, +0.15, 2),  # Mỏm giáp bậc phải tầng trên
            (+18.5,  +8.2, 8.4, 16.45, 3.6, 3.3, -42.0, "chisel_left",   36.0, +0.10, 2),  # Vai giáp bậc phải nối xuống vách phải
        ],
    ]

    mountain_palette = [
        mats["gunmetal_armor"],
        mats["pewter_armor"],
        mats["bronze_armor"],
    ]
    cliff_palette = [
        mats["cliff_gunmetal"],
        mats["cliff_dark_bronze"],
        mats["cliff_warm_bronze"],
        mats["seam_iron"],
        mats["rivet_bronze"],
    ]

    for idx, spires in enumerate(peak_massifs):
        bm_p = bmesh.new()
        for s_args in spires:
            _add_karst_wedge_spire(bm_p, bm_decor, *s_args)
        bmesh.ops.triangulate(bm_p, faces=bm_p.faces[:])
        _uv_box(bm_p, 0.22)
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces[:])
        pk_ob = _bm_to_obj(
            scene,
            f"CW_armored_karst_peak_{idx}",
            bm_p,
            parent,
            mountain_palette,
            smooth=False,
        )
        peak_objs.append(pk_ob)

    me_dec_tmp = bpy.data.meshes.new("_tmp_cw_armor_decor")
    bm_decor.to_mesh(me_dec_tmp)
    bm_decor.free()
    bm_pl.from_mesh(me_dec_tmp)
    bpy.data.meshes.remove(me_dec_tmp)

    bmesh.ops.triangulate(bm_pl, faces=bm_pl.faces[:])
    _uv_box(bm_pl, 0.24)
    bmesh.ops.recalc_face_normals(bm_pl, faces=bm_pl.faces[:])
    ob_plates = _bm_to_obj(
        scene,
        "CW_armored_cliff_plates",
        bm_pl,
        parent,
        cliff_palette,
        smooth=False,
    )

    # ---------------- 4. Răng Giáp Kim Khí Trong Lòng Giếng Trời Xiên (`CW_skylight_armor_crags`, `2-manifold`) ----------------
    bm_skc = bmesh.new()
    rng_sk = random.Random(20261208)
    sk_u = Vector(lay.skylight_axis_unit())
    sk_t1 = sk_u.cross(Vector((0.0, 1.0, 0.0))).normalized()
    sk_t2 = sk_u.cross(sk_t1).normalized()
    bpy.context.view_layer.update()
    inv_cl = ob_cliffs.matrix_world.inverted()
    m3_cl = ob_cliffs.matrix_world.to_3x3()
    crag_count = 0

    for ring_k, t_s in enumerate((0.08, 0.22, 0.36, 0.50, 0.64, 0.78, 0.92, 1.04)):
        center_s = Vector(lay.SKYLIGHT_CEIL_PT).lerp(Vector(lay.SKYLIGHT_RIM_PT), t_s)
        for tooth_i in range(6):
            ang_t = math.tau * tooth_i / 6.0 + ring_k * 0.65 + rng_sk.uniform(-0.20, 0.20)
            radial_dir = (sk_t1 * math.cos(ang_t) + sk_t2 * math.sin(ang_t)).normalized()
            hit_w, loc_w, _nrm_w, _ = ob_cliffs.ray_cast(
                inv_cl @ center_s,
                (inv_cl.to_3x3() @ radial_dir).normalized(),
                distance=2.8,
            )
            if not hit_w:
                continue
            wall_pt = ob_cliffs.matrix_world @ loc_w
            dist_w = (wall_pt - center_s).length
            if dist_w < 0.38 or wall_pt.z < 8.50 or wall_pt.z > 13.85:
                continue
            pos_crag = wall_pt + radial_dir * 0.24
            inward_dir = -radial_dir
            side_cr = sk_u.cross(inward_dir).normalized()
            max_protrude = min(0.45, max(0.18, dist_w - 0.52))
            len_in = rng_sk.uniform(0.65, 1.0) * max_protrude + 0.24
            wid_s = rng_sk.uniform(0.32, 0.55)
            thk_u = rng_sk.uniform(0.26, 0.45)

            f_c0 = len(bm_skc.faces)
            ret_cr = bmesh.ops.create_icosphere(bm_skc, subdivisions=1, radius=1.0)
            for vv in ret_cr["verts"]:
                px_l, py_l, pz_l = vv.co.x, vv.co.y, vv.co.z
                in_taper = 0.55 if px_l > 0.20 else 1.10
                vv.co = (
                    pos_crag
                    + inward_dir * (px_l * len_in)
                    + side_cr * (py_l * wid_s * in_taper)
                    + sk_u * (pz_l * thk_u * in_taper)
                )
            bm_skc.faces.ensure_lookup_table()
            m_idx_cr = 1 if (t_s < 0.55) else 0
            for fc_i in bm_skc.faces[f_c0:]:
                fc_i.material_index = m_idx_cr
            crag_count += 1

    bmesh.ops.triangulate(bm_skc, faces=bm_skc.faces[:])
    _uv_box(bm_skc, 0.30)
    bmesh.ops.recalc_face_normals(bm_skc, faces=bm_skc.faces[:])
    _bm_to_obj(scene, "CW_skylight_armor_crags", bm_skc, parent, [mats["gunmetal_armor"], mats["cave_brass_warm"]], smooth=False)

    # ---------------- 5. Lòng Hang Đồng Phay Ấm, Thềm Trú Ẩn Tự Nhiên, 4 Trụ Vòm Đồng & 5 Tia Nắng (`crop c3`) ----------------
    bm_cf = bmesh.new()
    ret_cf = bmesh.ops.create_icosphere(bm_cf, subdivisions=4, radius=1.0)
    for v in ret_cf["verts"]:
        px, py, pz = v.co.x, v.co.y, v.co.z
        wx = 0.4 + px * 6.1 - py * 1.5
        wy = 7.0 + py * 4.0 + px * 1.0
        rise = 0.42 * float(np.clip((wy - 3.8) / 6.2, 0.0, 1.0))
        wz = (1.52 + rise) if pz >= 0.0 else 1.04
        v.co = Vector((wx, wy, wz))
    bmesh.ops.triangulate(bm_cf, faces=bm_cf.faces[:])
    _uv_box(bm_cf, 0.22)
    bmesh.ops.recalc_face_normals(bm_cf, faces=bm_cf.faces[:])
    _bm_to_obj(scene, "CW_cave_brass_floor", bm_cf, parent, [mats["cave_brass_floor"]], smooth=True)

    bm_shl = bmesh.new()
    for sc, sr, srot in [
        (( 3.35, 3.85, 1.24), (2.20, 1.15, 0.20), -18.0),
        (( 1.95, 5.15, 1.42), (2.55, 1.32, 0.22), -20.0),
        ((-1.15, 6.70, 1.76), (2.25, 1.65, 0.28),  12.0),
        (( 5.85, 2.85, 1.38), (1.45, 1.05, 0.24),  22.0),
        (( 6.35, 3.85, 1.62), (1.35, 1.05, 0.26),  18.0),
    ]:
        ret_s = bmesh.ops.create_icosphere(bm_shl, subdivisions=3, radius=1.0)
        ca, sa = math.cos(math.radians(srot)), math.sin(math.radians(srot))
        for v in ret_s["verts"]:
            th_s = math.atan2(v.co.y, v.co.x)
            jag = 1.0 + 0.09 * math.sin(4.0 * th_s + sc[0])
            lx, ly = v.co.x * sr[0] * jag, v.co.y * sr[1] * jag
            lz = sr[2] * (v.co.z ** 0.32) if v.co.z >= 0.0 else -0.36 * ((-v.co.z) ** 0.55)
            v.co = Vector((sc[0] + lx * ca - ly * sa, sc[1] + lx * sa + ly * ca, sc[2] + lz))
    bmesh.ops.triangulate(bm_shl, faces=bm_shl.faces[:])
    _uv_box(bm_shl, 0.28)
    bmesh.ops.recalc_face_normals(bm_shl, faces=bm_shl.faces[:])
    _bm_to_obj(scene, "CW_cave_shelter_ledge", bm_shl, parent, [mats["cave_brass_warm"]], smooth=False)

    bm_cp = bmesh.new()
    for px_c, py_c, z_lo, z_hi, r_base in [
        (-0.85, 2.55, 1.15, 8.95, 0.56),
        ( 7.65, 2.65, 1.15, 8.75, 0.54),
        (-2.85, 5.35, 1.45, 7.65, 0.36),
        ( 7.65, 4.35, 1.45, 7.55, 0.36),
    ]:
        n_r, n_s = 15, 16
        rings_p = []
        for ri in range(n_r):
            t = ri / (n_r - 1)
            zz = z_lo + t * (z_hi - z_lo)
            collar = 1.24 if ri in (1, 2, 6, 10, 12, 13) else 0.88
            rr = r_base * collar * (1.0 + 0.25 * abs(t - 0.5))
            rings_p.append([bm_cp.verts.new((px_c + rr * math.cos(math.tau * k / n_s), py_c + rr * math.sin(math.tau * k / n_s), zz)) for k in range(n_s)])
        for ri in range(n_r - 1):
            mi = 1 if ri in (1, 6, 12) else 0
            for k in range(n_s):
                k2 = (k + 1) % n_s
                f = bm_cp.faces.new((rings_p[ri][k], rings_p[ri][k2], rings_p[ri + 1][k2], rings_p[ri + 1][k]))
                f.material_index = mi
        vb = bm_cp.verts.new((px_c, py_c, z_lo - 0.05))
        vt = bm_cp.verts.new((px_c, py_c, z_hi + 0.05))
        for k in range(n_s):
            k2 = (k + 1) % n_s
            bm_cp.faces.new((rings_p[0][k2], rings_p[0][k], vb))
            bm_cp.faces.new((rings_p[-1][k], rings_p[-1][k2], vt))

    bmesh.ops.triangulate(bm_cp, faces=bm_cp.faces[:])
    _uv_box(bm_cp, 0.32)
    bmesh.ops.recalc_face_normals(bm_cp, faces=bm_cp.faces[:])
    _bm_to_obj(scene, "CW_cave_pillars_and_arches", bm_cp, parent, [mats["aged_bronze"], mats["brass_gold"]], smooth=True)

    bm_sb = bmesh.new()
    uv_sb = bm_sb.loops.layers.uv.verify()
    cam_dir = Vector((lay.HERO_CAM_XY[0], lay.HERO_CAM_XY[1], 0.25)).normalized()
    for top_pt, bot_pt, r_top, r_bot in lay.SUNBEAMS_SPEC:
        p_top = Vector(top_pt)
        p_bot = Vector(bot_pt)
        w_dir = (p_top - p_bot).normalized()
        base_side = w_dir.cross(cam_dir).normalized()
        ortho_side = w_dir.cross(base_side).normalized()
        for ang_plane in (0.0, 58.0, -58.0):
            ar = math.radians(ang_plane)
            s_vec = (base_side * math.cos(ar) + ortho_side * math.sin(ar)).normalized()
            n_u = 7
            row_b = [bm_sb.verts.new(p_bot + s_vec * (((iu / (n_u - 1)) * 2.0 - 1.0) * r_bot)) for iu in range(n_u)]
            row_t = [bm_sb.verts.new(p_top + s_vec * (((iu / (n_u - 1)) * 2.0 - 1.0) * r_top)) for iu in range(n_u)]
            for iu in range(n_u - 1):
                f = bm_sb.faces.new((row_b[iu], row_b[iu + 1], row_t[iu + 1], row_t[iu]))
                u0, u1 = iu / (n_u - 1), (iu + 1) / (n_u - 1)
                for lp, uv_c in zip(f.loops, ((u0, 0.02), (u1, 0.02), (u1, 0.98), (u0, 0.98))):
                    lp[uv_sb].uv = uv_c
    bmesh.ops.recalc_face_normals(bm_sb, faces=bm_sb.faces[:])
    _bm_to_obj(scene, "CW_cave_sunbeams", bm_sb, parent, [mats["sunbeam"]], smooth=True)

    # ---------------- 6. 14 Mũi Khoan Vít Xoắn Đôi Thạch Nhũ Neo Chặt Vào Vòm Trần Đặc (`CW_ceiling_auger_0..13`) ----------------
    auger_spinners: list[tuple[bpy.types.Object, int]] = []
    floating_augers: list[str] = []
    top_exposed_augers: list[str] = []
    gear_map = {g["id"]: g for g in spec["gears"]}
    spin_map = {s["part"]: int(s["turns_per_idle"]) for s in spec["spinners"]}

    ceiling_auger_specs = [
        ( 0.90, 2.45, 2.35, 0.24),
        ( 2.10, 2.25, 3.15, 0.34),
        ( 3.45, 2.15, 2.45, 0.26),
        ( 4.85, 2.15, 3.95, 0.46),
        ( 6.25, 2.20, 2.85, 0.32),
        ( 7.55, 2.35, 2.20, 0.23),
        ( 0.65, 3.85, 2.55, 0.28),
        ( 2.25, 3.65, 3.25, 0.35),
        ( 5.25, 3.55, 3.10, 0.34),
        ( 6.65, 3.75, 2.40, 0.26),
        (-0.35, 5.45, 2.35, 0.25),
        ( 1.15, 5.35, 2.75, 0.29),
        ( 0.45, 7.45, 2.25, 0.24),
        ( 1.95, 8.20, 2.40, 0.26),
    ]

    bpy.context.view_layer.update()
    inv_cl = ob_cliffs.matrix_world.inverted()
    m3_cl = ob_cliffs.matrix_world.to_3x3()

    for ai, (ax0, ay0, alen, arad) in enumerate(ceiling_auger_specs):
        chosen = None
        for step_k in range(12):
            cx = ax0
            cy = ay0 + 0.30 * step_k
            if lay.skylight_shaft_distance(cx, cy, 9.2) < 1.65:
                continue
            hit_u, loc_u, nrm_u, _ = ob_cliffs.ray_cast(inv_cl @ Vector((cx, cy, 4.6)), Vector((0.0, 0.0, 1.0)), distance=8.5)
            hit_d, loc_d, _nrm_d, _ = ob_cliffs.ray_cast(inv_cl @ Vector((cx, cy, 25.0)), Vector((0.0, 0.0, -1.0)), distance=20.0)
            if not (hit_u and hit_d):
                continue
            z_ceil_bot = float((ob_cliffs.matrix_world @ loc_u).z)
            z_roof_top = float((ob_cliffs.matrix_world @ loc_d).z)
            wn_u = (m3_cl @ nrm_u).normalized()
            rim_ok = True
            min_roof_rim = z_roof_top
            for dx_r, dy_r in ((0.36, 0.0), (-0.36, 0.0), (0.0, 0.36), (0.0, -0.36)):
                hd_r, ld_r, _, _ = ob_cliffs.ray_cast(inv_cl @ Vector((cx + dx_r, cy + dy_r, 25.0)), Vector((0.0, 0.0, -1.0)), distance=20.0)
                if not hd_r:
                    rim_ok = False
                    break
                zr_r = float((ob_cliffs.matrix_world @ ld_r).z)
                if zr_r < z_ceil_bot + 1.05:
                    rim_ok = False
                    break
                min_roof_rim = min(min_roof_rim, zr_r)
            if rim_ok and wn_u.z < -0.14 and 6.0 <= z_ceil_bot <= 11.4 and (min_roof_rim - z_ceil_bot) >= 1.25:
                chosen = (cx, cy, z_ceil_bot, min_roof_rim)
                break

        part_nm = f"CW_ceiling_auger_{ai}"
        if chosen is None:
            floating_augers.append(part_nm)
            continue

        cx, cy, z_ceil_bot, min_roof_rim = chosen
        z_anchor = min(z_ceil_bot + 0.26, min_roof_rim - 0.85)
        actual_len = min(alen + 0.15, max(1.55, z_anchor - 4.15))
        helix_turns = 4.5 if ai == 3 else 3.5

        me_aug = build_tapered_double_helix_auger_mesh(
            f"{part_nm}_mesh",
            actual_len,
            arad,
            helix_turns,
            [mats["copper_armor"], mats["brass_gold"]],
        )
        ob_aug = bpy.data.objects.new(part_nm, me_aug)
        ob_aug.rotation_mode = "QUATERNION"
        ob_aug.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        ob_aug.parent = root
        ob_aug.location = (cx, cy, z_anchor)
        scene.collection.objects.link(ob_aug)
        auger_spinners.append((ob_aug, spin_map.get(part_nm, 2)))

        gid_col = f"g_auger_collar_{ai}"
        if gid_col in gear_map:
            gear_map[gid_col]["center_m"] = [round(cx, 4), round(cy, 4), round(z_ceil_bot - 0.30, 4)]

        for v_chk in me_aug.vertices:
            wx_c, wy_c, wz_c = cx + v_chk.co.x, cy + v_chk.co.y, z_anchor + v_chk.co.z
            hd_c, ld_c, _, _ = ob_cliffs.ray_cast(inv_cl @ Vector((wx_c, wy_c, 25.0)), Vector((0.0, 0.0, -1.0)), distance=20.0)
            if (not hd_c) or float((ob_cliffs.matrix_world @ ld_c).z) <= wz_c + 0.15:
                top_exposed_augers.append(part_nm)
                break

    # ---------------- 7. Thảm Thực Vật Nhiệt Đới Nam Bộ Xanh Tươi & Dây Leo Cáp Đồng ----------------
    _build_clockwork_tropical_flora(ctx, parent, ob_cliffs, ob_plates, peak_objs)

    cavern_info = {
        "auger_count": len(auger_spinners),
        "floating_augers": floating_augers,
        "top_exposed_augers": top_exposed_augers,
        "skylight_crag_count": crag_count,
        "skylight_tilt_deg": round(math.degrees(math.acos(lay.skylight_axis_unit()[2])), 2),
    }
    return auger_spinners, cavern_info


def _build_clockwork_tropical_flora(
    ctx,
    parent: bpy.types.Object,
    cliffs_ob: bpy.types.Object,
    plates_ob: bpy.types.Object,
    peak_objs: list[bpy.types.Object],
) -> None:
    scene = ctx.scene
    mats = ctx.mats

    taro_grp = bpy.data.objects.new("CW_taro_clumps", None)
    taro_grp.parent = parent
    scene.collection.objects.link(taro_grp)
    taro_meshes = [rp._build_taro_clump_mesh(f"CW_taro_var_{v}", 100 + v, scale=1.0) for v in range(3)]
    for mt in taro_meshes:
        mt.materials.append(mats["taro_leaf"])

    taro_spots = [
        (-16.6, -10.8, 1.54, 36.0, 0),
        (-10.8,  -7.4, 1.68, 42.0, 1),
        (-13.8, -12.6, 1.26, 30.0, 2),
        (-19.2, -13.2, 1.18, 45.0, 0),
        ( -7.2,  -9.8, 1.22, 34.0, 1),
        ( -8.8,  -4.8, 1.24, 40.0, 2),
        (+17.2,  +3.6, 1.52, 28.0, 0),
        (+19.4,  +2.0, 1.34, 22.0, 1),
        (+14.4,  +2.6, 1.32, 35.0, 2),
        (+11.6,  +1.6, 1.24, 42.0, 1),
        (+18.8,  +6.0, 1.20, 26.0, 2),
    ]
    for idx, (tx_c, ty_c, tsc, trz, tvar) in enumerate(taro_spots):
        ob_t = bpy.data.objects.new(f"CW_taro_clump_{idx}", taro_meshes[tvar])
        ob_t.rotation_mode = "XYZ"
        ob_t.parent = taro_grp
        ob_t.location = (tx_c, ty_c, cw_ground_height(tx_c, ty_c) - 0.04)
        ob_t.rotation_euler = (0.0, 0.0, math.radians(trz))
        ob_t.scale = (tsc, tsc, tsc)
        scene.collection.objects.link(ob_t)

    fern_grp = bpy.data.objects.new("CW_fern_clumps", None)
    fern_grp.parent = parent
    scene.collection.objects.link(fern_grp)
    fern_meshes = [rp._build_fern_clump_mesh(f"CW_fern_var_{v}", 200 + v, scale=1.0) for v in range(3)]
    for mf in fern_meshes:
        mf.materials.append(mats["fern_leaf"])

    fern_spots = [
        (14.8,  1.2, 1.65,  18.0, 0), (12.6,  0.4, 1.48,  42.0, 1), (17.2,  0.6, 1.50, -22.0, 2),
        (10.8, -0.4, 1.30,  60.0, 0), (19.4, -0.8, 1.26,  12.0, 1), (14.2, -1.4, 1.24, -36.0, 2),
        (16.4,  4.8, 1.40,  28.0, 0), (19.6,  4.6, 1.26,  52.0, 1), ( 9.2,  1.2, 1.28, -16.0, 2),
        (-1.8, -5.8, 1.18,  20.0, 0), (-4.4, -7.4, 1.24, -30.0, 1), (-7.8, -8.2, 1.32,  48.0, 2),
        (-8.6,-12.8, 1.26,  12.0, 0), (-12.2,-10.4,1.34, -15.0, 1), (-15.2,-14.2,1.24,  36.0, 2),
        (-18.6,-15.2,1.14,  70.0, 0), (-5.2,-13.8, 1.16, -42.0, 1), ( 0.2, -3.8, 1.04,  25.0, 2),
        (-2.8, -9.8, 1.12,  15.0, 0), ( 8.4, -0.2, 1.15,  30.0, 1),
    ]
    for idx, (fx, fy, fsc, frz, fvar) in enumerate(fern_spots):
        ob_f = bpy.data.objects.new(f"CW_fern_clump_{idx}", fern_meshes[fvar])
        ob_f.rotation_mode = "XYZ"
        ob_f.parent = fern_grp
        ob_f.location = (fx, fy, cw_ground_height(fx, fy) - 0.04)
        ob_f.rotation_euler = (0.0, 0.0, math.radians(frz))
        ob_f.scale = (fsc, fsc, fsc)
        scene.collection.objects.link(ob_f)

    orc_grp = bpy.data.objects.new("CW_orchid_clusters", None)
    orc_grp.parent = parent
    scene.collection.objects.link(orc_grp)
    orc_meshes = [rp._build_orchid_cluster_mesh(f"CW_orc_var_{v}", 300 + v, scale=1.0) for v in range(2)]
    for mo in orc_meshes:
        mo.materials.append(mats["fern_leaf"])
        mo.materials.append(mats["orchid_petal"])

    orchid_spots = [
        (-3.2, -12.4, 1.18,  32.0, 0), (-1.4, -10.8, 1.08,  45.0, 1),
        (-5.8, -11.6, 1.05,  22.0, 0), (-0.8,  -6.8, 1.02,  38.0, 1),
        (13.6,  -1.8, 1.18,  28.0, 0), (15.8,  -1.2, 1.12,  16.0, 1),
        (11.4,  -1.2, 1.04,  42.0, 0), (17.8,  -0.6, 1.05,  20.0, 1),
    ]
    for idx, (ox, oy, osc, orz, ovar) in enumerate(orchid_spots):
        ob_o = bpy.data.objects.new(f"CW_orchid_cluster_{idx}", orc_meshes[ovar])
        ob_o.rotation_mode = "XYZ"
        ob_o.parent = orc_grp
        ob_o.location = (ox, oy, cw_ground_height(ox, oy) - 0.03)
        ob_o.rotation_euler = (0.0, 0.0, math.radians(orz))
        ob_o.scale = (osc, osc, osc)
        scene.collection.objects.link(ob_o)

    ct_grp = bpy.data.objects.new("CW_cliff_canopy_trees", None)
    ct_grp.parent = parent
    scene.collection.objects.link(ct_grp)

    ct_glb = PARTS_DIR / "e2r_canopy_tree.glb"
    bpy.ops.import_scene.gltf(filepath=str(ct_glb))
    imp_ct = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    ct_src = imp_ct[0]
    rp._grade_imported_foliage_materials(ct_src, leaf_gain=(0.62, 0.88, 0.50))

    bpy.context.view_layer.objects.active = ct_src
    m_dec_h = ct_src.modifiers.new("DecH", "DECIMATE")
    m_dec_h.decimate_type = "COLLAPSE"
    m_dec_h.ratio = min(1.0, 14000.0 / max(len(ct_src.data.polygons), 1))
    bpy.ops.object.modifier_apply(modifier=m_dec_h.name)
    ct_hero_me = ct_src.data
    ct_hero_me.name = "CW_canopy_hero_mesh"

    ct_lod = ct_src.copy()
    ct_lod.data = ct_hero_me.copy()
    ct_lod.data.name = "CW_canopy_lod_mesh"
    scene.collection.objects.link(ct_lod)
    bpy.context.view_layer.objects.active = ct_lod
    m_dec_l = ct_lod.modifiers.new("DecL", "DECIMATE")
    m_dec_l.decimate_type = "COLLAPSE"
    m_dec_l.ratio = min(1.0, 1850.0 / max(len(ct_lod.data.polygons), 1))
    bpy.ops.object.modifier_apply(modifier=m_dec_l.name)
    ct_lod_me = ct_lod.data
    bpy.data.objects.remove(ct_lod, do_unlink=True)
    for o in list(imp_ct):
        bpy.data.objects.remove(o, do_unlink=True)

    canopy_placements = [
        ( 17.6,   1.8, 5.8, 0.92,  38.0, True),
        (-13.8, -11.2, 3.8, 0.88,  25.0, False),
        (-19.2, -13.0, 4.6, 0.98,  32.0, True),
        (-16.0, -12.0, 4.8, 1.00,  45.0, False),
        (-13.2,  -9.8, 4.7, 0.98,  14.0, False),
        (-15.2,  -6.6, 4.7, 1.00,  22.0, False),
        (-13.6,  -3.2, 4.8, 0.98,  64.0, False),
        (-14.2,  +2.4, 4.7, 1.00,  15.0, False),
        (-11.8,  +6.8, 4.7, 0.98,  78.0, False),
        # Rừng cây nhiệt đới mọc ngay sát sau đá vòm trán cửa hang (`mtn_center_peaks_and_arch.png`!):
        ( -6.8,  +6.4, 4.6, 1.02,  36.0, False),
        ( -3.0,  +5.8, 4.6, 1.04, -20.0, False),
        ( +0.8,  +5.6, 4.6, 1.04,  42.0, False),
        ( +4.6,  +5.8, 4.5, 1.02,  18.0, False),
        ( +8.4,  +5.6, 4.6, 1.02, -32.0, False),
        ( -2.8,  +9.4, 4.8, 1.02,  14.0, False),
        ( +1.8,  +9.4, 4.8, 1.02, -26.0, False),
        ( +6.4,  +9.2, 4.7, 1.00,  44.0, False),
        # Thềm đỉnh vách phải (`mtn_right_peaks_and_cliff.png`):
        (+10.4,  +2.8, 4.6, 1.02,  12.0, False),
        (+13.4,  +3.0, 4.8, 1.02,  48.0, False),
        (+16.4,  +3.4, 4.7, 1.00,  55.0, False),
        (+14.8,  +6.4, 4.7, 1.00,  18.0, False),
        (+17.8,  +5.8, 4.4, 0.98,  72.0, False),
        # Viền cây mặt hậu:
        (-18.6, +13.6, 4.1, 1.08,  55.0, False),
        (-13.8, +14.2, 4.2, 1.08,  22.0, False),
        ( -8.6, +14.4, 4.2, 1.06, -18.0, False),
        ( +9.6, +14.4, 4.1, 1.06,  28.0, False),
        (+19.0, +12.6, 4.1, 1.06,  75.0, False),
    ]
    bpy.context.view_layer.update()
    cliff_surfaces = [cliffs_ob, plates_ob]
    cliff_invs = [(ob, ob.matrix_world.inverted()) for ob in cliff_surfaces]

    for idx, (cx, cy, ch, w_mul, crz, is_hero) in enumerate(canopy_placements):
        gz_c = -999.0
        for ob_m, inv_m in cliff_invs:
            hit_c, loc_c, _, _ = ob_m.ray_cast(inv_m @ Vector((cx, cy, 16.5)), Vector((0.0, 0.0, -1.0)), distance=14.5)
            if hit_c:
                gz_c = max(gz_c, float((ob_m.matrix_world @ loc_c).z))
        if gz_c < 4.0:
            gz_c = 11.8
        gz_c = min(gz_c, 13.5)
        ob_c = bpy.data.objects.new(f"CW_canopy_tree_{idx}", ct_hero_me if is_hero else ct_lod_me)
        ob_c.rotation_mode = "XYZ"
        ob_c.parent = ct_grp
        ob_c.location = (cx, cy, gz_c - 0.35)
        ob_c.rotation_euler = (0.0, 0.0, math.radians(crz))
        ob_c.scale = (ch * 0.94 * w_mul, ch * 0.94 * w_mul, ch)
        scene.collection.objects.link(ob_c)

    sh_mat = rp._bake_shrub_foliage_material()
    sh_mat.name = "CW_mountain_shrub_atlas"
    bm_sh = bmesh.new()
    uv_sh = bm_sh.loops.layers.uv.verify()
    rng_sh = random.Random(20261208)

    all_mtn = [cliffs_ob, plates_ob] + list(peak_objs)
    all_invs = [(ob, ob.matrix_world.inverted()) for ob in all_mtn]

    for xv in np.linspace(-20.4, 20.4, 48):
        for yv in np.linspace(-14.2, 15.0, 38):
            sx = float(xv) + rng_sh.uniform(-0.30, 0.30)
            sy = float(yv) + rng_sh.uniform(-0.30, 0.30)
            if lay.is_near_skylight_mouth_xy(sx, sy, margin=0.45):
                continue
            if math.hypot(sx - lay.DAU_RAI_XY[0], sy - lay.DAU_RAI_XY[1]) < 3.6:
                continue
            # Để lộ sạch mặt trước đá vòm giáp trán cửa hang, phủ bụi cây rậm rạp từ y >= 2.8 trở ra sau!
            if -1.5 <= sx <= 11.8 and sy <= 2.65:
                continue
            best_z = -999.0
            best_n = None
            hit_peak = False
            for ob_m, inv_m in all_invs:
                hit_s, loc_s, nrm_s, _ = ob_m.ray_cast(inv_m @ Vector((sx, sy, 25.0)), Vector((0.0, 0.0, -1.0)), distance=20.0)
                if hit_s:
                    wz_s = float((ob_m.matrix_world @ loc_s).z)
                    if wz_s > best_z:
                        best_z = wz_s
                        best_n = (ob_m.matrix_world.to_3x3() @ nrm_s).normalized()
                        hit_peak = ob_m in peak_objs
            if hit_peak or best_n is None or best_n.z < 0.42 or best_z < 5.2 or best_z > 13.8:
                continue
            if lay.is_in_cavern_footprint(sx, sy) > 0.05 and best_z < 10.8:
                continue
            sc_b = rng_sh.uniform(1.00, 1.75)
            root_b = Vector((sx, sy, best_z - 0.06))
            rot0 = rng_sh.uniform(0.0, math.tau)
            for k_c in range(3):
                az_c = rot0 + k_c * (math.pi / 3.0)
                sd_v = Vector((math.cos(az_c), math.sin(az_c), 0.0)) * (0.68 * sc_b)
                v0 = bm_sh.verts.new(root_b - sd_v)
                v1 = bm_sh.verts.new(root_b + sd_v)
                v2 = bm_sh.verts.new(root_b + sd_v + Vector((0, 0, 1.02 * sc_b)))
                v3 = bm_sh.verts.new(root_b - sd_v + Vector((0, 0, 1.02 * sc_b)))
                f_b = bm_sh.faces.new((v0, v1, v2, v3))
                for lp, uvc in zip(f_b.loops, ((0.04, 0.04), (0.48, 0.04), (0.48, 0.96), (0.04, 0.96))):
                    lp[uv_sh].uv = uvc
            d1 = Vector((math.cos(rot0), math.sin(rot0), 0.0)) * (0.60 * sc_b)
            d2 = Vector((-math.sin(rot0), math.cos(rot0), 0.0)) * (0.60 * sc_b)
            tc = root_b + Vector((0, 0, 0.62 * sc_b))
            ft = bm_sh.faces.new((
                bm_sh.verts.new(tc - d1 - d2),
                bm_sh.verts.new(tc + d1 - d2),
                bm_sh.verts.new(tc + d1 + d2),
                bm_sh.verts.new(tc - d1 + d2),
            ))
            for lp, uvc in zip(ft.loops, ((0.05, 0.10), (0.46, 0.10), (0.46, 0.94), (0.05, 0.94))):
                lp[uv_sh].uv = uvc

    bmesh.ops.triangulate(bm_sh, faces=bm_sh.faces[:])
    bmesh.ops.recalc_face_normals(bm_sh, faces=bm_sh.faces[:])
    _bm_to_obj(scene, "CW_mountain_shrubs", bm_sh, parent, [sh_mat], smooth=False)

    bm_vn = bmesh.new()
    vine_anchors = [
        ((-16.6, -15.1, 12.6), (-14.0, -13.3,  8.6), 1.35),
        ((-14.0, -13.3, 12.4), (-10.6, -10.0,  8.4), 1.65),
        ((-16.2, -15.2,  9.2), (-12.4, -11.8,  8.8), 0.85),
        ((-18.2, -15.4, 12.5), (-18.0, -15.5,  6.8), 0.18),
        (( +2.4,  -1.0, 12.2), ( +2.4,  -1.1,  8.2), 0.12),
        (( +3.0,  -1.0, 12.3), ( +3.0,  -1.1,  8.5), 0.10),
        (( +5.8,  -1.0, 12.4), ( +8.6,  -0.6,  9.1), 1.15),
        (( +7.2,  -0.9, 12.1), ( +7.2,  -1.0,  7.7), 0.14),
        (( +8.8,  -0.6, 11.2), (+11.0,  -0.1,  7.3), 0.95),
        ((+13.4,  -0.8, 12.0), (+13.5,  -0.9,  6.8), 0.18),
        ((+16.4,  -0.9, 11.9), (+16.5,  -1.0,  6.5), 0.18),
    ]
    from _nambo_clockwork_tree import _add_closed_tapered_tube
    for p0_t, p1_t, sag in vine_anchors:
        p0, p1 = Vector(p0_t), Vector(p1_t)
        pts_v = []
        for si in range(11):
            t = si / 10.0
            pm = p0.lerp(p1, t)
            pm.z -= sag * math.sin(t * math.pi)
            pts_v.append(pm)
        _add_closed_tapered_tube(bm_vn, pts_v, [0.052] * 11, n_seg=6, mat_idx_fn=lambda _t: 0)
    bmesh.ops.triangulate(bm_vn, faces=bm_vn.faces[:])
    _uv_box(bm_vn, 0.45)
    bmesh.ops.recalc_face_normals(bm_vn, faces=bm_vn.faces[:])
    _bm_to_obj(scene, "CW_metallic_vines", bm_vn, parent, [mats["aged_bronze"]], smooth=True)
