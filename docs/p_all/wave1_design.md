# Wave 1 — Akunalia 1 (A1 · A2 · A3 · A4) — Thiết kế bản thật & bản cơ khí

> Khuôn chung (luật L1–L10, khối tim `H`, dòng thời gian khung, quy cách ảnh nền trắng): [`implementation_plan.md` mục 0](implementation_plan.md).
> Tỷ lệ đo theo pixel ngang ở giữa độ sâu ảnh; chiều đứng chia thêm 0,87 (góc nhìn ~30°). Đây là số khởi điểm, chỉnh ở vòng `CMP` bằng số đo `.glb`, không chỉnh theo cảm giác (ảnh xem trước nhìn thấp hơn concept).
> Mã kit: `K.` = `_aaa_monument_kit`, `MB.` = `_monument_builders`, `EP.` = `eryndor_parts` (mẫu hàm `box/prism/lathe/band_ring/wall_frame`, chép mẫu sang file riêng, không import trừ E1-B).

---

## A1 — Đại Quần Thể Đền Ngũ Giác Chữ Vương `Zyberon` & Đỉnh Tuyết Đen `Tabaoki` (`temple-of-zyberon`)

**Concept:** `concept_house_a1_zyberon_tabaoki_complex_{real,clockwork}_hero.jpg` (1376×768).
**Canon (RO):** #301 Đền Zyberon (quần thể đền ngũ giác chữ Vương trên đỉnh Tabaoki, Giếng Cổ Thanh Tẩy, viên đá đền thờ hút sinh lực), #428 Núi Tabaoki, #2 phe Zyberon Khải Huyền.
**Chống spoil / cấm:** không tượng Zyberon, không 5 cây thương trọng lực, không hộp phong ấn / lọ bắt linh hồn. Khối đá đỏ thẫm trong tholos đúng concept: đá đen vân đỏ, emission ≤ 0,3, không thêm khối sáng nào khác. **Chữ 王: Tác giả đã chốt KHÔNG khắc chữ 王** (bám 100% concept).
**Có sẵn:** project id 4; `SLUG_TO_SCRIPT` đang trỏ script cũ `Tools-3D\…\assemble_temple_zyberon.py` (concept cũ). Viết mới `monuments/assemble_temple_of_zyberon.py`, gpu-qa đổi dòng đăng ký.

### 1. Tỷ lệ & kích thước bao
Mốc: lư đồng sân cao 1,8 m ≈ 40 px → **0,045 m/px**.

| Mốc | m |
|---|---|
| Bệ sa bàn vuông | 42 × 42, dày 1,2 |
| Tường ngoài ngũ giác | bán kính ngoại tiếp 17, cao 5 (lan can +1) |
| 5 tháp góc tròn | Ø 3,2, cao 7,5 |
| Nền bậc 3 tầng (lệch về sau-phải, tựa núi) | T1 22×18, z 0→4 · T2 15×12, z 4→8 · T3 tròn Ø 11, z 8→11 |
| Tholos | bệ tròn 3 bậc Ø 9; 8 cột cao 5; vòm sườn vàng Ø 7,5; chóp nhọn đỉnh **z ≈ 24** |
| Núi đá đen phủ tuyết (sau-phải) | 18 × 14, cao 20 |

### 2. Danh mục bộ phận (Code Blender)

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Bệ vuông đen + 2 dải khảm vàng hoa văn chữ X viền | 1 | `K.add_beveled_box`, dải vàng là tấm mỏng UV texture |
| Tường ngũ giác có lan can, mặt tường ô cột âm | 5 cạnh | `box` + `wall_frame` (mẫu EP) |
| Tháp góc tròn lỗ châu mai | 5 | `K.add_prism_ring` 16 cạnh + răng cưa |
| Cầu thang ngoài lên sân (trước-trái) | 1 | bậc lặp, má thang |
| Hành lang cột chữ L (trái 12 cột, phải 8 cột) + mái phẳng viền vàng | 2 | `MB.add_fluted_classical_column` instance |
| Điện vuông 4 trụ, mái phẳng có lư lửa trên nóc | 4 | `box` + cột vuông |
| Nền bậc 3 tầng + lan can đá + cột ốp mặt tường | 3 tầng | `prism`/`box`, lan can lặp |
| Cầu thang trục chính (T0→T1→T2→T3) + 2 thang chéo hai bên T1 | 5 | bậc lặp |
| Tholos: bệ 3 bậc, 8 cột, vòm 8 sườn, chóp | 1 | `MB.add_ribbed_hemispherical_dome` (8 sườn), cột `add_fluted_classical_column` |
| Khối đá phong ấn trong tholos | 1 | `MB.add_craggy_megalith` (cao 3,2) |
| Lư đồng có lửa (sân 16, tầng 10) | 26 | instance mesh nặn, lửa = thẻ emission nhỏ |
| Cột đèn đồng quanh bệ | 6 | instance mesh nặn |
| Đường khảm vàng chéo trên sân | 4 dải | tấm mỏng |
| Núi đá đen + tuyết | 1 | `MB.build_hi_res_cutaway_terrain_mesh` + `add_craggy_megalith` cụm |
| Cây: thông tuyết 6 · lá vàng 3 · lá đỏ thẫm 3 | 12 | instance mesh nặn, đổi màu tán cho đỏ/vàng |

