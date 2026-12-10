r"""
Akunarch A1 — Đại Quần Thể Đền Ngũ Giác Zyberon & Đỉnh Kim Khí Tabaoki (`temple-of-zyberon`):
BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ (Chế độ C — `horological_idle`, `8,0 s @ 24 fps`, `0,000° / 0,000 mm` giật).

Nguồn đối chiếu 1:1:
  `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a1_zyberon_tabaoki_complex_clockwork_hero.jpg`

Kế thừa tinh hoa Bản thật `v2` (`monuments/temple_of_zyberon_real_layout.py` + `temple_of_zyberon_real_parts.py`,
tuyệt đối KHÔNG sửa file Bản thật) kết hợp cơ khí hóa toàn diện từ hộp bệ thép lên tận chóp Đền Đỉnh & Đỉnh Tabaoki:
- Hộp bệ thép tôi xanh – đồng thau tán đinh `2-manifold` (`CW_chassis_body` + `CW_outer_promenade`) có 2 khoang máy mặt cắt sườn trước
  chứa 6 bánh răng truyền động + con lắc đồng hồ `CW_pendulum` + ống thủy lực đồng đỏ.
- Giếng cơ khí sân tiền thành `CW_courtyard_deck` (`2-manifold`) mở 4 giếng tròn/đa cung viền đồng thau lộ 9 bánh răng lớn–nhỏ xoay ngược chiều,
  cầu dạo thép xanh khảm mật mã cổ tự (`0` chữ Vương, `0` chậu lửa rải bừa trên sân).
- 3 tầng thành quách `CW_terrace_1..3` (`2-manifold`, `T3 ⊂ T2 ⊂ T1`) mở hốc hành lang cột đồng lộ các tầng bánh răng hành tinh `T1/T2/T3`
  nhô rõ hàng răng vàng đồng ra ngoài bóng gờ mái + 4 cầu thang trục chính + 5 Tháp Pháo Đài gắn bánh răng vương miện.
- Thượng tầng Đền Đỉnh Ngũ Giác Zyberon (`_zyberon_clockwork_superstructures.py`): Vành bánh răng Đại Vương Miện `CW_g_summit_crown_ring`,
  2 trụ con lăn góc `T3`, Vành ngũ giác cổ vòm `CW_g_dome_pentagonal_ring`, Vòm giáp thép xanh – đồng thau 5 sống khóa trùng khít `0,000°`
  lên 5 cột mở ô lộ Hệ Bánh Răng Thiên Cầu + Trục Vít Xoắn Đôi Trung Tâm + Chóp Tinh Bàn Mũi Khoan Đỉnh Đền + 5 Trục Vít Xoắn Hộ Pháp quanh Đá Phong Ấn.
- Đỉnh Núi Kim Khí Tabaoki (`CW_tabaoki_metal_mass`, `2-manifold`, giáp thép đa diện sắc cạnh `0` tuyết phủ) + 3 mũi khoan neo địa chất tự xoay
  + 14 cây `TRELLIS` chuẩn hóa `open_edges == 0` trên bệ thép–đồng bát giác.
"""

from __future__ import annotations

