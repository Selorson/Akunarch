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

## Giai đoạn 3 · Phòng giọng OmniVoice (2026-12-11)

### Commit (máy nhà, chưa push, không hot-swap)

| Commit | Nội dung |
|---|---|
| `ec80f66` | Task 3.1 · hồ sơ giọng (`voice_room.rs`, `projects/<bộ>/vn/voices.json`), lệnh `voice_profiles_get` / `voice_profile_save`, luật khóa như Kho cảnh |
| `08dff23` | Task 3.2 (lõi) · mode `tts_omnivoice` trong hàng GPU, `voice_enqueue_lines` + `voice_preview`, job xong nhập kho (`voice`, nguồn `akunarch-voice`) và gắn `voice_scene_id` + `voice_text_hash`; script TTS thêm `--engine omnivoice` |
| `0ef5500` | Task 3.2 (giao diện + MCP) · Phòng giọng, nút Lồng câu này / Làm lại giọng / Lồng cả tập / Duyệt giọng, tool `voice_profiles_get` + `voice_enqueue_lines` |
| (commit này) | Sửa 1 lỗi từ `/code-review` + nghiệm thu |

### Kiểm thử

- `cargo test --lib`: **157 đạt**, 0 hỏng (9 test mới trong `voice_room`: luật khóa hồ sơ, cần giọng mẫu loại `voice`, tốc độ sai, từ chối hồ sơ chưa khóa / câu khóa / nhân vật chưa có hồ sơ, job xong gắn giọng + băm chữ, kiểm lại luật lúc job chạy, nghe thử không gắn câu, Làm lại đổi seed, sửa chữ sau khi lồng → `voice_stale`).
- UI `npm test`: **84 đạt** (5 test mới `vn-voice`); `npm run check`: 0 lỗi, 0 cảnh báo.
- MCP `npm test`: **62 đạt**, 1 bỏ qua (test sống cần app), 0 hỏng (3 test mới + danh sách 40 tool).
- Python `tests/test_synthesize_omnivoice.py`: **4 đạt** (đối số OmniVoice từ hồ sơ, EN giữ cách cũ, `--engine omnivoice` đưa câu VI qua OmniVoice, mặc định VI vẫn đi VieNeu).
- Một lần chạy toàn bộ có test Colab `colab_audit_probe_shutting_down…` hỏng do giả máy chủ HTTP chậm khi chạy song song đông; chạy riêng 2/2 đạt, chạy lại toàn bộ đạt. Không liên quan GĐ3.

### Chạy app thật (bản debug cách ly)

`AKUNARCH_DATA_DIR` (DB chép) + `AKUNARCH_PROJECTS_DIR` trỏ vào `%TEMP%\akunarch-giong-debug` (chép từ dữ liệu mẫu GĐ2; Kho cảnh ở `library/` cạnh đó), WebView2 riêng, CDP 9241. Không đụng DB sống, `E:\Akunarch\projects` hay `E:\Akunarch\library`. **Không chạy OmniVoice thật**: hàng GPU giữ 0 job `tts_omnivoice` suốt buổi thử; nút Nghe thử / Lồng câu này / Lồng cả tập không bấm.

| Thử | Kết quả |
|---|---|
| Nạp giọng mẫu thử (tệp `.wav` câm 1 giây) vào Kho cảnh | Mục `voice` mới, chọn được trong Phòng giọng, phát được |
| AI (`mcp:claude-code`) tạo hồ sơ Pha gửi kèm `khoa` | Lưu thành `nhap` |
| AI xếp lồng câu n2 khi hồ sơ chưa khóa | Từ chối: `Câu n2: hồ sơ giọng 'vp_pha' của 'pha' chưa chốt; anh khóa nó trong Phòng giọng rồi mới lồng.` |
| Anh khóa hồ sơ; AI sửa tốc độ | Từ chối: `Mục đang khóa, anh mở khóa trong app mới sửa được.` |
| AI xếp n2 + n4 (Fiora chưa có hồ sơ) | Từ chối cả lượt: `Câu n4: nhân vật 'fiora' chưa có hồ sơ giọng.` (không xếp n2) |
| AI xếp câu n1 (đang khóa) | Từ chối: `Câu n1 đang khóa, anh mở khóa rồi mới lồng lại được.` |
| Lưu hồ sơ trỏ giọng mẫu không có | Từ chối: `Không có mục kho 'sc_khongco' làm giọng mẫu.` |
| Trường quay: câu n2 (Pha) | Khối "Giọng · Chưa lồng giọng", nút "Lồng câu này" bật (`screenshots/giong-01-truong-quay-n2.png`) |
| Câu n4 (Fiora) / n5 (dẫn cảnh) | Nút mờ, lý do: "fiora chưa có hồ sơ giọng." / "Câu dẫn cảnh chưa có người nói." (`giong-02-fiora-chua-ho-so.png`) |
| Phòng giọng: 7 nhân vật theo màu, hồ sơ Pha "Đã khóa 🔒" | `giong-03-phong-giong.png`, `giong-04-ho-so-pha-khoa.png` |
| Bấm Mở khóa → về Trường quay → bấm Chốt lại | Nút lồng n3 mờ với lý do "Hồ sơ vp_pha chưa chốt"; chốt lại hiện "Đã chốt giọng Hokabe Pha." |