### 3. Chi tiết nặn TRELLIS.2 (3)

| Chi tiết | Khổ | Bản | Tam giác/bản |
|---|---|---|---|
| Thông phủ tuyết dáng tầng | 768×1152 | 6 | 20k |
| Cây lá kim loại thu vàng (dùng chung cho cây đỏ, đổi màu) | 1024×1024 | 6 | 20k |
| Lư đồng 3 chân có ngọn lửa | 1024×1024 | 26 + 6 cột đèn dùng chung đế | 3k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Bệ, tường ngũ giác, 5 tháp, hành lang cột, 4 điện lửa | Dáng 1:1, đổi vật liệu đá đen gia công + viền đồng | | |
| Sân | | Mặt lát cẩm thạch | **9 bánh răng đĩa nan nằm** (Ø 3,2–4,4 m), lư đặt giữa trục |
| Mặt tường T1–T2 | | Ô tường đặc mặt trước | 2 cụm bánh răng lộ (mỗi cụm 3 bánh) |
| Tholos | 8 cột, chóp, đá phong ấn | Vỏ vòm vàng đặc | Vòm khung 8 sườn hở **cố định** (L3), **vành răng 120T** quanh bệ tholos, đoàn bánh nhỏ trong lồng vòm |
| Núi, cây | Giữ (cây tán đồng/vàng) | | |

### 5. Chuỗi truyền động (m tim = 40 mm, m sân = 60 mm)

```
H (con lắc 3 m treo trong lõi T3, dưới tholos)
 └ g_t1b 16T → g_main 32T ── trục đứng giữa s_main (xuyên T1→tholos)
     ├ [đỉnh] g_mt 24T → g_tr 24T (s_tr) ; s_tr: g_trp 16T → VÀNH THOLOS g_ring 120T (ring, ly hợp 4–44)
     │        g_ring → g_dome1 20T → g_dome2 14T  (2 bánh trong lồng vòm = outputs)
     ├ [chân] g_mb ⟂ bevel → s_lay (ngang, dưới sân, hướng trước)
     │        s_lay: g_l1 30T → 3 chuỗi sàn × 3 bánh: g_c{1..9} 64T/56T/48T (mỗi bánh = output mâm lư; ly hợp so le 10–30, 12–32, 14–34)
     ├ [T1/T2] s_lay → g_w1a 30T → g_w1b 18T → g_w1c 24T ; g_w2a.. (2 cụm, 6 output, ly hợp 16–40)
     └ [vít me] g_mv 20T → g_ls 40T trên trục vít đứng → lead_screw `ls_seal` nâng khối đá phong ấn lift 600 mm, pitch 25 mm (nhịp 30–40)
```
Đếm: 51 bánh dự kiến (≤ 60). Mọi bánh dẫn tới `outputs`/`lead_screws`.

### 6. Dòng thời gian riêng
0–8 tường ngũ giác + 5 tháp trồi · 6–18 ba tầng nền trồi lần lượt · 10–34 chín bánh sân quay · 4–44 vành tholos quay · 30–40 khối đá nâng 0,6 m · 40–46 lư bật lửa (emission theo `steps`) · 46–48 dừng.

### 7. Ruling
- Concept cơ khí giữ cây và núi tự nhiên → không cơ khí hoá núi — cái giá nếu sai: thêm vỏ đa diện sau.
- Vòm tholos là khung sườn **cố định**, không mở — L3.

---

## A2 — Cao Nguyên Ánh Sáng & Thánh Thôn Cổ Thụ `Eldarin` (`eldarin-sanctuary-village`)

