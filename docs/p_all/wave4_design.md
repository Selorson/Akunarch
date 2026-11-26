# Wave 4 — Celtic 2 & Khu 9 Hậu Tận Thế (E7 · E8-A · E8-C · E8-B) — Thiết kế bản thật & bản cơ khí

> Khuôn chung: [`implementation_plan.md` mục 0](implementation_plan.md). Quy ước đo và mã kit như [`wave1_design.md`](wave1_design.md) phần đầu.
> **Thứ tự trong Wave 4:** E8-C làm trước E8-B (E8-B import bàn điều khiển laser của E8-C).
> **Canon Khu 9:** Co-Writer **chưa có** thực thể nào cho Khu 9 / phế tích Mỹ / phòng thí nghiệm ngầm → 3 công trình E8 bám concept, không gắn `cowriter_entity_id`. Anh bổ sung canon thì em cập nhật sau.

---

## E7 — Đại Thụ Sồi `Avalon` & Vòng Cự Thạch `Stonehenge` (`singularity-stonehenge-avalon`)

**Concept:** `concept_house_e7_stonehenge_avalon_{real,clockwork}_hero.jpg` (1376×768).
**Canon (RO):** #32 Stonehenge (Anh Quốc 510–527 SCN, nơi ẩn náu các pháp sư thời Đại Thanh Trừng), #412 Thần Phụ Fenrys (làng pháp sư ẩn dật gần Stonehenge). Project id 3 (có sẵn) + `avalon-mage-sanctum` (id 103, chứa Rương Thiên Thạch Lam).
**Có sẵn:** `monuments/assemble_stonehenge_avalon.py`, `assemble_avalon_mage_sanctum.py`, `MB.add_craggy_megalith`, `MB.add_curved_sarsen_lintel`. Viết `singularity_stonehenge_avalon_parts.py` theo concept khoá, tái dùng hàm cự thạch; kiểm `projects/avalon-mage-sanctum/` có mesh rương dùng lại được không trước khi nặn mới.
**Chống spoil / cấm:** rương bát giác có pha lê lam **đúng concept**: emission ≤ 0,6, không thêm tia sáng. Không Nguyen Arya, không Fenrys, **không cổng dịch chuyển**. Vòm kính và dải rune đúng concept (rune emission ≤ 0,4).

### 1. Tỷ lệ & kích thước bao
Mốc: nhà tròn mái tranh Ø 12 m ≈ 175 px → **0,07 m/px**.

| Mốc | m |
|---|---|
| Đĩa đế + 2 dải rune | Ø 72, dày 2 |
| Vòm kính | Ø 68, cao 32 |
| Vòng cự thạch | Ø 30; ~14 trụ sarsen cao 9, 6 đá ngang (trilithon) |
| Vòng rune trong | Ø 20 |
| Sồi Avalon | cao 24, tán Ø 18, rễ quấn rương |
| Rương bát giác nắp mở | Ø 3, cao 2,4 |
| Làng: 3 nhà tròn mái nón, 2 nhà chữ nhật, 1 lán | Ø 10–12 · 8 × 6 · 4 × 3 |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Đĩa đế + dải rune (2 vòng chữ) | 1 | `prism` 128 cạnh + texture rune emission |
| Vòm kính | 1 | bán cầu, vật liệu kính mỏng |
| Trụ sarsen | ~14 | `MB.add_craggy_megalith` |
| Đá ngang | 6 | `MB.add_curved_sarsen_lintel` |
| Vòng rune trong + thảm cỏ | 1 | tấm + texture |
| Sồi Avalon + rễ | 1 | mesh nặn |
| Rương bát giác + pha lê lam | 1 | mesh nặn (hoặc lấy từ `avalon-mage-sanctum`) |
| Nhà tròn: tường đá/liếp, mái tranh nón | 3 | mesh nặn |
| Nhà chữ nhật mái tranh | 2 | code (`box` + mái đầu hồi) |
| Lán nhỏ, giếng, xe kéo, hàng rào, bụi cây | 1 · 1 · 1 · 4 · 3 | code |

