# Nhật ký chạy phiên — Hoàn thiện Bản Siêu Cơ Khí Chuyển Động House A5: Quần Đảo Bay Thiên Không & Tháp Hỗn Thiên Nghi Phong Lôi (`sky-sanctum-spire` / `a5_sky_archipelago`, Chế độ C)

- **Ngày:** `2026-12-07`
- **Agent:** `Antigravity`
- **Chế độ:** `/lam-lai-cong-trinh a5_sky_archipelago` — **Chế độ C (`horological_idle`, `8,0 s @ 24 fps`, `192` khung, `0` giật)** bám sát tinh thần & bố cục [`concept_house_a5_sky_archipelago_clockwork_hero.jpg`](file:///E:/Akunarch/concepts/great_houses_locked_3d/concept_house_a5_sky_archipelago_clockwork_hero.jpg) (`1376 × 768`), tuân thủ `SKILL.md` & `KINH_NGHIEM.md §18`, bảo toàn nguyên vẹn 100% Bản thật (`sky-sanctum-spire.glb`, SHA-256 `28e0a507719ed6f0...`).

## 1. Các Quyết Định Kỹ Thuật (`Rulings`)

1. **`Ruling CW-A5-01` (Giải Camera Phối Cảnh Riêng `RMS = 3,24 px` & Chiếu Ngược Toạ Độ Lưới Pixel `0,0 px`):**
   - Kẻ lưới toạ độ `50 px / 100 px` lên `concept_house_a5_sky_archipelago_clockwork_hero.jpg` (`1376 × 768`) và giải 33 mốc qua `camfit_mech.py` đạt **`RMS = 3,24 px <= 6,0 px`** (`az = -89,61°`, `el = +31,21°`, `D = 297,05 m`, `lens = 106,86 mm`), lưu chính thức tại `clockwork/sky-sanctum-spire_mechanism.camera.json`.
   - Chiếu ngược (`Grid Back-Projection`) chính xác tâm & bán kính của đại bánh răng 6 nan hoa mặt vách trước `CW_g_cliff_giant` (`[1,24; -9,28; -8,65] m`, `R = 4,35 m`, chiếu trúng pixel `(712; 574)`), cặp bánh sườn Tây Nam và 9 bánh răng trên 3 Đảo Vệ Tinh.
2. **`Ruling CW-A5-02` (Đài Hỗn Thiên Nghi 5 Vòng Khuyên Đa Trục & Tháp Lồng Cơ Khí Bát Giác 2 Tầng Xoay Ngược Chiều):**
   - Phân tách 5 vòng khuyên đồng vàng – thép xám `CW_arm_ring_0..4` (`2-manifold` tiết diện chữ H gờ kép) trên 5 vỏ cầu độc lập (`R = 4,01 → 5,87 m`, khe hở giữa mọi vòng `>= 18 cm` → `armillary_ring_overlaps == []` ở mọi góc quay đa trục), bao quanh Tinh Thể Sao Đa Diện 7 Sắc Cầu Vồng `CW_rainbow_star_crystal` (`Emission = 0,56 <= 0,60`) tự xoay ngược chiều và vành bánh răng chân trời `CW_g_arm_horizon` (`88` răng).
   - Thay tường đá kín bằng 2 tầng lồng tháp bát giác Gothic đồng vàng xoay ngược chiều (`CW_tower_tier1_turret` `+1` vòng/idle, `CW_tower_tier2_turret` `-1` vòng/idle) xen kẽ 3 vành bánh răng hành tinh nhô lộ sáng ngoài cột (`CW_g_tower_t1_ring`, `CW_g_tower_t2_ring`, `CW_g_tower_crown_ring`), đội vòm giáp thép xám viền đồng `CW_tower_crown_cupola`, bên trong lộ rõ Trục Vít Phong Lôi xoắn đôi trung tâm `CW_tower_central_auger` + 4 trục vít đồng đỏ vệ tinh `CW_tower_worm_0..3` + 4 bánh răng đứng hoa thị & con lắc `CW_pendulum`.
3. **`Ruling CW-A5-03` (4 Trụ Đỡ Đảo Bay Dạng Mũi Khoan Trục Vít Xoắn Đôi Khổng Lồ Tự Xoay & 3 Đảo Phụ Nhún Lệch Pha `120°`):**
   - Đúc `2-manifold` kín 100% Trụ Trục Vít Mũi Khoan Đảo Chính `CW_main_island_auger` (`dài 20,45 m`, `Ø 6,08 m`, gắn 3 đốt bánh răng đồng, tự xoay `-2` vòng/idle xuyên qua 2 đai đồng tán đinh & xích 3D `CW_main_girdle_rings` xuống đỉnh chóp `z = -31,85 m`) cùng 3 Trụ Mũi Khoan Đảo Vệ Tinh `CW_sat_auger_{nw,ne,se}` (`±3` vòng/idle).
   - Đặt 3 Đảo Vệ Tinh trên 3 giàn nhún `CW_sat_rig_{nw,ne,se}` dao động điều hòa lệch pha `0° / 120° / 240°` (`amp_z = 0,28..0,32 m`, nối với 3 cầu giàn qua khớp trượt ống lồng piston đồng `CW_bridge_slide_joint_*` để `0` va chạm lưới), mỗi đảo mang 3 bánh răng lộ sáng + mỏm đá thép đen 5 khối + Cổ thụ Bonsai kim khí vàng champagne `2-manifold` tỏa tròn `360°` (`bonsai_360_xy_aspect = 0,84..0,90`).
4. **`Ruling CW-A5-04` (Khóa Thứ Tự Gán 2 Kênh Vật Liệu Trước `me.validate()`):**
   - Phát hiện ở Vòng 1 hàm `me.validate()` trong Blender 5.2 khi gọi trước `me.materials.append(...)` sẽ reset toàn bộ `material_index = 1` về `0`; sửa thứ tự gán slot vật liệu trước `bm.to_mesh(me)` giúp khôi phục trọn vẹn tương phản 2 tông đồng vàng – thép xám.
5. **`Ruling CW-A5-05` (Cầu Cảng 3 Nhịp Vòm Giáp Thép & Phi Thuyền Cánh Cơ Khí 3 Chân Vịt Xoay):**
   - Giữ chuẩn xác Cầu Cảng Tây Nam đúng `3` nhịp vòm cuốn (`CW_pier_viaduct_sw`, `2-manifold`, `blocked_mouths == []`, rút cao độ chân trụ về `Z_SW_LEG_BOT = -8,95 m` đúng tỷ lệ concept), kết hợp phôi phi thuyền `a5r_winged_airship.glb` trên giàn nhún/chao mũi `CW_airship_rig` gắn 3 chân vịt mũi khoan đồng 4 cánh tự xoay (`CW_airship_prop_{stern,port,stbd}`, `±4` vòng/idle).
6. **`Ruling CW-A5-06` (Thiết Kế Lại 7 Cụm Mây Bông 3D Thể Tích Đa Tầng Mờ Biên — `0` Dẹt, `0` Cục Tuyết Giả, Ôm Chân Cầu Cảng & Vách Đá Hợp Lý):**
   - Theo yêu cầu tinh chỉnh trực tiếp của anh (*"tạm ổn, có những đám mây thì em đừng thiết kế dẹt như vậy, thiết kế hợp lý và không bị giả dùm anh"*):
     + Loại bỏ hoàn toàn cả hai hướng lỗi: (a) tấm kim loại cắt lọng đứng dẹt `±0,12 m` (bị dẹt thành lưỡi dao ở góc `90°/270°`), và (b) khối `Metaball` đặc `OPAQUE` trắng đục (trông giả như cục tuyết / bọt cạo râu và có bậc thang lưới).
     + Xây dựng hệ **7 Cụm Mây Bông Cumulus 3D 6 Vòm Parabol Chồng Khít `2,2×` (`CW_scroll_cloud_0..6` kèm các node con `_p1.._p5` giúp Three.js WebGL2 tự động sort thứ tự Alpha `360°` không bị Draco đảo tam giác)** kết hợp ánh xạ vuông-sang-đĩa tròn Fernandez (`r <= 0,90`, cắt sạch góc vuông thừa, độ khum Parabol êm `<= 20°` nên không bị gân sứa `limb-brightening` cũng không bị hở sọc ngang `Venetian-blind` khi soi ngang tầm mắt `el = -7°`).
     + Tổng hợp Atlas `1024×1024` RGBA (`BLEND`, `hard_opaque_cloud_meshes = 0`, `outer_border_alpha_max = 0,0`) bằng **Trường độ cao mặt cầu hợp nhất 3D (`Analytic Sphere-Union Heightfield H1 & H2`) của 16 búi mây súp-lơ + nhiễu FBM 4 quãng tám + khe rãnh AO khí quyển giữa các búi bông**, tán xạ ánh nắng ấm từ sương lam dịu `(0,60; 0,66; 0,76)` ở bụng/rãnh mây lên trắng kem ấm `(1,00; 0,99; 0,95)` trên đỉnh mây.
     + Đặt hợp lý 100% theo khí tượng đảo bay: `CW_scroll_cloud_0` + `CW_scroll_cloud_1` tạo biển mây bông tiền cảnh dày sáng ôm kín 4 chân trụ Cầu Cảng Tây Nam (`pier_legs_enveloped = true`, không lộ chân cụt dưới mây) và lan liền vào sườn Tây Nam Đảo Chính; các cụm `2..6` tụ hơi ôm sát vách đá dưới của Đảo Chính và 3 Đảo Vệ Tinh (`all_cliff_or_pier_anchored = true`, `anchor_gap_m <= 1,25 m`, `gear_auger_overlaps == []`, `xy_aspect >= 0,85`, `z_aspect >= 0,28`).

## 2. Kết Quả Đóng Gói Chính Thức (`v2`), Kiểm Thử Tự Động & Nghiệm Thu `akunarch.exe`

- **Đóng gói chính thức qua `GpuJobQueue` (`job #1401`):** `E:\Akunarch\projects\sky-sanctum-spire\clockwork\sky-sanctum-spire_mechanism.glb` (**`366.422` tam giác Blender / `363,4k` tris trên sân khấu WebGL** `<= 900.000`, `7,99 MB` JPEG+Draco, **`39` bánh răng `2-manifold`**, **`75` node chuyển động mượt** trong clip `idle` `8,0 s @ 24 fps`, sai số khớp nối `0,000° / 0,000 mm`).
- **Bảo toàn Bản thật 100%:** Mọi job render nháp (`#1350..#1396`) đều truyền `slug = null`; `sky-sanctum-spire.glb` giữ nguyên SHA-256 `28e0a507719ed6f0...` cùng `glb_path` và `preview_render_path` trong `project.akun.json`.
- **Bộ kiểm thử tự động (`39/39` bài test xanh 100%):**
  - `test_sky_sanctum_spire_real.py`: **`6/6` OK**
  - `test_sky_sanctum_spire_mechanism.py`: **`6/6` OK**
  - `test_sky_sanctum_spire_mechanism_glb.py`: **`6/6` OK** (`19/19` khối đặc `open_edges = 0, non_manifold_edges = 0`, `39/39` bánh răng `open_edges = 0`, `gear_wall_overlaps == []`, `armillary_ring_overlaps == []`, `blocked_mouths == []`, `sw_viaduct_arch_spans == 3`, `hard_opaque_cloud_meshes == 0`, `outer_border_alpha_max == 0,0`, `pier_legs_enveloped == True`, `all_cliff_or_pier_anchored == True`, `gear_auger_overlaps == []`)
  - `test_mechanism.py`: **`21/21` OK**
- **Nghiệm thu trực tiếp trên sân khấu WebGL `akunarch.exe` (`variant: 'mechanism'`, giữ khóa `_qa4_stage.lock`, tắt `⊞ Thước`, đóng ngăn kéo `.glb`):**
  - Bộ ảnh 3 tầm nhìn chốt: `CMP_mech_final.png`, `OVL_mech_final.png`, `OVERHEAD_mech_final.png`, `CLOSEUP_mech_final_armillary_tower.png`, `CLOSEUP_mech_final_cliff_auger_satellites.png` & 4 bảng `ZOOM_mech_final_*.png`.
  - 4 góc xoay `QA4_mech_final_{0,90,180,270}.png` & `QA4_mech_final_sheet.png` (4 mã băm SHA-256 khác nhau: `5a6292af2328a329`, `ff947a10a7834ce3`, `1301529dda89386a`, `2d56c3b02d99a539`).
  - Bằng chứng chuyển động `MOTION_idle_proof.png` tại `t = 0,0 s`, `1,2 s`, `3,2 s` (3 mã băm SHA-256 khác nhau: `885916c2c675e6fd`, `528d924e27ddf98c`, `55e2044826aaa69b`; **`changed_px = 18.678`**, `max_delta = 251,00`).
- **Trạng thái:** Đã nạp sẵn bản `v2` mây bông 3D trên `akunarch.exe` chờ anh duyệt chốt & nhắn `OK` để dọn nháp `scratch\redo\a5_sky_archipelago\` (chưa chạy `KTX2` theo quy tắc).
