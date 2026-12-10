"""Hình học & khe hở an toàn của chuỗi bánh răng thượng tầng Đền Đỉnh Ngũ Giác Zyberon (A1 Chế độ C — `horological_idle`).

Không phụ thuộc `bpy`. Kiểm chứng toán học trực tiếp trên `temple-of-zyberon.mechanism.json`:
1. Các vành bánh răng đồng trục quanh Đền Đỉnh (`LEGACY_CENTER = (-2.10, 13.55)`) không chạm bậc ngũ giác, 5 cột hộ pháp, bệ thờ đá phong ấn, Tháp Hậu Chẩm hay núi Tabaoki.
2. Hai bánh con lăn góc thượng thành `T3` (`g_t3_capstan_L`, `g_t3_capstan_R`) nằm đồng phẳng cao độ với `g_summit_crown_ring` và không chồng lấn răng.
3. Toàn bộ bánh răng giếng sân tiền thành (`courtyard_wells`) có mặt trên nằm thấp hơn sàn dạo `Z_COURT = 2.35 m` để 0 va chạm cầu dạo & hành lang Stoa.
"""

import json
import math
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from gear_math import outer_radius  # noqa: E402

SPEC = Path(os.environ.get("ZY_SPEC", r"E:\Akunarch\projects\temple-of-zyberon\clockwork\temple-of-zyberon.mechanism.json"))
LEGACY_CENTER = (-2.10, 13.55)
REAR_KEEP_CENTER = (-2.10, 22.60)
REAR_KEEP_CLEAR_R = 2.40
Z_COURT = 2.35

# Bao an toàn thực tế của `legacy_temple_2026-11-11.glb` ở tỉ lệ `LEGACY_SCALE = 1.40` đặt trên `Z_T3 = 9.21 m`:
# (z_min_m, z_max_m, r_inner_occupied_m, r_outer_occupied_m)
SUMMIT_OCCUPIED_BANDS = [
    (9.21, 9.56, 0.00, 6.24),    # sandstone_tier_0
    (9.56, 9.89, 0.00, 5.88),    # sandstone_tier_1
    (9.89, 10.66, 0.00, 5.56),   # sandstone_tier_2..4 + 5 cầu thang bậc + trụ góc
    (10.85, 11.35, 0.00, 1.82),  # sealing_altar_obsidian_base & gold_collar
    (10.85, 15.05, 2.78, 4.24),  # 5 cột hộ pháp + chân đế cột
    (15.55, 16.30, 3.60, 4.28),  # diềm mái ngũ giác + gờ cổ vòm
]


class TopTrainGeometryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.gears = {g["id"]: g for g in cls.raw["gears"]}

    def gear_radii_m(self, g: dict) -> tuple[float, float]:
        r_out = outer_radius(float(g["module"]), int(g["teeth"])) * 0.001
        r_in = float(g.get("inner_bore_m", 0.0)) if g.get("style") == "ring_hollow" else 0.0
        return r_in, r_out

    def test_coaxial_summit_rings_clear_of_legacy_temple_and_rear_keep(self):
        coaxial_ids = (
            "g_summit_crown_ring",
            "g_seal_sanctum_ring",
            "g_dome_pentagonal_ring",
            "g_dome_orrery_lower",
            "g_dome_orrery_upper",
        )
        for gid in coaxial_ids:
            g = self.gears[gid]
            cx, cy, cz = g["center_m"]
            self.assertAlmostEqual(cx, LEGACY_CENTER[0], places=3, msg=f"{gid} lệch trục X đền đỉnh")
            self.assertAlmostEqual(cy, LEGACY_CENTER[1], places=3, msg=f"{gid} lệch trục Y đền đỉnh")
            half_t = float(g.get("thickness_mm", 220.0)) * 0.0005
            z0, z1 = cz - half_t, cz + half_t
            r_in, r_out = self.gear_radii_m(g)

            # Kiểm không lấn vào Tháp Hậu Chẩm ở (X_AX, 22.60)
            if z0 < 11.20:
                dist_rear = math.hypot(cx - REAR_KEEP_CENTER[0], cy - REAR_KEEP_CENTER[1])
                self.assertGreater(
                    dist_rear - r_out,
                    REAR_KEEP_CLEAR_R,
                    f"{gid} lấn vào vùng Tháp Hậu Chẩm (r_out={r_out:.3f} m)",
                )

            # Kiểm không cắt vào các dải kết cấu đặc của legacy_temple
            for b_z0, b_z1, occ_in, occ_out in SUMMIT_OCCUPIED_BANDS:
                if z1 <= b_z0 or z0 >= b_z1:
                    continue
                disjoint = (r_in >= occ_out + 0.12) or (r_out <= occ_in - 0.10)
                self.assertTrue(
                    disjoint,
                    f"{gid} [z={z0:.2f}..{z1:.2f}, r={r_in:.2f}..{r_out:.2f}] va chạm bao Đền Đỉnh [{b_z0}..{b_z1}, r={occ_in}..{occ_out}]",
                )

    def test_t3_capstans_coplanar_and_clear_of_crown_ring(self):
        ring = self.gears["g_summit_crown_ring"]
        _, r_ring_out = self.gear_radii_m(ring)
        for cid in ("g_t3_capstan_L", "g_t3_capstan_R"):
            cap = self.gears[cid]
            self.assertAlmostEqual(cap["center_m"][2], ring["center_m"][2], places=3)
            _, r_cap_out = self.gear_radii_m(cap)
            d_centers = math.hypot(
                cap["center_m"][0] - ring["center_m"][0],
                cap["center_m"][1] - ring["center_m"][1],
            )
            self.assertGreater(
                d_centers,
                r_ring_out + r_cap_out - 0.12,
                f"{cid} đâm sâu vào thân g_summit_crown_ring",
            )

    def test_courtyard_well_gears_strictly_below_walkway_deck(self):
        for gid, g in self.gears.items():
            if g["zone"] != "courtyard_wells":
                continue
            cz = float(g["center_m"][2])
            half_t = float(g.get("thickness_mm", 220.0)) * 0.0005
            self.assertLess(
                cz + half_t,
                Z_COURT - 0.18,
                f"{gid} nhô quá cao ({cz + half_t:.3f} m), có nguy cơ chạm dầm cầu dạo sân tiền thành",
            )


if __name__ == "__main__":
    unittest.main()
