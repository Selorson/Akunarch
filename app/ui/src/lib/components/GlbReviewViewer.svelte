<script lang="ts">
	// Khung xoay coi 4 góc cho kết quả .glb từ mây (Đợt 2 · Phần C): mượn renderer dùng chung, không tạo context WebGL mới.
	import { onDestroy, onMount } from 'svelte';
	import { mediaUrl } from '$lib/ipc';
	import { acquireStage, RELEASE_WEBGL_VRAM_EVENT, type StageLease } from '$lib/webgl/webgl-stage';
	import { disposeObject3DDeep } from '$lib/webgl/dispose';
	import { getSharedKtx2Loader } from '$lib/webgl/ktx2';

	interface Props {
		path: string;
		cacheKey?: string | number;
	}

	let { path, cacheKey }: Props = $props();

	const ANGLES = [
		{ label: 'Trước', deg: 0 },
		{ label: 'Phải', deg: 90 },
		{ label: 'Sau', deg: 180 },
		{ label: 'Trái', deg: 270 }
	];

	let host: HTMLDivElement;
	let status = $state('Đang nạp mô hình…');
	let activeDeg = $state(0);
	let spinning = $state(false);
	let stats = $state('');
	let ready = $state(false);
	let renderAt: ((deg: number) => void) | null = null;
	let setSpin: ((on: boolean) => void) | null = null;
	let cleanup: (() => void) | null = null;
	let destroyed = false;

	function showAngle(deg: number) {
		activeDeg = deg;
		spinning = false;
		setSpin?.(false);
		renderAt?.(deg);
	}

	function toggleSpin() {
		spinning = !spinning;
		setSpin?.(spinning);
	}

	onMount(() => {
		const onRelease = () => {
			cleanup?.();
			status = 'Đã tạm tắt 3D để nhường VRAM — bấm một góc để mở lại.';
		};
		window.addEventListener(RELEASE_WEBGL_VRAM_EVENT, onRelease);
		void start();
		return () => window.removeEventListener(RELEASE_WEBGL_VRAM_EVENT, onRelease);
	});

	onDestroy(() => {
		destroyed = true;
		cleanup?.();
	});

	async function start() {
		try {
			const THREE = await import('three');
			const { GLTFLoader } = await import('three/examples/jsm/loaders/GLTFLoader.js');
			const { DRACOLoader } = await import('three/examples/jsm/loaders/DRACOLoader.js');
			if (destroyed) return;
			const w = Math.max(host.clientWidth, 320);
			const h = Math.max(host.clientHeight, 240);
			host.innerHTML = '';
			const lease: StageLease = await acquireStage(
				host,
				{
					toneMapping: THREE.ACESFilmicToneMapping,
					toneMappingExposure: 1.05,
					outputColorSpace: THREE.SRGBColorSpace,
					pixelRatio: Math.min(window.devicePixelRatio || 1, 1),
					width: w,
					height: h
				},
				() => cleanup?.()
			);
			const renderer = lease.renderer;
			const scene = new THREE.Scene();
			scene.background = new THREE.Color(0x0b0e16);
			scene.add(new THREE.HemisphereLight(0xffffff, 0x30343c, 1.6));
			const sun = new THREE.DirectionalLight(0xffffff, 2.2);
			sun.position.set(4, 8, 6);
			scene.add(sun);
			const camera = new THREE.PerspectiveCamera(35, w / h, 0.01, 500);

			const draco = new DRACOLoader();
			draco.setDecoderPath('/draco/');
			const loader = new GLTFLoader();
			loader.setDRACOLoader(draco);
			loader.setKTX2Loader(await getSharedKtx2Loader(renderer));
			const gltf = await loader.loadAsync(mediaUrl(path, cacheKey));
			if (destroyed || !lease.active) {
				disposeObject3DDeep(gltf.scene);
				draco.dispose();
				lease.release();
				return;
			}
			const root = gltf.scene;
			scene.add(root);
			const box = new THREE.Box3().setFromObject(root);
			const size = box.getSize(new THREE.Vector3());
			const center = box.getCenter(new THREE.Vector3());
			const radius = Math.max(size.length() / 2, 0.01);
			let tris = 0;
			root.traverse((o) => {
				const g = (o as { geometry?: { index: { count: number } | null; attributes: { position?: { count: number } } } }).geometry;
				if (g) tris += g.index ? g.index.count / 3 : (g.attributes.position?.count ?? 0) / 3;
			});
			stats = `${size.x.toFixed(2)} × ${size.y.toFixed(2)} × ${size.z.toFixed(2)} (đơn vị mô hình) · ${Math.round(tris).toLocaleString('vi-VN')} tam giác`;

			const dist = radius / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) * 1.05;
			let current = activeDeg;
			renderAt = (deg: number) => {
				if (!lease.active) return;
				current = deg;
				const rad = THREE.MathUtils.degToRad(deg);
				camera.position.set(
					center.x + Math.sin(rad) * dist * 0.94,
					center.y + dist * 0.34,
					center.z + Math.cos(rad) * dist * 0.94
				);
				camera.lookAt(center);
				renderer.render(scene, camera);
			};
			setSpin = (on: boolean) => {
				if (!lease.active) return;
				renderer.setAnimationLoop(
					on
						? () => {
								current = (current + 0.6) % 360;
								renderAt?.(current);
							}
						: null
				);
			};
			cleanup = () => {
				cleanup = null;
				ready = false;
				renderAt = null;
				setSpin = null;
				if (lease.active) renderer.setAnimationLoop(null);
				disposeObject3DDeep(root);
				draco.dispose();
				lease.release();
			};
			status = '';
			ready = true;
			renderAt(activeDeg);
		} catch (err) {
			status = `Không mở được mô hình: ${err instanceof Error ? err.message : String(err)}`;
		}
	}

	function reopen(deg: number) {
		if (!renderAt) {
			activeDeg = deg;
			status = 'Đang nạp mô hình…';
			void start();
			return;
		}
		showAngle(deg);
	}
</script>

<div class="glb-review" data-testid="glb-review-viewer">
	<div class="viewport" bind:this={host}></div>
	{#if status}
		<div class="overlay">{status}</div>
	{/if}
	<div class="angle-row">
		{#each ANGLES as a (a.deg)}
			<button
				type="button"
				class="btn btn-sm {activeDeg === a.deg && !spinning ? 'btn-cyan' : ''}"
				onclick={() => reopen(a.deg)}
			>
				{a.label}
			</button>
		{/each}
		<button type="button" class="btn btn-sm {spinning ? 'btn-brass' : ''}" onclick={toggleSpin} disabled={!ready}>
			↻ Xoay
		</button>
	</div>
	{#if stats}
		<div class="stats mono">{stats}</div>
	{/if}
</div>

<style>
	.glb-review {
		position: relative;
		display: flex;
		flex-direction: column;
		gap: 6px;
	}
	.viewport {
		width: 100%;
		height: 260px;
		border-radius: var(--radius-sm);
		overflow: hidden;
		background: #0b0e16;
		border: 1px solid var(--brass-line);
	}
	.overlay {
		position: absolute;
		top: 110px;
		left: 0;
		right: 0;
		text-align: center;
		font-size: 12px;
		color: var(--text-secondary);
		pointer-events: none;
	}
	.angle-row {
		display: flex;
		gap: 5px;
		flex-wrap: wrap;
	}
	.stats {
		font-size: 11px;
		color: var(--text-muted);
	}
</style>
