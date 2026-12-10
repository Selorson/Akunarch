r"""
Hệ Băng Chuyền Đi Bộ Kiểu Sân Bay (`Airport Moving Walkway`) + Cầu Vòm Thang Cuốn Có Bậc (`Stepped Arch Escalator`)
CHUYỂN ĐỘNG LIỀN MỘT VÒNG KHÉP KÍN TỪ BỜ NAM QUA CẦU VÒM VÒNG QUANH BẢO LẦU SANG BẾN ĐÔNG
(`148` tấm bậc đồng bộ dùng chung `1` mesh, `0` miếng trượt vàng lẻ, `0` chớp nháy nhiều nơi)
+ Thuyền Gondola chạy mượt từ đầu sông Tây-Bắc tới cuối sông Đông-Nam rồi lặp lại (`eval_sailing_boat_pose`)
+ Dây Xích Con Lăn Đồng Trung Tâm Giữa Sông (`1` vòng nguyên chiều dài sông, tốc độ chậm `24,0 s`).
"""

from __future__ import annotations

import math
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import _behadona_clockwork_superstructures as cws


# ---------------- 1. Xích Con Lăn Đồng Trung Tâm Giữa Sông (`1` Vòng Liền Mạch `CW_river_chain_0..47`) ----------------

def _build_river_chain_link_mesh(GeoCls, mats: dict) -> bpy.types.Mesh:
    Gc = GeoCls(mats)
    for sy in (-1.0, 1.0):
        Gc.box((0.0, sy * 0.145, 0.0), (1.68, 0.044, 0.098), "brass_gold")
        Gc.box((0.0, sy * 0.172, 0.0), (1.50, 0.016, 0.064), "aged_bronze")
    M_y = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for x_pin in (-0.70, -0.42, -0.14, +0.14, +0.42, +0.70):
        M_p = Matrix.Translation((x_pin, 0.0, 0.0)) @ M_y
        Gc.lathe(
            M_p,
            [(0.008, -0.118), (0.062, -0.118), (0.062, +0.118), (0.008, +0.118)],
            12, "brass_gold", cap=True,
        )
        Gc.lathe(
            M_p,
            [(0.005, -0.194), (0.028, -0.194), (0.028, +0.194), (0.005, +0.194)],
            8, "steel_bright", cap=True,
        )

    bmesh.ops.recalc_face_normals(Gc.bm, faces=Gc.bm.faces[:])
    uv_lay = Gc.bm.loops.layers.uv.verify()
    for f in Gc.bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_lay].uv = (co.x * 1.8, co.y * 1.8 + co.z)
    me = bpy.data.meshes.new("CW_river_roller_chain_mesh")
    Gc.bm.to_mesh(me)
    Gc.bm.free()
    for mk in Gc.mat_keys:
        me.materials.append(mats[mk])
    return me


def eval_river_chain_pose(
    idx_link: int,
    n_links: int,
    u_idle: float,
    y_rack: float = -12.40,
) -> tuple[Vector, Quaternion]:
    x0_top, x1_top = -21.45, +21.18
    x0_ret, x1_ret = -20.45, +19.85
    s = (0.02 + idx_link / float(n_links) + u_idle) % 1.0
    pitch = 0.0
    if s <= 0.50:
        w = s / 0.50
        xv = x0_top + (x1_top - x0_top) * w
        edge_sink = math.sin(math.pi * min(1.0, min(w, 1.0 - w) / 0.05))
        zv = 0.81 + 0.105 * edge_sink
        if xv > 20.55:
            u_nose = min(1.0, (xv - 20.55) / 0.65)
            zv += 0.05 * math.sin(math.pi * u_nose) - 0.06 * (u_nose ** 1.8)
            pitch = 0.28 * u_nose
    else:
        w = 1.0 - (s - 0.50) / 0.50
        xv = x0_ret + (x1_ret - x0_ret) * w
        zv = 0.64
    return Vector((xv, y_rack, zv)), Quaternion(Vector((0.0, 1.0, 0.0)), pitch)


