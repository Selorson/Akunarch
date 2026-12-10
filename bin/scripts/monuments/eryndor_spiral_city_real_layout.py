r"""
Bố cục Địa Hình Núi Đá Đen Tự Nhiên (`v3` — Organic Alpine Massif), 4 Cầu – 4 Cổng Đá Sát Vách Núi – 4 Nhà Canh Gác,
Tuyến Đường Bậc Đá Xoắn Ốc Bám Địa Hình Sườn Núi (`CCW` Chiêm Tinh – Phong Thủy `1,55 vòng`),
và Cụm Làng Tudor Thưa Thoáng Tự Nhiên (`10` nhà dân + `4` nhà canh gác = `14` công trình)
cho Bản Thật Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (`e1_eryndor_spiral_city` / `eryndor-spiral-city`).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

# ---------------- Hằng số kích thước chuẩn (m, Blender Z-up) ----------------
BASE_HALF = 32.00           # Thân bệ đá vuông 64.0 x 64.0 m
CORNICE_HALF = 32.85        # Gờ vát trên & đế 3 bậc 65.7 x 65.7 m
Z_PLINTH_BOT = 0.00
Z_PLINTH_TOP = 6.28
ENVELOPE_HALF_XY = 33.40    # Bao giới hạn kiểm tràn sa bàn

# 1. Vành Tường Thành Phòng Thủ Vòng Ngoài (`36` vòm mù mịn, 0 nhà dân đè lên!)
R_OUTER_WALL_OUT = 30.10
R_OUTER_WALL_IN = 28.10
Z_OUTER_WALK = 12.15
N_OUTER_BLIND_ARCHES = 36

# 2. Hào Nước Xanh Ngọc Đóng Băng & 4 Cầu Vòm Đá Đông · Tây · Nam · Bắc
R_CANAL_OUT = 28.10
R_CANAL_IN = 24.60
Z_CANAL_BED = 10.10
Z_CANAL_ICE = 11.58
N_ICE_FLOES = 36

THETA_HERO_DEG = -45.0
CARDINAL_GATES: tuple[tuple[str, float], ...] = (
    ("south", -45.0),       # Tiền cảnh chính diện (Nam — Đông Chí)
    ("east",  +45.0),       # Cánh phải (Đông — Xuân Phân / Tả Thanh Long)
    ("north", +135.0),      # Hậu cảnh (Bắc — Hạ Chí / Huyền Vũ)
    ("west",  -135.0),      # Cánh trái (Tây — Thu Phân / Hữu Bạch Hổ)
)
GATE_DEGS: tuple[float, ...] = (-45.0, +45.0, +135.0, -135.0)
Z_LOWER_QUAY = 12.15

# 3. Tuyến Đường Bậc Đá Xoắn Ốc Tự Nhiên Bám Triền Núi (`CCW` từ chân núi lên thẳng Sân Đỉnh Tháp!)
# Bắt đầu từ chân núi Tây Bắc (`PHI_TRAIL_START = -198°` = `+162°`, `R = 18.60 m`, `z = 12.18 m`),
# uốn lượn tự nhiên `550°` (`1,53 vòng` ngược chiều kim đồng hồ — chiều Hoàng Đạo & Tả Thanh Long)
# bám theo triền núi đá đen tuyết phủ tới Sân Tròn Đỉnh (`PHI_TRAIL_END = +352°` = `-8°`, `R = 8.42 m`, `z = 29.52 m`)!
PHI_TRAIL_START = -208.0
PHI_TRAIL_END = +366.5      # Tổng góc mở = 574.5° (ôm trọn tới trụ phải `+6.5°` của Cổng Sân Đỉnh!)
R_TRAIL_START = 18.25
R_TRAIL_END = 8.08

# 4. Sân Tròn Đỉnh Núi Tuyết & Tháp Đồng Hồ Thiên Văn Eryndor P0
R_SUMMIT_PLAZA = 8.15
Z_SUMMIT_PLAZA = 29.52
SUMMIT_GATE_LEFT_DEG = -19.5
SUMMIT_GATE_RIGHT_DEG = +6.5
SUMMIT_ENTRY_DEG = -6.5     # Tâm cổng Sân Đỉnh rộng 3.60m (`-19.5° .. +6.5°`) đón thẳng lối lên vào cửa Tháp!
PEAK_NE_DEG = +48.0
Z_PEAK_NE = 38.60

TOWER_SCALE = 0.80
Z_TOWER_APEX_EXPECTED = Z_SUMMIT_PLAZA + 27.05 * TOWER_SCALE  # ~ 51.16 m
BALUSTRADE_H = 0.88


def wrap_deg(deg: float) -> float:
    """Đưa góc (độ) về [-180, +180)."""
    return (deg + 180.0) % 360.0 - 180.0


def ang_diff_deg(a: float, b: float) -> float:
    return abs(wrap_deg(a - b))


def trail_pose(u: float) -> tuple[float, float, float]:
    """
    Trả về `(phi_deg, radius_m, z_m)` của Tuyến Đường Bậc Đá Xoắn Ốc Tự Nhiên Bám Triền Núi (`u in [0, 1]`):
    - `u = 0.0`: `(phi = -198° [+162°], R = 18.40 m, z = 12.18 m)` — khởi đầu êm từ chân núi Tây Bắc!
    - `u ~ 0.11`: qua vách trên Cổng Tây (`-135°`, `R = 17.05 m, z = 15.10 m`)
    - `u ~ 0.28`: qua mặt tiền trên Cổng Nam (`-45°`, `R = 15.30 m, z = 17.65 m`)
    - `u ~ 0.44`: qua vách trên Cổng Đông (`+45°`, `R = 13.75 m, z = 20.40 m`)
    - `u ~ 0.61`: qua vách trên Cổng Bắc (`+135°`, `R = 12.15 m, z = 23.25 m`)
    - `u ~ 0.78`: uốn qua triền núi Tây – Nam (`-110°..-45°`, `R = 10.50 m, z = 26.10 m`)
    - `u = 1.0`: `(phi = +352° [-8°], R = 8.42 m, z = 29.52 m)` — cập thẳng vào cổng Sân Tròn Đỉnh trước cửa Tháp!
    Có uốn lượn địa hình nhẹ nhàng (`±0.35 m` theo bán kính) để đường mòn mềm mại tự nhiên, KHÔNG cứng như thước kẻ!
    """
    uc = max(0.0, min(1.0, float(u)))
    phi = PHI_TRAIL_START + (PHI_TRAIL_END - PHI_TRAIL_START) * uc
    # Đường cong lũy thừa mượt `p_curve` tăng đơn điệu nghiêm ngặt (`dp/du > 0`), đoạn cuối `u >= 0.94` vuốt êm vào Sân Đỉnh!
    p_raw = ((uc + 0.02) ** 0.70 - (0.02 ** 0.70)) / ((1.02 ** 0.70) - (0.02 ** 0.70))
    if uc <= 0.94:
        p_z = 0.996 * (p_raw / (((0.94 + 0.02) ** 0.70 - (0.02 ** 0.70)) / ((1.02 ** 0.70) - (0.02 ** 0.70))))
    else:
        p_z = 0.996 + 0.004 * ((uc - 0.94) / 0.06)
    end_taper = math.sin(math.pi * min(1.0, uc / 0.93)) if uc < 0.93 else 0.0
    organic_wiggle = 0.28 * math.sin(uc * math.pi * 7.0 + 0.6) * end_taper
    # Đoạn `uc in [0.94, 1.00]` (`-28° .. +6.5°`) khép mượt bán kính ngoài để lan can nối khít 0.000mm vào trụ cổng `+6.5°`!
    r_base = R_TRAIL_START + (8.52 - R_TRAIL_START) * p_raw + organic_wiggle
    if uc > 0.94:
        t_end = (uc - 0.94) / 0.06
        t_es = t_end * t_end * (3.0 - 2.0 * t_end)
        r = r_base * (1.0 - t_es) + (R_SUMMIT_PLAZA - 0.22 - 0.89) * t_es
    else:
        r = r_base
    z0_tr = Z_LOWER_QUAY + 0.18
    z = z0_tr + (Z_SUMMIT_PLAZA - z0_tr) * p_z
    return phi, r, z


def trail_bedrock_bot_z(u: float) -> float:
    """
    Cao độ đáy khối đá đặc dưới `ESR_mountain_trail`:
    - Đoạn dưới (`u <= 0.22`): đặc kín xuống mặt sân (`z = 12.14 m`, lấp sạch 100% gầm đường).
    - Toàn tuyến trên (`u > 0.22`): ăn sâu `0.88 m` vào trong vai núi bên dưới (`0` khe hở mép ngoài, `0` chạm mái nhà dưới!).
    """
    uc = max(0.0, min(1.0, float(u)))
    _, _, z_t = trail_pose(uc)
    z_ground = Z_LOWER_QUAY - 0.01
    if uc <= 0.22:
        return z_ground
    t_b = min(1.0, (uc - 0.22) / 0.12)
    t_sm = t_b * t_b * (3.0 - 2.0 * t_b)
    return max(z_ground, z_ground * (1.0 - t_sm) + (z_t - 0.88) * t_sm)


N_TRAIL_RAIL_POSTS = 47
LAMP_RAIL_INDICES: frozenset[int] = frozenset(range(3, 45, 3))  # 14 vị trí trụ đèn ĐỒNG TRỤC 100% trên lan can!


def trail_railing_stations() -> list[tuple[float, float, float, float, bool]]:
    """
    Trả về 47 điểm trụ `(u_p, phi_deg, radius_m, z_m, is_lamp_pier)` dọc đúng đường tâm lan can mép ngoài `ESR_mountain_trail`.
    Điểm cuối `jp = 46` (`u_p = 1.000`) đáp ĐÚNG TÂM `(phi = +6.5°, R = 7.93 m, z = 29.52 m)` của Trụ Phải Lan Can Sân Đỉnh!
    """
    out: list[tuple[float, float, float, float, bool]] = []
    hw_tr = 1.04
    for jp in range(N_TRAIL_RAIL_POSTS):
        u_p = 0.008 + 0.992 * (jp / (N_TRAIL_RAIL_POSTS - 1))
        phi_p, r_p, z_p = trail_pose(u_p)
        rc_p = r_p + hw_tr - 0.15
        out.append((u_p, phi_p, rc_p, z_p, jp in LAMP_RAIL_INDICES))
    return out


@dataclass(frozen=True)
class HouseSpec:
    name: str
    variant: int          # 0..4: 5 biến thể nhà Tudor PBR; 5: Nhà Canh Gác Cổng Thành (Guardhouse)
    tier_group: str       # "tier1", "tier2", "tier3"
    x: float
    y: float
    z: float
    yaw_deg: float
    scale: float = 1.0
    deg: float = 0.0
    radius: float = 0.0


@dataclass(frozen=True)
class PineSpec:
    name: str
    variant: int
    tier_group: str
    x: float
    y: float
    z: float
    scale: float
    yaw_deg: float


def _pol(r: float, deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)


def outward_yaw_deg(deg: float) -> float:
    return deg + 90.0


def build_house_specs() -> list[HouseSpec]:
    """
    Danh mục CHỌN LỌC THƯA THOÁNG TỰ NHIÊN gồm đúng `14` công trình (`4` Nhà Canh Gác + `10` Nhà Tudor):
      1. `4` Nhà Canh Gác (`ESR_guardhouse_0..3`, `variant = 5`): đặt sát 4 lối vào Cổng Núi Đông · Tây · Nam · Bắc,
         xoay lệch tự nhiên hướng về cầu & đường dẫn vào cổng núi!
      2. `5` Nhà Tudor Xóm Chân Núi (`tier1`): bố trí bất đối xứng theo từng cụm nhỏ ấm cúng ở chân núi (`z = 12.15 m`),
         chừa nhiều khoảng rừng thông, tảng đá đen và bãi tuyết tự nhiên.
      3. `5` Nhà Tudor Nép Triền Núi Đá (`tier2` & `tier3`): nằm rải rác tự nhiên ở các cao độ khác nhau dọc theo
         tuyến đường bậc đá leo núi, lưng nhà tựa thẳng vào mỏm vách đá đen gồ ghề!
    """
    specs: list[HouseSpec] = []

    # 1. Bốn Nhà Canh Gác Cổng Núi (`ESR_guardhouse_0..3`) — canh giữ ngay bên lối đá dẫn từ 4 Cầu vào 4 Cổng Sát Chân Núi!
    guard_cfg = [
        # (deg, radius, yaw_offset, scale)
        (-31.5,  21.95, -10.0, 0.94),   # Canh bên phải Cổng Núi Nam (-45°, chừa thoáng vách đá miệng hầm!)
        (+57.0,  21.90, -7.0,  0.92),   # Canh bên phải Cổng Núi Đông (+45°)
        (+122.5, 21.95, +9.0,  0.92),   # Canh bên trái Cổng Núi Bắc (+135°, nhường chân dốc leo núi tại +152°!)
        (-122.5, 21.95, -8.0,  0.92),   # Canh bên phải Cổng Núi Tây (-135°)
    ]
    for gi, (gdeg, gr, dyaw, gsc) in enumerate(guard_cfg):
        gx, gy = _pol(gr, gdeg)
        specs.append(
            HouseSpec(
                name=f"ESR_guardhouse_{gi}",
                variant=5,
                tier_group="tier1",
                x=gx,
                y=gy,
                z=Z_LOWER_QUAY,
                yaw_deg=outward_yaw_deg(gdeg) + dyaw,
                scale=gsc,
                deg=gdeg,
                radius=gr,
            )
        )

    # 2. Năm căn nhà Xóm Chân Núi (`tier1`, cụm bất đối xứng tự nhiên, góc xoay hơi lệch hữu cơ ±8°..12°!)
    foothill_cfg = [
        (-62.5,  21.30, 1, 0.90, +9.0),    # Căn đầu hồi nhọn nép bất đối xứng bên trái Cổng Núi Nam
        (-80.5,  21.55, 0, 0.86, -10.0),   # Căn 2 cửa mái dormer nối xóm nhỏ Tây Nam
        (-13.5,  21.30, 2, 0.90, -7.0),    # Dinh thự chữ L nép chân vách đá Đông Nam
        (+83.0,  21.40, 3, 0.86, +10.0),   # Nhà chữ thập xóm chân núi Đông Bắc
        (-174.0, 21.45, 4, 0.88, -8.0),    # Nhà nhỏ ấm cúng gần đầu đường mòn leo núi Tây Bắc
    ]
    for deg, r, var, sc, dyaw in foothill_cfg:
        x, y = _pol(r, deg)
        specs.append(
            HouseSpec(
                name=f"ESR_tudor_house_{len(specs) - 4}",
                variant=var,
                tier_group="tier1",
                x=x,
                y=y,
                z=Z_LOWER_QUAY,
                yaw_deg=outward_yaw_deg(deg) + dyaw,
                scale=sc,
                deg=deg,
                radius=r,
            )
        )

    # 3. Năm căn nhà Nép Triền Núi Tự Nhiên (`tier2` & `tier3`, phân tầng bất đối xứng trên các kệ đá tự nhiên, tách sạch đường mòn!)
    slope_cfg = [
        # (deg, radius, z_ledge, variant, scale, dyaw, tier_grp)
        (-162.0, 13.75, 18.00, 4, 0.78, -6.0,  "tier2"),   # Kệ đá hốc núi Tây Bắc (chân thang nép sát hốc vách, chừa trống > 2m lòng đường!)
        (+14.0,  17.15, 16.55, 0, 0.80, -7.0,  "tier2"),   # Kệ đá sườn Đông Nam đón nắng tiền cảnh
        (+76.0,  16.35, 17.60, 3, 0.80, +9.0,  "tier2"),   # Kệ đá sườn ngoài Đông Bắc (dưới đường mòn)
        (-24.0,  11.92, 21.80, 4, 0.78, -6.0,  "tier3"),   # Kệ đá mặt tiền Nam – Đông Nam (nhà núi gọn chiều sâu để thang nhường trọn đường đi!)
        (+22.0,  11.05, 23.45, 4, 0.78, +8.0,  "tier3"),   # Ngôi nhà gỗ nhỏ trên triền tuyết dưới mặt Đồng Hồ!
    ]
    for deg, r, zl, var, sc, dyaw, tgrp in slope_cfg:
        x, y = _pol(r, deg)
        specs.append(
            HouseSpec(
                name=f"ESR_tudor_house_{len(specs) - 4}",
                variant=var,
                tier_group=tgrp,
                x=x,
                y=y,
                z=zl,
                yaw_deg=outward_yaw_deg(deg) + dyaw,
                scale=sc,
                deg=deg,
                radius=r,
            )
        )

    return specs


def build_pine_specs() -> list[PineSpec]:
    """
    Danh mục 56 cây thông núi cao phủ tuyết trắng (`0..2`) phân bố tự nhiên theo cụm rừng:
      - 36 cây tại 4 góc bệ đá vuông
      - 11 cây mọc thành cụm rừng nhỏ ở chân núi & ven bờ kênh tuyết (nơi không có nhà)
      - 9 cây mọc tự nhiên trên các gờ đá và sườn Đông Bắc của ngọn núi tuyết!
    """
    pines: list[PineSpec] = []

    def _add(tier: str, x: float, y: float, z: float, sc: float, idx_seed: int):
        pines.append(
            PineSpec(
                name=f"ESR_snow_pine_{len(pines)}",
                variant=idx_seed % 3,
                tier_group=tier,
                x=x,
                y=y,
                z=z,
                scale=sc,
                yaw_deg=(idx_seed * 67.5) % 360.0,
            )
        )

    base_cluster_local = [
        (39.8, -2.5, 0.96), (39.8, +2.5, 0.94),
        (36.4, -5.2, 1.06), (36.4, +5.2, 1.04),
        (33.6, -8.2, 1.12), (33.6, +8.2, 1.10),
        (31.8, -11.4, 0.86), (31.8, +11.4, 0.84),
    ]
    for qi, (_, gdeg) in enumerate(CARDINAL_GATES):
        th = math.radians(gdeg)
        ux, uy = math.cos(th), math.sin(th)
        vx, vy = -uy, ux
        for ki, (ra, dp, sc) in enumerate(base_cluster_local):
            px = ra * ux + dp * vx
            py = ra * uy + dp * vy
            if abs(px) <= 31.0 and abs(py) <= 31.0 and math.hypot(px, py) >= 32.15:
                _add("base", px, py, Z_PLINTH_TOP + 0.26, sc, qi * 16 + ki)

    extra_corners = [
        (30.2, -23.8, 0.95), (23.8, -30.2, 0.98), (30.2, -19.8, 0.82), (19.8, -30.2, 0.84),
        (30.2, +23.8, 0.94), (23.8, +30.2, 0.96),
        (-30.2, +23.8, 0.94), (-23.8, +30.2, 0.96),
        (-30.2, -23.8, 0.96), (-23.8, -30.2, 0.94),
    ]
    for ki, (px, py, sc) in enumerate(extra_corners):
        if math.hypot(px, py) >= 32.15:
            _add("base", px, py, Z_PLINTH_TOP + 0.26, sc, 70 + ki)

    # Cụm thông mọc tự nhiên ở các khoảng trống chân núi (do đã giảm bớt nhà nên rừng thông chân núi rất thoáng đẹp!)
    foothill_pines = [
        (-96.0,  22.10, 0.84),
        (-108.0, 21.40, 0.74),
        (+4.0,   21.80, 0.82),
        (+26.0,  21.90, 0.76),
        (+69.0,  22.10, 0.74),
        (+106.0, 21.80, 0.80),
        (+169.0, 22.20, 0.76),
        (-148.0, 21.90, 0.78),
        (+21.0,  22.25, 0.78),
    ]
    for ki, (deg, r, sc) in enumerate(foothill_pines):
        px, py = _pol(r, deg)
        _add("tier1", px, py, Z_LOWER_QUAY + 0.05, sc, 90 + ki)

    # Cụm thông núi cao trên sườn đỉnh Đông Bắc (`r <= 9.55 m` -> tách sạch đường mòn `r ~ 12.6 m` & nhà!)
    mountain_pines = [
        (+37.0,  9.35, 29.40, 0.48),
        (+48.0,  9.55, 30.10, 0.50),
        (+59.0,  9.50, 29.50, 0.48),
        (+70.0,  9.45, 28.80, 0.46),
        (+43.0,  8.95, 29.85, 0.44),
        (+54.0,  9.00, 29.95, 0.44),
        (+82.0,  9.35, 27.90, 0.46),
        (+95.0,  9.25, 27.10, 0.45),
    ]
    for ki, (deg, r, zs, sc) in enumerate(mountain_pines):
        px, py = _pol(r, deg)
        _add("tier3", px, py, zs, sc, 120 + ki)

    return pines


# ---------------- Đồ thị đi bộ liên thông 100% (`walk_graph`) ----------------
_t25 = trail_pose(0.25)
_t50 = trail_pose(0.50)
_t75 = trail_pose(0.75)

WALK_NODES: dict[str, tuple[float, float, float]] = {
    "plinth_south":        (*_pol(33.2, -45.0),  Z_PLINTH_TOP + 0.30),
    "plinth_east":         (*_pol(33.2, +45.0),  Z_PLINTH_TOP + 0.30),
    "plinth_north":        (*_pol(33.2, +135.0), Z_PLINTH_TOP + 0.30),
    "plinth_west":         (*_pol(33.2, -135.0), Z_PLINTH_TOP + 0.30),
    "outer_walk_south":    (*_pol(29.1, -45.0),  Z_OUTER_WALK),
    "outer_walk_east":     (*_pol(29.1, +45.0),  Z_OUTER_WALK),
    "outer_walk_north":    (*_pol(29.1, +135.0), Z_OUTER_WALK),
    "outer_walk_west":     (*_pol(29.1, -135.0), Z_OUTER_WALK),
    "bridge_south":        (*_pol(26.35, -45.0), Z_OUTER_WALK + 0.32),
    "bridge_east":         (*_pol(26.35, +45.0), Z_OUTER_WALK + 0.32),
    "bridge_north":        (*_pol(26.35, +135.0), Z_OUTER_WALK + 0.32),
    "bridge_west":         (*_pol(26.35, -135.0), Z_OUTER_WALK + 0.32),
    "quay_south":          (*_pol(23.2, -45.0),  Z_LOWER_QUAY),
    "quay_east":           (*_pol(23.2, +45.0),  Z_LOWER_QUAY),
    "quay_north":          (*_pol(23.2, +135.0), Z_LOWER_QUAY),
    "quay_west":           (*_pol(23.2, -135.0), Z_LOWER_QUAY),
    # 4 Cổng Đá Sát Vách Núi dẫn thẳng vào Hệ Thống Ngầm Trong Lòng Núi (`mountain_core_hall`)!
    "cliff_gate_south":    (*_pol(19.6, -45.0),  Z_LOWER_QUAY),
    "cliff_gate_east":     (*_pol(19.6, +45.0),  Z_LOWER_QUAY),
    "cliff_gate_north":    (*_pol(19.6, +135.0), Z_LOWER_QUAY),
    "cliff_gate_west":     (*_pol(19.6, -135.0), Z_LOWER_QUAY),
    "mountain_inner_ring": (0.0, 0.0, Z_LOWER_QUAY),
    # Tuyến đường bậc đá xoắn ốc tự nhiên bám sườn núi từ chân núi lên Sân Đỉnh!
    "trail_start_nw":      (*_pol(R_TRAIL_START, PHI_TRAIL_START), Z_LOWER_QUAY + 0.05),
    "trail_q1_south":      (*_pol(_t25[1], _t25[0]), _t25[2]),
    "trail_q2_east_ne":    (*_pol(_t50[1], _t50[0]), _t50[2]),
    "trail_q3_upper_sw":   (*_pol(_t75[1], _t75[0]), _t75[2]),
    "summit_entry":        (*_pol(7.6, SUMMIT_ENTRY_DEG), Z_SUMMIT_PLAZA),
    "clocktower_entrance": (*_pol(6.0, 0.0), Z_SUMMIT_PLAZA + 0.20),
    # 5 thang leo (`ESR_house_ladder_5..9`) dẫn từ đường/sân bên dưới lên thẳng cửa 5 căn nhà trên bậc núi!
    "house_ladder_5":      (*_pol(14.9, -164.7), 18.20),
    "house_ladder_6":      (*_pol(18.1, +13.4),  16.90),
    "house_ladder_7":      (*_pol(17.8, +76.8),  17.60),
    "house_ladder_8":      (*_pol(13.1, -24.7),  22.10),
    "house_ladder_9":      (*_pol(11.6, +20.3),  24.10),
}

WALK_EDGES: list[tuple[str, str]] = [
    ("plinth_south", "outer_walk_south"),
    ("plinth_east", "outer_walk_east"),
    ("plinth_north", "outer_walk_north"),
    ("plinth_west", "outer_walk_west"),
    ("outer_walk_south", "outer_walk_east"),
    ("outer_walk_east", "outer_walk_north"),
    ("outer_walk_north", "outer_walk_west"),
    ("outer_walk_west", "outer_walk_south"),
    ("outer_walk_south", "bridge_south"), ("bridge_south", "quay_south"),
    ("outer_walk_east", "bridge_east"),   ("bridge_east", "quay_east"),
    ("outer_walk_north", "bridge_north"), ("bridge_north", "quay_north"),
    ("outer_walk_west", "bridge_west"),   ("bridge_west", "quay_west"),
    ("quay_south", "quay_east"),
    ("quay_east", "quay_north"),
    ("quay_north", "quay_west"),
    ("quay_west", "quay_south"),
    # Từ 4 đầu cầu đi thẳng vào 4 Cổng Đá Sát Vách Núi -> thông vào hệ thống bên trong lòng núi!
    ("quay_south", "cliff_gate_south"), ("cliff_gate_south", "mountain_inner_ring"),
    ("quay_east", "cliff_gate_east"),   ("cliff_gate_east", "mountain_inner_ring"),
    ("quay_north", "cliff_gate_north"), ("cliff_gate_north", "mountain_inner_ring"),
    ("quay_west", "cliff_gate_west"),   ("cliff_gate_west", "mountain_inner_ring"),
    # Hoặc men theo đường bậc đá xoắn ốc tự nhiên ngoài sườn núi lên thẳng Sân Tròn Đỉnh & Tháp Đồng Hồ + 5 thang leo nhà bậc núi!
    ("quay_north", "trail_start_nw"),
    ("quay_west", "trail_start_nw"),
    ("trail_start_nw", "house_ladder_5"),
    ("quay_south", "house_ladder_6"),
    ("quay_east", "house_ladder_7"),
    ("trail_start_nw", "trail_q1_south"),
    ("trail_q1_south", "house_ladder_8"),
    ("trail_q1_south", "trail_q2_east_ne"),
    ("trail_q2_east_ne", "house_ladder_9"),
    ("trail_q2_east_ne", "trail_q3_upper_sw"),
    ("trail_q3_upper_sw", "summit_entry"),
    ("summit_entry", "clocktower_entrance"),
]


def walk_graph_is_connected(start: str = "plinth_south") -> tuple[bool, int, list[str]]:
    adj: dict[str, set[str]] = {k: set() for k in WALK_NODES}
    for a, b in WALK_EDGES:
        adj[a].add(b)
        adj[b].add(a)
    seen = {start}
    stack = [start]
    while stack:
        cur = stack.pop()
        for nb in adj[cur]:
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)
    unreachable = sorted(set(WALK_NODES) - seen)
    return len(unreachable) == 0, len(WALK_NODES), unreachable
