# Sổ Cái Nghiệm Thu & Tự Chấm Trung Thực — `e2_nambo_wild_cavern` (`singularity-nam-bo-forest` · Bản Thật)

- **Ngày thực hiện:** `2026-12-05` (`Antigravity` — Quy trình `/lam-lai-cong-trinh e2_nambo_wild_cavern`)
- **Ảnh Concept gốc khóa 1:1:** `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e2_nambo_wild_cavern_real_hero.jpg` (`1376 × 768`)
- **Tách biệt kiến trúc an toàn:** Giữ nguyên 100% `E:\Akunarch\bin\scripts\monuments\singularity_nam_bo_forest_parts.py` & `singularity-nam-bo-forest_mechanism.glb` (`14/14` test cơ khí xanh trong `0,038s`); viết độc lập Bản thật vào:
  - `E:\Akunarch\bin\scripts\monuments\singularity_nam_bo_forest_real_layout.py`
  - `E:\Akunarch\bin\scripts\monuments\singularity_nam_bo_forest_real_parts.py`
  - `E:\Akunarch\bin\scripts\monuments\assemble_singularity_nam_bo_forest.py`
  - `E:\Akunarch\bin\scripts\monuments\tests\test_singularity_nam_bo_forest_real.py` (`6/6` test Bản thật xanh trong `0,010s`)
- **Thành phẩm `.glb` chính thức bản `v2` (JPEG + RGBA Draco, không chạy KTX2):**
  - `E:\Akunarch\projects\singularity-nam-bo-forest\clockwork\singularity-nam-bo-forest.glb` (`23,78 MB` · đồng bộ ra `projects\singularity-nam-bo-forest\singularity-nam-bo-forest.glb`)
  - **Tam giác:** `361.096` unique / `542.372` instanced (`<= 600.000`) · `5` cụm `part_*` · `26/26` cặp `BVHTree.overlap == 0` · `10/10` khối đặc `open_edges == 0, non_manifold_edges == 0`.
  - **Nâng cấp `v2` theo góp ý trực tiếp của tác giả:**
    1. Xóa bỏ 100% kiểu trải UV sọc sơn song song / múi ô trên núi; chuyển sang chiếu `Triplanar 2D` nền đất mùn rừng + phủ kín cả đỉnh vách, 5 ngọn núi karst và toàn bộ mặt hậu `180°` bằng **`1.606` bụi cây lá nhỏ `ALPHA-MASK` (`alphaCutoff = 0,42`) + `2.155` khóm cỏ rừng/dương xỉ núi 3D + `38` cây rừng `TRELLIS`** (vẫn chừa lộ tự nhiên ~18% vách đá dốc & mỏm đá vôi xám trọc).
    2. Chuyển **7 Phiến Đá Sừng Nam Bộ** từ 1 lưới nhân bản sang **7 lưới điêu khắc `2-manifold` độc bản hoàn toàn khác nhau** (`dài 2,18..3,06 m`, bất đối xứng, có rãnh nứt bể chữ V & vết sứt mẻ rìa cạnh 3D thật trên nền đá bazan đen bóng ướt `roughness = 0,17`, mặt đặt chân vát phẳng nhấp nhô cao thấp `+0,17..+0,35 m` để chạy nhảy qua).

---

## 1. Các Quyết Định Kỹ Thuật (`Rulings`)

- **Ruling: Chọn `trellis_dai_thu_dau_rai_3d_ComfyUI_00008.glb` làm phôi Đại thụ Dầu Rái (`e2r_dau_rai_tree.glb`) và gọt bỏ trụ vách đá dính sau lưng — `e2_dau_rai_tree_00001.glb` bị bết khối rêu dưới tán trong khi bản `00008` tách rõ thân gân guốc & tầng tán đẹp, chỉ dính cột đá ở `y > +0,20` — Cắt sạch `43.881` đỉnh vách đá sau, hàn kín `161` vòng biên (`open_edges = 0, non_manifold_edges = 0`), căn trục cứng thân dưới đưa `lean_deg = 0,15° < 1,5°`, tâm đế `(0,0; 0,0)`, `56.836` tam giác.**
- **Ruling: Chọn `trellis_cay_rung_vach_agy_3d_ComfyUI_00005.glb` làm phôi cây rừng nhiệt đới đỉnh vách (`e2r_canopy_tree.glb`) kèm bản LOD `3.300` tam giác — Bản `00005` có dáng thân mảnh tự nhiên hơn `e2_jungle_canopy_tree_00001.glb` và cần trải dày `28` cây trên vách mà không lố trần `600k` — Lọc `7.911` đỉnh rác, chuẩn hóa `42.800` tam giác (`open_edges = 0, lean_deg = 0,0°`) cho `2` cây tiền cảnh + `26` cây LOD (`3.300` tris) + `3` nhánh bạnh tán phụ cho Đại thụ, giữ tổng toàn cảnh `587.546 <= 600.000` tam giác.**
- **Ruling: Chuẩn hóa `e2_horn_stone_00001.glb` thành `e2r_horn_stone.glb` và nâng sàn nhám bazan `roughness >= 0,38` — Phôi gốc có `roughness` thấp gây bóng loáng như nhựa đen dưới nắng HDRI — Giảm gọn từ `60.000` về `4.800` tam giác (`open_edges = 0, lean_deg = 0,0°`), nâng kênh Green ORM lên `[0,38 .. 0,78]`, xoay `rz = 35,5°..42,5°` (`dot > 0,94` hướng camera Hero) và xếp đúng `7` phiến (`length = 2,66..2,88 m`, bước nhảy tối đa `max_hop = 3,34 m <= 3,45 m`).**
- **Ruling: Giữ `e2r_fern_orchid.glb` (`25.198` tam giác, `open_edges = 0, lean_deg = 0,12°`) cho 2 khóm điểm nhấn tiền cảnh và dựng mới PBR 2-manifold cho `11` bụi Môn Tai Voi lá hình tim + `20` bụi Dương Xỉ xòe tán + `8` cụm Phong Lan 5 cánh — TRELLIS không tách riêng được phiến lá môn tai voi gân xương cá khổng lồ (`1,5–2,0 m`) và nhành hoa lan 5 cánh thanh thoát — Bổ sung bộ lưới thực vật PBR sạch `2-manifold` đúng tỷ lệ chiếu ngược từ `e2_hero.camera.json` (`RMS = 4,04 px`).**
- **Ruling: Đúc khối núi đá vôi & vòm Hang Đá Lớn kín hậu 100% + dải tia nắng lụa chữ thập mờ biên (`BLENDED` RGBA, `emit = 0,45 <= 0,50`) — Khoét giếng trời xuyên vách hậu ở `r1` làm lọt nền trắng `#ffffff` vào lòng hang khiến tia nắng mất tương phản — Đắp tường đá hậu dày `6,8 m` (`cave_shadow` `emit = 0,035`), khóa trần hang dưới trán vòm đá xám `z = 11,2..13,2 m`, tạo 3 mặt lụa giao góc `±58°` có `alpha(u) = sin(pi*u)^1.85 -> 0` ở mép cho 5 chùm `SNBF_sunbeam_0..4` chiếu xiên `35,54°` xuống sân măng đá vàng ấm (`cave_gold` `emit = 0,25`).**

