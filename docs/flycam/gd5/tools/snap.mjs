// Chụp lưới 4 khung (0/33/66/100 %) có khung cine 2,39:1 + lưới 1/3 cho các đường bay đã lưu, trên bản debug (CDP 9241).
// node snap.mjs <scope> <outPrefix> <clip|-> <id1> [id2 id3]  → <outPrefix>_pa<i>_<k>.jpg
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { Cdp } from 'file:///E:/Akunarch/mcp/akunarch-mcp/src/cdp.mjs';

const [scope, prefix, clip, ...ids] = process.argv.slice(2);
mkdirSync(dirname(prefix), { recursive: true });
const list = await (await fetch('http://127.0.0.1:9241/json/list')).json();
const c = new Cdp(list.find((x) => x.type === 'page').webSocketDebuggerUrl);
await c.connect();
const ev = async (expr, ms = 120000) => {
	const r = await c.send('Runtime.evaluate', { expression: `(async () => { ${expr} })()`, awaitPromise: true, returnByValue: true }, ms);
	if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 800));
	return r.result.value;
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const world = scope === 'world';

const o = await ev(`return await window.__akunarchFlycam.open(${JSON.stringify({ scope, ids })})`);
if (!o.ok) throw new Error(o.error);
for (let i = 0; i < 100; i++) {
	const n = await ev(`return window.__akunarchFlycam.studio.state().options.length`);
	if (n === ids.length) break;
	await sleep(200);
}
await sleep(world ? 2500 : 1500);
if (clip !== '-') await ev(`window.__akunarchFlycam.studio.setClip(${JSON.stringify(clip)}); return 1`);
const meta = [];
for (let i = 0; i < ids.length; i++) {
	await ev(`window.__akunarchFlycam.studio.select(${i}); return 1`);
	const dur = await ev(`return window.__akunarchFlycam.studio.state().duration`);
	for (const [k, f] of [0, 0.33, 0.66, 1].entries()) {
		const at = Math.min(dur - 0.01, dur * f);
		await ev(`window.__akunarchFlycam.studio.seek(${at}); return 1`);
		await sleep(world ? (k === 0 ? 3500 : 2200) : 500);
		const url = await ev(`return window.__akunarchFlycam.studio.snapshot(${at}, true)`);
		writeFileSync(`${prefix}_pa${i + 1}_${k}.jpg`, Buffer.from(url.split(',')[1], 'base64'));
	}
	meta.push({ id: ids[i], dur });
}
console.log(JSON.stringify(meta));
process.exit(0);
