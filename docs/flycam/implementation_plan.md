# Kế hoạch thi công Flycam 3D (Đợt 4)

> Thiết kế anh đã duyệt 2026-12-10: [`flycam_design.md`](flycam_design.md). Quyết định lệch kế hoạch ghi vào [`ledger.md`](ledger.md) dạng `F<n> Ruling: <quyết định> — <lý do> — <số đo>`. Nghiệm thu cuối ghi vào `walkthrough.md`.
> Luật: máy nhà chỉ CPU + xem thử (R33), không Blender render/ComfyUI ở máy nhà; đọc `akunarch.db` chỉ-đọc (`?mode=ro`); không sửa `.glb` gốc; commit dần ở máy nhà, **không push, không hot-swap khi anh chưa gật**; mỗi giai đoạn test xanh mới sang giai đoạn sau.

## Số đo đầu vào (2026-12-10, bản đồ 11×11)

| Đo | Kết quả |
|---|---|
| `flycam.py` Eryndor 16 s, 7 điểm, 384 khung | **1,8 s** (0 lần nâng, 0 khung bị che) |
| `flycam.py` hầm Khu 9, 576 khung (370 trong hầm) | **0,9 s** |
| Nạp heightmap 2 m + 17 hộp nhà | ~0 s |
| Python có numpy | hệ thống 3.13 và `E:\Tools-3D\.venv` (3.11, numpy 2.4.6, đúng bản app đang gọi qua `resolve_python_cuda_bin`) |
| AI CLI trên máy | `claude` ✓ (`--model`, `--effort`, `-p`, `--output-format json`), `agy` ✓ (`--model`, `--effort`, `--json-schema`, `agy models`), `codex` ✗ chưa cài |

→ 3 phương án × ~2 s ≈ 6 s giải; phần chờ chính là AI nghĩ (đo ở Giai đoạn 3).
Lo duy nhất về tốc độ: va chạm đang duyệt mọi hộp ở mọi khung; khi thêm đồ anh đặt trong 76 ô (có thể vài trăm món) phải lọc theo lưới trước (việc 1.3).

## Giai đoạn 1 · Lõi bộ giải (chỉ Python, không đụng app)

Mã: `bin/scripts/world/` · test: `bin/scripts/tests/test_flycam_*.py` (mới) + test cũ `test_world_layout.py` (`test_flycam_*`), `test_world_chunks.py` phải xanh suốt.

- [x] **1.1 Chuẩn ống kính** (`flycam_lens.py`): tiêu cự mm full-frame 36 mm ngang ↔ góc ngang ↔ góc dọc theo tỷ lệ khung. Tệp cũ chỉ có `fov_deg` = góc ngang. Test: 50° ngang ↔ 38,6 mm; 16:9 → góc dọc 29,4°; đọc tệp `eryndor_test.json` ra đúng 38,6 mm.
- [x] **1.2 Sổ bối cảnh** (`flycam_scene.py`), một nơi sinh duy nhất cho cả 2 đường AI và app:
  - `world`: địa hình (heightmap 2 m), 17 nhà (`world_layout.attach_bounds`), cầu/thác/hồ/hầm/làng (từ `world_layout` + khoá `bridges`, `tunnel` trong heightmap), vật thể fantasy nếu đã có, **đồ anh tự đặt** đọc chỉ-đọc bảng `world_chunks` của `%LOCALAPPDATA%\Akunarch\akunarch.db` (bỏ các món tiền tố world đã có).
  - `project:<slug>`: đọc `.glb` của dự án, lấy hộp bao **từng node có tên** từ `min/max` của accessor `POSITION` nhân ma trận node (đúng chuẩn glTF, không cần giải nén Draco/meshopt, không thêm thư viện); mặt sân khấu/khay; danh sách clip animation + độ dài.
  - Mỗi mục: `id`, tên Việt + tên khác, tâm, hộp bao có quay, chiều cao, mặt chính. Có bản rút gọn cho prompt AI.
  - Test: `.glb` tổng hợp 2 node → 2 hộp đúng toạ độ; bản chép `akunarch.db` tạm có 1 món tự đặt → món đó vào sổ; mở DB sống phải ở `mode=ro`.
