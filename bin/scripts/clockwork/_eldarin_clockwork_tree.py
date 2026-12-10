r"""
Đại Cổ Thụ Cơ Khí Dây Kim Loại Bạc Tròn Xoắn Thừng Liên Tuyến Từ Rễ Tới Ngọn Cành (`_eldarin_clockwork_tree.py` — Vòng 7 Hoàn Thiện):
1. **Sợi Cáp Bạc Tròn LIỀN MỘT MẠCH 100% Từ Mũi Rễ → Bệ Rễ Bonsai Lõm → Thân Xoắn Thừng `48°` → Vươn Thẳng Ra Từng Cành Chữ S (`0` khớp cắt chạc ba, `0` nắp cụt đỉnh thân!):**
   - Toàn bộ `18` đại mạch cáp bạc tròn chủ lực + `8` sợi cáp thép tôi xanh Prussian mảnh chạy xuyên suốt không đứt đoạn từ hào rễ, gác ngang uốn chữ S trên bậc vai trống (`Concave Bonsai Nebari`, mở vòm khoe trọn 100% viên Hồng Ngọc cổ trống & bánh răng Lam Ngọc), quấn xoắn thừng `48°` ôm khít eo thân chữ S rồi chia luồng mượt mà vươn thẳng ra `8` bó cành chữ S mặt trước và `6` bó cành mặt sau (`360°`), mỗi cành gồm `2–3` tao dây bạc xoắn ốc vít quanh nhau!
   - Không đan chéo ngang hình rổ chữ X rối mắt ở tầng lồng bánh răng: các đầu rễ uốn sóng chữ S dọc hài hòa (`±6°`), ôm sát mặt trụ `R = 5,80 m` xuống hào thép.
2. **Tán Cây Kim Hoàn Dày Mẩy Mà Sắc Nét:**
   - Lộ rõ 100% các cành bạc xoắn chữ S và toàn bộ `16` vành bánh răng vàng mặt tiền; lấp đầy khít lòng từng vành bánh răng bằng cụm ngọc lam cắt giác đa diện tròn đầy (`Faceted Crystal Brooch`), kết hợp `2` Đại Pha Lê Giọt Nước nhọn **Pear-Cut**, `4` Liên Hoa Ngọc, đệm hoa pha lê tầng hậu tạo độ dày mẩy đúng ảnh gốc, và `44` Chiếc Lá Vàng Kim Hoàn Chạm Lọng Xuyên Sáng 3D (`2-manifold`).
"""

from __future__ import annotations

import math
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

import _aaa_monument_kit as kit

_W_PX = 1024.0
_H_PX = 1024.0
_CAM_C = Vector((67.0207, -73.6602, 43.6093))
_CAM_T = Vector((-0.3110, 0.3840, 9.1813))
_CAM_LENS = 84.770

TREE_CW_CENTER = (-4.03, 9.09)
Z_DRUM_MOAT_FLOOR = 7.15
Z_DRUM_MOAT_TOP = 8.28
Z_DRUM_CROWN_TOP = 11.95
Z_TRUNK_SEAT = 13.52


def cam_basis() -> tuple[Vector, Vector, Vector, Vector, Vector, float]:
    fwd = (_CAM_T - _CAM_C).normalized()
    right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up = right.cross(fwd).normalized()
    f_px = (_CAM_LENS / 36.0) * _W_PX
    fwd_xy = Vector((fwd.x, fwd.y, 0.0)).normalized()
    right_xy = Vector((right.x, right.y, 0.0)).normalized()
    return fwd, right, up, fwd_xy, right_xy, f_px


def cam_ray(u_px: float, v_px: float) -> Vector:
    fwd, right, up, _fxy, _rxy, f_px = cam_basis()
    return (fwd + right * ((u_px - _W_PX * 0.5) / f_px) + up * ((_H_PX * 0.5 - v_px) / f_px)).normalized()


def unproj_tree_px(u_px: float, v_px: float, s_xy_m: float = 0.0) -> Vector:
    _fwd, _right, _up, fwd_xy, _rxy, _f_px = cam_basis()
    ray = cam_ray(u_px, v_px)
    plane_pt = Vector((TREE_CW_CENTER[0], TREE_CW_CENTER[1], 0.0)) + fwd_xy * s_xy_m
    t = (plane_pt - _CAM_C).dot(fwd_xy) / ray.dot(fwd_xy)
    return _CAM_C + ray * t


# ---------------- 1. Vật Liệu PBR Dây Bạc Ánh Kim, Thép Tôi Xanh Prussian & Ngọc Lam Aquamarine ----------------

