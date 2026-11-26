"""Bộ phận công trình riêng cho BẢN CƠ KHÍ Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối Dún Scáith
(E6 `singularity-dun-scaith`, Wave 3 — Bản v2 CMP vòng 1).

Được `assemble_mechanism_glb.py` tự động nạp theo quy ước tên `<slug_gạch_dưới>_mechanism_parts.py`:
  build(scene, root, mech, raw) -> dict[part_id, bpy.types.Object]

Đối chiếu 1:1 `concept_house_e6_dun_scaith_clockwork_hero.jpg` & phản hồi CMP `#83`:
  - Chuyển ~500 cột lục giác sang đa sắc độ thép xanh xám sáng `(0.21..0.32, metallic = 0.70)` xen cột đồng thau ấm; bỏ thảm cỏ & thạch nam (`SDS_heather_turf`).
  - Nâng sáng toàn bộ `92` bánh răng `CW_g_*` sang đồng vàng ấm bắt sáng (`brass_gold`, `metallic = 0.72, rough = 0.38`).
  - Chuyển vật liệu trực tiếp trên 2 mesh TRELLIS `SDS_gothic_keep` & `SDS_gatehouse` sang **tường thép xanh đen kim khí (`keep_gunmetal`) + toàn bộ 5 chóp mái nón / mái dốc giữa / vòm cửa Gothic / gờ răng cưa / trụ bay bọc đồng vàng ấm (`brass_gold`)** đồng bộ 100% với 3 tháp tròn.
  - Đường dốc cầu thang vách phải chuyển thành **cầu thang & thanh răng đồng vàng cong trên dầm giàn thép-đồng hở**, mở thoáng gầm sân lễ đài lộ cụm 3 đại bánh răng đồng `g_st1..3` (`Ø 2,75–3,63 m`).
  - Hai hốc cửa chớp thép mở hai bên sườn lộ sáng **chồng đại bánh răng nan hoa đồng vàng `Ø 3,1–4,4 m` (`g_wl1..6` & `g_wr1..4`)** cùng vòng cổ ngữ xanh tím (`emission <= 0.50`).
  - Mở thoáng cầu vòm giàn thép-đồng lộ bộ 3 đại bánh răng `g_br1..3` (`Ø 2,64–3,19 m`); tạo **10 dải sóng kim loại bạc – đồng thau uốn lượn** xen **3 đại bánh răng nằm ngang `g_sh1..3` (`Ø 3,19–3,63 m`)** dưới lòng eo biển + **6 đại bánh răng mặt cắt trước `g_sea1..6` (`Ø 2,97 m`)**.
  - **GIỮ CỐ ĐỊNH ngọn giáo đỏ `Gáe Bulg` & xoáy cổ ngữ xanh tím (`SDS_spear_and_vortex`, `emission <= 0.50`) theo Quyết định Tác giả**.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(r"E:\Akunarch\bin\scripts\clockwork")
MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(HERE), str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import gear_kit_blender as gk  # noqa: E402
import singularity_dun_scaith_parts as sds  # noqa: E402


def _remove_hierarchy(ob: bpy.types.Object | None) -> None:
    if ob is None or ob.name not in bpy.data.objects:
        return
    for ch in list(ob.children):
        _remove_hierarchy(ch)
    bpy.data.objects.remove(ob, do_unlink=True)


def _recolor_clockwork_materials(mats: dict) -> dict:
    """Chuyển vật liệu đá/cỏ sang thép xanh xám sáng, đồng vàng ấm và bạc cơ khí nổi khối rõ trên nền studio."""
    ph = kit.build_polyhaven_gltf_material
    # 4 sắc độ cột lục giác cơ khí: thép xanh xám sáng + thép chải + điểm nhấn đồng thau ấm
    mats["basalt_hex"] = ph(
        "CW_SDS_hex_steel_0", "metal_plate_02",
        base_override_linear=(0.21, 0.23, 0.28), metallic=0.70, rough_scale=0.48, contrast=1.28,
    )
    mats["basalt_mid"] = ph(
        "CW_SDS_hex_steel_1", "metal_plate_02",
        base_override_linear=(0.26, 0.28, 0.34), metallic=0.68, rough_scale=0.45, contrast=1.25,
    )
    mats["basalt_warm"] = ph(
        "CW_SDS_hex_steel_2", "metal_plate_02",
        base_override_linear=(0.31, 0.33, 0.38), metallic=0.66, rough_scale=0.44, contrast=1.22,
    )
    mats["basalt_light"] = ph(
        "CW_SDS_hex_bronze", "rusty_metal_03",
        base_override_linear=(0.50, 0.36, 0.18), metallic=0.74, rough_scale=0.42, contrast=1.22,
    )
    mats["basalt_dark"] = ph(
        "CW_SDS_core_iron", "metal_plate_02",
        base_override_linear=(0.16, 0.18, 0.22), metallic=0.72, rough_scale=0.52, contrast=1.22,
    )
    mats["keep_gunmetal"] = ph(
        "CW_SDS_keep_gunmetal", "castle_wall_slates",
        base_override_linear=(0.19, 0.21, 0.27), metallic=0.72, rough_scale=0.46, contrast=1.32,
    )
    mats["fort_stone"] = mats["keep_gunmetal"]
    mats["fort_trim"] = ph(
        "CW_SDS_bronze_trim", "rusty_metal_03",
        base_override_linear=(0.64, 0.44, 0.18), metallic=0.76, rough_scale=0.42, contrast=1.22,
    )
    mats["courtyard_flag"] = ph(
        "CW_SDS_deck_plate", "metal_plate_02",
        base_override_linear=(0.25, 0.27, 0.32), metallic=0.70, rough_scale=0.48, contrast=1.26,
    )
    mats["brass_gold"] = ph(
        "CW_SDS_brass_gold", "metal_plate_02",
        base_override_linear=(0.82, 0.58, 0.21), metallic=0.72, rough_scale=0.38, contrast=1.18,
    )
    mats["copper_pipe"] = ph(
        "CW_SDS_copper_pipe", "rusty_metal_03",
        base_override_linear=(0.68, 0.34, 0.16), metallic=0.76, rough_scale=0.42, contrast=1.20,
    )
    mats["wave_silver"] = ph(
        "CW_SDS_wave_silver", "metal_plate_02",
        base_override_linear=(0.50, 0.55, 0.62), metallic=0.72, rough_scale=0.34, contrast=1.22,
    )
    mats["wave_steel"] = ph(
        "CW_SDS_wave_steel", "metal_plate_02",
        base_override_linear=(0.34, 0.40, 0.48), metallic=0.74, rough_scale=0.36, contrast=1.24,
    )
    mats["shutter_steel"] = ph(
        "CW_SDS_shutter_steel", "metal_plate_02",
        base_override_linear=(0.34, 0.37, 0.43), metallic=0.74, rough_scale=0.42, contrast=1.22,
    )
    mats["recess_dark"] = ph(
        "CW_SDS_recess_dark", "metal_plate_02",
        base_override_linear=(0.13, 0.14, 0.18), metallic=0.68, rough_scale=0.56, contrast=1.18,
    )
    mats["cw_rune_ring"] = sds._build_emissive_tex_mat(
        "CW_SDS_rune_ring_mat", (0.44, 0.36, 0.98), (0.14, 0.11, 0.46), emit_strength=0.45, swirl=True,
    )
    return mats


def _upgrade_clockwork_gear_materials(scene: bpy.types.Scene, mats: dict) -> None:
    """Đổi vật liệu mặc định `metallic=1.0` của `CW_g_*` / `CW_s_*` sang đồng vàng sáng ấm & thép sáng bắt đèn IBL."""
    brass_m = mats["brass_gold"]
    steel_m = mats["shutter_steel"]
    for ob in scene.objects:
        if ob.type != "MESH" or not ob.name.startswith("CW_"):
            continue
        if ob.name.startswith("CW_SDS_") or ob.name.startswith("CW_left_") or ob.name.startswith("CW_right_"):
            continue
        cur_names = " ".join(m.name.lower() for m in ob.data.materials if m)
        if "brass" in cur_names:
            ob.data.materials.clear()
            ob.data.materials.append(brass_m)
        elif "steel" in cur_names or ob.name.startswith("CW_s_"):
            ob.data.materials.clear()
            ob.data.materials.append(steel_m)


def _convert_keep_to_steel_and_brass(ctx: sds.Ctx, keep_ob: bpy.types.Object, arch_parent) -> None:
    """
    Chuyển khối Lâu đài chính TRELLIS (`SDS_gothic_keep`) sang tường thép xanh đen (`keep_gunmetal`)
    + toàn bộ 5 chóp mái nón nhọn, đầu hồi giữa, vòm cửa Gothic, trụ bay & răng cưa bọc đồng vàng ấm (`brass_gold`).
    """
    if keep_ob.type == "MESH":
        kit.apply_box_uv_and_mat(keep_ob, ctx.mats["keep_gunmetal"], uv_scale=0.34)
        keep_ob.data.materials.append(ctx.mats["brass_gold"])
        zs = [v.co.z for v in keep_ob.data.vertices]
        z_min, z_max = min(zs), max(zs)
        z_span = max(1e-4, z_max - z_min)
        for poly in keep_ob.data.polygons:
            c = poly.center
            n = poly.normal
            zn = (c.z - z_min) / z_span
            is_brass = (
                # Đỉnh chóp nón trung tâm + 2 chóp nón tháp phụ trong
                (zn >= 0.785 and n.z > 0.12)
                # 2 chóp nón lớn hai bên hông lâu đài
                or (zn >= 0.575 and abs(c.x) >= 2.65 and n.z > 0.16)
                # Mái đầu hồi nhọn tiền sảnh giữa & mái vát tầng trên
                or (zn >= 0.545 and abs(c.x) < 2.75 and c.y < -0.35 and n.z > 0.24)
                # Lưng nghiêng vòm trụ bay có sẵn trên sculpt
                or (0.45 <= zn <= 0.63 and 1.55 <= abs(c.x) <= 5.8 and n.z > 0.26)
                # Đỉnh gờ răng cưa hành lang giữa
                or (0.41 <= zn <= 0.485 and n.z > 0.52)
                # Viền vòm nhọn cửa chính & cửa sổ Gothic mặt tiền
                or (zn <= 0.41 and c.y < -4.8 and abs(c.x) < 2.65 and (n.z > 0.30 or abs(n.x) > 0.50))
            )
            poly.material_index = 1 if is_brass else 0

    # Gắn thêm vành đai cổ tháp, kim thu lôi đỉnh chóp & khung vòm cổng đồng vàng sắc cạnh ôm khít 5 chóp nón lâu đài!
    trim_grp = sds.group(ctx, "CW_keep_brass_trim", arch_parent)
    trim_grp.location = sds.KEEP_POS
    trim_grp.rotation_euler = (0.0, 0.0, sds.CAM_AZ_RAD)
    spire_caps = (
        ("center", 0.0, 0.15, 19.0, 24.15, 2.55),
        ("inner_L", -2.35, -1.25, 18.8, 21.45, 1.05),
        ("inner_R", 2.35, -1.25, 18.8, 21.45, 1.05),
        ("flank_L", -5.05, 0.35, 14.0, 18.65, 2.38),
        ("flank_R", 5.05, 0.35, 14.0, 18.65, 2.38),
    )
    for tag, sx, sy, z_base, z_tip, r_cone in spire_caps:
        sds.prism(ctx, f"CW_keep_collar_{tag}", 18, r_cone * 1.04, z_base - 0.32, z_base + 0.18, "brass_gold", trim_grp, bevel=0.02).location = (sx, sy, 0.0)
        sds.prism(ctx, f"CW_keep_finial_{tag}", 12, 0.20, z_tip - 0.55, z_tip + 0.65, "brass_gold", trim_grp, r_top=0.03, bevel=0.01).location = (sx, sy, 0.0)

    # Vòm cổng chính Gothic bọc đồng vàng mặt tiền lâu đài
    sds.box(ctx, "CW_keep_portal_jamb_L", (-1.55, -7.25, 2.5), (0.42, 0.55, 5.0), "brass_gold", trim_grp, bevel=0.02)
    sds.box(ctx, "CW_keep_portal_jamb_R", (1.55, -7.25, 2.5), (0.42, 0.55, 5.0), "brass_gold", trim_grp, bevel=0.02)
    p_arch = sds.prism(ctx, "CW_keep_portal_arch", 3, 2.15, -0.28, 0.28, "brass_gold", trim_grp, rot=math.radians(-30.0), bevel=0.02)
    p_arch.location = (0.0, -7.25, 5.25)
    p_arch.rotation_euler = (math.pi * 0.5, 0.0, 0.0)


def _convert_gatehouse_to_steel_and_brass(ctx: sds.Ctx, gh_ob: bpy.types.Object, arch_parent) -> None:
    """
    Chuyển khối Nhà cổng 2 tháp vuông TRELLIS (`SDS_gatehouse`) sang tường thép xanh đen (`keep_gunmetal`)
    + mái dốc giữa, đài răng cưa đỉnh tháp, vòm cổng sắt & khiên cờ dọc bọc đồng vàng ấm (`brass_gold`).
    """
    if gh_ob.type == "MESH":
        kit.apply_box_uv_and_mat(gh_ob, ctx.mats["keep_gunmetal"], uv_scale=0.34)
        gh_ob.data.materials.append(ctx.mats["brass_gold"])
        zs = [v.co.z for v in gh_ob.data.vertices]
        z_min, z_max = min(zs), max(zs)
        z_span = max(1e-4, z_max - z_min)
        for poly in gh_ob.data.polygons:
            c = poly.center
            n = poly.normal
            zn = (c.z - z_min) / z_span
            is_brass = (
                # Mái dốc đá phiến giữa 2 tháp -> mái đồng vàng ấm
                (abs(c.x) < 3.55 and 0.49 <= zn <= 0.73 and n.z > 0.18)
                # Gờ công-xôn & đỉnh răng cưa hai tháp vuông
                or (zn >= 0.74 and (n.z > 0.38 or zn >= 0.93 or abs(n.z) > 0.34))
                # Vòm cổng chính & song cổng mặt trước
                or (abs(c.x) < 3.15 and c.y < -1.65 and zn <= 0.47)
                # Gờ đá góc bậc thang hai bên chân tháp
                or (abs(c.x) > 7.20 and zn <= 0.62 and abs(n.x) > 0.52)
            )
            poly.material_index = 1 if is_brass else 0

    gh_trim = sds.group(ctx, "CW_gatehouse_brass_trim", arch_parent)
    gh_trim.location = sds.GATEHOUSE_POS
    gh_trim.rotation_euler = (0.0, 0.0, math.radians(48.0))
    # Bờ nóc mái đồng vàng giữa 2 tháp + 2 dải phù điêu đồng dọc trên mặt tiền 2 tháp + đai cổ tháp đồng
    sds.box(ctx, "CW_gh_roof_ridge", (0.0, 0.0, 12.15), (6.6, 0.52, 0.46), "brass_gold", gh_trim, bevel=0.02)
    for side, sx in (("L", -5.35), ("R", 5.35)):
        sds.box(ctx, f"CW_gh_tower_belt_{side}", (sx, 0.0, 13.45), (6.1, 6.2, 0.48), "brass_gold", gh_trim, bevel=0.02)
        sds.box(ctx, f"CW_gh_tower_plaque_{side}", (sx, -3.12, 8.6), (1.15, 0.24, 5.2), "brass_gold", gh_trim, bevel=0.02)


def _build_clockwork_curved_brass_stairs(ctx: sds.Ctx, stairs_grp, cw_static) -> None:
    """
    Dựng cầu thang & thanh răng đồng vàng cong đỡ trên hệ dầm giàn thép-đồng hở ở mặt trước vách phải,
    cùng khung hốc gầm sân lễ đài tôn sáng bộ 3 đại bánh răng đồng `g_st1..3` (`Ø 2,75–3,63 m`).
    """
    n_steps = 60
    w_half = 1.32
    bm_brass = bmesh.new()
    bm_truss = bmesh.new()

    for s_i in range(n_steps):
        t0 = s_i / n_steps
        t1 = (s_i + 1) / n_steps
        p0 = sds.cliff_stair_point(t0)
        p1 = sds.cliff_stair_point(t1)
        tang = p1 - p0
        tang_xy = Vector((tang.x, tang.y, 0.0)).normalized()
        nrm_out = Vector((tang_xy.y, -tang_xy.x, 0.0))
        if nrm_out.y > 0.15:
            nrm_out = -nrm_out

        # Bậc thang đồng vàng sáng + cạp dầm thanh răng đồng có răng cưa dọc mép ngoài
        pts_top = [
            p0 - nrm_out * w_half,
            p0 + nrm_out * w_half,
            Vector((p1.x, p1.y, p0.z)) + nrm_out * w_half,
            Vector((p1.x, p1.y, p0.z)) - nrm_out * w_half,
        ]
        pts_bot = [Vector((v.x, v.y, p0.z - 0.26)) for v in pts_top]
        vt = [bm_brass.verts.new(v) for v in pts_top]
        vb = [bm_brass.verts.new(v) for v in pts_bot]
        bm_brass.faces.new(vt)
        bm_brass.faces.new(list(reversed(vb)))
        for k in range(4):
            kn = (k + 1) % 4
            bm_brass.faces.new([vb[k], vb[kn], vt[kn], vt[k]])

        # Thanh dầm răng cưa đồng vàng chạy suốt mép ngoài + lan can đồng
        tooth_drop = 0.78 if (s_i % 2 == 0) else 0.44
        rk_b = [
            bm_brass.verts.new(Vector((p0.x, p0.y, p0.z - tooth_drop)) + nrm_out * (w_half - 0.16)),
            bm_brass.verts.new(Vector((p0.x, p0.y, p0.z - tooth_drop)) + nrm_out * (w_half + 0.26)),
            bm_brass.verts.new(Vector((p1.x, p1.y, p1.z - tooth_drop)) + nrm_out * (w_half + 0.26)),
            bm_brass.verts.new(Vector((p1.x, p1.y, p1.z - tooth_drop)) + nrm_out * (w_half - 0.16)),
        ]
        rk_t = [bm_brass.verts.new(Vector((v.co.x, v.co.y, p0.z + 0.88))) for v in rk_b]
        bm_brass.faces.new(rk_t)
        bm_brass.faces.new(list(reversed(rk_b)))
        for k in range(4):
            kn = (k + 1) % 4
            bm_brass.faces.new([rk_b[k], rk_b[kn], rk_t[kn], rk_t[k]])

        # Cột chống giàn thép hở mỗi 6 bậc (để nhìn xuyên thoáng vào bộ bánh răng đồng bên dưới!)
        if s_i % 6 == 0 and p0.z > 2.6:
            z_foot = max(0.2, p0.z - 5.2)
            for side_sgn in (-0.75, 0.85):
                c_xy = p0 + nrm_out * (w_half * side_sgn)
                pb_v = [
                    bm_truss.verts.new((c_xy.x - 0.18, c_xy.y - 0.18, z_foot)),
                    bm_truss.verts.new((c_xy.x + 0.18, c_xy.y - 0.18, z_foot)),
                    bm_truss.verts.new((c_xy.x + 0.18, c_xy.y + 0.18, z_foot)),
                    bm_truss.verts.new((c_xy.x - 0.18, c_xy.y + 0.18, z_foot)),
                ]
                pt_v = [bm_truss.verts.new((v.co.x, v.co.y, p0.z - 0.24)) for v in pb_v]
                bm_truss.faces.new(pt_v)
                for k in range(4):
                    kn = (k + 1) % 4
                    bm_truss.faces.new([pb_v[k], pb_v[kn], pt_v[kn], pt_v[k]])

    sds._finish(ctx, bm_brass, "SDS_curved_stair_mesh", "brass_gold", stairs_grp, uv_scale=0.28, smooth=False)
    sds._finish(ctx, bm_truss, "CW_stair_open_truss", "shutter_steel", stairs_grp, uv_scale=0.30, smooth=False)
    sds.box(ctx, "CW_stair_sea_landing", (2.1, -17.0, 0.72), (3.4, 3.2, 1.35), "fort_trim", stairs_grp, bevel=0.04)

    # Khung dầm vòm đồng-thép dưới gầm sân lễ đài ôm bộ 3 đại bánh răng đồng `g_st1..3` (x ∈ [8.8, 18.4], y = -12.8, z ∈ [8.5, 16.8])
    gal = sds.group(ctx, "CW_under_courtyard_gallery", cw_static)
    sds.box(ctx, "CW_gallery_top_beam", (13.6, -11.6, 17.15), (10.6, 1.35, 0.62), "brass_gold", gal, bevel=0.03)
    sds.box(ctx, "CW_gallery_bot_sill", (13.4, -13.2, 8.25), (10.2, 1.35, 0.52), "fort_trim", gal, bevel=0.03)
    sds.box(ctx, "CW_gallery_backplate", (13.5, -10.6, 12.6), (10.4, 0.32, 8.8), "recess_dark", gal, bevel=0.02)


def _convert_bridge_to_open_steel_truss(ctx: sds.Ctx, br_dict: dict) -> None:
    """Thay khối vòm cầu đá đặc bằng cầu vòm giàn thép – đồng thau hở thoáng lộ trọn 3 đại bánh răng `g_br1..3`."""
    _remove_hierarchy(br_dict.get("arch_span"))
    br_grp = br_dict["bridge"]
    y_br = -4.5
    w_br = 4.4
    cx_a, rx_a, z_spring, rz_a = -5.4, 5.3, 10.6, 6.0

    # 2 vành vòm đồng vàng ở mặt tiền & mặt hậu + thanh giằng thép đan mắt cáo hở spandrel
    for tag, py in (("front", y_br - w_br * 0.5 + 0.18), ("back", y_br + w_br * 0.5 - 0.18)):
        bm_rib = bmesh.new()
        n_seg = 22
        in_v, out_v, in_b, out_b = [], [], [], []
        for i in range(n_seg + 1):
            ang = math.pi * (1.0 - i / n_seg)
            xx = cx_a + rx_a * math.cos(ang)
            zz = z_spring + rz_a * math.sin(ang)
            in_v.append(bm_rib.verts.new((xx, py - 0.20, zz)))
            out_v.append(bm_rib.verts.new((xx, py - 0.20, zz + 0.58)))
            in_b.append(bm_rib.verts.new((xx, py + 0.20, zz)))
            out_b.append(bm_rib.verts.new((xx, py + 0.20, zz + 0.58)))
        for i in range(n_seg):
            bm_rib.faces.new([in_v[i], in_v[i + 1], out_v[i + 1], out_v[i]])
            bm_rib.faces.new([out_b[i], out_b[i + 1], in_b[i + 1], in_b[i]])
            bm_rib.faces.new([in_b[i], in_b[i + 1], in_v[i + 1], in_v[i]])
            bm_rib.faces.new([out_v[i], out_v[i + 1], out_b[i + 1], out_b[i]])
        sds._finish(ctx, bm_rib, f"CW_bridge_arch_rib_{tag}", "brass_gold", br_grp, uv_scale=0.28, smooth=False)

        # Các cột chống đứng nối từ sườn vòm lên mặt cầu để mở thoáng toàn bộ hốc bánh răng `g_br1..3`
        for st_i, frac in enumerate((0.14, 0.30, 0.50, 0.70, 0.86)):
            ang = math.pi * (1.0 - frac)
            xx = cx_a + rx_a * math.cos(ang)
            zz_arch = z_spring + rz_a * math.sin(ang) + 0.52
            h_sp = max(0.35, sds.Z_COURTYARD - zz_arch)
            sds.box(
                ctx, f"CW_bridge_spandrel_{tag}_{st_i}",
                (xx, py, zz_arch + h_sp * 0.5), (0.28, 0.30, h_sp),
                "shutter_steel", br_grp, bevel=0.015,
            )


def _build_shutter_pair_y_face(
    ctx: sds.Ctx,
    parent,
    prefix: str,
    cx: float,
    y_face: float,
    z_mid: float,
    win_w: float,
    win_h: float,
    rune_r: float,
    rune_z: float,
) -> bpy.types.Object:
    """Khung hốc cửa chớp lớn sườn trước-trái (-Y) lộ chồng 6 đại bánh răng đồng `g_wl1..6` (`Ø 3,24–4,44 m`) + vòng cổ ngữ xanh tím."""
    grp = sds.group(ctx, prefix, parent)
    frame_t = 0.62
    depth = 1.85

    sds.box(ctx, f"{prefix}_lintel", (cx, y_face + 0.42, z_mid + win_h * 0.5 + frame_t * 0.4), (win_w + 1.4, depth, frame_t), "brass_gold", grp, bevel=0.03)
    sds.box(ctx, f"{prefix}_sill", (cx, y_face + 0.42, z_mid - win_h * 0.5 - frame_t * 0.4), (win_w + 1.4, depth, frame_t), "brass_gold", grp, bevel=0.03)
    sds.box(ctx, f"{prefix}_jamb_L", (cx - win_w * 0.5 - frame_t * 0.4, y_face + 0.42, z_mid), (frame_t, depth, win_h + 1.2), "brass_gold", grp, bevel=0.03)
    sds.box(ctx, f"{prefix}_jamb_R", (cx + win_w * 0.5 + frame_t * 0.4, y_face + 0.42, z_mid), (frame_t, depth, win_h + 1.2), "brass_gold", grp, bevel=0.03)
    sds.box(ctx, f"{prefix}_backplate", (cx, y_face + 1.65, z_mid), (win_w + 0.6, 0.28, win_h + 0.6), "recess_dark", grp, bevel=0.02)

    # Vòng cổ ngữ xanh tím lớn ôm ngoài chồng bánh răng đồng để cả vòng chữ lẫn nan hoa đồng đều lộ rõ 100%
    rr = sds.prism(ctx, f"{prefix}_rune_ring", 40, rune_r, -0.08, 0.08, "cw_rune_ring", grp, r_in=rune_r - 0.44, bevel=0.015)
    rr.location = (cx, y_face - 0.04, rune_z)
    rr.rotation_euler = (math.pi * 0.5, 0.0, 0.0)

    leaf_w = win_w * 0.46
    for side, sgn, open_deg in (("L", -1.0, -124.0), ("R", 1.0, 124.0)):
        hinge_x = cx + sgn * (win_w * 0.5 + 0.28)
        hinge_y = y_face - 0.14
        sh_piv = sds.group(ctx, f"{prefix}_shutter_{side}", grp)
        sh_piv.location = (hinge_x, hinge_y, z_mid)
        leaf_cx = -sgn * (leaf_w * 0.5)
        sds.box(ctx, f"{prefix}_shutter_{side}_frame", (leaf_cx, 0.0, 0.0), (leaf_w, 0.20, win_h), "shutter_steel", sh_piv, bevel=0.02)
        sds.box(ctx, f"{prefix}_shutter_{side}_trim", (leaf_cx, -0.07, 0.0), (leaf_w - 0.30, 0.12, win_h - 0.38), "brass_gold", sh_piv, bevel=0.015)
        for sl_i in range(9):
            sz = -win_h * 0.40 + sl_i * (win_h * 0.80 / 8.0)
            sds.box(
                ctx, f"{prefix}_shutter_{side}_slat_{sl_i}",
                (leaf_cx, 0.0, sz), (leaf_w - 0.48, 0.26, 0.24),
                "brass_gold" if sl_i in (0, 2, 4, 6, 8) else "shutter_steel",
                sh_piv, rot=(0.35, 0.0, 0.0), bevel=0.01,
            )
        sh_piv.rotation_euler = (0.0, 0.0, math.radians(open_deg))

    return grp


def _build_shutter_pair_x_face(
    ctx: sds.Ctx,
    parent,
    prefix: str,
    x_face: float,
    cy: float,
    z_mid: float,
    win_w: float,
    win_h: float,
    rune_r: float,
    rune_y: float,
    rune_z: float,
) -> bpy.types.Object:
    """Khung hốc cửa chớp lớn sườn trước-phải (+X) lộ chồng 4 đại bánh răng đồng `g_wr1..4` (`Ø 3,12–4,29 m`) + vòng cổ ngữ xanh tím."""
    grp = sds.group(ctx, prefix, parent)
    frame_t = 0.62
    depth = 1.85

    sds.box(ctx, f"{prefix}_lintel", (x_face - 0.42, cy, z_mid + win_h * 0.5 + frame_t * 0.4), (depth, win_w + 1.4, frame_t), "brass_gold", grp, bevel=0.03)
    sds.box(ctx, f"{prefix}_sill", (x_face - 0.42, cy, z_mid - win_h * 0.5 - frame_t * 0.4), (depth, win_w + 1.4, frame_t), "brass_gold", grp, bevel=0.03)
    sds.box(ctx, f"{prefix}_jamb_F", (x_face - 0.42, cy - win_w * 0.5 - frame_t * 0.4, z_mid), (depth, frame_t, win_h + 1.2), "brass_gold", grp, bevel=0.03)
    sds.box(ctx, f"{prefix}_jamb_B", (x_face - 0.42, cy + win_w * 0.5 + frame_t * 0.4, z_mid), (depth, frame_t, win_h + 1.2), "brass_gold", grp, bevel=0.03)
    sds.box(ctx, f"{prefix}_backplate", (26.55, cy, z_mid), (0.30, win_w + 0.8, win_h + 0.8), "recess_dark", grp, bevel=0.02)

    rr = sds.prism(ctx, f"{prefix}_rune_ring", 40, rune_r, -0.08, 0.08, "cw_rune_ring", grp, r_in=rune_r - 0.44, bevel=0.015)
    rr.location = (x_face + 0.04, rune_y, rune_z)
    rr.rotation_euler = (0.0, math.pi * 0.5, 0.0)

    leaf_w = win_w * 0.46
    for side, sgn, open_deg in (("L", -1.0, 124.0), ("R", 1.0, -124.0)):
        hinge_x = x_face + 0.14
        hinge_y = cy + sgn * (win_w * 0.5 + 0.28)
        sh_piv = sds.group(ctx, f"{prefix}_shutter_{side}", grp)
        sh_piv.location = (hinge_x, hinge_y, z_mid)
        leaf_cy = -sgn * (leaf_w * 0.5)
        sds.box(ctx, f"{prefix}_shutter_{side}_frame", (0.0, leaf_cy, 0.0), (0.20, leaf_w, win_h), "shutter_steel", sh_piv, bevel=0.02)
        sds.box(ctx, f"{prefix}_shutter_{side}_trim", (0.07, leaf_cy, 0.0), (0.12, leaf_w - 0.30, win_h - 0.38), "brass_gold", sh_piv, bevel=0.015)
        for sl_i in range(9):
            sz = -win_h * 0.40 + sl_i * (win_h * 0.80 / 8.0)
            sds.box(
                ctx, f"{prefix}_shutter_{side}_slat_{sl_i}",
                (0.0, leaf_cy, sz), (0.26, leaf_w - 0.48, 0.24),
                "brass_gold" if sl_i in (0, 2, 4, 6, 8) else "shutter_steel",
                sh_piv, rot=(0.0, 0.35, 0.0), bevel=0.01,
            )
        sh_piv.rotation_euler = (0.0, 0.0, math.radians(open_deg))

    return grp


def _build_mechanical_wave_strip(
    ctx: sds.Ctx,
    parent,
    name: str,
    strip_idx: int,
    ribbons: list[tuple[float, float, float, float, str, float]],
) -> bpy.types.Object:
    """
    Dựng cụm dải sóng kim loại bạc (`wave_silver`) – đồng vàng (`brass_gold`) uốn lượn sắc nét
    nhấp nhô ±0,30 m theo con lắc, chừa khe thoáng để lộ 3 đại bánh răng nằm ngang `g_sh1..3`.
    """
    grp = sds.group(ctx, name, parent)
    phase_base = strip_idx * 2.094

    for r_i, (x0, x1, y0, y1, mat_key, z_bias) in enumerate(ribbons):
        bm = bmesh.new()
        nx = max(24, int(abs(x1 - x0) * 1.3))
        ny = 5
        xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
        ys = [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]
        top_g, bot_g = [], []
        ph_r = phase_base + r_i * 1.15
        for y in ys:
            rt, rb = [], []
            for x in xs:
                crest = 0.44 * math.sin(x * 0.42 + ph_r) + 0.20 * math.cos(y * 0.65 - ph_r)
                # Hạ nhẹ tấm sóng quanh vùng đặt 3 bánh răng nằm ngang `g_sh1..3` (x ∈ [-4.4, +5.5], y ∈ [-22.4, -16.8]) để lộ trọn nan hoa đồng!
                dip = 0.0
                for gx, gy, gr in ((-2.40, -20.60, 2.05), (0.24, -18.62, 1.85), (3.54, -18.62, 2.05)):
                    d_g = math.hypot(x - gx, y - gy)
                    if d_g < gr + 0.85:
                        dip = max(dip, 0.58 * (1.0 - max(0.0, d_g - gr * 0.55) / (gr * 0.45 + 0.85)))
                zt = z_bias + 0.14 + crest - dip
                rt.append(bm.verts.new((x, y, zt)))
                rb.append(bm.verts.new((x, y, zt - 0.20)))
            top_g.append(rt)
            bot_g.append(rb)
        for j in range(ny):
            for i in range(nx):
                bm.faces.new([top_g[j][i], top_g[j][i + 1], top_g[j + 1][i + 1], top_g[j + 1][i]])
                bm.faces.new([bot_g[j][i], bot_g[j + 1][i], bot_g[j + 1][i + 1], bot_g[j][i + 1]])
        for i in range(nx):
            bm.faces.new([bot_g[0][i], bot_g[0][i + 1], top_g[0][i + 1], top_g[0][i]])
            bm.faces.new([bot_g[ny][i + 1], bot_g[ny][i], top_g[ny][i], top_g[ny][i + 1]])
        for j in range(ny):
            bm.faces.new([bot_g[j + 1][0], bot_g[j][0], top_g[j][0], top_g[j + 1][0]])
            bm.faces.new([bot_g[j][nx], bot_g[j + 1][nx], top_g[j + 1][nx], top_g[j][nx]])

        sds._finish(ctx, bm, f"{name}_ribbon_{r_i}", mat_key, grp, uv_scale=0.22, smooth=False)

    return grp


def build(scene: bpy.types.Scene, root: bpy.types.Object, mech, raw: dict) -> dict[str, bpy.types.Object]:
    mats = _recolor_clockwork_materials(sds.build_materials())
    _upgrade_clockwork_gear_materials(scene, mats)
    ctx = sds.Ctx(scene=scene, mats=mats)
    cw_static = sds.group(ctx, "CW_SDS_architecture", root)

    # 1) Hai khối cột lục giác thép sáng / đồng thau có khoét sẵn 2 hốc cửa chớp lớn + hốc gầm sân lễ đài
    cliffs_dict = sds.build_basalt_cliffs_and_curved_stairs(ctx, cw_static, clockwork_recesses=True)
    _remove_hierarchy(cliffs_dict["turf"])
    sds.box(ctx, "CW_left_cliff_deck", (-22.0, -7.8, sds.Z_LEFT_TOP - 0.10), (18.0, 21.2, 0.38), "courtyard_flag", cw_static, bevel=0.05)
    sds.box(ctx, "CW_left_cliff_brass_rim", (-22.0, -18.3, sds.Z_LEFT_TOP + 0.14), (18.2, 0.48, 0.34), "brass_gold", cw_static, bevel=0.03)

    # Dựng cầu thang & thanh răng đồng vàng cong trên dầm giàn thép hở + hốc lộ 3 đại bánh răng `g_st1..3` dưới gầm sân
    _build_clockwork_curved_brass_stairs(ctx, cliffs_dict["stairs"], cw_static)

    # 2) Hốc cửa chớp lớn sườn đảo TRÁI (lộ chồng 6 đại bánh răng đồng `g_wl1..6` Ø 3,24–4,44 m + vòng cổ ngữ xanh tím)
    _build_shutter_pair_y_face(
        ctx, cw_static, "CW_left_window",
        cx=-25.8, y_face=-21.75, z_mid=9.0, win_w=10.2, win_h=12.0,
        rune_r=4.55, rune_z=9.0,
    )
    # Hốc cửa chớp lớn sườn đảo PHẢI (lộ chồng 4 đại bánh răng đồng `g_wr1..4` Ø 3,12–4,29 m + vòng cổ ngữ xanh tím)
    _build_shutter_pair_x_face(
        ctx, cw_static, "CW_right_window",
        x_face=31.80, cy=-0.60, z_mid=8.9, win_w=10.4, win_h=11.8,
        rune_r=4.35, rune_y=-0.60, rune_z=8.9,
    )

    # 3) Nhà cổng 2 tháp vuông (~1,26×) + Cầu vòm giàn thép-đồng hở + Cầu rút dựng đứng 75° ở nhịp 0
    br_dict = sds.build_gatehouse_bridge_and_drawbridge(ctx, cw_static, drawbridge_raised_deg=75.0)
    _convert_gatehouse_to_steel_and_brass(ctx, br_dict["gatehouse"], cw_static)
    _convert_bridge_to_open_steel_truss(ctx, br_dict)

    drawbridge_obj = br_dict["drawbridge"]
    drawbridge_obj.parent = root
    _remove_hierarchy(br_dict["chains"])
    for p_i, py in enumerate((-4.5 - 1.65, -4.5 + 1.65)):
        pul = sds.prism(ctx, f"CW_gantry_pulley_{p_i}", 18, 0.48, -0.09, 0.09, "brass_gold", br_dict["gantry"], bevel=0.015)
        pul.location = (1.40, py, sds.Z_COURTYARD + 5.95)
        pul.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        sds.box(ctx, f"CW_drawbridge_rail_chain_{p_i}", (3.9, py, sds.Z_COURTYARD + 0.65), (4.6, 0.10, 0.10), "brass_gold", drawbridge_obj, bevel=0.01)

    # Tời trống đồng đặt trên bệ trước nhà cổng (`CW_winch_drum` quay tại [-19.2, -12.2, 19.6] theo `g_winch` 40T)
    winch_grp = sds.group(ctx, "CW_winch_drum", root)
    wx_p, wy_p, wz_p = -19.2, -12.2, 19.6
    drum_cyl = sds.prism(ctx, "CW_winch_barrel", 22, 0.72, -1.05, 1.05, "copper_pipe", winch_grp, bevel=0.02)
    drum_cyl.location = (wx_p, wy_p, wz_p)
    drum_cyl.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    for fl_s in (-1.08, 1.08):
        fl = sds.prism(ctx, f"CW_winch_flange_{fl_s}", 22, 0.98, fl_s - 0.07, fl_s + 0.07, "brass_gold", winch_grp, bevel=0.015)
        fl.location = (wx_p, wy_p, wz_p)
        fl.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    sds.box(ctx, "CW_winch_pedestal_L", (wx_p, wy_p - 1.28, sds.Z_LEFT_TOP + 0.45), (0.95, 0.28, 1.35), "brass_gold", cw_static, bevel=0.02)
    sds.box(ctx, "CW_winch_pedestal_R", (wx_p, wy_p + 1.28, sds.Z_LEFT_TOP + 0.45), (0.95, 0.28, 1.35), "brass_gold", cw_static, bevel=0.02)

    # 4) Sân lễ đài, Lâu đài Gothic (~1,28×) tường thép + mái đồng vàng & 3 Tháp tròn chóp nón vàng (`brass_gold`)
    fort_dict = sds.build_fortress_courtyard_and_keep(ctx, cw_static, cw_static, cone_mat_key="brass_gold")
    _convert_keep_to_steel_and_brass(ctx, fort_dict["keep"], cw_static)
    _remove_hierarchy(fort_dict["altar"])

    # Mặt số 3 vành đồng tâm trên sân lễ đài quanh chân giáo đỏ `Gáe Bulg` (16.0, -4.2, 18.0)
    ax, ay, az = sds.ALTAR_CENTER
    dial_grp = sds.group(ctx, "CW_courtyard_astrolabe_bezel", cw_static)
    sds.prism(ctx, "CW_astrolabe_outer_curb", 40, 4.52, az - 0.02, az + 0.26, "brass_gold", dial_grp, r_in=4.16, bevel=0.02).location = (ax, ay, 0.0)
    sds.prism(ctx, "CW_astrolabe_rune_track", 36, 3.62, az + 0.01, az + 0.15, "cw_rune_ring", dial_grp, r_in=3.30, bevel=0.01).location = (ax, ay, 0.0)
    sds.prism(ctx, "CW_astrolabe_center_hub", 24, 1.78, az + 0.01, az + 0.34, "brass_gold", dial_grp, r_in=0.22, bevel=0.02).location = (ax, ay, 0.0)
    for ptr_i in range(4):
        ang = ptr_i * (math.pi * 0.5) + math.radians(45.0)
        sds.box(
            ctx, f"CW_astrolabe_cardinal_{ptr_i}",
            (ax + 4.32 * math.cos(ang), ay + 4.32 * math.sin(ang), az + 0.32),
            (0.60, 0.26, 0.24), "brass_gold", dial_grp, rot=(0.0, 0.0, ang), bevel=0.015,
        )

    # Vành khung đồng cửa sổ hoa hồng trên mặt tiền Lâu đài Gothic phóng đại ôm bánh `g_rose` 56T (Ø 2,32 m)
    rose_bezel = sds.prism(ctx, "CW_keep_rose_bezel", 32, 1.42, -0.16, 0.16, "brass_gold", cw_static, r_in=1.16, bevel=0.02)
    rose_bezel.location = (22.96, 3.14, 30.80)
    rose_bezel.rotation_mode = "QUATERNION"
    rose_bezel.rotation_quaternion = gk.axis_matrix((9.0, -10.0, 0.0)).to_quaternion()

    # Ô khung đồng cắt mở ở tháp tròn phải (`SDS_round_tower_1`) ôm bánh `g_twr` 42T (Ø 1,76 m) tại (28.65, 3.80, 24.60)
    sds.box(ctx, "CW_round_tower_slot_top", (28.75, 3.80, 25.68), (0.72, 2.20, 0.28), "brass_gold", cw_static, bevel=0.02)
    sds.box(ctx, "CW_round_tower_slot_bot", (28.75, 3.80, 23.52), (0.72, 2.20, 0.28), "brass_gold", cw_static, bevel=0.02)
    sds.box(ctx, "CW_round_tower_slot_F", (28.75, 2.76, 24.60), (0.72, 0.28, 2.30), "brass_gold", cw_static, bevel=0.02)
    sds.box(ctx, "CW_round_tower_slot_B", (28.75, 4.84, 24.60), (0.72, 0.28, 2.30), "brass_gold", cw_static, bevel=0.02)

    # 5) Con lắc đồng thau `CW_pendulum` treo tại [27.32, -2.04, 10.80] m
    pend_grp = sds.group(ctx, "CW_pendulum", root)
    px, py, pz = 27.32, -2.04, 10.80
    rod_len = 4.20
    sds.box(ctx, "CW_pendulum_rod", (px, py, pz - rod_len * 0.5), (0.12, 0.16, rod_len), "shutter_steel", pend_grp, bevel=0.01)
    bob = sds.prism(ctx, "CW_pendulum_bob", 24, 0.88, -0.16, 0.16, "brass_gold", pend_grp, bevel=0.025)
    bob.location = (px, py, pz - rod_len)
    bob.rotation_euler = (0.0, math.pi * 0.5, 0.0)

    # 6) Khung bệ biển cơ khí lộ hàng 6 đại bánh răng `g_sea1..6` (Ø 2,97 m) mặt trước + 10 dải sóng bạc-đồng xen 3 đại bánh răng nằm `g_sh1..3`
    sea_frame = sds.group(ctx, "CW_sea_cutaway_frame", cw_static)
    sds.box(ctx, "CW_sea_floor_plate", (6.0, 0.0, sds.Z_SEA_BOT - 0.16), (56.4, 46.0, 0.34), "basalt_dark", sea_frame, bevel=0.04)
    sds.box(ctx, "CW_sea_back_wall", (6.0, sds.HALF_Y - 0.25, -1.50), (56.4, 0.50, 3.0), "fort_stone", sea_frame, bevel=0.03)
    sds.box(ctx, "CW_sea_right_wall", (sds.HALF_X - 0.25, 0.0, -1.50), (0.50, 46.0, 3.0), "fort_stone", sea_frame, bevel=0.03)
    sds.box(ctx, "CW_sea_front_sill", (4.5, -22.62, -2.84), (45.2, 0.62, 0.38), "brass_gold", sea_frame, bevel=0.025)
    sds.box(ctx, "CW_sea_front_backplate", (4.5, -20.85, -1.45), (45.2, 0.28, 2.85), "recess_dark", sea_frame, bevel=0.02)
    for col_x in (-17.1, -9.9, -2.7, 4.5, 11.7, 18.9, 26.1):
        sds.box(ctx, f"CW_sea_stanchion_{col_x}", (col_x, -22.62, -1.45), (0.48, 0.62, 2.75), "brass_gold", sea_frame, bevel=0.02)
    pipe_L = sds.prism(ctx, "CW_copper_sea_pipe", 14, 0.20, -22.0, 27.0, "copper_pipe", sea_frame, bevel=0.01)
    pipe_L.location = (0.0, -21.65, -2.55)
    pipe_L.rotation_euler = (0.0, math.pi * 0.5, 0.0)

    # 3 cụm dải sóng kim loại bạc (`wave_silver`) & đồng vàng (`brass_gold`) đan xen nhau nhấp nhô ±0,30 m (`CW_wave_strip_0..2`)
    wave0 = _build_mechanical_wave_strip(
        ctx, root, "CW_wave_strip_0", 0,
        [
            (-19.5, 33.4, -22.2, -20.4, "brass_gold", 0.04),
            (-19.5, 33.4, -20.3, -18.5, "wave_silver", 0.00),
            (-18.5, 33.4, -18.4, -16.8, "brass_gold", 0.02),
            (-16.5, 33.4, -16.7, -15.2, "wave_steel", -0.02),
        ],
    )
    wave1 = _build_mechanical_wave_strip(
        ctx, root, "CW_wave_strip_1", 1,
        [
            (-11.4, 2.5, -15.1, -12.2, "wave_silver", 0.03),
            (-11.4, 2.5, -12.1, -9.0, "brass_gold", 0.05),
            (-11.4, 2.5, -8.9, -5.6, "wave_silver", 0.01),
            (18.0, 33.4, -15.1, -11.6, "wave_silver", 0.02),
        ],
    )
    wave2 = _build_mechanical_wave_strip(
        ctx, root, "CW_wave_strip_2", 2,
        [
            (-11.2, 2.3, -5.5, 1.5, "brass_gold", 0.02),
            (-11.2, 2.3, 1.6, 9.0, "wave_silver", 0.00),
            (-11.2, 2.3, 9.1, 16.5, "wave_steel", -0.02),
        ],
    )

    # Thuyền dài Celtic phóng to ~1,6× (`8,4 × 3,1 × 5,6 m`, nhún ±0,15 m theo sóng bạc-đồng)
    ship_glb = sds.find_sculpt_path(ctx, ("e6_celtic_longship.glb",), ("longship", "ship"))
    if ship_glb is not None:
        ship = sds.import_sculpt(
            ctx, ship_glb, "SDS_celtic_longship", decimate=0.78, max_tris=24_000,
            width=8.4, depth=3.1, height=5.6, mesh_pre_rot_z=-math.pi * 0.5,
        )
    else:
        ship = sds._build_procedural_longship(ctx, "SDS_celtic_longship", None)
    ship.rotation_mode = "XYZ"
    ship.location = (sds.LONGSHIP_POS[0], sds.LONGSHIP_POS[1], 0.28)
    ship.rotation_euler = (0.0, 0.0, sds.CAM_AZ_RAD)
    ship.parent = root
    ship["is_sculpt"] = True
    ship["sculpt_kind"] = "e6_celtic_longship"

    return {
        "pendulum": pend_grp,
        "drawbridge": drawbridge_obj,
        "winch_drum": winch_grp,
        "wave_strip_0": wave0,
        "wave_strip_1": wave1,
        "wave_strip_2": wave2,
        "celtic_longship": ship,
        "basalt_cliffs": cliffs_dict["basalt"],
        "fortress_courtyard": fort_dict["courtyard"],
        "gothic_keep": fort_dict["keep"],
        "gatehouse": br_dict["gatehouse"],
        "arch_bridge": br_dict["bridge"],
        "spear_and_vortex": fort_dict["spear"],
    }
