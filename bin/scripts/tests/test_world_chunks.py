"""B2/B3/B5 — cắt đại lục thành ô cho app: biên liền, nhà đúng cao độ, slug an toàn, đường bay đúng khuôn."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "world"))

import export_chunks as EC  # noqa: E402
import world_heightmap as WH  # noqa: E402
import world_layout as L  # noqa: E402


class WorldChunksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.houses = L.attach_bounds()
        d = np.load(L.WORLD_DIR / "data" / "heightmap_2m.npz")
        cls.hm = {"h": d["h"], "half": L.HALF, "grid_m": L.GRID_M}
        assert d["h"].shape[0] == int(round(2 * L.HALF / L.GRID_M)) + 1, "heightmap cũ — chạy lại world_heightmap.py"
        tours = sorted((L.WORLD_DIR / "flycam").glob("*.json"))
        cls.out = EC.export(cls.hm, cls.houses, tours)
        cls.by = {(c["chunk_x"], c["chunk_z"]): c for c in cls.out["chunks"]}

    def test_grid_matches_heightmap_points_exactly(self):
        """Điểm (r, c) của ô = đúng điểm lưới 2 m tại toạ độ thế giới đó (không nội suy, không lệch nửa ô)."""
        for (cx, cz), c in list(self.by.items())[::7]:
            v = c["heightmap_values"]
            for r, col in ((0, 0), (32, 17), (64, 64), (5, 60)):
                X = cx * 256 - 128 + 4 * col
                Y = -(cz * 256 - 128 + 4 * r)
                self.assertAlmostEqual(v[r * 65 + col], round(float(WH.sample(self.hm, X, Y)), 2), places=2, msg=(cx, cz, r, col))

    def test_neighbour_edges_are_identical(self):
        """Biên chung 2 ô kề nhau trùng từng giá trị — không khâu tay, không khe hở."""
        n = 0
        for (cx, cz), c in self.by.items():
            v = np.array(c["heightmap_values"]).reshape(65, 65)
            right = self.by.get((cx + 1, cz))
            if right:
                np.testing.assert_array_equal(v[:, -1], np.array(right["heightmap_values"]).reshape(65, 65)[:, 0])
                n += 1
            below = self.by.get((cx, cz + 1))
            if below:
                np.testing.assert_array_equal(v[-1, :], np.array(below["heightmap_values"]).reshape(65, 65)[0, :])
                n += 1
        self.assertGreater(n, 50)

    def test_every_house_placed_once_at_its_absolute_height(self):
        """App đặt nhà ở groundY(tâm) + y. Phải ra đúng mặt đế tuyệt đối — kể cả đảo bay 200 m và phòng ngầm −8 m."""
        seen = {}
        for c in self.out["chunks"]:
            for p in c["placements"]:
                seen[p["slug"]] = (c, p)
        self.assertEqual(set(seen), {h.slug for h in self.houses})
        for h in self.houses:
            c, p = seen[h.slug]
            ground = EC.sample_grid_height(c["heightmap_values"], 65, p["x"], p["z"])
            rel = p["y"]
            app_rel = -0.12 if abs(rel) < 0.01 else (rel - ground if abs(rel) > 4.0 and abs(rel - ground) < 2.5 else rel)
            self.assertAlmostEqual(ground + app_rel, h.base_z, delta=0.05, msg=h.code)
            self.assertTrue(-128 <= p["x"] <= 128 and -128 <= p["z"] <= 128, h.code)
            self.assertTrue(p["glb_path"].endswith(f"{h.slug}.glb") and "_master" not in p["glb_path"])

    def test_deep_sea_chunks_dropped_but_land_kept(self):
        H = self.hm["h"]
        self.assertLess(len(self.out["chunks"]), (L.CHUNK_MAX - L.CHUNK_MIN + 1) ** 2)
        for (cx, cz) in ((0, 0), (-1, -3), (3, 2)):
            self.assertIn((cx, cz), self.by)
        for c in self.out["chunks"]:
            self.assertTrue(max(c["heightmap_values"]) >= EC.DEEP_SEA or c["placements"], c["slug"])
        self.assertGreater(float(H.max()), 380.0, "B0: dãy tuyết phải cao lại sau khi nới bản đồ")

    def test_slugs_unique_and_sign_safe(self):
        slugs = [c["slug"] for c in self.out["chunks"]]
        self.assertEqual(len(slugs), len(set(slugs)))
        self.assertEqual(EC.chunk_slug(-3, 2), "akunalia-xm3-zp2")
        self.assertNotEqual(EC.chunk_slug(-3, 2), EC.chunk_slug(3, -2))
        for s in slugs:
            self.assertRegex(s, r"^akunalia-x[mp]\d-z[mp]\d$")

    def test_sample_grid_height_matches_app_formula(self):
        vals = [float(i % 65 + 2 * (i // 65)) for i in range(65 * 65)]
        self.assertEqual(EC.sample_grid_height(vals, 65, -128, -128), 0.0)
        self.assertEqual(EC.sample_grid_height(vals, 65, 128, 128), 64.0 + 128.0)
        self.assertEqual(EC.sample_grid_height(vals, 65, 2, 0), round((32.5 + 64) * 100) / 100)

    def test_tours_are_three_js_frames(self):
        self.assertTrue(self.out["tours"], "phải có ít nhất 1 đường bay")
        for t in self.out["tours"]:
            self.assertGreater(len(t["frames"]), 10)
            for f in t["frames"]:
                self.assertEqual(len(f), 6)
            self.assertLessEqual(t["fps"], 24)

    def test_spawn_points_stand_on_land_in_front_of_house(self):
        n = 0
        for c in self.out["chunks"]:
            for s in c["spawn_points"]:
                n += 1
                g = EC.sample_grid_height(c["heightmap_values"], 65, s["x"], s["z"])
                self.assertTrue(-128 <= s["x"] <= 128 and -128 <= s["z"] <= 128, s["id"])
                self.assertFalse(math.isnan(g))
                self.assertGreater(g, L.SEA_LEVEL - 0.5, f"{s['id']} đứng dưới nước")
        self.assertEqual(n, sum(1 for h in self.houses if h.kind != "underground"))

    def test_spawn_yaw_looks_at_its_house(self):
        """yaw theo quy ước Three.js (0 = nhìn −z): hướng nhìn từ điểm xuất phát phải chĩa vào tâm nhà (lệch < 5°)."""
        for c in self.out["chunks"]:
            for s in c["spawn_points"]:
                h = next(h for h in self.houses if f"spawn_{h.code.lower()}" == s["id"])
                sx, sz = c["chunk_x"] * 256 + s["x"], c["chunk_z"] * 256 + s["z"]
                to_x, to_z = h.x - sx, -h.y - sz
                yaw = math.radians(s["yaw_deg"])
                fwd = (-math.sin(yaw), -math.cos(yaw))
                cos = (fwd[0] * to_x + fwd[1] * to_z) / math.hypot(to_x, to_z)
                self.assertGreater(cos, math.cos(math.radians(5)), s["id"])


if __name__ == "__main__":
    unittest.main()
