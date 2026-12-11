#!/usr/bin/env node
// MCP server `akunarch` (stdio) — cổng điều khiển AI cho Akunarch. Xem README.md.
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { z } from 'zod';
import { appStatus, connectApp, createSessionGetter } from './app.mjs';
import { projectList, projectGet, projectPatch, projectCreate, projectImportFile, ASSET_KINDS } from './projects.mjs';
import {
	gpuEnqueue,
	gpuJobs,
	gpuWait,
	gpuCancel,
	comfyCloudConfig,
	comfyCloudShutdown,
	comfyCloudStatus,
	comfyCloudPushSelected,
	redactMcpSecrets
} from './gpu.mjs';
import { uiOpenProject, uiScreenshot } from './ui.mjs';
import { openCowriterRO, cowriterEntity, cowriterSearch } from './cowriter.mjs';
import { selorsonAudit, selorsonPushDraft } from './selorson.mjs';
import { flycamScene, flycamRecipes, flycamSolve, flycamList, uiOpenFlycam, connectAppQuick } from './flycam.mjs';
import { actorFrom, sceneList, sceneImport, sceneUpdate, sceneImportInbox, SCENE_KINDS, REVIEW_STATUSES } from './library.mjs';
import { vnChapterSource, vnEpisodeGet, vnEpisodeSave, vnLint, vnNodeDelete, vnNodeUpsert, vnPack, vnPushDraft, vnSeriesGet, vnSeriesSave } from './vn.mjs';
import { voiceEnqueueLines, voiceProfilesGet } from './voice.mjs';

const WORKER_KINDS = ['blender', 'comfyui', 'worldgen', 'hunyuan3d', 'tts', 'materialcraft', 'effectcraft', 'filmcraft', 'toneforge'];
const Obj = z.record(z.string(), z.unknown());

const app = createSessionGetter(connectApp);

const text = (v) => ({ content: [{ type: 'text', text: typeof v === 'string' ? v : JSON.stringify(v, null, 2) }] });
const run = (fn) => async (args) => {
	try {
		return await fn(args ?? {});
	} catch (e) {
		return { isError: true, content: [{ type: 'text', text: redactMcpSecrets(e?.message ?? e) }] };
	}
};
function withCowriter(fn) {
	const db = openCowriterRO();
	try {
		return fn(db);
	} finally {
		db.close();
	}
}

const server = new McpServer({ name: 'akunarch', version: '2.3.4' });
const tool = (name, description, inputSchema, fn) => server.registerTool(name, { description, inputSchema }, run(fn));

tool('app_status', 'Trạng thái akunarch.exe đã cài: đang chạy?, có cổng điều khiển CDP?, SHA-256 của exe.', {}, async () =>
	text(await appStatus())
);

tool('project_list', 'Danh sách dự án (tóm tắt: id, slug, title, kind, planet, status).', {}, async () =>
	text((await projectList(await app())).map(({ id, slug, title, kind, planet, status }) => ({ id, slug, title, kind, planet, status })))
);
tool('project_get', 'Toàn bộ bản ghi + manifest (project.akun.json) của một dự án.', { slug: z.string() }, async ({ slug }) =>
	text(await projectGet(await app(), slug))
);
tool(
	'project_patch',
	'Sửa manifest dự án bằng patch gộp sâu (trường không nhắc tới giữ nguyên; mảng/null thay thế). Đi qua projects_update nên DB và file luôn khớp.',
	{ slug: z.string(), patch: Obj },
	async ({ slug, patch }) => text(await projectPatch(await app(), slug, patch))
);
tool('project_create', 'Tạo dự án mới (CreateProjectInput của app: slug, title, kind, planet...).', { input: Obj }, async ({ input }) =>
	text(await projectCreate(await app(), input))
);
tool(
	'project_import_file',
	'Nhập tệp ngoài (BYOA) vào dự án: concept/image → concepts, glb/model/clockwork → clockwork, audio/bgm → audio.',
	{ slug: z.string(), asset_kind: z.enum(ASSET_KINDS), source_path: z.string(), set_primary: z.boolean().optional() },
	async ({ slug, asset_kind, source_path, set_primary }) =>
		text(await projectImportFile(await app(), slug, asset_kind, source_path, set_primary ?? false))
);

