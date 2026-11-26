# Wave 2 — Akunalia 2 & Á Đông (A5 · E1-B · E2 · E3) — Thiết kế bản thật & bản cơ khí

> Khuôn chung: [`implementation_plan.md` mục 0](implementation_plan.md). Quy ước đo và mã kit như [`wave1_design.md`](wave1_design.md) phần đầu.

---

## A5 — Quần Đảo Bay `Thiên Không` & Tháp Hỗn Thiên Nghi Phong Lôi (`sky-sanctum-spire`)

**Concept:** `concept_house_a5_sky_archipelago_{real,clockwork}_hero.jpg` (1376×768).
**Canon (RO):** Co-Writer **chưa có** thực thể Thiên Không → bám concept. Project id 1925.
**Chống spoil / cấm:** viên pha lê 7 cánh sắc cầu vồng trong hỗn thiên nghi đúng concept: emission ≤ 0,6, **không** gắn tên Thất Diệp / Lăng Kính Cầu Vồng, không thêm pha lê nào khác. Không người trên phi thuyền.

### 1. Tỷ lệ & kích thước bao
Mốc: cửa tháp 2,8 m ≈ 50 px → **0,056 m/px**.

| Mốc | m |
|---|---|
| Toàn cụm (đảo chính + 3 đảo vệ tinh + bến) | 43 × 30, cao 44 (đáy chóp đá z −17 → đỉnh hỗn thiên nghi z 27) |
| Đảo chính | mặt trên Ø 21, khối đá chóp ngược sâu 17 |
| Bậc thềm tròn quanh tháp | 3 bậc, Ø 11 |
| Tháp bát giác 2 tầng | Ø 6,2, cao 15; nắp bát giác loe z 15→17 |
| Hỗn thiên nghi | Ø 9,7, tâm z 22 |
| Đảo vệ tinh (sau-trái, sau-phải, trước-phải) | Ø 6–7, sâu 8, lệch cao ±3 |
| Cầu cạn bến (trước-trái) | 4 nhịp vòm, dài 9 |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Thân tháp bát giác trắng, 3 gờ đồng | 1 | `prism` 8 cạnh + `band_ring` |
| Cửa sổ lancet có song (8 mặt × 2 tầng) | 16 | `lancet_window` (mẫu EP) |
| Cửa gỗ vòm nhọn | 1 | mẫu `build_entrance` EP |
| Nắp bát giác loe + mái | 1 | `prism` r_top |
| Hỗn thiên nghi: 5 vòng + vòng đai + mũi tên chỉ | 1 | mẫu `build_armillary` EP |
| Pha lê 7 cánh (sao 7 cánh 3D) | 1 | code: lăng trụ sao, vật liệu kính nhiều màu |
| Obelisk 4 góc | 4 | `prism` 4 cạnh + chóp |
| Sàn đá + bậc thềm tròn | 1 | `prism` |
| Cầu thang-cầu đá có lan can (3 tới đảo, 1 xuống bến) | 4 | `K.add_stone_arch_bridge_or_gate` + bậc |
| Cầu cạn bến 4 nhịp | 1 | `K.add_stone_arch_bridge_or_gate` |
| Xích treo dưới cầu | 6 | đường cong + mắt xích instance |
| Đảo đá chóp ngược | 4 | mesh nặn (1 mẫu, scale/xoay) |
| Bonsai lá ngà | 3 | mesh nặn |
| Phi thuyền buồm cánh | 1 | mesh nặn |
| Mây | 6 cụm | metaball → mesh, vật liệu mờ |

### 3. Chi tiết nặn TRELLIS.2 (3)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Đảo đá treo chóp ngược phủ rêu cỏ | 1024×1024 | 4 | 40k |
| Bonsai cổ thụ lá trắng ngà trên mỏm | 1024×1024 | 3 | 15k |
| Phi thuyền gỗ buồm tam giác có cánh màng | 1152×768 | 1 | 40k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Tháp | Nắp bát giác, dáng | Tường trắng, cửa sổ | **Lồng 8 trụ đồng + giằng chéo**, trong là **vít xoắn đứng** |
| Hỗn thiên nghi + pha lê | Giữ | | Các vòng quay |
| Mặt đảo chính | Obelisk | Lát đá | Sàn đồng, **vành răng 2 lớp** quanh chân tháp, 4 bánh nhỏ ở chân obelisk |
| Vách đá trước đảo chính | Khối đá (đa diện tối) | | **Bánh nan lớn Ø 6 m** + ray vòng nửa chìm |
| Cầu | Hướng, bậc | Lan can đá | Giàn thép, trục truyền chạy dọc mỗi cầu |
| Đảo vệ tinh | Dáng, bonsai đồng vàng | | 1–2 bánh răng mỗi đảo |
| Mây | Vị trí | Mây mềm | **Mây cuộn bạc viền đồng** (tĩnh, không phải bánh) |
| Phi thuyền | Giữ | | |

