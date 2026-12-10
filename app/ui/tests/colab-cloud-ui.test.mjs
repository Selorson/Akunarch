import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const UI_ROOT = path.resolve(HERE, '..');

test('GpuQueuePanel tích hợp Trạm Mây Colab gọn, ẩn #token khi dán, mặc định auto_shutdown và không truyền URL/Token vào payload', () => {
	const panel = fs.readFileSync(
		path.join(UI_ROOT, 'src', 'lib', 'components', 'GpuQueuePanel.svelte'),
		'utf8'
	);
	const ipc = fs.readFileSync(path.join(UI_ROOT, 'src', 'lib', 'ipc.ts'), 'utf8');
	const types = fs.readFileSync(path.join(UI_ROOT, 'src', 'lib', 'types.ts'), 'utf8');

	assert.ok(ipc.includes("invoke<ComfyCloudConfig>('gpu_get_comfy_cloud_config')"));
	assert.ok(ipc.includes("invoke<ComfyCloudConfig>('gpu_save_comfy_cloud_config', { input })"));
	assert.ok(ipc.includes("invoke<ComfyCloudProbeResult>('gpu_probe_comfy_cloud')"));
	assert.ok(ipc.includes("invoke<ComfyCloudShutdownResult>('gpu_shutdown_comfy_cloud'"));

	assert.ok(types.includes('export interface ComfyCloudConfig'));
	assert.ok(panel.includes('data-testid="comfy-cloud-card"'));
	assert.ok(panel.includes('data-testid="comfy-cloud-auto-shutdown"'));
	assert.ok(panel.includes('checked={comfyCloudConfig?.auto_shutdown ?? true}'));
	assert.ok(panel.includes('Tự tắt Colab ngay khi xong'));

	// Kiểm tra khi xếp comfy_workflow từ UI chỉ truyền target ('local' | 'remote'), không gắn remote_url hay token vào payload
	const payloadMatch = panel.match(/const payload:\s*Record<string,\s*unknown>\s*=\s*\{[\s\S]*?\};/);
	assert.ok(payloadMatch, 'comfy_workflow payload literal must exist');
	const payloadLiteral = payloadMatch[0];
	assert.ok(payloadLiteral.includes('target: dispatchComfyTarget'));
	assert.ok(!payloadLiteral.includes('remote_url'));
	assert.ok(!payloadLiteral.includes('token'));

	// Kiểm tra ngôn ngữ chuẩn Rule #36: không có tiểu từ "ạ" đứng riêng, không lộ Git/GitHub
	assert.ok(
		!/(?<![\p{L}\p{N}])ạ(?![\p{L}\p{N}])/iu.test(panel),
		'Forbidden particle "ạ" in GpuQueuePanel.svelte'
	);
	assert.ok(!/github/i.test(panel), 'Must not expose GitHub in GpuQueuePanel.svelte');
});

test('Audit Round 2: UI chặn lộ khóa trần trên ô nhập, giữ nguyên URL khi chuyển về Máy nhà và khóa cập nhật khi Làn Remote đang chạy', () => {
	const panel = fs.readFileSync(
		path.join(UI_ROOT, 'src', 'lib', 'components', 'GpuQueuePanel.svelte'),
		'utf8'
	);
	const page = fs.readFileSync(
		path.join(UI_ROOT, 'src', 'routes', '+page.svelte'),
		'utf8'
	);
	const updaterState = fs.readFileSync(
		path.join(UI_ROOT, 'src', 'lib', 'updater-state.svelte.ts'),
		'utf8'
	);

	// 1. Chỉ hiển thị lại urlPreview lên ô text nếu bắt đầu bằng http(s):// (không bao giờ giữ bare token trên DOM)
	assert.ok(panel.includes('if (/^https?:\\/\\//i.test(urlPreview))'));
	assert.ok(panel.includes('if (!savedRemoteUrl)'));
	assert.ok(panel.includes('!comfyCloudConfig?.has_token'));

	// 2. Chuyển công tắc sang 'local' chỉ gửi { target: 'local' }, không ghi đè mất remote_url đã lưu; +page.svelte tự đồng bộ config từ MCP
	const switchFn = panel.match(/async function handleSwitchCloudTarget[\s\S]*?\n\t\}/);
	assert.ok(switchFn, 'handleSwitchCloudTarget must exist');
	assert.ok(switchFn[0].includes("api.gpuSaveComfyCloudConfig({ target: 'local' })"));
	assert.ok(page.includes('api.gpuGetComfyCloudConfig()'));

	// 3. Bộ cập nhật kiểm tra cả remote_mutex_locked + remote_running_count + remote_queued_count và fallback 2.3.4
	assert.ok(updaterState.includes('hw.remote_mutex_locked'));
	assert.ok(updaterState.includes('(hw.remote_running_count ?? 0) > 0'));
	assert.ok(updaterState.includes('(hw.remote_queued_count ?? 0) > 0'));
	const pkgVersion = JSON.parse(fs.readFileSync(new URL('../package.json', import.meta.url), 'utf8')).version;
	assert.ok(updaterState.includes(`version = $state('${pkgVersion}')`), 'phiên bản dự phòng trùng package.json');
});

