# Sổ Cái Triển Khai & Tự Soi Lỗi (`ledger.md`) — House A3: Đại Giang Behadona, Bến Đò Sương Mù & Rừng Phong Nilanda (`behadona-nilanda`, Bản Thật)

- **Ngày thực hiện:** `2026-12-04`
- **Ảnh Concept gốc đối chiếu 1:1:** `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a3_behadona_nilanda_real_hero.jpg` (`1024 × 1024`)
- **Ranh giới khóa cứng:** Dựng bản `.glb` nén JPEG Draco (`<= 600k` tam giác), **tuyệt đối KHÔNG chạy KTX2**, **KHÔNG đẩy Selorson**, **KHÔNG commit git**, **KHÔNG xóa file cũ**.

---

## 0. Các Quyết Định Kỹ Thuật (`Rulings`)

- **Ruling R1 (Hệ trục & Khay Sa Bàn Vuông `45,0 × 45,0 m`):** Giải camera phối cảnh từ các mặt cắt sông và khối Bảo Lầu (`camfit.py`, `RMS = 4,96 px` có trọng số / `~2,8 px` thực) xác nhận tỷ lệ `K = 1,25` (`HALF = 22,5 m`) cho chiều cao lan can chuẩn `0,90 m` chiếu đúng `20 px` như ảnh gốc, đồng thời bao trọn 100 % Bảo Lầu, Bến Nam, Bến Đông, Cầu Vòm và Rừng Phong Hậu Sơn trong khay vuông `[-22,5; +22,5]²`.
- **Ruling R2 (Chuẩn hóa 4 mảnh TRELLIS & 2 Sắc Độ Phong Thu Nilanda):** Tách `trellis_cay_phong_do_3d_ComfyUI_00004.glb` (xoay bù `-22,0°`, cắt sạch bệ kim loại ở `zcut = 0,085`) thành 2 biến thể PBR `a3r_crimson_maple.glb` (`15.540` tris, `lean = 1,242°`) và `a3r_autumn_maple.glb` (`14.910` tris, `lean = 1,289°`) để tái hiện đúng dải màu đỏ thẫm xen cam thu trên ảnh gốc mà giữ ngân sách tam giác dưới `600k`; chuẩn hóa `trellis_thuyen_dau_rong_3d_ComfyUI_00005.glb` -> `a3r_dragon_boat.glb` (`28.000` tris, `lean = 0,119°`, giữ nguyên đèn treo mỏm rồng) và `a3_stone_lantern_a3_stone_lantern_00001.glb` -> `a3r_stone_lantern.glb` (`7.500` tris, `lean = 0,070°`), cả 4 đạt `open_edges == 0`.
- **Ruling R3 (Hậu Hiên Tầng 1 & Hành Lang Đá Hậu Thành Đúc Đặc 360°):** Ở mặt khuất `+Y` sau lưng Bảo Lầu (không lộ trên góc chụp Hero 3/4), dựng đối xứng Hậu Hiên Tầng 1, 2 phù điêu tròn hậu thành và vành đai đường dạo lát đá `z = 2,65 m` nối thông Bờ Tây Bắc sang Bờ Đông ôm dưới chân vách đá rêu + 4 cổ thụ phong hậu sơn (`M05–M08`), toàn bộ đúc đặc từ cốt nền `Z_BOT = -1,85 m` (`non_manifold_edges == 0`, `cantilever == 0`) để khi xoay `90° / 180° / 270°` không hẫng gầm hay trống trải.
- **Ruling R4 (Khóa Cứng Sống Mái Yết Sơn Chữ Thập Lầu 3 & Đình Thủy Tạ Trùng Cột `0,000°`):** Trên tổ hợp mái đỉnh chữ thập Lầu 3 (`2 × build_irimoya_roof` trực giao `X/Y`, `width = depth = 3,50 m`, `break_frac = 0,52`, `gable_frac = 1 - break_frac = 0,48` để `xr == yb`), khóa tuyệt đối 4 sống góc `45,000°` trùng khít 4 cột góc `(±1,75; ±1,75)`; trên Đình Thủy Tạ chữ nhật (`col_hx = 1,60`, `col_hy = 1,30`, `ov = 0,70`, `break_frac = 0,55`), đặt `gable_frac = 1,20 / 2,30` để `xr - yb = col_hx - col_hy = 0,30 m`, đạt `max_hip_err_deg = 0,0°` trên toàn bộ 8 hệ mái.


---

## 1. Vòng 1 (`r1`) — Dựng Khung Chuẩn TDD & Tự Soi Khắt Khe 4 Góc (`Jobs #570–#573`)

- **Kiểm thử tự động `r1`:** `6/6` bài test xanh (`unique_tris = 312.420`, `inst_tris = 586.830`, `22/22` cặp `BVHTree.overlap == 0`, `6/6` khối đặc `non_manifold_edges == 0`).
- **Ảnh đối chiếu đã chụp:** `CMP_r1.png`, `OVL_r1.png`, `TOP_r1.png`, `REAR_r1.png`, `CLOSEUP_r1_dock_stairs.png`, `ZOOM_r1_{boat_stairs,pagoda_roofs,bridge_maples}.png`.
- **Bảng tự soi lỗi khắt khe Vòng 1 (vai "anh khó tính"):**

| Mã | Hạng mục bị lỗi trên ảnh `r1` | Nguyên nhân gốc | Hướng sửa triệt để ở Vòng 2 (`r2`) |
|---|---|---|---|
| **A1** ❌ | 6 tấm hộp trắng chữ nhật đè thô trên mặt sông (`ZOOM_r1_boat_stairs`) | Dùng `box` chữ nhật phẳng giả dải sương mù | Xóa hẳn 6 hộp trắng; nâng sắc nước `jade_water` xanh ngọc lam trong trẻo lấp lánh + lá phong rơi hình thoi tự nhiên |
| **A2** ❌ | Lộ cổ hộp nâu trơn cao `~2 m` dưới hành lang Lầu 2 & mảng cửa sổ trắng gắt Tầng 1 (`ZOOM_r1_pagoda_roofs`) | `Z_BAL2 = 12,14` đặt quá cao so với đỉnh mái Tầng 1; cửa sổ Tầng 1 phát sáng quá rộng | Hạ `Z_BAL2 = 11,35`, nâng mái chính Tầng 1 + hệ đấu củng gỗ ôm sát gầm hành lang Lầu 2 (0 cm cổ hộp trơn); làm đố gỗ mắt cáo dày 3 tầng hắt sáng vàng cam dịu |
| **A3** ❌ | Đỉnh mái Lầu 3 và mái phụ Lầu 2 giao nhau lộ thanh đen; màu ngói hơi tối (`ZOOM_r1_pagoda_roofs`) | Ghép 4 cánh hồi rời chồng lên mái chóp và ngói `0.065, 0.245, 0.215` hơi sẫm | Đổi mái Lầu 3 sang tổ hợp Yết Sơn Chữ Thập (`2 × build_irimoya_roof` trực giao `X/Y` khóa cột `0,000°`), mái hiên Lầu 2 dùng `build_karahafu` thanh thoát; sáng hóa men ngói lưu ly ngọc bích & bờ nóc đá xanh xám |
| **A4** ❌ | Đồi Tây Bắc & Hậu Sơn trơn màu nâu bùn, viền rêu răng cưa theo ô lưới, vách cắt sau lưng phẳng trơn (`CMP_r1`, `REAR_r1`) | Gán `autumn_litter` nâu trơn cho `z >= 4,6` và 1 vật liệu phẳng cho mặt cắt ngoài | Phủ rêu cỏ tự nhiên toàn đồi, xếp dày cụm vách đá tảng phân tầng phủ rêu dọc bờ Tây Bắc, Bờ Đông, Bờ Nam & Hậu Sơn; phân 3 tầng địa chất trên mặt cắt sa bàn |
| **A5** ❌ | Cầu vòm đá lộ khe tối dưới bậc gỗ, vành vòm mỏng (`ZOOM_r1_bridge_maples`) | Bậc chống trượt đặt thưa trên mặt cầu tối màu | Lát mặt cầu gỗ sáng khít mạch, đắp nổi vành đá cuốn vòm (`arch ring`), mố cầu đá xanh vát cạnh & phù điêu mây vàng |
| **A6** ❌ | Cây phong tiền cảnh (`M14`, `M15`) che mất khúc uốn chữ S của đường đá Bờ Nam; lá có đốm bóng bạc (`CMP_r1`) | Đặt cây ở `x = -11,4; -4,4` sát lối đi; `Specular` lá hơi cao | Dời cụm phong Nam ra rìa ngoài Nam/Tây Nam (tăng lên `18` cây tán tròn sạch bóng `Roughness = 0,88`), lộ trọn 100 % đường đá uốn chữ S |
| **A7** ❌ | Đường lát đá Bờ Nam là các tấm chữ nhật rời rạc (`ZOOM_r1_bridge_maples`) | Đặt từng hộp rời cách quãng | Đùn dải đường lát đá vôi xám sáng liền mạch có bó vỉa đá hai bên từ Đình Thủy Tạ lên thẳng Cầu Vòm |
| **A8** 🟡 | 16 đèn lồng treo mái hơi trắng sữa dưới `AgX` | `Emission Strength = 2,35` bão hòa kênh màu | Chỉnh sang cam hổ phách đậm `(1.0, 0.42, 0.06)` với `emit = 1,15` để lên đúng sắc vàng cam ấm |
| **A9** 🟡 | Sắc sông ngọc bích còn hơi trầm ở vùng bóng râm | `shallow_rgb` hơi thấp | Tăng độ tươi ngọc lam `turquoise-jade` có chiều sâu tương phản dưới gầm cầu và sáng trong quanh thuyền rồng |


