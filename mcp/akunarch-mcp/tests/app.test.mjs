import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import {
	buildLaunchEnv,
	buildInvokeExpression,
	connectApp,
	createSessionGetter,
	busyJobsFromDb,
	AppNotDebuggableError
} from '../src/app.mjs';

test('buildLaunchEnv chỉ thêm cổng CDP, gỡ biến dữ liệu tạm', () => {
	const env = buildLaunchEnv({ AKUNARCH_DATA_DIR: 'C:\\Temp\\x', AKUNARCH_PROJECTS_DIR: 'y', WEBVIEW2_USER_DATA_FOLDER: 'z', PATH: 'p' });
	assert.equal(env.AKUNARCH_DATA_DIR, undefined);
	assert.equal(env.AKUNARCH_PROJECTS_DIR, undefined);
	assert.equal(env.WEBVIEW2_USER_DATA_FOLDER, undefined);
	assert.match(env.WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS, /--remote-debugging-port=9241/);
	assert.match(env.WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS, /--ignore-gpu-blocklist --enable-webgl --enable-gpu-rasterization/);
	assert.doesNotMatch(env.WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS, /remote-allow-origins/);
	assert.equal(env.PATH, 'p');
});

test('buildInvokeExpression giữ nguyên chuỗi có dấu và khoảng trắng', async () => {
	const args = { sourcePath: 'F:\\FL studio\\toneforge\\Tháp đồng hồ "x".wav' };
	const expr = buildInvokeExpression('projects_import_external_file', args);
	let seen;
	globalThis.window = { __TAURI__: { core: { invoke: async (c, a) => { seen = [c, a]; return 1; } } } };
	await eval(expr);
	delete globalThis.window;
	assert.deepEqual(seen, ['projects_import_external_file', args]);
});

test('app anh mở không có CDP → (được anh cho phép 2026-11-13) đóng app rồi mở lại kèm cổng', async () => {
	const closed = [];
	let probes = 0;
	await assert.rejects(
		connectApp({
			probe: async () => (probes++ === 0 ? { running: true, cdp: false, pids: [42] } : { running: false, cdp: false, pids: [] }),
			closeApp: async (pids) => closed.push(...pids),
			busyJobs: () => [],
			launch: () => {},
			port: 1, // cổng không ai nghe — để test không vớ phải app thật đang mở kèm cổng 9241
			timeoutMs: 50
		}),
		/Không thấy cổng điều khiển CDP/ // không có app thật → hết hạn chờ cổng, nhưng đã đóng đúng PID
	);
	assert.deepEqual(closed, [42]);
});

test('app không có CDP nhưng hàng đợi đang có job chạy/chờ → KHÔNG tắt app (tắt là giết job, vd KTX2 2026-11-14)', async () => {
	const closed = [];
	await assert.rejects(
		connectApp({
			probe: async () => ({ running: true, cdp: false, pids: [42] }),
			closeApp: async (pids) => closed.push(...pids),
			busyJobs: () => [{ id: 62, status: 'running', mode: 'optimize_glb_runtime' }],
			launch: () => {},
			port: 1,
			timeoutMs: 50
		}),
		/job GPU #62/
	);
	assert.deepEqual(closed, []);
});

test('allowClose=false → giữ hành vi cũ: báo lỗi, không đóng app', async () => {
	const closed = [];
	await assert.rejects(
		connectApp({ probe: async () => ({ running: true, cdp: false, pids: [42] }), closeApp: async (p) => closed.push(...p), allowClose: false }),
		(e) => e instanceof AppNotDebuggableError
	);
	assert.deepEqual(closed, []);
});

test('BUG-08: createSessionGetter gộp các lời gọi song song thành duy nhất 1 lần connectApp (single-flight)', async () => {
	let connects = 0;
	let fakeOpen = true;
	const getApp = createSessionGetter(async () => {
		connects += 1;
		await new Promise((r) => setTimeout(r, 40));
		return { id: connects, get open() { return fakeOpen; } };
	});
	const batch = await Promise.all([getApp(), getApp(), getApp(), getApp(), getApp()]);
	assert.equal(connects, 1, '5 tool gọi cùng lúc chỉ được khởi chạy connectApp đúng 1 lần');
	assert.ok(batch.every((s) => s.id === 1));

	// Khi phiên cũ đóng, lần gọi tiếp theo kết nối lại sạch sẽ
	fakeOpen = false;
	fakeOpen = true;
	const closedGetter = createSessionGetter(async () => {
		connects += 1;
		return { id: connects, open: false };
	});
	await closedGetter();
	await closedGetter();
	assert.equal(connects, 3);
});

test('BUG-07: busyJobsFromDb trả mảng rỗng khi chưa có file DB và đọc chỉ-đọc an toàn trên DB tạm', () => {
	const dir = mkdtempSync(join(tmpdir(), 'akun-mcp-db-'));
	try {
		assert.deepEqual(busyJobsFromDb(join(dir, 'missing.db')), []);
		const dbPath = join(dir, 'akunarch.db');
		const w = new DatabaseSync(dbPath);
		w.exec(`CREATE TABLE gpu_jobs (id INTEGER PRIMARY KEY, status TEXT, payload_json TEXT);
			INSERT INTO gpu_jobs VALUES (5, 'running', '{"mode":"assemble_glb"}'), (6, 'completed', '{"mode":"probe"}');`);
		w.close();
		assert.deepEqual(busyJobsFromDb(dbPath).map((r) => ({ ...r })), [{ id: 5, status: 'running', mode: 'assemble_glb' }]);
	} finally {
		rmSync(dir, { recursive: true, force: true });
	}
});
