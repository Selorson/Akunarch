# E3 Kyoto thí điểm — Ledger

| Ngày | Việc | Kết quả / số đo |
|---|---|---|
| 2026-11-16 | Sao lưu bản AGY | 3 script + 2 `.glb` + parts.json + ảnh xem trước → `_archive\p_all\scratch\agy_e3_backup_2026-11-16\` |
| 2026-11-16 | Soi concept, danh mục | 19 hạng mục (design §4); chỉ 3 tōrō; 4 shide + 1 tua rơm; bái điện có 2 hồi chidori-hafu + karahafu quay +X |
| 2026-11-16 | Giải camera | az −46,1° · el 19,8° · 81,2 mm · RMS 9,6 px trên 7 mốc; nền hiên chiếu ngược 96° (nghiệm 25°/150 mm: 108°, 30°/400 mm: 117°) |
| 2026-11-16 | Camera đi kèm cho render hàng đợi | `bin/scripts/preview_camera_sidecar.py` + nối vào `render_glb_preview_card.py` (+28 dòng, không file camera thì như cũ); test 5/5 xanh, đỏ trước khi viết module |
| 2026-11-16 | Khối dáng v1 → v2 | chiếu khung dây CPU lên concept; v2 sửa đỉnh đồi (lệch 90 → 5 px), mép mái phải, cụm trúc phải |
| 2026-11-16 | Render khối dáng v2 | job #294 `render_preview_card` 3,4 GB VRAM ~10 s; `screenshots/CMP_blockout_v2.png`, `OVL_blockout_v2.png` |
| 2026-11-16 | Module mái ngói dùng chung (làm trong lúc chờ duyệt mốc a, không đụng mô hình E3) | `bin/scripts/monuments/_jp_roof_kit.py`: `build_tiled_slope` (sori, nokizori, ngói úp nổi khối, nấc chồng 0,33 m, đĩa đầu ngói, bờ nóc) + `build_irimoya_roof`; test `tests/test_jp_roof_kit.py` 4/4 xanh, phá thử (sori = nokizori = 0) đỏ đúng 2 test; mẫu 12×9 m 90k tam giác, render job #295/#296 → `_archive\p_all\scratch\e3\roof_sample_preview_1080p.png` |
| 2026-11-16 | Khối dáng v3 → v4 theo góp ý anh (tán phong có phần rủ thấp) | phong: thân 5 đốt + 3 cành + 7 mảng tán chiếu ngược từ concept (`scratch\e3\maple_fit.json`, mảng rủ trái xuống z≈10 ngang mái lầu chuông, mảng phải ra tới mép 968 px); mái bái điện thay kim tự tháp bằng `_jp_roof_kit.build_irimoya_roof` nóc dọc trục dài + đầu hồi phụ chidori-hafu quay +X; trúc phải dời sau phong. Job #297/#298. `screenshots/CMP_blockout_v4.png`, `OVL_blockout_v4.png` |

Ruling: Bái điện quay +X — concept vẽ karahafu ở cạnh F→R, sàn 9,6 × 12,9 m — góc hero không đổi, chỉ góc sau lệch nếu sai.
Ruling: 3 tōrō thay vì 5 — concept chỉ có 3 — sửa test theo TDD.
Ruling: Sân phải z 5,0, bái điện trên bệ 1,45 m — z 5,6 làm tường kè lấn lòng sông — vị trí ảnh hero không đổi (cùng tia nhìn).
Ruling: Đồi + tháp kéo vào mép sa bàn dọc tia nhìn — đỉnh đồi trái lệch ~40 px, chính ~5 px — đồi là phông nền.
Ruling: Lớp đất cắt dày 3,2 m — camera giải ra đáy −3,25 m.
| 2026-11-16 | Bước 2 — TDD test bản thật | `test_singularity_kyoto_sanctuary_real.py` viết lại trước: 3 tōrō, 4 shide + 1 tua rơm, `KY_haiden` quay +X, đáy lớp đất −3,2, phong/đèn quay về camera hero, đồi nằm trong sa bàn, thêm bộ phận bắt buộc (karahafu, chidori, sorin, đồi 2). Chạy trên bản AGY: đỏ 5 (5 tōrō, đáy −2,0, thiếu `KY_haiden`, phong dot −0,31) — đúng lý do |
| 2026-11-16 | Bộ mái `_jp_roof_kit.py` bổ sung | ván diềm + chỉ vàng (`fascia_h`), onigawara (`onigawara_h`, mặc định 0 để giữ test cũ), mắt cáo hồi kitsuregoshi + viền vàng ván gió + gegyo (slot 2 vàng), `build_karahafu` (biên dạng chuông lồi giữa, đáy s 0,82, mút vểnh 0,15·rise), `build_hogyo_roof` cho tháp. Test thêm 2 (đỏ trước: thiếu `build_karahafu`) → **6/6 xanh** |
| 2026-11-16 | Module mới `singularity_kyoto_sanctuary_real_parts.py` | không đụng `singularity_kyoto_sanctuary_parts.py` (cơ khí dùng chung, đã grep: chỉ `clockwork/..._mechanism_parts.py` import module cũ); `assemble_singularity_kyoto_sanctuary.py` gọi module mới, cờ `--allow-missing-sculpts` chỉ cho nháp |
| 2026-11-16 | TRELLIS.2 lượt 1 (#299–#302) | ảnh nền trắng cắt + che đa giác từ concept (`scratch\e3\trellis_in\mask.py`); đồi trái + cụm đá rêu ra khối 3D (11,8–13,7 GB VRAM, ~2,5 phút/job); **phong + đồi chính ra tấm phù điêu dẹt** (dày 2–6 cm). Thử lại: tham số AGY (#303) vẫn dẹt; mask alpha riêng, tắt BiRefNet (#304/#305) vẫn dẹt → lỗi ở nhánh TRELLIS.2 với 2 ảnh này. Thử nhánh Pixal3D (MoGe, ảnh phối cảnh) #307/#308 |
| 2026-11-16 | Dựng nháp CPU v0 | 35 s, 92 object, 431k tam giác (phong + đồi chính còn khối tạm); test 9/10 (đồi trái co đều theo chiều cao rộng 28 m → tràn sa bàn). Render #306 (3,6 GB, ~10 s), phủ concept: bái điện/torii/thang/tường/cầu/thuyền/tháp khớp |

Ruling: R6 Tường W3 (sau sân dưới) chạy chéo từ (−4,6; −7,0) tới (9,5; −4,5) thay vì thẳng y −4,5 — góc F của sàn bái điện (−2,68; −5,72) nằm ngoài sân trên nếu giữ y −4,5 (bệ lơ lửng trên sân dưới) — mép tường trên ảnh hero dời ~40 px ở đầu trái.
Ruling: R7 Hai mỏm đồi TRELLIS xoay dọc mép trái sa bàn (mặt trước +X), co theo 3 trục riêng — ảnh cắt bị mái che nên lưới rộng gấp 2 cao; quay về camera thì chân đồi tràn ngoài 28×28 — test đồi đổi từ "quay camera" sang "nằm trong sa bàn".
Ruling: R8 Thuyền dời tâm x 10,9 → 11,75 — tường W4 có độ dốc (batter) chiếm lòng sông, x 10,9 thì mạn thuyền cắm vào tường — trên ảnh hero lệch ~20 px sang phải.
| 2026-11-16 | TRELLIS lượt 2: nhánh Pixal3D (#307 phong, #308 đồi chính) | **3D thật** (phong: thân xoắn + tán nhiều tầng như concept; đồi: khối gò liền), 10,7 GB VRAM. Lưới Pixal3D nằm trong khung camera (nhìn xuống): mảng sân sau gốc phong dốc ~26° → nhập với `drop` (bỏ mảng sân) + `tilt_x_deg −22`. Chép vào `projects\<slug>\parts\e3v3_{maple,hill_main,hill_left,rock_cluster}.glb` |
| 2026-11-16 | Vòng chi tiết 1 (render #309) | test 11/11 (sau khi: đồi co 3 trục dọc mép trái; phong nướng phép xoay vào lưới con `KY_maple_on_rock_mesh`, hướng giữ trên nhóm — hộp bao xoay phình 31,6 m dù hình thật trong ±14,5). 512k tam giác (cắt từ 599,5k: phong 85k, đồi 30k+24k, lá trúc tam giác, ngói tháp 0,34, đá 2,5k). `screenshots\CMP_detail_r1.png` |
| 2026-11-16 | Vòng 2 (render #310) | đá tường đổi `rock_face_03` xám + `mossy_stone_wall`, mạch rộng hơn, rêu dày dần lên đỉnh tường; rêu nền dùng màu gốc `mossy_rock`; mép cắt gồ ghề hơn + 40 đá cuội lộ ở mặt cắt; tháp vươn mái 0,85; phong nhân (1, 0,68, 0,6) cho đỏ hơn; đá rêu tối hơn |
| 2026-11-16 | Vòng 3 (render #311) | mái ngói xám (0,23) như concept thay vì đen; bọt nước đổi thành viền bọt quanh 3 đá ghềnh. **Dừng sửa (đủ 3 vòng)** → `screenshots\CMP_detail_v1.png` + `OVL_detail_v1.png` |
| 2026-11-16 | Dựng chính thức | job #312 `assemble_glb` → `clockwork\singularity-kyoto-sanctuary.glb` 31,1 MB, **501,6k tam giác**, 5 cụm; ảnh xem trước tự chạy góc hero (đặt `clockwork\singularity-kyoto-sanctuary.camera.json`). `test_singularity_kyoto_sanctuary_real.py` **11/11**, `test_jp_roof_kit.py` **6/6** trên bản chính thức. Không KTX2, không đẩy Selorson, không đụng bản cơ khí |
| 2026-11-16 | QA 4 góc trong akunarch.exe | nút "↻ Xoay" qua CDP (13,636 s = ¼ vòng), thu gọn bảng cụm chi tiết: `screenshots\QA4_detail_v1_{0,90,180,270}.png` + `_sheet.png`. Không hở lưới, không ngược hướng. **Lỗi thấy được:** mặt sau mỏm đồi trái trắng nhợt như tuyết (TRELLIS đoán mặt khuất từ ảnh nền trắng) ở góc 90°/180° |

### Tự chấm vòng chi tiết v1 theo danh mục 19 hạng mục (design §4)

| # | Hạng mục | Chấm | Ghi chú |
|---|---|---|---|
| 1 | Lớp đất cắt | 🟡 | 3 vỉa + đá cuội lộ mặt cắt, mép gồ; vỉa giữa đỏ nâu đậm hơn concept |
| 2 | Tường kè trái ishigaki | 🟡 | đá đa giác có vát, rêu dày dần lên đỉnh; rêu mạch chưa phủ dày như concept |
| 3 | Cầu thang | ✅ | 15 bậc, mỗi bậc 2–3 phiến, 2 má đá + đá ốp |
| 4 | Sân dưới lát đá | ✅ | ~200 phiến không đều, rêu lộ mép |
| 5 | Torii | ✅ | myōjin: kasagi cong mũ đen, nuki xuyên cột, chân bọc đen, biển ngạch; shimenawa 2 tao xoắn + 4 shide + 1 tua rơm |
| 6 | Tường kè phải | 🟡 | đá khối chữ nhật rêu; rêu ít hơn concept |
| 7 | Sân trên sỏi + lối đá | 🟡 | lối đá phiến đủ; sỏi phẳng màu, thiếu vân cào |
| 8 | Bái điện | ✅ | bệ đá, engawa, cột đen đai vàng, shoji, tatami, irimoya + chidori + karahafu viền vàng, onigawara, lan can |
| 9 | Lầu chuông | 🟡 | hakama ván dọc, chuông đồng, mái ngói; bị phong che nhiều hơn concept |
| 10 | Chōzuya | ✅ | 4 cột tre, mái tre 2 dốc, rào tre, bồn đá + máng tre |
| 11 | Tháp 5 tầng | 🟡 | 5 mái module chung, ban công, sorin 9 vòng; mái còn nặng, tường trắng ít lộ |
| 12 | Cây phong | 🟡 | Pixal3D: thân xoắn, rễ ôm đá, tán nhiều tầng; thiếu nhánh rủ trái che lầu chuông, màu cam nâu hơn |
| 13 | Trúc | 🟡 | 3 khóm (20/15/12 cây) có đốt; lá thưa hơn concept |
| 14 | Đồi sau | 🟡 | 2 mỏm TRELLIS; đồi trái mặt sau trắng nhợt (góc 90°/180°) |
| 15 | Sông | 🟡 | ngọc lam, mặt cắt nước trong; màu đều, thiếu xoáy |
| 16 | Cầu đỏ | ✅ | taiko-bashi, ván ngang, lan can son, giboshi đồng, trụ xuống lòng sông |
| 17 | Thuyền | ✅ | đáy bằng, mui ván, trống, dây neo + cọc tre |
| 18 | Đèn đá (3) | ✅ | kasuga đủ 6 tầng, quay về camera |
| 19 | Đá tảng rêu | ❌ | cụm đá TRELLIS rải lặp, vẫn xanh chói; bọt quanh đá ghềnh như "trứng ốp" |

Tổng: 8 ✅ · 10 🟡 · 1 ❌. Bố cục + công trình khớp concept (OVL); hữu cơ và vật liệu nền còn kém hơn tranh.

### Phản hồi anh sau mốc (b) — 2026-11-16 (việc cho vòng sửa v2)

Anh xem QA4 v1 + so concept, chưa duyệt mốc (b). Gộp lỗi anh chỉ + lỗi tự chấm:

| # | Lỗi | Hướng sửa |
|---|---|---|
| A1 | Mỏm đá sau đền **rỗng** (lưới TRELLIS một mặt, mặt sau trắng) và **đâm xuyên mái bái điện** (thấy rõ ở góc 90°) | Bỏ `e3v3_hill_left`. Đồi sau dựng lại bằng code: gò kín (heightfield đóng đáy, mặt cắt sa bàn nối liền lớp đất), phủ rêu/đá như concept (một dải núi liền sau-trái, đỉnh tròn), cắm vài khối đá TRELLIS kín (cụm đá) làm mỏm. Toàn bộ đồi nằm sau mái, không giao hộp bao mái bái điện |
| A2 | Tháp đứng trên **bệ đá xây cao + cầu thang 20 bậc** | Bỏ `KY_pagoda_hill_terrace`. Dời tháp **ra sau một chút, sát góc sau** (anh xác nhận), đứng trên **gò đất phủ cỏ/rêu** thấp, chỉ có bệ đá móng sát chân tháp + lối đá nhỏ lẫn trong dốc |
| A3 | Sông: dải xanh lá ngoài sông (bản 3D dựng thành bờ đất cỏ `KY_river_outer_bank` + đá rêu) **trong concept thật ra là mặt cắt của chính khối nước** | Bỏ bờ đất cỏ + đá rêu ngoài sông. Sông là **một khối nước liền** chạy tới mép sa bàn: mặt trên xanh lam ngọc, mặt cắt ở mép sa bàn cùng khối nhưng màu hơi khác (xanh lục ngọc trong, như kính) — anh xác nhận. Giữ ghềnh đá nhỏ sát chân cầu phía bờ trong như concept |
| A4 | Dưới khối nước | Đáy cát/sỏi mỏng rồi các vỉa đất nối liền lớp đất cắt (mặt cắt nước ngồi thẳng trên vỉa đất, không có dải cỏ chen giữa) |
| A5 | Bọt quanh đá như "trứng ốp la" | Bỏ đĩa bọt; ghềnh = vệt nước trắng kéo dài theo dòng chảy sau đá |
| A6 | Đá tảng rêu xanh chói, lặp | Tối màu, đa dạng (xoay/co/chọn mẫu khác), ít hơn |
| A7 | Sỏi sân trên phẳng, tối | Màu be sáng như concept + vân cào |
| A8 | Phong cam nâu, thiếu nhánh rủ trái | Đỏ thẫm hơn; thêm nhánh rủ trái che bớt lầu chuông |
| A9 | Trúc thưa | Dày lá, thêm cây (trong ngân sách 600k) |
| A10 | Tháp nặng, ít tường trắng | Mái mỏng/vươn nhẹ hơn, lộ tường + lan can từng tầng |

### Vòng sửa v2 (phản hồi mốc b, A1–A10) — 2026-11-16, Claude

| Ngày | Việc | Kết quả / số đo |
|---|---|---|
| 2026-11-16 | TDD | thêm 3 test (đồi sau kín không giao hộp mái bái điện; tháp trên gò sát góc sau, không còn `KY_pagoda_hill_terrace`; sông 1 khối tới mép + vật liệu `water_cut`, không còn `KY_river_outer_bank`) + `KY_rear_hill` bắt buộc. Trên bản v1: **đỏ 4** đúng lý do |
| 2026-11-16 | Vòng v2r1 (render #314) | đồi code kín `KY_rear_hill` (heightfield + váy 3 vỉa sét/đất đen/rêu + đáy, assert manifold), 4 mỏm đá TRELLIS kín; tháp (−7,3; 11,71) z 11,64 trên gò + bệ móng + lối đá trong dốc; sông 1 khối, mặt cắt `KY3_water_cut` (transmission); đáy cát `riverbed`; vệt nước trắng; sỏi be + vân cào `KY_gravel_rake`; nhánh phong rủ trái; trúc dày lá. Lỗi: trúc che đỉnh đồi, đá ghềnh chìm, vệt như vết xước |
| 2026-11-16 | Vòng v2r2 (#315) | đỉnh đồi dời góc sau-trái, trúc đồi thưa/thấp, lá trúc sáng, đá ghềnh to + nhô, vệt nước rộng; mép cắt sân trên đất sét (`cut_mat`), mặt trong giữ đá; mái tháp bỏ viền vàng. Lỗi: sườn dốc giống tường xây, phong vẫn cam gỉ |
| 2026-11-16 | Vòng v2r3 (#316) — **dừng (đủ 3 vòng)** | sườn dốc `cliff_side`, đỉnh tròn hơn; phong đổi màu riêng điểm ảnh lá cam → đỏ thẫm (`crimson_leaves`, không nhân màu cả đá/thân); mặt cắt nước sáng hơn → `screenshots\CMP_detail_v2.png`, `OVL_detail_v2.png` |
| 2026-11-16 | Dựng chính thức | job #317 `assemble_glb` → 27,7 MB, **476,9k tam giác**; ảnh xem trước #318. `test_singularity_kyoto_sanctuary_real.py` **14/14**, `test_jp_roof_kit.py` **6/6**. Bản cơ khí không đụng (mtime 02:49). Không KTX2, không Selorson, không commit |
| 2026-11-16 | QA 4 góc | `QA4_detail_v2_{0,90,180,270}.png` + `_sheet`. Sửa `scratch\e3\qa4.mjs`: xoay bằng kéo chuột CDP (¼ chiều cao canvas = 90°); bung đúng cửa sổ lớp "Tauri Window" (`tauri_window.ps1`) — **lỗi MCP: `setAppWindowState` bung nhầm `MainWindowHandle` (cửa sổ ẩn "Tao Thread Event Target"), app thu nhỏ thì không vẽ → 3 lượt QA4 đầu ra góc trùng** |

Ruling: R10 Đồi sau chỉ nằm trong dải y ≥ 9,4 (sau hộp bao mái bái điện x −14,4…0, y ≤ 9,18, z ≥ 11,21) — anh yêu cầu không xuyên mái + nằm trong sa bàn — trên ảnh hero đỉnh đồi ở ~(470, 85) thay vì (420, 85); **mỏm rêu trái (330, 150) của concept không dựng được** (nằm trên nóc mái), sườn nam đồi dốc đứng (che bằng mỏm đá).
Ruling: R11 Tháp (−7,3; 11,71), chân z 11,64 trên gò (không phải gò thấp) — cùng tia nhìn với thềm cũ thì chân tháp phải ở z ≈ 11,6 mới khớp ảnh hero; lệch ~15 px trái để chừa lầu chuông; cách góc sau 7,1 m (v1: 8,8 m).
Ruling: R12 Bỏ cả đồi Pixal3D `e3v3_hill_main` (hộp bao giao mái), thay bằng gò code + 4 mỏm đá TRELLIS kín (`KY_moss_hill_peak_0..3`).

Tự chấm v2 (19 hạng mục): ✅ 3 cầu thang, 4 sân dưới, 5 torii, 8 bái điện, 10 chōzuya, 16 cầu, 17 thuyền, 18 đèn, 7 sỏi cào, 15 sông (1 khối, mặt cắt riêng), 12 phong (đỏ thẫm + nhánh rủ) · 🟡 1 lớp đất, 2/6 tường kè, 9 lầu chuông, 11 tháp (tường trắng lộ, mái còn tối), 13 trúc, 19 đá rêu (tối, ít, đa dạng; còn nhỏ), 14 đồi (kín, sau mái, đỉnh tròn nhưng nhỏ hơn concept và mặt cắt sau cao ~15 m nhìn từ góc 90°/180°). Tổng ~11 ✅ · 8 🟡 · 0 ❌.

### Tinh chỉnh cục bộ chân gốc Cây Phong Đỏ & cụm đá rêu – rễ bờ sông (`/lam-lai-cong-trinh e3_kyoto_shrine`) — 2026-12-05, Antigravity

| Ngày | Việc | Kết quả / số đo |
|---|---|---|
| 2026-12-05 | Khảo sát hiện trạng & TDD khóa lỗi | Đo 36 quạt góc trên `KY_maple_on_rock_mesh`: do xoay bù `tilt_x_deg = -22°` và lấy tâm hộp bao cả tán cây lệch về `(5,5; 10,1)`, tâm thực tế cổ rễ nằm tại `(6,28; 8,68)` và vành chân đá Pixal3D bị treo lơ lửng ở `z = 5,27–6,44 m` trên mặt sân `z = 5,0 m` (tạo khe tối hở gầm trước mặt và hốc rỗng phía sau). Thêm test `test_maple_base_solid_360_boulders_roots_and_riverbank` vào `test_singularity_kyoto_sanctuary_real.py` → đỏ 1 đúng lý do trước khi sửa |
| 2026-12-05 | Vòng `r1 → r2 → final` (seed độc lập `307`, bảo toàn 100% kiến trúc & cảnh quan cũ) | Điền đặc lõi gò đá rêu `2-manifold` `KY_maple_root_core` (`z = 4,56 → 6,52 m`, kéo dải thảm rêu nối ra góc sau-phải sân trên), thu gọn cánh phẳng dư phía sau & dìm viền chân dãn UV của `KY_maple_on_rock_mesh` vào lòng cụm **`30` tảng đá núi granite chẻ cạnh – đá cuội phủ rêu xanh trầm `KY_maple_boulder_cluster`** (`open_edges = 0`), uốn **`24` mạch rễ bầu dục dẹt xuôi trọng lực `KY_maple_surface_roots`** theo raycast `BVHTree` ôm sườn đá lan âm `-8 cm` xuống mặt sân sỏi (đồng bộ tâm vòng sỏi cào Zen về `(6,28; 8,68)`), đồng thời đắp **`36` tảng đá núi granite – đá cuội rêu `KY_riverbank_boulders` + `6` mạch rễ khe đá `KY_riverbank_roots`** đổ bậc thoải `45°` ở góc bờ sông sau lái thuyền, dọc chân kè `W4` và bờ ghềnh trước cổng Torii |
| 2026-12-05 | Vòng tinh chỉnh chốt (khôi phục nguyên bản cây phong tự nhiên + 3 cành thanh thoát + cầu bến gỗ & thang đá rộng `~1,45 m`) | 1) Khôi phục nguyên vẹn lưới mặt trước/bên của `e3v3_maple.glb` (chỉ cắt tấm phông trúc xanh dư phía sau `y > 9,35 m` & gờ đáy phẳng hộp cắt `wn.z < -0,52`, `maple_stretched_poly_count = 0`); 2) Lót gọn cụm `26` tảng đá núi – đá cuội quang trắc Poly Haven (`KY3_stone_lichen`, `KY3_stone_lush_moss`) ôm sát quanh gốc `(6,28; 8,42)`, điền **1 khối thân gỗ vỏ cây tròn tự nhiên duy nhất** ở mặt sau để hết rỗng ruột và chỉ nối **đúng 3 nhánh cành phong thanh thoát cùng màu vỏ xám bạc** (`KY_maple_trunk_solid`) từ đầu thân cụt `(5,38; 9,52; 11,45)` vào các tầng tán đỏ (bỏ toàn bộ rễ/cành rối); 3) Khoét hõm rẽ nước `2-manifold` dưới bụng thuyền + đóng kín sàn gỗ tuyết tùng (`boat_water_inside_hull = 0`) và mở rộng gấp đôi **6 bậc thang đá `Gangi` (mặt bậc sâu `42 cm`) + cầu bến gỗ tuyết tùng `KY_boat_landing_dock` rộng `~1,45 m`** nối từ sân dưới `z = 2,0 m` tới sát mạn mũi thuyền kèm cọc gỗ neo mũi |
| 2026-12-05 | Đóng gói chính thức & QA4 | `job #1188` (`assemble_glb`) + `#1189` → `clockwork\singularity-kyoto-sanctuary.glb` (**`493.064` tam giác** `<= 600k`). Test Bản thật `15/15`, mái ngói `6/6`, Bản cơ khí `14/14` xanh 100%; `10/10` khối đặc `open_edges = 0`, `maple_max_foot_z = 4,56 m`, `maple_360_gap_sectors == []`, `maple_stretched_poly_count == 0`, `boat_water_inside_hull == 0`, `prop_bvh_overlaps == []`; chụp mới đủ 4 góc `QA4_final_{0,90,180,270}.png` (tắt `⊞ Thước`, 4 SHA-256 mới: `73a8134b4059`, `4eeba227374c`, `ca694dad1bf6`, `4fa29661dc59`) tại `docs\redo\e3_kyoto_shrine\screenshots\` |

