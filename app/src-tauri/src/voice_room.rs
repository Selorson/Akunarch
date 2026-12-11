//! Phòng giọng (Đợt 5 · GĐ3): hồ sơ giọng OmniVoice cho từng nhân vật, lưu `projects/<bộ>/vn/voices.json`.
//! Luật khóa giống Kho cảnh: AI không đổi trạng thái, không sửa hồ sơ `khoa`; sửa hồ sơ `duyet` thì về `nhap`.

use crate::projects::sanitize_project_slug;
use crate::scene_library::{ensure_editable, log_edit, next_status_after_edit, scene_get, Actor, ReviewStatus, SceneKind};
use crate::vn_v2::{series_dir, write_json_atomic};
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
}
