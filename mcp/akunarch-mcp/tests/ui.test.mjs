import { test } from 'node:test';
import assert from 'node:assert/strict';
import { screenshotPath, uiOpenProject, uiScreenshot } from '../src/ui.mjs';

test('uiScreenshot: cửa sổ đang thu nhỏ → tạm bung ra để chụp (GPU không vẽ khi thu nhỏ) rồi thu nhỏ lại', async () => {
	const evals = [];
	let minimized = true;
	const s = {
		evaluate: async (e) => {
			evals.push(e);
			if (e.includes('isMinimized')) return minimized;
			return true;
		},
		screenshot: async () => {
			assert.equal(minimized, false, 'chụp lúc cửa sổ còn thu nhỏ → ảnh đen');
			return Buffer.from('png');
		}
	};
	const win = { restore: async () => { minimized = false; }, minimize: async () => { minimized = true; } };
	const r = await uiScreenshot(s, 'x', { dir: (await import('node:os')).tmpdir(), settleMs: 0, win });
	assert.equal(r.bytes, 3);
	assert.equal(minimized, true, 'trả cửa sổ về trạng thái thu nhỏ như anh để');
});

test('screenshotPath bỏ ký tự cấm, giữ chữ có dấu', () => {
	assert.equal(screenshotPath('CMP: Tháp/thật?'), 'E:\\Akunarch\\docs\\p0\\screenshots\\CMP_ Tháp_thật_.png');
	assert.equal(screenshotPath('a.png', 'D:\\x'), 'D:\\x\\a.png');
});

test('uiOpenProject bấm nav-projects rồi thẻ dự án đúng slug', async () => {
	const evals = [];
	const s = {
		evaluate: async (e) => {
			evals.push(e);
			if (e.includes('__probeState')) return { cardFound: true, standby: true, partsCount: 0, canvas: false };
			return true;
		}
	};
	const r = await uiOpenProject(s, 'eryndor-clocktower-concept', { settleMs: 0 });
	const iNav = evals.findIndex((e) => e.includes('[data-testid="nav-projects"]'));
	const iCard = evals.findIndex((e) => e.includes('[data-testid="project-card-eryndor-clocktower-concept"]'));
	assert.ok(iNav >= 0 && iCard > iNav);
	assert.equal(r.standby, true);
});

test('uiOpenProject variant=mechanism: bấm công tắc Bản thật → Bản cơ khí, chờ clip rồi tua tới seekSec', async () => {
	const evals = [];
	let variant = 'real';
	const s = {
		evaluate: async (e) => {
			evals.push(e);
			if (e.includes('__probeState')) {
				return { cardFound: true, standby: false, partsCount: 6, canvas: true,
					variant, clips: variant === 'mechanism' ? ['assemble', 'idle'] : [] };
			}
			if (e.includes('stage-variant-toggle') && e.includes('click')) variant = 'mechanism';
			return true;
		}
	};
	const r = await uiOpenProject(s, 'eryndor-clocktower-concept', { stage3d: true, variant: 'mechanism', seekSec: 17, settleMs: 0 });
	assert.equal(evals.filter((e) => e.includes('stage-variant-toggle') && e.includes('click')).length, 1);
	assert.ok(evals.some((e) => e.includes('__akunarchStage') && e.includes('seek(17)')));
	assert.equal(r.variant, 'mechanism');
	assert.deepEqual(r.clips, ['assemble', 'idle']);
});

test('uiOpenProject variant=mechanism nhưng dự án chưa có bản cơ khí → báo lỗi rõ', async () => {
	const s = { evaluate: async (e) => (e.includes('__probeState')
		? { cardFound: true, canvas: true, variant: null, clips: [] } : true) };
	await assert.rejects(uiOpenProject(s, 'x', { stage3d: true, variant: 'mechanism', settleMs: 0 }), /chưa có bản cơ khí/);
});

test('uiOpenProject báo lỗi khi không thấy thẻ dự án', async () => {
	const s = { evaluate: async (e) => (e.includes('__probeState') ? { cardFound: false } : true) };
	await assert.rejects(uiOpenProject(s, 'khong-co', { settleMs: 0 }), /Không thấy thẻ dự án 'khong-co'/);
});

test('BUG-09: uiOpenProject chờ hết loading + stageReady=true và báo lỗi ngay nếu stage-error-banner xuất hiện', async () => {
	let polls = 0;
	const sWait = {
		evaluate: async (e) => {
			if (!e.includes('__probeState')) return true;
			polls += 1;
			if (polls === 1) return { cardFound: true };
			if (polls === 2) return { cardFound: true, canvas: true, loading: true, stageReady: false, error: null, variant: 'real', clips: [] };
			return { cardFound: true, canvas: true, loading: false, stageReady: true, error: null, partsCount: 4, variant: 'real', clips: [] };
		}
	};
	const ok = await uiOpenProject(sWait, 'demo', { stage3d: true, settleMs: 0, timeoutMs: 2000 });
	assert.equal(ok.canvas, true);
	assert.ok(polls >= 3, 'phải chờ qua nhịp loading=true / stageReady=false trước khi trả kết quả');

	let errPolls = 0;
	const sErr = {
		evaluate: async (e) => {
			if (!e.includes('__probeState')) return true;
			errPolls += 1;
			return errPolls === 1
				? { cardFound: true }
				: { cardFound: true, canvas: true, loading: false, stageReady: false, error: 'Hỏng định dạng GLB' };
		}
	};
	await assert.rejects(uiOpenProject(sErr, 'demo-hong', { stage3d: true, settleMs: 0, timeoutMs: 1000 }), /Hỏng định dạng GLB/);
});

test('uiOpenProject báo lỗi tức thì khi dự án chỉ có Bàn phóng Concept (chưa có .glb)', async () => {
	const s = {
		evaluate: async (e) => (e.includes('__probeState') ? { cardFound: true, blueprintOnly: true, canvas: false } : true)
	};
	await assert.rejects(
		uiOpenProject(s, 'eryndor-clocktower-concept', { stage3d: true, settleMs: 0, timeoutMs: 500 }),
		/Bàn phóng Concept/
	);
});
