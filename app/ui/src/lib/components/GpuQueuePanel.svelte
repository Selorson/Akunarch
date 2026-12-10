<script lang="ts">
	import { api, isTauriRuntime } from '$lib/ipc';
	import type {
		ComfyCloudConfig,
		ComfyCloudProbeResult,
		GpuJobRow,
		HardwareStackReport,
		ProjectRecord
	} from '$lib/types';
	import CloudStationPanel from './CloudStationPanel.svelte';

	const DEFAULT_TRELLIS_WORKFLOW =
		'E:\\Akunarch\\bin\\comfy_workflows\\trellis2_image_to_glb.api.json';

	interface Props {
		hardware: HardwareStackReport | null;
		comfyCloudConfig?: ComfyCloudConfig | null;
		jobs: GpuJobRow[];
		projects: ProjectRecord[];
		onRefresh: () => Promise<void>;
		onReleaseVram: () => Promise<void>;
		onEnqueueJob: (
			projectId: number | null,
			workerKind: string,
			payload: Record<string, unknown>
		) => Promise<void>;
		onCancelJob: (jobId: number) => Promise<void>;
		onComfyCloudConfigUpdated?: (cfg: ComfyCloudConfig) => void;
		onNotify?: (message: string, isError?: boolean) => void;
	}

	let {
		hardware,
		comfyCloudConfig = null,
		jobs,
		projects,
		onRefresh,
		onReleaseVram,
		onEnqueueJob,
		onCancelJob,
		onComfyCloudConfigUpdated,
		onNotify
	}: Props = $props();

	let selectedWorker = $state('hunyuan3d');
	let selectedMode = $state('probe');
	let selectedProjectId = $state<number | null>(null);
	let workflowPathDraft = $state(DEFAULT_TRELLIS_WORKFLOW);
	let workflowImageDraft = $state('');
	let workflowPrefixDraft = $state('');
	let dispatchComfyTarget = $state<'local' | 'remote'>('local');
	let busy = $state(false);

	let remoteUrlDraft = $state('');
	let lastSyncedBackendUrl = $state<string | null>(null);
	let lastSyncedBackendTarget = $state<string | null>(null);
	let cloudBusy = $state(false);
	let probeResult = $state<ComfyCloudProbeResult | null>(null);

	$effect(() => {
		const cfgUrl = comfyCloudConfig?.remote_url ?? '';
		if (cfgUrl !== lastSyncedBackendUrl) {
			lastSyncedBackendUrl = cfgUrl;
			remoteUrlDraft = cfgUrl;
		}
		const cfgTarget = comfyCloudConfig?.target ?? 'local';
		if (cfgTarget !== lastSyncedBackendTarget) {
			lastSyncedBackendTarget = cfgTarget;
			dispatchComfyTarget = cfgTarget === 'remote' ? 'remote' : 'local';
		}
	});

	let remoteLaneBusy = $derived.by(() => {
		if (
			hardware?.remote_mutex_locked ||
			(hardware?.remote_running_count ?? 0) > 0 ||
			(hardware?.remote_queued_count ?? 0) > 0
		) {
			return true;
		}
		return jobs.some(
			(j) =>
				(j.status === 'running' || j.status === 'queued') &&
				j.worker_kind === 'comfyui' &&
				j.payload?.mode === 'comfy_workflow' &&
				j.payload?.target === 'remote'
		);
	});

	let savedRemoteUrl = $derived((comfyCloudConfig?.remote_url ?? '').trim());
	let manualConnect = $derived(comfyCloudConfig?.connect_mode === 'manual');

	let vramPct = $derived.by(() => {
		if (!hardware || hardware.vram.total_mb <= 0) return 0;
		return Math.min(100, Math.round((hardware.vram.used_mb / hardware.vram.total_mb) * 100));
	});
	// B2: thanh kép — phần của Akunarch (đồng) và phần nền Windows & app khác (xám)
	let appPct = $derived.by(() => {
		if (!hardware || hardware.vram.total_mb <= 0 || !hardware.vram.app_vram_available) return 0;
		return Math.min(vramPct, ((hardware.vram.app_used_mb ?? 0) / hardware.vram.total_mb) * 100);
	});

	let availableModes = $derived.by(() => {
		if (selectedWorker === 'hunyuan3d') {
			return [
				{ value: 'probe', label: 'probe (Kiểm định khóa GPU & đo VRAM)' },
				{ value: 'sculpt_concept', label: 'sculpt_concept (Đúc .glb từ Ảnh Concept Dự Án fp16)' },
				{
					value: 'sculpt_hero_parts',
					label: 'sculpt_hero_parts (sculpt_hero_parts_gpu.py · Kho 47 Mesh)'
				}
			];
		}
		if (selectedWorker === 'blender') {
			return [
				{ value: 'probe', label: 'probe (Kiểm định khóa GPU & đo VRAM)' },
				{
					value: 'assemble_glb',
					label: 'assemble_glb (Lắp Đế + Nướng Cycles OptiX AO + Draco .glb)'
				},
				{
					value: 'assemble_mechanism_glb',
					label: 'assemble_mechanism_glb (Dựng Bản Cơ Khí + Animation .glb)'
				},
				{
					value: 'render_preview_card',
					label: 'render_preview_card (Render Ảnh Xem Trước 1920×1080 .png)'
				},
				{
					value: 'render_intro_mp4',
					label: 'render_intro_mp4 (Render Phim Intro Xoay Sa Bàn .mp4)'
				},
				{
					value: 'sidecar_version',
					label: 'sidecar_version (Gọi blender.exe --version)'
				}
			];
		}
		if (selectedWorker === 'comfyui') {
			return [
				{ value: 'probe', label: 'probe (Kiểm định khóa GPU & cổng nội bộ :8187)' },
				{ value: 'sidecar_version', label: 'sidecar_version (Kiểm tra ComfyUI Python .venv)' },
				{
					value: 'comfy_workflow',
					label: 'comfy_workflow (Chạy workflow .api.json · Máy nhà hoặc Colab)'
				}
			];
		}
		if (selectedWorker === 'materialcraft') {
			return [
				{ value: 'sidecar_version', label: 'sidecar_version (Gọi materialcraft-cli --version)' },
				{ value: 'pbr_pack', label: 'pbr_pack (Nướng bộ bản đồ PBR 2K CPU SIMD)' },
				{ value: 'probe', label: 'probe (Kiểm định hàng đợi)' }
			];
		}
		if (selectedWorker === 'worldgen') {
			return [
				{
					value: 'image_to_splat',
					label: 'image_to_splat (Chuyển Ảnh BYOA sang Gaussian Splat .ply 3DGS)'
				},
				{ value: 'probe', label: 'probe (Kiểm định khóa GPU & đo VRAM)' }
			];
		}
		if (selectedWorker === 'tts') {
			return [
				{
					value: 'tts_synthesize',
					label: 'tts_synthesize (Lồng tiếng Kịch bản VN: VieNeu-TTS VI + OmniVoice EN)'
				},
				{ value: 'probe', label: 'probe (Kiểm định khóa GPU & đo VRAM)' }
			];
		}
		if (selectedWorker === 'effectcraft') {
			return [
				{
					value: 'effectcraft_overlay',
					label: 'effectcraft_overlay (Kết xuất lớp phủ Cổ ngữ / VFX RGBA 1080p)'
				},
				{ value: 'sidecar_version', label: 'sidecar_version (Gọi effectcraft-cli --version)' }
			];
		}
		if (selectedWorker === 'filmcraft') {
			return [
				{
					value: 'cinema_render_pipeline',
					label: 'cinema_render_pipeline (Dây chuyền Điện Ảnh VFX + Phụ đề + -14 LUFS .mp4)'
				},
				{ value: 'sidecar_version', label: 'sidecar_version (Gọi filmcraft-cli --version)' }
			];
		}
		if (selectedWorker === 'toneforge') {
			return [
				{
					value: 'toneforge_master',
					label: 'toneforge_master (Mastering chuẩn -14.0 LUFS / -1.0 dBTP)'
				},
				{ value: 'sidecar_version', label: 'sidecar_version (Gọi akunarch-audio-cli --version)' }
			];
		}
		return [
			{ value: 'probe', label: 'probe (Kiểm định khóa GPU & đo VRAM)' },
			{ value: 'sidecar_version', label: 'sidecar_version (Gọi binary --version)' }
		];
	});

	$effect(() => {
		if (!availableModes.some((m) => m.value === selectedMode)) {
			selectedMode = availableModes[0].value;
		}
	});

	function reportNotice(msg: string, isError = false) {
		onNotify?.(msg, isError);
	}

	function applySavedConfig(saved: ComfyCloudConfig) {
		lastSyncedBackendUrl = saved.remote_url;
		lastSyncedBackendTarget = saved.target;
		remoteUrlDraft = saved.remote_url;
		dispatchComfyTarget = saved.target === 'remote' ? 'remote' : 'local';
		onComfyCloudConfigUpdated?.(saved);
	}

	async function saveOneClickConnection(raw: string) {
		const trimmed = raw.trim();
		if (!trimmed) return;
		const hashIdx = trimmed.indexOf('#');
		const urlPreview = (hashIdx >= 0 ? trimmed.slice(0, hashIdx) : trimmed).trim().replace(/\/+$/, '');
		// Chỉ cập nhật trước ô input nếu phần đầu thực sự là URL http/https (tuyệt đối không gán chuỗi khóa trần lên DOM!)
		if (/^https?:\/\//i.test(urlPreview)) {
			remoteUrlDraft = urlPreview;
		}
		if (!isTauriRuntime()) return;
		cloudBusy = true;
		probeResult = null;
		try {
			const saved = await api.gpuSaveComfyCloudConfig({
				connection_input: trimmed,
				target: 'remote'
			});
			applySavedConfig(saved);
			const isCf = saved.remote_url.toLowerCase().includes('trycloudflare.com');
			if (isCf && !saved.has_token) {
				reportNotice(
					'Đã lưu URL nhưng thiếu khóa bảo mật sau dấu # — hãy bấm Chép dòng kết nối (URL#Token) trên Colab rồi dán lại.',
					true
				);
			} else {
				reportNotice(
					saved.has_token
						? `Đã lưu Trạm Mây Colab và khóa bảo mật (${saved.token_preview}).`
						: 'Đã lưu địa chỉ kết nối từ xa.'
				);
			}
		} catch (err) {
			reportNotice(err instanceof Error ? err.message : String(err), true);
		} finally {
			cloudBusy = false;
		}
	}

	async function handlePasteClipboard() {
		try {
			const clip = await navigator.clipboard.readText();
			if (!clip || !clip.trim()) {
				reportNotice('Khay nhớ tạm đang trống — hãy bấm Chép dòng kết nối trên Colab trước.', true);
				return;
			}
			await saveOneClickConnection(clip);
		} catch (err) {
			reportNotice(
				err instanceof Error ? err.message : 'Không đọc được khay nhớ tạm; hãy nhấn Ctrl+V vào ô URL.',
				true
			);
		}
	}

	function handleUrlInputPaste(ev: ClipboardEvent) {
		const pasted = ev.clipboardData?.getData('text') ?? '';
		if (pasted.includes('#') || !/^https?:\/\//i.test(pasted.trim())) {
			ev.preventDefault();
			void saveOneClickConnection(pasted);
		}
	}

	async function handleSwitchCloudTarget(nextTarget: 'local' | 'remote') {
		if (!isTauriRuntime()) {
			dispatchComfyTarget = nextTarget;
			return;
		}
		cloudBusy = true;
		try {
			if (nextTarget === 'local') {
				const saved = await api.gpuSaveComfyCloudConfig({ target: 'local' });
				applySavedConfig(saved);
				reportNotice('Đã chuyển ComfyUI về máy nhà (:8187).');
				return;
			}
			const draft = remoteUrlDraft.trim();
			const saved = await api.gpuSaveComfyCloudConfig(
				draft && draft !== savedRemoteUrl
					? { connection_input: draft, target: 'remote' }
					: { target: 'remote' }
			);
			applySavedConfig(saved);
			reportNotice('Đã chuyển ComfyUI sang Làn Remote Colab (0% chặn chéo máy nhà).');
		} catch (err) {
			reportNotice(err instanceof Error ? err.message : String(err), true);
		} finally {
			cloudBusy = false;
		}
	}

	async function handleSaveCloudUrl() {
		const raw = remoteUrlDraft.trim();
		if (raw.includes('#')) {
			await saveOneClickConnection(raw);
			return;
		}
		if (!isTauriRuntime()) return;
		cloudBusy = true;
		probeResult = null;
		try {
			const saved = await api.gpuSaveComfyCloudConfig({
				remote_url: raw,
				target: raw ? (comfyCloudConfig?.target === 'remote' ? 'remote' : 'local') : 'local'
			});
			applySavedConfig(saved);
			const isCf = saved.remote_url.toLowerCase().includes('trycloudflare.com');
			if (raw && isCf && !saved.has_token) {
				reportNotice(
					'Đã lưu địa chỉ mới và xóa khóa cũ; đường dẫn trycloudflare.com cần dán đủ dòng URL#Token để chạy.',
					true
				);
			} else {
				reportNotice(raw ? 'Đã lưu địa chỉ Trạm Mây Colab.' : 'Đã xóa địa chỉ và khóa Trạm Mây.');
			}
		} catch (err) {
			reportNotice(err instanceof Error ? err.message : String(err), true);
		} finally {
			cloudBusy = false;
		}
	}

	async function handleClearCloudToken() {
		if (!isTauriRuntime()) return;
		cloudBusy = true;
		probeResult = null;
		try {
			const saved = await api.gpuSaveComfyCloudConfig({
				target: 'local',
				token: ''
			});
			applySavedConfig(saved);
			reportNotice('Đã xóa khóa bảo mật đã lưu và chuyển về Máy nhà.');
		} catch (err) {
			reportNotice(err instanceof Error ? err.message : String(err), true);
		} finally {
			cloudBusy = false;
		}
	}

	async function handleToggleAutoShutdown(ev: Event) {
		const checked = (ev.currentTarget as HTMLInputElement).checked;
		if (!isTauriRuntime()) return;
		cloudBusy = true;
		try {
			const saved = await api.gpuSaveComfyCloudConfig({ auto_shutdown: checked });
			applySavedConfig(saved);
		} catch (err) {
			reportNotice(err instanceof Error ? err.message : String(err), true);
		} finally {
			cloudBusy = false;
		}
	}

	async function handleProbeCloud() {
		if (!isTauriRuntime()) return;
		cloudBusy = true;
		try {
			const draft = remoteUrlDraft.trim();
			if (draft && draft !== savedRemoteUrl) {
				const saved = await api.gpuSaveComfyCloudConfig(
					draft.includes('#')
						? { connection_input: draft, target: 'remote' }
						: { remote_url: draft }
				);
				applySavedConfig(saved);
			}
			const res = await api.gpuProbeComfyCloud();
			probeResult = res;
			reportNotice(res.message, !res.reachable);
		} catch (err) {
			probeResult = null;
			reportNotice(err instanceof Error ? err.message : String(err), true);
		} finally {
			cloudBusy = false;
		}
	}

	async function handleShutdownCloudNow() {
		if (!isTauriRuntime()) return;
		cloudBusy = true;
		try {
			const res = await api.gpuShutdownComfyCloud('akunarch_manual', false);
			probeResult = null;
			reportNotice(res.message, !res.ok);
		} catch (err) {
			reportNotice(err instanceof Error ? err.message : String(err), true);
		} finally {
			cloudBusy = false;
		}
	}

	async function handleDispatch() {
		busy = true;
		try {
			if (selectedWorker === 'comfyui' && selectedMode === 'comfy_workflow') {
				const wf = workflowPathDraft.trim();
				if (!wf) {
					reportNotice('Hãy điền đường dẫn tệp workflow .api.json trước khi xếp hàng đợi.', true);
					return;
				}
				if (dispatchComfyTarget === 'remote' && manualConnect) {
					if (!savedRemoteUrl) {
						reportNotice(
							'Chưa lưu chuỗi kết nối Trạm Mây Colab — hãy bấm 📋 Dán 1 chạm (URL#Token) trước khi xếp việc lên mây.',
							true
						);
						return;
					}
					if (savedRemoteUrl.toLowerCase().includes('trycloudflare.com') && !comfyCloudConfig?.has_token) {
						reportNotice(
							'Đường dẫn trycloudflare.com đang thiếu khóa bảo mật — hãy dán lại đầy đủ dòng URL#Token từ Colab.',
							true
						);
						return;
					}
				}
				const payload: Record<string, unknown> = {
					mode: 'comfy_workflow',
					target: dispatchComfyTarget,
					workflow: wf,
					release_vram_after: dispatchComfyTarget === 'local'
				};
				if (workflowImageDraft.trim()) payload.image = workflowImageDraft.trim();
				if (workflowPrefixDraft.trim()) payload.prefix = workflowPrefixDraft.trim();
				await onEnqueueJob(selectedProjectId, selectedWorker, payload);
				return;
			}

			await onEnqueueJob(selectedProjectId, selectedWorker, {
				mode: selectedMode,
				release_vram_after: selectedWorker === 'comfyui'
			});
		} finally {
			busy = false;
		}
	}
