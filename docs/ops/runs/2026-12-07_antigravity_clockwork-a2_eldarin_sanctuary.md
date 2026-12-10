# Run Log — 2026-12-08 — Antigravity — A2 `eldarin-sanctuary-village` Bản Cơ Khí Chuyển Động `r10/final` (Nhà H4 Xoay Thẳng Ngay Ngắn, Kết Nối Cụm 3 Bánh Răng Hốc Thác Trái Sát Vách Đá, Cầu Thang Bánh Răng Truyền Động Kép Trên 12 Trục Đứng Đồng Đều & Dây Bện Cây Cổ Thụ Màu Xanh Lam Sáng Rõ)

## 1. Mục Tiêu & Phạm Vi
- Hoàn tất 4 nâng cấp cơ khí & thẩm mỹ từ 3 ảnh chụp trực tiếp trên `akunarch.exe` của tác giả:
  1. **Căn chỉnh ngôi nhà bên trên (`CW_house_H4`) thẳng vuông vức ngay ngắn trên Bàn xoay Đông:** Đưa góc xoay về `rz_deg = 0,0°` (song song tuyệt đối với lưới trục, cầu vòm và thác nước) tại tọa độ `(11,40; 9,65)`, nằm gọn `100%` bên trong vòng ốc vít chu vi của bàn xoay Đông và cách thoáng bờ sông thượng nguồn.
  2. **Đưa cụm bánh răng bên trái Thác Dưới về sát hốc vách đá dưới cầu đúng vị trí ảnh gốc & kết nối truyền động hoàn chỉnh:** Mở vách thép `gorge_left_wall_poly` sát sau lưng thác, bổ sung bánh dẫn `g_gorge_left_drive` (`20` răng, `m = 68 mm`) ăn khớp răng-vào-rãnh chính xác với `g_gorge_left_main` (`30` răng) và `g_gorge_left_pinion` (`20` răng, khoảng cách tâm `D = 1,7000 m`, tốc độ răng `20×3 = 30×2 = 60` răng/chu kỳ), gắn đầy đủ ổ trục mặt bích vào vách đá, khung cầu chữ V chống xuống sàn và trục hộp số góc nối trực tiếp sang gối trục trái của guồng thác nước `g_roller_0`.
  3. **Nâng cấp cầu thang chữ S thành hệ truyền động bánh răng kép trên `12` trục đứng đồng đều (bỏ hẳn thanh dầm cầu chéo màu tối dưới gầm):**
     - Xóa sạch `100%` thanh dầm chéo màu tối dưới gầm cầu thang; dựng `12` trục thép sáng đứng thẳng `90°` đồng bộ đường kính `Ø 250 mm` trên `12` đế mặt bích đồng – thép giống hệt nhau.
     - Chia khoảng cách tâm dọc đường cong chữ S đều tăm tắp `D = 1,3440 m = R_32 + R_16` (`module = 56 mm`); dưới mỗi bánh răng mặt bậc lớn `g_stair_i` (`32` răng) lắp đồng trục một bánh răng nhỏ `g_stair_sub_i` (`16` răng) ăn khớp truyền động chính xác với bánh lớn `g_stair_{i-1}` của bậc dưới (`32 × 1 = 16 × 2 = 32` răng/chu kỳ, hai bánh ăn khớp ngoài luôn quay ngược chiều, hai bánh trên cùng một trục đứng luôn quay cùng chiều).
  4. **Nâng màu các sợi dây xanh bện trên Đại Cổ Thụ sang xanh lam ngọc bích ánh kim sáng rõ (`Anodized Sapphire-Cerulean Blue`):** Giảm `metallic` xuống `0,42` và nâng sắc xanh tuyến tính lên `[0,032; 0,245; 0,500] .. [0,140; 0,560; 0,860]` kèm ánh xanh dịu để lên đúng màu xanh nổi bật trên WebGL `akunarch.exe`, không còn bị tối đen.
- **Bảo toàn tuyệt đối `100%` Bản thật (`eldarin-sanctuary-village.glb`, `19,96 MB`, `sha256 = 8737b1e579329799`)**: toàn bộ job render xem trước (`#1516..#1526`) truyền `slug = null`; chưa chạy `KTX2` và giữ nguyên file nháp chờ tác giả nhắn `OK`.

