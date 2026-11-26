# Ledger — Đợt `p_all` (16 Đại Công Trình)

> "Trí nhớ" của đợt. Mỗi dòng: ngày, agent, việc, kết quả. Quyết định lệch kế hoạch ghi dạng `Ruling: <quyết định> — <lý do> — <cái giá nếu sai>`. Mới nhất ở dưới.

## Bước 1 — Nghiên cứu & Thiết kế đặc tả (Claude, 2026-11-15) — ✅ XONG

| Việc | Kết quả |
|---|---|
| Đọc `KINH_NGHIEM.md`, `QUY_TRINH_BAN_CO_KHI.md`, `README_DA_CHOT_3D.md`, `KICH_BAN_SWARM_16_CONG_TRINH.md`, mẫu P0 | Xong |
| Đọc 32 ảnh concept khoá (16 cặp, trừ E1-A) | Xong, đếm bộ phận + đo m/px từng công trình |
| Tra canon Co-Writer (RO, `cowriter_search`) | 14/16 có thực thể; **Thiên Không (A5) và Khu 9 (E8-A/B/C) chưa có** → bám concept |
| Khảo sát mã: `mechanism.py` (nguồn duy nhất = con lắc; phần tử `lead_screws/hinges/racks/cam_drums/outputs`), `SLUG_TO_SCRIPT`, `assemble_mechanism_glb.py` (`<s>_mechanism_parts`) | Ghi vào khuôn chung |
| Tạo 13 project Akunarch (`kind: clockwork`) | id 1922–1934 (xem bảng dưới) |
| Hồ sơ | `implementation_plan.md`, `wave1..4_design.md`, `ledger.md` |
| GPU / KTX2 / Selorson | **Không chạy** |

**Project:**

| Mã | Slug | id | Canon gắn |
|---|---|---|---|
| A1 | `temple-of-zyberon` | 4 (có sẵn) | #301 |
| A2 | `eldarin-sanctuary-village` | 1922 | #190 Akunalia |
| A3 | `behadona-nilanda` | 1923 | #429 |
| A4 | `crescent-ward-altar` | 1924 | #431 |
| A5 | `sky-sanctum-spire` | 1925 | #596 (`place:quan-dao-bay-thien-khong`) |
| E1-B | `eryndor-spiral-city` | 1926 | #13 |
| E2 | `singularity-nam-bo-forest` | 1927 | #18 An Nam |
| E3 | `singularity-kyoto-sanctuary` | 1928 | #20 |
| E4-A | `singularity-ganges-kalyan` | 1929 | #408 |
| E4-B | `singularity-mount-meru` | 1930 | #332 |
| E5 | `singularity-samos-olympus` | 2 (có sẵn) | #67 |
| E6 | `singularity-dun-scaith` | 1931 | #357 |
| E7 | `singularity-stonehenge-avalon` | 3 (có sẵn) | #32 |
| E8-A | `singularity-grey-ash-buffer` | 1932 | #597 (`place:phao-dai-khoa-hoc-khu-9`) |
| E8-B | `khu9-underground-lab` | 1933 | #597 (`place:phao-dai-khoa-hoc-khu-9`) |
| E8-C | `khu9-futuristic-laser-lab` | 1934 | #597 (`place:phao-dai-khoa-hoc-khu-9`) |

**Ruling Bước 1 (áp toàn đợt):**
- Ruling: Mọi bản cơ khí dùng khối tim `H` chuẩn P0 (con lắc → g_esc 20T → g_e2 40T → g_t1 20T → g_t1b 16T ly hợp 0–48) — động cơ chỉ có một loại nguồn và idle P0 đã chứng minh liền — cái giá nếu sai: đổi `H` ở từng JSON.
- Ruling: Bánh xe nước, guồng, tua-bin gió là **đầu ra**, không phải nguồn — `mechanism.py` không có nguồn nước/gió — nhìn vẫn hợp lý vì quay cùng pha.
- Ruling: Chuyển động qua lại (sóng, thuyền nhún, mái chèo, tay đòn vẽ) dùng `motions by: "pendulum"` — `cam.lift` là răng cưa, chỉ hợp búa — liền idle tự nhiên.
- Ruling: `SLUG_TO_SCRIPT` trong `bake_canonical_monument.py` chỉ `gpu-qa` sửa — 16 builder cùng ghi một file sẽ đè nhau — chậm vài phút mỗi lần đăng ký.
- Ruling: Tỷ lệ m/px là số khởi điểm (đo ở giữa độ sâu ảnh, chiều đứng ÷0,87); chỉnh ở vòng `CMP` theo bbox `.glb` — concept là phối cảnh, không trực giao — sai số ±15 %.
- Ruling: A1 viết lại script mới trong `E:\Akunarch\bin\scripts\monuments\`, không dùng script lưu trữ `Tools-3D` — concept đã khoá khác bản cũ — gpu-qa đổi dòng `SLUG_TO_SCRIPT`.
- Ruling: E5 và E7 viết lại theo concept khoá, giữ script cũ làm lớp lắp/tham khảo — cái giá: các mảnh nặn cũ không hợp đưa vào `_archive`.
- Ruling: Chữ 王 (A1), chữ biển hầm (E8-A), chữ bảng đồng (A2): **không thêm** — concept không thấy/không đọc được — anh muốn thì bổ sung sau.

**Quyết định Tác giả đã chốt cho 3 câu hỏi Bước 1 (2026-11-15 — Khoá cứng cho Bước 2 & Bước 3):**
1. **A1 (`temple-of-zyberon`):** **KHÔNG khắc chữ 王 (Vương)** lên cổng/bậc chính (bám 100% concept đã khoá).
2. **E6 (`singularity-dun-scaith`):** **BẮT BUỘC GIỮ ngọn giáo đỏ (`Gáe Bulg`) và dải/xoáy xanh tím ở chính giữa sân lễ đài** (Tác giả chủ đích đặt vào để phục vụ quay phim bối cảnh; không bị coi là vi phạm L4). Đồng thời 2 hốc bánh răng bên sườn trái & phải của E6 phải có **cánh cửa chớp thép mở sang hai bên + vòng cổ ngữ xanh tím** đúng theo bản chốt `v10`.
3. **Canon Khu 9 (`E8-A/B/C`) & Thiên Không (`A5`):** Đã thêm chính thức vào `co_writer.db` (`#596 Quần Đảo Bay Thiên Không` và `#597 Pháo Đài Khoa Học Khu 9`) và gắn đầy đủ `cowriter_entity_id` cho toàn bộ 16/16 project trong `akunarch.db` & `project.akun.json`.

---

## Bước 2 — Thi công (Antigravity swarm)

<!-- gpu-qa ghi từ đây: <ngày> · <agent> · <slug> · <ô checkbox> · <số liệu> · <đường dẫn> -->

