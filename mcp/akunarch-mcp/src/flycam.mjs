// Flycam 3D (Đợt 4 · GĐ2): gọi lõi Python bin/scripts/world/flycam.py (sổ bối cảnh, thư viện công thức, bộ giải, danh sách đường bay)
// và mở khung Flycam trong app qua CDP. Python tự mở akunarch.db chỉ-đọc; tệp này không ghi DB.
import { execFile } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { CDP_PORT, connectApp } from './app.mjs';

export const FLYCAM_PY = fileURLToPath(new URL('../../../bin/scripts/world/flycam.py', import.meta.url));
const TOOLS_PY = 'E:\\Tools-3D\\.venv\\Scripts\\python.exe';
export const SCOPE_RE = /^(world|project:[A-Za-z0-9][A-Za-z0-9_.-]*(:mechanism)?)$/;

/** Cùng thứ tự với resolve_python_cuda_bin() của app (gpu_queue.rs): AKUNARCH_PYTHON_BIN (nếu tồn tại) → venv Tools-3D. */
export function resolvePython(env = process.env) {
	const v = String(env.AKUNARCH_PYTHON_BIN ?? '').trim();
	if (v && existsSync(v)) return v;
	return TOOLS_PY;
}

export function checkScope(scope) {
	if (!SCOPE_RE.test(String(scope ?? ''))) {
		throw new Error(`Phạm vi '${scope}' không hợp lệ: cần "world", "project:<slug>" hoặc "project:<slug>:mechanism".`);
	}
	return scope;
}

const tail = (s, n = 1500) => {
	const t = String(s ?? '').trim();
	return t.length > n ? '…' + t.slice(-n) : t;
};

/** Chạy `python flycam.py <lệnh> [<tệp input>] <args> --out <tạm>` → { data, ok } (ok = JSON sau dòng [FLYCAM_OK]).
 *  `input` (nếu có) ghi ra tệp tạm và đặt ngay sau tên lệnh. Lỗi → ném kèm đuôi stderr. */
export async function runFlycam([cmd, ...args], { input, timeoutMs = 120000 } = {}) {
	const dir = mkdtempSync(join(tmpdir(), 'akunarch-flycam-'));
	try {
		const out = join(dir, 'out.json');
		const inFile = [];
		if (input !== undefined) {
			inFile.push(join(dir, 'in.json'));
			writeFileSync(inFile[0], JSON.stringify(input), 'utf8');
		}
		const argv = [FLYCAM_PY, cmd, ...inFile, ...args, '--out', out];
		const py = resolvePython();
		const { code, stdout, stderr, timedOut } = await new Promise((resolve) => {
			execFile(
				py,
				argv,
				{
					cwd: dirname(FLYCAM_PY),
					env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
					windowsHide: true,
					timeout: timeoutMs,
					maxBuffer: 32 * 1024 * 1024,
					encoding: 'utf8'
				},
				(err, stdout, stderr) =>
					resolve({ code: err ? (err.code ?? 1) : 0, stdout, stderr: stderr || err?.message || '', timedOut: Boolean(err?.killed) })
			);
		});
		if (timedOut) throw new Error(`flycam.py ${cmd} quá ${timeoutMs / 1000} s, đã dừng.\n${tail(stderr)}`);
		const line = String(stdout).split(/\r?\n/).find((l) => l.startsWith('[FLYCAM_OK]'));
		if (code !== 0 || !line) {
			throw new Error(`flycam.py ${cmd} lỗi (mã thoát ${code}${line ? '' : ', thiếu dòng [FLYCAM_OK]'}; python: ${py}).\n${tail(stderr || stdout)}`);
		}
		let ok = null;
		try {
			ok = JSON.parse(line.slice('[FLYCAM_OK]'.length));
		} catch {
			// dòng tóm tắt chỉ để tham khảo
		}
		return { data: JSON.parse(readFileSync(out, 'utf8')), ok };
	} finally {
		rmSync(dir, { recursive: true, force: true });
	}
}

export async function flycamScene({ scope, brief = true } = {}) {
	checkScope(scope);
	return (await runFlycam(['scene', scope, ...(brief ? ['--brief'] : [])])).data;
}

export async function flycamRecipes() {
	return (await runFlycam(['recipes'])).data;
}

export async function flycamList({ scope } = {}, { saveDir } = {}) {
	checkScope(scope);
	return (await runFlycam(['list', '--scope', scope, ...(saveDir ? ['--save-dir', saveDir] : [])])).data;
}