### 5. Chuỗi truyền động (m tim 30 mm)

```
H (con lắc dưới chân vít, trong lồng tháp)
 └ g_t1b 16T → g_main 32T ── s_main đứng (tâm tháp)
     ├ VÍT XOẮN (output rotate, gắn s_main, ly hợp 6–44)
     ├ [đỉnh] g_crown 15T → g_cx1 15T → g_cx2 10T → g_arm 20T → 5 vòng hỗn thiên nghi (motions tỉ lệ ×1, ×−0,5, ×0,25…) (ly hợp 0–46)
     ├ [chân] g_bp 24T → VÀNH CHÂN THÁP g_tr 160T (ring) → 4 × g_ob 24T (chân obelisk, output) (ly hợp 4–40)
     ├ 3 bevel → s_b1, s_b2, s_b3 (dọc 3 cầu) → bevel ở đảo → g_isl1..3 30T (+ g_isl1b 18T đảo sau-trái) (output, 10–40)
     └ bevel → s_face ngang → g_face 72T (bánh nan mặt đá, output, 8–44)
```

### 6. Dòng thời gian riêng
0–10 đảo chính trồi · 6–16 3 đảo vệ tinh bay vào vị trí (translate) · 10–18 cầu hạ xuống · 0–46 hỗn thiên nghi quay · 6–44 vít xoắn · 46–48 dừng.

### 7. Ruling
- Đảo vệ tinh nối với đảo chính bằng trục dọc cầu — không thể có bánh "quay một mình" trên đảo — đúng luật 0 trang trí.

---

## E1-B — Đại Đô Thị Xoáy Ốc `Eryndor` Toàn Cảnh (`eryndor-spiral-city`)

**Concept:** `concept_house_e1_eryndor_spiral_city_{real,clockwork}_hero.jpg` (1376×768).
**Canon (RO):** #13 Eryndor (thị trấn cổ trên đỉnh đá vôi > 1.600 m, quanh năm sương muối), #499 tháp bazan, #454 Giáo đoàn Áo bạc. Project id 1926.
**Chống spoil / cấm:** không Tenka, không thiên thạch đen, không 12 pháp sư. Tháp đồng hồ: **dùng lại `eryndor_parts.build_*` (P0), import chỉ-đọc**.

### 1. Tỷ lệ & kích thước bao
Mốc: tháp P0 cao 26 m ≈ 255 px → **0,089 m/px**.

| Mốc | m |
|---|---|
| Bệ đá vuông có gờ 2 lớp | 64 × 64, cao 5 |
| Vành 1 (ngoài): tường vòm cuốn | Ø 50, cao 6 |
| Kênh băng giữa vành 1–2 | rộng 4, 3 cầu vòm nhỏ |
| Vành 2 | Ø 34, +6 |
| Vành 3 | Ø 20, +5 |
| Đồi tuyết đỉnh + bệ tháp tròn | Ø 14 / Ø 10, z 22 |
| Tháp Eryndor P0 | 26 m, đỉnh **z ≈ 48** |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Bệ đá vuông + gờ chỉ | 1 | `K.add_beveled_box` |
| Tường vòm cuốn 3 vành | 3 | `MB.add_pierced_arched_rotunda_tier` |
| Đường dốc xoắn nối các vành + lan can | 1 hệ | quét xoắn |
| Kênh băng + 3 cầu vòm | 1 + 3 | tấm băng + `K.add_stone_arch_bridge_or_gate` |
| Cổng/lối vào chính mặt trước | 1 | khoét vòm |
| Nhà khung gỗ mái tuyết, cửa sổ sáng ấm | ~26 | instance 2 mẫu nặn (A, B) + scale/xoay |
| Đèn đường | ~20 | instance |
| Thông phủ tuyết (vòng ngoài + các vành) | ~45 | instance mẫu nặn |
| Đồi tuyết đỉnh | 1 | `MB.build_hi_res_cutaway_terrain_mesh` |
| Tháp đồng hồ thiên văn | 1 | `eryndor_parts.build_*` (bỏ vách đá, bỏ tĩnh thất, LOD) |

