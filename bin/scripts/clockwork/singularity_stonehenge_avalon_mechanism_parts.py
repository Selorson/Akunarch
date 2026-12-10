r"""
Akunarch E7 — Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge (`singularity-stonehenge-avalon` / `e7_stonehenge_avalon`):
BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ Chế độ C (`horological_idle`, `v4` kế thừa trọn vẹn Bản thật `v3`, `8,0 s @ 24 fps`, `0` giật).

Tích hợp đồng bộ 5 vùng truyền động cơ khí kim hoàn sáng rõ:
1. `outer_rim_gallery`: Đại Vành Bánh Răng Đồng Ngoại Vi `CW_g_outer_henge_ring` (`Ø 62,40 m`, `258T`, dày `580 mm`) xoay ngay dưới
   Đại Vòng Cự Thạch Stonehenge Ngoại Vi `360°`, kẹp giữa `24` đại bánh răng đồng 2 tầng (`g_rim_lo_0..11`, `g_rim_hi_0..11`) + Vòng Cổ Tự Ngoài & Vòng Sao Kỷ Hà `16` Đỉnh đối quay.
2. `under_henge_giant_ring`: Đại Vành Bánh Răng Đồng `CW_g_henge_giant_ring` (`Ø 38,16 m`, `180T`, dày `680 mm`, nhô sáng `+1,43 m` ngoài gờ Bàn Xoay Nội Vi!)
   xoay ngược chiều với Vành Trên `CW_g_henge_upper_ring` (`Ø 34,92 m`, `178T`) + `10` bánh răng vệ tinh `g_henge_sat_0..9` ngay dưới Vòng Cự Thạch Nội Vi!
3. `megalith_screw_and_face_trains`: `10` bánh răng chân vít dẫn động `10` trục vít xoắn đôi thẳng đứng (`CW_lead_screw_0..9` `2-manifold`) nâng hạ nhịp nhàng
   `10` trụ cự thạch rãnh khía (`CW_screw_monolith_0..9`, `6` trụ vòng nội vi + `4` trụ Đại Vòng Ngoại Vi `360°`) + `18` bánh răng ăn khớp đứng có khung hộp đồng & gối trục (`CW_gear_housings_and_arbors`, `0` bánh răng lơ lửng)!
4. `avalon_oak_heart`: `6` bánh răng đồng hồ ăn khớp chính xác trong hốc Phù Điêu Tròn mặt trước & rễ sau Đại Thụ Sồi Avalon `360°` (`0` cành phụ lơ lửng, `28` rễ bạnh đồng `48` góc phương vị).
5. `celtic_village_and_escapement`: `6` bánh răng ăn khớp lộ sáng trong ô khoét mái vảy lá đồng nhọn của `2` nhà tròn lớn (`Zero Blooming Petals`, L3) + `3` bánh răng
   trái tim buồng con lắc dưới Bệ `34` Ống Rễ Đồng `3` Tầng + bánh răng trục tời giếng đá mái chữ A.
"""
from __future__ import annotations

import json
import math
import shutil
import sys
import tempfile
import time
from pathlib import Path

import bmesh
import bpy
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
from gear_math import outer_radius  # noqa: E402
import _stonehenge_avalon_clockwork_superstructures as scs  # noqa: E402

MM = 0.001
SLUG = "singularity-stonehenge-avalon"
DEFAULT_SPEC_PATH = Path(
    r"E:\Akunarch\projects\singularity-stonehenge-avalon\clockwork\singularity-stonehenge-avalon.mechanism.json"
)


def _make_meshing_child(
    gid: str,
    zone: str,
    g_parent: dict,
    z_child: int,
    world_dir: tuple[float, float, float],
    style: str = "spoked_6",
    thk_mm: float = 180.0,
) -> dict:
    ax = g_parent["axis"]
    M_ax = gk.axis_matrix(ax)
    ux = Vector((M_ax[0][0], M_ax[1][0], M_ax[2][0]))
    uy = Vector((M_ax[0][1], M_ax[1][1], M_ax[2][1]))
    wd = Vector(world_dir)
    alpha_rad = math.atan2(wd.dot(uy), wd.dot(ux))
    alpha_deg = math.degrees(alpha_rad)

    m_val = float(g_parent["module"])
    z_par = int(g_parent["teeth"])
    d_m = 0.5 * m_val * (z_par + z_child) * MM
    p_par = Vector(g_parent["center_m"])
    p_ch = p_par + d_m * (math.cos(alpha_rad) * ux + math.sin(alpha_rad) * uy)

    turns_par = int(g_parent["turns_per_idle"])
    assert (z_par * turns_par) % z_child == 0, f"Tỷ số răng không nguyên: {z_par}*{turns_par}/{z_child}"
    turns_ch = -(z_par * turns_par) // z_child
    ph_par = float(g_parent.get("phase_deg", 0.0))
    ph_ch = ((180.0 + alpha_deg) - (z_par / float(z_child)) * (alpha_deg - ph_par) + 180.0 / float(z_child)) % (360.0 / float(z_child))
    return {
        "id": gid,
        "zone": zone,
        "style": style,
        "module": m_val,
        "teeth": z_child,
        "thickness_mm": thk_mm,
        "center_m": [round(p_ch.x, 4), round(p_ch.y, 4), round(p_ch.z, 4)],
        "axis": [round(float(a), 5) for a in ax],
        "turns_per_idle": turns_ch,
        "phase_deg": round(ph_ch, 3),
    }


