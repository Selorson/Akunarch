"""Xưởng Thế Giới Mở, Giai đoạn 2: kiểm dữ liệu phủ chi tiết (thực vật theo vùng, làng, đèn, cầu, hồ trên cao, giờ trong ngày).

Chạy: python -m unittest tests.test_world_features  (tại E:\\Akunarch\\bin\\scripts)
"""

import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "world"))
import world_features as F  # noqa: E402
import world_heightmap as WH  # noqa: E402
import world_layout as L  # noqa: E402


class WorldFeaturesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.houses = L.attach_bounds()
        cls.hm = WH.build(houses=cls.houses)
        cls.villages = F.place_villages(cls.hm, cls.houses)
        cls.dens = F.biome_density(cls.hm, cls.houses, cls.villages)
        cls.bridges = F.bridge_specs(cls.hm)
        cls.X, cls.Y = F.grid_xy(cls.hm)

    def cell(self, x, y):
        return int(round((L.HALF - y) / L.GRID_M)), int(round((x + L.HALF) / L.GRID_M))

    # ---------- thực vật ----------
    def test_vegetation_never_on_water_roads_sockets_tunnel_or_cliffs(self):
        tot = sum(self.dens[b] for b in F.BIOMES if b != "da")
        self.assertLessEqual(float(tot.max()), 1.0 + 1e-5)
        H = self.hm["h"]
        self.assertEqual(float(tot[H < 0.5].max()), 0.0, "cây mọc dưới nước")
        self.assertLess(float(tot[self.hm["road"] > 0.5].max()), 1e-3, "cây mọc giữa đường")
        sl = F.slope(self.hm)
        snowy = self.hm["snow"] > 0.6
        self.assertEqual(float((tot + self.dens["da"])[snowy].max()), 0.0, "cây/đá trên tuyết (nhìn xa thành chấm đen)")
        self.assertEqual(float((tot - self.dens["kim"])[sl > F.VEG_MAX_SLOPE].max()), 0.0, "cây lá rộng mọc trên vách > 35°")
        self.assertEqual(float(self.dens["kim"][sl > F.KIM_MAX_SLOPE].max()), 0.0, "lá kim mọc trên vách > 42°")
        self.assertEqual(float(tot[WH.tunnel_keepout(self.hm, self.X, self.Y, pad=6.0)].max()), 0.0, "cây mọc trên hào hầm")
        for h in self.houses:
            if h.kind in ("ground", "coastal"):
                inside = WH.socket_dist(h, self.X, self.Y) < 4.0
                self.assertEqual(float((tot + self.dens["da"])[inside].max()), 0.0, f"cây/đá mọc trong ổ cắm {h.code}")

    def test_each_region_has_its_own_forest(self):
        """Mỗi vùng có loài chủ đạo đúng thiết kế (đo trung bình mặt nạ trong bán kính 150 m quanh tâm vùng)."""
        expect = {("kim", (-150, 560)): 0.06, ("phong", (470, 180)): 0.15, ("soi", (-700, 420)): 0.15, ("rung_mua", (-160, -600)): 0.2, ("bui_kho", (740, -520)): 0.05}
        for (b, (x, y)), lo in expect.items():
            m = np.hypot(self.X - x, self.Y - y) < 150
            mean = {k: float(self.dens[k][m].mean()) for k in F.BIOMES if k != "da"}
            self.assertGreater(mean[b], lo, f"{b} quanh {x},{y}: {mean}")
            self.assertEqual(max(mean, key=mean.get), b, f"loài chủ đạo quanh {x},{y} phải là {b}: {mean}")
        # hoang mạc Khu 9 không có rừng xanh
        m = np.hypot(self.X - 760, self.Y + 560) < 120
        self.assertLess(float(sum(self.dens[k][m].mean() for k in ("kim", "phong", "soi", "rung_mua"))), 0.02)

    def test_instance_budget(self):
        c = F.expected_counts(self.dens, L.GRID_M)
        trees = sum(v for k, v in c.items() if k not in ("da", "bui_kho"))
        self.assertGreater(trees, 20000, c)
        self.assertLess(sum(c.values()), 90000, c)

    # ---------- làng ----------
    def test_villages_6_to_8_each_with_houses_tower_lamps(self):
        self.assertTrue(6 <= len(self.villages) <= 8)
        self.assertEqual(len({v["style"] for v in self.villages}), len(self.villages), "mỗi làng một phong cách vùng")
        for v in self.villages:
            self.assertGreaterEqual(len(v["houses"]), 6, v["code"])
            self.assertIsNotNone(v["tower"], v["code"])
            self.assertGreaterEqual(len(v["lamps"]), 3, v["code"])

    def test_village_houses_sit_on_dry_ground_off_roads_and_apart(self):
        allb = [b | {"v": v["code"], "style": v["style"]} for v in self.villages for b in v["houses"] + [v["tower"]]]
        for i, a in enumerate(allb):
            cap = F.MAX_STILT if a["style"] in F.STILT_STYLES else F.MAX_PLINTH
            self.assertLessEqual(a["plinth"], cap + 1e-6, a)
            c, s = math.cos(a["rot"]), math.sin(a["rot"])
            for px, py in ((-a["w"] / 2, -a["d"] / 2), (a["w"] / 2, -a["d"] / 2), (a["w"] / 2, a["d"] / 2), (-a["w"] / 2, a["d"] / 2)):
                g = WH.sample(self.hm, a["x"] + px * c - py * s, a["y"] + px * s + py * c)
                self.assertGreater(g, 1.0, f"{a['v']} nhà chạm nước")
                self.assertLessEqual(a["z"] - g, cap + 1e-6, f"{a['v']} nhà lơ lửng")
                self.assertGreaterEqual(a["z"] - g, 0.2 - 1e-6, f"{a['v']} nhà lún")
            # đọc thẳng mặt nạ đường trên mọi ô lưới dưới mái nhà (+1 m), độc lập với hàm chọn chỗ của mã
            inside = (np.abs((self.X - a["x"]) * c + (self.Y - a["y"]) * s) <= a["w"] / 2 + 1.0) & (np.abs(-(self.X - a["x"]) * s + (self.Y - a["y"]) * c) <= a["d"] / 2 + 1.0)
            self.assertLess(float(self.hm["road"][inside].max()), 0.05, f"{a['v']} nhà đè đường")
            for b in allb[i + 1 :]:
                self.assertGreater(math.hypot(a["x"] - b["x"], a["y"] - b["y"]), a["r"] + b["r"] + 1.0, f"{a['v']}/{b['v']} chồng nhau")
            for h in self.houses:
                if h.kind in ("ground", "coastal"):
                    self.assertGreater(float(WH.socket_dist(h, np.array(a["x"]), np.array(a["y"]))), 20.0, f"{a['v']} sát {h.code}")

    def test_village_houses_face_the_road(self):
        """Cửa nhà (mặt −Y cục bộ) quay về phía đường gần nhất (lệch ≤ 60°) với ≥ 80% số nhà."""
        ok = tot = 0
        for v in self.villages:
            for b in v["houses"]:
                rp = F._nearest_road(self.hm, b["x"], b["y"], r=40.0, thr=0.8)
                if not rp:
                    continue
                door = (math.sin(b["rot"]), -math.cos(b["rot"]))
                to = np.array(rp) - np.array([b["x"], b["y"]])
                cosang = float(np.dot(door, to / np.linalg.norm(to)))
                ok += cosang > math.cos(math.radians(60))
                tot += 1
        self.assertGreater(tot, 30)
        self.assertGreaterEqual(ok / tot, 0.8)

    def test_lamps_on_dry_road_shoulders(self):
        lamps = [l for v in self.villages for l in v["lamps"]] + F.bridge_lamps(self.bridges)
        self.assertGreaterEqual(len(lamps), 40)
        for l in lamps:
            if "bridge" in l:
                continue
            self.assertGreater(WH.sample(self.hm, l["x"], l["y"]), 1.0)
            i, j = self.cell(l["x"], l["y"])
            self.assertLess(float(self.hm["road"][i, j]), 0.6, "đèn giữa lòng đường")
            self.assertGreater(F._road_near(self.hm, l["x"], l["y"], 6.0), 0.5, "đèn xa đường")

    # ---------- cầu ----------
    def test_four_bridges_land_on_both_banks_with_clearance(self):
        self.assertEqual(len(self.bridges), 4)
        for br in self.bridges:
            for end, z in (("a", br["z0"]), ("b", br["z1"])):
                self.assertGreater(WH.sample(self.hm, *br[end]), 0.8, f"{br['road']} mố {end} rơi xuống nước")
                self.assertAlmostEqual(WH.sample(self.hm, *br[end]), z, delta=0.6)
            a, b = np.array(br["a"]), np.array(br["b"])
            for t in np.linspace(0, 1, 120):
                p = a + (b - a) * t
                g = WH.sample(self.hm, *p)
                if g < 0.0:
                    self.assertGreaterEqual(float(F.deck_z(br, t)), F.BRIDGE_CLEARANCE, f"{br['road']} tĩnh không thấp tại t={t:.2f}")
            self.assertGreaterEqual(len(br["piers"]), max(1, int(br["span"] / 22) - 2))
            for pr in br["piers"]:
                self.assertLess(pr["bed"], float(F.deck_z(br, pr["t"])) - 2.0)

    # ---------- hồ trên cao + giờ trong ngày ----------
    def test_elevated_pools_hold_water(self):
        for p in F.pools():
            self.assertLess(WH.sample(self.hm, p["x"], p["y"]), p["level"] - 1.0, p["name"])

    def test_time_presets(self):
        self.assertTrue({"sang", "trua", "hoang_hon", "dem"} <= set(F.TIME_PRESETS))
        self.assertIn(F.DEFAULT_TIME, F.TIME_PRESETS)
        for name, p in F.TIME_PRESETS.items():
            v = F.sun_vector(p["elev"], p["azim"])
            self.assertAlmostEqual(math.hypot(*v), 1.0, places=6)
            self.assertGreater(v[2], 0.0, name)
        self.assertLess(F.TIME_PRESETS["hoang_hon"]["elev"], 8.0)
        self.assertEqual(F.TIME_PRESETS["dem"]["lamps"], 1.0)
        self.assertEqual(F.TIME_PRESETS["trua"]["lamps"], 0.0)
        self.assertLess(F.TIME_PRESETS["dem"]["sun_energy"], 0.2 * F.TIME_PRESETS["trua"]["sun_energy"])
        # mặt trời Giai đoạn 1 (24°, 225°) = buổi chiều mặc định: tây nam, nắng chiếu về đông bắc
        x, y, _ = F.sun_vector(F.TIME_PRESETS[F.DEFAULT_TIME]["elev"], F.TIME_PRESETS[F.DEFAULT_TIME]["azim"])
        self.assertLess(x, 0)
        self.assertLess(y, 0)


if __name__ == "__main__":
    unittest.main()
