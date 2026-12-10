/**
 * Flycam (Đợt 4): phần tính thuần, không đụng three.js — test được bằng node.
 * Chuẩn ống kính chung (ledger F1): tiêu cự mm full-frame, cảm biến 36 mm NGANG như Blender; tệp cũ chỉ có
 * `fov_deg` thì đó là góc NGANG. Three.js PerspectiveCamera nhận góc DỌC → luôn đổi qua `lensToVFov`.
 */

export const SENSOR_W = 36;
export const EXPORT_W = 1280;
export const EXPORT_H = 720;
export const EXPORT_ASPECT = EXPORT_W / EXPORT_H;
export const CINE_RATIO = 2.39;

export interface FlyFrame {
	pos: number[];
	look: number[];
	fov_deg?: number;
	lens_mm?: number;
	roll_deg?: number;
}

export function hfovToMm(hfovDeg: number): number {
	return SENSOR_W / 2 / Math.tan((hfovDeg * Math.PI) / 360);
}

export function mmToHfov(mm: number): number {
	return (2 * Math.atan(SENSOR_W / 2 / mm) * 180) / Math.PI;
}

/** Góc DỌC (độ) cho Three.js từ tiêu cự mm (cảm biến 36 mm ngang) ở tỷ lệ khung `aspect` = rộng/cao. */
export function lensToVFov(mm: number, aspect: number): number {
	return (2 * Math.atan(SENSOR_W / 2 / mm / aspect) * 180) / Math.PI;
}

/** Tiêu cự của 1 khung: `lens_mm` nếu có, không thì `fov_deg` (góc ngang, tệp cũ), không nữa thì 50° ngang. */
export function frameLensMm(f: { lens_mm?: number; fov_deg?: number } | undefined, fallbackHfov = 50): number {
	if (f?.lens_mm && f.lens_mm > 0) return f.lens_mm;
	return hfovToMm(f?.fov_deg && f.fov_deg > 0 ? f.fov_deg : fallbackHfov);
}

export function flyDuration(frames: FlyFrame[], fps: number): number {
	return frames.length > 1 ? (frames.length - 1) / Math.max(1e-6, fps) : 0;
}

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** Tư thế máy tại giây `t` (kẹp 2 đầu): vị trí, điểm nhìn, tiêu cự, roll — nội suy tuyến tính giữa 2 khung. */
export function flyPose(
	frames: FlyFrame[],
	fps: number,
	t: number
): { pos: [number, number, number]; look: [number, number, number]; lensMm: number; rollDeg: number; frame: number } {
	const n = frames.length;
	if (n === 0) return { pos: [0, 120, 0], look: [0, 0, 0], lensMm: 35, rollDeg: 0, frame: 0 };
	const f = Math.max(0, Math.min(n - 1, t * fps));
	const i = Math.min(Math.max(0, n - 2), Math.floor(f));
	const a = frames[i];
	const b = frames[Math.min(n - 1, i + 1)];
	const k = n === 1 ? 0 : f - i;
	return {
		pos: [lerp(a.pos[0], b.pos[0], k), lerp(a.pos[1], b.pos[1], k), lerp(a.pos[2], b.pos[2], k)],
		look: [lerp(a.look[0], b.look[0], k), lerp(a.look[1], b.look[1], k), lerp(a.look[2], b.look[2], k)],
		lensMm: lerp(frameLensMm(a), frameLensMm(b), k),
		rollDeg: lerp(a.roll_deg ?? 0, b.roll_deg ?? 0, k),
		frame: Math.round(f)
	};
}

/** Khung Blender (X đông, Y bắc, Z lên) → Three.js (x, y lên, z = −Y). */
export function blenderToThree(p: number[]): [number, number, number] {
	return [p[0], p[2], -p[1]];
}

export function threeToBlender(p: number[]): [number, number, number] {
	return [p[0], -p[2], p[1]];
}

/** Hộp chữ (letterbox) khung cine trong khung xem `w×h`: chiều cao mỗi dải đen trên/dưới (px). */
export function cineBarPx(w: number, h: number, ratio = CINE_RATIO): number {
	if (w <= 0 || h <= 0) return 0;
	const inner = w / ratio;
	return inner >= h ? 0 : (h - inner) / 2;
}