### Review Focus của kế hoạch

1. Sửa chữ câu thoại sau khi đã lồng giọng → `voice_stale` (test `edit_after_voice_is_stale` dùng đúng kiểm tuyến của GĐ2); đóng gói bỏ giọng đó đã có từ GĐ2 (`pack_drops_stale_voice`). Chữ sửa trong lúc job đang chạy: băm theo chữ đã lồng nên báo lỗi thời ngay.

### Code review (`/code-review`, mức medium) — 1 lỗi, đã sửa

1. Job lồng tiếng xong đúng lúc anh đang sửa dở câu đó: Trường quay giữ lại bản sửa dở kèm trường giọng cũ (rỗng), bấm "Lưu câu" sẽ gỡ mất giọng vừa gắn. Giờ giữ chữ đang sửa nhưng lấy giọng + trạng thái mới trên đĩa (test `keepDraftAfterVoice` đỏ → xanh).

### Điều cần biết / để sau

- **Chưa chạy OmniVoice thật lần nào** với `--engine omnivoice` (tiếng Việt, nhái giọng, `speed`, `seed`): chưa đo giờ / VRAM. Lần đầu anh bấm "Nghe thử" là lần thử thật đầu tiên; hỏng thì lỗi hiện ở thẻ job và thông báo.
- Hàng GPU tự chạy job ngay khi xếp (lần lượt, nhường khi ComfyUI riêng `:8189` bật): bấm "Lồng cả tập" là bắt đầu chạy, không có bước bấm thêm.
- "Làm lại giọng" cộng một số ngẫu nhiên vào seed; seed đã chốt trong hồ sơ không đổi. Bản đọc lại giống hệt bản cũ thì kho trả lại đúng mục cũ (trùng sha256).
- Giọng mới gắn vào câu `duyet` làm câu về `nhap`; nút "Duyệt giọng" duyệt mục giọng trong Kho cảnh (FilmForge chỉ đọc mục `duyet`/`khoa`).
- Đóng Trường quay (đổi tab) khi job còn chờ thì lúc job xong tập không tự tải lại; mở lại tập là thấy giọng.
- Luật khóa vẫn tin tham số `actor` của IPC như GĐ1–2; riêng job lồng tiếng thì luật kiểm lại lúc chạy nên xếp tay qua `gpu_enqueue` cũng không lách được.
- Bản cài `%LOCALAPPDATA%\Akunarch\akunarch.exe` chưa có Phòng giọng (không hot-swap). Thư mục thử `%TEMP%\akunarch-giong-debug` để lại, xóa lúc nào cũng được.

## Giai đoạn 4 · Selorson: trình chơi VN (2026-12-11)

### Commit (máy nhà, chưa push, không hot-swap)

Selorson tách 2 repo, làm trên nhánh `feature/vn-player` (backend: `qa` trùng `main` nên tách từ đó; frontend tách từ `main` vì `qa` chậm 2 commit bản phát hành).

