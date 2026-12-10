# Nhật ký chạy phiên — Dựng Lại Bám Sát 1:1 Concept Bản Cơ Khí Chuyển Động A3 Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda (`behadona-nilanda`, Chế Độ C `v2`)

- **Ngày:** `2026-12-07`
- **Agent:** `Antigravity`
- **Chế độ:** `/lam-lai-cong-trinh a3_behadona_nilanda` — **Chế độ C `v2`: Đập đi dựng lại toàn diện bám sát `1:1` từng chi tiết ảnh gốc** [concept_house_a3_behadona_nilanda_clockwork_hero.jpg](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_a3_behadona_nilanda_clockwork_hero.jpg) (`1376 × 768`), bảo toàn tuyệt đối 100% Bản thật `behadona-nilanda.glb` (`SHA256 = A943812B5F83A8B7F0B747CBC24756C98045BCB7D680B78045769FDFD7FB3ADA`) và `behadona-nilanda_preview_1080p.png` (`slug = null` trên toàn bộ job render nháp).

## 1. Các Hạng Mục Đập Đi Dựng Lại Chuẩn 1:1 Theo Phản Hồi Của Tác Giả (`Rulings CW-A3-01..06`)

1. **`Ruling CW-A3-01` & `CW-A3-02` (Vách Trụ Giáp Hình Thang Phẳng Vát Vai `45°` + Quần Thể Ghềnh Đá Đa Diện Kim Khí `Low-Poly` & Bảng Màu Đồng Cổ Ấm):**
   - Chuyển toàn bộ chất liệu sang thép–đồng phay xước mịn `metal_plate_02` (bỏ hẳn xanh đen nhựa lạnh & vết rỉ loang): `armor_slate`, `armor_bronze`, `crag_pewter`, `pewter_deck` và đồng sâm-panh `brass_gold`.
   - Thay toàn bộ trụ tròn 8 cạnh hình thùng phi bằng **`37` khối trụ giáp hình thang phẳng vát vai `45°` tán đinh dọc mép (`planar_armor_monolith`, `smooth=False`, `2-manifold`)** khít vai nhau quanh chu vi bát giác.
   - Mở rộng vịnh sông `cw_river_banks` ôm sát thẳng vào chân Đế Tu-Di `CW_T1_POLY` (xóa sạch 100% khối tường hộp xám phẳng chắn trước thang nước) và đúc **`31` khối ghềnh đá đa diện phẳng (`faceted_crystal_crag`, `smooth=False`, `2-manifold`)** ở Vách núi Tây-Bắc, Bờ Bắc cạnh Cầu Vòm, Hố đá đa diện âm sàn bên phải Bảo Lầu, hai bên Cầu thang Bến Đông và Bờ Nam.
2. **`Ruling CW-A3-03` (Băng Chuyền Thanh Răng Bậc Kép Giữa Sông, Bánh Đà Lộ Tròn Mặt Cắt Đông-Nam, Sóng Ngọc Lam Gân Đồng Uốn Chữ S & Thuyền Gondola):**
   - Dựng băng chuyền thanh răng bậc kép liền khối `CW_river_rack_beam` (`56` răng vuông sắc cạnh mỗi bên trên rãnh thép sẫm + `76` răng sống xích trung tâm), đặt bánh đà 8 nan hoa `g_river_drive_head` ngay mặt cắt Đông-Nam `(21,55; -13,35; 0,24)` lộ tròn đầy dưới mũi băng chuyền và bánh răng ngầm `g_rack_sub_south` lấp ló nửa vành dưới gờ ray Nam.
   - Thay các tấm nước thẳng bằng `4` dải sóng ngọc lam viền gân đồng tròn uốn chữ S đậm nét suốt chiều dài sông (`CW_wave_layer_0..3`, `2-manifold`, trượt lệch pha mượt mà) + `4` vành cuộn đồng `volute scrolls` ôm các bánh răng nước ngầm.
   - Đặt Thuyền Gondola đồng tán đinh liền mạch tại `(6,45; -11,55; 1,10)` sát mép Bắc thanh răng với mũi xoắn ốc `1,5` vòng, mui vòm 5 gân cửa đôi đồng cổ trầm, **lồng đèn vòm bán cầu đan mắt cáo kim cương chạm rỗng** chứa lõi ngọc lam đa diện xoay, và 2 mái chèo đồng vươn qua thanh răng ngay trên mái Đình Thủy Tạ `(10,75; -17,45)`.
