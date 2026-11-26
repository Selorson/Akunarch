r"""
Bộ phận riêng của Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà (E4-B) BẢN CƠ KHÍ —
động cơ chung `assemble_mechanism_glb.py` tự gọi `build(scene, root, mech, raw)`.

Nguồn đối chiếu 1:1:
  - `concepts/great_houses_locked_3d/concept_house_e4b_meru_sanctuary_clockwork_hero.jpg`
  - `docs/p_all/wave3_design.md` (mục E4-B.4 – E4-B.7)

Chuẩn hoá CMP v2:
  1. Dãy núi thép bạc đa diện sắc cạnh (`silver_steel` + `steel_facet_mid`, phẳng `smooth=False`),
     đỉnh nhọn phía sau `z ≈ 58,8 m` thấp hơn hẳn Đại tháp Shikhara mạ vàng (`z ≈ 72,2 m`).
  2. Hộp bệ thép vát góc bát giác `56,4 × 56,4 × 7,6 m` (boong trên thép xám viền đồng rỗng giữa, KHÔNG đậy tấm đồng kín!),
     khoét sâu 2 khoang mặt tiền (trái & phải) lộ rõ 2 chồng đại bánh răng đồng nằm ngang 4 tầng (`Ø 6,9 m`)
     quay đồng bộ cùng `g_sl1..3` / `g_sr1..3`, cụm 3 đường ống đồng đỏ uốn chữ U có đai kẹp đồng,
     và hốc mũi trước lộ trống bánh đà vàng nhiều tầng trên `g_fly` 80T.
  3. Tủ kính bát giác khung đồng kính trong mờ (`BLENDED`) tại mũi trước `(22.2, -22.0)` kèm mặt số `g_dial` & `CW_dial_pointer`.
  4. Giàn cắt kéo chữ X đôi 3 hàng bằng thép bạc bản dày (`0,96 m`) + vít me thép sáng nâng Cụm đền trái `+4,0 m` (`26 -> 30 m`).
  5. Chồng 3 đĩa bánh răng đồng xoay dưới Miếu thấp trước-phải (`CW_lower_shrine_turntable`) và cặp đại bánh răng nan hoa
     `g_sp1 64T` (`Ø 5,61 m`) + `g_sp2 48T` (`Ø 4,25 m`) lộ rõ trong hẻm núi ngay sau cầu thang chữ chi.
"""

from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import singularity_mount_meru_parts as mmp
import _aaa_monument_kit as kit

MM = 0.001