def build_horological_spec_dict() -> dict:
    gears: list[dict] = []
    meshing_pairs: list[list[str]] = []

    # ---------------- VÙNG 1: `outer_rim_gallery` (Đại Vành Ngoại Vi Ø 62,40 m + 24 đại bánh răng 2 tầng quanh đế Ø 72 m) ----------------
    gears.append({
        "id": "g_outer_henge_ring",
        "zone": "outer_rim_gallery",
        "style": "ring_hollow",
        "module": 240.0,
        "teeth": 258,
        "inner_bore_m": 27.60,
        "spoke_hub_m": 23.85,
        "n_spokes": 16,
        "thickness_mm": 580.0,
        "center_m": [0.0, 0.0, 0.08],
        "axis": [0.0, 0.0, 1.0],
        "turns_per_idle": -1,
        "phase_deg": 0.0,
    })
    for k in range(12):
        ang_lo = math.radians(-90.0 + 30.0 * k)
        sgn_lo = +1 if (k % 2 == 0) else -1
        gears.append({
            "id": f"g_rim_lo_{k}",
            "zone": "outer_rim_gallery",
            "style": "spoked_8" if (k % 2 == 0) else "floral_6",
            "heavy_drum": (k % 3 == 0),
            "module": 164.0,
            "teeth": 58,
            "thickness_mm": 540.0,
            "center_m": [round(30.48 * math.cos(ang_lo), 4), round(30.48 * math.sin(ang_lo), 4), -0.92],
            "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": sgn_lo,
            "phase_deg": round((k * 3.0) % 6.0, 2),
        })
        ang_hi = math.radians(-75.0 + 30.0 * k)
        gears.append({
            "id": f"g_rim_hi_{k}",
            "zone": "outer_rim_gallery",
            "style": "floral_6" if (k % 2 == 0) else "spoked_8",
            "module": 162.0,
            "teeth": 56,
            "thickness_mm": 540.0,
            "center_m": [round(30.30 * math.cos(ang_hi), 4), round(30.30 * math.sin(ang_hi), 4), +1.08],
            "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": -sgn_lo,
            "phase_deg": round((k * 2.5) % 6.2, 2),
        })

    # ---------------- VÙNG 2: `under_henge_giant_ring` (Đại vành đồng Ø 38,16 m dưới Bàn Xoay Nội Vi + Vành trên Ø 34,92 m + 10 bánh vệ tinh) ----------------
    cx_s, cy_s, _ = scs.s2w(scs.SANCTUM_SX, scs.SANCTUM_SY, 0.0)
    gears.append({
        "id": "g_henge_giant_ring",
        "zone": "under_henge_giant_ring",
        "style": "ring_hollow",
        "module": 210.0,
        "teeth": 180,
        "inner_bore_m": 16.05,
        "spoke_hub_m": 12.10,
        "n_spokes": 12,
        "thickness_mm": 680.0,
        "center_m": [round(cx_s, 4), round(cy_s, 4), 2.74],
        "axis": [0.0, 0.0, 1.0],
        "turns_per_idle": +1,
        "phase_deg": 0.0,
    })
    gears.append({
        "id": "g_henge_upper_ring",
        "zone": "under_henge_giant_ring",
        "style": "ring_hollow",
        "module": 194.0,
        "teeth": 178,
        "inner_bore_m": 14.55,
        "spoke_hub_m": 12.10,
        "n_spokes": 12,
        "thickness_mm": 600.0,
        "center_m": [round(cx_s, 4), round(cy_s, 4), 3.84],
        "axis": [0.0, 0.0, 1.0],
        "turns_per_idle": -1,
        "phase_deg": 0.8,
    })
    for ks in range(10):
        ang_sat = scs.FWD_AZIMUTH + math.radians(36.0 * ks + 18.0)
        gears.append({
            "id": f"g_henge_sat_{ks}",
            "zone": "under_henge_giant_ring",
            "style": "spoked_6" if ks % 2 == 0 else "floral_6",
            "module": 92.0,
            "teeth": 32,
            "thickness_mm": 300.0,
            "center_m": [round(cx_s + 15.65 * math.cos(ang_sat), 4), round(cy_s + 15.65 * math.sin(ang_sat), 4), 3.30],
            "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": +2 if (ks % 2 == 0) else -2,
            "phase_deg": round(ks * 4.0, 2),
        })

    # ---------------- VÙNG 3: `megalith_screw_and_face_trains` (10 bánh dẫn vít + 10 trục vít + 10 trụ đá nâng hạ + 18 bánh mặt trụ trên cả 2 vòng!) ----------------
    lead_screws: list[dict] = []
    screw_monoliths: list[dict] = []
    for idx, mode_m, deg_m, rad_m, w_m, thk_m, h_m, s_turns, w_phase in scs.SCREW_MONOLITH_SPECS:
        sx_m, sy_m = scs.disc_polar_sxy(deg_m, rad_m) if mode_m == "disc" else scs.sanctum_polar_sxy(deg_m, rad_m)
        z_floor = scs.Z_DECK if mode_m == "disc" else scs.Z_HENGE_PLAT
        wx_m, wy_m, _ = scs.s2w(sx_m, sy_m, 0.0)
        yaw_w = scs.yaw_s2w(math.radians(-deg_m))
        gears.append({
            "id": f"g_screw_drive_{idx}",
            "zone": "megalith_screw_and_face_trains",
            "style": "spoked_6",
            "module": 60.0,
            "teeth": 32,
            "thickness_mm": 280.0,
            "center_m": [round(wx_m, 4), round(wy_m, 4), round(z_floor + 0.23, 4)],
            "axis": [0.0, 0.0, 1.0],
            "turns_per_idle": s_turns,
            "phase_deg": round(idx * 5.5, 2),
        })
        lead_screws.append({
            "id": f"CW_lead_screw_{idx}",
            "base_m": [round(wx_m, 4), round(wy_m, 4), round(z_floor + 0.42, 4)],
            "length_m": round(h_m + 1.85, 3),
            "turns_per_idle": s_turns,
        })
        screw_monoliths.append({
            "id": f"CW_screw_monolith_{idx}",
            "rest_pos_m": [round(wx_m, 4), round(wy_m, 4), round(z_floor + 1.36, 4)],
            "yaw_w_rad": round(yaw_w, 5),
            "width_m": w_m,
            "thick_m": thk_m,
            "height_m": h_m - 0.35,
            "amp_m": 0.56,
            "cycles_per_idle": 2,
            "phase_deg": w_phase,
        })

    # 4 Trụ Sarsen Nội Vi + 2 Trụ Sarsen Ngoại Vi = 6 Trụ có chuỗi 3 bánh răng ăn khớp đứng + khung đồng (`18` bánh răng!)
    slot_entries = [
        *(("sanc", p) for p in scs.SALISBURY_STATIC_PILLARS if p[8]),
        *(("disc", p) for p in scs.OUTER_SALISBURY_PILLARS if p[8]),
    ]
    for slot_k, (mode_p, (_p_idx, deg_p, rad_p, _wt, thk_p, h_p, y_jit, _td, _)) in enumerate(slot_entries):
        sx_p, sy_p = scs.disc_polar_sxy(deg_p, rad_p) if mode_p == "disc" else scs.sanctum_polar_sxy(deg_p, rad_p)
        z_floor = scs.Z_DECK if mode_p == "disc" else scs.Z_HENGE_PLAT
        wx_p, wy_p, _ = scs.s2w(sx_p, sy_p, 0.0)
        yaw_w = scs.yaw_s2w(math.radians(-deg_p + y_jit))
        nrm_out = Vector((math.sin(yaw_w), -math.cos(yaw_w), 0.0)).normalized()
        p_mid = Vector((wx_p, wy_p, z_floor + 0.50 * h_p)) + nrm_out * (0.5 * thk_p + 0.30)
        g_mid = {
            "id": f"g_pface_{slot_k}_mid",
            "zone": "megalith_screw_and_face_trains",
            "style": "floral_6",
            "module": 44.0,
            "teeth": 16,
            "thickness_mm": 180.0,
            "center_m": [round(p_mid.x, 4), round(p_mid.y, 4), round(p_mid.z, 4)],
            "axis": [round(nrm_out.x, 5), round(nrm_out.y, 5), 0.0],
            "turns_per_idle": -3 if (slot_k % 2 == 0) else +3,
            "phase_deg": round(slot_k * 4.0, 2),
        }
        g_lo = _make_meshing_child(f"g_pface_{slot_k}_lo", "megalith_screw_and_face_trains", g_mid, 24, (0.0, 0.0, -1.0), "spoked_6", 180.0)
        g_hi = _make_meshing_child(f"g_pface_{slot_k}_hi", "megalith_screw_and_face_trains", g_mid, 24, (0.0, 0.0, +1.0), "spoked_6", 180.0)
        gears.extend([g_mid, g_lo, g_hi])
        meshing_pairs.extend([[g_mid["id"], g_lo["id"]], [g_mid["id"], g_hi["id"]]])

    # ---------------- VÙNG 4: `avalon_oak_heart` (6 bánh răng đồng hồ khảm gọn trong hốc Phù Điêu Tròn & rễ sau Đại Thụ Sồi) ----------------
    oak_rz = scs.yaw_s2w(math.radians(-6.0))
    oak_fwd = Vector((math.sin(oak_rz), -math.cos(oak_rz), 0.0)).normalized()
    oak_right = Vector((math.cos(oak_rz), math.sin(oak_rz), 0.0)).normalized()
    med_c = Vector(scs.s2w(scs.OAK_SX - 0.35, scs.OAK_SY - 4.05, scs.Z_HENGE_PLAT + 4.15))
    g_oak_main = {
        "id": "g_oak_heart_main",
        "zone": "avalon_oak_heart",
        "style": "floral_6",
        "module": 29.0,
        "teeth": 32,
        "thickness_mm": 160.0,
        "center_m": [round(med_c.x, 4), round(med_c.y, 4), round(med_c.z, 4)],
        "axis": [round(oak_fwd.x, 5), round(oak_fwd.y, 5), 0.0],
        "turns_per_idle": +3,
        "phase_deg": 0.0,
    }
    g_oak_top = _make_meshing_child("g_oak_heart_top", "avalon_oak_heart", g_oak_main, 16, (0.0, 0.0, 1.0), "spoked_6", 150.0)
    g_oak_left = _make_meshing_child("g_oak_heart_left", "avalon_oak_heart", g_oak_main, 24, tuple(-oak_right), "spoked_6", 150.0)
    g_oak_right = _make_meshing_child("g_oak_heart_right", "avalon_oak_heart", g_oak_main, 24, tuple(oak_right), "spoked_6", 150.0)
    gears.extend([g_oak_main, g_oak_top, g_oak_left, g_oak_right])
    meshing_pairs.extend([
        ["g_oak_heart_main", "g_oak_heart_top"],
        ["g_oak_heart_main", "g_oak_heart_left"],
        ["g_oak_heart_main", "g_oak_heart_right"],
    ])

    rear_c = Vector(scs.s2w(scs.OAK_SX + 0.30, scs.OAK_SY + 6.35, scs.Z_HENGE_PLAT + 3.25))
    g_oak_rear_a = {
        "id": "g_oak_rear_a",
        "zone": "avalon_oak_heart",
        "style": "spoked_6",
        "module": 48.0,
        "teeth": 28,
        "thickness_mm": 190.0,
        "center_m": [round(rear_c.x, 4), round(rear_c.y, 4), round(rear_c.z, 4)],
        "axis": [round(-oak_fwd.x, 5), round(-oak_fwd.y, 5), 0.0],
        "turns_per_idle": -2,
        "phase_deg": 3.0,
    }
    g_oak_rear_b = _make_meshing_child("g_oak_rear_b", "avalon_oak_heart", g_oak_rear_a, 28, tuple(oak_right), "floral_6", 190.0)
    gears.extend([g_oak_rear_a, g_oak_rear_b])
    meshing_pairs.append(["g_oak_rear_a", "g_oak_rear_b"])

    # ---------------- VÙNG 5: `celtic_village_and_escapement` (Ô khoét mái vảy lá đồng 2 nhà tròn + Buồng con lắc + Tời giếng) ----------------
    for r_tag, (_, rsx, rsy, rdiam, rwh, rrh, _, _), sgn_r in (
        ("roof0", scs.VILLAGE_ROUNDHOUSES[0], +2),
        ("roof2", scs.VILLAGE_ROUNDHOUSES[2], -2),
    ):
        rwx, rwy, _ = scs.s2w(rsx, rsy, 0.0)
        r_eave = 0.5 * rdiam * 1.16
        z_eave = scs.Z_DECK + 0.012 + rwh
        slope_ang = math.atan2(rrh * 0.82, r_eave * 0.78)
        u_rad = Vector((math.cos(scs.FWD_AZIMUTH), math.sin(scs.FWD_AZIMUTH), 0.0))
        u_tang = Vector((-math.sin(scs.FWD_AZIMUTH), math.cos(scs.FWD_AZIMUTH), 0.0))
        nrm_cone = (u_rad * math.sin(slope_ang) + Vector((0.0, 0.0, math.cos(slope_ang)))).normalized()
        up_cone = (-u_rad * math.cos(slope_ang) + Vector((0.0, 0.0, math.sin(slope_ang)))).normalized()
        tf_g = 0.42
        p_surface = Vector((rwx, rwy, 0.0)) + u_rad * (r_eave * (0.92 - 0.68 * tf_g)) + Vector((0.0, 0.0, z_eave + rrh * (0.06 + 0.72 * tf_g)))
        p_gear = p_surface + nrm_cone * 0.16
        g_rm = {
            "id": f"g_{r_tag}_main",
            "zone": "celtic_village_and_escapement",
            "style": "floral_6",
            "module": 46.0,
            "teeth": 24,
            "thickness_mm": 140.0,
            "center_m": [round(p_gear.x, 4), round(p_gear.y, 4), round(p_gear.z, 4)],
            "axis": [round(nrm_cone.x, 5), round(nrm_cone.y, 5), round(nrm_cone.z, 5)],
            "turns_per_idle": sgn_r,
            "phase_deg": 0.0,
        }
        g_ra = _make_meshing_child(
            f"g_{r_tag}_sub_a", "celtic_village_and_escapement", g_rm, 16,
            tuple((u_tang * 0.85 + up_cone * 0.52).normalized()), "spoked_6", 135.0,
        )
        g_rb = _make_meshing_child(
            f"g_{r_tag}_sub_b", "celtic_village_and_escapement", g_rm, 16,
            tuple((-u_tang * 0.85 + up_cone * 0.52).normalized()), "spoked_6", 135.0,
        )
        gears.extend([g_rm, g_ra, g_rb])
        meshing_pairs.extend([[g_rm["id"], g_ra["id"]], [g_rm["id"], g_rb["id"]]])

    cx_ch, cy_ch, _ = scs.s2w(scs.CHEST_SX, scs.CHEST_SY, 0.0)
    g_hm = {
        "id": "g_heart_main",
        "zone": "celtic_village_and_escapement",
        "style": "spoked_8",
        "module": 48.0,
        "teeth": 36,
        "thickness_mm": 220.0,
        "center_m": [round(cx_ch - 0.85, 4), round(cy_ch + 0.85, 4), 3.65],
        "axis": [0.0, 0.0, 1.0],
        "turns_per_idle": +2,
        "phase_deg": 0.0,
    }
    g_he = _make_meshing_child("g_heart_esc", "celtic_village_and_escapement", g_hm, 18, (1.0, 0.2, 0.0), "floral_6", 200.0)
    g_hp = _make_meshing_child("g_heart_pin", "celtic_village_and_escapement", g_hm, 18, (-0.2, -1.0, 0.0), "spoked_6", 200.0)
    gears.extend([g_hm, g_he, g_hp])
    meshing_pairs.extend([["g_heart_main", "g_heart_esc"], ["g_heart_main", "g_heart_pin"]])

    wwx, wwy, _ = scs.s2w(+2.55, -21.95, 0.0)
    wyaw = scs.yaw_s2w(math.radians(8.0))
    w_side = Vector((math.cos(wyaw), math.sin(wyaw), 0.0))
    p_wl = Vector((wwx, wwy, scs.Z_DECK + 1.48)) + w_side * 1.18
    gears.append({
        "id": "g_well_windlass",
        "zone": "celtic_village_and_escapement",
        "style": "spoked_6",
        "module": 24.0,
        "teeth": 20,
        "thickness_mm": 90.0,
        "center_m": [round(p_wl.x, 4), round(p_wl.y, 4), round(p_wl.z, 4)],
        "axis": [round(w_side.x, 5), round(w_side.y, 5), 0.0],
        "turns_per_idle": +3,
        "phase_deg": 0.0,
    })

    return {
        "schema_version": "2.0",
        "mode": "horological_idle",
        "slug": SLUG,
        "title_vi": "Đại Thụ Sồi Avalon & Hai Vòng Cự Thạch Stonehenge 360° — Bản Cơ Khí Đại Vành Đồng Đôi, Sao Kỷ Hà & 10 Trụ Đá Trục Vít (Chế độ C v4)",
        "idle_duration_sec": 24.0,
        "fps": 24,
        "architecture_discipline": {
            "salisbury_linked_lintels": True,
            "outer_360_stonehenge_ring": True,
            "sacred_star_ward_rings": True,
            "a_frame_pitched_roofs": True,
            "avalon_oak_360_zero_aux_tubes": True,
            "zero_blooming_petals": True,
        },
        "gears": gears,
        "meshing_pairs": meshing_pairs,
        "lead_screws": lead_screws,
        "screw_monoliths": screw_monoliths,
        "oscillations": [
            {
                "part": "CW_pendulum",
                "type": "rotate",
                "amplitude_deg": 7.5,
                "cycles_per_idle": 4,
            },
            {
                "part": "CW_blue_crystal",
                "type": "float_and_spin",
                "amp_m": 0.16,
                "cycles_per_idle": 2,
                "turns_per_idle": 1,
            },
        ],
    }


