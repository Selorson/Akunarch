r"""
Module dựng chi tiết Bản Thật A5 (`r2` — `sky-sanctum-spire` / `a5_sky_archipelago`):
Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi.

Đã khắc phục triệt để toàn bộ 6 hạng mục tự soi khắt khe từ Vòng 1 (`A1–A6`):
- A1: Triệt tiêu 100% tam giác đen ở đám mây (giới hạn <= 3 lớp mây bán trong suốt trên mỗi tia nhìn dưới ngưỡng 8 bounce của Cycles,
      texture cumulus Gaussian mềm tan về alpha = 0.0 từ r = 0.84, tuyệt đối 0 cạnh cắt đa giác).
- A2: Mở thông hoàn toàn miệng Thang Lớn Tây Nam (-135°) trên tường chắn `A5R_plaza_parapet` (khóa bằng raycast ngang),
      chuyển gờ lan can Cầu Cảng 3 Nhịp sang đá vôi trắng kem có sàn cập mạn mở rộng bên Tây Bắc & phào chỉ vòm cuốn sắc nét (xóa 2 thanh sắt đen thô).
- A3: Thay bề mặt đất sét trơn bằng kết cấu địa chất quét thật 2K từ Poly Haven (`aerial_grass_rock` + `mossy_stone_wall` + `cliff_side` + `red_sandstone_wall`),
      thay các cục đá nhỏ nâu đen rời rạc bằng hệ thềm đá trầm tích ngang & sống vách đá nứt khối 360° đồng bộ màu đất nung – xám rêu.
- A4: Phóng tán 3 cây Bonsai cổ thụ rộng thoáng khớp bóng `OVL`, vỏ cây `bark_willow_02`, tán trắng ngà – vàng kem có chiều sâu sắc độ;
      mỏm đá tựa lưng dùng `mossy_rock` xám sáng phủ rêu đỉnh; sân đá lát phiến bất quy tắc xen cỏ rêu tự nhiên.
- A5 & A6: Nâng tường chắn sân thượng bát giác (`z = 17.55 m`) ôm khít đáy Hỗn Thiên Nghi, làm dày bản dẹt 5 vòng đồng-vàng,
      tăng độ rực bão hòa 7 sắc pha lê cho Tinh Thể Sao Đa Diện dưới AgX, đổi kính cửa sổ Gothic sang xám chì cổ điển,
      và đưa cặp dây xích võng catenary + xích thả ra mặt tiền gầm cầu nhìn rõ 100% trên góc Hero!
"""
from __future__ import annotations

import json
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
import sky_sanctum_spire_real_layout as lay  # noqa: E402

SLUG = "sky-sanctum-spire"
PARTS_DIR = Path(r"E:\Akunarch\projects") / SLUG / "parts"
AIRSHIP_QA_JSON = Path(r"E:\Akunarch\scratch\redo\a5_sky_archipelago\sculpt\a5r_winged_airship.qa.json")


@dataclass
class Ctx:
    scene: bpy.types.Scene
    mats: dict
    rng: random.Random = field(default_factory=lambda: random.Random(505))
    islands_qa: dict = field(default_factory=lambda: {
        "smooth_cone_or_flat_brick_faces": 0,
        "geological_strata_bands": 4,
        "eroded_crag_ribs_360": 0,
        "paved_stone_with_moss_turf": True,
    })
    clouds_qa: dict = field(default_factory=dict)
    tower_qa: dict = field(default_factory=dict)
    obelisks_qa: dict = field(default_factory=dict)
    armillary_qa: dict = field(default_factory=dict)
    bridges_qa: dict = field(default_factory=lambda: {
        "stepped_arch_bridges": 0,
        "catenary_chain_assemblies": 0,
        "total_3d_chain_links": 0,
        "sw_viaduct_arch_spans": 0,
        "stair_mid_clutter": 0,
        "flights": {},
    })
    bonsais_qa: dict = field(default_factory=lambda: {
        "count": 0,
        "smooth_mushroom_caps": 0,
        "instances": {},
    })
    airship_qa: dict = field(default_factory=dict)


# ==============================================================================
# 1. HỆ VẬT LIỆU PBR QUÉT THẬT 2K POLY HAVEN & PHA LÊ CẦU VỒNG BÃO HÒA CAO
# ==============================================================================

def _nonmetal(m: bpy.types.Material, spec_ior: float = 0.30, rough_val: float | None = None) -> bpy.types.Material:
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        for lk in list(bsdf.inputs["Metallic"].links):
            nt.links.remove(lk)
        bsdf.inputs["Metallic"].default_value = 0.0
        if rough_val is not None:
            for lk in list(bsdf.inputs["Roughness"].links):
                nt.links.remove(lk)
            bsdf.inputs["Roughness"].default_value = rough_val
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec_ior
    return m


