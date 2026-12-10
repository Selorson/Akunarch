# Ledger — Flycam 3D (Đợt 4)

Mỗi dòng: `F<n> Ruling: <quyết định> — <lý do> — <số đo / cái giá nếu sai>`.

## 2026-12-10 · Claude · Thiết kế + kế hoạch

- **F1** Ruling: chuẩn ống kính chung = tiêu cự mm full-frame 36 mm ngang; `fov_deg` cũ đọc là góc ngang — Blender đọc góc ngang (`lens = 18/tan(fov/2)`) còn `WorldTourViewer` đưa thẳng vào Three.js (góc dọc) nên bản nháp và bản đẹp lệch khung — 50° ngang = 38,6 mm = 29,4° dọc ở 16:9.
- **F2** Ruling: bộ giải đủ nhanh để giải 3 phương án mỗi lượt — đo trên bản đồ 11×11: Eryndor 384 khung 1,8 s, hầm Khu 9 576 khung 0,9 s.

## 2026-12-10 · Claude · Giai đoạn 1 (lõi bộ giải + công thức quay)

- **F3** Ruling: đồ anh tự đặt đọc từ **manifest dự án `open_world`** (`projects.kind='open_world'` → `<folder>/project.akun.json` → `chunks.placements`) **và** bảng cũ `world_chunks`, đều mở `?mode=ro` + `query_only` — kế hoạch chỉ ghi `world_chunks` nhưng "📥 Nạp ô vào dự án" (R40) ghi vật thể vào manifest dự án, bảng `world_chunks` của DB sống đang trống — DB sống hôm nay: 18 dự án `clockwork`, 0 `open_world`, 0 dòng `world_chunks` (test dùng bản chép DB có 1 món mỗi nguồn).
- **F4** Ruling: nhà trong 8 làng vào sổ làm chướng ngại với chiều cao ước 7,5 m (tháp canh 14 m) — `place_villages` chỉ cho mặt bằng + đế, không cho chiều cao mái — sổ thế giới 175 mục, 151 chướng ngại, dựng 0,8 s.
- **F5** Ruling: khoá khung chủ thể bằng **lời giải đóng** (góc ngẩng + góc phương vị từ toạ độ màn hình mong muốn, có roll), không lặp — vòng ôm 360° quanh Tháp Eryndor: chủ thể trong khung 100 %, lệch điểm 1/3 < 3 % bề ngang.
- **F6** Ruling: lúc chuyển điểm nhìn giữa 2 chủ thể khác nhau (hệ số pha 0,15–0,85) điểm nhìn là điểm lơ lửng → giữ trên mặt đất ≥ 3 m (như R11) và **không chấm "bị che"** cho khung đó — chấm thì cú máy dài nào cũng đỏ vì điểm giữa 2 nhà nằm sau đồi.
- **F7** Ruling: mỗi công thức trả tối đa 3 ứng viên (góc bắt đầu / phía lướt / độ cao khác nhau) xếp theo chấm nhanh trên đường gấp khúc; bộ giải thử lần lượt, giữ bản ít vi phạm cứng nhất = "bộ giải tự sửa trước" (thiết kế 8.1) — mỗi lần giải 0,1–0,6 s nên thử 3 vẫn nhanh.
- **F8** Ruling: ghim khớp điểm công thức theo **tiến độ `u`** (phần quãng đường 0..1), thay điểm gần nhất trong nửa khoảng cách 2 điểm, xa hơn thì chèn — đổi tham số làm số điểm bay đổi (vòng 90° → 140°) mà ghim vẫn đúng chỗ; test: ghim giữ nguyên toạ độ, các điểm khác dựng lại.
- **F9** Ruling: dự án lẻ: chướng ngại = **node có lưới riêng** (hộp thẳng trục), node nhóm chỉ là chủ thể (hộp gộp sẽ chặn cả khoảng trống giữa các con); **không chấm "bị che" trong dự án lẻ** (bánh răng che nhau là chuyện thường), chỉ chấm xuyên khối + ra khung; trần gia tốc dự án lẻ = 0,5 × đường chéo mô hình /s² (thế giới giữ 15 m/s² của R9) — Tháp Eryndor bản thật: 1.068 mục, sa bàn cơ khí: 879 chướng ngại, sổ 0,03 s.
- **F10** Ruling: nhịp tốc độ: đường cong vận tốc dạng thang sườn cos (đầu/cuối vận tốc 0, gia tốc liên tục) + nhịp giữ 0,5 s; cú máy dài dùng **"độ chậm" từng điểm** (trong hầm ×3, làm mượt 1 chặng) thay mốc giây cứng — mốc giây cứng + PCHIP vận tốc 0 ở mép cho gia tốc 71 m/s² lúc mở cảnh; sau sửa cú máy dài Eryndor → Xoáy Ốc 24 s: gia tốc ≤ 7,2 m/s², lia ≤ 35°/s.
- **F11** Ruling: tiêu cự + roll lưu **từng khung** (`lens_mm`, `roll_deg`), `fov_deg` giữ là góc ngang của tiêu cự khung đó; `build_world_blend.flycam()` keyframe cả `lens` — kiểm 1 lần `blender -b` chỉ dựng camera (không render): khung 11/21 lens 30,000 mm, roll 5,00°, cảm biến 36 mm.
- **F12** Ruling: số đo giải (bản đồ 11×11, sổ thế giới đủ 151 chướng ngại): `eryndor_test` 384 khung **0,51 s**, `khu9_ham` 576 khung **0,58 s**, mỗi công thức 0,14–0,59 s, 500 hộp giả vẫn < 5 s; 84 test Python xanh (31 cũ + 53 mới) trong 88 s.
- **F13** Ruling (để GĐ5 xử lý): còn lỗi chất lượng đã thấy — cú máy dài Eryndor → Kyoto → Meru bị sườn núi che Meru 1,7 s cuối; chặng phòng thí nghiệm hầm Khu 9 lia 125°/s (quặt vào buồng laser); lướt thấp lên Meru giật 17 m/s² — vòng chấm "anh khó tính" GĐ5 sửa công thức, tối đa 3 vòng mỗi công thức.

