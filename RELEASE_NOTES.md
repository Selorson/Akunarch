## Akunarch v2.3.5 — Trạm Mây Colab & Toàn đại lục Akunalia (2026-12-10)

- **Trạm Mây Colab ngay trong app:** đúc mảnh 3D TRELLIS và nén KTX2 trên máy Colab qua Làn Remote riêng, không chặn GPU máy nhà; xem xoay 4 góc rồi mới gắn vào công trình; có nút báo đã cho phép Google Drive; tự trả máy khi xong.
- **🌍 Toàn đại lục (Xưởng Thế Giới Mở):** xem cả đại lục Akunalia 76 ô cùng lúc, **🎥 Bay tham quan** theo đường bay Flycam (tua được), nút đến từng công trình; nhà ở gần mới nạp mô hình, đi xa tự nhả để máy nhẹ.
- **📥 Nạp ô vào dự án:** đưa 76 ô đại lục vào danh sách Thế giới mở để điêu khắc, đặt thêm vật thể; nạp lại vẫn giữ đồ anh tự đặt.
- **Biểu tượng Taskbar Windows 11 ổn định;** cập nhật app chờ cả hàng đợi mây rảnh mới cài.

---

## Akunarch v2.3.4 — Bản vá tổng rà soát xuyên tầng & tối ưu đồng bộ (2026-11-29)

- **Chống ghi đè & đồng bộ trạng thái xuyên tầng:**
  - Bổ sung cơ chế cập nhật từng phần cấu hình dự án (`projects_patch`), giữ nguyên kết quả kết xuất nền (ảnh xem trước, Gaussian Splat, video, bối cảnh Manga 2K) khi người dùng đang biên tập song song trên các phân xưởng.
  - Tự động làm mới dự án ngay khi hàng đợi GPU hoàn tất tác vụ và khóa chọn đúng công trình đang mở khi có phản hồi chậm.
- **Sân khấu Thế Giới Mở, Visual Novel 3D & Điện Ảnh:**
  - Chuẩn hóa độ dời dọc khi đặt công trình `.glb` lên mặt đất 256m×256m khớp 1:1 với Thế giới mở Selorson; lót sẵn màu địa hình tự nhiên khi máy trạm chưa cài thư viện vật liệu ngoài.
  - Gắn ảnh nền riêng cho từng cảnh Visual Novel, tự động điều phối nhạc nền/giọng đọc khi chuyển cảnh, bảo toàn tệp giọng đọc đúc song song và chuẩn hóa sạch đường dẫn tương đối trong gói `.zip`.
  - Đồng bộ công thức tiêu cự dọc, hoạt ảnh bung cơ khí theo từng keyframe và luồng phụ đề nhúng trong dây chuyền dựng phim.
- **Cập nhật tự động & Vận hành đa máy trạm:**
  - Nâng cấp trình cập nhật trong ứng dụng: hỗ trợ hủy tải gói cài đặt giữa chừng, tự chặn cài đặt khi hàng đợi GPU đang bận và làm sạch thông báo trạng thái mạng.
  - Tăng tương thích trên máy đa card đồ họa (iGPU + GPU rời), tệp âm thanh WAV 32-bit float và tự thu dọn thư mục tạm sau mỗi tiến trình kết xuất.

---

## Akunarch v2.3.3 — Nâng cấp dựng phim, điều phối VRAM & đóng gói thế giới mở (2026-11-28)

- **Điện ảnh & Xử lý hậu kỳ:**
  - Tự động ưu tiên tệp video kết xuất chính khi chạy dây chuyền hậu kỳ mở rộng, đồng thời bảo toàn nguyên vẹn bản kết xuất gốc nếu bước mở rộng bị dừng giữa chừng.
- **Điều phối hàng đợi GPU 16 GB:**
  - Tự động thu hồi bộ nhớ đệm của máy chủ tạo sinh nội bộ sau mỗi tác vụ và tạm hoãn xếp hàng khi VRAM trống dưới ngưỡng an toàn 4 GB.
- **Đóng gói Ô Thế Giới Mở & Visual Novel:**
  - Chuẩn hóa đường dẫn tài nguyên tương đối bên trong gói `.zip`, khử trùng mô hình `.glb` dùng lại và ghi luồng trực tiếp giúp giảm tiêu thụ RAM.

---

## Akunarch v2.3.2 — Bản vá ổn định toàn diện sân khấu 3D & tài nguyên PBR (2026-11-26)

- **Toàn vẹn dữ liệu & tài nguyên 3D:**
  - Nhận diện tự động mô hình `.glb` chuẩn PBR mới xuất, lưu lịch sử bản gốc và chặn đẩy nhầm định dạng nén riêng của máy bàn sang gói Web/Di động.
  - Ghi nguyên tử cấu hình dự án và khóa đồng bộ theo từng công trình, bảo vệ an toàn dữ liệu khi sửa nhanh liên tiếp.
- **Hàng đợi GPU & Quản lý tiến trình:**
  - Hỗ trợ dừng tức thì tác vụ đang chạy kèm thu hồi sạch toàn bộ tiến trình con và thư mục tạm.
- **Giao diện & Sân khấu WebGL2:**
  - Cập nhật tức thì ảnh xem trước sau khi kết xuất, giải phóng sạch bộ nhớ WebGL khi chuyển phân xưởng và giữ nguyên nội dung đang biên tập khi có tác vụ nền hoàn tất.