### 3. Chi tiết nặn TRELLIS.2 (3)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Sồi cổ thụ tán rộng, rễ lớn quấn bệ | 1024×1024 | 1 | 150k |
| Rương đá bát giác chạm khắc nắp mở, pha lê lam bên trong (chỉ nặn nếu `avalon-mage-sanctum` chưa có) | 1024×1024 | 1 | 40k |
| Nhà tròn tường đá mái tranh nón | 1024×1024 | 3 | 20k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Đế | Dải rune | Đĩa đơn | **3 tầng đĩa đồng chồng**, mép có **hàng ~12 bánh răng** lộ quanh vành |
| Vòng rune ngoài / trong | Rune | | Quay ngược chiều nhau |
| Cự thạch | Dáng, vị trí | | Khung đồng ôm + **bánh răng nhỏ trên mặt 6 trụ** |
| Sồi | Dáng | Lá xanh | Lá đồng xanh lục, rễ thành ống đồng (tĩnh) |
| Rương | Giữ | | Nắp mở bằng bản lề |
| Nhà | Dáng | Mái tranh | **Mái vảy đồng xếp lớp, cố định** (L3: không xòe) |
| Đất cỏ | | Cỏ | Sàn đồng |
| Vòm kính | Giữ | | |

### 5. Chuỗi truyền động (m tim 30 mm, m vành 60 mm)

```
H (con lắc dưới rương, trong lõi đế)
 └ g_t1b 16T → g_main 32T ── s_main đứng (tâm vòng)
     ├ g_lid 20T → hinge h_lid (max_deg 100, nắp rương mở, nhịp 34–42)
     ├ VÒNG RUNE TRONG g_in 160T (ring, +, qua pinion 20T, 6–40)
     ├ VÒNG RUNE NGOÀI g_out 400T (ring, −, qua g_idl, 10–44)
     │     g_out răng trong → 12 × g_rim 32T (hàng bánh mép đế, output)
     └ 6 bevel → 6 trục đứng trong trụ cự thạch → 6 × g_st 24T (mặt trụ, output, 12–40)
```

### 6. Dòng thời gian riêng
0–8 đĩa đế 3 tầng tách trồi · 6–18 cự thạch trồi lần lượt quanh vòng · 12–20 sồi mọc · 18–24 vòm kính hạ xuống · 34–42 nắp rương mở 100° · 46–48 dừng.

### 7. Ruling
- Vòm kính phủ cả sa bàn → ảnh `QA4` chụp thêm một bộ **ẩn vòm** để soát bên trong.

---

## E8-A — Phế Tích Đô Thị Hậu Tận Thế & Pháo Đài Khoa Học `Khu 9` Toàn Cảnh (`singularity-grey-ash-buffer`)

**Concept:** `concept_house_e8_post_apoc_america_khu9_{real,clockwork}_hero.jpg` (1024×1024). Project id 1932.
**Chống spoil / cấm:** không nhân vật, không logo. Biển trên cửa hầm concept có chữ khó đọc → **để trống** (Ruling). Hai tòa chọc trời đổ nát là **dáng gợi nhớ**, không ghi tên công trình thật.

### 1. Tỷ lệ & kích thước bao
Mốc: cửa hầm sọc vàng đen cao 6 m ≈ 60 px → **0,1 m/px**.

| Mốc | m |
|---|---|
| Khối đất cắt lớp | 70 × 70, dày 14 |
| Cao nguyên pháo đài | z 14 → 22 |
| Khối bọc thép trung tâm | 24 × 18, cao 12 |
| Tháp ra-đa + chảo | tháp 18; chảo Ø 11; đỉnh ăng-ten **z ≈ 52** |
| Vòm quan sát / sân trực thăng | Ø 7 / 9 × 9 |
| Tua-bin gió | 2, cao 38, cánh 14 |
| Ray trên cao + đoàn tàu | 5 trụ; tàu 3 toa dài 22 |
| Cầu treo đỏ đổ nát | 2 trụ cao 30, nhịp 40, mặt cầu gãy |
| Tòa chọc trời đổ nát | 2, cao 30–34; khung nhà đổ 1 |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Khối đất cắt lớp + lòng sông khô nứt | 1 | `K.build_cutaway_geological_mesh` + terrain |
| Khối bunker bê tông, tường dốc, bậc | ~8 khối | `K.add_beveled_box` |
| Khối bọc thép giáp tấm | 1 | `box` + panel |
| Tháp ra-đa, chảo (lathe), giá đỡ | 1 | `lathe` + `box` |
| Vòm quan sát kính khung | 1 | `MB.add_ribbed_hemispherical_dome` |
| Sân trực thăng | 1 | `prism` |
| Cột ăng-ten giàn | 3 | giàn thanh |
| Tua-bin gió | 2 | code (tháp `lathe`, cánh, gondola) |
| Cửa hầm sọc vàng đen | 2 | code + texture |
| Ray trên cao + trụ | 1 + 5 | `box` |
| Đoàn tàu | 1 | mesh nặn |
| Cầu treo đỏ: 2 trụ, cáp, mặt cầu gãy | 1 | code |
| Tòa chọc trời A (kính chóp nhọn) / B (bậc Art Deco) | 2 | mesh nặn |
| Khung nhà đổ nát + giàn giáo | 1 | code giàn |
| Nhà bê tông nhỏ, xe, thùng | 4 · 3 · ~10 | code |
| Đống đổ nát | ~8 | mesh nặn instance |

