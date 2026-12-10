import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
	pollUntilDone,
	gpuEnqueue,
	gpuGetJob,
	sanitizeEnqueuePayload,
	comfyCloudConfig,
	comfyCloudShutdown,
	comfyCloudStatus,
	comfyCloudPushSelected,
	redactMcpSecrets
} from '../src/gpu.mjs';

const mk = (seq) => {
	let i = 0;
	return async () => seq[Math.min(i++, seq.length - 1)];
};
const fake = () => {
	let t = 0;
	return { now: () => t, sleep: async (ms) => { t += ms; } };
};

test('completed trả output_path', async () => {
	const r = await pollUntilDone(
		mk([{ status: 'queued' }, { status: 'running' }, { status: 'completed', output_path: 'E:\\o.glb', error_log: '', vram_peak_mb: 9000 }]),
		fake()
	);
	assert.equal(r.status, 'completed');
	assert.equal(r.output_path, 'E:\\o.glb');
	assert.equal(r.vram_peak_mb, 9000);
});

test('failed trả error_log', async () => {
	const r = await pollUntilDone(mk([{ status: 'failed', error_log: 'Blender hết 900 s' }]), fake());
	assert.equal(r.status, 'failed');
	assert.match(r.error_log, /900 s/);
});

test('quá hạn trả timeout, không ném lỗi', async () => {
	const r = await pollUntilDone(mk([{ status: 'running' }]), { ...fake(), timeoutMs: 10_000 });
	assert.equal(r.status, 'timeout');
});

test('cancelled là trạng thái kết thúc', async () => {
	const r = await pollUntilDone(mk([{ status: 'cancelled' }]), fake());
	assert.equal(r.status, 'cancelled');
});

test('gpuEnqueue tra project_id theo slug và thêm project_slug vào payload', async () => {
	const calls = [];
	const s = {
		invoke: async (c, a) => {
			calls.push([c, a]);
			return c === 'projects_list' ? [{ id: 42, slug: 'eryndor-clocktower-concept', manifest: {} }] : { id: 1, status: 'queued' };
		}
	};
	await gpuEnqueue(s, 'eryndor-clocktower-concept', 'blender', { mode: 'assemble_glb' });
	assert.deepEqual(calls.at(-1), [
		'gpu_enqueue_job',
		{ input: { project_id: 42, worker_kind: 'blender', payload: { mode: 'assemble_glb', project_slug: 'eryndor-clocktower-concept' } } }
	]);
});

test('BUG-23: gpuGetJob ưu tiên gpu_get_job theo ID và tự lùi về gpu_list_jobs nếu nhị phân cũ chưa có lệnh', async () => {
	const sNew = {
		invoke: async (cmd, args) => {
			assert.equal(cmd, 'gpu_get_job');
			assert.deepEqual(args, { jobId: 999 });
			return { id: 999, status: 'completed', output_path: 'E:\\x.glb' };
		}
	};
	assert.equal((await gpuGetJob(sNew, 999)).status, 'completed');

	const sOld = {
		invoke: async (cmd) => {
			if (cmd === 'gpu_get_job') throw new Error('command gpu_get_job not found');
			return [{ id: 88, status: 'running' }];
		}
	};
	assert.equal((await gpuGetJob(sOld, 88)).status, 'running');
});

test('Colab Remote: sanitizeEnqueuePayload chặn đóng băng URL/Token vào payload và chuẩn hóa target', () => {
	assert.throws(
		() => sanitizeEnqueuePayload('comfyui', { mode: 'comfy_workflow', token: 'secret123' }),
		/comfy_cloud_config/
	);
	assert.throws(
		() => sanitizeEnqueuePayload('comfyui', { mode: 'comfy_workflow', remote_url: 'https://x.trycloudflare.com' }),
		/comfy_cloud_config/
	);
	assert.throws(
		() =>
			sanitizeEnqueuePayload('comfyui', {
				mode: 'comfy_workflow',
				target: 'https://x.trycloudflare.com#0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef'
			}),
		/chỉ chấp nhận 'local' hoặc 'remote'/
	);

	const clean = sanitizeEnqueuePayload('comfyui', {
		mode: 'comfy_workflow',
		target: 'REMOTE',
		workflow: 'E:\\Akunarch\\bin\\comfy_workflows\\trellis2_image_to_glb.api.json'
	});
	assert.equal(clean.target, 'remote');
});

test('Colab Remote: comfyCloudConfig đọc/ghi/probe và comfyCloudShutdown gọi đúng IPC + che khóa bí mật', async () => {
	const calls = [];
	const mockSession = {
		invoke: async (cmd, args) => {
			calls.push([cmd, args]);
			if (cmd === 'gpu_get_comfy_cloud_config') {
				return { target: 'local', remote_url: '', has_token: false, token_preview: '', auto_shutdown: true };
			}
			if (cmd === 'gpu_save_comfy_cloud_config') {
				return {
					target: 'remote',
					remote_url: 'https://node.trycloudflare.com',
					has_token: true,
					token_preview: 'abcd••••1234',
					auto_shutdown: true
				};
			}
			if (cmd === 'gpu_probe_comfy_cloud') {
				return { reachable: true, authenticated: true, target: 'remote', base_url: 'https://node.trycloudflare.com', mode: 'trellis2', message: 'OK' };
			}
			if (cmd === 'gpu_shutdown_comfy_cloud') {
				return { ok: true, status: 'shutting_down', reason: args.reason, message: 'Đã tắt' };
			}
			throw new Error(`Unexpected ${cmd}`);
		}
	};

	const readCfg = await comfyCloudConfig(mockSession);
	assert.equal(readCfg.target, 'local');

	const savedWithProbe = await comfyCloudConfig(mockSession, {
		connection_input: 'https://node.trycloudflare.com#abcd0000111122223333444455556666777788889999aaaabbbbccccdddd1234',
		probe: true
	});
	assert.equal(savedWithProbe.config.target, 'remote');
	assert.equal(savedWithProbe.probe.reachable, true);

	const shut = await comfyCloudShutdown(mockSession, { reason: 'akunarch_done' });
	assert.equal(shut.ok, true);
	assert.equal(shut.reason, 'akunarch_done');

	const redacted = redactMcpSecrets(
		'Lỗi tại https://node.trycloudflare.com#abcd0000111122223333444455556666777788889999aaaabbbbccccdddd1234 Bearer abcd0000111122223333444455556666'
	);
	assert.ok(!redacted.includes('abcd00001111'));
});

