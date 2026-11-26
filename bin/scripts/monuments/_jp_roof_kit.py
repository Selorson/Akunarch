"""Module mái ngói Nhật (hongawara) dùng chung cho bái điện, tháp 5 tầng, lầu chuông.

Mặt mái dựng theo 2 "ray" cạnh trái/phải (mép → nóc), nội suy ngang theo u. Có:
- võng mái (sori): mặt mái lõm xuống theo sin(πv),
- đầu đao vểnh (nokizori): mép ở 2 góc nhấc lên, tắt dần lên nóc,
- hàng ngói úp tròn (marugawara) nổi khối thật trên lớp ngói lòng gợn sóng (hiragawara),
- đĩa đầu ngói ở mép (nokigawara) và bờ nóc (vật liệu trim, slot 1),
- ván diềm đứng dưới mép (kayaoi) + chỉ vàng, ngói quỷ (onigawara) ở đầu bờ nóc,
- đầu hồi có mắt cáo (kitsuregoshi) + viền vàng ván gió + gegyo (slot 2 = vàng),
- hiên karahafu (`build_karahafu`): mái cong lồi giữa, lõm 2 bên, mút vểnh, ván gió viền vàng,
- mái chóp 4 dốc (`build_hogyo_roof`) cho tháp và lầu chuông.
Không render; chỉ dựng lưới bmesh. Vật liệu: slot 0 ngói, slot 1 trim, slot 2 vàng (truyền vào hoặc tạo tạm).
"""

from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector


def _mats(mats):
    if mats is not None:
        return mats
    out = []
    for nm, rgb in (("jp_roof_tile", (0.10, 0.11, 0.12)), ("jp_roof_trim", (0.06, 0.06, 0.07))):
        m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
        out.append(m)
    return out


def _mats3(mats):
    """Như _mats nhưng bảo đảm có slot 2 (vàng) cho trang trí."""
    out = list(_mats(mats))
    if len(out) < 3:
        out.append(bpy.data.materials.get("jp_roof_gold") or bpy.data.materials.new("jp_roof_gold"))
    return out


def _rail(pts, v):
    """Điểm trên polyline theo tham số độ dài v ∈ [0, 1]."""
    pts = [Vector(p) for p in pts]
    if len(pts) == 2:
        return pts[0].lerp(pts[1], v)
    seg = [(a - b).length for a, b in zip(pts[1:], pts[:-1])]
    total = sum(seg)
    t = v * total
    for i, s in enumerate(seg):
        if t <= s or i == len(seg) - 1:
            return pts[i].lerp(pts[i + 1], min(1.0, t / max(s, 1e-9)))
        t -= s
    return pts[-1]


class Slope:
    """Hàm mặt mái S(u, v): u ngang (trái → phải), v dọc (mép → nóc)."""

    def __init__(self, left, right, sori, nokizori):
        self.left, self.right, self.sori, self.nokizori = left, right, sori, nokizori

    def point(self, u, v):
        p = _rail(self.left, v).lerp(_rail(self.right, v), u)
        c = abs(2.0 * u - 1.0)
        p.z += self.nokizori * (c ** 3) * (1.0 - v) ** 2
        p.z -= self.sori * math.sin(math.pi * v)
        return p

    def frame(self, u, v, h=1e-3):
        du = self.point(min(1, u + h), v) - self.point(max(0, u - h), v)
        dv = self.point(u, min(1, v + h)) - self.point(u, max(0, v - h))
        t_u, t_v = du.normalized(), dv.normalized()
        n = t_u.cross(t_v).normalized()
        if n.z < 0:
            n = -n
        return t_u, t_v, n


