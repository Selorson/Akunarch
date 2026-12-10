<script lang="ts">
	// Khung xem toàn đại lục Akunalia (Xưởng Thế Giới Mở): mọi ô cùng lúc, bay tham quan theo đường Flycam,
	// nhà chỉ nạp khi camera tới gần (nhả khi đi xa) để cửa sổ realtime không gánh 5,5 triệu tam giác một lúc.
	import { onDestroy, untrack } from 'svelte';
	import type * as THREE from 'three';
	import { api } from '$lib/ipc';
	import { acquireStage, type StageLease } from '$lib/webgl/webgl-stage';
	import { createOnDemandLoop, type OnDemandLoop } from '$lib/webgl/on-demand-loop';
	import { disposeObject3DDeep } from '$lib/webgl/dispose';
	import { getSharedKtx2Loader } from '$lib/webgl/ktx2';
	import { placementWorldY, tourDuration, tourPose } from '$lib/world-tour';
	import { hfovToMm, lensToVFov } from '$lib/flycam/flycam-math';
	import { buildTerrain, makeHouses, streamHouses as streamWorldHouses, type HouseSlot } from '$lib/flycam/world-stage';
	import { flycamBridge } from '$lib/flycam/flycam-bridge.svelte';
	import FlycamStudio from '$lib/flycam/FlycamStudio.svelte';
	import type { WorldAtlas, WorldImportReport, WorldTour } from '$lib/types';

	interface Props {
		onClose: () => void;
		onImported?: () => void;
	}
	let { onClose, onImported }: Props = $props();

	let host = $state<HTMLDivElement | null>(null);
	let atlas = $state<WorldAtlas | null>(null);
	let error = $state<string | null>(null);
	let status = $state('Đang đọc gói thế giới…');
	let tourId = $state<string>('');
	let playing = $state(false);
	let tourT = $state(0);
	let importing = $state(false);
	let report = $state<WorldImportReport | null>(null);
	let loadedCount = $state(0);
	let flycamOpen = $state(false);
	let flycamIds = $state<string[]>([]);

	// Claude trong khung chat (MCP ui_open_flycam) hoặc nút 🎬 Flycam: mở khung Flycam thế giới mở
	$effect(() => {
		const r = flycamBridge.request;
		if (r && r.scope === 'world') {
			flycamIds = r.ids;
			flycamOpen = true;
		}
	});

	let activeTour = $derived(atlas?.tours.find((t) => t.id === tourId) ?? atlas?.tours[0] ?? null);
	let duration = $derived(activeTour ? tourDuration(activeTour) : 0);
	let houseCount = $derived(atlas ? atlas.chunks.reduce((n, c) => n + c.placements.length, 0) : 0);
	let spawns = $derived(
		atlas
			? atlas.chunks.flatMap((c) =>
					c.spawn_points.map((s) => ({ ...s, wx: c.chunk_x * 256 + s.x, wz: c.chunk_z * 256 + s.z, c }))
				)
			: []
	);

	interface Stage {
		T: typeof THREE;
		lease: StageLease;
		scene: THREE.Scene;
		camera: THREE.PerspectiveCamera;
		controls: import('three/examples/jsm/controls/OrbitControls.js').OrbitControls;
		loop: OnDemandLoop;
		loader: import('three/examples/jsm/loaders/GLTFLoader.js').GLTFLoader;
		houses: HouseSlot[];
		disposed: boolean;
		onResize: () => void;
	}
	let stage: Stage | null = null;
	let lastFrameT = 0;

	async function loadAtlas() {
		try {
			atlas = await api.worldAtlasLoad();
			tourId = atlas.tours[0]?.id ?? '';
			status = `${atlas.chunks.length} ô · ${atlas.tours.length} đường bay`;
		} catch (e) {
			error = String(e);
		}
	}
	loadAtlas();

	function streamHouses(s: Stage) {
		void streamWorldHouses(
			s.houses,
			s.scene,
			s.loader,
			s.camera.position,
			() => {
				loadedCount = s.houses.filter((x) => x.obj).length;
				s.loop.invalidate();
			},
			() => s.disposed
		);
	}

	function applyTour(s: Stage, tour: WorldTour, t: number) {
		const p = tourPose(tour, t);
		// fov_deg của đường bay là góc NGANG (chuẩn Blender, ledger F1) — Three.js cần góc DỌC theo tỷ lệ khung
		s.camera.fov = lensToVFov(hfovToMm(tour.fov_deg || 50), s.camera.aspect);
		s.camera.updateProjectionMatrix();
		s.camera.position.set(p.pos[0], p.pos[1], p.pos[2]);
		s.controls.target.set(p.look[0], p.look[1], p.look[2]);
		s.camera.lookAt(s.controls.target);
	}

	$effect(() => {
		const el = host;
		const a = atlas;
		if (!el || !a || flycamOpen) return;
		let teardown: (() => void) | null = null;
		let cancelled = false;
		(async () => {
			const T = await import('three');
			const { OrbitControls } = await import('three/examples/jsm/controls/OrbitControls.js');
			const { GLTFLoader } = await import('three/examples/jsm/loaders/GLTFLoader.js');
			const { DRACOLoader } = await import('three/examples/jsm/loaders/DRACOLoader.js');
			if (cancelled) return;
			const w0 = el.clientWidth || 960;
			const h0 = el.clientHeight || 560;
			const lease = await acquireStage(
				el,
				{
					toneMapping: T.ACESFilmicToneMapping,
					toneMappingExposure: 1.0,
					outputColorSpace: T.SRGBColorSpace,
					shadowMapEnabled: false,
					pixelRatio: Math.min(window.devicePixelRatio || 1, 2),
					width: w0,
					height: h0
				},
				() => teardown?.()
			);
			const renderer = lease.renderer;
			const ktx2 = await getSharedKtx2Loader(renderer);
			if (cancelled || !lease.active) {
				lease.release();
				return;
			}
			const scene = new T.Scene();
			scene.background = new T.Color('#9cc3df');
			scene.fog = new T.Fog('#9cc3df', 900, 3600);
			scene.add(new T.HemisphereLight('#dbeeff', '#3b4a32', 1.1));
			const sun = new T.DirectionalLight('#fff1d6', 2.2);
			sun.position.set(-600, 900, 500);
			scene.add(sun);
			const terrain = buildTerrain(T, a);
			scene.add(terrain);

			const camera = new T.PerspectiveCamera(50, w0 / Math.max(1, h0), 1, 9000);
			camera.position.set(0, 1500, 1900);
			const controls = new OrbitControls(camera, renderer.domElement);
			controls.enableDamping = true;
			controls.target.set(0, 60, 0);
			controls.maxDistance = 5000;

			const draco = new DRACOLoader();
			draco.setDecoderPath('/draco/');
			const loader = new GLTFLoader();
			loader.setDRACOLoader(draco);
			loader.setKTX2Loader(ktx2);

			let s: Stage;
			const loop = createOnDemandLoop((dt) => {
				let moving = false;
				const tour = untrack(() => activeTour);
				if (untrack(() => playing) && tour) {
					lastFrameT = Math.min(duration, lastFrameT + dt);
					tourT = lastFrameT;
					applyTour(s, tour, lastFrameT);
					if (lastFrameT >= duration) playing = false;
					moving = true;
				} else if (controls.update()) {
					moving = true;
				}
				streamHouses(s);
				renderer.render(scene, camera);
				return moving;
			});
			const onChange = () => loop.invalidate();
			controls.addEventListener('change', onChange);
			const onResize = () => {
				const w = el.clientWidth || w0;
				const h = el.clientHeight || h0;
				renderer.setSize(w, h, false);
				camera.aspect = w / Math.max(1, h);
				camera.updateProjectionMatrix();
				loop.invalidate();
			};
			const ro = new ResizeObserver(onResize);
			ro.observe(el);

			s = { T, lease, scene, camera, controls, loop, loader, houses: makeHouses(T, a, scene), disposed: false, onResize };
			stage = s;
			loop.invalidate();

			teardown = () => {
				if (s.disposed) return;
				s.disposed = true;
				ro.disconnect();
				controls.removeEventListener('change', onChange);
				controls.dispose();
				loop.dispose();
				for (const h of s.houses) if (h.obj) disposeObject3DDeep(h.obj);
				disposeObject3DDeep(scene);
				draco.dispose();
				lease.release();
				if (stage === s) stage = null;
			};
		})();
		return () => {
			cancelled = true;
			teardown?.();
		};
	});

	onDestroy(() => {
		playing = false;
	});

	function togglePlay() {
		const s = stage;
		if (!s || !activeTour) return;
		if (!playing && lastFrameT >= duration) lastFrameT = 0;
		playing = !playing;
		s.loop.setContinuous('world-tour', playing);
		s.loop.invalidate();
	}

	function scrub(t: number) {
		const s = stage;
		lastFrameT = t;
		tourT = t;
		if (s && activeTour) {
			applyTour(s, activeTour, t);
			s.loop.invalidate();
		}
	}

	$effect(() => {
		if (!playing) stage?.loop.setContinuous('world-tour', false);
	});

	function goSpawn(sp: (typeof spawns)[number]) {
		const s = stage;
		if (!s) return;
		playing = false;
		const ground = placementWorldY(sp.c.heightmap_values, sp.c.grid_resolution, { x: sp.x, y: 0.02, z: sp.z });
		// yaw 0 = nhìn −z; hướng nhìn (−sin yaw, −cos yaw) chĩa vào công trình → lùi ra sau 60 m, nâng 45 m
		const yaw = ((sp.yaw_deg ?? 0) * Math.PI) / 180;
		const fx = -Math.sin(yaw);
		const fz = -Math.cos(yaw);
		s.camera.position.set(sp.wx - fx * 60, ground + 45, sp.wz - fz * 60);
		s.controls.target.set(sp.wx + fx * 40, ground + 12, sp.wz + fz * 40);
		s.controls.update();
		s.loop.invalidate();
	}

	async function importChunks() {
		if (!atlas) return;
		const ok = confirm(
			`Nạp ${atlas.chunks.length} ô thành dự án "Thế giới mở" để điêu khắc / đặt thêm vật thể?\n` +
				'Ô đã có sẽ được cập nhật cao độ theo gói mới (vật thể và điểm xuất phát anh tự đặt được giữ nguyên).'
		);
		if (!ok) return;
		importing = true;
		try {
			report = await api.worldAtlasImport();
			onImported?.();
		} catch (e) {
			error = String(e);
		} finally {
			importing = false;
		}
	}
