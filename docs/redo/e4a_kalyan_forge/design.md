# Thiết Kế & Kiểm Kê Hạng Mục 1:1 (`design.md`) — House E4-A: Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona (`singularity-ganges-kalyan`, Bản Thật)

- **Ảnh Concept gốc khóa chuẩn (`Ground Truth`):** [`E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e4a_kalyan_forge_real_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_e4a_kalyan_forge_real_hero.jpg) (`1376 × 768`)
- **Slug dự án `Akunarch`:** `singularity-ganges-kalyan`
- **Tách mô-đun an toàn:** Giữ nguyên 100% `singularity_ganges_kalyan_parts.py` cho Bản Cơ Khí (`test_singularity_ganges_kalyan_mechanism*.py` `14/14` xanh); viết mới tách biệt hoàn toàn sang `singularity_ganges_kalyan_real_layout.py` và `singularity_ganges_kalyan_real_parts.py`.

---

## 1. Hệ Tọa Độ Chuẩn Song Song Khay Sa Bàn (`0,0°` — Không Xoay Chéo Kiến Trúc)

- Gốc `(0, 0, 0)` tại trung tâm khay sa bàn chữ nhật `18,0 × 13,8 m` (`x ∈ [-9,00; +9,00]`, `y ∈ [-6,90; +6,90]`):
  - **Cạnh tiền cảnh trái (`y = -6,90 m`, chạy dọc trục `X`):** Bến nước sông Hằng trong trẻo rải sỏi (`x ∈ [-4,65; +4,45]`), thuyền gỗ nan hai đầu nhọn neo sát bậc đá, Cầu thang đá trái (`8` bậc), Bể đá chữ nhật đựng nước tôi thép và Cầu thang đá phải (`6` bậc).
  - **Cạnh tiền cảnh phải (`x = +9,00 m`, chạy dọc trục `Y`):** Vách đất bồi phù sa nâu vàng tự nhiên kết hợp chân kè gạch đá hộc cổ rêu phong xếp nhiều lớp.
  - **Góc hậu (`(-9,00; +6,90)`):** Giao điểm chữ L của hai gian Nhà Xưởng Mái Tranh (`SGK_shed_left` dọc biên `-X` và `SGK_shed_right` dọc biên `+Y`), ôm lấy Cây Me Cổ Thụ ở trung tâm sân.
  - **Cao độ chuẩn (`Z`):**
    - Đáy bệ sa bàn đặc kín: `z_bot = -0,90 m`
    - Lòng sông Hằng rải sỏi: `z_riverbed = -0,52 m` · Mặt nước sông Hằng: `z_water = 0,00 m`
    - Bến đất & thềm đá neo thuyền: `z_landing = +0,24 m`
    - Mặt sân lát phiến đá sa thạch cổ: `z_court = +1,85 m`
    - Nền thềm đá hai gian nhà xưởng: `z_shed = +2,03 m` (`+0,18 m` trên mặt sân)
    - Mép hiên mái tranh: `z_eave = +5,32 m` (`3,29 m` thông thủy trên nền xưởng, lộ trọn 100% nội thất 2 gian) · Đỉnh bờ nóc mái tranh: `z_ridge = +6,68 m`
    - Đỉnh tán lá Cây Me Cổ Thụ: `z_top ≈ +15,8 m`

---

## 2. Bảng Kiểm Kê Chi Tiết & Số Đếm Hạng Mục Từ Ảnh Concept (`1376 × 768`)

| # | Hạng mục | Số lượng & Cấu tạo trên Concept gốc | Phương pháp dựng & Kiểm định |
|---|---|---|---|
| **01** | **Bệ đất bồi phù sa ven sông Hằng (`SGK_embankment_solid`)** | 1 khối sa bàn chữ nhật `18,0 × 13,8 m` khoét bậc bến nước góc trước-trái; vách đất nâu vàng lồi lõm tự nhiên có sỏi cuội nhỏ trên bờ phải | Lưới địa chất `2-manifold` đúc đặc kín đáy (`open_edges == 0`, `non_manifold_edges == 0`), nướng vật liệu đất phù sa đa lớp AO |
| **02** | **Kè đá hộc cổ rêu phong (`SGK_retaining_stone_*`)** | Trụ kè đá cao 7 lớp bên trái bến nước + kè chân vách trái, kè vách má thang trái, kè chân vách phải (2–5 lớp đá hộc xám rêu phong cao dần về góc phải) & mặt hậu | Các viên đá hộc vát cạnh đúc kín `2-manifold` xếp so le mạch vữa sâu, phủ rêu phong tự nhiên ở chân nước |
| **03** | **Dải nước sông Hằng & Đá cuội lòng sông (`SGK_river_water`, `SGK_river_pebble_*`)** | Dải nước xanh ngọc lục nhạt trong trẻo `~9,1 × 2,1 m` nhìn xuyên thấy đáy cát sỏi và `14` viên đá cuội rêu nửa chìm nửa nổi hai đầu bến | Khối nước đặc `2-manifold` truyền sáng nhẹ (`Alpha = 0,80`) + đáy sông sỏi cát + cuội rêu `12` cạnh |
| **04** | **Thuyền gỗ nan hai đầu nhọn & Dây neo (`SGK_wooden_boat`, `SGK_mooring_rope`)** | `1` thuyền gỗ ván nan dài `4,55 m`, hai mũi cong nhọn, vành mạn, sườn cong trong lòng, 2 ván mũi/lái + 2 ghế ngang giữa (0 nhân vật); buộc dây thừng vào mấu bậc đá phải | Dựng BMesh ván gỗ ghép kín `2-manifold`, `BVHTree.overlap == 0` với nước/bờ/bậc đá |
| **05** | **Hai cầu thang bậc đá & Bể đá tôi thép (`SGK_stair_left_0..7`, `SGK_stair_right_0..5`, `SGK_quench_trough`)** | Thang trái `8` bậc đá sa thạch xuống bến thuyền; Thang phải `6` bậc đá bản rộng cạnh Bể Đá Chữ Nhật Đựng Nước Tôi Thép (`~1,95 × 1,05 m`, chân bể tựa thềm dưới, thành bể nhô `0,62 m` trên mặt sân) + `1` chum đất nép chân trái bể | Phiến bậc đá vát gờ mòn tự nhiên dẫn liền mạch lên sân (`walk_graph` liên thông 100%), bể đá khoét lòng chứa nước trong |
| **06** | **Sân lát phiến đá sa thạch cổ (`SGK_courtyard_paving`)** | Mặt sân lát phiến đá sa thạch chữ nhật xếp so le kèm dải đá bó vỉa (`curbstones`) dày dọc mép tường chắn trước & thềm 2 gian nhà | Đúc kín `2-manifold` + hàng phiến đá viền nổi tạo gờ bóng đổ thật |
| **07** | **Cây Me Cổ Thụ trung tâm (`SGK_tamarind_tree`)** | `1` đại thụ me cổ thụ thân xoắn gân guốc, rễ bạnh lớn bám sân đá ngay góc giao chữ L, cành lớn vươn rộng tỏa tán lá me kép che rợp hai mái tranh | Chuẩn hóa sạch từ `trellis_cay_me_agy_3d_ComfyUI_00006.glb` (`lean < 1,5°`, đáy `(0,0)`, `open_edges == 0`, phóng nhẹ gốc thân xoắn, `0` xuyên mái) |
| **08** | **Gốc gỗ lớn kê Đe Sắt Rèn chính (`SGK_anvil_stump`)** | `1` gốc cổ thụ rễ bạnh có rêu khe rễ đặt ngay trước gốc me, trên mặt kê Đe Sắt Rèn mũi nhọn hướng trái + `2` kìm sắt dài đặt dưới chân phải (0 hộp sắt dưới đe) | Chuẩn hóa sạch từ `e4a_anvil_stump_00001.glb` (`open_edges == 0`, `lean < 1,0°`, tách PBR gỗ mờ & thép rèn bóng mờ) |
| **09** | **Lò Nung Thép Wootz (`SGK_ukku_furnace`)** | `1` lò bầu đất sét nung vòm chuông có cổ ống khói trên nền gạch tròn đỏ cam (`Ø ~3,85 m`), sườn phải lộ mảng `~28` viên gạch chịu lửa, cửa vòm rực lửa than đỏ cam ấm (`emit <= 0,50`) + nắp đất nung dựng trái + nồi nấu thép `Ukku`, kìm sắt, búa, ống bễ da nối lỗ gió phải | Dựng chi tiết BMesh `2-manifold` từng viên gạch lộ, cửa vòm, than rực lửa, nồi nấu, ống bễ & dụng cụ |
| **10** | **Hai gian Nhà Xưởng Khung Gỗ Mái Tranh chữ L (`SGK_shed_left`, `SGK_shed_right`, `SGK_thatch_roof`)** | Gian trái (`4` cột hiên + cột hậu) & Gian phải (`4` cột hiên + cột hồi) trên chân tảng đá, đủ thanh chống xiên (`knee braces`), vì kèo tam giác đầu hồi, tường trát đất vàng nứt chân chim, mái tranh rơm `4` tầng dày có sống nóc bó rơm & nẹp tre/gỗ ngang | Khung gỗ + tường đất nứt + mái tranh đa tầng đúc sạch `2-manifold` (`open_edges == 0`), tách khéo quanh thân me (`0` overlap) |
| **11** | **Vũ khí thép Wootz, Đe phụ, Dụng cụ rèn & Chum vại gốm** | Gian trái: `2` giá vũ khí gỗ cắm kiếm cong `Talwar` & giáo thép Wootz sáng bóng, `2` đe phụ trên bệ gỗ, `1` đôn gỗ, bộ kìm búa treo tường, chum đất góc trước & cụm vò cao góc trong. Gian phải: kệ khung gỗ treo tường, bàn thấp, `2` giá giáo/kiếm & thanh thép, `1` đe phụ trên bệ gỗ vuông, cụm chum gốm có quai đầu phải (tổng chuẩn hóa: `4` giá vũ khí, `10` dụng cụ treo/gác, `14` chum vò đất gốm, `3` đôn/bệ gỗ phụ) | Dựng chi tiết PBR sắc nét: lưỡi kiếm cong Talwar có rãnh máu & chuôi đĩa Ấn Độ ánh thép Wootz (`metallic = 0,94, roughness = 0,22`) |

---

## 3. Kết Quả Kiểm Định 5 Mảnh TRELLIS Trong `comfy\` & Phương Án Xử Lý

1. **`trellis_cay_me_agy_3d_ComfyUI_00006.glb` (`699.866` tris, tex `4K`, `thin = 0,862`):** ✅ **DÙNG CHÍNH** — Khối 3D tròn đều 4 mặt, rễ bạnh & tán lá đầy đặn; gốc bị nghiêng khung camera `+15,55°` theo trục `Y` và có `9` cạnh biên hở → chuẩn hóa trong `prep_sculpts.py` về thẳng đứng `< 1,0°`, trượt phẳng đáy `0,0°`, tâm đế `(0, 0)`, đóng kín `open_edges == 0`, phóng nhẹ thân/rễ bạnh và giảm lưới sạch về `~138k` tam giác.
2. **`e4a_tamarind_tree_e4a_tamarind_tree_00001.glb` (`29.911` tris, `64` đảo rời, `767` cạnh hở):** ❌ **LOẠI BỎ** — Bản cũ bị vỡ nát rễ thành mảnh tam giác xám lơ lửng và lá thưa rách; thay hoàn toàn bằng `trellis_cay_me_agy` ở trên.
3. **`e4a_anvil_stump_e4a_anvil_stump_00001.glb` (`44.994` tris, `open_edges = 0`, `thin = 0,955`):** ✅ **DÙNG CHÍNH** — Khối gốc gỗ rễ bạnh & đe sắt kín khít tuyệt đẹp; chuẩn hóa xoay hướng mũi đe sang trái như Concept, thẳng đứng `< 0,5°`, tâm đế `(0, 0)`, `open_edges == 0`, tinh chỉnh tách độ bóng kim loại thép rèn trên thân đe và rêu nhẹ khe rễ dưới chân.
4. **`e4a_thatch_roof_e4a_thatch_roof_00001.glb` (`44.951` tris, nghiêng phối cảnh `-21,7°`):** ❌ **DỰNG MỚI PBR SẠCH `2-MANIFOLD`** — Phôi đúc từ góc ngửa từ dưới lên nên bị méo phối cảnh nặng (`22,3°`), nếu cắt ghép sẽ hở mặt cắt và bết vân rơm phẳng; dựng mới mái tranh rơm 4 tầng dày có sống nóc bó rơm, thanh nẹp tre ngang và khung vì kèo gỗ chữ A khớp 100% hai gian nhà.
5. **`e4a_weapon_rack_e4a_weapon_rack_00001.glb` (`27.998` tris):** ❌ **DỰNG MỚI PBR SẠCH `2-MANIFOLD`** — Phôi TRELLIS gộp chung gỗ và lưỡi kiếm vào 1 texture nâu xỉn (`lum_p50 = 0,245, metallic = 0`), làm mất hoàn toàn ánh thép Wootz sáng bóng của kiếm cong Talwar & mũi giáo trên Concept; dựng mới bộ giá gỗ + kiếm cong Talwar chuôi đĩa Ấn Độ & giáo lá liễu bằng thép Wootz PBR (`metallic = 0,94, roughness = 0,22`) sáng sắc nét.
