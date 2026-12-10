import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import {
	FLYCAM_PY,
	checkScope,
	compactResult,
	connectAppQuick,
	flycamList,
	flycamRecipes,
	flycamScene,
	flycamSolve,
	resolvePython,
	uiOpenFlycam
} from '../src/flycam.mjs';

// Không đọc DB sống: sổ bối cảnh chỉ còn phần tĩnh của thế giới.
process.env.AKUNARCH_DB_PATH = join(tmpdir(), 'akunarch-flycam-test-khong-co.db');
const PY_OK = existsSync(resolvePython()) && existsSync(FLYCAM_PY);

test('resolvePython: AKUNARCH_PYTHON_BIN chỉ dùng khi tệp tồn tại, không thì venv Tools-3D', () => {
	assert.equal(resolvePython({ AKUNARCH_PYTHON_BIN: process.execPath }), process.execPath);
	assert.equal(resolvePython({ AKUNARCH_PYTHON_BIN: 'Z:\\khong\\co\\python.exe' }), 'E:\\Tools-3D\\.venv\\Scripts\\python.exe');
	assert.equal(resolvePython({}), 'E:\\Tools-3D\\.venv\\Scripts\\python.exe');
});

test('checkScope nhận world | project:<slug>[:mechanism], chặn chuỗi lạ', () => {
	for (const s of ['world', 'project:eryndor-clocktower-concept', 'project:eryndor-clocktower-concept:mechanism']) assert.equal(checkScope(s), s);
	for (const s of ['', 'World', 'project:', 'project:a:b', 'project:a b', 'project:--x']) assert.throws(() => checkScope(s), /không hợp lệ/);
});

test('compactResult: bỏ khung, giữ report/violations/waypoints gọn/order', () => {
	const r = compactResult(
		{
			recipe: { id: 'orbit', name_vi: 'Vòng ôm chậm', candidate: 1 },
			subjects: [{ id: 'e1a', name: 'Tháp' }],
			frames: new Array(192).fill({}),
			three_frames: new Array(192).fill({}),
			report: { frames: 192, hard_violations: 1, soft_violations: 0, lift_passes: 3 },
			violations: [{ rule: 'occluded', hard: true, f0: 1, f1: 2, msg: 'giây 0–1: che', pin: null }],
			waypoints: [{ pos: [1.234, 5.678, 9.99], u: 0, look: [0, 0, 0] }, { pos: { tube_s: 12.345, h: 1.26 }, u: 1, pin: 1 }],
			order: { recipe: 'orbit', subject: 'e1a', duration_sec: 8, params: { arc_deg: 90 }, notes: ['x'] }
		},
		2
	);
	assert.equal(r.option, 2);
	assert.equal(r.frames, undefined);
	assert.equal(r.report.frames, 192);
	assert.equal(r.report.lift_passes, undefined);
	assert.deepEqual(r.violations, [{ rule: 'occluded', hard: true, msg: 'giây 0–1: che' }]);
	assert.deepEqual(r.waypoints, [{ pos: [1.2, 5.7, 10], u: 0 }, { pos: { tube_s: 12.3, h: 1.3 }, u: 1, pin: 1 }]);
	assert.deepEqual(r.order, { recipe: 'orbit', subject: 'e1a', duration_sec: 8, params: { arc_deg: 90 }, notes: ['x'] });
	assert.deepEqual(compactResult({ error: 'không tìm thấy chủ thể', option: 3 }, 3), { option: 3, error: 'không tìm thấy chủ thể' });
});