test('Đợt 2 · Phần C: thẻ Trạm Mây chỉ đẩy món anh tick, có ảnh thu nhỏ, bảng xác nhận CU, duyệt 4 góc + Gắn/Đúc lại, nén KTX2 giữ JPEG', () => {
	const read = (...p) => fs.readFileSync(path.join(UI_ROOT, 'src', ...p), 'utf8');
	const station = read('lib', 'components', 'CloudStationPanel.svelte');
	const dialog = read('lib', 'components', 'CloudPushDialog.svelte');
	const viewer = read('lib', 'components', 'GlbReviewViewer.svelte');
	const panel = read('lib', 'components', 'GpuQueuePanel.svelte');
	const ipc = read('lib', 'ipc.ts');

	for (const cmd of [
		'cloud_get_progress',
		'cloud_account_status',
		'cloud_push',
		'cloud_stop',
		'cloud_continue_over_budget',
		'cloud_open_drive_consent',
		'cloud_list_ktx2_candidates',
		'cloud_review_approve',
		'cloud_review_recast'
	]) {
		assert.ok(ipc.includes(`'${cmd}'`), `ipc thiếu lệnh ${cmd}`);
	}
	assert.ok(panel.includes('<CloudStationPanel'));

	// Chỉ đẩy đúng món đã tick (không có nút đẩy tất cả); nút khóa khi chưa tick hoặc đang ở Máy nhà.
	assert.ok(station.includes("openPush({ job_ids: ticking })"));
	assert.ok(station.includes('disabled={!cloudOn || stopping || ticking.length === 0}'));
	// Danh sách riêng của Làn Colab (kết quả chờ duyệt không bị cắt khi hàng đợi chung dài)
	assert.ok(station.includes('api.cloudListRemoteJobs()'));
	assert.ok(!/đẩy tất cả|push_all|pushAll/i.test(station));
	// Ảnh nền trắng thu nhỏ qua giao thức media an toàn
	assert.ok(station.includes('src={mediaUrl(img)}'));
	// Bảng xác nhận: kiểm thử (dry_run) trước, nút đẩy khóa khi thiếu nguyên liệu / vượt trần
	assert.ok(dialog.includes('dry_run: true'));
	assert.ok(dialog.includes('disabled={!preview?.can_push || pushing}'));
	assert.ok(dialog.includes('preview.estimate.cu'));
	// Duyệt kết quả: xoay coi 4 góc bằng renderer dùng chung, Gắn / Đúc lại
	assert.ok(viewer.includes('acquireStage('));
	assert.ok(!viewer.includes('new THREE.WebGLRenderer'));
	for (const a of ['Trước', 'Phải', 'Sau', 'Trái']) assert.ok(viewer.includes(`'${a}'`));
	assert.ok(station.includes('api.cloudReviewApprove(j.id, name, false)'));
	assert.ok(station.includes('api.cloudReviewRecast(j.id, img, seed)'));
	// KTX2: chỉ tick được bản JPEG
	assert.ok(station.includes('disabled={c.uses_ktx2 !== false}'));
	// Hỏi anh khi hết card / quá hạn Drive / chạm trần; link Drive mở từ phía Rust (UI không tự truyền URL)
	for (const a of ["'no_gpu'", "'drive_consent_timeout'", "'budget_exceeded'", 'Chạy không lưu Drive', '⏹ Dừng & trả máy ngay']) {
		assert.ok(station.includes(a), `thiếu nhánh ${a}`);
	}
	assert.ok(station.includes('api.cloudOpenDriveConsent()'));
	assert.ok(!/window\.open\(/.test(station));
	assert.ok(station.includes("'akunarch://cloud-progress'"));

	for (const [name, src] of [
		['CloudStationPanel', station],
		['CloudPushDialog', dialog],
		['GlbReviewViewer', viewer]
	]) {
		assert.ok(!/(?<![\p{L}\p{N}])ạ(?![\p{L}\p{N}])/iu.test(src), `Chữ "ạ" trong ${name}`);
		assert.ok(!/(?<![\p{L}\p{N}])bát(?![\p{L}\p{N}])/iu.test(src), `Chữ "bát" trong ${name}`);
		assert.ok(!/token\s*[:=]\s*['"`]/i.test(src), `Không được giữ token trong ${name}`);
	}
});
