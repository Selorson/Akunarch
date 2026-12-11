<script lang="ts">
	/**
	 * Sân khấu VN v2 (Đợt 5): clip / khung manga / sân khấu 3D (ảnh nền + nhân vật .glb từ Kho cảnh, bật hologram từng người).
	 * Mượn renderer dùng chung (webgl-stage), vòng vẽ theo nhu cầu; nhân vật chưa có mô hình hiện thẻ rõ ràng, không dùng hình giả.
	 */
	import { onDestroy, onMount } from 'svelte';
	import type * as THREE_NS from 'three';
	import { mediaUrl } from '$lib/ipc';
	import { acquireStage, RELEASE_WEBGL_VRAM_EVENT, type StageLease } from '$lib/webgl/webgl-stage';
	import { createOnDemandLoop, type OnDemandLoop } from '$lib/webgl/on-demand-loop';
	import { disposeObject3DDeep } from '$lib/webgl/dispose';
	import { getSharedKtx2Loader } from '$lib/webgl/ktx2';
	import { applyHologram, disposeHologram, FIG_H, setHologramReveal, setHologramTime } from '$lib/vn/hologram';
	import type { SceneItem, VnCastMember, VnScene, VnSlot } from '$lib/types';

	interface Props {
		scene: VnScene;
		cast: VnCastMember[];
		items: Record<string, SceneItem>;
	}
	let { scene, cast, items }: Props = $props();

	const SLOT_X: Record<VnSlot, number> = { left: -1.15, center: 0, right: 1.15 };
	const SLOT_VI: Record<VnSlot, string> = { left: 'trái', center: 'giữa', right: 'phải' };
	const REVEAL_SEC = 2.6;

	let host = $state<HTMLDivElement>();
	let status = $state('');
	let paused = $state(false);
	let big = $state(false);

	const assetPath = $derived(
		scene.asset.scene_id ? (items[scene.asset.scene_id]?.file_path ?? null) : scene.asset.legacy_path || null
	);
	const assetLost = $derived(Boolean(scene.asset.scene_id) && !items[scene.asset.scene_id!]);
	const actors = $derived(
		scene.stage.map((a) => {
			const c = cast.find((x) => x.id === a.cast_id);
			const model = c?.model_scene_id ? items[c.model_scene_id] : undefined;
			return {
				...a,
				name: c?.name_vi ?? a.cast_id,
				color: c?.color_hex ?? '#8f99ae',
				yaw: c?.model_yaw_deg ?? 0,
				modelPath: model?.file_path ?? null
			};
		})
	);
	const noModel = $derived(actors.filter((a) => !a.modelPath));

	interface Runtime {
		THREE: typeof THREE_NS;
		lease: StageLease;
		scene: THREE_NS.Scene;
		camera: THREE_NS.PerspectiveCamera;
		root: THREE_NS.Group;
		loop: OnDemandLoop;
		load: (path: string) => Promise<THREE_NS.Object3D>;
		protos: Map<string, Promise<THREE_NS.Object3D>>;
		bg: THREE_NS.Texture | null;
		bgPath: string | null;
		revealT: number;
		t: number;
		disposeLoaders: () => void;
		resize: ResizeObserver;
	}
	let rt: Runtime | null = null;
	let booting: Promise<Runtime | null> | null = null;
	let syncToken = 0;
	let bootGen = 0;
	let destroyed = false;

	function size() {
		const w = Math.max(host?.clientWidth ?? 0, 320);
		return { w, h: Math.round((w * 9) / 16) };
	}

	async function boot(): Promise<Runtime | null> {
		const THREE = await import('three');
		const { GLTFLoader } = await import('three/examples/jsm/loaders/GLTFLoader.js');
		const { DRACOLoader } = await import('three/examples/jsm/loaders/DRACOLoader.js');
		const { MeshoptDecoder } = await import('three/examples/jsm/libs/meshopt_decoder.module.js');
		if (destroyed || !host) return null;
		const { w, h } = size();
		const lease = await acquireStage(
			host,
			{
				toneMapping: THREE.NoToneMapping,
				toneMappingExposure: 1,
				outputColorSpace: THREE.SRGBColorSpace,
				// vẽ siêu mẫu ×2: renderer chung không khử răng cưa, sọc quét 90/m dễ thành rỗ khi khung nhỏ
				pixelRatio: 2,
				width: w,
				height: h
			},
			() => teardown('Sân khấu khác đang dùng 3D — bấm để mở lại.')
		);
		const s = new THREE.Scene();
		s.background = new THREE.Color(0x0b0e16);
		s.add(new THREE.HemisphereLight(0xdfe6ff, 0x20242e, 1.0));
		const key = new THREE.DirectionalLight(0xffffff, 1.2);
		key.position.set(2, 4, 3);
		s.add(key);
		const camera = new THREE.PerspectiveCamera(30, w / h, 0.05, 60);
		camera.position.set(0, 1.0, 5.4);
		camera.lookAt(0, 0.92, 0);
		const root = new THREE.Group();
		s.add(root);

		const draco = new DRACOLoader();
		draco.setDecoderPath('/draco/');
		const loader = new GLTFLoader();
		loader.setDRACOLoader(draco);
		loader.setKTX2Loader(await getSharedKtx2Loader(lease.renderer));
		loader.setMeshoptDecoder(MeshoptDecoder);

		const r: Runtime = {
			THREE,
			lease,
			scene: s,
			camera,
			root,
			loop: createOnDemandLoop((dt) => frame(dt)),
			load: async (path) => (await loader.loadAsync(mediaUrl(path))).scene,
			protos: new Map(),
			bg: null,
			bgPath: null,
			revealT: -1,
			t: 0,
			disposeLoaders: () => draco.dispose(),
			resize: new ResizeObserver(() => {
				if (!rt?.lease.active) return;
				const z = size();
				rt.lease.renderer.setSize(z.w, z.h);
				rt.camera.aspect = z.w / z.h;
				rt.camera.updateProjectionMatrix();
				rt.loop.invalidate();
			})
		};
		r.resize.observe(host);
		return r;
	}

	function frame(dt: number) {
		if (!rt || !rt.lease.active) return;
		rt.t += dt;
		setHologramTime(rt.root, rt.t);
		const b = Math.sin(rt.t * 1.6) * 0.5 + 0.5; // thở nhẹ, không cần rig
		for (const w of rt.root.children) w.scale.set(1 + b * 0.006, 1 + b * 0.003, 1 + b * 0.01);
		if (rt.revealT >= 0) {
			rt.revealT += dt;
			const k = Math.min(1, rt.revealT / REVEAL_SEC);
			setHologramReveal(rt.root, -0.05 + (1 - Math.pow(1 - k, 2)) * (FIG_H + 0.15));
			if (k >= 1) {
				rt.revealT = -1;
				setHologramReveal(rt.root, 99);
			}
		}
		rt.lease.renderer.render(rt.scene, rt.camera);
	}

	function clearActors(r: Runtime) {
		for (const w of [...r.root.children]) {
			disposeHologram(w); // hình học/texture dùng chung với bản gốc trong bộ đệm, chỉ thả vật liệu hologram riêng
			r.root.remove(w);
		}
	}

	function disposeRuntime(r: Runtime) {
		r.loop.dispose();
		r.resize.disconnect();
		clearActors(r);
		for (const p of r.protos.values()) p.then((o) => disposeObject3DDeep(o)).catch(() => {});
		r.bg?.dispose();
		r.disposeLoaders();
		r.lease.release();
	}

	function teardown(msg = '') {
		syncToken++;
		bootGen++; // runtime đang dựng dở (nếu có) sẽ tự thả khi dựng xong
		const r = rt;
		rt = null;
		booting = null;
		if (r) disposeRuntime(r);
		if (msg) {
			paused = true;
			status = msg;
		}
	}

	async function sync() {
		const token = ++syncToken;
		const want = { bgPath: scene.kind === 'stage3d' ? assetPath : null, actors: actors.filter((a) => a.modelPath) };
		if (!rt) {
			const gen = bootGen;
			booting ??= boot();
			const fresh = await booting;
			if (gen !== bootGen || destroyed) {
				// bị teardown (đổi kiểu cảnh / đóng tab) trong lúc dựng: thả lease ngay, không giữ canvas trong host cũ
				if (fresh && rt !== fresh) disposeRuntime(fresh);
				return;
			}
			rt = fresh;
			booting = null;
		}
		const r = rt;
		if (!r || token !== syncToken) return;
		paused = false;
		const { THREE } = r;
		try {
			if (r.bgPath !== want.bgPath) {
				r.bg?.dispose();
				r.bg = null;
				r.bgPath = want.bgPath;
				r.scene.background = new THREE.Color(0x0b0e16);
				if (want.bgPath) {
					const tex = await new THREE.TextureLoader().loadAsync(mediaUrl(want.bgPath));
					if (token !== syncToken || rt !== r) return void tex.dispose();
					tex.colorSpace = THREE.SRGBColorSpace;
					r.bg = tex;
					r.scene.background = tex;
				}
			}
			if (want.actors.length) status = 'Đang nạp mô hình…';
			const { clone } = await import('three/examples/jsm/utils/SkeletonUtils.js');
			const built: THREE_NS.Group[] = [];
			for (const a of want.actors) {
				let proto = r.protos.get(a.modelPath!);
				if (!proto) {
					proto = r.load(a.modelPath!);
					r.protos.set(a.modelPath!, proto);
				}
				const inst = clone(await proto);
				if (token !== syncToken || rt !== r) return;
				// chuẩn hóa như bản mẫu: đứng trên sàn, giữa chỗ đứng, cao FIG_H, xoay cho nhìn ra khán giả
				inst.rotation.y = THREE.MathUtils.degToRad(a.yaw);
				const holder = new THREE.Group();
				holder.add(inst);
				const box = new THREE.Box3().setFromObject(holder);
				inst.scale.multiplyScalar(FIG_H / Math.max(box.getSize(new THREE.Vector3()).y, 1e-3));
				const box2 = new THREE.Box3().setFromObject(holder);
				const c = box2.getCenter(new THREE.Vector3());
				inst.position.set(-c.x, -box2.min.y, -c.z);
				holder.position.x = SLOT_X[a.slot];
				applyHologram(inst, a.hologram, a.color);
				built.push(holder);
			}
			clearActors(r);
			for (const g of built) r.root.add(g);
			r.revealT = want.actors.some((a) => a.hologram) ? 0 : -1;
			if (r.revealT < 0) setHologramReveal(r.root, 99);
			r.loop.setContinuous('vn-stage', built.length > 0);
			r.loop.invalidate();
			status = '';
		} catch (err) {
			if (token === syncToken) status = `Không dựng được sân khấu: ${err instanceof Error ? err.message : String(err)}`;
		}
	}

	$effect(() => {
		// đọc đủ phụ thuộc để chạy lại khi đổi câu / nền / người / hologram
		const key = JSON.stringify([scene.kind, assetPath, actors.map((a) => [a.slot, a.modelPath, a.hologram, a.color, a.yaw])]);
		if (scene.kind !== 'stage3d') {
			teardown();
			return;
		}
		if (!host || paused) return;
		void key;
		void sync();
	});

	onMount(() => {
		const onRelease = () => teardown('Đã tạm tắt 3D để nhường VRAM — bấm để mở lại.');
		window.addEventListener(RELEASE_WEBGL_VRAM_EVENT, onRelease);
		return () => window.removeEventListener(RELEASE_WEBGL_VRAM_EVENT, onRelease);
	});

	onDestroy(() => {
		destroyed = true;
		teardown();
	});

	function reopen() {
		paused = false;
		status = '';
	}
