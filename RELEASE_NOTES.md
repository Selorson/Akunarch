## Akunarch v2.3.3 — Bản vá hậu kiểm toán REM-21, REM-74, REM-79 (2026-11-28)

- **Điện ảnh & ComfyUI (`REM-21`):**
  - Bước ComfyUI chọn đầu ra theo thứ tự: video (`.mp4`/`.webm`/`.mov`) trước, ảnh đơn chỉ khi workflow là ảnh; thiếu hoặc sai dòng `OUTPUT=` thì dùng lại bản render Blender (`_raw.mp4`) thay vì báo lỗi.
  - Không còn xóa bản render Blender khi ComfyUI lỗi, bị hủy hoặc thiếu workflow.
- **Hàng đợi GPU (`REM-74`):**
  - Sửa ngược logic: luôn gửi `/free` cho ComfyUI nội bộ cổng `8187` của Akunarch kể cả khi `8188`/`8189` đang bận (vẫn từ chối gửi `/free` tới `8188`/`8189`).
  - Trước job GPU nặng, đọc VRAM trống bằng `nvidia-smi`; dưới 4096 MB thì giữ job ở `queued` kèm lý do, thử lại sau 5 giây. Không đọc được `nvidia-smi` thì cho chạy tiếp và ghi log.
- **Đóng gói ô thế giới mở (`REM-79`):**
  - Làm sạch `episode_slug` trước khi dựng tên entry zip và đường dẫn; model `.glb` thiếu nguồn báo lỗi rõ thay vì chiếm mất tên `models/...`; script Python khử trùng model theo đường dẫn nguồn.
  - Chép file vào zip bằng stream thay vì đọc cả file vào RAM.
- **Tài liệu:** sửa cổng ComfyUI của Akunarch từ `8188` thành `8187` trong `KINH_NGHIEM.md`, `HUONG_DAN_COMFYUI.md`, `comfyui-rieng/walkthrough.md` (`8188` là của FilmForge).

## Akunarch v2.3.2 — Bản vá ổn định toàn diện 28 lỗi kiểm toán (2026-11-26)

- **Toàn vẹn dữ liệu & tài nguyên 3D (`BUG-01..03`):**
  - Tự nhận diện `.glb` chuẩn JPEG/PNG mới xuất để không lấy nhầm `_master` cũ, đồng thời lưu lịch sử vào `_master/history/`.
  - Thêm cổng kiểm định nhị phân glTF 2.0 + chặn đẩy nhầm texture KTX2 BC7 chỉ dành cho Desktop (`vkFormat = 145/146`) sang Selorson Web/Mobile.
  - Khóa đồng bộ theo từng dự án (`MANIFEST_SLUG_LOCKS`), ghi nguyên tử `project.akun.json` qua `.tmp` + `sync_all()` + `rename` và bảo vệ dữ liệu khi file JSON lỗi cú pháp.
- **Điều phối hàng đợi GPU & tiến trình con (`BUG-04..09`, `BUG-12`):**
  - Cho phép bấm **Dừng ngay** với tác vụ GPU đang chạy (`running`), thu hồi toàn bộ cây tiến trình con/cháu bằng `ScopedJobObject` (`KILL_ON_JOB_CLOSE`) và `taskkill /T /F`.
  - Đồng bộ lockfile cổng `8189` hai chiều giữa `comfyui_rieng.ps1` và `GpuJobQueue` để nhường trọn 16 GB VRAM khi mở ComfyUI riêng.
  - Gia cố kết nối MCP CDP (`createSessionGetter` single-flight, chống sập WebSocket và kiểm trạng thái nạp sân khấu 3D thật).
- **Trải nghiệm giao diện, WebGL VRAM & công cụ phụ trợ (`BUG-10..11`, `BUG-13..28`):**
  - Sửa cache ảnh `akunmedia://` bằng `ETag` + `304 Not Modified` giúp ảnh xem trước/concept mới cập nhật tức thì mà không cần khởi động lại app.
  - Khắc phục rò rỉ lease/texture WebGL khi chuyển tab nhanh và bọc an toàn `try/finally` lúc chụp Manga Plate 2K.
  - Giữ nguyên nội dung đang gõ dở ở tab Dự án & Điện ảnh khi hàng đợi GPU chạy nền cập nhật trạng thái; bỏ lỗi mở trùng 2 cửa sổ Explorer; đóng sạch handle PDH đo VRAM.
