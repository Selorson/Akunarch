# E6 `singularity-dun-scaith` làm lại bản thật — Ledger (Claude, 2026-12-04)

Module mới `bin\scripts\monuments\singularity_dun_scaith_real_parts.py` + `assemble_singularity_dun_scaith.py` (viết lại; bản AGY cũ sao lưu `scratch\redo\e6_dun_scaith\assemble_singularity_dun_scaith.OLD.py`, test cũ `…\test_singularity_dun_scaith_real.OLD.py`). Module cũ `singularity_dun_scaith_parts.py` giữ nguyên cho bản cơ khí.
Test `tests\test_singularity_dun_scaith_real.py` (7): bộ phận, số đếm, ≤ 600k tam giác, khối kín, **không vật lơ lửng** (qa: đáy mỗi vật ≤ 0,9 m tới mặt vật khác — bài học Meru), trong sa bàn, 7 mốc hero ≤ 40 px.
Ruling R1: kiến trúc đặt trong khung cục bộ quay 24° (mặt trước nhìn camera như concept), đảo theo khung sa bàn — concept AI vẽ lâu đài xoay so với khay.

| Nháp | Việc | Số đo |
|---|---|---|
| d1 | dựng đủ hạng mục | 67,1k tam giác · 0 lơ lửng · mốc lệch 60–108 px (chóp, vòm cầu) |
| d2 | dời kiến trúc theo trục ngang ảnh (u) 1,5–8 m, hạ chóp | 7/7 · mốc ≤ 40 px |
| d3 | sửa vòng 1 (bảng dưới) | 7/7 |
| d4 | sửa vòng 2 | 7/7 · mốc lệch 3–31 px |
| d5 | sửa vòng 3 → chốt | 67,3k tam giác · 7/7 |

## Tự soi (vai anh khó tính)

| # | Vòng | Lỗi | Mức | Sửa |
|---|---|---|---|---|
| A1 | d2 | Mặt đảo trái là tường cột cao bằng nhau; đảo phải lộ "sàn tổ ong" phẳng | ❌ | cột lệch đỉnh/khe nối ngẫu nhiên, đỉnh nghiêng; đảo phải cao tới 14,6 m, hạ bậc thang theo khoảng cách tới mép |
| A2 | d2 | Vành đá vòm cầu vỡ vụn (khối rời xoay sai) | ❌ | dải bán nguyệt liền 0,85 m nổi 0,16 m |
| A3 | d2 | Đá xây xám phẳng, không thấy khối; bazan 1 màu | ❌ | tương phản 2,3, 3 sắc bazan nâu xám |
| A4 | d2 | Biển ít bọt; thạch nam tím đậm mảng to | ❌ | bọt rộng hơn, thạch nam lợt nhỏ |
| B1 | d3 | Cột phía biển cao hơn thang A, che mất thang | ❌ | trần cột phía biển = cao độ thang − 0,6 |
| B2 | d3 | Bọt lốm đốm ô vuông như giấy vụn | ❌ | chỉ dải bọt liền quanh chân đảo |
| B3 | d3 | Mặt trước đảo trái cắt phẳng ở mép khay | ❌ | mép trước/trái tự nhiên cách mép khay 0,4–0,6 m, 30 % cột gãy so le |
| B4 | d3 | 2 tháp cổng hơi cao | 🟡→✅ | hạ 1,4 m (mốc vẫn ≤ 21 px) |
| C1 | d4 | Trước thang A thành sàn cột phẳng | ❌ | trần cột hạ dần ra biển 1,1 m/m + lệch ngẫu nhiên |
| C2 | d4 | Khối đỡ thang B, chiếu nghỉ là mảng tường xây lớn | ❌ | khối đỡ chỉ sâu 3,2 m, cột bazan đỡ phần dưới |
| D1 | d5 | Lâu đài, cổng ít chi tiết hơn concept (tranh AI: đá rêu, cửa sổ, gờ chạm dày) | 🟡 | để lượt sau nếu anh muốn (thêm gờ, cửa sổ, rêu) |
| D2 | d5 | Biển phẳng, chưa có sóng nổi/bọt tung như concept | 🟡 | lượt sau |
| D3 | d5 | Mặt cắt trước cầu (mố trái 2 m) và mặt trước sân lễ đài còn mảng tường phẳng | 🟡 | chấp nhận (đúng kết cấu) |

Đủ 3 vòng sửa (d3 → d4 → d5) theo luật → dừng, báo anh. Không còn ❌.

## Chốt
- `gpu_enqueue {slug, assemble_glb}` job #410 → `projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.glb` (67,3k tam giác); test 7/7 trên chính file này. Dự án #1931 có sẵn trong app (tạo 15/11), cập nhật 2026-12-04 → lên đầu danh sách.
- `screenshots\CMP_final.png` (trên concept / dưới bản dựng), `OVL_final.png`, `QA4_final_{0,90,180,270}.png` (4 mã băm khác nhau) + `QA4_final_sheet.png` + `QA4_final_crops.png`.

## Bảng tự chấm cuối

| Hạng mục | Chấm |
|---|---|
| Bố cục 2 đảo + kênh + cầu vòm + pháo đài, 7 mốc hero ≤ 31 px | ✅ |
| Đảo cột bazan lục giác so le, cột cụt quanh chân | ✅ |
| Thang 2 đoạn men vách: bến → chiếu nghỉ → sân | ✅ |
| 7 chóp nón, 5 chậu lửa, 3 cờ, bệ thờ, thuyền buồm sọc | ✅ |
| Khối kín, không lơ lửng, trong sa bàn, 67k tam giác | ✅ |
| Độ chi tiết kiến trúc, đá rêu, sóng biển so concept | 🟡 (D1, D2) |

# v2 — anh chê "méo xẹo, không thẳng thớm, không giống hình gốc" (2026-12-04, cùng phiên)

