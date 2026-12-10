# Sổ Cái Thực Thi & Tự Kiểm Định (`ledger.md`) — House E8-A: Khu 9 (`e8_post_apoc_america_khu9` / `singularity-grey-ash-buffer`)

## 1. Khảo Sát Đầu Phiên & Kiểm Định Mảnh `comfy\` (`2026-12-05`)
- **Kiểm tra an toàn Bản cơ khí:** Đã chạy `py -3.13 -m unittest discover -s E:\Akunarch\bin\scripts\clockwork\tests -p "test_singularity_grey_ash_buffer_mechanism*.py" -v` → **`14/14 OK` (`0,23s`)**. Khóa nguyên trạng `singularity_grey_ash_buffer_parts.py` và `parts\e8a_*.glb` gốc.
- **Đo kiểm 4 mảnh `comfy\` (`sculpt_probe/probe_sheet.png`):**
  1. `e8a_rubble_pile_e8a_rubble_pile_00001.glb`: Khối bê tông vỡ + thép gỉ hữu cơ đẹp (`lum_p50 = 0,426`), đã chạy `prep_sculpts.py` xuất sang `parts\e8a_rubble_pile_redo.glb` đạt **`7.783` tam giác, `open_edges = 0`, `non_manifold_edges = 0`, `lean_deg = 0,0°`, `base_center_xy = [0,0, 0,0]`**.
  2. `e8a_diesel_train_e8a_diesel_train_00001.glb`: Bị TRELLIS uốn gập chữ V 90° thành 2 đầu tàu dính chéo và bệt đen `44,06%` (`lum_p50 = 0,0501`).
  3. `e8a_skyscraper_spire_e8a_skyscraper_spire_00001.glb` & `e8a_skyscraper_artdeco_e8a_skyscraper_artdeco_00001.glb`: Nặng `110k` tam giác nhưng chóp kim bị chảy nhựa, cửa kính nhòe, hốc vỡ lộ dầm thép đặc bệt đen.
- **Ruling R1:** Dựng mới 100% bằng Code Blender PBR `2-manifold` sắc cạnh cho **Đoàn tàu bọc thép 3 toa (`GAB_diesel_train`)**, **Tháp kính vát kim tự (`GAB_skyscraper_spire`)** và **Cao ốc đá Art Deco (`GAB_skyscraper_artdeco`)**, kết hợp giữ mảnh hữu cơ **`e8a_rubble_pile_redo.glb`** đã chuẩn hóa sạch — lý do: loại bỏ hoàn toàn lỗi cong gập 90° / chảy nhựa của TRELLIS trên vật thể cơ khí – kiến trúc, tạo hốc vỡ 3D thật lộ dầm chữ I gỉ sắc nét và tiết kiệm `~125k` tam giác — kiểm chứng bằng `probe_sheet.png` và ảnh cận cảnh 1:1.
- **Ruling R2:** Giữ bảng tên trên miệng hầm đường sắt (`GAB_tunnel_sign_blank`) là tấm biển thép công nghiệp tán đinh để trống (0 chữ/ký tự garbled AI), trong khi mặt nhựa đường bãi đáp trực thăng (`GAB_helipad_deck`) sơn sắc nét vòng tròn định vị kèm chữ **`H`** chuẩn tâm trên texture PBR — lý do: tuân thủ đồng thời luật chống chữ rác AI trên biển hầm (`test_singularity_grey_ash_buffer_real.py`) và yêu cầu rõ ràng của tác giả cho *"bãi đáp trực thăng chữ H"* khớp 1:1 với ảnh gốc.


---

## 2. Vòng Tự Soi 1 (`r1` → `r2` — Jobs `#691–#697`)
- **Số đo kiểm thử `r1`:** `objects = 85`, `unique_tris = 77.806`, `inst_tris = 132.308`, `6/6` bài test `OK`, `26/26` cặp `BVHTree.overlap == 0`.
- **Bảng lỗi tự bắt khắt khe (vai "anh khó tính") khi đối chiếu `CMP_r1.png`, `OVL_r1.png`, `REAR_r1.png` & `CLOSEUP_1TO1_SHEET_r1.png`:**

| Mã | Hạng mục bị bắt lỗi ở `r1` | Nguyên nhân cụ thể | Cách sửa triệt để sang `r2` |
|---|---|---|---|
| **A1** | Cụm Boong-ke giáp thép đen, Chảo Rada & Bãi đáp chữ H lệch nhẹ sang trái-sau trên `OVL_r1.png`; vỏ giáp đen hơi tối chìm | Tâm Boong-ke đặt ở `(-5,5, 18,5)` và Chảo Rada ở `(-8,2, 19,2)`; màu `dark_armor` `(0,12, 0,13, 0,15)` độ tương phản sống gân thấp | Dịch tâm Boong-ke về `(-2,6, 15,2)`, Chảo Rada về `(-3,6, 16,5, 47,6)` khớp khít `OVL`; nâng tương phản thép xám chì worn-edge trên 16 sống gân dọc; hợp nhất dãy thành lũy bê tông mặt trước thành khối pháo đài liền mạch có 4 đại trụ chống vát lớn & rãnh châu mai sâu |
| **A2** | Mặt cắt địa chất 4 cạnh có vân sóng hình sin lặp đều (`REAR_r1.png`); vách hẻm vực & mặt cao nguyên còn phẳng mịn | Hàm `warp` của `_mat_cutaway_strata` dùng `sin(xx*11)` tuần hoàn; thiếu khối mỏm đá gãy góc 3D trên vách vực | Viết lại `_mat_cutaway_strata` thành địa tầng trầm tích ngang đứt gãy bậc thang đa tần số không lặp sóng; bổ sung `42` mỏm đá gãy góc 3D (`GAB_cliff_outcrops`) ôm dọc vách hẻm vực & hai bên miệng hầm kèm các tấm bê tông nứt trên cao nguyên |
| **A3** | Hai cao ốc chọc trời hơi mập ngang, đá Art Deco hơi sáng trắng; khung bê tông góc trái mới 5 tầng thưa | Đế tháp kính `7,8 m`, đế Art Deco `8,8 m` màu `(0,52, 0,49, 0,45)`; khung thép trung tầng nằm lộ bên trái tháp kính | Thu thanh thoát tháp kính (`6,2 m`, vát 8 mặt tam giác ngược sắc nét, miệng vỡ răng cưa) và cao ốc Art Deco (`6,8 × 5,6 m`, đá vôi xám tro ám khói `(0,37, 0,35, 0,32)`, lưới cửa dày); nâng khung nhà góc trái lên **7 tầng** cột mảnh bê tông xám sẫm; dời khung thép trung tầng vào đúng sau lưng trụ cầu treo `(-16,5, -9,5)` |
| **A4** | Đoàn tàu 3 toa & xe cơ giới vàng ở zoom 1:1 còn hơi trơn khối hộp | Ít chi tiết gờ nổi cơ khí trên đầu máy/toa và xe xúc | Dựng thêm mui động cơ vát bậc, đèn pha đôi, cửa chớp tản nhiệt sườn, ống xả & gân khung cửa lùa cho 3 toa tàu; dựng tay cần thủy lực đôi, gầu xúc răng thép, khung cabin lồng & mâm bánh vàng cho xe xúc lật công trình `GAB_vehicle_0` (xe `1` đổi sang màu xanh xám quân sự để đúng duy nhất cụm xe công trình vàng nổi bật như ảnh gốc) |
| **A5** | Lưng chảo Rada màu đen trơn ở `REAR_r1.png`; ống trụ Feed Horn hơi to; bệ dưới sân chữ H cao lênh khênh | Mặt sau chảo gán `dark_armor` phẳng; bệ helipad dựng 1 cột vuông đơn | Đúc hệ **16 sống gân thép xuyên tâm + 2 vành đồng tâm màu xám thép** ở mặt lưng chảo Rada (`REAR` đẹp như mặt trước!), thu thanh mảnh 4 giằng mắt cáo Feed Horn; hạ sân chữ H xuống `z = 29,2 m` trên bệ boong-ke bê tông vát đặc có trụ chống, làm dịu vạch sơn vàng phong hóa |
| **A6** | Dãy tường chắn dưới sân (`GAB_blast_wall`) hơi ngắn; đầu vỏ máy 2 tua-bin gió còn dạng ống tròn đơn giản | Tường chắn mới đặt ngang ngắn; nacelle là ống trụ | Dựng tường chắn bê tông chữ L phân đoạn có trụ chống dọc biên phải sân trũng đúng góc chéo ảnh gốc; nâng vỏ máy `nacelle` 2 tua-bin thành buồng khí động học vát cạnh có cánh tản nhiệt đuôi & cột đo gió đỉnh |


