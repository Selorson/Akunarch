// Kho cảnh (Đợt 5–6) — đi qua lệnh IPC scene_library_* của app. Luật khóa nằm ở lõi Rust;
// ở đây chỉ bảo đảm mọi lệnh ghi đều xưng là AI (actor mcp:<tên>) và AI không gửi được trạng thái.

export const SCENE_KINDS = ['clip', 'still', 'manga', 'voice', 'bgm', 'model3d', 'overlay'];
export const REVIEW_STATUSES = ['nhap', 'duyet', 'khoa'];

/** Tên người gọi ghi vào nhật ký sửa: `mcp:<tên client MCP>` (chữ thường), thiếu tên → `mcp:khac`. */
export function actorFrom(clientInfo) {
	const name = String(clientInfo?.name ?? '')
		.trim()
		.toLowerCase()
		.replace(/[^a-z0-9._-]+/g, '-')
		.replace(/^-+|-+$/g, '');
	return `mcp:${name || 'khac'}`;
}

export function requireMcpActor(actor) {
	if (typeof actor !== 'string' || !actor.startsWith('mcp:')) {
		throw new Error(`actor phải dạng mcp:<tên>, nhận '${actor}'.`);
	}
	return actor;
}

export function sceneList(s, filter = {}) {
	return s.invoke('scene_library_list', { filter });
}

export async function sceneImport(s, actor, srcPath, input) {
	return s.invoke('scene_library_import', { srcPath, input, actor: requireMcpActor(actor) });
}

export async function sceneUpdate(s, actor, id, patch = {}) {
	const { status: _ignored, ...clean } = patch;
	return s.invoke('scene_library_update', { id, patch: clean, actor: requireMcpActor(actor) });
}

export async function sceneImportInbox(s, actor) {
	return s.invoke('scene_library_import_inbox', { actor: requireMcpActor(actor) });
}
