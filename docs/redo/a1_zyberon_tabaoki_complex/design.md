# A1 `temple-of-zyberon` (`a1_zyberon_tabaoki_complex`) — Thiết kế bản thật (Làm lại từ đầu, 2026-12-04)

Ground truth: [`E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a1_zyberon_tabaoki_complex_real_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_a1_zyberon_tabaoki_complex_real_hero.jpg) (`1376 × 768`).
Đền đỉnh kế thừa: `E:\Akunarch\projects\temple-of-zyberon\parts\legacy_temple_2026-11-11.glb` (đúc từ `assemble_temple_zyberon.py`, giữ nguyên bệ ngũ giác 5 cầu thang + hàng cột cẩm thạch đầu vàng + mái vòm vàng có sườn + đá phong ấn đen vân đỏ, bỏ đế siphon/hầm ngầm/5 lư cũ).
Module mới: `E:\Akunarch\bin\scripts\monuments\temple_of_zyberon_real_layout.py` + `temple_of_zyberon_real_parts.py` + `assemble_temple_of_zyberon.py` (không đụng `temple_of_zyberon_parts.py` đang phục vụ bản cơ khí).

---

## 1. Camera phối cảnh khớp concept (giải từ 4 cạnh khay + 2 điểm tụ trực giao + trục đứng tháp góc)

| Thông số | Giá trị |
|---|---|
| Khung ảnh | `1376 × 768` (cảm biến ngang `36 mm`) |
| Hướng (azimuth) | `−59,15°` (camera ở góc phần tư `+X, −Y, +Z`) |
| Góc ngẩng (elevation) | `25,95°` |
| Tiêu cự (`lens`) | `48,16 mm` |
| Vị trí camera (`cam_loc`) | `(43,99; −76,53; 46,43)` |
| Điểm nhìn (`target`) | `(−0,33; −2,32; 4,36)` |
| Kích thước khay sa bàn | `48,00 × 50,28 m` (`X ∈ [−24,00; +24,00]`, `Y ∈ [−25,14; +25,14]`), đáy cắt `z = −0,96 m` |
| Sai số khớp 4 cạnh & góc khay | `RMS = 2,08 px` (chóp vòm đền đỉnh lệch `< 2,0 px`) |

Kiểm chéo trực giao: với nghiệm camera này, toàn bộ 3 mặt tiền thềm bậc (`T1`, `T2`, `T3`), tường thành mặt trước và trục cầu thang trung tâm (`OuterStair → Stair 1 → Stair 2 → Stair 3 → Đền Đỉnh`) khi chiếu ngược đều nằm song song tuyệt đối với trục `X / Y` của khay (`lệch < 1°`, đạt `axis_aligned ≥ 0,98`).

---

## 2. Hệ cao độ chuẩn (mét, Blender Z-up)

| Mốc | Cao độ `z` (m) | Ghi chú |
|---|---|---|
| Đáy khay đá bazan đen | `−0,96` | Khối đặc đóng kín (`non_manifold == 0`), chỉ vàng chân đế |
| Thềm dạo cẩm thạch phủ tuyết ngoài thành | `0,00` | Bồn cây viền đá bazan nổi `z = 0,00 → 0,34 m` |
| Mặt sân trong tường ngũ giác (`Courtyard`) | `2,35` | `OuterStair` 14 bậc (`dốc 31,4°`) dẫn thẳng từ `z = 0` lên sân |
| Thềm bậc 1 (`T1` + 2 cánh điện phụ) | `4,85` | `Stair 1` 14 bậc (`dốc 30,4°`), lan can bảo vệ cao `0,90 m` |
| Đỉnh tường thành / đỉnh lan can thành | `4,55 / 5,45` | 5 tháp canh góc cao `8,20 m` có lỗ châu mai |
| Thềm bậc 2 (`T2` + cánh trái `Shrine_LU`) | `7,05` | `Stair 2` 13 bậc (`dốc 26,9°`) + thang cánh trái 12 bậc |
| Thềm thượng thành đỉnh (`T3`) | `9,20` | `Stair 3` 13 bậc (`dốc 25,8°`), đỡ đền đỉnh Zyberon |
| Đỉnh núi tuyết đen `Tabaoki` | `17,60` | Thấp hơn vòm vàng đền đỉnh đúng thứ bậc thị giác concept |
| Đỉnh chóp vòm vàng đền `Zyberon` | `19,15` | `legacy_temple` tỉ lệ `s = 1,30` (`9,20 + 7,65 × 1,30 = 19,15 m`) |

---

## 3. Bảng kiểm kê đầy đủ mọi hạng mục

| # | Hạng mục | Số lượng | Bố cục & Vật liệu PBR | Phương pháp dựng |
|---|---|---|---|---|
| 1 | Khay sa bàn & mặt cắt bazan đen | 1 khối kín | `48,0 × 50,28 m`, đá bazan đen tuyền viền vàng đáy, mặt trên lát cẩm thạch trắng phủ tuyết | Code Blender (khối kín manifold) |
| 2 | Dải khảm vàng chữ X thềm trước | 2 dải | Chạy dọc hai bên chân cầu thang ngoài (`y = −23,85 m`), nền bazan đen khảm ô chéo vàng | Code Blender |
| 3 | Tường thành ngũ giác ô cột âm | 5 đoạn | Mặt trước song song trục `X` (`y = −22,3 m`), 2 cạnh vát bên mở góc vườn cây thu, 2 cạnh sau tựa núi; gờ vàng + lan can đôi | Code Blender |
| 4 | Tháp góc tròn / đa giác lỗ châu mai | 5 tháp | `Tower_FL`, `Tower_FB`, `Tower_FR`, `Tower_BL`, `Tower_REAR` (`Ø 3,5 m`, cao `8,2 m`, 8 lỗ châu mai/tháp) | Code Blender |
| 5 | Hành lang cột cổ điển chữ L (`Stoa`) | 2 cụm (`12 + 8 = 20` cột) | Thẳng trục khay `0,0°`: `Stoa_L` (12 cột rãnh) & `Stoa_R` (8 cột rãnh), mái phẳng diềm vàng | Code Blender |
| 6 | Điện thờ cổ điển 4 mặt cột (`Shrines`) | 4 ngôi (`4 × 12 = 48` cột) | `Shrine_LL` (`T1` trái), `Shrine_LU` (`T2` trái), `Shrine_RL` (sân phải), `Shrine_RU` (`T1` phải); thẳng trục `0,0°`, bệ bậc tứ cấp có bậc lên viền má vàng, 12 cột rãnh bao quanh nội điện, mái phẳng diềm vàng | Code Blender |
| 7 | Hệ cầu thang liền mạch & trụ kết thúc | 6 cầu thang | Trục chính (`OuterStair`, `Stair_C1`, `Stair_C2`, `Stair_C3` dọc `x = −2,1 m`) + `Stair_Left_Wing` (`T1 → T2`) + `Stair_Right_Wing` (`Courtyard → T1`); cấm thang phụ đâm ngang; má thang kết thúc mượt vào trụ vuông phẳng | Code Blender + kiểm `walk_graph` |
| 8 | Hệ lan can bảo vệ mép thềm cao | Suốt mép `T1, T2, T3` (`≥ 140` con tiện) | Đá bazan xám chạm con tiện + tay vịn chỉ vàng cao `0,90 m`, mở đúng khe tại miệng cầu thang | Code Blender |
| 9 | Đền đỉnh `Zyberon` & Đá Phong Ấn | 1 đại đền | Kế thừa `legacy_temple_2026-11-11.glb` (`s = 1,30`): bệ ngũ giác 5 thang (thang trước quay `−Y` đón thẳng `Stair_C3`), hàng cột cẩm thạch đầu vàng, vòm vàng có sườn, đá phong ấn đen vân đỏ | Kế thừa `assemble_temple_zyberon.py` |
| 10 | Núi đá đen tuyết phủ `Tabaoki` | 1 khối kín + `> 180` mỏm đá vát | Khối địa hình đóng kín (`non_manifold == 0`), tấm đá Voronoi nứt địa chất + mỏm bazan đen sắc cạnh + dải tuyết trắng đọng theo sống/khe núi | Code Blender (Voronoi + Crags) |
| 11 | Tùng phủ tuyết dáng tầng (`TRELLIS`) | 6 cây | `a1r_snow_pine.glb` (`lean < 1°`, tâm `(0, 0)`, `open_edges == 0`), đặt trên các thềm đá phẳng sườn phải & sau-trái, lộ trọn gốc rễ | TRELLIS chuẩn hóa (`prep_sculpts.py`) |
| 12 | Cây thu lá vàng (`TRELLIS`) | 5 cây | `a1r_gold_tree.glb` (`lean < 1°`, tâm `(0, 0)`, `open_edges == 0`), đặt trong bồn đá phẳng góc trái, góc dưới-phải & sườn phải | TRELLIS chuẩn hóa (`prep_sculpts.py`) |
| 13 | Cây phong lá đỏ thẫm (`TRELLIS`) | 3 cây | `a1r_crimson_maple.glb` (`rx = −22°`, bỏ bệ A3, `lean < 1°`, tâm `(0, 0)`, `open_edges == 0`), đặt ở vườn trái, vườn phải & sau `Shrine_LL` | TRELLIS chuẩn hóa (`prep_sculpts.py`) |
| 14 | Hệ thống Đèn Lồng Trụ & Đài Lửa Thiêng (Thiết kế mới) | `6` trụ đèn ngoài + `8` đài lửa trụ thang + `4` hỏa đàn nóc điện | Thiết kế lại thanh thoát, sang trọng thay cho các chậu lửa thô rải rác: (a) 6 trụ đèn lồng bát giác nan vàng lõi hổ phách quanh thềm ngoài; (b) 8 đài lửa hoa văn đồng mạ vàng đặt gọn trên trụ vuông đầu/chân thang chính (giữ mặt sân tuyết thoáng sạch); (c) 4 đài hỏa đàn sừng vàng chạm nổi nâng ngọn lửa đa lớp vàng–hổ phách trên nóc 4 điện phụ | Code Blender điêu khắc đa lớp |

---

## 4. Các Ruling kỹ thuật & thẩm mỹ dự kiến (ghi đồng bộ sang `ledger.md`)

- **R1 (Thẳng trục khay & Bỏ thang chéo phụ):** Giữ toàn bộ khối thềm `T1–T3`, 4 điện thờ vuông, 2 hành lang chữ L và 6 cầu thang song song tuyệt đối `0,0°` với trục khay; lược bỏ các nhánh bậc chéo đâm ngang vào thân thang chính trên tranh AI để mạch đi bộ liền lạc 100 % và không gây vấp/giao cắt hình học.
- **R2 (Thiết kế lại hệ thống Đèn & Ngọn lửa thiêng theo yêu cầu tác giả):** Lược bỏ ~15 chậu lửa thô rải kín mặt sân tuyết và bậc đền đỉnh trên tranh AI; thay bằng **6 Trụ Đăng Lồng Kính Bát Giác Mạ Vàng** ở thềm ngoài, **8 Đài Lửa Kim Ô Hoa Văn Đồng Đen–Vàng** tích hợp gọn trên đỉnh các trụ vuông chân/đầu thang trục chính, và **4 Đài Hỏa Đàn Sừng Vàng** nâng ngọn lửa xoắn đa lớp (tâm vàng kim sáng chuyển sang cánh lửa hổ phách) trên nóc 4 điện thờ.
