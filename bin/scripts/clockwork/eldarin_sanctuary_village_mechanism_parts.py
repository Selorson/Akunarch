"""Bộ phận kiến trúc & cơ khí riêng cho Cao Nguyên Ánh Sáng & Thánh Thôn Cổ Thụ Eldarin (A2 `eldarin-sanctuary-village` — CMP v3).

Tái sử dụng `eldarin_sanctuary_village_parts.py` (cổ thụ đã dời về sau-phải `(1.6, 9.6)`, cổng vòm `(-10.2, 2.8)`, 4 nhà khung gỗ, bến thuyền, thuyền gỗ)
kết hợp vật liệu cơ khí sáng rõ chuẩn studio (đồng thau vàng sáng, đồng cổ ấm, thép xanh slate, dây bạc xoắn, thuỷ tinh ngọc lam trong suốt Cycles + glTF):
  - Bệ thép hình chữ D cắt bậc thật (`CW_d_steel_base`, `R = 17.5 m`) có rãnh viền đồng ôm sát vành răng `g_rim_ring` 300T (`R = 17.70 m`, 0 thanh chống thò ngoài) + 2 bảng đồng viền khắc KHÔNG CHỮ (L4)
  - Khay đồng hồ nước + suối kính ngọc lam trong suốt (`CW_brass_lake_tray`, `CW_glass_stream`)
  - Trống cơ khí tròn 2 tầng gọn (`R = 6.5 / 5.6 m`) mở khoang mặt tiền dưới gốc cổ thụ `(1.6, 9.6)` lộ khối tim H & vành `g_drum_ring` 140T, tách thoáng khỏi cổng vòm bên trái
  - Cầu vòm giàn thép tán đinh (`CW_iron_truss_bridge`) + máng hở sườn bên & dải kính ngọc lam trong suốt đặt sau lưng 3 rulô đồng `g_wh1..3` (lộ 100% cả 3 rulô trước camera) & 2 bánh đứng `g_bw1, g_bw2`
  - Chuông đồng treo dưới cổng vòm vàng (`CW_portal_bell`), mặt số chân cổng (`CW_portal_dial_ring`), búa gõ (`CW_portal_hammer`)
  - Tán lá đồng vàng kim (`copper_leaf`) đính hoa pha lê ngọc lam + vành đồng đỡ 12 bánh răng tán cây hướng thẳng về camera
"""

from __future__ import annotations

import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

for _p in (r"E:\Akunarch\bin\scripts\monuments", r"E:\Akunarch\bin\scripts\clockwork"):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import eldarin_sanctuary_village_parts as ep  # noqa: E402
import _aaa_monument_kit as kit  # noqa: E402
import gear_kit_blender as gk  # noqa: E402

MM = gk.MM

# Các object thiên nhiên của bản thật bị lược bỏ khi chuyển sang bản cơ khí
DROP_PREFIXES = (
    "ESV_curved_stair_grp",
    "ESV_stair_step_",
    "ESV_stone_bridge",
    "ESV_arch_bridge",
    "ESV_bridge_post_",
    "ESV_waterfall_",
    "ESV_upper_pool",
)


def _make_translucent_turquoise_glass() -> bpy.types.Material:
    """Kính thuỷ tinh ngọc lam trong suốt thật trong cả Cycles lẫn glTF (`BLEND`, Alpha=0.26, Transmission=0.85)."""
    mat = ep._build_crystal_emissive_material(
        "ESV_CW_GlassWater",
        "marble_01",
        base_rgb=(0.16, 0.76, 0.82),
        emit_rgb=(0.20, 0.84, 0.88),
        emit_strength=0.24,
        rough_scale=0.08,
        metallic=0.04,
    )
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = True
    if mat.node_tree:
        for nd in mat.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                if "Alpha" in nd.inputs:
                    nd.inputs["Alpha"].default_value = 0.26
                if "Transmission Weight" in nd.inputs:
                    nd.inputs["Transmission Weight"].default_value = 0.85
                if "Roughness" in nd.inputs:
                    nd.inputs["Roughness"].default_value = 0.08
    return mat


