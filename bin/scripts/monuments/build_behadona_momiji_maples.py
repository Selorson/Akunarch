from __future__ import annotations
import math
from pathlib import Path
import bmesh
import bpy
import numpy as np
from mathutils import Vector

OUT_DIR = Path(r"E:\Akunarch\projects\behadona-nilanda\parts")


def render_momiji_sprig_atlas(variant: str, size: int = 1024) -> np.ndarray:
    """Atlas 1024x1024 RGBA gồm 4 biến thể cành lá phong Nhật Momiji 7 thùy răng cưa tơi thoáng (~58% độ phủ Alpha):
    - Viền chùm lá có khe hở tự nhiên để ánh sáng lọt qua, phá vỡ hoàn toàn dáng tròn đặc như bông cải!
    - Ô 0, 1 (v ∈ [0, 0.5]): chùm lá đầu cành đón nắng ấm rực (đỏ chu sa ánh san hô / cam lửa thu khớp CONCEPT 1:1).
    - Ô 2, 3 (v ∈ [0.5, 1.0]): chùm lá tầng trong / dưới tán trầm ấm (đỏ hồng ngọc trầm / cam hổ phách sẫm).
    """
    rgba = np.zeros((size, size, 4), dtype=np.float32)
    half = size // 2
    rng = np.random.default_rng(409 if variant == "crimson" else 823)

    # Nền RGB trùng màu lá (alpha=0) chống viền trắng khi mipmap ở xa
    bg_rgb = np.array([0.26, 0.022, 0.010] if variant == "crimson" else [0.36, 0.065, 0.010], dtype=np.float32)
    rgba[:, :, :3] = bg_rgb[None, None, :]

    def draw_twig(tile_rgb: np.ndarray, tile_a: np.ndarray, x0: float, y0: float, x1: float, y1: float, w: float):
        H, W = tile_a.shape
        bx0 = max(0, int(min(x0, x1) - w - 2))
        bx1 = min(W, int(max(x0, x1) + w + 3))
        by0 = max(0, int(min(y0, y1) - w - 2))
        by1 = min(H, int(max(y0, y1) + w + 3))
        if bx1 <= bx0 or by1 <= by0:
            return
        yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
        vx, vy = x1 - x0, y1 - y0
        L2 = max(vx * vx + vy * vy, 1e-4)
        t = np.clip(((xx - x0) * vx + (yy - y0) * vy) / L2, 0.0, 1.0)
        px = x0 + t * vx
        py = y0 + t * vy
        dist = np.hypot(xx - px, yy - py)
        m = dist <= (w * (1.0 - 0.35 * t))
        if np.any(m):
            sub_rgb = tile_rgb[by0:by1, bx0:bx1]
            sub_a = tile_a[by0:by1, bx0:bx1]
            sub_rgb[m] = np.array([0.055, 0.024, 0.014], dtype=np.float32)
            sub_a[m] = 1.0

    def draw_maple_leaf(
        tile_rgb: np.ndarray,
        tile_a: np.ndarray,
        cx: float,
        cy: float,
        rad: float,
        rot: float,
        col_base: np.ndarray,
        col_tip: np.ndarray,
    ):
        H, W = tile_a.shape
        x0 = max(0, int(cx - rad * 1.15))
        x1 = min(W, int(cx + rad * 1.15) + 1)
        y0 = max(0, int(cy - rad * 1.15))
        y1 = min(H, int(cy + rad * 1.15) + 1)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx = (xx - cx) / rad
        dy = (yy - cy) / rad
        ca, sa = math.cos(rot), math.sin(rot)
        lx = dx * ca + dy * sa
        ly = -dx * sa + dy * ca + 0.14
        r = np.hypot(lx, ly)
        th = np.arctan2(ly, lx) - math.pi * 0.5

        in_fan = np.abs(th) < (0.84 * math.pi)
        u_ang = np.clip(th / (0.84 * math.pi), -1.0, 1.0)
        lobe_env = np.maximum(0.0, np.cos(u_ang * math.pi * 0.47)) ** 0.52
        # Khe xẻ sâu giữa 7 thùy lá phong Nhật (0.28 ở khe -> 1.00 ở mũi nhọn lá!)
        lobes = 0.28 + 0.72 * (np.abs(np.cos(3.5 * th)) ** 0.85)
        serr = 1.0 + 0.08 * np.sin(30.0 * th) * (lobes > 0.50)
        r_max = np.where(in_fan, lobe_env * lobes * serr, 0.11 * np.exp(-((np.abs(th) - 0.84 * math.pi) * 4.0) ** 2))

        mask = (r <= r_max) & (r > 0.01)
        if not np.any(mask):
            return

        tip_t = np.clip(r / np.maximum(r_max, 1e-4), 0.0, 1.0)
        vein = np.exp(-((np.sin(3.5 * th) * r) * 15.0) ** 2) * (1.0 - tip_t * 0.55)
        shade = 0.82 + 0.26 * tip_t - 0.14 * vein
        leaf_c = (col_base[None, None, :] * (1.0 - tip_t[:, :, None]) + col_tip[None, None, :] * tip_t[:, :, None]) * shade[:, :, None]

        sub_rgb = tile_rgb[y0:y1, x0:x1]
        sub_a = tile_a[y0:y1, x0:x1]
        sub_rgb[mask] = np.clip(leaf_c[mask], 0.0, 1.0)
        sub_a[mask] = 1.0

    for qy in range(2):  # qy=0: lá đón nắng rực ấm; qy=1: lá tầng dưới trầm sâu
        is_sun_quad = (qy == 0)
        for qx in range(2):
            tile_rgb = np.broadcast_to(bg_rgb, (half, half, 3)).copy()
            tile_a = np.zeros((half, half), dtype=np.float32)

            # Vẽ nhánh cành mảnh xoè hình quạt từ tâm chùm ra các cụm lá nhỏ (tạo dáng cành lá phong thật chứ không phải đĩa tròn!)
            n_sub = 5
            base_ang = rng.uniform(0.0, 2.0 * math.pi)
            for si in range(n_sub):
                sa_ang = base_ang + (2.0 * math.pi * si / n_sub) + rng.uniform(-0.28, 0.28)
                reach = half * rng.uniform(0.24, 0.35)
                tx = half * 0.5 + math.cos(sa_ang) * reach
                ty = half * 0.5 + math.sin(sa_ang) * reach
                draw_twig(tile_rgb, tile_a, half * 0.5, half * 0.5, tx, ty, w=3.2)

                # Mỗi nhánh con mang 3–4 chiếc lá phong 7 thùy xoè tự nhiên (có khoảng hở thoáng giữa các nhánh con!)
                for li in range(4):
                    la = sa_ang + rng.uniform(-0.62, 0.62)
                    ld = reach * rng.uniform(0.45, 1.08)
                    cx = half * 0.5 + math.cos(la) * ld
                    cy = half * 0.5 + math.sin(la) * ld
                    rad = half * rng.uniform(0.115, 0.165)
                    rot = la - math.pi * 0.5 + rng.uniform(-0.45, 0.45)

                    jit = rng.uniform(0.86, 1.14)
                    warm = rng.uniform(0.0, 1.0)
                    if variant == "crimson":
                        if not is_sun_quad:
                            c0 = np.array([0.095, 0.007, 0.004]) * jit
                            c1 = np.array([0.265, 0.020, 0.009]) * jit
                        elif li < 2:
                            c0 = np.array([0.20, 0.014, 0.007]) * jit
                            c1 = np.array([0.48, 0.038, 0.015]) * jit
                        else:
                            # Đầu lá bắt nắng ánh đỏ chu sa - cam san hô y hệt CONCEPT 1:1!
                            c0 = np.array([0.32, 0.025, 0.011]) * jit
                            c1 = np.array([0.70 + 0.12 * warm, 0.062 + 0.068 * warm, 0.020]) * jit
                    else:
                        if not is_sun_quad:
                            c0 = np.array([0.125, 0.019, 0.005]) * jit
                            c1 = np.array([0.340, 0.058, 0.010]) * jit
                        elif li < 2:
                            c0 = np.array([0.26, 0.042, 0.008]) * jit
                            c1 = np.array([0.58, 0.115, 0.015]) * jit
                        else:
                            # Đỏ cam lửa thu sang vàng hồng ấm đầu ngọn (không bị nâu xỉn!)
                            c0 = np.array([0.38, 0.070, 0.011]) * jit
                            c1 = np.array([0.78, 0.175 + 0.125 * warm, 0.020]) * jit

                    draw_maple_leaf(tile_rgb, tile_a, cx, cy, rad, rot, c0, c1)

            # Thêm 3 lá trung tâm che mối chụm cành mà vẫn giữ đường viền ngoài tơi lưa thưa
            for ci_l in range(3):
                la = rng.uniform(0.0, 2.0 * math.pi)
                cx = half * 0.5 + math.cos(la) * (half * 0.06)
                cy = half * 0.5 + math.sin(la) * (half * 0.06)
                rad = half * rng.uniform(0.115, 0.145)
                if variant == "crimson":
                    c0 = np.array([0.18, 0.013, 0.006]) if is_sun_quad else np.array([0.09, 0.007, 0.004])
                    c1 = np.array([0.46, 0.038, 0.014]) if is_sun_quad else np.array([0.24, 0.018, 0.008])
                else:
                    c0 = np.array([0.24, 0.038, 0.007]) if is_sun_quad else np.array([0.12, 0.018, 0.005])
                    c1 = np.array([0.56, 0.115, 0.014]) if is_sun_quad else np.array([0.30, 0.052, 0.009])
                draw_maple_leaf(tile_rgb, tile_a, cx, cy, rad, la, c0, c1)

            y_sl = slice(qy * half, (qy + 1) * half)
            x_sl = slice(qx * half, (qx + 1) * half)
            rgba[y_sl, x_sl, :3] = tile_rgb
            rgba[y_sl, x_sl, 3] = tile_a

    return rgba


