r"""
Akunarch A3 — Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda:
BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ BÁM SÁT 1:1 CONCEPT (Chế độ C — `horological_idle`).

Nguồn đối chiếu 1:1:
  `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a3_behadona_nilanda_clockwork_hero.jpg` (1376 × 768)

Hoàn thiện đồng bộ cả 6 trụ cột tạo hình theo sát từng góc `c1..c4` của ảnh Concept cơ khí gốc:
1. Bảng màu chế tác đồng hồ ấm sáng chuẩn Concept: đồng cổ `aged_bronze`, đồng sâm-panh `brass_gold`, đá–thép xám ấm `pewter_deck`,
   giáp đồng nâu `armor_bronze` xen giáp xám đá `armor_slate` (0% xanh đen nhựa lạnh, 0% vàng chanh chói), ngói lưu ly ngọc bích patin đồng cổ.
2. Vách trụ giáp phẳng vát cạnh tán đinh (`planar_armor_monolith`) khít vai nhau quanh chu vi + quần thể ghềnh đá kim khí đa diện phẳng
   (`faceted_crystal_crag`, `smooth=False`) tại vách núi Tây-Bắc, bờ Bắc cạnh cầu, hố đá đa diện bên phải Bảo Lầu, hai bên Bến Đông và bờ Nam (`0` khối tường hộp xám phẳng!).
3. Hệ cơ khí giữa sông chuẩn `c3`: băng chuyền thanh răng bậc kép liền khối bằng đồng sâm-panh (`88` răng thanh răng mịn mỗi bên + sống xích răng trung tâm
   + bánh đà đồng đồng tâm lặn gọn dưới mũi cắt Đông-Nam), `4` dải sóng nước ngọc lam viền gân đồng uốn lượn chữ S suốt chiều dài sông (`0` tấm ván chữ nhật!),
   vành cuộn đồng `volute scroll` ôm các bánh răng nước ngầm, và Thuyền Đò Gondola đồng tán đinh đặt sát mép Bắc thanh răng với 2 mái chèo gác lên gờ ray.
4. Cầu Vòm Cơ Khí chuẩn `c2`: hai thành lan can đặc uốn cong liền khối + đá khóa vòm hình thang tán đinh đồng + 4 trụ đầu cầu chạm khắc +
   2 hốc tam giác thành cầu (`spandrel pockets`) khảm gọn 10 bánh răng đồng ăn khớp (`0` bánh răng thò lơ lửng xuống lòng vòm!).
5. Thượng tầng Bảo Lầu 3 tầng + Đế Tu-Di 2 cấp nẹp đồng tán đinh + 8 cầu thang má đặc (`solid cheek walls`) + đường đá ghép mạch viền đồng
   + giếng đồng hồ tròn Tây-Bắc có lan can đồng bao quanh + Đình Thủy Tạ nối liền sàn bến Nam trên hệ cột đồng (`0` cột khoan thừa, `0` bánh răng gắn đè lên mái!).
6. Quần thể 22 cổ thụ Rừng Phong Nilanda tán tròn `360°` (`Momiji` 15 tầng xoè ngang tự nhiên) đặt đúng cao độ thềm ghềnh Tây-Bắc, Hậu Sơn, Đông & Nam.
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
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(HERE), str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import gear_kit_blender as gk  # noqa: E402
from gear_math import root_radius  # noqa: E402
import behadona_nilanda_real_layout as lay  # noqa: E402
import _behadona_clockwork_superstructures as cws  # noqa: E402
import _behadona_conveyors as cwc  # noqa: E402

MM = 0.001
REAL_PARTS_DIR = Path(r"E:\Akunarch\projects\behadona-nilanda\parts")

X_MIN_CW, X_MAX_CW = -22.80, +25.20
Y_MIN_CW, Y_MAX_CW = -33.40, +23.80
Z_BOT_CW = -1.95
Z_TROUGH_FLOOR = 0.14
Z_T1_CW = 1.92
Z_T2_CW = 4.38
Z_NORTH_CW = 2.58
Z_SOUTH_CW = 1.92
Y_RACK = -12.40


# ---------------- 0. Bộ Tích Lũy Lưới `2-Manifold` Tuyệt Đối (`open_edges == 0`, `non_manifold_edges == 0`) ----------------

class CWGeo:
    """Bộ dựng lưới đa vật liệu không hàn chồng đỉnh giữa các vỏ độc lập (`weld_dist = 0`), bảo toàn 100% tính 2-manifold."""

    def __init__(self, mats_dict: dict[str, bpy.types.Material]):
        self.bm = bmesh.new()
        self.mats_dict = mats_dict
        self.mat_keys: list[str] = []

    def mi(self, key: str) -> int:
        if key not in self.mat_keys:
            self.mat_keys.append(key)
        return self.mat_keys.index(key)

    def face(self, verts: list, key: str):
        try:
            f = self.bm.faces.new(verts)
            f.material_index = self.mi(key)
            return f
        except ValueError:
            return None

    def box(self, center, size, key: str, rz: float = 0.0, M: Matrix | None = None):
        T = M if M is not None else (Matrix.Translation(Vector(center)) @ Matrix.Rotation(rz, 4, "Z"))
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        vs = [
            self.bm.verts.new(T @ Vector((sx * hx, sy * hy, sz * hz)))
            for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)
        ]
        for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
            self.face([vs[i] for i in q], key)

    def box_minmax(self, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, key: str):
        self.box(((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5), (x1 - x0, y1 - y0, z1 - z0), key)

    def prism(self, poly_ccw: list[tuple[float, float]], z0: float, z1: float, side_key: str, top_key: str | None = None, bot_key: str | None = None):
        tk = top_key or side_key
        bk = bot_key or side_key
        vb = [self.bm.verts.new((x, y, z0)) for x, y in poly_ccw]
        vt = [self.bm.verts.new((x, y, z1)) for x, y in poly_ccw]
        n = len(poly_ccw)
        for i in range(n):
            jn = (i + 1) % n
            self.face([vb[i], vb[jn], vt[jn], vt[i]], side_key)
        self.face(list(reversed(vb)), bk)
        self.face(vt, tk)

    def extruded_wall_quad(self, ax: float, ay: float, bx: float, by: float, thickness: float, z_bot_a: float, z_bot_b: float, z_top_a: float, z_top_b: float, key: str):
        """Đúc má thang nghiêng đặc liền khối `2-manifold` từ `(ax, ay)` tới `(bx, by)`."""
        sl = math.hypot(bx - ax, by - ay)
        if sl < 1e-5:
            return
        nx_w, ny_w = -(by - ay) / sl * (0.5 * thickness), (bx - ax) / sl * (0.5 * thickness)
        aL_b = self.bm.verts.new((ax + nx_w, ay + ny_w, z_bot_a))
        aR_b = self.bm.verts.new((ax - nx_w, ay - ny_w, z_bot_a))
        bL_b = self.bm.verts.new((bx + nx_w, by + ny_w, z_bot_b))
        bR_b = self.bm.verts.new((bx - nx_w, by - ny_w, z_bot_b))
        aL_t = self.bm.verts.new((ax + nx_w, ay + ny_w, z_top_a))
        aR_t = self.bm.verts.new((ax - nx_w, ay - ny_w, z_top_a))
        bL_t = self.bm.verts.new((bx + nx_w, by + ny_w, z_top_b))
        bR_t = self.bm.verts.new((bx - nx_w, by - ny_w, z_top_b))
        self.face([aL_b, bL_b, bL_t, aL_t], key)
        self.face([bR_b, aR_b, aR_t, bR_t], key)
        self.face([aL_t, bL_t, bR_t, aR_t], key)
        self.face([aR_b, bR_b, bL_b, aL_b], key)
        self.face([aR_b, aL_b, aL_t, aR_t], key)
        self.face([bL_b, bR_b, bR_t, bL_t], key)

    def cylinder(self, center_bot, r_bot: float, r_top: float, h: float, segs: int, key: str, cap_ends: bool = True):
        cx, cy, z0 = center_bot
        ring0, ring1 = [], []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ca, sa = math.cos(a), math.sin(a)
            ring0.append(self.bm.verts.new((cx + r_bot * ca, cy + r_bot * sa, z0)))
            ring1.append(self.bm.verts.new((cx + r_top * ca, cy + r_top * sa, z0 + h)))
        for k in range(segs):
            kn = (k + 1) % segs
            self.face([ring0[k], ring0[kn], ring1[kn], ring1[k]], key)
        if cap_ends:
            self.face(list(reversed(ring0)), key)
            self.face(ring1, key)

    def lathe(self, M: Matrix, prof: list[tuple[float, float]], segs: int, key: str, cap: bool = True):
        rings = []
        for r_val, z_val in prof:
            rr = max(0.003, float(r_val))
            rv = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                rv.append(self.bm.verts.new(M @ Vector((rr * math.cos(a), rr * math.sin(a), float(z_val)))))
            rings.append(rv)
        for i in range(len(rings) - 1):
            for k in range(segs):
                kn = (k + 1) % segs
                self.face([rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]], key)
        if cap and rings:
            self.face(list(reversed(rings[0])), key)
            self.face(rings[-1], key)

    def beam(self, a, b, w: float, h: float, key: str):
        a, b = Vector(a), Vector(b)
        d = b - a
        if d.length < 1e-6:
            return
        t = d.normalized()
        up = Vector((0.0, 0.0, 1.0))
        s = t.cross(up)
        if s.length < 1e-5:
            s = t.cross(Vector((1.0, 0.0, 0.0)))
        s.normalize()
        u = s.cross(t).normalized()
        cs = [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
        ra = [self.bm.verts.new(a + s * (cx * w) + u * (cy * h)) for cx, cy in cs]
        rb = [self.bm.verts.new(b + s * (cx * w) + u * (cy * h)) for cx, cy in cs]
        self.face(list(reversed(ra)), key)
        self.face(rb, key)
        for k in range(4):
            kn = (k + 1) % 4
            self.face([ra[k], ra[kn], rb[kn], rb[k]], key)

    def add_rivet_domes(self, points: list[tuple[float, float, float]], r: float = 0.030, key: str = "brass_warm"):
        prof = [(0.004, -r * 0.30), (r, -r * 0.30), (r * 0.86, r * 0.32), (r * 0.42, r * 0.72), (0.004, r * 0.85)]
        for px, py, pz in points:
            self.lathe(Matrix.Translation((px, py, pz)), prof, 7, key, cap=True)

    def planar_armor_monolith(
        self,
        cx: float,
        cy: float,
        w_tang: float,
        d_rad: float,
        z_bot: float,
        z_top: float,
        yaw_out: float,
        tone_idx: int = 0,
        add_rivets: bool = True,
    ):
        """Đúc 1 khối trụ giáp hình thang phẳng vát vai `45°` tán đinh dọc mép (`2-manifold` kín 100%, `0` hình thùng phi tròn!),
        khớp sát 1:1 dãy trụ giáp chu vi trong `c2` góc dưới-trái và `c4` góc dưới-phải!
        `+X` cục bộ hướng ra ngoài sa bàn (`yaw_out`), `±Y` cục bộ chạy dọc theo chu vi."""
        h = max(0.85, z_top - z_bot)
        z_mid = z_bot + h * 0.48
        z_sh = z_top - min(1.05, h * 0.28)
        T = Matrix.Translation(Vector((cx, cy, 0.0))) @ Matrix.Rotation(yaw_out, 4, "Z")

        body_mat = "armor_slate" if (tone_idx % 2 == 0) else "armor_bronze"
        bevel_mat = "armor_bronze" if (tone_idx % 2 == 0) else "pewter_deck"
        top_mat = "pewter_deck" if (tone_idx % 2 == 0) else "armor_bronze"

        hw = 0.5 * w_tang
        hd = 0.5 * d_rad

        def _ring_quad(x_in: float, x_out: float, y_in_hw: float, y_out_hw: float, zz: float):
            # 6 đỉnh phẳng sắc cạnh (mặt lưng trong + 2 hông vát nhẹ + 2 má vát góc trước + mặt phẳng chính diện ngoài!)
            pts_loc = [
                (x_in,  -y_in_hw,          zz),
                (x_out * 0.55, -y_out_hw,  zz),
                (x_out, -y_out_hw * 0.72,  zz),
                (x_out, +y_out_hw * 0.72,  zz),
                (x_out * 0.55, +y_out_hw,  zz),
                (x_in,  +y_in_hw,          zz),
            ]
            return [self.bm.verts.new(T @ Vector(p)) for p in pts_loc], pts_loc

        r0, _ = _ring_quad(-hd * 1.02, +hd * 1.04, hw * 1.02, hw * 1.01, z_bot)
        r1, p1 = _ring_quad(-hd * 1.00, +hd * 1.01, hw * 1.00, hw * 0.99, z_mid - 0.03)
        r2, _ = _ring_quad(-hd * 0.98, +hd * 0.97, hw * 0.98, hw * 0.97, z_mid + 0.03)
        r3, p3 = _ring_quad(-hd * 0.96, +hd * 0.95, hw * 0.96, hw * 0.95, z_sh)
        # Vai vát phẳng mạnh 45° từ ngoài vào trong như tấm giáp pháo đài `c2` & `c4`!
        r4, p4 = _ring_quad(-hd * 0.88, +hd * 0.42, hw * 0.84, hw * 0.70, z_top)

        rings = [r0, r1, r2, r3, r4]
        tier_mats = [body_mat, "aged_bronze", body_mat, bevel_mat]
        self.face(list(reversed(r0)), "armor_slate")
        for ti in range(len(rings) - 1):
            mk = tier_mats[ti]
            for k in range(6):
                kn = (k + 1) % 6
                # Mặt chính diện ngoài (`k == 2`) và 2 má vát (`k == 1, 3`) phân sắc độ tinh tế
                fk = mk if k in (2, 0, 5) else (bevel_mat if ti == 3 else body_mat)
                self.face([rings[ti][k], rings[ti][kn], rings[ti + 1][kn], rings[ti + 1][k]], fk)
        self.face(r4, top_mat)

        if add_rivets:
            rivs = []
            # Hàng đinh tán đồng nhỏ chạy dọc gờ vai vát & mép đứng mặt ngoài như `c4` `[1060..1320, 460..660]`
            for k_idx in (1, 2, 3, 4):
                a_sh = T @ Vector(p3[k_idx])
                a_tp = T @ Vector(p4[k_idx])
                a_md = T @ Vector(p1[k_idx])
                for frac in (0.18, 0.50, 0.82):
                    pt_bev = a_sh.lerp(a_tp, frac)
                    rivs.append((pt_bev.x, pt_bev.y, pt_bev.z + 0.008))
                for frac_v in (0.25, 0.55, 0.85):
                    pt_v = a_md.lerp(a_sh, frac_v)
                    rivs.append((pt_v.x, pt_v.y, pt_v.z))
            self.add_rivet_domes(rivs, r=0.026, key="brass_warm")

    def faceted_crystal_crag(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        z_bot: float,
        z_top: float,
        rz: float,
        seed: float,
        peak_shift: tuple[float, float] = (0.0, 0.0),
    ):
        """Đúc khối ghềnh đá kim khí đa diện phẳng `Low-Poly Faceted Metallic Boulder` (`2-manifold` kín 100%, `0` mặt cong thùng phi!),
        tái hiện chuẩn xác các mỏm vách đá đa diện sắc cạnh ở Đồi Tây-Bắc (`c2`), Hố đá phải Bảo Lầu (`c1`), Bến Đông (`c4`) & Bờ Nam (`c3`)!"""
        h = max(0.55, z_top - z_bot)
        n_sides = 6 if (int(abs(seed * 10)) % 2 == 0) else 5
        T = Matrix.Translation(Vector((cx, cy, 0.0))) @ Matrix.Rotation(rz, 4, "Z")

        # 3 tầng mặt cắt bất đối xứng + 1 sống đỉnh vát chéo sắc cạnh (ridge / bevel crest)
        angs = []
        for k in range(n_sides):
            base_a = 2.0 * math.pi * k / n_sides
            jit_a = 0.18 * math.sin(k * 2.7 + seed * 3.1)
            angs.append(base_a + jit_a)

        def _make_ring(z_val: float, sc: float, sh_x: float, sh_y: float, rad_seed: float):
            rv = []
            for k, a in enumerate(angs):
                jr = 1.0 + 0.24 * math.sin(k * 1.9 + rad_seed) + 0.14 * math.cos(k * 3.3 - seed)
                px = sh_x + rx * sc * jr * math.cos(a)
                py = sh_y + ry * sc * jr * math.sin(a)
                rv.append(self.bm.verts.new(T @ Vector((px, py, z_val))))
            return rv

        px_s, py_s = peak_shift
        r_bot = _make_ring(z_bot, 1.05, 0.0, 0.0, seed)
        r_mid = _make_ring(z_bot + h * 0.48, 0.94, px_s * 0.35, py_s * 0.35, seed + 1.4)
        # Tầng chóp thu nhỏ thành mặt đa giác nghiêng lệch tâm tạo các tam giác/tứ giác phẳng sắc lẹm!
        r_top = []
        for k, a in enumerate(angs):
            dz_tilt = h * (0.12 * math.sin(a + seed * 2.1) - 0.06 * math.cos(2.0 * a - seed))
            px = px_s + rx * 0.32 * (1.0 + 0.25 * math.cos(k * 2.1 + seed)) * math.cos(a)
            py = py_s + ry * 0.26 * (1.0 + 0.25 * math.sin(k * 2.5 - seed)) * math.sin(a)
            r_top.append(self.bm.verts.new(T @ Vector((px, py, z_top + dz_tilt))))

        palette = ("armor_slate", "armor_bronze", "crag_pewter")
        self.face(list(reversed(r_bot)), "armor_slate")
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            m_low = palette[(k + int(abs(seed * 7))) % 3]
            m_hi = palette[(k + 1 + int(abs(seed * 5))) % 3]
            self.face([r_bot[k], r_bot[kn], r_mid[kn]], m_low)
            self.face([r_bot[k], r_mid[kn], r_mid[k]], palette[(k + 2) % 3])
            self.face([r_mid[k], r_mid[kn], r_top[kn]], m_hi)
            self.face([r_mid[k], r_top[kn], r_top[k]], m_low)
        self.face(r_top, "crag_pewter" if (int(abs(seed * 3)) % 2 == 0) else "armor_bronze")

    def to_object(
        self,
        name: str,
        scene: bpy.types.Scene,
        parent: bpy.types.Object | None = None,
        uv_scale: float = 0.36,
        smooth: bool = False,
    ) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        uv_lay = self.bm.loops.layers.uv.verify()
        for f in self.bm.faces:
            n = f.normal
            anx, any_, anz = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if anz >= anx and anz >= any_:
                    lp[uv_lay].uv = (co.x * uv_scale, co.y * uv_scale)
                elif anx >= any_:
                    lp[uv_lay].uv = (co.y * uv_scale, co.z * uv_scale)
                else:
                    lp[uv_lay].uv = (co.x * uv_scale, co.z * uv_scale)

        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for p in me.polygons:
            p.use_smooth = bool(smooth)
        for k in self.mat_keys:
            me.materials.append(self.mats_dict[k])
        if not me.materials:
            me.materials.append(self.mats_dict["armor_slate"])
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        ob.rotation_mode = "XYZ"
        if parent is not None:
            ob.parent = parent
        return ob


def build_grid_solid_cw(
    name: str,
    xs: np.ndarray,
    ys: np.ndarray,
    active: np.ndarray,
    z_top_fn,
    z_bot: float,
    top_mat_fn,
    side_key: str,
    bot_key: str,
    mats: dict,
    scene: bpy.types.Scene,
    parent: bpy.types.Object,
    xy_warp_fn=None,
    smooth: bool = False,
) -> bpy.types.Object:
    """Đùn lưới ô hoạt động `active[ix, iy]` thành khối đặc `2-manifold` kín 100% (`open_edges == 0`, `non_manifold_edges == 0`)."""
    G = CWGeo(mats)
    nx = len(xs) - 1
    ny = len(ys) - 1
    used = np.zeros((nx + 1, ny + 1), dtype=bool)
    for ix in range(nx):
        for iy in range(ny):
            if active[ix, iy]:
                used[ix:ix + 2, iy:iy + 2] = True

    v_top = {}
    v_bot = {}
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            if not used[ix, iy]:
                continue
            x, y = float(xs[ix]), float(ys[iy])
            if xy_warp_fn is not None:
                x, y = xy_warp_fn(ix, iy, x, y)
            v_top[(ix, iy)] = G.bm.verts.new((x, y, float(z_top_fn(x, y))))
            v_bot[(ix, iy)] = G.bm.verts.new((x, y, z_bot))

    for ix in range(nx):
        for iy in range(ny):
            if not active[ix, iy]:
                continue
            xc = 0.25 * sum(v_top[(ix + dx, iy + dy)].co.x for dx in (0, 1) for dy in (0, 1))
            yc = 0.25 * sum(v_top[(ix + dx, iy + dy)].co.y for dx in (0, 1) for dy in (0, 1))
            zc = 0.25 * sum(v_top[(ix + dx, iy + dy)].co.z for dx in (0, 1) for dy in (0, 1))
            G.face([v_top[(ix, iy)], v_top[(ix + 1, iy)], v_top[(ix + 1, iy + 1)], v_top[(ix, iy + 1)]], top_mat_fn(xc, yc, zc))
            G.face([v_bot[(ix, iy)], v_bot[(ix, iy + 1)], v_bot[(ix + 1, iy + 1)], v_bot[(ix + 1, iy)]], bot_key)
            if iy == 0 or not active[ix, iy - 1]:
                G.face([v_bot[(ix, iy)], v_bot[(ix + 1, iy)], v_top[(ix + 1, iy)], v_top[(ix, iy)]], side_key)
            if iy == ny - 1 or not active[ix, iy + 1]:
                G.face([v_bot[(ix + 1, iy + 1)], v_bot[(ix, iy + 1)], v_top[(ix, iy + 1)], v_top[(ix + 1, iy + 1)]], side_key)
            if ix == 0 or not active[ix - 1, iy]:
                G.face([v_bot[(ix, iy + 1)], v_bot[(ix, iy)], v_top[(ix, iy)], v_top[(ix, iy + 1)]], side_key)
            if ix == nx - 1 or not active[ix + 1, iy]:
                G.face([v_bot[(ix + 1, iy)], v_bot[(ix + 1, iy + 1)], v_top[(ix + 1, iy + 1)], v_top[(ix + 1, iy)]], side_key)

    return G.to_object(name, scene, parent=parent, uv_scale=0.30, smooth=smooth)


# ---------------- 1. Bảng Vật Liệu PBR Chế Tác Đồng Hồ Ấm Sáng Chuẩn Concept (`metallic = 0.36..0.80 <= 0.90`) ----------------

def _make_textured_emissive(
    name: str,
    tex_slug: str,
    base_rgb: tuple[float, float, float],
    emit_rgb: tuple[float, float, float],
    emit_strength: float,
    metallic: float = 0.15,
    rough: float = 0.30,
) -> bpy.types.Material:
    ph = kit.build_polyhaven_gltf_material
    m = ph(name, tex_slug, base_override_linear=base_rgb, metallic=metallic, rough_scale=rough, contrast=1.14, res=512)
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    return m


def build_horological_materials() -> dict[str, bpy.types.Material]:
    ph = kit.build_polyhaven_gltf_material
    # Dùng `metal_plate_02` phay xước mịn (bỏ `rusty_metal_04` loang gỉ!) để các khối trụ giáp phẳng & ghềnh đá đa diện lên chất thép–đồng satin sắc cạnh 1:1 ảnh Concept!
    armor_slate = ph(
        "CW_armor_slate", "metal_plate_02",
        base_override_linear=(0.20, 0.22, 0.25), metallic=0.72,
        rough_scale=0.37, rough_bias=0.04, contrast=1.08, ao_strength=0.45, res=1024,
    )
    bridge_slate = ph(
        "CW_bridge_slate", "metal_plate_02",
        base_override_linear=(0.26, 0.30, 0.35), metallic=0.68,
        rough_scale=0.38, rough_bias=0.04, contrast=1.10, ao_strength=0.45, res=1024,
    )
    armor_bronze = ph(
        "CW_armor_bronze", "metal_plate_02",
        base_override_linear=(0.40, 0.34, 0.25), metallic=0.72,
        rough_scale=0.36, rough_bias=0.04, contrast=1.08, ao_strength=0.45, res=1024,
    )
    pewter_deck = ph(
        "CW_pewter_deck", "metal_plate_02",
        base_override_linear=(0.56, 0.53, 0.47), metallic=0.46,
        rough_scale=0.42, rough_bias=0.05, contrast=1.10, ao_strength=0.45, res=1024,
    )
    crag_pewter = ph(
        "CW_crag_pewter", "metal_plate_02",
        base_override_linear=(0.34, 0.33, 0.31), metallic=0.70,
        rough_scale=0.37, rough_bias=0.04, contrast=1.08, ao_strength=0.45, res=1024,
    )
    terrace_ground = ph(
        "CW_terrace_ground", "metal_plate_02",
        base_override_linear=(0.31, 0.29, 0.26), metallic=0.62,
        rough_scale=0.42, rough_bias=0.04, contrast=1.12, ao_strength=0.48, res=1024,
    )
    brass_gear_lit = _make_textured_emissive(
        "CW_brass_gear_lit", "metal_plate_02",
        base_rgb=(0.88, 0.68, 0.34), emit_rgb=(0.85, 0.60, 0.22), emit_strength=0.14,
        metallic=0.76, rough=0.26,
    )
    return {
        "armor_slate": armor_slate,
        "bridge_slate": bridge_slate,
        "armor_bronze": armor_bronze,
        "pewter_deck": pewter_deck,
        "crag_pewter": crag_pewter,
        "terrace_ground": terrace_ground,
        "brass_gear_lit": brass_gear_lit,
        "gunmetal": armor_slate,
        "blued_steel": bridge_slate,
        "steel_deck": pewter_deck,
        "steel_bright": ph(
            "CW_steel_bright", "metal_plate_02",
            base_override_linear=(0.66, 0.64, 0.59), metallic=0.74,
            rough_scale=0.28, rough_bias=0.03, contrast=1.08, res=512,
        ),
        "brass_gold": ph(
            "CW_champagne_brass", "metal_plate_02",
            base_override_linear=(0.86, 0.67, 0.34), metallic=0.78,
            rough_scale=0.27, rough_bias=0.03, contrast=1.10, ao_strength=0.42, res=1024,
        ),
        "brass_warm": ph(
            "CW_brass_warm", "metal_plate_02",
            base_override_linear=(0.68, 0.51, 0.25), metallic=0.75,
            rough_scale=0.33, rough_bias=0.04, contrast=1.10, ao_strength=0.45, res=512,
        ),
        "aged_bronze": ph(
            "CW_aged_bronze", "metal_plate_02",
            base_override_linear=(0.48, 0.37, 0.23), metallic=0.72,
            rough_scale=0.38, rough_bias=0.04, contrast=1.10, ao_strength=0.48, res=1024,
        ),
        "copper_pipe": ph(
            "CW_copper_pipe", "metal_plate_02",
            base_override_linear=(0.74, 0.44, 0.24), metallic=0.76,
            rough_scale=0.32, rough_bias=0.03, contrast=1.10, res=512,
        ),
        "verdigris_armor": ph(
            "CW_verdigris_roof_armor", "grey_roof_tiles_02",
            base_override_linear=(0.31, 0.49, 0.48), metallic=0.36,
            rough_scale=0.42, rough_bias=0.04, contrast=1.38, normal_strength=1.45, res=1024,
        ),
        "wave_turquoise": _make_textured_emissive(
            "CW_wave_turquoise_patina", "metal_plate_02",
            base_rgb=(0.14, 0.72, 0.71), emit_rgb=(0.08, 0.56, 0.58), emit_strength=0.18,
            metallic=0.38, rough=0.16,
        ),
        "wave_deep_teal": _make_textured_emissive(
            "CW_wave_deep_teal", "metal_plate_02",
            base_rgb=(0.05, 0.48, 0.53), emit_rgb=(0.03, 0.34, 0.40), emit_strength=0.12,
            metallic=0.42, rough=0.19,
        ),
        "flagstone_metal": ph(
            "CW_flagstone_metal", "japanese_stone_wall",
            base_override_linear=(0.57, 0.51, 0.41), metallic=0.34,
            rough_scale=0.50, contrast=1.42, normal_strength=1.40, res=1024,
        ),
        "ruby": ph(
            "CW_ruby_jewel", "metal_plate_02",
            base_override_linear=(0.52, 0.14, 0.12), metallic=0.42,
            rough_scale=0.26, contrast=1.10, res=512,
        ),
        "warm_hall_glow": _make_textured_emissive(
            "CW_warm_hall_glow", "painted_plaster_wall",
            base_rgb=(0.66, 0.35, 0.10), emit_rgb=(0.95, 0.46, 0.08), emit_strength=0.65,
            metallic=0.08, rough=0.55,
        ),
        "amber_lantern": _make_textured_emissive(
            "CW_amber_lantern", "painted_plaster_wall",
            base_rgb=(0.92, 0.48, 0.12), emit_rgb=(1.00, 0.48, 0.08), emit_strength=1.25,
            metallic=0.06, rough=0.44,
        ),
        "cyan_crystal_glow": _make_textured_emissive(
            "CW_cyan_crystal_glow", "metal_plate_02",
            base_rgb=(0.10, 0.88, 0.88), emit_rgb=(0.08, 0.96, 0.92), emit_strength=1.85,
            metallic=0.14, rough=0.16,
        ),
        "bronze_bark": ph(
            "CW_bronze_bark", "fine_grained_wood",
            base_override_linear=(0.15, 0.095, 0.058), metallic=0.36,
            rough_scale=0.58, contrast=1.25, res=512,
        ),
    }


# ---------------- 2. Động Cơ Đúc Bánh Răng Chế Tác Đồng Hồ `2-manifold` (`open_edges == 0`) ----------------

def build_horological_gear(scene: bpy.types.Scene, mats: dict, spec: dict, parent: bpy.types.Object) -> bpy.types.Object:
    gid = spec["id"]
    m = float(spec["module"])
    z = int(spec["teeth"])
    t = float(spec.get("thickness_mm", 180.0)) * MM
    style = spec.get("style", "spoked_6")

    outline = gk.gear_outline(m, z, samples=6)
    rf_m = root_radius(m, z) * MM
    rim_in_m = max(rf_m - 2.35 * m * MM, rf_m * 0.72)
    hub_r_m = max(rim_in_m * 0.25, 1.5 * m * MM)

    G = CWGeo(mats)
    n = len(outline)
    a0 = math.atan2(outline[0][1], outline[0][0])

    of = [G.bm.verts.new((x * MM, y * MM, t * 0.50)) for x, y in outline]
    ob = [G.bm.verts.new((x * MM, y * MM, -t * 0.50)) for x, y in outline]
    inf = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), t * 0.50)) for k in range(n)]
    inb = [G.bm.verts.new((rim_in_m * math.cos(2 * math.pi * k / n + a0), rim_in_m * math.sin(2 * math.pi * k / n + a0), -t * 0.50)) for k in range(n)]
    rim_mat = "brass_gear_lit" if spec.get("zone") in ("pagoda_galleries", "arch_bridge") else "brass_gold"
    for k in range(n):
        j = (k + 1) % n
        G.face([of[k], of[j], inf[j], inf[k]], rim_mat)
        G.face([ob[j], ob[k], inb[k], inb[j]], rim_mat)
        G.face([of[j], of[k], ob[k], ob[j]], rim_mat)
        G.face([inf[k], inf[j], inb[j], inb[k]], "aged_bronze")

    if style == "disc_recessed":
        dish_r = rim_in_m * 0.92
        rib_out = (hub_r_m + dish_r) * 0.56
        rib_in = (hub_r_m + dish_r) * 0.44
        prof_disc = [
            (0.02 * hub_r_m, -t * 0.60),
            (hub_r_m, -t * 0.60),
            (hub_r_m, -t * 0.16),
            (rib_in, -t * 0.16),
            (rib_out, -t * 0.36),
            (dish_r, -t * 0.16),
            (rim_in_m * 0.99, -t * 0.25),
            (rim_in_m * 0.99, t * 0.25),
            (dish_r, t * 0.16),
            (rib_out, t * 0.36),
            (rib_in, t * 0.16),
            (hub_r_m, t * 0.16),
            (hub_r_m, t * 0.60),
            (0.02 * hub_r_m, t * 0.60),
        ]
        G.lathe(Matrix(), prof_disc, 40, "brass_warm", cap=True)
    elif style == "sprocket_drum":
        # Bánh đà đĩa đặc nhiều vành đồng tâm tán đinh (`media_1796650485812_a97cd2e0.jpg` 1:1 — `0` nan hoa xe đạp rỗng!)
        r_mid1 = hub_r_m + (rim_in_m - hub_r_m) * 0.34
        r_mid2 = hub_r_m + (rim_in_m - hub_r_m) * 0.68
        prof_drum = [
            (0.02 * hub_r_m, -t * 0.62),
            (hub_r_m * 1.12, -t * 0.62),
            (hub_r_m * 1.18, -t * 0.36),
            (r_mid1, -t * 0.36),
            (r_mid1 * 1.04, -t * 0.46),
            (r_mid2 * 0.96, -t * 0.46),
            (r_mid2, -t * 0.34),
            (rim_in_m * 0.94, -t * 0.34),
            (rim_in_m * 1.005, -t * 0.46),
            (rim_in_m * 1.005, +t * 0.46),
            (rim_in_m * 0.94, +t * 0.34),
            (r_mid2, +t * 0.34),
            (r_mid2 * 0.96, +t * 0.46),
            (r_mid1 * 1.04, +t * 0.46),
            (r_mid1, +t * 0.36),
            (hub_r_m * 1.18, +t * 0.36),
            (hub_r_m * 1.12, +t * 0.62),
            (0.02 * hub_r_m, +t * 0.62),
        ]
        G.lathe(Matrix(), prof_drum, 40, "aged_bronze", cap=True)
        # Vành nổi đồng sâm-panh + 12 đinh tán đồng hai mặt má bánh đà
        for sgn_f in (-1.0, 1.0):
            M_f = Matrix.Translation((0.0, 0.0, sgn_f * t * 0.46))
            for k_rv in range(12):
                a_rv = 2.0 * math.pi * k_rv / 12.0
                r_rv = 0.5 * (r_mid1 + r_mid2)
                G.lathe(
                    M_f @ Matrix.Translation((r_rv * math.cos(a_rv), r_rv * math.sin(a_rv), 0.0)),
                    [(0.003, -0.012), (0.022, -0.012), (0.016, 0.018), (0.003, 0.024)],
                    7, "brass_gold", cap=True,
                )
    else:
        G.lathe(
            Matrix(),
            [(0.02 * hub_r_m, -t * 0.62), (hub_r_m * 1.06, -t * 0.62), (hub_r_m * 1.18, -t * 0.38),
             (hub_r_m * 1.18, t * 0.38), (hub_r_m * 1.06, t * 0.62), (0.02 * hub_r_m, t * 0.62)],
            28, "brass_warm", cap=True,
        )
        if style == "floral_6":
            mid_r = hub_r_m + (rim_in_m - hub_r_m) * 0.48
            ring_w = max(0.042, (rim_in_m - hub_r_m) * 0.085)
            seg_r = 36
            r_in_r, r_out_r = mid_r - ring_w * 0.5, mid_r + ring_w * 0.5
            hz_r = t * 0.34
            rfi = [G.bm.verts.new((r_in_r * math.cos(2 * math.pi * k / seg_r), r_in_r * math.sin(2 * math.pi * k / seg_r), hz_r)) for k in range(seg_r)]
            rbi = [G.bm.verts.new((r_in_r * math.cos(2 * math.pi * k / seg_r), r_in_r * math.sin(2 * math.pi * k / seg_r), -hz_r)) for k in range(seg_r)]
            rfo = [G.bm.verts.new((r_out_r * math.cos(2 * math.pi * k / seg_r), r_out_r * math.sin(2 * math.pi * k / seg_r), hz_r)) for k in range(seg_r)]
            rbo = [G.bm.verts.new((r_out_r * math.cos(2 * math.pi * k / seg_r), r_out_r * math.sin(2 * math.pi * k / seg_r), -hz_r)) for k in range(seg_r)]
            for k in range(seg_r):
                j = (k + 1) % seg_r
                G.face([rfi[k], rfo[k], rfo[j], rfi[j]], "brass_warm")
                G.face([rbo[k], rbi[k], rbi[j], rbo[j]], "brass_warm")
                G.face([rfo[k], rbo[k], rbo[j], rfo[j]], "brass_warm")
                G.face([rbi[k], rfi[k], rfi[j], rbi[j]], "aged_bronze")
            spoke_w = max(0.042, (rim_in_m - hub_r_m) * 0.075)
            for s in range(6):
                ang_b = 2.0 * math.pi * s / 6.0
                G.beam((hub_r_m * 0.90 * math.cos(ang_b), hub_r_m * 0.90 * math.sin(ang_b), 0.0),
                       (mid_r * math.cos(ang_b), mid_r * math.sin(ang_b), 0.0), spoke_w * 1.35, t * 0.56, "brass_warm")
                for sgn in (-1.0, 1.0):
                    a_out = ang_b + sgn * 0.42
                    G.beam((mid_r * math.cos(ang_b), mid_r * math.sin(ang_b), 0.0),
                           (rim_in_m * 1.02 * math.cos(a_out), rim_in_m * 1.02 * math.sin(a_out), 0.0),
                           spoke_w, t * 0.52, "brass_warm")
        else:
            n_sp = 8 if style == "spoked_8" else 6
            sp_w = max(0.048, rim_in_m * 0.080)
            for s in range(n_sp):
                ang = 2.0 * math.pi * s / n_sp
                L_sp = rim_in_m * 1.02 - hub_r_m * 0.92
                rc = hub_r_m * 0.92 + L_sp * 0.5
                G.box((rc * math.cos(ang), rc * math.sin(ang), 0.0), (L_sp, sp_w, t * 0.58), "brass_warm", rz=ang)

    arbor_r = max(0.042, hub_r_m * 0.40)
    G.lathe(Matrix(), [(0.008, -t * 0.76), (arbor_r, -t * 0.76), (arbor_r, t * 0.76), (0.008, t * 0.76)], 18, "steel_bright", cap=True)
    jewel_r = arbor_r * 0.62
    for sgn in (-1.0, 1.0):
        G.lathe(
            Matrix.Translation((0.0, 0.0, sgn * t * 0.78)),
            [(0.005, -0.02 * t), (jewel_r, -0.015 * t), (jewel_r, 0.015 * t), (0.005, 0.028 * t)],
            14, "aged_bronze", cap=True,
        )

    obj = G.to_object(f"CW_{gid}", scene, parent=parent, uv_scale=1.0, smooth=False)
    obj.rotation_mode = "QUATERNION"
    return obj


def place_gear_at_angle(obj: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> Quaternion:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    q = rot.to_quaternion()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = q
    obj.location = Vector(center_m)
    return q


def build_pendulum(scene: bpy.types.Scene, mats: dict, parent: bpy.types.Object, pivot_m: tuple[float, float, float]) -> bpy.types.Object:
    G = CWGeo(mats)
    G.lathe(Matrix.Rotation(math.pi * 0.5, 4, "X"), [(0.01, -0.07), (0.16, -0.07), (0.16, 0.07), (0.01, 0.07)], 16, "brass_warm", cap=True)
    G.beam((0.0, 0.0, -0.05), (0.0, 0.0, -1.05), 0.06, 0.045, "steel_bright")
    G.lathe(
        Matrix.Translation((0.0, 0.0, -1.14)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        [(0.01, -0.08), (0.36, -0.05), (0.40, 0.0), (0.36, 0.05), (0.01, 0.08)],
        24, "brass_gold", cap=True,
    )
    ob = G.to_object("CW_pendulum", scene, parent=parent, uv_scale=1.0)
    ob.location = Vector(pivot_m)
    ob.rotation_mode = "QUATERNION"
    return ob


# ---------------- 3. Mặt Bằng Bát Giác, Trụ Giáp Hình Thang Phẳng, Ghềnh Đá Đa Diện Kim Khí & Đế Tu-Di 2 Cấp ----------------

def cw_chassis_inside(x: float, y: float, margin: float = 0.0) -> bool:
    if not (X_MIN_CW + margin <= x <= X_MAX_CW - margin and Y_MIN_CW + margin <= y <= Y_MAX_CW - margin):
        return False
    if (-x) + (-y) > 46.20 - margin * 1.414:
        return False
    if (+x) + (-y) > 48.20 - margin * 1.414:
        return False
    if (+x) + (+y) > 41.60 - margin * 1.414:
        return False
    if (-x) + (+y) > 39.20 - margin * 1.414:
        return False
    return True


def cw_river_banks(x: float) -> tuple[float, float]:
    """Biên lòng sông Đại Giang mở rộng `14,20 m` cân xứng chính tâm quanh `Y_RACK = -12.40 m` (`(-19.50 + -5.30) / 2 = -12.40 m`),
    đủ không gian cho Bến Đậu Thuyền Bờ Nam `CW_south_dock` nhô thẳng `+Y` ra giữa sông ngay trước Đình Thủy Tạ như Bản thật!"""
    ks = [
        (-23.5, -19.50),
        (-9.5,  -19.55),
        (-3.0,  -19.55),
        ( 9.8,  -19.65),
        (11.15, -19.75),
        (11.55, -22.85),
        (14.85, -22.85),
        (15.65, -19.60),
        (25.6,  -19.50),
    ]
    kn = [
        (-23.5, -5.30),
        (-17.4, -4.85),
        (-12.2, -4.85),
        (-9.0,  -5.30),
        (-3.4,  -5.30),
        (-2.2,  -4.20),
        ( 5.0,  -4.20),
        ( 5.3,  +3.10),
        ( 9.8,  +3.10),
        (11.2,  +0.35),
        (11.6,  -1.80),
        (17.1,  -1.80),
        (18.8,  -5.30),
        (25.6,  -5.30),
    ]
    return float(np.interp(x, [p[0] for p in ks], [p[1] for p in ks])), float(np.interp(x, [p[0] for p in kn], [p[1] for p in kn]))


CW_T2_POLY = lay.cruciform_poly(
    2.25, 6.45,
    core_hx=4.35, core_hy=4.35,
    arm_w_half=2.50,
    ext_neg_y=2.85,
    ext_pos_y=1.15,
    ext_neg_x=2.05,
    ext_pos_x=2.05,
)

CW_T1_POLY = [
    (-1.45, -4.45),
    ( 5.25, -4.45),
    ( 5.25,  0.45),   # Hốc bánh thoát mặt tiền `g_bastion_front_esc` + `CW_pendulum` tại (6.15, -0.32)
    ( 7.20,  0.45),
    ( 7.20,  3.35),
    ( 9.25,  3.35),
    ( 9.25,  9.55),
    ( 7.20,  9.55),
    ( 7.20, 11.45),
    ( 5.35, 11.45),
    ( 5.35, 12.55),
    (-0.85, 12.55),
    (-0.85, 11.45),
    (-2.70, 11.45),
    (-2.70,  9.55),
    (-4.75,  9.55),
    (-4.75,  3.35),
    (-2.70,  3.35),
    (-2.70,  0.45),
    (-1.45,  0.45),
]


def _south_deck_z(x: float, y: float) -> float:
    ys, _ = cw_river_banks(x)
    d_in = max(0.0, (ys - 4.8) - y)
    return Z_SOUTH_CW + min(1.30, 0.20 * d_in)


def _north_deck_z(x: float, y: float) -> float:
    if math.hypot(x - (-4.85), y - 1.55) < 1.68 or math.hypot(x - 9.85, y - 11.45) < 1.68:
        return 2.38
    if 9.05 <= x <= 12.25 and -0.85 <= y <= 3.85:
        return 1.18
    if -4.25 <= x <= -1.35 and y < 0.40:
        u_sl = min(1.0, max(0.0, (y - (-5.20)) / 5.60))
        return 0.48 + (Z_NORTH_CW - 0.48) * u_sl
    if (-11.6 <= x <= 17.6) and (-3.8 <= y <= 19.0):
        return Z_NORTH_CW
    d_nw = max(0.0, (-11.6 - x) * 0.34 + max(0.0, y + 3.0) * 0.08)
    d_re = max(0.0, (y - 19.0) * 0.36, (x - 17.6) * 0.28)
    return Z_NORTH_CW + min(2.15, max(d_nw, d_re))


def build_horological_chassis_and_bastions(
    scene: bpy.types.Scene,
    mats: dict,
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> list:
    """Dựng Hộp Bệ Cắt Mặt `CW_chassis_body` (`2-manifold`), Vành Trụ Giáp Phẳng Vát Cạnh + Quần Thể Ghềnh Đá Đa Diện Kim Khí
    + Mặt Đập Đồng Tán Đinh Ôm Vòng Bán Nguyệt Bánh Đà Cửa Sông `CW_faceted_buttresses` (`2-manifold`),
    Đế Tu-Di 2 Cấp `CW_bastion_t1` & `CW_bastion_t2`, 8 Cầu Thang Má Đặc & 2 Tuyến Băng Chuyền Đi Bộ Phẳng Sân Bay (`Travelators`)."""
    # 1) Khối Hộp Bệ Chính `CW_chassis_body`
    xs = np.linspace(X_MIN_CW, X_MAX_CW, 102)
    ys = np.linspace(Y_MIN_CW, Y_MAX_CW, 114)
    nx, ny = len(xs) - 1, len(ys) - 1
    active = np.zeros((nx, ny), dtype=bool)
    for ix in range(nx):
        xc = 0.5 * (xs[ix] + xs[ix + 1])
        for iy in range(ny):
            yc = 0.5 * (ys[iy] + ys[iy + 1])
            ys_c, yn_c = cw_river_banks(xc)
            in_river = (ys_c + 0.25 <= yc <= yn_c - 0.25) and (-21.80 <= xc <= 21.15)
            if not (in_river or cw_chassis_inside(xc, yc, margin=2.15)):
                continue
            if lay.point_in_poly(xc, yc, CW_T1_POLY):
                continue
            active[ix, iy] = True

    def _chassis_z(x: float, y: float) -> float:
        ys_r, yn_r = cw_river_banks(x)
        if (ys_r <= y <= yn_r) or ((x < -20.80 or x > 20.30) and (ys_r - 0.35 <= y <= yn_r + 0.35)):
            if abs(y - Y_RACK) < 0.62 and (x > 20.10 or x < -20.65):
                return -0.56
            return Z_TROUGH_FLOOR
        if y < ys_r:
            return _south_deck_z(x, y)
        return _north_deck_z(x, y)

    def _chassis_top_mat(x: float, y: float, z: float) -> str:
        if z < -0.10:
            return "aged_bronze"
        if z < 0.28:
            return "wave_deep_teal"
        if math.hypot(x - (-4.85), y - 1.55) < 1.78 or math.hypot(x - 9.85, y - 11.45) < 1.78:
            return "aged_bronze"
        if 8.95 <= x <= 12.35 and -0.95 <= y <= 3.95:
            return "armor_slate"
        return "terrace_ground"

    build_grid_solid_cw(
        "CW_chassis_body",
        xs, ys, active,
        z_top_fn=_chassis_z,
        z_bot=Z_BOT_CW,
        top_mat_fn=_chassis_top_mat,
        side_key="armor_slate",
        bot_key="armor_slate",
        mats=mats,
        scene=scene,
        parent=mon,
    )

    # 2) Vành Trụ Giáp Hình Thang Phẳng Tán Đinh Chu Vi Mở Rộng (`planar_armor_monolith`) + Quần Thể Ghềnh Đá Đa Diện Kim Khí (`faceted_crystal_crag`)
    Gb = CWGeo(mats)
    base_oct = [
        (-22.85, -23.40),
        (-12.80, -33.45),
        (+15.00, -33.45),
        (+25.25, -23.20),
        (+25.25, +16.35),
        (+17.80, +23.85),
        (-15.40, +23.85),
        (-22.85, +16.40),
    ]
    Gb.prism(base_oct, Z_BOT_CW - 0.08, -1.42, "aged_bronze", top_key="armor_slate", bot_key="armor_slate")

    perimeter_monoliths = [
        (-21.6, -21.8, 3.85, 3.15, 3.45, math.radians(-135.0)),
        (-18.9, -24.5, 3.85, 3.15, 3.75, math.radians(-135.0)),
        (-16.2, -27.2, 3.85, 3.15, 3.85, math.radians(-135.0)),
        (-13.5, -29.9, 3.85, 3.15, 3.65, math.radians(-135.0)),
        (-10.6, -32.1, 3.90, 3.10, 3.40, math.radians(-115.0)),
        ( -6.8, -32.4, 4.05, 3.10, 3.35, math.radians(-90.0)),
        ( -2.8, -32.4, 4.05, 3.10, 3.25, math.radians(-90.0)),
        ( +1.2, -32.4, 4.05, 3.10, 3.15, math.radians(-90.0)),
        ( +5.2, -32.4, 4.05, 3.05, 3.05, math.radians(-90.0)),
        ( +9.2, -32.4, 4.05, 3.05, 2.90, math.radians(-90.0)),
        (+13.2, -32.0, 3.95, 3.00, 2.65, math.radians(-72.0)),
        (+16.8, -29.4, 3.85, 2.95, 2.45, math.radians(-45.0)),
        (+19.5, -26.7, 3.80, 2.90, 2.20, math.radians(-45.0)),
        (+22.1, -24.1, 3.65, 2.85, 1.95, math.radians(-45.0)),
        (+23.9, -21.4, 3.15, 2.65, 1.68, math.radians(-35.0)),
        (+23.5,  -3.45, 3.35, 3.00, 3.15, math.radians(-12.0)),
        (+24.2,  -0.20, 3.55, 3.10, 3.90, math.radians(0.0)),
        (+24.3,  +3.30, 3.65, 3.15, 4.50, math.radians(0.0)),
        (+24.3,  +6.90, 3.65, 3.15, 5.00, math.radians(0.0)),
        (+24.3, +10.50, 3.65, 3.15, 5.38, math.radians(0.0)),
        (+24.1, +14.10, 3.65, 3.15, 5.65, math.radians(+12.0)),
        (+21.7, +17.60, 3.85, 3.15, 5.62, math.radians(+45.0)),
        (+18.8, +20.50, 3.85, 3.15, 5.58, math.radians(+45.0)),
        (+15.3, +22.5, 4.05, 3.15, 5.65, math.radians(+75.0)),
        (+11.0, +22.8, 4.25, 3.15, 5.75, math.radians(+90.0)),
        ( +6.5, +22.8, 4.35, 3.15, 5.85, math.radians(+90.0)),
        ( +2.0, +22.8, 4.35, 3.15, 5.85, math.radians(+90.0)),
        ( -2.5, +22.8, 4.35, 3.15, 5.85, math.radians(+90.0)),
        ( -7.0, +22.8, 4.35, 3.15, 5.80, math.radians(+90.0)),
        (-11.6, +22.5, 4.25, 3.15, 5.75, math.radians(+102.0)),
        (-15.8, +20.6, 3.95, 3.15, 5.75, math.radians(+135.0)),
        (-18.8, +17.6, 3.95, 3.15, 5.75, math.radians(+135.0)),
        (-21.4, +14.2, 3.95, 3.15, 5.70, math.radians(+162.0)),
        (-21.8, +10.0, 4.10, 3.15, 5.65, math.radians(+180.0)),
        (-21.8,  +5.7, 4.10, 3.15, 5.55, math.radians(+180.0)),
        (-21.8,  +1.4, 4.10, 3.15, 5.45, math.radians(+180.0)),
        (-21.8,  -3.1, 3.85, 3.05, 5.10, math.radians(+192.0)),
    ]
    for idx_m, (cx_m, cy_m, wt_m, dr_m, zt_m, yaw_m) in enumerate(perimeter_monoliths):
        Gb.planar_armor_monolith(cx_m, cy_m, wt_m, dr_m, Z_BOT_CW - 0.02, zt_m, yaw_out=yaw_m, tone_idx=idx_m, add_rivets=True)

    crystal_crags = [
        (-20.2, -3.65, 2.35, 1.75, 0.22, 5.45, 0.35, 1.1, (+0.3, -0.3)),
        (-17.0, -3.15, 2.40, 1.80, 0.22, 5.65, 0.92, 2.3, (-0.2, -0.4)),
        (-13.8, -3.05, 2.20, 1.65, 0.22, 5.25, 1.55, 3.7, (+0.2, -0.3)),
        (-10.8, -3.65, 1.75, 1.40, 0.22, 4.15, 0.68, 4.9, (+0.3, -0.2)),
        (-19.0, -0.9,  2.55, 2.15, 1.20, 5.85, 1.24, 5.5, (-0.3, +0.2)),
        (-15.5, -0.5,  2.45, 2.05, 1.20, 5.70, 2.10, 6.2, (+0.2, +0.2)),
        (-12.5, +0.5,  2.15, 1.85, 1.50, 4.85, 0.42, 7.1, (+0.3, -0.2)),
        (-18.6, +2.8,  2.45, 2.10, 1.80, 5.65, 0.85, 7.6, (-0.2, -0.2)),
        (-14.8, +3.0,  2.35, 2.00, 1.80, 5.35, 1.65, 7.9, (+0.2, -0.2)),
        ( -2.65, -4.40, 1.05, 0.95, 0.18, 2.35, 0.55, 8.3, (-0.15, -0.15)),
        ( -2.65, -3.10, 1.25, 1.15, 0.35, 3.05, 1.28, 9.4, (+0.2, -0.2)),
        ( -2.75, -1.55, 1.30, 1.15, 0.70, 3.25, 2.05, 10.6, (-0.2, +0.2)),
        (+10.5, +0.65, 1.25, 1.15, 0.85, 3.45, 0.48, 12.7, (-0.20, -0.20)),
        (+11.4, +1.65, 1.15, 1.05, 0.95, 3.65, 1.36, 13.9, (-0.15, +0.15)),
        (+10.3, +2.40, 1.15, 1.05, 1.05, 3.35, 2.25, 14.5, (+0.15, -0.15)),
        (+18.4, -4.35, 1.55, 1.35, 0.20, 2.65, 0.44, 16.8, (-0.25, -0.20)),
        (+18.9, -2.05, 1.75, 1.55, 0.35, 3.35, 1.18, 17.4, (-0.20, +0.15)),
        (+20.6, -5.05, 1.55, 1.35, 0.20, 2.35, 1.92, 18.1, (-0.20, -0.20)),
        (+18.4, +0.55, 1.65, 1.45, 1.10, 3.65, 2.40, 19.6, (-0.15, +0.20)),
        ( -2.6, -20.30, 1.45, 0.90, 0.22, 2.08, 0.32, 20.4, (0.0, +0.18)),
        ( +0.8, -20.45, 1.55, 0.95, 0.22, 2.12, 1.15, 21.7, (0.0, +0.20)),
        ( +4.2, -20.45, 1.55, 0.95, 0.22, 2.10, 1.88, 22.9, (0.0, +0.18)),
        ( +7.4, -20.25, 1.35, 0.85, 0.22, 2.05, 0.64, 23.5, (0.0, +0.15)),
        (+17.4, -20.85, 1.55, 1.30, 0.20, 2.25, 0.58, 25.3, (-0.20, +0.20)),
        (+20.2, -20.25, 1.55, 1.25, 0.20, 2.05, 1.34, 26.8, (-0.15, +0.20)),
        (-13.2, +5.8,  2.15, 1.85, 1.80, 4.15, 0.52, 27.4, (+0.2, -0.2)),
        (-12.2, +10.2, 1.95, 1.65, 1.80, 3.85, 1.35, 28.1, (+0.2, -0.1)),
        ( -9.4, -25.8, 1.85, 1.45, 1.20, 2.85, 0.45, 29.2, (+0.1, +0.2)),
        ( -4.6, -26.4, 1.95, 1.45, 1.20, 2.75, 1.18, 30.5, (-0.1, +0.2)),
        ( +0.4, -26.6, 1.95, 1.45, 1.20, 2.70, 1.95, 31.3, (+0.1, +0.2)),
        ( +5.4, -26.4, 1.85, 1.40, 1.20, 2.65, 0.72, 32.1, (-0.1, +0.2)),
    ]
    for cx_c, cy_c, rx_c, ry_c, zb_c, zt_c, rz_c, sd_c, pk_c in crystal_crags:
        Gb.faceted_crystal_crag(cx_c, cy_c, rx_c, ry_c, zb_c, zt_c, rz=rz_c, seed=sd_c, peak_shift=pk_c)

    dam_rivets = []
    for x_dam, sgn_out, r_clear, z_ax in ((+21.25, +1.0, 0.80, 0.40), (-21.85, -1.0, 0.72, 0.34)):
        xa_d = min(x_dam - sgn_out * 0.14, x_dam + sgn_out * 0.24)
        xb_d = max(x_dam - sgn_out * 0.14, x_dam + sgn_out * 0.24)
        Gb.box_minmax(xa_d, xb_d, -19.55, Y_RACK - 0.36, Z_BOT_CW, 0.25, "armor_bronze")
        Gb.box_minmax(xa_d, xb_d, Y_RACK + 0.36, -5.25,  Z_BOT_CW, 0.25, "armor_bronze")
        Gb.box_minmax(xa_d - 0.02, xb_d + 0.02, -19.55, Y_RACK - 0.36, 0.20, 0.27, "aged_bronze")
        Gb.box_minmax(xa_d - 0.02, xb_d + 0.02, Y_RACK + 0.36, -5.25,  0.20, 0.27, "aged_bronze")
        z_cradle_bot = z_ax - r_clear
        Gb.box_minmax(xa_d, xb_d, Y_RACK - 0.38, Y_RACK + 0.38, Z_BOT_CW, z_cradle_bot, "armor_bronze")
        Gb.box_minmax(xa_d - 0.02, xb_d + 0.02, Y_RACK - 0.42, Y_RACK + 0.42, z_cradle_bot - 0.06, z_cradle_bot + 0.04, "aged_bronze")
        for yr_d in np.linspace(-19.0, -5.8, 21):
            if abs(float(yr_d) - Y_RACK) > 0.55:
                dam_rivets.append((x_dam + sgn_out * 0.25, float(yr_d), 0.06))
    Gb.add_rivet_domes(dam_rivets, r=0.028, key="brass_warm")
    Gb.to_object("CW_faceted_buttresses", scene, parent=mon, uv_scale=0.34, smooth=False)

    # 3) Đế Tu-Di 2 Cấp (`CW_bastion_t1` & `CW_bastion_t2`, cả 2 đều `2-manifold` kín 100%)
    xs_t2 = np.unique(np.round([p[0] for p in CW_T2_POLY], 4))
    ys_t2 = np.unique(np.round([p[1] for p in CW_T2_POLY], 4))
    act_t2 = np.zeros((len(xs_t2) - 1, len(ys_t2) - 1), dtype=bool)
    for ix in range(len(xs_t2) - 1):
        for iy in range(len(ys_t2) - 1):
            if lay.point_in_poly(0.5 * (xs_t2[ix] + xs_t2[ix + 1]), 0.5 * (ys_t2[iy] + ys_t2[iy + 1]), CW_T2_POLY):
                act_t2[ix, iy] = True
    build_grid_solid_cw(
        "CW_bastion_t2", xs_t2, ys_t2, act_t2,
        z_top_fn=lambda x, y: Z_T2_CW, z_bot=Z_BOT_CW,
        top_mat_fn=lambda x, y, z: "pewter_deck", side_key="armor_slate", bot_key="armor_slate",
        mats=mats, scene=scene, parent=mon,
    )

    t2_pad = [
        (x + (0.006 if x > 2.25 else -0.006), y + (0.006 if y > 6.45 else -0.006))
        for x, y in CW_T2_POLY
    ]
    xs_t1 = np.unique(np.round([p[0] for p in CW_T1_POLY] + [p[0] for p in t2_pad], 4))
    ys_t1 = np.unique(np.round([p[1] for p in CW_T1_POLY] + [p[1] for p in t2_pad], 4))
    act_t1 = np.zeros((len(xs_t1) - 1, len(ys_t1) - 1), dtype=bool)
    for ix in range(len(xs_t1) - 1):
        for iy in range(len(ys_t1) - 1):
            xc = 0.5 * (xs_t1[ix] + xs_t1[ix + 1])
            yc = 0.5 * (ys_t1[iy] + ys_t1[iy + 1])
            if lay.point_in_poly(xc, yc, CW_T1_POLY) and not lay.point_in_poly(xc, yc, t2_pad):
                act_t1[ix, iy] = True
    build_grid_solid_cw(
        "CW_bastion_t1", xs_t1, ys_t1, act_t1,
        z_top_fn=lambda x, y: Z_T1_CW, z_bot=Z_BOT_CW,
        top_mat_fn=lambda x, y, z: "pewter_deck", side_key="armor_slate", bot_key="armor_slate",
        mats=mats, scene=scene, parent=mon,
    )

    # 4) Phào Đồng Cổ Đế Tu-Di Tán Đinh, 8 Cầu Thang Má Đặc (`Solid Cheek Walls`), Đường Đá Ghép Mạch & Lan Can (`CW_walkways_and_rails`)
    Gw = CWGeo(mats)

    def _near_stair(mx: float, my: float) -> bool:
        if 0.65 <= mx <= 3.85 and -7.85 <= my <= -0.55:
            return True
        if 5.05 <= mx <= 8.25 and -5.65 <= my <= -3.05:  # Thang bên phải xuống vịnh ngay sau lồng đèn ngọc thuyền!
            return True
        if (-7.5 <= mx <= -4.0 or 8.5 <= mx <= 12.0) and 5.0 <= my <= 7.9:
            return True
        return False

    bastion_rivets = []
    for poly, z_top_b, z_bot_b in ((CW_T1_POLY, Z_T1_CW, 0.45), (CW_T2_POLY, Z_T2_CW, Z_T1_CW)):
        np_ = len(poly)
        for i in range(np_):
            ax, ay = poly[i]
            bx, by = poly[(i + 1) % np_]
            sl = math.hypot(bx - ax, by - ay)
            nx_e, ny_e = (by - ay) / sl, -(bx - ax) / sl
            mx_e, my_e = 0.5 * (ax + bx), 0.5 * (ay + by)
            if not _near_stair(mx_e, my_e):
                # Hệ gờ phào Tu-Di giật 3 tầng bằng đồng cổ ấm (`c1` `[740..880, 340..465]`)
                Gw.beam((ax + nx_e * 0.08, ay + ny_e * 0.08, z_top_b - 0.08),
                        (bx + nx_e * 0.08, by + ny_e * 0.08, z_top_b - 0.08), 0.22, 0.16, "aged_bronze")
                Gw.beam((ax + nx_e * 0.11, ay + ny_e * 0.11, z_top_b - 0.22),
                        (bx + nx_e * 0.11, by + ny_e * 0.11, z_top_b - 0.22), 0.16, 0.12, "brass_warm")
                Gw.beam((ax + nx_e * 0.06, ay + ny_e * 0.06, 0.5 * (z_bot_b + z_top_b)),
                        (bx + nx_e * 0.06, by + ny_e * 0.06, 0.5 * (z_bot_b + z_top_b)), 0.14, 0.12, "aged_bronze")
                Gw.beam((ax + nx_e * 0.08, ay + ny_e * 0.08, z_bot_b + 0.16),
                        (bx + nx_e * 0.08, by + ny_e * 0.08, z_bot_b + 0.16), 0.20, 0.22, "aged_bronze")
                # Đố đứng chia ô giáp & hàng đinh tán dọc mép ô
                n_div = max(1, int(round(sl / 2.2)))
                for kd in range(1, n_div):
                    td = kd / n_div
                    px_d = ax + (bx - ax) * td + nx_e * 0.05
                    py_d = ay + (by - ay) * td + ny_e * 0.05
                    Gw.box((px_d, py_d, 0.5 * (z_bot_b + z_top_b)), (0.20, 0.20, z_top_b - z_bot_b - 0.20), "aged_bronze")
                for kr in range(max(2, int(round(sl / 0.65)))):
                    tr = (kr + 0.5) / max(2, int(round(sl / 0.65)))
                    bastion_rivets.append((ax + (bx - ax) * tr + nx_e * 0.06, ay + (by - ay) * tr + ny_e * 0.06, z_top_b - 0.36))
            if not _near_stair(ax, ay):
                Gw.box((ax, ay, 0.5 * (z_bot_b + z_top_b)), (0.44, 0.44, z_top_b - z_bot_b), "aged_bronze")
                Gw.box((ax, ay, z_top_b - 0.06), (0.52, 0.52, 0.12), "brass_warm")
    Gw.add_rivet_domes(bastion_rivets, r=0.026, key="brass_warm")

    # Vành đồng tròn bao quanh 2 Giếng Đồng Hồ thu gọn trong sân trong (`(-4.85, 1.55)` & `(9.85, 11.45)`, `0` cắt lẹm vào đường đi bộ vòng quanh tháp!)
    for pit_x, pit_y, pit_r, has_rail in ((-4.85, 1.55, 1.72, True), (9.85, 11.45, 1.72, False)):
        n_seg_p = 24
        for k in range(n_seg_p):
            a0 = 2.0 * math.pi * k / n_seg_p
            a1 = 2.0 * math.pi * (k + 1) / n_seg_p
            p0 = (pit_x + pit_r * math.cos(a0), pit_y + pit_r * math.sin(a0), Z_NORTH_CW + 0.08)
            p1 = (pit_x + pit_r * math.cos(a1), pit_y + pit_r * math.sin(a1), Z_NORTH_CW + 0.08)
            Gw.beam(p0, p1, 0.22, 0.16, "aged_bronze")
            if has_rail and (0.35 * math.pi <= a0 <= 1.55 * math.pi):
                Gw.box((p0[0], p0[1], Z_NORTH_CW + 0.38), (0.12, 0.12, 0.60), "aged_bronze")
                Gw.beam((p0[0], p0[1], Z_NORTH_CW + 0.64), (p1[0], p1[1], Z_NORTH_CW + 0.64), 0.09, 0.07, "brass_warm")

    # 8 Cầu Thang Bậc Đá-Thép Sáng & MÁ THANG ĐẶC LIỀN KHỐI (`Solid Inclined Cheek Walls`):
    # Thang #7 nối đầu đường đi bộ bờ Nam vào mặt Tây Đình Thủy Tạ `(12.85, -21.45)`, và Thang #8 từ mặt Bắc `+Y` Đình Thủy Tạ bước thẳng ra Bến Thuyền nhô giữa sông!
    cw_stairs = [
        ("Y",  2.25, 2.75, -0.76, Z_T2_CW, -4.44, Z_T1_CW, 13),     # 1. Thang chính lên Bảo Lầu
        ("Y",  2.25, 2.55, -4.46, Z_T1_CW, -7.25, 0.48,    10),     # 2. Thang trước xuống mặt sông
        ("X", -4.35, 2.20,  5.26, Z_T1_CW,  7.95, 0.48,    10),     # 3. Thang bên phải xuống vịnh
        ("X",  6.45, 2.15, -6.95, Z_NORTH_CW, -4.16, Z_T2_CW, 10),  # 4. Thang Tây lên Bệ T2 (cách đường đi bộ Tây `1,4 m`!)
        ("X",  6.45, 2.15,  8.66, Z_T2_CW, 11.45, Z_NORTH_CW, 10),  # 5. Thang Đông xuống sân (cách đường đi bộ Đông `1,35 m`!)
        ("Y", 14.85, 2.25, -0.42, Z_NORTH_CW, -2.84, 1.04,  9),     # 6. Thang từ đầu Đông đường đi bộ xuống Bến Đông
        ("X", -21.45, 2.00, 9.72, Z_SOUTH_CW, 11.22, 1.38,  5),     # 7. Thang từ đầu Nam đường đi bộ xuống Đình Thủy Tạ
        ("Y", 12.85, 2.10, -20.12, 1.38,    -19.42, 1.04,   3),     # 8. Thang từ mặt tiền `+Y` Đình Thủy Tạ ra Bến Thuyền nhô giữa sông!
    ]
    for ax_s, fixed_c, w_s, c0, z0, c1, z1, n_st in cw_stairs:
        c_hi, z_hi = (c0, z0) if z0 > z1 else (c1, z1)
        c_lo, z_lo = (c1, z1) if z0 > z1 else (c0, z0)
        sgn = 1.0 if c_lo > c_hi else -1.0
        run = abs(c_lo - c_hi)
        rise = z_hi - z_lo
        sr = run / n_st
        sz = rise / n_st
        for i in range(n_st):
            ca = c_hi + sgn * i * sr
            cb = c_hi + sgn * (i + 1) * sr
            zt = z_hi - i * sz
            clo_i, chi_i = min(ca, cb), max(ca, cb)
            tmat = "pewter_deck" if (i % 2 == 0) else "armor_bronze"
            if ax_s == "Y":
                Gw.box_minmax(fixed_c - w_s * 0.5, fixed_c + w_s * 0.5, clo_i, chi_i, z_lo, zt, tmat)
            else:
                Gw.box_minmax(clo_i, chi_i, fixed_c - w_s * 0.5, fixed_c + w_s * 0.5, z_lo, zt, tmat)
        # Má thang nghiêng đặc liền khối `pewter_deck` + mũ nẹp đồng cổ `aged_bronze` + 4 trụ vuông đầu/cuối!
        for s_ch in (-1.0, 1.0):
            off_c = fixed_c + s_ch * (w_s * 0.5 + 0.17)
            if ax_s == "Y":
                Gw.extruded_wall_quad(off_c, c_hi, off_c, c_lo, 0.30, z_lo, z_lo, z_hi + 0.36, z_lo + 0.36, "pewter_deck")
                Gw.beam((off_c, c_hi, z_hi + 0.40), (off_c, c_lo, z_lo + 0.40), 0.34, 0.10, "aged_bronze")
                Gw.box((off_c, c_hi, z_hi + 0.34), (0.38, 0.38, 0.68), "aged_bronze")
                Gw.box((off_c, c_lo, z_lo + 0.30), (0.38, 0.38, 0.60), "aged_bronze")
            else:
                Gw.extruded_wall_quad(c_hi, off_c, c_lo, off_c, 0.30, z_lo, z_lo, z_hi + 0.36, z_lo + 0.36, "pewter_deck")
                Gw.beam((c_hi, off_c, z_hi + 0.40), (c_lo, off_c, z_lo + 0.40), 0.34, 0.10, "aged_bronze")
                Gw.box((c_hi, off_c, z_hi + 0.34), (0.38, 0.38, 0.68), "aged_bronze")
                Gw.box((c_lo, off_c, z_lo + 0.30), (0.38, 0.38, 0.60), "aged_bronze")

    # Hệ Băng Chuyền Đi Bộ Sân Bay + Cầu Vòm Thang Cuốn Có Bậc Liền Mạch (`148` tấm đồng bộ `CW_belt_tread_0..147`, `0` miếng trượt vàng lẻ!)
    promenade_curve, belt_items = cwc.build_unified_moving_walkway_and_escalator(
        scene, mats, CWGeo, Gw, root,
        z_north_cw=Z_NORTH_CW,
        z_south_cw=Z_SOUTH_CW,
    )

    def _rail_run(pts_r: list[tuple[float, float]], z_base_fn):
        for i in range(len(pts_r) - 1):
            a, b = pts_r[i], pts_r[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 0.30:
                continue
            za = z_base_fn(a[0], a[1]) if callable(z_base_fn) else float(z_base_fn)
            zb = z_base_fn(b[0], b[1]) if callable(z_base_fn) else float(z_base_fn)
            ns = max(1, int(round(L / 1.35)))
            for k in range(ns + 1):
                t = k / ns
                px_r, py_r = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                pz_r = za + (zb - za) * t
                Gw.box((px_r, py_r, pz_r + 0.40), (0.14, 0.14, 0.80), "aged_bronze")
                Gw.box((px_r, py_r, pz_r + 0.83), (0.18, 0.18, 0.06), "brass_warm")
            Gw.beam((a[0], a[1], za + 0.72), (b[0], b[1], zb + 0.72), 0.11, 0.08, "brass_warm")
            Gw.beam((a[0], a[1], za + 0.28), (b[0], b[1], zb + 0.28), 0.09, 0.07, "aged_bronze")

    _rail_run([(-4.45, -19.95), (-1.20, -21.25), (3.40, -21.35), (8.65, -20.15)], Z_SOUTH_CW + 0.04)
    _rail_run([(-1.32, 0.30), (-1.32, -4.32), (0.72, -4.32)], Z_T1_CW + 0.02)
    _rail_run([(3.78, -4.32), (5.12, -4.32), (5.12, -5.65)], Z_T1_CW + 0.02)
    _rail_run([(-4.45, -4.65), (-5.05, -2.65), (-6.15, +0.15)], Z_NORTH_CW + 0.04)
    _rail_run([(12.55, +4.10), (12.85, +1.85), (13.30, -0.35)], Z_NORTH_CW + 0.04)

    # 9 Đèn Đá-Đồng Lục Giác Cổ Điển `Toro` (`CW_lantern_0..8`, đặt ngoài gờ đường đi bộ `>= 1,75 m` — `0` cắt lẹm vào lòng đường!)
    lantern_coords = [
        (-8.25, -19.85, Z_SOUTH_CW),
        (-4.15, -19.85, Z_SOUTH_CW),
        (-8.25,  -4.85, Z_NORTH_CW),
        (-4.15,  -4.85, Z_NORTH_CW),
        (+2.25, +19.05, Z_NORTH_CW),
        (+4.45,  -1.85, Z_T1_CW),
        (+9.35, -19.75, Z_SOUTH_CW),
        (+13.20, -0.45, Z_NORTH_CW),
        (+16.55, -0.45, Z_NORTH_CW),
    ]
    for idx_l, (lx, ly, lz) in enumerate(lantern_coords):
        Gl = CWGeo(mats)
        Gl.box((lx, ly, lz + 0.12), (0.72, 0.72, 0.24), "aged_bronze")
        Gl.cylinder((lx, ly, lz + 0.24), 0.28, 0.22, 0.18, 6, "brass_warm")
        Gl.cylinder((lx, ly, lz + 0.42), 0.17, 0.15, 0.78, 6, "aged_bronze")
        Gl.cylinder((lx, ly, lz + 1.20), 0.36, 0.28, 0.14, 6, "brass_warm")
        Gl.cylinder((lx, ly, lz + 1.34), 0.22, 0.22, 0.38, 6, "amber_lantern")
        for k in range(6):
            ak = 2.0 * math.pi * k / 6.0
            Gl.cylinder((lx + 0.24 * math.cos(ak), ly + 0.24 * math.sin(ak), lz + 1.34), 0.024, 0.024, 0.38, 6, "aged_bronze")
        Gl.cylinder((lx, ly, lz + 1.72), 0.46, 0.08, 0.30, 6, "aged_bronze")
        Gl.cylinder((lx, ly, lz + 2.02), 0.08, 0.02, 0.18, 8, "brass_gold")
        Gl.to_object(f"CW_lantern_{idx_l}", scene, parent=mon, uv_scale=0.85)

    Gw.to_object("CW_walkways_and_rails", scene, parent=mon, uv_scale=0.40)
    return promenade_curve, belt_items


# ---------------- 4. Băng Chuyền Thanh Răng Bậc Kép Đồng Sâm-Panh & 4 Dải Sóng Uốn Chữ S + Vành Cuộn Volute ----------------

def build_river_rack_and_waves(
    scene: bpy.types.Scene,
    mats: dict,
    root: bpy.types.Object,
    mon: bpy.types.Object,
) -> tuple[list[bpy.types.Object], list]:
    """Dựng Cơ Cấu Truyền Động Giữa Sông Chính Tâm `Y_RACK = -10.85 m` (`CW_river_rack_beam`, `2-manifold`, bám sát 1:1 ảnh cận cảnh `media_1796650485812_a97cd2e0.jpg`!):
    - Khe trung tâm mở thoáng trên đỉnh 2 bánh đà (`|y - Y_RACK| <= 0.29 m`, `0` nắp đậy thô!), có dây xích con lăn đồng chạy thật (`36` node `CW_river_chain_0..35`)
    - Đôi thanh ray trượt đồng sâm-panh phẳng trơn tầng trên (`|y - Y_RACK| ∈ [0.29, 0.54 m]`, `z = 0.72..0.96 m`) kèm 2 gối đỡ giật cấp ôm hai bên trục bánh đà
    - Đôi sàn đồng bản rộng (`|y - Y_RACK| ∈ [0.54, 0.98 m]`) + `52` răng lược vuông đồng vàng nhô ngang sắc nét mỗi bên (`|y - Y_RACK| ∈ [0.98, 1.24 m]`) trên gờ đế đồng sẫm
    - `4` dải sóng ngọc lam viền gân đồng uốn chữ S cân xứng cả hai mạn Bắc & Nam của thanh răng + vành cuộn đồng Volute."""
    Gr = CWGeo(mats)
    x_r0, x_r1 = -21.70, +20.52

    for sgn_y in (-1.0, 1.0):
        y_b0 = min(Y_RACK + sgn_y * 0.46, Y_RACK + sgn_y * 1.02)
        y_b1 = max(Y_RACK + sgn_y * 0.46, Y_RACK + sgn_y * 1.02)
        if sgn_y > 0:
            Gr.box_minmax(x_r0, x_r1, y_b0, y_b1, 0.16, 0.54, "aged_bronze")
        else:
            Gr.box_minmax(x_r0, 7.85, y_b0, y_b1, 0.16, 0.54, "aged_bronze")
            Gr.box_minmax(10.65, x_r1, y_b0, y_b1, 0.16, 0.54, "aged_bronze")

        y_d0 = min(Y_RACK + sgn_y * 0.54, Y_RACK + sgn_y * 0.98)
        y_d1 = max(Y_RACK + sgn_y * 0.54, Y_RACK + sgn_y * 0.98)
        Gr.box_minmax(x_r0, x_r1 + 0.16, y_d0, y_d1, 0.54, 0.74, "brass_gold")
        y_g0 = min(Y_RACK + sgn_y * 0.54, Y_RACK + sgn_y * 0.61)
        y_g1 = max(Y_RACK + sgn_y * 0.54, Y_RACK + sgn_y * 0.61)
        Gr.box_minmax(x_r0, x_r1 + 0.16, y_g0, y_g1, 0.74, 0.77, "aged_bronze")

        n_teeth_outer = 54
        pitch_o = (x_r1 - x_r0 - 0.35) / n_teeth_outer
        yt_c = Y_RACK + sgn_y * 1.11
        for kt in range(n_teeth_outer):
            xt = x_r0 + 0.20 + (kt + 0.5) * pitch_o
            Gr.box((xt, yt_c, 0.645), (pitch_o * 0.54, 0.26, 0.19), "brass_gold")

        y_u0 = min(Y_RACK + sgn_y * 0.31, Y_RACK + sgn_y * 0.54)
        y_u1 = max(Y_RACK + sgn_y * 0.31, Y_RACK + sgn_y * 0.54)
        Gr.box_minmax(x_r0 - 0.05, +21.08, y_u0, y_u1, 0.72, 0.96, "brass_gold")
        y_cap0 = min(Y_RACK + sgn_y * 0.31, Y_RACK + sgn_y * 0.78)
        y_cap1 = max(Y_RACK + sgn_y * 0.31, Y_RACK + sgn_y * 0.78)
        Gr.box_minmax(+20.72, +21.08, y_cap0, y_cap1, 0.74, 0.94, "brass_gold")

    Gr.box_minmax(-20.80, +20.25, Y_RACK - 0.29, Y_RACK + 0.29, 0.42, 0.85, "aged_bronze")

    Gr.to_object("CW_river_rack_beam", scene, parent=mon, uv_scale=0.55)

    river_chain_items = cwc.build_river_chain_loop_nodes(scene, mats, CWGeo, root, y_rack=Y_RACK)

    Gs = CWGeo(mats)
    scroll_arcs = [
        (9.15, -1.25, 1.34, 0.15 * math.pi, 1.55 * math.pi, 0.36),
        (11.85, -4.15, 1.72, 0.55 * math.pi, 1.48 * math.pi, 0.34),
        (-14.85, -6.55, 1.24, -0.15 * math.pi, 0.95 * math.pi, 0.34),
        (12.85, -16.85, 1.44, 0.15 * math.pi, 1.15 * math.pi, 0.32),
    ]
    for sc_x, sc_y, sc_r, a_start, a_end, sc_z in scroll_arcs:
        n_sa = 22
        for k in range(n_sa):
            t0, t1 = k / n_sa, (k + 1) / n_sa
            ang0 = a_start + (a_end - a_start) * t0
            ang1 = a_start + (a_end - a_start) * t1
            r0 = sc_r * (1.0 + 0.08 * t0)
            r1 = sc_r * (1.0 + 0.08 * t1)
            p0 = (sc_x + r0 * math.cos(ang0), sc_y + r0 * math.sin(ang0), sc_z)
            p1 = (sc_x + r1 * math.cos(ang1), sc_y + r1 * math.sin(ang1), sc_z)
            Gs.beam(p0, p1, 0.22, 0.24, "brass_gold" if k % 2 == 0 else "brass_warm")
    Gs.to_object("CW_river_brass_scrolls", scene, parent=mon, uv_scale=0.65, smooth=True)

    wave_configs = [
        (
            0, -21.65, 21.10,
            lambda x: -9.35 + 1.10 * math.sin(x * 0.46 + 0.45) + 0.28 * math.cos(x * 0.86),
            lambda x: 1.50 + 0.32 * math.cos(x * 0.42 + 0.5),
            0.39, "wave_turquoise",
        ),
        (
            1, -21.65, 21.10,
            lambda x: -6.90 + 1.15 * math.sin(x * 0.40 + 2.25) + (2.55 * math.exp(-((x - 7.2) / 3.8) ** 2)),
            lambda x: 1.62 + 0.38 * math.sin(x * 0.38 + 1.1),
            0.34, "wave_deep_teal",
        ),
        (
            2, -21.65, 21.10,
            lambda x: -15.40 + 1.05 * math.sin(x * 0.48 + 0.85) + 0.26 * math.cos(x * 0.88),
            lambda x: 1.45 + 0.28 * math.cos(x * 0.46),
            0.39, "wave_turquoise",
        ),
        (
            3, -21.65, 21.10,
            lambda x: -17.65 + 1.00 * math.sin(x * 0.44 + 3.15) - (1.25 * math.exp(-((x - 12.8) / 2.8) ** 2)),
            lambda x: 1.42 + 0.26 * math.sin(x * 0.44),
            0.33, "wave_deep_teal",
        ),
    ]

    wave_objs: list[bpy.types.Object] = []
    for w_idx, wx0, wx1, yc_fn, hw_fn, wz_top, w_mat in wave_configs:
        xs_w = np.linspace(wx0, wx1, 128)
        us_w = np.linspace(0.0, 1.0, 13)
        act_w = np.ones((len(xs_w) - 1, len(us_w) - 1), dtype=bool)

        def _bounds_y(x_val: float, _yc=yc_fn, _hw=hw_fn) -> tuple[float, float]:
            ys_lim, yn_lim = cw_river_banks(x_val)
            yc_v = _yc(x_val)
            hw_v = _hw(x_val)
            ylo = max(ys_lim + 0.30, yc_v - hw_v)
            yhi = min(yn_lim - 0.30, yc_v + hw_v)
            if yc_v > Y_RACK:
                ylo = max(ylo, Y_RACK + 1.30)
            else:
                yhi = min(yhi, Y_RACK - 1.30)
            if yhi <= ylo + 0.22:
                yhi = ylo + 0.22
            return ylo, yhi

        def _warp_w(ix, iy, x_val, u_val, _by=_bounds_y):
            ylo, yhi = _by(x_val)
            return x_val, ylo * (1.0 - u_val) + yhi * u_val

        def _wave_z(x_val: float, y_val: float, _zt=wz_top, _by=_bounds_y) -> float:
            ylo, yhi = _by(x_val)
            u_rel = (y_val - ylo) / max(yhi - ylo, 1e-4)
            rib = max(0.0, (0.17 - u_rel) / 0.17, (u_rel - 0.83) / 0.17)
            return _zt + 0.075 * (rib ** 1.3) + 0.018 * math.sin(x_val * 0.45 + y_val * 0.35)

        def _wave_mat(x_val: float, y_val: float, z_val: float, _m=w_mat, _by=_bounds_y) -> str:
            if x_val < -21.10 or x_val > 20.55:
                return _m
            ylo, yhi = _by(x_val)
            u_rel = (y_val - ylo) / max(yhi - ylo, 1e-4)
            if u_rel < 0.17 or u_rel > 0.83:
                return "brass_gold"
            return _m

        w_ob = build_grid_solid_cw(
            f"CW_wave_layer_{w_idx}",
            xs_w, us_w, act_w,
            z_top_fn=_wave_z,
            z_bot=0.18,
            top_mat_fn=_wave_mat,
            side_key=w_mat,
            bot_key="aged_bronze",
            mats=mats,
            scene=scene,
            parent=root,
            xy_warp_fn=_warp_w,
            smooth=True,
        )
        w_ob.rotation_mode = "QUATERNION"
        wave_objs.append(w_ob)

    return wave_objs, river_chain_items


# ---------------- 5. Quần Thể 22 Cổ Thụ Rừng Phong Nilanda Tán Tròn `360°` Tự Nhiên ----------------

CW_MAPLE_PLACEMENTS = [
    ("M01_NW_1", "autumn",  -19.40, -1.10, 8.20,  18.0),
    ("M02_NW_2", "crimson", -16.80, +3.80, 9.00, -35.0),
    ("M03_NW_3", "crimson", -14.80, +9.40, 9.20,  52.0),
    ("M04_NW_4", "autumn",  -12.20, +14.60, 8.80, 110.0),
    ("M05_NW_5", "crimson", -15.40, -1.60, 7.60, -82.0),
    ("M06_RE_1", "crimson",  -7.20, +19.80, 8.80, -75.0),
    ("M07_RE_2", "autumn",   +0.40, +20.40, 9.00,  15.0),
    ("M08_RE_3", "crimson",  +7.20, +20.20, 8.80,  95.0),
    ("M09_RE_4", "crimson", +13.40, +19.10, 8.60, -140.0),
    ("M10_EA_1", "crimson", +17.60, +15.80, 8.60,  28.0),
    ("M11_EA_2", "autumn",  +19.80, +11.20, 8.60,  42.0),
    ("M12_EA_3", "crimson", +20.50,  +6.00, 8.20, -28.0),
    ("M13_EA_4", "autumn",  +20.50,  +1.10, 7.50, 132.0),
    ("M14_EA_5", "crimson", +19.20,  -2.10, 6.60, -65.0),
    ("M15_SW_1", "autumn",  -18.60, -21.60, 7.60,  25.0),
    ("M16_SW_2", "crimson", -15.60, -25.20, 7.60, -64.0),
    ("M17_SW_3", "autumn",  -11.80, -28.00, 7.00,  88.0),
    ("M18_SW_4", "crimson",  -7.20, -29.40, 6.60, -115.0),
    ("M19_SO_1", "autumn",   -2.40, -29.60, 6.20,  12.0),
    ("M20_SO_2", "crimson",  +2.60, -29.60, 6.00,  74.0),
    ("M21_SO_3", "autumn",   +7.40, -29.20, 5.60, -36.0),
    ("M22_SO_4", "crimson", +12.20, -28.40, 5.40, 108.0),
]


def build_clockwork_360_maple_forest(
    scene: bpy.types.Scene,
    mats: dict,
    mon: bpy.types.Object,
) -> tuple[list[str], float]:
    protos: dict[str, bpy.types.Mesh] = {}
    xy_aspects: list[float] = []

    for variant, stem in (("crimson", "a3r_crimson_maple"), ("autumn", "a3r_autumn_maple")):
        glb_p = REAL_PARTS_DIR / f"{stem}.glb"
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb_p))
        imported = [o for o in bpy.data.objects if o not in before]
        mesh_obs = [o for o in imported if o.type == "MESH"]
        for o in imported:
            if o.type != "MESH":
                bpy.data.objects.remove(o, do_unlink=True)
        p_ob = mesh_obs[0]
        p_ob.parent = None
        p_ob.data.transform(p_ob.matrix_world)
        p_ob.matrix_world = Matrix.Identity(4)

        me = p_ob.data
        if len(me.materials) >= 1:
            me.materials[0] = mats["bronze_bark"]
        if len(me.materials) >= 2 and me.materials[1] is not None:
            mat_lf = me.materials[1]
            mat_lf.name = f"A3_momiji_{variant}_foliage"
            bsdf = next((n for n in mat_lf.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                # Giữ độ xuyên sáng dịu tự nhiên (0.06) để tán lá có chiều sâu bóng râm như ảnh Concept gốc!
                bsdf.inputs["Emission Strength"].default_value = 0.06

        V = np.array([[v.co.x, v.co.y, v.co.z] for v in me.vertices], dtype=np.float32)
        can = V[V[:, 2] > 0.36]
        span_x = float(can[:, 0].max() - can[:, 0].min())
        span_y = float(can[:, 1].max() - can[:, 1].min())
        xy_aspects.append(min(span_x, span_y) / max(span_x, span_y, 1e-5))

        for col in list(p_ob.users_collection):
            col.objects.unlink(p_ob)
        protos[variant] = me

    G_planters = CWGeo(mats)
    out_of_chassis: list[str] = []

    for mname, variant, mx, my, mh, mrz in CW_MAPLE_PLACEMENTS:
        if not cw_chassis_inside(mx, my):
            out_of_chassis.append(mname)
        ys_r, yn_r = cw_river_banks(mx)
        if ys_r <= my <= yn_r:
            out_of_chassis.append(f"{mname}_in_river")
        z_sup = _south_deck_z(mx, my) if my < ys_r else _north_deck_z(mx, my)

        G_planters.cylinder((mx, my, z_sup - 0.20), 0.76, 0.70, 0.24, 12, "armor_slate")
        G_planters.cylinder((mx, my, z_sup + 0.02), 0.72, 0.66, 0.06, 12, "aged_bronze")

        ob_t = bpy.data.objects.new(f"CW_maple_{mname}", protos[variant])
        scene.collection.objects.link(ob_t)
        ob_t.rotation_mode = "XYZ"
        ob_t.location = (mx, my, z_sup + 0.04)
        ob_t.rotation_euler = (0.0, 0.0, math.radians(mrz))
        ob_t.scale = (mh, mh, mh)
        ob_t.parent = mon

    G_planters.to_object("CW_maple_planter_rings", scene, parent=mon, uv_scale=0.65)
    return out_of_chassis, round(min(xy_aspects), 4)


# ---------------- 6. Nướng Clip `idle` Mượt 0 Giật & Báo Cáo Kiểm Định `.qa.json` ----------------

def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    pendulum_ob: bpy.types.Object,
    wave_objs: list[bpy.types.Object],
    boat_ob: bpy.types.Object,
    oar_objs: list[bpy.types.Object],
    z_spinners: list[tuple[bpy.types.Object, int]],
    promenade_curve,
    belt_items: list,
    river_chain_items: list,
) -> int:
    fps = int(spec.get("fps", 24))
    dur = float(spec.get("idle_duration_sec", 24.0))
    n_frames = int(round(dur * fps))
    osc_map = {o["part"]: o for o in spec.get("oscillations", [])}

    anim_targets: list[bpy.types.Object] = (
        list(gear_objs.values())
        + [pendulum_ob, *wave_objs, boat_ob, *oar_objs]
        + [ob for ob, _ in z_spinners]
        + [ob for ob, _, _ in belt_items]
        + [ob for ob, _, _ in river_chain_items]
    )
    actions: dict[str, bpy.types.Action] = {}
    for ob in anim_targets:
        ob.rotation_mode = "QUATERNION"
        ob.animation_data_create()
        act = bpy.data.actions.new(f"{ob.name}|idle")
        ob.animation_data.action = act
        actions[ob.name] = act

    prev_quat: dict[str, Quaternion] = {}
    wave_base_loc = [w.location.copy() for w in wave_objs]
    boat_base_loc = boat_ob.location.copy()

    for f in range(n_frames + 1):
        u = f / float(n_frames)
        is_end = (f == n_frames)

        for g in spec["gears"]:
            gid = g["id"]
            ob = gear_objs[gid]
            ang = float(g.get("phase_deg", 0.0)) + (0.0 if is_end else float(g["turns_per_idle"]) * 360.0 * u)
            q = place_gear_at_angle(ob, tuple(g["center_m"]), tuple(g["axis"]), ang)
            if gid in prev_quat and prev_quat[gid].dot(q) < 0.0:
                q = Quaternion((-q.w, -q.x, -q.y, -q.z))
                ob.rotation_quaternion = q
            prev_quat[gid] = q.copy()
            ob.keyframe_insert("rotation_quaternion", frame=f)

        ps = osc_map["CW_pendulum"]
        p_phi = float(ps.get("phase_rad", 0.0)) if is_end else (2.0 * math.pi * int(ps["cycles_per_idle"]) * u + float(ps.get("phase_rad", 0.0)))
        qp = Quaternion(Vector(ps["axis"]).normalized(), math.radians(float(ps["amplitude_deg"]) * math.sin(p_phi)))
        if "CW_pendulum" in prev_quat and prev_quat["CW_pendulum"].dot(qp) < 0.0:
            qp = Quaternion((-qp.w, -qp.x, -qp.y, -qp.z))
        prev_quat["CW_pendulum"] = qp.copy()
        pendulum_ob.rotation_quaternion = qp
        pendulum_ob.keyframe_insert("rotation_quaternion", frame=f)

        for wi, w_ob in enumerate(wave_objs):
            ws = osc_map[f"CW_wave_layer_{wi}"]
            phi0 = float(ws.get("phase_rad", 0.0))
            w_phi = phi0 if is_end else (2.0 * math.pi * int(ws["cycles_per_idle"]) * u + phi0)
            dx = float(ws["amp_x_m"]) * math.sin(w_phi)
            dz = float(ws.get("amp_z_m", 0.038)) * math.cos(w_phi)
            bw = wave_base_loc[wi]
            w_ob.location = Vector((bw.x + dx, bw.y, bw.z + dz))
            w_ob.keyframe_insert("location", frame=f)

        u_conv = 0.0 if is_end else u

        # Thuyền Gondola chạy chậm xuyên suốt từ đầu sông Tây-Bắc qua gầm Cầu Vòm tới cuối sông Đông-Nam rồi lặp lại!
        b_loc, qb, b_scale = cwc.eval_sailing_boat_pose(u_conv, y_rack=Y_RACK, base_scale=1.08)
        if "CW_dragon_canopy_boat" in prev_quat and prev_quat["CW_dragon_canopy_boat"].dot(qb) < 0.0:
            qb = Quaternion((-qb.w, -qb.x, -qb.y, -qb.z))
        prev_quat["CW_dragon_canopy_boat"] = qb.copy()
        boat_ob.location = b_loc
        boat_ob.rotation_quaternion = qb
        boat_ob.scale = b_scale
        boat_ob.keyframe_insert("location", frame=f)
        boat_ob.keyframe_insert("rotation_quaternion", frame=f)
        boat_ob.keyframe_insert("scale", frame=f)

        for oi, oar_ob in enumerate(oar_objs):
            os_sp = osc_map[f"CW_boat_oar_{oi}"]
            o_phi0 = float(os_sp.get("phase_rad", 0.0))
            o_phi = o_phi0 if is_end else (2.0 * math.pi * int(os_sp["cycles_per_idle"]) * u + o_phi0)
            qo = Quaternion(Vector(os_sp["axis"]).normalized(), math.radians(float(os_sp["amplitude_deg"]) * math.sin(o_phi)))
            okey = oar_ob.name
            if okey in prev_quat and prev_quat[okey].dot(qo) < 0.0:
                qo = Quaternion((-qo.w, -qo.x, -qo.y, -qo.z))
            prev_quat[okey] = qo.copy()
            oar_ob.rotation_quaternion = qo
            oar_ob.keyframe_insert("rotation_quaternion", frame=f)

        for sp_ob, sp_turns in z_spinners:
            sp_key = sp_ob.name
            sp_rad = 0.0 if is_end else math.radians(float(sp_turns) * 360.0 * u)
            qs = Quaternion(Vector((0.0, 0.0, 1.0)), sp_rad)
            if sp_key in prev_quat and prev_quat[sp_key].dot(qs) < 0.0:
                qs = Quaternion((-qs.w, -qs.x, -qs.y, -qs.z))
            prev_quat[sp_key] = qs.copy()
            sp_ob.rotation_quaternion = qs
            sp_ob.keyframe_insert("rotation_quaternion", frame=f)

        for bt_ob, bt_k, bt_n in belt_items:
            bt_loc, bt_q = cwc.eval_belt_tread_pose(promenade_curve, bt_k, bt_n, u_conv)
            bt_key = bt_ob.name
            if bt_key in prev_quat and prev_quat[bt_key].dot(bt_q) < 0.0:
                bt_q = Quaternion((-bt_q.w, -bt_q.x, -bt_q.y, -bt_q.z))
            prev_quat[bt_key] = bt_q.copy()
            bt_ob.location = bt_loc
            bt_ob.rotation_quaternion = bt_q
            bt_ob.keyframe_insert("location", frame=f)
            bt_ob.keyframe_insert("rotation_quaternion", frame=f)

        for rc_ob, rc_k, rc_n in river_chain_items:
            rc_loc, rc_q = cwc.eval_river_chain_pose(rc_k, rc_n, u_conv, y_rack=Y_RACK)
            rc_key = rc_ob.name
            if rc_key in prev_quat and prev_quat[rc_key].dot(rc_q) < 0.0:
                rc_q = Quaternion((-rc_q.w, -rc_q.x, -rc_q.y, -rc_q.z))
            prev_quat[rc_key] = rc_q.copy()
            rc_ob.location = rc_loc
            rc_ob.rotation_quaternion = rc_q
            rc_ob.keyframe_insert("location", frame=f)
            rc_ob.keyframe_insert("rotation_quaternion", frame=f)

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


def _build_qa_report(
    scene: bpy.types.Scene,
    gear_objs: dict[str, bpy.types.Object],
    tris: int,
    out_of_chassis_trees: list[str],
    maple_min_xy_aspect: float,
) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_chassis_body",
        "CW_faceted_buttresses",
        "CW_river_rack_beam",
        "CW_bastion_t1",
        "CW_bastion_t2",
        "CW_wave_layer_0",
        "CW_wave_layer_1",
        "CW_wave_layer_2",
        "CW_wave_layer_3",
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

    def single_bvh(ob: bpy.types.Object) -> BVHTree:
        mw = ob.matrix_world
        vs = [mw @ v.co for v in ob.data.vertices]
        ps = [list(p.vertices) for p in ob.data.polygons]
        return BVHTree.FromPolygons(vs, ps)

    wall_bvhs = {
        nm: single_bvh(by_name[nm])
        for nm in ("CW_chassis_body", "CW_faceted_buttresses", "CW_river_rack_beam", "CW_bastion_t1", "CW_bastion_t2")
        if nm in by_name
    }
    gear_wall_overlaps: list[str] = []
    for gid, gob in gear_objs.items():
        gb = single_bvh(gob)
        for wnm, wb in wall_bvhs.items():
            ov = gb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}:{len(ov)}")

    return {
        "triangles": tris,
        "gears_count": len(gear_objs),
        "closed": closed,
        "open_gears": open_gears,
        "gear_wall_overlaps": gear_wall_overlaps,
        "out_of_chassis_trees": out_of_chassis_trees,
        "maple_min_xy_aspect": maple_min_xy_aspect,
    }


def export_horological_idle_glb(slug: str, mech_path: Path, out_glb: Path) -> None:
    spec = json.loads(mech_path.read_text(encoding="utf-8"))
    out_glb = out_glb.resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    own_tmp_baked = Path(tempfile.mkdtemp(prefix="_tmp_baked_", dir=str(out_glb.parent)))
    kit.MODELS_OUT_DIR = out_glb.parent
    kit.BAKED_DIR = own_tmp_baked
    try:
        scene, t0 = kit.init_blender_optix_scene(f"CLOCKWORK HOROLOGICAL IDLE — {slug}")
        mats = build_horological_materials()
        root = kit.create_part_empty(scene, "CW_root")
        mon = kit.create_part_empty(scene, "CW_monument")
        mon.parent = root

        promenade_curve, belt_items = build_horological_chassis_and_bastions(scene, mats, root, mon)

        wave_objs, river_chain_items = build_river_rack_and_waves(scene, mats, root, mon)
        boat_ob, lantern_core_ob, oar_objs = cws.build_clockwork_dragon_boat_and_cam(scene, mats, CWGeo, root, mon)

        cws.build_clockwork_arch_bridge_pavilion_docks(scene, mats, CWGeo, mon)

        pagoda_spinners = cws.build_clockwork_pagoda_3tier(scene, mats, CWGeo, root, mon)
        z_spinners = [*pagoda_spinners, (lantern_core_ob, 1)]

        # 5. Quần thể 22 cổ thụ Rừng Phong Nilanda tán tròn `360°` tự nhiên
        out_of_chassis_trees, maple_min_xy_aspect = build_clockwork_360_maple_forest(scene, mats, mon)

        # 6. Đúc 42 bánh răng đồng hồ `2-manifold` trên cả 6 vùng + trục đỡ + con lắc
        gear_objs: dict[str, bpy.types.Object] = {}
        G_arbors = CWGeo(mats)
        for g in spec["gears"]:
            gob = build_horological_gear(scene, mats, g, root)
            place_gear_at_angle(gob, tuple(g["center_m"]), tuple(g["axis"]), float(g.get("phase_deg", 0.0)))
            gear_objs[g["id"]] = gob
            c_v = Vector(g["center_m"])
            ax_v = Vector(g["axis"]).normalized()
            if g["zone"] in ("pagoda_galleries", "arch_bridge"):
                G_arbors.beam(c_v - ax_v * 0.16, c_v + ax_v * 0.08, 0.09, 0.09, "aged_bronze")
        G_arbors.to_object("CW_gear_arbors", scene, parent=mon, uv_scale=1.0)

        piv_pend = tuple(next(o["pivot_m"] for o in spec["oscillations"] if o["part"] == "CW_pendulum"))
        pendulum_ob = build_pendulum(scene, mats, root, piv_pend)

        # 7. Kiểm tra vật liệu PBR, ngân sách tam giác & tạo báo cáo `.qa.json`
        bpy.context.view_layer.update()
        tris = 0
        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            slots = list(ob.data.materials)
            if not slots or any(s is None for s in slots):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
            ob.data.calc_loop_triangles()
            tris += len(ob.data.loop_triangles)
        if tris > 900_000:
            raise RuntimeError(f"Vượt ngân sách 900.000 tam giác cho Bản cơ khí: {tris}")

        qa_report = _build_qa_report(scene, gear_objs, tris, out_of_chassis_trees, maple_min_xy_aspect)

        n_anim = _bake_seamless_idle_clip(
            spec, gear_objs, pendulum_ob, wave_objs, boat_ob, oar_objs, z_spinners,
            promenade_curve, belt_items, river_chain_items,
        )

        # 9. Xuất `.glb` (JPEG + Draco, NLA_TRACKS) + ghi `.qa.json`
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
            f"=== [HOROLOGICAL IDLE 1:1] {slug}: {len(gear_objs)} bánh răng, {n_anim} node chuyển động, "
            f"{tris} tam giác → {out_glb} ({out_glb.stat().st_size / 1048576:.2f} MB) trong {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(own_tmp_baked, ignore_errors=True)
