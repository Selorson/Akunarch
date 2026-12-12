//! Phòng giọng (Đợt 5 · GĐ3): hồ sơ giọng OmniVoice cho từng nhân vật, lưu `projects/<bộ>/vn/voices.json`.
//! Luật khóa giống Kho cảnh: AI không đổi trạng thái, không sửa hồ sơ `khoa`; sửa hồ sơ `duyet` thì về `nhap`.

use crate::projects::sanitize_project_slug;
use crate::scene_library::{
    ensure_editable, log_edit, next_status_after_edit, parse_actor, scene_get, scene_import, Actor, ReviewStatus, SceneImportInput, SceneItem, SceneKind,
};
use crate::vn_v2::{episode_get, node_set_voice, series_dir, series_get, text_hash, write_json_atomic, VnEpisodeV2, VnSeries};
use rusqlite::Connection;
use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};
use std::sync::Mutex;

static VOICES_WRITE_LOCK: Mutex<()> = Mutex::new(());

/// Thông số gửi OmniVoice. `speed` → `generate(speed=…)`, `seed` → `torch.manual_seed` trước khi sinh
/// (OmniVoice không có tham số seed); trường khác của `generate()` (num_step, guidance_scale, instruct…) để trong `extra`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VoiceParams {
    pub speed: f32,
    pub seed: i64,
    pub extra: serde_json::Map<String, serde_json::Value>,
}

impl Default for VoiceParams {
    fn default() -> Self {
        Self { speed: 1.0, seed: 0, extra: serde_json::Map::new() }
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VoiceProfile {
    pub id: String,
    pub cast_id: String,
    /// Mục Kho cảnh loại `voice`: đoạn giọng mẫu anh nạp.
    pub ref_scene_id: String,
    /// Lời của đoạn giọng mẫu (OmniVoice `ref_text`).
    pub ref_text: String,
    pub params: VoiceParams,
    pub status: ReviewStatus,
}

impl Default for VoiceProfile {
    fn default() -> Self {
        Self {
            id: String::new(),
            cast_id: String::new(),
            ref_scene_id: String::new(),
            ref_text: String::new(),
            params: VoiceParams::default(),
            status: ReviewStatus::Nhap,
        }
    }
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
#[serde(default)]
struct VoicesFile {
    profiles: Vec<VoiceProfile>,
}

fn voices_file(projects_root: &Path, series: &str) -> Result<PathBuf, String> {
    Ok(series_dir(projects_root, series)?.join("voices.json"))
}

pub fn profiles_get(projects_root: &Path, series: &str) -> Result<Vec<VoiceProfile>, String> {
    let file = voices_file(projects_root, series)?;
    if !file.is_file() {
        return Ok(Vec::new());
    }
    let raw = std::fs::read_to_string(&file).map_err(|e| format!("Không đọc được {}: {e}", file.display()))?;
    let doc: VoicesFile = serde_json::from_str(&raw).map_err(|e| format!("voices.json hỏng ({}): {e}", file.display()))?;
    Ok(doc.profiles)
}

fn validate(conn: &Connection, p: &mut VoiceProfile) -> Result<(), String> {
    p.cast_id = p.cast_id.trim().to_string();
    if p.cast_id.is_empty() {
        return Err("Hồ sơ giọng thiếu nhân vật (cast_id).".into());
    }
    if p.id.trim().is_empty() {
        p.id = format!("vp_{}", p.cast_id);
    }
    // id còn dùng đặt tên tệp nghe thử nên chỉ nhận chữ thường, số, `_`, `-`
    if !p.id.chars().all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '_' || c == '-') {
        return Err(format!("Mã hồ sơ giọng '{}' chỉ được chứa chữ thường, số, '_' hoặc '-'.", p.id));
    }
    if !(p.params.speed.is_finite() && p.params.speed > 0.0 && p.params.speed <= 4.0) {
        return Err(format!("tốc độ đọc {} không hợp lệ (nhận 0 < speed ≤ 4).", p.params.speed));
    }
    let ref_id = p.ref_scene_id.trim();
    if ref_id.is_empty() {
        return Err("Hồ sơ giọng cần một đoạn giọng mẫu trong Kho cảnh (ref_scene_id).".into());
    }
    let item = scene_get(conn, ref_id)?.ok_or_else(|| format!("Không có mục kho '{ref_id}' làm giọng mẫu."))?;
    if item.kind != SceneKind::Voice {
        return Err(format!("Mục kho '{ref_id}' là loại '{}', giọng mẫu phải là loại 'voice'.", item.kind.as_str()));
    }
    Ok(())
}

pub fn profile_save(conn: &Connection, projects_root: &Path, series: &str, mut profile: VoiceProfile, actor: &Actor) -> Result<VoiceProfile, String> {
    let _g = VOICES_WRITE_LOCK.lock().unwrap_or_else(|e| e.into_inner());
    let series = sanitize_project_slug(series)?;
    validate(conn, &mut profile)?;
    let mut all = profiles_get(projects_root, &series)?;
    let idx = all.iter().position(|p| p.id == profile.id);
    if let Actor::Mcp(_) = actor {
        match idx.map(|i| &all[i]) {
            None => profile.status = ReviewStatus::Nhap,
            Some(old) => {
                profile.status = old.status;
                if profile != *old {
                    ensure_editable(old.status, actor)?;
                    profile.status = next_status_after_edit(old.status, actor);
                }
            }
        }
    }
    match idx {
        Some(i) => all[i] = profile.clone(),
        None => all.push(profile.clone()),
    }
    write_json_atomic(&voices_file(projects_root, &series)?, &VoicesFile { profiles: all })?;
    log_edit(conn, actor, &format!("voice:{series}/{}", profile.id), "profile_save", profile.status.as_str())?;
    Ok(profile)
}

// ---------------- Lồng tiếng qua GpuJobQueue (worker `tts`, mode `tts_omnivoice`) ----------------

pub const VOICE_MODE: &str = "tts_omnivoice";
pub const VOICE_SOURCE_APP: &str = "akunarch-voice";

/// Hồ sơ dùng cho người nói: `cast.voice_profile_id` nếu anh đã gán, không thì hồ sơ đã khóa của nhân vật đó.
/// Chỉ trả hồ sơ `khoa`: AI và nút lồng chỉ được dùng giọng anh đã chốt.
fn speaker_profile<'a>(series: &VnSeries, profiles: &'a [VoiceProfile], cast_id: &str) -> Result<&'a VoiceProfile, String> {
    let pinned = series
        .cast
        .iter()
        .find(|c| c.id == cast_id)
        .and_then(|c| c.voice_profile_id.as_deref())
        .filter(|s| !s.is_empty());
    let found = match pinned {
        Some(pid) => profiles.iter().find(|p| p.id == pid),
        None => profiles
            .iter()
            .find(|p| p.cast_id == cast_id && p.status == ReviewStatus::Khoa)
            .or_else(|| profiles.iter().find(|p| p.cast_id == cast_id)),
    };
    let p = found.ok_or_else(|| format!("nhân vật '{cast_id}' chưa có hồ sơ giọng."))?;
    if p.status != ReviewStatus::Khoa {
        return Err(format!("hồ sơ giọng '{}' của '{cast_id}' chưa chốt; anh khóa nó trong Phòng giọng rồi mới lồng.", p.id));
    }
    Ok(p)
}