**Concept:** `concept_house_a2_eldarin_sanctuary_{real,clockwork}_hero.jpg` (1024×1024).
**Canon (RO):** #190 Akunalia, #392 Eldarin (vị anh hùng Ánh Sáng). Co-Writer **chưa có** thực thể riêng cho Cao Nguyên Ánh Sáng / Thánh Thôn → bám concept. Project id 1922 (gắn #190).
**Chống spoil / cấm:** không tượng Eldarin, không Eryndra Lumielle, không biểu tượng Thất Diệp Nhất Chi Hoa. Tán cây có hoa pha lê ngọc lam đúng concept: emission ≤ 0,4. Bảng đồng bản cơ khí: viền khắc, **không chữ** (concept là chữ vô nghĩa).

### 1. Tỷ lệ & kích thước bao
Mốc: cửa nhà gỗ 2,1 m ≈ 35 px → **0,06 m/px**.

| Mốc | m |
|---|---|
| Khối nền (khối đá đứng, mặt cắt hồ góc trước) | 40 × 40 |
| Mặt hồ / bến | z 2 |
| Bậc làng (nhà, đường cuội) | z 6–10 |
| Bậc cổng vòm đá | z 14 |
| Đỉnh vách, gốc cổ thụ | z 22 |
| Cổ thụ | thân Ø 3,5, rễ trải Ø 16, ngọn **z ≈ 50**, tán Ø 22 (9 cụm cầu) |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Vách đá bậc thang 3 cấp, mặt cắt góc hồ | 1 | `MB.build_hi_res_cutaway_terrain_mesh` + `add_craggy_megalith` |
| Hồ ngọc lam + mặt cắt nước | 1 | `K.build_rippled_water_material` |
| Thác (lớn dưới cầu, nhỏ sau phải) | 2 | tấm nước cong + bọt |
| Cổng vòm đá rêu 1 cửa + 4 đèn lồng | 1 | mesh nặn |
| Bậc đá cong lên cổng | 1 | bậc lặp theo cung |
| Cầu vòm đá 1 nhịp lan can trụ | 1 | `K.add_stone_arch_bridge_or_gate` |
| Đường cuội uốn + bậc nối | 1 hệ | quét đường cong |
| Nhà khung gỗ mái ngói đá: N1 lớn 2 tầng + ống khói, N2 nhỏ trước-trái, N3 giữa + ống khói, N4 sau-phải | 4 | code: `box` tường, mái đầu hồi, sọc gỗ, cửa sổ |
| Bến gỗ + thuyền | 1 + 1 | code |
| Hàng rào gỗ, thùng gỗ, thông nhỏ, đèn lồng | 2 · 6 · 4 · 6 | code / instance |

### 3. Chi tiết nặn TRELLIS.2 (3)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Thân + rễ cổ thụ bạc xoắn vân ngọc (không tán) | 768×1152 | 1 | 120k |
| Một cụm tán lá cầu có hoa pha lê ngọc lam | 1024×1024 | 9 (instance, xoay/scale) | 12k |
| Cổng vòm đá rêu có 4 đèn lồng | 768×1152 | 1 | 40k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Nền | | Khối vách đá | Bệ thép hình chữ D tán đinh, viền **vành răng chạy quanh mép** |
| Gốc cây | | Đỉnh vách đá | **Trống tròn 2 tầng** đầy bánh răng, cây đứng trên trống |
| Cổ thụ | Dáng thân | Vỏ gỗ | Thân dây kim loại bạc xoắn; tán = **12 bánh răng vàng** + hoa pha lê + lá đồng |
| Bậc đá cong | | Bậc đá | **Cầu thang 12 bánh răng** xếp bậc (mỗi bánh một bậc) |
| Cổng vòm | Dáng | Đá | Khung đồng vàng, **chuông treo** + mặt số dưới chân |
| Thác | Dòng nước kính | Đá | Máng đồng + **3 rulô guồng ngang** ở chân thác lớn, 2 bánh đứng lớn sau thác nhỏ |
| Nhà, bến, thuyền, cầu | Giữ (mái ngói vảy đồng đỏ/xám, cầu giàn sắt) | | |
| Hồ | | Nước tự nhiên | Khay vàng + suối kính uốn |

### 5. Chuỗi truyền động (m tim 30 mm, m tán 20 mm)

