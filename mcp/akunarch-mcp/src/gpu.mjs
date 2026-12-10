// Công cụ GPU — mọi job đi qua gpu_enqueue_job của app (Làn Máy nhà + Làn Remote Colab độc lập).
import { projectGet } from './projects.mjs';

const TERMINAL = new Set(['completed', 'failed', 'cancelled']);
const FORBIDDEN_PAYLOAD_KEYS = new Set([
	'remote_url',
	'comfy_remote_url',
	'base_url',
	'comfy_url',
	'token',
	'remote_token',
	'comfy_remote_token',
	'bearer_token',
	'authorization',
	'connection_input'
]);
const CLOUD_IPC_COMMANDS = [
	'gpu_get_comfy_cloud_config',
	'gpu_save_comfy_cloud_config',
	'gpu_probe_comfy_cloud',
	'gpu_shutdown_comfy_cloud',
	'cloud_get_progress',
	'cloud_account_status',
	'cloud_push'
];

export function redactMcpSecrets(raw) {
	const s = String(raw ?? '');
	return s
		.replace(/(bearer\s+)[!-~]{16,}/gi, '$1[REDACTED]')
		.replace(/#[^\s"'#]{24,}/g, '#[REDACTED]');
}

export function sanitizeEnqueuePayload(workerKind, payload = {}) {
	if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
		throw new Error('payload của gpu_enqueue phải là một object JSON.');
	}
	for (const [k, val] of Object.entries(payload)) {
		if (
			FORBIDDEN_PAYLOAD_KEYS.has(k.toLowerCase()) &&
			val !== undefined &&
			val !== null &&
			String(val).trim() !== ''
		) {
			throw new Error(
				`Không được truyền '${k}' vào payload của gpu_enqueue (tránh đóng băng URL/Token trong akunarch.db). Hãy cài đặt qua comfy_cloud_config rồi chỉ truyền target: 'remote'.`
			);
		}
	}
	const out = { ...payload };
	if (
		String(workerKind).toLowerCase() === 'comfyui' &&
		out.mode === 'comfy_workflow' &&
		out.target !== undefined &&
		out.target !== null
	) {
		const tgt = String(out.target).trim().toLowerCase();
		if (tgt !== 'local' && tgt !== 'remote') {
			throw new Error(
				"Trường 'target' của comfy_workflow chỉ chấp nhận 'local' hoặc 'remote' (không truyền URL hay Token vào payload)."
			);
		}
		out.target = tgt;
	}
	return out;
}

export async function gpuEnqueue(s, slug, workerKind, payload = {}) {
	let projectId = null;
	const body = sanitizeEnqueuePayload(workerKind, payload);
	if (slug) {
		projectId = (await projectGet(s, slug)).id;
		body.project_slug = slug;
	}
	return s.invoke('gpu_enqueue_job', { input: { project_id: projectId, worker_kind: workerKind, payload: body } });
}

export function gpuJobs(s, limit = 20) {
	return s.invoke('gpu_list_jobs', { limit });
}

export async function gpuGetJob(s, jobId) {
	try {
		const row = await s.invoke('gpu_get_job', { jobId });
		if (row) return row;
	} catch (err) {
		const msg = String(err?.message ?? err);
		// Nếu nhị phân akunarch.exe đang mở chưa Hot-Swap lệnh gpu_get_job thì lùi về gpu_list_jobs
		if (!msg.includes('gpu_get_job') && !msg.includes('unknown')) throw err;
	}
	const fallback = (await gpuJobs(s, 200)).find((j) => j.id === jobId);
	if (!fallback) throw new Error(`Không thấy job #${jobId}.`);
	return fallback;
}

export function gpuCancel(s, jobId) {
	return s.invoke('gpu_cancel_job', { jobId });
}

export function wrapMissingCloudIpc(err) {
	const msg = redactMcpSecrets(err?.message ?? err);
	const lower = msg.toLowerCase();
	const mentionsCloudCmd = CLOUD_IPC_COMMANDS.some((cmd) => lower.includes(cmd));
	const isUnknownCmd = lower.includes('not found') || lower.includes('unknown');
	if (mentionsCloudCmd && isUnknownCmd) {
		return new Error(
			'Bản akunarch.exe đang mở chưa có lệnh Trạm Mây Colab — cần trỏ AKUNARCH_EXE tới bản build mới hoặc thực hiện Hot-Swap .exe.'
		);
	}
	return new Error(msg);
}