| Repo | Commit | Nội dung |
|---|---|---|
| backend-v3 | `71fcae0` | Task 4.1 · migration `20261211000001_vn_player` (`vn_series`, `vn_episodes`, `vn_saves`), `POST /admin/vn/episodes` (đọc gói zip v2, kiểm sha256 tệp streamed, luôn Nháp), xem trước + duyệt, `/vn/*` công khai, ô lưu theo tài khoản, nối 🚀 Alpha (R2) |
| Akunarch | `bb408e6` | Task 4.1 · `vn_push_draft` (dời từ GĐ2): lệnh `vn2_push_draft`, nút "↑ Đẩy Nháp Selorson" trong Trường quay v2, tool MCP |
| frontend-v3 | `a916c1a` | Task 4.2 · trình chơi `/vn`, `/vn/[slug]`, `/admin/vn`, nút "🎮 Xem bản VN" trong trang chương |
| frontend-v3 | `e4b71a7` | Task 4.3 · tải chương về máy (Android + desktop), kiểm sha256 |
| frontend-v3 | `8a08df1` | Sửa 5 lỗi từ `/code-review` |
| Akunarch | (commit này) | Ledger + nghiệm thu GĐ4 |

### Kiểm thử

- Backend `cargo test`: lib **89 đạt** (mới: bộ đọc zip Deflate + CRC, gắn URL manifest, luật mã tập, `split_vn_for_alpha`), `api_tests` **31 đạt**, `vn_api_tests` **6 đạt** (luôn Nháp kể cả đẩy lại tập đã duyệt; sai sha256 tệp streamed → 400, không ghi DB; chỉ admin; công khai không thấy Nháp kể cả khi bộ đã duyệt mà tập chưa; ô lưu A không đọc được bằng B; ô 10 / −1 → 400; `state_json` 65 KB → 413; tập không có → 404). Không cảnh báo biên dịch.
- Frontend `npm run test:runtime`: **130 đạt** (mới: `vn-engine` 4 chép từ Akunarch, `vn-player` 13, `vn-offline` 4); `npm run check`: 0 lỗi, 0 cảnh báo.
- Akunarch: `cargo test --lib` **159 đạt** (+2: thân request đẩy VN, phản hồi không ở Nháp thì báo lỗi); UI `npm test` **84 đạt**, `npm run check` sạch; MCP `npm test` **63 đạt**, 1 bỏ qua (danh sách 41 tool).
- Trước khi làm: `world-map.test.mjs` của frontend hỏng sẵn vì thư mục rỗng `static/world/models` (không thuộc git, có từ 05/12) — em xóa thư mục rỗng đó.

### Chạy thật (cách ly)

Backend chạy cổng 8001 trên **DB test** `selorson_v3_test`, `local-media` trong thư mục tạm của phiên, chế độ Desktop Local; frontend là bản build SPA desktop phục vụ tĩnh (dev server SvelteKit đang hỏng sẵn ở mọi chế độ: `hooks.server.ts` → `paraglide/server.js` → `node:async_hooks` không nạp được trên vite 8 — không liên quan VN, để sau). Không đụng DB Beta `selorson_v3`, `%LOCALAPPDATA%\Selorson Admin`, Neon hay R2.

| Thử | Kết quả |
|---|---|
| Đẩy gói thật `tap-mau` của GĐ2 (zip 161 KB + mô hình Pha meshopt 6,1 MB) qua `POST /admin/vn/episodes` | Nhận vào Nháp; công khai 404; duyệt bộ + tập → 200 |
| `/vn` | Danh sách bộ Akunalia, 7 nhân vật theo màu, tập theo chương |
| Chơi `tap-mau` | Ảnh nền lấy từ gói zip, chữ chạy, bảng tên màu nhân vật; câu n2: Pha **hologram** lục ngọc giữa sân khấu + nhãn "hologram" + 2 lựa chọn (`screenshots/selorson-vn-01-hologram-lua-chon.jpg`) |
| Chọn "Mình tin cậu" | Pha bản thường ở câu kế; HUD, nút ♥ → Thân thiết Pha 2 (`selorson-vn-02-hud-than-thiet.jpg`) |
| Nhật ký / Sơ đồ / Thư viện | Nhật ký có dòng "◆ Bạn chọn … · Thân thiết Pha +2"; sơ đồ mốc M1 1/1, chỗ đang đứng, nhánh chưa mở (`selorson-vn-03-so-do-tuyen.jpg`); Thư viện 1/1, thành tích 3 mục |
| Gói thử `tap-clip`: câu 1 clip thật, câu 2 clip bị xóa sau khi đẩy (404), câu 3 chữ | Clip 1 phát; câu 2 hiện "Clip cảnh này chưa tải được…", chơi tiếp tới câu 3 và kết |
| Đăng nhập tài khoản thử, Lưu ô 03 | Ô lên tài khoản (`GET /vn/saves/tap-mau` thấy slot 2, câu n2); xóa ô trên máy rồi mở lại → ô 03 kéo về từ tài khoản, Tải ô → về đúng n2 |
| Bản web | Nút "Tải về chơi không cần mạng" ẩn đúng; băm sha256 gói + mô hình do backend phục vụ khớp manifest; Cache Storage dùng được |
| Sau sửa review | Nạp ô lưu rồi đi tiếp: Nhật ký chỉ cho "›" ở câu có bước lùi thật; mở "Tải ô lưu" ở màn tiêu đề rồi đóng → ô tự lưu giữ nguyên |