</script>

{#if big}<button type="button" class="scrim" aria-label="Thu nhỏ sân khấu" onclick={() => (big = false)}></button>{/if}
<div class="vn-stage3d {big ? 'big' : ''}" data-testid="vn-stage3d">
	<button type="button" class="zoom" onclick={() => (big = !big)} title={big ? 'Thu nhỏ' : 'Phóng to sân khấu'}>{big ? '✕' : '⤢'}</button>
	{#if scene.kind === 'clip'}
		{#if assetPath}
			<!-- svelte-ignore a11y_media_has_caption -->
			<video class="media" src={mediaUrl(assetPath)} muted loop autoplay playsinline controls></video>
		{:else}
			<div class="empty">{assetLost ? 'Clip trỏ tới mục kho không còn.' : 'Chưa chọn clip.'}</div>
		{/if}
	{:else if scene.kind === 'manga'}
		{#if assetPath}
			<img class="media" src={mediaUrl(assetPath)} alt="Khung manga" />
		{:else}
			<div class="empty">{assetLost ? 'Khung manga trỏ tới mục kho không còn.' : 'Chưa chọn khung manga.'}</div>
		{/if}
	{:else}
		<div class="viewport" bind:this={host}></div>
		<div class="slots">
			{#each noModel as a (a.slot + a.cast_id)}
				<div class="nomodel" style="--c:{a.color}; left:{a.slot === 'left' ? 6 : a.slot === 'center' ? 37 : 68}%">
					<b>{a.name}</b>chưa có mô hình<small>chỗ {SLOT_VI[a.slot]}</small>
				</div>
			{/each}
		</div>
		{#if assetLost}<div class="tag err">Ảnh nền trỏ tới mục kho không còn</div>{/if}
		{#if status}
			<button type="button" class="overlay" onclick={reopen} disabled={!paused}>{status}</button>
		{/if}
	{/if}
</div>

<style>
	.vn-stage3d {
		position: relative;
		aspect-ratio: 16 / 9;
		border-radius: var(--radius-md);
		overflow: hidden;
		background: #0b0e16;
		border: 1px solid var(--brass-line);
	}
	.vn-stage3d.big {
		position: fixed;
		z-index: 41;
		left: 50%;
		top: 50%;
		width: min(86vw, 150vh);
		transform: translate(-50%, -50%);
	}
	.scrim {
		position: fixed;
		inset: 0;
		z-index: 40;
		border: none;
		background: rgba(4, 6, 10, 0.78);
	}
	.zoom {
		position: absolute;
		top: 6px;
		right: 6px;
		z-index: 2;
		width: 26px;
		height: 26px;
		border-radius: var(--radius-sm);
		border: 1px solid var(--brass-line);
		background: rgba(8, 10, 15, 0.7);
		color: var(--brass-bright);
		cursor: pointer;
	}
	.viewport,
	.media {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		object-fit: cover;
	}
	.viewport :global(canvas) {
		width: 100% !important;
		height: 100% !important;
	}
	.empty {
		position: absolute;
		inset: 0;
		display: grid;
		place-items: center;
		color: var(--text-muted);
		font-size: 12px;
	}
	.slots {
		position: absolute;
		inset: 0;
		pointer-events: none;
	}
	.nomodel {
		position: absolute;
		bottom: 8%;
		width: 26%;
		padding: 8px 6px;
		border: 1px dashed var(--amber-warn);
		border-radius: var(--radius-sm);
		background: rgba(8, 10, 15, 0.72);
		color: var(--amber-warn);
		font-size: 11px;
		text-align: center;
		display: flex;
		flex-direction: column;
		gap: 2px;
	}
	.nomodel b {
		color: var(--c);
		font-size: 12px;
	}
	.nomodel small {
		color: var(--text-muted);
	}
	.tag {
		position: absolute;
		top: 8px;
		left: 8px;
		font-size: 11px;
		padding: 2px 8px;
		border-radius: 999px;
		background: rgba(8, 10, 15, 0.8);
	}
	.tag.err {
		color: var(--crimson-err);
	}
	.overlay {
		position: absolute;
		inset: auto 8px 8px 8px;
		padding: 6px 10px;
		border-radius: var(--radius-sm);
		border: 1px solid var(--brass-line);
		background: rgba(8, 10, 15, 0.82);
		color: var(--text-secondary);
		font-size: 11.5px;
		text-align: left;
	}
	.overlay:not(:disabled) {
		cursor: pointer;
		color: var(--brass-bright);
	}
</style>
