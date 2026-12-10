# Log lần chạy — 2026-12-02 · Claude · Đợt 2 Phần C: Trạm Mây Colab trong Akunarch

| Mục | Nội dung |
|---|---|
| Bắt đầu – kết thúc | `~19:30` – `~21:20` (ước, không ghi giờ lúc mở phiên) |
| Kế hoạch / ledger | `E:\Selorson-Ecosystem\cloud\CLOUD_UI_PLAN.md` (Mục 0, 1, 2, 4) · `E:\Selorson-Ecosystem\cloud\COLAB_LEDGER.md` (mục Đợt 2) |
| Mục tiêu lần chạy | Thẻ Trạm Mây trong Akunarch theo nhịp "Anh chọn → Máy tự chạy → Anh duyệt": tick việc TRELLIS.2 có ảnh thu nhỏ, bảng xác nhận + ước tính CU, tự gọi cầu nối SSH (khóa chung với FilmForge), kết quả `.glb` chờ duyệt + xoay coi 4 góc + Gắn/Đúc lại, nén KTX2 trên mây cho `.glb` đã tick, đồng bộ `akunarch-mcp`. |
| Trạng thái cuối | ✅ xong (chưa Hot-Swap, chưa commit/push theo lệnh) |

## 1. Việc đã làm
- **Rust · mô-đun mới `app/src-tauri/src/cloud_bridge.rs`:**
  - `CloudBridge` gọi `colab_ssh_bridge.py up --owner akunarch --mode <gói> --gpus <danh sách> --idle-min 15 --events` rồi đọc từng dòng `SELORSON_EVENT=`.
  - Lúc nhận `ready`, nạp `conn.txt` vào RAM và xóa tệp ngay.
  - Khóa `session.lock` dùng chung với FilmForge: app kia đang giữ thì Akunarch xếp chờ, không đụng khóa hay máy của app kia.
  - Có bảng xác nhận (`build_preview`) và ước tính CU theo số đo L4 trong `COLAB_LEDGER.md`.
  - Nén KTX2 qua `POST /selorson/ktx2`: bản JPEG gốc cất ở `_master/`, bản `_master` cũ khác nội dung thì chuyển sang `history/`.
  - Nút Dừng & trả máy luôn kiểm còn 0 máy. Thoát app thì tự trả máy.
- **Rust · `gpu_queue.rs`:**
  - Thêm 7 trường cài đặt mây, đều có `#[serde(default)]`.
  - Làn Remote chỉ nhận việc anh đã tick (`approve_remote_jobs`).
  - Chế độ SSH chờ cầu nối báo `ready`. Chạm trần chi thì tạm dừng, chờ anh chọn.
  - Xong hết việc thì trả máy, hoặc giữ máy chờ duyệt theo cài đặt.
  - Kết quả `.glb` về trạng thái `cloud_review = pending`.
  - Gắn: chép vào `projects/<slug>/parts/<tên>.glb` (nơi `import_sculpt` đọc). Trùng tên thì phải xác nhận, bản cũ cất `parts/_history/`.
  - Đúc lại: tạo việc mới chờ tick, đổi seed cho mọi `KSampler`, cho đổi ảnh.
- **Rust · `lib.rs`:** thêm 11 lệnh `cloud_*`, phát sự kiện `akunarch://cloud-progress`, và móc `RunEvent::Exit` để trả máy khi thoát app.
- **Giao diện:**
  - `CloudStationPanel.svelte`: cài đặt Mục 2, danh sách tick có ảnh nền trắng thu nhỏ, thanh tiến độ (nút mở trang cho phép Drive, Thử lại, Chạy không lưu Drive, Chạy tiếp +1 CU, ⏹ Dừng & trả máy ngay), mục duyệt kết quả, mục nén KTX2.
  - `CloudPushDialog.svelte`: bảng xác nhận.
  - `GlbReviewViewer.svelte`: xoay coi 4 góc, mượn renderer WebGL dùng chung.
  - `GpuQueuePanel.svelte`: ô dán URL#Token chỉ hiện khi chọn "Dán tay".
