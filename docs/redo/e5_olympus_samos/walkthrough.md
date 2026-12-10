# E5 `singularity-samos-olympus` — walkthrough nghiệm thu v7b (Bước 3, Claude + Antigravity 2026-12-04)

Soi khắt khe trên thành phẩm v7b đã lắp ráp chính thức vào app (`projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.glb`, job #501 + preview job #502), đặt cạnh concept gốc và bộ ảnh zoom đối chiếu 1:1 gốc Cây Thần & bệ đá cao.

## Ảnh nghiệm thu (`docs\redo\e5_olympus_samos\screenshots\`)
- `V7_tree_concept_vs_3d.png` — ảnh cắt zoom đặt sát cạnh **Concept gốc | 3D v7b** ngay khu vực Cây Thần & bệ đá cao giữa sân tròn.
- `V7_tree_front_closeup.png`, `V7_tree_side_closeup.png`, `V7_tree_hero_zoom.png` — 3 góc cận cảnh (job #504–#506) xác nhận: bệ đá cẩm thạch–vàng 2 tầng cao `1,86 m` (`8` trụ góc bát giác + 2 dải phù điêu chìa khoá vàng + đài trụ `16` cạnh `r = 3,86 m`) đặt đúng chính giữa sân tròn, gò đá hoa văn vàng & bộ rễ bạc của Cây Thần lộ trọn 100 % trên đỉnh bệ (không đắp đá che gốc, `open_edges = 0` không lỗ hở), thân cây đứng thẳng tắp (`tree_lean_deg = 1,3°`) ngay chính giữa tâm bệ.
- `CMP_final.png` — concept | 3D cùng góc hero · `OVL_final.png` — chồng mờ 50 % + viền đỏ kiểm bóng dáng.
- `TOP_v3.png` — góc nhìn từ trên cao (job #503) xác nhận bệ đá 2 tầng và cổ thụ đồng tâm tuyệt đối giữa sân tròn, ban công trước đối xứng và thang trái lên thẳng hành lang hông trái.
- `QA4_final_{0,90,180,270}.png` — 4 góc chụp trực tiếp trong `akunarch.exe` (4 mã băm SHA-256 khác nhau: `782cd8e80e89e71b`, `679f1911e80036c0`, `a95f021b43242b8c`, `7dd797c0d3885318`), `QA4_final_sheet.png` ghép 4 góc.

## Bằng chứng kiểm định
- Bộ kiểm thử `bin\scripts\monuments\tests\test_singularity_samos_olympus_real.py`: **21/21 bài đạt xanh 100 % (`0` skip)**, bao gồm:
  + Đủ 3 mẫu tượng vàng TRELLIS khác nhau (`e5r_goddess` cho `S1`, `e5r_statue` cho `S2`, `e5r_fountain_group` cho đài phun), `S1`/`S2` căn bù tâm đế trùng khít tâm bệ đá và phẳng trục `0,0°` (`R19`), hải mã đài phun cao `4,3 m` hướng vào sân exedra (`R13`).
  + Đồ thị đi bộ `walk_graph` liên thông 100 %: thang trái lên thẳng hành lang phẳng hông trái `z = 26,5 m` (`R18`), thang giữa nối xuống ban công trước `z = 22,75 m`, thang hông phải 9 bậc nối xuống sân tròn cây thần `z = 24,0 m` và xuống thang phải ra sân lớn; `196` con tiện lan can đá bảo vệ toàn bộ mép vực.
  + Cổ thụ chuẩn hóa trượt dọc `Z` thẳng đứng (`tree_lean_deg = 1,3°`, giảm từ `9,1°`), cao `13,55 m` đặt trên bệ đá 2 tầng cao `1,86 m` tại đúng tâm sân tròn (`tree_base_offset = 0,0 m`, vành đi bộ `2,53 m` đều quanh bệ, lộ trọn 100 % gò rễ — `R21`).
  + `17/17` cặp kiểm giao nhau `BVHTree.overlap` đều bằng `0`; khối kín manifold (`sea_water`, `tray_base`, `trireme_hull`); không vật lơ lửng (`floating == []`); nằm trọn trong khay; thẳng trục; chống spoil L2/L4.
- Số đo thành phẩm: **338.842 tam giác** duy nhất (`≤ 600k`), `19,50 MB` Draco/JPEG, 76 vật thể.

## Điểm 🟡 còn lại & quyết định chờ anh
Xem bảng tự chấm cuối và Ruling `R12–R21` trong `ledger.md`: đá núi góc cạnh thấp tam giác; đầu cột, frieze, mái, hoa văn vòm vàng đơn giản hơn tranh AI; nước nhạt hơn concept; phù điêu trán tường dùng ảnh cắt mờ; lưng núi tự dựng (`R2`).

Chờ anh quyết: (1) duyệt chốt bản thật E5 v7b (và cho phép dọn bản cũ/nháp E5, hoặc chạy nén KTX2 khi gom cuối đợt); (2) chuyển sang làm bản cơ khí (`concept_house_e5_olympus_samos_clockwork_hero.jpg`).