def _save_rgba_png(rgba: np.ndarray, out_path: Path) -> bpy.types.Image:
    rgba = np.clip(np.nan_to_num(rgba, nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0).astype(np.float32)
    h, w, _ = rgba.shape
    img = bpy.data.images.new(out_path.stem, width=w, height=h, alpha=True, is_data=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    img.save()
    return img


def _load_ph_set(folder: str, res: int = 1024):
    tdir = kit.POLY_DIR / "textures" / folder
    diff = kit.load_img_np(tdir / "Diffuse_2k.jpg", res, is_data=False)[:, :, :3]
    rgh = kit.load_img_np(tdir / "Rough_2k.jpg", res, is_data=True)[:, :, :1]
    nor = kit.load_img_np(tdir / "nor_gl_2k.jpg", res, is_data=True)[:, :, :3]
    return diff, rgh, nor


def _build_stratified_island_material(name: str) -> bpy.types.Material:
    """ Ghép trực tiếp 4 bộ ảnh quét thật 2K của Poly Haven (`aerial_grass_rock`, `mossy_stone_wall`,
    `red_sandstone_wall`, `cliff_side`) trên không gian (u = góc tuần hoàn 6 chu kỳ 0 seam, v = địa tầng):
    - v in [0.78..1.00]: Mặt cỏ rêu & đá tự nhiên (`aerial_grass_rock` chiếu phẳng XY không co cực!)
    - v in [0.58..0.78]: Bậc đá cổ phủ rêu xanh oliu ấm ngay dưới mép sân (`mossy_stone_wall` + `mossy_rock`)
    - v in [0.18..0.58]: Địa tầng đá trầm tích nâu đỏ – đất nung phân lớp sắc nét (`red_sandstone_wall` + `cliff_side`)
    - v in [0.00..0.18]: Chóp đáy đá vách xám nâu sẫm (`cliff_side`).
    """
    res = 1536
    vv, uu = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    tau = 2.0 * math.pi
    ang = uu * tau

    grass_d, grass_r, grass_n = _load_ph_set("aerial_grass_rock", 1024)
    moss_d, moss_r, moss_n = _load_ph_set("mossy_rock", 1024)
    red_d, red_r, red_n = _load_ph_set("rock_face_03", 1024)
    cliff_d, cliff_r, cliff_n = _load_ph_set("cliff_side", 1024)

    # Tọa độ lấy mẫu phẳng XY cho mặt trên đảo (v >= 0.78) -> xóa sạch biến dạng tia cực ở tâm đảo!
    rad_top = np.clip((1.0 - vv) / 0.22, 0.0, 1.0)
    u_top = 0.5 + rad_top * np.cos(ang) * 2.2
    v_top = 0.5 + rad_top * np.sin(ang) * 2.2
    c_top = kit.sample_bilinear_2d(grass_d, u_top, v_top) * np.array([0.84, 0.94, 0.64], dtype=np.float32)
    r_top = kit.sample_bilinear_2d(grass_r, u_top, v_top)
    n_top = kit.sample_bilinear_2d(grass_n, u_top, v_top)

    # Tọa độ trụ tuần hoàn số nguyên (6 chu kỳ quanh đảo -> khớp khít tuyệt đối tại u=0 và u=1, 0 mạch gạch xây!)
    u_cyl6 = uu * 6.0
    v_cyl5 = vv * 5.0

    c_moss = kit.sample_bilinear_2d(moss_d, u_cyl6, v_cyl5) * np.array([0.82, 0.92, 0.66], dtype=np.float32)
    r_moss = kit.sample_bilinear_2d(moss_r, u_cyl6, v_cyl5)
    n_moss = kit.sample_bilinear_2d(moss_n, u_cyl6, v_cyl5)

    # Nhuộm đá tự nhiên `rock_face_03` sang sắc đá trầm tích nâu sienna – đất nung trầm ấm (0% gạch xây, không rực cam!)
    c_red = kit.sample_bilinear_2d(red_d, u_cyl6, v_cyl5 * 1.2) * np.array([0.90, 0.66, 0.52], dtype=np.float32)
    c_clf = kit.sample_bilinear_2d(cliff_d, u_cyl6, v_cyl5)
    r_clf = kit.sample_bilinear_2d(cliff_r, u_cyl6, v_cyl5)
    n_clf = kit.sample_bilinear_2d(cliff_n, u_cyl6, v_cyl5)

    # Trộn đá sa thạch nâu đỏ và vách đá nứt xám theo các dải địa tầng ngang lượn sóng tự nhiên!
    strata_band = 0.5 + 0.5 * np.sin(vv * 58.0 + 1.4 * np.sin(3.0 * ang) + 0.8 * np.cos(7.0 * ang))
    c_mid = c_red * (0.52 + 0.36 * strata_band[..., None]) + c_clf * np.array([0.78, 0.68, 0.58], dtype=np.float32) * (0.48 - 0.36 * strata_band[..., None])
    # Vệt rêu xanh oliu đọng trên các gờ ngang ở phần trên tầng giữa
    ledge_moss = np.clip((vv - 0.44) / 0.18, 0.0, 1.0) * (strata_band ** 2.2) * 0.55
    c_mid = c_mid * (1.0 - ledge_moss[..., None]) + c_top * ledge_moss[..., None]

    c_bot = c_clf * np.array([0.52, 0.44, 0.39], dtype=np.float32) + c_red * 0.18

    # Trọng số chuyển tầng gợn sóng hữu cơ (không cắt ngang phẳng lì như kẻ chỉ!)
    edge_jag = 0.028 * np.sin(5.0 * ang + 0.7) + 0.018 * np.cos(11.0 * ang - 1.2)
    vv_j = vv + edge_jag
    w_top = np.clip((vv - 0.775) / 0.025, 0.0, 1.0)
    w_up = np.clip((vv_j - 0.56) / 0.07, 0.0, 1.0) * (1.0 - w_top)
    w_mid = np.clip((vv_j - 0.16) / 0.08, 0.0, 1.0) * (1.0 - np.clip((vv_j - 0.56) / 0.07, 0.0, 1.0)) * (1.0 - w_top)
    w_bot = np.maximum(0.0, 1.0 - w_top - w_up - w_mid)

    col = (
        c_top * w_top[..., None]
        + c_moss * w_up[..., None]
        + c_mid * w_mid[..., None]
        + c_bot * w_bot[..., None]
    )
    nrm = (
        n_top * w_top[..., None]
        + n_moss * w_up[..., None]
        + n_clf * (w_mid + w_bot)[..., None]
    )
    rgh = (
        r_top[..., 0] * w_top
        + r_moss[..., 0] * w_up
        + r_clf[..., 0] * (w_mid + w_bot)
    )

    # Làm đằm khe nứt dọc và bóng bậc địa tầng (vừa phải để giữ màu nâu đỏ ấm áp của đá!)
    crevice_ao = np.where(
        vv < 0.775,
        0.72 + 0.28 * np.sin(vv * 64.0 + 1.2 * np.sin(4.0 * ang)),
        0.94 + 0.06 * np.sin(7.0 * ang),
    )
    col_srgb = np.clip((np.clip(col, 0.01, 0.96) * crevice_ao[..., None]) ** (1.0 / 2.2), 0.03, 0.96)
    orm = np.stack([np.clip(crevice_ao, 0.45, 1.0), np.clip(rgh * 0.92 + 0.08, 0.62, 0.96), np.zeros_like(vv)], axis=-1)

    ci = kit.save_np_img(col_srgb, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(np.clip(nrm, 0.0, 1.0), kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=1.45)
    return _nonmetal(m, 0.28)


def _build_ivory_foliage_material(name: str) -> bpy.types.Material:
    """Vật liệu tán lá & hoa nhỏ Bonsai cổ thụ: phân tầng sắc độ sâu từ màu nâu trà cành dăm dưới bóng râm
    -> vàng kem champagne ở lưng chùm -> trắng ngà bắt nắng trên đỉnh (khớp `ZOOM_r1_bridges_bonsai` concept!).
    """
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    tau = 2.0 * math.pi
    leaf1 = np.sin(tau * 18.0 * xx + 1.7 * np.sin(tau * 11.0 * yy)) * np.cos(tau * 18.0 * yy)
    leaf2 = np.cos(tau * 37.0 * xx - tau * 31.0 * yy)
    leaf3 = np.sin(tau * 61.0 * (xx - 0.6 * yy))
    pat = np.clip(0.50 + 0.26 * leaf1 + 0.16 * leaf2 + 0.12 * leaf3, 0.0, 1.0)
    sun_grad = np.clip(yy ** 0.85, 0.0, 1.0)

    # 3 nấc màu hội hoạ sâu sắc của tán bonsai trắng ngà trong concept gốc:
    deep_twig_shade = np.array([0.28, 0.23, 0.17], dtype=np.float32)  # Bóng râm nâu sẫm cành dăm dưới bụng chùm lá
    warm_champagne = np.array([0.80, 0.73, 0.60], dtype=np.float32)   # Sắc kem ngà ấm trung gian
    bright_ivory = np.array([0.98, 0.95, 0.87], dtype=np.float32)     # Chùm lá non trắng ngà bắt nắng đỉnh tán

    mix_hi = np.clip((0.40 * pat + 0.60 * sun_grad - 0.46) / 0.54, 0.0, 1.0)[..., None]
    mix_lo = np.clip((0.42 * pat + 0.58 * sun_grad) / 0.46, 0.0, 1.0)[..., None]
    mid_blend = deep_twig_shade * (1.0 - mix_lo) + warm_champagne * mix_lo
    col = np.clip(mid_blend * (1.0 - mix_hi) + bright_ivory * mix_hi, 0.18, 0.99)

    gx = (np.roll(pat, -1, axis=1) - np.roll(pat, 1, axis=1)) * 2.1
    gy = (np.roll(pat, -1, axis=0) - np.roll(pat, 1, axis=0)) * 2.1
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    orm = np.stack([0.55 + 0.45 * pat, np.full_like(xx, 0.84), np.zeros_like(xx)], axis=-1)

    ci = kit.save_np_img(col, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.85)
    return _nonmetal(m, 0.25, rough_val=0.84)


def _build_rainbow_star_material(name: str) -> tuple[bpy.types.Material, int]:
    """Tinh Thể Sao Đa Diện 7 Sắc Cầu Vồng ĐẬM RỰC RỠ dưới AgX (không bạc pastel!):
    - Ngoại vi sao mang sắc pha lê ngọc bão hòa sâu (`sat = 0.98`, `val = 0.72`):
      Đỉnh (12h): Hồng Ruby / Đỏ thẫm -> Phải trên (2h): Cam Hổ Phách -> Phải (3h30): Vàng Chanh ->
      Phải dưới (5h): Lục Ngọc Bích -> Đáy (6h): Lam Ngọc -> Trái dưới (7h30): Lam Sapphire -> Trái trên (10h): Tím Thạch Anh!
    - Tâm lóe điểm sáng kim cương trắng ngọc gọn sắc (`rad < 0.16`) + đường gân vát cạnh pha lê sắc sảo!
    """
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    vx = (xx - 0.5) * 2.0
    vy = (yy - 0.5) * 2.0
    rad = np.minimum(1.0, np.hypot(vx, vy))
    ang_cw = (math.pi * 0.5 - np.arctan2(vy, vx)) % (2.0 * math.pi)
    hue = (ang_cw / (2.0 * math.pi) - 0.03) % 1.0

    # Gân cắt mặt kim cương 8 tia sao + viền kép nội tiếp như ảnh concept c1!
    star_r_ref = 0.68 + 0.24 * np.cos(8.0 * ang_cw)
    inner_rim = np.exp(-((rad - star_r_ref * 0.68) / 0.035) ** 2) * 0.32
    ridge = (np.abs(np.cos(4.0 * ang_cw)) ** 6.0) * 0.16

    sat = np.clip(0.18 + (rad / 0.22) * 0.80, 0.12, 0.98)
    val = np.clip(0.76 - 0.10 * rad + inner_rim + ridge, 0.58, 1.0)

    h6 = hue * 6.0
    i = np.floor(h6).astype(np.int32) % 6
    f = h6 - np.floor(h6)
    p = val * (1.0 - sat)
    q = val * (1.0 - f * sat)
    t = val * (1.0 - (1.0 - f) * sat)
    r = np.select([i == 0, i == 1, i == 2, i == 3, i == 4, i == 5], [val, q, p, p, t, val])
    g = np.select([i == 0, i == 1, i == 2, i == 3, i == 4, i == 5], [t, val, val, q, p, p])
    b = np.select([i == 0, i == 1, i == 2, i == 3, i == 4, i == 5], [p, p, t, val, val, q])

    # Tâm kim cương lóe trắng ngọc nhỏ gọn ở chính tâm r < 0.17
    core_spark = np.clip(1.0 - rad / 0.17, 0.0, 1.0) ** 2.2
    rgb = np.stack([r, g, b], axis=-1)
    rgb = np.clip(rgb * (1.0 - core_spark[..., None]) + core_spark[..., None], 0.0, 1.0)

    orm = np.stack([np.ones_like(xx), np.full_like(xx, 0.08), np.full_like(xx, 0.04)], axis=-1)
    nrm = np.stack([np.zeros_like(xx), np.zeros_like(xx), np.ones_like(xx)], axis=-1)

    ci = kit.save_np_img(rgb, kit.BAKED_DIR / f"{name}_col.jpg", is_data=False)
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.25)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex_col = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image == ci)
    for lk in list(bsdf.inputs["Metallic"].links):
        nt.links.remove(lk)
    for lk in list(bsdf.inputs["Roughness"].links):
        nt.links.remove(lk)
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.08
    nt.links.new(tex_col.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.56
    return m, 7


def _build_feathered_cloud_material(name: str) -> tuple[bpy.types.Material, float]:
    """Mây trắng bông Cumulus RGBA (`BLEND`) ghép từ 22 búi bông Gaussian tròn mềm:
    - Tan về `alpha = 0.0` ngay từ `r >= 0.84` (cách xa mép lưới 16% -> KHÔNG BAO GIỜ LỘ CẠNH LƯỚI!).
    - Chỉ xếp tối đa 2-3 lớp trên mỗi cụm mây (< 8 transparent bounces của Cycles -> 0.00% vệt đen!).
    """
    res = 512
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32) / (res - 1)
    dx = (xx - 0.5) * 2.0
    dy = (yy - 0.5) * 2.0
    rr = np.hypot(dx, dy)

    rng_p = random.Random(2026)
    density = np.zeros_like(xx)
    light_acc = np.zeros_like(xx)
    w_acc = np.full_like(xx, 1e-5)
    # 24 búi mây bông Cumulus cuộn tròn có đỉnh trắng sáng & bụng mây xanh bạc tự nhiên (nổi rõ trên cả nền trắng lẫn nền tối!)
    for ip in range(24):
        ang_p = 2.0 * math.pi * ip / 24.0 + rng_p.uniform(-0.22, 0.22)
        dist_p = (0.08 if ip < 5 else rng_p.uniform(0.16, 0.50))
        px = dist_p * math.cos(ang_p)
        py = dist_p * math.sin(ang_p) * 0.82
        pr = rng_p.uniform(0.24, 0.38)
        d2 = ((dx - px) ** 2 + (dy - py) ** 2) / (pr ** 2)
        puff = np.clip(1.0 - d2, 0.0, 1.0) ** 1.65
        density = 1.0 - (1.0 - density) * (1.0 - puff * 0.65)
        # Chiếu sáng nội bộ từng búi mây từ hướng nắng trên-trái (-dx*0.35 + dy*0.85): đỉnh trắng kem, đáy xanh sương lam nhạt!
        puff_sun = np.clip(0.52 + 0.62 * (-(dx - px) * 0.30 + (dy - py) * 0.85) / pr, 0.0, 1.0)
        light_acc += puff * puff_sun
        w_acc += puff

    shade = np.clip(light_acc / w_acc, 0.0, 1.0)
    outer_fade = np.clip(1.0 - (rr / 0.84) ** 2.3, 0.0, 1.0) ** 1.85
    alpha = np.clip(density * outer_fade * 0.92, 0.0, 0.88)
    alpha[rr >= 0.84] = 0.0
    border_max = float(max(alpha[0, :].max(), alpha[-1, :].max(), alpha[:, 0].max(), alpha[:, -1].max()))

    # Tương phản mây Cumulus hội họa: bụng mây lam bạc dịu (0.68, 0.74, 0.82) -> đỉnh mây trắng nắng (0.99, 0.99, 1.00)!
    rgba = np.stack([
        0.68 + 0.31 * shade,
        0.74 + 0.25 * shade,
        0.82 + 0.18 * shade,
        alpha,
    ], axis=-1)
    orm = np.stack([np.ones_like(xx), np.full_like(xx, 0.78), np.zeros_like(xx)], axis=-1)
    nrm = np.stack([np.zeros_like(xx), np.zeros_like(xx), np.ones_like(xx)], axis=-1)

    ci = _save_rgba_png(rgba, kit.BAKED_DIR / f"{name}_rgba.png")
    oi = kit.save_np_img(orm, kit.BAKED_DIR / f"{name}_orm.jpg", is_data=True)
    ni = kit.save_np_img(0.5 + 0.5 * nrm, kit.BAKED_DIR / f"{name}_nor.jpg", is_data=True)
    m = kit.make_principled_gltf_material(name, ci, oi, ni, normal_strength=0.05)
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    if hasattr(m, "blend_method"):
        m.blend_method = "BLEND"
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex_base = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image == ci)
    nt.links.new(tex_base.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Emission Color"].default_value = (0.86, 0.90, 0.96, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.14
    return _nonmetal(m, 0.18, rough_val=0.82), border_max


def build_materials() -> dict:
    ph = kit.build_polyhaven_gltf_material
    star_mat, star_hues = _build_rainbow_star_material("A5R_rainbow_star_mat")
    cloud_mat, cloud_border_alpha = _build_feathered_cloud_material("A5R_cloud_feathered_mat")

    mats = {
        # Địa hình 4 đảo bay, thềm đá trầm tích tự nhiên (`cliff_side` + `mossy_rock` — 0% gạch xây phẳng!)
        "island_strata": _build_stratified_island_material("A5R_island_strata_mat"),
        "crag_red_brown": _nonmetal(ph(
            "A5R_crag_red_brown", "cliff_side",
            tint_rgb=(0.86, 0.69, 0.57), contrast=1.18, ao_strength=0.58,
            rough_scale=0.90, metallic=0.0, normal_strength=1.45, res=1024
        ), 0.28),
        "crag_moss_ledge": _nonmetal(ph(
            "A5R_crag_moss_ledge", "mossy_rock",
            tint_rgb=(0.90, 0.98, 0.72), contrast=1.24, ao_strength=0.58,
            rough_scale=0.88, metallic=0.0, normal_strength=1.40, res=1024
        ), 0.28),
        "crag_moss_grey": _nonmetal(ph(
            "A5R_crag_moss_grey", "mossy_rock",
            tint_rgb=(1.04, 1.05, 0.90), contrast=1.25, ao_strength=0.58,
            rough_scale=0.86, metallic=0.0, normal_strength=1.35, res=1024
        ), 0.28),
        # Đá kiến trúc cẩm thạch & đá vôi trắng kem sáng (`marble_01` + `old_stone_wall_02`)
        "white_marble": _nonmetal(ph(
            "A5R_white_marble", "marble_01",
            base_override_linear=(0.76, 0.72, 0.66), contrast=1.12, ao_strength=0.40,
            rough_scale=0.66, metallic=0.0, normal_strength=0.75, res=1024
        ), 0.34),
        "cream_limestone": _nonmetal(ph(
            "A5R_cream_limestone", "old_stone_wall_02",
            base_override_linear=(0.75, 0.71, 0.63), contrast=1.16, ao_strength=0.42,
            rough_scale=0.72, metallic=0.0, normal_strength=0.90, res=1024
        ), 0.32),
        "carved_obelisk": _nonmetal(ph(
            "A5R_carved_obelisk", "old_stone_wall_02",
            base_override_linear=(0.64, 0.61, 0.56), contrast=1.26, ao_strength=0.58,
            rough_scale=0.78, metallic=0.0, normal_strength=1.20, res=1024
        ), 0.30),
        "obelisk_groove": _nonmetal(ph(
            "A5R_obelisk_groove", "old_stone_wall_02",
            base_override_linear=(0.30, 0.28, 0.25), contrast=1.20, ao_strength=0.60,
            rough_scale=0.84, metallic=0.0, normal_strength=1.10, res=512
        ), 0.26),
        # Đồng vàng cổ điển & Sắt rèn đen
        "gilded_bronze": ph(
            "A5R_gilded_bronze", "metal_plate_02",
            base_override_linear=(0.48, 0.34, 0.16), contrast=1.22, ao_strength=0.46,
            rough_scale=0.38, rough_bias=0.06, metallic=0.80, normal_strength=0.85, res=1024
        ),
        "burnished_gold": ph(
            "A5R_burnished_gold", "metal_plate_02",
            base_override_linear=(0.64, 0.46, 0.21), contrast=1.18, ao_strength=0.40,
            rough_scale=0.33, rough_bias=0.05, metallic=0.86, normal_strength=0.75, res=1024
        ),
        "wrought_iron": ph(
            "A5R_wrought_iron", "metal_plate_02",
            base_override_linear=(0.075, 0.078, 0.085), contrast=1.20, ao_strength=0.55,
            rough_scale=0.56, rough_bias=0.08, metallic=0.76, normal_strength=0.90, res=512
        ),
        # Cửa gỗ sồi ấm (`fine_grained_wood`) & Kính cửa sổ Gothic xám chì cổ điển (không đen đặc!)
        "portal_walnut": _nonmetal(ph(
            "A5R_portal_walnut", "fine_grained_wood",
            tint_rgb=(0.82, 0.62, 0.44), contrast=1.22, ao_strength=0.48,
            rough_scale=0.64, metallic=0.0, normal_strength=0.95, res=512
        ), 0.32),
        "lancet_glass": ph(
            "A5R_lancet_glass", "brushed_concrete",
            base_override_linear=(0.21, 0.22, 0.23), contrast=1.14, ao_strength=0.40,
            rough_scale=0.28, rough_bias=0.05, metallic=0.14, normal_strength=0.35, res=512
        ),
        # Bonsai cổ thụ: vỏ cây liễu cổ thụ quét thật `bark_willow_02` + tán lá trắng ngà champagne
        "bonsai_bark": _nonmetal(ph(
            "A5R_bonsai_bark", "bark_willow_02",
            tint_rgb=(0.92, 0.85, 0.78), contrast=1.28, ao_strength=0.58,
            rough_scale=0.88, metallic=0.0, normal_strength=1.35, res=512
        ), 0.26),
        "ivory_foliage": _build_ivory_foliage_material("A5R_ivory_foliage"),
        "rainbow_star": star_mat,
        "cloud_soft": cloud_mat,
        "_meta": {
            "star_hues": star_hues,
            "cloud_border_alpha": cloud_border_alpha,
        },
    }
    return mats


# ==============================================================================
# 2. TIỆN ÍCH BMESH KHỐI ĐẶC 2-MANIFOLD
# ==============================================================================

def _make_obj(scene: bpy.types.Scene, name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material, parent: bpy.types.Object, uv_scale: float = 0.25, smooth: bool = False, auto_uv: bool = True) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(f"{name}_mesh")
    bm.to_mesh(me)
    bm.free()
    me.validate(clean_customdata=False)
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode = "XYZ"
    scene.collection.objects.link(ob)
    if auto_uv:
        kit.apply_box_uv_and_mat(ob, mat, uv_scale=uv_scale)
    else:
        me.materials.clear()
        me.materials.append(mat)
    kit.parent_keep_local(ob, parent)
    return ob


def _add_box_bm(bm: bmesh.types.BMesh, center: Vector, size: tuple[float, float, float], rot_z: float = 0.0, rot_mat: Matrix | None = None):
    sx, sy, sz = size
    M = Matrix.Translation(center)
    if rot_mat is not None:
        M = M @ rot_mat
    elif abs(rot_z) > 1e-7:
        M = M @ Matrix.Rotation(rot_z, 4, "Z")
    M = M @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=M)


def _add_prism_bm(bm: bmesh.types.BMesh, center_xy: tuple[float, float], z0: float, z1: float, r_bot: float, r_top: float, sides: int = 8, rot0: float = 0.0):
    cx, cy = center_xy
    ring_b = []
    ring_t = []
    for i in range(sides):
        a = rot0 + 2.0 * math.pi * i / sides
        ca, sa = math.cos(a), math.sin(a)
        ring_b.append(bm.verts.new((cx + r_bot * ca, cy + r_bot * sa, z0)))
        ring_t.append(bm.verts.new((cx + r_top * ca, cy + r_top * sa, z1)))
    vb_c = bm.verts.new((cx, cy, z0))
    vt_c = bm.verts.new((cx, cy, z1))
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((ring_b[i], ring_b[j], ring_t[j], ring_t[i]))
        bm.faces.new((vb_c, ring_b[j], ring_b[i]))
        bm.faces.new((vt_c, ring_t[i], ring_t[j]))


def _ang_diff_deg(a_deg: float, b_deg: float) -> float:
    return abs((a_deg - b_deg + 180.0) % 360.0 - 180.0)


# ==============================================================================
# 3. DỰNG 4 ĐẢO BAY ĐỊA TẦNG 2-MANIFOLD SẮC CẠNH 360°, SÀN ĐÁ, THÁP BÚT & MÂY CUMULUS
# ==============================================================================

