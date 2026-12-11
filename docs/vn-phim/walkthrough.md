# Nghiệm thu: VN + Phim bộ

## Giai đoạn 0 · Bản mẫu giao diện (2026-12-11) — anh duyệt

- `mockups/player.html` (6 màn), `mockups/studio.html`, `mockups/hologram.html`; ảnh trong `mockups/shots/`.
- Anh duyệt 4 điểm theo mặc định; hologram làm lại 2 lượt theo video Tripo anh quay (bản cuối: đục màu sữa, rõ mặt, bỏ nét viền). Chi tiết: `ledger.md`.

## Giai đoạn 1 · Kho cảnh + luật khóa + cổng MCP nền (2026-12-11)

### Commit (máy nhà, chưa push)

| Commit | Nội dung |
|---|---|
| `8a9accb` | Task 1.1 · bảng `scene_library` + `edit_log`, luật khóa ở lõi Rust |
| `3880465` | Task 1.2 · 6 lệnh IPC `scene_library_*` + hộp thư `library/inbox/` |
| `4a7d12a` | Task 1.3 · tab **08 · Kho cảnh** (F9) + `lib/sceneLibrary.ts` |
| `fb87d54` | Task 1.4 · 4 tool MCP `scene_list / scene_import / scene_update / scene_import_inbox` |
| `fc7087a` | Sửa 5 lỗi từ `/code-review` |
| `1242b86` | Sửa lỗi thấy khi chạy app thật: media trong `library/` không xem thử được |

### Kiểm thử

- `cargo test --lib`: **121 đạt**, 0 hỏng (13 test mới trong `scene_library`, 1 trong `media_protocol`).
- UI `npm test`: **68 đạt**; `npm run check`: 0 lỗi, 0 cảnh báo.
- MCP `npm test`: **53 đạt**, 1 bỏ qua (test sống cần app), 0 hỏng.

### Luật khóa (đã kiểm trên app thật)

Bản debug cách ly (`AKUNARCH_DATA_DIR`, `AKUNARCH_PROJECTS_DIR` trỏ vào `%TEMP%\akunarch-khocanh-debug`, không đụng DB sống hay `E:\Akunarch\library`), gọi đúng lệnh IPC qua CDP 9241:

| Thử | Kết quả |
|---|---|
| AI (`mcp:claude-code`) sửa mục `khoa` | Từ chối: `Mục đang khóa, anh mở khóa trong app mới sửa được.` |
| AI sửa mục `duyet` | Sửa được, mục tự về `nhap` |
| AI đổi trạng thái | Từ chối: `AI không được đổi trạng thái duyệt; anh duyệt/khóa trong app.` |
| Hộp thư: 1 clip thật + 1 thư mục thiếu `meta.json` | Nhập 1 (clip 6,8 MB, 13,8 s), báo `thieu-meta: Thiếu meta.json.` |
| Lọc chương 6 trong tab Kho cảnh | 2 / 5 mục |

Ảnh: `screenshots/kho-canh-01-luoi.png`, `kho-canh-02-clip.png`, `kho-canh-03-loc-chuong.png`.

### Code review (`/code-review`, mức medium) — 5 lỗi, đã sửa cả 5

1. Ô lọc Chương (`type=number`) gọi `.trim()` trên số → sập lưới khi gõ số.
2. Đổi trạng thái / tải lại làm mất chữ đang sửa chưa lưu.
3. Bỏ trống chương không được mà vẫn báo đã lưu → thêm cờ `clear_chapter`.
4. Hộp thư: một thư mục không dời được thì cả lượt dừng → giờ báo và đi tiếp.
5. Hộp thư có thể nhập clip FilmForge đang ghi dở → tệp mới đổi < 10 giây để lượt sau.

Thêm 1 lỗi thấy khi chạy app thật (review không bắt được): `library/` chưa nằm trong danh sách thư mục giao thức `akunmedia` được phục vụ, nên ảnh/clip hiện ô vỡ.

### Điều cần biết / để sau

- Luật khóa tin tham số `actor` của lệnh IPC: cổng MCP luôn gửi `mcp:<tên>` và chặn `app`/rỗng, nhưng ai gọi thẳng IPC qua CDP (không qua akunarch-mcp) vẫn tự xưng `app` được. Cổng CDP chỉ mở trên máy, không bật `--remote-allow-origins`.
- `.mov`/`.mkv` nhập được vào kho nhưng chưa xem thử được (giao thức `akunmedia` chưa phục vụ 2 đuôi này, WebView2 cũng không chắc phát được).
- FilmForge (GĐ5) khi nộp hộp thư nên ghi tệp media trước, `meta.json` sau cùng.
- Bản cài `%LOCALAPPDATA%\Akunarch\akunarch.exe` chưa có tab Kho cảnh (không hot-swap theo `HOAN_THIEN_PHAN_MEM.md`).

## Giai đoạn 2 · Bộ máy VN v2 + Trường quay (2026-12-11)

### Commit (máy nhà, chưa push, không hot-swap)

| Commit | Nội dung |
|---|---|
| `cddd3d7` | Task 2.1 · định dạng v2 (`vn_v2.rs`) + nâng cấp v1 + 6 lệnh `vn2_*`, luật khóa theo từng câu |
| `63d8c99` | Task 2.2 · kiểm tuyến (`vn_lint.rs`), lệnh `vn2_lint` |
| `bb63f5c` | Task 2.3 · đóng gói v2 (`vn_pack.rs`), lệnh `vn2_pack` |
| `73b714a` | Task 2.4 · lõi chơi `lib/vn/engine.ts` + fixture `vn_ep_mau.json` (chép sang Selorson ở Task 4.2) |
| `7ac0d23` | Task 2.5 · Trường quay v2, sân khấu 3D, `lib/vn/hologram.ts` |
| `75bfe4a` | Task 2.6 · 9 tool MCP `vn_*` |
| `71d3f79` | Sửa 4 lỗi từ `/code-review` |