fn check_line<'a>(series: &VnSeries, profiles: &'a [VoiceProfile], ep: &VnEpisodeV2, node_id: &str) -> Result<&'a VoiceProfile, String> {
    let n = ep
        .nodes
        .iter()
        .find(|n| n.id == node_id)
        .ok_or_else(|| format!("Không có câu '{node_id}' trong tập '{}'.", ep.slug))?;
    if n.status == ReviewStatus::Khoa {
        return Err(format!("Câu {node_id} đang khóa, anh mở khóa rồi mới lồng lại được."));
    }
    if n.text_vi.trim().is_empty() {
        return Err(format!("Câu {node_id} chưa có chữ để lồng."));
    }
    if n.speaker_id.trim().is_empty() {
        return Err(format!("Câu {node_id} chưa có người nói nên không biết dùng giọng ai."));
    }
    speaker_profile(series, profiles, &n.speaker_id).map_err(|e| format!("Câu {node_id}: {e}"))
}

/// Kiểm hết các câu trước (lỗi một câu thì không xếp câu nào), rồi xếp mỗi câu một job.
/// Payload chỉ mang mã: đường giọng mẫu, chữ và thông số worker tự tra lại lúc chạy (`voice_job_spec`).
/// `retake` (nút "Làm lại") cộng vào seed của hồ sơ để ra bản đọc khác; 0 = đúng seed đã chốt.
pub fn voice_enqueue_lines(
    projects_root: &Path,
    series: &str,
    slug: &str,
    node_ids: &[String],
    retake: i64,
    actor: &Actor,
    enqueue: &mut dyn FnMut(serde_json::Value) -> Result<i64, String>,
) -> Result<Vec<String>, String> {
    let mut ids: Vec<&str> = Vec::new();
    for id in node_ids.iter().map(|s| s.trim()).filter(|s| !s.is_empty()) {
        if !ids.contains(&id) {
            ids.push(id);
        }
    }
    if ids.is_empty() {
        return Err("Chưa chọn câu nào để lồng.".into());
    }
    let s = series_get(projects_root, series)?;
    let profiles = profiles_get(projects_root, &s.slug)?;
    let ep = episode_get(projects_root, &s.slug, slug)?;
    for id in &ids {
        check_line(&s, &profiles, &ep, id)?;
    }
    ids.into_iter()
        .map(|id| {
            enqueue(serde_json::json!({
                "mode": VOICE_MODE,
                "series": ep.series_slug,
                "slug": ep.slug,
                "node_id": id,
                "retake": retake,
                "actor": actor.label(),
            }))
            .map(|job| job.to_string())
        })
        .collect()
}

