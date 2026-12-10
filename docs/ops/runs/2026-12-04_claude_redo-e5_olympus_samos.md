# 2026-12-04 · Claude · E5 Samos–Olympus bản thật (làm lại)

- Module mới `singularity_samos_olympus_real_layout.py` (camera phối cảnh 10 mốc ≤ 9 px, khay, cao độ, địa hình) + `singularity_samos_olympus_real_parts.py`;
  `assemble_samos_olympus.py` viết lại (AGY cũ sao lưu `scratch\redo\e5_olympus_samos\old\`); test mới 13 mục (có kiểm "chân thang giữa không đè vòng cột", tượng không lơ lửng).
- Kết hợp Code Blender (khay, núi lưới kín + đá tảng, sân, vòng cột, rotunda, đại điện, thang, thuyền, thác) + TRELLIS (cổ thụ hoa tím, tượng thần vàng) + ảnh cắt concept (trán tường).
- Vào app: job #452 → `projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.glb` 261,7k tam giác · test 13/13 · QA4 4 góc 4 mã băm khác nhau.
- 3 vòng tự soi (ledger): phát hiện + sửa thang đè vòng cột, khối núi vuông ở lưng, thác thiếu, trán tường bị che.
- Không KTX2, không GPU/ComfyUI/Colab, không đẩy Selorson, không commit, không xoá bản cũ.
- Lưu ý: chạy nhầm `build.sh` bản copy E6 một lần → sinh `scratch\redo\e6_dun_scaith\draft\` (11 MB, nháp của em; mã E6 không đổi). Nháp E5: `scratch\redo\e5_olympus_samos\draft\` 246 MB (chờ anh cho dọn).
- Chờ anh: duyệt/chê; 🟡 đá núi, chi tiết kiến trúc, nước; sau đó bản cơ khí.

## v2 (sau phản hồi anh trong app)
- Xoá 2 tượng thừa, tượng 1 đối xứng; thiết kế lại mạng thang có đầu/đuôi (thêm thềm lối ra + chiếu nghỉ + 5 bậc lên bệ cổ thụ); tách rotunda khỏi vòng cột; cây nằm trọn trong bệ; thuyền ra nước thoáng; thác chảy từ khe đá; đài phun đúng chỗ concept.
- Test 19 (18 chạy + 1 skip), thêm qa `overlaps` BVH 13 cặp; glb vào app lại (job #459), QA4 chụp lại.
- Chờ anh: 2 ảnh Antigravity cho nữ thần bán khỏa + nhóm hải mã đài phun (`docs/redo/e5_olympus_samos/agy_statue_prompts.md`), rồi em đúc TRELLIS qua Trạm Mây (cần anh bấm Cho phép Drive + duyệt CU).

## v3 (hoàn tất cây thẳng, lối đi ngang, 2 cột đầu thang phải & đủ 3 tượng vàng khác nhau — Claude + Antigravity)
- Tiếp nối mã v3 của Claude + 2 mảnh TRELLIS đã đúc xong trong `comfy\`: cập nhật `sculpt\prep_sculpts.py` chuẩn hóa `e5r_goddess.glb` (`30k` tam giác, `rx=-21°`) và `e5r_fountain_group.glb` (`35k` tam giác, `rx=-9°`), nhuộm vàng đồng `tint_statue`, đồng bộ trục mặt trước `-Y` với `e5r_statue.glb`.
- Tự soi vòng 1 v3 (`job #463` → sửa `v3b` `job #466`): hạ trụ trong lòng bể đài phun xuống trống thấp `0,50 m` để bỏ lỗi chồng 2 lớp bệ dưới chậu vỏ sò 2 tầng của `e5r_fountain_group`, nâng hải mã lên `4,3 m` và xoay `rz=-148°` hướng vào sân (`R13`); chỉnh `S1` (`rz=+42°`) & `S2` (`rz=+20°`) cùng cao `4,85 m` quay mặt đối xứng qua thang giữa khớp bóng concept (`R14`); đóng/mở lại sân khấu 3D trước `qa4.mjs` để nhả cache RAM bản v2.
- Vào app chính thức: job **#466** (`assemble_glb`) + job **#467** (`render_preview_card`) + job **#468** (`TOP_v3.png`) → `clockwork/singularity-samos-olympus.glb` (`19,45 MB`, **325.093 tam giác**, 70 vật thể) · test **21/21 xanh (0 skip)** · `14/14` cặp BVH overlap `= 0` · `CMP_final.png`, `OVL_final.png`, `TOP_v3.png`, `QA4_final_{0,90,180,270}.png` (4 mã băm khác nhau) + `QA4_final_sheet.png`.
- Không chạy KTX2, không đẩy Selorson, không commit git, không xoá bản cũ hay thư mục nháp E5/E6. Chờ anh duyệt chốt bản thật E5 v3.

## v4 (sửa 4 điểm anh khoanh cận cảnh: trụ đầu thang phải mượt, lan can ban công trước, thang xuống cây thần & hành lang hông trái — Antigravity)
- Hình 1: Kết thúc hai má thang phải mượt vào trụ vuông phẳng, hạ thấp & thu gọn 2 cột rãnh thắp lửa (`h=2,85 m`, `r=0,31 m`) đặt thẳng lên trụ đầu má thang (`R15`), bỏ gờ `tree_drum` `40 cm` cắt ngang sàn đi bộ.
- Hình 2–4: Đua ban công đá đỡ con-sơn ra `y=28,75` có lan can con tiện đá chỉ vàng nhìn xuống quảng trường; bỏ 3 đèn cao `TALL_STANDS`, mở cầu thang 9 bậc rộng `4,8 m` từ hông phải đại điện xuống sân cây thần; dựng hành lang trên ốp diềm vàng + thang 13 bậc đế đặc + hành lang dưới có lan can nối hông trái đại điện xuống thang trái (`R16`).
- Vào app chính thức: job **#476** (`assemble_glb`) + **#477–#482** (preview, `TOP_v3`, `CLOSEUP_1..4`) → `337.753` tam giác (`19,47 MB`, 76 vật thể, `211` con tiện) · test **21/21 xanh** · `17/17` cặp BVH overlap `= 0` · `QA4_final` 4 góc mới trong `akunarch.exe`.

## v5 (xoá đèn thân thang, thang trái lên thẳng hành lang `z=26,5`, lấp đặc bệ cây chính giữa sân tròn & căn vuông tâm 2 tượng — Antigravity)
- Xoá 6 đèn giữa thân thang trái/thang phải (`R17`); bỏ cầu thang phụ hông trái, cho `STAIR_LEFT` (`47` bậc) lên thẳng mặt hành lang phẳng `z=26,5 m` bên hông trái đại điện (`R18`); đưa cây thần về đúng tâm sân tròn `(14,8; 43,0)` (`offset = 0,0 m`) kèm bệ bát giác viền vàng & đá cẩm thạch lấp đặc hốc lõm gốc cây; căn bù tâm đế vuông & xoay phẳng `0,0°` cho cả 2 tượng vàng `S1`/`S2` trên hai cánh ban công đối xứng (`R19`).
- Vào app chính thức: job **#483** (`assemble_glb`) + **#484–#489** (preview, `TOP_v3`, `V5_1..4`) → `334.553` tam giác (`19,45 MB`, 74 vật thể, `196` con tiện) · test **21/21 xanh** · `17/17` cặp BVH overlap `= 0` · `QA4_final` 4 góc mới trong `akunarch.exe`.

## v6 (bồi đắp đầy đặn gò đá cẩm thạch đỡ kín gầm rễ phía tây Cây Thần — Antigravity)
- Xử lý điểm anh khoanh (`3ceb2ef0.jpg`): đắp gò đá cẩm thạch 2 tầng (`r_kerb = 4,68 m`) đỡ gầm rễ phía tây (`job #490–#494`, `335.233` tam giác), nhưng đá đắp cao che lấp gốc cây và mảnh `e5r_tree.glb` cũ vẫn bị lệch tâm/nghiêng `9,1°`.

## v7b (chuẩn hóa lại `e5r_tree.glb` thẳng đứng `1,3°` đúng tâm gốc + dựng bệ đá 2 tầng cao `1,86 m` lộ trọn gốc rễ như ảnh gốc — Antigravity)
- Chuẩn hóa lại `e5r_tree.glb` từ bản thô `comfy\...00012.glb` bằng phép trượt dọc `Z` (`z' = z + 0,115x - 0,235y`) khử dốc mặt sàn isometric mà giữ nguyên thân thẳng đứng (`tree_lean_deg = 1,3°`), cắt phẳng đáy ở `zcut = 0,118` giữ nguyên vẹn 100 % gò đá trắng hoa văn vàng & bộ rễ bạc (`open_edges = 0`), căn tâm `(0, 0)` theo đúng gò đá gốc `z < 0,16`.
- Bỏ toàn bộ đá đắp che gốc của v6; dựng bệ thờ cẩm thạch–vàng 2 tầng cao `1,86 m` (`8` trụ góc bát giác + 2 dải phù điêu vàng `meander_gold` + đài trụ `16` cạnh `r = 3,86 m`) đúng tâm sân tròn `(14,8; 43,0)` đỡ trọn gò rễ (`rz = 29,2°`, `R21`).
- Vào app chính thức: job **#501** (`assemble_glb`) + **#502–#506** (preview, `TOP_v3`, `V7_tree_*`) → `338.842` tam giác (`19,50 MB`, 76 vật thể, `196` con tiện, `tree_lean_deg = 1,3°`, `tree_base_offset = 0,0 m`) · test **21/21 xanh** · `17/17` cặp BVH overlap `= 0` · `QA4_final` 4 góc mới trong `akunarch.exe` (4 mã băm khác nhau).
