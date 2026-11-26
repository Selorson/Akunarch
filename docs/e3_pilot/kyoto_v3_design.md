# E3 Kyoto `singularity-kyoto-sanctuary` — Thiết kế bản thật v3 (Claude tự làm trọn 3 bước)

Ground truth: `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e3_kyoto_shrine_real_hero.jpg` (1024×1024).
Bản AGY cũ đã sao lưu: `E:\Akunarch\_archive\p_all\scratch\agy_e3_backup_2026-11-16\` (script + `.glb` + ảnh xem trước).
Công cụ đo: `E:\Akunarch\_archive\p_all\scratch\e3\` (`camfit*.py`, `layout.py`, `blockout.py`, `wire.py`, `compose.py`).

## 1. Camera khớp concept (giải bình phương tối thiểu trên mốc sa bàn)

| Thông số | Giá trị |
|---|---|
| Hướng (azimuth) | −46,1° (camera ở phía +X, −Y) |
| Góc ngẩng | 19,8° |
| Tiêu cự | 81,2 mm (cảm biến 36 mm, khung 1024×1024) |
| Vị trí camera | (59,24; −62,11; 37,23) |
| Điểm nhìn | (−4,01; 3,53; 4,47) |
| Sai số 7 mốc góc sa bàn | RMS ≈ 9,6 px (concept vẽ tay, lớp đất trái 73 px, phải 95 px, không nhất quán tuyệt đối) |

Kiểm chéo: nền hiên bái điện (hình chữ nhật thật) chiếu ngược ra góc **96°** với camera này; các nghiệm cùng "thung lũng" (25°/150 mm: 108°, 30°/400 mm: 117°) đều sai. Cạnh đứng góc trái nghiêng hội tụ 22 px, cũng chỉ khớp phối cảnh 81 mm.

File camera đi kèm `.glb`: `<stem>.camera.json` (đọc bởi `bin/scripts/preview_camera_sidecar.py`, dùng trong `render_preview_card` của hàng đợi).

## 2. Cao độ đã chốt (m, Blender Z-up)

| Mốc | z |
|---|---|
| Đáy lớp đất cắt | −3,2 |
| Mặt đất / đỉnh lớp đất | 0 |
| Mặt nước sông | 0,45 |
| Sân dưới (torii) | 2,0 (bờ dốc ra mép trước còn 0,5) |
| Sân trên (chōzuya, lầu chuông, phong) | 5,0 |
| Gò rêu góc trái (dưới trúc) | 5,0 → 6,8 ở góc trái |
| Nền hiên bái điện | 6,95 (bệ đá 5,0 → 6,45 + sàn gỗ) |
| Mép mái bái điện / nóc | 11,7 / 18,2 |
| Thềm tháp 5 tầng | 12,0, chóp ≈ 23,6 |
| Đỉnh đồi chính / đồi trái | 21,0 / 18,5 |

## 3. Bố cục (chiếu ngược pixel concept xuống mặt cao độ)

| Bộ phận | Vị trí / kích thước |
|---|---|
| Bái điện | sàn tứ giác L(−12,29; −6,27) F(−2,68; −5,72) R(−2,13; 7,17), 9,6 m (X) × 12,9 m (Y); **mặt chính + karahafu quay +X** |
| Torii | 2 chân (5,55; −12,9) và (5,35; −7,5) ở z 2; xà chạy dọc Y; cao 7,2 m |
| Cầu thang | 15 bậc dọc trục X, từ x 1,2 (z 2) lên x −4,6 (z 5), rộng 3 m (y −11,8…−8,8) |
| Chōzuya | tâm (6,52; −1,85) z 5; 2,8 × 2,2 × 3,6 m |
| Lầu chuông | tâm (−1,87; 9,56) z 5; cao 4,8 m |
| Cây phong | gốc (5,5; 10,1) z 5; cao ~11,5 m, tán ~13 m |
| Đèn đá tōrō (3) | (−12,15; −9,02; 5,6), (7,37; −12,84; 1,0), (7,0; −6,16; 2,0); cao 2,2 m |
| Tường kè sân phải | từ (9,5; −4,5) tới (10,8; 14) cao 0 → 5 |
| Sông | x từ tường kè tới 14, rẽ ra mặt trước (x 9 → 14 ở y < −4,5) |
| Cầu đỏ | nhịp dọc X từ x 8,6 tới 14 quanh y −7,4 |
| Thuyền | tâm (10,9; 5,0) mặt nước, dài ~7 m dọc Y, trống |
| Tháp 5 tầng | (−5,8; 10,9) trên thềm z 12, cao 11,6 m |

## 4. Danh mục chi tiết concept (soi phóng to từng vùng)

| # | Bộ phận | Chi tiết cần có ở vòng chi tiết | Cách dựng |
|---|---|---|---|
| 1 | Lớp đất cắt | 3–4 vỉa (đất đen trên, sét vàng nâu giữa, đá sỏi đáy), mép cắt gồ ghề; khối nước trong suốt lộ ở góc trước | code (vỉa lệch + nhiễu) + texture |
| 2 | Tường kè trái (ishigaki) | đá đa giác xếp khan, ~11 hàng, rêu theo mạch, mép đỉnh bo rêu | code đá xếp có vát + `japanese_stone_wall` / `mossy_stone_wall` |
| 3 | Cầu thang | ~15–16 bậc đá, 2 má đá (sode-ishigaki), rêu kẽ bậc | code |
| 4 | Sân dưới | lát đá phiến không đều (ishidatami) bridge → torii → thang, bờ cỏ rêu, đá tảng mép trước | code + `mossy_cobblestone` |
| 5 | Torii | kiểu myōjin: kasagi cong đầu vểnh mũ đen, nuki xuyên cột, chân cột bọc đen; shimenawa võng dưới nuki, **4 shide + 1 tua rơm giữa** | code |
| 6 | Tường kè sân phải | đá khối chữ nhật lớn ~5 hàng (kirikomi-hagi), rêu dày, góc vuông | code đá xếp |
| 7 | Sân trên | sỏi cào + lối đá phiến chữ nhật | code + texture |
| 8 | Bái điện | bệ đá, sàn engawa gỗ, cột đen đai vàng, vách shoji + chiếu tatami; mái irimoya ngói hongawara có 2 đầu hồi chidori-hafu viền vàng + hiên karahafu cong viền vàng quay +X, đầu đao vểnh, onigawara; bậc gỗ dưới karahafu | code mái ngói (module) + TRELLIS chạm trổ hồi nếu cần |
| 9 | Lầu chuông | 4 cột, váy gỗ loe (hakama) ván dọc, mái ngói nhỏ | code |
| 10 | Chōzuya | 4 cột tre vàng, mái tre 2 dốc, rào tre thấp, bồn đá trên bệ | code |
| 11 | Tháp 5 tầng | 5 mái đầu vểnh, tường vôi trắng khung gỗ tối, lan can mỗi tầng, sorin 9 vòng, thềm đá + thang lên | code module mái (dùng chung bái điện) |
| 12 | Cây phong | thân xoắn ngả trái, rễ ôm mỏm đá rêu, tán đỏ cam nhiều tầng | TRELLIS.2 (ảnh nền trắng cắt từ concept) |
| 13 | Trúc | 3 cụm: gò trái ~20 cây, sau đồi ~15, sau phong ~12 | code (thân có đốt + lá thẻ) |
| 14 | Đồi sau | 2 mỏm đá rêu dốc | TRELLIS.2 hoặc code sculpt nhiễu |
| 15 | Sông | nước ngọc lam trong, ghềnh bọt trắng góc trước, đá rêu 2 bờ | code + vật liệu nước |
| 16 | Cầu đỏ | vòm cong, lan can son, cột có giboshi đồng, ván gỗ | code |
| 17 | Thuyền | thuyền đáy bằng mui gỗ, **trống**, neo dây | code |
| 18 | Đèn đá (3) | kiểu kasuga: đế, thân, hộp đèn, mũ mái, chóp | TRELLIS (đã có `e3_toro_lantern.glb`) hoặc code lathe |
| 19 | Đá tảng rêu | dọc chân tường, bờ sông, mép trước, gò góc phải | TRELLIS/scan + rải |

Chống spoil: không nhân vật, không kiếm, không "thần đồng mắt đỏ", không thúng hồng, thuyền trống.

## 5. Ruling (lệch so với thiết kế AGY / concept)

- **Ruling R1:** Bái điện quay mặt chính +X (không phải −Y như AGY) — concept vẽ karahafu + bậc ở cạnh F→R; chiếu ngược ra 9,6 × 12,9 m dài theo Y — nếu sai thì góc hero vẫn đúng, chỉ góc sau lệch.
- **Ruling R2:** Chỉ 3 đèn đá tōrō (AGY đếm 5) — soi cả 4 vùng concept chỉ thấy 3 — test sẽ sửa theo TDD.
- **Ruling R3:** Sân phải hạ từ 6 xuống 5,0 m, bái điện đứng trên bệ đá 1,45 m — ở z 5,6 tường kè lấn mất lòng sông (thuyền nằm trong tường) — chiếu ngược trên cùng tia nhìn nên vị trí trên ảnh hero không đổi.
- **Ruling R4:** Đồi sau và tháp kéo vào trong mép sa bàn dọc tia nhìn: đỉnh đồi chính (−13,8; 7,8; 21) lệch ~5 px, đỉnh đồi trái (−13,8; 3; 18,5) lệch ~40 px, tháp trên thềm z 12 — concept vẽ đồi nằm ngoài sa bàn (ở z hợp lý, đỉnh rơi ra x < −14) — đồi là phông nền nên chấp nhận lệch nhỏ.
- **Ruling R5:** Lớp đất cắt dày 3,2 m (AGY 2 m) — camera giải ra đáy z −3,25.
- **Ruling R6:** Tường W3 (sau sân dưới) chạy chéo (−4,6; −7,0) → (9,5; −4,5) — góc F sàn bái điện nằm ngoài sân trên nếu giữ y −4,5 — mép tường trên ảnh hero dời ~40 px ở đầu trái.
- **Ruling R7:** 2 mỏm đồi TRELLIS xoay dọc mép trái sa bàn (mặt trước +X), co theo 3 trục — quay về camera thì chân đồi tràn ngoài 28×28 — test đồi kiểm "nằm trong sa bàn" thay vì "quay camera".
- **Ruling R8:** Thuyền dời tâm x 10,9 → 11,75 — tường W4 có độ dốc chiếm lòng sông — lệch ~20 px trên ảnh hero.
- **Ruling R9:** Phong + đồi chính dựng bằng nhánh **Pixal3D** của workflow (TRELLIS.2 thuần cho ra tấm phù điêu dẹt với 2 ảnh cắt này, 3 lần thử) — lưới Pixal3D theo khung camera nên xoay bù −22° quanh X và bỏ mảng sân dính gốc.
