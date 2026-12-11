/**
 * Lõi chơi VN v2 (Task 2.4). Fixture `fixtures/vn_ep_mau.json` chép y nguyên sang Selorson (Task 4.2) để 2 bên chạy giống nhau.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { advance, availableChoices, choose, createState, isEnding, resume } from '../src/lib/vn/engine.ts';

const load = () => JSON.parse(readFileSync(new URL('./fixtures/vn_ep_mau.json', import.meta.url), 'utf8'));

test('đi thẳng tới kết thật, mở TIPS và Mảnh Ký Ức', () => {
	const ep = load();
	let st = createState(ep);
	assert.equal(st.nodeId, 'n1');
	assert.deepEqual(st.tips, ['tip_thap']);
	st = advance(ep, st);
	assert.equal(st.nodeId, 'n2');
	assert.equal(advance(ep, st), st, 'câu có lựa chọn thì không tự đi tiếp');
	st = choose(ep, st, 'c_di');
	st = advance(ep, st);
	st = advance(ep, st);
	assert.equal(st.nodeId, 'n5');
	assert.deepEqual(isEnding(ep, st), { kind: 'true_end', title_vi: 'Kết thật' });
	assert.equal(advance(ep, st), st, 'kết rồi thì đứng yên');
	assert.deepEqual(st.history, ['n1', 'n2', 'n3', 'n4', 'n5']);
	assert.deepEqual([...st.shards].sort(), ['shard_den', 'shard_tay']);
	assert.equal(isEnding(ep, createState(ep)), null);
});

test('lựa chọn cộng/trừ thân thiết, không sửa state cũ', () => {
	const ep = load();
	const at2 = advance(ep, createState(ep));
	const good = choose(ep, at2, 'c_di');
	assert.equal(good.vars.pha, 2);
	assert.equal(at2.vars.pha, 0, 'state cũ giữ nguyên');
	const bad = choose(ep, at2, 'c_bo');
	assert.equal(bad.vars.pha, -3);
	assert.equal(isEnding(ep, bad).kind, 'bad_end');
});

test('require chặn lựa chọn chưa đủ thân thiết', () => {
	const ep = load();
	const at2 = advance(ep, createState(ep));
	assert.deepEqual(availableChoices(ep, at2).map((c) => c.id), ['c_di', 'c_bo']);
	assert.throws(() => choose(ep, at2, 'c_bi_mat'), /không chọn được/);
	const close = { ...at2, vars: { ...at2.vars, pha: 5 } };
	assert.deepEqual(availableChoices(ep, close).map((c) => c.id), ['c_di', 'c_bi_mat', 'c_bo']);
	assert.equal(choose(ep, close, 'c_bi_mat').nodeId, 'n3');
});

test('resume: câu trong ô lưu bị xóa → về mốc canon gần nhất đã thấy, không có thì đầu tập', () => {
	const ep = load();
	let st = createState(ep);
	st = choose(ep, advance(ep, st), 'c_di');
	assert.equal(st.nodeId, 'n3');

	const same = resume(ep, st);
	assert.equal(same.state.nodeId, 'n3');
	assert.equal(same.notice, undefined);

	const edited = { ...ep, nodes: ep.nodes.filter((n) => n.id !== 'n3') };
	const back = resume(edited, st);
	assert.equal(back.state.nodeId, 'n2', 'n2 là mốc m1 đã thấy');
	assert.match(back.notice, /mốc/);
	assert.equal(back.state.vars.pha, 2, 'giữ độ thân thiết');

	const noMilestone = { ...ep, nodes: ep.nodes.filter((n) => n.id !== 'n3').map((n) => ({ ...n, milestone_id: null })) };
	const start = resume(noMilestone, st);
	assert.equal(start.state.nodeId, 'n1');
	assert.match(start.notice, /đầu tập/);

	// Ô lưu cũ thiếu biến mới thêm vào tập → lấy giá trị đầu.
	const withVar = { ...ep, vars: [...ep.vars, { id: 'tom', label_vi: 'Tom', initial: 1 }] };
	assert.equal(resume(withVar, st).state.vars.tom, 1);
});
