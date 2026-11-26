# Wave 3 — Ấn Độ, Hy Lạp & Celtic 1 (E4-A · E4-B · E5 · E6) — Thiết kế bản thật & bản cơ khí

> Khuôn chung: [`implementation_plan.md` mục 0](implementation_plan.md). Quy ước đo và mã kit như [`wave1_design.md`](wave1_design.md) phần đầu.

---

## E4-A — Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con `Kalyan – Dona` (`singularity-ganges-kalyan`)

**Concept:** `concept_house_e4a_kalyan_forge_{real,clockwork}_hero.jpg` (1376×768).
**Canon (RO):** #408 Thợ rèn Kalyan (tiện dân Dalit bãi lầy hạ lưu sông Hằng ~300 TCN, bí thuật thép nồi kín Ukku/Wootz, nồi thứ 7 bọc sáp chìm dưới bùn hồ mặn), #120 Dona Heracles, #52 Suryananda. Project id 1929.
**Chống spoil / cấm:** không Kalyan, không Dona, không chuông đất nung đeo hông (đạo cụ nhân vật), **không hộp sắt dưới chân đe**, không mảnh thiên thạch Vàng, không Đá Vàng. Lửa lò đúng concept (emission lửa, không phải đá).

### 1. Tỷ lệ & kích thước bao
Mốc: thuyền gỗ 4,5 m ≈ 295 px → **0,015 m/px**.

| Mốc | m |
|---|---|
| Nền đất + kè đá (chữ L, góc trước cắt bậc xuống bến) | 17 × 13, cao 1,8 trên mặt nước |
| Lán trái / lán phải (cột gỗ, tường đất nứt, mái tranh) | 8 × 4 mỗi lán, cột 3, nóc 4,6 |
| Cây me | thân Ø 1,6, cao 14, tán Ø 16 (concept cắt khung trên) |
| Đe sắt trên gốc cây cụt | gốc Ø 1,2 cao 0,8 |
| Lò nồi kín Ukku vòm đất | Ø 2,2, cao 2,3, trên nền gạch tròn Ø 3,6 |
| Máng tôi thép bằng đá | 1,8 × 0,9 × 0,8 |
| Cầu thang xuống bến | trái 8 bậc, phải 6 bậc |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Nền đất + kè đá xếp + mặt cắt | 1 | `box` + khối đá lặp |
| Sàn đá lát | 1 | tấm lát |
| Lán: cột gỗ, xà, giằng chéo, tường đất sét nứt | 2 | code (`box`, normal map vết nứt) |
| Mái tranh | 2 | mesh nặn |
| Giá binh khí (gươm, giáo) | 4 | code |
| Dụng cụ treo tường (kìm, búa) | ~10 | code nhỏ |
| Nồi, vò đất nung | ~14 | `lathe` instance |
| Khúc gỗ đẽo làm ghế | 3 | `lathe` |
| Đe trên gốc cây | 1 | mesh nặn |
| Lò vòm Ukku + cửa lò + lửa + nền gạch | 1 | `lathe` + gạch + emission |
| Kìm, búa trên nền lò | 1 bộ | code |
| Máng tôi | 1 | `box` khoét |
| Cầu thang + bến nước + thuyền + dây buộc | 2 · 1 · 1 | code |
| Cây me | 1 | mesh nặn |

### 3. Chi tiết nặn TRELLIS.2 (4)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Cây me cổ thụ (thân xoắn + tán) | 1024×1024 | 1 | 150k |
| Tấm mái tranh dày có xà lộ | 1152×768 | 2 | 30k |
| Đe sắt trên gốc cây cụt rễ bạnh | 1024×1024 | 1 | 30k |
| Giá gỗ cắm gươm cong, giáo | 768×1152 | 4 | 8k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Nền | Dáng chữ L, bậc | Đất + đá | **Hộp thép tán đinh**; khoang trái lộ 3 bánh, khoang phải lộ 4 bánh |
| Lán | Dáng | Cột gỗ, tường đất | Cột ống thép có đai; vách **cửa chớp kim loại**; mái tranh thành thanh đồng mảnh |
| Cây me | Tán lá | Vỏ thân | Thân bọc tấm đồng tán đinh, chân rễ thép |
| Gốc cây / đe | Đe | | Hộp cơ cấu dưới đe (lò xo + bánh) + **búa máy tay đòn** bên phải đe |
| Lò | Dáng vòm, lửa | Đất | Vòm đồng tán đinh, trong có **chồng nồi nấu xoay** |
| Máng, thuyền, binh khí, nồi | Giữ | | |