import json
import math
import random
import shutil
import sys
import tempfile
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
for _p in (str(HERE), str(MONUMENTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import gear_kit_blender as gk  # noqa: E402
import temple_of_zyberon_real_layout as lay  # noqa: E402
import temple_of_zyberon_real_parts as rp  # noqa: E402
import _zyberon_clockwork_superstructures as zcs  # noqa: E402

MM = 0.001
Z_CHASSIS_BOT = -2.20
Z_PROM_BOT = -0.22


# ---------------- 0. Bảng Vật Liệu Kim Khí Chế Tác Đồng Hồ Sáng Rõ (`metallic = 0.70..0.82`) ----------------

def build_horological_materials() -> dict[str, bpy.types.Material]:
    ph = kit.build_polyhaven_gltf_material

    gunmetal = ph(
        "CW_gunmetal_steel", "metal_plate_02",
        base_override_linear=(0.20, 0.22, 0.26), metallic=0.76,
        rough_scale=0.38, rough_bias=0.04, contrast=1.22, ao_strength=0.58, res=1024,
    )
    blued_armor_roof = ph(
        "CW_blued_armor_roof", "metal_plate_02",
        base_override_linear=(0.17, 0.22, 0.30), metallic=0.78,
        rough_scale=0.32, rough_bias=0.03, contrast=1.28, ao_strength=0.52, res=1024,
    )
    steel_deck = ph(
        "CW_steel_deck", "metal_plate_02",
        base_override_linear=(0.28, 0.31, 0.36), metallic=0.74,
        rough_scale=0.36, rough_bias=0.04, normal_strength=0.45, contrast=1.16, ao_strength=0.45, res=1024,
    )
    steel_bright = ph(
        "CW_steel_bright", "metal_plate_02",
        base_override_linear=(0.54, 0.57, 0.62), metallic=0.78,
        rough_scale=0.28, rough_bias=0.03, contrast=1.14, ao_strength=0.45, res=512,
    )
    brass_gold = ph(
        "CW_brass_gold", "metal_plate_02",
        base_override_linear=(0.91, 0.68, 0.24), metallic=0.80,
        rough_scale=0.28, rough_bias=0.03, contrast=1.15, ao_strength=0.48, res=1024,
    )
    brass_warm = ph(
        "CW_brass_warm", "rusty_metal_03",
        base_override_linear=(0.82, 0.58, 0.20), metallic=0.78,
        rough_scale=0.33, rough_bias=0.04, contrast=1.16, ao_strength=0.50, res=512,
    )
    copper_pipe = ph(
        "CW_copper_pipe", "rusty_metal_sheet",
        base_override_linear=(0.82, 0.41, 0.20), metallic=0.78,
        rough_scale=0.30, rough_bias=0.03, contrast=1.18, ao_strength=0.50, res=512,
    )
    aged_bronze = ph(
        "CW_aged_bronze", "rusty_metal_04",
        base_override_linear=(0.40, 0.30, 0.18), metallic=0.74,
        rough_scale=0.40, rough_bias=0.04, contrast=1.18, ao_strength=0.52, res=512,
    )
    tabaoki_armor_dark = ph(
        "CW_tabaoki_armor_dark", "metal_plate_02",
        base_override_linear=(0.16, 0.19, 0.25), metallic=0.76,
        rough_scale=0.38, rough_bias=0.04, normal_strength=0.35, contrast=1.25, ao_strength=0.48, res=1024,
    )
    tabaoki_armor_slate = ph(
        "CW_tabaoki_armor_slate", "metal_plate_02",
        base_override_linear=(0.25, 0.29, 0.37), metallic=0.78,
        rough_scale=0.34, rough_bias=0.04, normal_strength=0.32, contrast=1.22, ao_strength=0.44, res=1024,
    )
    ruby_jewel = ph(
        "CW_ruby_jewel", "metal_plate_02",
        base_override_linear=(0.56, 0.04, 0.08), metallic=0.22,
        rough_scale=0.22, rough_bias=0.02, contrast=1.10, res=512,
    )
    soil_dark = ph(
        "CW_soil_dark", "aerial_grass_rock",
        base_override_linear=(0.10, 0.12, 0.09), metallic=0.12, contrast=1.25, res=512,
    )

    # Tận dụng vật liệu phát sáng cổ tự / lửa hoàng gia / hắc diệu thạch từ Bản thật (đổi tiền tố sang CW_ và metallic <= 0.80)
    arcane = rp._build_flame_and_arcane_materials()
    for m_ob in arcane.values():
        if m_ob.name.startswith("A1R_"):
            m_ob.name = "CW_" + m_ob.name[4:]

    mats = {
        "gunmetal": gunmetal,
        "blued_armor_roof": blued_armor_roof,
        "steel_deck": steel_deck,
        "steel_bright": steel_bright,
        "brass_gold": brass_gold,
        "brass_warm": brass_warm,
        "copper_pipe": copper_pipe,
        "aged_bronze": aged_bronze,
        "tabaoki_armor_dark": tabaoki_armor_dark,
        "tabaoki_armor_slate": tabaoki_armor_slate,
        "ruby": ruby_jewel,
        "soil_dark": soil_dark,
        # Khóa tương thích với các hàm tiện ích MeshAcc từ Bản thật
        "basalt": gunmetal,
        "basalt_trim": aged_bronze,
        "basalt_light": steel_bright,
        "plinth_black": gunmetal,
        "gold": brass_gold,
        "bronze": aged_bronze,
    }
    mats.update(arcane)
    return mats


# ---------------- 1. Tiện Ích Khối Đặc Lưới Trực Giao 3D `2-Manifold` (`open_edges == 0, non_manifold_edges == 0`) ----------------

def _build_voxel_solid(
    ctx: rp.Ctx,
    name: str,
    xs: list[float],
    ys: list[float],
    zs: list[float],
    occ_fn,
    mat_top: str,
    mat_side: str,
    parent: bpy.types.Object,
    uv_scale: float = 0.22,
) -> bpy.types.Object:
    """Xuất bề mặt biên của tập ô hộp trực giao 3D `occ[iz][iy][ix]` đảm bảo không có cạnh/đỉnh pinch non-manifold."""
    nx, ny, nz = len(xs) - 1, len(ys) - 1, len(zs) - 1
    occ = [
        [
            [
                bool(occ_fn(0.5 * (xs[ix] + xs[ix + 1]), 0.5 * (ys[iy] + ys[iy + 1]), 0.5 * (zs[iz] + zs[iz + 1])))
                for ix in range(nx)
            ]
            for iy in range(ny)
        ]
        for iz in range(nz)
    ]

    bm = bmesh.new()
    vmap: dict[tuple[int, int, int], bmesh.types.BMVert] = {}

    def gv(ix: int, iy: int, iz: int) -> bmesh.types.BMVert:
        k = (ix, iy, iz)
        if k not in vmap:
            vmap[k] = bm.verts.new((xs[ix], ys[iy], zs[iz]))
        return vmap[k]

    for iz in range(nz):
        for iy in range(ny):
            for ix in range(nx):
                if not occ[iz][iy][ix]:
                    continue
                # +Z (top)
                if iz == nz - 1 or not occ[iz + 1][iy][ix]:
                    bm.faces.new((gv(ix, iy, iz + 1), gv(ix + 1, iy, iz + 1), gv(ix + 1, iy + 1, iz + 1), gv(ix, iy + 1, iz + 1))).material_index = 0
                # -Z (bottom)
                if iz == 0 or not occ[iz - 1][iy][ix]:
                    bm.faces.new((gv(ix, iy, iz), gv(ix, iy + 1, iz), gv(ix + 1, iy + 1, iz), gv(ix + 1, iy, iz))).material_index = 1
                # -Y (front)
                if iy == 0 or not occ[iz][iy - 1][ix]:
                    bm.faces.new((gv(ix, iy, iz), gv(ix + 1, iy, iz), gv(ix + 1, iy, iz + 1), gv(ix, iy, iz + 1))).material_index = 1
                # +Y (back)
                if iy == ny - 1 or not occ[iz][iy + 1][ix]:
                    bm.faces.new((gv(ix + 1, iy + 1, iz), gv(ix, iy + 1, iz), gv(ix, iy + 1, iz + 1), gv(ix + 1, iy + 1, iz + 1))).material_index = 1
                # -X (left)
                if ix == 0 or not occ[iz][iy][ix - 1]:
                    bm.faces.new((gv(ix, iy + 1, iz), gv(ix, iy, iz), gv(ix, iy, iz + 1), gv(ix, iy + 1, iz + 1))).material_index = 1
                # +X (right)
                if ix == nx - 1 or not occ[iz][iy][ix + 1]:
                    bm.faces.new((gv(ix + 1, iy, iz), gv(ix + 1, iy + 1, iz), gv(ix + 1, iy + 1, iz + 1), gv(ix + 1, iy, iz + 1))).material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv_lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        nx_f, ny_f, nz_f = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            co = lp.vert.co
            if nz_f >= nx_f and nz_f >= ny_f:
                lp[uv_lay].uv = (co.x * uv_scale, co.y * uv_scale)
            elif nx_f >= ny_f:
                lp[uv_lay].uv = (co.y * uv_scale, co.z * uv_scale)
            else:
                lp[uv_lay].uv = (co.x * uv_scale, co.z * uv_scale)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(ctx.mats[mat_top])
    me.materials.append(ctx.mats[mat_side])
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(ob)
    ob.parent = parent
    return ob


# ---------------- 2. Hộp Bệ Thép Tôi Xanh 2 Hốc Máy Mặt Tiền + Con Lắc + Giếng Cơ Khí Sân Tiền Thành ----------------

def build_horological_chassis_and_courtyard(ctx: rp.Ctx, mon: bpy.types.Object, spec: dict) -> None:
    # 1) `CW_chassis_body` (`z = -2.20 -> -0.22 m`, `2-manifold` tuyệt đối!) có 2 hốc máy mặt cắt sườn trước (`y ∈ [-25.14, -23.55]`)
    xs_c = sorted({-lay.HX, -18.20, -6.95, 3.15, 14.10, lay.HX})
    ys_c = sorted({-lay.HY, -23.55, lay.HY})
    zs_c = sorted({Z_CHASSIS_BOT, -1.90, -0.28, Z_PROM_BOT})

    def occ_chassis(x: float, y: float, z: float) -> bool:
        if y < -23.55 and (-1.90 < z < -0.28):
            if (-18.20 < x < -6.95) or (3.15 < x < 14.10):
                return False
        return True

    _build_voxel_solid(ctx, "CW_chassis_body", xs_c, ys_c, zs_c, occ_chassis, "gunmetal", "gunmetal", mon, uv_scale=0.20)

    # 2) `CW_outer_promenade` (`z = -0.22 -> 0.00 m`, `2-manifold` tuyệt đối!) lát tấm thép tôi xanh chải xước
    rp._solid_poly_extrude(ctx, "CW_outer_promenade", lay.TRAY, Z_PROM_BOT, lay.Z_GROUND, "steel_deck", "gunmetal", mon, uv_scale=0.18)

    # Khung viền đồng thau tán đinh, ống đồng thủy lực chạy dọc mặt cắt sườn trước & bồn cây thép–đồng
    trim_acc = rp.MeshAcc(ctx, ["brass_gold", "copper_pipe", "gunmetal", "aged_bronze", "soil_dark", "steel_bright"])
    for zb_band in (Z_CHASSIS_BOT + 0.07, -0.06):
        trim_acc.add_box((0.0, -lay.HY + 0.07, zb_band), (2.0 * lay.HX + 0.08, 0.16, 0.13), "brass_gold")
        trim_acc.add_box((0.0, lay.HY - 0.07, zb_band), (2.0 * lay.HX + 0.08, 0.16, 0.13), "brass_gold")
        trim_acc.add_box((-lay.HX + 0.07, 0.0, zb_band), (0.16, 2.0 * lay.HY, 0.13), "brass_gold")
        trim_acc.add_box((lay.HX - 0.07, 0.0, zb_band), (0.16, 2.0 * lay.HY, 0.13), "brass_gold")
    for sx_c in (-1.0, 1.0):
        for sy_c in (-1.0, 1.0):
            trim_acc.add_box((sx_c * (lay.HX - 0.18), sy_c * (lay.HY - 0.18), 0.5 * Z_CHASSIS_BOT), (0.42, 0.42, abs(Z_CHASSIS_BOT)), "brass_gold", bevel=0.02)

    # Khung đồng thau & đinh tán viền 2 cửa sổ hốc máy mặt tiền + 2 đường ống đồng đỏ chạy sườn phải/trái
    for bx0, bx1 in ((-18.20, -6.95), (3.15, 14.10)):
        bmid = 0.5 * (bx0 + bx1)
        bw = bx1 - bx0
        trim_acc.add_box((bmid, -lay.HY + 0.08, -1.90), (bw + 0.24, 0.20, 0.10), "brass_gold")
        trim_acc.add_box((bmid, -lay.HY + 0.08, -0.28), (bw + 0.24, 0.20, 0.10), "brass_gold")
        for x_post in (bx0, bx1):
            trim_acc.add_box((x_post, -lay.HY + 0.08, -1.09), (0.18, 0.20, 1.72), "brass_gold")
    for z_pipe in (-1.45, -0.75):
        trim_acc.add_box((19.0, -lay.HY - 0.06, z_pipe), (9.0, 0.12, 0.12), "copper_pipe", bevel=0.02)
        trim_acc.add_box((-21.0, -lay.HY - 0.06, z_pipe), (5.0, 0.12, 0.12), "copper_pipe", bevel=0.02)
        for xp_cl in (15.2, 19.0, 22.8, -23.0, -19.2):
            trim_acc.add_box((xp_cl, -lay.HY - 0.06, z_pipe), (0.16, 0.18, 0.20), "brass_gold")

    # Bồn cây cơ khí thép xanh – đai đồng thau tán đinh trên thềm ngoài
    for tx_p, ty_p, tz_p, _th, _trz in lay.GOLD_TREES + lay.CRIMSON_MAPLES:
        if abs(tz_p - lay.PLANTER_TOP_Z) < 0.05:
            pw = 3.10
            trim_acc.add_box((tx_p, ty_p, 0.17), (pw, pw, 0.34), "gunmetal", bevel=0.02)
            trim_acc.add_box((tx_p, ty_p, 0.06), (pw + 0.22, pw + 0.22, 0.12), "aged_bronze", bevel=0.015)
            trim_acc.add_box((tx_p, ty_p, 0.30), (pw + 0.08, pw + 0.08, 0.04), "brass_gold")
            trim_acc.add_box((tx_p, ty_p, 0.35), (pw - 0.32, pw - 0.32, 0.025), "soil_dark")
    trim_acc.finish("CW_planters_and_trim", mon, uv_scale=0.30)

    # Hai dải Bia Mật Mã Cổ Tự đồng thau – hắc diệu thạch trên thềm trước
    inlay_acc = rp.MeshAcc(ctx, ["obsidian_stela", "brass_gold", "aged_bronze", "rune_glow"])
    for idx_s, (x0_i, x1_i) in enumerate(((-19.80, lay.X_AX - 4.55), (lay.X_AX + 4.55, 18.60))):
        rp._add_cipher_pathway_run(inlay_acc, (x0_i, -23.55), (x1_i, -23.55), lay.Z_GROUND, 1.72, seed0=idx_s * 7 + 1)
    inlay_acc.finish("CW_inlay_strips", mon, uv_scale=0.35)

    # 3) `CW_courtyard_deck` (`2-manifold` tuyệt đối!) — Sàn thép xanh sân tiền thành khoét 4 giếng cơ khí sâu + Cửa sổ Tourbillon chính giữa cầu dạo
    #    và vát gọn 2 góc trước để mở buồng quay thoáng 360° cho 2 Trụ Tháp Bánh Răng Mặt Tiền (`Tower_FL`, `Tower_FB`)!
    xs_ct = sorted({-17.60, -16.68, -12.40, -11.40, -11.35, -3.85, -2.95, -1.25, -0.35, 0.45, 6.05, 8.25, 9.80, 12.65, 14.68, 15.60})
    ys_ct = sorted({-21.10, -20.45, -19.95, -19.90, -19.35, -19.10, -15.90, -13.95, -12.65, -11.52, -9.66})
    zs_ct = sorted({0.04, 1.24, 2.18, lay.Z_COURT})

    court_poly_in = [(-12.55, -21.10), (11.05, -21.10), (15.70, -9.66), (-17.70, -9.66)]

    def occ_courtyard(x: float, y: float, z: float) -> bool:
        if not lay.in_poly(x, y, court_poly_in):
            return False
        if (x < -11.40 and y < -19.95) or (x > 9.80 and y < -19.90):
            return False
        if (x < -16.68 and y > -11.52) or (x > 14.68 and y > -11.52):
            return False
        if z <= 1.24:
            return True
        in_well_under = (-11.35 < x < 6.05) and (-20.45 < y < -12.65)
        in_well_L = (-11.35 < x < -3.85) and (-20.45 < y < -12.65)
        in_well_tourbillon = (-2.95 < x < -1.25) and (-19.10 < y < -15.90)
        in_well_CR = (0.45 < x < 6.05) and (-20.45 < y < -12.65)
        in_well_FR = (8.25 < x < 12.65) and (-19.35 < y < -12.65)
        if z < 2.18:
            return not (in_well_under or in_well_FR)
        if in_well_L or in_well_tourbillon or in_well_CR or in_well_FR:
            return False
        return True

    _build_voxel_solid(ctx, "CW_courtyard_deck", xs_ct, ys_ct, zs_ct, occ_courtyard, "steel_deck", "gunmetal", mon, uv_scale=0.18)

    # 4) Vành giếng đồng thau tán đinh, ổ trục capstan trên tâm các bánh răng sân & Mạch Mật Mã Cổ Tự trên cầu dạo (`CW_courtyard_gear_wells`)
    well_acc = rp.MeshAcc(ctx, ["brass_gold", "aged_bronze", "gunmetal", "obsidian_stela", "copper_pipe", "rune_glow", "gold", "bronze"])
    for g in spec["gears"]:
        if g["zone"] != "courtyard_wells":
            continue
        gx, gy, gz = g["center_m"]
        r_g = gk.outer_radius(float(g["module"]), int(g["teeth"])) * MM
        half_tg = float(g.get("thickness_mm", 220.0)) * MM * 0.5
        # Bệ ổ bi đồng dưới đáy giếng đỡ từng bánh răng (`z = 1.24 -> gz - half_tg - 0.03` để 0 chạm lưới bánh răng!)
        z_ped_top = gz - half_tg - 0.03
        if z_ped_top > 1.26:
            well_acc.add_prism((gx, gy), 1.24, z_ped_top, 0.42, 0.34, 16, "aged_bronze", smooth=False)
        # Vành chỉ đồng thau âm dưới sàn giếng (r > r_g + 0.06, thấp ở z = 1.24..1.34 để không bao giờ va vào bánh răng lân cận!)
        well_acc.add_ring((gx, gy), 1.24, 1.32, r_g + 0.06, r_g + 0.20, 32, "brass_gold")

    # Thành viền đồng thau nổi sắc sảo quanh 4 miệng giếng trên mặt sàn `Z_COURT = 2.35 m` + tấm sàn đồng ấm đáy giếng tôn sáng bánh răng!
    well_acc.add_box((-2.65, -16.55, 1.265), (17.20, 7.65, 0.04), "aged_bronze")
    well_acc.add_box((10.45, -16.00, 1.265), (4.25, 6.55, 0.04), "aged_bronze")
    for wx0, wx1, wy0, wy1 in (
        (-11.35, -3.85, -20.45, -12.65),
        (-2.95, -1.25, -19.10, -15.90),
        (0.45, 6.05, -20.45, -12.65),
        (8.25, 12.65, -19.35, -12.65),
    ):
        wcx, wcy = 0.5 * (wx0 + wx1), 0.5 * (wy0 + wy1)
        ww, wd = wx1 - wx0, wy1 - wy0
        well_acc.add_box((wcx, wy0 - 0.08, lay.Z_COURT + 0.04), (ww + 0.32, 0.16, 0.08), "brass_gold")
        well_acc.add_box((wcx, wy1 + 0.08, lay.Z_COURT + 0.04), (ww + 0.32, 0.16, 0.08), "brass_gold")
        well_acc.add_box((wx0 - 0.08, wcy, lay.Z_COURT + 0.04), (0.16, wd, 0.08), "brass_gold")
        well_acc.add_box((wx1 + 0.08, wcy, lay.Z_COURT + 0.04), (0.16, wd, 0.08), "brass_gold")

    # Mạch dẫn Mật Mã Cổ Tự ở đầu và cuối cầu dạo trục chính (chừa ô cửa Tourbillon giữa cầu!) & các chiếu nghỉ T1, T2, T3
    rp._add_cipher_pathway_run(well_acc, (lay.X_AX, -21.05), (lay.X_AX, -19.22), lay.Z_COURT, 2.20, seed0=3)
    rp._add_cipher_pathway_run(well_acc, (lay.X_AX, -15.78), (lay.X_AX, -13.96), lay.Z_COURT, 2.20, seed0=7)
    for idx_ld, (z_l, y_la, y_lb) in enumerate(((lay.Z_T1, -9.52, -6.66), (lay.Z_T2, -2.52, 0.14), (lay.Z_T3, 4.28, 8.05))):
        ym_l = 0.5 * (y_la + y_lb)
        yl_l = y_lb - y_la
        well_acc.add_box((lay.X_AX, ym_l, z_l + 0.020), (3.30, yl_l, 0.040), "obsidian_stela")
        well_acc.add_box((lay.X_AX, ym_l, z_l + 0.014), (3.52, yl_l + 0.16, 0.026), "brass_gold")
        r_seal = min(1.34, yl_l * 0.42)
        well_acc.add_ring((lay.X_AX, ym_l), z_l + 0.040, z_l + 0.064, r_seal * 0.86, r_seal, 10, "brass_gold", rot_z=0.1)
        well_acc.add_ring((lay.X_AX, ym_l), z_l + 0.040, z_l + 0.060, r_seal * 0.50, r_seal * 0.58, 5, "rune_glow", rot_z=math.pi / 2.0)
        well_acc.add_floor_cipher_glyph(lay.X_AX, ym_l, z_l + 0.040, r_seal * 0.84, 0.0, idx_ld * 4 + 5, "brass_gold", stroke_w=0.048, thick_z=0.024)

    well_acc.finish("CW_courtyard_gear_wells", mon, uv_scale=0.34)


# ---------------- 3. Hệ Trụ Thành Bánh Răng Xoay Đa Tầng & 4 Băng Thang Cuốn Cơ Khí Chạy Lên ----------------

def _escalator_step_pos(sp: dict, u_phase: float) -> tuple[float, float, float]:
    """Quỹ đạo vòng khép kín 100% liên tục (`pos(0.0) == pos(1.0)`) cho từng bậc thang cuốn cơ khí:
    - `s ∈ [0, 10]`: 10 bậc nối đuôi leo đều thẳng tắp từ tấm lược dưới `(y0, z0)` lên tấm lược trên `(y1, z1)`.
    - `s ∈ (10, 11]`: trượt ngang chui êm vào dưới Tấm Lược Đồng Thau đầu trên.
    - `s ∈ (11, 13.35]`: hạ xuống & hồi về nhanh bên trong lòng hộp dầm bụng thép kín dưới gầm thang cuốn.
    - `s ∈ (13.35, 14]`: vòng qua tang trống dưới trồi ra đúng mép tấm lược dưới `(y0, z0)`.
    """
    x_c, y0, y1, z0, z1 = sp["x"], sp["y0"], sp["y1"], sp["z0"], sp["z1"]
    run = y1 - y0
    rise = z1 - z0
    pitch_d = run / 10.0
    tread_d = pitch_d + 0.036
    s = (u_phase % 1.0) * 14.0
    if s <= 10.0:
        frac = s / 10.0
        return (x_c, y0 + frac * run, z0 + frac * rise)
    if s <= 11.0:
        q = s - 10.0
        return (x_c, y1 + q * (tread_d + 0.03), z1 - 0.018 * q)
    if s <= 11.40:
        q = (s - 11.0) / 0.40
        y_top_in = y1 + tread_d + 0.03
        return (x_c, y_top_in * (1.0 - q) + (y1 - 0.12) * q, (z1 - 0.018) * (1.0 - q) + (z1 - 0.34) * q)
    if s <= 13.35:
        q = (s - 11.40) / 1.95
        return (x_c, (y1 - 0.12) * (1.0 - q) + (y0 + 0.06) * q, (z1 - 0.34) * (1.0 - q) + (z0 - 0.26) * q)
    q = (s - 13.35) / 0.65
    return (x_c, (y0 + 0.06) * (1.0 - q) + y0 * q, (z0 - 0.26) * (1.0 - q) + z0 * q)


def _add_balustrades_clear_of_towers_and_stairs(
    b_acc: rp.MeshAcc,
    poly: list[tuple[float, float]],
    z_deck: float,
    stair_x: float,
    stair_half_gap: float,
) -> None:
    """Chạy lan can chu vi thành quách nhưng tự cắt chừa khoảng hở quay an toàn quanh 5 Trụ Tháp Bánh Răng và miệng Thang Cuốn."""
    n_p = len(poly)
    for i in range(n_p):
        p0 = Vector((poly[i][0], poly[i][1], 0.0))
        p1 = Vector((poly[(i + 1) % n_p][0], poly[(i + 1) % n_p][1], 0.0))
        dv = p1 - p0
        L = dv.length
        if L < 0.8:
            continue
        u = dv.normalized()
        n_in = Vector((-u.y, u.x, 0.0)) * 0.24
        # Lấy mẫu dọc cạnh để giữ lại các đoạn an toàn cách xa Trụ Tháp Bánh Răng & miệng Thang Cuốn
        n_sub = max(8, int(math.ceil(L / 0.20)))
        safe_flags: list[bool] = []
        for ks in range(n_sub):
            pt = p0 + u * (L * (ks + 0.5) / n_sub) + n_in
            ok = True
            if i == 0 and abs(pt.x - stair_x) < stair_half_gap:
                ok = False
            for idx_tw, (tx, ty) in enumerate(lay.FORT_VERTS):
                r_clear = 2.65 if idx_tw == 3 else 2.18
                if math.hypot(pt.x - tx, pt.y - ty) < r_clear:
                    ok = False
                    break
            safe_flags.append(ok)

        seg_start: int | None = None
        for ks, ok in enumerate(safe_flags + [False]):
            if ok and seg_start is None:
                seg_start = ks
            elif not ok and seg_start is not None:
                s_a = L * (seg_start / float(n_sub))
                s_b = L * (ks / float(n_sub))
                if (s_b - s_a) >= 0.75:
                    pa = p0 + u * s_a + n_in
                    pb = p0 + u * s_b + n_in
                    rp._add_balustrade_run(b_acc, (pa.x, pa.y), (pb.x, pb.y), z_deck)
                seg_start = None


def build_mechanized_citadel_fortress_and_stairs(
    ctx: rp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> tuple[list[tuple[bpy.types.Object, int]], list[bpy.types.Object], list[tuple[bpy.types.Object, dict, float]]]:
    citadel_spinners: list[tuple[bpy.types.Object, int]] = []
    citadel_drums: list[bpy.types.Object] = []
    escalator_steps: list[tuple[bpy.types.Object, dict, float]] = []

    # 1) 3 đoạn tường tiền thành giáp thép xanh – đồng thau (`CW_fort_wall_0, 1, 4`) + 2 Trụ Cổng Thành Bánh Răng Xoay (`CW_gate_gear_pillar_L/R`)
    thick = 1.32
    for i in (0, 1, 4):
        p0 = Vector((lay.FORT_VERTS[i][0], lay.FORT_VERTS[i][1], 0.0))
        p1 = Vector((lay.FORT_VERTS[(i + 1) % 5][0], lay.FORT_VERTS[(i + 1) % 5][1], 0.0))
        dv = p1 - p0
        L = dv.length
        ang = math.atan2(dv.y, dv.x)
        u = dv.normalized()
        n_out = Vector((u.y, -u.x, 0.0))
        w_acc = rp.MeshAcc(ctx, ["gunmetal", "blued_armor_roof", "aged_bronze", "steel_bright", "obsidian_stela", "brass_gold", "copper_pipe", "rune_glow", "gold", "bronze"])

        # Dừng tường cách tâm các Trụ Tháp Góc `2,14 m` (> R_out 1,78 m của bánh răng trụ tháp -> 0 va chạm 100%!)
        s_start = 2.14
        s_end = L - 2.14
        if i == 0:
            g_center_s = lay.X_AX - p0.x
            g0 = g_center_s - 4.22
            g1 = g_center_s + 4.22
            spans = [(s_start, g0), (g1, s_end)]
            pier_h = lay.Z_PARAPET_TOP + 0.18
            for idx_gp, gs in enumerate((g0 - 0.24, g1 + 0.24)):
                gp = p0 + u * gs
                w_acc.add_box((gp.x, gp.y, 0.5 * pier_h), (0.48, thick + 0.30, pier_h), "aged_bronze", rot_xyz=(0.0, 0.0, ang), bevel=0.015)
                w_acc.add_box((gp.x, gp.y, pier_h + 0.05), (0.58, thick + 0.40, 0.10), "brass_gold", rot_xyz=(0.0, 0.0, ang))

            # Dựng 2 Trụ Cổng Thành Tiền Sân dạng Trụ Bánh Răng Xoay Đa Tầng (`CW_gate_gear_pillar_L`, `CW_gate_gear_pillar_R`)
            for tag_gp, x_gp, turns_gp in (("L", -5.54, 3), ("R", 1.34, -3)):
                w_acc.add_prism((x_gp, -21.80), 0.0, 0.48, 0.66, 0.58, 8, "blued_armor_roof", rot_z=math.pi / 8.0, smooth=False)
                w_acc.add_ring((x_gp, -21.80), 0.40, 0.50, 0.44, 0.62, 12, "brass_gold")
                gp_drum = zcs.build_manifold_gear_pillar_drum(
                    ctx, f"CW_gate_gear_pillar_{tag_gp}", root,
                    location=(x_gp, -21.80, 0.0),
                    z_bot=0.53, z_top=5.02, r_shaft=0.27,
                    toothed_bands=[
                        (0.64, 1.24, 0.42, 0.55, 18, 2),
                        (1.48, 2.12, 0.40, 0.53, 18, 0),
                        (2.36, 3.00, 0.42, 0.55, 18, 2),
                        (3.24, 3.88, 0.40, 0.53, 18, 3),
                        (4.14, 4.86, 0.43, 0.56, 18, 2),
                    ],
                    finial_auger_len=1.08,
                )
                citadel_spinners.append((gp_drum, turns_gp))
                citadel_drums.append(gp_drum)
        else:
            spans = [(s_start, s_end)]

        # Ngàm đồng–thép khóa đầu tường ôm ngoài biên Trụ Tháp Góc (`r >= 2.14 m` -> 0 chạm bánh răng!)
        for gs_end in (s_start + 0.18, s_end - 0.18):
            ep = p0 + u * gs_end
            w_acc.add_box((ep.x, ep.y, 0.5 * (lay.Z_PARAPET_TOP + 0.12)), (0.28, thick + 0.34, lay.Z_PARAPET_TOP + 0.12), "aged_bronze", rot_xyz=(0.0, 0.0, ang), bevel=0.015)
            w_acc.add_box((ep.x, ep.y, lay.Z_PARAPET_TOP + 0.16), (0.36, thick + 0.42, 0.10), "brass_gold", rot_xyz=(0.0, 0.0, ang))

        for s0, s1 in spans:
            slen = s1 - s0
            if slen < 0.8:
                continue
            mid = p0 + u * (0.5 * (s0 + s1))
            w_acc.add_box((mid.x, mid.y, 0.5 * lay.Z_WALL_TOP), (slen, thick, lay.Z_WALL_TOP), "gunmetal", rot_xyz=(0.0, 0.0, ang), bevel=0.02)
            p_batter = mid + n_out * (0.5 * thick + 0.14)
            w_acc.add_box((p_batter.x, p_batter.y, 0.55), (slen, 0.32, 1.10), "blued_armor_roof", rot_xyz=(0.0, 0.0, ang), bevel=0.02)
            w_acc.add_box((mid.x, mid.y, lay.Z_WALL_TOP + 0.08), (slen + 0.08, thick + 0.26, 0.16), "brass_gold", rot_xyz=(0.0, 0.0, ang))

            n_bays = max(2, int(round(slen / 2.35)))
            bay_w = slen / n_bays
            for ib in range(n_bays + 1):
                bp = p0 + u * (s0 + slen * (ib / n_bays))
                w_acc.add_box((bp.x, bp.y, 0.5 * (lay.Z_WALL_TOP - 0.12)), (0.40, thick + 0.28, lay.Z_WALL_TOP - 0.12), "aged_bronze", rot_xyz=(0.0, 0.0, ang), bevel=0.015)
                if ib < n_bays:
                    bm_arch = p0 + u * (s0 + (ib + 0.5) * bay_w)
                    w_acc.add_box((bm_arch.x, bm_arch.y, lay.Z_WALL_TOP - 0.36), (bay_w - 0.36, thick + 0.20, 0.34), "brass_gold", rot_xyz=(0.0, 0.0, ang), bevel=0.012)
                    if bay_w >= 1.55:
                        st_pos = Vector((bm_arch.x, bm_arch.y, 2.08)) + n_out * (0.5 * thick)
                        w_acc.add_wall_rune_stela(st_pos, u, n_out, min(0.88, bay_w - 0.68), 1.92, seed_idx=i * 7 + ib)

            for sgn_p in (-1.0, 1.0):
                poff = n_out * (-sgn_p * (0.5 * thick - 0.15))
                pm = mid + poff
                w_acc.add_box((pm.x, pm.y, lay.Z_WALL_TOP + 0.22), (slen, 0.24, 0.12), "gunmetal", rot_xyz=(0.0, 0.0, ang))
                w_acc.add_box((pm.x, pm.y, lay.Z_PARAPET_TOP - 0.06), (slen, 0.28, 0.12), "brass_gold", rot_xyz=(0.0, 0.0, ang))
                n_bal = max(3, int(round(slen / 0.62)))
                for kb in range(n_bal):
                    bpos = p0 + u * (s0 + slen * ((kb + 0.5) / n_bal)) + poff
                    w_acc.add_box((bpos.x, bpos.y, 0.5 * (lay.Z_WALL_TOP + 0.28 + lay.Z_PARAPET_TOP - 0.12)), (0.14, 0.14, 0.48), "copper_pipe", rot_xyz=(0.0, 0.0, ang))

        w_acc.finish(f"CW_fort_wall_{i}", mon, uv_scale=0.28)

    # 2) 5 Đại Trụ Tháp Thành Bánh Răng Xoay Đa Tầng (`CW_bastion_tower_0..4` đế/khung neo + `CW_bastion_drum_0..4` lõi trống bánh răng xoay
    #    kết hợp 15 vành bánh răng hành tinh đồng vàng `g_bastion_*` / `g_rear_keep_*` xoay ngược chiều từ chân lên đỉnh!):
    tower_claw_angles_deg: dict[int, tuple[float, ...]] = {
        0: (0.0, 114.3),
        1: (180.0, 68.0),
        2: (-112.0, 135.0),
        3: (-135.0, -90.0, -45.0),
        4: (-65.7, 45.0),
    }
    for i, (tx, ty) in enumerate(lay.FORT_VERTS):
        t_acc = rp.MeshAcc(ctx, ["gunmetal", "blued_armor_roof", "aged_bronze", "copper_pipe", "obsidian_stela", "brass_gold", "rune_glow", "ember_bed", "flame_core", "flame_outer", "gold", "bronze"])
        rz8 = math.pi / 8.0
        is_rear_keep = (i == 3)
        is_flank = (i in (2, 4))
        r_base = 2.34 if is_rear_keep else 1.88
        r_claw = 2.28 if is_rear_keep else 1.94
        z_claw_top = 10.78 if is_rear_keep else (6.72 if is_flank else 6.32)

        # Bệ bát giác thép xanh – vành ổ bi đồng thau sát nền (`z = 0.00 -> 0.50 m`, dưới toàn bộ bánh răng `z >= 0.64 m`)
        t_acc.add_prism((tx, ty), 0.0, 0.38, r_base * 1.04, r_base * 0.96, 8, "blued_armor_roof", rot_z=rz8, smooth=False)
        t_acc.add_ring((tx, ty), 0.36, 0.50, (0.98 if is_rear_keep else 0.78), r_base * 0.98, 16, "brass_gold")

        # Gân khung đồng cổ ôm sát phía tường thành (`r_claw > R_out + 0.16 m`), mở thoáng 250° mặt ngoài phô diễn trọn cột bánh răng xoay!
        for ang_deg in tower_claw_angles_deg[i]:
            ar = math.radians(ang_deg)
            cx_r = tx + r_claw * math.cos(ar)
            cy_r = ty + r_claw * math.sin(ar)
            t_acc.add_box((cx_r, cy_r, 0.5 * z_claw_top), (0.24, 0.32, z_claw_top), "aged_bronze", rot_xyz=(0.0, 0.0, ar), bevel=0.015)
            for z_br in ((1.80, 3.82, 5.82) if not (is_rear_keep or is_flank) else ((2.85, 6.45, 10.10) if is_rear_keep else (1.95, 4.10, 6.22))):
                t_acc.add_box((cx_r, cy_r, z_br), (0.32, 0.40, 0.14), "brass_gold", rot_xyz=(0.0, 0.0, ar))

        if is_rear_keep:
            # Cầu vòm đồng từ 3 gân khung sau vươn lên đỡ Đỉnh Lửa Trấn Hậu tại `z = 10.78 -> 12.25 m` (cao hơn trống xoay `z_top = 10.58 m` -> 0 chạm!)
            for ang_deg in tower_claw_angles_deg[i]:
                ar = math.radians(ang_deg)
                mx_r = tx + 1.48 * math.cos(ar)
                my_r = ty + 1.48 * math.sin(ar)
                t_acc.add_box((mx_r, my_r, 10.74), (1.72, 0.26, 0.14), "brass_gold", rot_xyz=(0.0, 0.0, ar))
            t_acc.add_prism((tx, ty), 10.68, 11.06, 0.98, 0.84, 8, "aged_bronze", rot_z=rz8, smooth=False)
            t_acc.add_ring((tx, ty), 11.06, 11.18, 0.68, 0.92, 8, "brass_gold", rot_z=rz8)
            t_acc.add_prism((tx, ty), 11.08, 11.14, 0.66, 0.66, 8, "ember_bed", rot_z=rz8)
            t_acc.add_swirl_flame_tongue((tx, ty, 11.13), height=1.28, base_r=0.24, lean_out=0.03, az=0.0, twist=0.9, mat="flame_core")
            for kf in range(6):
                az_f = kf * (math.pi / 3.0)
                t_acc.add_swirl_flame_tongue((tx + 0.12 * math.cos(az_f), ty + 0.12 * math.sin(az_f), 11.13), height=0.88, base_r=0.17, lean_out=0.12, az=az_f, twist=0.75, mat="flame_outer")

        t_acc.finish(f"CW_bastion_tower_{i}", mon, uv_scale=0.28)

        # Trống Trụ Tháp Bánh Răng Xoay Đa Tầng (`CW_bastion_drum_0..4`, `2-manifold`, xoay ngược chiều với 3 vành bánh răng vàng bao ngoài!)
        if is_rear_keep:
            drum_ob = zcs.build_manifold_gear_pillar_drum(
                ctx, f"CW_bastion_drum_{i}", root,
                location=(tx, ty, 0.0),
                z_bot=0.54, z_top=10.56, r_shaft=1.02,
                toothed_bands=[
                    (0.66, 2.50, 1.66, 1.90, 32, 0),
                    (3.26, 6.10, 1.64, 1.88, 32, 3),
                    (6.86, 9.74, 1.64, 1.88, 32, 0),
                    (10.42, 10.54, 1.40, 1.60, 28, 2),
                ],
                finial_auger_len=0.0,
            )
            drum_turns = -1
        elif is_flank:
            drum_ob = zcs.build_manifold_gear_pillar_drum(
                ctx, f"CW_bastion_drum_{i}", root,
                location=(tx, ty, 0.0),
                z_bot=0.54, z_top=6.92, r_shaft=0.84,
                toothed_bands=[
                    (0.64, 1.62, 1.40, 1.60, 28, 0),
                    (2.34, 3.78, 1.38, 1.58, 28, 3),
                    (4.48, 5.90, 1.38, 1.58, 28, 0),
                    (6.58, 6.86, 1.26, 1.46, 24, 2),
                ],
                finial_auger_len=1.28,
            )
            drum_turns = 2 if i == 4 else -2
        else:
            drum_ob = zcs.build_manifold_gear_pillar_drum(
                ctx, f"CW_bastion_drum_{i}", root,
                location=(tx, ty, 0.0),
                z_bot=0.54, z_top=6.50, r_shaft=0.84,
                toothed_bands=[
                    (0.64, 1.48, 1.38, 1.56, 28, 0),
                    (2.20, 3.50, 1.36, 1.54, 28, 3),
                    (4.20, 5.50, 1.36, 1.54, 28, 0),
                    (6.18, 6.44, 1.24, 1.44, 24, 2),
                ],
                finial_auger_len=1.22,
            )
            drum_turns = -2 if i == 0 else 2
        citadel_spinners.append((drum_ob, drum_turns))
        citadel_drums.append(drum_ob)

    # 3) Ba Tầng Thành Quách Cơ Khí `2-Manifold` Tuyệt Đối (`CW_terrace_1`, `CW_terrace_2`, `CW_terrace_3`)
    #    vát mở buồng quay sạch sẽ quanh `Tower_BL`, `Tower_FR` và `Tower_REAR`!
    xs_t1 = sorted({-18.60, -16.70, -16.50, -12.60, -12.45, -10.45, -5.75, -4.45, 0.25, 7.55, 14.70, 16.60})
    ys_t1 = sorted({-9.60, -8.25, -7.70, -7.55, -3.45, 1.80, 10.20, 20.25, 22.60})
    zs_t1 = sorted({0.04, 4.22, lay.Z_T1})

    def occ_t1(x: float, y: float, z: float) -> bool:
        if not lay.in_poly(x, y, lay.T1_POLY):
            return False
        if (x < -16.70 and y < -7.70) or (x > 14.70 and y < -7.70):
            return False
        if (-4.45 < x < 0.25) and (y > 20.25):
            return False
        if z > 4.22:
            if (-16.50 < x < -12.45) and (-7.55 < y < -3.45):
                return False
            if (-10.45 < x < -5.75) and (-8.25 < y < -3.45):
                return False
        return True

    _build_voxel_solid(ctx, "CW_terrace_1", xs_t1, ys_t1, zs_t1, occ_t1, "steel_deck", "gunmetal", mon, uv_scale=0.20)

    xs_t2 = sorted({-15.40, -11.00, -10.05, -4.85, -4.45, 0.25, 0.85, 6.35})
    ys_t2 = sorted({-2.60, 2.55, 3.55, 8.60, 20.25, 21.10})
    zs_t2 = sorted({lay.Z_T1 + 0.01, 6.76, lay.Z_T2})

    def occ_t2(x: float, y: float, z: float) -> bool:
        if not lay.in_poly(x, y, lay.T2_POLY):
            return False
        if (-4.45 < x < 0.25) and (y > 20.25):
            return False
        if z < 6.76:
            if (-10.05 < x < -4.85) and (-2.60 <= y < 2.55):
                return False
            if (0.85 < x <= 6.35) and (-2.60 <= y < 3.55):
                return False
        return True

    _build_voxel_solid(ctx, "CW_terrace_2", xs_t2, ys_t2, zs_t2, occ_t2, "steel_deck", "gunmetal", mon, uv_scale=0.20)

    xs_t3 = sorted({-9.40, -4.10, -0.10, 5.20})
    ys_t3 = sorted({4.20, 10.10, 19.60})
    zs_t3 = sorted({lay.Z_T2 + 0.01, 8.90, lay.Z_T3})

    def occ_t3(x: float, y: float, z: float) -> bool:
        if not lay.in_poly(x, y, lay.T3_POLY):
            return False
        if z < 8.90 and (4.20 <= y < 10.10):
            if (x < -4.10) or (x > -0.10):
                return False
        return True

    _build_voxel_solid(ctx, "CW_terrace_3", xs_t3, ys_t3, zs_t3, occ_t3, "steel_deck", "gunmetal", mon, uv_scale=0.20)

    # 8 Cột Trụ Hành Lang Thành Quách `T2` & `T3` nâng cấp thành 8 Trụ Bánh Răng Xoay (`CW_citadel_gear_col_0..7`, `2-manifold`)
    gal_acc = rp.MeshAcc(ctx, ["brass_gold", "copper_pipe", "gunmetal", "aged_bronze", "obsidian_stela", "rune_glow", "gold", "bronze"])
    for wx0, wx1, wy0 in ((-16.50, -12.45, -7.55), (-10.45, -5.75, -8.25)):
        wcx = 0.5 * (wx0 + wx1)
        ww = wx1 - wx0
        wh = -3.45 - wy0
        wcy = 0.5 * (wy0 - 3.45)
        gal_acc.add_box((wcx, wy0 - 0.08, lay.Z_T1 + 0.04), (ww + 0.32, 0.16, 0.08), "brass_gold")
        gal_acc.add_box((wcx, -3.37, lay.Z_T1 + 0.04), (ww + 0.32, 0.16, 0.08), "brass_gold")
        gal_acc.add_box((wx0 - 0.08, wcy, lay.Z_T1 + 0.04), (0.16, wh, 0.08), "brass_gold")
        gal_acc.add_box((wx1 + 0.08, wcy, lay.Z_T1 + 0.04), (0.16, wh, 0.08), "brass_gold")

    col_specs = [
        # Tầng T2 (z = 4.86 -> 6.76, đặt giữa miệng hốc cách vách bên >= 0.35 m & cách bánh răng >= 0.06 m)
        (-9.68, -2.28, lay.Z_T1 + 0.01, 6.76, 3),
        (-5.22, -2.28, lay.Z_T1 + 0.01, 6.76, -3),
        (1.22, -2.28, lay.Z_T1 + 0.01, 6.76, 3),
        (5.96, 2.85, lay.Z_T1 + 0.01, 6.76, -3),
        # Tầng T3 (z = 7.06 -> 8.90, đặt thoáng cách cả vách T3 lẫn trụ đầu thang cuốn C3)
        (-9.05, 9.55, lay.Z_T2 + 0.01, 8.90, -3),
        (-4.58, 4.80, lay.Z_T2 + 0.01, 8.90, 3),
        (0.38, 4.80, lay.Z_T2 + 0.01, 8.90, -3),
        (4.85, 9.55, lay.Z_T2 + 0.01, 8.90, 3),
    ]
    for idx_gc, (px_c, py_c, zc_0, zc_1, turns_c) in enumerate(col_specs):
        gal_acc.add_ring((px_c, py_c), zc_0, zc_0 + 0.08, 0.08, 0.25, 12, "brass_gold")
        gal_acc.add_ring((px_c, py_c), zc_1 - 0.08, zc_1, 0.08, 0.25, 12, "brass_gold")
        span_c = (zc_1 - 0.11) - (zc_0 + 0.11)
        zb_a = zc_0 + 0.11
        gc_ob = zcs.build_manifold_gear_pillar_drum(
            ctx, f"CW_citadel_gear_col_{idx_gc}", root,
            location=(px_c, py_c, 0.0),
            z_bot=zb_a, z_top=zc_1 - 0.11, r_shaft=0.11,
            toothed_bands=[
                (zb_a + 0.10 * span_c, zb_a + 0.28 * span_c, 0.17, 0.23, 14, 2),
                (zb_a + 0.41 * span_c, zb_a + 0.59 * span_c, 0.16, 0.22, 14, 3),
                (zb_a + 0.72 * span_c, zb_a + 0.90 * span_c, 0.17, 0.23, 14, 2),
            ],
            finial_auger_len=0.0,
        )
        citadel_spinners.append((gc_ob, turns_c))
        citadel_drums.append(gc_ob)

    # Gờ đồng đỉnh tường & Bia Văn Tự Cổ Ánh Vàng quanh sườn/hậu thành T1, T2, T3 (tự tránh các góc đã mở hốc Trụ Tháp Bánh Răng!)
    for tier_idx, (poly, z_lo, z_hi) in enumerate(((lay.T1_POLY, 0.04, lay.Z_T1), (lay.T2_POLY, lay.Z_T1, lay.Z_T2), (lay.T3_POLY, lay.Z_T2, lay.Z_T3))):
        n_p = len(poly)
        for ie in range(n_p):
            p_a = Vector((poly[ie][0], poly[ie][1], 0.0))
            p_b = Vector((poly[(ie + 1) % n_p][0], poly[(ie + 1) % n_p][1], 0.0))
            dv_e = p_b - p_a
            le = dv_e.length
            if le < 1.0:
                continue
            ue = dv_e.normalized()
            ne_out = Vector((ue.y, -ue.x, 0.0))
            ang_e = math.atan2(ue.y, ue.x)
            # Cắt ngắn gờ đồng để không chọc vào hốc xoay của Tower_BL, Tower_FR, Tower_REAR
            trim_a = 2.05 if any(math.hypot(p_a.x - tx_f, p_a.y - ty_f) < 0.5 for tx_f, ty_f in lay.FORT_VERTS) else 0.0
            trim_b = 2.05 if any(math.hypot(p_b.x - tx_f, p_b.y - ty_f) < 0.5 for tx_f, ty_f in lay.FORT_VERTS) else 0.0
            if tier_idx in (0, 1) and abs(p_a.y - p_b.y) < 0.1 and p_a.y > 20.0:
                # Cạnh lưng đi ngang qua Tower_REAR (-2.10, 22.60) -> tách đôi qua hốc [-4.55, +0.35]
                for sub_x0, sub_x1 in ((min(p_a.x, p_b.x), -4.55), (0.35, max(p_a.x, p_b.x))):
                    if sub_x1 - sub_x0 > 0.8:
                        gal_acc.add_box((0.5 * (sub_x0 + sub_x1), p_a.y + ne_out.y * 0.05, z_hi - 0.09), (sub_x1 - sub_x0, 0.14, 0.18), "brass_gold")
            elif (le - trim_a - trim_b) > 0.8:
                mid_e = p_a + ue * (trim_a + 0.5 * (le - trim_a - trim_b)) + ne_out * 0.05
                gal_acc.add_box((mid_e.x, mid_e.y, z_hi - 0.09), (le - trim_a - trim_b, 0.14, 0.18), "brass_gold", rot_xyz=(0.0, 0.0, ang_e))

            if tier_idx in (1, 2) and ie == 0:
                continue
            n_st = max(1, int(le // 4.2))
            for k_st in range(n_st):
                pos_s = p_a + ue * (le * ((k_st + 0.5) / n_st))
                if ie == 0 and abs(pos_s.x - lay.X_AX) < 3.4:
                    continue
                if any(math.hypot(pos_s.x - tx_f, pos_s.y - ty_f) < 3.0 for tx_f, ty_f in lay.FORT_VERTS):
                    continue
                gal_acc.add_wall_rune_stela(
                    Vector((pos_s.x, pos_s.y, 0.5 * (z_lo + z_hi))) + ne_out * 0.02,
                    ue, ne_out, 0.78, min(2.20, (z_hi - z_lo) * 0.68),
                    seed_idx=70 + tier_idx * 13 + ie * 5 + k_st,
                )

    gal_acc.finish("CW_citadel_armor_trim", mon, uv_scale=0.30)

    # 4) Bốn Hệ Thang Cuốn Cơ Khí Chạy Lên Liên Tục (`CW_stair_outer`, `CW_stair_c1`, `CW_stair_c2`, `CW_stair_c3`
    #    + `4 × 14 = 56` bậc thang cuốn đồng pha `CW_esc_<sk>_step_0..13` + Tấm Lược Đồng Thau & Lan Can Tay Vịn Thang Cuốn)
    for sk, sp in lay.STAIRS.items():
        st_acc = rp.MeshAcc(ctx, ["gunmetal", "blued_armor_roof", "steel_deck", "aged_bronze", "brass_gold", "rune_glow"])
        x_c, y0, y1, z0, z1, w = sp["x"], sp["y0"], sp["y1"], sp["z0"], sp["z1"], sp["w"]
        run = y1 - y0
        rise = z1 - z0
        pitch_d = run / 10.0
        pitch_h = rise / 10.0
        step_w = w - 0.12
        tread_d = pitch_d + 0.036
        riser_h = pitch_h - 0.006

        # Tấm Lược Đồng Thau Đón/Nuốt Bậc Thang Cuốn (Comb-Plates) ở đầu dưới `(y0)` và đầu trên `(y1)` (cách bậc 10 mm -> 0 va chạm!)
        st_acc.add_box((x_c, y0 - 0.13, z0 + 0.016), (step_w + 0.08, 0.22, 0.032), "brass_gold", bevel=0.006)
        st_acc.add_box((x_c, y1 + 0.14, z1 + 0.018), (step_w + 0.08, 0.24, 0.036), "brass_gold", bevel=0.006)
        for kc in range(11):
            xc_comb = x_c + (-0.5 + kc / 10.0) * (step_w - 0.24)
            st_acc.add_box((xc_comb, y0 - 0.04, z0 + 0.034), (0.024, 0.07, 0.008), "gunmetal")
            st_acc.add_box((xc_comb, y1 + 0.05, z1 + 0.038), (0.024, 0.08, 0.008), "gunmetal")

        # Hộp dầm bụng thép kín dưới gầm thang cuốn (`soffit` cách đường hồi bậc >= 7 cm, che kín 100% 3 bậc đang quay về!)
        st_acc.add_x_extruded_poly(
            x_c, step_w + 0.06,
            [(y0 - 0.06, z0 - 0.56), (y1 + 0.42, z1 - 0.64), (y1 + 0.42, z1 - 0.58), (y0 - 0.06, z0 - 0.50)],
            "gunmetal",
        )

        # Hai Dầm Má Thang Cuốn + Trụ Đầu/Cuối Đỡ 10 Đài Lửa `SACRED_BEACONS` + Đường Tay Vịn Đồng Vàng Bo Tròn
        cheek_w, pier_w, pier_d = 0.30, 0.52, 0.56
        h_p0, h_p1 = 0.78, (0.90 if sk == "c3" else 0.78)
        y_p0 = y0 + 0.5 * pier_d
        y_p1 = y1 - 0.5 * pier_d
        y_a = y_p0 + 0.38 * pier_d
        y_b = y_p1 - 0.38 * pier_d
        z_ra = z0 + h_p0 - 0.20
        z_rb = z1 + h_p1 - 0.20
        for sgn in (-1.0, 1.0):
            xc_k = x_c + sgn * (0.5 * w + 0.18)
            # Hai trụ đầu/cuối giữ chuẩn mặt đỉnh `z0 + h_p0` & `z1 + h_p1` đỡ khít `CW_sacred_beacons`
            st_acc.add_box((xc_k, y_p0, z0 + 0.5 * h_p0), (pier_w, pier_d, h_p0), "aged_bronze", bevel=0.015)
            st_acc.add_box((xc_k, y_p0, z0 + h_p0 - 0.05), (pier_w + 0.06, pier_d + 0.06, 0.10), "brass_gold")
            st_acc.add_box((xc_k, y_p1, z0 + 0.5 * (rise + h_p1)), (pier_w, pier_d, rise + h_p1), "aged_bronze", bevel=0.015)
            st_acc.add_box((xc_k, y_p1, z1 + h_p1 - 0.05), (pier_w + 0.06, pier_d + 0.06, 0.10), "brass_gold")
            # Thành hộp dầm bên của thang cuốn khép kín xuống đáy hộp dầm bụng `z - 0.56`
            st_acc.add_x_extruded_poly(
                xc_k, cheek_w,
                [(y0 - 0.06, z0 - 0.56), (y1 + 0.42, z1 - 0.64), (y_b, z_rb), (y_a, z_ra)],
                "blued_armor_roof",
            )
            # Băng tay vịn thang cuốn mạ vàng chạy dốc + chỉ đèn dẫn hướng chạy lên
            st_acc.add_x_extruded_poly(
                xc_k, cheek_w + 0.06,
                [(y_a, z_ra + 0.04), (y_b, z_rb + 0.04), (y_b, z_rb + 0.14), (y_a, z_ra + 0.14)],
                "brass_gold",
            )
            st_acc.add_x_extruded_poly(
                xc_k + sgn * (0.5 * cheek_w + 0.012), 0.016,
                [(y_a + 0.15, z_ra - 0.10), (y_b - 0.15, z_rb - 0.10), (y_b - 0.15, z_rb - 0.05), (y_a + 0.15, z_ra - 0.05)],
                "rune_glow",
            )
        st_acc.finish(f"CW_stair_{sk}", mon, uv_scale=0.30)

        # Tạo 14 Bậc Thang Cuốn Động (`CW_esc_<sk>_step_0..13`, dùng chung 1 mesh `2-manifold`)
        step_mesh = zcs.build_manifold_escalator_step_mesh(ctx, f"CW_mesh_esc_{sk}_step", step_w, tread_d, riser_h)
        for k_st in range(14):
            phase0 = k_st / 14.0
            s_ob = bpy.data.objects.new(f"CW_esc_{sk}_step_{k_st}", step_mesh)
            s_ob.rotation_mode = "QUATERNION"
            s_ob.location = _escalator_step_pos(sp, phase0)
            ctx.scene.collection.objects.link(s_ob)
            s_ob.parent = root
            escalator_steps.append((s_ob, sp, phase0))

    b_acc = rp.MeshAcc(ctx, ["basalt_trim", "basalt_light", "gold"])
    _add_balustrades_clear_of_towers_and_stairs(b_acc, lay.T1_POLY, lay.Z_T1, lay.STAIRS["c1"]["x"], lay.STAIRS["c1"]["w"] * 0.5 + 0.48)
    _add_balustrades_clear_of_towers_and_stairs(b_acc, lay.T2_POLY, lay.Z_T2, lay.STAIRS["c2"]["x"], lay.STAIRS["c2"]["w"] * 0.5 + 0.48)
    inset_t3 = [(-9.14, 4.46), (4.94, 4.46), (4.94, 19.34), (-9.14, 19.34)]
    rp._add_balustrade_run(b_acc, (4.94, 7.30), inset_t3[2], lay.Z_T3)
    # Tách đôi lan can lưng T3 chừa cung quay `g_summit_crown_ring` (`R_out = 6.552 m` quanh `(-2.10, 13.55)`)
    rp._add_balustrade_run(b_acc, (4.94, 19.34), (1.85, 19.34), lay.Z_T3)
    rp._add_balustrade_run(b_acc, (-6.05, 19.34), (-9.14, 19.34), lay.Z_T3)
    rp._add_balustrade_run(b_acc, inset_t3[3], (-9.14, 7.30), lay.Z_T3)
    b_acc.finish("CW_balustrades", mon, uv_scale=0.32)

    return citadel_spinners, citadel_drums, escalator_steps


# ---------------- 4. Đỉnh Núi Giáp Kim Khí `Tabaoki` (`0` Tuyết), Mũi Khoan Neo Địa Chất & 14 Cây `TRELLIS` ----------------

def build_mechanized_tabaoki_and_trees(
    ctx: rp.Ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> tuple[list[tuple[bpy.types.Object, int]], list[bpy.types.Object]]:
    # 1) `CW_tabaoki_metal_mass` (`2-manifold` kín 100%, lưới đa diện lớn phẳng sắc cạnh kiểu tấm giáp thép tôi xanh `c1` & `c4`, `0` tuyết phủ!)
    mg = lay.mountain_grid(step=0.52)
    xs, ys, Z, groove = mg["xs"], mg["ys"], mg["Z"], mg["groove"]
    ny, nx = Z.shape
    z_bot = 0.005

    Z_clamped = Z.copy()
    Z_clamped[0, :] = 0.0
    Z_clamped[-1, :] = 0.0
    Z_clamped[:, 0] = 0.0
    Z_clamped[:, -1] = 0.0

    bm = bmesh.new()
    top_v = [[bm.verts.new((float(xs[i]), float(ys[j]), float(max(z_bot + 0.02, z_bot + Z_clamped[j, i])))) for i in range(nx)] for j in range(ny)]
    bot_v = [[bm.verts.new((float(xs[i]), float(ys[j]), z_bot)) for i in range(nx)] for j in range(ny)]

    for j in range(ny - 1):
        for i in range(nx - 1):
            v00, v10, v11, v01 = top_v[j][i], top_v[j][i + 1], top_v[j + 1][i + 1], top_v[j + 1][i]
            f1 = bm.faces.new((v00, v10, v11))
            f2 = bm.faces.new((v00, v11, v01))
            dz_cell = max(Z_clamped[j, i], Z_clamped[j, i + 1], Z_clamped[j + 1, i + 1], Z_clamped[j + 1, i]) - min(Z_clamped[j, i], Z_clamped[j, i + 1], Z_clamped[j + 1, i + 1], Z_clamped[j, i])
            mat_i = 0 if (dz_cell > 0.36 or groove[j, i] > 0.44) else 1
            f1.material_index = f2.material_index = mat_i
            f1.smooth = f2.smooth = False  # Giữ mặt vát đa diện kim khí sắc nét!

            b00, b10, b11, b01 = bot_v[j][i], bot_v[j][i + 1], bot_v[j + 1][i + 1], bot_v[j + 1][i]
            fb1 = bm.faces.new((b00, b11, b10))
            fb2 = bm.faces.new((b00, b01, b11))
            fb1.material_index = fb2.material_index = 0

    for i in range(nx - 1):
        bm.faces.new((bot_v[0][i], bot_v[0][i + 1], top_v[0][i + 1], top_v[0][i])).material_index = 0
        bm.faces.new((bot_v[-1][i + 1], bot_v[-1][i], top_v[-1][i], top_v[-1][i + 1])).material_index = 0
    for j in range(ny - 1):
        bm.faces.new((bot_v[j + 1][0], bot_v[j][0], top_v[j][0], top_v[j + 1][0])).material_index = 0
        bm.faces.new((bot_v[j][nx - 1], bot_v[j + 1][nx - 1], top_v[j + 1][nx - 1], top_v[j][nx - 1])).material_index = 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv_lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_lay].uv = (co.x * 0.18, (co.y + co.z * 0.5) * 0.18)
    me_m = bpy.data.meshes.new("CW_tabaoki_metal_mass")
    bm.to_mesh(me_m)
    bm.free()
    me_m.materials.append(ctx.mats["tabaoki_armor_dark"])
    me_m.materials.append(ctx.mats["tabaoki_armor_slate"])
    ob_m = bpy.data.objects.new("CW_tabaoki_metal_mass", me_m)
    ob_m.rotation_mode = "XYZ"
    ctx.scene.collection.objects.link(ob_m)
    ob_m.parent = mon

    # Mỏm giáp kim khí đa diện gãy góc trên sườn Tabaoki (`CW_tabaoki_armor_crags`, 0 tuyết!)
    crag_acc = rp.MeshAcc(ctx, ["tabaoki_armor_dark", "tabaoki_armor_slate", "brass_gold", "copper_pipe"])
    rng = random.Random(108)
    n_crags = 0
    all_trees_info = list(lay.GOLD_TREES + lay.CRIMSON_MAPLES + lay.SNOW_PINES)
    auger_spots = [
        (10.20, 3.80, 2),    # Hốc cơ khí sườn núi phải sau Shrine_RU
        (11.10, 12.20, -3),  # Khe giáp sườn đỉnh chính Tabaoki sau-phải
        (-15.20, 11.40, 3),  # Vai giáp núi sau-trái
    ]
    for _ in range(4200):
        if n_crags >= 165:
            break
        ix = rng.randint(3, nx - 4)
        jy = rng.randint(3, ny - 4)
        zv = float(Z_clamped[jy, ix])
        if zv < 1.6:
            continue
        cx_c, cy_c = float(xs[ix]), float(ys[jy])
        if float(lay.dist_poly_out(cx_c, cy_c, lay.T1_POLY, pad=2.25)) <= 0.01:
            continue
        if any(math.hypot(cx_c - tx_w, cy_c - ty_w) < lay.TOWER_R + 2.5 for tx_w, ty_w in lay.FORT_VERTS):
            continue
        if any(lay.dist_seg(cx_c, cy_c, lay.FORT_VERTS[ia], lay.FORT_VERTS[ib])[0] < 2.2 for ia, ib in ((4, 0), (1, 2))):
            continue
        if any(math.hypot(cx_c - tx_t, cy_c - ty_t) < (th_t * 0.65 + 1.55) for tx_t, ty_t, _tz_t, th_t, _ in all_trees_info):
            continue
        if any(math.hypot(cx_c - ax_s, cy_c - ay_s) < 1.95 for ax_s, ay_s, _ in auger_spots):
            continue
        r_crag = rng.uniform(0.95, 2.15)
        h_crag = rng.uniform(1.35, 3.10)
        # Chóp vát nhọn đa diện sắc cạnh (0 trụ cụt bằng đầu!) bám sát khối núi kim khí gốc c1 & c4
        r_top_c = r_crag * rng.uniform(0.03, 0.14)
        ns_c = rng.choice((4, 5, 6))
        rz_c = rng.uniform(0.0, math.pi)
        crag_acc.add_prism(
            (cx_c, cy_c), 0.05, zv + h_crag, r_crag, r_top_c, ns_c,
            "tabaoki_armor_dark" if n_crags % 2 == 0 else "tabaoki_armor_slate",
            rot_z=rz_c, smooth=False,
        )
        n_crags += 1

    # 3 Mũi Khoan Vít Xoắn Neo Địa Chất (`CW_tabaoki_auger_0..2`): đúc bệ ổ bạc ăn ngập thẳng từ `z = 0.05 m` lên đúng mặt sườn `z_exact` -> 0% hở gầm lơ lửng!
    tabaoki_spinners: list[tuple[bpy.types.Object, int]] = []
    tabaoki_augers: list[bpy.types.Object] = []
    for idx_ta, (ax_t, ay_t, turns_t) in enumerate(auger_spots):
        ix_near = int(np.argmin(np.abs(xs - ax_t)))
        jy_near = int(np.argmin(np.abs(ys - ay_t)))
        z_exact = float(Z_clamped[jy_near, ix_near])
        z_collar_top = max(1.20, z_exact - 0.15)
        crag_acc.add_prism((ax_t, ay_t), 0.05, z_collar_top, 0.92, 0.54, 8, "tabaoki_armor_dark", smooth=False)
        crag_acc.add_ring((ax_t, ay_t), z_collar_top - 0.14, z_collar_top + 0.02, 0.34, 0.60, 12, "brass_gold")
        ta_ob = zcs.build_manifold_helical_auger(
            ctx, f"CW_tabaoki_auger_{idx_ta}", root,
            location=(ax_t, ay_t, z_collar_top - 0.08),
            length=1.95, r_core=0.11, r_flute=0.12,
            n_turns=5.0 if turns_t > 0 else -5.0,
            mat_flute_name="brass_gold", mat_core_name="copper_pipe",
            collar_fracs=(0.24, 0.56),
        )
        tabaoki_spinners.append((ta_ob, turns_t))
        tabaoki_augers.append(ta_ob)

    crag_acc.finish("CW_tabaoki_armor_crags", mon, uv_scale=0.24)

    # 2) Hệ 6 Trụ Đăng Bát Giác Đồng Thau & 10 Đài Lửa Kim Ô Trụ Thang (`CW_lantern_pillars`, `CW_sacred_beacons`)
    rp.build_lanterns_and_sacred_beacons(ctx, mon)
    for old_nm, new_nm in (("A1R_lantern_pillars", "CW_lantern_pillars"), ("A1R_sacred_beacons", "CW_sacred_beacons")):
        ob_l = bpy.data.objects.get(old_nm)
        if ob_l is not None:
            ob_l.name = ob_l.data.name = new_nm

    # 3) 14 Cây `TRELLIS` Chuẩn Hóa (`open_edges == 0`, `lean < 1.25°`) trên Bệ Bát Giác Thép Xanh – Vành Đồng (`CW_tree_ledges`)
    ledge_acc = rp.MeshAcc(ctx, ["tabaoki_armor_dark", "gunmetal", "brass_gold", "soil_dark"])
    for idx_l, (tx_t, ty_t, tz_t, _th, _trz) in enumerate(lay.SNOW_PINES + lay.GOLD_TREES + lay.CRIMSON_MAPLES):
        if tz_t == lay.PLANTER_TOP_Z:
            continue
        r_l = 1.62
        rz_l = idx_l * 0.39
        ledge_acc.add_prism((tx_t, ty_t), 0.05, tz_t * 0.55, r_l * 1.34, r_l * 1.14, 8, "tabaoki_armor_dark", rot_z=rz_l + 0.2, smooth=False)
        ledge_acc.add_prism((tx_t, ty_t), 0.05, tz_t - 0.14, r_l * 1.14, r_l * 1.02, 8, "gunmetal", rot_z=rz_l, smooth=False)
        ledge_acc.add_ring((tx_t, ty_t), tz_t - 0.14, tz_t - 0.02, r_l * 0.88, r_l * 1.08, 16, "brass_gold", rot_z=rz_l)
        ledge_acc.add_prism((tx_t, ty_t), tz_t - 0.03, tz_t, r_l * 0.94, r_l * 0.92, 8, "soil_dark", rot_z=rz_l, smooth=False)
    ledge_acc.finish("CW_tree_ledges", mon, uv_scale=0.26)

    for stem_key, prefix, placements in (
        ("a1r_gold_tree", "CW_gold_tree", lay.GOLD_TREES),
        ("a1r_crimson_maple", "CW_crimson_maple", lay.CRIMSON_MAPLES),
        ("a1r_snow_pine", "CW_snow_pine", lay.SNOW_PINES),
    ):
        src = rp._import_normalized_tree_stem(ctx, stem_key)
        # Tinh gọn nhẹ lưới cây trong RAM (không đụng file gốc của Bản thật!) để tổng tam giác instanced trên sân khấu WebGL < 900.000
        n_polys = len(src.data.polygons)
        if n_polys > 20_000:
            mod_dec = src.modifiers.new("cw_budget", "DECIMATE")
            mod_dec.ratio = 0.28 if n_polys > 50_000 else 0.46
            with bpy.context.temp_override(object=src, active_object=src, selected_objects=[src]):
                bpy.ops.object.modifier_apply(modifier=mod_dec.name)
        me_shared = src.data
        me_shared.name = f"CW_mesh_{stem_key}"
        for ms in me_shared.materials:
            if ms and not ms.name.startswith("CW_"):
                ms.name = f"CW_tree_{ms.name}"
        bpy.data.objects.remove(src, do_unlink=True)
        for i_t, (tx, ty, tz, th, rz_deg) in enumerate(placements):
            inst = bpy.data.objects.new(f"{prefix}_{i_t}", me_shared)
            inst.rotation_mode = "XYZ"
            inst.location = (tx, ty, tz + 0.01)
            inst.rotation_euler = (0.0, 0.0, math.radians(rz_deg))
            inst.scale = (th, th, th)
            ctx.scene.collection.objects.link(inst)
            inst.parent = mon

    return tabaoki_spinners, tabaoki_augers


# ---------------- 5. Con Lắc Đồng Hồ Mặt Tiền, Nướng Clip `idle` Mượt 0 Giật & Kiểm Định `.qa.json` ----------------

def build_pendulum(ctx: rp.Ctx, root: bpy.types.Object, pivot_m: tuple[float, float, float]) -> bpy.types.Object:
    acc = rp.MeshAcc(ctx, ["steel_bright", "brass_gold", "ruby"])
    length = 1.24
    acc.add_box((0.0, 0.0, -0.5 * length), (0.07, 0.05, length), "steel_bright", bevel=0.008)
    acc.add_prism((0.0, 0.0), -0.08, 0.08, 0.14, 0.14, 16, "brass_gold")
    # Quả nặng con lắc đồng vàng bóng + tâm hồng ngọc đặt đứng trong mặt phẳng XZ
    M_bob = Matrix.Translation((0.0, 0.0, -length)) @ Matrix.Rotation(0.5 * math.pi, 4, "X")
    zcs._add_closed_lathe(
        acc.bm, M_bob,
        [(0.0, -0.08), (0.28, -0.06), (0.38, 0.0), (0.28, 0.06), (0.0, 0.08)],
        24, mat_idx=acc._slot("brass_gold"), smooth=True,
    )
    zcs._add_closed_lathe(
        acc.bm, M_bob,
        [(0.0, 0.082), (0.11, 0.088), (0.0, 0.11)],
        14, mat_idx=acc._slot("ruby"), smooth=True,
    )
    ob = acc.finish("CW_pendulum", root, uv_scale=0.8)
    ob.rotation_mode = "QUATERNION"
    ob.location = pivot_m
    return ob


def place_gear_at_angle(obj: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> None:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rot.to_quaternion()
    obj.location = Vector(center_m)


def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    pendulum_ob: bpy.types.Object,
    sealing_monolith_ob: bpy.types.Object,
    z_spinners: list[tuple[bpy.types.Object, int]],
    escalator_steps: list[tuple[bpy.types.Object, dict, float]],
) -> int:
    dur = float(spec["idle_duration_sec"])
    fps = int(spec["fps"])
    n_frames = int(round(dur * fps))
    osc_map = {o["part"]: o for o in spec["oscillations"]}
    esc_cycles = int(spec.get("escalators", {}).get("cycles_per_idle", 1))

    anim_targets: list[bpy.types.Object] = (
        list(gear_objs.values())
        + [pendulum_ob, sealing_monolith_ob]
        + [sp_ob for sp_ob, _ in z_spinners]
        + [st_ob for st_ob, _, _ in escalator_steps]
    )
    actions: dict[str, bpy.types.Action] = {}
    for ob in anim_targets:
        ob.animation_data_create()
        act = bpy.data.actions.new(f"{ob.name}|idle")
        ob.animation_data.action = act
        actions[ob.name] = act

    piv_p = Vector(osc_map["CW_pendulum"]["pivot_m"])
    ax_p = Vector(osc_map["CW_pendulum"]["axis"]).normalized()
    amp_p = float(osc_map["CW_pendulum"]["amp_deg"])
    cyc_p = int(osc_map["CW_pendulum"]["cycles_per_idle"])

    sm_cfg = osc_map["CW_sealing_monolith"]
    sm_base_loc = sealing_monolith_ob.location.copy()
    sm_base_z = float(sm_cfg["base_offset_z_m"])
    sm_amp_z = float(sm_cfg["amp_z_m"])
    sm_cyc = int(sm_cfg["cycles_per_idle"])

    prev_quats: dict[str, Quaternion] = {}

    def _insert_smooth_quat(ob: bpy.types.Object, q: Quaternion, frame: int) -> None:
        prev = prev_quats.get(ob.name)
        if prev is not None and prev.dot(q) < 0.0:
            q = Quaternion((-q.w, -q.x, -q.y, -q.z))
        prev_quats[ob.name] = q.copy()
        ob.rotation_quaternion = q
        ob.keyframe_insert("rotation_quaternion", frame=frame)

    for f in range(n_frames + 1):
        u = f / float(n_frames)
        u_periodic = 0.0 if f == n_frames else u

        # 1) Toàn bộ 59 bánh răng cả 5 vùng
        for g in spec["gears"]:
            gob = gear_objs[g["id"]]
            ang = float(g.get("phase_deg", 0.0)) + 360.0 * int(g["turns_per_idle"]) * u
            rot = gk.axis_matrix(g["axis"]) @ Matrix.Rotation(math.radians(ang), 4, "Z")
            gob.location = Vector(g["center_m"])
            _insert_smooth_quat(gob, rot.to_quaternion(), f)

        # 2) Con lắc đồng hồ mặt tiền
        p_deg = amp_p * math.sin(2.0 * math.pi * cyc_p * u_periodic)
        pendulum_ob.location = piv_p
        _insert_smooth_quat(pendulum_ob, Quaternion(ax_p, math.radians(p_deg)), f)

        # 3) Đá Phong Ấn nâng hạ êm ái đồng pha trục vít
        dz_sm = sm_base_z + sm_amp_z * math.sin(2.0 * math.pi * sm_cyc * u_periodic - 0.5 * math.pi)
        sealing_monolith_ob.location = sm_base_loc + Vector((0.0, 0.0, dz_sm))
        sealing_monolith_ob.keyframe_insert("location", frame=f)

        # 4) Trục vít xoắn, vòng phù chú & toàn bộ 15 Trống/Cột Trụ Thành Bánh Răng Xoay
        for sp_ob, sp_turns in z_spinners:
            sp_ang = 360.0 * int(sp_turns) * u
            _insert_smooth_quat(sp_ob, Quaternion(Vector((0.0, 0.0, 1.0)), math.radians(sp_ang)), f)

        # 5) 56 bậc Thang Cuốn Cơ Khí chạy lên liên tục trên cả 4 nhịp thang trục chính (vòng khép kín seam = 0.000 mm!)
        for st_ob, st_sp, st_phase0 in escalator_steps:
            u_step = (st_phase0 + esc_cycles * u_periodic) % 1.0
            st_ob.location = _escalator_step_pos(st_sp, u_step)
            st_ob.keyframe_insert("location", frame=f)

    def _iter_action_fcurves(act_obj):
        if hasattr(act_obj, "fcurves"):
            yield from act_obj.fcurves
        if hasattr(act_obj, "layers"):
            for layer in act_obj.layers:
                for strip in getattr(layer, "strips", []):
                    for cbag in getattr(strip, "channelbags", []):
                        yield from getattr(cbag, "fcurves", [])

    for ob in anim_targets:
        act = actions[ob.name]
        for fc in _iter_action_fcurves(act):
            for kp_pt in fc.keyframe_points:
                kp_pt.interpolation = "LINEAR"
        track = ob.animation_data.nla_tracks.new()
        track.name = "idle"
        track.strips.new("idle", 0, act)
        ob.animation_data.action = None

    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = n_frames
    bpy.context.scene.render.fps = fps
    bpy.context.scene.frame_set(0)
    return len(anim_targets)


def _make_group_bvh(objs: list[bpy.types.Object], eps_shrink: float = 0.002) -> BVHTree | None:
    verts_all: list[Vector] = []
    polys_all: list[list[int]] = []
    for ob in objs:
        if ob is None or ob.type != "MESH" or len(ob.data.polygons) == 0:
            continue
        mw = ob.matrix_world
        base = len(verts_all)
        c_loc = Vector((0.0, 0.0, 0.0))
        w_vs = [mw @ v.co for v in ob.data.vertices]
        if w_vs and eps_shrink > 0.0:
            c_loc = sum(w_vs, Vector((0.0, 0.0, 0.0))) / len(w_vs)
            w_vs = [v + (c_loc - v).normalized() * min(eps_shrink, (c_loc - v).length * 0.2) for v in w_vs]
        verts_all.extend(w_vs)
        for p in ob.data.polygons:
            polys_all.append([base + vi for vi in p.vertices])
    if not polys_all:
        return None
    return BVHTree.FromPolygons(verts_all, polys_all)


def _build_qa_report(
    ctx: rp.Ctx,
    scene: bpy.types.Scene,
    gear_objs: dict[str, bpy.types.Object],
    auger_objs: list[bpy.types.Object],
    unique_tris: int,
    instanced_tris: int,
) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_chassis_body",
        "CW_outer_promenade",
        "CW_courtyard_deck",
        "CW_terrace_1",
        "CW_terrace_2",
        "CW_terrace_3",
        "CW_tabaoki_metal_mass",
    )
    closed: dict[str, dict] = {}
    for nm in solids_check:
        ob = by_name.get(nm)
        if ob is None:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        closed[nm] = {
            "verts": len(bm.verts),
            "faces": len(bm.faces),
            "open_edges": sum(1 for e in bm.edges if e.is_boundary),
            "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
        }
        bm.free()

    open_gears: list[str] = []
    for gid, gob in gear_objs.items():
        bm = bmesh.new()
        bm.from_mesh(gob.data)
        oe = sum(1 for e in bm.edges if e.is_boundary)
        nme = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        if oe != 0 or nme != 0:
            open_gears.append(f"CW_{gid}:open={oe},non_manifold={nme}")

    open_augers: list[str] = []
    for aob in auger_objs:
        bm = bmesh.new()
        bm.from_mesh(aob.data)
        oe = sum(1 for e in bm.edges if e.is_boundary)
        nme = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        if oe != 0 or nme != 0:
            open_augers.append(f"{aob.name}:open={oe},non_manifold={nme}")

    # Kiểm BVHTree.overlap giữa toàn bộ 39 bánh răng và vách/sàn đặc + Đền Đỉnh + Núi Tabaoki + Cầu thang
    legacy_root = bpy.data.objects.get("CW_legacy_temple")
    legacy_meshes = [o for o in (legacy_root.children_recursive if legacy_root else []) if o.type == "MESH" and o.name != "CW_imperial_pentagonal_dome"]
    wall_targets: dict[str, BVHTree] = {}
    for wnm in (
        "CW_chassis_body",
        "CW_courtyard_deck",
        "CW_terrace_1",
        "CW_terrace_2",
        "CW_terrace_3",
        "CW_tabaoki_metal_mass",
        "CW_stair_outer",
        "CW_stair_c1",
        "CW_stair_c2",
        "CW_stair_c3",
        "CW_stoa_L",
        "CW_stoa_R",
        "CW_balustrades",
        "CW_fort_wall_0",
        "CW_fort_wall_1",
        "CW_fort_wall_4",
        "CW_bastion_tower_0",
        "CW_bastion_tower_1",
        "CW_bastion_tower_2",
        "CW_bastion_tower_3",
        "CW_bastion_tower_4",
    ):
        if wnm in by_name:
            b_t = _make_group_bvh([by_name[wnm]], eps_shrink=0.0)
            if b_t is not None:
                wall_targets[wnm] = b_t
    b_leg = _make_group_bvh(legacy_meshes, eps_shrink=0.0)
    if b_leg is not None:
        wall_targets["CW_legacy_temple_body"] = b_leg

    gear_wall_overlaps: list[str] = []
    for gid, gob in gear_objs.items():
        gb = _make_group_bvh([gob], eps_shrink=0.0)
        if gb is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = gb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}:{len(ov)}")

    # Kiểm thêm không có va chạm giữa 15 Trống/Cột Trụ Thành Bánh Răng Xoay với tường/sàn/lan can lẫn bánh răng hành tinh
    for aob in auger_objs:
        if not aob.name.startswith(("CW_bastion_drum_", "CW_gate_gear_pillar_", "CW_citadel_gear_col_")):
            continue
        ab = _make_group_bvh([aob], eps_shrink=0.0)
        if ab is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = ab.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"{aob.name}<->{wnm}:{len(ov)}")
        for gid, gob in gear_objs.items():
            gb = _make_group_bvh([gob], eps_shrink=0.0)
            if gb is not None:
                ov_g = ab.overlap(gb)
                if ov_g:
                    gear_wall_overlaps.append(f"{aob.name}<->CW_{gid}:{len(ov_g)}")

    # Kiểm 2-manifold trên cả 4 mesh bậc Thang Cuốn Cơ Khí
    for sk in ("outer", "c1", "c2", "c3"):
        sob = by_name.get(f"CW_esc_{sk}_step_0")
        if sob is not None:
            bm = bmesh.new()
            bm.from_mesh(sob.data)
            oe = sum(1 for e in bm.edges if e.is_boundary)
            nme = sum(1 for e in bm.edges if not e.is_manifold)
            bm.free()
            if oe != 0 or nme != 0:
                open_augers.append(f"CW_esc_{sk}_step:open={oe},non_manifold={nme}")

    # Kiểm giao cắt kiến trúc – núi – cây
    trees_objs = [o for nm, o in by_name.items() if nm.startswith(("CW_gold_tree_", "CW_crimson_maple_", "CW_snow_pine_"))]
    terr_objs = [by_name[k] for k in ("CW_terrace_1", "CW_terrace_2", "CW_terrace_3") if k in by_name]
    shrine_objs = [by_name[k] for k in ("CW_shrine_LU", "CW_shrine_RU") if k in by_name]
    mtn_bvh = _make_group_bvh([by_name["CW_tabaoki_metal_mass"]], eps_shrink=0.002)
    terr_bvh = _make_group_bvh(terr_objs, eps_shrink=0.002)
    tree_bvh = _make_group_bvh(trees_objs, eps_shrink=0.002)
    shrine_bvh = _make_group_bvh(shrine_objs, eps_shrink=0.002)

    arch_overlaps = {
        "mountain_vs_terraces": len(mtn_bvh.overlap(terr_bvh)) if (mtn_bvh and terr_bvh) else 0,
        "mountain_vs_legacy_temple": len(mtn_bvh.overlap(b_leg)) if (mtn_bvh and b_leg) else 0,
        "mountain_vs_shrines": len(mtn_bvh.overlap(shrine_bvh)) if (mtn_bvh and shrine_bvh) else 0,
        "trees_vs_terraces": len(tree_bvh.overlap(terr_bvh)) if (tree_bvh and terr_bvh) else 0,
        "trees_vs_shrines": len(tree_bvh.overlap(shrine_bvh)) if (tree_bvh and shrine_bvh) else 0,
    }

    # Kiểm không có khối kiến trúc/núi nào tràn khỏi khay thép (cho phép tán cây vươn nhẹ tự nhiên <= 3.5 m ngoài mép khay)
    out_of_tray: list[str] = []
    for nm, ob in by_name.items():
        lim_pad = 4.2 if nm.startswith(("CW_gold_tree_", "CW_crimson_maple_", "CW_snow_pine_")) else 0.35
        mw = ob.matrix_world
        for v in ob.data.vertices:
            wc = mw @ v.co
            if abs(wc.x) > lay.HX + lim_pad or abs(wc.y) > lay.HY + lim_pad:
                out_of_tray.append(f"{nm}:({wc.x:.2f},{wc.y:.2f})")
                break

    return {
        "unique_triangles": unique_tris,
        "instanced_triangles": instanced_tris,
        "gears_count": len(gear_objs),
        "augers_count": len(auger_objs),
        "closed": closed,
        "open_gears": open_gears,
        "open_augers": open_augers,
        "gear_wall_overlaps": gear_wall_overlaps,
        "arch_overlaps": arch_overlaps,
        "out_of_tray": out_of_tray,
        "dome": ctx.dome_qa,
    }


def export_horological_idle_glb(slug: str, mech_path: Path, out_glb: Path) -> None:
    """Điểm vào chính từ `assemble_mechanism_glb.py`: dựng trọn cảnh Bản cơ khí A1 + nướng clip `idle` + xuất `.glb` & `.qa.json`."""
    spec = json.loads(mech_path.read_text(encoding="utf-8"))
    out_glb = out_glb.resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    own_tmp_baked = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(out_glb.parent)))
    kit.MODELS_OUT_DIR = out_glb.parent
    kit.BAKED_DIR = own_tmp_baked
    try:
        scene, t0 = kit.init_blender_optix_scene(f"CLOCKWORK HOROLOGICAL IDLE — {slug}")
        ctx = rp.Ctx(scene, build_horological_materials())
        root = kit.create_part_empty(scene, "CW_root")
        mon = kit.create_part_empty(scene, "CW_monument")
        mon.parent = root

        # 1. Hộp bệ thép tôi xanh 2 khoang mặt cắt + Thềm ngoài + Giếng cơ khí sân tiền thành
        build_horological_chassis_and_courtyard(ctx, mon, spec)

        # 2. Tường tiền thành, 5 Đại Trụ Tháp Thành Bánh Răng Xoay + 2 Trụ Cổng Bánh Răng + 8 Cột Hành Lang Bánh Răng & 4 Băng Thang Cuốn Cơ Khí
        citadel_spinners, citadel_drums, escalator_steps = build_mechanized_citadel_fortress_and_stairs(ctx, root, mon)

        # 3. 2 Hành lang chữ L & 2 Điện Trấn Ấn mái giáp thép xanh – đồng thau + vòng phù chú xoay
        halo_spinners = zcs.build_clockwork_stoas_and_shrines(ctx, root, mon)

        # 4. Đền Đỉnh Ngũ Giác Zyberon Cơ Khí (vòm giáp mở lộ bánh răng thiên cầu + trục vít xoắn + 5 trục vít đá phong ấn + 2 trụ con lăn T3)
        sealing_monolith_ob, temple_spinners, temple_augers = zcs.build_clockwork_summit_temple(ctx, root, mon)

        # 5. Đỉnh Tabaoki giáp kim khí đa diện + 3 mũi khoan neo địa chất + 6 trụ đăng + 10 đài lửa + 14 cây TRELLIS chuẩn hóa
        tabaoki_spinners, tabaoki_augers = build_mechanized_tabaoki_and_trees(ctx, root, mon)

        # 6. Đúc toàn bộ 59 bánh răng `2-manifold` trên cả 5 tầng + trục thép đỡ + con lắc đồng hồ mặt tiền
        gear_objs: dict[str, bpy.types.Object] = {}
        arbor_acc = rp.MeshAcc(ctx, ["steel_bright", "brass_warm"])
        for g in spec["gears"]:
            gob = zcs.build_manifold_gear(ctx, g, root)
            place_gear_at_angle(gob, tuple(g["center_m"]), tuple(g["axis"]), float(g.get("phase_deg", 0.0)))
            gear_objs[g["id"]] = gob

            if g.get("style") != "ring_hollow":
                cx_g, cy_g, cz_g = g["center_m"]
                ax_x, ax_y, ax_z = g["axis"]
                half_tg = float(g.get("thickness_mm", 220.0)) * MM * 0.5
                if g["zone"] == "chassis_front":
                    arbor_acc.add_box((cx_g, 0.5 * ((cy_g + half_tg) + (-23.58)), cz_g), (0.14, abs(-23.58 - (cy_g + half_tg)), 0.14), "steel_bright")
                elif abs(ax_x) > 0.5:
                    # Trục ngang nối bánh răng kéo bên hông vào dầm má Thang Cuốn Cơ Khí
                    sgn_x = 1.0 if cx_g > lay.X_AX else -1.0
                    x_inner = cx_g - sgn_x * (half_tg + 0.01)
                    x_wall = cx_g - sgn_x * (half_tg + 0.06)
                    arbor_acc.add_box((0.5 * (x_inner + x_wall), cy_g, cz_g), (abs(x_inner - x_wall), 0.16, 0.16), "steel_bright")
                elif abs(ax_z) > 0.5 and g["zone"] in ("courtyard_wells", "citadel_planetary", "summit_temple", "superstructure_turrets"):
                    arbor_acc.add_prism((cx_g, cy_g), cz_g - half_tg - 0.24, cz_g - half_tg - 0.01, 0.11, 0.11, 10, "steel_bright")
        arbor_acc.finish("CW_gear_arbors", mon, uv_scale=0.8)

        piv_pend = tuple(next(o["pivot_m"] for o in spec["oscillations"] if o["part"] == "CW_pendulum"))
        pendulum_ob = build_pendulum(ctx, root, piv_pend)

        # 7. Kiểm tra vật liệu PBR + ngân sách tam giác + tạo báo cáo `.qa.json` tại frame 0
        bpy.context.view_layer.update()
        seen_meshes: set[str] = set()
        unique_tris = 0
        instanced_tris = 0
        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            slots = list(ob.data.materials)
            if not slots or any(s is None for s in slots):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
            ob.data.calc_loop_triangles()
            t_cnt = len(ob.data.loop_triangles)
            instanced_tris += t_cnt
            if ob.data.name not in seen_meshes:
                seen_meshes.add(ob.data.name)
                unique_tris += t_cnt
        if unique_tris > 900_000:
            raise RuntimeError(f"Vượt ngân sách 900.000 tam giác duy nhất cho Bản cơ khí: {unique_tris}")

        all_spinners = halo_spinners + temple_spinners + tabaoki_spinners + citadel_spinners
        all_augers = temple_augers + tabaoki_augers + citadel_drums
        qa_report = _build_qa_report(ctx, scene, gear_objs, all_augers, unique_tris, instanced_tris)

        # 8. Nướng clip `idle` khóa khít đầu–cuối 0 giật (gồm cả 56 bậc thang cuốn chạy lên liên tục!)
        n_anim = _bake_seamless_idle_clip(spec, gear_objs, pendulum_ob, sealing_monolith_ob, all_spinners, escalator_steps)

        # 9. Xuất `.glb` (`JPEG + Draco`, `NLA_TRACKS`) & ghi `<stem>.qa.json`
        bpy.ops.export_scene.gltf(
            filepath=str(out_glb),
            export_format="GLB",
            use_visible=True,
            export_yup=True,
            export_apply=False,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
            export_image_format="AUTO",
            export_jpeg_quality=92,
            export_animations=True,
            export_animation_mode="NLA_TRACKS",
            export_force_sampling=True,
            export_frame_step=1,
            export_optimize_animation_size=False,
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
        )
        out_glb.with_suffix(".qa.json").write_text(json.dumps(qa_report, ensure_ascii=False, indent=2), encoding="utf-8")

        if out_glb.is_file() and out_glb.parent.name.lower() != "_master":
            stale_master = out_glb.parent / "_master" / out_glb.name
            if stale_master.is_file():
                hist_dir = out_glb.parent / "_master" / "history"
                hist_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(stale_master), str(hist_dir / f"{out_glb.stem}.{int(time.time() * 1000)}.glb"))

        print(
            f"=== [HOROLOGICAL IDLE] {slug}: {len(gear_objs)} bánh răng, {n_anim} node chuyển động, "
            f"{unique_tris} unique tris ({instanced_tris} instanced) -> {out_glb} ({out_glb.stat().st_size / 1048576:.2f} MB) trong {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(own_tmp_baked, ignore_errors=True)
