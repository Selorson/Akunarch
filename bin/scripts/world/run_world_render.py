"""Bọc render Thế Giới Mở: chỉ chiếm GPU khi máy rảnh, đo đỉnh VRAM, ghi báo cáo.

Luật (AGENTS.md / KINH_NGHIEM): GPU tuần tự — dừng nếu ComfyUI riêng :8189 đang bật hoặc
GpuJobQueue của Akunarch còn job queued/running. Hàng đợi chưa có mode render thế giới
(xem ledger Ruling R1), nên bọc này thay thế tạm cho đến khi thêm mode `world_render`.

Chạy: python run_world_render.py --out <dir> [các cờ của render_world_draft.py]
"""

from __future__ import annotations

import json
import os
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path

import world_layout as L

BLENDER = Path(os.environ.get("AKUNARCH_BLENDER_BIN", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"))
HERE = Path(__file__).resolve().parent


def port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def queue_busy() -> int:
    db = Path(os.environ["LOCALAPPDATA"]) / "Akunarch" / "akunarch.db"
    if not db.is_file():
        return 0
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        c.execute("PRAGMA query_only = ON")
        return c.execute("select count(*) from gpu_jobs where status in ('queued','running')").fetchone()[0]
    finally:
        c.close()


def vram_used_mb() -> int:
    r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True)
    return int(r.stdout.strip().splitlines()[0]) if r.returncode == 0 else -1


def main():
    if port_open(8189):
        sys.exit("[GPU_BUSY] ComfyUI riêng :8189 đang bật — nhường card cho anh, không render.")
    if (n := queue_busy()) > 0:
        sys.exit(f"[GPU_BUSY] GpuJobQueue còn {n} job queued/running — chờ hàng đợi rảnh.")
    rest = sys.argv[1:]
    out = Path(rest[rest.index("--out") + 1])
    out.mkdir(parents=True, exist_ok=True)
    base = vram_used_mb()
    peak = [base]
    stop = threading.Event()

    def sample():
        while not stop.is_set():
            peak[0] = max(peak[0], vram_used_mb())
            stop.wait(1.0)

    th = threading.Thread(target=sample, daemon=True)
    th.start()
    t0 = time.time()
    # --script: script render khác (vd. render_world_views.py); --tag: hậu tố tên log/báo cáo khi nhiều lượt chung thư mục
    script = rest[rest.index("--script") + 1] if "--script" in rest else "render_world_draft.py"
    tag = f"_{rest[rest.index('--tag') + 1]}" if "--tag" in rest else ""
    log = out / f"render{tag}.log"
    with open(log, "w", encoding="utf-8") as fp:
        rc = subprocess.call([str(BLENDER), "-b", str(L.WORLD_DIR / "akunalia_world.blend"), "--python-exit-code", "1", "--python", str(HERE / script), "--", *rest], stdout=fp, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    stop.set()
    th.join()
    rep = {"exit": rc, "script": script, "seconds": round(time.time() - t0, 1), "vram_baseline_mb": base, "vram_peak_mb": peak[0], "vram_render_mb": peak[0] - base}
    (out / f"render_report{tag}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("[RUN_WORLD_RENDER]", json.dumps(rep))
    sys.exit(rc)


if __name__ == "__main__":
    main()
