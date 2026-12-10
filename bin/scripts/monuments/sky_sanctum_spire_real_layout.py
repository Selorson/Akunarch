r"""
Mặt bằng, tọa độ chuẩn & đồ thị đi bộ liên thông (`walk_graph`) cho Bản Thật A5 (`sky-sanctum-spire`):
Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi.

Chỉ dùng thư viện chuẩn Python (`math`) — không import `bpy` để bộ kiểm thử `unittest` chạy tức thì (< 0.05s).
Hệ tọa độ Blender Z-up (mét), tâm Tháp Bát Giác & Đảo Chính tại (0, 0), mặt quảng trường Đảo Chính tại z = 0.00 m.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

C45 = math.sqrt(0.5)
APOTHEM8 = math.cos(math.radians(22.5))

# ---------------- 1. Đảo Chính, Bậc Thềm Tròn & Tháp Bát Giác ----------------
R_MAIN_DECK = 11.45        # Bán kính mặt sàn quảng trường Đảo Chính (tới gờ lan can đá)
R_MAIN_CLIFF_TOP = 11.95   # Bán kính gờ đá rêu trên cùng của Đảo Chính
Z_PLAZA = 0.00             # Mặt sàn quảng trường Đảo Chính
Z_MAIN_BOT = -26.50        # Đỉnh chóp đá nhọn sâu nhất của Đảo Chính

R_DAIS_OUT = 6.55          # Bán kính bậc tròn ngoài cùng đỡ tháp (4 bậc tròn đồng tâm)
R_DAIS_IN = 5.22           # Bán kính mặt bậc trên cùng đỡ chân tháp
DAIS_STEPS = 4
Z_DAIS_TOP = 0.72          # Cao độ mặt thềm tròn đỡ Tháp Bát Giác (4 × 0.18 m)

R_TOWER = 4.46             # Bán kính ngoại tiếp tới tâm 8 cột góc tròn Tháp Bát Giác (khớp khít OVL_r1!)
R_TOWER_FACE = R_TOWER * APOTHEM8  # Apothem tới mặt tường bát giác (~4.12 m)
Z_T1_TOP = 8.05            # Đỉnh tầng 1 (đai gờ đồng vàng phân tầng)
Z_T2_TOP = 15.82           # Đỉnh đại gờ phào đồng vàng tầng 2
Z_ROOF_FLOOR = 16.18       # Mặt sàn âm sân thượng bát giác
Z_PARAPET_TOP = 17.55      # Đỉnh tường chắn sân thượng bát giác ôm gọn chân Hỗn Thiên Nghi!

PORTAL_AZ_DEG = -135.0     # Cửa vòm đôi bằng gỗ hướng Tây Nam đón thẳng trục bến tàu
BALUSTRADE_H = 0.88        # Chiều cao chuẩn tường lan can / tay vịn bảo vệ (0.85..0.95 m)

# ---------------- 2. Đài Hỗn Thiên Nghi & Tinh Thể Sao Cầu Vồng ----------------
Z_ARM_CENTER = 22.15       # Tâm cầu Hỗn Thiên Nghi (đáy vòng kinh tuyến 16.85 m lọt êm trong parapet 17.55 m!)
R_ARM_HORIZON = 5.72       # Bán kính ngoài vành chân trời ngang kép khắc độ (Ø 11.44 m)
R_ARM_MERIDIAN = 5.28      # Bán kính cặp vòng kinh tuyến chéo lớn (đỉnh vòm z = 27.43 m)
R_CRYSTAL_STAR = 2.66      # Bán kính đỉnh mũi sao đa diện cầu vồng rực rỡ ở tâm
POLAR_ARROW_LEN = 15.60    # Chiều dài kim trục thiên văn xuyên chéo có đầu giáo astrolabe

# ---------------- 3. Bốn Trụ Tháp Bút Đá Chạm Nổi (N, S, E, W) ----------------
R_OBELISK = 9.05
Z_OBELISK_TOP = 7.68
OBELISK_DIRS: dict[str, float] = {
    "N": +90.0,
    "S": -90.0,
    "E": 0.0,
    "W": 180.0,
}

# ---------------- 4. Ba Đảo Bay Vệ Tinh + Mỏm Đá Rêu + Bonsai Trắng Ngà ----------------
@dataclass(frozen=True)
class SatelliteSpec:
    key: str               # "nw", "ne", "se"
    az_deg: float          # Góc hướng tâm từ (0, 0)
    r_bridge_end: float    # Khoảng cách từ (0, 0) tới điểm đáp cầu trên đảo con
    r_center: float        # Khoảng cách từ (0, 0) tới tâm hình học đảo con
    z_deck: float          # Cao độ mặt sàn đáp cầu của đảo con
    r_deck: float          # Bán kính trung bình mặt đảo con
    z_bot: float           # Đỉnh chóp đá đáy đảo con
    peak_offset_xy: tuple[float, float]  # Độ lệch (dx, dy) của mỏm đá rêu tựa lưng so với tâm đảo con
    peak_height: float     # Chiều cao mỏm đá rêu tính từ z_deck
    bonsai_offset_xy: tuple[float, float]  # Độ lệch gốc bonsai cổ thụ so với tâm đảo con
    bonsai_sweep_deg: float  # Hướng uốn gió chính của thân & tán bonsai (độ thế giới)
    bonsai_scale: float

    @property
    def center_xy(self) -> tuple[float, float]:
        a = math.radians(self.az_deg)
        return (self.r_center * math.cos(a), self.r_center * math.sin(a))

    @property
    def bridge_end_xyz(self) -> tuple[float, float, float]:
        a = math.radians(self.az_deg)
        return (self.r_bridge_end * math.cos(a), self.r_bridge_end * math.sin(a), self.z_deck)


SATELLITES: dict[str, SatelliteSpec] = {
    "nw": SatelliteSpec(
        key="nw",
        az_deg=+135.0,
        r_bridge_end=23.45,
        r_center=27.55,
        z_deck=+4.48,
        r_deck=5.05,
        z_bot=-9.55,
        peak_offset_xy=(-2.05, +0.95),   # Mỏm đá rêu cao tựa lưng phía Tây-Bắc như ảnh c4_nw
        peak_height=5.35,
        bonsai_offset_xy=(-0.15, +1.25), # Gốc bonsai nép chân đá, tán xòe rộng sang phải đón cầu
        bonsai_sweep_deg=-22.0,
        bonsai_scale=1.36,
    ),
    "ne": SatelliteSpec(
        key="ne",
        az_deg=+45.0,
        r_bridge_end=23.40,
        r_center=27.35,
        z_deck=+0.52,
        r_deck=4.75,
        z_bot=-12.35,
        peak_offset_xy=(+1.95, +0.55),   # Mỏm đá rêu cao phía Đông-Đông Bắc như ảnh c4_ne
        peak_height=4.85,
        bonsai_offset_xy=(+0.15, +1.25), # Gốc bonsai nép chân mỏm đá, uốn tán rộng sang trái-Tây Bắc
        bonsai_sweep_deg=+148.0,
        bonsai_scale=1.24,
    ),
    "se": SatelliteSpec(
        key="se",
        az_deg=-45.0,
        r_bridge_end=18.52,
        r_center=22.75,
        z_deck=-2.95,
        r_deck=4.95,
        z_bot=-16.15,
        peak_offset_xy=(+1.75, -0.55),   # Cụm mỏm đá rêu rìa Đông-Nam ôm gốc bonsai tiền cảnh
        peak_height=3.65,
        bonsai_offset_xy=(+0.75, +0.65), # Bonsai cổ thụ lớn tiền cảnh tán xòe rộng sang Đông-Đông Bắc
        bonsai_sweep_deg=+14.0,
        bonsai_scale=1.46,
    ),
}

# ---------------- 5. Mạng Cầu Chữ Thập & Cầu Cảng Vòm Đá 3 Nhịp Tây Nam ----------------
R_BRIDGE_START = 11.15     # Bán kính miệng cầu/thang trên vành Đảo Chính
BRIDGE_WIDTH = 2.56

SW_AZ_DEG = -135.0
R_SW_STAIR_START = 11.35
R_SW_STAIR_END = 16.20
Z_SW_PIER = -3.40          # Cao độ mặt sàn Cầu Cảng Tây Nam
R_SW_PIER_END = 21.85      # Mũi ngoài Cầu Cảng Vòm Đá 3 Nhịp (gọn sắc đúng OVL_r1)
SW_STAIR_WIDTH = 3.68
SW_PIER_WIDTH = 3.84
SW_VIADUCT_ARCHES = 3      # Đúng 3 nhịp vòm đá như concept gốc & đề bài!
Z_SW_PIER_LEG_BOT = -11.60 # Chân trụ cầu cảng đâm sâu vào tầng mây trắng

# Tọa độ neo đậu Phi Thuyền Buồm Cánh Gỗ sát mạn Tây Bắc của Cầu Cảng Tây Nam (khớp bóng OVL_r1, 0 va chạm!)
AIRSHIP_ALONG_R = 21.85
AIRSHIP_LAT_NW = 6.95
AIRSHIP_LENGTH = 10.50
AIRSHIP_YAW_DEG = -45.0    # Mũi tàu (-Y local) xoay -45° quanh Z -> hướng (-sin(-45°)? Kiểm vector dưới đây!)


def local_neg_y_world_xy(rz_deg: float) -> tuple[float, float]:
    """Trong Blender Z-up, vector mặt trước local (0, -1, 0) sau khi xoay Euler Z góc rz_deg có hướng XY là (sin(rz), -cos(rz))."""
    rad = math.radians(rz_deg)
    return (math.sin(rad), -math.cos(rad))


def yaw_for_neg_y_facing(target_az_deg: float) -> float:
    """Tính góc xoay rz_deg (Blender Z-up) sao cho trục local -Y chỉ đúng hướng phân giác target_az_deg."""
    # Muốn (sin(rz), -cos(rz)) = (cos(az), sin(az)) => rz = az + 90°
    return target_az_deg + 90.0


AIRSHIP_RZ_DEG = yaw_for_neg_y_facing(SW_AZ_DEG)  # -135° + 90° = -45.0°: sin(-45)=-0.707, -cos(-45)=-0.707 -> đúng hướng SW (-135°)!


def airship_world_pos() -> tuple[float, float, float]:
    ux, uy = -C45, -C45
    nx, ny = -C45, +C45
    ax = AIRSHIP_ALONG_R * ux + AIRSHIP_LAT_NW * nx
    ay = AIRSHIP_ALONG_R * uy + AIRSHIP_LAT_NW * ny
    az = Z_SW_PIER - 3.62
    return (ax, ay, az)


# Bán kính bao toàn bộ sa bàn quần đảo bay (tính từ gốc (0,0))
ENVELOPE_MAX_R = 37.50


# ---------------- 6. Đồ Thị Giao Thông Đi Bộ Liên Thông (`walk_graph`) ----------------
WALK_NODES: dict[str, tuple[float, float, float]] = {
    "tower_portal_sw": (-R_TOWER_FACE * C45, -R_TOWER_FACE * C45, Z_DAIS_TOP),
    "dais_ring_sw": (-R_DAIS_OUT * C45, -R_DAIS_OUT * C45, Z_PLAZA),
    "dais_ring_nw": (-R_DAIS_OUT * C45, +R_DAIS_OUT * C45, Z_PLAZA),
    "dais_ring_ne": (+R_DAIS_OUT * C45, +R_DAIS_OUT * C45, Z_PLAZA),
    "dais_ring_se": (+R_DAIS_OUT * C45, -R_DAIS_OUT * C45, Z_PLAZA),
    "plaza_mouth_sw": (-R_SW_STAIR_START * C45, -R_SW_STAIR_START * C45, Z_PLAZA),
    "plaza_mouth_nw": (-R_BRIDGE_START * C45, +R_BRIDGE_START * C45, Z_PLAZA),
    "plaza_mouth_ne": (+R_BRIDGE_START * C45, +R_BRIDGE_START * C45, Z_PLAZA),
    "plaza_mouth_se": (+R_BRIDGE_START * C45, -R_BRIDGE_START * C45, Z_PLAZA),
    "sat_nw_deck": SATELLITES["nw"].bridge_end_xyz,
    "sat_ne_deck": SATELLITES["ne"].bridge_end_xyz,
    "sat_se_deck": SATELLITES["se"].bridge_end_xyz,
    "sw_stair_landing": (-R_SW_STAIR_END * C45, -R_SW_STAIR_END * C45, Z_SW_PIER),
    "sw_pier_boarding": (-R_SW_PIER_END * C45, -R_SW_PIER_END * C45, Z_SW_PIER),
}

WALK_EDGES: tuple[tuple[str, str], ...] = (
    ("tower_portal_sw", "dais_ring_sw"),
    ("dais_ring_sw", "dais_ring_nw"),
    ("dais_ring_nw", "dais_ring_ne"),
    ("dais_ring_ne", "dais_ring_se"),
    ("dais_ring_se", "dais_ring_sw"),
    ("dais_ring_sw", "plaza_mouth_sw"),
    ("dais_ring_nw", "plaza_mouth_nw"),
    ("dais_ring_ne", "plaza_mouth_ne"),
    ("dais_ring_se", "plaza_mouth_se"),
    ("plaza_mouth_nw", "sat_nw_deck"),
    ("plaza_mouth_ne", "sat_ne_deck"),
    ("plaza_mouth_se", "sat_se_deck"),
    ("plaza_mouth_sw", "sw_stair_landing"),
    ("sw_stair_landing", "sw_pier_boarding"),
)


def walk_graph_is_connected() -> tuple[bool, int, list[str]]:
    adj: dict[str, set[str]] = {k: set() for k in WALK_NODES}
    for u, v in WALK_EDGES:
        if u in adj and v in adj:
            adj[u].add(v)
            adj[v].add(u)
    start = "tower_portal_sw"
    seen = {start}
    stack = [start]
    while stack:
        cur = stack.pop()
        for nxt in adj[cur]:
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    unreachable = sorted(set(WALK_NODES) - seen)
    return (len(unreachable) == 0, len(WALK_NODES), unreachable)