def build_silver_cable_material(res: int = 512) -> bpy.types.Material:
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    micro = 0.06 * np.sin(tau * (22.0 * x + 3.0 * y))
    sheen = np.clip(0.54 + 0.38 * np.cos(tau * x) + micro, 0.0, 1.0)

    c_shadow = np.array([0.23, 0.29, 0.36], dtype=np.float32)
    c_mid = np.array([0.70, 0.75, 0.80], dtype=np.float32)
    c_spec = np.array([0.96, 0.97, 0.99], dtype=np.float32)

    col = np.where(
        sheen[..., None] < 0.5,
        c_shadow[None, None, :] + (c_mid - c_shadow)[None, None, :] * (sheen[..., None] * 2.0),
        c_mid[None, None, :] + (c_spec - c_mid)[None, None, :] * ((sheen[..., None] - 0.5) * 2.0),
    ).astype(np.float32)

    ao = np.clip(0.54 + 0.46 * sheen, 0.44, 1.0).astype(np.float32)
    rough = (0.14 + 0.13 * (1.0 - sheen)).astype(np.float32)
    met = np.full((res, res), 0.90, dtype=np.float32)
    orm = np.stack([ao, rough, met], axis=-1).astype(np.float32)

    gx = (np.roll(sheen, -1, axis=1) - np.roll(sheen, 1, axis=1)) * 0.65
    nor = np.stack([-gx, np.zeros_like(gx), np.ones_like(gx)], axis=-1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    nor_01 = (0.5 + 0.5 * nor).astype(np.float32)

    ci = kit.save_np_img(col, kit.BAKED_DIR / "CW_silver_cable_basecolor.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / "CW_silver_cable_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor_01, kit.BAKED_DIR / "CW_silver_cable_normal.jpg", is_data=True)
    return kit.make_principled_gltf_material("CW_silver_cable", ci, oi, ni, normal_strength=0.35)


def build_blued_inlay_wire_material(res: int = 256) -> bpy.types.Material:
    """Sợi dây kim loại ANODIZED SAPPHIRE-CERULEAN BLUE (Xanh Lam Ngọc Bích Ánh Kim sáng rõ, không bị tối đen trên WebGL!) bện len lỏi giữa các tao cáp bạc."""
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    sh = np.clip(0.5 + 0.40 * np.cos(tau * x) + 0.08 * np.sin(tau * (10.0 * x + y)), 0.0, 1.0)

    c_lo = np.array([0.032, 0.245, 0.500], dtype=np.float32)
    c_hi = np.array([0.140, 0.560, 0.860], dtype=np.float32)
    col = c_lo[None, None, :] * (1.0 - sh[..., None]) + c_hi[None, None, :] * sh[..., None]

    orm = np.dstack([
        (0.68 + 0.32 * sh).astype(np.float32),
        (0.20 + 0.12 * (1.0 - sh)).astype(np.float32),
        np.full((res, res), 0.42, dtype=np.float32),
    ])
    nor_01 = np.dstack([
        np.full((res, res), 0.50, dtype=np.float32),
        np.full((res, res), 0.50, dtype=np.float32),
        np.full((res, res), 1.00, dtype=np.float32),
    ])
    emit = (col * 0.22).astype(np.float32)
    ci = kit.save_np_img(col, kit.BAKED_DIR / "CW_blued_wire_basecolor.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / "CW_blued_wire_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor_01, kit.BAKED_DIR / "CW_blued_wire_normal.jpg", is_data=True)
    ei = kit.save_np_img(emit, kit.BAKED_DIR / "CW_blued_wire_emit.jpg")
    return kit.make_principled_gltf_material("CW_blued_inlay_wire", ci, oi, ni, normal_strength=0.25, emit_img=ei, emit_strength=0.14)


def build_turquoise_crystal_material() -> bpy.types.Material:
    res = 512
    y, x = np.mgrid[0:res, 0:res].astype(np.float32) / float(res)
    tau = 2.0 * math.pi
    grad = np.clip(0.50 + 0.34 * np.sin(tau * (x + 0.6 * y)) + 0.18 * np.cos(tau * (0.7 * x - y)), 0.0, 1.0)
    hi_band = np.clip((grad - 0.66) / 0.34, 0.0, 1.0) ** 1.35
    deep_band = np.clip((0.44 - grad) / 0.44, 0.0, 1.0) ** 1.25

    deep_teal = np.array([0.016, 0.25, 0.31], dtype=np.float32)
    mid_aqua = np.array([0.082, 0.58, 0.63], dtype=np.float32)
    ice_hi = np.array([0.74, 0.99, 0.99], dtype=np.float32)

    col = mid_aqua[None, None, :] * (1.0 - deep_band[..., None]) + deep_teal[None, None, :] * deep_band[..., None]
    col = col * (1.0 - 0.65 * hi_band[..., None]) + ice_hi[None, None, :] * (0.65 * hi_band[..., None])

    orm = np.dstack([
        np.full((res, res), 0.96, dtype=np.float32),
        np.full((res, res), 0.05, dtype=np.float32),
        np.full((res, res), 0.14, dtype=np.float32),
    ])
    nor_01 = np.dstack([
        np.full((res, res), 0.50, dtype=np.float32),
        np.full((res, res), 0.50, dtype=np.float32),
        np.full((res, res), 1.00, dtype=np.float32),
    ])
    emit_arr = np.clip(mid_aqua[None, None, :] * (0.24 + 0.38 * grad[..., None]), 0.0, 1.0)
    ci = kit.save_np_img(col, kit.BAKED_DIR / "CW_turquoise_crystal_basecolor.jpg")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / "CW_turquoise_crystal_orm.jpg", is_data=True)
    ni = kit.save_np_img(nor_01, kit.BAKED_DIR / "CW_turquoise_crystal_normal.jpg", is_data=True)
    ei = kit.save_np_img(emit_arr, kit.BAKED_DIR / "CW_turquoise_crystal_emit.jpg")
    return kit.make_principled_gltf_material(
        "CW_turquoise_crystal", ci, oi, ni, normal_strength=0.20, emit_img=ei, emit_strength=0.16
    )


def get_canopy_gear_specs() -> list[dict]:
    fwd, _right, _up, _fxy, _rxy, _f_px = cam_basis()
    face_ax = Vector((-fwd.x, -fwd.y, -fwd.z * 0.22)).normalized()

    raw_items = [
        ("g_canopy_0",    536.0,  78.0, -1.35, 88.0, 28, "ring_bezel",  2,   0.0, 0.88),
        ("g_canopy_1",    648.0, 120.0, -0.85, 84.0, 28, "ring_bezel", -2,  15.0, 0.84),
        ("g_canopy_2",    596.0, 170.0, -1.95, 80.0, 26, "spoked_6",    2,  -5.0, None),
        ("g_canopy_3",    458.0, 182.0, -1.75, 82.0, 26, "ring_bezel", -2, -16.0, 0.80),
        ("g_canopy_4",    438.0, 152.0, -1.35, 64.0, 24, "ring_bezel",  3, -20.0, 0.58),
        ("g_canopy_5",    518.0, 128.0, -1.50, 68.0, 24, "ring_bezel", -3,  -4.0, 0.62),
        ("g_canopy_6",    578.0, 108.0, -1.15, 62.0, 22, "ring_bezel", -3,   6.0, 0.54),
        ("g_canopy_7",    678.0, 226.0, -1.45, 76.0, 26, "ring_bezel",  2,  20.0, 0.70),
        ("g_canopy_8",    706.0, 198.0, -0.65, 58.0, 22, "ring_bezel", -3,  28.0, 0.50),
        ("g_canopy_9",    492.0, 196.0, -0.45, 58.0, 22, "ring_bezel",  2, -22.0, 0.50),
        ("g_canopy_10",   642.0, 168.0,  0.05, 58.0, 22, "floral_6",    3,  28.0, None),
        ("g_canopy_11",   602.0,  72.0,  0.05, 58.0, 22, "floral_6",    2,  10.0, None),
        ("g_canopy_12",   542.0, 125.0,  4.85, 76.0, 26, "floral_6",   -2, 168.0, None),
        ("g_canopy_13",   608.0, 168.0,  5.15, 72.0, 24, "spoked_8",    2, 196.0, None),
        ("g_canopy_14",   472.0, 178.0,  3.95, 66.0, 24, "spoked_6",   -2, 116.0, None),
        ("g_canopy_15",   662.0, 182.0,  3.85, 66.0, 24, "spoked_6",    2, -116.0, None),
        ("g_trunk_heart", 578.0, 354.0, -1.02, 44.0, 24, "spoked_6",   -2,  52.0, None),
    ]
    specs: list[dict] = []
    for gid, u_p, v_p, s_xy, mod, teeth, style, turns, yaw_deg, r_in in raw_items:
        pt = unproj_tree_px(u_p, v_p, s_xy)
        ax_rot = Matrix.Rotation(math.radians(yaw_deg), 3, "Z") @ face_ax
        item = {
            "id": gid,
            "zone": "canopy_superstructure",
            "module": mod,
            "teeth": teeth,
            "thickness_mm": 230.0 if gid != "g_trunk_heart" else 180.0,
            "style": style,
            "center_m": [round(pt.x, 4), round(pt.y, 4), round(pt.z, 4)],
            "axis": [round(ax_rot.x, 4), round(ax_rot.y, 4), round(ax_rot.z, 4)],
            "turns_per_idle": turns,
            "phase_deg": round((teeth * 7.5) % 360.0, 2),
        }
        if r_in is not None:
            item["inner_radius_m"] = r_in
        specs.append(item)
    return specs