```
H (con lắc trong trống gốc cây)
 └ g_t1b 16T → g_main 40T ── s_main đứng (trục thân cây)
     ├ VÀNH TRỐNG g_drum_ring 140T (ring, output, ly hợp 2–40) qua g_dp 20T trên s_dp
     ├ [ngọn] g_sun 40T → 4 × g_cr 28T (output) ; mỗi g_cr → 2 × g_cs 16T (output) = 12 bánh tán (ly hợp 8–36)
     ├ [chân] bevel → s_stair (nghiêng theo bậc) → chuỗi 12 bánh bậc g_st1..g_st12 xen 36T/30T (mỗi bánh output, ly hợp 12–40)
     ├ bevel → s_falls ngang → 3 rulô guồng g_wh1..3 (output, nhanh) + g_bw1 60T → g_bw2 40T (2 bánh đứng sau thác, output)
     ├ g_rim 24T → VÀNH MÉP BỆ g_rim_ring 300T (ring, output, ly hợp 0–46)
     └ s_main → g_cam 20T → trống chuông cd_bell (pins 40, 42, 44) → búa chuông cổng
```

### 6. Dòng thời gian riêng
0–10 bệ chữ D + trống trồi · 6–16 làng trồi · 10–20 thân cây mọc lên (scale Z) · 8–36 tán bánh răng quay · 12–40 bậc bánh răng quay · 40, 42, 44 chuông cổng gõ 3 tiếng · 46–48 dừng.

### 7. Ruling
- Guồng nước là đầu ra, không phải nguồn — động cơ chỉ có nguồn con lắc — nhìn vẫn như nước đẩy.
- 12 bánh tán, không thêm — concept đếm được 12.

---

## A3 — Đại Giang `Behadona`, Bến Đò Sương Mù & Rừng Phong `Nilanda` (`behadona-nilanda`)

**Concept:** real 1024×1024 · clockwork 1376×768 (khung rộng hơn, thấy viền bệ).
**Canon (RO):** #429 Sông Behadona (dưới chân Tabaoki, qua đồng bằng Nilanda, hai bờ rừng phong Hồng Điệp), #430 Vùng Nilanda. Project id 1923.
**Chống spoil / cấm:** không Gorm (chỉ Saga II), không người trên thuyền. Đèn lồng kính bản cơ khí đúng concept: emission ≤ 0,5.

### 1. Tỷ lệ & kích thước bao
Mốc: cửa tầng trệt chùa 2,8 m ≈ 60 px → **0,04 m/px**.

| Mốc | m |
|---|---|
| Sa bàn | 36 × 36 (sông chữ L từ sau-trái ra trước-phải, rộng 8–10) |
| Bệ đá chùa 2 cấp | 12 × 12, z 0→6 |
| Chùa gỗ: tầng trệt mái kép, 2 tầng lầu | trệt 10×10 cao 4; lầu 1 8×8; lầu 2 6×6 |
| 4 lớp mái ngói lưu ly xanh, đầu đao cong | nóc z 26, **chóp z ≈ 30** |
| Cầu vòm đá | nhịp 6, cao lòng 3 |
| Thuyền mui đầu rồng | 7,5 × 1,8 |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Bệ chùa đá rêu 2 cấp + phù điêu tròn mặt bệ | 1 | `box` + tấm phù điêu (texture) |
| Cầu thang đôi trước (2 nhánh hội về chiếu nghỉ) + thang phải | 3 | bậc lặp + lan can đá |
| Thân chùa: cột gỗ, lan can lầu, vách cửa bức bàn | 3 tầng | `box`/cột |
| Mái chùa | 4 lớp | mesh nặn (một mẫu, scale theo tầng) |
| Chóp tháp (hồ lô + vòng) | 1 | `lathe` |
| Đèn lồng treo đầu đao | 12 | instance |
| Cầu vòm đá lan can gỗ | 1 | `K.add_stone_arch_bridge_or_gate` |
| Đường đá lát cong (trái, phải) + lan can gỗ | 2 | quét cong |
| Đèn đá | 8 | instance mesh nặn |
| Đình bến đò mái 4 đao + bến gỗ trái, bến gỗ phải | 1 + 2 | code, mái dùng mẫu mái chùa scale nhỏ |
| Mỏm đá rêu bờ sông | 1 hệ | `add_craggy_megalith` |
| Sông + sương mù + lá phong trôi | 1 | nước ngọc + thẻ sương + rải lá |
| Cây phong đỏ/cam | ~15 cụm | instance mesh nặn |