- **Ruling: Điêu khắc 7 lưới Đá Sừng Nam Bộ độc bản nứt mẻ nhấp nhô (`v2`) — Phản hồi tác giả chỉ rõ 7 phiến nhân bản từ 1 khuôn trông giống nhau đều tăm tắp — Biến đổi riêng từng phiến `0..6` từ phôi `e2r_horn_stone.glb` với kích thước khác nhau (`2,18..3,06 m`), vát phẳng bàn đặt chân nhấp nhô cao thấp (`z_top = +0,17; +0,30; +0,18; +0,35; +0,19; +0,32; +0,21 m`), khắc rãnh nứt chữ V + sứt mẻ rìa đá 3D kèm vật liệu bazan đen bóng ướt (`roughness = 0,17` mặt mài nước, `0,76` xám tro trong khe nứt) và khóa kiểm thử `len(stone_mesh_ids) == 7`.**
- **Ruling: Thay vân rêu sơn núi bằng thảm `3.761` cụm Cây Bụi Lá Nhỏ & Cỏ Rừng `ALPHA-MASK` 3D phủ kín 360° (`v2`) — Góc nhìn từ trên đỉnh trong `akunarch.exe` lộ vệt UV kéo sọc như quét sơn và nón núi đối xứng — Chuyển khối núi sang chiếu `Triplanar 2D` hai vật liệu (đá trọc xám + đất mùn rêu), phá đối xứng 5 chóp núi karst và rải `1.606` bụi cây 6 tán lá cắt viền (`alphaMode: MASK`, `alphaCutoff = 0,42`) + `2.155` khóm cỏ lau 3D + `38` cây `TRELLIS` phủ kín mặt trên, 5 ngọn núi và cả lưng núi `180°` (chừa ~18% mỏm đá trọc tự nhiên), tổng toàn cảnh giảm gọn còn `542.372 <= 600.000` tam giác.**

---

## 2. Nhật Ký Tự Soi & Sửa Triệt Để Qua 3 Vòng (`r1` → `r2` → `final` → `v2`)