### 5. Chuỗi truyền động (m tim 12 mm, m khoang 20 mm)

```
H (con lắc trong khoang trái)
 └ g_t1b 16T → g_main 32T ── s_main ngang dưới sàn (trái → phải)
     ├ khoang trái: g_k1 60T → g_k2 44T → g_k3 52T (output, 4–40)
     ├ gốc cây: bevel → s_anvil đứng → g_av 24T → trống cam cd_hammer
     │          (pins 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40) → búa máy (`by: cd_hammer.lift`, nhấc 25°, rơi gõ đe)
     ├ khoang phải: g_p1 56T → g_p2 36T → g_p3 48T → g_p4 30T (output, 8–44)
     └ g_p4 → bevel → s_pot đứng → chồng nồi trong lò (output rotate, 10–44)
```

### 6. Dòng thời gian riêng
0–8 hộp nền trồi · 4–14 hai lán trồi, mái hạ · 8–16 thân cây mọc · 18–40 búa máy gõ 12 nhát · 10–44 chồng nồi quay · 46–48 dừng.

### 7. Ruling
- Tán me cắt khung ở concept → em đặt tán Ø 16, cao 14, không cao hơn — cái giá: chỉ cần scale tán.
- 12 nhát búa không gắn ý nghĩa canon (không nhắc nồi số 7).

---

## E4-B — Quần Phong Tuyết Sơn `Meru` & Cung Điện Vệ Đà (`singularity-mount-meru`)

**Concept:** real 1024×1024 · clockwork 1376×768.
**Canon (RO):** #332 Núi Meru (đỉnh thiêng, nơi Dona chịu khảo nghiệm). Project id 1930.
**Chống spoil / cấm:** **không** chư thần Deva, **không** ngai sen đá, không Diệt Thần Tiễn, không Đá Vàng, không mây sấm sét vàng (các thứ này là sự kiện Quyển 3). Chỉ kiến trúc + núi tuyết.

### 1. Tỷ lệ & kích thước bao
Mốc: shikhara chính cao 18 m ≈ 200 px → **0,08 m/px**.

| Mốc | m |
|---|---|
| Khối núi | 56 × 56, đỉnh tuyết sau z 70 |
| Cung điện đỉnh (đặt trên bậc) | nền z 48, 24 × 18; shikhara chính đỉnh **z ≈ 72** |
| Cụm đền bậc trái | nền z 30, 12 × 9, 4 shikhara |
| Miếu thấp trước-phải | nền z 18, 1 shikhara cao 6 |
| Cầu thang zíc zắc | 4 đoạn + 3 chiếu nghỉ, rộng 2,4 |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Núi tuyết nhiều đỉnh, vách đá lộ | 1 | `MB.build_hi_res_cutaway_terrain_mesh` + `add_craggy_megalith` |
| Bệ đền 3 cụm + lan can chạm | 3 | `box` + lan can lặp |
| Shikhara (chính 1, phụ ~11) | 12 | mesh nặn 1 mẫu, scale 0,4–1 |
| Chhatri vòm trên cột | 8 | mesh nặn |
| Mandapa cửa cột chạm | 4 | mesh nặn |
| Vòm tròn nhỏ (amalaka) | 5 | `MB.add_ribbed_hemispherical_dome` |
| Cầu thang zíc zắc + lan can | 4 đoạn | bậc lặp |

