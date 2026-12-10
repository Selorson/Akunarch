# A2 `eldarin-sanctuary-village` làm lại bản thật — Ledger (Claude, 2026-11-29)

Thiết kế: [`design.md`](design.md) · Ảnh: `screenshots/` · Công cụ: `E:\Akunarch\scratch\redo\a2_eldarin_sanctuary\`
Module mới: `bin\scripts\monuments\eldarin_real_layout.py` (bố cục thuần numpy) + `eldarin_sanctuary_village_real_parts.py`;
`assemble_eldarin_sanctuary_village.py` chuyển sang module mới (bản cũ còn trong git `bb9d87e`); module cũ `eldarin_sanctuary_village_parts.py`
không đụng (bản cơ khí `clockwork\eldarin_sanctuary_village_mechanism_parts.py` còn import).

| Ngày | Việc | Kết quả / số đo |
|---|---|---|
| 2026-11-29 | Soi concept 10 vùng phóng to, kiểm kê | 26 hạng mục (design §3): 4 nhà, 3 ống khói, 5 đèn, 3 bậc cổng, ~9 bậc đá, cầu 4 trụ quả cầu, bến 6 cọc, thuyền 3 ghế, 3 thông, 2 thác, 2 đá trong hồ |
| 2026-11-29 | Bộ công cụ `_archive\p_all\scratch\e3` đã bị dọn | viết lại `camfit.py` (LM, 11 ẩn), `proj.py`, `compose.py` (CMP + OVL chồng mờ + zoom), `planviz.py` |
| 2026-11-29 | Giải camera | az −49,6° · el 17,0° · 90 mm · RMS 3,5 px / 8 mốc. Kiểm chéo: mép vách phải chiếu lên x = +20 ra z 10,4–11,9; thác dưới 165 px ≈ 10,7 m |
| 2026-11-29 | Bố cục thềm bằng vùng vạch trên ảnh | lần 1 (gán vùng cao nhất chiếu trúng) sai: thềm cao nuốt thềm thấp phía trước → đổi sang chiếu ngược **biên vùng** xuống mặt cao độ vùng (đồng phẳng → đa giác), tô thấp → cao, ô khuất lấp hàng xóm thấp nhất (vách đứng ở mép trên trong ảnh). Vùng mỏm gốc cây hạ 21 → 16 m (vách trước nó chỉ 75 px ≈ 5 m) |
| 2026-11-29 | TRELLIS cổ thụ (#320, Pixal3D `316=false`, 300k mặt) | 3D thật (sâu 0,6 / cao 0,91), 13,8 GB VRAM ~5 phút; đế nghiêng −19,7° quanh X (khung camera Pixal3D) → nhập với `tilt_x_deg −20`. Chép `projects\eldarin-sanctuary-village\parts\a2r_sacred_tree.glb` |
| 2026-11-29 | TDD | `tests\test_eldarin_sanctuary_village_real.py` viết lại (12 test: bộ phận, số đếm, khối kín, không giao, mặt cắt hồ, nhà trong sa bàn, mốc chiếu về pixel concept, hướng cây, texture, ngân sách). Chạy trên glb cũ: **đỏ 9/12** đúng lý do (thiếu bộ phận mới) |
| 2026-11-29 | Nháp v1 (CPU 21 s) | 302k tam giác, 67 object; test 11/12 (đỏ: đá vách giao nhà N1). Render #323 → `CMP_r1.png`, `OVL_r1.png` |

### Vòng 1 — tự soi lỗi (đóng vai anh)

| # | Lỗi | Sửa |
|---|---|---|
| A1 | Đá mép sa bàn xếp **cao quá mép thềm** thành bức tường chắn trước làng; lồi ra ngoài quá xa (bóng rộng hơn concept ~30 px mỗi bên) | đỉnh đá ≤ mép thềm − 0,25; lồi 0,1–0,5 m; đá đáy co vào (concept thót dần xuống đáy) |
| A2 | Đá như **củ khoai** cùng cỡ, xếp thành hàng lưới thấy rõ ở vách phải; xám nhạt rêu lấm tấm vàng | đá phiến khối góc cạnh (boxy cao), vách phải đá đứng (cao > rộng), cỡ đa dạng, xám lạnh tối hơn, rêu chỉ trên gờ |
| A3 | Thác dưới bị **đá che** gần hết, thác hẹp | chừa hành lang suối + mặt thác khỏi đá; thác rộng 4,2 m |
| A4 | Núi sau là **kim nhọn** (đồ chơi), mọc sát trước tán bên phải | mỏm rộng chân (3,5–4,5 m), vuốt ít, đỉnh tròn, ghép 2–3 tảng; hạ mỏm sát tán |
| A5 | Gốc cây: **tấm đế rêu phẳng** của TRELLIS lơ lửng; không thấy rễ trải mỏm + rủ vách | cắt tấm đế, hạ cây vào gò; rễ code to hơn, 14 rễ rủ xuống vách trước mỏm |
| A6 | Cổng vòm mảnh, như vòng tròn; bậc là **3 đĩa tròn đủ vòng** (thành nón đá) | vòm dày 1,1 m có rêu đỉnh; bậc chỉ nửa trước; đèn to, sáng hơn |
| A7 | Thiếu **tường kè đá thềm cổng**, bậc đá bị đá tảng che | tường đá khối dọc mép thềm cổng; chừa bậc + đường khỏi đá tảng |
| A8 | Nhà: tường kem phẳng, khung gỗ thưa mảnh, **mái xanh navy phẳng không thấy ngói**; mái N1 thấp (concept dốc cao) | ngói nổi khối (nâng 0,08, đuôi vểnh), đá phiến xám xanh nhạt; khung gỗ dày + chéo; N1 cao mái 8 m |
| A9 | Cỏ xanh tối đều; đường cuội **thưa, nhỏ** | cỏ xanh vàng tươi; cuội to, dày, sáng |
| A10 | Nước hồ tối/đậm hơn concept; thiếu 2 đá trong hồ | nước ngọc lam sáng hơn; thêm 2 đá |
| A11 | Thuyền nhỏ | dài 6 m |
| A12 | Thác trên chỉ là mấy vạch xanh mảnh, bị núi che | thác trắng rộng 3 m, chừa trước thác |
| A13 | Đá vách giao nhà N1 (test đỏ) | loại đá trong vùng nhà nở 1 m |
| A14 | Không thấy hồ chân thác trên sau cầu | kiểm chiếu, mở khoảng nhìn |
| A15 | Cầu nhạt, phẳng | đá khối có mạch, rêu lan can |

### Vòng 1 → 2 (sửa A1–A15)

| Ngày | Việc | Kết quả |
|---|---|---|
| 2026-11-29 | Sửa A1–A15 + vùng cấm đá (nhà, bậc, cầu, đường, suối, hồ chân thác, bến, tường kè cổng) | lần dựng đầu đỏ test giao nhau (núi P5/P7 chạm N4 + cổng) → dời N4 +0,6 m về trước, P5 mỏng, P7 ra sau, bậc cổng thu nhỏ → **12/12**, 386k tam giác. Render #324 → `CMP_r2.png`, `OVL_r2.png` |

### Vòng 2 — tự soi lỗi

| # | Lỗi | Sửa |
|---|---|---|
| B1 | Vách mép + vách trong **trơn phẳng** (đá bị lọc 399 → 176): đá mép bị vùng cấm loại oan; đá vách trong bị đặt **lùi vào trong** vách (lấy nhầm chiều) | đá mép không qua vùng cấm (chỉ hạ đỉnh dưới chân công trình); đá vách trong nhô ra phía thấp |
| B2 | Núi sau thành **trụ đá trơn** (menhir) | cụm đá phiến xếp tầng |
| B3 | Rễ rủ vách như ống nước xanh ngọc, thẳng | rễ bạc lượn sóng, 1/5 có vân ngọc |
| B4 | Thác trên như tấm ván trắng | hẹp 2,4 m, 5 dải lượn, vân nước nhỏ |
| B5 | Cổng phủ rêu xanh toàn bộ; đèn nhợt | rêu chỉ đỉnh vòm; đèn phát cam 18 |
| B6 | Má bậc cao che mặt bậc | má thấp 0,55 m |
| B7 | Đường cuội là chấm trắng thưa (điểm cuối đường dưới chiếu ngược phân kỳ ra (−15,9; 10,2) → vệt cấm dài) | dải nền cuội bám đất + cuội nổi; điểm cuối = chân bậc |
| B9/B11 | Cỏ xanh chói; thông tối | cỏ ô liu, thông sáng hơn |
| B12 | Bờ phải hồ: mặt cắt nước kéo tới y +2 (concept dừng y −4,4) | ô hồ x > 18,6, y > −4,2 → bờ đá z 1,2 |

| 2026-11-29 | Vòng 3 (#325) | đá mép 382, test 12/12 (sau khi hạ đỉnh đá mép dưới N2/cổng, bậc cổng R = span/2 + 0,4, P1/P7 dời). `CMP_r3.png` |

### Vòng 3 — tự soi lỗi

| # | Lỗi | Sửa |
|---|---|---|
| C1 | Núi thành **chồng đá cân bằng** (cairn), không phải khối núi | lõi núi to góc cạnh (mặt cắt phẳng, nhiễu mạnh) + đá phiến tựa sườn, chồng khít |
| C2 | Vách trước mỏm gốc cây vẫn trơn tối; rễ không có đá để vắt qua | dò chân vách bằng numpy trên lưới (chênh ≥ 1,5 m), rải đá theo lưới 1,4 m |
| C3 | Vách giữa làng và đường trên (sau N3) trơn | như C2 |
| C4 | Đá mép xếp thành lớp ngang đều như tường xây | đá to nhỏ lẫn lộn, lệch cao độ, vài tảng lớn |
| C5 | Bờ làng sát hồ cao 2,8 m thành tường đá thẳng; bến thấp hơn bờ 2 m (concept bến ngang bờ cỏ) | thềm làng hạ dần còn 1,3 m về phía hồ |
| C6 | Nhà: bệ đá bị đất lấp (đặt cao độ cứng); cánh chữ L N3 quay sai (−X); cửa mái N1 bé | cao độ chân nhà = mặt đất tâm, bệ đá cao 1 m; cánh N3 quay +X; cửa mái to |
| C7 | Thác trên vẫn như tấm ván | dải tách rời, có khe |
| 2026-11-29 | Vòng 4 (#326) | sửa C1–C7 (đá góc cạnh `facets`, dò chân vách numpy lưới 1,4 m, đá mép to nhỏ lẫn, bờ làng hạ 1,3 m sát hồ, chân nhà theo mặt đất + bệ đá, cánh N3 quay +X, hồi phụ N2 quay ra trước, cửa mái N1 to). Lần đầu đỏ giao nhau (bệ đá sâu chạm đá mép N1/N2, đá vách chạm bậc cổng) → bệ đá 1,5 m, hạ đá mép 2 m dưới công trình, cấm đá quanh bậc cổng → 12/12. `CMP_r4.png` |

### Vòng 4 — tự soi lỗi

| # | Lỗi | Sửa |
|---|---|---|
| D1 | Núi vẫn là trụ mảnh (rx 2–3 m, cao 13–18 m) | chân rộng 3–4,2 m, vuốt 0,5 |
| D2 | Rễ rủ là 2 ống thẳng chéo trong không khí | rễ bò trên mỏm tới mép rồi rủ thẳng xuống mặt vách |
| D3 | Thác trên vẫn như tấm ván trắng | dời ra trước mặt núi chính (y 17), nước bớt trắng |
| D4 | Đèn cổng trắng nhợt (phát sáng 18 cháy trắng) | cam bão hoà, cường độ 5 |
| D5 | Tường kè cổng mỏng, có rãnh tối sau tường | dày 1,6 m tới chân vách |
| D6 | Cỏ tối | ô liu vàng sáng hơn |
| D7 | Ngói đá phiến không đọc được | đuôi ngói vểnh 11° |
| D8 | Vách trái thác dưới (sau N3) trơn | vùng cấm lòng suối hẹp lại |

| 2026-11-29 | Vòng 5 (#327) — **vòng cuối (tối đa 5)** | test 12/12, 406k. Núi thành khối lởm chởm liền; vách quanh thác dưới vẫn trơn → vùng cấm cánh N3 quá rộng (lan tới x 13) → thu còn 3,4 m, đá vùng cấm tính 0,7·cỡ đá; thác trên dời y 16,3 (mặt trước núi chính y 17,8). Nháp v6 12/12 |
| 2026-11-29 | Sao lưu bản cũ | `_archive\redo_backup\a2_eldarin_sanctuary\` (glb 16,9 MB + parts.json + preview) — không xoá gì |
| 2026-11-29 | Dựng chính thức | đặt `clockwork\eldarin-sanctuary-village.camera.json` (góc hero) → job **#328** `assemble_glb` (24 s) → `clockwork\eldarin-sanctuary-village.glb` 20,0 MB, **407.761 tam giác**, 68 node, 5 cụm; ảnh xem trước tự chạy #329. `test_eldarin_sanctuary_village_real.py` **12/12** trên bản chính thức. `screenshots\CMP_final.png`, `OVL_final.png` |
| 2026-11-29 | QA 4 góc trong akunarch.exe (exe cài đặt, CDP 9333, không %TEMP%) | `scratch\...\qa4.mjs` (viết lại: kéo chuột CDP ¼ chiều cao canvas = 90°) → `QA4_final_{0,90,180,270}.png` + `QA4_final_sheet.png`; 4 ảnh khác nhau (chênh xám TB 16–25). Mặt sau/trái kín đá, không hở lưới, không vật lơ lửng |

Ruling: R1 Mỏm gốc cây z 16 (không phải 21 như ước lượng đầu) — vách trước mỏm trên concept chỉ ~75 px ≈ 5 m trên đường giữa z 11 — gốc thân trên gò 19,6, ngọn 43,6 vẫn khớp pixel (590, 30).
Ruling: R2 Cổng vòm đứng sát mép sau-trái (x ≈ −18,7), trục 2 trụ chạy dọc Y — concept nhìn xuyên vòng cổng thấy nền trắng (sau cổng là khoảng trống); bậc chỉ nửa trước.
Ruling: R3 Nhà N4 dời 0,6 m về trước, mỏm núi P5 mỏng (bán trục 0,6 m sát mép sau) — giữ nguyên tia nhìn mà núi không xuyên mái N4 (test giao nhau).
Ruling: R4 Mặt cắt nước bên phải dừng ở y −4,2, sau đó là bờ đá z 1,2 — đúng điểm (736, 856) của concept; vùng vạch hồ chiếu ngược ra tới y +2 do mép đa giác.
Ruling: R5 Thác trên dời ra y 16,3 (trước mặt mỏm núi chính y 18,9) — đặt sau như tia nhìn đầu tiên thì bị núi che hoàn toàn.
Ruling: R6 Thềm làng hạ từ 2,8 còn 1,3 m sát hồ — concept bến gỗ ngang bờ cỏ; mép làng phía trước giữ 2,1–2,9 m như đo trên mặt y = −20.
Ruling: R7 Bậc đá lên theo +X (từ chiếu nghỉ z 7 tới đường trên z 11) — chiếu ngược 2 đầu bậc trên concept ra cùng y 2,4.

### Tự chấm cuối (bản chính thức, 26 hạng mục design §3)

| # | Hạng mục | Chấm | Ghi chú |
|---|---|---|---|
| 1 | Khối nền + vách đá | 🟡 | đá granite góc cạnh phủ đủ 4 mặt + vách trong; đá đều cỡ hơn concept, chưa có những phiến lớn nứt dọc như vách phải concept |
| 2 | Mặt cắt hồ + tấm đá | ✅ | khối nước kín, mặt cắt `water_cut` trong, ngồi trên tấm đá xám; dừng đúng y −4,2 bên phải |
| 3 | Mặt hồ, 2 đá trong hồ | 🟡 | màu ngọc lam gần concept; gợn sóng nhạt hơn tranh |
| 4 | Thác dưới | ✅ | 5 dải từ gầm cầu đổ xuống hồ, bọt gồ (không phải đĩa phẳng), đá ôm 2 bên |
| 5 | Thác trên | ❌ | chỉ thấy 1 vệt mảnh giữa các mỏm núi; concept là thác trắng rộng rõ ràng — chưa sửa xong trong 5 vòng |
| 6 | Cầu vòm đá | 🟡 | đủ vòm, lan can, 4 trụ quả cầu, mặt lát; màu nhạt, phẳng hơn concept |
| 7 | Cổng vòm nhọn | 🟡 | đúng vị trí + dáng nhọn; nhìn mảnh hơn concept, rêu ít hơn |
| 8 | 5 đèn lồng | 🟡 | đủ 2 treo + 3 đứng; ánh cam yếu hơn tranh |
| 9 | 3 bậc cổng | 🟡 | 3 bậc nửa tròn, nhỏ, khó thấy từ góc hero |
| 10–13 | 4 nhà N1–N4 | 🟡 | đúng vị trí (test chiếu ±45–70 px), khung gỗ, mái đá phiến, cửa mái N1, hồi phụ N2, chữ L N3, cửa sổ tròn N4; vữa phẳng sáng, ngói nổi chưa rõ bằng tranh |
| 14 | 3 ống khói | ✅ | N1, N3, N4 + ống sành |
| 15 | Rào gỗ | ✅ | 4 cọc, 2 thanh + thanh chéo cổng |
| 16 | Hòm / thùng | ✅ | 3 hòm, 4 thùng |
| 17 | 3 thông | 🟡 | đủ số, tán tầng; trông cách điệu hơn concept |
| 18 | Bến gỗ 6 cọc | ✅ | ngang bờ cỏ |
| 19 | Thuyền 3 ghế, trống | ✅ | |
| 20 | Đường cuội | 🟡 | dải nền cuội + cuội nổi theo đúng tuyến; cuội nhỏ, ít nổi khối hơn tranh |
| 21 | Bậc đá 9 bậc | 🟡 | có, nhưng khó đọc từ góc hero |
| 22 | Cổ thụ | ✅ | TRELLIS: thân bện bạc vân ngọc, tán cụm cầu hoa pha lê, khớp pixel ngọn và tán |
| 23 | Rễ rủ vách | 🟡 | rễ gốc TRELLIS + 14 rễ code; rễ rủ vách thưa hơn concept |
| 24 | Núi đá sau | 🟡 | khối lởm chởm liền chân rộng; mỏm phải còn nhọn mảnh như trụ |
| 25 | Bụi hoa trắng | ✅ | 9 khóm |
| 26 | Cỏ / rêu | 🟡 | ô liu sáng; thiếu vân cỏ rêu đậm nhạt như tranh |

Tổng: **10 ✅ · 15 🟡 · 1 ❌** (thác trên). Bố cục + cao độ khớp concept (OVL chồng mờ: cây, cầu, N4, cổng, hồ, bến, thác dưới trùng); chất liệu và độ chi tiết nhỏ (ngói, cuội, rêu) còn kém tranh.

### Phản hồi anh sau bản chính thức — 2026-11-29 (vòng sửa v6)

| # | Lỗi anh chỉ (ảnh nhìn từ trên trong app) | Nguyên nhân | Sửa |
|---|---|---|---|
| E1 | Thác trên "chảy ra từ không khí", concept chảy ra từ núi | tấm thác đứng cách mặt núi ~1,5 m, đỉnh thác không có đá | vách đá lưng thác áp sát, tảng đá đỉnh (nước ra dưới tảng), 2 cột đá 2 bên khe từ hồ chân thác tới đỉnh (`A2R_upper_falls_rocks`) |
| E2 | Thác dưới cũng xấu, như từ không khí | tấm thác bắt đầu ở mép, không nối mặt suối; bị đẩy ra xa vách (bulge 0,7) | dải nước tràn liền từ lòng suối cong qua mép đá; thác sát vách (bulge 0,3); 2 cột đá ôm mép thác (`A2R_lower_falls_rocks`) |
| E3 | Đường lát đá lệch cầu, đi qua nhà | tuyến lấy bằng chiếu ngược từng điểm pixel → lệch trục cầu 1,6 m, điểm phân kỳ; nhà không có cửa | vẽ lại tuyến trên **mặt bằng**: cổng rào → len giữa góc N2/N3 → chiếu nghỉ → chân bậc; đầu bậc → đường trên → **trùng trục cầu**; đầu cầu → cửa N4; nhánh ven hồ → cửa N3 → bến; thêm cửa N1/N3/N4; thùng gỗ dời khỏi nền N3 (chiếu ngược ra nằm trong nhà) |
| E4 | (tự soi thêm) đường là dải xám phẳng | cuội cùng màu nền | nền đường sẫm (vữa) + cuội sáng dày 0,44 m |

| 2026-11-29 | TDD | thêm `test_paths_avoid_houses_and_meet_bridge` (đường × nhà bằng BVH trong `.qa.json` + đầu đường cách đầu cầu < 0,6 m) và `test_falls_attached_to_rock` (đá ôm 2 bên + cao tới đỉnh thác). Trên bản chính thức cũ: **đỏ 3** đúng lý do |
| 2026-11-29 | Nháp v7 → v8 | lần đầu đường chạm bệ N2 + N4 → đường chính rộng 2,0 m len giữa góc 2 nhà, nhánh N4 đi dọc rồi rẽ vào cửa → **14/14**. Kiểm thêm góc nhìn từ trên (`a2_top.camera.json`, el 55°) → `screenshots\TOP_final.png` |
| 2026-11-29 | Dựng chính thức lại | job **#333** `assemble_glb` → **413.799 tam giác**, test **14/14**; ảnh xem trước #334 → `CMP_final.png`, `OVL_final.png` (ghi đè bản trước); QA4 chụp lại trong app → `QA4_final_*` + `_sheet` (4 ảnh khác nhau) |

Tự chấm sau vòng sửa: #4 thác dưới ✅ (nối suối, đá ôm) · #5 thác trên ❌ → 🟡 (ra từ khe đá dưới tảng đỉnh; vẫn hẹp hơn concept) · #20 đường cuội 🟡 → ✅ (nối đúng cầu/cửa/bậc, không qua nhà, thấy từng viên). **Tổng: 11 ✅ · 15 🟡 · 0 ❌.**

### Phản hồi anh lần 2 — 2026-11-29 (vòng sửa v7)

| # | Lỗi anh chỉ | Nguyên nhân | Sửa |
|---|---|---|---|
| F1 | Lỗi ở cầu thang | bậc đặt theo cao độ cứng nhưng địa hình quanh bậc là thềm cổng 10,5 / chiếu nghỉ 7 → bậc bị **vùi trong đất**, chỉ lộ thanh má bậc như tấm ván dốc bắc qua hố; má 2 bên che mặt bậc | khoét **rãnh dốc** trong lưới cao độ dọc tuyến bậc (`eldarin_real_layout.STAIRS_*`), 9 bậc đá đặc ngồi lộ trên dốc; má bậc là tường đá xây theo dốc chỉ phía thềm cổng, phía ngoài để hở như concept |
| F2 | Thác trên vẫn lỗi — concept: nước bắt nguồn từ đá **phía sau cây** | thác chỉ ra từ khe đá, không có nguồn nước phía trên | suối nguồn `A2R_upper_spring_stream`: hồ nhỏ rỉ nước sau gốc cây → lòng suối trên dải đá cao, bờ đá 2 bên → tràn ra mép thác; bỏ tảng đỉnh + mỏm trụ chắn đường suối |
| F3 | (tự soi) vách đất trơn sọc dọc bên phải đỉnh bậc | vùng cấm đá quanh bậc có đầu tròn bán kính ~3,7 m; vùng cấm quanh nhà là hình tròn bán kính 6 m | vùng cấm nhà = chữ nhật nở 0,8 m; vùng cấm bậc sát thân bậc; vùng cấm đường xét cao độ (đá chân vách thấp hơn mặt đường vẫn đặt). Vách ngay sau N3 nằm sát tường hậu (nhà tựa vách như concept) nên không đặt đá được |

| 2026-11-29 | TDD | thêm `test_upper_falls_fed_from_behind_tree` (suối nguồn cao ≥ đỉnh thác, bắt đầu cách thác ≥ 4 m về phía cây) + `test_stairs_steps_visible` (`stairs_exposed` ≥ 8/9 bậc lộ trên mặt đất, raycast trong Blender). Trên bản trước: **đỏ 3** đúng lý do. Sửa 1 lỗi của chính test: tiền tố `A2R_upper_falls` khớp lẫn `A2R_upper_falls_rocks` → thêm `exact=True` |
| 2026-11-29 | Nháp v9 → v13 | 16/16; kiểm thêm góc cầu thang (`a2_stairs.camera.json`) + góc thác từ bên phải → `screenshots\STAIRS_final.png` |
| 2026-11-29 | Dựng chính thức lại | job **#348** `assemble_glb` → **417.727 tam giác**, test **16/16**; ảnh xem trước #349 → `CMP_final.png`, `OVL_final.png`; QA4 chụp lại trong app (4 ảnh khác nhau, chênh 16–25) |

Tự chấm sau vòng sửa: #5 thác trên 🟡 → ✅ (nguồn sau cây, chảy qua khe đá rồi đổ như concept) · #21 bậc đá 🟡 → ✅ (9 bậc lộ, tường đá phía thềm cổng, nối đường dưới–đường trên). **Tổng: 13 ✅ · 13 🟡 · 0 ❌.**

### Phản hồi anh lần 3 — 2026-11-29/30 (vòng sửa v8, thác trên)

| # | Lỗi anh chỉ | Nguyên nhân | Sửa |
|---|---|---|---|
| G1 | Thác trên nhìn vào thấy **cạnh bên** của thác, concept nhìn thẳng mặt thác | tấm thác dựng theo hướng đỉnh→chân (dọc tia nhìn hero) → từ góc hero chỉ thấy bề dày | bề rộng thác lấy theo **hướng ngang khung hình hero** (`lay._basis()`), mặt phồng hướng về camera; suối nguồn rẽ vào khe ngay sau mép thác, 2 tảng má khe + tảng trán trên khe để nước tuôn ra từ giữa đá |
| G2 | Thác phải **liền một dòng**, tự nhiên | 3–6 dải rời có khe hở | màn thác liền khối kín `falls_curtain` (26×14 ô, mép lượn, gợn nhẹ, cong ra khỏi mép rồi rơi thẳng) |
| G3 | (anh dặn 2026-11-30) không ô vuông, nhỏ gọn, mềm mại | vật liệu nước dùng chung (vân gợn mặt hồ) lặp thành ô khi dựng đứng; thác rộng 2,9 m, vọt 0,75 m | vật liệu riêng `A2R_falls_streak`: sọc dọc mềm trắng sủi xen ngọc trong (lặp liền 2 chiều), UV kéo theo chiều rơi; rộng 2,1 m, vọt 0,35 m, mép thon, mỏng; 2 cột đá khép vào ôm dòng |

| 2026-11-29 | TDD | thêm `test_upper_falls_faces_hero_camera` (`upper_falls_facing` = rộng theo ngang khung hình / sâu theo tia nhìn ≥ 2). Bản chính thức trước: **đỏ** đúng lý do |
| 2026-11-30 | Nháp v14 → v17 | v14 quay mặt (5,4) nhưng 3 tấm rời + ô vuông → v15 màn liền → v16 vật liệu sọc + gọn → v17 trắng sủi, bớt bóng, mặt phẳng hơn (4,1). 17/17. `screenshots\FALLS_final.png` (cạnh concept) |
| 2026-11-30 | Dựng chính thức lại | job **#353** `assemble_glb` → **417.903 tam giác**, test **17/17**; ảnh xem trước #354 → `CMP_final.png`, `OVL_final.png`; QA4 chụp lại trong app (qa4.mjs thêm bước thu gọn bảng "Cụm chi tiết" đang mở che mô hình) |

Tự chấm: #5 thác trên giữ ✅ (mặt thác nhìn thẳng, liền dòng trắng sủi ra từ khe đá, nguồn sau cây). **Tổng: 13 ✅ · 13 🟡 · 0 ❌.**

### Phản hồi anh lần 4 — 2026-11-30 (vòng sửa v9, màu thác + thác dưới)

| # | Lỗi anh chỉ | Nguyên nhân | Sửa |
|---|---|---|---|
| H1 | Màu thác lệch pha màu nước (cả hồ trên lẫn hồ dưới) | thác trắng xám xanh (0,36/0,66/0,70 → trắng) còn nước hồ/suối ngọc lam bão hoà | vật liệu `A2R_falls_streak` lấy đúng màu nước: nền = `WATER_SHALLOW`, sọc sáng = `WATER_CAUSTIC` (hằng số dùng chung với vật liệu `water`), trắng sủi chỉ trên đỉnh sọc |
| H2 | Thác dưới còn ô vuông, chưa mềm | thác dưới vẫn là dải rời `falls_sheet` + vật liệu `falls` (vân gợn mặt hồ dựng đứng) | thác dưới = màn liền `falls_curtain` như thác trên (rộng 3,6 m, quay mặt ra người xem theo dòng suối), dải tràn qua mép cùng vật liệu sọc; 2 cột đá khép 2,65 m. Bỏ `falls_sheet` + vật liệu `falls` (không còn nơi dùng) |

| 2026-11-30 | TDD | thêm `test_both_falls_use_streak_material` (2 thác chỉ dùng `A2R_falls_streak`, không còn vật liệu `A2R_falls`). Bản chính thức trước: **đỏ** đúng lý do |
| 2026-11-30 | Nháp v18 → v19 | v18 cùng tông nhưng hơi đặc màu → v19 tăng nhẹ sọc trắng. 18/18 |
| 2026-11-30 | Dựng chính thức lại | job **#357** `assemble_glb` → **420.135 tam giác**, test **18/18**; ảnh xem trước #358 → `CMP_final.png`, `OVL_final.png`, `FALLS_final.png` (2 thác cạnh concept); QA4 chụp lại trong app (4 ảnh khác nhau, chênh 16–25) |

Tự chấm: #4 thác dưới ✅ (màn liền, sọc mềm, cùng tông nước) · #5 thác trên ✅. **Tổng: 13 ✅ · 13 🟡 · 0 ❌.**

### Tinh chỉnh cục bộ 3 hạng mục theo yêu cầu anh — 2026-12-05 (Antigravity, `v20 → v24`)

- **Phạm vi bảo toàn 100%:** Đại Cổ Thụ Ánh Sáng (`A2R_sacred_tree`) & bệ rễ đỉnh núi (`A2R_tree_roots_cliff`, `A2R_rear_peaks`), khối cao nguyên đá rêu 40×40 m, suối + 2 tầng thác + hồ ngọc lam (`A2R_lake_water`, `A2R_stream_water`, `A2R_lower_falls`, `A2R_upper_falls`, `A2R_falls_splash`, `A2R_upper_spring_stream`), cầu vòm đá 4 trụ cầu (`A2R_stone_bridge`), bến gỗ 6 cọc + thuyền trống 3 ghế (`A2R_timber_dock`, `A2R_rowboat`), cổng vòm đá rêu + 5 đèn lồng (`A2R_arch_gate`, `A2R_standing_lanterns`), và giữ nguyên 100% `eldarin_sanctuary_village_parts.py` của Bản cơ khí.
- **3 hạng mục phẫu thuật cục bộ:**
  1. **Đúng 2 căn nhà khung gỗ mái đá đẹp và cân đối nhất (`A2R_house_N1`, `A2R_house_N2` — dọn bỏ `N3`, `N4` cũ):**
     - `N1` trên thềm làng trái `(-13,5; -11,2; z=4,0 m)`: `w = 6,2 m, d = 8,2 m, wall = 3,35 m, rise = 4,05 m` (`rise/w = 0,653` hài hòa thay cho mái nhọn `1,08` cũ), bệ đá chìm sâu `-1,55 m` (`ground_gap_m = 0,0 m`), kèo hồi gỗ + cửa sổ gác + bồn hoa gỗ + kính ánh đèn ấm, sảnh hiên gỗ cửa pano quay đúng hướng sân làng kèm 3 bậc thềm đá, cửa mái (`dormer`) và ống khói đá rêu 2 ống sành.
     - `N2` bên kia cầu vòm đá `(16,2; 14,6; z=11,0 m)`: `w = 4,7 m, d = 5,4 m, wall = 2,85 m, rise = 3,05 m` (`rise/w = 0,649`), mái hiên gỗ lợp đá phiến + 3 bậc thềm đón lối cầu, cửa sổ tròn đầu hồi và ống khói đá rêu 1 ống sành.
  2. **Đường lát sỏi/đá cuội màu tự nhiên uốn cong mượt có gờ đá viền + 4 nhịp cầu thang đá đàng hoàng:**
     - Nội suy 7 nhánh đường bằng `Centripetal Catmull-Rom` (`max_turn_deg = 7,05° <= 18°`), dải nền sỏi vòm nhẹ kín `2-manifold`, rải cuội suối đa sắc xám ấm – nâu cát – rêu phong (`cobble_mean_luma = 0,342`, bỏ hoàn toàn dải trắng bệt gãy khúc cũ) nghiêng theo pháp tuyến 3D mặt dốc, viền **`110` viên đá gờ (`A2R_path_curbs`, `max_curb_gap_m = 0,0 m`)** tự động mở khe tại mọi ngã ba/miệng thang/cầu/cửa (`blocked_mouths == []`).
     - Thiết kế lại **4 nhịp cầu thang đá (`2-manifold` má thang đặc liền khối + 4 trụ vuông mũ đá, `100%` bậc lộ rõ, nối khít `end_gap_z_m = 0,0–0,027 m`)**:
       + `A2R_dock_stairs`: `9` bậc (`slope = 28,73°`, `riser = 0,213 m`, `tread = 0,389 m`) nối thẳng mặt ván `A2R_timber_dock` (`z = 0,80 m`) lên đường dạo ven hồ (`z = 2,72 m`), đồng thời mở hốc bờ giải phóng phần đầu bến gỗ khỏi cỏ lấp.
       + `A2R_stone_stairs` (hệ 2 nhịp qua chiếu nghỉ đá giữa `z = 6,80 m` có gờ lan can đá rêu): Nhịp dưới `13` bậc (`slope = 28,38°`, `z = 3,98 → 6,80 m`) + Nhịp trên `19` bậc (`slope = 29,91°`, `z = 6,80 → 11,00 m`).
       + `A2R_arch_stairs`: `3` bậc bản rộng (`slope = 15,85°`, `z = 10,50 → 11,00 m`) nối liền Sân Cổng vòm đá rêu sang đường Thềm giữa.
       + Đồ thị đi bộ `walk_graph`: `50` nút liên thông `100%` tới đủ `8/8` đích (`dock`, `fence_gate`, `house_N1`, `mid_landing`, `arch_gate`, `bridge_west`, `bridge_east`, `house_N2`).
  3. **Trang trí khuôn viên thềm làng thoáng đẹp, chừa thông thoáng lối đi (`decor_path_overlaps == []`):**
     - `4` cây tùng/thông phân tầng mềm (`A2R_pines`), `4` cây lá tán nhỏ đa tầng tơi xốp (`A2R_village_trees`), `20` tảng đá rêu tiểu cảnh (`A2R_garden_moss_rocks`), `14` khóm hoa cỏ 3 màu trắng – vàng nắng – lam ngọc (`A2R_flower_bushes`), `2` dãy hàng rào gỗ mộc chừa cổng rộng (`A2R_wooden_fence`), ghế băng gỗ chân đá ngắm hồ + kiện gỗ/thùng rượu (`A2R_wooden_crates`, `A2R_barrels`) và `5` đèn đá sân vườn ánh cam ấm (`A2R_village_lanterns`).
- **Đóng gói chính thức & Nghiệm thu:**
  - Chuyển thư mục nướng PBR tạm trong `assemble_eldarin_sanctuary_village.py` về dưới `OUT_GLB.parent` (`_tmp_baked_*`).
  - Đóng gói `job #1107` (+ preview `#1108`) → `clockwork\eldarin-sanctuary-village.glb` (`20,29 MB`, **`345.490` tam giác**), `test_eldarin_sanctuary_village_real.py` **`21/21` OK**, `test_eldarin_sanctuary_village_mechanism*.py` **`13/13` OK**.
  - Chụp mới `CMP_final.png`, `TOP_final.png`, `CLOSEUP_courtyard_final.png`, `STAIRS_final.png` và 4 góc `QA4_final_{0,90,180,270}.png` + `QA4_final_sheet.png` trên `akunarch.exe` (đã reload xả cache WebGL, thu ngăn kéo `.glb`, tắt `⊞ Thước`, 4 mã SHA-256 khác nhau: `2c72ea144907`, `43dda685c3be`, `fddc71966fb2`, `14b488b28f72`).

