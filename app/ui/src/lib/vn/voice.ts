/**
 * Phòng giọng VN (Đợt 5 · GĐ3): logic thuần cho chọn hồ sơ giọng và nút lồng tiếng. Luật thật nằm ở lõi Rust
 * (voice_room.rs, kiểm lại lúc job chạy); ở đây chỉ để giao diện mờ nút và nói rõ lý do trước khi gọi.
 */
import type { VnCastMember, VnLintIssueV2, VnNodeV2, VoiceProfile } from '../types';

type CastRef = Pick<VnCastMember, 'id' | 'voice_profile_id'>;
type ProfileRef = Pick<VoiceProfile, 'id' | 'cast_id' | 'status'>;
type LineRef = Pick<VnNodeV2, 'id' | 'speaker_id' | 'text_vi' | 'status' | 'voice_scene_id' | 'legacy_voice_path'>;

/** Giống `speaker_profile` ở lõi: hồ sơ anh gán trong dàn nhân vật, không thì hồ sơ đã khóa, không thì hồ sơ bất kỳ của nhân vật. */
export function speakerProfile<P extends ProfileRef>(cast: CastRef[], profiles: P[], castId: string): P | null {
	const pinned = cast.find((c) => c.id === castId)?.voice_profile_id;
	if (pinned) return profiles.find((p) => p.id === pinned) ?? null;
	const mine = profiles.filter((p) => p.cast_id === castId);
	return mine.find((p) => p.status === 'khoa') ?? mine[0] ?? null;
}

/** Lý do câu chưa lồng được (null = lồng được). */
export function lineVoiceBlock(n: LineRef, cast: CastRef[], profiles: ProfileRef[]): string | null {
	if (n.status === 'khoa') return 'Câu đang khóa, mở khóa rồi mới lồng lại.';
	if (!n.text_vi.trim()) return 'Câu chưa có chữ.';
	if (!n.speaker_id) return 'Câu dẫn cảnh chưa có người nói.';
	const p = speakerProfile(cast, profiles, n.speaker_id);
	if (!p) return `${n.speaker_id} chưa có hồ sơ giọng.`;
	if (p.status !== 'khoa') return `Hồ sơ ${p.id} chưa chốt (khóa trong Phòng giọng).`;
	return null;
}

/** Nút "Lồng cả tập": câu có chữ mà chưa có giọng hoặc giọng lỗi thời; câu không lồng được thì vào `skipped` kèm lý do. */
export function voiceableLines(
	ep: { nodes: LineRef[] },
	cast: CastRef[],
	profiles: ProfileRef[],
	issues: VnLintIssueV2[]
): { ids: string[]; skipped: { id: string; reason: string }[] } {
	const ids: string[] = [];
	const skipped: { id: string; reason: string }[] = [];
	for (const n of ep.nodes) {
		if (!n.text_vi.trim()) continue;
		// cùng quy ước với `voiceState` ở studio.ts: lỗi thời lấy từ kiểm tuyến; giọng v1 cũ giữ nguyên
		const stale = Boolean(n.voice_scene_id) && issues.some((i) => i.code === 'voice_stale' && i.node_id === n.id);
		const none = !n.voice_scene_id && !n.legacy_voice_path;
		if (!stale && !none) continue;
		const why = lineVoiceBlock(n, cast, profiles);
		if (why) skipped.push({ id: n.id, reason: why });
		else ids.push(n.id);
	}
	return { ids, skipped };
}

export function blankProfile(castId: string): VoiceProfile {
	return { id: `vp_${castId}`, cast_id: castId, ref_scene_id: '', ref_text: '', params: { speed: 1, seed: 0, extra: {} }, status: 'nhap' };
}

type VoiceFields = Pick<VnNodeV2, 'voice_scene_id' | 'voice_text_hash' | 'status'>;

/** Job lồng tiếng xong khi anh đang sửa dở đúng câu đó: giữ chữ đang sửa, nhưng lấy giọng + trạng thái mới trên đĩa,
 *  để bấm "Lưu câu" không ghi đè mất giọng vừa gắn. */
export function keepDraftAfterVoice<T extends VoiceFields>(draft: T, disk: VoiceFields | undefined): T {
	if (!disk) return draft;
	return { ...draft, voice_scene_id: disk.voice_scene_id, voice_text_hash: disk.voice_text_hash, status: disk.status };
}