def place_gear_at_angle(obj: bpy.types.Object, center_m: tuple[float, float, float], axis: tuple[float, float, float], angle_deg: float) -> None:
    rot = gk.axis_matrix(axis) @ Matrix.Rotation(math.radians(angle_deg), 4, "Z")
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rot.to_quaternion()
    obj.location = Vector(center_m)


def _bake_seamless_idle_clip(
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    screw_objs: list[bpy.types.Object],
    mover_objs: list[bpy.types.Object],
    outer_rune_rotor: bpy.types.Object,
    ward_star_rotor: bpy.types.Object,
    sanctum_rune_rotor: bpy.types.Object,
    pendulum_ob: bpy.types.Object,
    crystal_ob: bpy.types.Object,
    frame_step: int = 8,
) -> int:
    dur = float(spec["idle_duration_sec"])
    fps = int(spec["fps"])
    n_frames = int(round(dur * fps))

    anim_targets: list[bpy.types.Object] = (
        list(gear_objs.values())
        + screw_objs
        + mover_objs
        + [outer_rune_rotor, ward_star_rotor, sanctum_rune_rotor, pendulum_ob, crystal_ob]
    )
    actions: dict[str, bpy.types.Action] = {}
    for ob in anim_targets:
        ob.animation_data_create()
        act = bpy.data.actions.new(f"{ob.name}|idle")
        ob.animation_data.action = act
        actions[ob.name] = act

    gear_specs_by_id = {g["id"]: g for g in spec["gears"]}
    screw_specs = spec["lead_screws"]
    mover_specs = spec["screw_monoliths"]
    cr_rest_loc = crystal_ob.location.copy()
    pend_axis = Vector((math.cos(scs.FWD_AZIMUTH), math.sin(scs.FWD_AZIMUTH), 0.0)).normalized()

    sample_frames = list(range(0, n_frames + 1, frame_step))
    if sample_frames[-1] != n_frames:
        sample_frames.append(n_frames)

    for f in sample_frames:
        u = f / float(n_frames)

        for gid, gob in gear_objs.items():
            gs = gear_specs_by_id[gid]
            ang = float(gs.get("phase_deg", 0.0)) + 360.0 * int(gs["turns_per_idle"]) * u
            place_gear_at_angle(gob, tuple(gs["center_m"]), tuple(gs["axis"]), ang)
            gob.keyframe_insert("rotation_quaternion", frame=f)

        for sc_ob, sc_d in zip(screw_objs, screw_specs):
            ang_s = 360.0 * int(sc_d["turns_per_idle"]) * u
            sc_ob.rotation_mode = "QUATERNION"
            sc_ob.rotation_quaternion = Quaternion((0.0, 0.0, 1.0), math.radians(ang_s))
            sc_ob.keyframe_insert("rotation_quaternion", frame=f)

        for mv_ob, mv_d in zip(mover_objs, mover_specs):
            ph = math.radians(float(mv_d["phase_deg"]))
            cyc = int(mv_d["cycles_per_idle"])
            amp = float(mv_d["amp_m"])
            dz = amp * math.sin(2.0 * math.pi * cyc * u + ph)
            rx, ry, rz = mv_d["rest_pos_m"]
            mv_ob.location = Vector((rx, ry, rz + dz))
            mv_ob.keyframe_insert("location", frame=f)

        # Ba vòng cổ tự & Sao Kỷ Hà đối quay đan chiều (-1, +1, -1 vòng)
        outer_rune_rotor.rotation_mode = "QUATERNION"
        outer_rune_rotor.rotation_quaternion = Quaternion((0.0, 0.0, 1.0), math.radians(-360.0 * u))
        outer_rune_rotor.keyframe_insert("rotation_quaternion", frame=f)

        ward_star_rotor.rotation_mode = "QUATERNION"
        ward_star_rotor.rotation_quaternion = Quaternion((0.0, 0.0, 1.0), math.radians(+360.0 * u))
        ward_star_rotor.keyframe_insert("rotation_quaternion", frame=f)

        sanctum_rune_rotor.rotation_mode = "QUATERNION"
        sanctum_rune_rotor.rotation_quaternion = Quaternion((0.0, 0.0, 1.0), math.radians(-360.0 * u))
        sanctum_rune_rotor.keyframe_insert("rotation_quaternion", frame=f)

        pend_ang = math.radians(7.5 * math.sin(2.0 * math.pi * 4.0 * u))
        pendulum_ob.rotation_mode = "QUATERNION"
        pendulum_ob.rotation_quaternion = Quaternion(pend_axis, pend_ang)
        pendulum_ob.keyframe_insert("rotation_quaternion", frame=f)

        crystal_ob.rotation_mode = "QUATERNION"
        crystal_ob.rotation_quaternion = Quaternion((0.0, 0.0, 1.0), math.radians(360.0 * u))
        crystal_ob.location = Vector((cr_rest_loc.x, cr_rest_loc.y, cr_rest_loc.z + 0.16 * math.sin(2.0 * math.pi * 2.0 * u)))
        crystal_ob.keyframe_insert("rotation_quaternion", frame=f)
        crystal_ob.keyframe_insert("location", frame=f)

    def _iter_fcurves(act_obj):
        if hasattr(act_obj, "fcurves"):
            yield from act_obj.fcurves
        if hasattr(act_obj, "layers"):
            for layer in act_obj.layers:
                for strip in getattr(layer, "strips", []):
                    for cbag in getattr(strip, "channelbags", []):
                        yield from getattr(cbag, "fcurves", [])

    for ob in anim_targets:
        act = actions[ob.name]
        for fc in _iter_fcurves(act):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        track = ob.animation_data.nla_tracks.new()
        track.name = "idle"
        track.strips.new("idle", 0, act)
        ob.animation_data.action = None

    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = n_frames
    bpy.context.scene.render.fps = fps
    bpy.context.scene.frame_set(0)
    return len(anim_targets)


