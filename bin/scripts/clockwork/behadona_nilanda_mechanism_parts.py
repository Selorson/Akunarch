r"""
Bộ phận riêng của Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda (A3) BẢN CƠ KHÍ —
động cơ chung `assemble_mechanism_glb.py` tự gọi `build(scene, root, mech, raw)`.

Nguồn:
  - `concepts/great_houses_locked_3d/concept_house_a3_behadona_nilanda_clockwork_hero.jpg`
  - `docs/p_all/wave1_design.md` (mục A3.2)

Vỏ công trình dùng lại `monuments/behadona_nilanda_parts.py` (cùng số đo 36×36×30 m) với bộ vật liệu đồng cổ / đồng thau /
thép xanh / ngói đồng patin xanh / lá phong đồng đỏ-vàng, đồng thời mở vách bệ đá và lõi chùa thành khung vòm cơ khí
để lộ con lắc 8°, đoàn bánh răng trục đứng `s_main`, 8 hoa thị cửa sổ tròn, 3 bánh răng vòm cầu, bánh đĩa ngang mặt hồ
và thanh răng đồng kéo thuyền rồng 12 m dọc lòng sông.
"""

from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector

import _aaa_monument_kit as kit
import behadona_nilanda_parts as bp

MM = 0.001

# Các khối đặc của bản thật được tháo bỏ để mở vách lộ bộ máy cơ khí bên trong bệ đá & thân chùa 3 tầng
DROP = [
    "BN_plinth_t1",
    "BN_plinth_t2",
    "BN_ground_core",
    "BN_ground_door_leaf_L",
    "BN_ground_door_leaf_R",
    "BN_floor1_core",
    "BN_floor2_core",
]


def materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    bronze_dark = ph(
        "BN_cw_bronze_dark", "rusty_metal_04", base_override_linear=(0.20, 0.13, 0.06),
        metallic=0.92, rough_scale=0.82, rough_bias=0.05, contrast=1.7, ao_strength=0.8,
    )
    brass_bright = ph(
        "BN_cw_brass_bright", "metal_plate_02", base_override_linear=(0.68, 0.46, 0.16),
        metallic=0.98, rough_scale=0.52, rough_bias=0.04, contrast=1.35, ao_strength=0.75,
    )
    copper_patina = ph(
        "BN_cw_copper_patina", "ceramic_roof_01", base_override_linear=(0.08, 0.34, 0.30),
        metallic=0.78, rough_scale=0.55, rough_bias=0.04, contrast=1.4,
    )
    steel_riveted = ph(
        "BN_cw_steel_riveted", "metal_plate_02", base_override_linear=(0.12, 0.14, 0.17),
        metallic=0.92, rough_scale=0.65, rough_bias=0.05, contrast=1.4,
    )
    copper_bark = ph(
        "BN_cw_copper_bark", "rusty_metal_03", base_override_linear=(0.28, 0.16, 0.08),
        metallic=0.88, rough_scale=0.72, contrast=1.4,
    )
    leaf_copper_red = ph(
        "BN_cw_leaf_copper_red", "rusty_metal_sheet", base_override_linear=(0.54, 0.11, 0.04),
        metallic=0.82, rough_scale=0.58, contrast=1.5,
    )
    leaf_gilt_amber = ph(
        "BN_cw_leaf_gilt_amber", "metal_plate_02", base_override_linear=(0.74, 0.32, 0.06),
        metallic=0.86, rough_scale=0.50, contrast=1.4,
    )
    jade_glass = ph(
        "BN_cw_jade_glass", "metal_plate_02", base_override_linear=(0.07, 0.36, 0.38),
        metallic=0.25, rough_scale=0.22, rough_bias=0.02, contrast=1.2,
    )
    ruby = ph(
        "BN_cw_ruby", "metal_plate_02", base_override_linear=(0.48, 0.02, 0.05),
        metallic=0.20, rough_scale=0.25,
    )
    # Luật L2: Đèn lồng kính bản cơ khí giới hạn emission <= 0.5 (đặt 0.42)
    lantern_cyan = bp._build_textured_emissive_mat(
        "BN_cw_lantern_cyan", "metal_plate_02",
        base_rgb=(0.18, 0.78, 0.74), emit_rgb=(0.20, 0.84, 0.78),
        emit_strength=0.42, rough_scale=0.30, metallic=0.18,
    )
    return {
        "stone_moss": bronze_dark,
        "stone_trim": brass_bright,
        "cliff_rock": bronze_dark,
        "cobble_path": brass_bright,
        "hex_steel": steel_riveted,
        "wood_dark": bronze_dark,
        "wood_carved": brass_bright,
        "tile_jade": copper_patina,
        "brass": brass_bright,
        "bronze": bronze_dark,
        "bark": copper_bark,
        "maple_red": leaf_copper_red,
        "maple_orange": leaf_gilt_amber,
        "water": jade_glass,
        "mist": jade_glass,
        "lantern_warm": lantern_cyan,
        "lantern_cyan": lantern_cyan,
        "jade_glass": jade_glass,
        "ruby": ruby,
    }


