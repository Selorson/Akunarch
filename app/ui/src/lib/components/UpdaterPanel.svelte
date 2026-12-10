<script lang="ts">
	import { onMount } from 'svelte';
	import { updaterState } from '$lib/updater-state.svelte';
	import type { GpuJobRow, HardwareStackReport } from '$lib/types';

	let {
		hardware = null,
		jobs = [],
		onNotify
	}: {
		hardware?: HardwareStackReport | null;
		jobs?: GpuJobRow[];
		onNotify?: (message: string, isError?: boolean) => void;
	} = $props();

	const gpuBusy = $derived(
		Boolean(
			(hardware &&
				(hardware.running_count > 0 ||
					hardware.queued_count > 0 ||
					hardware.active_mutex_locked ||
					hardware.remote_mutex_locked)) ||
				jobs.some((j) => j.status === 'running' || j.status === 'queued')
		)
	);

	onMount(() => {
		void updaterState.ensureVersionLoaded();
	});
</script>

<div class="upd-wrap" data-testid="updater-panel">
	<div class="upd-card upd-head">
		<div>
			<div class="upd-title-row">
				<h2>Akunarch Studio</h2>
				<span class="upd-ver">v{updaterState.version}</span>
			</div>
			<p class="upd-sub">
				Đại Xưởng Kiến Tạo Vũ Trụ 3D, Sa Bàn Cơ Khí, Thế Giới Mở &amp; Điện Ảnh · Hệ sinh thái Selorson
			</p>
		</div>
		<span class="badge badge-ok">🔒 Xác thực chữ ký số Ed25519</span>
	</div>

	<div class="upd-card">
		<h3>Tự cập nhật qua kênh phát hành chính thức</h3>
		<p class="upd-sub">
			Mọi gói cập nhật đều được kiểm tra chữ ký số <code>Ed25519</code> trước khi cài đặt.
			Quá trình nâng cấp chỉ thay thế tệp thực thi <code>akunarch.exe</code> — cơ sở dữ liệu
			<code>akunarch.db</code> và toàn bộ thư mục <code>projects/</code> được giữ nguyên tuyệt đối.
		</p>

		<div class="upd-actions">
			<button
				class="btn btn-primary"
				onclick={() => updaterState.checkNow()}
				disabled={updaterState.checking || updaterState.downloading}
			>
				{updaterState.checking ? '↻ Đang kiểm tra…' : '↻ Kiểm tra phiên bản mới'}
			</button>

			{#if updaterState.downloading}
				<button
					class="btn"
					data-testid="cancel-update-download-btn"
					onclick={() => updaterState.cancelDownload()}
				>
					⏹ Hủy tải cập nhật
				</button>
			{/if}
		</div>

		{#if updaterState.message}
			<div class="upd-banner {updaterState.isError ? 'err' : updaterState.hasUpdate ? 'ok' : ''}">
				{updaterState.message}
			</div>
		{/if}

		{#if updaterState.downloading}
			<div class="upd-bar">
				<div
					class="upd-bar-fill"
					style="width: {updaterState.totalBytes > 0 ? updaterState.progressPct : 100}%"
				></div>
			</div>
		{/if}

		{#if updaterState.hasUpdate && !updaterState.downloading}
			<div class="upd-ready">
				<div class="upd-ready-head">
					<strong>Bản cập nhật v{updaterState.nextVersion} sẵn sàng cài đặt</strong>
					{#if updaterState.nextDate}
						<code>{updaterState.nextDate}</code>
					{/if}
				</div>

				{#if updaterState.nextBody}
					<div class="upd-notes">{updaterState.nextBody}</div>
				{/if}

				{#if gpuBusy}
					<p class="upd-warn">
						Đang có tác vụ chạy/chờ trong GpuJobQueue — hãy chờ xong hoặc hủy trước khi cài đặt bản mới.
					</p>
				{/if}

				<button
					class="btn btn-primary"
					onclick={() => updaterState.downloadAndInstall(onNotify)}
					disabled={gpuBusy}
				>
					⬇ Tải và cài đặt ngay
				</button>
			</div>
		{/if}
	</div>
</div>

<style>
	.upd-wrap {
		padding: 1.4rem 1.6rem;
		max-width: 900px;
		display: flex;
		flex-direction: column;
		gap: 1rem;
		overflow-y: auto;
		height: 100%;
	}
	.upd-card {
		background: var(--obs-card);
		border: 1px solid var(--brass-line);
		border-radius: var(--radius-md);
		padding: 1.15rem 1.3rem;
	}
	.upd-head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		flex-wrap: wrap;
	}
	.upd-title-row {
		display: flex;
		align-items: center;
		gap: 0.6rem;
	}
	h2 {
		margin: 0;
		font-size: 1.15rem;
		color: var(--brass-bright);
	}
	h3 {
		margin: 0 0 0.45rem;
		font-size: 1rem;
		color: var(--text-primary);
	}
	.upd-ver {
		font-family: var(--font-mono);
		font-size: 0.78rem;
		padding: 0.14rem 0.55rem;
		border-radius: 999px;
		background: var(--brass-glow);
		border: 1px solid var(--brass-line-strong);
		color: var(--brass-bright);
	}
	.upd-sub {
		margin: 0.3rem 0 0;
		color: var(--text-secondary);
		font-size: 0.86rem;
		line-height: 1.55;
	}
	.upd-actions {
		margin-top: 0.95rem;
		display: flex;
		gap: 0.65rem;
		align-items: center;
		flex-wrap: wrap;
	}
	.upd-banner {
		margin-top: 0.9rem;
		padding: 0.65rem 0.9rem;
		border-radius: var(--radius-sm);
		background: var(--obs-elevated);
		border: 1px solid var(--brass-line);
		border-left: 3px solid var(--cyan-arcane);
		font-size: 0.86rem;
	}
	.upd-banner.ok {
		border-left-color: var(--emerald-ok);
		color: var(--emerald-ok);
	}
	.upd-banner.err {
		border-left-color: var(--crimson-err);
		color: var(--crimson-err);
	}
	.upd-bar {
		margin-top: 0.8rem;
		height: 8px;
		border-radius: 999px;
		background: var(--obs-base);
		overflow: hidden;
	}
	.upd-bar-fill {
		height: 100%;
		background: var(--emerald-ok);
		transition: width 0.2s;
	}
	.upd-ready {
		margin-top: 0.95rem;
		padding: 0.95rem 1.05rem;
		border-radius: var(--radius-sm);
		background: var(--obs-elevated);
		border: 1px solid rgba(64, 192, 87, 0.45);
		display: flex;
		flex-direction: column;
		gap: 0.65rem;
		align-items: flex-start;
	}
	.upd-ready-head {
		width: 100%;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.5rem;
		color: var(--emerald-ok);
	}
	.upd-notes {
		width: 100%;
		max-height: 160px;
		overflow-y: auto;
		padding: 0.65rem 0.8rem;
		background: var(--obs-base);
		border: 1px solid var(--brass-line);
		border-radius: var(--radius-sm);
		white-space: pre-wrap;
		font-size: 0.83rem;
		color: var(--text-primary);
	}
	.upd-warn {
		margin: 0;
		font-size: 0.82rem;
		color: var(--amber-warn);
	}
</style>
