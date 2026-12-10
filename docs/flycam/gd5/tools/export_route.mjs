// Xuất nháp beauty+depth từ khung Flycam (bản debug) sang dự án FilmForge thử. node export_route.mjs <scope> <id> <clip|-> <ffProject>
import { Cdp } from 'file:///E:/Akunarch/mcp/akunarch-mcp/src/cdp.mjs';

const [scope, id, clip, ff] = process.argv.slice(2);
const list = await (await fetch('http://127.0.0.1:9241/json/list')).json();
const c = new Cdp(list.find((x) => x.type === 'page').webSocketDebuggerUrl);
await c.connect();
const ev = async (expr, ms = 1800000) => {
	const r = await c.send('Runtime.evaluate', { expression: `(async () => { ${expr} })()`, awaitPromise: true, returnByValue: true }, ms);
	if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 800));
	return r.result.value;
};
const o = await ev(`return await window.__akunarchFlycam.open(${JSON.stringify({ scope, ids: [id] })})`);
if (!o.ok) throw new Error(o.error);
await new Promise((r) => setTimeout(r, 3000));
if (clip !== '-') await ev(`window.__akunarchFlycam.studio.setClip(${JSON.stringify(clip)}); return 1`);
await ev(`window.__akunarchFlycam.studio.setFilmforge(${JSON.stringify(ff)}); return 1`);
const t0 = Date.now();
const res = await ev(`const r = await window.__akunarchFlycam.studio.exportDraft(); return { r, st: (({error, exportMsg}) => ({error, exportMsg}))(window.__akunarchFlycam.studio.state()) }`);
console.log(JSON.stringify({ id, seconds: (Date.now() - t0) / 1000, ...res }));
process.exit(0);