def _clockwork_materials(base_mats: dict) -> dict:
    """Bảng vật liệu kim loại sáng rõ trong môi trường studio nền tối (#0B0E14), metallic 0.74..0.82 không bị đen."""
    ph = kit.build_polyhaven_gltf_material
    mats = dict(base_mats)
    mats.update(
        {
            "brass": ph(
                "ESV_CW_Brass",
                "metal_plate_02",
                base_override_linear=(0.88, 0.66, 0.25),
                metallic=0.80,
                rough_scale=0.42,
                contrast=1.22,
            ),
            "bronze": ph(
                "ESV_CW_AgedBronze",
                "metal_plate_02",
                base_override_linear=(0.54, 0.39, 0.22),
                metallic=0.76,
                rough_scale=0.52,
            ),
            "blued_steel": ph(
                "ESV_CW_BluedSteel",
                "metal_plate_02",
                base_override_linear=(0.30, 0.36, 0.46),
                metallic=0.74,
                rough_scale=0.50,
            ),
            "dark_iron": ph(
                "ESV_CW_DarkIron",
                "metal_plate_02",
                base_override_linear=(0.24, 0.27, 0.33),
                metallic=0.75,
                rough_scale=0.54,
            ),
            "copper_roof": ph(
                "ESV_CW_CopperRoof",
                "metal_plate_02",
                base_override_linear=(0.74, 0.40, 0.19),
                metallic=0.78,
                rough_scale=0.46,
            ),
            "copper_leaf": ph(
                "ESV_CW_GoldenLeaf",
                "metal_plate_02",
                base_override_linear=(0.86, 0.64, 0.23),
                metallic=0.78,
                rough_scale=0.44,
            ),
            "copper_pine": ph(
                "ESV_CW_CopperPine",
                "metal_plate_02",
                base_override_linear=(0.28, 0.52, 0.42),
                metallic=0.74,
                rough_scale=0.48,
            ),
            "silver_wire": ph(
                "ESV_CW_SilverWire",
                "metal_plate_02",
                base_override_linear=(0.86, 0.89, 0.94),
                metallic=0.80,
                rough_scale=0.36,
            ),
            "glass_water": _make_translucent_turquoise_glass(),
            "stone_wall": ph(
                "ESV_CW_WallBronze",
                "metal_plate_02",
                base_override_linear=(0.50, 0.37, 0.21),
                metallic=0.76,
                rough_scale=0.54,
            ),
            "stone_trim": ph(
                "ESV_CW_TrimBrass",
                "metal_plate_02",
                base_override_linear=(0.82, 0.60, 0.23),
                metallic=0.80,
                rough_scale=0.44,
            ),
            "cobble": ph(
                "ESV_CW_CobbleBrass",
                "metal_plate_02",
                base_override_linear=(0.70, 0.52, 0.23),
                metallic=0.76,
                rough_scale=0.50,
            ),
        }
    )
    return mats


def _reskin_generated_gears_and_shafts(scene, mats: dict) -> None:
    """Thay vật liệu đen metallic=1.0 mặc định trên các bánh răng CW_g_* và trục CW_s_* sang đồng vàng & thép xanh sáng."""
    for ob in scene.objects:
        if ob.type != "MESH" or not ob.name.startswith("CW_"):
            continue
        if ob.name.startswith("CW_s_"):
            ob.data.materials.clear()
            ob.data.materials.append(mats["blued_steel"])
        elif ob.name.startswith("CW_g_"):
            cur_names = " ".join(m.name.lower() for m in ob.data.materials if m is not None)
            target = mats["blued_steel"] if "steel" in cur_names else mats["brass"]
            ob.data.materials.clear()
            ob.data.materials.append(target)


def _purge_replaced(scene) -> None:
    kill = [
        o
        for o in list(scene.objects)
        if any(o.name == p or o.name.startswith(p) for p in DROP_PREFIXES)
    ]
    for o in kill:
        bpy.data.objects.remove(o, do_unlink=True)


