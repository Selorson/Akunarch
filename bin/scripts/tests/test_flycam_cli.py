"""Flycam 1.9 + 1.10: lệnh dòng lệnh (scene / recipes / solve / list, cách gọi cũ giữ nguyên) và khung Blender
đọc tiêu cự + roll từng khung (hàm thuần, không cần Blender; 1 lần blender -b chỉ dựng cảnh nếu máy có Blender)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WORLD = Path(__file__).resolve().parent.parent / "world"
sys.path.insert(0, str(WORLD))
import flycam_lens as LENS  # noqa: E402
import world_layout as L  # noqa: E402

PY = sys.executable
BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


def run(*args, env=None):
    e = dict(os.environ, PYTHONIOENCODING="utf-8", AKUNARCH_DB_PATH=str(Path(tempfile.gettempdir()) / "khong_co_db.db"))
    e.update(env or {})
    p = subprocess.run([PY, str(WORLD / "flycam.py"), *args], capture_output=True, text=True, encoding="utf-8", env=e, timeout=300)
    return p


class FlycamCliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="flycam_cli_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_scene_brief_world(self):
        out = self.tmp / "s.json"
        p = run("scene", "world", "--brief", "--out", str(out))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("[FLYCAM_OK]", p.stdout)
        b = json.loads(out.read_text(encoding="utf-8"))
        self.assertIn("e1a", {s["id"] for s in b["subjects"]})

    def test_recipes(self):
        p = run("recipes")
        self.assertEqual(p.returncode, 0, p.stderr)
        lib = json.loads(p.stdout.split("[FLYCAM_OK]")[0])
        self.assertEqual(len(lib["recipes"]), 10)

    def test_solve_three_orders_and_save(self):
        orders = {"prompt": "Bay thấp từ cổng thành lướt qua mặt hồ rồi ngước lên đỉnh tháp, 8 giây", "name": "Thử cổng thành",
                  "ai": {"cli": "claude", "model": "sonnet", "effort": "medium"},
                  "options": [{"recipe": "skim_rise", "subject": "e1a", "duration_sec": 8},
                              {"recipe": "low_giant", "subject": "e1a", "duration_sec": 8},
                              {"recipe": "khong_co", "subject": "e1a", "duration_sec": 8}]}
        src = self.tmp / "orders.json"
        src.write_text(json.dumps(orders, ensure_ascii=False), encoding="utf-8")
        out = self.tmp / "res.json"
        save_dir = self.tmp / "flycam"
        p = run("solve", str(src), "--scope", "world", "--out", str(out), "--save", "--id", "thu-cong-thanh", "--save-dir", str(save_dir))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("[FLYCAM_OK]", p.stdout)
        res = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(len(res["results"]), 3)
        self.assertEqual(len(res["results"][0]["frames"]), 192)
        self.assertIn("công thức", res["results"][2]["error"])
        saved = sorted(save_dir.glob("*.json"))
        self.assertEqual([s.name for s in saved], ["thu-cong-thanh-pa1.json", "thu-cong-thanh-pa2.json"])
        d = json.loads(saved[0].read_text(encoding="utf-8"))
        self.assertEqual(d["schema"], "akunarch.flycam.v2")
        self.assertEqual(d["prompt"], orders["prompt"])
        self.assertEqual(d["ai"]["cli"], "claude")
        self.assertEqual(d["order"]["recipe"], "skim_rise")
        for k in ("created_at", "three_frames", "report", "violations", "waypoints", "fov_deg"):
            self.assertIn(k, d)
        p = run("list", "--scope", "world", "--save-dir", str(save_dir))
        lst = json.loads(p.stdout.split("[FLYCAM_OK]")[0])
        self.assertEqual([x["id"] for x in lst], ["thu-cong-thanh-pa1", "thu-cong-thanh-pa2"])
        self.assertEqual(lst[0]["duration_sec"], 8)

    def test_resolve_raw_saved_file_keeps_pins(self):
        """Kéo điểm trong app = gửi lại bản đặt hàng có ghim -> giải lại."""
        src = self.tmp / "o.json"
        src.write_text(json.dumps({"options": [{"recipe": "orbit", "subject": "e1a", "duration_sec": 6, "pins": [{"u": 0.5, "pos": [430, -330, 80]}]}]}), encoding="utf-8")
        out = self.tmp / "r.json"
        p = run("solve", str(src), "--scope", "world", "--out", str(out))
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(out.read_text(encoding="utf-8"))["results"][0]
        self.assertEqual([w["pos"] for w in r["waypoints"] if w.get("pin")], [[430, -330, 80]])

    def test_old_call_still_works(self):
        src = self.tmp / "old.json"
        shutil.copyfile(L.WORLD_DIR / "flycam" / "eryndor_test.json", src)
        p = run(str(src))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("[FLYCAM_OK]", p.stdout)
        d = json.loads(src.read_text(encoding="utf-8"))
        self.assertEqual(len(d["frames"]), 384)
        self.assertIn("lens_mm", d["frames"][0])

    def test_project_scope_solve(self):
        src = self.tmp / "o.json"
        src.write_text(json.dumps([{"recipe": "dolly_zoom", "subject": "model", "duration_sec": 6}]), encoding="utf-8")
        out = self.tmp / "r.json"
        p = run("solve", str(src), "--scope", "project:eryndor-clocktower-concept", "--out", str(out))
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(out.read_text(encoding="utf-8"))["results"][0]
        self.assertEqual(r["report"]["hard_violations"], 0)


class FlycamPromptTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="flycam_prompt_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_prompt_plan_is_compact_and_complete(self):
        out = self.tmp / "p.json"
        p = run("prompt", "--scope", "world", "--text", "Bay thấp từ cổng thành lướt qua mặt hồ rồi ngước lên đỉnh tháp", "--seconds", "8", "--out", str(out))
        self.assertEqual(p.returncode, 0, p.stderr)
        d = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(set(d), {"system", "user", "schema", "mode"})
        self.assertEqual(d["mode"], "plan")
        for rid in ("orbit", "hero_reveal", "long_take", "dolly_zoom"):
            self.assertIn(rid, d["system"])
        self.assertIn("e1a", d["system"])
        self.assertIn("8", d["user"])
        self.assertIn("3 công thức KHÁC nhau", d["system"])
        self.assertLess(len(d["system"]) + len(d["user"]) + len(json.dumps(d["schema"])), 20000, "agy nhận prompt qua dòng lệnh: phải gọn")
        self.assertNotIn("$schema", d["schema"], "Claude CLI từ chối khuôn có $schema (chạy thật 2026-12-10)")
        self.assertNotIn("$id", d["schema"])
        self.assertIn("$defs", d["schema"])

    def test_prompt_revise_keeps_current_and_pins_and_violations(self):
        cur = self.tmp / "cur.json"
        cur.write_text(json.dumps({"order": {"recipe": "orbit", "subject": "e1a", "duration_sec": 8, "params": {"arc_deg": 90}},
                                   "pins": [{"u": 0.5, "pos": [430, -330, 80]}]}), encoding="utf-8")
        vio = self.tmp / "v.json"
        vio.write_text(json.dumps(["PA1: giây 3,2–4,0: đồi che Tháp Đồng Hồ Eryndor"], ensure_ascii=False), encoding="utf-8")
        out = self.tmp / "p.json"
        p = run("prompt", "--scope", "world", "--text", "cao lên chút đoạn giữa", "--seconds", "10", "--current", str(cur), "--violations", str(vio), "--out", str(out))
        self.assertEqual(p.returncode, 0, p.stderr)
        d = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(d["mode"], "revise")
        self.assertIn("orbit", d["user"])
        self.assertIn("điểm ghim", d["user"])
        self.assertIn("đồi che", d["user"])
        self.assertIn("10", d["user"])


class BlenderKeysTest(unittest.TestCase):
    def test_pure_keys_carry_per_frame_lens_and_roll(self):
        spec = {"frames": [{"pos": [0, 0, 10], "look": [0, 100, 10], "fov_deg": 50, "lens_mm": 24.0, "roll_deg": 0.0},
                           {"pos": [0, 1, 10], "look": [0, 100, 10], "fov_deg": 50, "lens_mm": 48.0, "roll_deg": 15.0}]}
        keys = LENS.blender_keys(spec)
        self.assertEqual([k["frame"] for k in keys], [1, 2])
        self.assertEqual([k["lens"] for k in keys], [24.0, 48.0])
        self.assertEqual(keys[1]["roll_deg"], 15.0)
        old = {"frames": [{"pos": [0, 0, 0], "look": [1, 0, 0], "fov_deg": 50}]}
        self.assertAlmostEqual(LENS.blender_keys(old)[0]["lens"], 38.6, delta=0.05)
        self.assertEqual(LENS.blender_keys(old)[0]["roll_deg"], 0.0)

    @unittest.skipUnless(BLENDER.is_file(), "máy không có Blender 5.2")
    def test_blender_builds_camera_lens_mid_frame(self):
        """blender -b chỉ DỰNG cảnh (không render): camera từ 1 tệp đường bay, đọc lens + ma trận ở khung giữa."""
        tmp = Path(tempfile.mkdtemp(prefix="flycam_bl_"))
        try:
            spec = {"fps": 24, "frames": [{"pos": [0, -50 + i, 20], "look": [0, 100, 20], "fov_deg": 50, "lens_mm": 20.0 + i, "roll_deg": 0.5 * i} for i in range(21)]}
            f = tmp / "fly.json"
            f.write_text(json.dumps(spec), encoding="utf-8")
            out = tmp / "cam.json"
            p = subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python", str(Path(__file__).parent / "blender_flycam_probe.py"), "--", str(f), str(out), "11"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
            self.assertEqual(p.returncode, 0, p.stdout[-2000:] + p.stderr[-2000:])
            cam = json.loads(out.read_text(encoding="utf-8"))
            self.assertAlmostEqual(cam["lens"], 30.0, places=3)
            self.assertAlmostEqual(cam["sensor_width"], 36.0)
            self.assertAlmostEqual(cam["roll_deg"], 5.0, places=2)
            self.assertAlmostEqual(cam["location"][1], -40.0, places=3)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
