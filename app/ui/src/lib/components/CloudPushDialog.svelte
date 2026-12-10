<script lang="ts">
	// Bảng xác nhận trước khi đẩy lên mây (CLOUD_UI_PLAN.md Mục 3.1 / 4.1): kiểm từng món + ước tính phút & CU.
	import { onMount } from 'svelte';
	import { api } from '$lib/ipc';
	import type { CloudPushPreview, CloudPushRequest } from '$lib/types';

	interface Props {
		request: CloudPushRequest;
		onClose: () => void;
		onPushed: (preview: CloudPushPreview) => void;
		onNotify?: (message: string, isError?: boolean) => void;
	}

	let { request, onClose, onPushed, onNotify }: Props = $props();

	let preview = $state<CloudPushPreview | null>(null);
	let loadError = $state('');
	let pushing = $state(false);

	const fmt = (v: number) => v.toLocaleString('vi-VN', { maximumFractionDigits: 2 });

	onMount(async () => {
		try {
			preview = await api.cloudPush({ ...request, dry_run: true });
		} catch (err) {
			loadError = err instanceof Error ? err.message : String(err);
		}
	});

	async function confirmPush() {
		if (!preview?.can_push || pushing) return;
		pushing = true;
		try {
			const res = await api.cloudPush({ ...request, dry_run: false });
			onPushed(res);
		} catch (err) {
			onNotify?.(err instanceof Error ? err.message : String(err), true);
		} finally {
			pushing = false;
		}
	}
</script>

<div class="dlg-backdrop" role="presentation">
	<div class="dlg card" role="dialog" aria-modal="true" aria-label="Xác nhận đẩy lên mây" data-testid="cloud-push-dialog">
		<div class="section-label">☁️ ĐẨY LÊN MÂY COLAB</div>
		{#if loadError}
			<div class="warn">{loadError}</div>
		{:else if !preview}
			<div class="muted">Đang kiểm nguyên liệu và ước tính…</div>
		{:else}
			<div class="items">
				{#each preview.items as it (it.kind + (it.job_id ?? it.path))}
					<div class="item {it.ok ? '' : 'bad'}">
						<span>{it.ok ? '✅' : '⚠️'}</span>
						<span class="lbl">{it.kind === 'ktx2' ? '📦' : '🗿'} {it.label}</span>
						{#if it.size_mb !== null}<span class="mono muted">{fmt(it.size_mb)} MB</span>{/if}
						{#if it.issue}<span class="issue">{it.issue}</span>{/if}
					</div>
				{/each}
			</div>
			<div class="est">
				<div>Gói model tự chọn: <strong>{preview.estimate.bundle_label}</strong> · card {preview.estimate.gpu}</div>
				<div data-testid="cloud-push-estimate">
					Ước tính: nạp {fmt(preview.estimate.load_min)}p + chạy {fmt(preview.estimate.run_min)}p ≈
					<strong>{fmt(preview.estimate.total_min)} phút ≈ {fmt(preview.estimate.cu)} CU</strong>
					({fmt(preview.estimate.rate_cu_h)} CU/giờ)
				</div>
				{#if preview.estimate.note}<div class="muted">{preview.estimate.note}</div>{/if}
				<div>
					Số dư: {preview.balance_cu !== null ? `${fmt(preview.balance_cu)} CU` : 'chưa kiểm (bấm ↻ Kiểm tra)'} · Trần lượt
					này: {fmt(preview.budget_cu)} CU
				</div>
				{#if preview.connect_mode === 'manual'}
					<div class="muted">Đi đường dán tay URL#Token (dự phòng).</div>
				{/if}
				{#if preview.lock_owner_other}
					<div class="warn">Mây đang được {preview.lock_owner_other} dùng — bấm đẩy thì việc xếp chờ tới khi {preview.lock_owner_other} trả máy.</div>
				{/if}
				{#if preview.block_reason}
					<div class="warn" data-testid="cloud-push-block">{preview.block_reason}</div>
				{/if}
			</div>
		{/if}
		<div class="actions">
			<button type="button" class="btn btn-sm" onclick={onClose} disabled={pushing}>Hủy</button>
			<button
				type="button"
				class="btn btn-sm btn-cyan"
				data-testid="cloud-push-confirm"
				disabled={!preview?.can_push || pushing}
				onclick={confirmPush}
			>
				{pushing ? 'Đang đẩy…' : `☁️ Đẩy ${preview?.items.length ?? 0} món lên mây`}
			</button>
		</div>
	</div>
</div>

<style>
	.dlg-backdrop {
		position: fixed;
		inset: 0;
		background: rgba(0, 0, 0, 0.55);
		display: flex;
		align-items: center;
		justify-content: center;
		z-index: 60;
	}
	.dlg {
		width: min(620px, 94vw);
		max-height: 86vh;
		overflow: auto;
		display: flex;
		flex-direction: column;
		gap: 10px;
	}
	.items {
		display: flex;
		flex-direction: column;
		gap: 4px;
		font-size: 12.5px;
	}
	.item {
		display: flex;
		gap: 8px;
		align-items: baseline;
		flex-wrap: wrap;
	}
	.item.bad .lbl {
		color: #ffa8a8;
	}
	.issue {
		color: #ffd43b;
		font-size: 11.5px;
	}
	.est {
		display: flex;
		flex-direction: column;
		gap: 3px;
		font-size: 12.5px;
		padding: 8px;
		border-radius: var(--radius-sm);
		background: var(--obs-base);
		border: 1px solid var(--brass-line);
	}
	.muted {
		color: var(--text-muted);
		font-size: 11.5px;
	}
	.warn {
		color: #ffd43b;
		font-size: 12px;
	}
	.actions {
		display: flex;
		justify-content: flex-end;
		gap: 8px;
	}
</style>
