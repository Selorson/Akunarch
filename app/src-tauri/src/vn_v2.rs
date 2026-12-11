//! VN v2 (Đợt 5): Bộ → Tuyến → Tập, mốc canon theo chương, kiểu cảnh clip/sân khấu 3D/manga.
//! Luật khóa áp theo từng câu thoại (node) giống Kho cảnh.
use crate::projects::sanitize_project_slug;
use crate::scene_library::{ensure_editable, log_edit, next_status_after_edit, Actor, ReviewStatus};
pub use crate::workbenches::VnEpisodeDocument;
use crate::workbenches::{VnHotspot, VnMemoryShard, VnTipEntry};
use rusqlite::Connection;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

pub const SCHEMA_V2: &str = "2";
pub const DEFAULT_ROUTE: &str = "chinh";

// shortcut: một khóa chung cho mọi lượt ghi VN v2 (đọc-sửa-ghi cả tệp), đủ cho 1 người dùng; nhiều cửa sổ ghi song song thì đổi sang khóa theo bộ.
static VN2_WRITE_LOCK: Mutex<()> = Mutex::new(());

fn schema_v2() -> String {
    SCHEMA_V2.into()
}
fn route_chinh() -> String {
    DEFAULT_ROUTE.into()
}
fn expression_calm() -> String {
    "calm".into()
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnCastMember {
    pub id: String,
    pub name_vi: String,
    pub name_en: String,
    pub color_hex: String,
    pub model_scene_id: Option<String>,
    pub voice_profile_id: Option<String>,
    /// Góc xoay quanh trục Y (độ) để mô hình nhìn ra khán giả; Tripo `pha_v2_1m.glb` cần -90.
    pub model_yaw_deg: f64,
}

impl Default for VnCastMember {
    fn default() -> Self {
        Self {
            id: String::new(),
            name_vi: String::new(),
            name_en: String::new(),
            color_hex: "#3fd9b0".into(),
            model_scene_id: None,
            voice_profile_id: None,
            model_yaw_deg: 0.0,
        }
    }
}

#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnMilestone {
    pub id: String,
    pub order: u32,
    pub summary_vi: String,
    pub timeline: u8,
}

#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnChapterCanon {
    pub chapter: u32,
    pub milestones: Vec<VnMilestone>,
}

#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnRoute {
    pub id: String,
    pub title_vi: String,
    pub episode_slugs: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnSeries {
    pub schema_version: String,
    pub slug: String,
    pub title_vi: String,
    pub title_en: String,
    pub cast: Vec<VnCastMember>,
    pub canon: Vec<VnChapterCanon>,
    pub routes: Vec<VnRoute>,
}

impl Default for VnSeries {
    fn default() -> Self {
        Self {
            schema_version: schema_v2(),
            slug: String::new(),
            title_vi: String::new(),
            title_en: String::new(),
            cast: Vec::new(),
            canon: Vec::new(),
            routes: Vec::new(),
        }
    }
}

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum VnSceneKind {
    Clip,
    #[default]
    Stage3d,
    Manga,
}

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum VnSlot {
    Left,
    #[default]
    Center,
    Right,
}

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum VnTransition {
    #[default]
    None,
    Fade,
    Slide,
    Shake,
    Flash,
}

#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnAssetRef {
    pub scene_id: Option<String>,
    pub legacy_path: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnStageActor {
    pub cast_id: String,
    pub slot: VnSlot,
    pub pose: String,
    pub expression: String,
    pub hologram: bool,
}

impl Default for VnStageActor {
    fn default() -> Self {
        Self { cast_id: String::new(), slot: VnSlot::Center, pose: "dung".into(), expression: expression_calm(), hologram: false }
    }
}

#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnScene {
    pub kind: VnSceneKind,
    pub asset: VnAssetRef,
    pub stage: Vec<VnStageActor>,
    pub transition: VnTransition,
}

#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnEffect {
    pub var: String,
    pub delta: i32,
}

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum VnOp {
    #[default]
    Gte,
    Lte,
    Eq,
}

#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnRequire {
    pub var: String,
    pub op: VnOp,
    pub value: i32,
}

#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnChoiceV2 {
    pub id: String,
    pub label_vi: String,
    pub label_en: String,
    pub target_node_id: String,
    pub effects: Vec<VnEffect>,
    pub require: Option<VnRequire>,
    pub grant_shard_id: Option<String>,
}

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum VnEndingKind {
    #[default]
    TrueEnd,
    BadEnd,
}

