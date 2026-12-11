<script lang="ts">
	/**
	 * Trường quay VN v2 (Đợt 5, theo bản mẫu docs/vn-phim/mockups/studio.html): Bộ → Tuyến → Tập, sơ đồ nhánh,
	 * thẻ câu có trạng thái duyệt, mốc canon theo chương, kiểm tuyến, đóng gói, xem thử chơi bằng lõi `vn/engine`.
	 * Gọi từ app nên lệnh không gửi actor (= anh): sửa được câu khóa, đổi được trạng thái.
	 */
	import { onMount } from 'svelte';
	import { listen } from '@tauri-apps/api/event';
	import { api, isTauriRuntime, mediaUrl } from '$lib/ipc';
	import { advance, availableChoices, choose, createState, isEnding, type VnPlayState } from '$lib/vn/engine';
	import { blankEpisode, blankNode, issuesByNode, layoutGraph, NODE_H, NODE_W, statusCounts, voiceState } from '$lib/vn/studio';
	import { keepDraftAfterVoice, lineVoiceBlock, voiceableLines } from '$lib/vn/voice';
	import { statusBadge } from '$lib/sceneLibrary';
	import VnStage3D from './VnStage3D.svelte';
	import VnVoiceRoom from './VnVoiceRoom.svelte';
	import type {
		ReviewStatus,
		SceneItem,
		SceneKind,
		VnChoiceV2,
		VnEpisodeV2,
		VnLintIssueV2,
		VnNodeV2,
		VnSceneKind,
		VnSeries,
		VnSlot,
		VoiceProfile
	} from '$lib/types';

	interface Props {
		onNotify: (msg: string, isError?: boolean) => void;
	}
	let { onNotify }: Props = $props();

	const KIND_VI: Record<VnSceneKind, string> = { clip: 'Clip', stage3d: 'Sân khấu 3D', manga: 'Manga' };
	const KIND_ASSET: Record<VnSceneKind, SceneKind> = { clip: 'clip', stage3d: 'still', manga: 'manga' };
	const SLOTS: [VnSlot, string][] = [
		['left', 'Trái'],
		['center', 'Giữa'],
		['right', 'Phải']
	];
	const VOICE_VI = { ok: 'Có giọng', stale: 'Giọng lỗi thời', none: 'Chưa lồng giọng', legacy: 'Giọng bản cũ' };
	const STATUS_DOT: Record<ReviewStatus, string> = { nhap: '#7b859b', duyet: '#40c057', khoa: '#d4a853' };

	let seriesSlug = $state('akunalia');
	let series = $state<VnSeries | null>(null);
	let ep = $state<VnEpisodeV2 | null>(null);
	let items = $state<Record<string, SceneItem>>({});
	let issues = $state<VnLintIssueV2[]>([]);
	let selId = $state<string | null>(null);
	let draft = $state<VnNodeV2 | null>(null);
	let filter = $state<'all' | ReviewStatus | 'err'>('all');
	let busy = $state(false);
	let newEp = $state<{ slug: string; chapter: number } | null>(null);
	let play = $state<VnPlayState | null>(null);
	let profiles = $state<VoiceProfile[]>([]);
	let voiceRoom = $state(false);
	/** Job lồng tiếng đang chờ trong hàng GPU (mã job → mã câu), để tải lại tập khi job xong. */
	let voiceJobs = $state<Record<number, string>>({});

	const cast = $derived(series?.cast ?? []);
	const castOf = (id: string) => cast.find((c) => c.id === id);
	/** Tên gọi ngắn theo mã (Okita, Pha, Fiora…); họ tên đầy đủ không cùng thứ tự họ/tên nên không cắt chữ được. */
	const shortName = (id: string) => (castOf(id) ? id.charAt(0).toUpperCase() + id.slice(1) : id);
	const canon = $derived(series?.canon.find((c) => c.chapter === ep?.chapter) ?? null);
	const graph = $derived(ep ? layoutGraph(ep) : null);
	const byNode = $derived(issuesByNode(issues));
	const errors = $derived(issues.filter((i) => i.severity === 'error'));
	const counts = $derived(ep ? statusCounts(ep.nodes) : { all: 0, nhap: 0, duyet: 0, khoa: 0 });
	const cards = $derived(
		(ep?.nodes ?? []).filter((n) =>
			filter === 'all' ? true : filter === 'err' ? byNode.get(n.id)?.some((i) => i.severity === 'error') : n.status === filter
		)
	);
	const dirty = $derived(Boolean(draft && ep && JSON.stringify(draft) !== JSON.stringify(ep.nodes.find((n) => n.id === draft!.id))));
	const libOf = (kind: SceneKind) => Object.values(items).filter((i) => i.kind === kind);
	const voiceBlock = $derived(draft ? lineVoiceBlock(draft, cast, profiles) : null);
	const voiceItem = $derived(draft?.voice_scene_id ? items[draft.voice_scene_id] : undefined);
	const draftVoice = $derived(draft ? voiceState(draft, issues) : 'none');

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

	async function loadItems() {
		const list = (await run('Đọc Kho cảnh', () => api.sceneList({}))) ?? [];
		items = Object.fromEntries(list.map((i) => [i.id, i]));
	}

	async function openSeries() {
		const s = await run('Mở bộ VN', () => api.vn2SeriesGet(seriesSlug.trim()));
		if (!s) return;
		series = s;
		ep = null;
		draft = null;
		issues = [];
		await loadProfiles();
		const first = s.routes[0]?.episode_slugs[0];
		if (first) await openEpisode(first);
	}

	async function openEpisode(slug: string) {
		const e = await run('Mở tập', () => api.vn2EpisodeGet(series!.slug, slug));
		if (!e) return;
		ep = e;
		select(e.entry_node_id || e.nodes[0]?.id || null);
		await lint();
	}

	async function lint() {
		if (!ep || !series) return;
		issues = (await run('Kiểm tuyến', () => api.vn2Lint(series!.slug, ep!.slug))) ?? [];
	}

	function select(id: string | null, scroll = false) {
		selId = id;
		const n = ep?.nodes.find((x) => x.id === id);
		draft = n ? structuredClone($state.snapshot(n)) : null;
		if (scroll && id) requestAnimationFrame(() => document.getElementById(`vn2-card-${id}`)?.scrollIntoView({ block: 'center', behavior: 'smooth' }));
	}

	const EP_META = ['title_vi', 'title_en', 'synopsis_vi', 'synopsis_en', 'chapter', 'entry_node_id', 'vars', 'bgm_scene_id'] as const;

	/**
	 * Nhận tập vừa ghi từ lõi. `fromMeta` = vừa lưu thông tin tập/tạo tập (lấy hết từ đĩa, tải lại bộ vì tuyến có thể đổi);
	 * còn lại (lưu/duyệt/xóa câu) giữ phần thông tin tập + dàn/mốc anh đang sửa dở ở cột trái, chưa bấm lưu.
	 */
	async function afterEpisode(e: VnEpisodeV2 | undefined, keep = selId, fromMeta = false) {
		if (!e) return;
		if (fromMeta || !ep || ep.slug !== e.slug) {
			ep = e;
			series = (await run('Đọc bộ VN', () => api.vn2SeriesGet(series!.slug))) ?? series;
		} else {
			const local = $state.snapshot(ep);
			ep = { ...e, ...Object.fromEntries(EP_META.map((k) => [k, local[k]])) } as VnEpisodeV2;
		}
		select(e.nodes.some((n) => n.id === keep) ? keep : e.nodes[0]?.id ?? null);
		await lint();
	}

	async function saveNode(status?: ReviewStatus) {
		if (!draft || !ep || !series) return;
		const node = { ...$state.snapshot(draft), ...(status ? { status } : {}) };
		await afterEpisode(await run('Lưu câu', () => api.vn2NodeUpsert(series!.slug, ep!.slug, node)), node.id);
		if (status) onNotify(`Câu ${node.id}: ${statusBadge(status).label}`);
	}

	async function addNode() {
		if (!ep || !series) return;
		const n = blankNode(ep.nodes);
		if (draft && !draft.next_node_id && !draft.ending && draft.choices.length === 0) draft.next_node_id = n.id;
		if (dirty) await saveNode();
		await afterEpisode(await run('Thêm câu', () => api.vn2NodeUpsert(series!.slug, ep!.slug, n)), n.id);
	}

	async function deleteNode() {
		if (!draft || !ep || !series) return;
		if (!confirm(`Xóa câu ${draft.id}? Câu khác trỏ tới nó sẽ báo lỗi kiểm tuyến.`)) return;
		await afterEpisode(await run('Xóa câu', () => api.vn2NodeDelete(series!.slug, ep!.slug, draft!.id)), null);
	}

	async function saveEpisodeMeta() {
		if (!ep || !series) return;
		// Câu thoại lấy bản mới nhất trên đĩa (AI có thể vừa sửa qua MCP), chỉ đè phần thông tin tập anh sửa ở đây.
		const local = $state.snapshot(ep);
		const saved = await run('Lưu tập', async () => {
			const disk = await api.vn2EpisodeGet(series!.slug, local.slug);
			return api.vn2EpisodeSave(series!.slug, { ...disk, ...Object.fromEntries(EP_META.map((k) => [k, local[k]])) } as VnEpisodeV2);
		});
		await afterEpisode(saved, selId, true);
		if (saved) onNotify('Đã lưu thông tin tập.');
	}

	async function saveSeries() {
		if (!series) return;
		const s = await run('Lưu bộ VN', () => api.vn2SeriesSave($state.snapshot(series!)));
		if (s) {
			series = s;
			onNotify('Đã lưu dàn nhân vật và mốc canon.');
			await lint();
		}
	}

	async function createEpisode() {
		if (!newEp || !series) return;
		const e = blankEpisode(series.slug, newEp.slug.trim(), Number(newEp.chapter) || 0);
		const saved = await run('Tạo tập', () => api.vn2EpisodeSave(series!.slug, e));
		newEp = null;
		await afterEpisode(saved, null, true);
	}

	async function pack() {
		if (!ep || !series) return;
		const r = await run('Đóng gói', () => api.vn2Pack(series!.slug, ep!.slug));
		if (!r) return;
		const mb = (r.size_bytes / 1_048_576).toFixed(2);
		const streamed = (r.streamed.reduce((s, x) => s + x.byte_size, 0) / 1_048_576).toFixed(1);
		onNotify(`Đã đóng gói ${mb} MB (+ ${r.streamed.length} tệp phát theo cảnh, ${streamed} MB) → ${r.zip_path}`);
		if (r.warnings.length) onNotify(`Lưu ý khi đóng gói: ${r.warnings.slice(0, 3).join(' · ')}`, true);
	}

	async function pushDraft() {
		if (!ep || !series) return;
		const r = await run('Đẩy Nháp Selorson', () => api.vn2PushDraft(series!.slug, ep!.slug));
		if (r) onNotify(`Đã đẩy tập ${ep.slug} sang Selorson ở trạng thái Nháp; anh duyệt trong Selorson Admin › Visual Novel.`);
	}

	async function loadProfiles() {
		if (!series) return;
		profiles = (await run('Đọc hồ sơ giọng', () => api.voiceProfilesGet(series!.slug))) ?? profiles;
	}

	/** Xếp câu vào hàng GPU (OmniVoice). Chữ đang sửa phải lưu trước: worker lồng đúng chữ trên đĩa lúc chạy. */
	async function enqueueVoice(ids: string[], retake = 0) {
		if (!ep || !series || ids.length === 0) return;
		const jobs = await run('Lồng tiếng', () => api.voiceEnqueueLines(series!.slug, ep!.slug, ids, retake));
		if (!jobs) return;
		jobs.forEach((j, i) => (voiceJobs[Number(j)] = ids[i]));
		onNotify(`Đã xếp ${jobs.length} câu vào hàng GPU (job ${jobs.map((j) => `#${j}`).join(', ')}); xong tự gắn giọng vào câu.`);
	}

	function voiceAll() {
		if (!ep || !series) return;
		const r = voiceableLines(ep, cast, profiles, issues);
		const skip = r.skipped.length ? ` Bỏ qua ${r.skipped.length} câu: ${r.skipped.slice(0, 4).map((x) => `${x.id} (${x.reason})`).join('; ')}${r.skipped.length > 4 ? '…' : ''}` : '';
		if (!r.ids.length) {
			onNotify(`Không còn câu nào cần lồng.${skip}`, r.skipped.length > 0);
			return;
		}
		if (!confirm(`Xếp ${r.ids.length} câu chưa có giọng hoặc giọng lỗi thời vào hàng GPU (OmniVoice)?${skip}`)) return;
		void enqueueVoice(r.ids);
	}

	async function approveVoice() {
		if (!voiceItem) return;
		const it = await run('Duyệt giọng', () => api.sceneSetStatus(voiceItem!.id, 'duyet'));
		if (it) items[it.id] = it;
	}

	/** Job lồng tiếng xong: lấy tập + kho mới, giữ nguyên câu anh đang sửa dở. */
	async function afterVoiceJob(jobId: number, status: string) {
		const nodeId = voiceJobs[jobId];
		delete voiceJobs[jobId];
		if (status !== 'completed') {
			const job = await run('Đọc job lồng tiếng', () => api.gpuGetJob(jobId));
			onNotify(`Lồng câu ${nodeId} hỏng: ${job?.error_log.split('\n').slice(-2).join(' ') ?? status}`, true);
		}
		if (!ep || !series) return;
		const keep = dirty ? $state.snapshot(draft) : null;
		await loadItems();
		await afterEpisode(await run('Tải lại tập', () => api.vn2EpisodeGet(series!.slug, ep!.slug)));
		if (keep && keep.id === selId) draft = keepDraftAfterVoice(keep, ep?.nodes.find((n) => n.id === keep.id));
	}

	function addMilestone() {
		if (!series || !ep) return;
		let c = series.canon.find((x) => x.chapter === ep!.chapter);
		if (!c) {
			series.canon.push({ chapter: ep.chapter, milestones: [] });
			c = series.canon[series.canon.length - 1];
		}
		c.milestones.push({ id: `M${c.milestones.length + 1}`, order: c.milestones.length + 1, summary_vi: '', timeline: 1 });
	}

	function addChoice() {
		if (!draft) return;
		const ch: VnChoiceV2 = { id: `c${draft.choices.length + 1}`, label_vi: '', label_en: '', target_node_id: '', effects: [], require: null, grant_shard_id: null };
		draft.choices.push(ch);
		draft.next_node_id = null;
	}

	function edgePath(a: { x: number; y: number }, b: { x: number; y: number }) {
		const x1 = a.x + NODE_W / 2,
			x2 = b.x - NODE_W / 2,
			mx = (x1 + x2) / 2;
		return `M${x1} ${a.y} C ${mx} ${a.y}, ${mx} ${b.y}, ${x2} ${b.y}`;
	}

	function startPlay() {
		if (!ep) return;
		try {
			play = createState($state.snapshot(ep));
		} catch (err) {
			onNotify(`Xem thử: ${err instanceof Error ? err.message : String(err)}`, true);
		}
	}
	const playNode = $derived(play && ep ? ep.nodes.find((n) => n.id === play!.nodeId) : null);

	onMount(() => {
		void loadItems().then(openSeries);
		if (!isTauriRuntime()) return;
		let off: (() => void) | undefined;
		let gone = false;
		void listen<{ job_id: number; mode: string; status: string }>('akunarch://gpu-job-finished', (ev) => {
			if (ev.payload.mode === 'tts_omnivoice' && ev.payload.job_id in voiceJobs) void afterVoiceJob(ev.payload.job_id, ev.payload.status);
		})
			.then((u) => (gone ? u() : (off = u)))
			.catch(() => {});
		return () => {
			gone = true;
			off?.();
		};
	});
</script>

<div class="studio" data-testid="vn-studio-v2">
	<header class="top">
		<span class="crumb">
			Trường quay VN v2 › <b>{series?.title_vi ?? '…'}</b> › Tuyến chính
			{#if ep}› <b>{ep.title_vi || ep.slug}</b>{/if}
		</span>
		<span class="sp"></span>
		<button class="btn btn-sm" onclick={() => (voiceRoom = true)} disabled={!series}>🎙 Phòng giọng</button>
		<button class="btn btn-sm" onclick={voiceAll} disabled={!ep || busy}>Lồng cả tập</button>
		<button class="btn btn-sm" onclick={startPlay} disabled={!ep}>▶ Xem thử chơi</button>
		<button class="btn btn-sm" onclick={lint} disabled={!ep || busy}>✓ Kiểm tuyến</button>
		<button
			class="btn btn-sm btn-brass"
			onclick={pack}
			disabled={!ep || busy || errors.length > 0 || dirty}
			title={errors.length ? `Còn ${errors.length} lỗi kiểm tuyến` : dirty ? 'Lưu câu đang sửa trước' : ''}
		>
			Đóng gói
		</button>
		<button
			class="btn btn-sm"
			onclick={pushDraft}
			disabled={!ep || busy || errors.length > 0 || dirty}
			title={errors.length ? `Còn ${errors.length} lỗi kiểm tuyến` : dirty ? 'Lưu câu đang sửa trước' : 'Đóng gói lại rồi đẩy sang Selorson Beta (Nháp)'}
		>
			↑ Đẩy Nháp Selorson
		</button>
	</header>

	<div class="main">
		<!-- ===== Trái: bộ, tập, dàn nhân vật, mốc canon ===== -->
		<aside class="col left">
			<h4>Bộ · Tuyến · Tập</h4>
			<div class="row">
				<input class="input" bind:value={seriesSlug} aria-label="Mã bộ VN" />
				<button class="btn btn-sm" onclick={openSeries} disabled={busy}>Mở</button>
			</div>
			{#if series}
				<ul class="tree">
					<li class="it"><b>{series.title_vi}</b><span class="meta">{series.cast.length} người</span></li>
					{#each series.routes as r (r.id)}
						<li class="it sub">{r.title_vi}<span class="meta">{r.id}</span></li>
						{#each r.episode_slugs as s (s)}
							<li>
								<button class="it ep {ep?.slug === s ? 'on' : ''}" onclick={() => openEpisode(s)}>{s}</button>
							</li>
						{/each}
					{/each}
					<li>
						{#if newEp}
							<div class="newep">
								<input class="input" placeholder="mã tập, vd ch06-dong-chi" bind:value={newEp.slug} />
								<input class="input" type="number" min="0" aria-label="Chương" bind:value={newEp.chapter} />
								<button class="btn btn-sm btn-brass" onclick={createEpisode} disabled={!newEp.slug.trim()}>Tạo</button>
							</div>
						{:else}
							<button class="it muted" onclick={() => (newEp = { slug: '', chapter: ep?.chapter ?? 1 })}>+ Tập mới</button>
						{/if}
					</li>
				</ul>

				<h4>Dàn nhân vật</h4>
				{#each series.cast as c (c.id)}
					<div class="castrow">
						<span class="dot" style="background:{c.color_hex}"></span>
						<span class="name">{c.name_vi}</span>
						<select class="select" bind:value={c.model_scene_id} aria-label="Mô hình của {c.name_vi}">
							<option value={null}>chưa có mô hình</option>
							{#each libOf('model3d') as m (m.id)}<option value={m.id}>{m.title || m.id}</option>{/each}
						</select>
						<input class="input yaw" type="number" step="15" bind:value={c.model_yaw_deg} title="Xoay mô hình (độ)" />
					</div>
				{/each}

				{#if ep}
					<h4>Mốc canon · chương {ep.chapter}<span class="meta">{canon?.milestones.length ?? 0} mốc</span></h4>
					{#each canon?.milestones ?? [] as m, i (i)}
						<div class="msrow">
							<input class="input id" bind:value={m.id} aria-label="Mã mốc" />
							<input class="input" bind:value={m.summary_vi} placeholder="Tóm tắt mốc" />
							<select class="select tl" bind:value={m.timeline} aria-label="Dòng thời gian">
								<option value={1}>D1</option>
								<option value={2}>D2</option>
							</select>
						</div>
					{/each}
					<div class="row">
						<button class="btn btn-sm" onclick={addMilestone}>+ Mốc</button>
						<button class="btn btn-sm btn-brass" onclick={saveSeries} disabled={busy}>Lưu dàn + mốc</button>
					</div>
					<p class="foot">Mốc khai báo theo chương, mọi tuyến dùng chung. Kết thật phải đi qua đủ mốc, đúng thứ tự.</p>

					<h4>Thông tin tập</h4>
					<label class="f"><span>Tên</span><input class="input" bind:value={ep.title_vi} /></label>
					<label class="f"><span>Chương</span><input class="input" type="number" min="0" bind:value={ep.chapter} /></label>
					<label class="f">
						<span>Câu đầu</span>
						<select class="select" bind:value={ep.entry_node_id}>
							{#each ep.nodes as n (n.id)}<option value={n.id}>{n.id}</option>{/each}
						</select>
					</label>
					<div class="f"><span>Biến thân thiết</span></div>
					{#each ep.vars as v, i (i)}
						<div class="msrow">
							<input class="input id" bind:value={v.id} aria-label="Mã biến" />
							<input class="input" bind:value={v.label_vi} placeholder="Tên hiện" />
							<input class="input tl" type="number" bind:value={v.initial} aria-label="Giá trị đầu" />
						</div>
					{/each}
					<div class="row">
						<button class="btn btn-sm" onclick={() => ep!.vars.push({ id: `bien${ep!.vars.length + 1}`, label_vi: '', initial: 0 })}>+ Biến</button>
						<button class="btn btn-sm btn-brass" onclick={saveEpisodeMeta} disabled={busy}>Lưu tập</button>
					</div>
				{/if}
			{/if}
		</aside>

		<!-- ===== Giữa: sơ đồ nhánh + thẻ câu ===== -->
		<section class="center">
			{#if ep && graph}
				<div class="graph card">
					<div class="bar">
						<h4>Sơ đồ nhánh</h4>
						<span class="legend">
							<span><i class="dot" style="background:{STATUS_DOT.nhap}"></i>Nháp</span>
							<span><i class="dot" style="background:{STATUS_DOT.duyet}"></i>Đã duyệt</span>
							<span><i class="dot" style="background:{STATUS_DOT.khoa}"></i>Đã khóa</span>
							<span><i class="dia"></i>Mốc canon</span>
						</span>
					</div>
					<div class="gscroll">
						<svg width={graph.width} height={graph.height + 26} role="img" aria-label="Sơ đồ nhánh">
							<defs>
								<marker id="vn2arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 10 5 0 10z" fill="#4a5672" /></marker>
								<marker id="vn2arrC" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 10 5 0 10z" fill="#d4a853" /></marker>
							</defs>
							{#each graph.edges as e, i (i)}
								<path
									d={edgePath(graph.pos[e.from], graph.pos[e.to])}
									fill="none"
									stroke={e.choice ? '#9b7631' : '#3a4560'}
									stroke-width="1.6"
									stroke-dasharray={e.choice ? '4 3' : undefined}
									marker-end="url(#{e.choice ? 'vn2arrC' : 'vn2arr'})"
								/>
							{/each}
							{#each ep.nodes as n (n.id)}
								{@const p = graph.pos[n.id]}
								{@const col = castOf(n.speaker_id)?.color_hex ?? '#6e7991'}
								{@const err = byNode.get(n.id)?.some((x) => x.severity === 'error')}
								<g
									class="gnode {n.id === selId ? 'sel' : ''}"
									transform="translate({p.x - NODE_W / 2} {p.y - NODE_H / 2 + 12})"
									role="button"
									tabindex="0"
									onclick={() => select(n.id, true)}
									onkeydown={(ev) => ev.key === 'Enter' && select(n.id, true)}
								>
									<rect class="box" width={NODE_W} height={NODE_H} rx="8" style={n.ending ? `stroke:${n.ending.kind === 'bad_end' ? '#fa5252' : '#f2cb7c'}` : ''} />
									<rect width="4" height={NODE_H - 12} x="0" y="6" rx="2" fill={col} />
									<circle cx={NODE_W - 9} cy="9" r="3.5" fill={STATUS_DOT[n.status]} />
									<text class="gid" x="11" y="15">{n.id}{n.status === 'khoa' ? ' 🔒' : ''}</text>
									<text x="11" y="31" fill={n.speaker_id ? col : '#8f99ae'} class="gname">
										{n.ending ? (n.ending.kind === 'true_end' ? '★ kết thật' : '✕ kết xấu') : n.speaker_id ? shortName(n.speaker_id) : 'dẫn cảnh'}
									</text>
									{#if n.milestone_id}
										<g transform="translate({NODE_W / 2} -1)">
											<rect x="-6" y="-6" width="12" height="12" transform="rotate(45)" fill="#d4a853" />
											<text x="10" y="-6" class="gms">{n.milestone_id}</text>
										</g>
									{/if}
									{#if err}<text x={NODE_W - 4} y={NODE_H + 13} text-anchor="end" class="gerr">● lỗi</text>{/if}
								</g>
							{/each}
						</svg>
					</div>
				</div>

				<div class="cards">
					<div class="cards-head">
						<h4>Câu thoại</h4>
						<span class="chips">
							{#each [['all', `Tất cả ${counts.all}`], ['nhap', `Nháp ${counts.nhap}`], ['duyet', `Đã duyệt ${counts.duyet}`], ['khoa', `Đã khóa ${counts.khoa}`], ['err', `Có lỗi ${new Set(errors.map((x) => x.node_id).filter(Boolean)).size}`]] as [k, label] (k)}
								<button class="chip {filter === k ? 'on' : ''}" onclick={() => (filter = k as typeof filter)}>{label}</button>
							{/each}
						</span>
						<button class="btn btn-sm btn-brass" onclick={addNode} disabled={busy}>+ Câu mới</button>
					</div>
					{#each cards as n (n.id)}
						{@const c = castOf(n.speaker_id)}
						{@const vs = voiceState(n, issues)}
						<button id="vn2-card-{n.id}" class="vcard {n.status} {n.id === selId ? 'sel' : ''}" onclick={() => select(n.id)}>
							<div class="lm">
								<span class="nid">{n.id}</span>
								<span class="badge st-{n.status}">{statusBadge(n.status).label}</span>
								{#if n.milestone_id}<span class="ms">◆ {n.milestone_id}</span>{/if}
								{#if n.ending}<span class="end {n.ending.kind}">{n.ending.kind === 'true_end' ? '★' : '✕'} {n.ending.title_vi}</span>{/if}
							</div>
							<div class="body">
								<div class="speaker" style="--c:{c?.color_hex ?? 'var(--text-muted)'}">
									{c?.name_vi ?? (n.speaker_id || 'Dẫn cảnh')}{#if c}<span class="expr"> · {n.expression}</span>{/if}
								</div>
								<div class="vi">{n.text_vi || '…'}</div>
								<div class="en {n.text_en ? '' : 'none'}">{n.text_en || 'EN: chưa dịch (dịch sau khi anh chốt bản Việt)'}</div>
								{#each n.choices as ch (ch.id)}
									<div class="choice">
										“{ch.label_vi}”
										{#each ch.effects as ef, i (i)}<span class="eff {ef.delta < 0 ? 'neg' : ''}">{ef.var} {ef.delta > 0 ? '+' : ''}{ef.delta}</span>{/each}
										{#if ch.require}<span class="req">cần {ch.require.var} {ch.require.op === 'gte' ? '≥' : ch.require.op === 'lte' ? '≤' : '='} {ch.require.value}</span>{/if}
										<span class="to">→ {ch.target_node_id || '?'}</span>
									</div>
								{/each}
							</div>
							<div class="side">
								<span>{KIND_VI[n.scene.kind]}</span>
								<span class="actors">
									{#each n.scene.stage as a (a.slot + a.cast_id)}
										<span class="actor {a.hologram ? 'holo' : ''}" style="--c:{castOf(a.cast_id)?.color_hex ?? '#8f99ae'}">{shortName(a.cast_id)}{a.hologram ? ' · holo' : ''}</span>
									{/each}
								</span>
								<span class="voice {vs}">{VOICE_VI[vs]}</span>
								{#if n.next_node_id}<span class="mono">tiếp → {n.next_node_id}</span>{/if}
							</div>
						</button>
					{/each}
				</div>
			{:else}
				<div class="empty card">Chọn hoặc tạo một tập ở cột trái.</div>
			{/if}
		</section>

		<!-- ===== Phải: sân khấu + biên tập + kiểm tuyến ===== -->
		<aside class="col right">
			{#if draft && series}
				<div class="panel">
					<h4>Sân khấu · {draft.id}<span class="meta">{KIND_VI[draft.scene.kind]}</span></h4>
					<VnStage3D scene={draft.scene} cast={series.cast} {items} />
				</div>

				<div class="panel">
					<h4>
						Biên tập câu
						<span class="meta">{draft.status === 'khoa' ? '🔒 khóa, AI không sửa được' : draft.status === 'duyet' ? 'AI sửa thì về Nháp' : 'Nháp'}</span>
					</h4>
					<label class="f">
						<span>Người nói</span>
						<select class="select" bind:value={draft.speaker_id}>
							<option value="">Dẫn cảnh</option>
							{#each cast as c (c.id)}<option value={c.id}>{c.name_vi}</option>{/each}
						</select>
					</label>
					<label class="f"><span>Biểu cảm</span><input class="input" bind:value={draft.expression} /></label>
					<div class="f">
						<span>Kiểu cảnh</span>
						<span class="seg">
							{#each Object.entries(KIND_VI) as [k, label] (k)}
								<button class={draft.scene.kind === k ? 'on' : ''} onclick={() => (draft!.scene.kind = k as VnSceneKind)}>{label}</button>
							{/each}
						</span>
					</div>
					<label class="f">
						<span>{draft.scene.kind === 'stage3d' ? 'Ảnh nền' : draft.scene.kind === 'clip' ? 'Clip' : 'Khung'}</span>
						<select class="select" bind:value={draft.scene.asset.scene_id}>
							<option value={null}>{draft.scene.asset.legacy_path ? 'tệp bản cũ' : 'chưa chọn'}</option>
							{#each libOf(KIND_ASSET[draft.scene.kind]) as it (it.id)}<option value={it.id}>{it.title || it.id} · {statusBadge(it.status).label}</option>{/each}
						</select>
					</label>
					<label class="f"><span>Câu (VI)</span><textarea class="textarea" rows="3" bind:value={draft.text_vi}></textarea></label>
					<label class="f"><span>Câu (EN)</span><textarea class="textarea" rows="2" bind:value={draft.text_en} placeholder="dịch sau khi anh chốt bản Việt"></textarea></label>
					<label class="f">
						<span>Mốc canon</span>
						<select class="select" bind:value={draft.milestone_id}>
							<option value={null}>không gắn</option>
							{#each canon?.milestones ?? [] as m (m.id)}<option value={m.id}>◆ {m.id} · {m.summary_vi}</option>{/each}
						</select>
					</label>

					<div class="f"><span>Trên sân khấu</span></div>
					{#each draft.scene.stage as a, i (i)}
						<div class="actrow">
							<select class="select" bind:value={a.cast_id} aria-label="Nhân vật">
								{#each cast as c (c.id)}<option value={c.id}>{c.name_vi}</option>{/each}
							</select>
							<select class="select slot" bind:value={a.slot} aria-label="Chỗ đứng">
								{#each SLOTS as [v, l] (v)}<option value={v}>{l}</option>{/each}
							</select>
							<label class="switch" style="--c:{castOf(a.cast_id)?.color_hex ?? '#3fd9b0'}" title="Hologram">
								<input type="checkbox" bind:checked={a.hologram} /><span>hologram</span>
							</label>
							<button class="btn btn-sm btn-ghost" onclick={() => draft!.scene.stage.splice(i, 1)} aria-label="Bỏ nhân vật">✕</button>
						</div>
					{/each}
					<button
						class="btn btn-sm"
						onclick={() => draft!.scene.stage.push({ cast_id: draft!.speaker_id || cast[0]?.id || '', slot: (['center', 'left', 'right'] as VnSlot[])[draft!.scene.stage.length % 3], pose: 'dung', expression: draft!.expression, hologram: false })}
						disabled={draft.scene.kind !== 'stage3d' || draft.scene.stage.length >= 3}
					>+ Nhân vật</button>

					<label class="f">
						<span>Câu kế</span>
						<select class="select" bind:value={draft.next_node_id} disabled={draft.choices.length > 0 || Boolean(draft.ending)}>
							<option value={null}>không</option>
							{#each ep?.nodes ?? [] as n (n.id)}{#if n.id !== draft.id}<option value={n.id}>{n.id}</option>{/if}{/each}
						</select>
					</label>
					<label class="f">
						<span>Kết</span>
						<select
							class="select"
							value={draft.ending?.kind ?? ''}
							onchange={(ev) => {
								const k = (ev.currentTarget as HTMLSelectElement).value;
								draft!.ending = k ? { kind: k as 'true_end' | 'bad_end', title_vi: draft!.ending?.title_vi ?? '' } : null;
								if (k) draft!.next_node_id = null;
							}}
						>
							<option value="">không phải kết</option>
							<option value="true_end">★ kết thật</option>
							<option value="bad_end">✕ kết xấu</option>
						</select>
					</label>
					{#if draft.ending}<label class="f"><span>Tên kết</span><input class="input" bind:value={draft.ending.title_vi} /></label>{/if}

					<div class="f"><span>Lựa chọn</span></div>
					{#each draft.choices as ch, i (i)}
						<div class="chrow">
							<input class="input" bind:value={ch.label_vi} placeholder="Câu chọn (VI)" />
							<select class="select" bind:value={ch.target_node_id} aria-label="Đi tới">
								<option value="">→ ?</option>
								{#each ep?.nodes ?? [] as n (n.id)}<option value={n.id}>→ {n.id}</option>{/each}
							</select>
							<span class="mini">
								<select class="select" value={ch.effects[0]?.var ?? ''} aria-label="Biến cộng/trừ" onchange={(ev) => {
									const v = (ev.currentTarget as HTMLSelectElement).value;
									ch.effects = v ? [{ var: v, delta: ch.effects[0]?.delta ?? 1 }] : [];
								}}>
									<option value="">không đổi thân thiết</option>
									{#each ep?.vars ?? [] as v (v.id)}<option value={v.id}>{v.label_vi || v.id}</option>{/each}
								</select>
								{#if ch.effects[0]}<input class="input num" type="number" bind:value={ch.effects[0].delta} aria-label="Cộng/trừ" />{/if}
							</span>
							<span class="mini">
								<select class="select" value={ch.require?.var ?? ''} aria-label="Điều kiện" onchange={(ev) => {
									const v = (ev.currentTarget as HTMLSelectElement).value;
									ch.require = v ? { var: v, op: ch.require?.op ?? 'gte', value: ch.require?.value ?? 1 } : null;
								}}>
									<option value="">không điều kiện</option>
									{#each ep?.vars ?? [] as v (v.id)}<option value={v.id}>cần {v.label_vi || v.id}</option>{/each}
								</select>
								{#if ch.require}
									<select class="select num" bind:value={ch.require.op} aria-label="So sánh">
										<option value="gte">≥</option><option value="lte">≤</option><option value="eq">=</option>
									</select>
									<input class="input num" type="number" bind:value={ch.require.value} aria-label="Ngưỡng" />
								{/if}
							</span>
							<button class="btn btn-sm btn-ghost" onclick={() => draft!.choices.splice(i, 1)} aria-label="Bỏ lựa chọn">✕</button>
						</div>
					{/each}
					<button class="btn btn-sm" onclick={addChoice} disabled={Boolean(draft.ending)}>+ Lựa chọn</button>

					<div class="f"><span>Giọng</span><span class="voice {draftVoice}">{VOICE_VI[draftVoice]}{#if voiceItem} · {statusBadge(voiceItem.status).label}{/if}</span></div>
					{#if voiceItem}<audio class="aud" src={mediaUrl(voiceItem.file_path)} controls preload="metadata"></audio>{/if}
					<div class="review">
						<button
							class="btn btn-sm"
							onclick={() => enqueueVoice([draft!.id], draft!.voice_scene_id ? Math.floor(Math.random() * 9999) + 1 : 0)}
							disabled={busy || dirty || Boolean(voiceBlock) || Object.values(voiceJobs).includes(draft.id)}
							title={voiceBlock ?? (dirty ? 'Lưu câu trước rồi mới lồng' : 'Xếp câu này vào hàng GPU (OmniVoice)')}
						>
							{Object.values(voiceJobs).includes(draft.id) ? 'Đang chờ lồng…' : draft.voice_scene_id ? 'Làm lại giọng' : 'Lồng câu này'}
						</button>
						{#if voiceItem && voiceItem.status === 'nhap'}<button class="btn btn-sm" onclick={approveVoice} disabled={busy}>Duyệt giọng</button>{/if}
					</div>

					<div class="review">
						<button class="btn btn-sm btn-brass" onclick={() => saveNode()} disabled={busy || !dirty}>Lưu câu</button>
						{#if draft.status === 'khoa'}
							<button class="btn btn-sm" onclick={() => saveNode('nhap')} disabled={busy}>Mở khóa</button>
						{:else}
							<button class="btn btn-sm" onclick={() => saveNode('duyet')} disabled={busy || draft.status === 'duyet'}>Duyệt</button>
							<button class="btn btn-sm" onclick={() => saveNode('khoa')} disabled={busy}>Khóa 🔒</button>
						{/if}
						<button class="btn btn-sm btn-ghost" onclick={deleteNode} disabled={busy}>Xóa câu</button>
					</div>
				</div>
			{/if}

			{#if ep}
				<div class="panel lint">
					<h4>Kiểm tuyến</h4>
					<div class="sum">
						<span class="e">● {errors.length} lỗi</span>
						<span class="w">● {issues.length - errors.length} cảnh báo</span>
					</div>
					{#each issues as it, i (i)}
						<button class="issue" onclick={() => it.node_id && select(it.node_id, true)}>
							<span class={it.severity === 'error' ? 'e' : 'w'}>●</span>
							<span>{it.message_vi}<code>{it.code}</code></span>
							<span class="go">{it.node_id ? `${it.node_id} ›` : ''}</span>
						</button>
					{/each}
					{#if errors.length}<div class="pack-note">Đóng gói bị chặn tới khi hết lỗi</div>{/if}
				</div>
			{/if}
		</aside>
	</div>

	{#if voiceRoom && series}
		<VnVoiceRoom
			{series}
			{items}
			{onNotify}
			onChanged={async () => {
				await loadItems();
				await loadProfiles();
			}}
			onClose={() => (voiceRoom = false)}
		/>
	{/if}

	{#if play && ep}
		{@const end = isEnding(ep, play)}
		{@const sp = castOf(playNode?.speaker_id ?? '')}
		<div class="play-backdrop" role="dialog" aria-modal="true" aria-label="Xem thử chơi">
			<div class="play">
				<div class="play-top">
					<span>Xem thử · {ep.title_vi}</span>
					<span class="vars">{#each Object.entries(play.vars) as [k, v] (k)}<span>{k}: {v}</span>{/each}</span>
					<button class="btn btn-sm btn-ghost" onclick={() => (play = null)}>Đóng</button>
				</div>
				<div class="box">
					<div class="who" style="color:{sp?.color_hex ?? 'var(--text-muted)'}">{sp?.name_vi ?? 'Dẫn cảnh'}</div>
					<div class="line">{playNode?.text_vi}</div>
					{#if playNode?.text_en}<div class="line-en">{playNode.text_en}</div>{/if}
				</div>
				{#if end}
					<div class="ending {end.kind}">{end.kind === 'true_end' ? '★ Kết thật' : '✕ Kết xấu'} · {end.title_vi}</div>
					<button class="btn btn-sm btn-brass" onclick={startPlay}>Chơi lại</button>
				{:else if availableChoices(ep, play).length}
					{#each availableChoices(ep, play) as ch (ch.id)}
						<button class="btn pchoice" onclick={() => (play = choose($state.snapshot(ep!), play!, ch.id))}>{ch.label_vi}</button>
					{/each}
				{:else}
					<button class="btn btn-sm btn-brass" onclick={() => {
						const nx = advance($state.snapshot(ep!), play!);
						if (nx === play) onNotify(`Câu ${play!.nodeId} không có câu kế, lựa chọn hay kết.`, true);
						play = nx;
					}}>Tiếp ▸</button>
				{/if}
			</div>
		</div>
	{/if}
</div>

<style>
	.studio {
		display: flex;
		flex-direction: column;
		height: 100%;
		min-height: 0;
		color: var(--text-primary);
		font-size: 13px;
	}
	.top {
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 8px 12px;
		border-bottom: 1px solid var(--brass-line);
	}
	.crumb {
		color: var(--text-secondary);
	}
	.crumb b {
		color: var(--text-primary);
	}
	.sp {
		flex: 1;
	}
	.main {
		display: grid;
		grid-template-columns: 290px minmax(0, 1fr) 380px;
		gap: 10px;
		padding: 10px;
		min-height: 0;
		flex: 1;
		overflow: hidden;
	}
	.col,
	.center {
		overflow-y: auto;
		min-height: 0;
		display: flex;
		flex-direction: column;
		gap: 8px;
	}
	h4 {
		margin: 6px 0 2px;
		font-size: 11px;
		letter-spacing: 0.12em;
		text-transform: uppercase;
		color: var(--text-secondary);
		display: flex;
		justify-content: space-between;
		gap: 6px;
	}
	.meta {
		color: var(--text-muted);
		font-size: 11px;
		text-transform: none;
		letter-spacing: 0;
	}
	.row {
		display: flex;
		gap: 6px;
		align-items: center;
	}
	.tree {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 2px;
	}
	.it {
		display: flex;
		justify-content: space-between;
		width: 100%;
		padding: 5px 8px;
		border-radius: var(--radius-sm);
		background: none;
		border: 1px solid transparent;
		color: var(--text-primary);
		text-align: left;
		font: inherit;
	}
	.it.sub {
		padding-left: 18px;
	}
	.it.ep {
		padding-left: 30px;
		cursor: pointer;
	}
	.it.ep.on {
		border-color: var(--brass-line-strong);
		background: var(--brass-glow);
	}
	.it.muted {
		color: var(--text-muted);
		padding-left: 30px;
		cursor: pointer;
	}
	.newep {
		display: grid;
		grid-template-columns: 1fr 56px auto;
		gap: 4px;
		padding-left: 24px;
	}
	.castrow {
		display: grid;
		grid-template-columns: 10px 1fr 112px 58px;
		gap: 6px;
		align-items: center;
	}
	.name {
		font-size: 12px;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.dot {
		display: inline-block;
		width: 8px;
		height: 8px;
		border-radius: 50%;
	}
	.msrow {
		display: grid;
		grid-template-columns: 48px 1fr 54px;
		gap: 4px;
	}
	.foot {
		color: var(--text-muted);
		font-size: 11px;
		margin: 0;
	}
	.f {
		display: grid;
		grid-template-columns: 92px 1fr;
		gap: 6px;
		align-items: center;
		color: var(--text-secondary);
		font-size: 12px;
	}
	.graph {
		padding: 8px;
	}
	.bar {
		display: flex;
		justify-content: space-between;
		align-items: center;
	}
	.legend {
		display: flex;
		gap: 10px;
		color: var(--text-muted);
		font-size: 11px;
	}
	.legend .dot {
		margin-right: 4px;
	}
	.dia {
		display: inline-block;
		width: 8px;
		height: 8px;
		background: #d4a853;
		transform: rotate(45deg);
		margin-right: 4px;
	}
	.gscroll {
		overflow-x: auto;
	}
	.gnode {
		cursor: pointer;
	}
	.gnode .box {
		fill: var(--obs-card);
		stroke: #2c364c;
	}
	.gnode.sel .box {
		stroke: var(--brass-bright);
		stroke-width: 2;
	}
	.gid {
		fill: var(--text-muted);
		font: 10px var(--font-mono);
	}
	.gname {
		font-size: 11.5px;
	}
	.gms {
		fill: #f2cb7c;
		font: 10px var(--font-mono);
	}
	.gerr {
		fill: var(--crimson-err);
		font-size: 10px;
	}
	.cards {
		display: flex;
		flex-direction: column;
		gap: 6px;
	}
	.cards-head {
		display: flex;
		align-items: center;
		gap: 8px;
	}
	.cards-head h4 {
		margin: 0;
	}
	.chips {
		display: flex;
		gap: 4px;
		flex: 1;
		justify-content: flex-end;
	}
	.chip {
		border: 1px solid var(--brass-line);
		background: none;
		color: var(--text-secondary);
		border-radius: 999px;
		padding: 2px 9px;
		font-size: 11.5px;
		cursor: pointer;
	}
	.chip.on {
		color: var(--brass-bright);
		border-color: var(--brass-line-strong);
		background: var(--brass-glow);
	}
	.vcard {
		display: grid;
		grid-template-columns: 96px minmax(0, 1fr) 170px;
		gap: 10px;
		padding: 10px;
		border-radius: var(--radius-md);
		border: 1px solid #222a3b;
		background: var(--obs-panel);
		text-align: left;
		color: inherit;
		font: inherit;
		cursor: pointer;
	}
	.vcard.sel {
		border-color: var(--brass-bright);
	}
	.vcard.khoa {
		border-left: 3px solid #d4a853;
	}
	.lm {
		display: flex;
		flex-direction: column;
		gap: 4px;
		align-items: flex-start;
	}
	.nid {
		font: 11px var(--font-mono);
		color: var(--text-muted);
	}
	.badge.st-nhap {
		color: #a9b3c7;
	}
	.badge.st-duyet {
		color: var(--emerald-ok);
	}
	.badge.st-khoa {
		color: var(--brass-bright);
	}
	.ms {
		font: 10.5px var(--font-mono);
		color: #f2cb7c;
		border: 1px solid var(--brass-line);
		border-radius: 4px;
		padding: 0 4px;
	}
	.end {
		font-size: 11px;
	}
	.end.true_end {
		color: #f2cb7c;
	}
	.end.bad_end {
		color: var(--crimson-err);
	}
	.speaker {
		color: var(--c);
		font-weight: 600;
		font-size: 12px;
	}
	.expr {
		color: var(--text-muted);
		font-weight: 400;
	}
	.vi {
		margin: 3px 0;
	}
	.en {
		font-style: italic;
		color: var(--text-secondary);
		font-size: 12px;
	}
	.en.none {
		color: var(--text-muted);
		font-style: normal;
	}
	.choice {
		margin-top: 4px;
		padding: 4px 8px;
		border-left: 2px solid var(--brass-muted);
		background: rgba(212, 168, 83, 0.06);
		font-size: 12px;
		display: flex;
		gap: 6px;
		align-items: center;
		flex-wrap: wrap;
	}
	.eff {
		color: var(--emerald-ok);
		font: 10.5px var(--font-mono);
	}
	.eff.neg {
		color: var(--crimson-err);
	}
	.req {
		color: var(--amber-warn);
		font-size: 11px;
	}
	.to {
		margin-left: auto;
		color: var(--text-muted);
		font: 10.5px var(--font-mono);
	}
	.side {
		display: flex;
		flex-direction: column;
		gap: 4px;
		color: var(--text-secondary);
		font-size: 11.5px;
	}
	.actors {
		display: flex;
		gap: 4px;
		flex-wrap: wrap;
	}
	.actor {
		border: 1px solid var(--c);
		color: var(--c);
		border-radius: 999px;
		padding: 0 7px;
		font-size: 11px;
	}
	.actor.holo {
		box-shadow: 0 0 8px var(--c);
	}
	.voice.ok {
		color: var(--emerald-ok);
	}
	.voice.stale {
		color: var(--amber-warn);
	}
	.voice.none,
	.voice.legacy {
		color: var(--text-muted);
	}
	.aud {
		width: 100%;
		height: 30px;
	}
	.empty {
		padding: 30px;
		color: var(--text-muted);
		text-align: center;
	}
	.panel {
		border: 1px solid #222a3b;
		border-radius: var(--radius-md);
		background: var(--obs-panel);
		padding: 10px;
		display: flex;
		flex-direction: column;
		gap: 6px;
	}
	.seg {
		display: inline-flex;
		border: 1px solid var(--brass-line);
		border-radius: var(--radius-sm);
		overflow: hidden;
	}
	.seg button {
		background: none;
		border: none;
		color: var(--text-secondary);
		padding: 3px 9px;
		font-size: 12px;
		cursor: pointer;
	}
	.seg button.on {
		background: var(--brass-glow);
		color: var(--brass-bright);
	}
	.actrow {
		display: grid;
		grid-template-columns: 1fr 70px auto auto;
		gap: 4px;
		align-items: center;
	}
	.switch {
		display: inline-flex;
		gap: 4px;
		align-items: center;
		font-size: 11.5px;
		color: var(--c);
	}
	.chrow {
		display: grid;
		grid-template-columns: 1fr 72px;
		gap: 4px;
		padding: 6px;
		border: 1px dashed var(--brass-line);
		border-radius: var(--radius-sm);
	}
	.mini {
		display: flex;
		gap: 4px;
		grid-column: 1 / -1;
	}
	.num {
		width: 64px;
		flex: none;
	}
	.review {
		display: flex;
		gap: 6px;
		flex-wrap: wrap;
		margin-top: 4px;
	}
	.lint .sum {
		display: flex;
		gap: 12px;
		font-size: 12px;
	}
	.e {
		color: var(--crimson-err);
	}
	.w {
		color: var(--amber-warn);
	}
	.issue {
		display: grid;
		grid-template-columns: 12px 1fr auto;
		gap: 6px;
		text-align: left;
		background: none;
		border: none;
		border-top: 1px solid #1c2333;
		color: var(--text-primary);
		padding: 6px 0;
		font: inherit;
		font-size: 12px;
		cursor: pointer;
	}
	.issue code {
		display: block;
		color: var(--text-muted);
		font-size: 10.5px;
	}
	.go {
		color: var(--text-muted);
		font: 10.5px var(--font-mono);
	}
	.pack-note {
		color: var(--crimson-err);
		font-size: 11.5px;
	}
	.play-backdrop {
		position: fixed;
		inset: 0;
		background: rgba(4, 6, 10, 0.72);
		display: grid;
		place-items: center;
		z-index: 50;
	}
	.play {
		width: min(720px, 92vw);
		display: flex;
		flex-direction: column;
		gap: 10px;
		padding: 16px;
		border: 1px solid var(--brass-line-strong);
		border-radius: var(--radius-lg);
		background: var(--obs-base);
	}
	.play-top {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 10px;
		color: var(--text-secondary);
	}
	.vars {
		display: flex;
		gap: 8px;
		font: 11px var(--font-mono);
	}
	.box {
		padding: 14px;
		border: 1px solid var(--brass-line);
		border-radius: var(--radius-md);
		background: rgba(8, 10, 15, 0.8);
	}
	.who {
		font-weight: 700;
		margin-bottom: 4px;
	}
	.line {
		font-size: 15px;
	}
	.line-en {
		font-style: italic;
		color: var(--text-secondary);
		font-size: 13px;
		margin-top: 4px;
	}
	.pchoice {
		text-align: left;
	}
	.ending {
		font-weight: 600;
	}
	.ending.true_end {
		color: #f2cb7c;
	}
	.ending.bad_end {
		color: var(--crimson-err);
	}
</style>