### 3. Chi tiết nặn TRELLIS.2 (3)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Tháp shikhara Nagara sa thạch vàng chạm nhiều tầng | 640×1344 | 12 | 30k (chính 60k) |
| Chhatri vòm trên 4 cột chạm | 768×1152 | 8 | 8k |
| Mandapa cửa cột chạm vàng | 1152×768 | 4 | 20k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Núi | Dáng các đỉnh | Đá + tuyết | Khối **thép đa diện** sáng |
| Đáy | | Mặt cắt núi | **Hộp thép** 2 khoang lộ **chồng bánh nằm** + ống đồng; **bánh đà nằm** ở giữa đáy |
| Cụm đền trái | Đền | Bậc đá | Đặt trên **giàn cắt kéo** (nâng bằng vít me) |
| Sườn núi dọc thang | Thang | | 2 bánh lớn trên sườn |
| Miếu thấp | Miếu | Bệ đá | Đứng trên **chồng đĩa xoay** |
| Trước bệ | | | **Tủ kính bát giác** có mặt số |
| Cung điện đỉnh | Giữ (vàng) | | |

### 5. Chuỗi truyền động (m tim 40 mm, m bánh nằm 60 mm)

```
H (con lắc trong lõi núi, sau tủ kính)
 └ g_t1b 16T → g_main 32T ── s_main đứng (sau tủ kính)
     ├ g_dial 40T (mặt số tủ kính, output, 0–46)
     ├ [đáy] g_fw 20T → bánh đà nằm g_fly 80T (output, 2–44)
     ├ [đáy] 2 chồng bánh nằm: g_sl1 72T/g_sl2 60T (khoang trái) · g_sr1 72T/g_sr2 60T (khoang phải) (output, 6–40)
     ├ bevel → s_lift ngang trái → g_lf 20T → trục vít me ls_lift (pitch 40 mm, lift 4 000 mm, nhịp 6–22) → giàn cắt kéo
     ├ bevel → s_shrine phải → g_sh 24T → chồng đĩa miếu g_tt 72T (output, 10–44)
     └ trục đứng s_slope (theo sườn) → g_sp1 64T → g_sp2 48T (2 bánh sườn, output, 12–42)
```

### 6. Dòng thời gian riêng
0–10 hộp đáy + núi trồi · 6–22 giàn cắt kéo nâng cụm đền trái 4 m · 10–20 cung điện đỉnh trồi · 10–44 miếu thấp xoay · 46–48 dừng.

### 7. Ruling
- Giàn cắt kéo: khớp tay đòn tính từ `ls_lift` (motions `translate` cho bàn nâng, `rotate` cho các tay đòn theo hình học cắt kéo, viết trong `<s>_mechanism_parts.py`).

---

## E5 — Học Viện Đảo `Samos` & Đỉnh Đại Điện Vòm Vàng `Olympus` (`singularity-samos-olympus`)

**Concept:** `concept_house_e5_olympus_samos_{real,clockwork}_hero.jpg` (1024×1024).
**Canon (RO):** #67 Olympus (Học viện Olympus ~800 TCN, nơi Fiora & Tom chọn giữa Việc 1 và Việc 2), #88 Tartarus. Project id 2 (có sẵn).
**Có sẵn:** `monuments/assemble_samos_olympus.py` (1.767 dòng, concept cũ) đã đăng ký `SLUG_TO_SCRIPT`. **Viết lại** theo concept đã khoá: tách hàm sang `singularity_samos_olympus_parts.py`, script cũ thành lớp lắp.
**Chống spoil / cấm:** tượng vàng chỉ là tượng thần chung chung đúng concept (1 tượng cầm đinh ba, 1 tượng cầm giáo, 2 tượng cạnh thang), **không** tạc Fiora, Tom, Zeus; **không** Diệt Thần Tiễn, không cung tên.

### 1. Tỷ lệ & kích thước bao
Mốc: mặt tiền đại điện 11,5 m ≈ 165 px → **0,07 m/px**.