#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnEnding {
    pub kind: VnEndingKind,
    pub title_vi: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct VnNodeV2 {
    pub id: String,
    pub status: ReviewStatus,
    pub speaker_id: String,
    pub expression: String,
    pub text_vi: String,
    pub text_en: String,
    pub milestone_id: Option<String>,
    pub scene: VnScene,
    pub voice_scene_id: Option<String>,
    /// sha256(text_vi) lúc lồng giọng; lệch với chữ hiện tại = giọng lỗi thời.
    pub voice_text_hash: Option<String>,
    /// Giọng v1 (`voice_vi_path`) giữ lại khi nâng cấp, chưa nằm trong Kho cảnh.
    pub legacy_voice_path: Option<String>,
    pub next_node_id: Option<String>,
    pub choices: Vec<VnChoiceV2>,
    pub hotspots: Vec<VnHotspot>,
    pub unlock_tip_ids: Vec<String>,
    pub unlock_shard_id: Option<String>,
    pub ending: Option<VnEnding>,
}

impl Default for VnNodeV2 {
    fn default() -> Self {
        Self {
            id: String::new(),
            status: ReviewStatus::Nhap,
            speaker_id: String::new(),
            expression: expression_calm(),
            text_vi: String::new(),
            text_en: String::new(),
            milestone_id: None,
            scene: VnScene::default(),
            voice_scene_id: None,
            voice_text_hash: None,
            legacy_voice_path: None,
            next_node_id: None,
            choices: Vec::new(),
            hotspots: Vec::new(),
            unlock_tip_ids: Vec::new(),
            unlock_shard_id: None,
            ending: None,
        }
    }
}

/// Kiểu v1 (`VnHotspot`, `VnTipEntry`…) chưa có `PartialEq` nên so bằng JSON.
fn same_json<T: Serialize>(a: &T, b: &T) -> bool {
    serde_json::to_value(a).ok() == serde_json::to_value(b).ok()
}

impl PartialEq for VnNodeV2 {
    fn eq(&self, other: &Self) -> bool {
        same_json(self, other)
    }
}

#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct VnVarDef {
    pub id: String,
    pub label_vi: String,
    pub initial: i32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct VnEpisodeV2 {
    pub schema_version: String,
    pub slug: String,
    pub series_slug: String,
    pub route_id: String,
    pub chapter: u32,
    pub title_vi: String,
    pub title_en: String,
    pub synopsis_vi: String,
    pub synopsis_en: String,
    pub entry_node_id: String,
    pub vars: Vec<VnVarDef>,
    pub bgm_scene_id: Option<String>,
    pub nodes: Vec<VnNodeV2>,
    pub tips: Vec<VnTipEntry>,
    pub memory_shards: Vec<VnMemoryShard>,
}

impl Default for VnEpisodeV2 {
    fn default() -> Self {
        Self {
            schema_version: schema_v2(),
            slug: String::new(),
            series_slug: String::new(),
            route_id: route_chinh(),
            chapter: 0,
            title_vi: String::new(),
            title_en: String::new(),
            synopsis_vi: String::new(),
            synopsis_en: String::new(),
            entry_node_id: String::new(),
            vars: Vec::new(),
            bgm_scene_id: None,
            nodes: Vec::new(),
            tips: Vec::new(),
            memory_shards: Vec::new(),
        }
    }
}

impl PartialEq for VnEpisodeV2 {
    fn eq(&self, other: &Self) -> bool {
        same_json(self, other)
    }
}

pub fn text_hash(text: &str) -> String {
    format!("{:x}", Sha256::digest(text.as_bytes()))
}

/// Bộ mặc định: 7 nhân vật theo màu đã chốt (ledger GĐ0) + một tuyến `chinh`.
pub fn default_series(slug: &str, title_vi: &str) -> VnSeries {
    let cast = [
        ("okita", "Miyamoto Okita", "#ff4d5e"),
        ("unikey", "Unikey Chirovan", "#ff8a3d"),
        ("dona", "Dona Heracles", "#ffd23f"),
        ("pha", "Hokabe Pha", "#3fd9b0"),
        ("arya", "Arya Nguyen", "#3aa8ff"),
        ("tom", "Tom Feliscael", "#5b6cff"),
        ("fiora", "Fiora Olivia", "#b36bff"),
    ]
    .into_iter()
    .map(|(id, name, color)| VnCastMember {
        id: id.into(),
        name_vi: name.into(),
        name_en: name.into(),
        color_hex: color.into(),
        ..Default::default()
    })
    .collect();
    VnSeries {
        slug: slug.into(),
        title_vi: title_vi.into(),
        title_en: title_vi.into(),
        cast,
        routes: vec![VnRoute { id: route_chinh(), title_vi: "Tuyến chính".into(), episode_slugs: Vec::new() }],
        ..Default::default()
    }
}

