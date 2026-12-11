import { test } from 'node:test';
import assert from 'node:assert/strict';
import { voiceEnqueueLines, voiceProfilesGet } from '../src/voice.mjs';

const LOCKED = 'Mục đang khóa, anh mở khóa trong app mới sửa được.';

function fakeApp(reply = () => ['41']) {
	const calls = [];
	return {
		calls,
		invoke: async (cmd, args) => {
			calls.push([cmd, args]);
			return reply(cmd, args);
		}
	};
}

test('voice_enqueue_lines gửi actor mcp: + danh sách câu; voice_profiles_get không gửi actor', async () => {
	const s = fakeApp();
	assert.deepEqual(await voiceEnqueueLines(s, 'mcp:claude-code', 'akunalia', 'tap-mau', ['n1', 'n2']), ['41']);
	await voiceProfilesGet(s, 'akunalia');
	assert.deepEqual(s.calls, [
		['voice_enqueue_lines', { series: 'akunalia', slug: 'tap-mau', nodeIds: ['n1', 'n2'], actor: 'mcp:claude-code' }],
		['voice_profiles_get', { series: 'akunalia' }]
	]);
});

test('voice_enqueue_lines chặn actor không phải mcp: và danh sách câu rỗng trước khi gọi app', async () => {
	const s = fakeApp();
	await assert.rejects(voiceEnqueueLines(s, 'app', 'akunalia', 'tap-mau', ['n1']), /actor/);
	await assert.rejects(voiceEnqueueLines(s, 'mcp:claude-code', 'akunalia', 'tap-mau', []), /câu/);
	assert.equal(s.calls.length, 0);
});

test('lỗi khóa / hồ sơ chưa chốt từ app trả nguyên văn cho AI', async () => {
	const msg = `Câu n3 đang khóa, anh mở khóa rồi mới lồng lại được. ${LOCKED}`;
	const s = fakeApp(() => {
		throw new Error(msg);
	});
	await assert.rejects(voiceEnqueueLines(s, 'mcp:claude-code', 'akunalia', 'tap-mau', ['n3']), { message: msg });
});
