/**
 * Kho cảnh (Đợt 5–6): logic thuần cho trang Kho cảnh — lọc, nhãn trạng thái, nút được phép. Test được bằng node.
 */
import type { ReviewStatus, SceneItem, SceneKind } from './types';

export interface SceneViewFilter {
	kind?: SceneKind | '' | null;
	chapter?: number | null;
	character?: string | null;
	status?: ReviewStatus | '' | null;
	text?: string | null;
}

export const KIND_LABELS: Record<SceneKind, string> = {
	clip: 'Clip',
	still: 'Ảnh cảnh',
	manga: 'Manga',
	voice: 'Giọng',
	bgm: 'Nhạc nền',
	model3d: 'Mô hình 3D',
	overlay: 'Lớp phủ'
};

const BADGES: Record<ReviewStatus, { label: string; tone: 'muted' | 'ok' | 'brass' }> = {
	nhap: { label: 'Nháp', tone: 'muted' },
	duyet: { label: 'Đã duyệt', tone: 'ok' },
	khoa: { label: 'Đã khóa 🔒', tone: 'brass' }
};

export function statusBadge(status: ReviewStatus): { label: string; tone: 'muted' | 'ok' | 'brass' } {
	return BADGES[status];
}

/** Nút trên thẻ: `duyet`/`nhap`/`khoa` = đổi sang trạng thái đó, `mo_khoa` = về nháp, `xoa` = dời vào thùng rác. Mục khóa phải mở khóa trước. */
export type SceneAction = 'nhap' | 'duyet' | 'khoa' | 'mo_khoa' | 'xoa';

export function sceneActions(status: ReviewStatus): SceneAction[] {
	if (status === 'khoa') return ['mo_khoa'];
	return [status === 'nhap' ? 'duyet' : 'nhap', 'khoa', 'xoa'];
}

export function filterScenes(items: SceneItem[], f: SceneViewFilter): SceneItem[] {
	const text = (f.text ?? '').trim().toLocaleLowerCase('vi');
	const character = (f.character ?? '').trim();
	return items.filter(
		(it) =>
			(!f.kind || it.kind === f.kind) &&
			(f.chapter == null || it.chapter === f.chapter) &&
			(!character || it.characters.includes(character)) &&
			(!f.status || it.status === f.status) &&
			(!text || [it.title, ...it.tags].some((s) => s.toLocaleLowerCase('vi').includes(text)))
	);
}

export function formatBytes(n: number): string {
	if (n >= 1 << 30) return `${(n / (1 << 30)).toFixed(2)} GB`;
	if (n >= 1 << 20) return `${(n / (1 << 20)).toFixed(1)} MB`;
	if (n >= 1 << 10) return `${Math.round(n / (1 << 10))} KB`;
	return `${n} B`;
}
