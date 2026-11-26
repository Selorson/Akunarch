r"""
Bộ phận riêng của BẢN CƠ KHÍ Tổ Hợp Phòng Thí Nghiệm Ngầm Khu 9
(Wave 4 E8-B `khu9-underground-lab`, project_id: 1933) — được nạp tự động bởi `assemble_mechanism_glb.py`.

Thực thi đúng 4 bước chuẩn `docs/ops/QUY_TRINH_BAN_CO_KHI.md` & mục E8-B `wave4_design.md`:
  1. Gọi lại 100% các hàm `build_*` của `khu9_underground_lab_parts.py` với `variant='mech'` (`is_clockwork=True`),
     trong đó import CHỈ-ĐỌC `build_laser_console(..., scale=1.0, variant='mech')` từ E8-C.
  2. Tháo 4 tấm sàn lưới thép (`DROP = UL_floor_grate_bay_0..3`) để phơi lộ 100% 20 bánh răng đồng dưới 4 ô sàn.
  3. Bổ sung khung lưới đồng mảnh viền 4 ô sàn, cụm con lắc đơn duy nhất `CW_pendulum` ở khoang trước-trái,
     khung cầu đỡ & chân kính hồng ngọc dọc trục truyền `s_main` / `s_console` / `s_corner` / `s_beam`,
     đai ốc đồng nối vít me `ls_emitter` vào đầu phát trần, và nâng sáng vàng đồng cho toàn bộ `CW_g_*`.
  4. Đưa toàn bộ object chuyển động (`pendulum`, `gauntlet_cradle`, `overhead_emitter`, cùng 8 tay quay/kim/orrery
     của bàn E8-C) về làm con trực tiếp của `CW_root` (giữ nguyên `matrix_world`, đặt `QUATERNION`) để khớp động học `<= 0,05°`.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import khu9_underground_lab_parts as ulp  # noqa: E402

MM = 0.001

DROP = (
    "UL_floor_grate_bay_0",
    "UL_floor_grate_bay_1",
    "UL_floor_grate_bay_2",
    "UL_floor_grate_bay_3",
)


def _drop(name: str):
    ob = bpy.data.objects.get(name)
    if ob is None:
        raise RuntimeError(f"Danh sách DROP lệch tên: không tìm thấy '{name}' trong cảnh E8-B.")
    for ch in list(ob.children_recursive):
        if ch.name in bpy.data.objects:
            bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(ob, do_unlink=True)


def _reparent_to_root(ob: bpy.types.Object, root: bpy.types.Object) -> bpy.types.Object:
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy()
    ob.parent = root
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.rotation_mode = "QUATERNION"
    ob.matrix_basis = mw
    return ob


def _build_pendulum(ctx: ulp.Ctx, root: bpy.types.Object, pivot_mm: list[float]) -> bpy.types.Object:
    piv = Vector(pivot_mm) * MM
    g = ulp.group(ctx, "CW_pendulum", root)
    g.rotation_mode = "QUATERNION"
    g.location = tuple(piv)

    rod_len = 0.44
    ulp.box(ctx, "CW_pendulum_rod", (0.0, 0.0, -0.5 * rod_len), (0.022, 0.016, rod_len), "ul_chrome", g, bevel=0.003)
    ulp.lathe(
        ctx, "CW_pendulum_bob",
        [(0.0, -0.028), (0.085, -0.022), (0.115, 0.0), (0.085, 0.022), (0.0, 0.028)],
        "ul_brass", g, segments=28, location=(0.0, 0.0, -rod_len), rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    ulp.lathe(
        ctx, "CW_pendulum_hub",
        [(0.0, -0.022), (0.038, -0.022), (0.038, 0.022), (0.0, 0.022)],
        "ul_brass", g, segments=20, rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        ulp.box(
            ctx, f"CW_anchor_arm_{tag}",
            (sgn * 0.065, 0.06, -0.055), (0.14, 0.018, 0.022),
            "ul_steel_dark", g, rot=(0.0, sgn * 0.45, 0.0), bevel=0.003,
        )
    return g


def _build_brass_floor_frames_and_bridges(ctx: ulp.Ctx, parent: bpy.types.Object):
    """
    Khung viền đồng sáng & thanh giằng mảnh trên 4 ô sàn hở đã xoay +90° CCW (không che khuất 20 đại bánh nan hoa bên dưới),
    cầu đỡ ổ trục cho khối tim H tiền-trái, trục `s_console`, trục đứng tường hậu `s_corner` và bánh lái phụ cửa hầm.
    """
    fg = ulp.group(ctx, "CW_brass_floor_grid", parent)

    bay_frames = [
        ("bay0", -1.50, -2.48, 1.96, 2.68),
        ("bay1", -1.50, 0.33, 1.96, 2.68),
        ("bay2_front", 0.80, -2.65, 2.38, 3.12),
        ("bay2_mid", 0.80, 0.33, 2.38, 2.68),
        ("bay3_front", 3.40, -2.65, 2.54, 3.12),
        ("bay3_mid", 3.40, 0.33, 2.54, 2.68),
    ]
    for tag, cx, cy, wx, wy in bay_frames:
        # Viền gờ đồng sáng quanh mép ô sàn hở + thanh giằng mảnh đỡ sườn (hở >92% diện tích cho bánh răng đồng bên dưới)
        ulp.box(ctx, f"CW_bay_bezel_N_{tag}", (cx, cy + 0.5 * wy - 0.025, 0.995), (wx, 0.05, 0.032), "ul_brass", fg, bevel=0.004)
        ulp.box(ctx, f"CW_bay_bezel_S_{tag}", (cx, cy - 0.5 * wy + 0.025, 0.995), (wx, 0.05, 0.032), "ul_brass", fg, bevel=0.004)
        ulp.box(ctx, f"CW_bay_bezel_E_{tag}", (cx + 0.5 * wx - 0.025, cy, 0.995), (0.05, wy, 0.032), "ul_brass", fg, bevel=0.004)
        ulp.box(ctx, f"CW_bay_bezel_W_{tag}", (cx - 0.5 * wx + 0.025, cy, 0.995), (0.05, wy, 0.032), "ul_brass", fg, bevel=0.004)
        ulp.box(ctx, f"CW_bay_cross_X_{tag}", (cx, cy, 0.985), (wx - 0.10, 0.034, 0.022), "ul_bronze", fg, bevel=0.003)

    # Khung cầu đỡ khối tim H ở hốc cắt sàn tiền-trái (s_esc=-2.38, s_t1=-2.08, s_hm=-1.84, y=-3.46, z=0.66)
    ulp.box(ctx, "CW_heart_bridge_front", (-2.10, -3.62, 0.66), (0.88, 0.04, 0.50), "ul_brass", fg, bevel=0.006)
    ulp.box(ctx, "CW_heart_bridge_back", (-2.10, -3.30, 0.66), (0.88, 0.04, 0.50), "ul_brass", fg, bevel=0.006)

    # Gối đỡ đồng dọc trục chính `s_main` (y = -2.45) & trục nối `s_console` (x = -3.43, y = -2.45..-1.65)
    for pi, px in enumerate((-3.10, -0.46, 2.06)):
        ulp.box(ctx, f"CW_s_main_pillow_{pi}", (px, -2.45, 0.52), (0.10, 0.16, 0.28), "ul_brass", fg, bevel=0.005)
    for bi, by in enumerate((-2.32, -1.86)):
        ulp.box(ctx, f"CW_s_console_pillow_{bi}", (-3.43, by, 0.52), (0.16, 0.09, 0.28), "ul_brass", fg, bevel=0.005)

    # Đai kẹp đồng giữ trục đứng tường hậu `s_corner` (x = +1.68, y = +3.98) và trục trần `s_beam` (y = +1.05, z = +4.08)
    for ci, cz in enumerate((1.18, 2.22, 3.36)):
        ulp.box(ctx, f"CW_corner_shaft_bracket_{ci}", (1.68, 4.08, cz), (0.16, 0.28, 0.08), "ul_brass", fg, bevel=0.005)
    for hi, hx in enumerate((-1.45, -0.45, 0.58, 1.60)):
        ulp.box(ctx, f"CW_beam_hanger_{hi}", (hx, 1.05, 4.18), (0.10, 0.14, 0.22), "ul_brass", fg, bevel=0.005)

    # Bánh tay quay đồng phụ có nan hoa phía trên `CW_g_vault` trên cánh cửa hầm tròn tường hậu +Y (đúng Concept!)
    vx, vy, vz = ulp.VAULT_DOOR_POS
    ulp.lathe(
        ctx, "CW_vault_aux_ring_0",
        [(0.22, 0.02), (0.28, 0.02), (0.28, 0.06), (0.22, 0.06)],
        "ul_brass", fg, segments=28, location=(vx, vy - 0.14, vz + 0.72), rotation=(math.pi * 0.5, 0.0, 0.0),
    )
    for si in range(6):
        ang = si * math.pi / 3.0
        ulp.rod_between(
            ctx, f"CW_vault_aux_spoke_{si}",
            Vector((vx, vy - 0.16, vz + 0.72)),
            Vector((vx + 0.24 * math.cos(ang), vy - 0.16, vz + 0.72 + 0.24 * math.sin(ang))),
            0.016, "ul_brass", fg, segments=10,
        )


def _brighten_shared_gears_in_memory():
    """Tạo vật liệu vàng đồng & thép bạc satin sáng rõ trong bộ nhớ cho toàn bộ `CW_g_*` (0 chạm file dùng chung)."""
    bright_brass = kit.build_polyhaven_gltf_material(
        "UL_cw_gear_brass_bright", "metal_plate_02",
        base_override_linear=(0.88, 0.64, 0.23),
        metallic=0.72, rough_scale=0.28, contrast=1.22,
    )
    bright_steel = kit.build_polyhaven_gltf_material(
        "UL_cw_gear_steel_bright", "metal_plate_02",
        base_override_linear=(0.56, 0.60, 0.66),
        metallic=0.74, rough_scale=0.30, contrast=1.18,
    )
    for ob in bpy.data.objects:
        if ob.type == "MESH" and (ob.name.startswith("CW_g_") or ob.name.startswith("CW_s_") or ob.name.startswith("CW_ls_")):
            for i, m in enumerate(ob.data.materials):
                if m is not None:
                    ml = m.name.lower()
                    if "brass" in ml or "bronze" in ml:
                        ob.data.materials[i] = bright_brass
                    elif "steel" in ml or "iron" in ml:
                        ob.data.materials[i] = bright_steel


def build(scene: bpy.types.Scene, root: bpy.types.Object, mech, raw: dict) -> dict[str, bpy.types.Object]:
    mats = ulp.build_materials(variant="mech")
    ctx = ulp.Ctx(scene=scene, mats=mats, is_clockwork=True)

    static_shell = ulp.group(ctx, "CW_lab_static", root)

    ulp.build_cutaway_shell_and_floor(ctx, static_shell)
    ulp.build_overhead_beams_ducts_and_vault(ctx, static_shell)
    ulp.build_mezzanine_and_stairs(ctx, static_shell)
    cradle_grp, emitter_grp = ulp.build_gauntlet_cradle_and_emitter(ctx, static_shell)
    ulp.build_right_workbench_and_props(ctx, static_shell)
    ulp.build_imported_laser_console(ctx, static_shell, variant="mech")

    for dname in DROP:
        _drop(dname)

    _build_brass_floor_frames_and_bridges(ctx, static_shell)
    _brighten_shared_gears_in_memory()

    # Đai ốc đồng trên đỉnh đầu phát nối trực tiếp vào trục vít me `CW_ls_emitter` (z_world = 3.98..4.10 -> hạ xuống 3.38..3.50)
    ulp.lathe(
        ctx, "CW_emitter_lead_nut",
        [(0.020, 0.50), (0.068, 0.50), (0.068, 0.62), (0.020, 0.62)],
        "ul_brass", emitter_grp, segments=20,
    )

    motions = {m["part"]: m for m in raw.get("motions", [])}
    pendulum_ob = _build_pendulum(ctx, root, motions["pendulum"]["pivot_mm"])
    _reparent_to_root(cradle_grp, root)
    _reparent_to_root(emitter_grp, root)

    parts_map: dict[str, bpy.types.Object] = {
        "pendulum": pendulum_ob,
        "gauntlet_cradle": cradle_grp,
        "overhead_emitter": emitter_grp,
    }

    # Nối toàn bộ các bộ phận động trên mặt bàn E8-C (`mini_orrery`, `gauge_ptr_0..3`, `plotter_arm_0..2`)
    e8c_handle_names = {
        "mini_orrery": "KL_cw_mini_orrery",
        "gauge_ptr_0": "KL_cw_gauge_ptr_0",
        "gauge_ptr_1": "KL_cw_gauge_ptr_1",
        "gauge_ptr_2": "KL_cw_gauge_ptr_2",
        "gauge_ptr_3": "KL_cw_gauge_ptr_3",
        "plotter_arm_0": "KL_cw_plotter_arm_0",
        "plotter_arm_1": "KL_cw_plotter_arm_1",
        "plotter_arm_2": "KL_cw_plotter_arm_2",
    }
    for pid, obj_name in e8c_handle_names.items():
        hob = bpy.data.objects.get(obj_name)
        if hob is None:
            raise RuntimeError(f"Thiếu bộ phận động E8-C '{obj_name}' khi dựng bản cơ khí E8-B.")
        parts_map[pid] = _reparent_to_root(hob, root)

    # Nhóm đánh dấu tĩnh cho các `drives` trong `outputs`
    for marker_id in ("floor_bays", "vault_wheel", "ceiling_beams", "workbench_gears", "under_bays", "tank_crown", "glove_discs"):
        parts_map[marker_id] = ulp.group(ctx, f"CW_{marker_id}_marker", static_shell)

    return parts_map
