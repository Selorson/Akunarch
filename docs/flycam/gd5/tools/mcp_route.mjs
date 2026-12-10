// Đường 1 (Claude trong chat qua MCP): gọi đúng server akunarch-mcp qua stdio, công cụ flycam_solve, bản đặt hàng em soạn trong scenes.json.
// node mcp_route.mjs [sid...] → ghi mcp_results.json (tóm tắt) ; quy trình: giải → còn vi phạm cứng thì sửa 1 lần → lưu.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { Client } from 'file:///E:/Akunarch/mcp/akunarch-mcp/node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js';
import { StdioClientTransport } from 'file:///E:/Akunarch/mcp/akunarch-mcp/node_modules/@modelcontextprotocol/sdk/dist/esm/client/stdio.js';

const HERE = new URL('.', import.meta.url).pathname.replace(/^\/([A-Z]:)/, '$1');
const scenes = JSON.parse(readFileSync(HERE + 'scenes.json', 'utf8'));
const only = process.argv.slice(2);
const outPath = HERE + 'mcp_results.json';
const all = existsSync(outPath) ? JSON.parse(readFileSync(outPath, 'utf8')) : {};

const t = new StdioClientTransport({ command: 'node', args: ['E:/Akunarch/mcp/akunarch-mcp/src/server.mjs'], cwd: 'E:/Akunarch/mcp/akunarch-mcp' });
const c = new Client({ name: 'gd5', version: '1' });
await c.connect(t);

async function solve(sc, options, save) {
	const r = await c.callTool({ name: 'flycam_solve', arguments: { scope: sc.scope, options, save, id: `gd5-${sc.sid}-mcp`, name: `GĐ5 ${sc.sid} (MCP)`, prompt: sc.text, ai: { cli: 'claude-chat', model: 'opus-5.5', effort: 'mcp' } } }, undefined, { timeout: 600000 });
	const txt = r.content?.[0]?.text ?? '';
	if (r.isError) throw new Error(txt.slice(0, 500));
	return JSON.parse(txt);
}

// sửa 1 lần: phương án còn vi phạm cứng → nới khoảng cách / nâng máy (quy trình mô tả công cụ)
function fix(o) {
	const p = { ...(o.params ?? {}) };
	if (o.recipe === 'orbit') { p.radius_k = (p.radius_k ?? 1.8) * 1.4; p.elev_deg = Math.min(60, (p.elev_deg ?? 15) + 12); }
	else if (o.recipe === 'low_giant') { p.dist_k = (p.dist_k ?? 0.6) * 1.6; p.low_m = Math.min(8, (p.low_m ?? 2.5) + 2); }
	else if (o.recipe === 'skim_rise') { p.low_m = Math.min(10, (p.low_m ?? 3) + 3); }
	else if (o.recipe === 'long_take') { p.height_k = Math.min(3, (p.height_k ?? 0.5) + 0.5); }
	else if (o.recipe === 'parallax_truck' || o.recipe === 'hero_reveal') { p.dist_k = (p.dist_k ?? 4) * 1.3; }
	return { ...o, params: p };
}

for (const sc of scenes) {
	if (only.length && !only.includes(sc.sid)) continue;
	const t0 = performance.now();
	let r = await solve(sc, sc.mcp, false);
	const hard0 = r.results.map((x) => x.report?.hard_violations ?? (x.error ? 99 : 0));
	let retried = false;
	if (hard0.some((h) => h > 0)) {
		retried = true;
		r = await solve(sc, sc.mcp.map((o, i) => (hard0[i] > 0 ? fix(o) : o)), true);
	} else r = await solve(sc, sc.mcp, true);
	const secs = (performance.now() - t0) / 1000;
	all[sc.sid] = {
		scope: sc.scope, text: sc.text, seconds_total: +secs.toFixed(2), solver_seconds: r.seconds, retried, hard_first: hard0,
		saved: r.saved, options: r.results.map((x) => ({ recipe: x.recipe?.id, error: x.error, report: x.report, violations: (x.violations ?? []).map((v) => `${v.hard ? 'CỨNG' : 'mềm'}: ${v.msg}`), params: x.order?.params, notes: x.order?.notes }))
	};
	const o = all[sc.sid];
	console.log(`${sc.sid} ${secs.toFixed(1)}s hỏi-lại=${retried} ` + o.options.map((x) => `${x.recipe}:${x.error ? 'LỖI ' + x.error : `${x.report.frames}k h${x.report.hard_violations} s${x.report.soft_violations} in${x.report.subject_in_frame_pct}%`}`).join(' | '));
	writeFileSync(outPath, JSON.stringify(all, null, 1));
}
await c.close();
