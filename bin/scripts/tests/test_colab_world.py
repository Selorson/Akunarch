"""Chế độ render Thế Giới Mở trên Colab: phần logic thuần của colab_pack.py / colab_world_job.py (không cần Blender, không mạng).

Chạy: python -m unittest tests.test_colab_world  (tại E:\\Akunarch\\bin\\scripts)
"""

import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "world"))
import colab_pack as P  # noqa: E402
import colab_world_job as J  # noqa: E402


class ColabWorldTest(unittest.TestCase):
    def test_arcname_keeps_tree_from_drive_root(self):
        self.assertEqual(P.arcname(Path(r"E:\Akunarch\world\cache\a.blend")), "Akunarch/world/cache/a.blend")
        self.assertEqual(P.arcname(Path(r"e:\Tools-3D\polyhaven\textures\x\Diffuse_2k.jpg")), "Tools-3D/polyhaven/textures/x/Diffuse_2k.jpg")

    def test_arcname_rejects_other_drive(self):
        with self.assertRaises(ValueError):
            P.arcname(Path(r"C:\Users\Admin\tex.jpg"))

    def test_test_preset_is_24_tunnel_frames_from_gate(self):
        f = J.PRESETS["thu"]
        a, b = (int(v) for v in f[f.index("--frames") + 1].split(":"))
        self.assertEqual(b - a + 1, 24)
        self.assertEqual(a, 292)  # khung "ham_cong" của render_world_views
        self.assertEqual(f[f.index("--fly") + 1], "CAM_FLY_HAM")

    def test_cu_estimate_known_and_unknown_gpu(self):
        self.assertAlmostEqual(J.cu_estimate("NVIDIA L4", 3600), 2.33)
        self.assertAlmostEqual(J.cu_estimate("NVIDIA RTX PRO 6000 Blackwell Server Edition", 1800), 6.175)
        self.assertIsNone(J.cu_estimate("NVIDIA A100-SXM4-40GB", 3600))  # chưa có số đo thì không bịa

    def test_safe_extract_blocks_path_escape(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("../thoat.txt", "x")
        with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(buf) as zf:
            with self.assertRaises(RuntimeError):
                J.safe_extract_zip(zf, Path(td) / "goc")

    def test_safe_extract_keeps_tree(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("Akunarch/world/a.txt", "x")
        with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(buf) as zf:
            J.safe_extract_zip(zf, Path(td))
            self.assertTrue((Path(td) / "Akunarch" / "world" / "a.txt").is_file())


if __name__ == "__main__":
    unittest.main()
