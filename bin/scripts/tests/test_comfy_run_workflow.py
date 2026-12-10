"""Bộ kiểm thử cho comfy_run_workflow.py: cả nhánh thuần lẫn nhánh Remote Colab (mock HTTP server)."""

from __future__ import annotations

import argparse
import http.server
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import comfy_run_workflow as crw  # noqa: E402
from comfy_run_workflow import (  # noqa: E402
    REMOTE_STATE_FILENAME,
    TOKEN_ENV_VAR,
    USER_AGENT,
    apply_sets,
    collect_outputs,
    multipart,
    normalize_comfy_endpoint,
    pick_main_output,
    redact_secrets,
    run,
)

WF = {
    "122": {"class_type": "LoadImage", "inputs": {"image": "x.png"}},
    "316": {"class_type": "PrimitiveBoolean", "inputs": {"value": False}},
    "6": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["30", 1]}},
}

VALID_TOKEN = "a1b2c3d4e5f60718293a4b5c6d7e8f90112233445566778899aabbccddeeff00"


class _MockColabState:
    def __init__(self, expected_token: str) -> None:
        self.expected_token = expected_token
        self.upload_calls = 0
        self.prompt_calls = 0
        self.history_calls = 0
        self.view_calls = 0
        self.free_calls = 0
        self.shutdown_reasons: list[str] = []
        self.seen_user_agents: set[str] = set()
        self.history_ready = True
        self.queue_running_pids: list[str] = []
        self.transient_502_history_remaining = 0
        self.transient_502_view_remaining = 0
        self.prompt_id = "pid-trellis-001"
        self.glb_bytes = b"glTF\x02\x00\x00\x00mock_trellis_mesh"


def _start_mock_colab_server(state: _MockColabState) -> tuple[http.server.ThreadingHTTPServer, str, threading.Thread]:
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _check_auth(self) -> bool:
            ua = self.headers.get("User-Agent", "")
            state.seen_user_agents.add(ua)
            auth = self.headers.get("Authorization", "")
            if auth != f"Bearer {state.expected_token}" or ua != USER_AGENT:
                body = json.dumps({"error": "unauthorized"}).encode("utf-8")
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return False
            return True

        def _send_json(self, code: int, doc: dict) -> None:
            raw = json.dumps(doc).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if not self._check_auth():
                return
            if self.path.startswith("/history/"):
                state.history_calls += 1
                if state.transient_502_history_remaining > 0:
                    state.transient_502_history_remaining -= 1
                    self._send_json(502, {"error": "bad_gateway"})
                    return
                pid = self.path.split("/history/", 1)[1]
                if not state.history_ready or pid != state.prompt_id:
                    self._send_json(200, {})
                    return
                self._send_json(
                    200,
                    {
                        pid: {
                            "status": {"completed": True, "status_str": "success", "messages": []},
                            "outputs": {
                                "322": {
                                    "3d": [
                                        {
                                            "filename": "sculpt_0001.glb",
                                            "subfolder": "3d",
                                            "type": "output",
                                        }
                                    ]
                                }
                            },
                        }
                    },
                )
                return
            if self.path == "/queue":
                running = [["1", p] for p in state.queue_running_pids]
                self._send_json(200, {"queue_running": running, "queue_pending": []})
                return
            if self.path.startswith("/view?"):
                state.view_calls += 1
                if state.transient_502_view_remaining > 0:
                    state.transient_502_view_remaining -= 1
                    self._send_json(502, {"error": "transient_view_502"})
                    return
                self.send_response(200)
                self.send_header("Content-Type", "model/gltf-binary")
                self.send_header("Content-Length", str(len(state.glb_bytes)))
                self.end_headers()
                self.wfile.write(state.glb_bytes)
                return
            self._send_json(404, {"error": "not_found"})

        def do_POST(self):
            if not self._check_auth():
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length) if length > 0 else b""
            if self.path == "/upload/image":
                state.upload_calls += 1
                self._send_json(200, {"name": "uploaded_ref.png"})
                return
            if self.path == "/prompt":
                state.prompt_calls += 1
                self._send_json(200, {"prompt_id": state.prompt_id})
                return
            if self.path == "/free":
                state.free_calls += 1
                # ComfyUI v0.45.0 trả HTTP 200 thân rỗng (b"") cho POST /free
                self.send_response(200)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            if self.path == "/selorson/shutdown":
                doc = json.loads(raw_body.decode("utf-8") or "{}")
                state.shutdown_reasons.append(doc.get("reason", ""))
                self._send_json(200, {"ok": True, "status": "shutting_down"})
                return
            self._send_json(404, {"error": "not_found"})

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", t