pub fn upgrade_v1(doc: VnEpisodeDocument, series_slug: &str, chapter: u32) -> VnEpisodeV2 {
    let default_backdrop = doc.default_backdrop_path.clone();
    let nodes = doc
        .nodes
        .into_iter()
        .map(|n| VnNodeV2 {
            id: n.id,
            status: ReviewStatus::Nhap,
            speaker_id: n.speaker_id,
            expression: n.expression,
            text_vi: n.text_vi,
            text_en: n.text_en,
            scene: VnScene {
                kind: VnSceneKind::Stage3d,
                asset: VnAssetRef { scene_id: None, legacy_path: n.backdrop_path.or_else(|| default_backdrop.clone()) },
                ..Default::default()
            },
            legacy_voice_path: n.voice_vi_path,
            next_node_id: n.next_node_id,
            choices: n
                .choices
                .into_iter()
                .map(|c| VnChoiceV2 {
                    id: c.id,
                    label_vi: c.label_vi,
                    label_en: c.label_en,
                    target_node_id: c.target_node_id,
                    grant_shard_id: c.grant_shard_id,
                    ..Default::default()
                })
                .collect(),
            hotspots: n.hotspots,
            unlock_tip_ids: n.unlock_tip_ids,
            unlock_shard_id: n.unlock_shard_id,
            ..Default::default()
        })
        .collect();
    VnEpisodeV2 {
        slug: doc.slug,
        series_slug: series_slug.into(),
        chapter,
        title_vi: doc.title_vi,
        title_en: doc.title_en,
        synopsis_vi: doc.synopsis_vi,
        synopsis_en: doc.synopsis_en,
        entry_node_id: doc.entry_node_id,
        nodes,
        tips: doc.tips,
        memory_shards: doc.memory_shards,
        ..Default::default()
    }
}

// ---------------- Lưu / đọc ----------------

pub fn series_dir(projects_root: &Path, series: &str) -> Result<PathBuf, String> {
    Ok(projects_root.join(sanitize_project_slug(series)?).join("vn"))
}

fn episode_file(projects_root: &Path, series: &str, slug: &str) -> Result<PathBuf, String> {
    let slug = sanitize_project_slug(slug)?;
    Ok(series_dir(projects_root, series)?.join("episodes").join(format!("{slug}.json")))
}

pub(crate) fn write_json_atomic<T: Serialize>(path: &Path, value: &T) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        std::fs::create_dir_all(parent).map_err(|e| format!("Không tạo được {}: {e}", parent.display()))?;
    }
    let tmp = path.with_extension("json.tmp");
    let body = format!("{}\n", serde_json::to_string_pretty(value).map_err(|e| e.to_string())?);
    let res = (|| -> std::io::Result<()> {
        let mut f = std::fs::File::create(&tmp)?;
        f.write_all(body.as_bytes())?;
        f.sync_all()?;
        std::fs::rename(&tmp, path)
    })();
    res.map_err(|e| {
        let _ = std::fs::remove_file(&tmp);
        format!("Không ghi được {}: {e}", path.display())
    })
}

fn is_v2(raw: &serde_json::Value) -> bool {
    raw.get("schema_version").and_then(|v| v.as_str()) == Some(SCHEMA_V2)
}

/// Bộ chưa có tệp thì trả bộ mặc định (chưa ghi đĩa).
pub fn series_get(projects_root: &Path, series: &str) -> Result<VnSeries, String> {
    let dir = series_dir(projects_root, series)?;
    let file = dir.join("series.json");
    if !file.is_file() {
        let slug = sanitize_project_slug(series)?;
        return Ok(default_series(&slug, &slug));
    }
    let raw = std::fs::read_to_string(&file).map_err(|e| format!("Không đọc được {}: {e}", file.display()))?;
    serde_json::from_str(&raw).map_err(|e| format!("series.json hỏng ({}): {e}", file.display()))
}

pub fn series_save(conn: &Connection, projects_root: &Path, mut series: VnSeries, actor: &Actor) -> Result<VnSeries, String> {
    let _g = VN2_WRITE_LOCK.lock().unwrap_or_else(|e| e.into_inner());
    series.slug = sanitize_project_slug(&series.slug)?;
    series.schema_version = schema_v2();
    write_series(projects_root, &series)?;
    log_edit(conn, actor, &format!("vn:{}", series.slug), "series_save", "")?;
    Ok(series)
}

