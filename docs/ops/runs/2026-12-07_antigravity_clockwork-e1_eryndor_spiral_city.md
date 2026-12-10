# Nhật Ký Chạy Dựng & Tinh Chỉnh Bản Cơ Khí Chế Độ C (`horological_idle` `v4/final`) — E1-B Đại Đô Thị Xoáy Ốc Eryndor Toàn Cảnh (`eryndor-spiral-city`)

- **Ngày thực hiện:** `2026-12-07`
- **Agent:** `Antigravity`
- **Lệnh thực thi:** `/lam-lai-cong-trinh e1_eryndor_spiral_city` (Chế độ C — `horological_idle`, hoàn tất 4 tinh chỉnh trực tiếp của tác giả trên nền `v3`: bỏ nhà tường thành vòng ngoài đồng bộ `14` công trình như Bản thật, chuyển đường lên đỉnh tháp thành **Thang Cuốn Cơ Khí Xoắn Ốc Đưa Lên**, giảm tốc độ quay con hào chậm `6×` cho thong thả và gỡ bỏ bánh răng ngay mặt đồng hồ)

## 1. Bảo Toàn Tuyệt Đối Bản Thật (`100%` Byte-Identical)
- Toàn bộ job render kiểm định qua `GpuJobQueue` (`#1446..#1492`) đều truyền `slug = null`.
- Đối chiếu mã băm `SHA-256` trước và sau khi đóng gói chính thức `job #1494`:
  - `clockwork/eryndor-spiral-city.glb`: `9ad4795649856d0db7e3843f4052458fd9dc32d295bb8a53b8b87c1c08883b45` (`26.950.232 bytes` — nguyên vẹn `100%`).
  - `clockwork/eryndor-spiral-city_preview_1080p.png`: `a1e66a086ea2a3401ad015fae90d09b4ce388762cf2067d69d8e2a5592f7aab2` (`1.443.904 bytes` — nguyên vẹn `100%`).
  - `clockwork/eryndor-spiral-city.camera.json`: `4973d29809ed20a6e9c5b34abf370b89309f8554702b8b63639c348a53f9134f` (`434 bytes` — nguyên vẹn `100%`).

## 2. Hoàn Tất 4 Tinh Chỉnh Trọng Tâm Của Tác Giả (`Rulings C8–C11`)
1. **Bỏ toàn bộ nhà trên tường thành vòng ngoài đồng bộ `14` công trình như Bản thật (`Ruling C8`):** Xóa `8` nhà `id = 14..21` (`r = 29,15 m`) đè trên vành tường thành 36 vòm mù, giữ đúng **`14` ngôi nhà phố cổ cơ khí hóa bên trong hào (`CW_mech_house_0..13`, `r < 24,0 m`)** và đặt `4` Cầu Vòm Giàn Đồng ở đúng `4` trục tứ phương (`-45°, +45°, +135°, -135°`), phơi lộ trọn vành tường vòm mù & hào sóng tròn `360°` như Bản thật.
2. **Thang Cuốn Cơ Khí Xoắn Ốc Đưa Lên Đỉnh Tháp (`Ruling C10`):** Đúc máng thang cuốn chữ U hai thành má đồng vàng + `2` Tấm Lược Đồng (`CW_spiral_rack_road` `2-manifold`, `0` cạnh hở) dẫn hướng **`192` bậc thang cuốn phẳng ngang (`CW_spiral_esc_step_0..191`, `pitch = 0°`, dài `0,78 m × rộng 1,62 m`, nẹp mũi đồng vàng & `7` rãnh lược chống trượt)** nối đuôi khít mạch leo xoắn ốc `1,60` vòng (`136,5 m`) từ chân núi lên thẳng Sân Đỉnh Tháp và hồi ngầm `100%` trong lõi đặc núi thép (`seam = 0,000 mm / 0,000°`, `0` chớp nháy).
3. **Giảm tốc độ quay con hào chậm `6×` cho thong thả (`Ruling C11`):** Nâng chu kỳ `idle` lên **`48,0 s @ 24 fps`** (`export_frame_step = 2`, `577` mẫu thời gian đều) và giữ 3 vành Hào Sóng Đồng – Bạc Sâm-panh `CW_canal_wave_ring_0..2` ở `±1` vòng/`48,0 s` (`7,5°/s <= 10,0°/s`), trôi êm ái thong thả.
4. **Bỏ bánh răng ngay mặt đồng hồ (`Ruling C9`):** Xóa triệt để `g_tower_belfry_ring` (`z = 40,48 m`) để mặt Đồng Hồ Thiên Văn Đông Nam `+X` giữ nguyên bản thiết kế gốc P0, bổ sung `g_summit_carrier_N` bên dưới sàn Sân Đỉnh.

## 3. Đóng Gói Chính Thức (`Job #1494`) & Kiểm Thử Tự Động (`46/46` Xanh `100%`)
- **File chính thức:** [`E:\Akunarch\projects\eryndor-spiral-city\clockwork\eryndor-spiral-city_mechanism.glb`](file:///E:/Akunarch/projects/eryndor-spiral-city/clockwork/eryndor-spiral-city_mechanism.glb) (`12,35 MB`, `JPEG + Draco`, `sha256 = 5dce7a068dbbd422`, **`675,8k` instanced tris `<= 900.000`**, `270` cụm, `50` bánh răng `2-manifold`, `14` nhà phố cơ khí, `192` bậc thang cuốn xoắn ốc, `273` node chuyển động mượt trong clip `idle` `48,0 s` với độ lệch nối chu kỳ `0,000° / 0,000 mm`, `gear_wall_overlaps == []`, `out_of_tray == []`).
- **Bộ bài test:** `test_eryndor_spiral_city_real.py` (`6/6`), `test_eryndor_spiral_city_mechanism.py` (`6/6`), `test_eryndor_spiral_city_mechanism_glb.py` (`8/8`), `test_mechanism.py` (`21/21`), `test_gear_math.py` (`5/5`).
- **Nghiệm thu trực tiếp trên `akunarch.exe` (`variant: 'mechanism'`):**
  - [`QA4_mech_final_sheet.png`](file:///E:/Akunarch/docs/redo/e1_eryndor_spiral_city/screenshots/QA4_mech_final_sheet.png): `4` mã băm `SHA-256` độc lập (`f50c093954271677`, `38b8d535e078020d`, `90fb767f8aa06985`, `522431240adb3fb6`).
  - [`MOTION_idle_proof.png`](file:///E:/Akunarch/docs/redo/e1_eryndor_spiral_city/screenshots/MOTION_idle_proof.png): `3` mốc `t = 0,0 s / 4,2 s / 11,8 s` độc lập (`30915cc36e84d372`, `3630be33226ec257`, `7bad87a55202d1e7`), **`changed_px = 12.900` (`>= 1.500`)**, `max_delta = 232,00`.
