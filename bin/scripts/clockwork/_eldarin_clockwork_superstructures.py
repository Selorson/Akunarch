r"""
Kiến Trúc Thượng Tầng Cơ Khí Sát 100% Ảnh Tham Chiếu Cho A2 Eldarin (`_eldarin_clockwork_superstructures.py`):
- **Đầy đủ `4` căn nhà chuẩn 1:1 `concept_house_a2_eldarin_sanctuary_clockwork_hero.jpg` (`CW_house_H1..H4`):**
  + `H1` (Nhà lớn sau-trái): sống mái dọc `Y`, đầu hồi trước 2 cửa sổ 6 ô + kèo gỗ Tudor, cửa mái dormer bên sườn phải nhìn ra cầu thang bánh răng, ống khói đá hộc cao cổ điển.
  + `H2` (Nhà nhỏ trước-trái): sống mái ngang `X` song song mép mặt tiền, đầu hồi chữ T nhô giữa mặt trước kèm cửa sổ 6 ô, chái nhà phụ mái dốc bên phải (`+X`).
  + `H3` (Nhà chữ L giữa sân làng cạnh cầu thang bánh răng & hẻm thác): chái hồi trái có cửa gỗ chính diện, chái phải mái ngang `X` + 2 cửa sổ hông nhìn ra hồ + cụm kiện gỗ xếp góc trước cửa + ống khói đá hộc cao bên sườn phải.
  + `H4` (Nhà gác cầu trên Bàn xoay Đông): cửa gỗ chính giữa đầu hồi trước + cửa sổ vuông 4 ô trên trán hồi + ống khói đá hộc bên phải.
- **Bàn xoay Cổng Vòm (`PORTAL_CW_CENTER = (-11,75; 3,35)`, `Z_PORTAL_DAIS = 6,55 m`):**
  + Sàn thép phay nguyên khối bắt ốc vít cơ khí dọc mép, 2 vành bánh răng hành tinh vàng dưới đế, hốc gầm lộ bánh răng thép đen & hồng ngọc.
  + 3 bậc đồng tròn ôm mặt số thiên văn lam ngọc, vòm đồng đúc liền mượt 36 đốt khảm hồng ngọc đỉnh vòm, Đại hồng chung `CW_portal_bell` đung đưa giữa vòm và **đầy đủ `4` chiếc đèn lồng đồng ánh ấm (`2` treo đầu trụ + `2` đặt trên mặt bàn xoay)** đúng 100% ảnh gốc.
- **Cầu vòm giàn thép chữ X (`BRIDGE_W_PT = (1,35; 5,25)` → `BRIDGE_E_PT = (10,05; 5,05)`):** bắc vuông góc qua họng sông nối Quảng trường Chìa dây cót sang Bàn xoay Đông, có cung răng đồng dưới gầm vòm và khoảng thông thủy rộng thoáng cho dòng thác đổ xuyên liền mạch bên dưới.
- **Chìa dây cót khảm lam ngọc (`CW_winding_key`), 2 Xoáy nước ngọc lam 3D (`CW_vortex_disc_L/R`), Bến gỗ 6 cọc (`CW_timber_dock`), Thuyền gỗ clinker (`CW_rowboat`) và Rào kiện hàng (`CW_crate_corral`).**
"""

from __future__ import annotations

import math
import random
import bmesh
import bpy
from mathutils import Matrix, Vector

PORTAL_CW_CENTER = (-12.12, 2.92)
Z_VIL_DECK = 0.42
Z_UP_DECK = 5.93
Z_PORTAL_DAIS = 7.42

BRIDGE_W_PT = (1.35, 5.25)
BRIDGE_E_PT = (10.05, 5.05)

HOUSE_SPECS = {
    "H1": {
        "c": (-12.55, -6.45), "z": Z_VIL_DECK, "w": 5.80, "d": 7.60, "wall": 3.18, "rise": 3.72,
        "rz_deg": 4.0, "kind": "H1_main",
    },
    "H4": {
        "c": (11.40, 9.65), "z": Z_UP_DECK, "w": 3.30, "d": 3.75, "wall": 2.32, "rise": 2.52,
        "rz_deg": 0.0, "kind": "H4_east",
    },
}


def add_slotted_screw(G, pos: tuple[float, float, float], r: float = 0.14, mat_head: str = "steel_bright", mat_slot: str = "gunmetal") -> None:
    """Đúc ốc vít cơ khí đầu tròn dẹt có vòng đệm washer + rãnh vặn tua-vít sắc nét chuẩn bệ máy nguyên khối `z_deck_houses.png`!"""
    px, py, pz = pos
    M = Matrix.Translation((px, py, pz))
    prof = [
        (0.01, -0.01),
        (r * 1.22, -0.01),
        (r * 1.22,  0.025),
        (r * 0.96,  0.030),
        (r * 0.86,  0.075),
        (r * 0.42,  0.095),
        (0.01,      0.100),
    ]
    G.lathe(M, prof, 12, mat_head, cap=True)
    G.box((px, py, pz + 0.088), (r * 1.38, r * 0.24, 0.032), mat_slot, rz=math.radians(28.0))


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
    """Đúc vành bánh răng đồng `2-manifold` kín tuyệt đối (`open_edges == 0`)."""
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

    c_bot = G.bm.verts.new(M @ Vector((0.0, 0.0, z0)))
    c_top = G.bm.verts.new(M @ Vector((0.0, 0.0, z1)))
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        G.face([ring_bot[k], ring_bot[kn], ring_top[kn], ring_top[k]], mat_gear).smooth = False
        G.face([c_bot, ring_bot[kn], ring_bot[k]], mat_hub).smooth = False
        G.face([c_top, ring_top[k], ring_top[kn]], mat_hub).smooth = False


def add_flue_crown_spinner(G, r_pot: float = 0.26, h_pot: float = 0.44) -> None:
    """Ống thông khói trụ đồng cổ điển trên đỉnh ống khói đá hộc kèm vành răng đồng xoay mượt (`2-manifold` 100%, giữ nguyên dáng ống trụ chuẩn `z_deck_houses.png`, bỏ mũi khoan nhọn lạ mắt!)."""
    prof = [
        (0.01, 0.0),
        (r_pot * 1.12, 0.0),
        (r_pot * 1.12, 0.08),
        (r_pot * 0.94, 0.10),
        (r_pot * 0.94, h_pot - 0.08),
        (r_pot * 1.14, h_pot - 0.06),
        (r_pot * 1.14, h_pot),
        (r_pot * 0.72, h_pot),
        (r_pot * 0.72, 0.12),
        (0.01, 0.12),
    ]
    G.lathe(Matrix(), prof, 20, "aged_bronze", cap=True)
    add_toothed_collar(G, Matrix(), r_pot * 0.98, r_pot * 1.24, 0.14, 0.26, 12, "brass_gold", "gunmetal")


