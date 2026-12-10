# Kế hoạch: render Thế Giới Mở trên Trạm Mây Colab

> 2026-12-10 · Claude · theo R33 (máy nhà chỉ chạy việc CPU, render chính thức lên Colab).
> **Trạng thái (kiểm 2026-12-10 10:40): đã soạn xong script, CHƯA chạy lần nào** (Drive chưa có gói `akun_*.zip`; anh muốn tự tìm máy và chạy tay trước). Các số thời gian/CU dưới đây là **dự toán** từ lượt Eryndor ở máy nhà, chưa đo trên Colab.
> Anh chốt cuối phiên G2: **chưa render clip chính thức cho tới khi xây xong toàn bộ** → lượt đầu chỉ chạy preset `thu` (có thể thêm `toan_canh`); preset `eryndor`/`ham` để dành. Việc còn lại: bảng ★ của [`implementation_plan.md`](implementation_plan.md) (A2, B6, C4).

## 1. Phạm vi

| Làm | Không làm |
|---|---|
| Đóng gói `.blend` thế giới + cache nhà + texture lên Drive (máy nhà, CPU) | Render GPU ở máy nhà |
| Cài Blender 5.2.3 trên Colab, render Eevee headless, cất kết quả lên Drive Outbox | KTX2, đẩy Selorson, sửa `.glb` gốc |
| Lấy kết quả về `renders/colab/<lượt>/`, so ảnh với bản máy nhà | Sửa Rust / build lại app (mục 7, chờ anh) |

Tệp mới / sửa (đều là script, không đụng app):

| Tệp | Chạy ở đâu | Việc |
|---|---|---|
| `bin/scripts/world/colab_pack.py` | máy nhà, Python thường | `pack` đóng gói lên Drive · `fetch` lấy về + so ảnh |
| `bin/scripts/world/colab_blender.py` | bên trong Blender | `deps` (máy nhà, CPU, chỉ đọc) · `probe` + `render` (Colab) |
| `bin/scripts/world/colab_world_job.py` | Colab, Python của Colab | `setup` · `probe` · `render --preset` · `outbox` |
| `bin/scripts/world/Akunalia_World_Render.ipynb` | Colab | 6 ô bấm tay, gọi `colab_world_job.py` |
| `bin/scripts/world/render_world_draft.py` (sửa) | — | thêm `--frames a:b` (đoạn khung, ffmpeg `-start_number`) + `--keep-frames 1` (giữ PNG từng khung) |
| `bin/scripts/tests/test_colab_world.py` | máy nhà | 6 test logic thuần (chưa chạy) |

## 2. Gói đẩy lên Drive

