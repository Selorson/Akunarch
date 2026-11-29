# Log lần chạy — 2026-11-29 · Antigravity · Tổng rà soát xuyên tầng (End-to-End Vertical Audit)

| Mục | Nội dung |
|---|---|
| Ngày chạy | 2026-11-29 |
| Agent | Antigravity |
| Mục tiêu | Tổng rà soát xuyên tầng từ giao diện SvelteKit 5 → Tauri v2 Shell / IPC → Rust Core / SQLite → MCP `akunarch` → Kịch bản Python/PS1/Node & Manifest sống theo 4 cụm tính năng người dùng; sửa triệt để 5 nhóm lỗi giấu mặt và khóa bằng kiểm thử tự động đầu ra |
| Trạng thái cuối | ✅ Xanh sạch 100% trên toàn bộ 4 tầng (`0 errors, 0 warnings`), đã nâng phiên bản lên `v2.3.4` và đẩy `main` + tag `v2.3.4` kích hoạt phát hành tự động sau khi tác giả duyệt |

## 1. Tóm tắt các nhóm lỗi đã phát hiện & sửa triệt để

1. **Lệch hợp đồng giao tiếp (`Wire Contract Mismatch`):**
   - Khớp mặc định `CinemaConfig.vfx_preset` (`"rune_sparks"`), `CinemaConfig.mood` (`"golden_hour"` thay vì `"golden_dawn"` lệch UI/Blender), dải thời lượng `duration_sec` (`2..24s`), công thức FOV dọc (`sensor_fit = "VERTICAL"`, `sensor_height = 24 mm`) và hoạt ảnh bung trục `explode_pct` theo `<slug>.parts.json` trong `render_cinema_sequence.py`.
   - Khớp tọa độ `y` tương đối (`-0.12` so với mặt đất `sampleGridHeight`) giữa `OpenWorldChunkWorkbench.svelte` và trình dựng thế giới mở của Selorson; tách riêng loại tài nguyên `'glb'`, `'chunk_prop'`, `'mechanism_intro'` và `'video'`.
   - Bổ sung `#[serde(default)]` + `deserialize_null_default` cho toàn bộ cấu trúc `ProjectManifest` và `VnEpisodeDocument`; bổ sung hậu tố băm FNV-1a trong `sanitize_asset_filename` chống đè tệp tên chữ tượng hình; thêm đọc WAV IEEE Float (`format = 3` / `0xFFFE`) trong `clockwork/audio_onsets.py` và dùng `pick_main_output(saved)` trong `comfy_run_workflow.py`.
2. **Ghi đè mù trạng thái (`Partial Update Clobber`):**
   - Bổ sung `projects_get` + `projects_patch` (`merge_json_patch` dưới `with_slug_locks`) trong Rust/IPC và chuyển `ProjectsStagePanel`, `OpenWorldChunkWorkbench`, `CinemaVfxTimelinePanel` sang gửi bản vá từng phần thay vì ghi đè nguyên cuốn `ProjectManifest` làm mất đường dẫn kết xuất nền.
   - Giữ `StudioLocationSyncPayload.kind = None` khi đồng bộ sang Selorson để không đè `kind` gốc của địa danh thành `"monument"`; tách tiền tố `ph-tex-*`, `ph-hdri-*`, `ph-mdl-*` cho kho Poly Haven; bảo toàn cờ `from_locked_3d` khi ảnh trùng tên ở kho gốc và `great_houses_locked_3d`; gắn ảnh nền riêng `savedPlate.plate.beauty_path` cho từng cảnh VN và bảo toàn giọng `.wav` TTS vừa đúc song song khi lưu `episode.json`.
3. **Lưu cặn trạng thái qua chuỗi thao tác nối tiếp (`State Carry-Over`):**
   - Khóa `expectedSlug` trong `+page.svelte` và các phân xưởng để kết quả IPC về muộn không nhảy dự án đang chọn; phát sự kiện `akunarch://gpu-job-finished` cập nhật tức thì dự án vừa kết xuất xong.
   - Dừng sạch thẻ `<audio>` / `<video>`, xóa cặn `playheadSec`, `lastStitchReport`, `inspectedHotspot` khi chuyển dự án/chế độ; che nội dung `TIPS` và `Memory Shards` chưa mở khóa khi chơi thử VN; gửi `POST /interrupt` tới ComfyUI `:8187` khi hủy job và gắn `ScopedCmdTempDir` tự dọn thư mục tạm `TMP`/`TEMP` cho mọi tiến trình con.