- [x] **1.3 Va chạm tổng quát:** thay vòng lặp "17 nhà" bằng danh sách chướng ngại (hộp có quay) từ sổ bối cảnh, lọc theo lưới 64 m trước khi đo. Test: đường bay xuyên 1 món tự đặt → bị nâng; 500 hộp giả → giải Eryndor vẫn < 5 s.
- [x] **1.4 Tiêu cự + roll theo từng điểm:** nội suy mượt như vị trí; `frames` thêm `lens_mm`, `roll_deg` (giữ `fov_deg` = góc ngang để tương thích); `three_frames` mang `lens_mm` + `roll_deg`. Test: dolly zoom giữ cỡ chủ thể trên màn hình lệch < 5 % suốt cú máy.
- [x] **1.5 Giữ khung chủ thể:** mỗi khung chỉnh điểm nhìn để tâm chủ thể chiếu đúng chỗ công thức yêu cầu (1/3 hoặc giữa). Báo cáo thêm `subject_in_frame_pct`, `max_horizon_roll_deg`, `max_screen_speed_degps`, `hold_start_s`, `hold_end_s`. Test: vòng ôm 360° quanh Eryndor có chủ thể trong khung 100 %, lệch khỏi điểm 1/3 < 3 % bề ngang.
- [x] **1.6 Thư viện công thức** (`flycam_recipes.py`): 10 công thức trong thiết kế mục 5.3, mỗi cái là hàm (chủ thể, số giây, tham số) → điểm bay + tiêu cự/roll + đường cong tốc độ + chỗ đặt chủ thể. Có tên Việt, câu "cảm giác mang lại", cảm hứng đạo diễn/phim, tham số chỉnh được + giới hạn. Test mỗi công thức trên Eryndor (thế giới) và 1 dự án lẻ: đúng số giây, 0 xuyên khối, 0 bị che, chủ thể trong khung 100 %.
- [x] **1.7 Chấm luật quay:** danh sách vi phạm có khoảng khung + lời tiếng Việt ("giây 3,2–4,0: đồi che tháp"), chia **cứng** (xuyên khối, bị che, chủ thể ra khung) / **mềm** (chân trời nghiêng ngoài ý đồ, quá nhanh so với cỡ chủ thể, thiếu nhịp giữ). Test: tự phá từng luật → bắt đúng loại.
- [x] **1.8 Bản đặt hàng + điểm ghim:** khuôn JSON chung `flycam_order.schema.json` (công thức, chủ thể, số giây, tham số, danh sách ghim). Ghim = điểm tuyệt đối, công thức dựng lại các điểm khác quanh ghim; ghim gây vi phạm cứng thì lời giải thích nói "do điểm ghim số N". Test: ghim 1 điểm rồi đổi tham số → ghim không đổi toạ độ.
- [x] **1.9 Lệnh dòng lệnh:** `flycam.py scene <world|project:slug>`, `flycam.py solve <orders.json> --scope … --out …` (nhận 1–3 bản đặt hàng, trả 1–3 kết quả, in `[FLYCAM_OK]`), giữ nguyên cách gọi cũ `flycam.py <waypoints.json>`. Tệp đường bay lưu đúng chỗ ở mục 5.8 thiết kế.
- [x] **1.10 Blender nhận mọi đường bay:** `build_world_blend.py --flycam <bất kỳ tệp>`, đặt `lens` + roll **từng khung** (không chỉ khung đầu). Tách phần "tệp → danh sách keyframe" thành hàm thuần Python để test không cần Blender; chạy 1 lần `blender -b` chỉ dựng cảnh, **không render**, đọc lại lens ở khung giữa.
- **Xong khi:** mọi test Python xanh (cũ + mới); ghi số đo thời gian giải vào ledger. Commit `flycam: lõi bộ giải + công thức quay`.

## Giai đoạn 2 · Đường 1: Claude trong khung chat (MCP)

Mã: `mcp/akunarch-mcp/src/` (tệp mới `flycam.mjs`, khai báo trong `server.mjs`).

- [x] **2.1 Công cụ:** `flycam_scene` (sổ bối cảnh rút gọn), `flycam_recipes` (thư viện + luật), `flycam_solve` (1–3 bản đặt hàng → kết quả + vi phạm, `save` tuỳ chọn), `flycam_list`, `ui_open_flycam` (mở app đúng khung, đúng đường bay/3 phương án, qua đường CDP sẵn có trong `ui.mjs`).
- [x] **2.2** Mô tả công cụ ghi rõ quy trình cho AI: đọc sổ + thư viện → 3 bản khác công thức → giải → còn vi phạm cứng thì sửa và giải lại **1 lần** → trình anh.
- [x] **2.3** Test MCP theo khuôn test sẵn có của thư mục (gọi Python thật trên bản đặt hàng mẫu; app tắt thì `ui_open_flycam` báo lỗi rõ ràng, không treo).
- **Xong khi:** trong 1 cửa sổ chat, câu mẫu ở tiêu chí 7.1 ra 3 phương án đã lưu, số đo đạt. Commit.

## Giai đoạn 3 · App Akunarch: khung Flycam + ô AI + xuất nháp

Mã: `app/src-tauri/src/` (tệp mới `flycam.rs`, `ai_cli.rs`), `app/ui/src/lib/` (`flycam/…`, `world-tour.ts`).

