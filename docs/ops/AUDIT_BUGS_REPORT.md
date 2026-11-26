# BÁO CÁO KIỂM TOÁN MÃ NGUỒN TOÀN DIỆN (`DEEP READ-ONLY BUG AUDIT`) — DỰ ÁN `AKUNARCH` (`v2.3.0`)

- **Ngày kiểm toán:** `2026-11-25`
- **Phạm vi kiểm toán:** Toàn bộ 3 phân hệ của `E:\Akunarch` (`app/src-tauri`, `mcp/akunarch-mcp` + `bin/scripts`, `app/ui`)
- **Chế độ tuân thủ:**
  1. **100% Chỉ-đọc trên mã nguồn (`Zero Source Mutation`):** Không tự ý sửa bất kỳ file mã nguồn nào, không thêm tính năng mới.
  2. **0 chạm GPU (`Zero GPU Execution`):** Không kích hoạt `TRELLIS.2`, `Hunyuan3D-2`, `ComfyUI`, `Blender` render hay nén `KTX2`.
  3. **100% Chỉ-đọc đối với `co_writer.db`:** Mọi đối chiếu tuân thủ tuyệt đối `SQLITE_OPEN_READ_ONLY` (`?mode=ro` + `PRAGMA query_only = ON`).

---

## 1. Bảng Tổng Hợp Phân Loại 28 Lỗi Đã Xác Minh