Lỗi thấy khi chạy thật và đã sửa: tiêu đề serif vỡ dấu tiếng Việt ("Sơ đồ` tuyê´n") vì Selorson chưa nạp Cormorant Garamond → nạp trên trang VN, dự phòng `Noto Serif` / `Times New Roman`.

### Review Focus của kế hoạch

3. Mục kho mất / clip lỗi: trình chơi hiện ảnh gần nhất hoặc chỉ chữ, không sập (test `clip 404 khi tải trước…` + chạy thật `tap-clip`).
5. Ô lưu cũ mà tập đã đổi: `resume` về mốc canon gần nhất kèm thông báo (test `ô lưu cũ mà tập đã đổi…` qua ô lưu trên máy).

### Code review (`/code-review`, mức medium) — 5 lỗi, đã sửa cả 5

1. Nạp ô lưu rồi đi tiếp: bước lùi ghi sai vị trí → "›" trong Nhật ký nhảy nhầm câu (hàm `withSnapshot`, test đỏ → xanh).
2. "Tải ô lưu" ở màn tiêu đề gọi chơi lại từ đầu → đè mất ô tự lưu "Chơi tiếp".
3. Trang `/vn/[slug]` không bỏ kết quả lượt tải cũ: admin mở tab Xem trước, trạng thái admin về muộn → lượt đầu 404 có thể đè lên bản Nháp đã tải.
4. Clip tải trước hỏng do mạng chập chờn bị bỏ qua mãi → giờ chỉ 30 giây (test đỏ → xanh).
5. Tải về máy xong giữa lúc chơi làm dựng lại trình chơi về màn tiêu đề.

### Điều cần biết / để sau

- **Chưa đẩy Alpha/R2 thật.** Muốn VN lên bản web: thêm `R2_*` vào `backend.production.env`, bật CORS cho bucket R2 (trình chơi `fetch` gói zip + thử `Range` clip từ `selorson-frontend-v3.pages.dev`), rồi bấm 🚀 với phần Showcase (VN đi theo `sync_vn`, mặc định theo Showcase).
- **Chưa bấm thử trên Android / bản Tauri thật** nút tải về máy (bản cài chưa hot-swap); đã kiểm bằng test + Cache Storage/sha256 trên trình duyệt.
- **Chưa thử `vn_push_draft` / nút Đẩy Nháp từ Akunarch.exe thật** sang Selorson Beta: lần đầu anh bấm (cần Selorson Admin đang mở, gói chỉ đọc được trong `E:\Akunarch`) là lần thật đầu tiên; cổng nhận đã chạy thật bằng gói `tap-mau`.
- Lần đầu bản Selorson mới kết nối DB sẽ tự tạo 3 bảng VN (Beta lẫn Neon lúc bấm 🚀).
- Chữ giao diện trình chơi chỉ tiếng Việt (chưa qua paraglide); phụ đề EN câu thoại bật/tắt được.
- `VNScenePlayer.svelte` (thế giới mở) giữ nguyên; bộ giải zip của trình chơi mới là bản riêng.
- Dev server SvelteKit của frontend hỏng sẵn (`node:async_hooks`), nên chạy thử bằng bản build.
- Postgres em bật để chạy test, xong đã tắt lại; DB test còn tài khoản/tập thử (bị xóa sạch mỗi lần chạy test).

## Giai đoạn 5 · FilmForge: tập phim + cổng MCP (2026-12-11)

