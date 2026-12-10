<script lang="ts">
	// Trạm Mây Colab trong Akunarch (Đợt 2 · Phần C): Anh chọn → Máy tự chạy → Anh duyệt.
	import { onMount } from 'svelte';
	import { listen } from '@tauri-apps/api/event';
	import { api, isTauriRuntime, mediaUrl } from '$lib/ipc';
	import type {
		CloudAccountStatus,
		CloudProgress,
		CloudPushRequest,
		ComfyCloudConfig,
		GpuJobRow,
		Ktx2Candidate,
		ProjectRecord,
		SaveComfyCloudConfigInput
	} from '$lib/types';
	import CloudPushDialog from './CloudPushDialog.svelte';
	import GlbReviewViewer from './GlbReviewViewer.svelte';

	interface Props {
		config: ComfyCloudConfig | null;
		jobs: GpuJobRow[];
		projects: ProjectRecord[];
		onConfigUpdated?: (cfg: ComfyCloudConfig) => void;
		onRefresh: () => Promise<void>;
		onNotify?: (message: string, isError?: boolean) => void;
	}

	let { config, jobs, projects, onConfigUpdated, onRefresh, onNotify }: Props = $props();

	const GPU_CHOICES = ['L4', 'G4', 'A100', 'H100'];
	const ACTIVE_STEPS_WITHOUT_ACTION = ['idle', 'released'];

	let progress = $state<CloudProgress | null>(null);
	let account = $state<CloudAccountStatus | null>(null);
	let saving = $state(false);
	let checking = $state(false);
	let stopping = $state(false);
	let dialogRequest = $state<CloudPushRequest | null>(null);
	let tickedJobs = $state<number[]>([]);
	let tickedGlbs = $state<string[]>([]);
	let ktx2Slug = $state('');
	let ktx2Candidates = $state<Ktx2Candidate[]>([]);
	let viewingJobId = $state<number | null>(null);
	let partNames = $state<Record<number, string>>({});
	let recastImages = $state<Record<number, string>>({});
	let recastSeeds = $state<Record<number, string>>({});
	let nowSec = $state(Date.now() / 1000);
	let ktx2DoneSeen = 0;

	const isRemote = (j: GpuJobRow) =>
		j.worker_kind === 'comfyui' && j.payload?.mode === 'comfy_workflow' && j.payload?.target === 'remote';
	const str = (v: unknown) => (typeof v === 'string' ? v : '');
	const fmt = (v: number) => v.toLocaleString('vi-VN', { maximumFractionDigits: 2 });

	// Danh sách riêng của Làn Colab (không bị giới hạn danh sách hàng đợi chung cắt mất); nạp lại khi hàng đợi đổi.
	let remoteJobs = $state<GpuJobRow[]>([]);
	let waitingJobs = $derived(remoteJobs.filter((j) => isRemote(j) && j.status === 'queued'));
	let reviewJobs = $derived(
		remoteJobs.filter((j) => isRemote(j) && j.status === 'completed' && j.payload?.cloud_review === 'pending')
	);

	async function reloadRemoteJobs() {
		if (!isTauriRuntime()) return;
		try {
			remoteJobs = await api.cloudListRemoteJobs();
		} catch {
			remoteJobs = jobs;
		}
	}

	$effect(() => {
		void jobs;
		void reloadRemoteJobs();
	});
	let approvedIds = $derived(new Set(progress?.approved_job_ids ?? []));
	let connectMode = $derived(config?.connect_mode === 'manual' ? 'manual' : 'ssh');
	let cloudOn = $derived(config?.target === 'remote');
	let busy = $derived(!!progress?.active);
	let ticking = $derived(tickedJobs.filter((id) => waitingJobs.some((j) => j.id === id && !approvedIds.has(id))));

	$effect(() => {
		const t = setInterval(() => (nowSec = Date.now() / 1000), 1000);
		return () => clearInterval(t);
	});

	onMount(() => {
		if (!isTauriRuntime()) return;
		let unlisten: (() => void) | null = null;
		let disposed = false;
		void api.cloudGetProgress().then((p) => (progress = p)).catch(() => {});
		void api.cloudAccountStatus(false).then((a) => (account = a)).catch(() => {});
		void listen<CloudProgress>('akunarch://cloud-progress', (ev) => {
			const prev = progress?.step;
			progress = ev.payload;
			if (prev !== ev.payload.step && ['ready', 'released', 'error', 'keep_alive'].includes(ev.payload.step)) {
				void onRefresh();
			}
			const done = ev.payload.ktx2_items.filter((i) => i.status === 'done').length;
			if (done > ktx2DoneSeen && ktx2Slug) void loadKtx2(ktx2Slug, false);
			ktx2DoneSeen = done;
		})
			.then((u) => (disposed ? u() : (unlisten = u)))
			.catch(() => {});
		return () => {
			disposed = true;
			unlisten?.();
		};
	});

	async function saveConfig(input: SaveComfyCloudConfigInput) {
		if (!isTauriRuntime()) return;
		saving = true;
		try {
			const saved = await api.gpuSaveComfyCloudConfig(input);
			onConfigUpdated?.(saved);
		} catch (err) {
			onNotify?.(err instanceof Error ? err.message : String(err), true);
		} finally {
			saving = false;
		}
	}

	function toggleGpu(g: string, on: boolean) {
		const cur = config?.gpus ?? ['L4', 'G4'];
		const next = on ? [...cur.filter((x) => x !== g), g] : cur.filter((x) => x !== g);
		void saveConfig({ gpus: GPU_CHOICES.filter((x) => next.includes(x)) });
	}

	function numInput(ev: Event): number {
		return Number((ev.currentTarget as HTMLInputElement).value);
	}

	async function checkAccount() {
		checking = true;
		try {
			account = await api.cloudAccountStatus(true);
			if (account.error) onNotify?.(account.error, true);
		} catch (err) {
			onNotify?.(err instanceof Error ? err.message : String(err), true);
		} finally {
			checking = false;
		}
	}

	function toggleTick(list: 'jobs' | 'glbs', key: number | string, on: boolean) {
		if (list === 'jobs') {
			tickedJobs = on ? [...tickedJobs, key as number] : tickedJobs.filter((x) => x !== key);
		} else {
			tickedGlbs = on ? [...tickedGlbs, key as string] : tickedGlbs.filter((x) => x !== key);
		}
	}

	function openPush(req: CloudPushRequest) {
		dialogRequest = req;
	}

	function onPushed() {
		dialogRequest = null;
		tickedJobs = [];
		tickedGlbs = [];
		onNotify?.('Đã đẩy lên mây — máy tự lo phần còn lại, xong thì kết quả về đây chờ anh duyệt.');
		void onRefresh();
	}

	async function retry(skipDrive = false) {
		if (!progress) return;
		try {
			await api.cloudPush({
				job_ids: progress.last_job_ids,
				ktx2_paths: progress.last_ktx2_paths,
				skip_drive_once: skipDrive
			});
		} catch (err) {
			onNotify?.(err instanceof Error ? err.message : String(err), true);
		}
	}

	async function stopNow() {
		stopping = true;
		try {
			const res = await api.cloudStop('akunarch_user_stop');
			onNotify?.(res.message, !res.ok);
			await onRefresh();
		} catch (err) {
			onNotify?.(err instanceof Error ? err.message : String(err), true);
		} finally {
			stopping = false;
		}
	}

	async function ackDrive() {
		try {
			await api.cloudDriveConsentAck();
		} catch (err) {
			onNotify?.(err instanceof Error ? err.message : String(err), true);
		}
	}

	async function dismiss() {
		await api.cloudDismiss().catch(() => {});
		progress = await api.cloudGetProgress().catch(() => progress);
	}

	async function loadKtx2(slug: string, resetTicks = true) {
		ktx2Slug = slug;
		if (resetTicks) tickedGlbs = [];
		if (!slug) {
			ktx2Candidates = [];
			return;
		}
		try {
			ktx2Candidates = await api.cloudListKtx2Candidates(slug);
		} catch (err) {
			ktx2Candidates = [];
			onNotify?.(err instanceof Error ? err.message : String(err), true);
		}
	}

	async function approve(j: GpuJobRow) {
		const name = (partNames[j.id] ?? str(j.payload?.prefix)).trim() || undefined;
		try {
			const res = await api.cloudReviewApprove(j.id, name, false);
			onNotify?.(`✅ Đã gắn vào công trình: ${res.part_path}`);
		} catch (err) {
			const msg = err instanceof Error ? err.message : String(err);
			if (msg.includes('ghi đè') && window.confirm(`${msg}\n\nGhi đè (bản cũ cất vào parts/_history/)?`)) {
				try {
					const res = await api.cloudReviewApprove(j.id, name, true);
					onNotify?.(`✅ Đã gắn (bản cũ ở ${res.archived_previous ?? 'parts/_history/'}): ${res.part_path}`);
				} catch (err2) {
					onNotify?.(err2 instanceof Error ? err2.message : String(err2), true);
				}
			} else {
				onNotify?.(msg, true);
			}
		}
		if (viewingJobId === j.id) viewingJobId = null;
		await onRefresh();
	}

	async function recast(j: GpuJobRow) {
		const img = (recastImages[j.id] ?? '').trim() || undefined;
		const seedRaw = (recastSeeds[j.id] ?? '').trim();
		const seed = seedRaw ? Number(seedRaw) : undefined;
		if (seed !== undefined && (!Number.isInteger(seed) || seed < 0)) {
			onNotify?.('Seed phải là số nguyên không âm (để trống = seed ngẫu nhiên).', true);
			return;
		}
		try {
			const row = await api.cloudReviewRecast(j.id, img, seed);
			onNotify?.(`↩️ Đã xếp việc đúc lại #${row.id} — tick rồi bấm đẩy khi anh sẵn sàng.`);
			if (viewingJobId === j.id) viewingJobId = null;
			await onRefresh();
		} catch (err) {
			onNotify?.(err instanceof Error ? err.message : String(err), true);
		}
	}

	function countdown(until: number | null | undefined): string {
		if (!until) return '';
		const s = Math.max(0, Math.round(until - nowSec));
		return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
	}
