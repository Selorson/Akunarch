# Kế hoạch thi công: VN 1 tuyến + Phim bộ (Kho cảnh chung)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kho cảnh chung trong Akunarch, Trường quay VN 1 tuyến (mốc canon, kiểm tuyến, sân khấu 3D + hologram, Phòng giọng OmniVoice), trình chơi VN trên Selorson, và ghép tập phim 15 phút trong FilmForge, tất cả có cổng MCP.

**Architecture:** Akunarch giữ dữ liệu gốc (bảng `scene_library` + tệp dưới `E:\Akunarch\library\`, kịch bản VN v2 dưới `projects/<slug>/vn/`). Mọi luật (khóa, kiểm tuyến) nằm ở lõi Rust, MCP chỉ gọi lệnh IPC qua CDP như các công cụ hiện có, nên luật áp cho cả giao diện lẫn AI. FilmForge đọc kho bằng SQLite chỉ đọc và nộp clip qua thư mục `library/inbox/`. Selorson nhận gói VN theo kiểu Nháp trước, phát clip theo cảnh.

**Tech Stack:** Tauri 2 + Rust (rusqlite) + Svelte 5 + Three.js (Akunarch, FilmForge); Node MCP (`node:test`); Selorson backend axum + SeaORM + `aws-sdk-s3` (R2 đã có sẵn), frontend SvelteKit + Capacitor + Tauri; ffmpeg; OmniVoice qua `GpuJobQueue` mode `tts_omnivoice`.

**Spec:** `E:\Akunarch\docs\vn-phim\vn_phim_design.md` (anh duyệt 2026-12-11).

## Global Constraints

- Chỉ code + test. Không render H3/ComfyUI, không chạy OmniVoice thật, không đẩy R2/Alpha thật, trừ khi anh bấm hoặc cho phép trong chat.
- Bản đầu **1 tuyến** mã `chinh`; dữ liệu giữ trường `route_id` để sau thêm tuyến.
- Trạng thái duyệt đúng 3 giá trị: `nhap`, `duyet`, `khoa`.
- AI (người gọi khác `app`) **không** đổi trạng thái, **không** sửa/xóa mục `khoa`; sửa mục `duyet` thì mục tự về `nhap`. Thông báo từ chối: `Mục đang khóa, anh mở khóa trong app mới sửa được.`
- Xóa mục kho = dời tệp vào `E:\Akunarch\library\_trash\<YYYY-MM-DD>\`, không xóa cứng.
- Đẩy sang Selorson luôn Nháp (`status = "draft"`, `is_active = false`).
- Phim lên Selorson bản web bằng **link YouTube**; tệp phim chỉ đẩy lên Beta (desktop).
- Giọng: OmniVoice, tiếng Việt; tiếng Anh chỉ phụ đề.
- Phim xuất bản chính 1080p, 24 khung/giây, x264 CRF 16, âm tổng −14 LUFS; tùy chọn SeedVR2 1440p/4K, FILM 48 khung/giây, cắt 9:16.
- Chữ giao diện tiếng Việt theo Rule #36 (không "ạ", không "bát").
- Màu nhân vật: Okita đỏ, Unikey cam, Dona vàng, Pha lục, Arya lam, Tom chàm, Fiora tím; hologram dùng màu nhân vật.
- Không dùng hình giả cho nhân vật chưa có mô hình (hiện "chưa có mô hình").
- Không đụng NeuroForge, `D:\ComfyUI-Rieng`, `D:\AI-Models`. Đọc `co_writer.db` chỉ đọc.
- Commit máy nhà, không push, không hot-swap. Mỗi giai đoạn một cửa sổ chat; cuối giai đoạn `/code-review` + ghi `walkthrough.md`.

## Review Focus

1. **Sửa chữ câu thoại sau khi đã lồng giọng** → giọng cũ bị coi là lỗi thời: kiểm tuyến báo `voice_stale`, đóng gói không kèm giọng đó, trình chơi chạy không giọng. (Task 2.3, 3.2)
2. **Nhánh vòng lại** (lựa chọn quay về câu trước) → kiểm tuyến vẫn dừng, không lặp vô hạn, vẫn bắt đúng mốc thiếu. (Task 2.2)
3. **Mục kho bị xóa hay tệp mất** mà câu thoại còn trỏ tới → kiểm tuyến `asset_missing`, đóng gói bị chặn; trình chơi hiện chữ, không sập. (Task 2.2, 4.2)
4. **Mở tập VN định dạng cũ (v1)** → đọc được, nâng lên v2 trong bộ nhớ; lần lưu đầu sao lưu tệp v1 cạnh bên rồi mới ghi v2. (Task 2.1)
5. **Người chơi có ô lưu cũ mà tập đã đổi** (câu thoại trong ô lưu bị xóa) hoặc **clip lỗi mạng/404** → về câu đầu gần nhất có mốc canon (hoặc đầu tập) kèm thông báo; clip lỗi thì hiện ảnh/chữ và chơi tiếp. (Task 4.2)

---

## Giai đoạn 0 · Bản mẫu giao diện (anh duyệt trước khi code giao diện)

### Task 0.1: Bản mẫu HTML tĩnh

**Files:**
- Create: `E:\Akunarch\docs\vn-phim\mockups\player.html` (khung thoại, menu nhanh, xem lại câu cũ, sơ đồ tuyến, thư viện)
- Create: `E:\Akunarch\docs\vn-phim\mockups\hologram.html` (Three.js từ cdnjs, một khối người thay mô hình, shader hologram đổi được 7 màu)
- Create: `E:\Akunarch\docs\vn-phim\mockups\studio.html` (Trường quay: cây Bộ → Tuyến → Tập, sơ đồ nhánh, thẻ câu thoại có trạng thái, bảng mốc canon)

- [x] **Step 1:** Viết 3 tệp; tông Akunalia, nền tối, hologram theo cảm giác ảnh Pha (fresnel + sọc quét + nhấp nháy). Không dùng hình, chữ, bố cục của Steins;Gate / FGO / Date A Live.
- [x] **Step 2:** Mở bằng trình duyệt trong app (`preview_start` với `file:///...`), chụp, gửi anh.
- [x] **Step 3:** 🛑 Anh duyệt. Ghi các sửa vào `ledger.md` dạng `Ruling:`. Shader trong `hologram.html` là bản gốc cho Task 2.5 và 4.3.

---

## Giai đoạn 1 · Kho cảnh + luật khóa + cổng MCP nền (Akunarch)

Thư mục làm việc: `E:\Akunarch\app\src-tauri` (Rust), `E:\Akunarch\app\ui`, `E:\Akunarch\mcp\akunarch-mcp`.

### Task 1.1: Bảng kho + luật khóa ở lõi

**Files:**
- Create: `app/src-tauri/src/scene_library.rs`
- Modify: `app/src-tauri/src/db.rs` (`init_schema`: thêm 2 bảng)
- Modify: `app/src-tauri/src/lib.rs` (`mod scene_library;`)
- Test: trong `scene_library.rs` (`#[cfg(test)] mod tests`, DB `:memory:` + `tempfile`)

**Interfaces — Produces:**
- Bảng:
  ```sql
  CREATE TABLE IF NOT EXISTS scene_library (
    id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('clip','still','manga','voice','bgm','model3d','overlay')),
    file_path TEXT NOT NULL, title TEXT NOT NULL DEFAULT '', chapter INTEGER,
    characters_json TEXT NOT NULL DEFAULT '[]', tags_json TEXT NOT NULL DEFAULT '[]',
    duration_sec REAL, source_app TEXT NOT NULL DEFAULT 'akunarch',
    status TEXT NOT NULL DEFAULT 'nhap' CHECK(status IN ('nhap','duyet','khoa')),
    byte_size INTEGER NOT NULL DEFAULT 0, sha256 TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS edit_log (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL,
    actor TEXT NOT NULL, target TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '');
  ```
- `pub enum SceneKind { Clip, Still, Manga, Voice, Bgm, Model3d, Overlay }` (serde `snake_case`)
- `pub enum ReviewStatus { Nhap, Duyet, Khoa }` (serde `snake_case`), dùng lại ở GĐ2–3
- `pub enum Actor { App, Mcp(String) }` + `pub fn parse_actor(s: Option<&str>) -> Actor` (`None`/`"app"` → `App`, `"mcp:<tên>"` → `Mcp`, còn lại → `Mcp("khac")`)
- `pub fn ensure_editable(status: ReviewStatus, actor: &Actor) -> Result<(), String>`
- `pub fn next_status_after_edit(status: ReviewStatus, actor: &Actor) -> ReviewStatus` (`Mcp` + `Duyet` → `Nhap`; còn lại giữ)
- `pub struct SceneItem { id, kind, file_path, title, chapter: Option<u32>, characters: Vec<String>, tags: Vec<String>, duration_sec: Option<f64>, source_app, status, byte_size: u64, sha256, created_at, updated_at }`
- `pub fn library_root() -> PathBuf` = `db::akunarch_projects_root().parent().join("library")`
- `pub fn scene_import(conn, root: &Path, src: &Path, input: SceneImportInput, actor: &Actor) -> Result<SceneItem, String>`: chép tệp vào `root/<kind>/<id>.<ext>`, tính sha256, id = `sc_` + 12 ký tự hex ngẫu nhiên; trùng sha256 + kind thì trả mục cũ, không chép lại.
- `pub fn scene_list(conn, f: &SceneFilter) -> Result<Vec<SceneItem>, String>` (lọc `kind`, `chapter`, `character`, `status`)
- `pub fn scene_update_meta(conn, id, patch: SceneMetaPatch, actor) -> Result<SceneItem, String>` (title, chapter, characters, tags)
- `pub fn scene_set_status(conn, id, status, actor) -> Result<SceneItem, String>` (`Mcp` luôn bị từ chối)
- `pub fn scene_delete(conn, root, id, actor) -> Result<(), String>` (dời vào `_trash/<ngày>/`)
- `pub fn log_edit(conn, actor: &Actor, target: &str, action: &str, detail: &str) -> Result<(), String>`; mọi hàm ghi ở trên đều gọi.

- [x] **Step 1: Viết test hỏng:** `mcp_cannot_edit_locked` (mục `khoa` + `Mcp` → `Err` đúng câu từ chối), `mcp_edit_approved_resets_to_nhap`, `mcp_cannot_set_status`, `app_can_unlock`, `import_dedups_by_sha256`, `delete_moves_to_trash` (tệp gốc mất, có trong `_trash`), `every_write_logs_actor` (đếm dòng `edit_log`).
- [x] **Step 2:** `cargo test --lib scene_library` → FAIL (chưa có module).
- [x] **Step 3:** Cài đặt các hàm trên.
- [x] **Step 4:** `cargo test --lib scene_library` → PASS; `cargo test --lib` toàn bộ vẫn xanh.
- [x] **Step 5:** Commit `feat(kho-canh): bảng scene_library + luật khóa ở lõi`.

### Task 1.2: Lệnh IPC + hộp thư FilmForge

**Files:** Modify `app/src-tauri/src/lib.rs` (lệnh + `generate_handler!`), `scene_library.rs`.

**Interfaces — Produces (lệnh Tauri, tham số camelCase phía JS):**
`scene_library_list(filter)`, `scene_library_import(srcPath, input, actor?)`, `scene_library_update(id, patch, actor?)`, `scene_library_set_status(id, status, actor?)`, `scene_library_delete(id, actor?)`, `scene_library_import_inbox(actor?) -> ImportInboxReport { imported: Vec<SceneItem>, rejected: Vec<{ dir, reason }> }`.
- Hộp thư: mỗi thư mục con `library/inbox/<tên>/` có đúng 1 tệp media + `meta.json` (`{ kind, title, chapter?, characters?, tags?, duration_sec?, source_app }`). Nhập xong dời thư mục vào `library/inbox/_da_nhap/`. Thiếu hoặc hỏng `meta.json` thì đưa vào `rejected` và để nguyên.

- [x] **Step 1:** Test `inbox_imports_valid_and_rejects_bad` (1 thư mục đúng, 1 thiếu meta, 1 kind lạ) → FAIL.
- [x] **Step 2:** Cài đặt `import_inbox(conn, root, actor) -> ImportInboxReport` + bọc lệnh.
- [x] **Step 3:** `cargo test --lib` → PASS. Commit `feat(kho-canh): lệnh IPC + hộp thư nhập từ FilmForge`.

### Task 1.3: Trang Kho cảnh trong app

**Files:** Create `app/ui/src/lib/components/SceneLibraryPanel.svelte`; Modify `app/ui/src/lib/types.ts` (kiểu `SceneItem`, `ReviewStatus`), chỗ gắn tab ở `routes/+page.svelte` theo cách các panel hiện có; Test `app/ui/tests/scene-library.test.mjs` (hàm lọc/sắp xếp thuần tách ra `lib/sceneLibrary.ts`).

- [x] **Step 1:** Test `filterScenes` (theo kind/chương/nhân vật/trạng thái) và `statusBadge` (`nhap` → "Nháp", `duyet` → "Đã duyệt", `khoa` → "Đã khóa 🔒") → FAIL.
- [x] **Step 2:** Cài đặt `lib/sceneLibrary.ts` + panel: lưới thẻ có xem thử (ảnh/clip/âm/mô hình `.glb` bằng viewer sẵn có), nút Duyệt / Khóa / Mở khóa / Xóa, nút "Nhập hộp thư".
- [x] **Step 3:** `npm test` + `npm run check` → sạch. Commit `feat(kho-canh): trang Kho cảnh`.

### Task 1.4: Cổng MCP kho

**Files:** Create `mcp/akunarch-mcp/src/library.mjs`; Modify `src/server.mjs` (đăng ký tool); Test `mcp/akunarch-mcp/tests/library.test.mjs` (giả `s.invoke`).

**Interfaces — Produces:** `actorFrom(clientInfo) -> 'mcp:<tên client, chữ thường, mặc định khac>'` (dùng lại ở GĐ2–3). Tool: `scene_list`, `scene_import`, `scene_update` (không có tham số trạng thái), `scene_import_inbox`. Mọi lệnh ghi gửi `actor`.

- [x] **Step 1:** Test: mọi tool ghi gửi `actor` bắt đầu bằng `mcp:`; `scene_update` bỏ qua trường `status` nếu AI gửi kèm; lỗi khóa từ app trả nguyên văn cho AI → FAIL.
- [x] **Step 2:** Cài đặt.
- [x] **Step 3:** `npm test` (MCP) → PASS. Commit `feat(mcp): cổng Kho cảnh`.
- [x] **Step 4:** `/code-review` GĐ1, ghi `walkthrough.md` mục GĐ1.

---

## Giai đoạn 2 · Bộ máy VN v2 + Trường quay (Akunarch)

### Task 2.1: Định dạng v2 + lưu/đọc + nâng cấp v1

**Files:** Create `app/src-tauri/src/vn_v2.rs`; Modify `lib.rs`; Test trong module.

**Interfaces — Produces (serde, `schema_version = "2"`):**
- `VnSeries { schema_version, slug, title_vi, title_en, cast: Vec<VnCastMember>, canon: Vec<VnChapterCanon>, routes: Vec<VnRoute> }`
- `VnCastMember { id, name_vi, name_en, color_hex, model_scene_id: Option<String>, voice_profile_id: Option<String> }`; bộ mặc định 7 người theo Global Constraints (mã `okita, unikey, dona, pha, arya, tom, fiora`).
- `VnChapterCanon { chapter: u32, milestones: Vec<VnMilestone> }`, `VnMilestone { id, order: u32, summary_vi, timeline: u8 }`
- `VnRoute { id, title_vi, episode_slugs: Vec<String> }` (mặc định một tuyến `chinh`)
- `VnEpisodeV2 { schema_version, slug, series_slug, route_id, chapter: u32, title_vi, title_en, synopsis_vi, synopsis_en, entry_node_id, vars: Vec<VnVarDef { id, label_vi, initial: i32 }>, bgm_scene_id: Option<String>, nodes: Vec<VnNodeV2>, tips, memory_shards }` (`tips`/`memory_shards` giữ kiểu v1)
- `VnNodeV2 { id, status: ReviewStatus, speaker_id, expression, text_vi, text_en, milestone_id: Option<String>, scene: VnScene, voice_scene_id: Option<String>, voice_text_hash: Option<String>, next_node_id: Option<String>, choices: Vec<VnChoiceV2>, hotspots (kiểu v1), unlock_tip_ids, unlock_shard_id, ending: Option<VnEnding> }`
- `VnScene { kind: clip|stage3d|manga, asset: VnAssetRef { scene_id: Option<String>, legacy_path: Option<String> }, stage: Vec<VnStageActor { cast_id, slot: left|center|right, pose, expression, hologram: bool }>, transition: none|fade|slide|shake|flash }`
- `VnChoiceV2 { id, label_vi, label_en, target_node_id, effects: Vec<{ var, delta: i32 }>, require: Option<{ var, op: gte|lte|eq, value: i32 }>, grant_shard_id }`
- `VnEnding { kind: true_end|bad_end, title_vi }`
- Lưu: `projects/<series>/vn/series.json`, `projects/<series>/vn/episodes/<slug>.json` (ghi nguyên tử `.tmp` rồi đổi tên).
- `pub fn upgrade_v1(doc: VnEpisodeDocument, series_slug: &str, chapter: u32) -> VnEpisodeV2`: `backdrop_path` → `scene.kind = stage3d` + `asset.legacy_path`; `voice_vi_path` → giữ dạng `legacy` trong `voice_scene_id = None` + ghi chú; mọi node `status = nhap`; `route_id = "chinh"`.
- Lệnh: `vn2_series_get(slug)`, `vn2_series_save(series, actor?)`, `vn2_episode_get(series, slug)` (tự nâng v1 nếu chỉ có v1), `vn2_episode_save(series, episode, actor?)`, `vn2_node_upsert(series, slug, node, actor?)`, `vn2_node_delete(series, slug, nodeId, actor?)`. Luật khóa áp theo từng node (`ensure_editable` + `next_status_after_edit`).

- [x] **Step 1:** Test hỏng: `roundtrip_v2`, `upgrade_v1_maps_backdrop_and_status`, `first_save_of_v1_backs_up_original` (tạo `<slug>.v1.bak.json`), `mcp_cannot_edit_locked_node`, `default_series_has_7_cast_colors`.
- [x] **Step 2:** `cargo test --lib vn_v2` → FAIL. **Step 3:** Cài đặt. **Step 4:** PASS + toàn bộ `cargo test --lib`. **Step 5:** Commit `feat(vn): định dạng v2 + nâng cấp v1`.

### Task 2.2: Kiểm tuyến (lint)

**Files:** Create `app/src-tauri/src/vn_lint.rs`; lệnh `vn2_lint(series, slug) -> Vec<VnLintIssue>`.

**Interfaces — Produces:** `pub fn lint_episode(ep: &VnEpisodeV2, canon: Option<&VnChapterCanon>, cast_ids: &HashSet<String>, lookup: &dyn Fn(&str) -> Option<SceneItem>) -> Vec<VnLintIssue>`; `VnLintIssue { code, severity: error|warning, node_id: Option<String>, message_vi }`.
Mã lỗi (error): `entry_missing`, `dangling_target`, `no_true_ending`, `milestone_missing`, `milestone_order`, `asset_missing`, `speaker_missing`, `var_undefined`. Cảnh báo: `orphan_node`, `voice_stale`, `voice_missing`, `asset_not_approved`.

Thuật toán mốc canon: duyệt trạng thái `(node_id, i)` với `i` = số mốc đã qua đúng thứ tự, bắt đầu `(entry, 0)`, tập `visited` chặn lặp. Vào node có `milestone_id = m`: nếu `m == mốc[i]` thì `i+1`; nếu `m` là mốc đã qua (`< i`) thì bỏ qua (cho phép nhắc lại); nếu `m` nằm sau `mốc[i]` thì `milestone_order`. Tới node `true_end` mà `i < số mốc` thì `milestone_missing` (ghi mốc thiếu đầu tiên). Bỏ qua điều kiện `require` (xét mọi lựa chọn như đi được, chấp nhận báo dư; ghi rõ trong `message_vi`). `voice_stale` khi `voice_text_hash != sha256(text_vi)`.

- [x] **Step 1:** Test hỏng (mỗi mã một test) + `cycle_terminates` (lựa chọn vòng về câu trước, mốc vẫn thiếu → đúng 1 `milestone_missing`) + `bad_end_skipping_milestone_ok` + `edit_text_marks_voice_stale`.
- [x] **Step 2–4:** FAIL → cài đặt → PASS. **Step 5:** Commit `feat(vn): kiểm tuyến mốc canon`.

### Task 2.3: Đóng gói v2

**Files:** Modify `vn_v2.rs` (hoặc `vn_pack.rs` mới nếu dài); lệnh `vn2_pack(series, slug) -> VnPackV2Result { zip_path, size_bytes, streamed: Vec<{ scene_id, sha256, byte_size, kind }> }`.
- Từ chối khi `lint_episode` còn `error`.
- Zip `projects/<series>/dist/vn_episode_<slug>.zip`: `episode.json` (v2), `series.json` rút gọn (cast + canon của chương), `assets/` chứa `still`, `manga`, `voice`, `bgm` đã nén (ảnh → `.webp`, âm → `.opus`, dùng ffmpeg mà Akunarch đang dùng); `clip` và `model3d` **không** vào zip, chỉ liệt kê trong `streamed` + `manifest.json`.
- Câu có `voice_stale` thì bỏ giọng khỏi gói.
- `model3d` liệt kê trong `streamed` phải là bản đã nén meshopt (dùng công cụ meshopt Akunarch đang có); đo cỡ mô hình Pha sau nén, ghi `Ruling:` trần dung lượng cho điện thoại.

- [x] Test hỏng: `pack_refuses_on_lint_error`, `pack_excludes_clips_lists_streamed`, `pack_drops_stale_voice` → cài đặt → PASS → commit `feat(vn): đóng gói v2`.

### Task 2.4: Lõi chơi dùng chung (TS thuần)

**Files:** Create `app/ui/src/lib/vn/engine.ts`; Test `app/ui/tests/vn-engine.test.mjs` + fixture `app/ui/tests/fixtures/vn_ep_mau.json` (tệp này chép y nguyên sang Selorson ở Task 4.2 để giữ 2 bên chạy giống nhau).

**Interfaces — Produces:** `createState(ep): VnPlayState { nodeId, vars: Record<string, number>, seen: string[], shards: string[], tips: string[], history: string[] }`; `advance(ep, st): VnPlayState`; `choose(ep, st, choiceId): VnPlayState` (áp `effects`, từ chối nếu `require` sai); `availableChoices(ep, st)`; `isEnding(ep, st): VnEnding | null`; `resume(ep, saved): { state, notice?: string }` (node mất → mốc canon gần nhất đã thấy, không có thì `entry`).

- [x] Test hỏng: đi thẳng tới `true_end`, lựa chọn cộng thân thiết, `require` chặn, `resume` khi node bị xóa → cài đặt → `npm test` PASS → commit `feat(vn): lõi chơi`.

### Task 2.5: Trường quay VN v2 + sân khấu 3D + hologram

**Files:** Create `app/ui/src/lib/vn/hologram.ts` (chép shader từ `mockups/hologram.html`: `createHologramMaterial(colorHex: string): THREE.ShaderMaterial`, `applyHologram(obj: THREE.Object3D, on: boolean, colorHex)`), `app/ui/src/lib/components/vn/VnStage3D.svelte`, `VnStudioV2.svelte`; Modify `VnDirectorStagePanel.svelte` (thêm lối vào v2, giữ v1 chạy được); Modify `types.ts`.
- Trường quay theo bản mẫu GĐ0: cây Bộ → Tuyến → Tập, sơ đồ nhánh, thẻ câu (trạng thái, mốc, kiểu cảnh, nhân vật trên sân khấu, lựa chọn + hiệu ứng), bảng mốc canon theo chương, khung kiểm tuyến (bấm lỗi nhảy tới câu), nút Đóng gói (mờ khi còn lỗi), xem thử chơi bằng `engine.ts`.
- Sân khấu 3D: nạp `.glb` từ kho theo `cast.model_scene_id`, 3 chỗ đứng, thở nhẹ (dao động scale/vị trí ngực, không cần rig), bật hologram từng nhân vật. Nhân vật không có mô hình → thẻ "chưa có mô hình".

- [x] Test hỏng `app/ui/tests/vn-hologram.test.mjs`: `createHologramMaterial('#3fd9b0')` có uniform màu đúng, `transparent = true`, blending cộng → cài đặt → `npm test` + `npm run check` sạch.
- [x] Chạy bản debug cách ly (`docs/flycam/gd5/tools/debug_app.ps1 -FreshDb`), tạo bộ mẫu 1 tập 6 câu (1 mốc, 1 lựa chọn, 1 kết xấu), gắn mô hình Pha, bật hologram, chụp 1 ảnh gửi anh.
- [x] Commit `feat(vn): trường quay v2 + sân khấu 3D + hologram`.

### Task 2.6: Cổng MCP VN

**Files:** Create `mcp/akunarch-mcp/src/vn.mjs`; Modify `server.mjs`; Test `tests/vn.test.mjs`.
Tool: `vn_series_get`, `vn_series_save` (cast/canon/routes), `vn_episode_get`, `vn_node_upsert`, `vn_node_delete`, `vn_lint`, `vn_pack`, `vn_chapter_source(chapter)` (đọc chương từ Co-Writer bằng `cowriter.mjs` chỉ đọc, trả văn bản để AI tự soạn câu thoại rồi `vn_node_upsert`), `vn_push_draft` (dùng `selorson_push_draft` hiện có với gói v2).
Dịch EN: AI điền `text_en` qua `vn_node_upsert` theo `E:\Selorson\_translations\en\glossary.md`, chỉ khi anh ra lệnh sau khi chốt bản Việt.
- [x] Test: mọi tool ghi gửi `actor`; `vn_node_upsert` lên node khóa trả lỗi khóa nguyên văn; `vn_chapter_source` mở DB chế độ chỉ đọc → PASS → commit → `/code-review` GĐ2 → `walkthrough.md`.

---

## Giai đoạn 3 · Phòng giọng OmniVoice (Akunarch)

### Task 3.1: Hồ sơ giọng

**Files:** Create `app/src-tauri/src/voice_room.rs`; lưu `projects/<series>/vn/voices.json`.
**Interfaces — Produces:** `VoiceProfile { id, cast_id, ref_scene_id (mục kho kind voice), ref_text, params: { speed: f32, seed: i64, extra: Map }, status: ReviewStatus }`; lệnh `voice_profiles_get(series)`, `voice_profile_save(series, profile, actor?)` (luật khóa như kho).
- Đọc đúng tham số mà `tts_omnivoice` trong `gpu_queue.rs` nhận trước khi đặt tên trường `params`; trường lạ để trong `extra`.
- [x] Test `profile_lock_rules`, `profile_requires_ref_voice_item` → PASS → commit.

### Task 3.2: Lồng tiếng câu / cả tập

**Interfaces — Produces:** lệnh `voice_enqueue_lines(series, slug, nodeIds: Vec<String>, actor?) -> Vec<String /*job id*/>`: xếp hàng `tts_omnivoice` qua `GpuJobQueue`; **từ chối nếu hồ sơ giọng của người nói chưa `khoa`** (AI chỉ được lồng bằng giọng anh đã chốt) hoặc node `khoa`. Job xong: nhập tệp vào kho (`kind voice`, `source_app = "akunarch-voice"`), gán `voice_scene_id`, `voice_text_hash = sha256(text_vi)`.
- [x] Test (giả job xong bằng tệp `.wav` mẫu): `enqueue_refuses_unlocked_profile`, `job_done_links_voice_and_hash`, `edit_after_voice_is_stale` (dùng lại lint `voice_stale`) → PASS.
- [x] UI: trang Phòng giọng (danh sách 7 nhân vật theo màu, nạp giọng mẫu, ô chữ mẫu, thông số, nút Nghe thử = lồng 1 câu mẫu, Chốt), nút "Lồng câu này" / "Lồng cả tập" trong Trường quay, nghe lại + Duyệt/Làm lại từng câu.
- [x] MCP: `voice_profiles_get`, `voice_enqueue_lines` → test → commit → `/code-review` GĐ3 → `walkthrough.md`. **Không chạy OmniVoice thật** trừ khi anh cho.

---

## Giai đoạn 4 · Selorson: trình chơi VN (backend + web/Android/desktop)

Thư mục: `E:\Selorson\backend-v3`, `E:\Selorson\frontend-v3`. Đầu giai đoạn: đọc `admin_promote.rs`, `admin_sync.rs` (đường R2 có sẵn) và cách migration đang làm, rồi đặt tên theo đúng lệ repo.

### Task 4.1: Backend VN

- Migration bảng `vn_series` (id, slug, title_vi, title_en, cast_json, status, is_active, timestamps), `vn_episodes` (id, series_id, slug, chapter, title_vi, title_en, synopsis_vi, synopsis_en, package_url, manifest_json, size_bytes, status, is_active, timestamps), `vn_saves` (id, user_id, episode_id, slot 0–9, state_json, updated_at; duy nhất `(user_id, episode_id, slot)`).
- Admin: `POST /api/v1/admin/vn/episodes` (nhận zip v2 + clip theo `manifest.streamed`, luôn Nháp), xem trước, và đưa vào luồng 🚀 Alpha sẵn có (tệp lên R2/Cloudinary theo cấu hình hiện tại).
- Công khai: `GET /api/v1/vn/series`, `GET /api/v1/vn/series/:slug/episodes` (chỉ `is_active`), `GET /api/v1/vn/episodes/:slug`.
- Tiến độ (cần đăng nhập): `GET/PUT/DELETE /api/v1/vn/saves/:episode_slug/:slot`; `state_json` ≤ 64 KB.
- [x] Test: tải lên luôn Nháp; công khai không thấy Nháp; lưu tiến độ của người A không đọc được bằng tài khoản B; `slot` ngoài 0–9 → 400; `state_json` quá cỡ → 413 → PASS → commit.

### Task 4.2: Trình chơi + trang `/vn`

**Files:** Create `src/lib/vn/engine.ts` (chép từ Akunarch Task 2.4) + `tests/vn-engine.test.mjs` + fixture chép y nguyên; `src/lib/vn/saves.ts` (lưu máy + đồng bộ khi đăng nhập: bản có `updated_at` mới hơn thắng); `src/lib/vn/hologram.ts` (chép); `src/lib/vn/VnPlayer.svelte`, `VnBacklog.svelte`, `VnRouteMap.svelte`, `VnGallery.svelte`; routes `src/routes/(app)/vn/+page.svelte`, `src/routes/(app)/vn/[slug]/+page.svelte`; nút "Xem bản VN" trong trang chương. `lib/world/ui/VNScenePlayer.svelte` giữ nguyên (thế giới mở tạm dừng).
- Tính năng: 10 ô lưu, xem lại câu cũ + nghe lại giọng, tự chạy, tua đoạn đã đọc, tốc độ chữ, tắt nhạc/giọng, thư viện clip/tranh đã mở, sơ đồ tuyến, TIPS, Mảnh Ký Ức, thành tích, thanh thân thiết.
- Clip tải theo cảnh, tải trước 1 cảnh kế; clip lỗi → hiện ảnh/chữ, chơi tiếp.
- [x] Test: engine chạy fixture giống Akunarch; `saves.ts` chọn bản mới hơn; `resume` node mất → có `notice`; clip 404 không làm dừng `advance` → `npm run test:runtime` + `npm run check` sạch → commit.

### Task 4.3: Tải chương về máy (Android + desktop)

- Nút "Tải về chơi không cần mạng" chỉ hiện ở bản Capacitor/Tauri; tải zip + clip trong `streamed`, kiểm sha256, trình chơi ưu tiên bản trên máy.
- [x] Test hàm thuần chọn nguồn (`resolveAsset(sceneId, offlineIndex, remoteUrl)`) + kiểm sha256 sai → xóa tệp và báo → PASS → commit → `/code-review` GĐ4 → `walkthrough.md`.

---

## Giai đoạn 5 · FilmForge: tập phim + cổng MCP

Thư mục: `E:\FilmForge\app`. Đầu giai đoạn đọc `store.rs` (`Project`, `Segment`), `media.rs` (loudnorm, xfade), `pipeline.rs`.

### Task 5.1: Tập phim

**Files:** Create `app/src-tauri/src/episode.rs` (+ test), lưu `E:\FilmForge-Projects\episodes\<id>\episode.json`.
**Interfaces — Produces:** `EpisodeProject { id, title, number: u32, parts: Vec<EpisodePart>, bgm_path: Option<String>, subtitles: Vec<SubtitleCue { start, end, text_vi, text_en }>, overlays: Vec<OverlayCue { start, end, path, x, y, scale }>, export: EpisodeExport { upscale: none|p1440|p2160, fps48: bool, vertical_916: bool }, youtube_url: Option<String> }`; `EpisodePart { kind: intro|segment|ending|preview, label, clips: Vec<ClipRef { source: library|ff_project, id, in_sec, out_sec }>, dialogue: Vec<DialogueRef { voice_scene_id, at_sec }> }`; intro/ending đánh dấu `shared = true` để dùng lại.
- Đọc Kho cảnh: mở `%LOCALAPPDATA%\Akunarch\akunarch.db` **chỉ đọc** (`?mode=ro` + `PRAGMA query_only = ON`), chỉ lấy mục `duyet`/`khoa`.
- Nộp clip vào kho: ghi `E:\Akunarch\library\inbox\<tên>\` (tệp + `meta.json` đúng khuôn Task 1.2), không ghi DB Akunarch.
- `preview` tự ghép nháp: lấy tối đa 6 đoạn 2–3 giây đều nhau từ các part `segment` của tập kế.
- [x] Test: `reads_library_readonly` (ghi thử bị từ chối), `inbox_meta_matches_akunarch_schema`, `auto_preview_from_next_episode`, `total_duration` ~15 phút cảnh báo khi lệch ±30 % → PASS → commit.

### Task 5.2: Xuất tập

**Files:** Create `app/src-tauri/src/episode_export.rs`.
- Dựng lệnh ffmpeg: nối part, giọng thoại tại `at_sec`, nhạc hạ khi có thoại (`sidechaincompress`), tổng `loudnorm` −14 LUFS (dùng hàm có sẵn trong `media.rs`), `1920×1080`, 24 khung/giây, `libx264 -crf 16 -preset slow`, AAC 320 kbps; xuất thêm `.vtt` VI và EN; tùy chọn SeedVR2 / FILM qua workflow sẵn có trong `workflows.rs`; tùy chọn bản 9:16 cắt giữa.
- Hàng đợi chạy suốt đêm: mỗi part là một bước có dấu hoàn thành trên đĩa, chạy lại bỏ qua bước đã xong.
- [x] Test (chỉ dựng chuỗi lệnh và tệp `.vtt`, không chạy ffmpeg dài): `export_args_1080p24_crf16`, `ducking_filter_present_when_dialogue`, `vtt_formats_timestamps`, `resume_skips_done_parts` → PASS. Chạy thật 1 lần với 2 clip ngắn có sẵn (CPU, < 1 phút) để chắc ffmpeg nhận lệnh → commit.

### Task 5.3: Lên Selorson + cổng MCP FilmForge

- Ô "Link YouTube" trong tập + nút "Gửi Nháp lên Selorson": tạo mục `/videos` Nháp với `video_path = link YouTube` (frontend Selorson đã nhận link YouTube trong `lib/video/video-utils.ts`). Bản desktop/Beta: nút "Đẩy tệp lên Beta" tải từng khúc (backend giới hạn 512 MB/lần; thêm đường nhận từng khúc ở backend Selorson nếu chưa có, chỉ bật ở Beta).
- `E:\FilmForge\mcp\filmforge-mcp\` theo khuôn akunarch-mcp (CDP cổng **9242**): `episode_create`, `episode_get`, `episode_set_parts`, `library_list`, `episode_export_enqueue`, `episode_link_youtube_draft`.
- [x] Test MCP (giả `invoke`) + test link YouTube hợp lệ / không hợp lệ → PASS → commit → `/code-review` GĐ5 → `walkthrough.md`.

---

## Cuối đợt

- [x] Cập nhật `HOAN_THIEN_PHAN_MEM.md` (Đợt 5, 6 đánh dấu + nhật ký), nâng phiên bản + tag máy nhà (Akunarch `v2.3.7`, FilmForge `v0.1.9`, Selorson Admin `desktop-admin-v0.1.20` + backend `backend-v0.1.19`), không push, báo anh. — 2026-12-11

## Ghi chú cho người làm

- Mỗi giai đoạn một cửa sổ chat; mở đầu bằng đọc `vn_phim_design.md`, mục giai đoạn đó trong file này, và `ledger.md`.
- Lệch kế hoạch thì ghi `Ruling: <quyết định> — <lý do> — <số đo>` vào `ledger.md`.
- Codex: ngoài đợt này; khi anh cài Codex thì đăng ký `akunarch-mcp` / `filmforge-mcp` cho nó.