tool(
	'gpu_enqueue',
	'Xếp job vào GpuJobQueue của app. Với comfy_workflow, đặt target="remote" để xếp cho Làn Colab: việc nằm chờ tới khi được chọn đẩy bằng comfy_cloud_push_selected (hoặc anh tick trong thẻ Trạm Mây).',
	{ slug: z.string().nullable().optional(), worker_kind: z.enum(WORKER_KINDS), payload: Obj },
	async ({ slug, worker_kind, payload }) => text(await gpuEnqueue(await app(), slug ?? null, worker_kind, payload))
);
tool('gpu_jobs', 'Các job GPU gần nhất.', { limit: z.number().int().min(1).max(200).optional() }, async ({ limit }) =>
	text(await gpuJobs(await app(), limit ?? 20))
);
tool(
	'gpu_wait',
	'Chờ job kết thúc. Trả completed/failed/cancelled (kèm output_path, error_log, vram_peak_mb) hoặc timeout — gọi lại để chờ tiếp.',
	{ job_id: z.number().int(), timeout_sec: z.number().int().min(5).max(7200).optional() },
	async ({ job_id, timeout_sec }) => text(await gpuWait(await app(), job_id, timeout_sec ?? 600))
);
tool('gpu_cancel', 'Huỷ job đang ở trạng thái queued hoặc running (thu hồi cả cây tiến trình con).', { job_id: z.number().int() }, async ({ job_id }) =>
	text(await gpuCancel(await app(), job_id))
);
tool(
	'comfy_cloud_config',
	'Xem hoặc cập nhật cấu hình Trạm Mây Colab (hỗ trợ dán 1 chạm connection_input dạng https://...#token, chuyển target local|remote, bật/tắt auto_shutdown, và probe kiểm tra kết nối; luôn ẩn khóa thô).',
	{
		connection_input: z.string().optional(),
		target: z.enum(['local', 'remote']).optional(),
		remote_url: z.string().optional(),
		token: z.string().optional(),
		auto_shutdown: z.boolean().optional(),
		probe: z.boolean().optional()
	},
	async (opts) => text(await comfyCloudConfig(await app(), opts))
);
tool(
	'comfy_cloud_shutdown',
	'Gửi POST /selorson/shutdown để sao lưu Outbox Google Drive và tắt máy ảo Colab ngay lập tức trong 5 giây.',
	{ reason: z.string().optional(), force: z.boolean().optional() },
	async ({ reason, force }) => text(await comfyCloudShutdown(await app(), { reason, force }))
);

tool(
	'comfy_cloud_status',
	'Trạng thái Trạm Mây: tiến độ lượt đang chạy (dò phiên/xin card/chờ anh cho phép Drive/nạp model/chạy/trả máy), số dư CU (refresh=true đọc lại, tối đa 1 lần/60 giây), việc TRELLIS.2 chờ đẩy và kết quả .glb chờ anh duyệt. Không trả token.',
	{ refresh: z.boolean().optional() },
	async ({ refresh }) => text(await comfyCloudStatus(await app(), { refresh: refresh ?? false }))
);
tool(
	'comfy_cloud_push_selected',
	'Đẩy đúng các món đã chọn lên Colab (job_ids việc TRELLIS.2 đang chờ và/hoặc ktx2_paths .glb JPEG cần nén; bản JPEG giữ ở _master/). Chế độ SSH tự bật cầu nối, dùng khóa chung với FilmForge. dry_run=true chỉ trả bảng xác nhận + ước tính CU. Luôn giữ lưu Google Drive (chỉ anh được chọn bỏ trong app). Không có chế độ đẩy tất cả; duyệt kết quả (Gắn/Đúc lại) là việc của anh trong app.',
	{
		job_ids: z.array(z.number().int().positive()).optional(),
		ktx2_paths: z.array(z.string()).optional(),
		dry_run: z.boolean().optional()
	},
	async (opts) => text(await comfyCloudPushSelected(await app(), opts))
);
tool(
	'ui_open_project',
	'Mở tab Dự án và chọn dự án; stage3d=true thì bật sân khấu 3D và chờ lên hình. variant="mechanism" chuyển sang bản cơ khí; seekSec dừng animation ở giây đó (assemble 0–24 s).',
	{ slug: z.string(), stage3d: z.boolean().optional(), variant: z.enum(['real', 'mechanism']).optional(), seekSec: z.number().min(0).optional() },
	async ({ slug, stage3d, variant, seekSec }) =>
		text(await uiOpenProject(await app(), slug, { stage3d: stage3d ?? false, variant, seekSec }))
);
tool(
	'ui_screenshot',
	'Chụp cửa sổ app (hoặc riêng phần tử selector) → PNG trong E:\\Akunarch\\docs\\p0\\screenshots, trả kèm ảnh để xem ngay.',
	{ name: z.string(), selector: z.string().optional(), dir: z.string().optional() },
	async ({ name, selector, dir }) => {
		const r = await uiScreenshot(await app(), name, { selector, dir });
		return {
			content: [
				{ type: 'text', text: `${r.path} (${r.bytes} byte)` },
				{ type: 'image', data: r.buffer.toString('base64'), mimeType: 'image/png' }
			]
		};
	}
);