def build_river_chain_loop_nodes(
    scene: bpy.types.Scene,
    mats: dict,
    GeoCls,
    root: bpy.types.Object,
    y_rack: float = -12.40,
    n_links: int = 48,
) -> list[tuple[bpy.types.Object, int, int]]:
    chain_mesh = _build_river_chain_link_mesh(GeoCls, mats)
    items = []
    for k in range(n_links):
        ob = bpy.data.objects.new(f"CW_river_chain_{k}", chain_mesh)
        scene.collection.objects.link(ob)
        ob.parent = root
        ob.rotation_mode = "QUATERNION"
        loc0, q0 = eval_river_chain_pose(k, n_links, 0.0, y_rack=y_rack)
        ob.location = loc0
        ob.rotation_quaternion = q0
        items.append((ob, k, n_links))
    return items


# ---------------- 2. Thuyền Gondola Chạy Từ Đầu Sông Tới Cuối Sông Rồi Lặp Lại (`eval_sailing_boat_pose`) ----------------

def eval_sailing_boat_pose(
    u_idle: float,
    y_rack: float = -12.40,
    base_scale: float = 1.08,
) -> tuple[Vector, Quaternion, Vector]:
    """Cho Thuyền Gondola chạy chậm rãi từ đầu sông Tây-Bắc (`x = -18.5 m`) xuyên qua gầm Cầu Vòm (`x = -6.20 m`)
    tới cuối sông Đông-Nam (`x = +18.2 m`), mượt mà thu nhỏ biến mất ở cuối sông rồi xuất hiện lại ở đầu sông!
    Pha khởi đầu đặt tại `u_offset = 0.62` để ngay khung `t = 0` (ảnh chụp tĩnh & QA4), thuyền vẫn đang lướt đẹp ở giữa vịnh trước Bảo Lầu!"""
    u = (u_idle + 0.62) % 1.0
    x_start, x_end = -18.6, +18.2
    active_frac = 0.90

    if u <= active_frac:
        w = u / active_frac
        xv = x_start + (x_end - x_start) * w
        # Hiện dần ở 6% đầu sông & biến mất êm ở 6% cuối sông
        fade_in = min(1.0, w / 0.06)
        fade_out = min(1.0, (1.0 - w) / 0.06)
        sc = base_scale * max(0.001, math.sin(0.5 * math.pi * min(fade_in, fade_out)))
        bob_z = 0.055 * math.sin(2.0 * math.pi * u)
        pitch = math.radians(1.0 * math.cos(2.0 * math.pi * u))
        zv = 1.20 + bob_z
    else:
        # Biến mất hoàn toàn (`scale = 0.001`) ẩn trong hộp ray giữa ở `z = 0.65 m` khi hồi về đầu sông Tây-Bắc
        w_ret = (u - active_frac) / (1.0 - active_frac)
        xv = x_end + (x_start - x_end) * w_ret
        sc = 0.001
        zv = 0.65
        pitch = 0.0

    return Vector((xv, y_rack, zv)), Quaternion(Vector((0.0, 1.0, 0.0)), pitch), Vector((sc, sc, sc))


# ---------------- 3. Hệ Băng Chuyền Đi Bộ Sân Bay + Thang Cuốn Cầu Vòm Liền Mạch (`CW_belt_tread_0..147`) ----------------

def _catmull_with_end_anchors(
    ctrl: list[tuple[float, float]],
    ghost_start: tuple[float, float],
    ghost_end: tuple[float, float],
    subdiv: int = 8,
) -> list[tuple[float, float]]:
    pts = [np.array(p, dtype=np.float64) for p in [ghost_start, *ctrl, ghost_end]]
    out: list[tuple[float, float]] = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(subdiv):
            t = k / float(subdiv)
            t2, t3 = t * t, t * t * t
            q = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append((float(q[0]), float(q[1])))
    out.append((float(pts[-2][0]), float(pts[-2][1])))
    return out