export async function comfyCloudConfig(
	s,
	{ connection_input, target, remote_url, token, auto_shutdown, probe } = {}
) {
	const hasMutation =
		connection_input !== undefined ||
		target !== undefined ||
		remote_url !== undefined ||
		token !== undefined ||
		auto_shutdown !== undefined;

	let config;
	try {
		if (hasMutation) {
			const input = {};
			if (connection_input !== undefined) input.connection_input = connection_input;
			if (target !== undefined) input.target = target;
			if (remote_url !== undefined) input.remote_url = remote_url;
			if (token !== undefined) input.token = token;
			if (auto_shutdown !== undefined) input.auto_shutdown = auto_shutdown;
			config = await s.invoke('gpu_save_comfy_cloud_config', { input });
		} else {
			config = await s.invoke('gpu_get_comfy_cloud_config');
		}
		if (probe) {
			const probeRes = await s.invoke('gpu_probe_comfy_cloud');
			return { config, probe: probeRes };
		}
		return config;
	} catch (err) {
		throw wrapMissingCloudIpc(err);
	}
}

export async function comfyCloudShutdown(s, { reason = 'akunarch_mcp', force = false } = {}) {
	try {
		return await s.invoke('gpu_shutdown_comfy_cloud', { reason, force });
	} catch (err) {
		throw wrapMissingCloudIpc(err);
	}
}

const isRemoteComfy = (j) =>
	j?.worker_kind === 'comfyui' && j?.payload?.mode === 'comfy_workflow' && j?.payload?.target === 'remote';

/**
 * Đợt 2 · Phần C: tiến độ Trạm Mây + số dư (đọc `colab usage` tối đa 1 lần/60 giây) + việc chờ đẩy + kết quả chờ anh duyệt.
 * Không bao giờ trả token (app chỉ giữ token trong RAM).
 */
export async function comfyCloudStatus(s, { refresh = false } = {}) {
	try {
		const [progress, account, jobs] = await Promise.all([
			s.invoke('cloud_get_progress'),
			s.invoke('cloud_account_status', { force: Boolean(refresh) }),
			s.invoke('gpu_list_jobs', { limit: 200 })
		]);
		const remote = (jobs ?? []).filter(isRemoteComfy);
		const pick = (j) => ({
			id: j.id,
			prefix: j.payload?.prefix ?? '',
			image: j.payload?.image ?? '',
			project_slug: j.payload?.project_slug ?? '',
			output_path: j.output_path ?? ''
		});
		return {
			progress,
			account,
			waiting_to_push: remote.filter((j) => j.status === 'queued' && !(progress?.approved_job_ids ?? []).includes(j.id)).map(pick),
			awaiting_review: remote.filter((j) => j.status === 'completed' && j.payload?.cloud_review === 'pending').map(pick)
		};
	} catch (err) {
		throw wrapMissingCloudIpc(err);
	}
}

/**
 * Đẩy đúng các món đã chọn lên mây (việc TRELLIS.2 theo id và/hoặc tệp .glb cần nén KTX2).
 * Không có chế độ "đẩy tất cả": danh sách rỗng bị từ chối. `dry_run` trả bảng xác nhận + ước tính CU, chưa đẩy.
 */
export async function comfyCloudPushSelected(s, { job_ids = [], ktx2_paths = [], dry_run = false } = {}) {
	const ids = [...new Set((job_ids ?? []).map(Number))].filter((n) => Number.isInteger(n) && n > 0);
	const paths = [...new Set((ktx2_paths ?? []).map((p) => String(p).trim()).filter(Boolean))];
	if (ids.length === 0 && paths.length === 0) {
		throw new Error('Chưa chọn món nào — truyền job_ids (việc TRELLIS.2) hoặc ktx2_paths (.glb cần nén). Không có chế độ đẩy tất cả.');
	}
	try {
		return await s.invoke('cloud_push', {
			// Không có skip_drive_once: bỏ lưu Drive chỉ khi anh tự bấm "Chạy không lưu Drive" trong app.
			request: { job_ids: ids, ktx2_paths: paths, dry_run: Boolean(dry_run) }
		});
	} catch (err) {
		throw wrapMissingCloudIpc(err);
	}
}

/** Hỏi trạng thái tới khi job kết thúc hoặc quá hạn. Không bao giờ ném lỗi vì quá hạn. */
export async function pollUntilDone(
	fetchJob,
	{ intervalMs = 3000, timeoutMs = 1_800_000, sleep = (ms) => new Promise((r) => setTimeout(r, ms)), now = Date.now } = {}
) {
	const deadline = now() + timeoutMs;
	for (;;) {
		const job = await fetchJob();
		if (TERMINAL.has(job.status)) {
			return { status: job.status, output_path: job.output_path ?? '', error_log: job.error_log ?? '', vram_peak_mb: job.vram_peak_mb ?? 0 };
		}
		if (now() >= deadline) return { status: 'timeout', last_status: job.status, progress_pct: job.progress_pct ?? 0 };
		await sleep(intervalMs);
	}
}

export function gpuWait(s, jobId, timeoutSec = 1800) {
	return pollUntilDone(() => gpuGetJob(s, jobId), { timeoutMs: timeoutSec * 1000 });
}
