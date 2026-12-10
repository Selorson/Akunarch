// node cdp_eval.mjs <file.js | -e "expr"> [--out file.json] — chạy biểu thức JS (await được) trong bản debug cổng 9241.
import { readFileSync, writeFileSync } from 'node:fs';
import { Cdp } from 'file:///E:/Akunarch/mcp/akunarch-mcp/src/cdp.mjs';

const a = process.argv.slice(2);
const oi = a.indexOf('--out');
const out = oi >= 0 ? a.splice(oi, 2)[1] : null;
const src = a[0] === '-e' ? a[1] : readFileSync(a[0], 'utf8');
const list = await (await fetch('http://127.0.0.1:9241/json/list')).json();
const page = list.find((x) => x.type === 'page');
const c = new Cdp(page.webSocketDebuggerUrl);
await c.connect();
const r = await c.send('Runtime.evaluate', { expression: `(async () => { ${src} })()`, awaitPromise: true, returnByValue: true, timeout: 900000 });
if (r.exceptionDetails) {
	console.error(JSON.stringify(r.exceptionDetails).slice(0, 2000));
	process.exit(1);
}
const v = r.result.value;
if (out) writeFileSync(out, JSON.stringify(v, null, 1));
else console.log(typeof v === 'string' ? v : JSON.stringify(v, null, 1));
process.exit(0);