Ruling: R8 Giảm từ 4 nhà xuống đúng 2 căn nhà cân đối (`N1` trên thềm làng trái `rise/w = 0,653`, `N2` bên kia cầu vòm đá `rise/w = 0,649`) — giải phóng trọn khuôn viên trung tâm thềm làng khỏi cảnh chật chội của cụm `N2+N3` cũ mà vẫn giữ đối trọng kiến trúc trái – phải qua cầu vòm đá.
Ruling: R9 Tách độ chênh cao `z = 2,72 → 11,00 m` thành đường dạo thoải êm (`< 7°`) kết hợp hệ cầu thang đá 2 nhịp qua chiếu nghỉ phẳng `z = 6,80 m` (`13` bậc `28,38°` + `19` bậc `29,91°`) kèm bậc xuống bến `9` bậc (`28,73°`) và bậc sang sân Cổng vòm `3` bậc (`15,85°`) — triệt tiêu hoàn toàn cầu thang dốc đứng `46,5°` cũ và giải phóng đầu bến gỗ khỏi cỏ lấp.
Ruling: R10 Khóa trần kẹp biên ngang `|zg - zc| <= 0,55 m` trên dải đường/gờ đá viền và dừng tường kè Cổng vòm tại `(-7,65; 2,75)` kèm 7 tảng đá granite rêu che vách `16 m` — triệt tiêu hoàn toàn mấu đường leo vách cao nguyên (`max_z < 11,5 m`) và che kín vách lưới sau sân Cổng vòm.