tool('cowriter_entity', 'Đọc 1 thực thể Co-Writer (chỉ đọc) theo id, subject_key hoặc tên chính xác.', { key: z.union([z.string(), z.number()]) }, async ({ key }) =>
	text(withCowriter((db) => cowriterEntity(db, key)) ?? 'Không tìm thấy.')
);
tool(
	'cowriter_search',
	'Tìm thực thể Co-Writer (chỉ đọc) theo chữ trong tên/tóm tắt; kind: character, place, item, faction, concept, lore.',
	{ query: z.string(), kind: z.string().optional(), limit: z.number().int().min(1).max(200).optional() },
	async ({ query, kind, limit }) => text(withCowriter((db) => cowriterSearch(db, { query, kind, limit })))
);

tool('selorson_audit', 'Kiểm định dự án trước khi đẩy sang Selorson (không gửi gì).', { slug: z.string() }, async ({ slug }) =>
	text(await selorsonAudit(await app(), slug))
);
tool(
	'selorson_push_draft',
	'Đẩy dự án sang Selorson ở trạng thái Nháp (is_active=false). CHỈ gọi sau khi anh đồng ý trong chat cho đúng lần đẩy này.',
	{ slug: z.string() },
	async ({ slug }) => text(await selorsonPushDraft(await app(), slug))
);

// ---- Flycam 3D (Đợt 4 · GĐ2): Claude soạn bản đặt hàng → lõi Python giải → trình anh trong app ----
const FLYCAM_FLOW =
	'Quy trình Flycam: (1) flycam_scene (brief) + flycam_recipes → (2) soạn 3 bản đặt hàng dùng 3 công thức KHÁC nhau, duration_sec đúng số giây anh đặt, chủ thể lấy id/tên trong sổ bối cảnh → (3) flycam_solve → (4) phương án còn vi phạm cứng (hard: xuyên khối, bị che, chủ thể ra khung) thì sửa bản đặt hàng (đổi tham số / chủ thể / công thức) và giải lại ĐÚNG 1 lần; vẫn còn thì trình kèm lời giải thích, không giấu → (5) giải lần cuối với save=true rồi ui_open_flycam để anh xem 3 phương án.';
const SCOPE = z
	.string()
	.regex(/^(world|project:[A-Za-z0-9][A-Za-z0-9_.-]*(:mechanism)?)$/)
	.describe('"world" (thế giới mở) | "project:<slug>" (dự án lẻ) | "project:<slug>:mechanism" (sa bàn cơ khí)');
const ORDER = z.object({
	recipe: z.string().describe('id công thức trong flycam_recipes (orbit, skim_rise, low_giant, hero_reveal, ...)'),
	subject: z.union([z.string(), z.array(z.string()).min(1).max(8)]).describe('id/tên chủ thể trong sổ bối cảnh; long_take cần ≥ 2 theo thứ tự đi qua'),
	duration_sec: z.number().min(2).max(120),
	params: z.record(z.string(), z.number()).optional().describe('tham số công thức; thiếu thì lấy mặc định, ngoài giới hạn bị kẹp (ghi trong notes)'),
	pins: z
		.array(z.object({ u: z.number().min(0).max(1), pos: z.array(z.number()).length(3) }))
		.optional()
		.describe('điểm ghim: u = tiến độ quãng đường 0..1, pos = toạ độ tuyệt đối [X, Y, Z] (Blender, Z lên) GIỮ NGUYÊN khi giải lại; các điểm khác dựng lại theo tham số'),
	title: z.string().optional(),
	intent: z.string().optional()
});

