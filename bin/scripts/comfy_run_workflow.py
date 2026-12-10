"""
Chạy một workflow ComfyUI dạng API (xuất từ giao diện bằng app.graphToPrompt) và chép file đầu ra.

Gọi qua hàng đợi của app:
  - Nội bộ (:8187): gpu_enqueue(slug, 'comfyui', {mode: 'comfy_workflow', workflow, out_dir, image, image_node, set})
  - Đám mây Colab:  gpu_enqueue(slug, 'comfyui', {mode: 'comfy_workflow', target: 'remote', workflow, ...})
    (URL & khóa đọc từ cấu hình phiên hiện hành; khóa truyền qua biến môi trường AKUNARCH_COMFY_TOKEN).

Chạy tay:
  E:\\Akunarch\\repos\\ComfyUI\\.venv\\Scripts\\python.exe comfy_run_workflow.py --workflow <api.json> --out-dir <thư mục>
      [--target local|remote] [--base-url https://...trycloudflare.com] [--free-after] [--shutdown-when-done]
      [--image <ảnh> --image-node 122] [--set 316.value=true --set 6.text="..."] [--prefix ten] [--timeout 1800]

Ở chế độ `local`: máy chủ ComfyUI chưa chạy thì tự bật (127.0.0.1:8187, kho model D:\\AI-Models), xong việc thì xả VRAM (/free) và tắt.
Ở chế độ `remote`: tuyệt đối không bật máy chủ nội bộ, đính kèm `Authorization: Bearer <token>` + `User-Agent: Selorson-Studio/1.0`,
lưu `.remote_prompt_id.json` để nối lại `/history/{pid}` khi chập chờn mạng, và hỗ trợ gửi `POST /selorson/shutdown` khi hoàn tất.
Dòng cuối stdout: `OUTPUT=<file đầu ra chính>`.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

COMFY_DIR = Path(os.environ.get("AKUNARCH_COMFY_DIR", r"E:\Akunarch\repos\ComfyUI"))
COMFY_PY = Path(os.environ.get("AKUNARCH_COMFY_PY", str(COMFY_DIR / ".venv" / "Scripts" / "python.exe")))
BASE = "http://127.0.0.1:8187"

USER_AGENT = "Selorson-Studio/1.0"
TOKEN_ENV_VAR = "AKUNARCH_COMFY_TOKEN"
JOB_ID_ENV_VAR = "AKUNARCH_JOB_ID"
REMOTE_STATE_FILENAME = ".remote_prompt_id.json"
TRYCLOUDFLARE_MAX_UPLOAD_BYTES = 95 * 1024 * 1024
REMOTE_RESUME_MAX_AGE_SEC = 4 * 3600
REMOTE_TRANSIENT_WINDOW_SEC = 90.0
MIN_REMOTE_TOKEN_LEN = 32
MAX_REMOTE_TOKEN_LEN = 512
QUEUE_VERIFY_EVERY_POLLS = 15
TRANSIENT_HTTP_CODES = frozenset({408, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524})


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"Từ chối chuyển hướng HTTP {code}", headers, fp)


def redact_secrets(text: str, token: str | None = None) -> str:
    if not text:
        return text
    out = text
    if token:
        tok = token.strip()
        if tok:
            out = out.replace(tok, "[REDACTED]")
    out = re.sub(r"(?i)(bearer\s+)[!-~]{16,}", r"\1[REDACTED]", out)
    out = re.sub(r'#[^\s"\'#]{24,}', "#[REDACTED]", out)
    return out


def _strip_matching_quotes(raw: str) -> str:
    s = raw.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'", "`"):
        return s[1:-1].strip()
    return s


def split_connection_input(raw: str) -> tuple[str, str | None]:
    unquoted = _strip_matching_quotes(raw)
    if "#" not in unquoted:
        return unquoted.strip().rstrip("/"), None
    lhs, _, rhs = unquoted.partition("#")
    clean_url = lhs.strip().rstrip("/")
    tok = _strip_matching_quotes(rhs)
    if tok.lower().startswith("bearer "):
        tok = tok[7:].strip()
    return clean_url, (tok if tok else None)


def is_trycloudflare_host(host: str) -> bool:
    h = host.strip().lower()
    return h == "trycloudflare.com" or h.endswith(".trycloudflare.com")


def validate_remote_token(token: str) -> str:
    t = _strip_matching_quotes(token)
    if t.lower().startswith("bearer "):
        t = t[7:].strip()
    if not t:
        return ""
    if len(t) < MIN_REMOTE_TOKEN_LEN or len(t) > MAX_REMOTE_TOKEN_LEN:
        raise ValueError(
            f"Khóa bảo mật Bearer Token không hợp lệ (cần {MIN_REMOTE_TOKEN_LEN}..{MAX_REMOTE_TOKEN_LEN} ký tự)."
        )
    if "#" in t or not all(0x21 <= ord(ch) <= 0x7E for ch in t):
        raise ValueError("Khóa bảo mật Bearer Token chứa khoảng trắng hoặc ký tự không hợp lệ.")
    return t


def normalize_comfy_endpoint(
    raw_url: str | None,
    target: str = "local",
    env_token: str | None = None,
) -> tuple[str, str | None, bool]:
    """
    Chuẩn hóa `(base_url, bearer_token, is_trycloudflare)`:
    - Không bao giờ nối thừa `:443` cho `https` hoặc `:80` cho `http`.
    - Chặn cứng `http://` ngoài loopback (`127.0.0.1` / `localhost` / `::1`) khi `target == "remote"`.
    """
    tgt = (target or "local").strip().lower()
    if tgt not in ("local", "remote"):
        raise ValueError(f"Chế độ target không hợp lệ: {target!r} (chỉ hỗ trợ 'local' hoặc 'remote').")

    effective_raw = (raw_url or "").strip()
    if not effective_raw:
        if tgt == "local":
            effective_raw = BASE
        else:
            raise ValueError("Thiếu địa chỉ --base-url cho chế độ remote.")

    url_part, inline_tok = split_connection_input(effective_raw)
    if not url_part:
        raise ValueError("Địa chỉ máy chủ ComfyUI đang để trống.")

    parsed = urllib.parse.urlsplit(url_part)
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError("URL ComfyUI phải bắt đầu bằng http:// hoặc https://.")
    if parsed.username or parsed.password:
        raise ValueError("URL ComfyUI không được nhúng tài khoản hoặc khóa trước tên máy chủ.")
    if not parsed.hostname:
        raise ValueError("URL ComfyUI thiếu tên máy chủ.")
    if parsed.query:
        raise ValueError("URL ComfyUI không được kèm tham số truy vấn ?...")
    if parsed.path not in ("", "/"):
        raise ValueError("URL ComfyUI chỉ gồm máy chủ và cổng, không kèm đường dẫn con.")

    host_lower = parsed.hostname.lower()
    if host_lower == "0.0.0.0":
        raise ValueError("Không dùng 0.0.0.0 làm địa chỉ kết nối ComfyUI.")

    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Cổng trong URL ComfyUI không hợp lệ.") from exc

    is_loopback = host_lower in ("127.0.0.1", "localhost", "::1")
    if tgt == "remote" and not is_loopback and scheme == "http":
        raise ValueError(
            "Trạm GPU từ xa ngoài máy cục bộ bắt buộc dùng https:// để bảo mật khóa Bearer Token "
            "(chỉ cho phép http:// với 127.0.0.1 / localhost khi nối cổng SSH)."
        )

    connect_host = (
        "127.0.0.1"
        if host_lower in ("127.0.0.1", "localhost")
        else (f"[{parsed.hostname}]" if ":" in parsed.hostname else parsed.hostname)
    )
    has_non_default_port = port is not None and not (
        (scheme == "https" and port == 443) or (scheme == "http" and port == 80)
    )
    base_url = f"{scheme}://{connect_host}:{port}" if has_non_default_port else f"{scheme}://{connect_host}"

    if tgt == "local":
        return base_url, None, False

    raw_tok = env_token if (env_token is not None and env_token.strip()) else (inline_tok or "")
    clean_tok = validate_remote_token(raw_tok) if raw_tok.strip() else ""
    trycloudflare = is_trycloudflare_host(host_lower)
    if trycloudflare and not clean_tok:
        raise ValueError(
            "Đường dẫn trycloudflare.com thiếu khóa bảo mật Bearer Token (biến môi trường AKUNARCH_COMFY_TOKEN)."
        )
    return base_url, (clean_tok or None), trycloudflare


def apply_sets(wf: dict, sets: list[str]) -> dict:
    """`node.input=value`: value đọc theo JSON (true, 4096, "chuỗi"), không phải JSON thì giữ nguyên chuỗi."""
    out = copy.deepcopy(wf)
    for item in sets:
        key, _, raw = item.partition("=")
        node, _, field = key.partition(".")
        if node not in out:
            raise KeyError(f"Workflow không có node '{node}' (đặt {item}).")
        try:
            val = json.loads(raw)
        except json.JSONDecodeError:
            val = raw
        out[node]["inputs"][field] = val
    return out


def collect_outputs(history_entry: dict) -> list[dict]:
    """Mọi file kết quả thật (type 'output', bỏ ảnh xem trước 'temp') trong history của một lượt chạy."""
    files = []
    outputs = history_entry.get("outputs") or {}
    if not isinstance(outputs, dict):
        return files
    for node_out in outputs.values():
        if not isinstance(node_out, dict):
            continue
        for items in node_out.values():
            if isinstance(items, list):
                files += [f for f in items if isinstance(f, dict) and f.get("filename") and f.get("type") == "output"]
    return files


def pick_main_output(saved: list[Path]) -> Path:
    """File OUTPUT= chính: 3D trước, rồi video (cinema cần clip, không phải ảnh xem trước), cuối cùng file đầu tiên."""
    for exts in ((".glb", ".gltf", ".obj", ".ply"), (".mp4", ".webm", ".mov")):
        hit = next((p for p in saved if p.suffix.lower() in exts), None)
        if hit is not None:
            return hit
    return saved[0]


def multipart(field: str, filename: str, data: bytes, extra: dict[str, str]) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in extra.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n".encode()
        + data
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


class ComfyHttpClient:
    def __init__(self, base_url: str, token: str | None = None, *, remote: bool = False) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token.strip() if token and token.strip() else None
        self.remote = remote
        self._opener = (
            urllib.request.build_opener(_NoRedirectHandler())
            if remote
            else urllib.request.build_opener()
        )

    def _headers(self, ctype: str | None = None) -> dict[str, str]:
        hdrs = {"User-Agent": USER_AGENT}
        if self.token:
            hdrs["Authorization"] = f"Bearer {self.token}"
        if ctype:
            hdrs["Content-Type"] = ctype
        return hdrs

    def request_bytes(
        self,
        path: str,
        data: bytes | None = None,
        ctype: str = "application/json",
        timeout: float = 30.0,
        method: str | None = None,
    ) -> bytes:
        req = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers=self._headers(ctype if data is not None else None),
            method=method,
        )
        with self._opener.open(req, timeout=timeout) as resp:
            return resp.read()

    def request_json(
        self,
        path: str,
        payload: dict | None = None,
        timeout: float = 30.0,
    ) -> dict:
        raw_data = json.dumps(payload).encode("utf-8") if payload is not None else None
        raw = self.request_bytes(path, data=raw_data, ctype="application/json", timeout=timeout)
        if not raw or not raw.strip():
            # ComfyUI v0.45.0 trả HTTP 200 thân rỗng (b"") cho POST /free và /interrupt
            return {}
        parsed = json.loads(raw.decode("utf-8"))
        return parsed if isinstance(parsed, dict) else {}

    def download_to_file(
        self,
        path: str,
        dest: Path,
        timeout: float = 300.0,
        retries: int = 3,
    ) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        part_path = dest.parent / f".{dest.name}.{os.getpid()}.part"
        last_exc: Exception | None = None
        for attempt in range(max(1, retries)):
            try:
                req = urllib.request.Request(self.base_url + path, headers=self._headers())
                written = 0
                expected_len: int | None = None
                with self._opener.open(req, timeout=timeout) as resp, open(part_path, "wb") as fh:
                    if resp.headers.get("Content-Encoding") is None and resp.headers.get("Content-Length"):
                        try:
                            expected_len = int(resp.headers["Content-Length"])
                        except ValueError:
                            expected_len = None
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        fh.write(chunk)
                        written += len(chunk)
                if expected_len is not None and written != expected_len:
                    raise OSError(f"Tệp tải về bị đứt giữa chừng ({written}/{expected_len} byte).")
                os.replace(part_path, dest)
                return
            except urllib.error.HTTPError as exc:
                part_path.unlink(missing_ok=True)
                last_exc = exc
                if exc.code not in TRANSIENT_HTTP_CODES or attempt + 1 >= retries:
                    raise
                time.sleep(min(4.0, 1.5 * (attempt + 1)))
            except (OSError, TimeoutError) as exc:
                part_path.unlink(missing_ok=True)
                last_exc = exc
                if attempt + 1 >= retries:
                    raise
                time.sleep(min(4.0, 1.5 * (attempt + 1)))
        if last_exc is not None:
            raise last_exc


def _req(path: str, data: bytes | None = None, ctype: str = "application/json", timeout: float = 30):
    return ComfyHttpClient(BASE, remote=False).request_bytes(path, data=data, ctype=ctype, timeout=timeout)


def _alive() -> bool:
    try:
        _req("/system_stats", timeout=2)
        return True
    except OSError:
        return False


def _kill_process_tree(proc: subprocess.Popen) -> None:
    if sys.platform == "win32":
        subprocess.run(
            [r"C:\Windows\System32\taskkill.exe", "/PID", str(proc.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    try:
        proc.kill()
    except OSError:
        pass


def _safe_output_dest(out_dir: Path, prefix: str, subfolder: str, filename: str, used: set[Path]) -> Path:
    resolved_out = out_dir.resolve()
    raw_name = Path(str(filename).replace("\\", "/")).name
    base_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", raw_name).strip(". ")
    if not base_name or base_name in (".", ".."):
        base_name = "comfy_output.bin"
    prefix_clean = re.sub(r"[^A-Za-z0-9._-]+", "_", prefix.strip()).strip("._")
    sub_parts = [
        re.sub(r"[^A-Za-z0-9._-]+", "_", p).strip("._")
        for p in str(subfolder).replace("\\", "/").split("/")
        if p and p not in (".", "..") and ":" not in p
    ]
    sub_tag = "_".join(p for p in sub_parts if p)
    parts = [x for x in (prefix_clean, sub_tag, base_name) if x]
    cand = out_dir / "_".join(parts)
    if not cand.resolve().is_relative_to(resolved_out):
        raise ValueError(f"Đường dẫn tệp xuất thoát khỏi thư mục đích: {cand}")
    if cand in used:
        stem, suffix = cand.stem, cand.suffix
        idx = 2
        while (out_dir / f"{stem}_{idx}{suffix}") in used:
            idx += 1
        cand = out_dir / f"{stem}_{idx}{suffix}"
    used.add(cand)
    return cand


def compute_request_fingerprint(
    base_url: str,
    wf: dict,
    image_path: str | None,
    image_node: str,
    sets: list[str],
    prefix: str,
) -> str:
    img_sig = ""
    if image_path:
        p = Path(image_path)
        if p.is_file():
            img_sig = hashlib.sha256(p.read_bytes()).hexdigest()
        else:
            img_sig = f"missing:{image_path}"
    canonical = json.dumps(
        {
            "base_url": base_url.rstrip("/"),
            "wf": wf,
            "image_sig": img_sig,
            "image_node": str(image_node),
            "sets": list(sets),
            "prefix": prefix.strip(),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def load_resumable_prompt_id(
    state_file: Path,
    base_url: str,
    fingerprint: str,
    *,
    now_fn=time.time,
    max_age_sec: float = REMOTE_RESUME_MAX_AGE_SEC,
) -> str | None:
    if not state_file.is_file():
        return None
    try:
        data = json.loads(state_file.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None

    clean_base = base_url.rstrip("/")
    now = now_fn()
    entries = data.get("entries")
    if isinstance(entries, dict):
        rec = entries.get(fingerprint)
        if isinstance(rec, dict):
            pid = str(rec.get("prompt_id") or "").strip()
            rec_base = str(rec.get("base_url") or "").rstrip("/")
            created = float(rec.get("created_at") or 0.0)
            if pid and rec_base == clean_base and (created <= 0.0 or (now - created) <= max_age_sec):
                return pid
        return None

    pid = str(data.get("prompt_id") or "").strip()
    rec_base = str(data.get("base_url") or "").rstrip("/")
    rec_fp = str(data.get("fingerprint") or "").strip()
    created = float(data.get("created_at") or 0.0)
    if not pid or (rec_base and rec_base != clean_base):
        return None
    if rec_fp and rec_fp != fingerprint:
        return None
    if created > 0.0 and (now - created) > max_age_sec:
        return None
    return pid


def save_resumable_prompt_id(
    state_file: Path,
    base_url: str,
    fingerprint: str,
    prompt_id: str,
    *,
    job_id: int | None = None,
    now_fn=time.time,
    max_age_sec: float = REMOTE_RESUME_MAX_AGE_SEC,
) -> None:
    state_file.parent.mkdir(parents=True, exist_ok=True)
    now = now_fn()
    clean_base = base_url.rstrip("/")
    resolved_job_id = job_id
    if resolved_job_id is None:
        try:
            resolved_job_id = int(os.environ.get(JOB_ID_ENV_VAR, "0") or 0)
        except ValueError:
            resolved_job_id = 0

    entries: dict[str, dict] = {}
    if state_file.is_file():
        try:
            prev = json.loads(state_file.read_text(encoding="utf-8"))
            if isinstance(prev, dict) and isinstance(prev.get("entries"), dict):
                for fp, rec in prev["entries"].items():
                    if isinstance(rec, dict) and rec.get("prompt_id"):
                        ts = float(rec.get("created_at") or 0.0)
                        if ts <= 0.0 or (now - ts) <= max_age_sec:
                            entries[str(fp)] = rec
        except Exception:
            entries = {}

    entries[fingerprint] = {
        "prompt_id": prompt_id,
        "base_url": clean_base,
        "created_at": now,
        "job_id": resolved_job_id,
    }
    doc = {
        "prompt_id": prompt_id,
        "base_url": clean_base,
        "fingerprint": fingerprint,
        "created_at": now,
        "job_id": resolved_job_id,
        "entries": entries,
    }
    tmp = state_file.parent / f"{state_file.name}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    os.replace(tmp, state_file)


def clear_resumable_prompt_id(state_file: Path, fingerprint: str | None = None) -> None:
    if not state_file.is_file():
        return
    if fingerprint is None:
        state_file.unlink(missing_ok=True)
        return
    try:
        data = json.loads(state_file.read_text(encoding="utf-8"))
    except Exception:
        state_file.unlink(missing_ok=True)
        return
    if not isinstance(data, dict):
        state_file.unlink(missing_ok=True)
        return
    entries = data.get("entries")
    if not isinstance(entries, dict):
        if not data.get("fingerprint") or data.get("fingerprint") == fingerprint:
            state_file.unlink(missing_ok=True)
        return
    entries.pop(fingerprint, None)
    if not entries:
        state_file.unlink(missing_ok=True)
        return
    latest_fp, latest_rec = max(entries.items(), key=lambda kv: float(kv[1].get("created_at") or 0.0))
    doc = {
        "prompt_id": latest_rec["prompt_id"],
        "base_url": latest_rec.get("base_url", ""),
        "fingerprint": latest_fp,
        "created_at": latest_rec.get("created_at", 0.0),
        "job_id": latest_rec.get("job_id", 0),
        "entries": entries,
    }
    tmp = state_file.parent / f"{state_file.name}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    os.replace(tmp, state_file)


def _queue_contains_prompt_id(queue_doc: dict, pid: str) -> bool:
    for key in ("queue_running", "queue_pending"):
        items = queue_doc.get(key)
        if not isinstance(items, list):
            continue
        for row in items:
            if isinstance(row, list) and len(row) >= 2 and row[1] == pid:
                return True
            if isinstance(row, dict) and row.get("prompt_id") == pid:
                return True
    return False


def shutdown_remote_server(
    client: ComfyHttpClient,
    reason: str = "akunarch_done",
    timeout: float = 30.0,
) -> dict:
    clean_reason = (reason or "akunarch_done").strip()[:120] or "akunarch_done"
    last_exc: Exception | None = None
    for attempt in range(2):
        try:
            return client.request_json("/selorson/shutdown", {"reason": clean_reason}, timeout=timeout)
        except urllib.error.HTTPError as exc:
            if exc.code == 530:
                return {"ok": True, "status": "already_offline", "reason": clean_reason}
            last_exc = exc
            if exc.code not in TRANSIENT_HTTP_CODES or attempt >= 1:
                raise
            time.sleep(1.5)
        except (OSError, TimeoutError) as exc:
            last_exc = exc
            if attempt >= 1:
                raise
            time.sleep(1.5)
    assert last_exc is not None
    raise last_exc


def _format_remote_http_error(exc: urllib.error.HTTPError, token: str | None) -> RuntimeError:
    if exc.code in (401, 403):
        return RuntimeError(
            "Trạm GPU Colab từ chối khóa bảo mật (HTTP "
            f"{exc.code}) — hãy bấm Chép dòng kết nối (URL#Token) trên Colab rồi dán lại."
        )
    if exc.code == 530:
        return RuntimeError(
            "Đường hầm Cloudflare (HTTP 530) đã đóng — máy ảo Colab đã tắt hoặc phiên cũ đã kết thúc."
        )
    detail = ""
    try:
        detail = exc.read().decode("utf-8", errors="replace")[:400]
    except Exception:
        detail = str(exc)
    detail = redact_secrets(detail, token)
    return RuntimeError(f"Trạm GPU Colab trả lỗi HTTP {exc.code}: {detail}")


def start_server(log_path: Path) -> subprocess.Popen:
    with open(log_path, "w", encoding="utf-8") as log:
        p = subprocess.Popen(
            [str(COMFY_PY), "main.py", "--listen", "127.0.0.1", "--port", "8187", "--disable-auto-launch"],
            cwd=COMFY_DIR,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    for _ in range(180):
        if _alive():
            return p
        if p.poll() is not None:
            raise RuntimeError(f"ComfyUI tắt ngay khi khởi động — xem {log_path}")
        time.sleep(1)
    _kill_process_tree(p)
    raise RuntimeError(f"ComfyUI không lên sau 180 s — xem {log_path}")


def _poll_until_prompt_done(
    client: ComfyHttpClient,
    pid: str,
    timeout_sec: float,
    *,
    remote: bool,
    token: str | None,
    poll_interval_sec: float = 2.0,
    state_file: Path | None = None,
    fingerprint: str | None = None,
) -> dict:
    deadline = time.time() + timeout_sec
    transient_since: float | None = None
    consecutive_530 = 0
    empty_polls = 0

    while True:
        try:
            hist = client.request_json(f"/history/{pid}", timeout=30.0 if remote else 15.0)
            transient_since = None
            consecutive_530 = 0
            if pid in hist and isinstance(hist[pid], dict):
                status = hist[pid].get("status") or {}
                if isinstance(status, dict) and status.get("completed") is not None:
                    return hist[pid]

            empty_polls += 1
            if empty_polls % QUEUE_VERIFY_EVERY_POLLS == 0:
                q_doc = client.request_json("/queue", timeout=15.0)
                if not _queue_contains_prompt_id(q_doc, pid):
                    # Chốt kiểm lại /history/{pid} thêm 1 lần để khép kín khe thời gian vài mili-giây lúc job vừa xong
                    recheck = client.request_json(f"/history/{pid}", timeout=20.0 if remote else 15.0)
                    if pid in recheck and isinstance(recheck[pid], dict):
                        st2 = recheck[pid].get("status") or {}
                        if isinstance(st2, dict) and st2.get("completed") is not None:
                            return recheck[pid]
                    if state_file is not None:
                        clear_resumable_prompt_id(state_file, fingerprint)
                    raise RuntimeError(
                        f"Tác vụ '{pid}' không còn trong /queue lẫn /history của ComfyUI (đã bị ngắt hoặc máy chủ khởi động lại)."
                    )
        except urllib.error.HTTPError as exc:
            if not remote:
                raise
            if exc.code in (401, 403):
                if state_file is not None:
                    clear_resumable_prompt_id(state_file, fingerprint)
                raise _format_remote_http_error(exc, token) from exc
            if exc.code == 530:
                consecutive_530 += 1
                if consecutive_530 >= 3:
                    raise _format_remote_http_error(exc, token) from exc
            elif exc.code not in TRANSIENT_HTTP_CODES:
                raise _format_remote_http_error(exc, token) from exc
            now = time.time()
            if transient_since is None:
                transient_since = now
            elif (now - transient_since) >= REMOTE_TRANSIENT_WINDOW_SEC:
                raise _format_remote_http_error(exc, token) from exc
        except (OSError, TimeoutError, ValueError) as exc:
            if not remote:
                raise
            now = time.time()
            if transient_since is None:
                transient_since = now
            elif (now - transient_since) >= REMOTE_TRANSIENT_WINDOW_SEC:
                raise RuntimeError(
                    redact_secrets(
                        f"Mất kết nối mạng với Trạm GPU Colab quá {int(REMOTE_TRANSIENT_WINDOW_SEC)}s "
                        f"(đã giữ .remote_prompt_id.json để nối lại khi mạng ổn định): {exc}",
                        token,
                    )
                ) from exc

        if time.time() > deadline:
            raise TimeoutError(f"Workflow chạy quá {timeout_sec} s")
        time.sleep(poll_interval_sec)


def _save_entry_outputs(
    client: ComfyHttpClient,
    entry: dict,
    out_dir: Path,
    prefix: str,
    *,
    remote: bool,
) -> list[Path]:
    status = entry.get("status") or {}
    status_str = status.get("status_str") if isinstance(status, dict) else None
    if status_str != "success":
        raw_msgs = status.get("messages") if isinstance(status, dict) else None
        msgs = (
            [
                m
                for m in raw_msgs
                if isinstance(m, (list, tuple))
                and len(m) >= 1
                and m[0] in ("execution_error", "execution_interrupted")
            ]
            if isinstance(raw_msgs, list)
            else []
        )
        detail = msgs if msgs else (raw_msgs if raw_msgs else {"status_str": status_str})
        raise RuntimeError(f"Workflow lỗi ({status_str}): {json.dumps(detail, ensure_ascii=False)[:2000]}")
    saved: list[Path] = []
    used_paths: set[Path] = set()
    for f in collect_outputs(entry):
        q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""), "type": f["type"]})
        dest = _safe_output_dest(out_dir, prefix, f.get("subfolder", ""), f["filename"], used_paths)
        client.download_to_file(
            f"/view?{q}",
            dest,
            timeout=600.0 if remote else 120.0,
            retries=3 if remote else 1,
        )
        saved.append(dest)
    if not saved:
        raise RuntimeError("Workflow chạy xong nhưng không có file đầu ra.")
    return saved


def _extract_resumed_entry_or_pid(hist: dict, resumed_pid: str, state_file: Path, fingerprint: str) -> tuple[dict | None, str | None]:
    if resumed_pid in hist and isinstance(hist[resumed_pid], dict):
        st = hist[resumed_pid].get("status") or {}
        if isinstance(st, dict) and st.get("completed") is not None:
            if st.get("status_str") == "success":
                return hist[resumed_pid], resumed_pid
            clear_resumable_prompt_id(state_file, fingerprint)
            return None, None
        return None, resumed_pid
    return None, None


def _run_remote(args) -> list[Path]:
    env_tok = os.environ.get(TOKEN_ENV_VAR, "")
    base_url, token, is_trycloudflare = normalize_comfy_endpoint(
        getattr(args, "base_url", None),
        target="remote",
        env_token=env_tok,
    )
    client = ComfyHttpClient(base_url, token=token, remote=True)
    poll_interval = float(getattr(args, "poll_interval", 2.0) or 2.0)
    free_after = bool(getattr(args, "free_after", False))

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    wf = json.loads(Path(args.workflow).read_text(encoding="utf-8"))
    raw_sets = list(args.set or [])
    image_node = getattr(args, "image_node", "122") or "122"
    prefix = getattr(args, "prefix", "") or ""
    image_arg = getattr(args, "image", None)

    fingerprint = compute_request_fingerprint(base_url, wf, image_arg, image_node, raw_sets, prefix)
    state_file = out_dir / REMOTE_STATE_FILENAME

    entry: dict | None = None
    pid: str | None = None
    job_settled = False

    try:
        resumed_pid = load_resumable_prompt_id(state_file, base_url, fingerprint)
        if resumed_pid:
            try:
                hist = client.request_json(f"/history/{resumed_pid}", timeout=20.0)
                entry, pid = _extract_resumed_entry_or_pid(hist, resumed_pid, state_file, fingerprint)
                if entry is None and pid is None and resumed_pid in hist:
                    pass
                elif entry is None and pid is None:
                    q_doc = client.request_json("/queue", timeout=15.0)
                    if _queue_contains_prompt_id(q_doc, resumed_pid):
                        pid = resumed_pid
                    else:
                        # Đọc lại /history/{pid} lần cuối phòng trường hợp job vừa xong đúng giữa nhịp /history và /queue
                        hist2 = client.request_json(f"/history/{resumed_pid}", timeout=20.0)
                        entry, pid = _extract_resumed_entry_or_pid(hist2, resumed_pid, state_file, fingerprint)
                        if entry is None and pid is None:
                            clear_resumable_prompt_id(state_file, fingerprint)
            except urllib.error.HTTPError as exc:
                if exc.code in (401, 403, 530):
                    if exc.code in (401, 403):
                        clear_resumable_prompt_id(state_file, fingerprint)
                    raise _format_remote_http_error(exc, token) from exc
                raise RuntimeError(
                    redact_secrets(f"Không nối lại được phiên Trạm GPU Colab: {exc}", token)
                ) from exc
            except (OSError, ValueError) as exc:
                raise RuntimeError(
                    redact_secrets(
                        f"Không kết nối được Trạm GPU Colab ({base_url}) — kiểm tra ô chạy trên Colab còn bật không: {exc}",
                        token,
                    )
                ) from exc

        if entry is None and pid is None:
            sets = list(raw_sets)
            if image_arg:
                img = Path(image_arg)
                stat_size = img.stat().st_size
                if is_trycloudflare and (stat_size + 4096) > TRYCLOUDFLARE_MAX_UPLOAD_BYTES:
                    mb = stat_size / (1024 * 1024)
                    raise ValueError(
                        f"Tệp tải lên '{img.name}' nặng {mb:.1f} MiB, vượt trần 95 MiB của đường hầm trycloudflare.com."
                    )
                img_bytes = img.read_bytes()
                if is_trycloudflare and (len(img_bytes) + 4096) > TRYCLOUDFLARE_MAX_UPLOAD_BYTES:
                    mb = len(img_bytes) / (1024 * 1024)
                    raise ValueError(
                        f"Tệp tải lên '{img.name}' nặng {mb:.1f} MiB, vượt trần 95 MiB của đường hầm trycloudflare.com."
                    )
                body, ctype = multipart("image", img.name, img_bytes, {"overwrite": "true", "type": "input"})
                try:
                    up_raw = client.request_bytes("/upload/image", body, ctype, timeout=300.0)
                except urllib.error.HTTPError as exc:
                    raise _format_remote_http_error(exc, token) from exc
                except OSError as exc:
                    raise RuntimeError(
                        redact_secrets(f"Lỗi tải ảnh đầu vào lên Trạm GPU Colab: {exc}", token)
                    ) from exc
                name = json.loads(up_raw.decode("utf-8"))["name"]
                sets.append(f"{image_node}.image={json.dumps(name)}")

            wf_final = apply_sets(wf, sets)
            try:
                resp = client.request_json(
                    "/prompt",
                    {"prompt": wf_final, "client_id": uuid.uuid4().hex},
                    timeout=60.0,
                )
            except urllib.error.HTTPError as exc:
                raise _format_remote_http_error(exc, token) from exc
            except (OSError, ValueError) as exc:
                raise RuntimeError(
                    redact_secrets(
                        f"Không gửi được workflow tới Trạm GPU Colab ({base_url}) — kiểm tra ô chạy trên Colab còn bật không: {exc}",
                        token,
                    )
                ) from exc

            if resp.get("node_errors"):
                raise RuntimeError(
                    f"ComfyUI từ chối workflow: {json.dumps(resp['node_errors'], ensure_ascii=False)[:2000]}"
                )
            pid = str(resp["prompt_id"])
            save_resumable_prompt_id(state_file, base_url, fingerprint, pid)

        if entry is None:
            assert pid is not None
            entry = _poll_until_prompt_done(
                client,
                pid,
                args.timeout,
                remote=True,
                token=token,
                poll_interval_sec=poll_interval,
                state_file=state_file,
                fingerprint=fingerprint,
            )

        status_dict = entry.get("status") or {}
        status_str = status_dict.get("status_str") if isinstance(status_dict, dict) else None
        if status_str != "success":
            job_settled = True
            clear_resumable_prompt_id(state_file, fingerprint)

        saved = _save_entry_outputs(client, entry, out_dir, prefix, remote=True)
        job_settled = True
        clear_resumable_prompt_id(state_file, fingerprint)

        if free_after:
            try:
                client.request_json("/free", {"unload_models": True, "free_memory": True}, timeout=15.0)
            except (OSError, ValueError):
                pass

        if getattr(args, "shutdown_when_done", False):
            reason = getattr(args, "shutdown_reason", "akunarch_done") or "akunarch_done"
            try:
                shutdown_remote_server(client, reason=reason, timeout=30.0)
            except (OSError, ValueError) as exc:
                print(
                    redact_secrets(f"WARN_REMOTE_SHUTDOWN={exc}", token),
                    file=sys.stderr,
                )

        return saved
    except Exception as exc:
        if job_settled and free_after:
            try:
                client.request_json("/free", {"unload_models": True, "free_memory": True}, timeout=10.0)
            except (OSError, ValueError):
                pass
        clean_msg = redact_secrets(str(exc), token)
        if clean_msg != str(exc):
            if isinstance(exc, TimeoutError):
                raise TimeoutError(clean_msg) from None
            if isinstance(exc, ValueError) and not isinstance(exc, json.JSONDecodeError):
                raise ValueError(clean_msg) from None
            raise RuntimeError(clean_msg) from None
        raise


def run(args) -> list[Path]:
    target = (getattr(args, "target", "local") or "local").strip().lower()
    if target == "remote":
        return _run_remote(args)
    if target != "local":
        raise ValueError(f"Chế độ target không hợp lệ: {target!r}")

    base_url, _, _ = normalize_comfy_endpoint(getattr(args, "base_url", None) or BASE, target="local")
    client = ComfyHttpClient(base_url, remote=False)
    poll_interval = float(getattr(args, "poll_interval", 2.0) or 2.0)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    wf = json.loads(Path(args.workflow).read_text(encoding="utf-8"))
    sets = list(args.set or [])
    log_path = out_dir / f"_comfy_server_{time.strftime('%Y%m%d_%H%M%S')}.log"
    use_default_internal = base_url == BASE
    server = None if (not use_default_internal or _alive()) else start_server(log_path)
    try:
        if getattr(args, "image", None):
            img = Path(args.image)
            body, ctype = multipart("image", img.name, img.read_bytes(), {"overwrite": "true", "type": "input"})
            name = json.loads(client.request_bytes("/upload/image", body, ctype).decode("utf-8"))["name"]
            image_node = getattr(args, "image_node", "122") or "122"
            sets.append(f"{image_node}.image={json.dumps(name)}")
        wf = apply_sets(wf, sets)
        resp = client.request_json("/prompt", {"prompt": wf, "client_id": uuid.uuid4().hex})
        if resp.get("node_errors"):
            raise RuntimeError(f"ComfyUI từ chối workflow: {json.dumps(resp['node_errors'], ensure_ascii=False)[:2000]}")
        pid = resp["prompt_id"]
        entry = _poll_until_prompt_done(
            client,
            pid,
            args.timeout,
            remote=False,
            token=None,
            poll_interval_sec=poll_interval,
        )
        prefix = getattr(args, "prefix", "") or ""
        return _save_entry_outputs(client, entry, out_dir, prefix, remote=False)
    except Exception as e:
        if server is not None and log_path.is_file():
            tail = log_path.read_text(encoding="utf-8", errors="replace")[-3000:]
            raise RuntimeError(f"{e}\n--- đuôi log ComfyUI ({log_path.name}) ---\n{tail}") from e
        raise
    finally:
        try:
            client.request_json("/free", {"unload_models": True, "free_memory": True})
        except (OSError, ValueError):
            pass
        if server is not None:
            server.terminate()
            try:
                server.wait(30)
            except subprocess.TimeoutExpired:
                _kill_process_tree(server)
            else:
                if sys.platform == "win32":
                    _kill_process_tree(server)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--workflow", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--target", choices=("local", "remote"), default="local")
    ap.add_argument("--base-url", default="")
    ap.add_argument("--free-after", action="store_true")
    ap.add_argument("--shutdown-when-done", action="store_true")
    ap.add_argument("--shutdown-reason", default="akunarch_done")
    ap.add_argument("--image")
    ap.add_argument("--image-node", default="122")
    ap.add_argument("--set", action="append")
    ap.add_argument("--prefix", default="")
    ap.add_argument("--timeout", type=int, default=1800)
    saved = run(ap.parse_args())
    for p in saved:
        print(f"SAVED={p}")
    main_out = pick_main_output(saved)
    print(f"OUTPUT={main_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