- **MCP:** thêm `comfy_cloud_status` và `comfy_cloud_push_selected` (20 tool). Không có chế độ đẩy tất cả, không có cờ bỏ qua Drive.
- **Kiểm thử:**
  - `cargo test -j 8 --lib`: **96/96** (82 cũ + 14 mới; chạy liền 4 lượt đều xanh).
  - `svelte-check`: **0 lỗi 0 cảnh báo**.
  - `npm test` (UI): **47/47**.
  - MCP: **40/40** (1 bài bỏ qua sẵn có, bài chạy app thật).
  - Python: `bin/scripts/tests` **20/20**, `clockwork/tests` **279/279**, cầu nối chung `cloud/tests` **23/23**, `monuments/tests` **139/140** (bài đỏ là lỗi sẵn có, xem mục 4).
  - Đã cố ý phá cờ Drive một lần để chứng minh test bắt được lỗi.

## 2. Lỗi gặp & cách xử lý
- **Kiểm toán `ponytail-review` (9 điểm):**
  - Đã vá:
    - Nút Dừng có thể giết nhầm tiến trình khác trùng pid → chỉ giết khi pid đúng là `python.exe`.
    - Đẩy thêm lúc đang chờ FilmForge hoặc đang trả máy thì món rớt mất → giờ gom theo bước của lượt; đang trả máy thì báo đẩy lại sau.
    - Đọc tiếp stdout tới hết, để cầu nối không vỡ ống khi đang sao lưu Drive.
    - Nén KTX2 cũng tôn trọng trần chi.
    - Chặn nén trùng 1 tệp đang nén.
    - Tệp đổi trong lúc nén thì không thay bản chạy.
    - UI không xóa tick khi nạp lại danh sách.
    - Đổi thứ tự bộ đếm việc để lệnh trả máy không chen vào khe giữa.
  - Giữ nguyên: điểm 9 (`is_pid_alive`), lý do ở Ruling.
- **Kiểm toán `selorson-audit` (9 điểm):**
  - Đã vá:
    - Đổi cách nối khi lượt đang chạy làm mồ côi máy mây → chặn đổi, Dừng đi theo phiên thật, ưu tiên kết nối SSH trong RAM.
    - Dừng báo "trả sạch" mà chưa kiểm → luôn chạy `down` để kiểm 0 máy, và kiểm lại khóa ngay trước `down`.
    - Đẩy chen lúc đang Dừng → thêm cờ `stopping`, khóa nút Đẩy.
    - Thoát app có thể cắt ngang việc trả máy → lúc thoát chỉ chờ 5 giây rồi chạy `down`, trần tổng 150 giây.
    - Bỏ `skip_drive_once` khỏi MCP.
    - Khóa chung có pid đã bị cấp lại cho app khác → kiểm danh tính `python.exe`.
    - Hỏi trạng thái nén mà trạm trả HTTP lỗi → báo lỗi ngay.
    - Kết quả chờ duyệt rơi khỏi danh sách 120 việc → thêm lệnh riêng `cloud_list_remote_jobs`.
  - Ghi Ruling: hai điểm còn lại (`down` của cầu nối chung, máy rảnh khi chạm trần).
- **Tự soát:**
  - Chế độ dán tay kẹt thanh "đang chạy" sau khi trả máy → khép lượt khi đồng hồ CU về 0 (test `part_c_09`).
  - Báo rõ khi có việc lỗi mà máy mây vẫn mở.
- **Test cũ chập chờn** `colab_audit_scoped_cancel_cleanup_warm_batching_and_retry_auto_shutdown`:
  - Nguyên nhân: máy chủ giả chỉ đọc 1 lần rồi đóng kết nối, Windows báo `WinError 10054` khi thân yêu cầu tới trễ.
  - Cách sửa: thêm hàm test `read_full_test_request` đọc đủ yêu cầu. Chạy liền 4 lượt đều xanh.

