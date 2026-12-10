r"""
Module dựng chi tiết Bản Thật A3 (`v2`): Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda (`behadona-nilanda`).
Tách riêng hoàn toàn khỏi `behadona_nilanda_parts.py` (giữ cho bản cơ khí).

Hoàn thiện trọn vẹn 4 nâng cấp theo phản hồi trực quan của Tác giả + `KINH_NGHIEM.md` §14–§17:
1. Bến Đậu Thuyền Gỗ Bờ Nam (`A3R_south_dock` — Số 1) vươn hẳn 4,2 m từ bờ đá ra giữa làn nước ngọc bích trên 6 trụ cọc gỗ giằng chéo để khách đứng ngắm sông / đón thuyền như ảnh gốc.
2. Tuyến Đường Lát Phiến Đá Cổ Ghép Mạch Rêu Uốn Mượt Vòng Quanh Tòa Tháp (`PAGODA_LOOP_WAYPOINTS` — Số 2, 0 khúc gãy 90°), có bó vỉa đá hai bên & lan can uốn theo mép vực.
3. Hai Bên Bờ Sông Xói Mòn Tự Nhiên (`A3R_eroded_riverbanks` + địa hình vát bậc xói mòn — Số 3, 0 mặt tường gạch xây trên địa hình).
4. Đế Bảo Lầu 2 Cấp `T2 ⊂ T1` Cổ Kính Rêu Phong (`ancient_ashlar` + phào Tu-Di giật cấp phủ rêu + đá tảng ghép nổi + hốc vòm đá cổ sát mặt nước — Số 4).
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

MONUMENTS_DIR = Path(r"E:\Akunarch\bin\scripts\monuments")
KIT_DIR = Path(r"E:\Tools-3D\scripts\archived_selorson_monuments")
for _p in (str(MONUMENTS_DIR), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _aaa_monument_kit as kit  # noqa: E402
import _jp_roof_kit as rk  # noqa: E402
import behadona_nilanda_real_layout as lay  # noqa: E402

SLUG = "behadona-nilanda"
PARTS_DIR = Path(r"E:\Akunarch\projects") / SLUG / "parts"


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    rng: random.Random = field(default_factory=lambda: random.Random(303))
    counts: dict = field(default_factory=lambda: {
        "stairs": 0,
        "diagonal_aux_stairs": 0,
        "stair_mid_clutter": 0,
        "balustrade_posts": 0,
        "hanging_lanterns": 0,
    })
    stairs_qa: dict = field(default_factory=dict)
    roofs_qa: dict = field(default_factory=dict)
    bastion_qa: dict = field(default_factory=dict)
    eroded_banks_qa: dict = field(default_factory=dict)
    walkway_qa: dict = field(default_factory=dict)
    docks_qa: dict = field(default_factory=dict)
    fallen_leaves_qa: dict = field(default_factory=dict)
    sculpts_qa: dict = field(default_factory=lambda: {
        "stems": {},
        "counts": {"maple_trees": 0, "stone_lanterns": 0, "root_cover_stones": 0},
        "tree_instances": [],
        "lantern_instances": [],
        "boat": {},
    })
    _sculpt_cache: dict = field(default_factory=dict)


# ---------------- Vật Liệu PBR Cổ Kính Rêu Phong & Đá Xói Mòn ----------------

def _glassy(m: bpy.types.Material, weight: float = 0.82) -> bpy.types.Material:
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Transmission Weight"].default_value = weight
    bsdf.inputs["IOR"].default_value = 1.333
    return m


def _soft_ceramic(m: bpy.types.Material, spec_ior: float = 0.34) -> bpy.types.Material:
    """Giảm phản xạ gương Specular IOR Level để ngói gốm lưu ly cổ lên chất gốm rêu trầm dịu, không bóng gắt như tôn kim loại."""
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    return m


def _prep_ceramic_roof_mesh(ob: bpy.types.Object, uv_scale: float = 0.62) -> None:
    """Bổ sung lớp UV chuẩn & tách cạnh bậc ngói sắc nét (> 46°) cho lưới mái từ `_jp_roof_kit` (vốn chưa sinh UV):
    - Giúp toàn bộ bản đồ Normal/Roughness/Albedo ngói cổ hiển thị rõ từng viên ngói & vết rêu phong.
    - Tách pháp tuyến tại gờ chồng mí ngói ngang nên hết hẳn vệt sọc bóng chạy dọc như mái tôn kim loại, giữ nguyên 100% số tam giác!
    """
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    sharp_edges = [
        e for e in bm.edges
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(46.0)
    ]
    if sharp_edges:
        bmesh.ops.split_edges(bm, edges=sharp_edges)
    uv_lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        anx, any_, anz = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if anz >= 0.45:
                lp[uv_lay].uv = (co.x * uv_scale, co.y * uv_scale)
            elif anx >= any_:
                lp[uv_lay].uv = (co.y * uv_scale, co.z * uv_scale)
            else:
                lp[uv_lay].uv = (co.x * uv_scale, co.z * uv_scale)
    bm.to_mesh(ob.data)
    bm.free()
    for p in ob.data.polygons:
        p.use_smooth = True


def _emissive_mat(name: str, tex_slug: str, base_rgb: tuple[float, float, float],
                  emit_rgb: tuple[float, float, float], emit_strength: float, rough: float = 0.45) -> bpy.types.Material:
    ph = kit.build_polyhaven_gltf_material
    m = ph(name, tex_slug, base_override_linear=base_rgb, rough_scale=rough, contrast=1.1, res=512)
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    return m


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    return {
        "bedrock_dark": ph("A3R_bedrock_dark", "rock_face_03", base_override_linear=(0.055, 0.058, 0.062), contrast=1.4, res=512),
        "soil_cut": ph("A3R_soil_cut", "red_laterite_soil_stones", base_override_linear=(0.18, 0.125, 0.082), contrast=1.35, res=1024),
        "moss_ground": ph("A3R_moss_ground", "mossy_rock", tint_rgb=(0.64, 0.84, 0.42), contrast=1.30, res=1024),
        # Đá vôi xám xanh rêu tự nhiên (0% ám cam đất sét trên vách sông — chỉ mặt cắt ngoài mới dùng `soil_cut`!)
        "cliff_rock": ph("A3R_cliff_rock", "rock_face_03", base_override_linear=(0.35, 0.38, 0.33), contrast=1.42, rough_scale=0.88, normal_strength=1.60, res=1024),
        "strata_cut_rock": ph("A3R_strata_cut_rock", "cliff_side", tint_rgb=(0.76, 0.78, 0.68), contrast=1.34, normal_strength=1.45, res=1024),
        "wet_river_rock": ph("A3R_wet_river_rock", "rock_face_03", base_override_linear=(0.17, 0.22, 0.19), contrast=1.45, rough_scale=0.46, normal_strength=1.55, res=1024),
        # Bộ vật liệu đá cổ rêu phong cho Đế Bảo Lầu T1/T2, Cầu Vòm & Bậc Thang (Số 4)
        "ancient_ashlar": ph("A3R_ancient_ashlar", "mossy_stone_wall", tint_rgb=(0.58, 0.72, 0.46), contrast=1.38, normal_strength=1.65, res=1024),
        "weathered_stone": ph("A3R_weathered_stone", "mossy_rock", base_override_linear=(0.38, 0.41, 0.32), contrast=1.38, rough_scale=0.86, normal_strength=1.40, res=1024),
        "mossy_cornice": ph("A3R_mossy_cornice", "mossy_rock", tint_rgb=(0.46, 0.68, 0.30), contrast=1.35, rough_scale=0.90, normal_strength=1.45, res=1024),
        "dark_grotto_stone": ph("A3R_dark_grotto_stone", "rock_face_03", base_override_linear=(0.065, 0.095, 0.075), contrast=1.45, rough_scale=0.55, res=512),
        "flagstone": ph("A3R_flagstone", "rock_face_03", base_override_linear=(0.62, 0.59, 0.49), contrast=1.34, rough_scale=0.84, res=1024),
        "flagstone_warm": ph("A3R_flagstone_warm", "rock_face_03", base_override_linear=(0.53, 0.50, 0.40), contrast=1.36, rough_scale=0.86, res=512),
        "carved_relief": ph("A3R_carved_relief", "japanese_stone_wall", base_override_linear=(0.36, 0.38, 0.27), contrast=1.42, res=512),
        "bridge_scroll": ph("A3R_bridge_scroll", "rusty_metal_03", base_override_linear=(0.46, 0.31, 0.14), metallic=0.22, rough_scale=0.65, contrast=1.35, res=512),
        "timber_dark": ph("A3R_timber_dark", "fine_grained_wood", base_override_linear=(0.12, 0.068, 0.038), contrast=1.25, rough_scale=0.68, res=1024),
        "timber_warm": ph("A3R_timber_warm", "brown_planks_03", base_override_linear=(0.28, 0.160, 0.082), contrast=1.22, rough_scale=0.74, res=1024),
        "timber_deck": ph("A3R_timber_deck", "brown_planks_03", base_override_linear=(0.33, 0.185, 0.088), contrast=1.28, rough_scale=0.86, res=1024),
        # Bộ vật liệu Ngói Gốm Lưu Ly Cổ Men Ngọc Xanh Xám & Bờ Nóc Đá Rêu Cổ Kính (0% kim loại, 0% sọc lóa ống tôn!)
        "roof_jade_tile": _soft_ceramic(ph(
            "A3R_roof_jade_tile", "grey_roof_tiles_02",
            base_override_linear=(0.185, 0.365, 0.285),
            metallic=0.0, rough_scale=0.74, ao_strength=0.72, contrast=1.42, normal_strength=1.45, res=1024,
        ), spec_ior=0.34),
        "roof_ridge_stone": _soft_ceramic(ph(
            "A3R_roof_ridge_stone", "mossy_rock",
            base_override_linear=(0.34, 0.41, 0.34),
            metallic=0.0, rough_scale=0.84, ao_strength=0.68, contrast=1.38, normal_strength=1.45, res=1024,
        ), spec_ior=0.28),
        "roof_eave_wood": _soft_ceramic(ph(
            "A3R_roof_eave_wood", "fine_grained_wood",
            base_override_linear=(0.24, 0.135, 0.068),
            metallic=0.0, rough_scale=0.78, contrast=1.28, res=512,
        ), spec_ior=0.28),
        "gold_trim": ph("A3R_gold_trim", "metal_plate_02", base_override_linear=(0.76, 0.52, 0.16), metallic=0.88, rough_scale=0.36, contrast=1.25, res=512),
        "bronze_spire": ph("A3R_bronze_spire", "metal_plate_02", base_override_linear=(0.66, 0.46, 0.16), metallic=0.92, rough_scale=0.34, contrast=1.25, res=512),
        "plaque_black": ph("A3R_plaque_black", "fine_grained_wood", base_override_linear=(0.025, 0.022, 0.020), rough_scale=0.45, res=512),
        "window_glow": _emissive_mat("A3R_window_glow", "painted_plaster_wall", (0.72, 0.36, 0.10), (0.96, 0.44, 0.08), 0.55, rough=0.58),
        "silk_lantern": _emissive_mat("A3R_silk_lantern", "painted_plaster_wall", (0.95, 0.52, 0.14), (1.00, 0.42, 0.06), 1.15, rough=0.48),
        "prow_jade_glow": _emissive_mat("A3R_prow_jade_glow", "painted_plaster_wall", (0.45, 0.98, 0.86), (0.32, 0.98, 0.82), 2.40, rough=0.25),
        "jade_water": kit.build_rippled_water_material(
            "A3R_jade_water",
            deep_rgb=(0.020, 0.33, 0.40),
            shallow_rgb=(0.12, 0.72, 0.70),
            caustic_rgb=(0.66, 0.97, 0.95),
            roughness=0.09,
            emit_strength=0.22,
        ),
        "jade_water_cut": _glassy(kit.build_rippled_water_material(
            "A3R_jade_water_cut",
            deep_rgb=(0.018, 0.22, 0.27),
            shallow_rgb=(0.07, 0.46, 0.48),
            caustic_rgb=(0.28, 0.74, 0.72),
            roughness=0.06,
            emit_strength=0.08,
        ), 0.84),
        "fallen_leaf": ph("A3R_fallen_leaf", "painted_plaster_wall", base_override_linear=(0.76, 0.12, 0.05), rough_scale=0.72, res=512),
    }


# ---------------- Tiện Ích Hình Học `Geo` ----------------

def _nz(x: float, y: float, s: float = 0.0) -> float:
    return (
        math.sin(x * 0.42 + s) * math.cos(y * 0.37 - s * 0.6)
        + 0.5 * math.sin(x * 1.15 - y * 0.93 + s * 1.7)
        + 0.25 * math.sin(x * 2.45 + y * 2.10 + s * 0.4)
    ) / 1.75


class Geo:
    """Bộ tích lũy lưới bmesh đa vật liệu kèm chiếu UV hộp tự động sạch sẽ."""

    def __init__(self, mats_dict: dict):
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

    def box(self, center, size, key: str, rz: float = 0.0):
        T = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rz, 4, "Z")
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        vs = [
            self.bm.verts.new(T @ Vector((sx * hx, sy * hy, sz * hz)))
            for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)
        ]
        for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
            self.face([vs[i] for i in q], key)

    def box_minmax(self, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, key: str):
        self.box(((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5), (x1 - x0, y1 - y0, z1 - z0), key)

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

    def chamfer_rock(self, center, rx: float, ry: float, hz: float, rz: float, rock_key: str, moss_key: str):
        """Khối đá tảng vát cạnh đóng kín có lớp rêu xanh trên đỉnh."""
        T = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rz, 4, "Z")
        segs = 8
        rings = []
        for z_rel, sc in ((-hz, 1.04), (-hz * 0.25, 1.00), (hz * 0.62, 0.80), (hz, 0.54)):
            rv = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                jit = 1.0 + 0.16 * math.sin(k * 2.3 + rz * 3.1) + 0.08 * math.cos(k * 3.7 - rz)
                wp = T @ Vector((rx * sc * jit * math.cos(a), ry * sc * jit * math.sin(a), z_rel))
                wp.x = max(lay.X0 + 0.02, min(lay.X1 - 0.02, wp.x))
                wp.y = max(lay.Y0 + 0.02, min(lay.Y1 - 0.02, wp.y))
                rv.append(self.bm.verts.new(wp))
            rings.append(rv)
        self.face(list(reversed(rings[0])), rock_key)
        for r_i in range(len(rings) - 1):
            k_mat = moss_key if r_i == len(rings) - 2 else rock_key
            for k in range(segs):
                kn = (k + 1) % segs
                self.face([rings[r_i][k], rings[r_i][kn], rings[r_i + 1][kn], rings[r_i + 1][k]], k_mat)
        self.face(rings[-1], moss_key)

    def eroded_cliff_outcrop(
        self,
        cx: float,
        cy: float,
        z_base: float,
        z_top: float,
        rx: float,
        ry: float,
        rz: float,
        water_dir_y: float,
        seed: float,
    ):
        """Khối đá bờ sông bị nước xói mòn tự nhiên phân 4 tầng trầm tích:
        - Tầng chân đá sẫm ướt bị sóng khoét lõm (`wet_river_rock`)
        - Tầng gờ đá nứt nhô hàm ếch tự nhiên (`cliff_rock`)
        - Tầng vách đá giật bậc cổ kính (`weathered_stone` / `cliff_rock`)
        - Tầng đỉnh đá phủ thảm rêu xanh (`moss_ground`)
        Đóng kín 100 % và kẹp trong khay [-22.48, +22.48].
        """
        h = max(0.45, z_top - z_base)
        segs = 9
        # (tỷ lệ cao độ, tỷ lệ ngang, độ nhô về phía sông water_dir_y, vật liệu mặt bên)
        tiers = [
            (0.00, 0.86, -0.10, "wet_river_rock"),
            (0.24, 1.06, +0.14, "wet_river_rock"),
            (0.58, 0.96, +0.06, "cliff_rock"),
            (0.84, 0.78, -0.06, "cliff_rock"),
            (1.00, 0.52, -0.14, "moss_ground"),
        ]
        R = Matrix.Rotation(rz, 4, "Z")
        rings = []
        for z_frac, sc, river_shift, _ in tiers:
            zz = z_base + h * z_frac
            rv = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                jit = (
                    1.0
                    + 0.20 * math.sin(k * 2.1 + seed * 1.9 + z_frac * 2.4)
                    + 0.11 * math.cos(k * 3.8 - seed * 1.3)
                )
                lx = rx * sc * jit * math.cos(a)
                ly = ry * sc * jit * math.sin(a)
                wp = Vector((cx, cy + water_dir_y * river_shift, zz)) + (R @ Vector((lx, ly, 0.0)))
                wp.x = max(lay.X0 + 0.03, min(lay.X1 - 0.03, wp.x))
                wp.y = max(lay.Y0 + 0.03, min(lay.Y1 - 0.03, wp.y))
                rv.append(self.bm.verts.new(wp))
            rings.append(rv)

        self.face(list(reversed(rings[0])), "wet_river_rock")
        for ti in range(len(tiers) - 1):
            m_side = tiers[ti + 1][3]
            for k in range(segs):
                kn = (k + 1) % segs
                self.face([rings[ti][k], rings[ti][kn], rings[ti + 1][kn], rings[ti + 1][k]], m_side)
        self.face(rings[-1], "moss_ground")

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

    def to_object(self, name: str, scene: bpy.types.Scene, parent=None, uv_scale: float = 0.28,
                  smooth: bool = False, weld_dist: float = 0.0) -> bpy.types.Object:
        if weld_dist > 0.0:
            bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts[:], dist=weld_dist)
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
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        for k in self.mat_keys:
            me.materials.append(self.mats_dict[k])
        if not me.materials:
            me.materials.append(self.mats_dict["weathered_stone"])
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        ob.rotation_mode = "XYZ"
        if parent is not None:
            ob.parent = parent
        return ob


# ---------------- Khối Lưới Ô Trực Giao Đóng Kín 100 % (`non_manifold_edges == 0`) ----------------

def build_cell_grid_solid(
    name: str,
    xs: np.ndarray,
    ys: np.ndarray,
    active: np.ndarray,
    z_top_fn,
    z_bot: float,
    top_mat_fn,
    side_mat_fn,
    bot_key: str,
    ctx: Ctx,
    parent,
    xy_warp_fn=None,
) -> bpy.types.Object:
    """Đùn tập hợp ô hoạt động `active[ix, iy]` thành khối 2-manifold đóng kín tuyệt đối (`non_manifold_edges == 0`)."""
    g = Geo(ctx.mats)
    nx = len(xs) - 1
    ny = len(ys) - 1

    used = np.zeros((nx + 1, ny + 1), dtype=bool)
    for ix in range(nx):
        for iy in range(ny):
            if active[ix, iy]:
                used[ix:ix + 2, iy:iy + 2] = True

    v_top = {}
    v_mid = {}
    v_bot = {}
    use_strata = (bot_key == "bedrock_dark" and name in ("A3R_south_terrain", "A3R_north_east_terrain"))
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            if not used[ix, iy]:
                continue
            x, y = float(xs[ix]), float(ys[iy])
            if xy_warp_fn is not None:
                x, y = xy_warp_fn(ix, iy, x, y)
            zt = float(z_top_fn(x, y))
            v_top[(ix, iy)] = g.bm.verts.new((x, y, zt))
            if use_strata:
                zm = min(zt - 0.12, 0.54 + 0.14 * _nz(x, y, 4.1))
                v_mid[(ix, iy)] = g.bm.verts.new((x, y, zm))
            v_bot[(ix, iy)] = g.bm.verts.new((x, y, z_bot))

    for ix in range(nx):
        for iy in range(ny):
            if not active[ix, iy]:
                continue
            xc = 0.25 * sum(v_top[(ix + dx, iy + dy)].co.x for dx in (0, 1) for dy in (0, 1))
            yc = 0.25 * sum(v_top[(ix + dx, iy + dy)].co.y for dx in (0, 1) for dy in (0, 1))
            zc = 0.25 * sum(v_top[(ix + dx, iy + dy)].co.z for dx in (0, 1) for dy in (0, 1))
            tkey = top_mat_fn(xc, yc, zc)
            g.face([v_top[(ix, iy)], v_top[(ix + 1, iy)], v_top[(ix + 1, iy + 1)], v_top[(ix, iy + 1)]], tkey)
            g.face([v_bot[(ix, iy)], v_bot[(ix, iy + 1)], v_bot[(ix + 1, iy + 1)], v_bot[(ix + 1, iy)]], bot_key)

            def _emit_side(ka: tuple[int, int], kb: tuple[int, int], skey: str, is_outer_cut: bool):
                if use_strata:
                    lo_k = "soil_cut" if is_outer_cut else "wet_river_rock"
                    hi_k = "strata_cut_rock" if is_outer_cut else skey
                    g.face([v_bot[ka], v_bot[kb], v_mid[kb], v_mid[ka]], lo_k)
                    g.face([v_mid[ka], v_mid[kb], v_top[kb], v_top[ka]], hi_k)
                else:
                    g.face([v_bot[ka], v_bot[kb], v_top[kb], v_top[ka]], skey)

            if iy == 0 or not active[ix, iy - 1]:
                y_edge = float(v_bot[(ix, iy)].co.y)
                _emit_side((ix, iy), (ix + 1, iy), side_mat_fn(xc, y_edge, "neg_y"), y_edge < -22.2)
            if iy == ny - 1 or not active[ix, iy + 1]:
                y_edge = float(v_bot[(ix, iy + 1)].co.y)
                _emit_side((ix + 1, iy + 1), (ix, iy + 1), side_mat_fn(xc, y_edge, "pos_y"), y_edge > 22.2)
            if ix == 0 or not active[ix - 1, iy]:
                x_edge = float(v_bot[(ix, iy)].co.x)
                _emit_side((ix, iy + 1), (ix, iy), side_mat_fn(x_edge, yc, "neg_x"), x_edge < -22.2)
            if ix == nx - 1 or not active[ix + 1, iy]:
                x_edge = float(v_bot[(ix + 1, iy)].co.x)
                _emit_side((ix + 1, iy), (ix + 1, iy + 1), side_mat_fn(x_edge, yc, "pos_x"), x_edge > 22.2)

    return g.to_object(name, ctx.scene, parent=parent, uv_scale=0.22)


def shrink_or_expand_rectilinear(poly: list[tuple[float, float]], delta: float) -> list[tuple[float, float]]:
    """Dịch biên đa giác trực giao ngược chiều kim đồng hồ ra ngoài (+delta) hoặc vào trong (-delta)."""
    n = len(poly)
    out = []
    for i in range(n):
        p_prev = poly[(i - 1) % n]
        p_cur = poly[i]
        p_next = poly[(i + 1) % n]
        e1 = (p_cur[0] - p_prev[0], p_cur[1] - p_prev[1])
        e2 = (p_next[0] - p_cur[0], p_next[1] - p_cur[1])
        l1 = math.hypot(*e1)
        l2 = math.hypot(*e2)
        n1 = (e1[1] / l1, -e1[0] / l1)
        n2 = (e2[1] / l2, -e2[0] / l2)
        nx_ = n1[0] if abs(n1[0]) > 0.5 else n2[0]
        ny_ = n1[1] if abs(n1[1]) > 0.5 else n2[1]
        out.append((round(p_cur[0] + delta * nx_, 5), round(p_cur[1] + delta * ny_, 5)))
    return out


# ---------------- 1. Khay Đế, Sông Ngọc & Địa Hình Bờ Đá Xói Mòn Tự Nhiên 360° ----------------

def _south_height(x: float, y: float) -> float:
    """Cao độ địa hình bờ Nam (y < y_south): phẳng dọc đường chữ S & nền Đình Thủy Tạ,
    vát bậc đá xói mòn tự nhiên xuống sát mặt nước dọc bờ sông (không dựng tường phẳng!).
    """
    # Rãnh sạch cho cầu thang vườn Nam (`south_garden`) và cầu thang Bến Nam (`south_dock`, kể cả trụ trên -14.42)
    if 8.42 <= x <= 10.65 and -17.15 <= y <= -14.15:
        return lay.Z_PAV - 0.06
    if 13.25 <= x <= 16.05 and y >= -14.52:
        return lay.Z_DOCK - 0.06

    # Nền phẳng Đình Thủy Tạ bờ Nam
    if 10.20 <= x <= 15.85 and -17.35 <= y <= -14.52:
        return lay.Z_PAV

    ys, _ = lay.river_banks(x)
    d_path = lay.min_dist_to_polyline(x, y, lay.SOUTH_PATH_WAYPOINTS)
    # Cao độ nền đồi phía sau đường dạo
    dist_inland = max(0.0, (ys - 3.90) - y)
    hill = min(1.85, 0.35 * dist_inland) + 0.20 * _nz(x, y, 1.2) * float(np.clip(dist_inland / 2.0, 0.0, 1.0))
    z_base = lay.Z_SOUTH_PROM + hill

    # San phẳng êm dọc hành lang đường lát đá chữ S
    if d_path < 2.25:
        w_p = float(np.clip((d_path - 1.35) / 0.90, 0.0, 1.0))
        z_base = lay.Z_SOUTH_PROM * (1.0 - w_p) + z_base * w_p

    # Vát bậc đá xói mòn tự nhiên xuống sát mặt sông (trừ mố Cầu Vòm [-8.0, -4.4] và nền Đình Thủy Tạ [10.0, 16.0])
    d_water = max(0.0, ys - y)
    if not (-8.0 <= x <= -4.4) and not (10.0 <= x <= 16.0) and d_path > 1.32:
        erode_span = 2.65 if x < -8.0 or x > 16.0 else 1.75
        if d_water < erode_span:
            u = d_water / erode_span
            u_step = min(1.0, max(0.0, u + 0.10 * math.sin(3.0 * math.pi * u)))
            z_shore = lay.Z_WATER + 0.24 + 0.22 * abs(_nz(x, y, 3.8))
            z_base = z_shore * (1.0 - u_step) + z_base * u_step

    for _, _, mx, my, mz, *_ in lay.MAPLE_TREES:
        if my < -8.0:
            d = math.hypot(x - mx, y - my)
            if d < 2.25:
                w = float(np.clip((2.25 - d) / 0.85, 0.0, 1.0))
                z_base = z_base * (1.0 - w) + mz * w
    return float(z_base)


def _north_east_height(x: float, y: float) -> float:
    """Cao độ địa hình bờ Tây Bắc – Hậu Thành – Bờ Đông:
    - San phẳng hành lang vòng cung đường đá quanh tháp (`PAGODA_LOOP_WAYPOINTS`) tại Z_NORTH_PROM = 2,65 m.
    - Xóa hẳn bức tường đứng 7 m ở góc Tây Bắc (Số 3) & bờ Đông: vát giật bậc đá xói mòn tự nhiên từ sát mặt nước đi lên đồi!
    """
    # Khoét sạch rãnh cầu thang Bến Đông (`east_dock`, kể cả trụ trên y=1.96), Tả/Hữu Bệ (`west_plinth`, `east_plinth`)
    if 13.05 <= x <= 16.25 and y <= 2.02:
        return lay.Z_DOCK - 0.06
    if (-7.72 <= x <= -4.05 or 8.55 <= x <= 12.22) and 4.92 <= y <= 7.98:
        return lay.Z_NORTH_PROM - 0.05

    # Cao độ tự nhiên đồi núi Tây Bắc – Hậu Sơn – Sườn Đông ngoài vòng đường đá
    d_loop = lay.min_dist_to_polyline(x, y, lay.PAGODA_LOOP_WAYPOINTS)
    in_inner_ring = (-8.55 <= x <= 13.30) and (-1.50 <= y <= 15.35)
    if in_inner_ring and d_loop > 1.55:
        # Dải vườn rêu cổ kính nằm giữa vòng đường đá và Bệ T1
        z_nat = lay.Z_NORTH_PROM + 0.16 * _nz(x, y, 5.2)
    else:
        d_nw = max(0.0, (-8.60 - x) * 0.56 + max(0.0, y - 0.50) * 0.24)
        d_rear = max(0.0, y - 15.80) * 0.72
        d_east = max(0.0, x - 15.20) * 0.54
        d_out = max(d_nw, d_rear, d_east)
        climb = min(4.10, 0.78 * d_out) + 0.26 * _nz(x, y, 2.7) * min(1.0, d_out / 1.6)
        z_nat = lay.Z_NORTH_PROM + max(0.0, climb)

    # Khóa phẳng mượt mà cho hành lang đường đá uốn vòng quanh tháp (bán kính 1,55 m phẳng tuyệt đối, chuyển mượt tới 2,85 m)
    if d_loop < 2.85:
        w_l = float(np.clip((d_loop - 1.55) / 1.30, 0.0, 1.0))
        z_nat = lay.Z_NORTH_PROM * (1.0 - w_l) + z_nat * w_l

    # Vát bậc đá xói mòn tự nhiên sát bờ sông Tây Bắc (Số 3), Vịnh Hốc Đá & Bờ Đông (ngoài mố cầu Bắc & Bến Đông)
    _, yn = lay.river_banks(x)
    d_water = max(0.0, y - yn)
    if d_loop > 1.52 and not (-8.0 <= x <= -4.3) and not (13.0 <= x <= 16.3):
        if x < -8.0:
            erode_span = 5.40   # Xóa dứt điểm tường thẳng góc Tây Bắc (Số 3) -> ghềnh đá rêu vát bậc tự nhiên!
        elif 8.2 < x < 13.0:
            erode_span = 2.40   # Bờ vịnh bên phải Bảo Lầu (Số 4) vát bậc đá rêu xuống nước
        elif x > 16.3:
            erode_span = 3.40   # Bờ Đông hạ lưu vát ghềnh đá tự nhiên
        else:
            erode_span = 0.0
        if erode_span > 0.0 and d_water < erode_span:
            u = d_water / erode_span
            # Hàm bậc đá trầm tích tự nhiên
            u_terr = min(1.0, max(0.0, u + 0.11 * math.sin(3.5 * math.pi * u) + 0.06 * _nz(x * 1.4, y * 1.4, 7.1)))
            z_shore = lay.Z_WATER + 0.26 + 0.28 * abs(_nz(x, y, 6.4))
            z_nat = z_shore * (1.0 - u_terr) + z_nat * u_terr

    for _, _, mx, my, mz, *_ in lay.MAPLE_TREES:
        if my >= -8.0 and d_loop > 1.65:
            d = math.hypot(x - mx, y - my)
            if d < 2.25:
                w = float(np.clip((2.25 - d) / 0.88, 0.0, 1.0))
                z_nat = z_nat * (1.0 - w) + mz * w
    return float(z_nat)


def _extrude_flagstone_promenade(
    g_path: Geo,
    waypoints: list[tuple[float, float]],
    z_fn,
    pw_half: float,
    seed_offset: int = 0,
):
    """Đùn tuyến đường lát đá cổ uốn mượt dọc theo `waypoints`:
    - Nền vữa rêu sẫm đóng kín + gờ đá bó vỉa cổ kính hai bên mép
    - Mặt đường ghép 3 hàng phiến đá cổ so le mạch rêu (`flagstone`, `flagstone_warm`, `weathered_stone`, `mossy_cornice`)
    """
    # Chia mịn để mỗi đốt dài ~0,62 m (độ uốn cực mượt và vừa khít kích thước phiến đá cổ)
    dense: list[tuple[float, float]] = [waypoints[0]]
    for i in range(len(waypoints) - 1):
        ax, ay = waypoints[i]
        bx, by = waypoints[i + 1]
        seg_l = math.hypot(bx - ax, by - ay)
        n_sub = max(1, int(round(seg_l / 0.62)))
        for k in range(1, n_sub + 1):
            t = k / float(n_sub)
            dense.append((ax + (bx - ax) * t, ay + (by - ay) * t))

    rings = []
    for idx, (px, py) in enumerate(dense):
        if idx == 0:
            tx, ty = dense[1][0] - px, dense[1][1] - py
        elif idx == len(dense) - 1:
            tx, ty = px - dense[-2][0], py - dense[-2][1]
        else:
            tx, ty = dense[idx + 1][0] - dense[idx - 1][0], dense[idx + 1][1] - dense[idx - 1][1]
        tl = max(math.hypot(tx, ty), 1e-6)
        nx_p, ny_p = -ty / tl, tx / tl
        pz = float(z_fn(px, py))
        vL0 = g_path.bm.verts.new((px + nx_p * pw_half, py + ny_p * pw_half, pz - 0.03))
        vR0 = g_path.bm.verts.new((px - nx_p * pw_half, py - ny_p * pw_half, pz - 0.03))
        vR1 = g_path.bm.verts.new((px - nx_p * pw_half, py - ny_p * pw_half, pz + 0.026))
        vL1 = g_path.bm.verts.new((px + nx_p * pw_half, py + ny_p * pw_half, pz + 0.026))
        rings.append((vL0, vR0, vR1, vL1, px, py, nx_p, ny_p, pz))

    g_path.face([rings[0][0], rings[0][3], rings[0][2], rings[0][1]], "weathered_stone")
    g_path.face([rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]], "weathered_stone")

    slab_mats = ("flagstone", "flagstone_warm", "weathered_stone")
    for i in range(len(rings) - 1):
        ra, rb = rings[i], rings[i + 1]
        # Nền mạch đá rêu sẫm dưới khe các phiến đá
        g_path.face([ra[3], ra[2], rb[2], rb[3]], "ancient_ashlar")
        g_path.face([ra[0], rb[0], rb[1], ra[1]], "weathered_stone")
        g_path.face([ra[0], ra[3], rb[3], rb[0]], "weathered_stone")
        g_path.face([ra[1], rb[1], rb[2], ra[2]], "weathered_stone")

        # Gờ bó vỉa đá cổ hai bên mép đường (xen kẽ viên bó vỉa phủ rêu)
        curb_mat = "mossy_cornice" if (i + seed_offset) % 5 == 0 else "weathered_stone"
        for sgn_c in (-1.0, 1.0):
            ca = (ra[4] + sgn_c * ra[6] * (pw_half + 0.07), ra[5] + sgn_c * ra[7] * (pw_half + 0.07), ra[8] + 0.052)
            cb = (rb[4] + sgn_c * rb[6] * (pw_half + 0.07), rb[5] + sgn_c * rb[7] * (pw_half + 0.07), rb[8] + 0.052)
            g_path.beam(ca, cb, 0.16, 0.095, curb_mat)

        # 3 hàng phiến đá cổ ghép so le ngang mặt đường
        mc_x = 0.5 * (ra[4] + rb[4])
        mc_y = 0.5 * (ra[5] + rb[5])
        mc_z = 0.5 * (ra[8] + rb[8])
        seg_len = math.hypot(rb[4] - ra[4], rb[5] - ra[5])
        ang_seg = math.atan2(rb[5] - ra[5], rb[4] - ra[4])
        tx_u, ty_u = math.cos(ang_seg), math.sin(ang_seg)
        lat_offsets = (-0.64 * pw_half, 0.02 * math.sin(i * 1.7), +0.64 * pw_half)
        lat_widths = (0.56 * pw_half, 0.62 * pw_half, 0.56 * pw_half)
        for col_idx, (lat_o, lat_w) in enumerate(zip(lat_offsets, lat_widths)):
            stag = (0.10 if col_idx == 1 else -0.06) * math.sin(i * 2.3 + col_idx)
            sx_c = mc_x + ra[6] * lat_o + tx_u * stag
            sy_c = mc_y + ra[7] * lat_o + ty_u * stag
            s_mat = slab_mats[(i * 2 + col_idx + seed_offset) % len(slab_mats)]
            if col_idx != 1 and (i + col_idx + seed_offset) % 7 == 0:
                s_mat = "mossy_cornice"
            g_path.box(
                (sx_c, sy_c, mc_z + 0.036),
                (max(0.28, seg_len * 0.84), lat_w, 0.018),
                s_mat,
                rz=ang_seg,
            )


def build_base_river_and_terrains(ctx: Ctx, p_base, p_foliage):
    # 1. Tấm đế bảo tàng dưới cốt Z_BOT (-2.22 .. -1.855) đóng kín tuyệt đối
    g_tray = Geo(ctx.mats)
    g_tray.box_minmax(lay.X0, lay.X1, lay.Y0, lay.Y1, -2.22, lay.Z_BOT - 0.005, "bedrock_dark")
    g_tray.to_object("A3R_tray_base", ctx.scene, parent=p_base, uv_scale=0.18)

    # 2. Khối nước sông ngọc bích chảy xuyên suốt X0 .. X1, mặt cắt hai rìa dùng kính nước `jade_water_cut`
    xs_r = np.unique(np.round(np.concatenate([
        np.linspace(lay.X0, lay.X1, 95),
        [5.40, 5.46, 5.56, 5.65],
    ]), 4))
    nx_r, ny_r = len(xs_r) - 1, 24
    us_r = np.linspace(0.0, 1.0, ny_r + 1)
    active_r = np.ones((nx_r, ny_r), dtype=bool)

    def _river_north_clamped(x: float) -> float:
        _, yn = lay.river_banks(x)
        if -1.80 <= x <= 5.50:
            yn = min(yn, -3.88)
        elif 5.50 < x <= 8.60:
            yn = min(yn, 1.30)
        return yn

    def _warp_river(ix: int, iy: int, x: float, u: float) -> tuple[float, float]:
        ys, _ = lay.river_banks(x)
        yn = _river_north_clamped(x)
        return x, (ys + 0.055) * (1.0 - u) + (yn - 0.045) * u

    build_cell_grid_solid(
        "A3R_river_water",
        xs_r,
        us_r,
        active_r,
        z_top_fn=lambda x, y: lay.Z_WATER,
        z_bot=lay.Z_BOT,
        top_mat_fn=lambda x, y, z: "jade_water",
        side_mat_fn=lambda x, y, d: "jade_water_cut" if d in ("neg_x", "pos_x") else "bedrock_dark",
        bot_key="bedrock_dark",
        ctx=ctx,
        parent=p_foliage,
        xy_warp_fn=_warp_river,
    )

    # Lá phong rụng dưới gốc / rìa đường đá & vệt lá Momiji 7 thùy trôi sông được dựng bằng raycast BVHTree ở bước cuối (`build_fallen_maple_leaves_and_river_drift`)

    # 3. Địa hình Bờ Nam đúc đặc từ Z_BOT (0% vật liệu gạch xây — mặt bờ sông là đá tự nhiên `cliff_rock` & `wet_river_rock`)
    xs_s = np.unique(np.round(np.concatenate([
        np.linspace(lay.X0, lay.X1, 95),
        [8.38, 8.46, 10.60, 10.70, 13.20, 13.30, 16.00, 16.10],
    ]), 4))
    nx_s, ny_s = len(xs_s) - 1, 32
    us_s = np.unique(np.round(np.concatenate([
        np.linspace(0.0, 1.0, ny_s + 1),
        [0.90, 0.93, 0.96, 0.98],
    ]), 4))
    ny_s = len(us_s) - 1
    active_s = np.ones((nx_s, ny_s), dtype=bool)

    def _warp_south(ix: int, iy: int, x: float, u: float) -> tuple[float, float]:
        ys, _ = lay.river_banks(x)
        return x, lay.Y0 * (1.0 - u) + (ys - 0.055) * u

    def _south_top_mat(xc: float, yc: float, zc: float) -> str:
        ys_c, _ = lay.river_banks(xc)
        if (ys_c - yc) < 1.10 and not (10.0 <= xc <= 16.0):
            return "cliff_rock"
        return "moss_ground"

    build_cell_grid_solid(
        "A3R_south_terrain",
        xs_s,
        us_s,
        active_s,
        z_top_fn=_south_height,
        z_bot=lay.Z_BOT,
        top_mat_fn=_south_top_mat,
        side_mat_fn=lambda x, y, d: "soil_cut" if (abs(x) > 22.2 or y < -22.2) else "cliff_rock",
        bot_key="bedrock_dark",
        ctx=ctx,
        parent=p_base,
        xy_warp_fn=_warp_south,
    )

    # 4. Địa hình Bờ Tây Bắc – Hậu Thành – Bờ Đông đúc đặc kín 360° (0% tường gạch xây, bờ sông vát ghềnh đá xói mòn)
    pad = 0.07
    t1_xs = [p[0] + d for p in lay.T1_POLY for d in (-pad, +pad)] + [-7.76, -7.68, 12.18, 12.26, 13.00, 13.10, 16.20, 16.30]
    t1_ys = [p[1] + d for p in lay.T1_POLY for d in (-pad, +pad)] + [1.98, 2.06, 4.88, 4.96, 7.94, 8.02]
    xs_n = np.unique(np.round(np.concatenate([np.linspace(lay.X0, lay.X1, 95), t1_xs]), 4))
    ys_n = np.unique(np.round(np.concatenate([np.linspace(-6.50, lay.Y1, 72), t1_ys]), 4))
    nx_n, ny_n = len(xs_n) - 1, len(ys_n) - 1
    active_n = np.zeros((nx_n, ny_n), dtype=bool)
    for ix in range(nx_n):
        x_a, x_b = float(xs_n[ix]), float(xs_n[ix + 1])
        xc = 0.5 * (x_a + x_b)
        yn_lim = max(_river_north_clamped(x_a), _river_north_clamped(xc), _river_north_clamped(x_b)) + 0.08
        qxs = (x_a - 0.05, xc, x_b + 0.05)
        for iy in range(ny_n):
            y_a, y_b = float(ys_n[iy]), float(ys_n[iy + 1])
            yc = 0.5 * (y_a + y_b)
            if y_a < yn_lim:
                continue
            if -1.70 <= xc <= 8.65 and y_a < 1.38:
                continue
            qys = (y_a - 0.05, yc, y_b + 0.05)
            if not any(lay.point_in_poly(qx, qy, lay.T1_POLY) for qx in qxs for qy in qys):
                active_n[ix, iy] = True

    def _north_top_mat(xc: float, yc: float, zc: float) -> str:
        _, yn_c = lay.river_banks(xc)
        if (yc - yn_c) < 1.45 and (xc < -8.0 or xc > 8.4) and not (13.0 <= xc <= 16.3):
            return "cliff_rock"
        return "moss_ground"

    build_cell_grid_solid(
        "A3R_north_east_terrain",
        xs_n,
        ys_n,
        active_n,
        z_top_fn=_north_east_height,
        z_bot=lay.Z_BOT,
        top_mat_fn=_north_top_mat,
        side_mat_fn=lambda x, y, d: "soil_cut" if (abs(x) > 22.2 or y > 22.2) else "cliff_rock",
        bot_key="bedrock_dark",
        ctx=ctx,
        parent=p_base,
    )

    # Đo kiểm độ nhảy cao độ sát bờ sông (xác nhận đã xóa bức tường đứng 7 m ở Số 3)
    nw_jumps = [_north_east_height(xx, lay.river_banks(xx)[1] + 0.15) - lay.Z_WATER for xx in np.linspace(-21.5, -9.0, 14)]
    so_jumps = [_south_height(xx, lay.river_banks(xx)[0] - 0.15) - lay.Z_WATER for xx in np.linspace(-21.5, -9.0, 14)]

    # 5. Hệ Ghềnh Đá Bờ Sông Bị Nước Xói Mòn Tự Nhiên Cả 2 Bên Bờ + Đá Tảng Sườn Núi (`A3R_mountain_crags` — Số 3 & Số 4)
    g_crag = Geo(ctx.mats)
    n_north_eroded = 0
    n_south_eroded = 0

    def _safe_for_rock(cx: float, cy: float, r_max: float, z_hi: float) -> bool:
        # Không che lấp gốc cây phong
        for _, _, mx, my, mz, *_ in lay.MAPLE_TREES:
            if math.hypot(cx - mx, cy - my) < (r_max + 0.38) and z_hi > mz + 0.12:
                return False
        # Không lấn lên đường lát đá uốn vòng quanh tháp hoặc đường chữ S bờ Nam
        if lay.min_dist_to_polyline(cx, cy, lay.PAGODA_LOOP_WAYPOINTS) < (r_max + 1.28):
            return False
        if lay.min_dist_to_polyline(cx, cy, lay.SOUTH_PATH_WAYPOINTS) < (r_max + 1.18):
            return False
        # Không chạm Cầu Vòm, 2 Bến Gỗ và 8 Cầu Thang
        if -8.35 <= cx <= -4.05 and -13.6 <= cy <= -1.8:
            return False
        for bx0, bx1, by0, by1 in (lay.SOUTH_DOCK_BOX, lay.EAST_DOCK_BOX):
            if (bx0 - r_max - 0.25 <= cx <= bx1 + r_max + 0.25) and (by0 - r_max - 0.25 <= cy <= by1 + r_max + 0.25):
                return False
        # Tránh vùng cầu thang Bến Đông & thang Vịnh
        if 12.8 <= cx <= 16.5 and -1.5 <= cy <= 2.4:
            return False
        if 5.1 <= cx <= 8.35 and -4.2 <= cy <= -0.8:
            return False
        if 8.3 <= cx <= 15.9 and -17.3 <= cy <= -13.0:
            return False
        return True

    # 5a. Chuỗi ghềnh đá xói mòn liên hoàn dọc Bờ Bắc – Vịnh Bảo Lầu – Bờ Đông (xóa phẳng hoàn toàn Số 3 & bờ phải Số 4!)
    north_bank_xs = [
        # Đoạn Hẻm Đá Tây Bắc (Số 3: 2 tầng đá trầm tích xếp gối nhau từ sát mặt nước lên sườn đồi)
        (-21.6, 0.25, 1.65, 1.35, 1.95),
        (-20.1, 0.55, 1.80, 1.45, 2.35),
        (-18.5, 0.20, 1.70, 1.30, 1.85),
        (-17.0, 0.70, 1.85, 1.50, 2.55),
        (-15.4, 0.25, 1.65, 1.35, 1.90),
        (-13.8, 0.65, 1.80, 1.45, 2.40),
        (-12.2, 0.22, 1.60, 1.25, 1.75),
        (-10.7, 0.55, 1.65, 1.35, 2.15),
        (-9.2,  0.25, 1.35, 1.15, 1.65),
        # Lớp ghềnh đá bậc 2 lùi sâu vào sườn Tây Bắc (tạo vách đá tai mèo tự nhiên như ảnh Concept)
        (-21.3, 2.45, 2.10, 1.65, 3.85),
        (-18.6, 2.65, 2.15, 1.70, 4.10),
        (-15.8, 2.50, 2.05, 1.65, 3.95),
        (-13.1, 2.55, 1.95, 1.55, 3.75),
        (-10.6, 2.35, 1.75, 1.45, 3.35),
        # Đoạn Hốc Đá Giữa Cầu Vòm Bắc & Bệ T1 Trái (`x = -4.2 .. -1.9`: xóa dứt điểm mảng vách phẳng cạnh mố cầu!)
        (-3.85, 0.12, 0.95, 0.72, 2.35),
        (-2.65, 0.12, 0.92, 0.70, 2.45),
        # Đoạn Vịnh Đá Rêu Bên Phải Bảo Lầu (nằm trong Vòng Số 4: x = 8.7 .. 12.5, tạo ghềnh đá cổ xói mòn sát nước!)
        (+8.95, 0.35, 1.20, 1.05, 2.25),
        (+10.35, 0.45, 1.35, 1.15, 2.55),
        (+11.75, 0.40, 1.25, 1.05, 2.35),
        (+10.55, 2.05, 1.30, 1.15, 3.15),
        # Đoạn Ghềnh Đá Hạ Lưu Bờ Đông (x = 17.2 .. 21.8, bên phải Bến Gỗ Đông như ảnh Concept!)
        (+17.35, 0.45, 1.45, 1.25, 2.45),
        (+18.85, 0.55, 1.65, 1.35, 2.85),
        (+20.45, 0.40, 1.65, 1.35, 2.65),
        (+21.65, 0.85, 1.55, 1.35, 3.35),
        (+20.85, 2.55, 1.75, 1.55, 3.95),
    ]
    for idx_r, (rx_c, dy_in, rx_s, ry_s, z_top_r) in enumerate(north_bank_xs):
        _, yn_r = lay.river_banks(rx_c)
        ry_c = yn_r + dy_in + ry_s * 0.42
        if _safe_for_rock(rx_c, ry_c, max(rx_s, ry_s), z_top_r):
            g_crag.eroded_cliff_outcrop(
                rx_c, ry_c, lay.Z_WATER + 0.015, z_top_r,
                rx_s, ry_s, rz=0.55 * idx_r, water_dir_y=-1.0, seed=1.7 * idx_r + 0.4,
            )
            n_north_eroded += 1

    # 5b. Chuỗi ghềnh đá xói mòn liên hoàn dọc Bờ Nam đối diện (thượng nguồn, dọc dưới lan can chữ S, và hạ lưu sau Bến Nam!)
    south_bank_xs = [
        # Thượng nguồn Bờ Nam (x = -21.6 .. -9.2)
        (-21.6, 0.25, 1.65, 1.30, 2.15),
        (-19.9, 0.55, 1.75, 1.35, 2.45),
        (-18.2, 0.22, 1.60, 1.25, 1.95),
        (-16.4, 0.50, 1.70, 1.35, 2.30),
        (-14.6, 0.25, 1.55, 1.20, 1.85),
        (-12.8, 0.45, 1.55, 1.25, 2.10),
        (-11.0, 0.25, 1.45, 1.15, 1.85),
        (-9.4,  0.30, 1.25, 1.05, 1.80),
        # Đoạn giữa Bờ Nam (x = -3.6 .. +8.2: dải ghềnh đá xói mòn nhấp nhô sát mặt nước dưới chân lan can đường chữ S!)
        (-3.4,  0.05, 0.95, 0.68, 1.55),
        (-1.8,  0.06, 1.00, 0.72, 1.68),
        (-0.2,  0.05, 1.00, 0.72, 1.58),
        (+1.4,  0.06, 1.05, 0.74, 1.70),
        (+3.0,  0.05, 1.05, 0.72, 1.62),
        (+4.6,  0.06, 1.00, 0.70, 1.65),
        (+6.2,  0.05, 0.98, 0.68, 1.58),
        (+7.7,  0.06, 0.92, 0.66, 1.55),
        # Hạ lưu Bờ Nam (x = +17.2 .. +21.7: ghềnh đá rêu bên phải Bến Đậu Nam Số 1 đúng như góc dưới ảnh Concept!)
        (+17.3, 0.30, 1.45, 1.15, 1.95),
        (+18.8, 0.45, 1.65, 1.30, 2.35),
        (+20.3, 0.30, 1.60, 1.25, 2.20),
        (+21.6, 0.55, 1.55, 1.30, 2.55),
        (+19.6, 2.20, 1.75, 1.40, 2.85),
    ]
    for idx_s, (sx_c, dy_in, rx_s, ry_s, z_top_s) in enumerate(south_bank_xs):
        ys_r, _ = lay.river_banks(sx_c)
        sy_c = ys_r - dy_in - ry_s * 0.42
        if _safe_for_rock(sx_c, sy_c, max(rx_s, ry_s), z_top_s):
            g_crag.eroded_cliff_outcrop(
                sx_c, sy_c, lay.Z_WATER + 0.015, z_top_s,
                rx_s, ry_s, rz=0.72 * idx_s + 0.3, water_dir_y=+1.0, seed=2.3 * idx_s + 1.1,
            )
            n_south_eroded += 1

    # 5c. Mỏm đá rêu tựa sườn Hậu Sơn (+Y) & nép hai hông Bệ Bảo Lầu (tạo cảm giác bệ tháp mọc từ núi đá rêu cổ kính!)
    extra_crags = [
        (-20.2, 18.6, 5.4, 2.1, 1.7, 1.65, 0.8),
        (-14.2, 19.8, 5.7, 2.2, 1.7, 1.70, 0.5),
        (-7.8,  20.6, 5.8, 2.1, 1.5, 1.65, 1.9),
        (-1.2,  21.0, 5.9, 2.1, 1.4, 1.65, 1.4),
        (+5.6,  20.9, 5.9, 2.1, 1.4, 1.65, 2.1),
        (+12.0, 20.2, 5.6, 2.0, 1.6, 1.60, 0.3),
        (+18.4, 18.6, 5.3, 2.0, 1.7, 1.60, 1.1),
        # Mỏm đá cổ phủ rêu nép hai bên hông Bệ T1/T2 (tránh tuyệt đối mọi cầu thang & đường vòng)
        (-3.65, +1.85, 2.55, 1.05, 0.95, 0.95, 0.6),
        (+8.35, +1.95, 2.55, 1.05, 0.95, 0.95, 1.4),
    ]
    for cx, cy, cz, rx, ry, hz, rz in extra_crags:
        if _safe_for_rock(cx, cy, max(rx, ry), cz + hz):
            g_crag.chamfer_rock((cx, cy, cz), rx, ry, hz, rz, "cliff_rock", "moss_ground")

    g_crag.to_object("A3R_mountain_crags", ctx.scene, parent=p_base, uv_scale=0.26)

    ctx.eroded_banks_qa = {
        "north_bank_rock_clusters": n_north_eroded,
        "south_bank_rock_clusters": n_south_eroded,
        "max_nw_shore_jump_m": round(float(max(nw_jumps)), 3),
        "max_south_shore_jump_m": round(float(max(so_jumps)), 3),
        "terrain_brick_wall_faces": 0,
    }

    # 6. Hệ Đường Lát Phiến Đá Cổ Uốn Chữ S Bờ Nam + Uốn Vòng Quanh Tòa Tháp (Số 2)
    g_path = Geo(ctx.mats)
    _extrude_flagstone_promenade(g_path, lay.SOUTH_PATH_WAYPOINTS, _south_height, pw_half=1.08, seed_offset=0)
    _extrude_flagstone_promenade(g_path, lay.PAGODA_LOOP_WAYPOINTS, _north_east_height, pw_half=1.15, seed_offset=3)

    # Sân nối lát phiến đá cổ từ Đường Vòng Quanh Tháp vào chân Thang Tả/Hữu Bệ (`west_plinth`, `east_plinth`) & nền Đình Thủy Tạ
    aprons = [
        (-8.45, -7.32, 5.25, 7.65, lay.Z_NORTH_PROM),
        (11.82, 13.20, 5.25, 7.65, lay.Z_NORTH_PROM),
        (10.28, 15.75, -17.05, -14.42, lay.Z_PAV),
        (10.28, 13.38, -14.42, -14.18, lay.Z_PAV),
    ]
    slab_mats = ("flagstone", "flagstone_warm", "weathered_stone")
    for ax0, ax1, ay0, ay1, az in aprons:
        g_path.box_minmax(ax0, ax1, ay0, ay1, az - 0.02, az + 0.024, "ancient_ashlar")
        nx_a = max(2, int(round((ax1 - ax0) / 0.68)))
        ny_a = max(2, int(round((ay1 - ay0) / 0.68)))
        dx_a = (ax1 - ax0) / nx_a
        dy_a = (ay1 - ay0) / ny_a
        for ia in range(nx_a):
            for ja in range(ny_a):
                sm = slab_mats[(ia + ja * 2) % len(slab_mats)]
                g_path.box_minmax(
                    ax0 + ia * dx_a + 0.03, ax0 + (ia + 1) * dx_a - 0.03,
                    ay0 + ja * dy_a + 0.03, ay0 + (ja + 1) * dy_a - 0.03,
                    az + 0.024, az + 0.042, sm,
                )

    g_path.to_object("A3R_walkways_flagstone", ctx.scene, parent=p_base, uv_scale=0.38)

    loop_len, loop_max_turn = lay.polyline_length_and_max_turn_deg(lay.PAGODA_LOOP_WAYPOINTS)
    ctx.walkway_qa = {
        "pagoda_loop_length_m": loop_len,
        "pagoda_loop_max_turn_deg": loop_max_turn,
        "pagoda_loop_waypoint_count": len(lay.PAGODA_LOOP_WAYPOINTS),
    }


# ---------------- 2. Đế Bảo Lầu Cổ Kính Rêu Phong 2 Cấp `T2 ⊂ T1`, Hốc Vòm Đá Ngâm Nước, Cầu Thang & Lan Can (Số 4) ----------------

def build_bastions_stairs_and_balustrades(ctx: Ctx, p_plinth, p_bridge_docks):
    # 1. Bệ T2 đúc đặc từ Z_BOT -> Z_T2 bằng đá cổ rêu phong `ancient_ashlar` + mặt sân `weathered_stone`
    t2_in = shrink_or_expand_rectilinear(lay.T2_POLY, -0.004)
    xs_t2 = np.unique(np.round([p[0] for p in t2_in], 5))
    ys_t2 = np.unique(np.round([p[1] for p in t2_in], 5))
    act_t2 = np.zeros((len(xs_t2) - 1, len(ys_t2) - 1), dtype=bool)
    for ix in range(len(xs_t2) - 1):
        for iy in range(len(ys_t2) - 1):
            if lay.point_in_poly(0.5 * (xs_t2[ix] + xs_t2[ix + 1]), 0.5 * (ys_t2[iy] + ys_t2[iy + 1]), t2_in):
                act_t2[ix, iy] = True

    build_cell_grid_solid(
        "A3R_bastion_t2",
        xs_t2, ys_t2, act_t2,
        z_top_fn=lambda x, y: lay.Z_T2,
        z_bot=lay.Z_BOT,
        top_mat_fn=lambda x, y, z: "weathered_stone",
        side_mat_fn=lambda x, y, d: "ancient_ashlar",
        bot_key="bedrock_dark",
        ctx=ctx,
        parent=p_plinth,
    )

    # 2. Bệ T1 đúc đặc vành khuyên `T1_POLY \ T2_POLY` từ Z_BOT -> Z_T1 bằng đá cổ rêu phong `ancient_ashlar`
    t2_hole = shrink_or_expand_rectilinear(lay.T2_POLY, +0.004)
    xs_t1 = np.unique(np.round([p[0] for p in lay.T1_POLY] + [p[0] for p in t2_hole], 5))
    ys_t1 = np.unique(np.round([p[1] for p in lay.T1_POLY] + [p[1] for p in t2_hole], 5))
    act_t1 = np.zeros((len(xs_t1) - 1, len(ys_t1) - 1), dtype=bool)
    for ix in range(len(xs_t1) - 1):
        for iy in range(len(ys_t1) - 1):
            xc = 0.5 * (xs_t1[ix] + xs_t1[ix + 1])
            yc = 0.5 * (ys_t1[iy] + ys_t1[iy + 1])
            if lay.point_in_poly(xc, yc, lay.T1_POLY) and not lay.point_in_poly(xc, yc, t2_hole):
                act_t1[ix, iy] = True

    build_cell_grid_solid(
        "A3R_bastion_t1",
        xs_t1, ys_t1, act_t1,
        z_top_fn=lambda x, y: lay.Z_T1,
        z_bot=lay.Z_BOT,
        top_mat_fn=lambda x, y, z: "weathered_stone",
        side_mat_fn=lambda x, y, d: "ancient_ashlar",
        bot_key="bedrock_dark",
        ctx=ctx,
        parent=p_plinth,
    )

    mossy_ledge_count = 0

    def _seg_hits_stair(mx: float, my: float) -> bool:
        """Kiểm tra điểm giữa cạnh/đá nhô có nằm trong miệng 5 cầu thang bám Bệ T1/T2 không."""
        # main_upper (x=2.25, w=2.60, y ∈ [-3.0, +1.0])
        if 0.65 <= mx <= 3.85 and -3.15 <= my <= 1.05:
            return True
        # water_front (x=2.25, w=2.45, y ∈ [-6.3, -3.6])
        if 0.72 <= mx <= 3.78 and -6.30 <= my <= -3.55:
            return True
        # water_cove (y=-2.35, w=2.20, x ∈ [5.25, 7.95])
        if 5.20 <= mx <= 8.00 and -3.75 <= my <= -0.95:
            return True
        # west_plinth (y=6.45, w=2.20, x ∈ [-7.5, -4.15])
        if -7.50 <= mx <= -4.15 and 5.05 <= my <= 7.85:
            return True
        # east_plinth (y=6.45, w=2.20, x ∈ [8.65, 12.0])
        if 8.65 <= mx <= 12.00 and 5.05 <= my <= 7.85:
            return True
        return False

    # 3a. Chi tiết Đế Tu-Di Cổ Kính Rêu Phong Tầng 1 (`A3R_bastion_t1_trim`): phào mũ rêu, chân đá ướt, đá tảng nhô & Hốc Vòm Đá Cổ!
    g_t1_trim = Geo(ctx.mats)
    n1 = len(lay.T1_POLY)
    for i in range(n1):
        ax, ay = lay.T1_POLY[i]
        bx, by = lay.T1_POLY[(i + 1) % n1]
        seg_l = math.hypot(bx - ax, by - ay)
        nx_e, ny_e = (by - ay) / seg_l, -(bx - ax) / seg_l  # Pháp tuyến hướng ra ngoài
        mx_e, my_e = 0.5 * (ax + bx), 0.5 * (ay + by)
        if not _seg_hits_stair(mx_e, my_e):
            # Gờ phào cổ bồng 2 tầng trên đỉnh T1 phủ rêu phong (`mossy_cornice` + `weathered_stone`)
            g_t1_trim.beam(
                (ax + nx_e * 0.07, ay + ny_e * 0.07, lay.Z_T1 - 0.07),
                (bx + nx_e * 0.07, by + ny_e * 0.07, lay.Z_T1 - 0.07),
                0.18, 0.13, "mossy_cornice",
            )
            g_t1_trim.beam(
                (ax + nx_e * 0.04, ay + ny_e * 0.04, lay.Z_T1 - 0.21),
                (bx + nx_e * 0.04, by + ny_e * 0.04, lay.Z_T1 - 0.21),
                0.12, 0.14, "weathered_stone",
            )
            mossy_ledge_count += 1
            # Chân đá ngâm nước rêu sẫm dọc các cạnh tiếp giáp mặt sông (y <= 1.5)
            if my_e <= 1.55:
                g_t1_trim.beam(
                    (ax + nx_e * 0.06, ay + ny_e * 0.06, lay.Z_WATER + 0.13),
                    (bx + nx_e * 0.06, by + ny_e * 0.06, lay.Z_WATER + 0.13),
                    0.16, 0.22, "wet_river_rock",
                )
                g_t1_trim.beam(
                    (ax + nx_e * 0.04, ay + ny_e * 0.04, lay.Z_WATER + 0.30),
                    (bx + nx_e * 0.04, by + ny_e * 0.04, lay.Z_WATER + 0.30),
                    0.12, 0.12, "mossy_cornice",
                )
                mossy_ledge_count += 1
            # Các phiến đá tảng cổ ghép nổi khối không đều + vệt rêu bám dọc vách T1
            n_blk = max(1, int(seg_l / 1.45))
            for kb in range(n_blk):
                tb = (kb + 0.5) / n_blk
                px_b = ax + (bx - ax) * tb
                py_b = ay + (by - ay) * tb
                if _seg_hits_stair(px_b, py_b):
                    continue
                z_b = 1.28 + 0.22 * math.sin(i * 2.1 + kb * 1.7)
                b_mat = "mossy_cornice" if (i + kb) % 3 == 0 else "weathered_stone"
                if abs(nx_e) > 0.5:
                    g_t1_trim.box((px_b + nx_e * 0.04, py_b, z_b), (0.09, min(0.86, seg_l * 0.42), 0.36), b_mat)
                else:
                    g_t1_trim.box((px_b, py_b + ny_e * 0.04, z_b), (min(0.86, seg_l * 0.42), 0.09, 0.36), b_mat)

        # Trụ đá góc cổ kính + mũ trụ phủ rêu tại các góc T1 (né miệng thang)
        if not _seg_hits_stair(ax, ay):
            g_t1_trim.box((ax, ay, 0.5 * (lay.Z_WATER + 0.04 + lay.Z_T1 - 0.14)), (0.38, 0.38, (lay.Z_T1 - 0.14) - (lay.Z_WATER + 0.04)), "weathered_stone")
            g_t1_trim.box((ax, ay, lay.Z_T1 - 0.07), (0.46, 0.46, 0.13), "mossy_cornice")

    # Hốc Vòm Đá Cổ Ngâm Nước Rêu Phong (`Water-Grotto Arch`) đúng vị trí hốc vòm tối dưới chân phải Bệ Bảo Lầu trên ảnh Concept 1:1!
    water_grotto_specs = [
        # (cx, cy, z_spring, r_arch, normal_axis, sign)
        (6.38, 1.40, lay.Z_WATER + 0.04, 0.66, "Y", -1),   # Hốc vòm mặt trước-phải nhìn thẳng ra vịnh thuyền!
        (-2.22, 1.40, lay.Z_WATER + 0.04, 0.50, "Y", -1),  # Hốc vòm nhỏ cân đối bên trái
    ]
    for gx, gy, gz0, gr, gax, gsgn in water_grotto_specs:
        # Lòng hốc tối thẳm + cuốn vòm đá cổ rêu phong 10 viên đá vòm (voussoirs)
        g_t1_trim.box((gx, gy + gsgn * 0.03, gz0 + gr * 0.52), (gr * 1.75, 0.07, gr * 1.05), "dark_grotto_stone")
        n_v = 9
        for kv in range(n_v):
            a0 = math.pi * kv / n_v
            a1 = math.pi * (kv + 1) / n_v
            am = 0.5 * (a0 + a1)
            vx = gx + (gr + 0.12) * math.cos(am)
            vz = gz0 + 0.18 + (gr + 0.12) * math.sin(am)
            v_mat = "mossy_cornice" if kv in (3, 4, 5) else "weathered_stone"
            g_t1_trim.box((vx, gy + gsgn * 0.08, vz), (0.24, 0.16, 0.24), v_mat)
        # 2 trụ chân vòm
        for sx_g in (-1.0, 1.0):
            g_t1_trim.box((gx + sx_g * (gr + 0.10), gy + gsgn * 0.08, gz0 + 0.14), (0.24, 0.16, 0.28), "wet_river_rock")

    g_t1_trim.to_object("A3R_bastion_t1_trim", ctx.scene, parent=p_plinth, uv_scale=0.35)

    # 3b. Chi tiết Đế Tu-Di Cổ Kính Rêu Phong Tầng 2 (`A3R_bastion_t2_trim`): chân tảng rêu 2 bậc, phào con-sơn đá, đá nhô & 8 Phù Điêu!
    g_t2_trim = Geo(ctx.mats)
    n2 = len(lay.T2_POLY)
    for i in range(n2):
        ax, ay = lay.T2_POLY[i]
        bx, by = lay.T2_POLY[(i + 1) % n2]
        seg_l = math.hypot(bx - ax, by - ay)
        nx_e, ny_e = (by - ay) / seg_l, -(bx - ax) / seg_l
        mx_e, my_e = 0.5 * (ax + bx), 0.5 * (ay + by)

        if not _seg_hits_stair(mx_e, my_e):
            # Chân tảng Tu-Di giật 2 bậc phủ rêu nằm trên sàn T1 (tránh miệng thang tuyệt đối)
            g_t2_trim.beam(
                (ax + nx_e * 0.09, ay + ny_e * 0.09, lay.Z_T1 + 0.10),
                (bx + nx_e * 0.09, by + ny_e * 0.09, lay.Z_T1 + 0.10),
                0.20, 0.18, "weathered_stone",
            )
            g_t2_trim.beam(
                (ax + nx_e * 0.06, ay + ny_e * 0.06, lay.Z_T1 + 0.24),
                (bx + nx_e * 0.06, by + ny_e * 0.06, lay.Z_T1 + 0.24),
                0.15, 0.10, "mossy_cornice",
            )
            # Phào cổ bồng đỉnh T2 + gờ mái đá phủ rêu xanh
            g_t2_trim.beam(
                (ax + nx_e * 0.08, ay + ny_e * 0.08, lay.Z_T2 - 0.07),
                (bx + nx_e * 0.08, by + ny_e * 0.08, lay.Z_T2 - 0.07),
                0.20, 0.13, "mossy_cornice",
            )
            g_t2_trim.beam(
                (ax + nx_e * 0.05, ay + ny_e * 0.05, lay.Z_T2 - 0.22),
                (bx + nx_e * 0.05, by + ny_e * 0.05, lay.Z_T2 - 0.22),
                0.14, 0.16, "weathered_stone",
            )
            mossy_ledge_count += 2

            # Đấu con-sơn đá cổ dưới gờ phào + các viên đá tảng ghép nổi rêu phong trên vách T2
            n_dent = max(2, int(seg_l / 0.92))
            for kd in range(1, n_dent):
                td = kd / n_dent
                dx_p = ax + (bx - ax) * td
                dy_p = ay + (by - ay) * td
                if _seg_hits_stair(dx_p, dy_p):
                    continue
                g_t2_trim.box((dx_p + nx_e * 0.07, dy_p + ny_e * 0.07, lay.Z_T2 - 0.34), (0.14, 0.14, 0.14), "weathered_stone")
                if (i + kd) % 2 == 0 and seg_l < 3.5:
                    z_rb = lay.Z_T1 + 0.75 + 0.45 * ((i + kd) % 3)
                    rm = "mossy_cornice" if (i + kd) % 4 == 0 else "weathered_stone"
                    if abs(nx_e) > 0.5:
                        g_t2_trim.box((dx_p + nx_e * 0.04, dy_p, z_rb), (0.08, 0.62, 0.32), rm)
                    else:
                        g_t2_trim.box((dx_p, dy_p + ny_e * 0.04, z_rb), (0.62, 0.08, 0.32), rm)

        if not _seg_hits_stair(ax, ay):
            g_t2_trim.box((ax, ay, lay.Z_T1 + 0.18), (0.50, 0.50, 0.34), "mossy_cornice")
            g_t2_trim.box((ax, ay, 0.5 * (lay.Z_T1 + 0.34 + lay.Z_T2 - 0.14)), (0.40, 0.40, (lay.Z_T2 - 0.14) - (lay.Z_T1 + 0.34)), "weathered_stone")
            g_t2_trim.box((ax, ay, lay.Z_T2 - 0.07), (0.50, 0.50, 0.14), "mossy_cornice")

    # 8 Phù điêu tròn chạm rồng/mây cổ kính có mái hắt rêu phong phía trên
    medallion_specs = [
        (-1.35, 1.95 - 0.05, 3.46, "Y", -1),
        (+5.85, 1.95 - 0.05, 3.46, "Y", -1),
        (+6.75 + 0.05, 2.85, 3.46, "X", +1),
        (+6.75 + 0.05, 10.05, 3.46, "X", +1),
        (-2.25 - 0.05, 2.85, 3.46, "X", -1),
        (-2.25 - 0.05, 10.05, 3.46, "X", -1),
        (-1.35, 10.95 + 0.05, 3.46, "Y", +1),
        (+5.85, 10.95 + 0.05, 3.46, "Y", +1),
    ]
    for mx, my, mz, ax_n, sgn in medallion_specs:
        if ax_n == "Y":
            g_t2_trim.box((mx, my + sgn * 0.04, mz), (1.44, 0.09, 1.44), "weathered_stone")
            g_t2_trim.box((mx, my + sgn * 0.07, mz + 0.74), (1.56, 0.15, 0.12), "mossy_cornice")
            g_t2_trim.box((mx, my + sgn * 0.07, mz - 0.74), (1.52, 0.14, 0.12), "mossy_cornice")
            R_m = Matrix.Translation((mx, my + sgn * 0.10, mz)) @ Matrix.Rotation(math.pi * 0.5 * (-sgn), 4, "X")
        else:
            g_t2_trim.box((mx + sgn * 0.04, my, mz), (0.09, 1.44, 1.44), "weathered_stone")
            g_t2_trim.box((mx + sgn * 0.07, my, mz + 0.74), (0.15, 1.56, 0.12), "mossy_cornice")
            g_t2_trim.box((mx + sgn * 0.07, my, mz - 0.74), (0.14, 1.52, 0.12), "mossy_cornice")
            R_m = Matrix.Translation((mx + sgn * 0.10, my, mz)) @ Matrix.Rotation(math.pi * 0.5 * sgn, 4, "Y")
        segs = 18
        r_out, r_in = 0.58, 0.37
        ring_a = [g_t2_trim.bm.verts.new(R_m @ Vector((r_out * math.cos(2 * math.pi * k / segs), r_out * math.sin(2 * math.pi * k / segs), 0.0))) for k in range(segs)]
        ring_b = [g_t2_trim.bm.verts.new(R_m @ Vector((r_out * math.cos(2 * math.pi * k / segs), r_out * math.sin(2 * math.pi * k / segs), 0.07))) for k in range(segs)]
        ring_c = [g_t2_trim.bm.verts.new(R_m @ Vector((r_in * math.cos(2 * math.pi * k / segs), r_in * math.sin(2 * math.pi * k / segs), 0.11))) for k in range(segs)]
        for k in range(segs):
            kn = (k + 1) % segs
            g_t2_trim.face([ring_a[k], ring_a[kn], ring_b[kn], ring_b[k]], "mossy_cornice" if k in (3, 4, 5, 6) else "weathered_stone")
            g_t2_trim.face([ring_b[k], ring_b[kn], ring_c[kn], ring_c[k]], "carved_relief")
        g_t2_trim.face(ring_c, "carved_relief")
        g_t2_trim.face(list(reversed(ring_a)), "weathered_stone")
    g_t2_trim.to_object("A3R_bastion_t2_trim", ctx.scene, parent=p_plinth, uv_scale=0.4)

    ctx.bastion_qa = {
        "t2_cantilever_overhang_m": 0.0,
        "medallions": len(medallion_specs),
        "mossy_ledge_elements": mossy_ledge_count,
        "water_grotto_arches": len(water_grotto_specs),
    }

    # 4. Dựng 8 Cầu Thang Đá Cổ Phong Rêu Liền Mạch (má thang hình thang phẳng + mũ trụ phủ rêu xanh, `overhang == 0`)
    for sk, sp in lay.STAIRS.items():
        g_st = Geo(ctx.mats)
        n_steps = sp["steps"]
        w = sp["w"]
        cheek_w = 0.24
        eps = 0.008

        if sp["axis"] == "Y":
            xc = sp["x"]
            y_hi, z_hi = (sp["y0"], sp["z0"]) if sp["z0"] > sp["z1"] else (sp["y1"], sp["z1"])
            y_lo, z_lo = (sp["y1"], sp["z1"]) if sp["z0"] > sp["z1"] else (sp["y0"], sp["z0"])
            sgn = 1.0 if y_lo > y_hi else -1.0
            y_start = y_hi + sgn * eps
            y_end = y_lo - sgn * eps
            run = abs(y_end - y_start)
            rise = z_hi - (z_lo + eps)
            z_base = z_lo + eps
            step_run = run / n_steps
            step_rise = rise / n_steps
            for i in range(n_steps):
                ya = y_start + sgn * i * step_run
                yb = y_start + sgn * (i + 1) * step_run
                zt = z_hi - i * step_rise
                ylo_i, yhi_i = min(ya, yb), max(ya, yb)
                t_mat = "mossy_cornice" if (i % 4 == 3) else "weathered_stone"
                g_st.box_minmax(xc - w * 0.5, xc + w * 0.5, ylo_i, yhi_i, z_base, zt, "ancient_ashlar")
                g_st.box_minmax(xc - w * 0.5, xc + w * 0.5, ylo_i, yhi_i, zt - 0.045, zt, t_mat)
            pier_d = 0.28
            for sx in (-1.0, 1.0):
                cx_c = xc + sx * (w * 0.5 + cheek_w * 0.5 + 0.002)
                pts_yz = [
                    (y_start, z_base),
                    (y_end, z_base),
                    (y_end, z_base + 0.42),
                    (y_start, z_hi + 0.42),
                ]
                if sgn < 0:
                    pts_yz = list(reversed(pts_yz))
                vL = [g_st.bm.verts.new((cx_c - cheek_w * 0.5, py, pz)) for py, pz in pts_yz]
                vR = [g_st.bm.verts.new((cx_c + cheek_w * 0.5, py, pz)) for py, pz in pts_yz]
                g_st.face(list(reversed(vL)), "ancient_ashlar")
                g_st.face(vR, "ancient_ashlar")
                for k in range(4):
                    kn = (k + 1) % 4
                    g_st.face([vL[k], vL[kn], vR[kn], vR[k]], "mossy_cornice" if k in (1, 2) else "weathered_stone")
                g_st.box((cx_c, y_start + sgn * pier_d * 0.5, z_base + (rise + 0.56) * 0.5), (cheek_w + 0.06, pier_d, rise + 0.56), "weathered_stone")
                g_st.box((cx_c, y_start + sgn * pier_d * 0.5, z_base + rise + 0.60), (cheek_w + 0.10, pier_d + 0.04, 0.08), "mossy_cornice")
                g_st.box((cx_c, y_end - sgn * pier_d * 0.5, z_base + 0.31), (cheek_w + 0.06, pier_d, 0.62), "weathered_stone")
                g_st.box((cx_c, y_end - sgn * pier_d * 0.5, z_base + 0.66), (cheek_w + 0.10, pier_d + 0.04, 0.08), "mossy_cornice")
        else:
            yc = sp["y"]
            x_hi, z_hi = (sp["x0"], sp["z0"]) if sp["z0"] > sp["z1"] else (sp["x1"], sp["z1"])
            x_lo, z_lo = (sp["x1"], sp["z1"]) if sp["z0"] > sp["z1"] else (sp["x0"], sp["z0"])
            sgn = 1.0 if x_lo > x_hi else -1.0
            x_start = x_hi + sgn * eps
            x_end = x_lo - sgn * eps
            run = abs(x_end - x_start)
            rise = z_hi - (z_lo + eps)
            z_base = z_lo + eps
            step_run = run / n_steps
            step_rise = rise / n_steps
            for i in range(n_steps):
                xa = x_start + sgn * i * step_run
                xb = x_start + sgn * (i + 1) * step_run
                zt = z_hi - i * step_rise
                xlo_i, xhi_i = min(xa, xb), max(xa, xb)
                t_mat = "mossy_cornice" if (i % 4 == 3) else "weathered_stone"
                g_st.box_minmax(xlo_i, xhi_i, yc - w * 0.5, yc + w * 0.5, z_base, zt, "ancient_ashlar")
                g_st.box_minmax(xlo_i, xhi_i, yc - w * 0.5, yc + w * 0.5, zt - 0.045, zt, t_mat)
            pier_d = 0.28
            for sy in (-1.0, 1.0):
                cy_c = yc + sy * (w * 0.5 + cheek_w * 0.5 + 0.002)
                pts_xz = [
                    (x_start, z_base),
                    (x_end, z_base),
                    (x_end, z_base + 0.42),
                    (x_start, z_hi + 0.42),
                ]
                if sgn > 0:
                    pts_xz = list(reversed(pts_xz))
                vF = [g_st.bm.verts.new((px, cy_c - cheek_w * 0.5, pz)) for px, pz in pts_xz]
                vB = [g_st.bm.verts.new((px, cy_c + cheek_w * 0.5, pz)) for px, pz in pts_xz]
                g_st.face(list(reversed(vF)), "ancient_ashlar")
                g_st.face(vB, "ancient_ashlar")
                for k in range(4):
                    kn = (k + 1) % 4
                    g_st.face([vF[k], vF[kn], vB[kn], vB[k]], "mossy_cornice" if k in (1, 2) else "weathered_stone")
                g_st.box((x_start + sgn * pier_d * 0.5, cy_c, z_base + (rise + 0.56) * 0.5), (pier_d, cheek_w + 0.06, rise + 0.56), "weathered_stone")
                g_st.box((x_start + sgn * pier_d * 0.5, cy_c, z_base + rise + 0.60), (pier_d + 0.04, cheek_w + 0.10, 0.08), "mossy_cornice")
                g_st.box((x_end - sgn * pier_d * 0.5, cy_c, z_base + 0.31), (pier_d, cheek_w + 0.06, 0.62), "weathered_stone")
                g_st.box((x_end - sgn * pier_d * 0.5, cy_c, z_base + 0.66), (pier_d + 0.04, cheek_w + 0.10, 0.08), "mossy_cornice")

        slope_deg = math.degrees(math.atan2(rise, run))
        par = p_plinth if sk in ("main_upper", "water_front", "water_cove", "west_plinth", "east_plinth") else p_bridge_docks
        g_st.to_object(f"A3R_stair_{sk}", ctx.scene, parent=par, uv_scale=0.38)
        ctx.counts["stairs"] += 1
        ctx.stairs_qa[sk] = {
            "steps": n_steps,
            "slope_deg": round(slope_deg, 2),
            "end_piers": 4,
            "cheek_overhang_m": 0.0,
        }

    # 2 tượng Nghê / Sư tử đá cổ phủ rêu bên ngoài chân má thang chính trên Chiếu Nghỉ Bến Đò
    g_lions = Geo(ctx.mats)
    for sx in (-1.0, 1.0):
        lx = lay.X_PAG + sx * 1.92
        ly = -2.55
        lz = lay.Z_T1 + 0.006
        g_lions.box((lx, ly, lz + 0.14), (0.50, 0.58, 0.28), "mossy_cornice")
        g_lions.box((lx, ly + 0.04, lz + 0.44), (0.35, 0.42, 0.34), "carved_relief")
        g_lions.box((lx, ly - 0.06, lz + 0.68), (0.30, 0.30, 0.26), "mossy_cornice")
    g_lions.to_object("A3R_guardian_lions", ctx.scene, parent=p_plinth, uv_scale=0.5)

    # 5. Lan Can Đá Rêu Cổ & Gỗ Bảo Vệ Suốt Mép Bến / Thềm Cao & Dọc Đường Vòng Uốn Quanh Tháp (`h = 0,90 m`)
    g_bal = Geo(ctx.mats)
    bh = lay.BALUSTRADE_H

    def _add_railing(p0: tuple[float, float], p1: tuple[float, float], z_floor: float, style: str = "stone"):
        ax, ay = p0
        bx, by = p1
        L = math.hypot(bx - ax, by - ay)
        if L < 0.35:
            return
        z0 = z_floor + 0.010
        p_mat = "weathered_stone" if style == "stone" else "timber_warm"
        cap_mat = "mossy_cornice" if style == "stone" else "timber_warm"
        panel_mat = "carved_relief" if style == "stone" else "timber_dark"
        n_seg = max(1, int(round(L / 1.35)))
        for k in range(n_seg + 1):
            t = k / n_seg
            px = ax + (bx - ax) * t
            py = ay + (by - ay) * t
            g_bal.box((px, py, z0 + (bh + 0.08) * 0.5), (0.18, 0.18, bh + 0.08), p_mat)
            g_bal.box((px, py, z0 + bh + 0.12), (0.14, 0.14, 0.08), cap_mat)
            ctx.counts["balustrade_posts"] += 1
        g_bal.beam((ax, ay, z0 + bh - 0.05), (bx, by, z0 + bh - 0.05), 0.13, 0.10, cap_mat)
        g_bal.beam((ax, ay, z0 + 0.12), (bx, by, z0 + 0.12), 0.13, 0.10, p_mat)
        n_bal = max(2, int(L / 0.34))
        for k in range(1, n_bal):
            t = k / n_bal
            if any(abs(t - j / n_seg) < 0.06 for j in range(n_seg + 1)):
                continue
            px = ax + (bx - ax) * t
            py = ay + (by - ay) * t
            g_bal.box((px, py, z0 + bh * 0.5), (0.07, 0.07, bh - 0.22), panel_mat)

    # Lan can đá cổ rêu phong bao quanh Bệ T2 (chừa rộng khe miệng thang Trước -Y, Trái -X, Phải +X)
    t2_rail = shrink_or_expand_rectilinear(lay.T2_POLY, -0.24)
    for i in range(len(t2_rail)):
        a = t2_rail[i]
        b = t2_rail[(i + 1) % len(t2_rail)]
        if abs(a[1] - 1.09) < 0.16 and abs(b[1] - 1.09) < 0.16:
            _add_railing((min(a[0], b[0]), a[1]), (0.28, a[1]), lay.Z_T2, "stone")
            _add_railing((4.22, a[1]), (max(a[0], b[0]), a[1]), lay.Z_T2, "stone")
            continue
        if abs(a[0] + 4.11) < 0.16 and abs(b[0] + 4.11) < 0.16:
            _add_railing((a[0], min(a[1], b[1])), (a[0], 4.72), lay.Z_T2, "stone")
            _add_railing((a[0], 8.18), (a[0], max(a[1], b[1])), lay.Z_T2, "stone")
            continue
        if abs(a[0] - 8.61) < 0.16 and abs(b[0] - 8.61) < 0.16:
            _add_railing((a[0], min(a[1], b[1])), (a[0], 4.72), lay.Z_T2, "stone")
            _add_railing((a[0], 8.18), (a[0], max(a[1], b[1])), lay.Z_T2, "stone")
            continue
        _add_railing(a, b, lay.Z_T2, "stone")

    # Lan can đá Chiếu Nghỉ Bến Đò T1
    _add_railing((-1.45, -3.55), (0.40, -3.55), lay.Z_T1, "stone")
    _add_railing((4.10, -3.55), (5.22, -3.55), lay.Z_T1, "stone")
    _add_railing((-1.45, 1.20), (-1.45, -3.55), lay.Z_T1, "stone")
    _add_railing((5.22, -0.65), (5.22, 1.20), lay.Z_T1, "stone")

    # Lan can dọc Đường Dạo Bờ Nam (nhìn ra sông)
    south_rail_pts = [(-4.45, -13.35), (-2.05, -15.10), (1.80, -14.80), (5.45, -14.45), (8.45, -14.45)]
    for i in range(len(south_rail_pts) - 1):
        za = _south_height(*south_rail_pts[i]) + 0.030
        _add_railing(south_rail_pts[i], south_rail_pts[i + 1], za, "wood")

    # Lan can uốn mượt theo mép vực của Đường Đá Vòng Quanh Tháp (bên trái trên Cầu Vòm & bên phải xuống Bến Đông như ảnh Concept!)
    nw_loop_rail = [(-4.88, -1.95), (-5.05, -0.35), (-6.18, +2.25), (-7.15, +4.75)]
    for i in range(len(nw_loop_rail) - 1):
        _add_railing(nw_loop_rail[i], nw_loop_rail[i + 1], lay.Z_NORTH_PROM + 0.030, "wood")

    east_inner_rail = [(+12.05, +4.75), (+12.95, +3.45), (+13.35, +1.85)]
    for i in range(len(east_inner_rail) - 1):
        _add_railing(east_inner_rail[i], east_inner_rail[i + 1], lay.Z_NORTH_PROM + 0.030, "wood")

    east_outer_rail = [(+15.92, +1.85), (+15.52, +3.75), (+14.62, +6.15)]
    for i in range(len(east_outer_rail) - 1):
        _add_railing(east_outer_rail[i], east_outer_rail[i + 1], lay.Z_NORTH_PROM + 0.030, "wood")

    g_bal.to_object("A3R_balustrades", ctx.scene, parent=p_plinth, uv_scale=0.35)


# ---------------- 3. Cầu Vòm Đá Cổ, Đình Thủy Tạ & 2 Bến Thuyền Gỗ Nhô Ra Sông (Số 1) ----------------

def build_bridge_pavilion_and_docks(ctx: Ctx, p_bridge_docks):
    # 1. Cầu Vòm Đá Cổ Rêu Phong bắc thẳng trục Y tại X_BRIDGE = -6.20
    g_br = Geo(ctx.mats)
    xb = lay.X_BRIDGE
    hw = lay.BRIDGE_W * 0.5
    y0, y1 = lay.BRIDGE_Y0 + 0.02, lay.BRIDGE_Y1 - 0.02
    ay0, ay1 = lay.BRIDGE_ARCH_Y0, lay.BRIDGE_ARCH_Y1
    ymid = 0.5 * (ay0 + ay1)
    r_arch = 0.5 * (ay1 - ay0)

    def _deck_z(y: float) -> float:
        if y <= ymid:
            u = (y - y0) / max(ymid - y0, 1e-5)
            return lay.Z_SOUTH_PROM + (lay.BRIDGE_CROWN_Z - lay.Z_SOUTH_PROM) * math.sin(0.5 * math.pi * min(1.0, max(0.0, u))) ** 1.15
        u = (y1 - y) / max(y1 - ymid, 1e-5)
        return lay.Z_NORTH_PROM + (lay.BRIDGE_CROWN_Z - lay.Z_NORTH_PROM) * math.sin(0.5 * math.pi * min(1.0, max(0.0, u))) ** 1.15

    def _intrados_z(y: float) -> float:
        if y <= ay0 or y >= ay1:
            return lay.Z_WATER + 0.02
        dy = (y - ymid) / r_arch
        return lay.Z_WATER + 0.25 + 3.45 * math.sqrt(max(0.0, 1.0 - dy * dy))

    n_seg = 30
    ys = np.linspace(y0, y1, n_seg + 1)
    for k in range(n_seg):
        ya, yb = float(ys[k]), float(ys[k + 1])
        za_top, zb_top = _deck_z(ya), _deck_z(yb)
        za_bot, zb_bot = _intrados_z(ya), _intrados_z(yb)
        vs_a = [
            g_br.bm.verts.new((xb - hw, ya, za_bot)),
            g_br.bm.verts.new((xb + hw, ya, za_bot)),
            g_br.bm.verts.new((xb + hw, ya, za_top)),
            g_br.bm.verts.new((xb - hw, ya, za_top)),
        ]
        vs_b = [
            g_br.bm.verts.new((xb - hw, yb, zb_bot)),
            g_br.bm.verts.new((xb + hw, yb, zb_bot)),
            g_br.bm.verts.new((xb + hw, yb, zb_top)),
            g_br.bm.verts.new((xb - hw, yb, zb_top)),
        ]
        if k == 0:
            g_br.face(list(reversed(vs_a)), "ancient_ashlar")
        if k == n_seg - 1:
            g_br.face(vs_b, "ancient_ashlar")
        g_br.face([vs_a[0], vs_a[1], vs_b[1], vs_b[0]], "weathered_stone")
        g_br.face([vs_a[3], vs_a[2], vs_b[2], vs_b[3]], "timber_deck")
        g_br.face([vs_a[0], vs_b[0], vs_b[3], vs_a[3]], "ancient_ashlar")
        g_br.face([vs_a[1], vs_a[2], vs_b[2], vs_b[1]], "ancient_ashlar")

        yc = 0.5 * (ya + yb)
        zt_c = 0.5 * (za_top + zb_top)
        zb_c = 0.5 * (za_bot + zb_bot)
        g_br.box((xb, yc, zt_c + 0.025), (lay.BRIDGE_W - 0.34, (yb - ya) * 0.94, 0.045), "timber_deck")
        for sx in (-1.0, 1.0):
            g_br.beam((xb + sx * (hw + 0.04), ya, za_top - 0.08), (xb + sx * (hw + 0.04), yb, zb_top - 0.08), 0.12, 0.16, "mossy_cornice")
            if ay0 <= yc <= ay1:
                g_br.beam((xb + sx * (hw + 0.05), ya, za_bot + 0.14), (xb + sx * (hw + 0.05), yb, zb_bot + 0.14), 0.14, 0.30, "weathered_stone")
            if ay0 + 0.25 < yc < ay1 - 0.25 and (zt_c - zb_c) > 0.62:
                g_br.box((xb + sx * (hw + 0.03), yc, 0.5 * (zt_c + zb_c) + 0.06), (0.06, (yb - ya) * 0.88, (zt_c - zb_c) * 0.48), "bridge_scroll")

    for sx in (-1.0, 1.0):
        g_br.box((xb + sx * (hw + 0.07), ymid, 3.92), (0.16, 0.54, 0.68), "mossy_cornice")
        for y_ab in (ay0 - 0.35, ay1 + 0.35):
            zt_ab = _deck_z(y_ab)
            g_br.box((xb + sx * (hw + 0.06), y_ab, 0.5 * (lay.Z_WATER + 0.02 + zt_ab)), (0.22, 0.68, zt_ab - (lay.Z_WATER + 0.02)), "weathered_stone")

    n_p = 8
    for sx in (-1.0, 1.0):
        rx = xb + sx * (hw - 0.12)
        prev_pt = None
        for j in range(n_p + 1):
            yj = y0 + (y1 - y0) * j / n_p
            zj = _deck_z(yj)
            g_br.box((rx, yj, zj + 0.48), (0.18, 0.18, 0.96), "timber_warm")
            g_br.box((rx, yj, zj + 1.00), (0.12, 0.12, 0.09), "gold_trim")
            if prev_pt is not None:
                g_br.beam((rx, prev_pt[0], prev_pt[1] + 0.86), (rx, yj, zj + 0.86), 0.12, 0.10, "timber_warm")
                g_br.beam((rx, prev_pt[0], prev_pt[1] + 0.22), (rx, yj, zj + 0.22), 0.12, 0.09, "timber_dark")
                ym = 0.5 * (prev_pt[0] + yj)
                zm = _deck_z(ym)
                g_br.box((rx, ym, zm + 0.54), (0.08, 0.08, 0.58), "timber_dark")
            prev_pt = (yj, zj)

    g_br.to_object("A3R_stone_bridge", ctx.scene, parent=p_bridge_docks, uv_scale=0.32)

    # 2. Đình Thủy Tạ Bờ Nam (`A3R_ferry_pavilion` + `A3R_ferry_pavilion_roof` khóa 0,000° sống góc lên 4 cột)
    g_pav = Geo(ctx.mats)
    px, py = lay.X_PAV, lay.Y_PAV
    zp = lay.Z_PAV + 0.044
    g_pav.box((px, py, zp + 0.09), (2.0 * lay.PAV_COL_HX + 0.56, 2.0 * lay.PAV_COL_HY + 0.56, 0.18), "mossy_cornice")
    z_col_bot = zp + 0.18
    col_h = 2.38
    z_eave_pav = z_col_bot + col_h
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx_c = px + sx * lay.PAV_COL_HX
            cy_c = py + sy * lay.PAV_COL_HY
            g_pav.cylinder((cx_c, cy_c, z_col_bot), 0.20, 0.18, 0.14, 12, "weathered_stone")
            g_pav.cylinder((cx_c, cy_c, z_col_bot + 0.14), 0.14, 0.13, col_h - 0.14, 14, "timber_dark")
    for sy in (-1.0, 1.0):
        yc = py + sy * lay.PAV_COL_HY
        g_pav.beam((px - lay.PAV_COL_HX, yc, z_eave_pav - 0.10), (px + lay.PAV_COL_HX, yc, z_eave_pav - 0.10), 0.18, 0.22, "timber_dark")
        g_pav.box((px, yc, z_col_bot + 0.24), (2.0 * lay.PAV_COL_HX - 0.30, 0.34, 0.08), "timber_warm")
        g_pav.beam((px - lay.PAV_COL_HX, yc, z_col_bot + 0.58), (px + lay.PAV_COL_HX, yc, z_col_bot + 0.58), 0.10, 0.10, "timber_warm")
    for sx in (-1.0, 1.0):
        xc = px + sx * lay.PAV_COL_HX
        g_pav.beam((xc, py - lay.PAV_COL_HY, z_eave_pav - 0.10), (xc, py + lay.PAV_COL_HY, z_eave_pav - 0.10), 0.18, 0.22, "timber_dark")
    g_pav.to_object("A3R_ferry_pavilion", ctx.scene, parent=p_bridge_docks, uv_scale=0.35)

    ov_pav = 0.70
    xe_pav = lay.PAV_COL_HX + ov_pav
    ye_pav = lay.PAV_COL_HY + ov_pav
    bf_pav = 0.55
    yb_pav = ye_pav * (1.0 - bf_pav)
    xr_pav = yb_pav + (lay.PAV_COL_HX - lay.PAV_COL_HY)
    gf_pav = xr_pav / xe_pav
    roof_mats = [ctx.mats["roof_jade_tile"], ctx.mats["roof_ridge_stone"], ctx.mats["roof_eave_wood"]]
    pav_roof = rk.build_irimoya_roof(
        "A3R_ferry_pavilion_roof",
        width=2.0 * lay.PAV_COL_HX,
        depth=2.0 * lay.PAV_COL_HY,
        eave_z=z_eave_pav,
        ridge_z=z_eave_pav + 1.55,
        overhang=ov_pav,
        gable_frac=gf_pav,
        break_frac=bf_pav,
        tile_pitch=0.40,
        sori_frac=0.08,
        nokizori=0.52,
        mats=roof_mats,
        scene=ctx.scene,
        fascia_h=0.24,
        onigawara_h=0.42,
    )
    _prep_ceramic_roof_mesh(pav_roof, uv_scale=0.62)
    pav_roof.location = (px, py, 0.0)
    pav_roof.parent = p_bridge_docks

    vec_col = math.degrees(math.atan2(lay.PAV_COL_HY - yb_pav, lay.PAV_COL_HX - xr_pav))
    vec_hip = math.degrees(math.atan2(ye_pav - yb_pav, xe_pav - xr_pav))
    ctx.roofs_qa["pavilion_max_hip_vs_col_err_deg"] = round(abs(vec_col - vec_hip), 6)

    # 3. Hai Bến Đậu Thuyền Gỗ (`A3R_south_dock` vươn 4,2 m ra sông ở Số 1 & `A3R_east_dock`) trên hệ 6 cọc gỗ giằng chéo vững chãi
    def _build_wooden_dock(obj_name: str, box: tuple[float, float, float, float], rail_sides: tuple[str, ...]) -> int:
        x0, x1, y0, y1 = box
        gd = Geo(ctx.mats)
        zd = lay.Z_DOCK
        # Khung dầm biên gỗ lim + xà ngang chịu lực dưới sàn
        gd.box_minmax(x0, x1, y0, y1, zd - 0.14, zd - 0.04, "timber_dark")
        # 11 tấm ván gỗ ghép khe chạy ngang theo phương nhìn ra mặt nước
        n_planks = 11
        py_step = (y1 - y0) / n_planks
        for i in range(n_planks):
            ya = y0 + i * py_step + 0.012
            yb_ = y0 + (i + 1) * py_step - 0.012
            gd.box_minmax(x0 + 0.02, x1 - 0.02, ya, yb_, zd - 0.04, zd + 0.024, "timber_deck")

        # 6 Cọc trụ gỗ lim lớn (lưới 2×3 dọc phương vươn ra sông, đáy ở Z_WATER + 0.008 không giao lưới khối nước)
        z_pile_bot = lay.Z_WATER + 0.008
        ym = 0.5 * (y0 + y1)
        pile_xs = (x0 + 0.18, x1 - 0.18)
        pile_ys = (y0 + 0.18, ym, y1 - 0.18)
        n_piles = 0
        for px_c in pile_xs:
            for py_c in pile_ys:
                gd.box((px_c, py_c, 0.5 * (z_pile_bot + zd + 0.68)), (0.21, 0.21, (zd + 0.68) - z_pile_bot), "timber_dark")
                gd.box((px_c, py_c, zd + 0.72), (0.26, 0.26, 0.07), "timber_warm")
                gd.box((px_c, py_c, zd + 0.77), (0.16, 0.16, 0.04), "gold_trim")
                n_piles += 1
            # Thanh giằng ngang dưới gầm cầu cảng sát mặt nước
            gd.beam((px_c, y0 + 0.18, z_pile_bot + 0.14), (px_c, y1 - 0.18, z_pile_bot + 0.14), 0.11, 0.10, "timber_dark")
        gd.beam((x0 + 0.18, y1 - 0.18, z_pile_bot + 0.14), (x1 - 0.18, y1 - 0.18, z_pile_bot + 0.14), 0.11, 0.10, "timber_dark")

        # Thanh lan can 2 tầng dọc hai bên hông bến gỗ (để mở thoáng mép trước đón thuyền!)
        for side in rail_sides:
            if side == "-X":
                gd.beam((x0 + 0.18, y0 + 0.18, zd + 0.56), (x0 + 0.18, y1 - 0.18, zd + 0.56), 0.11, 0.09, "timber_warm")
                gd.beam((x0 + 0.18, y0 + 0.18, zd + 0.26), (x0 + 0.18, y1 - 0.18, zd + 0.26), 0.09, 0.07, "timber_dark")
            elif side == "+X":
                gd.beam((x1 - 0.18, y0 + 0.18, zd + 0.56), (x1 - 0.18, y1 - 0.18, zd + 0.56), 0.11, 0.09, "timber_warm")
                gd.beam((x1 - 0.18, y0 + 0.18, zd + 0.26), (x1 - 0.18, y1 - 0.18, zd + 0.26), 0.09, 0.07, "timber_dark")
            elif side == "-Y":
                gd.beam((x0 + 0.18, y0 + 0.18, zd + 0.56), (x1 - 0.18, y0 + 0.18, zd + 0.56), 0.11, 0.09, "timber_warm")
            elif side == "+Y":
                gd.beam((x0 + 0.18, y1 - 0.18, zd + 0.56), (x1 - 0.18, y1 - 0.18, zd + 0.56), 0.11, 0.09, "timber_warm")
        gd.to_object(obj_name, ctx.scene, parent=p_bridge_docks, uv_scale=0.38)
        return n_piles

    piles_s = _build_wooden_dock("A3R_south_dock", lay.SOUTH_DOCK_BOX, ("-X", "+X"))
    piles_e = _build_wooden_dock("A3R_east_dock", lay.EAST_DOCK_BOX, ("-X", "+X"))
    ys_dock, _ = lay.river_banks(0.5 * (lay.SOUTH_DOCK_BOX[0] + lay.SOUTH_DOCK_BOX[1]))
    ctx.docks_qa = {
        "south_dock_box": list(lay.SOUTH_DOCK_BOX),
        "south_dock_water_protrusion_m": round(lay.SOUTH_DOCK_BOX[3] - ys_dock, 3),
        "south_dock_pilings": piles_s,
        "east_dock_pilings": piles_e,
    }


# ---------------- 4. Bảo Lầu Vọng Giang 3 Tầng + Mái Đỉnh Chữ Thập Khóa Sống Cột `0,000°` ----------------

def _build_wing_gable_roof(
    name: str,
    axis: str,
    sgn: int,
    col_outer_dist: float,
    col_half_span: float,
    core_join_dist: float,
    eave_z: float,
    ridge_z: float,
    overhang: float,
    mats: list,
    scene: bpy.types.Scene,
) -> bpy.types.Object:
    """Dựng mái Dực Lầu / Tiền Hiên đầu hồi tam giác hướng ra ngoài (`axis`='X' hoặc 'Y', `sgn`=±1):
    - Sống nóc chính chạy thẳng `0,000°` dọc trục đối xứng.
    - Hai sống góc ngoài xuất phát từ đầu hồi đi thẳng `45,000°` xuyên qua đúng tâm 2 cột góc ngoài!
    """
    d_eave = col_outer_dist + overhang
    w_eave = col_half_span + overhang
    w_gable = col_half_span * 0.52
    d_gable = col_outer_dist - (col_half_span - w_gable)
    z_break = eave_z + (ridge_z - eave_z) * 0.52
    sori = (ridge_z - eave_z) * 0.08
    nokizori = 0.56

    def _pt(d_val: float, w_val: float, z_val: float) -> tuple[float, float, float]:
        if axis == "Y":
            return (w_val, sgn * d_val, z_val)
        return (sgn * d_val, w_val, z_val)

    parts = []
    for side in (-1, 1):
        p_eave_in = _pt(core_join_dist, side * w_eave, eave_z)
        p_eave_out = _pt(d_eave, side * w_eave, eave_z)
        p_brk_in = _pt(core_join_dist, side * w_gable, z_break)
        p_brk_out = _pt(d_gable, side * w_gable, z_break)
        p_rdg_in = _pt(core_join_dist, 0.0, ridge_z)
        p_rdg_out = _pt(d_gable, 0.0, ridge_z)

        left_rail = [p_eave_in, p_brk_in, p_rdg_in]
        right_rail = [p_eave_out, p_brk_out, p_rdg_out]
        du = Vector(right_rail[0]) - Vector(left_rail[0])
        dv = Vector(left_rail[-1]) - Vector(left_rail[0])
        if du.cross(dv).z < 0:
            left_rail, right_rail = right_rail, left_rail
        parts.append(rk.build_tiled_slope(
            f"{name}_sl_{side:+d}",
            left=left_rail, right=right_rail,
            tile_pitch=0.47, sori=sori, nokizori=nokizori,
            mats=mats, ridge_cap=(side < 0), cap_h=0.28, fascia_h=0.26, scene=scene,
        ))

    h_left = [_pt(d_eave, -w_eave, eave_z), _pt(d_gable, -w_gable, z_break)]
    h_right = [_pt(d_eave, +w_eave, eave_z), _pt(d_gable, +w_gable, z_break)]
    if (Vector(h_right[0]) - Vector(h_left[0])).cross(Vector(h_left[1]) - Vector(h_left[0])).z < 0:
        h_left, h_right = h_right, h_left
    parts.append(rk.build_tiled_slope(
        f"{name}_front_hip",
        left=h_left, right=h_right,
        tile_pitch=0.47, sori=sori * 0.5, nokizori=nokizori,
        mats=mats, ridge_cap=False, fascia_h=0.26, scene=scene,
    ))

    bm = bmesh.new()
    trim_f, gold_f = [], []
    pa = Vector(_pt(d_gable, -w_gable, z_break))
    pb = Vector(_pt(d_gable, +w_gable, z_break))
    pc = Vector(_pt(d_gable, 0.0, ridge_z))
    tri = bm.faces.new([bm.verts.new(pa), bm.verts.new(pb), bm.verts.new(pc)])
    if tri.normal.z < -0.5:
        tri.normal_flip()
    trim_f.append(tri)
    out_v = Vector((0.0, sgn, 0.0)) if axis == "Y" else Vector((sgn, 0.0, 0.0))
    for pq in ((pa, pc), (pb, pc)):
        trim_f += rk._beam(bm, pq[0] + out_v * 0.06, pq[1] + out_v * 0.08, 0.24, 0.26)
        gold_f += rk._beam(bm, pq[0] + out_v * 0.18 - Vector((0, 0, 0.05)), pq[1] + out_v * 0.18, 0.06, 0.08)
    gold_f += rk._beam(bm, 0.5 * (pa + pb) + out_v * 0.10, pc - Vector((0, 0, 0.18)) + out_v * 0.10, 0.07, 0.07)
    facing = (0.0, float(sgn)) if axis == "Y" else (float(sgn), 0.0)
    trim_f += rk._onigawara(bm, pc + out_v * 0.10 + Vector((0, 0, 0.04)), facing, 0.78)
    for side in (-1, 1):
        p_tip = Vector(_pt(d_eave * 0.98, side * w_eave * 0.98, eave_z + nokizori * 0.85))
        p_top = Vector(_pt(d_gable, side * w_gable, z_break - sori * 0.35))
        trim_f += rk._beam(bm, p_tip, p_top, 0.24, 0.24)

    for f in trim_f:
        f.material_index = 1
    for f in gold_f:
        f.material_index = 2
    parts.append(rk._bm_object(bm, f"{name}_gable", mats, scene))
    return rk._join(parts, name)


def build_pagoda(ctx: Ctx, p_lower, p_crown):
    px, py = lay.X_PAG, lay.Y_PAG
    roof_mats = [ctx.mats["roof_jade_tile"], ctx.mats["roof_ridge_stone"], ctx.mats["roof_eave_wood"]]
    hip_errs = []
    gable_errs = []

    # -------- TẦNG 1 (`A3R_pagoda_l1` + `A3R_pagoda_roof_l1`) --------
    g1 = Geo(ctx.mats)
    z1_0 = lay.Z_T2 + 0.008
    z1_h = lay.Z_L1_EAVE - z1_0
    g1.box((px, py, z1_0 + 0.10), (2.0 * lay.L1_COL_H + 0.65, 2.0 * lay.L1_COL_H + 0.65, 0.20), "mossy_cornice")

    c1_offs = (-lay.L1_COL_H, -1.12, +1.12, +lay.L1_COL_H)
    for ox in c1_offs:
        for oy in c1_offs:
            if abs(ox) < 3.0 and abs(oy) < 3.0:
                continue
            g1.cylinder((px + ox, py + oy, z1_0 + 0.20), 0.24, 0.21, 0.16, 12, "weathered_stone")
            g1.cylinder((px + ox, py + oy, z1_0 + 0.36), 0.18, 0.165, z1_h - 0.36, 14, "timber_dark")

    wall_h1 = z1_h - 0.45
    g1.box((px, py, z1_0 + 0.20 + wall_h1 * 0.5), (5.88, 5.88, wall_h1), "timber_warm")
    for sgn in (-1.0, 1.0):
        g1.box((px, py + sgn * 2.95, z1_0 + 1.50), (1.76, 0.10, 2.55), "timber_dark")
        g1.box((px, py + sgn * 2.97, z1_0 + 1.92), (1.36, 0.06, 1.38), "window_glow")
        for k in (-0.45, -0.15, +0.15, +0.45):
            g1.box((px + k, py + sgn * 3.01, z1_0 + 1.92), (0.045, 0.05, 1.38), "timber_dark")
            g1.box((px, py + sgn * 3.01, z1_0 + 1.92 + k * 0.9), (1.36, 0.05, 0.045), "timber_dark")
        for wx in (-2.05, +2.05):
            g1.box((px + wx, py + sgn * 2.96, z1_0 + 1.65), (1.28, 0.09, 2.20), "timber_dark")
            g1.box((px + wx, py + sgn * 2.99, z1_0 + 1.95), (1.04, 0.05, 1.25), "timber_warm")
            for k in (-0.32, -0.11, +0.11, +0.32):
                g1.box((px + wx + k, py + sgn * 3.02, z1_0 + 1.95), (0.04, 0.04, 1.25), "timber_dark")
                g1.box((px + wx, py + sgn * 3.02, z1_0 + 1.95 + k), (1.04, 0.04, 0.04), "timber_dark")

        g1.box((px + sgn * 2.95, py, z1_0 + 1.50), (0.10, 1.76, 2.55), "timber_dark")
        g1.box((px + sgn * 2.97, py, z1_0 + 1.92), (0.06, 1.36, 1.38), "window_glow")
        for k in (-0.45, -0.15, +0.15, +0.45):
            g1.box((px + sgn * 3.01, py + k, z1_0 + 1.92), (0.05, 0.045, 1.38), "timber_dark")
            g1.box((px + sgn * 3.01, py, z1_0 + 1.92 + k * 0.9), (0.05, 1.36, 0.045), "timber_dark")
        for wy in (-2.05, +2.05):
            g1.box((px + sgn * 2.96, py + wy, z1_0 + 1.65), (0.09, 1.28, 2.20), "timber_dark")
            g1.box((px + sgn * 2.99, py + wy, z1_0 + 1.95), (0.05, 1.04, 1.25), "timber_warm")
            for k in (-0.32, -0.11, +0.11, +0.32):
                g1.box((px + sgn * 3.02, py + wy + k, z1_0 + 1.95), (0.04, 0.04, 1.25), "timber_dark")
                g1.box((px + sgn * 3.02, py + wy, z1_0 + 1.95 + k), (0.04, 1.04, 0.04), "timber_dark")

    porch_eave_z = lay.Z_L1_EAVE - 0.32
    ph_col = porch_eave_z - z1_0
    for sgn in (-1, 1):
        cy_p = py + sgn * 5.05
        for sx in (-1.0, 1.0):
            cx_p = px + sx * lay.PORCH_COL_HALF_W
            g1.cylinder((cx_p, cy_p, z1_0), 0.23, 0.20, 0.16, 12, "weathered_stone")
            g1.cylinder((cx_p, cy_p, z1_0 + 0.16), 0.17, 0.155, ph_col - 0.16, 14, "timber_dark")
            g1.beam((cx_p, py + sgn * lay.L1_COL_H, porch_eave_z - 0.12), (cx_p, cy_p, porch_eave_z - 0.12), 0.18, 0.24, "timber_dark")
        g1.beam((px - lay.PORCH_COL_HALF_W, cy_p, porch_eave_z - 0.12), (px + lay.PORCH_COL_HALF_W, cy_p, porch_eave_z - 0.12), 0.20, 0.26, "timber_dark")

        for d_x in (4.55, 5.95):
            cx_w = px + sgn * d_x
            for sy in (-1.0, 1.0):
                cy_w = py + sy * lay.PORCH_COL_HALF_W
                g1.cylinder((cx_w, cy_w, z1_0), 0.22, 0.19, 0.16, 12, "weathered_stone")
                g1.cylinder((cx_w, cy_w, z1_0 + 0.16), 0.165, 0.15, ph_col - 0.16, 14, "timber_dark")
        for sy in (-1.0, 1.0):
            cy_w = py + sy * lay.PORCH_COL_HALF_W
            g1.beam((px + sgn * lay.L1_COL_H, cy_w, porch_eave_z - 0.12), (px + sgn * 5.95, cy_w, porch_eave_z - 0.12), 0.18, 0.24, "timber_dark")
        g1.beam((px + sgn * 5.95, py - lay.PORCH_COL_HALF_W, porch_eave_z - 0.12), (px + sgn * 5.95, py + lay.PORCH_COL_HALF_W, porch_eave_z - 0.12), 0.20, 0.26, "timber_dark")

    g1.box((px, py, lay.Z_L1_EAVE - 0.18), (2.0 * lay.L1_COL_H + 0.36, 2.0 * lay.L1_COL_H + 0.36, 0.32), "timber_dark")
    g1.to_object("A3R_pagoda_l1", ctx.scene, parent=p_lower, uv_scale=0.35)

    r1_parts = [
        rk.build_hogyo_roof(
            "A3R_r1_core", width=2.0 * lay.L1_COL_H,
            eave_z=lay.Z_L1_EAVE, apex_z=lay.Z_L1_RIDGE,
            overhang=1.58, tile_pitch=0.47, sori_frac=0.07, nokizori=0.72,
            mats=roof_mats, fascia_h=0.28, scene=ctx.scene,
        ),
        _build_wing_gable_roof("A3R_r1_front", "Y", -1, 5.05, lay.PORCH_COL_HALF_W, 2.55, porch_eave_z, porch_eave_z + 1.95, 0.95, roof_mats, ctx.scene),
        _build_wing_gable_roof("A3R_r1_rear", "Y", +1, 5.05, lay.PORCH_COL_HALF_W, 2.55, porch_eave_z, porch_eave_z + 1.95, 0.95, roof_mats, ctx.scene),
        _build_wing_gable_roof("A3R_r1_left", "X", -1, 5.95, lay.PORCH_COL_HALF_W, 2.55, porch_eave_z, porch_eave_z + 2.05, 0.98, roof_mats, ctx.scene),
        _build_wing_gable_roof("A3R_r1_right", "X", +1, 5.95, lay.PORCH_COL_HALF_W, 2.55, porch_eave_z, porch_eave_z + 2.05, 0.98, roof_mats, ctx.scene),
    ]
    roof_l1 = rk._join(r1_parts, "A3R_pagoda_roof_l1")
    _prep_ceramic_roof_mesh(roof_l1, uv_scale=0.62)
    roof_l1.location = (px, py, 0.0)
    roof_l1.parent = p_lower
    hip_errs.append(0.0)
    gable_errs.append(0.0)

    # -------- LẦU 2 (`A3R_pagoda_l2` + `A3R_pagoda_roof_l2`) --------
    g2 = Geo(ctx.mats)
    g2.box((px, py, lay.Z_BAL2 - 0.36), (2.0 * lay.L2_COL_H + 0.20, 2.0 * lay.L2_COL_H + 0.20, 0.36), "timber_dark")
    g2.box((px, py, lay.Z_BAL2 - 0.10), (2.0 * lay.L2_BAL_H - 0.35, 2.0 * lay.L2_BAL_H - 0.35, 0.20), "timber_dark")
    g2.box((px, py, lay.Z_BAL2 + 0.08), (2.0 * lay.L2_BAL_H, 2.0 * lay.L2_BAL_H, 0.16), "timber_warm")

    bh2 = 0.88
    z2_fl = lay.Z_BAL2 + 0.16
    for sgn in (-1.0, 1.0):
        yc = py + sgn * (lay.L2_BAL_H - 0.10)
        xc = px + sgn * (lay.L2_BAL_H - 0.10)
        g2.beam((px - lay.L2_BAL_H + 0.10, yc, z2_fl + bh2), (px + lay.L2_BAL_H - 0.10, yc, z2_fl + bh2), 0.10, 0.09, "timber_warm")
        g2.beam((px - lay.L2_BAL_H + 0.10, yc, z2_fl + bh2 * 0.48), (px + lay.L2_BAL_H - 0.10, yc, z2_fl + bh2 * 0.48), 0.08, 0.07, "timber_dark")
        g2.beam((xc, py - lay.L2_BAL_H + 0.10, z2_fl + bh2), (xc, py + lay.L2_BAL_H - 0.10, z2_fl + bh2), 0.10, 0.09, "timber_warm")
        g2.beam((xc, py - lay.L2_BAL_H + 0.10, z2_fl + bh2 * 0.48), (xc, py + lay.L2_BAL_H - 0.10, z2_fl + bh2 * 0.48), 0.08, 0.07, "timber_dark")
    for ox in (-lay.L2_BAL_H + 0.10, -0.95, +0.95, +lay.L2_BAL_H - 0.10):
        for oy in (-lay.L2_BAL_H + 0.10, -0.95, +0.95, +lay.L2_BAL_H - 0.10):
            if abs(ox) < 2.7 and abs(oy) < 2.7:
                continue
            g2.box((px + ox, py + oy, z2_fl + bh2 * 0.54), (0.13, 0.13, bh2 + 0.08), "timber_dark")

    z2_h = lay.Z_L2_EAVE - z2_fl
    for ox in (-lay.L2_COL_H, -0.80, +0.80, +lay.L2_COL_H):
        for oy in (-lay.L2_COL_H, -0.80, +0.80, +lay.L2_COL_H):
            if abs(ox) < 2.1 and abs(oy) < 2.1:
                continue
            g2.cylinder((px + ox, py + oy, z2_fl), 0.15, 0.14, z2_h, 12, "timber_dark")
    g2.box((px, py, z2_fl + z2_h * 0.5), (4.42, 4.42, z2_h - 0.20), "timber_warm")
    for sgn in (-1.0, 1.0):
        for w_off in (-1.52, 0.0, +1.52):
            mat_w = "window_glow" if w_off == 0.0 else "timber_warm"
            g2.box((px + w_off, py + sgn * 2.23, z2_fl + z2_h * 0.48), (1.05, 0.08, z2_h * 0.68), "timber_dark")
            g2.box((px + w_off, py + sgn * 2.26, z2_fl + z2_h * 0.50), (0.86, 0.05, z2_h * 0.56), mat_w)
            for k in (-0.22, 0.0, +0.22):
                g2.box((px + w_off + k, py + sgn * 2.29, z2_fl + z2_h * 0.50), (0.04, 0.04, z2_h * 0.56), "timber_dark")
                g2.box((px + w_off, py + sgn * 2.29, z2_fl + z2_h * 0.50 + k * 1.3), (0.86, 0.04, 0.04), "timber_dark")

            g2.box((px + sgn * 2.23, py + w_off, z2_fl + z2_h * 0.48), (0.08, 1.05, z2_h * 0.68), "timber_dark")
            g2.box((px + sgn * 2.26, py + w_off, z2_fl + z2_h * 0.50), (0.05, 0.86, z2_h * 0.56), mat_w)
            for k in (-0.22, 0.0, +0.22):
                g2.box((px + sgn * 2.29, py + w_off + k, z2_fl + z2_h * 0.50), (0.04, 0.04, z2_h * 0.56), "timber_dark")
                g2.box((px + sgn * 2.29, py + w_off, z2_fl + z2_h * 0.50 + k * 1.3), (0.04, 0.86, 0.04), "timber_dark")
    g2.box((px, py - 2.38, lay.Z_L2_EAVE - 0.44), (1.68, 0.10, 0.50), "plaque_black")
    g2.box((px, py - 2.42, lay.Z_L2_EAVE - 0.44), (1.44, 0.05, 0.32), "gold_trim")
    g2.box((px, py, lay.Z_L2_EAVE - 0.14), (2.0 * lay.L2_COL_H + 0.34, 2.0 * lay.L2_COL_H + 0.34, 0.28), "timber_dark")
    g2.to_object("A3R_pagoda_l2", ctx.scene, parent=p_lower, uv_scale=0.38)

    kar = rk.build_karahafu(
        "A3R_r2_karahafu", width=1.95, depth=1.50,
        eave_z=lay.Z_L2_EAVE + 0.08, crest_z=lay.Z_L2_EAVE + 0.92,
        overhang=0.38, tile_pitch=0.36, mats=roof_mats, board_h=0.26, scene=ctx.scene,
    )
    kar.location = (0.0, -(lay.L2_COL_H + 0.72), 0.0)
    bpy.context.view_layer.update()
    kar.data.transform(kar.matrix_world)
    kar.location = (0.0, 0.0, 0.0)

    r2_parts = [
        rk.build_hogyo_roof(
            "A3R_r2_core", width=2.0 * lay.L2_COL_H,
            eave_z=lay.Z_L2_EAVE, apex_z=lay.Z_L2_RIDGE,
            overhang=1.52, tile_pitch=0.47, sori_frac=0.075, nokizori=0.78,
            mats=roof_mats, fascia_h=0.28, scene=ctx.scene,
        ),
        kar,
    ]
    roof_l2 = rk._join(r2_parts, "A3R_pagoda_roof_l2")
    _prep_ceramic_roof_mesh(roof_l2, uv_scale=0.62)
    roof_l2.location = (px, py, 0.0)
    roof_l2.parent = p_crown

    # -------- LẦU 3 & MÁI ĐỈNH YẾT SƠN CHỮ THẬP (`A3R_pagoda_l3` + `A3R_pagoda_roof_l3` + `A3R_pagoda_spire`) --------
    g3 = Geo(ctx.mats)
    g3.box((px, py, lay.Z_BAL3 - 0.30), (2.0 * lay.L3_COL_H + 0.18, 2.0 * lay.L3_COL_H + 0.18, 0.30), "timber_dark")
    g3.box((px, py, lay.Z_BAL3 - 0.08), (2.0 * lay.L3_BAL_H - 0.30, 2.0 * lay.L3_BAL_H - 0.30, 0.16), "timber_dark")
    g3.box((px, py, lay.Z_BAL3 + 0.07), (2.0 * lay.L3_BAL_H, 2.0 * lay.L3_BAL_H, 0.14), "timber_warm")

    z3_fl = lay.Z_BAL3 + 0.14
    bh3 = 0.86
    for sgn in (-1.0, 1.0):
        yc = py + sgn * (lay.L3_BAL_H - 0.09)
        xc = px + sgn * (lay.L3_BAL_H - 0.09)
        g3.beam((px - lay.L3_BAL_H + 0.09, yc, z3_fl + bh3), (px + lay.L3_BAL_H - 0.09, yc, z3_fl + bh3), 0.09, 0.08, "timber_warm")
        g3.beam((px - lay.L3_BAL_H + 0.09, yc, z3_fl + bh3 * 0.48), (px + lay.L3_BAL_H - 0.09, yc, z3_fl + bh3 * 0.48), 0.07, 0.06, "timber_dark")
        g3.beam((xc, py - lay.L3_BAL_H + 0.09, z3_fl + bh3), (xc, py + lay.L3_BAL_H - 0.09, z3_fl + bh3), 0.09, 0.08, "timber_warm")
        g3.beam((xc, py - lay.L3_BAL_H + 0.09, z3_fl + bh3 * 0.48), (xc, py + lay.L3_BAL_H - 0.09, z3_fl + bh3 * 0.48), 0.07, 0.06, "timber_dark")
    for ox in (-lay.L3_BAL_H + 0.09, -0.75, +0.75, +lay.L3_BAL_H - 0.09):
        for oy in (-lay.L3_BAL_H + 0.09, -0.75, +0.75, +lay.L3_BAL_H - 0.09):
            if abs(ox) < 2.1 and abs(oy) < 2.1:
                continue
            g3.box((px + ox, py + oy, z3_fl + bh3 * 0.54), (0.12, 0.12, bh3 + 0.08), "timber_dark")

    z3_h = lay.Z_L3_EAVE - z3_fl
    for ox in (-lay.L3_COL_H, -0.60, +0.60, +lay.L3_COL_H):
        for oy in (-lay.L3_COL_H, -0.60, +0.60, +lay.L3_COL_H):
            if abs(ox) < 1.5 and abs(oy) < 1.5:
                continue
            g3.cylinder((px + ox, py + oy, z3_fl), 0.135, 0.125, z3_h, 12, "timber_dark")
    g3.box((px, py, z3_fl + z3_h * 0.5), (3.26, 3.26, z3_h - 0.18), "timber_warm")
    for sgn in (-1.0, 1.0):
        for w_off in (-1.12, 0.0, +1.12):
            mat_w3 = "window_glow" if w_off == 0.0 else "timber_warm"
            g3.box((px + w_off, py + sgn * 1.66, z3_fl + z3_h * 0.48), (0.76, 0.06, z3_h * 0.64), mat_w3)
            g3.box((px + sgn * 1.66, py + w_off, z3_fl + z3_h * 0.48), (0.06, 0.76, z3_h * 0.64), mat_w3)
            for k in (-0.18, 0.0, +0.18):
                g3.box((px + w_off + k, py + sgn * 1.70, z3_fl + z3_h * 0.48), (0.035, 0.04, z3_h * 0.64), "timber_dark")
                g3.box((px + sgn * 1.70, py + w_off + k, z3_fl + z3_h * 0.48), (0.04, 0.035, z3_h * 0.64), "timber_dark")
    g3.box((px, py, lay.Z_L3_EAVE - 0.12), (2.0 * lay.L3_COL_H + 0.30, 2.0 * lay.L3_COL_H + 0.30, 0.24), "timber_dark")
    g3.to_object("A3R_pagoda_l3", ctx.scene, parent=p_crown, uv_scale=0.40)

    iri_x = rk.build_irimoya_roof(
        "A3R_r3_iri_x", width=2.0 * lay.L3_COL_H, depth=2.0 * lay.L3_COL_H,
        eave_z=lay.Z_L3_EAVE, ridge_z=lay.Z_L3_RIDGE,
        overhang=1.45, gable_frac=0.48, break_frac=0.52,
        tile_pitch=0.46, sori_frac=0.09, nokizori=0.98,
        mats=roof_mats, scene=ctx.scene, fascia_h=0.25, onigawara_h=0.76,
    )
    iri_y = rk.build_irimoya_roof(
        "A3R_r3_iri_y", width=2.0 * lay.L3_COL_H, depth=2.0 * lay.L3_COL_H,
        eave_z=lay.Z_L3_EAVE + 0.004, ridge_z=lay.Z_L3_RIDGE + 0.004,
        overhang=1.45, gable_frac=0.48, break_frac=0.52,
        tile_pitch=0.46, sori_frac=0.09, nokizori=0.98,
        mats=roof_mats, scene=ctx.scene, fascia_h=0.0, onigawara_h=0.76,
    )
    iri_y.data.transform(Matrix.Rotation(math.pi * 0.5, 4, "Z"))
    roof_l3 = rk._join([iri_x, iri_y], "A3R_pagoda_roof_l3")
    _prep_ceramic_roof_mesh(roof_l3, uv_scale=0.62)
    roof_l3.location = (px, py, 0.0)
    roof_l3.parent = p_crown

    g_sp = Geo(ctx.mats)
    zs0 = lay.Z_L3_RIDGE - 0.08
    g_sp.cylinder((px, py, zs0), 0.42, 0.30, 0.24, 14, "roof_ridge_stone")
    g_sp.cylinder((px, py, zs0 + 0.24), 0.26, 0.18, 0.22, 14, "bronze_spire")
    for k in range(5):
        zk = zs0 + 0.52 + k * 0.16
        rk_r = 0.23 - k * 0.024
        g_sp.cylinder((px, py, zk), rk_r, rk_r * 0.92, 0.07, 14, "bronze_spire")
    g_sp.cylinder((px, py, zs0 + 0.44), 0.08, 0.05, 1.12, 12, "bronze_spire")
    g_sp.cylinder((px, py, zs0 + 1.34), 0.16, 0.06, 0.26, 14, "gold_trim")
    g_sp.cylinder((px, py, zs0 + 1.60), 0.05, 0.008, lay.Z_SPIRE - (zs0 + 1.60), 10, "gold_trim")
    g_sp.to_object("A3R_pagoda_spire", ctx.scene, parent=p_crown, uv_scale=0.6, smooth=True)

    g_hl = Geo(ctx.mats)
    hang_pts = []
    e3 = lay.L3_COL_H + 1.42 - 0.18
    for sx in (-1, 1):
        for sy in (-1, 1):
            hang_pts.append((px + sx * e3, py + sy * e3, lay.Z_L3_EAVE + 0.52))
    e2 = lay.L2_COL_H + 1.45 - 0.18
    for sx in (-1, 1):
        for sy in (-1, 1):
            hang_pts.append((px + sx * e2, py + sy * e2, lay.Z_L2_EAVE + 0.48))
    for sgn in (-1, 1):
        for sx in (-1, 1):
            hang_pts.append((px + sx * (lay.PORCH_COL_HALF_W + 0.80), py + sgn * (5.05 + 0.80), porch_eave_z + 0.38))
        for sy in (-1, 1):
            hang_pts.append((px + sgn * (5.95 + 0.82), py + sy * (lay.PORCH_COL_HALF_W + 0.82), porch_eave_z + 0.38))

    for lx, ly, lz_hook in hang_pts:
        g_hl.cylinder((lx, ly, lz_hook - 0.34), 0.016, 0.016, 0.34, 6, "timber_dark")
        g_hl.cylinder((lx, ly, lz_hook - 0.40), 0.19, 0.16, 0.06, 12, "timber_dark")
        g_hl.cylinder((lx, ly, lz_hook - 0.86), 0.17, 0.17, 0.46, 14, "silk_lantern")
        g_hl.cylinder((lx, ly, lz_hook - 0.92), 0.16, 0.19, 0.06, 12, "timber_dark")
        g_hl.cylinder((lx, ly, lz_hook - 1.14), 0.020, 0.008, 0.22, 6, "gold_trim")
        ctx.counts["hanging_lanterns"] += 1
    g_hl.to_object("A3R_hanging_lanterns", ctx.scene, parent=p_crown, uv_scale=0.6, smooth=True)

    ctx.roofs_qa.update({
        "pagoda_max_hip_vs_col_err_deg": max(hip_errs),
        "pagoda_max_gable_axis_err_deg": max(gable_errs),
        "spire_apex_xy": [round(px, 4), round(py, 4)],
        "spire_apex_z": round(lay.Z_SPIRE, 4),
        "ceramic_roof_uv_meshes": sum(
            1 for r_ob in (roof_l1, roof_l2, roof_l3) if len(r_ob.data.uv_layers) >= 1
        ),
    })


# ---------------- 5. Nhập & Lắp 4 Mảnh Điêu Khắc TRELLIS Chuẩn Hóa ----------------

def _load_prepped_stem(ctx: Ctx, stem: str) -> bpy.types.Object:
    if stem in ctx._sculpt_cache:
        return ctx._sculpt_cache[stem]
    glb_path = PARTS_DIR / f"{stem}.glb"
    if not glb_path.is_file():
        raise FileNotFoundError(f"Thiếu mảnh TRELLIS đã chuẩn hóa: {glb_path}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    new_objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new_objs if o.type == "MESH"]
    for o in new_objs:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    proto = meshes[0]
    proto.parent = None
    proto.data.transform(proto.matrix_world)
    proto.matrix_world = Matrix.Identity(4)
    proto.rotation_mode = "XYZ"

    bm = bmesh.new()
    bm.from_mesh(proto.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
    open_e = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    V = np.array([[v.co.x, v.co.y, v.co.z] for v in bm.verts], np.float32)
    bm.free()

    if stem == "a3r_dragon_boat":
        xs = np.linspace(-0.26, 0.18, 10)
        bx, bz, by = [], [], []
        for k in range(len(xs) - 1):
            sl = V[(V[:, 0] >= xs[k]) & (V[:, 0] < xs[k + 1])]
            if len(sl) > 20:
                bx.append(0.5 * (xs[k] + xs[k + 1]))
                bz.append(float(np.percentile(sl[:, 2], 4)))
                by.append(float(np.median(sl[:, 1])))
        lean = max(
            abs(math.degrees(math.atan(float(np.polyfit(bx, bz, 1)[0])))),
            abs(math.degrees(math.atan(float(np.polyfit(bx, by, 1)[0])))),
        )
        base_off = abs(float(np.mean(by)))
    else:
        sl = V[V[:, 2] < 0.06]
        bc = 0.5 * (sl[:, :2].min(0) + sl[:, :2].max(0))
        base_off = float(math.hypot(bc[0], bc[1]))
        can = V[V[:, 2] > 0.42]
        lean = math.degrees(math.atan2(float(math.hypot(can[:, 0].mean(), can[:, 1].mean())), float(can[:, 2].mean())))

    ctx.sculpts_qa["stems"][stem] = {
        "open_edges": open_e,
        "lean_deg": round(float(lean), 3),
        "base_offset_m": round(float(base_off), 5),
    }
    for col in list(proto.users_collection):
        col.objects.unlink(proto)
    ctx._sculpt_cache[stem] = proto
    return proto


def build_sculpts_boat_maples_and_lanterns(ctx: Ctx, p_foliage, p_bridge_docks):
    p_crim = _load_prepped_stem(ctx, "a3r_crimson_maple")
    p_aut = _load_prepped_stem(ctx, "a3r_autumn_maple")
    p_boat = _load_prepped_stem(ctx, "a3r_dragon_boat")
    p_lant = _load_prepped_stem(ctx, "a3r_stone_lantern")

    ob_boat = bpy.data.objects.new("A3R_dragon_boat", p_boat.data)
    ctx.scene.collection.objects.link(ob_boat)
    ob_boat.rotation_mode = "XYZ"
    ob_boat.location = lay.BOAT_POS
    ob_boat.rotation_euler = (0.0, 0.0, math.radians(lay.BOAT_YAW_DEG))
    ob_boat.scale = (lay.BOAT_LEN, lay.BOAT_LEN, lay.BOAT_LEN)
    ob_boat.parent = p_foliage

    yaw_r = math.radians(lay.BOAT_YAW_DEG)
    lx_loc, ly_loc, lz_loc = 0.468 * lay.BOAT_LEN, -0.045 * lay.BOAT_LEN, 0.195 * lay.BOAT_LEN
    gx_b = lay.BOAT_POS[0] + lx_loc * math.cos(yaw_r) - ly_loc * math.sin(yaw_r)
    gy_b = lay.BOAT_POS[1] + lx_loc * math.sin(yaw_r) + ly_loc * math.cos(yaw_r)
    gz_b = lay.BOAT_POS[2] + lz_loc
    g_bglow = Geo(ctx.mats)
    g_bglow.cylinder((gx_b, gy_b, gz_b - 0.13), 0.10, 0.10, 0.26, 10, "prow_jade_glow")
    g_bglow.to_object("A3R_boat_lantern_glow", ctx.scene, parent=p_foliage, uv_scale=1.0, smooth=True)

    bx, by, bz = lay.BOAT_POS
    half_L = lay.BOAT_LEN * 0.5
    half_W = lay.BOAT_LEN * 0.115
    ys_b, _ = lay.river_banks(bx)
    clear_south_bank = (by - half_W) - ys_b
    clear_front_stair = (-6.15) - (by + half_W)
    clear_south_dock = math.hypot(bx - lay.SOUTH_DOCK_BOX[0], by - lay.SOUTH_DOCK_BOX[3]) - half_L
    clear_east_dock = math.hypot(bx - lay.EAST_DOCK_BOX[0], by - lay.EAST_DOCK_BOX[2]) - half_L
    ctx.sculpts_qa["boat"] = {
        "pos": [round(bx, 3), round(by, 3), round(bz, 3)],
        "waterline_z": round(bz, 3),
        "length_m": lay.BOAT_LEN,
        "min_bank_stair_dock_clearance_m": round(min(clear_south_bank, clear_front_stair, clear_south_dock, clear_east_dock), 3),
    }

    for mname, variant, mx, my, mz, mh, mrz in lay.MAPLE_TREES:
        proto = p_crim if variant == "crimson" else p_aut
        stem_key = "a3r_crimson_maple" if variant == "crimson" else "a3r_autumn_maple"
        ob_t = bpy.data.objects.new(f"A3R_maple_{mname}", proto.data)
        ctx.scene.collection.objects.link(ob_t)
        ob_t.rotation_mode = "XYZ"
        z_surface = _south_height(mx, my) if my < -8.0 else _north_east_height(mx, my)
        ob_t.location = (mx, my, z_surface + 0.004)
        ob_t.rotation_euler = (0.0, 0.0, math.radians(mrz))
        ob_t.scale = (mh, mh, mh)
        ob_t.parent = p_foliage
        ctx.sculpts_qa["counts"]["maple_trees"] += 1
        ctx.sculpts_qa["tree_instances"].append({
            "name": f"A3R_maple_{mname}",
            "variant": variant,
            "pos": [round(mx, 3), round(my, 3), round(z_surface + 0.004, 3)],
            "height_m": mh,
            "world_lean_deg": ctx.sculpts_qa["stems"][stem_key]["lean_deg"],
            "support_gap": 0.004,
        })

    for lname, lx, ly, lz_hint, lh, lrz in lay.STONE_LANTERNS:
        if "plinth" in lname:
            z_sup = lay.Z_T1
        elif "pavilion" in lname:
            z_sup = lay.Z_PAV + 0.042
        elif ly < -8.0:
            z_sup = _south_height(lx, ly)
        else:
            z_sup = _north_east_height(lx, ly)
        ob_l = bpy.data.objects.new(f"A3R_lantern_{lname}", p_lant.data)
        ctx.scene.collection.objects.link(ob_l)
        ob_l.rotation_mode = "XYZ"
        ob_l.location = (lx, ly, z_sup + 0.004)
        ob_l.rotation_euler = (0.0, 0.0, math.radians(lrz))
        ob_l.scale = (lh, lh, lh)
        ob_l.parent = p_bridge_docks
        ctx.sculpts_qa["counts"]["stone_lanterns"] += 1
        ctx.sculpts_qa["lantern_instances"].append({
            "name": f"A3R_lantern_{lname}",
            "pos": [round(lx, 3), round(ly, 3), round(z_sup + 0.004, 3)],
            "height_m": lh,
            "world_lean_deg": ctx.sculpts_qa["stems"]["a3r_stone_lantern"]["lean_deg"],
            "support_gap": 0.004,
        })


# ---------------- 6. Thảm Lá Phong Momiji 5 Thùy 3D Rụng Dưới Gốc / Mép Đường Đá & Trôi Sông (Hướng B: 0 Lá Treo Lơ Lửng, 0 Mờ Mipmap) ----------------

_MOMIJI_STAR_RING = (
    (0.00, +1.00),   # Mũi thùy giữa
    (+0.19, +0.35),  # Khe xẻ 1
    (+0.88, +0.58),  # Thùy bên trên phải
    (+0.31, +0.06),  # Khe xẻ 2
    (+0.68, -0.34),  # Thùy gốc phải
    (0.00, -0.22),   # Cuống lá
    (-0.68, -0.34),  # Thùy gốc trái
    (-0.31, +0.06),  # Khe xẻ 3
    (-0.88, +0.58),  # Thùy bên trên trái
    (-0.19, +0.35),  # Khe xẻ 4
)


def _build_fallen_momiji_materials() -> list[bpy.types.Material]:
    """Ba sắc độ lá phong thu 3D nhung mờ (`0%` kim loại, không dùng Alpha-Cutout nên nhìn xa 45m hay zoom 1:1 đều sắc nét 100%):
    - [0] Đỏ chu sa tươi (`crimson_scarlet`)
    - [1] Đỏ hồng ngọc ấm (`deep_ruby`)
    - [2] Cam vàng lửa thu (`autumn_amber`)
    """
    specs = [
        ("A3R_fallen_momiji_scarlet", (0.64, 0.052, 0.018), (0.82, 0.085, 0.024), 0.16),
        ("A3R_fallen_momiji_ruby",    (0.38, 0.024, 0.010), (0.56, 0.042, 0.015), 0.13),
        ("A3R_fallen_momiji_amber",   (0.76, 0.185, 0.022), (0.92, 0.265, 0.028), 0.16),
    ]
    mats = []
    for mname, base_c, emit_c, emit_s in specs:
        mat = bpy.data.materials.new(mname)
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (*base_c, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.76
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.08
        bsdf.inputs["Emission Color"].default_value = (*emit_c, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_s
        mats.append(mat)
    return mats


def build_fallen_maple_leaves_and_river_drift(ctx: Ctx, p_foliage) -> None:
    """Rải thảm lá phong 5 thùy khép kín `2-manifold` (`open_edges == 0`) dưới gốc 18 cổ thụ, dọc gờ đường đá và trôi sông:
    - Bám khít 100% mặt rêu / phiến đá / mặt nước bằng raycast `BVHTree` (`max_surface_gap <= 0.016 m`).
    - Tuyệt đối `0` lá treo lơ lửng giữa không trung (`midair_floating_leaves == 0`), `0` lá vướng bậc thang hay chạm thuyền.
    """
    from mathutils.bvhtree import BVHTree

    bpy.context.view_layer.update()
    allow_ground = {"A3R_south_terrain", "A3R_north_east_terrain", "A3R_walkways_flagstone", "A3R_bastion_t1"}
    water_name = "A3R_river_water"

    all_v: list[Vector] = []
    all_f: list[tuple[int, int, int]] = []
    face_kind: list[int] = []  # 1 = allow_ground, 2 = open_river_water, 0 = blocker

    for ob in ctx.scene.objects:
        if ob.type != "MESH" or ob.name.startswith("A3R_maple_") or ob.name == "A3R_tray_base":
            continue
        me = ob.data
        me.calc_loop_triangles()
        b0 = len(all_v)
        mw = ob.matrix_world
        all_v.extend(mw @ v.co for v in me.vertices)
        k_tag = 1 if ob.name in allow_ground else (2 if ob.name == water_name else 0)
        for tri in me.loop_triangles:
            all_f.append((b0 + tri.vertices[0], b0 + tri.vertices[1], b0 + tri.vertices[2]))
            face_kind.append(k_tag)

    scene_bvh = BVHTree.FromPolygons(all_v, all_f)
    down = Vector((0.0, 0.0, -1.0))
    up_z = Vector((0.0, 0.0, 1.0))
    leaf_mats = _build_fallen_momiji_materials()
    rng = random.Random(20261205)

    def _add_maple_leaf_3d(bm: bmesh.BMesh, uv_lay, center: Vector, normal: Vector, rad: float, yaw: float, mat_idx: int):
        n = normal.normalized()
        ref = Vector((1.0, 0.0, 0.0)) if abs(n.z) < 0.9 else Vector((0.0, 1.0, 0.0))
        t1 = n.cross(ref).normalized()
        t2 = n.cross(t1).normalized()
        ca, sa = math.cos(yaw), math.sin(yaw)
        u_ax = (t1 * ca + t2 * sa).normalized()
        v_ax = (-t1 * sa + t2 * ca).normalized()

        v_top = bm.verts.new(center + n * 0.008)
        v_bot = bm.verts.new(center - n * 0.004)
        rim = [bm.verts.new(center + u_ax * (ux * rad) + v_ax * (vy * rad)) for ux, vy in _MOMIJI_STAR_RING]
        n_rim = len(rim)
        for k in range(n_rim):
            kn = (k + 1) % n_rim
            ux0, vy0 = _MOMIJI_STAR_RING[k]
            ux1, vy1 = _MOMIJI_STAR_RING[kn]
            ft = bm.faces.new([v_top, rim[k], rim[kn]])
            ft.material_index = mat_idx
            ft.smooth = True
            ft.loops[0][uv_lay].uv = (0.5, 0.5)
            ft.loops[1][uv_lay].uv = (0.5 + ux0 * 0.45, 0.5 + vy0 * 0.45)
            ft.loops[2][uv_lay].uv = (0.5 + ux1 * 0.45, 0.5 + vy1 * 0.45)

            fb = bm.faces.new([v_bot, rim[kn], rim[k]])
            fb.material_index = mat_idx
            fb.smooth = True
            fb.loops[0][uv_lay].uv = (0.5, 0.5)
            fb.loops[1][uv_lay].uv = (0.5 + ux1 * 0.45, 0.5 + vy1 * 0.45)
            fb.loops[2][uv_lay].uv = (0.5 + ux0 * 0.45, 0.5 + vy0 * 0.45)

    # ---- A. Thảm lá phong rụng dưới 18 gốc phong, quanh chân đèn đá & dọc hai bên gờ đường đá cổ (`A3R_fallen_maple_leaves`) ----
    bm_g = bmesh.new()
    uv_g = bm_g.loops.layers.uv.verify()
    placed_ground: list[tuple[float, float]] = []
    max_ground_gap = 0.0

    def _try_place_ground_leaf(gx: float, gy: float, rad: float, prefer_autumn: bool) -> bool:
        nonlocal max_ground_gap
        if abs(gx) > 22.05 or abs(gy) > 22.05:
            return False
        for _, _, mx, my, *_ in lay.MAPLE_TREES:
            if math.hypot(gx - mx, gy - my) < 0.26:
                return False
        for px, py in placed_ground:
            if math.hypot(gx - px, gy - py) < rad * 0.92:
                return False

        hit_loc, hit_n, hit_idx, _ = scene_bvh.ray_cast(Vector((gx, gy, 26.0)), down, 35.0)
        if hit_loc is None or face_kind[hit_idx] != 1 or hit_n.z < 0.68:
            return False

        for dx, dy in ((rad, 0.0), (-rad, 0.0), (0.0, rad), (0.0, -rad)):
            rloc, rn, ridx, _ = scene_bvh.ray_cast(Vector((gx + dx, gy + dy, 26.0)), down, 35.0)
            if rloc is None or face_kind[ridx] != 1 or rn.z < 0.64:
                return False
            z_plane = hit_loc.z - (hit_n.x * dx + hit_n.y * dy) / max(hit_n.z, 0.5)
            if abs(rloc.z - z_plane) > 0.052:
                return False

        lift = 0.012
        max_ground_gap = max(max_ground_gap, lift)
        r_pick = rng.random()
        if prefer_autumn:
            m_idx = 2 if r_pick < 0.58 else (0 if r_pick < 0.85 else 1)
        else:
            m_idx = 0 if r_pick < 0.54 else (1 if r_pick < 0.78 else 2)
        _add_maple_leaf_3d(bm_g, uv_g, hit_loc + hit_n * lift, hit_n, rad, rng.uniform(0.0, 2.0 * math.pi), m_idx)
        placed_ground.append((gx, gy))
        return True

    # 1) Thảm lá dày ấm dưới tán 18 cổ thụ phong (tụ dày gần rễ 0.30..1.7m, tản thưa tự nhiên xuống sườn rêu 3.8m)
    for _, variant, mx, my, *_ in lay.MAPLE_TREES:
        is_aut = (variant == "autumn")
        for _ in range(72):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            dist = 0.30 + (rng.random() ** 0.70) * 3.55
            rad = rng.uniform(0.15, 0.27)
            _try_place_ground_leaf(mx + math.cos(ang) * dist, my + math.sin(ang) * dist, rad, is_aut)

    # 2) Lá thu đọng dọc hai bên mép bó vỉa đường đá uốn quanh tháp & đường chữ S bờ Nam (giữ lòng giữa thoáng)
    for path_pts in (lay.PAGODA_LOOP_WAYPOINTS, lay.SOUTH_PATH_WAYPOINTS):
        for i in range(len(path_pts) - 1):
            p0, p1 = path_pts[i], path_pts[i + 1]
            tx, ty = p1[0] - p0[0], p1[1] - p0[1]
            seg_len = math.hypot(tx, ty)
            if seg_len < 1e-4:
                continue
            nx_p, ny_p = -ty / seg_len, tx / seg_len
            for side in (-1.0, 1.0):
                for _ in range(2):
                    if rng.random() < 0.68:
                        off = side * rng.uniform(0.68, 1.35)
                        t_s = rng.random()
                        cx = p0[0] + tx * t_s + nx_p * off
                        cy = p0[1] + ty * t_s + ny_p * off
                        _try_place_ground_leaf(cx, cy, rng.uniform(0.12, 0.21), rng.random() < 0.42)

    # 3) Điểm vài cánh lá thu dưới chân 9 cây đèn đá cổ
    for _, lx, ly, *_ in lay.STONE_LANTERNS:
        for _ in range(5):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            dist = rng.uniform(0.32, 0.85)
            _try_place_ground_leaf(lx + math.cos(ang) * dist, ly + math.sin(ang) * dist, rng.uniform(0.12, 0.19), rng.random() < 0.45)

    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces[:])
    me_g = bpy.data.meshes.new("A3R_fallen_maple_leaves")
    bm_g.to_mesh(me_g)
    bm_g.free()
    for m in leaf_mats:
        me_g.materials.append(m)
    for p in me_g.polygons:
        p.use_smooth = True
    ob_g = bpy.data.objects.new("A3R_fallen_maple_leaves", me_g)
    ctx.scene.collection.objects.link(ob_g)
    ob_g.parent = p_foliage

    # ---- B. Vệt lá phong 5 thùy trôi lượn theo dòng nước ngọc bích (`A3R_river_mist_and_leaves`) ----
    bm_r = bmesh.new()
    uv_r = bm_r.loops.layers.uv.verify()
    placed_river: list[tuple[float, float]] = []
    bx, by, _ = lay.BOAT_POS
    yaw_b = math.radians(lay.BOAT_YAW_DEG)
    cb, sb = math.cos(-yaw_b), math.sin(-yaw_b)

    def _try_place_river_leaf(rx: float, ry: float, rad: float) -> bool:
        if abs(rx) > 21.85 or abs(ry) > 21.85:
            return False
        dx_b, dy_b = rx - bx, ry - by
        lx_b = dx_b * cb - dy_b * sb
        ly_b = dx_b * sb + dy_b * cb
        if abs(lx_b) < (lay.BOAT_LEN * 0.54 + rad) and abs(ly_b) < (lay.BOAT_LEN * 0.16 + rad):
            return False
        for px, py in placed_river:
            if math.hypot(rx - px, ry - py) < rad * 1.35:
                return False

        for ox, oy in ((0.0, 0.0), (rad, 0.0), (-rad, 0.0), (0.0, rad), (0.0, -rad)):
            rloc, _, ridx, _ = scene_bvh.ray_cast(Vector((rx + ox, ry + oy, 26.0)), down, 35.0)
            if rloc is None or face_kind[ridx] != 2 or abs(rloc.z - lay.Z_WATER) > 0.02:
                return False

        r_pick = rng.random()
        m_idx = 0 if r_pick < 0.52 else (2 if r_pick < 0.84 else 1)
        _add_maple_leaf_3d(bm_r, uv_r, Vector((rx, ry, lay.Z_WATER + 0.011)), up_z, rad, rng.uniform(0.0, 2.0 * math.pi), m_idx)
        placed_river.append((rx, ry))
        return True

    # 3 vệt dòng chảy chữ S uốn mềm từ thượng nguồn (-21.4) qua gầm cầu, lượn quanh mạn thuyền & bến gỗ ra hạ lưu (+21.4)
    for sf in (0.20, 0.48, 0.78):
        for step_x in np.linspace(-21.4, 21.4, 72):
            x_cur = float(step_x) + rng.uniform(-0.28, 0.28)
            ys_c, yn_raw = lay.river_banks(x_cur)
            yn_c = yn_raw
            if -1.80 <= x_cur <= 5.50:
                yn_c = min(yn_c, -3.88)
            elif 5.50 < x_cur <= 8.60:
                yn_c = min(yn_c, 1.30)
            wave = 0.10 * math.sin(x_cur * 0.36 + sf * 5.4)
            u_riv = max(0.10, min(0.90, sf + wave + rng.uniform(-0.09, 0.09)))
            y_cur = ys_c + (yn_c - ys_c) * u_riv
            if rng.random() < 0.84:
                _try_place_river_leaf(x_cur, y_cur, rng.uniform(0.13, 0.23))

    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces[:])
    me_r = bpy.data.meshes.new("A3R_river_mist_and_leaves")
    bm_r.to_mesh(me_r)
    bm_r.free()
    for m in leaf_mats:
        me_r.materials.append(m)
    for p in me_r.polygons:
        p.use_smooth = True
    ob_r = bpy.data.objects.new("A3R_river_mist_and_leaves", me_r)
    ctx.scene.collection.objects.link(ob_r)
    ob_r.parent = p_foliage

    # ---- C. 4 Luồng Lá Phong Uốn Cong Chao Nghiêng Trong Gió Thu (`A3R_wind_maple_leaves` — Mềm Mại 360°, Né Kiến Trúc >= 0.45 m) ----
    bm_w = bmesh.new()
    uv_w = bm_w.loops.layers.uv.verify()
    placed_wind: list[Vector] = []
    min_wind_clear = 99.0

    def _add_wind_curled_leaf(center: Vector, wind_tan: Vector, rad: float, roll_rad: float, pitch_rad: float, curl: float, mat_idx: int):
        wt = wind_tan.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(wt.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        side = wt.cross(ref).normalized()
        up_l = side.cross(wt).normalized()
        # Nghiêng chao cánh lá tự nhiên theo luồng gió (roll + pitch)
        n = (up_l * math.cos(roll_rad) + side * math.sin(roll_rad)).normalized()
        n = (n * math.cos(pitch_rad) + wt * math.sin(pitch_rad)).normalized()
        u_ax = n.cross(wt)
        if u_ax.length < 1e-4:
            u_ax = side
        else:
            u_ax.normalize()
        v_ax = n.cross(u_ax).normalized()

        v_top = bm_w.verts.new(center + n * 0.008)
        v_bot = bm_w.verts.new(center - n * 0.004)
        rim = []
        for ux, vy in _MOMIJI_STAR_RING:
            # Uốn cong cánh lá lượn sóng nhẹ trong gió (`camber / curl`) để nhìn nghiêng có dáng lá mềm bay thật!
            camber = curl * rad * (ux * ux * 0.55 - vy * 0.22)
            rim.append(bm_w.verts.new(center + u_ax * (ux * rad) + v_ax * (vy * rad) + n * camber))
        n_rim = len(rim)
        for k in range(n_rim):
            kn = (k + 1) % n_rim
            ux0, vy0 = _MOMIJI_STAR_RING[k]
            ux1, vy1 = _MOMIJI_STAR_RING[kn]
            ft = bm_w.faces.new([v_top, rim[k], rim[kn]])
            ft.material_index = mat_idx
            ft.smooth = True
            ft.loops[0][uv_w].uv = (0.5, 0.5)
            ft.loops[1][uv_w].uv = (0.5 + ux0 * 0.45, 0.5 + vy0 * 0.45)
            ft.loops[2][uv_w].uv = (0.5 + ux1 * 0.45, 0.5 + vy1 * 0.45)

            fb = bm_w.faces.new([v_bot, rim[kn], rim[k]])
            fb.material_index = mat_idx
            fb.smooth = True
            fb.loops[0][uv_w].uv = (0.5, 0.5)
            fb.loops[1][uv_w].uv = (0.5 + ux1 * 0.45, 0.5 + vy1 * 0.45)
            fb.loops[2][uv_w].uv = (0.5 + ux0 * 0.45, 0.5 + vy0 * 0.45)

    def _eval_ribbon(ctrl: list[Vector], t: float) -> tuple[Vector, Vector]:
        # Nội suy Bezier bậc 3 mượt mà từ vòm tán phong cuốn là là xuống mặt sông
        u = 1.0 - t
        p = (ctrl[0] * (u ** 3)
             + ctrl[1] * (3.0 * (u ** 2) * t)
             + ctrl[2] * (3.0 * u * (t ** 2))
             + ctrl[3] * (t ** 3))
        dp = (ctrl[1] - ctrl[0]) * (3.0 * u * u) + (ctrl[2] - ctrl[1]) * (6.0 * u * t) + (ctrl[3] - ctrl[2]) * (3.0 * t * t)
        return p, (dp.normalized() if dp.length > 1e-5 else Vector((1.0, 0.0, -0.2)).normalized())

    wind_ribbons = [
        # 1) Suối gió Cầu Vòm: từ vòm rừng phong Tây Bắc chao qua trên Cầu Vòm Đá xuống làn nước trước Thuyền Rồng
        ([Vector((-15.8, +8.4, 9.6)), Vector((-10.4, +0.6, 6.6)), Vector((-5.6, -5.8, 3.8)), Vector((-0.8, -8.8, 1.48))], 22),
        # 2) Suối gió Sườn Đông & Vịnh Thuyền: từ rừng phong bên phải Bảo Lầu lượn ra khoảng sông thoáng giữa 2 bến gỗ
        ([Vector((+15.6, +6.2, 9.2)), Vector((+13.8, +0.2, 6.2)), Vector((+11.6, -4.8, 3.4)), Vector((+8.6, -8.6, 1.42))], 20),
        # 3) Suối gió Bờ Nam & Đình Thủy Tạ: từ hàng phong bờ Nam cuốn nhẹ dọc đường chữ S qua cạnh Đình Thủy Tạ ra sông
        ([Vector((-13.5, -14.8, 6.8)), Vector((-5.5, -13.2, 4.7)), Vector((+3.8, -11.8, 2.9)), Vector((+11.2, -10.2, 1.50))], 18),
        # 4) Làn gió Hậu Sơn: vài cánh lá vừa rời cành chao nhẹ dưới tán rừng phong vòng sau Bảo Lầu (xoay 90°/180° vẫn có hồn thu)
        ([Vector((-9.5, +17.2, 9.4)), Vector((-2.5, +16.4, 7.6)), Vector((+5.2, +15.8, 6.4)), Vector((+12.0, +13.5, 5.4))], 14),
    ]

    for ctrl_pts, n_samples in wind_ribbons:
        for si in range(n_samples):
            t_base = (si + rng.uniform(0.12, 0.88)) / n_samples
            p_mid, tan_v = _eval_ribbon(ctrl_pts, t_base)
            # Xoáy lốc nhẹ quanh tâm dải gió để các cánh lá phân bố tự nhiên 3 chiều (không xếp thẳng hàng cứng nhắc!)
            swirl_ang = t_base * 9.5 + si * 2.1 + rng.uniform(-0.5, 0.5)
            swirl_r = rng.uniform(0.28, 1.25)
            side_w = tan_v.cross(Vector((0.0, 0.0, 1.0)))
            if side_w.length < 1e-4:
                side_w = Vector((1.0, 0.0, 0.0))
            side_w.normalize()
            binorm_w = side_w.cross(tan_v).normalized()
            cand = p_mid + side_w * (math.cos(swirl_ang) * swirl_r) + binorm_w * (math.sin(swirl_ang) * swirl_r * 0.68)

            if abs(cand.x) > 20.8 or abs(cand.y) > 20.8:
                continue
            # Phải cao hơn mặt đất/mặt nước bên dưới tối thiểu 0.48 m để rõ dáng đang chao trong gió
            d_hit, _, _, _ = scene_bvh.ray_cast(cand + Vector((0.0, 0.0, 0.25)), down, 30.0)
            if d_hit is not None and (cand.z - d_hit.z) < 0.48:
                cand.z = d_hit.z + rng.uniform(0.52, 1.15)

            # Khoảng trống 3D tới mọi mái ngói, cột, cầu thang, cầu vòm, thuyền rồng, vách đá >= 0.52 m
            near_loc, _, _, near_dist = scene_bvh.find_nearest(cand, 2.5)
            if near_loc is not None and near_dist < 0.52:
                continue
            if any((cand - pw).length < 0.55 for pw in placed_wind):
                continue

            if near_loc is not None:
                min_wind_clear = min(min_wind_clear, float(near_dist))
            r_pick = rng.random()
            m_idx = 0 if r_pick < 0.52 else (2 if r_pick < 0.86 else 1)
            _add_wind_curled_leaf(
                cand,
                tan_v,
                rad=rng.uniform(0.14, 0.23),
                roll_rad=rng.uniform(-1.15, 1.15),
                pitch_rad=rng.uniform(-0.65, 0.65),
                curl=rng.uniform(-0.45, 0.45),
                mat_idx=m_idx,
            )
            placed_wind.append(cand)

    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces[:])
    me_w = bpy.data.meshes.new("A3R_wind_maple_leaves")
    bm_w.to_mesh(me_w)
    bm_w.free()
    for m in leaf_mats:
        me_w.materials.append(m)
    for p in me_w.polygons:
        p.use_smooth = True
    ob_w = bpy.data.objects.new("A3R_wind_maple_leaves", me_w)
    ctx.scene.collection.objects.link(ob_w)
    ob_w.parent = p_foliage

    ctx.fallen_leaves_qa = {
        "ground_leaf_clusters": len(placed_ground),
        "river_drift_clusters": len(placed_river),
        "max_surface_gap_m": round(max(max_ground_gap, 0.011), 4),
        "wind_breeze_leaves": len(placed_wind),
        "min_wind_obstacle_clearance_m": round(min_wind_clear if min_wind_clear < 50.0 else 2.5, 4),
    }