class ComfyRunnerTest(unittest.TestCase):
    def test_apply_sets_parses_json_values_and_keeps_links(self):
        wf = apply_sets(WF, ["316.value=true", '6.text="bronze gothic tracery, ánh đồng"', "122.image=a b.png"])
        self.assertIs(wf["316"]["inputs"]["value"], True)
        self.assertEqual(wf["6"]["inputs"]["text"], "bronze gothic tracery, ánh đồng")
        self.assertEqual(wf["122"]["inputs"]["image"], "a b.png")
        self.assertEqual(wf["6"]["inputs"]["clip"], ["30", 1])
        self.assertIs(WF["316"]["inputs"]["value"], False)

    def test_apply_sets_unknown_node_is_clear_error(self):
        with self.assertRaisesRegex(KeyError, "999"):
            apply_sets(WF, ["999.value=1"])

    def test_collect_outputs_finds_images_and_3d(self):
        hist = {
            "outputs": {
                "9": {"images": [{"filename": "a_00001_.png", "subfolder": "", "type": "output"}]},
                "164": {"images": [{"filename": "p.png", "subfolder": "", "type": "temp"}]},
                "322": {
                    "3d": [{"filename": "m_00001_.glb", "subfolder": "3d", "type": "output"}],
                    "text": ["ok"],
                },
            }
        }
        got = collect_outputs(hist)
        self.assertEqual([(f["filename"], f["subfolder"]) for f in got], [("a_00001_.png", ""), ("m_00001_.glb", "3d")])

    def test_rem21_pick_main_output_prefers_3d_then_video_over_preview_image(self):
        png, mp4, glb = Path("a.png"), Path("clip.MP4"), Path("m.glb")
        self.assertEqual(pick_main_output([png, mp4]), mp4)
        self.assertEqual(pick_main_output([png, mp4, glb]), glb)
        self.assertEqual(pick_main_output([png, Path("b.webm")]), Path("b.webm"))
        self.assertEqual(pick_main_output([Path("c.mov"), png]), Path("c.mov"))
        self.assertEqual(pick_main_output([png, Path("z.png")]), png)

    def test_multipart_contains_file_and_boundary(self):
        body, ctype = multipart("image", "ảnh.png", b"\x89PNG", {"overwrite": "true"})
        self.assertIn("multipart/form-data; boundary=", ctype)
        boundary = ctype.split("boundary=")[1].encode()
        self.assertIn(boundary, body)
        self.assertIn(b"\x89PNG", body)
        self.assertIn('filename="ảnh.png"'.encode(), body)
        self.assertIn(b'name="overwrite"', body)

    def test_normalize_endpoint_strips_default_ports_and_blocks_cleartext_http(self):
        url, tok, is_cf = normalize_comfy_endpoint(
            "https://demo-node.trycloudflare.com:443/",
            target="remote",
            env_token=VALID_TOKEN,
        )
        self.assertEqual(url, "https://demo-node.trycloudflare.com")
        self.assertEqual(tok, VALID_TOKEN)
        self.assertTrue(is_cf)

        ssh_url, ssh_tok, ssh_cf = normalize_comfy_endpoint(
            "http://localhost:18188/",
            target="remote",
            env_token=VALID_TOKEN,
        )
        self.assertEqual(ssh_url, "http://127.0.0.1:18188")
        self.assertEqual(ssh_tok, VALID_TOKEN)
        self.assertFalse(ssh_cf)

        # Chặn http:// ngoài loopback
        with self.assertRaisesRegex(ValueError, "https://"):
            normalize_comfy_endpoint("http://demo-node.trycloudflare.com", target="remote", env_token=VALID_TOKEN)

        # Chặn trycloudflare thiếu token
        with self.assertRaisesRegex(ValueError, "Bearer Token"):
            normalize_comfy_endpoint("https://demo-node.trycloudflare.com", target="remote", env_token="")

    def test_remote_never_calls_start_server_attaches_headers_retries_502_and_shuts_down(self):
        state = _MockColabState(VALID_TOKEN)
        state.transient_502_history_remaining = 1
        state.transient_502_view_remaining = 1
        srv, base_url, _ = _start_mock_colab_server(state)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                wf_file = tmp_path / "wf.api.json"
                wf_file.write_text(json.dumps(WF), encoding="utf-8")
                img_file = tmp_path / "ref.png"
                img_file.write_bytes(b"\x89PNG\r\n\x1a\nfake")
                out_dir = tmp_path / "out"

                args = argparse.Namespace(
                    workflow=str(wf_file),
                    out_dir=str(out_dir),
                    target="remote",
                    base_url=base_url,
                    free_after=True,
                    shutdown_when_done=True,
                    shutdown_reason="akunarch_done",
                    image=str(img_file),
                    image_node="122",
                    set=["316.value=true"],
                    prefix="gate",
                    timeout=30,
                    poll_interval=0.05,
                )

                with (
                    mock.patch.dict(os.environ, {TOKEN_ENV_VAR: VALID_TOKEN}, clear=False),
                    mock.patch.object(crw, "start_server", side_effect=AssertionError("Cấm gọi start_server ở remote")),
                ):
                    saved = run(args)

                self.assertEqual(len(saved), 1)
                self.assertEqual(saved[0].read_bytes(), state.glb_bytes)
                self.assertFalse((out_dir / REMOTE_STATE_FILENAME).exists())
                self.assertEqual(state.upload_calls, 1)
                self.assertEqual(state.prompt_calls, 1)
                self.assertGreaterEqual(state.history_calls, 2)
                self.assertEqual(state.view_calls, 2)
                self.assertEqual(state.free_calls, 1, "POST /free thân rỗng 0 byte phải thành công khi bật free_after")
                self.assertEqual(state.shutdown_reasons, ["akunarch_done"])
                self.assertEqual(state.seen_user_agents, {USER_AGENT})
        finally:
            srv.shutdown()
            srv.server_close()

    def test_remote_saves_prompt_id_without_token_and_resumes_on_reconnect(self):
        state = _MockColabState(VALID_TOKEN)
        state.history_ready = False
        state.queue_running_pids = [state.prompt_id]
        srv, base_url, _ = _start_mock_colab_server(state)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                wf_file = tmp_path / "wf.api.json"
                wf_file.write_text(json.dumps(WF), encoding="utf-8")
                img_file = tmp_path / "ref.png"
                img_file.write_bytes(b"\x89PNG\r\n\x1a\nfake")
                out_dir = tmp_path / "out"

                def make_args(timeout_sec: float):
                    return argparse.Namespace(
                        workflow=str(wf_file),
                        out_dir=str(out_dir),
                        target="remote",
                        base_url=base_url,
                        shutdown_when_done=False,
                        shutdown_reason="akunarch_done",
                        image=str(img_file),
                        image_node="122",
                        set=["316.value=true"],
                        prefix="spire",
                        timeout=timeout_sec,
                        poll_interval=0.05,
                    )

                # Lần 1: job chưa xong trong 0.15s -> hết giờ nhưng giữ .remote_prompt_id.json (0 lộ token, 0 gọi /free!)
                with mock.patch.dict(os.environ, {TOKEN_ENV_VAR: VALID_TOKEN}, clear=False):
                    with self.assertRaises(TimeoutError):
                        run(make_args(0.15))

                state_file = out_dir / REMOTE_STATE_FILENAME
                self.assertTrue(state_file.is_file())
                raw_state = state_file.read_text(encoding="utf-8")
                self.assertNotIn(VALID_TOKEN, raw_state)
                self.assertEqual(json.loads(raw_state)["prompt_id"], state.prompt_id)
                self.assertEqual(state.prompt_calls, 1)
                self.assertEqual(state.free_calls, 0)

                # Lần 2: job trên Colab đã chạy xong -> nối lại thẳng /history/{pid}, KHÔNG upload/prompt lại!
                state.history_ready = True
                with mock.patch.dict(os.environ, {TOKEN_ENV_VAR: VALID_TOKEN}, clear=False):
                    saved = run(make_args(15.0))

                self.assertEqual(len(saved), 1)
                self.assertEqual(state.upload_calls, 1, "Không được upload lại khi nối phiên thành công")
                self.assertEqual(state.prompt_calls, 1, "Không được gửi POST /prompt trùng lặp")
                self.assertFalse(state_file.exists(), "Tải xong phải dọn sạch .remote_prompt_id.json")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_redact_secrets_masks_token_bearer_and_fragment(self):
        dirty = f"Lỗi HTTP tại https://a.trycloudflare.com#{VALID_TOKEN} với header Bearer {VALID_TOKEN}"
        clean = redact_secrets(dirty, VALID_TOKEN)
        self.assertNotIn(VALID_TOKEN, clean)
        self.assertIn("[REDACTED]", clean)

        non_hex = "Secr3t_T0k3n_Base64Url-XYZ_9876543210"
        clean_non_hex = redact_secrets(
            f"URL https://a.trycloudflare.com#{non_hex} | Bearer {non_hex}",
            None,
        )
        self.assertNotIn(non_hex, clean_non_hex)

    def test_audit_ipv6_loopback_prefix_confinement_and_95mib_guard(self):
        ipv6_url, ipv6_tok, ipv6_cf = normalize_comfy_endpoint(
            "http://[::1]:18188/",
            target="remote",
            env_token=VALID_TOKEN,
        )
        self.assertEqual(ipv6_url, "http://[::1]:18188")
        self.assertEqual(ipv6_tok, VALID_TOKEN)
        self.assertFalse(ipv6_cf)

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "safe_out"
            out_dir.mkdir(parents=True, exist_ok=True)
            used: set[Path] = set()
            dest = crw._safe_output_dest(
                out_dir,
                "../../evil_escape",
                "../../sub_escape",
                "..\\..\\mesh.glb",
                used,
            )
            self.assertTrue(dest.resolve().is_relative_to(out_dir.resolve()))
            self.assertEqual(dest.parent.resolve(), out_dir.resolve())

            wf_file = Path(tmp) / "wf.api.json"
            wf_file.write_text(json.dumps(WF), encoding="utf-8")
            huge_img = Path(tmp) / "huge.png"
            huge_img.write_bytes(b"\x89PNG")

            args = argparse.Namespace(
                workflow=str(wf_file),
                out_dir=str(out_dir),
                target="remote",
                base_url="https://demo-node.trycloudflare.com",
                free_after=False,
                shutdown_when_done=False,
                shutdown_reason="akunarch_done",
                image=str(huge_img),
                image_node="122",
                set=[],
                prefix="part",
                timeout=10,
                poll_interval=0.05,
            )
            real_stat = Path.stat

            def fake_stat(self_path: Path, *a, **kw):
                st = real_stat(self_path, *a, **kw)
                if self_path == huge_img:
                    return os.stat_result(
                        (st.st_mode, st.st_ino, st.st_dev, st.st_nlink, st.st_uid, st.st_gid, 96 * 1024 * 1024, st.st_atime, st.st_mtime, st.st_ctime)
                    )
                return st

            with (
                mock.patch.dict(os.environ, {TOKEN_ENV_VAR: VALID_TOKEN}, clear=False),
                mock.patch.object(Path, "stat", fake_stat),
            ):
                with self.assertRaisesRegex(ValueError, "95 MiB"):
                    run(args)

    def test_audit_vanished_prompt_id_fails_fast_and_clears_resumable_state(self):
        state = _MockColabState(VALID_TOKEN)
        state.history_ready = False
        state.queue_running_pids = []  # Biến mất khỏi cả /history lẫn /queue!
        srv, base_url, _ = _start_mock_colab_server(state)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                wf_file = tmp_path / "wf.api.json"
                wf_file.write_text(json.dumps(WF), encoding="utf-8")
                out_dir = tmp_path / "out"

                args = argparse.Namespace(
                    workflow=str(wf_file),
                    out_dir=str(out_dir),
                    target="remote",
                    base_url=base_url,
                    free_after=False,
                    shutdown_when_done=False,
                    shutdown_reason="akunarch_done",
                    image=None,
                    image_node="122",
                    set=[],
                    prefix="vanished",
                    timeout=30,
                    poll_interval=0.01,
                )
                with mock.patch.dict(os.environ, {TOKEN_ENV_VAR: VALID_TOKEN, "AKUNARCH_JOB_ID": "77"}, clear=False):
                    with self.assertRaisesRegex(RuntimeError, "không còn trong /queue lẫn /history"):
                        run(args)

                self.assertFalse(
                    (out_dir / REMOTE_STATE_FILENAME).exists(),
                    "Prompt đã biến mất trên máy chủ thì phải xóa .remote_prompt_id.json",
                )
                self.assertEqual(state.free_calls, 0, "Mặc định giữ ấm model trên Colab (free_after=False)")
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
