# E4b `singularity-mount-meru` làm lại bản thật — Ledger (Claude, 2026-12-03)

Công cụ: `E:\Akunarch\scratch\redo\e4b_meru_sanctuary\` (`camfit.py`, `sil.py`, `planviz.py`, `compose.py`, `build.sh`, `sculpt\prep_sculpts.py`).
Module mới: `bin\scripts\monuments\singularity_mount_meru_real_layout.py` (bố cục numpy) + `singularity_mount_meru_real_parts.py`;
`assemble_singularity_mount_meru.py` chuyển sang module mới (bản cũ trong git `bb9d87e`). Module cũ `singularity_mount_meru_parts.py` không đụng (bản cơ khí còn import).

| Ngày | Việc | Kết quả / số đo |
|---|---|---|
| 2026-12-03 | Giải camera (3 góc đáy sa bàn, ống 200 mm theo độ hội tụ cạnh đứng) | az −45,0° · el 26,8° · RMS 0,1 px |
| 2026-12-03 | TRELLIS #10/#11 → bản làm việc `projects\singularity-mount-meru\parts\e4br_{spire_hi,spire_lo,shrine}.glb` (file gốc `comfy\` không sửa) | hàn đỉnh đường may UV, xoay bù −20° (#10) / −24° (#11) quanh X + 45° quanh Z, cắt dưới gờ diềm (bỏ chân chóp phụ), bỏ vạt tuyết nền, vá kín: **0 cạnh hở**; 22k / 9k / 29,6k tam giác; texture nắn sang sa thạch vàng |
| 2026-12-03 | Bố cục: chiếu ngược pixel + vỏ bóng núi từ đường viền concept | miếu thấp 13,5 · cụm trái 23 · cung điện 34/37, bệ hậu cung 40 · đỉnh sau 49,8 · búp đại tháp 58,7 m |
| 2026-12-03 | TDD: test cũ chạy trên glb cũ → đỏ 4 đúng lý do (cao 72, lệch concept 110 px, thiếu thang 4–5, thiếu TRELLIS mới) | nháp v1: **13/13 xanh**, 247k tam giác, 252 trụ đá, 92 bậc, 5 vòm |
| 2026-12-03 | Render v1 (job #381, 4,4 GB) | `screenshots\CMP_r1.png`, `OVL_r1.png` — **chưa tự soi lỗi vòng 1** (hết quota phiên) |

Ruling: R1 Búp đại tháp ≈ 58,7 m thay vì 72 m — camera giải từ sa bàn 56 m cho tỉ lệ cao/rộng concept; 72 m đặt búp ra ngoài mép trước sa bàn — sửa ngưỡng `test_monument_dimensions` thành 57–61 (các assert khác giữ nguyên).
Ruling: R2 Cầu thang 6 đoạn (concept đếm được 6) thay vì 4; test cũ chỉ đòi có đoạn 0–3 + đúng 3 chiếu nghỉ → vẫn đạt.
Ruling: R3 Miếu thấp dời tâm (21,0; −10,8) → (19,5; −9,0); S2/S3/S4/L3 dời ≤ 3 m — để thân điện không chồng nhau và chừa lối thang F4/F5.

## Vòng 1 — tự soi lỗi trên `CMP_r1` / `OVL_r1` (vai anh khó tính)

Đo pixel vùng địa hình (bỏ nền trắng + vàng): concept tuyết 31,5 % · đá tối 35,9 % · vàng 87,6k px; r1 tuyết 20,2 % · đá tối 49,6 % · **vàng 126,7k px**.
Bố cục (OVL) khớp tốt: 3 cụm đền, 9 chóp, thang 6 đoạn nằm đúng chỗ — lỗi chủ yếu là **bề mặt núi** và **thang**.

| # | Lỗi | Mức | Sửa |
|---|---|---|---|
| A1 | Mặt núi bậc khối "Minecraft": lượng tử hoá cao độ 2,4 m tạo bậc thang trắng/đen đều; nhiễu gờ `_ridged` chỉ 2 tần số sin → vằn chéo lặp đều trên cả sườn. 22 % mặt dốc > 70° (vách đứng) | ❌ | bỏ gần hết lượng tử hoá (0,55 → 0,12), nhiễu gờ fbm 4 tầng không tuần hoàn; test `wall_frac ≤ 10 %` |
| A2 | Quá ít tuyết: sườn phải dưới cung điện + rãnh giữa thành mảng đá đen phẳng; concept là sườn tuyết trắng có sống đá xám chạy dọc | ❌ | hạ dốc bệ cung điện 2,2 → 1,5 m/m, ngưỡng tuyết theo độ dốc + nhiễu; đá sáng hơn (granite xám vừa, không đen); test `snow_frac ≥ 65 %` |
| A3 | Đỉnh sau + đỉnh trái: khối đá tối lởm chởm hộp vuông; concept là đỉnh tuyết trắng sống đá mảnh | ❌ | theo A1/A2 + trụ đá nghiêng ngẫu nhiên, vát lớn, mũ tuyết dày |
| A4 | Thang: khối đỡ sa thạch rộng (bề ngang + 0,7 m) cao tới 6,3 m dưới bậc → vạt vàng lớn (thừa ~39k px vàng); concept thang bám sống đá, chỉ thấy bậc xám + 2 má lan can | ❌ | đắp/xẻ địa hình thành lòng thang (bed) theo profile thang; khối đỡ đổi đá xám, hẹp; test `stair_max_support ≤ 2 m` |
| A5 | Chiếu nghỉ 0 + sân lát chân thang lòi khỏi mép trước sa bàn (|y| = 28,6 > 28) → mảnh vàng treo trên mặt cắt | ❌ | dời F0/chiếu nghỉ 0/sân chân thang vào trong ≥ 0,4 m; test `out_of_tray = []` |
| A6 | Sảnh cột trung tâm: mái tháp bậc quá to, trơn, che chân đại tháp; concept mái tháp bậc chạm có chóp con (urushringa) 4 góc | 🟡 | thu mái 0,95 → 0,8 bề ngang + 4 chóp con góc |
| A7 | Chóp TRELLIS màu be hồng, mềm; concept vàng ochre chạm sâu | 🟡 | không đúc thêm TRELLIS (anh cấm) → Ruling nếu còn |
| A8 | Mặt cắt sa bàn xám xanh phẳng theo bậc viền; concept trắng tuyết phía trên, vỉa đá xám xanh + nhũ băng phía dưới | 🟡 | xem lại sau A1 (viền bớt bậc thì mặt cắt hết răng cưa) |

### Sửa vòng 1 → nháp r2 (17/17 xanh)
- Test mới (đỏ đúng lý do trên r1: `snow_frac` 0,549 · `wall_frac` 0,221 · `stair_max_support` 6,29 m · chiếu nghỉ 0/sân chân thang lòi 28,6 m): `test_snow_cover_matches_concept` (≥ 0,65), `test_no_sheer_curtain_walls`, `test_stairs_sit_on_ground` (≤ 2 m, trừ khối xây trên sân), `test_buildings_inside_tray_edge`.
- Nhiễu gờ fbm không tuần hoàn (`fbm`, `_vnoise`), lượng tử hoá 0,55 → 0,12, lòng thang `stair_bed`, F0/chiếu nghỉ 0 dời y −26,2 → −25,6, mái sảnh trung tâm 0,78 + 4 chóp con.
- **Sai lầm của em ở vòng này:** hạ dốc bệ cung điện 2,2 → 1,5 và kẹp mép sau 3,0 → 2,0 (để giảm vách) → cắt cụt 2 đỉnh núi sau/trái (49,8 → 35 m, 38,8 → 26 m), núi phình ra mép trước.

## Vòng 2 — soi `CMP_r2` (đo pixel: tuyết 27,5 % · đá tối 37,9 % · vàng 112k px)

| # | Lỗi | Mức | Sửa |
|---|---|---|---|
| B1 | Mép trước sa bàn cắt cao 19–26 m (concept 3–8 m) → nửa dưới ảnh toàn mặt cắt xám xanh | ❌ | kẹp cao độ từ mép phải (2,2 m/m) và mép trái-trước (3,6 m/m) từ 7 m |
| B2 | Bờ đắp lòng thang rộng 7 m dốc 1:1 → mặt phẳng lớn, vùi quanh miếu thấp; xẻ lòng thang thẳng đứng → vách sọc | ❌ | bờ đắp ≤ 3 m dốc 2:1, taluy xẻ 2,5:1 |
| B3 | Tuyết chỉ theo độ dốc → vách nào cũng đen; concept tuyết bám cả vách, đá thành vệt dọc | ❌ | điểm tuyết = 0,45·dốc + 0,6·nhiễu vệt đứng (trục ngang ảnh × cao độ) |
| B4 | Núi quanh cung điện cao hơn sân trước (36,6 vs 33,4) → bệ nằm trong hố | ❌ | khối bệ cung điện tính từ `Z_FORE` |

Ruling: R4 `wall_frac` chỉ tính vách > 70° **ngoài dải 2 m quanh 3 sân** (vách lưng sân xẻ vào sườn núi là có trong concept: cung điện tựa đỉnh sau, cụm trái tựa đỉnh trái, miếu thấp tựa vách cung điện); ngưỡng 0,10 → 0,06.

## Vòng 3 — soi `CMP_r3` (tuyết 27,9 % · đá tối 44,6 % · vàng 137k px)

| # | Lỗi | Mức | Sửa |
|---|---|---|---|
| C1 | 2 đỉnh núi sau/trái mất (do kẹp mép sau 2,0 ở vòng 1) | ❌ | trả 3,0 → đỉnh sau 49,5 m lại hiện |
| C2 | Sườn núi là mặt nón/mặt phẳng trơn (nhiễu ±1 m không thấy) | ❌ | nhiễu gờ ±2–3 m |
| C3 | Kẹp mép trước thành 2 mặt phẳng nghiêng lớn | ❌ | thêm nhiễu fbm ±3 m vào kẹp mép |
| C4 | Trụ đá đứng rời trên sườn tuyết như bia mộ | 🟡 | lún 0,25 → 0,4 chiều cao, to hơn |

Nháp r4: test **17/17 xanh** (`snow_frac` 0,701 · `wall_frac` 0,054 · thang hở ≤ 1,53 m · 244,9k tam giác). Pixel r4: tuyết 29,9 % (concept 31,5 %) · đá tối 42,5 % (35,9 %) · vàng 137k px (87,6k).

## Soi `CMP_r4` — DỪNG theo luật "quá 3 vòng sửa thì báo anh"

r4 **chưa đạt, nhìn còn kém r1 ở phần núi**:
| # | Lỗi còn | Mức |
|---|---|---|
| D1 | Vách dưới cung điện và dưới cụm đền trái vẫn là tấm phẳng tối khổng lồ sọc dọc; concept là vách granite lởm chởm nhiều mỏm, tuyết đọng gờ | ❌ |
| D2 | Sườn phải + nền trước: mặt tuyết trơn lốm đốm hộp đá rời; concept là sống tuyết + khe đá dọc, gờ đá to có khối | ❌ |
| D3 | Mảng vàng thừa (137k vs 88k px): bệ cung điện/cụm trái lộ tường xây cao, khối xây thang F5 | 🟡 |
| D4 | Chóp TRELLIS be hồng, mềm (không đúc thêm) | 🟡 |
| D5 | Mặt cắt sa bàn: dải xám xanh phẳng, thiếu tuyết rủ + nhũ băng rõ như concept | 🟡 |

Chẩn đoán gốc: địa hình là **1 lưới cao độ** = min/max các hàm nón + kẹp phẳng; nhiễu cộng thêm không đủ tạo vách đá khối như concept, và mọi chỉnh tham số chỉ đổi chỗ mặt phẳng. Cần đổi cách dựng vách (anh chọn ở báo cáo), không phải chỉnh thêm số.
Chưa làm: `assemble_glb` chính thức, QA4, `design.md` đầy đủ.

## Còn lại
- Vòng 1–3 so CMP/OVL + bảng lỗi A1…An, sửa.
- Chốt: `gpu_enqueue {slug, assemble_glb}`, QA4 trong akunarch.exe, `design.md` (kiểm kê đầy đủ), log `docs\ops\runs\` + dòng NHAT_KY_TONG.

---

# v2 — LÀM LẠI TỪ ĐẦU (Claude, 2026-12-03, phiên 2) — anh giao: không vá r1–r4, đổi cách dựng núi

Bản r4 sao lưu: `scratch\redo\e4b_meru_sanctuary\old_r4\` (layout, parts, assemble, test). Công cụ mới: `scratch\redo\e4b_meru_sanctuary\v2\`
(`rockmap.py` bản đồ đá từ concept → `bin\scripts\monuments\singularity_mount_meru_real_rockmap.npy`; `rm.py` dò tia lưới cao độ góc hero
không cần Blender; `viz.py`; `build.sh <tag>`).

Cách dựng v2:
- `singularity_mount_meru_real_layout.py` viết lại: núi = MẠNG SỐNG NÚI (9 sống chính là đường gãy 3D đỉnh → chân, mặt đổ 2 bên dốc riêng,
  ghép smooth-max) + ~40 sống nhánh tự mọc (gân/khe) + vách quanh 3 bệ; không còn vỏ bóng kẹp phẳng. Giữ nguyên số đo công trình r4
  (OVL đã khớp), trừ góc trái-trước sân cụm trái (−19; −24,5) → (−17,4; −24) vì chiếu ra pixel (120, 510) nằm NGOÀI viền concept
  (concept u 125 → v 590); 2 điện mái bậc dời theo.
- `singularity_mount_meru_real_parts.py`: phần núi/đá/mặt cắt viết mới — khối granite góc cạnh riêng (icosphere → siêu elip → mặt cắt
  phẳng + khe nứt dọc + cắt bằng đỉnh), 3 dáng theo độ dốc (cột / gân xuôi dốc / phiến), chỗ đặt theo bản đồ đá chiếu ngược concept
  (z-buffer lưới, mặt khuất dùng độ dốc); tuyết theo pháp tuyến mặt + vệt nhiễu; mặt cắt: vỉa đá phân lớp + gờ tuyết rủ + nhũ băng.
  Phần kiến trúc (bệ, điện, sảnh, chòi, thang, TRELLIS) giữ từ r4 — lỗi r1–r4 nằm ở núi, không ở kiến trúc.
- Test mới (đỏ đúng lý do trên v2a): `test_two_peaks_kept`, `test_tray_cut_low`, `test_granite_crags_are_shaped_blocks`,
  `test_icicles_on_cut_face`; `test_snow_cover_matches_concept` đổi sang tỉ lệ tuyết nhìn từ trên (Ruling R5).

| Nháp | Việc | Số đo |
|---|---|---|
| dò tia a–c | hình khối: 2 đỉnh 50,1/39,1 m, mép 3,8–7,1 m; hạ vai trái + sau-phải cung điện cho khớp viền concept (u 850–925 cao 40–70 px) | — |
| v2a | dựng Blender đầu tiên, 10 s CPU | 265k tam giác · 360 khối đá · đỉnh 49,8/38,7 · pixel: tuyết 24 % · đá 38 % · vàng 132k |
| v2b | đá to gấp đôi, vật liệu lưới làm mịn, vuốt mép | 161 khối · tuyết nhìn trên 0,68 · tuyết 32 % · đá 27 % |
| v2c | rãnh khe tuyết xuôi dốc (nhiễu dị hướng), lưới đá 1,6 m | 328 khối · tuyết 18 % · đá 60 % |
| v2d | lưới toàn tuyết, đá sáng + đọng tuyết nhiều, cột tròn cạnh | 320 khối · tuyết 35 % · đá 15 % · 19/21 test xanh |

## Vòng v2 — tự soi (vai anh khó tính) trên `CMP_v2a…v2d`

| # | Lỗi | Mức | Đã thử |
|---|---|---|---|
| E1 | v2a: khối đá quá nhỏ, lún gần hết → không thấy; vật liệu lưới đá/tuyết theo ô thành ô cờ vỡ | ❌ | v2b to gấp đôi, làm mịn 7×7 |
| E2 | v2b: núi vẫn như kim tự tháp trơn — mặt phẳng giữa các sống; gân nhánh nhô 1,5–3 m nhưng dưới ánh sáng hero không đọc được | ❌ | v2c rãnh khe xuôi dốc ±2 m |
| E3 | v2c: đá quá tối và quá nhiều (60 % vs 36 %); cột đá vuông như hộp; vách lưới dưới cụm trái là tấm tối phẳng | ❌ | v2d lưới toàn tuyết, đá sáng hơn |
| E4 | v2d: đúng lỗi C4/D2 anh từng chê — sườn tuyết trơn + đá rời rạc như bia mộ cắm trên tuyết; concept là cả khối núi bằng đá, tuyết phủ lên trên | ❌ | **dừng** |
| E5 | Vàng thừa 130k px vs 88k (má lan can thang, bệ, tháp trước) | 🟡 | chưa sửa |
| E6 | `wall_frac` 0,158 > 0,06: vách dốc nằm ở dải 8 m quanh mép (đỉnh 49,8 m cách mép sau 14,5 m, mép cắt ≤ 8 m → dốc TB ≥ 3 m/m là bắt buộc) | 🟡 | Ruling R6 chưa chốt |

Ruling: R5 — tuyết đo theo tia đứng qua núi + khối đá (bỏ sân), ngưỡng ≥ 0,55 — vì đá giờ là khối riêng phủ trên lưới, đếm ô lưới không còn nghĩa.
Ruling (đề xuất, chưa chốt): R6 — `wall_frac` không tính vách bắt buộc do ràng buộc "đỉnh 49,8 m + mép cắt 3–8 m".

## DỪNG theo luật "quá 3 vòng sửa thì báo anh" (v2a → v2b → v2c → v2d)

Chẩn đoán: "lưới núi trơn + khối đá rời đặt lên" vẫn ra sườn trơn cắm đá. Concept là **khối núi bằng đá granite, tuyết phủ lên** —
bản thân mặt núi phải góc cạnh. Đề xuất cho lượt sau (chờ anh chọn):
1. Mặt núi = mặt **ghép từ các tấm/khối đá nghiêng** (Voronoi: mỗi ô 2–4 m là 1 mặt phẳng nghiêng lệch nhẹ khỏi sườn, ghép max → gờ, bậc,
   khe nứt giữa các ô), độ phân giải 0,25 m; vật liệu theo pháp tuyến (mặt nằm → tuyết, mặt đứng → đá) + vệt tuyết. Khối đá rời chỉ thêm
   ở vách cột dưới 2 cụm đền. Giữ nguyên mạng sống núi, camera, test.
2. Hoặc thử nhanh trên 1 vùng (mặt phải dưới cung điện) trước khi làm cả núi.
Chưa làm: `assemble_glb` vào app, QA4, design.md cập nhật, log runs/NHAT_KY_TONG.

- 2026-12-03 21:09: theo lời anh, đưa nháp **v2d** vào app bằng `assemble_glb` (job #389) → `projects\singularity-mount-meru\clockwork\singularity-mount-meru.glb`, 262,5k tam giác; bản 16/11 sao lưu `_archive
edo_backup4b_meru_sanctuary‚6-12-03_before_v2\`. Dá»± Ã¡n Ä‘á»©ng Ä‘áº§u "Dá»± Ã¡n má»Ÿ". Váº«n lÃ  nhÃ¡p chÆ°a Ä‘áº¡t (E4), test 19/21.

---

# v3 — anh chốt phương án 1 + R6 (2026-12-03, cùng phiên): mặt núi ghép TẤM ĐÁ Voronoi

- `layout.terrain_grid(0,25)`: mặt trơn (mạng sống núi) + tấm Voronoi bước 2,9 m, dẹt theo phương xuôi dốc (hệ số 2,2 → gờ chạy ngang sườn);
  mỗi tấm nghiêng k = 0,15–0,6 độ dốc sườn + lệch cao ±0,5 → mép dưới tấm nhô thành bậc 1–3 m, ranh dọc lệch cao = khe nứt đứng; biên độ
  theo bản đồ đá concept, 0 trên sân/lòng thang, mờ dần ở mép cắt. Vật liệu theo pháp tuyến (`layout.rock_faces`): bậc/khe → đá, mặt tấm → tuyết,
  vệt tuyết trên đá theo nhiễu.
- Khối rời: chỉ CỘT granite — 101 cột ở vách dốc (≥ 2,1 m/m, concept là đá) + 21 cột sát chân bệ có vực (`build_court_cliffs`).
- Test: `test_granite_crags_are_shaped_blocks` → `test_granite_rock_is_shaped` (Ruling R7: tấm ≥ 150, đá lộ 0,2–0,55, cột ≥ 25);
  `test_no_sheer_curtain_walls` giữ ngưỡng 0,06, đo trên mặt trơn, trừ vách bắt buộc (R6: `layout.edge_forced` + công thức cao/khoảng cách mép).

| Nháp | Việc | Số đo |
|---|---|---|
| dò tia rm3 | tấm Voronoi lần đầu (k 0,3–0,7, ±3,2) → gờ quá nhẹ | lệch ±3 m, std 0,66 |
| v3a | k 0,15–0,6, dẹt 2,2, biên độ theo đá concept | 294,9k tam giác · 280 tấm · tuyết 19,7 % · đá 52,7 % · 20/21 (vách bắt buộc ở dải mép) |
| v3b | chỉ bậc là đá (bỏ "mọi mặt dốc là đá"), vách cột sát 3 bệ, R6 chính xác | 21/21 · tuyết 23,7 % · đá 44,9 % |
| v3c | tuyết trắng hơn, cột đọng tuyết nhiều hơn, tấm ±2,6 m, ranh tấm mềm 0,55 m | 21/21 · tuyết 32,7 % · đá 40,9 % |

## Vòng v3 — tự soi (vai anh khó tính)

| # | Vòng | Lỗi | Mức | Sửa |
|---|---|---|---|---|
| F1 | v3a | Đá quá nhiều (53 % vs 36 %): luật "nz < 0,3 → đá" tô cả sườn dốc | ❌ | chỉ bậc giữa tấm + mặt gần đứng (nz < 0,17) là đá |
| F2 | v3a | Vách dưới cụm trái + dưới mặt trước cung điện là tấm tối liền; concept là vách cột granite đội tuyết | ❌ | `build_court_cliffs`: hàng cột sát chân bệ, không cắm sân khác, không chạm thang (test giao nhau bắt 2 lần) |
| F3 | v3a | Chân núi trước-trái tối | ❌ | theo F1 |
| G1 | v3b | Tuyết xám và ít (24 % vs 31,5 %) | ❌ | tuyết trắng hơn (0,90/0,93/0,97), cột snow_bias 0,3 |
| G2 | v3b | Gai răng cưa mảnh trên viền núi/đỉnh (tấm lệch ±4 m) | ❌ | ±2,6 m, ranh tấm mềm 0,55 m |
| G3 | v3c | Vai trái phía trên cụm đền trái tràn rộng hơn concept, vài gai nhỏ trên viền (OVL) | 🟡 | để lượt sau nếu anh muốn (hạ `left_W`) |
| G4 | v3c | Mặt dốc dưới cung điện (sau hàng cột) còn mảng xám phẳng lớn | 🟡 | ràng buộc: sân trước 34 m cách sân miếu thấp 13,5 m chỉ 2 m mặt bằng |
| G5 | v3c | Vàng thừa 129,5k vs 87,6k px (má lan can thang, tường bệ, tháp trước) — kiến trúc giữ từ r4 | 🟡 | không đổi trong lượt núi |
| G6 | v3c | Chóp TRELLIS be hồng, mềm hơn concept (không đúc thêm theo lệnh anh) | 🟡 | Ruling cũ (A7) |
| G7 | v3c | Ánh sáng render hero dịu hơn concept (concept nắng gắt, bóng xanh) — chỉ là ảnh so, app có ánh sáng riêng | 🟡 | — |

Đủ 3 vòng (v3a → v3b → v3c): không còn ❌; 🟡 G3–G7 ghi lý do ở trên.

## Chốt
- `gpu_enqueue {slug, assemble_glb}` job #394 → `projects\singularity-mount-meru\clockwork\singularity-mount-meru.glb` (21:21, 16,4 MB, 296,6k tam giác);
  test 21/21 xanh trên chính file này. Đặt `singularity-mount-meru.camera.json` (hero) cạnh glb như Kyoto/Eldarin → ảnh xem trước #396 đúng góc concept.
- QA4 trong akunarch.exe (qa4.mjs): `screenshots\QA4_final_{0,90,180,270}.png` (4 mã băm khác nhau) + `QA4_final_sheet.png`:
  không hở lưới, không ngược hướng; mặt sau (180°) toàn tấm đá + cột đội tuyết.
- `screenshots\CMP_final.png`, `OVL_final.png` (viền 2 đỉnh, cung điện, cụm trái, miếu thấp, 6 đoạn thang trùng concept).

## Bảng tự chấm cuối (trung thực)

| Hạng mục | Chấm |
|---|---|
| Bố cục 3 cụm đền, 9 chóp, thang 6 đoạn khớp concept (OVL) | ✅ |
| 2 đỉnh 49,8 / 38,8 m (dựng 50,8 / 39,0) | ✅ |
| Mép cắt thấp 3–8 m, vỉa đá, gờ tuyết, nhũ băng | ✅ |
| Vách granite có tầng, mỏm, khe đứng, tuyết đọng gờ; tuyết bám cả vách | ✅ (lần đầu đạt) |
| Vách cột dưới 2 cụm đền | ✅ |
| Thang bám sống đá (hở ≤ 1,5 m) | ✅ |
| Tỉ lệ tuyết / đá so concept | ✅ tuyết 32,7/31,5 · 🟡 đá 40,9/35,9 |
| Khối kín, không đâm xuyên, trong sa bàn, ≤ 600k tam giác | ✅ |
| Vai trái tràn + gai nhỏ viền (G3) | 🟡 |
| Vàng thừa, chóp TRELLIS be hồng (G5, G6) | 🟡 |

Bản cũ chưa xoá (chờ anh OK). Sao lưu bản 16/11: `_archive\redo_backup\e4b_meru_sanctuary\2026-12-03_before_v2\`; bản r4: `scratch\redo\e4b_meru_sanctuary\old_r4\`.

- 2026-12-03: anh OK → đã xoá vĩnh viễn bản cũ ≈ 271 MB (copy glb 16/11 ở gốc dự án, `_archive\redo_backup\e4b_meru_sanctuary\`, `scratch\redo\e4b_meru_sanctuary\draft\` + `old_r4\`). Giữ `parts\e4b_*.glb` (bản cơ khí dùng), `e4br_*`, `clockwork\*`. Kiểm lại 2026-12-04: cả 4 đường dẫn không còn.

# v3d — SỬA THANG (2026-12-04, anh chỉ 3 lỗi trên ảnh app; không đụng mặt núi ngoài lòng thang F5)

| # | Lỗi anh bắt | Sửa | Test |
|---|---|---|---|
| T1 | 2 thang trong (34 → 37) nằm trên sân trước, chiếm 2,6/3 m → hết lối đi | thang trong 2,0 m × 10 bậc 0,3 m, xẻ LÕM vào bệ sân trong (y 0,5 → 3,5); bệ sân trong tách 3 mảng quanh 2 khe + má lan can 2 bên khe; chòi C3 lùi (11,2; 2,4) → (11,2; 5,4) nhường khe | `test_front_court_walkway_2m`: còn 2,50 m (cũ −0,10) |
| T2 | Lan can mép sân trước chắn đầu F5; đầu F5 sát má thang trong | lan can mọi sân sinh từ `layout.court_rails()`, cắt khe ở miệng mọi đoạn thang (`stair_mouths`: ngang = má lan can + 0,15, dọc ±0,6 m); sân trước là chiếu nghỉ liền của F5 | `test_rail_gap_at_every_flight_mouth` |
| T3 | F4 lên sân cụm trái bị lan can x = −0,6 chắn, đâm vào hông F5 (lối 0,66 m); F2 lên sân miếu thấp chui vào lan can (x 15,4–16,5) | khe lan can ở đầu F4, F2; dời F5 x −3,0 → −4,5 (`F5_X`) → lối vòng từ đầu F4 tới chân F5 rộng 2,16 m | `test_left_court_turn_from_f4_to_f5`, `test_flight_ends_touch_supports` (8 đoạn: mỗi đầu/chân chạm sân/chiếu nghỉ ±0,15 m cùng cao độ; đoạn k và k+1 chung 1 mặt đỡ) |

- Kiểm đỏ: 4 test mới trên cấu hình cũ (F5 −3, thang trong trên sân trước, lan can liền) → 4/4 FAIL đúng lý do; cấu hình mới 4/4 xanh. 1 vòng sửa là đạt.
- Ruling R8: dời F5 1,5 m sang trái — lòng thang F5 trên sườn (6 m giữa sân cụm trái và bệ) đi theo, tấm đá/cột tự tránh; bắt buộc để đầu F4 có lối ≥ 2 m. Lệch concept ≈ 1,5 m ở đoạn thang này.
- 🟡 gờ kapota của 3 mảng bệ sân trong nhô 0,25 m vào 2 khe thang (lẫn vào 2–3 bậc trên cùng) — nhìn như gờ chạy vào thang, cỡ sa bàn không thấy lỗi.
- Chốt: job #399 `assemble_glb` → `clockwork\singularity-mount-meru.glb` (15,7 MB, 297,3k tam giác, 92 bậc thang lớn + 20 bậc thang trong); `test_singularity_mount_meru_real.py` 25/25 xanh trên chính file này.
- Ảnh: `screenshots\QA4_stairs_{0,90,180,270}.png` (4 mã băm khác nhau) + `QA4_stairs_sheet.png`; cận cụm thang `STAIRS_closeup_final.png` (F3 → chiếu nghỉ → F4 → sân cụm trái → F5) và `STAIRS_closeup_palace_final.png` (đầu F5 + sân trước + 2 khe thang trong).

# v3e — lỗ đen trên chóp + mái lơ lửng (2026-12-04, anh bắt trên app)

| # | Lỗi | Nguyên nhân (đo) | Sửa | Test |
|---|---|---|---|---|
| H1 | Chóp/miếu TRELLIS lủng lỗ đen | lưới KÍN (0 cạnh hở sau gộp đỉnh, 0 pháp tuyến ngược); texture nướng 4096² có 8,0 % điểm < nửa trung vị, có cả mảng UV gần đen → app PBR hiện như lỗ | `_clean_dark_blotches` lúc nạp mảnh: điểm tối hơn 0,75 × max(TB vùng r 48, 0,8 × trung vị) thay bằng màu TB điểm sáng quanh nó; còn 1,5 % (glb) | đo texture trong glb (script scratchpad) |
| H2 | Tấm mái lơ lửng sau cung điện (chỗ anh khoanh) + 2 chòi vòm D1/D2 treo trên cao | sảnh cánh `mandapa_1` đặt nền 33,4 (= Z_FORE − 0,6) trong khi đứng trên sân trong 37 và chòi D1/D2 tính theo 37 → tầng dưới chìm 3,6 m, chỉ lòi mái; chòi cách mái 3,6 m | nền sảnh cánh = Z_SUMMIT; bỏ bệ + trụ ốp chôn trong bệ sân trong | `test_wing_hall_and_roof_kiosks_not_floating` (glb cũ: đáy 32,40 → ĐỎ; mới xanh, chòi chạm mái ±0,15 m) |

- Chốt: job #402 `assemble_glb` → `clockwork\singularity-mount-meru.glb` 297,2k tam giác; test 26/26 xanh trên chính file này.
- Ảnh: `screenshots\QA4_final_{0,90,180,270}.png` (4 mã băm khác nhau) + `QA4_final_sheet.png` + `QA4_final_crops.png` (khung 3D phóng to); cận `PALACE_closeup_final.png`.
- Hết ❌. 🟡 còn: R8 (F5 lệch concept 1,5 m), gờ kapota nhô vào khe thang trong, G3/G5/G6 cũ.

- 2026-12-04 (v3f): cửa tối tầng trên cùng của tháp trước lòi khỏi đỉnh tháp (đo glb: 37,80 vs đỉnh 36,5) → tấm đen lơ lửng giữa cột chòi D4. Chỉ dựng cửa nằm gọn trong thân tháp; test `test_front_tower_windows_inside_body` (glb cũ ĐỎ). Job #404 vào app, test 27/27, QA4 chụp lại `QA4_final_*`.

- 2026-12-04: **anh CHỐT bản thật E4b Meru.** Bản cơ khí: chưa làm (anh chưa triển khai cơ khí nhà nào).

---

## 2026-12-08 — Dựng Mới Bản Cơ Khí Chuyển Động (`Chế Độ C — horological_idle`, `singularity-mount-meru_mechanism.glb`)

- **Hiệu chuẩn camera riêng cho ảnh Concept cơ khí (`1376 × 768`):** `RMS = 2,52 px <= 6,0 px` trên `16` mốc cứng (`az = -45,24°, el = 9,21°, D = 351,57 m, lens = 81,18 mm, H_C = 28,80 m, Z_DECK = 6,60 m, Z_BOT = -5,90 m`), lưu tại `singularity-mount-meru_mechanism.camera.json`.
- **Ruling: Neo mặt bằng 3 cụm đền gọn trong khay bát giác `H_C = 28,80 m` kèm hệ số cao độ `Z_SCALE = 1,155` từ `Z_DECK = 6,60 m`** — ở góc ngẩng thấp `el = 9,21°`, phép chiếu ngược 2D→3D tự do gây dịch ngầm chiều sâu `~4 m` trên mỗi `1 m` cao độ (`KINH_NGHIEM.md` §15); neo mặt bằng giữ `out_of_tray = []`, vừa khớp bóng `OVL_mech_final.png` vừa tròn đều `360°` trên góc `OVERHEAD 90°`.
- **Ruling: Bảo toàn 100% phom tháp Shikhara Vệ Đà đóng kín (`Zero Blooming Petals`, `Zero Forced Crystals`) + Đo chính xác đường sinh thuôn của phôi `e4br_spire_hi/lo` & `e4br_shrine`** — ôm khít `13` vành bánh răng hành tinh rỗng tâm theo `r_mesh(z) + 5,5 cm` trên đai ổ bi thép tôi xanh `CW_planetary_raceways` (`0` khe hở không khí, răng nhô ra ngoài bóng gờ mái `+0,256 .. +0,420 m`); dời tâm `CW_g_spire_ring_LS` thêm `dy = +1,30 m` (`inner_bore_m = 1,96 m`) đồng tâm tuyệt đối với chóp trên của `e4br_shrine`; đặt `11` chóp Kalasha mũi khoan thiên văn xoắn đôi `2-flute` (`2-manifold`) tại `zc + 0,973·sp_h` đạt `gear_wall_overlaps = []` (`0` mặt tam giác chồng lấn BVH kể cả khi gộp `CW_shikharas_all`).
- **Ruling: Cơ khí hóa đồng bộ 5 vùng truyền động trong `1` clip `idle` `8,0 s @ 24 fps` (`seam_err = 0,000° / 0,000 mm`)** — `45` bánh răng `2-manifold` (`chassis_dual_bays`: `2` chồng `4` tầng trống đồng dày `740 mm` xoay đan chiều + `2` xi-lanh ống xếp đồng đỏ + `3` ống đồng chữ U mỗi khoang + bánh đà + mặt đĩa la bàn tủ kính bát giác; `left_scissor_lift`: giàn thép chữ X đôi `1,08 × 0,32 m` + `4` trục vít me xoắn đứng `CW_lead_screw_0..3` tự xoay; `lower_shrine_turntable`: `2` trục đứng `6` bánh răng ngang; `cliff_gorge_train`: `5` đại bánh răng nan hoa hẻm núi sau `6` vế thang đồng vàng zíc-zắc; `shikhara_planetary_rings`: `13` vành bánh răng hành tinh xoay ngược chiều với `11` mũi khoan thiên văn Kalasha `±2 / ∓1` vòng), cộng `CW_pendulum` (`±6,5°`) & `CW_dial_pointer` = **`62` node chuyển động mượt**.
- **Đóng gói & Nghiệm thu (`3` vòng `v1 → v2 → final`, bảo toàn 100% Bản thật):**
  - Mọi job render nháp (`#1527..#1558`) truyền `slug = null`. Job chính thức `#1560` (`assemble_mechanism_glb`) xuất `clockwork\singularity-mount-meru_mechanism.glb` (**`6,06 MB` JPEG+Draco**, `353.654` unique / **`416.654` instanced tris `<= 900.000`**, `63` cụm, `sha256 = eaaae4a5a2804362642c76b5b38d619812746b12743a93f1ac6e732cabd22163`).
  - **Bản thật nguyên vẹn 100%:** `singularity-mount-meru.glb` giữ nguyên `sha256 = b8a80265f66765c091700e65e1744c8edbb831bde61fcebfb7a032f4a29fcd27` và `singularity-mount-meru_preview_1080p.png` giữ nguyên `sha256 = 4d47d9e4c0c4bb479c355c6baeb55e9c286096b1d86f41c49f6c5085c604e415`.
  - **Test tự động:** **`61/61` XANH 100%** (`27/27` Bản thật + `13/13` Cơ khí E4-B + `21/21` Lõi động học).
  - **Sân khấu WebGL `akunarch.exe`:** `QA4_mech_final_{0,90,180,270}.png` (4 SHA-256 khác nhau) → `QA4_mech_final_sheet.png`; `MOTION_idle_proof.png` (3 mốc `seek(0,0 / 1,4 / 3,6 s)` 3 SHA-256 khác nhau, **`changed_px = 4.345`**, `max_delta = 198,00`). Chờ anh xem duyệt & nhắn `OK` mới xóa nháp `scratch\redo\e4b_meru_sanctuary\` (chưa chạy `KTX2`).

### Tinh Chỉnh `v3/final` Theo Ảnh Khoanh Tròn Của Tác Giả (`2026-12-08`)
- **Ruling: Cơ cấu nhấp nhô động học toàn bộ Cụm Đền Trái & Giàn Cắt Kéo Co Duỗi (`CW_left_platform_mover` + `12` thanh chữ X `CW_scissor_arm_b0..2_t0..1_{p,n}` + Cầu dẫn bản lề `CW_scissor_gangway`)** — hành trình nhấp nhô `±1,35 m` (**`2,70 m` toàn biên độ**, `2` chu kỳ/`8,0 s`, `seam = 0,000 mm`); `12` thanh thép cứng `9,35 m` gấp mở động học thật `~14,2°` toàn hành trình (`0` kéo giãn thanh thép), `4` ống lồng đai ốc đồng `CW_lead_screw_sleeves` (`r_in = 0,56 m > r_screw = 0,48 m`) trượt khít quanh `4` trục vít me tự xoay, cầu dẫn đồng bản lề `CW_scissor_gangway` nghiêng mượt nối chiếu nghỉ vách núi cố định vào sàn đền nhấp nhô, đồng thời các vành hành tinh `L1..L3` & mũi khoan Kalasha `L1..L3` vừa nhấp nhô đồng bộ vừa tự xoay (`dynamic_bob_overlaps = []` tại cả đỉnh `+1,35 m` lẫn đáy `-1,35 m`).
- **Ruling: Dàn `16` bánh răng cầu thang bản dày `640–840 mm` & xếp dày đặc suốt 6 vế thang (`cliff_gorge_train`)** — nâng từ `5` bánh mỏng lên **`16` bánh răng mặt bích đôi & trống đồng dày `640–840 mm`** xếp thành `4` cụm ăn khớp liên hoàn từ chân thang `F1` (`z = 7,75 m`) qua bụng thang `F4/L3/F5`, vách hẻm núi sau thang tới hông & gầm vế thượng `F6` (`z = 36,3 m`), kèm dầm thanh răng cưa đồng dưới bụng thang.
- **Ruling: Đại bánh răng dưới gầm bệ mở to lấp đầy khoang máy (`chassis_bays` `19` chiếc + `lower_shrine_turntable` dày `480 mm`)** — lùi vách ngăn hậu hộp bệ vào `-11,80 / +11,80 m`, nâng chồng `4` tầng bánh răng chính lên **`Ø 13,42–14,22 m` (`thickness = 900–920 mm`)** kết hợp chồng `3` tầng bánh răng phụ **`Ø 7,08 m` (`860 mm`)** trải kín `21,5 m` bề ngang khoang máy và đôi bánh đà mũi trước **`Ø 9,22 m & Ø 8,06 m`** dưới con lắc.
- **Nghiệm thu `job #1579`:** `clockwork\singularity-mount-meru_mechanism.glb` (**`6,65 MB` JPEG+Draco**, `432.762` unique / **`495.762` instanced tris `<= 900k`**, `94` cụm, **`61` bánh răng**, **`93` node chuyển động mượt**, `sha256 = d8289ea8ab3d33105e60211bb832d591b5358107dacae2073aa144842142a4b2`, Bản thật nguyên vẹn `sha256 = b8a80265f66765c0...`), test **`62/62` XANH 100%**, `QA4` 4 góc (`d235ba2ff545ea00`, `f8c116eb9437f0b7`, `e6b4e90b494c819b`, `bf3f44a443e00713`) & `MOTION_idle_proof.png` (`t = 0,0 / 1,1 / 3,1 s`, **`changed_px = 15.468`**, `max_delta = 239,00`).