| Mốc | m |
|---|---|
| Bệ nước lục giác | Ø 60 (đỉnh-đỉnh), dày 2 |
| Vách cẩm thạch trắng | cao 40 |
| Đại điện đỉnh (peristyle) | 18 × 28, cột 9, trán tường phù điêu; vòm vàng Ø 10 đặt trên cella, đỉnh **z ≈ 64** |
| Rotunda trái | Ø 9, cửa vòm cuốn, vòm bạc |
| Exedra vòng cột chữ U | Ø 23, ~26 cột, sàn khảm mặt trời 16 tia |
| Đài phun có tượng | Ø 4 |
| Cây ô liu hoa tím | trên bệ tròn khắc vân chìa khoá Hy Lạp Ø 6 |
| Thang lớn giữa + thang phải dài | 2 |
| Thác | 6 |
| Thuyền trireme | 14 m |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Bệ lục giác + nước + viền khắc | 1 | `prism` 6 cạnh + nước |
| Vách cẩm thạch | 1 | `MB.build_hi_res_cutaway_terrain_mesh` |
| Đại điện: bậc nền, cột dorian/ionic, trán tường, mái | 1 | `MB.add_fluted_classical_column` + `box` |
| Vòm vàng đại điện | 1 | `MB.add_ribbed_hemispherical_dome` |
| Rotunda trái | 1 | `MB.add_pierced_arched_rotunda_tier` + dome |
| Exedra vòng cột + sàn khảm | 1 | cột instance + tấm khảm (texture) |
| Đài phun | 1 | `lathe` |
| Lư lửa đồng | 10 | `lathe` + lửa |
| Tượng vàng | 4 | mesh nặn (2 mẫu) |
| Thang + lan can | 2 | bậc lặp |
| Thác | 6 | tấm nước |
| Cây ô liu + bệ | 1 | mesh nặn + `prism` |
| Trireme | 1 | mesh nặn |

### 3. Chi tiết nặn TRELLIS.2 (4)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Tượng thần vàng cầm đinh ba (dùng chung cho tượng cạnh thang) | 768×1152 | 3 | 25k |
| Cây ô liu cổ thụ hoa tím | 1024×1024 | 1 | 80k |
| Trireme gỗ buồm vuông, hàng mái chèo | 1152×768 | 1 | 50k |
| Phù điêu trán tường tam giác | 1152×768 | 1 | 40k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Vách | Dáng | Cẩm thạch | **Thép đa diện** |
| Dưới các nền | | Khối đá dưới exedra, rotunda | **Giàn cắt kéo** + **3 trục vít me ngang** nâng exedra |
| Thác | Dòng nước kính | | **4 bánh xe nước** ở 4 cửa thác |
| Nước | | Mặt nước | Kính + **dải sóng vàng** uốn |
| Trán tường | | Phù điêu | **3 bánh răng** trong tam giác |
| Vòm vàng | Dáng | Vỏ đặc | Vòm lưới vàng kính (cố định) |
| Thang phải | | | Thanh răng + 2 bánh dẫn dọc má thang |
| Trireme | | | Mái chèo đung đưa |
| Tượng, lư, cây (lá tím), exedra, rotunda | Giữ | | |

### 5. Chuỗi truyền động (m tim 40 mm)

```
H (con lắc trong lõi vách, sau thác giữa)
 └ g_t1b 16T → g_main 32T ── s_main ngang (dưới exedra)
     ├ 3 × g_ls 24T → 3 trục vít me ls_ex1..3 (pitch 30 mm, lift 2 000 mm, nhịp 4–16) → giàn cắt kéo exedra
     ├ bevel → s_wheels (dọc chân vách) → 4 × g_ww 60T (bánh xe nước, output, 6–44)
     ├ trục đứng s_temple → g_ped1 36T → g_ped2 24T → g_ped3 36T (trán tường, output, 10–42)
     └ bevel → s_stair (dọc thang phải) → g_st1 30T, g_st2 30T (output, 8–40)
 con lắc ── tay quay: mái chèo trireme (motions `by: "pendulum"`, quay quanh cọc chèo ±12°)
```

