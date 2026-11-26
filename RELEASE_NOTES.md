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