### Tinh Chỉnh `v4/final` — Hệ Thống Thang Cuốn Cơ Khí 6 Vế (`78` Bậc Trượt) & 16 Bánh Răng Ăn Khớp Vòng Chia (`2026-12-08`)
- **Ruling: Chuyển trọn `6` vế cầu thang zíc-zắc thành Thang Cuốn Cơ Khí thật (`CW_esc_step_f0..5_*`, `78` bậc phẳng ngang dùng chung 1 mesh `2-manifold`)** — có tấm lược đồng 2 đầu & hộp bụng máng kín che `100%` nhánh hồi ngầm (`0` chớp nháy, `seam = 0,000 mm`), kết hợp **`16` bánh răng cầu thang bản dày `640–840 mm` căn khớp chính xác vòng chia răng (`11` cặp ăn khớp `D = r_p1 + r_p2`, quay ngược chiều)** kèm `CW_escalator_arbors` trục đỡ neo vách (`0` bánh răng lơ lửng).
- **Nghiệm thu `job #1593`:** `clockwork\singularity-mount-meru_mechanism.glb` (`6,84 MB` JPEG+Draco, **`500.3k` instanced tris `<= 900k`**, `172` cụm, **`61` bánh răng + `78` bậc thang cuốn + `12` thanh cắt kéo + ... = `171` node chuyển động mượt**, `sha256 = 2db3e85e707a0a8d7226b500d15fee96a80e829ec195dbfbb7d4986103169027`, Bản thật nguyên vẹn `sha256 = b8a80265f66765c0...`), test **`63/63` XANH 100%**, `QA4` 4 góc (`ed898085d3ec44b8`, `151832c0b13860a3`, `1f5c6013d2f5bfa5`, `fde499f16d704826`) & `MOTION_idle_proof.png` (**`changed_px = 16.399`**, `max_delta = 239,00`).