def _drop(name: str):
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise KeyError(f"Không tìm thấy '{name}' để tháo bỏ trong bản cơ khí — kiểm tra lại behadona_nilanda_parts.py.")
    for ch in list(ob.children_recursive):
        bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(ob, do_unlink=True)


def _mm(v) -> Vector:
    return Vector(v) * MM


def build_open_clockwork_pagoda_frame(ctx: bp.Ctx, parent: bpy.types.Object):
    """Khung vòm đồng hở ở bệ đá 2 cấp và 3 tầng chùa để lộ bộ máy trục đứng `s_main` và con lắc."""
    g = bp.group(ctx, "CW_pagoda_open_frame", parent)
    px, py = bp.PAGODA_X, bp.PAGODA_Y

    # 4 trụ góc bệ đá cấp 1 & cấp 2 + dầm ngang viền đồng tán đinh (để hở lòng giữa lộ con lắc & bánh thoát)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bp.box(ctx, f"CW_plinth_post_t1_{int(sx)}_{int(sy)}",
                   (px + sx * 5.6, py + sy * 5.6, 1.5), (0.85, 0.85, 2.9), "stone_moss", g, bevel=0.03)
            bp.box(ctx, f"CW_plinth_post_t2_{int(sx)}_{int(sy)}",
                   (px + sx * 4.9, py + sy * 4.9, 4.5), (0.75, 0.75, 2.9), "stone_moss", g, bevel=0.03)

    # Khung đỡ ổ trục con lắc & chân kính hồng ngọc trong lòng bệ chùa
    bp.box(ctx, "CW_heart_beam_top", (px, 4.8, 5.25), (4.6, 0.22, 0.24), "brass", g, bevel=0.02)
    bp.box(ctx, "CW_heart_beam_bot", (px, 4.8, 1.85), (4.6, 0.22, 0.24), "brass", g, bevel=0.02)
    for k, x_off in enumerate((-1.8, 1.8)):
        bp.box(ctx, f"CW_heart_strut_{k}", (px + x_off, 4.8, 3.55), (0.20, 0.20, 3.4), "stone_trim", g, bevel=0.02)
    for sid, z_mm in (("s_esc", 2200), ("s_t1", 3400), ("s_main_h", 4360)):
        bp.lathe(
            ctx, f"CW_jewel_{sid}",
            [(0.0, -0.08), (0.11, -0.06), (0.11, 0.06), (0.0, 0.08)],
            "ruby", g, segments=16, location=(px, 4.55, z_mm * MM), rotation=(math.pi / 2, 0.0, 0.0),
        )
    return g


def build_mechanical_river_and_rack(ctx: bp.Ctx, parent: bpy.types.Object):
    """Lòng sông cơ khí bằng dải kính ngọc lam + rãnh sóng đồng + thanh răng dài 14 m kéo thuyền rồng."""
    g = bp.group(ctx, "CW_river_rack_grp", parent)

    # 6 dải kính ngọc lam xếp tầng theo lòng sông
    for i in range(6):
        wy = -7.2 + i * 1.15
        bp.box(ctx, f"CW_river_glass_{i}", (0.0, wy, bp.Z_WATER - 0.18), (34.4, 0.92, 0.18), "jade_glass", g, bevel=0.01)
        bp.box(ctx, f"CW_river_wave_{i}", (0.0, wy + 0.52, bp.Z_WATER - 0.08), (34.4, 0.16, 0.22), "brass", g, bevel=0.01)

    # Dầm thanh răng đồng chạy dọc lòng sông từ x = -7.2 m tới x = +7.4 m tại y = -4.2 m
    rack_y = -4.2
    rack_z = bp.Z_WATER - 0.02
    bp.box(ctx, "CW_boat_rack_beam", (0.1, rack_y, rack_z - 0.12), (15.2, 0.42, 0.22), "brass", g, bevel=0.015)
    bp.box(ctx, "CW_boat_rack_guide_L", (0.1, rack_y - 0.28, rack_z - 0.04), (15.2, 0.10, 0.28), "hex_steel", g, bevel=0.01)
    bp.box(ctx, "CW_boat_rack_guide_R", (0.1, rack_y + 0.28, rack_z - 0.04), (15.2, 0.10, 0.28), "hex_steel", g, bevel=0.01)

    # Gộp các răng của thanh răng đồng vào 1 mesh duy nhất để tiết kiệm draw call
    bm = bmesh.new()
    n_teeth = 96
    x0, x1 = -7.1, 7.3
    step = (x1 - x0) / n_teeth
    for i in range(n_teeth):
        tx = x0 + (i + 0.5) * step
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res["verts"]:
            v.co.x = tx + v.co.x * (step * 0.52)
            v.co.y = rack_y + v.co.y * 0.32
            v.co.z = rack_z + 0.05 + v.co.z * 0.12
    bp._finish(ctx, bm, "CW_boat_rack_teeth", "brass", g, uv_scale=1.5)
    return g


