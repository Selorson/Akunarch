# E5 `singularity-samos-olympus` làm lại bản thật — Ledger (Claude, 2026-12-04)

Chi tiết TRELLIS đã đúc + soi ✅ (`docs\redo\trellis_batch_plan.md` mục "Soi lượt 2"): cổ thụ hoa tím `…00012`, tượng thần vàng `…agy…00007`. Không đụng GPU/ComfyUI/KTX2.
Ảnh render xem trước chạy qua hàng đợi `render_preview_card`; dựng khối chạy Blender CPU nền (~13 s/nháp).

## Ruling
- R1 Camera phối cảnh (không phải trực giao): az −52,93° · el 28° · 169,2 m · 81,9 mm — ảnh AI có góc ngẩng đáy khay (~34°) lớn hơn đỉnh đại điện (~21°), chỉ phối cảnh mới
  khớp cả hai; 10 mốc lệch ≤ 9 px.
- R2 Khay là bát giác không đều 46,4 × 70 m (concept không phải lục giác đều Ø 60 như bản AGY); mặt sau/trái/phải khuất trong concept → **dựng tự do** (núi thụt 4 m khỏi mép).
- R3 Bệ đại điện z = 26,5 (không phải 28): ở 28 chân thang giữa đè lên mái vòng cột; 26,5 vẫn khớp cột/mái trên hero (mốc ≤ 6 px) và chân thang cách mép vòng cột 1,0 m.
- R4 Mặt tiền đại điện 11,5 m (khớp ghi chú cũ "11,5 m"), tỉ lệ 12,5 px/m; vòng cột R ngoài 10,7 (đo được 10,7–11,0).
- R5 1 mẫu tượng TRELLIS nhân bản 5 lần (anh dặn); tượng cầm đinh ba là "thần vô danh" (không Zeus/Apollo — test spoil kiểm tên bộ phận).
- R6 Trán tường dùng chính ảnh cắt concept (nắn affine) làm texture — mờ hơn điêu khắc thật (166×48 px nguồn).
- R7 Nháp dựng đầu tiên bắt buộc kiểm 4 góc xoay: lưng núi tự dựng thành khối đá tảng, có rãnh nước chân vách.

## Dòng nháp
| Nháp | Việc | Số đo |
|---|---|---|
| a1–a2 | khay + nước + núi (lưới cao độ KÍN, tấm Voronoi) | 64k tam giác · camera khớp khay |
| a3 | + sân exedra, đài phun, rotunda | 123k · vòng cột bị vùi (vùng sườn thềm quá thoải) |
| a4 | + 3 thang, lư, tượng, cổ thụ, thác, thuyền, đại điện (hạ bệ 28 → 26,5) | 248k |
| a5–a7 | thác xanh, rãnh nứt, sửa dải thang (hình "tháp tròn" do dải ép phẳng lan quá đầu thang) | vòng cột lộ đủ |

## Tự soi (vai anh khó tính)
Vòng 1 (a7 → b1):
| # | Lỗi | Mức | Sửa |
|---|---|---|---|
| A1 | Vách núi trơn, sọc song song | ❌ | thêm 400+ đá tảng icosphere góc cạnh (sub 1, 3 mặt cắt), rãnh nứt Voronoi |
| A2 | Trán tường trắng (khối texture nằm SAU mặt hồi) | ❌ | dời tympanum ra trước mặt hồi 0,14 m |
| A3 | Antefix to như lỗ châu mai | ❌ | 0,2×0,2×0,36 m, bước 0,8 m |
| A4 | Lư lửa hồng nhạt, không thấy lửa | ❌ | chậu đồng sẫm + lửa cam to hơn (phát sáng 1,6) |
| A5 | Nước nhạt, thác trắng nhạt | ❌ | nước ngọc lam đậm hơn; thác xanh azure sọc dọc riêng |
Vòng 2 (b1 → b3):
| A6 | Đá tảng màu xám/nâu loang như miếng vá | ❌ | vật liệu đá sáng hơn, chủ yếu trắng/kem, rãnh nứt xám |
| A7 | Thuyền như cái bát (mũi/đuôi dựng quá cao, chèo treo dọc) | ❌ | thân thấp hơn, mũi cong vừa, chèo xiên ra mạn từ lỗ chèo |
| A8 | Chỉ 4/6 thác (xuất phát trên mặt sàn phẳng) | ❌ | xuất phát ở sườn ngoài thùy/thềm, đường rơi theo độ dốc, giới hạn độ rơi |
Vòng 3 (b4 → b6):
| A9 | Thang giữa chân đè lên vòng cột (test mới bắt) | ❌ | bệ 26,5 + R ngoài vòng cột 10,7 + chân thang y 30,7 |
| A10 | Lưng/hai bên núi là khối vuông cắt phẳng sát mép khay (xoay 90° thấy hộp) | ❌ | khối núi thụt 4 m, chân chạm nước, rãnh biển quanh |
| A11 | Tượng đài phun ghi "lơ lửng" (bệ chưa nằm trong tập mặt đỡ) | ❌ | thêm bệ đài phun vào tập mặt đỡ của kiểm tra; bệ cao 2,0 m — tượng đặt đúng đỉnh bệ |
Dừng sau vòng 3 theo luật; còn 🟡 ghi ở bảng chấm cuối.

## Chốt
- `gpu_enqueue {slug, assemble_glb}` job #452 → `projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.glb` (16,8 MB, **261,7k tam giác** duy nhất; 381,7k tính cả bản sao tượng/cây);
  `.camera.json` hero + `.qa.json` + `.parts.json` kèm; preview 1080 hero job #454. Ảnh nghiệm thu: `screenshots\CMP_final.png`, `OVL_final.png`,
  `QA4_final_{0,90,180,270}.png` (4 mã băm khác nhau), `QA4_final_sheet.png`.
