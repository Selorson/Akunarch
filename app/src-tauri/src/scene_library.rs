//! Kho cảnh (Đợt 5–6): mục dùng chung cho VN và phim bộ. Luật khóa nằm ở đây để áp cho cả giao diện lẫn AI.
use chrono::Utc;
use rusqlite::{params, Connection, OptionalExtension, Row};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::io::Read;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

pub const LOCKED_MSG: &str = "Mục đang khóa, anh mở khóa trong app mới sửa được.";
pub const STATUS_DENIED_MSG: &str = "AI không được đổi trạng thái duyệt; anh duyệt/khóa trong app.";

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum SceneKind {
    Clip,
    Still,
    Manga,
    Voice,
    Bgm,
    Model3d,
    Overlay,
}

impl SceneKind {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Clip => "clip",
            Self::Still => "still",
            Self::Manga => "manga",
            Self::Voice => "voice",
            Self::Bgm => "bgm",
            Self::Model3d => "model3d",
            Self::Overlay => "overlay",
        }
    }
    pub fn parse(s: &str) -> Option<Self> {
        serde_json::from_value(serde_json::Value::String(s.to_string())).ok()
    }
    /// Đuôi tệp hợp lệ cho từng loại — chặn AI nộp nhầm tệp lạ vào kho.
    fn allowed_ext(self) -> &'static [&'static str] {
        match self {
            Self::Clip => &["mp4", "webm", "mov", "mkv"],
            Self::Still | Self::Manga => &["png", "jpg", "jpeg", "webp"],
            Self::Voice | Self::Bgm => &["wav", "mp3", "ogg", "opus", "flac", "m4a"],
            Self::Model3d => &["glb", "gltf"],
            Self::Overlay => &["png", "webp", "svg", "webm", "mov"],
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ReviewStatus {
    Nhap,
    Duyet,
    Khoa,
}

impl ReviewStatus {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Nhap => "nhap",
            Self::Duyet => "duyet",
            Self::Khoa => "khoa",
        }
    }
    pub fn parse(s: &str) -> Option<Self> {
        serde_json::from_value(serde_json::Value::String(s.to_string())).ok()
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Actor {
    App,
    Mcp(String),
}

impl Actor {
    pub fn label(&self) -> String {
        match self {
            Self::App => "app".into(),
            Self::Mcp(name) => format!("mcp:{name}"),
        }
    }
}

/// `None`/`"app"` → anh trong app; `"mcp:<tên>"` → AI; còn lại coi là AI lạ (`mcp:khac`), không bao giờ là `App`.
pub fn parse_actor(s: Option<&str>) -> Actor {
    match s.map(str::trim) {
        None | Some("app") => Actor::App,
        Some(v) => match v.strip_prefix("mcp:").map(str::trim).filter(|n| !n.is_empty()) {
            Some(name) => Actor::Mcp(name.to_lowercase()),
            None => Actor::Mcp("khac".into()),
        },
    }
}

pub fn ensure_editable(status: ReviewStatus, actor: &Actor) -> Result<(), String> {
    match (status, actor) {
        (ReviewStatus::Khoa, Actor::Mcp(_)) => Err(LOCKED_MSG.into()),
        _ => Ok(()),
    }
}

pub fn next_status_after_edit(status: ReviewStatus, actor: &Actor) -> ReviewStatus {
    match (status, actor) {
        (ReviewStatus::Duyet, Actor::Mcp(_)) => ReviewStatus::Nhap,
        _ => status,
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct SceneItem {
    pub id: String,
    pub kind: SceneKind,
    pub file_path: String,
    pub title: String,
    pub chapter: Option<u32>,
    pub characters: Vec<String>,
    pub tags: Vec<String>,
    pub duration_sec: Option<f64>,
    pub source_app: String,
    pub status: ReviewStatus,
    pub byte_size: u64,
    pub sha256: String,
    pub created_at: String,
    pub updated_at: String,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct SceneImportInput {
    pub kind: Option<SceneKind>,
    pub title: Option<String>,
    pub chapter: Option<u32>,
    pub characters: Vec<String>,
    pub tags: Vec<String>,
    pub duration_sec: Option<f64>,
    pub source_app: Option<String>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct SceneFilter {
    pub kind: Option<SceneKind>,
    pub chapter: Option<u32>,
    pub character: Option<String>,
    pub status: Option<ReviewStatus>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct SceneMetaPatch {
    pub title: Option<String>,
    pub chapter: Option<u32>,
    /// `chapter: None` nghĩa là giữ nguyên; muốn bỏ trống chương thì gửi cờ này.
    pub clear_chapter: bool,
    pub characters: Option<Vec<String>>,
    pub tags: Option<Vec<String>>,
}

/// `E:\Akunarch\library` (cạnh thư mục `projects`).
pub fn library_root() -> PathBuf {
    let projects = crate::db::akunarch_projects_root();
    projects.parent().map(|p| p.join("library")).unwrap_or_else(|| projects.join("library"))
}

const SELECT_COLS: &str = "id, kind, file_path, title, chapter, characters_json, tags_json, duration_sec, source_app, status, byte_size, sha256, created_at, updated_at";

fn row_to_item(r: &Row) -> rusqlite::Result<SceneItem> {
    let kind: String = r.get(1)?;
    let status: String = r.get(9)?;
    let chars: String = r.get(5)?;
    let tags: String = r.get(6)?;
    let bad = |col: usize, v: &str| {
        rusqlite::Error::FromSqlConversionFailure(col, rusqlite::types::Type::Text, format!("giá trị lạ '{v}'").into())
    };
    Ok(SceneItem {
        id: r.get(0)?,
        kind: SceneKind::parse(&kind).ok_or_else(|| bad(1, &kind))?,
        file_path: r.get(2)?,
        title: r.get(3)?,
        chapter: r.get::<_, Option<i64>>(4)?.map(|c| c as u32),
        characters: serde_json::from_str(&chars).unwrap_or_default(),
        tags: serde_json::from_str(&tags).unwrap_or_default(),
        duration_sec: r.get(7)?,
        source_app: r.get(8)?,
        status: ReviewStatus::parse(&status).ok_or_else(|| bad(9, &status))?,
        byte_size: r.get::<_, i64>(10)? as u64,
        sha256: r.get(11)?,
        created_at: r.get(12)?,
        updated_at: r.get(13)?,
    })
}

pub(crate) fn sha256_file(path: &Path) -> Result<(String, u64), String> {
    let mut f = std::fs::File::open(path).map_err(|e| format!("Không mở được {}: {e}", path.display()))?;
    let mut h = Sha256::new();
    let mut buf = vec![0u8; 1 << 20];
    let mut total = 0u64;
    loop {
        let n = f.read(&mut buf).map_err(|e| format!("Lỗi đọc {}: {e}", path.display()))?;
        if n == 0 {
            break;
        }
        total += n as u64;
        h.update(&buf[..n]);
    }
    Ok((format!("{:x}", h.finalize()), total))
}

fn new_id(seed: &str) -> String {
    static COUNTER: AtomicU64 = AtomicU64::new(0);
    let nanos = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_nanos())
        .unwrap_or(0);
    let n = COUNTER.fetch_add(1, Ordering::Relaxed);
    let digest = Sha256::digest(format!("{nanos}:{}:{n}:{seed}", std::process::id()).as_bytes());
    format!("sc_{}", &format!("{digest:x}")[..12])
}

pub fn scene_import(conn: &Connection, root: &Path, src: &Path, input: SceneImportInput, actor: &Actor) -> Result<SceneItem, String> {
    let kind = input.kind.ok_or("Thiếu loại mục kho (kind).")?;
    if !src.is_file() {
        return Err(format!("Không thấy tệp nguồn: {}", src.display()));
    }
    let ext = src.extension().and_then(|e| e.to_str()).unwrap_or("").to_lowercase();
    if !kind.allowed_ext().contains(&ext.as_str()) {
        return Err(format!(
            "Tệp .{ext} không hợp với loại '{}' (nhận: {}).",
            kind.as_str(),
            kind.allowed_ext().join(", ")
        ));
    }
    let (sha, size) = sha256_file(src)?;
    let existing: Option<String> = conn
        .query_row(
            "SELECT id FROM scene_library WHERE kind = ?1 AND sha256 = ?2",
            params![kind.as_str(), sha],
            |r| r.get(0),
        )
        .optional()
        .map_err(|e| format!("Lỗi tra kho cảnh: {e}"))?;
    if let Some(id) = existing {
        return scene_get(conn, &id)?.ok_or_else(|| format!("Mục {id} vừa biến mất."));
    }

    let id = new_id(&src.to_string_lossy());
    let dir = root.join(kind.as_str());
    std::fs::create_dir_all(&dir).map_err(|e| format!("Không tạo được {}: {e}", dir.display()))?;
    let dest = dir.join(format!("{id}.{ext}"));
    std::fs::copy(src, &dest).map_err(|e| format!("Không chép được tệp vào kho: {e}"))?;

    let now = Utc::now().to_rfc3339();
    let title = input
        .title
        .filter(|t| !t.trim().is_empty())
        .unwrap_or_else(|| src.file_stem().and_then(|s| s.to_str()).unwrap_or("").to_string());
    let source_app = input.source_app.filter(|s| !s.trim().is_empty()).unwrap_or_else(|| "akunarch".into());
    let inserted = conn.execute(
        "INSERT INTO scene_library (id, kind, file_path, title, chapter, characters_json, tags_json, duration_sec, source_app, status, byte_size, sha256, created_at, updated_at)
         VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, 'nhap', ?10, ?11, ?12, ?12)",
        params![
            id,
            kind.as_str(),
            dest.to_string_lossy().to_string(),
            title,
            input.chapter,
            serde_json::to_string(&input.characters).unwrap_or_else(|_| "[]".into()),
            serde_json::to_string(&input.tags).unwrap_or_else(|_| "[]".into()),
            input.duration_sec,
            source_app,
            size as i64,
            sha,
            now
        ],
    );
    if let Err(e) = inserted {
        let _ = std::fs::remove_file(&dest);
        return Err(format!("Không ghi được mục kho: {e}"));
    }
    log_edit(conn, actor, &id, "import", &title)?;
    scene_get(conn, &id)?.ok_or_else(|| format!("Mục {id} vừa ghi mà không đọc lại được."))
}

pub fn scene_get(conn: &Connection, id: &str) -> Result<Option<SceneItem>, String> {
    conn.query_row(
        &format!("SELECT {SELECT_COLS} FROM scene_library WHERE id = ?1"),
        params![id],
        row_to_item,
    )
    .optional()
    .map_err(|e| format!("Lỗi đọc mục kho {id}: {e}"))
}

fn require(conn: &Connection, id: &str) -> Result<SceneItem, String> {
    scene_get(conn, id)?.ok_or_else(|| format!("Không có mục kho '{id}'."))
}

pub fn scene_list(conn: &Connection, f: &SceneFilter) -> Result<Vec<SceneItem>, String> {
    let mut sql = format!("SELECT {SELECT_COLS} FROM scene_library WHERE 1=1");
    let mut args: Vec<Box<dyn rusqlite::ToSql>> = Vec::new();
    if let Some(k) = f.kind {
        args.push(Box::new(k.as_str()));
        sql += &format!(" AND kind = ?{}", args.len());
    }
    if let Some(c) = f.chapter {
        args.push(Box::new(c));
        sql += &format!(" AND chapter = ?{}", args.len());
    }
    if let Some(ch) = f.character.as_ref().filter(|c| !c.trim().is_empty()) {
        args.push(Box::new(ch.trim().to_string()));
        sql += &format!(" AND EXISTS (SELECT 1 FROM json_each(characters_json) WHERE value = ?{})", args.len());
    }
    if let Some(s) = f.status {
        args.push(Box::new(s.as_str()));
        sql += &format!(" AND status = ?{}", args.len());
    }
    sql += " ORDER BY created_at DESC, id";
    let mut stmt = conn.prepare(&sql).map_err(|e| format!("Lỗi truy vấn kho cảnh: {e}"))?;
    let rows = stmt
        .query_map(rusqlite::params_from_iter(args.iter().map(|b| b.as_ref())), row_to_item)
        .map_err(|e| format!("Lỗi đọc kho cảnh: {e}"))?;
    rows.collect::<Result<Vec<_>, _>>().map_err(|e| format!("Lỗi đọc dòng kho cảnh: {e}"))
}

pub fn scene_update_meta(conn: &Connection, id: &str, patch: SceneMetaPatch, actor: &Actor) -> Result<SceneItem, String> {
    let mut it = require(conn, id)?;
    ensure_editable(it.status, actor)?;
    if let Some(t) = &patch.title {
        it.title = t.clone();
    }
    if patch.clear_chapter {
        it.chapter = None;
    } else if let Some(c) = patch.chapter {
        it.chapter = Some(c);
    }
    if let Some(c) = &patch.characters {
        it.characters = c.clone();
    }
    if let Some(t) = &patch.tags {
        it.tags = t.clone();
    }
    it.status = next_status_after_edit(it.status, actor);
    conn.execute(
        "UPDATE scene_library SET title = ?2, chapter = ?3, characters_json = ?4, tags_json = ?5, status = ?6, updated_at = ?7 WHERE id = ?1",
        params![
            id,
            it.title,
            it.chapter,
            serde_json::to_string(&it.characters).unwrap_or_else(|_| "[]".into()),
            serde_json::to_string(&it.tags).unwrap_or_else(|_| "[]".into()),
            it.status.as_str(),
            Utc::now().to_rfc3339()
        ],
    )
    .map_err(|e| format!("Không sửa được mục kho {id}: {e}"))?;
    log_edit(conn, actor, id, "update_meta", &serde_json::to_string(&patch).unwrap_or_default())?;
    require(conn, id)
}

pub fn scene_set_status(conn: &Connection, id: &str, status: ReviewStatus, actor: &Actor) -> Result<SceneItem, String> {
    if matches!(actor, Actor::Mcp(_)) {
        return Err(STATUS_DENIED_MSG.into());
    }
    let it = require(conn, id)?;
    conn.execute(
        "UPDATE scene_library SET status = ?2, updated_at = ?3 WHERE id = ?1",
        params![id, status.as_str(), Utc::now().to_rfc3339()],
    )
    .map_err(|e| format!("Không đổi được trạng thái mục {id}: {e}"))?;
    log_edit(conn, actor, id, "set_status", &format!("{} -> {}", it.status.as_str(), status.as_str()))?;
    require(conn, id)
}

/// Dời tệp vào `<root>/_trash/<YYYY-MM-DD>/` (không xóa cứng) rồi bỏ dòng khỏi kho.
pub fn scene_delete(conn: &Connection, root: &Path, id: &str, actor: &Actor) -> Result<(), String> {
    let it = require(conn, id)?;
    ensure_editable(it.status, actor)?;
    let src = PathBuf::from(&it.file_path);
    if src.is_file() {
        let trash = root.join("_trash").join(chrono::Local::now().format("%Y-%m-%d").to_string());
        std::fs::create_dir_all(&trash).map_err(|e| format!("Không tạo được thùng rác {}: {e}", trash.display()))?;
        let dest = trash.join(src.file_name().ok_or("Tên tệp hỏng.")?);
        if std::fs::rename(&src, &dest).is_err() {
            // khác ổ đĩa: chép rồi mới xóa bản gốc
            std::fs::copy(&src, &dest).map_err(|e| format!("Không dời được tệp vào thùng rác: {e}"))?;
            std::fs::remove_file(&src).map_err(|e| format!("Đã chép vào thùng rác nhưng không xóa được bản gốc: {e}"))?;
        }
    }
    conn.execute("DELETE FROM scene_library WHERE id = ?1", params![id])
        .map_err(|e| format!("Không bỏ được mục {id} khỏi kho: {e}"))?;
    log_edit(conn, actor, id, "delete", &it.file_path)
}

pub fn log_edit(conn: &Connection, actor: &Actor, target: &str, action: &str, detail: &str) -> Result<(), String> {
    conn.execute(
        "INSERT INTO edit_log (at, actor, target, action, detail) VALUES (?1, ?2, ?3, ?4, ?5)",
        params![Utc::now().to_rfc3339(), actor.label(), target, action, detail],
    )
    .map(|_| ())
    .map_err(|e| format!("Không ghi được nhật ký sửa: {e}"))
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct InboxRejected {
    pub dir: String,
    pub reason: String,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct ImportInboxReport {
    pub imported: Vec<SceneItem>,
    pub rejected: Vec<InboxRejected>,
}

#[derive(Debug, Deserialize)]
struct InboxMeta {
    kind: String,
    title: Option<String>,
    chapter: Option<u32>,
    #[serde(default)]
    characters: Vec<String>,
    #[serde(default)]
    tags: Vec<String>,
    duration_sec: Option<f64>,
    source_app: Option<String>,
}

/// Mỗi thư mục con `<root>/inbox/<tên>/` (trừ tên bắt đầu bằng `_`) = 1 tệp media + `meta.json`.
/// Nhập xong dời vào `inbox/_da_nhap/`; hỏng thì báo trong `rejected` và để nguyên.
/// Tệp mới đổi chưa tới `INBOX_SETTLE_SECS` giây coi là đang ghi dở, để lượt sau.
pub fn import_inbox(conn: &Connection, root: &Path, actor: &Actor) -> Result<ImportInboxReport, String> {
    import_inbox_settled(conn, root, actor, std::time::Duration::from_secs(INBOX_SETTLE_SECS))
}

pub const INBOX_SETTLE_SECS: u64 = 10;

fn import_inbox_settled(conn: &Connection, root: &Path, actor: &Actor, settle: std::time::Duration) -> Result<ImportInboxReport, String> {
    let inbox = root.join("inbox");
    let mut report = ImportInboxReport::default();
    let Ok(entries) = std::fs::read_dir(&inbox) else {
        return Ok(report);
    };
    let mut dirs: Vec<PathBuf> = entries.flatten().map(|e| e.path()).filter(|p| p.is_dir()).collect();
    dirs.sort();
    for dir in dirs {
        let name = dir.file_name().and_then(|n| n.to_str()).unwrap_or("").to_string();
        if name.starts_with('_') {
            continue;
        }
        match import_inbox_dir(conn, root, &dir, actor, settle) {
            Ok(item) => {
                let done = inbox.join("_da_nhap");
                std::fs::create_dir_all(&done).map_err(|e| format!("Không tạo được {}: {e}", done.display()))?;
                let mut dest = done.join(&name);
                if dest.exists() {
                    dest = done.join(format!("{name}-{}", chrono::Local::now().format("%Y%m%d-%H%M%S")));
                }
                // dời không được (tệp còn bị giữ) thì vẫn đi tiếp; lượt sau trùng sha256 nên chỉ dời lại
                if let Err(e) = std::fs::rename(&dir, &dest) {
                    report.rejected.push(InboxRejected { dir: name, reason: format!("Đã nhập {} nhưng chưa dời được thư mục: {e}", item.id) });
                }
                report.imported.push(item);
            }
            Err(reason) => report.rejected.push(InboxRejected { dir: name, reason }),
        }
    }
    Ok(report)
}

fn import_inbox_dir(conn: &Connection, root: &Path, dir: &Path, actor: &Actor, settle: std::time::Duration) -> Result<SceneItem, String> {
    let raw = std::fs::read_to_string(dir.join("meta.json")).map_err(|_| "Thiếu meta.json.".to_string())?;
    let meta: InboxMeta = serde_json::from_str(&raw).map_err(|e| format!("meta.json hỏng: {e}"))?;
    let kind = SceneKind::parse(&meta.kind).ok_or_else(|| format!("Loại '{}' không có trong kho.", meta.kind))?;
    let media: Vec<PathBuf> = std::fs::read_dir(dir)
        .map_err(|e| format!("Không đọc được thư mục: {e}"))?
        .flatten()
        .map(|e| e.path())
        .filter(|p| p.is_file() && p.file_name().and_then(|n| n.to_str()) != Some("meta.json"))
        .collect();
    let [src] = media.as_slice() else {
        return Err(format!("Cần đúng 1 tệp media, đang có {}.", media.len()));
    };
    for p in [src.as_path(), dir.join("meta.json").as_path()] {
        let fresh = p
            .metadata()
            .and_then(|m| m.modified())
            .map(|t| t.elapsed().unwrap_or_default() < settle)
            .unwrap_or(true);
        if fresh {
            return Err(format!("Tệp đang ghi dở (mới đổi chưa tới {} giây), lượt sau nhập lại.", settle.as_secs()));
        }
    }
    let input = SceneImportInput {
        kind: Some(kind),
        title: meta.title,
        chapter: meta.chapter,
        characters: meta.characters,
        tags: meta.tags,
        duration_sec: meta.duration_sec,
        source_app: meta.source_app,
    };
    scene_import(conn, root, src, input, actor)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn mem() -> Connection {
        let c = Connection::open_in_memory().unwrap();
        crate::db::init_schema(&c).unwrap();
        c
    }

    fn tmp(tag: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("akunarch_scene_{tag}_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    fn mcp() -> Actor {
        Actor::Mcp("claude".into())
    }

    fn import_still(conn: &Connection, root: &Path, src_dir: &Path, name: &str, bytes: &[u8]) -> SceneItem {
        let src = src_dir.join(name);
        std::fs::write(&src, bytes).unwrap();
        let input = SceneImportInput { kind: Some(SceneKind::Still), title: Some(name.into()), ..Default::default() };
        scene_import(conn, root, &src, input, &Actor::App).unwrap()
    }

    #[test]
    fn parse_actor_maps_app_and_mcp() {
        assert_eq!(parse_actor(None), Actor::App);
        assert_eq!(parse_actor(Some("app")), Actor::App);
        assert_eq!(parse_actor(Some("mcp:claude")), Actor::Mcp("claude".into()));
        assert_eq!(parse_actor(Some("ai bất kỳ")), Actor::Mcp("khac".into()));
    }

    #[test]
    fn mcp_cannot_edit_locked() {
        let (conn, d) = (mem(), tmp("locked"));
        let it = import_still(&conn, &d.join("lib"), &d, "a.png", b"png-a");
        scene_set_status(&conn, &it.id, ReviewStatus::Khoa, &Actor::App).unwrap();
        let patch = SceneMetaPatch { title: Some("đổi".into()), ..Default::default() };
        assert_eq!(scene_update_meta(&conn, &it.id, patch, &mcp()).unwrap_err(), LOCKED_MSG);
        assert_eq!(scene_delete(&conn, &d.join("lib"), &it.id, &mcp()).unwrap_err(), LOCKED_MSG);
        assert_eq!(scene_get(&conn, &it.id).unwrap().unwrap().title, "a.png");
    }

    #[test]
    fn mcp_edit_approved_resets_to_nhap() {
        let (conn, d) = (mem(), tmp("approved"));
        let it = import_still(&conn, &d.join("lib"), &d, "a.png", b"png-a");
        scene_set_status(&conn, &it.id, ReviewStatus::Duyet, &Actor::App).unwrap();
        let patch = SceneMetaPatch { tags: Some(vec!["dem".into()]), ..Default::default() };
        let out = scene_update_meta(&conn, &it.id, patch, &mcp()).unwrap();
        assert_eq!(out.status, ReviewStatus::Nhap);
        assert_eq!(out.tags, vec!["dem".to_string()]);
    }

    #[test]
    fn app_edit_keeps_status() {
        let (conn, d) = (mem(), tmp("appedit"));
        let it = import_still(&conn, &d.join("lib"), &d, "a.png", b"png-a");
        scene_set_status(&conn, &it.id, ReviewStatus::Khoa, &Actor::App).unwrap();
        let out = scene_update_meta(&conn, &it.id, SceneMetaPatch { chapter: Some(6), ..Default::default() }, &Actor::App).unwrap();
        assert_eq!(out.status, ReviewStatus::Khoa);
        assert_eq!(out.chapter, Some(6));
        let keep = scene_update_meta(&conn, &it.id, SceneMetaPatch { title: Some("t".into()), ..Default::default() }, &Actor::App).unwrap();
        assert_eq!(keep.chapter, Some(6), "chapter None = giữ nguyên");
        let cleared = scene_update_meta(&conn, &it.id, SceneMetaPatch { clear_chapter: true, ..Default::default() }, &Actor::App).unwrap();
        assert_eq!(cleared.chapter, None);
    }

    #[test]
    fn mcp_cannot_set_status() {
        let (conn, d) = (mem(), tmp("status"));
        let it = import_still(&conn, &d.join("lib"), &d, "a.png", b"png-a");
        assert!(scene_set_status(&conn, &it.id, ReviewStatus::Duyet, &mcp()).is_err());
        assert_eq!(scene_get(&conn, &it.id).unwrap().unwrap().status, ReviewStatus::Nhap);
    }

    #[test]
    fn app_can_unlock() {
        let (conn, d) = (mem(), tmp("unlock"));
        let it = import_still(&conn, &d.join("lib"), &d, "a.png", b"png-a");
        scene_set_status(&conn, &it.id, ReviewStatus::Khoa, &Actor::App).unwrap();
        let out = scene_set_status(&conn, &it.id, ReviewStatus::Nhap, &Actor::App).unwrap();
        assert_eq!(out.status, ReviewStatus::Nhap);
        assert!(scene_update_meta(&conn, &it.id, SceneMetaPatch { title: Some("x".into()), ..Default::default() }, &mcp()).is_ok());
    }

    #[test]
    fn import_dedups_by_sha256() {
        let (conn, d) = (mem(), tmp("dedup"));
        let root = d.join("lib");
        let a = import_still(&conn, &root, &d, "a.png", b"cung-noi-dung");
        let b = import_still(&conn, &root, &d, "b.png", b"cung-noi-dung");
        assert_eq!(a.id, b.id);
        assert_eq!(scene_list(&conn, &SceneFilter::default()).unwrap().len(), 1);
        assert_eq!(std::fs::read_dir(root.join("still")).unwrap().count(), 1);
        assert!(a.id.starts_with("sc_") && a.id.len() == 15, "id = sc_ + 12 hex: {}", a.id);
        assert!(Path::new(&a.file_path).is_file());
    }

    #[test]
    fn import_rejects_wrong_extension() {
        let (conn, d) = (mem(), tmp("ext"));
        let src = d.join("x.exe");
        std::fs::write(&src, b"MZ").unwrap();
        let input = SceneImportInput { kind: Some(SceneKind::Clip), ..Default::default() };
        assert!(scene_import(&conn, &d.join("lib"), &src, input, &Actor::App).is_err());
    }

    #[test]
    fn list_filters_kind_chapter_character_status() {
        let (conn, d) = (mem(), tmp("filter"));
        let root = d.join("lib");
        let a = import_still(&conn, &root, &d, "a.png", b"1");
        let b = import_still(&conn, &root, &d, "b.png", b"2");
        scene_update_meta(&conn, &a.id, SceneMetaPatch { chapter: Some(5), characters: Some(vec!["pha".into()]), ..Default::default() }, &Actor::App).unwrap();
        scene_set_status(&conn, &b.id, ReviewStatus::Duyet, &Actor::App).unwrap();
        let ids = |f: SceneFilter| scene_list(&conn, &f).unwrap().into_iter().map(|i| i.id).collect::<Vec<_>>();
        assert_eq!(ids(SceneFilter { chapter: Some(5), ..Default::default() }), vec![a.id.clone()]);
        assert_eq!(ids(SceneFilter { character: Some("pha".into()), ..Default::default() }), vec![a.id.clone()]);
        assert_eq!(ids(SceneFilter { status: Some(ReviewStatus::Duyet), ..Default::default() }), vec![b.id.clone()]);
        assert!(ids(SceneFilter { kind: Some(SceneKind::Clip), ..Default::default() }).is_empty());
    }

    #[test]
    fn delete_moves_to_trash() {
        let (conn, d) = (mem(), tmp("trash"));
        let root = d.join("lib");
        let it = import_still(&conn, &root, &d, "a.png", b"png-a");
        scene_delete(&conn, &root, &it.id, &mcp()).unwrap();
        assert!(!Path::new(&it.file_path).exists());
        let day = chrono::Local::now().format("%Y-%m-%d").to_string();
        let trashed = root.join("_trash").join(day).join(Path::new(&it.file_path).file_name().unwrap());
        assert!(trashed.is_file(), "thiếu {}", trashed.display());
        assert!(scene_get(&conn, &it.id).unwrap().is_none());
    }

    #[test]
    fn every_write_logs_actor() {
        let (conn, d) = (mem(), tmp("log"));
        let root = d.join("lib");
        let it = import_still(&conn, &root, &d, "a.png", b"png-a");
        scene_update_meta(&conn, &it.id, SceneMetaPatch { title: Some("t".into()), ..Default::default() }, &mcp()).unwrap();
        scene_set_status(&conn, &it.id, ReviewStatus::Duyet, &Actor::App).unwrap();
        scene_delete(&conn, &root, &it.id, &Actor::App).unwrap();
        let rows: Vec<(String, String)> = conn
            .prepare("SELECT actor, action FROM edit_log ORDER BY id")
            .unwrap()
            .query_map([], |r| Ok((r.get(0)?, r.get(1)?)))
            .unwrap()
            .map(Result::unwrap)
            .collect();
        assert_eq!(
            rows,
            vec![
                ("app".into(), "import".into()),
                ("mcp:claude".into(), "update_meta".into()),
                ("app".into(), "set_status".into()),
                ("app".into(), "delete".into()),
            ]
        );
    }

    #[test]
    fn inbox_imports_valid_and_rejects_bad() {
        let (conn, d) = (mem(), tmp("inbox"));
        let root = d.join("lib");
        let inbox = root.join("inbox");
        let ok = inbox.join("canh-01");
        std::fs::create_dir_all(&ok).unwrap();
        std::fs::write(ok.join("clip.mp4"), b"mp4-data").unwrap();
        std::fs::write(ok.join("meta.json"), r#"{"kind":"clip","title":"Bay qua tháp","chapter":6,"characters":["pha"],"duration_sec":4.5,"source_app":"filmforge"}"#).unwrap();
        let no_meta = inbox.join("thieu-meta");
        std::fs::create_dir_all(&no_meta).unwrap();
        std::fs::write(no_meta.join("clip.mp4"), b"x").unwrap();
        let bad_kind = inbox.join("loai-la");
        std::fs::create_dir_all(&bad_kind).unwrap();
        std::fs::write(bad_kind.join("a.mp4"), b"y").unwrap();
        std::fs::write(bad_kind.join("meta.json"), r#"{"kind":"phim_dai","source_app":"filmforge"}"#).unwrap();

        // tệp vừa ghi xong: hạn chờ mặc định coi là ghi dở, không nhập gì
        let early = import_inbox(&conn, &root, &Actor::App).unwrap();
        assert!(early.imported.is_empty());
        assert!(early.rejected.iter().any(|r| r.dir == "canh-01" && r.reason.contains("ghi dở")));
        assert!(ok.is_dir());

        let zero = std::time::Duration::ZERO;
        let rep = import_inbox_settled(&conn, &root, &Actor::App, zero).unwrap();
        assert_eq!(rep.imported.len(), 1);
        let it = &rep.imported[0];
        assert_eq!((it.kind, it.title.as_str(), it.chapter, it.source_app.as_str()), (SceneKind::Clip, "Bay qua tháp", Some(6), "filmforge"));
        assert_eq!(it.characters, vec!["pha".to_string()]);
        assert!(!ok.exists(), "thư mục đã nhập phải dời đi");
        assert!(inbox.join("_da_nhap").join("canh-01").join("meta.json").is_file());
        let mut rej: Vec<_> = rep.rejected.iter().map(|r| r.dir.as_str()).collect();
        rej.sort();
        assert_eq!(rej, vec!["loai-la", "thieu-meta"]);
        assert!(no_meta.is_dir() && bad_kind.is_dir(), "thư mục hỏng để nguyên");
        // chạy lại: không nhập trùng, _da_nhap không bị coi là hộp thư
        let again = import_inbox_settled(&conn, &root, &Actor::App, zero).unwrap();
        assert!(again.imported.is_empty());
        assert_eq!(again.rejected.len(), 2);
    }
}
