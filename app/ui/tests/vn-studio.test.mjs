/**
 * Trường quay VN v2 (Task 2.5): hàm thuần cho sơ đồ nhánh, thẻ câu, câu/tập mới.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { blankEpisode, blankNode, layoutGraph, statusCounts, voiceState, issuesByNode } from '../src/lib/vn/studio.ts';

const ep = () => JSON.parse(readFileSync(new URL('./fixtures/vn_ep_mau.json', import.meta.url), 'utf8'));

test('layoutGraph: cột theo độ sâu từ câu đầu, nhánh xếp hàng, vòng lặp không treo, câu mồ côi ở cột cuối', () => {
	const e = ep();
	e.nodes.push({ ...e.nodes[0], id: 'le', next_node_id: null, choices: [] });
	e.nodes.find((n) => n.id === 'n3').choices = [{ id: 'vong', target_node_id: 'n1' }];
	const g = layoutGraph(e);
	assert.equal(g.pos.n1.col, 0);
	assert.equal(g.pos.n2.col, 1);
	assert.equal(g.pos.n3.col, 2);
	assert.equal(g.pos.n_xau.col, 2);
	assert.notEqual(g.pos.n3.row, g.pos.n_xau.row, 'hai nhánh không chồng nhau');
	assert.equal(g.pos.n5.col, 4);
	assert.equal(g.pos.le.col, 5, 'câu mồ côi đặt sau cột sâu nhất');
	assert.ok(g.width > g.pos.le.x && g.height > 0);
	assert.ok(g.edges.some((x) => x.from === 'n2' && x.to === 'n3' && x.choice));
	assert.ok(g.edges.some((x) => x.from === 'n1' && x.to === 'n2' && !x.choice));
});

test('layoutGraph: câu đầu không tồn tại vẫn vẽ được', () => {
	const e = ep();
	e.entry_node_id = 'mat';
	const g = layoutGraph(e);
	assert.equal(Object.keys(g.pos).length, e.nodes.length);
});

test('voiceState theo kiểm tuyến', () => {
	const issues = [{ code: 'voice_stale', severity: 'warning', node_id: 'a', message_vi: '' }];
	assert.equal(voiceState({ id: 'a', voice_scene_id: 'sc', legacy_voice_path: null }, issues), 'stale');
	assert.equal(voiceState({ id: 'b', voice_scene_id: 'sc', legacy_voice_path: null }, issues), 'ok');
	assert.equal(voiceState({ id: 'c', voice_scene_id: null, legacy_voice_path: 'E:/a.wav' }, issues), 'legacy');
	assert.equal(voiceState({ id: 'd', voice_scene_id: null, legacy_voice_path: null }, issues), 'none');
	const by = issuesByNode([...issues, { code: 'x', severity: 'error', node_id: 'a', message_vi: '' }, { code: 'y', severity: 'error', node_id: null, message_vi: '' }]);
	assert.equal(by.get('a').length, 2);
	assert.equal(by.has('null'), false);
});

test('statusCounts + blankNode không trùng mã + blankEpisode', () => {
	const e = ep();
	e.nodes[0].status = 'khoa';
	e.nodes[1].status = 'duyet';
	assert.deepEqual(statusCounts(e.nodes), { all: 6, nhap: 4, duyet: 1, khoa: 1 });
	const n = blankNode(e.nodes);
	assert.equal(n.id, 'n6');
	assert.equal(n.status, 'nhap');
	assert.equal(n.scene.kind, 'stage3d');
	assert.deepEqual(n.choices, []);
	assert.equal(blankNode([{ id: 'n7' }, { id: 'n09' }]).id, 'n10');
	const b = blankEpisode('akunalia', 'ch06', 6);
	assert.equal(b.schema_version, '2');
	assert.equal(b.route_id, 'chinh');
	assert.equal(b.entry_node_id, b.nodes[0].id);
	assert.equal(b.nodes.length, 1);
});