def _build_cutaway_stepped_chassis(ctx: ep.Ctx, name: str, parent) -> bpy.types.Object:
    """Thân bệ thép chữ D cắt bậc thật (R=17.48 m để răng g_rim_ring R_pitch=17.70 m ôm sát ngay mép thành bệ):
    - Góc trước-phải (x > 0.3 và y < -2.0): hạ xuống z = 0.55 m mở thoáng khay đồng hồ nước & 3 rulô thác!
    - Nửa làng trước-trái: mặt sàn z = 6.20 m để 3 nhà N1..N3 và 12 bánh bậc thang g_st1..12 đứng nổi hoàn toàn!
    - Góc sau-phải (x > 2.2 và y >= -2.0): bậc cao z = 11.40 m đỡ cầu giàn thép, hồ trên, nhà N4 & 2 bánh đứng g_bw1/2!
    """
    bm = bmesh.new()
    n_grid = 30
    r_max = 17.48
    top_grid, bot_grid = [], []
    for iy in range(n_grid + 1):
        y = -17.48 + 34.96 * (iy / n_grid)
        row_t, row_b = [], []
        for ix in range(n_grid + 1):
            x = -17.48 + 34.96 * (ix / n_grid)
            # Bo tròn 3 góc ngoài theo hình chữ D (giữ góc trước-phải +X,-Y vuông vức cho khay hồ)
            if not (x > 0.0 and y < -1.8):
                rr = math.hypot(x, y)
                if rr > r_max:
                    x *= r_max / rr
                    y *= r_max / rr
            if x > 0.3 and y < -2.0:
                zt = 0.55
            elif x > 2.2 and y >= -2.0:
                zt = 11.40
            else:
                zt = 6.20
            row_t.append(bm.verts.new((x, y, zt)))
            row_b.append(bm.verts.new((x, y, -1.60)))
        top_grid.append(row_t)
        bot_grid.append(row_b)

    for iy in range(n_grid):
        for ix in range(n_grid):
            bm.faces.new([top_grid[iy][ix], top_grid[iy][ix + 1], top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix]])
            bm.faces.new([bot_grid[iy][ix], bot_grid[iy + 1][ix], bot_grid[iy + 1][ix + 1], bot_grid[iy][ix + 1]])
    for ix in range(n_grid):
        bm.faces.new([bot_grid[0][ix], bot_grid[0][ix + 1], top_grid[0][ix + 1], top_grid[0][ix]])
        bm.faces.new([bot_grid[n_grid][ix + 1], bot_grid[n_grid][ix], top_grid[n_grid][ix], top_grid[n_grid][ix + 1]])
    for iy in range(n_grid):
        bm.faces.new([bot_grid[iy + 1][0], bot_grid[iy][0], top_grid[iy][0], top_grid[iy + 1][0]])
        bm.faces.new([bot_grid[iy][n_grid], bot_grid[iy + 1][n_grid], top_grid[iy + 1][n_grid], top_grid[iy][n_grid]])

    chassis = ep._finish(ctx, bm, name, "blued_steel", parent, uv_scale=0.18, smooth=False)
    chassis.data.materials.append(ctx.mats["bronze"])
    for poly in chassis.data.polygons:
        if poly.normal.z > 0.75 and poly.center.z > 1.0:
            poly.material_index = 1
    return chassis


def _build_d_arc_brass_bezel(
    ctx: ep.Ctx,
    name: str,
    r_in: float,
    r_out: float,
    z0: float,
    z1: float,
    parent,
) -> bpy.types.Object:
    """Vành nẹp đồng hình cung chữ D (từ góc 0° vòng qua +Y, -X đến -90°) ôm sát thành bệ thép mà không chắn lòng hồ (+X,-Y)."""
    bm = bmesh.new()
    n_seg = 48
    a_start = 0.0
    a_end = 1.5 * math.pi  # 0 -> 270 deg (qua +Y, -X, tới -Y)
    rings = []
    for k in range(n_seg + 1):
        a = a_start + (a_end - a_start) * (k / n_seg)
        ca, sa = math.cos(a), math.sin(a)
        v_ib = bm.verts.new((r_in * ca, r_in * sa, z0))
        v_ob = bm.verts.new((r_out * ca, r_out * sa, z0))
        v_ot = bm.verts.new((r_out * ca, r_out * sa, z1))
        v_it = bm.verts.new((r_in * ca, r_in * sa, z1))
        rings.append((v_ib, v_ob, v_ot, v_it))
    for k in range(n_seg):
        ib0, ob0, ot0, it0 = rings[k]
        ib1, ob1, ot1, it1 = rings[k + 1]
        bm.faces.new([ib0, ob0, ob1, ib1])
        bm.faces.new([ob0, ot0, ot1, ob1])
        bm.faces.new([ot0, it0, it1, ot1])
        bm.faces.new([it0, ib0, ib1, it1])
    ib0, ob0, ot0, it0 = rings[0]
    bm.faces.new([ib0, it0, ot0, ob0])
    ibn, obn, otn, itn = rings[-1]
    bm.faces.new([ibn, obn, otn, itn])
    return ep._finish(ctx, bm, name, "brass", parent, uv_scale=0.28, smooth=True)


