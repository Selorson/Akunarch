/**
 * Xuất nháp Flycam (thiết kế 5.9): vẽ TỪNG KHUNG (không quay màn hình) ở 1280×720, lượt màu = đúng như khung xem
 * (tone mapping + sRGB của renderer), lượt độ sâu = vật liệu log gần sáng xa tối cùng công thức render_world_draft.py.
 * Điểm ảnh RGBA thô gửi sang Rust dạng nhị phân, Rust đẩy thẳng vào ống ffmpeg.
 */
import type * as THREE from 'three';
import { api } from '$lib/ipc';
import { EXPORT_H, EXPORT_W, flyPose, lensToVFov, type FlyFrame } from './flycam-math';

export function depthMaterial(T: typeof THREE, near: number, far: number): THREE.ShaderMaterial {
	return new T.ShaderMaterial({
		uniforms: { uNear: { value: near }, uFar: { value: far } },
		vertexShader: `
#include <common>
#include <skinning_pars_vertex>
#include <morphtarget_pars_vertex>
varying float vDist;
void main() {
	#include <skinbase_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <project_vertex>
	vDist = length(mvPosition.xyz);
}`,
		fragmentShader: `
uniform float uNear;
uniform float uFar;
varying float vDist;
void main() {
	float v = 1.0 - (log(1.0 + vDist) - log(1.0 + uNear)) / (log(1.0 + uFar) - log(1.0 + uNear));
	v = clamp(v, 0.0, 1.0);
	gl_FragColor = vec4(v, v, v, 1.0);
}`,
		toneMapped: false,
		side: T.DoubleSide
	});
}

export function applyPose(cam: THREE.PerspectiveCamera, frames: FlyFrame[], fps: number, t: number, aspect: number): void {
	const p = flyPose(frames, fps, t);
	cam.position.set(p.pos[0], p.pos[1], p.pos[2]);
	cam.up.set(0, 1, 0);
	cam.lookAt(p.look[0], p.look[1], p.look[2]);
	cam.rotateZ((p.rollDeg * Math.PI) / 180);
	cam.aspect = aspect;
	cam.fov = lensToVFov(p.lensMm, aspect);
	cam.updateProjectionMatrix();
}

export interface ExportJob {
	T: typeof THREE;
	renderer: THREE.WebGLRenderer;
	scene: THREE.Scene;
	camera: THREE.PerspectiveCamera;
	frames: FlyFrame[];
	fps: number;
	near: number;
	far: number;
	session: string;
	beforeFrame: (i: number, t: number) => Promise<void>;
	onProgress: (done: number, total: number) => void;
	aborted: () => boolean;
}

/** Vẽ đủ mọi khung (nhà quanh khung nạp xong mới vẽ), đẩy 2 luồng beauty + depth. Trả số giây đã chạy. */
export async function renderExport(job: ExportJob): Promise<number> {
	const { T, renderer, scene, camera, frames, fps } = job;
	const t0 = performance.now();
	const gl = renderer.getContext();
	const prevSize = renderer.getSize(new T.Vector2());
	const prevRatio = renderer.getPixelRatio();
	const prevBg = scene.background;
	const prevFog = scene.fog;
	const dm = depthMaterial(T, job.near, job.far);
	const black = new T.Color('#000000');
	const buf = new Uint8Array(EXPORT_W * EXPORT_H * 4);
	renderer.setPixelRatio(1);
	renderer.setSize(EXPORT_W, EXPORT_H, false);
	try {
		for (let i = 0; i < frames.length; i++) {
			if (job.aborted()) throw new Error('Đã huỷ xuất nháp.');
			const t = i / fps;
			applyPose(camera, frames, fps, t, EXPORT_W / EXPORT_H);
			await job.beforeFrame(i, t);
			applyPose(camera, frames, fps, t, EXPORT_W / EXPORT_H);
			renderer.setRenderTarget(null);
			renderer.render(scene, camera);
			gl.readPixels(0, 0, EXPORT_W, EXPORT_H, gl.RGBA, gl.UNSIGNED_BYTE, buf);
			await api.flycamExportPush(job.session, 'beauty', buf);
			scene.overrideMaterial = dm;
			scene.background = black;
			scene.fog = null;
			renderer.render(scene, camera);
			gl.readPixels(0, 0, EXPORT_W, EXPORT_H, gl.RGBA, gl.UNSIGNED_BYTE, buf);
			scene.overrideMaterial = null;
			scene.background = prevBg;
			scene.fog = prevFog;
			await api.flycamExportPush(job.session, 'depth', buf);
			job.onProgress(i + 1, frames.length);
		}
	} finally {
		scene.overrideMaterial = null;
		scene.background = prevBg;
		scene.fog = prevFog;
		dm.dispose();
		renderer.setPixelRatio(prevRatio);
		renderer.setSize(prevSize.x, prevSize.y, false);
	}
	return (performance.now() - t0) / 1000;
}