</script>

<div class="cloud-station" data-testid="cloud-station-panel">
	<!-- 1. Cài đặt mây (thiết lập 1 lần) -->
	<div class="settings">
		<div class="row">
			<span class="lbl">Cách nối mây:</span>
			<label class="chk-inline">
				<input
					type="radio"
					name="cloud-connect"
					checked={connectMode === 'ssh'}
					disabled={saving || busy}
					onchange={() => saveConfig({ connect_mode: 'ssh' })}
				/>
				<span>Tự động (SSH)</span>
			</label>
			<label class="chk-inline">
				<input
					type="radio"
					name="cloud-connect"
					checked={connectMode === 'manual'}
					disabled={saving || busy}
					onchange={() => saveConfig({ connect_mode: 'manual' })}
				/>
				<span>Dán tay URL#Token</span>
			</label>
		</div>
		<div class="row">
			<span class="lbl">Card cho phép:</span>
			{#each GPU_CHOICES as g (g)}
				<label class="chk-inline">
					<input
						type="checkbox"
						checked={(config?.gpus ?? ['L4', 'G4']).includes(g)}
						disabled={saving || busy}
						onchange={(e) => toggleGpu(g, (e.currentTarget as HTMLInputElement).checked)}
					/>
					<span>{g}</span>
				</label>
			{/each}
		</div>
		<div class="row">
			<label class="chk-inline">
				<span>Trần chi mỗi lượt</span>
				<input
					type="number"
					class="input num"
					min="0.1"
					max="100"
					step="0.1"
					value={config?.budget_cu ?? 2}
					disabled={saving}
					onchange={(e) => saveConfig({ budget_cu: numInput(e) })}
				/>
				<span>CU</span>
			</label>
			<label class="chk-inline" title="0 = trả máy ngay khi tải xong; máy rảnh tốn ~0,04 CU/phút">
				<span>Giữ máy chờ duyệt</span>
				<input
					type="number"
					class="input num"
					min="0"
					max="14"
					step="1"
					value={config?.keep_alive_min ?? 0}
					disabled={saving}
					onchange={(e) => saveConfig({ keep_alive_min: numInput(e) })}
				/>
				<span>phút</span>
			</label>
		</div>
		<div class="row">
			<label class="chk-inline">
				<input
					type="checkbox"
					checked={config?.require_drive ?? true}
					disabled={saving}
					onchange={(e) => saveConfig({ require_drive: (e.currentTarget as HTMLInputElement).checked })}
				/>
				<span>Bắt buộc lưu Google Drive</span>
			</label>
			<label class="chk-inline">
				<span>Chờ anh cho phép tối đa</span>
				<input
					type="number"
					class="input num"
					min="1"
					max="30"
					value={config?.drive_consent_timeout_min ?? 5}
					disabled={saving}
					onchange={(e) => saveConfig({ drive_consent_timeout_min: numInput(e) })}
				/>
				<span>phút</span>
			</label>
		</div>
		{#if connectMode === 'ssh'}
			<div class="row">
				<span class="lbl">Python colab-cli:</span>
				<input
					type="text"
					class="input mono py"
					placeholder="(tự dò google-colab-cli)"
					value={config?.python_path ?? ''}
					disabled={saving}
					onchange={(e) => saveConfig({ python_path: (e.currentTarget as HTMLInputElement).value })}
				/>
			</div>
		{/if}
		<div class="row" data-testid="cloud-account-row">
			<span>
				Số dư hiện có: <strong>{account?.balance_cu != null ? `${fmt(account.balance_cu)} CU` : '—'}</strong>
				· Phiên đang mở: {account ? account.sessions_count : '—'}
				{#if account?.lock?.held_by_other_app}· ⏳ Mây đang được {account.lock.owner} dùng{/if}
				{#if account?.usage_cached}<span class="muted"> (đọc lại tối đa 1 lần/60 giây)</span>{/if}
			</span>
			<button type="button" class="btn btn-sm" disabled={checking} onclick={checkAccount}>
				{checking ? '…' : '↻ Kiểm tra'}
			</button>
		</div>
	</div>

	<!-- 2. Tiến độ lượt đang chạy -->
	{#if progress && !(progress.step === 'idle' && !progress.active)}
		<div class="progress {progress.action_required ? 'ask' : ''}" data-testid="cloud-progress">
			<div class="msg">{progress.message}</div>
			{#if progress.total_gib}
				<div class="bar"><div style="width: {Math.min(100, ((progress.done_gib ?? 0) / progress.total_gib) * 100)}%"></div></div>
			{/if}
			{#if progress.step === 'backoff' && progress.backoff_until_unix}
				<div class="muted">Thử lại sau {countdown(progress.backoff_until_unix)}</div>
			{/if}
			{#if progress.drive_consent_url}
				<div class="row">
					<button type="button" class="btn btn-sm btn-cyan" data-testid="cloud-open-drive-consent" onclick={() => api.cloudOpenDriveConsent()}>
						🔑 Mở trang cho phép Drive
					</button>
					<button type="button" class="btn btn-sm btn-cyan" data-testid="cloud-drive-consent-ack" onclick={ackDrive}>
						✅ Em đã bấm Cho phép
					</button>
					<span class="muted">còn {countdown(progress.drive_deadline_unix)}</span>
				</div>
			{/if}
			{#if progress.gpu_started_unix}
				<div class="muted">
					{progress.accelerator ?? 'GPU'} · tạm tính {fmt(progress.provisional_cu)} / trần {fmt(progress.budget_cu)} CU
					{#if progress.keep_alive_until_unix}· giữ máy còn {countdown(progress.keep_alive_until_unix)}{/if}
				</div>
			{/if}
			{#each progress.ktx2_items as k (k.path)}
				<div class="muted">📦 {k.name}: {k.message}</div>
			{/each}
			<div class="row">
				{#if progress.action_required === 'no_gpu'}
					<button type="button" class="btn btn-sm btn-cyan" onclick={() => retry(false)}>Thử lại</button>
					<span class="muted">hoặc đổi danh sách card ở trên rồi Thử lại</span>
				{:else if progress.action_required === 'drive_consent_timeout'}
					<button type="button" class="btn btn-sm btn-cyan" onclick={() => retry(false)}>Thử lại</button>
					<button type="button" class="btn btn-sm" onclick={() => retry(true)}>Chạy không lưu Drive</button>
				{:else if progress.action_required === 'locked'}
					<button type="button" class="btn btn-sm btn-cyan" onclick={() => retry(false)}>Thử lại</button>
				{:else if progress.action_required === 'budget_exceeded'}
					<button type="button" class="btn btn-sm btn-cyan" onclick={() => api.cloudContinueOverBudget(1)}>Chạy tiếp (+1 CU)</button>
				{/if}
				{#if progress.active}
					<button type="button" class="btn btn-sm" data-testid="cloud-stop-btn" disabled={stopping} onclick={stopNow}>
						⏹ Dừng & trả máy ngay
					</button>
				{:else if ACTIVE_STEPS_WITHOUT_ACTION.includes(progress.step) || progress.action_required}
					<button type="button" class="btn btn-sm btn-ghost" onclick={dismiss}>✕ Ẩn</button>
				{/if}
			</div>
		</div>
	{/if}

	<!-- 3. Đúc mảnh 3D TRELLIS.2: anh tick món muốn đúc -->
	<div class="block">
		<div class="block-title">🗿 Việc TRELLIS.2 chờ đẩy ({waitingJobs.length})</div>
		{#if waitingJobs.length === 0}
			<div class="muted">Chưa có việc comfy_workflow nào xếp cho Làn Colab (xếp ở khung bên phải, Đích thực thi = ☁️ Làn Colab).</div>
		{:else}
			<div class="job-grid">
				{#each waitingJobs as j (j.id)}
					{@const img = str(j.payload?.image)}
					<label class="job-tile {approvedIds.has(j.id) ? 'sent' : ''}" data-testid="cloud-trellis-item">
						<input
							type="checkbox"
							checked={tickedJobs.includes(j.id)}
							disabled={approvedIds.has(j.id)}
							onchange={(e) => toggleTick('jobs', j.id, (e.currentTarget as HTMLInputElement).checked)}
						/>
						{#if img}
							<img class="thumb" src={mediaUrl(img)} alt="ảnh nền trắng #{j.id}" loading="lazy" onerror={(e) => ((e.currentTarget as HTMLImageElement).style.visibility = 'hidden')} />
						{:else}
							<div class="thumb empty">không ảnh</div>
						{/if}
						<span class="mono">#{j.id} {str(j.payload?.prefix)}</span>
						<span class="muted">{str(j.payload?.project_slug) || 'chưa gắn dự án'}{approvedIds.has(j.id) ? ' · đã đẩy' : ''}</span>
					</label>
				{/each}
			</div>
		{/if}
		<button
			type="button"
			class="btn btn-sm btn-cyan"
			data-testid="cloud-push-trellis-btn"
			disabled={!cloudOn || stopping || ticking.length === 0}
			title={cloudOn ? '' : 'Chuyển sang ☁️ Trạm mây Colab trước'}
			onclick={() => openPush({ job_ids: ticking })}
		>
			☁️ Đẩy {ticking.length} món lên mây
		</button>
	</div>

	<!-- 4. Kết quả về chờ duyệt -->
	{#if reviewJobs.length > 0}
		<div class="block">
			<div class="block-title">🔍 Kết quả chờ anh duyệt ({reviewJobs.length})</div>
			{#each reviewJobs as j (j.id)}
				<div class="review" data-testid="cloud-review-item">
					<div class="row">
						{#if str(j.payload?.image)}
							<img class="thumb" src={mediaUrl(str(j.payload?.image))} alt="ảnh gốc #{j.id}" loading="lazy" />
						{/if}
						<span class="mono">#{j.id} {str(j.payload?.prefix)} → {str(j.payload?.project_slug) || 'chưa gắn dự án'}</span>
						<button type="button" class="btn btn-sm" onclick={() => (viewingJobId = viewingJobId === j.id ? null : j.id)}>
							{viewingJobId === j.id ? 'Đóng khung xoay' : '🔄 Xoay coi 4 góc'}
						</button>
					</div>
					{#if viewingJobId === j.id}
						<GlbReviewViewer path={j.output_path} cacheKey={j.updated_at} />
					{/if}
					<div class="row">
						<input
							type="text"
							class="input mono"
							placeholder="tên chi tiết trong parts/"
							value={partNames[j.id] ?? str(j.payload?.prefix)}
							oninput={(e) => (partNames = { ...partNames, [j.id]: (e.currentTarget as HTMLInputElement).value })}
						/>
						<button type="button" class="btn btn-sm btn-brass" data-testid="cloud-review-approve" onclick={() => approve(j)}>
							✅ Gắn vào công trình
						</button>
					</div>
					<div class="row">
						<input
							type="text"
							class="input mono"
							placeholder="ảnh mới (để trống = giữ ảnh cũ)"
							value={recastImages[j.id] ?? ''}
							oninput={(e) => (recastImages = { ...recastImages, [j.id]: (e.currentTarget as HTMLInputElement).value })}
						/>
						<input
							type="text"
							class="input mono num"
							placeholder="seed"
							value={recastSeeds[j.id] ?? ''}
							oninput={(e) => (recastSeeds = { ...recastSeeds, [j.id]: (e.currentTarget as HTMLInputElement).value })}
						/>
						<button type="button" class="btn btn-sm" data-testid="cloud-review-recast" onclick={() => recast(j)}>↩️ Đúc lại</button>
					</div>
				</div>
			{/each}
		</div>
	{/if}

	<!-- 5. Nén nhẹ KTX2 trên mây cho .glb đã tick (bản JPEG giữ ở _master/) -->
	<div class="block">
		<div class="block-title">📦 Nén KTX2 trên mây</div>
		<select class="select" value={ktx2Slug} onchange={(e) => loadKtx2((e.currentTarget as HTMLSelectElement).value)}>
			<option value="">— Chọn dự án —</option>
			{#each projects as p (p.id)}
				<option value={p.slug}>{p.title} ({p.slug})</option>
			{/each}
		</select>
		{#each ktx2Candidates as c (c.path)}
			<label class="chk-inline ktx2-row" data-testid="cloud-ktx2-item">
				<input
					type="checkbox"
					checked={tickedGlbs.includes(c.path)}
					disabled={c.uses_ktx2 !== false}
					onchange={(e) => toggleTick('glbs', c.path, (e.currentTarget as HTMLInputElement).checked)}
				/>
				<span class="mono">{c.rel_path}</span>
				<span class="muted">{fmt(c.size_mb)} MB · {c.uses_ktx2 ? 'đã nén KTX2' : c.uses_ktx2 === false ? 'JPEG' : 'không đọc được'}{c.has_master ? ' · có _master' : ''}</span>
			</label>
		{/each}
		<div class="muted">Nén chỉ khi anh tự tick, cuối đợt. Bản JPEG gốc cất ở _master/ (không bị đè).</div>
		<button
			type="button"
			class="btn btn-sm btn-cyan"
			data-testid="cloud-push-ktx2-btn"
			disabled={!cloudOn || stopping || tickedGlbs.length === 0}
			onclick={() => openPush({ ktx2_paths: tickedGlbs })}
		>
			📦 Nén {tickedGlbs.length} tệp trên mây
		</button>
	</div>
</div>

{#if dialogRequest}
	<CloudPushDialog request={dialogRequest} onClose={() => (dialogRequest = null)} {onPushed} {onNotify} />
{/if}

<style>
	.cloud-station {
		display: flex;
		flex-direction: column;
		gap: 10px;
		margin-top: 10px;
		font-size: 12px;
	}
	.settings,
	.block,
	.progress {
		display: flex;
		flex-direction: column;
		gap: 6px;
		padding: 9px;
		border-radius: var(--radius-sm);
		background: var(--obs-base);
		border: 1px solid var(--brass-line);
	}
	.progress.ask {
		border-color: #fab005;
	}
	.row {
		display: flex;
		gap: 8px;
		align-items: center;
		flex-wrap: wrap;
	}
	.lbl {
		color: var(--text-secondary);
	}
	.chk-inline {
		display: inline-flex;
		align-items: center;
		gap: 5px;
		color: var(--text-secondary);
	}
	.input.num {
		width: 64px;
	}
	.input.py {
		flex: 1;
		font-size: 11px;
	}
	.block-title {
		font-weight: 600;
	}
	.muted {
		color: var(--text-muted);
		font-size: 11.5px;
	}
	.msg {
		font-weight: 600;
	}
	.bar {
		height: 6px;
		border-radius: 999px;
		background: #080a10;
		overflow: hidden;
	}
	.bar > div {
		height: 100%;
		background: linear-gradient(90deg, #1098ad, #3bc9db);
	}
	.job-grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
		gap: 6px;
	}
	.job-tile {
		display: flex;
		flex-direction: column;
		gap: 3px;
		padding: 6px;
		border-radius: var(--radius-sm);
		border: 1px solid rgba(255, 255, 255, 0.08);
		cursor: pointer;
	}
	.job-tile.sent {
		opacity: 0.6;
	}
	.thumb {
		width: 100%;
		max-width: 110px;
		height: 72px;
		object-fit: contain;
		background: #fff;
		border-radius: 4px;
	}
	.review .thumb {
		width: 56px;
		height: 42px;
	}
	.thumb.empty {
		display: flex;
		align-items: center;
		justify-content: center;
		color: #666;
		font-size: 11px;
	}
	.review {
		display: flex;
		flex-direction: column;
		gap: 6px;
		padding: 6px 0;
		border-top: 1px solid rgba(255, 255, 255, 0.06);
	}
	.ktx2-row {
		flex-wrap: wrap;
	}
</style>