def add_closed_tapered_tube(bm: bmesh.BMesh, uv_lay, pts: list[Vector], radii: list[float], segs: int, mat_idx: int):
    """Dựng thân/cành gỗ uốn cong thuôn nhọn đóng kín 2 đầu (`open_edges == 0`)."""
    rings = []
    up = Vector((0.0, 0.0, 1.0))
    for i, (p, r) in enumerate(zip(pts, radii)):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        n1 = t.cross(up)
        if n1.length < 1e-4:
            n1 = t.cross(Vector((1.0, 0.0, 0.0)))
        n1.normalize()
        n2 = n1.cross(t).normalized()
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            v = bm.verts.new(p + (n1 * math.cos(a) + n2 * math.sin(a)) * r)
            ring.append(v)
        rings.append(ring)

    f_bot = bm.faces.new(list(reversed(rings[0])))
    f_bot.material_index = mat_idx
    f_bot.smooth = True
    for lp in f_bot.loops:
        lp[uv_lay].uv = (0.5, 0.1)

    for i in range(len(rings) - 1):
        v0 = i / (len(rings) - 1)
        v1 = (i + 1) / (len(rings) - 1)
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new([rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]])
            f.material_index = mat_idx
            f.smooth = True
            f.loops[0][uv_lay].uv = (k / segs, v0)
            f.loops[1][uv_lay].uv = ((k + 1) / segs, v0)
            f.loops[2][uv_lay].uv = ((k + 1) / segs, v1)
            f.loops[3][uv_lay].uv = (k / segs, v1)

    f_top = bm.faces.new(rings[-1])
    f_top.material_index = mat_idx
    f_top.smooth = True
    for lp in f_top.loops:
        lp[uv_lay].uv = (0.5, 0.9)