---

## 3. Vòng Tự Soi 2 (`r2` → `final` — Jobs `#708–#714`)
- **Số đo kiểm thử `r2`:** `objects = 86`, `unique_tris = 79.858`, `inst_tris = 134.360`, `6/6` bài test `OK`, `26/26` cặp `BVHTree.overlap == 0`.
- **Bảng lỗi tự bắt khắt khe ở Vòng 2 khi soi `CMP_r2.png`, `OVL_r2.png`, `TOP_r2.png`, `REAR_r2.png` & `CLOSEUP_1TO1_SHEET_r2.png`:**

| Mã | Hạng mục bị bắt lỗi ở `r2` | Nguyên nhân cụ thể | Cách sửa dứt điểm sang `final` (Vòng 3) |
|---|---|---|---|
| **B1** | Các mỏm đá `GAB_cliff_outcrops` trên `TOP_r2.png` nhìn giống chóp cụt 4 cạnh đều | Dùng `_add_closed_box` vát 4 mặt làm mỏm đá | Thay toàn bộ bằng khối đá đa diện 9 cạnh bất đối xứng vát tầng tự nhiên (`_add_fractured_rock_crag`), ôm sát vách vực như vỉa đá thật (0 chóp hộp giả) |
| **B2** | Khung thép trung tầng `GAB_ruined_steel_midrise` nằm lọt giữa 2 trụ Cầu Treo Đỏ (`CLOSEUP_r2` dòng 2) | Tọa độ `(-17,6, -8,2)` rơi vào khoảng hở giữa Trụ 1 và Trụ 2 theo tia nhìn nghiêng | Dời về đúng chân trước-trái của Tháp Kính tại `(-30,4, -1,8, z = 20,8 m)` (lộ đúng góc vai trái Trụ 1 như ảnh gốc, trả lại nhịp cáp cầu treo thoáng sạch 100%) |
| **B3** | Lòng phải Chảo Rada xuất hiện mảng đen tam giác (`CLOSEUP_r2` dòng 1) | Góc hộp đối trọng của `GAB_radar_pedestal` chọc nhẹ qua vỏ chảo tại `(-4,4, 15,6)` (chưa có cặp BVH `radar_dish_vs_pedestal`) | **Thêm test khóa cứng `radar_dish_vs_pedestal == 0` (`27/27` cặp BVH)**; đẩy tâm Chảo Rada ra `(-2,8, 13,6, 48,2)` nối bằng càng chữ U sau lưng chảo (vừa hết sạch vết đâm xuyên `0` va chạm, vừa khớp chồng khít `OVL` hơn nữa!) và nhuộm phong hóa xám ấm cho lòng chảo |
| **B4** | Bê tông thành lũy Khu 9 hơi xám trung tính đồng màu; nóc Boong-ke giáp thép thiếu 2 chụp thông gió gỉ | Vật liệu `_mat_bunker_concrete` ít bụi đất vàng xám hậu tận thế | Nâng cấp `_mat_bunker_concrete` thêm mạch khe co giãn ngang tối, vệt loang gỉ nâu & bụi tro vàng ấm dưới chân tường; dựng thêm **2 chụp thông gió nấm thép gỉ** trên vai nóc `GAB_armored_core` đúng y ảnh cận cảnh `03_fortress_core_and_radar.png` |
| **B5** | Chóp cổ tháp `GAB_skyscraper_artdeco` màu bê tông sáng trơn | Chóp trụ 12 cạnh dùng vật liệu bê tông sáng | Đổi cổ chóp sang kết cấu tháp giật 3 bậc đá xám sẫm + lồng thép Art Deco phong hóa ám khói khớp 1:1 ảnh gốc |


---

## 4. Vòng Tự Soi 3 (`final` — Jobs `#720–#726`), Đóng Gói Chính Thức (`#732–#733`) & `QA4_final`
- **Kiểm định vòng `final` (`CMP_final.png`, `OVL_final.png`, `TOP_final.png`, `REAR_final.png`, `CLOSEUP_1TO1_SHEET_final.png`):**
  - Toàn bộ 5 điểm lỗi `B1–B5` đã sạch 100%: lòng Chảo Rada Ø `14,0 m` trắng xám phong hóa hoàn toàn sạch vết đâm xuyên (`radar_dish_vs_pedestal = 0`), mặt lưng Chảo Rada có đủ 16 sống gân xuyên tâm + 2 vành thép đồng tâm + càng xoay chữ U; nhịp giữa 2 trụ Cầu Treo Đỏ thoáng 100%; các mỏm đá vách vực 9 cạnh bất đối xứng ăn nhập tự nhiên trên cả `TOP_final.png` và `REAR_final.png`; 2 chụp thông gió nấm gỉ và mạch bê tông phong hóa lên khối rõ ở zoom 1:1.
- **Đóng gói chính thức qua `GpuJobQueue`:**
  - `job #732` (`assemble_glb`, `VRAM peak = 2.138 MB`) + `job #733` (`render_preview_card`): xuất `E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer.glb` (`10,20 MB` JPEG+Draco, **`80.638` tam giác duy nhất / `135.140` tam giác instanced**, `86` objects).
  - Kiểm thử tự động sau đóng gói:
    - Bản thật (`test_singularity_grey_ash_buffer_real.py`): **`6/6 OK` (`0,006s`)** — `9/9` vật rắn chính `2-manifold` (`open_edges = 0`, `non_manifold_edges = 0`), `27/27` cặp `BVHTree.overlap == 0`, `walk_graph` 18 nút liên thông 100%, `0` vật thể bay lơ lửng, `0` cửa bị bịt.
    - Bản cơ khí (`test_singularity_grey_ash_buffer_mechanism*.py`): **`14/14 OK` (`0,058s`)** — `singularity_grey_ash_buffer_parts.py` nguyên vẹn 100%.