Nguyên nhân: R1 xoay kiến trúc 24° so với khay để khớp góc hero → ngoài góc hero thấy méo; mép đảo vẽ xiên. **Huỷ R1.**
- Mọi khối thẳng trục khay (ROT = 0): đảo trái chữ nhật (mép phải x −17,5) + mố cầu cột bazan nhô thẳng; đảo phải chữ nhật bo góc trước-trái (chỗ thang vòng concept); kênh thẳng; cầu dọc trục x (y 1,0), vòm nhịp −11,2…0, đỉnh vòm 15,1.
- Vị trí lấy lại bằng chiếu ngược từng mốc concept lên mặt phẳng thẳng trục (`scratch\redo\e6_dun_scaith\meas2.py`): 2 tháp cổng, chóp giữa, 2 tháp tròn, mép trước sân lễ đài, vòm cầu, 2 đoạn thang. Mốc hero lệch 0–5 px (thuyền 22 px: dời tránh bến thang).
- Test mới `test_architecture_square_to_tray`: tỉ lệ cạnh ngang song song trục ≥ 0,9 (bản xoay 24° ≈ 0) — đạt 0,98–1,0.
- Job #414 vào app, 69,2k tam giác, test 8/8. QA4 chụp lại `QA4_final_*` (4 mã băm khác nhau), `CMP_final.png` (concept / hero / góc cao chính diện), `OVL_final.png`.
- 🟡 còn: mặt sau/phải bệ sân lễ đài và thượng thành là tường xây phẳng cao (cột phía sau thấp dần ra mép); kiến trúc ít chi tiết hơn tranh AI; biển phẳng.

# v3 — chi tiết lâu đài, sóng biển, đá tự nhiên có mảng bể (anh giao 2026-12-04)

| Mảng | Làm | Số đo |
|---|---|---|
| Đá | cột nứt ngang 1–2 mạch, các đốt lệch nhẹ; 35 % đỉnh cột mép vỡ lởm chởm; 10 MẢNG VÁCH BỂ (`CLIFF_BREAKS`, cột sụt 35–45 %, cỏ rủ trên mép); đá đổ góc cạnh nửa chìm dưới chân vách; đốt cột gãy nằm nghiêng dưới mảng bể; rêu trên đỉnh cột mép | 171 cột nứt · 121 đá đổ · 20 đốt gãy |
| Biển | mặt nước gợn: sóng lừng chéo + sóng dồn sát bờ (cao 0,26 m), mép cắt khay lượn sóng; bọt = mảng dẹt mép răng cưa bám mặt sóng + chùm tia bọt tung ở chân vách bể (bỏ cục tròn "trứng ốp" ở nháp x5); vệt bạc đầu; lằn nước sau thuyền | 247 cụm bọt · 68 vệt bạc đầu |
| Lâu đài | con-sơn (machicolation) dưới lan can tháp vuông + tháp tròn; gờ chỉ thân tháp; chân tháp cổng đá rêu; khe bắn tường sân lễ đài; cửa sổ vòm nhọn thượng thành; tháp nhọn trên 5 trụ ốp điện; gờ chỉ + gờ mái điện; lancet mặt +x; khối đỡ thang thấp + bến đá rêu | 166 con-sơn |

- Test thêm `test_natural_rock_sea_and_castle_detail`; tổng 9/9. Job #419 vào app, 99,9k tam giác, 0 lơ lửng, 0 lòi khay, thẳng trục 0,98–1,0.
- Ảnh: `QA4_final_*` (chụp lại, 4 mã băm khác nhau), `QA4_final_crops.png`, `DETAIL_closeup_final.png` (cận vách bể + bọt + cầu), `CMP_final.png`.
- 🟡 còn: vệt bạc đầu hơi sắc cạnh; mặt sau/phải bệ pháo đài vẫn tường xây phẳng cao.

# v4 — cổng nhỏ lại, cổng đi xuyên được, lâu đài cao hoành tráng (anh giao 2026-12-04; Ruling R2: được lệch concept)

| # | Lỗi anh bắt | Sửa | Test |
|---|---|---|---|
| G1 | Cổng thành to, lâu đài nhỏ | tháp cổng 6 → 4,6 m, cao 9–10 m trên mặt đảo (cũ 14 m), đối xứng quanh lối đi; khối cổng 22,4 m | `test_gate_passable_and_castle_dominant`: tháp cổng ≤ 10,5 m trên đảo |
| G2 | Cổng bịt kín 2 đầu, lỗ cổng quá nhỏ | khối cổng = mặt cắt chữ U đùn theo trục x → LỖ VÒM XUYÊN SUỐT 3,4 × 4,7 m, vành đá vòm 2 mặt, song chắn kéo lên; mặt cầu chạy xuyên cổng làm nền; đường lát 6 m vào đảo | qa `gate_passable`: 9 tia ngang qua lỗ cổng không vướng |
| G3 | Lâu đài thấp | thứ bậc chiều cao: tháp chính (donjon) r 3,4 cao 53 m > 4 tháp góc điện 40,5 m > tháp tròn vòng ngoài 32–38,5 m > tháp góc thượng thành mới 34,5 m > cổng 25–26 m; điện Gothic cao thêm 3 m, thêm tầng cửa sổ lancet | chóp chính cao hơn đỉnh cổng ≥ 20 m (đạt 26,6 m) |

- Mốc hero chỉ giữ vòm cầu + thuyền (R2). Test 10/10; job #423 vào app, 102,8k tam giác, 0 lơ lửng, thẳng trục.
- Ảnh: `GATE_closeup_final.png` (nhìn xuyên lỗ cổng từ đầu cầu), `CASTLE_closeup_final.png`, `QA4_final_*` chụp lại (4 mã băm khác nhau).

