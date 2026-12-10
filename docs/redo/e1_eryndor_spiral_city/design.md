# Đặc Tả Thiết Kế & Kiểm Kê Hạng Mục (`design.md`) — House E1-B: Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh `v6` (`eryndor-spiral-city`, Bản Thật Đúc Đặc Lòng Đường Liền Vách Núi · Đá Lát Chồng Mí · Lan Can Nối Liền Sảnh Đỉnh)

- **Ảnh Concept gốc đối chiếu 1:1 (`Ground Truth`):** [`E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e1_eryndor_spiral_city_real_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_e1_eryndor_spiral_city_real_hero.jpg) (`1376 × 768`)
- **Phạm vi triển khai:** Chỉ dựng **Bản Thật** (`eryndor_spiral_city_real_layout.py` + `eryndor_spiral_city_real_parts.py` + `assemble_eryndor_spiral_city.py`), giữ nguyên vẹn 100% `eryndor_spiral_city_parts.py` và `eryndor_parts.py` để bảo toàn tuyệt đối bản cơ khí (`15/15` test cơ khí xanh).

---

## 1. Hệ Trục Tọa Độ & Nghiệm Giải Camera Phối Cảnh (`camfit.py`)

- **Hệ trục Blender (`Z-up`, đơn vị mét):**
  - Bệ sa bàn đá vuông `64,0 × 64,0 m` (`x, y ∈ [-32,0; +32,0]`, mép gờ vát `[-32,85; +32,85]`) đặt đồng tâm tại `(0, 0)`, song song tuyệt đối `0,0°` với trục `X/Y`.
  - Camera Hero (đồng bộ góc `"Khung chuẩn"` `0°` của `akunarch.exe`) nhìn từ hướng **Đông Nam `(+X, -Y)` (`az = -45,00°`)** về hướng **Tây Bắc – Hậu cảnh `(-X, +Y)`**:
    - Trục Nam tiền cảnh chính diện: `(+32,85; -32,85)` (`theta = -45°`).
    - Trục Tây cánh trái: `(-32,85; -32,85)` (`theta = -135°`).
    - Trục Đông cánh phải: `(+32,85; +32,85)` (`theta = +45°`).
    - Trục Bắc hậu cảnh: `(-32,85; +32,85)` (`theta = +135°`).
    - Mặt Đồng Hồ Thiên Văn & Cửa Vòm Nhọn của Tháp Eryndor hướng `+X` (`theta = 0°`, mặt phải tiền cảnh), cửa sổ Lancet hướng `-Y` (`theta = -90°`, mặt trái tiền cảnh).
- **Thông số Camera giải từ 26 mốc đối chiếu (`e1b_hero.camera.json`):**
  - `cam_loc = [243.311, -243.108, 133.331]`, `target = [0.376, -0.215, 16.363]`, `lens = 105.53 mm`, `az = -45.00°`, `el = +18.80°`, **`RMS = 9,96 px`**.

---

## 2. Bảng Kiểm Kê Chi Tiết 14 Nhóm Hạng Mục Kiến Trúc & Địa Hình Tự Nhiên (`v6`)

| # | Mã đối tượng | Hạng mục thiết kế `v6` | Số lượng / Kích thước chuẩn | Vật liệu PBR & Yêu cầu hình học |
|---|---|---|---|---|
| **1** | `ESR_plinth_solid` | Bệ sa bàn đá vuông vát gờ cổ điển 3 bậc | `1` khối đúc đặc `64,0 × 64,0 m` (gờ `65,7 × 65,7 m`), `z = 0,00 → 6,28 m` | Đá vôi xám phong hóa `old_stone_wall_02`, kín `2-manifold` (`open_edges = 0`, `non_manifold_edges = 0`) |
| **2** | `ESR_plinth_snow` + `ESR_plinth_boulders` | Thảm tuyết dày phủ 4 góc bệ vuông + gò tuyết đón thang ngoài + đá cuội chân tường | `1` khối tuyết `2-manifold` (`z = 6,02 → 8,40 m`) + tảng đá chân tường | Tuyết trắng mịn `snow_winter` (`roughness = 0.84`) + đá bazan đen sương giá |
| **3** | `ESR_outer_curtain_wall` + `ESR_outer_balustrade` | Vành tường thành phòng thủ vòng ngoài khắc chuỗi hốc vòm mù bán nguyệt mịn (`0` nhà đè lên!) | `R_out = 30,10 m`, `R_in = 28,10 m`, `z = 6,29 → 12,15 m`, **`36` hốc vòm mù** + lan can đá mở thoáng tại 4 cầu | Đá hộc xám đen `castle_wall_slates` + gờ đá `old_stone_wall_02`, `2-manifold` |
| **4** | `ESR_outer_stair_{south,east,north,west}` + `ESR_bridge_{south,east,north,west}` | Hệ thống 4 Bậc Tam Cấp Ngoài + 4 Cầu Vòm Đá Tứ Phương bắc qua hào băng | **`4` thang đá ngoài** (`slope = 37,71° <= 38°`) + **`4` cầu vòm đá** tại `-45°, +45°, +135°, -135°` (`end_piers = 4`, `cheek_overhang = 0,0 m`) | Đá cuội phủ tuyết `cobble_snowy` + thành cầu đá khắc `stone_trim` |
| **5** | `ESR_frozen_canal` + `ESR_ice_floes` | Hào nước xanh ngọc đóng băng + các mảng băng trôi trắng vát cạnh mềm mại | Vành khăn kín `2-manifold` `R = 24,64 → 28,06 m`, `z = 11,58 m` + **`36` mảng băng trôi** (tránh sạch 4 cầu) | Băng ngọc lam có vân sương giá + mảng băng trắng `2-manifold` |
| **6** | `ESR_lower_terrace_wall` + `ESR_foothill_snow_meadows` | Thềm chân núi rộng `Ø 49,2 m` bên trong lòng hào + 4 dải đồng tuyết nhấp nhô tự nhiên | `R = 11,50 → 24,60 m`, `z = 12,15 m`, lan can bờ kè mở thông tại 4 đầu cầu | Tường kè đá + đường dạo đá cuội + thảm tuyết chân núi uốn lượn |
| **7** | `ESR_gate_{south,east,north,west}` | **4 Cổng Hầm Vòm Đá Tạc Sát Vào Chân Vách Núi Đá Đen** dẫn thẳng vào hệ thống bên trong lòng núi | Đặt sát vách núi tại `R = 19,65 m` (`-45°, +45°, +135°, -135°`), lòng hầm sâu `2,25 m` thông suốt 100% + mỏm đá trán cổng `{name}_cliff_brow` + 2 đèn tường ấm | Khung đá cổ `wall_stone` đọng tuyết + đá khóa vòm + vách đá bazan đen phủ tuyết + vòm hầm tối sâu `portal_dark` |
| **8** | `ESR_mountain_trail` + `ESR_trailhead_rock_outcrops` + `ESR_mountain_trail_steps` + `ESR_mountain_trail_curbs` + `ESR_mountain_trail_rail_{posts,snow}` + `ESR_mountain_trail_railing` | **Đường Đá Xoắn Ốc (`1,60 vòng` CCW) Đúc Đặc Liền Vách Núi, Đá Lát Bậc Hướng Tâm Chồng Mí & Lan Can Nối Liền Sảnh Đỉnh** | Khởi đầu đặc đá tới đất `z = 12,14 m` (`u <= 0,22` + `6` mỏm đá chân dốc), mép trong ăn sâu `2,15 m` vào lòng vách núi (`inner_cliff_gap_samples = []`) & gầm ngoài cắm sâu `0,88 m` vào vai núi (`outer_under_gap_samples = []`); **`168` phiến đá bậc hình thang hướng tâm chồng mí `8%`** chôn sâu `-0,24 m` (`0` hở đáy, `0` hở chữ V); **`47` điểm trụ lan can** (`14` cột đèn đồng trục `0,000 mm`) nối khít `0,000 mm` vào Trụ Cổng Phải `+6,5°` Sân Đỉnh | Đá núi `mountain_rock` + đá cuội tuyết `cobble_snowy` + trụ đá `wall_stone` + xà gỗ sồi đen `timber_dark` + tuyết `snow` |
| **9** | `ESR_house_ladder_5..9` | **5 Thang Leo Vách Đá Sắt Rèn – Gỗ Sồi Buộc Đai Dây (`0` xẻ núi, ván cửa dày có thanh sắt chống xiên)** | **`5` chiếc thang leo** rộng `0,54 m` (2 thanh dọc sắt rèn bọc lõi gỗ sồi + bậc ngang cách đều `0,29 m` buộc đai dây/đồng + 2 tay nắm sắt cong Gooseneck + bậc ván sồi dày `10,5 cm` có thanh sắt chống xiên dưới mỏm vươn) áp sát vách đá `~78°` từ đường/sân lên thẳng cửa `ESR_tudor_house_5..9` | Sắt rèn `iron` + gỗ sồi đen `timber_dark` + đai dây gai/đồng `plaster_ochre`, kiểm `BVH == 0` với núi, nhà & thông |
| **10** | `ESR_guardhouse_0..3` + `ESR_tudor_house_0..9` + `ESR_cliff_foundations` | Cụm làng Tudor **thưa thoáng tự nhiên (`14` công trình)**: `4` Nhà Canh Gác bên 4 lối vào cổng núi + `5` nhà xóm chân núi + `5` nhà nép trên kệ đá triền núi | Tổng cộng **`14` công trình** (`max_r = 21,95 m < 24,60 m`), `6` biến thể kiến trúc, `15` ống khói đá, kệ móng đá bazan loe rộng 14 cạnh phủ tuyết (`0` bệ hộp vuông!) | Khung gỗ sồi đen Tudor + vữa kem/nâu ấm + mái phiến phủ tuyết + cửa sổ chia đố sáng vàng ấm (`emit = 0,46`), `open_edges = 0`, nghiêng `0,0°` |
| **11** | `ESR_snow_pine_*` | Bộ kit **3 biến thể** rừng thông núi cao phủ tuyết trắng tự nhiên | **`59` cây thông tuyết** (`42` cây ở 4 mũi góc bệ vuông + `9` cây rải cụm chân núi + `8` cây sườn đỉnh Đông Bắc) | Thân vỏ thông + tán kim xanh thẫm + mũ tuyết trắng dày `2-manifold`, `0` lơ lửng |
| **12** | `ESR_street_lamp_*` | Hệ thống đèn đường sắt rèn ánh vàng ấm (**14 đèn đường đồng trục `0,000 mm` trên trụ đá lan can + 2 đèn đôi trên 2 Trụ Cổng Sân Đỉnh!**) | **`24` cột đèn** (`8` đèn đơn ở 4 cầu/cổng + **`14` đèn đứng đồng tâm trên 14 trụ đá lan can đường núi** + **`2` cột đèn chùm đôi đứng đồng tâm trên 2 Trụ Đá Cổng Sân Đỉnh `-19,5°` & `+6,5°`**) | Sắt rèn đen mờ + lồng kính phát sáng ấm (`emit = 0,48 <= 0,50`), `lamp_railing_max_offset_m = 0,0` |
| **13** | `ESR_summit_mountain` + `ESR_dark_rock_crags` | **Khối Núi Đá Đen – Tuyết Nguyên Khối Liền Lạc (`240 × 60` — `0` khe hở cả trong lẫn ngoài đường lên đỉnh!)** | Lưới núi `240 × 60` kín `2-manifold` đắp vách trong cao hơn mặt đường `>= +0,46 m` suốt toàn tuyến & vai ngoài đỡ kín gầm đường (`100/100` điểm kiểm tia quét `= 0` hở!) + **`38` mỏm đá bazan đen đa diện** bám đất thoải | Atlas `2048 × 2048` theo độ dốc thật `normal.z` + chiếu UV 3D chống dãn cho vách dốc đứng (`normal.z <= 0,35`) |
| **14** | `ESR_summit_plaza` + `ESR_summit_balustrade` + `ES_p0_tower_root` | Sân Tròn Đỉnh Núi Cắm Trống Đá Vào Đỉnh Núi, Cổng Đôi `3,60 m` & **Tháp Đồng Hồ Thiên Văn Gothic Eryndor P0** | Sân tròn `R = 8,15 m, z = 27,10 → 29,52 m` (tường đá tròn `wall_stone` + cổng đón rộng `3,60 m` từ `-19,5°` tới `+6,5°` nối khít lan can đường lên `0,000 mm`); Tháp P0 `scale = 0,80`, đỉnh `z = 51,16 m` | Đá bazan đen P0 nguyên bản `lod = 1,0`, mặt đồng hồ & Hỗn Thiên Nghi vàng đồng sáng rõ (`zodiac_eccentricity_m = 0,000 m`) |

---

## 3. Đồ Thị Đi Bộ & Leo Thang Liên Thông (`walk_graph` — 32 Nút Liên Thông 100%)

- **Từ 4 góc bệ đá lên vành tường ngoài & qua 4 Cầu Tứ Phương:**
  `plinth_{south,east,north,west}` ↔ `outer_walk_{south,east,north,west}` ↔ `bridge_{south,east,north,west}` ↔ `quay_{south,east,north,west}` (`z = 12,15 m`).
- **Nhánh 1 — Đi thẳng qua 4 Cổng Hầm Sát Chân Núi vào Hệ Thống Ngầm Trong Lòng Núi:**
  `quay_{south,east,north,west}` ↔ `cliff_gate_{south,east,north,west}` (`R = 19,65 m`, sát vách núi đá đen) ↔ `mountain_inner_ring`.
- **Nhánh 2 — Men theo Đường Bậc Đá Xoắn Ốc (Có Lan Can Đồng Trục Đèn) lên Tháp Đồng Hồ & Leo Thang Lên 5 Nhà Bậc Núi:**
  `quay_north / quay_west` ↔ `trail_start_nw` (`+152°, z = 12,33 m`, đặc đá tới đất `12,14 m`) ↔ `trail_q1_south` ↔ `trail_q2_east_ne` ↔ `trail_q3_upper_sw` ↔ `summit_entry` (`-6,5°, z = 29,52 m`) ↔ `clocktower_entrance` (`0°, z = 29,72 m`); kết nối trực tiếp qua 5 chiếc thang leo `house_ladder_5..9` tới cửa cả 5 căn nhà trên bậc núi.
