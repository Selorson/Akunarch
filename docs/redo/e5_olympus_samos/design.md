# E5 `singularity-samos-olympus` — Học Viện Đảo Samos & Đỉnh Đại Điện Vòm Vàng Olympus · BẢN THẬT làm lại (Claude, 2026-12-04)

Concept: `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e5_olympus_samos_real_hero.jpg` (1024², nền trắng).
Module: `bin\scripts\monuments\singularity_samos_olympus_real_layout.py` (camera, khay, cao độ, địa hình — numpy) · `…_real_parts.py` (dựng, bpy) ·
`assemble_samos_olympus.py` (viết lại; bản AGY cũ ở `scratch\redo\e5_olympus_samos\old\`) · test `tests\test_singularity_samos_olympus_real.py` (13).
Bản cơ khí vẫn dùng `singularity_samos_olympus_parts.py` (không đụng). Chi tiết TRELLIS: `projects\…\parts\e5r_{tree,statue}.glb` (chuẩn bị bằng
`scratch\redo\e5_olympus_samos\sculpt\prep_sculpts.py`); texture dựng sẵn `e5r_{meander_rim,meander_gold,mosaic,pediment}.png` (`make_tex.py`).

## 1. Camera hero (giải từ 10 mốc, lệch ≤ 9 px)
Phối cảnh az −52,93° · el 28,0° · cách 169,2 m · ống 81,9 mm · đích (−6,47; 39,16; 10). Mốc: 4 góc khay (mặt nước), chân 3 cột mặt trước + 1 cột hông
đại điện, tâm khảm Mặt Trời, mép đài phun. Hệ toạ độ: X ngang mặt tiền đại điện, Y vào sâu (trục điện), y = 0 = mép trước khay, mặt biển z = 0.
Kiến trúc thẳng trục X/Y (bài học "méo xẹo" 2026-12-04); camera nhìn chéo ~53°.

## 2. Kiểm kê concept → cách dựng

| # | Hạng mục | Số / kích thước dựng | Dựng bằng |
|---|---|---|---|
| 1 | Khay bát giác không đều (concept không phải lục giác đều) | 46,4 × 70 m, đế + viền chìa khoá | prism kín + dải UV chìa khoá (texture dựng sẵn) |
| 2 | Khối nước biển, mặt cắt trong | dày 1,9 m | prism kín, mặt cắt kính (transmission) |
| 3 | Núi cẩm thạch Pentelic vách đứng | cao tới 27 m; 17,4k ô đá, 548 đá tảng, 105 mảng bọt chân vách | lưới cao độ KÍN theo vùng + tấm Voronoi có rãnh nứt + đá tảng icosphere góc cạnh |
| 4 | Sân tròn exedra R 11,6 + thùy đài phun | z = 13,0 | ô sàn lát + cornice chìa khoá vàng ôm hợp 3 đĩa |
| 5 | Khảm Mặt Trời 16 tia | đĩa Ø 18,4 (tia ≈ Ø 13) | texture dựng sẵn trên đĩa UV phẳng |
| 6 | Vòng cột hình C có mái (hở phía trước) | 26 cột rãnh, cung 244°, mái dải rộng 3,6 m | khối cung kín + cột rãnh + 2 trụ vuông đầu cung |
| 7 | Đài phun + tượng thần vàng | bể Ø 7,4, bệ vàng 3 bậc, tượng 2,9 m | lathe + TRELLIS tượng |
| 8 | Rotunda 2 tầng, vòm bạc 16 sườn, chòi đỉnh | tâm (−16,4; 21,0), thân R 4,5; tầng dưới 10 cửa vòm, tầng trên 14, đỉnh ≈ 28 | cylinder + arch_panel + ribbed_dome + 8 cột chòi |
| 9 | Đại điện 6×10 cột trên bệ 3 bậc | cột 6,2 m, bệ z = 26,5 | cột rãnh, cella + cửa, đòn mái 3 lớp, 70 ô vàng frieze |
| 10 | Mái ngói + trán tường phù điêu | nóc dọc trục Y, đỉnh 36,95 | prism mái + gờ nghiêng + 52 antefix; **trán tường = ảnh cắt concept nắn phẳng** |
| 11 | Tang trống + vòm vàng 20 sườn + chòi/mũi đỉnh | 6 cửa sổ vòm, đỉnh ≈ 42,2 | cylinder + ribbed_dome gold_dome |
| 12 | 4 thang đá chạy dọc +Y (v2: mỗi thang có đầu + đuôi) | giữa 13 · trái ≈ 34 · phải ≈ 46 · lên bệ cổ thụ 5 bậc | hộp bậc lồng nhau + má thang |
| 13 | Lư lửa đồng | 13 (4 thang phải · 4 thang giữa · 2 thang trái · 3 giá cao) | lathe đồng + chậu + lửa phát sáng |
| 14 | Tượng vàng vô danh (v2) | 3: S1 trái thang giữa (nữ thần — chờ nặn), S2 phải thang giữa (thần nam đinh ba), đài phun (nhóm hải mã có cánh — chờ nặn) | TRELLIS; tạm dùng mẫu thần nam cho S1 + đài phun |
| 15 | Cổ thụ hoa tím + bệ tròn khắc chìa khoá | bệ R 6,2 nâng 1,2 m, cây 14,2 m (đế 5,75 m nằm trọn trong bệ) | TRELLIS (đã cắt 2 cọc dính, ấm hoá lá) + cornice chìa khoá |
| 16 | Thác nước | 6 (W1–W6), UV sọc dọc xanh azure + bọt | dải bám mặt vách theo đường dốc nhất của lưới núi |
| 17 | Thuyền Trireme trống | dài 12,7 m, 22 chèo | thân loft kín + mạn + mũi húc + cột/buồm cuộn |
| 18 | Màu: cẩm thạch trắng kem, vàng, ngọc lam, tím | — | Poly Haven nắn màu + texture dựng |

## 3. Cao độ (suy từ vách đứng + ràng buộc thang)
Sân/rotunda 13,0 · thềm trước điện 22,75 · bệ đại điện 26,5 (trục x = −2,3) · bệ cổ thụ 24,0. Ràng buộc đã thành test: chân thang giữa phải nằm sau mép
ngoài vòng cột ≥ 0,8 m (lần đầu đặt bệ ở 28,0 thì thang đè lên vòng cột — test bắt được).

## 4. Mạng đi lại (v2)
Sân (z 13) ⇄ thềm rotunda (z 13) → **thang trái** → thềm trước điện (z 22,75) → **thang giữa** → bệ đại điện (z 26,5).
Sân ⇄ thềm lối ra bên phải (z 13) → **thang phải** → chiếu nghỉ (z 24) → thềm phải điện (z 24, sát bệ điện) và **5 bậc** lên bệ cổ thụ (z 25,2).