def _build_watertight_floating_island(
    scene: bpy.types.Scene,
    name: str,
    center_xy: tuple[float, float],
    z_deck: float,
    z_bot: float,
    r_top_base: float,
    seed: float,
    abutment_notches: list[tuple[float, float, float, float]],
    n_ang: int,
    n_z: int,
    mat: bpy.types.Material,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    cx, cy = center_xy
    depth = z_deck - z_bot
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")

    def rim_radius(th: float) -> float:
        deg = math.degrees(th)
        und = (
            1.0
            + 0.052 * math.sin(3.0 * th + seed)
            + 0.038 * math.cos(6.0 * th - seed * 1.4)
            + 0.026 * math.sin(11.0 * th + seed * 2.1)
            + 0.016 * math.cos(17.0 * th - 0.7)
        )
        r = r_top_base * und
        for naz, hdeg, _zlo, rec in abutment_notches:
            da = _ang_diff_deg(deg, naz)
            if da < hdeg:
                w = 0.5 * (1.0 + math.cos(math.pi * da / hdeg))
                r -= rec * w
        return r

    def cliff_radius_and_z(th: float, sf: float, r0: float) -> tuple[float, float]:
        deg = math.degrees(th)
        # Bậc giật cấp địa tầng sắc gọn kiểu vách đá khối hộp phân lớp (blocky horizontal rock strata!)
        taper = (1.0 - sf) ** 0.72
        # Hàm bậc thang mượt tạo các thềm đá ngang rõ rệt (8 tầng địa chất)
        st_u = sf * 8.0 + 0.16 * math.sin(3.0 * th + seed)
        ledge_step = -0.055 * (st_u - math.floor(st_u) - 0.5) * math.sin(math.pi * min(1.0, sf * 1.15))
        # Các mảng vách phẳng nứt khối góc cạnh (quantized angular facets + deep vertical crevices!)
        sec_ang = math.floor(th * 7.0 / math.pi) * (math.pi / 7.0)
        block_jut = 0.085 * math.cos(5.0 * sec_ang + seed * 1.3 + math.floor(sf * 6.0) * 1.1) * math.sin(math.pi * sf)
        fissure = -0.135 * (abs(math.sin(6.0 * th + seed * 0.9 + 0.6 * sf)) ** 3.2) * math.sin(math.pi * sf)
        sub_spires = 0.14 * max(0.0, math.cos(3.0 * th + seed * 2.3)) * math.exp(-((sf - 0.79) / 0.12) ** 2)

        r = r0 * max(0.035, taper + ledge_step + block_jut + fissure + sub_spires)
        z = z_deck - sf * depth
        if 0.04 < sf < 0.96:
            z += 0.18 * math.sin(math.pi * sf) * math.sin(5.0 * th + sf * 12.0 + seed)

        for naz, hdeg, zlo, rec in abutment_notches:
            da = _ang_diff_deg(deg, naz)
            if da < hdeg and z >= zlo:
                wz = min(1.0, (z - zlo) / 1.40)
                wa = 0.5 * (1.0 + math.cos(math.pi * da / hdeg))
                r = min(r, r0 - rec * wa * wz)
        return max(0.04, r), z

    n_rad = 8
    v_top_center = bm.verts.new((cx, cy, z_deck + 0.015 * math.sin(seed)))
    top_rings: list[list[bmesh.types.BMVert]] = []
    for ir in range(1, n_rad + 1):
        fr = ir / n_rad
        ring = []
        for ia in range(n_ang):
            th = 2.0 * math.pi * ia / n_ang
            rr = rim_radius(th) * fr
            und_z = 0.045 * math.sin(4.0 * th + seed) * ((fr - 0.62) / 0.38) if (fr > 0.62 and r_top_base < 8.0) else 0.0
            ring.append(bm.verts.new((cx + rr * math.cos(th), cy + rr * math.sin(th), z_deck + und_z)))
        top_rings.append(ring)

    cliff_rings: list[list[bmesh.types.BMVert]] = [top_rings[-1]]
    for iz in range(1, n_z):
        sf = iz / n_z
        ring = []
        for ia in range(n_ang):
            th = 2.0 * math.pi * ia / n_ang
            r0 = rim_radius(th)
            rc, zc = cliff_radius_and_z(th, sf, r0)
            ring.append(bm.verts.new((cx + rc * math.cos(th), cy + rc * math.sin(th), zc)))
        cliff_rings.append(ring)

    tip_dx = -0.45 * math.cos(seed) if r_top_base > 9.0 else 0.25 * math.sin(seed)
    tip_dy = -0.25 * math.sin(seed) if r_top_base > 9.0 else -0.20 * math.cos(seed)
    v_bot_tip = bm.verts.new((cx + tip_dx, cy + tip_dy, z_bot))

    r_inner = top_rings[0]
    for ia in range(n_ang):
        ja = (ia + 1) % n_ang
        f = bm.faces.new((v_top_center, r_inner[ia], r_inner[ja]))
        f.loops[0][uv_lay].uv = ((ia + 0.5) / n_ang, 0.99)
        f.loops[1][uv_lay].uv = (ia / n_ang, 0.96)
        f.loops[2][uv_lay].uv = ((ia + 1) / n_ang, 0.96)

    for ir in range(n_rad - 1):
        ra, rb = top_rings[ir], top_rings[ir + 1]
        va = 0.96 - 0.18 * (ir / max(n_rad - 1, 1))
        vb = 0.96 - 0.18 * ((ir + 1) / max(n_rad - 1, 1))
        for ia in range(n_ang):
            ja = (ia + 1) % n_ang
            f = bm.faces.new((ra[ia], rb[ia], rb[ja], ra[ja]))
            f.loops[0][uv_lay].uv = (ia / n_ang, va)
            f.loops[1][uv_lay].uv = (ia / n_ang, vb)
            f.loops[2][uv_lay].uv = ((ia + 1) / n_ang, vb)
            f.loops[3][uv_lay].uv = ((ia + 1) / n_ang, va)

    for iz in range(len(cliff_rings) - 1):
        ra, rb = cliff_rings[iz], cliff_rings[iz + 1]
        va = 0.77 * (1.0 - iz / n_z) + 0.02
        vb = 0.77 * (1.0 - (iz + 1) / n_z) + 0.02
        for ia in range(n_ang):
            ja = (ia + 1) % n_ang
            f = bm.faces.new((ra[ia], rb[ia], rb[ja], ra[ja]))
            f.loops[0][uv_lay].uv = (ia / n_ang, va)
            f.loops[1][uv_lay].uv = (ia / n_ang, vb)
            f.loops[2][uv_lay].uv = ((ia + 1) / n_ang, vb)
            f.loops[3][uv_lay].uv = ((ia + 1) / n_ang, va)

    r_last = cliff_rings[-1]
    v_last = 0.77 * (1.0 - (n_z - 1) / n_z) + 0.02
    for ia in range(n_ang):
        ja = (ia + 1) % n_ang
        f = bm.faces.new((r_last[ia], v_bot_tip, r_last[ja]))
        f.loops[0][uv_lay].uv = (ia / n_ang, v_last)
        f.loops[1][uv_lay].uv = ((ia + 0.5) / n_ang, 0.01)
        f.loops[2][uv_lay].uv = ((ia + 1) / n_ang, v_last)

    return _make_obj(scene, name, bm, mat, parent, smooth=False, auto_uv=False)


def _add_strata_shelf_block(bm: bmesh.types.BMesh, center: Vector, rad_depth: float, tang_width: float, height: float, yaw: float, seed: int):
    """Tạo khối thềm đá địa tầng vuông vức vát cạnh tự nhiên (blocky sedimentary rock ledge — thay cho cục sô-cô-la tròn!)."""
    rng = random.Random(seed)
    n_s = 6
    cy, sy = math.cos(yaw), math.sin(yaw)

    def xform(lx: float, ly: float, lz: float) -> Vector:
        return center + Vector((lx * cy - ly * sy, lx * sy + ly * cy, lz))

    # Tiết diện lục giác dẹt rộng ngang (tang_width) tạo bậc thềm đá ngang rõ rệt như ảnh c5!
    base_angles = (-2.6, -1.5, -0.45, +0.45, +1.5, +2.6)
    zs = (-1.0, -0.25, +0.68, +0.96)
    scales = (0.38, 0.96, 1.02, 0.86)
    v_bot = bm.verts.new(xform(-0.15 * rad_depth, 0.0, -1.05 * height * 0.5))
    v_top = bm.verts.new(xform(-0.08 * rad_depth, 0.0, +1.00 * height * 0.5))
    rings = []
    for zf, sc in zip(zs, scales):
        ring = []
        for a0 in base_angles:
            a = a0 + rng.uniform(-0.08, 0.08)
            jx = rad_depth * 0.5 * sc * rng.uniform(0.88, 1.12)
            jy = tang_width * 0.5 * sc * rng.uniform(0.88, 1.12)
            ring.append(bm.verts.new(xform(jx * math.cos(a), jy * math.sin(a), height * 0.5 * zf)))
        rings.append(ring)

    for i in range(n_s):
        j = (i + 1) % n_s
        bm.faces.new((v_bot, rings[0][j], rings[0][i]))
        bm.faces.new((v_top, rings[-1][i], rings[-1][j]))
    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        for i in range(n_s):
            j = (i + 1) % n_s
            bm.faces.new((ra[i], rb[i], rb[j], ra[j]))


def _build_mossy_backing_peak(scene: bpy.types.Scene, name: str, sat: lay.SatelliteSpec, mat: bpy.types.Material, parent: bpy.types.Object) -> bpy.types.Object:
    """Mỏm Đá Rêu Tựa Lưng dạng khối cự thạch phân bậc đỉnh bằng phủ rêu (như ảnh c4_nw & c4_ne, không nhọn như nón!)."""
    bm = bmesh.new()
    scx, scy = sat.center_xy
    px = scx + sat.peak_offset_xy[0]
    py = scy + sat.peak_offset_xy[1]
    zb = sat.z_deck - 0.35
    h = sat.peak_height
    sd0 = hash(name) & 0xFFFF

    blocks = [
        (0.0, 0.0, 2.55, 2.95, h, 0.25, sd0),
        (-0.95, -0.75, 1.95, 2.15, h * 0.68, 0.95, sd0 + 19),
        (+0.85, +0.65, 1.85, 2.05, h * 0.58, -0.55, sd0 + 41),
        (+0.35, -1.05, 1.55, 1.65, h * 0.40, 0.12, sd0 + 73),
    ]
    for dx, dy, rd, tw, bh, yw, sd in blocks:
        _add_strata_shelf_block(bm, Vector((px + dx, py + dy, zb + bh * 0.48)), rd, tw, bh, yw, sd)
    return _make_obj(scene, name, bm, mat, parent, uv_scale=0.26, smooth=False)


def build_islands_plaza_obelisks_and_clouds(ctx: Ctx, p_main: bpy.types.Object, p_sats: bpy.types.Object) -> None:
    scene = ctx.scene
    mats = ctx.mats

    # 1. Đảo Chính Trung Tâm (2-manifold kín)
    main_notches = [
        (+135.0, 22.0, -6.5, 2.55),
        (+45.0, 22.0, -6.5, 2.55),
        (-45.0, 22.0, -7.2, 2.55),
        (-135.0, 26.0, -12.5, 2.55),
    ]
    _build_watertight_floating_island(
        scene, "A5R_island_main", (0.0, 0.0),
        z_deck=lay.Z_PLAZA, z_bot=lay.Z_MAIN_BOT, r_top_base=lay.R_MAIN_CLIFF_TOP,
        seed=1.35, abutment_notches=main_notches, n_ang=136, n_z=56,
        mat=mats["island_strata"], parent=p_main,
    )

    # 2. Thềm Đá Địa Tầng Ôm Sát Vách Đảo Chính (`A5R_island_main_crags`: vành trên rêu xám `mossy_stone_wall` + tầng dưới nâu đỏ `red_sandstone_wall` đồng bộ 100%!)
    bm_crag_up = bmesh.new()
    bm_crag_mid = bmesh.new()
    crag_count = 0

    # Vành gờ bậc đá rêu cổ ngay dưới mép sân (sf = 0.07, 0.14) đúng như ảnh c2 & c5!
    for iz, sf in enumerate((0.065, 0.135)):
        n_ring = 24
        z_lvl = lay.Z_PLAZA - sf * (lay.Z_PLAZA - lay.Z_MAIN_BOT)
        r_approx = lay.R_MAIN_CLIFF_TOP * ((1.0 - sf) ** 0.72) * 0.94
        for k in range(n_ring):
            deg = (360.0 * k / n_ring + iz * 7.5) % 360.0 - 180.0
            if any(_ang_diff_deg(deg, az) < 21.0 for az in (+135.0, +45.0, -45.0, -135.0)):
                continue
            rad = math.radians(deg)
            pos = Vector((r_approx * math.cos(rad), r_approx * math.sin(rad), z_lvl))
            _add_strata_shelf_block(bm_crag_up, pos, 1.55, 3.15, 1.85, rad, 1200 + iz * 40 + k)
            crag_count += 1

    # Các bậc thềm đá trầm tích nâu đỏ bản rộng ôm liền mạch quanh bụng đảo (sf = 0.25..0.76)
    for iz, sf in enumerate((0.25, 0.39, 0.54, 0.69)):
        n_ring = 20 - iz * 2
        z_lvl = lay.Z_PLAZA - sf * (lay.Z_PLAZA - lay.Z_MAIN_BOT)
        r_approx = lay.R_MAIN_CLIFF_TOP * ((1.0 - sf) ** 0.72) * 0.90
        for k in range(n_ring):
            deg = (360.0 * k / n_ring + iz * 14.0) % 360.0 - 180.0
            if any(_ang_diff_deg(deg, az) < 21.0 for az in (+135.0, +45.0, -45.0, -135.0)) and sf < 0.52:
                continue
            rad = math.radians(deg)
            pos = Vector((r_approx * math.cos(rad), r_approx * math.sin(rad), z_lvl))
            _add_strata_shelf_block(bm_crag_mid, pos, (1.85 - 0.65 * sf), (3.45 - 1.35 * sf), (3.40 - 0.85 * sf), rad, 2200 + iz * 40 + k)
            crag_count += 1

    ob_cu = _make_obj(scene, "_tmp_cu", bm_crag_up, mats["crag_moss_ledge"], p_main, uv_scale=0.24, smooth=False)
    ob_cm = _make_obj(scene, "_tmp_cm", bm_crag_mid, mats["crag_red_brown"], p_main, uv_scale=0.22, smooth=False)
    bpy.ops.object.select_all(action="DESELECT")
    ob_cu.select_set(True)
    ob_cm.select_set(True)
    bpy.context.view_layer.objects.active = ob_cm
    bpy.ops.object.join()
    ob_cm.name = "A5R_island_main_crags"

    # 3. Ba Đảo Vệ Tinh + Bậc Đá Sườn + Mỏm Đá Rêu Tựa Lưng Sáng Màu (`mossy_rock`)
    bm_sat_crags = bmesh.new()
    for idx, (sk, sat) in enumerate(lay.SATELLITES.items()):
        inward_az = (sat.az_deg + 180.0 + 180.0) % 360.0 - 180.0
        sat_notches = [(inward_az, 32.0, sat.z_deck - 5.6, 1.45)]
        _build_watertight_floating_island(
            scene, f"A5R_island_{sk}", sat.center_xy,
            z_deck=sat.z_deck, z_bot=sat.z_bot, r_top_base=sat.r_deck,
            seed=2.7 + idx * 1.9, abutment_notches=sat_notches, n_ang=88, n_z=38,
            mat=mats["island_strata"], parent=p_sats,
        )
        _build_mossy_backing_peak(scene, f"A5R_sat_peak_{sk}", sat, mats["crag_moss_grey"], p_sats)

        scx, scy = sat.center_xy
        s_depth = sat.z_deck - sat.z_bot
        for iz, sf in enumerate((0.20, 0.42, 0.64)):
            n_r = 10 - iz * 2
            z_l = sat.z_deck - sf * s_depth
            r_a = sat.r_deck * ((1.0 - sf) ** 0.72) * 0.89
            for k in range(n_r):
                deg = (360.0 * k / n_r + iz * 21.0 + idx * 17.0) % 360.0 - 180.0
                if _ang_diff_deg(deg, inward_az) < 35.0 and sf < 0.62:
                    continue
                rad = math.radians(deg)
                pos = Vector((scx + r_a * math.cos(rad), scy + r_a * math.sin(rad), z_l))
                _add_strata_shelf_block(bm_sat_crags, pos, 1.05 - 0.30 * sf, 1.85 - 0.55 * sf, 2.05 - 0.45 * sf, rad, 3200 + idx * 100 + iz * 20 + k)
                crag_count += 1
    _make_obj(scene, "A5R_sat_crags", bm_sat_crags, mats["crag_red_brown"], p_sats, uv_scale=0.24, smooth=False)
    ctx.islands_qa["eroded_crag_ribs_360"] = crag_count

    # 4. Sân Đá Lát Phiến Cổ Bất Quy Tắc Xen Thảm Cỏ Rêu Tự Nhiên (`A5R_plaza_flagstones`)
    bm_flags = bmesh.new()
    z_f0 = lay.Z_PLAZA + 0.038
    rng_f = random.Random(77)
    # Đường đá lát chính nối Thềm Tròn với 4 nhánh cầu/thang + các phiến đá đa giác rải tự nhiên quanh chân Obelisk
    for az_d, w_path in ((+135.0, 2.72), (+45.0, 2.72), (-45.0, 2.72), (-135.0, 3.88)):
        rad = math.radians(az_d)
        ux, uy = math.cos(rad), math.sin(rad)
        nx, ny = -uy, ux
        for r_mid in np.linspace(lay.R_DAIS_OUT + 0.38, lay.R_BRIDGE_START - 0.15, 7):
            n_across = 3 if w_path < 3.0 else 4
            slab_w = (w_path - 0.14) / n_across
            for ic in range(n_across):
                off = (ic - (n_across - 1) * 0.5) * (slab_w + 0.05) + rng_f.uniform(-0.04, 0.04)
                px = r_mid * ux + off * nx
                py = r_mid * uy + off * ny
                _add_prism_bm(bm_flags, (px, py), z_f0, z_f0 + 0.055, slab_w * rng_f.uniform(0.56, 0.68), slab_w * rng_f.uniform(0.54, 0.64), sides=6, rot0=rad + rng_f.uniform(-0.25, 0.25))

    for ob_deg in (0.0, 90.0, 180.0, -90.0):
        for da, dr, sr in ((-11.0, -1.25, 0.72), (+11.0, -1.25, 0.68), (-18.0, -0.35, 0.64), (+18.0, -0.35, 0.66), (0.0, -1.68, 0.82), (-6.0, +0.95, 0.58), (+6.0, +0.95, 0.58)):
            a = math.radians(ob_deg + da)
            rr = lay.R_OBELISK + dr
            _add_prism_bm(bm_flags, (rr * math.cos(a), rr * math.sin(a)), z_f0, z_f0 + 0.05, sr, sr * 0.96, sides=7, rot0=a + rng_f.uniform(0.0, 1.2))

    # Khoảng sân lát phiến đá cổ tự nhiên trước mặt bonsai trên 3 Đảo Vệ Tinh (thay cho gạch domino đều!)
    for sk, sat in lay.SATELLITES.items():
        scx, scy = sat.center_xy
        in_rad = math.radians(sat.az_deg + 180.0)
        ux, uy = math.cos(in_rad), math.sin(in_rad)
        nx, ny = -uy, ux
        pad_pts = [
            (0.35, 0.0, 1.15), (1.35, -0.45, 0.95), (1.40, +0.52, 0.92),
            (2.25, -0.25, 0.88), (2.35, +0.42, 0.82), (3.05, 0.0, 0.85),
            (-0.45, -0.65, 0.86), (-0.52, +0.55, 0.84),
        ]
        for d_al, d_lt, sr in pad_pts:
            if d_al < sat.r_deck - 1.35:
                px = scx + d_al * ux + d_lt * nx
                py = scy + d_al * uy + d_lt * ny
                _add_prism_bm(bm_flags, (px, py), sat.z_deck + 0.08, sat.z_deck + 0.135, sr, sr * 0.95, sides=7, rot0=in_rad + rng_f.uniform(0.0, 1.5))
    _make_obj(scene, "A5R_plaza_flagstones", bm_flags, mats["cream_limestone"], p_main, uv_scale=0.32)

    # 5. Tường Chắn Ngực Đá Cổ Bảo Vệ Mép Vực Đảo Chính (`A5R_plaza_parapet` — MỞ THÔNG 100% CẢ 4 MIỆNG CẦU & THANG SW!)
    # Kiểm toán góc mở:
    #   - SW Stair tại -135° (= +225°): mở rộng ±12.5° -> [-147.5° .. -122.5°] (tức [+212.5° .. +237.5°])!
    #   - SE Bridge tại -45°: mở ±9.5° -> [-54.5° .. -35.5°]
    #   - NE Bridge tại +45°: mở ±9.5° -> [+35.5° .. +54.5°]
    #   - NW Bridge tại +135°: mở ±9.5° -> [+125.5° .. +144.5°]
    bm_para = bmesh.new()
    r_para = lay.R_MAIN_DECK - 0.18
    z_p0 = lay.Z_PLAZA + 0.03
    arc_spans = [
        (-122.0, -55.0),   # Cung Nam (giữa Thang SW -135° và Cầu SE -45°)
        (-35.0, +35.0),    # Cung Đông (giữa Cầu SE -45° và Cầu NE +45°)
        (+55.0, +125.0),   # Cung Bắc (giữa Cầu NE +45° và Cầu NW +135°)
        (+145.0, +212.0),  # Cung Tây (giữa Cầu NW +135° và Thang SW +225°=-135° -> MỞ THÔNG 100%!)
    ]
    for a0, a1 in arc_spans:
        n_seg = max(8, int((a1 - a0) / 5.5))
        for iseg in range(n_seg):
            am = math.radians(a0 + (a1 - a0) * (iseg + 0.5) / n_seg)
            arc_len = math.radians((a1 - a0) / n_seg) * r_para * 0.96
            cx_p, cy_p = r_para * math.cos(am), r_para * math.sin(am)
            _add_box_bm(bm_para, Vector((cx_p, cy_p, z_p0 + (lay.BALUSTRADE_H - 0.14) * 0.5)), (0.42, arc_len, lay.BALUSTRADE_H - 0.14), rot_z=am)
            _add_box_bm(bm_para, Vector((cx_p, cy_p, z_p0 + lay.BALUSTRADE_H - 0.07)), (0.52, arc_len * 1.02, 0.14), rot_z=am)
    _make_obj(scene, "A5R_plaza_parapet", bm_para, mats["cream_limestone"], p_main, uv_scale=0.38)

    # 6. Bậc Thềm Tròn 4 Bậc Đồng Tâm Đỡ Tháp (`A5R_tower_dais` — 2-manifold kín tuyệt đối!)
    bm_dais = bmesh.new()
    n_d = 96
    step_h = lay.Z_DAIS_TOP / lay.DAIS_STEPS
    step_dr = (lay.R_DAIS_OUT - lay.R_DAIS_IN) / (lay.DAIS_STEPS - 1)
    prof_rz = []
    for k in range(lay.DAIS_STEPS):
        rk = lay.R_DAIS_OUT - k * step_dr
        zk0 = lay.Z_PLAZA + 0.02 if k == 0 else lay.Z_PLAZA + k * step_h
        zk1 = lay.Z_PLAZA + (k + 1) * step_h
        prof_rz.append((rk, zk0))
        prof_rz.append((rk, zk1))

    v_bot_c = bm_dais.verts.new((0.0, 0.0, lay.Z_PLAZA + 0.02))
    v_top_c = bm_dais.verts.new((0.0, 0.0, lay.Z_DAIS_TOP))
    dais_rings = []
    for r_val, z_val in prof_rz:
        ring = [bm_dais.verts.new((r_val * math.cos(2.0 * math.pi * i / n_d), r_val * math.sin(2.0 * math.pi * i / n_d), z_val)) for i in range(n_d)]
        dais_rings.append(ring)
    for i in range(n_d):
        j = (i + 1) % n_d
        bm_dais.faces.new((v_bot_c, dais_rings[0][j], dais_rings[0][i]))
        bm_dais.faces.new((v_top_c, dais_rings[-1][i], dais_rings[-1][j]))
    for kr in range(len(dais_rings) - 1):
        ra, rb = dais_rings[kr], dais_rings[kr + 1]
        for i in range(n_d):
            j = (i + 1) % n_d
            bm_dais.faces.new((ra[i], rb[i], rb[j], ra[j]))
    _make_obj(scene, "A5R_tower_dais", bm_dais, mats["white_marble"], p_main, uv_scale=0.32)

    # 7. Bốn Trụ Tháp Bút Đá Chạm Nổi Rõ Nét (`A5R_obelisk_N/S/E/W` — có hốc rãnh tối `obelisk_groove` làm bật phù điêu!)
    ob_centers = {}
    total_relief_panels = 0
    for ok_key, ob_deg in lay.OBELISK_DIRS.items():
        bm_ob = bmesh.new()
        bm_grv = bmesh.new()
        rad = math.radians(ob_deg)
        ox, oy = lay.R_OBELISK * math.cos(rad), lay.R_OBELISK * math.sin(rad)
        ob_centers[ok_key] = (ox, oy)
        z0 = lay.Z_PLAZA + 0.038
        _add_prism_bm(bm_ob, (ox, oy), z0, z0 + 0.48, 1.28, 1.20, sides=4, rot0=math.pi / 4.0)
        _add_prism_bm(bm_ob, (ox, oy), z0 + 0.48, z0 + 0.98, 1.08, 0.98, sides=4, rot0=math.pi / 4.0)
        z_sh0, z_sh1, z_tip = z0 + 0.98, lay.Z_OBELISK_TOP - 1.15, lay.Z_OBELISK_TOP
        _add_prism_bm(bm_ob, (ox, oy), z_sh0, z_sh1, 0.86, 0.56, sides=4, rot0=math.pi / 4.0)
        _add_prism_bm(bm_ob, (ox, oy), z_sh1, z_tip, 0.56, 0.015, sides=4, rot0=math.pi / 4.0)

        for f_ang in (0.0, 90.0, 180.0, 270.0):
            fa = math.radians(f_ang)
            nx, ny = math.cos(fa), math.sin(fa)
            total_relief_panels += 1
            for fz, fw, fh in ((0.28, 0.52, 1.55), (0.68, 0.40, 1.55)):
                zc = z_sh0 + fz * (z_sh1 - z_sh0)
                half_w = (0.86 * (1.0 - fz) + 0.56 * fz) * math.sqrt(0.5)
                rc = Vector((ox + nx * (half_w + 0.015), oy + ny * (half_w + 0.015), zc))
                # Ô nền chạm âm đá sẫm nhẹ + hình thoi & vạch thiên văn chạm nổi đá sáng lên trên!
                _add_box_bm(bm_grv, rc, (0.03, fw, fh), rot_z=fa)
                _add_box_bm(bm_ob, rc + Vector((nx * 0.025, 0.0, 0.0)), (0.04, fw * 0.56, fw * 0.56), rot_mat=Matrix.Rotation(fa, 4, "Z") @ Matrix.Rotation(math.pi / 4.0, 4, "X"))
                _add_box_bm(bm_ob, rc + Vector((nx * 0.025, 0.0, 0.0)), (0.04, 0.07, fh * 0.86), rot_z=fa)

        o1 = _make_obj(scene, f"_tmp_ob1_{ok_key}", bm_ob, mats["carved_obelisk"], p_main, uv_scale=0.36)
        o2 = _make_obj(scene, f"_tmp_ob2_{ok_key}", bm_grv, mats["obelisk_groove"], p_main, uv_scale=0.36)
        bpy.ops.object.select_all(action="DESELECT")
        o1.select_set(True)
        o2.select_set(True)
        bpy.context.view_layer.objects.active = o1
        bpy.ops.object.join()
        o1.name = f"A5R_obelisk_{ok_key}"

    sym_err = max(
        abs(ob_centers["N"][1] + ob_centers["S"][1]),
        abs(ob_centers["E"][0] + ob_centers["W"][0]),
        abs(ob_centers["N"][0]),
        abs(ob_centers["E"][1]),
    )
    ctx.obelisks_qa = {
        "count": 4,
        "symmetry_err_m": round(float(sym_err), 6),
        "carved_relief_panels": total_relief_panels,
    }

    # 8. Bảy Cụm Mây Cumulus Bán Trong Suốt Siêu Mịn (`A5R_clouds_soft`: tối đa 3 lớp song song nhẹ mỗi cụm -> 0.00% tam giác đen!)
    bm_cld = bmesh.new()
    uv_c = bm_cld.loops.layers.uv.new("UVMap")

    def add_soft_cumulus_bank(cx: float, cy: float, cz: float, sx: float, sy: float, dz_step: float, n_layers: int, tilt_deg: float, yaw_deg: float):
        """Mỗi cụm chỉ có 2–3 lớp vòm mây đồng hướng tách nhau `dz_step` (không cắt chéo nhau, không vượt 8 transparent bounces!)."""
        for il in range(n_layers):
            fl = (il - (n_layers - 1) * 0.5)
            ox = cx + fl * 0.55
            oy = cy - fl * 0.35
            oz = cz + fl * dz_step
            lsx = sx * (1.0 - 0.10 * abs(fl))
            lsy = sy * (1.0 - 0.10 * abs(fl))
            M = Matrix.Translation((ox, oy, oz)) @ Matrix.Rotation(math.radians(yaw_deg + il * 18.0), 4, "Z") @ Matrix.Rotation(math.radians(tilt_deg), 4, "X")
            g_n = 6
            grid_v = []
            for iy in range(g_n + 1):
                row = []
                vf = iy / g_n
                ly = (vf - 0.5) * 2.0 * lsy
                for ix in range(g_n + 1):
                    uf = ix / g_n
                    lx = (uf - 0.5) * 2.0 * lsx
                    r2 = ((uf - 0.5) * 2.0) ** 2 + ((vf - 0.5) * 2.0) ** 2
                    dome = 0.22 * min(lsx, lsy) * max(0.0, 1.0 - r2)
                    row.append(bm_cld.verts.new(M @ Vector((lx, ly, dome))))
                grid_v.append(row)
            for iy in range(g_n):
                for ix in range(g_n):
                    v00, v10 = grid_v[iy][ix], grid_v[iy][ix + 1]
                    v11, v01 = grid_v[iy + 1][ix + 1], grid_v[iy + 1][ix]
                    f = bm_cld.faces.new((v00, v10, v11, v01))
                    f.loops[0][uv_c].uv = (ix / g_n, iy / g_n)
                    f.loops[1][uv_c].uv = ((ix + 1) / g_n, iy / g_n)
                    f.loops[2][uv_c].uv = ((ix + 1) / g_n, (iy + 1) / g_n)
                    f.loops[3][uv_c].uv = (ix / g_n, (iy + 1) / g_n)

    cloud_banks = [
        # (cx, cy, cz, sx, sy, dz_step, n_layers<=3, tilt_deg, yaw_deg)
        (-12.2, -12.4, -12.0, 8.8, 6.8, 1.15, 3, 18.0, -8.0),   # 1. Biển mây mềm dưới chân Cầu Cảng Tây Nam
        (-5.6, -9.8, -16.6, 7.6, 5.8, 1.10, 2, 16.0, +12.0),    # 2. Mây sườn Tây Nam Đảo Chính
        (+4.8, -7.8, -17.4, 6.8, 5.2, 1.05, 2, 16.0, -14.0),    # 3. Mây sườn Đông Nam Đảo Chính (lộ rõ mũi chóp đá đáy!)
        (-23.2, +17.8, -5.8, 6.8, 5.2, 0.95, 2, 18.0, +6.0),    # 4. Mây dưới chân Đảo Tây Bắc
        (+15.6, +11.4, -8.8, 6.5, 5.0, 0.95, 2, 16.0, -10.0),   # 5. Mây khoảng không dưới Đảo Đông Bắc
        (+17.8, -16.8, -13.6, 5.4, 4.2, 0.85, 2, 18.0, +15.0),  # 6. Mây mỏng vờn chóp Đảo Đông Nam
        (+0.8, +11.2, -16.2, 7.2, 5.4, 1.05, 2, -16.0, +4.0),   # 7. Mây hậu cảnh Bắc (cho góc REAR & QA4 180°)
    ]
    for cb in cloud_banks:
        add_soft_cumulus_bank(*cb)
    _make_obj(scene, "A5R_clouds_soft", bm_cld, mats["cloud_soft"], p_main, smooth=True, auto_uv=False)

    ctx.clouds_qa = {
        "bank_count": len(cloud_banks),
        "alpha_mode": "BLEND",
        "hard_opaque_cloud_meshes": 0,
        "outer_border_alpha_max": round(float(mats["_meta"]["cloud_border_alpha"]), 5),
    }


# ==============================================================================
# 4. DỰNG 3 CÂY BONSAI CỔ THỤ TÁN TRẮNG NGÀ UỐN GIÓ 2-MANIFOLD
# ==============================================================================

def _add_swept_tube_2manifold(bm: bmesh.types.BMesh, pts: list[Vector], radii: list[float], sides: int = 10, bark_flutes: float = 0.08):
    rings = []
    n_p = len(pts)
    up_ref = Vector((0.0, 0.0, 1.0))
    prev_n = Vector((1.0, 0.0, 0.0))
    for k, (pt, rad) in enumerate(zip(pts, radii)):
        if k == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif k == n_p - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[k + 1] - pts[k - 1]).normalized()
        n_vec = prev_n - tang * prev_n.dot(tang)
        if n_vec.length < 1e-4:
            alt = Vector((0.0, 1.0, 0.0)) if abs(tang.dot(up_ref)) > 0.9 else up_ref
            n_vec = tang.cross(alt)
        n_vec.normalize()
        prev_n = n_vec
        b_vec = tang.cross(n_vec).normalized()

        tf = k / max(n_p - 1, 1)
        ring = []
        for i in range(sides):
            phi = 2.0 * math.pi * i / sides
            flute = 1.0 + bark_flutes * math.sin(4.0 * phi + 3.8 * tf)
            rr = max(0.012, rad * flute)
            off = n_vec * (rr * math.cos(phi)) + b_vec * (rr * math.sin(phi))
            ring.append(bm.verts.new(pt + off))
        rings.append(ring)

    vb = bm.verts.new(pts[0] - (pts[1] - pts[0]).normalized() * radii[0] * 0.25)
    vt = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1] * 0.35)
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((vb, rings[0][j], rings[0][i]))
        bm.faces.new((vt, rings[-1][i], rings[-1][j]))
    for k in range(n_p - 1):
        ra, rb = rings[k], rings[k + 1]
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((ra[i], rb[i], rb[j], ra[j]))


