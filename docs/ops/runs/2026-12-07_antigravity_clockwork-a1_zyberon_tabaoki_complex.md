# Báo Cáo Đợt Chạy: A1 Đại Đền Ngũ Giác Zyberon & Đỉnh Tabaoki — BẢN CƠ KHÍ `v3` (`horological_idle`, Trụ Thành Bánh Răng Xoay & Thang Cuốn Cơ Khí)

- **Ngày thực hiện:** `2026-12-07`
- **Tác nhân:** `Antigravity`
- **Dự án:** `temple-of-zyberon` (`a1_zyberon_tabaoki_complex`)
- **Lệnh kích hoạt:** `/lam-lai-cong-trinh a1_zyberon_tabaoki_complex` (Chế độ C — Nâng cấp theo góp ý của anh: **toàn bộ trụ tháp/cột thành dạng bánh răng xoay đa tầng** & **4 cầu thang trục chính dạng băng thang cuốn cơ khí chạy lên liên tục**)
- **Ảnh tham chiếu gốc:** `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_a1_zyberon_tabaoki_complex_clockwork_hero.jpg` (`1376 × 768`)

---

## 1. Kết Quả Đóng Gói Chính Thức & Bảo Toàn Bản Thật 100%

- **File `.glb` cơ khí chính thức (`GpuJobQueue job #1392`):**
  - Đường dẫn: `E:\Akunarch\projects\temple-of-zyberon\clockwork\temple-of-zyberon_mechanism.glb`
  - Dung lượng: **`11,64 MB`** (`JPEG/AUTO + Draco`, **không chạy KTX2** đúng quy tắc giữa đợt)
  - Mã băm `SHA-256`: `c0639dc0b2ea777d...`
  - Số liệu lưới: **`601.607` tam giác duy nhất / `839.256` tam giác WebGL instanced** (`<= 900.000`, hiển thị `▲ 839.3k tris · 145 cụm` trên `akunarch.exe`, **`144` node chuyển động mượt**), `VRAM peak = 1.793 MB` (khi đóng gói) / `~3.874 MB` (khi render Cycles).
- **Kiểm chứng bất biến Bản thật (`0` byte thay đổi):**
  - `temple-of-zyberon.glb`: `16.209.380 bytes` · `SHA-256 = b6396dc4662dabf9506cfb4c0159a80b55c116d68692402f7125e7124c2b67e7` (trước == sau)
  - `temple-of-zyberon.camera.json`: `501 bytes` · `SHA-256 = 49d88ce3d5a5253ab4bf44bf8257cfacde4d8e4c0bfe6fe6deef47ac9483cd38` (trước == sau)
  - `temple-of-zyberon_preview_1080p.png`: `1.186.094 bytes` · `SHA-256 = 33cb7003c080da3df4fd3cceb6a0479c2b6be24d721eb71b6adec4bfe80a5d8c` (trước == sau)
  - `project.akun.json`: `clockwork.glb_path` và `clockwork.preview_render_path` giữ nguyên 100%; `clockwork.mechanism_glb_path` trỏ chuẩn vào `temple-of-zyberon_mechanism.glb`.

---

## 2. Hai Hạng Mục Nâng Cấp Theo Góp Ý Của Anh (`v3`)

1. **Hệ Trụ Thành Bánh Răng Xoay Đa Tầng (`CW-A1-07`):**
   - **5 Đại Trụ Tháp Góc & Hậu Chẩm (`Tower_FL`, `Tower_FB`, `Tower_FR`, `Tower_BL`, `Tower_REAR`):** Thay hoàn toàn thân tháp đá tĩnh bằng **5 Cột Trống Bánh Răng Xoay Đa Tầng `2-manifold` (`CW_bastion_drum_0..4`)** có 4 tầng răng thép xanh – đồng đỏ ăn khớp xen kẽ lồng đồng trục với **`15` Vành Bánh Răng Hành Tinh Đồng Vàng (`CW_g_bastion_*_{low,mid,}` & `CW_g_rear_keep_{low,mid,crown}`, `R_out = 1,73..2,11 m`)** xoay ngược chiều nhau từ chân lên đỉnh, trên đỉnh 4 tháp góc gắn chóp kim trục vít xoắn đôi đồng vàng, trên đỉnh Tháp Hậu Chẩm giữ đài lửa thiêng qua khung vòm đồng sau lưng.
   - **2 Trụ Cổng Thành Tiền Sân (`CW_gate_gear_pillar_L`, `CW_gate_gear_pillar_R`):** Chuyển thành 2 trụ bánh răng xoay 5 tầng kèm chóp trục vít xoắn kẹp hai bên cổng chính.
   - **8 Cột Trụ Đỡ Hành Lang `T2` & `T3` (`CW_citadel_gear_col_0..7`):** Chuyển toàn bộ 8 cột đỡ trần hốc hành tinh thành 8 cột bánh răng xoay 3 đốt đồng–thép (`gear_wall_overlaps == []`).