### 6. Dòng thời gian riêng
0–10 bệ + vách trồi · 4–16 exedra nâng 2 m · 10–22 đại điện, rotunda trồi · 6–44 bánh xe nước quay · mái chèo đung đưa suốt 2 clip · 46–48 dừng.

### 7. Ruling
- Viết lại script có sẵn thay vì vá — concept khoá khác bản cũ — cái giá: mất các mảnh nặn cũ không còn hợp (lưu `_archive`).

---

## E6 — Vịnh Biển Bão, Cầu Vòm & Pháo Đài Bóng Tối `Dún Scáith` (`singularity-dun-scaith`)

**Concept:** `concept_house_e6_dun_scaith_{real,clockwork}_hero.jpg` (1376×768).
**Canon (RO):** #357 Dún Scáith (pháo đài bóng tối trên vách đá băng giá Xứ Bóng Tối, ~1000 TCN, do Scáthach #61 cai quản; nơi Tom, Cú Chulainn, Ferdiad, Noise khổ luyện), #62 Morghan. Project id 1931.
**Chống spoil / cấm & Quyết định Tác giả đã chốt:** **BẮT BUỘC GIỮ ngọn giáo đỏ (`Gáe Bulg`) cắm giữa sân lễ đài kèm dải lụa/xoáy xanh tím dưới chân giáo** ở cả Bản Thật và Bản Cơ Khí (Tác giả chủ đích đặt vào để làm bối cảnh quay phim, miễn trừ khỏi lệnh cấm vũ khí L4). Không đặt nhân vật, cờ không vẽ huy hiệu nhân vật. Xoáy xanh tím ở tâm mặt số bản cơ khí và vòng cổ ngữ xanh tím trong 2 hốc bánh răng sườn đảo: emission ≤ 0,5.

### 1. Tỷ lệ & kích thước bao
Mốc: cổng sắt nhà cổng cao 3,5 m ≈ 55 px → **0,063 m/px**.

| Mốc | m |
|---|---|
| Bệ biển (mặt cắt nước) | 68 × 46 |
| Khối vách bazan trái | 22 × 24, cao 19 |
| Khối vách bazan phải | 34 × 30, cao 18 |
| Nhà cổng 2 tháp vuông | cao 12 / 14 |
| Cầu vòm đá 1 nhịp + đoạn cầu rút | nhịp 14; cầu rút 5 m, khung giá treo cao 6 |
| Sân pháo đài | 18 × 14, z 18 |
| 3 tháp tròn mái nón | Ø 4, cao 12 |
| Lâu đài chính cửa Gothic, 5 chóp nón | đỉnh **z ≈ 44** |
| Cầu thang cong ôm vách xuống biển | 1, ~60 bậc |
| Thuyền dài | 5 m |

### 2. Danh mục bộ phận

| Bộ phận | SL | Cách dựng |
|---|---|---|
| Cột bazan lục giác (2 khối vách) | ~500 | `prism` 6 cạnh instance, cao ngẫu nhiên theo seed |
| Mặt cỏ + thạch nam tím (khối trái) | 1 | tấm + rải |
| Nhà cổng 2 tháp + cổng sắt | 1 | mesh nặn |
| Cầu vòm đá | 1 | `K.add_stone_arch_bridge_or_gate` |
| Cầu rút + khung giá treo + 2 xích | 1 | code |
| Tường thành răng cưa + lối đi | 1 hệ | `box` lặp |
| Tháp tròn mái nón | 3 | `prism` 16 cạnh + nón |
| Lâu đài chính | 1 | mesh nặn |
| Cờ đuôi nheo + cán | 4 | code |
| Lư lửa | 6 | `lathe` + lửa |
| Bàn thờ tròn + giáo đỏ | 1 | `lathe` + code |
| Cầu thang cong ôm vách | 1 | bậc theo spline |
| Biển động + bọt | 1 | `K.build_rippled_water_material` |
| Thuyền dài | 1 | mesh nặn |