class UnifiedShoreToShoreCurve:
    """Đường cong 3D thống nhất một mạch `C¹` từ Bờ Nam (Đình Thủy Tạ) -> Cung chữ S bờ Nam ->
    thẳng qua Cầu Vòm (`x = -6.20`) -> vòng trọn `360°` quanh Bảo Lầu -> đỉnh thang Bến Đông."""

    def __init__(self, z_south: float = 1.92, z_north: float = 2.58):
        xb = cws.BRIDGE_XB
        by0 = cws.BRIDGE_Y0
        by1 = cws.BRIDGE_Y1

        south_ctrl = [
            ( +9.45, -21.45),
            ( +6.35, -22.25),
            ( +2.10, -23.05),
            ( -2.20, -22.95),
            ( -5.05, -21.95),
            ( -6.05, -20.85),
            (    xb,    by0),
        ]
        south_xy = _catmull_with_end_anchors(
            south_ctrl,
            ghost_start=(+12.20, -20.90),
            ghost_end=(xb, by0 + 1.25),
            subdiv=8,
        )
        pts_3d: list[tuple[float, float, float]] = [(x, y, z_south) for x, y in south_xy[:-1]]

        n_br = 44
        for k in range(n_br):
            yv = by0 + (by1 - by0) * (k / float(n_br))
            pts_3d.append((xb, float(yv), float(cws.bridge_deck_z(yv))))

        north_ctrl = [
            (    xb,    by1),
            ( -6.32,  -3.15),
            ( -7.45,  +0.15),
            ( -8.95,  +3.65),
            ( -9.55,  +7.25),
            ( -8.85, +11.50),
            ( -6.15, +15.15),
            ( -1.95, +16.95),
            ( +2.25, +17.35),
            ( +6.55, +16.95),
            (+10.55, +15.15),
            (+13.15, +11.55),
            (+13.95,  +7.15),
            (+14.45,  +3.10),
            (+14.85,  -0.38),
        ]
        north_xy = _catmull_with_end_anchors(
            north_ctrl,
            ghost_start=(xb, by1 - 1.25),
            ghost_end=(+14.95, -2.20),
            subdiv=8,
        )
        for x, y in north_xy:
            pts_3d.append((x, y, z_north))

        arr = np.array(pts_3d, dtype=np.float64)
        diffs = arr[1:] - arr[:-1]
        dls = np.sqrt(np.sum(diffs * diffs, axis=1))
        self.s_cum = np.concatenate([[0.0], np.cumsum(dls)])
        self.total_len = float(self.s_cum[-1])
        self.xs = arr[:, 0]
        self.ys = arr[:, 1]
        self.zs = arr[:, 2]

        horiz = np.hypot(diffs[:, 0], diffs[:, 1])
        yaws = np.arctan2(diffs[:, 1], diffs[:, 0])
        self.yaws = np.unwrap(np.concatenate([yaws, [yaws[-1]]]))
        pitches = np.arctan2(diffs[:, 2], np.maximum(horiz, 1e-6))
        self.pitches = np.concatenate([pitches, [pitches[-1]]])

    def sample_s(self, s_m: float) -> tuple[float, float, float, float, float]:
        sq = min(self.total_len, max(0.0, float(s_m)))
        x = float(np.interp(sq, self.s_cum, self.xs))
        y = float(np.interp(sq, self.s_cum, self.ys))
        z = float(np.interp(sq, self.s_cum, self.zs))
        yaw = float(np.interp(sq, self.s_cum, self.yaws))
        pitch = float(np.interp(sq, self.s_cum, self.pitches))
        return x, y, z, yaw, pitch


