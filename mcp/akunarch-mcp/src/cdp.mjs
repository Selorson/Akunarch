// Client CDP tối thiểu — tách từ app/ui/tests/vram-scenarios.mjs (lớp Cdp), bỏ phần đo VRAM.
import WebSocket from 'ws';

export class Cdp {
	constructor(url) {
		this.url = url;
		this.ws = null;
		this.seq = 0;
		this.pending = new Map();
	}

	_rejectAllPending(reason) {
		const err = reason instanceof Error ? reason : new Error(String(reason));
		for (const { reject } of this.pending.values()) reject(err);
		this.pending.clear();
	}

	async connect(handshakeTimeoutMs = 10000) {
		// Không gửi header Origin → WebView2 chấp nhận mà không cần --remote-allow-origins
		const ws = new WebSocket(this.url);
		this.ws = ws;
		let connected = false;
		// Luôn gắn listener 'error' ngay từ đầu để ws.terminate() lúc đang CONNECTING không bao giờ văng uncaughtException
		ws.on('error', (err) => {
			if (!connected) return;
			this._rejectAllPending(new Error(`CDP lỗi kết nối: ${err?.message ?? err}`));
			try {
				ws.close();
			} catch {}
		});
		await new Promise((res, rej) => {
			let settled = false;
			const timer = setTimeout(() => {
				if (settled) return;
				settled = true;
				cleanup();
				try {
					ws.terminate();
				} catch {}
				rej(new Error(`CDP quá hạn kết nối WebSocket (${handshakeTimeoutMs} ms)`));
			}, handshakeTimeoutMs);
			const onOpen = () => {
				if (settled) return;
				settled = true;
				connected = true;
				cleanup();
				res();
			};
			const onErr = (err) => {
				if (settled) return;
				settled = true;
				cleanup();
				try {
					ws.terminate();
				} catch {}
				rej(err instanceof Error ? err : new Error(String(err)));
			};
			const cleanup = () => {
				clearTimeout(timer);
				ws.off('open', onOpen);
				ws.off('error', onErr);
			};
			ws.once('open', onOpen);
			ws.once('error', onErr);
		});
		ws.on('message', (data) => {
			let msg;
			try {
				msg = JSON.parse(String(data));
			} catch {
				return;
			}
			if (msg && msg.id && this.pending.has(msg.id)) {
				const { resolve, reject } = this.pending.get(msg.id);
				this.pending.delete(msg.id);
				msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
			}
		});
		ws.on('close', () => {
			this._rejectAllPending(new Error('CDP đã đóng kết nối'));
		});
		return this;
	}

	get open() {
		return this.ws?.readyState === WebSocket.OPEN;
	}

	send(method, params = {}, timeoutMs = 30000) {
		if (!this.open) {
			return Promise.reject(new Error(`CDP chưa mở kết nối khi gọi ${method}`));
		}
		const id = ++this.seq;
		return new Promise((resolve, reject) => {
			const t = setTimeout(() => {
				this.pending.delete(id);
				reject(new Error(`CDP quá hạn: ${method}`));
			}, timeoutMs);
			this.pending.set(id, {
				resolve: (v) => (clearTimeout(t), resolve(v)),
				reject: (e) => (clearTimeout(t), reject(e))
			});
			try {
				this.ws.send(JSON.stringify({ id, method, params }), (sendErr) => {
					if (sendErr && this.pending.has(id)) {
						clearTimeout(t);
						this.pending.delete(id);
						reject(sendErr instanceof Error ? sendErr : new Error(String(sendErr)));
					}
				});
			} catch (err) {
				clearTimeout(t);
				this.pending.delete(id);
				reject(err instanceof Error ? err : new Error(String(err)));
			}
		});
	}

	async eval(expression, timeoutMs = 30000) {
		const r = await this.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }, timeoutMs);
		if (r.exceptionDetails) {
			const d = r.exceptionDetails;
			const msg = d.exception?.value ?? d.exception?.description ?? d.text ?? JSON.stringify(d);
			throw new Error(String(msg).slice(0, 2000));
		}
		return r.result?.value;
	}

	close() {
		try {
			this.ws?.close();
		} catch {
			// đã đóng
		}
	}
}