2. **4 Tuyến Cầu Thang Trục Chính Dạng Băng Thang Cuốn Cơ Khí Chạy Lên Liên Tục (`CW-A1-08`):**
   - Toàn bộ 4 cầu thang nghi lễ trung tâm (`outer -> c1 -> c2 -> c3`) chuyển thành **4 Hệ Thang Cuốn Cơ Khí Băng Chuyền Khép Kín (`4 × 14 = 56` bậc `CW_esc_<sk>_step_0..13` `2-manifold`)** có nẹp mũi đồng vàng, dải viền an toàn hai mép, 9 gân rãnh lược chống trượt và chỉ cổ tự hổ phách phát sáng.
   - Các bậc thang trồi lên liên tục từ dưới **Tấm Lược Đồng Thau (`Comb-Plate`)** đầu dưới, trượt đều đặn lên đỉnh chui êm dưới Tấm Lược đầu trên rồi hồi về bên trong lòng hộp dầm bụng thép kín dưới gầm thang (`seam_mm = 0,000 mm`, `0` giật ở điểm nối `8,0 s`), kèm **`8` Bánh Răng Kéo Hông Thang Cuốn (`CW_g_esc_{outer,c1,c2,c3}_{L,R}`)** quay đồng chiều kéo băng thang đi lên.

---

## 3. Tổng Hợp Kiểm Thử (`48/48` Xanh 100%) & Mã Băm Nghiệm Thu Sân Khấu

- `test_temple_of_zyberon_real.py`: **`10/10` OK**
- `test_temple_of_zyberon_mechanism.py`: **`7/7` OK**
- `test_temple_of_zyberon_top_train.py`: **`3/3` OK**
- `test_temple_of_zyberon_mechanism_glb.py`: **`7/7` OK** (`59` bánh răng `2-manifold`, `25` trục vít / trống trụ bánh răng `2-manifold`, `56` bậc thang cuốn `2-manifold`, `7/7` khối đặc `2-manifold`, `gear_wall_overlaps == []`, `arch_overlaps` toàn bộ `0`)
- `test_mechanism.py`: **`21/21` OK**
- **`QA4_mech_final_{0,90,180,270}.png` trên `akunarch.exe` (tắt `⊞ Thước`, đóng ngăn kéo `.glb`):**
  - `0°`: `d13729ecc966fc1a` (`597.166 bytes`)
  - `90°`: `779d223cfd2ae39c` (`589.112 bytes`)
  - `180°`: `b0e429082606e72d` (`553.973 bytes`)
  - `270°`: `7be53f27531ebb7d` (`564.728 bytes`)
- **`MOTION_idle_proof.png` (`window.__akunarchStage.seek(t)`):**
  - `t = 0,0 s`: `c8d7cc39ad675354`
  - `t = 1,0 s`: `79d1fa76f3840c45`
  - `t = 3,0 s`: `f7a74c10f2c6ca19`
  - Biến thiên điểm ảnh thực trên sân khấu: **`changed_px = 10.383`** (`>= 1.500`), `max_delta = 179,00`.

---

## 4. Trạng Thái Bàn Giao

- Chưa chạy `KTX2` (`optimize_glb_runtime`), chưa đẩy sang `Selorson`, chưa `git commit`.
- Giữ nguyên thư mục nháp `E:\Akunarch\scratch\redo\a1_zyberon_tabaoki_complex\` chờ anh xem duyệt trên `akunarch.exe` và nhắn `OK` mới dọn sạch.
