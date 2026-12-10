/**
 * Flycam (Đợt 4) phần tính thuần: chuẩn ống kính (F1), tư thế máy theo giây, khung cine, vạch vi phạm,
 * depth log cùng công thức Blender, bản đồ nhỏ, nhớ lựa chọn AI.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import {
	DEFAULT_AI,
	blenderToThree,
	cineBarPx,
	depthLog,
	fitAspect,
	flyDuration,
	flyPose,
	frameLensMm,
	hfovToMm,
	lensToVFov,
	loadAiPrefs,
	mapProjector,
	mmToHfov,
	saveAiPrefs,
	threeToBlender,
	violationMarks,
	waypointTimes
} from '../src/lib/flycam/flycam-math.ts';

const near = (a, b, d = 0.05, msg = '') => assert.ok(Math.abs(a - b) <= d, `${a} ≉ ${b} ${msg}`);

test('chuẩn ống kính: 50° ngang = 38,6 mm = 29,4° dọc ở 16:9 (ledger F1)', () => {
	near(hfovToMm(50), 38.6);
	near(mmToHfov(38.6), 50);
	near(lensToVFov(38.6, 16 / 9), 29.4);
	near(frameLensMm({ fov_deg: 50 }), 38.6, 0.05, 'tệp cũ: fov_deg là góc NGANG');
	near(frameLensMm({ fov_deg: 50, lens_mm: 24 }), 24);
	near(frameLensMm(undefined), 38.6);
});

test('flyPose nội suy vị trí, điểm nhìn, tiêu cự, roll và kẹp 2 đầu', () => {
	const frames = [
		{ pos: [0, 10, 0], look: [0, 0, -10], lens_mm: 24, roll_deg: 0 },
		{ pos: [4, 10, 0], look: [4, 0, -10], lens_mm: 48, roll_deg: 10 }
	];
	assert.equal(flyDuration(frames, 2), 0.5);
	const p = flyPose(frames, 2, 0.25);
	assert.deepEqual(p.pos, [2, 10, 0]);
	near(p.lensMm, 36, 1e-9);
	near(p.rollDeg, 5, 1e-9);
	assert.deepEqual(flyPose(frames, 2, -5).pos, [0, 10, 0]);
	assert.deepEqual(flyPose(frames, 2, 99).pos, [4, 10, 0]);
	assert.equal(flyPose([], 24, 1).pos[1], 120);
});

test('toạ độ Blender ↔ Three đi một vòng', () => {
	assert.deepEqual(blenderToThree([420, -260, 45]), [420, 45, 260]);
	assert.deepEqual(threeToBlender(blenderToThree([1, 2, 3])), [1, 2, 3]);
});

test('khung cine 2,39:1 trong khung 16:9 và ô vừa khít', () => {
	near(cineBarPx(1280, 720), (720 - 1280 / 2.39) / 2, 1e-9);
	assert.equal(cineBarPx(2390, 1000), 0);
	assert.deepEqual(fitAspect(1600, 600), { w: 1067, h: 600, x: 267, y: 0 });
	assert.deepEqual(fitAspect(1280, 1000), { w: 1280, h: 720, x: 0, y: 140 });
});

test('vạch vi phạm theo % thanh tua, vạch 1 khung vẫn thấy', () => {
	const m = violationMarks([{ rule: 'occluded', hard: true, t0: 2, t1: 4, msg: 'đồi che' }, { rule: 'x', hard: false, t0: 5, t1: 5, msg: 'y' }], 8);
	assert.deepEqual(m[0], { left: 25, width: 25, hard: true, msg: 'đồi che' });
	assert.equal(m[1].width, 0.6);
	assert.deepEqual(violationMarks(m, 0), []);
});

test('giây của điểm bay = khung máy đi gần nhất', () => {
	const frames = [0, 1, 2, 3].map((i) => ({ pos: [i * 10, 5, 0], look: [0, 0, 0] }));
	assert.deepEqual(waypointTimes([{ pos: [20, 0, 5] }, { pos: { tube_s: 3 } }], frames, 2).map((x) => (Number.isNaN(x) ? 'NaN' : x)), [1, 'NaN']);
});

test('depth log khớp công thức render_world_draft.py (5 m trắng, 1.500 m đen)', () => {
	assert.equal(depthLog(5, 5, 1500), 1);
	assert.equal(depthLog(1500, 5, 1500), 0);
	assert.equal(depthLog(2, 5, 1500), 1, 'gần hơn 5 m = trắng');
	near(depthLog(40, 5, 1500), 1 - (Math.log(41) - Math.log(6)) / (Math.log(1501) - Math.log(6)), 1e-12);
	const py = fs.readFileSync(new URL('../../../bin/scripts/world/render_world_draft.py', import.meta.url), 'utf8');
	assert.match(py, /math\.log\(1 \+ 5\.0\)/);
	assert.match(py, /math\.log\(1 \+ far\)/);
});

test('bản đồ nhỏ: chiếu đi chiếu lại đúng điểm', () => {
	const m = mapProjector([-1408, -1408], [1408, 1408], 256);
	assert.deepEqual(m.toPx(0, 0), [128, 128]);
	const [x, z] = m.toWorld(...m.toPx(420, 260));
	near(x, 420, 1e-6);
	near(z, 260, 1e-6);
});

test('nhớ lựa chọn AI; hỏng thì về mặc định Claude · Sonnet · vừa', () => {
	const mem = new Map();
	const store = { getItem: (k) => mem.get(k) ?? null, setItem: (k, v) => mem.set(k, v) };
	assert.deepEqual(loadAiPrefs(store), DEFAULT_AI);
	saveAiPrefs({ cli: 'agy', model: 'gemini-4-neon-medium', effort: 'medium' }, store);
	assert.equal(loadAiPrefs(store).cli, 'agy');
	mem.set('akunarch.flycam.ai', '{hỏng');
	assert.deepEqual(loadAiPrefs(store), DEFAULT_AI);
	assert.deepEqual(loadAiPrefs({ getItem: () => { throw new Error('chặn'); } }), DEFAULT_AI);
});

test('khung xem đổi fov_deg (góc ngang) sang góc dọc trước khi đưa Three.js; Flycam gắn vào 2 nơi', () => {
	const wtv = fs.readFileSync(new URL('../src/lib/components/WorldTourViewer.svelte', import.meta.url), 'utf8');
	assert.match(wtv, /s\.camera\.fov = lensToVFov\(hfovToMm\(tour\.fov_deg \|\| 50\), s\.camera\.aspect\)/);
	assert.doesNotMatch(wtv, /s\.camera\.fov = tour\.fov_deg/);
	assert.match(wtv, /<FlycamStudio scope="world"/);
	const psp = fs.readFileSync(new URL('../src/lib/components/ProjectsStagePanel.svelte', import.meta.url), 'utf8');
	assert.match(psp, /<FlycamStudio/);
	assert.match(psp, /:mechanism/);
	const exp = fs.readFileSync(new URL('../src/lib/flycam/flycam-export.ts', import.meta.url), 'utf8');
	assert.match(exp, /log\(1\.0 \+ vDist\) - log\(1\.0 \+ uNear\)/, 'depth cùng công thức log với Blender');
	const page = fs.readFileSync(new URL('../src/routes/+page.svelte', import.meta.url), 'utf8');
	assert.match(page, /installFlycamHook\(\)/);
});
