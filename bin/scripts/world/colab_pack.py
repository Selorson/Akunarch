"""Máy nhà (chỉ CPU, không render): đóng gói Thế Giới Mở lên Drive cho Colab, rồi lấy kết quả về và so ảnh.

  python colab_pack.py pack  [--dest "G:\\My Drive\\Selorson-Cloud-Inbox\\akunalia-world"]
      1) Blender -b (CPU, chỉ đọc) liệt kê mọi tệp akunalia_world.blend cần (colab_blender.py --task deps).
      2) akun_nen.zip   = cache nhà + texture (ít đổi; manifest giống lần trước thì bỏ qua, khỏi tải lại ~1 GB).
         akun_the_gioi.zip = akunalia_world.blend + world/data + world/flycam + bin/scripts/world/*.py (mỗi lần).
         Trong zip giữ nguyên cây thư mục tính từ ổ E:\\ (Akunarch/..., Tools-3D/...) nên link tương đối còn đúng.
      3) Chép colab_world_job.py + Akunalia_World_Render.ipynb cạnh gói (mở notebook từ Drive bằng Colab).
  python colab_pack.py fetch [--run <run_id>] [--outbox "G:\\My Drive\\Selorson-Cloud-Outbox"]
      Chép Outbox/<ngày>/akunalia-world/<run_id> về docs/the-gioi-mo/renders/colab/<run_id> (không ghi đè),
      so overview_nam.png với bản máy nhà, ghi compare.json + ảnh ghép, in dòng gợi ý cho ledger.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PureWindowsPath

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import world_layout as L  # noqa: E402

BLENDER = Path(os.environ.get("AKUNARCH_BLENDER_BIN", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"))
WORLD_BLEND = L.WORLD_DIR / "akunalia_world.blend"
PACK_DRIVE = "E:"  # mọi tệp phải nằm trên ổ này để giữ đường dẫn tương đối giữa .blend và texture
DEST = Path(r"G:\My Drive\Selorson-Cloud-Inbox\akunalia-world")
OUTBOX = Path(r"G:\My Drive\Selorson-Cloud-Outbox")
RENDERS = L.AKUNARCH / "docs" / "the-gioi-mo" / "renders"
STORED = {".jpg", ".jpeg", ".png", ".exr", ".zip", ".npz", ".mp4"}  # đã nén sẵn: khỏi nén lại


def arcname(p: Path) -> str:
    """E:\\Akunarch\\world\\x.blend → Akunarch/world/x.blend; tệp ngoài ổ E: thì không đóng gói được."""
    w = PureWindowsPath(p)
    if w.drive.upper() != PACK_DRIVE:
        raise ValueError(f"{p} không nằm trên ổ {PACK_DRIVE} — link tương đối sẽ gãy trên Colab")
    return "/".join(w.parts[1:])


def manifest(files: list[Path]) -> list[list]:
    return sorted([arcname(f), f.stat().st_size, f.stat().st_mtime_ns] for f in files)


def list_deps() -> dict:
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / "deps.json"
        cmd = [str(BLENDER), "-b", "--factory-startup", str(WORLD_BLEND), "--python-exit-code", "1", "--python", str(HERE / "colab_blender.py"), "--", "--task", "deps", "--out", str(js)]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)  # thiếu stdin=DEVNULL thì có lúc treo (KINH_NGHIEM 19)
        if r.returncode or not js.is_file():
            sys.exit(f"[DEPS] Blender lỗi (exit {r.returncode}):\n{r.stdout[-3000:]}\n{r.stderr[-2000:]}")
        return json.loads(js.read_text(encoding="utf-8"))


def write_zip(dest: Path, files: list[Path]):
    part = dest.with_suffix(".zip.part")  # Drive chỉ thấy tệp hoàn chỉnh sau os.replace
    with zipfile.ZipFile(part, "w") as zf:
        for f in files:
            comp = zipfile.ZIP_STORED if f.suffix.lower() in STORED else zipfile.ZIP_DEFLATED
            zf.write(f, arcname(f), compress_type=comp, compresslevel=1 if comp == zipfile.ZIP_DEFLATED else None)
    os.replace(part, dest)
    print(f"[ZIP] {dest.name} {dest.stat().st_size / 2**20:.0f} MB · {len(files)} tệp", flush=True)


def pack(a):
    dest = Path(a.dest)
    deps = list_deps()
    if deps["missing"]:
        sys.exit(f"[DEPS] .blend đang trỏ tới tệp không có ở máy nhà: {deps['missing']}")
    # normpath gỡ "..\.." mà không đi theo junction (resolve() có thể đổi sang ổ khác)
    files = {Path(os.path.normpath(p)) for p in deps["files"]}
    for f in files:
        arcname(f)  # chặn sớm tệp ngoài ổ E:
    if deps["stored_absolute"]:
        print(f"[DEPS] {len(deps['stored_absolute'])} đường dẫn lưu tuyệt đối — colab_blender.py sẽ nắn E:\\X → <root>/X:", *deps["stored_absolute"][:10], sep="\n  ", flush=True)
    nen = sorted(files - {WORLD_BLEND})
    world = [WORLD_BLEND, *sorted((L.WORLD_DIR / "data").glob("*")), *sorted((L.WORLD_DIR / "flycam").glob("*.json")), *sorted(HERE.glob("*.py"))]
    world = [f for f in world if f.is_file()]
    dest.mkdir(parents=True, exist_ok=True)
    man_p = dest / "akun_nen.manifest.json"
    man = manifest(nen)
    if (dest / "akun_nen.zip").is_file() and man_p.is_file() and json.loads(man_p.read_text(encoding="utf-8")) == man:
        print("[ZIP] akun_nen.zip không đổi — bỏ qua", flush=True)
    else:
        write_zip(dest / "akun_nen.zip", nen)
        man_p.write_text(json.dumps(man), encoding="utf-8")
    write_zip(dest / "akun_the_gioi.zip", world)
    (dest / "akun_pack.json").write_text(json.dumps({"blend_mtime_ns": WORLD_BLEND.stat().st_mtime_ns, "nen_files": len(nen), "world_files": len(world),
                                                     "stored_absolute": deps["stored_absolute"]}, indent=1, ensure_ascii=False), encoding="utf-8")
    for f in (HERE / "colab_world_job.py", HERE / "Akunalia_World_Render.ipynb"):
        shutil.copy2(f, dest / f.name)
    print(f"[PACK_OK] {dest} — chờ biểu tượng Google Drive báo đồng bộ xong rồi mới mở Colab", flush=True)


def compare(colab_png: Path, home_png: Path, out_dir: Path) -> dict:
    import numpy as np
    from PIL import Image

    a = np.asarray(Image.open(colab_png).convert("RGB"), np.float32)
    b = np.asarray(Image.open(home_png).convert("RGB"), np.float32)
    if a.shape != b.shape:
        return {"error": f"khác cỡ {a.shape} vs {b.shape}"}
    d = np.abs(a - b)
    mse = float((d**2).mean())
    rep = {"mean_abs_diff": round(float(d.mean()), 2), "pct_pixels_diff_gt16": round(float((d.max(-1) > 16).mean() * 100), 2),
           "psnr_db": round(10 * np.log10(255**2 / mse), 2) if mse else None}
    side = Image.new("RGB", (a.shape[1] * 2, a.shape[0]))
    side.paste(Image.open(home_png).convert("RGB"), (0, 0))
    side.paste(Image.open(colab_png).convert("RGB"), (a.shape[1], 0))
    side.thumbnail((2560, 2560))
    side.save(out_dir / f"so_sanh_{colab_png.stem}_nha_trai_colab_phai.jpg", quality=88)
    return rep


def fetch(a):
    runs = sorted(Path(a.outbox).glob("*/akunalia-world/*"), key=lambda p: p.name)
    if a.run:
        runs = [p for p in runs if p.name == a.run]
    if not runs:
        sys.exit(f"[FETCH] chưa thấy lượt nào trong {a.outbox}\\<ngày>\\akunalia-world (Drive đã đồng bộ xong chưa?)")
    src = runs[-1]
    dst = RENDERS / "colab" / src.name
    if dst.exists():  # không ghi đè bản đã lấy về (KINH_NGHIEM 19)
        sys.exit(f"[FETCH] {dst} đã có — xoá tay hoặc chọn --run khác")
    shutil.copytree(src, dst)
    rep = {"run": src.name, "from": str(src)}
    for png in sorted(dst.glob("overview_*.png")):
        home = RENDERS / png.name
        if home.is_file():
            rep[png.stem] = compare(png, home, dst)
    frames = sorted(dst.glob("*_frames/*.png"))
    rep["frames"] = len(frames)
    (dst / "compare.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    t = json.loads((dst / "timing.json").read_text(encoding="utf-8")) if (dst / "timing.json").is_file() else {}
    r = json.loads((dst / "render_report.json").read_text(encoding="utf-8")) if (dst / "render_report.json").is_file() else {}
    print("[FETCH]", json.dumps(rep, ensure_ascii=False), flush=True)
    print(f"[LEDGER gợi ý] Colab {r.get('gpu')} · backend {r.get('gpu_backend')} · render {r.get('render_seconds')} s · đỉnh VRAM {r.get('vram_peak_mb')} MB · "
          f"phiên ước {t.get('session_cu_est')} CU (số thật: bảng Resources) · {rep['frames']} khung · {dst}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack")
    p.add_argument("--dest", default=str(DEST))
    f = sub.add_parser("fetch")
    f.add_argument("--run")
    f.add_argument("--outbox", default=str(OUTBOX))
    a = ap.parse_args()
    pack(a) if a.cmd == "pack" else fetch(a)


if __name__ == "__main__":
    main()