| Vòng | Mã lỗi phát hiện khi soi `CMP / OVL / TOP / REAR / ZOOM 1:1` | Nguyên nhân gốc | Cách sửa dứt điểm & kết quả kiểm chứng |
|---|---|---|---|
| **`r1` → `r2`** | **A1.** Bốn mặt đứng đế cắt lớp `SNBF_soil_cutaway` và đá chia thác bị biến thành màu rêu xanh đồng nhất | Hàm `_new_obj` gọi `me.materials.clear()` *sau* `bm.to_mesh(me)` trong Blender 5.2 làm toàn bộ `f.material_index` bị reset về slot `0` (`forest_moss`) | Đổi sang `_bm_to_obj` nạp danh sách vật liệu *trước* `bm.to_mesh(me)` + chia 10 hàng cao độ có gờ địa tầng 3D `±0,10 m` và nướng vật liệu 4 tầng đất – rễ tơ – đá ong – đá gốc từ ảnh quét PolyHaven 2K |
| **`r1` → `r2`** | **A2 & A3.** Vách đá bị sọc caro chéo, có cục rêu tròn giả trên đỉnh phải và cây vách che khuất 5 đỉnh núi karst | Vật liệu dùng sóng `sin(u)*cos(v)` tuần hoàn; cây đỉnh vách cao `9,6 m` trên nền vách `15,8 m` vượt cao hơn núi sau | Hòa trộn ảnh quét thật `cliff_side` + `mossy_rock` 2K (`0` sọc caro); xóa bỏ `SNBF_ridge_foliage`; hạ đỉnh vách về `~12,8 m` và cây vách về `5,4–6,2 m` để lộ trọn cả 5 đỉnh núi karst (`z = 20,35..22,45 m`) dưới ngọn Đại thụ (`z = 24,39 m`) |
| **`r1` → `r2`** | **A4–A7.** Lòng hang lọt lỗ trắng sau lưng, bọt thác cắt giấy gắt, nước khúc xạ kéo vệt sỏi dọc | Boolean khoét xuyên tường hậu; bọt thác dùng vật liệu đục; `IOR = 1,333` khúc xạ kép qua 2 mặt khối nước | Bịt kín tường hậu hang, đổi bọt thác sang PNG RGBA `BLENDED` tan mềm về `0` ở biên, hạ `IOR` nước xuống `1,03` + `normal = 0,10` nhìn xuyên thấu `420` viên sỏi cuội trong vắt |
| **`r2` → `final`** | **B1 & B4.** Hở vòm trắng dưới gầm chân vách ở `REAR_r2`, 1 bụi cây rơi xuống lòng hang, chân nhũ đá cam trồi lên trên trán vòm | Biến dạng `1 - 0,26*abs(sin)` làm co hẹp chân các khối đá; raycast cây vách lọt qua khe mỏng; thiếu trán vòm đá xám dày | Mở rộng chân khối đá `1,24x` đúc liền đặc 100% sát đất cả 360°; đắp trán vòm đá xám dày `z = 9,4..13,2 m`; khóa `sz_top <= 10,65 m` ghim toàn bộ 22 nhũ đá bên dưới trần hang; chỉ raycast cây rừng lên `SNBF_karst_cliffs` (`gz >= 5,0 m`) |
| **`r2` → `final`** | **B2, B3, B6, B7.** Rễ trước chụm như lều che thân, 5 đỉnh núi hơi trọc xám, lá môn nhìn nghiêng mảnh, thử nghiệm `mossy_cobblestone` ven suối bị vân gạch chữ nhật | Rễ bám quá cao (`6,4 m`) sát tâm; UV đỉnh núi ít rêu; góc chúc lá môn gập ngược; texture `mossy_cobblestone` là đá lát nhân tạo | Hạ điểm bám rễ về `3,7–4,4 m` tại `r = 0,74 m` tách khe lộ thân cổ thụ; phủ `~65%` rêu rừng già lên 5 đỉnh núi; mở phẳng mặt lá hình tim hướng camera; gỡ bỏ hoàn toàn `mossy_cobblestone`, thay bằng bờ rêu tự nhiên + `85` viên cuội sỏi 3D ven mép suối |

---

## 3. Bảng Tự Chấm Trung Thực So Với Ảnh Concept Gốc (`✅` / `🟡` / `❌`)

| # | Hạng mục đối chiếu (`concept_house_e2_nambo_wild_cavern_real_hero.jpg`) | Mức khớp | Số đo & Nhận xét trung thực ("vai anh khó tính") |
|---|---|---|---|
| 1 | **Bố cục sa bàn 44×34 m & Mặt cắt địa chất 4 tầng đất – rễ cây – đá gốc** | ✅ | Khớp khít khung dây `OVL_final.png` (`RMS = 4,04 px`), `SNBF_soil_cutaway` kín đặc `2-manifold` (`open_edges = 0, non_manifold_edges = 0`), lên rõ 4 vỉa mùn đen – đất phù sa nâu vàng có vân rễ tơ – mạch sỏi đá ong – đá gốc xám đen. |
| 2 | **Suối rừng ngọc bích trong vắt, Bậc thác tung bọt & Đúng 7 Phiến Đá Sừng Nam Bộ** | ✅ | Nước suối trong vắt không méo khúc xạ (`420` viên cuội đa sắc lộ rõ qua mặt cắt kính nước), thác 3 luồng dốc đứng kẹp đá ướt xám đen + bọt RGBA tan mềm; đúng **7** phiến `SNBF_horn_stone_0..6` đen bóng cong hình sừng trâu nối hai bờ (`walk_graph` liên thông `16/16` nút, `max_hop = 3,34 m`, `BVHTree.overlap == 0`). |
| 3 | **Hang Đá Lớn (Nhà Trong Vách Đá), Nhũ đá, Măng đá & 5 Luồng nắng xiên** | ✅ | Lòng hang ấm áp kín hậu 100% (`0` lỗ thủng trắng, `0` nhà gỗ nhân tạo / `0` nhân vật chống spoil L4), trán vòm đá xám rêu che kín bầu chân `22` nhũ đá rủ, `8` tháp măng đá trên 3 bậc thềm đón `5` chùm nắng vàng chiếu xiên `35,54°` mềm không cạnh gắt. |
| 4 | **Dãy 5 Đỉnh Núi Đá Vôi Rừng Già Hậu Cảnh & Rừng Đỉnh Vách** | ✅ | Đủ `5` đỉnh `SNBF_karst_peak_0..4` (`2-manifold`, cao `20,35..22,45 m`) phủ rêu rừng già pha sống đá vôi xám đứng đúng vị trí nền trời phía sau `28` tán cây rừng nhiệt đới và `28` dải dây leo rủ; mặt hậu `180°` liền đặc tự nhiên. |
| 5 | **Đại Thụ Dầu Rái Cổ Thụ & Bộ Rễ Bạnh Vè Bám Bờ Đá – Mép Suối** | 🟡 | Thân & tán `e2r_dau_rai_tree` (`56.836` tris, `lean = 0,15°`, cao `24,39 m` vượt đỉnh núi) đứng đúng vị trí lệch trái cửa hang và tiệp màu vỏ rễ; tuy nhiên tán lá đúc từ lưới đặc TRELLIS ở cận cảnh 1:1 trông hơi dày khối hơn tán lá thưa xuyên sáng trong tranh 2D, và các dải rễ vè mặt tiền dù đã tách rãnh uốn lượn vẫn chưa đạt hết độ xoắn bện phức tạp của rễ già vẽ tay. |
| 6 | **Bụi Môn Tai Voi Lá Lớn, Dương Xỉ Xòe Tán & Cụm Phong Lan Tím Hồng Hai Bờ** | 🟡 | Đủ `11` bụi môn tai voi lá tim gân xương cá sáng, `20` bụi dương xỉ xòe vòm và `8` cụm phong lan 5 cánh tím hồng đúng vị trí hai bờ tiền cảnh; ở góc phóng đại sát 1:1, lưới lá procedural ít đa giác để giữ trần `<= 600k` nên mép lá hơi cứng hơn nét cọ mềm của Concept. |