fn write_series(projects_root: &Path, series: &VnSeries) -> Result<(), String> {
    write_json_atomic(&series_dir(projects_root, &series.slug)?.join("series.json"), series)
}

/// Đọc tập v2; tệp còn là v1 (hoặc chỉ có `projects/<slug>/stage_vn/episode.json` cũ) thì nâng lên v2 trong bộ nhớ.
pub fn episode_get(projects_root: &Path, series: &str, slug: &str) -> Result<VnEpisodeV2, String> {
    let series_slug = sanitize_project_slug(series)?;
    let clean = sanitize_project_slug(slug)?;
    let file = episode_file(projects_root, &series_slug, &clean)?;
    let legacy = projects_root.join(&clean).join("stage_vn").join("episode.json");
    let src = if file.is_file() {
        file
    } else if legacy.is_file() {
        legacy
    } else {
        return Err(format!("Chưa có tập '{clean}' trong bộ '{series_slug}'."));
    };
    let raw = std::fs::read_to_string(&src).map_err(|e| format!("Không đọc được {}: {e}", src.display()))?;
    let value: serde_json::Value =
        serde_json::from_str(&raw).map_err(|e| format!("Lỗi cú pháp JSON trong {}: {e}", src.display()))?;
    let mut ep = if is_v2(&value) {
        serde_json::from_value::<VnEpisodeV2>(value).map_err(|e| format!("Tập v2 hỏng ({}): {e}", src.display()))?
    } else {
        let doc: VnEpisodeDocument =
            serde_json::from_value(value).map_err(|e| format!("Tập v1 hỏng ({}): {e}", src.display()))?;
        // Tệp v1 không ghi chương; để 0, anh sửa trong Trường quay.
        upgrade_v1(doc, &series_slug, 0)
    };
    ep.slug = clean;
    ep.series_slug = series_slug;
    Ok(ep)
}

/// Áp luật khóa cho một câu: AI không sửa câu khóa, không tự đổi trạng thái, sửa câu đã duyệt thì về nháp.
fn guard_node(old: Option<&VnNodeV2>, mut new: VnNodeV2, actor: &Actor) -> Result<VnNodeV2, String> {
    if matches!(actor, Actor::App) {
        return Ok(new);
    }
    let Some(old) = old else {
        new.status = ReviewStatus::Nhap;
        return Ok(new);
    };
    new.status = old.status;
    if new == *old {
        return Ok(new);
    }
    ensure_editable(old.status, actor)?;
    new.status = next_status_after_edit(old.status, actor);
    Ok(new)
}

fn apply_episode_guard(old: Option<&VnEpisodeV2>, mut new: VnEpisodeV2, actor: &Actor) -> Result<VnEpisodeV2, String> {
    if matches!(actor, Actor::App) {
        return Ok(new);
    }
    let mut guarded = Vec::with_capacity(new.nodes.len());
    for n in std::mem::take(&mut new.nodes) {
        let prev = old.and_then(|o| o.nodes.iter().find(|x| x.id == n.id));
        guarded.push(guard_node(prev, n, actor)?);
    }
    // AI không xóa câu qua lưu cả tập (gửi thiếu `nodes` sẽ xóa sạch bản nháp); xóa thì dùng node_delete.
    if let Some(old) = old {
        let mut merged: Vec<VnNodeV2> = old
            .nodes
            .iter()
            .map(|o| guarded.iter().find(|n| n.id == o.id).cloned().unwrap_or_else(|| o.clone()))
            .collect();
        merged.extend(guarded.into_iter().filter(|n| !old.nodes.iter().any(|o| o.id == n.id)));
        guarded = merged;
    }
    new.nodes = guarded;
    Ok(new)
}

fn write_episode(projects_root: &Path, ep: &VnEpisodeV2) -> Result<(), String> {
    let file = episode_file(projects_root, &ep.series_slug, &ep.slug)?;
    if file.is_file() {
        let raw = std::fs::read_to_string(&file).map_err(|e| format!("Không đọc được {}: {e}", file.display()))?;
        let still_v1 = serde_json::from_str::<serde_json::Value>(&raw).map(|v| !is_v2(&v)).unwrap_or(true);
        let bak = file.with_file_name(format!("{}.v1.bak.json", ep.slug));
        if still_v1 && !bak.exists() {
            std::fs::copy(&file, &bak).map_err(|e| format!("Không sao lưu được tệp v1 {}: {e}", bak.display()))?;
        }
    }
    write_json_atomic(&file, ep)
}

