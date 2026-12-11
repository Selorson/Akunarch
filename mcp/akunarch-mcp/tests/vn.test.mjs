import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { openCowriterRO } from '../src/cowriter.mjs';
import {
	vnChapterSource,
	vnEpisodeGet,
	vnEpisodeSave,
	vnLint,
	vnNodeDelete,
	vnNodeUpsert,
	vnPack,
	vnPushDraft,
	vnSeriesGet,
	vnSeriesSave
} from '../src/vn.mjs';

const LOCKED = 'Mục đang khóa, anh mở khóa trong app mới sửa được.';

function fakeApp(reply = () => ({ ok: true })) {
	const calls = [];
	return {
		calls,
		invoke: async (cmd, args, timeout) => {
			calls.push([cmd, args, timeout]);
			return reply(cmd, args);
		}
	};
}

test('mọi tool ghi gửi actor mcp:, tool đọc không gửi', async () => {
	const s = fakeApp();
	const a = 'mcp:claude-code';
	await vnSeriesSave(s, a, { slug: 'akunalia', cast: [] });
	await vnEpisodeSave(s, a, 'akunalia', { slug: 'ch06', nodes: [] });
	await vnNodeUpsert(s, a, 'akunalia', 'ch06', { id: 'n1', text_vi: 'Chào.' });
	await vnNodeDelete(s, a, 'akunalia', 'ch06', 'n1');
	await vnSeriesGet(s, 'akunalia');
	await vnEpisodeGet(s, 'akunalia', 'ch06');
	await vnLint(s, 'akunalia', 'ch06');
	assert.deepEqual(
		s.calls.map(([c]) => c),
		['vn2_series_save', 'vn2_episode_save', 'vn2_node_upsert', 'vn2_node_delete', 'vn2_series_get', 'vn2_episode_get', 'vn2_lint']
	);
	for (const [, args] of s.calls.slice(0, 4)) assert.equal(args.actor, a);
	for (const [, args] of s.calls.slice(4)) assert.equal(args.actor, undefined);
	assert.deepEqual(s.calls[3][1], { series: 'akunalia', slug: 'ch06', nodeId: 'n1', actor: a });
});

test('actor "app" hoặc rỗng bị chặn trước khi gọi app', async () => {
	const s = fakeApp();
	await assert.rejects(vnNodeUpsert(s, 'app', 'akunalia', 'ch06', { id: 'n1' }), /actor/);
	await assert.rejects(vnNodeDelete(s, '', 'akunalia', 'ch06', 'n1'), /actor/);
	await assert.rejects(vnEpisodeSave(s, undefined, 'akunalia', { slug: 'x' }), /actor/);
	assert.equal(s.calls.length, 0);
});

test('vn_node_upsert / vn_episode_save bỏ trường status AI gửi kèm', async () => {
	const s = fakeApp();
	await vnNodeUpsert(s, 'mcp:claude', 'akunalia', 'ch06', { id: 'n1', status: 'khoa', text_vi: 'x' });
	assert.deepEqual(s.calls[0][1].node, { id: 'n1', text_vi: 'x' });
	await vnEpisodeSave(s, 'mcp:claude', 'akunalia', { slug: 'ch06', nodes: [{ id: 'n1', status: 'duyet' }, { id: 'n2' }] });
	assert.deepEqual(s.calls[1][1].episode.nodes, [{ id: 'n1' }, { id: 'n2' }]);
	await vnEpisodeSave(s, 'mcp:claude', 'akunalia', { slug: 'ch06', title_vi: 'Tên mới' });
	assert.equal('nodes' in s.calls[2][1].episode, false, 'không tự thêm nodes: [] (lõi giữ nguyên câu cũ)');
});

test('lỗi khóa từ app trả nguyên văn cho AI', async () => {
	const s = {
		invoke: async () => {
			throw new Error(LOCKED);
		}
	};
	await assert.rejects(vnNodeUpsert(s, 'mcp:claude', 'akunalia', 'ch06', { id: 'n1' }), (e) => e.message === LOCKED);
	await assert.rejects(vnNodeDelete(s, 'mcp:claude', 'akunalia', 'ch06', 'n1'), (e) => e.message === LOCKED);
});

test('vn_pack chờ lâu (nén mô hình) và không gửi actor', async () => {
	const s = fakeApp();
	await vnPack(s, 'akunalia', 'ch06');
	assert.equal(s.calls[0][0], 'vn2_pack');
	assert.deepEqual(s.calls[0][1], { series: 'akunalia', slug: 'ch06' });
	assert.ok(s.calls[0][2] >= 300000);
});

let dir, path;
before(() => {
	dir = mkdtempSync(join(tmpdir(), 'cwvn-'));
	path = join(dir, 'co_writer.db');
	const w = new DatabaseSync(path);
	w.exec(`CREATE TABLE canon_chapter_commits (id INTEGER PRIMARY KEY, chapter_no INTEGER NOT NULL, title TEXT, text TEXT NOT NULL,
		word_count INTEGER NOT NULL DEFAULT 0, digest TEXT, created_at TEXT NOT NULL);
		INSERT INTO canon_chapter_commits VALUES (1, 6, 'Chương 6 cũ', 'bản cũ', 2, NULL, '2026-12-01');
		INSERT INTO canon_chapter_commits VALUES (2, 6, 'Chương 6: Đông Chí', 'Gió lạnh lùa qua sân tháp.', 6, 'tóm', '2026-12-05');
		INSERT INTO canon_chapter_commits VALUES (3, 5, 'Chương 5', 'khác', 1, NULL, '2026-12-02');`);
	w.close();
});
after(() => rmSync(dir, { recursive: true, force: true }));

test('vn_chapter_source: bản canon mới nhất của chương, DB mở chỉ-đọc', () => {
	const db = openCowriterRO(path);
	try {
		const ch = vnChapterSource(db, 6);
		assert.equal(ch.chapter, 6);
		assert.equal(ch.title, 'Chương 6: Đông Chí');
		assert.equal(ch.text, 'Gió lạnh lùa qua sân tháp.');
		assert.equal(ch.commit_id, 2);
		assert.throws(() => db.exec("INSERT INTO canon_chapter_commits VALUES (9, 6, 't', 'x', 0, NULL, 'now')"), /readonly|read-only|query_only|attempt to write/i);
		assert.throws(() => vnChapterSource(db, 9), /Chương 9 chưa có bản canon/);
	} finally {
		db.close();
	}
});

test('vn_push_draft gọi vn2_push_draft (đóng gói + đẩy Nháp), không có tham số trạng thái hay địa chỉ', async () => {
	const s = fakeApp();
	await vnPushDraft(s, 'akunalia', 'ch06', { is_active: true, baseUrl: 'https://alpha.example' });
	assert.equal(s.calls.length, 1);
	const [cmd, args, timeout] = s.calls[0];
	assert.equal(cmd, 'vn2_push_draft');
	assert.deepEqual(args, { series: 'akunalia', slug: 'ch06' });
	assert.ok(timeout >= 600000, 'đóng gói mô hình lớn có thể mất vài phút');
});
