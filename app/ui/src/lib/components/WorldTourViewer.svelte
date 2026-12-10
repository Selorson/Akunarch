<script lang="ts">
	// Khung xem toàn đại lục Akunalia (Xưởng Thế Giới Mở): mọi ô cùng lúc, bay tham quan theo đường Flycam,
	// nhà chỉ nạp khi camera tới gần (nhả khi đi xa) để cửa sổ realtime không gánh 5,5 triệu tam giác một lúc.
	import { onDestroy, untrack } from 'svelte';
	import type * as THREE from 'three';
	import { api, mediaUrl } from '$lib/ipc';
	import { acquireStage, type StageLease } from '$lib/webgl/webgl-stage';
	import { createOnDemandLoop, type OnDemandLoop } from '$lib/webgl/on-demand-loop';
	import { disposeObject3DDeep } from '$lib/webgl/dispose';
	import { getSharedKtx2Loader } from '$lib/webgl/ktx2';
	import { placementWorldY, streamDecision, terrainColor, tourDuration, tourPose } from '$lib/world-tour';
	import type { WorldAtlas, WorldImportReport, WorldTour } from '$lib/types';

	interface Props {
		onClose: () => void;
		onImported?: () => void;
	}
	let { onClose, onImported }: Props = $props();

	const LOAD_R = 700;
	const UNLOAD_R = 1000;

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

	interface HouseSlot {
		key: string;
		path: string;
		pos: THREE.Vector3;
		rotY: number;
		scale: number;
		obj: THREE.Object3D | null;
		loading: boolean;
		marker: THREE.Line;
	}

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

	function buildTerrain(T: typeof THREE, a: WorldAtlas): THREE.Group {
		const group = new T.Group();
		const mat = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, metalness: 0 });
		for (const c of a.chunks) {
			const r = c.grid_resolution;
			if (c.heightmap_values.length !== r * r) continue;
			const geo = new T.PlaneGeometry(256, 256, r - 1, r - 1);
			geo.rotateX(-Math.PI / 2);
			const pos = geo.attributes.position as THREE.BufferAttribute;
			for (let i = 0; i < pos.count; i++) pos.setY(i, c.heightmap_values[i] ?? 0);
			geo.computeVertexNormals();
			const nrm = geo.attributes.normal as THREE.BufferAttribute;
			const colors = new Float32Array(pos.count * 3);
			for (let i = 0; i < pos.count; i++) {
				const [cr, cg, cb] = terrainColor(pos.getY(i), 1 - Math.abs(nrm.getY(i)));
				colors[i * 3] = cr;
				colors[i * 3 + 1] = cg;
				colors[i * 3 + 2] = cb;
			}
			geo.setAttribute('color', new T.BufferAttribute(colors, 3));
			const mesh = new T.Mesh(geo, mat);
			mesh.position.set(c.chunk_x * 256, 0, c.chunk_z * 256);
			group.add(mesh);
		}
		const [lo, hi] = a.chunk_range;
		const span = (hi - lo + 1) * 256 + 4000;
		const water = new T.Mesh(
			new T.PlaneGeometry(span, span),
			new T.MeshStandardMaterial({ color: '#1f5b7a', roughness: 0.25, metalness: 0.1, transparent: true, opacity: 0.86 })
		);
		water.rotateX(-Math.PI / 2);
		water.position.y = 0.05;
		group.add(water);
		return group;
	}

	function makeHouses(T: typeof THREE, a: WorldAtlas, scene: THREE.Scene): HouseSlot[] {
		// Nhà chưa nạp (ở xa): cột sáng 60 m bằng đường kẻ — luật v2.0 cấm khối đồ chơi giữ chỗ
		const markerGeo = new T.BufferGeometry().setFromPoints([new T.Vector3(0, 0, 0), new T.Vector3(0, 60, 0)]);
		const markerMat = new T.LineBasicMaterial({ color: '#f5b942' });
		const slots: HouseSlot[] = [];
		for (const c of a.chunks) {
			for (const pl of c.placements) {
				if (!pl.glb_path) continue;
				const pos = new T.Vector3(
					c.chunk_x * 256 + pl.x,
					placementWorldY(c.heightmap_values, c.grid_resolution, pl),
					c.chunk_z * 256 + pl.z
				);
				const marker = new T.Line(markerGeo, markerMat);
				marker.position.copy(pos);
				scene.add(marker);
				slots.push({
					key: `${c.slug}:${pl.id}`,
					path: pl.glb_path,
					pos,
					rotY: (pl.rot_y_deg * Math.PI) / 180,
					scale: Math.max(0.05, pl.scale || 1),
					obj: null,
					loading: false,
					marker
				});
			}
		}
		return slots;
	}

	function streamHouses(s: Stage) {
		const cam = s.camera.position;
		for (const h of s.houses) {
			const d = cam.distanceTo(h.pos);
			const act = streamDecision(d, Boolean(h.obj) || h.loading, LOAD_R, UNLOAD_R);
			if (act === 'load') {
				h.loading = true;
				s.loader.load(
					mediaUrl(h.path),
					(gltf) => {
						h.loading = false;
						if (s.disposed) {
							disposeObject3DDeep(gltf.scene);
							return;
						}
						h.obj = gltf.scene;
						h.obj.position.copy(h.pos);
						h.obj.rotation.y = h.rotY;
						h.obj.scale.setScalar(h.scale);
						s.scene.add(h.obj);
						h.marker.visible = false;
						loadedCount = s.houses.filter((x) => x.obj).length;
						s.loop.invalidate();
					},
					undefined,
					() => {
						h.loading = false; // .glb thiếu: giữ cột đánh dấu
					}
				);
			} else if (act === 'unload' && h.obj) {
				s.scene.remove(h.obj);
				disposeObject3DDeep(h.obj);
				h.obj = null;
				h.marker.visible = true;
				loadedCount = s.houses.filter((x) => x.obj).length;
			}
		}
	}

	function applyTour(s: Stage, tour: WorldTour, t: number) {
		const p = tourPose(tour, t);
		s.camera.fov = tour.fov_deg || 50;
		s.camera.updateProjectionMatrix();
		s.camera.position.set(p.pos[0], p.pos[1], p.pos[2]);
		s.controls.target.set(p.look[0], p.look[1], p.look[2]);
		s.camera.lookAt(s.controls.target);
	}

	$effect(() => {
		const el = host;
		const a = atlas;
		if (!el || !a) return;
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
