use crate::db::akunarch_projects_root;
use base64::Engine;
use chrono::Utc;
use rusqlite::{params, Connection, OptionalExtension};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::collections::HashMap;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, OnceLock};
use zip::write::SimpleFileOptions;

static MANIFEST_SLUG_LOCKS: OnceLock<Mutex<HashMap<String, Arc<Mutex<()>>>>> = OnceLock::new();

/// Per-slug mutex preventing concurrent Read-Modify-Write lost updates between UI/MCP and background `GpuJobQueue` callbacks.
pub fn project_manifest_lock(slug: &str) -> Arc<Mutex<()>> {
    let key = sanitize_project_slug(slug).unwrap_or_else(|_| slug.trim().to_ascii_lowercase());
    let map_mutex = MANIFEST_SLUG_LOCKS.get_or_init(|| Mutex::new(HashMap::new()));
    let mut map = map_mutex.lock().unwrap_or_else(|e| e.into_inner());
    map.entry(key)
        .or_insert_with(|| Arc::new(Mutex::new(())))
        .clone()
}

pub const PROJECT_SUBDIRS: &[&str] = &[
    "concepts",
    "audio",
    "clockwork",
    "manga_plates",
    "chunks",
    "stage_vn",
    "cinema",
    "dist",
];

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct MangaPlateCapture {
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub id: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub label: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub beauty_path: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub depth_path: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub width: u32,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub height: u32,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub created_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AiMeshEntry {
    pub file_name: String,
    pub stem: String,
    pub glb_path: String,
    pub size_bytes: u64,
    pub concept_path: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MangaPlateExportResult {
    pub plate: MangaPlateCapture,
    pub beauty_plate_path: String,
    pub depth_map_path: String,
    pub project: ProjectRecord,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ClockworkConfig {
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub parts: Vec<Value>,
    #[serde(default)]
    pub glb_path: Option<String>,
    #[serde(default)]
    pub intro_video_path: Option<String>,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none"
    )]
    pub mechanism_intro_video_path: Option<String>,
    #[serde(default = "default_version", deserialize_with = "deserialize_version")]
    pub pack_version: String,
    /// Kế hoạch VRAM v2 · C2: ảnh xem trước 1920×1080 render bằng Blender cho thẻ Chờ 2D.
    #[serde(default)]
    pub preview_render_path: Option<String>,
    /// P0: bản CƠ KHÍ (sa bàn đồng hồ, có animation `assemble` / `idle`) — `glb_path` vẫn là bản thật.
    #[serde(default)]
    pub mechanism_glb_path: Option<String>,
}

impl Default for ClockworkConfig {
    fn default() -> Self {
        Self {
            parts: Vec::new(),
            glb_path: None,
            intro_video_path: None,
            mechanism_intro_video_path: None,
            pack_version: default_version(),
            preview_render_path: None,
            mechanism_glb_path: None,
        }
    }
}

pub(crate) fn deserialize_null_default<'de, D, T>(deserializer: D) -> Result<T, D::Error>
where
    T: Default + serde::Deserialize<'de>,
    D: serde::Deserializer<'de>,
{
    Ok(Option::<T>::deserialize(deserializer)?.unwrap_or_default())
}

fn deserialize_opt_or_str<'de, D>(deserializer: D) -> Result<String, D::Error>
where
    D: serde::Deserializer<'de>,
{
    Ok(Option::<String>::deserialize(deserializer)?.unwrap_or_default())
}

macro_rules! impl_null_fallback_de {
    ($fn_name:ident, $ty:ty, $fallback:ident) => {
        fn $fn_name<'de, D>(deserializer: D) -> Result<$ty, D::Error>
        where
            D: serde::Deserializer<'de>,
        {
            Ok(Option::<$ty>::deserialize(deserializer)?.unwrap_or_else($fallback))
        }
    };
}

impl_null_fallback_de!(deserialize_unit_scale, f64, default_unit_scale);
impl_null_fallback_de!(deserialize_audio_zone_radius, f64, default_audio_zone_radius);
impl_null_fallback_de!(deserialize_audio_zone_volume, f64, default_audio_zone_volume);
impl_null_fallback_de!(deserialize_water_level, f64, default_water_level);
impl_null_fallback_de!(deserialize_foliage_density, f64, default_foliage_density);
impl_null_fallback_de!(deserialize_chunk_grid_res, usize, default_chunk_grid_res);
impl_null_fallback_de!(deserialize_cinema_fov, f64, default_cinema_fov);
impl_null_fallback_de!(deserialize_cinema_duration, f64, default_cinema_duration);
impl_null_fallback_de!(deserialize_cinema_fps, u32, default_cinema_fps);
impl_null_fallback_de!(deserialize_vfx_preset, String, default_vfx_preset);
impl_null_fallback_de!(deserialize_cinema_mood, String, default_cinema_mood);
impl_null_fallback_de!(deserialize_schema_version, String, default_schema_version);
impl_null_fallback_de!(deserialize_version, String, default_version);
impl_null_fallback_de!(deserialize_video_type, String, default_video_type);
impl_null_fallback_de!(deserialize_source_app, String, default_source_app);
impl_null_fallback_de!(deserialize_true, bool, default_true);
impl_null_fallback_de!(deserialize_world_size, f64, default_world_size);
impl_null_fallback_de!(deserialize_planet, String, default_planet);
impl_null_fallback_de!(deserialize_kind, String, default_kind);
impl_null_fallback_de!(deserialize_biome, String, default_biome);
impl_null_fallback_de!(deserialize_unlock_chapter, i32, default_unlock_chapter);

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ChunkPlacementItem {
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub id: String,
    #[serde(rename = "title", alias = "label", default, deserialize_with = "deserialize_null_default")]
    pub label: String,
    #[serde(
        rename = "slug",
        alias = "slug_ref",
        default,
        deserialize_with = "deserialize_opt_or_str"
    )]
    pub slug_ref: String,
    #[serde(alias = "model_path", default, deserialize_with = "deserialize_null_default")]
    pub glb_path: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub x: f64,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub y: f64,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub z: f64,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub rot_y_deg: f64,
    #[serde(default = "default_unit_scale", deserialize_with = "deserialize_unit_scale")]
    pub scale: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AmbientAudioZone {
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub id: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub label: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub audio_path: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub x: f64,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub z: f64,
    #[serde(default = "default_audio_zone_radius", deserialize_with = "deserialize_audio_zone_radius")]
    pub radius: f64,
    #[serde(default = "default_audio_zone_volume", deserialize_with = "deserialize_audio_zone_volume")]
    pub volume: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ChunkConfig {
    #[serde(default)]
    pub pack_zip_path: Option<String>,
    #[serde(default)]
    pub heightmap_path: Option<String>,
    #[serde(default)]
    pub splat_path: Option<String>,
    #[serde(default = "default_water_level", deserialize_with = "deserialize_water_level")]
    pub water_level: f64,
    #[serde(default = "default_foliage_density", deserialize_with = "deserialize_foliage_density")]
    pub foliage_density: f64,
    #[serde(default = "default_chunk_grid_res", deserialize_with = "deserialize_chunk_grid_res")]
    pub grid_resolution: usize,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub heightmap_values: Vec<f32>,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub placements: Vec<ChunkPlacementItem>,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub audio_zones: Vec<AmbientAudioZone>,
    #[serde(default = "default_version", deserialize_with = "deserialize_version")]
    pub pack_version: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub spawn_points: Vec<Value>,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub vn_triggers: Vec<Value>,
}

impl Default for ChunkConfig {
    fn default() -> Self {
        Self {
            pack_zip_path: None,
            heightmap_path: None,
            splat_path: None,
            water_level: default_water_level(),
            foliage_density: default_foliage_density(),
            grid_resolution: default_chunk_grid_res(),
            heightmap_values: Vec::new(),
            placements: Vec::new(),
            audio_zones: Vec::new(),
            pack_version: default_version(),
            spawn_points: Vec::new(),
            vn_triggers: Vec::new(),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct StageVnConfig {
    #[serde(default)]
    pub episode_zip_path: Option<String>,
    #[serde(default)]
    pub episode_title: Option<String>,
    #[serde(default)]
    pub episode_json_path: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CinemaCameraKeyframe {
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub id: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub time_sec: f64,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub pos: [f64; 3],
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub target: [f64; 3],
    #[serde(default = "default_cinema_fov", deserialize_with = "deserialize_cinema_fov")]
    pub fov_deg: f64,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub explode_pct: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CinemaSubtitleCue {
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub id: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub start_sec: f64,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub end_sec: f64,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub text_vi: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub text_en: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CinemaConfig {
    #[serde(default)]
    pub video_path: Option<String>,
    #[serde(default)]
    pub thumbnail_path: Option<String>,
    #[serde(default = "default_video_type", deserialize_with = "deserialize_video_type")]
    pub video_type: String,
    #[serde(default)]
    pub episode_number: Option<i32>,
    #[serde(default = "default_cinema_duration", deserialize_with = "deserialize_cinema_duration")]
    pub duration_sec: f64,
    #[serde(default = "default_cinema_fps", deserialize_with = "deserialize_cinema_fps")]
    pub fps: u32,
    #[serde(default = "default_cinema_mood", deserialize_with = "deserialize_cinema_mood")]
    pub mood: String,
    #[serde(default = "default_vfx_preset", deserialize_with = "deserialize_vfx_preset")]
    pub vfx_preset: String,
    #[serde(default)]
    pub vfx_overlay_path: Option<String>,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub comfyui_enabled: bool,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub comfyui_prompt: String,
    #[serde(default)]
    pub comfyui_workflow_path: Option<String>,
    #[serde(default)]
    pub source_glb_path: Option<String>,
    #[serde(default)]
    pub voice_track_path: Option<String>,
    #[serde(default)]
    pub bgm_track_path: Option<String>,
    #[serde(default)]
    pub mastered_audio_path: Option<String>,
    #[serde(default)]
    pub mastered_lufs: Option<f32>,
    #[serde(default)]
    pub mastered_true_peak_dbtp: Option<f32>,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub keyframes: Vec<CinemaCameraKeyframe>,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub subtitles: Vec<CinemaSubtitleCue>,
}

impl Default for CinemaConfig {
    fn default() -> Self {
        Self {
            video_path: None,
            thumbnail_path: None,
            video_type: default_video_type(),
            episode_number: None,
            duration_sec: default_cinema_duration(),
            fps: default_cinema_fps(),
            mood: default_cinema_mood(),
            vfx_preset: default_vfx_preset(),
            vfx_overlay_path: None,
            comfyui_enabled: false,
            comfyui_prompt: String::new(),
            comfyui_workflow_path: None,
            source_glb_path: None,
            voice_track_path: None,
            bgm_track_path: None,
            mastered_audio_path: None,
            mastered_lufs: None,
            mastered_true_peak_dbtp: None,
            keyframes: Vec::new(),
            subtitles: Vec::new(),
        }
    }
}

fn default_unit_scale() -> f64 {
    1.0
}
fn default_audio_zone_radius() -> f64 {
    45.0
}
fn default_audio_zone_volume() -> f64 {
    0.85
}
fn default_water_level() -> f64 {
    1.6
}
fn default_foliage_density() -> f64 {
    0.65
}
fn default_chunk_grid_res() -> usize {
    65
}
fn default_cinema_fov() -> f64 {
    38.0
}
fn default_cinema_duration() -> f64 {
    8.0
}
fn default_cinema_fps() -> u32 {
    24
}
fn default_cinema_mood() -> String {
    "golden_hour".to_string()
}
fn default_vfx_preset() -> String {
    "rune_sparks".to_string()
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SyncPolicyConfig {
    #[serde(default = "default_source_app", deserialize_with = "deserialize_source_app")]
    pub source_app: String,
    #[serde(default = "default_true", deserialize_with = "deserialize_true")]
    pub force_draft: bool,
}

impl Default for SyncPolicyConfig {
    fn default() -> Self {
        Self {
            source_app: default_source_app(),
            force_draft: true,
        }
    }
}

fn default_schema_version() -> String {
    "1.0".to_string()
}
fn default_version() -> String {
    "0.1.0".to_string()
}
fn default_video_type() -> String {
    "intro".to_string()
}
fn default_source_app() -> String {
    "Akunarch".to_string()
}
fn default_true() -> bool {
    true
}
fn default_world_size() -> f64 {
    256.0
}
fn default_planet() -> String {
    "akunalia".to_string()
}
fn default_kind() -> String {
    "clockwork".to_string()
}
fn default_biome() -> String {
    "temperate".to_string()
}
fn default_unlock_chapter() -> i32 {
    1
}

/// Canonical `project.akun.json` stored on disk in `E:\Akunarch\projects\<slug>\project.akun.json`.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProjectManifest {
    #[serde(default = "default_schema_version", deserialize_with = "deserialize_schema_version")]
    pub schema_version: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub slug: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub title: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub title_en: String,
    #[serde(default = "default_kind", deserialize_with = "deserialize_kind")]
    pub kind: String,
    #[serde(default = "default_planet", deserialize_with = "deserialize_planet")]
    pub planet: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub region_slug: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub era: String,
    #[serde(default)]
    pub era_year: Option<i64>,
    #[serde(default)]
    pub lat: Option<f64>,
    #[serde(default)]
    pub lng: Option<f64>,
    #[serde(default = "default_biome", deserialize_with = "deserialize_biome")]
    pub biome: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub chunk_x: i32,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub chunk_z: i32,
    #[serde(default = "default_world_size", deserialize_with = "deserialize_world_size")]
    pub world_size: f64,
    #[serde(default)]
    pub cowriter_entity_id: Option<i64>,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub cowriter_key: String,
    #[serde(default = "default_unlock_chapter", deserialize_with = "deserialize_unlock_chapter")]
    pub unlock_chapter: i32,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub description_vi: String,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub description_en: String,
    #[serde(default)]
    pub local_image_path: Option<String>,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub concept_paths: Vec<String>,
    #[serde(default)]
    pub bgm_audio_path: Option<String>,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub audio_paths: Vec<String>,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub manga_plates: Vec<MangaPlateCapture>,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub clockwork: ClockworkConfig,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub chunks: ChunkConfig,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub stage_vn: StageVnConfig,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub cinema: CinemaConfig,
    #[serde(default, deserialize_with = "deserialize_null_default")]
    pub sync_policy: SyncPolicyConfig,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProjectRecord {
    pub id: i64,
    pub slug: String,
    pub title: String,
    pub kind: String,
    pub planet: String,
    pub region_slug: String,
    pub cowriter_entity_id: Option<i64>,
    pub chapter_no: Option<i32>,
    pub folder_path: String,
    pub manifest_path: String,
    pub status: String,
    pub last_synced_at: Option<String>,
    pub created_at: String,
    pub updated_at: String,
    pub manifest: ProjectManifest,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub saved_path: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub manifest_error: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CreateProjectInput {
    pub slug: String,
    pub title: String,
    #[serde(default)]
    pub title_en: String,
    #[serde(default = "default_kind")]
    pub kind: String,
    #[serde(default = "default_planet")]
    pub planet: String,
    #[serde(default)]
    pub region_slug: String,
    #[serde(default)]
    pub era: String,
    pub era_year: Option<i64>,
    pub lat: Option<f64>,
    pub lng: Option<f64>,
    #[serde(default = "default_biome")]
    pub biome: String,
    #[serde(default)]
    pub chunk_x: i32,
    #[serde(default)]
    pub chunk_z: i32,
    pub cowriter_entity_id: Option<i64>,
    #[serde(default)]
    pub cowriter_key: String,
    pub unlock_chapter: Option<i32>,
    #[serde(default)]
    pub description_vi: String,
    #[serde(default)]
    pub description_en: String,
    pub local_image_path: Option<String>,
    #[serde(default)]
    pub concept_paths: Vec<String>,
    #[serde(default)]
    pub bgm_audio_path: Option<String>,
    #[serde(default)]
    pub glb_path: Option<String>,
}

fn fold_char_to_ascii(ch: char) -> Option<char> {
    if ch.is_ascii_alphanumeric() {
        return Some(ch.to_ascii_lowercase());
    }
    let mapped = match ch {
        'à' | 'á' | 'ạ' | 'ả' | 'ã' | 'â' | 'ầ' | 'ấ' | 'ậ' | 'ẩ' | 'ẫ' | 'ă' | 'ằ' | 'ắ'
        | 'ặ' | 'ẳ' | 'ẵ' | 'À' | 'Á' | 'Ạ' | 'Ả' | 'Ã' | 'Â' | 'Ầ' | 'Ấ' | 'Ậ' | 'Ẩ' | 'Ẫ'
        | 'Ă' | 'Ằ' | 'Ắ' | 'Ặ' | 'Ẳ' | 'Ẵ' | 'ä' | 'Ä' | 'å' | 'Å' => 'a',
        'è' | 'é' | 'ẹ' | 'ẻ' | 'ẽ' | 'ê' | 'ề' | 'ế' | 'ệ' | 'ể' | 'ễ' | 'È' | 'É' | 'Ẹ'
        | 'Ẻ' | 'Ẽ' | 'Ê' | 'Ề' | 'Ế' | 'Ệ' | 'Ể' | 'Ễ' | 'ë' | 'Ë' => 'e',
        'ì' | 'í' | 'ị' | 'ỉ' | 'ĩ' | 'Ì' | 'Í' | 'Ị' | 'Ỉ' | 'Ĩ' | 'î' | 'ï' | 'Î' | 'Ï' => 'i',
        'ò' | 'ó' | 'ọ' | 'ỏ' | 'õ' | 'ô' | 'ồ' | 'ố' | 'ộ' | 'ổ' | 'ỗ' | 'ơ' | 'ờ' | 'ớ'
        | 'ợ' | 'ở' | 'ỡ' | 'Ò' | 'Ó' | 'Ọ' | 'Ỏ' | 'Õ' | 'Ô' | 'Ồ' | 'Ố' | 'Ộ' | 'Ổ' | 'Ỗ'
        | 'Ơ' | 'Ờ' | 'Ớ' | 'Ợ' | 'Ở' | 'Ỡ' | 'ö' | 'Ö' => 'o',
        'ù' | 'ú' | 'ụ' | 'ủ' | 'ũ' | 'ư' | 'ừ' | 'ứ' | 'ự' | 'ử' | 'ữ' | 'Ù' | 'Ú' | 'Ụ'
        | 'Ủ' | 'Ũ' | 'Ư' | 'Ừ' | 'Ứ' | 'Ự' | 'Ử' | 'Ữ' | 'ü' | 'Ü' | 'û' | 'Û' => 'u',
        'ỳ' | 'ý' | 'ỵ' | 'ỷ' | 'ỹ' | 'Ỳ' | 'Ý' | 'Ỵ' | 'Ỷ' | 'Ỹ' => 'y',
        'đ' | 'Đ' => 'd',
        'ç' | 'Ç' => 'c',
        'ñ' | 'Ñ' => 'n',
        _ => return None,
    };
    Some(mapped)
}

/// Sanitizes and validates a project slug (`[a-z0-9-]+`), folding Vietnamese/Latin diacritics,
/// blocking empty slugs, path traversal, and Windows reserved device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1..9`, `LPT1..9`).
pub fn sanitize_project_slug(raw: &str) -> Result<String, String> {
    let mut out = String::with_capacity(raw.len());
    let mut prev_dash = false;
    for ch in raw.trim().chars() {
        if let Some(ascii) = fold_char_to_ascii(ch) {
            out.push(ascii);
            prev_dash = false;
        } else if matches!(ch, '-' | '_' | ' ' | '.' | '/' | '\\' | ':')
            && !out.is_empty()
            && !prev_dash
        {
            out.push('-');
            prev_dash = true;
        }
    }
    while out.ends_with('-') {
        out.pop();
    }
    if out.len() < 2 {
        return Err("Slug dự án phải dài tối thiểu 2 ký tự chữ/số ASCII (ví dụ: temple-of-zyberon).".to_string());
    }
    if out.len() > 80 {
        out.truncate(80);
        while out.ends_with('-') {
            out.pop();
        }
    }
    let upper = out.to_ascii_uppercase();
    const RESERVED: &[&str] = &[
        "CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8",
        "COM9", "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
    ];
    if RESERVED.contains(&upper.as_str()) {
        return Err(format!("Slug '{out}' trùng tên thiết bị hệ thống Windows bị cấm."));
    }
    Ok(out)
}

pub fn validate_kind(kind: &str) -> Result<String, String> {
    let k = kind.trim().to_ascii_lowercase();
    if matches!(k.as_str(), "clockwork" | "open_world" | "vn_episode" | "cinema") {
        Ok(k)
    } else {
        Err(format!(
            "Loại dự án '{kind}' không hợp lệ (chỉ nhận clockwork | open_world | vn_episode | cinema)."
        ))
    }
}

pub fn validate_planet(planet: &str) -> Result<String, String> {
    let p = planet.trim().to_ascii_lowercase();
    if matches!(p.as_str(), "akunalia" | "earth") {
        Ok(p)
    } else {
        Err(format!(
            "Hành tinh '{planet}' không hợp lệ (chỉ nhận akunalia | earth)."
        ))
    }
}

pub fn ensure_project_folder_tree(projects_root: &Path, slug: &str) -> Result<PathBuf, String> {
    std::fs::create_dir_all(projects_root)
        .map_err(|e| format!("Không tạo được thư mục gốc projects {}: {e}", projects_root.display()))?;
    let folder = projects_root.join(slug);
    std::fs::create_dir_all(&folder)
        .map_err(|e| format!("Không tạo được thư mục dự án {}: {e}", folder.display()))?;
    for sub in PROJECT_SUBDIRS {
        std::fs::create_dir_all(folder.join(sub))
            .map_err(|e| format!("Không tạo được thư mục con {sub}: {e}"))?;
    }
    Ok(folder)
}

fn ensure_unique_open_world_coords(
    conn: &Connection,
    current_slug: &str,
    planet: &str,
    chunk_x: i32,
    chunk_z: i32,
) -> Result<(), String> {
    for other in list_projects(conn)? {
        if !other.slug.eq_ignore_ascii_case(current_slug)
            && other.manifest.kind == "open_world"
            && other.manifest.planet.eq_ignore_ascii_case(planet)
            && other.manifest.chunk_x == chunk_x
            && other.manifest.chunk_z == chunk_z
        {
            return Err(format!(
                "Ô bản đồ [{chunk_x}, {chunk_z}] trên hành tinh '{planet}' đã thuộc về dự án '{}'. Hãy chọn tọa độ [X, Z] khác hoặc mở dự án hiện có.",
                other.slug
            ));
        }
    }
    Ok(())
}

fn default_cinema_starter_config(title: &str, title_en: &str) -> CinemaConfig {
    let mut cfg = CinemaConfig::default();
    let dur = cfg.duration_sec;
    cfg.keyframes = vec![
        CinemaCameraKeyframe {
            id: "kf_01".to_string(),
            time_sec: 0.0,
            pos: [22.0, 12.5, 24.0],
            target: [0.0, 3.2, 0.0],
            fov_deg: 38.0,
            explode_pct: 0.0,
        },
        CinemaCameraKeyframe {
            id: "kf_02".to_string(),
            time_sec: (dur * 0.5 * 10.0).round() / 10.0,
            pos: [12.0, 8.2, 16.0],
            target: [0.0, 4.0, 0.0],
            fov_deg: 36.0,
            explode_pct: 20.0,
        },
        CinemaCameraKeyframe {
            id: "kf_03".to_string(),
            time_sec: dur,
            pos: [-14.0, 9.5, 18.0],
            target: [0.0, 3.5, 0.0],
            fov_deg: 35.0,
            explode_pct: 0.0,
        },
    ];
    let en_line = if title_en.trim().is_empty() {
        format!("{title} awakens beneath morning mist.")
    } else {
        format!("{title_en} awakens beneath morning mist.")
    };
    cfg.subtitles = vec![
        CinemaSubtitleCue {
            id: "sub_01".to_string(),
            start_sec: 0.4,
            end_sec: (dur * 0.48).min(dur - 0.5),
            text_vi: format!("Giữa sương sớm ngàn năm, {title} dần hiện rõ từng đường nét đá cổ."),
            text_en: en_line,
        },
        CinemaSubtitleCue {
            id: "sub_02".to_string(),
            start_sec: (dur * 0.52).min(dur - 0.4),
            end_sec: (dur - 0.2).max(1.5),
            text_vi: "Dòng thần năng thức tỉnh, khắc ghi dấu ấn khởi nguyên vào lòng đại địa.".to_string(),
            text_en: "Arcane currents awaken, etching the primordial seal into the realm.".to_string(),
        },
    ];
    cfg
}

pub fn create_project(conn: &Connection, input: CreateProjectInput) -> Result<ProjectRecord, String> {
    create_project_in_root(conn, &akunarch_projects_root(), input)
}

pub fn create_project_in_root(
    conn: &Connection,
    projects_root: &Path,
    input: CreateProjectInput,
) -> Result<ProjectRecord, String> {
    let slug = sanitize_project_slug(&input.slug)?;
    let title = input.title.trim().to_string();
    if title.is_empty() {
        return Err("Tên dự án không được để trống.".to_string());
    }
    let kind = validate_kind(&input.kind)?;
    let planet = validate_planet(&input.planet)?;

    with_slug_locks(&slug, None, || {
        let existing: Option<i64> = conn
            .query_row(
                "SELECT id FROM projects WHERE slug = ?1",
                params![slug],
                |r| r.get(0),
            )
            .optional()
            .map_err(|e| e.to_string())?;
        if existing.is_some() {
            return Err(format!("Dự án có slug '{slug}' đã tồn tại trong Akunarch."));
        }
        if kind == "open_world" {
            ensure_unique_open_world_coords(conn, &slug, &planet, input.chunk_x, input.chunk_z)?;
        }

        let folder = ensure_project_folder_tree(projects_root, &slug)?;
        let unlock_chapter = input.unlock_chapter.unwrap_or(1).max(1);

        let cinema_cfg = if kind == "cinema" {
            default_cinema_starter_config(&title, &input.title_en)
        } else {
            CinemaConfig::default()
        };

        let mut manifest = ProjectManifest {
            schema_version: "2.0".to_string(),
            slug: slug.clone(),
            title: title.clone(),
            title_en: input.title_en.trim().to_string(),
            kind: kind.clone(),
            planet: planet.clone(),
            region_slug: input.region_slug.trim().to_string(),
            era: input.era.trim().to_string(),
            era_year: input.era_year,
            lat: input.lat,
            lng: input.lng,
            biome: if input.biome.trim().is_empty() {
                "temperate".to_string()
            } else {
                input.biome.trim().to_string()
            },
            chunk_x: input.chunk_x,
            chunk_z: input.chunk_z,
            world_size: 256.0,
            cowriter_entity_id: input.cowriter_entity_id,
            cowriter_key: input.cowriter_key.trim().to_string(),
            unlock_chapter,
            description_vi: input.description_vi.trim().to_string(),
            description_en: input.description_en.trim().to_string(),
            local_image_path: input
                .local_image_path
                .as_deref()
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .map(String::from),
            concept_paths: input.concept_paths,
            bgm_audio_path: input
                .bgm_audio_path
                .as_deref()
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .map(String::from),
            audio_paths: Vec::new(),
            manga_plates: Vec::new(),
            clockwork: ClockworkConfig {
                glb_path: input
                    .glb_path
                    .as_deref()
                    .map(str::trim)
                    .filter(|s| !s.is_empty())
                    .map(String::from),
                ..ClockworkConfig::default()
            },
            chunks: ChunkConfig::default(),
            stage_vn: StageVnConfig::default(),
            cinema: cinema_cfg,
            sync_policy: SyncPolicyConfig {
                source_app: "Akunarch".to_string(),
                force_draft: true,
            },
        };
        normalize_manifest_paths(&mut manifest, &folder, projects_root);

        write_manifest_file(&folder, &manifest)?;
        let tx = conn
            .unchecked_transaction()
            .map_err(|e| format!("Lỗi mở transaction akunarch.db: {e}"))?;
        upsert_project_row_from_manifest(&tx, &folder, &manifest, true)?;
        tx.commit()
            .map_err(|e| format!("Lỗi commit dự án mới vào akunarch.db: {e}"))?;
        get_project_by_slug(conn, &slug)?
            .ok_or_else(|| "Không đọc lại được dự án vừa tạo.".to_string())
    })
}

pub fn update_project_manifest(
    conn: &Connection,
    original_slug: Option<&str>,
    mut manifest: ProjectManifest,
) -> Result<ProjectRecord, String> {
    update_project_manifest_in_root(
        conn,
        &akunarch_projects_root(),
        original_slug,
        &mut manifest,
    )
}

pub(crate) fn strip_prefix_ci(cur: &Path, base: &Path) -> Option<PathBuf> {
    #[cfg(windows)]
    {
        let mut cur_comps = cur.components();
        for base_comp in base.components() {
            let fc = cur_comps.next()?;
            let a = fc.as_os_str().to_string_lossy();
            let b = base_comp.as_os_str().to_string_lossy();
            if !a.eq_ignore_ascii_case(&b) {
                return None;
            }
        }
        let mut out = PathBuf::new();
        for rem in cur_comps {
            out.push(rem.as_os_str());
        }
        Some(out)
    }
    #[cfg(not(windows))]
    {
        cur.strip_prefix(base).ok().map(Path::to_path_buf)
    }
}

pub(crate) fn path_starts_with_ci(cur: &Path, base: &Path) -> bool {
    strip_prefix_ci(cur, base).is_some()
}

fn normalize_single_path_str(raw: &str, project_folder: &Path, projects_root: &Path) -> String {
    let trimmed = raw.trim();
    if trimmed.is_empty() {
        return String::new();
    }
    let p = Path::new(trimmed);
    if p.is_absolute() {
        return trimmed.to_string();
    }
    // Hỗ trợ đường dẫn tương đối kiểu `projects\<slug>\audio\theme.flac` hoặc `audio\theme.flac`
    let stripped = trimmed
        .strip_prefix("projects\\")
        .or_else(|| trimmed.strip_prefix("projects/"))
        .unwrap_or(trimmed);
    let cand_in_root = projects_root.join(stripped);
    if cand_in_root.exists() {
        return cand_in_root.to_string_lossy().to_string();
    }
    let cand_in_proj = project_folder.join(trimmed);
    if cand_in_proj.exists() {
        return cand_in_proj.to_string_lossy().to_string();
    }
    if let Some(workspace_parent) = projects_root.parent() {
        let cand_ws = workspace_parent.join(trimmed);
        if cand_ws.exists() {
            return cand_ws.to_string_lossy().to_string();
        }
    }
    trimmed.to_string()
}

fn clean_opt_path(opt: &mut Option<String>, project_folder: &Path, projects_root: &Path) {
    let normalized = opt
        .as_deref()
        .map(|s| normalize_single_path_str(s, project_folder, projects_root))
        .filter(|s| !s.is_empty());
    *opt = normalized;
}

fn normalize_manifest_paths(manifest: &mut ProjectManifest, project_folder: &Path, projects_root: &Path) {
    clean_opt_path(&mut manifest.local_image_path, project_folder, projects_root);
    manifest.concept_paths = manifest
        .concept_paths
        .iter()
        .map(|s| normalize_single_path_str(s, project_folder, projects_root))
        .filter(|s| !s.is_empty())
        .collect();
    clean_opt_path(&mut manifest.bgm_audio_path, project_folder, projects_root);
    manifest.audio_paths = manifest
        .audio_paths
        .iter()
        .map(|s| normalize_single_path_str(s, project_folder, projects_root))
        .filter(|s| !s.is_empty())
        .collect();
    clean_opt_path(&mut manifest.clockwork.glb_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.clockwork.preview_render_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.clockwork.mechanism_glb_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.clockwork.intro_video_path, project_folder, projects_root);
    clean_opt_path(
        &mut manifest.clockwork.mechanism_intro_video_path,
        project_folder,
        projects_root,
    );
    clean_opt_path(&mut manifest.chunks.pack_zip_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.chunks.heightmap_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.chunks.splat_path, project_folder, projects_root);
    for pl in &mut manifest.chunks.placements {
        pl.glb_path = normalize_single_path_str(&pl.glb_path, project_folder, projects_root);
    }
    for az in &mut manifest.chunks.audio_zones {
        az.audio_path = normalize_single_path_str(&az.audio_path, project_folder, projects_root);
    }
    clean_opt_path(&mut manifest.stage_vn.episode_zip_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.stage_vn.episode_json_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.stage_vn.episode_title, project_folder, projects_root);
    clean_opt_path(&mut manifest.cinema.video_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.cinema.thumbnail_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.cinema.vfx_overlay_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.cinema.comfyui_workflow_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.cinema.source_glb_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.cinema.voice_track_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.cinema.bgm_track_path, project_folder, projects_root);
    clean_opt_path(&mut manifest.cinema.mastered_audio_path, project_folder, projects_root);
}

fn relocate_single_path(p: &mut String, old_folder: &Path, new_folder: &Path) -> bool {
    let cur = Path::new(p.trim());
    if let Some(rel) = strip_prefix_ci(cur, old_folder) {
        *p = new_folder.join(rel).to_string_lossy().to_string();
        return true;
    }
    false
}

fn relocate_opt_path(opt: &mut Option<String>, old_folder: &Path, new_folder: &Path) -> bool {
    if let Some(ref mut s) = opt {
        return relocate_single_path(s, old_folder, new_folder);
    }
    false
}

fn relocate_json_value_paths(val: &mut Value, old_folder: &Path, new_folder: &Path) -> bool {
    match val {
        Value::String(s) => relocate_single_path(s, old_folder, new_folder),
        Value::Array(arr) => {
            let mut changed = false;
            for item in arr {
                changed |= relocate_json_value_paths(item, old_folder, new_folder);
            }
            changed
        }
        Value::Object(map) => {
            let mut changed = false;
            for v in map.values_mut() {
                changed |= relocate_json_value_paths(v, old_folder, new_folder);
            }
            changed
        }
        _ => false,
    }
}

fn relocate_vn_episode_on_disk(old_folder: &Path, new_folder: &Path) {
    if old_folder == new_folder {
        return;
    }
    let ep_path = new_folder.join("stage_vn").join("episode.json");
    let Ok(raw) = std::fs::read_to_string(&ep_path) else {
        return;
    };
    let Ok(mut val) = serde_json::from_str::<Value>(&raw) else {
        return;
    };
    let mut changed = relocate_json_value_paths(&mut val, old_folder, new_folder);
    if let (Some(old_slug), Some(new_slug)) = (
        old_folder.file_name().and_then(|n| n.to_str()),
        new_folder.file_name().and_then(|n| n.to_str()),
    ) {
        if let Some(obj) = val.as_object_mut() {
            for slug_key in ["slug", "episode_slug"] {
                if obj.get(slug_key).and_then(Value::as_str) == Some(old_slug) {
                    obj.insert(slug_key.to_string(), Value::String(new_slug.to_string()));
                    changed = true;
                }
            }
        }
    }
    if changed {
        if let Ok(pretty) = serde_json::to_string_pretty(&val) {
            let tmp = new_folder.join("stage_vn").join("episode.json.tmp");
            if std::fs::write(&tmp, format!("{pretty}\n")).is_ok() {
                let _ = std::fs::rename(&tmp, &ep_path);
            } else {
                let _ = std::fs::remove_file(&tmp);
            }
        }
    }
}

fn relocate_manifest_paths(
    manifest: &mut ProjectManifest,
    old_folder: &Path,
    new_folder: &Path,
) -> bool {
    if old_folder == new_folder {
        return false;
    }
    let mut changed = false;
    changed |= relocate_opt_path(&mut manifest.local_image_path, old_folder, new_folder);
    for cp in &mut manifest.concept_paths {
        changed |= relocate_single_path(cp, old_folder, new_folder);
    }
    changed |= relocate_opt_path(&mut manifest.bgm_audio_path, old_folder, new_folder);
    for ap in &mut manifest.audio_paths {
        changed |= relocate_single_path(ap, old_folder, new_folder);
    }
    for mp in &mut manifest.manga_plates {
        changed |= relocate_single_path(&mut mp.beauty_path, old_folder, new_folder);
        changed |= relocate_single_path(&mut mp.depth_path, old_folder, new_folder);
    }
    changed |= relocate_opt_path(&mut manifest.clockwork.glb_path, old_folder, new_folder);
    changed |= relocate_opt_path(
        &mut manifest.clockwork.preview_render_path,
        old_folder,
        new_folder,
    );
    changed |= relocate_opt_path(
        &mut manifest.clockwork.mechanism_glb_path,
        old_folder,
        new_folder,
    );
    changed |= relocate_opt_path(
        &mut manifest.clockwork.intro_video_path,
        old_folder,
        new_folder,
    );
    changed |= relocate_opt_path(
        &mut manifest.clockwork.mechanism_intro_video_path,
        old_folder,
        new_folder,
    );
    for part in &mut manifest.clockwork.parts {
        changed |= relocate_json_value_paths(part, old_folder, new_folder);
    }
    changed |= relocate_opt_path(&mut manifest.chunks.pack_zip_path, old_folder, new_folder);
    changed |= relocate_opt_path(&mut manifest.chunks.heightmap_path, old_folder, new_folder);
    changed |= relocate_opt_path(&mut manifest.chunks.splat_path, old_folder, new_folder);
    for pl in &mut manifest.chunks.placements {
        changed |= relocate_single_path(&mut pl.glb_path, old_folder, new_folder);
    }
    for az in &mut manifest.chunks.audio_zones {
        changed |= relocate_single_path(&mut az.audio_path, old_folder, new_folder);
    }
    for trig in &mut manifest.chunks.vn_triggers {
        changed |= relocate_json_value_paths(trig, old_folder, new_folder);
    }
    changed |= relocate_opt_path(
        &mut manifest.stage_vn.episode_zip_path,
        old_folder,
        new_folder,
    );
    changed |= relocate_opt_path(
        &mut manifest.stage_vn.episode_json_path,
        old_folder,
        new_folder,
    );
    changed |= relocate_opt_path(&mut manifest.cinema.video_path, old_folder, new_folder);
    changed |= relocate_opt_path(&mut manifest.cinema.thumbnail_path, old_folder, new_folder);
    changed |= relocate_opt_path(&mut manifest.cinema.vfx_overlay_path, old_folder, new_folder);
    changed |= relocate_opt_path(
        &mut manifest.cinema.comfyui_workflow_path,
        old_folder,
        new_folder,
    );
    changed |= relocate_opt_path(&mut manifest.cinema.source_glb_path, old_folder, new_folder);
    changed |= relocate_opt_path(&mut manifest.cinema.voice_track_path, old_folder, new_folder);
    changed |= relocate_opt_path(&mut manifest.cinema.bgm_track_path, old_folder, new_folder);
    changed |= relocate_opt_path(
        &mut manifest.cinema.mastered_audio_path,
        old_folder,
        new_folder,
    );
    changed
}

fn with_slug_locks<T, F: FnOnce() -> Result<T, String>>(
    slug_a: &str,
    slug_b: Option<&str>,
    f: F,
) -> Result<T, String> {
    let key_a = sanitize_project_slug(slug_a).unwrap_or_else(|_| slug_a.trim().to_ascii_lowercase());
    let key_b = slug_b
        .map(|b| sanitize_project_slug(b).unwrap_or_else(|_| b.trim().to_ascii_lowercase()))
        .filter(|b| !b.is_empty() && *b != key_a);
    if let Some(kb) = key_b {
        let (first_key, second_key) = if key_a <= kb {
            (key_a.as_str(), kb.as_str())
        } else {
            (kb.as_str(), key_a.as_str())
        };
        let l1 = project_manifest_lock(first_key);
        let l2 = project_manifest_lock(second_key);
        let _g1 = l1.lock().unwrap_or_else(|e| e.into_inner());
        let _g2 = l2.lock().unwrap_or_else(|e| e.into_inner());
        f()
    } else {
        let l1 = project_manifest_lock(&key_a);
        let _g1 = l1.lock().unwrap_or_else(|e| e.into_inner());
        f()
    }
}

/// Strictly reads and parses `<folder>/project.akun.json`.
/// Never fabricates an empty fallback `ProjectManifest` — protects against wiping data if the file is 0-byte or malformed.
pub fn read_manifest_strict(folder: &Path) -> Result<ProjectManifest, String> {
    let manifest_path = folder.join("project.akun.json");
    let raw = std::fs::read_to_string(&manifest_path).map_err(|e| {
        format!(
            "Không đọc được hồ sơ dự án tại {}: {e}",
            manifest_path.display()
        )
    })?;
    if raw.trim().is_empty() {
        return Err(format!(
            "Hồ sơ dự án tại {} đang rỗng (0 byte); từ chối ghi đè bằng cấu hình mặc định.",
            manifest_path.display()
        ));
    }
    serde_json::from_str::<ProjectManifest>(&raw).map_err(|e| {
        format!(
            "Lỗi cú pháp JSON trong {}: {e}",
            manifest_path.display()
        )
    })
}

/// Synchronized Read-Modify-Write helper for background workers (`GpuJobQueue`) and partial updates.
pub fn mutate_project_manifest<F>(
    conn: &Connection,
    slug: &str,
    mutate_fn: F,
) -> Result<ProjectRecord, String>
where
    F: FnOnce(&mut ProjectManifest) -> Result<(), String>,
{
    mutate_project_manifest_in_root(conn, &akunarch_projects_root(), slug, mutate_fn)
}

pub fn mutate_project_manifest_in_root<F>(
    conn: &Connection,
    projects_root: &Path,
    slug: &str,
    mutate_fn: F,
) -> Result<ProjectRecord, String>
where
    F: FnOnce(&mut ProjectManifest) -> Result<(), String>,
{
    let clean_slug = sanitize_project_slug(slug)?;
    with_slug_locks(&clean_slug, None, || {
        let mut proj = get_project_by_slug(conn, &clean_slug)?
            .ok_or_else(|| format!("Không tìm thấy dự án '{clean_slug}'."))?;
        mutate_fn(&mut proj.manifest)?;
        let target_slug = sanitize_project_slug(&proj.manifest.slug)?;
        if target_slug != clean_slug {
            return Err("mutate_project_manifest không cho phép đổi slug trực tiếp.".to_string());
        }
        update_project_manifest_locked(conn, projects_root, Some(&clean_slug), &mut proj.manifest)
    })
}

/// Deep-merges a partial JSON `patch` into `base`: JSON objects recurse; arrays, primitives, and `null` replace.
pub fn merge_json_patch(base: &mut Value, patch: &Value) {
    match (base, patch) {
        (Value::Object(base_map), Value::Object(patch_map)) => {
            for (k, v) in patch_map {
                if v.is_object() {
                    let entry = base_map
                        .entry(k.clone())
                        .or_insert_with(|| Value::Object(serde_json::Map::new()));
                    if entry.is_object() {
                        merge_json_patch(entry, v);
                        continue;
                    }
                }
                base_map.insert(k.clone(), v.clone());
            }
        }
        (b, p) => {
            *b = p.clone();
        }
    }
}

pub fn patch_project_manifest(
    conn: &Connection,
    slug: &str,
    patch: Value,
) -> Result<ProjectRecord, String> {
    patch_project_manifest_in_root(conn, &akunarch_projects_root(), slug, patch)
}

pub fn patch_project_manifest_in_root(
    conn: &Connection,
    projects_root: &Path,
    slug: &str,
    patch: Value,
) -> Result<ProjectRecord, String> {
    if !patch.is_object() {
        return Err("Dữ liệu cập nhật từng phần (patch) phải là một đối tượng JSON.".to_string());
    }
    let clean_slug = sanitize_project_slug(slug)?;
    let requested_new_slug = patch
        .get("slug")
        .and_then(Value::as_str)
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(sanitize_project_slug)
        .transpose()?;
    with_slug_locks(&clean_slug, requested_new_slug.as_deref(), || {
        let proj = get_project_by_slug(conn, &clean_slug)?
            .ok_or_else(|| format!("Không tìm thấy dự án '{clean_slug}'."))?;
        let mut base_val = serde_json::to_value(&proj.manifest)
            .map_err(|e| format!("Lỗi tuần tự hóa manifest gốc: {e}"))?;
        merge_json_patch(&mut base_val, &patch);
        let mut merged_manifest: ProjectManifest = serde_json::from_value(base_val)
            .map_err(|e| format!("Dữ liệu patch không khớp lược đồ ProjectManifest: {e}"))?;
        if merged_manifest.slug.trim().is_empty() {
            merged_manifest.slug = clean_slug.clone();
        }
        update_project_manifest_locked(conn, projects_root, Some(&clean_slug), &mut merged_manifest)
    })
}

pub fn update_project_manifest_in_root(
    conn: &Connection,
    projects_root: &Path,
    original_slug: Option<&str>,
    manifest: &mut ProjectManifest,
) -> Result<ProjectRecord, String> {
    let new_slug = sanitize_project_slug(&manifest.slug)?;
    let lookup_slug = original_slug
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .and_then(|s| sanitize_project_slug(s).ok())
        .unwrap_or_else(|| new_slug.clone());
    with_slug_locks(&lookup_slug, Some(&new_slug), || {
        update_project_manifest_locked(conn, projects_root, Some(&lookup_slug), manifest)
    })
}

fn update_project_manifest_locked(
    conn: &Connection,
    projects_root: &Path,
    original_slug: Option<&str>,
    manifest: &mut ProjectManifest,
) -> Result<ProjectRecord, String> {
    let new_slug = sanitize_project_slug(&manifest.slug)?;
    manifest.slug = new_slug.clone();
    if manifest.title.trim().is_empty() {
        return Err("Tên dự án không được để trống.".to_string());
    }
    manifest.title = manifest.title.trim().to_string();
    manifest.kind = validate_kind(&manifest.kind)?;
    manifest.planet = validate_planet(&manifest.planet)?;
    manifest.unlock_chapter = manifest.unlock_chapter.max(1);
    if manifest.sync_policy.source_app.trim().is_empty() {
        manifest.sync_policy.source_app = "Akunarch".to_string();
    }

    let lookup_slug = original_slug
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .and_then(|s| sanitize_project_slug(s).ok())
        .unwrap_or_else(|| new_slug.clone());

    let prev_db_row: Option<(String, String, String)> = conn
        .query_row(
            "SELECT folder_path, kind, planet FROM projects WHERE slug = ?1",
            params![lookup_slug],
            |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
        )
        .optional()
        .map_err(|e| e.to_string())?;
    let prev_disk_manifest = prev_db_row
        .as_ref()
        .and_then(|(fp, _, _)| read_manifest_strict(Path::new(fp)).ok());

    if manifest.kind == "open_world" {
        ensure_unique_open_world_coords(
            conn,
            &lookup_slug,
            &manifest.planet,
            manifest.chunk_x,
            manifest.chunk_z,
        )?;
    }

    if lookup_slug != new_slug {
        let taken: Option<i64> = conn
            .query_row(
                "SELECT id FROM projects WHERE slug = ?1",
                params![new_slug],
                |r| r.get(0),
            )
            .optional()
            .map_err(|e| e.to_string())?;
        if taken.is_some() {
            return Err(format!(
                "Không thể đổi sang slug '{new_slug}' vì dự án khác đã sử dụng slug này."
            ));
        }
        let target_folder = projects_root.join(&new_slug);
        if !lookup_slug.eq_ignore_ascii_case(&new_slug) && target_folder.exists() {
            return Err(format!(
                "Thư mục dự án '{}' đã tồn tại trên ổ đĩa.",
                target_folder.display()
            ));
        }
        let old_folder = prev_db_row
            .as_ref()
            .map(|(fp, _, _)| PathBuf::from(fp))
            .unwrap_or_else(|| projects_root.join(&lookup_slug));
        if old_folder.exists() && !lookup_slug.eq_ignore_ascii_case(&new_slug) {
            std::fs::rename(&old_folder, &target_folder).map_err(|e| {
                format!(
                    "Không đổi tên được thư mục dự án sang {}: {e}",
                    target_folder.display()
                )
            })?;
        }
        relocate_manifest_paths(manifest, &old_folder, &target_folder);
        relocate_vn_episode_on_disk(&old_folder, &target_folder);
    }

    let folder = ensure_project_folder_tree(projects_root, &manifest.slug)?;
    normalize_manifest_paths(manifest, &folder, projects_root);
    write_manifest_file(&folder, manifest)?;

    let tx = conn
        .unchecked_transaction()
        .map_err(|e| format!("Lỗi mở transaction akunarch.db: {e}"))?;
    if lookup_slug != new_slug {
        tx.execute(
            "UPDATE projects SET slug = ?2, folder_path = ?3 WHERE slug = ?1",
            params![
                lookup_slug,
                new_slug,
                folder.to_string_lossy().to_string()
            ],
        )
        .map_err(|e| format!("Lỗi cập nhật slug dự án trong akunarch.db: {e}"))?;
    }
    upsert_project_row_from_manifest(&tx, &folder, manifest, true)?;

    if let Some(prev_m) = prev_disk_manifest {
        if prev_m.kind == "open_world"
            && (manifest.kind != "open_world"
                || manifest.planet != prev_m.planet
                || manifest.chunk_x != prev_m.chunk_x
                || manifest.chunk_z != prev_m.chunk_z)
        {
            let still_owned = list_projects(&tx)?.iter().any(|other| {
                other.slug != new_slug
                    && other.manifest.kind == "open_world"
                    && other.manifest.planet == prev_m.planet
                    && other.manifest.chunk_x == prev_m.chunk_x
                    && other.manifest.chunk_z == prev_m.chunk_z
            });
            if !still_owned {
                let _ = tx.execute(
                    "DELETE FROM world_chunks WHERE planet = ?1 AND chunk_x = ?2 AND chunk_z = ?3",
                    params![prev_m.planet, prev_m.chunk_x, prev_m.chunk_z],
                );
            }
        }
    }
    tx.commit()
        .map_err(|e| format!("Lỗi commit cập nhật dự án vào akunarch.db: {e}"))?;

    get_project_by_slug(conn, &manifest.slug)?
        .ok_or_else(|| "Không tìm thấy dự án sau khi cập nhật.".to_string())
}

fn write_manifest_file(folder: &Path, manifest: &ProjectManifest) -> Result<PathBuf, String> {
    let manifest_path = folder.join("project.akun.json");
    let tmp_path = folder.join("project.akun.json.tmp");
    let pretty = serde_json::to_string_pretty(manifest)
        .map_err(|e| format!("Lỗi tuần tự hóa project.akun.json: {e}"))?;
    let payload = format!("{pretty}\n");
    let write_res = (|| -> std::io::Result<()> {
        let mut file = std::fs::File::create(&tmp_path)?;
        file.write_all(payload.as_bytes())?;
        file.sync_all()?;
        Ok(())
    })();
    if let Err(e) = write_res {
        let _ = std::fs::remove_file(&tmp_path);
        return Err(format!("Không ghi được file tạm {}: {e}", tmp_path.display()));
    }
    if let Err(e) = std::fs::rename(&tmp_path, &manifest_path) {
        let _ = std::fs::remove_file(&tmp_path);
        return Err(format!("Không thay thế nguyên tử {}: {e}", manifest_path.display()));
    }
    Ok(manifest_path)
}

fn upsert_project_row_from_manifest(
    conn: &Connection,
    folder: &Path,
    manifest: &ProjectManifest,
    touch_updated_at: bool,
) -> Result<(), String> {
    let now = Utc::now().to_rfc3339();
    let folder_str = folder.to_string_lossy().to_string();
    let touch_flag: i32 = if touch_updated_at { 1 } else { 0 };

    conn.execute(
        "INSERT INTO projects (
            slug, title, kind, planet, region_slug, cowriter_entity_id, chapter_no,
            folder_path, status, created_at, updated_at
         )
         VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, 'draft', ?9, ?9)
         ON CONFLICT(slug) DO UPDATE SET
            title = excluded.title,
            kind = excluded.kind,
            planet = excluded.planet,
            region_slug = excluded.region_slug,
            cowriter_entity_id = excluded.cowriter_entity_id,
            chapter_no = excluded.chapter_no,
            folder_path = excluded.folder_path,
            updated_at = CASE WHEN ?10 = 1 THEN excluded.updated_at ELSE projects.updated_at END",
        params![
            manifest.slug,
            manifest.title,
            manifest.kind,
            manifest.planet,
            manifest.region_slug,
            manifest.cowriter_entity_id,
            manifest.unlock_chapter,
            folder_str,
            now,
            touch_flag
        ],
    )
    .map_err(|e| format!("Không lưu được dự án vào akunarch.db: {e}"))?;

    if manifest.kind == "open_world" {
        let sp_json = serde_json::to_string(&manifest.chunks.spawn_points).unwrap_or_else(|_| "[]".into());
        let vt_json = serde_json::to_string(&manifest.chunks.vn_triggers).unwrap_or_else(|_| "[]".into());
        let pl_json = serde_json::to_string(&manifest.chunks.placements).unwrap_or_else(|_| "[]".into());
        let az_json = serde_json::to_string(&manifest.chunks.audio_zones).unwrap_or_else(|_| "[]".into());
        let hm_json = serde_json::to_string(&manifest.chunks.heightmap_values).unwrap_or_else(|_| "[]".into());
        conn.execute(
            "INSERT INTO world_chunks (
                planet, chunk_x, chunk_z, world_size, region_slug, biome, unlock_chapter,
                heightmap_path, pack_zip_path, pack_version, spawn_points_json, vn_triggers_json,
                splat_path, water_level, foliage_density, placements_json, audio_zones_json, heightmap_grid_json
             )
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13, ?14, ?15, ?16, ?17, ?18)
             ON CONFLICT(planet, chunk_x, chunk_z) DO UPDATE SET
                world_size = excluded.world_size,
                region_slug = excluded.region_slug,
                biome = excluded.biome,
                unlock_chapter = excluded.unlock_chapter,
                heightmap_path = excluded.heightmap_path,
                pack_zip_path = excluded.pack_zip_path,
                pack_version = excluded.pack_version,
                spawn_points_json = excluded.spawn_points_json,
                vn_triggers_json = excluded.vn_triggers_json,
                splat_path = excluded.splat_path,
                water_level = excluded.water_level,
                foliage_density = excluded.foliage_density,
                placements_json = excluded.placements_json,
                audio_zones_json = excluded.audio_zones_json,
                heightmap_grid_json = excluded.heightmap_grid_json",
            params![
                manifest.planet,
                manifest.chunk_x,
                manifest.chunk_z,
                manifest.world_size,
                manifest.region_slug,
                manifest.biome,
                manifest.unlock_chapter,
                manifest.chunks.heightmap_path.clone().unwrap_or_default(),
                manifest.chunks.pack_zip_path.clone().unwrap_or_default(),
                manifest.chunks.pack_version,
                sp_json,
                vt_json,
                manifest.chunks.splat_path.clone().unwrap_or_default(),
                manifest.chunks.water_level,
                manifest.chunks.foliage_density,
                pl_json,
                az_json,
                hm_json,
            ],
        )
        .map_err(|e| format!("Không đồng bộ được ô world_chunks: {e}"))?;
    }

    Ok(())
}

/// Scans `E:\Akunarch\projects\*\project.akun.json` so edits made directly on disk via Vibecode
/// are immediately synchronized into `akunarch.db`.
pub fn rescan_projects_from_disk(conn: &Connection) -> Result<Vec<ProjectRecord>, String> {
    rescan_projects_in_root(conn, &akunarch_projects_root())
}

pub fn rescan_projects_in_root(
    conn: &Connection,
    projects_root: &Path,
) -> Result<Vec<ProjectRecord>, String> {
    std::fs::create_dir_all(projects_root)
        .map_err(|e| format!("Không mở được thư mục projects {}: {e}", projects_root.display()))?;

    let mut discovered_slugs = std::collections::HashSet::new();
    let mut skipped_existing_folders = std::collections::HashSet::new();

    if let Ok(entries) = std::fs::read_dir(projects_root) {
        let mut folders: Vec<PathBuf> = entries
            .flatten()
            .map(|e| e.path())
            .filter(|p| p.is_dir())
            .collect();
        folders.sort();

        for folder in folders {
            let manifest_file = folder.join("project.akun.json");
            if !manifest_file.is_file() {
                continue;
            }
            let Ok(raw) = std::fs::read_to_string(&manifest_file) else {
                skipped_existing_folders.insert(folder);
                continue;
            };
            let Ok(mut manifest) = serde_json::from_str::<ProjectManifest>(&raw) else {
                skipped_existing_folders.insert(folder);
                continue;
            };

            let folder_name = folder
                .file_name()
                .and_then(|n| n.to_str())
                .unwrap_or("")
                .to_string();
            let raw_slug_candidate = if manifest.slug.trim().is_empty() {
                folder_name.as_str()
            } else {
                manifest.slug.as_str()
            };
            let Ok(mut clean_slug) = sanitize_project_slug(raw_slug_candidate) else {
                continue;
            };
            let Ok(clean_kind) = validate_kind(&manifest.kind) else {
                continue;
            };
            let Ok(clean_planet) = validate_planet(&manifest.planet) else {
                continue;
            };
            if manifest.title.trim().is_empty() {
                manifest.title = clean_slug.clone();
            } else {
                manifest.title = manifest.title.trim().to_string();
            }
            manifest.kind = clean_kind;
            manifest.planet = clean_planet;
            manifest.unlock_chapter = manifest.unlock_chapter.max(1);
            if manifest.sync_policy.source_app.trim().is_empty() {
                manifest.sync_policy.source_app = "Akunarch".to_string();
            }

            // Reconcile folder name <-> manifest.slug when edited on disk via Vibecode
            let old_folder_str = folder.to_string_lossy().to_string();
            let mut active_folder = folder.clone();
            if !folder_name.eq_ignore_ascii_case(&clean_slug) {
                let target_folder = projects_root.join(&clean_slug);
                if !target_folder.exists() && !discovered_slugs.contains(&clean_slug) {
                    if std::fs::rename(&folder, &target_folder).is_ok() {
                        active_folder = target_folder;
                    } else if let Ok(fallback_slug) = sanitize_project_slug(&folder_name) {
                        clean_slug = fallback_slug;
                    }
                } else if let Ok(fallback_slug) = sanitize_project_slug(&folder_name) {
                    // Another folder already owns `clean_slug`; preserve both projects safely using folder name
                    if !discovered_slugs.contains(&fallback_slug) {
                        clean_slug = fallback_slug;
                    } else {
                        continue;
                    }
                } else {
                    continue;
                }
            } else if folder_name != clean_slug {
                // Case-only normalization on Windows
                active_folder = projects_root.join(&clean_slug);
            }

            let relocated = relocate_manifest_paths(&mut manifest, &folder, &active_folder);
            if active_folder != folder {
                relocate_vn_episode_on_disk(&folder, &active_folder);
            }
            let needs_manifest_rewrite =
                manifest.slug != clean_slug || active_folder != folder || relocated;
            manifest.slug = clean_slug.clone();

            let _ = ensure_project_folder_tree(projects_root, &clean_slug);
            if needs_manifest_rewrite {
                let _ = write_manifest_file(&active_folder, &manifest);
            }

            // If this folder previously existed in DB under a different slug, update that row in-place
            // so project `id` (and foreign keys in gpu_jobs / sync_logs) stay intact!
            if let Ok(Some((existing_id, existing_slug))) = conn
                .query_row(
                    "SELECT id, slug FROM projects WHERE folder_path = ?1",
                    params![old_folder_str],
                    |r| Ok((r.get::<_, i64>(0)?, r.get::<_, String>(1)?)),
                )
                .optional()
            {
                if existing_slug != clean_slug {
                    let slug_taken: Option<i64> = conn
                        .query_row(
                            "SELECT id FROM projects WHERE slug = ?1",
                            params![clean_slug],
                            |r| r.get(0),
                        )
                        .optional()
                        .ok()
                        .flatten();
                    if slug_taken.is_none() {
                        let _ = conn.execute(
                            "UPDATE projects SET slug = ?2, folder_path = ?3 WHERE id = ?1",
                            params![
                                existing_id,
                                clean_slug,
                                active_folder.to_string_lossy().to_string()
                            ],
                        );
                    }
                }
            }

            if upsert_project_row_from_manifest(conn, &active_folder, &manifest, needs_manifest_rewrite).is_ok() {
                discovered_slugs.insert(clean_slug);
            }
        }
    }

    // Prune ghost rows whose project.akun.json was deleted from disk under projects_root
    let mut stale_rows: Vec<(i64, String)> = Vec::new();
    if let Ok(mut stmt) = conn.prepare("SELECT id, slug, kind, folder_path FROM projects") {
        if let Ok(rows) = stmt.query_map([], |r| {
            Ok((
                r.get::<_, i64>(0)?,
                r.get::<_, String>(1)?,
                r.get::<_, String>(2)?,
                r.get::<_, String>(3)?,
            ))
        }) {
            for row in rows.flatten() {
                let (pid, pslug, pkind, fpath) = row;
                let fp = Path::new(&fpath);
                let in_this_root = path_starts_with_ci(fp, projects_root);
                let manifest_exists = fp.join("project.akun.json").is_file();
                if skipped_existing_folders.contains(fp) {
                    continue;
                }
                if (in_this_root && !discovered_slugs.contains(&pslug)) || !manifest_exists {
                    stale_rows.push((pid, pkind));
                }
            }
        }
    }
    if !stale_rows.is_empty() {
        let had_stale_open_world = stale_rows.iter().any(|(_, k)| k == "open_world");
        let tx = conn
            .unchecked_transaction()
            .map_err(|e| format!("Lỗi mở transaction dọn dự án mồ côi: {e}"))?;
        for (pid, _) in &stale_rows {
            let _ = tx.execute(
                "UPDATE gpu_jobs SET project_id = NULL WHERE project_id = ?1",
                params![pid],
            );
            let _ = tx.execute(
                "UPDATE sync_logs SET project_id = NULL WHERE project_id = ?1",
                params![pid],
            );
            let _ = tx.execute("DELETE FROM projects WHERE id = ?1", params![pid]);
        }
        if had_stale_open_world {
            let live_chunk_coords: std::collections::HashSet<(String, i32, i32)> =
                list_projects(&tx)?
                    .into_iter()
                    .filter(|p| p.manifest.kind == "open_world")
                    .map(|p| (p.manifest.planet, p.manifest.chunk_x, p.manifest.chunk_z))
                    .collect();
            let mut existing_chunks: Vec<(i64, String, i32, i32)> = Vec::new();
            if let Ok(mut wc_stmt) =
                tx.prepare("SELECT id, planet, chunk_x, chunk_z FROM world_chunks")
            {
                if let Ok(wc_rows) = wc_stmt.query_map([], |r| {
                    Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?))
                }) {
                    for wc in wc_rows.flatten() {
                        existing_chunks.push(wc);
                    }
                }
            }
            for (wc_id, planet, cx, cz) in existing_chunks {
                if !live_chunk_coords.contains(&(planet, cx, cz)) {
                    let _ = tx.execute("DELETE FROM world_chunks WHERE id = ?1", params![wc_id]);
                }
            }
        }
        tx.commit()
            .map_err(|e| format!("Lỗi commit dọn dự án mồ côi: {e}"))?;
    }

    list_projects(conn)
}

pub fn list_projects(conn: &Connection) -> Result<Vec<ProjectRecord>, String> {
    let mut stmt = conn
        .prepare(
            "SELECT id, slug, title, kind, planet, region_slug, cowriter_entity_id, chapter_no,
                    folder_path, status, last_synced_at, created_at, updated_at
             FROM projects
             ORDER BY updated_at DESC, id DESC",
        )
        .map_err(|e| format!("Lỗi đọc danh sách dự án: {e}"))?;

    let rows = stmt
        .query_map([], |r| {
            let slug: String = r.get(1)?;
            let title: String = r.get(2)?;
            let kind: String = r.get(3)?;
            let planet: String = r.get(4)?;
            let region_slug: String = r.get(5)?;
            let cowriter_entity_id: Option<i64> = r.get(6)?;
            let chapter_no: Option<i32> = r.get(7)?;
            let folder_path: String = r.get(8)?;
            let folder_ref = Path::new(&folder_path);
            let manifest_path_buf = folder_ref.join("project.akun.json");
            let (manifest, manifest_error) = match read_manifest_strict(folder_ref) {
                Ok(m) => (m, None),
                Err(err) => (
                    ProjectManifest {
                        schema_version: "1.0".to_string(),
                        slug: slug.clone(),
                        title: title.clone(),
                        title_en: String::new(),
                        kind: kind.clone(),
                        planet: planet.clone(),
                        region_slug: region_slug.clone(),
                        era: String::new(),
                        era_year: None,
                        lat: None,
                        lng: None,
                        biome: "temperate".to_string(),
                        chunk_x: 0,
                        chunk_z: 0,
                        world_size: 256.0,
                        cowriter_entity_id,
                        cowriter_key: String::new(),
                        unlock_chapter: chapter_no.unwrap_or(1),
                        description_vi: String::new(),
                        description_en: String::new(),
                        local_image_path: None,
                        concept_paths: Vec::new(),
                        bgm_audio_path: None,
                        audio_paths: Vec::new(),
                        manga_plates: Vec::new(),
                        clockwork: ClockworkConfig::default(),
                        chunks: ChunkConfig::default(),
                        stage_vn: StageVnConfig::default(),
                        cinema: CinemaConfig::default(),
                        sync_policy: SyncPolicyConfig::default(),
                    },
                    Some(err),
                ),
            };

            Ok(ProjectRecord {
                id: r.get(0)?,
                slug,
                title,
                kind,
                planet,
                region_slug,
                cowriter_entity_id,
                chapter_no,
                folder_path,
                manifest_path: manifest_path_buf.to_string_lossy().to_string(),
                status: r.get(9)?,
                last_synced_at: r.get(10)?,
                created_at: r.get(11)?,
                updated_at: r.get(12)?,
                manifest,
                saved_path: None,
                manifest_error,
            })
        })
        .map_err(|e| format!("Lỗi duyệt danh sách dự án: {e}"))?;

    let mut out = Vec::new();
    for row in rows {
        out.push(row.map_err(|e| e.to_string())?);
    }
    Ok(out)
}

pub fn get_project_by_slug(conn: &Connection, slug: &str) -> Result<Option<ProjectRecord>, String> {
    let row = conn
        .query_row(
            "SELECT id, slug, title, kind, planet, region_slug, cowriter_entity_id, chapter_no,
                    folder_path, status, last_synced_at, created_at, updated_at
             FROM projects
             WHERE slug = ?1",
            params![slug],
            |r| {
                Ok((
                    r.get::<_, i64>(0)?,
                    r.get::<_, String>(1)?,
                    r.get::<_, String>(2)?,
                    r.get::<_, String>(3)?,
                    r.get::<_, String>(4)?,
                    r.get::<_, String>(5)?,
                    r.get::<_, Option<i64>>(6)?,
                    r.get::<_, Option<i32>>(7)?,
                    r.get::<_, String>(8)?,
                    r.get::<_, String>(9)?,
                    r.get::<_, Option<String>>(10)?,
                    r.get::<_, String>(11)?,
                    r.get::<_, String>(12)?,
                ))
            },
        )
        .optional()
        .map_err(|e| format!("Lỗi truy vấn dự án '{slug}': {e}"))?;

    let Some((
        id,
        row_slug,
        title,
        kind,
        planet,
        region_slug,
        cowriter_entity_id,
        chapter_no,
        folder_path,
        status,
        last_synced_at,
        created_at,
        updated_at,
    )) = row
    else {
        return Ok(None);
    };

    let folder = Path::new(&folder_path);
    let manifest_path_buf = folder.join("project.akun.json");
    let manifest = read_manifest_strict(folder)?;
    Ok(Some(ProjectRecord {
        id,
        slug: row_slug,
        title,
        kind,
        planet,
        region_slug,
        cowriter_entity_id,
        chapter_no,
        folder_path,
        manifest_path: manifest_path_buf.to_string_lossy().to_string(),
        status,
        last_synced_at,
        created_at,
        updated_at,
        manifest,
        saved_path: None,
        manifest_error: None,
    }))
}

pub fn export_project_akunbundle(conn: &Connection, slug: &str) -> Result<String, String> {
    let project = get_project_by_slug(conn, slug)?
        .ok_or_else(|| format!("Không tìm thấy dự án '{slug}' để đóng gói."))?;
    let dist_dir = Path::new(&project.folder_path).join("dist");
    std::fs::create_dir_all(&dist_dir)
        .map_err(|e| format!("Không tạo được thư mục dist: {e}"))?;
    let out_zip = dist_dir.join(format!("{slug}.akunbundle.zip"));
    let tmp_zip = dist_dir.join(format!("{slug}.akunbundle.zip.tmp"));

    let build_res = (|| -> Result<(), String> {
        let file = std::fs::File::create(&tmp_zip)
            .map_err(|e| format!("Không tạo được gói tạm {}: {e}", tmp_zip.display()))?;
        let mut zip = zip::ZipWriter::new(file);
        let opts = SimpleFileOptions::default().compression_method(zip::CompressionMethod::Deflated);

        // 1. project.akun.json
        let manifest_bytes = serde_json::to_vec_pretty(&project.manifest)
            .map_err(|e| format!("Lỗi đóng gói manifest: {e}"))?;
        zip.start_file("project.akun.json", opts)
            .map_err(|e| e.to_string())?;
        zip.write_all(&manifest_bytes).map_err(|e| e.to_string())?;

        // 2. Sync payload JSON preview ready for Selorson
        let payload = crate::selorson_sync::build_sync_payload_for_project(
            &project.manifest,
            project.manifest.sync_policy.force_draft,
        );
        let payload_bytes = serde_json::to_vec_pretty(&payload).unwrap_or_default();
        zip.start_file("selorson_sync_payload.json", opts)
            .map_err(|e| e.to_string())?;
        zip.write_all(&payload_bytes).map_err(|e| e.to_string())?;

        // 3. Optional primary image if exists on disk
        if let Some(img_path) = project.manifest.local_image_path.as_deref() {
            let p = Path::new(img_path.trim());
            if p.is_file() {
                let bytes = std::fs::read(p)
                    .map_err(|e| format!("Không đọc được ảnh đại diện {}: {e}", p.display()))?;
                let fname = p
                    .file_name()
                    .and_then(|n| n.to_str())
                    .unwrap_or("preview.jpg");
                zip.start_file(format!("media/{fname}"), opts)
                    .map_err(|e| e.to_string())?;
                zip.write_all(&bytes).map_err(|e| e.to_string())?;
            }
        }

        // 4. Bundle provenance stamp
        let stamp = json!({
            "bundle_format": "akunbundle/1.0",
            "exported_at": Utc::now().to_rfc3339(),
            "slug": project.slug,
            "draft_first_enforced": project.manifest.sync_policy.force_draft,
        });
        zip.start_file("bundle_meta.json", opts)
            .map_err(|e| e.to_string())?;
        zip.write_all(serde_json::to_string_pretty(&stamp).unwrap_or_default().as_bytes())
            .map_err(|e| e.to_string())?;

        let finished_file = zip
            .finish()
            .map_err(|e| format!("Lỗi hoàn tất nén .akunbundle.zip: {e}"))?;
        let _ = finished_file.sync_all();
        Ok(())
    })();

    if let Err(e) = build_res {
        let _ = std::fs::remove_file(&tmp_zip);
        return Err(e);
    }
    if let Err(e) = std::fs::rename(&tmp_zip, &out_zip) {
        let _ = std::fs::remove_file(&tmp_zip);
        return Err(format!("Không thay thế nguyên tử gói {}: {e}", out_zip.display()));
    }

    Ok(out_zip.to_string_lossy().to_string())
}

fn asset_kind_subdir_and_exts(asset_kind: &str) -> Result<(&'static str, &'static [&'static str]), String> {
    match asset_kind.trim().to_ascii_lowercase().as_str() {
        "concept" | "image" => Ok(("concepts", &["png", "jpg", "jpeg", "webp"])),
        "glb" | "model" | "clockwork" => Ok(("clockwork", &["glb", "gltf"])),
        "mechanism" | "mechanism_glb" => Ok(("clockwork", &["glb"])),
        "chunk_prop" | "prop_glb" => Ok(("chunks", &["glb", "gltf"])),
        "splat" | "chunk_splat" => Ok(("chunks", &["ply", "spz", "splat"])),
        "audio" | "bgm" => Ok(("audio", &["mp3", "wav", "ogg", "flac", "m4a"])),
        "voice" | "tts" => Ok(("stage_vn", &["wav", "mp3", "ogg", "flac", "m4a"])),
        "video" | "intro" | "mechanism_intro" => Ok(("cinema", &["mp4", "webm"])),
        other => Err(format!(
            "Loại tài nguyên '{other}' không hợp lệ (chỉ hỗ trợ concept | glb | mechanism | chunk_prop | splat | audio | voice | video)."
        )),
    }
}

/// P0: bản cơ khí nằm cùng thư mục `clockwork/` nhưng ghi vào `clockwork.mechanism_glb_path`, không đè bản thật.
fn is_mechanism_kind(asset_kind: &str) -> bool {
    matches!(asset_kind.trim().to_ascii_lowercase().as_str(), "mechanism" | "mechanism_glb")
}

fn is_mechanism_intro_kind(asset_kind: &str) -> bool {
    asset_kind.trim().eq_ignore_ascii_case("mechanism_intro")
}

fn is_chunk_prop_kind(asset_kind: &str) -> bool {
    matches!(asset_kind.trim().to_ascii_lowercase().as_str(), "chunk_prop" | "prop_glb")
}

fn fnv1a_32_hex(bytes: &[u8]) -> String {
    let mut hash: u32 = 0x811c_9dc5;
    for &b in bytes {
        hash ^= b as u32;
        hash = hash.wrapping_mul(0x0100_0193);
    }
    format!("{hash:08x}")
}

fn sanitize_asset_filename(raw_name: &str, allowed_exts: &[&str]) -> Result<String, String> {
    let p = Path::new(raw_name.trim());
    let ext = p
        .extension()
        .and_then(|e| e.to_str())
        .map(|s| s.to_ascii_lowercase())
        .ok_or_else(|| format!("Tệp '{raw_name}' thiếu phần mở rộng định dạng."))?;
    if !allowed_exts.iter().any(|a| *a == ext) {
        return Err(format!(
            "Định dạng '.{ext}' không hợp lệ cho phân xưởng này (chỉ nhận: {}).",
            allowed_exts.join(", ")
        ));
    }
    let raw_stem = p
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("asset");
    let mut clean_stem = String::with_capacity(raw_stem.len());
    let mut prev_sep = false;
    for ch in raw_stem.chars() {
        if let Some(ascii) = fold_char_to_ascii(ch) {
            clean_stem.push(ascii);
            prev_sep = false;
        } else if matches!(ch, '-' | '_' | ' ' | '.') && !clean_stem.is_empty() && !prev_sep {
            clean_stem.push('_');
            prev_sep = true;
        }
    }
    while clean_stem.ends_with('_') {
        clean_stem.pop();
    }
    if clean_stem.is_empty() {
        let trimmed_stem = raw_stem.trim();
        if trimmed_stem.is_empty() || trimmed_stem.eq_ignore_ascii_case("asset") {
            clean_stem = "asset".to_string();
        } else {
            // Tên tệp Unicode ngoài hệ Latin (Hán/Nhật/Hàn/Kirin/Emoji): gắn hậu tố băm ngắn tất định để 2 tệp khác nhau không bao giờ đè nhau thành `asset.<ext>`
            clean_stem = format!("asset_{}", fnv1a_32_hex(trimmed_stem.as_bytes()));
        }
    }
    if clean_stem.len() > 64 {
        clean_stem.truncate(64);
    }
    Ok(format!("{clean_stem}.{ext}"))
}

fn push_unique_path(vec: &mut Vec<String>, path_str: &str) {
    if !vec.iter().any(|existing| existing.eq_ignore_ascii_case(path_str)) {
        vec.push(path_str.to_string());
    }
}

fn apply_imported_asset_to_manifest(
    manifest: &mut ProjectManifest,
    subdir: &str,
    dest_path: &Path,
    source_hint: Option<&Path>,
    set_primary: bool,
) {
    let dest_str = dest_path.to_string_lossy().to_string();
    match subdir {
        "concepts" => {
            push_unique_path(&mut manifest.concept_paths, &dest_str);
            if set_primary
                || manifest
                    .local_image_path
                    .as_deref()
                    .map(str::trim)
                    .unwrap_or("")
                    .is_empty()
            {
                manifest.local_image_path = Some(dest_str);
            }
        }
        "clockwork" => {
            let prev_glb = manifest.clockwork.glb_path.clone().unwrap_or_default();
            let changed_file = !prev_glb.eq_ignore_ascii_case(&dest_str);
            manifest.clockwork.glb_path = Some(dest_str);
            if changed_file && !prev_glb.is_empty() {
                // Xóa đường dẫn ảnh xem trước cũ để thẻ Chờ 2D không hiện nhầm công trình trước
                manifest.clockwork.preview_render_path = None;
            }

            // Load sidecar `<stem>.parts.json` if present next to source or destination
            let sidecar_candidates = [
                source_hint.map(|s| s.with_extension("parts.json")),
                Some(dest_path.with_extension("parts.json")),
            ];
            let mut loaded_sidecar = false;
            for cand in sidecar_candidates.into_iter().flatten() {
                if cand.is_file() {
                    if let Ok(raw) = std::fs::read_to_string(&cand) {
                        if let Ok(parts_val) = serde_json::from_str::<Vec<Value>>(&raw) {
                            manifest.clockwork.parts = parts_val;
                            loaded_sidecar = true;
                            break;
                        }
                    }
                }
            }
            if changed_file && !loaded_sidecar && !prev_glb.is_empty() {
                // Reset parts metadata so RealPbrStageViewport auto-discovers actual nodes from the new .glb
                manifest.clockwork.parts.clear();
            }
        }
        "audio" => {
            push_unique_path(&mut manifest.audio_paths, &dest_str);
            if set_primary
                || manifest
                    .bgm_audio_path
                    .as_deref()
                    .map(str::trim)
                    .unwrap_or("")
                    .is_empty()
            {
                manifest.bgm_audio_path = Some(dest_str);
            }
        }
        "cinema" => {
            if manifest.kind == "cinema" {
                manifest.cinema.video_path = Some(dest_str);
            } else {
                manifest.clockwork.intro_video_path = Some(dest_str);
            }
        }
        "chunks" => {
            manifest.chunks.splat_path = Some(dest_str);
        }
        "stage_vn" => {
            push_unique_path(&mut manifest.audio_paths, &dest_str);
        }
        _ => {}
    }
}

pub fn import_external_file(
    conn: &Connection,
    slug: &str,
    asset_kind: &str,
    source_path: &str,
    set_primary: bool,
) -> Result<ProjectRecord, String> {
    import_external_file_in_root(
        conn,
        &akunarch_projects_root(),
        slug,
        asset_kind,
        source_path,
        set_primary,
    )
}

pub fn import_external_file_in_root(
    conn: &Connection,
    projects_root: &Path,
    slug: &str,
    asset_kind: &str,
    source_path: &str,
    set_primary: bool,
) -> Result<ProjectRecord, String> {
    let clean_slug = sanitize_project_slug(slug)?;
    with_slug_locks(&clean_slug, None, || {
        let mut project = get_project_by_slug(conn, &clean_slug)?
            .ok_or_else(|| format!("Không tìm thấy dự án '{clean_slug}'."))?;
        let (subdir, allowed_exts) = asset_kind_subdir_and_exts(asset_kind)?;

        let src = Path::new(source_path.trim());
        if !src.is_file() {
            return Err(format!("Tệp nguồn không tồn tại trên ổ đĩa: {}", src.display()));
        }
        let raw_fname = src
            .file_name()
            .and_then(|n| n.to_str())
            .ok_or_else(|| "Tên tệp nguồn không hợp lệ.".to_string())?;
        let safe_fname = sanitize_asset_filename(raw_fname, allowed_exts)?;

        let folder = ensure_project_folder_tree(projects_root, &clean_slug)?;
        let target_dir = folder.join(subdir);
        // Đầu ra của job GPU đã nằm sẵn trong thư mục con của dự án → giữ nguyên tên (không sinh bản sao `_` thứ hai)
        let already_inside = src
            .parent()
            .and_then(|p| std::fs::canonicalize(p).ok())
            .zip(std::fs::canonicalize(&target_dir).ok())
            .is_some_and(|(a, b)| a == b);
        let dest_path = if already_inside {
            src.to_path_buf()
        } else {
            target_dir.join(&safe_fname)
        };

        let same_file = std::fs::canonicalize(src)
            .ok()
            .zip(std::fs::canonicalize(&dest_path).ok())
            .is_some_and(|(a, b)| a == b);
        if !same_file {
            std::fs::copy(src, &dest_path).map_err(|e| {
                format!(
                    "Không sao chép được '{}' vào '{}': {e}",
                    src.display(),
                    dest_path.display()
                )
            })?;
        }
        if subdir == "clockwork" || is_chunk_prop_kind(asset_kind) {
            let _ = crate::gpu_queue::archive_stale_master_glb(&dest_path);
        }

        if is_mechanism_kind(asset_kind) {
            project.manifest.clockwork.mechanism_glb_path =
                Some(dest_path.to_string_lossy().to_string());
        } else if is_mechanism_intro_kind(asset_kind) {
            project.manifest.clockwork.mechanism_intro_video_path =
                Some(dest_path.to_string_lossy().to_string());
        } else if !is_chunk_prop_kind(asset_kind) {
            apply_imported_asset_to_manifest(
                &mut project.manifest,
                subdir,
                &dest_path,
                Some(src),
                set_primary,
            );
        }
        let mut updated = update_project_manifest_locked(
            conn,
            projects_root,
            Some(&clean_slug),
            &mut project.manifest,
        )?;
        updated.saved_path = Some(dest_path.to_string_lossy().to_string());
        Ok(updated)
    })
}

pub fn upload_asset_bytes(
    conn: &Connection,
    slug: &str,
    asset_kind: &str,
    file_name: &str,
    bytes_base64: &str,
    set_primary: bool,
) -> Result<ProjectRecord, String> {
    upload_asset_bytes_in_root(
        conn,
        &akunarch_projects_root(),
        slug,
        asset_kind,
        file_name,
        bytes_base64,
        set_primary,
    )
}

pub fn upload_asset_bytes_in_root(
    conn: &Connection,
    projects_root: &Path,
    slug: &str,
    asset_kind: &str,
    file_name: &str,
    bytes_base64: &str,
    set_primary: bool,
) -> Result<ProjectRecord, String> {
    let clean_slug = sanitize_project_slug(slug)?;
    with_slug_locks(&clean_slug, None, || {
        let mut project = get_project_by_slug(conn, &clean_slug)?
            .ok_or_else(|| format!("Không tìm thấy dự án '{clean_slug}'."))?;
        let (subdir, allowed_exts) = asset_kind_subdir_and_exts(asset_kind)?;
        let safe_fname = sanitize_asset_filename(file_name, allowed_exts)?;

        let raw_b64 = bytes_base64
            .trim()
            .split_once(',')
            .map(|(_, payload)| payload)
            .unwrap_or_else(|| bytes_base64.trim());
        let decoded = base64::engine::general_purpose::STANDARD
            .decode(raw_b64)
            .map_err(|e| format!("Dữ liệu tệp tải lên không đúng chuẩn Base64: {e}"))?;
        if decoded.is_empty() {
            return Err("Tệp tải lên rỗng (0 bytes).".to_string());
        }

        let folder = ensure_project_folder_tree(projects_root, &clean_slug)?;
        let dest_path = folder.join(subdir).join(&safe_fname);
        std::fs::write(&dest_path, &decoded)
            .map_err(|e| format!("Không ghi được tệp {}: {e}", dest_path.display()))?;
        if subdir == "clockwork" || is_chunk_prop_kind(asset_kind) {
            let _ = crate::gpu_queue::archive_stale_master_glb(&dest_path);
        }

        if is_mechanism_kind(asset_kind) {
            project.manifest.clockwork.mechanism_glb_path =
                Some(dest_path.to_string_lossy().to_string());
        } else if is_mechanism_intro_kind(asset_kind) {
            project.manifest.clockwork.mechanism_intro_video_path =
                Some(dest_path.to_string_lossy().to_string());
        } else if !is_chunk_prop_kind(asset_kind) {
            apply_imported_asset_to_manifest(
                &mut project.manifest,
                subdir,
                &dest_path,
                None,
                set_primary,
            );
        }
        let mut updated = update_project_manifest_locked(
            conn,
            projects_root,
            Some(&clean_slug),
            &mut project.manifest,
        )?;
        updated.saved_path = Some(dest_path.to_string_lossy().to_string());
        Ok(updated)
    })
}

fn decode_png_payload(raw: &str, label: &str) -> Result<Vec<u8>, String> {
    let trimmed = raw.trim();
    let payload = trimmed
        .split_once(',')
        .map(|(_, p)| p)
        .unwrap_or(trimmed);
    let bytes = base64::engine::general_purpose::STANDARD
        .decode(payload)
        .map_err(|e| format!("Lỗi giải mã PNG '{label}': {e}"))?;
    if bytes.len() < 8 || &bytes[..8] != b"\x89PNG\r\n\x1a\n" {
        return Err(format!("Dữ liệu '{label}' không có chữ ký tệp PNG hợp lệ."));
    }
    Ok(bytes)
}

pub fn save_manga_plates(
    conn: &Connection,
    slug: &str,
    label: Option<&str>,
    width: u32,
    height: u32,
    beauty_png_base64: &str,
    depth_png_base64: &str,
) -> Result<MangaPlateExportResult, String> {
    save_manga_plates_in_root(
        conn,
        &akunarch_projects_root(),
        slug,
        label,
        width,
        height,
        beauty_png_base64,
        depth_png_base64,
    )
}

pub fn save_manga_plates_in_root(
    conn: &Connection,
    projects_root: &Path,
    slug: &str,
    label: Option<&str>,
    width: u32,
    height: u32,
    beauty_png_base64: &str,
    depth_png_base64: &str,
) -> Result<MangaPlateExportResult, String> {
    let clean_slug = sanitize_project_slug(slug)?;
    with_slug_locks(&clean_slug, None, || {
        let mut project = get_project_by_slug(conn, &clean_slug)?
            .ok_or_else(|| format!("Không tìm thấy dự án '{clean_slug}'."))?;
        let beauty_bytes = decode_png_payload(beauty_png_base64, "beauty_plate.png")?;
        let depth_bytes = decode_png_payload(depth_png_base64, "depth_map.png")?;

        let folder = ensure_project_folder_tree(projects_root, &clean_slug)?;
        let plates_dir = folder.join("manga_plates");
        std::fs::create_dir_all(&plates_dir)
            .map_err(|e| format!("Không tạo được thư mục manga_plates: {e}"))?;

        // 1. Canonical latest plate pair (`beauty_plate.png` + `depth_map.png`)
        let canonical_beauty = plates_dir.join("beauty_plate.png");
        let canonical_depth = plates_dir.join("depth_map.png");
        std::fs::write(&canonical_beauty, &beauty_bytes)
            .map_err(|e| format!("Không ghi được {}: {e}", canonical_beauty.display()))?;
        std::fs::write(&canonical_depth, &depth_bytes)
            .map_err(|e| format!("Không ghi được {}: {e}", canonical_depth.display()))?;

        // 2. Timestamped archive copies so multiple camera angles are preserved
        let now = Utc::now();
        let stamp = now.format("%Y%m%d_%H%M%S").to_string();
        let idx = project.manifest.manga_plates.len() + 1;
        let plate_id = format!("plate_{idx:02}_{stamp}");
        let arch_beauty = plates_dir.join(format!("{plate_id}_beauty.png"));
        let arch_depth = plates_dir.join(format!("{plate_id}_depth.png"));
        let _ = std::fs::write(&arch_beauty, &beauty_bytes);
        let _ = std::fs::write(&arch_depth, &depth_bytes);

        let capture = MangaPlateCapture {
            id: plate_id,
            label: label
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .map(String::from)
                .unwrap_or_else(|| format!("Góc quay Manga #{idx} ({width}×{height})")),
            beauty_path: arch_beauty.to_string_lossy().to_string(),
            depth_path: arch_depth.to_string_lossy().to_string(),
            width,
            height,
            created_at: now.to_rfc3339(),
        };
        project.manifest.manga_plates.insert(0, capture.clone());
        if project.manifest.manga_plates.len() > 24 {
            project.manifest.manga_plates.truncate(24);
        }

        let updated = update_project_manifest_locked(
            conn,
            projects_root,
            Some(&clean_slug),
            &mut project.manifest,
        )?;

        Ok(MangaPlateExportResult {
            plate: capture,
            beauty_plate_path: canonical_beauty.to_string_lossy().to_string(),
            depth_map_path: canonical_depth.to_string_lossy().to_string(),
            project: updated,
        })
    })
}

pub fn list_ai_meshes() -> Result<Vec<AiMeshEntry>, String> {
    let meshes_dir = std::env::var("AKUNARCH_AI_MESHES_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|_| PathBuf::from(r"E:\Tools-3D\ai_meshes"));
    let concepts_root = crate::cowriter_bridge::concepts_dir();
    if !meshes_dir.is_dir() {
        return Ok(Vec::new());
    }

    let mut items = Vec::new();
    let entries = std::fs::read_dir(&meshes_dir)
        .map_err(|e| format!("Không đọc được kho mesh {}: {e}", meshes_dir.display()))?;
    for entry in entries.flatten() {
        let p = entry.path();
        if !p.is_file() {
            continue;
        }
        let is_glb = p
            .extension()
            .and_then(|e| e.to_str())
            .is_some_and(|e| e.eq_ignore_ascii_case("glb"));
        if !is_glb {
            continue;
        }
        let file_name = p
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or("")
            .to_string();
        let stem = p
            .file_stem()
            .and_then(|s| s.to_str())
            .unwrap_or("")
            .to_string();
        let size_bytes = entry.metadata().map(|m| m.len()).unwrap_or(0);

        let mut concept_path = None;
        for ext in ["jpg", "png", "webp"] {
            let cand = concepts_root.join(format!("concept_{stem}.{ext}"));
            if cand.is_file() {
                concept_path = Some(cand.to_string_lossy().to_string());
                break;
            }
        }

        items.push(AiMeshEntry {
            file_name,
            stem,
            glb_path: p.to_string_lossy().to_string(),
            size_bytes,
            concept_path,
        });
    }
    items.sort_by(|a, b| a.stem.cmp(&b.stem));
    Ok(items)
}

pub fn resolve_project_subfolder_path(
    conn: &Connection,
    slug: &str,
    subfolder: Option<&str>,
) -> Result<PathBuf, String> {
    let clean_slug = sanitize_project_slug(slug)?;
    let proj = get_project_by_slug(conn, &clean_slug)?
        .ok_or_else(|| format!("Không tìm thấy dự án '{clean_slug}'."))?;
    let base = PathBuf::from(&proj.folder_path);
    let target = match subfolder.map(str::trim).filter(|s| !s.is_empty()) {
        Some(sub) if PROJECT_SUBDIRS.contains(&sub) => base.join(sub),
        Some(other) => {
            return Err(format!("Thư mục con '{other}' không thuộc cấu trúc dự án chuẩn."));
        }
        None => base,
    };
    std::fs::create_dir_all(&target)
        .map_err(|e| format!("Không mở được thư mục {}: {e}", target.display()))?;
    Ok(target)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::db::init_schema;

    #[test]
    fn manifest_without_mechanism_field_still_loads() {
        let m: ProjectManifest = serde_json::from_value(json!({
            "slug": "a-b", "title": "A",
            "clockwork": { "parts": [], "glb_path": "x.glb", "intro_video_path": null }
        }))
        .unwrap();
        assert_eq!(m.clockwork.mechanism_glb_path, None);
        assert_eq!(m.clockwork.glb_path.as_deref(), Some("x.glb"));
    }

    #[test]
    fn import_mechanism_glb_sets_mechanism_path_not_main_glb() {
        let conn = Connection::open_in_memory().unwrap();
        init_schema(&conn).unwrap();
        let root = std::env::temp_dir().join(format!("akun_mech_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&root);
        create_project_in_root(
            &conn,
            &root,
            CreateProjectInput {
                slug: "mech-demo".into(),
                title: "Tháp thử".into(),
                title_en: String::new(),
                kind: "clockwork".into(),
                planet: "earth".into(),
                region_slug: String::new(),
                era: String::new(),
                era_year: None,
                lat: None,
                lng: None,
                biome: String::new(),
                chunk_x: 0,
                chunk_z: 0,
                cowriter_entity_id: None,
                cowriter_key: String::new(),
                unlock_chapter: None,
                description_vi: String::new(),
                description_en: String::new(),
                local_image_path: None,
                concept_paths: vec![],
                bgm_audio_path: None,
                glb_path: None,
            },
        )
        .unwrap();
        let src_dir = root.join("_src");
        std::fs::create_dir_all(&src_dir).unwrap();
        std::fs::write(src_dir.join("mech-demo.glb"), b"real").unwrap();
        std::fs::write(src_dir.join("mech-demo_mechanism.glb"), b"mech").unwrap();
        let real = import_external_file_in_root(&conn, &root, "mech-demo", "glb",
            &src_dir.join("mech-demo.glb").to_string_lossy(), true).unwrap();
        let real_path = real.manifest.clockwork.glb_path.clone();
        let rec = import_external_file_in_root(&conn, &root, "mech-demo", "mechanism",
            &src_dir.join("mech-demo_mechanism.glb").to_string_lossy(), true).unwrap();
        assert_eq!(rec.manifest.clockwork.glb_path, real_path, "bản thật giữ nguyên");
        let mech = rec.manifest.clockwork.mechanism_glb_path.expect("phải có mechanism_glb_path");
        assert!(mech.ends_with("_mechanism.glb"), "{mech}");
        assert!(Path::new(&mech).is_file());

        // Đầu ra job (đã nằm sẵn trong clockwork/ của dự án) → dùng nguyên đường dẫn, KHÔNG chép thành bản `_` thứ hai
        let clock = root.join("mech-demo").join("clockwork");
        let job_out = clock.join("mech-demo.glb");
        std::fs::write(&job_out, b"job").unwrap();
        let before = std::fs::read_dir(&clock).unwrap().count();
        let rec = import_external_file_in_root(&conn, &root, "mech-demo", "glb", &job_out.to_string_lossy(), true).unwrap();
        assert_eq!(rec.manifest.clockwork.glb_path.as_deref(), Some(job_out.to_string_lossy().as_ref()));
        assert_eq!(std::fs::read_dir(&clock).unwrap().count(), before, "không sinh bản sao");
        assert!(import_external_file_in_root(&conn, &root, "mech-demo", "mechanism",
            &src_dir.join("x.png").to_string_lossy(), true).is_err());
        let _ = std::fs::remove_dir_all(&root);
    }

    #[test]
    fn slug_sanitizer_blocks_traversal_reserved_and_empty_inputs() {
        assert_eq!(
            sanitize_project_slug("  Singularity: Ganges & Meru v5! ").unwrap(),
            "singularity-ganges-meru-v5"
        );
        assert_eq!(
            sanitize_project_slug("Đền Ngũ Giác Zyberon").unwrap(),
            "den-ngu-giac-zyberon"
        );
        assert_eq!(
            sanitize_project_slug("Pháo Đài Dún Scáith").unwrap(),
            "phao-dai-dun-scaith"
        );
        assert_eq!(
            sanitize_project_slug("../../../Windows/System32").unwrap(),
            "windows-system32"
        );
        assert_eq!(
            sanitize_project_slug(r"..\..\secret\vault").unwrap(),
            "secret-vault"
        );
        let overlong = "a".repeat(95);
        assert_eq!(sanitize_project_slug(&overlong).unwrap().len(), 80);
        assert!(sanitize_project_slug("   ").is_err());
        assert!(sanitize_project_slug("a").is_err());
        assert!(sanitize_project_slug("CON").is_err());
        assert!(sanitize_project_slug("nul").is_err());
    }

    #[test]
    fn open_project_lifecycle_creates_subfolders_vibecode_rescans_and_exports_zip() {
        let conn = Connection::open_in_memory().unwrap();
        init_schema(&conn).unwrap();

        let tmp_root = std::env::temp_dir().join(format!(
            "akunarch_proj_test_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(1)
        ));
        let created = create_project_in_root(
            &conn,
            &tmp_root,
            CreateProjectInput {
                slug: "singularity-ganges-kalyan".into(),
                title: "Xưởng Rèn Sông Hằng & Đỉnh Tuyết Sơn Meru".into(),
                title_en: "Ganges Wootz Forge & Mount Meru".into(),
                kind: "clockwork".into(),
                planet: "earth".into(),
                region_slug: "south-asia-ancient".into(),
                era: "292 TCN".into(),
                era_year: Some(-292),
                lat: Some(25.3176),
                lng: Some(82.9739),
                biome: "river-valley".into(),
                chunk_x: 0,
                chunk_z: 0,
                cowriter_entity_id: Some(4),
                cowriter_key: "char:dona-heracles".into(),
                unlock_chapter: Some(5),
                description_vi: "Lò rèn thép nồi nấu bên bậc thềm sông Hằng.".into(),
                description_en: "Crucible Wootz forge by the Ganges ghats.".into(),
                local_image_path: None,
                concept_paths: vec![],
                bgm_audio_path: None,
                glb_path: None,
            },
        )
        .expect("create project");

        let proj_dir = Path::new(&created.folder_path);
        assert!(proj_dir.join("project.akun.json").is_file());
        for sub in PROJECT_SUBDIRS {
            assert!(proj_dir.join(sub).is_dir(), "missing subdir {sub}");
        }
        assert!(created.manifest.sync_policy.force_draft);

        // Simulate external AI Vibecode edit on disk + rescan into fresh DB
        let conn2 = Connection::open_in_memory().unwrap();
        init_schema(&conn2).unwrap();
        let rescanned = rescan_projects_in_root(&conn2, &tmp_root).expect("rescan from disk");
        assert_eq!(rescanned.len(), 1);
        assert_eq!(rescanned[0].slug, "singularity-ganges-kalyan");
        assert_eq!(rescanned[0].chapter_no, Some(5));

        let bundle_path = export_project_akunbundle(&conn2, "singularity-ganges-kalyan")
            .expect("export bundle zip");
        assert!(Path::new(&bundle_path).is_file());

        // Simulate Vibecode renaming `manifest.slug` inside `project.akun.json` (with Vietnamese diacritics!)
        // while an asset already sits inside `clockwork/gear.glb`.
        let asset_file = proj_dir.join("clockwork").join("gear.glb");
        std::fs::write(&asset_file, b"glb-bytes").unwrap();
        let mut edited_manifest = rescanned[0].manifest.clone();
        edited_manifest.slug = "Đỉnh Tuyết Sơn Meru v2!".to_string();
        write_manifest_file(proj_dir, &edited_manifest).unwrap();

        let after_rename = rescan_projects_in_root(&conn, &tmp_root).expect("rescan after rename");
        assert_eq!(
            after_rename.len(),
            1,
            "must NOT leave duplicate stale row in projects table"
        );
        assert_eq!(after_rename[0].slug, "dinh-tuyet-son-meru-v2");
        assert_eq!(after_rename[0].id, created.id, "project ID must be preserved");
        let new_dir = tmp_root.join("dinh-tuyet-son-meru-v2");
        assert!(new_dir.join("project.akun.json").is_file());
        assert!(
            new_dir.join("clockwork").join("gear.glb").is_file(),
            "existing assets must move atomically with renamed folder"
        );
        assert!(
            !tmp_root.join("Đỉnh Tuyết Sơn Meru v2!").exists(),
            "must never create raw unsanitized ghost folder"
        );

        // Simulate deleting project folder on disk -> rescan must prune ghost DB row cleanly
        std::fs::remove_dir_all(&new_dir).unwrap();
        let after_delete = rescan_projects_in_root(&conn, &tmp_root).expect("rescan after delete");
        assert!(
            after_delete.is_empty(),
            "deleted project folder must be pruned from DB on rescan"
        );

        let _ = std::fs::remove_dir_all(&tmp_root);
    }

    #[test]
    fn update_manifest_handles_ui_slug_rename_collision_and_open_world_chunk_cleanup() {
        let conn = Connection::open_in_memory().unwrap();
        init_schema(&conn).unwrap();
        let tmp_root = std::env::temp_dir().join(format!(
            "akunarch_proj_update_test_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(2)
        ));

        let p1 = create_project_in_root(
            &conn,
            &tmp_root,
            CreateProjectInput {
                slug: "chunk-alpha".into(),
                title: "Ô Đại Lục Alpha".into(),
                title_en: "Alpha Chunk".into(),
                kind: "open_world".into(),
                planet: "akunalia".into(),
                region_slug: "eldarin".into(),
                era: "".into(),
                era_year: None,
                lat: None,
                lng: None,
                biome: "forest".into(),
                chunk_x: 2,
                chunk_z: -3,
                cowriter_entity_id: None,
                cowriter_key: "".into(),
                unlock_chapter: Some(1),
                description_vi: "".into(),
                description_en: "".into(),
                local_image_path: None,
                concept_paths: vec![],
                bgm_audio_path: None,
                glb_path: None,
            },
        )
        .unwrap();

        let _p2 = create_project_in_root(
            &conn,
            &tmp_root,
            CreateProjectInput {
                slug: "taken-slug".into(),
                title: "Dự Án Đã Chiếm Slug".into(),
                title_en: "".into(),
                kind: "clockwork".into(),
                planet: "earth".into(),
                region_slug: "".into(),
                era: "".into(),
                era_year: None,
                lat: None,
                lng: None,
                biome: "temperate".into(),
                chunk_x: 0,
                chunk_z: 0,
                cowriter_entity_id: None,
                cowriter_key: "".into(),
                unlock_chapter: Some(1),
                description_vi: "".into(),
                description_en: "".into(),
                local_image_path: None,
                concept_paths: vec![],
                bgm_audio_path: None,
                glb_path: None,
            },
        )
        .unwrap();

        // Place an asset inside p1's chunks/ directory
        std::fs::write(
            Path::new(&p1.folder_path).join("chunks").join("terrain.bin"),
            b"heightmap",
        )
        .unwrap();

        // Collision with existing project slug must fail without touching either project
        let mut colliding = p1.manifest.clone();
        colliding.slug = "taken-slug".into();
        let err = update_project_manifest_in_root(&conn, &tmp_root, Some("chunk-alpha"), &mut colliding)
            .expect_err("must reject slug collision");
        assert!(err.contains("dự án khác"));

        // Valid UI JSON rename + coordinate update moves folder atomically, preserves id, and cleans old world_chunks row
        let mut renamed = p1.manifest.clone();
        renamed.slug = "Ô Đại Lục Beta!".into();
        renamed.chunk_x = 5;
        renamed.chunk_z = 7;
        let updated = update_project_manifest_in_root(
            &conn,
            &tmp_root,
            Some("chunk-alpha"),
            &mut renamed,
        )
        .expect("rename via update_project_manifest_in_root");
        assert_eq!(updated.id, p1.id);
        assert_eq!(updated.slug, "o-dai-luc-beta");
        assert!(!tmp_root.join("chunk-alpha").exists());
        assert!(tmp_root
            .join("o-dai-luc-beta")
            .join("chunks")
            .join("terrain.bin")
            .is_file());
        assert_eq!(list_projects(&conn).unwrap().len(), 2);

        let chunk_count_old: i64 = conn
            .query_row(
                "SELECT COUNT(*) FROM world_chunks WHERE planet='akunalia' AND chunk_x=2 AND chunk_z=-3",
                [],
                |r| r.get(0),
            )
            .unwrap();
        let chunk_count_new: i64 = conn
            .query_row(
                "SELECT COUNT(*) FROM world_chunks WHERE planet='akunalia' AND chunk_x=5 AND chunk_z=7",
                [],
                |r| r.get(0),
            )
            .unwrap();
        assert_eq!(chunk_count_old, 0, "stale chunk coordinates must be cleaned up");
        assert_eq!(chunk_count_new, 1, "new chunk coordinates must be persisted");

        let _ = std::fs::remove_dir_all(&tmp_root);
    }

    #[test]
    fn byoa_import_upload_and_manga_2k_plate_export_work_standalone_without_cowriter_key() {
        let conn = Connection::open_in_memory().unwrap();
        init_schema(&conn).unwrap();
        let tmp_root = std::env::temp_dir().join(format!(
            "akunarch_byoa_test_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(3)
        ));
        let ext_src_dir = tmp_root.join("_external_sources");
        std::fs::create_dir_all(&ext_src_dir).unwrap();

        // 1. Standalone World-First project (empty cowriter_key)
        let proj = create_project_in_root(
            &conn,
            &tmp_root,
            CreateProjectInput {
                slug: "world-first-citadel".into(),
                title: "Thành Cổ Độc Lập Đi Trước".into(),
                title_en: "Standalone World-First Citadel".into(),
                kind: "clockwork".into(),
                planet: "akunalia".into(),
                region_slug: "northern-rift".into(),
                era: "Kỷ Nguyên Khởi Thủy".into(),
                era_year: None,
                lat: None,
                lng: None,
                biome: "highland".into(),
                chunk_x: 0,
                chunk_z: 0,
                cowriter_entity_id: None,
                cowriter_key: "".into(),
                unlock_chapter: Some(1),
                description_vi: "Kỳ quan xây độc lập trước khi gắn vào chương truyện.".into(),
                description_en: "Monument built ahead of manuscript chapters.".into(),
                local_image_path: None,
                concept_paths: vec![],
                bgm_audio_path: None,
                glb_path: None,
            },
        )
        .expect("standalone project creation");
        assert_eq!(proj.manifest.cowriter_key, "");
        assert!(proj.manifest.clockwork.glb_path.is_none());

        // 2. Import external .glb + automatic .parts.json sidecar pickup
        let ext_glb = ext_src_dir.join("Hero Monument v1.glb");
        let ext_parts = ext_src_dir.join("Hero Monument v1.parts.json");
        std::fs::write(&ext_glb, b"glTF\x02\x00\x00\x00").unwrap();
        std::fs::write(
            &ext_parts,
            r#"[{"id":"base_plinth","name_vi":"Đế Đá","name_en":"Stone Plinth","dir":[0,0,0]}]"#,
        )
        .unwrap();
        let after_glb = import_external_file_in_root(
            &conn,
            &tmp_root,
            "world-first-citadel",
            "glb",
            &ext_glb.to_string_lossy(),
            true,
        )
        .expect("import external glb");
        let imported_glb_path = after_glb.manifest.clockwork.glb_path.clone().unwrap();
        assert!(Path::new(&imported_glb_path).is_file());
        assert!(imported_glb_path.ends_with(r"clockwork\hero_monument_v1.glb"));
        assert_eq!(after_glb.manifest.clockwork.parts.len(), 1);

        // 3. Upload external FL Studio .flac BGM via Base64 drag-drop
        let flac_b64 = base64::engine::general_purpose::STANDARD.encode(b"fLaC\x00\x00\x00\x22");
        let after_bgm = upload_asset_bytes_in_root(
            &conn,
            &tmp_root,
            "world-first-citadel",
            "audio",
            "FL Studio Theme Master.flac",
            &flac_b64,
            true,
        )
        .expect("upload flac bgm");
        let bgm_path = after_bgm.manifest.bgm_audio_path.clone().unwrap();
        assert!(Path::new(&bgm_path).is_file());
        assert!(bgm_path.ends_with(r"audio\fl_studio_theme_master.flac"));

        // 4. Export 2K Manga Beauty + Depth plates
        let minimal_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR";
        let png_b64 = format!(
            "data:image/png;base64,{}",
            base64::engine::general_purpose::STANDARD.encode(minimal_png)
        );
        let manga_res = save_manga_plates_in_root(
            &conn,
            &tmp_root,
            "world-first-citadel",
            Some("Góc Cổng Đông 2K"),
            2048,
            1152,
            &png_b64,
            &png_b64,
        )
        .expect("save manga plates");
        assert!(Path::new(&manga_res.beauty_plate_path).is_file());
        assert!(Path::new(&manga_res.depth_map_path).is_file());
        assert!(manga_res.beauty_plate_path.ends_with(r"manga_plates\beauty_plate.png"));
        assert!(manga_res.depth_map_path.ends_with(r"manga_plates\depth_map.png"));
        assert_eq!(manga_res.project.manifest.manga_plates.len(), 1);

        let _ = std::fs::remove_dir_all(&tmp_root);
    }

    #[test]
    fn bug03_strict_manifest_rejects_corrupt_json_and_concurrent_mutations_preserve_fields() {
        let tmp_dir = std::env::temp_dir().join(format!(
            "akunarch_bug03_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(103)
        ));
        std::fs::create_dir_all(&tmp_dir).unwrap();
        let db_path = tmp_dir.join("akunarch.db");
        let proj_root = tmp_dir.join("projects");
        let conn = crate::db::open_akunarch_db_at(&db_path).unwrap();

        let created = create_project_in_root(
            &conn,
            &proj_root,
            CreateProjectInput {
                slug: "atomic-citadel".into(),
                title: "Thành Trì Nguyên Tử".into(),
                title_en: "Atomic Citadel".into(),
                kind: "clockwork".into(),
                planet: "akunalia".into(),
                region_slug: "eryndor".into(),
                era: "".into(),
                era_year: None,
                lat: None,
                lng: None,
                biome: "temperate".into(),
                chunk_x: 0,
                chunk_z: 0,
                cowriter_entity_id: None,
                cowriter_key: "".into(),
                unlock_chapter: Some(1),
                description_vi: "Kiểm tra ghi nguyên tử.".into(),
                description_en: "Atomic write test.".into(),
                local_image_path: None,
                concept_paths: vec![],
                bgm_audio_path: None,
                glb_path: None,
            },
        )
        .unwrap();

        let manifest_file = Path::new(&created.folder_path).join("project.akun.json");
        let good_bytes = std::fs::read(&manifest_file).unwrap();

        // 1. Corrupt / 0-byte manifest must NEVER be overwritten with empty defaults
        std::fs::write(&manifest_file, b"").unwrap();
        assert!(
            mutate_project_manifest_in_root(&conn, &proj_root, "atomic-citadel", |m| {
                m.era = "Mới".into();
                Ok(())
            })
            .is_err(),
            "0-byte manifest must error instead of silently resetting to defaults"
        );
        assert_eq!(std::fs::read(&manifest_file).unwrap().len(), 0);

        // Restore valid JSON and run 2 concurrent mutations across threads
        std::fs::write(&manifest_file, &good_bytes).unwrap();
        let db1 = db_path.clone();
        let root1 = proj_root.clone();
        let t1 = std::thread::spawn(move || {
            let c1 = crate::db::open_akunarch_db_at(&db1).unwrap();
            mutate_project_manifest_in_root(&c1, &root1, "atomic-citadel", |m| {
                std::thread::sleep(std::time::Duration::from_millis(30));
                m.cinema.vfx_preset = "ember_sparks".into();
                Ok(())
            })
            .unwrap();
        });

        let db2 = db_path.clone();
        let root2 = proj_root.clone();
        let t2 = std::thread::spawn(move || {
            let c2 = crate::db::open_akunarch_db_at(&db2).unwrap();
            mutate_project_manifest_in_root(&c2, &root2, "atomic-citadel", |m| {
                std::thread::sleep(std::time::Duration::from_millis(30));
                m.bgm_audio_path = Some("audio/master.flac".into());
                Ok(())
            })
            .unwrap();
        });

        t1.join().unwrap();
        t2.join().unwrap();

        let reloaded = get_project_by_slug(&conn, "atomic-citadel").unwrap().unwrap();
        assert_eq!(reloaded.manifest.cinema.vfx_preset, "ember_sparks");
        assert_eq!(reloaded.manifest.bgm_audio_path.as_deref(), Some("audio/master.flac"));

        let disk_manifest = read_manifest_strict(Path::new(&created.folder_path)).unwrap();
        assert_eq!(disk_manifest.cinema.vfx_preset, "ember_sparks");
        assert_eq!(disk_manifest.bgm_audio_path.as_deref(), Some("audio/master.flac"));

        let leftover_tmps: Vec<_> = std::fs::read_dir(&created.folder_path)
            .unwrap()
            .filter_map(|e| e.ok())
            .filter(|e| e.file_name().to_string_lossy().ends_with(".tmp"))
            .collect();
        assert!(leftover_tmps.is_empty(), "atomic write must leave zero .tmp files");

        let _ = std::fs::remove_dir_all(&tmp_dir);
    }

    #[test]
    fn bug14_and_bug19_chunk_placement_serde_and_slug_rename_relocates_all_paths() {
        // BUG-14: deserialize legacy label/slug_ref, serialize canonical title/slug
        let legacy: ChunkPlacementItem = serde_json::from_value(serde_json::json!({
            "id": "pl_1",
            "label": "Đài Thiên Văn",
            "slug_ref": "eryndor-clocktower-concept",
            "glb_path": "E:/tmp/tower.glb",
            "x": 10.0,
            "y": 0.0,
            "z": -5.0
        }))
        .unwrap();
        assert_eq!(legacy.label, "Đài Thiên Văn");
        assert_eq!(legacy.slug_ref, "eryndor-clocktower-concept");
        let serialized = serde_json::to_value(&legacy).unwrap();
        assert_eq!(serialized["title"], "Đài Thiên Văn");
        assert_eq!(serialized["slug"], "eryndor-clocktower-concept");
        assert!(serialized.get("label").is_none());
        assert!(serialized.get("slug_ref").is_none());

        // BUG-19: renaming project slug relocates mechanism_glb_path, preview_render_path, vn_triggers, and stage_vn/episode.json
        let conn = Connection::open_in_memory().unwrap();
        init_schema(&conn).unwrap();
        let tmp_root = std::env::temp_dir().join(format!(
            "akunarch_bug19_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(119)
        ));
        let p = create_project_in_root(
            &conn,
            &tmp_root,
            CreateProjectInput {
                slug: "old-spire".into(),
                title: "Tháp Cũ".into(),
                title_en: "Old Spire".into(),
                kind: "vn_episode".into(),
                planet: "akunalia".into(),
                region_slug: "eryndor".into(),
                era: "".into(),
                era_year: None,
                lat: None,
                lng: None,
                biome: "temperate".into(),
                chunk_x: 0,
                chunk_z: 0,
                cowriter_entity_id: None,
                cowriter_key: "".into(),
                unlock_chapter: Some(1),
                description_vi: "".into(),
                description_en: "".into(),
                local_image_path: None,
                concept_paths: vec![],
                bgm_audio_path: None,
                glb_path: None,
            },
        )
        .unwrap();

        let old_folder = PathBuf::from(&p.folder_path);
        let ep_path = old_folder.join("stage_vn").join("episode.json");
        let voice_old = old_folder.join("stage_vn").join("voice_n1.wav");
        std::fs::write(
            &ep_path,
            serde_json::to_vec_pretty(&serde_json::json!({
                "episode_slug": "old-spire",
                "nodes": [{
                    "id": "n1",
                    "voice_audio_path": voice_old.to_string_lossy()
                }]
            }))
            .unwrap(),
        )
        .unwrap();

        let mut m = p.manifest.clone();
        m.slug = "new-spire".into();
        m.clockwork.mechanism_glb_path = Some(old_folder.join("clockwork").join("mech.glb").to_string_lossy().to_string());
        m.clockwork.preview_render_path = Some(old_folder.join("clockwork").join("preview.png").to_string_lossy().to_string());
        m.stage_vn.episode_json_path = Some(ep_path.to_string_lossy().to_string());
        m.chunks.vn_triggers.push(serde_json::json!({
            "id": "vt1",
            "label": "Cổng",
            "local_episode_path": ep_path.to_string_lossy()
        }));

        let updated = update_project_manifest_in_root(&conn, &tmp_root, Some("old-spire"), &mut m).unwrap();
        let new_prefix = tmp_root.join("new-spire").to_string_lossy().to_string();
        assert!(updated.manifest.clockwork.mechanism_glb_path.as_deref().unwrap().starts_with(&new_prefix));
        assert!(updated.manifest.clockwork.preview_render_path.as_deref().unwrap().starts_with(&new_prefix));
        assert!(updated.manifest.chunks.vn_triggers[0]["local_episode_path"]
            .as_str()
            .unwrap()
            .starts_with(&new_prefix));

        let relocated_ep: serde_json::Value = serde_json::from_slice(
            &std::fs::read(tmp_root.join("new-spire").join("stage_vn").join("episode.json")).unwrap(),
        )
        .unwrap();
        assert_eq!(relocated_ep["episode_slug"], "new-spire");
        assert!(relocated_ep["nodes"][0]["voice_audio_path"].as_str().unwrap().starts_with(&new_prefix));

        let _ = std::fs::remove_dir_all(&tmp_root);
    }

    #[test]
    fn vertical_audit_patch_preserves_concurrent_fields_and_blocks_duplicate_chunks() {
        let conn = Connection::open_in_memory().unwrap();
        crate::db::init_schema(&conn).unwrap();
        let tmp_root = std::env::temp_dir().join(format!("akun_proj_audit_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&tmp_root);
        std::fs::create_dir_all(&tmp_root).unwrap();

        // 1. Duplicate open_world (planet, chunk_x, chunk_z) must be rejected
        let mk_chunk = |slug: &str, cx: i32, cz: i32| CreateProjectInput {
            slug: slug.into(),
            title: format!("Ô {slug}"),
            title_en: "".into(),
            kind: "open_world".into(),
            planet: "akunalia".into(),
            region_slug: "zyberon".into(),
            era: "".into(),
            era_year: None,
            lat: None,
            lng: None,
            biome: "temperate".into(),
            chunk_x: cx,
            chunk_z: cz,
            cowriter_entity_id: None,
            cowriter_key: "".into(),
            unlock_chapter: Some(1),
            description_vi: "".into(),
            description_en: "".into(),
            local_image_path: None,
            concept_paths: vec![],
            bgm_audio_path: None,
            glb_path: None,
        };
        create_project_in_root(&conn, &tmp_root, mk_chunk("chunk-a", -1, 2)).unwrap();
        let dup_err = create_project_in_root(&conn, &tmp_root, mk_chunk("chunk-b", -1, 2))
            .expect_err("duplicate chunk coordinates must be rejected");
        assert!(dup_err.contains("chunk-a"), "unexpected error: {dup_err}");

        // 2. Cinema starter manifest & partial patch preserving concurrent clockwork fields
        let mut cin_in = mk_chunk("cinema-audit", 0, 0);
        cin_in.kind = "cinema".into();
        let cin = create_project_in_root(&conn, &tmp_root, cin_in).unwrap();
        assert_eq!(cin.manifest.cinema.vfx_preset, "rune_sparks");
        assert_eq!(cin.manifest.cinema.keyframes.len(), 3);
        assert_eq!(cin.manifest.cinema.subtitles.len(), 2);

        mutate_project_manifest_in_root(&conn, &tmp_root, "cinema-audit", |m| {
            m.clockwork.preview_render_path = Some("preview_bg.png".into());
            Ok(())
        })
        .unwrap();

        let patched = patch_project_manifest_in_root(
            &conn,
            &tmp_root,
            "cinema-audit",
            serde_json::json!({
                "cinema": {
                    "duration_sec": 14.5,
                    "mood": "arcane_night"
                }
            }),
        )
        .unwrap();
        assert_eq!(patched.manifest.cinema.duration_sec, 14.5);
        assert_eq!(patched.manifest.cinema.mood, "arcane_night");
        assert_eq!(patched.manifest.cinema.keyframes.len(), 3, "nested cinema fields not in patch must survive");
        assert!(
            patched
                .manifest
                .clockwork
                .preview_render_path
                .as_deref()
                .unwrap_or("")
                .ends_with("preview_bg.png"),
            "concurrent clockwork field must survive partial cinema patch"
        );

        // 3. Non-Latin asset filenames must never collide onto a single generic 'asset.png'
        let f1 = sanitize_asset_filename("神社.png", &["png"]).unwrap();
        let f2 = sanitize_asset_filename("寺院.png", &["png"]).unwrap();
        assert_ne!(f1, f2, "distinct non-Latin filenames must receive distinct deterministic hashes");

        // 4. Null tolerance in legacy JSON
        let legacy: ProjectManifest = serde_json::from_value(serde_json::json!({
            "slug": null,
            "title": null,
            "concept_paths": null,
            "cinema": { "keyframes": null, "subtitles": null, "mood": null }
        }))
        .expect("null fields must deserialize to defaults without error");
        assert_eq!(legacy.cinema.mood, "golden_hour");
        assert!(legacy.concept_paths.is_empty());

        let _ = std::fs::remove_dir_all(&tmp_root);
    }
}