const REPORT_KEYS = [
	'frames',
	'hard_violations',
	'soft_violations',
	'subject_in_frame_pct',
	'occluded_frames',
	'penetrating_frames',
	'max_screen_speed_degps',
	'hold_start_s',
	'hold_end_s',
	'lens_mm_range',
	'min_agl_m',
	'max_speed_mps'
];
const r1 = (x) => (typeof x === 'number' ? Math.round(x * 10) / 10 : x);
const roundPos = (p) =>
	Array.isArray(p) ? p.map(r1) : p && typeof p === 'object' ? Object.fromEntries(Object.entries(p).map(([k, v]) => [k, r1(v)])) : p;

/** Một kết quả giải đầy đủ (hàng trăm khung) → bản gọn cho AI. */
export function compactResult(r, option) {
	if (r?.error) return { option: r.option ?? option, error: r.error };
	const o = r.order ?? {};
	const out = {
		option,
		recipe: r.recipe ? { id: r.recipe.id, name_vi: r.recipe.name_vi } : null,
		subjects: r.subjects ?? [],
		report: Object.fromEntries(REPORT_KEYS.map((k) => [k, r.report?.[k]])),
		violations: (r.violations ?? []).map(({ rule, hard, msg }) => ({ rule, hard, msg })),
		waypoints: (r.waypoints ?? []).map((w) => {
			const x = { pos: roundPos(w.pos) };
			if (w.u != null) x.u = w.u;
			if (w.pin != null) x.pin = w.pin;
			return x;
		}),
		order: o.recipe
			? {
					recipe: o.recipe,
					subject: o.subject,
					duration_sec: o.duration_sec,
					params: o.params ?? {},
					notes: o.notes ?? [],
					...(o.pins?.length ? { pins: o.pins } : {}),
					...(o.title ? { title: o.title } : {}),
					...(o.intent ? { intent: o.intent } : {})
				}
			: null
	};
	return out;
}

/** 1–3 bản đặt hàng → giải (tuỳ chọn lưu). `saveDir` chỉ dùng trong test (không lưu vào world/flycam thật). */
export async function flycamSolve({ scope, options, prompt, name, id, save = false, ai } = {}, { saveDir, timeoutMs } = {}) {
	checkScope(scope);
	if (!Array.isArray(options) || options.length < 1 || options.length > 3) {
		throw new Error('options cần 1–3 bản đặt hàng.');
	}
	const req = { prompt: prompt ?? '', name: name ?? '', ai: ai ?? {}, options };
	if (id) req.id = id;
	const args = ['solve', '--scope', scope];
	if (save) {
		args.push('--save');
		if (id) args.push('--id', id);
		if (saveDir) args.push('--save-dir', saveDir);
	}
	const { data, ok } = await runFlycam(args, { input: req, timeoutMs });
	return {
		scope: data.scope,
		seconds: ok?.seconds ?? null,
		results: (data.results ?? []).map((r, i) => compactResult(r, i + 1)),
		saved: data.saved ?? []
	};
}

export const FLYCAM_OPEN_EXPR = (scope, ids) =>
	`(async () => window.__akunarchFlycam ? await window.__akunarchFlycam.open(${JSON.stringify({ scope, ids: ids ?? [] })}) : null)()`;

/** Gọi hợp đồng GĐ3 trong trang: window.__akunarchFlycam.open({scope, ids}) → {ok:true} | {ok:false, error}. */
export async function uiOpenFlycam(s, { scope, ids } = {}) {
	checkScope(scope);
	const r = await s.evaluate(FLYCAM_OPEN_EXPR(scope, ids), 15000);
	if (r == null) throw new Error('App chưa có khung Flycam (cần bản có GĐ3: window.__akunarchFlycam).');
	if (!r.ok) throw new Error(`Khung Flycam báo lỗi: ${r.error ?? 'không rõ'}`);
	return { ok: true, scope, ids: ids ?? [] };
}

/** Kết nối nhanh app ĐANG MỞ kèm cổng CDP: không tự mở/đóng app; tắt hoặc thiếu cổng thì báo lỗi trong ~5 s. */
export async function connectAppQuick({ port = CDP_PORT, timeoutMs = 5000, connect = connectApp } = {}) {
	let timer;
	const attempt = connect({ launchIfClosed: false, allowClose: false, port, timeoutMs });
	const guard = new Promise((_, rej) => {
		timer = setTimeout(() => rej(new Error('timeout')), timeoutMs + 500);
	});
	try {
		return await Promise.race([attempt, guard]);
	} catch (e) {
		attempt.then((sess) => sess?.close?.(), () => {});
		const why =
			e?.name === 'AppNotDebuggableError' ? 'app đang mở nhưng không có cổng điều khiển' : e?.message === 'timeout' ? 'quá hạn' : String(e?.message ?? e).replace(/\.$/, '');
		throw new Error(
			`Không mở được khung Flycam: không tới được Akunarch qua cổng CDP ${port} (${why}). Anh mở app (hoặc gọi ui_open_project để em mở kèm cổng) rồi gọi lại.`
		);
	} finally {
		clearTimeout(timer);
	}
}