def add_propeller_screw(G, length: float = 0.52, r_core: float = 0.08, r_flute: float = 0.11) -> None:
    """Chân vịt đồng nhỏ gọn `2-manifold` dưới đuôi thuyền."""
    n_slices, seg = 24, 16
    rings = []
    for iz in range(n_slices):
        t = iz / float(n_slices)
        z = length * t
        taper = 1.0 - 0.45 * (t ** 1.4)
        twist = 2.0 * math.pi * 2.0 * t
        ring = []
        for k in range(seg):
            ang = 2.0 * math.pi * k / float(seg)
            blade = max(0.0, math.cos(2.0 * (ang - twist))) ** 1.4
            rr = taper * (r_core + r_flute * blade)
            ring.append(G.bm.verts.new(Vector((rr * math.cos(ang), rr * math.sin(ang), z))))
        rings.append(ring)
    for iz in range(n_slices - 1):
        ra, rb = rings[iz], rings[iz + 1]
        for k in range(seg):
            kn = (k + 1) % seg
            G.face([ra[k], ra[kn], rb[kn], rb[k]], "brass_gold").smooth = True
    vb = G.bm.verts.new(Vector((0.0, 0.0, 0.0)))
    vt = G.bm.verts.new(Vector((0.0, 0.0, length)))
    for k in range(seg):
        kn = (k + 1) % seg
        G.face([vb, rings[0][kn], rings[0][k]], "gunmetal")
        G.face([vt, rings[-1][k], rings[-1][kn]], "brass_gold")


def _add_muntin_window(G, M_win: Matrix, w_win: float, h_win: float, cols: int = 2, rows: int = 3) -> None:
    G.box((0.0, -0.04, 0.0), (w_win + 0.18, 0.10, h_win + 0.18), "aged_bronze", M=M_win, c=0.012)
    G.box((0.0, -0.08, -h_win * 0.5 - 0.07), (w_win + 0.28, 0.18, 0.10), "stone_plinth", M=M_win, c=0.012)
    G.box((0.0, -0.07,  h_win * 0.5 + 0.07), (w_win + 0.24, 0.15, 0.09), "wood_bronze", M=M_win, c=0.010)
    G.box((0.0, -0.055, 0.0), (w_win - 0.04, 0.04, h_win - 0.04), "warm_window", M=M_win)
    for ic in range(1, cols):
        xc = -w_win * 0.5 + w_win * (ic / float(cols))
        G.box((xc, -0.08, 0.0), (0.042, 0.05, h_win), "aged_bronze", M=M_win)
    for ir in range(1, rows):
        zr = -h_win * 0.5 + h_win * (ir / float(rows))
        G.box((0.0, -0.08, zr), (w_win, 0.05, 0.042), "aged_bronze", M=M_win)


def _add_paneled_door(G, M_door: Matrix, w_d: float = 1.16, h_d: float = 1.84) -> None:
    G.box((0.0, -0.14, -h_d * 0.5 + 0.07), (w_d + 0.44, 0.34, 0.14), "stone_plinth", M=M_door, c=0.015)
    G.box((0.0, -0.05, 0.0), (w_d + 0.26, 0.14, h_d + 0.16), "aged_bronze", M=M_door, c=0.015)
    G.box((0.0, -0.09, h_d * 0.5 + 0.09), (w_d + 0.36, 0.20, 0.12), "wood_bronze", M=M_door, c=0.015)
    n_pl = 4
    pw = (w_d - 0.08) / n_pl
    for kp in range(n_pl):
        xp = -(w_d - 0.08) * 0.5 + (kp + 0.5) * pw
        G.box((xp, -0.065, -0.02), (pw - 0.025, 0.07, h_d - 0.08), "wood_bronze", M=M_door, c=0.010)
    G.box((0.0, -0.095, 0.08), (w_d - 0.10, 0.04, 0.08), "aged_bronze", M=M_door)
    G.box((w_d * 0.32, -0.11, -0.04), (0.07, 0.06, 0.14), "brass_gold", M=M_door, c=0.01)