def build_tiled_slope(name, eave=None, ridge=None, left=None, right=None, tile_pitch=0.30, sori=0.25,
                      nokizori=0.5, rows=None, mats=None, ridge_cap=True, cap_h=0.32, fascia_h=0.0, scene=None):
    """Một mặt mái ngói. Cho `eave=[A,B]`, `ridge=[C,D]` (tứ giác) hoặc `left`/`right` là polyline mép→nóc.
    `fascia_h` > 0: ván diềm đứng dưới mép (slot 1) + chỉ vàng ở chân ván (slot 2 nếu có 3 vật liệu)."""
    if left is None:
        left, right = [eave[0], ridge[0]], [eave[1], ridge[1]]
    S = Slope(left, right, sori, nokizori)
    eave_len = (Vector(right[0]) - Vector(left[0])).length
    run = max((Vector(left[-1]) - Vector(left[0])).length, (Vector(right[-1]) - Vector(right[0])).length)
    n_cols = max(3, int(round(eave_len / tile_pitch)))
    n_rows = rows or 2 * max(4, int(round(run / 0.33)))  # 2 hàng lưới mỗi hàng ngói: mép dưới nhô (nấc chồng)
    r = tile_pitch * 0.30
    lip = r * 0.55
    bm = bmesh.new()
    tile_faces, trim_faces, gold_faces = [], [], []

    # lớp ngói lòng gợn sóng: 2 điểm u mỗi cột (đỉnh dưới ngói úp, đáy lòng máng)
    nu = n_cols * 2
    grid = []
    for j in range(n_rows + 1):
        v = j / n_rows
        row = []
        for i in range(nu + 1):
            u = i / nu
            p = S.point(u, v)
            _, _, n = S.frame(u, v)
            if i % 2 == 1:
                p = p - n * r * 0.45
            if j % 2 == 0:
                p = p + n * lip
            row.append(bm.verts.new(p))
        grid.append(row)
    for j in range(n_rows):
        for i in range(nu):
            tile_faces.append(bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]))

    # hàng ngói úp tròn trên mỗi đường cột chẵn + đĩa đầu ngói ở mép
    arc = [math.pi * k / 4 for k in range(5)]  # nửa ống 4 đoạn
    for c in range(n_cols + 1):
        u = c / n_cols
        rings = []
        for j in range(n_rows + 1):
            v = j / n_rows
            p = S.point(u, v)
            t_u, _, n = S.frame(u, v)
            if j % 2 == 0:
                p = p + n * lip
            rings.append([bm.verts.new(p + t_u * (math.cos(a) * r) + n * (math.sin(a) * r * 0.95)) for a in arc])
        for j in range(n_rows):
            for k in range(len(arc) - 1):
                tile_faces.append(bm.faces.new([rings[j][k], rings[j][k + 1], rings[j + 1][k + 1], rings[j + 1][k]]))
        trim_faces.append(bm.faces.new(list(reversed(rings[0]))))

    if ridge_cap:
        a, b = S.point(0.0, 1.0), S.point(1.0, 1.0)
        trim_faces += _beam(bm, a, b, cap_h, cap_h * 0.9)

    mats = _mats(mats)
    if fascia_h > 0.0:
        n_seg = max(4, n_cols)
        top, bot, gtop, gbot = [], [], [], []
        for i in range(n_seg + 1):
            u = i / n_seg
            p = S.point(u, 0.0)
            _, t_v, _ = S.frame(u, 0.0)
            out_dir = Vector((-t_v.x, -t_v.y, 0.0))
            out_dir = out_dir.normalized() if out_dir.length > 1e-6 else Vector((0, -1, 0))
            q = p + out_dir * (r * 0.4) - Vector((0, 0, r * 0.3))
            top.append(bm.verts.new(q))
            bot.append(bm.verts.new(q - Vector((0, 0, fascia_h))))
            gtop.append(bm.verts.new(q - Vector((0, 0, fascia_h - 0.01)) + out_dir * 0.02))
            gbot.append(bm.verts.new(q - Vector((0, 0, fascia_h + 0.07)) + out_dir * 0.02))
        for i in range(n_seg):
            trim_faces.append(bm.faces.new([top[i], top[i + 1], bot[i + 1], bot[i]]))
            gold_faces.append(bm.faces.new([gtop[i], gtop[i + 1], gbot[i + 1], gbot[i]]))

    for f in trim_faces:
        f.material_index = 1
    for f in gold_faces:
        f.material_index = 2 if len(mats) >= 3 else 1
    return _bm_object(bm, name, mats, scene, smooth=True)


def _bm_object(bm, name, mats, scene, smooth=False):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    (scene or bpy.context.scene).collection.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    ob.rotation_mode = "XYZ"
    return ob


def _beam(bm, a, b, w, h):
    """Dầm hộp từ a tới b (bờ nóc, bờ hồi), mặt trên ở z + h/2."""
    a, b = Vector(a), Vector(b)
    d = (b - a)
    if d.length < 1e-6:
        return []
    t = d.normalized()
    side = t.cross(Vector((0, 0, 1)))
    if side.length < 1e-6:
        side = Vector((1, 0, 0))
    side.normalize()
    up = side.cross(t).normalized()
    if up.z < 0:
        up = -up
    corners = [(-1, -0.2), (1, -0.2), (1, 1), (-1, 1)]
    ra = [bm.verts.new(a + side * (sx * w / 2) + up * (sy * h)) for sx, sy in corners]
    rb = [bm.verts.new(b + side * (sx * w / 2) + up * (sy * h)) for sx, sy in corners]
    fs = [bm.faces.new(list(reversed(ra))), bm.faces.new(rb)]
    for k in range(4):
        kn = (k + 1) % 4
        fs.append(bm.faces.new([ra[k], ra[kn], rb[kn], rb[k]]))
    return fs


