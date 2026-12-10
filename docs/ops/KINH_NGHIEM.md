# Kinh nghiệm vận hành Akunarch (quy trình, dùng cho mọi lần chạy)

> Ghi bài học **về cách chạy dự án**, không ghi chi tiết riêng của một công trình. Mỗi mục: việc nên làm, lý do, nguồn (ngày, agent). Mới nhất ở cuối mỗi nhóm.

## 1. Mở phiên

- **Thứ tự đọc:**
  1. `E:\Akunarch\AGENTS.md`
  2. `E:\Selorson-Ecosystem\AKUNARCH_MASTER_PLAN.md`, mục 6
  3. File này
  4. 5 dòng đầu `NHAT_KY_TONG.md`
  5. `implementation_plan.md` + `ledger.md` của đợt đang làm

  Ledger là "trí nhớ" của đợt: task nào đã ghi "xong" thì không làm lại. *(2026-11-13, Claude)*
- **Điều khiển app qua MCP `akunarch`** (16 tool), không bấm giao diện:
  - Tool tự mở `akunarch.exe` kèm cổng điều khiển.
  - Nếu anh đã mở app từ Desktop, tool tự đóng nhẹ rồi mở lại (anh cho phép).
  - Phiên mới mới thấy tool. Phiên cũ dùng script Node import `E:\Akunarch\mcp\akunarch-mcp\src\*.mjs`.

  *(2026-11-13, Claude)*

## 2. GPU, CPU & nhiệt độ máy

- **Mọi job GPU** (Blender render, Hunyuan, ComfyUI, TTS) đi qua `gpu_enqueue`. Không gọi Blender render trực tiếp.
- **Dựng hình Blender không render** (chỉ tạo lưới + xuất `.glb`, khoảng 15 giây) là việc CPU, chạy trực tiếp được để gỡ lỗi. *(2026-11-13, Claude)*
- **Phần lớn việc nặng là CPU, không phải GPU:**

  | Việc | Thời gian | Cách chạy |
  |---|---|---|
  | Nén KTX2 UASTC mức 4 | ~30–40 phút / công trình | 2 job × 2 luồng |
  | Biên dịch Rust | | Luôn `cargo … -j 8` (32 luồng gây đỉnh nhiệt) |

  **Báo anh trước** mọi việc CPU nặng trên 5 phút. Không chạy 2 việc nặng cùng lúc. *(2026-11-13, Claude)*
- **⚠ KTX2: CHẠY và DỪNG (anh chốt 2026-11-14, áp dụng cho mọi agent):**
  1. Chỉ chạy `optimize_glb_runtime` khi anh **nói rõ cho chạy** VÀ **nói rõ bản nào** (bản thật / bản cơ khí / công trình nào). Không tự chạy, kể cả khi anh dặn "làm dứt điểm, đừng hỏi". Xong việc thì báo "chờ anh cho chạy KTX2 bản …".
  2. Anh bảo dừng một job **đã chạy được một lúc** (KTX2, render, build dài) → **hỏi lại trước khi dừng**: "Job #N (bản …) đã chạy X phút, dừng thì phải chạy lại từ đầu, anh chắc chắn dừng không?". Có nhiều job thì nêu rõ từng job. Job còn `queued` thì huỷ theo lời anh được.
  3. Câu anh nói không rõ phạm vi → hỏi lại, đừng đoán.
  *Lý do: 2026-11-14 Claude tự chạy KTX2 khi anh còn soi bản cơ khí, rồi lỡ dừng cả KTX2 bản thật (đã duyệt) khi anh chỉ muốn hoãn bản cơ khí. KTX2 không nối tiếp được, dừng là mất trắng ~20 phút CPU.*
- **KTX2 chỉ chạy khi chốt bản cuối** (anh chốt 2026-11-13): dựng → ảnh xem trước tự chạy; nén bằng `gpu_enqueue(slug, 'blender', {mode: 'optimize_glb_runtime'})`. *(2026-11-13)*
- **Đừng để công cụ tắt/mở lại app khi hàng đợi đang chạy job.** App chết thì job bị đánh dấu hỏng, nhưng tiến trình con (KTX2) vẫn chạy mồ côi; job sau trong hàng đợi chạy chồng lên, gây 2 việc nặng cùng lúc. MCP đã có khoá (`busyJobsFromDb`). Chụp ảnh khi hàng đợi bận thì dùng phiên app đang có cổng điều khiển. *(2026-11-14, Claude)*
- **Sau mỗi job lỗi hoặc quá hạn, kiểm tiến trình mồ côi:** `Get-Process ktx,blender,node`. App bản `654c1504` trở đi đã tự giết cả cây khi quá hạn, nhưng vẫn nên kiểm. *(2026-11-13, Claude)*
- **App Claude desktop tự nó cũng ngốn CPU** khi hội thoại rất dài. Mỗi đợt lớn nên mở phiên mới. *(2026-11-13, Claude)*

## 3. Vòng làm một công trình (nhanh, rẻ, đúng Luật #7)

1. Phóng to từng vùng ảnh concept để **đếm chi tiết** và **đo tỷ lệ** (lấy mốc là cửa vào hoặc người). Ghi vào `docs/<đợt>/<tên>_design.md`.
2. **Dựng nháp** (CPU) ra `E:\Akunarch\_archive\<đợt>\scratch\*.glb`.
3. **Render ảnh xem trước qua hàng đợi** mà không gắn dự án: `gpu_enqueue(null, 'blender', {mode: 'render_preview_card', glb_path: <nháp>})`.
4. **Ghép cạnh concept:** `powershell -File E:\Akunarch\bin\scripts\compose_compare.ps1 -Left <concept> -Right <ảnh> -Out docs\<đợt>\screenshots\CMP_vN.png`. Soát từng mục trong danh mục, sửa, lặp lại. Mỗi vòng khoảng 2–3 phút.
5. **Đạt** thì `gpu_enqueue(slug, 'blender', {mode: 'assemble_glb'})` (ảnh xem trước tự chạy). **Chốt** thì chạy KTX2 tay, rồi chụp sân khấu trong app bằng `ui_open_project` + `ui_screenshot` để nghiệm thu theo Luật #2.