/// Nút "Nghe thử" của Phòng giọng: lồng 1 câu mẫu bằng hồ sơ đang chỉnh (chưa cần khóa), không gắn vào câu nào.
pub fn plan_preview_job(projects_root: &Path, series: &str, profile_id: &str, text: &str) -> Result<serde_json::Value, String> {
    let series = sanitize_project_slug(series)?;
    if text.trim().is_empty() {
        return Err("Chưa có câu mẫu để nghe thử.".into());
    }
    if !profiles_get(projects_root, &series)?.iter().any(|p| p.id == profile_id) {
        return Err(format!("Không có hồ sơ giọng '{profile_id}'; anh lưu hồ sơ trước khi nghe thử."));
    }
    Ok(serde_json::json!({ "mode": VOICE_MODE, "series": series, "profile_id": profile_id, "text": text.trim(), "actor": "app" }))
}

#[derive(Debug, Clone, PartialEq)]
pub struct VoiceLink {
    pub series: String,
    pub slug: String,
    pub node_id: String,
    pub cast_id: String,
    pub chapter: u32,
    pub actor: String,
}

/// Việc cụ thể cho worker, tra lại từ đĩa lúc job chạy (hồ sơ có thể đã đổi từ lúc xếp hàng).
#[derive(Debug, Clone)]
pub struct VoiceJobSpec {
    pub text: String,
    pub ref_audio: String,
    pub ref_text: String,
    pub params: VoiceParams,
    pub out_wav: PathBuf,
    /// `None` = nghe thử.
    pub link: Option<VoiceLink>,
}

fn payload_str<'a>(payload: &'a serde_json::Value, key: &str) -> Option<&'a str> {
    payload.get(key).and_then(|v| v.as_str()).map(str::trim).filter(|s| !s.is_empty())
}

pub fn voice_job_spec(conn: &Connection, projects_root: &Path, payload: &serde_json::Value) -> Result<VoiceJobSpec, String> {
    let series = sanitize_project_slug(payload_str(payload, "series").ok_or("Job lồng tiếng thiếu 'series'.")?)?;
    let profiles = profiles_get(projects_root, &series)?;
    let stamp = chrono::Local::now().format("%Y%m%d-%H%M%S-%3f");
    let dir = series_dir(projects_root, &series)?;
    let (profile, text, out_wav, link) = match payload_str(payload, "node_id") {
        Some(node_id) => {
            let slug = payload_str(payload, "slug").ok_or("Job lồng tiếng thiếu 'slug'.")?;
            let s = series_get(projects_root, &series)?;
            let ep = episode_get(projects_root, &series, slug)?;
            // kiểm lại lúc chạy: job có thể xếp tay qua gpu_enqueue, hoặc anh đã khóa câu / mở khóa hồ sơ trong lúc chờ
            let profile = check_line(&s, &profiles, &ep, node_id)?.clone();
            let n = ep.nodes.iter().find(|n| n.id == node_id).expect("check_line vừa thấy câu này");
            let link = VoiceLink {
                series: ep.series_slug.clone(),
                slug: ep.slug.clone(),
                node_id: node_id.into(),
                cast_id: n.speaker_id.clone(),
                chapter: ep.chapter,
                actor: payload_str(payload, "actor").unwrap_or("app").into(),
            };
            (profile, n.text_vi.clone(), dir.join("voices_tmp").join(format!("line-{stamp}.wav")), Some(link))
        }
        None => {
            let pid = payload_str(payload, "profile_id").ok_or("Job lồng tiếng thiếu 'node_id' (hoặc 'profile_id' khi nghe thử).")?;
            let profile = profiles.iter().find(|p| p.id == pid).cloned().ok_or_else(|| format!("Không có hồ sơ giọng '{pid}'."))?;
            let text = payload_str(payload, "text").ok_or("Chưa có câu mẫu để nghe thử.")?.to_string();
            let out = dir.join("voice_tests").join(format!("{}-{stamp}.wav", profile.id));
            (profile, text, out, None)
        }
    };
    let item = scene_get(conn, &profile.ref_scene_id)?
        .ok_or_else(|| format!("Giọng mẫu '{}' của hồ sơ '{}' không còn trong Kho cảnh.", profile.ref_scene_id, profile.id))?;
    if item.kind != SceneKind::Voice || !Path::new(&item.file_path).is_file() {
        return Err(format!("Không thấy tệp giọng mẫu của hồ sơ '{}': {}", profile.id, item.file_path));
    }
    let mut params = profile.params;
    params.seed = params.seed.wrapping_add(payload.get("retake").and_then(|v| v.as_i64()).unwrap_or(0));
    Ok(VoiceJobSpec { text, ref_audio: item.file_path, ref_text: profile.ref_text, params, out_wav, link })
}