def _build_airport_escalator_tread_mesh(GeoCls, mats: dict) -> bpy.types.Mesh:
    """Đúc 1 tấm bậc lai `Băng Chuyền Sân Bay / Thang Cuốn` đồng bộ `2-manifold` (`dài 0,59 m × rộng 2,04 m`):
    - Giữ mặt trên PHẲNG NGANG (`pitch = 0°`): khi đi trên đường bằng hai bờ, các tấm ghép sát khít phẳng như băng chuyền đi bộ sân bay (`moving walkway`);
      khi leo lên dốc Cầu Vòm, các tấm tự động giật bậc nằm ngang nối nhau như bậc thang cuốn thật (`stepped escalator`), với cổ bậc đặc cao `0,22 m` che kín khe dưới!
    - Sắc thép–đá xám ấm đồng nhất (`pewter_deck` + 7 rãnh lược dọc `bridge_slate` + đường chỉ mũi đồng mảnh `brass_warm`) nên chạy cực kỳ êm mắt, `0` chớp nháy loang lổ!"""
    Gt = GeoCls(mats)
    # Thân bậc kèm cổ bậc đứng (`z_local ∈ [-0.21, +0.025]`) che kín tuyệt đối khoảng hở khi bậc bước lên/xuống dốc vòm cầu!
    Gt.box((0.0, 0.0, -0.092), (0.58, 2.04, 0.235), "bridge_slate")
    # Mặt sàn chống trượt phẳng xám ấm
    Gt.box((0.0, 0.0, 0.032), (0.56, 2.00, 0.024), "pewter_deck")
    # Đường viền mũi bậc đồng ấm mảnh tinh tế (`0.038 m`) để thấy rõ nhịp trôi êm ái của cả băng chuyền & bậc thang cuốn
    Gt.box((+0.265, 0.0, 0.044), (0.038, 1.98, 0.012), "brass_warm")
    # 7 rãnh lược chống trượt chạy dọc chiều di chuyển (`+X`) đúng chuẩn băng chuyền đi bộ sân bay
    for ky in (-0.75, -0.50, -0.25, 0.0, +0.25, +0.50, +0.75):
        Gt.box((-0.02, ky, 0.045), (0.48, 0.046, 0.010), "armor_slate")

    bmesh.ops.recalc_face_normals(Gt.bm, faces=Gt.bm.faces[:])
    uv_lay = Gt.bm.loops.layers.uv.verify()
    for f in Gt.bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_lay].uv = (co.x * 1.4, co.y * 1.4 + co.z)
    me = bpy.data.meshes.new("CW_belt_tread_mesh")
    Gt.bm.to_mesh(me)
    Gt.bm.free()
    for mk in Gt.mat_keys:
        me.materials.append(mats[mk])
    return me


def eval_belt_tread_pose(
    curve: UnifiedShoreToShoreCurve,
    tread_idx: int,
    n_treads: int,
    u_idle: float,
) -> tuple[Vector, Quaternion]:
    """Tính tọa độ & góc xoay ngang `yaw` (giữ mặt bậc phẳng ngang `pitch = 0°` ở mọi vị trí!) cho tấm `tread_idx`:
    - `90,5%` chu kỳ (`s_cyc <= 0.905`): chạy liên tục một mạch suốt toàn tuyến `~84 m` từ Bờ Nam (băng chuyền phẳng) ->
      Cầu Vòm (tự động xếp thành bậc thang cuốn ngang!) -> Vòng `360°` Bảo Lầu (băng chuyền phẳng) -> Bến Đông.
    - `9,5%` chu kỳ còn lại (`s_cyc > 0.905`): hồi ngầm sâu `z = -1.28 m` hoàn toàn trong lòng khối đặc `CW_chassis_body`!"""
    L = curve.total_len
    active_frac = 0.905
    s_cyc = (tread_idx / float(n_treads) + u_idle) % 1.0

    if s_cyc <= active_frac:
        w = s_cyc / active_frac
        s_m = w * L
        x, y, z, yaw, _ = curve.sample_s(s_m)
        # Chỉ lặn nhẹ ở đúng 2 cửa lược đầu mút (Bờ Nam `s < 0.70 m` & Bến Đông `s > L - 0.70 m`), tuyệt đối không lặn giữa đường!
        edge_m = min(s_m, L - s_m)
        sink = 0.0 if edge_m >= 0.70 else 0.16 * (1.0 - edge_m / 0.70)
        zv = z + 0.015 - sink
        return Vector((x, y, zv)), Quaternion(Vector((0.0, 0.0, 1.0)), yaw)

    w_ret = (s_cyc - active_frac) / (1.0 - active_frac)
    x_end, y_end, _, yaw_end, _ = curve.sample_s(L)
    x_beg, y_beg, _, yaw_beg, _ = curve.sample_s(0.0)
    xr = x_end + (x_beg - x_end) * w_ret
    yr = y_end + (y_beg - y_end) * w_ret
    dyaw = ((yaw_beg - yaw_end + math.pi) % (2.0 * math.pi)) - math.pi
    yaw_r = yaw_end + dyaw * w_ret
    return Vector((xr, yr, -1.28)), Quaternion(Vector((0.0, 0.0, 1.0)), yaw_r)


