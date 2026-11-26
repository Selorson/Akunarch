import { test } from 'node:test';
import assert from 'node:assert/strict';
import net from 'node:net';
import { WebSocketServer } from 'ws';
import { Cdp } from '../src/cdp.mjs';

test('BUG-07: Cdp.connect quá hạn handshake thì tự đóng socket và báo lỗi rõ', async () => {
	const sockets = new Set();
	const silentServer = net.createServer((sock) => {
		// Giữ kết nối TCP nhưng không trả HTTP Upgrade 101
		sockets.add(sock);
		sock.on('close', () => sockets.delete(sock));
		sock.on('error', () => {});
	});
	await new Promise((r) => silentServer.listen(0, '127.0.0.1', r));
	const { port } = silentServer.address();
	try {
		const cdp = new Cdp(`ws://127.0.0.1:${port}`);
		await assert.rejects(cdp.connect(120), /quá hạn kết nối WebSocket/);
		assert.equal(cdp.open, false);
	} finally {
		for (const s of sockets) s.destroy();
		await new Promise((r) => silentServer.close(r));
	}
});

test('BUG-07: Cdp bỏ qua khung không phải JSON và reject toàn bộ lệnh chờ khi mất kết nối mà không văng unhandled error', async () => {
	const wss = new WebSocketServer({ host: '127.0.0.1', port: 0 });
	await new Promise((r) => wss.once('listening', r));
	const { port } = wss.address();
	let serverSocket;
	wss.on('connection', (ws) => {
		serverSocket = ws;
		ws.on('message', (raw) => {
			const msg = JSON.parse(String(raw));
			if (msg.method === 'Page.enable') {
				// Gửi rác trước rồi gửi phản hồi chuẩn → client không được sập JSON.parse
				ws.send('<<<not-valid-json>>>');
				ws.send(JSON.stringify({ id: msg.id, result: { ok: true } }));
			}
			// Với Runtime.evaluate thì cố tình ngắt socket đột ngột để kiểm tra _rejectAllPending
			if (msg.method === 'Runtime.evaluate') {
				ws.terminate();
			}
		});
	});
	try {
		const cdp = await new Cdp(`ws://127.0.0.1:${port}`).connect(2000);
		const ok = await cdp.send('Page.enable', {}, 2000);
		assert.deepEqual(ok, { ok: true });
		await assert.rejects(cdp.send('Runtime.evaluate', { expression: '1+1' }, 2000), /CDP (đã đóng|lỗi) kết nối/);
		await assert.rejects(cdp.send('Page.reload', {}, 500), /CDP chưa mở kết nối/);
		cdp.close();
	} finally {
		serverSocket?.terminate?.();
		await new Promise((r) => wss.close(r));
	}
});
