<script lang="ts">
	/**
	 * Phòng giọng VN (Đợt 5 · GĐ3): mỗi nhân vật một hồ sơ giọng OmniVoice (giọng mẫu trong Kho cảnh + lời mẫu + thông số).
	 * Nghe thử = xếp 1 job `tts_omnivoice` vào hàng GPU (chạy lần lượt, nhường khi ComfyUI riêng bật), tệp ra không vào kho.
	 * Chốt = khóa hồ sơ; chỉ hồ sơ đã khóa mới lồng được câu thoại (luật ở lõi Rust voice_room.rs).
	 */
	import { onMount } from 'svelte';
	import { listen } from '@tauri-apps/api/event';
	import { api, isTauriRuntime, mediaUrl } from '$lib/ipc';
	import { statusBadge } from '$lib/sceneLibrary';
	import { blankProfile, speakerProfile } from '$lib/vn/voice';
	import type { ReviewStatus, SceneItem, VnSeries, VoiceProfile } from '$lib/types';

	interface Props {
		series: VnSeries;
		items: Record<string, SceneItem>;
		onNotify: (msg: string, isError?: boolean) => void;
		/** Hồ sơ hoặc Kho cảnh vừa đổi: Trường quay tải lại để nút lồng tiếng đúng trạng thái. */
		onChanged: () => void | Promise<void>;
		onClose: () => void;
	}
	let { series, items, onNotify, onChanged, onClose }: Props = $props();

	let profiles = $state<VoiceProfile[]>([]);
	let castId = $state('');
	let draft = $state<VoiceProfile | null>(null);
	let extraText = $state('{}');
	let importPath = $state('');
	let sample = $state('Gió lạnh thổi qua sân tháp, mình đứng đợi cậu tới giờ.');
	let previewJob = $state<number | null>(null);
	let previewPath = $state<string | null>(null);
	let busy = $state(false);

	const member = $derived(series.cast.find((c) => c.id === castId));
	const saved = $derived(draft ? profiles.find((p) => p.id === draft!.id) : undefined);
	const dirty = $derived(
		Boolean(draft) && JSON.stringify({ ...draft, params: { ...draft!.params, extra: parseExtra(extraText) } }) !== JSON.stringify(saved)
	);
	const voiceItems = $derived(Object.values(items).filter((i) => i.kind === 'voice'));
	const refItem = $derived(draft?.ref_scene_id ? items[draft.ref_scene_id] : undefined);

	function parseExtra(raw: string): Record<string, unknown> | null {
		try {
			const v = JSON.parse(raw.trim() || '{}');
			return v && typeof v === 'object' && !Array.isArray(v) ? v : null;
		} catch {
			return null;
		}
	}

	async function run<T>(label: string, f: () => Promise<T>): Promise<T | undefined> {
		busy = true;
		try {
			return await f();
		} catch (err) {
			onNotify(`${label}: ${err instanceof Error ? err.message : String(err)}`, true);
			return undefined;
		} finally {
			busy = false;
		}
	}

	function pick(id: string) {
		castId = id;
		const p = speakerProfile(series.cast, profiles, id);
		draft = structuredClone($state.snapshot(p ?? blankProfile(id)));
		extraText = JSON.stringify(draft.params.extra ?? {}, null, 1);
		previewPath = null;
	}

	async function reload(keep = castId) {
		profiles = (await run('Đọc hồ sơ giọng', () => api.voiceProfilesGet(series.slug))) ?? profiles;
		pick(keep);
	}

	async function save(status?: ReviewStatus) {
		if (!draft) return;
		const extra = parseExtra(extraText);
		if (!extra) {
			onNotify('Thông số thêm phải là JSON dạng { "num_step": 32 }.', true);
			return;
		}
		const p = { ...$state.snapshot(draft), params: { ...$state.snapshot(draft.params), extra }, ...(status ? { status } : {}) };
		const out = await run('Lưu hồ sơ giọng', () => api.voiceProfileSave(series.slug, p));
		if (!out) return;
		await reload(out.cast_id);
		await onChanged();
		onNotify(status === 'khoa' ? `Đã chốt giọng ${member?.name_vi ?? out.cast_id}.` : `Đã lưu hồ sơ ${out.id}.`);
	}

	async function importRef() {
		const path = importPath.trim().replace(/^"|"$/g, '');
		if (!path || !draft) return;
		const it = await run('Nạp giọng mẫu', () =>
			api.sceneImport(path, { kind: 'voice', title: `Giọng mẫu ${member?.name_vi ?? castId}`, characters: [castId], tags: ['giong-mau'] })
		);
		if (!it) return;
		importPath = '';
		draft.ref_scene_id = it.id;
		await onChanged();
	}

	async function preview() {
		if (!draft || dirty) return;
		const job = await run('Nghe thử', () => api.voicePreview(series.slug, draft!.id, sample));
		if (!job) return;
		previewJob = Number(job);
		previewPath = null;
		onNotify(`Đã xếp nghe thử vào hàng GPU (job #${job}); xong sẽ phát ở đây.`);
	}

	onMount(() => {
		void reload(series.cast[0]?.id ?? '');
		if (!isTauriRuntime()) return;
		let off: (() => void) | undefined;
		let gone = false;
		void listen<{ job_id: number; status: string }>('akunarch://gpu-job-finished', async (ev) => {
			if (ev.payload.job_id !== previewJob) return;
			const job = await run('Đọc job nghe thử', () => api.gpuGetJob(ev.payload.job_id));
			previewJob = null;
			if (job?.status === 'completed') previewPath = job.output_path;
			else if (job) onNotify(`Nghe thử hỏng: ${job.error_log.split('\n').slice(-3).join(' ')}`, true);
		})
			.then((u) => (gone ? u() : (off = u)))
			.catch(() => {});
		return () => {
			gone = true;
			off?.();
		};
	});
