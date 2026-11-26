# Log lần chạy — 2026-11-26 · Antigravity · Vá dứt điểm 28 lỗi kiểm toán (`BUG-01..BUG-28`) trên 4 lớp

| Mục | Nội dung |
|---|---|
| Bắt đầu – kết thúc | ~19:00 – ~20:10 (2026-11-26) |
| Báo cáo gốc | `docs/ops/AUDIT_BUGS_REPORT.md` |
| Mục tiêu lần chạy | Sửa dứt điểm toàn bộ 28 lỗi (`BUG-01..BUG-28`) theo đúng thứ tự Đợt Vá 1 → Đợt Vá 2 → Đợt Vá 3 trên `app/src-tauri`, `mcp/akunarch-mcp`, `bin/scripts`, `app/ui`; bổ sung unit test cô lập; tự rà soát `ponytail-review` |
| Trạng thái cuối | ✅ Hoàn tất mã nguồn, kiểm chứng xanh 100% cả 4 lớp, nâng phiên bản `2.3.2`, `git commit` + `git push` nhánh `main` & tag `v2.3.2` kích hoạt CI phát hành lên kênh `Selorson/Akunarch-Release` (không hot-swap cục bộ theo chỉ đạo của anh) |

## 1. Việc đã làm

- **Đợt Vá 1 — Chặn mất dữ liệu & sai lệch tài nguyên (`BUG-01..03`):**
  - `BUG-01`: Thêm `glb_uses_ktx2_basisu` và `archive_stale_master_glb` trong `app/src-tauri/src/gpu_queue.rs` (đồng bộ sang `_monument_builders.py`, `bake_canonical_monument.py`, `assemble_clockwork_glb.py`, `clockwork/assemble_mechanism_glb.py`). Khi `.glb` runtime là bản JPEG/PNG mới xuất (`Some(false)`), `blender_source_glb` giữ nguyên đường dẫn runtime và tự cất `_master/<name>` cũ sang `_master/history/` thay vì lấy nhầm mô hình cũ.
  - `BUG-02`: Thêm `validate_glb_for_selorson` trong `app/src-tauri/src/selorson_sync.rs` kiểm tra đầy đủ header nhị phân glTF 2.0, biên JSON/BIN chunk, đọc header 16 byte KTX2 và chặn cứng `vkFormat == 145 | 146` (`DESKTOP_ONLY_BC7_GLB`) trước khi đẩy sang Selorson Web/Mobile; kiểm tra thêm `mechanism_glb_path`, `placements[*].glb_path` và `audio_zones[*].audio_path`.
  - `BUG-03`: Bổ sung khóa theo slug `MANIFEST_SLUG_LOCKS` (`with_slug_locks` sắp thứ tự khóa chống deadlock, loại bỏ toàn bộ `unsafe`), hàm `read_manifest_strict` chặn ghi đè file rỗng/lỗi JSON bằng cấu hình mặc định, ghi nguyên tử `project.akun.json.tmp` + `sync_all()` + `rename`, gom transaction SQLite, dọn `world_chunks` mồ côi và chuyển 5 tác vụ nền trong `gpu_queue.rs` sang `mutate_project_manifest`.
- **Đợt Vá 2 — Diệt tiến trình mồ côi, chống tranh chấp GPU & ổn định MCP (`BUG-04..09`, `BUG-12`):**
  - `BUG-04..06`: Bọc `open_db_with_retry` + `schedule_delayed_wakeup` chống kẹt vòng worker GPU, kiểm tra `claimed_rows == 1` (`WHERE status = 'queued'`), cho phép hủy cả job `'running'` qua `WorkerCancelToken` + `ScopedJobObject` (`KILL_ON_JOB_CLOSE` riêng từng lệnh) + `kill_process_tree`, sửa `child_procs::plan_reap` thu hồi cháu mồ côi khi tiến trình vỏ bọc đã thoát sớm, và đồng bộ lockfile `%LOCALAPPDATA%\Akunarch\personal_comfyui_8189.lock` hai chiều giữa `comfyui_rieng.ps1` với `GpuJobQueue`.
  - `BUG-07..09`: Gia cố `mcp/akunarch-mcp/src/cdp.mjs` (timeout handshake WebSocket, listener `'error'` xuyên suốt không văng `uncaughtException`, bắt lỗi `JSON.parse`/`ws.send`), bảo vệ `busyJobsFromDb` khi thiếu DB/đang bận WAL, thêm single-flight `createSessionGetter` chống 2 lời gọi song song tắt/mở đè `akunarch.exe`, và buộc `uiOpenProject` chờ hết `.stage-loading-overlay` + `window.__akunarchStage` + bắt `.stage-error-banner`.
  - `BUG-12`: Chuyển toàn bộ thao tác đường dẫn trong `optimize_glb_runtime.ps1` sang `-LiteralPath`, kiểm biên header `Test-IsKtx2Glb`, dò tường minh `node.exe` và xử lý êm mô hình 0 texture (`dedup + prune`).