def _build_d_shaped_steel_base(ctx: ep.Ctx, parent) -> bpy.types.Object:
    """Bệ thép hình chữ D cắt bậc tán đinh + rãnh viền đồng ôm gọn g_rim_ring (0 thanh chống thò ngoài) + khay đồng hồ nước + 2 bảng đồng KHÔNG CHỮ."""
    g = ep.group(ctx, "CW_d_steel_base", parent)

    _build_cutaway_stepped_chassis(ctx, "CW_base_stepped_hull", g)

    # Bệ đỡ cục bộ cho nhà N1 (z=6.2..7.8), N3 (z=6.2..6.8) và trụ tròn cổng vòm (-10.2, 2.8, z=6.2..13.5)
    ep.box(ctx, "CW_house0_pedestal", (-12.0, -7.2, 7.0), (6.8, 7.6, 1.6), "bronze", g, rot=(0, 0, math.radians(38.0)), bevel=0.03)
    ep.box(ctx, "CW_house2_pedestal", (-1.0, -7.6, 6.5), (5.4, 6.0, 0.6), "bronze", g, rot=(0, 0, math.radians(38.0)), bevel=0.03)
    ep.prism(ctx, "CW_portal_column_drum", 28, 4.3, 6.2, 13.5, "blued_steel", g, bevel=0.03).location = (ep.PORTAL_POS[0], ep.PORTAL_POS[1], 0.0)
    ep.tube(ctx, "CW_portal_column_band_0", 4.1, 4.5, 9.6, 10.0, "brass", g, seg=28, bevel=0.02).location = (ep.PORTAL_POS[0], ep.PORTAL_POS[1], 0.0)
    ep.tube(ctx, "CW_portal_column_band_1", 4.1, 4.5, 13.1, 13.5, "brass", g, seg=28, bevel=0.02).location = (ep.PORTAL_POS[0], ep.PORTAL_POS[1], 0.0)

    # Trụ đồng đỡ từng bánh răng bậc cầu thang g_st1..g_st12 (nổi rõ dải cầu thang bánh răng vàng)
    for obj in list(ctx.scene.objects):
        if obj.name.startswith("CW_s_st") and obj.name[7:].isdigit():
            idx_st = int(obj.name[7:])
            sx, sy, sz = obj.location.x, obj.location.y, obj.location.z
            if sz > 6.35:
                col = ep.prism(ctx, f"CW_stair_pillar_{idx_st}", 12, 0.24, 6.2, sz - 0.18, "brass", g, bevel=0.015)
                col.location = (sx, sy, 0.0)

    # Vành chân đế đồng & 2 nẹp gờ đồng ôm sát trên/dưới vành răng g_rim_ring (z=4.80 m, R_pitch=17.70 m — KHÔNG có thanh chống thò ngoài!)
    _build_d_arc_brass_bezel(ctx, "CW_base_foot_brass_ring", 17.25, 17.88, -1.58, -1.12, g)
    _build_d_arc_brass_bezel(ctx, "CW_rim_bezel_lower", 17.15, 17.86, 4.32, 4.56, g)
    _build_d_arc_brass_bezel(ctx, "CW_rim_bezel_upper", 17.15, 17.86, 5.04, 5.28, g)
    # Gờ đỡ mảnh ngay sát mặt dưới vành trong của g_rim_ring (r=17.05..17.52 m) để đoạn cung băng qua góc hồ liền lạc
    ep.tube(ctx, "CW_rim_inner_track", 17.05, 17.52, 4.42, 4.58, "bronze", g, seg=64, bevel=0.015)

    # 2 Bảng đồng mặt trước bệ: CHỈ CÓ VIỀN KHẮC NỔI, TUYỆT ĐỐI KHÔNG CHỮ (L4)
    for pi, (px, py, rot_deg) in enumerate(((5.8, -17.65, 0.0), (13.4, -17.65, 0.0))):
        pl_g = ep.group(ctx, f"CW_brass_plaque_blank_{pi}", g)
        ep.box(ctx, f"CW_plaque_plate_{pi}", (0, 0, 0), (3.5, 0.14, 1.22), "bronze", pl_g, bevel=0.015)
        ep.box(ctx, f"CW_plaque_border_T_{pi}", (0, -0.07, 0.53), (3.3, 0.08, 0.10), "brass", pl_g, bevel=0.01)
        ep.box(ctx, f"CW_plaque_border_B_{pi}", (0, -0.07, -0.53), (3.3, 0.08, 0.10), "brass", pl_g, bevel=0.01)
        ep.box(ctx, f"CW_plaque_border_L_{pi}", (-1.60, -0.07, 0.0), (0.10, 0.08, 1.14), "brass", pl_g, bevel=0.01)
        ep.box(ctx, f"CW_plaque_border_R_{pi}", (1.60, -0.07, 0.0), (0.10, 0.08, 1.14), "brass", pl_g, bevel=0.01)
        pl_g.location = (px, py, 0.15)
        pl_g.rotation_euler = (0.0, 0.0, math.radians(rot_deg))

    # Khay đồng hồ nước + mặt nước kính ngọc lam trong suốt ở góc trước (+X, -Y)
    ep.box(ctx, "CW_brass_lake_tray", (8.9, -9.8, 0.72), (16.8, 15.2, 0.32), "brass", g, bevel=0.03)
    ep.box(ctx, "CW_brass_lake_rim_F", (8.9, -17.42, 1.38), (17.0, 0.48, 1.65), "brass", g, bevel=0.025)
    ep.box(ctx, "CW_brass_lake_rim_R", (17.42, -9.8, 1.38), (0.48, 15.2, 1.65), "brass", g, bevel=0.025)
    ep.box(ctx, "CW_glass_stream", (8.8, -9.7, 1.38), (16.2, 14.4, 0.72), "glass_water", g, bevel=0.02, uv=0.20)
    # Hồ kính thượng nguồn phía trên cầu giàn thép
    ep.box(ctx, "CW_upper_glass_pool", (7.4, 1.8, 11.62), (5.8, 6.2, 0.36), "glass_water", g, bevel=0.02, uv=0.22)

    return g


