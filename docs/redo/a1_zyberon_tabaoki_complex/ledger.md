# A1 `temple-of-zyberon` (`a1_zyberon_tabaoki_complex`) làm lại bản thật — Ledger (v1 → v2, 2026-12-04)

Ground truth: [`E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a1_zyberon_tabaoki_complex_real_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_a1_zyberon_tabaoki_complex_real_hero.jpg) (`1376 × 768`).
Thiết kế chi tiết & kiểm kê: [`design.md`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/design.md).
Module mới: `bin\scripts\monuments\temple_of_zyberon_real_layout.py` + `temple_of_zyberon_real_parts.py` + `assemble_temple_of_zyberon.py` (giữ nguyên `temple_of_zyberon_parts.py` cho bản cơ khí; bản cũ sao lưu tại `scratch\redo\a1_zyberon_tabaoki_complex\old\`).
Bản chính thức `v2` trong app: [`E:\Akunarch\projects\temple-of-zyberon\clockwork\temple-of-zyberon.glb`](file:///E:/Akunarch/projects/temple-of-zyberon/clockwork/temple-of-zyberon.glb) (`~15,5 MB` JPEG Draco, **`358.232` tam giác duy nhất** / `967.964` tam giác tính cả instancing 14 cây TRELLIS).

---

## Ruling (Quyết định kỹ thuật & kiến trúc từ v1 → v2)

- **R1 Ruling:** Giữ toàn bộ khối thềm `T1–T3`, 2 hành lang chữ L (`Stoa_L`, `Stoa_R`), 2 Điện Trấn Ấn và 4 cầu thang nghi lễ song song tuyệt đối `0,0°` với trục khay (`X / Y`), xóa bỏ các nhánh cầu thang phụ chéo đâm ngang vào thân thang chính.
- **R2 Ruling:** Thiết kế lại trọn bộ hệ thống đèn và lửa hoàng gia: lược bỏ ~15 chậu lửa thô rải kín sân tuyết (`courtyard_clutter_braziers == 0`), thay bằng **6 Trụ Đăng Lồng Kính Bát Giác Hoàng Gia** cao `4,56 m`, **10 Đài Lửa Hoa Văn Đồng Đen – Mạ Vàng** tích hợp gọn trên đỉnh trụ vuông thang trục chính, **2 Đỉnh Hỏa Ấn Vòng Phù Chú** trên chóp 2 Điện Trấn Ấn và **1 Đỉnh Lửa Trấn Hậu** trên đỉnh Tháp Hậu Chẩm `10,65 m`.
- **R3 Ruling:** Chuẩn hóa 3 mảnh cây `TRELLIS` (`a1r_gold_tree` `0,267°`, `a1r_snow_pine` `0,086°`, `a1r_crimson_maple` `1,209°` cắt phẳng `zcut = 0,085` bỏ đế kim loại A3) đạt tâm gốc `[0, 0]`, `open_edges == 0 / 0`, lộ trọn 100 % gốc/thân không đắp đá thô che lấp.
- **R6 Ruling (v2 — Sửa mái vòm đỉnh lệch 5 cây cột):** Đo trực tiếp trong `legacy_temple_2026-11-11.glb` phát hiện lưới vòm AI cũ `sculpted_imperial_golden_dome` bị lệch tâm `(+0,086; -0,129)` và 5 sống mái méo góc (`178° / -133° / -65° / 22° / 90°`) so với 5 đầu cột ngũ giác đều (`90° / 162° / -126° / -54° / 18°`). Đã gỡ riêng lưới méo đó và dựng mới vòm vàng ngũ giác 5 sống gân nổi `A1R_imperial_pentagonal_dome` tại tâm `[0, 0]` khóa trùng khít **`0,000°`** (`max_rib_vs_column_angle_err_deg <= 0,03°`) lên đúng đỉnh 5 cột cẩm thạch.
- **R7 Ruling (v2 — Bỏ cầu thang phụ nhỏ hai cánh):** Xóa hẳn 2 cầu thang phụ nhỏ (`left_wing`, `right_wing`), chỉ giữ 4 cầu thang nghi lễ trung tâm liền mạch (`OuterStair → C1 → C2 → C3`); kiểm chứng `walk_graph` từ thềm dạo ngoài vẫn đi bộ liên thông 100 % tới toàn bộ sân, 2 cánh `T1`, cánh `T2`, thượng thành `T3` và cả hành lang tuần phòng hậu thành.
- **R8 Ruling (v2 — Giảm từ 4 đền hộp vuông xuống 2 Điện Trấn Ấn chóp tháp bậc + Đại Trận Đồ Mật Mã Cổ Tự):** Gỡ 2 đền hộp vuông dưới (`LL`, `RL`) thay bằng **2 Đài Tinh Bàn Cổ Tự** âm sàn thập giác; nâng cấp 2 đền trên (`LU`, `RU`) thành **Song Điện Trấn Ấn Chóp Tháp Bậc 3 tầng xoay khóa cơ quan** có vòng phù chú ôm ngọn lửa; xóa sạch mọi gạch chéo chữ `X` (cấm tuyệt đối chữ Vương `王`), thay bằng **Đại Trận Đồ Ngũ Giác – Thập Phương** đồng pha 5 cột Đền Đỉnh cùng **`76` cụm Bia/Mạch Mật Mã Cổ Tự** nối liền từ thềm ngoài tới thượng thành `T3`.
- **R9 Ruling (v2 — Thành quách 3 tầng đúc đặc kín 360° không hẫng gầm + Tháp Hậu Chẩm `10,65 m` & Bia Văn Tự Cổ Ma Mị):** Quy hoạch đa giác bậc thang `T3_POLY ⊂ T2_POLY ⊂ T1_POLY` phân rã lưới chữ nhật trực giao đóng kín `non_manifold_edges == 0`, đúc đặc từ sát nền (`z = 0,04 m`) lên `4,85 → 7,05 → 9,20 m` xóa sạch 100 % khoảng rỗng hẫng gầm phía sau và rãnh trống sau tường thành (`rear_cantilever_overhang_m = 0,0 m`); dựng **Tháp Hậu Chẩm Phong Ấn cao `10,65 m`**, **`118` trụ chống vát đai đồng**, **`480` con tiện lan can** khép kín chu vi và **`111` Ô Bia Hắc Diệu Thạch Khắc Văn Tự Cổ Ánh Vàng Ma Mị** trên khắp các bức tường thành.

---

## Kết quả chuẩn hóa 3 mảnh TRELLIS (`sculpt\prep_sculpts.py`)

| Mảnh xuất (`projects\temple-of-zyberon\parts\`) | Nguồn `comfy\` | Tam giác | Độ nghiêng `lean_deg` | Tâm gốc `base_center_xy` | `open_edges` |
|---|---|---|---|---|---|
| `a1r_gold_tree.glb` | `trellis_cay_thu_vang_agy_3d_ComfyUI_00001.glb` | `94.396` | **`0,267°`** | `[0.0, 0.0]` | **`0 / 0`** |
| `a1r_snow_pine.glb` | `trellis_cay_tung_tuyet_agy_3d_ComfyUI_00001.glb` | `30.012` | **`0,086°`** | `[0.0, 0.0]` | **`0 / 0`** |
| `a1r_crimson_maple.glb` | `trellis_cay_phong_do_3d_ComfyUI_00004.glb` | `26.044` | **`1,209°`** | `[0.0, 0.0]` | **`0 / 0`** |

---

## Hồ sơ các vòng dựng & tự soi (`v1: r1 → r2 → r3` và `v2: v2_r1 → v2_final`)

1. **`v1` (`r1 → r2 → r3`, jobs `#520–#536`):** Giải camera `RMS = 2,08 px`, xử lý `OuterStair`, má thang hình thang kết thúc phẳng vào trụ vuông, núi Voronoi đọng tuyết gờ đá, mái đồng mạ vàng `Stoa` và sắc lửa hổ phách.
2. **`v2_r1` (jobs `#555–#558`, [`CMP_v2_r1.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/CMP_v2_r1.png), [`TOP_ORTHO_v2_r1.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/TOP_ORTHO_v2_r1.png), [`REAR_v2_r1.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/REAR_v2_r1.png)):**
   - Triển khai đầy đủ 4 yêu cầu nâng cấp của anh (`R6–R9`).
   - Tự soi phát hiện 4 điểm cần chuốt ở `v2_r1` (`C1–C4`): `C1` tam giác hóa đa giác lõm `T2_POLY` tạo vệt bóng chéo trên mặt sàn trên-trái; `C2` tăng độ rực vàng đồng có rãnh đá đen khảm cổ tự trên mái `Stoa`; `C3` thu bán kính Đại Trận Đồ sân giữa về `2,95 m` thêm răng khóa cơ quan & nới vùng đệm bia tường cạnh má thang; `C4` thu mảnh khe đá đen dọc 5 sống vòm đỉnh (`n_sub_edge = 8`).
3. **`v2_final` chính thức (jobs `#562, #564–#567`, [`CMP_final.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/CMP_final.png), [`TOP_final.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/TOP_final.png), [`REAR_final.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/REAR_final.png), [`QA4_final_sheet.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/QA4_final_sheet.png)):**
   - Phân rã lưới chữ nhật trực giao chuẩn cho đa giác lõm `T1_POLY` / `T2_POLY` xóa sạch 100 % vệt bóng chéo và đạt `non_manifold_edges == 0` trên cả `7/7` khối đặc.
   - Đóng gói chính thức vào `clockwork\temple-of-zyberon.glb` (`358.232` tam giác duy nhất), pass `10/10` test bản thật (`22/22` cặp `BVHTree.overlap == 0`) + `9/9` test bản cơ khí, reload `akunarch.exe` chụp đủ 4 góc `QA4_final` khác mã `SHA-256`.

---

## Bảng Tự Chấm Điểm Thẳng Thắn Bản `v2` (`8 ✅ · 0 🟡 · 0 ❌` Trên Các Hạng Mục Kiến Trúc)

| Hạng mục kiểm định | Mức đạt | Số đo kiểm chứng thực tế |
|---|---|---|
| 1. Vòm đỉnh 5 sống gân khóa trùng khít 5 cột (`Điểm 1`) | ✅ | Tâm đỉnh `[0, 0]`, 5 góc sống vòm `[90°, 162°, -126°, -54°, 18°]`, sai lệch so với 5 cột `<= 0,03°`. |
| 2. Lược bỏ cầu thang nhỏ phụ & giữ trục nghi lễ liền mạch (`Điểm 2`) | ✅ | Đúng `4` cầu thang trục chính (`small_side_stairs = 0`), trụ vuông đầu má thang `overhang = 0,0`, `walk_graph` thông 100 %. |
| 3. Song Điện Trấn Ấn chóp tháp bậc & Đại Trận Đồ Mật Mã Cổ Tự (`Điểm 3`) | ✅ | `2` Điện Trấn Ấn chóp tháp bậc + `2` Đài Tinh Bàn âm sàn + `76` cụm ký tự cổ câu đố (`0` chữ X, `0` chữ Vương). |
| 4. Thành quách hậu chẩm đúc đặc kín 360°, kiên cố & ma mị (`Điểm 4`) | ✅ | `T3 ⊂ T2 ⊂ T1` đúc đặc từ `z = 0,04 m` (`0,0 m` hẫng gầm), Tháp Hậu Chẩm `10,65 m`, `118` trụ chống vát, `111` bia văn tự cổ phát sáng. |
| 5. Chuẩn hóa 3 mảnh cây TRELLIS lộ trọn gốc | ✅ | Nghiêng `0,09°–1,21°`, `open_edges = 0 / 0`, `support_gap <= 0,01 m`. |
| 6. Hệ lan can bảo vệ & Đèn lồng / Đài lửa hoàng gia | ✅ | `480` con tiện đá chỉ vàng cao `0,90 m`; `6` trụ đăng bát giác + `10` đài lửa trụ thang + `3` đỉnh hỏa đàn lớn. |
| 7. Độ kín khối đặc manifold & không giao cắt lưới (`BVHTree`) | ✅ | `7/7` khối đặc `non_manifold_edges == 0`; `22/22` cặp `BVHTree.overlap == 0`. |
| 8. Ngân sách hiệu năng & QA 4 góc trong `akunarch.exe` | ✅ | `358.232` tam giác duy nhất (`~15,5 MB` JPEG Draco); 4 góc `QA4` khác mã băm `SHA-256` sạch 360°. |

---

## Dọn dẹp bản cũ & thư mục nháp sau khi anh duyệt chốt (`2026-12-04`)

- Đã xóa vĩnh viễn **14 mục bản cũ / file trùng lặp / thư mục nháp** theo xác nhận của anh, giải phóng **`461,10 MB` (`0,450 GB`)**:
  + `projects\temple-of-zyberon\temple-of-zyberon.{glb,parts.json}` (`14,60 MB`)
  + `projects\temple-of-zyberon\parts\a1_{bronze_brazier,gold_autumn_tree,snow_pine}.glb` (`52,21 MB`, giữ nguyên bản dùng cho cơ khí trong `clockwork\parts\` và giữ nguyên 3 cây chuẩn hóa `a1r_*.glb` + `legacy_temple_2026-11-11.glb` trong `parts\`)
  + `projects\temple-of-zyberon\comfy\*.glb` (`293,92 MB` bản thô trước chuẩn hóa)
  + `_archive\p_all\legacy_masters\temple-of-zyberon.glb` (`10,31 MB`)
  + `scratch\redo\a1_zyberon_tabaoki_complex\` (`90,05 MB`)
- Hậu kiểm sau dọn dẹp: `10/10` test bản thật + `9/9` test bản cơ khí xanh 100 %, mở trực tiếp `temple-of-zyberon` trong `akunarch.exe` hiển thị chuẩn `6 cụm · 968.0k tris`.

---

# A1 `temple-of-zyberon` (`a1_zyberon_tabaoki_complex`) — BẢN CƠ KHÍ CHUYỂN ĐỘNG (`horological_idle`, 2026-12-07)

Ground truth: [`E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a1_zyberon_tabaoki_complex_clockwork_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_a1_zyberon_tabaoki_complex_clockwork_hero.jpg) (`1376 × 768`).
Đặc tả chuyển động: [`temple-of-zyberon.mechanism.json`](file:///E:/Akunarch/projects/temple-of-zyberon/clockwork/temple-of-zyberon.mechanism.json) (`mode: "horological_idle"`, `8,0 s @ 24 fps`, `192` khung, **`59` bánh răng thân khai `2-manifold`** chia 5 vùng + **`15` trống/cột trụ thành bánh răng xoay đa tầng** + **`56` bậc thang cuốn cơ khí chạy lên liên tục trên 4 nhịp thang trục chính** + con lắc điều tốc `CW_pendulum` & Hòn Đá Phong Ấn Đỏ Thẫm `CW_sealing_monolith`).
Module thi công: [`temple_of_zyberon_mechanism_parts.py`](file:///E:/Akunarch/bin/scripts/clockwork/temple_of_zyberon_mechanism_parts.py) + [`_zyberon_clockwork_superstructures.py`](file:///E:/Akunarch/bin/scripts/clockwork/_zyberon_clockwork_superstructures.py).
Bản chính thức trong app (`job #1392`): [`temple-of-zyberon_mechanism.glb`](file:///E:/Akunarch/projects/temple-of-zyberon/clockwork/temple-of-zyberon_mechanism.glb) (`11,64 MB` JPEG+Draco, **`601.607` tam giác duy nhất / `839.256` tam giác instanced WebGL `<= 900.000`**, `145` cụm / `144` node chuyển động mượt, `SHA-256 = c0639dc0b2ea777d...`).

## Ruling (Quyết định kỹ thuật & cơ khí hóa Chế độ C)

- **CW-A1-01 Ruling (Bảo toàn tuyệt đối Bản thật & Camera sidecar riêng):** Toàn bộ lượt render thử 3 tầm nhìn (`v1 -> v2 -> v3`) qua `GpuJobQueue` đều truyền `slug = null` lên khay nháp `scratch\redo\a1_zyberon_tabaoki_complex\draft\`, giải riêng camera Hero cơ khí `RMS = 3,94 px <= 6,0 px` lưu vào `temple-of-zyberon_mechanism.camera.json`. Mã băm `SHA-256` trước và sau của `temple-of-zyberon.glb` (`b6396dc4662dabf9...`), `temple-of-zyberon.camera.json` (`49d88ce3d5a5253a...`) và `temple-of-zyberon_preview_1080p.png` (`33cb7003c080da3d...`) trùng khít 100 % từng byte.
- **CW-A1-02 Ruling (Hộp bệ thép xanh cắt mở + Giếng cơ khí âm sàn không vướng lối đi):** Dựng hộp bệ thép xanh tím vát góc 8 khoang cắt mở `CW_chassis_body` (`z = 0,04..2,42 m`, `2-manifold`) tích hợp khung sườn đinh tán đồng, con lắc điều tốc `CW_pendulum` (`±8,5°`) và hệ ống dẫn đồng đỏ; hạ thông suốt buồng máy dưới sàn tiền thành (`z < 2,18 m`, hạ `g_court_center_array` xuống `z = 1,88 m` và `g_court_center_sub` xuống `z = 1,50 m`) lộ qua giếng cơ khí âm sàn kèm 9 bánh răng mặt trời – hành tinh ăn khớp và giếng kính tròn Tourbillon trung tâm (`0` gạch chéo chữ X, `0` chữ Vương `王`, `gear_wall_overlaps == []`).
- **CW-A1-03 Ruling (Cơ khí hóa đồng bộ thượng tầng `T1–T3` & Đền Ngũ Giác Đỉnh):** Kế thừa bố cục trực giao `R1–R9` của Bản thật nhưng chuyển toàn bộ mái `Stoa_L/R`, Song Điện Trấn Ấn và các dải giáp thành sang vật liệu **giáp thép xanh (`CW_blued_armor_roof`) viền gân đồng thau (`CW_brass_gold`, `metallic = 0,74..0,80`)**; thu lõi lưng `T3` về `x ∈ [-4,10; -0,10]` và tách đôi lan can lưng `T3` ngoài cung `r = 6,75 m` quanh `(-2,10; 13,55)` để nhường buồng quay thoáng `0` va chạm cho các cụm bánh răng hành tinh hai bên `T1`, `T2`, `T3` cùng vành bánh răng đại hoàng kim bao chân Đền Đỉnh `CW_g_summit_crown_ring` (`m = 72, z = 180, R_out = 6,552 m, inner_bore = 6,00 m`).
- **CW-A1-04 Ruling (Mái vòm ngũ giác khung giáp rỗng lộ cơ cấu Thiên Cầu Orrery & Trục vít xoắn):** Tháo bỏ toàn bộ khối trống đặc che tầm nhìn bên trong `imperial_golden_dome`, dựng mới vành trống rỗng ngũ giác + **5 sống gân giáp đồng vàng bản rộng khóa đúng `0,000°`** lên đỉnh 5 cột đồng (`[90°, 162°, -126°, -54°, 18°]`, `0` cánh hoa xòe), để lộ trọn tổ hợp **vành bánh răng ngũ giác mái vòm `CW_g_dome_pentagonal_ring`, cụm bánh răng thiên cầu ngang + đứng quay ngược chiều bên trong lồng vòm, trục vít xoắn kép xuyên tâm `CW_dome_central_auger`, mũi tháp kim trục vít `CW_summit_spire_auger` và 5 trụ trục vít xoắn hộ ấn `CW_seal_auger_0..4`** vây quanh Hòn Đá Phong Ấn Đỏ Thẫm lơ lửng (`±120 mm`).
- **CW-A1-05 Ruling (Núi Giáp Thép Đa Diện Tabaoki & 3 Mũi Khoan Neo Địa Mạch chạm đặc xuống đáy):** Thay núi đá đọng tuyết (`0` mảng tuyết trên cả công trình) bằng khối núi giáp thép xanh–xám súng đa diện gãy góc sắc cạnh `CW_tabaoki_metal_mass` (`step = 0,52 m`, `19.074` mặt, `open_edges == 0, non_manifold_edges == 0`) gắn các mỏm chóp thép đa diện nhọn và **3 trụ khoan trục vít xoắn đồng–thép `CW_tabaoki_auger_0..2`** có bệ tháp đồng đúc suốt xuống nền `z = 0,05 m` (`0` chân bệ lơ lửng trên sườn dốc).
- **CW-A1-06 Ruling (Ngân sách tam giác WebGL `<= 900.000` giữ trọn 14 cây `TRELLIS`):** Giảm mẫu cung thân khai bánh răng xuống `samples = 3` và áp dụng `DECIMATE` trong RAM (`0,28` cho lưới `> 50k` mặt, `0,46` cho lưới `> 20k` mặt — tuyệt đối không chạm file gốc trong `projects\temple-of-zyberon\parts\`), kéo tổng tam giác WebGL tính cả instancing về **`839.256` (`839,3k tris` trên HUD `akunarch.exe`, dư hơn `60.700` tam giác dưới trần `900.000`)** trong khi vẫn giữ nguyên toàn bộ 14 cây `TRELLIS` (`open_edges == 0`).
- **CW-A1-07 Ruling (Nâng cấp theo góp ý của anh — Toàn bộ Trụ Thành dạng Trụ Tháp Bánh Răng Xoay Đa Tầng):** Vát mở hốc buồng quay `2-manifold` sạch sẽ tại các góc của `CW_courtyard_deck`, `CW_terrace_1`, `CW_terrace_2` và dừng đầu tường tiền thành `CW_fort_wall_0, 1, 4` ở `r = 2,14 m` để chuyển **cả 5 Đại Trụ Tháp Thành (`Tower_FL`, `Tower_FB`, `Tower_FR`, `Tower_BL`, `Tower_REAR`)** từ tháp đá tĩnh sang **Cột Trống Bánh Răng Xoay Đa Tầng `2-manifold` (`CW_bastion_drum_0..4` mang 4 tầng trống bánh răng thép xanh – đồng đỏ + chóp kim trục vít xoắn)** lồng đồng trục với **`15` Vành Bánh Răng Hành Tinh Đồng Vàng (`g_bastion_*_{low,mid,}` & `g_rear_keep_{low,mid,crown}`, `R_out = 1,73..2,11 m`)** quay ngược chiều nhau từ chân lên đỉnh; đồng thời nâng cấp **2 Trụ Cổng Thành Tiền Sân** thành 2 trụ bánh răng xoay 5 tầng (`CW_gate_gear_pillar_L/R`) và **8 Cột Đỡ Hành Lang `T2/T3`** thành 8 cột bánh răng xoay 3 đốt (`CW_citadel_gear_col_0..7`), đạt `gear_wall_overlaps == []`.
- **CW-A1-08 Ruling (Nâng cấp theo góp ý của anh — 4 Cầu Thang Trục Chính dạng Băng Thang Cuốn Cơ Khí Chạy Lên Liên Tục):** Chuyển toàn bộ 4 nhịp cầu thang nghi lễ trục chính (`outer`, `c1`, `c2`, `c3`) thành **4 Hệ Thang Cuốn Cơ Khí Băng Chuyền Khép Kín (`4 × 14 = 56` bậc `CW_esc_<sk>_step_0..13` dùng chung 4 mesh `2-manifold` nẹp mũi đồng vàng + 9 gân lược chống trượt + chỉ hổ phách phát sáng)** trượt đi lên đều đặn từ dưới **Tấm Lược Đồng Thau (`Comb-Plate`)** đầu dưới chui êm vào Tấm Lược đầu trên và hồi nhanh bên trong hộp dầm bụng thép kín dưới gầm thang (`seam_mm == 0,000 mm`, `0` giật đầu–cuối), dẫn động bởi **`8` Bánh Răng Kéo Hông Thang Cuốn (`CW_g_esc_{outer,c1,c2,c3}_{L,R}`)** gắn hai bên dầm tay vịn đồng vàng.

## Hồ sơ nghiệm thu Bản cơ khí (`v1 → v2 → v3 final`)

- **Bộ kiểm thử tự động (`48/48` xanh 100 %):**
  + Bản thật `test_temple_of_zyberon_real.py`: **`10/10` OK**
  + Đặc tả cơ khí `test_temple_of_zyberon_mechanism.py`: **`7/7` OK**
  + Hình học chuỗi bánh răng thượng tầng & sân `test_temple_of_zyberon_top_train.py`: **`3/3` OK**
  + Kiểm toán `.glb` cơ khí `test_temple_of_zyberon_mechanism_glb.py`: **`7/7` OK** (`59` bánh răng `2-manifold`, `25` trục vít / trống trụ bánh răng `2-manifold`, `56` bậc thang cuốn `2-manifold` leo cao liên tục `seam <= 0,5 mm`, `7/7` khối đặc `open_edges == 0`, `gear_wall_overlaps == []`, `arch_overlaps` toàn bộ `0`)
  + Lõi động học `test_mechanism.py`: **`21/21` OK**
- **Ảnh đối chứng 3 tầm nhìn & Sân khấu `akunarch.exe`:**
  + Hero & Zoom `1:1`: [`CMP_mech_final.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/CMP_mech_final.png), [`OVL_mech_final.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/OVL_mech_final.png), [`ZOOM_mech_final_summit_dome_planetary.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/ZOOM_mech_final_summit_dome_planetary.png), [`ZOOM_mech_final_left_courtyard_gears.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/ZOOM_mech_final_left_courtyard_gears.png)
  + OVERHEAD `90°`: [`OVERHEAD_mech_final.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/OVERHEAD_mech_final.png)
  + CLOSEUP cận cảnh: [`CLOSEUP_mech_final_gear_towers_escalator.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/CLOSEUP_mech_final_gear_towers_escalator.png), [`CLOSEUP_mech_final_courtyard_chassis.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/CLOSEUP_mech_final_courtyard_chassis.png), [`CLOSEUP_mech_final_summit_orrery.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/CLOSEUP_mech_final_summit_orrery.png)
  + Nghiệm thu sân khấu `akunarch.exe` (`variant: 'mechanism'`, tắt `⊞ Thước`, đóng ngăn kéo `.glb`): [`QA4_mech_final_sheet.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/QA4_mech_final_sheet.png) (4 SHA-256 mới: `d13729ecc966fc1a`, `779d223cfd2ae39c`, `b0e429082606e72d`, `7be53f27531ebb7d`) & [`MOTION_idle_proof.png`](file:///E:/Akunarch/docs/redo/a1_zyberon_tabaoki_complex/screenshots/MOTION_idle_proof.png) (3 SHA-256 mới tại `t = 0,0 / 1,0 / 3,0 s`: `c8d7cc39ad675354`, `79d1fa76f3840c45`, `f7a74c10f2c6ca19`, **`changed_px = 10.383`**, `max_delta = 179,0`).