- Test `test_singularity_samos_olympus_real` **13/13** trên chính glb này.
- Mốc hero (px, concept 1024²): vòm vàng 17 · cột trước-trái 6 · cột trước-phải 4 · ngọn cổ thụ 20 · tâm khảm 7 · chòi rotunda 10 · thân thuyền 3.
- KHÔNG: KTX2, GPU/ComfyUI/Colab, đẩy Selorson, commit git, xoá bản cũ (glb AGY 16/11 còn ở gốc dự án + `clockwork\_master`, `parts\e5_*.glb`, `comfy\`).

## Bảng tự chấm cuối
| Hạng mục | Chấm |
|---|---|
| Bố cục: khay bát giác, núi, sân exedra + vòng cột C, rotunda, 3 thang, đại điện + vòm vàng, bệ + cổ thụ, 6 thác, thuyền; mọi mốc ≤ 20 px | ✅ |
| Đếm: 28 cột điện, 26 cột exedra, 16 sườn vòm bạc/20 sườn vòm vàng, 13 lư, 5 tượng vàng, 6 thác | ✅ |
| Khối kín (nước, đế, thân thuyền), không tượng lơ lửng, trong khay, thẳng trục, 261,7k tam giác | ✅ |
| 4 góc xoay trong akunarch.exe: không hở lưới, không ngược hướng | ✅ |
| Đá núi: dựng góc cạnh "thấp tam giác", chưa tròn khối hữu cơ như concept; mặt phải còn phẳng cao; không có khói/sương chân vách | 🟡 |
| Chi tiết kiến trúc: đầu cột trơn (không Ionic), frieze chỉ ô vàng, mái ngói trơn, vòm vàng chỉ sườn (concept có hoa văn ô), cửa vòm rotunda lưới vàng yếu | 🟡 |
| Nước: nhạt hơn concept (không gợn sóng rõ), bọt chân thác nhỏ; lửa lư dạng nón | 🟡 |
| Phù điêu trán tường: ảnh cắt mờ | 🟡 |
| Thuyền: hình khối đúng, chưa có buồm cuộn chi tiết, mũi/đuôi cong nhẹ | 🟡 |
| Lưng/hai bên núi (khuất trong concept): tự dựng | 🟡 (Ruling R2) |

# v2 — phản hồi anh sau khi xem trong app (2026-12-04, cùng phiên; anh hài lòng ~70 %)

| # | Anh chỉ | Sửa | Test / số đo |
|---|---|---|---|
| B1 | Tượng 2 (tiền sảnh) + 3 (cạnh bệ cổ thụ) thừa | **xoá** `S3`, `S4`; còn `S1` + `S2` | `test_statues_removed_and_symmetric` |
| B2 | Tượng 1 phải đối xứng tượng còn lại; muốn nữ thần bán khỏa; tượng 7 sai chỗ + muốn nặn lại; 3 tượng khác nhau | `S1` dời đối xứng `S2` qua trục thang giữa (x ∓ 5,3 từ trục −2,3, cùng y/z/cao 5,1 m); **đài phun dời đúng chỗ concept** (đo tâm bể pixel 295,672 → (−0,4; 9,0), trước dời nhầm (−7,4; 10,4) cách 68 px); mã sẵn `pick_stem("e5r_goddess")` + `pick_stem("e5r_fountain_group")` | **CHƯA đúc** — cần 2 ảnh nền trắng Antigravity (`agy_statue_prompts.md`), rồi đúc TRELLIS qua Trạm Mây; `test_three_statues_differ_when_sculpts_exist` đang skip |
| B3 | Thang 4/5/6 không có đầu, không có đuôi; thang đâm thẳng vào công trình / cây | thiết kế lại mạng đi lại: **trái**: thềm rotunda (z sân) → thềm trước điện (z 22,75) → đi ngang sang chân **giữa** (z 22,75 → bệ 26,5); **phải**: thềm lối ra của sân (đĩa mới R 4,3, z sân) → chiếu nghỉ z 24 → 5 bậc lên bệ cổ thụ (bệ nâng 1,2 m); thềm phải nối bệ đại điện | `test_every_stair_has_logical_start_and_end` (chân/đỉnh mỗi thang nằm đúng thềm, cao độ khớp, thềm nối nhau ≥ 3 m, không đâm vào cây, dốc ≤ 45°) |
| B4 | Số 8: rotunda đụng vòng cột | cung có mái cắt ngắn 18° (226°), vòng cột R 10,2, sân R 11,0, **rotunda dời (−16,4; 21,0), nhỏ lại** (thân R 4,5, thềm R 6,8) — lệch concept ~21 px (Ruling R8); qa `overlaps` BVH 13 cặp đều 0 | `test_rotunda_clear_of_colonnade` (≥ 0,4 m), `test_no_collisions_between_groups` |
| B5 | Số 9: cây hở khỏi bệ | đế mảnh TRELLIS đo từ đỉnh thấp (r 0,40 cao), cây co `H = (R − 0,45)/r`, bệ R 5,6 → 6,2: đế 5,75 m nằm trọn, cây cao 14,2 m | `test_tree_seated_on_pedestal` |
| B6 | Số 10: thuyền nửa chôn trong vách | thuyền ra vùng nước thoáng (mũi (5,5; 2,5), 9,4 m, cách đất 3,2 m; lệch concept 64 px — Ruling R9), vách dưới sân/thùy/thềm dựng đứng (dốc 9, chân vách sát mép như concept), đá tảng/bọt tránh thuyền | qa `ship_vs_{mountain,crags,foam,fountain_lobe}` = 0 |
| B7 | Thác không giống concept — phải chảy từ khe đá | mỗi thác bắt đầu ở khe dốc nhất lân cận: mảng tối lõm + 2 tảng kẹp hai bên + môi đá trên; dải nước bấm theo vách (lấy mẫu theo độ dài 0,45 m) | `fall_crevices` = 6, `test_waterfalls_from_crevices…` |

Số đo v2: 268k tam giác duy nhất · 19 test (18 chạy, 1 skip chờ tượng mới) · QA4 4 mã băm khác nhau · ảnh từ trên xuống `screenshots\TOP_final.png`.

## Ruling thêm
- R8 Rotunda dời 3,5 m ra trái–sau và nhỏ lại ~15 % (thân R 5,4 → 4,5) để hết đụng vòng cột; mốc đỉnh chòi lệch concept 21 px.
- R9 Thuyền dời ra nước thoáng phía trước-phải; lệch concept 64 px (dung sai test riêng 90 px).
- R10 Đài phun theo đúng vị trí concept (trước giữa-trái sân); khay đài phun R 4,3 nhô trước sân 3,5 m.
- R11 Bệ cổ thụ R 6,2 (cũ 5,6) + nâng 1,2 m để có bậc lên; ngọn cây ≈ 39 m (concept 40,5).

## Còn lại sau v2
🟡 như bảng v1 + tượng 1/7 chưa nặn lại (chờ ảnh), mặt tiền thềm trước điện vẫn là vách đá phẳng cao ở bên phải thang phải, bọt chân vách ít.

# v3 — hoàn tất cây thẳng, lối đi ngang, 2 cột đầu thang phải & đủ 3 tượng vàng khác nhau (2026-12-04, Claude + Antigravity)

| # | Hạng mục v3 | Thực hiện | Test / số đo |
|---|---|---|---|
| C1 | Cây cổ thụ thẳng trục + đá gốc gọn trong bệ | `prep_sculpts.py` thêm `extra_tilt = 30°` + `trim_base` bỏ gờ vòng bệ thừa; bệ `R = 7,0 m` (`TREE_DRUM_H = 0,0`), cây cao `14,5 m`, đá gốc `r = 4,74 m` (lệch tâm `1,79 m` → `6,53 ≤ 6,70 m`), nghiêng `9,1°` | `test_tree_seated_on_pedestal` ✅ |
| C2 | Bỏ bậc phụ gần cây + dựng 2 cột rãnh thắp lư lửa ở đầu thang phải | Mặt bệ cổ thụ liền phẳng chiếu nghỉ `z = 24`; thêm `E5R_gate_columns` (2 cột rãnh `6,2 m` + lư lửa đồng hai bên đầu mút thang phải, không chắn bậc) | `gate_columns = 2`, `gate_vs_stair = 0`, `tree_vs_gate = 0` ✅ |
| C3 | Lối đi ngang thông suốt từ đỉnh thang trái sang chân thang giữa | Mở rộng `TERRACE_24` ra `y0 = 29,6`, thu bậc chân bệ phía trước `PLINTH_FRONT = (0,6; 0,3)`, bỏ lư chắn trên mặt thềm → hành lang ngang trước bệ tượng rộng `1,95 m`; kiểm đồ thị đi bộ lưới `0,25 m` (chừa `0,45 m` quanh vật cản) thông suốt toàn công trình | `test_walkable_network_reaches_everything`, `test_statue_pedestals_do_not_block_the_terrace` ✅ |
| C4 | Chuẩn hóa 2 mảnh TRELLIS mới (`e5r_goddess`, `e5r_fountain_group`) | `prep_sculpts.py`: `e5r_goddess.glb` (`rx = -21°, ry = 0°`, 1 đảo, `699,9k → 30,0k` tam giác, tex `1024`, nhuộm vàng đồng `tint_statue`) · `e5r_fountain_group.glb` (`rx = -9°, ry = 0°`, 1 đảo, `699,7k → 35,0k` tam giác, tex `1024`, nhuộm vàng đồng); trục mặt trước `-Y` khớp `e5r_statue.glb` | `test_three_statues_differ_when_sculpts_exist` chạy thật ✅ (0 skip) |
| C5 | Tự soi vòng 1 v3 (`v3 → v3b`): bỏ bệ chồng bệ ở đài phun + chỉnh tỷ lệ & góc quay 3 tượng vàng | Vòng đầu (`job #463`): `E5R_fountain` còn giữ chén lathe cao `2,0 m` bên dưới 2 tầng vỏ sò của `e5r_fountain_group` làm chồng 4 tầng bệ và hải mã bé; `S1`/`S2` góc `0,55`/`0,45 rad` chưa đối xứng rõ và cao `5,1 m` hơi nhô khỏi bóng concept; `QA4` lần đầu dính cache RAM bản v2. Sửa `v3b` (`job #466`): hạ trụ trong lòng hồ xuống trống thấp `0,50 m`, nâng nhóm hải mã lên `4,3 m`, xoay `rz = -148°` hướng vào sân; chỉnh `S1` (`rz = +42°`) & `S2` (`rz = +20°`) cùng cao `4,85 m` nhìn đối xứng qua thang giữa; đóng/mở lại sân khấu 3D trước khi chạy `qa4.mjs` | `21/21` test xanh · `325.093` tam giác · `14/14` cặp BVH overlap `= 0` · 4 mã băm `QA4` khác nhau ✅ |

## Ruling thêm (v3)
- R12 Ruling: Bỏ 5 bậc phụ lên bệ cổ thụ (`TREE_DRUM_H = 0,0`, bệ `R = 7,0 m` đồng mức chiếu nghỉ `z = 24`) và thêm 2 cột rãnh `6,2 m` có lư lửa ở đầu thang phải (`GATE_COLS`) — theo yêu cầu anh để đầu thang phải kết thúc mạch lạc và lối bước vào mặt bệ cổ thụ thông thoáng — bệ cây không còn gờ nâng `1,2 m` so với chiếu nghỉ.
- R13 Ruling: Hạ trụ giữa bể đài phun từ `2,0 m` xuống trống đá-vàng thấp `0,50 m` (`zP + 0,50 → zP + 1,00`, `R = 1,85 → 1,60 m`), nâng `e5r_fountain_group` từ `2,9 m` lên `4,3 m` (`fountain_top = zP + 5,3`) và xoay `rz = -148°` — mảnh TRELLIS nhóm đài phun đã đúc liền đế bát giác + 2 tầng chậu vỏ sò, bỏ trụ cao tránh lỗi "bệ chồng bệ", cho chậu vỏ sò `Ø 3,13 m` cân vừa lòng bể `Ø 6,4 m` và hải mã hướng vào sân (`+72°`) lộ rõ dáng 3/4 trên góc hero — bệ đài phun thấp hơn v2 nhưng tổng chiều cao cụm tượng giữ nguyên (`18,3 m`).
- R14 Ruling: Chỉnh cặp tượng đầu thang giữa `S1` (`e5r_goddess`, `rz = +42°`) và `S2` (`e5r_statue`, `rz = +20°`) cùng cao `4,85 m` (mũ bệ vàng `1,98 m`) — bù góc phối cảnh 3/4 gốc của hai mảnh TRELLIS (`-33,5°` và `-34,0°`) để hai tượng quay mặt đối xứng nhìn nhau qua thang giữa, khớp khít bóng concept trên `OVL_final.png` và không thò góc đế ra khỏi mũ bệ — thấp hơn v2 `0,25 m` (`5,1 → 4,85 m`).

## Chốt v3
- Hàng đợi GPU: `assemble_glb` job **#466** → `projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.glb` (`19,45 MB` Draco/JPEG, **325.093 tam giác** duy nhất = tổng theo vật, 70 vật thể); preview hero job **#467**; góc cao `TOP_v3.png` job **#468**.
- Bộ test `tests.test_singularity_samos_olympus_real`: **21/21 xanh** (`0` skip).
- Mốc hero (px, concept 1024²): `dome_apex` 17,1 · `temple_col_fl` 5,8 · `temple_col_fr` 4,3 · `tree_top` 25,5 · `plaza_center_floor` 7,1 · `rotunda_dome_top` 20,9 (R8) · `ship_mid` 64,1 (R9).
- Ảnh nghiệm thu tại `docs\redo\e5_olympus_samos\screenshots\`: `CMP_final.png`, `OVL_final.png`, `TOP_v3.png`, `QA4_final_{0,90,180,270}.png` (SHA-256 `986b99090b1af8eb`, `81b35d3bbf541f92`, `7b8d7001fd9909f5`, `86afd57cdb71b06e`), `QA4_final_sheet.png`.
- Tuân thủ tuyệt đối ràng buộc: KHÔNG chạy KTX2, KHÔNG đẩy Selorson, KHÔNG commit git, KHÔNG xoá bản cũ hay thư mục nháp E5/E6.

## Bảng tự chấm cuối (v3)
| Hạng mục | Chấm |
|---|---|
| Bố cục & mạng đi bộ: khay bát giác, núi kín, sân exedra + vòng cột C, rotunda tách rời vòng cột, 3 thang có đầu/đuôi + lối đi ngang trước bệ điện thông suốt, 2 cột cổng đầu thang phải, đại điện + vòm vàng, cổ thụ thẳng nằm trọn trên bệ, 6 thác chảy từ khe đá, thuyền vùng nước thoáng | ✅ |
| 3 tượng vàng khác nhau (`e5r_goddess` nữ thần bán khỏa · `e5r_statue` thần nam cầm đinh ba · `e5r_fountain_group` hải mã có cánh trên bệ vỏ sò 2 tầng): hướng quay đối xứng qua thang / hướng vào sân, không bệ chồng bệ | ✅ |
| Hình học & ngân sách: 325,1k ≤ 600k tam giác, khối kín manifold (`sea_water`, `tray_base`, `trireme_hull`), `floating == []`, `out_of_tray == []`, `overlaps` 14 cặp BVH `== 0`, test `21/21` xanh | ✅ |
| 4 góc xoay thực tế trong `akunarch.exe` + góc cao `TOP_v3.png`: nạp đúng bản v3 mới, không hở lưới, không ngược hướng | ✅ |
| Đá núi góc cạnh thấp tam giác, chi tiết đầu cột / hoa văn vòm vàng / nước gợn sóng / trán tường ảnh cắt đơn giản hơn tranh AI; lưng núi tự dựng (R2); vị trí rotunda (R8) & thuyền (R9) dời nhẹ tránh va chạm | 🟡 |

# v4 — xử lý 4 điểm anh khoanh cận cảnh trong app (2026-12-04, Antigravity)

| # | Anh khoanh & yêu cầu | Xử lý triệt để (`v4` → `v4b`) | Test / số đo |
|---|---|---|---|
| D1 | **Hình 1:** Hai bên đầu mút thang phải có mấu má thang & gờ viền tròn lòi lên gây xấu và dễ vấp té; hạ thấp & thu nhỏ 2 trụ cột hoặc đặt làm điểm kết thúc cầu thang | Cho 2 má thang phải kết thúc mượt vào trụ vuông phẳng (`z = 24,88`), đặt 2 cột rãnh thu gọn (`GATE_COL_H = 2,85 m`, `r = 0,31 m` thay vì `6,2 m` / `0,50 m`) đứng ngay đỉnh 2 trụ kết thúc má thang; bỏ gờ `tree_drum` `40 cm` cắt ngang mặt sàn đi bộ, lát liền phẳng toàn bộ mặt `z = 24,0` | `CLOSEUP_1_gate.png`, `gate_vs_stair = 0`, `test_every_stair_has_logical_start_and_end` ✅ |
| D2 | **Hình 2:** Mép thềm trước đại điện nhìn xuống quảng trường trống trơn nguy hiểm | Đua ban công đá cẩm thạch đỡ bằng con-sơn ra `y = 28,75` (`E5R_terrace_balcony`, cao hơn mái exedra `> 5 m`, chừa sân đứng `1,65–2,50 m`), dựng lan can con tiện đá cẩm thạch chỉ vàng (`h = 0,88 m`) chạy suốt mặt tiền và hai bên mép vực | `CLOSEUP_2_balcony.png`, `balustrade_vs_exedra = 0` ✅ |
| D3 | **Hình 3:** 3 cây đèn cao bên hông phải đại điện thừa thãi, thay bằng bậc cầu thang đi xuống cây thần | Xoá hẳn `TALL_STANDS = []`; mở cầu thang đá 9 bậc rộng `4,8 m` (`E5R_stair_tree_side`, `x = 5,1 → 8,2`, `z = 26,5 → 24,0`) từ hông phải đại điện đi thẳng xuống sân trước cổ thụ; chạy diềm chìa khoá vàng và lan can đá dọc mép bệ & cung vách cây thần | `CLOSEUP_3_tree_stair.png`, `tree_vs_stairs = 0`, `temple_vs_stairs = 0` ✅ |
| D4 | **Hình 4:** Hông trái đại điện cần hành lang đi xuống cầu thang trái, trang trí thêm và dựng lan can ở mép | Dựng hành lang trên hông trái (`E5R_left_gallery`, `z = 26,5`) ốp diềm chìa khoá vàng + cầu thang 13 bậc đế đặc (`E5R_stair_left_side`, `y = 44,2 → 39,0`) nối xuống hành lang dưới `z = 22,75` ngay đầu thang trái; dọn sạch đá xám lấn bậc, làm thẳng vách bệ (`m = 9,0`) và dựng lan can đá + 2 lư góc suốt mép vực | `CLOSEUP_4_left_corridor.png`, `walk_graph` 5 thang liên thông 100 % ✅ |

## Ruling thêm (v4)
- R15 Ruling: Đặt 2 cột rãnh thắp lửa thu gọn (`h = 2,85 m`, `r = 0,31 m`) trực tiếp lên trụ vuông kết thúc hai má thang phải (`x = 13,0 ± 1,91; y = 32,96; z = 24,885`) và bỏ gờ nổi `40 cm` của bệ cây trên phần sàn liền chiếu nghỉ — theo chỉ đạo trực tiếp của anh ở Hình 1 để triệt tiêu mấu lòi gây vấp và vừa tầm mắt — cột cổng thấp hơn bản v3 (`2,85 m` so với `6,2 m`).
- R16 Ruling: Bỏ 3 giá lư cao `TALL_STANDS`, bổ sung 2 thang hông (`E5R_stair_tree_side` 9 bậc sang cây thần, `E5R_stair_left_side` 13 bậc nối hành lang hông trái xuống thang trái), ban công trước `y = 28,75` và hệ lan can đá `211` con tiện dọc toàn bộ mép thềm cao — theo chỉ đạo trực tiếp của anh ở Hình 2–4 để đảm bảo an toàn và đi bộ khép kín hai bên hông điện (bỏ hẳn nối tắt chênh cao độ trong `walk_graph`) — tăng nhẹ `+12,7k` tam giác (`325,1k → 337,8k`, vẫn rất xa trần `600k`).

## Chốt v4 (bản hiện hành trong app)
- Hàng đợi GPU: `assemble_glb` job **#476** → `projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.glb` (`19,47 MB` Draco/JPEG, **337.753 tam giác** duy nhất, 76 vật thể, `211` con tiện lan can, `3 + 2` cầu thang); preview hero job **#477**; góc cao `TOP_v3.png` job **#478**; 4 góc cận cảnh `CLOSEUP_1..4` job **#479–#482**.
- Bộ test `tests.test_singularity_samos_olympus_real`: **21/21 xanh (`0` skip)**, `17/17` cặp `BVHTree.overlap == 0`.
- Ảnh nghiệm thu tại `docs\redo\e5_olympus_samos\screenshots\`: `CMP_final.png`, `OVL_final.png`, `TOP_v3.png`, `CLOSEUP_{1_gate,2_balcony,3_tree_stair,4_left_corridor}.png`, `QA4_final_{0,90,180,270}.png` (4 mã băm SHA-256 khác nhau: `9698140327f271c1`, `296641fdb0891111`, `94cb1782869def37`, `b709af635f4180df`) + `QA4_final_sheet.png`.
- Không chạy KTX2, không đẩy Selorson, không commit git, không xoá bản cũ hay thư mục nháp E5/E6.

# v5 — tinh chỉnh 4 điểm anh góp ý tiếp trong app (2026-12-04, Antigravity)

| # | Anh chỉ trong 4 hình | Xử lý triệt để (`v5`) | Test / số đo |
|---|---|---|---|
| E1 | **Hình 1:** Xoá mấy cái đèn giữa thân thang trái & thang phải (xấu, rối mắt) | Xoá toàn bộ đèn ở giữa thân `STAIR_LEFT`, `STAIR_RIGHT` và 2 lư góc phụ; chỉ giữ 2 lư chân thang giữa + 2 lư đỉnh cột cổng đầu thang phải (`braziers = 4`) | `V5_1_no_stair_lamps.png`, `test_counts_match_concept` ✅ |
| E2 | **Hình 2:** Chỗ cầu thang hông trái chưa hợp lý vì không có đường đi xuống; không làm cầu thang phụ đi xuống cầu thang kia | Xoá hẳn cầu thang phụ `E5R_stair_left_side`; kéo `STAIR_LEFT` chạy liền một mạch `47` bậc từ thềm rotunda (`z = 13,0`) đáp **thẳng lên mặt hành lang phẳng hông trái đại điện (`z = 26,5`)** đồng mức nền cột đại điện | `V5_2_left_stair_direct.png`, `test_every_stair_has_logical_start_and_end`, `walk_graph` ✅ |
| E3 | **Hình 3:** Bệ cây thần nhìn giống bị lõm ở trong + cây thần đang nằm lệch tâm sân tròn | Đưa `TREE_BASE_C` trùng khít tâm sân tròn `TREE_C = (14,8; 43,0)` (`tree_base_offset = 0,0 m`, chừa vành đi bộ `2,35 m` tròn đều xung quanh); xây vành bệ bát giác viền vàng + đắp đặc khối đá cẩm thạch kem/trắng bên trong lấp kín hoàn toàn hốc cắt lõm dưới gốc cây | `V5_3_tree_base_filled.png`, `TOP_v3.png`, `test_tree_seated_on_pedestal` ✅ |
| E4 | **Hình 4:** Hai tượng vàng bị đặt lệch tâm và hơi méo | Cân đối tuyệt đối ban công trước điện quanh trục `X_AX` (`x = X_AX ∓ 7,8`), đặt `S1`/`S2` đúng chính giữa hai cánh ban công (`X_AX ∓ 6,05`), xoay đúng góc vuông đế (`33,5°` / `34,0°` → `0,0°` lệch cạnh) và dịch bù tâm đế vuông (`center_base=True`) trùng khít `0,0 mm` với tâm bệ đá | `V5_4_statues_centered.png`, `test_statues_removed_and_symmetric` ✅ |

## Ruling thêm (v5)
- R17 Ruling: Xoá 6 lư lửa dọc thân thang trái/thang phải (và 2 lư góc), chỉ giữ 4 lư (2 chân thang giữa + 2 đỉnh cột cổng đầu thang phải) — theo yêu cầu trực tiếp của anh ở Hình 1 để mặt thang thanh thoát — ít hơn số lư trên tranh AI gốc.
- R18 Ruling: Kéo `STAIR_LEFT` (`47` bậc, dốc `40,3°`) từ thềm rotunda (`z = 13,0`) lên thẳng hành lang phẳng hông trái đại điện (`z = 26,5`), bỏ hoàn toàn thang phụ hông trái; ban công trước điện (`z = 22,75`) làm đối xứng quanh trục điện (`X_AX ∓ 7,8`) đi từ đại điện xuống qua thang giữa — theo yêu cầu trực tiếp của anh ở Hình 2 ("không làm cầu thang phụ đi xuống cầu thang kia") — mạch giao thông tự nhiên 100 % một chiều thang liền mạch.
- R19 Ruling: Đưa cổ thụ về đúng chính giữa tâm sân tròn `(14,8; 43,0)` (`tree_base_offset = 0,0 m`), bọc vành bệ bát giác viền vàng + lấp đặc đá cẩm thạch ở chân rễ; đồng thời căn vuông `0,0°` và dịch bù tâm đế cho 2 tượng vàng `S1`/`S2` — theo yêu cầu anh ở Hình 3 & Hình 4 — triệt tiêu hoàn toàn vết lõm gốc cây và độ lệch/méo đế tượng.

## Chốt v5
- Hàng đợi GPU: `assemble_glb` job **#483** → `projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.glb` (`19,45 MB` Draco/JPEG, **334.553 tam giác** duy nhất, 74 vật thể, `196` con tiện lan can, `tree_base_offset = 0,0 m`); preview hero job **#484**; góc cao `TOP_v3.png` job **#485**; 4 góc cận cảnh `V5_1..4` job **#486–#489**.
- Bộ test `tests.test_singularity_samos_olympus_real`: **21/21 xanh (`0` skip)**, `17/17` cặp `BVHTree.overlap == 0`.
- Ảnh nghiệm thu tại `docs\redo\e5_olympus_samos\screenshots\`: `CMP_final.png`, `OVL_final.png`, `TOP_v3.png`, `V5_{1_no_stair_lamps,2_left_stair_direct,3_tree_base_filled,4_statues_centered}.png`, `QA4_final_{0,90,180,270}.png` (SHA-256 `867dd55be62e7db5`, `ce9d441ecf535e27`, `212b9cae9cd62514`, `4d68c21277b4c5c5`) + `QA4_final_sheet.png`.
- Không chạy KTX2, không đẩy Selorson, không commit git, không xoá bản cũ hay thư mục nháp E5/E6.

# v6 — bồi đắp đầy đặn sườn đá phía trước-trái bệ Cây Thần (2026-12-04, Antigravity)

| # | Anh khoanh cận cảnh (`3ceb2ef0.jpg`) | Xử lý triệt để (`v6`) | Test / số đo |
|---|---|---|---|
| F1 | Mép rễ đá phía trước-trái (`az ≈ -180°..-120°`, `z = 26–28 m`) của mảnh TRELLIS `e5r_tree.glb` nhô ngang ra trên khoảng trống `z = 24–26 m` tạo cảm giác rỗng bên trong | Thu mượt mép vát phẳng dưới đáy (`z_local < 0,275`, `r_local > 0,21`) trên bản sao lưới `me_t` để triệt tiêu mặt cắt bệt UV; đồng thời đắp thêm tầng vai đá cẩm thạch trắng/kem thứ 2 (`r_kerb = 4,68 m`, 20 tảng chân + 8 tảng vai cao tới `z ≈ 27,9 m`) ôm kín đầy đặn gầm rễ phía tây / trước-trái | `V6_tree_base_solid.png`, `V6_tree_base_side.png`, `tree_base_radius = 4,60 m`, `test_tree_seated_on_pedestal` ✅ |

## Ruling thêm (v6)
- R20 Ruling: Thu mượt mép đá cắt phẳng tầng đáy (`z_local < 0,275`, `r_local ≤ 0,21`) trên bản sao lưới cổ thụ và đắp gò đá cẩm thạch Pentelic 2 tầng (`r_kerb = 4,68 m`, đỉnh vai `z ≈ 27,9 m`) đỡ kín gầm rễ phía tây / trước-trái — theo chỉ đạo trực tiếp của anh trên ảnh khoanh `3ceb2ef0.jpg` để bệ cây đặc khối 100 %, không còn hàm ếch rỗng bên dưới — tăng nhẹ `+680` tam giác (`334.553 → 335.233`), vẫn giữ hành lang đi bộ rộng `2,27 m` quanh sân tròn.

## Chốt v6
- Hàng đợi GPU: `assemble_glb` job **#490** → `projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.glb` (`19,47 MB` Draco/JPEG, **335.233 tam giác** duy nhất, 74 vật thể, `196` con tiện lan can, `tree_base_offset = 0,0 m`); preview hero job **#491**; góc cao `TOP_v3.png` job **#492**; 2 góc cận cảnh bệ cây `V6_tree_base_{solid,side}.png` job **#493–#494**.
- Bộ test `tests.test_singularity_samos_olympus_real`: **21/21 xanh (`0` skip)**, `17/17` cặp `BVHTree.overlap == 0`.
- Ảnh nghiệm thu tại `docs\redo\e5_olympus_samos\screenshots\`: `CMP_final.png`, `OVL_final.png`, `TOP_v3.png`, `V6_tree_base_{solid,side}.png`, `QA4_final_{0,90,180,270}.png` (SHA-256 `da37223d9c8d8662`, `05fbe6d4f7341352`, `1ede6a853e8258d5`, `44f17c1eff883551`) + `QA4_final_sheet.png`.
- Không chạy KTX2, không đẩy Selorson, không commit git, không xoá bản cũ hay thư mục nháp E5/E6.

# v7b — chuẩn hóa lại `e5r_tree.glb` thẳng đứng đúng tâm gốc & dựng bệ đá 2 tầng cao `1,86 m` lộ trọn bộ rễ như ảnh gốc (2026-12-04, Antigravity)

| # | Anh nhận xét sau v6 | Nguyên nhân kỹ thuật & Xử lý triệt để (`v7` → `v7b`) | Test / số đo |
|---|---|---|---|
| G1 | Đắp đá thêm che mất gốc cây quá nhiều; bệ đá của v5/v6 còn thấp; cây chưa nằm chính giữa bệ và vẫn hơi nghiêng so với bệ | **1) Chuẩn hóa lại `e5r_tree.glb` từ bản thô `comfy\...00012.glb` (`sculpt\prep_sculpts.py`):** Khử độ dốc mặt sàn isometric bằng phép trượt dọc `Z` (`z' = z + 0,115x - 0,235y`) thay vì xoay lệch trục, cắt phẳng ngang đĩa sàn ở `zcut = 0,118` (giữ nguyên vẹn 100 % vỏ ngoài gò đá trắng hoa văn vàng và bộ rễ bạc, đóng kín `open_edges = 0`), và tính tâm `(0, 0)` theo đúng gò đá gốc `z < 0,16` (thay vì `z < 0,34` bị nhánh lá thấp kéo lệch tâm `~2 m`) → `tree_lean_deg` giảm từ `9,1°` xuống **`1,3°`**!<br>**2) Bệ đá 2 tầng đặt cao chính giữa sân tròn (`build_tree_pedestal`):** Bỏ toàn bộ đá tảng đắp che gốc của v6; dựng bệ thờ 2 tầng cao **`1,86 m`** (`z = 24,00 → 25,86 m`) đúng tâm `(14,8; 43,0)` gồm bệ bát giác 8 trụ đá góc + 2 dải phù điêu vàng `meander_gold` + đài trụ 16 cạnh viền vàng (`r = 3,86 m`) đỡ khít gò rễ (`r = 3,69 m`), quay mặt chính diện camera hero (`rz = 29,2°`) lộ trọn 100 % gò đá gốc & rễ bạc | `V7_tree_concept_vs_3d.png`, `V7_tree_front_closeup.png`, `V7_tree_side_closeup.png`, `tree_lean_deg = 1,3°`, `tree_base_offset = 0,0 m`, `test_tree_seated_on_pedestal` ✅ |

## Ruling thêm (v7b)
- R21 Ruling: Thay thế R20 bằng chuẩn hóa trượt dọc `Z` cho `e5r_tree.glb` (`open_edges = 0`, `lean = 1,3°`, tâm gốc trùng khít `(0, 0)`) đặt nổi lộ trọn gốc rễ trên bệ đá cẩm thạch–vàng 2 tầng cao `1,86 m` (`8` trụ góc bát giác + đài trụ `16` cạnh `r = 3,86 m`) tại đúng tâm sân tròn `(14,8; 43,0)` và xoay `rz = 29,2°` hướng thẳng camera hero — theo yêu cầu trực tiếp của anh để khớp sát ảnh gốc (bệ cao giữa sân tròn, cây đứng thẳng chính giữa bệ, không đắp đá che lấp rễ) — lệch mốc `tree_top` trên góc hero giảm còn `~19 px` (`≤ 45 px`).

## Chốt v7b (bản hiện hành trong app)
- Hàng đợi GPU: `assemble_glb` job **#501** → `projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.glb` (`19,50 MB` Draco/JPEG, **338.842 tam giác** duy nhất, 76 vật thể, `196` con tiện lan can, `tree_base_offset = 0,0 m`, `tree_lean_deg = 1,3°`); preview hero job **#502**; góc cao `TOP_v3.png` job **#503**; 3 góc cận cảnh `V7_tree_*` job **#504–#506**.
- Bộ test `tests.test_singularity_samos_olympus_real`: **21/21 xanh (`0` skip)**, `17/17` cặp `BVHTree.overlap == 0`.
- Ảnh nghiệm thu tại `docs\redo\e5_olympus_samos\screenshots\`: `CMP_final.png`, `OVL_final.png`, `TOP_v3.png`, `V7_tree_concept_vs_3d.png`, `V7_tree_{hero_zoom,front_closeup,side_closeup}.png`, `QA4_final_{0,90,180,270}.png` (SHA-256 `782cd8e80e89e71b`, `679f1911e80036c0`, `a95f021b43242b8c`, `7dd797c0d3885318`) + `QA4_final_sheet.png`.
- Không chạy KTX2, không đẩy Selorson, không commit git, không xoá bản cũ hay thư mục nháp E5/E6.


---

# Bản Cơ Khí Chuyển Động — Chế độ C `horological_idle` (2026-12-08, Antigravity)

Bám sát ảnh khóa 3D `concepts\great_houses_locked_3d\concept_house_e5_olympus_samos_clockwork_hero.jpg` (`1024 × 1024`) theo chuẩn `SKILL.md` Chế độ C & `KINH_NGHIEM.md` §18, kế thừa 100% bố cục mạng đi bộ & tỷ lệ kiến trúc đã duyệt của Bản thật `v7b` đồng thời cơ khí hóa đồng bộ toàn bộ 5 tầng chuyển động (`idle = 8,0 s @ 24 fps`, `0` giật). Mọi job render nháp (`#1612..#1655`) khóa cứng `slug = null`, bảo toàn nguyên vẹn 100% mã băm SHA-256 của Bản thật (`7c6bfb0e2f034fb4`) và ảnh preview Bản thật (`d46493f51de54611`).

## Ruling (Bản Cơ Khí E5)
- **M1 Ruling:** Giải camera phối cảnh 3D riêng cho ảnh Concept cơ khí trên hệ tọa độ mặt bằng thực của Bản thật (`az = -48,38°`, `el = 27,83°`, `D = 204,35 m`, `lens = 97,66 mm`, `HALF_COL_X = 6,20 m`) với 2 bể biển kính giật bậc trực giao trục `(X, Y)` (`Bể Trái [-16,1; 12,1] × [0,78; 18,4]`, `Bể Thuyền Phải [13,3; 23,1] × [18,6; 45,4]`) — ngăn lỗi kéo dãn hộp anamorphic khi nhìn từ đỉnh `OVERHEAD 90°` trong khi vẫn khóa khít 10 mốc Hero — đạt **`RMS = 5,49 px <= 6,0 px`**.
- **M2 Ruling:** Nướng bù tỷ lệ sâu `sy = 1,44 × H_tree` (`H_tree = 14,80 m`) trực tiếp lên lưới `CW_samos_sacred_tree` kết hợp nén mượt phần gò đá rêu (`z_norm < 0,25 → <= 2,08 m`) nằm chìm hoàn toàn bên dưới mặt đĩa bồn thép sẫm của **Trống Cơ Khí Chìa Khóa Vàng 2 Tầng** (`zT + 3,45 m`, đặt đúng tâm `TREE_C = (15,40; 44,50)`, `offset = 0,0 m`) và bện `16` mạch rễ dây bạc – đồng tròn chữ S (`8-gon` loft `2-manifold`) ôm vào eo thân bạc xoắn — khắc phục độ bẹt chiều sâu gốc (`0,675`) của mảnh TRELLIS và xóa sạch mảng rêu tím dưới chân cây — đạt độ đẳng hướng vòm tán `360°` **`canopy_xy_aspect = 0,9643 >= 0,88`**.
- **M3 Ruling:** Thu vách núi thép đa diện `CW_olympus_metal_massif` vào `X <= 8,85 m` (mặt trong sơn `gunmetal`) và `Y <= 54,8 m`, đồng thời bổ sung `5` trụ tinh thể thép đa diện + `3` giàn cắt kéo chữ X đôi ở mặt hậu `180°` (`y = 57,35 m`) — xóa triệt để mảng vách xám phẳng đứng dưới Cầu thang phải (làm nổi bật dàn `6` đại bánh răng đồng `Ø 3,1..3,8 m` & trục vít nâng núi trên nền khoang máy tối như Concept) cũng như xóa mảng lưng phẳng khi xoay `180°` trên `akunarch.exe` — `gear_wall_overlaps == []`.
- **M4 Ruling:** Dời tâm giếng tinh bàn Quảng trường Học viện Pythagoras lùi `+0,90 m` theo `+Y` (`dial_cy = 20,00 m`, vành răng `192T, m = 54 mm`, rô-to Sao Mặt Trời 16 tia `Ø 8,96 m` quay ngược chiều) và hướng 4 dòng thác kính ngọc lam trong mờ (`Transmission = 0,62, Alpha = 0,78`) rót thẳng vào cánh `4` guồng nước đồng `Ø 4,0 m` — tách khe an toàn `31,8 cm` khỏi cổ diềm vàng thùy Đài phun Hải Mã và khoe trọn nan hoa cả 4 guồng nước ở mặt tiền — `0` giao cắt BVH.

## Lộ Trình 3 Vòng Tự Soi (`v1 → v2 → final`)
| Vòng | Hạng mục phát hiện khi soi 3 tầm nhìn & 4 khung cắt `1:1` | Xử lý triệt để | Số đo / Kiểm định |
|---|---|---|---|
| **Vòng 1 (`v1`)** | Sóng đồng Samos còn thưa (3 nhánh mảnh); nước kính hơi có vân sóng lặp; 2 ngọn lửa chân thang giữa bị gán nhầm `mat_idx` thép sẫm; Sao Mặt Trời Pythagoras & 5 bánh răng trán tường hơi nhỏ; thiếu cửa vòm lưới vàng trên Rotunda & tang trống Vòm Vàng; gò rêu dưới gốc cổ thụ còn lộ trên trống vàng | Mở rộng 6 cụm sóng đồng lên `29` sống sóng bản rộng chữ S + bỏ sóng sine cao tần trên kính biển; gán chuẩn vật liệu `flame` phát sáng; mở rộng Sao Mặt Trời 16 tia lên `Ø 9,0 m`, 6 đại bánh răng thang phải `m = 112 mm`, 5 bánh răng trán tường `m = 50 mm` + thêm tượng tiền sảnh `CW_statue_pronaos`; đúc `36` cửa vòm lưới vàng `2-manifold` trên Rotunda & Đại Điện; nâng Trống Chìa Khóa Vàng 2 tầng lên `3,45 m` | `13/13` test xanh (`494,4k → 508,8k` tris) |
| **Vòng 2 (`v2`)** | Dưới cầu thang phải còn mảng vách bạc đứng cao `22 m` che tối tương phản dàn 6 bánh răng và hộp `bulkhead` phải nhô ra ngoài viền đỏ `OVL`; gò rêu tím của cổ thụ vẫn nhô nhẹ khỏi miệng trống và 12 thanh rễ thẳng hình nón cứng; bậc thang trơn liền dải cam và má thang lóa trắng; thác nước đặc che một phần mặt trước guồng nước | Mở thoáng hoàn toàn khoang máy thép tối `gunmetal` dưới cầu thang phải (`X > 8,85 m`) + thu gọn hộp vách máy vào đúng bóng Concept; ép chìm 100% gò đá rêu xuống dưới đĩa bồn `zT + 3,45 m` & loft `16` rễ dây bạc – đồng uốn chữ S mềm mại ôm thân cây; tách khía từng mặt bậc thanh răng vàng + cổ bậc tối + má thang `silver_facet_mid` + lư lửa dọc thang; bật truyền sáng `Alpha = 0,78` cho thác & rót thẳng vào cánh guồng; bồi `5` trụ tinh thể thép + `3` giàn cắt kéo mặt hậu `180°` | `13/13` test cơ khí + `21/21` test Bản thật + `29/29` test lõi = **`63/63` xanh 100%** |

## Chốt Bản Cơ Khí `final`
- **Đóng gói chính thức (`JPEG + Draco`, cấm chạy `KTX2`):** `gpu_enqueue {slug: 'singularity-samos-olympus', mode: 'assemble_mechanism_glb'}` job **#1658** → `projects\singularity-samos-olympus\clockwork\singularity-samos-olympus_mechanism.glb` (`11,48 MB`, `sha256 = 22198c56eaf2d15f`, **`515.826` unique / `545.824` instanced tam giác `<= 900.000`**, `82` cụm).
- **Bảo toàn tuyệt đối Bản thật `v7b`:** `singularity-samos-olympus.glb` giữ nguyên `sha256 = 7c6bfb0e2f034fb4`, `singularity-samos-olympus_preview_1080p.png` giữ nguyên `sha256 = d46493f51de54611`, `project.akun.json` giữ nguyên `glb_path` & `preview_render_path`.
- **Thông số động học `horological_idle` (`8,0 s @ 24 fps`, `0,000° / 0,000 mm` sai số khép vòng):**
  + `55` bánh răng đồng hồ `2-manifold` chia đủ 5 tầng (`8` biển sóng & guồng thác · `10` gầm máy & dẫn động vít nâng núi · `14` Học viện Pythagoras, 6 đại bánh răng thang phải & 2 vành hành tinh Rotunda · `5` vành hành tinh Trống Cổ Thụ & hoa thị tán tím · `18` Đại Điện Olympus gồm 8 bánh răng chân cột, 5 bánh răng trán tường trước, 3 trán tường sau & **2 vành bánh răng thiên văn đồng vàng xoay ngược chiều quanh chân Mái Vòm Vàng đóng kín** nhô `+0,602 m` / `+0,470 m`).
  + `8` trụ cột trục vít xoắn đôi tự xoay (`CW_pantheon_screw_col_0..7`) + `7` trục vít me xoắn nâng núi & gầm máy (`2-manifold`) + `3` chóp cơ khí mũi khoan thiên văn tự xoay (đỉnh Vòm Vàng Olympus, đỉnh Vòm Bạc Rotunda & lõi gầm) + Rô-to Sao Mặt Trời 16 tia Pythagoras + Con lắc đồng hồ (`±6,0°`) + `6` cụm dải sóng đồng vàng Samos (`29` sống sóng `2-manifold`) + Chiến thuyền đồng Trireme nhấp nhô & quạt `2` hàng mái chèo (`22` mái chèo, `0` thủy thủ/spoil).
  + `10/10` khối kiến trúc đặc `2-manifold` (`open_edges = 0`), `gear_wall_overlaps == []`, `ship_collisions == []`, `blocked_stair_mouths == []`, `4` bảng đồng trơn `0` chữ.
- **Ảnh nghiệm thu tại `docs\redo\e5_olympus_samos\screenshots\`:**
  + Đối chiếu 3 tầm nhìn & 4 khung cắt `1:1`: `CMP_mech_final.png`, `OVL_mech_final.png`, `OVERHEAD_mech_final.png`, `CLOSEUP_mech_final_pantheon_tree.png`, `CLOSEUP_mech_final_sea_pythagoras.png`, `ZOOM_mech_final_{sea_waves_waterwheels_trireme,exedra_pythagoras_scissor_rotunda,right_stair_gears_tree_cliff,olympus_pantheon_golden_dome}.png`.
  + Nghiệm thu trực tiếp trên `akunarch.exe` (`variant: 'mechanism'`, đóng ngăn kéo `.glb`, tắt `⊞ Thước`): `QA4_mech_final_{0,90,180,270}.png` (4 SHA-256 khác nhau: `ade2be85083a5399`, `f0b88db9c7f1e180`, `4eef0af58e783ee3`, `9c196f1bab2535ca`), `QA4_mech_final_sheet.png` và `MOTION_idle_proof.png` (`t = 0,0 / 1,8 / 4,6 s`, **`changed_px = 104.901`**, `max_delta = 236,00`).
- **Trạng thái dọn nháp:** Giữ nguyên `scratch\redo\e5_olympus_samos\` và ảnh `v1` để anh đối chiếu nếu cần; chờ anh duyệt trên `akunarch.exe` và nhắn `OK` mới dọn sạch.


---

## Tinh Chỉnh Trực Tiếp 5 Vùng Anh Khoanh Đỏ Trên App (`v4 / final` — 2026-12-08, Antigravity)

Đối chiếu ảnh anh khoanh đỏ 5 vùng (`1..5`) với ảnh Concept cơ khí gốc:

| # | Vùng anh khoanh đỏ | Xử lý triệt để (`v4 / final`) | Test / Số đo khóa lỗi |
|---|---|---|---|
| **1 & 2** | Thang cuốn dẫn lên Cây Thần bị lan can chắn ở đầu trên; thiết kế thang cần giống thang cuốn bản cơ khí gốc hơn | Căn phẳng mép trước chiếu nghỉ `LANDING_R` (`y1 = 35,10 m`) trùng khít tấm lược ra của thang phải, bỏ 2 cột cao chắn đầu thang và mở rộng khe cắt lan can `±2,55 m` (`right_escalator_corridor_blockers == []`); nâng cấp cả hai thang sườn thành **Thang Cuốn Cơ Khí Cổ Ngỗng Chữ S** (`_build_horological_s_escalator_y`) có 2 đầu tang trống tròn (bullnose), má bạc phay rãnh xích âm, băng tay vịn cuốn `blued_steel` trên gờ đồng vàng và **`28 + 26 = 54` bậc thang cuốn đồng khía rãnh (`CW_esc_step_right_*`, `CW_esc_step_left_*`) trượt phẳng ngang liên tục đi lên** (`seam = 0,000 mm`) | `test_08_escalator_steps_glide_smoothly_upward_to_sacred_tree`, `right_escalator_corridor_blockers == []` ✅ |
| **3** | Hệ thống bánh răng làm giống cơ cấu kéo thang cuốn quay | Đổi 6 bánh răng rời sang **Hộp Số Truyền Động Thang Cuốn 7 Bánh Răng 2 Tầng So Le Tam Giác (`g_rstair_0..6`, dày `640 mm`, `m = 98 mm`)** gắn sát dưới thanh răng đồng bụng thang cuốn (`x = 14,52 m`): `4` bánh hàng trên `32T` quay `-3` vòng/chu kỳ đẩy thanh răng thang cuốn đi lên `(+Y, +Z)`, `3` bánh trung gian hàng dưới `24T` quay `+4` vòng đảo chiều ăn khớp đúng vòng chia `0,000 mm`, ôm gọn trong khung giằng tam giác thép sẫm & gối ổ bi đồng (`0` cọc hàng rào chắn gầm) | `test_02`, `test_04`, `gear_wall_overlaps == []` ✅ |
| **4** | Chậu cây làm giống khối đồng có hoa văn; thân cây thêm các đường vân màu tím giống bản gốc hơn | Chế tác lại `CW_tree_meander_drum` bằng **đồng đúc cổ (`aged_bronze` + `brass_warm` + `brass_gold`) 2 tầng chạm khắc nổi 3D thật `3.672` mặt hoa văn Chìa Khóa Hy Lạp (`Greek-Key Meander` `2-manifold`)** + `8` trụ bổ trụ đồng đúc + mặt bồn nan hoa đồng tâm (`0` đĩa đen phẳng); khảm đậm **các đường vân tím amethyst phát sáng** dọc rãnh vỏ xoắn trên texture 2K của thân bạc kết hợp `14` mạch gân tím nổi `CW_tree_violet_veins` ôm khít lõi thân bạc (`0` sợi phóng ra tán lá) | `tree_drum_meander_relief_faces = 3.672`, `CW_tree_violet_veins` ✅ |
| **5** | Vòm của Quảng trường làm đúng thiết kế gốc, không làm mái phẳng | Xóa hẳn mái phẳng; dựng chuẩn **Hành Lang Vòng Cột Đôi Hình C (`20 × 2 = 40` cột rãnh bạc đầu đồng) & Mái Vòm Sống Nóc Cong Bạc Phay (`add_arc_profile_bm` `2-manifold`)** có dải răng cưa vàng `Dentils`, `38` gân sườn bạc phay uốn vòm (đỉnh sống vòm cao hơn diềm mái `+1,04 m`, tính cả chóp hồi `exedra_roof_crown_rise_cm = 223`) và **2 Cổng Trán Tường Tam Giác Cổ Điển (`Propylon Gable Pediments /\`)** đính hoa thị đồng ở hai đầu chữ C | `exedra_roof_crown_rise_cm = 223 >= 75` ✅ |

### Ruling Bổ Sung (`v4 / final`)
- **M5 Ruling:** Đồng bộ `STAIR_RIGHT["y1"] = 35,10 m` trùng khít mép trước `LANDING_R[1] = 35,10 m`, bỏ 2 trụ cột cao đầu thang phải và dựng quỹ đạo cổ ngỗng chữ S `C¹` (`a = 0,075`) cho `54` bậc thang cuốn đồng trượt ngang liên tục (`28` bậc phải + `26` bậc trái, dùng chung 1 mesh `2-manifold` `CW_samos_escalator_step_mesh`) — giải phóng 100% lối ra lên Sân Cây Thần và tái hiện đúng chuyển động thang cuốn cơ khí — `right_escalator_corridor_blockers == []`.
- **M6 Ruling:** Bố trí hộp số `7` bánh răng `g_rstair_0..6` (`32T ↔ 24T, m = 98 mm, D = 2,744 m`) theo 2 hàng so le tam giác (`α = 33,05°`, bước bánh trên `4,60 m`) ngay dưới thanh răng bụng thang cuốn phải — đảm bảo cả `4` bánh hàng trên (`0, 2, 4, 6`) cùng quay chiều âm `-3` vòng đẩy thanh răng thang cuốn đi lên trong khi `3` bánh hàng dưới (`1, 3, 5`) quay `+4` vòng truyền lực liên hoàn `0,000 mm` sai số vòng chia — `gear_wall_overlaps == []`.
- **M7 Ruling:** Đúc nổi 3D thật `68` ô hoa văn Chìa Khóa Hy Lạp (`16` ô tầng 1 + `16` ô tầng 2 + `36` ô diềm sân tròn = `3.672` mặt `2-manifold`) trên thân chậu đồng cổ `aged_bronze`, kết hợp khảm vân rãnh tím amethyst trên vỏ thân bạc và `14` sợi gân tím `CW_tree_violet_veins` giới hạn chặt trong lõi thân `r_xy <= 1,35 m, z_local <= 4,15 m` — tạo khối chậu đồng chạm trổ nổi khối thật 360° và vân tím tự nhiên trên thân cây mà không có sợi thừa dưới vòm tán.
- **M8 Ruling:** Quét tiết diện mái vòm cong 13 đỉnh `add_arc_profile_bm` (`sống vòm cao +1,04 m` trên diềm mái, `38` gân sườn bạc phay đồng sắc) trên đôi hàng cột rãnh đồng tâm (`r = 7,05 m & 9,35 m`) kết thúc bằng `2` cổng đầu hồi tam giác `Propylon` ở `EX_A0` và `EX_A1` — xóa triệt để mái phẳng ở vùng `#5`, khớp 1:1 kiến trúc Stoa vòng cung của Concept gốc.

### Chốt Gói Chính Thức Sau Tinh Chỉnh (`job #1672`)
- `singularity-samos-olympus_mechanism.glb`: `12,42 MB` (`JPEG + Draco`), `sha256 = 498c68b13e16fe12`, **`549.352` unique / `585.074` instanced tam giác `<= 900.000`**, `137` cụm, **`56` bánh răng `2-manifold` + `54` bậc thang cuốn trượt + `8` cột trục vít + `7` trục vít nâng núi + `3` chóp mũi khoan + rô-to Sao Mặt Trời + `6` dải sóng đồng + thuyền Trireme 2 hàng chèo + con lắc = `138` node chuyển động mượt `0` giật**.
- Bản thật `v7b` nguyên vẹn 100% (`sha256 = 7c6bfb0e2f034fb4`), bộ test **`64 / 64` xanh 100%** (`21/21` Bản thật + `14/14` cơ khí E5 + `24/24` lõi + `5/5` toán bánh răng).
- Nghiệm thu trực tiếp trên `akunarch.exe`: `QA4_mech_final_{0,90,180,270}.png` (`e4aff95e481536fb`, `1df1bcc87c348dea`, `23587dc502b581e9`, `9f4de147e165343c`) + `MOTION_idle_proof.png` (`changed_px = 15.233`, `max_delta = 217,00` sáng rõ dọc cả 2 dải bậc thang cuốn & hộp số 7 bánh răng!).


---

## Tinh Chỉnh Trực Tiếp Lần 2 Theo 2 Ảnh Anh Gửi (`v5 / final` — 2026-12-08, Antigravity)

Đối chiếu 2 ảnh chụp anh gửi từ `akunarch.exe` (`36034499.jpg` gầm mặt tiền + 2 thang cuốn, và `832d24ec.jpg` khoanh đỏ phần rễ cọng rời dưới gốc Cây Thần):

| # | Yêu cầu trực tiếp của anh | Xử lý triệt để (`v5 / final`) | Test / Số đo khóa lỗi |
|---|---|---|---|
| **1** | **Hai thang cuốn 1 cái chạy lên, 1 cái chạy xuống** | Bổ sung chiều vận hành `direction ∈ {+1, -1}` vào bộ nướng quỹ đạo tuần hoàn `_bake_seamless_idle_clip`: **Thang cuốn phải (`CW_stair_right`, `28` bậc dẫn lên Sân Cây Thần) trượt ĐI LÊN (`direction = +1`, `ΔY_glTF > +0,40 m`)**, còn **Thang cuốn trái (`CW_stair_left`, `26` bậc bên Rotunda) trượt ĐI XUỐNG (`direction = -1`, `ΔY_glTF < -0,40 m`)**, khép vòng `8,0 s` tuyệt đối `0,000 mm` | `test_08_two_escalators_run_opposite_up_and_down_Directions` ✅ |
| **2** | **Cơ cấu đỡ xử lý chắc chắn và ngầu hơn** | Gia cố toàn bộ hệ kết cấu chịu lực dưới các sàn & thang cuốn (`CW_scissor_trusses`): nâng cấp giàn cắt kéo thành **dầm hộp thép tôi xanh – thép súng tiết diện lớn (`0,84 × 0,44 m`) ốp nẹp gân đồng vàng & gối bản lề trống đồng `Ø 0,96 m`**; bổ sung **vành dầm vòng bát giác/vòng tròn kèm công-xôn chéo hướng tâm** dưới thềm Rotunda, Sân Cây Thần & hai thùy sàn mặt tiền (`LOBE_C`, `EXIT_C`); dựng khung cổng nghiêng đỡ bụng cả 2 thang cuốn; chế tạo **`4` Tháp Kích Trục Vít Thanh Dẫn Đôi (`Twin-Guide-Rod Screw-Jack Crossheads`)** gồm gối ổ chặn cổ đồng lắp khít đỉnh 4 trục vít nâng núi (xóa sạch khe hở `90 cm`), đai ốc chữ thập đồng đúc ôm giữa thân vít (`khe an toàn 16 cm -> 0 BVH overlap`) và đôi thanh trượt thép sáng hai bên | `CLOSEUP_mech_final_front_undercarriage.png`, `gear_wall_overlaps == []` ✅ |
| **3** | **Phần khoanh tròn dưới gốc cây làm thành một khối đặc quấn lấy thân (cây kim loại), bỏ hẳn mấy cái cọng rời** | Xóa sạch 100% các cọng rễ rời (`CW_tree_braided_roots` & `CW_tree_violet_veins`) và thu gọn triệt để mọi mấu rễ xòe rời dưới thấp của `CW_samos_sacred_tree` (`Vz < 4,15 m, r < 2,85 m`) vào trong lõi; đúc mới **1 Khối Bạnh Gốc Thân Bonsai Kim Loại Đặc Xoắn Liền Khối `2-manifold` (`CW_tree_solid_root_collar`, `2.978` đỉnh, `3.072` mặt, `open_edges = 0, non_manifold_edges = 0`)** có đường sinh chữ S loe đầm chắc trên mặt bồn nan hoa đồng (`r_foot = 2,26 m`) rồi thu eo `8` đại múi kim loại xoắn ôm mượt vào cổ thân trên, phủ PBR trụ liền mạch `CW_helical_tree_metal` (bạc sáng phay xước khảm vân tím thạch anh xoắn `0` răng cưa) | `CLOSEUP_mech_final_tree_solid_base.png`, `test_06` (`CW_tree_solid_root_collar` `2-manifold`, `0` cọng rời) ✅ |

### Ruling Bổ Sung (`v5 / final`)
- **M9 Ruling:** Tách chiều tuần hoàn `p_cyc = (dir_sgn * cycles * u + k / N) mod 1` với `dir_sgn = +1` cho `CW_stair_right` (đi lên Cây Thần) và `dir_sgn = -1` cho `CW_stair_left` (đi xuống Quảng trường / Rotunda) — theo chỉ đạo trực tiếp của anh để tạo dòng lưu thông hai chiều sống động đối xứng hai bên sườn núi — sai số khép vòng `0,000 mm`.
- **M10 Ruling:** Thay hệ thanh giằng mảnh bằng dầm hộp thép tôi xanh ốp gân đồng (`0,84 × 0,44 m`), trống khớp bản lề đồng `Ø 0,96 m`, dầm vòng công-xôn dưới mọi sàn tròn và `4` cụm đai ốc chữ thập đồng trượt trên thanh dẫn thép đôi + gối ổ chặn đỉnh cho 4 trục vít nâng núi (`khe hở ren >= 16 cm`) — triệt tiêu hoàn toàn cảm giác chân mảnh/hở cổ vít ở góc nhìn ngang mặt tiền trong khi giữ tuyệt đối `gear_wall_overlaps == []`.
- **M11 Ruling:** Xóa hoàn toàn `CW_tree_braided_roots` và `CW_tree_violet_veins`, thu gọn mấu rễ thấp của `e5r_tree.glb` vào lõi trục nghiêng `(cx_neck, cy_neck)` và đúc khối đặc `2-manifold` `CW_tree_solid_root_collar` (`96 × 30` lưới kín nước, `8` múi bạnh rễ xoắn chữ S đồng bộ tần số với vật liệu PBR trụ `CW_helical_tree_metal`) — biến phần gốc cây thành một khối thân kim loại bạc – vân tím đúc đặc liền lạc 100% đúng chất cây kim khí.

### Chốt Gói Chính Thức `v5 / final` (`job #1711`)
- `singularity-samos-olympus_mechanism.glb`: `12,61 MB` (`JPEG + Draco`, cấm chạy `KTX2`), `sha256 = 05f465f36dba71a0`, **`562.044` unique / `597.766` instanced tam giác `<= 900.000`**, `137` cụm, `11/11` khối kiến trúc đặc `2-manifold` (`open_edges = 0`), `gear_wall_overlaps == []`, `right_escalator_corridor_blockers == []`.
- Bản thật `v7b` nguyên vẹn 100% (`sha256 = 7c6bfb0e2f034fb4`, preview `sha256 = d46493f51de54611`, mọi job render kiểm tra `#1696..#1710` khóa `slug = null`), bộ test **`64 / 64` xanh 100%** (`21/21` Bản thật + `14/14` cơ khí E5 + `24/24` lõi + `5/5` toán bánh răng).
- Nghiệm thu trực tiếp trên `akunarch.exe`: `QA4_mech_final_{0,90,180,270}.png` (`890b286714e143c0`, `1745cda15999d149`, `eda73b12775bf4b3`, `262f0a47e9fcf493`), `QA4_mech_final_sheet.png` và `MOTION_idle_proof.png` (`changed_px = 14.582`, `max_delta = 214,00`).


---

## Tinh Chỉnh Trực Tiếp Lần 3 Theo Ảnh Anh Khoanh Đỏ Đế Đỡ & Mái Vòm Trơn (`v6 / final` — 2026-12-08, Antigravity)

Đối chiếu ảnh anh khoanh đỏ vùng chân giàn chống mặt tiền (`dfabc44b.jpg`) với ảnh Concept gốc:

| # | Điểm anh chỉ đạo | Xử lý triệt để (`v6 / final`) | Test / Số đo khóa lỗi |
|---|---|---|---|
| **1** | **Cơ cấu giàn chống mặt tiền bị lơ lửng trên mặt nước — phải có bệ đế đỡ như hình gốc** | Lùi mép sau bể biển trái về `y = 13,55 m` (`CW_samos_wave_L0..2` gom gọn 100% trong lòng bể) và nối mở rộng **Kè Đế Đỡ Bệ Máy Thép – Đồng Giật Bậc (`CW_chassis_body`, 4 khối đa giác lồi `2-manifold` có 2 tầng phào chỉ đồng mặt nước & cổ bệ)** vươn suốt tới `y = 13,94 m, x = -16,85..+14,68 m`; đặt nổi **đôi trục vít ngang đồng vàng `CW_lead_screw_horiz_0/1` (`y = 14,56 m, z = 2,70 m`)** kèm gối ổ đồng ngay dọc thềm trước giàn chống đúng 1:1 ảnh gốc, đồng thời bắt chặt dầm ray đế + bệ chân cột của toàn bộ giàn cắt kéo mặt tiền, công-xôn đài phun, trụ thềm thang phải, trụ thang cuốn & tháp bệ phải trực tiếp xuống mặt bệ `Z_DECK = 2,15 m` (`0,0 mm` lơ lửng) | `unsupported_support_bases == []`, `gear_wall_overlaps == []`, `CLOSEUP_mech_final_sea_pythagoras.png` ✅ |
| **2** | **Mái vòm vòng cột đôi Exedra làm trơn mượt giống hình gốc, bỏ các vạch chia ngang** | Xóa sạch 100% `39` thanh gân sườn chia vạch và `76` khối răng cưa rời; quét lại toàn bộ dầm cổ điển & **Mái Vòm Bạc Trơn Mượt Liền Khối (`144` phân đoạn cung C × `24` phân đoạn vòm elip, `smooth = True` 100% mặt vòm, tách pháp tuyến đáy ẩn để 0 lem bóng, gán UV cung cực `(u_arc, v_arch)` liền mạch 0 đường gãy)** kết hợp 2 cổng đầu hồi tam giác bạc phay thanh lịch | `exedra_roof_smooth_face_ratio = 1,0000 >= 0,95`, `exedra_roof_crown_rise_cm = 150 >= 75`, `ZOOM_mech_final_exedra_pythagoras_scissor_rotunda.png` ✅ |

### Ruling Bổ Sung (`v6 / final`)
- **M12 Ruling:** Tách `CW_chassis_body` thành `4` khối lăng trụ đa giác lồi tuyệt đối (`front_quay_poly [-16,85..14,68] × [13,94..18,18]`, `core_deck_poly`, `left_lug_poly`, `right_bed_poly`) viền 2 dải phào đồng ấm mặt nước & cổ bệ, đưa đôi trục vít ngang `CW_lead_screw_horiz_0/1` ra thềm trước `y = 14,56 m` và hạ toàn bộ dầm ray đế giàn cắt kéo / trụ đỡ chạm âm `-2 cm` vào mặt sàn `Z_DECK = 2,15 m` — xóa sạch 100% lỗi chân giàn lơ lửng trên biển mà không để `bmesh.ops.triangulate` bắc cầu qua vịnh thuyền Trireme — `unsupported_support_bases == []`, `ship_collisions == []`, `gear_wall_overlaps == []`.
- **M13 Ruling:** Xóa toàn bộ gân sườn chia vạch trên `CW_exedra_colonnade`, quét vòm elip trơn `144 × 24` mặt `smooth = True` kèm UV tọa độ cực liên tục `(u_arc, v_arch)` — tái hiện đúng mặt vòm bạc uốn cong trơn láng liền lạc của Concept gốc — `exedra_roof_smooth_face_ratio = 1,0`.
- **M14 Ruling (`v7 / job #1719`):** Xóa bức tượng `CW_statue_pronaos` trong tiền sảnh Đại Điện Đỉnh Núi Olympus — theo lệnh trực tiếp của anh để đồng bộ 1:1 với Bản thật (chỉ giữ 2 tượng ngoài ban công `CW_statue_S1`, `CW_statue_S2` và tượng đài phun `CW_statue_fountain`, giảm thêm `~30.000` tam giác) — khóa cứng bằng `assertNotIn("CW_statue_pronaos", self.names)` trong `test_05`.

### Chốt Gói Chính Thức `v7 / final` (`job #1719`)
- `singularity-samos-olympus_mechanism.glb`: `12,58 MB` (`JPEG + Draco`, cấm chạy `KTX2`), `sha256 = d27e099ab005a3e8`, **`538.770` unique / `574.492` instanced tam giác `<= 900.000`**, `137` cụm, `11/11` khối đặc `2-manifold`, `unsupported_support_bases == []`, `exedra_roof_smooth_face_ratio = 1,0`, `gear_wall_overlaps == []`, `0` tượng trong tiền sảnh Đại Điện.
- Bản thật `v7b` nguyên vẹn 100% (`sha256 = 7c6bfb0e2f034fb4`), bộ test **`64 / 64` xanh 100%**.
- Nghiệm thu trực tiếp trên `akunarch.exe`: `QA4_mech_final_{0,90,180,270}.png` (`b6205118bded25d0`, `43340e9f55921dc6`, `e93d36d7dafd3eb7`, `a7dae7aae2144e23`), `QA4_mech_final_sheet.png` và `MOTION_idle_proof.png` (`changed_px = 13.223`, `max_delta = 216,00`).
- **Anh đã chốt `OK` (`2026-12-08`):** Đã dọn sạch `390` tệp nháp (`E:\Akunarch\scratch\redo\e5_olympus_samos\` + ảnh nháp trung gian), giải phóng **`903,25 MB` (`0,882 GB`)**, bảo toàn 100% Bản thật (`sha256 = 7c6bfb0e2f034fb4`) & Bản cơ khí (`sha256 = d27e099ab005a3e8`), hậu kiểm **`64 / 64`** bài test xanh 100%.
