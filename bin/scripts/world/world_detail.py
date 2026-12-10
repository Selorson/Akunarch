"""Xưởng Thế Giới Mở, Giai đoạn 2: dựng phần phủ chi tiết trong Blender từ dữ liệu world_features.

Thực vật (Geometry Nodes rải theo thuộc tính mật độ trên địa hình) · biển sóng + bọt bờ + sông chảy · hồ trên cao ·
3 thác (màn nước + bụi nước) · biển mây dưới đảo bay + mây quanh dãy tuyết · 8 làng + chòi canh · 4 cầu · đèn đường ·
hầm Khu 9 (hào, tường chắn, cổng, hành lang, vỏ phòng, buồng laser, đèn) · giờ trong ngày (apply_time).

Mọi lưới dựng bằng bmesh/numpy, vật liệu dùng texture Poly Haven bản 1k (world/tex1k, sinh từ bản 2k) để giữ VRAM.
Gọi từ build_world_blend.py (chạy nền, chỉ CPU). Không sửa .glb gốc nào.
"""

from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import world_features as F
import world_heightmap as WH
import world_layout as L

TEX2K = Path(r"E:\Tools-3D\polyhaven\textures")
TEX1K = L.WORLD_DIR / "tex1k"
BOULDER = Path(r"E:\Tools-3D\polyhaven\models\boulder_01\boulder_01.gltf")
RNG_SEED = 20261212


# ====================================================================== tiện ích
def collection(name: str, parent=None) -> bpy.types.Collection:
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def library(name: str) -> bpy.types.Collection:
    """Collection thư viện (không hiển thị trực tiếp, chỉ để instance)."""
    lib = bpy.data.collections.get("_THU_VIEN") or collection("_THU_VIEN")
    lib.hide_render = True
    lib.hide_viewport = True
    c = bpy.data.collections.new(name)
    lib.children.link(c)
    return c


def obj_from_bm(bm: bmesh.types.BMesh, name: str, coll, mats=()) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def tex1k(folder: str, kind: str) -> Path:
    """Bản 1024² của texture Poly Haven (sinh 1 lần). VRAM: 2k RGBA + mip ≈ 21 MB/ảnh, 1k ≈ 5 MB."""
    out = TEX1K / folder / f"{kind}_1k.jpg"
    if not out.is_file():
        out.parent.mkdir(parents=True, exist_ok=True)
        img = bpy.data.images.load(str(TEX2K / folder / f"{kind}_2k.jpg"))  # Python của Blender không có PIL
        img.scale(1024, 1024)
        img.filepath_raw = str(out)
        img.file_format = "JPEG"
        img.save()
        bpy.data.images.remove(img)
    return out


def _new_mat(name: str):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def mat_tex(name: str, folder: str, scale: float = 0.5, rough: float = 0.85, tint=(1, 1, 1), metal: float = 0.0, normal: float = 0.6):
    """Vật liệu texture chiếu hộp theo toạ độ object (không cần UV), `scale` = lặp mỗi mét."""
    m, N, Ln, b = _new_mat(name)
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    Ln.new(tc.outputs["Object"], mp.inputs["Vector"])
    t = N.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(tex1k(folder, "Diffuse")), check_existing=True)
    t.projection, t.projection_blend = "BOX", 0.3
    Ln.new(mp.outputs["Vector"], t.inputs["Vector"])
    if tint != (1, 1, 1):
        mx = N.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        mx.inputs[7].default_value = (*tint, 1)
        Ln.new(t.outputs["Color"], mx.inputs[6])
        Ln.new(mx.outputs[2], b.inputs["Base Color"])
    else:
        Ln.new(t.outputs["Color"], b.inputs["Base Color"])
    nt = N.new("ShaderNodeTexImage")
    nt.image = bpy.data.images.load(str(tex1k(folder, "nor_gl")), check_existing=True)
    nt.image.colorspace_settings.name = "Non-Color"
    nt.projection, nt.projection_blend = "BOX", 0.3
    Ln.new(mp.outputs["Vector"], nt.inputs["Vector"])
    nm = N.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = normal
    Ln.new(nt.outputs["Color"], nm.inputs["Color"])
    Ln.new(nm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def mat_color(name: str, rgb, rough=0.7, metal=0.0, emit=None, emit_strength=0.0):
    m, N, Ln, b = _new_mat(name)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    return m


def mat_leaf(name: str, palette: list, rough=0.75):
    """Lá: màu theo Random của từng instance (Object Info) qua bảng màu vùng + nhiễu sáng tối trong tán."""
    m, N, Ln, b = _new_mat(name)
    oi = N.new("ShaderNodeObjectInfo")
    ramp = N.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    for i, c in enumerate(palette):
        el = els[i] if i < len(els) else els.new(i / max(1, len(palette) - 1))
        el.position = i / max(1, len(palette) - 1)
        el.color = (*c, 1)
    Ln.new(oi.outputs["Random"], ramp.inputs["Fac"])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.9
    tc = N.new("ShaderNodeTexCoord")
    Ln.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.6, 1.25
    Ln.new(nz.outputs[0], mr.inputs["Value"])
    mx = N.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0
    Ln.new(ramp.outputs["Color"], mx.inputs[6])
    cm = N.new("ShaderNodeCombineColor")
    for k in ("Red", "Green", "Blue"):
        Ln.new(mr.outputs["Result"], cm.inputs[k])
    Ln.new(cm.outputs["Color"], mx.inputs[7])
    Ln.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Strength"].default_value = 0.04  # lá mỏng hơi xuyên sáng
    Ln.new(mx.outputs[2], b.inputs["Emission Color"])
    return m


def drive_frame(socket, expr: str):
    """Gắn driver biểu thức đơn giản theo frame (chạy được cả khi tắt auto-exec Python)."""
    fc = socket.driver_add("default_value")
    fc.driver.type = "SCRIPTED"
    fc.driver.expression = expr


def set_render_method(m, method="BLENDED"):
    try:
        m.surface_render_method = method
    except (AttributeError, TypeError):
        pass


# ====================================================================== thực vật
def _bm_cone(bm, r1, r2, depth, segs, mat, z0, jag=0.0, rng=None, offset=(0, 0)):
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth,
                                matrix=Matrix.Translation((offset[0], offset[1], z0 + depth / 2)))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat
    if jag and rng is not None:
        bottom = [v for v in res["verts"] if abs(v.co.z - z0) < 1e-4 and (v.co.xy - Vector(offset)).length > 1e-4]
        for i, v in enumerate(bottom):
            k = 1.0 if i % 2 else 1.0 - jag
            k *= rng.uniform(0.9, 1.1)
            c = Vector((offset[0], offset[1], v.co.z))
            v.co = c + (v.co - c) * k
            v.co.z -= rng.uniform(0.0, 0.35) * depth
    return res["verts"]


def _bm_blob(bm, center, radius, squash, mat, rng, subdiv=1, rough=0.18):
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0, matrix=Matrix.Identity(4))
    for v in res["verts"]:
        d = 1.0 + rng.uniform(-rough, rough)
        v.co = Vector((center[0] + v.co.x * radius * d, center[1] + v.co.y * radius * d, center[2] + v.co.z * radius * squash * d))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat
        f.smooth = True


def make_conifer(rng):
    bm = bmesh.new()
    h = rng.uniform(9.0, 16.0)
    _bm_cone(bm, 0.32, 0.10, h * 0.4, 7, 0, 0.0)
    n = int(rng.integers(5, 8))
    R = h * rng.uniform(0.20, 0.26)
    for k in range(n):
        t = k / n
        z0 = h * (0.16 + 0.78 * t)
        _bm_cone(bm, R * (1.0 - 0.78 * t), 0.06, h * 0.30 * (1.0 - 0.35 * t), 11, 1, z0, jag=0.24, rng=rng)
    return bm


def make_broadleaf(rng, tall=1.0, umbrella=False):
    bm = bmesh.new()
    h = rng.uniform(8.0, 13.0) * tall
    trunk = 0.34 * tall
    _bm_cone(bm, trunk, trunk * 0.55, h * 0.62, 7, 0, 0.0)
    for k in range(3):  # 3 cành chính chĩa lên ngoài
        a = rng.uniform(0, 2 * math.pi)
        tip = Vector((math.cos(a) * h * 0.22, math.sin(a) * h * 0.22, h * 0.80))
        base = Vector((0, 0, h * 0.45))
        d = tip - base
        res = bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=trunk * 0.45, radius2=trunk * 0.18, depth=d.length,
                                    matrix=Matrix.Translation((base + tip) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = 0
    crown_z = h * (0.82 if not umbrella else 0.92)
    cr = h * (0.30 if not umbrella else 0.38)
    for k in range(int(rng.integers(6, 9))):
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0.0, 0.62) * cr
        c = (math.cos(a) * rr, math.sin(a) * rr, crown_z + rng.uniform(-0.25, 0.3) * cr * (0.45 if umbrella else 1.0))
        _bm_blob(bm, c, cr * rng.uniform(0.45, 0.7), 0.55 if umbrella else 0.85, 1, rng, subdiv=2, rough=0.12)
    return bm