## 2. Kết Quả Đóng Gói Chính Thức & Kiểm Định (`58 / 58` Xanh `100%`)
- Job `GpuJobQueue` **`#1521`** (`assemble_mechanism_glb`, VRAM peak `3.118 MB`) → [`eldarin-sanctuary-village_mechanism.glb`](file:///E:/Akunarch/projects/eldarin-sanctuary-village/clockwork/eldarin-sanctuary-village_mechanism.glb):
  + Dung lượng: **`7,64 MB`** (`JPEG + Draco`), **`752.762` tam giác `<= 900.000`**, `sha256 = 0b7eb5b3cdecf45f`.
  + Cơ cấu chuyển động: **`99` bánh răng `2-manifold` + `6` trục xoay thượng tầng + `14` trục lụa thác nước chảy dọc + `5` dao động tuần hoàn = `124` cụm chuyển động mượt** trong clip duy nhất `idle` (`8,0 s @ 24 fps`, `0,000° / 0,000 mm` sai số nối vòng).
  + Hình học `.qa.json`: `11/11` khối đặc `2-manifold` (`open_edges == 0`), `gear_wall_overlaps == []`, `house_count == 2`, `portal_lantern_faces == 0`.
- Bộ test tự động (**`58 / 58` OK**):
  + `test_eldarin_sanctuary_village_real.py`: **`22 / 22` OK** (`sha256 = 8737b1e579329799` nguyên vẹn `100%`)
  + `test_eldarin_sanctuary_village_mechanism.py`: **`8 / 8` OK** (thêm bài test `test_compound_staircase_and_gorge_gear_meshing_kinematics` khóa chặt khoảng cách tâm ăn khớp `< 1 mm`, tỷ số răng và chiều quay cho cả 11 bậc cầu thang kép lẫn cụm 3 bánh răng hốc thác trái)
  + `test_eldarin_sanctuary_village_mechanism_glb.py`: **`7 / 7` OK** (khóa góc xoay `CW_house_H4` thẳng `0° <= 0,5°`, kiểm đủ `CW_g_stair_sub_1..11` và `CW_g_gorge_left_drive`)
  + `test_mechanism.py`: **`21 / 21` OK**

## 3. Bộ Ảnh Đối Chiếu `1:1`, Cận Cảnh & Nghiệm Thu Sân Khấu WebGL
- **5 Tầm nhìn Cycles (`jobs #1522..#1526`, `slug = null`):**
  + Nhìn thẳng từ đỉnh `90°` kiểm chứng nhà `H4` thẳng vuông vức: [`OVERHEAD_mech_final.png`](file:///E:/Akunarch/docs/redo/a2_eldarin_sanctuary/screenshots/OVERHEAD_mech_final.png)
  + Cận cảnh hệ `12` trục đứng cầu thang bánh răng kép (`0` dầm chéo) & cụm `3` bánh răng hốc thác trái kết nối guồng nước: [`CLOSEUP_mech_final_village_falls.png`](file:///E:/Akunarch/docs/redo/a2_eldarin_sanctuary/screenshots/CLOSEUP_mech_final_village_falls.png) · [`SIDE_PROFILE_mech_final.png`](file:///E:/Akunarch/docs/redo/a2_eldarin_sanctuary/screenshots/SIDE_PROFILE_mech_final.png) · [`ZOOM_mech_final_right_bridge_falls_wheels.png`](file:///E:/Akunarch/docs/redo/a2_eldarin_sanctuary/screenshots/ZOOM_mech_final_right_bridge_falls_wheels.png)
  + Cận cảnh sợi dây xanh lam sáng rõ trên Đại Cổ Thụ & đối chiếu tổng thể: [`CLOSEUP_mech_final_tree_portal.png`](file:///E:/Akunarch/docs/redo/a2_eldarin_sanctuary/screenshots/CLOSEUP_mech_final_tree_portal.png) · [`CMP_mech_final.png`](file:///E:/Akunarch/docs/redo/a2_eldarin_sanctuary/screenshots/CMP_mech_final.png)
- **Sân khấu WebGL sống trên `akunarch.exe` (`▲ 752.8k tris · 124 cụm`, đóng ngăn kéo `.glb`, tắt `⊞ Thước`):**
  + [`QA4_mech_final_sheet.png`](file:///E:/Akunarch/docs/redo/a2_eldarin_sanctuary/screenshots/QA4_mech_final_sheet.png): `4` mã SHA-256 độc lập (`0°: ce05eaa5c679409d`, `90°: 79d33775e4b1bbd1`, `180°: a5773729c724fb3e`, `270°: 0592f14e63420b3a`).
  + [`MOTION_idle_proof.png`](file:///E:/Akunarch/docs/redo/a2_eldarin_sanctuary/screenshots/MOTION_idle_proof.png): `3` mốc `t = 0,0s / 1,3s / 3,3s` (`7836ce6cd3ab4087`, `04ec6e2b7a0d1f67`, `3492f3ac089ec2c8`), **`changed_px = 10.471`**, `max_delta = 226,00`.