- **Nghiệm thu Sân Khấu 3D `akunarch.exe` (`QA4_final` an toàn song song qua `_qa4_stage.lock`):**
  - Đã reload WebGL, tắt `⊞ Thước`, bấm `Khung chuẩn` (`▲ 135.1k tris · 5 cụm`), chụp 4 góc `0°, 90°, 180°, 270°` với 4 mã SHA-256 hoàn toàn khác nhau:
    - `0°`: `22546e6c403da663a57457b6bf59888a33dab069840a68d08f5e7c9a38c1070d` (`572.909` bytes)
    - `90°`: `3dd2f589b052c3771eac772d39bfa25f674a8bb5bc8f35713fdafe38f0e9bad2` (`529.860` bytes)
    - `180°`: `31c6f1752c9632d3ec90f1ea4f906f5864e5644f24f519ef91356987b9450185` (`532.830` bytes)
    - `270°`: `6810502199db80b1d13737b58e3cb3a21ca0049d6a5ce1081ea113a4202eacb6` (`511.779` bytes)


---

## 5. Bảng Tự Chấm Trung Thực Cuối Cùng (`✅` Đạt Khớp · `🟡` Tinh Giản Có Chủ Đích · `❌` Lỗi Còn Tồn Tại)

| Hạng mục kiểm toán | Xếp loại | Đối chiếu thực tế với ảnh gốc `concept_house_e8_post_apoc_america_khu9_real_hero.jpg` |
|---|---|---|
| **1. Bệ địa chất xám tro `70 × 70 m` & Hẻm vực sông khô chữ S (`2-manifold`)** | ✅ | Đúc đặc kín khít (`open_edges = 0`, `non_manifold_edges = 0`), mặt cắt địa tầng đá trầm tích ngang đứt gãy 4 mặt không lặp sóng sin, 42 mỏm đá 9 cạnh vát tầng dọc vách hẻm vực và lòng sông đất nứt chân chim uốn đúng chữ S từ hậu cảnh ra góc trái tiền cảnh. |
| **2. Cầu Treo Thép Đỏ Golden Gate 2 trụ chữ H & hệ cáp catenary** | ✅ | Đủ 2 trụ chữ H cao thanh mảnh kiểu Art Deco thép đỏ gỉ, 2 cáp võng parabol chính neo mố hai đầu, 20 cặp dây treo thẳng đứng và giàn mắt cáo dưới gầm cầu nối liền mạch từ bờ phế tích sang Cổng Trái Pháo Đài (`walk_graph` thông suốt). |
| **3. Cụm cao ốc chọc trời đổ nát bờ trái & 8 đống đổ nát chuẩn hóa** | ✅ / 🟡 | Đủ Tháp kính vát kim tự 8 mặt tam giác ngược có hốc vỡ 3D lộ dầm chữ I, Cao ốc đá Art Deco vỡ sườn lộ khung thép, khung nhà bê tông cốt thép 7 tầng góc trái + sàn sập nghiêng, khung thép trung tầng và 8 cụm `e8a_rubble_pile_redo.glb` (`open_edges = 0`, `lean = 0,04°`). Chấm `🟡` trung thực theo **Ruling R1**: các mảng tường vỡ của 2 cao ốc là khối kiến trúc thủ tục sắc cạnh thay vì điêu khắc vi mô vụn nát từng viên gạch (đổi lại không bị chảy nhựa hay bệt đen như phôi TRELLIS). |
| **4. Thành lũy bê tông Khu 9, Boong-ke giáp thép đen, Chảo Rada Ø `14,0 m` & Vòm kính** | ✅ | Khối thành lũy bê tông vát nghiêng đại trụ chống liền mạch có gờ lan can `0,90 m`, Boong-ke trung tâm bọc giáp thép đen 16 sống gân dọc + dốc lên cửa chính + 2 chụp thông gió nấm gỉ, Chảo Rada Parabol Ø `14,0 m` (lòng chảo có Feed Horn 4 chân giằng, lưng chảo đủ 16 gân thép xuyên tâm + càng chữ U), 3 cột giàn ăng-ten viễn thông và Mái vòm kính khung thép `BLEND` bên cánh trái. |
| **5. Cánh phải: Bãi đáp trực thăng chữ `H`, Xe xúc vàng & 2 Tua-bin Điện Gió** | ✅ | Sân đáp trực thăng hạ vững trên bệ boong-ke bê tông vát đặc, sơn sắc nét vòng tròn + chữ **`H`** chuẩn tâm (**Ruling R2**), xe xúc lật công trình màu vàng có cần gầu răng thép nổi bật và 2 tua-bin điện gió 3 cánh cao vút (`z = 50,6 m` & `45,9 m`). |
| **6. Cầu Cạn Đường Sắt 5 trụ chữ H, Đoàn tàu bọc thép 3 toa & 2 Cổng Hầm sọc vàng – đen** | ✅ / 🟡 | Dầm hộp bê tông cầu cạn trên 5 trụ chữ H dẫn đoàn tàu bọc thép 3 toa chạy thẳng vào Cổng Hầm Trên sọc vàng – đen; ngay bên dưới là Cổng Hầm Đường Bộ Tầng Dưới sọc vàng – đen, tường chắn bê tông chữ L và 4 trạm gác nhỏ (`BVHTree.overlap == 0` trên toàn bộ `27/27` cặp). Chấm `🟡` nhỏ theo **Ruling R2**: tấm biển thép trên miệng hầm trên (`GAB_tunnel_sign_blank`) chủ động để trống `0` chữ để triệt tiêu chữ rác AI. |
| **7. Độ khớp chồng hình phối cảnh tổng thể (`OVL_final.png`)** | 🟡 | Bố cục tổng thể, đường chéo hẻm vực, cầu treo, cầu cạn, pháo đài và chảo rada ăn khớp chặt (`RMS = 14,18 px` trên 28 mốc); riêng ảnh concept 2D gốc có độ bẻ phối cảnh đa điểm nhẹ ở các đỉnh tháp rìa xa nên trên `OVL` bằng 1 camera vật lý thực tồn tại độ lệch viền vài pixel ở chóp tháp hậu cảnh. |
| **8. Lỗi kỹ thuật / hở lưới / xuyên khối / lơ lửng (`❌`)** | ✅ (`0` lỗi `❌`) | `0` cạnh hở trên toàn bộ 9 vật rắn khóa kín, `0` mặt xuyên nhau trên `27/27` cặp BVH, `0` vật thể bay lơ lửng, `80,6k / 135,1k` tam giác (`<= 600k`), mặt lưng `REAR_final` và 4 góc `QA4_final` trên `akunarch.exe` hoàn chỉnh 360°. |


---

## 6. Đại Cải Tổ `v2` Theo Phản Hồi Kiến Trúc – Chiến Trường Của Tác Giả (`v2_r1 → v2_final`, Jobs `#803–#825`)

