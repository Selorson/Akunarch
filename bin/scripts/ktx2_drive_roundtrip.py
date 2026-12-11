"""Nén KTX2 qua Drive Inbox của Colab (chế độ 📦, không mở cổng) rồi tráo bản nén về kho dự án.

  stage  : chép các .glb đã duyệt vào MyDrive/Selorson-Cloud-Inbox/<slug>/clockwork/ + ghi manifest SHA-256.
  apply  : đọc Outbox/<ngày>/<slug>__clockwork__<file>.glb, kiểm KHR_texture_basisu + bản JPEG ở nhà chưa đổi,
           rồi làm đúng quy ước app (gpu_queue.rs archive_stale_master_glb): _master cũ → _master/history/,
           JPEG đang chạy → _master/, bản KTX2 → chỗ cũ. Mặc định chạy thử; thêm --commit mới ghi.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
import sys
from datetime import datetime
from pathlib import Path

PROJECTS = Path(r"E:\Akunarch\projects")
DRIVE = Path(r"G:\My Drive")
INBOX = DRIVE / "Selorson-Cloud-Inbox"
OUTBOX = DRIVE / "Selorson-Cloud-Outbox"
MANIFEST = INBOX / "_akunarch_ktx2_manifest.json"

# Nhóm 1 trong docs/ops/KTX2_CUOI_DOT_2026-12-10.md (đã duyệt chốt theo NHAT_KY_TONG).
APPROVED = [
    "singularity-kyoto-sanctuary/clockwork/singularity-kyoto-sanctuary.glb",
    "singularity-kyoto-sanctuary/clockwork/singularity-kyoto-sanctuary_mechanism.glb",
    "singularity-stonehenge-avalon/clockwork/singularity-stonehenge-avalon.glb",
    "singularity-stonehenge-avalon/clockwork/singularity-stonehenge-avalon_mechanism.glb",
    "singularity-ganges-kalyan/clockwork/singularity-ganges-kalyan.glb",
    "eryndor-spiral-city/clockwork/eryndor-spiral-city.glb",
    "eryndor-spiral-city/clockwork/eryndor-spiral-city_mechanism.glb",
    "singularity-nam-bo-forest/clockwork/singularity-nam-bo-forest.glb",
    "eldarin-sanctuary-village/clockwork/eldarin-sanctuary-village.glb",
    "eldarin-sanctuary-village/clockwork/eldarin-sanctuary-village_mechanism.glb",
    "singularity-samos-olympus/clockwork/singularity-samos-olympus.glb",
    "singularity-samos-olympus/clockwork/singularity-samos-olympus_mechanism.glb",
    "singularity-dun-scaith/clockwork/singularity-dun-scaith.glb",
    "singularity-dun-scaith/clockwork/singularity-dun-scaith_mechanism.glb",
    "behadona-nilanda/clockwork/behadona-nilanda.glb",
    "behadona-nilanda/clockwork/behadona-nilanda_mechanism.glb",
    "temple-of-zyberon/clockwork/temple-of-zyberon.glb",
    "singularity-mount-meru/clockwork/singularity-mount-meru.glb",
    "khu9-underground-lab/clockwork/khu9-underground-lab.glb",
    "singularity-grey-ash-buffer/clockwork/singularity-grey-ash-buffer.glb",
    "khu9-futuristic-laser-lab/clockwork/khu9-futuristic-laser-lab.glb",
]

# Nhóm 2 (mục 3 của tài liệu trên): anh duyệt cho nén 2026-12-11 sau khi xem ảnh.
GROUP2 = [
    "crescent-ward-altar/clockwork/crescent-ward-altar.glb",
    "crescent-ward-altar/clockwork/crescent-ward-altar_mechanism.glb",
    "sky-sanctum-spire/clockwork/sky-sanctum-spire.glb",
    "sky-sanctum-spire/clockwork/sky-sanctum-spire_mechanism.glb",
    "temple-of-zyberon/clockwork/temple-of-zyberon_mechanism.glb",
    "singularity-nam-bo-forest/clockwork/singularity-nam-bo-forest_mechanism.glb",
    "singularity-ganges-kalyan/clockwork/singularity-ganges-kalyan_mechanism.glb",
    "singularity-mount-meru/clockwork/singularity-mount-meru_mechanism.glb",
    "singularity-grey-ash-buffer/clockwork/singularity-grey-ash-buffer_mechanism.glb",
    "khu9-underground-lab/clockwork/khu9-underground-lab_mechanism.glb",
    "khu9-futuristic-laser-lab/clockwork/khu9-futuristic-laser-lab_mechanism.glb",
]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def uses_ktx2(p: Path) -> bool | None:
    try:
        with open(p, "rb") as f:
            head = f.read(20)
            if head[:4] != b"glTF" or head[16:20] != b"JSON":
                return None
            doc = json.loads(f.read(struct.unpack("<I", head[12:16])[0]))
        return "KHR_texture_basisu" in (doc.get("extensionsUsed") or [])
    except (OSError, ValueError):
        return None


def outbox_name(rel: str) -> str:
    # Khớp OutboxArchiver._allocate_dest_path: các phần đường dẫn nối bằng "__".
    return "__".join(Path(rel).parts)


def stage(projects: Path, inbox: Path, files: list[str]) -> int:
    inbox.mkdir(parents=True, exist_ok=True)
    entries = {}
    for rel in files:
        src = projects / rel
        if uses_ktx2(src) is not False:
            print(f"BỎ   {rel}: không phải glTF JPEG (đã KTX2 hoặc hỏng)")
            continue
        dst = inbox / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        entries[rel] = {"sha256": sha256(src), "bytes": src.stat().st_size}
        print(f"CHÉP {rel} ({src.stat().st_size / 1048576:.1f} MB)")
    (inbox / MANIFEST.name).write_text(json.dumps(entries, indent=2), encoding="utf-8")
    print(f"\n{len(entries)} tệp, {sum(e['bytes'] for e in entries.values()) / 1048576:.0f} MB → {inbox}")
    return 0


def apply(projects: Path, inbox: Path, day_dir: Path, commit: bool) -> int:
    manifest = json.loads((inbox / MANIFEST.name).read_text(encoding="utf-8"))
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    ok = bad = 0
    for rel, info in manifest.items():
        runtime = projects / rel
        packed = day_dir / outbox_name(rel)
        problem = None
        if not packed.is_file():
            problem = f"chưa có {packed.name} trong Outbox"
        elif uses_ktx2(packed) is not True:
            problem = "bản Outbox không có KHR_texture_basisu"
        elif not runtime.is_file() or sha256(runtime) != info["sha256"]:
            problem = "bản JPEG ở nhà đã đổi sau khi chép lên Drive (dựng lại?) — bỏ, nén lại sau"
        if problem:
            print(f"BỎ   {rel}: {problem}")
            bad += 1
            continue
        master = runtime.parent / "_master" / runtime.name
        print(f"{'TRÁO' if commit else 'THỬ '} {rel}: {info['bytes'] / 1048576:.1f} → {packed.stat().st_size / 1048576:.1f} MB")
        if commit:
            master.parent.mkdir(exist_ok=True)
            if master.is_file():
                hist = master.parent / "history"
                hist.mkdir(exist_ok=True)
                master.rename(hist / f"{runtime.stem}.{ts}.glb")
            runtime.rename(master)
            shutil.copy2(packed, runtime)
            assert uses_ktx2(runtime) is True and sha256(master) == info["sha256"], rel
        ok += 1
    print(f"\n{ok} tệp {'đã tráo' if commit else 'sẵn sàng tráo (chạy lại với --commit)'}, {bad} tệp bỏ qua.")
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    st = sub.add_parser("stage")
    st.add_argument("--group", type=int, choices=(1, 2), default=1)
    a = sub.add_parser("apply")
    a.add_argument("--day", default=datetime.now().strftime("%Y-%m-%d"), help="thư mục Outbox/<ngày> (giờ Colab là UTC)")
    a.add_argument("--commit", action="store_true")
    args = ap.parse_args()
    if args.cmd == "stage":
        return stage(PROJECTS, INBOX, GROUP2 if args.group == 2 else APPROVED)
    return apply(PROJECTS, INBOX, OUTBOX / args.day, args.commit)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
