// 2 tình huống anh hay gặp (bản debug): (1) kéo 1 điểm thành ghim rồi gõ sửa bằng lời (agy); (2) đổi số giây cho khớp câu thoại.
// node pin_route.mjs <id đường bay thế giới> → pin_results.json
import { writeFileSync } from 'node:fs';
import { Cdp } from 'file:///E:/Akunarch/mcp/akunarch-mcp/src/cdp.mjs';

const HERE = new URL('.', import.meta.url).pathname.replace(/^\/([A-Z]:)/, '$1');
const id = process.argv[2];
const list = await (await fetch('http://127.0.0.1:9241/json/list')).json();
const c = new Cdp(list.find((x) => x.type === 'page').webSocketDebuggerUrl);
await c.connect();
const ev = async (expr, ms = 900000) => {
	const r = await c.send('Runtime.evaluate', { expression: `(async () => { ${expr} })()`, awaitPromise: true, returnByValue: true }, ms);
	if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 800));
	return r.result.value;
};
const cur = `const st = window.__akunarchFlycam.studio.state(); const o = st.options[st.sel]; return { frames: o.report?.frames, recipe: o.recipe, title: o.title, report: o.report, violations: o.violations, pins: o.pins, waypoints: o.waypoints, lastAi: st.lastAi, error: st.error };`;
const out = {};
const o = await ev(`return await window.__akunarchFlycam.open({scope:'world', ids:[${JSON.stringify(id)}]})`);
if (!o.ok) throw new Error(o.error);
await new Promise((r) => setTimeout(r, 2500));
out.before = await ev(cur);
// (1a) kéo điểm giữa (k = giữa danh sách) lên cao 12 m + lệch 15 m
const k = Math.floor(out.before.waypoints.length / 2);
const p = out.before.waypoints[k].pos;
const pin = [p[0] + 15, p[1], p[2] + 12];
let t0 = Date.now();
await ev(`await window.__akunarchFlycam.studio.dragPin(${k}, ${JSON.stringify(pin)}); return 1`);
out.drag_s = (Date.now() - t0) / 1000;
out.afterDrag = await ev(cur);
// (1b) gõ sửa bằng lời (agy, giữ ghim)
await ev(`window.__akunarchFlycam.studio.setAi({cli:'agy', model:'', effort:'medium'}); return 1`);
t0 = Date.now();
await ev(`await window.__akunarchFlycam.studio.plan('Bay chậm hơn và thấp hơn ở đoạn đầu, giữ nguyên điểm anh vừa kéo', ${out.before.frames / 24}); return 1`);
out.revise_s = (Date.now() - t0) / 1000;
out.afterRevise = await ev(cur);
// (2) đổi số giây cho khớp câu thoại 6,5 s
t0 = Date.now();
await ev(`await window.__akunarchFlycam.studio.setSeconds(6.5); return 1`);
out.seconds_s = (Date.now() - t0) / 1000;
out.afterSeconds = await ev(cur);
writeFileSync(HERE + 'pin_results.json', JSON.stringify({ id, k, pin, ...out }, null, 1));
const pinPos = (s) => (s.waypoints.find((w) => w.pin) || {}).pos;
console.log(JSON.stringify({ k, pin, drag_s: out.drag_s, pinAfterDrag: pinPos(out.afterDrag), revise_s: out.revise_s, asked_again: out.afterRevise.lastAi?.asked_again, pinAfterRevise: pinPos(out.afterRevise), reviseRecipe: out.afterRevise.recipe, seconds_s: out.seconds_s, framesAfterSeconds: out.afterSeconds.frames, pinAfterSeconds: pinPos(out.afterSeconds), hard: [out.afterDrag.report?.hard_violations, out.afterRevise.report?.hard_violations, out.afterSeconds.report?.hard_violations], err: out.afterRevise.error }));
process.exit(0);
