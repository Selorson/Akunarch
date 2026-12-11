# Ledger: VN + Phim bộ

Ghi `Ruling: <quyết định> — <lý do> — <số đo>` mỗi khi làm lệch hoặc chốt thêm so với `vn_phim_design.md` / `implementation_plan.md`.

## Giai đoạn 0 · Bản mẫu giao diện (2026-12-11, anh duyệt theo mặc định)

Bản mẫu: `mockups/player.html`, `mockups/hologram.html`, `mockups/studio.html`; ảnh chụp trong `mockups/shots/`. Xem bằng server tĩnh `akunarch-mockups` (cổng 8766, gốc `E:\Akunarch`, khai ở `E:\Selorson-Ecosystem\.claude\launch.json`) vì trình duyệt trong app chỉ hiện `file://` dạng ảnh tĩnh.

- Ruling: Mã màu 7 nhân vật chốt: Okita `#ff4d5e`, Unikey `#ff8a3d`, Dona `#ffd23f`, Pha `#3fd9b0`, Arya `#3aa8ff`, Tom `#5b6cff`, Fiora `#b36bff` — anh duyệt mặc định; dùng cho bộ cast mặc định (Task 2.1), hologram, tên trên khung thoại — 7 màu cầu vồng theo mục 4 thiết kế.
- Ruling: Khung thoại giữ kiểu bản mẫu: nền mờ đen, viền đồng thau, góc trang trí bánh răng, bảng tên in màu nhân vật, phụ đề EN nghiêng dưới câu VI, menu nhanh 8 nút (Lưu, Tải, Lùi, Tự chạy, Tua, Nhật ký, Sơ đồ, Cài đặt) — anh duyệt mặc định — chữ tính theo `cqw` để co giãn đúng tỉ lệ 16:9.
- Ruling: Độ dày sọc quét hologram để chỉnh bằng uniform `uLines` (mặc định 90), không chốt cứng — anh duyệt mặc định — chỉnh được trên thanh trượt của `hologram.html`.
- Ruling: Thanh Thân thiết **không** hiện thường trực; chỉ hiện khi người chơi bấm, hoặc hiện ngắn ngay sau một lựa chọn có cộng/trừ thân thiết — anh duyệt mặc định — để khung hình gọn (Task 4.2).
- Ruling: Trạng thái câu trong Trường quay hiện bằng 3 nhãn `Nháp` / `Đã duyệt` / `Đã khóa 🔒` + chấm màu xám / lục / đồng thau; nút Đóng gói và Đẩy Nháp mờ khi kiểm tuyến còn lỗi; nhân vật chưa có mô hình hiện ô "chưa có mô hình" viền vàng — theo bản mẫu `studio.html` (Task 1.3, 2.5).
- Ruling: Hologram làm theo video mẫu anh quay trình xem của Tripo Studio (`F:\CastCam\Videos_Da_Quay\QuayManHinh_2026-12-11_12-21-07.mp4`, 13,8 s): thân lấy độ sáng từ chính texture mô hình nhuộm màu nhân vật (thấy được chi tiết áo, đai), viền sáng ở rìa, vòng quét sắc chạy dọc thân, hiệu ứng "hiện hình" (thân hiện dần từ chân lên kèm tia sáng chiếu vào), nền mưa ký tự tùy chọn — hiệu ứng này là shader trong trình xem web của Tripo, **không** xuất kèm tệp `.glb` được, nên tự viết shader — mô hình thử: `projects/pha/clockwork/pha_v2_1m.glb` (55 MB, 1,09 triệu đỉnh, chưa nén).
- Ruling: Mưa ký tự nền dùng ký tự cổ ngữ tự sinh (nét ngẫu nhiên trên lưới 3×3), không dùng chữ Latin/katakana kiểu "Matrix" — tránh chép nhận diện của tác phẩm khác (mục 2 thiết kế).
- Ruling: Hologram vẽ mặt trước (`FrontSide`) thay vì hai mặt; quầng mờ lo phần viền ngoài — áo nhiều lớp của Pha cộng sáng hai mặt làm thân trắng chói, mất chi tiết — đo trên `pha_v2_1m.glb` (1,09 triệu đỉnh) ở bản mẫu.
- Ruling: Shader nhận thêm uniform `uMap` (texture gốc), `uDetail`, `uLineArt` (nét viền từ đạo hàm độ sáng, cần `extensions.derivatives`), `uRing`, `uRevealY`, `uHeight`; `createHologramMaterial(colorHex, map?)` lấy `map` từ vật liệu gốc, mô hình không có texture thì rơi về độ sáng đều — bản gốc cho Task 2.5 / 4.3, test Task 2.5 kiểm thêm uniform `uMap`.
- Ruling: Mô hình Tripo `pha_v2_1m.glb` nhìn theo trục +X, khi nạp lên sân khấu phải xoay `-90°` quanh trục Y — thấy khi dựng bản mẫu — Task 2.5 ghi hướng mặt vào dữ liệu cast hoặc chuẩn hóa lúc nhập kho.
- Ruling: Anh chê bản đầu "gắt, rườm rà, nhiều nét rối" → hologram đổi sang kiểu **đục màu sữa** như Tripo: `NormalBlending` + `depthWrite: true` (chỉ một lớp mặt ngoài, áo trong không lộ), thân `mix(màu×0,35 → màu pha trắng 55 %)` theo độ sáng texture nên rõ mặt mũi, bỏ nét viền (`uLineArt = 0`), sọc quét chỉ còn 8 %; mặc định: độ đục 0,72, viền sáng mũ 2,5, vòng quét 0,8, nhấp nháy 0,12, nhiễu sóng 0,08 — anh nhận xét 2026-12-11 — thay cho dòng "cộng sáng" bên trên.

