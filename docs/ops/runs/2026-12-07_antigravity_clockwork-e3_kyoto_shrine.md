# Nhật ký chạy phiên — Hoàn thiện Bản Siêu Cơ Khí Karakuri Chuyển Động E3 Đền Thần Đạo Ngoại Ô Kyoto (`singularity-kyoto-sanctuary`, Bản `v13` Trúc Mũi Khoan Vít Xoắn + Bảo Tháp 5 Tầng Bánh Răng Hành Tinh Xoay + Mái Giáp Thép–Đồng)

- **Ngày:** `2026-12-07`
- **Agent:** `Antigravity`
- **Chế độ:** `/lam-lai-cong-trinh e3_kyoto_shrine` — **Chế độ C nâng cấp Karakuri Siêu Cơ Khí** (Gỡ sạch cành phụ rời phía sau Cây Phong Đỏ; nâng cấp toàn diện Rặng Trúc 7 Mũi Khoan Vít Xoắn Xoay, Bảo Tháp 5 Tầng Bánh Răng Hành Tinh Xoay Ngược Chiều + Đỉnh Mũi Khoan Thiên Văn `Sorin`, Hệ Mái Giáp Kim Loại Thép Xanh – Đồng Đỏ Gắn Hộp Số Sống Nóc & Mũi Khoan Đại `Onigawara`; bảo toàn nguyên vẹn 100% Bản thật `singularity-kyoto-sanctuary.glb` và `singularity-kyoto-sanctuary_preview_1080p.png`).

## 1. Các Quyết Định Kỹ Thuật (`Rulings`)

1. **`Ruling CW-E3-01` & `CW-E3-08` (Hệ truyền động `horological_idle` `51` cụm chuyển động `8,0 s @ 24 fps` = `192` khung, `0,000° / 0,000 mm` giật khớp nối đầu–cuối):**
   - Nâng tổng số bánh răng đồng vàng `2-manifold` lên **`33` bánh răng** chia khắp 5 vùng (`left_bay`, `haiden`, `right_bay`, `pagoda`, `roof_mech`), kết hợp **`7` cây trúc mũi khoan vít xoắn** (`CW_bamboo_auger_0..6`, `±2..±3` vòng/idle), **`5` tầng tháp giáp thép–đồng + mái đao mũi khoan** (`CW_pagoda_turret_0..4`, `±1` vòng/idle xoay ngược chiều với `5` vành bánh răng hành tinh `CW_g_pagoda_tier_0..4` `±2..+3` vòng/idle), **mũi khoan thiên văn đỉnh tháp `CW_pagoda_sorin_auger`** (`+4` vòng/idle), con lắc đồng hồ (`±8,5°`), 3 dải sóng đồng vàng và thuyền cơ khí gắn chân vịt mũi khoan sau lái.
2. **`Ruling CW-E3-07` (Thềm Mở Rộng `29,40 × 32,20 m` & Cây Phong Đỏ Điêu Khắc `Hunyuan3D` PBR `2K` + Tán `Momiji` `2K` Tròn `360°`, Gỡ Bỏ 100% Cành Phụ Rời):**
   - Gỡ bỏ hoàn toàn `KY_maple_aux_boughs` để khử dứt điểm các đoạn cành phụ rời phía sau thân chữ S `Moyogi`, giữ nguyên vẹn 100% bộ xương điêu khắc liền khối `cw_e3_maple_trunk_textured.glb` đặt thư thái trên thềm mở rộng `(6,55; 10,65 m)` (`0` rễ thò ra sông đồng) cùng 23 cụm mây lá `Momiji` `2K` tỏa tròn `360°`.
3. **`Ruling CW-E3-09` (Kiến Trúc Thượng Tầng Karakuri Kim Khí — `_kyoto_clockwork_superstructures.py`):**
   - **Rặng trúc mũi khoan vít xoắn (`CW_bamboo_auger_0..6` + `KY_bamboo_grove_left`):** Mỗi thân trúc là một mũi khoan xoắn đôi 2 rãnh (`2-manifold` kín 100%) thuôn nhọn sắc bén ở ngọn, gắn 4 đốt vành bánh răng đồng–thép quay liên tục trong ổ bạc lục giác bánh răng côn, bao quanh bởi các vòng ổ bi ngoài mang lá kim loại đồng–lục bảo vát cạnh.
   - **Bảo tháp 5 tầng bánh răng hành tinh (`KY_pagoda`):** Trục vít xoắn đôi trung tâm `shinbashira` xuyên suốt 5 tầng; mỗi tầng gồm buồng giáp thép–đồng sáng ấm, ban công bánh răng, mái kim loại gắn 4 mũi khoan góc đao xoay ngược chiều nhau, xen kẽ 5 vành bánh răng hành tinh đồng vàng đường kính `3,20..4,96 m` nhô hẳn ra ngoài chân ban công.
   - **Hệ mái giáp thép xanh – đồng đỏ (`Haiden`, `Belfry`, `Chozuya`, `Boat`):** Nâng cấp ngói sang giáp thép xanh chải xước (`metallic = 0,76`) viền đồng đỏ (`metallic = 0,80`); lắp hộp số 3 bánh răng trên sống nóc Bái điện + 2 tháp mũi khoan đứng + 2 mũi khoan đại `Onigawara` `2,20 m` + 4 mũi khoan góc đao + 4 ống thủy lực đồng đỏ dọc sống hông + 3 bánh răng hoa thị lớn ngay chính diện đầu hồi `Irimoya`, `Chidori` và vòm `Karahafu`; Lầu chuông gắn bánh răng vương miện dưới mái & mũi khoan đỉnh `1,65 m`; Thủy đình Chozuya gắn bánh xe tuabin đồng dẫn ống đồng vào bồn.

