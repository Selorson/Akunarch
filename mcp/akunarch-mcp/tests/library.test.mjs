import { test } from 'node:test';
import assert from 'node:assert/strict';
import { actorFrom, sceneList, sceneImport, sceneUpdate, sceneImportInbox, SCENE_KINDS } from '../src/library.mjs';

const LOCKED = 'Mục đang khóa, anh mở khóa trong app mới sửa được.';

function fakeApp(reply = () => ({ ok: true })) {
	const calls = [];
	return {
		calls,
		invoke: async (cmd, args) => {
			calls.push([cmd, args]);
			return reply(cmd, args);
		}
	};
}

test('actorFrom: luôn ra mcp:<tên client chữ thường>, thiếu tên thì mcp:khac, không bao giờ là app', () => {
	assert.equal(actorFrom({ name: 'Claude-Code', version: '2' }), 'mcp:claude-code');
	assert.equal(actorFrom({ name: 'Antigravity IDE' }), 'mcp:antigravity-ide');
	assert.equal(actorFrom(undefined), 'mcp:khac');
	assert.equal(actorFrom({ name: '  ' }), 'mcp:khac');
	assert.equal(actorFrom({ name: 'app' }), 'mcp:app', 'client tự xưng "app" vẫn là AI');
});

test('mọi tool ghi gửi actor bắt đầu bằng mcp:', async () => {
	const s = fakeApp();
	const actor = actorFrom({ name: 'claude-code' });
	await sceneImport(s, actor, 'E:/x/a.mp4', { kind: 'clip', title: 'A' });
	await sceneUpdate(s, actor, 'sc_1', { title: 'B' });
	await sceneImportInbox(s, actor);
	assert.deepEqual(
		s.calls.map(([c]) => c),
		['scene_library_import', 'scene_library_update', 'scene_library_import_inbox']
	);
	for (const [, args] of s.calls) assert.match(args.actor, /^mcp:/);
	assert.deepEqual(s.calls[0][1], { srcPath: 'E:/x/a.mp4', input: { kind: 'clip', title: 'A' }, actor: 'mcp:claude-code' });
});

test('actor rỗng hoặc "app" bị chặn trước khi gọi app', async () => {
	const s = fakeApp();
	await assert.rejects(sceneUpdate(s, 'app', 'sc_1', { title: 'x' }), /actor/);
	await assert.rejects(sceneImportInbox(s, ''), /actor/);
	assert.equal(s.calls.length, 0);
});

test('scene_update bỏ trường status nếu AI gửi kèm', async () => {
	const s = fakeApp();
	await sceneUpdate(s, 'mcp:claude', 'sc_1', { title: 'B', status: 'khoa', tags: ['t'] });
	assert.deepEqual(s.calls[0][1].patch, { title: 'B', tags: ['t'] });
});

test('lỗi khóa từ app trả nguyên văn cho AI', async () => {
	const s = {
		invoke: async () => {
			throw new Error(LOCKED);
		}
	};
	await assert.rejects(sceneUpdate(s, 'mcp:claude', 'sc_1', { title: 'x' }), (e) => e.message === LOCKED);
});

test('scene_list chỉ đọc: không gửi actor, gửi đúng bộ lọc', async () => {
	const s = fakeApp(() => []);
	await sceneList(s, { kind: 'voice', chapter: 5 });
	assert.deepEqual(s.calls[0], ['scene_library_list', { filter: { kind: 'voice', chapter: 5 } }]);
	assert.deepEqual(SCENE_KINDS, ['clip', 'still', 'manga', 'voice', 'bgm', 'model3d', 'overlay']);
});
