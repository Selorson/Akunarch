# akunarch-mcp — cổng điều khiển AI cho Akunarch

MCP server (stdio, Node ≥ 22.13) giúp AI agent (Claude Code, Antigravity) thao tác Akunarch mà không cần ai bấm giao diện. Server mở `C:\Users\Admin\AppData\Local\Akunarch\akunarch.exe` (bản đã cài, dữ liệu thật) kèm cổng CDP `127.0.0.1:9241`, rồi gọi đúng các lệnh IPC của app qua `window.__TAURI__.core.invoke`. Vì vậy DB, `project.akun.json` và `GpuJobQueue` vẫn là của app. Bối cảnh: `E:\Selorson-Ecosystem\AKUNARCH_MASTER_PLAN.md` mục 6.

## Đăng ký

```bash
claude mcp add --scope user akunarch -- node --disable-warning=ExperimentalWarning E:\Akunarch\mcp\akunarch-mcp\src\server.mjs
```

Antigravity: khai báo cùng lệnh stdio này (`command: node`, `args: ["--disable-warning=ExperimentalWarning", "E:\\Akunarch\\mcp\\akunarch-mcp\\src\\server.mjs"]`) trong cấu hình MCP của Antigravity.

## Lưu ý vận hành

- App **đang mở sẵn mà không có cổng điều khiển** (ví dụ anh mở từ Desktop): anh đã cho phép (2026-11-13) nên tool **đóng app nhẹ nhàng** (gửi WM_CLOSE, sau 5 giây mới ép tắt), rồi **mở lại kèm cổng**. Dữ liệu không đổi.
- Cửa sổ app đang thu nhỏ thì WebView2 không vẽ nội dung GPU (ảnh 3D ra đen). `ui_screenshot` tự bung cửa sổ ra, chụp xong thu nhỏ lại.
- App do server mở chạy độc lập. Server dừng thì app vẫn mở.
- Cổng CDP không bật `--remote-allow-origins`, nên trang web trong trình duyệt không kết nối được vào app.
- `selorson_push_draft` luôn đẩy ở trạng thái **Nháp**. Agent phải hỏi tác giả trước mỗi lần đẩy.

## Tool

| Tool | Việc |
|---|---|
| `app_status` | App có chạy không, có cổng CDP không, SHA-256 của exe |
| `project_list` / `project_get` | Danh sách dự án / manifest đầy đủ |
| `project_patch` | Sửa manifest bằng patch gộp sâu, trường không nhắc tới giữ nguyên |
| `project_create` | Tạo dự án mới |
| `project_import_file` | Nhập ảnh concept, `.glb` hoặc nhạc vào dự án |
| `gpu_enqueue` / `gpu_wait` / `gpu_jobs` / `gpu_cancel` | Xếp, chờ, xem, huỷ job trong GpuJobQueue (hỗ trợ Làn Remote Colab độc lập) |
| `comfy_cloud_config` / `comfy_cloud_shutdown` | Cấu hình 1 chạm `URL#Token`, kiểm tra kết nối và tắt máy Colab tức thì |
| `comfy_cloud_status` / `comfy_cloud_push_selected` | Đợt 2: tiến độ + số dư CU + việc chờ đẩy / chờ duyệt; đẩy đúng món đã chọn (TRELLIS.2 theo id, nén KTX2 theo đường dẫn), `dry_run` cho bảng ước tính CU. Không có chế độ đẩy tất cả; Gắn/Đúc lại do anh bấm trong app |
| `ui_open_project` | Mở dự án trên giao diện, tuỳ chọn bật sân khấu 3D |
| `ui_screenshot` | Chụp ảnh app → PNG (mặc định `E:\Akunarch\docs\p0\screenshots`) |
| `cowriter_entity` / `cowriter_search` | Đọc Co-Writer, chỉ đọc |
| `selorson_audit` / `selorson_push_draft` | Kiểm định / đẩy nháp sang Selorson |
| `flycam_scene` / `flycam_recipes` | Đợt 4 Flycam: sổ bối cảnh (`world` \| `project:<slug>[:mechanism]`, mặc định rút gọn) / thư viện 10 công thức quay + luật + khuôn bản đặt hàng |
| `flycam_solve` / `flycam_list` | Giải 1–3 bản đặt hàng bằng `bin/scripts/world/flycam.py` (trả gọn: report, vi phạm, điểm bay rút gọn), `save` lưu vào `world/flycam/` hoặc `projects/<slug>/flycam/`; liệt kê đường bay đã lưu |
| `ui_open_flycam` | Mở khung Flycam của app đang chạy (cần bản có GĐ3, `window.__akunarchFlycam.open`); không tự mở app, thiếu cổng CDP thì báo lỗi ngay |
| `scene_list` / `scene_import` / `scene_update` / `scene_import_inbox` | Đợt 5 Kho cảnh (`E:\Akunarch\library\`): liệt kê/lọc, nộp tệp, sửa tên-chương-nhân vật-thẻ, nhập hộp thư `library/inbox/` của FilmForge. Mọi lệnh ghi xưng `mcp:<tên client>`; mục `khoa` bị từ chối nguyên văn, sửa mục `duyet` thì mục về `nhap`; AI không đổi được trạng thái |

Flycam gọi Python `AKUNARCH_PYTHON_BIN` (nếu tồn tại) hoặc `E:\Tools-3D\.venv\Scripts\python.exe`, hạn 120 s; Python tự đọc `akunarch.db` chỉ-đọc (đổi chỗ bằng `AKUNARCH_DB_PATH`).

## Test

```bash
npm test
```

Kiểm sống trên app thật (app phải đang đóng, hoặc đang mở kèm cổng CDP):

```powershell
$env:AKUNARCH_LIVE=1; node --test tests/app.live.test.mjs
```
