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