### 3. Chi tiết nặn TRELLIS.2 (3)

| Chi tiết | Khổ | Bản | Tam giác |
|---|---|---|---|
| Lâu đài chính cửa Gothic nhiều chóp nón | 768×1152 | 1 | 120k |
| Nhà cổng 2 tháp vuông răng cưa có cổng sắt | 1024×1024 | 1 | 60k |
| Thuyền dài buồm sọc, khiên mạn | 1152×768 | 1 | 30k |

### 4. Bản cơ khí — Giữ / Bỏ / Thêm

| Vùng | Giữ | Bỏ | Thêm |
|---|---|---|---|
| Cột bazan | Dáng lục giác | Đá | Lăng trụ kim loại sắt/đồng |
| Mặt bên 2 khối vách | | Cột đặc | **Hốc cửa chữ nhật có 2 cánh cửa chớp thép mở sang 2 bên**: trái 6 bánh + vòng số rune xanh tím; phải 4 bánh + vòng số rune xanh tím (chuẩn bản chốt `v10`) |
| Nhà cổng | Dáng | | **Tời trống** kéo cầu rút |
| Cầu vòm | Dáng | | 3 bánh trong lòng vòm |
| Sân | Lư, giáo | Bàn thờ đá | **Mặt số 3 vành đồng tâm** quay, xoáy xanh ở tâm |
| Lâu đài | Dáng, mái nón vàng | | **Bánh răng ở cửa sổ hoa hồng**; 1 ô lộ bánh ở tháp tròn phải |
| Biển | Lối | Nước | **Dải sóng thép uốn** + hàng 6 bánh dưới sóng |
| Thuyền | Giữ | | |

### 5. Chuỗi truyền động (m tim 40 mm)

```
H (con lắc trong khối vách phải, sau cửa sổ phải)
 └ g_t1b 16T → g_main 32T ── s_main đứng (dưới sân)
     ├ 3 vành mặt số: g_ad1 200T (+) · g_ad2 150T (−, qua g_idl) · g_ad3 100T (+) qua pinion 20T (output, 6–44)
     ├ g_rose 48T qua trục đứng s_keep (cửa sổ hoa hồng, output, 10–42) + g_twr 36T (tháp tròn phải, output)
     ├ cửa sổ phải: g_wr1..4 56/40/48/32T (output, 4–40)
     ├ bevel → s_bridge (dọc cầu, sang khối trái) → g_br1..3 30/24/30T (lòng vòm, output, 8–40)
     │     → bevel ở nhà cổng → g_winch 40T → hinge h_draw (max_deg 75, cầu rút hạ 75° → nằm ngang, nhịp 8–18)
     │     → cửa sổ trái: g_wl1..6 (60/40/50/36/44/30T, output, 12–44)
     └ bevel → s_sea ngang (dưới biển, dọc mặt trước) → 6 × g_sea 40T (output, 4–44)
 con lắc ── tay quay: dải sóng thép nhấp nhô ±0,3 m (motions `by: "pendulum"`, lệch pha), thuyền nhún ±0,15 m
```

### 6. Dòng thời gian riêng
0–10 hai khối vách trồi · 6–20 nhà cổng, pháo đài trồi · 8–18 cầu rút hạ từ dựng đứng xuống nằm ngang · 6–44 mặt số sân quay · sóng nhấp nhô suốt · 46–48 dừng.

### 7. Ruling
- Cầu rút **hạ xuống** trong `assemble` (dựng đứng → nằm), idle giữ nằm — hinge tăng đơn điệu, hợp `abs(góc)` của động cơ.
- **Tác giả đã chốt giữ cố định ngọn giáo đỏ (`Gáe Bulg`) và xoáy xanh tím giữa sân lễ đài** để phục vụ quay phim bối cảnh (tuyệt đối không bỏ ở vòng `CMP`).
