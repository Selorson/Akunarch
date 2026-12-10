/**
 * Cầu nối Flycam cho Claude trong khung chat (MCP `ui_open_flycam` qua CDP): `window.__akunarchFlycam`.
 * - `open({scope, ids})` → mở khung Flycam đúng phạm vi + nạp các đường bay đã lưu theo id; trả {ok} | {ok:false, error}.
 * - `studio` → bộ điều khiển của khung đang mở (đặt bởi FlycamStudio) để chạy kiểm thu tự động trên bản debug.
 */

const SCOPE_RE = /^(world|project:[a-z0-9][a-z0-9-]*(:mechanism)?)$/;

export interface FlycamRequest {
	scope: string;
	ids: string[];
	seq: number;
}

export interface FlycamStudioHandle {
	scope: string;
	state: () => unknown;
	[k: string]: unknown;
}

export const flycamBridge = $state<{ request: FlycamRequest | null; studio: FlycamStudioHandle | null }>({ request: null, studio: null });

let seq = 0;

export function installFlycamHook(): void {
	if (typeof window === 'undefined') return;
	const w = window as unknown as { __akunarchFlycam?: unknown };
	w.__akunarchFlycam = {
		open: async (arg: { scope?: unknown; ids?: unknown }) => {
			const scope = typeof arg?.scope === 'string' ? arg.scope.trim() : '';
			if (!SCOPE_RE.test(scope)) return { ok: false, error: `phạm vi lạ '${scope}'` };
			const ids = Array.isArray(arg?.ids) ? arg.ids.map(String).filter((x) => /^[a-z0-9_-]{1,80}$/.test(x)) : [];
			flycamBridge.request = { scope, ids, seq: ++seq };
			for (let i = 0; i < 100; i++) {
				if (flycamBridge.studio?.scope === scope) return { ok: true };
				await new Promise((r) => setTimeout(r, 100));
			}
			return { ok: false, error: 'khung Flycam chưa mở được trong 10 s (dự án không có mô hình?)' };
		},
		get studio() {
			return flycamBridge.studio;
		}
	};
}