test('Audit Round 2: lọc khóa nhạy cảm không phân biệt hoa thường, che #token không phải hex và giữ nguyên lỗi HTTP 404 thật', async () => {
	assert.throws(
		() => sanitizeEnqueuePayload('comfyui', { mode: 'comfy_workflow', Token: 'secret123' }),
		/comfy_cloud_config/
	);
	assert.throws(
		() => sanitizeEnqueuePayload('comfyui', { mode: 'comfy_workflow', AUTHORIZATION: 'Bearer xyz' }),
		/comfy_cloud_config/
	);

	const nonHex = 'Secr3t_T0k3n_Base64Url-XYZ_9876543210';
	const masked = redactMcpSecrets(`https://node.trycloudflare.com#${nonHex} | Bearer ${nonHex}`);
	assert.ok(!masked.includes(nonHex), `Token leaked: ${masked}`);

	// Lỗi HTTP 404 thật từ máy chủ từ xa KHÔNG ĐƯỢC bị báo nhầm là "nhị phân akunarch.exe cũ"
	const sHttp404 = {
		invoke: async () => {
			throw new Error('HTTP 404 not found on /selorson/shutdown');
		}
	};
	await assert.rejects(
		() => comfyCloudShutdown(sHttp404, { reason: 'akunarch_manual' }),
		(err) => err.message.includes('HTTP 404 not found') && !err.message.includes('Hot-Swap')
	);

	// Lỗi thiếu command Tauri thật sự -> nhắc Hot-Swap rõ ràng
	const sMissingCmd = {
		invoke: async () => {
			throw new Error('command gpu_shutdown_comfy_cloud not found');
		}
	};
	await assert.rejects(
		() => comfyCloudShutdown(sMissingCmd, { reason: 'akunarch_manual' }),
		/Hot-Swap/
	);
});

test('Đợt 2: comfy_cloud_push_selected chỉ đẩy món được chọn, từ chối danh sách rỗng, chuẩn hóa id/đường dẫn', async () => {
	const calls = [];
	const s = { invoke: async (cmd, args) => { calls.push([cmd, args]); return { can_push: true }; } };
	await assert.rejects(() => comfyCloudPushSelected(s, {}), /Chưa chọn món nào/);
	await assert.rejects(() => comfyCloudPushSelected(s, { job_ids: [0, -1], ktx2_paths: ['  '] }), /Chưa chọn món nào/);
	assert.equal(calls.length, 0);
	await comfyCloudPushSelected(s, { job_ids: [5, 5, 7], ktx2_paths: [' E:\\a.glb ', 'E:\\a.glb'], dry_run: true, skip_drive_once: true });
	assert.deepEqual(calls[0], [
		'cloud_push',
		{ request: { job_ids: [5, 7], ktx2_paths: ['E:\\a.glb'], dry_run: true } }
	]);
});

test('Đợt 2: comfy_cloud_status gom tiến độ + số dư + việc chờ đẩy + kết quả chờ duyệt, báo rõ khi exe cũ thiếu lệnh', async () => {
	const jobs = [
		{ id: 1, worker_kind: 'comfyui', status: 'queued', payload: { mode: 'comfy_workflow', target: 'remote', prefix: 'a', image: 'E:\\a.png' } },
		{ id: 2, worker_kind: 'comfyui', status: 'queued', payload: { mode: 'comfy_workflow', target: 'remote', prefix: 'b' } },
		{ id: 3, worker_kind: 'comfyui', status: 'completed', output_path: 'E:\\c.glb', payload: { mode: 'comfy_workflow', target: 'remote', cloud_review: 'pending' } },
		{ id: 4, worker_kind: 'comfyui', status: 'completed', payload: { mode: 'comfy_workflow', target: 'remote', cloud_review: 'approved' } },
		{ id: 5, worker_kind: 'comfyui', status: 'queued', payload: { mode: 'comfy_workflow', target: 'local' } }
	];
	const seen = [];
	const s = {
		invoke: async (cmd, args) => {
			seen.push([cmd, args]);
			if (cmd === 'cloud_get_progress') return { step: 'ready', approved_job_ids: [2] };
			if (cmd === 'cloud_account_status') return { balance_cu: 996.49 };
			return jobs;
		}
	};
	const r = await comfyCloudStatus(s, { refresh: true });
	assert.deepEqual(r.waiting_to_push.map((j) => j.id), [1]);
	assert.deepEqual(r.awaiting_review.map((j) => j.id), [3]);
	assert.equal(r.account.balance_cu, 996.49);
	assert.deepEqual(seen.find(([c]) => c === 'cloud_account_status')[1], { force: true });

	const old = { invoke: async () => { throw new Error('command cloud_get_progress not found'); } };
	await assert.rejects(() => comfyCloudStatus(old), /Hot-Swap/);
});
