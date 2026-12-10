# E4b `singularity-mount-meru` — Quần Phong Tuyết Sơn Meru & Cung Điện Vệ Đà · BẢN THẬT (v3, Claude 2026-12-03)

Concept: `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e4b_meru_sanctuary_real_hero.jpg` (= bản `E:\Tools-3D\...`, cùng SHA-256).
Module: `bin\scripts\monuments\singularity_mount_meru_real_layout.py` (bố cục + núi, numpy) · `singularity_mount_meru_real_parts.py` (dựng, bpy) ·
`assemble_singularity_mount_meru.py` · test `tests\test_singularity_mount_meru_real.py` (21). Bản cơ khí vẫn dùng `singularity_mount_meru_parts.py` (không đụng).
Bản chạy trong app: `projects\singularity-mount-meru\clockwork\singularity-mount-meru.glb` (+ `.camera.json` hero, `.qa.json`, `.parts.json`).

## 1. Camera hero (giải từ 3 góc đáy sa bàn)
az −45,0° · el 26,8° · ống 200 mm · cam (285,16; −284,80; 224,89) → đích (−29,17; 29,21; 0) · RMS 0,1 px (`scratch\redo\e4b_meru_sanctuary\e4b_hero.camera.json`).

## 2. Kiểm kê concept (đếm) → cách dựng

| # | Hạng mục concept | Số / cao độ | Dựng bằng |
|---|---|---|---|
| 1 | Khối núi vuông 56×56 m, mép cắt thấp | mép 3–8 m (dựng 3,2–6,9) | lưới kín 0,25 m: mạng 9 sống núi + ~40 sống nhánh + rãnh khe xuôi dốc + **tấm đá Voronoi** (≈ 280 tấm) |
| 2 | Đỉnh sau (tuyết, gân đá) | 49,8 m (dựng 50,8) | đỉnh sống `rear_*`, tấm đá |
| 3 | Đỉnh trái sau cụm đền trái | 38,8 m (dựng 39,0) | đỉnh sống `left_*`, `saddle` |
| 4 | Vách granite tầng, mỏm, khe đứng, tuyết đọng gờ | khắp sườn đá | tấm Voronoi: mặt tấm thoải (k 0,15–0,6 dốc sườn) đọng tuyết, bậc 1–3 m giữa tấm lộ đá, ranh dọc = khe nứt |
| 5 | Vách CỘT granite dưới cụm đền trái, dưới mặt trước + mặt phải cung điện, quanh miếu thấp | 21 cột sát bệ + 101 cột vách dốc | khối granite góc cạnh kín (icosphere → siêu elip → mặt cắt + khe nứt + cắt bằng đỉnh), tuyết theo pháp tuyến + vệt |
| 6 | Tuyết bám cả vách | tuyết 32,7 % pixel (concept 31,5 %) | vật liệu theo pháp tuyến + nhiễu vệt; tuyết nhìn từ trên 0,78 |
| 7 | Mặt cắt sa bàn: vỉa đá xám xanh, gờ tuyết rủ, nhũ băng | 4 mặt, 255 nhũ băng | vỉa phân lớp (chamfer box kín), gờ tuyết nhô 0,22–0,4 m, nhũ băng tiện tròn |
| 8 | Bệ cung điện 2 sân | sân trước 34 · sân trong 37 · 29,5×18 m | bệ sa thạch có gờ, lan can vedika, 2 thang trong |
| 9 | Hậu cung + đại tháp S1 | bệ 40 · búp ≈ 58,7 m (R1) | bệ + TRELLIS #10 `e4br_spire_hi` |
| 10 | 5 tháp phụ S2–S6 | sân 37 | thân điện code + TRELLIS #10 `e4br_spire_lo` |
| 11 | Sảnh cột mái tháp bậc trung tâm + 4 chóp con | 1 | code |
| 12 | Sảnh cánh phải 2 tầng | 1 | code |
| 13 | Tháp trước góc bệ + vòm D4 | 1 | code |
| 14 | Chòi (chhatri) đỉnh | 7 (5 vòm khía múi D1–D5) | code |
| 15 | Cụm đền trái | sân 23: 3 shikhara L1–L3, 2 điện mái bậc, 2 sảnh cột, 1 chòi góc | code + TRELLIS #10 |
| 16 | Miếu thấp trước-phải | sân 13,5: 1 điện shikhara có hiên | TRELLIS #11 `e4br_shrine` |
| 17 | Thang đá zíc zắc | 6 đoạn, 3 chiếu nghỉ, 92 bậc, sân lát chân thang | bậc đá xám + 2 má lan can sa thạch có trụ búp; lòng thang xẻ/đắp vào sườn (hở ≤ 1,5 m) |
| 18 | Vật liệu | tuyết trắng xanh · granite xám vừa · sa thạch ochre · bậc đá xám · búp đồng vàng | Poly Haven nắn màu |

Chống spoil (L2, L4, E4-B): không thần Deva, không ngai sen, không Diệt Thần Tiễn, không Đá Vàng, không mây sấm, không người.

## 3. Ruling
- R1 búp đại tháp ≈ 58,7 m (không phải 72 m) — camera giải từ sa bàn 56 m.
- R2 thang 6 đoạn (concept đếm được 6).
- R3 miếu thấp dời (19,5; −9,0) để thân điện không chồng nhau.
- R4 `wall_frac` trừ dải 2 m lưng sân (vách lưng sân có trong concept).
- R5 tuyết đo theo tia đứng qua núi + khối đá (≥ 0,55).
- R6 (anh chốt 2026-12-03) `wall_frac` trừ vách BẮT BUỘC do "đỉnh 49,8 m + mép cắt 3–8 m".
- R7 `wall_frac` đo trên mặt trơn; dáng đá = tấm Voronoi + cột (test `test_granite_rock_is_shaped`).
- R8 góc trái-trước sân cụm trái (−19; −24,5) → (−17,4; −24): góc cũ chiếu ra ngoài viền concept.

## 4. Số đo bản chốt
296,6k tam giác · đỉnh 50,8 / 39,0 m · mép cắt 3,2–6,9 m · 255 nhũ băng · 122 cột granite · 280 tấm đá · đá lộ 25,7 % mặt núi ·
`wall_frac` 0,021 · thang hở ≤ 1,5 m · 0 đâm xuyên · 0 lòi sa bàn · pixel hero: tuyết 32,7 % (31,5) · đá tối 40,9 % (35,9) · vàng 129,5k (87,6k).
