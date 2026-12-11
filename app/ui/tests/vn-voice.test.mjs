/**
 * Phòng giọng (Task 3.2): chọn hồ sơ cho người nói giống lõi Rust (voice_room.rs) và lọc câu cho nút "Lồng cả tập".
 */
import assert from 'node:assert/strict';
import test from 'node:test';
import { blankProfile, keepDraftAfterVoice, lineVoiceBlock, speakerProfile, voiceableLines } from '../src/lib/vn/voice.ts';

const cast = [
	{ id: 'pha', voice_profile_id: null },
	{ id: 'fiora', voice_profile_id: 'vp_fiora_tre' },
	{ id: 'tom', voice_profile_id: null }
];
const profiles = [
	{ id: 'vp_pha_nhap', cast_id: 'pha', status: 'nhap' },
	{ id: 'vp_pha', cast_id: 'pha', status: 'khoa' },
	{ id: 'vp_fiora', cast_id: 'fiora', status: 'khoa' },
	{ id: 'vp_fiora_tre', cast_id: 'fiora', status: 'duyet' }
];

test('speakerProfile: hồ sơ anh gán trong dàn nhân vật thắng, không thì hồ sơ đã khóa', () => {
	assert.equal(speakerProfile(cast, profiles, 'pha')?.id, 'vp_pha');
	assert.equal(speakerProfile(cast, profiles, 'fiora')?.id, 'vp_fiora_tre');
	assert.equal(speakerProfile(cast, profiles, 'tom'), null);
	assert.equal(speakerProfile(cast, [profiles[0]], 'pha')?.id, 'vp_pha_nhap');
});

const line = (id, speaker_id, text_vi, status = 'nhap', voice_scene_id = null) => ({
	id,
	speaker_id,
	text_vi,
	status,
	voice_scene_id,
	legacy_voice_path: null
});

test('lineVoiceBlock nêu lý do không lồng được, null khi lồng được', () => {
	assert.equal(lineVoiceBlock(line('a', 'pha', 'Chào.'), cast, profiles), null);
	assert.match(lineVoiceBlock(line('a', 'pha', 'Chào.', 'khoa'), cast, profiles), /khóa/);
	assert.match(lineVoiceBlock(line('a', '', 'Gió thổi.'), cast, profiles), /người nói/);
	assert.match(lineVoiceBlock(line('a', 'pha', '  '), cast, profiles), /chữ/);
	assert.match(lineVoiceBlock(line('a', 'tom', 'Ừ.'), cast, profiles), /hồ sơ/);
	assert.match(lineVoiceBlock(line('a', 'fiora', 'Ừ.'), cast, profiles), /chưa chốt/);
});

test('voiceableLines: chỉ câu chưa có giọng hoặc giọng lỗi thời, kèm danh sách câu bỏ qua', () => {
	const ep = {
		nodes: [
			line('n1', 'pha', 'Chào.'),
			line('n2', 'pha', 'Đã lồng.', 'nhap', 'sc_ok'),
			line('n3', 'pha', 'Sửa chữ rồi.', 'nhap', 'sc_cu'),
			line('n4', 'tom', 'Ừ.'),
			line('n5', '', 'Gió thổi.'),
			line('n6', 'pha', '')
		]
	};
	const issues = [{ code: 'voice_stale', severity: 'warning', node_id: 'n3', message_vi: '' }];
	const r = voiceableLines(ep, cast, profiles, issues);
	assert.deepEqual(r.ids, ['n1', 'n3']);
	assert.deepEqual(
		r.skipped.map((s) => s.id),
		['n4', 'n5']
	);
});

test('blankProfile: mã theo nhân vật, thông số mặc định, nháp', () => {
	const p = blankProfile('pha');
	assert.equal(p.id, 'vp_pha');
	assert.equal(p.status, 'nhap');
	assert.deepEqual(p.params, { speed: 1, seed: 0, extra: {} });
});

test('keepDraftAfterVoice: giữ chữ anh đang sửa dở nhưng lấy giọng + trạng thái mới từ đĩa', () => {
	const draft = { ...line('n2', 'pha', 'Chữ đang sửa dở.', 'duyet'), expression: 'cuoi', voice_text_hash: null };
	const disk = { ...line('n2', 'pha', 'Chữ cũ.', 'nhap', 'sc_moi'), expression: 'calm', voice_text_hash: 'abc' };
	const out = keepDraftAfterVoice(draft, disk);
	assert.equal(out.text_vi, 'Chữ đang sửa dở.');
	assert.equal(out.expression, 'cuoi');
	assert.equal(out.voice_scene_id, 'sc_moi');
	assert.equal(out.voice_text_hash, 'abc');
	assert.equal(out.status, 'nhap');
	assert.equal(keepDraftAfterVoice(draft, undefined), draft);
});
