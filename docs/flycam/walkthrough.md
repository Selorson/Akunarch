# Nghiệm thu Flycam 3D (Đợt 4) — GĐ5 "anh khó tính"

> 2026-12-10 · Claude · chạy thật trên **bản debug cách ly** (bản chép `akunarch.db`, WebView2 riêng, CDP 9241), không đụng app/DB sống.
> Quyết định trong lúc kiểm thu: ledger **F30–F38**. Theo lời anh, bỏ cảnh nhân vật Pha (F38).

## Kết quả nhanh

| | Số đo |
|---|---|
| Câu tả cảnh thử | **11 câu** như đạo diễn (thế giới mở 9, dự án lẻ Tháp Eryndor 1, sa bàn cơ khí 1), phủ đủ **10/10 công thức** |
| Đường 1 · Claude trong chat (MCP `flycam_solve`) | 33 phương án · **0 vi phạm cứng** · 0 lần phải hỏi lại · 3,5–10,3 s mỗi câu (bộ giải 1,5–4,9 s) |
| Đường 2 · ô "Tả cảnh bay" trong app · `agy` (model mặc định, mức vừa) | 33 phương án · **0 vi phạm cứng** · 27–42 s mỗi câu; cảnh hầm 86 s (hỏi lại 1 lần) |
| Đường 2 · ô trong app · `claude` (Sonnet, vừa) | **chưa chạy được** — Claude CLI trên máy chưa đăng nhập (F24, vẫn `loggedIn: false`) |
| Chủ thể trong khung | 100 % ở cả 66 phương án |
| Chấm 10 công thức (4 tiêu chí) | **9/10 ≥ 4/5**; cú máy dài 3,6/5 sau 3 vòng sửa (lý do bên dưới) |
| Xuất nháp | 3 clip sang FilmForge `20261210-fly`, đủ khung (ffprobe), đã gắn vào 3 đoạn |
| Test | Python 96 · cargo Akunarch 108 · cargo FilmForge 90 · UI 62 · svelte-check 885 tệp + FilmForge 347 tệp 0 lỗi · MCP 47 (+1 bỏ qua) |

## 3 clip nháp để anh mở xem