3. **`Ruling CW-A3-04` (Cầu Vòm Cơ Khí Thành Lan Can Đặc Khảm `10` Bánh Răng Trong Hốc Tam Giác Thành Cầu):**
   - Bỏ lan can cọc thưa & bánh răng treo lơ lửng trong lòng vòm; dựng **2 tường lan can đặc uốn cong chia đốt giáp tán đinh**, `32` bậc cầu xám đá, đá khóa vòm hình thang tán đinh đồng ở đỉnh cầu, 4 trụ đầu cầu chạm khắc, vòm cuốn đồng thông thoáng và **2 hốc tam giác thành cầu (`spandrel pockets`) ôm khít `10` bánh răng đồng ăn khớp**.
4. **`Ruling CW-A3-05` (Thượng Tầng Bảo Lầu Mở Khoang Cơ Khí L2–L3 Sáng Rõ, Chóp `Sorin` 7 Vòng Đồng & 8 Cầu Thang Má Đặc):**
   - Bỏ sạch 6 cột khoan thừa trên sân/bến và bánh răng gắn đè ngoài mái; mở cao ô cửa cơ khí Lầu 2–3 lộ trọn cặp bánh răng đồng chéo L2 và bánh hoa thị lớn chính tâm L3, chóp `Sorin` 7 vòng đồng cổ điển, 8 cầu thang má nghiêng đặc và đường lát `3` hàng phiến đá cổ ghép mạch so le.

## 2. Kết Quả Đóng Gói, Kiểm Thử Tự Động & Nghiệm Thu `akunarch.exe`

- **Đóng gói chính thức:** `E:\Akunarch\projects\behadona-nilanda\clockwork\behadona-nilanda_mechanism.glb` (**`764.500` tam giác** `<= 900.000`, `10,52 MB` JPEG+Draco, **`42` bánh răng `2-manifold`**, **`53` node chuyển động**, `9/9` khối đặc `open_edges = 0, non_manifold_edges = 0`, `gear_wall_overlaps = []`, **không chạy KTX2**).
- **Bộ kiểm thử tự động (`45/45` xanh `100%`):** `test_behadona_nilanda_real.py` (`11/11` OK) + `test_behadona_nilanda_mechanism.py` (`6/6` OK) + `test_behadona_nilanda_mechanism_glb.py` (`7/7` OK) + `test_mechanism.py` (`21/21` OK).
- **Nghiệm thu WebGL `akunarch.exe` (`variant: 'mechanism'`, tắt `⊞ Thước`, đóng ngăn kéo `.glb`):**
  - `QA4_mech_final_sheet.png` (4 mã SHA-256 mới: `696e414309ae7bb5`, `05da4b6c735cec8a`, `71510d227ea1cb18`, `23a0d751209c5c31`).
  - `MOTION_idle_proof.png` (`t = 0,00 s / 1,25 s / 3,15 s`, 3 mã SHA-256: `3de0f3db11318a8e`, `3810a5510f5703ba`, `c79b1b5f1c7c51cb`; **`changed_px = 7.084`**, `max_delta = 204,00`).


---

## 3. Đợt Tinh Chỉnh `v3` Theo 3 Ảnh Chụp App & Góp Ý Cơ Cấu Của Tác Giả (`job #1430`)

1. **Cơ cấu truyền động đặt chính tâm giữa sông (`Y_RACK = -10,85 m`) & Thuyền Gondola nằm thẳng chính tâm trên cơ cấu (`by = -10,85 m`, `0,000 m` lệch ngang):**
   - Căn cân xứng hai bờ sông quanh trục `-10,85 m` đồng tâm thẳng hàng với đỉnh Cầu Vòm; xóa hố nước xanh chữ nhật & tấm nắp che ở miệng sông, thay bằng mặt đập đồng cổ tán đinh để lộ trọn 100% bánh đà đĩa đặc nhiều vành `sprocket_drum` (`g_river_drive_head` tại `x = +20,15 m`), đôi ray trượt đồng phẳng tầng trên, hai sàn đồng bản rộng kèm `50` răng thanh răng vuông nhô ngang mỗi bên, và **`54` cụm mắt xích con lăn đồng 5 trục nối khít chạy thật (`CW_river_chain_0..53`)** ở khe giữa dưới gầm thuyền.
2. **Cầu Vòm Thang Cuốn Cơ Khí (`48` bậc `CW_bridge_esc_step_0..47`):**
   - Các bậc thang cuốn rãnh thép–đồng nẹp mũi đồng vàng nối khít nhau trồi lên từ tấm lược đồng bờ Nam, leo qua đỉnh vòm cầu, lặn xuống tấm lược đồng bờ Bắc và hồi ngầm trong bụng cầu kín (`seam = 0,000 mm`).
