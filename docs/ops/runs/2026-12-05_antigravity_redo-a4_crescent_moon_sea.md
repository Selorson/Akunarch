# Báo cáo triển khai `/lam-lai-cong-trinh a4_crescent_moon_sea` — House A4: Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới (`crescent-ward-altar`, Bản Thật)

- **Ngày:** `2026-12-05`
- **Agent:** `Antigravity`
- **Dự án:** `crescent-ward-altar` (`E:\Akunarch\projects\crescent-ward-altar\`)
- **Ảnh gốc Ground Truth:** [`concept_house_a4_crescent_moon_sea_real_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_a4_crescent_moon_sea_real_hero.jpg) (`1376 × 768`)
- **Sổ cái & Thiết kế:** [`design.md`](file:///E:/Akunarch/docs/redo/a4_crescent_moon_sea/design.md) · [`ledger.md`](file:///E:/Akunarch/docs/redo/a4_crescent_moon_sea/ledger.md)

---

## 1. Các hạng mục đã thực thi

1. **Giải phối cảnh camera & kiểm kê 14 hạng mục (`camfit.py` + `design.md`):**
   - Giải camera từ 16 mốc đối xứng trên ảnh gốc `1376 × 768` đạt `RMS = 5,22 px` (`az = -91,85°`, `el = +36,35°`, `D = 176,30 m`, `lens = 97,03 mm`).
   - Khóa tâm Đài Phong Ấn đồng tâm tuyệt đối tại `(0, 0)` theo 8 hướng bội số `45°` và tâm vòng cung Vịnh Bán Nguyệt tại `(-1,66; +1,80) m` (`R_WATER_CUT = 20,50 m`).

2. **Chuẩn hóa mảnh điêu khắc `TRELLIS` Bia Đá Trăng Khuyết (`parts\a4r_crescent_stele.glb`):**
   - Nguồn: `comfy\trellis_bia_trang_nguyet_agy_3d_ComfyUI_00002.glb` (`699.884` tam giác) → chuẩn hóa còn `38.150` tam giác (`3,28 MB`).
   - Thẳng đứng `lean_deg = 0,476° < 1,5°`, tâm đế `base_center_xy = [0,0; 0,0]`, kín khít `open_edges = 0`, `non_manifold_edges = 0`, mặt trước hướng Tây Nam (`-135°`, `dot = 1,0000`), mặt lưng đồng bộ chất đá cổ xám rêu (`back_lum_after = 0,2875`), lộ trọn 100% chân chạm trổ trên bệ đá Đông Bắc.

3. **Vách đá vòng cung lưỡi liềm xói mòn bazan 360°, hang đá, 4 thác nước, mặt cắt kính nước & thuyền mui gỗ:**
   - Hai cánh vách đá lưỡi liềm vuốt nhọn hai đầu đúc đặc tới đáy (`non_manifold_edges = 0`, `> 120` khối ghềnh đá bazan/đá phiến phân tầng rêu phong 360°, `0` tường trụ trơn hay gạch xây phẳng).
   - Cổng vòm hang đá tối khoét sâu vào vách trái + 4 dòng thác trắng đổ từ máng suối đá rêu với bọt chân thác bất đối xứng mềm sát mặt nước (`0` đĩa tròn trứng ốp) + 14 cây thông lá kim xanh rừng nhiều tầng nón tán.
   - Mặt cắt kính nước vòng cung phía trước tròn mượt `0,0 mm` răng cưa (`Transmission Weight = 0,89`, `Alpha = 0,30`) nhìn xuyên rõ 11 cụm tảng đá ngầm rêu xanh và đáy cát vàng; thuyền đò cổ mui đan mây đậu thoáng trên mặt nước trước chân bậc thang (`min_clearance >= 1,20 m`, `0` va chạm).

4. **Đài Phong Ấn đồng tâm, 4 Sừng Đá Cong hướng tâm & mạng lối đi liên thông 100% (`v2` theo phản hồi tác giả):**
   - Vành đai hành lang cột âm đá rêu `Ring 1` khuyết mở đúng hai bên + thềm tròn giật cấp `T3 ⊂ T2 ⊂ T1` đúc đặc 360° có phào gờ đá rêu uốn tròn liền mạch & con-sơn đá cổ + Hồ Xoáy Nước Bát Giác 3D sâu `3,31 m` chiếu phẳng `XY` bọt tơ mịn tự nhiên (0 sọc trắng cứng).
   - **Cả 4 hướng chính (`N, S, W, E`) đều là Sừng Đá Cong Khắc Cổ Tự uốn hướng tâm vào Hồ Xoáy** đối xứng quay bậc 4 `0,000 mm` (`248` cổ tự phát sáng ngọc lục bảo); đã xóa sạch mố cầu thừa Đông Nam và cầu thang thừa phía sau Bia Đá, đúc bệ đá cổ 2 tầng rộng `7,76 m × 4,30 m` ôm khít 360° chân Bia Trăng (`0,0 mm` khe hở đáy, giữ lộ trọn phù điêu mặt trước); 3 thang hướng tâm + 1 thang bến + 1 cầu vòm hang đá có đủ 4 trụ vuông khóa đầu/cuối má thang và lan can cao `0,90 m`, `walk_graph` 10 nút liên thông 100%, `31/31` cặp `BVHTree.overlap == 0`.

5. **Đóng gói chính thức bản `v3` vào `akunarch.exe`:**
   - Chạy `assemble_glb` chính thức qua `GpuJobQueue` (`job #634` + preview `#635`, `VRAM peak = 1.579 MB`), xuất [`crescent-ward-altar.glb`](file:///E:/Akunarch/projects/crescent-ward-altar/clockwork/crescent-ward-altar.glb) (**`130.986` tam giác duy nhất / `136.662` tam giác instanced** `<= 600.000`), đạt `6/6` bài test bản thật (`test_crescent_ward_altar_real.py`) và bảo toàn `14/14` bài test cơ khí (`test_crescent_ward_altar_mechanism*.py`).
   - Tải lại `akunarch.exe`, tắt lưới `⊞ Thước`, chụp cận cảnh góc hậu Bia Đá [`CLOSEUP_final_rear_stele.png`](file:///E:/Akunarch/docs/redo/a4_crescent_moon_sea/screenshots/CLOSEUP_final_rear_stele.png) và đủ 4 góc `QA4_final_{0,90,180,270}.png` khác mã băm SHA-256 (`fce95774...`, `0712ca08...`, `5d65b2f0...`, `9b800e3a...` → [`QA4_final_sheet.png`](file:///E:/Akunarch/docs/redo/a4_crescent_moon_sea/screenshots/QA4_final_sheet.png)).
   - Tuân thủ tuyệt đối ranh giới: bản `.glb` Draco, **không chạy KTX2**, **không đẩy Selorson**, **không commit git**, **không xóa file cũ**.