## 2026-12-10 · Claude (worker GĐ2) · MCP

- **F14** Ruling: `ui_open_flycam` không tự mở/đóng app (khác `ui_open_project`): nối CDP với `launchIfClosed:false`, hạn 5 s, mỗi lần 1 phiên riêng — yêu cầu "app tắt thì báo lỗi rõ, không treo" — đo thật app tắt: báo lỗi sau 0,075 s; kết nối treo: chặn cứng ~5,5 s.
- **F15** Ruling: trường `recipe` của công cụ MCP là chuỗi tự do (Python kiểm + báo lỗi tiếng Việt kèm danh sách 10 công thức) — khỏi sửa 2 nơi khi thêm công thức — `flycam_solve` trả gọn ~2,7 KB cho 3 phương án (không trả hàng trăm khung), kèm `seconds`.
- **F16** Ruling: số đo đường chat (MCP → Python thật) câu mẫu 7.1 chủ thể `e1a`, 8 s: 3 phương án `skim_rise` / `low_giant` / `symmetric_push`, giải 1,78 s (tổng 1,96 s), 0 vi phạm cứng, 0 khung che, 0 khung xuyên, chủ thể trong khung 100 %; 1 vi phạm mềm (`skim_rise` lia 35,5°/s giây 4,0–4,6) — `npm test` 47 xanh + 1 bỏ qua (test sống cũ cần `AKUNARCH_LIVE=1`).

## 2026-12-10 · Claude · Giai đoạn 3 (app) + worker GĐ4 (FilmForge)

