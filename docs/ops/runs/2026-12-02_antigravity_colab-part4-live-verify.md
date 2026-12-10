# Nhật Ký Phiên — Phần 4 Colab: Nghiệm Thu Thật Đầu-Cuối, Cổng SSH Local & Cập Nhật Sổ Tay (`2026-12-02`)

- **Người thực hiện:** `Antigravity`
- **Phạm vi:** Hoàn tất trọn vẹn **Phần 4** trong [`E:\Selorson-Ecosystem\cloud\COLAB_MASTER_PLAN.md`](file:///E:/Selorson-Ecosystem/cloud/COLAB_MASTER_PLAN.md) & [`COLAB_LEDGER.md`](file:///E:/Selorson-Ecosystem/cloud/COLAB_LEDGER.md). Tuyệt đối không đụng `D:\ComfyUI-Rieng` và `D:\AI-Models`, chưa chạy `Hot-Swap .exe` khi chưa được anh duyệt.

## 1. Các lỗi đường truyền thực tế phát hiện & khắc phục dứt điểm
1. **Chặn `HTTP 530` trên `trycloudflare.com` từ máy ảo Colab:**
   - Mặc định `cloudflared tunnel` dùng giao thức `QUIC` (`UDP 7844`) vốn bị hạ tầng mạng của Google Colab chặn chiều đi.
   - Đã thêm cờ `--protocol http2` (`TCP 443`) và chờ xác nhận `"Registered tunnel connection"` trong [`colab_worker.py`](file:///E:/Selorson-Ecosystem/cloud/colab_worker.py) + nhúng lại vào [`Selorson_Cloud_GPU.ipynb`](file:///E:/Selorson-Ecosystem/cloud/Selorson_Cloud_GPU.ipynb) (`SHA-256 = 5b4818d6...`).
2. **Treo `apt-get update` 8 phút trên Colab Ubuntu 24.04:**
   - Bỏ hẳn `apt-get update` khi máy ảo đã có sẵn `/usr/bin/ffmpeg`; cài `aria2c` qua `uv pip` (`0,8 giây`) kèm bộ tải dự phòng `8 luồng HTTP Range` thuần Python, kéo mô hình về ổ NVMe đạt `304–355 MiB/s`.
3. **Tích hợp `google-colab-cli` chính chủ & cầu nối `SSH` cổng nội bộ `127.0.0.1:18188` trên Windows thuần (`0` WSL2/Hyper-V):**
   - Cài đặt `google-colab-cli` (`v0.8.1.dev21`), xác thực OAuth2 lưu khóa vào `Windows Credential Manager`.
   - Viết công cụ [`colab_ssh_bridge.py`](file:///E:/Selorson-Ecosystem/cloud/colab_ssh_bridge.py) mở thẳng đường hầm `SSH` (`http://127.0.0.1:18188#<token>`) nối vào trạm mây (hỗ trợ tiếp quản ngay máy GPU đang mở trên trình duyệt, không giới hạn trần `95 MB` khi gửi tệp video lớn).

## 2. Kết quả Nghiệm thu Thật Đầu-Cuối trên `Colab Pro+` (`NVIDIA L4` `22,03 GiB`)
- **Đúc mảnh 3D `TRELLIS.2` (`Akunarch` worker `comfy_run_workflow.py --target remote --free-after`):**
  - Ảnh đầu vào nền trắng `#FFFFFF`: `eryndor_pinnacle_ref.png`.
  - Thời gian hoàn tất: **`98,6 giây`** (`1,64 phút`).
  - Thành phẩm tải về ổ `E:\`: `E:\Selorson-Ecosystem\cloud\live_verify_out\trellis2\colab_live_pinnacle_3d_colab_live_pinnacle_00001.glb` (**`13,92 MiB`** / `14.591.868 bytes`, glTF v2 chuẩn `100%`, `1 mesh`, `3 ảnh PBR 2K`).
- **Dựng phim ngắn `MiniMax H3` (`FilmForge` `PipelineManager` `comfy_target = "remote"`):**
  - Đầu vào: 2 khung khóa `864×480` chuyển cảnh Tháp `Eryndor` Bản thật → Bản cơ khí (`124` khung @ `24 fps` = `5,167s`, `8-step Turbo LoRA`, âm thanh `H3`).
  - Thành phẩm tải về ổ `E:\`: `E:\Selorson-Ecosystem\cloud\live_verify_out\colab_live_minimax_h3.mp4` (**`1,53 MiB`** / `1.600.656 bytes`, `H.264` `864×480` `124` khung + `AAC 32 kHz`, kiểm tra 3 khung hình sạch nét).
- **Sao lưu tự động lên Google Drive (`Selorson-Cloud-Outbox`):**
  - Đã đồng bộ đủ `.glb`, `.webm`, `.flac` vào `/content/drive/MyDrive/Selorson-Cloud-Outbox/2026-12-02` và gọi `drive.flush_and_unmount()` trước khi tắt máy.
- **Tài nguyên máy nhà & Tự ngắt trả GPU `< 5 giây`:**
  - VRAM AI phát sinh trên `RTX 4080` máy nhà: **`0 MB`** (`0` tiến trình Python/ComfyUI nội bộ; cổng `:8187`, `:8188`, `:8189` nguyên vẹn).
  - Ngay khi `FilmForge` xong việc và gọi `POST /selorson/shutdown`, Colab tự ngắt máy trả GPU trong **`< 5 giây`**.
  - Kiểm tra `colab sessions` & `colab usage`: **`Active assignments: 0`**, **`Usage rate: 0.00/hr`**, số dư còn **`996,49 CU`** (trọn phiên nạp đủ bộ `82,63 GiB` + đúc 3D + dựng phim tốn đúng **`0,55 CU`**).

## 3. Kiểm thử tự động & Cập nhật tài liệu
- Python worker test (`test_colab_worker.py`, `-W error::ResourceWarning`): **`14/14` xanh**.
- Rust integration test (`cargo test -j 8 --test colab_remote_cloud` tại `E:\FilmForge\app\src-tauri`): **`8/8` offline xanh**, `0` cảnh báo (kèm bài test live `colab_09`).
- Đã cập nhật bảng định mức `CU` và hướng dẫn vận hành vào [`AKUNARCH_3D_PIPELINE.md`](file:///E:/Selorson-Ecosystem/playbooks/AKUNARCH_3D_PIPELINE.md), [`E:\FilmForge\PLAN.md`](file:///E:/FilmForge/PLAN.md), [`README_COLAB.md`](file:///E:/Selorson-Ecosystem/cloud/README_COLAB.md), [`COLAB_MASTER_PLAN.md`](file:///E:/Selorson-Ecosystem/cloud/COLAB_MASTER_PLAN.md) và [`COLAB_LEDGER.md`](file:///E:/Selorson-Ecosystem/cloud/COLAB_LEDGER.md).

## 4. Trạng thái bàn giao
- Đang dừng lại xin phép anh để chạy **`Hot-Swap .exe`** chính thức (`cargo build -j 8 --release` + đối chiếu `SHA-256`) cho `%LOCALAPPDATA%\FilmForge\filmforge.exe` và `%LOCALAPPDATA%\Akunarch\akunarch.exe`.
