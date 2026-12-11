/**
 * Lõi chơi VN v2 (Đợt 5): logic thuần, không phụ thuộc Svelte/Tauri. Tệp này chép y nguyên sang Selorson
 * (Task 4.2) để Trường quay và trình chơi chạy giống nhau; đổi ở đây thì chép lại bên kia + chạy test fixture.
 */

export type VnOp = 'gte' | 'lte' | 'eq';

export interface VnPlayChoice {
	id: string;
	label_vi: string;
	label_en?: string;
	target_node_id: string;
	effects?: { var: string; delta: number }[];
	require?: { var: string; op: VnOp; value: number } | null;
	grant_shard_id?: string | null;
}

export interface VnPlayEnding {
	kind: 'true_end' | 'bad_end';
	title_vi: string;
}

export interface VnPlayNode {
	id: string;
	milestone_id?: string | null;
	next_node_id?: string | null;
	choices?: VnPlayChoice[];
	unlock_tip_ids?: string[];
	unlock_shard_id?: string | null;
	ending?: VnPlayEnding | null;
}

export interface VnPlayEpisode {
	entry_node_id: string;
	vars?: { id: string; initial: number }[];
	nodes: VnPlayNode[];
}

export interface VnPlayState {
	nodeId: string;
	vars: Record<string, number>;
	seen: string[];
	shards: string[];
	tips: string[];
	history: string[];
}

function nodeOf(ep: VnPlayEpisode, id: string): VnPlayNode | undefined {
	return ep.nodes.find((n) => n.id === id);
}

function addUnique(list: string[], items: (string | null | undefined)[]): string[] {
	const out = [...list];
	for (const it of items) if (it && !out.includes(it)) out.push(it);
	return out;
}

function enter(ep: VnPlayEpisode, st: VnPlayState, nodeId: string): VnPlayState {
	const n = nodeOf(ep, nodeId);
	if (!n) throw new Error(`Không có câu '${nodeId}' trong tập.`);
	return {
		...st,
		nodeId,
		seen: addUnique(st.seen, [nodeId]),
		history: [...st.history, nodeId],
		tips: addUnique(st.tips, n.unlock_tip_ids ?? []),
		shards: addUnique(st.shards, [n.unlock_shard_id])
	};
}

function initialVars(ep: VnPlayEpisode): Record<string, number> {
	return Object.fromEntries((ep.vars ?? []).map((v) => [v.id, v.initial]));
}

export function createState(ep: VnPlayEpisode): VnPlayState {
	const empty: VnPlayState = { nodeId: '', vars: initialVars(ep), seen: [], shards: [], tips: [], history: [] };
	return enter(ep, empty, ep.entry_node_id);
}

export function isEnding(ep: VnPlayEpisode, st: VnPlayState): VnPlayEnding | null {
	return nodeOf(ep, st.nodeId)?.ending ?? null;
}

/** Sang câu kế; câu có lựa chọn, câu kết hoặc không có câu kế thì trả nguyên state. */
export function advance(ep: VnPlayEpisode, st: VnPlayState): VnPlayState {
	const n = nodeOf(ep, st.nodeId);
	if (!n || n.ending || (n.choices?.length ?? 0) > 0 || !n.next_node_id || !nodeOf(ep, n.next_node_id)) return st;
	return enter(ep, st, n.next_node_id);
}

function passes(req: VnPlayChoice['require'], vars: Record<string, number>): boolean {
	if (!req) return true;
	const v = vars[req.var] ?? 0;
	if (req.op === 'gte') return v >= req.value;
	if (req.op === 'lte') return v <= req.value;
	return v === req.value;
}

export function availableChoices(ep: VnPlayEpisode, st: VnPlayState): VnPlayChoice[] {
	return (nodeOf(ep, st.nodeId)?.choices ?? []).filter((c) => passes(c.require, st.vars));
}

export function choose(ep: VnPlayEpisode, st: VnPlayState, choiceId: string): VnPlayState {
	const c = availableChoices(ep, st).find((x) => x.id === choiceId);
	if (!c) throw new Error(`Lựa chọn '${choiceId}' không chọn được ở câu này.`);
	const vars = { ...st.vars };
	for (const e of c.effects ?? []) vars[e.var] = (vars[e.var] ?? 0) + e.delta;
	return enter(ep, { ...st, vars, shards: addUnique(st.shards, [c.grant_shard_id]) }, c.target_node_id);
}

/**
 * Nạp ô lưu: tập đã đổi mà câu đang đứng bị xóa thì lùi về câu có mốc canon gần nhất đã đi qua
 * (còn trong tập), không có thì về đầu tập. Biến mới thêm vào tập lấy giá trị đầu.
 */
export function resume(ep: VnPlayEpisode, saved: VnPlayState): { state: VnPlayState; notice?: string } {
	const vars = { ...initialVars(ep), ...saved.vars };
	const state = { ...saved, vars };
	if (nodeOf(ep, saved.nodeId)) return { state };
	const back = [...saved.history].reverse().find((id) => nodeOf(ep, id)?.milestone_id);
	if (back) {
		return { state: { ...state, nodeId: back }, notice: 'Tập đã được sửa, câu đang đọc không còn. Tiếp tục từ mốc gần nhất.' };
	}
	return {
		state: { ...state, nodeId: ep.entry_node_id, history: [...state.history, ep.entry_node_id] },
		notice: 'Tập đã được sửa, câu đang đọc không còn. Chơi lại từ đầu tập.'
	};
}