/// Một mục `--batch-json` cho `synthesize_local_tts.py --engine omnivoice`.
pub fn batch_item(spec: &VoiceJobSpec) -> serde_json::Value {
    serde_json::json!({
        "id": spec.link.as_ref().map(|l| l.node_id.as_str()).unwrap_or("nghe-thu"),
        "lang": "vi",
        "text": spec.text.trim(),
        "ref_audio": spec.ref_audio,
        "ref_text": spec.ref_text,
        "speed": spec.params.speed,
        "seed": spec.params.seed,
        "extra": spec.params.extra,
        "out_path": spec.out_wav.to_string_lossy(),
    })
}

/// Độ dài tệp WAV từ header (OmniVoice ghi RIFF PCM chuẩn); tệp lạ thì `None`, không chặn việc nhập kho.
fn wav_duration_sec(path: &Path) -> Option<f64> {
    let b = std::fs::read(path).ok()?;
    if b.len() < 12 || &b[0..4] != b"RIFF" || &b[8..12] != b"WAVE" {
        return None;
    }
    let u32_at = |i: usize| b.get(i..i + 4).map(|s| u32::from_le_bytes([s[0], s[1], s[2], s[3]]));
    let (mut at, mut byte_rate) = (12usize, 0u32);
    while at + 8 <= b.len() {
        let size = u32_at(at + 4)? as usize;
        let body = at + 8;
        match &b[at..at + 4] {
            b"fmt " => byte_rate = u32_at(body + 8)?,
            // Có bộ ghi để cỡ `data` = 0xFFFFFFFF khi ghi luồng → lấy phần thật có trong tệp.
            b"data" => return (byte_rate > 0).then(|| size.min(b.len() - body) as f64 / byte_rate as f64),
            _ => {}
        }
        at = body + size + (size & 1);
    }
    None
}

