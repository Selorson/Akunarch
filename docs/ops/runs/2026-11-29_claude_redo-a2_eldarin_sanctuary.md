# Log lần chạy — 2026-11-29 · Claude · Làm lại A2 Eldarin bản thật (`/lam-lai-cong-trinh a2_eldarin_sanctuary`)

| Mục | Nội dung |
|---|---|
| Bắt đầu – kết thúc | `20:45` – `21:55` |
| Kế hoạch / ledger | `docs/redo/a2_eldarin_sanctuary/design.md` · `docs/redo/a2_eldarin_sanctuary/ledger.md` |
| Mục tiêu lần chạy | Dựng lại bản thật `eldarin-sanctuary-village` khớp concept gốc theo cách làm E3 Kyoto, chạy một mạch tới QA 4 góc |
| Trạng thái cuối | ✅ xong + 1 vòng sửa theo phản hồi anh (thác + đường lát đá), rồi vòng sửa lần 2 (cầu thang + nguồn thác trên sau cây), tự chấm **13 ✅ · 13 🟡 · 0 ❌** |

## 1. Việc đã làm
- **Kiểm kê concept:** soi 10 vùng phóng to, ghi 26 hạng mục kèm số đếm → `design.md` §3.
- **Giải camera:** `camfit.py` (LM) ra az −49,6°, el 17,0°, 90 mm, RMS 3,5 px.
- **Dựng địa hình theo vùng vạch trên ảnh:** vạch vùng các thềm trên concept, chiếu ngược biên vùng xuống cao độ, ra lưới cao độ kín. Module thuần numpy `bin/scripts/monuments/eldarin_real_layout.py`.
- **Cổ thụ:** TRELLIS Pixal3D (#320) ra cây 3D thật; nhập với `tilt_x −20` và cắt tấm đế phẳng.
- **Module dựng mới:** `eldarin_sanctuary_village_real_parts.py` (dùng lại `Geo`, `stone_wall` của bản thật Kyoto). Assemble chuyển sang module mới; module cũ (bản cơ khí còn dùng) không đụng.
- **TDD:** `tests/test_eldarin_sanctuary_village_real.py` viết lại 12 test. Trên glb cũ đỏ 9/12 đúng lý do; trên bản chính thức xanh **12/12**. Có kiểm khối kín và không giao nhau qua `.qa.json`; dùng BVH trong Blender.
- **5 vòng render qua hàng đợi** (#323–#327): mỗi vòng lập bảng lỗi A/B/C/D trong ledger rồi sửa.
- **Dựng chính thức:** `assemble_glb` #328 ra 20,0 MB, **407.761 tam giác**; ảnh xem trước #329 chụp góc hero (`clockwork/eldarin-sanctuary-village.camera.json`).
- **QA 4 góc trong akunarch.exe cài đặt:** `QA4_final_{0,90,180,270}.png` + `_sheet`, 4 ảnh khác nhau.

- Vòng sửa theo phản hồi anh (E1–E4, ledger): thác trên/dưới có đá ôm + nối suối; đường lát đá vẽ lại trên mặt bằng nối cầu/cửa/bậc; 2 test mới (đỏ 3 trên bản cũ → 14/14); `assemble_glb` #333 → 413.799 tam giác; QA4 chụp lại.

- Vòng sửa lần 2 (F1–F3, ledger): rãnh dốc cho bậc đá (bậc từng bị vùi), suối nguồn sau cây cấp nước cho thác trên, vùng cấm đá chính xác hơn; 2 test mới (đỏ 3 trên bản trước → 16/16); `assemble_glb` #348 → 417.727 tam giác; QA4 chụp lại.

- Vòng sửa lần 3 (G1–G3, 2026-11-30): thác trên quay mặt ra camera hero, màn thác liền khối, vật liệu sọc dọc riêng (hết ô vuông), gọn và mềm hơn; test `test_upper_falls_faces_hero_camera` (đỏ trên bản trước → 17/17); `assemble_glb` #353 → 417.903 tam giác; QA4 chụp lại.

- Vòng sửa lần 4 (H1–H2, 2026-11-30): màu 2 thác lấy đúng màu nước hồ/suối (hằng số chung), thác dưới thành màn liền vật liệu sọc như thác trên, bỏ `falls_sheet` + vật liệu `falls`; test `test_both_falls_use_streak_material` (đỏ → 18/18); `assemble_glb` #357 → 420.135 tam giác; QA4 chụp lại.

## 2. Lỗi gặp & cách xử lý
- **Thác dựng theo hướng đỉnh→chân nằm dọc tia nhìn** → từ góc hero chỉ thấy cạnh; vật liệu nước mặt hồ dựng đứng bị ô vuông. Thác/màn đứng phải lấy bề rộng theo hướng ngang khung hình và dùng vật liệu sọc dọc riêng.
- **Bậc đá bị vùi trong đất thềm** (anh bắt): công trình đặt cao độ cứng trên lưới cao độ dựng từ vùng ảnh → phải khoét địa hình theo công trình (rãnh bậc) và có test bậc lộ mặt.
- **Tuyến đường chiếu ngược từng pixel lệch cầu và xuyên nhà** (anh bắt): đường/đồ vật phải nối với công trình → vẽ trên mặt bằng theo toạ độ công trình, có test BVH đường × nhà.
- **Bộ công cụ `_archive\p_all\scratch\e3\` đã bị dọn** (camfit, overlay, qa4) → viết lại ở `scratch\redo\a2_eldarin_sanctuary\`. Skill vẫn trỏ đường dẫn cũ.
- **Gán thềm "vùng cao nhất chiếu trúng" bị sai:** thềm cao nuốt thềm thấp phía trước nó. Đổi sang chiếu ngược đa giác biên, tô từ thấp lên cao. Ô bị khuất lấy cao độ hàng xóm thấp nhất, nên vách đứng đúng ở mép trên trong ảnh.
- **Điểm cuối đường dưới chiếu ngược bị phân kỳ** (hàm cao độ có gò): ra điểm (−15,9; 10,2), tạo vệt vùng cấm dài làm mất đá. Thay bằng toạ độ chân bậc.
- **Đá tảng vách trong bị đặt lùi vào trong vách** (lấy nhầm chiều) → vách trơn. Đổi thành đặt nhô ra phía thấp; chân vách dò bằng numpy.
- **Mặt cắt hồ phải kéo quá điểm concept:** mép đa giác chiếu ngược ra ngoài sa bàn. Xử lý bằng hậu kỳ vùng bờ đá (Ruling R4).
- **Núi lần lượt ra trụ trơn, rồi chồng đá cân bằng:** chuyển sang lõi góc cạnh (mặt cắt phẳng) cộng phiến tựa sườn.

## 3. Quyết định đã tự đưa ra (Ruling)
- R1–R7 ghi trong `ledger.md`: mỏm cây z 16; cổng sát mép sau-trái; N4 dời về trước 0,6 m; bờ phải hồ; thác trên dời lên trước; làng hạ sát hồ; bậc lên theo +X.
- **Ghi đè glb bản thật trong `projects\eldarin-sanctuary-village\clockwork\`:** sao lưu bản cũ ở `_archive\redo_backup\a2_eldarin_sanctuary\`. Bản cơ khí `_mechanism.glb` và glb ở gốc dự án giữ nguyên.

## 4. Việc cần anh chốt
- **Duyệt `CMP_final.png` + `QA4_final_sheet.png`:** còn 1 ❌ là thác trên chỉ là vệt mảnh, cùng 15 🟡 về chất liệu và chi tiết nhỏ (ngói, cuội, rêu, đá đều cỡ).
- **Anh OK** thì lượt sau làm bản cơ khí, rồi xoá sạch bản cũ.

## 5. File / app đã thay đổi
- **Mã mới:** `bin/scripts/monuments/eldarin_real_layout.py`, `bin/scripts/monuments/eldarin_sanctuary_village_real_parts.py`.
- **Mã sửa:** `assemble_eldarin_sanctuary_village.py` (bản cũ có trong git `bb9d87e`), `tests/test_eldarin_sanctuary_village_real.py`.
- **Dữ liệu:** `projects\eldarin-sanctuary-village\clockwork\{eldarin-sanctuary-village.glb, .parts.json, .qa.json, .camera.json, _preview_1080p.png}`, `parts\a2r_sacred_tree.glb`.
- **Không:** thay exe, chạy KTX2, đẩy Selorson, commit git, đụng nhà khác.

## 6. Bài học quy trình mới (đã chép vào KINH_NGHIEM.md?)
- **Địa hình sa bàn nhiều thềm:** vạch vùng thềm trên ảnh concept, chiếu ngược biên vùng xuống cao độ vùng, tô từ thấp lên cao, rồi lấp ô khuất bằng hàng xóm thấp nhất. Mép thềm khớp ảnh hero ngay vòng đầu. · [x] đã chép
- **Thêm báo cáo `<stem>.qa.json`** (khối kín + BVH giao nhau công trình/đá) cho test đọc, vì glb Draco không đọc được hình học trong unittest. · [x] đã chép