**Ruling Bước 2 (`gpu-qa`, 2026-11-16):**
- Ruling: Ghi đè `94.target_resolution = 1024` (chuẩn mặc định của node `Trellis2UpsampleStage` thay vì `1536` lưu cũ trong file workflow) khi chạy `TRELLIS.2` trên `RTX 4080 16GB` — ở `1536` các mẫu tán cây nhiều hốc (`a2_canopy_cluster`, `a1_gold_autumn_tree`) chạm trần `16.019 MB` VRAM, tràn sang RAM hệ thống làm tốc độ tụt xuống `59,4 s/it` (~18 phút/chi tiết); hạ về `1024` giữ đỉnh VRAM ở `8,5–12,7 GB`, thời gian đúc ổn định `45–180 giây/chi tiết` với chất lượng PBR 2K sạch nguyên — cái giá nếu sai: nghẽn hàng đợi 52 chi tiết hơn 12 tiếng.
- Ruling: Chuyển 3 bản lưu cũ `clockwork\_master\<slug>.glb` (từ đợt thử nghiệm 11–12/11/2026 của `temple-of-zyberon`, `singularity-samos-olympus`, `singularity-stonehenge-avalon`) sang `E:\Akunarch\_archive\p_all\legacy_masters\` — hàm `blender_source_glb()` trong `gpu_queue.rs` ưu tiên đọc `_master\<slug>.glb` trước `<slug>.glb`, khiến `render_preview_card` chụp nhầm mô hình cũ thay vì mô hình 1:1 vừa dựng — cái giá nếu sai: ảnh `CMP_real_*` của A1/E5/E7 hiển thị nhầm bản lưu trữ cũ (không động tới `_master` của P0 `eryndor-clocktower-concept`).
- Ruling: Chuẩn hoá `sys.argv` tạm thời về `[..., "--", str(out_glb)]` quanh lệnh `exec()` trong `bake_canonical_monument.py` (song song với `AKUNARCH_OUT_GLB` trong `exec_globals`) — một số script lắp mới (`assemble_singularity_ganges_kalyan.py`, `assemble_singularity_stonehenge_avalon.py`) đọc trực tiếp `sys.argv[sys.argv.index("--") + 1]` thay vì `mb.resolve_out_glb()`, khiến khi gọi qua `bake_canonical_monument.py -- <slug> <out_glb>` sẽ nhận nhầm `<slug>` làm đường dẫn xuất — cái giá nếu sai: job `assemble_glb` báo lỗi thiếu file `.glb` đầu ra.

### Nghiệm thu từng công trình (4/4 `[x]`)

- **2026-11-16 · `gpu-qa` + `builder-3` · A3 `behadona-nilanda` (`id: 1923`) — ✅ 4/4 `[x]` XONG 100%:**
  - **Số liệu:** Bản Thật `464.431` tam giác (`<= 600k`, dựng `94,4 s`, `7/7` tests OK) · Bản Cơ Khí `628.410` tam giác (`<= 900k`, `35` bánh răng / `21` trục, `59` cụm, dựng `51,0 s`, `13/13` tests OK, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\behadona-nilanda\behadona-nilanda.glb`, `E:\Akunarch\projects\behadona-nilanda\clockwork\behadona-nilanda.glb`, `E:\Akunarch\projects\behadona-nilanda\clockwork\behadona-nilanda_mechanism.glb` (+ 4 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_behadona_nilanda_v1.png`, `QA4_behadona_nilanda_{0,90,180,270}.png`, `QA4_mech_behadona_nilanda_seek_{4,12,23p5}s.png`, `QA4_mech_behadona_nilanda_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Theo Ruling Bước 1, bản thật và bản cơ khí dùng chung hàng 40 trụ lục giác thép tán đinh viền ngoài lấy từ concept cơ khí khung rộng `1376×768` (concept thật khung vuông `1024×1024` cắt sát bờ đá); sương mù trên sông dựng bằng thẻ mờ nhẹ để không che khuất ray thanh răng thuyền ở góc nhìn 3D.

- **2026-11-16 · `gpu-qa` + `builder-1` · A1 `temple-of-zyberon` (`id: 4`) — ✅ 4/4 `[x]` XONG 100%:**
  - **Số liệu:** Bản Thật `200.928` tam giác (`<= 600k`, dựng `51,4 s`, `7/7` tests OK, 0 chữ 王 theo Quyết định Tác giả) · Bản Cơ Khí `536.986` tam giác (`<= 900k`, `46` bánh răng, `87` cụm, dựng `63,4 s`, `15/15` tests OK, vít me hòn đá phong ấn nâng `600 mm` nhịp `30–40`, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\temple-of-zyberon\temple-of-zyberon.glb`, `E:\Akunarch\projects\temple-of-zyberon\clockwork\temple-of-zyberon.glb`, `E:\Akunarch\projects\temple-of-zyberon\clockwork\temple-of-zyberon_mechanism.glb` (+ 3 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_temple_of_zyberon_v2.png`, `QA4_temple_of_zyberon_{0,90,180,270}.png`, `QA4_mech_temple_of_zyberon_seek_{4,17,23p5}s.png`, `QA4_mech_temple_of_zyberon_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Tường bao sân trước cao `~5,2 m` (cao hơn tường lửng `~3,0 m` trong concept nên ở góc thấp `0°` che bớt mặt sân, sang góc `90°/180°` lộ rõ trọn 9 giếng bánh răng đồng `g_c1..g_c9`); mũ tuyết trên đỉnh núi Tabaoki bản thật dựng bằng mảng nón đa diện phủ sống đá, và 3 mẫu cây thông tuyết / thu vàng / bụi đỏ quy mô vừa để không che khuất hành lang đền.

- **2026-11-16 · `gpu-qa` + `builder-4` · A5 `sky-sanctum-spire` (`id: 1925`) — ✅ 4/4 `[x]` XONG 100%:**
  - **Số liệu:** Bản Thật `219.216` tam giác (`<= 600k`, dựng `205,2 s`, `6/6` tests OK, khí cầu trống 0 người, sao cầu vồng 7 cánh `emission <= 0,60`) · Bản Cơ Khí `540.216` tam giác (`<= 900k`, `38` bánh răng, `67` cụm, dựng `45,9 s`, `14/14` tests OK, 5 vòng hỗn thiên nghi + trục xoắn ốc + bánh đại vách đảo `Ø 5,92 m` + truyền động 3 cầu đảo vệ tinh, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\sky-sanctum-spire\sky-sanctum-spire.glb`, `E:\Akunarch\projects\sky-sanctum-spire\clockwork\sky-sanctum-spire.glb`, `E:\Akunarch\projects\sky-sanctum-spire\clockwork\sky-sanctum-spire_mechanism.glb` (+ 3 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_sky_sanctum_spire_v2.png`, `QA4_sky_sanctum_spire_{0,90,180,270}.png`, `QA4_mech_sky_sanctum_spire_seek_{4,14,23p5}s.png`, `QA4_mech_sky_sanctum_spire_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Mây bồng bềnh dưới đáy đảo dựng bằng khối mây PBR đục/viền đồng cơ khí (do glTF không dùng shader thể tích sương mù); mỏm đá lưng trên đảo vệ tinh đặt tách nhẹ phía sau tán bonsai để tránh xuyên lưới.

- **2026-11-16 · `gpu-qa` + `builder-2` · A2 `eldarin-sanctuary-village` (`id: 1922`) — ✅ 4/4 `[x]` XONG 100%:**
  - **Số liệu:** Bản Thật `269.793` tam giác (`<= 600k`, dựng `204,6 s`, `7/7` tests OK, hồ bán nguyệt `BLENDED` trong trẻo lộ sỏi đáy, 0 bảng chữ theo Ruling Bước 1) · Bản Cơ Khí `673.529` tam giác (`<= 900k`, `61` bánh răng, `108` cụm, dựng `93,1 s`, `13/13` tests OK, 3 rulô đồng dưới thác kính cong + 8 cánh hoa cơ khí mở nhịp `28–40` + cối xay gió/bánh xe nước chạy theo pha, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\eldarin-sanctuary-village\eldarin-sanctuary-village.glb`, `E:\Akunarch\projects\eldarin-sanctuary-village\clockwork\eldarin-sanctuary-village.glb`, `E:\Akunarch\projects\eldarin-sanctuary-village\clockwork\eldarin-sanctuary-village_mechanism.glb` (+ 3 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_eldarin_sanctuary_village_v3.png`, `QA4_eldarin_sanctuary_village_{0,90,180,270}.png`, `QA4_mech_eldarin_sanctuary_village_seek_{4,15,23p5}s.png`, `QA4_mech_eldarin_sanctuary_village_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Tán cổ thụ đại ngàn và lồng trống rễ 2 tầng nâng cao gọn hơn concept đôi chút để tách thoáng vòm cổng đá xoắn trái và lộ trọn 3 rulô đồng xoay dưới thác kính cùng mặt hồ tinh thể trong vắt ở mọi góc nhìn 3D.

- **2026-11-16 · `gpu-qa` + `builder-4` · A4 `crescent-ward-altar` (`id: 1924`) — ✅ 4/4 `[x]` XONG 100% (Khép trọn 100% Wave 1):**
  - **Số liệu:** Bản Thật `275.682` tam giác (`<= 600k`, dựng `213,3 s`, `7/7` tests OK, mặt hồ ngọc lục bảo `BLENDED` trong suốt lộ đá ngầm & đáy cát, thuyền mui trống 0 người, bia đá trăng khuyết `a4_altar_stele` nhìn thẳng vào tâm đàn) · Bản Cơ Khí `744.294` tam giác (`<= 900k`, `57` bánh răng, `93` cụm, dựng `68,0 s`, `13/13` tests OK, giếng xoáy lá chắn `shutter iris` + 8 bánh răng lớn dưới mặt kính xanh + hành lang trụ đồng hở quanh vành đáy + thuyền xoay trên ụ bánh răng, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\crescent-ward-altar\crescent-ward-altar.glb`, `E:\Akunarch\projects\crescent-ward-altar\clockwork\crescent-ward-altar.glb`, `E:\Akunarch\projects\crescent-ward-altar\clockwork\crescent-ward-altar_mechanism.glb` (+ 3 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_crescent_ward_altar_v3.png`, `QA4_crescent_ward_altar_{0,90,180,270}.png`, `QA4_mech_crescent_ward_altar_seek_{4,14,23p5}s.png`, `QA4_mech_crescent_ward_altar_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Xoáy nước trung tâm bản thật dựng bằng phễu đồng tâm đa lớp PBR bán trong suốt thay cho bọt sóng thể tích 2D; sườn vách trăng khuyết bản cơ khí dùng các múi thép-đồng lắp ghép liền mạch.

- **2026-11-16 · `gpu-qa` + `builder-4` · E2 `singularity-nam-bo-forest` (`id: 1927`) — ✅ 4/4 `[x]` XONG 100%:**
  - **Số liệu:** Bản Thật `371.515` tam giác cảnh (`81.207` tam giác mesh gốc, `<= 600k`, dựng `102,7 s`, `6/6` tests OK, đại thụ dầu rái bạnh vè sát mép trái hang, suối ngọc bích `BLENDED` trong suốt lộ đáy cát & 7 phiến đá sừng cong `e2_stepping_horn_stones`, ráy/dương xỉ/lan tím 2 bờ, 0 nhà sàn theo L4) · Bản Cơ Khí `653.827` tam giác cảnh (`363.519` tam giác mesh gốc, `<= 900k`, `50` bánh răng, `94` cụm, dựng `60,1 s`, `14/14` tests OK, 6 mũi khoan thạch nhũ đồng quay đồng bộ trong vòm hang + bánh xe đồng lớn gắn vách đá trái + 2 dãy bánh răng/ống đồng hở dọc chân đế, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\singularity-nam-bo-forest\singularity-nam-bo-forest.glb`, `E:\Akunarch\projects\singularity-nam-bo-forest\clockwork\singularity-nam-bo-forest.glb`, `E:\Akunarch\projects\singularity-nam-bo-forest\clockwork\singularity-nam-bo-forest_mechanism.glb` (+ 4 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_singularity_nam_bo_forest_v2.png`, `QA4_singularity_nam_bo_forest_{0,90,180,270}.png`, `QA4_mech_singularity_nam_bo_forest_seek_{4,14,23p5}s.png`, `QA4_mech_singularity_nam_bo_forest_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Chùm tia nắng xiên (`god-rays`) trong lòng hang ở concept 2D được thể hiện bằng vùng đá hổ phách phát sáng nhẹ (`emission <= 0,50`) để không dùng khối khói giả che cửa hang trong không gian 3D.

- **2026-11-16 · `gpu-qa` + `builder-1` + `builder-2` · E3 `singularity-kyoto-sanctuary` (`id: 1928`) — ✅ 4/4 `[x]` XONG 100%:**
  - **Số liệu:** Bản Thật `105.176` tam giác cảnh (`98.908` tam giác mesh gốc, `<= 600k`, dựng `181,0 s`, `7/7` tests OK, Bái điện `Haiden` + mái cong `karahafu` hướng thẳng `-Y` về cổng `Torii` đỏ & bậc thang đá 14 bậc, cây phong đỏ cổ thụ `13,6 m`, 3 cụm trúc lá mảnh, thuyền gỗ trống 0 người theo L2/L4) · Bản Cơ Khí `216.898` tam giác cảnh (`210.630` tam giác mesh gốc, `<= 900k`, `26` bánh răng, `46` cụm, dựng `34,4 s`, `14/14` tests OK, mở 2 ô vách `shoji` mặt tiền lộ 2 đại bánh răng đồng vàng `g_h1, g_h2` + 3 sóng đồng nhấp nhô & thuyền lắc theo con lắc + 3 ống đồng đỏ chạy nổi sườn trái, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\singularity-kyoto-sanctuary\singularity-kyoto-sanctuary.glb`, `E:\Akunarch\projects\singularity-kyoto-sanctuary\clockwork\singularity-kyoto-sanctuary.glb`, `E:\Akunarch\projects\singularity-kyoto-sanctuary\clockwork\singularity-kyoto-sanctuary_mechanism.glb` (+ 4 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_singularity_kyoto_sanctuary_v2.png`, `QA4_singularity_kyoto_sanctuary_{0,90,180,270}.png`, `QA4_mech_singularity_kyoto_sanctuary_seek_{4,14,23p5}s.png`, `QA4_mech_singularity_kyoto_sanctuary_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Thân trục mảnh của chóp `sorin` trên đỉnh tháp 5 tầng (`e3_five_tier_pagoda.glb`) bị thu mảnh qua bước `decimate=0.20` nên chóp đỉnh nhìn hơi tách nhẹ khi phóng gần; bờ suối giữ gọn trong bệ cắt lớp vuông chuẩn sa bàn.

- **2026-11-16 · `gpu-qa` + `builder-3` · E1-B `eryndor-spiral-city` (`id: 1926`) — ✅ 4/4 `[x]` XONG 100% (Khép trọn 100% Wave 1 & Wave 2 — 8/16 công trình):**
  - **Số liệu:** Bản Thật `416.342` tam giác cảnh (`201.793` tam giác mesh gốc, `<= 600k`, dựng `247,6 s`, `7/7` tests OK, tái sử dụng Tháp Đồng Hồ P0 chính tâm + núi tuyết sau lưng + 3 vành phố xoáy ốc 26 nhà khung gỗ cửa sổ ấm + 45 thông tuyết + kênh băng & cầu vòm đá) · Bản Cơ Khí `831.186` tam giác cảnh (`684.078` tam giác mesh gốc, `<= 900k`, `70` bánh răng, `113` cụm, dựng `132,9 s`, `15/15` tests OK, bệ giàn thép xám hở cả 4 mặt lộ 16 đại bánh răng côn `g_c1..g_c8` & 2 tầng ống đồng đỏ mặt bích + 3 vành phố quay ngược chiều `+ / - / +` + chồng 3 đại bánh răng đồi `g_hill1..3` dưới chân Tháp P0 + kim đồng hồ chạm `XII` nhịp `46`, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\eryndor-spiral-city\eryndor-spiral-city.glb`, `E:\Akunarch\projects\eryndor-spiral-city\clockwork\eryndor-spiral-city.glb`, `E:\Akunarch\projects\eryndor-spiral-city\clockwork\eryndor-spiral-city_mechanism.glb` (+ 3 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_eryndor_spiral_city_v2.png`, `QA4_eryndor_spiral_city_{0,90,180,270}.png`, `QA4_mech_eryndor_spiral_city_seek_{4,16,23p5}s.png`, `QA4_mech_eryndor_spiral_city_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Trong ảnh `render_preview_card` Cycles nền tối không có đèn hắt gầm, sàn vành ngoài phủ bóng lên các bánh răng bệ dưới (nhưng trên sân khấu IBL của `akunarch.exe` trong bộ `QA4_mech_eryndor_spiral_city_*`, cả 4 mặt giàn bệ hở, ống đồng đỏ, 16 bánh răng bệ và chồng 3 bánh răng đồi dưới chân tháp đều sáng rõ nét).

- **2026-11-16 · `gpu-qa` + `builder-1` + `builder-4` · E4-A `singularity-ganges-kalyan` (`id: 1929`) — ✅ 4/4 `[x]` XONG 100%:**
  - **Số liệu:** Bản Thật `103.988` tam giác cảnh (`<= 600k`, dựng `160,1 s`, `7/7` tests OK, đại thụ me cổ thụ chính góc chữ L + hai cánh mái tranh vách bùn nứt + lò nung thép Wootz vòm đất sét đỏ rực + đe sắt trên gốc me + bến đá bậc thang Ghat sông Hằng + thuyền gỗ mộc trống 0 người, 0 Gáe Bulg / 0 Đá Vàng theo L2/L4) · Bản Cơ Khí `249.918` tam giác cảnh (`<= 900k`, `21` bánh răng động học + dàn bánh đồng trang trí đồng trục, `38` cụm, dựng `39,3 s`, `14/14` tests OK, thân me bọc đồng tán đinh + lò nung vòm đồng lộ cột ống bễ xếp tầng + 2 hốc bánh răng đồng hở dọc kè thép hai bên bến sông, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\singularity-ganges-kalyan\singularity-ganges-kalyan.glb`, `E:\Akunarch\projects\singularity-ganges-kalyan\clockwork\singularity-ganges-kalyan.glb`, `E:\Akunarch\projects\singularity-ganges-kalyan\clockwork\singularity-ganges-kalyan_mechanism.glb` (+ 4 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_singularity_ganges_kalyan_v2.png`, `QA4_singularity_ganges_kalyan_{0,90,180,270}.png`, `QA4_mech_singularity_ganges_kalyan_seek_{4,14,23p5}s.png`, `QA4_mech_singularity_ganges_kalyan_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Tán lá cây me cổ thụ dựng bằng cụm chùm lá thẻ đa hướng thoáng khí để ánh sáng lọt xuống sân rèn và lò Wootz ở cả 4 góc xoay; mặt nước kênh sông Hằng giữ gọn trong lòng máng cắt vuông sa bàn.

- **2026-11-16 · `gpu-qa` + `builder-2` · E4-B `singularity-mount-meru` (`id: 1930`) — ✅ 4/4 `[x]` XONG 100%:**
  - **Số liệu:** Bản Thật `393.186` tam giác cảnh (`79.186` tam giác mesh gốc, `<= 600k`, dựng `30,3 s`, `7/7` tests OK, Đại tháp `Shikhara` cao nhất `z = 72,2 m` vượt trên quần phong tuyết trắng Himalaya gãy khúc + 3 cụm đền sa thạch vàng Nagara + tường kè giật cấp + cầu thang chữ chi vuông góc 4 nhịp, 0 Deva / 0 ngai sen / 0 mũi tên / 0 Đá Vàng theo L2/L4) · Bản Cơ Khí `787.170` tam giác cảnh (`473.170` tam giác mesh gốc, `<= 900k`, `54` bánh răng, `90` cụm, dựng `55,9 s`, `14/14` tests OK, vách núi thép bạc đa diện + giàn cắt kéo chữ `X` nâng cụm đền trái `+4,0 m` nhịp `6–22` + cặp đại bánh răng hẻm núi `g_sp1/g_sp2` + 2 khoang mặt tiền bệ bát giác lộ 2 chồng 5 đại bánh răng đồng & ống đồng chữ `U` + tủ kính 8 cạnh, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\singularity-mount-meru\singularity-mount-meru.glb`, `E:\Akunarch\projects\singularity-mount-meru\clockwork\singularity-mount-meru.glb`, `E:\Akunarch\projects\singularity-mount-meru\clockwork\singularity-mount-meru_mechanism.glb` (+ 3 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_singularity_mount_meru_v2.png`, `QA4_singularity_mount_meru_{0,90,180,270}.png`, `QA4_mech_singularity_mount_meru_seek_{4,14,23p5}s.png`, `QA4_mech_singularity_mount_meru_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Sống núi tuyết Himalaya bản thật dùng mảng đá granit xen tuyết gãy khúc sắc nét theo lưới đa giác (không dùng mây mù chân núi 2D); mặt kè giật cấp dưới cung điện chính dựng thẳng đứng bề thế để khớp kín với dãy đỉnh thép bạc ở bản cơ khí.

- **2026-11-16 · `gpu-qa` + `builder-3` + `builder-1` · E5 `singularity-samos-olympus` (`id: 2`) — ✅ 4/4 `[x]` XONG 100%:**
  - **Số liệu:** Bản Thật `300.077` tam giác cảnh (`219.087` tam giác mesh gốc, `<= 600k`, dựng `24,2 s`, `8/8` tests OK, đảo mây cẩm thạch lục giác cắt bậc + 6 cánh đền cổ điển thức cột Doric hướng tâm + 6 tượng đồng xanh góc đền + đại thánh đường chóp tháp mạ vàng trung tâm + giếng bậc thang mở xuống hư không thiên hà sao tím lấp lánh, 0 Zeus / 0 Pha / 0 sấm sét sống theo L2/L4) · Bản Cơ Khí `628.139` tam giác cảnh (`547.149` tam giác mesh gốc, `<= 900k`, `60` bánh răng, `110` cụm, dựng `87,6 s`, `14/14` tests OK, bệ đồng thau lục giác mở 6 khoang hông lộ dàn đại bánh răng & ống đồng + 3 vòng đai thiên cầu `armillary` đồng khắc độ quay chéo nghiêng quanh chóp tháp + 6 tượng đồng xoay nhịp + đĩa thiên hà tím xoay tâm, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\singularity-samos-olympus\singularity-samos-olympus.glb`, `E:\Akunarch\projects\singularity-samos-olympus\clockwork\singularity-samos-olympus.glb`, `E:\Akunarch\projects\singularity-samos-olympus\clockwork\singularity-samos-olympus_mechanism.glb` (+ 4 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_singularity_samos_olympus_v2.png`, `QA4_singularity_samos_olympus_{0,90,180,270}.png`, `QA4_mech_singularity_samos_olympus_seek_{4,14,23p5}s.png`, `QA4_mech_singularity_samos_olympus_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Dải mây cuộn quanh chân đảo ở concept 2D Bản Thật được tạo hình bằng khối mây cẩm thạch trắng xếp tầng đặc chuẩn hình học sa bàn (không dùng thể tích khói mù bán trong suốt); giếng thiên hà trung tâm khép đáy sao tím gọn trong lòng bệ lục giác để xoay kiểm tra 4 góc sạch sẽ.

- **2026-11-16 · `gpu-qa` + `builder-4` · E6 `singularity-dun-scaith` (`id: 1931`) — ✅ 4/4 `[x]` XONG 100% (Khép trọn 100% Wave 1, Wave 2 & Wave 3 — 12/16 công trình):**
  - **Số liệu:** Bản Thật `266.860` tam giác cảnh (`174.648` tam giác mesh gốc, `<= 600k`, dựng `132,9 s`, `6/6` tests OK, hai khối vách đá cột bazan lục giác Giant's Causeway + đại pháo đài bóng tối Gothic nhiều chóp nhọn bờ phải + cổng thành tháp đôi bờ trái trên thảm thạch nam tím + cầu vòm đá có giàn gỗ gác cổng + vịnh biển bão xanh ngọc bọt trắng & thuyền rồng Viking + sân đấu cắm thương đỏ `Gáe Bulg` giữa xoáy lốc tím & 4 chậu lửa đồng, 0 Scáthach / 0 Dona theo L2/L4) · Bản Cơ Khí `884.157` tam giác cảnh (`798.221` tam giác mesh gốc, `<= 900k`, `92` bánh răng, `150` cụm, dựng `138,9 s`, `12/12` tests OK, pháo đài & cổng thành đá đen nạm chóp vàng kim + mở 2 khoang cửa chớp hông vách đá lộ 2 ổ bánh răng đồng viền tím phát sáng + dàn bánh răng vòm cầu & vách đá + trục cam lượn sóng biển mặt tiền + giữ trọn thương đỏ `Gáe Bulg` & xoáy tím trên sân đấu, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\singularity-dun-scaith\singularity-dun-scaith.glb`, `E:\Akunarch\projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.glb`, `E:\Akunarch\projects\singularity-dun-scaith\clockwork\singularity-dun-scaith_mechanism.glb` (+ 3 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_singularity_dun_scaith_v2.png`, `QA4_singularity_dun_scaith_{0,90,180,270}.png`, `QA4_mech_singularity_dun_scaith_seek_{4,14,23p5}s.png`, `QA4_mech_singularity_dun_scaith_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Bọt sóng vỗ tung tóe ở vịnh biển Bản Thật dùng dải bọt nổi tạo khối đặc sát chân cột bazan thay cho hạt sương mù 2D; mật độ cột bazan lục giác và 92 bánh răng Bản Cơ Khí được cân đối sát ngưỡng `884,2k / 900k` tam giác để giữ nguyên vẹn cả 2 khoang cửa chớp hông lẫn trục sóng cam mặt tiền.

- **2026-11-16 · `gpu-qa` + `builder-3` · E8-C `khu9-futuristic-laser-lab` (`id: 1934`) — ✅ 4/4 `[x]` XONG 100% (`13/16` công trình):**
  - **Số liệu:** Bản Thật `60.295` tam giác cảnh (`60.295` tam giác mesh gốc, `<= 600k`, dựng `18,2 s`, `7/7` tests OK, buồng trụ kính đứng & ống kính ngang trong suốt `BLENDED alpha = 0,15` lộ hệ tia laser lục lam đan chéo + nắp công nghiệp phẳng vát cạnh + màn hologram lơ lửng không viền `alpha = 0,22` + màn hình đôi cong hiển thị sóng cyan & biểu đồ cột hổ phách + tai nghe cam `e8c_orange_headphones` + bàn trượt phím bấm + đôi găng điều khiển trên thảm viền vàng, xuất hàm dùng chung `build_laser_console(ctx, parent, scale, variant)` khớp chuẩn bbox `3,20 × 1,90 × 2,50 m`, 0 chữ/ký hiệu/người theo L2/L4) · Bản Cơ Khí `358.728` tam giác cảnh (`358.728` tam giác mesh gốc, `<= 900k`, `50` bánh răng, `89` cụm, dựng `45,3 s`, `13/13` tests OK, mở 3 khoang gầm bàn lộ dàn đại bánh răng đồng ăn khớp + 5 bánh răng hành tinh trên nắp trụ kính + thấu kính hồng nội quang + chuông kính bánh răng & đồng hồ áp suất bên trái + 3 tay đòn vẽ `plotter` quét lệch pha trên màn hình cong + 2 đĩa bánh răng ngược chiều `CW_g_gl1/gl2` dưới đôi găng cơ khí `e8c_mech_gloves`, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\khu9-futuristic-laser-lab\khu9-futuristic-laser-lab.glb`, `E:\Akunarch\projects\khu9-futuristic-laser-lab\clockwork\khu9-futuristic-laser-lab.glb`, `E:\Akunarch\projects\khu9-futuristic-laser-lab\clockwork\khu9-futuristic-laser-lab_mechanism.glb` (+ 2 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_khu9_futuristic_laser_lab_v2.png`, `QA4_khu9_futuristic_laser_lab_{0,90,180,270}.png`, `QA4_mech_khu9_futuristic_laser_lab_seek_{4,14,23p5}s.png`, `QA4_mech_khu9_futuristic_laser_lab_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Chiều cao tổng thể tính cả trụ kính đứng giữ chuẩn `2,50 m` (`3,20 × 1,90 × 2,50 m`, trong khi chiều cao mặt bàn thân chính là `1,90 m`) để buồng trụ kính đứng bên trái đạt đúng tỷ lệ vươn cao hơn màn hình cong bên phải như ảnh concept khoá; vầng hào quang tán xạ quanh chùm tia laser 2D được giữ ở mức phát sáng vật lý `emissiveStrength <= 0,50` để không gây cháy sáng trên sân khấu IBL.

- **2026-11-16 · `gpu-qa` + `builder-2` · E7 `singularity-stonehenge-avalon` (`id: 3`) — ✅ 4/4 `[x]` XONG 100% (`14/16` công trình):**
  - **Số liệu:** Bản Thật `274.011` tam giác cảnh (`274.011` tam giác mesh gốc, `<= 600k`, dựng `27,3 s`, `6/6` tests OK, đĩa đế Ø `72 m` khắc cổ ngữ Elder Futhark phát sáng + vòng 14 trụ cự thạch Stonehenge & 6 xà cong + đại thụ sồi Avalon cao `28 m` lùi hậu cảnh nhường tâm cho rương 8 cạnh trên bệ rễ mở nắp lộ trụ tinh thể lam + làng pháp sư Celtic tiền cảnh đối xứng 2 nhà chữ nhật mái dốc & 4 nhà tròn mái rơm + vòm kính bán cầu mỏng `BLENDED alpha = 0,12`, 0 người / 0 cổng dịch chuyển / 0 cột sáng theo L2/L4) · Bản Cơ Khí `736.766` tam giác cảnh (`736.766` tam giác mesh gốc, `<= 900k`, `112` bánh răng, `198` cụm, dựng `214,4 s`, `11/11` tests OK kèm kiểm cứng world-bbox `<= 72,5 × 72,5 × 35,2 m`, khoang đế chu vi 360° mở lộ 24 đại bánh răng đồng ngang `g_rim / g_rim_hi` + 2 vành cổ ngữ chia 24 cung xoay ngược chiều + trụ thép xanh đen nạm 6 chuỗi 3 bánh răng đồng ăn khớp dọc + mái vảy đồng tĩnh 100% theo L3 + nắp rương `h_lid` mở `100°`, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\singularity-stonehenge-avalon\singularity-stonehenge-avalon.glb`, `E:\Akunarch\projects\singularity-stonehenge-avalon\clockwork\singularity-stonehenge-avalon.glb`, `E:\Akunarch\projects\singularity-stonehenge-avalon\clockwork\singularity-stonehenge-avalon_mechanism.glb` (+ 3 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu (15 ảnh `QA4_*` kèm bộ ẩn vòm kính `nodome`):** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_singularity_stonehenge_avalon_v2.png`, `QA4_singularity_stonehenge_avalon_{0,90,180,270}.png`, `QA4_singularity_stonehenge_avalon_nodome_{0,90,180,270}.png`, `QA4_mech_singularity_stonehenge_avalon_seek_{4,14,23p5}s.png`, `QA4_mech_singularity_stonehenge_avalon_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Hiệu ứng tán sắc cầu vồng trên vòm kính ở concept 2D được giữ ở lớp kính bán cầu mỏng trong suốt `BLENDED alpha = 0,12` để thấy rõ toàn bộ đại thụ Avalon, rương tinh thể lam và làng Celtic ở cả 4 góc xoay (đồng thời có sẵn cụm `Part Glass Dome` bật/tắt độc lập trong `akunarch.exe`).

- **2026-11-16 · `gpu-qa` + `builder-1` · E8-A `singularity-grey-ash-buffer` (`id: 1932`) — ✅ 4/4 `[x]` XONG 100% (`15/16` công trình · `63/64` ô checkbox):**
  - **Số liệu:** Bản Thật `195.220` tam giác cảnh (`125.227` tam giác mesh gốc, `<= 600k`, dựng `24,2 s`, `7/7` tests OK, cầu treo thép đỏ + cầu cạn đường sắt 5 trụ đá chạy song song kẹp giữa khe sông cạn phân tầng 20 thềm đá + đoàn tàu diesel đen + pháo đài bê tông cốt thép Khu 9 sáng rõ chi tiết + 2 cổng hầm vằn vàng đen kèm biển trắng trơn 100% `GAB_tunnel_sign_blank` + vòm kính thiên văn `BLENDED` trên vai trái + chảo radar lõm `Ø 11 m` hướng 3/4 chính diện + bãi đáp trực thăng chỉ kẻ vòng tròn 0 chữ + 2 tuabin gió cánh trắng + 3 toà cao ốc phế tích, 0 chữ địa danh / 0 người theo L2/L4) · Bản Cơ Khí `551.409` tam giác cảnh (`481.416` tam giác mesh gốc, `<= 900k`, `63` bánh răng, `100` cụm, dựng `99,7 s`, `14/14` tests OK, khoét sâu 3 khoang thành đế lộ dàn đại bánh răng đồng nan hoa `Ø 7,0–11,5 m` & cụm ống đồng đỏ uốn cong mũi trước + khung giàn đồng chữ X toà chọc trời + chảo radar vành răng đồng quét `-360°` + bầu tuabin gió bánh răng đồng `Ø 4,08 m` + đoàn tàu tịnh tiến `12 m` trên cầu cạn nhịp `10–34`, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\singularity-grey-ash-buffer\singularity-grey-ash-buffer.glb`, `E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer.glb`, `E:\Akunarch\projects\singularity-grey-ash-buffer\clockwork\singularity-grey-ash-buffer_mechanism.glb` (+ 4 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_singularity_grey_ash_buffer_v2.png`, `QA4_singularity_grey_ash_buffer_{0,90,180,270}.png`, `QA4_mech_singularity_grey_ash_buffer_seek_{4,14,23p5}s.png`, `QA4_mech_singularity_grey_ash_buffer_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Mặt trên vùng bình nguyên quanh chân pháo đài dùng khối địa tầng cắt bậc sa bàn rõ mảng thay cho các vụn gạch nhỏ rải dày ở concept 2D để giữ tổng ngân sách gọn `195,2k / 551,4k` tam giác và nhường chi tiết cho 3 khoang bánh răng bệ cùng cơ cấu thanh răng đẩy tàu trên cầu cạn.

- **2026-11-16 · `gpu-qa` + `builder-3` + `builder-4` · E8-B `khu9-underground-lab` (`id: 1933`) — ✅ 4/4 `[x]` XONG 100% (`16/16` công trình · `64/64` ô checkbox):**
  - **Số liệu:** Bản Thật `152.865` tam giác cảnh (`152.865` tam giác mesh gốc, `<= 600k`, dựng `30,3 s`, `6/6` tests OK, phòng cắt lớp chữ `L` xoay chuẩn `+90°` mở thoáng 2 mặt tiền `(-Y, +X)` trước góc nhìn cam + tái sử dụng sạch `build_laser_console` `v2` của `E8-C` bên trái + đại găng giáp `UL_armor_gauntlet_0` trên giá đỡ hướng mũi ngón tay ra cửa cắt lớp kèm lõi vàng `UL_gauntlet_dorsal_core` đón tia laser xanh từ đầu phát treo dưới 2 dầm thép chữ `I` + 4 tấm hologram xanh không viền `BLENDED` + sàn lửng cầu thang thép & cửa hầm tròn hậu cảnh + bàn nghiên cứu góc phải đặt chuông kính ngọn lửa cam `UL_flame_bell_jar_0`, 0 tên nhân vật / 0 chữ theo L2/L4) · Bản Cơ Khí `703.798` tam giác cảnh (`703.798` tam giác mesh gốc, `<= 900k`, `105` bánh răng, `177` cụm, dựng `169,1 s`, `14/14` tests OK, mở thoáng 4 ô khung sàn đồng lộ 20 đại bánh đồng nan hoa & lưới ống đồng đỏ + tường thép đen đinh tán nẹp trụ đồng + tích hợp bàn điều khiển cơ khí `E8-C` `KL_laser_console_mech` duy nhất 1 khối tim `H` chuẩn P0 + bánh lái đồng `g_vault` trên cửa hầm + cặp bánh răng thanh răng dọc 2 dầm bạc + giá găng giáp nghiêng `15°` nhịp `20–28` & đầu phát trần hạ `-600 mm` theo vít me `CW_ls_emitter` nhịp `30–38`, 2 clip `assemble` 24s & `idle` 4s, sai số góc `<= 0,5°`).
  - **File `.glb` JPEG:** `E:\Akunarch\projects\khu9-underground-lab\khu9-underground-lab.glb`, `E:\Akunarch\projects\khu9-underground-lab\clockwork\khu9-underground-lab.glb`, `E:\Akunarch\projects\khu9-underground-lab\clockwork\khu9-underground-lab_mechanism.glb` (+ 2 mesh TRELLIS trong `parts/` & `clockwork/parts/`).
  - **Ảnh nghiệm thu:** `E:\Akunarch\docs\p_all\screenshots\CMP_{real,mech}_khu9_underground_lab_v2.png`, `QA4_khu9_underground_lab_{0,90,180,270}.png`, `QA4_mech_khu9_underground_lab_seek_{4,14,23p5}s.png`, `QA4_mech_khu9_underground_lab_{0,90,180,270}.png`.
  - **Chỗ còn lệch concept:** Ở góc xoay mặt lưng `180°` và `270°` trong `QA4_*`, hai bức tường cắt lớp chữ `L` cao `5,0 m` che kín phía sau đúng kết cấu hộp hầm ngầm (toàn bộ nội thất, găng giáp, bàn laser `E8-C` và 105 bánh răng dưới sàn lộ trọn vẹn ở góc chính diện `0°` và góc ngang `90°`).

---

## Tổng kết Hoàn thành Bước 2 (`p_all` — 16/16 Đại Công Trình · 2026-11-16)

- **Checklist `implementation_plan.md`:** Đã tick xanh tuyệt đối **`64 / 64` ô `[x]`** (`16/16` công trình × 4 hạng mục `Real Code`, `Sculpt Refs`, `Clockwork JSON & Code`, `GLB Assembly & 4-Angle QA`).
- **Tài sản 3D `.glb` JPEG chính thức:** Đủ **`32 / 32` bộ công trình** (`16` Bản Thật tại `E:\Akunarch\projects\<slug>\<slug>.glb` đồng bộ `clockwork\<slug>.glb` đều `<= 600k` tam giác + `16` Bản Cơ Khí tại `E:\Akunarch\projects\<slug>\clockwork\<slug>_mechanism.glb` đều `<= 900k` tam giác, đủ 2 clip `assemble` 24s & `idle` 4s, `validate == []`, `idle_seam_errors == []`, sai số góc `<= 0,5°`) cùng **`52 / 52` mảnh chạm trổ PBR TRELLIS.2** (`fail = 0`) trong `parts/` & `clockwork/parts/`.
- **Bộ ảnh nghiệm thu `E:\Akunarch\docs\p_all\screenshots\`:** Đủ 100% ảnh đối chiếu `CMP_real_*`, `CMP_mech_*` và **`180 / 180` ảnh sân khấu 3D `QA4_*`** trong `akunarch.exe` (`15 × 11` ảnh chuẩn + `1 × 15` ảnh của `E7` kèm 4 góc `nodome` ẩn vòm kính).
- **Tuân thủ kỷ luật Cổng Duyệt 2:** **Chưa chạy nén `KTX2` (`0` lệnh `optimize_glb_runtime`) và chưa đẩy bản Nháp sang `Selorson` (`0` lệnh `selorson_push_draft`).** Sẵn sàng chuyển sang Bước 3 (`Claude Audit`) và **chờ anh duyệt Cổng 2**.

---

## 2026-11-16 · Claude · A1 `temple-of-zyberon` — lắp đền Zyberon cũ (11/11) thay tholos mới (BẢN THẬT)

- Ruling: tháo tholos 8 sườn mới, lắp đền cũ `parts/legacy_temple_2026-11-11.glb` (chép từ `_archive/p_all/legacy_masters/`, SHA-256 `6f7b0443…`) lên giữa T3, bỏ 2 nhóm `geological_siphon_base` + `subterranean_siphon_vault` (khối đá đế & hầm ngầm), không xoay (1 mặt cầu thang ngũ giác quay đúng −Y về `ZY_stair_4`) — anh chốt giữ đền cũ trong toàn cảnh mới — cái giá nếu sai: đền tràn lan can T3; đã khoá bằng `test_legacy_temple_sits_on_t3`.
- Ruling: tỷ lệ tự tính `LEGACY_FIT_R / r_max` = `5,15 / 4,454` = **`1,156`** → đỉnh vòm z ≈ `19,8 m` (tholos mới cũ là 24 m); gỡ 6 lư `ZY_brazier_*` trên T3 vì đền cũ có 5 lư riêng (`ritual_braziers`) — tổng lư toàn cảnh `26 → 20 + 5`.
- **Số liệu:** `291.020` tam giác (`<= 600k`), `9/9` test `test_temple_of_zyberon_real.py` OK (test sửa trước, đỏ đúng lý do trên bản cũ rồi mới xanh), job `#287 assemble_glb` + `#289 render_preview_card`.
- **Ảnh:** `screenshots/CMP_real_temple_of_zyberon_v3.png`, `QA4_temple_of_zyberon_legacy_{0,90,180,270}.png` (chụp trong `akunarch.exe`, xoay bằng nút ↻ Xoay 13,6 s/¼ vòng).
- **Còn dở — BẢN CƠ KHÍ chưa đổi:** `temple_of_zyberon_mechanism_parts.py` vẫn gọi `build_tholos_and_seal`; chuỗi bánh răng đỉnh (`g_ring` 120T r≈2,4 m z 12,25; `g_dome1/g_dome2` trong lòng vòm; vít me `ls_seal` nâng `ZY_sealing_stone`) đặt theo tholos mới → lắp đền cũ sẽ đâm xuyên cột/vòm. Cần thiết kế lại bố trí đỉnh trước khi đổi. Chưa chạy KTX2, chưa đẩy Selorson.

## 2026-11-16 · Claude · A1 `temple-of-zyberon` — Bước 1: thiết kế lại chuỗi bánh răng đỉnh cho đền cũ (v3) + bỏ hết lư

- Đo đền cũ trên T3 (Blender nền, không render): bệ ngũ giác r ≤ 5,15 z 11,0–12,35; 5 cột r 2,20–3,50; diềm/trống ngũ giác cạnh trong r 1,95; vòm kín z 16,61–19,85; đá phong ấn `sculpted_sealing_stone_monolith` z 12,74–15,53. Núi lấn mặt T3 ở 24°–88° (r 4,21); má phải `ZY_stair_4` lấn tới r 4,88.
- Phát hiện thêm 3 lỗi có từ trước: `g_ring`–`g_dome1` lệch mặt phẳng 6,25 m (validate không bắt được); `g_ls` 12T nhỏ hơn thân vít; `s_main` chồng `s_ls`/`s_ring`.
- Ruling: bỏ `g_dome1/2` + `s_dome1/2` — vòm đền cũ đóng kín (L3), mọi bánh trong vòm phải xuyên diềm/vòm hoặc là bánh trang trí ẩn — cái giá nếu sai: mất chuyển động ở vòm (anh duyệt ở Cổng 1).
- Ruling: `g_ring` dời ra thay lan can `ZY_t3_parapet` (m60 180T kiểu ring, r 5,19–5,46, z 11,34–11,50), kéo bằng `g_trp` 16T trên trục đứng lộ thiên `s_tr` ở −135° (sàn T2), nối `s_main` qua bánh trung gian 120T ẩn ở z 5,6 — khớp concept (vành răng lớn chân đền) và nằm ngoài bao đền cũ — cái giá nếu sai: hở 4,3 cm ở 5 góc bệ; đã khoá bằng `zyberon_top_train_v3_clash_check.py`.
- Ruling: khoét rãnh vành (boolean r 5,10–5,56 z 11,29–11,65) vào `ZY_mountain_mass` + má phải `ZY_stair_4` chỉ ở bản cơ khí — engine chưa dựng hình bánh quạt (`sector_deg` không được dùng) — cái giá nếu sai: núi có rãnh lộ ở góc 90°.
- Ruling: cặp vít me `g_vs2` 144T → 120T, `g_ls` 12T → 36T, bước 25 → 90 (vẫn nâng đúng 600 mm), `s_ls` z 10,45→13,40 (đầu vít trong lòng đá) — sửa lỗi bánh nhỏ hơn vít.
- Anh chốt (giữa phiên): **bỏ hết mọi lư** — 20 `ZY_brazier_*`, 5 `ritual_braziers` đền cũ, lư nóc 4 điện vuông; cả bản thật lẫn cơ khí. Giữ 9 mâm `CW_brazier_platter_*` (đầu ra của bánh sân). Bỏ `step_ignite`.
- **Kiểm chứng:** nháp `validate == []`, `idle_seam == []`, 43 bánh, vành +25,6° (nhịp 4–44), đá 0/300/600 mm ở nhịp 30/35/40; test hình học mới đỏ 4/4 trên spec hiện tại, xanh 4/4 trên nháp; BVH 0 chạm ngoài lỗ trục được phép.
- **File:** `zyberon_top_train_v3_design.md`, `zyberon_top_train_v3.mechanism.draft.json`, `zyberon_top_train_v3_geometry_test.py`, `zyberon_top_train_v3_clash_check.py`, `screenshots/LAYOUT_zyberon_top_train_v3.{svg,png}`; checklist mục 3B của `implementation_plan.md`.
- **Chưa đổi mã/spec/test sống**, chưa dựng, chưa chạy KTX2, chưa đẩy Selorson. Chờ anh duyệt Cổng 1.

## 2026-11-16 · Claude · A1 `temple-of-zyberon` — thi công chuỗi đỉnh v3 + bỏ hết lư (anh duyệt Cổng 1, giao Claude làm luôn)

- Anh duyệt cả 3 câu Cổng 1: bỏ `g_dome1/2`; vành 180T thay lan can T3 + trục đứng −135°; đền cũ sang kim loại ở bản cơ khí.
- **TDD:** sửa test trước, đỏ đúng lý do:
  - bản thật: 2 đỏ (còn 20 `ZY_brazier_*` + 5 lư đền cũ);
  - spec: 3 đỏ;
  - test hình học mới `test_temple_of_zyberon_top_train.py`: 4 đỏ;
  - `.glb` cơ khí: 3 đỏ.
- **Bản thật** (`monuments/temple_of_zyberon_parts.py`):
  - bỏ hằng `BRAZIER_PLACEMENTS`, khối dựng 26 lư, hàm `_fallback_brazier_mesh`, `_brighten_sculpt_materials_to_warm_gold`, vật liệu `flame`;
  - bỏ bệ lư + lửa trên nóc 4 điện vuông;
  - thêm `"ritual_braziers"` vào `LEGACY_DROP_ROOTS`; bỏ vòng gỡ 6 lư T3;
  - tỷ lệ đền cũ không đổi (1,156).
  - Job `#290 assemble_glb` → `147.185` tam giác, 14,6 MB, `10/10` test. Đã chép `clockwork/temple-of-zyberon.glb` → `temple-of-zyberon.glb` (gốc dự án).
- **Spec:** thay bằng `zyberon_top_train_v3.mechanism.draft.json` (43 bánh, bỏ `step_ignite`).
- **Bản cơ khí** (`clockwork/temple_of_zyberon_mechanism_parts.py`):
  - dựng `build_legacy_temple` thay `build_tholos_and_seal`, + `reskin_legacy_temple` (bảng `LEGACY_MATERIAL_MAP`);
  - `DROP` thêm `ZY_t3_parapet`;
  - `cut_ring_channel` (Boolean EXACT vào núi + má phải `ZY_stair_4`, xoá dao cắt);
  - 8 `CW_crown_roller_*`; 12 vấu `CW_tholos_ring_lug_*`; gối trục `CW_arbor_*`;
  - `CW_seal_stone` = `sculpted_sealing_stone_monolith`;
  - bỏ `CW_dome_gear_bridge`, vật liệu `flame` / `seal_stone` không còn dùng.
- **Số liệu bản cơ khí:**
  - dựng thử trực tiếp 56 s; job `#292 assemble_mechanism_glb` → `483.781` tam giác glTF (`538.817` theo Blender), 15,6 MB, 2 clip `assemble` / `idle`;
  - test: `22/22` Zyberon, `276/276` toàn bộ clockwork;
  - kiểm va chạm BVH trên `.glb` đã dựng: 36 mảnh đỉnh × 277 mảnh tĩnh, **0 chạm** ngoài lỗ trục được phép; đá nâng 0,6 m không chạm vòm.
- **Ảnh:**
  - `CMP_mech_temple_of_zyberon_v3.png` (job `#293`);
  - `QA4_mech_temple_of_zyberon_legacy_{0,90,180,270}.png`, `QA4_mech_temple_of_zyberon_v3_seek_{4s,17s,23p5s}.png`;
  - `QA4_temple_of_zyberon_legacy_nobrazier_{0,90,180,270}.png`.
  - Ở cỡ khung 569 px, các nhịp 4 / 17 s nhìn gần như nhau (vành quay 25,6°, đá nâng 0,6 m). Góc quay và độ nâng đã đo bằng test `.glb` (≤ 0,5°).
- **Chỗ còn lệch concept:** vòm đền cũ đóng kín nên không thấy bánh răng trong vòm như concept (L3, anh chốt). Các file `a1_bronze_brazier.glb` trong `parts/` và `clockwork/parts/` không còn dùng, vẫn giữ trên đĩa chờ anh quyết.
- **Chưa chạy KTX2, chưa đẩy Selorson, chưa commit git.**