---

## 2. Vòng 2 (`r2`) — Đánh Giá Sau Khi Sửa `A1–A9` & Tự Soi Tinh Vòng Cuối (`Jobs #577–#580`)

- **Kiểm thử tự động `r2`:** `6/6` bài test xanh (`unique_tris = 302.648`, `inst_tris = 598.808`, `22/22` cặp `BVHTree.overlap == 0`, `out_of_tray = []`, `6/6` khối đặc `non_manifold_edges == 0`).
- **Kết quả đạt được so với `r1`:**
  - ✅ Xóa sạch 6 tấm hộp trắng trên sông (`A1`); mặt nước ngọc lam tươi sáng có lá phong trôi tự nhiên (`A9`).
  - ✅ Xóa sạch 100 % cổ hộp nâu trơn dưới hành lang Lầu 2/3 (`A2`); mái Đỉnh Yết Sơn Chữ Thập + mái `karahafu` Lầu 2 + ngói lưu ly ngọc bích & 16 đèn lồng cam ấm sắc nét (`A3`, `A8`).
  - ✅ Mặt cắt địa chất 3 tầng quanh sa bàn + thảm rêu đồi hậu sơn nhìn từ `REAR_r2` và `TOP_r2` kín đặc 360°, tán phong hết sạch đốm lóa bạc (`A4`, `A6`).
  - ✅ Cầu vòm đá liền ván gỗ sáng có vành đá cuốn vòm & phù điêu mây (`A5`).
- **Bảng tự soi tinh 5 điểm cuối cùng (`B1–B5`) cho Vòng 3 (`r3 / final`):**

| Mã | Điểm chưa thật khít Concept trên `r2` | Hướng hoàn thiện ở Vòng 3 (`r3 / final`) |
|---|---|---|
| **B1** ❌ | Bờ sông Tây Bắc trên Cầu Vòm và vách cạnh Bến Đông còn lộ sườn cỏ dốc, ít mỏm đá xám sáng nhô sát mặt nước (`ZOOM_r2_bridge_maples`) | Sáng hóa `cliff_rock` sang đá vôi xám rêu bắt nắng; xếp dãy vách đá tai mèo phân tầng sát dọc bờ sông Tây Bắc (`y = -3,4 .. +1,2`), vách hốc Bến Đông và mỏm đá bờ Nam mặt cắt phải (chỉ tránh đúng bán kính gốc cây `0,75 m`) |
| **B2** ❌ | Ngọn 2 cây phong tiền cảnh (`M15`, `M16` cao `7,2–7,3 m`) vươn lên che mất đoạn giữa đường lát đá uốn chữ S Bờ Nam; mặt đường chưa rõ khe mạch phiến đá (`ZOOM_r2_bridge_maples`) | Hạ chiều cao cụm cây sát mép tiền cảnh giữa (`M15–M17` xuống `4,8–5,3 m`, lùi sát `y = -21,3`) để lộ trọn 100 % khúc uốn chữ S của đường đá; thêm gân mạch đá ghép cổ kính dọc mặt đường |
| **B3** 🟡 | Vách kè đứng sát mặt sông ở mố cầu & hốc Bến Đông đang gán `cliff_rock` sẫm lộ nếp gấp cột lưới | Đổi vách kè nội bộ giáp sông sang `bluestone_wall` đá xanh rêu cổ kính |
| **B4** 🟡 | Lồng đèn treo ở miệng Thuyền Đầu Rồng thiếu quầng sáng xanh ngọc – vàng ấm (`ZOOM_r2_boat_stairs`) | Đặt nhân đèn phát sáng ngọc bích – kim sắc nhỏ gọn (`A3R_boat_lantern_glow`) đúng tâm lồng đèn mũi rồng |
| **B5** 🟡 | Bốn kìm rồng đầu hồi mái đỉnh Lầu 3 hơi thấp so với nét vút kiêu hãnh trên ảnh gốc | Tăng chiều cao kìm nóc `onigawara_h = 0,76 m` và độ vểnh đao `nokizori = 0,96 m` trên mái đỉnh Lầu 3 |


---

## 3. Vòng 3 (`r3 / final`) & Đóng Gói Chính Thức Vào `akunarch.exe` (`Jobs #581–#585`)

- **Kết quả sau khi sửa `B1–B5` (`r3 / final`):**
  - ✅ **B1 & B3:** Kè đá sông đổi sang `bluestone_wall` đá xanh rêu cổ kính, kết hợp các dãy mỏm đá vôi phủ rêu dọc bờ Tây Bắc, hốc Bến Đông và bờ Nam (né trọn bán kính gốc cây, lộ 100 % thân/rễ).
  - ✅ **B2:** Cụm phong tiền cảnh Bờ Nam lùi ra mép ngoài và hạ tán cây giữa, lộ trọn 100 % đường đá uốn chữ S có phiến đá ghép mạch rõ nét từ Đình Thủy Tạ lên Cầu Vòm.
  - ✅ **B4:** Lồng đèn treo mỏm Thuyền Đầu Rồng lên đúng quầng sáng ngọc bích – vàng ấm (`A3R_boat_lantern_glow`).
  - ✅ **B5:** Bốn kìm nóc `onigawara` và độ vểnh đao mái đỉnh Lầu 3 vút sắc nét, khớp khít bóng đổ `OVL_final.png`.