## 2. Kết Quả Đóng Gói, Kiểm Thử Tự Động & Nghiệm Thu `akunarch.exe`

- **Đóng gói chính thức qua `GpuJobQueue` (`job #1267` + `#1268`):** `E:\Akunarch\projects\singularity-kyoto-sanctuary\clockwork\singularity-kyoto-sanctuary_mechanism.glb` (**`637.842` tam giác** `<= 900.000`, `15,90 MB` JPEG+Draco, `33` bánh răng `2-manifold`, `51` node chuyển động mượt trong clip `idle`).
- **Bảo toàn Bản thật 100%:** `clockwork.glb_path` (`singularity-kyoto-sanctuary.glb`) và `preview_render_path` (`singularity-kyoto-sanctuary_preview_1080p.png`) giữ nguyên tuyệt đối trong `project.akun.json`.
- **Bộ kiểm thử tự động (`54/54` xanh 100%):**
  - `test_singularity_kyoto_sanctuary_real.py`: **`15/15` OK**
  - `test_jp_roof_kit.py`: **`6/6` OK**
  - `test_singularity_kyoto_sanctuary_mechanism.py`: **`6/6` OK**
  - `test_singularity_kyoto_sanctuary_mechanism_glb.py`: **`6/6` OK** (`10/10` khối đặc `open_edges = 0`, `33/33` bánh răng `open_edges = 0`, `7/7` trúc mũi khoan + `5/5` tầng tháp + chóp `Sorin` quay khít `<= 0,05°`, `KY_maple_aux_boughs` đã loại bỏ, `gear_wall_overlaps == []`, `maple_360_gap_sectors == []`)
  - `test_mechanism.py`: **`21/21` OK**
- **Nghiệm thu trực tiếp trên sân khấu `akunarch.exe` (`variant: 'mechanism'`, tắt `⊞ Thước`, đóng ngăn kéo `.glb`):**
  - Ảnh cận cảnh cơ khí mới: `CLOSEUP_mech_final_bamboo_roof.png`, `CLOSEUP_mech_final_pagoda_maple.png`, `CMP_mech_final.png`, `OVERHEAD_mech_final.png`.
  - 4 góc xoay `QA4_mech_final_{0,90,180,270}.png` & `QA4_mech_final_sheet.png` (4 mã băm SHA-256 khác nhau: `7b45fab36c9c88c1`, `cad07960683f1aa3`, `cf5d21296f16179c`, `5db0ede40931211d`).
  - Bằng chứng chuyển động `MOTION_idle_proof.png` tại `t = 0,0 s`, `1,0 s`, `3,0 s` (3 mã băm SHA-256 khác nhau: `c74bd80e3d964294`, `5ce2275292126708`, `97adc0b06cc81e2e`; **`changed_px = 20.858`**, `max_delta = 221,33` — sáng rực chuyển động trên cả Bảo tháp 5 tầng, Rặng trúc mũi khoan, Hộp bánh răng nóc mái, 3 khoang bánh răng bệ thép và Dòng sông sóng đồng).
- **Trạng thái:** ✅ **Anh đã duyệt chốt ("cực hài lòng")!** Đã cập nhật nguyên tắc cơ khí hóa thượng tầng linh hoạt, soi kép `360° OVERHEAD + CLOSEUP` & khóa bảo vệ Bản thật (`slug = null`) vào cả 2 bản `SKILL.md` (`SHA256 = 9D6E64B8...`) cùng `KINH_NGHIEM.md §18`; đã dọn sạch **`238` tệp nháp & ảnh trung gian (`856,07 MB`)**, hậu kiểm `54/54` test xanh 100% (chưa chạy `KTX2` theo quy tắc).