</script>

<div class="gpu-layout">
	<!-- Left: Live RTX 4080 16GB VRAM Supervisor + Colab Cloud Lane + Toolchain Matrix -->
	<div class="gpu-left">
		<div class="card">
			<div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 10px;">
				<div>
					<div class="section-label">DUAL-LANE GPU SUPERVISOR · ZERO-OOM</div>
					<h2 style="margin: 4px 0 2px; font-size: 17px;">
						{hardware?.vram.gpu_name ?? 'Đang dò GPU NVIDIA...'}
					</h2>
				</div>
				<div style="display: flex; gap: 6px;">
					<button class="btn btn-sm btn-cyan" onclick={onReleaseVram}>
						🧹 Giải phóng VRAM (ComfyUI /free)
					</button>
					<button class="btn btn-sm" onclick={onRefresh}>🔄 Đo lại</button>
				</div>
			</div>

			{#if hardware}
				<div class="vram-meter-wrap">
					<div style="display: flex; justify-content: space-between; margin-bottom: 5px; font-size: 12.5px;">
						<span>
							Đang dùng:
							<strong class="tabular">{hardware.vram.used_mb} MB</strong> /
							<span class="tabular">{hardware.vram.total_mb} MB</span>
							(Trống <strong class="tabular" style="color: #8ce99a">{hardware.vram.free_mb} MB</strong>)
						</span>
						<span class="tabular">
							GPU Load: <strong>{hardware.vram.utilization_pct}%</strong> · Nhiệt độ:
							<strong>{hardware.vram.temperature_c}°C</strong>
						</span>
					</div>
					<div class="vram-bar-bg vram-bar-dual" data-testid="gpu-vram-dual-bar">
						<div
							class="vram-bar-app {hardware.vram.within_16gb_budget ? '' : 'warn'}"
							style="width: {appPct}%"
							title="Akunarch: {hardware.vram.app_used_mb ?? 0} MB (WebView2 {hardware.vram.webview_used_mb ?? 0} · Worker {hardware.vram.worker_used_mb ?? 0})"
						></div>
						<div
							class="vram-bar-other"
							style="width: {Math.max(0, vramPct - appPct)}%"
							title="Windows & app khác: {hardware.vram.other_system_mb ?? hardware.vram.used_mb} MB"
						></div>
					</div>
					<div style="display: flex; gap: 14px; margin-top: 5px; font-size: 11.5px; color: var(--text-secondary);">
						<span><span class="legend-dot app"></span> Akunarch:
							<strong class="tabular">{hardware.vram.app_vram_available ? `${hardware.vram.app_used_mb ?? 0} MB` : '—'}</strong>
							(WebView2 {hardware.vram.webview_used_mb ?? 0} · Worker {hardware.vram.worker_used_mb ?? 0})</span>
						<span><span class="legend-dot other"></span> Windows & app khác:
							<strong class="tabular">{hardware.vram.other_system_mb ?? hardware.vram.used_mb} MB</strong></span>
					</div>
					<div style="display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px; margin-top: 8px; font-size: 12px;">
						<span class="badge {hardware.vram.within_16gb_budget ? 'badge-ok' : 'badge-err'}">
							{hardware.vram.within_16gb_budget
								? '✓ An toàn trong trần kỷ luật 16GB VRAM'
								: '⚠️ Cảnh báo tiệm cận trần 16GB VRAM'}
						</span>
						<div style="display: flex; gap: 6px; flex-wrap: wrap;">
							<span class="badge {hardware.active_mutex_locked ? 'badge-warn' : 'badge-cyan'}">
								Làn Máy nhà: {hardware.active_mutex_locked ? 'ĐANG CHẠY 1 MODEL' : 'RẢNH'}
							</span>
							<span class="badge {remoteLaneBusy ? 'badge-cyan' : 'badge-brass'}">
								Làn Colab: {remoteLaneBusy ? 'ĐANG CHẠY SONG SONG' : 'RẢNH'}
							</span>
						</div>
					</div>
				</div>
			{/if}
		</div>

		<div class="card cloud-card" data-testid="comfy-cloud-card">
			<div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;">
				<div>
					<div class="section-label">TRẠM GPU ĐÁM MÂY (COLAB · LÀN ĐỘC LẬP 0% CHẶN MÁY NHÀ)</div>
				</div>
				<div class="target-toggle">
					<button
						type="button"
						class="btn btn-sm {(comfyCloudConfig?.target ?? 'local') !== 'remote' ? 'btn-brass' : ''}"
						disabled={cloudBusy}
						onclick={() => handleSwitchCloudTarget('local')}
					>
						🖥️ Máy nhà (:8187)
					</button>
					<button
						type="button"
						class="btn btn-sm {comfyCloudConfig?.target === 'remote' ? 'btn-cyan' : ''}"
						disabled={cloudBusy}
						onclick={() => handleSwitchCloudTarget('remote')}
					>
						☁️ Trạm mây Colab
					</button>
				</div>
			</div>

			{#if manualConnect}
			<div style="display: flex; gap: 6px; margin-top: 8px; align-items: center;">
				<input
					type="text"
					class="input mono"
					style="flex: 1; font-size: 12px;"
					data-testid="comfy-cloud-url-input"
					placeholder="Dán dòng kết nối URL#Token từ Colab (tự ẩn khóa bảo mật)..."
					bind:value={remoteUrlDraft}
					onpaste={handleUrlInputPaste}
				/>
				<button
					type="button"
					class="btn btn-sm btn-cyan"
					data-testid="comfy-cloud-paste-btn"
					disabled={cloudBusy}
					onclick={handlePasteClipboard}
				>
					📋 Dán 1 chạm
				</button>
				<button
					type="button"
					class="btn btn-sm"
					disabled={cloudBusy}
					onclick={handleSaveCloudUrl}
				>
					💾 Lưu
				</button>
			</div>

			<div class="cloud-meta-row">
				<div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
					{#if comfyCloudConfig?.has_token}
						<span class="badge badge-ok" title="Khóa Bearer Token 256-bit đã lưu an toàn, không lộ ra giao diện hay hàng đợi">
							🔒 Đã khóa ({comfyCloudConfig.token_preview})
						</span>
						<button
							type="button"
							class="btn btn-sm btn-ghost"
							disabled={cloudBusy}
							onclick={handleClearCloudToken}
						>
							Xóa khóa
						</button>
					{:else}
						<span class="badge badge-brass">Chưa lưu khóa Token</span>
					{/if}

					<label class="chk-inline">
						<input
							type="checkbox"
							data-testid="comfy-cloud-auto-shutdown"
							checked={comfyCloudConfig?.auto_shutdown ?? true}
							disabled={cloudBusy}
							onchange={handleToggleAutoShutdown}
						/>
						<span>Tự tắt Colab ngay khi xong</span>
					</label>
				</div>

				<div style="display: flex; gap: 6px;">
					<button
						type="button"
						class="btn btn-sm"
						data-testid="comfy-cloud-probe-btn"
						disabled={cloudBusy || (!remoteUrlDraft.trim() && !savedRemoteUrl)}
						onclick={handleProbeCloud}
					>
						🔌 Kiểm tra
					</button>
					<button
						type="button"
						class="btn btn-sm"
						data-testid="comfy-cloud-shutdown-btn"
						disabled={cloudBusy || remoteLaneBusy || !savedRemoteUrl}
						onclick={handleShutdownCloudNow}
						title={remoteLaneBusy ? 'Đang có tác vụ Làn Remote đang chạy/chờ' : 'Sao lưu Outbox Drive và tắt máy Colab ngay'}
					>
						⏹ Tắt Colab ngay
					</button>
				</div>
			</div>

			{#if probeResult}
				<div class="probe-note {probeResult.reachable ? 'ok' : 'muted'}">
					{probeResult.message}
				</div>
			{/if}
			{/if}

			<CloudStationPanel
				config={comfyCloudConfig}
				{jobs}
				{projects}
				onConfigUpdated={(cfg) => applySavedConfig(cfg)}
				{onRefresh}
				{onNotify}
			/>
		</div>

		<div class="card" style="flex: 1; overflow: auto;">
			<div class="section-label" style="margin-bottom: 10px;">
				MA TRẬN KIỂM ĐỊNH HẠ TẦNG &amp; NATIVE RUST SIDECARS (E:\Akunarch\bin\)
			</div>
			<div class="tools-grid">
				{#if hardware}
					{#each hardware.tools as t (t.id)}
						<div class="tool-card" data-testid={`tool-card-${t.id}`}>
							<div style="display: flex; justify-content: space-between; align-items: center; gap: 6px;">
								<strong>{t.label}</strong>
								{#if t.available}
									<span class="badge badge-ok">Sẵn sàng</span>
								{:else}
									<span class="badge badge-brass">Lộ trình kế</span>
								{/if}
							</div>
							<div class="mono" style="color: var(--text-muted); font-size: 11px; margin: 4px 0; word-break: break-all;">
								{t.path_or_url}
							</div>
							<div style="font-size: 11.5px; color: var(--text-secondary);">{t.stage_note}</div>
						</div>
					{/each}
				{/if}
			</div>
		</div>
	</div>

	<!-- Right: Dual-Lane GpuJobQueue Dispatcher & SQLite History -->
	<div class="gpu-right card">
		<div class="section-label">HÀNG ĐỢI GPU_JOBS (SQLITE WAL · TÁCH ĐỘC LẬP LÀN MÁY NHÀ &amp; LÀN COLAB)</div>
		<h3 style="margin: 4px 0 10px; font-size: 15.5px;">
			Điều phối Tác vụ 1-Model-Tại-1-Thời-Điểm
		</h3>

		<div class="dispatch-box">
			<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
				<label class="field-lbl">
					<span>Worker (worker_kind)</span>
					<select class="select" bind:value={selectedWorker}>
						<option value="hunyuan3d">hunyuan3d (AI Mesh fp16)</option>
						<option value="blender">blender (Blender 5.2 Cycles OptiX)</option>
						<option value="materialcraft">materialcraft (Sidecar CLI SIMD)</option>
						<option value="comfyui">comfyui (TRELLIS.2 / FLUX / H3)</option>
						<option value="worldgen">worldgen (3DGS Low-VRAM)</option>
						<option value="tts">tts (VieNeu-TTS / OmniVoice)</option>
						<option value="effectcraft">effectcraft (VFX .ecproj)</option>
						<option value="filmcraft">filmcraft (Timeline .mp4)</option>
						<option value="toneforge">toneforge (DSP -14 LUFS)</option>
					</select>
				</label>
				<label class="field-lbl">
					<span>Chế độ thực thi (mode)</span>
					<select class="select" bind:value={selectedMode}>
						{#each availableModes as m (m.value)}
							<option value={m.value}>{m.label}</option>
						{/each}
					</select>
				</label>
			</div>

			{#if selectedWorker === 'comfyui' && selectedMode === 'comfy_workflow'}
				<div class="comfy-wf-fields">
					<div style="display: grid; grid-template-columns: 1fr 155px; gap: 8px;">
						<label class="field-lbl">
							<span>Tệp Workflow API (.api.json)</span>
							<input
								type="text"
								class="input mono"
								style="font-size: 11.5px;"
								bind:value={workflowPathDraft}
							/>
						</label>
						<label class="field-lbl">
							<span>Đích thực thi</span>
							<select class="select" bind:value={dispatchComfyTarget}>
								<option value="local">🖥️ Máy nhà (:8187)</option>
								<option value="remote">☁️ Làn Colab</option>
							</select>
						</label>
					</div>
					<div style="display: grid; grid-template-columns: 1fr 140px; gap: 8px; margin-top: 6px;">
						<label class="field-lbl">
							<span>Ảnh đầu vào (tùy chọn cho TRELLIS.2)</span>
							<input
								type="text"
								class="input mono"
								style="font-size: 11.5px;"
								placeholder="E:\...\chi_tiet_nen_trang.png"
								bind:value={workflowImageDraft}
							/>
						</label>
						<label class="field-lbl">
							<span>Tiền tố tệp xuất</span>
							<input
								type="text"
								class="input mono"
								style="font-size: 11.5px;"
								placeholder="gate_arch"
								bind:value={workflowPrefixDraft}
							/>
						</label>
					</div>
				</div>
			{/if}

			<div style="display: flex; gap: 8px; align-items: flex-end; margin-top: 8px;">
				<label class="field-lbl" style="flex: 1;">
					<span>Gắn với Dự án (bắt buộc cho sculpt_concept / assemble_glb / render_intro_mp4)</span>
					<select class="select" bind:value={selectedProjectId}>
						<option value={null}>— Không gắn dự án cụ thể —</option>
						{#each projects as p (p.id)}
							<option value={p.id}>{p.title} ({p.slug})</option>
						{/each}
					</select>
				</label>
				<button
					class="btn btn-brass"
					data-testid="enqueue-gpu-job-btn"
					onclick={handleDispatch}
					disabled={busy}
				>
					⚡ Đưa vào GpuJobQueue
				</button>
			</div>
		</div>

		<div class="jobs-scroll">
			{#if jobs.length === 0}
				<div style="text-align: center; color: var(--text-muted); padding: 28px;">
					Hàng đợi <code>gpu_jobs</code> đang trống.
				</div>
			{:else}
				{#each jobs as j (j.id)}
					{@const isRemoteJob =
						j.worker_kind === 'comfyui' &&
						j.payload?.mode === 'comfy_workflow' &&
						j.payload?.target === 'remote'}
					<div class="job-row">
						<div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;">
							<div style="display: flex; align-items: center; gap: 7px; flex-wrap: wrap;">
								<span class="mono tabular" style="color: var(--brass-bright)">#{j.id}</span>
								<strong>{j.worker_kind}</strong>
								{#if j.payload?.mode}
									<span class="badge mono">{String(j.payload.mode)}</span>
								{/if}
								{#if isRemoteJob}
									<span class="badge badge-cyan">☁️ remote</span>
								{/if}
								<span
									class="badge {j.status === 'completed'
										? 'badge-ok'
										: j.status === 'failed'
											? 'badge-err'
											: j.status === 'running'
												? 'badge-cyan'
												: 'badge-brass'}"
								>
									{j.status}
								</span>
							</div>
							<div style="display: flex; align-items: center; gap: 8px;">
								<span class="mono tabular" style="color: var(--text-secondary)">
									{#if isRemoteJob}
										VRAM nhà: 0 MB (Colab)
									{:else}
										Peak VRAM: {j.vram_peak_mb} MB{typeof j.payload?.worker_vram_peak_mb === 'number'
											? ` · Worker ${j.payload.worker_vram_peak_mb} MB`
											: ''}
									{/if}
								</span>
								{#if j.status === 'queued' || j.status === 'running'}
									<button class="btn btn-sm" onclick={() => onCancelJob(j.id)}>
										{j.status === 'running' ? 'Dừng ngay' : 'Hủy'}
									</button>
								{/if}
							</div>
						</div>
						{#if j.output_path}
							<div class="mono" style="color: #8ce99a; margin-top: 5px; font-size: 11.5px; word-break: break-all;">
								✓ {j.output_path}
							</div>
						{/if}
						{#if j.error_log}
							<div class="mono" style="color: #ffa8a8; margin-top: 5px; font-size: 11.5px; word-break: break-all;">
								✕ {j.error_log}
							</div>
						{/if}
					</div>
				{/each}
			{/if}
		</div>
	</div>
</div>

<style>
	.gpu-layout {
		display: grid;
		grid-template-columns: 1.15fr 1fr;
		gap: 12px;
		height: 100%;
		min-height: 0;
	}
	.gpu-left,
	.gpu-right {
		display: flex;
		flex-direction: column;
		gap: 12px;
		height: 100%;
		min-height: 0;
		overflow: hidden;
	}
	.gpu-left {
		overflow-y: auto;
	}
	.vram-meter-wrap {
		margin-top: 12px;
		padding: 12px;
		border-radius: var(--radius-sm);
		background: var(--obs-base);
		border: 1px solid var(--brass-line);
	}
	.vram-bar-bg {
		height: 11px;
		border-radius: 999px;
		background: #080a10;
		border: 1px solid rgba(255, 255, 255, 0.1);
		overflow: hidden;
	}
	.vram-bar-dual {
		display: flex;
	}
	.vram-bar-app,
	.vram-bar-other {
		height: 100%;
		transition: width 0.25s ease;
	}
	.vram-bar-app {
		background: linear-gradient(90deg, #b8742a 0%, #d4a853 100%);
	}
	.vram-bar-app.warn {
		background: linear-gradient(90deg, #fab005 0%, #fa5252 100%);
	}
	.vram-bar-other {
		background: #5c6370;
	}
	.legend-dot {
		display: inline-block;
		width: 9px;
		height: 9px;
		border-radius: 2px;
		vertical-align: -1px;
	}
	.legend-dot.app {
		background: #d4a853;
	}
	.legend-dot.other {
		background: #5c6370;
	}
	.cloud-card {
		padding: 11px 13px;
	}
	.target-toggle {
		display: inline-flex;
		gap: 5px;
	}
	.cloud-meta-row {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 8px;
		flex-wrap: wrap;
		margin-top: 8px;
		font-size: 12px;
	}
	.chk-inline {
		display: inline-flex;
		align-items: center;
		gap: 5px;
		cursor: pointer;
		color: var(--text-secondary);
		user-select: none;
	}
	.probe-note {
		margin-top: 7px;
		padding: 6px 9px;
		border-radius: var(--radius-sm);
		font-size: 11.5px;
		border: 1px solid rgba(255, 255, 255, 0.08);
	}
	.probe-note.ok {
		background: rgba(64, 192, 87, 0.12);
		border-color: rgba(64, 192, 87, 0.4);
		color: #b2f2bb;
	}
	.probe-note.muted {
		background: var(--obs-base);
		color: var(--text-secondary);
	}
	.comfy-wf-fields {
		margin-top: 8px;
		padding-top: 8px;
		border-top: 1px solid rgba(255, 255, 255, 0.06);
	}
	.tools-grid {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 8px;
	}
	.tool-card {
		padding: 10px;
		border-radius: var(--radius-sm);
		background: var(--obs-base);
		border: 1px solid var(--brass-line);
	}
	.dispatch-box {
		padding: 11px;
		border-radius: var(--radius-sm);
		background: var(--obs-base);
		border: 1px solid var(--brass-line-strong);
	}
	.field-lbl {
		display: flex;
		flex-direction: column;
		gap: 4px;
		font-size: 12px;
		color: var(--text-secondary);
	}
	.jobs-scroll {
		flex: 1;
		overflow: auto;
		display: flex;
		flex-direction: column;
		gap: 7px;
	}
	.job-row {
		padding: 10px;
		border-radius: var(--radius-sm);
		background: var(--obs-base);
		border: 1px solid rgba(255, 255, 255, 0.08);
	}
</style>