### 3. Chi tiết nặn TRELLIS.2 (3)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Thông phủ tuyết | 768×1152 | 45 | 6k |
| Nhà khung gỗ 2 tầng mái dốc phủ tuyết, cửa sổ vàng ấm (mẫu A) | 1024×1024 | ~14 | 8k |
| Nhà khung gỗ 3 tầng đầu hồi nhọn (mẫu B) | 768×1152 | ~12 | 8k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Bệ | Khuôn vuông | Khối đá đặc | **Khung thép hở** (trụ góc + thanh ngang 2 tầng), lộ đoàn bánh răng + ống đồng 4 mặt |
| 3 vành phố | Dáng, nhà (mái đồng đỏ) | Tuyết | Vành **quay chậm ngược chiều nhau** trên vành răng giấu dưới |
| Kênh băng | Lối | Băng | Máng kim loại có gờ |
| Đồi đỉnh | | Tuyết đá | **Chồng 3 bánh răng lớn** lộ quanh bệ tháp |
| Tháp | Dáng P0 | | Vật liệu cơ khí P0 (xanh thép + đồng), mặt đồng hồ có kim chạy |
| Thông | Vị trí | | Đồng đỏ |

### 5. Chuỗi truyền động (m tim 50 mm như P0, m vành 80 mm)

```
H (con lắc trong lõi đồi, dưới tháp)
 └ g_t1b 16T → g_main 40T ── s_main đứng (tâm thành phố)
     ├ [tháp] g_dial 20T → g_d2 60T → kim mặt đồng hồ (motions, ly hợp 0–46, kim chạm XII ở nhịp 46)
     ├ [đồi] g_h1 24T → 3 bánh đồi g_hill1..3 96T/80T/64T (s_h1..s_h3 song song, output, 6–40)
     ├ [vành] bevel → s_lay ngang dưới vành → pinion g_rp1/g_rp2/g_rp3 20T
     │       → VÀNH 1 g_ring1 300T (+, 8–40) · VÀNH 2 qua g_idl đảo chiều g_ring2 220T (−, 12–40) · VÀNH 3 g_ring3 140T (+, 16–40)
     └ [bệ] bevel → 4 trục ngang s_e1..s_e4 dọc 4 cạnh khung → mỗi cạnh 2 cụm (g 56T + g 32T) = 8 cụm, 16 bánh (output, 10–44)
```

### 6. Dòng thời gian riêng
0–10 khung bệ dựng · 6–24 vành 1→3 trồi lên theo bậc · 18–26 tháp trồi trên đồi · 8–40 ba vành quay · 0–46 kim đồng hồ chạy, **chạm XII ở nhịp 46** · 46–48 dừng.

### 7. Ruling
- Tháp dùng lại P0 nhưng **bỏ vách đá vôi, tĩnh thất, chi tiết nặn trong** và decimate các mesh nặn P0 còn ×0,4 — ngân sách 600k cho cả thành phố — cái giá: tháp kém chi tiết hơn P0 khi soi gần.
- Mỗi vành đứng trên **ống lồng riêng** đồng trục s_main (`s_v1..s_v3`).

---

## E2 — Đại Thụ Dầu Rái, Nhà Trong Vách Đá & Suối 7 Phiến Đá Sừng `Nam Bộ` (`singularity-nam-bo-forest`)

**Concept:** `concept_house_e2_nambo_wild_cavern_{real,clockwork}_hero.jpg` (1376×768).
**Canon (RO):** #18 An Nam (rừng già đại ngàn và rừng tràm ngập nước phương Nam, năm 2000–2008). Project id 1927.
**Chống spoil / cấm:** không Hokabe Pha, không cáo mẹ tai sứt, không Ông Chí, không thiên thạch xanh lá. "Nhà trong vách đá" = **lòng hang có sàn phẳng + bậc đá** đúng concept; concept không vẽ nhà, **không tự thêm nhà**.

### 1. Tỷ lệ & kích thước bao
Mốc: vòm hang cao 8 m ≈ 160 px → **0,05 m/px**.

