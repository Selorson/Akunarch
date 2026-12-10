# Nhật Ký Chạy Thực Thi — Bản Cơ Khí Chuyển Động E8-A Pháo Đài Khoa Học Khu 9 (`e8_post_apoc_america_khu9` / `singularity-grey-ash-buffer`)

- **Ngày:** `2026-12-08`
- **Agent:** `Antigravity`
- **Chế độ:** `/lam-lai-cong-trinh e8_post_apoc_america_khu9` — **Chế độ C (`horological_idle`)** theo `SKILL.md` & `KINH_NGHIEM.md` §18.
- **Ảnh tham chiếu gốc:** `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_e8_post_apoc_america_khu9_clockwork_hero.jpg` (`1024 × 1024`).

## 1. Tóm Tắt Kiến Trúc Cơ Khí & Kế Thừa Di Sản Bản Thật v4
1. **Khớp camera cơ khí độc lập (`camfit_mech.py`):** Giải trên `14` mốc hộp bệ thép (`Z_BOT = -2,20 m`), đạt **`Unweighted RMS = 5,14 px <= 6,0 px`** (`az = -47,84°, el = 23,31°, D = 180,09 m, lens = 61,34 mm`).
2. **Hộp bệ thép mở 4 khoang máy, Dàn bánh răng truyền động & Mũi khoan công binh `2-flute` (`0` giật nối vòng):**
   - Tấm địa hình thép phay – đồng thiếc `CW_armored_canyon_terrain` (`2-manifold`, dày `0,72 m`) bảo toàn trọn vẹn **Hẻm Vực Đứt Gãy Chữ Y** (`main_river_max_floor_z = 4,306 m`, `north_rift_max_floor_z = 6,380 m`, bắt buộc đi qua Cầu Treo Thép Đỏ Golden Gate & Cầu Giàn Thép Bắc), mở khoang rỗng xuống `-2,20 m` bên dưới `CW_chassis_body` phơi lộ **`20` đại bánh răng gầm bệ** (có đôi Bánh Đà Ống Chỉ Đồng góc mũi trước), **`8` mũi khoan công binh xoắn đôi `2-flute` (`CW_chassis_auger_L0..R1`)**, **`3` đường ống thủy lực đồng đỏ chữ U (`CW_copper_conduits`)**, con lắc đồng lớn `CW_pendulum` (`±6,5°`) và `4` bảng đồng trơn không chữ (`CW_blank_plaques`).
3. **Kế thừa 100% phòng tuyến quân sự v4 + Cơ khí hóa Thượng tầng Pháo Đài Khu 9:**
   - Bảo toàn phòng tuyến 2 tầng (`CW_blast_wall` + lô cốt liền tuyến `CW_pillbox_0` + `CW_pillbox_1..2` + đài tháp `CW_flak_watchtower` nâng `CW_zu23_flak_turret` vượt tường `+2,8 m`), lưới phòng không 3 tầng (`2 × SAM CW_sam_launcher_0..1`, Rada mảng pha `AN/MPQ-65` `CW_sam_radar_turret` xoay `360°`, `CW_aa_pantsir_turret` + `CW_pantsir_search_radar`, `CW_ciws_phalanx_turret` + bó 6 nòng `CW_ciws_gatling_barrels` xoay nhanh ngóc `+32°`) và `4` xe cơ giới bọc giáp tỷ lệ `1:35` (`blocked_firing_arcs == []`).
   - Thượng tầng Khu 9 bọc giáp thép tôi xanh 16 đại sống gân vát vai (`CW_armored_core`) tích hợp **Đại Vành Bánh Răng Hành Tinh `136T` (`CW_g_core_planetary_ring`)**, **Tuabin Năng Lượng Lõi `16` cánh đồng (`CW_core_power_turbine`)** + `2` Tuabin Quạt Hút Nóc (`CW_core_vent_turbine_0..1`), **Chảo Rada Parabol Đồng `Ø 14,0 m` (`CW_radar_azimuth_yoke` + vành bánh răng lòng chảo `CW_radar_inner_gear_ring`)** kèm đôi tháp kim thu phát `62,2 m`, `2` Đại Tua-bin Điện Gió cánh giàn xương cá đồng, Đoàn Tàu Hơi Nước Bọc Giáp 3 Toa khảm đai đồng giữa cầu cạn, và Tháp Chọc Trời Khung Cơ Khí mở khoang lộ `3` bánh răng + trục mũi khoan lõi `CW_spire_core_auger`.
   - Tổng cộng **`72` node chuyển động** (`47` bánh răng + `9` mũi khoan + `9` rô-to `360°` + `9` tháp pháo/chảo rada quét + `1` con lắc — trong đó 3 bánh răng đi kèm trục tổ hợp) vận hành mượt trong clip `idle = 8,0 s @ 24 fps` với **`seam_error = 0,000° / 0,000 mm`**.

## 2. Số Đo Đóng Gói, Bảo Toàn Bản Thật & Bằng Chứng Nghiệm Thu
- **File chính thức (`job #1636`):** `E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer_mechanism.glb` (`3,87 MB` JPEG+Draco, `401.578` unique / `456.080` instanced tris `<= 900k`, `73` cụm, `SHA-256 = f76d5e99672abd7078dd1459d16bf111119bf89a2f52f8d7aa5323fb09b3af69`).
- **Bảo toàn Bản thật v4 (`100%`):** Toàn bộ job render phụ (`#1599–#1602`, `#1616–#1619`, `#1628–#1631`) khóa `slug = null`; `singularity-grey-ash-buffer.glb` giữ nguyên `SHA-256 = f92426748a80bc8e01b302a01861b8d31c75cd42ec726599e3131ebd59ab76a8`.
- **Bộ test tự động:** Bản thật `8/8 OK` + Cơ khí E8-A `13/13 OK` + Lõi cơ khí `24/24 OK` = **`45/45` xanh `100%`**.
- **Nghiệm thu `akunarch.exe`:**
  - `QA4_mech_final_{0,90,180,270}.png`: `2c8e6158726f192d`, `3e99e12e8c6ed4d6`, `0eb87d2218d45927`, `95e6702327d1831b` (đã tắt `⊞ Thước`, đóng ngăn kéo `.glb`).
  - `MOTION_idle_proof.png` (`t = 0,0 / 1,3 / 3,3 s`): **`changed_px = 10.560`**, **`max_delta = 243,00`**.
- **Trạng thái bàn giao:** Giữ nguyên thư mục nháp `E:\Akunarch\scratch\redo\e8_post_apoc_america_khu9\` và ảnh `v1/v2` chờ anh xem duyệt & nhắn `OK`; chưa chạy `KTX2`, chưa đẩy Selorson, chưa `git commit`.