### 6.1. Chẩn đoán gốc rễ các bất cập của `v1` (khi soi trên góc `TOP` và đối chiếu ảnh gốc)
1. **Lỗi logic địa chất & Cầu Treo vô nghĩa ở `v1`:** Trong `v1`, hẻm vực sông khô bị viết theo hàm `X(Y)` chạy dọc hướng Bắc và bị các thềm san nền công trình lấp liền ở đoạn `Y = +2..+22`, tạo cầu đất rộng 20 m nối thẳng cụm cao ốc vào pháo đài; đồng thời cả hai đầu Cầu Treo Đỏ đều nằm cùng một phía bờ sông nên cây cầu mất hoàn toàn ý nghĩa công năng khi nhìn từ trên đỉnh (`TOP`).
2. **Rãnh dốc thẳng tắp giả tạo cạnh Cầu Cạn Đường Sắt:** Biên `low_yard_x` chạy song song trục `Y` tạo vệt nâu thẳng như kẻ thước dọc theo đoàn tàu.
3. **Thiếu chất hậu tận thế & chiến sự liên miên:** Mặt đất xám sáng trống trải, 8 đống đổ nát xoay cùng một góc `41,8°`, mảng sập là tấm chữ nhật phẳng kèm 2 thanh thẳng song song, thiếu công trường gia cố vỏ giáp và phòng tuyến chống tăng dưới thung lũng.

### 6.2. Rulings & Giải pháp kỹ thuật triệt để ở `v2` (`CMP_TOP_v1_vs_v2.png`)
- **Ruling R3 (Hệ thống Hẻm Vực Đứt Gãy Chữ Y chia cắt vật lý 100% — `0` cầu đất nối tắt):**
  - Thiết kế lại địa hình theo ảnh phóng đại `1:1` (`zoom_canyon_bridge_logic.png`): **Sông Khô Chính** đi từ vách cắt Nam `(X = +9,8, Y = -35,0)` uốn qua gầm nhịp chính **Cầu Treo Thép Đỏ Golden Gate** theo phương **vuông góc (`~85°`)** tại `(-8,8, -16,8, z = 3,76 m)` rồi thoát hẳn ra vách cắt Tây `(X = -35,0, Y = -14,2)` ngay sau lưng nhà bê tông sập 7 tầng (dưới sông còn trơ lại 2 mố cầu bê tông cũ đã bị đánh sập).
  - **Nhánh Khe Vực Đứt Gãy Phía Bắc** tách mượt từ khúc cua `(-15,8, -14,8)` uốn lượn sâu `16 m` giữa Đảo Cao Ốc Đổ Nát và Thành Lũy Khu 9 rồi thoát hẳn ra vách cắt Bắc `(X = -21,2, Y = +35,0)`; kết nối duy nhất sang Đảo Cao Ốc là **Cầu Giàn Thép Công Binh Warren (`GAB_north_rift_truss_bridge`)**.
  - Khóa vĩnh viễn bằng bài kiểm thử **`test_07_canyon_completely_severs_islands_requiring_bridges`** (`main_river_max_floor_z = 4,34 m <= 5,2 m`, `north_rift_max_floor_z = 6,43 m <= 7,2 m`).
- **Ruling R4 (Tái thiết toàn diện chất Hậu Tận Thế & Công Trường Thời Chiến Khu 9):**
  - **Phế tích đô thị bị oanh tạc:** Khung nhà 7 tầng góc trái bị bom thổi bay góc Đông-Nam tầng 5–7, cốt thép chờ uốn cong tua tủa và 3 mảng sàn bê tông pancake đổ sập chồng chéo; giữa 2 cao ốc là 3 mảng mặt dựng gãy răng cưa đè chéo, dầm chữ I vương vãi đa góc, dải bê tông Jersey, chướng ngại vật chống tăng chữ X (`Czech Hedgehogs`), xác xe cháy rụi và 8 cụm đổ nát xoay 8 góc tự nhiên khác nhau (`test_05` khóa `>= 6` góc xoay riêng biệt).
  - **Công trường gia cố & Hỏa lực Khu 9:** Đại thành lũy bê tông xám chì ám khói khép liền mạch hai bên Cổng Tây; dựng **giàn giáo ống thép 3 tầng có sàn gỗ công tác** đang vá vết pháo kích trước đại lô cốt trung tâm, **cần cẩu xoay công binh màu vàng (`GAB_fortress_construction_rig`)** đang cẩu dầm chữ I cạnh xe ủi vàng, và **ụ pháo phòng thủ nòng đôi bọc giáp (`GAB_fortress_aa_turret`)** trên sàn thượng nóc Hầm Đường Sắt khớp `1:1` với `zoom_fortress_warzone.png`.
  - **Thung lũng tiền tuyến:** Xóa rãnh thẳng nhân tạo, thay bằng vách đá Escarpment Đông – Tây gồ ghề tự nhiên hạ từ cao nguyên Khu 9 xuống thung lũng `z ~ 7,8 m` (làm rõ 100% lý do Cầu Cạn 5 trụ chữ H phải nâng đoàn tàu bọc thép có lưỡi cày mìn & ụ súng nóc ở cao độ `15,2 m`); bên dưới dựng tường chắn chống tăng bê tông cốt thép lòi sắt rỉ ngang suốt thung lũng kèm cổng kiểm soát, hàng chướng ngại vật chữ X, hố đạn pháo, xác thiết giáp 8 bánh (`8x8 APC`) cháy đen và xe tải quân sự trúng pháo.
- **Tự soi và sửa sạch từ `v2_r1` sang `v2_final`:**
  1. Khử triệt để vân sóng sin lặp da ngựa vằn trên `_mat_ash_wasteland` bằng tổ hợp 2 map đá `PolyHaven` xoay chéo phi tuần hoàn + nâng lưới địa chất lên `192 × 192` (`C1–C2`).
  2. Uốn cong 4 đoạn theo đúng mặt parabol cho 16 sống gân mặt lưng Chảo Rada để `0%` xuyên qua lòng chảo lõm phía trước, đồng thời cho 16 sống gân giáp thép ôm sát độ nghiêng thân Boong-ke (`D1–D2`).
  3. Lùi cụm Boong-ke & Tháp Rada về `(-2,2, 18,4)` mở rộng sân công trường tiền tiêu và nâng tương phản 12 dải cửa sổ dọc của Cao ốc Art Deco (`C3–C4`).
- **Kết quả đóng gói chính thức `v2` (`job #823` + `#825`) & `QA4_final`:**
  - File chính thức: `clockwork/singularity-grey-ash-buffer.glb` (`10,14 MB` JPEG+Draco, **`109.226` tam giác duy nhất / `163.728` tam giác instanced**, `89` objects, `VRAM peak = 1.497 MB`).
  - Kiểm thử tự động: **`7/7 OK`** (Bản thật, `33/33` cặp `BVHTree.overlap == 0`) + **`14/14 OK`** (Bản cơ khí).
  - Mã SHA-256 `QA4_final` mới trên `akunarch.exe` (đã tắt `⊞ Thước`): `0° = 92256702da9857b6...`, `90° = 3aa17ccdd3bd55e6...`, `180° = 3414355a543b176a...`, `270° = df12832fc4fd2e97...`.