---

## 4. Kiểm Chứng `QA4_final` Trong `akunarch.exe` & Kiểm Thử Tự Động

- **Trạng thái khóa song song:** Giữ và nhả sạch `E:\Akunarch\scratch\redo\_qa4_stage.lock`, không đóng ngang `akunarch.exe`, đã `reload` nhả cache WebGL và tắt nút `⊞ Thước` (`turnedOffGrid = true`).
- **4 góc chụp `QA4_final` bản `v2` (4 mã SHA-256 khác biệt 100%):**
  - `QA4_final_0.png` (`578.322` bytes) — `sha256 = 8cfc4c9e09f06390`
  - `QA4_final_90.png` (`532.542` bytes) — `sha256 = 2eae5d98c9603424`
  - `QA4_final_180.png` (`557.669` bytes) — `sha256 = 46b8ceaaf1b4c16b`
  - `QA4_final_270.png` (`522.493` bytes) — `sha256 = 38ac728cb12d0df0`
  - Bảng ghép 4 góc: `E:\Akunarch\docs\redo\e2_nambo_wild_cavern\screenshots\QA4_final_sheet.png`
- **Kiểm thử tự động:**
  - Bản thật: `test_singularity_nam_bo_forest_real.py` → **`6/6` OK (`0,012s`)**
  - Bản cơ khí (bảo toàn 100%): `test_singularity_nam_bo_forest_mechanism*.py` → **`14/14` OK (`0,039s`)**

---

## 5. Tác Giả Duyệt Chốt & Dọn Sạch Bản Cũ / File Nháp (`2026-12-05 18:08`)

- **Trạng thái:** ✅ **Anh đã duyệt chốt bản `v2`!**
- **Đồng bộ QA độc lập khỏi `scratch\`:** Đã chuyển tệp chứng chỉ chuẩn hóa mảnh điêu khắc sang `E:\Akunarch\projects\singularity-nam-bo-forest\parts\e2r_sculpts_qa.json` và trỏ `SCULPT_QA_PATH` trong `singularity_nam_bo_forest_real_parts.py` về thẳng `parts\e2r_sculpts_qa.json` để có thể lắp ráp lại bất cứ lúc nào không phụ thuộc thư mục nháp.
- **Dọn dẹp không phá hủy Bản cơ khí (`128` tệp, giải phóng `444,90 MB` / `0,434 GB`):**
  1. Xóa trọn thư mục nháp `E:\Akunarch\scratch\redo\e2_nambo_wild_cavern\` (bản `.glb` sao lưu cũ, các bản nháp `r1/r2/v1/v2`, script dò thử & ảnh cắt trung gian; giữ nguyên khóa dùng chung `_qa4_stage.lock`).
  2. Xóa 4 mảnh điêu khắc thế hệ cũ bị thay thế trong `projects\singularity-nam-bo-forest\parts\e2_{dau_rai_tree,horn_stone,jungle_canopy_tree,tropical_fern_orchid}.glb` và các ảnh nháp `*_r1*.png`, `*_r2*.png` trong `docs\redo\e2_nambo_wild_cavern\screenshots\`.
  3. Xóa các phôi thô ComfyUI Bản thật đã chuẩn hóa xong trong `projects\singularity-nam-bo-forest\comfy\`, **giữ nguyên vẹn 100% `comfy\trellis_dai_thu_boc_thep_3d_ComfyUI_00009.glb` (`82,09 MB`) và toàn bộ `clockwork\parts\*`** phục vụ đợt dựng Bản cơ khí E2 sắp tới.
- **Hậu kiểm sau dọn dẹp:** Chạy lại cả 2 bộ kiểm thử đều xanh tuyệt đối (`test_singularity_nam_bo_forest_real.py` **`6/6` OK** + `test_singularity_nam_bo_forest_mechanism*.py` **`14/14` OK**).

---

## 6. Tinh Chỉnh Chính Xác Bản `v3` Theo 2 Ảnh Anh Khoanh Đỏ (`2026-12-05 19:07`)

- **Ruling 1 (Chỉnh thẳng đứng Đại thụ Dầu Rái, cắm sát 100% rễ xuống đất & gỡ bỏ mọi mảnh gắn phụ tách rời):**
  - *Nguyên nhân gốc rễ:* Ở bản cũ, trục PCA toàn cục của `e2r_dau_rai_tree.glb` bị tán lá bất đối xứng kéo lệch khiến thân chính nghiêng `~6,2°`, tâm thân lệch `~1,8 m` so với tâm hộp bao khiến bộ vè phụ `SNBF_dau_rai_buttress_roots` đứng tách rời trước thân (`#1` anh khoanh), đồng thời chỉ 1 mũi rễ phải chạm `z = 0` làm toàn bộ rễ trái/trước lơ lửng `+1,0..+2,1 m` trên không trung.
  - *Xử lý dứt điểm:* Chuẩn hóa lại `parts/e2r_dau_rai_tree.glb` xoay thẳng đứng thân chính (`lean_deg = 0,202°`), đưa tâm thân về đúng `(0,000; 0,000)`, tỉa sạch gai tàn dư vách hậu & khử mảng xanh neon ở hốc rễ; khi đặt lên địa hình dốc `_ground_height(wx, wy)`, ép mượt toàn bộ chân rễ `360°` cắm sâu `16 cm` vào nền đất (`max_root_ground_gap_m = -0,0704 m <= 0,0 m`, khóa cứng trong `test_03`). Gỡ bỏ hoàn toàn `SNBF_dau_rai_bough_*`, `SNBF_dau_rai_epiphytes` và thay vè cao tách rời bằng 6 mạch rễ bò thấp mọc từ bên trong lõi gốc (`r_start = 0,0 m`, cao `<= 0,38 m`).
