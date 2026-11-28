"""REM-79: phần thuần của bộ đóng gói chunk trong author_live_workbenches_p2_p4.py (không đụng ổ E:/DB sống)."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from author_live_workbenches_p2_p4 import plan_model_bundle, safe_episode_slug  # noqa: E402


class ChunkBundleTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _glb(self, rel: str) -> Path:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"glTF")
        return p

    def test_same_basename_different_sources_get_distinct_archive_names(self):
        a, b = self._glb("a/altar.glb"), self._glb("b/altar.glb")
        bundle, paths = plan_model_bundle([{"glb_path": str(a)}, {"glb_path": str(b)}], resolve=lambda p: p)
        self.assertEqual(paths, ["models/altar.glb", "models/altar_2.glb"])
        self.assertEqual(bundle, {"models/altar.glb": a, "models/altar_2.glb": b})

    def test_same_source_twice_is_bundled_once(self):
        a = self._glb("a/altar.glb")
        bundle, paths = plan_model_bundle([{"glb_path": str(a)}, {"glb_path": str(a)}], resolve=lambda p: p)
        self.assertEqual(paths, ["models/altar.glb", "models/altar.glb"])
        self.assertEqual(list(bundle), ["models/altar.glb"])

    def test_missing_source_is_a_clear_error(self):
        with self.assertRaisesRegex(FileNotFoundError, "ghost.glb"):
            plan_model_bundle([{"glb_path": str(self.root / "ghost.glb")}], resolve=lambda p: p)

    def test_episode_slug_cannot_escape_projects_root(self):
        self.assertEqual(safe_episode_slug("vn-zyberon-sanctum-prelude"), "vn-zyberon-sanctum-prelude")
        s = safe_episode_slug("../..\Evil Ep/x")
        self.assertRegex(s, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        with self.assertRaises(ValueError):
            safe_episode_slug("..")


if __name__ == "__main__":
    unittest.main()