def _onigawara(bm, at, facing, h):
    """Ngói quỷ ở đầu bờ nóc: tấm khiên dày, 2 sừng vểnh, lớp nổi giữa. `facing` = hướng ngang nhìn ra ngoài."""
    at = Vector(at)
    f = Vector((facing[0], facing[1], 0.0)).normalized()
    s = Vector((-f.y, f.x, 0.0))
    up = Vector((0, 0, 1))
    w = h * 0.5
    outline = [(-w * 0.85, 0.0), (w * 0.85, 0.0), (w, h * 0.55), (w * 1.15, h * 1.0), (w * 0.55, h * 0.8),
               (0.0, h * 0.92), (-w * 0.55, h * 0.8), (-w * 1.15, h * 1.0), (-w, h * 0.55)]
    th = h * 0.32
    fs = []
    for depth, scale in ((0.0, 1.0), (th * 0.8, 0.7)):
        lift = (1 - scale) * h * 0.15
        front = [bm.verts.new(at + f * (depth + th * 0.5) + s * (x * scale) + up * (z * scale + lift)) for x, z in outline]
        back = [bm.verts.new(at + f * (depth - th * 0.5) + s * (x * scale) + up * (z * scale + lift)) for x, z in outline]
        fs.append(bm.faces.new(front))
        fs.append(bm.faces.new(list(reversed(back))))
        for k in range(len(outline)):
            kn = (k + 1) % len(outline)
            fs.append(bm.faces.new([front[k], back[k], back[kn], front[kn]]))
    return fs


def _gable_lattice(bm, x, yb, zb, ridge_z, sgn, step=0.26, bar=0.055):
    """Mắt cáo đầu hồi (kitsuregoshi) trong tam giác (x, ±yb, zb)–(x, 0, ridge_z), nhô ra ngoài theo sgn."""
    fs = []
    H = ridge_z - zb
    xo = x + sgn * 0.07
    n_y = max(2, int(yb / step))
    for k in range(-n_y + 1, n_y):
        y = k * step
        ztop = zb + H * (1.0 - abs(y) / yb) - 0.12
        if ztop - zb > 0.25:
            fs += _beam(bm, (xo, y, zb + 0.08), (xo, y, ztop), bar, bar)
    z = zb + step
    while z < ridge_z - 0.3:
        half = yb * (1.0 - (z - zb) / H) - 0.12
        if half > 0.2:
            fs += _beam(bm, (xo, -half, z), (xo, half, z), bar, bar)
        z += step
    return fs