- 2026-12-04: **anh CHỐT bản thật E6.** Đã xoá vĩnh viễn bản cũ 69 MB: glb AGY 16/11 ở gốc dự án, `comfy\` (mảnh AGY thô), 2 file `.OLD.py` sao lưu. Giữ `parts\`, `clockwork\parts\` (bản cơ khí cũ dùng), `clockwork\*`.

# v5 — tinh chỉnh cục bộ 2 hạng mục địa chất & thảm thực vật Bắc Âu khớp ảnh gốc (anh giao 2026-12-05, Antigravity)

- **Bảo toàn nguyên vẹn 100%:** Lâu đài Gothic (`DS_keep_hall`, `DS_court_citadel`, `DS_round_tower_0..7`, `DS_cone_0..7`), sân lễ đài + giáo đỏ + cầu cổ ngữ xanh + 5 chậu lửa + 3 cờ, cầu vòm đá + cổng treo (`DS_bridge*`, `DS_drawbridge`), nhà cổng 2 tháp đảo trái (`DS_gate_*`), tuyến thang zíc-zắc (`DS_stairs`), thuyền Viking (`DS_longship`) và mặt biển (`DS_sea_water`, `DS_seabed`, `DS_surf`), cùng trọn bộ `singularity_dun_scaith_parts.py` của Bản cơ khí.
- **Ruling R3 (Thớ đá bazan đa giác Voronoi đa thang + lõi vách đá tự nhiên lùi sâu — `flat_top_columns = 0`):** Bỏ hẳn lưới tổ ong lục giác đều `HEX_R = 0,9 m`; thay bằng phân vùng Voronoi đa thang (`4..8` cạnh bất quy tắc, `radius_cv = 0,309`, `1.875` thớ đá trên 2 đảo & ghềnh cụt) có mặt đỉnh chẻ vát nghiêng địa chất `11°–28°` chia 2 mặt phẳng chéo và `839` thớ sứt bậc 2 tầng / nứt ngang thân (`2,4 cm` khe nứt bóng đổ để giữ `100%` `2-manifold`); đặt lõi địa hình đặc `DS_cliff_core_{left,right}` lùi sâu `2,35 m` vào lòng đảo để khóa kín khe tối mà không tạo tường phẳng che khuất thớ bazan.
- **Ruling R4 (Khối đá đen gãy góc đa diện Wulff ở mũi chân dốc phải & mảnh đá bể sát mép sóng):** Dùng phép cắt nửa không gian đa diện phẳng (`Wulff polyhedron`, `10–14` mặt chẻ sắc cạnh, `open_edges = 0`) đúc **`23` khối đá đen huyền ướt sóng lớn (`max_span = 7,68 m`, `DS_black_crags_right`)** ôm sát mũi chân dốc phải ngay dưới tường thang đoạn A (`stair_clear = true`), `8` mảng vách đá đen ốp chân đảo trái, cùng **`209` mảnh đá bể gãy góc đa diện sát mép sóng + `19` khối đá sập (`DS_rubble`)**.
- **Ruling R5 (Đảo trái nhấp nhô + gờ đất đá vàng nâu phong hóa + cỏ hoang Bắc Âu loang lổ + hoa thạch nam tím trầm):** Bỏ khung chữ nhật phẳng `LGRASS`; đúc mỏm đồi `2-manifold` nhấp nhô (`interior_undulation = 0,819 m`, `rim_drop = 2,188 m`) có **`1.099` mặt gờ đất đá vàng nâu phong hóa sát mép vực** chuyển mượt xuống đá bazan, phủ `5` vùng vật liệu PBR chuẩn thang sáng `patina` (`xanh rêu trầm` · `vàng úa` · `loang lổ rêu–cỏ–đá` · `gờ vàng nâu` · `lối mòn đất đá`) kết hợp **`1.395` bụi cỏ hoang 3D nghiêng gió (`DS_wild_grass`)** và **`360` bụi hoa thạch nam tím trầm 3D (`DS_heather`, `heather_floating = 0`)** xếp theo đúng 3 dải tự nhiên của `concept_house_e6_dun_scaith_real_hero.jpg`.
- **Tự soi 3 vòng `1:1` (`v5c → v5d → v5e`) & đóng gói chính thức:**
  + Vòng 1 (`v5c`): phát hiện sắc cỏ/thạch nam sụp tối do chưa chuẩn hóa `patina ~ 1,0`, lõi vách nhô che thớ bazan sườn thang và đỉnh bazan nhọn chóp → sửa sạch ở `v5d`.
  + Vòng 2 (`v5d`): gờ vàng nâu hơi dày đều quanh đảo và dải thạch nam che mũi cỏ trước → làm mỏng gờ phong hóa chuyển tiếp đá xám–rêu, hạ trầm sắc tím mận khói, mở khoảng cỏ hoang loang lổ ở mũi đảo trái và nâng thớ bazan đỡ khít đáy móng thang A ở `v5e`.
  + Đóng gói qua `GpuJobQueue`: `job #1104` (`assemble_glb`) + `#1105` (`render_preview_card`) → `projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.glb` (**`208,8k` tam giác**, `17,98 MB` JPEG+Draco, thư mục nướng tạm đặt ngay dưới `OUT_GLB.parent` bảo toàn 100% texture PBR).
  + Kiểm định xanh 100%: Bản thật `12/12` + đặc tả Cơ khí `6/6` + `.glb` Cơ khí `6/6` · `20/20` khối `non_manifold_edges = 0` · chụp mới [`CMP_final.png`](screenshots/CMP_final.png), [`CMP_1to1_left_island_final.png`](screenshots/CMP_1to1_left_island_final.png), [`CMP_1to1_right_cliff_toe_final.png`](screenshots/CMP_1to1_right_cliff_toe_final.png) & `QA4_final_{0,90,180,270}.png` trên `akunarch.exe` (tắt `⊞ Thước`, 4 SHA-256 khác nhau: `a975490d0391a229`, `897073a0a64d7ddd`, `9a424ce7b886afd9`, `20ee8ea89ebf03e1`).

# v6 — gỡ sạch 5 cây đèn chậu lửa & cục đá màu chàm cạnh ngọn thương đỏ (anh dặn 2026-12-05, Antigravity)

- **Ruling R6 (`no_braziers_or_indigo_orb == True`):** Xóa hoàn toàn 5 vật thể `DS_brazier_0..4` cùng khối cầu màu chàm (`orb`) cạnh ngọn thương đỏ trên `DS_altar`, chỉ giữ bệ thờ đá đen nhiều bậc cắm độc tôn ngọn thương đỏ `Gáe Bulg` giữa sân lễ đài; khóa cứng bằng bài test tự động `test_required_parts_present`.
- Đóng gói chính thức `job #1112` → `projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.glb` (**`207.878` tam giác**, `17,93 MB` JPEG+Draco) · test Bản thật `12/12` + Cơ khí `6/6` + `6/6` xanh 100% · cập nhật bộ ảnh `CMP_final.png`, `CLOSEUP_final_*.png` & `QA4_final_{0,90,180,270}.png` trên `akunarch.exe` (tắt `⊞ Thước`, 4 SHA-256 mới: `10f4e9860ed26f9b`, `12b28ddc4a0b6e78`, `dc56ee21f432f449`, `88c6c772258658cc`).

