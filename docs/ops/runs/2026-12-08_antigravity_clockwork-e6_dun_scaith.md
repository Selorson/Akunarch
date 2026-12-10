# Báo Cáo Phiên Thi Công — Dựng Mới Bản Cơ Khí Chuyển Động E6 Dún Scáith (`e6_dun_scaith` / `singularity-dun-scaith`)

- **Thời điểm:** `2026-12-08`
- **Người thực thi:** `Antigravity` (theo `/lam-lai-cong-trinh e6_dun_scaith`, Chế độ C `horological_idle` chuẩn `SKILL.md` & `KINH_NGHIEM.md §18`)
- **Mục tiêu:** Dựng mới toàn diện **BẢN CƠ KHÍ CHUYỂN ĐỘNG (`horological_idle`)** cho công trình **Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối Dún Scáith** (`singularity-dun-scaith`) bám sát tinh thần & bố cục [`concept_house_e6_dun_scaith_clockwork_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_e6_dun_scaith_clockwork_hero.jpg) (`1376 × 768`), kế thừa tinh hoa Bản thật `v8b` và bảo toàn tuyệt đối `100%` Bản thật (`SHA-256 = ebb637d6da13e8aa...`).

## 1. Tóm Tắt Các Bước Thực Hiện & Rulings Kỹ Thuật

1. **Bước 1 — Kẻ Lưới Toạ Độ Pixel & Giải Camera Phối Cảnh Riêng (`camfit_mech.py`):**
   - Xuất lưới toạ độ `50 px / 100 px` (`concept_mech_grid.png`) kèm `4` khung cắt chi tiết (`crops_mech/c1..c4.png`) trên ảnh gốc `1376 × 768`.
   - Giải phối cảnh trên `14` điểm mốc kiến trúc & cơ khí cứng đạt **`Unweighted RMS = 3,99 px <= 6,0 px`** (`az = -64,98°, el = +20,89°, D = 462,50 m, lens = 155,03 mm`), lưu `singularity-dun-scaith_mechanism.camera.json`.
2. **Bước 2 — Đặc Tả `horological_idle` & Kiểm Thử Khóa Lỗi TDD (`15/15` test E6 + `13/13` test Bản thật):**
   - Thiết lập `singularity-dun-scaith.mechanism.json` (`mode = "horological_idle"`, chu kỳ chẵn `8,0 s @ 24 fps`, `192` khung): **`63` bánh răng `2-manifold`** trên `5` vùng truyền động, **`10` mũi khoan xoắn thép–đồng** xoay ngược chiều với **`9` vành bánh răng hành tinh**, **`14` dải sóng bão đồng–thép–bạc**, **chiến thuyền Viking bọc giáp đồng + đôi dàn mái chèo**, **Tháp Cầu Rút Đối Trọng + Cần Vọt + Sàn Cầu Rút**, **con lắc đồng** và **`20` trụ đá bazan cơ khí pít-tông thanh răng** (`117` node hoạt họa `0,000° / 0,000 mm` sai số nối vòng).
   - Viết mới bộ test TDD `test_singularity_dun_scaith_mechanism.py` (`7` test đặc tả) và `test_singularity_dun_scaith_mechanism_glb.py` (`8` test hình học `.glb`, `2-manifold`, `BVHTree.overlap == 0`, chống spoil sân lễ đài và khóa cứng `SHA-256` Bản thật).
3. **Bước 3 — Thi Công Mô-đun 3D & Tự Soi 3 Tầm Nhìn Qua 3 Vòng (`v1 → v2 → final`, mọi job phụ `slug = null`):**
   - Viết mới `_dun_scaith_clockwork_superstructures.py` và `singularity_dun_scaith_mechanism_parts.py`.
   - **Ruling M1:** Giữ trục kiến trúc thẳng khay `ROT = 0` từ Bản thật `v8b` và phân cấp đỉnh mũi khoan Donjon tại `z = 38,20 m` (trên Điện Chính `26,85 m`, vành eo Donjon `27,45 m`, 4 tháp góc `28,65..28,85 m`, vành gờ mái Donjon `30,55 m`) để toàn bộ `8` mũi khoan pháo đài hiện trọn trong khung Hero `1376 × 768` mà không đụng BVH.
   - **Ruling M2:** Kế thừa Hai Trụ Cầu Kênh Biển mở luồng `7,00 m` (`x = -9,00 → -2,00 m`) và Tháp Cầu Rút Đối Trọng 4 Trụ Giằng Chữ X của `v8b`, dẫn động bằng hệ bánh răng tời `g_bridge_winch_0..5` và cụm trống tời đôi 2 bánh cóc trên Nhà cổng trái.
   - **Ruling M3:** Giữ sân lễ đài thoáng sạch (`Ruling R6`), lát vành bánh răng đồng đôi âm sàn quay ngược chiều xung quanh bệ thờ bát giác cắm độc tôn thương đỏ `Gáe Bulg` (`0` chậu lửa, `0` rắn/xoáy tím, `0` cầu chàm, `4` bảng đồng trơn `0` chữ).
   - **Ruling M4:** Khử triệt để răng cưa cầu thang trên `10` chóp mũi khoan thép–đồng bằng phép xoắn góc đỉnh liên tục `ang_vert = ang_local + twist`, mở cửa cắt vòm `110°` (tường chữ C `250°`) trên `RT5/RT6` khoe bánh răng nội tháp, và dùng PBR kim loại `metal_plate_02` sáng nét trên toàn bộ giáp thép – đồng cổ.
   - **Ruling M5:** Trải kín `14` dải sóng bão đồng–thép–bạc (`CW_storm_wave_0..13`) + `13` bánh răng cam biển xuyên qua kênh cầu ra tới `x = +31,6 m`, đỡ chiến thuyền Viking dập dềnh quạt chèo cùng `20` trụ bazan cơ khí thanh răng nhấp nhô mượt mà.
4. **Bước 4 — Đóng Gói Chính Thức (`job #1637`) & Nghiệm Thu Sân Khấu WebGL `akunarch.exe`:**
   - Xuất chính thức `clockwork/singularity-dun-scaith_mechanism.glb` (**`332.064` tam giác `<= 900k`**, `116` cụm trên sân khấu, **`6,13 MB`** `JPEG + Draco`, `SHA-256 = 525ec9ea1767c6566349284f8d22c0d85f0b3497fdc2dca57dca01d237a007cd`, không chạy `KTX2`).
   - Bảo toàn `100%` Bản thật `v8b` (`clockwork/singularity-dun-scaith.glb`, `SHA-256 = ebb637d6da13e8aaf0ead82f91e9c086172425c162c616efd1d6853af00522e3`).
   - Vượt qua **`54/54` bài test xanh `100%`** (`13/13` Bản thật + `15/15` Cơ khí E6 + `21/21` Lõi cơ khí + `5/5` Toán bánh răng).
   - Chụp nghiệm thu trên `akunarch.exe` (`variant: 'mechanism'`, tắt `⊞ Thước`, đóng ngăn kéo `.glb`): `QA4_mech_final_{0,90,180,270}.png` (`cf2a3bcdd2175f76`, `cddf74400f74e306`, `1d39a762c171527d`, `453ea65e124f8c78`) + `QA4_mech_final_sheet.png` và `MOTION_idle_proof.png` (`t = 0,0 / 1,8 / 4,0 s`, **`changed_px = 21.936`**, `max_delta = 197,00`).

---

## 2. Nâng Cấp Theo Ảnh Anh Khoanh Đỏ (`u1 → u2 → final`, `job #1694`) — Lâu Đài Gothic `53,0 m`, Trụ Lục Lăng Khổng Lồ Tổ Ong Khu 1 & Khu 2, Cầu Rút Nâng Hạ `+26,0°`

1. **Lâu Đài Gothic Hoành Tráng `53,0 m` Đúng Thứ Bậc Bản Thật `v8b` (`Ruling M6`):**
   - Nâng Đại Tháp Donjon lên **`53,00 m`** (`4` tháp góc `41,8–42,0 m`, `3` tháp tròn ngoài `32,6–38,5 m`, Điện Chính Gothic `31,5 → 35,1 m` có cổng vòm nhọn đại giáo đường gắn bản lề đồng, bánh răng hoa hồng, cửa lancet và `2` tầng vòm bay `flying buttresses` gân đồng), cao hơn đỉnh Nhà cổng trái (`26,75 m`) đúng **`+26,25 m >= 25,0 m`**, chỉ gắn đúng **`8` chóp mũi khoan xoắn** trên `8` tháp tròn pháo đài.
2. **Khu Vực 1 (Đảo Trái & Nhà Cổng) & Khu Vực 2 (Vách Đảo Phải & Cầu Thang Cong) Khít Lưới Tổ Ong Khổng Lồ (`Rulings M7–M8`):**
   - **Khu 1:** Xóa sân băng chữ nhật phẳng & xóa `2` mũi khoan nón vàng trên tháp cổng vuông; kiến tạo hoàn toàn từ các đại trụ lục lăng tổ ong giật cấp (`Ø 4,33 m`) kèm mũi ghềnh phía đông sau Trụ Cầu Trái, ôm gọn `2` Tháp Cổng Vuông Đầu Bằng Lỗ Châu Mai + Lưới Sắt Portcullis + Cờ Phướn Dọc và cụm tời xích `2` bánh răng ăn khớp sát chân tháp Nam.
   - **Khu 2:** Xóa rừng trụ nhỏ `r ≈ 0,9 m` & thang thẳng; đan khít toán học **`75` đại trụ lục lăng tĩnh (`r = 2,165 m`, `Ø 4,33 m`)** với **`12` đại trụ pít-tông lục lăng nhấp nhô ngay tâm ô tổ ong (`r = 1,96–1,98 m`, hành trình `1,16–1,28 m`, `0` lỗ hở mặt bằng, đỉnh thép phay/thép xanh đồng bộ)** kèm **Cầu Thang Cạn Cơ Khí Uốn Cong 2 Tầng (`CW_zigzag_stairs`)** từ Cổng Vòm Bến Thuyền lên Sân Lễ Đài, phơi lộ `6` đại bánh răng hầm vòm ăn khớp vòng chia.
3. **Truyền Động Bánh Răng 3 Cấp `36T : 24T : 18T` + Ròng Rọc Pa-lăng Nâng Hạ Cầu Rút `+26,0°` (`Ruling M9`):**
   - Khóa **`25` cặp bánh răng quay liên tục ăn khớp vòng chia (`z1·t1 + z2·t2 == 0`)** + **Hộp số Tháp Cầu Rút `3` cấp hai bên sườn (`36T Bull ↔ 24T Idler ↔ 18T Winch Pinion` + trống tời cáp)** + **`4` Puli Ròng Rọc Rãnh Cáp (`CW_pulley_crown_L/R` & `CW_pulley_boom_L/R`)** + **Pa-lăng Cáp Đứng `4` Nhánh (`CW_hoist_tackle`)** giữ thẳng đứng trọng trường `0,000°` theo cơ cấu hình bình hành `4` khâu, nâng hạ mượt Sàn Cầu Rút & Cần Vọt Đối Trọng lên **`+26,0°`** (`ΔZ_mũi_cáp = +2.683 mm`, nối vòng `0,000° / 0,000 mm`).
4. **Đóng Gói Chính Thức (`job #1694`), Kiểm Thử `54/54` & Nghiệm Thu Sân Khấu WebGL `akunarch.exe`:**
   - Xuất chính thức `clockwork/singularity-dun-scaith_mechanism.glb` (**`343.998` tam giác `<= 900k`**, `115` cụm, **`6,16 MB`** `JPEG + Draco`, `SHA-256 = 955b1caff4e77b566bd10865a1474f317ddd3cb5dab8f0c116bdf7498db2ac99`, **`67` bánh răng quay liên tục + `6` bánh răng cầu rút 3 cấp + `4` puli ròng rọc `2-manifold`**, **`116` node glTF chuyển động mượt `8,0 s @ 24 fps`**); Bản thật `v8b` nguyên vẹn `100%` (`SHA-256 = ebb637d6da13e8aa...`).
   - Vượt qua **`54/54` bài test xanh `100%`** (`13/13` Bản thật + `15/15` Cơ khí E6 + `21/21` Lõi cơ khí + `5/5` Toán bánh răng).
   - Chụp nghiệm thu trực tiếp trên `akunarch.exe` (`variant: 'mechanism'`, tắt `⊞ Thước`, đóng ngăn kéo `.glb`): `QA4_mech_final_{0,90,180,270}.png` (`522bc82ffd304f6b`, `7e104e5a9f7367b6`, `3a8a1262d3d3b111`, `d783bf1b96771b79`) + `QA4_mech_final_sheet.png` và `MOTION_idle_proof.png` (`t = 0,0 / 1,8 / 4,0 s` nâng cầu rút từ `0°` lên đỉnh `+26,0°`, **`changed_px = 19.785`**, `max_delta = 232,00`).
5. **Chốt Duyệt & Dọn Nháp (`2026-12-08`):**
   - Anh nhắn **`ok`** chốt Bản cơ khí nâng cấp `job #1694`; đã xóa sạch `scratch\redo\e6_dun_scaith\` (`40` tệp, `43,30 MB`) và `40` ảnh vòng trung gian `_mech_v1/v2/u1/u2` (`37,96 MB`), tổng giải phóng **`80` tệp (`81,26 MB` / `0,079 GB`)**, giữ trọn `29` ảnh nghiệm thu `*_final*` & `MOTION_idle_proof.png`. Hậu kiểm **`54/54` bài test xanh `100%`**, bảo toàn nguyên vẹn SHA-256 cả Bản thật lẫn Bản cơ khí (chưa chạy `KTX2` theo luật).