- **Đợt Vá 3 — Khớp hợp đồng dữ liệu, quản lý VRAM/Handle & trải nghiệm UI (`BUG-10..11`, `BUG-13..28`):**
  - Đồng bộ 15 `ASSET_KINDS` giữa Rust, MCP và UI (`_mechanism.glb` → `'mechanism'`, `.spz/.ply/.splat` → `'splat'`); chuẩn hóa `ChunkPlacementItem` xuất `"title"`/`"slug"` (giữ `alias` tương thích ngược) và tước sạch đường dẫn máy cục bộ khỏi `chunk_manifest.json` trong gói `.zip` (`BUG-10`, `BUG-11`, `BUG-14`).
  - Thêm `ETag` + `Cache-Control: no-cache` + `304 Not Modified` và mở allowlist `E:\Akunarch\concepts` trong `media_protocol.rs` (`BUG-13`).
  - Tự tra `project_id` từ `project_slug` khi xếp hàng đợi GPU và nhả cờ `previewQueued` khi job kết thúc (`BUG-15`); đăng ký sớm `cleanupFn`/`teardown` trước `await getSharedKtx2Loader`, bọc `try/finally` quanh chụp Manga Plate 2K và giải phóng tường minh 4 texture địa hình Poly Haven (`BUG-16`).
  - Cache khởi tạo schema theo đường dẫn DB trong `db.rs` (`BUG-17`); tự rà `<folder>/stage_vn/episode.json` kể cả khi `episode_json_path == None` và báo lỗi nếu JSON kịch bản hỏng (`BUG-18`); dời toàn bộ đường dẫn tài nguyên + `stage_vn/episode.json` khi đổi slug (`BUG-19`).
  - Mã hóa ký tự đặc biệt URI SQLite (`%`, `?`, `#`), quét thêm `great_houses_locked_3d` và ánh xạ 2 bản vẽ kế nhiệm khôi phục test `concepts_canon_15_count == 15` (`BUG-20`).
  - Đóng handle log, diệt cây tiến trình ComfyUI và chặn path traversal trong `comfy_run_workflow.py` (`BUG-21`); bỏ xóa nhầm `DEFAULT_BAKED_DIR` và bọc `try/finally` dọn thư mục tạm trong các script Blender (`BUG-22`).
  - Bổ sung lệnh IPC `gpu_get_job(job_id)` cho MCP `gpu_wait`, ép kích thước chẵn cho `yuv420p`, dùng `np.fromfile` + `cv2.imdecode`/`imencode` hỗ trợ đường dẫn tiếng Việt và bọc `Dispose()` trong `compose_compare.ps1` (`BUG-23`).
  - Bổ sung `saved_path` vào `ProjectRecord` khi tải tệp lên và nối bước ComfyUI trong Cinema sang `comfy_run_workflow.py` khi có `comfyui_workflow_path` hợp lệ (hoặc báo lỗi rõ ràng nếu bật cờ mà chưa gắn workflow) (`BUG-24`).
  - Xóa lần mở trùng thứ hai của Explorer trong `ipc.ts` (`BUG-25`); giữ nguyên bản nháp đang gõ dở trên `ProjectsStagePanel` và `CinemaVfxTimelinePanel` khi polling nền cập nhật dự án (`BUG-26`); cài `Drop` gọi `PdhCloseQuery` + `PdhState::Unavailable` trong `vram_win32.rs` (`BUG-27`); sửa nhánh trả sớm 4-tuple trong `clockwork/mechanism.py:_propagate` (`BUG-28`).

## 2. Kiểm chứng & kết quả `ponytail-review`

