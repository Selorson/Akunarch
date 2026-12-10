# Run Log — 2026-12-05 — Antigravity — `/lam-lai-cong-trinh e4a_kalyan_forge` (Bản Thật `singularity-ganges-kalyan`)

## 1. Mục tiêu & Phạm vi
- Dựng lại từ đầu 1:1 **Bản thật** của **House E4-A: Nhà & Xưởng Rèn Thép Wootz Dưới Gốc Me Của Cha Con Kalyan – Dona** (`singularity-ganges-kalyan`) khớp ảnh gốc đã khóa [`concept_house_e4a_kalyan_forge_real_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_e4a_kalyan_forge_real_hero.jpg) (`1376 × 768`).
- Giữ nguyên 100% [`singularity_ganges_kalyan_parts.py`](file:///E:/Akunarch/bin/scripts/monuments/singularity_ganges_kalyan_parts.py) và các phôi `parts\e4a_*.glb` cũ để bảo toàn toàn bộ `14/14` bài test Bản Cơ Khí (`test_singularity_ganges_kalyan_mechanism*.py`).
- Tuân thủ tuyệt đối chế độ song song an toàn: mọi tác vụ GPU xếp qua `GpuJobQueue`; giữ khóa `E:\Akunarch\scratch\redo\_qa4_stage.lock` khi chụp `QA4_final` trên `akunarch.exe`; không chạy KTX2, không đẩy Selorson, không commit git, không xóa file cũ.

## 2. Các file mã nguồn & tài liệu đã tạo / cập nhật
- **Mã nguồn dựng hình & kiểm thử (`E:\Akunarch\bin\scripts\monuments\`):**
  - [`singularity_ganges_kalyan_real_layout.py`](file:///E:/Akunarch/bin/scripts/monuments/singularity_ganges_kalyan_real_layout.py) — Tọa độ chuẩn hóa theo `camfit.py` (`RMS = 16,20 px`) & đồ thị đi bộ `walk_graph` `19` nút / `22` cạnh liên thông 100%.
  - [`singularity_ganges_kalyan_real_parts.py`](file:///E:/Akunarch/bin/scripts/monuments/singularity_ganges_kalyan_real_parts.py) — Vật liệu PBR nướng không lặp vân + hình học `2-manifold` bệ đất bồi kè đá ven sông Hằng, bến nước cuội, thuyền gỗ nan `5,26 m`, 2 thang đá, bể đá tôi thép trên bệ giật cấp, lò nung thép Wootz rực lửa, 2 gian nhà xưởng chữ L mái tranh 4 tầng và 2 phôi TRELLIS chuẩn hóa.
  - [`assemble_singularity_ganges_kalyan.py`](file:///E:/Akunarch/bin/scripts/monuments/assemble_singularity_ganges_kalyan.py) — Đóng gói 5 cụm tháo lắp + xuất `.parts.json` & `.qa.json` (`10` khối đặc `2-manifold`, `15` cặp `BVHTree.overlap`).
  - [`tests\test_singularity_ganges_kalyan_real.py`](file:///E:/Akunarch/bin/scripts/monuments/tests/test_singularity_ganges_kalyan_real.py) — Bộ `6/6` bài kiểm thử TDD khóa chặt quy chuẩn hình học, vật liệu, ngân sách tam giác & chống lộ cơ khí.
- **Phôi `TRELLIS` đã chuẩn hóa sạch (`E:\Akunarch\projects\singularity-ganges-kalyan\parts\`):**
  - `e4a_real_tamarind_tree.glb` (`15,11 MB`, `235.528` tam giác, `open_edges = 0`, `trunk_lean_deg = 0,0°`, cao `12,05 m`).
  - `e4a_real_anvil_stump.glb` (`1,77 MB`, `44.994` tam giác gốc nguyên vẹn, `open_edges = 0`, `trunk_lean_deg = 0,0°`, `floor_tilt_deg = 0,0°`, cao `1,98 m`).
- **Hồ sơ thiết kế, sổ cái & ảnh nghiệm thu (`E:\Akunarch\docs\redo\e4a_kalyan_forge\`):**
  - [`design.md`](file:///E:/Akunarch/docs/redo/e4a_kalyan_forge/design.md), [`ledger.md`](file:///E:/Akunarch/docs/redo/e4a_kalyan_forge/ledger.md) và trọn bộ ảnh `r1`, `r2`, `final` + `QA4_final_{0,90,180,270}.png` / [`QA4_final_sheet.png`](file:///E:/Akunarch/docs/redo/e4a_kalyan_forge/screenshots/QA4_final_sheet.png) trong `screenshots\`.

## 3. Số đo nghiệm thu cuối cùng
- **File `.glb` chính thức (`Job #770`):** `E:\Akunarch\projects\singularity-ganges-kalyan\clockwork\singularity-ganges-kalyan.glb` (`28,40 MB`, **`410.886` tam giác duy nhất / `410.886` instanced** `<= 600.000`, VRAM đỉnh `2.821 MB` khi đóng gói / `4.087 MB` khi render Cycles).
- **Kiểm thử tự động:** `6/6` bài test Bản thật OK + `14/14` bài test Cơ khí OK (`20/20` xanh 100%).
- **Hình học & Va chạm:** `10/10` khối đặc `open_edges == 0, non_manifold_edges == 0`; `15/15` cặp `BVHTree.overlap == 0`; `walk_connected == true` (`blocked_mouths == []`).
- **4 mã băm SHA-256 của `QA4_final` trên `akunarch.exe` (tắt `⊞ Thước`):**
  - `0°`: `b8bc9e35d58115141b8824aa5ce9b05d2cf48596b5244df7aaba3a6b02628e60`
  - `90°`: `d787421c9b3b8ee583f05513b7f52856afae1db9035ba9e5bfa34ae42f162157`
  - `180°`: `1f3326e09f66e15ce58a68f5331f815d75022d68b846f1ff338ca90f6f52d4a6`
  - `270°`: `2e7e548ce74316b2d0125d1cb8de2a3983f394b8a3279d9f9ee02abfc03089ca`

---

## 4. Cập nhật `v2` theo 2 ảnh khoanh đỏ của tác giả (`Jobs #845–#885`)
- **Nối liền 2 gian thành 1 căn nhà chữ L thống nhất + Ổ rơm để ngủ góc Tây-Bắc:** Kéo liền cánh Tây lên sát vách hậu `y = +6,58 m` thông suốt sang `x = +8,48 m`, đặt ổ rơm vàng ấm cúng (`SGK_straw_bed`, `18` cụm rơm tơi + 2 gối cuộn + mền vải thô + đèn dầu đất nung) ở góc trong `(-6,55; +4,95)`.
- **Mái tranh đắp bùn đất xơ xác có 5 chỗ bị lủng lộ mè tre đen khói (`2-manifold`):** Đắp 9 vạt bùn đất ôm sát dốc mái (`SGK_roof_mud_patch_0..8`), khoét 5 lỗ rách méo tự nhiên lộ đòn tay & mè tre ám khói bên dưới (`open_edges = 0, non_manifold_edges = 0`).
- **Lò bầu trét kín bùn đất (`0` gạch lộ) & Cửa lò quay sang trái (`-132°`) hướng về phía đe sắt chính:** Xóa toàn bộ `SGK_exposed_firebrick_*`, trét bùn đất rạn mảnh kín bầu lò & nền lò, mở cửa lửa quay sang trái nhìn thẳng về gốc đe.
- **Tinh giản xưởng còn 1 đe phụ nhỏ, thêm 4 búa ngoài sân & thay 100% vũ khí bằng nông cụ + dao rựa:** Bỏ sạch kiếm Talwar & giáo; thay bằng cuốc bàn (`SGK_farm_hoe_*`), mai (`SGK_farm_spade_*`), liềm (`SGK_farm_sickle_*`), cày gỗ lưỡi sắt (`SGK_wooden_plow`) và dao rựa (`SGK_billhook_*`); thêm 4 búa rèn ngoài sân (`SGK_courtyard_hammer_0..3`).
- **Số đo `v2` chính thức (`Job #845`):** `409.710` tam giác (`29,26 MB`), `6/6` test Bản thật + `14/14` test Cơ khí OK, `15/15` cặp `BVHTree.overlap == 0`, `QA4_final` 4 mã SHA-256 mới (`c9ed63dd...`, `2c4ebb1d...`, `d08a87b3...`, `5507379a...`).

---

## 5. Cập nhật `v3` theo góp ý về logic khối đe 292 TCN, 1 cây búa chất lượng & cửa lò liền khối (`Jobs #961–#969`)
- **Khối đe sắt rèn tay cổ đại 292 TCN dáng dẹp đúng công năng thợ rèn (`e4a_real_anvil_stump.glb`):** Cắt bỏ hoàn toàn khối đe London hiện đại khỏi thớt gỗ me rêu phong ở `z = 1,135 m` (`open_edges = 0`), đúc mới khối đe sắt rèn tay dáng dẹp đầm chắc (`0,94 × 0,49 × 0,235 m` nhô trên mặt gỗ, tổng cao `1,372 m`, `trunk_lean_deg = 0,0°`, `floor_tilt_deg = 0,0°`): mặt bàn đe rộng hơi trũng nhẹ ánh thép chì mờ (`metal_plate_02` + `rock_face_03`), đầu trái thuôn vát thô thành mũi đe dẹp (`flat bick`), gót phải có lỗ đục vuông (`hardie hole`), gờ mép gợn vết búa rèn thủ công tự nhiên; đe phụ trong xưởng cũng đổi sang khối sắt dẹp rèn thô (`SGK_side_anvil_block_0`).
- **Đúng `1` cây búa rèn chất lượng duy nhất (`SGK_courtyard_hammer_0`):** Dọn sạch toàn bộ búa vương vãi dưới sân, đôn gỗ phụ & kìm dưới đất; chế tác 1 cây búa rèn thủ công cao cấp (cán gỗ cứng bầu dục `0,54 m` + đai da sống + nêm thép + đầu búa sắt rèn bát giác vát nêm ngang `cross-peen` có mặt đập thép sáng) đặt gọn gàng trên thềm thớt gỗ ngay trước đe chính.
- **Gờ cửa lò bùn đất liền khối `2-manifold` (`0` ống rời):** Bỏ `SGK_furnace_mouth_arch`, nâng `SGK_ukku_dome` lên `88 × 38` (`open_edges = 0, non_manifold_edges = 0`) vuốt liền gờ bùn quanh vòm cửa lò, thu gọn than hồng & ngọn lửa ấm áp bên trong họng lò.
- **Số đo `v3` chính thức (`Job #961`):** **`417.668` tam giác** (`29,32 MB` / `30.744.308` bytes), `6/6` test Bản thật + `14/14` test Cơ khí OK (`20/20`), `15/15` cặp `BVHTree.overlap == 0`, `QA4_final` 4 mã SHA-256 mới (`e225915d...`, `013d5a0c...`, `b501017d...`, `acb91492...`).

---

## 6. Tinh chỉnh chốt duyệt (`Job #1013`) & Dọn sạch bản cũ / nháp theo lệnh tác giả
- **Cửa lò vuông góc hướng `180°` & Cây búa đặt nằm phẳng khít `0,0 mm` giữa mặt thớt gỗ:** Xoay cửa lò chuẩn hướng `180°` thẳng sang phía Cây Me & Gốc Đe; đặt cây búa rèn duy nhất (`SGK_courtyard_hammer_0`) nằm phẳng khít `0,0 mm` lùi sâu vào giữa mặt thớt gỗ sát trước chân đe (cách mép vỏ ngoài `10–25 cm`, kiểm chứng trên `CLOSEUP_final_stump_top.png` & `CLOSEUP_final_anvil_furnace.png`).
- **Dọn sạch bản cũ & tệp dư (`158` tệp — giải phóng `0,583 GB` / `596,66 MB`):** Xóa cứng trọn thư mục nháp `scratch\redo\e4a_kalyan_forge\`, `5` tệp `.glb` lịch sử trong `clockwork\_master\history\`, bản sao `.glb` gốc dự án, `4` mảnh `parts\e4a_*.glb` trùng 100% SHA-256 với `clockwork\parts\`, `8` tệp thô trùng lặp trong `comfy\` (giữ `trellis_cay_me_agy_3d_ComfyUI_00006.glb` cho đợt làm Bản Cơ Khí) và `46` ảnh trung gian `r1/r2/v2/v2b`. Hậu kiểm `20/20` bài test (`6/6` Bản thật + `14/14` Bản Cơ Khí) xanh 100%.
