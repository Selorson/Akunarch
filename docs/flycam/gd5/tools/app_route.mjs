// Đường 2: ô "Tả cảnh bay" trong app debug (CDP 9241) — AI thật (agy | claude) soạn 3 phương án, app giải, lưu gd5-<sid>-<cli>-paN.
// node app_route.mjs <agy|claude> [sid...] → <cli>_results.json
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { Cdp } from 'file:///E:/Akunarch/mcp/akunarch-mcp/src/cdp.mjs';

const HERE = new URL('.', import.meta.url).pathname.replace(/^\/([A-Z]:)/, '$1');
const [cli, ...only] = process.argv.slice(2);
const AI = cli === 'claude' ? { cli: 'claude', model: 'sonnet', effort: 'medium' } : { cli: 'agy', model: '', effort: 'medium' };
const scenes = JSON.parse(readFileSync(HERE + 'scenes.json', 'utf8'));
const outPath = HERE + `${cli}_results.json`;
const all = existsSync(outPath) ? JSON.parse(readFileSync(outPath, 'utf8')) : {};
const list = await (await fetch('http://127.0.0.1:9241/json/list')).json();
const c = new Cdp(list.find((x) => x.type === 'page').webSocketDebuggerUrl);
await c.connect();
const ev = async (expr, ms = 600000) => {
	const r = await c.send('Runtime.evaluate', { expression: `(async () => { ${expr} })()`, awaitPromise: true, returnByValue: true }, ms);
	if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 800));
	return r.result.value;
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

for (const sc of scenes) {
	if (only.length && !only.includes(sc.sid)) continue;
	const o = await ev(`return await window.__akunarchFlycam.open(${JSON.stringify({ scope: sc.scope, ids: [] })})`);
	if (!o.ok) { console.log(sc.sid, 'mở lỗi', o.error); continue; }
	await sleep(1500);
	await ev(`const s = window.__akunarchFlycam.studio; s.newPlan(); s.setAi(${JSON.stringify(AI)}); return 1`);
	const t0 = Date.now();
	await ev(`await window.__akunarchFlycam.studio.plan(${JSON.stringify(sc.text)}, ${sc.secs}); return 1`, 900000);
	const wall = (Date.now() - t0) / 1000;
	const st = await ev(`return window.__akunarchFlycam.studio.state()`);
	const opts = st.options || [];
	for (let i = 0; i < opts.length; i++) {
		if (opts[i].error) continue;
		await ev(`const s = window.__akunarchFlycam.studio; s.select(${i}); await s.save(${JSON.stringify(`gd5-${sc.sid}-${cli}-pa${i + 1}`)}); return 1`);
	}
	all[sc.sid] = {
		scope: sc.scope, text: sc.text, ai: AI, seconds_wall: +wall.toFixed(1), ai_meta: st.lastAi, error: st.error || null,
		options: opts.map((x) => ({ recipe: x.recipe, error: x.error, title: x.title, report: x.report, violations: x.violations }))
	};
	const a = all[sc.sid];
	console.log(`${sc.sid} ${wall.toFixed(1)}s hỏi-lại=${!!st.lastAi?.asked_again} ${st.error ? 'LỖI ' + String(st.error).slice(0, 200) : ''} ` +
		a.options.map((x) => `${x.recipe}:${x.error ? 'LỖI' : `${x.report?.frames}k h${x.report?.hard_violations} s${x.report?.soft_violations}`}`).join(' | '));
	writeFileSync(outPath, JSON.stringify(all, null, 1));
}
process.exit(0);
