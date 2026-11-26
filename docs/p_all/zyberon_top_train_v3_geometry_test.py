"""Hình học chuỗi bánh răng đỉnh A1 sau khi lắp đền Zyberon cũ (đo từ legacy_temple_2026-11-11.glb, tỷ lệ 1,156 trên T3).

Không phụ thuộc bpy. Đơn vị mm. Toạ độ trụ quanh trục T3 (1200, 7600).
"""

import json
import math
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, r"E:\Akunarch\bin\scripts\clockwork")
from gear_math import outer_radius, root_radius  # noqa: E402

SPEC = Path(os.environ.get("ZY_SPEC", r"E:\Akunarch\projects\temple-of-zyberon\clockwork\temple-of-zyberon.mechanism.json"))
T3 = (1200.0, 7600.0)

# Bao đền cũ (đo 2026-11-16): (z_dưới, z_trên, bán kính lớn nhất quanh trục T3)
LEGACY_ENVELOPE = [
    (11000, 11280, 5150),   # bậc đá 0 (đỉnh góc ngũ giác)
    (11280, 11560, 4850),   # bậc 1
    (11560, 12690, 4630),   # bậc 2–4, trụ góc, má thang, cột trụ đầu thang
    (12690, 13750, 4250),   # 5 lư nghi lễ
    (13750, 19900, 3800),   # 5 cột hộ pháp, diềm, trống vòm, vòm vàng
]
CENTRAL_BORE_MM = 120      # chỉ trục vít me + ống moay-ơ vành được xuyên bệ & bàn thờ ở tâm
CENTRAL_BORE_TOP = 13400   # đầu vít nằm trong lòng khối đá lúc nghỉ
SLEEVES = {frozenset({"s_ring", "s_ls"})}   # ống lồng đồng trục được phép


def _norm(a):
    n = math.sqrt(sum(x * x for x in a))
    return tuple(x / n for x in a)


class TopTrainGeometryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.shafts = {s["id"]: s for s in cls.raw["shafts"]}
        cls.gears = {g["id"]: g for g in cls.raw["gears"]}

    def gear_center(self, g):
        s = self.shafts[g["shaft"]]
        a = _norm(s["axis"])
        z = g.get("z_mm", 0.0)
        return tuple(o + a[i] * z for i, o in enumerate(s["origin"])), a

    def solids(self):
        """(tên, tâm, trục, bán kính trong, bán kính ngoài, nửa dài) của mọi bánh, trục, vít."""
        for s in self.raw["shafts"]:
            yield s["id"], tuple(s["origin"]), _norm(s["axis"]), 0.0, s.get("radius_mm", 30), s.get("length_mm", 30) / 2
        for g in self.raw["gears"]:
            c, a = self.gear_center(g)
            r_in = 0.0
            if g.get("style") == "ring":
                rf = root_radius(g["module"], g["teeth"])
                r_in = max(rf - 2.2 * g["module"], rf * 0.55)
            yield g["id"], c, a, r_in, outer_radius(g["module"], g["teeth"]), g.get("thickness", 3) / 2
        for e in self.raw.get("lead_screws", []):
            s = self.shafts[self.gears[e["gear"]]["shaft"]]
            yield e["id"], tuple(s["origin"]), _norm(s["axis"]), 0.0, e.get("radius_mm", 3), e.get("length_mm", 60) / 2

    def test_spur_meshes_coplanar(self):
        """Hai bánh ăn khớp ngoài phải nằm cùng mặt phẳng (bản cũ: g_ring z 12,25 ăn khớp g_dome1 z 18,5)."""
        for a, b in self.raw["meshes"]:
            ga, gb = self.gears[a], self.gears[b]
            if "bevel" in (ga.get("kind"), gb.get("kind")):
                continue
            (ca, ax), (cb, _) = self.gear_center(ga), self.gear_center(gb)
            off = abs(sum((cb[i] - ca[i]) * ax[i] for i in range(3)))
            lim = min(ga.get("thickness", 3), gb.get("thickness", 3)) / 2
            self.assertLessEqual(off, lim, f"{a}–{b} lệch mặt phẳng {off:.0f} mm")

    def test_gear_bore_wider_than_shaft(self):
        """Chân răng phải lớn hơn bán kính trục/vít đi qua (bản cũ: g_ls 12T r 42,8 < vít r 75)."""
        screws = {e["gear"]: e for e in self.raw.get("lead_screws", [])}
        for g in self.raw["gears"]:
            r_shaft = self.shafts[g["shaft"]].get("radius_mm", 30)
            if g["id"] in screws:
                r_shaft = max(r_shaft, screws[g["id"]].get("radius_mm", 3))
            self.assertGreater(root_radius(g["module"], g["teeth"]), r_shaft * 1.2, g["id"])

    def test_no_coaxial_shaft_overlap(self):
        """Hai trục trùng tâm không được chồng đoạn, trừ ống lồng khai báo (bản cũ: s_main chồng s_ls & s_ring)."""
        items = list(self.shafts.values())
        for i, s1 in enumerate(items):
            for s2 in items[i + 1:]:
                if frozenset({s1["id"], s2["id"]}) in SLEEVES:
                    continue
                a1, a2 = _norm(s1["axis"]), _norm(s2["axis"])
                if abs(abs(sum(x * y for x, y in zip(a1, a2))) - 1) > 1e-6:
                    continue
                d = [s2["origin"][k] - s1["origin"][k] for k in range(3)]
                along = sum(d[k] * a1[k] for k in range(3))
                perp = math.sqrt(max(0.0, sum(x * x for x in d) - along * along))
                if perp > s1.get("radius_mm", 30) + s2.get("radius_mm", 30):
                    continue
                gap = abs(along) - (s1.get("length_mm", 30) + s2.get("length_mm", 30)) / 2
                self.assertGreaterEqual(gap, 0.0, f"{s1['id']} chồng {s2['id']} {-gap:.0f} mm")

    def test_clear_of_legacy_temple(self):
        """Không bánh/trục/vít nào lấn vào bao đền cũ, trừ lỗ tâm cho vít me + ống moay-ơ."""
        for name, c, a, r_in, r_out, h in self.solids():
            side = math.sqrt(max(0.0, 1 - a[2] * a[2]))
            z0 = c[2] - (h * abs(a[2]) + r_out * side)
            z1 = c[2] + (h * abs(a[2]) + r_out * side)
            d = math.hypot(c[0] - T3[0], c[1] - T3[1])
            reach = r_out + h * side
            rmin = r_in if d < 1e-6 else max(0.0, d - reach)
            rmax = d + reach
            if rmax <= CENTRAL_BORE_MM and z1 <= CENTRAL_BORE_TOP:
                continue
            for e0, e1, er in LEGACY_ENVELOPE:
                if z1 > e0 and z0 < e1:
                    self.assertGreater(rmin, er, f"{name} lấn đền cũ ở z {max(z0, e0):.0f}–{min(z1, e1):.0f} (r {rmin:.0f} ≤ {er})")


if __name__ == "__main__":
    unittest.main()