# v7b — chuẩn hóa Cầu Rút Quân Sự & Khe Vực Cắt Cầu theo logic công sự Trung cổ thật 100% (anh giao 2026-12-05, Antigravity)

- **Ruling R7 (`drawbridge_qa` 4 điều kiện cơ học xanh 100%):**
  1. Xẻ đứt nhịp cầu đá `DS_bridge` tại Trụ Mố Đá Độc Lập `x = 1,30 m` (có gờ hạ bậc `z = 16,58 m` đỡ phẳng mũi ván cầu và 2 trụ khóa đầu lan can), mở **Khe Vực Phòng Thủ Thật rộng `3,70 m` (`x = 1,30 → 5,00 m`)** xuyên thẳng xuống vách ghềnh đá bazan sâu `> 10 m` bên dưới (`chasm_open == True`), kèm mố đá pháo đài đúc liền mạch xuống đáy khay (`Z_BOT + 0,05`) và 4 bậc thềm đá hạ cốt êm từ mặt cầu `16,80 m` xuống sân `16,00 m`.
  2. Dời Khung Giá Treo Gỗ Sồi Đai Sắt Chữ Π (`gu = 4,84 m`, lợp mái đá phiến che mộng, có thanh chống chéo chịu lực vào má thềm sân) về **đúng mép tường Sân Lễ Đài phía giữ thành** (`gallows_fortress_side == True`).
  3. Sàn cầu gỗ sồi ghép `14` tấm ván ngang đai sắt + `4` dầm dọc chịu uốn dưới gầm + `2` gờ chắn bánh xe (`rộng 2,84 m`, lọt lòng thông thủy `2,98 m × 5,8 m` của khung cổng — `headroom_clear == True`), gắn **2 ổ bản lề trục sắt** ở mép pháo đài (`x = 4,74 m`) vươn gác qua vực sang mố đá ngoài (`leaf_spans_chasm == True`).
  4. Lắp **trục thép đồng bộ ngang + 2 bánh ròng rọc sắt rãnh chữ V** trên đỉnh khung, **2 tuyến dây xích mắt xích sắt 3D** móc từ mũi ngoài sàn cầu (`x = 1,38 m`) kéo chéo lên ròng rọc rồi thả xuống cuốn `5` vòng quanh **2 cụm Trống Tời Gỗ Mở Má + Bánh Cóc Răng Cưa Hãm Chiều + Tay Quay Chữ Thập 4 Chấu** đặt hai bên hông trong Sân Lễ Đài.
- Đóng gói chính thức `job #1130` → `projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.glb` (**`211.476` tam giác**, `17,96 MB` JPEG+Draco) · test Bản thật `13/13` + Cơ khí `6/6` + `6/6` (`25/25` bài test xanh 100%) · lưu ảnh cận cảnh [`CLOSEUP_final_drawbridge_top.png`](screenshots/CLOSEUP_final_drawbridge_top.png), [`CLOSEUP_final_drawbridge_side.png`](screenshots/CLOSEUP_final_drawbridge_side.png) & chụp mới `QA4_final_{0,90,180,270}.png` trên `akunarch.exe` (tắt `⊞ Thước`, 4 SHA-256 mới: `d818c89f50a5d791`, `e302fe3f56cce492`, `b682e197104de67c`, `d3e21dc5cc9f2abf`).

# v8b — thiết kế lại Hai Trụ Cầu Đá Kênh Biển & Tháp Cầu Rút Đối Trọng 4 Trụ Giằng Chữ X theo đúng vị trí anh khoanh đỏ (2026-12-05, Antigravity)

- **Ruling R8 (`Twin-Pier Sea-Strait Counterweight Bascule Tower`):**
  1. Trả lại đoạn đường đá bên phải nối liền mạch vào Sân Lễ Đài (`x = -2,0 → +5,0 m` kèm 4 bậc thềm đá hạ cốt êm); mở toang **nhịp kênh biển rộng `7,00 m` (`x = -9,00 → -2,00 m`)** xuyên thẳng từ cao độ mặt cầu `16,8 m` xuống mặt biển bão & thuyền Viking giữa **Trụ Cầu Đá Trái (`x = -9,00 m`, có vòm nách đá nối đảo trái & 2 trụ đá đón mũi cầu)** và **Trụ Cầu Đá Phải (`x = -2,00 m`, mở rộng bệ pháo đài hai bên)**.
  2. Trên Trụ Cầu Phải dựng **Tháp Giàn Gỗ Sồi Đại 4 Trụ Kiên Cố** (chân mộng chôn âm `1,55 m` vào bệ đá, vát cạnh bọc đai sắt rèn, `3` tầng giằng chéo chữ X cứng vững, vòm gỗ dưới xà cao `> 5,4 m` và mái dốc chữ A lợp đá phiến xám đen có đòn nóc + kim thu sắt).
  3. Lắp **Cặp Cần Vọt Đối Trọng Đá Đai Sắt (`Overhead Bascule Sweeps`, giằng chữ X trên không + thanh giằng thép chịu kéo)** quay quanh trục cối sắt đỉnh tháp: đầu cần vươn `6,9 m` ra trên kênh biển thả **2 dây xích nâng mắt xích 3D** (+ 2 xích chéo trợ lực giữa nhịp) giữ **Sàn Cầu Gỗ Giàn Đỡ Kiên Cố dài `7,44 m`** (`24` tấm ván sồi ngang + hệ giàn dầm chống xiên hình thang dưới gầm + lan can gỗ bọc sắt hai bên thành cầu) gác sang Trụ Cầu Trái; đuôi cần treo **2 Khối Đá Đối Trọng Bọc Đai Sắt** nối xích xuống **2 Cụm Tời Bánh Răng Tay Quay** sau chân tháp.
