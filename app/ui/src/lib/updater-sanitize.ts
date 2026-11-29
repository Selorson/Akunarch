/**
 * Làm sạch thông báo lỗi cập nhật & ghi chú phát hành để không bao giờ lộ URL máy chủ thô,
 * tên kho mã nguồn, hay chi tiết hạ tầng Git/GitHub ra giao diện người dùng cuối.
 */
export function sanitizeUpdaterError(
	raw: unknown,
	currentVersion: string
): { text: string; err: boolean } {
	const s = raw instanceof Error ? raw.message : String(raw ?? '');
	if (/404|not found|valid release json|release.*not exist|up[- ]to[- ]date|no update/i.test(s)) {
		return {
			text: `Chưa có bản phát hành mới hơn trên kênh chính thức — đang dùng bản v${currentVersion} mới nhất.`,
			err: false
		};
	}
	if (/signature|pubkey|ed25519|minisign/i.test(s)) {
		return {
			text: 'Xác thực chữ ký số Ed25519 của gói cập nhật không thành công. Đã hủy cài đặt để bảo vệ ứng dụng.',
			err: true
		};
	}
	if (/timeout|timed out|dns|connect|network|offline|unreachable|certificate|tls|ssl/i.test(s)) {
		return {
			text: 'Không kết nối được tới máy chủ cập nhật chính thức. Vui lòng kiểm tra kết nối mạng và thử lại sau.',
			err: true
		};
	}
	const stripped = s
		.replace(/https?:\/\/\S+/gi, '[máy chủ cập nhật]')
		.replace(
			/\b[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]*(release|repo|akunarch)[A-Za-z0-9_.-]*\b/gi,
			'kênh chính thức'
		)
		.replace(/\bgithub(\.com|usercontent\.com)?\b/gi, 'máy chủ phát hành')
		.replace(/\bgit\b/gi, 'phiên bản')
		.trim();
	return {
		text: stripped
			? `Không hoàn tất thao tác cập nhật: ${stripped}`
			: 'Không kiểm tra được bản cập nhật vào lúc này. Vui lòng thử lại sau.',
		err: true
	};
}

export function sanitizeReleaseNotes(body: string | null | undefined): string | null {
	if (!body) return null;
	const cleaned = body
		.replace(/https?:\/\/\S+/gi, '')
		.replace(/\b[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]*(release|akunarch)[A-Za-z0-9_.-]*\b/gi, '')
		.replace(/\bgithub(\.com)?\b/gi, '')
		.replace(/[ \t]+\n/g, '\n')
		.replace(/\n{3,}/g, '\n\n')
		.trim();
	return cleaned || null;
}