### Tinh Chỉnh `v5/final` — Hệ Vận Chuyển 3 Chặng Hợp Nhất (`Thang Cuốn Hạ → Ròng Rọc 6 Ghế Xích Đu Cáp Đôi → Thang Cuốn Thượng`) & Chuỗi Truyền Động Ăn Khớp Răng 100% (`2026-12-08`)
- **Ruling: Thiết kế tuyến vận chuyển cơ khí 3 chặng hợp nhất có logic công năng – truyền động hoàn chỉnh (`idle = 16,0 s @ 24 fps`)** — **(Chặng 1)** Thang cuốn Hạ `E1 (36,2°) → L1 → E2 (30,1°)` (`30` bậc trượt) đưa lên Sân Miếu Thấp & Sàn Đón Ròng Rọc Hạ (`14,57 m`); **(Chặng 2)** Hệ Ròng Rọc Cáp Đôi Tuần Hoàn (`CW_pulley_haul_cables` + `2` Puli rãnh đôi `CW_g_pulley_sheave_low/high` quay **cùng chiều `+3` vòng** kéo nhánh cáp trên đi lên) mang **`6` Ghế Xích Đu Đồng Chạm Vệ Đà (`CW_pulley_swing_chair_0..5`)** luôn treo thẳng đứng trọng trường (`0°` nghiêng, cao độ mặt ghế tại 2 trạm đúng `~0,65 m` tầm ngồi) vượt vách vực `11,0 m` lên Trạm Trung Chuyển Thượng `L_top` (`25,54 m`, rẽ trái qua cầu dẫn bản lề sang Đền Giàn Cắt Kéo nhấp nhô `2,70 m`); **(Chặng 3)** Thang cuốn Thượng `E3 (42°) → L_mid_up → E4 (39,3°)` (`34` bậc trượt) đưa thẳng lên Sân Trước Cung Điện Đỉnh (`38,25 m`).
- **Ruling: Khóa cứng 100% ăn khớp vòng chia răng (`D = r_p1 + r_p2`) & đúng tỷ số vận tốc răng (`z1·t1 + z2·t2 == 0`, họ `144` răng/chu kỳ) kèm trục truyền đồng trục nối thẳng vào 2 Puli** — đồng phẳng `11` bánh răng nan hoa lộ thoáng tại `y = -6,10 m` nối liền mạch từ boong thép → `g_pulley_lower_gear (48T, +3)` [trục thép đồng trục `Ø 0,60 m` xuyên thẳng ra tâm Puli Hạ] → cầu nối Euclid 2 tam giác cân `36T(-4) ↔ 48T(+3) ↔ 36T(-4)` → `g_pulley_upper_gear (48T, +3)` [trục thép đồng trục xuyên thẳng ra tâm Puli Thượng] → nhánh dẫn động Thang cuốn Thượng `E3 & E4`; đồng thời căn đồng cao độ & khớp pha răng cho cả `3` cặp bánh răng dưới bệ Miếu Thấp (`48T ↔ 48T`, `D = 6,0142 m`).
- **Nghiệm thu `job #1598`:** `clockwork\singularity-mount-meru_mechanism.glb` (`6,84 MB` JPEG+Draco, **`497,5k` instanced tris `<= 900k`**, `167` cụm, **`64` bánh răng/puli + `64` bậc thang cuốn + `6` ghế xích đu + `12` thanh cắt kéo = `166` node chuyển động mượt**, `sha256 = cb6766b04d1de427bc806e5e360a4815fd27f8ea331343d3f829dd45b3b16e80`, Bản thật nguyên vẹn `sha256 = b8a80265f66765c0...`), test **`63/63` XANH 100%**, `QA4` 4 góc (`69d7977e20eaf4fd`, `49cfca0e653ced14`, `52e54f06b22362b6`, `722b561ac10cf1f4`) & `MOTION_idle_proof.png` (**`changed_px = 15.602`**, `max_delta = 240,00`).