---

## 7. Nâng Cấp Cơ Khí – Hỏa Lực `v3` Theo Phản Hồi Của Tác Giả (`Jobs #843–#880`)

### 7.1. Ghi nhận yêu cầu tinh chỉnh `v2 → v3`
- Tác giả đánh giá bố cục tổng thể, địa chất cầu cống và chất chiến trường hậu tận thế của `v2` **"nhìn chung là ổn"**, chỉ yêu cầu xử lý dứt điểm 2 điểm:
  1. Dàn xe cơ giới ở `v2` còn sơ sài kiểu khối hộp ("nhìn hơi phèn, không giống thật").
  2. Bổ sung thêm các **ụ súng và lô cốt phòng thủ** khóa chặt các hướng tiếp cận.

### 7.2. Ruling `R5` & Chi tiết thi công cơ khí – quân sự tỷ lệ thật (`MACRO_VEHICLES_AND_DEFENSES_v3.png`)
- **Ruling R5 (Chuẩn hóa lốp cao su gai địa hình 3D, khung gầm thủy lực – giáp nghiêng V-hull & lưới hỏa lực chéo Lô cốt – Ụ pháo):**
  - **Vật liệu lốp cao su lưu hóa `_mat_tire_rubber` & cụm bánh `_add_heavy_offroad_wheel`:** Bổ sung PBR cao su đen nhám bám bụi tro (`roughness = 0,84–0,96`, `metallic = 0,0`), vành lốp tròn `18–20` cạnh vát vai + `14–16` múi gai địa hình 3D đúc nổi + mâm thép âm lòng + bầu cầu vi sai hành tinh (thay thế triệt để bánh hộp chữ nhật cũ, chỉ tăng thêm `~13,6k` tam giác toàn cảnh).
  - **4 xe cơ giới & thiết giáp tỷ lệ 1:35 (`GAB_vehicle_0..3`) + nâng cấp xác bán tải đầu cầu:**
    1. `GAB_vehicle_0` (`(3,6, 9,4)` sân Khu 9): **Đại xa xúc lật công binh bọc giáp `CAT 988K / D9`** với 4 lốp gai lớn 20 cạnh, dè chắn bùn thép vát, nắp capo tản nhiệt nghiêng, đối trọng đúc sau, ống xả đứng có nắp che mưa, buồng lái khung lồng chống lật `ROPS` 4 trụ rỗng 3D, cặp ty ben thủy lực mạ bạc, đòn khuỷu chữ Z (`Z-bar bellcrank`) và gầu xúc đá cong đúc 7 răng thép.
    2. `GAB_vehicle_1` (`(24,4, -0,6)` sau Tường Chắn): **Thiết giáp 8 bánh `8×8 Stryker / BTR-82 IFV` trúng đạn** với 8 bánh gai địa hình (bánh phải số 2 bị mìn thổi nghiêng `18°`), thân thuyền giáp nghiêng `V-hull` 6 tiết diện, kính tiềm vọng lái xe, 10 khối giáp phản ứng nổ `ERA`, tháp pháo 8 cạnh xoay chéo, pháo tự động `30 mm` có loa giảm giật & 4 ống phóng lựu khói.
    3. `GAB_vehicle_2` (`(23,4, -18,6)` đường tiếp cận Nam): **Xe tải quân sự bọc thép 6 bánh `6×6 Oshkosh / HEMTT Gun-Truck`** có 2 cầu sau đôi, sát-xi dầm chữ C, thùng dầu hông, cản thép trước, kính chắn đạn đôi âm hốc, tháp súng máy nóc `.50 cal` có khiên chắn xạ thủ và thùng hàng thép dập gân kèm khung kèo bạt cong gãy.
    4. `GAB_vehicle_3` (`(-6,4, 8,6)` sân Tây Khu 9): **Xe thiết giáp bánh xích công binh – cảnh giới** có 2 dải xích oval khép kín, 5 bánh tỳ + bánh sao chủ động + bánh dẫn hướng mỗi bên, váy chắn bùn bọc thép, lưỡi ủi thủy lực trước, pháo đôi `25 mm` & bệ 4 ống tên lửa.
  - **3 Lô cốt bê tông 8 cạnh (`GAB_pillbox_0..2`) & 5 Ụ pháo phòng thủ (`GAB_gun_turret_0..3` + nâng cấp `GAB_fortress_aa_turret`):**
    1. `GAB_pillbox_0` (`(18,7, -3,4)` khóa Cổng Tường Chắn) & `GAB_pillbox_1` (`(25,2, -22,2)` khóa cửa ngõ đường bộ Nam): Lô cốt bê tông cốt thép 8 cạnh có mũ bê tông chống pháo kích nhô diềm, khe bắn bậc thang chống đạn nảy, nòng đại liên đôi vươn khỏi lỗ châu mai, cửa thép chống nổ phía sau & vòm súng máy quan sát trên nóc.
    2. `GAB_pillbox_2` (`(-9,2, -1,2)` mép vực Cổng Tây): Lô cốt kè bao cát trên nóc chĩa thẳng đại liên đôi dọc suốt mặt Cầu Treo Đỏ Golden Gate.
    3. `GAB_gun_turret_0` (`(29,4, -3,8)` dưới thung lũng): Công sự vòng tròn bê tông – bao cát xanh ô-liu đặt **pháo phòng không – mặt đất nòng đôi `ZU-23-2` (`23 mm`)** trên giá chữ thập 4 chân có khiên thép & 2 hộp tiếp đạn tròn.
    4. `GAB_gun_turret_1` (`(0,4, 3,8)` trên nóc đại trụ `bastion_1` sát Cổng Tây): **Ụ pháo xoay 6 nòng Gatling tự động kiểu `Phalanx CIWS`** có vòm Rada trắng xám tìm-bám mục tiêu.
    5. `GAB_gun_turret_2` (`(-9,2, 5,6)` trên nóc `bastion_0`): **Tháp súng máy nòng đôi bọc giáp** khóa thẳng Cầu Giàn Thép Khe Vực Bắc.
    6. `GAB_gun_turret_3` (`(5,6, 4,0)` trên nóc `bastion_2` trung tâm): **Tháp pháo đài vát cạnh tàng hình `105 mm`** có bầu hút khói đầu nòng, loa giảm giật & cụm quang điện tử ngắm bắn.
    7. Nâng cấp `GAB_fortress_aa_turret` (`(19,4, 14,8)` trên nóc Hầm Đường Sắt): Bổ sung thành bệ bê tông 8 cạnh bảo vệ, bình thu lùi đôi trên thân pháo, bệ 4 đạn tên lửa phòng không hông & chảo Rada điều khiển hỏa lực trên nóc.