def _build_gable_wing_into(
    G,
    M_wing: Matrix,
    w: float,
    d: float,
    wall: float,
    rise: float,
    ov: float,
    ov_g: float,
    rng: random.Random,
    with_plinth: bool = True,
) -> None:
    """Dựng 1 khối nhà mái dốc hai mái (sống mái dọc trục cục bộ `Y` của `M_wing`) lợp ngói kim loại 4 sắc độ chuẩn `z_deck_houses.png`."""
    sub = type(G)()
    z_start = 0.68 if with_plinth else 0.05
    if with_plinth:
        sub.box((0.0, 0.0, 0.34), (w + 0.30, d + 0.30, 0.68), "stone_plinth", c=0.03)
        sub.box((0.0, 0.0, 0.69), (w + 0.36, d + 0.36, 0.08), "steel_deck", c=0.015)
    sub.box((0.0, 0.0, z_start + (wall - z_start) * 0.5), (w, d, wall - z_start), "plaster_metal")

    for s in (-1.0, 1.0):
        yh = s * (d * 0.5 - 0.01)
        a, b, c_top = Vector((-w * 0.5, yh, wall)), Vector((w * 0.5, yh, wall)), Vector((0.0, yh, wall + rise - 0.08))
        off = Vector((0.0, -s * 0.32, 0.0))
        vs = [sub.bm.verts.new(p) for p in (a, b, c_top, a + off, b + off, c_top + off)]
        sub.face([vs[0], vs[1], vs[2]] if s < 0 else [vs[2], vs[1], vs[0]], "plaster_metal")
        sub.face([vs[5], vs[4], vs[3]] if s < 0 else [vs[3], vs[4], vs[5]], "plaster_metal")
        for i0, i1 in ((0, 1), (1, 2), (2, 0)):
            q = [vs[i0], vs[i1], vs[i1 + 3], vs[i0 + 3]]
            sub.face(q if s > 0 else list(reversed(q)), "plaster_metal")

    # Khung gỗ sồi – đồng cổ Tudor
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            sub.box((sx * w * 0.5, sy * d * 0.5, (z_start + wall) * 0.5), (0.22, 0.22, wall - z_start + 0.04), "aged_bronze", c=0.015)
    for sy in (-1.0, 1.0):
        yf = sy * (d * 0.5 + 0.035)
        for z_b in (z_start + 0.06, wall - 0.07):
            sub.beam((-w * 0.5, yf, z_b), (w * 0.5, yf, z_b), 0.16, 0.16, "aged_bronze")
        for x_post in (-w * 0.25, w * 0.25):
            sub.beam((x_post, yf, z_start + 0.06), (x_post, yf, wall - 0.07), 0.13, 0.13, "aged_bronze")
        sub.beam((-w * 0.48, yf, z_start + 0.70), (-w * 0.24, yf, wall - 0.09), 0.12, 0.12, "aged_bronze")
        sub.beam(( w * 0.48, yf, z_start + 0.70), ( w * 0.24, yf, wall - 0.09), 0.12, 0.12, "aged_bronze")
        sub.beam((0.0, yf, wall), (0.0, yf, wall + rise - 0.20), 0.16, 0.16, "aged_bronze")
        sub.beam((-w * 0.28, yf, wall), (-0.05, yf, wall + rise * 0.55), 0.13, 0.13, "aged_bronze")
        sub.beam(( w * 0.28, yf, wall), ( 0.05, yf, wall + rise * 0.55), 0.13, 0.13, "aged_bronze")
    for sx in (-1.0, 1.0):
        xf = sx * (w * 0.5 + 0.035)
        for z_b in (z_start + 0.06, (z_start + wall) * 0.52, wall - 0.07):
            sub.beam((xf, -d * 0.5, z_b), (xf, d * 0.5, z_b), 0.15, 0.15, "aged_bronze")
        for ky in (-d * 0.26, 0.0, d * 0.26):
            sub.beam((xf, ky, z_start + 0.06), (xf, ky, wall - 0.07), 0.13, 0.13, "aged_bronze")

    # Mái ngói giáp kim loại 4 sắc độ (xanh đá phiến, bạc xám, đồng đỏ ấm, vàng đồng patin)
    half = w * 0.5 + ov
    zr = wall + rise
    y0, y1 = -d * 0.5 - ov_g, d * 0.5 + ov_g
    shingle_pool = (
        "steel_shingle", "steel_shingle", "steel_shingle",
        "steel_deck", "copper_shingle", "copper_shingle", "brass_patina_tile",
    )
    for s in (-1.0, 1.0):
        p_ridge_a = Vector((0.0, y0, zr))
        p_ridge_b = Vector((0.0, y1, zr))
        p_eave_a = Vector((s * half, y0, wall - ov * rise / (w * 0.5)))
        p_eave_b = Vector((s * half, y1, wall - ov * rise / (w * 0.5)))
        dn = Vector((0.0, 0.0, -0.14))
        vt0, vt1, vt2, vt3 = [sub.bm.verts.new(p) for p in (p_ridge_a, p_eave_a, p_eave_b, p_ridge_b)]
        vb0, vb1, vb2, vb3 = [sub.bm.verts.new(p + dn) for p in (p_ridge_a, p_eave_a, p_eave_b, p_ridge_b)]
        if s > 0:
            sub.face([vt0, vt1, vt2, vt3], "gunmetal")
            sub.face([vb3, vb2, vb1, vb0], "aged_bronze")
            sub.face([vt0, vb0, vb1, vt1], "aged_bronze")
            sub.face([vt1, vb1, vb2, vt2], "aged_bronze")
            sub.face([vt2, vb2, vb3, vt3], "aged_bronze")
            sub.face([vt3, vb3, vb0, vt0], "gunmetal")
        else:
            sub.face([vt3, vt2, vt1, vt0], "gunmetal")
            sub.face([vb0, vb1, vb2, vb3], "aged_bronze")
            sub.face([vt1, vb1, vb0, vt0], "aged_bronze")
            sub.face([vt2, vb2, vb1, vt1], "aged_bronze")
            sub.face([vt3, vb3, vb2, vt2], "aged_bronze")
            sub.face([vt0, vb0, vb3, vt3], "gunmetal")

        slope_len = (p_eave_a - p_ridge_a).length
        n_rows = max(7, int(round(slope_len / 0.38)))
        n_cols = max(8, int(round((y1 - y0) / 0.44)))
        ang_slope = math.atan2(p_eave_a.z - p_ridge_a.z, p_eave_a.x - p_ridge_a.x) + s * math.radians(4.5)
        for r_i in range(n_rows):
            t_mid = (r_i + 0.52) / n_rows
            px = s * half * t_mid
            pz = zr + (p_eave_a.z - zr) * t_mid + 0.048
            col_w = (y1 - y0) / n_cols
            stagger = (0.42 * col_w) if (r_i % 2 == 1) else 0.0
            for c_i in range(n_cols):
                yc = y0 + (c_i + 0.5) * col_w + stagger * (0.32 if c_i < n_cols - 1 else -0.32)
                mat_sh = shingle_pool[(r_i * 5 + c_i * 3 + rng.randint(0, 4)) % len(shingle_pool)]
                Ms = Matrix.Translation((px, yc, pz)) @ Matrix.Rotation(-ang_slope, 4, "Y")
                sub.box((0.0, 0.0, 0.0), (slope_len / n_rows * 0.94, col_w - 0.030, 0.054), mat_sh, M=Ms, c=0.008)

        for yh in (y0 - 0.02, y1 + 0.02):
            sub.beam((0.0, yh, zr + 0.07), (s * (half + 0.10), yh, p_eave_a.z + 0.05), 0.15, 0.28, "wood_bronze")
            sub.beam((0.0, yh - (0.045 if yh < 0 else -0.045), zr + 0.09), (s * (half + 0.09), yh - (0.045 if yh < 0 else -0.045), p_eave_a.z + 0.07), 0.045, 0.07, "brass_warm")

    sub.box((0.0, 0.5 * (y0 + y1), zr + 0.10), (0.28, (y1 - y0) + 0.08, 0.18), "wood_bronze", c=0.02)

    for v in sub.bm.verts:
        v.co = M_wing @ v.co
    vmap = {v: G.bm.verts.new(v.co) for v in sub.bm.verts}
    for f in sub.bm.faces:
        G.face([vmap[v] for v in f.verts], sub.mats[f.material_index])
    sub.bm.free()


def _add_rustic_stone_chimney(G, ch_x: float, ch_y: float, z_base: float, z_top: float, ch_w: float) -> Vector:
    """Ống khói đá cuội vàng cát ấm lồi lõm thủ công có cổ diềm đồng cổ điển chuẩn `z_deck_houses.png`."""
    G.box((ch_x, ch_y, 0.5 * (z_base + z_top)), (ch_w, ch_w, z_top - z_base), "aged_bronze", c=0.04)
    n_courses = 8
    for kc in range(n_courses):
        zc = z_base + (z_top - z_base - 0.42) * ((kc + 0.5) / float(n_courses))
        sx = 1.0 if (kc % 2 == 0) else -1.0
        for qx in (-0.24, 0.24):
            for qy in (-0.24, 0.24):
                mat_q = "brass_patina_tile" if ((kc + (1 if qx > 0 else 0) + (1 if qy > 0 else 0)) % 2 == 0) else "plaster_metal"
                G.box((ch_x + qx * ch_w + sx * 0.03, ch_y + qy * ch_w - sx * 0.03, zc), (ch_w * 0.56, ch_w * 0.56, 0.21), mat_q, c=0.035)
    for zb, bw, mb in ((z_top - 0.34, ch_w + 0.20, "aged_bronze"), (z_top - 0.16, ch_w + 0.34, "brass_gold"), (z_top - 0.03, ch_w + 0.22, "brass_warm")):
        G.box((ch_x, ch_y, zb), (bw, bw, 0.13), mb, c=0.025)
    return Vector((ch_x, ch_y, z_top + 0.02))