### Tinh chỉnh lần 2 & lần 3 theo 4 ảnh anh khoanh đỏ trên `akunarch.exe` — 2026-12-05 (Antigravity, `v25 → v29`)

- **Các điểm anh chỉ ra trực tiếp trên `akunarch.exe`:**
  1. **Bộ rễ Đại Cổ Thụ bị cắt ngang không tự nhiên ở cả mặt trước lẫn mặt sau + có mảnh đá/rễ rời phía sau:**
     - *Nguyên nhân:* `a2r_sacred_tree.glb` trước đây dùng `bmesh.ops.delete(z < zcut)` cắt phẳng đáy ở `z = 18,04 m` trên nền gò hạ xuống `16,0 m` (tạo khe hẫng `> 2 m` dưới hai cánh rễ trước & vệt cắt dao ngang trên gò cỏ trơn mặt sau), đồng thời còn dính lưỡi đá nền Pixal3D tại `y ∈ [15,5; 21,3], r > 4,55 m` phía sau thân cây.
     - *Giải pháp (`v25 → v29`):*
       + Đắp quần thể **`34` tảng đá granite phủ rêu trầm (`A2R_tree_base_boulders`, `2-manifold`)** ôm kín `360°` quanh chân gốc cây + bổ sung `13` tảng đá vách che kín mảng vách thẳng đứng dưới rễ trái-trước (`y ≈ 6,1..7,7 m`).
       + Cắt sạch lưỡi đá thừa mặt sau + vá kín biên lưới (`holes_fill` + `triangulate`), lọc sạch đảo vụn vùng thấp bằng `KDTree(6 mm)` (`detached_low_islands = 0`, `back_shard_verts = 0`).
       + Thu nhẹ mọi mút rễ vươn lố ra ngoài mép vách `16 m` vào đúng lòng đá rêu (`zg >= 16,05 m`) rồi vuốt cong toàn bộ dải viền chân rễ `360°` cắm ngập sâu `-0,42 m` vào đất đá (`max_360_gap_m = 0,0 m` trên cả `24/24` quạt góc), kết hợp `13` mạch rễ có gân vỏ lồi lõm luồn kẽ đá mặt trước & `10` mạch rễ bò sát đá mặt sau (`_gnarled_root` khử ống tròn trơn và khử sọc vằn UV).
  2. **Đoạn cầu thang và ngã rẽ trên thềm giữa trông kỳ cục, đường cuội xếp ô vuông cứng:**
     - *Giải pháp:* Bỏ hẳn cầu thang hộp phụ `A2R_arch_stairs` và toàn bộ `8` trụ bê tông vuông + má hộp cứng; vuốt liền thảm cỏ `z_arch` (`10,50 → 11,00 m`, dốc êm `3,5°`), dựng **1 nhịp cầu thang đá phiến sườn đồi tự nhiên duy nhất (`STAIRS_MAIN`: `22` bậc lộ `100%`, `slope = 30,90° <= 31,8°`, hai bên kè đá cuội rêu thấp ngoài mép bậc không che lòng thang)** dẫn lên ngã ba chữ Y bo phễu mượt (`fork_upper = (-2,15; 3,82)`) tách êm sang Cổng Vòm & Cầu Vòm Đá (`0` gờ đá cắt ngang đầu bậc); đổi mặt đường sang nền cát sỏi núi ấm đan phiến cuội đa giác bo tròn `6–8` cạnh khít mạch (`curb_stones = 131`, `max_turn_deg = 11,63°`).
  3. **Tinh giản đèn & bến đậu thuyền theo chỉ đạo anh:**
     - Xóa sạch toàn bộ đèn trụ sân vườn (`A2R_village_lanterns = 0`) và đèn đứng lẻ (`A2R_standing_lanterns = 0`), **chỉ giữ duy nhất `1` chiếc đèn lồng sắt lớn ánh cam ấm treo từ chính giữa viên đá khóa đỉnh Cổng Vòm thả thẳng xuống (`arch_hanging_lanterns = 1`, `lanterns = 1`)**.
     - Xóa bỏ chiếc thuyền lẻ (`A2R_rowboat`), **chỉ giữ lại bến đậu thuyền 6 cọc gỗ (`A2R_timber_dock`)** nối khít với nhịp bậc đá `A2R_dock_stairs`.