Thư mục: `MyDrive/Selorson-Cloud-Inbox/akunalia-world/` (ở máy nhà là `G:\My Drive\Selorson-Cloud-Inbox\akunalia-world\`).

| Tệp trên Drive | Nội dung | Cỡ ước | Khi nào tải lại |
|---|---|---|---|
| `akun_nen.zip` | 17 cache `world/cache/<slug>.blend` (texture đã pack sẵn bên trong, R7) + `world/tex1k` (R28) + texture Poly Haven 2k địa hình + mọi tệp ngoài khác `.blend` trỏ tới | ~0,8–0,9 GB | chỉ khi danh sách / cỡ / mtime đổi (`akun_nen.manifest.json`), thường là khi dựng lại cache nhà |
| `akun_the_gioi.zip` | `world/akunalia_world.blend` (70 MB) + `world/data/*` (heightmap cho `render_world_views`) + `world/flycam/*.json` + `bin/scripts/world/*.py` | ~30–75 MB | mỗi lần `pack` |
| `akun_pack.json` | mtime `.blend`, số tệp, các đường dẫn lưu tuyệt đối | nhỏ | mỗi lần |
| `colab_world_job.py`, `Akunalia_World_Render.ipynb` | để notebook mở thẳng từ Drive | nhỏ | mỗi lần |

**Link tương đối:** danh sách tệp không đoán tay mà lấy từ chính `.blend` (`bpy.utils.blend_paths`, chạy Blender `-b --factory-startup` ở máy nhà, chỉ CPU, không lưu). Trong zip giữ nguyên cây thư mục tính từ ổ `E:\` (`Akunarch/world/...`, `Tools-3D/polyhaven/...`), Colab bung vào `/content/akun/`, nên đường dẫn tương đối `//..\..\Tools-3D\...` mà Blender lưu lúc dựng (`relative_remap=True`) vẫn trỏ đúng. Hai chỗ có thể vướng, script đã xử lý:
- Blender lưu đường dẫn tương đối kiểu Windows (dấu `\`). Trên Linux `colab_blender.py` đổi `\` → `/` rồi thử lại.
- Tệp nào lưu tuyệt đối `E:\X` thì nắn thành `/content/akun/X`. Tệp ngoài ổ `E:` thì `pack` dừng ngay (không giữ được cây thư mục).
- Còn thiếu tệp nào sau khi nắn thì **dừng trước khi render** (in `[MISSING]`), không tốn CU ra ảnh texture hồng.

`world_layout.py` ghi cứng `E:\Akunarch`: `colab_blender.py` vá `L.AKUNARCH`/`L.WORLD_DIR` trong bộ nhớ trước khi nạp `render_world_draft`, và trỏ `FFMPEG` sang ffmpeg của Colab. Không sửa `world_layout.py`.

Zip: tệp đã nén sẵn (`jpg/png/npz/mp4`) để nguyên, `.blend` (lưu `compress=False`) nén nhẹ mức 1. Ghi ra `.zip.part` rồi mới đổi tên, để Google Drive không tải lên nửa tệp.

## 3. Blender + Eevee trên Colab

- **Bản:** `blender-5.2.3-linux-x64.tar.xz` từ `download.blender.org/release/Blender5.2/`, khớp đúng máy nhà (`Blender 5.2.3 LTS`, log `render_eryndor.log`). Kiểm sha256 theo bảng `blender-5.2.3.sha256` của blender.org, lệch là không cài. ~350 MB, tải ~0,5–1 phút.
- **Eevee hay Cycles: Eevee.** Cảnh đã chỉnh riêng cho Eevee: sương khí quyển trong shader (R3), mây là đĩa alpha (R29), ẩn địa hình trong hầm bằng shader trong suốt (R23). Cycles sẽ ra ảnh khác (volume thật, ánh sáng khác), không so được với bản máy nhà và phải soát lại toàn bộ. Cycles để dành cho Phase sau nếu anh muốn bản đẹp hơn.
- **Headless (không màn hình): CHƯA KIỂM, đây là rủi ro lớn nhất.** Eevee cần ngữ cảnh GPU. Ô `probe` render 1 khung 64×64 và đọc `gpu.platform.renderer_get()`:
  1. thử backend mặc định (OpenGL qua EGL của driver NVIDIA);
  2. không được thì thử `--gpu-backend vulkan` (đã cài `libvulkan1`);
  3. cả hai ra `llvmpipe` (vẽ bằng CPU, chậm hàng chục lần) hoặc lỗi → **dừng, trả máy, báo em**. Không tự chuyển sang Cycles hay CPU.
- **Card:** **L4** (22 GiB, 2,33 CU/giờ) mặc định: rẻ nhất theo dự toán dưới, đỉnh VRAM render ở nhà 10,8 GB (R32) vừa thoải mái. L4 hay hết chỗ (503) thì **G4** (RTX PRO 6000, 12,35 CU/giờ, nhanh hơn ~3–4 lần L4 nhưng tốn hơn ~1,5 lần cho cùng việc). A100/H100 chưa có số đo CU, không chọn.

## 4. Cách gọi

**Đợt này: chạy tay qua notebook, không qua cầu nối.** 6 ô:

1. ghi giờ bắt đầu phiên, `nvidia-smi`, gắn Drive;
2. `setup`: cài thư viện hệ thống, tải + kiểm Blender, chép 2 zip khỏi Drive rồi bung vào `/content/akun` (chép 1 tệp lớn nhanh hơn đọc lẻ qua FUSE);
3. `probe` (mục 3);
4. `render --preset thu` rồi hiện ảnh toàn cảnh + vài khung hầm ngay trong notebook;
5. `outbox`: chép từng lượt + `timing.json` lên `MyDrive/Selorson-Cloud-Outbox/<ngày>/akunalia-world/<lượt>/`, `flush_and_unmount`;
6. `runtime.unassign()` trả máy.

Các preset (`colab_world_job.py PRESETS`), mỗi lượt ra 1 thư mục riêng có `render.log` + `render_report.json` (giây, đỉnh VRAM, GPU, backend, CU ước):

| Preset | Cờ cho `render_world_draft.py` | Ra |
|---|---|---|
| `thu` | `--cams nam --fly CAM_FLY_HAM --prefix ham_thu --frames 292:315 --keep-frames 1` | `overview_nam.png` 1920×1080 + `ham_thu_frames/` 24 PNG 1280×720 + mp4 beauty/depth 24 khung |
| `toan_canh` | `--clip 0` | 4 ảnh 1920×1080 |
| `eryndor` | `--stills 0 --fly CAM_FLY --prefix flycam` | clip 384 khung + depth |
| `ham` | `--stills 0 --fly CAM_FLY_HAM --prefix ham` | clip hầm 576 khung + depth |

Khung 292 là khung `ham_cong` (cổng hầm) của `render_world_views.py`; 24 khung 292–315 đi qua cổng vào hành lang, đúng chỗ khó nhất (mặt nạ ẩn địa hình R23, đèn hầm, khoảng hở R24).

**Sau này tự động** (khi anh đã chạy tay ưng): xem mục 7, cần sửa app nên chờ anh.

## 5. Lấy kết quả về

`python colab_pack.py fetch [--run <lượt>]` (máy nhà, chờ Google Drive đồng bộ Outbox xong):
- chép `Outbox/<ngày>/akunalia-world/<lượt>/` → `docs/the-gioi-mo/renders/colab/<lượt>/`; **thư mục đã có thì từ chối, không ghi đè** (bài học R31);
- so `overview_*.png` với bản máy nhà cùng tên trong `renders/` (render từ đúng `.blend` lúc 04:32, cùng 1920×1080, 32 mẫu): `mean_abs_diff`, `% điểm ảnh lệch > 16`, PSNR + ảnh ghép `so_sanh_..._nha_trai_colab_phai.jpg` → `compare.json`;
- in 1 dòng gợi ý cho ledger (GPU, backend, giây render, đỉnh VRAM, CU ước).

Lưu ý so sánh: Eevee khác driver/card sẽ lệch nhiễu nhỏ (khử răng cưa, bóng mềm). Lệch lớn, nhất là từng mảng, thì nghi thiếu texture hoặc sai giờ trong ngày. **Hầm chưa có bản máy nhà để so** (R32/R33: clip hầm chưa từng render ở nhà, ảnh soát cận cảnh không được lưu), nên 24 khung hầm chỉ soát bằng mắt.

## 6. Dự toán CU

Gốc đo ở máy nhà (RTX 4080, lượt Eryndor 834 s, `render_eryndor.log`): ảnh tĩnh 1920×1080 ~12 s/ảnh · clip beauty 1280×720 16 mẫu **1,84 s/khung** · depth **0,15 s/khung**.
Hệ số so với 4080 (ước, chưa đo): **L4 ×3** (khoảng 2,5–4: L4 giới hạn 72 W, băng thông bộ nhớ ~0,4 lần) · **G4 ×0,7** (0,6–0,9).
Chi phí cố định mỗi phiên: gắn Drive + cài Blender + bung gói + probe ~5 phút, biên dịch shader Eevee lần đầu ~1–3 phút (máy mới chưa có cache shader).

| Việc | Máy nhà (đo/ước) | L4 ước | CU L4 | G4 ước | CU G4 |
|---|---|---|---|---|---|
| 4 ảnh toàn cảnh 1920×1080 | 47 s (đo) | ~2,5 phút | 0,10 | ~0,6 phút | 0,12 |
| Clip Eryndor 384 khung + depth | 765 s (đo) | ~38 phút | 1,49 | ~9 phút | 1,84 |
| Clip hầm 576 khung + depth | ~1.150–1.500 s (ước: 1,99 s/khung, +30% vì 11 đèn điểm trong hầm) | ~58–75 phút | 2,25–2,91 | ~13–18 phút | 2,76–3,60 |
| Cố định phiên (~8 phút) | — | 8 phút | 0,31 | 8 phút | 1,65 |
| **Trọn bộ 3 việc trong 1 phiên** | | **~1,8–2,1 giờ** | **~4,2–4,8 CU** (khoảng 3,5–6,3) | **~0,5–0,6 giờ** | **~6,4–7,2 CU** (khoảng 5,7–8,8) |
| **Chạy thử** (1 ảnh + 24 khung hầm) | | ~10–12 phút | **~0,4–0,5 CU** | ~7–9 phút | ~1,5–1,9 CU |

→ L4 rẻ hơn ~1,5 lần, G4 nhanh hơn ~4 lần. Gom cả 3 việc vào 1 phiên để chỉ trả chi phí cố định 1 lần. Cả trọn bộ chưa tới 1% gói 1.000 CU.

Đo CU thật: ghi số CU trong bảng **Resources** của Colab trước ô 1 và sau ô 6. `timing.json` chỉ ước theo đồng hồ (giờ phiên × đơn giá).

## 7. Phần phải sửa app (TÁCH RIÊNG · CHỜ ANH, chưa làm gì)

Để Akunarch tự gửi việc render thế giới lên Colab như TRELLIS (`gpu_enqueue(..., target: 'remote')`), cần:

1. **Rust `E:\Akunarch\app\src-tauri\src\gpu_queue.rs`**: mode mới `world_render` (thay bọc `run_world_render.py` theo R1), có nhánh `target: 'remote'` đi Làn Remote (`remote_mutex`), payload chỉ gồm preset + cờ, không nhúng URL/token. → **build lại + hot-swap `akunarch.exe`, phải hỏi anh.**
2. **Trạm Mây (`E:\Selorson-Ecosystem\cloud\colab_worker.py` + `colab_ssh_bridge.py`)**: gói mới `--mode blender_world` (cài Blender thay vì nạp model, bung `akun_*.zip` từ Drive Inbox), endpoint nhận preset → chạy `colab_world_job.py`, trả file kết quả qua đường tải về như `.glb`, rồi tự tắt 5 giây như các mode khác. Không phải Rust nhưng là hạ tầng chung của FilmForge + Akunarch, nên cũng để anh duyệt sau khi chạy tay.
3. **`akunarch-mcp`**: thêm `world_render` vào danh sách mode của `gpu_enqueue`.
4. Giao diện: nút "Render thế giới trên Mây" + ước CU theo bảng mục 6 (sửa lại số sau khi có số đo thật).

Đề xuất thứ tự: anh chạy tay `thu` → em chỉnh số đo mục 6 → anh chạy tay trọn bộ → lúc đó mới quyết có làm 1–4 không.

## 8. Cách anh chạy tay (tóm tắt)

```text
1. Máy nhà:  cd E:\Akunarch\bin\scripts\world  →  python colab_pack.py pack
   (chờ biểu tượng Google Drive báo đồng bộ xong)
2. Drive web: mở MyDrive/Selorson-Cloud-Inbox/akunalia-world/Akunalia_World_Render.ipynb bằng Colab
   → chọn L4 (hết thì G4) → ghi số CU → chạy ô 1 → 2 → 3 → 4 → 5 → 6
3. Máy nhà:  python colab_pack.py fetch   (chờ Drive kéo Outbox về xong)
   → ghi số CU trước/sau + dòng [LEDGER gợi ý] cho em ghi ledger + NHAT_KY_TONG
```

## 9. Chưa kiểm / rủi ro

- **Chưa chạy bất cứ thứ gì**: kể cả `pack` (lệnh liệt kê tệp chạy Blender CPU ở máy nhà) và 6 test trong `test_colab_world.py`.
- **Eevee headless trên Colab chưa được chứng minh** (mục 3). Nếu probe hỏng cả 2 backend thì phương án kế là chạy dưới màn hình ảo có GPU (VirtualGL/EGL) hoặc chấp nhận Cycles; cả hai đều phải bàn lại với anh.
- Hệ số L4/G4 so với 4080 là ước tính; số thật sau lượt `thu` sẽ thay vào mục 6.
- Đường dẫn texture trong `.blend` mới chỉ suy ra từ mã dựng (`relative_remap=True`); `pack` sẽ in ra nếu có đường dẫn lưu tuyệt đối.
- Ổ Google Drive (`G:\My Drive`) phải còn ~1 GB trống; tải lên lần đầu ~0,9 GB tùy mạng nhà.
