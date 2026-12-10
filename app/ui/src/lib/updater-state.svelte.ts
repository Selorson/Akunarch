import type { Update } from '@tauri-apps/plugin-updater';
import { api, isTauriRuntime } from './ipc';
import { sanitizeReleaseNotes, sanitizeUpdaterError } from './updater-sanitize';

export { sanitizeReleaseNotes, sanitizeUpdaterError };

class UpdaterController {
	version = $state('2.3.6');
	checking = $state(false);
	downloading = $state(false);
	hasUpdate = $state(false);
	nextVersion = $state('');
	nextDate = $state<string | null>(null);
	nextBody = $state<string | null>(null);
	message = $state('');
	isError = $state(false);
	downloadedBytes = $state(0);
	totalBytes = $state(0);

	// Giữ handle ngoài $state để không bọc Proxy lên đối tượng Resource nội bộ của Tauri
	private updateHandle: Update | null = null;
	private cancelRequested = false;
	private versionLoaded = false;

	get progressPct(): number {
		return this.totalBytes > 0
			? Math.min(100, Math.round((this.downloadedBytes / this.totalBytes) * 100))
			: 0;
	}

	async ensureVersionLoaded(): Promise<void> {
		if (this.versionLoaded || !isTauriRuntime()) return;
		try {
			const { getVersion } = await import('@tauri-apps/api/app');
			this.version = await getVersion();
			this.versionLoaded = true;
		} catch {
			// giữ mặc định
		}
	}

	private async closeHandle(): Promise<void> {
		const prev = this.updateHandle;
		this.updateHandle = null;
		if (prev) {
			try {
				await prev.close();
			} catch {
				// bỏ qua lỗi đóng resource cũ
			}
		}
	}

	private async hasLiveGpuWork(): Promise<boolean> {
		if (!isTauriRuntime()) return false;
		try {
			const hw = await api.gpuHardware();
			if (
				hw.running_count > 0 ||
				hw.queued_count > 0 ||
				hw.active_mutex_locked ||
				Boolean(hw.remote_mutex_locked) ||
				(hw.remote_running_count ?? 0) > 0 ||
				(hw.remote_queued_count ?? 0) > 0
			) {
				return true;
			}
			const jobs = await api.gpuListJobs(40);
			return jobs.some((j) => j.status === 'running' || j.status === 'queued');
		} catch {
			return false;
		}
	}

	async checkNow(): Promise<void> {
		if (this.checking || this.downloading) return;
		await this.ensureVersionLoaded();
		if (!isTauriRuntime()) {
			this.isError = false;
			this.message = 'Tính năng tự cập nhật chỉ hoạt động trong cửa sổ ứng dụng desktop (.exe).';
			return;
		}
		this.checking = true;
		this.isError = false;
		this.message = 'Đang kết nối kênh cập nhật chính thức…';
		await this.closeHandle();
		this.hasUpdate = false;

		try {
			const { check } = await import('@tauri-apps/plugin-updater');
			const upd = await check();
			if (upd) {
				this.updateHandle = upd;
				this.nextVersion = upd.version.replace(/^v/i, '');
				this.nextDate = upd.date ?? null;
				this.nextBody = sanitizeReleaseNotes(upd.body);
				this.hasUpdate = true;
				this.message = `Tìm thấy phiên bản mới v${this.nextVersion}!`;
			} else {
				this.message = `Akunarch Studio đang ở phiên bản mới nhất (v${this.version}).`;
			}
		} catch (e) {
			const formatted = sanitizeUpdaterError(e, this.version);
			this.isError = formatted.err;
			this.message = formatted.text;
		} finally {
			this.checking = false;
		}
	}

	async cancelDownload(): Promise<void> {
		if (!this.downloading) return;
		this.cancelRequested = true;
		await this.closeHandle();
		this.downloading = false;
		this.hasUpdate = false;
		this.downloadedBytes = 0;
		this.totalBytes = 0;
		this.isError = false;
		this.message = 'Đã hủy tải bản cập nhật theo yêu cầu. Anh có thể bấm kiểm tra lại bất kỳ lúc nào.';
	}

	async downloadAndInstall(onNotify?: (message: string, isError?: boolean) => void): Promise<void> {
		const handle = this.updateHandle;
		if (!handle || this.downloading) return;

		if (await this.hasLiveGpuWork()) {
			const warn =
				'Đang có tác vụ chạy/chờ trong GpuJobQueue — vui lòng chờ hoàn tất hoặc hủy trước khi cập nhật ứng dụng.';
			this.isError = true;
			this.message = warn;
			onNotify?.(warn, true);
			return;
		}

		this.cancelRequested = false;
		this.downloading = true;
		this.isError = false;
		this.downloadedBytes = 0;
		this.totalBytes = 0;
		this.message = 'Đang chuẩn bị tải bản cập nhật…';

		try {
			await handle.download((ev) => {
				if (this.cancelRequested) return;
				if (ev.event === 'Started') {
					this.totalBytes = ev.data.contentLength ?? 0;
					this.message = 'Bắt đầu tải bộ cài cập nhật…';
				} else if (ev.event === 'Progress') {
					this.downloadedBytes += ev.data.chunkLength;
					const doneMb = (this.downloadedBytes / (1024 * 1024)).toFixed(1);
					if (this.totalBytes > 0) {
						const totMb = (this.totalBytes / (1024 * 1024)).toFixed(1);
						const pct = Math.min(100, Math.round((this.downloadedBytes / this.totalBytes) * 100));
						this.message = `Đang tải: ${pct}% (${doneMb}/${totMb} MB)`;
					} else {
						this.message = `Đã tải: ${doneMb} MB`;
					}
				} else if (ev.event === 'Finished') {
					this.message = 'Đã tải xong & xác thực chữ ký số Ed25519! Đang kiểm tra hàng đợi trước khi cài đặt…';
				}
			});

			if (this.cancelRequested || this.updateHandle !== handle) {
				this.downloading = false;
				return;
			}

			if (await this.hasLiveGpuWork()) {
				this.downloading = false;
				this.isError = true;
				this.message =
					'Phát hiện tác vụ GPU mới vừa chạy trong lúc tải cập nhật — đã tạm hoãn cài đặt để bảo vệ dữ liệu đang kết xuất.';
				onNotify?.(this.message, true);
				return;
			}

			await handle.install();
			await this.closeHandle();
			this.hasUpdate = false;
			this.downloading = false;
			this.message = 'Cài đặt hoàn tất! Ứng dụng sẽ tự khởi động lại…';
			const { relaunch } = await import('@tauri-apps/plugin-process');
			setTimeout(() => {
				void relaunch();
			}, 1200);
		} catch (e) {
			if (this.cancelRequested) {
				this.downloading = false;
				return;
			}
			const formatted = sanitizeUpdaterError(e, this.version);
			this.isError = true;
			this.downloading = false;
			this.message = formatted.text;
		}
	}
}

export const updaterState = new UpdaterController();