- **Đóng gói chính thức & Nghiệm thu kép:**
  - `job #1158` (`assemble_glb`) + `#1159` (`render_preview_card`) → `projects\eldarin-sanctuary-village\clockwork\eldarin-sanctuary-village.glb` (`19,96 MB` JPEG+Draco, **`338.838` tam giác** `<= 600k`, `17/17` khối đặc `2-manifold`, `overlaps == []`, `decor_path_overlaps == []`).
  - Bộ test Bản thật `test_eldarin_sanctuary_village_real.py`: **`22/22` OK (`0,003s`)** · Bộ test Bản cơ khí `test_eldarin_sanctuary_village_mechanism*.py`: **`13/13` OK (`0,043s`)**.
  - Ảnh cận cảnh nghiệm thu: `CMP_final.png`, `CLOSEUP_front_roots_final.png`, `CLOSEUP_back_roots_final.png`, `CLOSEUP_top_fork_final.png` và 4 góc xoay `QA4_final_{0,90,180,270}.png` + `QA4_final_sheet.png` trên `akunarch.exe` (tắt `⊞ Thước`, đóng ngăn kéo `.glb`, 4 SHA-256 mới: `4454d94c5fe3`, `c5acb7473d3e`, `ca1a022903b8`, `9422857d308e`).

