/**
 * Xưởng Thế Giới Mở — khung xem toàn đại lục: cao độ đặt nhà khớp sân khấu ô, đường bay nội suy đúng,
 * nạp/nhả nhà theo khoảng cách có vùng đệm, màu địa hình theo vùng.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import {
	placementWorldY,
	sampleChunkHeight,
	streamDecision,
	terrainColor,
	tourDuration,
	tourPose
} from '../src/lib/world-tour.ts';

const grid = Array.from({ length: 65 * 65 }, (_, i) => (i % 65) + 2 * Math.floor(i / 65));

test('sampleChunkHeight khớp từng chữ với sampleGridHeight của sân khấu ô', () => {
	const src = fs.readFileSync(new URL('../src/lib/components/OpenWorldChunkWorkbench.svelte', import.meta.url), 'utf8');
	assert.match(src, /const u = Math\.max\(0, Math\.min\(1, \(localX \+ 128\) \/ 256\)\);/);
	assert.match(src, /return Math\.round\(\(hx0 \+ \(hx1 - hx0\) \* fz\) \* 100\) \/ 100;/);
	assert.equal(sampleChunkHeight(grid, 65, -128, -128), 0);
	assert.equal(sampleChunkHeight(grid, 65, 128, 128), 64 + 128);
	assert.equal(sampleChunkHeight(grid, 65, 2, 0), Math.round((32.5 + 64) * 100) / 100);
	assert.equal(sampleChunkHeight([1, 2], 65, 0, 0), 0, 'lưới sai kích thước thì không đoán bừa');
});

test('placementWorldY: nhà sát đất, đảo bay và phòng ngầm đều ra đúng cao độ tuyệt đối', () => {
	const flat = new Array(65 * 65).fill(60);
	assert.equal(placementWorldY(flat, 65, { x: 0, y: 0.02, z: 0 }), 60.02);
	assert.equal(placementWorldY(flat, 65, { x: 0, y: 140, z: 0 }), 200, 'đảo bay A5: mặt đế 200 m');
	const low = new Array(65 * 65).fill(10);
	assert.equal(placementWorldY(low, 65, { x: 0, y: -18, z: 0 }), -8, 'phòng ngầm E8B: sàn −8 m');
	assert.equal(placementWorldY(flat, 65, { x: 0, y: 0, z: 0 }), 59.88, 'y = 0 là "chưa đặt" → hạ 12 cm như sân khấu ô');
});

test('tourPose nội suy giữa 2 khung và kẹp ở 2 đầu', () => {
	const tour = { fps: 2, frames: [[0, 10, 0, 0, 0, -10], [4, 10, 0, 4, 0, -10], [8, 20, 0, 8, 0, -10]] };
	assert.equal(tourDuration(tour), 1);
	assert.deepEqual(tourPose(tour, 0).pos, [0, 10, 0]);
	assert.deepEqual(tourPose(tour, 0.25).pos, [2, 10, 0]);
	assert.deepEqual(tourPose(tour, 0.75).pos, [6, 15, 0]);
	assert.deepEqual(tourPose(tour, 99).pos, [8, 20, 0]);
	assert.deepEqual(tourPose(tour, -5).look, [0, 0, -10]);
	assert.deepEqual(tourPose({ fps: 12, frames: [] }, 3).pos, [0, 120, 0]);
});

test('streamDecision có vùng đệm: không nạp/nhả qua lại khi bay dọc mép', () => {
	assert.equal(streamDecision(500, false, 700, 1000), 'load');
	assert.equal(streamDecision(800, false, 700, 1000), 'keep');
	assert.equal(streamDecision(800, true, 700, 1000), 'keep');
	assert.equal(streamDecision(1200, true, 700, 1000), 'unload');
});

test('terrainColor: cát ven biển, cỏ, đá dốc, tuyết trên cao', () => {
	const [r1, g1] = terrainColor(1.5, 0);
	assert.ok(r1 > g1, 'cát ven biển ngả vàng');
	const [r2, g2, b2] = terrainColor(40, 0);
	assert.ok(g2 > r2 && g2 > b2, 'đồng cỏ xanh');
	const rock = terrainColor(40, 1);
	assert.ok(Math.abs(rock[0] - rock[1]) < 0.05, 'vách dốc ra màu đá xám');
	const snow = terrainColor(300, 0);
	assert.ok(snow.every((v) => v > 0.9), 'đỉnh trên 220 m phủ tuyết');
});