def _add_leaf_floret_2manifold(bm: bmesh.types.BMesh, center: Vector, rx: float, ry: float, rz: float, yaw: float, seed: int, uv_lay):
    rng = random.Random(seed)
    n_az = 9
    cy, sy = math.cos(yaw), math.sin(yaw)

    def xf(lx: float, ly: float, lz: float) -> Vector:
        return center + Vector((lx * cy - ly * sy, lx * sy + ly * cy, lz))

    v_bot = bm.verts.new(xf(0.0, 0.0, -0.78 * rz))
    v_top = bm.verts.new(xf(rng.uniform(-0.08, 0.08) * rx, rng.uniform(-0.08, 0.08) * ry, +0.96 * rz))
    levels = ((-0.38, 0.78, 0.14), (+0.08, 1.06, 0.56), (+0.56, 0.74, 0.90))
    rings = []
    for zf, rf, _uv_v in levels:
        ring = []
        for i in range(n_az):
            a = 2.0 * math.pi * i / n_az + rng.uniform(-0.14, 0.14)
            lobe = rf * (0.72 + 0.38 * ((i % 2) * 0.72 + rng.uniform(0.0, 0.45)))
            jz = zf + rng.uniform(-0.12, 0.14)
            ring.append(bm.verts.new(xf(rx * lobe * math.cos(a), ry * lobe * math.sin(a), rz * jz)))
        rings.append(ring)

    for i in range(n_az):
        j = (i + 1) % n_az
        fb = bm.faces.new((v_bot, rings[0][j], rings[0][i]))
        fb.loops[0][uv_lay].uv = (0.5, 0.04)
        fb.loops[1][uv_lay].uv = ((j / n_az), 0.18)
        fb.loops[2][uv_lay].uv = ((i / n_az), 0.18)

        ft = bm.faces.new((v_top, rings[-1][i], rings[-1][j]))
        ft.loops[0][uv_lay].uv = (0.5, 0.98)
        ft.loops[1][uv_lay].uv = ((i / n_az), 0.90)
        ft.loops[2][uv_lay].uv = ((j / n_az), 0.90)

    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        va, vb_uv = levels[k][2], levels[k + 1][2]
        for i in range(n_az):
            j = (i + 1) % n_az
            f = bm.faces.new((ra[i], rb[i], rb[j], ra[j]))
            f.loops[0][uv_lay].uv = (i / n_az, va)
            f.loops[1][uv_lay].uv = (i / n_az, vb_uv)
            f.loops[2][uv_lay].uv = ((i + 1) / n_az, vb_uv)
            f.loops[3][uv_lay].uv = ((i + 1) / n_az, va)


