<script lang="ts">
	import type { Update } from '@tauri-apps/plugin-updater';
	import { onMount } from 'svelte';
	import { isTauriRuntime } from '$lib/ipc';
	import type { GpuJobRow } from '$lib/types';

	let {
		jobs = [],
		onNotify
	}: {
		jobs?: GpuJobRow[];
		onNotify?: (message: string, isError?: boolean) => void;
	} = $props();

	const RELEASES_URL = 'https://github.com/Selorson/Akunarch-Release/releases';

	let version = $state('2.3.3');
	let checking = $state(false);
	let downloading = $state(false);
	let hasUpdate = $state(false);
	let nextVersion = $state('');
	let nextDate = $state<string | null>(null);
	let nextBody = $state<string | null>(null);
	let message = $state('');
	let isError = $state(false);
	let downloadedBytes = $state(0);
	let totalBytes = $state(0);

	// Giữ handle ngoài $state để không bọc Proxy lên đối tượng Resource nội bộ của Tauri
	let updateHandle: Update | null = null;

	const gpuBusy = $derived(jobs.some((j) => j.status === 'running' || j.status === 'queued'));
	const progressPct = $derived(
		totalBytes > 0 ? Math.min(100, Math.round((downloadedBytes / totalBytes) * 100)) : 0
	);

	onMount(async () => {
		if (isTauriRuntime()) {
			try {
				const { getVersion } = await import('@tauri-apps/api/app');
				version = await getVersion();
			} catch {
				// giữ mặc định 2.3.3
			}
		}
	});

	function formatUpdateError(raw: unknown): { text: string; err: boolean } {
		const s = raw instanceof Error ? raw.message : String(raw);
		if (/404|not found|valid release json|release.*not exist/i.test(s)) {
			return {
				text: `Chưa có bản phát hành mới hơn trên kênh Selorson/Akunarch-Release — đang dùng bản v${version} mới nhất.`,
				err: false
			};
		}
		return {
			text: `Không kiểm tra được bản cập nhật: ${s}`,
			err: true
		};
	}

	async function checkUpdateNow() {
		if (!isTauriRuntime()) {
			isError = false;
			message = 'Tính năng tự cập nhật chỉ hoạt động trong cửa sổ ứng dụng desktop (.exe).';
			return;
		}
		checking = true;
		isError = false;
		message = 'Đang kết nối kênh phát hành Selorson/Akunarch-Release…';
		updateHandle = null;
		hasUpdate = false;

		try {
			const { check } = await import('@tauri-apps/plugin-updater');
			const upd = await check();
			if (upd) {
				updateHandle = upd;
				nextVersion = upd.version.replace(/^v/i, '');
				nextDate = upd.date ?? null;
				nextBody = upd.body ?? null;
				hasUpdate = true;
				message = `Tìm thấy phiên bản mới v${nextVersion}!`;
			} else {
				message = `Akunarch Studio đang ở phiên bản mới nhất (v${version}).`;
			}
		} catch (e) {
			const formatted = formatUpdateError(e);
			isError = formatted.err;
			message = formatted.text;
		} finally {
			checking = false;
		}
	}

	async function downloadAndInstallUpdate() {
		if (!updateHandle) return;
		if (gpuBusy) {
			onNotify?.(
				'Đang có tác vụ trong GpuJobQueue — vui lòng chờ hoàn tất hoặc hủy trước khi cập nhật ứng dụng.',
				true
			);
			return;
		}

		downloading = true;
		isError = false;
		downloadedBytes = 0;
		totalBytes = 0;
		message = 'Đang chuẩn bị tải bản cập nhật…';

		try {
			await updateHandle.download((ev) => {
				if (ev.event === 'Started') {
					totalBytes = ev.data.contentLength ?? 0;
					message = 'Bắt đầu tải bộ cài cập nhật…';
				} else if (ev.event === 'Progress') {
					downloadedBytes += ev.data.chunkLength;
					const doneMb = (downloadedBytes / (1024 * 1024)).toFixed(1);
					if (totalBytes > 0) {
						const totMb = (totalBytes / (1024 * 1024)).toFixed(1);
						const pct = Math.min(100, Math.round((downloadedBytes / totalBytes) * 100));
						message = `Đang tải: ${pct}% (${doneMb}/${totMb} MB)`;
					} else {
						message = `Đã tải: ${doneMb} MB`;
					}
				} else if (ev.event === 'Finished') {
					message = 'Đã tải xong & xác thực chữ ký số Ed25519! Đang cài đặt…';
				}
			});

			await updateHandle.install();
			message = 'Cài đặt hoàn tất! Ứng dụng sẽ tự khởi động lại…';
			const { relaunch } = await import('@tauri-apps/plugin-process');
			setTimeout(() => {
				void relaunch();
			}, 1500);
		} catch (e) {
			isError = true;
			downloading = false;
			message = `Lỗi tải hoặc cài đặt bản cập nhật: ${e instanceof Error ? e.message : String(e)}`;
		}
	}

	async function openReleasesPage() {
		if (!isTauriRuntime()) {
			window.open(RELEASES_URL, '_blank', 'noopener');
			return;
		}
		try {
			const { openUrl } = await import('@tauri-apps/plugin-opener');
			await openUrl(RELEASES_URL);
		} catch {
			window.open(RELEASES_URL, '_blank', 'noopener');
		}
	}