def build_pendulum(ctx: bp.Ctx, parent: bpy.types.Object, pivot: Vector) -> bpy.types.Object:
    """Con lắc đồng 3,2 m + neo thoát 2 móc hồng ngọc trong lòng bệ đá chùa gỗ."""
    g = bp.group(ctx, "CW_pendulum", parent)
    length = 3.2
    bp.box(ctx, "CW_pendulum_rod", (pivot.x, pivot.y, pivot.z - length * 0.5), (0.07, 0.07, length), "hex_steel", g, bevel=0.01)
    bp.lathe(
        ctx, "CW_pendulum_bob",
        [(0.0, -0.14), (0.34, -0.11), (0.50, 0.0), (0.34, 0.11), (0.0, 0.14)],
        "brass", g, segments=28, location=(pivot.x, pivot.y, pivot.z - length), rotation=(math.pi / 2, 0.0, 0.0),
    )
    bp.lathe(
        ctx, "CW_pendulum_hub",
        [(0.0, -0.10), (0.14, -0.10), (0.14, 0.10), (0.0, 0.10)],
        "brass", g, segments=20, location=tuple(pivot), rotation=(math.pi / 2, 0.0, 0.0),
    )
    for sgn in (-1, 1):
        arm = bp.box(ctx, f"CW_anchor_arm_{'LR'[sgn > 0]}", (0.0, 0.0, 0.0), (0.52, 0.06, 0.08), "hex_steel", g)
        arm.location = (pivot.x + sgn * 0.22, pivot.y + 0.18, pivot.z - 0.18)
        arm.rotation_euler = (0.0, sgn * math.radians(30.0), 0.0)
        pal = bp.box(ctx, f"CW_anchor_pallet_{'LR'[sgn > 0]}", (0.0, 0.0, 0.0), (0.07, 0.07, 0.18), "ruby", g, bevel=0.01)
        pal.location = (pivot.x + sgn * 0.42, pivot.y + 0.18, pivot.z - 0.36)
    return g


def build(scene, root, mech, raw) -> dict:
    ctx = bp.Ctx(scene, materials(), is_clockwork=True)
    monument = bp.group(ctx, "CW_monument", root)

    bp.build_diorama_base_and_hex_pillars(ctx, monument)
    bp.build_bridge_paths_and_docks(ctx, monument)
    bp.build_river_boat_and_maples(ctx, monument)
    bp.build_plinth_and_stairs(ctx, monument)
    bp.build_pagoda_lower_body(ctx, monument)
    bp.build_pagoda_upper_and_roofs(ctx, monument, monument)

    for name in DROP:
        _drop(name)

    build_open_clockwork_pagoda_frame(ctx, monument)
    build_mechanical_river_and_rack(ctx, monument)

    motion = {m["part"]: m for m in raw.get("motions", [])}
    parts: dict[str, bpy.types.Object] = {}

    if "pendulum" in motion:
        parts["pendulum"] = build_pendulum(ctx, root, _mm(motion["pendulum"]["pivot_mm"]))

    # Đặt thuyền rồng ở đầu trái hành trình 12 m (x = -6.6 m) để khi chạy +12 m (nhịp 8..40) sẽ cập đúng bến phải (x = +5.4 m)
    boat = bpy.data.objects.get("BN_dragon_boat")
    if boat is not None:
        boat.parent = root
        boat.rotation_mode = "XYZ"
        boat.location = (-6.6, -4.2, bp.Z_WATER + 0.06)
        boat.rotation_euler = (0.0, 0.0, 0.0)
        parts["dragon_boat"] = boat

    return parts