tool(
	'flycam_scene',
	`Sổ bối cảnh Flycam (chủ thể có id, tên, toạ độ tâm, cỡ, hướng mặt chính, bí danh; mặc định độ cao tối thiểu). brief=true (mặc định) = bản rút gọn để soạn bản đặt hàng. ${FLYCAM_FLOW}`,
	{ scope: SCOPE, brief: z.boolean().optional() },
	async ({ scope, brief }) => text(await flycamScene({ scope, brief: brief ?? true }))
);
tool(
	'flycam_recipes',
	`Thư viện 10 công thức quay (id, tên Việt, cảm giác, số giây gợi ý, tham số có min/max/mặc định) + luật quay + khuôn JSON bản đặt hàng. ${FLYCAM_FLOW}`,
	{},
	async () => text(await flycamRecipes())
);
tool(
	'flycam_solve',
	`Giải 1–3 bản đặt hàng (phương án) → mỗi phương án trả gọn: công thức, chủ thể, report (frames, hard/soft_violations, subject_in_frame_pct, occluded_frames, penetrating_frames, max_screen_speed_degps, hold_start_s/hold_end_s, lens_mm_range, min_agl_m, max_speed_mps), violations (rule, hard, msg), waypoints rút gọn (pos, u, pin), order đã chuẩn hoá (params + notes) hoặc error; kèm saved = tệp đã lưu. save=true lưu vào world/flycam/ (thế giới) hoặc projects/<slug>/flycam/ với tên <id>-pa1..3. Điểm ghim (pins) giữ toạ độ tuyệt đối khi giải lại. ${FLYCAM_FLOW}`,
	{
		scope: SCOPE,
		options: z.array(ORDER).min(1).max(3),
		prompt: z.string().optional().describe('câu tả gốc của anh'),
		name: z.string().optional().describe('tên Việt của đường bay'),
		id: z.string().optional().describe('mã tệp khi lưu (mặc định suy từ name)'),
		save: z.boolean().optional(),
		ai: z.object({ cli: z.string().optional(), model: z.string().optional(), effort: z.string().optional() }).optional()
	},
	async (args) => text(await flycamSolve(args))
);
tool('flycam_list', 'Các đường bay đã lưu trong phạm vi (id, tên, số giây, công thức, câu tả, số khung, số vi phạm cứng).', { scope: SCOPE }, async ({ scope }) =>
	text(await flycamList({ scope }))
);
tool(
	'ui_open_flycam',
	'Mở khung Flycam trong app Akunarch đang chạy (cần bản có GĐ3) ở đúng phạm vi, nạp các đường bay đã lưu theo ids (vd 3 phương án <id>-pa1..3) để anh xem. Không tự mở/đóng app: app tắt hoặc thiếu cổng CDP thì báo lỗi ngay.',
	{ scope: SCOPE, ids: z.array(z.string()).optional() },
	async ({ scope, ids }) => {
		const s = await connectAppQuick();
		try {
			return text(await uiOpenFlycam(s, { scope, ids }));
		} finally {
			s.close();
		}
	}
);

// ---- Kho cảnh (Đợt 5–6): luật khóa ở lõi Rust; AI luôn xưng mcp:<tên client>, không đổi được trạng thái ----
const actor = () => actorFrom(server.server.getClientVersion());
const KHO_LUAT =
	'Luật Kho cảnh: mục "khoa" thì AI không sửa/xóa được (báo lỗi nguyên văn, đừng thử lại); AI sửa mục "duyet" thì mục tự về "nhap"; chỉ anh duyệt/khóa trong app.';