### Tinh Chỉnh `v6/final` — Phương Án A Đã Duyệt (`Bàn Nâng Đứng Thẳng Đứng 0° + Đối Trọng Ngược Pha`, `Tuyến 3 Thang Cuốn Vuông Góc 90°` & `Sảnh Đôi Trụ Cổng Đón Thượng Tầng`) (`2026-12-08`)
- **Ruling: Chuẩn hóa 100% mặt bằng vận chuyển vuông góc `90°` (`0` vế thang chéo, `0` cắt chéo trục) & Sảnh Đôi Trụ Cổng Đón Thượng Tầng (`CW_palace_arrival_portico` — Sửa lỗi `#1`)** — thay thế vế thang chéo đâm lệch trụ tay vịn vào cửa Cung Điện bằng Thang cuốn Thượng `E3` (`22` bậc trượt) chạy thẳng hướng Bắc `+Y` (`x = 3,30 m, dx = 0,000 m`) đáp vuông góc `90°` lên sảnh công-xôn `CW_palace_arrival_portico` (`4,60 × 2,63 m`, chừa thềm phẳng ngang `2,15 m` trước ngưỡng cửa `Y0 = -2,50 m`), hai bên có lan can Vedika dẫn vào **Đôi Trụ Cổng Đón Vệ Đà (`Torana Stambhas`, cao `3,15 m` đỉnh vòm khía Amalaka)** mở lối trang nghiêm rộng `3,00 m` vào Sân Trước Cung Điện Đỉnh (`38,25 m`).
- **Ruling: Thay vòng ròng rọc ghế xích đu nghiêng bằng Hệ Bàn Nâng Đứng Tịnh Tiến Thuần Thẳng Đứng `0°` + Quả Đối Trọng Ngược Pha & Đôi Puli Đỉnh Tháp (`CW_vertical_lift_platform`, `CW_lift_counterweight`, `CW_lift_sheave_front/rear`, `CW_lift_rack_pinion` — Sửa lỗi `#2`)** — **(Chặng 1)** Thang cuốn Hạ `E1 (+X, 15 bậc) → Chiếu nghỉ góc vuông L1 → E2 (+Y 90°, 17 bậc)` lên Sân Miếu Thấp & Hành Lang Đón Hạ (`14,57 m`); **(Chặng 2)** Bàn Nâng Đứng Vệ Đà `3,60 × 3,20 m` giữ phẳng ngang `0°` (`ΔX = ΔY = 0,000 m`), mở thông hai cửa Đông–Tây, trượt thẳng đứng từ `14,57 m` lên `25,54 m` (`hành trình 10,97 m` có nhịp dừng đón-trả khách êm `C¹` ở cả 2 trạm), treo qua cáp đôi lên **Đôi Puli Ròng Rọc Đỉnh Tháp tại `z = 31,35 m`** (cao hơn nóc khung bàn nâng cực đại `28,32 m` tới `> 3,0 m` → **`0%` khả năng va đụng puli!**) nối sang **Quả Đối Trọng Đồng Khắc Rãnh (`CW_lift_counterweight`)** chạy ngược pha phía sau (`y = -10,80 m`) cùng bánh răng `CW_lift_rack_pinion` ăn khớp thanh răng đứng; **(Chặng 3)** từ Sảnh Thượng `L_top` (`25,54 m`, rẽ Tây qua `CW_scissor_gangway` sang Cụm Đền Giàn Cắt Kéo nhấp nhô `2,70 m`) khách rẽ vuông `90°` hướng Bắc lên Thang cuốn Thượng `E3` vào thẳng Cổng Đón Cung Điện.
- **Ruling: Tách bạch không gian mặt bằng `OVERHEAD 90°` & Khóa `16` cặp bánh răng ăn khớp vòng chia `0,000 mm` (`z1·t1 + z2·t2 == 0`, họ `144` răng/chu kỳ)** — Thang cuốn `E3` kèm chuỗi `4` bánh răng bụng thang `g_e3_0..3` nằm gọn cánh trái (`x = 3,30 m`), Tháp Bàn Nâng & Đối Trọng nằm gọn cánh phải (`x = 7,65 m`), và dàn `8` đại bánh răng vách núi đồng phẳng `g_gorge_chain_0..6 + branch` (`m = 84 mm`, dày `680–740 mm`) nằm gọn phía sau tháp nâng (`y = -6,10 m, x ∈ [5,6; 11,7]`), kết hợp `g_e1_head/tail`, `g_e2_0..2` và `3` tầng bánh răng Miếu Thấp đồng cao độ `48T ↔ 48T`.
- **Nghiệm thu `job #1611`:** `clockwork\singularity-mount-meru_mechanism.glb` (**`6,85 MB` JPEG+Draco**, `434.282` unique / **`500.462` instanced tris `<= 900k`**, `156` cụm, **`62` bánh răng liên tục + `3` puli/pinion đảo chiều + `54` bậc thang cuốn + bàn nâng + đối trọng + `12` thanh cắt kéo = `154` node chuyển động mượt `16,0 s` `0,000° / 0,000 mm` giật**, `gear_wall_overlaps = []`, `dynamic_bob_overlaps = []` ở cả 4 pha `lift_bot / peak / lift_top / trough`, `sha256 = 3930960bbb7b143944495c3e43f10134087e2c5b07f8adc78183228c9f543df3`, Bản thật nguyên vẹn `sha256 = b8a80265f66765c0...`), test **`63/63` XANH 100%**, `QA4` 4 góc (`ee05a16e37ad2ea8`, `4184a0914ec070a5`, `4f534e7c20760b16`, `7960ca5456954829`) & `MOTION_idle_proof.png` (`t = 0,0 / 5,0 / 7,5 s`, **`changed_px = 16.456`**, `max_delta = 239,00`).