- [x] **3.1 Lệnh Rust gọi bộ giải:** `flycam_scene`, `flycam_solve`, `flycam_list/save/delete` theo phạm vi. Gọi Python bằng `resolve_python_cuda_bin` (đã có numpy), ẩn cửa sổ, ghi sổ tiến trình con (`child_procs.rs`), có hạn giờ. Test Rust với bản đặt hàng mẫu.
- [x] **3.2 `ai_cli.rs` chép từ FilmForge** (dòng đầu `// shortcut: bản chép FilmForge ai_cli.rs, sửa lỗi phải sửa 2 nơi; tách thư viện chung khi có app thứ 3 cần`): dò cài đặt/đăng nhập `claude`, `agy`; dò `codex` (chưa có thì báo "chưa cài"); danh sách model (`agy models`; Claude bí danh); thêm `--effort`; bỏ biến môi trường khoá API như bản gốc. Giữ nguyên chính sách không đọc token/khoá.
- [x] **3.3 Lệnh `flycam_ai_plan`:** (câu tả, số giây, phạm vi, AI, model, mức suy nghĩ, ghim, phương án đang chọn) → prompt gồm sổ rút gọn + thư viện + luật + khuôn JSON → AI trả 3 bản đặt hàng (`agy` dùng `--json-schema`; Claude dùng `--output-format json` + bóc JSON) → giải → vi phạm cứng thì hỏi lại 1 lần kèm danh sách vi phạm. Báo tiến độ cho UI. Test bằng CLI giả (tệp exe giả trả JSON cố định), không gọi AI thật trong test.
- [x] **3.4 Sửa lệch ống kính trong app** (`world-tour.ts`): đọc `lens_mm` (hoặc `fov_deg` cũ = góc ngang) → góc dọc theo tỷ lệ khung trước khi đưa Three.js; áp roll. Test vitest: 38,6 mm ở 16:9 → 29,4° dọc.
- [x] **3.5 Khung `FlycamStudio.svelte`** (dùng chung, bố cục thiết kế 5.7): khung nhìn qua máy lớn + khung cine 2,39:1/16:9 + lưới 1/3; bản đồ nhỏ nhìn từ trên (thế giới: vẽ từ heightmap ô; dự án lẻ: ảnh trực giao của mô hình), chấm điểm kéo được → thành ghim, chấm trắng vị trí máy; cột phải: danh sách đường bay, ô 🎬 Tả cảnh bay + 3 ô chọn (AI/model/mức, nhớ lần chọn, mặc định Claude · Sonnet · vừa), 3 thẻ phương án; thanh tua có vạch điểm + vạch đỏ vi phạm (di chuột thấy lời giải thích); nút ▶ Bay · 💾 Chốt · 🎞 Xuất nháp.
- [x] **3.6 Gắn vào 2 nơi:** `WorldTourViewer.svelte` (thế giới; 2 đường bay cũ hiện chung danh sách, app đọc thẳng `world/flycam/`) và khung xem dự án (`ProjectsStagePanel.svelte` / `RealPbrStageViewport.svelte`; sa bàn cơ khí: clip `idle`/`assemble` chạy theo thanh tua). Nhân vật Tripo và dự án nhiều `.glb` mở được Flycam.
- [x] **3.7 Xuất nháp:** vẽ từng khung 1280×720 vào render target riêng (không phụ thuộc cỡ cửa sổ), lượt 1 màu, lượt 2 vật liệu độ sâu log cùng công thức `render_world_draft.py` (thế giới 5–1.500 m; dự án lẻ: xa = 2 × đường chéo mô hình); đẩy điểm ảnh sang Rust ghép mp4 bằng `resolve_ffmpeg_bin`; nhà nạp/nhả theo khung đang vẽ, chờ nạp xong mới vẽ khung. Ghi `camera.json` (khung, lens, roll, thang depth). Chọn dự án FilmForge từ `E:\FilmForge-Projects\*\project.json` (hiện tên) → chép vào `<id>\source\akunarch\<đường-bay>\`. Kiểm bằng ffprobe: 8 s → đúng 192 khung cả 2 clip.
- [x] **3.8 Test:** Rust (`cargo test`), UI (`npm run check`, vitest), luật v2.0 (`akunarch-runtime` không khối đồ chơi). **Chạy thật trên bản debug cách ly** như R40 (DB bản chép, dự án FilmForge thử), không đụng app/DB sống.
- **Xong khi:** tiêu chí 7.1–7.5 đạt trên bản debug; ảnh chụp khung Flycam (thế giới + 1 dự án lẻ + sa bàn cơ khí) để anh xem. Commit theo từng phần.

## Giai đoạn 4 · FilmForge nhận nền 3D

Mã: `E:\FilmForge\app\src-tauri\src\store.rs`, `commands.rs`, UI `StepScenes.svelte`.

- [x] **4.1** Lệnh liệt kê `source/akunarch/*/camera.json` của dự án (tên đường bay, số giây, có beauty/depth, bản nháp hay bản đẹp).
- [x] **4.2** Mục **"Nền 3D từ Akunarch"** trong bước dựng cảnh; nút **"Dùng làm clip điều khiển cho đoạn N"** → đặt `segments[N].control.source_clip` = beauty.mp4 (đi qua đường rút viền `ffmpeg edgedetect` sẵn có, không node Canny), `control.name` = tên đường bay, `control.kind = "akunarch_3d"`. depth.mp4 chỉ hiện là "có sẵn cho Đợt 6".
- [x] **4.3** Test Rust: dự án mẫu có 1 bộ nền 3D → liệt kê đúng; gắn vào đoạn → `source_clip` đúng, `clip_offset` giữ nguyên luật cũ. `svelte-check` 0 lỗi.
- **Xong khi:** bộ xuất nháp ở 3.7 hiện trong FilmForge và gắn được vào 1 đoạn. Commit.

## Giai đoạn 5 · Kiểm thu (vai "anh khó tính") → `walkthrough.md`

- [x] Chạy đủ tiêu chí 7.1–7.7 của thiết kế, ghi số đo thật (`walkthrough.md`; `claude` trong ô app chờ anh đăng nhập CLI, F24): thời gian AI dựng 3 phương án (Claude Sonnet vừa, `agy`), thời gian xuất nháp 8 s, số vi phạm.
- [x] Soát chất điện ảnh từng công thức bằng ảnh (`gd5/bang-cham/`, 11 câu × 2 đường; 9/10 công thức ≥ 4/5, cú máy dài 3,6 sau 3 vòng — F35): 4 khung (0 %, 33 %, 66 %, 100 %) mỗi công thức, xếp lưới cho anh xem.
- [x] Đối chiếu 1 khung app với 1 khung Blender cùng thời điểm (chỉ dựng cảnh, không render: so ma trận camera + lens).
- [x] 🛑 **Cổng Duyệt (anh) — anh giao em tự chấm thay (11 câu tả, chấm 4 tiêu chí, sửa công thức F30–F37); anh xem 3 clip nháp ở `walkthrough.md`:** anh thử tả vài cảnh thật trên bản debug, chấm cú máy. Chỗ nào chưa "điện ảnh" thì sửa công thức, ghi ledger.

## Giai đoạn 6 · Đóng gói

- [x] Cập nhật `HOAN_THIEN_PHAN_MEM.md` Đợt 4 (đánh `[x]`, 1 dòng nhật ký), `AGENTS.md` nếu thêm lệnh MCP mới, `NHAT_KY_TONG.md`.
- [x] Nâng phiên bản + tag: Akunarch và FilmForge đang khoan phát hành tới hết Đợt 6, nên **chưa gắn tag mới ở Đợt 4**; chỉ commit. Tag gom 1 lần cuối Đợt 6 (như cách Đợt 1–3).
- [x] Hot-swap exe thật: **hỏi anh trước** — anh chốt 2026-12-10: không build máy nhà, không hot-swap; **phát hành qua CI** Akunarch `v2.3.6` + FilmForge `v0.1.8` (gồm cả v2.3.5 / v0.1.7 chưa từng đẩy), anh tự cập nhật trong app.

## Ước lượng

| Giai đoạn | Khối việc | Cửa sổ chat |
|---|---|---|
| 1 Lõi bộ giải | lớn nhất về toán (công thức, giữ khung, sổ bối cảnh) | 1–2 |
| 2 MCP | nhỏ | gộp cuối GĐ1 hoặc 1 |
| 3 App | lớn nhất về giao diện + xuất nháp | 2 |
| 4 FilmForge | nhỏ | gộp cuối GĐ3 |
| 5–6 Kiểm thu + đóng gói | vừa | 1 |

Có thể chạy song song (AGENTS 6.3, 0 GPU, không đụng tệp nhau): sau khi 1.8 chốt khuôn bản đặt hàng thì **GĐ2 (MCP)** và **GĐ4 (FilmForge)** làm song song với phần còn lại; GĐ3 cần lõi xong.

## Rủi ro đã thấy

- Đẩy 192 × 2 ảnh 1280×720 từ WebView sang Rust: phải truyền dạng nhị phân theo lô, không base64 từng ảnh (đo ở 3.7, nếu > 2 phút cho 8 s thì ghi ledger và đổi cách).
- Hộp bao theo node có thể thô với công trình có vòm/cổng (máy không bay xuyên cổng được). Bản đầu chấp nhận, ghi ledger nếu anh muốn bay xuyên cổng.
- Bản đồ nhỏ của dự án lẻ cần ảnh nhìn từ trên: dựng bằng camera trực giao ngay trong khung, không render Blender.