### 7.3. Kết quả đóng gói chính thức `v3` (`job #879` + `#880`), Kiểm thử `21/21` & `QA4_final`
- **File chính thức `v3`:** `E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer.glb` (`10,35 MB` = `10.849.124` bytes JPEG+Draco, **`122.886` tam giác duy nhất / `177.388` tam giác instanced**, `97` objects, `VRAM peak = 1.921 MB`).
- **Kiểm thử tự động sau đóng gói:**
  - Bản thật (`test_singularity_grey_ash_buffer_real.py`): **`7/7 OK` (`0,008s`)** — mở rộng khóa cứng lên **`38/38` cặp `BVHTree.overlap == 0`** (bao gồm toàn bộ `pillboxes`, `gun_turrets` vs `geo`, `bastions`, `blast_wall`, `vehicles`, `props`), `0` vật thể bay lơ lửng (`bastion_0..2` tích hợp vào `SUPPORT_SURFACES` đỡ chuẩn xác 3 ụ pháo tầng cao).
  - Bản cơ khí (`test_singularity_grey_ash_buffer_mechanism*.py`): **`14/14 OK` (`0,064s`)**.
- **Nghiệm thu Sân khấu `akunarch.exe` (`QA4_final` `v3`, tắt `⊞ Thước`, `▲ 177.4k tris · 5 cụm`):**
  - `0°`: `f74d46858d6a770a23fd...` (`572.958` bytes)
  - `90°`: `f06e4ae8691dde24...` (`540.944` bytes)
  - `180°`: `b7a20a15aeb6c35d...` (`527.780` bytes)
  - `270°`: `d7d438f212a09bf7...` (`510.041` bytes)


---

## 8. Chuẩn Hóa Chiến Thuật Đường Bắn Tường Chắn & Lưới Phòng Không Đa Tầng `v4` (`Jobs #927–#939`)

### 8.1. Tự phê bình lỗi chiến thuật của `v3` từ ảnh chụp góc nghiêng của tác giả
1. **Lỗi đường bắn sau tường chắn ở `v3`:**
   - Ụ `ZU-23-2` (`GAB_gun_turret_0`) đặt dưới đất (`z = 8,28 m`) sát ngay sau lưng bức Tường Chắn cao `2,85–3,05 m` (`Y = -6,50`) làm hai nòng pháo chĩa thẳng vào lưng tường bê tông, mất `100%` tầm bắn thẳng mặt đất và bị vách núi che nửa bầu trời.
   - Lô cốt `GAB_pillbox_0` đặt lùi ở `(18,7, -3,4)` bị cánh trái Tường Chắn và trụ Cầu Cạn che khuất góc bắn chéo; Lô cốt `GAB_pillbox_1` đặt ở `(25,2, -22,2)` bị kẹp sau lưng nhà trạm gác `shack_0` làm mất hơn nửa góc quét hướng Nam; ụ `CIWS Phalanx` (`GAB_gun_turret_1`) ở `(0,4, 3,8)` chúc nòng `-4,5°` xuống dưới thay vì ngóc canh không phận.
2. **Thiếu khẩu đội Tên lửa Phòng không tầm trung – cao (`SAM Battery`):** Căn cứ Rada chiến lược Khu 9 ở `v3` mới chỉ có pháo điểm tầm gần, chưa có bệ phóng tên lửa phòng không chuyên dụng và đài Rada mảng pha điều khiển hỏa lực.

### 8.2. Ruling `R6` — Lưới Lửa Phòng Tuyến 2 Tầng Cao-Thấp & Hệ Thống Phòng Không 3 Tầng (`MACRO_AIR_DEFENSE_AND_WALL_FIX_v4.png`)
- **Ruling R6 (Tích hợp Lô cốt trực tiếp lên tuyến Tường Chắn, dựng Đài Tháp Bê Tông nâng pháo vượt tường +2,8 m & thiết lập Hệ thống Phòng không 3 tầng khóa cứng bằng `BVHTree.ray_cast` 3D trong `test_08`):**
  1. **Tái cấu trúc Phòng tuyến Thung lũng Tiền tuyến đúng học thuyết công sự quân sự (`2-Tier Grazing & Overwatch Fire`):**
     - **Lô cốt tích hợp liền tuyến tường chắn (`GAB_pillbox_0` tại `(25,95, -6,80)`):** Mở đúng khoang tường `X = [24,20..27,70]` để đặt Lô cốt 0 nằm **ngay trên tuyến Tường Chắn**, mũi lỗ châu mai và cặp đại liên thò hẳn ra phía trước mặt tường (`Y ~ -8,9`), quét quạt `180°` dọc mặt đường nhựa mà `0%` bị tường che, cửa thép sau lưng mở an toàn vào sân trong; đồng thời đục **lỗ châu mai ngang xuyên tường + bục đứng chiến đấu bê tông** ở các nhịp tường hai bên.
     - **Lô cốt mũi nhọn tiền tiêu (`GAB_pillbox_1` tại `(24,80, -31,40)`):** Đẩy lên đứng **trước** toàn bộ dãy nhà gác (`shack_0` lùi về `(29,2, -25,4)`), khóa trực diện cửa ngõ phía Nam tạo lưới lửa chéo chữ L với Lô cốt 0.
     - **Đài Tháp Pháo Bê Tông Cốt Thép Cao Điểm (`GAB_flak_watchtower` cao `3,86 m` tại `(29,80, -3,10)`):** Dựng đài tháp bê tông 4 trụ chống vát có cầu thang sắt phía sau để nâng ụ **`ZU-23-2` (`GAB_gun_turret_0`)** lên sàn `z = 12,10 m` (**cao hơn đỉnh Tường Chắn `+1,10 m`, đầu nòng ở `z = 13,8 m` vượt đỉnh tường `+2,8 m`**), vừa bắn yểm trợ tầng 2 vượt qua đầu tường chắn vừa ngóc `+18°` canh bầu trời thấp.
  2. **Thiết lập Hệ thống Phòng không Đa tầng (`3-Layer Integrated Air-Defense System`):**
     - **Tầng 1 — Tầm trung / Tầm cao (`2 Khẩu đội Tên lửa Phòng không SAM 4 ống phóng` + `Đài Rada Mảng pha`):** Dựng **`GAB_sam_launcher_0` (`(25,60, 16,80, z = 22,20 m)` trên thềm cao vách Đông)** và **`GAB_sam_launcher_1` (`(-12,40, 12,80, z = 22,80 m)` trên thềm phẳng cánh Tây, `9/9` điểm đế phẳng `22,80 m`)** kiểu `Patriot PAC-3 / NASAMS` với bệ 8 cạnh, 4 chân chống thủy lực chữ X, ty ben nâng đôi ngóc **`+40° / +42°` lên bầu trời**, 4 ống phóng hộp vuông dài `4,25 m` có đai gân chịu lực & viền sọc vàng – đen (1 ống mở nắp lộ chóp nón tên lửa đánh chặn trắng), đi kèm **Đài Rada Mảng Pha Điều Khiển Hỏa Lực `GAB_sam_radar_unit` (`AN/MPQ-65`)** mặt phẳng nghiêng `+26°` có thanh `IFF` đặt trên thượng đài `bastion_9` (`(17,60, 22,30, z = 23,63 m)`).
     - **Tầng 2 — Tầm ngắn điểm cao (`Pantsir-S1` & `CIWS Phalanx`):** Nâng cấp `GAB_fortress_aa_turret` (`(18,8, 15,45)`) thành tổ hợp pháo – tên lửa phòng không kiểu `Pantsir-S1` với 2 pháo `30 mm` ngóc **`+36°`**, **12 ống phóng tên lửa đánh chặn (`2 × 6`)** ngóc **`+38°`** hai bên má tháp, Rada sục sạo thanh ngang quay trên đỉnh & chảo Rada bám bắt mặt trước; đồng thời chỉnh ụ **`CIWS Phalanx` (`GAB_gun_turret_1` tại `(0,7, 3,6)`, hướng `-82°` thoáng vòm Cổng Tây)** thành bó 6 nòng xoay `20 mm` rời ngóc **`+32°`** lên bầu trời.
  3. **Khóa toán học vĩnh viễn bằng `test_08_layered_air_defense_and_unobstructed_firing_arcs`:** Dùng `BVHTree.ray_cast` 3D bắn thử thực tế từ đầu nòng/ống phóng của toàn bộ `10/10` lô cốt, đài `ZU-23-2` (cả tia chúc vượt tường lẫn tia ngóc phòng không), `CIWS`, `Pantsir` và 2 bệ `SAM` → xác nhận **`blocked_firing_arcs == []` (`0` vật cản che khuất đường bắn)**.