### 3. Chi tiết nặn TRELLIS.2 (4)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Một tầng mái chùa ngói lưu ly xanh 4 đao cong (nhìn thẳng mặt trước) | 1152×768 | 4 tầng + 1 đình | 25k |
| Cây phong đỏ tán tròn | 1024×1024 | 15 | 15k |
| Thuyền mui gỗ đầu rồng có đèn lồng | 1152×768 | 1 | 40k |
| Đèn đá cổ 4 tầng | 768×1152 | 8 | 3k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Viền sa bàn | | Mỏm đá rêu ngoài cùng | **Hàng ~40 trụ lục giác thép tán đinh** bao quanh |
| Mỏm đá bờ | Vị trí | Đá tự nhiên | Khối đá đa diện kim loại xám |
| Sông | Lối chảy | Nước | Kênh sóng đồng uốn lượn + dải kính ngọc |
| Thuyền | Dáng | Mui gỗ | Mui = trống đồng có đai; thuyền chạy **trên ray thanh răng** dọc sông; bánh dẫn lớn ở đầu ray trước-phải |
| Chùa | Dáng, mái ngói xanh | | **8 hoa thị bánh răng** ở cửa sổ lầu 1–2 (2/mặt) |
| Cầu vòm | Dáng | | 3 bánh răng trong lòng tam giác vòm |
| Mặt nước gần thang | | | 1 đĩa bánh răng nằm |
| Cây phong | Giữ | | |

### 5. Chuỗi truyền động (m tim 30 mm, m ray 40 mm)

```
H (con lắc trong lõi bệ chùa)
 └ g_t1b 16T → g_main 32T ── s_main đứng (lõi chùa)
     ├ [lầu] g_sun 48T → 8 × g_win 16T (output hoa thị, ly hợp 6–40)
     ├ [bệ] bevel → s_river ngang (dọc bờ sông, dưới mặt kênh)
     │     s_river: g_rp 20T ─ thanh răng r_boat (travel 12 000 mm, nhịp 8–40) → thuyền
     │     s_river → g_br1 30T → g_br2 24T → g_br3 18T (3 bánh cầu, output, ly hợp 10–42)
     │     s_river đầu ray: g_head 72T (bánh dẫn lớn lộ ra trước-phải, output)
     └ g_pond 40T (đĩa nằm cạnh thang, output, ly hợp 4–44)
```

### 6. Dòng thời gian riêng
0–10 viền trụ lục giác trồi · 6–20 bệ + chùa trồi, mái hạ xuống từng tầng (12–20) · 8–40 thuyền chạy 12 m từ bến trái tới bến phải · 6–40 hoa thị quay · 46–48 dừng (thuyền đậu bến phải = tư thế idle).

### 7. Ruling
- Concept thật và cơ khí lệch khung hình (vuông/ngang) → lấy bố cục concept thật, bổ sung viền trụ từ concept cơ khí.
- Thuyền không quay đầu trong idle — giữ seam liền.

---

## A4 — Nội Hải `Hồ Bán Nguyệt` & Đài Phong Ấn 4 Tầng Kết Giới (`crescent-ward-altar`)

**Concept:** `concept_house_a4_crescent_moon_sea_{real,clockwork}_hero.jpg` (1376×768).
**Canon (RO):** #431 Hồ Bán Nguyệt (4 tầng kết giới, cửa ngõ Animal World nơi giữ tàn hồn Eldarin), #184 Animal World. Project id 1924.
**Chống spoil / cấm:** không tinh linh, muông thú Animal World, không tượng Eldarin. Chữ rune xanh trên sừng/vành đúng concept: emission ≤ 0,5. Bia đá: trăng lưỡi liềm trên đỉnh, không tên.

### 1. Tỷ lệ & kích thước bao
Mốc: thuyền mui 8 m ≈ 190 px → **0,042 m/px**.