Ruling: R11 Thay cắt phẳng đáy `a2r_sacred_tree.glb` bằng thuật toán thu mút rễ vào trong vành đá `zg >= 16,05 m` + vuốt cong viền đáy `360°` chìm `-0,42 m` vào quần thể `34` tảng đá granite rêu `A2R_tree_base_boulders` (`max_360_gap_m = 0,0 m`, vá kín chỗ cắt lưỡi đá sau `back_shard_verts = 0`) — triệt tiêu hoàn toàn vệt cắt dao ngang cả mặt trước lẫn mặt sau mà không kéo biến dạng UV rễ xuống vách `11 m`.
Ruling: R12 Bỏ thang phụ `A2R_arch_stairs` và toàn bộ 8 trụ vuông má hộp, vuốt liền thềm Cổng vòm `10,50 → 11,00 m` (`3,5°`) và gom về 1 nhịp cầu thang đá phiến sườn đồi tự nhiên `22` bậc (`slope = 30,90°`) mở thẳng ra ngã ba chữ Y bo phễu mượt `(-2,15; 3,82)` trên nền cát sỏi núi ấm lát cuội đa giác `6–8` cạnh — xóa sạch cảnh giao cắt rối mắt ở đầu cầu thang.
Ruling: R13 Tinh giản toàn bộ đèn trụ/đèn đứng ngoài trời và bỏ thuyền gỗ lẻ theo chỉ đạo trực tiếp của tác giả — giữ đúng `1` đèn lồng sắt treo chính tâm đỉnh Cổng Vòm (`lanterns = 1`) và giữ bến gỗ 6 cọc `A2R_timber_dock` thoáng sạch trên mặt hồ ngọc lam.