### 3. Chi tiết nặn TRELLIS.2 (4)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Tòa chọc trời kính chóp nhọn đổ nát, lộ khung | 640×1344 | 1 | 50k |
| Tòa chọc trời bậc Art Deco đổ nát | 640×1344 | 1 | 50k |
| Đầu máy diesel + 2 toa hàng | 1152×768 | 1 | 40k |
| Đống đổ nát bê tông, thép cong | 1024×1024 | 8 | 10k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Khối đất cắt lớp | | Đất đá | **Khung thép tán đinh**: mặt trái 2 bánh nan Ø 7; mặt phải 2 bánh Ø 8; mặt trước chồng bánh nằm + ống đồng |
| Lòng sông | Lối | Đất | Tấm thép có rãnh cong |
| Tua-bin | Vị trí | Cánh trơn | **Cánh giàn + hộp số** ở gondola |
| Chảo ra-đa | Dáng | | **Vành răng** quanh chảo |
| Tòa kính trái | | Vỏ kính | Giàn lộ **2 bánh** bên trong |
| Ray, tàu | Giữ | | Tàu chạy **thanh răng** dọc ray |
| Bunker, cầu, tòa B, nhà nhỏ | Giữ (thép + đồng) | | |

### 5. Chuỗi truyền động (m tim 40 mm, m bánh lớn 80 mm)

```
H (con lắc trong khoang trước, nhìn qua ô)
 └ g_t1b 16T → g_main 32T ── s_main ngang (dưới cao nguyên)
     ├ mặt trái: g_L1 88T → g_L2 72T (output, 4–40) · mặt phải: g_R1 100T → g_R2 80T (output, 8–44)
     ├ mặt trước: chồng nằm g_F1 64T / g_F2 48T (output, 2–44)
     ├ trục đứng s_radar → g_rd 20T → vành chảo g_dish 120T (output rotate Z, 6–46)
     ├ bevel → s_turb ngang → 2 trục đứng trong tháp tua-bin → bevel → 2 rô-to g_tb1, g_tb2 (output, nhanh, 4–46)
     ├ bevel → s_tower (tòa kính trái) → g_tw1 40T → g_tw2 28T (output, 10–40)
     └ g_rk 24T ─ thanh răng r_train (travel 12 000 mm, nhịp 10–34) → đoàn tàu chạy vào hầm
```

### 6. Dòng thời gian riêng
0–10 khung bệ trồi · 6–20 bunker, tháp ra-đa, tòa đổ nát trồi · 4–46 tua-bin quay · 6–46 chảo quay · 10–34 tàu chạy 12 m vào hầm · 46–48 dừng.

### 7. Ruling
- Tua-bin là **đầu ra** của đoàn bánh, không phải nguồn — động cơ chỉ có con lắc.
- Biển hầm để trống — concept chữ không đọc được — anh cho chữ thì thêm sau.

---

## E8-C — Buồng Lõi Laser Cận Cảnh `Khu 9` (`khu9-futuristic-laser-lab`)

**Concept:** `concept_house_e8_khu9_futuristic_laser_lab_{real,clockwork}_hero.jpg` (1376×768). Project id 1934.
**Ghi chú:** Một đạo cụ cận cảnh, **cùng bàn điều khiển** với E8-B. Hàm `build_laser_console(ctx, parent, scale=1.0, variant="real"|"mech")` trong `khu9_futuristic_laser_lab_parts.py` là **nguồn chung**; E8-B import chỉ-đọc.
**Chống spoil / cấm:** đôi găng tay trên đệm là đạo cụ concept, không gắn tên chủ. Màn hình: biểu đồ sóng chung chung, không chữ đọc được.

### 1. Tỷ lệ & kích thước bao
Mốc: chiều dài bàn 3,2 m ≈ 960 px → **0,0033 m/px**.

