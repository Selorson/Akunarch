# Báo cáo đợt chạy — `2026-12-08` · `Antigravity` · Bản Cơ Khí Chuyển Động `e4a_kalyan_forge` (`singularity-ganges-kalyan`, Chế độ C `horological_idle`)

## 1. Mục tiêu & Phạm vi khóa cứng
- Dựng mới **BẢN CƠ KHÍ (`Chế độ C — horological_idle`)** cho dự án `singularity-ganges-kalyan` (*Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona*) bám sát bố cục & tinh thần [`concept_house_e4a_kalyan_forge_clockwork_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_e4a_kalyan_forge_clockwork_hero.jpg) (`1376 × 768`).
- Kế thừa trọn vẹn tinh hoa **Bản thật** (nhà xưởng nối liền 1 khối chữ L + ổ rơm ngủ góc Tây-Bắc, cửa lò Wootz quay sang trái hướng đe rèn `dot >= 0,90`, khối đe sắt rèn tay dáng dẹp thời 292 TCN + 1 cây búa rèn thủ công, chống spoil 100% không kiếm/giáo/chữ trên bảng đồng) kết hợp cơ khí hóa sâu chất xưởng rèn thép Wootz.
- **Bảo toàn tuyệt đối 100% Bản thật:** mọi job GPU phụ (`#1531..#1550`) truyền `slug = null`; chỉ job đóng gói chính thức `#1551` (`mode: 'assemble_mechanism_glb'`) gắn `slug = 'singularity-ganges-kalyan'`. Mã băm SHA-256 của `singularity-ganges-kalyan.glb` (`deaf08833a8e37b7...`) và `singularity-ganges-kalyan_preview_1080p.png` (`4bec2bec96b5af58...`) giữ nguyên 100%.
- Đóng gói **`JPEG + Draco`** (`9,16 MB`), **không chạy KTX2**, **không đẩy Selorson**, **không commit git**, **chưa xóa thư mục nháp `scratch\redo\e4a_kalyan_forge\`** cho tới khi anh duyệt `OK`.

## 2. Kết quả kỹ thuật & Số đo kiểm định
- **Giải camera phối cảnh 3 tầng giật bậc (`camfit_mech.py`):** `az = -51,42°`, `el = +8,56°`, `D = 51,01 m`, `lens = 56,40 mm`, **`RMS = 5,81 px <= 6,0 px`**.
- **Thành phẩm chính thức (`job #1551`):** `E:\Akunarch\projects\singularity-ganges-kalyan\clockwork\singularity-ganges-kalyan_mechanism.glb`
  - Dung lượng: **`9,16 MB` (`9.600.568` bytes, JPEG + Draco)** · `sha256 = c376fc622d01413fb6a03fd9f88b4ccaf7726a75ee6a4f6b0014fee41db06275`
  - Lưới hình học: **`533.230` tam giác** (`<= 900.000`), `50` cụm tháo lắp, **`14/14` khối đặc `2-manifold`** (`open_edges == 0, non_manifold_edges == 0`), `open_gears == []`, `open_augers == []`, **`gear_wall_overlaps == []`**.
  - Truyền động `horological_idle` (`8,0 s @ 24 fps`, `0,000° / 0,000 mm` giật nối vòng): **`34` bánh răng `2-manifold`** trải đủ 5 vùng (hầm máy trái, hầm máy phải, đe 292 TCN – trục cam bánh đà búa máy, lò Wootz – đôi bễ rèn cơ khí, mái chữ L – đầu hồi – thân cây me) + **`6` trục xoay** (`CW_crucible_stack_spinner`, `CW_anvil_lead_screw_spinner`, `2` trục truyền trần xưởng, `2` mũi khoan ống khói xoắn đôi) + **`9` cơ cấu dao động tuần hoàn** (đôi bễ thổi lò lệch pha `180°`, búa máy đòn bẩy + thanh truyền, con lắc, `3` dải sóng đồng sông Hằng trượt lệch pha và thuyền nan dập dềnh) = **`49` node chuyển động mượt**.
  - Cây Me cổ thụ bọc giáp đồng tròn `360°`: `tree_open_edges == 0`, `tree_detached_islands == 0`, **`canopy_xy_aspect = 0,9193`**, `0` ống cành phụ lơ lửng (`aux_tube = 0`).
  - Công thái học cửa lò Wootz: `FURNACE_MOUTH_DEG = -125,0°`, **`furnace_mouth_to_anvil_dot = 0,9082 >= 0,90`** hướng thẳng sang vị trí đập đe và lộ rõ lửa than đỏ cam trên góc Hero.
- **Bộ kiểm thử tự động (`44/44` xanh `100%`):**
  - `test_singularity_ganges_kalyan_real.py`: `6/6` OK
  - `test_singularity_ganges_kalyan_mechanism.py`: `5/5` OK
  - `test_singularity_ganges_kalyan_mechanism_glb.py`: `7/7` OK
  - `test_gear_math.py` (`5/5` OK) & `test_mechanism.py` (`21/21` OK)

## 3. Bằng chứng thị giác & Nghiệm thu sân khấu `akunarch.exe`
- **3 tầm nhìn & khung soi 1:1:** `CMP_mech_final.png`, `OVL_mech_final.png`, `OVERHEAD_mech_final.png`, `CLOSEUP_mech_final_anvil_cam_furnace_bellows.png`, `CLOSEUP_mech_final_roof_tree_ganges_waves.png`, `4 × ZOOM_mech_final_*.png`.
- **Sân khấu WebGL2 trực tiếp (`akunarch.exe`, tắt `⊞ Thước`, đóng ngăn `.glb`):**
  - `QA4_mech_final_sheet.png`: đủ 4 góc `0° / 90° / 180° / 270°` với 4 mã SHA-256 riêng biệt (`5543a0f1e7b5e1d8`, `dfb7b3875e094cf1`, `3d392987218aab72`, `5a59871c88010869`).
  - `MOTION_idle_proof.png`: 3 mốc `t = 0,0 s / 2,1 s / 5,4 s` với 3 mã SHA-256 riêng biệt (`a75c86090276b6ce`, `0bf48ffb953b903a`, `29505ad89bec10d9`), **`changed_px = 5.870 >= 1.500`**, `max_delta = 204,00`.

## 4. Tinh chỉnh bổ sung theo góp ý của anh (`Ruling M7` — Búa máy gõ phẳng khít ngay tâm mặt bàn đe 292 TCN)
- Căn lại gối đỡ trục đòn búa trên `CW_camshaft_stanchion` lên `hm_piv = (1,75; -2,55; 3,66)` xoay hướng ngang `yaw = +36,09°` thẳng tới chính tâm mặt bàn đe thép phẳng 292 TCN `(0,370; -3,556; 3,629 m)` và nối thanh truyền cam `CW_anvil_rocker_link` từ đuôi đòn búa xuống cam 4 vấu `CW_hammer_cam_spinner`.
- Khóa bài test tự động `test_08_trip_hammer_strikes_flush_on_292bce_anvil_surface` (`45/45` test xanh `100%`): mặt đập búa hạ phẳng ngang `0,0°` chạm sát mặt bàn đe `+4,4 mm` (`0` đâm xuyên, `0` lệch rìa sau) và nhấc cao `+63 cm` trước mỗi cú bổ.
- Đóng gói lại chính thức `singularity-ganges-kalyan_mechanism.glb` (`9,16 MB` / `9.607.228` bytes, `533,7k` tam giác, `sha256 = 1e54092d6a75c404d85e37c449dc3f78f1b559ac1bc71c10d85ee65889ef221c`, Bản thật bảo toàn 100% `deaf08833a8e37b7...`) và chụp mới `QA4_mech_final_sheet.png` + `MOTION_idle_proof.png` (`t = 5,4 s` thấy rõ đầu búa gõ khít giữa mặt đe trên sân khấu WebGL2 `akunarch.exe`, `changed_px = 6.063`).