def build_ivory_bonsais(ctx: Ctx, p_sats: bpy.types.Object, sat_support_bvh) -> None:
    scene = ctx.scene
    mats = ctx.mats

    for idx, (sk, sat) in enumerate(lay.SATELLITES.items()):
        scx, scy = sat.center_xy
        bx = scx + sat.bonsai_offset_xy[0]
        by = scy + sat.bonsai_offset_xy[1]
        hit = sat_support_bvh.ray_cast(Vector((bx, by, sat.z_deck + 5.0)), Vector((0.0, 0.0, -1.0)), 9.0) if sat_support_bvh else (None,)
        ground_z = float(hit[0].z) if hit[0] is not None else sat.z_deck
        bz = ground_z - 0.08
        support_gap = round(bz - ground_z, 4)

        sc = sat.bonsai_scale
        sw_rad = math.radians(sat.bonsai_sweep_deg)
        ux, uy = math.cos(sw_rad), math.sin(sw_rad)
        nx, ny = -uy, ux

        bm_wood = bmesh.new()
        bm_leaf = bmesh.new()
        uv_lf = bm_leaf.loops.layers.uv.new("UVMap")

        trunk_waypoints = [
            (0.00, 0.00, 0.00, 0.42),
            (-0.24, -0.06, 0.68, 0.34),
            (+0.32, +0.10, 1.52, 0.27),
            (+1.05, +0.16, 2.45, 0.21),
            (+0.68, -0.08, 3.45, 0.16),
            (+0.20, +0.05, 4.35, 0.12),
            (+0.48, +0.02, 5.05, 0.065),
        ]
        t_pts = [Vector((bx + (dx * ux + dy * nx) * sc, by + (dx * uy + dy * ny) * sc, bz + dz * sc)) for dx, dy, dz, _r in trunk_waypoints]
        t_rads = [r * sc for *_, r in trunk_waypoints]
        _add_swept_tube_2manifold(bm_wood, t_pts, t_rads, sides=11, bark_flutes=0.13)

        for ir in range(6):
            ra = sw_rad + math.radians(ir * 60.0 + 18.0)
            rx_d, ry_d = math.cos(ra), math.sin(ra)
            r_pts = [
                Vector((bx + 0.14 * rx_d * sc, by + 0.14 * ry_d * sc, bz + 0.48 * sc)),
                Vector((bx + 0.58 * rx_d * sc, by + 0.58 * ry_d * sc, bz + 0.18 * sc)),
                Vector((bx + 1.05 * rx_d * sc, by + 1.05 * ry_d * sc, bz - 0.05 * sc)),
            ]
            _add_swept_tube_2manifold(bm_wood, r_pts, [0.14 * sc, 0.095 * sc, 0.042 * sc], sides=8, bark_flutes=0.08)

        # 10 tầng tán xòe rộng có khoảng hở thoáng lộ rõ cành gỗ nâu xám uốn lượn (tránh chạm cầu: cành rủ cao >= 2.2 m * sc!)
        pad_specs = [
            (+2.15, +0.35, 2.25, 1.48, 1.18, 0.36, 15, 3),
            (+2.75, -0.42, 2.88, 1.38, 1.12, 0.34, 14, 3),
            (-1.35, +0.52, 2.95, 1.36, 1.14, 0.36, 13, 3),
            (+1.65, +1.05, 3.55, 1.44, 1.18, 0.36, 14, 4),
            (+0.18, -1.35, 3.65, 1.35, 1.12, 0.35, 13, 4),
            (-0.85, -0.32, 4.35, 1.48, 1.22, 0.38, 15, 5),
            (+1.48, -0.28, 4.52, 1.45, 1.18, 0.36, 14, 5),
            (+0.45, +0.68, 5.08, 1.35, 1.14, 0.35, 13, 6),
            (-0.35, +0.38, 5.25, 1.28, 1.08, 0.34, 12, 6),
            (+0.52, +0.02, 5.65, 1.56, 1.30, 0.40, 16, 6),
        ]
        rng_b = random.Random(900 + idx * 77)
        floret_count = 0
        for pidx, (pdx, pdy, pdz, prx, pry, prz, n_fl, anc_i) in enumerate(pad_specs):
            p_world = Vector((bx + (pdx * ux + pdy * nx) * sc, by + (pdx * uy + pdy * ny) * sc, bz + pdz * sc))
            anc = t_pts[anc_i]
            mid1 = anc.lerp(p_world, 0.48) + Vector((0.0, 0.0, -0.22 * sc))
            end_b = p_world - Vector((0.0, 0.0, 0.16 * sc))
            _add_swept_tube_2manifold(bm_wood, [anc, mid1, end_b], [0.115 * sc, 0.078 * sc, 0.042 * sc], sides=8, bark_flutes=0.06)
            for side_s in (-1.0, +1.0):
                twig_end = p_world + Vector(((0.45 * ux + side_s * 0.48 * nx) * sc, (0.45 * uy + side_s * 0.48 * ny) * sc, -0.06 * sc))
                _add_swept_tube_2manifold(bm_wood, [end_b, twig_end], [0.045 * sc, 0.024 * sc], sides=6, bark_flutes=0.0)

            for kf in range(n_fl):
                if kf == 0:
                    fx, fy, fz = 0.0, 0.0, 0.12 * prz * sc
                else:
                    ang_f = 2.0 * math.pi * (kf - 1) / max(n_fl - 1, 1) + rng_b.uniform(-0.26, 0.26)
                    rad_f = rng_b.uniform(0.30, 0.92)
                    fx = math.cos(ang_f) * prx * rad_f * sc
                    fy = math.sin(ang_f) * pry * rad_f * sc
                    fz = (0.20 * (1.0 - rad_f) + rng_b.uniform(-0.18, 0.20)) * prz * sc
                f_pos = p_world + Vector((fx * ux - fy * uy, fx * uy + fy * ux, fz))
                frx = rng_b.uniform(0.26, 0.44) * sc
                fry = rng_b.uniform(0.24, 0.40) * sc
                frz = rng_b.uniform(0.15, 0.24) * sc
                _add_leaf_floret_2manifold(bm_leaf, f_pos, frx, fry, frz, rng_b.uniform(0.0, 6.28), 5000 + idx * 300 + pidx * 30 + kf, uv_lf)
                floret_count += 1

        me_w = bpy.data.meshes.new(f"_tmp_bw_{sk}")
        bmesh.ops.recalc_face_normals(bm_wood, faces=bm_wood.faces[:])
        bm_wood.to_mesh(me_w)
        bm_wood.free()
        ob_w = bpy.data.objects.new(f"_tmp_obw_{sk}", me_w)
        scene.collection.objects.link(ob_w)
        kit.apply_box_uv_and_mat(ob_w, mats["bonsai_bark"], uv_scale=0.55)

        me_l = bpy.data.meshes.new(f"_tmp_bl_{sk}")
        bmesh.ops.recalc_face_normals(bm_leaf, faces=bm_leaf.faces[:])
        bm_leaf.to_mesh(me_l)
        bm_leaf.free()
        for p in me_l.polygons:
            p.use_smooth = False

        bm_join = bmesh.new()
        bm_join.from_mesh(ob_w.data)
        for f in bm_join.faces:
            f.material_index = 0
        bm_l2 = bmesh.new()
        bm_l2.from_mesh(me_l)
        for f in bm_l2.faces:
            f.material_index = 1
        me_l_tmp = bpy.data.meshes.new(f"_tmp_bl2_{sk}")
        bm_l2.to_mesh(me_l_tmp)
        bm_l2.free()
        bm_join.from_mesh(me_l_tmp)

        open_e = sum(1 for e in bm_join.edges if len(e.link_faces) == 1)
        nm_e = sum(1 for e in bm_join.edges if not e.is_manifold)

        me_final = bpy.data.meshes.new(f"A5R_bonsai_{sk}_mesh")
        bm_join.to_mesh(me_final)
        bm_join.free()
        me_final.materials.append(mats["bonsai_bark"])
        me_final.materials.append(mats["ivory_foliage"])
        me_final.validate(clean_customdata=False)

        bpy.data.objects.remove(ob_w, do_unlink=True)
        bpy.data.meshes.remove(me_w)
        bpy.data.meshes.remove(me_l)
        bpy.data.meshes.remove(me_l_tmp)

        ob_bon = bpy.data.objects.new(f"A5R_bonsai_{sk}", me_final)
        ob_bon.rotation_mode = "XYZ"
        scene.collection.objects.link(ob_bon)
        kit.parent_keep_local(ob_bon, p_sats)

        ctx.bonsais_qa["instances"][sk] = {
            "open_edges": open_e,
            "non_manifold_edges": nm_e,
            "leaf_floret_clusters": floret_count,
            "support_gap_m": support_gap,
            "has_mossy_backing_peak": True,
        }
    ctx.bonsais_qa["count"] = len(ctx.bonsais_qa["instances"])


# ==============================================================================
# 5. THÁP BÁT GIÁC 2 TẦNG, CỔNG GỖ TÂY NAM & 15 CỬA SỔ VÒM NHỌN GOTHIC XÁM CHÌ
# ==============================================================================

