# Đặc Tả Thiết Kế & Kiểm Kê Chi Tiết 1:1 (`design.md`) — House E7: Đại Thụ Sồi Avalon & Vòng Cự Thạch Stonehenge (`singularity-stonehenge-avalon`, Bản Thật)

- **Mã công trình:** `e7_stonehenge_avalon`
- **Slug dự án:** `singularity-stonehenge-avalon`
- **Ảnh Concept gốc khóa chuẩn (`Ground Truth`):** [`E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e7_stonehenge_avalon_real_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_e7_stonehenge_avalon_real_hero.jpg) (`1376 × 768`)
- **Ranh giới bảo toàn:** Giữ nguyên tuyệt đối `singularity_stonehenge_avalon_parts.py` cho Bản Cơ Khí (`11/11` bài test cơ khí xanh); tách toàn bộ Bản Thật sang `singularity_stonehenge_avalon_real_layout.py` & `singularity_stonehenge_avalon_real_parts.py`.

---

## 1. Hệ Tọa Độ Thiết Kế & Thông Số Giải Camera (`camfit.py`)

- **Hệ trục thiết kế chuẩn (`Sanctum Space` → `Blender World`):**
  - Góc nhìn mặc định `"Khung chuẩn"` của sân khấu `akunarch.exe` đặt tại phương vị `az = -45,0°` (`(+X, -Y)` nhìn về gốc `(0, 0)`).
  - Đặt hệ tọa độ thiết kế trực giao `(sx, sy, z)` xoay `-45°`:
    - `+sx`: sang phải khung hình Hero → `(+1/√2, +1/√2, 0)`
    - `+sy`: lùi sâu vào hậu cảnh Bắc / Đông-Bắc → `(-1/√2, +1/√2, 0)`
    - `-sy`: tiến ra tiền cảnh Nam / Tây-Nam (Làng cổ Celtic) → `(+1/√2, -1/√2, 0)`
- **Thông số tổng thể giải từ 16 mốc trên ảnh gốc:**
  - Đường kính ngoài đĩa đế đồng cổ tự: `Ø = 72,00 m` (`R_BASE = 36,00 m`, `z = 0,00 .. 2,00 m`).
  - Vòm bán cầu pha lê kết giới: `R_DOME = 32,35 m` (`Ø = 64,70 m`), chân vòm tại `z = 2,00 m`, cao vòm `H_DOME = 36,85 m` (`z_apex = 38,85 m`), chừa dải rãnh cổ tự ngoài rộng `3,65 m` chạy trọn `360°`.
  - Tâm Gò Thánh Địa Stonehenge: `(sx = 0,00 m, sy = +5,40 m, z = 4,95 m)` — nâng cao hơn thềm Làng Celtic phía Nam (`z = 2,25 .. 3,15 m`, `sy = -15,0 .. -30,8 m`) để 3 vòng trận đồ cổ tự nằm thoáng phía trên mái nhà cổ và giữ khoảng cách an toàn `> 6,5 m` tới thành sau vòm kính.

---

## 2. Bảng Kiểm Kê Đánh Số Toàn Bộ Hạng Mục Trên Concept

| STT | Nhóm | Định danh Node / Mesh | Số lượng | Kích thước & Bố cục chuẩn 1:1 | Vật liệu PBR & Ràng buộc hình học |
|---|---|---|---|---|---|
| **01** | Đế & Cổ tự | `SSA_base_disc` | `1` khối đặc | `Ø 72,00 m` (`R = 36,00 m`), `z = 0,00 .. 2,00 m`, gờ vát 3 bậc + lòng rãnh cổ tự `r = 32,55 .. 35,55 m` | Đồng cổ `metal_plate_02` + đá phiến tối `castle_wall_slates`; **`2-manifold` (`open_edges = 0`, `non_manifold = 0`)** |
| **02** | Đế & Cổ tự | `SSA_rune_ring_outer` | `1` chuỗi (`96` ký tự) | `r = 33,05 .. 35,15 m` chạy trọn `360°` kèm 2 chỉ viền đồng-vàng ấm & xanh ngọc | Cổ tự Elder Futhark phát sáng xanh ngọc – vàng ấm (`emission = 0,38 <= 0,40`) |
| **03** | Địa hình | `SSA_ground_turf` | `1` khối đặc | `R = 32,20 m`, gò Thánh địa `z = 4,95 m` thoải xuống thềm Làng Celtic `z = 2,30 m`, có đường đất nện ấm | Cỏ rêu `aerial_grass_rock` + `mossy_cobblestone` + đất `brown_mud_leaves_01` nướng 2K; **`2-manifold`** |
| **04** | Trận đồ | `SSA_rune_ring_sanctum_outer`, `SSA_rune_ring_sanctum_mid`, `SSA_rune_ring_inner` | `3` vòng đồng tâm | Quanh `(0, +5,4 m)`: `R1 = 19,8 m` (72 cổ tự), `R2 = 15,2 m` (56 cổ tự + sao kỷ hà 12 dây cung), `R3 = 10,8 m` (44 cổ tự vàng-ngọc) | Khắc nổi mỏng bám sát mặt cỏ rêu, phát sáng xanh băng & vàng ấm (`emission <= 0,38`) |
| **05** | Cự thạch | `SSA_sarsen_pillar_0..13` & `SSA_sarsen_lintel_0..5` | `14` trụ + `6` xà ngang | Cổng Trilithon tiền cảnh thấp (`h = 6,5 m` không chắn tầm nhìn rương) + cung Đại Trilithon Tây/Tây-Bắc/Bắc (`h = 10,6 .. 13,6 m`) + trụ gác Đông & nội vi | Đá nguyên khối `rock_face_03` + rêu chân đá `mossy_rock` vát cạnh tự nhiên đa diện, **`2-manifold`**, `BVH overlap == 0` |
| **06** | Cự thạch | `SSA_bluestone_0..5` | `6` trụ đá nhỏ | Cao `2,8 .. 4,6 m` xen kẽ dọc vòng cổ tự giữa/trong và tảng đá rêu nằm nghiêng | Đá xanh xám rêu phong `mossy_rock`, **`2-manifold`** |
| **07** | Tâm điểm | `SSA_chest_dais` & `SSA_root_pedestal` | `1` thềm + `22` rễ xoắn | Thềm đá tròn 3 bậc (`R = 4,30 m`) + chùm 22 rễ cổ thụ xoắn vươn rộng `Ø 8,6 m` ôm lõi trụ rãnh nâng đỡ đáy rương ở `z = 7,75 m` | Đá cổ `old_stone_wall_02` + vỏ rễ sồi `bark_willow_02`, **`2-manifold`** |
| **08** | Tâm điểm | `SSA_octagon_chest` & `SSA_blue_crystal` | `1` rương mở nắp + `1` tinh thể | Rương đá bát giác rộng `Ø 5,45 m`, thân cao `1,95 m` chạm nổi hoa văn đan dây Celtic 8 mặt, nắp mở `108°` hướng Đông-Bắc lòng phát sáng ngọc; giữa là Tinh thể đa diện lam ngọc cao `3,55 m` trên đài hoa đá 8 cánh | Map chạm nổi Celtic 2K + đồng cổ; lòng nắp `emit = 0,34`; Tinh thể xanh băng rực rỡ `emit = 0,58 <= 0,60`; **`2-manifold`** |
| **09** | Cổ thụ | `SSA_avalon_oak` (`parts\e7r_avalon_oak.glb`) | `1` đại thụ TRELLIS | Đặt tại `(sx = +4,2 m, sy = +13,4 m, z = 4,65 m)`, cao `25,6 m`, tán rộng `27,8 m`, mặt `-Y` khảm **Phù Điêu Tròn Cổ Tự** lộ rõ ngay bên phải nắp rương | `86.150` tris, `open_edges = 0`, `non_manifold = 0`, `lean = 1,45° < 1,5°`, cách mặt trong vòm kính `>= 0,55 m` (`0` xuyên vòm) |
| **10** | Làng Celtic | `SSA_roundhouse_0..2` + `SSA_village_cottage_front` | `3` nhà tròn + `1` chòi kho tròn | Tường đá hộc xây tròn + cổ vách đan liễu + khung cửa gỗ + mái tranh rơm xếp 4 tầng nón phủ rêu có vòng đai gỗ & chóp đỉnh (`Ø 10,8 m` hai cánh, `Ø 7,0 m` tiền cảnh) | Đá `old_stone_wall_02`, gỗ `brown_planks_03`, mái tranh `thatch_roof_angled` pha rêu `roughness >= 0,88`; **`2-manifold`** |
| **11** | Làng Celtic | `SSA_rect_house_0..1` | `2` nhà chữ nhật | `#0` (`6,6 × 8,0 m`, tường đá đầu hồi mở cửa chính diện); `#1` (`8,2 × 6,0 m`, tường gỗ-đá mở cửa mặt bên kèm ghế gỗ); mái tranh dốc đôi phủ rêu | Đá cổ + gỗ sồi + mái tranh rơm đốm rêu xanh tự nhiên; **`2-manifold`** |
| **12** | Phụ trợ Làng | `SSA_stone_well`, `SSA_small_shed`, `SSA_wooden_cart`, `SSA_fence_0..3`, `SSA_flank_tree_0..2` | Giếng + lán + xe kéo + 4 rào + 3 lùm cây | Giếng đá mái gỗ dốc ở sân giữa (`sx = +2,8, sy = -26,4`), xe kéo 2 bánh ngõ trái, lán củi + chóp gỗ bên phải, 4 dải tường đá cuội kèm hàng cọc gỗ mở cổng Nam, 3 lùm cây sồi/bụi rậm hai bên cánh trong lòng vòm | Đầy đủ vật liệu PBR 2K, toàn bộ cây nằm gọn trong vòm (`0` xuyên vòm), `BVH overlap == 0` |
| **13** | Kết giới | `SSA_dome_base_collar` & `SSA_glass_dome` | `1` vành đồng + `1` vòm pha lê | Vòm bán cầu mỏng đơn lớp `R = 32,35 m`, `H = 36,85 m` | `alphaMode = "BLEND"`, lòng vòm trong suốt `alpha = 0,020`, viền rìa dịu & vòng trận đồ cổ tự mờ trên chóp vòm (`alpha = 0,22`, `emit = 0,26 <= 0,40`), `0` đục trắng, `0` đen bounce |

---

## 3. Đồ Thị Giao Thông Đi Bộ (`walk_graph` — 14 Nút Liên Thông 100%)

Toàn bộ lối đi từ cổng rào đá tiền cảnh qua Làng Celtic lên Gò Thánh Địa qua Cổng Cự Thạch tới Bệ Rương Tinh Thể & Đại Thụ Sồi Avalon liên thông 1 thành phần duy nhất, độ dốc mọi chặng `<= 22°`, kiểm tra raycast ngang tầm thắt lưng (`z + 0,45 m`) không bị tường rào hay trụ đá chắn ngang:
- `south_gate` ↔ `village_square` ↔ `{well_plaza, roundhouse_1_door, rect_house_0_door, rect_house_1_door, granary_front_door}`
- `village_square` ↔ `west_lane` ↔ `roundhouse_0_door`
- `village_square` ↔ `east_lane` ↔ `{small_shed_entry, roundhouse_2_door}`
- `village_square` ↔ `hillside_path` ↔ `trilithon_portal_south` ↔ `sanctum_ring_mid` ↔ `chest_altar_front` ↔ `avalon_oak_medallion_front`.
