"""Phòng giọng VN (Đợt 5 · GĐ3): `--engine omnivoice` đưa cả câu tiếng Việt qua OmniVoice và chuyển đúng
thông số hồ sơ giọng (speed / seed / extra) — hàm thuần, không nạp mô hình, không cần GPU."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import synthesize_local_tts as T  # noqa: E402


class OmniVoiceKwargsTest(unittest.TestCase):
    def test_clone_vi_with_profile_params(self):
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            ref = f.name
        item = {
            "lang": "vi",
            "text": "Anh đi hông?",
            "ref_audio": ref,
            "ref_text": "Gió lạnh thổi qua sân tháp.",
            "speed": 1.15,
            "seed": 7,
            "extra": {"num_step": 32, "guidance_scale": 2.5, "khong_co": 1},
        }
        kw = T._omnivoice_kwargs(item)
        self.assertEqual(kw["text"], "Anh đi hông?")
        self.assertEqual(kw["language"], "vi")
        self.assertEqual(kw["ref_audio"], ref)
        self.assertEqual(kw["ref_text"], "Gió lạnh thổi qua sân tháp.")
        self.assertAlmostEqual(kw["speed"], 1.15)
        self.assertEqual(kw["num_step"], 32)
        self.assertEqual(kw["guidance_scale"], 2.5)
        self.assertNotIn("khong_co", kw)
        self.assertNotIn("seed", kw)
        self.assertNotIn("instruct", kw)
        Path(ref).unlink()

    def test_en_without_ref_keeps_old_behaviour(self):
        kw = T._omnivoice_kwargs({"lang": "en", "text": "Hello.", "voice": "male"})
        self.assertEqual(kw, {"text": "Hello.", "instruct": T.EN_VOICE_INSTRUCT_PRESETS["male"], "num_step": 24})


class EngineRoutingTest(unittest.TestCase):
    def test_engine_omnivoice_sends_vi_lines_to_omnivoice(self):
        tmp = Path(tempfile.mkdtemp())
        batch = tmp / "job.json"
        report = tmp / "report.json"
        batch.write_text(json.dumps([{"id": "n1", "lang": "vi", "text": "Chào.", "out_path": str(tmp / "n1.wav")}]), encoding="utf-8")
        calls = []

        def fake_dispatch(python_exe, worker, items):
            calls.append((worker, items))
            return [{"id": it["id"]} for it in items]

        argv = ["synthesize_local_tts.py", "--engine", "omnivoice", "--batch-json", str(batch), "--report-json", str(report)]
        with mock.patch.object(T, "_dispatch_worker_subprocess", fake_dispatch), mock.patch.object(sys, "argv", argv):
            self.assertEqual(T.main(), 0)
        self.assertEqual([w for w, _ in calls], ["omnivoice"])
        self.assertEqual(calls[0][1][0]["lang"], "vi")

    def test_default_engine_still_routes_vi_to_vieneu(self):
        tmp = Path(tempfile.mkdtemp())
        batch = tmp / "job.json"
        batch.write_text(json.dumps([{"id": "n1", "lang": "vi", "text": "Chào.", "out_path": str(tmp / "n1.wav")}]), encoding="utf-8")
        calls = []
        argv = ["synthesize_local_tts.py", "--batch-json", str(batch)]
        with mock.patch.object(T, "_dispatch_worker_subprocess", lambda p, w, items: calls.append(w) or []), mock.patch.object(sys, "argv", argv):
            T.main()
        self.assertEqual(calls, ["vieneu"])


if __name__ == "__main__":
    unittest.main()