## 3. Quyết định đã tự đưa ra (Ruling)
- **Ruling: Cổng "chỉ chạy việc đã tick" áp cho cả SSH lẫn dán tay.** Việc `comfy_workflow target=remote` nằm `queued` cho tới khi anh tick đẩy (MCP dùng `comfy_cloud_push_selected`). Lý do: đúng triết lý không bao giờ đẩy tất cả. Cái giá nếu sai: kịch bản AI cũ chỉ gọi `gpu_enqueue` sẽ chờ mãi tới khi được đẩy.
- **Ruling: Dán URL#Token thì tự chuyển sang cách nối "Dán tay"; mặc định là SSH.** Đường dán tay Đợt 1 vẫn lưu token trong `akunarch.db` như cũ (giữ làm dự phòng, không sửa). Phiên SSH thì token chỉ nằm trong RAM. Cái giá: Phần D nên xem có bỏ lưu token dán tay không.
- **Ruling: KTX2 trên mây theo đúng nếp `optimize_glb_runtime.ps1`.** JPEG gốc ở `_master/`, bản chạy thành KTX2. Chỉ liệt kê `.glb` ở gốc dự án và `clockwork/`, bỏ `parts/` và `comfy/` vì Blender cần JPEG. Cái giá: muốn chỗ khác thì phải mở rộng danh sách.
- **Ruling: Ước tính KTX2 trên mây chưa có số đo.** Tạm tính 6 phút/tệp + 1 phút cài công cụ (`shortcut:` trong mã). Thay bằng số đo lượt thật ở Phần D.
- **Ruling: Nút `🎬 Gửi sang FilmForge` để sau.** Cần thêm bộ chọn khung mốc / video nền và quy ước thư mục `_inbox` mà FilmForge chưa nạp tự động. Tính ra hơn nửa ngày công, nằm ngoài luồng mây. FilmForge vẫn nạp thư mục bằng "Thay loạt hình" sẵn có.
- **Ruling: Cầu nối không gắn vào Job Object của app.** App chết ngang thì cầu nối vẫn tự trả máy khi trạm hết hạn rảnh 15 phút. Lần mở sau bấm Dừng sẽ giết cầu nối mồ côi (chỉ khi pid là `python.exe`) rồi chạy `down`.
- **Ruling: Giữ `is_pid_alive` tự viết** (không thay bằng `child_procs::process_identity`). Hàm này coi "bị từ chối quyền đọc" là còn sống, khớp cách cầu nối và FilmForge kiểm khóa chung.
- **Ruling: Lệnh `down` trong `colab_ssh_bridge.py` không kiểm ai giữ khóa.** Akunarch tự kiểm lại khóa ngay trước khi gọi `down`. Sửa trong cầu nối chung để Phần D (Phần C chỉ được sửa `E:\Akunarch`).
- **Ruling: Chạm trần chi thì tạm dừng và hỏi anh, không tự trả máy.** Nếu anh không trả lời, máy rảnh tối đa 15 phút rồi trạm tự tắt (L4 khoảng 0,6 CU, G4 khoảng 1,3 CU).
- **Ruling: MCP không có lệnh Gắn / Đúc lại.** Duyệt là việc của anh trong app.

## 4. Việc cần anh chốt
- **Hot-Swap `akunarch.exe`:** chờ kiểm toán Phần D xong rồi anh gật đầu.
- **Python `monuments/tests` đỏ 1 bài sẵn có:** `test_stream_water_stops_at_falls_lip` (A2 Eldarin).
  - Phiên A2 Eldarin sửa test và `assemble_eldarin_sanctuary_village.py` lúc 11:49 ngày 30/11, nhưng `clockwork/eldarin-sanctuary-village.qa.json` vẫn là bản dựng lúc 11:26.
  - Muốn xanh thì phải chạy lại `assemble_glb` cho nhà A2 (Blender, qua hàng đợi). Việc này ngoài phạm vi Phần C nên em chưa chạy, chờ anh cho phép.

## 5. File / app đã thay đổi
- **Mã:**
  - `app/src-tauri/src/{cloud_bridge.rs (mới), cloud_bridge_tests.rs (mới), gpu_queue.rs, lib.rs}`
  - `app/ui/src/lib/components/{CloudStationPanel.svelte, CloudPushDialog.svelte, GlbReviewViewer.svelte (mới), GpuQueuePanel.svelte}`
  - `app/ui/src/lib/{ipc.ts, types.ts}`, `app/ui/src/routes/+page.svelte` (lấy 120 việc)
  - `app/ui/tests/colab-cloud-ui.test.mjs`
  - `mcp/akunarch-mcp/{src/gpu.mjs, src/server.mjs, tests/gpu.test.mjs, tests/server.test.mjs, README.md}`
- **App đã thay:** chưa (không Hot-Swap).
- **Commit:** chưa (không push theo lệnh).

## 6. Bài học quy trình mới (đã chép vào KINH_NGHIEM.md?)
- Máy chủ HTTP giả trong test Rust phải đọc đủ đầu và thân (theo `Content-Length`) rồi mới trả lời. Đóng sớm làm Windows báo `WinError 10054`, test đỏ chập chờn khi máy bận. · [x] đã chép
- Sửa tệp CRLF bằng heredoc / `sed -i` trong Git Bash có thể biến `\r\n` trong chuỗi mã thành ký tự CR thật, hoặc đổi cả tệp sang LF. Dùng tool Edit, hoặc Python đọc/ghi byte, rồi kiểm số `\r\n` trước và sau. · [x] đã chép