def build_unified_moving_walkway_and_escalator(
    scene: bpy.types.Scene,
    mats: dict,
    GeoCls,
    Gw,
    root: bpy.types.Object,
    z_north_cw: float = 2.58,
    z_south_cw: float = 1.92,
    n_treads: int = 148,
) -> tuple[UnifiedShoreToShoreCurve, list[tuple[bpy.types.Object, int, int]]]:
    """Đúc khung máng đường & đôi gờ đồng chạy liền một sợi xuyên qua Cầu Vòm (`0` vết cắt, `0` miếng trượt vàng lẻ)
    và khởi tạo `148` tấm bậc đồng bộ `CW_belt_tread_0..147` trượt êm liên tục (phẳng kiểu sân bay ở hai bờ, tự lên bậc thang cuốn trên Cầu Vòm!)."""
    curve = UnifiedShoreToShoreCurve(z_south=z_south_cw, z_north=z_north_cw)
    L = curve.total_len

    # 1) Khung máng đường âm sàn + đôi gờ dẫn hướng đồng cổ – đồng vàng chạy liền một sợi từ Bờ Nam xuyên Cầu Vòm tới Bến Đông
    n_rail_seg = 150
    for i in range(n_rail_seg):
        s_a = (i / float(n_rail_seg)) * L
        s_b = ((i + 1) / float(n_rail_seg)) * L
        s_m = 0.5 * (s_a + s_b)
        ax, ay, az, _, _ = curve.sample_s(s_a)
        bx, by, bz, _, _ = curve.sample_s(s_b)
        mx, my, mz, yaw, pitch = curve.sample_s(s_m)
        sl = max(0.20, math.dist((ax, ay, az), (bx, by, bz)))
        q_seg = Quaternion(Vector((0.0, 0.0, 1.0)), yaw) @ Quaternion(Vector((0.0, -1.0, 0.0)), pitch)
        M_seg = Matrix.Translation((mx, my, mz)) @ q_seg.to_matrix().to_4x4()

        # Lòng máng đỡ sẫm bên dưới tấm bậc (`z_local = -0.26 .. -0.02`)
        Gw.box((0.0, 0.0, 0.0), (sl + 0.14, 2.34, 0.24), "armor_slate", M=M_seg @ Matrix.Translation((0.0, 0.0, -0.14)))

        nx_p, ny_p = -math.sin(yaw), math.cos(yaw)
        for sgn_c in (-1.0, 1.0):
            ca = (ax + sgn_c * nx_p * 1.12, ay + sgn_c * ny_p * 1.12, az + 0.075)
            cb = (bx + sgn_c * nx_p * 1.12, by + sgn_c * ny_p * 1.12, bz + 0.075)
            Gw.beam(ca, cb, 0.18, 0.14, "aged_bronze")
            ra = (ax + sgn_c * nx_p * 1.12, ay + sgn_c * ny_p * 1.12, az + 0.155)
            rb = (bx + sgn_c * nx_p * 1.12, by + sgn_c * ny_p * 1.12, bz + 0.155)
            Gw.beam(ra, rb, 0.13, 0.045, "brass_gold")

    # 2) Đúng 2 tấm lược đồng sân bay ở 2 đầu mút toàn tuyến (Bờ Nam `s = 0` & Bến Đông `s = L`)
    for s_term in (0.0, L):
        tx, ty, tz, tyaw, _ = curve.sample_s(s_term)
        Gw.box((tx, ty, tz + 0.036), (0.56, 2.12, 0.064), "brass_gold", rz=tyaw)
        Gw.box((tx, ty, tz + 0.016), (0.72, 2.18, 0.030), "aged_bronze", rz=tyaw)

    # 3) Khởi tạo `148` tấm bậc đồng bộ `CW_belt_tread_0..147` dùng chung 1 mesh
    tread_mesh = _build_airport_escalator_tread_mesh(GeoCls, mats)
    belt_items: list[tuple[bpy.types.Object, int, int]] = []
    for k in range(n_treads):
        ob = bpy.data.objects.new(f"CW_belt_tread_{k}", tread_mesh)
        scene.collection.objects.link(ob)
        ob.parent = root
        ob.rotation_mode = "QUATERNION"
        loc0, q0 = eval_belt_tread_pose(curve, k, n_treads, 0.0)
        ob.location = loc0
        ob.rotation_quaternion = q0
        belt_items.append((ob, k, n_treads))

    return curve, belt_items