| Mốc | m |
|---|---|
| Bàn cong hình hạt đậu | 3,2 × 1,9, cao mặt bàn 1,0 |
| Bồn trụ kính + nắp đen | Ø 0,9, cao 1,6 (z 0,9 → 2,5) |
| Ống kính ngang + vòng đai | Ø 0,55, dài 1,5 |
| Màn hình cong | 2 (sau-phải), 0,9 × 0,45 |
| Đệm găng tay | 0,7 × 0,4 |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Thân bàn cong + gầm 3 khoang + chân | 1 | spline đùn + `K.add_beveled_box` |
| Bồn trụ kính + nắp + đế | 1 | `lathe` |
| Ống kính ngang + 3 vòng đai + đầu vòm | 1 | `lathe` |
| Tia laser xanh (đoạn thẳng phát sáng) | ~10 | ống mảnh emission |
| Màn hình cong + màn nổi (holo) | 2 + 1 | tấm cong, texture biểu đồ |
| Bảng nút, núm, thanh trượt, màn LCD | 1 bộ | code nhỏ |
| Tai nghe | 1 | mesh nặn |
| Đệm găng + 2 găng | 1 + 2 | code + mesh nặn |

### 3. Chi tiết nặn TRELLIS.2 (2)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Đôi găng tay đen đỏ có khớp kim loại | 1152×768 | 1 | 25k |
| Tai nghe trùm tai đệm cam | 1024×1024 | 1 | 10k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Nắp bồn | | Nắp đen trơn | Mũ đồng **vành răng ngoài** + 4 bánh hành tinh trên nắp |
| Ống kính | Tia laser | | Đai đồng, **lăng kính + thấu kính** trong ống |
| Màn hình | Biểu đồ | | **3 tay đòn vẽ** có khớp bánh răng trên mép màn |
| Đệm găng | Găng | Đệm | **2 đĩa bánh răng xoay** dưới mỗi găng, tay đòn kẹp |
| Mặt bàn | Nút | | 4 đồng hồ áp suất, vòm kính nhỏ có **hỗn thiên nghi mini** |
| Gầm bàn | | Tấm kín | 3 khoang lộ bánh răng, trục có chân hồng ngọc |

### 5. Chuỗi truyền động (m tim 4 mm, m khoang 6 mm)

```
H mini (con lắc trong khoang gầm trái)
 └ g_t1b 16T → g_main 32T ── s_main ngang dọc gầm
     ├ 3 khoang: g_b1 60/g_b2 40 · g_b3 56/g_b4 36 · g_b5 48/g_b6 30 (output, 4–44)
     ├ trục đứng s_tank → g_cap 120T (vành nắp, output) → 4 × g_pl 20T (output) (6–44)
     ├ bevel → s_glove → g_gl1 72T, g_gl2 72T (2 đĩa găng, output, 10–40)
     ├ trục đứng s_orrery → hỗn thiên nghi mini (output rotate, 0–46) + kim 4 đồng hồ (motions, scale nhỏ)
 con lắc ── tay quay: 3 tay đòn vẽ (motions `by: "pendulum"`, lệch pha, ±10°)
```

### 6. Dòng thời gian riêng
0–8 thân bàn trồi · 4–12 bồn kính + ống trồi · 8–14 tia laser bật (emission theo `steps`) · tay đòn vẽ suốt 2 clip · 46–48 bánh dừng.

### 7. Ruling
- Bản cơ khí E8-C là **đạo cụ đơn**, khung sân khấu nhỏ → sân khấu app có thể cần zoom; ghi số đo bbox vào ledger để gpu-qa chỉnh camera.

---

## E8-B — Tổ Hợp Phòng Thí Nghiệm Ngầm `Khu 9` (`khu9-underground-lab`)

**Concept:** `concept_house_e8_khu9_underground_lab_{real,clockwork}_hero.jpg` (1376×768). Project id 1933.
**Phụ thuộc:** bàn điều khiển = `khu9_futuristic_laser_lab_parts.build_laser_console` (E8-C). Chưa có thì đặt khối giữ chỗ cùng bbox.
**Chống spoil / cấm:** găng giáp cơ khí đỏ đen trên giá là đạo cụ concept, không gắn tên chủ. Bình chuông có ngọn lửa cam đúng concept: emission ≤ 0,8, không thêm khối sáng khác.