| Phân loại | Số lượng | Danh mục mã lỗi |
|---|---|---|
| **`[CRITICAL]`** | **3** | `BUG-01` (Lấy nhầm `_master` cũ khi render & đẩy sang Selorson), `BUG-02` (Bỏ sót kiểm định file cơ khí/chunk & để lọt `.glb` nén `BC7` độc quyền Desktop sang Selorson), `BUG-03` (Xóa trắng vĩnh viễn `project.akun.json` do ghi không nguyên tử + fallback manifest rỗng & thiếu `Transaction` trên `akunarch.db`) |
| **`[HIGH]`** | **13** | `BUG-04` (Race hồi sinh job đã hủy & ngủ đông worker loop), `BUG-05` (Không hủy được job `running` & lọt tiến trình cháu mồ côi), `BUG-06` (Điểm mù 2 chiều nhường card `RTX 4080 16GB` với `ComfyUI :8189`), `BUG-07` (Sập MCP Server qua WebSocket CDP `:9241`), `BUG-08` (Race chạy đúp `connectApp()` song song), `BUG-09` (`ui_open_project` chụp nhầm lúc `.glb` chưa tải xong), `BUG-10` (Kéo-thả cơ khí/splat ghi đè mất mô hình Bản thật), `BUG-11` (Gói `.zip` Thế giới mở rò đường dẫn cục bộ & `.glb` BC7), `BUG-12` (Bẫy wildcard `[ ]`, đọc tràn byte & lỗi 0-texture trong `optimize_glb_runtime.ps1`), `BUG-13` (Độc cache 60 phút trên `akunmedia://`), `BUG-14` (Lệch khóa JSON `ChunkPlacementItem` làm mất tên công trình), `BUG-15` (Treo vĩnh viễn nút `"⏳ Đã xếp hàng"` khi tạo ảnh xem trước), `BUG-16` (Rò rỉ `85–90 MB VRAM` WebGL2 khi eviction giữa lúc nạp bất đồng bộ & thiếu `try/finally` chụp 2K) |
| **`[MEDIUM]`** | **11** | `BUG-17` (Chạy lại toàn bộ DDL + 6 `ALTER TABLE` mỗi lần mở DB trên luồng async), `BUG-18` (Bỏ sót kiểm định Rule #34/#36 cho `vn_episode` khi sửa `episode.json` ngoài đĩa), `BUG-19` (Đổi `slug` bỏ sót đường dẫn cơ khí/preview/VN), `BUG-20` (Rà soát `co_writer.db` URI/timeout, thiếu `E:\Akunarch\concepts` trong `akunmedia://` & lệch test Canon), `BUG-21` (Rò rỉ file handle, cây tiến trình & làm phẳng `subfolder` trong `comfy_run_workflow.py`), `BUG-22` (Xóa nhầm `E:\Tools-3D\baked_pbr\*`, rò `%TEMP%` & gọi trần `main()` khi import), `BUG-23` (Lỗi Unicode OpenCV Windows, sập `compose_compare.ps1`, FFmpeg lẻ pixel & trần 200 job `gpu_wait`), `BUG-24` (Ghi đè mất `audio_paths`, lấy sai index upload trùng tên & bước `comfyui_enabled` rỗng trong Cinema), `BUG-25` (Mở đúp 2 cửa sổ Windows Explorer), `BUG-26` (Mất trắng nội dung đang gõ dở khi job GPU nền hoàn tất), `BUG-27` (Rò rỉ `> 3.600 PDH_HQUERY handles/giờ` trong `vram_win32.rs`) |
| **`[LOW]`** | **1** | `BUG-28` (Lệch số phần tử tuple trả về giữa nhánh thoát sớm 3 phần tử và nhánh thường 4 phần tử trong `_propagate` tại `clockwork/mechanism.py`) |

---

## 2. Chi Tiết Các Lỗi Mức `[CRITICAL]`

### `BUG-01` · `[CRITICAL]` — `blender_source_glb` mù quáng ưu tiên `clockwork/_master/<name>.glb` làm render sai và đẩy nhầm bản `.glb` cũ sang Selorson
- **Vị trí:**
  - [gpu_queue.rs:703-712](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L703-L712) (`blender_source_glb`)
  - Điểm gọi bị ảnh hưởng: [gpu_queue.rs:1051](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L1051), [gpu_queue.rs:1243](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L1243), [gpu_queue.rs:1306](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L1306), [gpu_queue.rs:2000](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L2000), và [selorson_sync.rs:337](file:///E:/Akunarch/app/src-tauri/src/selorson_sync.rs#L337), [selorson_sync.rs:388-395](file:///E:/Akunarch/app/src-tauri/src/selorson_sync.rs#L388-L395).
- **Bằng chứng mã nguồn:**
  ```rust
  pub fn blender_source_glb(glb_path: &str) -> String {
      let p = Path::new(glb_path);
      if let (Some(dir), Some(name)) = (p.parent(), p.file_name()) {
          let master = dir.join("_master").join(name);
          if master.is_file() {
              return master.to_string_lossy().to_string();
          }
      }
      glb_path.to_string()
  }
  ```
- **Kịch bản gây lỗi:**
  1. Một kỳ quan (như `eryndor-clocktower-concept`) đã từng chạy nén KTX2 nên tồn tại `clockwork\_master\<name>.glb` (bản JPEG cũ).
  2. Ở vòng tinh chỉnh sau, theo đúng kỷ luật **cấm chạy KTX2 giữa chừng**, Blender xuất bản `.glb` JPEG mới đè thẳng lên `clockwork\<name>.glb` nhưng file cũ trong `clockwork\_master\` vẫn còn nguyên trên đĩa.
  3. Mọi tác vụ kế tiếp (`render_preview_card`, `render_intro_mp4`, `cinema_render_pipeline`) và đặc biệt là `build_sync_payload_for_project` khi đẩy sang `Selorson` đều lấy nhầm **file `_master` cũ lỗi thời** thay vì mô hình mới vừa dựng.
- **Hướng sửa chính xác:**
  1. Trong `blender_source_glb(glb_path)`: đọc nhanh header glTF 2.0 (20 byte đầu + JSON chunk `0x4E4F534A`) của `glb_path`. Nếu JSON chunk của `glb_path` **không** chứa `"KHR_texture_basisu"` (tức bản runtime hiện hành chính là bản chuẩn JPEG/PNG mới chưa nén KTX2), trả thẳng về `glb_path`.
  2. Trong các nhánh xuất mới `.glb` JPEG (`assemble_glb`, `assemble_mechanism_glb` tại [gpu_queue.rs:1066-1230](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L1066-L1230) và các script `assemble_*.py`), khi ghi mới `clockwork\<name>.glb` chưa nén KTX2 thì dời bản `clockwork\_master\<name>.glb` cũ vào `_master\history\` ngay lập tức để triệt tiêu lệch phiên bản.

---

### `BUG-02` · `[CRITICAL]` — `audit_project_for_sync` bỏ sót `mechanism_glb_path`, `placements`, `audio_zones`, header nhị phân `.glb` và để lọt `.glb` nén `KTX2 BC7` sang Selorson
- **Vị trí:**
  - [selorson_sync.rs:331-425](file:///E:/Akunarch/app/src-tauri/src/selorson_sync.rs#L331-L425) (`build_sync_payload_for_project`)
  - [selorson_sync.rs:553-605](file:///E:/Akunarch/app/src-tauri/src/selorson_sync.rs#L553-L605) (`audit_project_for_sync`)
  - [ktx2_to_bc7.mjs:48-55](file:///E:/Akunarch/bin/scripts/ktx2_to_bc7.mjs#L48-L55) (`VK_FORMAT_BC7_UNORM_BLOCK` / `VK_FORMAT_BC7_SRGB_BLOCK`)
- **Kịch bản gây lỗi:**
  1. **Lọt đường dẫn chết / file `.glb` ghi dở:** Mảng kiểm tra tồn tại file tại [selorson_sync.rs:566-595](file:///E:/Akunarch/app/src-tauri/src/selorson_sync.rs#L566-L595) chỉ kiểm 10 trường đơn, bỏ sót hoàn toàn `manifest.clockwork.mechanism_glb_path`, `manifest.chunks.placements[*].glb_path` và `manifest.chunks.audio_zones[*].audio_path` — dù `build_sync_payload_for_project` ([dòng 390-396](file:///E:/Akunarch/app/src-tauri/src/selorson_sync.rs#L390-L396)) lại ưu tiên lấy `mechanism_glb_path` gửi làm `local_clockwork_pack_path` sang Selorson. Nếu đường dẫn cơ khí sai hoặc file `.glb` bị cắt cụt giữa chừng, `selorson_audit` vẫn báo `passed: true` (`0 blocker`).
  2. **Lọt định dạng nén `BC7` độc quyền Desktop làm sập trình xem 3D trên Selorson Web / Mobile:** `optimize_glb_runtime.ps1` + `ktx2_to_bc7.mjs` chuyển mã toàn bộ texture sang `KTX2 BC7` (`vkFormat = 145/146`) chỉ chạy được trên GPU Desktop (WebGL trên iOS / Android không có `EXT_texture_compression_bptc`). Nếu thư mục `_master` bị xóa nhầm hoặc người dùng nhập thẳng một file `.glb` đã nén BC7 qua BYOA, `blender_source_glb` trả về nguyên bản BC7 đó và `audit_project_for_sync` cho lọt thẳng lên Selorson.
- **Hướng sửa chính xác:**
  1. Bổ sung kiểm tra tồn tại file cho `clockwork.mechanism_glb_path`, toàn bộ `chunks.placements[*].glb_path`, `chunks.audio_zones[*].audio_path`, và kiểm tra trực tiếp trên đường dẫn thực gửi sau `blender_source_glb`.
  2. Viết hàm `validate_glb_for_selorson(path)`: kiểm tra kích thước `>= 28 bytes`, magic `0x46546C67` (`glTF`), `version == 2`, `total_length == file_len`; đọc JSON chunk + header KTX2 trong BIN chunk, nếu phát hiện `KHR_texture_basisu` mang `vkFormat` `BC7` (`145`/`146`) thì gắn cờ **`blocker`** (`DESKTOP_ONLY_BC7_GLB`).

---

### `BUG-03` · `[CRITICAL]` — Xóa trắng vĩnh viễn `project.akun.json` do ghi không nguyên tử kết hợp `list_projects` bịa `ProjectManifest` rỗng khi đọc lỗi, kèm thiếu `Transaction` trên `akunarch.db`
- **Vị trí:**
  - [projects.rs:832-839](file:///E:/Akunarch/app/src-tauri/src/projects.rs#L832-L839) (`write_manifest_file`)
  - [projects.rs:1135-1169](file:///E:/Akunarch/app/src-tauri/src/projects.rs#L1135-L1169) (`list_projects` → `get_project_by_slug` tại [projects.rs:1198-1201](file:///E:/Akunarch/app/src-tauri/src/projects.rs#L1198-L1201))
  - [projects.rs:760-829](file:///E:/Akunarch/app/src-tauri/src/projects.rs#L760-L829), [projects.rs:1099-1109](file:///E:/Akunarch/app/src-tauri/src/projects.rs#L1099-L1109), [workbenches.rs:371-445](file:///E:/Akunarch/app/src-tauri/src/workbenches.rs#L371-L445)
  - Các callback GPU nền đọc-sửa-ghi không khóa: [gpu_queue.rs:1318-1324](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L1318-L1324), [gpu_queue.rs:1491-1501](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L1491-L1501), [gpu_queue.rs:1781-1791](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L1781-L1791), [gpu_queue.rs:1926-1939](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L1926-L1939), [gpu_queue.rs:2262-2287](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L2262-L2287).
- **Kịch bản gây lỗi:**
  1. **Xóa trắng vĩnh viễn hồ sơ dự án:** `write_manifest_file` gọi thẳng `std::fs::write(&manifest_path, ...)` (cắt cụt `project.akun.json` về `0 byte` tại chỗ trước khi ghi nội dung mới). Cùng lúc đó, `list_projects` (được gọi bởi `get_project_by_slug`) lại dùng `.unwrap_or_else(|| ProjectManifest { /* toàn bộ mảng và cấu hình = Default rỗng */ })`. Chỉ cần một job GPU nền (như `render_preview_card` tự động chạy ngầm) hoàn tất đúng vài mili-giây `project.akun.json` đang bị cắt `0 byte` (hoặc lúc tác giả đang sửa tay JSON trên Vibecode chưa lưu chuẩn cú pháp), callback nền nhận về `ProjectManifest` rỗng trắng, gắn thêm 1 trường `preview_render_path` rồi gọi `update_project_manifest` **ghi đè manifest rỗng xuống đĩa**, thổi bay toàn bộ `concept_paths`, `parts`, `glb_path`, `mechanism_glb_path`, `audio_paths`, `chunks`, `stage_vn`, `cinema`.
  2. **Mất cập nhật (`Lost Update`):** Giữa luồng UI/MCP và luồng `GpuJobQueue` hoàn toàn không có khóa đồng bộ theo `slug` khi đọc-sửa-ghi `project.akun.json`.
  3. **Thiếu `Transaction` SQLite & sót dòng mồ côi `world_chunks`:** Toàn bộ các chuỗi ghi đa bảng trong `projects.rs` và `workbenches.rs` đều chạy auto-commit từng lệnh rời. Đặc biệt tại `rescan_projects_in_root` ([projects.rs:1099-1109](file:///E:/Akunarch/app/src-tauri/src/projects.rs#L1099-L1109)), khi dọn dự án đã xóa khỏi ổ đĩa, code dọn `gpu_jobs`, `sync_logs` và `projects`, nhưng **quên xóa dòng tương ứng trong bảng `world_chunks`**.
- **Hướng sửa chính xác:**
  1. Sửa `write_manifest_file`: ghi ra file tạm `project.akun.json.tmp` cùng thư mục, gọi `file.sync_all()`, sau đó `std::fs::rename` nguyên tử sang `project.akun.json`.
  2. Tách hàm `read_manifest_strict(folder) -> Result<ProjectManifest, String>` cho mọi đường dẫn đọc-để-cập-nhật (`get_project_for_mutation` / `patch_project_manifest`): nếu file không đọc được hoặc lỗi cú pháp JSON, bắt buộc trả `Err` để bảo toàn nguyên vẹn file gốc, tuyệt đối cấm dựng `ProjectManifest` mặc định rồi ghi đè.
  3. Thêm `Mutex<HashMap<String, Arc<Mutex<()>>>>` khóa theo `slug` cho mọi thao tác sửa manifest, bọc `conn.unchecked_transaction()` cho các cụm cập nhật đa bảng trên `akunarch.db`, và xóa kèm dòng `world_chunks` khi prune dự án `open_world` ở `rescan_projects_in_root`.

---

## 3. Chi Tiết Các Lỗi Mức `[HIGH]`

### `BUG-04` · `[HIGH]` — Race condition trong `GpuJobQueue` hồi sinh job đã hủy (`cancelled` → `running`) & nguy cơ ngủ đông vòng lặp worker
- **Vị trí:** [gpu_queue.rs:203-213](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L203-L213), [gpu_queue.rs:244-261](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L244-L261), [gpu_queue.rs:270-350](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L270-L350), [gpu_queue.rs:419-437](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L419-L437)
- **Kịch bản gây lỗi:**
  1. `try_process_next_queued_job` lấy `job_id` ở dòng `278`, đóng kết nối DB ở dòng `295`, rồi chờ mạng `comfyui_alive` ở dòng `302` (có thể tốn tới `1.500ms`). Nếu trong khoảng này người dùng hoặc MCP gọi `cancel_queued(job_id)` chuyển trạng thái sang `'cancelled'`, ngay sau đó dòng `347` chạy `UPDATE gpu_jobs SET status = 'running' ... WHERE id = ?1` (thiếu `AND status = 'queued'` và bỏ qua số dòng ảnh hưởng) → đè ngược job đã hủy thành `'running'` và vẫn đem chạy trên GPU.
  2. Nếu `open_akunarch_db_at` ở dòng `274` thoáng gặp lỗi bận (`SQLITE_BUSY`), hàm trả `false` làm vòng lặp `spawn_worker_loop` ([dòng 208](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L208)) đi ngủ chờ `wakeup.notified().await` vô thời hạn dù vẫn còn hàng loạt job `queued` chưa chạy. Nếu lỗi mở DB xảy ra ở dòng `419` sau khi job xong, job kẹt vĩnh viễn ở trạng thái `'running'`.
- **Hướng sửa chính xác:**
  1. Thêm điều kiện `WHERE id = ?1 AND status = 'queued'` tại dòng `347` và kiểm tra `rows_changed == 1`; nếu `== 0` thì trả `true` (để vòng lặp lấy ngay job kế tiếp mà không chạy job đã hủy).
  2. Thêm retry có backoff ngắn (`200ms × 3`) khi mở/ghi trạng thái job trong `try_process_next_queued_job`, và tự hẹn `wakeup` sau `2 giây` nếu kết nối DB gặp lỗi tạm thời.

---

### `BUG-05` · `[HIGH]` — Không thể hủy job đang `'running'`, thiếu Job Object theo từng lệnh khi timeout, và `child_procs::plan_reap` bỏ sót cháu mồ côi
- **Vị trí:**
  - [gpu_queue.rs:244-261](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L244-L261), [gpu_queue.rs:582-648](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L582-L648)
  - [child_procs.rs:51-83](file:///E:/Akunarch/app/src-tauri/src/child_procs.rs#L51-L83), [child_procs.rs:140-162](file:///E:/Akunarch/app/src-tauri/src/child_procs.rs#L140-L162), [child_procs.rs:278-285](file:///E:/Akunarch/app/src-tauri/src/child_procs.rs#L278-L285)
  - [GpuQueuePanel.svelte:418](file:///E:/Akunarch/app/ui/src/lib/components/GpuQueuePanel.svelte#L418)
- **Kịch bản gây lỗi:**
  1. **Không hủy được job đang chạy:** Toàn bộ Rust IPC, UI và MCP chỉ cho phép hủy job `'queued'`. Khi lỡ bấm chạy job nặng kéo dài hàng chục phút (như nén KTX2 timeout `5400s` hoặc ComfyUI `2100s`), không có cách nào dừng ngoài việc tắt cưỡng bức cả app.
  2. **Lọt tiến trình cháu khi 1 lệnh đơn lẻ timeout:** `APP_JOB` ([child_procs.rs:278](file:///E:/Akunarch/app/src-tauri/src/child_procs.rs#L278)) dùng chung suốt vòng đời `akunarch.exe`, nên cờ `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` chỉ phát huy khi tắt toàn bộ app. Khi một job đơn lẻ bị timeout, `kill_process_tree` gọi `taskkill /PID <pid> /T /F` chỉ lần theo chuỗi `ParentProcessId` còn sống: nếu tiến trình trung gian (`powershell.exe`, `node.exe` hoặc Python wrapper) đã thoát trước đó, các tiến trình cháu (`toktx.exe`, `ComfyUI :8188`) mất mắt xích cha-con và sống sót ngầm ăn RAM/VRAM.
  3. **Kẽ hở logic trong `plan_reap` ([child_procs.rs:63-66](file:///E:/Akunarch/app/src-tauri/src/child_procs.rs#L63-L66)):** Điều kiện `if !same_process(child, live(child.pid).as_ref()) { continue; }` bỏ qua ngay những tiến trình con trực tiếp đã tự thoát, làm sót toàn bộ các tiến trình cháu (`ppid == child.pid`, `created >= child.created`) mà nó đẻ ra trước khi thoát.
  4. **Lệch nhị phân đang cài đặt:** Đối chiếu nhị phân `%LOCALAPPDATA%\Akunarch\akunarch.exe` cho thấy bản `.exe` đang cài chưa được build kèm `child_procs.rs`.
- **Hướng sửa chính xác:**
  1. Tạo **một Win32 Job Object riêng (`ScopedJobObject` bật `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`) cho từng lệnh `run_hidden_command`** và tự động `CloseHandle` trong `Drop` ngay khi lệnh xong, timeout hoặc bị hủy — nhân Windows sẽ dọn sạch 100% con + cháu + chắt bất kể tiến trình trung gian đã thoát hay chưa.
  2. Gắn `CancellationToken` cho job đang `'running'` vào `tokio::select!` của `run_hidden_command` để hỗ trợ hủy an toàn ngay trên UI và MCP.
  3. Sửa `plan_reap`: ngay cả khi `live(child.pid)` là `None`, vẫn duyệt `snapshot` tìm hậu duệ có `ppid == child.pid` và `created >= child.created`.

---

### `BUG-06` · `[HIGH]` — Điểm mù hai chiều trong cơ chế nhường card `RTX 4080 16GB` giữa `GpuJobQueue` và `ComfyUI riêng (:8189)`
- **Vị trí:**
  - [comfyui_rieng.ps1:24-29](file:///E:/Akunarch/bin/scripts/comfyui_rieng.ps1#L24-L29)
  - [gpu_queue.rs:302-318](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L302-L318), [gpu_queue.rs:934-942](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L934-L942), [gpu_queue.rs:2061-2240](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L2061-L2240), [gpu_queue.rs:2512-2519](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L2512-L2519)
- **Kịch bản gây lỗi:**
  1. **Chiều `comfyui_rieng.ps1` → `Akunarch`:** Hàm `Get-AkunarchBusy` chỉ kiểm cổng `8188` và tiến trình `blender`, hoàn toàn **không thấy** `Hunyuan3D-2` (`sculpt_concept` ngốn `12–15 GB VRAM`), 30 giây đầu lúc `ComfyUI :8188` đang nạp PyTorch chưa mở cổng, `convert_image_to_splat_ply.py` (CUDA), hay `synthesize_local_tts.py`. Bật `comfyui_rieng.ps1` đúng lúc các worker này đang chạy sẽ đụng độ tràn `16GB VRAM`.
  2. **Chiều `Akunarch` → `:8189`:** `try_process_next_queued_job` chỉ kiểm `:8189` đúng 1 lần trước bước đầu tiên, không kiểm lại trước các bước kế tiếp trong pipeline đa bước (`sculpt_concept` → `auto_assemble`, hoặc 5 bước của `cinema_render_pipeline`), và không phát hiện được 20–30 giây đầu khi `:8189` đang khởi động chưa mở socket HTTP. Ngoài ra mỗi lần `enqueue` khi `:8189` đang bật lại sinh chồng thêm task `sleep(5s)` ([dòng 313](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L313)) và `comfyui_alive` ([dòng 2513](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L2513)) khởi tạo mới `reqwest::Client` liên tục.
- **Hướng sửa chính xác:**
  1. Trong `comfyui_rieng.ps1`: kiểm tra thêm trạng thái `status = 'running'` trong `akunarch.db` (chế độ chỉ-đọc) và ghi lockfile `%LOCALAPPDATA%\Akunarch\personal_comfyui_8189.lock` (lưu `PID` + thời gian tạo) ngay trước khi khởi chạy `python.exe main.py --port 8189`.
  2. Trong `GpuJobQueue`: kiểm tra cả lockfile (còn PID sống) lẫn HTTP `:8189` trước từng chặng nặng VRAM của pipeline đa bước, tái sử dụng 1 `reqwest::Client` dùng chung, và dùng `AtomicBool` tránh đẻ trùng timer chờ `5s`.

---

### `BUG-07` · `[HIGH]` — Sập tiến trình MCP Server (`Unhandled 'error' event`) qua kết nối WebSocket CDP `:9241`
- **Vị trí:** [cdp.mjs:12-51](file:///E:/Akunarch/mcp/akunarch-mcp/src/cdp.mjs#L12-L51) & [app.mjs:11](file:///E:/Akunarch/mcp/akunarch-mcp/src/app.mjs#L11) (`CDP_PORT = 9241`)
- **Bằng chứng mã nguồn:**
  ```javascript
  this.ws = new WebSocket(this.url);
  await new Promise((res, rej) => {
      this.ws.once('open', res);
      this.ws.once('error', rej);
  });
  ```
- **Kịch bản gây lỗi:**
  1. Khi kết nối thành công (`'open'`), listener `this.ws.once('error', rej)` chưa được gỡ và không có `this.ws.on('error', ...)` lâu dài. Khi `akunarch.exe` đóng, Hot-Swap hoặc WebView2 reset cổng `:9241` (`ECONNRESET`), sự kiện `'error'` đầu tiên gọi `rej` trên Promise đã kết thúc (âm thầm nuốt lỗi mà không dọn `this.pending`), còn sự kiện `'error'` tiếp theo không có trình đón nhận nên Node.js ném `Unhandled 'error' event` **làm sập chết toàn bộ tiến trình MCP Server (`server.mjs`)**.
  2. Bước bắt tay `connect()` không có timeout; đồng thời tại `send()` ([dòng 41-50](file:///E:/Akunarch/mcp/akunarch-mcp/src/cdp.mjs#L41-L50)), `setTimeout` được đăng ký trước `this.ws.send(...)` và `JSON.parse` ở dòng `20` không bọc `try/catch`.
- **Hướng sửa chính xác** *(lưu ý `this.open` tại dòng 34 là getter chỉ-đọc và phần tử trong `this.pending` lưu khóa tên `reject`)*:
  ```javascript
  await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error('CDP handshake timeout')), 10_000);
      const onOpen = () => { clearTimeout(timer); this.ws.off('error', onErr); resolve(); };
      const onErr = (err) => { clearTimeout(timer); this.ws.off('open', onOpen); reject(err); };
      this.ws.once('open', onOpen);
      this.ws.once('error', onErr);
  });
  this.ws.on('error', (err) => {
      for (const { reject } of this.pending.values()) reject(err);
      this.pending.clear();
      try { this.ws.close(); } catch {}
  });
  ```
  Đồng thời bọc `try/catch` quanh `JSON.parse(String(data))` và quanh `this.ws.send(...)` (nếu `send` ném lỗi thì `clearTimeout(t)` + `this.pending.delete(id)` ngay).

---

### `BUG-08` · `[HIGH]` — Race chạy đúp `connectApp()` song song khi gọi nhiều MCP tool cùng lúc & thiếu kiểm tra khi mở `akunarch.db`
- **Vị trí:** [server.mjs:16-20](file:///E:/Akunarch/mcp/akunarch-mcp/src/server.mjs#L16-L20) & [app.mjs:42-51](file:///E:/Akunarch/mcp/akunarch-mcp/src/app.mjs#L42-L51), [app.mjs:164-208](file:///E:/Akunarch/mcp/akunarch-mcp/src/app.mjs#L164-L208)
- **Kịch bản gây lỗi:**
  1. Ở lượt gọi đầu phiên khi AI gọi song song 2 tool (như `project_list` và `gpu_jobs`), cả 2 cùng thấy `!session?.open` và chạy song song 2 tiến trình `connectApp()` tranh nhau kiểm cổng `:9241`, đóng/khởi động lại `akunarch.exe`.
  2. `busyJobsFromDb()` trong `app.mjs` mở thẳng `new DatabaseSync(path, { readOnly: true })` không kiểm tra `existsSync(path)` và không đặt `timeout: 3000`, dễ văng ngoại lệ khi DB đang checkpoint hoặc mới cài lần đầu.
- **Hướng sửa chính xác:** Dùng biến khóa `let connectingPromise = null;` (single-flight) trong `app()` tại `server.mjs`; bổ sung `if (!existsSync(path)) return 0;` và `{ readOnly: true, timeout: 3000 }` bọc `try/finally { db.close(); }` trong `busyJobsFromDb()`.

---

### `BUG-09` · `[HIGH]` — Race trong MCP `ui_open_project` trả về trước khi `.glb` tải xong, làm `ui_screenshot` chụp trúng vòng xoay loading & rớt `seekSec`
- **Vị trí:**
  - [ui.mjs:16-59](file:///E:/Akunarch/mcp/akunarch-mcp/src/ui.mjs#L16-L59) (`PROBE`, `uiOpenProject`)
  - [RealPbrStageViewport.svelte:352](file:///E:/Akunarch/app/ui/src/lib/components/RealPbrStageViewport.svelte#L352), [RealPbrStageViewport.svelte:528](file:///E:/Akunarch/app/ui/src/lib/components/RealPbrStageViewport.svelte#L528)
- **Kịch bản gây lỗi:** `acquireStage` gắn thẻ `<canvas>` vào DOM ngay ở dòng `352`, trước khi `gltfLoader.loadAsync(gltfUrl)` (dòng `528`) tải và giải mã mô hình `.glb` (`50–90 MB`), còn `window.__akunarchStage` chỉ được gán sau khi `.glb` đã lên cảnh hoàn tất. Do `uiOpenProject` chỉ chờ `st.canvas === true` rồi `sleep(1500)`, với mô hình nặng mất `> 1,5s` nạp, hàm kết thúc sớm khi màn hình vẫn đang phủ `.stage-loading-overlay`, `partsCount` trả về `0`, `seekSec` bị bỏ qua vì `window.__akunarchStage` chưa tồn tại, và ở dòng `52-53` nếu hết hạn chờ mà `st.clips` vẫn rỗng thì hàm không báo lỗi.
- **Hướng sửa chính xác:** Mở rộng `PROBE` kiểm tra thêm `loading: Boolean(stage?.querySelector('.stage-loading-overlay'))`, `error: stage?.querySelector('.stage-error-banner')?.textContent || null`, và `stageReady: Boolean(window.__akunarchStage)`; chờ tới khi `st.canvas && !st.loading && st.stageReady` (hoặc ném lỗi ngay nếu `st.error` khác rỗng), đồng thời kiểm tra `if (variant === 'mechanism' && !st.clips?.length) throw ...`.

---

### `BUG-10` · `[HIGH]` — Kéo-thả file cơ khí / splat trên UI ghi đè mất mô hình Bản thật (`clockwork.glb_path`) & MCP chặn nhập
- **Vị trí:** [projects.mjs:7](file:///E:/Akunarch/mcp/akunarch-mcp/src/projects.mjs#L7), [projects.mjs:34](file:///E:/Akunarch/mcp/akunarch-mcp/src/projects.mjs#L34), [ipc.ts:76-94](file:///E:/Akunarch/app/ui/src/lib/ipc.ts#L76-L94), [ProjectsStagePanel.svelte:108-115](file:///E:/Akunarch/app/ui/src/lib/components/ProjectsStagePanel.svelte#L108-L115) vs [projects.rs:1265-1280](file:///E:/Akunarch/app/src-tauri/src/projects.rs#L1265-L1280)
- **Kịch bản gây lỗi:** Hàm `inferAssetKindFromName` gom mọi đuôi `.glb`, `.ply`, `.spz` thành `'glb'`. Khi kéo-thả `<slug>_mechanism.glb` hoặc địa hình `.ply`/`.spz` vào thẻ dự án, backend hiểu là `'glb'` và ghi đè thẳng vào `manifest.clockwork.glb_path` (làm mất đường dẫn mô hình Bản thật) thay vì lưu vào `mechanism_glb_path` hay `chunks.splat_path`. Trong khi đó `ASSET_KINDS` bên MCP `projects.mjs` thiếu `'mechanism'`, `'splat'`, `'voice'`, `'video'`.
- **Hướng sửa chính xác:** Đồng bộ tập enum hợp lệ giữa Rust, `ipc.ts` và `projects.mjs`; trong `inferAssetKindFromName`, phân nhánh `/\.(spz|ply|splat)$/i` → `'splat'` và `/_mechanism\.glb$/i` → `'mechanism'`.

---

### `BUG-11` · `[HIGH]` — Đóng gói `.zip` Ô Thế Giới Mở (`pack_chunk_zip_in_root`) rò rỉ đường dẫn ổ đĩa cục bộ `E:\...` & `.glb` nén BC7
- **Vị trí:** [workbenches.rs:670-703](file:///E:/Akunarch/app/src-tauri/src/workbenches.rs#L670-L703) & [author_live_workbenches_p2_p4.py:971-991](file:///E:/Akunarch/bin/scripts/author_live_workbenches_p2_p4.py#L971-L991)
- **Kịch bản gây lỗi:** Khi xuất gói `chunk_<planet>_<x>_<z>.zip`, `chunk_manifest.json` bên trong `.zip` ghi nguyên mảng `proj.manifest.chunks.placements` và `vn_triggers` mang đường dẫn tuyệt đối trên ổ cứng máy tác giả (`E:\Akunarch\projects\...`), không chuyển `glb_path` qua `blender_source_glb` (dễ trỏ vào bản KTX2 BC7), và tuần tự hóa khóa `"label"`/`"slug_ref"` thay vì `"title"`/`"slug"`. Khi giải nén gói `.zip` này trên môi trường khác hoặc đẩy lên Cloud, toàn bộ tham chiếu cục bộ đều đứt gãy.
- **Hướng sửa chính xác:** Chuẩn hóa các đường dẫn tài nguyên trong `chunk_manifest.json` sang đường dẫn tương đối bên trong gói `.zip` (hoặc khóa định danh `slug` chuẩn hợp đồng Selorson) và luôn đi qua `blender_source_glb` đã vá `BUG-01`.

---

### `BUG-12` · `[HIGH]` — Bẫy wildcard `[ ]`, gọi `node` trần, đọc thiếu kiểm biên độ dài file & lỗi giả 0-texture trong `optimize_glb_runtime.ps1`
- **Vị trí:** [optimize_glb_runtime.ps1:30-34](file:///E:/Akunarch/bin/scripts/optimize_glb_runtime.ps1#L30-L34), [optimize_glb_runtime.ps1:41](file:///E:/Akunarch/bin/scripts/optimize_glb_runtime.ps1#L41), [optimize_glb_runtime.ps1:57-68](file:///E:/Akunarch/bin/scripts/optimize_glb_runtime.ps1#L57-L68), [optimize_glb_runtime.ps1:76-92](file:///E:/Akunarch/bin/scripts/optimize_glb_runtime.ps1#L76-L92), [optimize_glb_runtime.ps1:105-110](file:///E:/Akunarch/bin/scripts/optimize_glb_runtime.ps1#L105-L110)
- **Kịch bản gây lỗi:**
  1. Các lệnh `Resolve-Path`, `Test-Path`, `Get-Item`, `Get-FileHash` dùng tham số `-Path` mặc định (diễn giải `[` và `]` là ký tự đại diện wildcard) thay vì `-LiteralPath`.
  2. Dòng `41` và `105` gọi trần `& node` phụ thuộc biến môi trường `PATH` của tiến trình nền.
  3. `Test-IsKtx2Glb` ([dòng 57-68](file:///E:/Akunarch/bin/scripts/optimize_glb_runtime.ps1#L57-L68)) đọc 20 byte đầu rồi gọi `$br.ReadBytes([int]$len)` mà không kiểm tra `$fs.Length -ge 20`, magic `glTF`, hay `$len -le ($fs.Length - 20)`.
  4. Dòng `110` ép cứng `if (-not (Test-IsKtx2Glb $final)) { throw 'Bản xuất không có KHR_texture_basisu' }`: với mô hình `.glb` cơ khí/kiến trúc chỉ dùng vật liệu PBR thuần màu / vertex color (0 texture ảnh), `gltf-transform uastc` không sinh extension `KHR_texture_basisu`, làm script báo lỗi giả dù file hoàn toàn hợp lệ.
- **Hướng sửa chính xác:** Chuyển toàn bộ sang `-LiteralPath`; phân giải đường dẫn `node.exe` tường minh; kiểm tra biên header trong `Test-IsKtx2Glb`; chỉ bắt buộc `KHR_texture_basisu` khi mô hình nguồn có ít nhất 1 ảnh texture (`$imagesMaster -gt 0`).

---

### `BUG-13` · `[HIGH]` — Độc cache 60 phút trên giao thức `akunmedia://` làm WebView2 hiển thị lì `.glb` và ảnh xem trước cũ sau khi dựng lại
- **Vị trí:** [media_protocol.rs:273-281](file:///E:/Akunarch/app/src-tauri/src/media_protocol.rs#L273-L281) & [ipc.ts:34-38](file:///E:/Akunarch/app/ui/src/lib/ipc.ts#L34-L38)
- **Kịch bản gây lỗi:** `handle_akunmedia_request` gắn cứng header `Cache-Control: public, max-age=3600` trong khi `mediaUrl(rawPath)` chỉ sinh URL tĩnh `http://akunmedia.localhost/file?path=...` không kèm dấu thời gian sửa đổi. Mỗi khi Blender ghi đè bản `.glb` mới hoặc ảnh `<slug>_preview_1080p.png` mới vào đúng đường dẫn cũ, WebView2 lấy thẳng dữ liệu cũ trong HTTP cache suốt 60 phút, khiến cả tác giả lẫn ảnh chụp nghiệm thu 4 góc qua MCP nhìn thấy bản cũ.
- **Hướng sửa chính xác:** Đổi sang `Cache-Control: no-cache` kết hợp header `ETag: "<size>-<mtime_ns>"` và xử lý `If-None-Match` trả `304 Not Modified` trong `media_protocol.rs` — đảm bảo file vừa đổi trên đĩa là nạp mới ngay lập tức mà vẫn giữ tốc độ cache tức thì khi file chưa đổi.

---

### `BUG-14` · `[HIGH]` — Lệch khóa tuần tự hóa JSON của `ChunkPlacementItem` làm mất tên và định danh công trình trên Thế Giới Mở
- **Vị trí:** [projects.rs:80-97](file:///E:/Akunarch/app/src-tauri/src/projects.rs#L80-L97) vs [types.ts:181-191](file:///E:/Akunarch/app/ui/src/lib/types.ts#L181-L191) & [OpenWorldChunkWorkbench.svelte:1815](file:///E:/Akunarch/app/ui/src/lib/components/OpenWorldChunkWorkbench.svelte#L1815)
- **Kịch bản gây lỗi:** Struct Rust khai báo `#[serde(default, alias = "title")] pub label: String` và `#[serde(default, alias = "slug")] pub slug_ref: Option<String>`. Thuộc tính `alias` chỉ chấp nhận tên phụ lúc đọc vào, còn lúc trả JSON sang UI Rust xuất ra `"label"` và `"slug_ref"`, trong khi TypeScript/Svelte đọc `pl.title` và `pl.slug` → tên mọi công trình đặt vào ô bản đồ bị trống rỗng (`undefined`).
- **Hướng sửa chính xác:** Đổi sang `#[serde(rename = "title", alias = "label", default)]` và `#[serde(rename = "slug", alias = "slug_ref", default)]` trong `projects.rs`.

---

### `BUG-15` · `[HIGH]` — Treo cứng nút `"⏳ Đã xếp hàng"` suốt phiên khi bấm tạo ảnh xem trước trên sân khấu 3D
- **Vị trí:** [RealPbrStageViewport.svelte:247-264](file:///E:/Akunarch/app/ui/src/lib/components/RealPbrStageViewport.svelte#L247-L264) & [+page.svelte:84-94](file:///E:/Akunarch/app/ui/src/routes/+page.svelte#L84-L94)
- **Kịch bản gây lỗi:** `requestPreviewCard()` gọi `api.gpuEnqueueJob(null, 'blender', ...)` với `project_id = null`. Khi job chạy xong, `+page.svelte:88` kiểm tra `if (j.project_id !== null)` trả `false` nên không làm tươi danh sách dự án, ảnh mới không cập nhật lên thẻ và biến `previewQueued` kẹt cứng ở `true` cho tới khi đổi sang dự án khác (kể cả khi job thất bại hoặc bị hủy).
- **Hướng sửa chính xác:** Trong `GpuJobQueue::enqueue` ([gpu_queue.rs:215](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L215)), nếu `input.project_id` là `None` mà `payload.project_slug` có giá trị thì tự tra bảng `projects` điền luôn `project_id`; đồng thời lưu `previewJobId` ở `RealPbrStageViewport.svelte` để hạ cờ `previewQueued = false` ngay khi job kết thúc.

---

### `BUG-16` · `[HIGH]` — Rò rỉ `85–90 MB VRAM` WebGL2 khi bị thu hồi renderer giữa lúc tải `.glb` bất đồng bộ & thiếu `try/finally` khi chụp 2K
- **Vị trí:**
  - [RealPbrStageViewport.svelte:352-375](file:///E:/Akunarch/app/ui/src/lib/components/RealPbrStageViewport.svelte#L352-L375), [RealPbrStageViewport.svelte:501-534](file:///E:/Akunarch/app/ui/src/lib/components/RealPbrStageViewport.svelte#L501-L534)
  - [VnDirectorStagePanel.svelte:259-281](file:///E:/Akunarch/app/ui/src/lib/components/VnDirectorStagePanel.svelte#L259-L281), [VnDirectorStagePanel.svelte:353-366](file:///E:/Akunarch/app/ui/src/lib/components/VnDirectorStagePanel.svelte#L353-L366), [VnDirectorStagePanel.svelte:394-450](file:///E:/Akunarch/app/ui/src/lib/components/VnDirectorStagePanel.svelte#L394-L450)
  - [OpenWorldChunkWorkbench.svelte:556-567](file:///E:/Akunarch/app/ui/src/lib/components/OpenWorldChunkWorkbench.svelte#L556-L567), [OpenWorldChunkWorkbench.svelte:646](file:///E:/Akunarch/app/ui/src/lib/components/OpenWorldChunkWorkbench.svelte#L646), [OpenWorldChunkWorkbench.svelte:756-824](file:///E:/Akunarch/app/ui/src/lib/components/OpenWorldChunkWorkbench.svelte#L756-L824)
- **Kịch bản gây lỗi:**
  1. **Thiếu kiểm tra `|| tornDown` sau `loadAsync`:** Khi sân khấu khác hoặc sự kiện nhường VRAM GPU gọi `onEvict` đúng lúc `gltfLoader.loadAsync` đang tải `.glb`, `cleanupFn` chạy đặt `tornDown = true` nhưng `disposed` vẫn là `false`. Ngay khi `loadAsync` trả về, dòng `if (disposed)` cho lọt toàn bộ cây mô hình `.glb` (`~90 MB VRAM`) vào `scene` đã dọn, gắn thêm listener lên canvas dùng chung, và khi unmount sau đó `cleanupFn` thấy `if (tornDown) return;` nên thoát sớm không bao giờ `disposeObject3DDeep` khối `.glb` đó.
  2. **Cửa sổ mù trước khi gán `cleanupFn` / `teardown`:** Cả 3 sân khấu đều gọi `await getSharedKtx2Loader(renderer)` và cấp phát `PMREMGenerator` / `msaaTarget` trước khi gán hàm vào biến `cleanupFn`/`teardown`; nếu bị evict đúng nhịp chờ này, `onEvict` gọi vào `null` làm rò `lease` và render target.
  3. **Rò rỉ 4 texture địa hình 2K (`~85 MB VRAM`) & chụp 2K không `try/finally`:** `OpenWorldChunkWorkbench.svelte:646` nạp 4 texture PBR 2K vào `s.textures` nhưng `teardown()` không gọi `.dispose()` trực tiếp trên `s.textures` (nếu lưới địa hình chưa tạo thì `disposeObject3DDeep(scene)` bỏ sót toàn bộ 4 texture này). Ngoài ra `captureMangaPlates2K` (`dòng 756`) và `captureBackdropDataUrl` (`VnDirectorStagePanel.svelte:394`) đổi kích thước renderer lên `2560×1440` và gán `scene.overrideMaterial = depthMat` mà không bọc `try/finally`.
- **Hướng sửa chính xác:** Gộp trạng thái dừng thành điều kiện `if (disposed || tornDown || !lease.active)` ở mọi điểm sau `await`/callback; đăng ký `cleanupFn` ngay khi vừa nhận `lease`; gọi tường minh `t.dispose()` cho mọi texture trong `s.textures` ở `teardown()`; bọc `try/finally` khôi phục kích thước, `overrideMaterial` và `depthMat.dispose()` trong cả 2 hàm chụp 2K.

---

## 4. Chi Tiết Các Lỗi Mức `[MEDIUM]`

### `BUG-17` · `[MEDIUM]` — `open_akunarch_db_at` chạy lại toàn bộ DDL + 6 lệnh `ALTER TABLE` đồng bộ trên luồng async mỗi lần mở kết nối
- **Vị trí:** [db.rs:41-58](file:///E:/Akunarch/app/src-tauri/src/db.rs#L41-L58), [db.rs:149-158](file:///E:/Akunarch/app/src-tauri/src/db.rs#L149-L158)
- **Kịch bản gây lỗi:** Mỗi lần poll danh sách job, cập nhật tiến độ `%` hay ghi log, `open_akunarch_db_at` đều chạy lại toàn bộ `init_schema` gồm 6 lệnh `CREATE TABLE IF NOT EXISTS` và 6 lệnh `ALTER TABLE world_chunks ADD COLUMN ...` (bắt SQLite parse schema và ném lỗi `duplicate column name` ngầm 6 lần trên mỗi kết nối), gây giữ khóa schema không cần thiết và chặn luồng async Tokio.
- **Hướng sửa chính xác:** Lưu tập đường dẫn DB đã khởi tạo schema vào `OnceLock<Mutex<HashSet<PathBuf>>>` để `init_schema` chỉ chạy đúng 1 lần cho mỗi file DB; các lượt mở sau chỉ cấu hình `PRAGMA` kết nối (`foreign_keys = ON`, `busy_timeout = 5000`).

---

### `BUG-18` · `[MEDIUM]` — Bỏ sót kiểm định văn xuôi Rule #34/#36 khi `stage_vn.episode_json_path` chưa gán & thiếu cảnh báo gói `.zip` cho `vn_episode`
- **Vị trí:** [workbenches.rs:1244-1266](file:///E:/Akunarch/app/src-tauri/src/workbenches.rs#L1244-L1266) & [selorson_sync.rs:608-630](file:///E:/Akunarch/app/src-tauri/src/selorson_sync.rs#L608-L630)
- **Kịch bản gây lỗi:** `load_or_init_vn_episode_in_root` khởi tạo `stage_vn/episode.json` trên đĩa nhưng chưa lưu đường dẫn vào `manifest.stage_vn.episode_json_path`. Nếu kịch bản được sửa trực tiếp trên đĩa bằng Vibecode, `audit_project_for_sync` thấy `episode_json_path` là `None` nên bỏ qua hoàn toàn `lint_vn_episode_prose` (kiểm định phương ngữ Nam Bộ Rule #36 và điển tích ngầm Rule #34). Đồng thời dự án `kind == "vn_episode"` chưa đóng gói `episode_zip_path` cũng không được cảnh báo trước khi đồng bộ.
- **Hướng sửa chính xác:** Truyền thêm `project_folder` vào `audit_project_for_sync` để tự fallback kiểm tra `<project_folder>/stage_vn/episode.json` khi tồn tại, và bổ sung kiểm tra bắt buộc `stage_vn.episode_zip_path` cho dự án `kind == "vn_episode"`.

---

### `BUG-19` · `[MEDIUM]` — Đổi `slug` dự án (`relocate_manifest_paths`) bỏ sót đường dẫn cơ khí, ảnh xem trước và tài nguyên trong `episode.json`
- **Vị trí:** [projects.rs:673-731](file:///E:/Akunarch/app/src-tauri/src/projects.rs#L673-L731)
- **Kịch bản gây lỗi:** Khi đổi `slug` dẫn tới đổi tên thư mục dự án, `relocate_manifest_paths` dời các đường dẫn cơ bản nhưng bỏ sót `manifest.clockwork.mechanism_glb_path`, `manifest.clockwork.preview_render_path`, và các đường dẫn tuyệt đối nằm trong `stage_vn/episode.json`, khiến Sa bàn cơ khí, ảnh xem trước và âm thanh VN báo mất file ngay sau khi đổi tên.
- **Hướng sửa chính xác:** Bổ sung `relocate_opt_path` cho `mechanism_glb_path`, `preview_render_path` và cập nhật tiền tố thư mục bên trong `stage_vn/episode.json` nếu file tồn tại.

---

### `BUG-20` · `[MEDIUM]` — Kiểm định chế độ chỉ-đọc `co_writer.db`, thiếu gốc `E:\Akunarch\concepts` trong `akunmedia://` & lệch hàm quét ảnh Canon
- **Vị trí:**
  - [cowriter_bridge.rs:43-68](file:///E:/Akunarch/app/src-tauri/src/cowriter_bridge.rs#L43-L68), [cowriter_bridge.rs:227-260](file:///E:/Akunarch/app/src-tauri/src/cowriter_bridge.rs#L227-L260)
  - [cowriter.mjs:8-11](file:///E:/Akunarch/mcp/akunarch-mcp/src/cowriter.mjs#L8-L11)
  - [seed_live_projects.py:44-59](file:///E:/Akunarch/bin/scripts/seed_live_projects.py#L44-L59)
  - [media_protocol.rs:14-24](file:///E:/Akunarch/app/src-tauri/src/media_protocol.rs#L14-L24)
- **Kết quả kiểm toán & kịch bản lỗi:**
  1. **An toàn chỉ-đọc:** Toàn bộ 3 nơi mở `co_writer.db` (Rust, Node MCP, Python script) đều đã khóa chỉ-đọc (`SQLITE_OPEN_READ_ONLY` / `readOnly: true` / `?mode=ro` kèm `PRAGMA query_only = ON`), không có nhánh nào mở quyền ghi.
  2. **Các kẽ hở cần gia cố:**
     - `cowriter.mjs:9`: nên truyền `{ readOnly: true, timeout: 3000 }` và bọc `try { db.exec('PRAGMA query_only = ON'); } catch (e) { db.close(); throw e; }` tránh rò handle nếu DB đang bận.
     - `seed_live_projects.py:45-59`: nối chuỗi URI `f"file:{COWRITER_DB.as_posix()}?mode=ro"` chưa mã hóa `%`/`?`/`#` bằng `urllib.parse.quote` và dùng `except Exception: pass` nuốt sạch lỗi; ở `cowriter_bridge.rs:51` nên mã hóa dấu `?` → `%3F`.
     - `media_protocol.rs:14-24`: `allowed_media_roots()` hiện chỉ cho phép `E:\Tools-3D\concepts` mà thiếu `E:\Akunarch\concepts` — sẽ trả `403 FORBIDDEN` ngay khi dự án liên kết trực tiếp tới bộ 34 ảnh chuẩn hóa tại `E:\Akunarch\concepts\great_houses_locked_3d\`.
     - `cowriter_bridge.rs:227-260`: chỉ quét nông cấp 1 thư mục `concepts` theo 15 tên cũ, chưa cập nhật theo cấu trúc `great_houses_locked_3d\`.
- **Hướng sửa chính xác:** Bổ sung `timeout: 3000` + đóng DB khi lỗi ở `cowriter.mjs`, mã hóa URI chuẩn cho đường dẫn SQLite ở Python/Rust, thêm `E:\Akunarch\concepts` vào `allowed_media_roots()`, và cập nhật bộ quét kho ảnh Canon.

---

### `BUG-21` · `[MEDIUM]` — Rò rỉ file handle log, cây tiến trình con & ghi đè file trùng tên khác `subfolder` trong `comfy_run_workflow.py`
- **Vị trí:** [comfy_run_workflow.py:83-96](file:///E:/Akunarch/bin/scripts/comfy_run_workflow.py#L83-L96), [comfy_run_workflow.py:130-155](file:///E:/Akunarch/bin/scripts/comfy_run_workflow.py#L130-L155)
- **Kịch bản gây lỗi:**
  1. `start_server` mở `log = open(log_path, "w", ...)` truyền vào `Popen` nhưng không bao giờ `log.close()` ở tiến trình cha (kể cả khi server lỗi sớm ném `RuntimeError`).
  2. Khối `finally` gọi `server.terminate()` / `server.kill()` trên Windows chỉ diệt tiến trình `python.exe` gốc, không diệt cây tiến trình con nếu custom node sinh worker phụ.
  3. Dòng `132` nối thẳng `f["filename"]` vào `out_dir` mà bỏ qua phân cấp `subfolder` và chưa làm sạch `Path(f["filename"]).name`, dễ ghi đè nếu nhiều node xuất file trùng tên ở các subfolder khác nhau.
- **Hướng sửa chính xác:** Đóng `log.close()` ngay sau `Popen` trong `try/finally`; dùng `taskkill /PID <pid> /T /F` khi server quá hạn tắt; chuẩn hóa `Path(f["filename"]).name` kèm tiền tố `subfolder` an toàn khi lưu kết quả.

---

### `BUG-22` · `[MEDIUM]` — Xóa nhầm `E:\Tools-3D\baked_pbr\*`, nguy cơ xóa nhầm `BAKED_DIR`, rò `%TEMP%` & gọi trần `main()` khi `import`
- **Vị trí:**
  - [bake_canonical_monument.py:113-119](file:///E:/Akunarch/bin/scripts/bake_canonical_monument.py#L113-L119)
  - [render_mechanism_intro.py:134-138](file:///E:/Akunarch/bin/scripts/clockwork/render_mechanism_intro.py#L134-L138)
  - [assemble_mechanism_glb.py:76](file:///E:/Akunarch/bin/scripts/clockwork/assemble_mechanism_glb.py#L76), [assemble_mechanism_glb.py:174](file:///E:/Akunarch/bin/scripts/clockwork/assemble_mechanism_glb.py#L174)
  - [render_glb_preview_card.py:174-195](file:///E:/Akunarch/bin/scripts/render_glb_preview_card.py#L174-L195)
- **Kịch bản gây lỗi:**
  1. `bake_canonical_monument.py:113-119` xóa toàn bộ mọi file trong `E:\Tools-3D\baked_pbr\*` ở khối `finally`, có thể xóa mất texture PBR dùng chung của công trình khác.
  2. `render_mechanism_intro.py:138` gọi trần `main()` ở top-level thiếu `if __name__ == "__main__":`, và dòng `135` gọi `shutil.rmtree(amg.kit.BAKED_DIR, ignore_errors=True)` (chỉ an toàn khi `build_scene` đã đổi `BAKED_DIR` sang thư mục tạm).
  3. `assemble_mechanism_glb.py:76` và `render_glb_preview_card.py:174` tạo `tempfile.mkdtemp(...)` nhưng dọn dẹp ở ngoài `try/finally`, để lại rác texture PNG trong `%TEMP%` mỗi khi kiểm định bánh răng hoặc render gặp lỗi.
- **Hướng sửa chính xác:** Bỏ vòng xóa `DEFAULT_BAKED_DIR.glob("*")` trong `bake_canonical_monument.py`; bọc `try/finally` dọn đúng biến thư mục tạm cục bộ `tmp_dir` cho `assemble_mechanism_glb.py` và `render_glb_preview_card.py`; thêm `if __name__ == "__main__": main()` vào `render_mechanism_intro.py`.

---

### `BUG-23` · `[MEDIUM]` — Lỗi Unicode OpenCV trên Windows, sập `compose_compare.ps1` với đường dẫn tương đối, FFmpeg lẻ pixel & trần 200 job ở `gpu_wait`
- **Vị trí:**
  - [convert_image_to_splat_ply.py:164](file:///E:/Akunarch/bin/scripts/convert_image_to_splat_ply.py#L164), [convert_image_to_splat_ply.py:192](file:///E:/Akunarch/bin/scripts/convert_image_to_splat_ply.py#L192)
  - [compose_compare.ps1:5](file:///E:/Akunarch/bin/scripts/compose_compare.ps1#L5), [compose_compare.ps1:34](file:///E:/Akunarch/bin/scripts/compose_compare.ps1#L34)
  - [render_clockwork_intro.py:46-47](file:///E:/Akunarch/bin/scripts/render_clockwork_intro.py#L46-L47), [render_cinema_sequence.py:210-211](file:///E:/Akunarch/bin/scripts/render_cinema_sequence.py#L210-L211), [render_mechanism_intro.py:54](file:///E:/Akunarch/bin/scripts/clockwork/render_mechanism_intro.py#L54)
  - [gpu.mjs:43-44](file:///E:/Akunarch/mcp/akunarch-mcp/src/gpu.mjs#L43-L44)
- **Kịch bản gây lỗi:**
  1. `cv2.imread` / `cv2.imwrite` trên Windows dùng ANSI C API nên lỗi khi đường dẫn ảnh đầu vào có dấu Tiếng Việt.
  2. `compose_compare.ps1:34` gọi `New-Item -ItemType Directory -Force -Path (Split-Path $Out)` sập ngay khi truyền tên file tương đối `-Out CMP_real.png` (như chính ví dụ `.EXAMPLE` ở dòng 5) vì `Split-Path` trả chuỗi rỗng `""`.
  3. Các script render video truyền thẳng `--width`/`--height` sang `libx264 -pix_fmt yuv420p` không ép số chẵn, làm lỗi bước đóng gói MP4 cuối nếu truyền kích thước lẻ.
  4. `gpuWait` trong `gpu.mjs` chỉ lấy 200 job mới nhất (`gpuJobs(session, 200)`) thay vì truy vấn trực tiếp theo `job_id`.
- **Hướng sửa chính xác:** Dùng `np.fromfile` + `cv2.imdecode`/`cv2.imencode` trong `convert_image_to_splat_ply.py`; kiểm tra `if ($dir) { New-Item ... }` trong `compose_compare.ps1`; ép chẵn `w = max(2, w - (w % 2))` trước khi render video; bổ sung lệnh IPC đọc trực tiếp `gpu_get_job(job_id)` cho `gpuWait`.

---

### `BUG-24` · `[MEDIUM]` — Upload âm thanh trong Cinema ghi đè mất `audio_paths`, lấy sai index khi tải trùng tên & bước `comfyui_enabled` chưa nối thực thi
- **Vị trí:**
  - [CinemaVfxTimelinePanel.svelte:241-257](file:///E:/Akunarch/app/ui/src/lib/components/CinemaVfxTimelinePanel.svelte#L241-L257)
  - [VnDirectorStagePanel.svelte:659-676](file:///E:/Akunarch/app/ui/src/lib/components/VnDirectorStagePanel.svelte#L659-L676)
  - [projects.rs:1325-1330](file:///E:/Akunarch/app/src-tauri/src/projects.rs#L1325-L1330) (`push_unique_path`)
  - [gpu_queue.rs:2069-2077](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L2069-L2077)
- **Kịch bản gây lỗi:**
  1. Trong `CinemaVfxTimelinePanel.svelte`, ngay sau khi `projectsUploadAssetBytes` ghi file âm thanh mới vào `updated.manifest.audio_paths`, dòng `251`/`254` lại truyền biến `draft` cũ (vẫn giữ mảng `audio_paths` cũ) vào `onSaveManifest`, xóa sạch phần tử vừa thêm trong `audio_paths`.
  2. Cả Cinema lẫn VN đều lấy phần tử cuối `audio_paths[audio_paths.length - 1]` làm file vừa tải lên, nhưng nếu người dùng tải đè bản thu mới trùng tên file cũ đã nằm ở đầu mảng, `push_unique_path` không đổi vị trí nên UI gán nhầm sang một file khác ở cuối mảng.
  3. Nhánh `if comfyui_enabled` trong `cinema_render_pipeline` ([gpu_queue.rs:2069-2077](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L2069-L2077)) hiện chỉ đặt tiến độ `38%` và gọi `/free` chứ chưa gọi `comfy_run_workflow.py`.
- **Hướng sửa chính xác:** Cho API upload trả kèm đường dẫn file vừa lưu `saved_path` và cập nhật `draft = structuredClone(updated.manifest)` trước khi lưu; gắn nhãn rõ trạng thái hoặc nối nhánh `comfy_workflow` thật cho tùy chọn ComfyUI trong Cinema.

---

### `BUG-25` · `[MEDIUM]` — Bấm mở thư mục dự án mở đúp 2 cửa sổ Windows Explorer cùng lúc
- **Vị trí:** [ipc.ts:118-125](file:///E:/Akunarch/app/ui/src/lib/ipc.ts#L118-L125) & [lib.rs:245-268](file:///E:/Akunarch/app/src-tauri/src/lib.rs#L245-L268)
- **Kịch bản gây lỗi:** `openPathInExplorer` gọi `await openPath(path)` của plugin opener thành công nhưng thiếu `return`, nên chạy luôn lệnh dự phòng `await invoke('studio_open_in_explorer', { path })` bên dưới, làm bật lên 2 cửa sổ Explorer.
- **Hướng sửa chính xác:** Chỉ gọi duy nhất `invoke('studio_open_in_explorer', { path })` (hỗ trợ chuẩn cả mở thư mục lẫn `/select,<file>` trên Windows).

---

### `BUG-26` · `[MEDIUM]` — Mất trắng nội dung tác giả đang gõ dở trên form khi có job GPU nền bất kỳ hoàn tất
- **Vị trí:** [ProjectsStagePanel.svelte:95-106](file:///E:/Akunarch/app/ui/src/lib/components/ProjectsStagePanel.svelte#L95-L106) & [CinemaVfxTimelinePanel.svelte:70-136](file:///E:/Akunarch/app/ui/src/lib/components/CinemaVfxTimelinePanel.svelte#L70-L136)
- **Kịch bản gây lỗi:** Khi một job GPU nền chạy xong, `+page.svelte` gọi `projectsList()` tạo object `selectedProject` mới, kích hoạt `$effect` ở cả 2 panel nạp đè lại toàn bộ biến form (`editTitle`, `editDescVi`, `parts`, `keyframes`, `subtitles`) từ đĩa, làm mất nội dung đang sửa dở chưa kịp bấm Lưu.
- **Hướng sửa chính xác:** Chỉ nạp lại toàn bộ form khi đổi `selectedProject.slug` hoặc khi form chưa có thay đổi (`!isDirty`); khi `isDirty === true`, chỉ đồng bộ các trường đường dẫn đầu ra do GPU sinh.

---

### `BUG-27` · `[MEDIUM]` — Rò rỉ `> 3.600 PDH_HQUERY handles / giờ` trong `vram_win32.rs` khi bộ đếm PDH không khả dụng
- **Vị trí:** [vram_win32.rs:212-233](file:///E:/Akunarch/app/src-tauri/src/vram_win32.rs#L212-L233), [vram_win32.rs:311-320](file:///E:/Akunarch/app/src-tauri/src/vram_win32.rs#L311-L320) & [gpu_queue.rs:380-381](file:///E:/Akunarch/app/src-tauri/src/gpu_queue.rs#L380-L381)
- **Kịch bản gây lỗi:** Trong `open()`, nếu `PdhOpenQueryW` thành công nhưng `PdhAddEnglishCounterW` trả mã khác `0`, hàm trả về `None` mà quên gọi `PdhCloseQuery(query)`. Do `*guard` vẫn giữ `None` và vòng đo VRAM nền chạy mỗi `1 giây`, ứng dụng mở thêm và bỏ rò 1 `PDH_HQUERY` handle mỗi giây (`3.600 handles/giờ`).
- **Hướng sửa chính xác:** Gọi `PdhCloseQuery(query)` ngay trong nhánh lỗi của `open()` (kèm `Drop` cho `struct Pdh`), và lưu trạng thái `Unavailable` để không thử mở lại mỗi giây khi máy không có bộ đếm PDH.

---

## 5. Chi Tiết Các Lỗi Mức `[LOW]`

### `BUG-28` · `[LOW]` — Lệch số phần tử tuple trả về trong `_propagate` tại `clockwork/mechanism.py` (`3-tuple` vs `4-tuple`)
- **Vị trí:** [mechanism.py:151-198](file:///E:/Akunarch/bin/scripts/clockwork/mechanism.py#L151-L198) (`_propagate`)
- **Kịch bản gây lỗi:** Khi `m.escape_gear not in m.gears`, dòng `170` trả sớm tuple **3 phần tử** `return info, parent, adj`, trong khi dòng `198` ở cuối hàm trả về tuple **4 phần tử** `return info, parent, adj, link`! Bất kỳ hàm kiểm định hoặc giải truyền động nào giải nén đủ 4 giá trị `info, parent, adj, link = _propagate(m)` sẽ nổ `ValueError: not enough values to unpack (expected 4, got 3)` thay vì trả báo cáo lỗi truyền động tử tế khi cấu hình thiếu `escape_gear`.
- **Hướng sửa chính xác:** Khởi tạo `link: dict[str, str] = {}` trước dòng `169` và trả đồng nhất `return info, parent, adj, link` ở cả dòng `170` lẫn dòng `198`.

---

## 6. Thứ Tự Ưu Tiên Xử Lý Khuyến Nghị

1. **Đợt Vá 1 — Khóa An Toàn Dữ Liệu & Cổng Xuất Bản Selorson (`CRITICAL`):**
   - Vá `BUG-03` (ghi nguyên tử `.tmp` + `rename` cho `project.akun.json`, tách `read_manifest_strict` cấm ghi đè manifest rỗng, thêm Mutex theo `slug` + SQLite `Transaction`).
   - Vá `BUG-01` (`blender_source_glb` kiểm `"KHR_texture_basisu"` thay vì mù quáng lấy `_master`) và `BUG-02` (`audit_project_for_sync` kiểm `mechanism_glb_path` + `placements` + chặn `.glb` nén `BC7` thiếu bản gốc).
2. **Đợt Vá 2 — Ổn Định Hàng Đợi GPU, Tiến Trình Con & Cổng MCP (`HIGH` Hạ Tầng):**
   - Vá `BUG-04` (`AND status = 'queued'`), `BUG-05` (`ScopedJobObject` cho từng lệnh + hủy job `running` + sửa `plan_reap`), `BUG-06` (nhường card 2 chiều với `:8189`), `BUG-07` / `BUG-08` / `BUG-09` (chống sập `cdp.mjs`, single-flight `connectApp()`, chờ `.glb` nạp xong trong `ui_open_project`), và `BUG-11` / `BUG-12`.
3. **Đợt Vá 3 — Sân Khấu WebGL2, Giao Thức Media & Đồng Bộ IPC (`HIGH` UI + `MEDIUM`/`LOW`):**
   - Vá `BUG-10`, `BUG-13` (`ETag` + `no-cache` trên `akunmedia://`), `BUG-14` (`ChunkPlacementItem`), `BUG-15` (`previewQueued`), `BUG-16` (dọn VRAM WebGL2 khi eviction & `try/finally` chụp 2K), cùng nhóm `BUG-17`..`BUG-28`, sau đó mới gộp build `Hot-Swap` vào `%LOCALAPPDATA%\Akunarch\akunarch.exe` khi tác giả cho phép.
