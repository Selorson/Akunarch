/**
 * Kho cảnh (Đợt 5–6): lọc mục theo loại / chương / nhân vật / trạng thái / chữ, nhãn trạng thái, nút được phép.
 */
import assert from 'node:assert/strict';
import test from 'node:test';
import { filterScenes, statusBadge, sceneActions, KIND_LABELS } from '../src/lib/sceneLibrary.ts';

const item = (id, over = {}) => ({
	id,
	kind: 'clip',
	file_path: `E:/Akunarch/library/clip/${id}.mp4`,
	title: id,
	chapter: null,
	characters: [],
	tags: [],
	duration_sec: null,
	source_app: 'akunarch',
	status: 'nhap',
	byte_size: 10,
	sha256: '',
	created_at: '2026-12-11T00:00:00Z',
	updated_at: '2026-12-11T00:00:00Z',
	...over
});

const items = [
	item('a', { kind: 'clip', chapter: 5, characters: ['pha'], status: 'duyet', title: 'Bay qua tháp chuông' }),
	item('b', { kind: 'still', chapter: 6, characters: ['fiora', 'tom'], status: 'khoa' }),
	item('c', { kind: 'voice', chapter: 5, characters: ['pha'], tags: ['đông chí'] })
];
const ids = (f) => filterScenes(items, f).map((i) => i.id);

test('filterScenes: không lọc thì giữ nguyên thứ tự', () => {
	assert.deepEqual(ids({}), ['a', 'b', 'c']);
});

test('filterScenes theo loại, chương, nhân vật, trạng thái', () => {
	assert.deepEqual(ids({ kind: 'still' }), ['b']);
	assert.deepEqual(ids({ chapter: 5 }), ['a', 'c']);
	assert.deepEqual(ids({ character: 'pha' }), ['a', 'c']);
	assert.deepEqual(ids({ status: 'khoa' }), ['b']);
	assert.deepEqual(ids({ chapter: 5, kind: 'voice', character: 'pha', status: 'nhap' }), ['c']);
});

test('filterScenes theo chữ: tìm trong tên + thẻ, không phân biệt hoa thường', () => {
	assert.deepEqual(ids({ text: 'THÁP' }), ['a']);
	assert.deepEqual(ids({ text: 'đông' }), ['c']);
	assert.deepEqual(ids({ text: '   ' }), ['a', 'b', 'c']);
});

test('statusBadge đúng chữ theo thiết kế', () => {
	assert.equal(statusBadge('nhap').label, 'Nháp');
	assert.equal(statusBadge('duyet').label, 'Đã duyệt');
	assert.equal(statusBadge('khoa').label, 'Đã khóa 🔒');
});

test('sceneActions: mục khóa chỉ còn Mở khóa, không có Xóa', () => {
	assert.deepEqual(sceneActions('nhap'), ['duyet', 'khoa', 'xoa']);
	assert.deepEqual(sceneActions('duyet'), ['nhap', 'khoa', 'xoa']);
	assert.deepEqual(sceneActions('khoa'), ['mo_khoa']);
});

test('KIND_LABELS đủ 7 loại kho', () => {
	assert.deepEqual(Object.keys(KIND_LABELS).sort(), ['bgm', 'clip', 'manga', 'model3d', 'overlay', 'still', 'voice']);
});
