# Nhật Ký Ca Chạy — Làm Lại Bản Thật House E7: Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge (`e7_stonehenge_avalon`)

- **Thời gian:** `2026-12-05` (`16:12` – `16:34` GMT+7)
- **Tác nhân:** `Antigravity`
- **Dự án:** `singularity-stonehenge-avalon` (`E:\Akunarch\projects\singularity-stonehenge-avalon\`)
- **Ảnh Concept chuẩn 1:1:** `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e7_stonehenge_avalon_real_hero.jpg` (`1376 × 768`)

## 1. Công Việc Đã Thực Hiện
1. **Kiểm định & Chuẩn hóa mảnh điêu khắc `TRELLIS`:**
   - Soi 5 mảnh trong `comfy\` (`probe_sculpts.py` → `probe_summary.json`, `probe_sheet.png`): chọn `trellis_dai_thu_soi_agy_3d_ComfyUI_00003.glb` (loại `00014` dính vỏ vòm trắng `9,73%`, loại `e7_avalon_oak` hở `342` cạnh & thiếu phù điêu, dựng mới PBR `2-manifold` cho nhà tròn và bệ rương bát giác thay các mảnh hở cạnh/sai tỷ lệ).
   - Chuẩn hóa `parts\e7r_avalon_oak.glb` (`86.148` tam giác, ảnh `4096 × 4096` cân sáng 4 phía, `open_edges = 0`, `non_manifold_edges = 0`, `lean_deg = 1,15° < 1,5°`, tâm đế `(0, 0)`).
2. **Tách Mã Nguồn Bản Thật Không Chạm Bản Cơ Khí:**
   - Giữ nguyên 100% `singularity_stonehenge_avalon_parts.py` và `parts\e7_*.glb`.
   - Viết mới `singularity_stonehenge_avalon_real_layout.py`, `singularity_stonehenge_avalon_real_parts.py`, cập nhật `assemble_singularity_stonehenge_avalon.py` và bộ kiểm thử TDD `tests\test_singularity_stonehenge_avalon_real.py`.
3. **Tự Soi 3 Vòng (`r1` → `r2` → `final`) & Nghiệm Thu Trên `akunarch.exe`:**
   - Chạy toàn bộ tác vụ kết xuất và đóng gói chính thức qua `GpuJobQueue` (`jobs #699–#707`, `#727–#731`, `#742–#761`, đỉnh VRAM `<= 4.514 MB`).
   - Sử dụng khóa sân khấu `E:\Akunarch\scratch\redo\_qa4_stage.lock` khi chụp `QA4_final_{0,90,180,270}.png` trên `akunarch.exe` (tắt nút `⊞ Thước`, reload sạch cache WebGL, 4 mã băm SHA-256 khác nhau 100%).

## 2. Kết Quả Kiểm Thử & Chỉ Số Cuối
- **File xuất chính thức:** `E:\Akunarch\projects\singularity-stonehenge-avalon\clockwork\singularity-stonehenge-avalon.glb` (`29,58 MB`, JPEG + RGBA Draco, **không chạy KTX2**).
- **Tam giác:** `162.932` unique / `162.932` instanced (`<= 600.000`).
- **Kiểm thử tự động:** `6/6` `test_singularity_stonehenge_avalon_real.py` OK + `11/11` `test_singularity_stonehenge_avalon_mechanism*.py` OK.
- **Hình học & Giao thông:** `open_edges = 0`, `non_manifold_edges = 0` trên toàn bộ khối đặc / cự thạch / nhà cổ / đại thụ sồi; `25/25` cặp `BVHTree.overlap == 0`; `walk_graph` 19 nút liên thông 100% (`max_slope = 10,49°`, `blocked_walk_edges = []`).


## 3. Cập Nhật `v2` Theo Ý Kiến Tác Giả (`16:41` – `17:04` GMT+7)
- Bổ sung Đại vòng cự thạch Stonehenge ngoại vi `360°` (`R = 28,10 m`, nâng lên `34` trụ Sarsen + `16` dầm Trilithon + `17` trụ đá Menhir/Bluestone = `67` khối cự thạch `2-manifold`) bao bọc trọn vẹn Làng cổ Celtic vào bên trong (`max_village_house_r_m = 24,585 m < 28,10 m`).
- Cân đối đồng tâm tuyệt đối `(0, 0)` cho 2 vòng Đại kết giới ma pháp bảo vệ (`R = 30,25 m` & `R = 25,55 m` kèm sao kỷ hà 16 đỉnh, `offset = 0,000 m`) + vòng Đàn tế nội vi (`R = 9,85 m` + sao 12 đỉnh).
- Đưa trận đồ 56 cổ tự + ấn sao 12 cánh trên chóp vòm pha lê về đúng chính tâm đỉnh (`crown_tilt_deg = 0,0°`, `body_mean_alpha = 0,0226`).
- Đóng gói chính thức (`jobs #822–#825`, **`182.984` tam giác**, `29,61 MB`), pass `6/6` test Bản thật + `11/11` test Cơ khí (`27/27` `BVHTree.overlap == 0`), chụp mới `QA4_v2` 4 góc trên `akunarch.exe`.

## 4. Cập Nhật `v3` Theo Ảnh Khoanh Đỏ & Ý Kiến Tác Giả (`17:20` – `17:58` GMT+7)
- **Sửa mái ngược chữ V (`\/` → `/\`):** Đảo dấu góc dốc mái kèm đòn nóc & kèo hồi cho cả lán củi `SSA_small_shed` (chỗ khoanh đỏ) lẫn giếng đá `SSA_stone_well` (`inverted_roofs == []`).
- **Ngẫu nhiên hóa cự thạch theo Stonehenge Salisbury cổ đại (`76` khối cự thạch `2-manifold`):** Kết hợp dải xà đá liên hoàn 3–4 trụ (`17-18-19`, `24-25-26-27`, `32-33-34`, `4-5-6`), cổng Trilithon lẻ, cự thạch đứng nghiêng (`3°–8,5°`), gốc trụ gãy cụt ngọn (`16, 23, 29`), `15` trụ Menhir/Bluestone bất đối xứng và **`10` phiến cự thạch đổ nằm / vùi nửa thân trên cỏ rêu** (`SSA_fallen_stone_0..9` gồm `Slaughter Stone` và `Altar Stone`).
- **Điền đầy 100% gốc Đại Thụ Sồi Avalon:** Bồi gò đất mùn rêu `+3,05 m` trên lưới địa hình mịn `256 × 56`, cho vòng ma pháp nội đàn chìm tự nhiên dưới đất gốc cây (`r_oak < 9,05 m`), và đúc khối `2-manifold` `SSA_oak_root_buttresses` (lõi vỏ sồi – đất mùn bám sát 48 góc phương vị `r = 8,65 m` của bộ rễ TRELLIS + `28` rễ bạnh cổ thụ cắm sâu xuống đất) xóa sạch hoàn toàn cảm giác cây bị nhổ khỏi mặt đất mà vẫn lộ trọn Phù Điêu Tròn Cổ Tự.
- **Đóng gói chính thức & Nghiệm thu (`jobs #869–#906`):** `clockwork\singularity-stonehenge-avalon.glb` (**`214.720` tam giác**, `30,52 MB` JPEG+RGBA Draco), pass `6/6` test Bản thật + `11/11` test Cơ khí, **`29/29` cặp `BVHTree.overlap == 0`**, chụp mới 4 góc `QA4_v3` trên `akunarch.exe` (giữ khóa `_qa4_stage.lock`, tắt Thước, 4 mã SHA-256 mới).
- **Dọn sạch bản cũ & file nháp sau khi Tác giả duyệt chốt (`18:38` GMT+7):** Đã xóa vĩnh viễn **`129` mục** (thư mục nháp `scratch\redo\e7_stonehenge_avalon\`, bản sao `.glb` gốc dự án, `3` mảnh `parts\e7_*.glb` trùng `clockwork\parts\`, `6` tệp `.glb` thô trùng lặp / bản lỗi cũ trong `comfy\`, bản cũ `_archive\p_all\legacy_masters\singularity-stonehenge-avalon.glb`, `assemble_stonehenge_avalon.py` & ảnh trung gian `r1/r2/v2`; bảo toàn `parts\e7r_avalon_oak.glb`, gói Cơ khí & `trellis_dai_thu_soi_dong_agy_3d_ComfyUI_00004.glb`), giải phóng **`611,42 MB` (`0,597 GB`)**, hậu kiểm `6/6` + `11/11` test xanh 100%.