def _build_two_tier_drum(ctx: ep.Ctx, parent) -> bpy.types.Object:
    """Trống cơ khí tròn 2 tầng gọn (R=6.5/5.6 m) dưới gốc cổ thụ tại (1.6, 9.6, z=6.2..22.0 m), mở rộng khoang mặt tiền lộ khối tim H."""
    g = ep.group(ctx, "CW_tree_drum_grp", parent)
    tx, ty = ep.TREE_POS[0], ep.TREE_POS[1]

    # Tầng đế trống (z = 6.2 -> 11.6 m, R = 6.8 m) + Tầng 1 (z = 11.6 -> 16.8 m, R = 6.5 m) + Tầng 2 (z = 16.8 -> 22.0 m, R = 5.6 m)
    ep.prism(ctx, "CW_drum_base_pedestal", 28, 6.8, 6.2, 11.6, "blued_steel", g, bevel=0.03).location = (tx, ty, 0.0)
    ep.tube(ctx, "CW_drum_t1_shell", 5.8, 6.55, 11.6, 12.3, "brass", g, seg=36, bevel=0.03).location = (tx, ty, 0.0)
    ep.tube(ctx, "CW_drum_t1_cap", 5.8, 6.65, 16.2, 16.8, "brass", g, seg=36, bevel=0.03).location = (tx, ty, 0.0)
    ep.prism(ctx, "CW_drum_t1_core", 24, 2.8, 11.6, 16.8, "bronze", g, bevel=0.03).location = (tx, ty, 0.0)

    ep.tube(ctx, "CW_drum_t2_shell", 4.9, 5.65, 16.8, 17.5, "brass", g, seg=36, bevel=0.03).location = (tx, ty, 0.0)
    ep.tube(ctx, "CW_drum_t2_crown", 4.9, 5.95, 21.3, 22.1, "brass", g, seg=36, bevel=0.03).location = (tx, ty, 0.0)
    ep.prism(ctx, "CW_drum_t2_core", 24, 2.3, 16.8, 22.0, "blued_steel", g, bevel=0.03).location = (tx, ty, 0.0)

    # Cột trụ đồng quanh trống (chừa trống rộng cung mặt tiền -110° .. -5° để thấy trọn con lắc & khối bánh thoát H!)
    for i in range(12):
        a = 2.0 * math.pi * i / 12.0
        a_deg = math.degrees(math.atan2(math.sin(a), math.cos(a)))
        if -110.0 <= a_deg <= -5.0:
            continue
        px1, py1 = tx + 6.20 * math.cos(a), ty + 6.20 * math.sin(a)
        ep.prism(ctx, f"CW_drum_t1_col_{i}", 10, 0.24, 12.3, 16.2, "brass", g).location = (px1, py1, 0.0)
        px2, py2 = tx + 5.30 * math.cos(a), ty + 5.30 * math.sin(a)
        ep.prism(ctx, f"CW_drum_t2_col_{i}", 10, 0.20, 17.5, 21.3, "brass", g).location = (px2, py2, 0.0)

    return g