- **Kiểm chứng 4 lớp:**
  - Rust (`app/src-tauri`, cô lập biến môi trường vào thư mục tạm): `rtk cargo check -j 8 --all-targets` **0 lỗi, 0 cảnh báo**; `rtk cargo test -j 8 --lib` **53/53 pass** (1 ignored cần server Selorson live; bài test `cowriter_bridge` trước đây kẹt `13 != 15` nay đã xanh `15 == 15`).
  - Frontend (`app/ui`): `npm run check` **0 lỗi, 0 cảnh báo**; `npm test` **41/41 pass**; `rtk npm run build` thành công.
  - MCP (`mcp/akunarch-mcp`): `npm test` **32/32 pass** (1 skipped live).
  - Scripts (`bin/scripts`): `python -m py_compile` xanh **14/14** file `.py`; `clockwork/tests/test_mechanism.py` xanh **20/20**; PowerShell 5.1 AST (`Parser::ParseFile`) đạt **0 lỗi** trên cả 3 file `comfyui_rieng.ps1`, `optimize_glb_runtime.ps1`, `compose_compare.ps1`.
- **Các điểm phát hiện và đã tự sửa ngay trong vòng kiểm thử & `ponytail-review`:**
  1. `comfyui_rieng.ps1` & `optimize_glb_runtime.ps1`: toán tử `??` / `?.` của PowerShell 7 gây lỗi cú pháp trên Windows PowerShell 5.1 (`powershell.exe`) → chuyển sang cú pháp tương thích 100% PS 5.1.
  2. `mcp/akunarch-mcp/src/cdp.mjs`: gọi `ws.terminate()` sau khi gỡ listener lúc quá hạn handshake khiến thư viện `ws` bắn `'error'` không người bắt → gắn listener `'error'` xuyên suốt vòng đời socket.
  3. `projects.rs` & `workbenches.rs`: khi `project.akun.json` của một dự án tạm thời bị lỗi cú pháp JSON trên đĩa, `rescan_projects_in_root` trước đây có nguy cơ xóa nhầm dòng DB, còn `stitch_chunk_with_neighbors_in_root` đọc nhầm fallback `list_projects` → thêm `skipped_existing_folders` bảo vệ dòng DB và đọc `read_manifest_strict` một lần duy nhất cho từng ô láng giềng.
  4. `selorson_sync.rs`: `stage_vn/episode.json` bị hỏng cú pháp JSON trước đây bị bỏ qua im lặng khi kiểm toán → chuyển thành blocker `INVALID_VN_EPISODE_JSON`; đồng thời rút gọn `SlugLockHolder` dư thừa trong `projects.rs` (`-13` dòng).

## 3. Quyết định kỹ thuật (Ruling)

- **Giữ nguyên 100% dữ liệu sống & không chạy GPU:** Mọi bài test ghi đĩa, tạo `.glb` mẫu (portable vs BC7), đóng gói `.zip` và giao dịch SQLite đều chạy trên thư mục tạm rồi tự xóa sạch. Các thay đổi sẵn có từ phiên trước trong `projects/*` và `bin/scripts/monuments/assemble_samos_olympus.py` được giữ nguyên vẹn.
- **Tương thích ngược hợp đồng JSON & MCP:** `ChunkPlacementItem` xuất khóa chuẩn `"title"` / `"slug"` nhưng vẫn đọc được `"label"` / `"slug_ref"` từ các dự án cũ; `gpuGetJob` bên MCP ưu tiên `gpu_get_job` mới nhưng tự lùi về `gpu_list_jobs` nếu `akunarch.exe` đang chạy chưa được Hot-Swap.

## 4. Phát hành `v2.3.2` (theo chỉ đạo của anh lúc 20:15)

1. Không hot-swap `%LOCALAPPDATA%\Akunarch\akunarch.exe` cục bộ — anh tự cập nhật trực tiếp qua tab Cập nhật Ed25519 trong app.
2. Nâng phiên bản lên `2.3.2` đồng bộ trên `tauri.conf.json`, `Cargo.toml`, `Cargo.lock`, `package.json`, `package-lock.json`, `UpdaterPanel.svelte`, `+page.svelte` và bổ sung `RELEASE_NOTES.md`.
3. Commit sạch lên nhánh `main` (bổ sung `_trash/` và `concepts/` vào `.gitignore` để không lọt file sao lưu nhị phân) và đẩy tag `v2.3.2` lên `Selorson/Akunarch` kích hoạt workflow `Build and Release` xuất bản lên `Selorson/Akunarch-Release`.