| Mốc | m |
|---|---|
| Đĩa đáy tròn (mặt cắt nước + cát) | Ø 44, dày 2 |
| Vách lưỡi liềm | ôm 300°, cao 14–20, mũi nhọn vươn ngang tới 30 |
| Đài 4 vòng kết giới | Ø 30 (đứt 4 cung) / 24 / 18 / hồ xoáy bát giác Ø 8 |
| Sừng cong khắc rune | 2 (trái, phải), cao 9 |
| Trụ thẳng khắc rune | 2 (trước, sau), cao 8 |
| Bia đá trăng lưỡi liềm (sau) | 4 × 1 × 9,5 |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Đĩa đáy + mặt cắt nước + đá ngầm | 1 + 6 | `K.build_cutaway_geological_mesh`, nước ngọc |
| Vách lưỡi liềm (đá, rêu) | 1 | `MB.build_hi_res_cutaway_terrain_mesh` theo cung |
| Hang vòm trong vách + cầu thang treo bám vách | 1 + 1 | `K.add_stone_arch_bridge_or_gate` |
| Thác trên vách trái | 4 | tấm nước |
| 4 vòng kết giới (bậc đá rêu, hành lang cột âm ở vòng ngoài) | 4 | `K.add_prism_ring` (64 cạnh), vòng ngoài cắt 4 cung |
| Hồ xoáy bát giác + xoáy nước | 1 | `prism` 8 cạnh + mặt nước xoáy (shader) |
| 2 cầu thang chéo + cầu cong nối vòng | 2 + 2 | bậc lặp + cung |
| Trụ thẳng rune | 2 | `prism` + texture rune |
| Sừng cong | 2 | mesh nặn (gương đối xứng) |
| Bia đá | 1 | mesh nặn |
| Thông | 15 | instance mesh nặn |
| Thuyền mui | 1 | code |

### 3. Chi tiết nặn TRELLIS.2 (3)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Bia đá chạm hoa văn, đỉnh trăng lưỡi liềm | 768×1152 | 1 | 60k |
| Sừng đá cong khắc rune | 640×1344 | 2 (gương) | 25k |
| Thông xanh đậm | 768×1152 | 15 | 12k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Vách lưỡi liềm | Dáng cung, mũi nhọn | Đá | Tấm kim loại cong tán đinh xếp đoạn |
| Đĩa đáy | | Cát/đá | Bệ vòng có **hành lang 16 ô cột đồng**, mỗi ô lộ chồng bánh răng |
| Nước | Mặt nước | Đáy đá | Kính ngọc trong suốt, thấy **6 bánh nan lớn** dưới đáy |
| 4 vòng kết giới | Dáng, dải rune | Bậc đá | 4 **vành răng** (ring) quay xen chiều |
| Hồ xoáy | Bát giác | Nước xoáy | Đĩa **xoắn ốc nhiều lá** quay (quay tại chỗ, không mở) |
| Sừng, trụ, bia | Giữ | | |
| Thông | | | Đồng vàng |
| Thuyền | | | Mái đình nhỏ đồng |

### 5. Chuỗi truyền động (m tim 30 mm, m vành 50 mm)

```
H (con lắc dưới bia đá, trong lõi bệ trung tâm)
 └ g_t1b 16T → g_main 36T ── s_main đứng (tâm hồ xoáy)
     ├ g_vortex 48T (đĩa xoắn, output, ly hợp 20–46)
     ├ s_main → g_pa 20T (s_ra) → VÀNH 1 g_r1 360T (+, ly hợp 4–28)
     │                         → VÀNH 3 g_r3 216T (+, ly hợp 12–36)
     ├ s_main → g_pb 20T → g_idl 20T (s_rb, đảo chiều) → VÀNH 2 g_r2 288T (−, 8–32) → VÀNH 4 g_r4 144T (−, 16–40)
     ├ bevel → s_under ngang (dưới đáy kính) → 6 × g_uw 56T (bánh nan dưới nước, output, 10–40)
     └ 6 bevel → 6 trục ngang hướng tâm s_h1..s_h6 → mỗi trục 1 cụm 2 bánh 30T/20T trong hành lang (output, 14–44)
```
Ghi chú: 4 vành đồng tâm cùng trục s_main nhưng trên ống lồng riêng (`s_r1..s_r4` cùng trục, khác `id`); bánh dẫn ăn vào răng ngoài từng vành.

### 6. Dòng thời gian riêng
0–8 vách lưỡi liềm trồi · 4–40 bốn vành vào khớp lần lượt, ngoài → trong · 20–46 đĩa xoắn quay · 46–48 dừng.

### 7. Ruling
- Hành lang bệ dùng 6 trục hướng tâm (không trục vòng) — động cơ chỉ nhận trục thẳng — 10 ô còn lại chỉ có cột đồng, không bánh.
- Vòng ngoài đứt 4 cung (concept) → vành răng 1 vẫn là vòng liền nằm **dưới** mặt bậc, mặt bậc đứt quay theo.
