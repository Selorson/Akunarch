<script lang="ts">
	// Khung Flycam 3D (Đợt 4, thiết kế 5.7): anh tả cảnh → AI trình 3 phương án → xem qua máy quay thật (khung cine,
	// lưới 1/3) → kéo điểm trên bản đồ nhỏ thành điểm ghim / gõ sửa bằng lời → 💾 Chốt → 🎞 Xuất nháp sang FilmForge.
	// Dùng chung cho thế giới mở (scope "world") và mọi dự án lẻ ("project:<slug>[:mechanism]").
	import { onDestroy, onMount, untrack } from 'svelte';
	import type * as THREE from 'three';
	import { listen } from '@tauri-apps/api/event';
	import { api } from '$lib/ipc';
	import { acquireStage, type StageLease } from '$lib/webgl/webgl-stage';
	import { createOnDemandLoop, type OnDemandLoop } from '$lib/webgl/on-demand-loop';
	import { disposeObject3DDeep } from '$lib/webgl/dispose';
	import { getSharedKtx2Loader } from '$lib/webgl/ktx2';
	import type { FlycamAiStatus, FlycamListItem, FlycamOrder, FlycamResult, FlycamScene, WorldAtlas } from '$lib/types';
	import {
		EXPORT_ASPECT,
		EXPORT_H,
		EXPORT_W,
		blenderToThree,
		cineBarPx,
		fitAspect,
		flyDuration,
		flyPose,
		loadAiPrefs,
		mapProjector,
		saveAiPrefs,
		violationMarks,
		waypointTimes,
		type AiPrefs
	} from './flycam-math';
	import { buildTerrain, makeHouses, paintWorldMinimap, streamHouses, worldMapBounds, type HouseSlot } from './world-stage';
	import { loadProjectModel, topDownImage, type ProjectModel } from './project-stage';
	import { applyPose, renderExport } from './flycam-export';
	import { flycamBridge } from './flycam-bridge.svelte';

	interface Props {
		scope: string;
		title: string;
		atlas?: WorldAtlas | null;
		glbPath?: string | null;
		openIds?: string[];
		onClose: () => void;
	}
	let { scope, title, atlas = null, glbPath = null, openIds = [], onClose }: Props = $props();
	const isWorld = $derived(scope === 'world');

	let host = $state<HTMLDivElement | null>(null);
	let mapCv = $state<HTMLCanvasElement | null>(null);
	let sceneBook = $state<FlycamScene | null>(null);
	let saved = $state<FlycamListItem[]>([]);
	let options = $state<FlycamResult[]>([]);
	let sel = $state(-1);
	let t = $state(0);
	let playing = $state(false);
	let text = $state('');
	let seconds = $state(8);
	let prefs = $state<AiPrefs>(loadAiPrefs());
	let aiStatus = $state<FlycamAiStatus | null>(null);
	let busy = $state(false);
	let progress = $state('');
	let error = $state('');
	let lastAi = $state<Record<string, unknown> | null>(null);
	let cine = $state<'2.39' | '16:9'>('2.39');
	let thirds = $state(true);
	let mapBig = $state(false);
	let clipName = $state<string | null>(null);
	let ffProjects = $state<{ id: string; name: string }[]>([]);
	let ffProject = $state('');
	let saveName = $state('');
	let exporting = $state(false);
	let exportMsg = $state('');
	let rect = $state({ w: 0, h: 0, x: 0, y: 0 });

	let cur = $derived(sel >= 0 ? (options[sel] ?? null) : null);
	let frames = $derived(cur?.three_frames ?? []);
	let fps = $derived(cur?.fps ?? 24);
	let duration = $derived(flyDuration(frames, fps));
	let marks = $derived(cur ? violationMarks(cur.violations ?? [], duration) : []);
	let wpTimes = $derived(cur ? waypointTimes(cur.waypoints ?? [], frames, fps) : []);
	let pins = $derived(cur?.order?.pins ?? []);
	let bar = $derived(cine === '2.39' ? cineBarPx(rect.w, rect.h) : 0);
	let agyModels = $derived(aiStatus?.status.agy.models ?? []);
	let claudeModels = $derived(aiStatus?.claude_models ?? [{ value: 'sonnet', label: 'Sonnet' }]);

	interface Stage {
		T: typeof THREE;
		lease: StageLease;
		scene: THREE.Scene;
		camera: THREE.PerspectiveCamera;
		controls: import('three/examples/jsm/controls/OrbitControls.js').OrbitControls;
		loop: OnDemandLoop;
		loader: import('three/examples/jsm/loaders/GLTFLoader.js').GLTFLoader;
		houses: HouseSlot[];
		model: ProjectModel | null;
		mapImg: HTMLCanvasElement | null;
		mapMin: [number, number];
		mapMax: [number, number];
		disposed: boolean;
	}
	let stage: Stage | null = null;

	// ---------------- dữ liệu ----------------
	async function refreshList() {
		try {
			saved = await api.flycamList(scope);
		} catch (e) {
			error = String(e);
		}
	}

	async function loadIds(ids: string[]) {
		const got: FlycamResult[] = [];
		for (const id of ids) {
			try {
				got.push({ ...(await api.flycamLoad(scope, id)), id });
			} catch (e) {
				error = String(e);
			}
		}
		if (got.length) {
			options = got;
			select(0);
			// tệp giải bằng bản cũ (chưa có chấm luật / tiêu cự từng khung): giải lại để có số đo + vạch vi phạm
			if (got.length === 1 && !got[0].violations) await resolveCurrent(got[0].order ? cleanOrder(got[0].order) : null, got[0].order ? null : rawSpec(got[0]));
		}
	}

	onMount(() => {
		let un: (() => void) | null = null;
		(async () => {
			try {
				sceneBook = await api.flycamScene(scope, false);
				clipName = sceneBook.clips.find((c) => /idle/i.test(c.name))?.name ?? null;
			} catch (e) {
				error = String(e);
			}
			await refreshList();
			if (openIds.length) await loadIds(openIds);
			api.flycamAiStatus().then((s) => (aiStatus = s)).catch(() => {});
			api.flycamFilmforgeProjects().then((p) => (ffProjects = p)).catch(() => {});
			un = await listen<{ stage: string; msg: string }>('akunarch://flycam-progress', (e) => (progress = e.payload.msg));
		})();
		return () => un?.();
	});

	function select(k: number) {
		sel = k;
		t = 0;
		playing = false;
		const o = options[k];
		if (o) {
			seconds = o.duration_sec;
			saveName = o.name ?? o.order?.title ?? '';
		}
		stage?.loop.invalidate();
	}

	function cleanOrder(o: FlycamOrder): FlycamOrder {
		const { recipe, subject, duration_sec, params, pins: p, title: tt, intent } = o;
		return { recipe, subject, duration_sec, params, pins: p ?? [], title: tt, intent };
	}

	function rawSpec(r: FlycamResult): Record<string, unknown> {
		const { frames: _f, three_frames: _t, report: _r, violations: _v, ...rest } = r;
		return rest;
	}

	/** Giải lại phương án đang chọn (sau khi kéo ghim / đổi số giây / bỏ ghim), giữ tên + lời tả + AI. */
	async function resolveCurrent(order: FlycamOrder | null, raw: Record<string, unknown> | null) {
		if (!cur) return;
		busy = true;
		error = '';
		try {
			const r = await api.flycamSolve(scope, { options: [order ?? raw] });
			const res = r.results[0];
			if (res.error) throw new Error(res.error);
			const keep = { id: cur.id, name: cur.name, prompt: cur.prompt, ai: cur.ai };
			options[sel] = { ...res, ...keep };
			stage?.loop.invalidate();
		} catch (e) {
			error = String(e);
		} finally {
			busy = false;
		}
	}

	async function setPin(k: number, pos: number[]) {
		if (!cur) return;
		const w = cur.waypoints[k];
		if (cur.order) {
			const u = w.u ?? k / Math.max(1, cur.waypoints.length - 1);
			const others = (cur.order.pins ?? []).filter((p) => Math.abs(p.u - u) > 1e-6);
			await resolveCurrent({ ...cleanOrder(cur.order), pins: [...others, { u, pos }] }, null);
		} else {
			const raw = rawSpec(cur);
			const wps = (cur.waypoints ?? []).map((x, i) => (i === k ? { ...x, pos, pin: k + 1 } : x));
			await resolveCurrent(null, { ...raw, waypoints: wps });
		}
	}

	async function unpin() {
		if (cur?.order) await resolveCurrent({ ...cleanOrder(cur.order), pins: [] }, null);
	}

	async function applySeconds() {
		if (!cur) return;
		if (cur.order) await resolveCurrent({ ...cleanOrder(cur.order), duration_sec: seconds }, null);
		else await resolveCurrent(null, { ...rawSpec(cur), duration_sec: seconds });
	}

	async function plan() {
		if (!text.trim() || busy) return;
		busy = true;
		error = '';
		progress = '';
		saveAiPrefs(prefs);
		const revise = cur?.order ? { order: cleanOrder(cur.order), pins: cur.order.pins ?? [] } : null;
		try {
			const r = await api.flycamAiPlan({ scope, text, seconds, cli: prefs.cli, model: prefs.model, effort: prefs.effort, current: revise });
			lastAi = r.ai as unknown as Record<string, unknown>;
			const ai = { cli: prefs.cli, model: prefs.model, effort: prefs.effort };
			if (revise && cur) {
				const keep = { id: cur.id, name: cur.name };
				options[sel] = { ...r.results[0], ...keep, prompt: `${cur.prompt ?? ''} · ${text}`.replace(/^ · /, ''), ai };
			} else {
				options = r.results.map((x) => ({ ...x, prompt: text, ai }));
				select(Math.max(0, options.findIndex((x) => !x.error)));
			}
			text = '';
		} catch (e) {
			error = String(e);
		} finally {
			busy = false;
		}
	}

	function newPlan() {
		sel = -1;
		options = [];
		playing = false;
	}

	function slugify(s: string): string {
		return (
			s
				.replace(/đ/g, 'd')
				.replace(/Đ/g, 'D')
				.normalize('NFD')
				.replace(/[̀-ͯ]/g, '')
				.toLowerCase()
				.replace(/[^a-z0-9]+/g, '-')
				.replace(/^-+|-+$/g, '')
				.slice(0, 60) || 'duong-bay'
		);
	}

	async function save() {
		if (!cur) return;
		busy = true;
		error = '';
		try {
			const name = saveName.trim() || cur.order?.title || cur.recipe?.name_vi || 'Đường bay';
			const id = cur.id ?? slugify(name);
			const opt = cur.order ? cleanOrder(cur.order) : rawSpec(cur);
			const r = await api.flycamSolve(scope, { name, prompt: cur.prompt ?? '', ai: cur.ai ?? {}, options: [opt] }, true, id);
			options[sel] = { ...r.results[0], id, name, prompt: cur.prompt, ai: cur.ai };
			await refreshList();
			progress = `💾 Đã chốt: ${id}`;
		} catch (e) {
			error = String(e);
		} finally {
			busy = false;
		}
	}

	async function remove(id: string) {
		if (!confirm(`Xoá đường bay "${id}"? (xoá tệp JSON trong thư mục Flycam)`)) return;
		try {
			await api.flycamDelete(scope, id);
			await refreshList();
		} catch (e) {
			error = String(e);
		}
	}

	// ---------------- sân khấu 3D ----------------
	function layout(el: HTMLDivElement) {
		rect = fitAspect(el.clientWidth || 960, el.clientHeight || 540, EXPORT_ASPECT);
	}

	$effect(() => {
		const el = host;
		const a = atlas;
		const glb = glbPath;
		if (!el || (scope === 'world' && !a) || (scope !== 'world' && !glb)) return;
		let teardown: (() => void) | null = null;
		let cancelled = false;
		(async () => {
			const T = await import('three');
			const { OrbitControls } = await import('three/examples/jsm/controls/OrbitControls.js');
			const { GLTFLoader } = await import('three/examples/jsm/loaders/GLTFLoader.js');
			const { DRACOLoader } = await import('three/examples/jsm/loaders/DRACOLoader.js');
			if (cancelled) return;
			layout(el);
			const lease = await acquireStage(
				el,
				{
					toneMapping: T.ACESFilmicToneMapping,
					toneMappingExposure: 1.0,
					outputColorSpace: T.SRGBColorSpace,
					shadowMapEnabled: false,
					pixelRatio: Math.min(window.devicePixelRatio || 1, 2),
					width: rect.w,
					height: rect.h
				},
				() => teardown?.()
			);
			const renderer = lease.renderer;
			const ktx2 = await getSharedKtx2Loader(renderer);
			if (cancelled || !lease.active) {
				lease.release();
				return;
			}
			lease.canvas.style.position = 'absolute';
			const scene = new T.Scene();
			scene.add(new T.HemisphereLight('#dbeeff', '#3b4a32', 1.1));
			const sun = new T.DirectionalLight('#fff1d6', 2.2);
			sun.position.set(-600, 900, 500);
			scene.add(sun);
			const draco = new DRACOLoader();
			draco.setDecoderPath('/draco/');
			const loader = new GLTFLoader();
			loader.setDRACOLoader(draco);
			loader.setKTX2Loader(ktx2);
			const camera = new T.PerspectiveCamera(30, EXPORT_ASPECT, 1, 9000);
			const controls = new OrbitControls(camera, renderer.domElement);
			controls.enableDamping = true;

			let houses: HouseSlot[] = [];
			let model: ProjectModel | null = null;
			let mapImg: HTMLCanvasElement | null = null;
			let mapMin: [number, number] = [-1, -1];
			let mapMax: [number, number] = [1, 1];
			if (a) {
				scene.background = new T.Color('#9cc3df');
				scene.fog = new T.Fog('#9cc3df', 900, 3600);
				scene.add(buildTerrain(T, a));
				houses = makeHouses(T, a, scene);
				camera.position.set(0, 1500, 1900);
				controls.target.set(0, 60, 0);
				mapImg = paintWorldMinimap(a, 512);
				const b = worldMapBounds(a);
				mapMin = b.min;
				mapMax = b.max;
			} else if (glb) {
				scene.background = new T.Color('#2a323c');
				// vật liệu PBR cần ánh sáng môi trường (sân khấu PBR gốc dùng HDRI); RoomEnvironment có sẵn trong three
				const { RoomEnvironment } = await import('three/examples/jsm/environments/RoomEnvironment.js');
				const pmrem = new T.PMREMGenerator(renderer);
				scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
				pmrem.dispose();
				try {
					model = await loadProjectModel(T, loader, glb);
				} catch (e) {
					error = `Không nạp được mô hình: ${e}`;
				}
				if (model) {
					scene.add(model.root);
					const box = new T.Box3().setFromObject(model.root);
					const size = box.getSize(new T.Vector3());
					const diag = size.length() || 10;
					camera.near = Math.max(0.01, diag * 0.002);
					camera.far = diag * 40;
					const grid = new T.GridHelper(diag * 4, 40, '#5b6b7d', '#3a4652');
					grid.position.y = sceneBook?.ground.z ?? box.min.y;
					scene.add(grid);
					const c = box.getCenter(new T.Vector3());
					camera.position.set(c.x + diag, c.y + diag * 0.6, c.z + diag);
					controls.target.copy(c);
					const td = topDownImage(T, renderer, scene, box);
					mapImg = td.canvas;
					mapMin = td.min;
					mapMax = td.max;
				}
			}
			if (cancelled) {
				lease.release();
				return;
			}

			let s: Stage;
			const loop = createOnDemandLoop((dt) => {
				if (untrack(() => exporting)) return false;
				let moving = false;
				const fr = untrack(() => frames);
				if (fr.length) {
					if (untrack(() => playing)) {
						const d = untrack(() => duration);
						const nt = Math.min(d, untrack(() => t) + dt);
						t = nt;
						if (nt >= d) playing = false;
						moving = true;
					}
					applyPose(camera, fr, untrack(() => fps), untrack(() => t), EXPORT_ASPECT);
				} else if (controls.update()) {
					moving = true;
				}
				if (houses.length) {
					void streamHouses(houses, scene, loader, camera.position, () => s.loop.invalidate(), () => s.disposed);
				}
				model?.setClipTime(untrack(() => clipName), untrack(() => t));
				renderer.render(scene, camera);
				drawMap();
				return moving;
			});
			const onChange = () => loop.invalidate();
			controls.addEventListener('change', onChange);
			const onResize = () => {
				layout(el);
				renderer.setSize(rect.w, rect.h, false);
				lease.canvas.style.width = `${rect.w}px`;
				lease.canvas.style.height = `${rect.h}px`;
				lease.canvas.style.left = `${rect.x}px`;
				lease.canvas.style.top = `${rect.y}px`;
				loop.invalidate();
			};
			const ro = new ResizeObserver(onResize);
			ro.observe(el);
			onResize();
			s = { T, lease, scene, camera, controls, loop, loader, houses, model, mapImg, mapMin, mapMax, disposed: false };
			stage = s;
			registerHandle();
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
				if (flycamBridge.studio?.scope === scope) flycamBridge.studio = null;
			};
		})();
		return () => {
			cancelled = true;
			teardown?.();
		};
	});

	// vẽ lại khi đổi phương án / tua / tham số khung
	$effect(() => {
		void frames;
		void t;
		void clipName;
		stage?.loop.invalidate();
	});
	$effect(() => {
		const on = playing;
		stage?.loop.setContinuous('flycam', on);
		stage?.loop.invalidate();
	});

	function togglePlay() {
		if (!frames.length) return;
		if (!playing && t >= duration) t = 0;
		playing = !playing;
	}

	// ---------------- bản đồ nhỏ ----------------
	let dragK = -1;
	let dragPx: [number, number] | null = null;

	function mapGeom() {
		const s = stage;
		const cv = mapCv;
		if (!s || !cv) return null;
		return { s, cv, P: mapProjector(s.mapMin, s.mapMax, cv.width) };
	}

	function drawMap() {
		const g = mapGeom();
		if (!g) return;
		const { s, cv, P } = g;
		const ctx = cv.getContext('2d');
		if (!ctx) return;
		ctx.clearRect(0, 0, cv.width, cv.height);
		if (s.mapImg) {
			const [x0, y0] = P.toPx(s.mapMin[0], s.mapMin[1]);
			const [x1, y1] = P.toPx(s.mapMax[0], s.mapMax[1]);
			ctx.drawImage(s.mapImg, x0, y0, x1 - x0, y1 - y0);
		}
		const fr = frames;
		if (fr.length) {
			ctx.strokeStyle = '#ffd166';
			ctx.lineWidth = 2;
			ctx.beginPath();
			fr.forEach((f, i) => {
				const [x, y] = P.toPx(f.pos[0], f.pos[2]);
				if (i === 0) ctx.moveTo(x, y);
				else ctx.lineTo(x, y);
			});
			ctx.stroke();
			(cur?.waypoints ?? []).forEach((w, k) => {
				if (!Array.isArray(w.pos)) return;
				const p3 = blenderToThree(w.pos);
				let [x, y] = P.toPx(p3[0], p3[2]);
				if (k === dragK && dragPx) [x, y] = dragPx;
				ctx.fillStyle = w.pin ? '#ff7a45' : '#4cc9f0';
				ctx.beginPath();
				ctx.arc(x, y, w.pin ? 6 : 4.5, 0, Math.PI * 2);
				ctx.fill();
			});
			const p = flyPose(fr, fps, t);
			const [cx, cy] = P.toPx(p.pos[0], p.pos[2]);
			ctx.fillStyle = '#ffffff';
			ctx.strokeStyle = '#000000';
			ctx.beginPath();
			ctx.arc(cx, cy, 5, 0, Math.PI * 2);
			ctx.fill();
			ctx.stroke();
		}
	}

	function mapXY(e: PointerEvent): [number, number] {
		const cv = mapCv!;
		const r = cv.getBoundingClientRect();
		return [((e.clientX - r.left) / r.width) * cv.width, ((e.clientY - r.top) / r.height) * cv.height];
	}

	function mapDown(e: PointerEvent) {
		const g = mapGeom();
		if (!g || !cur || busy) return;
		const [mx, my] = mapXY(e);
		let best = 10;
		dragK = -1;
		(cur.waypoints ?? []).forEach((w, k) => {
			if (!Array.isArray(w.pos)) return;
			const p3 = blenderToThree(w.pos);
			const [x, y] = g.P.toPx(p3[0], p3[2]);
			const d = Math.hypot(x - mx, y - my);
			if (d < best) {
				best = d;
				dragK = k;
			}
		});
		if (dragK >= 0) {
			dragPx = [mx, my];
			(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
		}
	}

	function mapMove(e: PointerEvent) {
		if (dragK < 0) return;
		dragPx = mapXY(e);
		drawMap();
	}

	async function mapUp() {
		const g = mapGeom();
		const k = dragK;
		const px = dragPx;
		dragK = -1;
		dragPx = null;
		if (!g || k < 0 || !px || !cur) return;
		const w = cur.waypoints[k];
		if (!Array.isArray(w.pos)) return;
		const [x, z] = g.P.toWorld(px[0], px[1]);
		await setPin(k, [Math.round(x * 100) / 100, Math.round(-z * 100) / 100, w.pos[2]]);
	}

	// ---------------- xuất nháp ----------------
	async function exportDraft(): Promise<unknown> {
		const s = stage;
		if (!s || !cur || exporting) return null;
		exporting = true;
		playing = false;
		error = '';
		exportMsg = 'Đang mở ffmpeg…';
		const near = isWorld ? 5 : (sceneBook?.depth.near ?? 0.5);
		const far = isWorld ? 1500 : (sceneBook?.depth.far ?? 100);
		const id = cur.id ?? slugify(saveName || cur.order?.title || cur.recipe?.name_vi || 'duong-bay');
		let session = '';
		try {
			session = await api.flycamExportBegin({ scope, id, width: EXPORT_W, height: EXPORT_H, fps, frames: frames.length });
			const secs = await renderExport({
				T: s.T,
				renderer: s.lease.renderer,
				scene: s.scene,
				camera: s.camera,
				frames,
				fps,
				near,
				far,
				session,
				beforeFrame: async (_i, tt) => {
					if (s.houses.length) await streamHouses(s.houses, s.scene, s.loader, s.camera.position, () => {}, () => s.disposed);
					s.model?.setClipTime(clipName, tt);
				},
				onProgress: (d, n) => (exportMsg = `Đang vẽ khung ${d}/${n}…`),
				aborted: () => s.disposed
			});
			const camera = {
				name: cur.name || saveName.trim() || cur.order?.title || id,
				prompt: cur.prompt ?? '',
				variant: 'draft',
				depth_mapping: { kind: 'log', near_m: near, far_m: far },
				clip: clipName,
				camera: (cur.frames ?? []).map((f, i) => ({ frame: i + 1, pos: f.pos, look: f.look, lens_mm: f.lens_mm, roll_deg: f.roll_deg ?? 0 }))
			};
			const rep = await api.flycamExportFinish(session, camera, ffProject || null);
			exportMsg = `🎞 Xong ${rep.beauty_frames}/${rep.frames_expected} khung màu, ${rep.depth_frames} khung sâu · vẽ ${secs.toFixed(1)} s${rep.filmforge_dir ? ` · đã gửi ${rep.filmforge_dir}` : ` · ở ${rep.dir}`}`;
			return { ...rep, render_seconds: secs };
		} catch (e) {
			if (session) await api.flycamExportCancel(session).catch(() => {});
			error = String(e);
			exportMsg = '';
			return null;
		} finally {
			exporting = false;
			s.loop.invalidate();
		}
	}

	/** Ảnh 1 khung 1280×720 kèm khung cine 2,39:1 + lưới 1/3 (dùng cho lưới ảnh kiểm thu). */
	function snapshot(at: number, overlay = true): string {
		const s = stage;
		if (!s || !frames.length) return '';
		const r = s.lease.renderer;
		const prev = r.getSize(new s.T.Vector2());
		const ratio = r.getPixelRatio();
		r.setPixelRatio(1);
		r.setSize(EXPORT_W, EXPORT_H, false);
		applyPose(s.camera, frames, fps, at, EXPORT_ASPECT);
		s.model?.setClipTime(clipName, at);
		r.setRenderTarget(null);
		r.render(s.scene, s.camera);
		const cv = document.createElement('canvas');
		cv.width = EXPORT_W;
		cv.height = EXPORT_H;
		const ctx = cv.getContext('2d')!;
		ctx.drawImage(r.domElement, 0, 0, EXPORT_W, EXPORT_H);
		r.setPixelRatio(ratio);
		r.setSize(prev.x, prev.y, false);
		if (overlay) {
			const b = cineBarPx(EXPORT_W, EXPORT_H);
			ctx.fillStyle = 'rgba(0,0,0,0.78)';
			ctx.fillRect(0, 0, EXPORT_W, b);
			ctx.fillRect(0, EXPORT_H - b, EXPORT_W, b);
			ctx.strokeStyle = 'rgba(255,255,255,0.55)';
			ctx.lineWidth = 1;
			for (const f of [1 / 3, 2 / 3]) {
				ctx.beginPath();
				ctx.moveTo(EXPORT_W * f, b);
				ctx.lineTo(EXPORT_W * f, EXPORT_H - b);
				ctx.moveTo(0, b + (EXPORT_H - 2 * b) * f);
				ctx.lineTo(EXPORT_W, b + (EXPORT_H - 2 * b) * f);
				ctx.stroke();
			}
			ctx.fillStyle = '#fff';
			ctx.font = '22px sans-serif';
			ctx.fillText(`${at.toFixed(1)} s · ${(cur?.recipe?.name_vi ?? cur?.name ?? '').slice(0, 60)}`, 14, EXPORT_H - 14);
		}
		s.loop.invalidate();
		return cv.toDataURL('image/jpeg', 0.86);
	}

	// điều khiển cho Claude (MCP/CDP) chạy kiểm thu trên bản debug
	function registerHandle() {
		flycamBridge.studio = {
			scope,
			state: () => $state.snapshot({
				scope,
				sel,
				t,
				duration,
				busy,
				error,
				progress,
				exportMsg,
				lastAi,
				saved: saved.map((x) => x.id),
				options: options.map((o) => ({
					id: o.id,
					name: o.name,
					error: o.error,
					recipe: o.recipe?.id,
					title: o.order?.title,
					report: o.report,
					violations: (o.violations ?? []).map((v) => v.msg),
					pins: o.order?.pins ?? [],
					waypoints: (o.waypoints ?? []).map((w) => ({ pos: w.pos, u: w.u, pin: w.pin }))
				}))
			}),
			setAi: (p: AiPrefs) => (prefs = { ...p }),
			plan: async (txt: string, secs: number) => {
				text = txt;
				seconds = secs;
				await plan();
			},
			newPlan,
			select,
			seek: (x: number) => (t = x),
			loadIds,
			dragPin: async (k: number, pos: number[]) => setPin(k, pos),
			unpin,
			setSeconds: async (x: number) => {
				seconds = x;
				await applySeconds();
			},
			save: async (name: string) => {
				saveName = name;
				await save();
			},
			setClip: (c: string | null) => (clipName = c),
			setFilmforge: (id: string) => (ffProject = id),
			exportDraft,
			snapshot,
			/** Camera Three.js đúng khung tệp xuất (16:9) tại giây t — để đối chiếu với camera Blender cùng khung. */
			cameraAt: (at: number) => {
				const st = stage;
				if (!st || !frames.length) return null;
				const cam = st.camera.clone();
				applyPose(cam, frames, fps, at, EXPORT_ASPECT);
				cam.updateMatrixWorld(true);
				return { fov_v: cam.fov, aspect: cam.aspect, matrixWorld: cam.matrixWorld.elements.slice(), frame: Math.round(at * fps) + 1 };
			}
		};
	}

	onDestroy(() => {
		playing = false;
		if (flycamBridge.studio?.scope === scope) flycamBridge.studio = null;
	});

	$effect(() => {
		const r = flycamBridge.request;
		if (r && r.scope === scope && r.ids.length) untrack(() => loadIds(r.ids));
	});
</script>

<div class="fc-root" data-testid="flycam-studio">
	<header class="fc-bar">
		<strong>🎬 Flycam · {title}</strong>
		<span class="fc-muted">{scope}</span>
		<span class="fc-spacer"></span>
		<label class="fc-muted">Khung <select bind:value={cine}><option value="2.39">cine 2,39:1</option><option value="16:9">16:9</option></select></label>
		<label class="fc-muted"><input type="checkbox" bind:checked={thirds} /> lưới 1/3</label>
		{#if sceneBook?.clips.length}
			<label class="fc-muted"
				>Clip <select bind:value={clipName}
					><option value={null}>(tắt)</option>{#each sceneBook.clips as c (c.name)}<option value={c.name}>{c.name} · {c.duration_s}s</option>{/each}</select
				></label
			>
		{/if}
		<button type="button" onclick={onClose}>✕ Đóng Flycam</button>
	</header>
	{#if error}<p class="fc-error">{error}</p>{/if}
	<div class="fc-body">
		<div class="fc-main">
			<div class="fc-view" bind:this={host}>
				<div class="fc-overlay" style="left:{rect.x}px;top:{rect.y}px;width:{rect.w}px;height:{rect.h}px">
					{#if bar > 0}
						<div class="fc-cine" style="top:0;height:{bar}px"></div>
						<div class="fc-cine" style="bottom:0;height:{bar}px"></div>
					{/if}
					{#if thirds}
						<div class="fc-third" style="left:33.333%;top:{bar}px;bottom:{bar}px;width:1px"></div>
						<div class="fc-third" style="left:66.666%;top:{bar}px;bottom:{bar}px;width:1px"></div>
						<div class="fc-third" style="top:calc({bar}px + (100% - {2 * bar}px) / 3);left:0;right:0;height:1px"></div>
						<div class="fc-third" style="top:calc({bar}px + (100% - {2 * bar}px) * 2 / 3);left:0;right:0;height:1px"></div>
					{/if}
					{#if exporting}<div class="fc-busy">{exportMsg}</div>{/if}
				</div>
				<canvas
					class="fc-map {mapBig ? 'big' : ''}"
					width="480"
					height="480"
					bind:this={mapCv}
					onpointerdown={mapDown}
					onpointermove={mapMove}
					onpointerup={mapUp}
					ondblclick={() => (mapBig = !mapBig)}
					title="Bản đồ nhỏ: kéo chấm xanh = đặt điểm ghim · nháy đúp = phóng to"
				></canvas>
			</div>
			<div class="fc-timeline">
				<button type="button" onclick={togglePlay} disabled={!frames.length}>{playing ? '⏸' : '▶ Bay'}</button>
				<div class="fc-track">
					<input type="range" min="0" max={duration} step="0.02" bind:value={t} disabled={!frames.length} aria-label="Tua cú máy" />
					{#each marks as m, i (i)}
						<span class="fc-mark {m.hard ? 'hard' : 'soft'}" style="left:{m.left}%;width:{m.width}%" title={m.msg}></span>
					{/each}
					{#each wpTimes as wt, i (i)}
						{#if !Number.isNaN(wt) && duration > 0}<span class="fc-wp" style="left:{(wt / duration) * 100}%"></span>{/if}
					{/each}
				</div>
				<span class="fc-muted">{t.toFixed(1)} / {duration.toFixed(1)} s</span>
			</div>
			{#if cur?.report}
				<p class="fc-stats">
					{cur.recipe?.name_vi ?? cur.name ?? 'Đường bay'} · {cur.report.frames} khung · chủ thể trong khung {cur.report.subject_in_frame_pct ?? '—'}% ·
					che {cur.report.occluded_frames} · xuyên {cur.report.penetrating_frames} · lia tối đa {cur.report.max_screen_speed_degps}°/s ·
					giữ đầu/cuối {cur.report.hold_start_s}/{cur.report.hold_end_s} s · tiêu cự {(cur.report.lens_mm_range as number[] | undefined)?.join('–')} mm ·
					<b class={Number(cur.report.hard_violations) ? 'bad' : 'good'}>{cur.report.hard_violations} lỗi cứng</b> · {cur.report.soft_violations} lỗi mềm
				</p>
				{#if cur.violations?.length}
					<ul class="fc-vio">
						{#each cur.violations as v, i (i)}<li class={v.hard ? 'bad' : ''}>{v.hard ? '⛔' : '⚠️'} {v.msg}</li>{/each}
					</ul>
				{/if}
			{/if}
		</div>
		<aside class="fc-side">
			<h4>🎬 Tả cảnh bay</h4>
			<textarea
				rows="3"
				bind:value={text}
				placeholder={cur?.order ? 'Gõ để sửa phương án đang chọn, vd "cao lên chút đoạn giữa"…' : 'Vd: Bay thấp từ cổng thành lướt qua mặt hồ rồi ngước lên đỉnh tháp'}
			></textarea>
			<div class="fc-row">
				<label>Số giây <input type="number" min="2" max="120" step="0.5" bind:value={seconds} /></label>
				{#if cur}<button type="button" onclick={applySeconds} disabled={busy} title="Giải lại đúng số giây, không hỏi AI">⏱ Áp</button>{/if}
			</div>
			<div class="fc-row">
				<select
					bind:value={prefs.cli}
					onchange={() => (prefs.model = prefs.cli === 'claude' ? 'sonnet' : '')}
					aria-label="Chọn AI"
				>
					<option value="claude">Claude</option>
					<option value="agy">Antigravity</option>
					<option value="codex" disabled={!aiStatus?.status.codex.installed}>Codex{aiStatus?.status.codex.installed ? '' : ' (chưa cài)'}</option>
				</select>
				<select bind:value={prefs.model} aria-label="Model">
					{#if prefs.cli === 'claude'}
						{#each claudeModels as m (m.value)}<option value={m.value}>{m.label}</option>{/each}
					{:else}
						<option value="">(mặc định)</option>
						{#each agyModels as m (m.value)}<option value={m.value}>{m.label}</option>{/each}
					{/if}
				</select>
				<select bind:value={prefs.effort} aria-label="Mức suy nghĩ">
					<option value="low">nhẹ</option>
					<option value="medium">vừa</option>
					<option value="high">sâu</option>
					<option value="xhigh">rất sâu</option>
				</select>
			</div>
			<div class="fc-row">
				<button type="button" class="primary" onclick={plan} disabled={busy || !text.trim()}>{cur?.order ? '✏️ Sửa phương án' : '✨ Trình 3 phương án'}</button>
				{#if busy}<button type="button" onclick={() => api.flycamAiCancel()}>Huỷ</button>{/if}
				{#if options.length}<button type="button" onclick={newPlan} disabled={busy}>Phương án mới</button>{/if}
			</div>
			{#if busy || progress}<p class="fc-muted">{busy ? '⏳ ' : ''}{progress}</p>{/if}
			{#if lastAi}<p class="fc-muted">AI: {lastAi.provider_used} · {lastAi.seconds_total}s{lastAi.asked_again ? ' · đã hỏi lại 1 lần' : ''}</p>{/if}

			{#if options.length}
				<h4>Phương án</h4>
				{#each options as o, k (k)}
					<button type="button" class="fc-card {k === sel ? 'on' : ''}" onclick={() => select(k)} disabled={Boolean(o.error)}>
						<b>PA{k + 1} · {o.order?.title ?? o.recipe?.name_vi ?? o.name ?? 'Đường bay'}</b>
						{#if o.error}<span class="bad">{o.error}</span>
						{:else}
							<span>{o.recipe?.name_vi ?? ''} · {o.duration_sec}s</span>
							{#if o.order?.intent}<span class="fc-muted">{o.order.intent}</span>{/if}
							<span class={Number(o.report?.hard_violations) ? 'bad' : 'good'}>{o.report?.hard_violations} cứng · {o.report?.soft_violations} mềm</span>
						{/if}
					</button>
				{/each}
			{/if}

			{#if cur}
				<h4>Chốt & xuất</h4>
				<input type="text" bind:value={saveName} placeholder="Tên đường bay" />
				<div class="fc-row">
					<button type="button" onclick={save} disabled={busy}>💾 Chốt</button>
					{#if pins.length}<button type="button" onclick={unpin} disabled={busy}>Bỏ ghim ({pins.length})</button>{/if}
				</div>
				<select bind:value={ffProject} aria-label="Dự án FilmForge">
					<option value="">(chỉ lưu trong Akunarch)</option>
					{#each ffProjects as p (p.id)}<option value={p.id}>FilmForge · {p.name}</option>{/each}
				</select>
				<button type="button" onclick={exportDraft} disabled={exporting || busy}>🎞 Xuất nháp 1280×720</button>
				{#if exportMsg && !exporting}<p class="fc-muted">{exportMsg}</p>{/if}
			{/if}

			<h4>Đường bay đã lưu</h4>
			{#each saved as it (it.id)}
				<div class="fc-saved">
					<button type="button" onclick={() => loadIds([it.id])}>{it.name} · {it.duration_sec ?? '?'}s{it.recipe_name ? ` · ${it.recipe_name}` : ''}</button>
					<button type="button" class="x" onclick={() => remove(it.id)} title="Xoá">✕</button>
				</div>
			{:else}
				<p class="fc-muted">Chưa có.</p>
			{/each}
		</aside>
	</div>
</div>

<style>
	.fc-root {
		display: flex;
		flex-direction: column;
		height: 100%;
		min-height: 560px;
		background: #0b1320;
		color: #e8eef5;
		border-radius: 10px;
		overflow: hidden;
		width: 100%;
	}
	.fc-bar {
		display: flex;
		align-items: center;
		gap: 10px;
		padding: 8px 12px;
		border-bottom: 1px solid #22324a;
		flex-wrap: wrap;
	}
	.fc-spacer {
		flex: 1;
	}
	.fc-muted {
		color: #9fb3c8;
		font-size: 12px;
	}
	.fc-error {
		color: #ff9b8a;
		margin: 6px 12px;
		white-space: pre-wrap;
	}
	.fc-body {
		flex: 1;
		display: flex;
		min-height: 0;
	}
	.fc-main {
		flex: 1;
		display: flex;
		flex-direction: column;
		min-width: 0;
	}
	.fc-view {
		flex: 1;
		position: relative;
		min-height: 360px;
		background: #000;
		overflow: hidden;
	}
	.fc-overlay {
		position: absolute;
		pointer-events: none;
		z-index: 2;
	}
	.fc-cine {
		position: absolute;
		left: 0;
		right: 0;
		background: rgba(0, 0, 0, 0.82);
	}
	.fc-third {
		position: absolute;
		background: rgba(255, 255, 255, 0.4);
	}
	.fc-busy {
		position: absolute;
		inset: 40% 20% auto 20%;
		text-align: center;
		background: rgba(0, 0, 0, 0.7);
		padding: 10px;
		border-radius: 8px;
	}
	.fc-map {
		position: absolute;
		right: 8px;
		bottom: 8px;
		width: min(200px, 24%);
		aspect-ratio: 1;
		z-index: 3;
		border: 1px solid #ffffff55;
		border-radius: 6px;
		background: #1f5b7a;
		cursor: crosshair;
		touch-action: none;
	}
	.fc-map.big {
		width: min(440px, 60%);
	}
	.fc-timeline {
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 6px 10px;
		border-top: 1px solid #22324a;
	}
	.fc-track {
		position: relative;
		flex: 1;
	}
	.fc-track input {
		width: 100%;
	}
	.fc-mark {
		position: absolute;
		top: -3px;
		height: 5px;
		pointer-events: auto;
	}
	.fc-mark.hard {
		background: #ff4d4f;
	}
	.fc-mark.soft {
		background: #f5b942;
	}
	.fc-wp {
		position: absolute;
		bottom: -3px;
		width: 2px;
		height: 6px;
		background: #4cc9f0;
	}
	.fc-stats {
		margin: 4px 10px;
		font-size: 12px;
		color: #c7d6e6;
	}
	.fc-vio {
		margin: 0 10px 6px;
		padding-left: 16px;
		font-size: 12px;
		max-height: 90px;
		overflow-y: auto;
	}
	.bad {
		color: #ff8a7a;
	}
	.good {
		color: #8fe39a;
	}
	.fc-side {
		width: 300px;
		overflow-y: auto;
		padding: 8px 10px;
		border-left: 1px solid #22324a;
		display: flex;
		flex-direction: column;
		gap: 6px;
	}
	.fc-side h4 {
		margin: 8px 0 2px;
		font-size: 13px;
	}
	.fc-side textarea,
	.fc-side input[type='text'],
	.fc-side select {
		width: 100%;
	}
	.fc-row {
		display: flex;
		gap: 6px;
		align-items: center;
		flex-wrap: wrap;
	}
	.fc-row select {
		flex: 1;
		min-width: 0;
	}
	.fc-row input[type='number'] {
		width: 70px;
	}
	.fc-card {
		display: flex;
		flex-direction: column;
		gap: 2px;
		text-align: left;
		font-size: 12px;
		padding: 6px 8px;
		border: 1px solid #22324a;
		border-radius: 6px;
		background: #111c2e;
		color: inherit;
	}
	.fc-card.on {
		border-color: #ffd166;
		background: #1b2840;
	}
	.fc-saved {
		display: flex;
		gap: 4px;
	}
	.fc-saved button:first-child {
		flex: 1;
		text-align: left;
		font-size: 12px;
	}
	.primary {
		background: #2f6fed;
		color: #fff;
	}
</style>