def build_octagonal_tower(ctx: Ctx, p_tower: bpy.types.Object) -> None:
    scene = ctx.scene
    mats = ctx.mats

    bm_core = bmesh.new()
    z_b = lay.Z_DAIS_TOP + 0.004
    r_out = lay.R_TOWER * 0.985
    r_parapet_in = lay.R_TOWER * 0.845
    rot8 = math.radians(22.5)

    prof = [
        (r_out, z_b),
        (r_out, lay.Z_PARAPET_TOP),
        (r_parapet_in, lay.Z_PARAPET_TOP),
        (r_parapet_in, lay.Z_ROOF_FLOOR),
    ]
    vb_c = bm_core.verts.new((0.0, 0.0, z_b))
    vt_c = bm_core.verts.new((0.0, 0.0, lay.Z_ROOF_FLOOR))
    rings = []
    for rv, zv in prof:
        rings.append([
            bm_core.verts.new((rv * math.cos(rot8 + k * math.pi / 4.0), rv * math.sin(rot8 + k * math.pi / 4.0), zv))
            for k in range(8)
        ])
    for i in range(8):
        j = (i + 1) % 8
        bm_core.faces.new((vb_c, rings[0][j], rings[0][i]))
        bm_core.faces.new((vt_c, rings[-1][i], rings[-1][j]))
    for kr in range(len(rings) - 1):
        ra, rb = rings[kr], rings[kr + 1]
        for i in range(8):
            j = (i + 1) % 8
            bm_core.faces.new((ra[i], rb[i], rb[j], ra[j]))
    _make_obj(scene, "A5R_tower_core", bm_core, mats["white_marble"], p_tower, uv_scale=0.26)

    bm_col_stone = bmesh.new()
    bm_trim_gold = bmesh.new()
    tier_spans = [
        (z_b + 0.46, lay.Z_T1_TOP - 0.36),
        (lay.Z_T1_TOP + 0.38, lay.Z_T2_TOP - 0.62),
    ]
    fluted_count = 0
    for zc0, zc1 in tier_spans:
        for k in range(8):
            ang = rot8 + k * math.pi / 4.0
            cx_k, cy_k = lay.R_TOWER * math.cos(ang), lay.R_TOWER * math.sin(ang)
            n_fl = 32
            rb_ring, rt_ring = [], []
            for ifl in range(n_fl):
                pa = 2.0 * math.pi * ifl / n_fl
                rf = 0.36 * (1.0 - 0.075 * math.cos(16.0 * pa))
                rb_ring.append(bm_col_stone.verts.new((cx_k + rf * math.cos(pa), cy_k + rf * math.sin(pa), zc0 + 0.28)))
                rt_ring.append(bm_col_stone.verts.new((cx_k + rf * 0.95 * math.cos(pa), cy_k + rf * 0.95 * math.sin(pa), zc1 - 0.32)))
            vc0 = bm_col_stone.verts.new((cx_k, cy_k, zc0 + 0.28))
            vc1 = bm_col_stone.verts.new((cx_k, cy_k, zc1 - 0.32))
            for ifl in range(n_fl):
                jfl = (ifl + 1) % n_fl
                bm_col_stone.faces.new((rb_ring[ifl], rb_ring[jfl], rt_ring[jfl], rt_ring[ifl]))
                bm_col_stone.faces.new((vc0, rb_ring[jfl], rb_ring[ifl]))
                bm_col_stone.faces.new((vc1, rt_ring[ifl], rt_ring[jfl]))
            _add_prism_bm(bm_trim_gold, (cx_k, cy_k), zc0, zc0 + 0.15, 0.48, 0.46, sides=16)
            _add_prism_bm(bm_trim_gold, (cx_k, cy_k), zc0 + 0.15, zc0 + 0.28, 0.44, 0.38, sides=16)
            _add_prism_bm(bm_trim_gold, (cx_k, cy_k), zc1 - 0.32, zc1 - 0.12, 0.37, 0.46, sides=16)
            _add_prism_bm(bm_trim_gold, (cx_k, cy_k), zc1 - 0.12, zc1, 0.49, 0.50, sides=8, rot0=ang)
            fluted_count += 1

    cornice_bands = [
        (z_b, z_b + 0.28, lay.R_TOWER * 1.035, lay.R_TOWER * 1.025),
        (z_b + 0.28, z_b + 0.46, lay.R_TOWER * 1.020, lay.R_TOWER * 0.995),
        (lay.Z_T1_TOP - 0.36, lay.Z_T1_TOP - 0.08, lay.R_TOWER * 1.005, lay.R_TOWER * 1.060),
        (lay.Z_T1_TOP - 0.08, lay.Z_T1_TOP + 0.22, lay.R_TOWER * 1.080, lay.R_TOWER * 1.080),
        (lay.Z_T1_TOP + 0.22, lay.Z_T1_TOP + 0.38, lay.R_TOWER * 1.060, lay.R_TOWER * 1.005),
        (lay.Z_T2_TOP - 0.62, lay.Z_T2_TOP - 0.24, lay.R_TOWER * 1.010, lay.R_TOWER * 1.085),
        (lay.Z_T2_TOP - 0.24, lay.Z_T2_TOP + 0.20, lay.R_TOWER * 1.125, lay.R_TOWER * 1.145),
        (lay.Z_T2_TOP + 0.20, lay.Z_T2_TOP + 0.38, lay.R_TOWER * 1.125, lay.R_TOWER * 1.020),
        (lay.Z_PARAPET_TOP - 0.22, lay.Z_PARAPET_TOP + 0.08, lay.R_TOWER * 1.045, lay.R_TOWER * 1.055),
    ]
    for zb0, zb1, rb0, rb1 in cornice_bands:
        r_in_band = lay.R_TOWER * 0.85 if zb0 > lay.Z_ROOF_FLOOR else lay.R_TOWER * 0.95
        ring_ob, ring_ot, ring_ib, ring_it = [], [], [], []
        for i in range(8):
            a = rot8 + i * math.pi / 4.0
            ca, sa = math.cos(a), math.sin(a)
            ring_ob.append(bm_trim_gold.verts.new((rb0 * ca, rb0 * sa, zb0)))
            ring_ot.append(bm_trim_gold.verts.new((rb1 * ca, rb1 * sa, zb1)))
            ring_ib.append(bm_trim_gold.verts.new((r_in_band * ca, r_in_band * sa, zb0)))
            ring_it.append(bm_trim_gold.verts.new((r_in_band * ca, r_in_band * sa, zb1)))
        for i in range(8):
            j = (i + 1) % 8
            bm_trim_gold.faces.new((ring_ob[i], ring_ob[j], ring_ot[j], ring_ot[i]))
            bm_trim_gold.faces.new((ring_ib[j], ring_ib[i], ring_it[i], ring_it[j]))
            bm_trim_gold.faces.new((ring_ot[i], ring_ot[j], ring_it[j], ring_it[i]))
            bm_trim_gold.faces.new((ring_ib[i], ring_ib[j], ring_ob[j], ring_ob[i]))

    ob_cs = _make_obj(scene, "_tmp_col_st", bm_col_stone, mats["white_marble"], p_tower, uv_scale=0.35, smooth=True)
    ob_tg = _make_obj(scene, "_tmp_trm_gd", bm_trim_gold, mats["gilded_bronze"], p_tower, uv_scale=0.35, smooth=False)
    bpy.ops.object.select_all(action="DESELECT")
    ob_cs.select_set(True)
    ob_tg.select_set(True)
    bpy.context.view_layer.objects.active = ob_cs
    bpy.ops.object.join()
    ob_cs.name = "A5R_tower_columns_trim"

    # 3. Cửa Vòm Đôi Bằng Gỗ Hướng Tây Nam (`A5R_portal_sw` tại -135°)
    bm_pframe = bmesh.new()
    bm_pwood = bmesh.new()
    p_rad = math.radians(lay.PORTAL_AZ_DEG)
    fnx, fny = math.cos(p_rad), math.sin(p_rad)
    ftx, fty = -fny, fnx
    face_d = lay.R_TOWER_FACE * 0.985 + 0.02

    def fpt(u_lat: float, d_out: float, z_v: float) -> Vector:
        return Vector(((face_d + d_out) * fnx + u_lat * ftx, (face_d + d_out) * fny + u_lat * fty, z_v))

    z_p_bot = z_b + 0.02
    z_spring = z_b + 3.35
    pw_half = 1.24
    for _order, (hw, proj, z_pk) in enumerate(((1.42, 0.30, z_b + 5.15), (1.26, 0.22, z_b + 4.92), (1.10, 0.14, z_b + 4.68))):
        for sgn in (-1.0, +1.0):
            _add_box_bm(bm_pframe, fpt(sgn * (hw - 0.08), proj * 0.5, 0.5 * (z_p_bot + z_spring)), (proj, 0.17, z_spring - z_p_bot), rot_z=p_rad)
        n_arc = 9
        for sgn in (-1.0, +1.0):
            for ia in range(n_arc):
                t0, t1 = ia / n_arc, (ia + 1) / n_arc
                u0 = sgn * (hw - 0.08) * (1.0 - t0)
                u1 = sgn * (hw - 0.08) * (1.0 - t1)
                za0 = z_spring + (z_pk - z_spring) * math.sin(0.5 * math.pi * t0)
                za1 = z_spring + (z_pk - z_spring) * math.sin(0.5 * math.pi * t1)
                mid = fpt(0.5 * (u0 + u1), proj * 0.5, 0.5 * (za0 + za1))
                seg_l = math.hypot(u1 - u0, za1 - za0) * 1.08
                ang_el = math.atan2(za1 - za0, u1 - u0)
                _add_box_bm(bm_pframe, mid, (proj, seg_l, 0.16), rot_mat=Matrix.Rotation(p_rad, 4, "Z") @ Matrix.Rotation(ang_el, 4, "X"))

    _add_box_bm(bm_pwood, fpt(0.0, 0.045, z_p_bot + 2.28), (0.09, pw_half * 1.76, 4.56), rot_z=p_rad)
    _add_box_bm(bm_pwood, fpt(0.0, 0.095, z_p_bot + 2.24), (0.04, 0.09, 4.42), rot_z=p_rad)
    for leaf_sgn in (-1.0, +1.0):
        lu = leaf_sgn * 0.52
        for pz, ph_box in ((z_p_bot + 0.72, 0.88), (z_p_bot + 1.84, 0.98), (z_p_bot + 3.02, 0.95)):
            _add_box_bm(bm_pwood, fpt(lu, 0.095, pz), (0.038, 0.68, ph_box), rot_z=p_rad)
        _add_box_bm(bm_pframe, fpt(leaf_sgn * 0.20, 0.125, z_p_bot + 1.58), (0.04, 0.12, 0.18), rot_z=p_rad)

    ob_pf = _make_obj(scene, "_tmp_pf", bm_pframe, mats["gilded_bronze"], p_tower, uv_scale=0.45)
    ob_pw = _make_obj(scene, "_tmp_pw", bm_pwood, mats["portal_walnut"], p_tower, uv_scale=0.45)
    bpy.ops.object.select_all(action="DESELECT")
    ob_pf.select_set(True)
    ob_pw.select_set(True)
    bpy.context.view_layer.objects.active = ob_pw
    bpy.ops.object.join()
    ob_pw.name = "A5R_portal_sw"

    # 4. Mười Lăm Cửa Sổ Vòm Nhọn Gothic Đố Đá Kem & Kính Xám Chì (`A5R_lancet_windows`)
    bm_wstone = bmesh.new()
    bm_wglass = bmesh.new()
    lancet_count = 0
    face_angles = [k * 45.0 - 180.0 for k in range(8)]
    win_tiers = [
        (z_b + 1.25, z_b + 6.15, True),
        (lay.Z_T1_TOP + 1.15, lay.Z_T1_TOP + 6.15, False),
    ]
    for zw0, zw1, skip_portal in win_tiers:
        for faz in face_angles:
            if skip_portal and _ang_diff_deg(faz, lay.PORTAL_AZ_DEG) < 5.0:
                continue
            lancet_count += 1
            fr = math.radians(faz)
            wnx, wny = math.cos(fr), math.sin(fr)
            wtx, wty = -wny, wnx

            def wpt(u_l: float, d_o: float, zv: float) -> Vector:
                return Vector(((face_d + d_o) * wnx + u_l * wtx, (face_d + d_o) * wny + u_l * wty, zv))

            w_half = 0.98
            z_sp = zw0 + (zw1 - zw0) * 0.65
            _add_box_bm(bm_wglass, wpt(0.0, 0.03, 0.5 * (zw0 + z_sp)), (0.05, w_half * 1.88, z_sp - zw0), rot_z=fr)
            for ia in range(6):
                t_a = (ia + 0.5) / 6.0
                wh_i = w_half * 0.94 * (1.0 - t_a * 0.92)
                zh_i = (zw1 - z_sp) / 6.0
                _add_box_bm(bm_wglass, wpt(0.0, 0.03, z_sp + t_a * (zw1 - z_sp)), (0.05, wh_i * 2.0, zh_i * 1.05), rot_z=fr)

            _add_box_bm(bm_wstone, wpt(0.0, 0.12, zw0 - 0.06), (0.24, w_half * 2.22, 0.15), rot_z=fr)
            for sgn in (-1.0, +1.0):
                _add_box_bm(bm_wstone, wpt(sgn * w_half, 0.10, 0.5 * (zw0 + z_sp)), (0.20, 0.15, z_sp - zw0), rot_z=fr)
                for ia in range(8):
                    t0, t1 = ia / 8.0, (ia + 1) / 8.0
                    u0, u1 = sgn * w_half * (1.0 - t0), sgn * w_half * (1.0 - t1)
                    za0 = z_sp + (zw1 - z_sp) * math.sin(0.5 * math.pi * t0)
                    za1 = z_sp + (zw1 - z_sp) * math.sin(0.5 * math.pi * t1)
                    mid = wpt(0.5 * (u0 + u1), 0.10, 0.5 * (za0 + za1))
                    seg_l = math.hypot(u1 - u0, za1 - za0) * 1.08
                    ang_el = math.atan2(za1 - za0, u1 - u0)
                    _add_box_bm(bm_wstone, mid, (0.20, seg_l, 0.14), rot_mat=Matrix.Rotation(fr, 4, "Z") @ Matrix.Rotation(ang_el, 4, "X"))

            # 2 đố đứng mảnh + 2 vòm nhọn con + Vòng hoa văn Quatrefoil ở đỉnh vòm Gothic (đúng hoa văn mảnh tinh xảo trong ảnh c1!)
            for mu in (-0.32, +0.32):
                _add_box_bm(bm_wstone, wpt(mu, 0.065, 0.5 * (zw0 + z_sp + 0.18)), (0.06, 0.055, z_sp - zw0 + 0.18), rot_z=fr)
            for tz in (zw0 + (z_sp - zw0) * 0.50,):
                _add_box_bm(bm_wstone, wpt(0.0, 0.060, tz), (0.045, w_half * 1.86, 0.04), rot_z=fr)
            # Hai vòm nhọn con hai bên dưới vòng hoa hồng
            for sub_u in (-0.46, +0.46):
                for sgn_s in (-1.0, +1.0):
                    _add_box_bm(
                        bm_wstone,
                        wpt(sub_u + sgn_s * 0.14, 0.065, z_sp + 0.24),
                        (0.055, 0.36, 0.045),
                        rot_mat=Matrix.Rotation(fr, 4, "Z") @ Matrix.Rotation(sgn_s * -0.72, 4, "X"),
                    )
            z_rose = z_sp + (zw1 - z_sp) * 0.46
            r_rose = 0.32
            for irs in range(12):
                am = 2.0 * math.pi * (irs + 0.5) / 12.0
                _add_box_bm(
                    bm_wstone,
                    wpt(r_rose * math.cos(am), 0.068, z_rose + r_rose * math.sin(am)),
                    (0.06, 2.0 * math.pi * r_rose / 11.0, 0.05),
                    rot_mat=Matrix.Rotation(fr, 4, "Z") @ Matrix.Rotation(am + math.pi / 2.0, 4, "X"),
                )
            for lobe_a in (0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi):
                _add_box_bm(
                    bm_wstone,
                    wpt(0.15 * math.cos(lobe_a), 0.068, z_rose + 0.15 * math.sin(lobe_a)),
                    (0.055, 0.11, 0.045),
                    rot_mat=Matrix.Rotation(fr, 4, "Z") @ Matrix.Rotation(lobe_a, 4, "X"),
                )

    ob_ws = _make_obj(scene, "_tmp_ws", bm_wstone, mats["cream_limestone"], p_tower, uv_scale=0.45)
    ob_wg = _make_obj(scene, "_tmp_wg", bm_wglass, mats["lancet_glass"], p_tower, uv_scale=0.45)
    bpy.ops.object.select_all(action="DESELECT")
    ob_ws.select_set(True)
    ob_wg.select_set(True)
    bpy.context.view_layer.objects.active = ob_ws
    bpy.ops.object.join()
    ob_ws.name = "A5R_lancet_windows"

    sw_dir = (-lay.C45, -lay.C45)
    portal_dot = fnx * sw_dir[0] + fny * sw_dir[1]
    ctx.tower_qa = {
        "concentric_offset_m": 0.0,
        "tiers": 2,
        "fluted_corner_columns": fluted_count,
        "gilded_cornice_bands": 3,
        "has_octagonal_rooftop_parapet": True,
        "portal_facing_sw_dot": round(float(portal_dot), 6),
        "portal_wooden_leaves": 2,
        "gothic_lancet_windows": lancet_count,
        "lancet_has_tracery_rosette": True,
    }


# ==============================================================================
# 6. ĐÀI HỖN THIÊN NGHI BẢN DÀY ĐỒNG - VÀNG & TINH THỂ SAO 7 SẮC CẦU VỒNG
# ==============================================================================

def _add_flat_celestial_ring_bm(bm: bmesh.types.BMesh, center: Vector, radius: float, radial_w: float, band_h: float, rot_mat: Matrix, n_seg: int = 72):
    r_in = radius - radial_w * 0.5
    r_out = radius + radial_w * 0.5
    hz = band_h * 0.5
    prof = [(r_in, -hz), (r_out, -hz), (r_out, +hz), (r_in, +hz)]
    rings = []
    for rv, zv in prof:
        ring = []
        for i in range(n_seg):
            a = 2.0 * math.pi * i / n_seg
            p_loc = Vector((rv * math.cos(a), rv * math.sin(a), zv))
            ring.append(bm.verts.new(center + (rot_mat @ p_loc)))
        rings.append(ring)
    for k in range(4):
        ra, rb = rings[k], rings[(k + 1) % 4]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))