| Mốc | m |
|---|---|
| Khối sa bàn (mặt cắt lớp đất 4 m) | 44 × 34 |
| Vách đá vôi sau + trái | cao 18 |
| Núi đá vôi nền | 4 đỉnh, cao 28–32 |
| Cây dầu rái | thân Ø 2,4, rễ bạnh Ø 9, cao 30, tán Ø 20 |
| Hang | miệng rộng 12, cao 8, sâu 8; ~14 nhũ đá |
| Suối | rộng 6, thác bậc 1,2 |
| 7 phiến đá sừng | dài 2,5, cong vểnh 1 đầu |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Khối đất cắt lớp | 1 | `K.build_cutaway_geological_mesh` |
| Vách đá vôi rêu + khoét hang | 1 | `MB.build_hi_res_cutaway_terrain_mesh` + boolean |
| Nhũ đá (trần hang) | 14 | nón biến dạng |
| Sàn hang + bậc đá | 1 | `box` + bậc |
| Suối + thác nhỏ + đá cuội lòng suối | 1 | nước + rải cuội instance |
| Núi đá vôi nền | 4 | `MB.add_craggy_megalith` |
| Dây leo rủ | ~20 | đường cong ống |
| Ráy lá to, dương xỉ, lan tím | ~30 | instance mẫu nặn |
| Cây rừng nền | ~10 | instance mẫu nặn |

### 3. Chi tiết nặn TRELLIS.2 (4)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Cây dầu rái cổ thụ rễ bạnh (cả tán) | 768×1152 | 1 | 120k |
| Phiến đá sừng đen nhẵn cong | 1152×768 | 7 (xoay/scale) | 3k |
| Bụi ráy lá to + dương xỉ + lan tím | 1024×1024 | ~30 | 6k |
| Cây rừng nhiệt đới tán xanh (nền) | 1024×1024 | ~10 | 12k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Vách + núi nền | Dáng | Đá vôi | Khối đa diện kim loại tán đinh |
| Cây dầu | Tán xanh, dáng | Vỏ gỗ thân | Thân bọc **đai kim loại tán đinh** |
| Nhũ đá | Vị trí | Đá | **6 mũi khoan xoắn** (quay) + 8 nón tĩnh |
| Lòng hang | Sàn, ánh sáng | | 2 cột đồng chạm + **2 bánh răng đứng** (trái, phải) |
| Vách trái | | | **1 bánh lớn nửa chìm** trong vách |
| Đáy cắt lớp đất | | Lớp đất | **Hộp khung thép** 2 mặt lộ đoàn bánh + ống đồng |
| Suối, đá sừng, cây bụi | Giữ (đá sừng thành kim loại tối) | | |

### 5. Chuỗi truyền động (m tim 30 mm)

```
H (con lắc trong khung đáy, góc trước-trái, nhìn qua ô)
 └ g_t1b 16T → g_main 32T ── s_main ngang dọc mặt trước khung đáy
     ├ cụm đáy trái: g_a1 48T → g_a2 30T → g_a3 40T (output, 4–40)
     ├ cụm đáy phải (qua s_main dài): g_b1 48T → g_b2 24T → g_b3 36T (output, 8–40)
     ├ bevel → s_cave đứng (sau vách hang)
     │     s_cave: g_cv1 40T (bánh đứng hang trái, output) · bevel → g_cv2 40T (hang phải, output) (12–42)
     │     s_cave đỉnh: g_dsun 36T → 6 × g_drill 12T (6 mũi khoan, output, 16–44)
     └ bevel → s_cliff → g_cliff 80T (bánh vách trái, output, 6–44)
```

### 6. Dòng thời gian riêng
0–8 khung đáy trồi · 4–16 vách và núi trồi · 10–20 cây dầu mọc (scale Z từ gốc) · 16–44 mũi khoan quay · 46–48 dừng.

### 7. Ruling
- Không có nhà dựng riêng — concept chỉ có lòng hang — anh muốn có nhà thì bổ sung concept.

---

## E3 — Đền Thần Đạo Ngoại Ô `Kyoto` Của Miyamoto Okita (`singularity-kyoto-sanctuary`)

**Concept:** real 1024×1024 · clockwork 1376×768.
**Canon (RO):** #20 Kyoto (đền Thần đạo ngoại ô của Thần chủ Yoshida Kaito nuôi dạy Miyamoto Okita và Okita Souji, thời Mạc mạt), #547 sông Kamo, #548 núi Hiei. Project id 1928.
**Chống spoil / cấm:** không nhân vật, không "thần đồng mắt đỏ", không kiếm, thuyền trống, không thúng hồng.

### 1. Tỷ lệ & kích thước bao
Mốc: torii cao 6,6 m ≈ 220 px → **0,03 m/px**.

