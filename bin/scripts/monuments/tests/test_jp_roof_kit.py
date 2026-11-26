"""Test module mái ngói Nhật `_jp_roof_kit.py` (chạy Blender nền, chỉ dựng lưới CPU, không render)."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
MON = Path(__file__).resolve().parents[1]

PROBE = r'''
import sys, json, math
sys.path.insert(0, r"{mon}")
import bpy
import _jp_roof_kit as rk
bpy.ops.wm.read_factory_settings(use_empty=True)
out = {{}}
ob = rk.build_tiled_slope("slope", eave=[(-5, -3, 0), (5, -3, 0)], ridge=[(-3, 0, 3), (3, 0, 3)],
                          tile_pitch=0.30, sori=0.25, nokizori=0.6)
ob.data.calc_loop_triangles()
zs = [v.co.z for v in ob.data.vertices]
out["slope"] = dict(tris=len(ob.data.loop_triangles), zmin=min(zs), zmax=max(zs),
                    mats=len(ob.data.materials), names=[m.name for m in ob.data.materials])
# điểm giữa mặt mái phải võng xuống dưới đường thẳng nối mép-nóc (sori)
mid = [v.co for v in ob.data.vertices if abs(v.co.x) < 0.2 and abs(v.co.y + 1.5) < 0.2]
out["slope"]["mid_dev_min"] = min(c.z - (c.y + 3.0) for c in mid) if mid else None  # đáy lòng máng so với đường thẳng mép→nóc z = y + 3
# đầu đao vểnh: mép ở góc cao hơn mép giữa
eave_corner = [v.co.z for v in ob.data.vertices if abs(v.co.y + 3) < 0.25 and abs(v.co.x) > 4.6]
eave_mid = [v.co.z for v in ob.data.vertices if abs(v.co.y + 3) < 0.25 and abs(v.co.x) < 0.4]
out["slope"]["corner_minus_mid"] = (min(eave_corner) - min(eave_mid)) if eave_corner and eave_mid else None
roof = rk.build_irimoya_roof("roof", width=12.0, depth=9.0, eave_z=0.0, ridge_z=6.0, overhang=0.0)
roof.data.calc_loop_triangles()
xs = [v.co.x for v in roof.data.vertices]; ys = [v.co.y for v in roof.data.vertices]; zs = [v.co.z for v in roof.data.vertices]
out["roof"] = dict(tris=len(roof.data.loop_triangles), w=max(xs) - min(xs), d=max(ys) - min(ys), zmax=max(zs))
# mái đủ trang trí: onigawara, ván diềm, mắt cáo hồi viền vàng (slot 2 = vàng)
mats3 = [bpy.data.materials.new(n) for n in ("t_tile", "t_trim", "t_gold")]
full = rk.build_irimoya_roof("full", width=12.0, depth=9.0, eave_z=0.0, ridge_z=6.0, overhang=1.0, mats=mats3, onigawara_h=0.95)
me = full.data
gold = [p for p in me.polygons if me.materials[p.material_index].name == "t_gold"]
fascia = [p for p in me.polygons if me.materials[p.material_index].name == "t_trim" and abs(p.normal.z) < 0.3
          and p.center.z < 0.9 and (abs(p.center.y) > 5.0 or abs(p.center.x) > 6.5)]
zs = [v.co.z for v in me.vertices]
out["full"] = dict(gold=len(gold), fascia=len(fascia), zmax=max(zs), mats=len(me.materials))
# hiên karahafu: biên dạng mặt trước lồi giữa, lõm hai bên, vểnh ở mút
k = rk.build_karahafu("kara", width=4.0, depth=3.0, eave_z=0.0, crest_z=1.6, overhang=0.3, mats=mats3)
kv = [v.co for v in k.data.vertices]
yf = min(c.y for c in kv)
front = [c for c in kv if c.y < yf + 0.45]
hw = max(abs(c.x) for c in front)
def zmax_at(s, tol=0.06):
    zz = [c.z for c in front if abs(abs(c.x) / hw - s) < tol]
    return max(zz) if zz else None
kg = [p for p in k.data.polygons if k.data.materials[p.material_index].name == "t_gold"]
k.data.calc_loop_triangles()
out["kara"] = dict(z0=zmax_at(0.0), zq=zmax_at(0.8), z1=zmax_at(0.97, 0.03), gold=len(kg), tris=len(k.data.loop_triangles))
print("ROOFKIT_JSON" + json.dumps(out))
'''


@unittest.skipUnless(BLENDER.is_file(), "Không có Blender 5.2")
class JpRoofKitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory(prefix="akun_roofkit_") as td:
            probe = Path(td) / "probe.py"
            probe.write_text(PROBE.format(mon=str(MON)), encoding="utf-8")
            r = subprocess.run([str(BLENDER), "--background", "--python-exit-code", "1", "--python", str(probe)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        line = next((l for l in r.stdout.splitlines() if l.startswith("ROOFKIT_JSON")), None)
        if line is None:
            raise AssertionError(r.stdout[-3000:] + r.stderr[-3000:])
        cls.out = json.loads(line[len("ROOFKIT_JSON"):])

    def test_slope_has_real_tile_relief_and_two_materials(self):
        s = self.out["slope"]
        self.assertGreater(s["tris"], 2_000, "mặt mái phải có hàng ngói nổi khối, không phải tấm phẳng")
        self.assertEqual(s["mats"], 2, "ngói + bờ nóc/đầu ngói")

    def test_slope_sori_concave(self):
        # đường thẳng mép (z 0, y −3) → nóc (z 3, y 0) là z = y + 3; đáy lòng máng giữa mái phải võng rõ (sori 0,25)
        s = self.out["slope"]
        self.assertIsNotNone(s["mid_dev_min"])
        self.assertLess(s["mid_dev_min"], -0.18)

    def test_slope_nokizori_upturned_corners(self):
        s = self.out["slope"]
        self.assertIsNotNone(s["corner_minus_mid"])
        self.assertGreater(s["corner_minus_mid"], 0.3)

    def test_irimoya_roof_dimensions_and_budget(self):
        r = self.out["roof"]
        self.assertAlmostEqual(r["w"], 12.0, delta=0.8)
        self.assertAlmostEqual(r["d"], 9.0, delta=0.8)
        self.assertAlmostEqual(r["zmax"], 6.0, delta=0.6)
        self.assertLess(r["tris"], 120_000, "một mái bái điện phải gọn trong ngân sách")

    def test_irimoya_ornaments_onigawara_fascia_gold_lattice(self):
        f = self.out["full"]
        self.assertEqual(f["mats"], 3, "ngói + trim + vàng")
        self.assertGreater(f["gold"], 200, "mắt cáo đầu hồi + viền vàng phải có khối thật")
        self.assertGreaterEqual(f["fascia"], 8, "ván diềm đứng dưới mép mái 4 phía")
        self.assertGreater(f["zmax"], 6.0 + 0.5, "onigawara phải nhô trên bờ nóc")

    def test_karahafu_cusped_profile(self):
        k = self.out["kara"]
        self.assertIsNotNone(k["z0"]); self.assertIsNotNone(k["zq"]); self.assertIsNotNone(k["z1"])
        self.assertGreater(k["z0"] - k["zq"], 0.8, "giữa vòm karahafu phải cao hơn hẳn chân vòm")
        self.assertGreater(k["z1"], k["zq"] + 0.05, "mút karahafu phải vểnh lên")
        self.assertGreater(k["gold"], 20, "viền vàng ván gió karahafu")
        self.assertGreater(k["tris"], 1_500, "mặt karahafu lợp ngói nổi khối")


if __name__ == "__main__":
    unittest.main()