def _build_flat_ribbon(
    ctx: ep.Ctx,
    name: str,
    spine_pts: list[tuple[float, float, float]],
    width_x: float,
    thick: float,
    mat_key: str,
    parent,
) -> bpy.types.Object:
    """Tấm máng phẳng / dải thác kính mỏng theo chiều X (KHÔNG dùng ống tròn đặc che bánh răng)."""
    bm = bmesh.new()
    rings = []
    hw = width_x * 0.5
    ht = thick * 0.5
    for x0, y0, z0 in spine_pts:
        v_lf = bm.verts.new((x0 - hw, y0 - ht, z0 + ht))
        v_rf = bm.verts.new((x0 + hw, y0 - ht, z0 + ht))
        v_rb = bm.verts.new((x0 + hw, y0 + ht, z0 - ht))
        v_lb = bm.verts.new((x0 - hw, y0 + ht, z0 - ht))
        rings.append((v_lf, v_rf, v_rb, v_lb))
    for i in range(len(rings) - 1):
        lf0, rf0, rb0, lb0 = rings[i]
        lf1, rf1, rb1, lb1 = rings[i + 1]
        bm.faces.new([lf0, rf0, rf1, lf1])
        bm.faces.new([rf0, rb0, rb1, rf1])
        bm.faces.new([rb0, lb0, lb1, rb1])
        bm.faces.new([lb0, lf0, lf1, lb1])
    lf0, rf0, rb0, lb0 = rings[0]
    bm.faces.new([lf0, lb0, rb0, rf0])
    lfn, rfn, rbn, lbn = rings[-1]
    bm.faces.new([lfn, rfn, rbn, lbn])
    return ep._finish(ctx, bm, name, mat_key, parent, uv_scale=0.32, smooth=True)


def _build_iron_truss_bridge_and_waterfalls(ctx: ep.Ctx, parent) -> bpy.types.Object:
    """Cầu vòm giàn thép tán đinh + máng hở sườn bên & dải thác kính trong suốt đặt SAU lưng 3 rulô g_wh1..3 (lộ 100% rulô!)."""
    g = ep.group(ctx, "CW_bridge_waterfall_grp", parent)

    kit.add_stone_arch_bridge_or_gate(
        ctx.scene,
        "CW_iron_truss_bridge",
        (2.4, -2.4),
        (8.8, -0.4),
        z_foot=9.2,
        z_crown_inner=11.05,
        arch_thickness=0.72,
        deck_width=3.0,
        mat_stone=ctx.mats["blued_steel"],
        mat_trim=ctx.mats["brass"],
        parent=g,
        n_voussoirs=13,
        with_parapet=True,
    )

    # 3 rulô đồng CW_g_wh1..3 nằm tại x = 6.60 m (dài 1.80 m -> x in [5.70, 7.50]),
    # tâm (y, z) = (-3.80, 6.20), (-5.38, 4.62), (-6.97, 3.03), bán kính đỉnh răng R = 1.20 m.
    # Đặt đáy máng đồng CW_waterfall_chute_0 lùi hẳn ra PHÍA SAU / DƯỚI rulô (y + 1.18, z - 0.88)
    # kèm 2 thanh gờ đỡ trục hai bên sườn (x = 5.20 và x = 8.00) -> mặt trước 3 rulô lộ thiên 100%!
    bed0_pts = [
        (6.60, -1.95, 10.65),
        (6.60, -2.62, 5.32),
        (6.60, -4.20, 3.74),
        (6.60, -5.79, 2.15),
        (6.60, -7.65, 1.35),
    ]
    _build_flat_ribbon(ctx, "CW_waterfall_chute_0", bed0_pts, width_x=2.45, thick=0.16, mat_key="brass", parent=g)
    for side_nm, rx in (("CW_waterfall_rail_L", 5.24), ("CW_waterfall_rail_R", 7.96)):
        rail_pts = [(rx, y - 0.85, z + 0.65) for (_, y, z) in bed0_pts]
        _build_flat_ribbon(ctx, side_nm, rail_pts, width_x=0.18, thick=0.34, mat_key="brass", parent=g)

    # Dải thác kính ngọc lam mỏng (dày 0.14 m, Alpha = 0.26, Transmission = 0.85) lướt sát sau lưng rulô xuống mặt hồ
    glass0_pts = [
        (6.60, -1.85, 11.15),
        (6.60, -2.90, 5.65),
        (6.60, -4.48, 4.06),
        (6.60, -6.06, 2.48),
        (6.60, -8.40, 1.48),
    ]
    _build_flat_ribbon(ctx, "CW_waterfall_glass_0", glass0_pts, width_x=2.25, thick=0.14, mat_key="glass_water", parent=g)

    # Máng đồng phẳng + dải kính thác 1 bên cạnh 2 đại bánh răng đứng g_bw1 (x=10.4, y=3.95) & g_bw2 (x=14.3, y=3.95)
    bed1_pts = [
        (8.35, 4.55, 17.6),
        (8.15, 3.85, 15.5),
        (7.95, 3.15, 13.5),
        (7.75, 2.45, 11.65),
    ]
    _build_flat_ribbon(ctx, "CW_waterfall_chute_1", bed1_pts, width_x=1.65, thick=0.16, mat_key="brass", parent=g)
    glass1_pts = [(x, y - 0.18, z + 0.16) for (x, y, z) in bed1_pts]
    _build_flat_ribbon(ctx, "CW_waterfall_glass_1", glass1_pts, width_x=1.42, thick=0.12, mat_key="glass_water", parent=g)

    # Khung giá đồng đỡ trục phía sau lưng 2 bánh đứng g_bw1 (x=10.4), g_bw2 (x=14.3)
    ep.box(ctx, "CW_bw1_stanchion", (10.4, 4.68, 13.3), (0.55, 0.55, 4.2), "brass", g, bevel=0.02)
    ep.box(ctx, "CW_bw2_stanchion", (14.3, 4.68, 14.4), (0.55, 0.55, 6.2), "brass", g, bevel=0.02)

    return g