/// Thêm tập vào tuyến của nó trong `series.json` (tạo bộ mặc định nếu chưa có).
fn register_in_route(projects_root: &Path, ep: &VnEpisodeV2) -> Result<(), String> {
    let mut series = series_get(projects_root, &ep.series_slug)?;
    let route_id = if ep.route_id.trim().is_empty() { DEFAULT_ROUTE } else { ep.route_id.as_str() };
    let route = match series.routes.iter_mut().position(|r| r.id == route_id) {
        Some(i) => &mut series.routes[i],
        None => {
            series.routes.push(VnRoute { id: route_id.into(), title_vi: route_id.into(), episode_slugs: Vec::new() });
            series.routes.last_mut().expect("vừa thêm")
        }
    };
    if route.episode_slugs.contains(&ep.slug) {
        return Ok(());
    }
    route.episode_slugs.push(ep.slug.clone());
    write_series(projects_root, &series)
}

fn save_locked(conn: &Connection, projects_root: &Path, series: &str, mut ep: VnEpisodeV2, actor: &Actor, action: &str, detail: &str) -> Result<VnEpisodeV2, String> {
    ep.series_slug = sanitize_project_slug(series)?;
    ep.slug = sanitize_project_slug(&ep.slug)?;
    ep.schema_version = schema_v2();
    if ep.route_id.trim().is_empty() {
        ep.route_id = route_chinh();
    }
    write_episode(projects_root, &ep)?;
    register_in_route(projects_root, &ep)?;
    log_edit(conn, actor, &format!("vn:{}/{}{detail}", ep.series_slug, ep.slug), action, "")?;
    Ok(ep)
}

pub fn episode_save(conn: &Connection, projects_root: &Path, series: &str, ep: VnEpisodeV2, actor: &Actor) -> Result<VnEpisodeV2, String> {
    let _g = VN2_WRITE_LOCK.lock().unwrap_or_else(|e| e.into_inner());
    let old = episode_get(projects_root, series, &ep.slug).ok();
    let ep = apply_episode_guard(old.as_ref(), ep, actor)?;
    save_locked(conn, projects_root, series, ep, actor, "episode_save", "")
}

pub fn node_upsert(conn: &Connection, projects_root: &Path, series: &str, slug: &str, node: VnNodeV2, actor: &Actor) -> Result<VnEpisodeV2, String> {
    let _g = VN2_WRITE_LOCK.lock().unwrap_or_else(|e| e.into_inner());
    if node.id.trim().is_empty() {
        return Err("Câu thoại thiếu id.".into());
    }
    let mut ep = episode_get(projects_root, series, slug)?;
    let node_id = node.id.clone();
    match ep.nodes.iter().position(|n| n.id == node_id) {
        Some(i) => ep.nodes[i] = guard_node(Some(&ep.nodes[i]), node, actor)?,
        None => ep.nodes.push(guard_node(None, node, actor)?),
    }
    save_locked(conn, projects_root, series, ep, actor, "node_upsert", &format!("#{node_id}"))
}

/// Gắn giọng vừa lồng vào câu. Giọng mới cần anh nghe lại nên câu `duyet` về `nhap` (dù ai xếp job); câu `khoa` từ chối.
pub fn node_set_voice(
    conn: &Connection,
    projects_root: &Path,
    series: &str,
    slug: &str,
    node_id: &str,
    voice_scene_id: &str,
    voice_text_hash: &str,
    actor: &Actor,
) -> Result<VnEpisodeV2, String> {
    let _g = VN2_WRITE_LOCK.lock().unwrap_or_else(|e| e.into_inner());
    let mut ep = episode_get(projects_root, series, slug)?;
    let n = ep
        .nodes
        .iter_mut()
        .find(|n| n.id == node_id)
        .ok_or_else(|| format!("Không có câu '{node_id}' trong tập."))?;
    if n.status == ReviewStatus::Khoa {
        return Err(crate::scene_library::LOCKED_MSG.into());
    }
    n.voice_scene_id = Some(voice_scene_id.into());
    n.voice_text_hash = Some(voice_text_hash.into());
    if n.status == ReviewStatus::Duyet {
        n.status = ReviewStatus::Nhap;
    }
    save_locked(conn, projects_root, series, ep, actor, "node_set_voice", &format!("#{node_id}"))
}

