## Akunarch v2.3.8 — Sửa nhỏ Phòng giọng (2026-12-12)

- **🎙 Giọng OmniVoice có thời lượng:** giọng lồng xong nhập Kho cảnh kèm số giây (trước đây để trống), FilmForge và bảng Kho cảnh đọc được ngay.
- Đã chạy thử trọn đường VN + phim bằng dữ liệu giả: lồng giọng → đẩy Nháp Selorson → chơi tới kết; ghép tập phim → xuất 1080p → đẩy Beta.

---

## Akunarch v2.3.7 — Kho cảnh, Trường quay Visual Novel & Phòng giọng (2026-12-11)

- **📚 Kho cảnh (tab 08, F9):** một kho chung cho ảnh, clip, giọng, nhạc và mô hình 3D dùng cho cả VN lẫn phim bộ; lọc theo loại, chương, nhân vật, trạng thái; 3 trạng thái Nháp / Đã duyệt / Đã khóa 🔒. AI không sửa được mục đã khóa, sửa mục đã duyệt thì mục tự về Nháp, không bao giờ tự đổi trạng thái. Xóa mục là dời vào thùng rác theo ngày, không mất hẳn. Nút "Nhập hộp thư" nhận clip FilmForge gửi về.
- **🎮 Trường quay VN v2:** cây Bộ → Tuyến → Tập, sơ đồ nhánh, thẻ câu thoại có trạng thái, bảng mốc canon; kiểm tuyến bắt mốc thiếu, nhánh vòng, tệp mất, giọng lỗi thời; sân khấu 3D có hologram theo màu nhân vật, nhân vật chưa có mô hình hiện ô "chưa có mô hình" thay vì hình giả; xem thử chơi ngay trong app. Tập VN định dạng cũ tự nâng lên v2 (sao lưu bản cũ cạnh bên).
- **🎙 Phòng giọng OmniVoice:** hồ sơ giọng 7 nhân vật (giọng mẫu, tốc độ, seed), chốt hồ sơ rồi mới lồng; nút Lồng câu này / Lồng cả tập / Làm lại giọng / Duyệt giọng; chạy qua hàng GPU, nhường card khi ComfyUI riêng bật.
- **↑ Đẩy Nháp Selorson:** đóng gói tập VN (ảnh webp, mô hình meshopt, clip phát theo cảnh) và đẩy sang Selorson Beta, luôn ở trạng thái Nháp.
- **Claude điều khiển được hết qua MCP:** `scene_*`, `vn_*` (9 tool), `voice_profiles_get`, `voice_enqueue_lines`, `vn_push_draft`; luật khóa áp cho AI y như trong app.

---

## Akunarch v2.3.6 — Flycam 3D: camera tự bay quay điện ảnh (2026-12-10)

- **🎬 Flycam trong app:** tả cảnh bay bằng lời (vd "lướt mặt hồ rồi ngước lên đỉnh tháp, 8 giây"), AI dựng 3 phương án theo 10 công thức quay của các đạo diễn lừng danh (hé lộ đại cảnh, vòng ôm, dolly zoom, cú máy dài chui hầm Khu 9…); xem qua khung cine 2,39:1 + lưới 1/3, vạch đỏ chỉ chỗ phạm luật quay kèm lời giải thích.
- **Dùng cho cả thế giới mở lẫn từng công trình và sa bàn cơ khí** (clip lắp ráp chạy theo thanh tua); kéo chấm trên bản đồ nhỏ thành điểm ghim, gõ sửa bằng lời mà điểm ghim vẫn giữ; đổi số giây cho khớp câu thoại.
- **Máy tự bay an toàn và êm:** không xuyên nhà/đất/đồ anh tự đặt, không để đồi che chủ thể, tự hãm tốc để không giật; quá ngắn so với quãng đường thì gợi ý số giây nên dùng.
- **🎞 Xuất nháp sang FilmForge:** clip màu + clip độ sâu 1280×720 gửi thẳng vào dự án FilmForge làm nền 3D.
- **Claude trong khung chat** điều khiển được Flycam (MCP `flycam_scene`, `flycam_recipes`, `flycam_solve`, `ui_open_flycam`).
- Gồm luôn bản v2.3.5 chưa phát hành: **Trạm Mây Colab ngay trong app** (đúc TRELLIS, nén KTX2 trên Colab) và **🌍 Toàn đại lục Akunalia** (bay tham quan 76 ô, nạp ô vào dự án).

---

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
