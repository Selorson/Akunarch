/**
 * Trường quay VN v2 (Đợt 5): logic thuần cho sơ đồ nhánh, thẻ câu và tạo câu/tập mới. Test được bằng node.
 */
import type { ReviewStatus, VnEpisodeV2, VnLintIssueV2, VnNodeV2 } from '../types';

export const COL_W = 118;
export const ROW_H = 64;
export const NODE_W = 92;
export const NODE_H = 40;

export interface GraphPos {
	col: number;
	row: number;
	x: number;
	y: number;
}

export interface GraphEdge {
	from: string;
	to: string;
	choice: boolean;
}

type GraphNode = Pick<VnNodeV2, 'id' | 'next_node_id'> & { choices?: { target_node_id: string }[] };

function targets(n: GraphNode): { to: string; choice: boolean }[] {
	const out = n.next_node_id ? [{ to: n.next_node_id, choice: false }] : [];
	for (const c of n.choices ?? []) if (c.target_node_id) out.push({ to: c.target_node_id, choice: true });
	return out;
}

/** Cột = độ sâu BFS từ câu đầu; câu không tới được dồn vào cột sau cùng. Vòng lặp không làm treo (mỗi câu đặt 1 lần). */
export function layoutGraph(ep: { entry_node_id: string; nodes: GraphNode[] }): {
	pos: Record<string, GraphPos>;
	edges: GraphEdge[];
	width: number;
	height: number;
} {
	const byId = new Map(ep.nodes.map((n) => [n.id, n]));
	const col = new Map<string, number>();
	const queue: string[] = byId.has(ep.entry_node_id) ? [ep.entry_node_id] : [];
	if (queue.length) col.set(ep.entry_node_id, 0);
	while (queue.length) {
		const id = queue.shift()!;
		for (const t of targets(byId.get(id)!)) {
			if (byId.has(t.to) && !col.has(t.to)) {
				col.set(t.to, col.get(id)! + 1);
				queue.push(t.to);
			}
		}
	}
	const orphanCol = col.size ? Math.max(...col.values()) + 1 : 0;
	const rows = new Map<number, number>();
	const pos: Record<string, GraphPos> = {};
	const order = [...col.keys(), ...ep.nodes.map((n) => n.id).filter((id) => !col.has(id))];
	for (const id of order) {
		const c = col.get(id) ?? orphanCol;
		const r = rows.get(c) ?? 0;
		rows.set(c, r + 1);
		pos[id] = { col: c, row: r, x: 60 + c * COL_W, y: 34 + r * ROW_H };
	}
	const edges: GraphEdge[] = [];
	for (const n of ep.nodes) for (const t of targets(n)) if (byId.has(t.to)) edges.push({ from: n.id, to: t.to, choice: t.choice });
	const maxCol = Math.max(0, ...Object.values(pos).map((p) => p.col));
	const maxRow = Math.max(0, ...rows.values());
	return { pos, edges, width: 120 + maxCol * COL_W, height: 20 + maxRow * ROW_H };
}

export type VoiceState = 'ok' | 'stale' | 'none' | 'legacy';

export function issuesByNode(issues: VnLintIssueV2[]): Map<string, VnLintIssueV2[]> {
	const by = new Map<string, VnLintIssueV2[]>();
	for (const i of issues) {
		if (!i.node_id) continue;
		by.set(i.node_id, [...(by.get(i.node_id) ?? []), i]);
	}
	return by;
}

/** Giọng lỗi thời lấy từ kiểm tuyến (lõi Rust tính sha256 chữ), không tự băm lại ở giao diện. */
export function voiceState(
	node: Pick<VnNodeV2, 'id' | 'voice_scene_id' | 'legacy_voice_path'>,
	issues: VnLintIssueV2[]
): VoiceState {
	if (node.voice_scene_id) return issues.some((i) => i.code === 'voice_stale' && i.node_id === node.id) ? 'stale' : 'ok';
	return node.legacy_voice_path ? 'legacy' : 'none';
}

export function statusCounts(nodes: Pick<VnNodeV2, 'status'>[]): Record<'all' | ReviewStatus, number> {
	const out = { all: nodes.length, nhap: 0, duyet: 0, khoa: 0 };
	for (const n of nodes) out[n.status]++;
	return out;
}

/** Câu trống mới, mã `n<số>` lớn hơn mọi mã số đang có. */
export function blankNode(nodes: Pick<VnNodeV2, 'id'>[]): VnNodeV2 {
	const max = Math.max(0, ...nodes.map((n) => Number(/^n0*(\d+)$/.exec(n.id)?.[1] ?? 0)));
	return {
		id: `n${max + 1}`,
		status: 'nhap',
		speaker_id: '',
		expression: 'calm',
		text_vi: '',
		text_en: '',
		milestone_id: null,
		scene: { kind: 'stage3d', asset: { scene_id: null, legacy_path: null }, stage: [], transition: 'none' },
		voice_scene_id: null,
		voice_text_hash: null,
		legacy_voice_path: null,
		next_node_id: null,
		choices: [],
		hotspots: [],
		unlock_tip_ids: [],
		unlock_shard_id: null,
		ending: null
	};
}

export function blankEpisode(series: string, slug: string, chapter: number): VnEpisodeV2 {
	const first = blankNode([]);
	return {
		schema_version: '2',
		slug,
		series_slug: series,
		route_id: 'chinh',
		chapter,
		title_vi: `Chương ${chapter}`,
		title_en: `Chapter ${chapter}`,
		synopsis_vi: '',
		synopsis_en: '',
		entry_node_id: first.id,
		vars: [],
		bgm_scene_id: null,
		nodes: [first],
		tips: [],
		memory_shards: []
	};
}