pub fn node_delete(conn: &Connection, projects_root: &Path, series: &str, slug: &str, node_id: &str, actor: &Actor) -> Result<VnEpisodeV2, String> {
    let _g = VN2_WRITE_LOCK.lock().unwrap_or_else(|e| e.into_inner());
    let mut ep = episode_get(projects_root, series, slug)?;
    let i = ep
        .nodes
        .iter()
        .position(|n| n.id == node_id)
        .ok_or_else(|| format!("Không có câu '{node_id}' trong tập."))?;
    ensure_editable(ep.nodes[i].status, actor)?;
    ep.nodes.remove(i);
    save_locked(conn, projects_root, series, ep, actor, "node_delete", &format!("#{node_id}"))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::scene_library::{Actor, ReviewStatus, LOCKED_MSG};
    use rusqlite::Connection;

    fn mem() -> Connection {
        let c = Connection::open_in_memory().unwrap();
        crate::db::init_schema(&c).unwrap();
        c
    }

    fn tmp(tag: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("akunarch_vn2_{tag}_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    fn mcp() -> Actor {
        Actor::Mcp("claude".into())
    }

    fn node(id: &str, text: &str, next: Option<&str>) -> VnNodeV2 {
        VnNodeV2 {
            id: id.into(),
            speaker_id: "pha".into(),
            text_vi: text.into(),
            next_node_id: next.map(Into::into),
            ..Default::default()
        }
    }

    fn sample_episode() -> VnEpisodeV2 {
        VnEpisodeV2 {
            slug: "ch06-dong-chi".into(),
            series_slug: "akunalia".into(),
            chapter: 6,
            title_vi: "Đông Chí".into(),
            entry_node_id: "n1".into(),
            vars: vec![VnVarDef { id: "pha".into(), label_vi: "Thân thiết Pha".into(), initial: 0 }],
            nodes: vec![
                node("n1", "Gió lạnh thổi qua sân tháp.", Some("n2")),
                VnNodeV2 {
                    id: "n2".into(),
                    speaker_id: "pha".into(),
                    text_vi: "Anh đi hông?".into(),
                    milestone_id: Some("m1".into()),
                    scene: VnScene {
                        kind: VnSceneKind::Clip,
                        asset: VnAssetRef { scene_id: Some("sc_abc".into()), legacy_path: None },
                        stage: vec![VnStageActor {
                            cast_id: "pha".into(),
                            slot: VnSlot::Center,
                            pose: "dung".into(),
                            expression: "calm".into(),
                            hologram: true,
                        }],
                        transition: VnTransition::Fade,
                    },
                    choices: vec![VnChoiceV2 {
                        id: "c1".into(),
                        label_vi: "Đi".into(),
                        target_node_id: "n3".into(),
                        effects: vec![VnEffect { var: "pha".into(), delta: 2 }],
                        require: Some(VnRequire { var: "pha".into(), op: VnOp::Gte, value: 0 }),
                        ..Default::default()
                    }],
                    ..Default::default()
                },
                VnNodeV2 {
                    id: "n3".into(),
                    text_vi: "Hết.".into(),
                    ending: Some(VnEnding { kind: VnEndingKind::TrueEnd, title_vi: "Kết thật".into() }),
                    ..Default::default()
                },
            ],
            ..Default::default()
        }
    }

    #[test]
    fn roundtrip_v2() {
        let (conn, root) = (mem(), tmp("roundtrip"));
        let ep = sample_episode();
        let saved = episode_save(&conn, &root, "akunalia", ep.clone(), &Actor::App).unwrap();
        assert_eq!(saved.schema_version, "2");
        let back = episode_get(&root, "akunalia", "ch06-dong-chi").unwrap();
        assert_eq!(back, saved);
        assert_eq!(back.nodes[1].scene.stage[0].slot, VnSlot::Center);
        assert_eq!(back.nodes[1].choices[0].require.as_ref().unwrap().op, VnOp::Gte);
        let raw = std::fs::read_to_string(root.join("akunalia/vn/episodes/ch06-dong-chi.json")).unwrap();
        assert!(raw.contains("\"stage3d\"") || raw.contains("\"clip\""));
        assert!(raw.contains("\"true_end\""));
        // Lưu tập tự thêm tập vào tuyến `chinh` của bộ.
        let series = series_get(&root, "akunalia").unwrap();
        assert_eq!(series.routes[0].id, "chinh");
        assert_eq!(series.routes[0].episode_slugs, vec!["ch06-dong-chi".to_string()]);
    }

    fn v1_json() -> String {
        serde_json::json!({
            "schema_version": "1.0",
            "slug": "vn-cu",
            "title_vi": "Tập cũ",
            "entry_node_id": "a",
            "bgm_path": "E:/x/bgm.mp3",
            "nodes": [
                {"id": "a", "speaker_id": "pha", "text_vi": "Chào.", "backdrop_path": "E:/x/nen.png",
                 "voice_vi_path": "E:/x/a.wav", "next_node_id": "b"},
                {"id": "b", "speaker_id": "tom", "text_vi": "Ừ.",
                 "choices": [{"id": "c", "label_vi": "Đi", "target_node_id": "a", "grant_shard_id": "s1"}]}
            ]
        })
        .to_string()
    }

    #[test]
    fn upgrade_v1_maps_backdrop_and_status() {
        let doc: VnEpisodeDocument = serde_json::from_str(&v1_json()).unwrap();
        let up = upgrade_v1(doc, "akunalia", 3);
        assert_eq!(up.schema_version, "2");
        assert_eq!(up.series_slug, "akunalia");
        assert_eq!(up.route_id, "chinh");
        assert_eq!(up.chapter, 3);
        let a = &up.nodes[0];
        assert_eq!(a.scene.kind, VnSceneKind::Stage3d);
        assert_eq!(a.scene.asset.legacy_path.as_deref(), Some("E:/x/nen.png"));
        assert_eq!(a.voice_scene_id, None);
        assert_eq!(a.legacy_voice_path.as_deref(), Some("E:/x/a.wav"));
        assert!(up.nodes.iter().all(|n| n.status == ReviewStatus::Nhap));
        assert_eq!(up.nodes[1].choices[0].grant_shard_id.as_deref(), Some("s1"));
    }

    #[test]
    fn first_save_of_v1_backs_up_original() {
        let (conn, root) = (mem(), tmp("v1bak"));
        let dir = root.join("akunalia/vn/episodes");
        std::fs::create_dir_all(&dir).unwrap();
        std::fs::write(dir.join("vn-cu.json"), v1_json()).unwrap();

        let up = episode_get(&root, "akunalia", "vn-cu").unwrap();
        assert_eq!(up.schema_version, "2");
        assert_eq!(up.nodes.len(), 2);

        episode_save(&conn, &root, "akunalia", up.clone(), &Actor::App).unwrap();
        let bak = std::fs::read_to_string(dir.join("vn-cu.v1.bak.json")).unwrap();
        assert_eq!(bak, v1_json(), "bản sao lưu giữ nguyên tệp v1");
        let now: serde_json::Value =
            serde_json::from_str(&std::fs::read_to_string(dir.join("vn-cu.json")).unwrap()).unwrap();
        assert_eq!(now["schema_version"], "2");

        // Lần lưu sau không ghi đè bản sao lưu.
        episode_save(&conn, &root, "akunalia", up, &Actor::App).unwrap();
        assert_eq!(std::fs::read_to_string(dir.join("vn-cu.v1.bak.json")).unwrap(), v1_json());
    }

    #[test]
    fn legacy_project_episode_is_upgraded_on_get() {
        let root = tmp("legacyproj");
        let dir = root.join("vn-cu/stage_vn");
        std::fs::create_dir_all(&dir).unwrap();
        std::fs::write(dir.join("episode.json"), v1_json()).unwrap();
        let up = episode_get(&root, "akunalia", "vn-cu").unwrap();
        assert_eq!(up.nodes[0].scene.asset.legacy_path.as_deref(), Some("E:/x/nen.png"));
        assert!(episode_get(&root, "akunalia", "khong-co").is_err());
    }

    #[test]
    fn mcp_cannot_edit_locked_node() {
        let (conn, root) = (mem(), tmp("locked"));
        let mut ep = sample_episode();
        ep.nodes[0].status = ReviewStatus::Khoa;
        ep.nodes[1].status = ReviewStatus::Duyet;
        episode_save(&conn, &root, "akunalia", ep, &Actor::App).unwrap();

        let edit = node("n1", "AI sửa câu khóa", Some("n2"));
        assert_eq!(node_upsert(&conn, &root, "akunalia", "ch06-dong-chi", edit, &mcp()).unwrap_err(), LOCKED_MSG);
        assert_eq!(node_delete(&conn, &root, "akunalia", "ch06-dong-chi", "n1", &mcp()).unwrap_err(), LOCKED_MSG);

        // Lưu cả tập qua MCP cũng không lách được khóa.
        let mut whole = episode_get(&root, "akunalia", "ch06-dong-chi").unwrap();
        whole.nodes[0].text_vi = "lách".into();
        assert_eq!(episode_save(&conn, &root, "akunalia", whole, &mcp()).unwrap_err(), LOCKED_MSG);
        // AI lưu cả tập mà thiếu câu (kể cả câu khóa) thì câu cũ vẫn giữ: AI chỉ xóa câu bằng node_delete.
        let mut dropped = episode_get(&root, "akunalia", "ch06-dong-chi").unwrap();
        dropped.nodes.remove(0);
        let kept = episode_save(&conn, &root, "akunalia", dropped, &mcp()).unwrap();
        assert_eq!(kept.nodes.len(), 3);
        assert_eq!(kept.nodes.iter().find(|n| n.id == "n1").unwrap().status, ReviewStatus::Khoa);

        // AI sửa câu đã duyệt → về nháp; AI tự gửi status khác cũng bị bỏ qua.
        let mut n2 = episode_get(&root, "akunalia", "ch06-dong-chi").unwrap().nodes[1].clone();
        n2.text_vi = "Anh đi hông nè?".into();
        n2.status = ReviewStatus::Khoa;
        let out = node_upsert(&conn, &root, "akunalia", "ch06-dong-chi", n2, &mcp()).unwrap();
        assert_eq!(out.nodes[1].status, ReviewStatus::Nhap);
        assert_eq!(out.nodes[0].text_vi, "Gió lạnh thổi qua sân tháp.");

        // Câu mới do AI thêm luôn là nháp; anh trong app sửa được câu khóa.
        let mut fresh = node("n9", "Câu mới", None);
        fresh.status = ReviewStatus::Duyet;
        let out = node_upsert(&conn, &root, "akunalia", "ch06-dong-chi", fresh, &mcp()).unwrap();
        assert_eq!(out.nodes.last().unwrap().status, ReviewStatus::Nhap);
        let out = node_upsert(&conn, &root, "akunalia", "ch06-dong-chi", node("n1", "Anh sửa", Some("n2")), &Actor::App).unwrap();
        assert_eq!(out.nodes[0].text_vi, "Anh sửa");

        let logged: i64 = conn
            .query_row("SELECT COUNT(*) FROM edit_log WHERE actor = 'mcp:claude' AND target LIKE 'vn:akunalia/ch06-dong-chi%'", [], |r| r.get(0))
            .unwrap();
        assert_eq!(logged, 3, "mỗi lần AI ghi được đều có dòng nhật ký");
    }

    #[test]
    fn mcp_episode_save_without_nodes_keeps_draft_nodes() {
        let (conn, root) = (mem(), tmp("keepnodes"));
        episode_save(&conn, &root, "akunalia", sample_episode(), &Actor::App).unwrap();
        let meta_only = VnEpisodeV2 { slug: "ch06-dong-chi".into(), title_vi: "Tên mới".into(), entry_node_id: "n1".into(), ..Default::default() };
        let out = episode_save(&conn, &root, "akunalia", meta_only, &mcp()).unwrap();
        assert_eq!(out.title_vi, "Tên mới");
        assert_eq!(out.nodes.len(), 3, "câu nháp không bị xóa khi AI chỉ sửa thông tin tập");
        assert_eq!(episode_get(&root, "akunalia", "ch06-dong-chi").unwrap().nodes.len(), 3);
    }

    #[test]
    fn default_series_has_7_cast_colors() {
        let s = default_series("akunalia", "Akunalia");
        let ids: Vec<&str> = s.cast.iter().map(|c| c.id.as_str()).collect();
        assert_eq!(ids, ["okita", "unikey", "dona", "pha", "arya", "tom", "fiora"]);
        let colors: Vec<&str> = s.cast.iter().map(|c| c.color_hex.as_str()).collect();
        assert_eq!(colors, ["#ff4d5e", "#ff8a3d", "#ffd23f", "#3fd9b0", "#3aa8ff", "#5b6cff", "#b36bff"]);
        assert_eq!(s.routes.len(), 1);
        assert_eq!(s.routes[0].id, "chinh");
        assert_eq!(s.schema_version, "2");
    }

    #[test]
    fn rejects_bad_slugs() {
        let root = tmp("badslug");
        assert!(episode_get(&root, "..", "x1").is_err());
        assert!(series_get(&root, "/").is_err());
    }
}
