"""Xưởng Thế Giới Mở: kiểm bố cục 17 nhà, địa hình ổ cắm, phòng ngầm/đảo bay, Flycam và toạ độ ô chunk.

Chạy: python -m unittest tests.test_world_layout  (tại E:\\Akunarch\\bin\\scripts)
"""

import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "world"))
import flycam as FC  # noqa: E402
import world_heightmap as WH  # noqa: E402
import world_layout as L  # noqa: E402

SURFACE = ("ground", "coastal")


class WorldLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.houses = L.attach_bounds()
        cls.hm = WH.build(houses=cls.houses)

    def h(self, x, y):
        return WH.sample(self.hm, x, y)

    def test_17_real_houses_no_mechanism_and_files_untouched_paths(self):
        slugs = [h.slug for h in self.houses]
        self.assertEqual(len(slugs), 17)
        self.assertEqual(len(set(slugs)), 17)
        expected = {p.name for p in L.PROJECTS.iterdir() if p.is_dir() and p.name != "pha" and (p / "clockwork" / f"{p.name}.glb").is_file()}
        self.assertEqual(set(slugs), expected)
        for h in self.houses:
            self.assertNotIn("_mechanism", h.glb)
            self.assertTrue(Path(h.glb).is_file(), h.glb)

    def test_ktx2_runtime_falls_back_to_master(self):
        p = L.resolve_glb("eryndor-clocktower-concept")
        self.assertNotIn("KHR_texture_basisu", L.read_glb_json(p).get("extensionsUsed", []))

    def test_surface_houses_keep_distance(self):
        surf = [h for h in self.houses if h.kind in SURFACE]
        for i, a in enumerate(surf):
            for b in surf[i + 1 :]:
                self.assertGreater(L.footprint_gap(a, b), 60.0, f"{a.code}-{b.code}")

    def test_sockets_are_flat_at_base(self):
        for h in self.houses:
            if h.kind not in SURFACE:
                continue
            hx, hy = h.half_xy
            for fx in (-0.95, 0, 0.95):
                for fy in (-0.95, 0, 0.95):
                    lx, ly = fx * hx, fy * hy
                    a = math.radians(h.rot_deg)
                    x = h.x + lx * math.cos(a) - ly * math.sin(a)
                    y = h.y + lx * math.sin(a) + ly * math.cos(a)
                    self.assertAlmostEqual(self.h(x, y), h.base_z, delta=0.05, msg=f"{h.code} ({fx},{fy})")

    def test_houses_not_sunk_in_pits(self):
        """Vành đất ngay ngoài ổ cắm không được cao hơn mặt đế quá 25 m (tránh 'đào hố' như Meru 120 m bản nháp đầu)."""
        for h in self.houses:
            if h.kind != "ground":
                continue
            r = math.hypot(*h.half_xy) + h.pad_falloff + 15
            ring = [self.h(h.x + r * math.cos(t), h.y + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
            self.assertLess(float(np.median(ring)) - h.base_z, 25.0, h.code)

    def test_underground_rooms_fully_covered(self):
        for h in self.houses:
            if h.kind != "underground":
                continue
            for x, y in h.corners() + [(h.x, h.y)]:
                self.assertGreater(self.h(x, y), h.z_top + 3.0, h.code)

    def test_floating_islands_clear_of_ground(self):
        """Q3: đảo bay mặt đế 200 m, đáy cách đất ≥ 120 m ở mọi điểm dưới đảo."""
        for h in self.houses:
            if h.kind != "floating":
                continue
            self.assertEqual(h.base_z, 200.0)
            hx, hy = h.half_xy
            pts = [(h.x + fx * hx, h.y + fy * hy) for fx in np.linspace(-1, 1, 9) for fy in np.linspace(-1, 1, 9)]
            under = max(self.h(x, y) for x, y in pts)
            self.assertGreaterEqual(h.z_bottom - under, 120.0)

    def test_mountain_tarn_under_floating_island(self):
        """Q3: hồ núi dưới đảo — lòng hồ thấp hơn mặt nước, bờ khép kín (trừ chỗ thác đổ vào)."""
        cx, cy, r = L.A5_TARN
        lvl = L.A5_TARN_LEVEL
        self.assertLess(self.h(cx, cy), lvl - 1.0)
        rim = [self.h(cx + (r + 5) * math.cos(t), cy + (r + 5) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 72, endpoint=False)]
        self.assertGreaterEqual(sum(z >= lvl + 0.3 for z in rim) / len(rim), 0.9, "hồ núi hở bờ")
        a5 = L.house("A5")
        self.assertLess(math.hypot(cx - a5.x, cy - a5.y), r, "hồ phải nằm dưới bóng đảo")

    def test_waterfalls_have_source_cliff_and_pool(self):
        """Mỗi thác: hồ đầu nguồn khép kín trên mỏm, mép thác ở mực nguồn, rơi thẳng ≥ 20 m xuống hồ dưới."""
        self.assertEqual(len(L.WATERFALLS), 3)
        roads = self.hm["road"]
        for f in L.WATERFALLS:
            fx, fy = f.unit()
            sx, sy = f.source
            self.assertGreaterEqual(f.top_z - f.bottom_z, 20.0, f.code)
            self.assertLess(self.h(sx, sy), f.top_z - 1.0, f"{f.code} không có lòng hồ nguồn")
            ring = [self.h(sx + (f.pool_r + 4) * math.cos(t), sy + (f.pool_r + 4) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
            self.assertGreaterEqual(sum(z >= f.top_z + 0.3 for z in ring) / len(ring), 0.8, f"{f.code} hồ nguồn hở bờ")
            # mép thác ngang mực nguồn, 5 m hạ lưu đã ở dưới mực hồ dưới
            self.assertAlmostEqual(self.h(f.lip[0] - fx * 2.0, f.lip[1] - fy * 2.0), f.top_z - 0.5, delta=0.8, msg=f.code)
            self.assertLessEqual(self.h(f.lip[0] + fx * 5.0, f.lip[1] + fy * 5.0), f.bottom_z + 0.5, f.code)
            if f.lower:
                self.assertLess(self.h(f.lower[0], f.lower[1]), f.bottom_z - 1.0, f.code)
            # không đè đường / ổ cắm nhà
            for x, y in (f.lip, (sx, sy)):
                i, j = int(round((L.HALF - y) / L.GRID_M)), int(round((x + L.HALF) / L.GRID_M))
                self.assertLess(float(roads[max(0, i - 6) : i + 7, max(0, j - 6) : j + 7].max()), 0.05, f"{f.code} đè đường")
                for h in self.houses:
                    if h.kind in SURFACE:
                        self.assertGreater(float(WH.socket_dist(h, np.array(x), np.array(y))), 20.0, f"{f.code} sát {h.code}")

    def test_buried_tray_in_snowy_rock_mound(self):
        """Q4: bệ Đô Thị Xoáy Ốc chôn kín trong gò đá phủ tuyết, cao tới thềm trên của bệ."""
        h = L.house("E1B")
        self.assertGreaterEqual(h.bury_h, 12.0)
        snow = self.hm["snow"]
        hx, hy = h.half_xy
        for t in np.linspace(0, 2 * math.pi, 96, endpoint=False):
            c, s = math.cos(t), math.sin(t)
            k = 1.0 / max(abs(c) / hx, abs(s) / hy)  # tia tới mép đế
            for off in (1.5, 3.0, 5.0):
                x, y = h.x + c * (k + off * 1.0), h.y + s * (k + off * 1.0)
                self.assertGreaterEqual(self.h(x, y), h.base_z + h.bury_h - 0.6, f"lộ bệ tại góc {math.degrees(t):.0f}° +{off} m")
            i, j = int(round((L.HALF - (h.y + s * (k + 4))) / L.GRID_M)), int(round((h.x + c * (k + 4) + L.HALF) / L.GRID_M))
            self.assertGreater(float(snow[i, j]), 0.6, "gò chưa phủ tuyết")

    def test_coastal_bays_have_natural_shore(self):
        """Q2: vịnh trước 3 nhà ven biển có bờ khúc khuỷu (không còn bán nguyệt/hình nêm đều) và bãi thoải."""
        for h in self.houses:
            if h.kind != "coastal":
                continue
            fx, fy = h.front
            d0 = h.half_xy[1] + 45
            cx, cy = h.x + fx * d0, h.y + fy * d0
            # khoảng cách tới bờ theo tia, đối xứng qua trục mặt nhà: bờ đều (bán nguyệt/nêm) cho r(+φ) = r(−φ)
            axis = math.atan2(-fy, -fx)  # hướng từ tâm vịnh nhìn ngược về nhà
            asym = []
            for phi in np.radians(np.arange(10, 171, 4)):
                rr = []
                for t in (axis + phi, axis - phi):
                    rr.append(next((r for r in np.arange(4, 260, 2.0) if self.h(cx + r * math.cos(t), cy + r * math.sin(t)) > 0.0), None))
                if None not in rr:
                    asym.append(abs(rr[0] - rr[1]) / (0.5 * (rr[0] + rr[1])))
            self.assertGreater(len(asym), 12, h.code)
            self.assertGreater(float(np.mean(asym)), 0.08, f"{h.code} bờ vịnh đối xứng đều ({np.mean(asym):.3f})")  # bờ v1: 0,021
            # bãi thoải: trong 160 m quanh vịnh, ngoài 8 m sát đế, không có bậc > 2,4 m giữa 2 ô lưới cạnh nhau ở dải ven bờ
            g = self.hm["h"]
            i0, j0 = int((L.HALF - cy) / L.GRID_M), int((cx + L.HALF) / L.GRID_M)
            ia, ib = max(0, i0 - 80), min(g.shape[0], i0 + 80)
            ja, jb = max(0, j0 - 80), min(g.shape[1], j0 + 80)
            sub = g[ia:ib, ja:jb]
            ys, xs = np.mgrid[ia:ib, ja:jb]
            X, Y = xs * L.GRID_M - L.HALF, L.HALF - ys * L.GRID_M
            near_tray = (WH.socket_dist(h, X, Y) < 8.0) | WH.tunnel_keepout(self.hm, X, Y, pad=4.0)  # hào hầm có tường chắn
            shore = (np.abs(sub) < 3.0) & ~near_tray
            step = np.maximum(np.abs(np.diff(sub, axis=0, append=sub[-1:])), np.abs(np.diff(sub, axis=1, append=sub[:, -1:])))
            self.assertLessEqual(float(step[shore].max()), 2.4, f"{h.code} bờ dựng đứng")

    def test_north_face_slopes_gently_to_sea(self):
        """Q6: mặt bắc dãy tuyết thoải thành sườn băng ra biển — không vách đứng (≤ 52°), bờ băng dưới 150 m ≤ 39°, có băng phủ."""
        g, snow = self.hm["h"], self.hm["snow"]
        for X in range(-700, 701, 50):
            j = int(round((X + L.HALF) / L.GRID_M))
            col = g[:, j]
            i_top = int(np.argmax(col[: int((L.HALF - 600) / L.GRID_M)]))  # đỉnh cao nhất phía bắc Y=600
            land = np.where(col[: i_top + 1] > 0)[0]
            if col[i_top] < 120 or not len(land):
                continue
            # mặt bắc xuống biển = 350 m tính từ bờ (phần sâu hơn là núi nội địa, được phép dốc kiểu núi cao)
            face = col[land.min() : min(i_top + 1, land.min() + 176)]
            grad = np.abs(face[5:] - face[:-5]) / 10.0
            self.assertLessEqual(float(grad.max()), L.NORTH_MAX_GRADE, f"X={X}: sườn bắc dốc {math.degrees(math.atan(grad.max())):.0f}°")
            apron = grad[:96]  # 200 m đầu: bờ băng
            self.assertLessEqual(float(apron.max()), L.NORTH_APRON_MAX_GRADE, f"X={X}: bờ băng dốc {math.degrees(math.atan(apron.max())):.0f}°")
            mid = land.min() + (i_top - land.min()) // 3
            self.assertGreater(float(snow[mid, j]), 0.5, f"X={X}: sườn bắc chưa phủ băng")

    def test_four_bridges_and_no_road_through_tunnel(self):
        """Đúng 4 cầu qua mặt nước thật (≥ 40 m); không tuyến đường nào cắt qua hào hở của hầm Khu 9
        (đường chạy trên nóc phòng ngầm thì được: đất phủ ~19 m)."""
        self.assertEqual(sorted(b["road"] for b in self.hm["bridges"]), ["A1-E4B", "A3-E3", "A4-E5", "E4A-E1A"])
        self.assertTrue(all(b["len_m"] >= 40.0 for b in self.hm["bridges"]))
        g = self.hm["h"]
        ys, xs = np.mgrid[0 : g.shape[0], 0 : g.shape[1]]
        opened = np.array([s[:2] for s in self.hm["tunnel"]["samples"] if s[3]], float)
        d, _ = WH.dist_to_polyline(xs * L.GRID_M - L.HALF, L.HALF - ys * L.GRID_M, opened)
        self.assertLess(float(self.hm["road"][d < L.TUNNEL["half_w"] + L.TUNNEL["wall"] + 4.0].max()), 0.05)

    def test_land_never_touches_map_edge(self):
        """Đất không được chạm mép lưới địa hình (mép lưới chính là vách cắt); viền 2 ô ngoài cùng phải là biển."""
        g = self.hm["h"]
        edge = np.concatenate([g[:2].ravel(), g[-2:].ravel(), g[:, :2].ravel(), g[:, -2:].ravel()])
        self.assertLess(float(edge.max()), -0.5)

    def test_tunnel_khu9_ramp_and_corridor(self):
        """Q5: cửa hầm trên đất liền cạnh phế tích, dốc ≤ 15% xuống sàn phòng E8B, đoạn hở là hào, đoạn ngầm có đất phủ."""
        T = self.hm["tunnel"]
        e8a, e8b = L.house("E8A"), L.house("E8B")
        hx, hy = T["samples"][0][:2]
        self.assertGreater(float(WH.socket_dist(e8a, np.array(hx), np.array(hy))), 3.0, "cửa hầm lấn đế phế tích")
        self.assertLess(math.hypot(hx - e8a.x, hy - e8a.y), 90.0, "cửa hầm phải cạnh phế tích")
        self.assertGreater(T["samples"][0][2], 1.0)
        floors = np.array([s[2] for s in T["samples"]])
        steps = np.array([math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(T["samples"], T["samples"][1:])])
        self.assertLessEqual(float((np.abs(np.diff(floors)) / steps).max()), L.TUNNEL["max_grade"] + 1e-6)
        self.assertTrue(np.all(np.diff(floors) <= 1e-6), "dốc phải đi xuống liên tục")
        self.assertAlmostEqual(floors[-1], e8b.base_z, delta=0.05)
        opened = [s for s in T["samples"] if s[3]]
        covered = [s for s in T["samples"] if not s[3]]
        self.assertGreater(len(opened), 5)
        self.assertGreater(len(covered), 5)
        self.assertTrue(all(s[3] for s in T["samples"][: len(opened)]), "đoạn hở phải liền ở đầu dốc")
        for x, y, fl, _ in opened[:-1]:  # mẫu cuối nằm sát mặt cổng hầm
            self.assertAlmostEqual(self.h(x, y), fl, delta=0.35, msg=f"hào chưa khắc tại ({x:.0f},{y:.0f})")
        roof = L.TUNNEL["height"] + L.TUNNEL["slab"] + L.TUNNEL["cover_min"]
        portal_xy = T["samples"][T["portal"]][:2]
        for x, y, fl, _ in covered:
            if math.hypot(x - portal_xy[0], y - portal_xy[1]) < 3.0:
                continue  # mặt cổng hầm: khung bê tông che, lưới 2 m nội suy giữa hào và đồi
            self.assertGreaterEqual(self.h(x, y), fl + roof - 0.05, f"đất phủ mỏng tại ({x:.0f},{y:.0f})")
        # không có mặt nước biển nào đi qua khu ngầm (sàn dưới mực nước biển)
        ch = L.TUNNEL["chamber"]
        for x, y in [(s[0], s[1]) for s in covered] + e8b.corners() + [ch["center"]]:
            self.assertGreater(self.h(x, y), 1.0)
        wet = WH.water_mask(self.hm, cell=1)
        for x, y, *_ in T["samples"]:
            i, j = int(round((L.HALF - y) / L.GRID_M)), int(round((x + L.HALF) / L.GRID_M))
            self.assertFalse(wet[i - 3 : i + 4, j - 3 : j + 4].any(), f"mặt nước biển đi qua hầm tại ({x:.0f},{y:.0f})")
        rx, ry = L.RIVER[4]
        self.assertTrue(wet[int(round((L.HALF - ry) / L.GRID_M)), int(round((rx + L.HALF) / L.GRID_M))], "mặt nạ nước làm mất sông")

    def test_flycam_tunnel_dives_into_khu9(self):
        """Đường bay chui hầm: đi từ trời xuống cửa hầm, qua hành lang tới buồng laser, không xuyên đất ngoài lòng hầm."""
        spec = json.loads((L.WORLD_DIR / "flycam" / "khu9_ham.json").read_text(encoding="utf-8"))
        res = FC.solve(spec, self.hm, self.houses)
        rep = res["report"]
        self.assertEqual(rep["tunnel_violations"], 0)
        self.assertGreaterEqual(rep["tunnel_frames"], 0.3 * rep["frames"])
        self.assertGreaterEqual(rep["min_tunnel_clear_m"], 0.6)
        self.assertGreaterEqual(rep["min_agl_m"], spec["min_agl"] - 0.01)
        self.assertLessEqual(rep["max_speed_mps"], 50.0)
        self.assertLessEqual(rep["max_accel_mps2"], 15.0)
        first, last = res["frames"][0]["pos"], res["frames"][-1]["pos"]
        self.assertGreater(first[2], self.h(first[0], first[1]) + 30.0, "phải bắt đầu trên trời")
        cx, cy = L.TUNNEL["chamber"]["center"]
        self.assertLess(math.hypot(last[0] - cx, last[1] - cy), 5.0, "phải kết thúc trong buồng laser")
        self.assertLess(last[2], 0.0)

    def test_coastal_houses_face_open_sea(self):
        for h in self.houses:
            if h.kind != "coastal":
                continue
            fx, fy = h.front
            d = h.half_xy[1] + 40
            self.assertLess(self.h(h.x + fx * d, h.y + fy * d), 0.0, h.code)

    def test_inland_houses_on_dry_land(self):
        for h in self.houses:
            if h.kind == "ground":
                self.assertGreater(h.base_z, L.SEA_LEVEL + 1.0, h.code)

    def test_raised_trays_get_earth_berm(self):
        """Đế nổi (Xoáy Ốc có tường đế ~6 m) phải được đắp gờ đất ngay ngoài mép đế."""
        h = L.house("E1B")
        self.assertGreater(h.rim_z, 3.0)
        hx, _ = h.half_xy
        self.assertGreater(self.h(h.x + hx + 3.0, h.y), h.base_z + h.rim_z - 1.5)

    def test_three_placement_roundtrip_inside_chunk(self):
        for h in self.houses:
            pl = h.three_placement()
            self.assertTrue(-128 <= pl["x"] <= 128 and -128 <= pl["z"] <= 128, h.code)
            self.assertTrue(L.CHUNK_MIN <= pl["chunk_x"] <= L.CHUNK_MAX and L.CHUNK_MIN <= pl["chunk_z"] <= L.CHUNK_MAX)
            # gốc glb + tâm cục bộ đã quay = (x, y) thế giới
            ox = pl["x"] + pl["chunk_x"] * L.CHUNK
            oy = -(pl["z"] + pl["chunk_z"] * L.CHUNK)
            lx, ly = h.local_center
            a = math.radians(h.rot_deg)
            self.assertAlmostEqual(ox + lx * math.cos(a) - ly * math.sin(a), h.x, delta=0.01)
            self.assertAlmostEqual(oy + lx * math.sin(a) + ly * math.cos(a), h.y, delta=0.01)

    def test_flycam_eryndor_is_safe_and_smooth(self):
        spec = json.loads((L.WORLD_DIR / "flycam" / "eryndor_test.json").read_text(encoding="utf-8"))
        res = FC.solve(spec, self.hm, self.houses)
        rep = res["report"]
        self.assertGreaterEqual(rep["min_agl_m"], spec["min_agl"] - 0.01)
        self.assertGreaterEqual(rep["min_house_gap_m"], spec["min_house_gap"] - 0.01)
        self.assertLessEqual(rep["max_speed_mps"], 50.0)
        self.assertLessEqual(rep["max_accel_mps2"], 15.0)
        self.assertLessEqual(rep["occluded_frames"], 3, "đất che tầm nhìn quá 3 khung")
        tower = L.house("E1A")
        closest = min(FC.house_gap(tower, f["pos"]) for f in res["frames"])
        self.assertLess(closest, 30.0, "đường bay phải đi QUA tháp Eryndor")

    def test_flycam_lifts_path_that_hits_terrain(self):
        """Tự phá: đường bay cắm thẳng vào núi phải được nâng lên trên mặt đất."""
        spec = {"duration_sec": 4, "fps": 24, "min_agl": 8, "min_house_gap": 5,
                "waypoints": [{"pos": [-330, 500, 150], "look": [-330, 900, 200]}, {"pos": [-330, 800, 150], "look": [-330, 900, 200]}]}
        res = FC.solve(spec, self.hm, self.houses)
        self.assertGreater(res["report"]["lift_passes"], 0)
        self.assertGreaterEqual(res["report"]["min_agl_m"], 7.99)


if __name__ == "__main__":
    unittest.main()