- Đóng gói chính thức `job #1148` → `projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.glb` (**`214.718` tam giác**, `18,23 MB` JPEG+Draco) · test Bản thật `13/13` + Cơ khí `6/6` + `6/6` (`25/25` xanh 100%) · cập nhật [`CLOSEUP_final_drawbridge_top.png`](screenshots/CLOSEUP_final_drawbridge_top.png), [`CLOSEUP_final_drawbridge_side.png`](screenshots/CLOSEUP_final_drawbridge_side.png), [`CMP_final.png`](screenshots/CMP_final.png) & `QA4_final_{0,90,180,270}.png` trên `akunarch.exe` (tắt `⊞ Thước`, 4 SHA-256 mới: `6ec0bcfc7cc59d28`, `94689266e2ad3126`, `bb2039ec3ce5d7f6`, `6f6d79b3d97d20c9`).

# Chốt duyệt & Dọn dẹp sau nghiệm thu (2026-12-05, Antigravity)

- `2026-12-05`: anh nhắn **`ok`** duyệt chốt bản `v8b` (`job #1148`, `214.718` tam giác, `18,23 MB` JPEG+Draco).
- Đã dọn sạch **`155` tệp nháp, bản cũ & bản sao trùng SHA-256**, giải phóng **`302,53 MB` (`0,295 GB`)** dung lượng vật lý thực tế (gồm toàn bộ thư mục nháp `E:\Akunarch\scratch\redo\e6_dun_scaith\`, `3` tệp `.glb` trùng 100% SHA-256 tại `projects\singularity-dun-scaith\parts\e6_*.glb` vốn đã nằm sẵn ở `clockwork\parts\`, và `5` ảnh chụp cũ trước `v5`).
- Bảo toàn tuyệt đối 100%: `projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.glb`, `singularity-dun-scaith_mechanism.glb`, `clockwork\parts\e6_*.glb`, mã nguồn & trọn bộ `12` ảnh nghiệm thu `v8b` (`QA4_final`, `CMP_final`, `CLOSEUP_final_*`).
- Hậu kiểm sau dọn dẹp: `test_singularity_dun_scaith_real.py` **`13/13` OK** · `test_singularity_dun_scaith_mechanism.py` **`6/6` OK** · `test_singularity_dun_scaith_mechanism_glb.py` **`6/6` OK** (`25/25` xanh 100%). Chưa chạy `KTX2`, chưa đẩy `Selorson`, chưa `git commit` theo đúng luật.

---

# Chế độ C — Dựng mới Bản Cơ Khí Chuyển Động `horological_idle` (`v1 → v2 → final`, 2026-12-08, Antigravity)

- **Phạm vi & Cam kết bảo toàn Bản thật `v8b`:** Triển khai `/lam-lai-cong-trinh e6_dun_scaith` theo chuẩn `SKILL.md` & `KINH_NGHIEM.md §18`, bám sát ảnh Concept khóa [`concept_house_e6_dun_scaith_clockwork_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_e6_dun_scaith_clockwork_hero.jpg) (`1376 × 768`) đồng thời kế thừa trọn tinh hoa Bản thật `v8b`. Toàn bộ job render phụ (`#1603..#1606`, `#1624..#1627`, `#1632..#1635`) khóa cứng `slug = null`, bảo toàn `100%` `singularity-dun-scaith.glb` (`SHA-256 = ebb637d6da13e8aa...`), `singularity-dun-scaith_preview_1080p.png` và `project.akun.json`.
- **Khớp camera phối cảnh riêng (`camfit_mech.py`):** Đo lưới tọa độ `50 px / 100 px` trên ảnh Concept cơ khí `1376 × 768` và giải phối cảnh 14 mốc cứng đạt **`Unweighted RMS = 3,99 px <= 6,0 px`** (`az = -64,98°, el = +20,89°, D = 462,50 m, lens = 155,03 mm`), lưu vào `singularity-dun-scaith_mechanism.camera.json`.
- **Các Ruling Kỹ Thuật & Cơ Khí Hóa (`Ruling M1..M5`):**
  + **Ruling M1 (Trục thẳng khay `ROT = 0` + Phân cấp chiều cao thu trọn `8` chóp mũi khoan trong khung Hero `1376 × 768`):** Kế thừa `ROT = 0` từ Bản thật `v2..v8b` để 4 góc xoay `0°/90°/180°/270°` vuông vức tuyệt đối không méo xiên; đặt đỉnh mũi khoan Đại Tháp Donjon ở `z = 38,20 m` (phân cấp rõ trên sống mái Điện Chính `26,85 m`, vành bánh răng eo Donjon `27,45 m`, `4` tháp góc `28,65..28,85 m`, vành gờ mái Donjon `30,55 m` và Nhà cổng trái `25,0..25,8 m`) giúp thu trọn 100% mũi chóp Donjon tại `(1008, 12)` trong khung Hero và đạt `gear_wall_overlaps == []`.
  + **Ruling M2 (Kế thừa Hai Trụ Cầu Kênh Biển `7,00 m` + Tháp Cầu Rút Đối Trọng 4 Trụ Giằng Chữ X & Tời Bánh Cóc Đôi):** Giữ nguyên kênh biển hở `7,00 m` (`x = -9,00 → -2,00 m`) của `v8b`, cơ khí hóa Tháp Cầu Rút bằng thép xanh – đồng thau tán đinh, lắp dàn bánh răng tời `g_bridge_winch_0..5` truyền động đồng bộ cho **Cần Vọt Đối Trọng (`CW_bascule_sweep`, `±3,5°`)** và **Sàn Cầu Rút Giàn Đỡ (`CW_drawbridge_leaf`, `±4,2°`)**, kèm cụm trống tời đôi 2 bánh cóc lớn trên nóc Nhà cổng trái (`CW_gatehouse`).
  + **Ruling M3 (Sân Lễ Đài Thoáng Sạch Độc Tôn Thương Đỏ `Gáe Bulg` — Khóa `Ruling R6` & Chống Spoil):** Sân lễ đài lát đá phiến kim khí khảm 2 vành bánh răng đồng âm sàn quay ngược chiều (`g_courtyard_ring_outer/inner`), chính tâm đặt bệ thờ bát giác giật cấp bọc viền đồng cắm độc tôn ngọn thương đỏ thẫm `Gáe Bulg` có ngạnh gai (`clean_altar_only_gae_bulg == True`: `0` đèn chậu lửa, `0` rắn/xoáy tím, `0` cầu chàm, `4` bảng đồng trơn `0` chữ).
  + **Ruling M4 (Chóp Mũi Khoan Thép–Đồng Xoắn Đỉnh Đỉnh `ang_vert = ang_local + twist` & Vành Bánh Răng Hành Tinh Nổi `>= +0,28 m`):** Đúc `10` chóp mũi khoan xoắn 4 rãnh `2-manifold` (`8` tháp pháo đài Gothic + `2` tháp cổng trái) bằng công thức xoắn liên tục theo đỉnh (`0` bậc răng cưa cầu thang), đặt quay ngược chiều trực tiếp với **`9` vành bánh răng hành tinh đồng vàng** nhô `+0,28..+0,35 m` ra ngoài bóng gờ mái; riêng `RT5` & `RT6` mở cửa cắt vòm `110°` (giữ tường giáp chữ C `250°` đỡ chóp vững chãi) để lộ chuỗi bánh răng đồng bên trong lòng tháp.
  + **Ruling M5 (14 Dải Sóng Bão Đồng–Thép–Bạc + Chiến Thuyền Viking Chèo Mái + 20 Trụ Bazan Pít-tông Thanh Răng):** Phủ kín vịnh biển và luồng kênh quanh trụ cầu tới `x = +31,6 m` bằng `14` dải sóng bão uốn gân kim khí (`CW_storm_wave_0..13`) trượt – nhấp nhô lệch pha trên `13` bánh răng cam biển, đỡ chiến thuyền Viking bọc giáp đồng (`CW_longship` nhấp nhô `±0,24 m`, chòng chành `±2,8°` + đôi dàn mái chèo `CW_longship_oars_port/starboard` quạt nhịp `±12°`), kết hợp `20` trụ bazan cơ khí gắn thanh răng đồng (`CW_piston_basalt_0..19`) nhấp nhô thẳng đứng `0,000 mm` sai số nối vòng (`idle = 8,0 s @ 24 fps`).