tool(
	'scene_list',
	`Liệt kê Kho cảnh (clip, still, manga, voice, bgm, model3d, overlay) kèm trạng thái nhap/duyet/khoa; lọc theo loại, chương, mã nhân vật (okita, unikey, dona, pha, arya, tom, fiora), trạng thái. ${KHO_LUAT}`,
	{
		kind: z.enum(SCENE_KINDS).optional(),
		chapter: z.number().int().min(1).optional(),
		character: z.string().optional(),
		status: z.enum(REVIEW_STATUSES).optional()
	},
	async (filter) => text(await sceneList(await app(), filter))
);
tool(
	'scene_import',
	`Nộp 1 tệp vào Kho cảnh (app chép vào E:/Akunarch/library/<loại>/, mục mới ở trạng thái nhap; trùng nội dung thì trả mục cũ). ${KHO_LUAT}`,
	{
		src_path: z.string(),
		kind: z.enum(SCENE_KINDS),
		title: z.string().optional(),
		chapter: z.number().int().min(1).optional(),
		characters: z.array(z.string()).optional(),
		tags: z.array(z.string()).optional(),
		duration_sec: z.number().min(0).optional(),
		source_app: z.string().optional()
	},
	async ({ src_path, ...input }) => text(await sceneImport(await app(), actor(), src_path, input))
);
tool(
	'scene_update',
	`Sửa tên/chương/nhân vật/thẻ của 1 mục Kho cảnh (không có trường trạng thái). ${KHO_LUAT}`,
	{
		id: z.string(),
		title: z.string().optional(),
		chapter: z.number().int().min(1).optional(),
		characters: z.array(z.string()).optional(),
		tags: z.array(z.string()).optional()
	},
	async ({ id, ...patch }) => text(await sceneUpdate(await app(), actor(), id, patch))
);
tool(
	'scene_import_inbox',
	`Nhập các thư mục trong E:/Akunarch/library/inbox/ (mỗi thư mục 1 tệp media + meta.json, FilmForge nộp clip theo đường này); trả imported + rejected (lý do). ${KHO_LUAT}`,
	{},
	async () => text(await sceneImportInbox(await app(), actor()))
);

// ---- VN v2 (Đợt 5): luật khóa theo từng câu ở lõi Rust; AI xưng mcp:<tên client>, không gửi trạng thái ----
const VN_LUAT =
	'Luật VN: câu "khoa" thì AI không sửa/xóa được (báo lỗi nguyên văn, đừng thử lại); AI sửa câu "duyet" thì câu về "nhap"; câu AI thêm luôn là "nhap"; chỉ anh duyệt/khóa trong app. Chỉ điền text_en khi anh ra lệnh dịch sau khi đã chốt bản Việt, theo E:/Selorson/_translations/en/glossary.md. Chữ Việt theo Rule #36 (không "ạ", không "bát"), không gạch ngang dài.';
const VN_FORMAT =
	'Câu (node) v2: { id, speaker_id (okita|unikey|dona|pha|arya|tom|fiora, rỗng = dẫn cảnh), expression, text_vi, text_en, milestone_id, scene: { kind: clip|stage3d|manga, asset: { scene_id (mã Kho cảnh) }, stage: [{ cast_id, slot: left|center|right, pose, expression, hologram }], transition: none|fade|slide|shake|flash }, next_node_id, choices: [{ id, label_vi, label_en, target_node_id, effects: [{ var, delta }], require: { var, op: gte|lte|eq, value } | null, grant_shard_id }], ending: { kind: true_end|bad_end, title_vi } | null }.';