---

## BẢN CƠ KHÍ CHUYỂN ĐỘNG THẨM MỸ (`horological_idle`, Chế độ C) & ĐỢT NÂNG CẤP BÁM SÁT 1:1 ẢNH GỐC (`v4 → v8/final`) — 2026-12-07 (Antigravity)

- **Nguồn đối chiếu 1:1:** [`concept_house_a2_eldarin_sanctuary_clockwork_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_a2_eldarin_sanctuary_clockwork_hero.jpg) (`1024 × 1024`), triển khai theo `SKILL.md` & `KINH_NGHIEM.md §18`, **kèm 2 điều chỉnh theo chỉ đạo trực tiếp của tác giả**:
  1. **Giữ đúng `2` ngôi nhà trong thôn giống Bản thật (`CW_house_N1`, `CW_house_N2`, `house_count == 2`)** — bỏ hoàn toàn 2 nhà phụ `H2`, `H3`.
  2. **Bỏ hoàn toàn `4` chiếc đèn ở Cổng Vòm (`portal_lanterns == 0`)** — chỉ giữ vòm đồng đúc liền mượt, bậc mặt số thiên văn và Đại hồng chung `CW_portal_bell` đung đưa chính tâm.
- **Bước 1 — Giải Camera Hero Cơ Khí Độc Lập (`camfit_mech.py`):**
  - Khớp 16 mốc tọa độ 3D ↔ pixel đạt **`RMS = 3,88 px <= 6,0 px`** (`cam_loc = [67,0207; -73,6602; 43,6093]`, `target = [-0,3110; 0,3840; 9,1813]`, `lens = 84,77 mm`). Lưu sang `eldarin-sanctuary-village_mechanism.camera.json`, toàn bộ các job render xem trước (`v1 → v8` và `final`, `#1403..#1419`) truyền `slug = null` **bảo toàn nguyên vẹn 100% Bản thật (`19,96 MB`, `sha256 = 8737b1e579329799`)**.
- **Bước 2 & 3 — Tự Soi Khung Cắt `1:1` Và Gọt Sát Ảnh Gốc Qua `v4 → v8/final` (Đủ 3 Tầm Nhìn `HERO` + `OVERHEAD 90°` + `CLOSEUP`):**
  1. **Bệ hộp thép bạc satin ấm & vỏ hộp đồng hồ cong 2 bàn xoay (`CW_chassis_body` `2-manifold`, `open_edges = 0`):** Chuyển sàn bệ sang thép bạc pewter ấm (`base_override_linear = (0,55; 0,54; 0,52), metallic = 0,54, rough = 0,45, uv = 0,11`) triệt tiêu hoàn toàn ám xanh da trời HDRI; bổ sung vách hộp cong bán nguyệt dưới Bàn xoay Cổng Vòm & Bàn xoay Đông (xóa dáng chân nấm mảnh mà vẫn mở toang hốc `g_alcove_*` và Hầm Bánh Răng Phải `g_vault_giant` dày `420 mm`), hạ trụ mố cầu phải dừng gọn dưới vành răng đôi Bàn xoay Đông (`z_top = 4,32 m`, bỏ dốc bê tông thừa) và gắn `4` bảng đồng trơn không chữ (`CW_brass_plaque_blank_0..3`, Luật L4).
  2. **Khay hồ đồng vàng đánh bóng (`CW_brass_lake_tray`), Bến & Thuyền song song cạnh mặt tiền (`rz = 0°`) & 3 Bánh guồng thác rỗng nan hoa (`g_roller_0..2`):** Kênh nước ngọc lục bảo chữ S viền nẹp đồng uốn ôm trọn 2 đảo bánh răng đồng (`g_lake_pinion_l`, `g_lake_pinion_r`) cùng 2 lớp sóng `2-manifold` (`CW_s_stream_wave_0..1`) và 2 xoáy ốc 3D tự xoay (`CW_vortex_disc_L/R`); xoay `CW_timber_dock` & `CW_rowboat` về `rz = 0°` nằm song song cạnh mặt tiền đúng 1:1 ảnh gốc; đúc lại 3 rulô Thác Dưới với **vành đồng vàng trơn bo cạnh rỗng lòng `2-manifold` + 6 nan hoa đồng mở + bánh răng trung gian lùi vào khe trục**; xoay 4 Đại bánh răng Thác Trên (`g_upper_wheel_0..3`, dày `460 mm`) sang phối cảnh 3/4 (`uw_ax = (0,38; 0,925; 0)`) và dịch Thác Trên + Hồ Thượng Nguồn ra khoảng thoáng `(6,25; 7,35)` sau cầu.
  3. **Trống cơ khí 2 lớp bánh răng & Đại Cổ Thụ Cáp Bạc – Lá Đồng Chạm Lọng Xuyên Sáng Tròn Đầy `360°` (`0` cành phụ lơ lửng):** Hạ bezel hào xuống `z = 7,45 m` lộ `16` bánh răng lồng 2 lớp (`g_drum_cage_0..7` + `g_drum_upper_0..7`) + cổ trụ thép bạc khảm 3 đại hồng ngọc + vành răng vương miện `g_drum_crown_ring` + con lắc `CW_pendulum`; tinh chỉnh shader cáp bạc 86% pewter satin + 18 bắp rễ chữ S ôm sát cổ trống cắm xuống hào `360°`, đúc **46 lá đồng kim hoàn chạm lọng rỗng ruột xuyên sáng thật 3D (`2-manifold`)**, các đóa sen/thược dược pha lê cắt giác mượt và đặt **2 viên đại pha lê giọt nước nằm chính tâm lòng 2 vành bánh răng vàng `g_canopy_0`, `g_canopy_1`** (`canopy_xy_aspect = 0,9878`, `tree_detached_islands = 0`).
  4. **Kiến trúc thượng tầng đúng `2` ngôi nhà (`CW_house_N1`, `CW_house_N2`), Cầu thang `14` đại bánh răng đồng & Cổng Vòm `0` đèn:** Dựng 2 căn nhà khung gỗ đồng Tudor – tường vữa kem ấm – cửa sổ chấn song 6 ô – ngói giáp kim loại 4 sắc độ – ống khói xây đá hộc lồi lõm gắn mũ vít xoắn tự xoay (`N2` đặt tại `(11,45; 8,85), rz = +10°` hướng đầu hồi cửa gỗ ra camera và mở thoáng 100% Thác Trên); mở rộng `14` đại bánh răng bậc thang đặc `stair_tread` (`Ø 1,98 m`, dày `260 mm`) trên sống dầm xoắn thép sẫm tự đỡ; phóng rõ Chìa vặn dây cót 3 khuyên vàng khảm lam ngọc `CW_winding_key` nghiêng góc 3/4 trên quảng trường giữa; đúc vòm Cổng đồng vàng liền khối mượt 36 đốt trên bàn xoay thép bạc (`Z_PORTAL_DAIS = 6,85 m`, **`0` đèn treo/đứng**).
- **Bước 4 — Đóng gói Chính thức & Nghiệm thu Trực tiếp trên `akunarch.exe`:**
  - `job #1415` (`assemble_mechanism_glb`, VRAM peak `1.572 MB`) → [`eldarin-sanctuary-village_mechanism.glb`](file:///E:/Akunarch/projects/eldarin-sanctuary-village/clockwork/eldarin-sanctuary-village_mechanism.glb) (**`9,47 MB`** JPEG+Draco, **`679.044` tam giác `<= 900.000`**, `sha256 = a6485a886e5181e3`, `95` cụm, **`84` bánh răng `2-manifold`**, **`6` trục xoay thượng tầng `2-manifold`**, **`5` dao động tuần hoàn**, `house_count = 2`, `portal_lanterns = 0`, clip `idle` `8,0 s @ 24 fps` khớp `0,000° / 0,000 mm` đầu–cuối, `gear_wall_overlaps == []`).
  - Xanh **100% (`56/56` test)**: `test_eldarin_sanctuary_village_real.py` (`22/22` OK) + `test_eldarin_sanctuary_village_mechanism.py` (`6/6` OK) + `test_eldarin_sanctuary_village_mechanism_glb.py` (`7/7` OK) + `test_mechanism.py` (`21/21` OK).
  - Nghiệm thu trực tiếp trên `akunarch.exe` (`variant: 'mechanism'`, đóng ngăn kéo `.glb`, tắt `⊞ Thước`): `QA4_mech_final_{0,90,180,270}.png` (4 mã SHA-256 độc lập: `e8987fc9bd1720ae`, `e9de410686958ea2`, `91a0cfaff0752f17`, `1c864915da42e60c`) & `MOTION_idle_proof.png` (`t = 0,0s / 1,3s / 3,3s`, **`changed_px = 10.023`**, `max_delta = 250,00`).

Ruling: R14 Hạ thành hào ngoài trống cổ thụ `CW_tree_drum_moat` xuống `z = 7,45 m` kèm cổ trụ trên thép bạc khảm 3 đại hồng ngọc (`z = 9,95..10,85 m`) — lộ trọn 2 lớp `16` bánh răng hoa thị đồng vàng (`g_drum_cage_0..7` & `g_drum_upper_0..7`) giữa 18 bắp rễ cáp bạc chữ S ôm sát cổ trống đúng mặt cắt đồng hồ lộ cơ của ảnh gốc.
Ruling: R15 Giữ đúng `2` ngôi nhà cơ khí giống Bản thật (`CW_house_N1` thềm làng trái, `CW_house_N2` tại `(11,45; 8,85), rz = +10°` sát mép phải Bàn xoay Đông) và bỏ sạch toàn bộ `4` đèn ở Cổng Vòm (`portal_lanterns = 0`) theo lệnh tác giả — vừa giữ đồng bộ kiến trúc với Bản thật vừa mở thoáng 100% Thác Trên & Hồ Thượng Nguồn sau cầu.
Ruling: R16 Chuyển sàn bệ thép sang bạc pewter ấm (`base = (0,55; 0,54; 0,52), metallic = 0,54, rough = 0,45, uv = 0,11`), bọc vách hộp cong bán nguyệt dưới Bàn xoay Cổng & Bàn xoay Đông, hạ trụ mố cầu phải dừng ở `z = 4,32 m` dưới vành răng đôi, xoay Bến gỗ & Thuyền về `rz = 0°` song song cạnh mặt tiền và đúc 3 bánh guồng Thác Dưới vành đồng trơn rỗng lòng 6 nan hoa (`open_edges = 0`) — khử sạch ám xanh da trời HDRI, xóa dáng bàn xoay chân nấm và khớp sát 1:1 từng khung cắt `ZOOM_mech_final_*`.
Ruling: R17 Neo trực tiếp `16` bánh răng đồng trên tán (trong đó `2` viên đại pha lê giọt nước đặt trùng tâm bụng `z_local = 0` với `g_canopy_0`, `g_canopy_1`), các cụm hoa pha lê cắt giác và `46` chiếc lá đồng kim hoàn chạm lọng rỗng ruột xuyên sáng thật 3D vào cành điêu khắc thật của `a2_ancient_trunk.glb` qua `KDTree` — đạt tán tròn đầy `360°` (`canopy_xy_aspect = 0,9878`) với `0` cành phụ rời lơ lửng (`tree_detached_islands = 0`).


---

## ĐẬP ĐI XÂY LẠI 100% BẢN CƠ KHÍ SÁT 1:1 ẢNH GỐC (`r1 → r5/final`) — 2026-12-07 (Antigravity)

- **Chỉ đạo trực tiếp của tác giả:** Đập bỏ hoàn toàn bản cơ khí cũ (vốn dùng phôi vỏ cây sơn sọc xanh, mặt sàn `metal_plate_02` chia ô gạch, thác nước đứt đoạn và thiếu 2 nhà + 4 đèn cổng), đo đạc lại từ đầu trên lưới pixel `1024 × 1024` và **tái hiện chuẩn ~100% ảnh gốc `concept_house_a2_eldarin_sanctuary_clockwork_hero.jpg` trước tiên**.
- **Kết quả đóng gói chính thức (`job #1474`):** `eldarin-sanctuary-village_mechanism.glb` (`7,89 MB` JPEG+Draco, `768.080` tam giác `<= 900.000`, `sha256 = f0d923c81f7e3616`, `85` bánh răng `2-manifold`, `97` node chuyển động mượt trong clip `idle` `8,0 s @ 24 fps`, `gear_wall_overlaps == []`, Bản thật `sha256 = 8737b1e579329799` nguyên vẹn 100%, **`57/57` unit test xanh 100%**).

Ruling: R18 Cấm vĩnh viễn việc nhập phôi vỏ cây điêu khắc `a2_ancient_trunk.glb` + map sọc `CW_silver_turquoise_braid` cho Bản cơ khí A2; thay bằng hệ dây cáp kim loại bạc tròn 3D đan bện thật (`_add_braided_silver_bundle`: đôi sợi bạc tròn `r = 0,46·hw` tách `0,60·hw` kẹp 1 sợi dây thép tôi xanh mảnh `15%` `r = 0,28·hw` lọt sâu dưới đáy rãnh chữ V + 6 sợi dây bạc tròn nguyên chất đan chéo `42°` qua eo thân & chẻ nhánh chữ S) kết hợp lõi thân đặc cắm sâu `14 cm` vào cổ trụ Hồng Ngọc (`0,00 mm` hở chân lõi) — tái hiện đúng 100% chất dây kim loại đan vào nhau của cây gốc từ mọi góc xoay `360°`.
Ruling: R19 Hiệu chuẩn cao độ & tâm Trống Đại Cổ Thụ về `TREE_CW_CENTER = (-4,03; 9,09)`, thành hào thép nguyên vành `Z_DRUM_MOAT_TOP = 8,28 m`, vành răng vương miện vàng `g_drum_crown_ring` nâng lên `z = 11,72 m` (`+2,04 m` so với bản cũ), cổ trụ bạc khảm Hồng Ngọc tại `z = 12,78 m` (`u = 558, v = 398 px` khớp `< 2 px` lưới ảnh gốc) và đế cổ rễ `Z_TRUNK_SEAT = 13,52 m`, đồng thời nâng Bàn xoay Cổng Vòm lên `Z_PORTAL_DAIS = 7,42 m` tại `(-12,12; 2,92)` — triệt tiêu hoàn toàn hiện tượng rễ cây duỗi thẳng như chân bạch tuộc do bệ trống đặt quá thấp mà vẫn giữ khoảng cách an toàn `10,18 m > 10,035 m` (`0` va chạm BVH).
Ruling: R20 Loại bỏ hoàn toàn map `metal_plate_02` trên toàn bộ bệ máy thép xám & khay hồ đồng vàng để xóa sạch đường kẻ chia ô gạch; thay bằng vật liệu PBR kim loại phay xước liền tấm `_build_seamless_brushed_metal` kèm hàng ốc vít cơ khí đầu xẻ rãnh 3D (`add_slotted_screw`), thanh nẹp ghép tấm tán đinh và miệng hốc đồng âm sàn.
Ruling: R21 Căn thẳng hành lang thủy lực Bắc–Nam (`X ≈ 5,5..9,3`), đặt Cầu vòm giàn thép chữ X vuông góc qua dòng sông (`(1,35; 5,25)` → `(10,05; 5,05)`), nối liền mạch Hồ Thượng Nguồn từ chân Thác Trên xuyên dưới gầm cầu đổ xuống Thác Dưới qua đủ `3 + 2 = 5` guồng thác nước nối bậc (`g_roller_0..2`, `g_roller_fr_0..1`), thu gọn mố bảng đồng phải `pier_poly = [10,25..11,62] × [2,15..3,55]` dưới gầm Bàn xoay Đông kèm má chắn thép uốn chữ S ôm ngoài guồng thứ 5, và khôi phục đủ `4` căn nhà (`CW_house_H1..H4`) + `4` đèn lồng đồng Cổng Vòm (`CW_portal_lanterns`) khớp `1:1` ảnh tham chiếu.


---

## TINH CHỈNH THEO CHỈ ĐẠO TÁC GIẢ (`r6 → r7/final`: Đúng `2` Nhà Giống Bản Thật, Thác Dựng Đứng `~86°` Có Nước Chảy Liên Tục & Đại Cổ Thụ Cáp Xoắn Thừng `48°` Liền Tuyến) — 2026-12-07 (Antigravity)

- **Đóng gói chính thức (`job #1493`):** `eldarin-sanctuary-village_mechanism.glb` (`7,28 MB` JPEG+Draco, `690.070` tam giác `<= 900.000`, `sha256 = 828f9fae22a6b4ef`, `87` bánh răng `2-manifold`, `113` node chuyển động gồm `14` lưỡi sóng thác chảy liên tục, `gear_wall_overlaps == []`, `house_count == 2`, Bản thật `sha256 = 8737b1e579329799` nguyên vẹn `100%`, **`57/57` test xanh `100%`**, WebGL `MOTION_idle_proof.png` đạt **`changed_px = 11.777`** sáng rực dọc cả 2 tầng thác).

Ruling: R22 Xóa bỏ 2 căn nhà phụ `CW_house_H2`, `CW_house_H3` theo lệnh tác giả để giữ đúng `2` căn nhà đồng bộ 100% với Bản thật (`CW_house_H1` thềm làng trái & `CW_house_H4` bàn xoay Đông), bổ sung 2 bánh răng đĩa âm sàn `g_deck_plaza_west`, `g_deck_plaza_center` và trục tời đồng `CW_dock_capstan_spinner` giúp mặt sân thép phay nguyên khối thoáng rộng, phơi lộ trọn vẹn 12 đại bánh răng cầu thang chữ S.
Ruling: R23 Dựng đứng cả 2 tầng thác lên gần `90°` (`Thác Trên 86,9°`, `Thác Dưới 85,7°`: `ΔY` suốt chiều cao đổ thác chỉ `0,38 m`), bổ sung khối vách đá thép đặc `cliff_back_low/hi` đỡ sau lưng thác, đưa `5` guồng thác nước (`g_roller_0..2` tại `y = 1,06 m`, `g_roller_fr_0..1` tại `y = 0,26 m`) & `2` xoáy nước về sát chân vách thẳng đứng, kéo khay hồ đồng vàng khít tới `y = 2,34 m` và đổi mặt sàn đế sang thép `gunmetal` — xóa sạch 100% dáng cầu trượt nghiêng dài và nền nâu dưới gầm khi xoay góc nghiêng bên hông (`SIDE_PROFILE` / `QA4 270°`), đồng thời chạy `14` lưỡi sóng bọt thác `2-manifold` (`CW_upper_water_flow_0..5`, `CW_lower_water_flow_0..7`) theo vòng băng chuyền khép kín `D-Loop` (`2` chu kỳ/`8,0 s`, hồi ngầm trong vách đặc, `seam = 0,000 mm`) tạo dòng thác đổ sống động trên WebGL.
Ruling: R24 Thiết kế lại Đại Cổ Thụ bằng các tao dây cáp bạc tròn chạy LIỀN MỘT MẠCH không mối nối từ mũi rễ hào thép → sóng chữ S dọc hài hòa `±6,2°` → bậc rễ Bonsai lõm `z = 12,40 m` ôm bệt mặt trống → xoắn thừng `48°` quanh eo thân chữ S → phân luồng trực tiếp thành `14` bó cành `3` tao xoắn ốc vít (`0` nắp cắt cụt ở chạc ba thân cây, `0` sọc sơn xanh giữa rễ!), kết hợp `2` Đại Pha Lê Giọt Nước nhọn **Pear-Cut**, cúc pha lê đa diện + đệm hoa tầng hậu dày mẩy và `44` lá vàng sâm-panh chạm lọng xuyên sáng 3D (`2-manifold`).
Ruling: R25 Tinh chỉnh đợt `r9/final` (`job #1510`, `701.314` tam giác, `sha256 = 911361c88ad30e01`, `57/57` test xanh) theo góp ý trực tiếp của tác giả trên app: (1) thay các khối sóng `D-Loop` lồi cục bướu bằng `14` trục lụa nước hình trụ tròn đối xứng trục `2-manifold` (`CW_upper_water_stream_0..5` & `CW_lower_water_stream_0..7`, vuốt cosin `C¹` hai đầu, bảo toàn UV băng tải dọc `u = s - 0,45·u_z, v = 0,90·u_z - 2·s` không bị `uv_box` ghi đè) song song tuyệt đối với mặt phẳng thác rộng đều `100%` từ đỉnh tới đáy — đạt dòng nước chảy dọc thẳng xuống ở tốc độ `2,08 m/s` với `0,000 mm` gờ bướu lồi; (2) dệt `7` sợi dây thép xanh đen Prussian thanh mảnh hơn (`CW_blued_inlay_wire`, `r = 0,095..0,165 m`) len lỏi đúng rãnh chữ V giữa các tao cáp bạc từ rễ lên thân chữ S ra cành; (3) xóa sạch chìa khóa dây cót `CW_winding_key` và toàn bộ `4` chiếc đèn cổng chuông `CW_portal_lanterns` (`portal_lantern_faces == 0`).
Ruling: R26 Nâng cấp cơ khí & thẩm mỹ đợt `r10/final` (`job #1521`, `752.762` tam giác, `7,64 MB`, `sha256 = 0b7eb5b3cdecf45f`, `99` bánh răng, `58/58` test xanh) theo 4 yêu cầu từ 3 ảnh chụp app của tác giả: (1) xoay thẳng vuông vức `rz_deg = 0,0°` và căn ngay ngắn căn nhà `CW_house_H4` vào lòng Bàn xoay Đông `(11,40; 9,65)` không còn lệch méo hay thò mép; (2) đưa cụm bánh răng hẻm thác trái về sát vách đá hốc dưới cầu & má trái Thác Dưới đúng vị trí ảnh tham chiếu, bổ sung bánh dẫn `g_gorge_left_drive` (`20T, m=68 mm`) ăn khớp thật `100%` với `g_gorge_left_main` (`30T`) & `g_gorge_left_pinion` (`20T`, `D = 1,7000 m`, `60` răng/chu kỳ) kèm khung ổ trục gắn vách & hộp số nối thẳng vào trục guồng thác `g_roller_0`; (3) xóa bỏ hoàn toàn thanh dầm chéo màu tối dưới cầu thang, thay bằng hệ `12` trục thép–đồng đứng thẳng `90°` đồng đều nhau (`r = 0,125 m`, đế mặt bích đồng bộ) mang `11` bánh răng nhỏ `g_stair_sub_1..11` (`16T, m=56 mm`) nằm ngay bên dưới bánh răng lớn `g_stair_1..11` (`32T`) ăn khớp truyền động chính xác với bánh lớn bậc dưới (`D = 1,3440 m`, hai bánh cùng trục quay cùng chiều, hai bánh ăn khớp quay ngược chiều `32×1 = 16×2`); (4) nâng sắc độ `CW_blued_inlay_wire` sang xanh lam ngọc bích ánh kim sáng rõ (`c_lo = [0,032; 0,245; 0,500], c_hi = [0,140; 0,560; 0,860], metallic = 0,42, emit = 0,14`) không còn bị tối đen trên WebGL.
