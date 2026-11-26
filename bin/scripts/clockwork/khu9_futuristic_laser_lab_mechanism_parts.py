r"""
Bộ phận riêng của Buồng Lõi Laser Cận Cảnh Khu 9 (E8-C v2 CMP) BẢN CƠ KHÍ (`3,20 × 1,90 × 2,50 m`) —
động cơ chung `assemble_mechanism_glb.py` tự gọi `build(scene, root, mech, raw)`.

Tinh chỉnh Vòng 1 CMP (`#86`):
  - Vỏ khung bàn & mặt bàn thép xám đen tán đinh (`riveted dark gunmetal`) viền nẹp đồng vàng, mở rộng 3 khoang gầm & cửa sổ trái.
  - Thay vật liệu `CW_brass` (`metallic=1.0` tối đen trong bóng râm) ngay trong bộ nhớ bằng đồng vàng satin bắt sáng ấm
    (`metallic=0.72, rough_scale=0.30`) cho toàn bộ 50 bánh răng `CW_g_*` để lấp đầy rực rỡ cả 3 hốc gầm, đỉnh nắp bồn,
    ô khoét mặt bàn trái, hai đĩa găng tay và sườn/lưng hộp màn hình cong!
  - Kính quang học trong suốt thật sự (`BLENDED`, `alpha=0.15`) trên trụ đứng, ống bán trụ ngang, vòm miệng trước và chụp chuông.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

import _aaa_monument_kit as kit
import khu9_futuristic_laser_lab_parts as klp

MM = 0.001


def _mm(v) -> Vector:
    return Vector(v) * MM


def _prep_quat(obj: bpy.types.Object) -> bpy.types.Object:
    obj.rotation_mode = "QUATERNION"
    return obj


def _reparent_keep_world(obj: bpy.types.Object, new_parent: bpy.types.Object) -> bpy.types.Object:
    bpy.context.view_layer.update()
    mw = obj.matrix_world.copy()
    obj.parent = new_parent
    obj.matrix_world = mw
    obj.rotation_mode = "QUATERNION"
    bpy.context.view_layer.update()
    return obj


def _brighten_clockwork_gears_in_memory():
    """Nâng sáng vật liệu bánh răng `CW_g_*` và trục `CW_s_*` ngay trong bộ nhớ (0 chạm `assemble_mechanism_glb.py`)."""
    warm_brass = kit.build_polyhaven_gltf_material(
        "KL_cw_gear_warm_gold", "metal_plate_02",
        base_override_linear=(0.86, 0.64, 0.24),
        metallic=0.72, rough_scale=0.30, contrast=1.20,
    )
    satin_steel = kit.build_polyhaven_gltf_material(
        "KL_cw_shaft_satin_steel", "metal_plate_02",
        base_override_linear=(0.30, 0.33, 0.38),
        metallic=0.70, rough_scale=0.36, contrast=1.15,
    )
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.name.startswith("CW_"):
            continue
        for i, m in enumerate(ob.data.materials):
            if m is None:
                continue
            low = m.name.lower()
            if "brass" in low:
                ob.data.materials[i] = warm_brass
            elif "steel" in low or "iron" in low:
                ob.data.materials[i] = satin_steel


def build_pendulum(ctx: klp.Ctx, parent: bpy.types.Object, pivot: Vector) -> bpy.types.Object:
    """Con lắc đồng mini dài 0,38 m + neo thoát hồng ngọc lắc quanh trục X trong khoang đầu trái gầm bàn."""
    g = _prep_quat(klp.group(ctx, "CW_pendulum", parent))
    g.location = tuple(pivot)
    length = 0.38
    klp.box(ctx, "CW_pendulum_rod", (0.0, 0.0, -0.5 * length), (0.014, 0.014, length), "kl_hull", g, bevel=0.002)
    klp.lathe(
        ctx, "CW_pendulum_bob",
        [(0.0, -0.026), (0.064, -0.018), (0.092, 0.0), (0.064, 0.018), (0.0, 0.026)],
        "kl_brass", g, segments=26, location=(0.0, 0.0, -length), rotation=(0.0, math.pi * 0.5, 0.0),
    )
    klp.lathe(
        ctx, "CW_pendulum_hub",
        [(0.0, -0.026), (0.030, -0.026), (0.030, 0.026), (0.0, 0.026)],
        "kl_brass", g, segments=18, location=(0.0, 0.0, 0.0), rotation=(0.0, math.pi * 0.5, 0.0),
    )
    for sgn in (-1, 1):
        arm = klp.box(ctx, f"CW_anchor_arm_{'LR'[sgn > 0]}", (0.0, 0.0, 0.0), (0.014, 0.095, 0.016), "kl_brass", g)
        arm.location = (0.055, sgn * 0.042, -0.044)
        arm.rotation_euler = (sgn * math.radians(28.0), 0.0, 0.0)
        pal = klp.box(ctx, f"CW_anchor_pallet_{'LR'[sgn > 0]}", (0.0, 0.0, 0.0), (0.016, 0.016, 0.030), "kl_ruby", g, bevel=0.002)
        pal.location = (0.058, sgn * 0.080, -0.078)
    return g


def build_bearing_bridges_and_planetary_spider(ctx: klp.Ctx, parent: bpy.types.Object):
    """
    Thanh cầu ổ trục ngang gọn khoẻ bằng thép gunmetal viền đồng (không chắn mặt bánh răng),
    tay kẹp trục sau trụ kính, giá chữ thập + chóp đỉnh `z = 2,50 m` trên nắp bồn, và giá đỡ cụm bánh răng sườn màn hình.
    """
    rig = klp.group(ctx, "CW_bearing_bridges_grp", parent)

    # 1. Thanh giằng ngang gọn khoẻ đỡ ổ trục trước trong 3 khoang gầm (không dựng cột đứng mảnh che bánh răng!)
    bay_bars = [
        ((-1.14, -0.64, 0.58), (-0.46, -0.55, 0.58)),
        ((-0.38, -0.40, 0.57), (0.40, -0.39, 0.57)),
        ((0.48, -0.42, 0.57), (1.20, -0.44, 0.57)),
    ]
    for bi, (pa, pb) in enumerate(bay_bars):
        klp.rod_between(ctx, f"CW_bay_cross_bridge_{bi}", Vector(pa), Vector(pb), 0.016, "kl_hull", rig)

    # 2. Tay kẹp đồng giữ trục truyền động đứng `s_tank_up` sau trụ kính + chữ thập đỉnh nắp bồn (chạm chuẩn z = 2,500 m!)
    for ci, zc in enumerate((1.08, 1.64, 2.18)):
        klp.rod_between(
            ctx, f"CW_tank_riser_clamp_{ci}",
            Vector((klp.TANK_CX, klp.TANK_CY + 0.42, zc)),
            Vector((-1.000, 0.540, zc)),
            0.018, "kl_brass", rig,
        )
    spider_z = 2.476
    klp.rod_between(ctx, "CW_tank_spider_X", Vector((-1.21, -0.02, spider_z)), Vector((-0.79, -0.02, spider_z)), 0.011, "kl_brass", rig)
    klp.rod_between(ctx, "CW_tank_spider_Y", Vector((-1.00, -0.23, spider_z)), Vector((-1.00, 0.19, spider_z)), 0.011, "kl_brass", rig)
    # Nút khóa đồng trung tâm đạt chuẩn đỉnh z = 2,500 m giữ nguyên bbox H = 2,50 m
    klp.lathe(
        ctx, "CW_tank_crown_finial",
        [(0.0, 2.465), (0.042, 2.465), (0.042, 2.488), (0.024, 2.500), (0.0, 2.500)],
        "kl_brass", rig, segments=24, location=(-1.00, -0.02, 0.0), smooth=False,
    )

    # 3. Gối đỡ đồng bên sườn trái hộp màn hình cho cụm bánh răng `g_scr_s1` & `g_scr_s2`
    klp.rod_between(ctx, "CW_screen_flank_arm", Vector((0.26, 0.46, 1.62)), Vector((0.18, 0.316, 1.752)), 0.014, "kl_brass", rig)


def build(scene: bpy.types.Scene, root: bpy.types.Object, mech, raw: dict) -> dict[str, bpy.types.Object]:
    ctx = klp.Ctx(scene, klp.build_materials(variant="mech"), is_clockwork=True)
    static_shell = klp.group(ctx, "CW_khu9_laser_static", root)

    # 1. Dựng toàn bộ vỏ bàn điều khiển laser cơ khí v2 qua đúng hàm dùng chung `build_laser_console(..., variant="mech")`
    console_root = klp.build_laser_console(ctx, parent=static_shell, scale=1.0, variant="mech")
    build_bearing_bridges_and_planetary_spider(ctx, static_shell)
    _brighten_clockwork_gears_in_memory()

    # 2. Tách các cụm chi tiết chuyển động ra trực tiếp dưới `CW_root` để xoay chính xác quanh `pivot_mm`
    by_name = {ch.name: ch for ch in console_root.children_recursive}
    mini_orrery = _reparent_keep_world(by_name["KL_cw_mini_orrery"], root)
    gauge_ptrs = {f"gauge_ptr_{i}": _reparent_keep_world(by_name[f"KL_cw_gauge_ptr_{i}"], root) for i in range(4)}
    plotter_arms = {f"plotter_arm_{i}": _reparent_keep_world(by_name[f"KL_cw_plotter_arm_{i}"], root) for i in range(3)}

    # 3. Con lắc đồng mini trong khoang đầu trái gầm bàn
    motions = {m["part"]: m for m in raw.get("motions", [])}
    pendulum_obj = build_pendulum(ctx, root, _mm(motions["pendulum"]["pivot_mm"]))

    out_parts = {
        "pendulum": pendulum_obj,
        "mini_orrery": mini_orrery,
        "under_bays": klp.group(ctx, "CW_under_bays_marker", static_shell),
        "tank_crown": klp.group(ctx, "CW_tank_crown_marker", static_shell),
        "glove_discs": klp.group(ctx, "CW_glove_discs_marker", static_shell),
    }
    out_parts.update(gauge_ptrs)
    out_parts.update(plotter_arms)
    return out_parts
