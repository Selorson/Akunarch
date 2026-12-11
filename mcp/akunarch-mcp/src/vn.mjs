// VN v2 (Đợt 5) — đi qua lệnh IPC vn2_* của app. Luật khóa theo từng câu nằm ở lõi Rust (vn_v2.rs);
// ở đây chỉ bảo đảm lệnh ghi luôn xưng là AI (actor mcp:<tên>) và AI không gửi trạng thái duyệt.
import { requireMcpActor } from './library.mjs';

// Nén meshopt mô hình + webp/opus trong lúc đóng gói có thể mất vài phút.
const PACK_TIMEOUT_MS = 600000;

const stripStatus = ({ status: _ignored, ...rest } = {}) => rest;

export function vnSeriesGet(s, slug) {
	return s.invoke('vn2_series_get', { slug });
}

export async function vnSeriesSave(s, actor, series) {
	return s.invoke('vn2_series_save', { series, actor: requireMcpActor(actor) });
}

export function vnEpisodeGet(s, series, slug) {
	return s.invoke('vn2_episode_get', { series, slug });
}

export async function vnEpisodeSave(s, actor, series, episode) {
	const a = requireMcpActor(actor);
	// Không có `nodes` thì để trống hẳn: lõi Rust giữ nguyên các câu AI không gửi.
	const clean = Array.isArray(episode?.nodes) ? { ...episode, nodes: episode.nodes.map(stripStatus) } : { ...episode };
	return s.invoke('vn2_episode_save', { series, episode: clean, actor: a });
}

export async function vnNodeUpsert(s, actor, series, slug, node) {
	return s.invoke('vn2_node_upsert', { series, slug, node: stripStatus(node), actor: requireMcpActor(actor) });
}

export async function vnNodeDelete(s, actor, series, slug, nodeId) {
	return s.invoke('vn2_node_delete', { series, slug, nodeId, actor: requireMcpActor(actor) });
}

export function vnLint(s, series, slug) {
	return s.invoke('vn2_lint', { series, slug });
}

export function vnPack(s, series, slug) {
	return s.invoke('vn2_pack', { series, slug }, PACK_TIMEOUT_MS);
}

/** Đóng gói lại rồi đẩy sang Selorson Beta luôn Nháp; địa chỉ + token theo cấu hình đã lưu trong app, bỏ qua mọi tham số khác. */
export function vnPushDraft(s, series, slug, _ignored) {
	return s.invoke('vn2_push_draft', { series, slug }, PACK_TIMEOUT_MS);
}

/** Bản canon mới nhất của chương trong Co-Writer (db phải mở bằng openCowriterRO — chỉ đọc). */
export function vnChapterSource(db, chapter) {
	const row = db
		.prepare(
			'SELECT id AS commit_id, chapter_no AS chapter, title, text, word_count, digest, created_at FROM canon_chapter_commits WHERE chapter_no = ? ORDER BY id DESC LIMIT 1'
		)
		.get(Number(chapter));
	if (!row) throw new Error(`Chương ${chapter} chưa có bản canon trong Co-Writer (canon_chapter_commits).`);
	return { ...row };
}