- **Tự soi 3 vòng (`v1 → v2 → final`) trên đủ 3 tầm nhìn (`Hero` + `OVERHEAD 90°` + `CLOSEUP`):**
  + `v1`: Phát hiện dải sóng còn thưa để lộ sàn vịnh, rãnh mũi khoan bị bậc thang, cột bazan sườn giữa che bánh răng hầm sân lễ đài, normal đá làm nhám bề mặt thép, sàn đảo trái chia ô vuông và tháp cắt `RT5/RT6` trống 360°.
  + `v2`: Mở rộng bản sóng điêu khắc, chuyển mũi khoan sang xoắn đỉnh liên tục mượt bóng, hạ bazan sườn giữa khoe trọn `7` đại bánh răng hầm vòm dưới sân lễ đài, đổi toàn bộ kim loại sang `metal_plate_02` sắc nét, bọc giáp đa giác khóa mộng trên đảo trái và dựng tường giáp chữ C `250°` cho `RT5/RT6`.
  + `final`: Bổ sung `CW_storm_wave_12..13` + `g_sea_cam_8` lấp kín sóng bão quanh chân Trụ Cầu Trái ra sát mép phải, thu gọn đầu trụ bazan lõi dưới lớp giáp đa giác đảo trái (`OVERHEAD 90°` sạch đẹp 100%), thêm gân sườn Gothic & ngọc hồng ngọc vòm hầm và làm nổi rõ mũi thương gai đỏ `Gáe Bulg`.