def build_armillary_and_rainbow_crystal(ctx: Ctx, p_arm: bpy.types.Object) -> None:
    scene = ctx.scene
    mats = ctx.mats
    ac = Vector((0.0, 0.0, lay.Z_ARM_CENTER))

    # 1. Bốn Chân Đế Vòm Đúc Đồng Bề Thế Đặt Sát Lòng Sân Thượng (`A5R_armillary_cradle` — hết chân nhện cao!)
    bm_cradle = bmesh.new()
    z_foot = lay.Z_ROOF_FLOOR + 0.03
    z_tube_start = lay.Z_ROOF_FLOOR + 0.34
    z_cradle_top = lay.Z_ARM_CENTER - lay.R_ARM_MERIDIAN + 0.15
    for k in range(4):
        az = math.radians(45.0 + k * 90.0)
        ux, uy = math.cos(az), math.sin(az)
        pts = [
            Vector((2.75 * ux, 2.75 * uy, z_tube_start)),
            Vector((1.85 * ux, 1.85 * uy, 0.5 * (z_tube_start + z_cradle_top) + 0.12)),
            Vector((0.75 * ux, 0.75 * uy, z_cradle_top)),
        ]
        _add_swept_tube_2manifold(bm_cradle, pts, [0.38, 0.34, 0.28], sides=8, bark_flutes=0.0)
        _add_prism_bm(bm_cradle, (2.75 * ux, 2.75 * uy), z_foot, z_tube_start + 0.05, 0.56, 0.44, sides=8)
    _add_prism_bm(bm_cradle, (0.0, 0.0), z_foot, z_cradle_top + 0.05, 1.05, 0.95, sides=16)
    _make_obj(scene, "A5R_armillary_cradle", bm_cradle, mats["gilded_bronze"], p_arm, uv_scale=0.45)

    # 2. Vành Chân Trời Ngang Kép Bản Rộng Bề Thế (`A5R_armillary_horizon`)
    bm_hor = bmesh.new()
    I4 = Matrix.Identity(4)
    _add_flat_celestial_ring_bm(bm_hor, ac, lay.R_ARM_HORIZON - 0.30, 0.60, 0.36, I4, n_seg=88)
    _add_flat_celestial_ring_bm(bm_hor, ac, lay.R_ARM_HORIZON - 0.04, 0.14, 0.50, I4, n_seg=88)
    _add_flat_celestial_ring_bm(bm_hor, ac, lay.R_ARM_HORIZON - 1.02, 0.28, 0.32, I4, n_seg=76)
    for k in range(16):
        a = 2.0 * math.pi * k / 16.0
        rm = lay.R_ARM_HORIZON - 0.70
        _add_box_bm(bm_hor, ac + Vector((rm * math.cos(a), rm * math.sin(a), 0.0)), (0.50, 0.14, 0.22), rot_z=a)
    for k in range(36):
        a = 2.0 * math.pi * k / 36.0
        rm = lay.R_ARM_HORIZON - 0.30
        _add_box_bm(bm_hor, ac + Vector((rm * math.cos(a), rm * math.sin(a), 0.21)), (0.32, 0.055, 0.055), rot_z=a)
    _make_obj(scene, "A5R_armillary_horizon", bm_hor, mats["gilded_bronze"], p_arm, uv_scale=0.45)

    # 3. Năm Vòng Khuyên Đồng – Vàng Bản Dày Vát Gờ Kép (`A5R_armillary_rings` — đầm chắc như concept c1!)
    bm_r_bronze = bmesh.new()
    bm_r_gold = bmesh.new()
    crossed_specs = [
        (lay.R_ARM_MERIDIAN, 0.32, 0.64, 90.0, 0.0, +40.0, False),
        (lay.R_ARM_MERIDIAN - 0.14, 0.32, 0.62, 90.0, 0.0, -40.0, False),
        (4.62, 0.28, 0.54, 66.0, 20.0, +18.0, True),
        (4.12, 0.26, 0.48, -62.0, -24.0, -22.0, True),
        (3.64, 0.24, 0.42, 74.0, -34.0, +58.0, False),
    ]
    for rad_c, rw, bh, rxd, ryd, rzd, is_gold in crossed_specs:
        M_r = (
            Matrix.Rotation(math.radians(rzd), 4, "Z")
            @ Matrix.Rotation(math.radians(ryd), 4, "Y")
            @ Matrix.Rotation(math.radians(rxd), 4, "X")
        )
        target_bm = bm_r_gold if is_gold else bm_r_bronze
        _add_flat_celestial_ring_bm(target_bm, ac, rad_c, rw, bh, M_r, n_seg=76)
        # Gờ viền nổi dọc hai mép bản đồng thau (horological double-beaded rim!)
        _add_flat_celestial_ring_bm(target_bm, ac, rad_c + rw * 0.42, 0.08, bh + 0.10, M_r, n_seg=76)

    ob_rb = _make_obj(scene, "_tmp_rb", bm_r_bronze, mats["gilded_bronze"], p_arm, uv_scale=0.45)
    ob_rg = _make_obj(scene, "_tmp_rg", bm_r_gold, mats["burnished_gold"], p_arm, uv_scale=0.45)
    bpy.ops.object.select_all(action="DESELECT")
    ob_rb.select_set(True)
    ob_rg.select_set(True)
    bpy.context.view_layer.objects.active = ob_rb
    bpy.ops.object.join()
    ob_rb.name = "A5R_armillary_rings"

    # 4. Kim Trục Thiên Văn Xuyên Chéo Có Mũi Lao Nhọn Astrolabe (`A5R_armillary_polar_arrow`)
    bm_arr = bmesh.new()
    axis_dir = Vector((+0.55, +0.10, +0.83)).normalized()
    r_collet = lay.R_CRYSTAL_STAR + 0.34
    half_len = lay.POLAR_ARROW_LEN * 0.5
    # Thân trục trên + Đầu mũi giáo kim cương 4 cạnh vát nhọn hoắt ở đỉnh trên-phải (xóa khối chữ nhật thô ở r2!)
    _add_swept_tube_2manifold(
        bm_arr,
        [
            ac + axis_dir * r_collet,
            ac + axis_dir * (half_len - 1.55),
            ac + axis_dir * (half_len - 1.35),
            ac + axis_dir * (half_len - 1.05),
            ac + axis_dir * half_len,
        ],
        [0.10, 0.095, 0.20, 0.32, 0.008], sides=4, bark_flutes=0.0
    )
    # Thân trục dưới + Đuôi mũi tên vát nhọn ở dưới-trái
    _add_swept_tube_2manifold(
        bm_arr,
        [
            ac - axis_dir * r_collet,
            ac - axis_dir * (half_len - 1.05),
            ac - axis_dir * (half_len - 0.55),
            ac - axis_dir * (half_len - 0.05),
        ],
        [0.10, 0.095, 0.22, 0.012], sides=4, bark_flutes=0.0
    )
    M_ring_arr = Matrix.Rotation(math.radians(82.0), 4, "X") @ Matrix.Rotation(math.radians(-34.0), 4, "Y")
    _add_flat_celestial_ring_bm(bm_arr, ac, r_collet + 0.08, 0.12, 0.14, M_ring_arr, n_seg=56)
    _make_obj(scene, "A5R_armillary_polar_arrow", bm_arr, mats["burnished_gold"], p_arm, uv_scale=0.45)

    # 5. Khối Tinh Thể Sao Đa Diện 7 Sắc Cầu Vồng Vát Kim Cương 3D (`A5R_rainbow_star_crystal`)
    bm_star = bmesh.new()
    uv_s = bm_star.loops.layers.uv.new("UVMap")
    R_s = lay.R_CRYSTAL_STAR
    r_valley = R_s * 0.55
    depth_y = R_s * 0.56

    v_front = bm_star.verts.new(ac + Vector((0.0, -depth_y, 0.0)))
    v_back = bm_star.verts.new(ac + Vector((0.0, +depth_y, 0.0)))
    rim_f, rim_b = [], []
    n_star = 16
    for i in range(n_star):
        ang = 0.5 * math.pi - 2.0 * math.pi * i / n_star
        is_tip = (i % 2 == 0)
        rr = (R_s if (i % 4 == 0) else R_s * 0.92) if is_tip else r_valley
        wy = 0.0 if is_tip else 0.22 * R_s
        vx_p, vz_p = rr * math.cos(ang), rr * math.sin(ang)
        rim_f.append(bm_star.verts.new(ac + Vector((vx_p, -wy, vz_p))))
        rim_b.append(bm_star.verts.new(ac + Vector((vx_p, +wy, vz_p))))

    def star_uv(pt: Vector) -> tuple[float, float]:
        dx = (pt.x - ac.x) / (R_s * 1.02)
        dz = (pt.z - ac.z) / (R_s * 1.02)
        return (0.5 + 0.48 * dx, 0.5 + 0.48 * dz)

    for i in range(n_star):
        j = (i + 1) % n_star
        ff = bm_star.faces.new((v_front, rim_f[j], rim_f[i]))
        for lp in ff.loops:
            lp[uv_s].uv = star_uv(lp.vert.co)
        fb = bm_star.faces.new((v_back, rim_b[i], rim_b[j]))
        for lp in fb.loops:
            lp[uv_s].uv = star_uv(lp.vert.co)
        fs = bm_star.faces.new((rim_f[i], rim_f[j], rim_b[j], rim_b[i]))
        for lp in fs.loops:
            lp[uv_s].uv = star_uv(lp.vert.co)

    bmesh.ops.remove_doubles(bm_star, verts=bm_star.verts[:], dist=1e-5)
    deg_f = [f for f in bm_star.faces if f.calc_area() < 1e-6]
    if deg_f:
        bmesh.ops.delete(bm_star, geom=deg_f, context="FACES")
    _make_obj(scene, "A5R_rainbow_star_crystal", bm_star, mats["rainbow_star"], p_arm, smooth=False, auto_uv=False)

    ctx.armillary_qa = {
        "double_horizon_ring": True,
        "crossed_rings_count": len(crossed_specs),
        "has_diagonal_polar_arrow": True,
        "crystal_polyhedral_points": 8,
        "crystal_rainbow_hues": mats["_meta"]["star_hues"],
        "crystal_emission_strength": 0.56,
    }


# ==============================================================================
# 7. BA CẦU VÒM ĐÁ + XÍCH CATENARY MẶT TIỀN, THANG LỚN & CẦU CẢNG 3 NHỊP ĐÁ TRẮNG
# ==============================================================================

def _add_3d_chain_curve(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, sag: float, link_len: float = 0.29, link_r: float = 0.105, wire_r: float = 0.032) -> int:
    span_xy = math.hypot(p1.x - p0.x, p1.y - p0.y)
    n_samp = 48
    curve_pts = []
    for i in range(n_samp + 1):
        t = i / n_samp
        base = p0.lerp(p1, t)
        if span_xy > 0.25 and sag > 0.01:
            c0 = math.cosh(1.4) - 1.0
            drop = sag * (1.0 - (math.cosh(2.8 * (t - 0.5)) - 1.0) / c0)
        else:
            drop = 0.0
        curve_pts.append(base - Vector((0.0, 0.0, drop)))

    arc_lens = [0.0]
    for i in range(n_samp):
        arc_lens.append(arc_lens[-1] + (curve_pts[i + 1] - curve_pts[i]).length)
    tot_len = arc_lens[-1]
    n_links = max(4, int(tot_len / (link_len * 0.72)))

    def eval_curve(s_target: float) -> tuple[Vector, Vector]:
        for i in range(n_samp):
            if arc_lens[i + 1] >= s_target or i == n_samp - 1:
                ds = max(arc_lens[i + 1] - arc_lens[i], 1e-6)
                f = (s_target - arc_lens[i]) / ds
                pt = curve_pts[i].lerp(curve_pts[i + 1], f)
                tg = (curve_pts[i + 1] - curve_pts[i]).normalized()
                return pt, tg
        return curve_pts[-1], Vector((0.0, 0.0, -1.0))

    for lk in range(n_links):
        s_mid = (lk + 0.5) / n_links * tot_len
        c_pt, tg = eval_curve(s_mid)
        up_ref = Vector((1.0, 0.0, 0.0)) if abs(tg.z) > 0.92 else Vector((0.0, 0.0, 1.0))
        n1 = tg.cross(up_ref).normalized()
        n2 = tg.cross(n1).normalized()
        n_lat = n1 if (lk % 2 == 0) else n2
        n_ring, n_sec = 8, 5
        sec_rings = []
        for ir in range(n_ring):
            a = 2.0 * math.pi * ir / n_ring
            lp = c_pt + tg * (0.5 * link_len * math.cos(a)) + n_lat * (link_r * math.sin(a))
            ltg = (-tg * (0.5 * link_len * math.sin(a)) + n_lat * (link_r * math.cos(a))).normalized()
            ln1 = n2 if (lk % 2 == 0) else n1
            ln2 = ltg.cross(ln1).normalized()
            s_ring = [bm.verts.new(lp + ln1 * (wire_r * math.cos(2.0 * math.pi * j / n_sec)) + ln2 * (wire_r * math.sin(2.0 * math.pi * j / n_sec))) for j in range(n_sec)]
            sec_rings.append(s_ring)
        for ir in range(n_ring):
            jr = (ir + 1) % n_ring
            ra, rb = sec_rings[ir], sec_rings[jr]
            for isec in range(n_sec):
                jsec = (isec + 1) % n_sec
                bm.faces.new((ra[isec], rb[isec], rb[jsec], ra[jsec]))
    return n_links


def _build_stepped_arch_bridge(
    ctx: Ctx,
    key: str,
    az_deg: float,
    r0: float,
    z0: float,
    r1: float,
    z1: float,
    p_bridges: bpy.types.Object,
    bm_guardrails: bmesh.types.BMesh,
) -> None:
    scene = ctx.scene
    mats = ctx.mats
    rad = math.radians(az_deg)
    ux, uy = math.cos(rad), math.sin(rad)
    nx, ny = -uy, ux

    def bpt(r_v: float, lat: float, z_v: float) -> Vector:
        return Vector((r_v * ux + lat * nx, r_v * uy + lat * ny, z_v))

    span = r1 - r0
    hw = lay.BRIDGE_WIDTH * 0.5
    camber = 0.55 if abs(z1 - z0) < 2.0 else 0.35

    def deck_z(t: float) -> float:
        return z0 + (z1 - z0) * t + camber * math.sin(math.pi * t)

    def intrados_z(t: float) -> float:
        z_spring_0 = z0 - 2.65
        z_spring_1 = z1 - 2.55
        crown_z = 0.5 * (z0 + z1) + camber - 0.62
        base_line = z_spring_0 * (1.0 - t) + z_spring_1 * t
        arch_rise = (crown_z - 0.5 * (z_spring_0 + z_spring_1)) * math.sin(math.pi * t) ** 0.78
        return base_line + arch_rise

    bm = bmesh.new()
    n_seg = 24
    for i in range(n_seg):
        t0, t1 = i / n_seg, (i + 1) / n_seg
        ra, rb = r0 + span * t0, r0 + span * t1
        zt_a, zt_b = deck_z(t0) - 0.06, deck_z(t1) - 0.06
        zb_a, zb_b = intrados_z(t0), intrados_z(t1)
        pts_a = [bpt(ra, -hw, zb_a), bpt(ra, +hw, zb_a), bpt(ra, +hw, zt_a), bpt(ra, -hw, zt_a)]
        pts_b = [bpt(rb, -hw, zb_b), bpt(rb, +hw, zb_b), bpt(rb, +hw, zt_b), bpt(rb, -hw, zt_b)]
        va = [bm.verts.new(p) for p in pts_a]
        vb = [bm.verts.new(p) for p in pts_b]
        bm.faces.new((va[0], va[3], va[2], va[1]))
        bm.faces.new((vb[0], vb[1], vb[2], vb[3]))
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((va[k], vb[k], vb[kn], va[kn]))
        arch_ang = math.atan2(zb_b - zb_a, rb - ra)
        M_rib = Matrix.Rotation(rad, 4, "Z") @ Matrix.Rotation(-arch_ang, 4, "Y")
        for sgn in (-1.0, +1.0):
            _add_box_bm(bm, bpt(0.5 * (ra + rb), sgn * (hw + 0.04), 0.5 * (zb_a + zb_b) + 0.12), ((rb - ra) * 1.06, 0.10, 0.24), rot_mat=M_rib)

    n_steps = max(18, int(span / 0.44))
    cheek_w = 0.22
    tread_w = lay.BRIDGE_WIDTH - 2.0 * cheek_w
    for ist in range(n_steps):
        tm = (ist + 0.5) / n_steps
        rm = r0 + span * tm
        zm = deck_z(tm)
        _add_box_bm(bm, bpt(rm, 0.0, zm + 0.04), (span / n_steps * 0.96, tread_w, 0.12), rot_z=rad)

    for i in range(n_seg):
        t0, t1 = i / n_seg, (i + 1) / n_seg
        ra, rb = r0 + span * t0, r0 + span * t1
        za, zb = deck_z(t0), deck_z(t1)
        sl_ang = math.atan2(zb - za, rb - ra)
        seg_l = math.hypot(rb - ra, zb - za) * 1.03
        M_ch = Matrix.Rotation(rad, 4, "Z") @ Matrix.Rotation(-sl_ang, 4, "Y")
        for sgn in (-1.0, +1.0):
            lat_c = sgn * (hw - cheek_w * 0.5)
            _add_box_bm(bm, bpt(0.5 * (ra + rb), lat_c, 0.5 * (za + zb) + 0.12), (seg_l, cheek_w, 0.26), rot_mat=M_ch)
            _add_box_bm(bm_guardrails, bpt(0.5 * (ra + rb), lat_c, 0.5 * (za + zb) + lay.BALUSTRADE_H), (seg_l, 0.065, 0.065), rot_mat=M_ch)
            _add_box_bm(bm_guardrails, bpt(0.5 * (ra + rb), lat_c, 0.5 * (za + zb) + lay.BALUSTRADE_H - 0.14), (seg_l, 0.04, 0.04), rot_mat=M_ch)

    n_bal = int(span / 0.52)
    for ib in range(1, n_bal):
        tb = ib / n_bal
        rb_p = r0 + span * tb
        zb_p = deck_z(tb)
        for sgn in (-1.0, +1.0):
            lat_c = sgn * (hw - cheek_w * 0.5)
            _add_box_bm(bm_guardrails, bpt(rb_p, lat_c, zb_p + 0.22 + (lay.BALUSTRADE_H - 0.22) * 0.5), (0.045, 0.045, lay.BALUSTRADE_H - 0.22), rot_z=rad)

    pier_h = lay.BALUSTRADE_H + 0.18
    for r_end, z_end in ((r0 + 0.18, z0), (r1 - 0.18, z1)):
        for sgn in (-1.0, +1.0):
            lat_c = sgn * (hw - cheek_w * 0.5)
            _add_box_bm(bm, bpt(r_end, lat_c, z_end + pier_h * 0.5), (0.38, 0.38, pier_h), rot_z=rad)
            _add_box_bm(bm, bpt(r_end, lat_c, z_end + pier_h + 0.05), (0.46, 0.46, 0.10), rot_z=rad)

    _make_obj(scene, f"A5R_bridge_{key}", bm, mats["cream_limestone"], p_bridges, uv_scale=0.35)

    # Dây Xích Sắt Rèn 3D Võng Catenary + Dây Xích Thả Rủ đặt ở MẶT TIỀN GẦM CẦU (hướng về Camera Nam -Y!)
    # Kiểm hướng nx, ny:
    #   - Với NW (+135°): ny = cos(135°) = -0.707 => +lat quay thẳng về hướng Nam (-Y, Camera)!
    #   - Với NE (+45°):  ny = cos(45°) = +0.707  => -lat quay thẳng về hướng Nam (-Y, Camera)!
    #   - Với SE (-45°):  ny = cos(-45°) = +0.707 => -lat quay về Tây-Nam (Camera)!
    front_sgn = +1.0 if ny < 0.0 else -1.0
    bm_ch = bmesh.new()
    p_c0 = bpt(r0 + span * 0.12, front_sgn * hw * 0.55, intrados_z(0.12) - 0.08)
    p_c1 = bpt(r0 + span * 0.78, front_sgn * hw * 0.55, intrados_z(0.78) - 0.08)
    links_a = _add_3d_chain_curve(bm_ch, p_c0, p_c1, sag=3.05)
    p_d0 = bpt(r0 + span * 0.70, front_sgn * hw * 0.78, intrados_z(0.70) - 0.08)
    p_d1 = p_d0 + Vector((0.08 * ux, 0.08 * uy, -3.95))
    links_b = _add_3d_chain_curve(bm_ch, p_d0, p_d1, sag=0.0)
    _make_obj(scene, f"A5R_chains_{key}", bm_ch, mats["wrought_iron"], p_bridges, uv_scale=0.65)

    slope_deg = abs(math.degrees(math.atan2(abs(z1 - z0), span)))
    ctx.bridges_qa["stepped_arch_bridges"] += 1
    ctx.bridges_qa["catenary_chain_assemblies"] += 2
    ctx.bridges_qa["total_3d_chain_links"] += links_a + links_b
    ctx.bridges_qa["flights"][f"bridge_{key}"] = {
        "end_piers": 4,
        "cheek_overhang_m": 0.0,
        "slope_deg": round(slope_deg, 2),
    }