/** Ô chứa khung 16:9 vừa khít trong `W×H` (khung xem dùng đúng tỷ lệ tệp xuất để thấy gì xuất nấy). */
export function fitAspect(W: number, H: number, aspect = EXPORT_ASPECT): { w: number; h: number; x: number; y: number } {
	if (W <= 0 || H <= 0) return { w: 0, h: 0, x: 0, y: 0 };
	let w = W;
	let h = W / aspect;
	if (h > H) {
		h = H;
		w = H * aspect;
	}
	return { w: Math.round(w), h: Math.round(h), x: Math.round((W - w) / 2), y: Math.round((H - h) / 2) };
}

export interface Violation {
	rule: string;
	hard: boolean;
	t0: number;
	t1: number;
	msg: string;
	pin?: number | null;
}

/** Vạch vi phạm trên thanh tua: % trái + % rộng (tối thiểu 0,6 % để vạch 1 khung vẫn thấy). */
export function violationMarks(v: Violation[], duration: number): { left: number; width: number; hard: boolean; msg: string }[] {
	if (duration <= 0) return [];
	return v.map((x) => {
		const left = Math.max(0, Math.min(100, (x.t0 / duration) * 100));
		const width = Math.max(0.6, Math.min(100 - left, ((x.t1 - x.t0) / duration) * 100));
		return { left, width, hard: x.hard, msg: x.msg };
	});
}

/** Giây máy đi gần điểm bay nhất (để vẽ vạch điểm trên thanh tua). `wp` toạ độ Blender, `frames` toạ độ Three. */
export function waypointTimes(waypoints: { pos: number[] | Record<string, number> }[], frames: FlyFrame[], fps: number): number[] {
	return waypoints.map((w) => {
		if (!Array.isArray(w.pos)) return NaN;
		const p = blenderToThree(w.pos);
		let best = Infinity;
		let bi = 0;
		frames.forEach((f, i) => {
			const d = (f.pos[0] - p[0]) ** 2 + (f.pos[1] - p[1]) ** 2 + (f.pos[2] - p[2]) ** 2;
			if (d < best) {
				best = d;
				bi = i;
			}
		});
		return bi / fps;
	});
}

/** Độ sâu log gần sáng xa tối — CÙNG công thức `render_world_draft.py` (R12): 1 − (ln(1+d) − ln(1+near)) / (ln(1+far) − ln(1+near)). */
export function depthLog(d: number, near: number, far: number): number {
	const v = 1 - (Math.log(1 + d) - Math.log(1 + near)) / (Math.log(1 + far) - Math.log(1 + near));
	return Math.max(0, Math.min(1, v));
}

/** Bản đồ nhỏ: phép chiếu toạ độ mặt bằng (x, z Three) ↔ điểm ảnh trong khung `size×size`. */
export function mapProjector(min: [number, number], max: [number, number], size: number) {
	const span = Math.max(max[0] - min[0], max[1] - min[1], 1e-6);
	const ox = (min[0] + max[0]) / 2 - span / 2;
	const oz = (min[1] + max[1]) / 2 - span / 2;
	return {
		toPx: (x: number, z: number): [number, number] => [((x - ox) / span) * size, ((z - oz) / span) * size],
		toWorld: (px: number, py: number): [number, number] => [ox + (px / size) * span, oz + (py / size) * span],
		span
	};
}

export interface AiPrefs {
	cli: 'claude' | 'agy' | 'codex';
	model: string;
	effort: string;
}

export const DEFAULT_AI: AiPrefs = { cli: 'claude', model: 'sonnet', effort: 'medium' };
const PREF_KEY = 'akunarch.flycam.ai';

/** Nhớ lựa chọn AI gần nhất (chỉ tiện lợi; lỗi lưu trữ thì về mặc định Claude · Sonnet · vừa). */
export function loadAiPrefs(store: Pick<Storage, 'getItem'> | null = globalThis.localStorage ?? null): AiPrefs {
	try {
		const raw = store?.getItem(PREF_KEY);
		if (!raw) return { ...DEFAULT_AI };
		const v = JSON.parse(raw);
		if (!['claude', 'agy', 'codex'].includes(v.cli)) return { ...DEFAULT_AI };
		return { cli: v.cli, model: String(v.model || DEFAULT_AI.model), effort: String(v.effort || DEFAULT_AI.effort) };
	} catch {
		return { ...DEFAULT_AI };
	}
}

export function saveAiPrefs(p: AiPrefs, store: Pick<Storage, 'setItem'> | null = globalThis.localStorage ?? null): void {
	try {
		store?.setItem(PREF_KEY, JSON.stringify(p));
	} catch {
		/* bộ nhớ trình duyệt bị chặn: bỏ qua */
	}
}
