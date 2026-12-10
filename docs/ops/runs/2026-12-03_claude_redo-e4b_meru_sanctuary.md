# 2026-12-03 · Claude · Làm lại E4b Meru bản thật (lượt tiếp) — DỪNG sau 3 vòng sửa

- Soi + sửa 3 vòng trên nháp CPU (`scratch/redo/e4b_meru_sanctuary/draft/e4b_r{2,3,4}.glb`), render qua GpuJobQueue #382–#384 (~3,4 GB VRAM).
- Ảnh: `docs/redo/e4b_meru_sanctuary/screenshots/CMP_r{2,3,4}.png`, `OVL_r{2,3,4}.png`. Đo pixel: `scratch/redo/e4b_meru_sanctuary/metric.py`.
- Test thêm 4 cái (tuyết, vách đứng, thang bám nền, trong sa bàn): `tests/test_singularity_mount_meru_real.py` 17/17 xanh trên r4.
- Kết quả: bố cục kiến trúc khớp concept; **phần núi chưa đạt** (vách tấm phẳng tối, sườn trơn). Chưa assemble chính thức, chưa QA4.
- Chi tiết + bảng A/B/C/D: `docs/redo/e4b_meru_sanctuary/ledger.md`.

## Phiên 2 (2026-12-03) — làm lại từ đầu v2

- Anh giao: viết lại layout/parts/assemble, núi chiếu ngược từ concept, vách granite thành khối, mép cắt 3–8 m, giữ 2 đỉnh 49,8/38,8 m.
- Làm: mạng sống núi + khối granite đặt theo bản đồ đá concept (chi tiết `docs\redo\e4b_meru_sanctuary\ledger.md` mục v2). Bản r4 sao lưu `scratch\redo\e4b_meru_sanctuary\old_r4\`.
- Kết quả: 4 nháp v2a–v2d; 2 đỉnh 49,8/38,8 m ✅, mép cắt 3,2–6,9 m ✅, nhũ băng 255 ✅, không đâm xuyên ✅; test 19/21 (đỏ: `wall_frac`, `crag_slab`).
- **Chưa đạt mắt**: sườn tuyết trơn + đá rời như bia (E4). Dừng theo luật 3 vòng, chờ anh chọn cách dựng mặt núi (ledger "DỪNG").
- Không chạy `assemble_glb` (bản trong app vẫn là bản cũ 2026-11-16). Đã đặt `concept_paths`/`local_image_path` của dự án = concept hero → dự án lên đầu danh sách "Dự án mở" như anh dặn.

- 2026-12-03 21:09: theo lời anh, đưa nháp **v2d** vào app bằng `assemble_glb` (job #389) → `projects\singularity-mount-meru\clockwork\singularity-mount-meru.glb`, 262,5k tam giác; bản 16/11 sao lưu `_archiveedo_backup4b_meru_sanctuary�6-12-03_before_v2\`. Dự án đứng đầu "Dự án mở". Vẫn là nháp chưa đạt (E4), test 19/21.

## Phiên 2 (tiếp) — v3 tấm đá Voronoi (anh chốt phương án 1 + R6)

- 3 vòng v3a → v3c, không còn ❌. Bản chốt vào app: `projects\singularity-mount-meru\clockwork\singularity-mount-meru.glb` (job #394, 296,6k tam giác), test 21/21 xanh.
- QA4 4 góc trong akunarch.exe: `docs\redo\e4b_meru_sanctuary\screenshots\QA4_final_sheet.png`; so concept: `CMP_final.png`, `OVL_final.png`.
- Thêm `clockwork\singularity-mount-meru.camera.json` (camera hero) như Kyoto/Eldarin.
- 🟡 còn: vai trái hơi tràn, vàng thừa (kiến trúc r4), chóp TRELLIS be hồng. Chờ anh duyệt; anh OK thì xoá sạch bản cũ.