def build_irimoya_roof(name, width, depth, eave_z, ridge_z, overhang=1.2, gable_frac=0.62, break_frac=0.55,
                       tile_pitch=0.32, sori_frac=0.07, nokizori=0.7, mats=None, scene=None, fascia_h=0.38,
                       onigawara_h=0.0, lattice=True, gables=(-1, 1)):
    """Mái irimoya đóng kín: 2 mái dài (hướng ±Y) liền tới nóc, 2 mái hông thấp (±X) + đầu hồi tam giác đứng.
    Đáy mép tại z = eave_z, tâm (0, 0); nóc chạy dọc X. Trả về 1 object đã join (slot 0 ngói, 1 trim, 2 vàng).
    Trang trí: ván diềm `fascia_h`, onigawara cao `onigawara_h` (0 = bỏ), mắt cáo + viền vàng ở các hồi `gables`."""
    mats = _mats3(mats)
    xe, ye = width / 2 + overhang, depth / 2 + overhang
    xr = xe * gable_frac                      # nửa chiều dài nóc = vị trí đầu hồi
    zb = eave_z + (ridge_z - eave_z) * break_frac
    yb = ye * (1.0 - break_frac)              # mái dài tại cao độ gãy
    H = ridge_z - eave_z
    sori = H * sori_frac
    parts = []
    for sgn in (-1, 1):                       # mái dài trước (−Y) / sau (+Y)
        left = [(-xe, sgn * ye, eave_z), (-xr, sgn * yb, zb), (-xr, 0.0, ridge_z)]
        right = [(xe, sgn * ye, eave_z), (xr, sgn * yb, zb), (xr, 0.0, ridge_z)]
        if sgn > 0:
            left, right = right, left
        parts.append(build_tiled_slope(f"{name}_long_{sgn:+d}", left=left, right=right, tile_pitch=tile_pitch,
                                       sori=sori, nokizori=nokizori, mats=mats, ridge_cap=(sgn < 0),
                                       fascia_h=fascia_h, scene=scene))
    for sgn in (-1, 1):                       # mái hông thấp (±X)
        left = [(sgn * xe, ye * sgn, eave_z), (sgn * xr, yb * sgn, zb)]
        right = [(sgn * xe, -ye * sgn, eave_z), (sgn * xr, -yb * sgn, zb)]
        parts.append(build_tiled_slope(f"{name}_hip_{sgn:+d}", left=left, right=right, tile_pitch=tile_pitch,
                                       sori=sori * 0.6, nokizori=nokizori, mats=mats, ridge_cap=False,
                                       fascia_h=fascia_h, scene=scene))
    # đầu hồi tam giác đứng (tsuma) + ván gió + bờ hồi + mắt cáo, viền vàng, onigawara
    bm = bmesh.new()
    trim, gold = [], []
    for sgn in (-1, 1):
        x = sgn * xr
        a, b, c = Vector((x, -yb, zb)), Vector((x, yb, zb)), Vector((x, 0, ridge_z))
        tri = bm.faces.new([bm.verts.new(a), bm.verts.new(b), bm.verts.new(c)])
        trim.append(tri)
        deco = lattice and sgn in gables
        for p, q in ((a, c), (b, c)):
            trim += _beam(bm, p + Vector((sgn * 0.05, 0, 0.05)), q + Vector((sgn * 0.05, 0, 0.12)), 0.28, 0.30)
            if deco:                          # viền vàng ván gió (hafu)
                gold += _beam(bm, p + Vector((sgn * 0.20, 0, -0.06)), q + Vector((sgn * 0.20, 0, 0.0)), 0.05, 0.08)
        if deco:
            gold += _gable_lattice(bm, x, yb, zb, ridge_z, sgn)
            gold += _onigawara(bm, (x + sgn * 0.14, 0, ridge_z - 0.75), (sgn, 0), 0.5)   # gegyo dưới đỉnh hồi
        if onigawara_h > 0:
            trim += _onigawara(bm, (x + sgn * 0.1, 0, ridge_z + 0.05), (sgn, 0), onigawara_h)
    for sx in (-1, 1):                        # 4 bờ xuôi theo đường hông (kudarimune)
        for sy in (-1, 1):
            lo = Vector((sx * xe * 0.98, sy * ye * 0.98, eave_z + nokizori * 0.85))
            trim += _beam(bm, lo, (sx * xr, sy * yb, zb - sori * 0.4), 0.30, 0.30)
            if onigawara_h > 0:
                trim += _onigawara(bm, lo + Vector((0, 0, 0.1)), (sx, sy), onigawara_h * 0.55)
    for f in trim:
        f.material_index = 1
    for f in gold:
        f.material_index = 2
    parts.append(_bm_object(bm, f"{name}_trim", mats, scene))
    return _join(parts, name)


def karahafu_profile(s, rise, tip=0.15, s_min=0.82):
    """Biên dạng karahafu theo s = |x| / nửa rộng: chuông lồi ở giữa (g(0) = 1), đáy ở s_min, mút vểnh tip·rise."""
    s = min(1.0, abs(s))
    if s <= s_min:
        return rise * (1.0 + math.cos(math.pi * s / s_min)) / 2.0
    return rise * tip * ((s - s_min) / (1.0 - s_min)) ** 2