const SLUG = z.string().describe('mã bộ VN, vd akunalia');
tool('vn_series_get', 'Đọc bộ VN v2: dàn 7 nhân vật (màu, mô hình), mốc canon theo chương, các tuyến và tập. Bộ chưa có thì trả bộ mặc định (chưa lưu).', { slug: SLUG }, async ({ slug }) =>
	text(await vnSeriesGet(await app(), slug))
);
tool(
	'vn_series_save',
	`Lưu cả bộ VN v2 (cast / canon / routes). Đọc bằng vn_series_get, sửa rồi gửi lại nguyên bộ. Mốc canon: { chapter, milestones: [{ id, order, summary_vi, timeline: 1|2 }] }, phải đúng Rule #35. ${VN_LUAT}`,
	{ series: Obj },
	async ({ series }) => text(await vnSeriesSave(await app(), actor(), series))
);
tool('vn_episode_get', `Đọc 1 tập VN v2 (tập v1 cũ tự nâng lên v2 trong bộ nhớ). ${VN_FORMAT}`, { series: SLUG, slug: z.string() }, async ({ series, slug }) =>
	text(await vnEpisodeGet(await app(), series, slug))
);
tool(
	'vn_episode_save',
	`Tạo hoặc lưu nguyên 1 tập VN v2 { slug, chapter, title_vi, title_en, synopsis_vi, entry_node_id, vars: [{ id, label_vi, initial }], nodes }. Tập mới tự vào tuyến chinh. Câu không gửi kèm thì giữ nguyên (bỏ trống nodes để chỉ sửa thông tin tập); xóa câu chỉ bằng vn_node_delete. Sửa từng câu thì dùng vn_node_upsert. ${VN_FORMAT} ${VN_LUAT}`,
	{ series: SLUG, episode: Obj },
	async ({ series, episode }) => text(await vnEpisodeSave(await app(), actor(), series, episode))
);
tool(
	'vn_node_upsert',
	`Thêm hoặc sửa 1 câu trong tập (trùng id thì thay). ${VN_FORMAT} ${VN_LUAT}`,
	{ series: SLUG, slug: z.string(), node: Obj },
	async ({ series, slug, node }) => text(await vnNodeUpsert(await app(), actor(), series, slug, node))
);
tool('vn_node_delete', `Xóa 1 câu khỏi tập. ${VN_LUAT}`, { series: SLUG, slug: z.string(), node_id: z.string() }, async ({ series, slug, node_id }) =>
	text(await vnNodeDelete(await app(), actor(), series, slug, node_id))
);
tool(
	'vn_lint',
	'Kiểm tuyến 1 tập: mốc canon đủ + đúng thứ tự trên mọi đường tới kết thật, trỏ hụt, mục kho mất/chưa duyệt, người nói, biến, giọng thiếu/lỗi thời, Rule #36/#34. Trả [{ code, severity: error|warning, node_id, message_vi }]. Còn error thì không đóng gói được.',
	{ series: SLUG, slug: z.string() },
	async ({ series, slug }) => text(await vnLint(await app(), series, slug))
);
tool(
	'vn_pack',
	'Đóng gói tập VN v2 → projects/<bộ>/dist/vn_episode_<slug>.zip (kịch bản + ảnh webp + giọng/nhạc opus); clip và mô hình 3D (nén meshopt) không vào zip mà liệt kê ở streamed. Bị chặn khi kiểm tuyến còn lỗi. Chạy được vài phút khi có mô hình lớn.',
	{ series: SLUG, slug: z.string() },
	async ({ series, slug }) => text(await vnPack(await app(), series, slug))
);
tool(
	'vn_push_draft',
	'Đóng gói lại tập VN v2 rồi đẩy sang Selorson Beta ở trạng thái Nháp (is_active=false; clip/mô hình streamed gửi kèm, Selorson kiểm sha256). CHỈ gọi sau khi anh đồng ý trong chat cho đúng lần đẩy này. Lên Alpha do anh bấm 🚀 trong Selorson Admin.',
	{ series: SLUG, slug: z.string() },
	async ({ series, slug }) => text(await vnPushDraft(await app(), series, slug))
);
tool(
	'vn_chapter_source',
	'Văn bản chương đã qua cổng canon trong Co-Writer (canon_chapter_commits, bản mới nhất; mở chỉ đọc) để AI soạn nháp câu thoại rồi ghi bằng vn_node_upsert. Bám sát canon, không bỏ hay đảo mốc.',
	{ chapter: z.number().int().min(1) },
	async ({ chapter }) => text(withCowriter((db) => vnChapterSource(db, chapter)))
);

// ---- Phòng giọng (Đợt 5 · GĐ3): AI chỉ xếp hàng bằng giọng anh đã chốt; chạy GPU thật do anh bấm ----
tool(
	'voice_profiles_get',
	'Đọc hồ sơ giọng OmniVoice của bộ VN: [{ id, cast_id, ref_scene_id (giọng mẫu trong Kho cảnh), ref_text, params: { speed, seed, extra }, status: nhap|duyet|khoa }]. Chỉ hồ sơ "khoa" mới lồng được.',
	{ series: SLUG },
	async ({ series }) => text(await voiceProfilesGet(await app(), series))
);
tool(
	'voice_enqueue_lines',
	'Xếp hàng GPU lồng tiếng Việt bằng OmniVoice cho các câu (mỗi câu 1 job tts_omnivoice; theo dõi bằng gpu_wait). Từ chối cả lượt nếu có câu "khoa", câu chưa có chữ/người nói, hoặc người nói chưa có hồ sơ giọng đã khóa; luật còn kiểm lại lúc job chạy. Job xong: giọng vào Kho cảnh (voice, nhap), gắn vào câu, câu "duyet" về "nhap". Chỉ xếp khi anh bảo; không tự chạy hàng loạt.',
	{ series: SLUG, slug: z.string(), node_ids: z.array(z.string()).min(1).max(500) },
	async ({ series, slug, node_ids }) => text(await voiceEnqueueLines(await app(), actor(), series, slug, node_ids))
);

await server.connect(new StdioServerTransport());