def _make_translucent_glass_mat(base_mat: bpy.types.Material) -> bpy.types.Material:
    base_mat.blend_method = "BLEND" if hasattr(base_mat, "blend_method") else "OPAQUE"
    if hasattr(base_mat, "surface_render_method"):
        base_mat.surface_render_method = "BLENDED"
    if base_mat.use_nodes:
        bsdf = next((n for n in base_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            for sock_name in ("Metallic", "Roughness", "Alpha"):
                sock = bsdf.inputs.get(sock_name)
                if sock is not None:
                    for lk in list(sock.links):
                        base_mat.node_tree.links.remove(lk)
            bsdf.inputs["Metallic"].default_value = 0.05
            bsdf.inputs["Roughness"].default_value = 0.10
            bsdf.inputs["Alpha"].default_value = 0.34
            if "Transmission Weight" in bsdf.inputs:
                bsdf.inputs["Transmission Weight"].default_value = 0.78
    return base_mat


def _make_warm_glow_mat(base_mat: bpy.types.Material, emit_rgb=(1.0, 0.78, 0.42), strength: float = 0.38) -> bpy.types.Material:
    if base_mat.use_nodes:
        bsdf = next((n for n in base_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (emit_rgb[0], emit_rgb[1], emit_rgb[2], 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = strength
    return base_mat


def materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    silver_steel = ph(
        "MM_cw_silver_steel", "metal_plate_02",
        base_override_linear=(0.72, 0.76, 0.83), metallic=0.68, rough_scale=0.30, rough_bias=0.03, contrast=1.22,
    )
    steel_facet_mid = ph(
        "MM_cw_steel_facet_mid", "metal_plate_02",
        base_override_linear=(0.46, 0.51, 0.59), metallic=0.72, rough_scale=0.36, rough_bias=0.04, contrast=1.28,
    )
    steel_deck = ph(
        "MM_cw_steel_deck", "metal_plate_02",
        base_override_linear=(0.35, 0.38, 0.43), metallic=0.70, rough_scale=0.40, rough_bias=0.04, contrast=1.25,
    )
    gunmetal = ph(
        "MM_cw_gunmetal", "metal_plate_02",
        base_override_linear=(0.17, 0.18, 0.20), metallic=0.72, rough_scale=0.44, rough_bias=0.04, contrast=1.30,
    )
    bay_recess = ph(
        "MM_cw_bay_recess", "rusty_metal_04",
        base_override_linear=(0.14, 0.11, 0.08), metallic=0.68, rough_scale=0.52, rough_bias=0.05, contrast=1.35,
    )
    brass_gold = ph(
        "MM_cw_brass_gold", "metal_plate_02",
        base_override_linear=(0.88, 0.66, 0.24), metallic=0.76, rough_scale=0.30, rough_bias=0.03, contrast=1.24,
    )
    brass_carved = ph(
        "MM_cw_brass_carved", "rusty_metal_04",
        base_override_linear=(0.80, 0.58, 0.20), metallic=0.74, rough_scale=0.36, rough_bias=0.04, contrast=1.30,
    )
    bronze_dark = ph(
        "MM_cw_bronze_dark", "rusty_metal_04",
        base_override_linear=(0.42, 0.31, 0.16), metallic=0.72, rough_scale=0.44, rough_bias=0.04, contrast=1.32,
    )
    copper_pipe = ph(
        "MM_cw_copper_pipe", "metal_plate_02",
        base_override_linear=(0.85, 0.40, 0.20), metallic=0.76, rough_scale=0.28, rough_bias=0.03, contrast=1.20,
    )
    cabinet_glass = _make_translucent_glass_mat(ph(
        "MM_cw_cabinet_glass", "painted_plaster_wall",
        base_override_linear=(0.62, 0.80, 0.88), metallic=0.05, rough_scale=0.14, contrast=0.65,
    ))
    bay_warm_glow = _make_warm_glow_mat(ph(
        "MM_cw_bay_glow", "metal_plate_02",
        base_override_linear=(0.92, 0.72, 0.34), metallic=0.30, rough_scale=0.35,
    ), emit_rgb=(1.0, 0.78, 0.42), strength=0.38)
    ruby = ph(
        "MM_cw_ruby", "metal_plate_02",
        base_override_linear=(0.56, 0.04, 0.08), metallic=0.22, rough_scale=0.24,
    )
    return {
        "sandstone_gold": brass_gold,
        "sandstone_carved": brass_carved,
        "sandstone_dark": bronze_dark,
        "gold_finial": brass_gold,
        "mountain_rock": silver_steel,
        "steel_facet_mid": steel_facet_mid,
        "cliff_slate": gunmetal,
        "snow": silver_steel,
        "stair_stone": brass_carved,
        "silver_steel": silver_steel,
        "steel_deck": steel_deck,
        "gunmetal": gunmetal,
        "bay_recess": bay_recess,
        "brass": brass_gold,
        "bronze": bronze_dark,
        "copper_pipe": copper_pipe,
        "cabinet_glass": cabinet_glass,
        "bay_warm_glow": bay_warm_glow,
        "ruby": ruby,
    }


def _mm(v) -> Vector:
    return Vector(v) * MM


def _prep_quat(obj: bpy.types.Object) -> bpy.types.Object:
    obj.rotation_mode = "QUATERNION"
    return obj


def _octagon_points(half_ext: float, prow_cut: float = 9.6, side_cut: float = 4.6) -> list[tuple[float, float]]:
    """Đa giác 8 cạnh vát góc: góc mũi trước (+X, -Y) vát lớn `prow_cut`, 3 góc còn lại vát sắc `side_cut`."""
    h = half_ext
    return [
        (-h + side_cut, -h),
        (h - prow_cut, -h),
        (h, -h + prow_cut),
        (h, h - side_cut),
        (h - side_cut, h),
        (-h + side_cut, h),
        (-h, h - side_cut),
        (-h, -h + side_cut),
    ]


def _build_octagon_slab(
    ctx: mmp.Ctx, name: str, half_ext: float, z0: float, z1: float, mat: str, parent: bpy.types.Object,
    prow_cut: float = 9.6, side_cut: float = 4.6, uv: float = 0.22,
) -> bpy.types.Object:
    pts = _octagon_points(half_ext, prow_cut=prow_cut, side_cut=side_cut)
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]
    top = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    return mmp._finish(ctx, bm, name, mat, parent, uv_scale=uv, smooth=False)


def _build_octagon_ring_trim(
    ctx: mmp.Ctx, name: str, half_out: float, rim_width: float, z0: float, z1: float,
    mat: str, parent: bpy.types.Object, prow_cut: float = 9.6, side_cut: float = 4.6,
) -> bpy.types.Object:
    """Viền đồng bát giác RỖNG GIỮA (chỉ chạy quanh mép bệ, tuyệt đối không che mặt boong thép!)."""
    p_out = _octagon_points(half_out, prow_cut=prow_cut, side_cut=side_cut)
    p_in = _octagon_points(half_out - rim_width, prow_cut=prow_cut - 0.42 * rim_width, side_cut=side_cut - 0.42 * rim_width)
    bm = bmesh.new()
    bo = [bm.verts.new((x, y, z0)) for x, y in p_out]
    to = [bm.verts.new((x, y, z1)) for x, y in p_out]
    bi = [bm.verts.new((x, y, z0)) for x, y in p_in]
    ti = [bm.verts.new((x, y, z1)) for x, y in p_in]
    n = len(p_out)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bo[i], bo[j], to[j], to[i]])
        bm.faces.new([bi[j], bi[i], ti[i], ti[j]])
        bm.faces.new([to[i], to[j], ti[j], ti[i]])
        bm.faces.new([bi[i], bi[j], bo[j], bo[i]])
    return mmp._finish(ctx, bm, name, mat, parent, uv_scale=0.30, smooth=False)


def _build_toothed_drum_ring(
    ctx: mmp.Ctx, name: str, r_outer: float, r_inner: float, z0: float, z1: float,
    n_teeth: int, mat: str, parent: bpy.types.Object,
) -> bpy.types.Object:
    """Vành bánh răng/trống đồng khía răng sắc nét gắn đồng trục vào gear động học (quay 100% theo solve_kinematics)."""
    bm = bmesh.new()
    m_pts = n_teeth * 2
    tooth_depth = min(0.28, r_outer * 0.085)
    pts_2d = []
    for k in range(m_pts):
        ang = 2.0 * math.pi * k / m_pts
        rr = r_outer if (k % 2 == 0) else (r_outer - tooth_depth)
        pts_2d.append((rr * math.cos(ang), rr * math.sin(ang)))
    in_2d = [(r_inner * math.cos(2.0 * math.pi * k / m_pts), r_inner * math.sin(2.0 * math.pi * k / m_pts)) for k in range(m_pts)]

    bo = [bm.verts.new((x, y, z0)) for x, y in pts_2d]
    to = [bm.verts.new((x, y, z1)) for x, y in pts_2d]
    bi = [bm.verts.new((x, y, z0)) for x, y in in_2d]
    ti = [bm.verts.new((x, y, z1)) for x, y in in_2d]
    for k in range(m_pts):
        kn = (k + 1) % m_pts
        bm.faces.new([bo[k], bo[kn], to[kn], to[k]])
        bm.faces.new([bi[kn], bi[k], ti[k], ti[kn]])
        bm.faces.new([to[k], to[kn], ti[kn], ti[k]])
        bm.faces.new([bi[k], bi[kn], bo[kn], bo[k]])
    ob = mmp._finish(ctx, bm, name, mat, parent, uv_scale=0.36, smooth=False)
    ob.matrix_local = Matrix.Identity(4)
    return ob


def _build_u_copper_pipe(
    ctx: mmp.Ctx, name: str, waypoints: list[tuple[float, float, float]], radius: float, parent: bpy.types.Object
) -> bpy.types.Object:
    """Ống đồng đỏ tròn uốn cong chữ U liên tục qua danh sách điểm."""
    bm = bmesh.new()
    n_seg = 12
    pts = [Vector(p) for p in waypoints]
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = ((pts[i] - pts[i - 1]).normalized() + (pts[i + 1] - pts[i]).normalized()).normalized()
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
            bm.faces.new([a[k], b[k], b[kn], a[kn]])
    c0 = bm.verts.new(pts[0])
    c1 = bm.verts.new(pts[-1])
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        bm.faces.new([c0, rings[0][kn], rings[0][k]])
        bm.faces.new([c1, rings[-1][k], rings[-1][kn]])
    return mmp._finish(ctx, bm, name, "copper_pipe", parent, uv_scale=0.55, smooth=True)


def _reskin_and_enrich_kinematic_gears(ctx: mmp.Ctx):
    """Đổi toàn bộ bánh răng sang đồng mạ vàng sáng & trục sang thép bạc sáng, đồng thời gắn các tầng vành bánh răng đồng trục."""
    for ob in list(ctx.scene.objects):
        if ob.type != "MESH":
            continue
        if ob.name.startswith("CW_g_"):
            mat_use = ctx.mats["brass"] if "in" not in ob.name else ctx.mats["bronze"]
            for i in range(len(ob.data.materials)):
                ob.data.materials[i] = mat_use
        elif ob.name.startswith("CW_s_") or ob.name.startswith("CW_ls_"):
            for i in range(len(ob.data.materials)):
                ob.data.materials[i] = ctx.mats["silver_steel"]

    # Gắn chồng 5 tầng đại bánh răng nằm ngang Ø 6,8 m đồng trục vào g_sl2 & g_sr2 (g_ob.location.z = 2,70 m -> z_world = 1,28..6,18 m!)
    for gid in ("CW_g_sl2", "CW_g_sr2"):
        g_ob = ctx.scene.objects.get(gid)
        if g_ob is None:
            continue
        tiers = (
            ("tier0", 3.38, 1.05, -1.42, -0.88, 64, "brass"),
            ("tier1", 3.16, 0.95, -0.58, -0.20, 56, "bronze"),
            ("tier2", 3.42, 1.05, +0.36, +0.92, 64, "brass"),
            ("tier3", 3.20, 0.95, +1.22, +1.78, 56, "brass"),
            ("tier4", 3.36, 1.00, +2.08, +2.64, 60, "bronze"),
            ("tier5", 3.05, 0.90, +2.92, +3.46, 54, "brass"),
        )
        for tname, ro, ri, z0, z1, nt, mk in tiers:
            _build_toothed_drum_ring(ctx, f"{gid}_{tname}", ro, ri, z0, z1, nt, mk, g_ob)

    # Gắn thêm tầng trống đồng phụ trên g_sl1, g_sr1 (z=2,70 m) & g_sl3, g_sr3 (z=4,45 m)
    for gid in ("CW_g_sl1", "CW_g_sr1"):
        g_ob = ctx.scene.objects.get(gid)
        if g_ob is None:
            continue
        _build_toothed_drum_ring(ctx, f"{gid}_drum_a", 2.32, 0.72, +1.05, +1.62, 48, "bronze", g_ob)
        _build_toothed_drum_ring(ctx, f"{gid}_drum_b", 2.45, 0.72, +2.05, +2.62, 48, "brass", g_ob)
    for gid in ("CW_g_sl3", "CW_g_sr3"):
        g_ob = ctx.scene.objects.get(gid)
        if g_ob is None:
            continue
        _build_toothed_drum_ring(ctx, f"{gid}_drum_a", 2.32, 0.72, -2.85, -2.28, 48, "bronze", g_ob)
        _build_toothed_drum_ring(ctx, f"{gid}_drum_b", 2.45, 0.72, -1.80, -1.22, 48, "brass", g_ob)

    # Gắn trống bánh đà đồng mạ vàng tiện bậc nổi bật trên `CW_g_fly` tại hốc mũi trước (22.2, -22.2, z=2.60 m -> z_world=1,28..6,65 m)
    fly_ob = ctx.scene.objects.get("CW_g_fly")
    if fly_ob is not None:
        drum = mmp.lathe(
            ctx, "CW_flywheel_stepped_drum",
            [
                (0.0, -1.32), (2.28, -1.32), (2.36, -0.96), (2.10, -0.68),
                (0.88, -0.58), (0.65, 0.45), (1.75, 0.55), (1.82, 0.92),
                (1.38, 1.05), (0.56, 1.15), (0.56, 3.75), (1.10, 3.88), (0.0, 4.05),
            ],
            "brass", fly_ob, segments=32,
        )
        drum.matrix_local = Matrix.Identity(4)

    # Gắn vành đồng sáng tăng độ dày thị giác cho cặp đại bánh răng sườn núi g_sp1, g_sp2
    for gid, rad in (("CW_g_sp1", 2.78), ("CW_g_sp2", 2.10)):
        sp_ob = ctx.scene.objects.get(gid)
        if sp_ob is not None:
            _build_toothed_drum_ring(ctx, f"{gid}_rim_boost", rad, rad * 0.74, -0.24, 0.24, 48, "brass", sp_ob)


def build_two_bay_steel_base_box(ctx: mmp.Ctx, parent: bpy.types.Object) -> bpy.types.Object:
    """
    Hộp bệ thép bát giác vát góc 56,4 × 56,4 × 7,6 m:
      - Mặt boong trên bằng thép xám `steel_deck`, gờ viền đồng rỗng giữa chạy quanh mép bát giác.
      - Khoang hở sâu Mặt Trái (`y = -28,0 -> -18,8 m`, `x = -20,2 .. +15,8 m`) và Mặt Phải (`x = +28,0 -> +18,8 m`, `y = -15,8 .. +20,2 m`)
        viền khung đồng thau tán đinh, lộ trọn chồng đại bánh răng đồng 5 tầng & cụm 3 ống đồng đỏ chữ U.
      - Hốc mở mũi trước vát 45° lộ trống bánh đà vàng `CW_flywheel_stepped_drum` ngay dưới tủ kính 8 cạnh.
    """
    g = mmp.group(ctx, "CW_two_bay_base_box", parent)
    z_top = mmp.Z_CW_BOX_TOP  # 7.6 m

    # 1. Đáy thép sẫm + boong thép xám phía trên + gờ viền đồng rỗng giữa quanh chu vi bát giác
    _build_octagon_slab(ctx, "CW_base_floor", 28.2, 0.0, 0.76, "gunmetal", g, prow_cut=9.8, side_cut=4.6)
    _build_octagon_ring_trim(ctx, "CW_base_bot_brass_trim", 28.45, 0.85, 0.56, 0.86, "brass", g, prow_cut=9.9, side_cut=4.7)

    _build_octagon_slab(ctx, "CW_base_top_deck", 28.2, z_top - 0.56, z_top, "steel_deck", g, prow_cut=9.8, side_cut=4.6)
    _build_octagon_ring_trim(ctx, "CW_base_top_brass_trim", 28.45, 0.88, z_top - 0.24, z_top + 0.04, "brass", g, prow_cut=9.9, side_cut=4.7)

    # 2. Vách hậu kín phía sau & vách hậu khoang âm sâu 9,2 m (tạo hốc tối sang trọng làm nổi bật bánh răng vàng!)
    mmp.box(ctx, "CW_wall_back_N", (0.0, 27.5, 0.5 * z_top), (46.8, 0.70, z_top - 0.7), "gunmetal", g, bevel=0.03)
    mmp.box(ctx, "CW_wall_back_W", (-27.5, 0.0, 0.5 * z_top), (0.70, 46.8, z_top - 0.7), "gunmetal", g, bevel=0.03)
    mmp.box(ctx, "CW_bay_backwall_L", (-2.2, -18.6, 0.5 * z_top), (37.5, 0.65, z_top - 0.9), "bay_recess", g, bevel=0.02)
    mmp.box(ctx, "CW_bay_backwall_R", (18.6, 2.2, 0.5 * z_top), (0.65, 37.5, z_top - 0.9), "bay_recess", g, bevel=0.02)

    # Dải đèn hắt trần khoang đồng hồ ấm nhẹ (emission = 0.38 <= 0.55) giúp chồng bánh răng đồng sáng rõ
    mmp.box(ctx, "CW_bay_soffit_lamp_L", (-5.5, -24.8, z_top - 0.66), (26.0, 0.45, 0.12), "bay_warm_glow", g, bevel=0.01)
    mmp.box(ctx, "CW_bay_soffit_lamp_R", (24.8, 2.5, z_top - 0.66), (0.45, 26.0, 0.12), "bay_warm_glow", g, bevel=0.01)

    # 3. Các trụ bổ trụ thép đen vát cạnh & viền đồng chia khoang (kẹp 2 bên hốc mũi trước và 2 đầu khoang!)
    pilasters = (
        ("prow_L", (17.5, -27.4), (2.4, 1.6)),
        ("prow_R", (27.4, -17.5), (1.6, 2.4)),
        ("left_end", (-21.8, -27.4), (2.4, 1.6)),
        ("right_end", (27.4, 21.8), (1.6, 2.4)),
        ("rear_NW", (-27.4, 22.8), (1.5, 2.0)),
        ("rear_NE", (22.8, 27.4), (2.0, 1.5)),
    )
    for tag, (px, py), (sx, sy) in pilasters:
        mmp.box(ctx, f"CW_pilaster_{tag}", (px, py, 0.5 * z_top), (sx, sy, z_top - 0.5), "gunmetal", g, bevel=0.04)
        mmp.box(ctx, f"CW_pilaster_trim_{tag}", (px, py, 0.5 * z_top), (sx + 0.16, sy + 0.16, z_top - 1.5), "bronze", g, bevel=0.02)
        mmp.box(ctx, f"CW_pilaster_cap_{tag}", (px, py, z_top - 0.72), (sx + 0.32, sy + 0.32, 0.36), "brass", g, bevel=0.02)
        mmp.box(ctx, f"CW_pilaster_base_{tag}", (px, py, 1.02), (sx + 0.32, sy + 0.32, 0.36), "brass", g, bevel=0.02)

    # Hai trụ con tiện đồng ở hốc vát góc trái (-25.4, -25.4) & góc phải (+25.4, +25.4) giống hệt concept!
    for c_tag, (cx_c, cy_c) in (("corner_W", (-25.2, -25.2)), ("corner_E", (25.2, 25.2))):
        mmp.lathe(
            ctx, f"CW_{c_tag}_cylinder",
            [(0.0, 0.85), (1.05, 0.85), (1.12, 1.35), (0.88, 1.65), (0.96, 5.85), (1.15, 6.25), (0.0, 6.85)],
            "brass", g, segments=20, location=(cx_c, cy_c, 0.0),
        )

    # 4. Khung gờ đồng thau chữ nhật viền quanh miệng Khoang Trái (`x = -20,4 .. +16,2`) & Khoang Phải (`y = -16,2 .. +20,4`)
    # Khoang Trái (dọc mặt y = -27,65 m)
    mmp.box(ctx, "CW_bay_frame_L_top", (-2.1, -27.65, z_top - 0.74), (37.2, 0.68, 0.48), "brass", g, bevel=0.02)
    mmp.box(ctx, "CW_bay_frame_L_bot", (-2.1, -27.65, 0.98), (37.2, 0.68, 0.44), "brass", g, bevel=0.02)
    mmp.box(ctx, "CW_bay_frame_L_jamb0", (-20.4, -27.65, 0.5 * z_top), (0.58, 0.68, z_top - 1.5), "brass", g, bevel=0.02)
    mmp.box(ctx, "CW_bay_frame_L_jamb1", (16.2, -27.65, 0.5 * z_top), (0.58, 0.68, z_top - 1.5), "brass", g, bevel=0.02)

    # Khoang Phải (dọc mặt x = +27,65 m)
    mmp.box(ctx, "CW_bay_frame_R_top", (27.65, 2.1, z_top - 0.74), (0.68, 37.2, 0.48), "brass", g, bevel=0.02)
    mmp.box(ctx, "CW_bay_frame_R_bot", (27.65, 2.1, 0.98), (0.68, 37.2, 0.44), "brass", g, bevel=0.02)
    mmp.box(ctx, "CW_bay_frame_R_jamb0", (27.65, -16.2, 0.5 * z_top), (0.68, 0.58, z_top - 1.5), "brass", g, bevel=0.02)
    mmp.box(ctx, "CW_bay_frame_R_jamb1", (27.65, 20.4, 0.5 * z_top), (0.68, 0.58, z_top - 1.5), "brass", g, bevel=0.02)

    # Xà vòm ngang mũi vát 45° phía trên trống bánh đà `g_fly`
    prow_yaw = math.radians(45.0)
    mmp.box(ctx, "CW_prow_lintel", (22.9, -22.9, z_top - 0.76), (0.68, 12.6, 0.52), "brass", g, rot=(0.0, 0.0, prow_yaw), bevel=0.02)
    mmp.box(ctx, "CW_prow_sill", (22.9, -22.9, 0.96), (0.68, 12.6, 0.44), "brass", g, rot=(0.0, 0.0, prow_yaw), bevel=0.02)

    # Trống xi-lanh đồng phụ trong góc sâu của 2 khoang (như cụm xi-lanh bên trái chồng bánh răng trong concept!)
    for s_tag, (sx_c, sy_c) in (("aux_cyl_L", (-16.8, -23.6)), ("aux_cyl_R", (23.6, 16.8))):
        mmp.lathe(
            ctx, f"CW_{s_tag}",
            [
                (0.0, 0.90), (2.15, 0.90), (2.15, 1.65), (1.75, 1.85),
                (2.20, 2.35), (2.20, 3.25), (1.70, 3.55), (2.25, 4.15),
                (2.25, 5.25), (1.85, 5.65), (2.15, 6.45), (0.0, 6.75),
            ],
            "copper_pipe", g, segments=24, location=(sx_c, sy_c, 0.0),
        )

    # 5. Cụm 3 đường ống đồng đỏ uốn chữ U lồng nhau chạy dọc đáy & vách 2 khoang + mặt bích đồng kẹp ống
    for p_idx, (inset, z_low, rad) in enumerate(((0.0, 1.32, 0.21), (0.58, 1.84, 0.19), (1.14, 2.34, 0.17))):
        # Ống chữ U Khoang Trái
        xL0, xL1 = -19.2 + inset, 15.0 - inset
        yL = -27.15 + 0.32 * p_idx
        _build_u_copper_pipe(
            ctx, f"CW_u_pipe_L_{p_idx}",
            [
                (xL0, yL + 2.4, 6.45),
                (xL0, yL, 6.10),
                (xL0, yL, z_low + 0.55),
                (xL0 + 0.65, yL, z_low),
                (xL1 - 0.65, yL, z_low),
                (xL1, yL, z_low + 0.55),
                (xL1, yL, 6.10),
                (xL1, yL + 2.4, 6.45),
            ],
            rad, g,
        )
        # Ống chữ U Khoang Phải
        yR0, yR1 = -15.0 + inset, 19.2 - inset
        xR = 27.15 - 0.32 * p_idx
        _build_u_copper_pipe(
            ctx, f"CW_u_pipe_R_{p_idx}",
            [
                (xR - 2.4, yR0, 6.45),
                (xR, yR0, 6.10),
                (xR, yR0, z_low + 0.55),
                (xR, yR0 + 0.65, z_low),
                (xR, yR1 - 0.65, z_low),
                (xR, yR1, z_low + 0.55),
                (xR, yR1, 6.10),
                (xR - 2.4, yR1, 6.45),
            ],
            rad, g,
        )

    for f_idx, pos_x in enumerate((-15.0, -7.5, 0.0, 7.5, 12.5)):
        mmp.box(ctx, f"CW_pipe_clamp_L_{f_idx}", (pos_x, -26.85, 1.82), (0.36, 1.05, 1.52), "brass", g, bevel=0.02)
        mmp.box(ctx, f"CW_pipe_clamp_R_{f_idx}", (26.85, -pos_x, 1.82), (1.05, 0.36, 1.52), "brass", g, bevel=0.02)

    return g


def build_octagonal_glass_cabinet_and_pointer(
    ctx: mmp.Ctx, static_parent: bpy.types.Object, root: bpy.types.Object, dial_pivot: Vector
) -> bpy.types.Object:
    """
    Tủ kính 8 cạnh thấp rộng khung đồng thau & kính trong mờ ở mũi trước bệ `(21.8, -21.8, z = 7,6..11,2 m)`
    đúng tỷ lệ hộp la bàn bát giác trên mũi bệ trong `clockwork_hero.jpg`, kèm kim đồng hồ `CW_dial_pointer`.
    """
    cx, cy = 21.8, -21.8
    z0 = mmp.Z_CW_BOX_TOP
    cab = mmp.group(ctx, "CW_octagonal_glass_cabinet", static_parent)

    p0 = mmp.prism(ctx, "CW_cab_plinth_0", 8, 3.65, z0, z0 + 0.42, "bronze", cab, rot=math.pi / 8, bevel=0.03)
    p0.location = (cx, cy, 0.0)
    p1 = mmp.prism(ctx, "CW_cab_plinth_1", 8, 3.28, z0 + 0.42, z0 + 0.78, "brass", cab, rot=math.pi / 8, bevel=0.02)
    p1.location = (cx, cy, 0.0)

    r_col = 2.98
    for k in range(8):
        th = math.pi / 8 + k * (math.pi / 4)
        mmp.box(
            ctx, f"CW_cab_post_{k}",
            (cx + r_col * math.cos(th), cy + r_col * math.sin(th), z0 + 1.82),
            (0.32, 0.32, 2.12), "brass", cab, rot=(0.0, 0.0, th), bevel=0.02,
        )
        th_face = k * (math.pi / 4)
        pane = mmp.box(
            ctx, f"CW_cab_glass_{k}",
            (cx + 2.74 * math.cos(th_face), cy + 2.74 * math.sin(th_face), z0 + 1.82),
            (0.08, 2.05, 1.88), "cabinet_glass", cab, rot=(0.0, 0.0, th_face), bevel=0.01,
        )
        pane.rotation_mode = "XYZ"

    # Nắp gờ đồng 8 cạnh mở thoáng mặt kính trên lộ mặt la bàn đồng & trục tháp kim chỉ ở tâm
    top_rim = mmp.prism(ctx, "CW_cab_top_rim", 8, 3.42, z0 + 2.82, z0 + 3.18, "brass", cab, r_in=2.35, rot=math.pi / 8, bevel=0.02)
    top_rim.location = (cx, cy, 0.0)
    top_glass = mmp.prism(ctx, "CW_cab_top_glass", 8, 2.40, z0 + 2.88, z0 + 3.02, "cabinet_glass", cab, rot=math.pi / 8, bevel=0.01)
    top_glass.location = (cx, cy, 0.0)
    mmp.lathe(
        ctx, "CW_cab_center_turret",
        [(0.0, z0 + 2.95), (0.62, z0 + 2.98), (0.34, z0 + 3.45), (0.78, z0 + 3.62), (0.28, z0 + 3.85), (0.22, z0 + 4.85), (0.0, z0 + 5.15)],
        "brass", cab, segments=18, location=(cx, cy, 0.0),
    )

    # Vành bezel đồng quanh mặt số trước (+X) tại `dial_pivot`
    mmp.lathe(
        ctx, "CW_cab_dial_bezel",
        [(0.90, -0.10), (1.14, -0.10), (1.14, 0.10), (0.90, 0.10)],
        "brass", cab, segments=28,
        location=(dial_pivot.x - 0.06, dial_pivot.y, dial_pivot.z),
        rotation=(0.0, math.pi * 0.5, 0.0),
    )

    # Khung đỡ Khối tim H ngay sau tủ kính (x=16,5 m, y=-16,5 m)
    mmp.box(ctx, "CW_heart_frame_L", (15.4, -16.5, 10.2), (0.30, 1.6, 3.8), "gunmetal", static_parent, bevel=0.02)
    mmp.box(ctx, "CW_heart_frame_R", (17.6, -16.5, 10.2), (0.30, 1.6, 3.8), "gunmetal", static_parent, bevel=0.02)
    mmp.box(ctx, "CW_heart_frame_top", (16.5, -16.5, 12.15), (2.5, 1.6, 0.30), "brass", static_parent, bevel=0.02)

    # Kim đồng hồ gắn tại `dial_pointer`
    ptr = _prep_quat(mmp.group(ctx, "CW_dial_pointer", root))
    ptr.location = tuple(dial_pivot)
    mmp.box(ctx, "CW_dial_pointer_blade", (0.08, 0.0, 0.38), (0.06, 0.12, 0.84), "brass", ptr, bevel=0.008)
    mmp.box(ctx, "CW_dial_pointer_tail", (0.08, 0.0, -0.18), (0.06, 0.16, 0.34), "ruby", ptr, bevel=0.008)
    mmp.lathe(
        ctx, "CW_dial_pointer_cap",
        [(0.0, -0.06), (0.14, -0.06), (0.14, 0.10), (0.0, 0.10)],
        "brass", ptr, segments=16, location=(0.08, 0.0, 0.0), rotation=(0.0, math.pi * 0.5, 0.0),
    )
    return ptr


def build_scissor_lift_assembly(
    ctx: mmp.Ctx, static_parent: bpy.types.Object, root: bpy.types.Object, lift_platform: bpy.types.Object
) -> dict[str, bpy.types.Object]:
    """
    Giàn cắt kéo chữ X đôi 3 hàng bằng thép bạc bản lớn (`0,96 m`) + chốt đồng nổi bật đỡ Cụm đền bậc trái `(-15,0, -14,0)`:
      - Nâng bàn đền đúng `+4,0 m` (`26,0 -> 30,0 m`) theo trục vít me `ls_lift` trong nhịp `6–22`.
    """
    cx, cy = mmp.LEFT_CX, mmp.LEFT_CY
    y_rows = (cy - 4.8, cy, cy + 4.8)  # 3 hàng giàn chữ X (hàng tiền cảnh y = -18,8 m lộ cực rõ trước ống kính!)

    base_rig = mmp.group(ctx, "CW_scissor_base_tracks", static_parent)
    for idx, ry in enumerate(y_rows):
        mmp.box(ctx, f"CW_scissor_bot_rail_{idx}", (cx, ry, 7.96), (14.8, 0.82, 0.72), "gunmetal", base_rig, bevel=0.03)
        mmp.box(ctx, f"CW_scissor_bot_shoe_{idx}", (cx, ry, 8.38), (13.8, 0.56, 0.26), "brass", base_rig, bevel=0.02)
    # Hai cột trục ren dẫn hướng bằng thép bạc sáng kẹp 2 bên vít me trung tâm (đúng chi tiết 3 trụ đứng của giàn chữ X trong concept!)
    for g_idx, gx in enumerate((cx - 3.6, cx + 3.6)):
        mmp.lathe(
            ctx, f"CW_scissor_guide_rod_{g_idx}",
            [(0.0, 7.70), (0.42, 7.70), (0.42, 8.35), (0.24, 8.45), (0.24, 24.05), (0.0, 24.10)],
            "silver_steel", base_rig, segments=16, location=(gx, cy - 3.4, 0.0),
        )
    mmp.prism(ctx, "CW_ls_base_housing", 8, 1.05, 7.60, 8.75, "brass", base_rig, bevel=0.03).location = (cx, cy, 0.0)

    # Khung dầm thép-đồng bàn nâng ngay dưới đáy `MM_left_cluster_plinth` (z_left = 26,0, height = 2,0 -> đáy z = 24,0 m)
    carriage = mmp.group(ctx, "CW_lift_carriage_frame", lift_platform)
    mmp.box(ctx, "CW_lift_bed_plate", (cx, cy, 23.72), (16.0, 12.0, 0.56), "steel_deck", carriage, bevel=0.03)
    mmp.box(ctx, "CW_lift_bed_rim", (cx, cy, 23.98), (16.4, 12.4, 0.28), "brass", carriage, bevel=0.02)
    nut_top = mmp.prism(ctx, "CW_lift_top_nut", 8, 0.82, 22.85, 23.85, "brass", carriage, bevel=0.02)
    nut_top.location = (cx, cy, 0.0)

    pin1_carrier = _prep_quat(mmp.group(ctx, "CW_scissor_pin1_carrier", root))
    mid_bar = _prep_quat(mmp.group(ctx, "CW_scissor_mid_bar", root))
    pin2_carrier = _prep_quat(mmp.group(ctx, "CW_scissor_pin2_carrier", root))

    # Dầm khớp giữa z = 16,20 m + các trục chốt đồng xuyên suốt 3 hàng giàn cắt kéo
    for sgn, x_end in ((-1, cx - 5.2), (1, cx + 5.2)):
        mmp.lathe(
            ctx, f"CW_scissor_mid_axle_{'LR'[sgn > 0]}",
            [(0.0, -5.25), (0.26, -5.25), (0.26, 5.25), (0.0, 5.25)],
            "brass", mid_bar, segments=16, location=(x_end, cy, 16.20), rotation=(math.pi * 0.5, 0.0, 0.0),
        )
    mid_nut = mmp.prism(ctx, "CW_scissor_mid_nut", 8, 0.85, 15.65, 16.75, "brass", mid_bar, bevel=0.02)
    mid_nut.location = (cx, cy, 0.0)
    mmp.box(ctx, "CW_scissor_mid_crossbeam", (cx, cy, 16.20), (2.4, 10.2, 0.48), "gunmetal", mid_bar, bevel=0.02)

    theta0 = math.asin(4.0 / 6.2)
    bar_len = 13.8

    def _make_arm_pair(stage_name: str, z_pin: float, carrier: bpy.types.Object):
        arm_a = _prep_quat(mmp.group(ctx, f"CW_{stage_name}_a", carrier))
        arm_b = _prep_quat(mmp.group(ctx, f"CW_{stage_name}_b", carrier))
        for r_idx, ry in enumerate(y_rows):
            # Thanh chéo A & B bằng thép bạc sáng bản dày 0,96 m kèm gờ viền đinh tán nổi bật như concept!
            ba = mmp.box(
                ctx, f"CW_{stage_name}_barA_{r_idx}",
                (cx, ry - 0.24, z_pin), (bar_len, 0.38, 0.96),
                "silver_steel", arm_a, rot=(0.0, -theta0, 0.0), bevel=0.03,
            )
            ba.rotation_mode = "XYZ"
            bb = mmp.box(
                ctx, f"CW_{stage_name}_barB_{r_idx}",
                (cx, ry + 0.24, z_pin), (bar_len, 0.38, 0.96),
                "silver_steel", arm_b, rot=(0.0, theta0, 0.0), bevel=0.03,
            )
            bb.rotation_mode = "XYZ"
            # Chốt đồng tâm X đường kính 0,92 m nổi bật trên nền thanh thép bạc
            mmp.lathe(
                ctx, f"CW_{stage_name}_pin_{r_idx}",
                [(0.0, -0.52), (0.46, -0.52), (0.46, 0.52), (0.0, 0.52)],
                "brass", carrier, segments=18, location=(cx, ry, z_pin), rotation=(math.pi * 0.5, 0.0, 0.0),
            )
        return arm_a, arm_b

    low_a, low_b = _make_arm_pair("scissor_low", 12.20, pin1_carrier)
    up_a, up_b = _make_arm_pair("scissor_up", 20.20, pin2_carrier)

    return {
        "scissor_pin1_carrier": pin1_carrier,
        "scissor_mid_bar": mid_bar,
        "scissor_pin2_carrier": pin2_carrier,
        "scissor_low_a": low_a,
        "scissor_low_b": low_b,
        "scissor_up_a": up_a,
        "scissor_up_b": up_b,
    }


def build_shrine_turntable_pedestal_and_slope_brackets(
    ctx: mmp.Ctx, static_parent: bpy.types.Object, turntable_grp: bpy.types.Object
):
    """
    Chồng 3 tầng đĩa bánh răng đồng xoay dưới Miếu thấp trước-phải `(13.5, -11.5, z = 7,6..18,0 m)`
    và giá đỡ ổ trục trên sườn núi cho cặp đại bánh răng nan hoa `g_sp1 64T` (`(0.80, -14.20, 21.20)`)
    & `g_sp2 48T` (`(-2.056, -14.20, 25.008)`).
    """
    sx, sy = mmp.SHRINE_CX, mmp.SHRINE_CY
    ped = mmp.group(ctx, "CW_shrine_pedestal_static", static_parent)

    b0 = mmp.prism(ctx, "CW_tt_base_ring", 16, 3.45, 7.60, 8.45, "gunmetal", ped, bevel=0.03)
    b0.location = (sx, sy, 0.0)
    for k in range(6):
        ang = math.radians(30.0) + k * (math.pi / 3.0)
        if math.sin(ang) < -0.75:
            continue
        rr = 3.05
        mmp.lathe(
            ctx, f"CW_tt_stanchion_{k}",
            [(0.0, 8.45), (0.24, 8.45), (0.19, 15.85), (0.28, 16.05), (0.0, 16.10)],
            "silver_steel", ped, segments=12, location=(sx + rr * math.cos(ang), sy + rr * math.sin(ang), 0.0),
        )

    # Chồng 3 tầng bánh đĩa đồng khía răng gắn liền vào `CW_lower_shrine_turntable` (đáy bệ miếu ở z = 16,50 m)
    for idx_d, (ro, z0, z1, mk) in enumerate((
        (4.55, 16.02, 16.52, "brass"),
        (4.15, 14.35, 14.88, "bronze"),
        (3.85, 12.65, 13.18, "brass"),
    )):
        ring = _build_toothed_drum_ring(ctx, f"CW_tt_rot_gear_disc_{idx_d}", ro, 0.85, z0, z1, 52, mk, turntable_grp)
        ring.location = (sx, sy, 0.0)

    # Giá đỡ ổ trục trên sườn núi khớp toạ độ mới của s_sp1 & s_sp2
    slp = mmp.group(ctx, "CW_slope_gear_brackets", static_parent)
    for idx, (gx, gy, gz) in enumerate(((0.80, -14.20, 21.20), (-2.056, -14.20, 25.008))):
        mmp.box(ctx, f"CW_slope_bearing_arm_{idx}", (gx, gy + 1.35, gz), (1.05, 2.80, 1.05), "gunmetal", slp, bevel=0.03)
        mmp.lathe(
            ctx, f"CW_slope_jewel_cap_{idx}",
            [(0.0, -0.14), (0.34, -0.12), (0.34, 0.12), (0.0, 0.14)],
            "ruby", slp, segments=16, location=(gx, gy - 0.72, gz), rotation=(math.pi * 0.5, 0.0, 0.0),
        )


def build_pendulum(ctx: mmp.Ctx, parent: bpy.types.Object, pivot: Vector) -> bpy.types.Object:
    """Con lắc đồng 3,4 m + neo thoát hồng ngọc đặt trong khung lõi sau tủ kính 8 cạnh."""
    g = _prep_quat(mmp.group(ctx, "CW_pendulum", parent))
    g.location = tuple(pivot)
    length = 3.4
    mmp.box(ctx, "CW_pendulum_rod", (0.0, 0.0, -0.5 * length), (0.09, 0.09, length), "silver_steel", g, bevel=0.01)
    mmp.lathe(
        ctx, "CW_pendulum_bob",
        [(0.0, -0.16), (0.42, -0.12), (0.62, 0.0), (0.42, 0.12), (0.0, 0.16)],
        "brass", g, segments=26, location=(0.0, 0.0, -length), rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    mmp.lathe(
        ctx, "CW_pendulum_hub",
        [(0.0, -0.12), (0.16, -0.12), (0.16, 0.12), (0.0, 0.12)],
        "brass", g, segments=18, location=(0.0, 0.0, 0.0), rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    for sgn in (-1, 1):
        arm = mmp.box(ctx, f"CW_anchor_arm_{'LR'[sgn > 0]}", (0.0, 0.0, 0.0), (0.56, 0.06, 0.08), "silver_steel", g)
        arm.location = (sgn * 0.24, 0.20, -0.22)
        arm.rotation_euler = (0.0, sgn * math.radians(30.0), 0.0)
        pal = mmp.box(ctx, f"CW_anchor_pallet_{'LR'[sgn > 0]}", (0.0, 0.0, 0.0), (0.08, 0.08, 0.18), "ruby", g, bevel=0.01)
        pal.location = (sgn * 0.46, 0.20, -0.40)
    return g


def build(scene: bpy.types.Scene, root: bpy.types.Object, mech, raw: dict) -> dict[str, bpy.types.Object]:
    mats = materials()
    ctx = mmp.Ctx(scene, mats, is_clockwork=True)

    # Làm sáng kim loại cho toàn bộ 51 bánh răng, trục & vít me và gắn chồng vành răng lớn đồng trục
    _reskin_and_enrich_kinematic_gears(ctx)

    static_shell = mmp.group(ctx, "CW_meru_static", root)
    left_temple_lift = _prep_quat(mmp.group(ctx, "CW_left_temple_lift", root))
    lower_shrine_tt = _prep_quat(mmp.group(ctx, "CW_lower_shrine_turntable", root))

    # 1. Hộp bệ thép bát giác 2 khoang sâu + khối núi thép bạc đa diện + cầu thang đồng chữ chi
    build_two_bay_steel_base_box(ctx, static_shell)
    mmp.build_meru_mountain(ctx, static_shell)
    mmp.build_zigzag_staircase(ctx, static_shell)

    # 2. Ba cụm đền Vệ Đà mạ đồng vàng phóng đại ~1,35×
    mmp.build_all_temples(
        ctx,
        parent_palace=static_shell,
        parent_left_cluster=left_temple_lift,
        parent_lower_shrine=lower_shrine_tt,
    )

    # 3. Tủ kính bát giác, giàn cắt kéo chữ X 3 hàng, chồng đĩa xoay miếu thấp & con lắc Khối tim H
    motions = {m["part"]: m for m in raw.get("motions", [])}
    dial_pointer = build_octagonal_glass_cabinet_and_pointer(
        ctx, static_shell, root, _mm(motions["dial_pointer"]["pivot_mm"])
    )
    scissor_parts = build_scissor_lift_assembly(ctx, static_shell, root, left_temple_lift)
    build_shrine_turntable_pedestal_and_slope_brackets(ctx, static_shell, lower_shrine_tt)
    pendulum_obj = build_pendulum(ctx, root, _mm(motions["pendulum"]["pivot_mm"]))

    out_parts = {
        "pendulum": pendulum_obj,
        "dial_pointer": dial_pointer,
        "left_temple_lift": left_temple_lift,
        "lower_shrine_turntable": lower_shrine_tt,
        "flywheel": mmp.group(ctx, "CW_flywheel_marker", static_shell),
        "base_stacks": mmp.group(ctx, "CW_base_stacks_marker", static_shell),
        "slope_gears": mmp.group(ctx, "CW_slope_gears_marker", static_shell),
    }
    out_parts.update(scissor_parts)
    return out_parts