- **Ruling 2 (Xếp lại 7 viên đá bazan đen từ cửa hang đi ra & đúc 7 hình dáng đá suối khác nhau, bỏ hẳn kiểu móc cong):**
  - *Lộ trình đi bộ thật (`#2` anh vạch):* Đắp thêm 2 bậc đá ghềnh phẳng cạnh thác cửa hang nối từ `SNBF_cave_step_0` xuống sát chân thác, rồi xếp nối tiếp 7 viên đá đen từ ngay trước cửa hang (`(3,85; -0,65)`) lượn nhịp chân trái – phải (`max_hop = 3,09 m`) đi thẳng ra bãi sỏi cuội cạn tiền cảnh (`(12,65; -14,35)`), `walk_graph` 16 nút liên thông 100%.
  - *Hình học 7 tảng đá độc bản (`0` móc cong):* Bỏ hoàn toàn khuôn sừng cong `horn_lift`, đúc mới 7 khối `2-manifold` trên lưới cầu đồng nhất `subdivisions = 4` cắt 5 mặt chẻ đá địa chất (`cleavage planes`) với 7 biên dạng khác hẳn nhau (`pentagon_slab`, `kidney_oval`, `trapezoid_step`, `hex_table`, `rhomboid_block`, `tri_fan_slab`, `heptagon_slab`), mặt trên vát phẳng nhấp nhô tự nhiên (`+0,18..+0,33 m`, `max_hook_rise_m = 0,016 m <= 0,06 m` khóa cứng trong `test_05`) kèm vết nứt bể & mẻ góc trên vật liệu bazan đen bóng ướt không lặp sọc.
- **Đóng gói chính thức `job #990` (+ preview `#993`) & Nghiệm thu `QA4_final` bản `v3`:**
  - Gói chính thức `clockwork/singularity-nam-bo-forest.glb` (`22,63 MB`, `330.826` unique / `505.502` instanced tris `<= 600k`), `17/17` khối `2-manifold` kín đặc (`open_edges == 0`), `26/26` cặp `BVHTree.overlap == 0`.
  - Giữ khóa `_qa4_stage.lock`, reload `akunarch.exe`, tắt nút `⊞ Thước` (`clickedThuoc = true`), chụp mới 4 góc `QA4_final` khác mã SHA-256 (`56eaaa9865299a61`, `e971d0bf7a066f27`, `af570dde3b8b4719`, `d7c3513755659971`) + `CLOSEUP_v3_user_angle_1.png`, `CLOSEUP_v3_user_angle_2_roots.png`, `CLOSEUP_v3_stones_from_cave.png`.
  - Kiểm thử tự động: Bản thật `6/6` OK (`0,011s`) + Bản cơ khí `14/14` OK (`0,047s`).

---

## 7. Giải Quyết Triệt Để Vòm Trần Thạch Nhũ & Khoét "Giếng Trời Xiên Đá Lởm Chởm" Bản `v4` (`2026-12-05 19:37`)

- **Ruling 3 (Đúc liền khối vòm trần hang cánh trái & khóa cứng `0` thạch nhũ lơ lửng / `0` lộ chân khi nhìn từ trên xuống):**
  - *Nguyên nhân gốc rễ:* Ở bản `v3`, phễu cắt hình nón rộng `radius2 = 12,4 m` quanh Đại thụ Dầu Rái đã lẹm sang cánh trái vòm trần hang (`x ∈ [0..4,5 m]`), làm một số nhũ đá bên trái mất trần đá che phía trên và rơi vào nhánh dự phòng lơ lửng giữa không trung.
  - *Xử lý dứt điểm:* Đổi thứ tự dựng `build_ancient_dau_rai_tree` trước `build_karst_cliffs_cavern_and_peaks` để chỉ tạo vỏ đệm hữu cơ bám sát đúng lưới thật của cây (`voxel 1,05 m` + `BVHTree.find_nearest < 0,65 m`), bồi dày liền khối trán vòm đá vôi từ sát sau thân cây bắc kín qua toàn bộ cửa hang; đồng thời kiểm kép 2 tia raycast (`+Z` và `-Z` trên mặt bằng 5 điểm) cho cả `20/20` thạch nhũ, bắt buộc có mái đá đặc dày `>= 1,25 m` che kín phía trên và chôn bầu nhũ sâu `+0,28 m` vào trần đá (`floating_stalactites == []`, `top_exposed_stalactites == []` khóa cứng trong `test_04`).
- **Ruling 4 (Khoét "Giếng Trời Đá Vôi Sụt Tự Nhiên" xiên `35,31°` theo đúng chiều nắng & đắp `49` răng đá lởm chởm trong lòng giếng):**
  - Khoét khe nứt sụt địa chất 2 ngách bất đối xứng (`TUYỆT ĐỐI 0 tròn & 0 thẳng đứng`) xuyên chéo `35,31°` từ trần hang `(4,25; 6,45; 9,20)` lên mặt đỉnh núi `(7,25; 6,20; 13,45)` đồng trục với 5 chùm tia nắng vàng chiếu xuống thềm măng đá.
  - Dùng raycast bắn từ tâm ống sáng ra vách giếng thật để đúc và neo chặt **`49` mỏm răng đá vôi chẻ cạnh lởm chởm (`SNBF_skylight_crags`, `2-manifold`)** chìa vào lòng và miệng giếng trời (`0` cục đá trôi lơ lửng), giữ thông thoáng lõi nắng và dọn cây bụi không mọc đè ngang miệng giếng.
