<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { api, isTauriRuntime, mediaUrl } from '$lib/ipc';
	import { filterScenes, formatBytes, KIND_LABELS, sceneActions, statusBadge, type SceneAction } from '$lib/sceneLibrary';
	import type { ReviewStatus, SceneItem, SceneKind } from '$lib/types';
	import GlbReviewViewer from './GlbReviewViewer.svelte';

	interface Props {
		onNotify: (message: string, isError?: boolean) => void;
	}
	let { onNotify }: Props = $props();

	const CAST: [string, string][] = [
		['okita', 'Okita'],
		['unikey', 'Unikey'],
		['dona', 'Dona'],
		['pha', 'Pha'],
		['arya', 'Arya'],
		['tom', 'Tom'],
		['fiora', 'Fiora']
	];
	const KIND_BY_EXT: Record<string, SceneKind> = {
		mp4: 'clip', webm: 'clip', mov: 'clip', mkv: 'clip',
		png: 'still', jpg: 'still', jpeg: 'still', webp: 'still',
		wav: 'voice', mp3: 'bgm', ogg: 'bgm', opus: 'voice', flac: 'bgm', m4a: 'bgm',
		glb: 'model3d', gltf: 'model3d', svg: 'overlay'
	};

	let items = $state<SceneItem[]>([]);
	let loading = $state(false);
	let busy = $state(false);
	let fKind = $state<SceneKind | ''>('');
	let fStatus = $state<ReviewStatus | ''>('');
	// ô type="number": Svelte gán số, ô trống ra null/undefined
	let fChapter = $state<number | null | undefined>(null);
	let fCharacter = $state('');
	let fText = $state('');
	let importKind = $state<SceneKind | ''>('');
	let importPath = $state('');
	let dragActive = $state(false);
	let selectedId = $state<string | null>(null);
	let edit = $state({ title: '', chapter: '', characters: '', tags: '' });

	const shown = $derived(
		filterScenes(items, {
			kind: fKind,
			status: fStatus,
			chapter: typeof fChapter === 'number' && Number.isFinite(fChapter) ? fChapter : null,
			character: fCharacter,
			text: fText
		})
	);
	const selected = $derived(items.find((i) => i.id === selectedId) ?? null);
	const selectedKey = $derived(selected?.id ?? null);

	// chỉ nạp lại ô sửa khi đổi sang mục khác; đổi trạng thái / tải lại không được xóa chữ đang gõ
	$effect(() => {
		if (!selectedKey) return;
		const it = untrack(() => selected);
		if (!it) return;
		edit = {
			title: it.title,
			chapter: it.chapter == null ? '' : String(it.chapter),
			characters: it.characters.join(', '),
			tags: it.tags.join(', ')
		};
	});

	const errText = (e: unknown) => (e instanceof Error ? e.message : String(e));

	async function reload() {
		if (!isTauriRuntime()) return;
		loading = true;
		try {
			items = await api.sceneList({});
		} catch (e) {
			onNotify(errText(e), true);
		} finally {
			loading = false;
		}
	}

	async function importPaths(paths: string[]) {
		if (busy) return;
		busy = true;
		let ok = 0;
		try {
			for (const p of paths) {
				const ext = p.split('.').pop()?.toLowerCase() ?? '';
				const kind = importKind || KIND_BY_EXT[ext];
				if (!kind) {
					onNotify(`Không đoán được loại cho ${p}; chọn loại trước khi thả.`, true);
					continue;
				}
				try {
					const it = await api.sceneImport(p, { kind });
					selectedId = it.id;
					ok++;
				} catch (e) {
					onNotify(errText(e), true);
				}
			}
			if (ok) onNotify(`Đã nhập ${ok} mục vào Kho cảnh (trạng thái Nháp).`);
			await reload();
		} finally {
			busy = false;
		}
	}

	async function importInbox() {
		busy = true;
		try {
			const r = await api.sceneImportInbox();
			const rej = r.rejected.map((x) => `${x.dir}: ${x.reason}`).join(' · ');
			onNotify(
				`Hộp thư: nhập ${r.imported.length} mục${r.rejected.length ? `, bỏ qua ${r.rejected.length} (${rej})` : ''}.`,
				r.rejected.length > 0 && r.imported.length === 0
			);
			await reload();
		} catch (e) {
			onNotify(errText(e), true);
		} finally {
			busy = false;
		}
	}

	const splitList = (s: string) =>
		s
			.split(',')
			.map((x) => x.trim())
			.filter(Boolean);

	async function saveMeta() {
		if (!selected) return;
		const ch = edit.chapter.trim();
		if (ch !== '' && !/^[1-9]\d*$/.test(ch)) {
			onNotify('Chương phải là số nguyên dương.', true);
			return;
		}
		busy = true;
		try {
			const it = await api.sceneUpdate(selected.id, {
				title: edit.title.trim(),
				chapter: ch === '' ? null : Number(ch),
				clear_chapter: ch === '',
				characters: splitList(edit.characters),
				tags: splitList(edit.tags)
			});
			items = items.map((x) => (x.id === it.id ? it : x));
			onNotify(`Đã lưu thông tin ${it.id}.`);
		} catch (e) {
			onNotify(errText(e), true);
		} finally {
			busy = false;
		}
	}

	async function act(it: SceneItem, a: SceneAction) {
		if (a === 'xoa' && !confirm(`Dời "${it.title || it.id}" vào thùng rác library/_trash? Câu thoại nào còn trỏ tới mục này sẽ báo lỗi kiểm tuyến.`)) return;
		busy = true;
		try {
			if (a === 'xoa') {
				await api.sceneDelete(it.id);
				items = items.filter((x) => x.id !== it.id);
				if (selectedId === it.id) selectedId = null;
				onNotify(`Đã dời ${it.id} vào thùng rác.`);
			} else {
				const next: ReviewStatus = a === 'mo_khoa' ? 'nhap' : a;
				const up = await api.sceneSetStatus(it.id, next);
				items = items.map((x) => (x.id === up.id ? up : x));
			}
		} catch (e) {
			onNotify(errText(e), true);
		} finally {
			busy = false;
		}
	}

	const ACTION_LABEL: Record<SceneAction, string> = {
		duyet: 'Duyệt',
		nhap: 'Về Nháp',
		khoa: 'Khóa 🔒',
		mo_khoa: 'Mở khóa',
		xoa: 'Xóa'
	};
	const fileName = (p: string) => p.split(/[\\/]/).pop() ?? p;

	onMount(() => {
		void reload();
		let unlisten: (() => void) | null = null;
		let cancelled = false;
		if (isTauriRuntime()) {
			(async () => {
				try {
					const { getCurrentWebview } = await import('@tauri-apps/api/webview');
					const fn = await getCurrentWebview().onDragDropEvent(async (event) => {
						if (event.payload.type === 'enter' || event.payload.type === 'over') dragActive = true;
						else if (event.payload.type === 'leave') dragActive = false;
						else if (event.payload.type === 'drop') {
							dragActive = false;
							if (event.payload.paths?.length && !untrack(() => busy)) await importPaths(event.payload.paths);
						}
					});
					if (cancelled) fn();
					else unlisten = fn;
				} catch {
					// không có kéo-thả thì vẫn dán đường dẫn được
				}
			})();
		}
		return () => {
			cancelled = true;
			unlisten?.();
		};
	});