- **Đóng gói chính thức & Nghiệm thu sân khấu WebGL `akunarch.exe`:**
  + `job #1637` (`mode: 'assemble_mechanism_glb'`) → `projects\singularity-dun-scaith\clockwork\singularity-dun-scaith_mechanism.glb` (**`332.064` tam giác `<= 900k`**, `116` cụm trên sân khấu, **`6,13 MB` JPEG+Draco**, `SHA-256 = 525ec9ea1767c656...`, **`63` bánh răng `2-manifold`**, **`117` node chuyển động mượt `8,0 s` `0,000° / 0,000 mm` giật**, `15/15` khối đặc `2-manifold`, `gear_wall_overlaps == []`, `dynamic_bob_overlaps == []`).
  + Bảo toàn 100% Bản thật `v8b`: `singularity-dun-scaith.glb` giữ nguyên `SHA-256 = ebb637d6da13e8aa...`.
  + Kiểm thử tự động **`54/54` xanh `100%`**: Bản thật `13/13` + Cơ khí E6 `7/7` (`spec`) + `8/8` (`GLB/QA`) + Lõi cơ khí `21/21` + Toán bánh răng `5/5`.
  + Nghiệm thu trực tiếp trên `akunarch.exe` (`variant: 'mechanism'`, tắt `⊞ Thước`, đóng ngăn kéo `.glb`): [`CMP_mech_final.png`](screenshots/CMP_mech_final.png), [`OVL_mech_final.png`](screenshots/OVL_mech_final.png), [`OVERHEAD_mech_final.png`](screenshots/OVERHEAD_mech_final.png), [`CLOSEUP_mech_final_gothic_keep_courtyard.png`](screenshots/CLOSEUP_mech_final_gothic_keep_courtyard.png), [`CLOSEUP_mech_final_drawbridge_waves_longship.png`](screenshots/CLOSEUP_mech_final_drawbridge_waves_longship.png), [`QA4_mech_final_sheet.png`](screenshots/QA4_mech_final_sheet.png) (`4` mã SHA-256 khác nhau: `cf2a3bcdd2175f76`, `cddf74400f74e306`, `1d39a762c171527d`, `453ea65e124f8c78`) và [`MOTION_idle_proof.png`](screenshots/MOTION_idle_proof.png) (`t = 0,0 / 1,8 / 4,0 s`, `3` mã SHA-256 khác nhau: `50db9dad861d316a`, `3afe8a1cfec002ab`, `a260eac6b209fe2c`, **`changed_px = 21.936`**, `max_delta = 197,00`).
  + Giữ nguyên nháp `scratch\redo\e6_dun_scaith\` và chưa chạy `KTX2` theo đúng quy định chờ anh duyệt `OK`.

---

# Chế độ C (Nâng cấp theo ảnh anh khoanh đỏ Khu 1 & Khu 2) — Lâu Đài Gothic Hoành Tráng `53,0 m` Chuẩn Bản Thật `v8b`, Trụ Lục Lăng Khổng Lồ Tổ Ong Khít Cạnh (`Ø ~4,33 m`) & Hệ Bánh Răng 3 Cấp + Ròng Rọc Pa-lăng Nâng Hạ Cầu Rút `+26,0°` (`u1 → u2 → final`, 2026-12-08, Antigravity)

- **Yêu cầu trực tiếp từ anh (kèm ảnh khoanh vùng `1` & `2`):**
  1. Dựng Lâu đài Gothic cao vút, uy nghi đúng thứ bậc chiều cao Bản thật `v8b` (`Donjon 53,0 m`, vượt Nhà cổng trái `>= 25,0 m`).
  2. Thiết kế lại **Khu vực 1 (Đảo trái & Nhà cổng)** bám đúng bản gốc Concept cơ khí (bỏ sân băng chữ nhật phẳng & bỏ 2 mũi khoan nón vàng trên tháp cổng vuông).
  3. Thiết kế lại **Khu vực 2 (Vách đảo phải & Tuyến cầu thang)** với ít trụ lục lăng hơn nhưng **to hơn, khít tổ ong hơn và ngầu hơn**, đi kèm tuyến cầu thang cong ôm sườn như Concept gốc.
  4. Nâng cấp **hệ thống bánh răng & ròng rọc cầu rút** ăn khớp vòng chia thật và kéo nâng hạ sàn cầu rút lên cao đẹp mắt trong chu kỳ `idle`.
- **Các Ruling Kỹ Thuật Nâng Cấp (`Ruling M6..M9`, khóa cứng bằng `15/15` test TDD E6):**
  + **Ruling M6 (Phân cấp chiều cao Lâu Đài Gothic Hoành Tráng `53,0 m` kế thừa 1:1 Bản thật `v8b`):** Nâng Đại Tháp Donjon từ `38,2 m` lên **`z = 53,00 m`** (`4` tháp góc `41,8..42,0 m`, `3` tháp tròn vòng ngoài `32,6..38,5 m`, Điện Chính Gothic `31,5 → 35,1 m` có cổng vòm nhọn đại giáo đường gắn bản lề đồng, bánh răng hoa hồng mặt tiền, cửa lancet vòm nhọn và **`2` tầng vòm bay trợ lực `flying buttresses` gân đồng**), vượt đỉnh Nhà cổng trái (`26,75 m`) tới **`+26,25 m >= 25,0 m`**; chỉ giữ đúng **`8` chóp mũi khoan xoắn 4 rãnh** trên `8` tháp tròn pháo đài (`CW_gate_auger_*` = `0`). Căn lại cự ly ống kính Hero (`D = 515 m, target_z = 16,6 m`) thu trọn từ đáy hộp bệ tới đỉnh `53,0 m` trong khung `2K`.
  + **Ruling M7 (Khu vực 1 — Tổ hợp Trụ Lục Lăng Khổng Lồ Tổ Ong Giật Cấp & Nhà Cổng Tháp Vuông Đầu Bằng Đúng Concept Gốc):** Xóa hẳn mặt boong chữ nhật phẳng và `2` mũi khoan trên tháp cổng; kiến tạo Khu vực 1 từ các **Đại Trụ Lục Lăng Tổ Ong Khít Cạnh (`R_cell = 2,24 m`, `r_static = 2,165 m`, `Ø 4,33 m`)** giật cấp cao dần kèm mũi ghềnh bậc thang phía đông sau Trụ Cầu Trái, ôm gọn **Nhà Cổng 2 Tháp Vuông Đầu Bằng Có Lỗ Châu Mai, Con-sơn, Lưới Sắt Portcullis, Cờ Phướn Dọc** và **Cụm Tời Xích `2` Bánh Răng Ăn Khớp Vòng Chia** áp sát chân tháp cổng Nam.
  + **Ruling M8 (Khu vực 2 — Lưới Tổ Ong Toán Học `75` Đại Trụ Lục Lăng Tĩnh + `12` Đại Pít-tông Lục Lăng Thanh Răng & Cầu Thang Cạn Uốn Cong 2 Tầng):** Thay rừng cột nhỏ `r ≈ 0,9 m` và cầu thang ván thẳng bằng **`75` đại trụ lục lăng tĩnh (`r = 2,165 m`, `Ø 4,33 m`)** đan khít với **`12` đại trụ pít-tông lục lăng nhấp nhô đúng tâm ô tổ ong (`r = 1,96..1,98 m`, `Ø ~3,96 m`, hành trình thẳng đứng `1,16..1,28 m`, khe hở đồng đều `18,5 cm`, `0` lỗ thủng mặt bằng, mặt đỉnh thép phay/thép xanh đồng bộ `0` chấm cam)** gắn đai cổ đồng & rãnh thanh răng đứng, ôm trọn **Cầu Thang Cạn Cơ Khí Uốn Cong 2 Tầng (`CW_zigzag_stairs`)** đi từ Cổng Vòm Bến Thuyền qua chiếu nghỉ lục giác lên Sân Lễ Đài và đóng khung `6` đại bánh răng hầm vòm ăn khớp vòng chia dưới gầm sân.
  + **Ruling M9 (Truyền Động Bánh Răng 3 Cấp `36T : 24T : 18T` + `4` Ròng Rọc Rãnh Cáp & Pa-lăng `4` Nhánh `0,000°` Nâng Hạ Cầu Rút `+26,0°`):** Thiết lập **`25` cặp bánh răng liên tục ăn khớp vòng chia (`|D - r_p1 - r_p2| <= 30 mm`, `z1·t1 + z2·t2 == 0`)** cùng **Hộp Số Tháp Cầu Rút `3` Cấp hai bên sườn (`CW_bascule_bull 36T ↔ CW_bascule_idler 24T ↔ CW_bascule_pinion 18T` + trống tời cáp `CW_draw_winch_drum_L/R`)** truyền qua **`4` Puli Ròng Rọc Đồng Xẻ Rãnh (`CW_pulley_crown_L/R` đỉnh tháp & `CW_pulley_boom_L/R` đầu cần vọt)** và **Cụm Pa-lăng Cáp Đứng `4` Nhánh (`CW_hoist_tackle`)**. Nhờ cơ cấu hình bình hành `4` khâu chính xác (`BASCULE_PIV_X == BASCULE_HINGE_X = -2,08 m`, tay đòn trước `-6,12 m`), `CW_hoist_tackle` luôn giữ phương thẳng đứng trọng trường **`0,000°`** suốt hành trình nâng **Sàn Cầu Rút (`CW_drawbridge_leaf`)** và **Cần Vọt Đối Trọng (`CW_bascule_beams`)** lên góc **`+26,0°`** (`ΔZ_mũi_cáp = +2.683 mm`, mũi cầu nâng cao `~3,0 m` mở thông luồng kênh biển `7,00 m`, nối vòng `0,000° / 0,000 mm`).
- **Tự soi 3 vòng (`u1 → u2 → final`, mọi job render phụ `#1677..#1693` khóa `slug = null`):**
  + `u1`: Đạt chiều cao lâu đài `53,0 m` & cầu rút nâng `+26,0°`; tự soi `OVERHEAD 90°` thấy khe hở rời rạc giữa các trụ lục lăng đặt lệch lưới, mặt trụ pít-tông lốm đốm nắp đồng cam, đầu hồi che vòm cửa Điện Chính và cáp tời chưa nối lên puli đỉnh.
  + `u2`: Chuyển toàn bộ trụ tĩnh & `12` đại pít-tông Khu 1 + Khu 2 về đúng tâm lưới tổ ong toán học (`dx = √3·R = 3,880 m, dy = 1,5·R = 3,360 m`), mở thông cổng vòm nhọn đại giáo đường và căng cáp kéo từ trống tời lên `CW_pulley_crown_L/R`.
  + `final`: Đồng bộ mặt đỉnh `12` đại pít-tông sang thép tôi xanh / thép phay tối (`OVERHEAD 90°` liền khối kim khí cực ngầu), kéo dài `CW_storm_wave_10` + bổ sung `CW_storm_wave_13` phủ kín mặt kênh sau Trụ Cầu Trái, nâng bậc trụ lục lăng trung tầng Khu 2 đón nắng và gắn bản lề đồng cho cửa gỗ sồi Điện Chính.
