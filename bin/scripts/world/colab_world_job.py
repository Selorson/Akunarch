"""Chạy trên Colab (Python của Colab, KHÔNG phải Python của Blender): render Thế Giới Mở bằng Blender headless.

Notebook Akunalia_World_Render.ipynb gọi lần lượt (xem colab_render_plan.md mục 4):
  python colab_world_job.py setup  [--drive <thư mục gói trên Drive>] [--blender 5.2.3]
  python colab_world_job.py probe                       # chọn GPU backend cho Eevee, dừng nếu chỉ có llvmpipe
  python colab_world_job.py render --preset thu|toan_canh|eryndor|ham [-- <cờ thêm cho render_world_draft>]
  python colab_world_job.py outbox                      # chép kết quả + timing.json lên Drive Outbox

Mọi số đo (giây từng bước, đỉnh VRAM, GPU, CU ước tính) ghi vào <run>/timing.json; số CU thật đọc ở bảng Resources.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

DRIVE_PACK = Path("/content/drive/MyDrive/Selorson-Cloud-Inbox/akunalia-world")
OUTBOX = Path("/content/drive/MyDrive/Selorson-Cloud-Outbox")
ROOT = Path("/content/akun")  # gốc gói: ROOT/Akunarch/world/..., ROOT/Tools-3D/...
BLENDER_DIR = Path("/content/blender")
STATE = Path("/content/akun_state.json")  # trạng thái giữa các ô notebook
OUT_BASE = Path("/content/akun_out")
SCRIPTS = ROOT / "Akunarch" / "bin" / "scripts" / "world"
WORLD_BLEND = ROOT / "Akunarch" / "world" / "akunalia_world.blend"
ZIPS = ("akun_nen.zip", "akun_the_gioi.zip")
APT = ["libegl1", "libgl1", "libvulkan1", "libxi6", "libxxf86vm1", "libxfixes3", "libxrender1", "libxkbcommon0", "libsm6", "libice6"]

# CU/giờ đo thật trên bảng Resources của anh (COLAB_LEDGER + memory TRELLIS 2026-12-03); card khác: chưa có số đo
CU_PER_HOUR = {"L4": 2.33, "RTX PRO 6000": 12.35}

# Khung 292 = cổng hầm (render_world_views "ham_cong"), 24 khung đi qua cổng vào hành lang
PRESETS = {
    "thu": ["--cams", "nam", "--fly", "CAM_FLY_HAM", "--prefix", "ham_thu", "--frames", "292:315", "--keep-frames", "1"],
    "toan_canh": ["--clip", "0"],
    "eryndor": ["--stills", "0", "--fly", "CAM_FLY", "--prefix", "flycam"],
    "ham": ["--stills", "0", "--fly", "CAM_FLY_HAM", "--prefix", "ham"],
}


def load_state() -> dict:
    return json.loads(STATE.read_text()) if STATE.is_file() else {}


def save_state(st: dict):
    STATE.write_text(json.dumps(st, indent=1))


def gpu_name() -> str:
    r = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True)
    return r.stdout.strip().splitlines()[0] if r.returncode == 0 and r.stdout.strip() else "?"


def cu_rate(name: str) -> float | None:
    return next((v for k, v in CU_PER_HOUR.items() if k in name), None)


def cu_estimate(name: str, seconds: float) -> float | None:
    rate = cu_rate(name)
    return round(seconds / 3600 * rate, 3) if rate else None


def safe_extract_zip(zf: zipfile.ZipFile, dest: Path):
    dest = dest.resolve()
    for m in zf.namelist():
        if not (dest / m).resolve().is_relative_to(dest):
            raise RuntimeError(f"zip có đường dẫn thoát ra ngoài: {m}")
    zf.extractall(dest)


def run(cmd: list[str], log: Path | None = None) -> int:
    if log is None:
        return subprocess.call(cmd, stdin=subprocess.DEVNULL)
    with open(log, "w", encoding="utf-8") as fp:
        return subprocess.call(cmd, stdout=fp, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)


def step(st: dict, name: str, t0: float):
    st.setdefault("steps", {})[name] = round(time.time() - t0, 1)
    save_state(st)
    print(f"[{name}] {st['steps'][name]} s", flush=True)


def setup(a):
    st = load_state()
    st.setdefault("session_start", time.time())  # ô 1 của notebook ghi sớm hơn nếu có
    st["gpu"] = gpu_name()
    print("[GPU]", st["gpu"], flush=True)
    t0 = time.time()
    run(["apt-get", "-qq", "update"])
    if run(["apt-get", "-qq", "install", "-y", *APT]):
        print("[APT] cài thư viện hệ thống lỗi — probe có thể hỏng, xem log ở trên", flush=True)
    step(st, "apt", t0)

    t0 = time.time()
    ver = a.blender
    mm = ".".join(ver.split(".")[:2])
    exe = BLENDER_DIR / "blender"
    if not exe.is_file():
        base = f"https://download.blender.org/release/Blender{mm}"
        tar = Path(f"/content/blender-{ver}-linux-x64.tar.xz")
        urllib.request.urlretrieve(f"{base}/{tar.name}", tar)
        if not a.skip_sha:  # cổng tin cậy: tệp tải từ mạng
            try:
                sums = urllib.request.urlopen(f"{base}/blender-{ver}.sha256").read().decode()
            except OSError as e:
                sys.exit(f"[SHA] không tải được bảng sha256 của blender.org ({e}). Mở {base}/ kiểm tay rồi chạy lại với --skip-sha.")
            want = next((ln.split()[0] for ln in sums.splitlines() if ln.strip().endswith(tar.name)), None)
            h = hashlib.sha256()
            with open(tar, "rb") as fp:
                for chunk in iter(lambda: fp.read(1 << 20), b""):
                    h.update(chunk)
            if want != h.hexdigest():
                sys.exit(f"[SHA] lệch: blender.org={want} tải về={h.hexdigest()} — không cài")
        with tarfile.open(tar) as tf:
            tf.extractall("/content", filter="data")
        Path(f"/content/blender-{ver}-linux-x64").rename(BLENDER_DIR)
        tar.unlink()
    st["blender"] = str(exe)
    step(st, "blender", t0)

    t0 = time.time()
    src = Path(a.drive)
    ROOT.mkdir(parents=True, exist_ok=True)
    for z in ZIPS:
        local = Path("/content") / z
        shutil.copy2(src / z, local)  # chép 1 tệp lớn khỏi Drive nhanh hơn đọc lẻ từng tệp qua FUSE
        with zipfile.ZipFile(local) as zf:
            safe_extract_zip(zf, ROOT)
        local.unlink()
    st["pack_manifest"] = json.loads((src / "akun_pack.json").read_text(encoding="utf-8")) if (src / "akun_pack.json").is_file() else {}
    step(st, "unpack", t0)
    if not WORLD_BLEND.is_file():
        sys.exit(f"[UNPACK] không thấy {WORLD_BLEND}")


def probe(_a):
    st = load_state()
    t0 = time.time()
    exe = st["blender"]
    out = OUT_BASE / "_probe"
    out.mkdir(parents=True, exist_ok=True)
    chosen = None
    for backend in ("", "vulkan"):  # "" = mặc định (OpenGL/EGL)
        js = out / f"probe_{backend or 'default'}.json"
        cmd = [exe, "-b", "--factory-startup", *(["--gpu-backend", backend] if backend else []), "--python-exit-code", "1", "--python", str(SCRIPTS / "colab_blender.py"), "--", "--task", "probe", "--out", str(js)]
        run(cmd, out / f"probe_{backend or 'default'}.log")
        rep = json.loads(js.read_text()) if js.is_file() else {"ok": False, "error": "không ra probe.json"}
        print(f"[PROBE {backend or 'default'}]", json.dumps(rep), flush=True)
        if rep.get("ok") and "NVIDIA" in (rep.get("renderer", "") + rep.get("vendor", "")).upper():
            chosen = backend
            st["probe"] = rep
            break
    step(st, "probe", t0)
    if chosen is None:
        sys.exit("[PROBE] Eevee không vẽ được bằng card NVIDIA (chỉ llvmpipe hoặc lỗi). DỪNG — đọc /content/akun_out/_probe/*.log, xem kế hoạch mục 3.")
    st["gpu_backend"] = chosen
    save_state(st)
    print(f"[PROBE] chọn backend: {chosen or 'mặc định (OpenGL/EGL)'}", flush=True)


def render(a, extra: list[str]):
    st = load_state()
    if "gpu_backend" not in st:
        sys.exit("Chạy probe trước.")
    run_id = f"{datetime.now():%Y%m%d_%H%M}_{a.preset}"
    out = OUT_BASE / run_id
    out.mkdir(parents=True, exist_ok=True)
    b = st["gpu_backend"]
    cmd = [st["blender"], "-b", str(WORLD_BLEND), *(["--gpu-backend", b] if b else []), "--python-exit-code", "1", "--python", str(SCRIPTS / "colab_blender.py"),
           "--", "--task", "render", "--root", str(ROOT), "--out", str(out), *PRESETS[a.preset], *extra]
    peak, stop = [0], threading.Event()

    def sample():
        while not stop.is_set():
            r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True)
            if r.returncode == 0:
                peak[0] = max(peak[0], int(r.stdout.split()[0]))
            stop.wait(1.0)

    th = threading.Thread(target=sample, daemon=True)
    th.start()
    t0 = time.time()
    rc = run(cmd, out / "render.log")
    stop.set()
    th.join()
    secs = round(time.time() - t0, 1)
    rep = {"run": run_id, "preset": a.preset, "exit": rc, "gpu": st.get("gpu"), "gpu_backend": b or "default", "render_seconds": secs,
           "vram_peak_mb": peak[0], "render_cu_est": cu_estimate(st.get("gpu", ""), secs), "cmd": cmd}
    (out / "render_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    st.setdefault("runs", []).append(run_id)
    save_state(st)
    print("[RENDER]", json.dumps({k: v for k, v in rep.items() if k != "cmd"}), flush=True)
    if rc:
        print(f"[RENDER] lỗi — 40 dòng cuối {out / 'render.log'}:", flush=True)
        print("\n".join((out / "render.log").read_text(encoding="utf-8", errors="replace").splitlines()[-40:]))
        sys.exit(rc)


def outbox(_a):
    st = load_state()
    session = time.time() - st.get("session_start", time.time())
    day = datetime.now().strftime("%Y-%m-%d")
    for run_id in st.get("runs", []):
        src = OUT_BASE / run_id
        timing = {"session_seconds_so_far": round(session, 1), "steps": st.get("steps", {}), "gpu": st.get("gpu"),
                  "cu_per_hour": cu_rate(st.get("gpu", "")), "session_cu_est": cu_estimate(st.get("gpu", ""), session),
                  "probe": st.get("probe"), "pack": st.get("pack_manifest"),
                  "ghi_chu": "CU ước tính theo đồng hồ phiên tới lúc chép; số thật lấy ở bảng Resources (trước/sau)"}
        (src / "timing.json").write_text(json.dumps(timing, indent=1, ensure_ascii=False), encoding="utf-8")
        dst = OUTBOX / day / "akunalia-world" / run_id
        shutil.copytree(src, dst, dirs_exist_ok=True)
        print(f"[OUTBOX] {dst}", flush=True)
    print(f"[PHIEN] {session / 60:.1f} phút · ước {cu_estimate(st.get('gpu', ''), session)} CU ({st.get('gpu')})", flush=True)


def main():
    argv = sys.argv[1:]
    extra = argv[argv.index("--") + 1 :] if "--" in argv else []
    argv = argv[: argv.index("--")] if "--" in argv else argv
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("setup")
    s.add_argument("--drive", default=str(DRIVE_PACK))
    s.add_argument("--blender", default="5.2.3")  # khớp máy nhà: Blender 5.2.3 LTS
    s.add_argument("--skip-sha", action="store_true")
    sub.add_parser("probe")
    r = sub.add_parser("render")
    r.add_argument("--preset", required=True, choices=sorted(PRESETS))
    sub.add_parser("outbox")
    a = ap.parse_args(argv)
    if a.cmd == "render":
        render(a, extra)
    else:
        {"setup": setup, "probe": probe, "outbox": outbox}[a.cmd](a)


if __name__ == "__main__":
    main()