/// Job xong: nhập tệp vào Kho cảnh (`voice`, nguồn `akunarch-voice`) rồi gắn vào câu kèm sha256 của đúng chữ đã lồng.
pub fn apply_voice_job_result(conn: &Connection, library_root: &Path, projects_root: &Path, spec: &VoiceJobSpec) -> Result<SceneItem, String> {
    let link = spec.link.as_ref().ok_or("Job nghe thử không gắn vào câu nào.")?;
    if !spec.out_wav.is_file() {
        return Err(format!("OmniVoice không tạo ra tệp {}.", spec.out_wav.display()));
    }
    let actor = parse_actor(Some(&link.actor));
    let input = SceneImportInput {
        kind: Some(SceneKind::Voice),
        title: Some(format!("{} · {} · {}", link.slug, link.node_id, link.cast_id)),
        chapter: Some(link.chapter).filter(|c| *c > 0),
        characters: vec![link.cast_id.clone()],
        tags: vec![format!("vn:{}/{}", link.series, link.slug), format!("cau:{}", link.node_id)],
        duration_sec: wav_duration_sec(&spec.out_wav),
        source_app: Some(VOICE_SOURCE_APP.into()),
    };
    let item = scene_import(conn, library_root, &spec.out_wav, input, &actor)?;
    let _ = std::fs::remove_file(&spec.out_wav);
    node_set_voice(conn, projects_root, &link.series, &link.slug, &link.node_id, &item.id, &text_hash(&spec.text), &actor)?;
    Ok(item)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::scene_library::{scene_import, Actor, ReviewStatus, SceneImportInput, SceneKind, LOCKED_MSG};
    use rusqlite::Connection;
    use std::path::{Path, PathBuf};

    fn mem() -> Connection {
        let c = Connection::open_in_memory().unwrap();
        crate::db::init_schema(&c).unwrap();
        c
    }

    fn tmp(tag: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("akunarch_voice_{tag}_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    fn mcp() -> Actor {
        Actor::Mcp("claude".into())
    }

    /// Tệp .wav PCM16 mono 24 kHz câm, đủ để nhập kho.
    pub(crate) fn write_wav(path: &Path, samples: u32) {
        let data = samples * 2;
        let mut b = Vec::new();
        b.extend_from_slice(b"RIFF");
        b.extend_from_slice(&(36 + data).to_le_bytes());
        b.extend_from_slice(b"WAVEfmt ");
        b.extend_from_slice(&16u32.to_le_bytes());
        b.extend_from_slice(&1u16.to_le_bytes());
        b.extend_from_slice(&1u16.to_le_bytes());
        b.extend_from_slice(&24000u32.to_le_bytes());
        b.extend_from_slice(&48000u32.to_le_bytes());
        b.extend_from_slice(&2u16.to_le_bytes());
        b.extend_from_slice(&16u16.to_le_bytes());
        b.extend_from_slice(b"data");
        b.extend_from_slice(&data.to_le_bytes());
        b.resize(b.len() + data as usize, 0);
        std::fs::write(path, b).unwrap();
    }

    fn ref_item(conn: &Connection, lib: &Path, kind: SceneKind, tag: &str) -> String {
        let src = lib.parent().unwrap().join(format!("{tag}.{}", if kind == SceneKind::Voice { "wav" } else { "png" }));
        if kind == SceneKind::Voice {
            write_wav(&src, 2400 + tag.len() as u32);
        } else {
            std::fs::write(&src, tag.as_bytes()).unwrap();
        }
        let input = SceneImportInput { kind: Some(kind), ..Default::default() };
        scene_import(conn, lib, &src, input, &Actor::App).unwrap().id
    }

    fn profile(cast: &str, ref_id: &str) -> VoiceProfile {
        VoiceProfile {
            id: format!("vp_{cast}"),
            cast_id: cast.into(),
            ref_scene_id: ref_id.into(),
            ref_text: "Gió lạnh thổi qua sân tháp.".into(),
            ..Default::default()
        }
    }

    #[test]
    fn profile_lock_rules() {
        let conn = mem();
        let dir = tmp("lock");
        let (lib, root) = (dir.join("library"), dir.join("projects"));
        let r = ref_item(&conn, &lib, SceneKind::Voice, "pha-mau");

        // AI tạo mới: luôn nhap dù gửi kèm khoa
        let p = VoiceProfile { status: ReviewStatus::Khoa, ..profile("pha", &r) };
        let saved = profile_save(&conn, &root, "akunalia", p.clone(), &mcp()).unwrap();
        assert_eq!(saved.status, ReviewStatus::Nhap);

        // AI không tự đổi trạng thái
        let again = profile_save(&conn, &root, "akunalia", VoiceProfile { status: ReviewStatus::Duyet, ..saved.clone() }, &mcp()).unwrap();
        assert_eq!(again.status, ReviewStatus::Nhap);

        // anh chốt trong app → AI sửa bị từ chối, tệp không đổi
        let locked = profile_save(&conn, &root, "akunalia", VoiceProfile { status: ReviewStatus::Khoa, ..saved.clone() }, &Actor::App).unwrap();
        assert_eq!(locked.status, ReviewStatus::Khoa);
        let mut edit = locked.clone();
        edit.params.speed = 1.2;
        assert_eq!(profile_save(&conn, &root, "akunalia", edit.clone(), &mcp()).unwrap_err(), LOCKED_MSG);
        assert_eq!(profiles_get(&root, "akunalia").unwrap()[0].params.speed, 1.0);

        // anh mở khóa về duyet → AI sửa được, hồ sơ về nhap
        profile_save(&conn, &root, "akunalia", VoiceProfile { status: ReviewStatus::Duyet, ..locked }, &Actor::App).unwrap();
        let after = profile_save(&conn, &root, "akunalia", edit, &mcp()).unwrap();
        assert_eq!(after.status, ReviewStatus::Nhap);
        assert_eq!(after.params.speed, 1.2);

        // trường lạ trong params.extra giữ nguyên qua lưu/đọc
        let mut extra = after.clone();
        extra.params.extra.insert("num_step".into(), serde_json::json!(32));
        profile_save(&conn, &root, "akunalia", extra, &Actor::App).unwrap();
        let all = profiles_get(&root, "akunalia").unwrap();
        assert_eq!(all.len(), 1);
        assert_eq!(all[0].params.extra["num_step"], 32);

        let logged: i64 = conn
            .query_row("SELECT COUNT(*) FROM edit_log WHERE target LIKE 'voice:akunalia/%'", [], |r| r.get(0))
            .unwrap();
        assert_eq!(logged, 6);
    }

    #[test]
    fn profile_requires_ref_voice_item() {
        let conn = mem();
        let dir = tmp("ref");
        let (lib, root) = (dir.join("library"), dir.join("projects"));
        let still = ref_item(&conn, &lib, SceneKind::Still, "anh-nen");
        let voice = ref_item(&conn, &lib, SceneKind::Voice, "pha-mau");

        let missing = profile_save(&conn, &root, "akunalia", profile("pha", "sc_khongco"), &Actor::App).unwrap_err();
        assert!(missing.contains("sc_khongco"), "{missing}");
        let wrong = profile_save(&conn, &root, "akunalia", profile("pha", &still), &Actor::App).unwrap_err();
        assert!(wrong.contains("voice"), "{wrong}");
        let empty = profile_save(&conn, &root, "akunalia", profile("pha", ""), &Actor::App).unwrap_err();
        assert!(empty.contains("giọng mẫu"), "{empty}");
        assert!(profiles_get(&root, "akunalia").unwrap().is_empty());

        let ok = profile_save(&conn, &root, "akunalia", profile("pha", &voice), &Actor::App).unwrap();
        assert_eq!(ok.ref_scene_id, voice);
    }

    #[test]
    fn profile_rejects_bad_speed_and_empty_cast() {
        let conn = mem();
        let dir = tmp("bad");
        let (lib, root) = (dir.join("library"), dir.join("projects"));
        let voice = ref_item(&conn, &lib, SceneKind::Voice, "pha-mau");
        let mut p = profile("pha", &voice);
        p.params.speed = 0.0;
        assert!(profile_save(&conn, &root, "akunalia", p, &Actor::App).unwrap_err().contains("tốc độ"));
        let mut p = profile("", &voice);
        p.id = String::new();
        assert!(profile_save(&conn, &root, "akunalia", p, &Actor::App).is_err());
        // id bỏ trống thì đặt theo nhân vật
        let mut p = profile("pha", &voice);
        p.id = String::new();
        assert_eq!(profile_save(&conn, &root, "akunalia", p, &Actor::App).unwrap().id, "vp_pha");
    }

    // ---------------- Task 3.2: lồng tiếng ----------------

    use crate::vn_v2::{default_series, episode_get, episode_save, node_upsert, series_save, text_hash, VnEpisodeV2, VnNodeV2};

    struct Fx {
        conn: Connection,
        lib: PathBuf,
        root: PathBuf,
    }

    /// Bộ `akunalia`, tập `tap-mau` chương 6: n1 Pha (duyet), n2 Fiora, n3 Pha (khoa); hồ sơ Pha theo `pha_status`.
    fn fixture(tag: &str, pha_status: ReviewStatus) -> Fx {
        let conn = mem();
        let dir = tmp(tag);
        let (lib, root) = (dir.join("library"), dir.join("projects"));
        series_save(&conn, &root, default_series("akunalia", "Akunalia"), &Actor::App).unwrap();
        let line = |id: &str, who: &str, text: &str, st: ReviewStatus| VnNodeV2 {
            id: id.into(),
            speaker_id: who.into(),
            text_vi: text.into(),
            status: st,
            ..Default::default()
        };
        let ep = VnEpisodeV2 {
            slug: "tap-mau".into(),
            chapter: 6,
            entry_node_id: "n1".into(),
            nodes: vec![
                line("n1", "pha", "Anh đi hông?", ReviewStatus::Duyet),
                line("n2", "fiora", "Đi chớ.", ReviewStatus::Nhap),
                line("n3", "pha", "Vậy đi.", ReviewStatus::Khoa),
            ],
            ..Default::default()
        };
        episode_save(&conn, &root, "akunalia", ep, &Actor::App).unwrap();
        let r = ref_item(&conn, &lib, SceneKind::Voice, &format!("pha-mau-{tag}"));
        let p = VoiceProfile { status: pha_status, ..profile("pha", &r) };
        profile_save(&conn, &root, "akunalia", p, &Actor::App).unwrap();
        Fx { conn, lib, root }
    }

    fn enqueue_ok(fx: &Fx, ids: &[&str], actor: &Actor) -> Result<(Vec<String>, Vec<serde_json::Value>), String> {
        enqueue_retake(fx, ids, 0, actor)
    }

    fn enqueue_retake(fx: &Fx, ids: &[&str], retake: i64, actor: &Actor) -> Result<(Vec<String>, Vec<serde_json::Value>), String> {
        let mut sent = Vec::new();
        let ids: Vec<String> = ids.iter().map(|s| s.to_string()).collect();
        let jobs = voice_enqueue_lines(&fx.root, "akunalia", "tap-mau", &ids, retake, actor, &mut |payload| {
            sent.push(payload);
            Ok(100 + sent.len() as i64)
        })?;
        Ok((jobs, sent))
    }

    #[test]
    fn enqueue_refuses_unlocked_profile() {
        let fx = fixture("enq_nhap", ReviewStatus::Duyet);
        let err = enqueue_ok(&fx, &["n1"], &mcp()).unwrap_err();
        assert!(err.contains("chưa chốt"), "{err}");
        // Fiora chưa có hồ sơ giọng nào
        let fx = fixture("enq_khoa", ReviewStatus::Khoa);
        let err = enqueue_ok(&fx, &["n1", "n2"], &mcp()).unwrap_err();
        assert!(err.contains("n2") && err.contains("fiora"), "{err}");
        // câu khóa bị từ chối; gặp lỗi thì không xếp câu nào
        let err = enqueue_ok(&fx, &["n1", "n3"], &Actor::App).unwrap_err();
        assert!(err.contains("n3") && err.contains("khóa"), "{err}");
        let err = enqueue_ok(&fx, &["n9"], &Actor::App).unwrap_err();
        assert!(err.contains("n9"), "{err}");
        assert!(enqueue_ok(&fx, &[], &Actor::App).is_err());

        let (jobs, sent) = enqueue_ok(&fx, &["n1"], &mcp()).unwrap();
        assert_eq!(jobs, vec!["101".to_string()]);
        assert_eq!(sent[0]["mode"], VOICE_MODE);
        assert_eq!(sent[0]["node_id"], "n1");
        assert_eq!(sent[0]["actor"], "mcp:claude");
        // payload không mang đường dẫn: worker tự tra lại lúc chạy
        assert!(sent[0].get("ref_audio").is_none() && sent[0].get("out_path").is_none());
    }

    #[test]
    fn wav_duration_reads_header_and_ignores_junk() {
        let dir = std::env::temp_dir().join(format!("akn_wavdur_{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let ok = dir.join("a.wav");
        write_wav(&ok, 36000);
        assert_eq!(wav_duration_sec(&ok), Some(1.5));
        let junk = dir.join("b.wav");
        std::fs::write(&junk, b"not a wav file at all").unwrap();
        assert_eq!(wav_duration_sec(&junk), None);
        std::fs::write(&junk, b"RIFF\0\0\0\0WAVEdata").unwrap();
        assert_eq!(wav_duration_sec(&junk), None, "header cụt");
        assert_eq!(wav_duration_sec(&dir.join("khong-co.wav")), None);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn job_done_links_voice_and_hash() {
        let fx = fixture("done", ReviewStatus::Khoa);
        let (_, sent) = enqueue_ok(&fx, &["n1"], &mcp()).unwrap();
        let spec = voice_job_spec(&fx.conn, &fx.root, &sent[0]).unwrap();
        assert_eq!(spec.text, "Anh đi hông?");
        assert_eq!(spec.ref_text, "Gió lạnh thổi qua sân tháp.");
        assert!(Path::new(&spec.ref_audio).is_file());
        assert!(spec.link.is_some());

        // giả worker OmniVoice: ghi tệp .wav mẫu vào chỗ spec chỉ định
        std::fs::create_dir_all(spec.out_wav.parent().unwrap()).unwrap();
        write_wav(&spec.out_wav, 24000);
        let item = apply_voice_job_result(&fx.conn, &fx.lib, &fx.root, &spec).unwrap();
        assert_eq!(item.kind, SceneKind::Voice);
        assert_eq!(item.source_app, VOICE_SOURCE_APP);
        assert_eq!(item.chapter, Some(6));
        assert_eq!(item.characters, vec!["pha".to_string()]);
        assert_eq!(item.duration_sec, Some(1.0), "24000 mẫu ở 24 kHz");
        assert!(Path::new(&item.file_path).starts_with(&fx.lib));
        assert!(!spec.out_wav.exists(), "tệp tạm phải dọn sau khi nhập kho");

        let ep = episode_get(&fx.root, "akunalia", "tap-mau").unwrap();
        let n1 = ep.nodes.iter().find(|n| n.id == "n1").unwrap();
        assert_eq!(n1.voice_scene_id.as_deref(), Some(item.id.as_str()));
        assert_eq!(n1.voice_text_hash.as_deref(), Some(text_hash("Anh đi hông?").as_str()));
        // giọng mới cần anh nghe lại: câu đã duyệt về nháp
        assert_eq!(n1.status, ReviewStatus::Nhap);
    }

    #[test]
    fn job_revalidates_when_it_runs() {
        let fx = fixture("reval", ReviewStatus::Khoa);
        let (_, sent) = enqueue_ok(&fx, &["n1"], &mcp()).unwrap();
        // anh mở khóa hồ sơ trong lúc job còn chờ → job từ chối, không lồng bằng giọng chưa chốt
        let mut p = profiles_get(&fx.root, "akunalia").unwrap().remove(0);
        p.status = ReviewStatus::Duyet;
        profile_save(&fx.conn, &fx.root, "akunalia", p, &Actor::App).unwrap();
        assert!(voice_job_spec(&fx.conn, &fx.root, &sent[0]).unwrap_err().contains("chưa chốt"));
        // job xếp tay (gpu_enqueue) cho câu khóa cũng bị chặn
        let forged = serde_json::json!({ "mode": VOICE_MODE, "series": "akunalia", "slug": "tap-mau", "node_id": "n3", "actor": "app" });
        assert!(voice_job_spec(&fx.conn, &fx.root, &forged).unwrap_err().contains("khóa"));
    }

    #[test]
    fn retake_shifts_seed() {
        let fx = fixture("retake", ReviewStatus::Khoa);
        let (_, first) = enqueue_ok(&fx, &["n1"], &Actor::App).unwrap();
        let (_, again) = enqueue_retake(&fx, &["n1"], 3, &Actor::App).unwrap();
        let base = voice_job_spec(&fx.conn, &fx.root, &first[0]).unwrap().params.seed;
        assert_eq!(voice_job_spec(&fx.conn, &fx.root, &again[0]).unwrap().params.seed, base + 3);
    }

    #[test]
    fn preview_job_is_not_linked() {
        let fx = fixture("preview", ReviewStatus::Nhap);
        let payload = plan_preview_job(&fx.root, "akunalia", "vp_pha", "Một hai ba.").unwrap();
        let spec = voice_job_spec(&fx.conn, &fx.root, &payload).unwrap();
        assert!(spec.link.is_none());
        assert_eq!(spec.text, "Một hai ba.");
        assert!(spec.out_wav.starts_with(fx.root.join("akunalia").join("vn").join("voice_tests")));
        assert!(plan_preview_job(&fx.root, "akunalia", "vp_khongco", "x").is_err());
        assert!(plan_preview_job(&fx.root, "akunalia", "vp_pha", "  ").is_err());
    }

    #[test]
    fn edit_after_voice_is_stale() {
        let fx = fixture("stale", ReviewStatus::Khoa);
        let (_, sent) = enqueue_ok(&fx, &["n1"], &Actor::App).unwrap();
        let spec = voice_job_spec(&fx.conn, &fx.root, &sent[0]).unwrap();
        std::fs::create_dir_all(spec.out_wav.parent().unwrap()).unwrap();
        write_wav(&spec.out_wav, 12000);
        apply_voice_job_result(&fx.conn, &fx.lib, &fx.root, &spec).unwrap();
        let stale = |fx: &Fx| {
            crate::vn_lint::lint_saved(&fx.conn, &fx.root, "akunalia", "tap-mau")
                .unwrap()
                .into_iter()
                .filter(|i| i.code == "voice_stale" && i.node_id.as_deref() == Some("n1"))
                .count()
        };
        assert_eq!(stale(&fx), 0);

        let mut n1 = episode_get(&fx.root, "akunalia", "tap-mau").unwrap().nodes.remove(0);
        n1.text_vi = "Anh có đi hông?".into();
        node_upsert(&fx.conn, &fx.root, "akunalia", "tap-mau", n1, &mcp()).unwrap();
        assert_eq!(stale(&fx), 1);
    }
}
