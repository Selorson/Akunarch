# Nhật ký chạy phiên — Bản Siêu Cơ Khí Chuyển Động A4 Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới (`crescent-ward-altar`, Chế độ C `horological_idle` — Bản `v4`)

- **Ngày:** `2026-12-07`
- **Agent:** `Antigravity`
- **Chế độ:** `/lam-lai-cong-trinh a4_crescent_moon_sea` — **Chế độ C theo chuẩn mới trong `SKILL.md` & `KINH_NGHIEM.md §18`, hoàn tất 4 hạng mục tinh chỉnh `v4` của tác giả** (Thang cuốn cơ khí vòm cao `0` giao cắt bánh răng, bỏ cầu phụ số 2 Đông Nam, chuyển cả 4 trụ thành 4 Sừng Mũi Khoan Xoắn Đôi Cong Hướng Tâm đối xứng bậc 4 tuyệt đối, và chỉnh vách giáp lưỡi liềm theo đúng tỷ lệ đầm chắc hài hòa của Bản thật; bảo toàn tuyệt đối 100% Bản thật `crescent-ward-altar.glb` và `crescent-ward-altar_preview_1080p.png`).

## 1. Các Quyết Định Kỹ Thuật (`Rulings CW-A4-01 .. CW-A4-07`)

1. **`Ruling CW-A4-01` (Giải Camera Riêng Cho Ảnh Cơ Khí `RMS = 4,56 px <= 6,0 px` & Khóa Bảo Vệ Bản Thật `slug = null`):**
   - Kẻ lưới toạ độ `concept_mech_grid.png` (`1376 × 768`) + 4 khung zoom `c1..c4` và giải bình phương tối tiểu từ 16 điểm mốc (`camfit_mech.py`, `RMS = 4,56 px`) xuất riêng `crescent-ward-altar_mechanism.camera.json`.
   - Mọi job phụ `render_preview_card` (`jobs #1298–#1372`) đều truyền **`slug = null`** để bảo toàn nguyên vẹn `clockwork.glb_path` và `preview_render_path` của Bản thật.
2. **`Ruling CW-A4-02` (Đài Phong Ấn 4 Tầng Kết Giới & 4 Vành Bánh Răng Hành Tinh Phân Tầng Không Va Chạm — `142` Node Chuyển Động `0` Giật):**
   - Clip `idle` (`8,0 s @ 24 fps = 192` khung, nội suy `LINEAR`, sai số nối vòng `0,000° / 0,000 mm`) vận hành đồng bộ **`35` bánh răng `2-manifold`**, **`48` cơ cấu quay/dao động** và **`59` bậc thang cuốn băng chuyền** (`142` node chuyển động tổng cộng).
   - `4` tầng Đài Phong Ấn (`CW_altar_tier_0..3`) & `4` vành bánh răng hành tinh đồng vàng lớn (`CW_g_plan_ring_0..3`, `144..324` răng) xếp ở 8 tầng cao độ độc lập không chạm nhau và chừa Vành Hào Tĩnh `r = 9,40..10,10 m` cho hệ trụ đỡ tĩnh xuyên suốt.
3. **`Ruling CW-A4-03` (Hộp Bệ Hành Lang Cột Đồng & Mặt Hồ Bán Nguyệt Sóng Đồng/Kính Trượt Mượt):**
   - Hộp bệ `CW_chassis_body` (`2-manifold` kín 100%, `gear_wall_overlaps == []`) đỡ 8 cột trụ đồng bánh răng đế `CW_g_pil_*` và 4 khoang máy cặp bánh răng kép `CW_g_bay_*_top/bot`, mở cửa sổ kính nước ngọc tiền cảnh nhìn xuyên dàn `10` bánh răng lòng hồ & hệ đòn thép xanh `CW_underwater_linkage`, kèm `3` dải sóng lưỡi liềm `CW_wave_band_0..2` và Thuyền Đình Đồng 2 tầng mái đao quay đôi guồng chèo.
4. **`Ruling CW-A4-04` (Điểm 1 — 4 Tuyến Thang Cuốn Cơ Khí Vòm Cao `0` Giao Cắt Bánh Răng):**
   - Thay thế toàn bộ cầu thang thấp bằng `3` Cầu Thang Cuốn Cơ Khí Vòm Cao hướng tâm (`CW_escalator_radial_sw/nw/se`, `z = 3,40 → 5,06 m`, độ vồng `+0,72 m`) + Thang Cuốn Bến Thuyền (`CW_escalator_dock_sw`, `z = 0,78 → 3,40 m`), gắn `4` bánh răng truyền động hông `CW_g_esc_drv_*` và `59` bậc thang cuốn rãnh đồng–thép `CW_esc_*_tread_*` trôi đi lên liên tục theo chu trình băng chuyền khép kín (`0,000 mm` seam), đạt **`escalator_gear_overlaps == []`** (`0` giao cắt với mọi bánh răng và tầng xoay!).
