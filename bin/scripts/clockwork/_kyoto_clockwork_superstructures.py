"""
Cơ Cấu Thượng Tầng Karakuri Siêu Cơ Khí Cho E3 Đền Thần Đạo Ngoại Ô Kyoto (`_kyoto_clockwork_superstructures.py`):
1. `add_helical_auger_drill`: Đúc mũi khoan vít xoắn đôi (`2-flute double-helix auger drill`, `2-manifold` kín 100%)
   với lưỡi xoắn đồng vàng sắc bén ôm lõi thép xám đen, thuôn nhọn thành đầu mũi khoan tiện chính xác + các đốt vành bánh răng đồng.
2. `build_clockwork_auger_bamboo_grove`: Rặng trúc cơ khí gồm `7` thân mũi khoan vít xoắn đồng–thép (`CW_bamboo_auger_0..6`)
   quay ngược chiều liên tục trong ổ bạc bánh răng côn, kèm `KY_bamboo_grove_left` mang nhánh & lá kim loại đồng–lục bảo sắc sảo.
3. `build_clockwork_pagoda`: Bảo tháp 5 tầng bánh răng hành tinh (`KY_pagoda` + `5` tháp giáp đồng–thép `CW_pagoda_turret_0..4`
   xoay ngược chiều từng tầng quanh trục vít trung tâm `shinbashira`, mỗi mái gắn `4` mũi khoan góc đao) + chóp `Sorin` mũi khoan thiên văn xoay (`CW_pagoda_sorin_auger`).
4. `add_haiden_roof_mechanisms`, `build_clockwork_belfry`, `build_clockwork_chozuya`: Hộp sống lưng bánh răng nóc mái Bái điện,
   mũi khoan `Onigawara` đầu đao + ống đồng thủy lực sống mái, Lầu chuông đỉnh mũi khoan & Thủy đình bánh xe tuabin đồng.
"""

from __future__ import annotations

import math
import random
import bpy
from mathutils import Matrix, Vector


def add_toothed_collar(
    G,
    M: Matrix,
    r_root: float,
    r_tip: float,
    z0: float,
    z1: float,
    n_teeth: int,
    mat_gear: str = "brass_gold",
    mat_hub: str = "gunmetal",
) -> None:
    """Đúc vành đốt bánh răng đồng `2-manifold` kín 100% (`open_edges = 0`) gắn trực tiếp làm đốt trúc cơ khí / cổ trục."""
    n_seg = n_teeth * 4
    ring_bot = []
    ring_top = []
    for k in range(n_seg):
        ang = 2.0 * math.pi * k / n_seg
        sub = k % 4
        r = r_tip if sub in (1, 2) else r_root
        if sub in (1, 2):
            ang += (-0.018 if sub == 1 else 0.018) * (2.0 * math.pi / n_teeth)
        px, py = r * math.cos(ang), r * math.sin(ang)
        ring_bot.append(G.bm.verts.new(M @ Vector((px, py, z0))))
        ring_top.append(G.bm.verts.new(M @ Vector((px, py, z1))))

    for k in range(n_seg):
        kn = (k + 1) % n_seg
        nf = G.face([ring_bot[k], ring_bot[kn], ring_top[kn], ring_top[k]], mat_gear)
        nf.smooth = False
    G.face(list(reversed(ring_bot)), mat_hub)
    G.face(ring_top, mat_hub)