# ---------------- 2. Động Cơ Nội Suy & Đúc Tao Cáp Kim Loại Tròn Khép Kín `2-manifold` ----------------

def _catmull_rom_vec(pts: list[Vector], samples_per_seg: int = 7) -> list[Vector]:
    out: list[Vector] = []
    n = len(pts) - 1
    for i in range(n):
        p0 = pts[max(0, i - 1)]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[min(n, i + 2)]
        k_end = samples_per_seg + (1 if i == n - 1 else 0)
        for j in range(k_end):
            t = j / float(samples_per_seg)
            pt = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * (t * t)
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * (t * t * t)
            )
            out.append(pt)
    return out


def _interp_profile(vals: list[float], n_out: int) -> list[float]:
    out = []
    m = len(vals) - 1
    for i in range(n_out):
        pos = (i / float(max(1, n_out - 1))) * m
        i0 = min(m - 1, int(pos))
        fr = pos - i0
        out.append(vals[i0] * (1.0 - fr) + vals[i0 + 1] * fr)
    return out


def _add_round_wire(
    G,
    pts: list[Vector],
    radii: list[float],
    mat_name: str = "silver_cable",
    n_seg: int = 10,
) -> None:
    rings = []
    prev_u = None
    arc = [0.0]
    for i in range(1, len(pts)):
        arc.append(arc[-1] + (pts[i] - pts[i - 1]).length)

    for idx, (pt, rad) in enumerate(zip(pts, radii)):
        tang = pts[min(len(pts) - 1, idx + 1)] - pts[max(0, idx - 1)]
        tang = Vector((0.0, 0.0, 1.0)) if tang.length < 1e-6 else tang.normalized()
        if prev_u is None:
            ref_v = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.90 else Vector((1.0, 0.0, 0.0))
            u_v = tang.cross(ref_v).normalized()
        else:
            u_proj = prev_u - tang * prev_u.dot(tang)
            u_v = tang.cross(Vector((1.0, 0.0, 0.0))).normalized() if u_proj.length < 1e-4 else u_proj.normalized()
        prev_u = u_v
        w_v = tang.cross(u_v).normalized()
        r_use = max(0.016, rad)
        ring = [
            G.bm.verts.new(pt + (u_v * math.cos(2.0 * math.pi * j / n_seg) + w_v * math.sin(2.0 * math.pi * j / n_seg)) * r_use)
            for j in range(n_seg)
        ]
        rings.append((ring, arc[idx]))

    uv_layer = G.bm.loops.layers.uv.verify()
    for i in range(len(rings) - 1):
        (ra, la), (rb, lb) = rings[i], rings[i + 1]
        va, vb = la * 0.32, lb * 0.32
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            u0, u1 = j / float(n_seg), (j + 1) / float(n_seg)
            f = G.face([ra[j], ra[jn], rb[jn], rb[j]], mat_name)
            f.smooth = True
            f.loops[0][uv_layer].uv = (u0, va)
            f.loops[1][uv_layer].uv = (u1, va)
            f.loops[2][uv_layer].uv = (u1, vb)
            f.loops[3][uv_layer].uv = (u0, vb)

    c0 = G.bm.verts.new(pts[0])
    cn = G.bm.verts.new(pts[-1])
    r0, rn = rings[0][0], rings[-1][0]
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        G.face([c0, r0[jn], r0[j]], mat_name).smooth = True
        G.face([cn, rn[j], rn[jn]], mat_name).smooth = True


def _eval_bough_frame_points(centerline: list[Vector], bundle_rads: list[float], strand_idx: int, n_strands: int, turns: float, phase0: float) -> list[Vector]:
    """Tính toạ độ xoắn ốc của tao cáp thứ `strand_idx` dọc theo cành `centerline` để nối LIỀN 1 MẠCH từ sợi xoắn trên thân cây ra ngọn cành (`0` mối nối chạc ba!)."""
    n = len(centerline)
    out_pts: list[Vector] = []
    prev_u = None
    base_ang = phase0 + 2.0 * math.pi * strand_idx / float(max(1, n_strands))
    for idx, (pt, br) in enumerate(zip(centerline, bundle_rads)):
        tang = centerline[min(n - 1, idx + 1)] - centerline[max(0, idx - 1)]
        tang = Vector((0.0, 0.0, 1.0)) if tang.length < 1e-6 else tang.normalized()
        if prev_u is None:
            ref_v = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.90 else Vector((1.0, 0.0, 0.0))
            u_v = tang.cross(ref_v).normalized()
        else:
            u_proj = prev_u - tang * prev_u.dot(tang)
            u_v = tang.cross(Vector((1.0, 0.0, 0.0))).normalized() if u_proj.length < 1e-4 else u_proj.normalized()
        prev_u = u_v
        w_v = tang.cross(u_v).normalized()
        u_t = idx / float(max(1, n - 1))
        ang = base_ang + 2.0 * math.pi * turns * u_t
        out_pts.append(pt + (u_v * math.cos(ang) + w_v * math.sin(ang)) * (br * 0.48))
    return out_pts


# ---------------- 3. Đúc Đại Cổ Thụ Dây Cáp Kim Loại LIỀN TUYẾN Rễ → Thân Xoắn `48°` → Ngọn Cành (`0` Khớp Chạc Ba!) ----------------

