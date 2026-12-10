# Đặc Tả Thiết Kế & Kiểm Kê Hạng Mục (`design.md`) — House A4: Nội Hải Hồ Bán Nguyệt & Đài Phong Ấn 4 Tầng Kết Giới (`crescent-ward-altar`, Bản Thật)

- **Mã công trình:** `a4_crescent_moon_sea` · **Slug dự án:** `crescent-ward-altar`
- **Hành tinh:** `Akunalia` (`cowriter_entity_id = 431` — *Hồ Bán Nguyệt*, cửa ngõ bốn tầng kết giới).
- **Ảnh Concept gốc khóa 1:1 (`Ground Truth`):** [`E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a4_crescent_moon_sea_real_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_a4_crescent_moon_sea_real_hero.jpg) (`1376 × 768`).
- **Thông số Camera phối cảnh giải từ 16 mốc đối xứng (`camfit.py`):**
  - `az = -91,85°`, `el = +36,35°`, `D = 176,30 m`, `lens = 97,03 mm` (cảm biến ngang `36 mm`), `target = [-1,051; -2,248; +3,014]`, sai số **`RMS = 5,22 px`**.
- **Ràng buộc khóa cứng:** Dựng bản `.glb` nén JPEG Draco (`<= 600.000` tam giác), **không chạy KTX2**, **không đẩy Selorson**, **không commit git**, **không xóa file cũ**.

---

## 1. Hệ Trục & Quy Hoạch Đồng Tâm — Lưỡi Liềm

1. **Tâm Đài Phong Ấn Trung Tâm `(0, 0)` (đồng tâm tuyệt đối `0,0 mm`):**
   - `+X` (`0°`, Đông), `+Y` (`+90°`, Bắc), `-X` (`180°`, Tây), `-Y` (`-90°`, Nam): **Bốn Sừng Đá Cong Hướng Tâm Khắc Cổ Tự (`Horn_E, Horn_N, Horn_W, Horn_S`)** uốn cong đều vào tâm Hồ Xoáy `(0, 0)` đối xứng bậc 4 tuyệt đối!
   - `+45°` (Đông Bắc): **Bia Đá Trăng Khuyết (`a4r_crescent_stele.glb`)** đặt trên bệ đá cổ giật cấp quay mặt chính diện hướng `-135°` (Tây Nam) nhìn thẳng dọc trục chính qua Hồ Xoáy ra Bến Thuyền.
   - `-135°` (Tây Nam): **Cầu Thang Hướng Tâm Tây Nam + Cầu Thang Bến Nước** dẫn xuống đón **Thuyền Mui Gỗ**.
   - `+135°` (Tây Bắc): **Cầu Thang Hướng Tâm Tây Bắc + Cầu Vòm Đá (`Cave Bridge`)** dẫn thẳng vào **Cổng Vòm Hang Đá Tối** trên vách núi trái.
   - `-45°` (Đông Nam): **Cầu Thang Hướng Tâm Đông Nam** nối từ Đài Bát Giác sang hành lang Đông Nam `Ring 1` (khép kín lan can mặt ngoài theo yêu cầu tác giả, không để mố cầu cụt đâm vào vách phải).
2. **Tâm Vòng Cung Vịnh Bán Nguyệt `(bx, by) = (-1,66; +1,80) m`, `R_BAY = 20,50 m` (`Ø tổng thể ~45,6 m`):**
   - Mở rộng vùng vịnh tiền cảnh phía Tây Nam (`rộng ~5,8–6,8 m` từ vành hành lang ra mặt cắt kính) để thuyền mui gỗ dài `8,4 m` đậu thoáng đãng trước chân bậc thang (`>= 1,25 m` cách mọi bậc và ghềnh đá).
   - Cao độ chuẩn: `Z_BOT = -2,20 m` (đáy sa bàn kín), `Z_BED = -0,95 m` (đáy cát lòng vịnh), `Z_WATER = +0,55 m` (mặt nước ngọc bích, chiều dày mặt cắt kính `1,50 m`).

---

## 2. Bảng Kiểm Kê Chi Tiết Mọi Hạng Mục Đếm Từ Ảnh Concept

| # | Hạng mục | Số lượng & Kích thước | Cấu tạo hình học & Vật liệu PBR |
|---|---|---|---|
| **01** | **Đáy Cát Lòng Vịnh & Viền Bãi Cát Tiền Cảnh (`Seabed & Sand Shoal`)** | `1` khối đặc tròn `Ø ~45,6 m`, `z = -2,20 .. -0,85 m` + `1` mỏm đá bazan kẹp mép trước (`θ = -102°`) | Đúc đặc `2-manifold` (`non_manifold_edges == 0`); lòng vịnh cát vàng nhạt gợn sóng nhẹ, viền gờ cát nổi phía trước mặt cắt kính nước đúng như ảnh gốc, điểm 1 mỏm đá đen phân tầng tại `u ≈ 545, v ≈ 725`. |
| **02** | **Mặt Nước Ngọc Bích & Mặt Cắt Kính Nước Vòng Cung (`Jade Water & Glass Cutaway`)** | `1` khối nước kín lấp vịnh tại `Z_WATER = +0,55 m` (`θ_cut = -148° .. -68°` phía trước + khe vịnh Đông Bắc) | Mặt trên gợn sóng ngọc lam trong trẻo; vách mặt cắt vòng cung phía trước dùng kính nước truyền sáng (`Transmission = 0,88`, `alpha = 0,30`, `IOR = 1,333`) nhìn xuyên rõ các tảng đá ngầm phủ rêu xanh và đáy cát bên dưới. |
| **03** | **Tảng Đá Ngầm Phủ Rêu Dưới Lòng Vịnh (`Submerged Mossy Reef Rocks`)** | `11` cụm tảng đá ngầm phân tầng (`z_top <= +0,32 m`, nằm trọn dưới mặt nước) | Đa diện đá trầm tích xói mòn phủ rêu xanh lục thẫm (`submerged_moss_rock`), bố trí khớp vị trí nhìn xuyên qua lớp kính nước tiền cảnh & hai eo vịnh, `0` va chạm thuyền/thang. |
| **04** | **Vách Đá Lưỡi Liềm Chính Trái – Bắc – Đông Bắc (`Main Crescent Cliff`)** | `1` khối núi lưỡi liềm đúc đặc từ `Z_BOT = -2,20 m` lên đỉnh `15,4 m` (`θ = -150° → 180° → +90° → mũi nhọn +48°`) + `34` ghềnh đá bazan phân tầng | Đá bazan / đá xám nứt gãy phân tầng phủ rêu tự nhiên `360°` cả mặt vịnh lẫn mặt lưng ngoài (`0` tường trụ trơn, `0` gạch xây phẳng, `non_manifold_edges == 0`); vuốt nhọn thành mũi sừng trăng lưỡi liềm phía Đông Bắc đúc đặc tới đáy. |
| **05** | **Vách Đá Lưỡi Liềm Bờ Phải (`Right Crescent Cliff`)** | `1` khối núi lưỡi liềm đúc đặc từ `Z_BOT = -2,20 m` lên đỉnh `11,2 m` (`θ = -66° → 0° → mũi nhọn +26°`) + `18` ghềnh đá phân tầng | Đá xám bazan vát cạnh nứt khe dọc chéo sắc nét đúng chất ảnh `c4_right_bridge_cliff.png`, vuốt nhọn mũi lưỡi liềm thứ hai ở Đông Bắc, khoét sảnh đá phẳng đón Cầu Vòm Phải. |
| **06** | **Cổng Vòm Hang Đá Tối (`Cliff Cave Portal`)** | `1` cổng vòm cuốn đá cổ tại `θ = +135°`, `z_floor = 6,20 m` | Khoét sâu lòng hang đá tối thẫm (`cave_abyss`) ăn vào vách núi trái (không đặt vòm rời chơ vơ trên đỉnh đá), khung vòm đá chạm rêu cổ kính đón thẳng đầu trên Cầu Vòm Trái. |
| **07** | **Thác Nước Trắng Từ Khe Đá & Bọt Chân Thác (`4 Cliff Waterfalls`)** | `4` dòng thác tại `θ = +166°, +155°, +145°, +128°` (dòng thứ 4 đổ dưới gầm Cầu Hang Đá) | Mỗi thác xuất phát từ **hốc nguồn suối đá tối trên vách** (`KINH_NGHIEM` §15), màn nước cong liền khối dùng vật liệu sọc nước dọc (`falls_streak`) + cụm bọt tung & vòng gợn bọt đa giác bất đối xứng tự nhiên (`0` đĩa tròn "trứng ốp"). |
| **08** | **Rừng Thông Xanh Sẫm Trên Đỉnh Vách (`Dark-Green Conifer Pines`)** | `19` cây thông lá kim nhiều tầng nón (`15` dọc sống vách trái, `1` hốc phải cửa hang, `2` sườn lưng Bắc, `1` bờ vách phải) | Cây thông lá kim cổ thụ nhiều tầng cành nón xòe tự nhiên tán xanh rừng thẫm (`metallic = 0,0`, `roughness = 0,86`, `lean = 0,0°`), bám chắc trên thềm rêu đỉnh vách (`floating == []`). |
| **09** | **Vành Hành Lang Đá Cổ Khuyết Mở Hai Bên (`Outer Broken Colonnade Ring 1`)** | Bán kính `r = 10,60 .. 13,05 m`, `z = 2,95 m` (thềm phụ mặt Nam `z = 3,52 m`), khuyết mở tại Đông Bắc (`+22° .. +66°`) & khe Bến Thuyền (`-142° .. -128°`) | Vách cong đá cổ rêu phong đúc đặc xuống `Z_BOT`, có **hành lang cột âm tối** chạy quanh chân mặt nước, hàng con-sơn răng cưa đá cổ (`dentils`), mặt đường lát phiến đá rêu và gờ lan can bảo vệ. |
| **10** | **Thềm Tròn Giật Cấp & Đế Hồ Xoáy Bát Giác (`T1 ⊃ T2 ⊃ T3` & `Octagonal Vortex Basin`)** | `T1` (`r = 9,35 m, z = 2,95 m`) ⊃ `T2` (`r = 7,35 m, z = 3,72 m` + bệ Đông Bắc `z = 4,90 m`) ⊃ `T3` Bát Giác (`r = 4,55 m, z = 4,55 m`), lòng xoáy `r_in = 3,45 m` | Đúc đặc `T_{k+1} ⊂ T_k` (`cantilever == 0`), phào gờ Tu-Di đá cổ phủ rêu; viền miệng bát giác khảm **rãnh cổ tự phát sáng xanh ngọc lục bảo**; lòng hồ là **phễu nước xoáy 3D xoắn ốc** hút sâu xuống tâm tối kèm dải bọt xoáy ngọc lam. |
| **11** | **Bốn Sừng Đá Cong Hướng Tâm Khắc Cổ Tự (`4 Radial Curved Rune Horns`)** | `4` Sừng Đá Cong tại `N (+90°)`, `S (-90°)`, `W (180°)`, `E (0°)` (`r_base = 5,68 m → r_tip = 3,96 m, z_tip = 11,72 m`) | Đối xứng quay bậc `4` (`90°`) chuẩn từng milimét trên 4 bệ đá vuông giật cấp; tất cả đều uốn cong vào tâm Hồ Xoáy, khắc rãnh âm **cổ tự phát sáng xanh ngọc lục bảo (`emerald-cyan`)** trên cả 4 mặt. |
| **12** | **Bia Đá Trăng Khuyết Đông Bắc (`Normalized TRELLIS Crescent Stele`)** | `1` đại bia điêu khắc tại `+45°` (`r = 6,75 m`, cao `10,52 m`), quay hướng `-135°` | Chuẩn hóa sạch từ `trellis_bia_trang_nguyet_agy_3d_ComfyUI_00002.glb` -> `parts\a4r_crescent_stele.glb`: xoay bù camera về thẳng đứng (`< 1,5°`), tâm đế `(0, 0)`, đồng bộ chất đá rêu cổ ở mặt lưng không tối đen/trắng bệch, đóng kín `open_edges == 0`, đặt lộ trọn 100 % chân chạm trổ trên bệ đá Đông Bắc. |
| **13** | **Hệ 3 Cầu Thang Hướng Tâm, Thang Bến & Cầu Vòm Hang Đá (`Stairs & Cave Arch Bridge`)** | `3` thang hướng tâm (`SW, NW, SE`) + `1` thang bến nước (`SW`) + `1` cầu vòm đá (`NW Cave Bridge`) | Mọi thang có 2 má thang phẳng thu mượt vào 4 trụ vuông (`cheek_overhang == 0`), đã bỏ thang thừa phía sau Bia Đá để đúc bệ lớn vững chắc `7,84 m × 4,44 m`; cầu vòm hang đá có cuốn vòm trụ đỡ + lan can đá liền mạch `h = 0,90 m`, `walk_graph` 10 nút liên thông 100 %, `BVHTree.overlap == 0`. |
| **14** | **Thuyền Mui Gỗ (`Wooden Canopy Boat`)** | `1` thuyền gỗ dài `8,40 m`, rộng `2,15 m` đậu tại vùng nước thoáng Tây Nam trước chân Thang Bến | Thân ván gỗ tếch cong vút 2 mũi, sàn khoang & ghế ngang, mui vòm đan mây tre vàng ấm; nổi đúng cốt `Z_WATER = +0,55 m`, cách bậc thang & đá ngầm `>= 1,25 m` (`0` va chạm). |