def add_helical_auger_drill(
    G,
    M_base: Matrix,
    length: float,
    r_core: float,
    r_flute: float,
    n_turns: float = 6.5,
    n_slices: int = 84,
    seg: int = 24,
    mat_flute: str = "brass_gold",
    mat_core: str = "gunmetal",
    gear_node_fracs: tuple[float, ...] = (),
) -> None:
    """Đúc thân mũi khoan vít xoắn 2 rãnh (`2-manifold` kín 100%, `open_edges = 0`) thuôn nhọn sắc lẹm ở chóp."""
    rings = []
    flute_flags = []
    for iz in range(n_slices + 1):
        t = iz / float(n_slices)
        z = length * t
        if t <= 0.84:
            taper = 1.0 - 0.18 * (t / 0.84)
        else:
            u_tip = (1.0 - t) / 0.16
            taper = 0.82 * max(0.035, u_tip ** 0.78)
        twist = 2.0 * math.pi * n_turns * t
        ring = []
        f_row = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            c2 = math.cos(2.0 * (ang - twist))
            blade = (max(0.0, c2) ** 1.35) if iz < n_slices else 0.0
            r = taper * (r_core + r_flute * blade)
            ring.append(G.bm.verts.new(M_base @ Vector((r * math.cos(ang), r * math.sin(ang), z))))
            f_row.append(blade > 0.30)
        rings.append(ring)
        flute_flags.append(f_row)

    for iz in range(n_slices):
        ra, rb = rings[iz], rings[iz + 1]
        fa, fb = flute_flags[iz], flute_flags[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            is_blade = (fa[k] and fa[kn]) or (fb[k] and fb[kn])
            nf = G.face([ra[k], ra[kn], rb[kn], rb[k]], mat_flute if is_blade else mat_core)
            nf.smooth = True

    G.face(list(reversed(rings[0])), mat_core)
    G.face(rings[-1], mat_flute)

    # Đốt bánh răng đồng lớn sắc cạnh gắn đồng trục dọc thân mũi khoan (0 vòng đỏ kẹo, chuẩn kim khí đồng–thép!)
    for fg in gear_node_fracs:
        zg = length * fg
        tap_g = 1.0 - 0.18 * min(1.0, fg / 0.84)
        rg_in = tap_g * (r_core + r_flute * 0.95)
        rg_out = rg_in * 1.56
        add_toothed_collar(G, M_base, rg_in, rg_out, zg - 0.058, zg + 0.058, 14, "brass_gold", "gunmetal")
        G.cyl(M_base, rg_in * 1.18, rg_in * 1.18, zg - 0.092, zg + 0.092, 16, "gunmetal")


def build_clockwork_auger_bamboo_grove(
    ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    z_court: float,
    GeoCls,
    group_fn,
) -> list[tuple[bpy.types.Object, int]]:
    """Dựng rặng trúc cơ khí góc trước-trái:
    - `7` cây trúc mũi khoan vít xoắn + đốt bánh răng (`CW_bamboo_auger_0..6`) xoay tròn ngược chiều nhau trong clip `idle`!
    - `KY_bamboo_grove_left`: cụm bệ ổ bi lục giác bánh răng côn, 3 ống dẫn đồng nghiêng & cành lá kim loại sắc bén neo trên vòng ổ bi ngoài."""
    auger_specs = [
        # (x, y, height, r_core, r_flute, turns_per_idle, helix_turns)
        (-12.62, -12.18, 10.85, 0.092, 0.112,  3, 7.0),
        (-11.48, -12.12,  9.65, 0.084, 0.102, -3, 6.5),
        (-12.78, -10.92, 11.55, 0.098, 0.118, -2, 7.5),
        (-11.72, -11.02, 10.35, 0.088, 0.108,  2, 7.0),
        (-10.82, -11.28,  8.95, 0.080, 0.096,  3, 6.0),
        (-12.36,  -9.72, 11.10, 0.092, 0.112,  2, 7.0),
        (-11.22,  -9.82,  9.45, 0.082, 0.100, -3, 6.5),
    ]

    animated_augers: list[tuple[bpy.types.Object, int]] = []
    G_stat = GeoCls()
    rng_b = random.Random(20261207)

    for idx, (bx, by, h_b, rc, rf, turns_idle, h_turns) in enumerate(auger_specs):
        # 1) Thân trúc mũi khoan vít xoắn xoay quanh tâm (bx, by, z_court)
        Ga = GeoCls()
        add_helical_auger_drill(
            Ga,
            Matrix(),
            length=h_b,
            r_core=rc,
            r_flute=rf,
            n_turns=h_turns if turns_idle > 0 else -h_turns,
            n_slices=88,
            seg=24,
            mat_flute="brass_gold" if idx % 2 == 0 else "steel_bright",
            mat_core="gunmetal" if idx % 2 == 0 else "copper_pipe",
            gear_node_fracs=(0.18, 0.36, 0.54, 0.72),
        )
        auger_ob = Ga.build(ctx, f"CW_bamboo_auger_{idx}", root, uv=1.1, smooth=True, location=(bx, by, z_court))
        auger_ob.rotation_mode = "QUATERNION"
        animated_augers.append((auger_ob, turns_idle))

        # 2) Bệ ổ bi lục giác + vành răng côn cố định trên sàn thép
        Mb = Matrix.Translation((bx, by, z_court))
        G_stat.cyl(Mb, (rc + rf) * 1.75, (rc + rf) * 1.62, -0.05, 0.24, 6, "gunmetal")
        add_toothed_collar(G_stat, Mb, (rc + rf) * 1.38, (rc + rf) * 1.66, 0.24, 0.38, 16, "brass_warm", "gunmetal")

        # 3) Vòng ổ bi tĩnh bọc ngoài (có khe hở cơ khí > r_core + r_flute + 0.035 m để không chạm cánh khoan!) đỡ cành & lá kim loại đồng–thép
        for nf_ring in (0.45, 0.63, 0.80):
            zr = z_court + h_b * nf_ring
            tap_r = 1.0 - 0.18 * min(1.0, nf_ring / 0.84)
            r_clear = tap_r * (rc + rf) + 0.045
            Mr = Matrix.Translation((bx, by, zr))
            # Vòng kẹp đồng ngoài (ống rỗng kín 2-manifold)
            G_stat.lathe(
                Mr,
                [(r_clear, -0.04), (r_clear + 0.055, -0.04), (r_clear + 0.055, 0.04), (r_clear, 0.04), (r_clear, -0.04)],
                14, "aged_bronze", cap=False,
            )
            # Thanh chống mảnh nối các vòng ổ bi xuống bệ
            a_strut = idx * 1.1 + nf_ring * 2.0
            sx, sy = math.cos(a_strut) * (r_clear + 0.035), math.sin(a_strut) * (r_clear + 0.035)
            if nf_ring == 0.45:
                G_stat.beam((bx + sx, by + sy, z_court + 0.28), (bx + sx, by + sy, zr), 0.026, 0.026, "copper_pipe")

            # Cành & lá trúc kim loại hình lưỡi thương vát cạnh sắc bén vươn ra ngoài vùng quay (> r_clear + 0.06 m)
            for bi in range(3):
                a_tw = rng_b.uniform(0.0, 2.0 * math.pi)
                dir_xy = Vector((math.cos(a_tw), math.sin(a_tw), 0.0))
                p_start = Vector((bx, by, zr)) + dir_xy * (r_clear + 0.05)
                p_tip = p_start + (dir_xy * rng_b.uniform(0.55, 1.18)) + Vector((0.0, 0.0, rng_b.uniform(0.22, 0.48)))
                G_stat.beam(p_start, p_tip, 0.020, 0.020, "brass_gold")
                # Khớp chốt bánh răng mini ở đầu cành
                G_stat.cyl(Matrix.Translation(p_start), 0.042, 0.042, -0.015, 0.015, 8, "copper_pipe")
                for _j in range(rng_b.randint(6, 9)):
                    u_l = rng_b.uniform(0.22, 1.0)
                    q0 = p_start.lerp(p_tip, u_l) + Vector((0.0, 0.0, rng_b.uniform(-0.08, 0.08)))
                    b_lf = a_tw + rng_b.uniform(-0.95, 0.95)
                    ld = Vector((math.cos(b_lf), math.sin(b_lf), rng_b.uniform(-0.58, -0.14))).normalized()
                    # Đảm bảo lá luôn hướng ra xa trục mũi khoan
                    if ld.x * dir_xy.x + ld.y * dir_xy.y < 0.15:
                        ld = (dir_xy * 0.75 + Vector((0.0, 0.0, -0.45))).normalized()
                    side_v = ld.cross(Vector((0.0, 0.0, 1.0))).normalized() * 0.056
                    q_mid = q0 + ld * 0.22
                    q1 = q0 + ld * rng_b.uniform(0.46, 0.68)
                    mat_lf = "brass_gold" if (_j % 3 == 0) else "bamboo_leaf"
                    G_stat.face(
                        [G_stat.bm.verts.new(v) for v in (q0, q_mid + side_v, q1, q_mid - side_v)],
                        mat_lf,
                    )

    # 3 ống thủy lực đồng đỏ chạy xiên gia cố giữa các bệ mũi khoan
    for (ax, ay), (cx_b, cy_b) in (((-12.62, -12.18), (-11.72, -11.02)), ((-12.78, -10.92), (-12.36, -9.72))):
        G_stat.beam((ax, ay, z_court + 0.18), (cx_b, cy_b, z_court + 0.18), 0.07, 0.07, "copper_pipe")

    G_stat.build(ctx, "KY_bamboo_grove_left", mon, uv=1.4)
    return animated_augers


def build_clockwork_pagoda(
    ctx,
    mon: bpy.types.Object,
    pagoda_xy: tuple[float, float],
    z_pagoda: float,
    GeoCls,
    group_fn,
    rk_mod,
    uv_box_fn,
) -> list[tuple[bpy.types.Object, int]]:
    """Bảo tháp 5 tầng Karakuri Siêu Cơ Khí (`KY_pagoda`):
    - Lõi trục vít xoắn đôi trung tâm (`shinbashira`) chạy xuyên suốt 5 tầng.
    - `5` tầng tháp giáp thép–đồng + mái kim loại gắn `4` mũi khoan đầu đao (`CW_pagoda_turret_0..4`) xoay ngược chiều nhau (`-1, +1, -1, +1, -1` vòng/idle),
      xen kẽ với `5` vành bánh răng hành tinh đồng vàng khổng lồ (`CW_g_pagoda_tier_0..4`, `+2, -2, +2, -2, +3` vòng/idle)!
    - Đỉnh `Sorin` (`KY_pagoda_sorin` + `CW_pagoda_sorin_auger`): mũi khoan thiên văn đồng vàng + 7 vành bánh răng xoay `+4` vòng/idle!"""
    pg = group_fn(ctx, "KY_pagoda", mon, location=(pagoda_xy[0], pagoda_xy[1], z_pagoda), rz=0.0)
    rm = [ctx.mats["roof_tile"], ctx.mats["roof_trim"], ctx.mats["brass_gold"]]

    # 1) Bệ hộp số bát giác cố định & Trục vít xoắn đôi trung tâm xuyên suốt 5 tầng (`KY_pagoda_base_core`)
    G_base = GeoCls()
    G_base.cyl(Matrix(), 2.15, 2.05, -0.18, 0.36, 8, "gunmetal")
    add_toothed_collar(G_base, Matrix(), 1.92, 2.12, 0.12, 0.28, 28, "brass_warm", "gunmetal")
    for k in range(4):
        ang = math.pi * 0.25 + k * math.pi * 0.5
        px, py = 1.75 * math.cos(ang), 1.75 * math.sin(ang)
        G_base.cyl(Matrix.Translation((px, py, 0.0)), 0.22, 0.18, 0.28, 0.82, 12, "copper_pipe")
        G_base.cyl(Matrix.Translation((px, py, 0.0)), 0.26, 0.26, 0.52, 0.62, 12, "brass_gold")
    # Trục vít xoắn đôi chủ đạo chạy xuyên tâm tháp từ đáy lên đỉnh!
    add_helical_auger_drill(
        G_base, Matrix.Translation((0.0, 0.0, 0.25)),
        length=9.85, r_core=0.22, r_flute=0.14, n_turns=9.0, n_slices=72, seg=20,
        mat_flute="brass_gold", mat_core="steel_bright",
    )
    G_base.build(ctx, "KY_pagoda_base_core", pg, uv=0.85, smooth=True)

    # 2) 5 Tầng tháp giáp thép–đồng + mái đao gắn mũi khoan xoay ngược chiều (`CW_pagoda_turret_0..4`)
    step = 1.76
    wall_h = 1.04
    turret_turns = (-1, 1, -1, 1, -1)
    animated_pagoda: list[tuple[bpy.types.Object, int]] = []

    for i in range(5):
        z_tier = 0.36 + step * i
        hw = (2.78 - 0.26 * i) * 0.5
        turret = group_fn(ctx, f"CW_pagoda_turret_{i}", pg, location=(0.0, 0.0, z_tier), rz=0.0)
        turret.rotation_mode = "QUATERNION"

        Gt = GeoCls()
        # Lõi đèn lồng cơ khí sáng ấm + giáp góc thép xanh + cột ống đồng + cửa mắt cáo đồng vàng
        Gt.cyl(Matrix(), hw * 0.92, hw * 0.92, 0.04, wall_h - 0.04, 8, "warm_hall_glow")
        # Khung sàn bát giác & lan can bánh răng cơ khí
        bw = hw + 0.34
        Gt.cyl(Matrix(), bw, bw * 0.96, -0.06, 0.08, 8, "gunmetal")
        add_toothed_collar(Gt, Matrix(), bw * 0.94, bw * 1.06, -0.02, 0.07, 24 - 2 * i, "brass_gold", "gunmetal")

        for k in range(8):
            a0 = 2.0 * math.pi * k / 8.0
            a1 = 2.0 * math.pi * (k + 1) / 8.0
            p0 = Vector((bw * 0.94 * math.cos(a0), bw * 0.94 * math.sin(a0), 0.28))
            p1 = Vector((bw * 0.94 * math.cos(a1), bw * 0.94 * math.sin(a1), 0.28))
            Gt.beam(p0, p1, 0.05, 0.05, "brass_gold")
            Gt.cyl(Matrix.Translation((p0.x, p0.y, 0.0)), 0.055, 0.055, 0.06, 0.34, 8, "copper_pipe")

        # 4 trụ góc giáp thép + ống đồng thủy lực + khung cửa đồng hồ 4 mặt
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                Gt.box((sx * hw, sy * hw, wall_h * 0.5), (0.18, 0.18, wall_h + 0.08), "gunmetal", c=0.02)
                Gt.cyl(Matrix.Translation((sx * (hw + 0.10), sy * (hw + 0.10), 0.0)), 0.055, 0.055, 0.05, wall_h + 0.12, 10, "copper_pipe")
                Gt.box((sx * hw, sy * hw, wall_h * 0.5), (0.22, 0.22, 0.14), "brass_gold", c=0.015)

        for k in range(4):
            Rm = Matrix.Rotation(k * math.pi * 0.5, 4, "Z")
            # Khung giáp mặt bên có ô tròn đồng hồ lộ lõi sáng ấm bên trong
            for s_off in (-hw * 0.62, hw * 0.62):
                Gt.box((0.0, 0.0, 0.0), (hw * 0.62, 0.10, wall_h), "gunmetal", c=0.015,
                       M=Rm @ Matrix.Translation((s_off, -hw, wall_h * 0.5)))
            for z_bar in (0.12, wall_h * 0.5, wall_h - 0.10):
                Gt.box((0.0, 0.0, 0.0), (2.0 * hw, 0.12, 0.07), "brass_gold",
                       M=Rm @ Matrix.Translation((0.0, -hw - 0.02, z_bar)))
            # Vòng đồng hồ mặt tiền mỗi tầng (moay-ơ thép xanh sáng rõ, không bệt đỏ)
            M_dial = Rm @ Matrix.Translation((0.0, -hw - 0.06, wall_h * 0.52)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            add_toothed_collar(Gt, M_dial, 0.22, 0.32, -0.035, 0.035, 12, "brass_gold", "gunmetal")

        # Cổ đấu củng cơ khí đỡ mái
        Gt.box((0.0, 0.0, wall_h + 0.08), (2.0 * hw + 0.38, 2.0 * hw + 0.38, 0.14), "gunmetal", c=0.02)

        # 4 Mũi khoan đồng vàng lớn phóng vươn hẳn ra khỏi 4 góc đao mái tháp!
        eave_loc = wall_h + 0.18
        overhang = 0.76 - 0.03 * i
        r_corner = hw + 0.15 + overhang
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                dir_c = Vector((sx, sy, 0.26)).normalized()
                z_ax = dir_c
                x_ax = Vector((-sy, sx, 0.0)).normalized()
                y_ax = z_ax.cross(x_ax).normalized()
                M_rot = Matrix((
                    (x_ax.x, y_ax.x, z_ax.x, sx * (r_corner - 0.02)),
                    (x_ax.y, y_ax.y, z_ax.y, sy * (r_corner - 0.02)),
                    (x_ax.z, y_ax.z, z_ax.z, eave_loc + 0.12),
                    (0.0, 0.0, 0.0, 1.0),
                ))
                add_helical_auger_drill(
                    Gt, M_rot, length=1.08 - 0.05 * i, r_core=0.048, r_flute=0.058,
                    n_turns=4.5, n_slices=28, seg=14, mat_flute="brass_gold", mat_core="steel_bright",
                )
                # Sống gân ống đồng nối từ đỉnh mái ra mũi khoan góc
                Gt.beam((0.0, 0.0, eave_loc + 0.72), (sx * (r_corner - 0.08), sy * (r_corner - 0.08), eave_loc + 0.12),
                        0.065, 0.065, "brass_gold")

        Gt.build(ctx, f"CW_pagoda_chamber_{i}", turret, uv=0.9, smooth=False)

        # Mái giáp kim loại Hogyo gắn trực tiếp làm con của `turret` để xoay mượt cùng tầng tháp!
        roof = rk_mod.build_hogyo_roof(
            f"KY_pagoda_roof_{i}",
            width=2.0 * hw + 0.32,
            eave_z=eave_loc,
            apex_z=eave_loc + 0.72,
            overhang=overhang,
            tile_pitch=0.34,
            fascia_h=0.15,
            mats=rm,
            scene=ctx.scene,
        )
        roof.parent = turret
        roof.location = (0.0, 0.0, 0.0)
        uv_box_fn(roof.data, 0.8)

        animated_pagoda.append((turret, turret_turns[i]))

    # 3) Đế chóp cố định `KY_pagoda_sorin` + Đỉnh Mũi Khoan Thiên Văn Xoay `CW_pagoda_sorin_auger` (+4 vòng/idle!)
    zt = 0.36 + step * 4 + wall_h + 0.72
    Gs_base = GeoCls()
    Gs_base.box((0.0, 0.0, zt + 0.16), (0.86, 0.86, 0.32), "gunmetal", c=0.03)
    add_toothed_collar(Gs_base, Matrix.Translation((0.0, 0.0, zt + 0.32)), 0.38, 0.50, 0.0, 0.12, 18, "brass_gold", "gunmetal")
    Gs_base.build(ctx, "KY_pagoda_sorin", pg, uv=1.0)

    Gs_spin = GeoCls()
    add_helical_auger_drill(
        Gs_spin, Matrix(),
        length=3.85, r_core=0.085, r_flute=0.105, n_turns=8.5, n_slices=64, seg=18,
        mat_flute="brass_gold", mat_core="steel_bright",
    )
    for k in range(7):
        zk = 0.42 + 0.36 * k
        rk_out = 0.48 - 0.036 * k
        add_toothed_collar(Gs_spin, Matrix.Translation((0.0, 0.0, zk)), rk_out * 0.76, rk_out, -0.03, 0.03, 16, "brass_gold", "ruby")
    # 4 cánh thiên văn đồng chạm rỗng (suien) xoay theo mũi khoan đỉnh tháp
    for k in range(4):
        Rm = Matrix.Rotation(k * math.pi * 0.5, 4, "Z")
        Gt_p0 = Rm @ Vector((0.12, 0.0, 2.82))
        Gt_p1 = Rm @ Vector((0.46, 0.0, 3.05))
        Gt_p2 = Rm @ Vector((0.36, 0.0, 3.48))
        Gt_p3 = Rm @ Vector((0.10, 0.0, 3.35))
        Gs_spin.beam(Gt_p0, Gt_p1, 0.04, 0.05, "brass_gold")
        Gs_spin.beam(Gt_p1, Gt_p2, 0.04, 0.05, "copper_pipe")
        Gs_spin.beam(Gt_p2, Gt_p3, 0.04, 0.05, "brass_gold")
    sorin_auger = Gs_spin.build(ctx, "CW_pagoda_sorin_auger", pg, uv=1.0, smooth=True, location=(0.0, 0.0, zt + 0.42))
    sorin_auger.rotation_mode = "QUATERNION"
    animated_pagoda.append((sorin_auger, 4))

    return animated_pagoda


def _dir_matrix(origin: tuple[float, float, float], direction: Vector) -> Matrix:
    z_ax = direction.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(z_ax.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    x_ax = ref.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    return Matrix((
        (x_ax.x, y_ax.x, z_ax.x, origin[0]),
        (x_ax.y, y_ax.y, z_ax.y, origin[1]),
        (x_ax.z, y_ax.z, z_ax.z, origin[2]),
        (0.0, 0.0, 0.0, 1.0),
    ))


def add_haiden_roof_mechanisms(ctx, hg: bpy.types.Object, W: float, D: float, z_eave: float, z_ridge: float, GeoCls) -> bpy.types.Object:
    """Trang bị Giáp Sống Nóc Hộp Số Đồng–Thép, `4` Mũi Khoan Đại `Onigawara`, `4` Mũi Khoan Đao Góc & Ống Thủy Lực Đồng Đỏ trên mái Bái điện!"""
    Gm = GeoCls()
    hw, hd = W * 0.5, D * 0.5

    # 1) Hộp sống lưng thép tán đinh + gờ đồng ôm 3 bánh răng nóc mái (`lx = -4.05..+4.05, lz = z_ridge`)
    Gm.box((0.0, 0.0, z_ridge + 0.14), (8.20, 0.62, 0.46), "gunmetal", c=0.03)
    Gm.box((0.0, 0.0, z_ridge + 0.40), (8.36, 0.72, 0.10), "brass_gold", c=0.02)
    for xp in (-3.6, -1.915, 0.0, 1.915, 3.6):
        Gm.box((xp, 0.0, z_ridge + 0.55), (0.28, 0.56, 0.45), "gunmetal", c=0.02)
        Gm.cyl(Matrix.Translation((xp, 0.0, z_ridge + 0.55)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
               0.14, 0.14, -0.34, 0.34, 12, "brass_gold")

    # 2) 2 Mũi Khoan Đại `Onigawara` phóng vươn hẳn ra ngoài 2 đầu bờ nóc chính Irimoya + 2 Tháp Mũi Khoan Đứng trên nóc!
    for sgn in (-1.0, 1.0):
        M_oni = _dir_matrix((sgn * 5.02, 0.0, z_ridge + 0.46), Vector((sgn * 1.0, 0.0, 0.26)))
        add_helical_auger_drill(
            Gm, M_oni, length=2.20, r_core=0.125, r_flute=0.145,
            n_turns=5.5, n_slices=42, seg=18, mat_flute="brass_gold", mat_core="steel_bright",
            gear_node_fracs=(0.16,),
        )
        add_helical_auger_drill(
            Gm, Matrix.Translation((sgn * 3.45, 0.0, z_ridge + 0.72)),
            length=1.45, r_core=0.075, r_flute=0.092,
            n_turns=4.5, n_slices=32, seg=16, mat_flute="brass_gold", mat_core="gunmetal",
        )

    # 3) Mũi khoan đỉnh đầu hồi Chidori (đúng đỉnh đầu đao ly = -7.05) & mũi khoan đỉnh vòm Karahafu!
    M_chid = _dir_matrix((0.0, -7.05, 17.32), Vector((0.0, -1.0, 0.26)))
    add_helical_auger_drill(
        Gm, M_chid, length=1.85, r_core=0.105, r_flute=0.125,
        n_turns=5.0, n_slices=36, seg=16, mat_flute="brass_gold", mat_core="copper_pipe",
        gear_node_fracs=(0.18,),
    )
    M_kara = _dir_matrix((0.0, -7.32, 12.48), Vector((0.0, -1.0, 0.24)))
    add_helical_auger_drill(
        Gm, M_kara, length=1.45, r_core=0.085, r_flute=0.102,
        n_turns=4.5, n_slices=32, seg=16, mat_flute="brass_gold", mat_core="steel_bright",
    )

    # 4) 4 Mũi khoan lớn vươn hẳn ra khỏi 4 góc đao mái chính + 4 đường ống đồng đỏ kẹp đai chạy dọc sống hông mái lên hộp số nóc!
    over = 1.70
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            p_hip_top = Vector((sx * 3.85, 0.0, z_ridge + 0.16))
            p_hip_eave = Vector((sx * (hw + over - 0.02), sy * (hd + over - 0.02), z_eave + 0.42))
            Gm.tube([p_hip_top, p_hip_top.lerp(p_hip_eave, 0.5) + Vector((0.0, 0.0, -0.28)), p_hip_eave], 0.095, 10, "copper_pipe")
            for uf in (0.25, 0.55, 0.82):
                pc = p_hip_top.lerp(p_hip_eave, uf) + Vector((0.0, 0.0, -0.28 * math.sin(math.pi * uf)))
                Gm.cyl(Matrix.Translation(pc), 0.135, 0.135, -0.05, 0.05, 10, "brass_gold")
            M_eave_drill = _dir_matrix((p_hip_eave.x, p_hip_eave.y, p_hip_eave.z), Vector((sx * 0.82, sy * 0.82, 0.30)))
            add_helical_auger_drill(
                Gm, M_eave_drill, length=1.55, r_core=0.082, r_flute=0.098,
                n_turns=4.5, n_slices=32, seg=14, mat_flute="brass_gold", mat_core="steel_bright",
                gear_node_fracs=(0.15,),
            )

    return Gm.build(ctx, "CW_haiden_roof_drills", hg, uv=0.85, smooth=True)


def build_clockwork_belfry(
    ctx,
    mon: bpy.types.Object,
    belfry_xy: tuple[float, float],
    z_court: float,
    GeoCls,
    group_fn,
    rk_mod,
    uv_box_fn,
) -> bpy.types.Object:
    """Lầu chuông cơ khí (`KY_belfry_grp`): chân váy giáp thép–đồng tán đinh, chuông đồng treo dưới trục vít & bánh răng vương miện `CW_g_belfry_crown`,
    mái giáp kim loại `KY_belfry_roof` cắm mũi khoan đỉnh thẳng đứng cao `1,65 m`!"""
    bg = group_fn(ctx, "KY_belfry_grp", mon, location=(belfry_xy[0], belfry_xy[1], z_court), rz=0.0)
    G = GeoCls()
    G.box((0.0, 0.0, 0.16), (3.16, 3.16, 0.32), "gunmetal", c=0.04)
    lo, hi, z0, z1 = 1.40, 1.08, 0.32, 1.96
    for k in range(4):
        Rm = Matrix.Rotation(k * math.pi * 0.5, 4, "Z")
        n = 10
        for i in range(n):
            t0, t1 = i / float(n), (i + 0.92) / float(n)
            p = [(-lo + 2 * lo * t0, -lo, z0), (-lo + 2 * lo * t1, -lo, z0),
                 (-hi + 2 * hi * t1, -hi, z1), (-hi + 2 * hi * t0, -hi, z1)]
            G.face([G.bm.verts.new(Rm @ Vector(q)) for q in p], "gunmetal" if i % 2 == 0 else "aged_bronze")
        for z_b, r_b in ((z0 + 0.06, lo + 0.01), (z1 - 0.05, hi + 0.02)):
            G.beam(Rm @ Vector((-r_b, -r_b, z_b)), Rm @ Vector((r_b, -r_b, z_b)), 0.11, 0.11, "brass_gold")
    G.box((0.0, 0.0, z1 + 0.06), (2.56, 2.56, 0.12), "gunmetal", c=0.02)
    for x in (-0.96, 0.96):
        for y in (-0.96, 0.96):
            G.cyl(Matrix.Translation((x, y, 0.0)), 0.12, 0.12, z1, 3.58, 12, "gunmetal")
            for zc in (z1 + 0.18, 2.75, 3.38):
                G.cyl(Matrix.Translation((x, y, 0.0)), 0.15, 0.15, zc, zc + 0.08, 12, "brass_gold")
    for (p, q) in (((-1.22, -1.22), (1.22, -1.22)), ((1.22, -1.22), (1.22, 1.22)),
                   ((1.22, 1.22), (-1.22, 1.22)), ((-1.22, 1.22), (-1.22, -1.22))):
        G.beam((p[0], p[1], 3.48), (q[0], q[1], 3.48), 0.16, 0.18, "brass_warm")

    # Mũi khoan đỉnh thẳng đứng trên chóp mái Lầu chuông + 4 mũi khoan nhỏ ở 4 góc đao!
    add_helical_auger_drill(
        G, Matrix.Translation((0.0, 0.0, 4.78)),
        length=1.65, r_core=0.075, r_flute=0.095, n_turns=5.5, n_slices=36, seg=16,
        mat_flute="brass_gold", mat_core="steel_bright", gear_node_fracs=(0.18,),
    )
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            M_bc = _dir_matrix((sx * 1.82, sy * 1.82, 3.62), Vector((sx, sy, 0.30)))
            add_helical_auger_drill(
                G, M_bc, length=0.68, r_core=0.035, r_flute=0.045,
                n_turns=3.5, n_slices=24, seg=12, mat_flute="brass_gold", mat_core="copper_pipe",
            )
    G.build(ctx, "KY_belfry_frame", bg, uv=0.9)

    Gb = GeoCls()
    Gb.lathe(
        Matrix.Translation((0.0, 0.0, 2.12)),
        [(0.0, 0.96), (0.20, 0.96), (0.34, 0.88), (0.40, 0.60), (0.44, 0.20), (0.50, 0.02), (0.45, 0.0)],
        18, "brass_warm",
    )
    add_toothed_collar(Gb, Matrix.Translation((0.0, 0.0, 2.52)), 0.41, 0.49, -0.04, 0.04, 18, "brass_gold", "copper_pipe")
    add_helical_auger_drill(
        Gb, Matrix.Translation((0.0, 0.0, 3.05)),
        length=0.55, r_core=0.055, r_flute=0.045, n_turns=3.0, n_slices=20, seg=12,
        mat_flute="brass_gold", mat_core="steel_bright",
    )
    Gb.build(ctx, "KY_belfry_bell", bg, uv=1.0, smooth=True)

    rm = [ctx.mats["roof_tile"], ctx.mats["roof_trim"], ctx.mats["brass_gold"]]
    roof = rk_mod.build_irimoya_roof(
        "KY_belfry_roof", width=2.34, depth=2.34, eave_z=z_court + 3.56, ridge_z=z_court + 4.82,
        overhang=0.78, gable_frac=0.55, tile_pitch=0.26, fascia_h=0.22, onigawara_h=0.44,
        mats=rm, scene=ctx.scene,
    )
    roof.location = (0.0, 0.0, -z_court)
    roof.parent = bg
    uv_box_fn(roof.data, 0.7)
    return bg


def build_clockwork_chozuya(
    ctx,
    mon: bpy.types.Object,
    chozuya_xy: tuple[float, float],
    z_court: float,
    GeoCls,
    group_fn,
) -> bpy.types.Object:
    """Nhà rửa tay Chozuya Cơ Khí (`KY_chozuya_grp`): mái giáp đồng–thép gân nổi gắn 2 mũi khoan đầu nóc,
    4 cột trụ đốt bánh răng và bồn cơ khí nối ống đồng từ bánh xe tuabin `CW_g_chozuya_turbine`!"""
    cg = group_fn(ctx, "KY_chozuya_grp", mon, location=(chozuya_xy[0], chozuya_xy[1], z_court), rz=0.0)
    G = GeoCls()
    G.box((0.0, 0.0, 0.09), (3.08, 2.48, 0.18), "gunmetal", c=0.03)
    for x in (-1.26, 1.26):
        for y in (-0.96, 0.96):
            M_col = Matrix.Translation((x, y, 0.0))
            G.cyl(M_col, 0.095, 0.090, 0.18, 2.96, 12, "copper_pipe")
            for zc in (0.72, 1.45, 2.18, 2.76):
                add_toothed_collar(G, M_col, 0.10, 0.145, zc, zc + 0.07, 10, "brass_gold", "gunmetal")
    for y in (-0.96, 0.96):
        G.beam((-1.48, y, 2.86), (1.48, y, 2.86), 0.13, 0.13, "gunmetal")
    for x in (-1.26, 1.26):
        G.beam((x, -1.12, 2.86), (x, 1.12, 2.86), 0.12, 0.12, "brass_gold")

    # Mái giáp tấm thép–đồng lợp gân cơ khí + hộp sống nóc + 2 mũi khoan đồng đầu nóc!
    for s in (-1.0, 1.0):
        x = -1.72
        idx_r = 0
        while x <= 1.73:
            G.beam((x, s * 1.52, 2.72), (x, 0.0, 3.58), 0.088, 0.065,
                   "gunmetal" if idx_r % 2 == 0 else "brass_warm")
            x += 0.122
            idx_r += 1
        G.beam((-1.78, s * 1.48, 2.74), (1.78, s * 1.48, 2.74), 0.09, 0.09, "brass_gold")
    G.box((0.0, 0.0, 3.64), (3.65, 0.24, 0.18), "brass_gold", c=0.02)
    for sgn in (-1.0, 1.0):
        M_cd = _dir_matrix((sgn * 1.82, 0.0, 3.66), Vector((sgn, 0.0, 0.22)))
        add_helical_auger_drill(
            G, M_cd, length=0.75, r_core=0.048, r_flute=0.060,
            n_turns=4.0, n_slices=24, seg=14, mat_flute="brass_gold", mat_core="steel_bright",
        )

    # Hàng rào bánh răng & ống đồng 3 phía
    for (p, q) in (((-1.30, 1.05), (1.30, 1.05)), ((-1.30, -1.05), (-1.30, 1.05)), ((1.30, -1.05), (1.30, 1.05))):
        d = Vector((q[0] - p[0], q[1] - p[1], 0.0))
        n_bars = int(d.length / 0.16)
        for i in range(n_bars + 1):
            pt = Vector((p[0], p[1], 0.0)) + d * (i / max(1, n_bars))
            G.cyl(Matrix.Translation((pt.x, pt.y, 0.0)), 0.028, 0.028, 0.18, 0.96, 8, "brass_warm")
        for zb in (0.46, 0.92):
            G.beam((p[0], p[1], zb), (q[0], q[1], zb), 0.06, 0.06, "gunmetal")
    G.build(ctx, "KY_chozuya_frame", cg, uv=1.1)

    Gb = GeoCls()
    Gb.box((0.0, 0.0, 0.32), (1.12, 0.62, 0.34), "gunmetal", c=0.03)
    Gb.chamfer_box(Matrix.Translation((0.0, 0.0, 0.76)), 0.78, 0.42, 0.26, 0.04, "aged_bronze")
    Gb.box((0.0, 0.0, 1.01), (1.34, 0.60, 0.03), "water")
    # Ống đồng dẫn từ trục bánh xe tuabin `CW_g_chozuya_turbine` (tại y = +1.20 cục bộ, z = 1.45) rót vào bồn!
    Gb.tube([(0.0, 1.20, 1.45), (0.0, 0.78, 1.45), (0.0, 0.42, 1.26), (0.0, 0.18, 1.08)], 0.058, 10, "copper_pipe")
    Gb.cyl(Matrix.Translation((0.0, 1.20, 1.45)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"), 0.12, 0.12, -0.18, 0.18, 12, "steel_bright")
    Gb.build(ctx, "KY_chozuya_basin", cg, uv=1.0)
    return cg