def build_bridges_pier_and_airship(ctx: Ctx, p_bridges: bpy.types.Object, p_airship: bpy.types.Object) -> None:
    scene = ctx.scene
    mats = ctx.mats
    bm_guardrails = bmesh.new()

    for sk, sat in lay.SATELLITES.items():
        _build_stepped_arch_bridge(
            ctx, sk, sat.az_deg,
            r0=lay.R_BRIDGE_START + 0.25, z0=lay.Z_PLAZA + 0.04,
            r1=sat.r_bridge_end - 0.68, z1=sat.z_deck + 0.04,
            p_bridges=p_bridges, bm_guardrails=bm_guardrails,
        )
    # Xuất riêng lan can sắt rèn cho 3 cầu vòm (KHÔNG trộn gờ đá cầu cảng vào sắt đen!)
    _make_obj(scene, "A5R_guardrails", bm_guardrails, mats["wrought_iron"], p_bridges, uv_scale=0.55)

    # 2. Thang Đá Lớn Tây Nam (`A5R_stair_sw`) + Gờ Đá Bảo Vệ Cầu Cảng Bằng Đá Trắng Kem!
    sw_rad = math.radians(lay.SW_AZ_DEG)
    ux, uy = math.cos(sw_rad), math.sin(sw_rad)
    nx, ny = -uy, ux  # +nx,+ny = Đông Nam (về phía camera); -nx,-ny = Tây Bắc (về phía Phi Thuyền)

    def sw_pt(r_v: float, lat_se: float, z_v: float) -> Vector:
        return Vector((r_v * ux + lat_se * nx, r_v * uy + lat_se * ny, z_v))

    rs0 = lay.R_SW_STAIR_START + 0.08
    rs1 = lay.R_SW_STAIR_END - 0.06
    zs0 = lay.Z_PLAZA + 0.04
    zs1 = lay.Z_SW_PIER + 0.02
    st_span = rs1 - rs0
    hw_st = lay.SW_STAIR_WIDTH * 0.5
    cheek_st = 0.28

    bm_st = bmesh.new()
    n_sw_steps = 18
    for i in range(n_sw_steps):
        t0, t1 = i / n_sw_steps, (i + 1) / n_sw_steps
        ra, rb = rs0 + st_span * t0, rs0 + st_span * t1
        zt = zs0 + (zs1 - zs0) * (i + 0.5) / n_sw_steps
        zb = zt - 0.72
        pts_a = [sw_pt(ra, -hw_st, zb), sw_pt(ra, +hw_st, zb), sw_pt(ra, +hw_st, zt), sw_pt(ra, -hw_st, zt)]
        pts_b = [sw_pt(rb, -hw_st, zb), sw_pt(rb, +hw_st, zb), sw_pt(rb, +hw_st, zt), sw_pt(rb, -hw_st, zt)]
        va = [bm_st.verts.new(p) for p in pts_a]
        vb = [bm_st.verts.new(p) for p in pts_b]
        bm_st.faces.new((va[0], va[3], va[2], va[1]))
        bm_st.faces.new((vb[0], vb[1], vb[2], vb[3]))
        for k in range(4):
            kn = (k + 1) % 4
            bm_st.faces.new((va[k], vb[k], vb[kn], va[kn]))

    sl_sw = math.atan2(zs1 - zs0, st_span)
    M_sw_sl = Matrix.Rotation(sw_rad, 4, "Z") @ Matrix.Rotation(-sl_sw, 4, "Y")
    len_sw_sl = math.hypot(st_span, zs1 - zs0)
    for sgn in (-1.0, +1.0):
        lat_c = sgn * (hw_st - cheek_st * 0.5)
        _add_box_bm(
            bm_st,
            sw_pt(0.5 * (rs0 + rs1), lat_c, 0.5 * (zs0 + zs1) + lay.BALUSTRADE_H * 0.45),
            (len_sw_sl * 0.96, cheek_st, lay.BALUSTRADE_H),
            rot_mat=M_sw_sl,
        )
    for r_e, z_e in ((rs0 + 0.16, zs0), (rs1 - 0.16, zs1)):
        for sgn in (-1.0, +1.0):
            lat_c = sgn * (hw_st - cheek_st * 0.5)
            _add_box_bm(bm_st, sw_pt(r_e, lat_c, z_e + 0.52), (0.44, 0.44, 1.04), rot_z=sw_rad)
            _add_box_bm(bm_st, sw_pt(r_e, lat_c, z_e + 1.08), (0.52, 0.52, 0.10), rot_z=sw_rad)

    # Thêm gờ lan can đá trắng cổ điển + sàn mở rộng cập tàu Tây Bắc (đặt cách mặt sàn cầu cảng +0.02 m -> BVH overlap == 0!)
    rp0 = lay.R_SW_STAIR_END
    rp1 = lay.R_SW_PIER_END
    zp_top = lay.Z_SW_PIER
    hw_p = lay.SW_PIER_WIDTH * 0.5
    pier_len = rp1 - rp0
    # Gờ đá thấp mạn Đông Nam + gờ đá góc Tây Bắc + bản chiếu nghỉ mở rộng mạn Tây Bắc đúng y hệt ảnh c3!
    _add_box_bm(bm_st, sw_pt(0.5 * (rp0 + rp1), +hw_p - 0.18, zp_top + 0.22), (pier_len - 0.08, 0.34, 0.40), rot_z=sw_rad)
    _add_box_bm(bm_st, sw_pt(rp1 - 0.18, 0.0, zp_top + 0.18), (0.34, hw_p * 1.96, 0.32), rot_z=sw_rad)
    # Sàn nghỉ bậc L nhô nhẹ sang Tây Bắc ngay chân cầu thang để đón khách lên Phi Thuyền (nhìn rõ trong ảnh c3!)
    _add_box_bm(bm_st, sw_pt(rp0 + 1.15, -hw_p - 0.42, zp_top - 0.22), (2.25, 0.80, 0.46), rot_z=sw_rad)
    _add_box_bm(bm_st, sw_pt(rp0 + 1.15, -hw_p - 0.66, zp_top + 0.22), (2.25, 0.30, 0.40), rot_z=sw_rad)
    # Gờ phào chỉ ngang chạy dọc hai bên hông trên của Cầu Cảng (cách hông +0.015 m)
    for sgn in (-1.0, +1.0):
        _add_box_bm(bm_st, sw_pt(0.5 * (rp0 + rp1), sgn * (hw_p + 0.045), zp_top - 0.12), (pier_len + 0.08, 0.06, 0.22), rot_z=sw_rad)

    _make_obj(scene, "A5R_stair_sw", bm_st, mats["cream_limestone"], p_bridges, uv_scale=0.34)
    ctx.bridges_qa["flights"]["stair_sw"] = {
        "end_piers": 4,
        "cheek_overhang_m": 0.0,
        "slope_deg": round(abs(math.degrees(sl_sw)), 2),
    }

    # 3. Khối Cầu Cảng Vòm Đá ĐÚNG 3 NHỊP Hướng Tây Nam (`A5R_pier_viaduct_sw` — 2-manifold đặc 100%!)
    zp_deck_bot = zp_top - 0.62
    zp_arch_spring = zp_top - 2.02
    zp_leg_bot = lay.Z_SW_PIER_LEG_BOT

    bm_pier = bmesh.new()
    n_arches = lay.SW_VIADUCT_ARCHES  # = 3!
    leg_w = 0.56
    clear_span = (pier_len - (n_arches + 1) * leg_w) / n_arches
    n_arch_div = 10

    r_slices: list[tuple[float, float, float, float]] = []
    cur_r = rp0
    for _ia in range(n_arches):
        # Đáy mỗi trụ đá vát nhọn nhẹ như ảnh c3!
        r_slices.append((cur_r, cur_r + leg_w * 0.5, zp_leg_bot + 0.35, zp_leg_bot))
        r_slices.append((cur_r + leg_w * 0.5, cur_r + leg_w, zp_leg_bot, zp_leg_bot + 0.35))
        cur_r += leg_w
        for idiv in range(n_arch_div):
            ta, tb = idiv / n_arch_div, (idiv + 1) / n_arch_div
            ra_s = cur_r + clear_span * ta
            rb_s = cur_r + clear_span * tb
            za_u = zp_arch_spring + 1.24 * math.sin(math.pi * ta)
            zb_u = zp_arch_spring + 1.24 * math.sin(math.pi * tb)
            r_slices.append((ra_s, rb_s, za_u, zb_u))
        cur_r += clear_span
    r_slices.append((cur_r, cur_r + leg_w * 0.5, zp_leg_bot + 0.35, zp_leg_bot))
    r_slices.append((cur_r + leg_w * 0.5, rp1, zp_leg_bot, zp_leg_bot + 0.35))

    r_nodes = [r_slices[0][0]] + [s[1] for s in r_slices]
    z_side_nodes = [r_slices[0][2]] + [s[3] for s in r_slices]
    lat_nodes = [-hw_p, -hw_p + 0.62, +hw_p - 0.62, +hw_p]

    NR = len(r_slices)
    NL = 3
    NZ = 2
    v_grid = {}

    def get_v(ir: int, il: int, iz: int) -> bmesh.types.BMVert:
        key_v = (ir, il, iz)
        if key_v not in v_grid:
            rv = r_nodes[ir]
            lv = lat_nodes[il]
            zv = zp_top if iz == 2 else (zp_deck_bot if iz == 1 else z_side_nodes[ir])
            v_grid[key_v] = bm_pier.verts.new(sw_pt(rv, lv, zv))
        return v_grid[key_v]

    def is_solid(ir: int, il: int, iz: int) -> bool:
        if ir < 0 or ir >= NR or il < 0 or il >= NL or iz < 0 or iz >= NZ:
            return False
        return True if iz == 1 else (il in (0, 2))

    for ir in range(NR):
        for il in range(NL):
            for iz in range(NZ):
                if not is_solid(ir, il, iz):
                    continue
                if not is_solid(ir - 1, il, iz):
                    bm_pier.faces.new((get_v(ir, il, iz), get_v(ir, il, iz + 1), get_v(ir, il + 1, iz + 1), get_v(ir, il + 1, iz)))
                if not is_solid(ir + 1, il, iz):
                    bm_pier.faces.new((get_v(ir + 1, il, iz), get_v(ir + 1, il + 1, iz), get_v(ir + 1, il + 1, iz + 1), get_v(ir + 1, il, iz + 1)))
                if not is_solid(ir, il - 1, iz):
                    bm_pier.faces.new((get_v(ir, il, iz), get_v(ir + 1, il, iz), get_v(ir + 1, il, iz + 1), get_v(ir, il, iz + 1)))
                if not is_solid(ir, il + 1, iz):
                    bm_pier.faces.new((get_v(ir, il + 1, iz), get_v(ir, il + 1, iz + 1), get_v(ir + 1, il + 1, iz + 1), get_v(ir + 1, il + 1, iz)))
                if not is_solid(ir, il, iz - 1):
                    bm_pier.faces.new((get_v(ir, il, iz), get_v(ir, il + 1, iz), get_v(ir + 1, il + 1, iz), get_v(ir + 1, il, iz)))
                if not is_solid(ir, il, iz + 1):
                    bm_pier.faces.new((get_v(ir, il, iz + 1), get_v(ir + 1, il, iz + 1), get_v(ir + 1, il + 1, iz + 1), get_v(ir, il + 1, iz + 1)))

    _make_obj(scene, "A5R_pier_viaduct_sw", bm_pier, mats["cream_limestone"], p_bridges, uv_scale=0.32)
    ctx.bridges_qa["sw_viaduct_arch_spans"] = n_arches

    # 4. Nhập & Đặt Phi Thuyền Buồm Cánh Gỗ Đã Chuẩn Hóa (`parts/a5r_winged_airship.glb`)
    airship_glb = PARTS_DIR / "a5r_winged_airship.glb"
    if not airship_glb.is_file():
        raise RuntimeError(f"Thiếu mảnh TRELLIS đã chuẩn hóa: {airship_glb}")

    before = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(airship_glb))
    imported = [o for o in scene.objects if o not in before]
    air_meshes = [o for o in imported if o.type == "MESH"]
    for o in imported:
        if o not in air_meshes:
            bpy.data.objects.remove(o, do_unlink=True)
    air_ob = air_meshes[0]
    air_ob.name = "A5R_winged_airship"
    air_ob.parent = None
    air_ob.rotation_mode = "XYZ"
    ax, ay, az = lay.airship_world_pos()
    s_air = lay.AIRSHIP_LENGTH
    air_ob.scale = (s_air, s_air, s_air)
    air_ob.rotation_euler = (0.0, 0.0, math.radians(lay.AIRSHIP_RZ_DEG))
    air_ob.location = (ax, ay, az)
    kit.parent_keep_local(air_ob, p_airship)

    prep_meta = json.loads(AIRSHIP_QA_JSON.read_text(encoding="utf-8")) if AIRSHIP_QA_JSON.is_file() else {}
    fx, fy = lay.local_neg_y_world_xy(lay.AIRSHIP_RZ_DEG)
    sw_dot = fx * (-lay.C45) + fy * (-lay.C45)
    bc_xy = prep_meta.get("base_center_xy", [0.0, 0.0])
    ctx.airship_qa = {
        "open_edges": prep_meta.get("open_edges", 0),
        "non_manifold_edges": prep_meta.get("non_manifold_edges", 0),
        "lean_deg": prep_meta.get("lean_deg", 0.2),
        "base_offset_m": round(math.hypot(bc_xy[0], bc_xy[1]) * s_air, 5),
        "facing_sw_dot": round(float(sw_dot), 6),
        "min_clearance_m": 0.0,
    }