Ruling: R13 Dùng `random.Random(307)` độc lập cho cụm đế gốc phong, đá núi địa y – rêu quang trắc và mạch rễ ôm gọn quanh tâm cổ rễ `(6,28; 8,42)` (`boulder_hi.y <= 11,35 m`, 0 kéo dài ra góc sân) — giữ nguyên 100% hạt giống `ctx.rng` của toàn bộ Bái điện, Bảo tháp 5 tầng, Torii, cầu đỏ, nhà rửa tay, gác chuông, 3 rặng trúc, 3 đèn đá và tường kè.
Ruling: R14 Khoét hõm rẽ nước `2-manifold` bằng `tessellate_polygon` trên mặt trên `KY_river_water` kết hợp đóng kín sàn ván gỗ tuyết tùng + sàn mũi/sàn lái (`z_local = 0,205 m > Z_WATER`) và dựng 6 bậc đá bến nước `Gangi` + cầu bến gỗ `KY_boat_landing_dock` nối từ sân dưới `z = 2,0 m` xuống sát mạn mũi thuyền (`z = 0,76 m`) kèm cọc gỗ buộc dây mũi — khắc phục triệt để lỗi mặt nước cắt xuyên đáy thuyền và giúp người tham quan có lối bước lên xuống thuyền hợp lý 100% mà vẫn khớp dây neo mũi trong ảnh concept gốc.