def build_karahafu(name, width, depth, eave_z, crest_z, overhang=0.3, tile_pitch=0.26, mats=None, board_h=0.34,
                   scene=None, samples=14):
    """Mái hiên karahafu: mặt chính quay −Y, tâm (0, 0), mép thấp nhất tại eave_z, đỉnh vòm crest_z.
    Mặt cắt ngang (theo X) là biên dạng `karahafu_profile`, kéo dài theo Y từ mép trước tới y = +depth/2."""
    mats = _mats3(mats)
    hw = width / 2 + overhang
    rise = crest_z - eave_z
    y0, y1 = -depth / 2 - overhang, depth / 2
    parts = []
    for sgn in (-1, 1):
        def rail(y):
            return [(sgn * hw * (1 - k / samples), y, eave_z + karahafu_profile(1 - k / samples, rise))
                    for k in range(samples + 1)]
        left, right = rail(y0), rail(y1)
        if sgn > 0:
            left, right = right, left
        parts.append(build_tiled_slope(f"{name}_half_{sgn:+d}", left=left, right=right, tile_pitch=tile_pitch,
                                       sori=0.0, nokizori=0.0, mats=mats, ridge_cap=(sgn < 0), cap_h=0.26,
                                       scene=scene))
    # ván gió cong (hafu) mặt trước + chỉ vàng trên/dưới + gegyo vàng dưới đỉnh vòm
    bm = bmesh.new()
    trim, gold = [], []
    n = samples * 4
    yb = y0 - 0.06
    top, bot = [], []
    for i in range(n + 1):
        x = -hw + 2 * hw * i / n
        z = eave_z + karahafu_profile(x / hw, rise) + 0.14
        top.append((x, z))
        bot.append((x, z - board_h))
    fr = [bm.verts.new((x, yb - 0.06, z)) for x, z in top]
    fb = [bm.verts.new((x, yb - 0.06, z)) for x, z in bot]
    br = [bm.verts.new((x, yb + 0.06, z)) for x, z in top]
    bb_ = [bm.verts.new((x, yb + 0.06, z)) for x, z in bot]
    for i in range(n):
        trim.append(bm.faces.new([fr[i], fr[i + 1], fb[i + 1], fb[i]]))
        trim.append(bm.faces.new([br[i + 1], br[i], bb_[i], bb_[i + 1]]))
        trim.append(bm.faces.new([fr[i + 1], fr[i], br[i], br[i + 1]]))
        trim.append(bm.faces.new([fb[i], fb[i + 1], bb_[i + 1], bb_[i]]))
    for zoff_hi, zoff_lo in ((0.04, -0.03), (-board_h + 0.05, -board_h - 0.03)):   # chỉ vàng trên + dưới
        gh = [bm.verts.new((x, yb - 0.08, z + zoff_hi)) for x, z in top]
        gl = [bm.verts.new((x, yb - 0.08, z + zoff_lo)) for x, z in top]
        for i in range(n):
            gold.append(bm.faces.new([gh[i], gh[i + 1], gl[i + 1], gl[i]]))
    gold += _onigawara(bm, (0, yb - 0.1, eave_z + rise - board_h - 0.35), (0, -1), 0.45)   # gegyo
    trim += _onigawara(bm, (0, y0 + 0.2, crest_z + 0.18), (0, -1), 0.55)                 # onigawara đỉnh vòm
    for f in trim:
        f.material_index = 1
    for f in gold:
        f.material_index = 2
    parts.append(_bm_object(bm, f"{name}_board", mats, scene))
    return _join(parts, name)


def build_hogyo_roof(name, width, eave_z, apex_z, overhang=0.9, tile_pitch=0.30, sori_frac=0.06, nokizori=0.5,
                     mats=None, fascia_h=0.30, scene=None):
    """Mái chóp 4 dốc (hōgyō) vuông cạnh `width` (chưa tính vươn), tâm (0, 0); dùng cho tầng tháp, lầu chuông."""
    mats = _mats3(mats)
    e = width / 2 + overhang
    t = 0.18                                  # nửa cạnh đỉnh chóp (để ngói không suy biến)
    corners = [(-e, -e), (e, -e), (e, e), (-e, e)]
    tops = [(-t, -t), (t, -t), (t, t), (-t, t)]
    sori = (apex_z - eave_z) * sori_frac
    parts = []
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        ta, tb = tops[k], tops[(k + 1) % 4]
        parts.append(build_tiled_slope(f"{name}_s{k}", left=[(a[0], a[1], eave_z), (ta[0], ta[1], apex_z)],
                                       right=[(b[0], b[1], eave_z), (tb[0], tb[1], apex_z)], tile_pitch=tile_pitch,
                                       sori=sori, nokizori=nokizori, mats=mats, ridge_cap=False,
                                       fascia_h=fascia_h, scene=scene))
    bm = bmesh.new()
    trim = []
    for k in range(4):                        # 4 bờ góc
        a, ta = corners[k], tops[k]
        trim += _beam(bm, (a[0] * 0.98, a[1] * 0.98, eave_z + nokizori * 0.85), (ta[0], ta[1], apex_z), 0.22, 0.24)
    for f in trim:
        f.material_index = 1
    parts.append(_bm_object(bm, f"{name}_hips", mats, scene))
    return _join(parts, name)


def _join(objs, name):
    ctx = bpy.context
    for o in ctx.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    ctx.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = ctx.view_layer.objects.active
    ob.name = ob.data.name = name
    ob.rotation_mode = "XYZ"
    return ob