def build_momiji_maple(dst_glb: Path, variant: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.verify()

    yaw_off = 0.0 if variant == "crimson" else 0.58  # Hai giống cây có thế cành khác nhau tự nhiên!
    co_y, si_y = math.cos(yaw_off), math.sin(yaw_off)

    def rot_xy(x: float, y: float) -> tuple[float, float]:
        return (x * co_y - y * si_y, x * si_y + y * co_y)

    # 1. Thân cổ thụ uốn thế bonsai tự nhiên + 4 rễ bạnh bám rêu tại (0, 0) + 3 Cành Cái chữ Y phân nhánh lộ rõ qua khe lá!
    trunk_pts = [
        Vector((0.000, 0.000, 0.000)),
        Vector((*rot_xy(0.008, -0.005), 0.095)),
        Vector((*rot_xy(-0.012, 0.009), 0.205)),
        Vector((*rot_xy(0.006, 0.006), 0.310)),
    ]
    add_closed_tapered_tube(bm, uv_lay, trunk_pts, [0.058, 0.046, 0.039, 0.033], segs=9, mat_idx=0)

    for ra_deg in (28.0, 118.0, 208.0, 298.0):
        ra = math.radians(ra_deg) + yaw_off
        ca, sa = math.cos(ra), math.sin(ra)
        r_pts = [
            Vector((ca * 0.022, sa * 0.022, 0.078)),
            Vector((ca * 0.056, sa * 0.056, 0.028)),
            Vector((ca * 0.090, sa * 0.090, 0.006)),
        ]
        add_closed_tapered_tube(bm, uv_lay, r_pts, [0.023, 0.015, 0.008], segs=6, mat_idx=0)

    # 3 Cành Cái chữ Y vươn từ chạc ba z=0.29 lên đỡ các tầng lá (tạo bộ khung xương gỗ đen lộ rõ giữa các tầng lá như CONCEPT 1:1!)
    fork_base = Vector((*rot_xy(0.005, 0.004), 0.285))
    main_limbs = [
        [fork_base, Vector((*rot_xy(-0.085, -0.055), 0.45)), Vector((*rot_xy(-0.135, -0.080), 0.62)), Vector((*rot_xy(-0.075, -0.035), 0.80))],
        [fork_base, Vector((*rot_xy(+0.095, -0.040), 0.47)), Vector((*rot_xy(+0.145, +0.015), 0.65)), Vector((*rot_xy(+0.065, +0.045), 0.83))],
        [fork_base, Vector((*rot_xy(-0.010, +0.095), 0.46)), Vector((*rot_xy(-0.025, +0.145), 0.64)), Vector((*rot_xy(+0.010, +0.015), 0.88))],
    ]
    for l_pts in main_limbs:
        add_closed_tapered_tube(bm, uv_lay, l_pts, [0.026, 0.020, 0.014, 0.009], segs=7, mat_idx=0)

    # 2. 15 Tầng Mây Lá Phong Xoè Ngang Dẹt Bất Đối Xứng (KHÔNG dùng lõi cầu đặc -> triệt tiêu 100% dáng bông cải tròn!)
    # Mỗi tầng mỏng dẹt theo phương ngang (`rz = 0.038..0.052 << rx = 0.15..0.22`), lệch cao độ tạo khe thoáng nhìn xuyên thấy cành!
    # (cx, cy, cz, rx, ry, rz, limb_idx, limb_t, n_sprigs)
    raw_pads = [
        # Tầng tán dưới vươn ngang phóng khoáng (5 cụm lá xoè bất đối xứng)
        (-0.27, -0.14, 0.40, 0.195, 0.165, 0.044, 0, 1, 88),
        (+0.28, -0.11, 0.43, 0.205, 0.170, 0.045, 1, 1, 90),
        (+0.17, +0.24, 0.45, 0.190, 0.175, 0.044, 1, 1, 86),
        (-0.19, +0.23, 0.42, 0.195, 0.170, 0.044, 2, 1, 86),
        (-0.02, -0.27, 0.47, 0.175, 0.155, 0.042, 0, 1, 76),
        # Tầng tán lưng chừng (5 cụm lệch góc, chừa khe thoáng với tầng dưới để lộ cành gỗ!)
        (-0.25, +0.04, 0.58, 0.190, 0.165, 0.045, 0, 2, 86),
        (+0.26, +0.07, 0.61, 0.195, 0.165, 0.046, 1, 2, 88),
        (-0.04, +0.26, 0.63, 0.185, 0.165, 0.045, 2, 2, 84),
        (+0.14, -0.20, 0.59, 0.180, 0.155, 0.043, 1, 2, 80),
        (-0.13, -0.15, 0.66, 0.175, 0.160, 0.044, 0, 2, 80),
        # Tầng thượng tán & ngọn cổ thụ tơi bồng bềnh (5 cụm xoè tự nhiên, không chụm thành chóp nón hay quả bóng!)
        (-0.16, -0.04, 0.77, 0.180, 0.160, 0.046, 0, 3, 84),
        (+0.16, +0.05, 0.79, 0.180, 0.160, 0.046, 1, 3, 84),
        (-0.03, +0.15, 0.81, 0.175, 0.155, 0.045, 2, 3, 80),
        (+0.05, -0.11, 0.86, 0.165, 0.150, 0.045, 1, 3, 78),
        (-0.02, +0.02, 0.93, 0.170, 0.155, 0.048, 2, 3, 82),
    ]

    pads = []
    for cx, cy, cz, rx, ry, rz, li_idx, li_t, n_sp in raw_pads:
        rcx, rcy = rot_xy(cx, cy)
        pads.append((rcx, rcy, cz, rx, ry, rz, n_sp))
        src_p = main_limbs[li_idx][li_t]
        dst_p = Vector((rcx * 0.90, rcy * 0.90, cz - 0.015))
        mid_p = src_p.lerp(dst_p, 0.52) + Vector((0.0, 0.0, -0.018))
        add_closed_tapered_tube(bm, uv_lay, [src_p, mid_p, dst_p], [0.015, 0.010, 0.006], segs=5, mat_idx=0)

    # 3. Rải 1.252 chùm lá phong Nhật Momiji xoè quạt ngang (draping horizontal leaf-fans — phá sạch viền tròn bông cải!)
    rng = np.random.default_rng(715 if variant == "crimson" else 1129)
    up_world = Vector((0.0, 0.0, 1.0))
    sun_quads = [(0.0, 0.5, 0.0, 0.5), (0.5, 1.0, 0.0, 0.5)]
    shd_quads = [(0.0, 0.5, 0.5, 1.0), (0.5, 1.0, 0.5, 1.0)]

    pad_centers_np = np.array([[c[0], c[1], c[2]] for c in pads], dtype=np.float32)

    for ci, (cx, cy, cz, rx, ry, rz, n_sp) in enumerate(pads):
        c_vec = Vector((cx, cy, cz))
        out_xy = Vector((cx, cy, 0.0))
        if out_xy.length > 1e-4:
            out_xy.normalize()
        else:
            out_xy = Vector((1.0, 0.0, 0.0))

        for si in range(n_sp):
            # Phân bố đĩa ngang có tua vươn bất quy tắc ở rìa cành (`r_frac` vươn 0.15 .. 1.18, mép khía 3-5 nhánh phụ!)
            phi = si * 2.39996323 + ci * 1.13
            lobe_mod = 0.84 + 0.28 * math.sin(3.0 * phi + ci * 0.9) + 0.14 * math.cos(5.0 * phi - ci * 0.6)
            r_frac = (math.sqrt((si + 0.5) / n_sp)) * float(rng.uniform(0.82, 1.14)) * lobe_mod
            z_layer = float(rng.uniform(-1.0, 1.0))
            ox = rx * r_frac * math.cos(phi)
            oy = ry * r_frac * math.sin(phi)
            # Cành lá phong rủ nhẹ xuống ở đầu ngọn (`droop`) tạo dáng cổ thụ tự nhiên
            droop = -0.022 * (r_frac ** 1.6)
            oz = rz * z_layer + droop
            pos = c_vec + Vector((ox, oy, oz))
            if pos.z < 0.26:
                pos.z = 0.26

            # QUAN TRỌNG: Tấm chùm lá KHÔNG ốp tiếp tuyến ôm mặt cầu (gây dáng bông cải!),
            # mà xoè quạt ngang hơi nghiêng đón nắng (pitch 18°..52°) như cành lá phong thật ngoài đời!
            rad_dir = Vector((math.cos(phi), math.sin(phi), 0.0))
            fan_dir = (rad_dir * 0.68 + out_xy * 0.32).normalized()
            pitch = math.radians(float(rng.uniform(16.0, 50.0)))
            roll = float(rng.uniform(-0.38, 0.38))
            side_dir = up_world.cross(fan_dir).normalized()
            n_card = (up_world * math.cos(pitch) + fan_dir * math.sin(pitch) + side_dir * roll).normalized()

            # Nhánh con xoè ra ngoài rìa tầng lá để chóp lá thò tự nhiên ra khoảng không!
            u_ax = (fan_dir - n_card * fan_dir.dot(n_card))
            if u_ax.length < 1e-4:
                u_ax = Vector((1.0, 0.0, 0.0))
            u_ax.normalize()
            v_ax = n_card.cross(u_ax).normalized()
            yaw_jit = float(rng.uniform(-0.65, 0.65))
            ca_j, sa_j = math.cos(yaw_jit), math.sin(yaw_jit)
            u_rot = (u_ax * ca_j + v_ax * sa_j).normalized()
            v_rot = (-u_ax * sa_j + v_ax * ca_j).normalized()

            rad_s = float(rng.uniform(0.088, 0.132))
            v_top = bm.verts.new(pos + n_card * (rad_s * 0.08))
            v_bot = bm.verts.new(pos - n_card * (rad_s * 0.05))
            rim = [
                bm.verts.new(pos + u_rot * rad_s),
                bm.verts.new(pos + v_rot * (rad_s * 0.92)),
                bm.verts.new(pos - u_rot * (rad_s * 0.88)),
                bm.verts.new(pos - v_rot * (rad_s * 0.92)),
            ]

            # Tầng cao hoặc nửa trên của mỗi phiến tán dùng chùm lá đón nắng rực ấm, tầng khuất dưới dùng lá hồng ngọc trầm!
            sun_score = z_layer * 0.55 + (pos.z - 0.56) * 1.15 + float(rng.uniform(-0.18, 0.18))
            is_upper = sun_score > -0.04
            q_list = sun_quads if is_upper else shd_quads
            u0, u1, v0, v1 = q_list[(si + ci) % 2]
            um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            rim_uv = [(u1, vm), (um, v1), (u0, vm), (um, v0)]

            for k in range(4):
                kn = (k + 1) % 4
                ft = bm.faces.new([v_top, rim[k], rim[kn]])
                ft.material_index = 1
                ft.smooth = True
                ft.loops[0][uv_lay].uv = (um, vm)
                ft.loops[1][uv_lay].uv = rim_uv[k]
                ft.loops[2][uv_lay].uv = rim_uv[kn]

                fb = bm.faces.new([v_bot, rim[kn], rim[k]])
                fb.material_index = 1
                fb.smooth = True
                fb.loops[0][uv_lay].uv = (um, vm)
                fb.loops[1][uv_lay].uv = rim_uv[kn]
                fb.loops[2][uv_lay].uv = rim_uv[k]

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    # Chuẩn hóa chiều cao đúng [0.000 .. 1.000], tâm gốc (0.0, 0.0) và cân trọng tâm tán `lean_deg == 0.000°`
    zs = [v.co.z for v in bm.verts]
    z_min, z_max = min(zs), max(zs)
    scale_h = 1.0 / (z_max - z_min)
    for v in bm.verts:
        v.co.z = (v.co.z - z_min) * scale_h
        v.co.x *= scale_h
        v.co.y *= scale_h

    base_vs = [v for v in bm.verts if v.co.z < 0.06]
    cx_b = 0.5 * (min(v.co.x for v in base_vs) + max(v.co.x for v in base_vs))
    cy_b = 0.5 * (min(v.co.y for v in base_vs) + max(v.co.y for v in base_vs))
    for v in bm.verts:
        v.co.x -= cx_b
        v.co.y -= cy_b

    can_vs = [v for v in bm.verts if v.co.z > 0.42]
    can_cx = sum(v.co.x for v in can_vs) / len(can_vs)
    can_cy = sum(v.co.y for v in can_vs) / len(can_vs)
    for v in bm.verts:
        w_can = min(1.0, max(0.0, (v.co.z - 0.12) / 0.30))
        v.co.x -= can_cx * w_can
        v.co.y -= can_cy * w_can

    pad_centers_scaled = (pad_centers_np - np.array([0.0, 0.0, z_min], dtype=np.float32)) * scale_h
    pad_centers_scaled[:, 0] -= (cx_b + can_cx)
    pad_centers_scaled[:, 1] -= (cy_b + can_cy)

    me = bpy.data.meshes.new(dst_glb.stem)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True

    # 4. Hai vật liệu PBR sạch: [0] Vỏ gỗ phong cổ thụ nâu trầm, [1] Nhánh lá Momiji cắt viền Alpha-Mask tơi xốp
    mat_bark = bpy.data.materials.new(f"a3r_{variant}_bark_mat")
    bsdf_b = next(n for n in mat_bark.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_b.inputs["Base Color"].default_value = (0.042, 0.022, 0.013, 1.0)
    bsdf_b.inputs["Roughness"].default_value = 0.90
    bsdf_b.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf_b.inputs:
        bsdf_b.inputs["Specular IOR Level"].default_value = 0.10

    atlas_rgba = render_momiji_sprig_atlas(variant, size=1024)
    sprig_img = bpy.data.images.new(f"{variant}_momiji_atlas", width=1024, height=1024, alpha=True)
    sprig_img.colorspace_settings.name = "sRGB"
    sprig_img.pixels.foreach_set(atlas_rgba.ravel())
    sprig_img.pack()

    mat_sprig = bpy.data.materials.new(f"a3r_{variant}_momiji_sprig_mat")
    mat_sprig.surface_render_method = "DITHERED"
    nts = mat_sprig.node_tree
    bsdf_s = next(n for n in nts.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_s.inputs["Metallic"].default_value = 0.0
    bsdf_s.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf_s.inputs:
        bsdf_s.inputs["Specular IOR Level"].default_value = 0.05
    # Bắt sáng xuyên tán lá thu nhẹ nhàng (Subsurface / Translucency ấm, không bóng kim loại)
    bsdf_s.inputs["Emission Color"].default_value = (0.52, 0.048, 0.014, 1.0) if variant == "crimson" else (0.62, 0.135, 0.016, 1.0)
    bsdf_s.inputs["Emission Strength"].default_value = 0.05

    tex_s = nts.nodes.new("ShaderNodeTexImage")
    tex_s.image = sprig_img
    gt_s = nts.nodes.new("ShaderNodeMath")
    gt_s.operation = "GREATER_THAN"
    gt_s.inputs[1].default_value = 0.45
    nts.links.new(tex_s.outputs["Color"], bsdf_s.inputs["Base Color"])
    nts.links.new(tex_s.outputs["Alpha"], gt_s.inputs[0])
    nts.links.new(gt_s.outputs["Value"], bsdf_s.inputs["Alpha"])

    me.materials.append(mat_bark)
    me.materials.append(mat_sprig)

    # 5. Pháp tuyến tán rộng hoà quyện (70% vòm đại thụ tổng thể + 30% độ dốc tầng lá, khóa nz >= +0.08):
    # Xóa sạch 100% viền đen khoanh tròn quanh từng cụm nhỏ (thủ phạm gây hiệu ứng cục bông cải!) mà vẫn giữ khối sáng-tối ấm áp!
    V_all = np.array([[v.co.x, v.co.y, v.co.z] for v in me.vertices], dtype=np.float32)
    crown_center = np.array([0.0, 0.0, 0.56], dtype=np.float32)
    loop_normals = []
    for poly in me.polygons:
        if poly.material_index == 0:
            for li in poly.loop_indices:
                loop_normals.append(Vector(me.vertices[me.loops[li].vertex_index].normal).normalized())
        else:
            for li in poly.loop_indices:
                p = V_all[me.loops[li].vertex_index]
                ng = Vector((float(p[0] - crown_center[0]), float(p[1] - crown_center[1]), float(p[2] - crown_center[2]) * 1.15 + 0.28)).normalized()
                d2 = ((pad_centers_scaled - p[None, :]) ** 2).sum(axis=1)
                cc = pad_centers_scaled[int(np.argmin(d2))]
                nl = Vector((float(p[0] - cc[0]) * 0.6, float(p[1] - cc[1]) * 0.6, float(p[2] - cc[2]) * 2.2 + 0.22)).normalized()
                nm = ng * 0.70 + nl * 0.30
                if nm.z < 0.08:
                    nm.z = 0.08
                nm.normalize()
                loop_normals.append(nm)
    me.normals_split_custom_set(loop_normals)

    ob = bpy.data.objects.new(dst_glb.stem, me)
    bpy.context.scene.collection.objects.link(ob)

    bm_chk = bmesh.new()
    bm_chk.from_mesh(me)
    bmesh.ops.remove_doubles(bm_chk, verts=bm_chk.verts[:], dist=2e-5)
    open_e = sum(1 for e in bm_chk.edges if len(e.link_faces) == 1)
    bm_chk.free()
    me.calc_loop_triangles()

    can = V_all[V_all[:, 2] > 0.42]
    lean = math.degrees(math.atan2(float(math.hypot(can[:, 0].mean(), can[:, 1].mean())), float(can[:, 2].mean())))

    bpy.ops.export_scene.gltf(
        filepath=str(dst_glb),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_jpeg_quality=94,
    )
    print(f"[AIRY_MOMIJI] {dst_glb.name}: tris={len(me.loop_triangles)} open_edges={open_e} lean_deg={lean:.3f}")


build_momiji_maple(OUT_DIR / "a3r_crimson_maple.glb", "crimson")
build_momiji_maple(OUT_DIR / "a3r_autumn_maple.glb", "autumn")

