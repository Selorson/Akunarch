"""Bộ phận kiến trúc & cơ khí riêng cho Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge
(E7 `singularity-stonehenge-avalon` — Bản Cơ Khí, v2 CMP).

Bám sát `wave4_design.md` (Mục E7.4–6) và `concept_house_e7_stonehenge_avalon_clockwork_hero.jpg`:
- Đế 3 tầng đĩa đồng chồng (`CW_base_tier_0..2`), khoang chu vi 360° mở thoáng 2 tầng bánh răng đồng ngang lớn:
  12 bánh `g_rim1..12` (32T, Ø 5.27 m, tầng dưới) đan xen 12 bánh `g_rim_hi1..12` (56T, Ø 8.70 m, tầng trên).
- Hai vòng cổ ngữ Elder Futhark sắc nét (`emission <= 0.4`) gắn vào `CW_g_in` (160T, +) và `CW_g_out` (400T, -);
  riêng `CW_g_out`, `CW_g_out_hi` và `CW_rune_ring_outer` chia thành 24 cung định hướng cục bộ để world-AABB
  luôn nằm gọn `<= 72.5 m` ở mọi góc quay.
- 14 trụ cự thạch thép xanh đen vát cạnh bọc nẹp đồng + 6 rãnh dọc viền đồng lộ chuỗi 3 bánh răng đồng ăn khớp đứng
  (`g_stv_l1..6`, `g_stv_c1..6`, `g_stv_u1..6` cùng `g_st1..6`) trên mặt trụ.
- Đại thụ sồi Avalon cao 28 m lùi về hậu cảnh `(-7.6, +7.6)`, tán lá đồng xanh patina (`verdigris`) + thân/rễ ống đồng,
  hốc rễ trước cài 3 bánh răng đồng lớn ăn khớp (`g_oak1..3`, Ø 1.5–2.2 m).
- Rương bát giác trung tâm Ø 5.0 m đặt trên bệ 20 ống đồng uốn vòm Ø 8.8 m, mở nắp `CW_chest_lid` đúng 100° (`h_lid`,
  nhịp 34–42) lộ trụ tinh thể lam nhọn cao 3.65 m (`emission <= 0.6`).
- Ngôi làng pháp sư mái vảy đồng xếp lớp (`CW_copper_scale_roof_0..2`) gắn trực tiếp với `scale = (1, 1, 1)` và
  **GIỮ TĨNH CỐ ĐỊNH 100% theo L3 (không xòe cánh)**.
- Vòm kính bán cầu mỏng trong suốt (`alphaMode: BLEND`, `emission <= 0.4`) hạ xuống khớp vành đồng ở nhịp 18–24.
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

import gear_kit_blender as gk  # noqa: E402
import singularity_stonehenge_avalon_parts as sp  # noqa: E402

kit = sp.kit
MM = gk.MM


def _clockwork_materials(base_mats: dict) -> dict:
    """Bảng vật liệu kim loại sáng rõ trong môi trường studio (#0B0E14), metallic 0.72..0.80 không bị đen."""
    ph = kit.build_polyhaven_gltf_material
    mats = dict(base_mats)
    mats.update(
        {
            "brass": ph(
                "SSA_CW_Brass",
                "metal_plate_02",
                base_override_linear=(0.88, 0.66, 0.25),
                metallic=0.78,
                rough_scale=0.42,
                contrast=1.20,
            ),
            "brass_deck": ph(
                "SSA_CW_BrassDeck",
                "metal_plate_02",
                base_override_linear=(0.76, 0.56, 0.23),
                metallic=0.76,
                rough_scale=0.48,
                contrast=1.22,
            ),
            "bronze": ph(
                "SSA_CW_AgedBronze",
                "metal_plate_02",
                base_override_linear=(0.54, 0.39, 0.21),
                metallic=0.76,
                rough_scale=0.50,
            ),
            "blued_steel": ph(
                "SSA_CW_BluedSteel",
                "metal_plate_02",
                base_override_linear=(0.28, 0.34, 0.44),
                metallic=0.75,
                rough_scale=0.48,
            ),
            "dark_steel": ph(
                "SSA_CW_DarkSteel",
                "metal_plate_02",
                base_override_linear=(0.18, 0.22, 0.29),
                metallic=0.76,
                rough_scale=0.50,
            ),
            "copper_pipe": ph(
                "SSA_CW_CopperPipe",
                "metal_plate_02",
                base_override_linear=(0.80, 0.43, 0.21),
                metallic=0.78,
                rough_scale=0.43,
            ),
            "copper_shingle": ph(
                "SSA_CW_CopperShingle",
                "metal_plate_02",
                base_override_linear=(0.78, 0.44, 0.22),
                metallic=0.78,
                rough_scale=0.44,
                contrast=1.25,
            ),
            "verdigris_leaf": ph(
                "SSA_CW_VerdigrisLeaf",
                "metal_plate_02",
                base_override_linear=(0.24, 0.60, 0.48),
                metallic=0.72,
                rough_scale=0.43,
                contrast=1.24,
            ),
            # Thay vật liệu tự nhiên của làng & cự thạch sang đồng / thép cơ khí đúng Concept
            "sarsen_stone": ph(
                "SSA_CW_SarsenSteel",
                "metal_plate_02",
                base_override_linear=(0.21, 0.26, 0.34),
                metallic=0.76,
                rough_scale=0.46,
            ),
            "bluestone": ph(
                "SSA_CW_BluestoneSteel",
                "metal_plate_02",
                base_override_linear=(0.26, 0.31, 0.40),
                metallic=0.75,
                rough_scale=0.48,
            ),
            "stone_wall": ph(
                "SSA_CW_WallStoneBronze",
                "mossy_stone_wall",
                base_override_linear=(0.36, 0.34, 0.30),
                contrast=1.35,
            ),
            "wattle_wall": ph(
                "SSA_CW_WallBrass",
                "metal_plate_02",
                base_override_linear=(0.68, 0.50, 0.24),
                metallic=0.76,
                rough_scale=0.48,
            ),
            "thatch": ph(
                "SSA_CW_ThatchCopper",
                "metal_plate_02",
                base_override_linear=(0.78, 0.44, 0.22),
                metallic=0.78,
                rough_scale=0.44,
            ),
            "timber": ph(
                "SSA_CW_FrameBronze",
                "metal_plate_02",
                base_override_linear=(0.44, 0.32, 0.18),
                metallic=0.74,
                rough_scale=0.50,
            ),
            "oak_bark": ph(
                "SSA_CW_OakCopperPipe",
                "metal_plate_02",
                base_override_linear=(0.80, 0.43, 0.21),
                metallic=0.78,
                rough_scale=0.43,
            ),
            "oak_leaf": ph(
                "SSA_CW_OakVerdigris",
                "metal_plate_02",
                base_override_linear=(0.24, 0.60, 0.48),
                metallic=0.72,
                rough_scale=0.43,
            ),
            "bush_leaf": ph(
                "SSA_CW_BushVerdigris",
                "metal_plate_02",
                base_override_linear=(0.26, 0.60, 0.48),
                metallic=0.72,
                rough_scale=0.44,
            ),
            "chest_stone": ph(
                "SSA_CW_ChestSteel",
                "metal_plate_02",
                base_override_linear=(0.24, 0.29, 0.38),
                metallic=0.76,
                rough_scale=0.46,
            ),
            "chest_bronze": ph(
                "SSA_CW_ChestBrass",
                "metal_plate_02",
                base_override_linear=(0.88, 0.66, 0.25),
                metallic=0.80,
                rough_scale=0.40,
            ),
        }
    )
    return mats


def _reskin_existing_gear_train(scene: bpy.types.Scene, mats: dict) -> None:
    """Nâng vật liệu bánh răng & trục mặc định sang đồng vàng sáng & thép xanh sáng,
    đồng thời tinh gọn lưới cho các bánh răng nhiều răng (`CW_g_out`, `CW_g_out_hi`, `CW_g_in`, `CW_g_rim*`)
    để tổng tam giác toàn cảnh giữ gọn ~700k (<= 900.000) mà vẫn sắc nét từng biên dạng thân khai.
    """
    dense_prefixes = ("CW_g_out", "CW_g_in", "CW_g_rim")
    for ob in list(scene.objects):
        if ob.type != "MESH" or not ob.name.startswith("CW_"):
            continue
        if ob.name.startswith(dense_prefixes) and ob.data and len(ob.data.polygons) > 2500:
            bpy.context.view_layer.objects.active = ob
            mod = ob.modifiers.new(name="GearBudgetTrim", type="DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.ratio = 0.45
            bpy.ops.object.modifier_apply(modifier=mod.name)
        if ob.name.startswith(("CW_s_", "CW_ls_")):
            ob.data.materials.clear()
            ob.data.materials.append(mats["blued_steel"])
        elif ob.name.startswith("CW_g_"):
            cur_names = " ".join(m.name.lower() for m in ob.data.materials if m)
            target_mat = mats["blued_steel"] if "steel" in cur_names else mats["brass"]
            ob.data.materials.clear()
            ob.data.materials.append(target_mat)


def _split_large_ring_gear_into_local_sectors(
    scene: bpy.types.Scene,
    gear_obj_name: str,
    n_sectors: int = 24,
) -> None:
    """Chia mesh bánh răng vành đường kính lớn (`CW_g_out` Ø 62 m, `CW_g_out_hi` Ø 53 m) thành `n_sectors` cung nhỏ
    định hướng theo toạ độ cực cục bộ: giữ nguyên 100% toạ độ đỉnh thế giới & chuyển động quay, nhưng thu gọn
    local-AABB mỗi mesh con để Three.js `Box3.setFromObject` / glTF AABB không bao giờ phình theo `sqrt(2)` khi xoay!
    """
    g_obj = scene.objects.get(gear_obj_name)
    if g_obj is None or g_obj.type != "MESH" or not g_obj.data:
        return
    src_mesh = g_obj.data
    mats = list(src_mesh.materials)
    bm_src = bmesh.new()
    bm_src.from_mesh(src_mesh)
    bm_src.faces.ensure_lookup_table()

    buckets: list[list[bmesh.types.BMFace]] = [[] for _ in range(n_sectors)]
    for f in bm_src.faces:
        c = f.calc_center_median()
        ang = math.atan2(c.y, c.x)
        if ang < 0.0:
            ang += 2.0 * math.pi
        s_idx = min(n_sectors - 1, int(ang / (2.0 * math.pi) * n_sectors))
        buckets[s_idx].append(f)

    for s_idx, faces in enumerate(buckets):
        if not faces:
            continue
        a_mid = 2.0 * math.pi * (s_idx + 0.5) / n_sectors
        # Trung tâm bán kính của cung
        r_sum = sum(math.hypot(f.calc_center_median().x, f.calc_center_median().y) for f in faces) / len(faces)
        ox, oy = r_sum * math.cos(a_mid), r_sum * math.sin(a_mid)
        cr, sr = math.cos(-a_mid), math.sin(-a_mid)

        bm_sec = bmesh.new()
        v_map: dict[int, bmesh.types.BMVert] = {}
        for f in faces:
            new_vs = []
            for v in f.verts:
                vid = v.index
                if vid not in v_map:
                    if s_idx == 0:
                        # Giữ cung 0 ngay trong `g_obj.data` (bề rộng X ~ 2.5 m, Y ~ 8 m -> bán kính góc AABB chỉ ~31.5 m!)
                        v_map[vid] = bm_sec.verts.new(v.co.copy())
                    else:
                        dx, dy = v.co.x - ox, v.co.y - oy
                        v_map[vid] = bm_sec.verts.new((dx * cr - dy * sr, dx * sr + dy * cr, v.co.z))
                new_vs.append(v_map[vid])
            bm_sec.faces.new(new_vs)

        bmesh.ops.recalc_face_normals(bm_sec, faces=bm_sec.faces)
        if s_idx == 0:
            new_m = bpy.data.meshes.new(f"{gear_obj_name}_sec0_mesh")
            bm_sec.to_mesh(new_m)
            bm_sec.free()
            for m in mats:
                new_m.materials.append(m)
            g_obj.data = new_m
            if mats:
                kit.apply_box_uv_and_mat(g_obj, mats[0], uv_scale=2.5)
        else:
            sec_name = f"{gear_obj_name}_sec_{s_idx}"
            sec_m = bpy.data.meshes.new(sec_name)
            bm_sec.to_mesh(sec_m)
            bm_sec.free()
            sec_ob = bpy.data.objects.new(sec_name, sec_m)
            sec_ob.rotation_mode = "XYZ"
            sec_ob.location = (ox, oy, 0.0)
            sec_ob.rotation_euler = (0.0, 0.0, a_mid)
            scene.collection.objects.link(sec_ob)
            if mats:
                kit.apply_box_uv_and_mat(sec_ob, mats[0], uv_scale=2.5)
            sec_ob.parent = g_obj

    bm_src.free()


def _build_three_tier_brass_base(ctx: sp.Ctx, root: bpy.types.Object) -> bpy.types.Object:
    """Đế 3 tầng đĩa đồng chồng:
    - Khoang chu vi 360° (`z = 0.42 .. 1.66 m`, lùi lõi vào `R = 25.8 m`, KHÔNG có gờ che phía ngoài) để phô bày
      trọn vẹn 2 tầng 24 bánh răng đồng ngang khổng lồ (`g_rim1..12` Ø 5.27 m + `g_rim_hi1..12` Ø 8.70 m) quanh mép đế!
    - Tầng trên `base_tier_upper` (`z = 1.66 .. 2.06 m` + sàn đồng giật cấp lên thánh địa `3.05 m`) tách trồi ở nhịp 0–8.
    """
    fixed_grp = sp.group(ctx, "CW_base_fixed_grp", root)
    # Tầng đĩa đồng 0 (đáy Ø 72.1 m)
    sp.prism(ctx, "CW_base_tier_0", 72, 36.05, 0.00, 0.36, "brass", fixed_grp, bevel=0.035, uv=0.22)
    sp.prism(ctx, "CW_base_tier_0_step", 72, 35.65, 0.34, 0.44, "bronze", fixed_grp, bevel=0.0, uv=0.24)
    # Tầng lõi đồng 1 lùi sâu vào R = 25.60 m để nhường không gian cho vành `g_out_hi` (R=26.4 m) & 24 bánh răng chu vi!
    sp.prism(ctx, "CW_base_tier_1", 64, 25.60, 0.42, 1.66, "dark_steel", fixed_grp, r_in=3.85, bevel=0.025, uv=0.24)

    # 12 trụ đồng thanh mảnh chống đỡ tầng trên tại các góc trung gian (7.5°, 37.5°...) không che khuất bánh răng
    for k in range(12):
        ang = math.radians(30.0 * k + 7.5)
        px, py = 35.42 * math.cos(ang), 35.42 * math.sin(ang)
        sp.prism(ctx, f"CW_rim_stanchion_{k}", 12, 0.26, 0.42, 1.68, "blued_steel", fixed_grp, bevel=0.0, xy=(px, py))
        sp.prism(ctx, f"CW_rim_stanchion_cap_{k}", 12, 0.36, 1.54, 1.68, "brass", fixed_grp, bevel=0.0, xy=(px, py))

    # Tầng đĩa đồng 2 + Sàn đồng phân tầng (nhóm động `base_tier_upper` nhịp 0–8)
    upper_grp = sp.group(ctx, "CW_base_tier_upper", root)
    sp.prism(ctx, "CW_base_tier_2", 72, 35.92, 1.66, 2.04, "brass", upper_grp, r_in=31.65, bevel=0.03, uv=0.22)
    sp.prism(ctx, "CW_brass_floor_outer", 64, 31.70, 1.88, 2.08, "brass_deck", upper_grp, r_in=17.40, bevel=0.02, uv=0.20)

    # Bậc thềm đồng nâng vòng cự thạch Stonehenge (`R = 17.5 m`, `z = 2.06 .. 2.72 m`) có viền đồng chạm trổ đúng Concept
    sp.prism(ctx, "CW_brass_step_mid", 64, 17.55, 2.06, 2.70, "bronze", upper_grp, r_in=13.95, bevel=0.02, uv=0.22)
    sp.prism(ctx, "CW_brass_step_rim", 64, 17.68, 2.62, 2.76, "brass", upper_grp, r_in=17.15, bevel=0.0, uv=0.25)

    # Sàn đồng thánh địa trung tâm (`R = 3.55 .. 12.20 m`, chừa khe rãnh R = 12.20..13.95 m lộ vòng cổ ngữ trong `CW_g_in`,
    # và mở giếng cơ khí trung tâm R < 3.55 m dưới gầm bệ ống đồng của rương lộ khối tim H + con lắc!)
    sp.prism(ctx, "CW_brass_floor_sanctum", 64, 12.20, 2.72, 3.05, "brass_deck", upper_grp, r_in=3.55, bevel=0.02, uv=0.22)
    sp.prism(ctx, "CW_sanctum_gold_ring", 64, 10.65, 3.04, 3.09, "rune_gold_line", upper_grp, r_in=10.50, bevel=0.0)
    sp.prism(ctx, "CW_escapement_well_rim", 48, 3.72, 2.98, 3.14, "brass", upper_grp, r_in=3.42, bevel=0.0)

    # 4 cầu nan đồng bắc qua giếng trung tâm đỡ bệ ống đồng của rương bát giác
    for b_i in range(4):
        ba = sp.CAM_FACING_RZ + b_i * math.pi * 0.5
        sp.box(
            ctx,
            f"CW_well_bridge_{b_i}",
            (2.45 * math.cos(ba), 2.45 * math.sin(ba), 3.00),
            (2.15, 0.38, 0.14),
            "brass",
            upper_grp,
            rot=(0.0, 0.0, ba),
            bevel=0.01,
        )

    # Lối đi tấm đồng nối từ sân làng tiền cảnh vào cổng vòng cự thạch
    for r_step in (19.5, 23.8, 28.0):
        wx, wy = sp.polar_xy(1.0, r_step)
        sp.box(
            ctx,
            f"CW_brass_walkway_{int(r_step)}",
            (wx, wy, 2.10),
            (3.8, 2.5, 0.07),
            "brass",
            upper_grp,
            rot=(0.0, 0.0, sp.FWD_AZIMUTH),
            bevel=0.01,
        )
    return upper_grp


def _attach_counter_rotating_rune_rings(ctx: sp.Ctx, scene: bpy.types.Scene) -> None:
    """Gắn 2 dải cổ ngữ Elder Futhark sắc nét (`emission <= 0.4`) vào `CW_g_in` (+) và `CW_g_out` (-):
    - `CW_rune_ring_inner`: 56 ký tự Futhark + 2 viền mảnh tại `R = 12.4 .. 13.7 m` trên rãnh đá đen/thép xanh.
    - `CW_rune_ring_outer` & `CW_rune_ring_outer_bezel`: chia thành **24 cung 15° định hướng cục bộ** tại `R = 34.0 .. 35.2 m`
      (Ø 70.4 m <= 72 m đế) để khi `CW_g_out` xoay, world-AABB không bao giờ phình vượt 71.4 m!
    """
    g_in_obj = scene.objects.get("CW_g_in")
    if g_in_obj is not None:
        # CW_g_in đặt tại z = 2.92 m -> mặt cổ ngữ ở z_local = +0.14 m (z_world = 3.06 m)
        sp.prism(ctx, "CW_rune_ring_inner_bezel", 96, 13.88, 0.04, 0.13, "dark_steel", g_in_obj, r_in=12.26, bevel=0.012)
        sp.prism(ctx, "CW_rune_ring_inner_lip_out", 96, 13.94, 0.06, 0.16, "brass", g_in_obj, r_in=13.80, bevel=0.008)
        sp.prism(ctx, "CW_rune_ring_inner_lip_in", 96, 12.34, 0.06, 0.16, "brass", g_in_obj, r_in=12.20, bevel=0.008)

        bm_in = bmesh.new()
        sp.add_arc_band_to_bm(bm_in, 13.66, 13.75, 0.125, 0.175, 0.0, 2.0 * math.pi, segs=96)
        sp.add_arc_band_to_bm(bm_in, 12.38, 12.47, 0.125, 0.175, 0.0, 2.0 * math.pi, segs=96)
        sp.add_futhark_glyphs_to_bm(
            bm_in,
            r_mid=13.06,
            z_base=0.128,
            n_glyphs=56,
            glyph_radial_h=0.82,
            glyph_tang_w=0.60,
            stroke_w=0.085,
            stroke_thick=0.05,
        )
        sp._finish(ctx, bm_in, "CW_rune_ring_inner", "rune_glow", g_in_obj, uv_scale=0.50)

    g_out_obj = scene.objects.get("CW_g_out")
    if g_out_obj is not None:
        # CW_g_out đặt tại z = 0.78 m (`s_out_ring` z=1.00 m, `z_mm=-220`) -> mặt cổ ngữ ngoài tại `z_local = +1.28 m` (`z_world = 2.06 m`)
        z_bed0, z_bed1 = 1.22, 1.28
        z_gl0, z_gl1 = 1.275, 1.325
        n_sec = 24
        r_mid = 34.62

        rune_outer_grp = sp.group(ctx, "CW_rune_ring_outer", g_out_obj)
        bezel_outer_grp = sp.group(ctx, "CW_rune_ring_outer_bezel", g_out_obj)

        for s_i in range(n_sec):
            a0 = 2.0 * math.pi * s_i / n_sec
            a1 = 2.0 * math.pi * (s_i + 1) / n_sec
            a_c = 0.5 * (a0 + a1)
            loc = (r_mid * math.cos(a_c), r_mid * math.sin(a_c), 0.0)

            # Đế rãnh thép tối + gờ đồng từng cung 15°
            bm_bz = bmesh.new()
            sp.add_arc_band_to_bm(bm_bz, 33.86, 35.36, z_bed0, z_bed1, a0, a1, segs=6, local_origin=loc, local_rot_z=a_c)
            sp._finish(
                ctx,
                bm_bz,
                f"CW_rune_ring_outer_bezel_sec_{s_i}",
                "dark_steel",
                bezel_outer_grp,
                uv_scale=0.35,
                location=loc,
                rotation=(0.0, 0.0, a_c),
            )

            # 2 viền mảnh + 3 ký tự cổ ngữ Futhark phát sáng từng cung 15° (24 × 3 = 72 ký tự quanh chu vi Ø 70.4 m!)
            bm_rn = bmesh.new()
            sp.add_arc_band_to_bm(bm_rn, 35.14, 35.23, z_gl0, z_gl1, a0, a1, segs=6, local_origin=loc, local_rot_z=a_c)
            sp.add_arc_band_to_bm(bm_rn, 33.99, 34.08, z_gl0, z_gl1, a0, a1, segs=6, local_origin=loc, local_rot_z=a_c)
            sp.add_futhark_glyphs_to_bm(
                bm_rn,
                r_mid=r_mid,
                z_base=z_gl0,
                n_glyphs=3,
                glyph_radial_h=0.84,
                glyph_tang_w=0.66,
                stroke_w=0.095,
                stroke_thick=0.05,
                ang_start=a0,
                ang_span=(a1 - a0),
                local_origin=loc,
                local_rot_z=a_c,
            )
            sp._finish(
                ctx,
                bm_rn,
                f"CW_rune_ring_outer_sec_{s_i}",
                "rune_glow",
                rune_outer_grp,
                uv_scale=0.50,
                location=loc,
                rotation=(0.0, 0.0, a_c),
            )


def _decorate_clockwork_sarsens(ctx: sp.Ctx, stonehenge_grp: bpy.types.Object) -> None:
    """Ốp khung nẹp đồng quanh 14 trụ thép xanh đen + hốc khung đồng dọc bao quanh chuỗi 3 bánh răng đồng mặt trụ."""
    z_ring = sp.ground_height_at(sp.RING_R) - 0.22
    for i, rel_deg in enumerate(sp.SARSEN_REL_DEGS):
        ang = sp.FWD_AZIMUTH + math.radians(rel_deg)
        px, py = sp.RING_R * math.cos(ang), sp.RING_R * math.sin(ang)
        h_i = sp.pillar_height_for(i)

        frame = sp.group(ctx, f"CW_sarsen_frame_{i}", stonehenge_grp)
        frame.rotation_mode = "XYZ"
        frame.location = (px, py, z_ring)
        frame.rotation_euler = (0.0, 0.0, ang)

        # Đai đồng chân & đỉnh trụ + 2 thanh nẹp đồng đứng hai mép trụ
        for b_idx, (zb, zh) in enumerate([(0.32, 0.38), (h_i - 0.36, 0.38)]):
            sp.box(ctx, f"CW_sarsen_band_{i}_{b_idx}", (0.0, 0.0, zb), (1.64, 2.76, zh), "brass", frame, bevel=0.015)
        for s_y in (-1.22, 1.22):
            sp.box(ctx, f"CW_sarsen_strap_{i}_{s_y:+.1f}", (0.72, s_y, h_i * 0.5), (0.14, 0.18, h_i - 0.30), "brass", frame, bevel=0.01)

        if i in sp.CLOCKWORK_GEAR_PILLAR_INDICES:
            # Khung viền đồng chữ nhật đứng bao quanh rãnh chứa 3 bánh răng đồng ăn khớp dọc (`z_world = 5.05 .. 9.45 m`)
            z_slot_mid = 7.25 - z_ring
            slot_h = 4.65
            for sy_slot in (-0.82, 0.82):
                sp.box(
                    ctx,
                    f"CW_sarsen_slot_rail_{i}_{sy_slot:+.2f}",
                    (0.76, sy_slot, z_slot_mid),
                    (0.16, 0.14, slot_h),
                    "brass",
                    frame,
                    bevel=0.01,
                )
            for sz_slot in (z_slot_mid - slot_h * 0.5, z_slot_mid + slot_h * 0.5):
                sp.box(
                    ctx,
                    f"CW_sarsen_slot_cap_{i}_{sz_slot:.1f}",
                    (0.76, 0.0, sz_slot),
                    (0.18, 1.78, 0.16),
                    "brass",
                    frame,
                    bevel=0.01,
                )


def _decorate_copper_pipe_oak(ctx: sp.Ctx, oak_lift_grp: bpy.types.Object) -> None:
    """Thêm các khớp bích ống đồng quanh bộ rễ đại thụ sồi + vành đồng bao hốc 3 bánh răng rễ `g_oak1..3`."""
    collar_grp = sp.group(ctx, "CW_oak_pipe_collars", oak_lift_grp)
    collar_grp.rotation_mode = "XYZ"
    collar_grp.location = sp.OAK_POS
    collar_grp.rotation_euler = (0.0, 0.0, sp.CAM_FACING_RZ)
    for k, rdeg in enumerate((-120.0, -95.0, -70.0, -42.0, 148.0, 112.0, 74.0, 36.0)):
        a = math.radians(rdeg)
        for r_dist, rad_c, z_c in ((2.6, 0.56, 1.25), (4.8, 0.42, 0.48)):
            c = sp.prism(ctx, f"CW_oak_pipe_flange_{k}_{int(r_dist*10)}", 16, rad_c, -0.09, 0.09, "brass", collar_grp, bevel=0.012)
            c.rotation_mode = "XYZ"
            c.location = (r_dist * math.cos(a), r_dist * math.sin(a), z_c)
            c.rotation_euler = (math.sin(a) * 1.15, -math.cos(a) * 1.15, 0.0)

    # Vành khung đồng tròn tôn nổi bánh răng chủ đạo `g_oak1` (Ø 2.20 m) ngay trước hốc rễ đại thụ
    ring_bezel = sp.prism(ctx, "CW_oak_root_gear_arch", 32, 1.32, -0.10, 0.10, "brass", collar_grp, r_in=1.14, bevel=0.015)
    ring_bezel.rotation_mode = "XYZ"
    ring_bezel.location = (0.0, -3.02, 2.10)
    ring_bezel.rotation_euler = (math.pi * 0.5, 0.0, 0.0)


def _build_single_static_copper_scale_roof(
    ctx: sp.Ctx,
    roof_name: str,
    finial_name: str,
    pos_xyz: tuple[float, float, float],
    rz: float,
    diam: float,
    h_tot: float,
    parent: bpy.types.Object,
) -> None:
    """Dựng mái vảy ngói đồng 6 tầng xếp lớp + chóp đồng vàng TĨNH CỐ ĐỊNH 100% (Luật L3) với `scale = (1, 1, 1)`."""
    wall_h = h_tot * 0.36
    r_eave = diam * 0.5 * 1.03
    cone_h = h_tot - (wall_h - 0.20)

    bm = bmesh.new()
    n_scales = 28 if diam > 9.0 else 22
    for layer_i in range(6):
        t0 = layer_i / 6.0
        t1 = min(1.0, (layer_i + 1.08) / 6.0)
        z0 = (wall_h - 0.18) + cone_h * t0
        z1 = (wall_h - 0.18) + cone_h * t1
        r0 = r_eave * (1.0 - 0.91 * t0) + 0.05
        r1 = max(0.18, r_eave * (1.0 - 0.91 * t1))
        phase = (math.pi / n_scales) * (layer_i % 2)
        for s_i in range(n_scales):
            a0 = phase + 2.0 * math.pi * s_i / n_scales
            a1 = phase + 2.0 * math.pi * (s_i + 0.94) / n_scales
            am = 0.5 * (a0 + a1)
            v_bl = bm.verts.new((r0 * math.cos(a0), r0 * math.sin(a0), z0 + 0.06))
            v_tip = bm.verts.new(((r0 + 0.16) * math.cos(am), (r0 + 0.16) * math.sin(am), z0 - 0.10))
            v_br = bm.verts.new((r0 * math.cos(a1), r0 * math.sin(a1), z0 + 0.06))
            v_tr = bm.verts.new((r1 * math.cos(a1), r1 * math.sin(a1), z1))
            v_tl = bm.verts.new((r1 * math.cos(a0), r1 * math.sin(a0), z1))
            bm.faces.new([v_bl, v_tip, v_br, v_tr, v_tl])

    roof_ob = sp._finish(
        ctx,
        bm,
        roof_name,
        "copper_shingle",
        parent,
        uv_scale=0.35,
        location=pos_xyz,
        rotation=(0.0, 0.0, rz),
    )
    roof_ob.scale = (1.0, 1.0, 1.0)

    finial_ob = sp.prism(
        ctx,
        finial_name,
        18,
        0.52 if diam > 9.0 else 0.38,
        h_tot - 0.12,
        h_tot + (0.62 if diam > 9.0 else 0.46),
        "brass",
        parent,
        r_top=0.06,
        bevel=0.015,
        xy=(pos_xyz[0], pos_xyz[1]),
    )
    finial_ob.location.z = pos_xyz[2]
    finial_ob.scale = (1.0, 1.0, 1.0)


def _add_static_copper_scale_roofs(ctx: sp.Ctx, village_grp: bpy.types.Object) -> None:
    """Đặt toàn bộ công trình làng lên sàn đồng `z = 2.08 m` và gắn trực tiếp mái vảy đồng TĨNH (`scale = 1,1,1`) dưới `inner_grp`!"""
    inner_grp = next((c for c in village_grp.children if c.name.startswith("SSA_village_grp")), village_grp)
    inner_grp.scale = (1.0, 1.0, 1.0)
    for ob in list(inner_grp.children):
        ob.location.z = 2.08
        ob.scale = (1.0, 1.0, 1.0)

    # Gắn trực tiếp dưới `inner_grp` (KHÔNG gắn con dưới sculpt) để triệt tiêu vĩnh viễn lỗi nhân scale cha-con!
    for idx, rel_deg, rad, diam, h_tot, rz in sp.ROUNDHOUSE_SPECS:
        rx, ry = sp.polar_xy(rel_deg, rad)
        _build_single_static_copper_scale_roof(
            ctx,
            f"CW_copper_scale_roof_{idx}",
            f"CW_roundhouse_brass_finial_{idx}",
            (rx, ry, 2.08),
            rz,
            diam,
            h_tot,
            inner_grp,
        )

    fc_deg, fc_rad, fc_diam, fc_h, fc_rz = sp.FRONT_COTTAGE_SPEC
    fcx, fcy = sp.polar_xy(fc_deg, fc_rad)
    _build_single_static_copper_scale_roof(
        ctx,
        "CW_cottage_front_scale_roof",
        "CW_cottage_front_brass_finial",
        (fcx, fcy, 2.08),
        fc_rz,
        fc_diam,
        fc_h,
        inner_grp,
    )


def _build_pendulum(ctx: sp.Ctx, root: bpy.types.Object) -> bpy.types.Object:
    """Con lắc đồng dưới rương bát giác lắc ±8° quanh trục FWD tại `(-900*U, -900*U, 1750) mm`."""
    u = math.sqrt(0.5)
    px, py, pz = -0.90 * u, -0.90 * u, 1.75
    pend = sp.group(ctx, "CW_pendulum", root)
    pend.rotation_mode = "XYZ"
    sp.box(ctx, "CW_pendulum_rod", (px, py, pz - 0.58), (0.07, 0.07, 1.16), "blued_steel", pend, bevel=0.008)
    bob = sp.prism(ctx, "CW_pendulum_bob", 24, 0.34, -0.07, 0.07, "brass", pend, bevel=0.015)
    bob.rotation_mode = "XYZ"
    bob.location = (px, py, pz - 1.18)
    bob.rotation_euler = (math.radians(45.0), math.radians(90.0), math.radians(-45.0))
    return pend


def build(scene: bpy.types.Scene, root: bpy.types.Object, mech, raw: dict) -> dict[str, bpy.types.Object]:
    mats = _clockwork_materials(sp.build_materials())
    ctx = sp.Ctx(scene=scene, mats=mats, is_clockwork=True)

    # Làm sáng toàn bộ bánh răng & trục của khung truyền động và chia nhỏ 2 vành răng khổng lồ thành 24 cung cục bộ
    _reskin_existing_gear_train(scene, mats)
    _split_large_ring_gear_into_local_sectors(scene, "CW_g_out", n_sectors=24)
    _split_large_ring_gear_into_local_sectors(scene, "CW_g_out_hi", n_sectors=24)

    # 1. Đế 3 tầng đĩa đồng + khoang chu vi 360° 2 tầng bánh răng + sàn đồng phân bậc
    base_upper = _build_three_tier_brass_base(ctx, root)

    # 2. Gắn 2 vòng cổ ngữ Futhark phát sáng quay ngược chiều nhau vào CW_g_in (+) và CW_g_out (-)
    _attach_counter_rotating_rune_rings(ctx, scene)

    # 3. Vòng cự thạch Stonehenge thép xanh đen rãnh dọc lộ chuỗi bánh răng đồng (trồi ở nhịp 6–18)
    stonehenge_lift = sp.group(ctx, "CW_stonehenge_lift", root)
    sp.build_stonehenge_circle(ctx, stonehenge_lift)
    _decorate_clockwork_sarsens(ctx, stonehenge_lift)

    # 4. Đại thụ sồi Avalon cao 28 m (tán lá đồng xanh patina + thân đồng đỏ) & Rương bát giác Ø 5.0 m mở nắp h_lid 100°
    oak_lift = sp.group(ctx, "CW_avalon_oak_lift", root)
    _, chest_lid = sp.build_avalon_oak_and_chest(ctx, root, articulated_chest=True)
    oak_ob = scene.objects.get("SSA_avalon_oak")
    if oak_ob is not None:
        oak_ob.parent = oak_lift
    _decorate_copper_pipe_oak(ctx, oak_lift)

    # 5. Ngôi làng pháp sư mái vảy đồng xếp lớp TĨNH CỐ ĐỊNH 100% (L3), `scale = (1, 1, 1)`
    village_static = sp.group(ctx, "CW_celtic_village_static", root)
    sp.build_celtic_village(ctx, village_static)
    _add_static_copper_scale_roofs(ctx, village_static)

    # 6. Vòm kính bán cầu mỏng trong suốt + vành đồng hạ xuống ở nhịp 18–24
    dome_drop = sp.group(ctx, "CW_glass_dome_drop", root)
    sp.build_glass_dome(ctx, dome_drop)
    sp.prism(
        ctx,
        "CW_dome_equator_band",
        96,
        sp.DOME_R + 0.08,
        sp.BASE_Z1 + 0.32,
        sp.BASE_Z1 + 0.52,
        "brass",
        dome_drop,
        r_in=sp.DOME_R - 0.08,
        bevel=0.015,
    )

    # 7. Con lắc đồng dưới rương bát giác
    pendulum = _build_pendulum(ctx, root)

    parts_map: dict[str, bpy.types.Object] = {
        "base_tier_upper": base_upper,
        "stonehenge_lift": stonehenge_lift,
        "avalon_oak_lift": oak_lift,
        "glass_dome_drop": dome_drop,
        "celtic_village_static": village_static,
        "pendulum": pendulum,
    }
    if chest_lid is not None:
        parts_map["chest_lid"] = chest_lid
    return parts_map