def make_palm(rng):
    bm = bmesh.new()
    h = rng.uniform(8.0, 13.0)
    lean = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized() * rng.uniform(0.6, 1.8)
    pts = [Vector((0, 0, 0)) + lean * (t * t) + Vector((0, 0, h * t)) for t in np.linspace(0, 1, 9)]
    for a, b in zip(pts, pts[1:]):
        d = b - a
        res = bmesh.ops.create_cone(bm, cap_ends=False, segments=7, radius1=0.24, radius2=0.20, depth=d.length,
                                    matrix=Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = 0
    top = pts[-1]
    for k in range(9):  # tàu lá cong rủ xuống, thon dần
        a = k / 9 * 2 * math.pi + rng.uniform(-0.15, 0.15)
        u = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-u.y, u.x, 0))
        L_ = rng.uniform(3.6, 5.0)
        verts = []
        for i in range(7):
            t = i / 6
            p = top + u * (L_ * t) + Vector((0, 0, 0.9 * t - 2.6 * t * t))
            w = 0.55 * math.sin(math.pi * min(1.0, t * 1.15)) + 0.04
            verts.append((bm.verts.new(p - side * w), bm.verts.new(p + side * w)))
        for (a1, b1), (a2, b2) in zip(verts, verts[1:]):
            f = bm.faces.new((a1, b1, b2, a2))
            f.material_index = 1
            f.smooth = True
    return bm