*(2026-11-13, Claude)*

- **Góc camera của ảnh xem trước thấp hơn concept**, nên công trình trông cao và mảnh hơn. Đừng sửa mô hình vì chuyện này; hãy so tỷ lệ bằng số đo. *(2026-11-13, Claude)*
- **Thư viện cũ `_aaa_monument_kit.init_blender_optix_scene()` tự `mkdir` `Selorson\frontend-v3\static\world\models`** (thư mục đã gỡ có chủ đích, làm test Selorson #91 đỏ). Script mới phải đặt `kit.MODELS_OUT_DIR` về thư mục xuất **trước** khi gọi init. *(2026-11-13, Claude)*
- **Ảnh 3D chụp từ app ra đen:**
  1. Kiểm cửa sổ có đang thu nhỏ không (WebView2 không vẽ GPU khi thu nhỏ). `ui_screenshot` đã tự bung cửa sổ ra.
  2. Kiểm `isContextLost()`.

  Đừng vội kết luận là lỗi mô hình. *(2026-11-13, Claude)*

## 4. Mã, test, cài đặt

- **TDD cho mọi thay đổi mã:** viết test, xem nó đỏ đúng lý do, sửa, xem nó xanh. Test viết cùng lúc với mã thì phải tự phá hoại có chủ đích một lần để chứng minh test bắt được lỗi.

  | Bộ test | Lệnh | Đạt (2026-11-13) |
  |---|---|---|
  | Akunarch Rust | `cargo test -j 8 --lib` | 31 |
  | Akunarch UI | `npm test` | 41 |
  | MCP | `npm test` | 22 + 1 bỏ qua |
  | Python clockwork | `python -m unittest discover -s tests` | 23 |
  | Selorson frontend | `npm run test:runtime` | 99 |
  | Selorson backend | `cargo test --lib` | 60 |

  *(2026-11-13, Claude)*
- **Thay app (hot-swap) Akunarch:**
  1. `npm run build`
  2. `CARGO_TARGET_DIR=…\target-p0 cargo build -j 8 --release --features custom-protocol`
  3. Tắt app → **xoá** bản cài → chép bản mới (không chép đè)
  4. So SHA → chạy `mcp\akunarch-mcp\tests\acceptance.live.mjs` (6/6)
  5. **Không giữ `.bak`** (anh chốt)

  *(2026-11-13, Claude)*
- **Mọi quyết định lệch kế hoạch** ghi vào ledger theo dạng `Ruling: <quyết định> — <lý do> — <cái giá nếu sai>`. *(2026-11-13, Claude)*

## 5. Shell trên Windows (bẫy đã gặp)

- **PowerShell:**
  - Nuốt `--` của lệnh native → dùng **Bash** cho `claude mcp add … -- node …`.
  - `R` là alias của `Invoke-History`, đừng đặt tên hàm là `R`.
  - Đường dẫn có `[ ]` (ví dụ `[slug]`) cần `-LiteralPath`.
  - Thay nhiều dòng trong file thì dùng **script Python** (`Path.read_text / replace / write_text`) hoặc tool Edit. `.Replace()` của PowerShell hỏng vì lệch CRLF/LF.
- **Lệnh gộp có `Remove-Item` cạnh chuỗi lạ** có thể bị hook an toàn chặn cả lệnh. Hãy tách `Remove-Item` thành lệnh riêng.
- **Lệnh chạy nền của Claude** bị dừng sau 30 phút. Việc dài hãy để hàng đợi của app chạy, rồi chờ bằng `gpu_wait` hoặc vòng poll ngắn.

*(2026-11-13, Claude)*

- **Máy chủ HTTP giả trong test Rust phải đọc đủ đầu + thân (theo `Content-Length`) rồi mới trả lời.** Đóng kết nối sớm làm Windows báo `WinError 10054` cho bên gửi, test đỏ chập chờn khi máy bận (`read_full_test_request` trong `gpu_queue.rs`). *(2026-12-02, Claude)*
- **Tệp CRLF:** heredoc / `sed -i` của Git Bash có thể biến `\r\n` trong chuỗi mã thành ký tự CR thật hoặc đổi cả tệp sang LF. Sửa bằng tool Edit hoặc Python đọc/ghi byte, rồi kiểm số `\r\n` trước và sau. *(2026-12-02, Claude)*

## 6. Đồng bộ, git, dữ liệu

- **Đẩy sang Selorson luôn phải hỏi anh** (trừ lần thử 2026-11-13). Luôn ở trạng thái Nháp.
- **Co-Writer chỉ đọc** (`cowriter_entity`, `cowriter_search`).
- **Repo Selorson (`frontend-v3`, `backend-v3`) có nhiều thay đổi chưa commit từ các phiên trước**, và mã mới phụ thuộc vào chúng. Không commit tách lẻ được, phải hỏi anh cách commit. *(2026-11-13, Claude)*
- **`E:\Akunarch` là git** (`main`, remote `https://github.com/Selorson/Akunarch.git`). `.gitignore` đã loại các thư mục build, `node_modules`, `repos/`, `_archive/`, media dự án, ảnh chụp đo đạc. Commit sau mỗi đợt. *(2026-11-13, Claude)*

## 7. GitHub & phát hành (2026-11-14, Claude)
- **Push `main` của `selorson-fe` / `selorson-be` = PHÁT HÀNH** (Cloudflare Pages / Fly.io tự deploy). Code dở → đẩy nhánh `wip/<ngày>-<việc>` (không workflow nào chạy). Kiểm bằng `gh run list -R <repo>` (chạy qua Bash, PowerShell làm hỏng chuỗi jq).
- **Hai tài khoản GitHub trên máy:** `selorsontales-ai` (chủ `selorson-fe`, `selorson-be`; cũng là tài khoản của `gh`) và **`Selorson`** (chủ `Akunarch`, `Neuro-Fox`, `ToneForge`). Git Credential Manager lưu sẵn cả hai. Remote của repo thuộc `Selorson` **phải ghi tên trong URL**: `https://Selorson@github.com/Selorson/<repo>.git`, rồi push bằng helper mặc định. **Đừng** ép `credential.helper=!gh auth git-credential` (sẽ dùng nhầm `selorsontales-ai` → 403). *(2026-11-14, Claude — đã từng chẩn đoán nhầm là "thiếu quyền")*
- Commit message có dấu ngoặc kép hoặc tiếng Việt dài → dùng `git commit -F <file>`; PowerShell tách sai tham số khi truyền `-m`.

## 8. Dọn dẹp cuối phiên (2026-11-14, Claude)
- Cuối phiên xoá: bản nháp `_archive\<đợt>\scratch\`, `clockwork\_master\history\`, thư mục build phụ (`target-*` tạo trong phiên), thư mục tạm `%TEMP%\akun_*`, `cwmini_*`, ảnh chẩn đoán `docs\<đợt>\screenshots\DIAG_*`. **Không xoá:** bản `_master`, bản runtime, dữ liệu dự án, `local-media` của Selorson.
- Script mới tạo thư mục tạm (`tempfile.mkdtemp`) **phải tự xoá** khi xong. Đã sửa 3 chỗ rò: `render_glb_preview_card.py` (mỗi lần để lại 1–1,6 MB), `assemble_mechanism_glb.py` / `render_mechanism_intro.py` (`kit.BAKED_DIR`), `tests/test_mechanism_glb.py`.

## 9. Model AI & ComfyUI (2026-11-14, Claude)
- **ComfyUI dùng bản `E:\Akunarch\repos\ComfyUI`**:
  - Môi trường `.venv`: Python 3.13, torch cu130.
  - Model nằm ở `D:\AI-Models`, ComfyUI đọc qua `extra_model_paths.yaml`.
  - Model mới cần thư mục mới (ví dụ `geometry_estimation`) thì thêm khoá vào yaml.
  - Lệnh chạy: `.venv\Scripts\python.exe main.py` (cổng 8187, hàng đợi GPU của app gọi `/free` tại đây).
- **Tìm file model của workflow:** xem template chính thức `Comfy-Org/workflow_templates/templates/<tên>.json` (trường `models[].url`). Chỉ tải đúng các file đó.
- **Tải file lớn:** chạy `bin\scripts\download_comfy_models.ps1` bằng `Start-Process` (tiến trình tách rời).
  - Dùng `curl -C -` để tải nối tiếp được; log ghi ở `D:\AI-Models\_download.log`.
  - Cách này không bị giới hạn 30 phút của lệnh chạy nền của Claude.
- **Đọc LICENSE gốc trước khi tải model mở trọng số.** Trang giới thiệu có thể nói sai hoặc thiếu. Ví dụ MiniMax H3: trang Q&A viết khó hiểu, nhưng LICENSE ghi rõ chỉ loại trừ EU, Anh, Hàn Quốc, Mỹ.
- **TRELLIS.2 có sẵn trong ComfyUI**, không cần WSL2. Template: `3d_pixal3d_trellis2_image_to_model`.

## 10. Bản cơ khí (2026-11-14, Claude)
- **Quy trình đầy đủ:** [`QUY_TRINH_BAN_CO_KHI.md`](QUY_TRINH_BAN_CO_KHI.md). Bản cơ khí dùng lại các hàm `build_*` của bản thật, đổi bộ vật liệu, rồi bỏ tường để lộ máy (danh sách `DROP` báo lỗi nếu thiếu tên).
- **Ảnh xem trước tối ở lòng công trình** (đèn studio không rọi vào trong). Khi nghi một bộ phận "mất" hay "nhỏ", đọc bounding box trong `.glb` trước; vòng 1 Eryndor tưởng tầng bánh răng bé, thật ra đúng 6,3 m nhưng quá mỏng.
- **Sân khấu app** đặt camera mỗi lần mở có thể khác nhau. Muốn ảnh nhịp so sánh được thì chụp liền trong một lần mở (`seekSec` qua `window.__akunarchStage`).
- **Server MCP chỉ nạp mã mới khi mở phiên mới.** Trong phiên đang chạy, gọi thẳng `src/*.mjs` bằng script Node.
- **`validate()` chỉ đo khoảng cách tâm, không đo cao độ.** Hai bánh lệch nhau 6 m vẫn "ăn khớp", bánh nhỏ hơn thân trục vẫn qua. Mọi bản cơ khí nên có test hình học kiểu `tests/test_temple_of_zyberon_top_train.py` (đồng phẳng, chân răng > trục, trục trùng tâm không chồng, tránh vùng cấm). *(2026-11-16, Claude)*
- **Thay một khối kiến trúc trong bản cơ khí:** đo bao của khối mới (Blender nền), lập bảng vùng cấm theo z, rồi kiểm BVH overlap khối bao của bánh/trục trước khi viết mã. Sau khi dựng, kiểm lại trên chính `.glb`. Vật cản hay bị quên: núi và má cầu thang lấn lên mặt tầng. *(2026-11-16, Claude)*
- **Chụp 4 góc bằng nút "↻ Xoay" qua CDP:** bấm nút, chờ 13,636 s, bấm lại = ¼ vòng; tua nhịp bằng `window.__akunarchStage.seek(giây)`. `ui_open_project` cùng dự án **không** đặt lại camera; thấy góc lạ thì đóng hẳn sân khấu rồi mở lại. *(2026-11-16, Claude)*

## 11. ComfyUI, FLUX, TRELLIS.2 qua hàng đợi (2026-11-14, Claude)
- **Mode `comfy_workflow`** (worker `comfyui`) gọi `bin/scripts/comfy_run_workflow.py`:
  - tự bật ComfyUI ở cổng 8187 rồi tự tắt, xả VRAM sau mỗi job;
  - đổi tham số bằng `set: ['<node>.<input>=<JSON>']`;
  - file ra mặc định ở `projects/<slug>/comfy/`.
  Không chạy model ngoài hàng đợi (Luật #5). Bật máy chủ chỉ để xuất workflow (chưa chạy model) thì được.
- **Workflow mẫu là dạng giao diện** (nodes/links), máy chủ không nhận trực tiếp. Chuyển sang dạng API bằng chính giao diện ComfyUI: `app.loadGraphData(t)`, rồi `await app.graphToPrompt()` lấy `.output`. Lưu file qua `POST /api/userdata/workflows%2F<tên>.json`.
- **VRAM đo được** trên RTX 4080: FLUX.1-schnell fp8 đỉnh 15,8 GB (sát trần, đừng chạy kèm thứ gì); TRELLIS.2 int8 đỉnh 11,2 GB, khoảng 1,5 phút một chi tiết.
- **Poly Haven API trả 403 nếu thiếu header User-Agent.** Texture tải về đặt theo tên kit cần: `Diffuse_2k.jpg`, `AO_2k.jpg`, `Rough_2k.jpg`, `nor_gl_2k.jpg`.
- **Test bản thật đọc `_master` (bản gốc trước KTX2).** Dựng lại sau lần nén thì bản runtime mới hơn, nên test lấy bản mới nhất.
- **Viết prompt FLUX cho chi tiết để nặn:** "a single <chi tiết> cast in aged dark bronze with worn golden highlights, …, front orthographic view, centered, full object visible, isolated on a pure white background, studio product photography, sharp details, no text". Kích thước bội số 64 theo dáng (768×1152 tấm đứng, 640×1344 chóp, 1152×768 vòm ngang). *(2026-11-14, Claude)*
- **Mỗi chi tiết FLUX → TRELLIS.2 khoảng 3–4 phút GPU.** Xếp nhiều job vào hàng đợi một lượt để máy chạy liền, nhưng xem ảnh FLUX trước khi tin kết quả 3D. *(2026-11-14, Claude)*
- **Nhập `.glb` vào Blender bằng importer glTF thì object để `rotation_mode = 'QUATERNION'`.** Gán `rotation_euler` sau đó sẽ bị bỏ qua mà không báo lỗi. Phải đặt `rotation_mode = 'XYZ'` trước. v7 Eryndor dính lỗi này: cổng lệch 90°, anh phát hiện bằng mắt. *(2026-11-14, Claude)*
- **Ảnh xem trước chỉ có một góc 3/4**, nên chi tiết đặt sai ở mặt sau không lộ ra. Soát bằng nút "Xoay" của sân khấu (chụp 4 góc) trước khi chốt, rồi mới chạy KTX2. *(2026-11-14, Claude)*

## 12. ComfyUI riêng của anh (2026-11-14, Claude)
- **Hai bản, chung kho model:** bản Akunarch `E:\Akunarch\repos\ComfyUI` (cổng 8187, **không cài custom node**) và bản riêng `D:\ComfyUI-Rieng` (cổng 8189, có ComfyUI-Manager). Hướng dẫn cho anh: [`HUONG_DAN_COMFYUI.md`](HUONG_DAN_COMFYUI.md). `D:\Git-repo\ComfyUI` là junction trỏ vào bản Akunarch.
- **Cổng 8189 sống = anh đang dùng card:** hàng đợi Akunarch giữ mọi job ở `queued` kèm ghi chú "Chờ: ComfyUI riêng…". Job đứng mãi thì kiểm 8189 trước khi nghi lỗi. Test của hàng đợi phải trỏ `personal_comfyui_url` vào cổng đóng, không thì máy anh đang mở bản riêng làm test treo.
- **Dựng lại bản riêng nhanh:** `git clone E:\Akunarch\repos\ComfyUI D:\ComfyUI-Rieng` (clone cục bộ), `uv venv --python 3.13`, `uv pip install torch… --index-url …/cu130` (cache uv có sẵn, vài phút), `-r requirements.txt -r manager_requirements.txt`, chép `extra_model_paths.yaml`. Venv do uv tạo **không có pip**; Manager tự dùng uv.
- **Danh sách template chạy được ngay:** đọc `comfyui_workflow_templates_json/templates/index.json` + trường `models` trong từng workflow, đối chiếu `D:\AI-Models\<directory>\<name>`. Nhanh và chắc hơn soi giao diện.
- **MCP `gpu_jobs` / `app_status` có thể tự mở app.** Trước khi hot-swap, kiểm tiến trình cha của `akunarch.exe` (node `server.mjs` = do em mở, đóng được; khác thì có thể là anh đang dùng → hỏi).
- **Ảnh chụp từ Browser pane hay hết giờ** khi cửa sổ Claude bị che (viewport 0×0). Dùng `find` / `read_page`, hoặc chụp ngay sau khi mở trang.
- **Trước khi tải model, xem Co-Writer có chưa** (`%LOCALAPPDATA%\Co-Writer\models\`, định dạng GGUF của stable-diffusion.cpp). Anh không muốn trùng model giữa các app. Bản riêng đọc GGUF đó qua node `ComfyUI-GGUF` đã vá. File GGUF của sd.cpp **không ghi tên kiến trúc**: node phải đoán theo tên tensor; tensor 1 chiều có thể lệch hình dạng; bộ mã hoá chữ thiếu `mmproj` thì ComfyUI nhận nhầm loại. Bản vá ở `bin/patches/`. *(2026-11-14, Claude)*
- **Lưu workflow cho anh mở trong giao diện:** viết đồ thị dạng API, rồi trong trang ComfyUI gọi `app.loadApiJson(api, tên)` → `app.graph.serialize()` → `POST /api/userdata/workflows%2F<tên>.json?overwrite=true`. Template chính thức (có subgraph): `fetch('/templates/<tên>.json')` → `app.loadGraphData` → `app.graphToPrompt()` để lấy dạng API. *(2026-11-14, Claude)*
- **Python ghi đường dẫn Windows:** luôn dùng chuỗi raw (`r"..."`). Trong chuỗi thường, `\r`, `\b` biến thành ký tự điều khiển, làm hỏng file Markdown mà mắt khó thấy. Sau khi ghi, kiểm bằng `grep -nP '[\x00-\x08\x0b\x0c\x0e-\x1f]'`. *(2026-11-14, Claude — dính 2 lần trong một phiên)*

## 13. Đo và tối ưu RAM/VRAM nhiều app (2026-11-15, Claude)
- **Đo bằng `bin\scripts\measure_app_resources.ps1`** (RAM private/working set + VRAM PDH theo cây tiến trình). Dấu hiệu nhận diện tách 2 loại: `path` so **đường dẫn exe**, `cmd` so **dòng lệnh** (chỉ identifier WebView2). Bản đầu so cả dòng lệnh nên bắt nhầm lệnh node của em có tham số chứa đường dẫn app.
- **Luôn đo 4 mốc: mở → sau khi dùng → rảnh → sau khi tắt.** Lỗi lớn nhất nằm ở mốc "rảnh": ToneForge và Co-Writer giữ model GPU suốt đời app.
- **Chọn thời gian nhả theo cái giá nạp lại đo được, không theo cảm tính:** ToneForge ~0,5 s → 15 s; Co-Writer ~2 s → 60 s.
- **Đóng app như người dùng: `CloseMainWindow`, không `taskkill /T`** (taskkill che mất lỗi để sót tiến trình).
- **App Tauri gọi lệnh không cần bấm giao diện:** mở với `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=<cổng>` rồi `window.__TAURI__.core.invoke(...)` qua CDP (cần `withGlobalTauri`).
- **Trước khi phát hành app nào: kiểm exe trên máy có được build từ mã chưa commit không** (so thời điểm build với mtime file). Co-Writer 04/11 chứa 58 thay đổi chưa commit; phát hành từ git sẽ làm mất tính năng.
- **Deploy backend có bỏ API:** kiểm frontend mới và các bản app đã phát hành còn gọi không (`git grep` trên nhánh `main` cũ).
- **Git Bash không có `bc`.** Python heredoc có thể làm hỏng `\` trong chuỗi regex; sửa file có backslash bằng tool Edit.
- **Theo dõi app đang chạy của anh (NeuroForge):** chỉ đọc danh sách tiến trình + bộ đếm, ưu tiên `BelowNormal`, che khoá bí mật, log thô ngoài git.

## 14. Chi tiết nặn từ ảnh cắt concept (2026-11-16, Claude — E3 Kyoto)
- **TRELLIS.2 (`316.value=true`) có thể trả về tấm phù điêu dẹt** (dày 2–6 cm, đúng khung ảnh) với ảnh cắt từ concept phối cảnh — gặp ở cây phong và đồi; đổi tham số, mask alpha riêng đều vẫn dẹt. **Luôn đo bao `.glb` ngay sau job** (`_archive\p_all\scratch\e3\probe_glb.py`, ảnh điểm `scatter_glb.py`) trước khi tin kết quả.
- **Nhánh Pixal3D (`316.value=false`, mặc định của template) dựng được 3D thật từ ảnh cắt phối cảnh**, nhưng lưới nằm trong **khung camera** (nhìn xuống theo góc ngẩng): mặt đất trong ảnh thành mảng dốc ~20–26°. Khi nhập: bỏ mảng đất thừa rồi xoay bù quanh X (E3: −22°).
- **Mask từ `LoadImage` của ComfyUI = 1 − alpha** (vùng trong suốt = 1), ngược với BiRefNet (vật thể = 1). Muốn tắt BiRefNet (`248.switch=false`) mà dùng mask riêng thì vật thể phải có alpha 0.
- **Ảnh cắt bị mái/cây che** cho lưới rộng gấp 2 cao (đồi); co đều theo chiều cao làm lưới tràn sa bàn. Co theo 3 trục và xoay dọc mép sa bàn.
- **Test đo hộp bao bằng góc AABB cục bộ đã xoay** sẽ phình với vật lớn xoay chéo (phong xoay 37°: 31,6 m dù thật ±14,5). Nướng phép xoay vào lưới con, giữ hướng trên node nhóm.
- **Mặt khuất của chi tiết TRELLIS lấy từ ảnh nền trắng có thể ra trắng nhợt** (đồi trái E3 nhìn như tuyết ở góc sau) — soát bằng QA 4 góc; nhân màu (`tint`) hoặc cho ảnh vào có nền tối.

## 15. Làm lại công trình từ concept (2026-11-29, Claude — A2 Eldarin)
- **Bộ công cụ `_archive\p_all\scratch\e3\` (camfit/overlay/qa4) đã bị dọn.** Bản viết lại: `E:\Akunarch\scratch\redo\a2_eldarin_sanctuary\{camfit.py, compose.py (CMP + OVL chồng mờ + zoom), qa4.mjs}` — chép sang thư mục nhà khác rồi sửa đường dẫn.
- **Địa hình nhiều thềm khớp ảnh hero:** vạch vùng thềm (đa giác pixel) trên concept, mỗi vùng một hàm cao độ → chiếu ngược **biên** vùng xuống mặt cao độ của nó (đồng phẳng ⇒ đa giác mặt bằng), tô từ vùng thấp lên vùng cao, ô khuất lấp bằng hàng xóm thấp nhất (vách đứng tại mép trên trong ảnh). Đừng gán "vùng cao nhất chiếu trúng" (thềm cao nuốt thềm thấp phía trước). Mẫu: `bin\scripts\monuments\eldarin_real_layout.py`.
- **Ở góc ngẩng thấp (~17°), 3 m cao độ ≈ 10 m chiều sâu** khi chiếu ngược: chọn cao độ theo bằng chứng trên ảnh (chiều cao vách tính bằng px), kiểm mặt bằng (`planviz.py`) trước khi dựng.
- **Hàm cao độ có gò → chiếu ngược lặp điểm bất động có thể phân kỳ** (điểm văng ra góc sa bàn). Kẹp/kiểm điểm chiếu ngược trước khi dùng làm tuyến đường hay vùng cấm.
- **glb Draco không đọc hình học trong unittest** → script assemble ghi `<stem>.qa.json` (khối kín theo bmesh, giao nhau công trình/đá bằng BVH overlap, số đếm) để test đọc.
- **Đường đi / đồ vật nối công trình (cầu, cửa, bậc) phải vẽ trên mặt bằng theo toạ độ công trình**, không chiếu ngược từng pixel (lệch trục cầu 1,6 m, xuyên nhà — anh bắt 2026-11-29). Thác phải có đá ôm 2 bên + nối liền mặt suối; kiểm thêm góc nhìn từ trên (el ~55°), anh hay xoay xem từ trên.
- **Công trình đặt cao độ cứng trên địa hình dựng từ vùng ảnh có thể bị vùi** (bậc đá A2 lọt trong thềm): khoét địa hình theo công trình (rãnh bậc, lòng suối) và test phần lộ (raycast). Thác phải có **nguồn** phía trên (suối/hồ trên mỏm) chứ không chỉ khe đá. Vùng cấm đá nên là chữ nhật theo nhà + xét cao độ, hình tròn rộng làm vách trơn.
- **Thác/màn nước đứng:** lấy bề rộng theo hướng ngang khung hình hero (vector phải của camera chiếu xuống mặt đất) để nhìn thẳng mặt thác; làm màn liền khối (không dải rời); dùng vật liệu sọc dọc riêng (`falls_streak_material` trong `eldarin_sanctuary_village_real_parts.py`) — vân gợn mặt hồ của kit dựng đứng sẽ thành ô vuông. QA4: thu gọn bảng "Cụm chi tiết" trước khi chụp (`qa4.mjs` đã làm).

## 16. Trạm Mây Colab: gắn Google Drive (2026-12-03, Claude)
- **Phép dò `credentials-propagation` dryrun không xác nhận được anh đã bấm Cho phép** (luôn `success=False`, log `~/.config/colab-cli/history/selorson.jsonl`). Gửi Enter sớm thì Google trả 400, gắn Drive hỏng (01/12). Cầu nối giờ chỉ gửi Enter khi có tệp `%LOCALAPPDATA%\Selorson-Cloud\drive_consent.ack` ghi SAU lúc hiện link (nút «✅ Em đã bấm Cho phép» trong Trạm Mây, hoặc tạo tay); Google vẫn từ chối thì tự mở lại trang tới hết hạn.
- **Link xin quyền ghi sẵn tài khoản (`login_hint`)**: bấm Cho phép bằng tài khoản Google khác thì vẫn bị từ chối. Trạm Mây hiện tên tài khoản cần chọn.
- **Lý do hụt card / kẹt Drive**: xem `%LOCALAPPDATA%\Selorson-Cloud\bridge.log` (toàn bộ output cầu nối, đã lọc token, quá 2 MB thì đổi sang `bridge.log.1`).

## 17. Chuẩn hóa mảnh TRELLIS, cầu thang liền mạch & tự soi cận cảnh (2026-12-04, Antigravity — E5 Samos–Olympus)
- **Tách bạch Xoay (`Rotation`) và Trượt dọc (`Vertical Z-Shear`) khi chuẩn hóa mảnh TRELLIS (`prep_sculpts.py`):**
  - *Tượng / vật có đế vuông phẳng (đúc từ ảnh nền trắng góc 3/4):* dùng `best_tilt` san phẳng đáy, xoay bù `rz` để cạnh đế vuông song song `0,0°` với trục bệ đá, và **chỉ lấy tâm XY trên lát cắt chân đế mỏng (`z < 0,06`, dùng `(min + max)/2`)**. Nếu lấy tâm hộp bao toàn bộ vật thể, tay vươn / cành lá / vũ khí sẽ kéo lệch tâm đế `5–20 %` làm tượng đặt lệch khỏi bệ đá.
  - *Cây cổ thụ / chóp tháp / mỏm đá hữu cơ cắt từ concept phối cảnh 3/4:* Pixal3D/TRELLIS thường dựng thân đã thẳng đứng theo mặt ảnh nhưng làm đĩa sàn dưới chân bị dốc theo góc chúc camera (`z_floor = a·x + b·y + c`). Dùng **phép trượt dọc `Z` (`z' = z - a·x - b·y`)** để san phẳng mặt đáy về `0°` mà **giữ nguyên trục thân đứng thẳng `< 1,5°`** (xoay nghiêng cả cây rồi cắt ngang sẽ làm thân nghiêng ~9–15° và để lộ hàm ếch rỗng một bên).
- **Cấm gọt sườn bên vỏ rỗng TRELLIS & cấm `holes_fill(sides=0)` toàn cục:** Chỉ cắt phẳng ngang đĩa sàn thừa ở đáy (giữ nguyên 100 % vỏ ngoài gò đá/rễ), và đóng kín từng vòng biên hở (`open_edges == 0`) bằng quạt tâm gán điểm UV sạch cùng màu đá/gỗ — `holes_fill(sides=0)` sẽ bỏ sót vòng biên phức tạp (tạo lỗ đen nhìn xuyên vào mặt trái tối đen) hoặc kéo dãn UV lá cây tím/xanh xuống mảng đá gốc.
- **Bệ đỡ đúng tầm cao & lộ trọn gốc/rễ:** Dựng bệ kiến trúc đúng chiều cao và đồng tâm tuyệt đối (`offset = 0,0 mm`) trên sân để nâng mảnh TRELLIS từ bên dưới, quay mặt chính diện hướng về camera hero; **không đắp đá thô chèn cao che lấp mất bộ rễ hay chân chạm trổ** của mảnh TRELLIS.
- **Kỷ luật cầu thang, má thang & lan can mép cao:**
  - Cầu thang phải dẫn **liền một mạch tới thẳng mặt sàn/hành lang phẳng đích** (cấm bắc cầu thang phụ đâm ngang xuống cầu thang chính; kiểm liên thông bằng `walk_graph`).
  - Hai má thang (`cheeks`) kết thúc mượt vào trụ vuông phẳng (nếu đặt cột/lư đầu thang thì thu gọn vừa tầm mắt đặt thẳng lên trụ kết thúc má thang), không để mấu nhọn hay gờ viền tròn nhô cắt ngang mặt sàn đi bộ gây vấp té; không rải đèn dày đặc dọc giữa thân thang gây rối mắt.
  - Mọi sảnh/ban công/hành lang cao nhìn xuống vực hoặc quảng trường phải có lan can / tường chắn ngực (`h ≈ 0,85–0,95 m`), mở đúng khe tại miệng cầu thang.
- **Tự soi ảnh cận cảnh zoom `1:1` & xả cache WebGL trước `QA4`:**
  - Luôn render thêm góc trên cao (`TOP`, kiểm đồng tâm/vuông trục) + góc cận cảnh ngang tầm mắt ngay chỗ ghép mảnh TRELLIS vào bệ đặt sát cạnh ảnh zoom `Concept gốc | 3D` trước khi báo anh.
  - Nếu sân khấu 3D của cùng `slug` đang mở sẵn trong `akunarch.exe`, gọi `uiOpenProject` lại sẽ giữ nguyên `.glb` cũ trong RAM WebGL: bắt buộc `osWindowControl.restore()` + `window.location.reload()` rồi mở lại dự án trước khi chụp 4 góc `QA4` và kiểm đủ 4 mã băm SHA-256 khác nhau.

## 18. Bản Cơ Khí Chuyển Động Thẩm Mỹ (Chế độ C): Cơ khí hóa thượng tầng, tán cây `360°` & khóa bảo vệ Bản thật (2026-12-07, Antigravity)
- **Bảo vệ tuyệt đối `glb_path` & `preview_render_path` của Bản thật khi chạy `GpuJobQueue`:**
  - Trong `gpu_queue.rs`, mọi job `hunyuan3d` (`mode: 'sculpt_concept'`) hoặc `blender` (`mode: 'render_preview_card'`) nếu truyền `slug != null` sẽ tự động ghi đè `clockwork.glb_path` / `preview_render_path` của dự án sang mảnh phụ vừa đúc hoặc ảnh nháp vừa chụp (làm mất hiển thị Bản thật trên app dù file `.glb` Bản thật vẫn còn trên ổ đĩa).
  - **Quy tắc bắt buộc:** Mọi job đúc chi tiết phụ và mọi job render ảnh xem trước của Bản cơ khí phải truyền **`slug = null`** (xuất phôi phụ vào `clockwork\parts\`). Chỉ duy nhất job đóng gói chính thức `mode: 'assemble_mechanism_glb'` mới truyền `slug` (chỉ cập nhật `mechanism_glb_path`), và luôn đọc lại `project.akun.json` kiểm tra `glb_path` của Bản thật ngay sau khi xuất.
- **Cơ khí hóa đồng bộ cả phần Thượng tầng (linh hoạt theo bản sắc từng công trình & ý anh, không đặt khối tĩnh lên hộp bánh răng):**
  - Bản cơ khí chỉ thật sự "đã mắt" khi chất kim khí (`blued-steel / gunmetal`, đồng thau sáng, đồng đỏ tán đinh, `metallic = 0,72..0,82` sáng rõ, tránh phụ kiện nhỏ màu đỏ tươi lạc tông) và chuyển động lan lên cả phần kiến trúc phía trên mặt bệ mà vẫn tôn trọng phom dáng văn hóa gốc (không xẻ mái cánh hoa, không nhét cầu phát sáng khiên cưỡng).
  - Tùy cấu trúc từng công trình (và ưu tiên biến tấu theo gợi ý của anh): kiến trúc tháp/đài nhiều tầng có thể cho các tầng & vành bánh răng hành tinh lớn (đường kính nhô hẳn ra ngoài gờ mái để không bị bóng mái che khuất) xoay ngược chiều nhau quanh trục vít trung tâm; các trụ thẳng/rặng cây mảnh/chóp đỉnh/chân vịt có thể đúc thành **mũi khoan vít xoắn đôi (`2-flute double-helix auger` `2-manifold`) gắn đốt bánh răng tự xoay liên tục**; sống mái/đầu hồi/thủy đình tích hợp hộp số bánh răng hoa thị, ống đồng thủy lực, tuabin nước hoặc tời cam.
- **Khối cây cổ thụ / thực vật 3D tròn đầy `360°` (Soi kép `Hero` + `Top-Down OVERHEAD`, cấm cành ống phụ rời):**
  - Ảnh concept cơ khí thường dùng góc máy thấp; nếu xếp các cụm lá trên một mặt phẳng vuông góc camera thì góc `Hero` đẹp nhưng nhìn từ đỉnh xuống (`Top-Down`) sẽ bị **dẹt chéo hình xúc xích**, còn nếu góc phối cảnh ép sát mép cắt thì rễ dễ thò ra ngoài mặt sông. Khi gặp thế đất hẹp, chủ động **nới nhẹ diện tích sàn bệ thép (`+10..20%`)** và khôi phục độ sâu `sc_y` đẳng hướng `~1:1` cho khối điêu khắc gốc rễ để toàn bộ bệ đá/rễ nằm gọn trên thềm.
  - Dùng phép **trượt cụm mây lá dọc đúng vector tia nhìn `fwd` của camera Hero (`P_ray = P_hero + s_ray * fwd`)** kết hợp bán kính phân múi bất đối xứng và xuyên sáng lá mỏng (`Emission = 0,14..0,18 * BaseColor`): nhìn từ Đỉnh xuống (`OVERHEAD`) tán cây bung tròn `360°` phân múi tự nhiên, trong khi ở góc `Hero` các cụm trước/sau nằm trùng phương tia mắt nên không bao giờ làm bít khe trời phân tầng (`Ma`).
  - **Cấm gắn thêm ống cành phụ giả (`aux tubes`) vào khoảng hở sau thân cây uốn chữ S** (rất dễ hụt gốc lơ lửng giữa không trung khi xoay cận cảnh) — luôn đặt vòm lá gối trực tiếp lên bộ xương cành thật liền khối của bản điêu khắc, và luôn render soi chéo đủ **3 tầm nhìn (`Hero` + `OVERHEAD 90°` + `CLOSEUP` cận cảnh thượng tầng/gốc cây)** trước khi đóng gói chính thức.

## 19. Thế giới mở: heightmap, Blender nền, soát ảnh (2026-12-10, Claude — Xưởng Thế Giới Mở G2)
- **Gọi Blender từ Git Bash phải kèm `< /dev/null`** (hoặc `stdin=DEVNULL` trong Python). Thiếu thì `blender -b ... | grep` có lúc treo vô hạn (1 s CPU, không ra gì). `run_world_render.py` đã thêm `stdin=DEVNULL`.
- **Python của Blender không có PIL.** Muốn thu nhỏ texture thì dùng `bpy.data.images.load` → `image.scale()` → `save()`. Texture phụ (làng, cầu, hầm) dùng bản 1k để giữ VRAM render ≤ 12 GB.
- **Mọi phép "ép"/khắc địa hình phải liên tục qua mép vùng.** `np.where(mask, a, b)` với a ≠ b tại biên chính là vách đứng (bán nguyệt 6 m v1, bậc 2,5–6 m ở ổ cắm ven biển, vách 10 m ở vịnh E5). Dùng hàm tắt dần (`smoothstep`) và test "bậc giữa 2 ô kề nhau".
- **`max(H, base + gò)` phải giới hạn trong vùng gò.** Quên giới hạn thì cả bản đồ bị nâng lên cao độ đế (64 m). Test ổ cắm của nhà khác bắt được ngay.
- **Trần cao độ ≠ giới hạn độ dốc.** Muốn sườn không dốc quá g thì dùng bao Lipschitz min-cộng (`world_heightmap.minplus`), chạy SAU bước ổ cắm, và cho mỗi nhà một "váy" dốc g quanh đế. Chạy trước thì ổ cắm đắp lại thành tường.
- **Heightmap 1 lớp không có mái hắt:** mặt cổng hầm/hang luôn có 1 ô đất cắt chéo qua lòng. Cách xử lý: ẩn phần địa hình nằm trong lòng bằng thuộc tính đỉnh + shader trong suốt, mix ở CUỐI chuỗi (sau lớp sương phát sáng; alpha gắn ở BSDF sẽ bị mất).
- **Test tự phá phải độc lập với mã.** Test dùng chung hàm trợ giúp với mã (`_road_near`) thì phá hàm đó xong test vẫn xanh. Đọc thẳng dữ liệu gốc (mặt nạ đường dưới mái nhà).
- **Đặt ngưỡng test sau khi hiểu dữ liệu, và ghi lại khi đổi.** Ngưỡng đặt cảm tính (bất đối xứng vịnh 0,15; mặt bắc 45°) thì đo xong phải ghi ledger: số đo cũ/mới, vì sao đổi, cái gì vẫn giữ.
- **Soát cận cảnh trước khi render chính thức** (`render_world_views.py`, ~25–100 s/lượt). 3 lượt soát bắt được những lỗi test không thấy: cây/đá trên tuyết thành chấm đen, mây quá đặc rồi quá mờ, đất xuyên sàn hầm, cửa thép khép ngang đường bay, camera soát đặt dưới đồi (giờ z < 0 = cao trên mặt đất).
- **Không bao giờ chạy lệnh ghi file với tên mặc định sau một phép thay chữ chưa kiểm.** Nối bằng `&&` và để phép thay `assert` khi trượt (khác CRLF/LF). Lần này bản đồ v1 bị ghi đè; `docs/the-gioi-mo` chưa vào git nên mất hẳn. Cất bản cũ (`renders/v1/`) TRƯỚC khi render đè.