### 8.3. Kết quả đóng gói chính thức `v4` (`job #927` + `#928`), Kiểm thử `22/22` & `QA4_final`
- **File chính thức `v4`:** `E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer.glb` (`10,39 MB` = `10.895.912` bytes JPEG+Draco, **`125.978` tam giác duy nhất / `180.480` tam giác instanced**, `101` objects, `VRAM peak = 2.840 MB`).
- **Kiểm thử tự động sau đóng gói:**
  - Bản thật (`test_singularity_grey_ash_buffer_real.py`): **`8/8 OK` (`0,009s`)** — **`42/42` cặp `BVHTree.overlap == 0`**, **`blocked_firing_arcs == []`**, **`floating_items == []`**.
  - Bản cơ khí (`test_singularity_grey_ash_buffer_mechanism*.py`): **`14/14 OK` (`0,065s`)**.
- **Nghiệm thu Sân khấu `akunarch.exe` (`QA4_final` `v4`, tắt `⊞ Thước`, `▲ 180.5k tris · 5 cụm`):**
  - `0°`: `30e554a95f99994b...` (`573.911` bytes)
  - `90°`: `e431016516782160...` (`542.076` bytes)
  - `180°`: `9b2bbbc64c271df9...` (`528.688` bytes)
  - `270°`: `67dc55690e0a73e2...` (`511.782` bytes)


---

## 9. Dựng Mới Bản Cơ Khí Chuyển Động Công Nghiệp Hạng Nặng (`Chế độ C — horological_idle`, `v1 → v2 → final`, `2026-12-08`)

### 9.1. Đo Lưới Ảnh Concept Cơ Khí Gốc & Giải Khớp Camera Cơ Khí Độc Lập (`Bước 1`)
- **Ảnh gốc:** `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e8_post_apoc_america_khu9_clockwork_hero.jpg` (`1024 × 1024`). Đã dựng lưới tọa độ `50 px / 100 px` (`concept_mech_grid.png`) và 4 khung phóng đại `crops_mech/c1..c4.png`.
- **Khớp Camera cơ khí riêng (`camfit_mech.py`):** Tách bạch thành hộp bệ `[-35..+35 m]` (`Z_BOT = -2,20 m` đồng bộ chuẩn cao độ bề mặt Bản thật v4) và gờ phào diềm đồng nhô `+0,685 m`, giải trên `14` mốc cứng đạt **`Unweighted RMS = 5,14 px <= 6,0 px`** (`az = -47,84°, el = 23,31°, D = 180,09 m, lens = 61,34 mm`), lưu tại `singularity-grey-ash-buffer_mechanism.camera.json`.

### 9.2. Rulings Kỹ Thuật – Mỹ Thuật Xuyên Suốt 3 Vòng Tự Soi (`v1 → v2 → final`, Jobs `#1599–#1631`, `slug = null`)
- **Ruling M1 (Kết cấu Tấm Địa Hình Giáp Thép Đúc Đặc Trên Hộp Bệ Mở Hốc `Terrain-Over-Gearbox 2-Manifold`):**
  - Đúc `CW_armored_canyon_terrain` thành vỏ tấm thép phay – đồng thiếc dày `0,72 m` khép kín `100%` (`open_edges = 0`, `non_manifold_edges = 0`, bảo toàn nguyên vẹn Hẻm Vực Đứt Gãy Chữ Y chia cắt hoàn toàn các đảo `main_river_max_floor_z = 4,306 m <= 5,2 m`, `north_rift_max_floor_z = 6,380 m <= 7,2 m`), để dành khoang máy rỗng cao thoáng xuống `Z = -2,20 m` bên dưới `CW_chassis_body` cho `4` khoang đại bánh răng truyền động hở, `8` mũi khoan công binh `2-flute double-helix auger` (`CW_chassis_auger_L0..R1`), `3` đường ống thủy lực đồng đỏ chữ U lồng nhau (`CW_copper_conduits`), con lắc đồng lớn `CW_pendulum` và `4` bảng đồng trơn `0` chữ (`CW_blank_plaques`).
- **Ruling M2 (Kế thừa 100% Tinh Hoa Quân Sự Bản Thật v4 & Cơ Khí Hóa Đa Tầng `72` Node Chuyển Động `0` Giật):**
  - Giữ trọn phòng tuyến 2 tầng cao-thấp (`CW_blast_wall` + lô cốt tích hợp liền tuyến `CW_pillbox_0` + `CW_pillbox_1..2` + đài tháp `CW_flak_watchtower` cao `3,86 m` nâng `CW_zu23_flak_turret` vượt tường `+2,8 m`), lưới phòng không 3 tầng (`CW_sam_launcher_0..1`, đài Rada mảng pha `AN/MPQ-65` `CW_sam_radar_turret`, tổ hợp `CW_aa_pantsir_turret` + `CW_pantsir_search_radar`, ụ `CW_ciws_phalanx_turret` + bó 6 nòng xoay `CW_ciws_gatling_barrels` ngóc `+32°`) và `4` xe cơ giới bọc giáp tỷ lệ `1:35` (`CAT 988K`, `8×8 Stryker`, `6×6 Gun-Truck`, `Tankette bánh xích`), khóa cứng bằng `BVHTree.ray_cast` đạt **`blocked_firing_arcs == []`**.
  - Nâng Lõi Pháo Đài Khu 9 (`CW_armored_core`) thêm `+2,60 m` kèm `16` đại sống gân giáp thép tôi xanh vát vai để lắp **Đại Vành Bánh Răng Hành Tinh `136` răng (`CW_g_core_planetary_ring`, nhô lộ sáng `+0,766 m`)**, **Rô-to Tuabin Năng Lượng Lõi `16` cánh đồng (`CW_core_power_turbine`)** quay ngược chiều cùng `2` Tuabin Quạt Hút Nóc (`CW_core_vent_turbine_0..1`), **Chảo Rada Parabol Đồng `Ø 14,0 m` (`CW_radar_azimuth_yoke`)** quét phương vị `±15°` tích hợp vành bánh răng đồng tâm lòng chảo `CW_radar_inner_gear_ring` xoay tròn `360°`, và Tháp Chọc Trời Khung Cơ Khí Trái (`CW_skyscraper_spire_frame`) mở toang khoang giữa `0,22..0,74` phơi lộ `3` bánh răng đồng `CW_g_spire_0..2` cùng trục mũi khoan lõi `CW_spire_core_auger`.
  - Mọi node quay tròn (`47` bánh răng + `9` mũi khoan `2-flute` + `9` rô-to/rada/tuabin) chạy số nguyên vòng và mọi node quét/lắc (`9` tháp pháo/chảo rada + `1` con lắc) chạy hàm cosin chẵn chu kỳ trong `idle = 8,0 s @ 24 fps` → **`seam_error = 0,000° / 0,000 mm` (`0` giật nối vòng)**.
