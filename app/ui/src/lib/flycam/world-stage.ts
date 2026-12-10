/**
 * Sân khấu toàn đại lục dùng chung cho khung 🌍 Toàn đại lục (WorldTourViewer) và Flycam: địa hình 76 ô một lần,
 * nhà nạp khi < 700 m / nhả khi > 1000 m (R40). Flycam xuất nháp gọi `streamHouses(...)` rồi CHỜ promise để
 * nhà quanh khung đang vẽ nạp xong mới vẽ.
 */
import type * as THREE from 'three';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mediaUrl } from '$lib/ipc';
import { disposeObject3DDeep } from '$lib/webgl/dispose';
import { placementWorldY, streamDecision, terrainColor } from '$lib/world-tour';
import type { WorldAtlas } from '$lib/types';

export const LOAD_R = 700;
export const UNLOAD_R = 1000;

export interface HouseSlot {
	key: string;
	path: string;
	pos: THREE.Vector3;
	rotY: number;
	scale: number;
	obj: THREE.Object3D | null;
	loading: Promise<void> | null;
	marker: THREE.Line;
}

export function buildTerrain(T: typeof THREE, a: WorldAtlas): THREE.Group {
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

export function makeHouses(T: typeof THREE, a: WorldAtlas, scene: THREE.Scene): HouseSlot[] {
	// Nhà chưa nạp (ở xa): cột sáng 60 m bằng đường kẻ — luật v2.0 cấm khối đồ chơi giữ chỗ
	const markerGeo = new T.BufferGeometry().setFromPoints([new T.Vector3(0, 0, 0), new T.Vector3(0, 60, 0)]);
	const markerMat = new T.LineBasicMaterial({ color: '#f5b942' });
	const slots: HouseSlot[] = [];
	for (const c of a.chunks) {
		for (const pl of c.placements) {
			if (!pl.glb_path) continue;
			const pos = new T.Vector3(c.chunk_x * 256 + pl.x, placementWorldY(c.heightmap_values, c.grid_resolution, pl), c.chunk_z * 256 + pl.z);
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
				loading: null,
				marker
			});
		}
	}
	return slots;
}

/**
 * Nạp/nhả nhà theo vị trí máy. Trả promise xong khi mọi nhà đang nạp trong tầm đã nạp xong (hoặc lỗi — .glb
 * thiếu thì giữ cột đánh dấu), để xuất nháp chờ đủ nhà mới vẽ khung.
 */
export function streamHouses(
	slots: HouseSlot[],
	scene: THREE.Scene,
	loader: GLTFLoader,
	cam: THREE.Vector3,
	onChange: () => void,
	isDisposed: () => boolean
): Promise<void> {
	const waits: Promise<void>[] = [];
	for (const h of slots) {
		const d = cam.distanceTo(h.pos);
		const act = streamDecision(d, Boolean(h.obj) || Boolean(h.loading), LOAD_R, UNLOAD_R);
		if (act === 'load') {
			h.loading = new Promise<void>((resolve) => {
				loader.load(
					mediaUrl(h.path),
					(gltf) => {
						h.loading = null;
						if (isDisposed()) {
							disposeObject3DDeep(gltf.scene);
							resolve();
							return;
						}
						h.obj = gltf.scene;
						h.obj.position.copy(h.pos);
						h.obj.rotation.y = h.rotY;
						h.obj.scale.setScalar(h.scale);
						scene.add(h.obj);
						h.marker.visible = false;
						onChange();
						resolve();
					},
					undefined,
					() => {
						h.loading = null; // .glb thiếu: giữ cột đánh dấu
						resolve();
					}
				);
			});
		} else if (act === 'unload' && h.obj) {
			scene.remove(h.obj);
			disposeObject3DDeep(h.obj);
			h.obj = null;
			h.marker.visible = true;
			onChange();
		}
		if (h.loading && d <= LOAD_R) waits.push(h.loading);
	}
	return Promise.all(waits).then(() => undefined);
}

/** Ảnh nền bản đồ nhỏ thế giới: tô màu cao độ 76 ô lên canvas `size×size` (phủ ±HALF quanh tâm). */
export function paintWorldMinimap(a: WorldAtlas, size: number): HTMLCanvasElement {
	const cv = document.createElement('canvas');
	cv.width = size;
	cv.height = size;
	const ctx = cv.getContext('2d');
	if (!ctx) return cv;
	ctx.fillStyle = '#1f5b7a';
	ctx.fillRect(0, 0, size, size);
	const [lo, hi] = a.chunk_range;
	const min = lo * 256 - 128;
	const span = (hi - lo + 1) * 256;
	const img = ctx.getImageData(0, 0, size, size);
	for (const c of a.chunks) {
		const r = c.grid_resolution;
		if (c.heightmap_values.length !== r * r) continue;
		for (let gz = 0; gz < r; gz++) {
			for (let gx = 0; gx < r; gx++) {
				const h = c.heightmap_values[gz * r + gx];
				if (h <= 0.05) continue;
				const x = c.chunk_x * 256 - 128 + (gx / (r - 1)) * 256;
				const z = c.chunk_z * 256 - 128 + (gz / (r - 1)) * 256;
				const px = Math.floor(((x - min) / span) * size);
				const py = Math.floor(((z - min) / span) * size);
				if (px < 0 || py < 0 || px >= size || py >= size) continue;
				const [cr, cg, cb] = terrainColor(h, 0);
				const o = (py * size + px) * 4;
				img.data[o] = cr * 255;
				img.data[o + 1] = cg * 255;
				img.data[o + 2] = cb * 255;
				img.data[o + 3] = 255;
			}
		}
	}
	ctx.putImageData(img, 0, 0);
	return cv;
}

export function worldMapBounds(a: WorldAtlas): { min: [number, number]; max: [number, number] } {
	const [lo, hi] = a.chunk_range;
	return { min: [lo * 256 - 128, lo * 256 - 128], max: [hi * 256 + 128, hi * 256 + 128] };
}