</script>

<div class="wt-root">
	<header class="wt-bar">
		<strong>🌍 Toàn đại lục Akunalia</strong>
		<span class="wt-muted">{status}{atlas ? ` · ${houseCount} công trình · đang hiện ${loadedCount}` : ''}</span>
		<span class="wt-spacer"></span>
		{#if atlas && atlas.tours.length > 0}
			<select bind:value={tourId} aria-label="Chọn đường bay">
				{#each atlas.tours as t (t.id)}
					<option value={t.id}>{t.name}</option>
				{/each}
			</select>
			<button type="button" onclick={togglePlay}>{playing ? '⏸ Dừng' : '🎥 Bay tham quan'}</button>
			<input
				type="range"
				min="0"
				max={duration}
				step="0.05"
				value={tourT}
				oninput={(e) => scrub(Number((e.currentTarget as HTMLInputElement).value))}
				aria-label="Tua đường bay"
			/>
			<span class="wt-muted">{tourT.toFixed(1)} / {duration.toFixed(1)} s</span>
		{/if}
		<button type="button" onclick={() => ((flycamIds = []), (flycamOpen = true))} disabled={!atlas} title="Camera tự bay + AI làm nhiếp ảnh gia">
			🎬 Flycam
		</button>
		<button type="button" onclick={importChunks} disabled={!atlas || importing}>
			{importing ? 'Đang nạp…' : '📥 Nạp ô vào dự án'}
		</button>
		<button type="button" onclick={onClose}>✕ Đóng</button>
	</header>
	{#if error}
		<p class="wt-error">{error}</p>
	{/if}
	{#if report}
		<p class="wt-report">
			Đã nạp: {report.created.length} ô mới · {report.updated.length} ô cập nhật{report.skipped.length
				? ` · bỏ qua ${report.skipped.length}: ${report.skipped.join('; ')}`
				: ''}
		</p>
	{/if}
	{#if flycamOpen && atlas}
		<div class="wt-body">
			<FlycamStudio scope="world" title="Toàn đại lục Akunalia" {atlas} openIds={flycamIds} onClose={() => (flycamOpen = false)} />
		</div>
	{:else}
	<div class="wt-body">
		<div class="wt-viewport" bind:this={host}></div>
		{#if spawns.length > 0}
			<aside class="wt-side">
				<h4>Đến công trình</h4>
				{#each spawns as sp (sp.id)}
					<button type="button" onclick={() => goSpawn(sp)}>{sp.label.replace(/^Trước /, '')}</button>
				{/each}
			</aside>
		{/if}
	</div>
	{/if}
</div>

<style>
	.wt-root {
		display: flex;
		flex-direction: column;
		height: 100%;
		min-height: 520px;
		background: #0b1320;
		color: #e8eef5;
		border-radius: 10px;
		overflow: hidden;
	}
	.wt-bar {
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 8px 12px;
		flex-wrap: wrap;
		border-bottom: 1px solid #22324a;
	}
	.wt-spacer {
		flex: 1;
	}
	.wt-muted {
		color: #9fb3c8;
		font-size: 12px;
	}
	.wt-error {
		color: #ff9b8a;
		margin: 6px 12px;
	}
	.wt-report {
		color: #9fe0a8;
		margin: 6px 12px;
		font-size: 13px;
	}
	.wt-body {
		flex: 1;
		display: flex;
		min-height: 0;
	}
	.wt-viewport {
		flex: 1;
		min-height: 420px;
		position: relative;
	}
	.wt-side {
		width: 220px;
		overflow-y: auto;
		padding: 8px;
		border-left: 1px solid #22324a;
		display: flex;
		flex-direction: column;
		gap: 4px;
	}
	.wt-side h4 {
		margin: 4px 0 6px;
		font-size: 13px;
	}
	.wt-side button {
		text-align: left;
		font-size: 12px;
	}
</style>