def build_woven_wire_trunk_and_boughs(ctx, parent: bpy.types.Object, GeoCls) -> tuple[object, KDTree]:
    _fwd, _right, _up, fwd_xy, right_xy, _f_px = cam_basis()
    tx, ty = TREE_CW_CENTER
    cam_az = math.atan2(_CAM_C.y - ty, _CAM_C.x - tx)

    G = GeoCls()
    branch_sample_pts: list[Vector] = []

    # 1) TRỤC XƯƠNG SỐNG CHỮ S CỦA THÂN CÂY (`z = 13,35 .. 18,45 m`)
    trunk_spine_ctrl = [
        Vector((tx, ty, Z_TRUNK_SEAT - 0.16)),
        Vector((tx, ty, 14.30)) - right_xy * 0.26 - fwd_xy * 0.12,
        Vector((tx, ty, 15.55)) - right_xy * 0.40 - fwd_xy * 0.18,
        Vector((tx, ty, 16.95)) + right_xy * 0.10 - fwd_xy * 0.14,
        Vector((tx, ty, 18.35)) + right_xy * 0.20 - fwd_xy * 0.06,
    ]
    trunk_spine = _catmull_rom_vec(trunk_spine_ctrl, samples_per_seg=6)
    n_sp = len(trunk_spine)

    def eval_trunk_spine(u_h: float) -> tuple[Vector, float]:
        pos = max(0.0, min(1.0, u_h)) * (n_sp - 1)
        i0 = min(n_sp - 2, int(pos))
        fr = pos - i0
        pt = trunk_spine[i0].lerp(trunk_spine[i0 + 1], fr)
        r_env = 0.86 + 0.56 * ((1.0 - min(1.0, u_h / 0.42)) ** 1.8) + 0.12 * (max(0.0, (u_h - 0.58) / 0.42) ** 1.4)
        return pt, r_env

    # Lõi thân thép tôi xanh đặc bên trong (`0` khe trắng xuyên thân, đỉnh vuốt thon chìm gọn vào lòng chạc cành!)
    core_rads = [eval_trunk_spine(i / float(n_sp - 1))[1] * (0.92 if i < n_sp - 3 else 0.45) for i in range(n_sp)]
    _add_round_wire(G, trunk_spine, core_rads, mat_name="blued_wire", n_seg=16)

    # 2) ĐỊNH NGHĨA `14` ĐẠI BÓ CÀNH BONSAI CHỮ S (`8` Mặt Hero + `6` Mặt Hậu `360°`)
    bough_defs: list[tuple[list[Vector], list[float], float]] = [
        # B0 (Dưới-trái chữ S ngang):
        ([unproj_tree_px(548, 252, -1.08), unproj_tree_px(512, 234, -1.18), unproj_tree_px(476, 242, -1.12), unproj_tree_px(436, 220, -0.95), unproj_tree_px(406, 204, -0.78)],
         [0.36, 0.31, 0.25, 0.18, 0.11], 1.8),
        # B1 (Trái-giữa lên đôi Liên Hoa Ngọc):
        ([unproj_tree_px(548, 226, -1.18), unproj_tree_px(512, 202, -1.42), unproj_tree_px(474, 188, -1.68), unproj_tree_px(438, 156, -1.55)],
         [0.35, 0.28, 0.21, 0.12], 1.7),
        # B2 (Đỉnh-trái lên Đại Pha Lê Pear-Cut Trái):
        ([unproj_tree_px(556, 206, -1.20), unproj_tree_px(532, 166, -1.42), unproj_tree_px(524, 122, -1.42), unproj_tree_px(502, 86, -0.55)],
         [0.36, 0.28, 0.20, 0.11], 1.9),
        # B3 (Đỉnh-giữa):
        ([unproj_tree_px(576, 202, -1.12), unproj_tree_px(566, 150, -1.22), unproj_tree_px(556, 96, -1.15)],
         [0.32, 0.22, 0.12], 1.6),
        # B4 (Trung-phải qua bánh răng 6 nan hoa trung tâm):
        ([unproj_tree_px(592, 206, -1.12), unproj_tree_px(594, 162, -1.25), unproj_tree_px(596, 112, -1.05), unproj_tree_px(602, 74, -0.45)],
         [0.33, 0.25, 0.17, 0.11], 1.7),
        # B5 (Đỉnh-phải lên Đại Pha Lê Pear-Cut Phải):
        ([unproj_tree_px(606, 208, -1.06), unproj_tree_px(624, 168, -1.12), unproj_tree_px(644, 124, -0.95), unproj_tree_px(648, 96, -0.25)],
         [0.35, 0.27, 0.19, 0.11], 1.9),
        # B6 (Phải-giữa chữ S dài ra quạt lá phải):
        ([unproj_tree_px(614, 240, -1.04), unproj_tree_px(650, 214, -0.98), unproj_tree_px(682, 186, -0.72), unproj_tree_px(718, 164, 0.05)],
         [0.35, 0.28, 0.20, 0.11], 1.9),
        # B7 (Dưới-phải vòng cung đỡ 3 lá rủ):
        ([unproj_tree_px(620, 254, -1.08), unproj_tree_px(656, 240, -1.38), unproj_tree_px(686, 236, -1.42), unproj_tree_px(712, 226, -0.62)],
         [0.32, 0.25, 0.18, 0.11], 1.6),
    ]
    top_sp, _ = eval_trunk_spine(0.95)
    for kb in range(6):
        az_c = cam_az + math.radians(76.0 + kb * 41.5)
        dir_c = Vector((math.cos(az_c), math.sin(az_c), 0.0))
        r_end = 5.20 + 0.35 * (kb % 2)
        z_end = 22.8 + 1.25 * math.sin(kb * 1.4 + 0.3)
        bough_defs.append((
            [
                top_sp + dir_c * 1.45 + Vector((0.0, 0.0, 0.85)),
                top_sp + dir_c * 3.30 + Vector((0.0, 0.0, 1.85 + 0.45 * math.cos(kb))),
                Vector((tx, ty, z_end)) + dir_c * r_end,
            ],
            [0.33, 0.22, 0.11],
            1.7,
        ))

    for ctrl_b, _rb, _tb in bough_defs:
        for ps_b in _catmull_rom_vec(ctrl_b, samples_per_seg=5):
            branch_sample_pts.append(ps_b.copy())

    # 3) `18` ĐẠI MẠCH CÁP BẠC TRÒN CHỦ LỰC CHẠY LIỀN 1 MẠCH TỪ MŨI RỄ HÀO THÉP → BẬC RỄ BONSAI LÕM → XOẮN THỪNG `48°` QUANH THÂN → VƯƠN THẲNG RA NGỌN CÀNH!
    #    - Tuyệt đối KHÔNG đan chéo ngang chữ X ở lồng trống: sóng chữ S dọc hài hòa `±6,2°`, mở thoáng 100% cửa vòm trước Hồng Ngọc (`cam_az - 14°`)!
    n_main = 18
    ruby_az = cam_az - math.radians(14.0)
    bough_strand_counts = [0] * len(bough_defs)

    # Sắp xếp thứ tự ánh xạ sao cho góc phương vị sợi cáp tại đỉnh thân gần nhất với hướng cành đích (không vắt ngang qua mặt cắt chạc ba!)
    bough_azs = [math.atan2(bd[0][-1].y - ty, bd[0][-1].x - tx) for bd in bough_defs]

    for kr in range(n_main):
        az0 = ruby_az + math.radians(21.0 + kr * (318.0 / float(n_main - 1)))
        # Nhịp uốn chữ S dọc mềm mại, đồng điệu như rễ cổ thụ thật (KHÔNG bắt chéo X ngang!)
        wave_sgn = 1.0 if math.sin(az0 - ruby_az) >= 0.0 else -1.0
        w_amp = math.radians(6.2) * wave_sgn
        is_bold = (kr % 2 == 0)

        p_moat_tip = Vector((tx + 5.72 * math.cos(az0 - w_amp * 0.5), ty + 5.72 * math.sin(az0 - w_amp * 0.5), 7.42))
        p_cage_low = Vector((tx + 5.83 * math.cos(az0 + w_amp * 0.8), ty + 5.83 * math.sin(az0 + w_amp * 0.8), 9.25))
        p_cage_hi  = Vector((tx + 5.85 * math.cos(az0 - w_amp * 0.7), ty + 5.85 * math.sin(az0 - w_amp * 0.7), 10.85))
        p_crown    = Vector((tx + 5.76 * math.cos(az0 + w_amp * 0.4), ty + 5.76 * math.sin(az0 + w_amp * 0.4), 12.10))
        az_bench   = az0 + w_amp * 0.95
        p_bench    = Vector((tx + 4.55 * math.cos(az_bench), ty + 4.55 * math.sin(az_bench), 12.40))
        az_collar  = az_bench + math.radians(14.0)
        p_collar   = Vector((tx + 3.35 * math.cos(az_collar), ty + 3.35 * math.sin(az_collar), 13.58))

        # 4 nút xoắn thừng 48° dọc eo thân (`u_tr = 0.22, 0.46, 0.70, 0.92`)
        trunk_nodes: list[Vector] = []
        az_top_end = az_collar + math.radians(118.0)
        for u_tr in (0.22, 0.46, 0.70, 0.92):
            sp_c, r_c = eval_trunk_spine(u_tr)
            az_tr = az_collar + math.radians(22.0 + 96.0 * u_tr)
            r_layer = r_c + (0.21 if is_bold else 0.14)
            trunk_nodes.append(sp_c + Vector((r_layer * math.cos(az_tr), r_layer * math.sin(az_tr), 0.0)))
            az_top_end = az_tr

        # Chọn cành đích có phương vị khớp mượt nhất với `az_top_end` (ưu tiên cành còn ít tao để mọi cành đều đủ 2–3 tao xoắn!)
        best_bi = min(
            range(len(bough_defs)),
            key=lambda bi: abs(math.remainder(bough_azs[bi] - az_top_end, 2.0 * math.pi)) + 0.55 * bough_strand_counts[bi],
        )
        s_idx = bough_strand_counts[best_bi]
        bough_strand_counts[best_bi] += 1
        b_ctrl, b_rads, b_turns = bough_defs[best_bi]
        b_arm_pts = _eval_bough_frame_points(b_ctrl, b_rads, s_idx, 3, b_turns, phase0=best_bi * 0.5)

        full_ctrl = [p_moat_tip, p_cage_low, p_cage_hi, p_crown, p_bench, p_collar] + trunk_nodes + b_arm_pts
        pts_full = _catmull_rom_vec(full_ctrl, samples_per_seg=5)

        r_root_trunk = [0.055, 0.18, 0.27, 0.32, 0.35, 0.34, 0.32, 0.30, 0.27, 0.24] if is_bold else [0.045, 0.14, 0.21, 0.25, 0.27, 0.27, 0.25, 0.24, 0.22, 0.20]
        r_branch_part = [br * 0.56 for br in b_rads]
        _add_round_wire(G, pts_full, _interp_profile(r_root_trunk + r_branch_part, len(pts_full)), mat_name="silver_cable", n_seg=10)

        # Bện len lỏi 7 SỢI DÂY XANH ĐEN NHỎ HƠN (`kr in (0, 1, 6, 11, 13, 15, 16)`) NẰM KHÍT TRONG RÃNH KHE GIỮA HAI SỢI BẠC LỚN:
        # - Rễ mặt trước cân đối cả bên trái (kr=15, 16) lẫn bên phải (kr=0, 1) viên hồng ngọc.
        # - Khi xoắn +96° lên thân chữ S, các sợi kr=11, 13, 15 lộ duyên dáng ngay mặt tiền thân cây rồi tỏa đều sang cành trái, giữa và phải chuẩn ảnh mẫu `media_1796661175074_ed2fa195.jpg`!
        if kr in (0, 1, 6, 11, 13, 15, 16):
            az_bl0 = az0 + math.radians(0.5 * (318.0 / float(n_main - 1)))
            w_bl = math.radians(6.2) * (1.0 if math.sin(az_bl0 - ruby_az) >= 0.0 else -1.0)
            p_b_moat   = Vector((tx + 5.71 * math.cos(az_bl0 - w_bl * 0.5), ty + 5.71 * math.sin(az_bl0 - w_bl * 0.5), 7.46))
            p_b_cage_l = Vector((tx + 5.82 * math.cos(az_bl0 + w_bl * 0.8), ty + 5.82 * math.sin(az_bl0 + w_bl * 0.8), 9.26))
            p_b_cage_h = Vector((tx + 5.84 * math.cos(az_bl0 - w_bl * 0.7), ty + 5.84 * math.sin(az_bl0 - w_bl * 0.7), 10.86))
            p_b_crown  = Vector((tx + 5.75 * math.cos(az_bl0 + w_bl * 0.4), ty + 5.75 * math.sin(az_bl0 + w_bl * 0.4), 12.11))
            az_b_bench = az_bl0 + w_bl * 0.95
            p_b_bench  = Vector((tx + 4.54 * math.cos(az_b_bench), ty + 4.54 * math.sin(az_b_bench), 12.41))
            az_b_col   = az_b_bench + math.radians(14.0)
            p_b_collar = Vector((tx + 3.34 * math.cos(az_b_col), ty + 3.34 * math.sin(az_b_col), 13.59))

            blue_trunk: list[Vector] = []
            az_b_top_end = az_b_col + math.radians(118.0)
            for idx_ut, u_tr in enumerate((0.22, 0.46, 0.70, 0.92)):
                sp_c, r_c = eval_trunk_spine(u_tr)
                az_tr_b = az_b_col + math.radians(22.0 + 96.0 * u_tr)
                # Nằm khít đáy rãnh chữ V giữa 2 bắp cáp bạc lớn (`r_crest = r_c + 0.42..0.45` nhô 2–3 cm khỏi đáy khe `r_c + 0.41` nhưng thấp hơn đỉnh cáp bạc `r_c + 0.51`!)
                weave_lift = 0.295 if (idx_ut % 2 == 0) else 0.255
                blue_trunk.append(sp_c + Vector(((r_c + weave_lift) * math.cos(az_tr_b), (r_c + weave_lift) * math.sin(az_tr_b), 0.0)))
                az_b_top_end = az_tr_b

            # Chọn đúng cành có hướng khớp nhất với đỉnh sợi xanh đen tại ngọn thân để vươn mượt dọc khe xoắn cành chữ S!
            best_bi_blue = min(
                range(len(bough_defs)),
                key=lambda bi: abs(math.remainder(bough_azs[bi] - az_b_top_end, 2.0 * math.pi)),
            )
            bb_ctrl, bb_rads, bb_turns = bough_defs[best_bi_blue]
            b_blue_pts = _eval_bough_frame_points(bb_ctrl, [r * 1.15 for r in bb_rads], 1, 3, bb_turns, phase0=best_bi_blue * 0.5 + 1.05)
            pts_blue = _catmull_rom_vec([p_b_moat, p_b_cage_l, p_b_cage_h, p_b_crown, p_b_bench, p_b_collar] + blue_trunk + b_blue_pts, samples_per_seg=5)
            rb_prof = [0.032, 0.095, 0.135, 0.155, 0.165, 0.165, 0.158, 0.150, 0.140, 0.125] + [br * 0.34 for br in bb_rads]
            _add_round_wire(G, pts_blue, _interp_profile(rb_prof, len(pts_blue)), mat_name="blued_wire", n_seg=8)

        # Sợi rễ nhánh phụ chữ S thanh mảnh tách nhẹ từ bậc vai trống xuống hào (cùng chiều sóng, KHÔNG đan chữ X!)
        if kr % 3 == 1:
            az_sub = az0 + math.radians(7.2)
            sub_ctrl = [
                p_bench,
                Vector((tx + 5.76 * math.cos(az_sub + w_amp * 0.3), ty + 5.76 * math.sin(az_sub + w_amp * 0.3), 12.06)),
                Vector((tx + 5.84 * math.cos(az_sub - w_amp * 0.5), ty + 5.84 * math.sin(az_sub - w_amp * 0.5), 10.15)),
                Vector((tx + 5.73 * math.cos(az_sub + w_amp * 0.4), ty + 5.73 * math.sin(az_sub + w_amp * 0.4), 7.52)),
            ]
            pts_sub = _catmull_rom_vec(sub_ctrl, samples_per_seg=5)
            _add_round_wire(G, pts_sub, _interp_profile([0.20, 0.17, 0.13, 0.045], len(pts_sub)), mat_name="silver_cable", n_seg=9)

    # Bổ sung tao cáp bạc xoắn phụ từ giữa thân lên các cành nào mới có < 3 tao để MỌI CÀNH BONSAI ĐỀU ĐỦ 3 TAO BẠC XOẮN ĐẦY ĐẶN!
    for bi, (b_ctrl, b_rads, b_turns) in enumerate(bough_defs):
        while bough_strand_counts[bi] < 3:
            s_idx = bough_strand_counts[bi]
            bough_strand_counts[bi] += 1
            az_b = bough_azs[bi]
            stem_start = []
            for u_tr in (0.48, 0.72, 0.92):
                sp_c, r_c = eval_trunk_spine(u_tr)
                az_tr = az_b - math.radians(46.0 * (1.0 - u_tr)) + s_idx * 0.22
                stem_start.append(sp_c + Vector(((r_c + 0.14) * math.cos(az_tr), (r_c + 0.14) * math.sin(az_tr), 0.0)))
            b_arm_pts = _eval_bough_frame_points(b_ctrl, b_rads, s_idx, 3, b_turns, phase0=bi * 0.5)
            pts_fill = _catmull_rom_vec(stem_start + b_arm_pts, samples_per_seg=5)
            r_fill = [0.16, 0.21, 0.20] + [br * 0.54 for br in b_rads]
            _add_round_wire(G, pts_fill, _interp_profile(r_fill, len(pts_fill)), mat_name="silver_cable", n_seg=9)

    kd = KDTree(len(branch_sample_pts))
    for idx, pt in enumerate(branch_sample_pts):
        kd.insert(pt, idx)
    kd.balance()
    return G, kd


