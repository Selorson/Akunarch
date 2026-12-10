"""Dựng bản gốc Blender của Xưởng Thế Giới Mở (Blender 5.2, chạy nền, chỉ CPU — không render).

1) Cache: mỗi .glb bản thật được nhập 1 lần vào world/cache/<slug>.blend (collection <slug>,
   gốc dời về tâm mặt bằng). Dựng lại khi .glb đổi (mtime/size). File .glb gốc chỉ được ĐỌC.
2) Thế giới: world/akunalia_world.blend — địa hình từ heightmap, nước, trời + nắng chung,
   17 nhà LINK từ cache (collection instance, không chép dữ liệu), 4 camera toàn cảnh, camera Flycam.

Giai đoạn 2 (world_detail.py): thực vật GN, nước sóng/sông chảy/hồ trên cao, 3 thác, mây, 8 làng, 4 cầu, đèn,
hầm Khu 9, giờ trong ngày. QA ghi world/data/detail_qa.json cho test đọc.

Chạy: blender -b --factory-startup --python build_world_blend.py -- [--flycam <bất kỳ tệp đường bay>] [--flycam-ham <json>]
      [--time sang|trua|chieu|hoang_hon|dem] [--only-cache] [--no-detail]
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flycam_lens as LENS  # noqa: E402
import world_detail as WD  # noqa: E402
import world_features as F  # noqa: E402
import world_heightmap as WH  # noqa: E402
import world_layout as L  # noqa: E402

TEX = Path(r"E:\Tools-3D\polyhaven\textures")
CACHE = L.WORLD_DIR / "cache"
WORLD_BLEND = L.WORLD_DIR / "akunalia_world.blend"


def args() -> dict:
    tail = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    out, i = {}, 0
    while i < len(tail):
        if tail[i].startswith("--"):
            if i + 1 < len(tail) and not tail[i + 1].startswith("--"):
                out[tail[i][2:]] = tail[i + 1]
                i += 2
            else:
                out[tail[i][2:]] = "1"
                i += 1
        else:
            i += 1
    return out


# ---------------- 1) cache nhà ----------------
def build_cache(h: L.House) -> Path:
    blend = CACHE / f"{h.slug}.blend"
    meta = CACHE / f"{h.slug}.json"
    src = Path(h.glb)
    key = {"glb": str(src), "mtime_ns": src.stat().st_mtime_ns, "size": src.stat().st_size}
    if blend.is_file() and meta.is_file() and json.loads(meta.read_text(encoding="utf-8")) == key:
        return blend
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.import_scene.gltf(filepath=str(src), import_pack_images=True)
    except TypeError:
        bpy.ops.import_scene.gltf(filepath=str(src))
    scene = bpy.context.scene
    coll = bpy.data.collections.new(h.slug)
    scene.collection.children.link(coll)
    root = bpy.data.objects.new(f"ROOT_{h.code}", None)
    coll.objects.link(root)
    lx, ly = h.local_center
    for ob in list(scene.collection.objects):
        scene.collection.objects.unlink(ob)
        coll.objects.link(ob)
        if ob.parent is None and ob is not root:
            ob.parent = root
    for c in list(scene.collection.children):
        if c is not coll:  # importer có thể tạo collection riêng
            for ob in list(c.all_objects):
                if ob.name not in coll.objects:
                    coll.objects.link(ob)
                if ob.parent is None and ob is not root:
                    ob.parent = root
            scene.collection.children.unlink(c)
    root.location = (-lx, -ly, 0.0)  # tâm mặt bằng về gốc collection
    for img in bpy.data.images:
        if img.source == "FILE" and not img.packed_file and img.filepath:
            try:
                img.pack()
            except RuntimeError:
                pass
    CACHE.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=False)
    meta.write_text(json.dumps(key), encoding="utf-8")
    print(f"[CACHE] {h.code} {h.slug} <- {src.name}")
    return blend


def measure_rims(houses, caches: dict) -> dict:
    """Cao độ viền đế sa bàn (so với gốc glTF y=0): phân vị 75% cao độ các đỉnh nằm trong dải 0,6 m sát mép
    hộp bao. Đế chìm (vách dưới 0) cho ~0; đế nổi như tường thành Xoáy Ốc cho chiều cao tường. Kẹp 0..6 m."""
    out_p = L.WORLD_DIR / "data" / "house_rims.json"
    rims = json.loads(out_p.read_text(encoding="utf-8")) if out_p.is_file() else {}
    for h in houses:
        meta = json.loads((CACHE / f"{h.slug}.json").read_text(encoding="utf-8"))
        if rims.get(h.slug, {}).get("key") == meta:
            continue
        bpy.ops.wm.open_mainfile(filepath=str(caches[h.slug]))
        hx, hy = h.half_xy
        zs = []
        dg = bpy.context.evaluated_depsgraph_get()
        for ob in bpy.data.collections[h.slug].all_objects:
            if ob.type != "MESH":
                continue
            me = ob.evaluated_get(dg).to_mesh()
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            mw = np.array(ob.matrix_world, np.float32)
            w = co @ mw[:3, :3].T + mw[:3, 3]
            edge = (np.abs(w[:, 0]) > hx - 0.6) | (np.abs(w[:, 1]) > hy - 0.6)
            zs.append(w[edge, 2])
            ob.evaluated_get(dg).to_mesh_clear()
        z = np.concatenate(zs) if zs else np.zeros(1)
        rim = float(np.clip(np.percentile(z, 75), 0.0, 6.0)) if z.size else 0.0
        rims[h.slug] = {"key": meta, "rim_z": round(rim, 2), "edge_verts": int(z.size)}
        print(f"[RIM] {h.code} rim_z={rim:.2f} edge_verts={z.size}")
    out_p.write_text(json.dumps(rims, indent=1), encoding="utf-8")
    return rims


# ---------------- 2) thế giới ----------------
def terrain_mesh(npz: Path, extra: dict | None = None) -> bpy.types.Object:
    z = np.load(npz)
    H, road = z["h"], z["road"]
    g, half = (float(v) for v in z["meta"])
    n = H.shape[0]
    axis = np.linspace(-half, half, n)
    X, Y = np.meshgrid(axis, axis[::-1])
    co = np.stack([X, Y, H], -1).reshape(-1, 3).astype(np.float32)
    ii, jj = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij")
    v0 = (ii * n + jj).ravel()
    quads = np.stack([v0 + n, v0 + n + 1, v0 + 1, v0], -1)  # ngược chiều kim đồng hồ nhìn từ trên
    me = bpy.data.meshes.new("Terrain")
    me.vertices.add(n * n)
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", (np.arange(len(quads)) * 4).astype(np.int32))
    me.update(calc_edges=True)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", (co[quads.ravel(), :2] / 45.0).ravel())
    attr = me.attributes.new("road", "FLOAT", "POINT")
    attr.data.foreach_set("value", road.ravel().astype(np.float32))
    for name, arr in ({"snow": z["snow"]} | (extra or {})).items():  # băng tuyết + mật độ thực vật veg_<loài> cho GN
        a = me.attributes.new(name, "FLOAT", "POINT")
        a.data.foreach_set("value", np.asarray(arr, np.float32).ravel())
    me.shade_smooth()
    ob = bpy.data.objects.new("Terrain", me)
    return ob


def _img(nodes, folder: str, kind: str, noncolor: bool, x: float, y: float, box: bool = False):
    t = nodes.new("ShaderNodeTexImage")
    t.location = (x, y)
    p = TEX / folder / f"{kind}_2k.jpg"
    t.image = bpy.data.images.load(str(p), check_existing=True)
    if noncolor:
        t.image.colorspace_settings.name = "Non-Color"
    if box:
        t.projection = "BOX"
        t.projection_blend = 0.25
    return t


HAZE = (0.58, 0.68, 0.82, 1.0)


def add_haze(m: bpy.types.Material, dist: float = 7000.0, strength: float = 0.55):
    """Trộn BSDF với màu trời theo khoảng cách camera: 1 - exp(-d/dist) (phối cảnh khí quyển)."""
    N, Ln = m.node_tree.nodes, m.node_tree.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    bsdf_link = next(lk for lk in Ln if lk.to_node == out and lk.to_socket.name == "Surface")
    src = bsdf_link.from_socket
    cam = N.new("ShaderNodeCameraData")
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = -1.0 / dist
    ex = N.new("ShaderNodeMath")
    ex.operation = "EXPONENT"
    inv = N.new("ShaderNodeMath")
    inv.operation = "MULTIPLY_ADD"
    inv.inputs[1].default_value = -strength
    inv.inputs[2].default_value = strength
    Ln.new(cam.outputs["View Distance"], mul.inputs[0])
    Ln.new(mul.outputs[0], ex.inputs[0])
    Ln.new(ex.outputs[0], inv.inputs[0])
    em = N.new("ShaderNodeEmission")
    em.label = "HAZE"  # world_detail.apply_time đổi màu theo giờ
    em.inputs["Color"].default_value = HAZE
    em.inputs["Strength"].default_value = 1.0
    mixs = N.new("ShaderNodeMixShader")
    Ln.new(inv.outputs[0], mixs.inputs["Fac"])
    Ln.new(src, mixs.inputs[1])
    Ln.new(em.outputs[0], mixs.inputs[2])
    Ln.new(mixs.outputs[0], out.inputs["Surface"])


def terrain_material() -> bpy.types.Material:
    m = bpy.data.materials.new("M_Terrain")
    m.use_nodes = True
    nt = m.node_tree
    N, Ln = nt.nodes, nt.links
    bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.92
    uv = N.new("ShaderNodeTexCoord")
    uv.location = (-1400, 0)
    obj_map = N.new("ShaderNodeMapping")
    obj_map.location = (-1200, -500)
    obj_map.inputs["Scale"].default_value = (1 / 14, 1 / 14, 1 / 14)
    Ln.new(uv.outputs["Object"], obj_map.inputs["Vector"])

    grass = _img(N, "aerial_grass_rock", "Diffuse", False, -900, 400)
    sand = _img(N, "aerial_sand", "Diffuse", False, -900, 150)
    rock = _img(N, "rock_face_03", "Diffuse", False, -900, -500, box=True)
    mud = _img(N, "brown_mud_leaves_01", "Diffuse", False, -900, -100)
    for t in (grass, sand, mud):
        Ln.new(uv.outputs["UV"], t.inputs["Vector"])
    Ln.new(obj_map.outputs["Vector"], rock.inputs["Vector"])

    geo = N.new("ShaderNodeNewGeometry")
    geo.location = (-1400, -900)
    sep_n = N.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1200, -900)
    Ln.new(geo.outputs["Normal"], sep_n.inputs["Vector"])
    sep_p = N.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1200, -1100)
    Ln.new(geo.outputs["Position"], sep_p.inputs["Vector"])
    noise = N.new("ShaderNodeTexNoise")
    noise.location = (-1200, -1300)
    noise.inputs["Scale"].default_value = 0.01
    Ln.new(geo.outputs["Position"], noise.inputs["Vector"])

    def mr(src, a, b, x, y):
        r = N.new("ShaderNodeMapRange")
        r.location = (x, y)
        r.inputs["From Min"].default_value = a
        r.inputs["From Max"].default_value = b
        Ln.new(src, r.inputs["Value"])
        return r.outputs["Result"]

    rock_f = mr(sep_n.outputs["Z"], 0.86, 0.70, -800, -900)  # dốc > ~35° lộ đá
    sand_f = mr(sep_p.outputs["Z"], 3.5, 1.2, -800, -1100)  # bãi cát ven nước
    snow_in = N.new("ShaderNodeMath")
    snow_in.location = (-950, -1300)
    snow_in.operation = "MULTIPLY_ADD"
    snow_in.inputs[1].default_value = 60.0
    Ln.new(noise.outputs["Fac"], snow_in.inputs[0])
    Ln.new(sep_p.outputs["Z"], snow_in.inputs[2])
    snow_alt = mr(snow_in.outputs["Value"], 250.0, 300.0, -800, -1300)
    snow_a = N.new("ShaderNodeAttribute")  # băng sườn bắc + gò chôn bệ Xoáy Ốc + tuyết dãy bắc (heightmap)
    snow_a.attribute_name = "snow"
    snow_mx = N.new("ShaderNodeMath")
    snow_mx.operation = "MAXIMUM"
    Ln.new(snow_alt, snow_mx.inputs[0])
    Ln.new(snow_a.outputs["Fac"], snow_mx.inputs[1])
    snow_f = snow_mx.outputs[0]
    road_a = N.new("ShaderNodeAttribute")
    road_a.location = (-900, -700)
    road_a.attribute_name = "road"

    def mix(a, b, fac, x, y):
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.location = (x, y)
        Ln.new(fac, mx.inputs["Factor"])
        Ln.new(a, mx.inputs[6])
        Ln.new(b, mx.inputs[7])
        return mx.outputs[2]

    c = mix(grass.outputs["Color"], sand.outputs["Color"], sand_f, -400, 300)
    c = mix(c, mud.outputs["Color"], road_a.outputs["Fac"], -200, 300)
    c = mix(c, rock.outputs["Color"], rock_f, 0, 300)
    # nền rừng tối hơn dưới tán cây (tổng mật độ thực vật)
    floor_a = N.new("ShaderNodeAttribute")
    floor_a.attribute_name = "veg_sum"
    dark = N.new("ShaderNodeMix")
    dark.data_type, dark.blend_type = "RGBA", "MULTIPLY"
    dark.inputs[7].default_value = (0.42, 0.45, 0.32, 1)
    fm = N.new("ShaderNodeMath")
    fm.operation = "MULTIPLY"
    fm.inputs[1].default_value = 0.8
    Ln.new(floor_a.outputs["Fac"], fm.inputs[0])
    Ln.new(fm.outputs[0], dark.inputs["Factor"])
    Ln.new(c, dark.inputs[6])
    c = dark.outputs[2]
    # biến thiên màu cỡ lớn (vài trăm mét) che mô-típ lặp của texture
    macro = N.new("ShaderNodeTexNoise")
    macro.location = (-400, 600)
    macro.inputs["Scale"].default_value = 0.0035
    macro.inputs["Detail"].default_value = 4
    Ln.new(geo.outputs["Position"], macro.inputs["Vector"])
    tint = N.new("ShaderNodeMapRange")
    tint.location = (-200, 600)
    tint.inputs["To Min"].default_value = 0.62
    tint.inputs["To Max"].default_value = 1.18
    Ln.new(macro.outputs["Fac"], tint.inputs["Value"])
    hsv = N.new("ShaderNodeHueSaturation")
    hsv.location = (100, 500)
    hsv.inputs["Hue"].default_value = 0.53  # kéo cỏ khỏi ngả vàng
    hsv.inputs["Saturation"].default_value = 0.85
    Ln.new(tint.outputs["Result"], hsv.inputs["Value"])
    Ln.new(c, hsv.inputs["Color"])
    c = hsv.outputs["Color"]
    snow_rgb = N.new("ShaderNodeRGB")
    snow_rgb.location = (0, 0)
    snow_rgb.outputs[0].default_value = (0.86, 0.89, 0.95, 1)
    c = mix(c, snow_rgb.outputs[0], snow_f, 200, 300)
    Ln.new(c, bsdf.inputs["Base Color"])
    add_haze(m)
    # ẩn phần địa hình nằm trong lòng hầm Khu 9 (world_features.tunnel_hide_mask): trộn trong suốt Ở CUỐI chuỗi,
    # sau lớp sương (sương là shader phát sáng, alpha của BSDF không đi qua được)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    last = next(lk for lk in Ln if lk.to_node == out and lk.to_socket.name == "Surface").from_socket
    hide = N.new("ShaderNodeAttribute")
    hide.attribute_name = "an_dia_hinh"
    step = N.new("ShaderNodeMath")
    step.operation = "GREATER_THAN"
    step.inputs[1].default_value = 0.5
    Ln.new(hide.outputs["Fac"], step.inputs[0])
    tr = N.new("ShaderNodeBsdfTransparent")
    mix_h = N.new("ShaderNodeMixShader")
    Ln.new(step.outputs[0], mix_h.inputs["Fac"])
    Ln.new(last, mix_h.inputs[1])
    Ln.new(tr.outputs[0], mix_h.inputs[2])
    Ln.new(mix_h.outputs[0], out.inputs["Surface"])
    return m


def sky_and_sun(scene, elev_deg=24.0, azim_deg=225.0):
    w = bpy.data.worlds.new("W_Akunalia")
    scene.world = w
    w.use_nodes = True
    N, Ln = w.node_tree.nodes, w.node_tree.links
    bg = next(n for n in N if n.type == "BACKGROUND")
    sky = N.new("ShaderNodeTexSky")
    types = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
    for want in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING"):
        if want in types:
            sky.sky_type = want
            break
    for prop, val in (("sun_elevation", math.radians(elev_deg)), ("sun_rotation", math.radians(azim_deg)), ("altitude", 200.0), ("air_density", 1.0), ("aerosol_density", 1.6), ("dust_density", 1.6)):
        if hasattr(sky, prop):
            try:
                setattr(sky, prop, val)
            except (TypeError, AttributeError):
                pass
    Ln.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.35
    # Không dùng sương thể tích của world: Eevee tính theo lát, trên quãng km làm đen cả khung
    # (ledger Ruling R3). Sương khí quyển làm trong shader địa hình/nước: add_haze().

    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.0
    sun.angle = math.radians(1.2)
    sun.color = (1.0, 0.93, 0.82)
    so = bpy.data.objects.new("Sun", sun)
    # hướng ánh nắng khớp mặt trời trên bầu trời (azim đo từ +Y theo chiều kim đồng hồ)
    d = Vector((math.sin(math.radians(azim_deg)) * math.cos(math.radians(elev_deg)), math.cos(math.radians(azim_deg)) * math.cos(math.radians(elev_deg)), math.sin(math.radians(elev_deg))))
    so.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(so)


def camera(name: str, lens: float = 30.0) -> bpy.types.Object:
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.5
    cd.clip_end = 8000.0
    ob = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def aim(ob, pos, target):
    ob.location = Vector(pos)
    ob.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def flycam(scene, spec: dict, name: str = "CAM_FLY") -> bpy.types.Object:
    """Camera từ BẤT KỲ tệp đường bay (cũ chỉ fov_deg ngang, mới có lens_mm + roll_deg từng khung) — keyframe mọi khung."""
    from mathutils import Quaternion

    keys = LENS.blender_keys(spec)
    cam = camera(name, keys[0]["lens"])
    cam["frames"] = len(keys)  # render_world_draft đặt khoảng khung theo camera
    cam["flycam_name"] = spec.get("name", "")
    prev = None
    for k in keys:
        cam.location = Vector(k["location"])
        q = (Vector(k["look"]) - Vector(k["location"])).to_track_quat("-Z", "Y") @ Quaternion((0.0, 0.0, 1.0), math.radians(k["roll_deg"]))
        e = q.to_euler("XYZ", prev) if prev else q.to_euler("XYZ")
        cam.rotation_euler = e
        prev = e
        cam.data.lens = k["lens"]
        cam.keyframe_insert("location", frame=k["frame"])
        cam.keyframe_insert("rotation_euler", frame=k["frame"])
        cam.data.keyframe_insert("lens", frame=k["frame"])
    scene.frame_start, scene.frame_end = 1, max(scene.frame_end if name != "CAM_FLY" else 1, len(keys))
    scene.render.fps = int(spec.get("fps", 24))
    return cam


def build_world(houses, caches: dict, flycam_json: Path | None, ham_json: Path | None = None, time_name: str = F.DEFAULT_TIME, detail: bool = True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Akunalia"
    scene.unit_settings.system = "METRIC"
    L.WORLD_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(WORLD_BLEND))  # cần đường dẫn trước để link tương đối

    land = bpy.data.collections.new("DiaHinh")
    scene.collection.children.link(land)
    npz = L.WORLD_DIR / "data" / "heightmap_2m.npz"
    hm = WH.load(npz)
    extra, villages = {}, []
    if detail:
        villages = F.place_villages(hm, houses)
        dens = F.biome_density(hm, houses, villages)
        extra = {f"veg_{b}": d for b, d in dens.items()}
        extra["veg_sum"] = np.clip(sum(d for b, d in dens.items() if b != "da") * 1.6, 0, 1)
        extra["an_dia_hinh"] = F.tunnel_hide_mask(hm)
    t = terrain_mesh(npz, extra)
    t.data.materials.append(terrain_material())
    land.objects.link(t)
    sky_and_sun(scene)

    hc = bpy.data.collections.new("CongTrinh")
    scene.collection.children.link(hc)
    for h in houses:
        with bpy.data.libraries.load(str(caches[h.slug]), link=True, relative=True) as (src, dst):
            dst.collections = [h.slug]
        coll = dst.collections[0]
        inst = bpy.data.objects.new(f"HOUSE_{h.code}_{h.slug}", None)
        inst.instance_type = "COLLECTION"
        inst.instance_collection = coll
        inst.location = (h.x, h.y, h.base_z)
        inst.rotation_euler = (0, 0, math.radians(h.rot_deg))
        inst["akun_code"] = h.code
        inst["akun_kind"] = h.kind
        hc.objects.link(inst)

    # 4 camera toàn cảnh (phương vị vị trí camera, đo từ bắc theo chiều kim đồng hồ)
    for name, bearing in (("CAM_OV_NAM", 200), ("CAM_OV_DONG", 110), ("CAM_OV_BAC", 20), ("CAM_OV_TAY", 290)):
        c = camera(name, 30.0)
        b = math.radians(bearing)
        aim(c, (math.sin(b) * 1750, math.cos(b) * 1750, 1250), (0, 0, 40))
    scene.camera = bpy.data.objects["CAM_OV_NAM"]
    qa = {"houses": len(houses)}
    if detail:
        qa.update(build_detail(scene, hm, houses, villages, t))
    if flycam_json and flycam_json.is_file():
        flycam(scene, json.loads(flycam_json.read_text(encoding="utf-8")))
    if ham_json and ham_json.is_file():
        flycam(scene, json.loads(ham_json.read_text(encoding="utf-8")), "CAM_FLY_HAM")
    if detail:
        WD.apply_time(scene, time_name)
    qa["time"] = time_name
    bpy.ops.wm.save_as_mainfile(filepath=str(WORLD_BLEND), relative_remap=True)
    (L.WORLD_DIR / "data" / "detail_qa.json").write_text(json.dumps(qa, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"[WORLD_OK] {WORLD_BLEND} houses={len(houses)} qa={json.dumps(qa, ensure_ascii=False)}")


def build_detail(scene, hm, houses, villages, terrain) -> dict:
    """Giai đoạn 2: phủ chi tiết, trả về số đếm QA (đếm instance thật sau khi GN tính)."""
    root = bpy.data.collections.new("PhuChiTiet")
    scene.collection.children.link(root)
    libs = WD.build_flora_library()
    veg = WD.add_vegetation(terrain, libs, root)
    WD.build_water(hm, root)
    WD.build_waterfalls(hm, libs, root)
    WD.build_clouds(root)
    kits = WD.build_village_kit()
    n_homes = WD.build_villages(hm, villages, kits, root)
    bridges = F.bridge_specs(hm)
    WD.build_bridges(hm, bridges, root)
    lamps = [l for v in villages for l in v["lamps"]] + F.bridge_lamps(bridges)
    WD.build_lamps(hm, lamps, root)
    WD.build_tunnel(hm, root)
    dg = bpy.context.evaluated_depsgraph_get()
    inst = {b: 0 for b in veg}
    for di in dg.object_instances:
        if di.is_instance and di.parent and di.parent.original.name.startswith("VEG_"):
            inst[di.parent.original.name[4:]] += 1
    return {"vegetation_instances": inst, "villages": len(villages), "village_houses": n_homes, "towers": sum(1 for v in villages if v["tower"]),
            "bridges": len(bridges), "lamps": len(lamps), "waterfalls": len(L.WATERFALLS), "pools": len(F.pools()),
            "tunnel_lights": len(bpy.data.collections["Ham_Den"].objects)}


def main():
    a = args()
    houses = L.attach_bounds()
    caches = {h.slug: build_cache(h) for h in houses}
    measure_rims(houses, caches)
    if a.get("only-cache"):
        return
    fc = Path(a.get("flycam", str(L.WORLD_DIR / "flycam" / "eryndor_test.json")))
    ham = Path(a.get("flycam-ham", str(L.WORLD_DIR / "flycam" / "khu9_ham.json")))
    build_world(houses, caches, fc, ham, a.get("time", F.DEFAULT_TIME), detail=not a.get("no-detail"))


if __name__ == "__main__":
    main()