### Kiểm thử

- `cargo test --lib`: **148 đạt**, 0 hỏng (27 test mới: `vn_v2` 8, `vn_lint` 16, `vn_pack` 3).
- UI `npm test`: **79 đạt** (lõi chơi 4, hologram 3, hàm Trường quay 4); `npm run check`: 0 lỗi, 0 cảnh báo.
- MCP `npm test`: **59 đạt**, 1 bỏ qua (test sống cần app), 0 hỏng (6 test mới + danh sách 38 tool).

### Chạy app thật (bản debug cách ly)

`AKUNARCH_DATA_DIR` (DB chép) + `AKUNARCH_PROJECTS_DIR` trỏ vào `%TEMP%\akunarch-vn2-debug` (Kho cảnh nằm ở `library/` cạnh đó), WebView2 riêng, CDP 9241. Không đụng DB sống, `E:\Akunarch\projects` hay `E:\Akunarch\library`.

| Thử | Kết quả |
|---|---|
| Dựng bộ mẫu `akunalia` / tập `tap-mau` chương 6: 6 câu, 1 mốc M1, 1 lựa chọn (Pha +2 / −2), 1 kết xấu, 1 kết thật; gắn `pha_v2_1m.glb` (xoay −90°) | Kiểm tuyến 0 lỗi, 6 cảnh báo chưa lồng giọng |
| AI (`mcp:claude-code`) sửa câu `khoa` qua IPC | Từ chối: `Mục đang khóa, anh mở khóa trong app mới sửa được.` |
| Câu n2: Pha giữa sân khấu, bật hologram | Pha hiện dần từ chân lên, thân đục màu lục ngọc, vòng quét chạy dọc (`screenshots/vn2-02-hologram-pha.png`) |
| Câu n4: Fiora (chưa có mô hình) + Pha hologram | Ô "chưa có mô hình" viền vàng ở chỗ trái, không hình giả (`vn2-03-chua-co-mo-hinh.png`) |
| Xem thử chơi: Tiếp → chọn "Mình tin cậu. Đi thôi." | Sang n3, thân thiết Pha = 2 (`vn2-04-xem-thu-choi.png`) |
| Đóng gói thật (ffmpeg + gltf-transform) | Zip 151 KB (ảnh nền webp); mô hình Pha phát theo cảnh 6,11 MB meshopt |
| Sửa mốc chưa lưu rồi Duyệt 1 câu; đổi nhanh 3D → Clip → 3D | Mốc đang sửa còn nguyên; sân khấu vẫn dựng lại đúng (sau khi sửa lỗi review) |

Ảnh: `screenshots/vn2-01-truong-quay.png` … `vn2-04-xem-thu-choi.png` (thư mục `screenshots/` không vào git).

### Review Focus của kế hoạch

1. Sửa chữ sau khi lồng giọng → `voice_stale` (test `edit_text_marks_voice_stale`), đóng gói bỏ giọng (`pack_drops_stale_voice`).
2. Nhánh vòng lại → kiểm tuyến dừng, đúng 1 `milestone_missing` (`cycle_terminates`).
3. Mục kho xóa / tệp mất → `asset_missing` (`asset_missing_and_not_approved`), đóng gói bị chặn (`pack_refuses_on_lint_error`).
4. Mở tập v1 → nâng v2; lần lưu đầu sao lưu `<slug>.v1.bak.json`, lần sau không đè (`first_save_of_v1_backs_up_original`).
5. Ô lưu có câu đã bị xóa → về mốc canon gần nhất đã thấy, không có thì đầu tập, kèm thông báo (test lõi chơi `resume`).

### Code review (`/code-review`, mức medium) — 4 lỗi, đã sửa cả 4

1. AI gọi `vn_episode_save` thiếu `nodes` (chỉ đổi tên tập) → xóa sạch mọi câu chưa khóa. Giờ câu không gửi thì giữ nguyên; xóa chỉ bằng `vn_node_delete` (test `mcp_episode_save_without_nodes_keeps_draft_nodes` đỏ → xanh).
2. Sân khấu 3D bị tắt (đổi sang câu Clip / đóng tab) đúng lúc đang dựng → giữ lease, canvas kẹt trong khung cũ, lần sau sân khấu trống.
3. Nút "Lưu tập" gửi cả danh sách câu đã nạp từ trước → đè mất câu AI vừa thêm qua MCP. Giờ lấy câu mới nhất trên đĩa, chỉ đè phần thông tin tập.
4. Lưu / Duyệt / Khóa một câu làm mất chỉnh sửa chưa lưu ở cột trái (mốc canon, dàn nhân vật, thông tin tập).

Lỗi 2–4 là giao diện Svelte, chưa có bộ test thành phần: kiểm bằng `npm run check` + bấm lại trên bản debug (dòng cuối bảng trên).

### Điều cần biết / để sau

- `vn_push_draft` + nút "Đẩy Nháp Selorson" chờ GĐ4 (Selorson chưa có chỗ nhận gói v2).
- Khung sân khấu nhỏ (351 px) vẽ siêu mẫu ×2; muốn soi kỹ hologram thì bấm ⤢.
- Nạp `pha_v2_1m.glb` gốc (55 MB) vào sân khấu mất vài giây; bản điện thoại dùng bản meshopt 6,11 MB trong gói.
- Luật khóa vẫn tin tham số `actor` của IPC như GĐ1 (gọi thẳng CDP tự xưng `app` được).
- Bản cài `%LOCALAPPDATA%\Akunarch\akunarch.exe` chưa có Trường quay v2 (không hot-swap).