### Commit (máy nhà, chưa push, không hot-swap)

| Repo | Commit | Nội dung |
|---|---|---|
| FilmForge | `812f90f` | Task 5.1 · `episode.rs`: tập phim, Kho cảnh Akunarch chỉ đọc, nộp clip qua hộp thư, tự ghép giới thiệu tập sau, cảnh báo ±30 % |
| FilmForge | `7f43454` | Task 5.2 · `episode_export.rs`: xuất 1080p24 CRF 16, hạ nhạc khi có thoại, −14 LUFS, `.vtt` VI/EN, 9:16, hàng đợi nền chạy tiếp được |
| Selorson backend-v3 (`feature/vn-player`) | `dbec5c4` | Task 5.3 · `POST /admin/videos/local-file` (chép tệp phim theo luồng, luôn Nháp), 🚀 Alpha bỏ qua `videos-beta/` |
| FilmForge | `a84e572` | Task 5.3 · `episode_publish.rs` (link YouTube Nháp, tệp Beta), hộp thoại 🎬 Tập phim, `mcp/filmforge-mcp` |
| FilmForge | `ce49910` | Sửa 4 lỗi từ `/code-review` |
| Akunarch | (commit này) | Ledger + nghiệm thu GĐ5 |

### Kiểm thử

- Trước khi làm: FilmForge `cargo test` toàn bộ xanh (mốc).
- FilmForge `cargo test`: lib **22 đạt**, 2 bỏ qua (máy thật); mọi bộ tích hợp cũ vẫn xanh. Mới: `reads_library_readonly`, `inbox_meta_matches_akunarch_schema`, `auto_preview_from_next_episode`, `total_duration_warns_outside_30_percent`, `create_save_load_roundtrip_and_shared_parts`, `export_args_1080p24_crf16`, `ducking_filter_present_when_dialogue`, `vtt_formats_timestamps`, `resume_skips_done_parts`, `resolve_maps_library_and_project_and_reports_all_missing`, `youtube_links_valid` (9 dạng link), `youtube_links_invalid` (10 dạng, có `youtube.com.gia.vn`, Vimeo, đường dẫn tệp), `draft_body_is_always_draft`, `response_must_stay_draft`, + 3 test sau review. Mỗi test viết trước, chạy đỏ rồi mới cài đặt.
- Máy thật (bỏ qua mặc định): đọc `akunarch.db` đang dùng ở chế độ chỉ đọc (kho hiện 0 mục đã duyệt, lệnh ghi bị từ chối); ffmpeg thật với 2 clip lavfi + 1 câu thoại + nhạc nền → 1920×1080, 24 khung/giây, 5,5 s, có tiếng, 1,6 s CPU, 9:16 ra 1080×1920, chạy lại bỏ qua 4/4 bước; độ ồn −14,8 LUFS (clip quá ngắn).
- `npm run check` FilmForge: 0 lỗi, 0 cảnh báo.
- `filmforge-mcp` `npm test`: **13 đạt** (giả `invoke`: mọi lệnh ghi xưng `mcp:`, chặn actor `app`/rỗng, `parts` phải là mảng, `episode_patch` gỡ trường lạ, lỗi link YouTube trả nguyên văn, cổng 9242, không tự tắt app đang mở, gọi được khi không có `withGlobalTauri`); server stdio liệt kê đủ 10 tool.
- Selorson backend `cargo test` (Postgres bật tạm, DB `_test`): lib **90 đạt**, `api_tests` 31, `vn_api_tests` 6, `video_beta_tests` **2 đạt** (tệp 3 MB chép nhiều khúc khớp sha256, luôn Nháp dù gửi `is_active: true`, gửi lại kèm `video_id` sửa đúng mục, URL phát được kèm `Range` → 206; chặn người không phải admin, đuôi `.txt`, tệp ngoài vùng Studio → 403, tệp không có). Test API viết trước nhưng chạy sau khi có handler vì lúc đó Postgres đang tắt; lần chạy đầu đỏ thật (URL rơi về `general/`) và được sửa.

### Chạy app thật (bản debug + vite, cổng CDP 9242, điều khiển qua hàm của `filmforge-mcp`)

