"""Test file camera đi kèm `.glb` cho render_glb_preview_card (góc khớp concept, nền sáng, HDRI)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from preview_camera_sidecar import load_camera_sidecar  # noqa: E402


class CameraSidecarTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="akun_sidecar_test_"))

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel: str, data) -> Path:
        p = self.tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data) if not isinstance(data, str) else data, encoding="utf-8")
        return p

    def test_no_sidecar_returns_none(self):
        glb = self.write("a.glb", "x")
        self.assertIsNone(load_camera_sidecar(glb))

    def test_reads_sidecar_next_to_glb_with_defaults(self):
        glb = self.write("a.glb", "x")
        self.write("a.camera.json", {"cam_loc": [1, 2, 3], "target": [0, 0, 0], "lens": 81.2})
        cam = load_camera_sidecar(glb)
        self.assertEqual(cam["cam_loc"], [1.0, 2.0, 3.0])
        self.assertEqual(cam["target"], [0.0, 0.0, 0.0])
        self.assertAlmostEqual(cam["lens"], 81.2)
        self.assertEqual((cam["width"], cam["height"]), (1024, 1024))
        self.assertEqual(cam["background"], [1.0, 1.0, 1.0])
        self.assertIsNone(cam["hdri"])

    def test_master_copy_falls_back_to_runtime_folder(self):
        glb = self.write("clockwork/_master/a.glb", "x")
        self.write("clockwork/a.camera.json", {"cam_loc": [1, 2, 3], "target": [0, 0, 1], "lens": 50})
        self.assertIsNotNone(load_camera_sidecar(glb))

    def test_hex_background_and_hdri(self):
        glb = self.write("a.glb", "x")
        hdr = self.write("sky.exr", "x")
        self.write("a.camera.json", {"cam_loc": [1, 2, 3], "target": [0, 0, 0], "lens": 50,
                                     "background": "#090d16", "hdri": str(hdr), "hdri_strength": 0.8,
                                     "sun": {"rot_deg": [40, 0, 30], "energy": 3.0}})
        cam = load_camera_sidecar(glb)
        self.assertAlmostEqual(cam["background"][0], 9 / 255.0)
        self.assertEqual(cam["hdri"], str(hdr))
        self.assertAlmostEqual(cam["hdri_strength"], 0.8)
        self.assertEqual(cam["sun"]["energy"], 3.0)

    def test_rejects_missing_keys_and_missing_hdri(self):
        glb = self.write("a.glb", "x")
        self.write("a.camera.json", {"cam_loc": [1, 2, 3], "lens": 50})
        with self.assertRaises(ValueError):
            load_camera_sidecar(glb)
        self.write("a.camera.json", {"cam_loc": [1, 2, 3], "target": [0, 0, 0], "lens": 50,
                                     "hdri": str(self.tmp / "missing.exr")})
        with self.assertRaises(ValueError):
            load_camera_sidecar(glb)


if __name__ == "__main__":
    unittest.main()