- **F17** Ruling: test giao diện Akunarch chạy bằng `node --test tests/*.test.mjs` (khuôn sẵn có của repo, Node 22 đọc thẳng .ts), không cài vitest — repo không có vitest, luật "không thêm thư viện cho vài dòng" — `npm test` 62/62 xanh (9 test mới cho Flycam).
- **F18** Ruling: sửa test cũ `colab-cloud-ui` so phiên bản dự phòng với `package.json` thay vì chuỗi cứng `'2.3.4'` — test đã đỏ sẵn từ lúc phát hành v2.3.5 (không do Flycam), điều kiện xong đòi toàn bộ test xanh — trước 60/62, sau 62/62.
- **F19** Ruling: ô AI trong app: prompt soạn ở **Python** (`flycam.py prompt`, cùng sổ bối cảnh + thư viện với đường MCP), Rust chỉ gửi cho AI rồi giải; CLI giả trong test là **1 exe nhỏ `rustc` dựng lúc test** (tệp `.cmd` bị trần 8.191 ký tự của cmd.exe, prompt 10.328 ký tự) — test chứng minh hỏi lại đúng 1 lần và sửa bằng lời giữ điểm ghim.
- **F20** Ruling: xuất nháp vẽ thẳng lên canvas chính đổi tạm cỡ 1280×720 (`readPixels` ngay sau `render`), không dùng render target — render target của Three.js r178 bỏ tone mapping + sRGB nên bản nháp sẽ lệch màu khung xem; điểm ảnh RGBA thô gửi nhị phân (`invoke` raw + tiêu đề) thẳng vào ống ffmpeg, không base64 — test Rust: 24/24 khung mỗi luồng qua ffprobe.
- **F21** Ruling: khung Flycam **thay chỗ** khung đang xem (toàn đại lục / sân khấu PBR) chứ không mở cửa sổ thứ hai — app dùng chung 1 canvas WebGL (`acquireStage`), 2 khung cùng lúc sẽ giành canvas.
- **F22** Ruling (worker GĐ4): FilmForge đọc `camera.json` chặt hơn hợp đồng (bắt buộc schema, name, flycam_id, fps, frames, width, height, duration_sec, beauty; tên tệp beauty/depth phải trơn), `source_clip` trỏ thẳng vào beauty.mp4 của bộ (không chép), mục Nền 3D hiện ở cả 2 chế độ dựng — `SegmentControl` có sẵn trường name/kind nên không đổi khuôn dự án cũ — 90 test Rust FilmForge xanh (3 mới), svelte-check 347 tệp 0 lỗi.
- **F23** Ruling: khuôn JSON gửi AI bỏ `$schema`/`$id` — chạy thật Claude CLI từ chối khuôn có `$schema` ("no schema with key or ref") — có test chặn tái phát.
- **F24** Ruling (CHỜ ANH): Claude CLI trên máy chưa đăng nhập ("OAuth session expired") → hàng "Claude trong app" của GĐ5 chưa chạy được; anh gõ `claude auth login` rồi em chạy lại. `agy` đã đăng nhập: câu mẫu 7.1 qua app với agy 35,1 s, 3 công thức khác nhau, đúng 192 khung, 0 xuyên, 0 che, chân trời 0°, chủ thể trong khung 100 %.
- **F25** Ruling: thêm ràng buộc "cả khối lọt khung cine 2,39:1" (`fit_dist`) cho các công thức quay toàn khối + ứng viên nâng góc ngẩng cho vòng ôm — ảnh lưới sa bàn cơ khí cũ cắt mất đỉnh tháp (máy 44 m, cần ~106 m với tháp 33 m, ống 35 mm).
- **F26** Ruling: gò nâng rộng theo độ cao phải nâng — đường thô qua tượng anh đặt: gia tốc 95 → 8,4 m/s², vẫn 0 khung xuyên (qua đỉnh tượng 56,7 m = 51,7 + 5).
- **F27** Ruling: dự án FilmForge thử dùng khổ 864×480 (FilmForge đòi chia hết 32, 720 không đạt); clip nháp 1280×720 vẫn gắn được (tự co) — test máy thật `real_akunarch_export_lists_and_attaches` xanh.
- **F28** Ruling: sân khấu dự án lẻ thêm RoomEnvironment (PBR tối đen nếu thiếu); khung Flycam dự án lẻ phủ rộng vùng làm việc.
- **F29** Số đo bản debug cách ly: 7.2 kéo ghim giải lại 1,6 s, điểm khác giữ nguyên; 7.3 bản thật + sa bàn cơ khí vòng ôm/dolly 20→44 mm 0 lỗi, clip idle/assemble theo thanh tua; 7.5 xuất nháp 8 s mất 15 s, 192/192 + 192/192 khung; 7.6 khung app ↔ Blender khung 97: lệch 0,000 m, 0,000°, góc ngang trùng (cả roll 20,24°).