</script>

<section class="lib" class:drag={dragActive} data-testid="scene-library">
	<header class="lib-head">
		<div>
			<h2>Kho cảnh</h2>
			<p>Mục dùng chung cho Visual Novel và phim bộ. AI không đổi được trạng thái, không sửa được mục đã khóa.</p>
		</div>
		<div class="head-actions">
			<button class="btn btn-sm" onclick={reload} disabled={loading}>{loading ? 'Đang đọc…' : 'Tải lại'}</button>
			<button class="btn btn-sm btn-cyan" onclick={importInbox} disabled={busy} data-testid="scene-import-inbox">Nhập hộp thư</button>
		</div>
	</header>

	<div class="toolbar">
		<select class="select" bind:value={fKind} aria-label="Lọc loại">
			<option value="">Mọi loại</option>
			{#each Object.entries(KIND_LABELS) as [k, label]}<option value={k}>{label}</option>{/each}
		</select>
		<select class="select" bind:value={fStatus} aria-label="Lọc trạng thái">
			<option value="">Mọi trạng thái</option>
			<option value="nhap">Nháp</option>
			<option value="duyet">Đã duyệt</option>
			<option value="khoa">Đã khóa</option>
		</select>
		<input class="input narrow" type="number" min="1" placeholder="Chương" bind:value={fChapter} aria-label="Lọc chương" />
		<select class="select" bind:value={fCharacter} aria-label="Lọc nhân vật">
			<option value="">Mọi nhân vật</option>
			{#each CAST as [id, name]}<option value={id}>{name}</option>{/each}
		</select>
		<input class="input" placeholder="Tìm theo tên hoặc thẻ…" bind:value={fText} />
		<span class="count">{shown.length} / {items.length} mục</span>
	</div>

	<div class="body">
		<div class="grid-wrap">
			<div class="drop">
				<span>Kéo tệp vào đây hoặc dán đường dẫn:</span>
				<input class="input" placeholder="E:\…\clip.mp4" bind:value={importPath} />
				<select class="select narrow" bind:value={importKind} aria-label="Loại khi nhập">
					<option value="">Tự đoán loại</option>
					{#each Object.entries(KIND_LABELS) as [k, label]}<option value={k}>{label}</option>{/each}
				</select>
				<button
					class="btn btn-sm btn-brass"
					disabled={busy || !importPath.trim()}
					onclick={() => importPaths([importPath.trim().replace(/^"|"$/g, '')]).then(() => (importPath = ''))}>Nhập</button
				>
			</div>

			{#if !isTauriRuntime()}
				<p class="empty">Trang này cần chạy trong akunarch.exe.</p>
			{:else if items.length === 0 && !loading}
				<p class="empty">Kho còn trống. Kéo tệp vào, hoặc bấm "Nhập hộp thư" để lấy clip FilmForge nộp ở library/inbox.</p>
			{/if}

			<div class="grid">
				{#each shown as it (it.id)}
					{@const b = statusBadge(it.status)}
					<button class="card" class:sel={it.id === selectedId} class:locked={it.status === 'khoa'} onclick={() => (selectedId = it.id)}>
						<div class="thumb">
							{#if it.kind === 'still' || it.kind === 'manga' || (it.kind === 'overlay' && !/\.(webm|mov)$/i.test(it.file_path))}
								<img src={mediaUrl(it.file_path, it.updated_at)} alt={it.title} loading="lazy" />
							{:else}
								<span class="kind-big">{KIND_LABELS[it.kind]}</span>
							{/if}
							<span class="badge {b.tone}">{b.label}</span>
						</div>
						<div class="meta">
							<strong title={it.title}>{it.title || it.id}</strong>
							<small>
								{KIND_LABELS[it.kind]}{it.chapter != null ? ` · Ch.${it.chapter}` : ''}{it.characters.length
									? ` · ${it.characters.join(', ')}`
									: ''}
							</small>
						</div>
					</button>
				{/each}
			</div>
		</div>

		<aside class="detail">
			{#if selected}
				{@const b = statusBadge(selected.status)}
				<div class="preview">
					{#if selected.kind === 'clip' || (selected.kind === 'overlay' && /\.(webm|mov)$/i.test(selected.file_path))}
						<video src={mediaUrl(selected.file_path)} controls preload="metadata"><track kind="captions" /></video>
					{:else if selected.kind === 'voice' || selected.kind === 'bgm'}
						<audio src={mediaUrl(selected.file_path)} controls preload="metadata"></audio>
					{:else if selected.kind === 'model3d'}
						<div class="glb"><GlbReviewViewer path={selected.file_path} cacheKey={selected.updated_at} /></div>
					{:else}
						<img src={mediaUrl(selected.file_path, selected.updated_at)} alt={selected.title} />
					{/if}
				</div>
				<div class="row-head">
					<span class="badge {b.tone}">{b.label}</span>
					<code>{selected.id}</code>
				</div>
				<label>Tên<input class="input" bind:value={edit.title} /></label>
				<label>Chương<input class="input" inputmode="numeric" bind:value={edit.chapter} /></label>
				<label>Nhân vật (mã, cách nhau dấu phẩy)<input class="input" bind:value={edit.characters} placeholder="pha, fiora" /></label>
				<label>Thẻ<input class="input" bind:value={edit.tags} /></label>
				<div class="actions">
					<button class="btn btn-sm btn-brass" disabled={busy} onclick={saveMeta}>Lưu thông tin</button>
					{#each sceneActions(selected.status) as a}
						<button class="btn btn-sm" class:danger={a === 'xoa'} disabled={busy} onclick={() => act(selected, a)}>{ACTION_LABEL[a]}</button>
					{/each}
				</div>
				<dl>
					<dt>Tệp</dt><dd class="mono" title={selected.file_path}>{fileName(selected.file_path)}</dd>
					<dt>Dung lượng</dt><dd>{formatBytes(selected.byte_size)}</dd>
					{#if selected.duration_sec != null}<dt>Thời lượng</dt><dd>{selected.duration_sec.toFixed(1)} giây</dd>{/if}
					<dt>Nguồn</dt><dd>{selected.source_app}</dd>
					<dt>Cập nhật</dt><dd>{new Date(selected.updated_at).toLocaleString('vi-VN')}</dd>
				</dl>
			{:else}
				<p class="empty">Chọn một mục để xem thử, sửa thông tin, duyệt hoặc khóa.</p>
			{/if}
		</aside>
	</div>
</section>

<style>
	.lib {
		display: flex;
		flex-direction: column;
		gap: 10px;
		height: 100%;
		min-height: 0;
	}
	.lib.drag {
		outline: 2px dashed var(--brass-bright);
		outline-offset: -4px;
	}
	.lib-head {
		display: flex;
		justify-content: space-between;
		align-items: flex-start;
		gap: 12px;
	}
	.lib-head h2 {
		margin: 0;
		color: var(--brass-bright);
		font-size: 18px;
	}
	.lib-head p {
		margin: 2px 0 0;
		color: var(--text-muted);
		font-size: 12px;
	}
	.head-actions {
		display: flex;
		gap: 6px;
	}
	.toolbar,
	.drop {
		display: flex;
		gap: 6px;
		align-items: center;
	}
	.toolbar .select {
		width: auto;
	}
	.narrow {
		width: 110px !important;
		flex: none;
	}
	.count {
		white-space: nowrap;
		color: var(--text-muted);
		font-size: 12px;
	}
	.body {
		display: grid;
		grid-template-columns: 1fr 320px;
		gap: 12px;
		flex: 1;
		min-height: 0;
	}
	.grid-wrap {
		display: flex;
		flex-direction: column;
		gap: 10px;
		min-height: 0;
		overflow-y: auto;
	}
	.drop {
		padding: 8px 10px;
		border: 1px dashed var(--brass-line);
		border-radius: var(--radius-sm);
		background: var(--obs-base);
		font-size: 12px;
		color: var(--text-secondary);
	}
	.drop span {
		white-space: nowrap;
	}
	.grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
		gap: 10px;
	}
	.card {
		all: unset;
		cursor: pointer;
		display: flex;
		flex-direction: column;
		border: 1px solid var(--brass-line);
		border-radius: var(--radius-md);
		background: var(--obs-card);
		overflow: hidden;
	}
	.card:hover {
		border-color: var(--brass-line-strong);
	}
	.card.sel {
		border-color: var(--brass-bright);
		box-shadow: 0 0 0 1px var(--brass-bright);
	}
	.card.locked {
		background: linear-gradient(180deg, rgba(212, 168, 83, 0.07), transparent 60%), var(--obs-card);
	}
	.thumb {
		position: relative;
		aspect-ratio: 16 / 10;
		background: var(--obs-base);
		display: grid;
		place-items: center;
	}
	.thumb img {
		width: 100%;
		height: 100%;
		object-fit: cover;
	}
	.kind-big {
		color: var(--cyan-arcane);
		font-weight: 600;
		letter-spacing: 0.06em;
	}
	.badge {
		position: absolute;
		top: 6px;
		left: 6px;
		font-size: 11px;
		padding: 1px 8px;
		border-radius: 999px;
		background: rgba(0, 0, 0, 0.65);
	}
	.row-head .badge {
		position: static;
	}
	.badge.muted {
		color: #b9c1d2;
	}
	.badge.ok {
		color: #6fdc83;
	}
	.badge.brass {
		color: var(--brass-bright);
	}
	.meta {
		padding: 7px 9px;
		display: flex;
		flex-direction: column;
		gap: 2px;
		min-width: 0;
	}
	.meta strong {
		font-size: 12.5px;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.meta small {
		color: var(--text-muted);
		font-size: 11px;
	}
	.detail {
		display: flex;
		flex-direction: column;
		gap: 8px;
		padding: 12px;
		border: 1px solid var(--brass-line);
		border-radius: var(--radius-md);
		background: var(--obs-panel);
		overflow-y: auto;
		min-height: 0;
	}
	.preview img,
	.preview video {
		width: 100%;
		border-radius: var(--radius-sm);
		background: #000;
	}
	.preview audio {
		width: 100%;
	}
	.glb {
		height: 240px;
	}
	.row-head {
		display: flex;
		justify-content: space-between;
		align-items: center;
	}
	.row-head code {
		color: var(--text-muted);
		font-size: 11px;
	}
	label {
		display: flex;
		flex-direction: column;
		gap: 3px;
		font-size: 11.5px;
		color: var(--text-muted);
	}
	.actions {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
	}
	.danger {
		color: #ff8b8b;
	}
	dl {
		display: grid;
		grid-template-columns: auto 1fr;
		gap: 3px 10px;
		margin: 4px 0 0;
		font-size: 12px;
	}
	dt {
		color: var(--text-muted);
	}
	dd {
		margin: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.empty {
		color: var(--text-muted);
		font-size: 12.5px;
	}
</style>