def _build_canopy_filigree_halos(ctx: ep.Ctx, parent) -> bpy.types.Object:
    """Vòng lồng đồng kim hoàn mảnh bao quanh cụm bánh răng vàng trên vòm cổ thụ đúng concept cơ khí."""
    g = ep.group(ctx, "CW_canopy_filigree_grp", parent)
    tx, ty = ep.TREE_POS[0], ep.TREE_POS[1]
    for hi, (r_h, z_h) in enumerate(((9.8, 37.8), (8.6, 42.4), (5.8, 46.2))):
        ring = ep.tube(ctx, f"CW_canopy_halo_{hi}", r_h - 0.20, r_h, z_h - 0.14, z_h + 0.14, "brass", g, seg=40, bevel=0.015)
        ring.location = (tx, ty, 0.0)
    return g


def _build_portal_bell_dial_and_hammer(ctx: ep.Ctx, parent, raw: dict) -> bpy.types.Object:
    """Chuông đồng lớn treo dưới vòm cổng vàng + mặt số đồng dưới chân cổng + búa gõ chuông."""
    px, py, pz = ep.PORTAL_POS
    bell_g = ep.group(ctx, "CW_portal_bell_grp", parent)

    # Mặt số đồng khắc 12 vạch chia nổi (không chữ) trên bệ cổng vòm
    ep.tube(ctx, "CW_portal_dial_ring", 2.5, 3.4, pz + 0.56, pz + 0.72, "brass", bell_g, seg=36, bevel=0.02).location = (px, py, 0.0)
    for ti in range(12):
        a = 2.0 * math.pi * ti / 12.0
        tx_d, ty_d = px + 2.95 * math.cos(a), py + 2.95 * math.sin(a)
        ep.box(ctx, f"CW_portal_dial_tick_{ti}", (tx_d, ty_d, pz + 0.74), (0.48, 0.14, 0.08), "blued_steel", bell_g, rot=(0, 0, a))

    # Chuông đồng lớn treo dưới đỉnh vòm cổng (lộ trọn bóng chuông vàng dưới lòng cổng vòm bên trái)
    ep.lathe(
        ctx,
        "CW_portal_bell",
        [(0.0, 1.25), (0.34, 1.25), (0.58, 0.85), (0.76, 0.26), (1.02, 0.0), (0.88, 0.0), (0.56, 0.72), (0.0, 1.12)],
        "brass",
        bell_g,
        segments=24,
        location=(px, py, pz + 4.45),
    )

    hm_mo = next(m for m in raw["motions"] if m["part"] == "hammer")
    piv = Vector(hm_mo["pivot_mm"]) * MM
    bm = bmesh.new()
    m_rod = Matrix.Translation(piv + Vector((0.50, 0.0, -0.18))) @ Matrix.Rotation(math.radians(72.0), 4, "Y")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.06, radius2=0.06, depth=1.05, matrix=m_rod)
    m_head = Matrix.Translation(piv + Vector((0.96, 0.0, -0.36)))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.22, radius2=0.18, depth=0.42, matrix=m_head)
    hammer_ob = ep._finish(ctx, bm, "CW_portal_hammer", "blued_steel", parent, uv_scale=0.5, smooth=True)
    return hammer_ob