5. **`Ruling CW-A4-05` (Điểm 2 — Xóa Cầu Phụ Số 2 Đông Nam):**
   - Gỡ bỏ hoàn toàn `CW_bridge_armor_se` tại `-45°` và khép liền mạch lan can ngoài Vành Hành Lang `Ring 1` đúng như Bản thật (chỉ giữ Cầu Vòm Hang Tây Bắc `CW_bridge_cave_nw` tại `+135°`).
6. **`Ruling CW-A4-06` (Điểm 3 — Cả 4 Trụ Đều Là Sừng Mũi Khoan Xoắn Đôi Cong Hướng Tâm Đối Xứng Bậc 4):**
   - Xóa bỏ 2 trụ thẳng Bắc/Nam và các trục thẳng phụ; cả `4` hướng `N (+90°), S (-90°), W (180°), E (0°)` đều uốn cong hướng tâm theo đúng quỹ đạo Sừng Bản Thật (`r_base = 5,68 m → r_tip = 3,96 m, z_tip = 11,72 m`, **`horns_4fold_err_m = 0,000 m`**), mỗi sừng gồm `5` đốt mũi khoan xoắn đôi `52` lát cắt dọc mịn sắc khảm mạch ngọc lục bảo (`CW_horn_{N,S,W,E}_sec_{0..4}`, `open_horn_sections == []`) tự xoay ngược chiều nhau quanh tiếp tuyến đường cong!
7. **`Ruling CW-A4-07` (Điểm 4 — Vách Giáp Lưỡi Liềm Theo Đúng Tỷ Lệ Hài Hòa Bản Thật):**
   - Hạ chân 2 cánh vách giáp lưỡi liềm (`CW_crescent_armor_main` & `CW_crescent_armor_right`) bám vững 100% trên mặt thềm bệ `z = +0,59 m`, bỏ hai mũi giáo bay lơ lửng nhọn hoắt, bám sát đường sống `cliff_*_profile` của Bản thật (`armor_max_z = 9,472 m <= 10,2 m`, `armor_max_r_bay = 22,069 m <= 22,8 m`).

## 2. Kết Quả Đóng Gói, Kiểm Thử Tự Động & Nghiệm Thu `akunarch.exe`

- **Đóng gói chính thức qua `GpuJobQueue` (`job #1373`, JPEG+Draco, không chạy KTX2):** `E:\Akunarch\projects\crescent-ward-altar\clockwork\crescent-ward-altar_mechanism.glb` (**`452.424` tam giác** `<= 900.000`, **`8,85 MB`**, `VRAM peak = 1.806 MB`, `35` bánh răng `2-manifold`, `142` node chuyển động mượt trong clip `idle`).
- **Bảo toàn Bản thật 100%:** `clockwork.glb_path` (`crescent-ward-altar.glb`) và `preview_render_path` (`crescent-ward-altar_preview_1080p.png`) giữ nguyên vẹn 100% trong `project.akun.json`.
- **Bộ kiểm thử tự động (`39/39` xanh 100%):**
  - `test_crescent_ward_altar_real.py`: **`6/6` OK**
  - `test_crescent_ward_altar_mechanism.py`: **`6/6` OK**
  - `test_crescent_ward_altar_mechanism_glb.py`: **`6/6` OK** (`9/9` khối đặc + `20/20` đốt sừng mũi khoan cong + `35/35` bánh răng đạt `open_edges = 0, non_manifold_edges = 0`; `gear_wall_overlaps == []`; `escalator_gear_overlaps == []`; `horns_4fold_err_m = 0,000 m`)
  - `test_mechanism.py`: **`21/21` OK**
- **Nghiệm thu trực tiếp trên sân khấu `akunarch.exe` (`variant: 'mechanism'`, tắt `⊞ Thước`, đóng ngăn kéo `.glb`):**
  - Đủ 3 tầm nhìn kiểm chứng: `CMP_mech_final.png`, `OVL_mech_final.png`, `OVERHEAD_mech_final.png`, `CLOSEUP_mech_final_altar_augers.png`, `CLOSEUP_mech_final_chassis_lake.png` và 4 ảnh `ZOOM_mech_final_*.png`.
  - 4 góc xoay `QA4_mech_final_{0,90,180,270}.png` & `QA4_mech_final_sheet.png` (4 mã băm SHA-256 khác nhau: `5efc636ccd11ad7d`, `e03482d03cff8937`, `182ad0234438f56b`, `7e60ba95faecfc30`).
  - Bằng chứng chuyển động `MOTION_idle_proof.png` tại `t = 0,0 s`, `1,3 s`, `3,1 s` (3 mã băm SHA-256 khác nhau: `6f2d815964731bb7`, `c18518721c8481fb`, `48a6878dcca33db1`; **`changed_px = 18.347`**, `max_delta = 352,91`).
- **Trạng thái:** Chờ anh xem duyệt bản `v4` trên sân khấu `akunarch.exe` & nhắn `OK` để dọn sạch nháp `scratch\redo\a4_crescent_moon_sea\` (chưa chạy `KTX2` theo quy tắc).