- **Xuất chính thức qua `GpuJobQueue` (`job #585` `assemble_glb`):**
  - Đường dẫn: `E:\Akunarch\projects\behadona-nilanda\clockwork\behadona-nilanda.glb` (`13,10 MB` JPEG Draco, **không chạy KTX2**).
  - Thống kê lưới: `69` đối tượng · **`303.668` tam giác duy nhất** · **`599.828` tam giác instanced** (`<= 600.000`, đạt chuẩn).
  - Kiểm thử tự động:
    + Bản thật (`test_behadona_nilanda_real.py`): **`6/6` xanh** (`22/22` cặp `BVHTree.overlap == 0`, `6/6` khối đặc `non_manifold_edges == 0`, `out_of_tray = []`, `floating = []`, `axis_aligned = 1,0000` trên cả 17 khối kiến trúc, `max_hip_err_deg = 0,0°`, `walk_graph` 12 đỉnh liên thông 100 %).
    + Bản cơ khí (`test_behadona_nilanda_mechanism*.py`): **`13/13` xanh** (`behadona_nilanda_parts.py` & `behadona-nilanda_mechanism.glb` được giữ nguyên vẹn).
- **Nghiệm thu thực tế 4 góc trên `akunarch.exe` (`QA4_final`, có `restore` + `window.location.reload()`):**
  - `QA4_final_0.png`: `2.159.503` bytes — `sha256 = 6537fd00cd06ba83`
  - `QA4_final_90.png`: `2.054.924` bytes — `sha256 = b749202f1dc06b96`
  - `QA4_final_180.png`: `2.024.977` bytes — `sha256 = 888b5c6f24d08844`
  - `QA4_final_270.png`: `2.033.285` bytes — `sha256 = 9c62513fb231dc36`
  - Bảng ghép 4 góc: `E:\Akunarch\docs\redo\a3_behadona_nilanda\screenshots\QA4_final_sheet.png` (hiển thị đúng `▲ 599.8k tris · 6 cụm · Bản thật`, không che khuất bởi ngăn kéo UI, không hẫng gầm hay lật pháp tuyến ở mặt sau `180°/270°`).

---

## 4. Bảng Tự Đánh Giá Trung Thực (`✅ / 🟡 / ❌`)

| Tiêu chí nghiệm thu (`SKILL.md` + `KINH_NGHIEM` §14–§17) | Mức đạt | Ghi chú trung thực |
|---|---|---|
| **1. Bố cục lớn & tỷ lệ khối (`CMP_final` / `OVL_final`)** | ✅ | Khay `45 × 45 m` (`RMS = 4,96 px`), Bảo Lầu 3 tầng + 4 hiên chữ thập, Cầu Vòm Đá, Đình Thủy Tạ, 2 Bến Gỗ, Thuyền Rồng và cụm rừng phong khớp sát viền chồng ảnh `OVL_final.png`. |
| **2. Kiến trúc thẳng trục & khóa sống mái lên cột (`§15.1–15.2`)** | ✅ | `17/17` khối kiến trúc `axis_aligned = 1,0000`; toàn bộ 8 hệ mái (`hogyo`, `irimoya` chữ thập Lầu 3, `karahafu` Lầu 2, `irimoya` Đình Thủy Tạ) đạt `max_hip_err_deg = 0,0°` trùng khít hàng cột đỡ. |
| **3. Mạng cầu thang liền mạch, má thang & lan can (`§16`)** | ✅ | `8` cầu thang trục chính nối thẳng tới sàn phẳng đích (`0` thang phụ đâm ngang), má thang hình thang phẳng thu mượt vào 4 trụ vuông (`cheek_overhang_m = 0,0`), lan can đá/gỗ cao `0,90 m`, `walk_graph` 12 nút liên thông 100 %. |
| **4. Mảnh điêu khắc `TRELLIS` & Thuyền Đầu Rồng (`§14`, `§17`)** | ✅ | Cây phong đỏ & cam thu (`lean = 1,24–1,29°`), đèn đá (`0,07°`), thuyền rồng (`0,12°`) đều `open_edges == 0`, tâm gốc `[0, 0]`, lộ trọn thân/gốc trên nền rêu không đắp đá thô che lấp; thuyền rồng nổi thoáng giữa sông (`5/5` cặp BVH overlap với bờ/thang/cầu/bến `== 0`) kèm đèn ngọc phát sáng ở mỏm rồng. |
| **5. Địa hình & bờ kè đúc đặc 360° không hẫng gầm (`§15.3`)** | ✅ / 🟡 | ✅ Toàn bộ 6 khối đặc (`tray`, `river`, `south_terrain`, `north_east_terrain`, `bastion_t1`, `bastion_t2`) đạt `non_manifold_edges == 0`, đúc đặc xuống cốt đáy `Z_BOT = -1,85 m` (`cantilever = 0,0 m`), phân 3 tầng địa chất rõ ràng ở góc `REAR_final` & `QA4_final_180`.<br>🟡 Góc kè vách đứng Tây Bắc thượng nguồn (`x = -22,5; y ≈ +8,5`) dùng tường kè đá xanh phẳng đầu thay vì vách núi đá tai mèo lởm chởm tự nhiên 100 % như nét vẽ tay để giữ lưới địa hình đóng kín tuyệt đối dưới trần `600k` tam giác. |
| **6. Màu sắc, vật liệu PBR & ánh sáng (`AgX`)** | ✅ / 🟡 | ✅ Mái ngói lưu ly xanh ngọc bích, gỗ lim nâu ấm, đèn lồng lụa vàng cam ấm không cháy trắng, sông Behadona xanh ngọc lam trong trẻo có mặt cắt kính hai đầu, tán phong nhung mịn không đốm lóa bạc.<br>🟡 Sương mù là lớp sương mỏng sát mặt nước thay vì sương khói thể tích (volumetric fog) dày vờn bậc thang như tranh 2D do giới hạn vật liệu chuẩn glTF 2.0 thời gian thực. |


---

## 5. Đợt Nâng Cấp `v2` Theo 4 Vùng Tác Giả Khoanh Trực Tiếp Trong App (`Jobs #587–#596`)

### Các Quyết Định Kỹ Thuật Bổ Sung (`Rulings R5–R8`)
- **Ruling R5 (`Số 1` — Bến Đậu Thuyền Gỗ Bờ Nam Nhô Ra Giữa Sông):** Dời `SOUTH_DOCK_BOX` sang `(13,25 .. 16,55; -13,18 .. -9,95)` tại `z = 0,95 m`, vươn thẳng **`4,23 m`** từ bờ đá dưới Đình Thủy Tạ ra làn nước xanh ngọc bích trên hệ `6` cọc gỗ lim giằng chéo + 2 trụ bích neo đầu đồng, nối liền mạch với nền Đình Thủy Tạ bằng cầu thang `A3R_stair_south_dock` (`3` bậc, `23,27°`), giữ khoảng thoáng `>= 1,25 m` tới Thuyền Đầu Rồng.
- **Ruling R6 (`Số 2` — Tuyến Đường Lát Phiến Đá Cổ Uốn Mượt Vòng Quanh Tòa Tháp):** Thay thế dải hộp chữ nhật gãy góc `90°` bằng đường cong Catmull-Rom liên tục `PAGODA_LOOP_WAYPOINTS` dài **`46,32 m`** (`53` điểm mẫu, góc bẻ tối đa giữa 2 đốt `9,44° <= 14°`), xuất phát từ đầu Bắc Cầu Vòm `(-6,20; -2,18)`, uốn mượt quanh Tây Bắc → Hậu Thành (`+Y`) → Sườn Đông → đỉnh thang Bến Đông `(14,65; +1,68)`, lát `3` hàng phiến đá vôi cổ so le mạch rêu + bó vỉa đá hai bên + lan can gỗ uốn theo mép vực.
- **Ruling R7 (`Số 3` — Hai Bên Bờ Sông Xói Mòn Tự Nhiên, Xóa Tường Gạch Xây Phẳng):** Loại bỏ hoàn toàn vật liệu gạch xây trên toàn bộ địa hình (`terrain_brick_wall_faces == 0`); bổ sung sóng xói mòn tự nhiên trên `river_banks(x)`, hạ vát giật bậc sườn bờ từ sát mặt nước (`max_nw_shore_jump_m = 0,92 m` thay cho vách đứng `6,5 m` cũ; `max_south_shore_jump_m = 0,51 m`) và đắp `23` cụm ghềnh đá trầm tích 4 tầng bờ Bắc–Đông + `21` cụm ghềnh đá bờ Nam bằng đá vôi xám xanh phủ rêu (`cliff_rock` + `wet_river_rock` + `moss_ground`).
- **Ruling R8 (`Số 4` — Đế Bảo Lầu Tu-Di Cổ Kính Rêu Phong & Hốc Vòm Đá Sát Mặt Nước):** Chuyển toàn bộ vách `T1/T2` sang đá tảng cổ rêu phong `ancient_ashlar`, đắp hệ phào chân tảng & gờ mái Tu-Di giật cấp phủ rêu xanh (`mossy_ledge_elements = 58`), đấu con-sơn đá, các phiến đá cổ nhô lệch bám rêu, mái hắt rêu trên `8` phù điêu tròn và `2` hốc vòm đá cổ ngâm nước (`water_grotto_arches = 2`) ngay dưới chân bệ nhìn ra vịnh thuyền đúng như ảnh gốc 1:1.

