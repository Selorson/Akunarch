/**
 * Sân khấu dự án lẻ cho Flycam: nạp .glb ĐÚNG gốc toạ độ của tệp (không dời/tâm lại) để đường bay của bộ giải
 * (glTF -> Blender (x, −z, y)) trùng khung app 1:1. Sa bàn cơ khí: clip `idle`/`assemble` chạy theo thanh tua.
 */
import type * as THREE from 'three';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mediaUrl } from '$lib/ipc';

export interface ProjectModel {
	root: THREE.Object3D;
	clips: THREE.AnimationClip[];
	mixer: THREE.AnimationMixer | null;
	/** Đặt clip đang chạy theo giây của cú máy (`idle` lặp, clip khác kẹp ở cuối); `null` = tắt clip. */
	setClipTime: (name: string | null, t: number) => void;
}

export async function loadProjectModel(T: typeof THREE, loader: GLTFLoader, glbPath: string): Promise<ProjectModel> {
	const gltf = await loader.loadAsync(mediaUrl(glbPath));
	const root = gltf.scene;
	const clips = gltf.animations ?? [];
	const mixer = clips.length ? new T.AnimationMixer(root) : null;
	const actions = new Map<string, THREE.AnimationAction>();
	for (const c of clips) {
		const a = mixer!.clipAction(c);
		a.setLoop(/idle/i.test(c.name) ? T.LoopRepeat : T.LoopOnce, Infinity);
		a.clampWhenFinished = true;
		actions.set(c.name, a);
	}
	let current: string | null = null;
	return {
		root,
		clips,
		mixer,
		setClipTime(name, t) {
			if (!mixer) return;
			if (name !== current) {
				mixer.stopAllAction();
				current = name;
				if (name && actions.has(name)) actions.get(name)!.play();
			}
			if (!name || !actions.has(name)) return;
			const clip = actions.get(name)!.getClip();
			const local = /idle/i.test(name) ? t % Math.max(clip.duration, 1e-3) : Math.min(t, clip.duration);
			mixer.setTime(local);
		}
	};
}

/**
 * Ảnh nhìn từ trên (trực giao) của mô hình cho bản đồ nhỏ — vẽ bằng camera trực giao ngay trong khung, không render
 * Blender. Trả canvas + khung mặt bằng (x, z Three) mà ảnh phủ.
 */
export function topDownImage(
	T: typeof THREE,
	renderer: THREE.WebGLRenderer,
	scene: THREE.Scene,
	box: THREE.Box3,
	size = 384
): { canvas: HTMLCanvasElement; min: [number, number]; max: [number, number] } {
	const c = box.getCenter(new T.Vector3());
	const s = box.getSize(new T.Vector3());
	const half = Math.max(s.x, s.z) * 0.6 + 1e-3;
	const cam = new T.OrthographicCamera(-half, half, half, -half, 0.01, s.y * 4 + 100);
	cam.position.set(c.x, box.max.y + s.y + 10, c.z);
	cam.up.set(0, 0, -1);
	cam.lookAt(c.x, c.y, c.z);
	const rt = new T.WebGLRenderTarget(size, size);
	const prev = renderer.getRenderTarget();
	renderer.setRenderTarget(rt);
	renderer.render(scene, cam);
	const px = new Uint8Array(size * size * 4);
	renderer.readRenderTargetPixels(rt, 0, 0, size, size, px);
	renderer.setRenderTarget(prev);
	rt.dispose();
	const canvas = document.createElement('canvas');
	canvas.width = size;
	canvas.height = size;
	const ctx = canvas.getContext('2d');
	if (ctx) {
		const img = ctx.createImageData(size, size);
		for (let y = 0; y < size; y++) img.data.set(px.subarray((size - 1 - y) * size * 4, (size - y) * size * 4), y * size * 4);
		ctx.putImageData(img, 0, 0);
	}
	return { canvas, min: [c.x - half, c.z - half], max: [c.x + half, c.z + half] };
}
