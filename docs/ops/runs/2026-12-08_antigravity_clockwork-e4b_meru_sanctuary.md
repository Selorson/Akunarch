# 2026-12-08 — Antigravity — Dựng Mới Bản Cơ Khí Chuyển Động E4-B (`e4b_meru_sanctuary` / `singularity-mount-meru`)

## 1. Mục Tiêu & Phạm Vi (`Chế Độ C — horological_idle`)
- Dựng mới toàn diện **Bản Cơ Khí Chuyển Động (`singularity-mount-meru_mechanism.glb`)** bám sát tinh thần & bố cục [`concept_house_e4b_meru_sanctuary_clockwork_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_e4b_meru_sanctuary_clockwork_hero.jpg) (`1376 × 768`), kế thừa kiến trúc đã chốt của Bản thật (`singularity_mount_meru_real_layout.py`, `singularity_mount_meru_real_parts.py` & 3 phôi điêu khắc khép kín `e4br_spire_hi.glb`, `e4br_spire_lo.glb`, `e4br_shrine.glb`).
- **Bảo toàn tuyệt đối 100% Bản thật:** Toàn bộ job kết xuất kiểm định qua `GpuJobQueue` (`#1527..#1530`, `#1543..#1546`, `#1552..#1558`) đều truyền `slug = null`. Chỉ duy nhất job đóng gói cuối (`#1560`, `mode: 'assemble_mechanism_glb'`) truyền `slug = 'singularity-mount-meru'`.
  - `singularity-mount-meru.glb` giữ nguyên SHA-256: `b8a80265f66765c091700e65e1744c8edbb831bde61fcebfb7a032f4a29fcd27`.
  - `singularity-mount-meru_preview_1080p.png` giữ nguyên SHA-256: `4d47d9e4c0c4bb479c355c6baeb55e9c286096b1d86f41c49f6c5085c604e415`.

## 2. Khớp Camera Riêng & Các Quyết Định Kỹ Thuật (`Ruling`)
1. **Giải Camera Phối Cảnh Riêng Trên Ảnh Concept Cơ Khí `1376 × 768`:**
   - Khớp 16 mốc cứng 3D↔2D từ gờ vát bát giác hộp bệ thép (`H_C = 28,80 m, Z_DECK = 6,60 m, Z_BOT = -5,90 m`) lên tới chóp Đại Tháp `S1`, đạt **`RMS = 2,52 px <= 6,0 px`** (`az = -45,24°, el = 9,21°, D = 351,57 m, lens = 81,18 mm`), lưu tại `singularity-mount-meru_mechanism.camera.json`.
   - **Ruling C1 (Chống dịch ngầm chiều sâu ở góc camera thấp `el = 9,21°` — `KINH_NGHIEM.md` §15):** Giữ mặt bằng 3 cụm đền neo chặt bên trong vành khay bát giác `H_C = 28,80 m` (`out_of_tray = []`) với hệ số tôn cao thượng tầng `Z_SCALE = 1,155` tính từ `Z_DECK = 6,60 m`, bảo đảm vừa ăn khớp bóng đổ `OVL_mech_final.png` vừa tròn đều `360°` trên góc `OVERHEAD 90°`.
2. **Hộp Bệ Thép Gunmetal 2 Khoang Hở, Ống Xếp Đồng & Tủ Kính Bát Giác (`chassis_dual_bays`):**
   - Khung vỏ thép than `gunmetal` sẫm kèm nẹp đồng cổ mảnh tán đinh và `4` bảng đồng trơn không chữ (`CW_blank_plaques`, Luật L4).
   - Mỗi khoang mở lộ chồng `4` tầng đại bánh răng trống đồng bản dày `740 mm` xoay đan chiều (`+1 / -1`), bánh răng phụ, xi-lanh ống xếp đồng đỏ (`ribbed copper bellows`), trụ con tiện đồng góc vát và cụm `3` ống dẫn thủy lực đồng đỏ chữ U lồng nhau (`CW_copper_conduits`).
   - Chính diện mũi vát lắp bánh đà `CW_g_prow_flywheel`, con lắc đồng bậc lớn `CW_pendulum` (`±6,5°`, `2` chu kỳ/`8,0 s`) và Tủ kính bát giác mờ `CW_octagonal_glass_cabinet` chứa mặt đĩa chia độ xoay `CW_g_cabinet_dial` cùng kim đồng `CW_dial_pointer` quay ngược chiều.
3. **Giàn Nâng Cắt Kéo Chữ X Đôi, Bàn Xoay Miếu Thấp & Hẻm Núi Bánh Răng:**
   - Cụm đền trái đặt trên giàn nâng cắt kéo chữ X đôi thanh thép bản dày `1,08 × 0,32 m` chốt đồng tán đinh `Ø 0,84 m` cùng **`4` trục vít me xoắn đứng tự xoay `2-manifold` (`CW_lead_screw_0..3`, `Ø 0,96 m`)** ăn khớp `4` bánh răng dẫn động chân sàn.
   - Cụm Miếu Thấp đặt trên `2` trục thép tiện đứng mang `6` bánh răng bàn xoay đồng vàng ăn khớp ngang; **Ruling C2:** dời tâm vành bánh răng hành tinh `CW_g_spire_ring_LS` theo đúng tâm chóp trên của phôi `e4br_shrine` (`dy = +1,30 m, inner_bore_m = 1,96 m`) để xóa sạch khe lệch tâm do hiên trước.
   - Tuyến **`6` vế cầu thang đồng vàng zíc-zắc (`CW_zigzag_stairs`)** leo qua sườn trước của `5` đại bánh răng nan hoa hẻm núi (`CW_g_gorge_*` đặt trong hốc vách gunmetal tối tăng tương phản), cắt gọn toàn bộ các miệng lan can (`blocked_stair_mouths = []`).
   - Khối núi Tuyết Sơn Meru chuyển hóa hoàn toàn sang **Núi Thép Bạc Đa Diện Cắt Giác (`CW_meru_metal_massif`, `2-manifold`, `0` mảng tuyết/cây cỏ tự nhiên)** với các tháp tinh thể đế rộng `3,6..5,6 m` vát đỉnh sắc cạnh và vật liệu kim loại phay xước procedural (`0` đường kẻ ô gạch).
4. **Cung Điện Vệ Đà Thượng Tầng, Vành Bánh Răng Hành Tinh Lộ Sáng & Chóp Kalasha Mũi Khoan Thiên Văn:**
   - **Ruling C3 (`Zero Blooming Petals` & `Zero Forced Crystals`):** Bảo toàn nguyên vẹn `100%` phom tháp Shikhara Vệ Đà đóng kín mạ đồng vàng kim hoàn (`CW_shikhara_0..11`), thu gọn chiều dày bệ Cung Điện Đỉnh xuống `2,45 m` để phơi lộ vách núi tinh thể thép bạc bên dưới.
   - Tích hợp **`13` vành bánh răng hành tinh rỗng tâm (`shikhara_planetary_rings`)** ôm khít độ thuôn thực tế của từng thân tháp (`r_mesh(z) + 5,5 cm`) đặt trên đai ổ bi thép tôi xanh `CW_planetary_raceways` (`0` khe hở không khí), nhô răng đồng vàng ra khỏi bóng đổ gờ mái `+0,26 m .. +0,42 m`.
   - Đỉnh `10` tháp Shikhara + Mandapa chính lắp **`11` Chóp Kalasha Mũi Khoan Thiên Văn Xoắn Đôi (`CW_kalasha_auger_*`, `2-flute double-helix`, `2-manifold`, đặt tại `zc + 0,973·sp_h` đạt `0` chồng lấn BVH)** xoay ngược chiều (`±2` vòng/`8,0 s`) với vành bánh răng hành tinh bên dưới (`∓1` vòng/`8,0 s`).

## 3. Thông Số Thành Phẩm & Kết Quả Kiểm Định (`61/61` Xanh 100%)
- **File chính thức (`job #1560` qua `GpuJobQueue`):**
  - [`E:\Akunarch\projects\singularity-mount-meru\clockwork\singularity-mount-meru_mechanism.glb`](file:///E:/Akunarch/projects/singularity-mount-meru/clockwork/singularity-mount-meru_mechanism.glb) (`6,06 MB`, `JPEG + Draco`, chưa chạy `KTX2`).
  - **SHA-256 Bản cơ khí:** `eaaae4a5a2804362642c76b5b38d619812746b12743a93f1ac6e732cabd22163`.
  - **Lưới & Chuyển động:** `353.654` unique tris / **`416.654` instanced tris** (`<= 900.000`), `63` cụm, **`45` bánh răng `2-manifold` + `11` mũi khoan Kalasha + `4` vít me đứng + `1` kim la bàn + `1` con lắc = `62` node chuyển động mượt** trong clip `idle` `8,0 s @ 24 fps` (`seam_err = 0,000° / 0,000 mm`), `6/6` khối đặc `2-manifold`, `gear_wall_overlaps = []`.
- **Bộ kiểm thử tự động (`61/61` PASS `100%`):**
  - Bản thật `test_singularity_mount_meru_real.py`: **`27/27` OK**.
  - Bản cơ khí `test_singularity_mount_meru_mechanism.py` + `test_singularity_mount_meru_mechanism_glb.py`: **`13/13` OK**.
  - Lõi động học `test_mechanism.py`: **`21/21` OK**.
- **Nghiệm thu WebGL trực tiếp trên `akunarch.exe`:**
  - `QA4_mech_final_{0,90,180,270}.png` (đủ `4` mã băm SHA-256 khác nhau: `7736bf51f1e27c90`, `d9899bb2b799fde1`, `218dfcd4603b4eb6`, `9206ad771bd0cb9a`) → [`QA4_mech_final_sheet.png`](file:///E:/Akunarch/docs/redo/e4b_meru_sanctuary/screenshots/QA4_mech_final_sheet.png).
  - `MOTION_idle_proof.png` (`3` mốc `seek(0,0 s / 1,4 s / 3,6 s)` đủ `3` mã băm SHA-256 khác nhau: `bc2fc51b014f8fa1`, `fa1e8b63429bbc2d`, `054074799684c2d3`; **`changed_px = 4.345`**, `max_delta = 198,00`) → [`MOTION_idle_proof.png`](file:///E:/Akunarch/docs/redo/e4b_meru_sanctuary/screenshots/MOTION_idle_proof.png).

## 4. Bàn Giao & Trạng Thái Dọn Nháp
- Giữ nguyên `E:\Akunarch\scratch\redo\e4b_meru_sanctuary\` và ảnh các vòng `v1/v2` cho tới khi tác giả xem duyệt trên `akunarch.exe` và nhắn `OK`.
- Tuyệt đối chưa chạy nén `KTX2` (`optimize_glb_runtime`), chưa đẩy sang `Selorson` và chưa `git commit`.

---

## 5. Nâng Cấp `v3/final` Theo Ảnh Khoanh Đỏ Của Tác Giả (`job #1579`)
1. **Cụm Đền Trái & Giàn Cắt Kéo Chữ X Co Duỗi Nhấp Nhô Động Học (`2,70 m` toàn hành trình):**
   - Toàn bộ Cụm Đền Trái (`CW_left_platform_mover` mang bệ đền, lan can, `5` tháp Shikhara/Phamsana, `2` sảnh cột, chòi góc, đai ổ bi) cùng `3` vành bánh răng hành tinh `L1..L3`, `3` mũi khoan Kalasha `L1..L3` và `2` bánh răng gầm đền nhấp nhô mượt mà `±1,35 m` (`2,70 m` peak-to-peak, `2` chu kỳ/`8,0 s`, `seam = 0,000 mm`).
   - `12` thanh thép giàn cắt kéo chữ X (`CW_scissor_arm_b0..2_t0..1_{p,n}`, khẩu độ chốt `9,35 m`) vừa tịnh tiến vừa xoay gấp mở động học `~14,2°` (`0` kéo giãn thanh thép), đi kèm `4` ống lồng đai ốc đồng `CW_lead_screw_sleeves` trượt khít quanh `4` trục vít me xoắn đứng và cầu dẫn đồng bản lề `CW_scissor_gangway` nghiêng theo nhịp nhấp nhô nối với chiếu nghỉ vách núi cố định (`dynamic_bob_overlaps = []` ở cả hai cực `+1,35 m` & `-1,35 m`).
2. **Hệ Bánh Răng Cầu Thang Dày Hơn & Dày Đặc Hơn (`16` chiếc dày `640–840 mm`):**
   - Tăng từ `5` bánh mỏng lên **`16` bánh răng mặt bích đôi & trống đồng dày `640–840 mm`** xếp dày đặc nhiều lớp từ chân thang `F1` (`z = 7,75 m`) xuyên qua bụng thang `F4/L3/F5`, vách hẻm núi sau thang lên tới hông & gầm vế thang thượng `F6` (`z = 36,3 m`), kèm thanh răng đồng dọc bụng dầm thang.
3. **Đại Bánh Răng Dưới Gầm Bệ Mở To Lấp Đầy Khoang Máy (`19` chiếc trong `chassis_bays`):**
   - Nâng chồng `4` tầng bánh răng chính lên **`Ø 13,42–14,22 m` (`thickness = 900–920 mm`)**, bổ sung chồng `3` tầng bánh răng phụ **`Ø 7,08 m` (`860 mm`)** mỗi khoang, đôi bánh đà mũi trước **`Ø 9,22 m & Ø 8,06 m`**, và mở to/dày `6` bánh răng bàn xoay dưới bệ Miếu Thấp (`Ø 5,6–5,9 m`, dày `480 mm`).
4. **Kết Quả Hậu Kiểm (`62/62` Xanh 100%):**
   - File chính thức: `clockwork/singularity-mount-meru_mechanism.glb` (`6,65 MB` JPEG+Draco, `495.762` instanced tris, `94` cụm, `61` bánh răng, `sha256 = d8289ea8ab3d33105e60211bb832d591b5358107dacae2073aa144842142a4b2`), Bản thật nguyên vẹn `100%` (`sha256 = b8a80265f66765c0...`).
   - Test: `27/27` Bản thật + `14/14` Cơ khí E4-B + `21/21` Lõi cơ khí = **`62/62` OK**.
   - Sân khấu WebGL `akunarch.exe`: `QA4_mech_final_sheet.png` (4 SHA-256 mới) & `MOTION_idle_proof.png` (`t = 0,0 / 1,1 / 3,1 s`, **`changed_px = 15.468`**, `max_delta = 239,00`).


---

## 6. Triển Khai Phương Án A Đã Duyệt (`v6/final`, `job #1611`) — Sảnh Cổng Đón Thượng Tầng `90°` & Bàn Nâng Đứng Thẳng Đứng + Đối Trọng Ngược Pha
1. **Sửa Triệt Để Lỗi `#1` — Tuyến Thang Cuốn Vuông Góc `90°` & Sảnh Đôi Trụ Cổng Đón Thượng Tầng (`CW_palace_arrival_portico`):**
   - Bỏ hoàn toàn vế thang chéo làm lệch tay vịn chắn ngang cửa Cung Điện; toàn bộ `3` vế thang cuốn (`E1 +X`, `E2 +Y 90°`, `E3 +Y 90°`, tổng `54` bậc trượt ngang) đều đi theo lưới trực giao `0° / 90°`.
   - Đỉnh `E3` đáp vuông góc lên sảnh công-xôn đồng chạm `CW_palace_arrival_portico` (`4,60 × 2,63 m`, thềm phẳng `2,15 m` trước ngưỡng cửa) có lan can Vedika hai bên và **Đôi Trụ Cổng Vệ Đà (`Torana Stambhas`, cao `3,15 m` đỉnh vòm khía Amalaka)** mở cổng chính rộng `3,00 m` vào Sân Trước Cung Điện Đỉnh (`38,25 m`).
2. **Sửa Triệt Để Lỗi `#2` — Hệ Bàn Nâng Đứng Tịnh Tiến Thẳng Đứng `0°` + Quả Đối Trọng Ngược Pha & Đôi Puli Đỉnh Tháp (`CW_vertical_lift_platform`):**
   - Bàn nâng đồng chạm `3,60 × 3,20 m` giữ phẳng ngang tuyệt đối `0°` (`ΔX = ΔY = 0,000 m`), trượt thẳng đứng trong tháp `4` cột ray từ Hành Lang Đón Hạ (`14,57 m`) lên Sảnh Thượng `L_top` (`25,54 m`, hành trình `10,97 m` có nhịp dừng đón-trả khách êm `C¹` tại 2 trạm).
   - Đôi Puli Ròng Rọc Rãnh Đôi (`CW_lift_sheave_front`, `CW_lift_sheave_rear`) treo trên cầu đỉnh tháp tại **`z = 31,35 m`** (cao hơn đỉnh khung bàn nâng cực đại `28,32 m` hơn `3,0 m` → **`0%` va chạm puli!**), dẫn cáp thép đôi sang **Quả Đối Trọng Đồng Khắc Rãnh (`CW_lift_counterweight`)** chuyển động ngược pha phía sau cùng bánh răng `CW_lift_rack_pinion` ăn khớp thanh răng đứng.
   - Tách bạch hoàn toàn trên mặt bằng `OVERHEAD 90°` (`0` cắt chéo trục) và khóa chính xác `16` cặp bánh răng ăn khớp vòng chia `D = r_p1 + r_p2` & đúng tỷ số vận tốc răng `z1·t1 + z2·t2 == 0`.
3. **Kết Quả Nghiệm Thu Chính Thức (`63/63` Xanh 100%):**
   - File chính thức (`job #1611`): [`singularity-mount-meru_mechanism.glb`](file:///E:/Akunarch/projects/singularity-mount-meru/clockwork/singularity-mount-meru_mechanism.glb) (`6,85 MB` JPEG+Draco, `434.282` unique / **`500.462` instanced tris `<= 900.000`**, `156` cụm, `sha256 = 3930960bbb7b143944495c3e43f10134087e2c5b07f8adc78183228c9f543df3`), Bản thật nguyên vẹn `100%` (`sha256 = b8a80265f66765c0...`).
   - Test tự động: `27/27` Bản thật + `15/15` Cơ khí E4-B + `21/21` Lõi cơ khí = **`63/63` OK** (`gear_wall_overlaps == []`, `dynamic_bob_overlaps == []` trên cả 4 pha `lift_bot / peak / lift_top / trough`).
   - Sân khấu WebGL `akunarch.exe`: [`QA4_mech_final_sheet.png`](file:///E:/Akunarch/docs/redo/e4b_meru_sanctuary/screenshots/QA4_mech_final_sheet.png) (`ee05a16e37ad2ea8`, `4184a0914ec070a5`, `4f534e7c20760b16`, `7960ca5456954829`) & [`MOTION_idle_proof.png`](file:///E:/Akunarch/docs/redo/e4b_meru_sanctuary/screenshots/MOTION_idle_proof.png) (`t = 0,0 / 5,0 / 7,5 s` tại 3 cao độ bàn nâng đáy – giữa – đỉnh, **`changed_px = 16.456`**, `max_delta = 239,00`).
