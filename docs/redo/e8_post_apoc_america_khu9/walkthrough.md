# Báo Cáo Nghiệm Thu (`walkthrough.md`) — Bản Thật `v4` House E8-A: Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học Khu 9 (`e8_post_apoc_america_khu9` / `singularity-grey-ash-buffer`)

## 1. Tổng Quan Thành Phẩm Chính Thức (`v4` — Hoàn Thiện Lưới Lửa Tường Chắn 2 Tầng & Hệ Thống Phòng Không Đa Tầng `SAM + Rada Mảng Pha`)
- **Dự án Akunarch:** `singularity-grey-ash-buffer` (`E8-A` — Bản thật toàn cảnh `v4`, bảo toàn nguyên vẹn 100% Bản cơ khí `singularity_grey_ash_buffer_parts.py`).
- **Ảnh concept gốc khóa 1:1:** [`concept_house_e8_post_apoc_america_khu9_real_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_e8_post_apoc_america_khu9_real_hero.jpg) (`1024 × 1024`).
- **File `.glb` chính thức (JPEG + Draco, chưa chạy KTX2 theo luật):** [`singularity-grey-ash-buffer.glb`](file:///E:/Akunarch/projects/singularity-grey-ash-buffer/clockwork/singularity-grey-ash-buffer.glb) (`10,39 MB`, xuất qua `GpuJobQueue` job `#927`, thẻ preview `#928`).
- **Thông số kỹ thuật đo kiểm (`singularity-grey-ash-buffer.qa.json`):**
  - **Tam giác:** **`125.978` tam giác duy nhất / `180.480` tam giác instanced** (`101` objects, gọn dưới trần `<= 600.000` tam giác, `VRAM peak = 2.840 MB`).
  - **Logic Địa Chất & 3 Cây Cầu Bắt Buộc (`test_07` khóa cứng):** Hệ thống Hẻm Vực Chữ Y (**Sông Khô Chính** `z <= 4,34 m` cắt từ vách Nam sang vách Tây + **Khe Vực Đứt Gãy Bắc** `z <= 6,43 m` cắt tới tận vách Bắc) chia cắt vật lý 100% ba miền đất (`0` cầu đất nối tắt).
  - **Phòng Tuyến Tường Chắn 2 Tầng Cao-Thấp & Hệ Thống Phòng Không 3 Tầng (`v4` — Ruling `R6`, khóa cứng bởi `test_08`):**
    - **Sửa triệt để góc bắn tuyến Tường Chắn (`blocked_firing_arcs == []`):** Tích hợp Lô cốt 8 cạnh `GAB_pillbox_0` **ngay trên tuyến Tường Chắn** (mũi lỗ châu mai & cặp đại liên thò hẳn ra phía trước mặt tường quét `180°`), đẩy `GAB_pillbox_1` lên đầu cửa ngõ đường bộ Nam đứng trước nhà gác `shack_0`, đục khe bắn lỗ châu mai ngang + bục đứng chiến đấu trên thân tường, và dựng **Đài Tháp Pháo Bê Tông Cốt Thép `GAB_flak_watchtower` cao `3,86 m`** nâng ụ `ZU-23-2` vượt cao hơn đỉnh tường chắn `+2,8 m`.
    - **Hệ thống Phòng không Đa tầng Khu 9:** `2` Khẩu đội Tên lửa Phòng không tầm trung – cao 4 ống phóng nghiêng `+40°/+42°` kiểu `Patriot PAC-3 / NASAMS` (`GAB_sam_launcher_0..1`) trên thềm cao cánh Đông & cánh Tây + **Đài Rada Mảng Pha Điều Khiển Hỏa Lực `GAB_sam_radar_unit` (`AN/MPQ-65`)** trên thượng đài `bastion_9` + tổ hợp pháo – tên lửa **`Pantsir-S1` 12 ống phóng + 2 pháo `30 mm` ngóc `+36°`** (`GAB_fortress_aa_turret`) + ụ xoay 6 nòng **`CIWS Phalanx` ngóc `+32°`** (`GAB_gun_turret_1`).
  - **Dàn Xe Cơ Giới Tỷ Lệ 1:35 (`v3` — Ruling `R5`):** Đại xa xúc lật bọc giáp `CAT 988K` màu vàng, Thiết giáp 8 bánh `8×8 Stryker IFV` giáp `V-hull` + `ERA`, Xe tải bọc thép `6×6 HEMTT Gun-Truck` & Thiết giáp bánh xích công binh.
  - **Khối đặc `2-manifold` (`9/9` vật rắn khóa kín):** Đạt tuyệt đối **`open_edges = 0` và `non_manifold_edges = 0`**.
  - **Va chạm, Đường bắn & Giao thông:** **`42/42` cặp `BVHTree.overlap == 0`**, **`blocked_firing_arcs == []`** (`10/10` tia ngắm bắn & phóng tên lửa 3D thông suốt), `walk_graph` **`19` nút liên thông 100%**, `floating_items == []`.

## 2. Kết Quả Chạy Bộ Kiểm Thử Tự Động (`22/22 OK`)
- **Bộ test Bản thật (`test_singularity_grey_ash_buffer_real.py`):**
  ```powershell
  py -3.13 -m unittest discover -s "E:\Akunarch\bin\scripts\monuments\tests" -p "test_singularity_grey_ash_buffer_real.py" -v
  ```
  → **`Ran 8 tests in 0.009s — OK`** (`100% pass`).
- **Bộ test Bản cơ khí hiện hữu (`test_singularity_grey_ash_buffer_mechanism*.py`):**
  ```powershell
  py -3.13 -m unittest discover -s "E:\Akunarch\bin\scripts\clockwork\tests" -p "test_singularity_grey_ash_buffer_mechanism*.py" -v
  ```
  → **`Ran 14 tests in 0.065s — OK`** (`100% pass`).

## 3. Bộ Ảnh Đối Chiếu `v4` & Nghiệm Thu Sân Khấu `akunarch.exe`
- **Bảng 4 góc kiểm định Phòng tuyến Tường Chắn 2 Tầng & Hệ thống Phòng không `SAM + Rada Mảng Pha + Pantsir + CIWS` (`v4`):** [`MACRO_AIR_DEFENSE_AND_WALL_FIX_v4.png`](file:///E:/Akunarch/docs/redo/e8_post_apoc_america_khu9/screenshots/MACRO_AIR_DEFENSE_AND_WALL_FIX_v4.png)
- **Bảng soi cận cảnh Macro 4 cụm Xe Cơ Giới, Lô Cốt & Ụ Pháo (`v3`):** [`MACRO_VEHICLES_AND_DEFENSES_v3.png`](file:///E:/Akunarch/docs/redo/e8_post_apoc_america_khu9/screenshots/MACRO_VEHICLES_AND_DEFENSES_v3.png)
- **Đối chiếu trực diện Góc Đỉnh Trước & Sau (`v1 TOP` vs `v2 TOP`):** [`CMP_TOP_v1_vs_v2.png`](file:///E:/Akunarch/docs/redo/e8_post_apoc_america_khu9/screenshots/CMP_TOP_v1_vs_v2.png)
- **Đối chiếu cạnh-cạnh Bản `v4` (`CMP_final`):** [`CMP_final.png`](file:///E:/Akunarch/docs/redo/e8_post_apoc_america_khu9/screenshots/CMP_final.png)
- **Chồng mờ 50/50 kiểm tra tỷ lệ & tọa độ (`OVL_final`):** [`OVL_final.png`](file:///E:/Akunarch/docs/redo/e8_post_apoc_america_khu9/screenshots/OVL_final.png)
- **Góc nhìn Đỉnh `TOP_final` & Mặt lưng `REAR_final`:** [`TOP_final.png`](file:///E:/Akunarch/docs/redo/e8_post_apoc_america_khu9/screenshots/TOP_final.png) · [`REAR_final.png`](file:///E:/Akunarch/docs/redo/e8_post_apoc_america_khu9/screenshots/REAR_final.png)
- **Bảng soi cận cảnh 1:1 đủ 4 cụm trọng điểm (`CLOSEUP_1TO1_SHEET_final`):** [`CLOSEUP_1TO1_SHEET_final.png`](file:///E:/Akunarch/docs/redo/e8_post_apoc_america_khu9/screenshots/CLOSEUP_1TO1_SHEET_final.png)
- **Bảng 4 góc xoay thực tế trên Sân khấu `akunarch.exe` (`QA4_final`, tắt `⊞ Thước`, `▲ 180.5k tris · 5 cụm`, 4 mã SHA-256 mới):** [`QA4_final_sheet.png`](file:///E:/Akunarch/docs/redo/e8_post_apoc_america_khu9/screenshots/QA4_final_sheet.png)
- **Sổ cái kiểm toán & Rulings `R1–R6`:** [`ledger.md`](file:///E:/Akunarch/docs/redo/e8_post_apoc_america_khu9/ledger.md)