Cả 3 nằm trong dự án FilmForge thử **`E:\FilmForge-Projects\20261210-fly\source\akunarch\`**, mỗi thư mục có `beauty.mp4` (màu) + `depth.mp4` (độ sâu) + `camera.json`:

| Đoạn FilmForge | Clip | Câu tả | Số khung (ffprobe) | Xuất mất |
|---|---|---|---|---|
| s1 | `gd5-s11-sa-ban-agy-pa1` — Kéo lùi hé lộ quy mô (agy) | "Kéo lùi từ bộ bánh răng lõi ra toàn bộ cỗ máy trong lúc các tầng lắp ráp, 10 giây" (clip `assemble` chạy theo) | 240 + 240 | 18,5 s |
| s2 | `gd5-s02-kyoto-agy-pa2` — Lướt sát rồi vút lên (agy) | "Mở phim: đền Thần Đạo Kyoto hiện dần sau sườn đồi phong đỏ, choáng ngợp kiểu sử thi, 10 giây" | 240 + 240 | 23,5 s |
| s3 | `gd5-s04-dao-bay-mcp-pa1` — Lướt sát rồi vút lên (Claude chat) | "Lướt sát biển mây dưới Quần Đảo Bay rồi vút lên theo dòng thác tới đỉnh đảo, 12 giây" | 288 + 288 | 23,0 s |

Gắn vào đoạn: `segments[sN].control.kind = "akunarch_3d"`, `source_clip` = `beauty.mp4` của bộ, rút viền bằng `ffmpeg edgedetect` ra `segments/sN_canny.mp4` (864×480, 192 khung = 8 s đoạn) — test máy thật `real_trial_project_attaches_sets_to_segments`.

## Bảng điểm 10 công thức

Chấm 1–5 trên lưới 4 khung (0/33/66/100 %) có khung cine 2,39:1 + lưới 1/3, cả 2 đường (ảnh: [`gd5/bang-cham/`](gd5/bang-cham/), mỗi tệp 1 câu: 3 hàng Claude chat + 3 hàng agy).

| Công thức | Bố cục | Nhịp máy | Đúng cảm giác | An toàn | **TB** | Ghi chú |
|---|---|---|---|---|---|---|
| Hé lộ đại cảnh `hero_reveal` | 4 | 4,5 | 4,5 | 5 | **4,5** | Kyoto/Meru hiện dần sau sườn đồi đúng chất sử thi |
| Vòng ôm chậm `orbit` | 4 | 4 | 4,5 | 5 | **4,4** | "360° trong 12 s" lia 63°/s là do yêu cầu → công thức ghi chú "nên ≥ 16 s" (F37) |
| Đẩy máy đối xứng `symmetric_push` | 4 | 4,5 | 4 | 5 | **4,4** | Tự rút quãng đẩy theo số giây (F32), không cắt đỉnh tháp (F36) |
| Máy thấp ngước lên `low_giant` | 3,5 | 4,5 | 4,5 | 5 | **4,4** | Pháo đài Dún Scáith đen đặc trong bản nháp (ánh sáng ngược) |
| Lướt sát rồi vút lên `skim_rise` | 4,5 | 4 | 4,5 | 5 | **4,5** | Sửa: hết chúc 47° nhìn nóc tháp, kết còn chân trời (F34) |
| Kéo lùi hé lộ `pull_back_reveal` | 4 | 4,5 | 4,5 | 5 | **4,5** | Hết "đồi che" đầu cú máy; sa bàn kéo ra trọn cỗ máy (F33) |
| Dolly zoom `dolly_zoom` | 4 | 4,5 | 3 | 5 | **4,1** | 6 s cho pháo đài 58 m phải kẹp tỉ lệ lùi 2,2 → 1,5 để không giật, hiệu ứng Vertigo nhẹ; 10 s thì đủ tỉ lệ |
| Nhìn từ trên xuống `top_down_spin` | 4 | 5 | 4 | 5 | **4,5** | 1 phương án agy chọn miệng hầm (mặt cát phẳng) → khung trống, chấm riêng 2/5 |
| **Cú máy dài `long_take`** | 3 | 3 | 4 | 4,5 | **3,6** ❌ | Hết 3 vòng (F35) — xem dưới |
| Đi ngang có tiền cảnh `parallax_truck` | 3,5 | 5 | 3,5 | 5 | **4,25** | Bản nháp không có cây/cầu nên tiền cảnh vắng; xem lại trên bản Blender |

**Vì sao cú máy dài chưa đạt 4/5 (không giấu):** đã sửa 3 vòng — chủ thể dưới đất giờ tự chui hầm (bản cũ leo 548 m chúc thẳng xuống, 0 khung trong hầm), vòng cung qua hông miệng hầm thay vì quay đầu chữ U, góc quặt vào phòng thí nghiệm hết quất máy (177°/s → < 30°/s), máy không còn rơi 6 m ở miệng hầm. Còn lại: câu "phế tích → hầm → phòng thí nghiệm, 20 giây" vẫn lia 59°/s lúc lướt sát phế tích và vài nhịp giật nhẹ (9 vi phạm mềm, 0 cứng); cùng tuyến **40 s thì sạch** (≤ 45°/s). Cú máy dài 30 s Eryndor → Xoáy Ốc → Kyoto ổn (1 vi phạm mềm 31°/s) nhưng khung giữa hành trình nhìn vào khoảng đất trống. Phương án agy đi qua cả "biển mây" rộng 460 m trong 12 s: bộ giải ghi chú "cần ~102 m/s, nên ~34 s" nhưng phương án vẫn xấu (154°/s). Hướng sửa tiếp (Đợt sau): tuyến cú máy dài tự kéo số giây đề nghị lên AI/anh thay vì nén.

**Giới hạn của khung nháp (Three.js), không phải lỗi đường bay:** chưa vẽ thác, cầu, nhà trong 8 làng, lòng hầm (trong hầm thấy trời) — các cảnh hồ/cầu, làng, hầm chấm bố cục thấp vì vắng chủ thể. Đường bay đã kiểm va chạm/che theo sổ bối cảnh đầy đủ (có cả các thứ đó).

## 11 câu tả cảnh (2 đường)

| # | Câu tả | Claude chat (MCP): công thức · cứng/mềm · thời gian | agy trong app: công thức · cứng/mềm · thời gian |
|---|---|---|---|
| s01 | Bay thấp từ cổng thành lướt qua mặt hồ rồi ngước lên đỉnh tháp, 8 s (câu mẫu 7.1) | lướt-vút / máy thấp / đẩy đối xứng · 0/0 · 4,0 s | lướt-vút / máy thấp / đẩy đối xứng · 0/0 · 41,7 s |
| s02 | Đền Kyoto hiện dần sau sườn đồi phong đỏ, 10 s | hé lộ / kéo lùi / vòng ôm · 0/0 · 4,5 s | hé lộ / lướt-vút / đi ngang · 0/0 · 31,5 s |
| s03 | Nhìn thẳng xuống Meru xoay chậm rồi hạ dần, 10 s | trên xuống / hé lộ / vòng ôm · 0/0 · 4,9 s | trên xuống / vòng ôm / đẩy đối xứng · 0/0 · 37,2 s |
| s04 | Lướt biển mây dưới Đảo Bay, vút lên theo thác, 12 s | lướt-vút / kéo lùi / đi ngang · 0/0 · 4,8 s | lướt-vút / cú dài / hé lộ · 0/3 · 34,6 s |
| s05 | Đi ngang bờ Hồ Nguồn, cầu gỗ tiền cảnh, thác phía xa, 8 s | đi ngang / lướt-vút / vòng ôm · 0/0 · 4,3 s | đi ngang / vòng ôm / lướt-vút · 0/0 · 34,8 s |
| s06 | Vòng ôm Làng Đá Cao Nguyên Eryndor, 12 s | vòng ôm / trên xuống / kéo lùi · 0/1 · 6,2 s | vòng ôm / cú dài / kéo lùi · 0/1 · 42,4 s |
| s07 | Phế tích Khu 9 → chui hầm → phòng thí nghiệm, 20 s | cú dài / hé lộ / máy thấp · 0/9 · 8,2 s | cú dài / vòng ôm / trên xuống · 0/2 · 86,3 s (hỏi lại 1 lần) |
| s08 | Cú dài Tháp Eryndor → Xoáy Ốc → Kyoto, 30 s | cú dài / kéo lùi / vòng ôm · 0/1 · 10,3 s | cú dài / vòng ôm / kéo lùi · 0/1 · 37,6 s |
| s09 | Dolly zoom Pháo Đài Dún Scáith khi bão tới, 6 s | dolly / đẩy đối xứng / máy thấp · 0/0 · 3,5 s | dolly / đẩy đối xứng / máy thấp · 0/0 · 27,4 s |
| s10 | Vòng ôm 360° quanh Tháp Đồng Hồ (dự án lẻ), 12 s | vòng ôm / dolly / máy thấp · 0/3 · 6,4 s | vòng ôm / kéo lùi / máy thấp · 0/3 · 39,9 s |
| s11 | Kéo lùi từ bánh răng lõi ra cả cỗ máy đang lắp (sa bàn), 10 s | kéo lùi / trên xuống / vòng ôm · 0/0 · 4,1 s | kéo lùi / dolly / vòng ôm · 0/0 · 35,7 s |

Trước khi sửa (vòng chấm đầu, đường MCP): 3 vi phạm cứng ("đồi che"), 20 "giật", 6 "lia quá nhanh" ngoài cú máy hầm — xem F31–F36.

## 2 tình huống anh hay gặp (phương án agy s01 lướt-vút lên pháo đài ven biển, bản debug)

| Tình huống | Kết quả |
|---|---|
| Kéo 1 điểm thành ghim | giải lại **1,5 s**, ghim giữ đúng toạ độ, 0 vi phạm cứng |
| Gõ sửa bằng lời "Bay chậm hơn và thấp hơn ở đoạn đầu, giữ nguyên điểm anh vừa kéo" | agy **29,6 s**, không phải hỏi lại, ghim giữ nguyên, 0 cứng |
| Đổi số giây cho khớp câu thoại 8 → 6,5 s | giải lại **1,8 s**, đúng **156 khung**, ghim giữ nguyên, 0 cứng |

## Tiêu chí 7.1–7.7 (thiết kế mục 7)

| # | Tiêu chí | Kết quả |
|---|---|---|
| 7.1 | Câu mẫu → 3 phương án khác công thức, đúng 8,0 s, 0 xuyên, 0 che, chân trời thẳng, chủ thể trong khung 100 %; cả đường chat lẫn ô trong app; cả `claude` và `agy` | ✅ đường chat (s01: 192 khung ×3, 0 xuyên, 0 che, 0 nghiêng, 100 %) · ✅ ô app với agy (41,7 s) · ⏳ **ô app với `claude` chờ anh đăng nhập Claude CLI** |
| 7.2 | Kéo 1 điểm → giải lại, điểm khác giữ, báo cáo cập nhật | ✅ 1,5 s (bảng trên; F29 1,6 s) |
| 7.3 | Dự án lẻ + sa bàn: vòng ôm, dolly zoom, không xuyên, clip theo thanh tua | ✅ s10 + s11 (0 cứng), clip `assemble` theo thanh tua trong clip nháp s1 |
| 7.4 | Đi qua đồ anh tự đặt → né | ✅ F26 (qua đỉnh tượng 56,7 m, 0 khung xuyên) |
| 7.5 | Xuất nháp: 2 clip đúng khung, depth đúng thang, hiện trong FilmForge, gắn được | ✅ 3 bộ ở trên (240/240, 240/240, 288/288), gắn 3 đoạn |
| 7.6 | Tệp đường bay vào `build_world_blend.py`, 1 khung Blender trùng 1 khung app | ✅ F11 + F29: khung 97 lệch 0,000 m, 0,000°, góc ngang trùng (cả roll 20,24°); GĐ5 không đổi phần chuyển khung |
| 7.7 | Test cũ xanh, Codex chưa cài thì app không lỗi | ✅ test ở bảng đầu; `flycam_ai_status` báo `codex.installed = false`, app chạy bình thường |

Ảnh khung Flycam trong app (GĐ3): [`gd5/app_flycam_world.png`](gd5/app_flycam_world.png), [`gd5/app_flycam_project.png`](gd5/app_flycam_project.png), [`gd5/app_flycam_mechanism.png`](gd5/app_flycam_mechanism.png).

## Chạy lại

Công cụ trong [`gd5/tools/`](gd5/tools/): `debug_app.ps1 -FreshDb` (mở bản debug cách ly, `target/debug/akunarch.exe`), `mcp_route.mjs` (đường chat qua server MCP), `app_route.mjs agy|claude` (ô trong app), `snap_route.py` + `sheet.py` (lưới 4 khung), `pin_route.mjs`, `export_route.mjs`. Các script đọc/ghi `scenes.json`, `*_results.json` cạnh chúng (bản gốc GĐ5: `gd5/gd5_*.json`). Test hồi quy GĐ5: `bin/scripts/tests/test_flycam_gd5.py`.