3. **Hai Tuyến Băng Chuyền Đi Bộ Phẳng Kiểu Sân Bay Kéo Vali Được (`Curved Airport Travelators` — `88` pallet `CW_north_trav_pallet_0..63` & `CW_south_trav_pallet_0..23`):**
   - Toàn bộ tuyến đường dạo vòng quanh tháp (`z = 2,58 m`) và tuyến chữ S bờ Nam (`z = 1,92 m`) chuyển thành băng chuyền phẳng `0°` dốc với các tấm pallet kim loại `1,28 × 1,80 m` khía 9 rãnh lược dọc chiều trôi nối sát khít mạch, hai gờ dẫn hướng đồng thấp và tấm lược đồng vát phẳng hai đầu mỗi khoang (`seam = 0,000 mm / 0,000°`).
4. **Nghiệm thu `v3`:** `behadona-nilanda_mechanism.glb` (**`836.572` tam giác**, `241` cụm, **`243` node chuyển động**, `JPEG + Draco`, Bản thật nguyên vẹn `SHA256 = A943812B...`), **`46/46` test xanh `100%`**, `QA4_mech_final_sheet.png` (`dff16d146851bc07`, `472eb581797dabce`, `d4868e58bb57407a`, `68fb09fa42d10cd2`) & `MOTION_idle_proof.png` (**`changed_px = 7.542`**, `max_delta = 204,00`).


---

## 4. Đợt Hoàn Thiện `v4` Theo 2 Ảnh Khoanh Đỏ & 6 Yêu Cầu Của Tác Giả (`job #1436`)

1. **Giảm chậm tốc độ toàn bộ hệ cơ khí (`idle_duration_sec = 24,0 s`):** Sóng, thuyền và 4 mái chèo giảm về `1` chu kỳ / `24,0 s` (chậm hơn 6 lần, êm dịu thư thái); bánh răng, xích sông và trục Bảo Lầu giảm về `1–2` vòng / `24,0 s`.
2. **Mở rộng sa bàn & lòng sông `14,20 m` — Bến Thuyền Bờ Nam nhô thẳng `+Y` ra sông như Bản thật:** Đặt Đình Thủy Tạ tại `(12,85; -21,45)` và đưa `CW_south_dock` `(11,35 .. 14,35; -19,40 .. -15,30)` nhô thẳng `+Y` dài `4,10 m` ra làn nước ngọc ngay trước mặt tiền Đình Thủy Tạ.
3. **Thuyền `4` mái chèo đều qua 2 bên:** Trang bị đối xứng `CW_boat_oar_0..1` (mạn Nam) và `CW_boat_oar_2..3` (mạn Bắc).
4. **Đường đi bộ & Cầu Vòm liền mạch một dải + Mở rõ đường vòng quanh Bảo Lầu + Đúng `1` cụm thảm trượt duy nhất chạy từ bờ này sang bờ kia:** Xóa toàn bộ vách cắt đầu cầu và xóa các khoang băng chuyền con gây nhấp nháy nhiều điểm; thu gọn 2 giếng đồng hồ và mở rộng vành rừng phong để cung đường `360°` phía bên kia sông rõ nét không bị cắt lẹm; chỉ cho **1 cụm thảm trượt 8 đốt gắn liền (`CW_promenade_runner_0..7`)** chạy chậm từ Bờ Nam qua Cầu Vòm vòng quanh Bảo Lầu tới Bến Đông rồi lặp lại (`seam = 0,000 mm`).
5. **Nghiệm thu `v4`:** `behadona-nilanda_mechanism.glb` (**`839,4k` tam giác**, `107` cụm, **`46/46` test xanh `100%`**), `QA4_mech_final_sheet.png` (`ec16ff007c8904ce`, `4cd268be780c6213`, `f8425a795352e5ee`, `3eb68a19cd2bdbc2`) & `MOTION_idle_proof.png` (`t = 1,60 s / 7,40 s / 16,50 s`, **`changed_px = 7.018`**).


---

## 5. Chốt Tinh Chỉnh Nhanh `v5` (`job #1450`)

- Bỏ miếng trượt vàng lẻ `CW_promenade_runner_*`, thay bằng **`148` tấm bậc đồng bộ `CW_belt_tread_0..147`** chạy liền 1 vòng khép kín `24,0 s` (phẳng như băng chuyền đi bộ sân bay ở hai bờ, tự động giật bậc ngang thành thang cuốn có bậc khi qua Cầu Vòm).
- Nâng lòng vòm cầu lên `4,95 m` và cho **Thuyền Gondola `4` mái chèo** chạy chậm từ đầu sông Tây-Bắc xuyên gầm cầu tới cuối sông Đông-Nam, thu biến mất êm ở cuối vòng rồi xuất hiện lại ở đầu sông (`seam = 0,000 mm`).
- Nghiệm thu chính thức (`job #1450`): `837,0k` tris, `247` cụm, **`46/46` test xanh `100%`**, `QA4_mech_final_sheet.png` (4 SHA-256 mới) & `MOTION_idle_proof.png` (`changed_px = 8.379`).