</script>

<div class="upd-wrap">
	<div class="upd-card upd-head">
		<div>
			<div class="upd-title-row">
				<h2>Akunarch Studio</h2>
				<span class="upd-ver">v{version}</span>
			</div>
			<p class="upd-sub">
				Đại Xưởng Kiến Tạo Vũ Trụ 3D, Sa Bàn Cơ Khí, Thế Giới Mở &amp; Điện Ảnh · Hệ sinh thái Selorson
			</p>
		</div>
		<button class="btn" onclick={openReleasesPage}>↗ Trang phát hành GitHub</button>
	</div>

	<div class="upd-card">
		<h3>Tự cập nhật qua kênh phát hành chính thức</h3>
		<p class="upd-sub">
			Kênh phát hành công khai: <code>Selorson/Akunarch-Release</code> (xác thực chữ ký số Ed25519).
			Khi cập nhật chỉ thay thế nhân ứng dụng <code>akunarch.exe</code> — cơ sở dữ liệu
			<code>akunarch.db</code> và thư mục <code>projects/</code> được giữ nguyên tuyệt đối.
		</p>

		<div class="upd-actions">
			<button class="btn btn-primary" onclick={checkUpdateNow} disabled={checking || downloading}>
				{checking ? '↻ Đang kiểm tra…' : '↻ Kiểm tra phiên bản mới'}
			</button>
		</div>

		{#if message}
			<div class="upd-banner {isError ? 'err' : hasUpdate ? 'ok' : ''}">
				{message}
			</div>
		{/if}

		{#if downloading}
			<div class="upd-bar">
				<div class="upd-bar-fill" style="width: {totalBytes > 0 ? progressPct : 100}%"></div>
			</div>
		{/if}

		{#if hasUpdate && !downloading}
			<div class="upd-ready">
				<div class="upd-ready-head">
					<strong>Bản cập nhật v{nextVersion} sẵn sàng cài đặt</strong>
					{#if nextDate}
						<code>{nextDate}</code>
					{/if}
				</div>

				{#if nextBody}
					<div class="upd-notes">{nextBody}</div>
				{/if}

				{#if gpuBusy}
					<p class="upd-warn">
						Đang có tác vụ chạy/chờ trong GpuJobQueue — hãy chờ xong hoặc hủy trước khi cài đặt bản mới.
					</p>
				{/if}

				<button class="btn btn-primary" onclick={downloadAndInstallUpdate} disabled={gpuBusy}>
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