- **Đóng gói chính thức `job #1002` (+ preview `#1003`) & Nghiệm thu `QA4_final` bản `v4`:**
  - Gói chính thức `clockwork/singularity-nam-bo-forest.glb` (`337.290` unique / `511.966` instanced tris `<= 600k`), `18/18` khối `2-manifold` kín đặc (`open_edges == 0`), `26/26` cặp `BVHTree.overlap == 0`.
  - Giữ khóa `_qa4_stage.lock`, reload `akunarch.exe`, tắt nút `⊞ Thước` (`clickedThuoc = true`), chụp mới 4 góc `QA4_final` khác mã SHA-256 (`0a1fea1d9b7d2e27`, `2020057168cf18ee`, `2cbf901645d73820`, `a7c884302e0f68c0`) kèm 2 ảnh cận cảnh [CLOSEUP_v4_cave_arch_stalactites.png](screenshots/CLOSEUP_v4_cave_arch_stalactites.png), [CLOSEUP_v4_skylight_vertical_top.png](screenshots/CLOSEUP_v4_skylight_vertical_top.png).
  - Kiểm thử tự động: Bản thật `6/6` OK + Bản cơ khí `14/14` OK.

---

## 8. Thu Gọn Lỗ Giếng Trời & Bố Trí Khu Trú Ẩn Đá – Ổ Lá Rừng Khô Tự Nhiên Trong Hang Bản `v5` (`2026-12-05 20:23`)

- **Ruling 5 (Thu nhỏ ~50% bề ngang lỗ giếng trời xiên & dọn thoáng lòng hang làm chỗ trú ẩn tự nhiên cho Cáo và Cậu bé):**
  - *Thu nhỏ miệng giếng trời:* Hạ kích thước khối khoét khe nứt xiên `35,31°` xuống còn ~`2,0 × 1,35 m` (~22% diện tích mặt cắt cũ), giữ nguyên `49` mỏm răng đá chẻ cạnh lởm chởm (`SNBF_skylight_crags`, `2-manifold`) neo bằng raycast quanh lòng giếng và gom gọn 5 chùm tia nắng xuyên đúng qua ống giếng thu nhỏ.
  - *Bỏ bớt măng đá giữa hang & làm chỗ trú ẩn tự nhiên (`0` đồ nhân tạo, tuân thủ chống spoil L4):* Giảm từ `8` măng đá lổn nhổn giữa nền xuống còn **`5` măng đá nép tự nhiên sát vách bên/sau** (`SNBF_stalagmite_0..4`, khóa cứng `4 <= count <= 5` trong `test_04`), mở thoáng trọn khoảng sân nắng trung tâm. Phía trong bên trái lòng hang (`(-1,12; 6,72)`), điêu khắc nguyên khối **thềm đá vôi khô phân tầng có gờ đá gồ ghề chắn gió sau lưng (`SNBF_cave_shelter_ledge`, `2-manifold`)** ôm lấy **ổ lá rừng khô vàng ấm pha rêu mềm vun trũng êm ái (`SNBF_cave_leaf_bed`, `2-manifold`)** kèm 2 tảng đá cuội rêu tự nhiên cạnh bậc bước lên, được rìa chùm nắng giếng trời sưởi ấm; đồng thời nối kênh Base Color sang Emission cho đá hang & ổ lá để giữ trọn vân đá 2K sắc nét ngay cả trong bóng râm sâu.
- **Đóng gói chính thức `job #1048` (+ preview `#1049`), dọn sạch nháp `v5` & Nghiệm thu `QA4_final`:**
  - Gói chính thức `clockwork/singularity-nam-bo-forest.glb` (`24,85 MB`, `340.502` unique / `515.178` instanced tris `<= 600k`), `20/20` khối `2-manifold` kín đặc (`open_edges == 0`), `26/26` cặp `BVHTree.overlap == 0`.
  - Giữ khóa `_qa4_stage.lock`, reload `akunarch.exe`, tắt nút `⊞ Thước` (`clickedThuoc = true`), chụp mới 4 góc `QA4_final` khác mã SHA-256 (`4571ea8af2e403ec`, `a3b2300535bd2ba1`, `2e6e9b28bd3ce360`, `620837dec369b218`) kèm 3 ảnh cận cảnh [CLOSEUP_v5_cave_shelter_interior.png](screenshots/CLOSEUP_v5_cave_shelter_interior.png), [TOP_v5_compact_skylight_overview.png](screenshots/TOP_v5_compact_skylight_overview.png), [CLOSEUP_v5_compact_skylight_crags.png](screenshots/CLOSEUP_v5_compact_skylight_crags.png).
  - Kiểm thử tự động: Bản thật `6/6` OK + Bản cơ khí `14/14` OK.

---

## 9. Tác Giả Duyệt Chốt Bản `v5` Hoàn Thiện & Dọn Sạch Phần Dư Cuối Cùng (`2026-12-05 20:33`)