def make_bush(rng, dry=False):
    bm = bmesh.new()
    if dry:  # bụi khô: que mảnh toả ra + vài túm
        for k in range(int(rng.integers(7, 11))):
            a, tilt = rng.uniform(0, 2 * math.pi), rng.uniform(0.25, 0.8)
            d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt))) * rng.uniform(1.0, 2.2)
            res = bmesh.ops.create_cone(bm, cap_ends=False, segments=4, radius1=0.05, radius2=0.01, depth=d.length,
                                        matrix=Matrix.Translation(d / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
            for f in {f for v in res["verts"] for f in v.link_faces}:
                f.material_index = 0
        for k in range(3):
            _bm_blob(bm, (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(0.3, 0.7)), rng.uniform(0.35, 0.6), 0.6, 1, rng, subdiv=1, rough=0.3)
        return bm
    for k in range(int(rng.integers(3, 5))):
        _bm_blob(bm, (rng.uniform(-0.9, 0.9), rng.uniform(-0.9, 0.9), rng.uniform(0.5, 0.9)), rng.uniform(0.8, 1.3), 0.7, 1, rng, subdiv=2, rough=0.12)
    return bm


PALETTES = {
    "kim": [(0.035, 0.085, 0.045), (0.05, 0.11, 0.06), (0.07, 0.13, 0.08), (0.10, 0.15, 0.10)],
    "phong": [(0.55, 0.06, 0.03), (0.75, 0.16, 0.03), (0.85, 0.36, 0.05), (0.62, 0.10, 0.08)],
    "soi": [(0.08, 0.20, 0.05), (0.13, 0.26, 0.06), (0.20, 0.30, 0.08), (0.30, 0.34, 0.10)],
    "rung_mua": [(0.03, 0.17, 0.04), (0.05, 0.23, 0.05), (0.09, 0.30, 0.07), (0.15, 0.34, 0.06)],
    "bui_kho": [(0.30, 0.26, 0.15), (0.38, 0.33, 0.18), (0.26, 0.25, 0.14), (0.45, 0.40, 0.25)],
}


def build_flora_library() -> dict:
    """5–8 biến thể mỗi loài (lưới thủ tục, 300–1.500 tam giác/cây), trả về {loài: collection}."""
    rng = np.random.default_rng(RNG_SEED)
    bark = mat_tex("M_VoCay", "bark_brown_02", scale=0.8, rough=0.9, tint=(0.8, 0.75, 0.7))
    libs = {}
    recipes = {
        "kim": [lambda: make_conifer(rng) for _ in range(7)],
        "phong": [lambda: make_broadleaf(rng) for _ in range(6)],
        "soi": [lambda: make_broadleaf(rng, tall=1.15) for _ in range(5)] + [lambda: make_bush(rng) for _ in range(2)],
        "rung_mua": [lambda: make_palm(rng) for _ in range(4)] + [lambda: make_broadleaf(rng, tall=1.45, umbrella=True) for _ in range(4)] + [lambda: make_bush(rng) for _ in range(2)],
        "bui_kho": [lambda: make_bush(rng, dry=True) for _ in range(6)],
    }
    for b, rs in recipes.items():
        leaf = mat_leaf(f"M_La_{b}", PALETTES[b])
        c = library(f"LIB_{b}")
        for i, r in enumerate(rs):
            obj_from_bm(r(), f"{b}_{i:02d}", c, (bark, leaf))
        libs[b] = c
    libs["da"] = build_rocks()
    return libs


def build_rocks() -> bpy.types.Collection:
    c = library("LIB_da")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(BOULDER))
    src = [o for o in bpy.data.objects if o not in before and o.type == "MESH"][0]
    for o in [o for o in bpy.data.objects if o not in before]:
        for uc in list(o.users_collection):
            uc.objects.unlink(o)
    bb = np.array([src.matrix_world @ Vector(v) for v in src.bound_box])
    size = (bb.max(0) - bb.min(0)).max()
    rng = np.random.default_rng(RNG_SEED + 7)
    for i, (sx, sy, sz) in enumerate([(1, 1, 1), (1.6, 1.1, 0.7), (0.8, 1.3, 1.4), (2.2, 1.6, 0.9)]):
        ob = bpy.data.objects.new(f"da_{i}", src.data)
        k = 2.4 / size  # đá chuẩn cao ~2,4 m, GN co giãn tiếp
        ob.scale = (k * sx, k * sy, k * sz)
        ob.rotation_euler = (0, 0, rng.uniform(0, 6.28))
        ob.location = (0, 0, -0.25 * k * sz * size)  # cắm chân xuống đất
        c.objects.link(ob)
    return c


def add_vegetation(terrain: bpy.types.Object, libs: dict, parent) -> dict:
    """Mỗi loài một object GN: Distribute Points (Poisson, khoảng cách tối thiểu theo loài, mật độ = thuộc tính
    `veg_<loài>` của địa hình) -> Instance on Points (chọn ngẫu nhiên biến thể, xoay Z, co giãn)."""
    spacing = {"kim": 3.2, "phong": 4.0, "soi": 4.5, "rung_mua": 3.4, "bui_kho": 5.0, "da": 6.0}
    scale = {"kim": (0.75, 1.25), "phong": (0.8, 1.2), "soi": (0.8, 1.3), "rung_mua": (0.8, 1.25), "bui_kho": (0.7, 1.3), "da": (0.4, 1.6)}
    coll = collection("ThucVat", parent)
    out = {}
    for k, (b, dmax) in enumerate(F.BIOMES.items()):
        ng = bpy.data.node_groups.new(f"GN_Rai_{b}", "GeometryNodeTree")
        ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        N, Ln = ng.nodes, ng.links
        go = N.new("NodeGroupOutput")
        oi = N.new("GeometryNodeObjectInfo")
        oi.transform_space = "ORIGINAL"
        oi.inputs["Object"].default_value = terrain
        dist = N.new("GeometryNodeDistributePointsOnFaces")
        dist.distribute_method = "POISSON"
        dist.inputs["Distance Min"].default_value = spacing[b]
        dist.inputs["Density Max"].default_value = dmax
        dist.inputs["Seed"].default_value = 11 + k
        na = N.new("GeometryNodeInputNamedAttribute")
        na.data_type = "FLOAT"
        na.inputs["Name"].default_value = f"veg_{b}"
        Ln.new(oi.outputs["Geometry"], dist.inputs["Mesh"])
        Ln.new(na.outputs["Attribute"], dist.inputs["Density Factor"])
        ci = N.new("GeometryNodeCollectionInfo")
        ci.inputs["Collection"].default_value = libs[b]
        ci.inputs["Separate Children"].default_value = True
        ci.inputs["Reset Children"].default_value = True
        iop = N.new("GeometryNodeInstanceOnPoints")
        iop.inputs["Pick Instance"].default_value = True
        ri = N.new("FunctionNodeRandomValue")
        ri.data_type = "INT"
        ri.inputs["Min"].default_value, ri.inputs["Max"].default_value = 0, len(libs[b].objects) - 1
        ri.inputs["Seed"].default_value = 101 + k
        rr = N.new("FunctionNodeRandomValue")
        rr.data_type = "FLOAT_VECTOR"
        rr.inputs["Min"].default_value = (-0.05, -0.05, 0.0) if b != "da" else (-0.4, -0.4, 0.0)
        rr.inputs["Max"].default_value = (0.05, 0.05, 6.283) if b != "da" else (0.4, 0.4, 6.283)
        rr.inputs["Seed"].default_value = 201 + k
        rs = N.new("FunctionNodeRandomValue")
        rs.data_type = "FLOAT"
        rs.inputs["Min"].default_value, rs.inputs["Max"].default_value = scale[b]
        rs.inputs["Seed"].default_value = 301 + k
        Ln.new(dist.outputs["Points"], iop.inputs["Points"])
        Ln.new(ci.outputs["Instances"], iop.inputs["Instance"])
        Ln.new(ri.outputs[0], iop.inputs["Instance Index"])
        Ln.new(rr.outputs[0], iop.inputs["Rotation"])
        Ln.new(rs.outputs[0], iop.inputs["Scale"])
        Ln.new(iop.outputs["Instances"], go.inputs[0])
        ob = bpy.data.objects.new(f"VEG_{b}", bpy.data.meshes.new(f"VEG_{b}"))
        coll.objects.link(ob)
        mod = ob.modifiers.new("Rai", "NODES")
        mod.node_group = ng
        out[b] = ob
    return out


# ====================================================================== nước
def mat_water(name="M_Nuoc", river=True):
    """Biển/sông/hồ: màu theo độ sâu (thuộc tính `depth`), bọt trắng ven bờ, gợn sóng động; sông chảy theo `flow`
    bằng flow-map 2 pha (2 lớp nhiễu trượt dọc dòng, đan chéo theo pha) nên thấy nước trôi về hạ lưu."""
    m, N, Ln, b = _new_mat(name)
    geo = N.new("ShaderNodeNewGeometry")
    dep = N.new("ShaderNodeAttribute")
    dep.attribute_name = "depth"
    ramp = N.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.10, 0.42, 0.42, 1)
    e[1].position, e[1].color = 1.0, (0.008, 0.045, 0.075, 1)
    mid = e.new(0.25)
    mid.color = (0.02, 0.16, 0.20, 1)
    dmr = N.new("ShaderNodeMapRange")
    dmr.inputs["From Max"].default_value = 14.0
    Ln.new(dep.outputs["Fac"], dmr.inputs["Value"])
    Ln.new(dmr.outputs["Result"], ramp.inputs["Fac"])
    t = N.new("ShaderNodeValue")
    t.label = "time"
    drive_frame(t.outputs[0], "frame / 24.0")
    # sóng: nhiễu 4D trôi theo thời gian
    wave = N.new("ShaderNodeTexNoise")
    wave.noise_dimensions = "4D"
    wave.inputs["Scale"].default_value = 0.09
    wave.inputs["Detail"].default_value = 6.0
    Ln.new(geo.outputs["Position"], wave.inputs["Vector"])
    tw = N.new("ShaderNodeMath")
    tw.operation = "MULTIPLY"
    tw.inputs[1].default_value = 0.18
    Ln.new(t.outputs[0], tw.inputs[0])
    Ln.new(tw.outputs[0], wave.inputs["W"])
    height = wave.outputs[0]
    if river:
        # flow-map: p - flow*phase*L, hai pha lệch 0,5, trộn theo |2·phase−1|
        flow = N.new("ShaderNodeAttribute")
        flow.attribute_name = "flow"
        riv = N.new("ShaderNodeAttribute")
        riv.attribute_name = "river"
        samples = []
        for off in (0.0, 0.5):
            ph = N.new("ShaderNodeMath")
            ph.operation = "MULTIPLY_ADD"
            ph.inputs[1].default_value = 0.35
            ph.inputs[2].default_value = off
            Ln.new(t.outputs[0], ph.inputs[0])
            fr = N.new("ShaderNodeMath")
            fr.operation = "FRACT"
            Ln.new(ph.outputs[0], fr.inputs[0])
            sc = N.new("ShaderNodeVectorMath")
            sc.operation = "SCALE"
            Ln.new(flow.outputs["Vector"], sc.inputs[0])
            k = N.new("ShaderNodeMath")
            k.operation = "MULTIPLY"
            k.inputs[1].default_value = -9.0
            Ln.new(fr.outputs[0], k.inputs[0])
            Ln.new(k.outputs[0], sc.inputs["Scale"])
            add = N.new("ShaderNodeVectorMath")
            add.operation = "ADD"
            Ln.new(geo.outputs["Position"], add.inputs[0])
            Ln.new(sc.outputs[0], add.inputs[1])
            nz = N.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = 0.35
            nz.inputs["Detail"].default_value = 4.0
            Ln.new(add.outputs[0], nz.inputs["Vector"])
            samples.append((nz.outputs[0], fr.outputs[0]))
        wgt = N.new("ShaderNodeMath")
        wgt.operation = "MULTIPLY_ADD"
        wgt.inputs[1].default_value = 2.0
        wgt.inputs[2].default_value = -1.0
        Ln.new(samples[0][1], wgt.inputs[0])
        ab = N.new("ShaderNodeMath")
        ab.operation = "ABSOLUTE"
        Ln.new(wgt.outputs[0], ab.inputs[0])
        mixf = N.new("ShaderNodeMix")
        Ln.new(ab.outputs[0], mixf.inputs["Factor"])
        Ln.new(samples[0][0], mixf.inputs["A"])
        Ln.new(samples[1][0], mixf.inputs["B"])
        mixr = N.new("ShaderNodeMix")
        Ln.new(riv.outputs["Fac"], mixr.inputs["Factor"])
        Ln.new(wave.outputs[0], mixr.inputs["A"])
        Ln.new(mixf.outputs["Result"], mixr.inputs["B"])
        height = mixr.outputs["Result"]
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.6
    Ln.new(height, bump.inputs["Height"])
    Ln.new(bump.outputs["Normal"], b.inputs["Normal"])
    # bọt ven bờ: độ sâu < 0,8 m, viền loang theo nhiễu động
    fz = N.new("ShaderNodeTexNoise")
    fz.noise_dimensions = "4D"
    fz.inputs["Scale"].default_value = 0.6
    Ln.new(geo.outputs["Position"], fz.inputs["Vector"])
    Ln.new(tw.outputs[0], fz.inputs["W"])
    fd = N.new("ShaderNodeMath")
    fd.operation = "MULTIPLY_ADD"
    fd.inputs[1].default_value = 0.9
    Ln.new(fz.outputs[0], fd.inputs[0])
    Ln.new(dep.outputs["Fac"], fd.inputs[2])
    foam = N.new("ShaderNodeMapRange")
    foam.inputs["From Min"].default_value, foam.inputs["From Max"].default_value = 1.15, 0.65
    Ln.new(fd.outputs[0], foam.inputs["Value"])
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[7].default_value = (0.85, 0.9, 0.92, 1)
    Ln.new(foam.outputs["Result"], mx.inputs["Factor"])
    Ln.new(ramp.outputs["Color"], mx.inputs[6])
    Ln.new(mx.outputs[2], b.inputs["Base Color"])
    rmr = N.new("ShaderNodeMapRange")
    rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.03, 0.6
    Ln.new(foam.outputs["Result"], rmr.inputs["Value"])
    Ln.new(rmr.outputs["Result"], b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = 0.6
    return m


def _grid_mesh(name, coll, X, Y, Z, keep_cell, attrs: dict, mat) -> bpy.types.Object:
    """Lưới đều từ mảng (h×w); chỉ giữ ô có keep_cell; thuộc tính đỉnh float hoặc vector."""
    h, w = X.shape
    ii, jj = np.nonzero(keep_cell)
    vid = np.full((h, w), -1, np.int64)
    used = np.zeros((h, w), bool)
    for di, dj in ((0, 0), (0, 1), (1, 0), (1, 1)):
        used[ii + di, jj + dj] = True
    vid[used] = np.arange(used.sum())
    co = np.stack([X[used], Y[used], Z[used]], -1).astype(np.float32)
    quads = np.stack([vid[ii + 1, jj], vid[ii + 1, jj + 1], vid[ii, jj + 1], vid[ii, jj]], -1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", (np.arange(len(quads)) * 4).astype(np.int32))
    me.update(calc_edges=True)
    for k, arr in attrs.items():
        a = np.asarray(arr)[used]
        if a.ndim == 2:
            at = me.attributes.new(k, "FLOAT_VECTOR", "POINT")
            at.data.foreach_set("vector", a.astype(np.float32).ravel())
        else:
            at = me.attributes.new(k, "FLOAT", "POINT")
            at.data.foreach_set("value", a.astype(np.float32))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def build_water(hm, parent) -> dict:
    """Mặt nước mực 0 (biển + sông + hồ nguồn + nội hải) theo water_mask (chừa khu ngầm Khu 9), lưới 4 m, sóng GN
    tắt dần ở chỗ nông; biển xa ngoài bản đồ là 4 tấm lớn. Hồ trên cao là mặt nước riêng ở đúng mực hồ."""
    coll = collection("Nuoc", parent)
    m = mat_water()
    wet = WH.water_mask(hm, cell=2)
    Hs = hm["h"][::2, ::2]
    n = Hs.shape[0]
    axis = np.linspace(-hm["half"], hm["half"], n)
    X, Y = np.meshgrid(axis, axis[::-1])
    keep = wet[:-1, :-1] | wet[1:, :-1] | wet[:-1, 1:] | wet[1:, 1:]
    river = np.asarray(hm["river"])
    d, t = WH.dist_to_polyline(X, Y, river)
    rw = 0.5 * (L.RIVER_WIDTH[0] + (L.RIVER_WIDTH[1] - L.RIVER_WIDTH[0]) * t) + 25.0
    riv = (1.0 - WH.smoothstep(rw * 0.8, rw * 1.4, d)) * WH.smoothstep(-1050, -980, Y)  # cửa sông hoà vào biển
    tang = np.gradient(river, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    idx = np.clip((t * (len(river) - 1)).round().astype(int), 0, len(river) - 1)
    flow = np.stack([tang[idx, 0], tang[idx, 1], np.zeros_like(X)], -1) * riv[..., None]
    sea = _grid_mesh("Bien", coll, X, Y, np.zeros_like(X), keep, {"depth": np.maximum(0.0, -Hs), "river": riv, "flow": flow}, m)
    waves(sea)
    # biển xa: khung 4 tấm quanh bản đồ (sâu 30 m)
    h, s = hm["half"], 9000.0
    bm = bmesh.new()
    for x0, y0, x1, y1 in ((-s, -s, s, -h), (-s, h, s, s), (-s, -h, -h, h), (h, -h, s, h)):
        bm.faces.new([bm.verts.new((x0, y0, 0)), bm.verts.new((x1, y0, 0)), bm.verts.new((x1, y1, 0)), bm.verts.new((x0, y1, 0))])
    far = obj_from_bm(bm, "BienXa", coll, (m,))
    at = far.data.attributes.new("depth", "FLOAT", "POINT")
    at.data.foreach_set("value", np.full(len(far.data.vertices), 30.0, np.float32))
    # hồ trên cao
    pm = mat_water("M_HoNui", river=False)
    for p in F.pools():
        r = p["r"] + 16.0
        i0, i1 = int((hm["half"] - p["y"] - r) / hm["grid_m"]), int((hm["half"] - p["y"] + r) / hm["grid_m"])
        j0, j1 = int((p["x"] - r + hm["half"]) / hm["grid_m"]), int((p["x"] + r + hm["half"]) / hm["grid_m"])
        Hp = hm["h"][i0 : i1 + 1, j0 : j1 + 1]
        ax_x = -hm["half"] + np.arange(j0, j1 + 1) * hm["grid_m"]
        ax_y = hm["half"] - np.arange(i0, i1 + 1) * hm["grid_m"]
        PX, PY = np.meshgrid(ax_x, ax_y)
        under = Hp < p["level"] - 0.02
        cell = under[:-1, :-1] | under[1:, :-1] | under[:-1, 1:] | under[1:, 1:]
        # chỉ giữ vùng nối với tâm hồ (không tràn sang trũng lân cận)
        cell &= np.hypot(PX[:-1, :-1] - p["x"], PY[:-1, :-1] - p["y"]) < p["r"] * 1.35
        _grid_mesh(f"Ho_{p['name']}", coll, PX, PY, np.full_like(PX, p["level"]), cell, {"depth": np.maximum(0.0, p["level"] - Hp)}, pm)
    return {"sea": sea}


def waves(ob, amp=0.55):
    """GN: dời đỉnh theo nhiễu 4D trôi theo thời gian, biên độ tắt về 0 ở chỗ sâu < 1,5 m (bờ đứng yên, không xuyên bãi)."""
    ng = bpy.data.node_groups.new("GN_Song", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, Ln = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    sp = N.new("GeometryNodeSetPosition")
    pos = N.new("GeometryNodeInputPosition")
    st = N.new("GeometryNodeInputSceneTime")
    nz = N.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 0.025
    nz.inputs["Detail"].default_value = 3.0
    tm = N.new("ShaderNodeMath")
    tm.operation = "MULTIPLY"
    tm.inputs[1].default_value = 0.12
    Ln.new(st.outputs["Seconds"], tm.inputs[0])
    Ln.new(pos.outputs["Position"], nz.inputs["Vector"])
    Ln.new(tm.outputs[0], nz.inputs["W"])
    dep = N.new("GeometryNodeInputNamedAttribute")
    dep.data_type = "FLOAT"
    dep.inputs["Name"].default_value = "depth"
    riv = N.new("GeometryNodeInputNamedAttribute")
    riv.data_type = "FLOAT"
    riv.inputs["Name"].default_value = "river"
    fade = N.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value, fade.inputs["From Max"].default_value = 1.5, 8.0
    Ln.new(dep.outputs["Attribute"], fade.inputs["Value"])
    calm = N.new("ShaderNodeMath")
    calm.operation = "SUBTRACT"
    calm.inputs[0].default_value = 1.0
    Ln.new(riv.outputs["Attribute"], calm.inputs[1])
    c0 = N.new("ShaderNodeMath")
    c0.operation = "SUBTRACT"
    c0.inputs[1].default_value = 0.5
    Ln.new(nz.outputs[0], c0.inputs[0])
    m1 = N.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    Ln.new(c0.outputs[0], m1.inputs[0])
    Ln.new(fade.outputs["Result"], m1.inputs[1])
    m2 = N.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    Ln.new(m1.outputs[0], m2.inputs[0])
    Ln.new(calm.outputs[0], m2.inputs[1])
    m3 = N.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    m3.inputs[1].default_value = 2.0 * amp
    Ln.new(m2.outputs[0], m3.inputs[0])
    cx = N.new("ShaderNodeCombineXYZ")
    Ln.new(m3.outputs[0], cx.inputs["Z"])
    Ln.new(gi.outputs[0], sp.inputs["Geometry"])
    Ln.new(cx.outputs[0], sp.inputs["Offset"])
    Ln.new(sp.outputs[0], go.inputs[0])
    ob.modifiers.new("Song", "NODES").node_group = ng


def mat_falls():
    """Màn thác: sọc dọc (nhiễu kéo dãn theo trục rơi) trôi xuống theo thời gian, trong mờ ở mép, hơi tự sáng."""
    m, N, Ln, b = _new_mat("M_Thac")
    uv = N.new("ShaderNodeUVMap")
    sep = N.new("ShaderNodeSeparateXYZ")
    Ln.new(uv.outputs["UV"], sep.inputs["Vector"])
    t = N.new("ShaderNodeValue")
    drive_frame(t.outputs[0], "frame / 24.0")
    sh = N.new("ShaderNodeMath")
    sh.operation = "MULTIPLY_ADD"
    sh.inputs[1].default_value = 1.6
    Ln.new(t.outputs[0], sh.inputs[0])
    Ln.new(sep.outputs["Y"], sh.inputs[2])
    cb = N.new("ShaderNodeCombineXYZ")
    ux = N.new("ShaderNodeMath")
    ux.operation = "MULTIPLY"
    ux.inputs[1].default_value = 14.0
    Ln.new(sep.outputs["X"], ux.inputs[0])
    Ln.new(ux.outputs[0], cb.inputs["X"])
    Ln.new(sh.outputs[0], cb.inputs["Y"])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 5.0
    Ln.new(cb.outputs[0], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.35, 0.7
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.55, 1.0
    Ln.new(nz.outputs[0], mr.inputs["Value"])
    edge = N.new("ShaderNodeMath")  # mép màn thác mờ dần: 4·u·(1−u)
    edge.operation = "PINGPONG"
    edge.inputs[1].default_value = 0.5
    Ln.new(sep.outputs["X"], edge.inputs[0])
    e2 = N.new("ShaderNodeMapRange")
    e2.inputs["From Max"].default_value = 0.18
    Ln.new(edge.outputs[0], e2.inputs["Value"])
    al = N.new("ShaderNodeMath")
    al.operation = "MULTIPLY"
    Ln.new(mr.outputs["Result"], al.inputs[0])
    Ln.new(e2.outputs["Result"], al.inputs[1])
    Ln.new(al.outputs[0], b.inputs["Alpha"])
    b.inputs["Base Color"].default_value = (0.82, 0.9, 0.95, 1)
    b.inputs["Roughness"].default_value = 0.25
    b.inputs["Emission Color"].default_value = (0.75, 0.85, 0.92, 1)
    Ln.new(mr.outputs["Result"], b.inputs["Emission Strength"])
    set_render_method(m, "BLENDED")
    return m


def mat_mist(name="M_BuiNuoc", strength=0.55, scale=0.08, speed=0.04, lo=0.45):
    """Bụi nước / mây: alpha = nhiễu động × mờ dần ra mép (toạ độ UV tâm 0,5), trắng tự sáng nhẹ, không đổ bóng."""
    m, N, Ln, b = _new_mat(name)
    tc = N.new("ShaderNodeTexCoord")
    geo = N.new("ShaderNodeNewGeometry")
    t = N.new("ShaderNodeValue")
    drive_frame(t.outputs[0], f"frame / 24.0 * {speed}")
    nz = N.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.6
    Ln.new(geo.outputs["Position"], nz.inputs["Vector"])
    Ln.new(t.outputs[0], nz.inputs["W"])
    sh = N.new("ShaderNodeMapRange")
    sh.inputs["From Min"].default_value, sh.inputs["From Max"].default_value = lo, lo + 0.27
    Ln.new(nz.outputs[0], sh.inputs["Value"])
    # mép: khoảng cách UV tới tâm
    vm = N.new("ShaderNodeVectorMath")
    vm.operation = "DISTANCE"
    vm.inputs[1].default_value = (0.5, 0.5, 0.0)
    Ln.new(tc.outputs["UV"], vm.inputs[0])
    rad = N.new("ShaderNodeMapRange")
    rad.inputs["From Min"].default_value, rad.inputs["From Max"].default_value = 0.5, 0.25
    Ln.new(vm.outputs["Value"], rad.inputs["Value"])
    al = N.new("ShaderNodeMath")
    al.operation = "MULTIPLY"
    Ln.new(sh.outputs["Result"], al.inputs[0])
    Ln.new(rad.outputs["Result"], al.inputs[1])
    a2 = N.new("ShaderNodeMath")
    a2.operation = "MULTIPLY"
    a2.inputs[1].default_value = strength
    Ln.new(al.outputs[0], a2.inputs[0])
    Ln.new(a2.outputs[0], b.inputs["Alpha"])
    b.inputs["Base Color"].default_value = (0.95, 0.96, 0.98, 1)
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (0.92, 0.94, 0.97, 1)
    b.inputs["Emission Strength"].default_value = 0.35
    set_render_method(m, "BLENDED")
    return m


def _disc(bm, center, radius, z, segs=48):
    """Đĩa có UV (tâm 0,5) để vật liệu mờ mép."""
    uvl = bm.loops.layers.uv.verify()
    c = bm.verts.new((center[0], center[1], z))
    ring = [bm.verts.new((center[0] + radius * math.cos(a), center[1] + radius * math.sin(a), z)) for a in np.linspace(0, 2 * math.pi, segs, endpoint=False)]
    for k in range(segs):
        f = bm.faces.new((c, ring[k], ring[(k + 1) % segs]))
        for lp in f.loops:
            lp[uvl].uv = (0.5 + (lp.vert.co.x - center[0]) / (2 * radius), 0.5 + (lp.vert.co.y - center[1]) / (2 * radius))


def build_waterfalls(hm, libs, parent):
    coll = collection("Thac", parent)
    fm, mist = mat_falls(), mat_mist(strength=0.7, scale=0.35, speed=0.3)
    for f in L.WATERFALLS:
        fx, fy = f.unit()
        u = Vector((fx, fy, 0))
        side = Vector((-fy, fx, 0))
        lip = Vector((f.lip[0], f.lip[1], f.top_z))
        drop = f.top_z - f.bottom_z
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.verify()
        nu, nv = 10, 28
        rows = []
        for j in range(nv + 1):
            v = j / nv
            out = 1.2 + 2.2 * math.sqrt(v)  # vòng cung rơi tự do nhẹ ra khỏi vách
            z = f.top_z - drop * v - (0.0 if j < nv else 0.3)
            w = f.width * (1.0 + 0.18 * v)  # loe nhẹ khi rơi
            rows.append([bm.verts.new(lip + u * out + side * (w * (i / nu - 0.5)) + Vector((0, 0, z - f.top_z))) for i in range(nu + 1)])
        for j in range(nv):
            for i in range(nu):
                fc = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
                for lp, (a, b) in zip(fc.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    lp[uvl].uv = (a / nu, 1.0 - b / nv)
        ob = obj_from_bm(bm, f"Thac_{f.code}", coll, (fm,))
        ob.visible_shadow = False
        # bụi nước chân thác: 3 đĩa đứng + 1 đĩa nằm
        base = lip + u * 3.4 + Vector((0, 0, -drop + 0.2))
        bm = bmesh.new()
        _disc(bm, (base.x, base.y), f.width * 1.3, base.z + 0.3)
        mo = obj_from_bm(bm, f"BuiNuoc_{f.code}", coll, (mist,))
        mo.visible_shadow = False
        for k, a in enumerate((0.0, 1.05, 2.1)):
            bm = bmesh.new()
            _disc(bm, (0.0, 0.0), f.width * 0.9 + 3.0, 0.0, 32)
            o = obj_from_bm(bm, f"BuiNuocDung_{f.code}_{k}", coll, (mist,))
            o.location = base + Vector((0, 0, f.width * 0.4))
            o.rotation_euler = (math.pi / 2, 0, math.atan2(fy, fx) + a)
            o.visible_shadow = False
        # đá ôm 2 bên mép thác (instance thư viện đá)
        rocks = list(libs["da"].objects)
        for k, sgn in enumerate((-1, 1, -1, 1)):
            r = rocks[k % len(rocks)]
            o = bpy.data.objects.new(f"DaThac_{f.code}_{k}", r.data)
            p = lip + side * sgn * (f.width / 2 + 1.6 + 1.2 * (k // 2)) - u * (1.0 + 2.5 * (k // 2))
            o.location = (p.x, p.y, WH.sample(hm, p.x, p.y) - 0.4)
            o.scale = tuple(v * (1.3 - 0.3 * (k // 2)) for v in r.scale)
            o.rotation_euler = (0, 0, k * 1.7)
            coll.objects.link(o)


# ====================================================================== mây
def build_clouds(parent):
    """Biển mây dưới đảo bay (6 lớp mỏng, mờ mép, có khoảng hở nhìn xuống hồ núi) + 3 dải mây vắt qua dãy tuyết."""
    coll = collection("May", parent)
    cs = L.CLOUD_SEA
    layers = 4  # bản soát đầu 6 lớp đặc che hết hồ/thác bên dưới -> 4 lớp mỏng, nhiều khoảng hở
    for k in range(layers):
        z = cs["z0"] + (cs["z1"] - cs["z0"]) * k / (layers - 1)
        m = mat_mist(f"M_BienMay_{k}", strength=0.9 - 0.1 * k, scale=0.008 + 0.002 * k, speed=0.02, lo=0.42)
        bm = bmesh.new()
        _disc(bm, cs["center"], cs["radius"] * (0.78 - 0.05 * abs(k - 1.5)), z, 64)
        o = obj_from_bm(bm, f"BienMay_{k}", coll, (m,))
        o.visible_shadow = False
    for k, (x, y, z, r) in enumerate(((-260.0, 760.0, 225.0, 320.0), (180.0, 780.0, 240.0, 280.0), (-620.0, 640.0, 175.0, 220.0))):
        for j in range(3):
            m = mat_mist(f"M_MayNui_{k}_{j}", strength=0.45, scale=0.005 + 0.002 * j, speed=0.015)
            bm = bmesh.new()
            _disc(bm, (x + 30 * j, y - 20 * j), r * (1.0 - 0.12 * j), z + 9 * j, 64)
            o = obj_from_bm(bm, f"MayNui_{k}_{j}", coll, (m,))
            o.visible_shadow = False


# ====================================================================== làng
def _box(bm, mn, mx, mat):
    res = bmesh.ops.create_cube(bm, size=1.0)
    for v in res["verts"]:
        v.co = Vector((mn[0] if v.co.x < 0 else mx[0], mn[1] if v.co.y < 0 else mx[1], mn[2] if v.co.z < 0 else mx[2]))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat
    return res


def _gable(bm, w, d, z, rise, over, mat, ridge_x=True):
    """Mái hai mái dốc có chìa (over) và bề dày 0,22 m; sống mái dọc trục X."""
    hw, hd = w / 2 + over, d / 2 + over
    th = 0.22
    for s in (-1, 1):
        a = [(-hw, s * hd, z), (hw, s * hd, z), (hw, 0, z + rise), (-hw, 0, z + rise)]
        top = [bm.verts.new(p) for p in a]
        bot = [bm.verts.new((p[0], p[1], p[2] - th)) for p in a]
        for fl in (top, bot[::-1], [top[0], top[1], bot[1], bot[0]], [top[1], top[2], bot[2], bot[1]], [top[3], top[0], bot[0], bot[3]]):
            try:
                f = bm.faces.new(fl)
                f.material_index = mat
            except ValueError:
                pass
    # đầu hồi tam giác (tường)
    for x in (-w / 2, w / 2):
        f = bm.faces.new([bm.verts.new((x, -d / 2, z)), bm.verts.new((x, d / 2, z)), bm.verts.new((x, 0, z + rise * (d / 2) / hd))])
        f.material_index = 0


STYLE = {
    # tường, mái, (cao tường, độ dốc mái), kiểu mái, nhà sàn, ống khói, màu cửa
    "tuyet": ("castle_wall_slates", "grey_roof_tiles_02", (3.0, 0.95), "gable", False, True),
    "doi_xanh": ("painted_plaster_wall", "thatch_roof_angled", (2.7, 0.8), "gable", False, True),
    "vinh_bao": ("old_stone_wall_02", "castle_wall_slates", (2.8, 0.7), "gable", False, True),
    "song": ("brown_planks_03", "thatch_roof_angled", (2.6, 0.75), "gable", True, False),
    "phong_do": ("fine_grained_wood", "grey_roof_tiles_02", (3.0, 0.5), "gable", False, False),
    "cao_nguyen": ("large_sandstone_blocks_01", "large_sandstone_blocks_01", (3.4, 0.0), "flat", False, False),
    "rung_mua": ("brown_planks_03", "thatch_roof_angled", (2.5, 0.9), "gable", True, False),
    "hoang_mac": ("rusty_metal_sheet", "rusty_metal_03", (2.6, 0.18), "lean", False, False),
}


def build_village_kit() -> dict:
    """Mỗi phong cách 3 biến thể nhà (kích thước chuẩn STYLE_SIZE, instance co giãn theo từng nhà) + chòi canh.
    Cửa ở mặt −Y cục bộ; cửa sổ là mặt tự sáng (đèn theo giờ trong ngày)."""
    win = mat_color("M_CuaSo", (0.08, 0.07, 0.05), rough=0.3, emit=(1.0, 0.62, 0.28), emit_strength=0.0)
    door = mat_color("M_CuaGo", (0.12, 0.07, 0.04), rough=0.8)
    wood = mat_tex("M_GoCot", "fine_grained_wood", scale=0.6, tint=(0.55, 0.42, 0.32))
    kits = {}
    for style, (wall_t, roof_t, (hw, pitch), roof_kind, stilt, chimney) in STYLE.items():
        walls = mat_tex(f"M_Tuong_{style}", wall_t, scale=0.45)
        roofm = mat_tex(f"M_Mai_{style}", roof_t, scale=0.5, metal=0.4 if style == "hoang_mac" else 0.0)
        w0, d0 = F.STYLE_SIZE[style]
        variants = []
        for v in range(3):
            bm = bmesh.new()
            h = hw * (1.0 + 0.12 * v)
            z0 = 1.6 if stilt else 0.0
            if stilt:  # cột sàn chôn sâu 4 m (bù dốc tới 3,5 m) + thang
                for px in (-w0 / 2 + 0.3, 0, w0 / 2 - 0.3):
                    for py in (-d0 / 2 + 0.3, d0 / 2 - 0.3):
                        _box(bm, (px - 0.13, py - 0.13, -4.0), (px + 0.13, py + 0.13, z0), 4)
                _box(bm, (-w0 / 2 - 0.2, -d0 / 2 - 0.2, z0 - 0.15), (w0 / 2 + 0.2, d0 / 2 + 0.2, z0), 4)
                for k in range(5):
                    _box(bm, (-0.6, -d0 / 2 - 0.9 + k * 0.05, z0 * k / 5), (0.6, -d0 / 2 - 0.6 + k * 0.05, z0 * k / 5 + 0.06), 4)
            _box(bm, (-w0 / 2, -d0 / 2, z0), (w0 / 2, d0 / 2, z0 + h), 0)
            if roof_kind == "gable":
                _gable(bm, w0, d0, z0 + h, d0 / 2 * pitch * (1.0 + 0.1 * v), 0.45, 1)
            elif roof_kind == "flat":
                _box(bm, (-w0 / 2 - 0.1, -d0 / 2 - 0.1, z0 + h), (w0 / 2 + 0.1, d0 / 2 + 0.1, z0 + h + 0.25), 1)
                for s in (-1, 1):  # lan can mái bằng
                    _box(bm, (-w0 / 2 - 0.1, s * d0 / 2 - 0.15, z0 + h + 0.25), (w0 / 2 + 0.1, s * d0 / 2 + 0.15, z0 + h + 0.75), 1)
            else:  # mái tôn một mái
                f = bm.faces.new([bm.verts.new(p) for p in ((-w0 / 2 - 0.4, -d0 / 2 - 0.5, z0 + h + 0.5), (w0 / 2 + 0.4, -d0 / 2 - 0.5, z0 + h + 0.5),
                                                              (w0 / 2 + 0.4, d0 / 2 + 0.5, z0 + h - 0.3), (-w0 / 2 - 0.4, d0 / 2 + 0.5, z0 + h - 0.3))])
                f.material_index = 1
            # cửa + cửa sổ (nhô 3 cm khỏi tường)
            _box(bm, (-0.55, -d0 / 2 - 0.03, z0), (0.55, -d0 / 2, z0 + 2.05), 3)
            for wx in (-w0 / 2 + 1.1, w0 / 2 - 1.1):
                _box(bm, (wx - 0.45, -d0 / 2 - 0.03, z0 + 1.0), (wx + 0.45, -d0 / 2, z0 + 1.9), 2)
                _box(bm, (wx - 0.45, d0 / 2, z0 + 1.0), (wx + 0.45, d0 / 2 + 0.03, z0 + 1.9), 2)
            for wy in (-0.8, 0.8):
                _box(bm, (w0 / 2, wy - 0.4, z0 + 1.0), (w0 / 2 + 0.03, wy + 0.4, z0 + 1.8), 2)
            if chimney:
                _box(bm, (w0 / 4, 0.3, z0 + h), (w0 / 4 + 0.6, 0.9, z0 + h + d0 / 2 * pitch + 1.0), 0)
            ob = obj_from_bm(bm, f"Nha_{style}_{v}", library(f"LIB_nha_{style}_{v}"), (walls, roofm, win, door, wood))
            variants.append(ob.users_collection[0])
        # chòi canh: 4 chân 7 m + sàn + lan can + mái
        bm = bmesh.new()
        for px in (-1.6, 1.6):
            for py in (-1.6, 1.6):
                _box(bm, (px - 0.15, py - 0.15, -1.0), (px + 0.15, py + 0.15, 7.0), 4)
        _box(bm, (-2.0, -2.0, 7.0), (2.0, 2.0, 7.25), 4)
        for s in (-1, 1):
            _box(bm, (-2.0, s * 2.0 - 0.05, 7.25), (2.0, s * 2.0 + 0.05, 8.2), 4)
            _box(bm, (s * 2.0 - 0.05, -2.0, 7.25), (s * 2.0 + 0.05, 2.0, 8.2), 4)
        for px in (-1.9, 1.9):
            for py in (-1.9, 1.9):
                _box(bm, (px - 0.08, py - 0.08, 7.25), (px + 0.08, py + 0.08, 9.6), 4)
        if roof_kind == "flat":
            _box(bm, (-2.3, -2.3, 9.6), (2.3, 2.3, 9.85), 1)
        else:
            _gable(bm, 4.0, 4.0, 9.6, 1.3, 0.3, 1)
        _box(bm, (-0.4, -0.4, 8.0), (0.4, 0.4, 8.6), 2)  # đèn canh
        ob = obj_from_bm(bm, f"Choi_{style}", library(f"LIB_choi_{style}"), (walls, roofm, win, door, wood))
        kits[style] = {"houses": variants, "tower": ob.users_collection[0], "wall_mat": walls}
    return kits


def _instance(name, coll_src, coll_dst, loc, rot_z, scale=(1, 1, 1)):
    e = bpy.data.objects.new(name, None)
    e.instance_type = "COLLECTION"
    e.instance_collection = coll_src
    e.location = loc
    e.rotation_euler = (0, 0, rot_z)
    e.scale = scale
    coll_dst.objects.link(e)
    return e


def build_villages(hm, villages, kits, parent) -> int:
    coll = collection("Lang", parent)
    stone = mat_tex("M_MongDa", "mossy_stone_wall", scale=0.5)
    n = 0
    for v in villages:
        style = v["style"]
        w0, d0 = F.STYLE_SIZE[style]
        cv = collection(f"Lang_{v['code']}", coll)
        bm = bmesh.new()
        for k, b in enumerate(v["houses"]):
            _instance(f"{v['code']}_nha_{k:02d}", kits[style]["houses"][b["variant"]], cv, (b["x"], b["y"], b["z"]), b["rot"], (b["w"] / w0, b["d"] / d0, 1.0))
            n += 1
            if style not in F.STILT_STYLES:  # móng đá bù dốc (chôn xuống dưới điểm thấp nhất)
                c, s = math.cos(b["rot"]), math.sin(b["rot"])
                res = _box(bm, (-b["w"] / 2 - 0.25, -b["d"] / 2 - 0.25, -b["plinth"] - 0.2), (b["w"] / 2 + 0.25, b["d"] / 2 + 0.25, 0.0), 0)
                for vt in res["verts"]:
                    x, y, z = vt.co
                    vt.co = Vector((b["x"] + x * c - y * s, b["y"] + x * s + y * c, b["z"] + z))
        t = v["tower"]
        _instance(f"{v['code']}_choi", kits[style]["tower"], cv, (t["x"], t["y"], t["z"] - 0.25), 0.0)
        if len(bm.verts):
            obj_from_bm(bm, f"Mong_{v['code']}", cv, (stone,))
        else:
            bm.free()
    return n


# ====================================================================== cầu
def build_bridges(hm, bridges, parent):
    coll = collection("Cau", parent)
    stone = mat_tex("M_DaCau", "castle_wall_slates", scale=0.4, tint=(0.85, 0.82, 0.78))
    plank = mat_tex("M_VanCau", "brown_planks_03", scale=0.5)
    pier_m = mat_tex("M_TruCau", "mossy_stone_wall", scale=0.4)
    for br in bridges:
        a, b = Vector((*br["a"], 0)), Vector((*br["b"], 0))
        u = (b - a).normalized()
        nrm = Vector((-u.y, u.x, 0))
        W = br["width"] / 2
        ns = max(8, int(br["span"] / 2.0))
        ts = np.linspace(0, 1, ns + 1)
        zs = F.deck_z(br, ts)
        stone_style = br["style"] == "da_vom"
        bm = bmesh.new()
        deck_mat = 0 if stone_style else 1
        prev = None
        for t, z in zip(ts, zs):
            p = a + (b - a) * float(t)
            # mặt cắt: mặt cầu dày 0,6 m + 2 lan can (đá đặc / gỗ thưa)
            ring = [bm.verts.new(p + nrm * s * W + Vector((0, 0, z + dz))) for s, dz in ((-1, 0.0), (1, 0.0), (1, -0.6), (-1, -0.6))]
            if prev:
                for i in range(4):
                    f = bm.faces.new((prev[i], prev[(i + 1) % 4], ring[(i + 1) % 4], ring[i]))
                    f.material_index = deck_mat
            prev = ring
        for s in (-1, 1):  # lan can
            for t0, t1 in zip(ts[:-1], ts[1:]):
                p0, p1 = a + (b - a) * float(t0), a + (b - a) * float(t1)
                z0, z1 = float(F.deck_z(br, t0)), float(F.deck_z(br, t1))
                if stone_style:
                    q = [p0 + nrm * s * (W - 0.35), p1 + nrm * s * (W - 0.35), p1 + nrm * s * W, p0 + nrm * s * W]
                    vs = [bm.verts.new(q[0] + Vector((0, 0, z0))), bm.verts.new(q[1] + Vector((0, 0, z1))), bm.verts.new(q[1] + Vector((0, 0, z1 + 1.0))), bm.verts.new(q[0] + Vector((0, 0, z0 + 1.0)))]
                    f = bm.faces.new(vs)
                    f.material_index = 0
                    vs2 = [bm.verts.new(q[3] + Vector((0, 0, z0))), bm.verts.new(q[2] + Vector((0, 0, z1))), bm.verts.new(q[2] + Vector((0, 0, z1 + 1.0))), bm.verts.new(q[3] + Vector((0, 0, z0 + 1.0)))]
                    f = bm.faces.new(vs2[::-1])
                    f.material_index = 0
                    f = bm.faces.new((vs[3], vs[2], vs2[2], vs2[3]))
                    f.material_index = 0
                else:
                    pc = p0 + nrm * s * (W - 0.1)
                    _box(bm, (pc.x - 0.08, pc.y - 0.08, z0), (pc.x + 0.08, pc.y + 0.08, z0 + 1.1), 1)
                    q0, q1 = p0 + nrm * s * (W - 0.1), p1 + nrm * s * (W - 0.1)
                    vs = [bm.verts.new(q0 + Vector((0, 0, z0 + 0.95))), bm.verts.new(q1 + Vector((0, 0, z1 + 0.95))), bm.verts.new(q1 + Vector((0, 0, z1 + 1.1))), bm.verts.new(q0 + Vector((0, 0, z0 + 1.1)))]
                    f = bm.faces.new(vs)
                    f.material_index = 1
        # trụ + vòm cuốn (cầu đá) / trụ đá đỡ dầm (cầu gỗ)
        supports = [0.0] + [p["t"] for p in br["piers"]] + [1.0]
        for p in br["piers"]:
            c = a + (b - a) * p["t"]
            zt = float(F.deck_z(br, p["t"])) - 0.6
            pw = 1.6 if stone_style else 1.1
            res = _box(bm, (-pw, -W - 0.4, p["bed"] - 2.0), (pw, W + 0.4, zt), 2)
            ang = math.atan2(u.y, u.x)
            for vt in res["verts"]:
                x, y, z = vt.co
                vt.co = Vector((c.x + x * math.cos(ang) - y * math.sin(ang), c.y + x * math.sin(ang) + y * math.cos(ang), z))
        if stone_style:
            for t0, t1 in zip(supports[:-1], supports[1:]):
                span = (t1 - t0) * br["span"]
                zc = float(F.deck_z(br, (t0 + t1) / 2)) - 0.6
                rise = min(span * 0.42, max(1.5, zc - 1.2))
                ring_prev = None
                for k in range(13):  # vòm cung tròn dẹt: mặt dưới + 2 tường đầu cầu (spandrel) khép tới mặt cầu
                    tt = t0 + (t1 - t0) * k / 12
                    pp = a + (b - a) * tt
                    zt = float(F.deck_z(br, tt)) - 0.6
                    za = zt - rise * (1.0 - math.sin(math.pi * k / 12)) - 0.3
                    ring = [bm.verts.new(pp + nrm * s * (W + 0.05) + Vector((0, 0, zz))) for s, zz in ((-1, za), (1, za), (1, zt), (-1, zt))]
                    if ring_prev:
                        for i0, i1 in ((0, 1), (1, 2), (3, 0)):
                            f = bm.faces.new((ring_prev[i0], ring[i0], ring[i1], ring_prev[i1]))
                            f.material_index = 0
                    ring_prev = ring
        ob = obj_from_bm(bm, f"Cau_{br['road']}", coll, (stone, plank, pier_m))
        ob.data.shade_flat()


# ====================================================================== đèn đường
def build_lamp_kit():
    glass = bpy.data.materials.get("M_DenKinh") or mat_color("M_DenKinh", (0.9, 0.8, 0.6), rough=0.2, emit=(1.0, 0.72, 0.38), emit_strength=0.0)
    iron = mat_color("M_SatDen", (0.05, 0.05, 0.055), rough=0.45, metal=0.85)
    bm = bmesh.new()
    _box(bm, (-0.22, -0.22, -0.3), (0.22, 0.22, 0.35), 0)
    _bm_cone(bm, 0.09, 0.06, 4.2, 8, 0, 0.35)
    _box(bm, (-0.04, -0.04, 4.35), (0.85, 0.04, 4.45), 0)
    _box(bm, (0.62, -0.2, 3.85), (1.02, 0.2, 4.3), 1)
    _box(bm, (0.58, -0.24, 4.3), (1.06, 0.24, 4.4), 0)
    obj_from_bm(bm, "DenDuong", library("LIB_den"), (iron, glass))
    return bpy.data.collections["LIB_den"]


def build_lamps(hm, lamps, parent):
    coll = collection("DenDuong", parent)
    lib = build_lamp_kit()
    lights = collection("DenDuong_Sang", coll)
    for k, l in enumerate(lamps):
        # cần đèn vươn ra phía đường: quay theo hướng tới ô đường gần nhất
        rp = F._nearest_road(hm, l["x"], l["y"], r=12.0, thr=0.8) if "bridge" not in l else None
        rot = math.atan2(rp[1] - l["y"], rp[0] - l["x"]) if rp else 0.0
        _instance(f"Den_{k:03d}", lib, coll, (l["x"], l["y"], l["z"]), rot)
        if "bridge" in l or k % 2 == 0:  # nửa số đèn làng có nguồn sáng thật (đêm), còn lại chỉ kính tự sáng
            ld = bpy.data.lights.new(f"DenSang_{k:03d}", "POINT")
            ld.energy, ld.color, ld.shadow_soft_size = 0.0, (1.0, 0.7, 0.4), 0.25
            lo = bpy.data.objects.new(f"DenSang_{k:03d}", ld)
            lo.location = (l["x"] + 0.82 * math.cos(rot), l["y"] + 0.82 * math.sin(rot), l["z"] + 3.95)
            lights.objects.link(lo)


# ====================================================================== hầm Khu 9
def build_tunnel(hm, parent):
    """Hào hở (sàn + tường chắn tới mép đất) -> cổng hầm (tường đầu hồi bê tông + 2 cánh cửa thép mở) ->
    hành lang hộp kín (sàn/tường/trần + dải đèn) -> vỏ phòng E8B (mở cửa nam + đông) -> đoạn nối -> buồng laser."""
    T = hm["tunnel"]
    coll = collection("HamKhu9", parent)
    conc = mat_tex("M_BeTong", "brushed_concrete", scale=0.35, rough=0.9)
    steel = mat_tex("M_ThepCua", "metal_plate", scale=0.4, rough=0.45, metal=0.8, tint=(0.55, 0.57, 0.6))
    strip = mat_color("M_DenHam", (0.9, 0.95, 1.0), rough=0.3, emit=(0.85, 0.92, 1.0), emit_strength=12.0)
    hazard = mat_color("M_SocVang", (0.85, 0.62, 0.05), rough=0.6)
    S = T["samples"]
    hw, wt, H, slab = T["half_w"], T["wall"], T["height"], T["slab"]
    portal = T["portal"]
    bm = bmesh.new()

    def frame_at(i):
        p = Vector((S[i][0], S[i][1], S[i][2]))
        j0, j1 = max(0, i - 1), min(len(S) - 1, i + 1)
        d = Vector((S[j1][0] - S[j0][0], S[j1][1] - S[j0][1], 0)).normalized()
        return p, d, Vector((-d.y, d.x, 0))

    def strip_quad(ring_fn, i0, i1, mat):
        for i in range(i0, i1):
            a, b = ring_fn(i), ring_fn(i + 1)
            for k in range(len(a) - 1):
                f = bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))
                f.material_index = mat

    cache = {}

    def V(key, co):
        if key not in cache:
            cache[key] = bm.verts.new(co)
        return cache[key]

    # sàn + tường chắn đoạn hở (tường cao tới wall_top = mép đất cao nhất 2 bên + 0,3 m)
    def open_ring(i, side):
        p, d, nr = frame_at(i)
        top = T["wall_top"][min(i, len(T["wall_top"]) - 1)] if T["wall_top"] else p.z + 3
        x0, x1 = side * hw, side * (hw + wt)
        return [V(("o", i, side, 0), p + nr * x0 + Vector((0, 0, -0.3))), V(("o", i, side, 1), p + nr * x0 + Vector((0, 0, top - p.z))),
                V(("o", i, side, 2), p + nr * x1 + Vector((0, 0, top - p.z))), V(("o", i, side, 3), p + nr * x1 + Vector((0, 0, -2.5)))]

    for side in (-1, 1):
        strip_quad(lambda i, s=side: open_ring(i, s) if s > 0 else open_ring(i, s)[::-1], 0, portal, 0)
    # sàn bê tông: mặt trên = sàn thiết kế (+0,02), đáy hào khắc thấp hơn 0,25 m nên đất không đâm xuyên
    floor = lambda i: [V(("f", i, 0), frame_at(i)[0] + frame_at(i)[2] * -(hw + wt) + Vector((0, 0, 0.02))), V(("f", i, 1), frame_at(i)[0] + frame_at(i)[2] * (hw + wt) + Vector((0, 0, 0.02)))]
    strip_quad(lambda i: floor(i)[::-1], 0, len(S) - 1, 0)

    # hành lang kín: tường + trần (mặt trong) + nắp ngoài
    def cov_ring(i):
        p, d, nr = frame_at(i)
        return [V(("c", i, 0), p + nr * -hw), V(("c", i, 1), p + nr * -hw + Vector((0, 0, H))), V(("c", i, 2), p + nr * hw + Vector((0, 0, H))), V(("c", i, 3), p + nr * hw)]

    strip_quad(lambda i: cov_ring(i), portal, len(S) - 1, 0)

    def cov_out(i):
        p, d, nr = frame_at(i)
        e = hw + wt
        return [V(("x", i, 0), p + nr * -e + Vector((0, 0, -0.3))), V(("x", i, 1), p + nr * -e + Vector((0, 0, H + slab))), V(("x", i, 2), p + nr * e + Vector((0, 0, H + slab))), V(("x", i, 3), p + nr * e + Vector((0, 0, -0.3)))]

    strip_quad(lambda i: cov_out(i)[::-1], portal, len(S) - 1, 0)
    # cổng hầm: tường đầu hồi bê tông bao quanh miệng + sọc vàng đen trên dầm cửa
    p, d, nr = frame_at(portal)
    ang = math.atan2(d.y, d.x)

    def place(res, origin, ang_):
        for vt in res["verts"]:
            x, y, z = vt.co
            vt.co = Vector((origin.x + x * math.cos(ang_) - y * math.sin(ang_), origin.y + x * math.sin(ang_) + y * math.cos(ang_), origin.z + z))

    place(_box(bm, (-1.0, -hw - 4.0, H), (0.2, hw + 4.0, H + 6.0), 0), p, ang)  # dầm + tường trên miệng (chôn vào đồi)
    for s in (-1, 1):
        place(_box(bm, (-1.0, s * (hw + wt) - (0.0 if s > 0 else 4.0), -0.3), (0.2, s * (hw + wt) + (4.0 if s > 0 else 0.0), H), 0), p, ang)
    place(_box(bm, (-1.06, -hw, H - 0.5), (-1.0, hw, H), 3), p, ang)
    # 2 cánh cửa thép mở hẳn ra ngoài: từ bản lề ở mép miệng hầm, áp dọc tường hào (lệch vào lòng hào 20°)
    for s in (-1, 1):
        hinge = p + nr * s * hw
        wdir = -d * math.cos(math.radians(20)) - nr * s * math.sin(math.radians(20))
        place(_box(bm, (0.0, -0.12, 0.0), (hw - 0.2, 0.12, H - 0.6), 1), Vector((hinge.x, hinge.y, p.z)), math.atan2(wdir.y, wdir.x))
    # cổng trên mặt đất ở cửa hầm: 2 trụ bê tông + giàn thép + biển báo
    p0, d0, n0 = frame_at(0)
    a0 = math.atan2(d0.y, d0.x)
    for s in (-1, 1):
        place(_box(bm, (-0.5, s * (hw + 1.2) - 0.5, -0.5), (0.5, s * (hw + 1.2) + 0.5, 4.5), 0), p0, a0)
    place(_box(bm, (-0.25, -hw - 1.7, 4.5), (0.25, hw + 1.7, 5.1), 1), p0, a0)
    place(_box(bm, (-0.27, -1.4, 4.55), (-0.25, 1.4, 5.05), 3), p0, a0)
    ob = obj_from_bm(bm, "Ham_KetCau", coll, (conc, steel, strip, hazard))
    # dải đèn trần + đèn điểm trong hành lang
    bm = bmesh.new()
    lc = collection("Ham_Den", coll)
    for i in range(portal + 1, len(S) - 1, 3):
        p, d, nr = frame_at(i)
        place(_box(bm, (-1.2, -0.12, H - 0.08), (1.2, 0.12, H - 0.02), 0), p, math.atan2(d.y, d.x))
        if (i - portal) % 6 == 1:
            ld = bpy.data.lights.new(f"HamSang_{i}", "POINT")
            ld.energy, ld.color, ld.shadow_soft_size = 180.0, (0.85, 0.92, 1.0), 0.4
            lo = bpy.data.objects.new(f"HamSang_{i}", ld)
            lo.location = p + Vector((0, 0, H - 0.4))
            lc.objects.link(lo)
    obj_from_bm(bm, "Ham_DaiDen", coll, (strip,))
    # vỏ phòng E8B (sàn có sẵn trong mô hình; vỏ: 4 tường + trần, mở cửa nam (hành lang) và đông (đoạn nối))
    r = T["room"]
    pad = T["room_pad"]
    (cx, cy), (rhx, rhy), fz = r["center"], r["half"], r["floor"]
    RH = T["room_height"]
    x0, x1, y0, y1 = cx - rhx - pad, cx + rhx + pad, cy - rhy - pad, cy + rhy + pad
    bm = bmesh.new()
    _box(bm, (x0 - wt, y0 - wt, fz - 0.4), (x1 + wt, y1 + wt, fz - 0.02), 0)  # sàn bê tông dưới đế phòng
    _box(bm, (x0 - wt, y0 - wt, fz + RH), (x1 + wt, y1 + wt, fz + RH + slab), 0)
    _box(bm, (x0 - wt, y1, fz), (x1 + wt, y1 + wt, fz + RH), 0)  # bắc
    _box(bm, (x0 - wt, y0 - wt, fz), (x0, y1, fz + RH), 0)  # tây
    tx = S[-1][0]
    _box(bm, (x0, y0 - wt, fz), (tx - hw, y0, fz + RH), 0)  # nam (chừa miệng hành lang)
    _box(bm, (tx + hw, y0 - wt, fz), (x1 + wt, y0, fz + RH), 0)
    _box(bm, (tx - hw, y0 - wt, fz + H), (tx + hw, y0, fz + RH), 0)
    ly = T["link"][0][1]
    _box(bm, (x1, y0, fz), (x1 + wt, ly - 1.6, fz + RH), 0)  # đông (chừa cửa đoạn nối)
    _box(bm, (x1, ly + 1.6, fz), (x1 + wt, y1, fz + RH), 0)
    _box(bm, (x1, ly - 1.6, fz + 3.4), (x1 + wt, ly + 1.6, fz + RH), 0)
    # đoạn nối 3,2 × 3,4 m
    (lx0, ly0), (lx1, ly1) = T["link"]
    _box(bm, (x1 + wt, ly0 - 1.6 - wt, fz - 0.4), (lx1 + 0.5, ly0 + 1.6 + wt, fz - 0.02), 0)
    _box(bm, (x1 + wt, ly0 - 1.6 - wt, fz + 3.4), (lx1 + 0.5, ly0 + 1.6 + wt, fz + 3.4 + slab), 0)
    for s in (-1, 1):
        _box(bm, (x1 + wt, ly0 + s * 1.6 - (wt if s < 0 else 0), fz), (lx1 + 0.5, ly0 + s * 1.6 + (wt if s > 0 else 0), fz + 3.4), 0)
    # buồng laser
    ch = T["chamber"]
    (kx, ky), (khx, khy) = ch["center"], ch["half"]
    CH = ch["height"]
    _box(bm, (kx - khx - wt, ky - khy - wt, fz - 0.4), (kx + khx + wt, ky + khy + wt, fz - 0.02), 1)
    _box(bm, (kx - khx - wt, ky - khy - wt, fz + CH), (kx + khx + wt, ky + khy + wt, fz + CH + slab), 0)
    _box(bm, (kx + khx, ky - khy - wt, fz), (kx + khx + wt, ky + khy + wt, fz + CH), 1)
    for s in (-1, 1):
        _box(bm, (kx - khx - wt, (ky + s * khy) - (wt if s < 0 else 0), fz), (kx + khx, (ky + s * khy) + (wt if s > 0 else 0), fz + CH), 1)
    _box(bm, (kx - khx - wt, ky - khy, fz), (kx - khx, ly0 - 1.6, fz + CH), 1)
    _box(bm, (kx - khx - wt, ly0 + 1.6, fz), (kx - khx, ky + khy, fz + CH), 1)
    _box(bm, (kx - khx - wt, ly0 - 1.6, fz + 3.4), (kx - khx, ly0 + 1.6, fz + CH), 1)
    for s in (-1, 1):  # dải đèn xanh lạnh dọc chân tường buồng
        _box(bm, (kx - khx + 0.3, ky + s * (khy - 0.06) - 0.03, fz + 0.1), (kx + khx - 0.3, ky + s * (khy - 0.06) + 0.03, fz + 0.25), 2)
    obj_from_bm(bm, "Ham_PhongBuong", coll, (conc, steel, strip))
    for name, pos, e, col in (("PhongSang_1", (cx - 2.5, cy, fz + RH - 0.5), 260.0, (1.0, 0.9, 0.8)), ("PhongSang_2", (cx + 2.5, cy + 1.5, fz + RH - 0.5), 220.0, (1.0, 0.9, 0.8)),
                              ("NoiSang", ((lx0 + lx1) / 2, ly0, fz + 3.0), 80.0, (0.85, 0.92, 1.0)), ("BuongSang_1", (kx - 1.5, ky, fz + CH - 0.4), 160.0, (0.55, 0.75, 1.0)),
                              ("BuongSang_2", (kx + 2.0, ky, fz + CH - 0.4), 120.0, (0.55, 0.75, 1.0))):
        ld = bpy.data.lights.new(name, "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = e, col, 0.5
        lo = bpy.data.objects.new(name, ld)
        lo.location = pos
        lc.objects.link(lo)
    return ob


# ====================================================================== giờ trong ngày
def apply_time(scene, name: str):
    """Đổi giờ: trời (Sky Texture), nắng (hướng/màu/năng lượng), màu sương khí quyển, đèn đường/cửa sổ."""
    p = F.TIME_PRESETS[name]
    w = scene.world
    sky = next((n for n in w.node_tree.nodes if n.type == "TEX_SKY"), None)
    if sky:
        for prop, val in (("sun_elevation", math.radians(p["elev"])), ("sun_rotation", math.radians(p["azim"]))):
            if hasattr(sky, prop):
                setattr(sky, prop, val)
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Strength"].default_value = p["sky"]
    sun = bpy.data.objects.get("Sun")
    if sun:
        d = Vector(F.sun_vector(p["elev"], p["azim"]))
        sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sun.data.color = p["sun_rgb"]
        sun.data.energy = p["sun_energy"]
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.type == "EMISSION" and n.label == "HAZE":
                n.inputs["Color"].default_value = (*p["haze"], 1)
    for nm, k in (("M_CuaSo", 3.5), ("M_DenKinh", 9.0)):
        m = bpy.data.materials.get(nm)
        if m:
            b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            b.inputs["Emission Strength"].default_value = k * p["lamps"]
    for ob in bpy.data.objects:
        if ob.type == "LIGHT" and ob.name.startswith("DenSang_"):
            ob.data.energy = 120.0 * p["lamps"]
            ob.hide_render = p["lamps"] <= 0.0
    scene["akun_time"] = name