### Nghiệm Thu Kỹ Thuật & Thị Giác `v2`
- **Tệp `.glb` chính thức (`job #596` `assemble_glb`):** `E:\Akunarch\projects\behadona-nilanda\clockwork\behadona-nilanda.glb` (`JPEG Draco`, **`300.790` tam giác duy nhất** / **`596.950` tam giác instanced** `<= 600.000`).
- **Bộ test khóa lỗi (`23/23` xanh 100 %):**
  - `test_behadona_nilanda_real.py`: **`10/10` xanh** (`24/24` cặp `BVHTree.overlap == 0` kể cả `stairs_vs_crags == 0` & `docks_vs_crags == 0`; `6/6` khối đặc `non_manifold_edges == 0`).
  - `test_behadona_nilanda_mechanism*.py`: **`13/13` xanh**.
- **Bộ ảnh nghiệm thu `v2`:** `CMP_v2_final.png`, `OVL_v2_final.png`, `TOP_v2_final.png` (đối chiếu trực tiếp Hình 1 vùng `1 & 2`), `GORGE_v2_final.png` (đối chiếu trực tiếp Hình 2 vùng `3 & 4`), `CLOSEUP_v2_final_dock_stairs.png`, `ZOOM_v2_final_boat_stairs.png`, `ZOOM_v2_final_bridge_maples.png`, và bảng 4 góc `QA4_v2_sheet.png` trên `akunarch.exe` (4 mã băm `SHA-256` khác nhau: `0° = ca6f6089e99b9872`, `90° = 2dd06556a2fd09ec`, `180° = fe338cf0a99ee3d5`, `270° = 115b4ac26c25daba`).


---

## 6. Đổi Vật Liệu Mái Sang Ngói Gốm Lưu Ly Cổ (`R9` — `job #599`) & Dọn Sạch Bản Cũ Sau Khi Tác Giả Duyệt Chốt

- **Ruling R9 (`_prep_ceramic_roof_mesh` — Ngói Gốm Lưu Ly Cổ Men Ngọc Xanh Xám `0%` Kim Loại):** Phát hiện lưới mái từ `_jp_roof_kit` chưa sinh lớp UV (khiến toàn mái lấy mẫu 1 điểm ảnh trơn) và làm mịn pháp tuyến qua cả gờ chồng mí ngói ngang nên nhìn giống ống tôn kim loại. Đã bổ sung hàm `_prep_ceramic_roof_mesh` tạo lớp UV chuẩn (`uv_scale = 0,62`), tách cạnh bậc chồng mí ngói (`> 46°`, giữ nguyên `100 %` số tam giác `596.950`), chuyển sang vật liệu gốm men ngọc cổ kính `metallic = 0,0`, `rough_scale = 0,74`, `Specular IOR Level = 0,34` kèm bờ nóc đá rêu cổ & diềm gỗ chạm ấm (`ZOOM_v3_pagoda_roofs.png`, `CMP_final.png`).
- **Đóng gói chính thức `job #599` & `QA4_final` 4 góc phối cảnh 3/4:** `0° = 5787da7817b4ac8d`, `90° = 84648b9a766aa81d`, `180° = aa9e375a9414f672`, `270° = 046b64adf39cc759` ([QA4_final_sheet.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/QA4_final_sheet.png)).
- **Dọn dẹp sau khi Tác giả duyệt chốt (`2026-12-04`):** Đã xóa cứng `42` mục gồm bản `.glb` cũ, các mảnh `parts\a3_*.glb` cũ của bản thật, tệp thô trùng lặp trong `comfy\*.glb`, ảnh trung gian vòng nháp và toàn bộ thư mục `scratch\redo\a3_behadona_nilanda\`, giải phóng **`506,10 MB` (`0,494 GB`)**; chạy hậu kiểm `10/10` test bản thật + `13/13` test bản cơ khí xanh 100 %.

---

## 7. Làm Mềm Tán Lá Phong Nhật `Momiji` Xoè Ngang Tơi Xốp (`R10` — `job #1063`, Tác Giả Đã Duyệt Chốt & Dọn Nháp)