def _build_pendulum(ctx: ep.Ctx, parent, raw: dict) -> bpy.types.Object:
    """Con lắc đồng hồ chính tại pivot_mm = [1600, 5200, 16200], dài 3.9 m, quả nặng đồng vàng lớn lộ mặt tiền trống."""
    p_mo = next(m for m in raw["motions"] if m["part"] == "pendulum")
    piv = Vector(p_mo["pivot_mm"]) * MM
    rod_len = 3.9
    bob_r = 0.96
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=12,
        radius1=0.07,
        radius2=0.07,
        depth=rod_len,
        matrix=Matrix.Translation(piv - Vector((0.0, 0.0, rod_len * 0.5))),
    )
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=28,
        radius1=bob_r,
        radius2=bob_r,
        depth=0.34,
        matrix=Matrix.Translation(piv - Vector((0.0, 0.0, rod_len))) @ Matrix.Rotation(math.pi / 2, 4, "X"),
    )
    return ep._finish(ctx, bm, "CW_pendulum", "brass", parent, uv_scale=0.4, smooth=True)


def _attach_cam_drum(ctx: ep.Ctx, mech) -> None:
    """Gắn hình trụ trống cam + 3 chốt gõ (nhịp 40, 42, 44) làm con của bánh răng CW_g_bell_cam."""
    drum_gear_obj = bpy.data.objects.get("CW_g_bell_cam")
    if drum_gear_obj is None:
        return
    bm = bmesh.new()
    r_drum = 0.88
    h_drum = 0.92
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=28,
        radius1=r_drum,
        radius2=r_drum,
        depth=h_drum,
        matrix=Matrix.Translation((0.0, 0.0, -0.55)),
    )
    for beat_pin in (40.0, 42.0, 44.0):
        ang = math.radians(beat_pin * 7.5)
        px = (r_drum + 0.14) * math.cos(ang)
        py = (r_drum + 0.14) * math.sin(ang)
        m_pin = Matrix.Translation((px, py, -0.55)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.065, radius2=0.055, depth=0.30, matrix=m_pin)
    ep._finish(ctx, bm, "CW_cd_bell_drum", "brass", drum_gear_obj, uv_scale=0.4, smooth=True)


def build(scene, root, mech, raw: dict) -> dict[str, bpy.types.Object]:
    """Entry point cho `assemble_mechanism_glb.py`: trả dict `part_id -> Object` nhận keyframe từ `motions`."""
    ctx = ep.Ctx(scene=scene, mats=_clockwork_materials(ep.build_materials()), is_clockwork=True)
    _reskin_generated_gears_and_shafts(scene, ctx.mats)
    arch = ep.group(ctx, "CW_architecture", root)

    # 1. Dựng bệ thép chữ D cắt bậc + khay hồ đồng + suối kính + trống cơ khí 2 tầng mở mặt tiền
    _build_d_shaped_steel_base(ctx, arch)
    _build_two_tier_drum(ctx, arch)

    # 2. Tái sử dụng đường cuội đồng, bến thuyền, thuyền gỗ, 4 nhà mái đồng đỏ, cổng vòm vàng & cổ thụ dây bạc + tán vàng
    ep.build_paths_bridge_and_dock(ctx, arch)
    _purge_replaced(scene)
    _build_iron_truss_bridge_and_waterfalls(ctx, arch)
    ep.build_village_houses_and_props(ctx, arch, roof_mat="copper_roof", pine_mat="copper_pine")
    ep.build_portal_arch(ctx, arch, arch_mat_override="brass")
    ep.build_sacred_tree(
        ctx, arch, bark_mat_override="silver_wire", leaf_mat_override="copper_leaf", canopy_scale_mult=0.72, flower_mat="crystal_flower"
    )
    _build_canopy_filigree_halos(ctx, arch)

    # 3. Chuông treo cổng vòm, mặt số chân cổng, búa gõ, con lắc & trống chốt
    hammer_ob = _build_portal_bell_dial_and_hammer(ctx, root, raw)
    pendulum_ob = _build_pendulum(ctx, root, raw)
    _attach_cam_drum(ctx, mech)

    return {
        "pendulum": pendulum_ob,
        "hammer": hammer_ob,
    }