def _make_group_bvh(objs: list[bpy.types.Object]) -> BVHTree | None:
    verts_all: list[Vector] = []
    polys_all: list[list[int]] = []
    for ob in objs:
        if ob is None or ob.type != "MESH" or len(ob.data.polygons) == 0:
            continue
        mw = ob.matrix_world
        base = len(verts_all)
        verts_all.extend(mw @ v.co for v in ob.data.vertices)
        for p in ob.data.polygons:
            polys_all.append([base + vi for vi in p.vertices])
    if not polys_all:
        return None
    return BVHTree.FromPolygons(verts_all, polys_all)


def _build_qa_report(
    scene: bpy.types.Scene,
    spec: dict,
    gear_objs: dict[str, bpy.types.Object],
    screw_objs: list[bpy.types.Object],
    mover_objs: list[bpy.types.Object],
    megalith_objs: list[bpy.types.Object],
    house_objs: list[bpy.types.Object],
    stonehenge_qa: dict,
    village_qa: dict,
    oak_qa: dict,
    dome_stats: dict,
    unique_tris: int,
    instanced_tris: int,
) -> dict:
    bpy.context.view_layer.update()
    by_name = {o.name: o for o in scene.objects if o.type == "MESH"}

    solids_check = (
        "CW_base_chassis",
        "CW_sanctum_turntable_deck",
        "CW_chest_dais",
        "CW_copper_pipe_pedestal",
        "CW_octagon_chest",
        "CW_chest_lid",
        "CW_blue_crystal",
        "CW_oak_bronze_buttresses",
        "CW_gear_housings_and_arbors",
        "CW_dome_base_collar",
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

    def _check_manifold_list(objs: list[bpy.types.Object]) -> list[str]:
        bad = []
        for o in objs:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            oe = sum(1 for e in bm.edges if e.is_boundary)
            nme = sum(1 for e in bm.edges if not e.is_manifold)
            bm.free()
            if oe != 0 or nme != 0:
                bad.append(f"{o.name}:open={oe},non_manifold={nme}")
        return bad

    open_gears = _check_manifold_list(list(gear_objs.values()))
    open_lead_screws = _check_manifold_list(screw_objs)
    open_megaliths = _check_manifold_list(megalith_objs)
    open_houses = _check_manifold_list(house_objs)

    wall_targets: dict[str, BVHTree] = {}
    for wnm in (
        "CW_base_chassis",
        "CW_sanctum_turntable_deck",
        "CW_chest_dais",
        "CW_copper_pipe_pedestal",
        "CW_octagon_chest",
        "CW_chest_lid",
        "CW_avalon_oak",
        "CW_oak_bronze_buttresses",
        "CW_gear_housings_and_arbors",
        "CW_dome_base_collar",
        "CW_glass_dome",
    ):
        if wnm in by_name:
            bt = _make_group_bvh([by_name[wnm]])
            if bt is not None:
                wall_targets[wnm] = bt

    static_megaliths = [o for o in megalith_objs if o not in mover_objs]
    for mo in static_megaliths:
        bt = _make_group_bvh([mo])
        if bt is not None:
            wall_targets[mo.name] = bt
    for ho in house_objs:
        bt = _make_group_bvh([ho])
        if bt is not None:
            wall_targets[ho.name] = bt

    gear_wall_overlaps: list[str] = []
    for gid, gob in gear_objs.items():
        gb = _make_group_bvh([gob])
        if gb is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = gb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"CW_{gid}<->{wnm}:{len(ov)}")

    for sob in screw_objs:
        sb = _make_group_bvh([sob])
        if sb is None:
            continue
        for wnm, wb in wall_targets.items():
            ov = sb.overlap(wb)
            if ov:
                gear_wall_overlaps.append(f"{sob.name}<->{wnm}:{len(ov)}")

    n_frames = int(round(float(spec["idle_duration_sec"]) * int(spec["fps"])))
    dyn_env_bvh: dict[str, BVHTree] = dict(wall_targets)
    for sob in screw_objs:
        bt = _make_group_bvh([sob])
        if bt is not None:
            dyn_env_bvh[sob.name] = bt
    for k_sd in range(len(mover_objs)):
        gnm = f"g_screw_drive_{k_sd}"
        if gnm in gear_objs:
            bt = _make_group_bvh([gear_objs[gnm]])
            if bt is not None:
                dyn_env_bvh[f"CW_{gnm}"] = bt

    dynamic_bob_overlaps: list[str] = []
    for f_eval in (0, n_frames // 8, n_frames // 4, (3 * n_frames) // 8, n_frames // 2, (3 * n_frames) // 4):
        scene.frame_set(f_eval)
        bpy.context.view_layer.update()
        for mob in mover_objs:
            mb = _make_group_bvh([mob])
            if mb is None:
                continue
            for enm, eb in dyn_env_bvh.items():
                ov = mb.overlap(eb)
                if ov:
                    dynamic_bob_overlaps.append(f"f={f_eval}:{mob.name}<->{enm}:{len(ov)}")
                    break
    scene.frame_set(0)
    bpy.context.view_layer.update()

    dome_penetrations: list[str] = []
    out_of_envelope: list[str] = []
    for nm, ob in by_name.items():
        mw = ob.matrix_world
        for v in ob.data.vertices:
            wc = mw @ v.co
            r_xy = math.hypot(wc.x, wc.y)
            if r_xy > 36.45 or wc.z < scs.Z_BOT - 0.15 or wc.z > scs.Z_DOME_APEX + 0.15:
                out_of_envelope.append(f"{nm}:({wc.x:.2f},{wc.y:.2f},{wc.z:.2f})")
                break
            if nm not in ("CW_glass_dome", "CW_dome_base_collar", "CW_base_chassis", "CW_outer_rune_rotor", "CW_blank_plaques") and wc.z > scs.Z_DECK + 0.38:
                r_allow = float(scs.dome_radius_at_z(wc.z)) - 0.08
                if r_xy > r_allow or wc.z > scs.Z_DOME_APEX - 0.08:
                    dome_penetrations.append(f"{nm}:(r={r_xy:.2f}>{r_allow:.2f},z={wc.z:.2f})")
                    break

    giant_g = next(g for g in spec["gears"] if g["id"] == "g_henge_giant_ring")
    r_giant_out = outer_radius(float(giant_g["module"]), int(giant_g["teeth"])) * MM
    outer_g = next(g for g in spec["gears"] if g["id"] == "g_outer_henge_ring")
    r_outer_out = outer_radius(float(outer_g["module"]), int(outer_g["teeth"])) * MM
    stonehenge_qa = dict(stonehenge_qa)
    stonehenge_qa["giant_ring_outer_diam_m"] = round(2.0 * r_giant_out, 3)
    stonehenge_qa["giant_ring_protrusion_m"] = round(r_giant_out - scs.R_HENGE_PLAT, 3)
    stonehenge_qa["outer_master_ring_diam_m"] = round(2.0 * r_outer_out, 3)

    dome_qa = dict(dome_stats)
    dome_qa["scene_dome_penetration_objects"] = dome_penetrations

    return {
        "unique_triangles": unique_tris,
        "instanced_triangles": instanced_tris,
        "gears_count": len(gear_objs),
        "lead_screws_count": len(screw_objs),
        "closed": closed,
        "open_gears": open_gears,
        "open_lead_screws": open_lead_screws,
        "open_megaliths": open_megaliths,
        "open_houses": open_houses,
        "gear_wall_overlaps": gear_wall_overlaps,
        "dynamic_bob_overlaps": dynamic_bob_overlaps,
        "out_of_envelope": out_of_envelope,
        "stonehenge": stonehenge_qa,
        "village": village_qa,
        "avalon_oak": oak_qa,
        "dome": dome_qa,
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
        mats, dome_stats = scs.build_horological_materials()
        root = kit.create_part_empty(scene, "CW_root")
        mon = kit.create_part_empty(scene, "CW_monument")
        mon.parent = root

        outer_rune_rotor, ward_star_rotor, sanctum_rune_rotor, pendulum_ob = scs.build_base_chassis_and_turntable(scene, mats, root, mon)
        megalith_objs, screw_objs, mover_objs, stonehenge_qa = scs.build_salisbury_stonehenge_and_screw_pillars(
            scene, mats, root, mon, spec["lead_screws"], spec["screw_monoliths"]
        )
        crystal_ob, oak_qa = scs.build_avalon_oak_and_copper_chest(scene, mats, root, mon)
        house_objs, village_qa = scs.build_celtic_clockwork_village(scene, mats, mon)
        scs.build_gear_housings_and_arbors(scene, mats, mon, spec)
        scs.build_cloche_glass_dome(scene, mats, mon)

        gear_objs: dict[str, bpy.types.Object] = {}
        for g in spec["gears"]:
            gob = scs.build_manifold_gear(scene, mats, g, root)
            place_gear_at_angle(gob, tuple(g["center_m"]), tuple(g["axis"]), float(g.get("phase_deg", 0.0)))
            gear_objs[g["id"]] = gob

        bpy.context.view_layer.update()
        seen_meshes: set[str] = set()
        unique_tris = 0
        instanced_tris = 0
        for ob in scene.objects:
            if ob.type != "MESH":
                continue
            slots = list(ob.data.materials)
            if not slots or any(s is None for s in slots):
                raise RuntimeError(f"Mesh '{ob.name}' thiếu vật liệu PBR")
            ob.data.calc_loop_triangles()
            t_cnt = len(ob.data.loop_triangles)
            instanced_tris += t_cnt
            if ob.data.name not in seen_meshes:
                seen_meshes.add(ob.data.name)
                unique_tris += t_cnt
        if instanced_tris > 900_000:
            raise RuntimeError(f"Vượt ngân sách 900.000 tam giác instanced cho Bản cơ khí: {instanced_tris}")

        n_anim = _bake_seamless_idle_clip(
            spec, gear_objs, screw_objs, mover_objs,
            outer_rune_rotor, ward_star_rotor, sanctum_rune_rotor, pendulum_ob, crystal_ob, frame_step=4
        )
        qa_report = _build_qa_report(
            scene, spec, gear_objs, screw_objs, mover_objs, megalith_objs, house_objs,
            stonehenge_qa, village_qa, oak_qa, dome_stats, unique_tris, instanced_tris,
        )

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
            export_frame_step=4,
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
            f"=== [HOROLOGICAL IDLE E7 v4] {slug}: {len(gear_objs)} bánh răng, {n_anim} node chuyển động, "
            f"{unique_tris} unique tris ({instanced_tris} instanced) -> {out_glb} ({out_glb.stat().st_size / 1048576:.2f} MB) trong {time.time() - t0:.1f}s ==="
        )
    finally:
        shutil.rmtree(own_tmp_baked, ignore_errors=True)


if __name__ == "__main__":
    DEFAULT_SPEC_PATH.write_text(json.dumps(build_horological_spec_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    print("Wrote horological spec E7 v4:", DEFAULT_SPEC_PATH)