- **Ruling M3 (`v1 → v2` — Khử kẻ ô địa hình, mở góc mũi trước phơi Bánh Đà Ống Chỉ & chuẩn hóa ma trận tiếp tuyến giáp chân/cổ Tháp Khung):**
  - Bỏ lưới `grid_n` trên địa hình & vách đá, nâng Mái Vòm Kính Hổ Phách `CW_observatory_dome` (`alphaMode = BLEND`) thêm `+4,20 m` lộ rõ trên vai trái Lõi Khu 9, mở thoáng trụ góc mũi trước `(+35, -35)` khoe trọn đôi Bánh Đà Ống Chỉ Đồng `CW_g_front_spool_bot/top`, và dựng trực tiếp ma trận tiếp tuyến `(tang, n_out, u_up)` cho 8 tấm giáp chân – cổ `CW_skyscraper_spire_frame` kết hợp đặt `g_spire_0..2` tại `Z = (31,40; 35,40; 39,20 m)` triệt tiêu hoàn toàn va chạm BVH.
- **Ruling M4 (`v2 → final` — Bảng màu Đồng Thiếc Cổ / Thép Chì Phay đối lập Thép Tôi Xanh Lõi Khu 9, vuốt mượt địa hình & gờ kênh sông `2-manifold`, đẩy Đoàn Tàu Hơi Nước Bọc Giáp ra giữa Cầu Cạn & dựng Tường Thành Bậc Thang Khảm Thanh Răng):**
  - Bật `smooth = True` trên mặt trên `CW_armored_canyon_terrain` (giữ phẳng sắc cạnh mép cắt `±35 m`) và đúc liền dải gờ kênh sông `CW_steel_river_channel` bằng `rp._add_closed_loft`, xóa sạch 100% sọc bóng nắng răng cưa trên `OVERHEAD_mech_final.png`; chuyển nền boong & pháo đài sang thép chì ấm – đồng thiếc cổ, giữ màu thép tôi xanh Prussian đặc trưng riêng cho Lõi Khu 9, Tháp Rada, Tháp Khung Cơ Khí và Đoàn Tàu đúng y tranh gốc.
  - Dịch Đoàn Tàu Hơi Nước Bọc Giáp 3 Toa (`CW_diesel_train`) cùng `CW_train_roof_turret` và cặp bánh đà `g_train_drive_0..1` thêm `Δy = -4,20 m` ra chính giữa cầu cạn, khảm `5` đai đồng vàng quanh bầu nồi hơi, ống khói loe đồng, đèn pha đôi và ống hơi đồng đỏ bên hông; đồng thời bổ sung tường thành bậc thang + `3` trụ chống khảm thanh răng đồng `CW_front_cliff_retaining_wall` ôm vách đá mặt tiền Khu 9 và cặp tháp kim thu phát cao `62,2 m` phía sau Chảo Rada.

### 9.3. Đóng Gói Chính Thức (`Job #1636`), Kiểm Thử Hồi Quy `45/45` Xanh `100%` & Nghiệm Thu `QA4 + MOTION` Trên `akunarch.exe`
- **File chính thức:** `E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer_mechanism.glb` (**`3,87 MB` = `4.052.908` bytes `JPEG + Draco`**, **`401.578` unique tris / `456.080` instanced tris `<= 900.000`**, `73` cụm, `VRAM peak = 2.199 MB`, `SHA-256 = f76d5e99672abd7078dd1459d16bf111119bf89a2f52f8d7aa5323fb09b3af69`; **chưa chạy `KTX2`** đúng luật).
- **Bảo toàn tuyệt đối Bản thật v4:** Toàn bộ `12` job render phụ (`#1599–#1602`, `#1616–#1619`, `#1628–#1631`) truyền `slug = null`; `singularity-grey-ash-buffer.glb` giữ nguyên `100%` mã băm `SHA-256 = f92426748a80bc8e01b302a01861b8d31c75cd42ec726599e3131ebd59ab76a8` và `singularity-grey-ash-buffer_preview_1080p.png` giữ nguyên `SHA-256 = 51820d34ec0c0099cfcecf6b0eb8c7377b524b148cb689c7e8ce9ce2947125a4`.
- **Kiểm thử tự động (`45/45 OK`):**
  1. Bản thật v4 (`test_singularity_grey_ash_buffer_real.py`): **`8/8 OK` (`0,009s`)**.
  2. Bản cơ khí E8-A (`test_singularity_grey_ash_buffer_mechanism*.py`): **`13/13 OK` (`0,019s`)** — `11/11` khối đặc chính + `47/47` bánh răng + `9/9` mũi khoan đạt `2-manifold` (`open_edges = 0`, `non_manifold_edges = 0`), `gear_wall_overlaps == []`, `dynamic_scan_overlaps == []`, `blocked_mouths == []`, `blocked_firing_arcs == []`, `out_of_tray == []`.
  3. Lõi cơ khí chung (`test_mechanism*.py`): **`24/24 OK` (`4,830s`)**.
- **Nghiệm thu trực tiếp trên sân khấu WebGL `akunarch.exe` (tắt `⊞ Thước`, đóng ngăn kéo `.glb`, `▲ 456.1k tris · 73 cụm`):**
  - `QA4_mech_final` (`4` mã băm SHA-256 hoàn toàn khác nhau):
    - `0°`: `2c8e6158726f192d4d4c1b47bc8e698cbf01261e4e57483093f040efd69192c2` (`528.865` bytes)
    - `90°`: `3e99e12e8c6ed4d65129ab99a26c7d08be248c9e1aee676f2955a202d56ad0c6` (`487.261` bytes)
    - `180°`: `0eb87d2218d45927ad4cd1d42e6f453288dacd2e73635649c788e5d34814ead9` (`477.771` bytes)
    - `270°`: `95e6702327d1831b1e8636d67dc044b4f514915fd34aedcc32a0275c83ca6ff9` (`476.229` bytes)
  - `MOTION_idle_proof.png` (`seek(0.0s / 1.3s / 3.3s)`, `3` mã băm SHA-256 khác nhau: `f12e9c7d4993aa8b...`, `38bb2d60067b6c82...`, `f576a30614864946...`): **`changed_px = 10.560`**, **`max_delta = 243,00`**.