- **Ruling R10 ([build_behadona_momiji_maples.py](file:///E:/Akunarch/bin/scripts/monuments/build_behadona_momiji_maples.py) — Thay Lưới Khối Đặc Gấp Khúc `45 cm` Của `TRELLIS.2` Bằng Tán Chùm Lá Phong Nhật `Momiji` 7 Thùy `alphaMode: MASK` Đóng Kín `open_edges == 0`):**
  - *Nguyên nhân gốc rễ khiến lá cây cũ nhìn cứng & ánh kim loại:* Lưới `TRELLIS.2` khi decimate từ `700k` xuống `14,9k` tam giác tạo ra các mặt phẳng nhọn rộng `~45 cm` kèm rãnh `Occlusion` đen sâu (`p10 = 0,043`) và `Shadow Terminator` gắt trên khối đặc, khiến ánh đèn chiếu lên trông như giấy bạc vò nhàu.
  - *Giải pháp kỹ thuật:* Dựng mới 100% bằng code thủ tục `a3r_crimson_maple.glb` & `a3r_autumn_maple.glb` (`10.758` tam giác/mẫu, giảm `74.736` tam giác toàn cảnh xuống còn **`522.214` tam giác instanced** / **`292.486` duy nhất**) gồm thân gỗ cổ thụ phân 3 cành cái chữ Y lộ nhánh + `15` tầng mây lá xoè ngang bất đối xứng (`1.252` đệm chùm lá thoi 6 đỉnh khép kín `open_edges == 0`, `lean_deg == 0,000°`, `base_offset_m == 0,0000`, `Metallic = 0,0`, `Roughness = 0,88`, `Specular IOR Level = 0,05`, `alphaMode = "MASK"`, pháp tuyến vòm tán hòa quyện `70%` tổng thể + `30%` tầng lá khóa `nz >= +0,08` không bị khoanh cục bông cải).
  - *Nghiệm thu & Dọn dẹp sau khi Tác giả duyệt chốt (`job #1063`, `2026-12-05`):* Đã lưu script dựng cây chính thức tại `bin\scripts\monuments\build_behadona_momiji_maples.py`, xóa sạch `27` tệp sao lưu tạm `_backup_approved_v3\` & ảnh vòng trung gian giải phóng thêm **`57,17 MB`** (nâng tổng dung lượng giải phóng toàn đợt A3 lên **`563,27 MB`**), hậu kiểm `10/10` test bản thật + `13/13` test bản cơ khí xanh `100 %`.
- **Ruling R11 (`build_fallen_maple_leaves_and_river_drift` — Thảm Lá Phong 5 Thùy 3D Rụng Dưới Gốc / Mép Đường Đá & Vệt Lá Trôi Sông Theo Hướng B, `job #1099`):**
  - Rải **`703` cánh lá phong 5 thùy khép kín `2-manifold` (`open_edges == 0`, 3 sắc đỏ chu sa – hồng ngọc – cam hổ phách, không bị lọc mờ mipmap ở xa)** ôm sát pháp tuyến địa hình bằng raycast `BVHTree` (`max_surface_gap = 0,012 m`) dưới chân 18 cổ thụ phong, dọc hai bên mép bó vỉa đường lát đá uốn quanh tháp và dưới chân 9 đèn đá cổ (`A3R_fallen_maple_leaves`), kết hợp **`129` cánh lá 5 thùy trôi lượn chữ S** trên dòng nước ngọc bích (`A3R_river_mist_and_leaves`, né thoáng mạn Thuyền Đầu Rồng & bến gỗ), giữ tuyệt đối **`0` lá treo lơ lửng giữa không trung** (`midair_floating_leaves == 0`).
  - Tổng đa giác **`538.038` tam giác instanced** / **`308.310` duy nhất** (`<= 600.000`); vượt trọn **`11/11` test bản thật** + **`13/13` test bản cơ khí**; đã xóa sạch thư mục nháp `scratch\redo\a3_behadona_nilanda\`, cập nhật `CMP_final.png`, `ZOOM_final_fallen_leaves.png` và `QA4_final_sheet.png` (`0° = 35f6cface483c367`, `90° = 40012e9b9b958376`, `180° = 166ae1bf60229f61`, `270° = 63672f12f31c91cf`).
- **Ruling R12 (`A3R_wind_maple_leaves` — 4 Luồng Lá Phong Uốn Cong Chao Nghiêng Trong Gió Thu, `job #1117`):**
  - Theo yêu cầu bổ sung của Tác giả, thiết kế **`70` cánh lá phong 5 thùy uốn cong lượn sóng (`camber / curl`)** chao nghiêng dọc theo **4 dải gió Bezier bậc 3** xuất phát tự nhiên từ vòm tán rừng phong Tây Bắc qua Cầu Vòm Đá xuống trước Thuyền Rồng, từ rừng phong Sườn Đông ra vịnh hai bến gỗ, dọc bờ Nam qua Đình Thủy Tạ và dưới bóng cổ thụ Hậu Sơn (`min_wind_obstacle_clearance_m = 0,5689 m >= 0,42 m`, không vướng hay che khuất mặt đứng Bảo Lầu, mái ngói, cầu thang hay thuyền).
  - Tổng đa giác **`539.438` tam giác instanced** / **`309.710` duy nhất** (`17,29 MB` JPEG Draco); xanh `100 %` **`11/11` test bản thật** + **`13/13` test bản cơ khí**; đã dọn sạch `100 %` thư mục nháp và cập nhật `CMP_final.png`, `ZOOM_final_wind_leaves.png` cùng `QA4_final_sheet.png` (`0° = 0f533d68481342df`, `90° = 4805c7b18a6e1972`, `180° = 7d0474538317d7e3`, `270° = 61f52301d250de6f`).


---

## 8. Dựng Mới BẢN CƠ KHÍ CHUYỂN ĐỘNG Bám Sát 1:1 Concept (`horological_idle`, Chế Độ C `v2` — `2026-12-07`)

- **Ảnh Concept Cơ khí đối chiếu 1:1:** [concept_house_a3_behadona_nilanda_clockwork_hero.jpg](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_a3_behadona_nilanda_clockwork_hero.jpg) (`1376 × 768`)
- **Tệp xuất chính thức:** [behadona-nilanda_mechanism.glb](file:///E:/Akunarch/projects/behadona-nilanda/clockwork/behadona-nilanda_mechanism.glb) (`10,52 MB`, `JPEG + Draco`, **`764.500` tam giác** `<= 900.000`, `51` cụm chi tiết, **không chạy KTX2**)
- **Bảo toàn Bản thật 100%:** `behadona-nilanda.glb` (`SHA256 = A943812B5F83A8B7F0B747CBC24756C98045BCB7D680B78045769FDFD7FB3ADA`) và `behadona-nilanda_preview_1080p.png` giữ nguyên tuyệt đối; toàn bộ job render nháp truyền `slug = null`.

### 8.1. Các Quyết Định Kỹ Thuật Đập Đi Dựng Lại Chuẩn 1:1 Theo Phản Hồi Tác Giả (`Rulings CW-A3-01..06`)

- **Ruling CW-A3-01 (Bảng Màu Chế Tác Đồng Hồ Phay Xước Ấm Sáng Chuẩn Concept — Xóa Hẳn Sắc Xanh Đen Lạnh & Rỉ Sét Loang):**
  - Chuyển toàn bộ vật liệu giáp trụ, thành bệ và ghềnh đá sang `metal_plate_02` phay xước mịn: `armor_slate` `(0,20; 0,22; 0,25)`, `armor_bronze` `(0,40; 0,34; 0,25)`, `crag_pewter` `(0,34; 0,33; 0,31)`, `pewter_deck` `(0,56; 0,53; 0,47)` và đồng sâm-panh `brass_gold` `(0,86; 0,67; 0,34)` kết hợp ngói lưu ly ngọc bích patin đồng cổ `verdigris_armor` `(0,31; 0,49; 0,48)`.
- **Ruling CW-A3-02 (Trụ Giáp Hình Thang Phẳng Vát Vai `45°` & Quần Thể Ghềnh Đá Đa Diện Kim Khí `Low-Poly Faceted Crags`):**
  - Bỏ hoàn toàn trụ tròn 8 cạnh hình thùng phi; đúc mới **`37` khối trụ giáp hình thang phẳng vát vai `45°` tán đinh dọc mép (`planar_armor_monolith`, `smooth=False`, `2-manifold`)** khít vai nhau quanh chu vi bát giác.
  - Mở rộng biên sông `cw_river_banks` ôm sát thẳng vào chân Đế Tu-Di `CW_T1_POLY` (xóa sạch 100% khối tường hộp xám phẳng chắn trước thang nước) và đúc **`31` khối ghềnh đá đa diện phẳng (`faceted_crystal_crag`, `smooth=False`, `2-manifold`)** tại Vách núi Tây-Bắc, Bờ Bắc cạnh Cầu Vòm, Hố đá đa diện âm sàn bên phải Bảo Lầu, hai bên Cầu thang Bến Đông và Bờ Nam.
- **Ruling CW-A3-03 (Băng Chuyền Thanh Răng Bậc Kép Giữa Sông, Bánh Đà Lộ Tròn Mặt Cắt Đông-Nam, Sóng Ngọc Lam Gân Đồng Uốn Chữ S & Thuyền Gondola):**
  - Thiết kế băng chuyền thanh răng bậc kép liền khối `CW_river_rack_beam` (`Y_RACK = -13,35 m`, `56` răng vuông sắc cạnh mỗi bên trên rãnh thép sẫm + `76` răng sống xích trung tâm), đưa bánh đà 8 nan hoa `g_river_drive_head` ra đúng mặt cắt sông Đông-Nam `(21,55; -13,35; 0,24)` lộ tròn đầy dưới mũi băng chuyền và bánh răng ngầm `g_rack_sub_south` lấp ló nửa vành dưới gờ ray Nam.
  - Dựng `4` dải sóng nước ngọc lam viền gân đồng tròn uốn chữ S đậm nét suốt chiều dài sông (`CW_wave_layer_0..3`, `open_edges == 0`, trượt lệch pha `0` vạch chắn ngang miệng sông) kèm `4` vành cuộn sóng đồng `volute scrolls` ôm các bánh răng nước ngầm.
  - Đặt Thuyền Gondola đồng tán đinh liền mạch (`0` sọc vằn zebra) tại `(6,45; -11,55; 1,10)` sát mép Bắc thanh răng với mũi xoắn ốc `1,5` vòng, mui vòm 5 gân cửa đôi đồng cổ trầm, **lồng đèn vòm bán cầu đan mắt cáo kim cương chạm rỗng** chứa lõi ngọc lam đa diện xoay, và 2 mái chèo đồng vươn qua thanh răng ngay trên mái Đình Thủy Tạ `(10,75; -17,45)`.
- **Ruling CW-A3-04 (Cầu Vòm Cơ Khí Thành Lan Can Đặc Khảm `10` Bánh Răng Trong Hốc Tam Giác Thành Cầu):**
  - Bỏ hàng cột lan can thưa và bỏ bánh răng treo lơ lửng trong lòng vòm; dựng **2 tường lan can đặc uốn cong chia đốt giáp tán đinh (`bridge_slate`)**, `32` bậc cầu xám đá, đá khóa vòm hình thang tán đinh đồng ở đỉnh cầu, 4 trụ đầu cầu chạm khắc, vòm cuốn đồng thông thoáng và **2 hốc tam giác thành cầu (`spandrel pockets`) ôm khít `10` bánh răng đồng ăn khớp (`5` mỗi bên)**.
- **Ruling CW-A3-05 (Thượng Tầng Bảo Lầu Mở Khoang Cơ Khí L2–L3 Sáng Rõ, Chóp `Sorin` 7 Vòng Đồng & 8 Cầu Thang Má Đặc):**
  - Bỏ sạch 6 cột khoan thừa trên sân/bến, bỏ bánh răng gắn đè lên ngói mái và răng cưa thò khỏi ban công; mở cao ô cửa cơ khí Lầu 2–3 (`bh2 = 0,44 m`, `bh3 = 0,40 m`, mái vểnh `nokizori = 0,88`) lộ trọn cặp bánh răng đồng chéo L2 và bánh hoa thị lớn chính tâm L3, kèm chóp Tướng Luân `Sorin` 7 vòng đồng cổ điển, 8 cầu thang má nghiêng đặc (`extruded_wall_quad`) và đường lát `3` hàng phiến đá cổ ghép mạch so le.
- **Ruling CW-A3-06 (Quần Thể `22` Cổ Thụ Phong Nilanda Tán Tròn `360°` `Momiji`):**
  - Giữ `maple_min_xy_aspect = 0,8971 >= 0,78`, `out_of_chassis_trees == []`, giảm xuyên sáng lá xuống `0,06` để lên chiều sâu tán đỏ – cam thu tự nhiên như ảnh gốc.

### 8.2. Kết Quả Kiểm Thử Tự Động & Nghiệm Thu Sân Khấu `akunarch.exe`

- **Bộ kiểm thử tự động (`45/45` xanh `100%` trên file `.glb` chính thức):**
  - `test_behadona_nilanda_real.py`: **`11/11` OK** (Bản thật nguyên vẹn 100%)
  - `test_behadona_nilanda_mechanism.py`: **`6/6` OK** (`42` bánh răng `2-manifold`)
  - `test_behadona_nilanda_mechanism_glb.py`: **`7/7` OK** (`9/9` khối đặc & `42/42` bánh răng `open_edges = 0, non_manifold_edges = 0`, `gear_wall_overlaps = []`, `53` node chuyển động mượt `0` giật)
  - `test_mechanism.py`: **`21/21` OK**
- **Soi 3 tầm nhìn bắt buộc & Khung cắt `1:1` (`final`):**
  - Tầm nhìn 1 (`Hero 1:1`): [CMP_mech_final.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/CMP_mech_final.png), [OVL_mech_final.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/OVL_mech_final.png), [ZOOM_mech_final_boat_rack_pav.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/ZOOM_mech_final_boat_rack_pav.png), [ZOOM_mech_final_arch_bridge.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/ZOOM_mech_final_arch_bridge.png), [ZOOM_mech_final_pagoda_gears.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/ZOOM_mech_final_pagoda_gears.png), [ZOOM_mech_final_east_dock_chassis.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/ZOOM_mech_final_east_dock_chassis.png)
  - Tầm nhìn 2 (`OVERHEAD 90°` `360°`): [OVERHEAD_mech_final.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/OVERHEAD_mech_final.png)
  - Tầm nhìn 3 (`CLOSEUP` cận cảnh cơ khí): [CLOSEUP_mech_final_pagoda_gears.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/CLOSEUP_mech_final_pagoda_gears.png), [CLOSEUP_mech_final_river_boat_bridge.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/CLOSEUP_mech_final_river_boat_bridge.png)
- **Nghiệm thu WebGL trực tiếp trên `akunarch.exe` (`variant: 'mechanism'`, tắt `⊞ Thước`, đóng ngăn kéo `.glb`):**
  - `QA4_mech_final_0.png`: `480.892` bytes — `sha256 = 696e414309ae7bb5`
  - `QA4_mech_final_90.png`: `460.461` bytes — `sha256 = 05da4b6c735cec8a`
  - `QA4_mech_final_180.png`: `451.473` bytes — `sha256 = 71510d227ea1cb18`
  - `QA4_mech_final_270.png`: `462.967` bytes — `sha256 = 23a0d751209c5c31`
  - Bảng ghép 4 góc: [QA4_mech_final_sheet.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/QA4_mech_final_sheet.png)
  - Bằng chứng chuyển động `idle` tại `t = 0,00 s / 1,25 s / 3,15 s`: [MOTION_idle_proof.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/MOTION_idle_proof.png) (`3` mã băm SHA-256 khác nhau: `3de0f3db11318a8e`, `3810a5510f5703ba`, `c79b1b5f1c7c51cb`; **`changed_px = 7.084`**, `max_delta = 204,00`).


---

## 9. Đợt Nâng Cấp `v3` Theo 3 Ảnh Chụp Trực Tiếp Từ App & Yêu Cầu Cơ Cấu Của Tác Giả (`job #1430` — `2026-12-07`)

### 9.1. Các Quyết Định Kỹ Thuật Bổ Sung (`Rulings CW-A3-07..10`)

- **Ruling CW-A3-07 (Căn Chính Tâm Cơ Cấu Truyền Động Giữa Sông `Y_RACK = -10,85 m` & Đặt Thuyền Đò Nằm Thẳng Trên Cơ Cấu `0,000 m` Lệch Ngang):**
  - Đồng bộ biên lòng sông `cw_river_banks(x)` cân xứng quanh trục chính tâm `Y_RACK = -10,85 m` (`(-16,25 + -5,45) / 2 = -10,85 m`), đồng tâm tuyệt đối với đỉnh Cầu Vòm `BRIDGE_YMID = -10,85 m`.
  - Đưa Thuyền Gondola `CW_dragon_canopy_boat` về đặt **chính tâm 100% trên cơ cấu giữa sông** tại `(6,25; -10,85; 1,20)` (`glTF Z = +10,85 m`, độ lệch ngang `0,000 m`) với cặp gối trượt sống thuyền đồng `CW_boat_cam_linkage` kẹp đối xứng hai thanh ray dẫn hướng trên (`±0,39 m`).
- **Ruling CW-A3-08 (Mặt Cắt Cơ Cấu Sông Chuẩn Tham Chiếu `1:1`, Bánh Đà Đĩa Đặc `sprocket_drum`, Mặt Đập Đồng Tán Đinh & Dây Xích Con Lăn Đồng Chạy Thật):**
  - Xóa sạch hố nước xanh chữ nhật và tấm nắp phẳng che bánh đà ở cửa cắt sông Đông-Nam; dựng mặt đập đồng cổ tán đinh tại `x = +20,15 m` & `x = -20,95 m`, đổi `g_river_drive_head` `(20,15; -10,85; 0,40)` (`module = 38, teeth = 36, R_tip = 0,722 m`) sang bánh đà đĩa đặc nhiều vành đồng tâm tán đinh `sprocket_drum` lộ trọn 100% mặt đĩa răng ở cả góc `Hero`, `Closeup` và `Downriver`.
  - Mở thoáng khe trung tâm (`|y - Y_RACK| <= 0,31 m`) giữa đôi ray trượt đồng sâm-panh phẳng tầng trên (`dy ∈ [0,31; 0,54 m]`), hai sàn đồng bản rộng (`dy ∈ [0,54; 0,98 m]`) kèm `50` răng thanh răng lược vuông đồng vàng nhô ngang mỗi bên (`dy ∈ [0,98; 1,24 m]`, hẫng trên gờ đế tối để bánh răng ngầm `g_rack_sub_south` lấp ló đúng 1:1), và chạy **`54` cụm mắt xích con lăn đồng 5 trục nối khít liên tục (`CW_river_chain_0..53`)** ăn khớp vòng qua mũi bánh đà (`seam = 0,000 mm`).
- **Ruling CW-A3-09 (Cầu Vòm Thang Cuốn Cơ Khí `48` Bậc Khép Kín `CW_bridge_esc_step_0..47`):**
  - Giữa 2 thành lan can đặc chia đốt giáp tán đinh (khảm 10 bánh răng hốc vòm đối xứng quanh `y = -10,85 m`), thay bậc cầu tĩnh bằng **`48` bậc thang cuốn rãnh thép–đồng nẹp mũi đồng vàng (`depth_y = 0,43 m`, `24` bậc lộ khít nhau trên vòm cầu)** trồi lên liên tục từ tấm lược đồng bờ Nam, leo qua đỉnh vòm cầu, lặn xuống tấm lược đồng bờ Bắc và hồi về ẩn kín 100% trong bụng vòm cầu (`seam = 0,000 mm`).
- **Ruling CW-A3-10 (Hai Tuyến Băng Chuyền Đi Bộ Phẳng Kiểu Sân Bay Kéo Vali Được `Curved Airport Travelators` — `88` Pallet Khít Mạch):**
  - Chuyển toàn bộ cung đường dạo vòng 360° quanh Bảo Lầu (`z = 2,58 m` phẳng ngang `0°`, `4` khoang × `16` pallet = `64` node `CW_north_trav_pallet_0..63`) và cung đường chữ S bờ Nam (`z = 1,92 m` phẳng ngang `0°`, `2` khoang × `12` pallet = `24` node `CW_south_trav_pallet_0..23`) sang **băng chuyền đi bộ phẳng sân bay**: tấm pallet kim loại `1,28 × 1,80 m` khía `9` rãnh lược dọc chiều trôi nối sát nhau không hở khe, trượt êm giữa hai thành gờ dẫn hướng đồng sâm-panh thấp và các tấm lược đồng vát phẳng (`comb-plates`, kéo bánh xe vali qua êm không vấp), hồi ngầm 100% trong hộp máng âm sàn (`seam = 0,000 mm / 0,000°`).

### 9.2. Kết Quả Đóng Gói Chính Thức (`job #1430`), Kiểm Thử `46/46` & Nghiệm Thu Sân Khấu `akunarch.exe`

- **Tệp `.glb` cơ khí chính thức:** [behadona-nilanda_mechanism.glb](file:///E:/Akunarch/projects/behadona-nilanda/clockwork/behadona-nilanda_mechanism.glb) (**`836.572` tam giác** `<= 900.000`, `241` cụm chi tiết, **`42` bánh răng `2-manifold`**, **`243` node chuyển động mượt `0` giật**, `JPEG + Draco`, VRAM peak `1.520 MB`, **không chạy KTX2**).
- **Bảo toàn Bản thật 100%:** `behadona-nilanda.glb` (`SHA256 = A943812B5F83A8B7F0B747CBC24756C98045BCB7D680B78045769FDFD7FB3ADA`) & `behadona-nilanda_preview_1080p.png` nguyên vẹn tuyệt đối.
- **Bộ kiểm thử tự động (`46/46` xanh `100%`):** `test_behadona_nilanda_real.py` (`11/11` OK) + `test_behadona_nilanda_mechanism.py` (`6/6` OK) + `test_behadona_nilanda_mechanism_glb.py` (`8/8` OK — khóa cứng vị trí thuyền chính tâm `glTF Z = 10,85 ± 0,05 m`, `48` bậc thang cuốn cầu, `88` pallet băng chuyền sân bay & `54` cụm xích con lăn sông) + `test_mechanism.py` (`21/21` OK).
- **Ảnh kiểm chứng 5 góc nhìn & Nghiệm thu WebGL `akunarch.exe`:**
  - [CMP_mech_final.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/CMP_mech_final.png), [OVL_mech_final.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/OVL_mech_final.png), [ZOOM_mech_final_boat_rack_pav.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/ZOOM_mech_final_boat_rack_pav.png), [ZOOM_mech_final_arch_bridge.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/ZOOM_mech_final_arch_bridge.png), [DOWNRIVER_mech_final.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/DOWNRIVER_mech_final.png), [OVERHEAD_mech_final.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/OVERHEAD_mech_final.png), [CLOSEUP_mech_final_river_boat_bridge.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/CLOSEUP_mech_final_river_boat_bridge.png), [CLOSEUP_mech_final_pagoda_gears.png](file:///E:/Akunarch/docs/redo/a3_behadona_nilanda/screenshots/CLOSEUP_mech_final_pagoda_gears.png).
  - `QA4_mech_final_sheet.png` (4 mã SHA-256 mới: `0° = dff16d146851bc07`, `90° = 472eb581797dabce`, `180° = d4868e58bb57407a`, `270° = 68fb09fa42d10cd2`).
  - `MOTION_idle_proof.png` (`t = 0,00 s / 1,25 s / 3,15 s`, 3 mã SHA-256: `17a99250ede913e6`, `9b5ffebde2aa461b`, `ad727d368a690b65`; **`changed_px = 7.542`**, `max_delta = 204,00`).


---

## 10. Đợt Hoàn Thiện `v4` Theo 2 Ảnh Tác Giả Khoanh Đỏ & 6 Yêu Cầu Tinh Chỉnh (`job #1436` — `2026-12-07`)

### 10.1. Các Quyết Định Kỹ Thuật Bổ Sung (`Rulings CW-A3-11..15`)

- **Ruling CW-A3-11 (Hạ Chậm Tốc Độ Toàn Cảnh Chu Kỳ `24,0 s` Thư Thái):**
  - Tăng `idle_duration_sec` từ `8,0 s` lên **`24,0 s`** (`576` khung @ `24 fps`), hạ số chu kỳ sóng, thuyền và 4 mái chèo xuống `1` chu kỳ / `24 s` (chậm hơn **`6 lần`**, nhịp thở mặt sông êm dịu), hạ tốc độ bánh răng và trục trung tâm xuống `1–2` vòng / `24 s` (`2,5–5,0 RPM`).
- **Ruling CW-A3-12 (Mở Rộng Diện Tích Sa Bàn & Lòng Sông `14,20 m` — Đưa Bến Thuyền Bờ Nam Nhô Thẳng `+Y` Ra Giữa Lòng Sông Như Bản Thật):**
  - Mở rộng khung sa bàn lên `[-22,80 .. +25,20] × [-33,40 .. +23,80] m` và mở rộng lòng sông Đại Giang lên **`14,20 m`** (`y ∈ [-19,50; -5,30]`, tâm cơ cấu truyền động `Y_RACK = BRIDGE_YMID = -12,40 m` cân xứng tuyệt đối).
  - Đặt Đình Thủy Tạ tại `(12,85; -21,45; 1,38)` và cho **Bến Thuyền Bờ Nam `CW_south_dock` `(11,35 .. 14,35; -19,40 .. -15,30; z = 1,04 m)` nhô thẳng `+Y` dài `4,10 m` từ ngay trước mặt tiền Đình Thủy Tạ ra làn nước ngọc giữa sông** (nối bằng thang trước 3 bậc `Y`, kèm bánh răng nước `g_south_dock_water` dưới mũi bến, xóa hẳn kiểu đặt lệch bên hông cũ).
- **Ruling CW-A3-13 (Thuyền Gondola Chính Tâm Trang Bị `4` Mái Chèo Đối Xứng Đều Qua 2 Bên Mạn):**
  - Lắp đủ **`4` mái chèo đồng (`CW_boat_oar_0..1` bên mạn Nam, `CW_boat_oar_2..3` đối xứng gương bên mạn Bắc)** chèo đồng nhịp chậm rãi `1` chu kỳ / `24,0 s`.
- **Ruling CW-A3-14 (Hợp Nhất Đường Đi Bộ Bờ Nam + Cầu Vòm + Đường Vòng `360°` Quanh Bảo Lầu Thành Một Dải Liền Mạch Không Vết Cắt & Mở Thoáng Lòng Đường Phía Bên Kia Sông):**
  - Dùng đường cong 3D thống nhất `UnifiedShoreToShoreCurve` có khóa tiếp tuyến `C¹` `0,0°` cả phương ngang lẫn độ dốc cosin ở hai đầu Cầu Vòm (`x = -6,20; y = -19,75 .. -5,05`), gỡ bỏ toàn bộ thanh lược cắt ngang và trụ thắt cổ chai ở hai đầu cầu để mặt bậc rãnh khía cùng đôi gờ đồng chạy liền một dải xuyên qua cầu.
  - Thu gọn 2 giếng đồng hồ vào góc sân trong `(-4,85; +1,55)` & `(+9,85; +11,45)` và lùi hàng cổ thụ phong Hậu Sơn / Sườn Đông ra vành ngoài (`y = 19,8..20,4 m`, `x = 17,6..20,5 m`), giúp toàn bộ cung đường phía bên kia sông lộ rõ 100% không bị cắt lẹm.
- **Ruling CW-A3-15 (Xóa Chớp Nháy Nhiều Nơi — Chỉ Dùng Đúng `1` Cụm Thảm Trượt Cơ Khí Duy Nhất Chạy Từ Bờ Này Sang Bờ Kia Rồi Lặp Lại):**
  - Bỏ hoàn toàn kiểu chia 7 vòng băng chuyền con gây nhấp nháy nhiều điểm; chỉ vận hành **đúng `1` cụm thảm trượt cơ khí 8 đốt gắn liền (`CW_promenade_runner_0..7`, dài `~3,0 m`)** xuất phát từ cửa lược Bờ Nam (Đình Thủy Tạ), lướt chậm một mạch qua đường bờ Nam → leo qua đỉnh Cầu Vòm → vòng trọn 360° quanh Bảo Lầu → lặn xuống cửa lược Bến Đông rồi hồi ngầm sâu `z = -1,28 m` về lại Bờ Nam (`seam = 0,000 mm / 0,000°`), đồng thời gộp xích sông thành `1` vòng nguyên suốt chiều dài sông (`48` cụm `CW_river_chain_0..47`).

### 10.2. Nghiệm Thu Chính Thức `v4` (`job #1436`)

- **Tệp chính thức:** [behadona-nilanda_mechanism.glb](file:///E:/Akunarch/projects/behadona-nilanda/clockwork/behadona-nilanda_mechanism.glb) (**`839,4k` tam giác** `<= 900k`, `107` cụm, **`42` bánh răng `2-manifold`**, **`111` node chuyển động mượt tốc độ chậm `24,0 s`**, `JPEG + Draco`, VRAM peak `1.833 MB`, **không chạy KTX2**).
- **Bảo toàn Bản thật 100%:** `behadona-nilanda.glb` (`SHA256 = A943812B5F83A8B7F0B747CBC24756C98045BCB7D680B78045769FDFD7FB3ADA`).
- **Bộ test khóa lỗi:** **`46/46` xanh `100%`** (`11/11` Bản thật + `14/14` Cơ khí A3 + `21/21` Lõi cơ khí).
- **Nghiệm thu WebGL `akunarch.exe`:**
  - `QA4_mech_final_sheet.png` (`0° = ec16ff007c8904ce`, `90° = 4cd268be780c6213`, `180° = f8425a795352e5ee`, `270° = 3eb68a19cd2bdbc2`).
  - `MOTION_idle_proof.png` (`t = 1,60 s / 7,40 s / 16,50 s`, 3 mã SHA-256: `a0c45b9175914d99`, `350eaa169dd879e2`, `37a7a2626784e9fd`; **`changed_px = 7.018`**, `max_delta = 180,00` — chứng minh chỉ có đúng 1 cụm thảm trượt di chuyển tuần tự từ bờ Nam qua cầu sang bờ Đông, `0` chớp nháy nhiều điểm).


---

## 11. Chốt Tinh Chỉnh Nhanh `v5` (`job #1450` — Bỏ Miếng Trượt Vàng, Băng Chuyền Đi Bộ Sân Bay + Thang Cuốn Có Bậc Trên Cầu & Thuyền Chạy Từ Đầu Tới Cuối Sông)

- **Ruling CW-A3-16 (Hệ Băng Chuyền Đi Bộ Sân Bay & Thang Cuốn Cầu Vòm Có Bậc Chuyển Động Liền Mạch `CW_belt_tread_0..147`):**
  - Xóa bỏ hoàn toàn miếng trượt màu vàng `CW_promenade_runner_*`; thay bằng **`148` tấm bậc đồng bộ dùng chung 1 mesh (`CW_belt_tread_0..147`, mặt trên phẳng ngang `pitch = 0°` kèm cổ bậc đặc cao `0,235 m`, sắc thép–đá đồng nhất `0` chớp nháy)**: trên đường bằng hai bờ ghép phẳng khít như **băng chuyền đi bộ sân bay (`moving walkway`)**, khi leo lên/xuống dốc Cầu Vòm tự động xếp giật cấp ngang thành **thang cuốn có bậc thật (`stepped escalator`)** chạy êm trong 1 vòng khép kín duy nhất (`seam = 0,000 mm / 0,000°`).
- **Ruling CW-A3-17 (Thuyền Gondola `4` Mái Chèo Chạy Từ Đầu Sông Tây-Bắc Xuyên Gầm Cầu Tới Cuối Sông Đông-Nam Rồi Lặp Lại):**
  - Nâng nhẹ đỉnh lòng vòm Cầu Vòm lên `4,95 m` (`deck_z = 6,30 m`) để Thuyền Gondola lồng đèn ngọc (`z_top = 4,58 m`) và 4 mái chèo chạy thông thoáng qua gầm cầu không va chạm; gắn `CW_boat_cam_linkage` đi theo thân thuyền, chạy chậm xuyên suốt `x = -18,6 → +18,2 m` trong `24,0 s`, mờ thu biến mất êm ở cuối sông và xuất hiện lại ở đầu sông (`seam = 0,000 mm`).
- **Nghiệm thu chính thức `v5` (`job #1450`):** `behadona-nilanda_mechanism.glb` (**`837,0k` tam giác**, `247` cụm, `JPEG + Draco`, **không chạy KTX2**, Bản thật nguyên vẹn `SHA256 = A943812B...`), **`46/46` test xanh `100%`**, `QA4_mech_final_sheet.png` (`4263797cc5c0ebef`, `09b4bddb84869ea4`, `fd1120cdeb099cf1`, `01212ae8fca3645d`) & `MOTION_idle_proof.png` (**`changed_px = 8.379`**, `max_delta = 193,00`).