def _connect_silver_tendril(G, target_pt: Vector, kd: KDTree, r_start: float = 0.10, r_end: float = 0.052) -> None:
    hit_co, _idx, dist = kd.find(target_pt)
    if hit_co is None or dist < 0.14:
        return
    drop = min(1.0, dist * 0.22)
    ctrl = [
        hit_co,
        hit_co.lerp(target_pt, 0.36) + Vector((0.0, 0.0, -0.15 * drop)),
        hit_co.lerp(target_pt, 0.72) + Vector((0.0, 0.0,  0.11 * drop)),
        target_pt,
    ]
    pts = _catmull_rom_vec(ctrl, samples_per_seg=4)
    np_c = len(pts)
    _add_round_wire(G, pts, [r_start + (r_end - r_start) * (i / float(np_c - 1)) for i in range(np_c)], "silver_cable", n_seg=8)


# ---------------- 4. Đại Pha Lê Pear-Cut, Cúc Ngọc Cắt Giác Kín Lòng Bánh Răng & Lá Vàng Chạm Lọng Xuyên Sáng ----------------

def _add_pear_cut_teardrop_crystal(G, center: Vector, up_dir: Vector, radius: float, height: float, mat_crystal: str, mat_bezel: str) -> None:
    z_ax = up_dir.normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(z_ax.x) < 0.85 else Vector((0.0, 1.0, 0.0))
    x_ax = z_ax.cross(ref).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    M = Matrix((
        (x_ax.x, y_ax.x, z_ax.x, center.x),
        (x_ax.y, y_ax.y, z_ax.y, center.y),
        (x_ax.z, y_ax.z, z_ax.z, center.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    prof = [
        (0.008, -height * 0.46),
        (radius * 0.70, -height * 0.32),
        (radius * 1.04, -height * 0.12),
        (radius * 0.90,  height * 0.14),
        (radius * 0.54,  height * 0.42),
        (radius * 0.22,  height * 0.66),
        (0.005,          height * 0.84),
    ]
    G.lathe(M, prof, 10, mat_crystal, cap=True)
    G.lathe(
        M,
        [(0.02, -height * 0.49), (radius * 0.34, -height * 0.49), (radius * 0.40, -height * 0.39), (0.02, -height * 0.39)],
        10, mat_bezel, cap=True,
    )


def _add_radial_crystal_rosette(G, center: Vector, normal_dir: Vector, radius: float, n_petals: int = 12, lotus_tilt: bool = False) -> None:
    """Đóa cúc / liên hoa pha lê ngọc lam cắt giác nhiều tầng có đệm pha lê đa diện lót kín lòng bánh răng vàng (`0` hở nền trắng, `0` lem che răng vàng!)."""
    z_ax = normal_dir.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(z_ax.z) < 0.90 else Vector((1.0, 0.0, 0.0))
    x_ax = ref.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    R_basis = Matrix((
        (x_ax.x, y_ax.x, z_ax.x, center.x),
        (x_ax.y, y_ax.y, z_ax.y, center.y),
        (x_ax.z, y_ax.z, z_ax.z, center.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    # Đế pha lê cắt giác 10 cạnh lấp kín 100% khe sáng trong lòng vành bánh răng
    G.lathe(
        R_basis,
        [(0.01, -radius * 0.22), (radius * 0.88, -radius * 0.06), (radius * 0.84, radius * 0.14), (0.01, radius * 0.28)],
        10, "turquoise_crystal", cap=True,
    )
    G.lathe(R_basis, [(0.008, 0.05), (radius * 0.16, 0.05), (radius * 0.18, 0.20), (0.008, 0.28)], 10, "brass_gold", cap=True)

    tiers = (
        ((n_petals, radius * 1.08, 15.0, 0.0), (n_petals, radius * 0.80, 35.0, math.pi / n_petals), (7, radius * 0.50, 56.0, 0.25))
        if lotus_tilt else
        ((n_petals, radius * 1.02, 11.0, 0.0), (n_petals, radius * 0.72, 28.0, math.pi / n_petals), (8, radius * 0.44, 50.0, 0.15))
    )
    w_fac = 0.39 if lotus_tilt else 0.34
    for tier_i, (n_p, r_len, tilt_deg, phase) in enumerate(tiers):
        for k in range(n_p):
            ang = 2.0 * math.pi * k / n_p + phase
            Mp = R_basis @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((radius * 0.06, 0.0, 0.05 + 0.04 * tier_i)) @ Matrix.Rotation(math.radians(-tilt_deg), 4, "Y")
            vb, vt_p, vl, vr, vu, vd = [G.bm.verts.new(Mp @ p) for p in (
                Vector((0.0, 0.0, 0.0)),
                Vector((r_len, 0.0, 0.08)),
                Vector((r_len * 0.52,  r_len * w_fac, 0.02)),
                Vector((r_len * 0.52, -r_len * w_fac, 0.02)),
                Vector((r_len * 0.48, 0.0,  r_len * 0.21)),
                Vector((r_len * 0.48, 0.0, -r_len * 0.15)),
            )]
            for tri in ((vb, vr, vu), (vb, vu, vl), (vb, vl, vd), (vb, vd, vr), (vr, vt_p, vu), (vu, vt_p, vl), (vl, vt_p, vd), (vd, vt_p, vr)):
                G.face(list(tri), "turquoise_crystal").smooth = False


def _add_openwork_gold_filigree_leaf(G, base_pt: Vector, tip_pt: Vector, normal_hint: Vector, width: float) -> None:
    axis = tip_pt - base_pt
    L = axis.length
    if L < 0.20:
        return
    u_ax = axis.normalized()
    n_ax = normal_hint - u_ax * normal_hint.dot(u_ax)
    if n_ax.length < 1e-4:
        n_ax = u_ax.cross(Vector((0.0, 0.0, 1.0)))
    if n_ax.length < 1e-4:
        n_ax = Vector((0.0, 1.0, 0.0))
    n_ax.normalize()
    w_ax = n_ax.cross(u_ax).normalized()

    ts = (0.0, 0.10, 0.24, 0.42, 0.60, 0.76, 0.90, 1.0)
    ws = (0.03, 0.36, 0.76, 1.00, 0.88, 0.58, 0.26, 0.02)
    bar_r = max(0.044, width * 0.062)

    def spine_pt(t_val: float) -> Vector:
        arch = math.sin(math.pi * t_val) * L * 0.042
        return base_pt + u_ax * (L * t_val) + n_ax * arch

    for sgn in (-1.0, 1.0):
        rim_pts = [spine_pt(t_s) + w_ax * (sgn * width * 0.48 * w_s) for t_s, w_s in zip(ts, ws)]
        rim_rads = [bar_r * (0.88 + 0.28 * math.sin(math.pi * t_s)) for t_s in ts]
        G.tube(rim_pts, rim_rads, 7, "brass_gold", cap=True)

    mid_pts = [base_pt - u_ax * 0.16] + [spine_pt(t_s) for t_s in (0.0, 0.25, 0.50, 0.75, 1.02)]
    G.tube(mid_pts, [bar_r * 1.20, bar_r * 1.15, bar_r * 1.04, bar_r * 0.92, bar_r * 0.76, bar_r * 0.50], 7, "brass_gold", cap=True)

    for t0, t1, w1 in (
        (0.08, 0.24, 0.70),
        (0.22, 0.40, 0.94),
        (0.38, 0.56, 0.96),
        (0.54, 0.72, 0.78),
        (0.70, 0.86, 0.46),
    ):
        p_in = spine_pt(t0)
        for sgn in (-1.0, 1.0):
            p_mid = spine_pt(0.5 * (t0 + t1)) + w_ax * (sgn * width * 0.25 * w1) + n_ax * 0.012
            p_out = spine_pt(t1) + w_ax * (sgn * width * 0.46 * w1)
            G.tube([p_in, p_mid, p_out], [bar_r * 0.84, bar_r * 0.78, bar_r * 0.68], 6, "brass_gold", cap=True)


def build_clockwork_sacred_tree_360(ctx, parent: bpy.types.Object, GeoCls, canopy_gears: list[dict]) -> dict:
    G_trunk, kd = build_woven_wire_trunk_and_boughs(ctx, parent, GeoCls)
    fwd, right, up, _fxy, _rxy, _f_px = cam_basis()

    G_cryst = GeoCls()
    G_leaves = GeoCls()

    # 1) 16 Bánh răng đồng vàng tán cây: LỘ RÕ 100% RĂNG VÀNG, lồng khít Đại Pha Lê Pear-Cut & Cúc Ngọc Đa Diện Kín Lòng!
    for idx_g, g in enumerate(canopy_gears):
        gid = g["id"]
        if gid == "g_trunk_heart":
            continue
        c_pt = Vector(g["center_m"])
        ax_v = Vector(g["axis"]).normalized()
        _connect_silver_tendril(G_trunk, c_pt - ax_v * 0.16, kd, r_start=0.12, r_end=0.068)

        if idx_g == 0:
            u0 = (up - right * 0.18).normalized()
            _add_pear_cut_teardrop_crystal(G_cryst, c_pt - u0 * 0.06 + ax_v * 0.08, u0, 0.86, 2.38, "turquoise_crystal", "brass_gold")
        elif idx_g == 1:
            u1 = (up + right * 0.38).normalized()
            _add_pear_cut_teardrop_crystal(G_cryst, c_pt - u1 * 0.05 + ax_v * 0.08, u1, 0.82, 2.26, "turquoise_crystal", "brass_gold")
        elif idx_g == 2:
            _add_radial_crystal_rosette(G_cryst, c_pt + ax_v * 0.06, ax_v, radius=0.46, n_petals=9, lotus_tilt=True)
        elif idx_g in (3, 4):
            lot_dir = (ax_v - right * 0.32 + up * 0.36).normalized()
            _add_radial_crystal_rosette(G_cryst, c_pt + ax_v * 0.08, lot_dir, radius=0.90 if idx_g == 3 else 0.78, n_petals=10, lotus_tilt=True)
        elif idx_g == 8:
            lot_dir = (ax_v + right * 0.34 + up * 0.36).normalized()
            _add_radial_crystal_rosette(G_cryst, c_pt + ax_v * 0.08, lot_dir, radius=0.74, n_petals=9, lotus_tilt=True)
        else:
            r_in = float(g.get("inner_radius_m", 0.58))
            _add_radial_crystal_rosette(G_cryst, c_pt + ax_v * 0.03, ax_v, radius=r_in * 1.04, n_petals=12, lotus_tilt=False)

    # 2) Đệm hoa pha lê tầng hậu dày mẩy đặt LÙI PHÍA SAU CÀNH (`s_b >= +0.55 m` — tôn vòm tán dày đặn ngọc lam đúng ảnh gốc mà KHÔNG che bánh răng vàng hay cành bạc mặt trước!)
    backdrop_rosettes = [
        (422.0, 206.0,  0.45, 0.78),
        (456.0, 224.0,  0.55, 0.72),
        (474.0, 122.0,  0.65, 0.86),
        (494.0, 152.0,  0.75, 0.82),
        (500.0,  94.0,  0.75, 0.88),
        (560.0,  66.0,  0.65, 0.90),
        (554.0, 144.0,  1.05, 0.86),
        (572.0, 108.0,  0.95, 0.84),
        (604.0,  72.0,  0.55, 0.92),
        (618.0, 112.0,  0.85, 0.88),
        (624.0, 142.0,  0.95, 0.84),
        (684.0, 152.0,  0.75, 0.88),
        (694.0, 180.0,  0.85, 0.80),
        (520.0, 172.0,  1.15, 0.82),
        (642.0, 174.0,  0.95, 0.84),
    ]
    n_front = (-fwd + Vector((0.0, 0.0, 0.25))).normalized()
    for u_b, v_b, s_b, rad_d in backdrop_rosettes:
        bp = unproj_tree_px(u_b, v_b, s_b)
        _add_radial_crystal_rosette(G_cryst, bp, n_front, rad_d, n_petals=11, lotus_tilt=False)
        _connect_silver_tendril(G_trunk, bp, kd, r_start=0.085, r_end=0.048)

    tx, ty = TREE_CW_CENTER
    cam_az = math.atan2(_CAM_C.y - ty, _CAM_C.x - tx)
    for k_az in range(18):
        az = 2.0 * math.pi * k_az / 18.0 + 0.10 * math.sin(k_az * 2.1)
        if abs(math.remainder(az - cam_az, 2.0 * math.pi)) < 0.62:
            continue
        r_ring = 5.10 + 0.42 * math.cos(k_az * 1.7)
        z_ring = 23.2 + 1.45 * math.sin(k_az * 1.3)
        bp = Vector((tx + r_ring * math.cos(az), ty + r_ring * math.sin(az), z_ring))
        out_n = Vector((math.cos(az), math.sin(az), 0.42)).normalized()
        _add_radial_crystal_rosette(G_cryst, bp, out_n, 0.88, n_petals=11, lotus_tilt=False)
        _connect_silver_tendril(G_trunk, bp, kd, r_start=0.095, r_end=0.05)

    # 3) 18 Chiếc Lá Vàng Kim Hoàn Chạm Lọng Xuyên Sáng Mặt Hero + 26 Chiếc Lá Vòm Hậu `360°`!
    hero_leaves = [
        (504.0,  88.0, 492.0,  34.0,  0.25, 0.94),
        (490.0, 104.0, 460.0,  66.0,  0.20, 0.94),
        (484.0, 122.0, 444.0, 102.0,  0.15, 0.90),
        (556.0,  62.0, 548.0,  26.0,  0.45, 0.86),
        (634.0, 100.0, 672.0,  50.0,  0.45, 0.98),
        (662.0, 122.0, 706.0,  86.0,  0.55, 0.92),
        (424.0, 160.0, 372.0, 136.0, -0.45, 0.98),
        (418.0, 180.0, 366.0, 168.0, -0.30, 0.98),
        (418.0, 214.0, 372.0, 214.0, -0.15, 0.96),
        (438.0, 232.0, 396.0, 256.0, -0.05, 0.92),
        (458.0, 242.0, 438.0, 282.0,  0.05, 0.90),
        (712.0, 158.0, 760.0, 132.0,  0.85, 0.98),
        (714.0, 174.0, 766.0, 172.0,  0.80, 0.96),
        (714.0, 202.0, 766.0, 200.0,  0.65, 0.98),
        (704.0, 236.0, 754.0, 264.0,  0.20, 0.94),
        (668.0, 250.0, 670.0, 300.0, -0.65, 0.88),
        (682.0, 250.0, 702.0, 298.0, -0.55, 0.90),
        (698.0, 244.0, 738.0, 274.0, -0.25, 0.88),
    ]
    n_hero_face = (-fwd + Vector((0.0, 0.0, 0.28))).normalized()
    for ub, vb, ut, vt, sr, w_lf in hero_leaves:
        p_b = unproj_tree_px(ub, vb, sr)
        p_t = unproj_tree_px(ut, vt, sr + 0.08)
        _add_openwork_gold_filigree_leaf(G_leaves, p_b, p_t, n_hero_face, w_lf)
        _connect_silver_tendril(G_trunk, p_b, kd, r_start=0.082, r_end=0.044)

    for k_lf in range(26):
        az = 2.0 * math.pi * k_lf / 26.0 + 0.07 * math.cos(k_lf * 3.1)
        if abs(math.remainder(az - cam_az, 2.0 * math.pi)) < 0.56:
            continue
        r_in_lf = 5.25 + 0.40 * math.sin(k_lf * 1.9)
        r_out_lf = r_in_lf + 2.00 + 0.24 * math.cos(k_lf * 2.7)
        z_b = 22.9 + 2.10 * math.sin(k_lf * 1.5 + 0.4)
        z_t = z_b + 0.45 + 0.35 * math.cos(k_lf * 2.1)
        p_b = Vector((tx + r_in_lf * math.cos(az), ty + r_in_lf * math.sin(az), z_b))
        p_t = Vector((tx + r_out_lf * math.cos(az), ty + r_out_lf * math.sin(az), z_t))
        n_up = Vector((-0.22 * math.cos(az), -0.22 * math.sin(az), 0.96)).normalized()
        _add_openwork_gold_filigree_leaf(G_leaves, p_b, p_t, n_up, 0.94)
        _connect_silver_tendril(G_trunk, p_b, kd, r_start=0.082, r_end=0.044)

    bmesh.ops.recalc_face_normals(G_trunk.bm, faces=G_trunk.bm.faces)
    bmesh.ops.recalc_face_normals(G_cryst.bm, faces=G_cryst.bm.faces)
    bmesh.ops.recalc_face_normals(G_leaves.bm, faces=G_leaves.bm.faces)
    for f_cr in G_cryst.bm.faces:
        f_cr.smooth = False
    for f_lf in G_leaves.bm.faces:
        f_lf.smooth = True

    trunk_ob = G_trunk.build(ctx, "CW_sacred_tree_trunk", parent, uv=0.55, smooth=True)
    cryst_ob = G_cryst.build(ctx, "CW_canopy_crystal_blossoms", parent, uv=0.85, smooth=False)
    leaves_ob = G_leaves.build(ctx, "CW_canopy_filigree_leaves", parent, uv=0.85, smooth=True)

    xs_c, ys_c = [], []
    for ob_c in (cryst_ob, leaves_ob):
        for v in ob_c.data.vertices:
            xs_c.append(v.co.x)
            ys_c.append(v.co.y)
    span_x = max(xs_c) - min(xs_c)
    span_y = max(ys_c) - min(ys_c)
    return {
        "trunk": trunk_ob,
        "crystals": cryst_ob,
        "leaves": leaves_ob,
        "canopy_span_x_m": round(span_x, 3),
        "canopy_span_y_m": round(span_y, 3),
        "canopy_xy_aspect": round(span_x / max(1e-4, span_y), 4),
    }
