// Phòng giọng (Đợt 5 · GĐ3) — đi qua lệnh IPC voice_* của app. Luật (câu khóa, hồ sơ giọng chưa chốt)
// nằm ở lõi Rust (voice_room.rs) và còn kiểm lại lúc job chạy; ở đây chỉ bảo đảm lệnh ghi xưng là AI.
import { requireMcpActor } from './library.mjs';

export function voiceProfilesGet(s, series) {
	return s.invoke('voice_profiles_get', { series });
}

/** Chỉ xếp job `tts_omnivoice` vào GpuJobQueue (không tự chạy); trả mã job để theo dõi bằng gpu_wait. */
export async function voiceEnqueueLines(s, actor, series, slug, nodeIds) {
	const a = requireMcpActor(actor);
	if (!Array.isArray(nodeIds) || nodeIds.length === 0) throw new Error('Chưa chọn câu nào để lồng.');
	return s.invoke('voice_enqueue_lines', { series, slug, nodeIds, actor: a });
}