### 1. Tỷ lệ & kích thước bao
Mốc: lan can gác lửng 1,1 m ≈ 70 px → **0,015 m/px**.

| Mốc | m |
|---|---|
| Sàn phòng (chữ L, hõm trước 4 × 2) | 11 × 10 |
| Tường bê tông | dày 0,8, cao 5 |
| Dầm chữ I | 2 dọc + 3 ngang, z 4,4 |
| Sàn lưới trên khoang ống | khoang sâu 0,6 |
| Gác lửng sau + cầu thang 8 bậc | 4 × 3, z 1,8 |
| Giá găng + găng giáp | 3,2 × 1,4; găng dài 2,2 |
| Bàn làm việc phải | 2,4 × 0,9, cao 0,95 |
| Bàn điều khiển laser (E8-C) | 3,2 × 1,9, scale 1 |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Tường bê tông nứt mặt cắt + trụ thép góc | 1 | `K.add_beveled_box` + vết nứt |
| Sàn lưới thép + khoang ống dưới | 1 | tấm lưới (alpha) + ống |
| Dầm chữ I + máng cáp + bó cáp | 5 + 2 | `box` + đường cong |
| Ống gió vuông | 1 | `box` nối |
| Cửa hầm tròn tường sau | 1 | `lathe` |
| Gác lửng + lan can + cầu thang | 1 | code |
| Giá găng (khung ống) + găng + đầu phát laser treo + 4 màn nổi | 1 bộ | code + mesh nặn |
| Bàn làm việc + ngăn kéo | 1 | `box` |
| Bình chuông kính có lửa + máy hiện sóng + dụng cụ | 1 bộ | mesh nặn + code |
| Bàn điều khiển laser | 1 | import E8-C |

### 3. Chi tiết nặn TRELLIS.2 (2)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Găng tay giáp cơ khí đỏ đen lớn | 1152×768 | 1 | 60k |
| Bình chuông kính có ngọn lửa cam, đế đồng, đồng hồ đo | 768×1152 | 1 | 20k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Tường | Khuôn | Bê tông | **Thép tán đinh, ốp góc đồng** |
| Sàn | Khuôn ô | Lưới thép | Khung đồng, lộ **~20 bánh răng** dưới 4 ô sàn |
| Bàn điều khiển | | | Bản `variant="mech"` của E8-C |
| Cửa hầm | | | **Bánh lái tròn** quay trên cửa |
| Dầm | Dầm | | Trục truyền dọc dầm + 2 bánh |
| Giá găng | | | Giá nghiêng bằng bản lề; đầu phát hạ bằng vít me |
| Gầm bàn làm việc | | | 3 bánh lộ |
| Khoang ống | Ống đồng | | |

### 5. Chuỗi truyền động (m tim 8 mm, m sàn 12 mm)

```
H (con lắc dưới sàn, khoang trước-trái)
 └ g_t1b 16T → g_main 32T ── s_main ngang dưới sàn
     ├ 4 ô sàn: mỗi ô g_sun 48T + 4 × g_pl 24T (5 output/ô → 20, ly hợp so le 4–28, 8–32, 12–36, 16–40)
     ├ bevel → s_rack (dưới giá găng) → g_tilt 30T → hinge h_cradle (max_deg 15, giá nghiêng, nhịp 20–28)
     ├ trục đứng s_corner (trụ góc sau) → bevel → s_beam (dọc dầm) → g_bm1 40T, g_bm2 40T (output, 10–40)
     │     → g_em 20T → vít me ls_emitter (pitch 10 mm, lift 600 mm, nhịp 30–38) → đầu phát laser hạ
     │     → bevel → g_vault 60T (bánh lái cửa hầm, output, 6–44)
     └ nhánh phải → gầm bàn làm việc g_wb1 48T → g_wb2 32T → g_wb3 40T (output, 8–44)
 Bàn điều khiển: chuỗi riêng của E8-C, nhưng **nguồn là H của E8-B** (thay H mini bằng trục s_console nối từ s_main).
```

### 6. Dòng thời gian riêng
0–8 tường + sàn dựng · 6–16 dầm, gác lửng, bàn trồi · 20–28 giá găng nghiêng 15° · 30–38 đầu phát hạ 0,6 m · 38–44 tia laser bật · 46–48 dừng.

### 7. Ruling
- Bàn điều khiển trong E8-B không có con lắc riêng — 1 công trình chỉ 1 nguồn — nhận động lực qua `s_console` từ `s_main`.