- **Trạng thái cuối:** ✅ **Anh đã duyệt chốt bản `v5`!**
- **Dọn dẹp bổ sung (`17` tệp, giải phóng thêm `46,58 MB` — tổng cộng toàn đợt dọn sạch `145` tệp / `491,48 MB`):**
  1. Xóa bản sao `.glb` trùng lặp ở gốc dự án `projects\singularity-nam-bo-forest\singularity-nam-bo-forest.glb` (`24,85 MB`; `project.akun.json` trỏ thẳng vào gói chính thức `clockwork\singularity-nam-bo-forest.glb`).
  2. Xóa tệp ảnh dò nháp `scratch\redo\_trellis_batch\probe_e2.png` và `15` ảnh chụp vòng trung gian `v2/v3/v4` trùng lặp đã được thay thế bởi bộ ảnh `*_final*` & `*_v5_*` (cập nhật đồng bộ `QA4_final_hashes.json`).
  3. Bảo toàn tuyệt đối `parts\e2r_*.glb`, gói Cơ khí `clockwork\singularity-nam-bo-forest_mechanism.glb` + `clockwork\parts\*` và phôi `comfy\trellis_dai_thu_boc_thep_3d_ComfyUI_00009.glb` cho đợt làm Bản cơ khí E2.
- **Hậu kiểm khóa sổ:** `test_singularity_nam_bo_forest_real.py` (**`6/6` OK**) & `test_singularity_nam_bo_forest_mechanism*.py` (**`14/14` OK**).


---

## 10. Dựng Mới Toàn Diện Bản Cơ Khí Chuyển Động Thẩm Mỹ Chế Độ C (`2026-12-08` — `horological_idle`)

- **Ảnh Concept cơ khí đối chiếu 1:1:** `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e2_nambo_wild_cavern_clockwork_hero.jpg` (`1376 × 768`, giải camera riêng `RMS = 5,20 px <= 6,0 px`).
- **Bảo toàn tuyệt đối Bản thật (`100%`):** Toàn bộ `12` job render kiểm chứng 3 vòng (`#1535..#1564`) đều truyền `slug = null`; gói Bản thật `clockwork/singularity-nam-bo-forest.glb` giữ nguyên vẹn mã băm `SHA-256 = a8253365200d14b0c8ca77c368d0d64517c9363468ec4e23bf50eeb687f24dc2` và `test_singularity_nam_bo_forest_real.py` xanh `6/6`.
- **Các Ruling Kỹ Thuật Cốt Lõi (Bản Cơ Khí E2):**
  - **Ruling: Gộp mặt vách hang về `3.200` diện phẳng lớn `smooth=False` ốp tấm giáp đinh tán đồng `CW_armored_cliff_plates` & chuyển 5 đỉnh núi thành tháp giáp tinh thể 7 diện dọc — Ở `v1` lưới vách mịn và chia vành ngang trên núi gây cảm giác tròn mềm/caro — Tạo mảng giáp thép `gunmetal` xen đồng cổ sắc cạnh đúng chất *Horological Metalcraft*, giữ `22/22` khối đặc `open_edges == 0, non_manifold_edges == 0`.**
  - **Ruling: Bảo toàn Giếng Trời Xiên `35,31°` (`31` răng giáp `CW_skylight_armor_crags` + `5` tia nắng xiên) và neo chặt `14` mũi khoan vít xoắn đôi thạch nhũ (`CW_ceiling_auger_0..13`) + `14` đốt bánh răng vào vòm trần đặc dày `>= 1,25 m` bằng kiểm kép raycast `+Z/-Z` — Đảm bảo không khoét giếng tròn/thẳng đứng và không có mũi khoan nào lơ lửng hay thò chân lên mái vòm — `floating_augers == []`, `top_exposed_augers == []`.**
  - **Ruling: Cơ khí hóa dòng suối bằng khay kính ngọc lục bảo, màn thác bọt mềm RGBA + guồng tuabin + `3` trục lụa ngọc + `3` lớp sóng đồng chữ S và `7` phiến đá sừng độc bản gắn trên `7` bánh răng cam nhún lệch pha (`CW_horn_stone_0..6`, `g_stone_cam_0..6`) — Chuyển tiếp smoothstep lòng khay xuống `-0,86 m` xóa sạch răng cưa mép nước và giữ `gear_wall_overlaps == []` trên toàn bộ `56` bánh răng.**
  - **Ruling: Đúc Đại Thụ Dầu Rái bọc giáp đồng tán đinh `12` cánh bạnh vè mỏng cao (`aspect_side = 0,38`, cắm sâu `-0,28 m` `360°`) đỡ trực tiếp `20` chùm mây lá trượt dọc tia nhìn `P_ray` (`0` ống cành phụ giả lơ lửng) + mở hốc sáng cho cụm `3` đại bánh răng vách trái — Đạt `canopy_span = 15,99 × 16,49 m`, `canopy_xy_aspect = 0,9693` tròn đều ở `OVERHEAD 90°` mà vẫn mở rõ khe trời `Ma` và `6` bánh răng hoa thị chạc cành ở góc `Hero`.**
- **Thành phẩm đóng gói chính thức (`job #1565`, `JPEG + Draco`, chưa chạy `KTX2` theo luật):**
  - `E:\Akunarch\projects\singularity-nam-bo-forest\clockwork\singularity-nam-bo-forest_mechanism.glb` (`10,12 MB`, **`442.916` tam giác `<= 900.000`**, `87` cụm, **`56` bánh răng `2-manifold`**, **`86` node chuyển động mượt `8,0 s @ 24 fps` `0,000° / 0,000 mm` giật**, `SHA-256 = 6786dadec4d84c7b...`).
  - Kiểm thử tự động: **`43/43` xanh `100%`** (`6/6` Bản thật + `6/6` Đặc tả cơ khí E2 + `7/7` GLB cơ khí E2 + `24/24` Lõi cơ khí).
  - Nghiệm thu trực tiếp trên `akunarch.exe`: `QA4_mech_final_{0,90,180,270}.png` (4 SHA-256 khác nhau: `488322af..`, `872f273f..`, `a2adee52..`, `31705d3c..`), [`QA4_mech_final_sheet.png`](screenshots/QA4_mech_final_sheet.png) và [`MOTION_idle_proof.png`](screenshots/MOTION_idle_proof.png) (**`changed_px = 5.181`**, `max_delta = 173,00`).

