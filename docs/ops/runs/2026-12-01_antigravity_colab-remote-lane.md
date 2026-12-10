# Nhật ký chạy — Phần 3: Nâng cấp Akunarch với Làn Remote Colab độc lập (`0%` chặn chéo máy nhà)

- **Ngày:** `2026-12-01`
- **Thực thi:** `Antigravity` (`/goal` + kiểm toán kép độc lập 2 vòng `selorson-audit` & `ponytail-review`)
- **Phạm vi:** Chỉ nâng cấp trong `E:\Akunarch\` (giữ nguyên toàn bộ thay đổi chưa commit sẵn có; `0` chạm `D:\ComfyUI-Rieng` và `D:\AI-Models`; không chạy `Hot-Swap .exe`, không `git commit/push`).

## 1. Các hạng mục đã hoàn thành
1. **Tách Làn Remote độc lập (`remote_mutex`) trong `app/src-tauri/src/gpu_queue.rs` & `lib.rs`:**
   - Job `comfyui` + `mode = "comfy_workflow"` + `target = "remote"` đi qua `remote_mutex` riêng biệt: chạy song song với `Blender` / `Hunyuan3D` ở máy nhà, không bị giữ bởi `:8189` / `:8188` / `nvidia-smi`, không phát `akunarch://gpu-job-starting` tháo sân khấu WebGL 3D đang mở, và không chặn ngược `bin/scripts/comfyui_rieng.ps1` khi mở `:8189`.
   - Cấu hình kết nối mây lưu trong `studio_settings` (`comfy_target`, `comfy_remote_url`, `comfy_remote_token`, `comfy_remote_auto_shutdown` mặc định `true`); chặn `http://` ngoài loopback, không nối thừa `:443`/`:80`, tự xóa sạch token cũ khi đổi sang máy chủ khác không kèm `#token` (`Ruling #1`), lọc sạch không phân biệt hoa thường mọi trường URL/Token khỏi `gpu_jobs.payload_json`, và chỉ truyền khóa cho tiến trình Python remote qua biến môi trường `AKUNARCH_COMFY_TOKEN` (gỡ biến này khỏi mọi tiến trình con cục bộ).
   - Giữ ấm mô hình trên Colab cho các chi tiết cùng workflow, tự gọi `POST <base_url>/free` khi đổi sang file workflow khác (`Ruling #4`); khi cạn hàng đợi Remote (không có job lỗi hay `prompt_id` dở dang trong `.remote_prompt_id.json`) và `auto_shutdown == true`, tự gửi `POST <base_url>/selorson/shutdown` kèm `{"reason": "akunarch_done"}`.
2. **Nâng cấp `bin/scripts/comfy_run_workflow.py`:**
   - Nhận `--target local|remote`, `--base-url`, `--free-after`, `--shutdown-when-done`; đọc `AKUNARCH_COMFY_TOKEN`, gắn `Authorization: Bearer <token>` + `User-Agent: Selorson-Studio/1.0` trên toàn bộ truy vấn (kể cả `/view`), xử lý thân rỗng `0 byte` của `POST /free` trên `ComfyUI v0.45.0`, cấm gọi `start_server()` khi `remote`, kiểm trần `95 MiB` trên `trycloudflare.com` trước khi đọc tệp vào RAM, lưu `<out_dir>/.remote_prompt_id.json` gắn `AKUNARCH_JOB_ID` để nối lại `/history/{pid}` khi rớt mạng và đối chiếu `/queue` mỗi 15 nhịp quét.
3. **Đồng bộ Giao diện Svelte 5 & `akunarch-mcp` (`v2.3.4`):**
   - Khung **Trạm Mây Colab** gọn trong `GpuQueuePanel.svelte` (nút **📋 Dán 1 chạm (URL#Token)** ẩn khóa khỏi DOM, ô *☑️ Tự tắt Colab ngay khi xong* mặc định bật, nút kiểm tra kết nối và nút **⏹ Tắt Colab ngay**), đồng bộ hai chiều với `+page.svelte` và khóa an toàn trong `updater-state.svelte.ts`.
   - Bổ sung 2 tool `comfy_cloud_config` và `comfy_cloud_shutdown` (tổng 18 tool) trong `mcp/akunarch-mcp/src/{server,gpu}.mjs`.

## 2. Kết quả kiểm thử & Kiểm toán 2 vòng
- **Rust (`cargo test -j 8 --lib`):** `82/82` pass (`0` cảnh báo).
- **UI (`npm test` + `npm run check`):** `46/46` pass, `svelte-check` `0 errors, 0 warnings`.
- **MCP (`npm test`):** `38/38` pass (`1` live skip).
- **Python (`unittest`) & PowerShell AST:** `20/20` (`bin/scripts/tests`) + `279/279` (`bin/scripts/clockwork/tests`) pass; `comfyui_rieng.ps1` `PARSE_ERRORS=0`, giữ nguyên UTF-8 BOM.
- **Kiểm toán độc lập vòng 2 (`selorson-audit` + `ponytail-review`):** Cả hai chốt **`Ship` (`0` lỗi tồn đọng)**.
