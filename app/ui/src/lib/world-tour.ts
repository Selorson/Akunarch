/**
 * Khung xem toàn đại lục Akunalia (Xưởng Thế Giới Mở): logic thuần, không đụng three.js — test được bằng node.
 * Toạ độ Three.js thế giới: ô (cx, cz) có tâm ở (cx·256, cz·256); lưới ô hàng 0 = local z −128 (phía bắc).
 */

export interface TourLike {
	fps: number;
	frames: number[][];
}

export interface PlacementLike {
	x: number;
	y: number;
	z: number;
}

/** Y hệt `sampleGridHeight` của OpenWorldChunkWorkbench (kể cả làm tròn 2 số lẻ). */
export function sampleChunkHeight(values: number[] | undefined, res: number, lx: number, lz: number): number {
	if (!values || values.length !== res * res) return 0;
	const u = Math.max(0, Math.min(1, (lx + 128) / 256));
	const v = Math.max(0, Math.min(1, (lz + 128) / 256));
	const gx = u * (res - 1);
	const gz = v * (res - 1);
	const x0 = Math.floor(gx);
	const z0 = Math.floor(gz);
	const x1 = Math.min(res - 1, x0 + 1);
	const z1 = Math.min(res - 1, z0 + 1);
	const fx = gx - x0;
	const fz = gz - z0;
	const h00 = values[z0 * res + x0] ?? 0;
	const h10 = values[z0 * res + x1] ?? 0;
	const h01 = values[z1 * res + x0] ?? 0;
	const h11 = values[z1 * res + x1] ?? 0;
	const hx0 = h00 + (h10 - h00) * fx;
	const hx1 = h01 + (h11 - h01) * fx;
	return Math.round((hx0 + (hx1 - hx0) * fz) * 100) / 100;
}

/** Cao độ tuyệt đối của vật thể đặt trong ô — cùng quy tắc `groundY + relY` của sân khấu ô. */
export function placementWorldY(values: number[] | undefined, res: number, pl: PlacementLike): number {
	const ground = sampleChunkHeight(values, res, pl.x, pl.z);
	const raw = Number.isFinite(pl.y) ? pl.y : -0.12;
	const rel =
		Math.abs(raw) < 0.01 ? -0.12 : Math.abs(raw) > 4.0 && Math.abs(raw - ground) < 2.5 ? raw - ground : raw;
	return ground + rel;
}

function lerp(a: number, b: number, t: number): number {
	return a + (b - a) * t;
}

export function tourDuration(tour: TourLike): number {
	return tour.frames.length > 1 ? (tour.frames.length - 1) / Math.max(1e-6, tour.fps) : 0;
}

/** Vị trí + điểm nhìn camera tại giây `t` (kẹp trong [0, thời lượng]), nội suy tuyến tính giữa 2 khung. */
export function tourPose(tour: TourLike, t: number): { pos: [number, number, number]; look: [number, number, number] } {
	const n = tour.frames.length;
	if (n === 0) return { pos: [0, 120, 0], look: [0, 0, 0] };
	const f = Math.max(0, Math.min(n - 1, t * tour.fps));
	const i = Math.min(n - 2, Math.floor(f));
	if (n === 1 || i < 0) {
		const a = tour.frames[0];
		return { pos: [a[0], a[1], a[2]], look: [a[3], a[4], a[5]] };
	}
	const k = f - i;
	const a = tour.frames[i];
	const b = tour.frames[i + 1];
	return {
		pos: [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)],
		look: [lerp(a[3], b[3], k), lerp(a[4], b[4], k), lerp(a[5], b[5], k)]
	};
}

/** Màu đỉnh địa hình theo cao độ + độ dốc (0 = phẳng, 1 = vách đứng): cát ven biển, cỏ, đá dốc, tuyết cao. */
export function terrainColor(h: number, slope: number): [number, number, number] {
	if (h < 0.6) return [0.76, 0.7, 0.52];
	const sand: [number, number, number] = [0.78, 0.72, 0.53];
	const grass: [number, number, number] = [0.27, 0.45, 0.2];
	const highGrass: [number, number, number] = [0.36, 0.45, 0.28];
	const rock: [number, number, number] = [0.45, 0.43, 0.4];
	const snow: [number, number, number] = [0.93, 0.95, 0.98];
	let c = h < 3 ? sand : h < 120 ? grass : highGrass;
	if (h >= 3 && h < 6) {
		const t = (h - 3) / 3;
		c = [lerp(sand[0], grass[0], t), lerp(sand[1], grass[1], t), lerp(sand[2], grass[2], t)];
	}
	const rockT = Math.max(0, Math.min(1, (slope - 0.45) / 0.3));
	c = [lerp(c[0], rock[0], rockT), lerp(c[1], rock[1], rockT), lerp(c[2], rock[2], rockT)];
	const snowT = Math.max(0, Math.min(1, (h - 175) / 45)) * (1 - 0.6 * rockT);
	return [lerp(c[0], snow[0], snowT), lerp(c[1], snow[1], snowT), lerp(c[2], snow[2], snowT)];
}

/**
 * Nạp/nhả mô hình nhà theo khoảng cách camera (LOD bản chơi): gần hơn `loadR` thì nạp,
 * xa hơn `unloadR` thì nhả; khoảng giữa giữ nguyên để không nạp/nhả qua lại khi bay dọc mép.
 */
export function streamDecision(distance: number, loaded: boolean, loadR: number, unloadR: number): 'load' | 'unload' | 'keep' {
	if (!loaded && distance <= loadR) return 'load';
	if (loaded && distance > unloadR) return 'unload';
	return 'keep';
}