4. **Thực tế bản đóng gói `.exe` & Bảo mật hiển thị:**
   - Tách bộ điều khiển cập nhật đơn thể `updater-state.svelte.ts` + `updater-sanitize.ts`, ẩn sạch 100% URL GitHub, tên repo `Akunarch-Release` và chi tiết Git khỏi `UpdaterPanel.svelte`, câu báo lỗi mạng lẫn `RELEASE_NOTES.md`; hỗ trợ hủy tải gói cập nhật giữa chừng và chặn cài đặt khi hàng đợi GPU đang bận.
   - Bổ sung bộ dò đường dẫn thực thi/thư mục cài đặt khả chuyển khi máy không có ổ `E:\`, lót màu biome tức thì cho địa hình Triplanar khi thiếu thư viện Poly Haven ngoài, hỗ trợ máy đa GPU (`max_by_key`), tước sạch 100% đường dẫn máy chủ trong `episode.json` của gói `.zip` VN, không trả JWT thô qua IPC khi đăng nhập Selorson và gỡ các quyền `opener:*` dư thừa khỏi `capabilities/default.json`.
   - Dọn sạch các đường dẫn trỏ tới thư mục thử nghiệm đã cách ly trong `projects/temple-of-zyberon/project.akun.json` và `projects/singularity-samos-olympus/project.akun.json`.

## 2. Kết quả kiểm chứng tự động (`0 errors, 0 warnings`)

- **Rust Core (`app/src-tauri`, chạy trên DB in-memory & thư mục tạm cô lập):**
  - `cargo check -j 8 --all-targets` → **0 errors, 0 warnings**.
  - `cargo test -j 8 --lib` → **75/75 passed, 0 failed** (1 ignored cần server Selorson live; gồm kiểm toán chỉ-đọc toàn bộ 17 `project.akun.json` sống đạt 0 blocker).
- **SvelteKit 5 UI (`app/ui`):**
  - `npm run check` (`svelte-check`) → **0 errors, 0 warnings**.
  - `npm test` → **100% pass** (bao gồm `updater-security.test.mjs`, `akunarch-runtime.test.mjs`, `webgl-static.test.mjs`, `ktx2-runtime.test.mjs`).
  - `npm run build` → **thành công sạch sẽ**.
- **MCP Server (`mcp/akunarch-mcp`):**
  - `npm test` → **35/35 passed, 0 failed** (1 skipped live).
- **Kịch bản Python & PowerShell (`bin/scripts`):**
  - `python -m py_compile` trên toàn bộ `*.py` → **0 lỗi**.
  - `unittest` (`bin/scripts/tests` + `bin/scripts/clockwork/tests` + `bin/scripts/monuments/tests`) → **421/421 passed, 0 warnings**.
  - PowerShell AST Parser trên toàn bộ `*.ps1` → **0 lỗi cú pháp**.

## 3. Phát hành `v2.3.4`

- Sau khi tác giả duyệt phát hành, đã đồng bộ phiên bản `2.3.4` (`Cargo.toml`, `Cargo.lock`, `tauri.conf.json`, `app/ui/package*.json`, `updater-state.svelte.ts`, `mcp/akunarch-mcp/package*.json`, `server.mjs`, `RELEASE_NOTES.md`), cập nhật `.github/workflows/release.yml` kèm cổng kiểm định trước khi đóng gói, commit và đẩy `main` + tag `v2.3.4` để GitHub Actions tự động biên dịch, ký số và xuất bản bộ cài lên `Selorson/Akunarch-Release` (không ghi đè trực tiếp `akunarch.exe` cục bộ, không kích hoạt tác vụ GPU/KTX2).