---

## 11. Tinh Chỉnh Núi Giáp Đa Diện Sống Dao Tán Đinh 1:1 & 7 Phiến Đá Kim Loại Nhám Xếp Từ Cửa Hang (`2026-12-08` — Bản Cơ Khí `v5/final`)

- **Phản hồi trực tiếp từ tác giả:**
  1. Dãy núi hậu cảnh và vách đá giáp ở bản đầu còn dạng tháp chóp nhọn / lưới decimate nhàu chưa giống hình tham chiếu.
  2. Chuyển 7 viên đá trên dòng nước về đúng lộ trình xếp từ thác cửa hang đi ra tiền cảnh như Bản thật (cách sắp tác giả ưng ý hơn, bỏ móc cong) và đúc bằng **vật liệu kim loại nhám**.
- **Các Ruling Kỹ Thuật Xử Lý Dứt Điểm (`v3 → v4 → v5/final`, mọi job render phụ `#1571..#1587` truyền `slug = null`):**
  - **Ruling: Đúc 5 cụm núi hậu cảnh (`CW_armored_karst_peak_0..4`) và toàn bộ vách hang – vòm cửa hang (`CW_armored_cliff_plates`) bằng động cơ Cắt Nửa Không Gian Phẳng Lồi (`Planar Half-Space Convex Clipping` qua `bmesh.ops.bisect_plane`) kèm gờ nẹp thép mảnh & đinh tán song song mọi cạnh N-giác — Thay thế hoàn toàn chóp nón 7 cạnh nhọn và mặt ngoài decimate `3.200` tam giác — Giải chiếu ngược tọa độ 3D từ skyline ảnh Concept (`Peak 0..4`), tạo các khối núi sống dao nhọn cạnh & lưỡi đục vát nghiêng (`0` nắp bàn ngang đen trên đỉnh) có sườn trái xám đá phiến trầm (`gunmetal_armor`) tương phản sắc nét với sườn phải đồng thiếc sáng đón nắng (`bronze_armor`), đồng thời ốp kín 100% vách trái, trán vòm hang và vách phải bằng các tảng đa diện phẳng (ngũ giác, lục giác thuôn, kim cương, hình thang) màu thép dầu trầm – đồng cổ sâu (`cliff_gunmetal` / `cliff_dark_bronze`), giữ `22/22` khối đặc `open_edges == 0, non_manifold_edges == 0`.**
  - **Ruling: Đồng bộ 7 phiến đá (`CW_horn_stone_0..6`) và 7 bánh răng cam (`g_stone_cam_0..6`) theo lộ trình từ thác cửa hang đi ra của Bản thật (`lay.HORN_STONES_SPEC`: `(3,85; -0,65) -> (12,65; -14,35)`) & chế tác vật liệu Kim Loại Đúc Phun Cát Nhám `CW_matte_horn_metal` — Tái sử dụng 7 biên dạng mặt bàn chẻ cạnh địa chất độc bản của Bản thật (`subdivisions = 4`, `max_hook_rise_m = 0,011 m <= 0,06 m`, `0` móc cong) gắn cổ piston cam đồng, nướng ORM & normal map hạt phun cát đẳng hướng (`metallic = 0,76`, `rough_base = 0,70`, dải nhám `[0,60..0,82]`) và hạ hố lòng khay dưới cả 7 bánh răng cam xuống `-0,88 m` giữ `gear_wall_overlaps == []`.**
- **Đóng gói chính thức `job #1588` (`JPEG + Draco`, chưa chạy `KTX2`) & Nghiệm thu `akunarch.exe`:**
  - Gói chính thức: `E:\Akunarch\projects\singularity-nam-bo-forest\clockwork\singularity-nam-bo-forest_mechanism.glb` (**`14,73 MB`**, **`795.660` tam giác `<= 900.000`**, `87` cụm, **`56` bánh răng `2-manifold`**, **`86` node chuyển động mượt `8,0 s @ 24 fps`**, `SHA-256 = c7cdcdb88714d99d...`).
  - Bảo toàn tuyệt đối `100%` Bản thật: `clockwork/singularity-nam-bo-forest.glb` giữ nguyên `SHA-256 = a8253365200d14b0...`.
  - Kiểm thử tự động: **`43/43` bài test xanh `100%`** (`6/6` Bản thật + `6/6` Đặc tả cơ khí E2 + `7/7` GLB cơ khí E2 khóa cứng lộ trình đá từ cửa hang & độ nhám kim loại `>= 0,60` + `24/24` Lõi cơ khí).
  - Nghiệm thu trực tiếp trên `akunarch.exe` (đã reload nhả cache WebGL, đóng ngăn kéo `.glb`, tắt `⊞ Thước`):
    + `QA4_mech_final_0.png` (`566.029` bytes) — `sha256 = ecb524172aa38cd8`
    + `QA4_mech_final_90.png` (`490.842` bytes) — `sha256 = db1dfac5e68e52a3`
    + `QA4_mech_final_180.png` (`497.018` bytes) — `sha256 = 6079635de5ac5770`
    + `QA4_mech_final_270.png` (`478.687` bytes) — `sha256 = a8fe20372ebc8299`
    + [`QA4_mech_final_sheet.png`](screenshots/QA4_mech_final_sheet.png) & [`MOTION_idle_proof.png`](screenshots/MOTION_idle_proof.png) (`t = 0,0 / 2,1 / 5,4 s` khác SHA-256 `100%`, **`changed_px = 4.329`**, `max_delta = 182,00`).
