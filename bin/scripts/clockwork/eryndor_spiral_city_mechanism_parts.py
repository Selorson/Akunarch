r"""
Bộ phận riêng của Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (E1-B) BẢN CƠ KHÍ —
động cơ chung `assemble_mechanism_glb.py` tự gọi `build(scene, root, mech, raw)`.

Nguồn:
  - `concepts/great_houses_locked_3d/concept_house_e1_eryndor_spiral_city_clockwork_hero.jpg`
  - `docs/p_all/wave2_design.md` (mục E1-B.4 – E1-B.7)

Chuyển đổi so với Bản thật (bản `v2` theo CMP #45):
  - Bệ 64×64 m (`z: 0..5 m`): khung giàn thép xám HỞ TOANG CẢ 4 MẶT SƯỜN (4 trụ góc + 8 cột thép mảnh + dầm viền trên/dưới,
    KHÔNG có tấm đặc chắn giữa), phơi lộ 100% 8 đại bánh răng vàng đồng nằm ngang (`g_c1_56..g_c8_56`, Ø 5,88 m) +
    8 đại bánh răng đứng hướng thẳng mặt tiền (`g_c1_32..g_c8_32`, Ø 3,36 m) + 2 tầng đường ống đồng đỏ mặt bích.
  - 26 ngôi nhà & 45 cây thông TRELLIS: phóng tỷ lệ `×1,8` (nhà 8,6–10,8 m, thông 8,0–10,8 m) và chuyển toàn bộ
    vật liệu mái tuyết / tán thông sang đồng đỏ ấm & đồng thau cổ (0 tuyết trắng).
  - 3 vành phố quay chậm ngược chiều nhau (`+ / - / +`) trên 3 ống lồng đồng trục `s_v1..s_v3`; kênh băng đổi sang máng kim loại 36 gờ đồng.
  - Đồi đỉnh: mở khoảng thoáng `2,8 m` (`z = 19,6 -> 22,4 m`) lộ rõ chồng 3 đại bánh răng ngang vàng đồng sáng
    (`g_hill1` 96T Ø 9,12 m, `g_hill2` 80T Ø 7,60 m, `g_hill3` 64T Ø 6,08 m) dưới chân Tháp P0.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

import _aaa_monument_kit as kit
import eryndor_parts as ep
import eryndor_spiral_city_parts as esp

MM = 0.001

DROP = [
    "ES_base_core",
    "ES_tier3_terrace",
]


def materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    steel_frame = ph(
        "ES_cw_steel_frame", "metal_plate_02", base_override_linear=(0.20, 0.23, 0.28),
        metallic=0.80, rough_scale=0.38, rough_bias=0.04, contrast=1.28,
    )
    blued_steel = ph(
        "ES_cw_blued_steel", "metal_plate_02", base_override_linear=(0.13, 0.16, 0.22),
        metallic=0.84, rough_scale=0.44, rough_bias=0.04, contrast=1.32,
    )
    bronze_warm = ph(
        "ES_cw_bronze_warm", "rusty_metal_04", base_override_linear=(0.34, 0.22, 0.10),
        metallic=0.82, rough_scale=0.46, rough_bias=0.04, contrast=1.35, ao_strength=0.65,
    )
    brass_bright = ph(
        "ES_cw_brass_bright", "metal_plate_02", base_override_linear=(0.82, 0.59, 0.22),
        metallic=0.78, rough_scale=0.30, rough_bias=0.03, contrast=1.22, ao_strength=0.55,
    )
    copper_red = ph(
        "ES_cw_copper_red", "rusty_metal_sheet", base_override_linear=(0.64, 0.24, 0.095),
        metallic=0.80, rough_scale=0.36, rough_bias=0.03, contrast=1.30,
    )
    copper_pipe = ph(
        "ES_cw_copper_pipe", "metal_plate_02", base_override_linear=(0.74, 0.30, 0.12),
        metallic=0.84, rough_scale=0.28, rough_bias=0.02, contrast=1.20,
    )
    ruby = ph(
        "ES_cw_ruby", "metal_plate_02", base_override_linear=(0.56, 0.03, 0.07),
        metallic=0.20, rough_scale=0.24,
    )
    window_warm = esp._build_textured_emissive_mat(
        "ES_cw_window_warm", "metal_plate_02",
        base_rgb=(0.94, 0.66, 0.26), emit_rgb=(0.96, 0.66, 0.22),
        emit_strength=0.42, rough_scale=0.34, metallic=0.14,
    )
    return {
        "stone_wall": blued_steel,
        "stone_trim": brass_bright,
        "cobble": bronze_warm,
        "limestone": bronze_warm,
        "snow": copper_red,
        "ice": blued_steel,
        "plaster_warm": bronze_warm,
        "timber_dark": brass_bright,
        "slate_roof": copper_red,
        "pine_bark": bronze_warm,
        "pine_needle": copper_red,
        "iron": blued_steel,
        "steel_frame": steel_frame,
        "brass": brass_bright,
        "window_warm": window_warm,
        "copper_pipe": copper_pipe,
        "ruby": ruby,
    }


def _brighten_shared_gear_brass_in_memory(city_mats: dict):
    """Nâng độ sáng vàng đồng ấm (`metallic ~ 0.78`, `roughness ~ 0.30`) cho toàn bộ bánh răng `CW_g_*` trong bộ nhớ cảnh E1-B."""
    bright_brass = city_mats["brass"]
    bright_steel = city_mats["steel_frame"]
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name.startswith("CW_g_"):
            for idx, m in enumerate(list(ob.data.materials)):
                if m is not None and "brass" in m.name.lower():
                    ob.data.materials[idx] = bright_brass
                elif m is not None and "steel" in m.name.lower():
                    ob.data.materials[idx] = bright_steel


def tower_clockwork_materials(city_mats: dict) -> dict:
    """Bộ vật liệu cơ khí cho Tháp P0 (xanh thép + đồng thau sáng + mái đồng đỏ + mặt số tối chữ mạ vàng)."""
    ph = kit.build_polyhaven_gltf_material
    gilt = ph(
        "ES_cw_gilt", "metal_plate_02", base_override_linear=(1.0, 0.80, 0.38),
        metallic=0.42, rough_scale=0.30, rough_bias=0.04, contrast=0.65,
    )
    dial_dark = ph(
        "ES_cw_dial_dark", "rusty_metal_04", base_override_linear=(0.08, 0.07, 0.05),
        metallic=0.82, rough_scale=0.44,
    )
    return {
        "basalt": city_mats["iron"],
        "basalt_trim": city_mats["brass"],
        "slate": city_mats["slate_roof"],
        "brass": city_mats["brass"],
        "bronze": city_mats["cobble"],
        "iron": city_mats["iron"],
        "enamel": dial_dark,
        "glass": dial_dark,
        "oak": city_mats["cobble"],
        "cedar": city_mats["slate_roof"],
        "limestone": city_mats["cobble"],
        "frost": city_mats["brass"],
        "limestone_step": city_mats["brass"],
        "granite": city_mats["iron"],
        "wool_red": city_mats["ruby"],
        "wool_white": city_mats["brass"],
        "wax": city_mats["brass"],
        "gilt": gilt,
    }


def _drop(name: str):
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise KeyError(f"Không tìm thấy '{name}' để tháo bỏ trong bản cơ khí E1-B.")
    for ch in list(ob.children_recursive):
        bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(ob, do_unlink=True)


def _mm(v) -> Vector:
    return Vector(v) * MM


def _regroup_at_pivot(scene: bpy.types.Scene, name: str, members: list[str], pivot: Vector, parent: bpy.types.Object) -> bpy.types.Object:
    bpy.context.view_layer.update()
    g = kit.create_part_empty(scene, name)
    g.rotation_mode = "XYZ"
    g.location = tuple(pivot)
    g.parent = parent
    bpy.context.view_layer.update()
    for n in members:
        ob = bpy.data.objects[n]
        mw = ob.matrix_world.copy()
        ob.parent = g
        ob.matrix_world = mw
    return g


def build_open_steel_base_frame_and_pipes(ctx: esp.Ctx, parent: bpy.types.Object):
    """
    Khung giàn thép xám 64×64 m cao 5 m HỞ TOANG 4 MẶT SƯỜN (`z = 0,45 -> 4,72 m` hoàn toàn thông thoáng):
      - Dầm chân viền rỗng 4 cạnh (`z = 0,0 -> 0,45 m`) + dầm đỉnh viền rỗng 4 cạnh (`z = 4,72 -> 5,02 m`).
      - Sàn vành khăn mỏng ở `z = 4,76 -> 5,00 m` (`R_in = 24,5 m`) đỡ 4 cụm rừng thông đồng đỏ & 8 căn nhà ngoài.
      - 4 trụ thép góc `(±31,4, ±31,4)` + 8 cột thép mảnh chia mỗi mặt sườn thành 3 ô thoáng rộng ~20 m,
        lộ rõ 8 đại bánh răng nằm (`Ø 5,88 m`) + 8 bánh đứng mặt tiền (`Ø 3,36 m`) + hệ ống đồng đỏ `Ø 0,66 m` có mặt bích đồng!
    """
    g = esp.group(ctx, "CW_open_base_frame", parent)

    edge_r = 31.4
    beam_len = 64.0
    # 1. Khung dầm viền rỗng dưới đáy & trên đỉnh dọc 4 cạnh (TUYỆT ĐỐI KHÔNG làm tấm đặc 64x64 che khuất lòng bệ!)
    for z_c, h_b, tag in ((0.22, 0.44, "bot"), (4.87, 0.30, "top")):
        esp.box(ctx, f"CW_perim_beam_E_{tag}", (edge_r, 0.0, z_c), (1.25, beam_len, h_b), "steel_frame", g, bevel=0.03)
        esp.box(ctx, f"CW_perim_beam_W_{tag}", (-edge_r, 0.0, z_c), (1.25, beam_len, h_b), "steel_frame", g, bevel=0.03)
        esp.box(ctx, f"CW_perim_beam_N_{tag}", (0.0, edge_r, z_c), (beam_len, 1.25, h_b), "steel_frame", g, bevel=0.03)
        esp.box(ctx, f"CW_perim_beam_S_{tag}", (0.0, -edge_r, z_c), (beam_len, 1.25, h_b), "steel_frame", g, bevel=0.03)

    # Sàn thép mỏng ở sát mép trên `z = 4,78..5,00 m` đỡ thông đồng & nhà ngoài (rỗng ở tâm, 100% hở dọc 4 mặt sườn!)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            esp.box(
                ctx, f"CW_corner_deck_{int(sx)}_{int(sy)}",
                (sx * 24.8, sy * 24.8, esp.Z_BASE_TOP - 0.11),
                (14.4, 14.4, 0.22), "steel_frame", g, bevel=0.02,
            )
    esp.prism(ctx, "CW_outer_ring_deck", 64, 31.2, esp.Z_BASE_TOP - 0.12, esp.Z_BASE_TOP,
              "steel_frame", g, r_in=24.4, bevel=0.02, uv=0.22)

    # 2. 4 trụ góc thép xám + 8 cột thép trung gian mảnh (mỗi cạnh mở 3 khoang rộng ~20 m không vật cản)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            esp.box(ctx, f"CW_corner_steel_pier_{int(sx)}_{int(sy)}",
                    (sx * edge_r, sy * edge_r, 2.52), (1.35, 1.35, 4.96), "steel_frame", g, bevel=0.03)
    for side_tag, px, py in (
        ("E0", edge_r, -10.6), ("E1", edge_r, 10.6),
        ("W0", -edge_r, -10.6), ("W1", -edge_r, 10.6),
        ("S0", -10.6, -edge_r), ("S1", 10.6, -edge_r),
        ("N0", -10.6, edge_r), ("N1", 10.6, edge_r),
    ):
        esp.box(ctx, f"CW_side_stanchion_{side_tag}", (px, py, 2.52), (0.68, 0.68, 4.42), "steel_frame", g, bevel=0.02)

    # Dầm chữ thập dưới đáy lòng bệ đỡ trục trung tâm
    esp.box(ctx, "CW_center_cross_X", (0.0, 0.0, 0.32), (61.6, 1.2, 0.52), "steel_frame", g, bevel=0.03)
    esp.box(ctx, "CW_center_cross_Y", (0.0, 0.0, 0.32), (1.2, 61.6, 0.52), "steel_frame", g, bevel=0.03)

    # Giá đỡ ổ trục đồng sáng cho 8 bánh răng mặt tiền `g_c1_32..g_c8_32`
    face_brackets = (
        (30.95, -6.8, 0.0), (30.95, 6.8, 0.0),
        (-6.8, -30.95, math.pi * 0.5), (6.8, -30.95, math.pi * 0.5),
        (-30.95, -6.8, 0.0), (-30.95, 6.8, 0.0),
        (-6.8, 30.95, math.pi * 0.5), (6.8, 30.95, math.pi * 0.5),
    )
    for idx, (bx, by, rz) in enumerate(face_brackets):
        br = esp.box(
            ctx, f"CW_face_gear_bridge_{idx}",
            (bx, by, 2.55), (0.36, 0.72, 4.20), "brass", g, rot=(0.0, 0.0, rz), bevel=0.02,
        )
        br.rotation_mode = "XYZ"

    # 3. Hệ đường ống đồng đỏ đường kính lớn (Ø 0,66 m) + mặt bích đồng thau nổi bật dọc cả 4 mặt bệ hở
    pipe_r = 31.15
    for p_idx, pz in enumerate((0.86, 4.26)):
        for side_tag, center, length, rot_eul in (
            ("E", (pipe_r, 0.0, pz), 61.4, (math.pi * 0.5, 0.0, 0.0)),
            ("W", (-pipe_r, 0.0, pz), 61.4, (math.pi * 0.5, 0.0, 0.0)),
            ("N", (0.0, pipe_r, pz), 61.4, (0.0, math.pi * 0.5, 0.0)),
            ("S", (0.0, -pipe_r, pz), 61.4, (0.0, math.pi * 0.5, 0.0)),
        ):
            esp.lathe(
                ctx, f"CW_copper_pipe_{side_tag}_{p_idx}",
                [(0.0, -0.5 * length), (0.33, -0.5 * length), (0.33, 0.5 * length), (0.0, 0.5 * length)],
                "copper_pipe", g, segments=16, location=center, rotation=rot_eul,
            )
            for f_off in (-22.0, -7.5, 7.5, 22.0):
                fl_loc = (
                    (center[0], f_off, pz) if side_tag in ("E", "W") else (f_off, center[1], pz)
                )
                esp.lathe(
                    ctx, f"CW_pipe_flange_{side_tag}_{p_idx}_{int(f_off)}",
                    [(0.0, -0.10), (0.46, -0.10), (0.46, 0.10), (0.0, 0.10)],
                    "brass", g, segments=16, location=fl_loc, rotation=rot_eul,
                )
    return g


def build_hill_and_tier3_clockwork_supports(ctx: esp.Ctx, parent_t3: bpy.types.Object, parent_hill: bpy.types.Object):
    """
    Nan hoa đồng mở cho sàn Vành 3 và 6 cột đồng mảnh đỡ bệ tháp tròn (`z = 19,5 -> 22,2 m`),
    phơi lộ trọn vẹn chồng 3 đại bánh răng đồi (`g_hill1` Ø 9,12 m, `g_hill2` Ø 7,60 m, `g_hill3` Ø 6,08 m).
    """
    sp = esp.group(ctx, "CW_tier3_spider", parent_t3)
    esp.prism(ctx, "CW_tier3_outer_walkway", 48, esp.R_TIER3 - 0.22, esp.Z_TIER3_TOP - 0.22, esp.Z_TIER3_TOP,
              "cobble", sp, r_in=esp.R_TIER3 - 2.25, bevel=0.02)
    for k in range(6):
        th = k * math.pi / 3.0
        arm = esp.box(
            ctx, f"CW_tier3_spoke_{k}",
            (4.8 * math.cos(th), 4.8 * math.sin(th), esp.Z_TIER3_TOP - 0.14),
            (5.4, 0.52, 0.24), "brass", sp, rot=(0.0, 0.0, th), bevel=0.02,
        )
        arm.rotation_mode = "XYZ"

    hg = esp.group(ctx, "CW_hill_supports", parent_hill)
    col_h = esp.Z_TOWER_BASE - esp.Z_TIER3_TOP
    for k in range(6):
        th = math.radians(30.0) + k * math.pi / 3.0
        rr = 4.35
        esp.lathe(
            ctx, f"CW_tower_support_col_{k}",
            [(0.0, 0.0), (0.30, 0.0), (0.22, 0.2), (0.22, col_h - 0.25), (0.32, col_h), (0.0, col_h)],
            "brass", hg, segments=16, location=(rr * math.cos(th), rr * math.sin(th), esp.Z_TIER3_TOP - 0.10),
        )
    esp.box(ctx, "CW_heart_bridge_top", (0.0, -1.8, 19.72), (3.6, 0.24, 0.26), "brass", hg, bevel=0.02)
    esp.box(ctx, "CW_heart_bridge_bot", (0.0, -1.8, 15.85), (3.6, 0.24, 0.26), "brass", hg, bevel=0.02)
    for idx, x_off in enumerate((-1.65, 1.65)):
        esp.box(ctx, f"CW_heart_post_{idx}", (x_off, -1.8, 17.78), (0.22, 0.22, 3.90), "iron", hg, bevel=0.02)
    for sid, z_mm in (("s_esc", 16200), ("s_t1", 17700), ("s_hm", 19100)):
        esp.lathe(
            ctx, f"CW_jewel_{sid}",
            [(0.0, -0.08), (0.11, -0.06), (0.11, 0.06), (0.0, 0.08)],
            "ruby", hg, segments=14, location=(0.0, -2.22, z_mm * MM), rotation=(math.pi * 0.5, 0.0, 0.0),
        )


def finish_tower_clockwork_dial(tower_mats: dict):
    dz = ep.CLOCK_R * 0.13
    for n in ["ER_clock_face_zodiac_ring"] + [f"ER_zodiac_{k}" for k in range(12)]:
        ob = bpy.data.objects.get(n)
        if ob is not None:
            ob.location.z -= dz
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name.startswith(("ER_numeral_", "ER_clock_face_tick")):
            ob.data.materials.clear()
            ob.data.materials.append(tower_mats["gilt"])


def build_pendulum(ctx: esp.Ctx, parent: bpy.types.Object, pivot: Vector) -> bpy.types.Object:
    g = esp.group(ctx, "CW_pendulum", parent)
    g.location = tuple(pivot)
    length = 3.4
    esp.box(ctx, "CW_pendulum_rod", (0.0, 0.0, -0.5 * length), (0.08, 0.08, length), "iron", g, bevel=0.01)
    esp.lathe(
        ctx, "CW_pendulum_bob",
        [(0.0, -0.15), (0.38, -0.12), (0.56, 0.0), (0.38, 0.12), (0.0, 0.15)],
        "brass", g, segments=28, location=(0.0, 0.0, -length), rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    esp.lathe(
        ctx, "CW_pendulum_hub",
        [(0.0, -0.11), (0.15, -0.11), (0.15, 0.11), (0.0, 0.11)],
        "brass", g, segments=20, location=(0.0, 0.0, 0.0), rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    for sgn in (-1, 1):
        arm = esp.box(ctx, f"CW_anchor_arm_{'LR'[sgn > 0]}", (0.0, 0.0, 0.0), (0.58, 0.06, 0.08), "iron", g)
        arm.location = (sgn * 0.24, 0.18, -0.20)
        arm.rotation_euler = (0.0, sgn * math.radians(30.0), 0.0)
        pal = esp.box(ctx, f"CW_anchor_pallet_{'LR'[sgn > 0]}", (0.0, 0.0, 0.0), (0.08, 0.08, 0.18), "ruby", g, bevel=0.01)
        pal.location = (sgn * 0.46, 0.18, -0.38)
    return g


def build(scene: bpy.types.Scene, root: bpy.types.Object, mech, raw: dict) -> dict[str, bpy.types.Object]:
    mats = materials()
    tw_mats = tower_clockwork_materials(mats)
    ctx = esp.Ctx(scene, mats, is_clockwork=True)

    static_shell = esp.group(ctx, "CW_city_static", root)
    tier1_city = esp.group(ctx, "CW_tier1_city", root)
    tier2_city = esp.group(ctx, "CW_tier2_city", root)
    tier3_city = esp.group(ctx, "CW_tier3_city", root)

    lamp_tpl = esp._build_street_lamp_template(ctx)
    esp.build_square_plinth(ctx, static_shell)
    esp.build_tier1_and_canal(ctx, tier1_city, lamp_tpl)
    esp.build_tier2(ctx, tier2_city, lamp_tpl)
    esp.build_tier3(ctx, tier3_city, lamp_tpl)
    esp.build_houses_and_pines(ctx, static_shell, tier1_city, tier2_city, tier3_city)
    esp.build_summit_hill_and_tower(ctx, static_shell, static_shell, tower_mats=tw_mats, lod_ratio=0.24)

    for name in DROP:
        _drop(name)

    finish_tower_clockwork_dial(tw_mats)
    build_open_steel_base_frame_and_pipes(ctx, static_shell)
    build_hill_and_tier3_clockwork_supports(ctx, tier3_city, static_shell)
    _brighten_shared_gear_brass_in_memory(mats)

    motions = {m["part"]: m for m in raw.get("motions", [])}
    pendulum_obj = build_pendulum(ctx, root, _mm(motions["pendulum"]["pivot_mm"]))
    dial_hands_obj = _regroup_at_pivot(
        scene,
        "CW_dial_hands",
        ["ER_clock_face_hand_sun", "ER_clock_face_sun"],
        _mm(motions["dial_hands"]["pivot_mm"]),
        root,
    )

    hill_marker = esp.group(ctx, "CW_hill_gears_marker", static_shell)
    base_marker = esp.group(ctx, "CW_base_clusters_marker", static_shell)

    return {
        "pendulum": pendulum_obj,
        "dial_hands": dial_hands_obj,
        "tier1_city": tier1_city,
        "tier2_city": tier2_city,
        "tier3_city": tier3_city,
        "hill_gears": hill_marker,
        "base_clusters": base_marker,
    }