| Thử | Kết quả |
|---|---|
| Tạo `tap-900`, `tap-901` | Đủ 6 part, cảnh báo "Tập dài 0:00, lệch quá 30%…" |
| `library_list` | Đọc kho thật chỉ đọc, 0 mục đã duyệt |
| Đặt clip `ff_project` (bản xuất `V01_low.mp4` của 3 dự án có sẵn) | Tổng 4 s; tập 901 tổng 10 s |
| Tự ghép giới thiệu tập 900 từ 901 | 4 đoạn 2,5 s rải đều trên 2 clip |
| `episode_patch` gửi kèm `selorson_video_id: 7` | Phụ đề + 9:16 lưu, `selorson_video_id` vẫn `null` |
| Đặt clip in 3 > out 1 | Từ chối "cần 0 ≤ in < out" |
| Xuất | 4 bước (2 part + bản chính + 9:16): h264 1920×1080 24/1 ~11 Mb/s + AAC ~319 kb/s, 14,0 s; 9:16 1080×1920; `.en.vtt` đúng |
| Xuất lại | Bỏ qua 4/4, 0 bước dựng |
| Link Vimeo | "Link YouTube không hợp lệ: «https://vimeo.com/123»" |
| Link `youtu.be/…` | Link lưu dạng chuẩn; gửi Selorson báo "Selorson Admin (Beta) đã mở chưa?" (Beta không chạy, **không đẩy thật**) |
| Giao diện | `screenshots/filmforge-tap-phim-01.png` (danh sách tập, dòng thời gian), `-02.png` (giới thiệu tập sau, phụ đề, xuất "Xong", link YouTube) |

Xong thì đóng bản debug, tắt vite, xóa `episodes/tap-900`, `tap-901` (luật #5 FilmForge). Không render H3/ComfyUI, không chạy GPU.

### Review Focus của kế hoạch

GĐ5 không chạm 5 mục Review Focus (đều thuộc VN). Điểm tương ứng phía phim: mục kho mất tệp / chưa duyệt / sai loại thì xuất bị chặn và báo **đủ mọi chỗ hỏng một lần** (test `resolve_maps_library_and_project_and_reports_all_missing`).

### Code review (`/code-review`, mức medium) — 4 lỗi, đã sửa cả 4

1. `auto_preview` panic `f64::clamp` khi clip dài 2–2,5 s làm tròn `out − (out − in)` xuống dưới `in` (vd 1,8–4,29) — test đỏ → xanh.
2. Dừng một tập đang **chờ** xuất để trạng thái kẹt `queued`, nút Xuất mờ mãi — test đỏ → xanh.
3. `queued` ghi sau khi job vào hàng có thể đè kết quả worker vừa ghi (job hỏng ngay) — giờ ghi trước.
4. Gửi lại YouTube: mọi lỗi `PUT` đều tạo mục `/videos` mới (lỗi mạng sau khi máy chủ đã ghi → 2 mục trùng) — giờ chỉ khi Selorson báo `Not found` — test đỏ → xanh.

### Điều cần biết / để sau

- **Chưa gửi Selorson thật** (cả link YouTube lẫn tệp Beta): lần đầu anh bấm (Selorson Admin đang mở, Akunarch đã có token Selorson còn hạn) là lần thật đầu tiên; cổng nhận tệp đã chạy thật trong test API.
- **SeedVR2 / FILM cho tập phim chưa nối** (ledger): xuất bị từ chối nếu bật, ô chọn mờ.
- `filmforge-mcp` **đã đăng ký** 2026-12-11 (anh cho phép): Claude Code (cấp user, đã kết nối), Antigravity `~/.gemini/config/mcp_config.json`, Codex `~/.codex/config.toml` (ghi sẵn cùng `akunarch`, Codex chưa cài).
- Nộp clip vào kho (`library_submit_clip`) mới có lệnh IPC, chưa có nút; lớp chữ cổ ngữ sửa qua MCP `episode_patch`, chưa có bảng trên giao diện; chỉnh thứ tự bằng ↑/↓, chưa kéo thả.
- Hạ nhạc khi có thoại mới kiểm bằng chuỗi lệnh + chạy ffmpeg, chưa nghe bằng tai với nhạc/giọng thật.
- Postgres em bật để chạy test Selorson, xong đã tắt lại như cũ. Thêm cấu hình `filmforge-ui-dev` (vite 5173) vào `E:\Selorson-Ecosystem\.claude\launch.json`.