- **Đóng gói chính thức (`job #1694`) & Nghiệm thu trực tiếp trên `akunarch.exe`:**
  + `job #1694` (`VRAM peak 1.996 MB`) → [`singularity-dun-scaith_mechanism.glb`](file:///E:/Akunarch/projects/singularity-dun-scaith/clockwork/singularity-dun-scaith_mechanism.glb) (**`343.998` tam giác `<= 900k`**, `115` cụm trên sân khấu, **`6,16 MB` JPEG+Draco**, `SHA-256 = 955b1caff4e77b566bd10865a1474f317ddd3cb5dab8f0c116bdf7498db2ac99`, **`67` bánh răng quay liên tục + `6` bánh răng hộp số cầu rút 3 cấp + `4` puli ròng rọc rãnh cáp `2-manifold`**, **`116` node glTF chuyển động mượt `8,0 s @ 24 fps` `0,000° / 0,000 mm` giật**, `gear_wall_overlaps == []`, `dynamic_bob_overlaps == []`).
  + Bảo toàn tuyệt đối `100%` Bản thật `v8b`: [`singularity-dun-scaith.glb`](file:///E:/Akunarch/projects/singularity-dun-scaith/clockwork/singularity-dun-scaith.glb) giữ nguyên `SHA-256 = ebb637d6da13e8aaf0ead82f91e9c086172425c162c616efd1d6853af00522e3`.
  + Kiểm thử tự động **`54/54` xanh `100%`**: Bản thật `13/13` + Cơ khí E6 `7/7` (`spec`) + `8/8` (`GLB/QA`) + Lõi cơ khí `21/21` + Toán bánh răng `5/5`.
  + Nghiệm thu trực tiếp trên `akunarch.exe` (`variant: 'mechanism'`, tắt `⊞ Thước`, đóng ngăn kéo `.glb`): [`CMP_mech_final.png`](screenshots/CMP_mech_final.png), [`OVL_mech_final.png`](screenshots/OVL_mech_final.png), [`OVERHEAD_mech_final.png`](screenshots/OVERHEAD_mech_final.png), [`CLOSEUP_mech_final_gothic_keep_courtyard.png`](screenshots/CLOSEUP_mech_final_gothic_keep_courtyard.png), [`CLOSEUP_mech_final_drawbridge_waves_longship.png`](screenshots/CLOSEUP_mech_final_drawbridge_waves_longship.png), [`QA4_mech_final_sheet.png`](screenshots/QA4_mech_final_sheet.png) (`4` mã SHA-256 mới khác nhau: `522bc82ffd304f6b`, `7e104e5a9f7367b6`, `3a8a1262d3d3b111`, `d783bf1b96771b79`) và [`MOTION_idle_proof.png`](screenshots/MOTION_idle_proof.png) (`t = 0,0 / 1,8 / 4,0 s` chụp trọn pha cầu hạ ngang `0°` → đang kéo lên → nâng đỉnh `+26,0°`, `3` mã SHA-256 khác nhau: `53338e7efcc91b29`, `c55dbfd05eb70def`, `f9a09b575a179023`, **`changed_px = 19.785`**, `max_delta = 232,00`).
  + **Chốt duyệt & Dọn nháp (`2026-12-08`):** Anh nhắn **`ok`** duyệt chốt Bản cơ khí nâng cấp `job #1694`. Đã dọn sạch **`80` tệp nháp & ảnh vòng trung gian** (`40` tệp trong `scratch\redo\e6_dun_scaith\` `43,30 MB` + `40` ảnh vòng trung gian `_mech_v1/v2/u1/u2` `37,96 MB`), giải phóng **`81,26 MB` (`0,079 GB`)**, giữ trọn `29` ảnh nghiệm thu `*_final*` & `MOTION_idle_proof.png`. Bảo toàn tuyệt đối 100% `singularity-dun-scaith.glb` (`SHA-256 = ebb637d6da13e8aa...`) và `singularity-dun-scaith_mechanism.glb` (`SHA-256 = 955b1caff4e77b56...`); hậu kiểm **`54/54` bài test xanh 100%**. Chưa chạy `KTX2`, chưa đẩy `Selorson`, chưa `git commit` theo đúng luật.