## Giai đoạn 2 · Bộ máy VN v2 + Trường quay (2026-12-11)

- Ruling: Task 2.1 thêm trường `legacy_voice_path` cho câu v2 để giữ `voice_vi_path` v1 (kế hoạch chỉ ghi "giữ dạng legacy + ghi chú") — không mất giọng cũ khi nâng cấp — nếu sai: thêm 1 trường thừa, xóa dễ.
- Ruling: `VnCastMember` có thêm `model_yaw_deg` (độ, quanh trục Y) — giải dòng GĐ0 "Tripo nhìn theo +X, phải xoay -90°" bằng dữ liệu cast thay vì sửa tệp kho — nếu sai: Trường quay hiện mô hình quay ngang, anh chỉnh số trong cast.
- Ruling: Tập v1 nằm ở 2 chỗ đều đọc được: `projects/<bộ>/vn/episodes/<slug>.json` còn là v1, hoặc dự án cũ `projects/<slug>/stage_vn/episode.json`; chương để `0` (v1 không ghi chương), anh sửa trong Trường quay. Sao lưu `<slug>.v1.bak.json` chỉ khi ghi đè tệp v1 trong `episodes/`; tệp dự án cũ không bị đụng nên không cần sao lưu — kế hoạch không nói tệp v1 nằm đâu.
- Ruling: `vn2_series_get` khi bộ chưa có tệp trả bộ mặc định (7 nhân vật, tuyến `chinh`) mà **không** ghi đĩa; lưu tập đầu tiên mới tạo `series.json` và tự thêm tập vào tuyến — tránh rác khi chỉ mở xem.
- Ruling: AI (`mcp:*`) gửi kèm `status` trong câu thoại thì bị bỏ qua (giữ trạng thái cũ, câu mới luôn `nhap`); lưu cả tập qua MCP mà bỏ mất câu `khoa` cũng bị từ chối bằng câu khóa — để không lách luật khóa bằng `vn2_episode_save`.
- Ruling: Task 2.2 thêm 2 mã ngoài danh sách: `milestone_unknown` (cảnh báo, câu gắn mốc không có trong canon chương — hay gặp khi gõ nhầm mã) và `prose` (dùng lại bộ soát Rule #36/#34 của v1: lỗi chặn → `error`, gợi ý → `warning`) — luật Rule #36 vẫn phải chặn đóng gói như v1 — nếu sai: bỏ 2 nhánh trong `vn_lint.rs`.
- Ruling: Kiểm tuyến bỏ qua người nói rỗng (câu dẫn cảnh), nhưng kiểm cả `cast_id` của nhân vật trên sân khấu dưới mã `speaker_missing`; `voice_missing` không báo câu còn giọng v1 (`legacy_voice_path`); gặp `milestone_order` thì dừng nhánh đó để không báo dây chuyền thêm `milestone_missing`.