| Mốc | m |
|---|---|
| Sa bàn (tường kè đá + lớp đất cắt 2 m) | 28 × 28; sân trên z 6 |
| Bái điện (irimoya + karahafu, hiên gỗ) | 14 × 9, nóc z 16 |
| Tháp 5 tầng (đồi sau) | cao 11 + chóp sorin 3, đỉnh z ≈ 24 |
| Đồi rêu sau | cao 12 |
| Torii đỏ + shimenawa | 6,6 × 6 |
| Cầu thang đá trái | 14 bậc |
| Sông trước-phải | rộng 5; cầu cong đỏ nhịp 4 |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Tường kè đá xếp + lớp đất cắt | 1 | khối đá lặp + `K.build_cutaway_geological_mesh` |
| Sân sỏi + đường lát đá | 1 | tấm + rải |
| Bái điện: nền đá, sàn hiên gỗ, cột, vách shoji | 1 | code (`box`, cột) |
| Mái bái điện | 1 | mesh nặn |
| Tháp 5 tầng | 1 | mesh nặn |
| Torii + dây shimenawa + 4 tua giấy | 1 | code |
| Chōzuya (mái tre, bồn đá) | 1 | code |
| Lầu chuông nhỏ (cạnh bái điện) | 1 | code + mái dùng mẫu thu nhỏ |
| Đèn đá tōrō | 5 | mesh nặn |
| Cây phong đỏ cổ trên mỏm đá | 1 | mesh nặn |
| Tre | 3 cụm ~40 cây | ống + thẻ lá |
| Đồi rêu sau + bậc lên tháp | 1 | `MB.build_hi_res_cutaway_terrain_mesh` |
| Sông + đá bờ, cầu cong đỏ, thuyền mui gỗ | 1 · 1 · 1 | nước + code |

### 3. Chi tiết nặn TRELLIS.2 (4)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Mái bái điện irimoya có đầu hồi karahafu viền vàng | 1152×768 | 1 | 80k |
| Tháp gỗ 5 tầng mái ngói | 640×1344 | 1 | 60k |
| Cây phong đỏ cổ thụ trên mỏm đá | 1024×1024 | 1 | 60k |
| Đèn đá tōrō | 768×1152 | 5 | 4k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Bái điện, tháp, torii, chōzuya, lầu chuông, cây phong, cầu đỏ, thuyền | Giữ | | **2 bánh răng hoa thị** giữa cột mặt trước bái điện |
| Tường kè + lớp đất | | Đá xếp | **Hộp thép đen tán đinh**; mặt trái lộ 3 bánh lớn + ống đồng; mặt phải (sau sông) lộ 4 bánh |
| Sông | Lối | Nước | **3 lớp sóng đồng vàng** gợn |
| Đồi rêu sau | | Đồi | Bệ cao bậc thang + thang thứ 2 lên tháp (phải) như concept cơ khí |
| Tre | Vị trí | | Tre đồng |
| Thuyền | | | Bánh lệch tâm dưới thuyền (thuyền nhún) |

### 5. Chuỗi truyền động (m tim 25 mm)

```
H (con lắc trong khoang trái, nhìn thấy qua ô)
 └ g_t1b 16T → g_main 32T ── s_main ngang (dưới sân, trái → phải)
     ├ cụm trái: g_l1 72T → g_l2 40T → g_l3 56T (output, 4–40)
     ├ trục đứng s_hall → g_h1 30T + g_h2 30T (2 hoa thị bái điện, output, 10–42)
     └ cụm phải: g_r1 48T → g_r2 32T → g_r3 40T → g_r4 24T (output, 8–44)
 con lắc ── tay quay (motions `by: "pendulum"`): 3 lớp sóng dịch ngang ±0,4 m (scale 0,05 m/độ, lệch dấu xen kẽ) + thuyền nhún ±0,2 m
```

### 6. Dòng thời gian riêng
0–10 hộp thép trồi · 6–18 bái điện, tháp, torii trồi lần lượt · sóng và thuyền nhún theo nhịp con lắc suốt cả 2 clip (sin chu kỳ 2 nhịp nên idle không giật) · 46–48 bánh răng dừng.

### 7. Ruling
- Bỏ đồi rêu sau ở bản cơ khí — concept cơ khí không có đồi — tháp đứng trên bệ bậc thang.
- Tháp nhìn nhỏ so với bái điện (concept phối cảnh) → giữ tỉ lệ concept, không phóng to theo thực tế.