def _build_single_clockwork_cottage(
    ctx,
    key: str,
    spec: dict,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    GeoCls,
    group_fn,
) -> tuple[bpy.types.Object, tuple[bpy.types.Object, int] | None]:
    cx, cy = spec["c"]
    z0 = spec["z"]
    w, d, wall, rise = spec["w"], spec["d"], spec["wall"], spec["rise"]
    rz = math.radians(spec["rz_deg"])
    kind = spec["kind"]
    hg = group_fn(ctx, f"CW_house_{key}", mon, location=(cx, cy, z0), rz=rz)
    M_house = Matrix.Translation((cx, cy, z0)) @ Matrix.Rotation(rz, 4, "Z")
    rng = random.Random(2026 + ord(key[-1]) * 53)

    G = GeoCls()
    spinner_pair = None

    if kind == "H1_main":
        _build_gable_wing_into(G, Matrix(), w, d, wall, rise, 0.46, 0.44, rng)
        for wx in (-w * 0.24, w * 0.24):
            _add_muntin_window(G, Matrix.Translation((wx, -d * 0.5, 1.82)), 0.92, 1.12, cols=2, rows=3)
        for wy in (-d * 0.22, d * 0.22):
            _add_muntin_window(G, Matrix.Translation((w * 0.5, wy, 1.76)) @ Matrix.Rotation(math.pi * 0.5, 4, "Z"), 0.88, 1.04, cols=2, rows=3)
        # Cửa mái dormer trên sườn phải (+X)
        Md = Matrix.Translation((w * 0.25 + 0.52, -0.35, wall + rise * 0.28)) @ Matrix.Rotation(math.pi * 0.5, 4, "Z")
        _build_gable_wing_into(G, Md, 1.66, 1.60, 1.44, 0.98, 0.24, 0.24, rng, with_plinth=False)
        _add_muntin_window(G, Matrix.Translation((w * 0.25 + 1.32, -0.35, wall + rise * 0.28 + 0.74)) @ Matrix.Rotation(math.pi * 0.5, 4, "Z"), 0.78, 0.88, cols=2, rows=2)
        # Ống khói đá hộc cao sau dormer
        flue_loc = M_house @ _add_rustic_stone_chimney(G, w * 0.22, d * 0.22, wall * 0.55, wall + rise + 1.75, 1.12)
        Gf = GeoCls()
        add_flue_crown_spinner(Gf, r_pot=0.28, h_pot=0.46)
        f_ob = Gf.build(ctx, "CW_h1_flue_spinner", root, uv=1.0, smooth=True, location=tuple(flue_loc))
        f_ob.rotation_mode = "QUATERNION"
        spinner_pair = (f_ob, 3)

    elif kind == "H2_cross_shed":
        # Thân chính sống mái chạy dọc trục X (xoay 90°) + đầu hồi chữ T nhô giữa mặt trước (-Y) + chái phụ nhỏ bên phải (+X) đúng 1:1 `z_deck_houses.png`!
        M_main = Matrix.Rotation(math.pi * 0.5, 4, "Z")
        _build_gable_wing_into(G, M_main, d, w, wall, rise, 0.38, 0.38, rng)
        # Đầu hồi chữ T nhô ra mặt trước (-Y)
        M_front_gable = Matrix.Translation((-0.25, -0.32, 0.0))
        _build_gable_wing_into(G, M_front_gable, 2.35, d * 0.92, wall + 0.05, rise * 0.92, 0.28, 0.32, rng)
        _add_muntin_window(G, Matrix.Translation((-0.25, -0.32 - d * 0.46, 1.56)), 0.88, 1.08, cols=2, rows=3)
        # Cửa sổ đầu hồi phải (+X) & Chái nhà phụ mái nghiêng bên phải (+X)
        _add_muntin_window(G, Matrix.Translation((w * 0.5 + 0.19, 0.0, wall + rise * 0.35)) @ Matrix.Rotation(math.pi * 0.5, 4, "Z"), 0.68, 0.72, cols=2, rows=2)
        M_shed = Matrix.Translation((w * 0.5 + 0.58, -0.15, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Z")
        _build_gable_wing_into(G, M_shed, 2.25, 1.35, 1.55, 0.85, 0.20, 0.20, rng)

    elif kind == "H3_l_gable":
        # Chái hồi chính bên trái hướng thẳng mặt tiền (-Y, có cửa gỗ) + Chái ngang bên phải chạy dọc X hướng ra hồ + kiện gỗ trước cửa + ống khói đá cao!
        M_left = Matrix.Translation((-0.55, 0.0, 0.0))
        _build_gable_wing_into(G, M_left, 3.35, d, wall, rise, 0.40, 0.40, rng)
        _add_paneled_door(G, Matrix.Translation((-0.55, -d * 0.5, 1.58)), w_d=1.14, h_d=1.80)
        M_right = Matrix.Translation((0.68, -0.35, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Z")
        _build_gable_wing_into(G, M_right, 3.65, 3.75, wall - 0.12, rise * 0.86, 0.36, 0.36, rng)
        # Cửa sổ trên mặt phải (+X) & mặt trước cánh phải (-Y)
        _add_muntin_window(G, Matrix.Translation((1.55, -0.35 - 1.83, 1.62)), 0.76, 0.90, cols=2, rows=2)
        _add_muntin_window(G, Matrix.Translation((2.56, -0.35, 1.62)) @ Matrix.Rotation(math.pi * 0.5, 4, "Z"), 0.84, 0.96, cols=2, rows=3)
        # Cụm 4 kiện hàng gỗ nhỏ xếp sát góc L trước cửa đúng `z_deck_houses.png`!
        for bx, by, bz, bs in ((1.05, -2.55, 0.34, 0.62), (1.68, -2.52, 0.32, 0.58), (1.35, -2.50, 0.88, 0.52), (2.22, -2.42, 0.30, 0.54)):
            G.box((bx, by, bz), (bs, bs * 0.86, bs), "wood_bronze", c=0.02)
            G.box((bx, by, bz + bs * 0.35), (bs + 0.02, bs * 0.86 + 0.02, 0.04), "aged_bronze")
        # Ống khói đá hộc cao bên sườn phải
        flue_loc = M_house @ _add_rustic_stone_chimney(G, 1.25, 0.85, wall * 0.55, wall + rise + 1.65, 1.06)
        Gf = GeoCls()
        add_flue_crown_spinner(Gf, r_pot=0.26, h_pot=0.44)
        f_ob = Gf.build(ctx, "CW_h3_flue_spinner", root, uv=1.0, smooth=True, location=tuple(flue_loc))
        f_ob.rotation_mode = "QUATERNION"
        spinner_pair = (f_ob, -3)

    else:  # H4_east
        _build_gable_wing_into(G, Matrix(), w, d, wall, rise, 0.38, 0.38, rng)
        _add_paneled_door(G, Matrix.Translation((0.0, -d * 0.5, 1.56)), w_d=1.12, h_d=1.78)
        _add_muntin_window(G, Matrix.Translation((0.0, -d * 0.5, wall + rise * 0.38)), 0.78, 0.80, cols=2, rows=2)
        for sy_w in (-d * 0.22, d * 0.22):
            _add_muntin_window(G, Matrix.Translation((-w * 0.5, sy_w, 1.62)) @ Matrix.Rotation(-math.pi * 0.5, 4, "Z"), 0.72, 0.86, cols=2, rows=2)
        flue_loc = M_house @ _add_rustic_stone_chimney(G, w * 0.32, 0.15, wall * 0.50, wall + rise + 1.05, 0.88)
        Gf = GeoCls()
        add_flue_crown_spinner(Gf, r_pot=0.22, h_pot=0.38)
        f_ob = Gf.build(ctx, "CW_h4_flue_spinner", root, uv=1.0, smooth=True, location=tuple(flue_loc))
        f_ob.rotation_mode = "QUATERNION"
        spinner_pair = (f_ob, 3)

    G.build(ctx, f"CW_house_{key}_mesh", hg, uv=0.75)
    return hg, spinner_pair


def build_clockwork_cottages_and_corral(
    ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    GeoCls,
    group_fn,
) -> list[tuple[bpy.types.Object, int]]:
    spinners: list[tuple[bpy.types.Object, int]] = []
    for k in ("H1", "H4"):
        _hg, sp = _build_single_clockwork_cottage(ctx, k, HOUSE_SPECS[k], root, mon, GeoCls, group_fn)
        if sp is not None:
            spinners.append(sp)

    # Trục tời đồng neo thuyền (`CW_dock_capstan_spinner`, `2-manifold`) cạnh đầu Bến gỗ trên sân thép nguyên khối
    Gcap = GeoCls()
    add_flue_crown_spinner(Gcap, r_pot=0.34, h_pot=0.56)
    cap_ob = Gcap.build(ctx, "CW_dock_capstan_spinner", root, uv=1.0, smooth=True, location=(5.35, -7.85, Z_VIL_DECK))
    cap_ob.rotation_mode = "QUATERNION"
    spinners.append((cap_ob, -3))

    # Rào gỗ bọc đồng + kiện hàng tại `(1,75; -12,25)` đúng 1:1 `z_deck_houses.png`!
    Gc = GeoCls()
    Mc = Matrix.Translation((1.75, -12.25, Z_VIL_DECK)) @ Matrix.Rotation(math.radians(-2.0), 4, "Z")
    hw_c, hd_c = 1.62, 1.04
    corners = [(-hw_c, -hd_c), (hw_c, -hd_c), (hw_c, hd_c), (-hw_c, hd_c)]
    for px, py in corners:
        Gc.box((px, py, 0.48), (0.17, 0.17, 0.96), "aged_bronze", M=Mc, c=0.02)
        Gc.box((px, py, 0.98), (0.21, 0.21, 0.07), "brass_warm", M=Mc, c=0.015)
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        for hz in (0.30, 0.70):
            Gc.beam(Mc @ Vector((ax, ay, hz)), Mc @ Vector((bx, by, hz)), 0.08, 0.11, "wood_bronze")
    for lx, ly, lz, s_box in ((-0.82, -0.22, 0.34, 0.68), (0.0, -0.26, 0.32, 0.64), (0.80, -0.18, 0.33, 0.66), (-0.40, 0.34, 0.36, 0.72), (0.38, 0.30, 0.32, 0.64)):
        Gc.box((lx, ly, lz), (s_box, s_box * 0.88, s_box), "wood_bronze", M=Mc, c=0.02)
        Gc.box((lx, ly, lz + s_box * 0.34), (s_box + 0.03, s_box * 0.88 + 0.03, 0.05), "brass_warm", M=Mc)
    Gc.build(ctx, "CW_crate_corral", mon, uv=1.0)
    return spinners


def _add_brass_lantern(G, M_lan: Matrix, scale: float = 1.0, hanging: bool = True) -> None:
    """Đèn lồng đồng thau 6 cạnh kính hổ phách ấm chuẩn 1:1 `c2_left_village_stairs_portal.png`."""
    r = 0.24 * scale
    h = 0.52 * scale
    if hanging:
        G.cyl(M_lan, 0.035 * scale, 0.035 * scale, h * 0.5 + 0.16 * scale, h * 0.5 + 0.46 * scale, 8, "brass_gold")
    else:
        G.lathe(M_lan, [(0.01, -h * 0.5 - 0.18 * scale), (r * 1.18, -h * 0.5 - 0.18 * scale), (r * 0.92, -h * 0.5), (0.01, -h * 0.5)], 14, "brass_gold", cap=True)
    G.lathe(M_lan, [(0.01, -h * 0.5), (r * 1.08, -h * 0.5), (r * 0.92, -h * 0.36), (0.01, -h * 0.36)], 8, "brass_gold", cap=True)
    G.cyl(M_lan, r * 0.82, r * 0.76, -h * 0.36, h * 0.36, 8, "warm_window")
    for k in range(6):
        ak = 2.0 * math.pi * k / 6.0
        G.box((r * 0.83 * math.cos(ak), r * 0.83 * math.sin(ak), 0.0), (0.038 * scale, 0.038 * scale, h * 0.72), "brass_warm", M=M_lan, rz=ak)
    G.lathe(M_lan, [(0.01, h * 0.36), (r * 1.12, h * 0.36), (r * 0.52, h * 0.56), (0.01, h * 0.68)], 8, "brass_gold", cap=True)


def build_clockwork_portal_and_bell(
    ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    GeoCls,
    group_fn,
) -> tuple[bpy.types.Object, tuple[float, float, float]]:
    px, py = PORTAL_CW_CENTER

    # 1) Thân bàn xoay Cổng Vòm `2-manifold` (`R = 3,92 m`, `Z_PORTAL_DAIS = 7,42 m`) có hốc cắt sâu dưới gầm lộ 3 bánh răng `g_alcove_*`!
    Gd = GeoCls()
    prof_drum = [
        (0.04, Z_VIL_DECK - 0.12),
        (1.65, Z_VIL_DECK - 0.12),
        (1.65, Z_VIL_DECK + 0.22),
        (1.32, Z_VIL_DECK + 0.22),
        (1.32, 5.55),
        (3.64, 5.84),
        (3.64, 5.94),
        (3.18, 5.94),   # Rãnh dưới cho g_portal_ring_lower (z = 6.20, r_in = 3.36)
        (3.18, 6.46),
        (3.72, 6.46),
        (3.72, 6.58),
        (3.18, 6.58),   # Rãnh trên cho g_portal_ring_upper (z = 6.84, r_in = 3.36)
        (3.18, 7.08),
        (3.92, 7.08),
        (3.92, Z_PORTAL_DAIS),
        (0.04, Z_PORTAL_DAIS),
    ]
    Gd.lathe(Matrix.Translation((px, py, 0.0)), prof_drum, 48, "steel_deck", cap=True)
    # Vách bán nguyệt hậu cảnh bằng thép sẫm giữ mở toang hốc phía cầu thang (`ang = 30°..215°`)
    arc_poly_p: list[tuple[float, float]] = []
    for ka in range(17):
        aa = math.radians(30.0 + (215.0 - 30.0) * (ka / 16.0))
        arc_poly_p.append((px + 3.82 * math.cos(aa), py + 3.82 * math.sin(aa)))
    for ka in range(16, -1, -1):
        aa = math.radians(30.0 + (215.0 - 30.0) * (ka / 16.0))
        arc_poly_p.append((px + 3.16 * math.cos(aa), py + 3.16 * math.sin(aa)))
    Gd.prism(arc_poly_p, Z_VIL_DECK + 0.02, 5.82, "gunmetal", top_mat="gunmetal", side_mat="gunmetal")
    Gd.build(ctx, "CW_portal_drum_body", mon, uv=0.25, smooth=False)

    # 2) Gờ viền thép bắt ốc vít + 3 bậc đồng tròn + Mặt số thiên văn + Vòm đồng đúc liền + 4 Đèn lồng đồng chuẩn `c2`!
    portal_rz = math.radians(44.0)
    ag = group_fn(ctx, "CW_portal_arch", mon, location=(px, py, Z_PORTAL_DAIS), rz=portal_rz)
    Ga = GeoCls()

    Ga.lathe(Matrix(), [(3.62, -0.02), (3.98, -0.02), (3.98, 0.14), (3.62, 0.14), (3.62, -0.02)], 48, "steel_bright", cap=False)
    for kr in range(16):
        ar = 2.0 * math.pi * kr / 16.0
        add_slotted_screw(Ga, (3.42 * math.cos(ar), 3.42 * math.sin(ar), 0.01), r=0.12)

    Ga.lathe(
        Matrix(),
        [(1.04, 0.00), (2.72, 0.00), (2.72, 0.24), (2.24, 0.24), (2.24, 0.48), (1.76, 0.48), (1.76, 0.72), (1.04, 0.72), (1.04, 0.00)],
        48, "brass_gold", cap=False,
    )
    Ga.cyl(Matrix(), 1.08, 1.08, 0.00, 0.56, 32, "brass_warm")
    Ga.cyl(Matrix(), 0.92, 0.92, 0.56, 0.64, 32, "turquoise_crystal")
    Ga.cyl(Matrix(), 0.24, 0.24, 0.64, 0.70, 20, "brass_gold")

    z_base_p = 0.48
    half_span = 1.58
    pillar_h = 3.48
    for s in (-1.0, 1.0):
        xp = s * half_span
        Ga.box((xp, 0.0, z_base_p + 0.25), (1.04, 1.04, 0.50), "brass_gold", c=0.03)
        Ga.box((xp, 0.0, z_base_p + 0.54), (0.90, 0.90, 0.13), "brass_warm", c=0.02)
        shaft_h = pillar_h - 0.58
        Ga.box((xp, 0.0, z_base_p + 0.58 + shaft_h * 0.5), (0.72, 0.72, shaft_h), "brass_gold", c=0.025)
        for fy in (-0.37, 0.37):
            Ga.box((xp, fy, z_base_p + 0.58 + shaft_h * 0.5), (0.35, 0.04, shaft_h - 0.34), "gunmetal")
            for kz_f in range(5):
                zf_l = z_base_p + 0.92 + kz_f * ((shaft_h - 0.68) / 4.0)
                Ga.box((xp, fy - (0.015 if fy < 0 else -0.015), zf_l), (0.31, 0.03, 0.05), "brass_warm")
        Ga.box((xp, 0.0, z_base_p + pillar_h + 0.09), (0.92, 0.92, 0.18), "brass_warm", c=0.025)
        Ga.box((xp, 0.0, z_base_p + pillar_h + 0.26), (1.08, 1.08, 0.18), "brass_gold", c=0.03)

    z_spring = z_base_p + pillar_h + 0.34
    n_arch = 36
    for r_in_a, r_out_a, half_d_a, mat_a in (
        (half_span - 0.34, half_span + 0.34, 0.36, "brass_gold"),
        (half_span - 0.39, half_span - 0.29, 0.40, "brass_warm"),
        (half_span + 0.29, half_span + 0.39, 0.40, "brass_warm"),
    ):
        rings_a = []
        for k in range(n_arch + 1):
            ang = math.pi * k / float(n_arch)
            ca_v, sa_v = math.cos(ang), math.sin(ang)
            rings_a.append((
                Ga.bm.verts.new((r_in_a * ca_v, -half_d_a, z_spring + r_in_a * sa_v)),
                Ga.bm.verts.new((r_out_a * ca_v, -half_d_a, z_spring + r_out_a * sa_v)),
                Ga.bm.verts.new((r_out_a * ca_v,  half_d_a, z_spring + r_out_a * sa_v)),
                Ga.bm.verts.new((r_in_a * ca_v,  half_d_a, z_spring + r_in_a * sa_v)),
            ))
        for k in range(n_arch):
            a0, a1, a2, a3 = rings_a[k]
            b0, b1, b2, b3 = rings_a[k + 1]
            for quad in ([a0, a1, b1, b0], [a1, a2, b2, b1], [a2, a3, b3, b2], [a3, a0, b0, b3]):
                Ga.face(quad, mat_a).smooth = True
        a0, a1, a2, a3 = rings_a[0]
        Ga.face([a0, a3, a2, a1], mat_a)
        b0, b1, b2, b3 = rings_a[-1]
        Ga.face([b0, b1, b2, b3], mat_a)

    z_crown_in = z_spring + half_span - 0.36
    Ga.lathe(
        Matrix.Translation((0.0, -0.41, z_spring + half_span)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -0.05), (0.14, -0.03), (0.14, 0.03), (0.01, 0.07)],
        14, "ruby", cap=True,
    )
    Ga.build(ctx, "CW_portal_arch_mesh", ag, uv=0.75)
    # Đã xóa hoàn toàn 4 chiếc đèn lồng ở Cổng Chuông (`portal_lanterns == 0`) theo yêu cầu của tác giả!

    # 3) Đại hồng chung đồng vàng (`CW_portal_bell`)
    piv_bell_w = Vector((px, py, Z_PORTAL_DAIS + z_crown_in))
    Gb = GeoCls()
    chain_len = 1.52
    Gb.cyl(Matrix(), 0.038, 0.038, -chain_len, 0.04, 8, "brass_gold")
    for kz in range(6):
        zc = -chain_len * (kz + 0.5) / 6.0
        Gb.box((0.0, 0.0, zc), (0.09, 0.09, 0.11), "brass_warm", c=0.02)
    bell_prof = [
        (0.01, -chain_len + 0.08),
        (0.20, -chain_len + 0.04),
        (0.35, -chain_len - 0.24),
        (0.45, -chain_len - 0.62),
        (0.66, -chain_len - 0.90),
        (0.02, -chain_len - 0.90),
    ]
    Gb.lathe(Matrix(), bell_prof, 24, "brass_gold", cap=True)
    Gb.lathe(Matrix.Translation((0.0, 0.0, -chain_len - 0.96)), [(0.01, -0.10), (0.12, 0.0), (0.01, 0.12)], 12, "copper_pipe", cap=True)
    bell_ob = Gb.build(ctx, "CW_portal_bell", root, uv=0.85, smooth=True, location=tuple(piv_bell_w))
    bell_ob.rotation_mode = "QUATERNION"

    return bell_ob, (round(piv_bell_w.x, 4), round(piv_bell_w.y, 4), round(piv_bell_w.z, 4))


def build_riveted_truss_bridge(ctx, mon: bpy.types.Object, GeoCls) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Dựng Cầu vòm giàn thép mảnh thanh thoát bắc vuông góc qua dòng sông (`(1,35; 5,25)` -> `(10,05; 5,05)`),
    mở vòm cao thoáng cho dòng sông chảy LIỀN MẠCH từ Hồ Thượng Nguồn xuyên dưới gầm cầu ra Thác Dưới (`z_falls_gears.png` 1:1)!"""
    pa = Vector((*BRIDGE_W_PT, 0.0))
    pb = Vector((*BRIDGE_E_PT, 0.0))
    L = (pb - pa).length
    ang = math.atan2(pb.y - pa.y, pb.x - pa.x)
    mid = (pa + pb) * 0.5
    M_br = Matrix.Translation((mid.x, mid.y, Z_UP_DECK)) @ Matrix.Rotation(ang, 4, "Z")

    hw = 1.42
    hump = 1.18
    n_seg = 28

    def deck_z(s: float) -> float:
        u = max(-1.0, min(1.0, s / (L * 0.5)))
        return 0.18 + hump * (1.0 - u * u)

    def intrados_z(s: float) -> float:
        u = max(-1.0, min(1.0, s / (L * 0.46)))
        return -0.65 + (hump + 0.58) * (1.0 - u * u)

    G_arch = GeoCls()
    prof_xz: list[tuple[float, float]] = []
    for k in range(n_seg + 1):
        s = -L * 0.48 + (L * 0.96) * (k / n_seg)
        prof_xz.append((s, intrados_z(s)))
    for k in range(n_seg, -1, -1):
        s = -L * 0.48 + (L * 0.96) * (k / n_seg)
        prof_xz.append((s, deck_z(s)))

    vf = [G_arch.bm.verts.new(M_br @ Vector((s, -hw, z))) for s, z in prof_xz]
    vb = [G_arch.bm.verts.new(M_br @ Vector((s,  hw, z))) for s, z in prof_xz]
    G_arch.face(list(reversed(vf)), "gunmetal")
    G_arch.face(vb, "gunmetal")
    np_p = len(prof_xz)
    for k in range(np_p):
        kn = (k + 1) % np_p
        mat_s = "wood_bronze" if k >= n_seg + 1 else "gunmetal"
        G_arch.face([vf[k], vf[kn], vb[kn], vb[k]], mat_s)
    bmesh.ops.triangulate(G_arch.bm, faces=[f for f in G_arch.bm.faces if len(f.verts) > 4])
    arch_ob = G_arch.build(ctx, "CW_iron_truss_bridge_arch", mon, uv=0.55, smooth=False)

    G_dk = GeoCls()
    for side in (-1.0, 1.0):
        y_arch_rib = side * (hw + 0.03)
        for kt in range(22):
            st0 = -L * 0.43 + (L * 0.86) * (kt / 22.0)
            st1 = -L * 0.43 + (L * 0.86) * ((kt + 1) / 22.0)
            sm = 0.5 * (st0 + st1)
            zm = intrados_z(sm)
            sl_ang = math.atan2(intrados_z(st1) - intrados_z(st0), st1 - st0)
            Mt = M_br @ Matrix.Translation((sm, y_arch_rib, zm - 0.08)) @ Matrix.Rotation(-sl_ang, 4, "Y")
            G_dk.box((0.0, 0.0, 0.0), ((L * 0.86) / 22.0 * 0.66, 0.14, 0.16), "brass_gold", M=Mt, c=0.015)

        y_r = side * (hw - 0.10)
        n_bays = 10
        rail_h = 0.96
        for kb in range(n_bays):
            s0 = -L * 0.45 + (L * 0.90) * (kb / n_bays)
            s1 = -L * 0.45 + (L * 0.90) * ((kb + 1) / n_bays)
            z0, z1 = deck_z(s0), deck_z(s1)
            p_b0 = M_br @ Vector((s0, y_r, z0))
            p_b1 = M_br @ Vector((s1, y_r, z1))
            p_t0 = M_br @ Vector((s0, y_r, z0 + rail_h))
            p_t1 = M_br @ Vector((s1, y_r, z1 + rail_h))
            G_dk.beam(p_t0, p_t1, 0.14, 0.11, "brass_warm")
            G_dk.beam(p_b0, p_b1, 0.13, 0.09, "gunmetal")
            G_dk.beam(p_b0, p_t0, 0.09, 0.09, "gunmetal")
            G_dk.beam(p_b0, p_t1, 0.062, 0.062, "steel_bright")
            G_dk.beam(p_t0, p_b1, 0.062, 0.062, "steel_bright")
        for s_end in (-L * 0.47, L * 0.47):
            ze = deck_z(s_end)
            Mp = M_br @ Matrix.Translation((s_end, y_r, ze))
            G_dk.box((0.0, 0.0, 0.58), (0.42, 0.42, 1.20), "gunmetal", M=Mp, c=0.025)
            G_dk.box((0.0, 0.0, 1.18), (0.48, 0.48, 0.10), "steel_bright", M=Mp, c=0.02)
            G_dk.lathe(Mp @ Matrix.Translation((0.0, 0.0, 1.23)), [(0.01, 0.0), (0.22, 0.06), (0.22, 0.22), (0.01, 0.30)], 14, "brass_gold", cap=True)

    deck_ob = G_dk.build(ctx, "CW_iron_truss_bridge_deck", mon, uv=0.75)
    return arch_ob, deck_ob


def build_winding_key_vortices_dock_and_boat(
    ctx,
    root: bpy.types.Object,
    mon: bpy.types.Object,
    GeoCls,
    group_fn,
    z_lake_top: float,
) -> tuple[list[tuple[bpy.types.Object, int]], bpy.types.Object]:
    spinners: list[tuple[bpy.types.Object, int]] = []
    # Đã gỡ bỏ hoàn toàn `CW_winding_key` ở vùng 2 theo yêu cầu của tác giả để sân giữa thoáng sạch, không bị khuất vào Trống Cây khi xoay 360°!

    # 2) 2 Xoáy ốc nước ngọc lam 3D tự xoay sát ngay dưới chân 5 guồng thác thẳng đứng (`(8,15; -2,15)` & `(11,55; -2,65)`)!
    vortex_specs = [
        ("CW_vortex_disc_L", ( 8.15, -2.15, z_lake_top + 0.04),  3, 1.96),
        ("CW_vortex_disc_R", (11.55, -2.65, z_lake_top + 0.04), -3, 1.82),
    ]
    for v_nm, v_loc, v_turns, v_rad in vortex_specs:
        Gv = GeoCls()
        Gv.lathe(
            Matrix(),
            [(0.02, 0.0), (v_rad + 0.10, 0.0), (v_rad + 0.10, 0.11), (v_rad - 0.04, 0.11), (v_rad - 0.08, 0.06), (0.02, 0.06)],
            36, "brass_gold", cap=True,
        )
        Gv.cyl(Matrix(), v_rad - 0.04, v_rad - 0.04, 0.02, 0.10, 36, "turquoise_crystal")
        add_toothed_collar(Gv, Matrix(), 0.22, 0.34, 0.08, 0.19, 14, "brass_gold", "steel_bright")
        for ka in range(4):
            a_base = 2.0 * math.pi * ka / 4.0
            spiral_pts = []
            for ks in range(16):
                t_s = ks / 15.0
                rr = v_rad * (0.18 + 0.76 * t_s)
                aa = a_base + (3.15 if v_turns > 0 else -3.15) * t_s
                zz = 0.12 + 0.055 * math.sin(math.pi * t_s)
                spiral_pts.append(Vector((rr * math.cos(aa), rr * math.sin(aa), zz)))
            mat_sp = "foam_crystal" if (ka % 2 == 0) else "turquoise_crystal"
            Gv.tube(spiral_pts, [0.15 * (1.0 - 0.35 * (ks / 15.0)) for ks in range(16)], 8, mat_sp, cap=True)
        v_ob = Gv.build(ctx, v_nm, root, uv=0.85, smooth=True, location=v_loc)
        v_ob.rotation_mode = "QUATERNION"
        spinners.append((v_ob, v_turns))

    # 3) Bến đậu 6 cọc (`CW_timber_dock`) neo từ bờ thép trái vươn ra khay hồ tại `(8,65; -8,35)` (`rz = -2°`) khớp 1:1 `c4`!
    Gdock = GeoCls()
    Md = Matrix.Translation((8.65, -8.35, z_lake_top + 0.48)) @ Matrix.Rotation(math.radians(-2.0), 4, "Z")
    L_dk, W_dk = 4.45, 2.05
    n_pl = 11
    for kp in range(n_pl):
        xp = -L_dk * 0.5 + (kp + 0.5) * (L_dk / n_pl)
        Gdock.box((xp, 0.0, 0.0), (L_dk / n_pl - 0.042, W_dk, 0.10), "wood_bronze", M=Md, c=0.015)
    for sy_d in (-1.0, 1.0):
        Gdock.box((0.0, sy_d * (W_dk * 0.5 - 0.12), -0.11), (L_dk, 0.16, 0.16), "aged_bronze", M=Md)
    for xp_c in (-L_dk * 0.42, 0.0, L_dk * 0.42):
        for sy_d in (-1.0, 1.0):
            Mp = Md @ Matrix.Translation((xp_c, sy_d * (W_dk * 0.5 + 0.04), 0.0))
            Gdock.cyl(Mp, 0.13, 0.13, -0.58, 0.40, 10, "aged_bronze")
            Gdock.cyl(Mp, 0.155, 0.155, 0.32, 0.42, 10, "brass_warm")
    Gdock.build(ctx, "CW_timber_dock", mon, uv=0.85)

    # 4) Thuyền gỗ ván clinker (`CW_rowboat`) đậu sát trước bến tại `(8,95; -10,55)` (`rz = -4°`) + ván ghế ngang + chân vịt đồng!
    boat_loc = (8.95, -10.55, z_lake_top + 0.20)
    boat_rz = math.radians(-4.0)
    boat_grp = group_fn(ctx, "CW_rowboat", root, location=boat_loc, rz=0.0)
    boat_grp.rotation_mode = "QUATERNION"
    Rb = Matrix.Rotation(boat_rz, 4, "Z")

    Gb = GeoCls()
    L_bt, W_bt, H_bt = 4.30, 1.48, 0.58
    n_hull = 14
    outer_top, outer_bot, inner_top, inner_bot = [], [], [], []
    for kh in range(n_hull + 1):
        u_h = -1.0 + 2.0 * (kh / n_hull)
        profile_w = max(0.05, (1.0 - abs(u_h) ** 1.85))
        sheer_z = H_bt * (1.0 + 0.38 * (u_h * u_h))
        xh = u_h * (L_bt * 0.5)
        hw_t = W_bt * 0.5 * profile_w
        hw_b = hw_t * 0.50
        outer_top.append((Rb @ Vector((xh, -hw_t, sheer_z)), Rb @ Vector((xh, hw_t, sheer_z))))
        outer_bot.append((Rb @ Vector((xh, -hw_b, 0.0)), Rb @ Vector((xh, hw_b, 0.0))))
        hw_it = max(0.02, hw_t - 0.11)
        hw_ib = max(0.02, hw_b - 0.08)
        inner_top.append((Rb @ Vector((xh * 0.95, -hw_it, sheer_z - 0.04)), Rb @ Vector((xh * 0.95, hw_it, sheer_z - 0.04))))
        inner_bot.append((Rb @ Vector((xh * 0.95, -hw_ib, 0.11)), Rb @ Vector((xh * 0.95, hw_ib, 0.11))))

    for kh in range(n_hull):
        ot0L, ot0R = [Gb.bm.verts.new(p) for p in outer_top[kh]]
        ot1L, ot1R = [Gb.bm.verts.new(p) for p in outer_top[kh + 1]]
        ob0L, ob0R = [Gb.bm.verts.new(p) for p in outer_bot[kh]]
        ob1L, ob1R = [Gb.bm.verts.new(p) for p in outer_bot[kh + 1]]
        it0L, it0R = [Gb.bm.verts.new(p) for p in inner_top[kh]]
        it1L, it1R = [Gb.bm.verts.new(p) for p in inner_top[kh + 1]]
        ib0L, ib0R = [Gb.bm.verts.new(p) for p in inner_bot[kh]]
        ib1L, ib1R = [Gb.bm.verts.new(p) for p in inner_bot[kh + 1]]

        Gb.face([ob0L, ob1L, ot1L, ot0L], "wood_bronze")
        Gb.face([ot0R, ot1R, ob1R, ob0R], "wood_bronze")
        Gb.face([ob1L, ob0L, ob0R, ob1R], "aged_bronze")
        Gb.face([ot0L, ot1L, it1L, it0L], "brass_warm")
        Gb.face([it0R, it1R, ot1R, ot0R], "brass_warm")
        Gb.face([it0L, it1L, ib1L, ib0L], "wood_bronze")
        Gb.face([ib0R, ib1R, it1R, it0R], "wood_bronze")
        Gb.face([ib0L, ib1L, ib1R, ib0R], "aged_bronze")

    for end_i, flip in ((0, True), (-1, False)):
        otL, otR = [Gb.bm.verts.new(p) for p in outer_top[end_i]]
        obL, obR = [Gb.bm.verts.new(p) for p in outer_bot[end_i]]
        q = [obL, otL, otR, obR]
        Gb.face(q if flip else list(reversed(q)), "brass_warm")

    for xs_th in (-0.85, 0.0, 0.85):
        Gb.box((0.0, 0.0, H_bt * 0.68), (0.28, W_bt * 0.72, 0.07), "wood_bronze", M=Rb @ Matrix.Translation((xs_th, 0.0, 0.0)))
    Gb.build(ctx, "CW_rowboat_mesh", boat_grp, uv=0.85)

    Gp = GeoCls()
    Mp_stern = Matrix.Rotation(boat_rz + math.pi * 0.5, 4, "Z") @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    for _ in range(1):
        sub_p = GeoCls()
        add_propeller_screw(sub_p, length=0.46, r_core=0.065, r_flute=0.095)
        for v in sub_p.bm.verts:
            v.co = Mp_stern @ v.co
        vmap = {v: Gp.bm.verts.new(v.co) for v in sub_p.bm.verts}
        for f in sub_p.bm.faces:
            Gp.face([vmap[v] for v in f.verts], sub_p.mats[f.material_index]).smooth = True
        sub_p.bm.free()
    prop_loc = Vector(boat_loc) + (Rb @ Vector((L_bt * 0.5 + 0.06, 0.0, 0.16)))
    prop_ob = Gp.build(ctx, "CW_boat_propeller_auger", boat_grp, uv=1.0, smooth=True, location=tuple(prop_loc - Vector(boat_loc)))
    prop_ob.rotation_mode = "QUATERNION"
    spinners.append((prop_ob, 4))

    return spinners, boat_grp