test('uiOpenFlycam: gọi window.__akunarchFlycam.open đúng scope/ids; thiếu khung GĐ3 hay ok:false → lỗi rõ', async () => {
	let seen;
	const ok = { evaluate: async (e) => ((seen = e), { ok: true }) };
	const r = await uiOpenFlycam(ok, { scope: 'world', ids: ['bay-thap-pa1'] });
	assert.equal(r.ok, true);
	assert.match(seen, /window\.__akunarchFlycam\.open\(\{"scope":"world","ids":\["bay-thap-pa1"\]\}\)/);
	await assert.rejects(uiOpenFlycam({ evaluate: async () => null }, { scope: 'world' }), /chưa có khung Flycam \(cần bản có GĐ3/);
	await assert.rejects(uiOpenFlycam({ evaluate: async () => ({ ok: false, error: 'không thấy tệp' }) }, { scope: 'world' }), /không thấy tệp/);
});

test('ui_open_flycam: cổng CDP không ai nghe → lỗi tiếng Việt rõ ràng trong ≤ 5 s, không tự mở app', async () => {
	const t0 = Date.now();
	await assert.rejects(connectAppQuick({ port: 1 }), /không tới được Akunarch qua cổng CDP 1/);
	assert.ok(Date.now() - t0 < 5000, `mất ${Date.now() - t0} ms`);
	// kết nối treo → vẫn trả lỗi đúng hạn
	const t1 = Date.now();
	await assert.rejects(connectAppQuick({ timeoutMs: 300, connect: () => new Promise(() => {}) }), /quá hạn/);
	assert.ok(Date.now() - t1 < 2000);
});

test('flycam_scene / flycam_recipes / flycam_list gọi Python thật', { skip: !PY_OK && 'thiếu python hoặc flycam.py' }, async () => {
	const sc = await flycamScene({ scope: 'world' });
	assert.equal(sc.scope, 'world');
	assert.ok(sc.subjects.some((s) => s.id === 'e1a'));
	const lib = await flycamRecipes();
	assert.equal(lib.recipes.length, 10);
	assert.ok(lib.order_schema && lib.rules.length > 0);
	const dir = mkdtempSync(join(tmpdir(), 'flycam-list-'));
	try {
		assert.deepEqual(await flycamList({ scope: 'world' }, { saveDir: dir }), []);
	} finally {
		rmSync(dir, { recursive: true, force: true });
	}
	await assert.rejects(flycamScene({ scope: 'project:khong-co-du-an-nay' }), /flycam\.py scene lỗi/);
});

test('flycam_solve: 3 công thức khác nhau trên e1a, 8 s → đủ 192 khung, lưu vào thư mục tạm', { skip: !PY_OK && 'thiếu python hoặc flycam.py', timeout: 180000 }, async () => {
	const dir = mkdtempSync(join(tmpdir(), 'flycam-save-'));
	try {
		const r = await flycamSolve(
			{
				scope: 'world',
				name: 'Thử MCP',
				id: 'thu-mcp',
				prompt: 'Bay thấp từ cổng thành lướt qua mặt hồ rồi ngước lên đỉnh tháp, 8 giây',
				save: true,
				ai: { cli: 'claude', model: 'test', effort: 'medium' },
				options: [
					{ recipe: 'orbit', subject: 'e1a', duration_sec: 8 },
					{ recipe: 'skim_rise', subject: 'e1a', duration_sec: 8 },
					{ recipe: 'low_giant', subject: 'e1a', duration_sec: 8, params: { la: 1 } }
				]
			},
			{ saveDir: dir }
		);
		assert.equal(r.results.length, 3);
		assert.deepEqual(r.results.map((x) => x.recipe.id), ['orbit', 'skim_rise', 'low_giant']);
		for (const x of r.results) {
			assert.equal(x.error, undefined);
			assert.equal(x.report.frames, 192);
			assert.ok(x.waypoints.length >= 2);
			assert.equal(typeof x.report.hard_violations, 'number');
		}
		assert.ok(r.results[2].order.notes.some((n) => n.includes("'la'")), 'tham số lạ được ghi chú');
		assert.equal(r.saved.length, 3);
		assert.deepEqual(readdirSync(dir).sort(), ['thu-mcp-pa1.json', 'thu-mcp-pa2.json', 'thu-mcp-pa3.json']);
		const listed = await flycamList({ scope: 'world' }, { saveDir: dir });
		assert.equal(listed.length, 3);
		assert.ok(listed.every((x) => x.frames === 192 && x.prompt.startsWith('Bay thấp')));

		// chủ thể sai → lỗi riêng phương án đó, phương án khác vẫn giải
		const bad = await flycamSolve({ scope: 'world', options: [{ recipe: 'orbit', subject: 'khong-co', duration_sec: 8 }] });
		assert.match(bad.results[0].error, /không tìm thấy chủ thể/);
		assert.deepEqual(bad.saved, []);
	} finally {
		rmSync(dir, { recursive: true, force: true });
	}
});