</script>

<div class="room-backdrop" role="dialog" aria-modal="true" aria-label="Phòng giọng">
	<div class="room" data-testid="vn-voice-room">
		<header class="top">
			<b>Phòng giọng · OmniVoice</b>
			<span class="meta">Chốt giọng rồi mới lồng được câu thoại. Giọng tiếng Việt; tiếng Anh chỉ phụ đề.</span>
			<button class="btn btn-sm btn-ghost" onclick={onClose}>Đóng</button>
		</header>
		<div class="body">
			<ul class="cast">
				{#each series.cast as c (c.id)}
					{@const p = speakerProfile(series.cast, profiles, c.id)}
					<li>
						<button class="who {c.id === castId ? 'on' : ''}" style="--c:{c.color_hex}" onclick={() => pick(c.id)}>
							<span class="dot"></span>
							<span class="name">{c.name_vi}</span>
							<span class="st {p?.status ?? 'none'}">{p ? statusBadge(p.status).label : 'chưa có'}</span>
						</button>
					</li>
				{/each}
			</ul>

			{#if draft}
				<div class="edit" style="--c:{member?.color_hex ?? '#3fd9b0'}">
					<h4>
						{member?.name_vi ?? castId}
						<span class="meta">{draft.id} · {saved ? statusBadge(saved.status).label : 'chưa lưu'}</span>
					</h4>
					<label class="f">
						<span>Giọng mẫu</span>
						<select class="select" bind:value={draft.ref_scene_id}>
							<option value="">chưa chọn</option>
							{#each voiceItems as it (it.id)}<option value={it.id}>{it.title || it.id} · {statusBadge(it.status).label}</option>{/each}
						</select>
					</label>
					{#if refItem}<audio class="aud" src={mediaUrl(refItem.file_path)} controls preload="metadata"></audio>{/if}
					<div class="f">
						<span>Nạp giọng mẫu</span>
						<span class="row">
							<input class="input" bind:value={importPath} placeholder="đường dẫn .wav / .mp3 / .flac" />
							<button class="btn btn-sm" onclick={importRef} disabled={busy || !importPath.trim()}>Nạp vào kho</button>
						</span>
					</div>
					<label class="f"><span>Lời giọng mẫu</span><textarea class="textarea" rows="2" bind:value={draft.ref_text} placeholder="đúng từng chữ trong đoạn giọng mẫu"></textarea></label>
					<label class="f">
						<span>Tốc độ</span>
						<span class="row">
							<input type="range" min="0.5" max="2" step="0.05" bind:value={draft.params.speed} />
							<input class="input num" type="number" min="0.1" max="4" step="0.05" bind:value={draft.params.speed} />
						</span>
					</label>
					<label class="f"><span>Seed</span><input class="input num" type="number" step="1" bind:value={draft.params.seed} /></label>
					<label class="f">
						<span>Thông số thêm</span>
						<textarea class="textarea mono {parseExtra(extraText) ? '' : 'bad'}" rows="2" bind:value={extraText} placeholder={'{ "num_step": 32, "guidance_scale": 2 }'}></textarea>
					</label>

					<div class="review">
						<button class="btn btn-sm btn-brass" onclick={() => save()} disabled={busy || !dirty}>Lưu</button>
						{#if saved?.status === 'khoa'}
							<button class="btn btn-sm" onclick={() => save('nhap')} disabled={busy}>Mở khóa</button>
						{:else}
							<button class="btn btn-sm" onclick={() => save('duyet')} disabled={busy || saved?.status === 'duyet'}>Duyệt</button>
							<button class="btn btn-sm" onclick={() => save('khoa')} disabled={busy || !draft.ref_scene_id}>Chốt 🔒</button>
						{/if}
					</div>

					<h4>Nghe thử</h4>
					<div class="row">
						<input class="input" bind:value={sample} aria-label="Câu nghe thử" />
						<button
							class="btn btn-sm"
							onclick={preview}
							disabled={busy || !saved || dirty || !sample.trim() || previewJob !== null}
							title={!saved || dirty ? 'Lưu hồ sơ trước khi nghe thử' : 'Xếp 1 câu mẫu vào hàng GPU'}
						>
							{previewJob !== null ? `Đang chờ job #${previewJob}…` : '▶ Nghe thử'}
						</button>
					</div>
					{#if previewPath}<audio class="aud" src={mediaUrl(previewPath)} controls autoplay></audio>{/if}
				</div>
			{/if}
		</div>
	</div>
</div>

<style>
	.room-backdrop {
		position: fixed;
		inset: 0;
		background: rgba(4, 6, 10, 0.72);
		display: grid;
		place-items: center;
		z-index: 50;
	}
	.room {
		width: min(860px, 94vw);
		max-height: 90vh;
		display: flex;
		flex-direction: column;
		gap: 10px;
		padding: 16px;
		border: 1px solid var(--brass-line-strong);
		border-radius: var(--radius-lg);
		background: var(--obs-base);
		color: var(--text-primary);
		font-size: 13px;
	}
	.top {
		display: flex;
		align-items: center;
		gap: 10px;
	}
	.top .meta {
		flex: 1;
	}
	.meta {
		color: var(--text-muted);
		font-size: 11px;
		text-transform: none;
		letter-spacing: 0;
	}
	.body {
		display: grid;
		grid-template-columns: 220px 1fr;
		gap: 14px;
		min-height: 0;
		overflow: auto;
	}
	.cast {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 4px;
	}
	.who {
		display: grid;
		grid-template-columns: 10px 1fr auto;
		gap: 8px;
		align-items: center;
		width: 100%;
		padding: 7px 9px;
		border-radius: var(--radius-sm);
		border: 1px solid #222a3b;
		background: var(--obs-panel);
		color: var(--text-primary);
		font: inherit;
		text-align: left;
		cursor: pointer;
	}
	.who.on {
		border-color: var(--c);
		box-shadow: inset 3px 0 0 var(--c);
	}
	.dot {
		width: 8px;
		height: 8px;
		border-radius: 50%;
		background: var(--c);
	}
	.name {
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.st {
		font-size: 11px;
		color: var(--text-muted);
	}
	.st.duyet {
		color: var(--emerald-ok);
	}
	.st.khoa {
		color: var(--brass-bright);
	}
	.edit {
		display: flex;
		flex-direction: column;
		gap: 7px;
		border: 1px solid #222a3b;
		border-top: 2px solid var(--c);
		border-radius: var(--radius-md);
		background: var(--obs-panel);
		padding: 12px;
	}
	h4 {
		margin: 4px 0 2px;
		font-size: 11px;
		letter-spacing: 0.12em;
		text-transform: uppercase;
		color: var(--text-secondary);
		display: flex;
		justify-content: space-between;
		gap: 6px;
	}
	.f {
		display: grid;
		grid-template-columns: 110px 1fr;
		gap: 6px;
		align-items: center;
		color: var(--text-secondary);
		font-size: 12px;
	}
	.row {
		display: flex;
		gap: 6px;
		align-items: center;
	}
	.row .input {
		flex: 1;
	}
	.num {
		width: 90px;
		flex: none;
	}
	.mono {
		font-family: var(--font-mono);
		font-size: 11.5px;
	}
	.bad {
		border-color: var(--crimson-err);
	}
	.aud {
		width: 100%;
		height: 30px;
	}
	.review {
		display: flex;
		gap: 6px;
		flex-wrap: wrap;
		margin-top: 4px;
	}
</style>
