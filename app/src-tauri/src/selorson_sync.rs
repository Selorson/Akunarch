use crate::db::{get_setting, set_setting};
use crate::projects::{get_project_by_slug, ProjectManifest};
use chrono::{Duration, Utc};
use jsonwebtoken::{encode, EncodingKey, Header};
use rusqlite::{params, Connection};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::path::Path;

pub const DEFAULT_SELORSON_BASE_URL: &str = "http://127.0.0.1:8001";

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct StudioEntityTranslationPayload {
    pub name: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub description: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub role: Option<String>,
    #[serde(default)]
    pub aliases: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct StudioLocationSyncPayload {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub source_key: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub slug: Option<String>,
    pub name: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub kind: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub planet: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub region: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub era: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub era_year: Option<i64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub lat: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub lng: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub unlock_chapter: Option<i32>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub description: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub local_image_path: Option<String>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub local_preview_paths: Vec<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub local_intro_video_path: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub local_bgm_audio_path: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub local_clockwork_pack_path: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub clockwork_pack_version: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub local_desktop_pack_path: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub desktop_pack_version: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub local_vn_episode_path: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub vn_episode_title: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub parts: Option<Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub en: Option<StudioEntityTranslationPayload>,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct StudioChunkSyncPayload {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub source_key: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub slug: Option<String>,
    pub name: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub planet: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub region: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub biome: Option<String>,
    pub chunk_x: i32,
    pub chunk_z: i32,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub world_size: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub unlock_chapter: Option<i32>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub description: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub local_image_path: Option<String>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub local_preview_paths: Vec<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub local_chunk_pack_path: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub chunk_pack_version: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub local_splat_path: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub water_level: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub foliage_density: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub heightmap_grid: Option<Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub placements: Option<Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub audio_zones: Option<Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub spawn_points: Option<Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub vn_triggers: Option<Value>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub en: Option<StudioEntityTranslationPayload>,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct StudioVideoTranslationPayload {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub video_name: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub description: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct StudioVideoSyncPayload {
    pub video_name: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub local_video_path: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub local_thumbnail_path: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub episode_number: Option<i32>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub video_type: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub description: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub en: Option<StudioVideoTranslationPayload>,
}

/// Exact contract matching `WorldStudioSyncPayload` in `E:\Selorson\backend-v3\src\handlers\admin_sync.rs`.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct WorldStudioSyncPayload {
    pub source_app: String,
    pub force_draft: bool,
    #[serde(default)]
    pub locations: Vec<StudioLocationSyncPayload>,
    #[serde(default)]
    pub chunks: Vec<StudioChunkSyncPayload>,
    #[serde(default)]
    pub videos: Vec<StudioVideoSyncPayload>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct QaFinding {
    pub severity: String, // "blocker" | "warning" | "pass"
    pub rule_code: String,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct QaAuditReport {
    pub slug: String,
    pub passed: bool,
    pub draft_first_enforced: bool,
    pub findings: Vec<QaFinding>,
    pub payload_preview: WorldStudioSyncPayload,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SyncLogRow {
    pub id: i64,
    pub project_id: Option<i64>,
    pub target_url: String,
    pub payload_summary: Value,
    pub response: Value,
    pub created_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SelorsonConnectionConfig {
    pub base_url: String,
    pub has_token: bool,
    pub token_preview: String,
}

#[derive(Debug, Serialize, Deserialize)]
struct LocalBetaClaims {
    sub: i64,
    role: String,
    token_type: String,
    auth_version: i64,
    remember_me: bool,
    exp: i64,
    iat: i64,
}

pub fn sanitize_bearer_token(raw: &str) -> Result<String, String> {
    let trimmed = raw.trim();
    if trimmed.is_empty() {
        return Ok(String::new());
    }
    let without_scheme = if trimmed
        .get(..7)
        .is_some_and(|prefix| prefix.eq_ignore_ascii_case("bearer "))
    {
        trimmed[7..].trim()
    } else {
        trimmed
    };
    if without_scheme.is_empty() || !without_scheme.chars().all(|c| c.is_ascii_graphic()) {
        return Err(
            "Bearer Token không hợp lệ (chỉ chấp nhận chuỗi JWT ASCII chuẩn, không khoảng trắng hoặc dấu tiếng Việt)."
                .to_string(),
        );
    }
    Ok(without_scheme.to_string())
}

pub fn get_selorson_config(conn: &Connection) -> SelorsonConnectionConfig {
    let base_url = get_setting(conn, "selorson_base_url")
        .filter(|s| !s.trim().is_empty())
        .unwrap_or_else(|| DEFAULT_SELORSON_BASE_URL.to_string());
    let token = get_setting(conn, "selorson_token").unwrap_or_default();
    let trimmed = token.trim();
    let char_count = trimmed.chars().count();
    let preview = if char_count > 16 {
        let head: String = trimmed.chars().take(10).collect();
        let tail: String = trimmed.chars().skip(char_count - 6).collect();
        format!("{head}…{tail}")
    } else if char_count > 0 {
        "Đã cấu hình token".to_string()
    } else {
        "Chưa có token".to_string()
    };
    SelorsonConnectionConfig {
        base_url,
        has_token: char_count > 0,
        token_preview: preview,
    }
}

pub fn save_selorson_config(
    conn: &Connection,
    base_url: &str,
    token: Option<&str>,
) -> Result<SelorsonConnectionConfig, String> {
    let clean_url = normalize_base_url(base_url)?;
    set_setting(conn, "selorson_base_url", &clean_url)?;
    if let Some(tok) = token {
        let clean_tok = sanitize_bearer_token(tok)?;
        set_setting(conn, "selorson_token", &clean_tok)?;
    }
    Ok(get_selorson_config(conn))
}

pub fn normalize_base_url(raw: &str) -> Result<String, String> {
    let trimmed = raw.trim().trim_end_matches('/');
    if trimmed.is_empty() {
        return Ok(DEFAULT_SELORSON_BASE_URL.to_string());
    }
    if !(trimmed.starts_with("http://") || trimmed.starts_with("https://")) {
        return Err("URL Selorson phải bắt đầu bằng http:// hoặc https://".to_string());
    }
    Ok(trimmed.to_string())
}

/// Builds the exact `WorldStudioSyncPayload` from a `ProjectManifest`.
/// By Rule #5 (`Draft-First`), `force_draft` defaults to `true`.
pub fn build_sync_payload_for_project(
    manifest: &ProjectManifest,
    force_draft: bool,
) -> WorldStudioSyncPayload {
    build_sync_payload_for_project_in_folder(manifest, None, force_draft)
}

pub fn build_sync_payload_for_project_in_folder(
    manifest: &ProjectManifest,
    project_folder: Option<&Path>,
    force_draft: bool,
) -> WorldStudioSyncPayload {
    let en_entity = if !manifest.title_en.trim().is_empty() {
        Some(StudioEntityTranslationPayload {
            name: manifest.title_en.trim().to_string(),
            description: (!manifest.description_en.trim().is_empty())
                .then(|| manifest.description_en.trim().to_string()),
            role: None,
            aliases: Vec::new(),
        })
    } else {
        None
    };

    let mut locations = Vec::new();
    let mut chunks = Vec::new();
    let mut videos = Vec::new();

    match manifest.kind.as_str() {
        "open_world" => {
            let source_key = format!(
                "chunk:{}:{}:{}",
                manifest.planet, manifest.chunk_x, manifest.chunk_z
            );
            let local_img = manifest
                .local_image_path
                .clone()
                .or_else(|| manifest.concept_paths.first().cloned());
            let projects_root_dir = project_folder
                .and_then(|f| f.parent())
                .map(std::path::Path::to_path_buf)
                .unwrap_or_else(crate::db::akunarch_projects_root);
            let resolved_triggers: Vec<Value> = manifest
                .chunks
                .vn_triggers
                .iter()
                .cloned()
                .map(|mut tr| {
                    if let Some(obj) = tr.as_object_mut() {
                        let has_local = obj
                            .get("local_episode_path")
                            .and_then(Value::as_str)
                            .map(str::trim)
                            .is_some_and(|p| !p.is_empty());
                        let ep_slug = obj
                            .get("episode_slug")
                            .and_then(Value::as_str)
                            .map(str::trim)
                            .unwrap_or("")
                            .to_string();
                        if !has_local && !ep_slug.is_empty() {
                            let cand = projects_root_dir
                                .join(&ep_slug)
                                .join("stage_vn")
                                .join(format!("vn_episode_{ep_slug}.zip"));
                            if cand.is_file() {
                                obj.insert(
                                    "local_episode_path".to_string(),
                                    Value::String(cand.to_string_lossy().to_string()),
                                );
                            }
                        }
                    }
                    tr
                })
                .collect();
            chunks.push(StudioChunkSyncPayload {
                source_key: Some(source_key),
                slug: Some(manifest.slug.clone()),
                name: manifest.title.clone(),
                planet: Some(manifest.planet.clone()),
                region: (!manifest.region_slug.trim().is_empty())
                    .then(|| manifest.region_slug.clone()),
                biome: (!manifest.biome.trim().is_empty()).then(|| manifest.biome.clone()),
                chunk_x: manifest.chunk_x,
                chunk_z: manifest.chunk_z,
                world_size: Some(manifest.world_size),
                unlock_chapter: Some(manifest.unlock_chapter),
                description: (!manifest.description_vi.trim().is_empty())
                    .then(|| manifest.description_vi.clone()),
                local_image_path: local_img,
                local_preview_paths: manifest.concept_paths.clone(),
                local_chunk_pack_path: manifest.chunks.pack_zip_path.clone(),
                chunk_pack_version: Some(manifest.chunks.pack_version.clone()),
                local_splat_path: manifest.chunks.splat_path.clone(),
                water_level: Some(manifest.chunks.water_level),
                foliage_density: Some(manifest.chunks.foliage_density),
                heightmap_grid: (!manifest.chunks.heightmap_values.is_empty()).then(|| {
                    json!({
                        "resolution": manifest.chunks.grid_resolution,
                        "values": manifest.chunks.heightmap_values,
                    })
                }),
                placements: (!manifest.chunks.placements.is_empty()).then(|| {
                    // B3: bản runtime dùng KTX2 BC7 (chỉ Akunarch desktop đọc được) → Selorson nhận bản gốc _master
                    let portable: Vec<_> = manifest
                        .chunks
                        .placements
                        .iter()
                        .cloned()
                        .map(|mut pl| {
                            pl.glb_path = crate::gpu_queue::blender_source_glb(&pl.glb_path);
                            pl
                        })
                        .collect();
                    json!(portable)
                }),
                audio_zones: (!manifest.chunks.audio_zones.is_empty())
                    .then(|| json!(manifest.chunks.audio_zones)),
                spawn_points: (!manifest.chunks.spawn_points.is_empty())
                    .then(|| json!(manifest.chunks.spawn_points)),
                vn_triggers: (!resolved_triggers.is_empty())
                    .then(|| json!(resolved_triggers)),
                en: en_entity,
            });
        }
        "cinema" => {
            videos.push(StudioVideoSyncPayload {
                video_name: manifest.title.clone(),
                local_video_path: manifest.cinema.video_path.clone(),
                local_thumbnail_path: manifest
                    .cinema
                    .thumbnail_path
                    .clone()
                    .or_else(|| manifest.local_image_path.clone()),
                episode_number: manifest.cinema.episode_number,
                video_type: Some(manifest.cinema.video_type.clone()),
                description: (!manifest.description_vi.trim().is_empty())
                    .then(|| manifest.description_vi.clone()),
                en: (!manifest.title_en.trim().is_empty()).then(|| StudioVideoTranslationPayload {
                    video_name: Some(manifest.title_en.clone()),
                    description: (!manifest.description_en.trim().is_empty())
                        .then(|| manifest.description_en.clone()),
                }),
            });
        }
        // "clockwork" | "vn_episode"
        _ => {
            let source_key = if !manifest.cowriter_key.trim().is_empty() {
                manifest.cowriter_key.clone()
            } else {
                format!("akunarch:{}", manifest.slug)
            };
            let local_img = manifest
                .local_image_path
                .clone()
                .filter(|p| !p.trim().is_empty())
                .or_else(|| manifest.concept_paths.first().cloned())
                .or_else(|| {
                    manifest
                        .clockwork
                        .preview_render_path
                        .clone()
                        .filter(|p| !p.trim().is_empty())
                });
            // B3: gửi bản .glb gốc chuẩn glTF (clockwork\_master) — bản runtime KTX2 BC7 chỉ dành cho Akunarch desktop
            let pack_path = manifest
                .clockwork
                .glb_path
                .as_deref()
                .map(crate::gpu_queue::blender_source_glb);
            // P0: sa bàn cơ khí dùng bản cơ khí (có animation) nếu có; gói desktop vẫn là bản thật
            let clockwork_pack_path = manifest
                .clockwork
                .mechanism_glb_path
                .as_deref()
                .filter(|p| !p.trim().is_empty())
                .map(crate::gpu_queue::blender_source_glb)
                .or_else(|| pack_path.clone());
            locations.push(StudioLocationSyncPayload {
                source_key: Some(source_key),
                slug: Some(manifest.slug.clone()),
                name: manifest.title.clone(),
                kind: None,
                planet: Some(manifest.planet.clone()),
                region: (!manifest.region_slug.trim().is_empty())
                    .then(|| manifest.region_slug.clone()),
                era: (!manifest.era.trim().is_empty()).then(|| manifest.era.clone()),
                era_year: manifest.era_year,
                lat: manifest.lat,
                lng: manifest.lng,
                unlock_chapter: Some(manifest.unlock_chapter),
                description: (!manifest.description_vi.trim().is_empty())
                    .then(|| manifest.description_vi.clone()),
                local_image_path: local_img,
                local_preview_paths: manifest.concept_paths.clone(),
                local_intro_video_path: manifest.clockwork.intro_video_path.clone(),
                local_bgm_audio_path: manifest
                    .bgm_audio_path
                    .as_deref()
                    .map(str::trim)
                    .filter(|s| !s.is_empty())
                    .map(str::to_string),
                local_clockwork_pack_path: clockwork_pack_path,
                clockwork_pack_version: Some(manifest.clockwork.pack_version.clone()),
                local_desktop_pack_path: pack_path,
                desktop_pack_version: Some(manifest.clockwork.pack_version.clone()),
                local_vn_episode_path: manifest.stage_vn.episode_zip_path.clone(),
                vn_episode_title: manifest.stage_vn.episode_title.clone(),
                parts: (!manifest.clockwork.parts.is_empty())
                    .then(|| json!(manifest.clockwork.parts)),
                en: en_entity,
            });
        }
    }

    WorldStudioSyncPayload {
        source_app: "Akunarch".to_string(),
        force_draft,
        locations,
        chunks,
        videos,
    }
}

fn contains_phrase_boundary(haystack_lower: &str, phrase: &str) -> bool {
    let mut search_from = 0;
    while let Some(rel_idx) = haystack_lower[search_from..].find(phrase) {
        let start = search_from + rel_idx;
        let end = start + phrase.len();
        let prev_ok = haystack_lower[..start]
            .chars()
            .next_back()
            .is_none_or(|c| !c.is_alphanumeric());
        let next_ok = haystack_lower[end..]
            .chars()
            .next()
            .is_none_or(|c| !c.is_alphanumeric());
        if prev_ok && next_ok {
            return true;
        }
        search_from = start + phrase.chars().next().map_or(1, char::len_utf8);
    }
    false
}

/// Kiểm tra nhị phân `.glb` trước khi đẩy sang Selorson (`BUG-02`):
/// 1) Xác thực chữ ký glTF 2.0 (`magic == 0x46546C67`, `version == 2`, `total_len == file_len`), JSON chunk và BIN chunk hợp lệ.
/// 2) Nếu có texture KTX2 (`image/ktx2` hoặc `KHR_texture_basisu`), đọc header 16 byte KTX2 trong BIN chunk (hoặc `data:` URI)
///    và chặn ngay nếu `vkFormat` là `145` / `146` (`VK_FORMAT_BC7_UNORM_BLOCK` / `VK_FORMAT_BC7_SRGB_BLOCK`) vốn chỉ chạy trên Desktop Windows.
pub fn validate_glb_for_selorson(path: &Path, field_label: &str) -> Vec<QaFinding> {
    use base64::Engine;
    use std::io::{Read, Seek, SeekFrom};

    const KTX2_MAGIC: [u8; 12] = [
        0xAB, 0x4B, 0x54, 0x58, 0x20, 0x32, 0x30, 0xBB, 0x0D, 0x0A, 0x1A, 0x0A,
    ];
    let mut findings = Vec::new();
    let disp = path.display();

    let mut file = match std::fs::File::open(path) {
        Ok(f) => f,
        Err(e) => {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "MISSING_LOCAL_FILE".into(),
                message: format!("Không mở được tệp mô hình tại {field_label} ({disp}): {e}"),
            });
            return findings;
        }
    };
    let file_len = match file.metadata() {
        Ok(m) => m.len(),
        Err(e) => {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "INVALID_GLB_BINARY".into(),
                message: format!("Không đọc được kích thước tệp {field_label} ({disp}): {e}"),
            });
            return findings;
        }
    };
    if file_len < 20 {
        findings.push(QaFinding {
            severity: "blocker".into(),
            rule_code: "INVALID_GLB_BINARY".into(),
            message: format!(
                "Tệp {field_label} ({disp}) quá ngắn ({file_len} bytes < 20 bytes header glTF 2.0)."
            ),
        });
        return findings;
    }

    let mut hdr = [0u8; 20];
    if file.read_exact(&mut hdr).is_err() {
        findings.push(QaFinding {
            severity: "blocker".into(),
            rule_code: "INVALID_GLB_BINARY".into(),
            message: format!("Không đọc được header glTF 2.0 của {field_label} ({disp})."),
        });
        return findings;
    }
    let magic = u32::from_le_bytes([hdr[0], hdr[1], hdr[2], hdr[3]]);
    let version = u32::from_le_bytes([hdr[4], hdr[5], hdr[6], hdr[7]]);
    let total_len = u32::from_le_bytes([hdr[8], hdr[9], hdr[10], hdr[11]]) as u64;
    let json_len = u32::from_le_bytes([hdr[12], hdr[13], hdr[14], hdr[15]]) as u64;
    let json_type = u32::from_le_bytes([hdr[16], hdr[17], hdr[18], hdr[19]]);

    if magic != 0x4654_6C67 || version != 2 {
        findings.push(QaFinding {
            severity: "blocker".into(),
            rule_code: "INVALID_GLB_BINARY".into(),
            message: format!(
                "Tệp {field_label} ({disp}) không có chữ ký glTF 2.0 hợp lệ (magic=0x{magic:08X}, version={version})."
            ),
        });
        return findings;
    }
    if total_len != file_len {
        findings.push(QaFinding {
            severity: "blocker".into(),
            rule_code: "INVALID_GLB_BINARY".into(),
            message: format!(
                "Tệp {field_label} ({disp}) bị cụt hoặc lệch kích thước (header khai {total_len} bytes nhưng đĩa có {file_len} bytes)."
            ),
        });
        return findings;
    }
    if json_type != 0x4E4F_534A || json_len > 64 * 1024 * 1024 || 20 + json_len > file_len {
        findings.push(QaFinding {
            severity: "blocker".into(),
            rule_code: "INVALID_GLB_BINARY".into(),
            message: format!(
                "Chunk JSON đầu tiên của {field_label} ({disp}) không hợp lệ (type=0x{json_type:08X}, len={json_len})."
            ),
        });
        return findings;
    }

    let mut json_buf = vec![0u8; json_len as usize];
    if file.read_exact(&mut json_buf).is_err() {
        findings.push(QaFinding {
            severity: "blocker".into(),
            rule_code: "INVALID_GLB_BINARY".into(),
            message: format!("Không đọc được nội dung JSON chunk của {field_label} ({disp})."),
        });
        return findings;
    }
    let doc: Value = match serde_json::from_slice(&json_buf) {
        Ok(v) => v,
        Err(e) => {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "INVALID_GLB_BINARY".into(),
                message: format!("JSON chunk trong {field_label} ({disp}) bị hỏng: {e}"),
            });
            return findings;
        }
    };

    let mut bin_data_start: Option<u64> = None;
    let mut bin_data_len: u64 = 0;
    let next_chunk_pos = 20 + json_len;
    if next_chunk_pos < file_len {
        if next_chunk_pos + 8 > file_len {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "INVALID_GLB_BINARY".into(),
                message: format!("Chunk BIN trong {field_label} ({disp}) thiếu header 8 byte."),
            });
            return findings;
        }
        let mut bin_hdr = [0u8; 8];
        if file.read_exact(&mut bin_hdr).is_err() {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "INVALID_GLB_BINARY".into(),
                message: format!("Không đọc được header BIN chunk của {field_label} ({disp})."),
            });
            return findings;
        }
        let b_len = u32::from_le_bytes([bin_hdr[0], bin_hdr[1], bin_hdr[2], bin_hdr[3]]) as u64;
        let b_type = u32::from_le_bytes([bin_hdr[4], bin_hdr[5], bin_hdr[6], bin_hdr[7]]);
        if b_type != 0x004E_4942 || next_chunk_pos + 8 + b_len > file_len {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "INVALID_GLB_BINARY".into(),
                message: format!(
                    "Chunk BIN của {field_label} ({disp}) bị lỗi biên dữ liệu (type=0x{b_type:08X}, len={b_len})."
                ),
            });
            return findings;
        }
        bin_data_start = Some(next_chunk_pos + 8);
        bin_data_len = b_len;
    }

    let uses_basisu = ["extensionsUsed", "extensionsRequired"].iter().any(|k| {
        doc.get(*k)
            .and_then(Value::as_array)
            .is_some_and(|arr| arr.iter().any(|v| v.as_str() == Some("KHR_texture_basisu")))
    });
    let buffer_views = doc
        .get("bufferViews")
        .and_then(Value::as_array)
        .cloned()
        .unwrap_or_default();
    let images = doc
        .get("images")
        .and_then(Value::as_array)
        .cloned()
        .unwrap_or_default();

    for (img_idx, img) in images.iter().enumerate() {
        let is_ktx2 = img
            .get("mimeType")
            .and_then(Value::as_str)
            .is_some_and(|m| m.eq_ignore_ascii_case("image/ktx2"))
            || uses_basisu;
        if !is_ktx2 {
            continue;
        }
        let mut ktx_hdr = [0u8; 16];
        let mut got_hdr = false;

        if let Some(bv_idx) = img.get("bufferView").and_then(Value::as_u64) {
            let Some(bv) = buffer_views.get(bv_idx as usize) else {
                findings.push(QaFinding {
                    severity: "blocker".into(),
                    rule_code: "INVALID_GLB_BINARY".into(),
                    message: format!(
                        "Ảnh #{img_idx} trong {field_label} ({disp}) trỏ tới bufferView #{bv_idx} không tồn tại."
                    ),
                });
                return findings;
            };
            let bv_offset = bv.get("byteOffset").and_then(Value::as_u64).unwrap_or(0);
            let bv_len = bv.get("byteLength").and_then(Value::as_u64).unwrap_or(0);
            let Some(b_start) = bin_data_start else {
                findings.push(QaFinding {
                    severity: "blocker".into(),
                    rule_code: "INVALID_GLB_BINARY".into(),
                    message: format!(
                        "Ảnh KTX2 #{img_idx} trong {field_label} ({disp}) cần BIN chunk nhưng tệp không có BIN chunk."
                    ),
                });
                return findings;
            };
            if bv_len < 16 || bv_offset + bv_len > bin_data_len {
                findings.push(QaFinding {
                    severity: "blocker".into(),
                    rule_code: "INVALID_GLB_BINARY".into(),
                    message: format!(
                        "bufferView #{bv_idx} của ảnh KTX2 #{img_idx} trong {field_label} ({disp}) vượt biên BIN chunk."
                    ),
                });
                return findings;
            }
            if file.seek(SeekFrom::Start(b_start + bv_offset)).is_ok()
                && file.read_exact(&mut ktx_hdr).is_ok()
            {
                got_hdr = true;
            }
        } else if let Some(uri) = img.get("uri").and_then(Value::as_str) {
            if let Some((_, b64)) = uri.split_once(";base64,") {
                let prefix: String = b64.chars().filter(|c| !c.is_whitespace()).take(32).collect();
                if let Ok(decoded) = base64::engine::general_purpose::STANDARD.decode(prefix) {
                    if decoded.len() >= 16 {
                        ktx_hdr.copy_from_slice(&decoded[..16]);
                        got_hdr = true;
                    }
                }
            }
        }

        if got_hdr && ktx_hdr[..12] == KTX2_MAGIC {
            let vk_format =
                u32::from_le_bytes([ktx_hdr[12], ktx_hdr[13], ktx_hdr[14], ktx_hdr[15]]);
            if vk_format == 145 || vk_format == 146 {
                findings.push(QaFinding {
                    severity: "blocker".into(),
                    rule_code: "DESKTOP_ONLY_BC7_GLB".into(),
                    message: format!(
                        "Chặn đồng bộ {field_label} ({disp}): ảnh KTX2 #{img_idx} đang nén định dạng BC7 (vkFormat={vk_format}) chỉ dành cho Akunarch Desktop Windows, làm vỡ trình duyệt iOS/macOS/Android trên Selorson. Hãy giữ bản gốc _master chuẩn JPEG/PNG hoặc xuất lại mô hình đa nền tảng."
                    ),
                });
                return findings;
            }
        }
    }

    findings
}

/// Runs Pre-Flight QA & Canon Audit (`Rule #5`, `Rule #34`, `Rule #36`, `Zero-Spoiler`, file & binary `.glb` checks).
pub fn audit_project_for_sync(manifest: &ProjectManifest, force_draft: bool) -> QaAuditReport {
    audit_project_for_sync_in_folder(manifest, None, force_draft)
}

pub fn audit_project_for_sync_in_folder(
    manifest: &ProjectManifest,
    project_folder: Option<&Path>,
    force_draft: bool,
) -> QaAuditReport {
    let mut findings = Vec::new();

    // 1. Rule #5 / Rule #6 Draft-First (Mandatory blocker if turned off)
    if force_draft {
        findings.push(QaFinding {
            severity: "pass".into(),
            rule_code: "RULE_5_DRAFT_FIRST".into(),
            message: "Đảm bảo Draft-First: gói đẩy sang Selorson giữ trạng thái Nháp (force_draft = true, is_active = false).".into(),
        });
    } else {
        findings.push(QaFinding {
            severity: "blocker".into(),
            rule_code: "RULE_5_DRAFT_FIRST".into(),
            message: "Vi phạm kỷ luật Draft-First (Rule #6): bắt buộc bật force_draft = true để giữ trạng thái Nháp (is_active = false) khi đồng bộ từ Akunarch sang Selorson.".into(),
        });
    }

    // 2. Zero-Spoiler Guardrail for Location / Chunk dioramas
    if matches!(manifest.kind.as_str(), "clockwork" | "open_world") {
        let mut all_paths: Vec<&str> = manifest.concept_paths.iter().map(String::as_str).collect();
        if let Some(img) = manifest.local_image_path.as_deref() {
            all_paths.push(img);
        }
        for p in all_paths {
            let lower = p.to_ascii_lowercase();
            if lower.contains("black_crystal_seal") {
                findings.push(QaFinding {
                    severity: "blocker".into(),
                    rule_code: "ZERO_SPOILER_DIORAMA".into(),
                    message: format!(
                        "Vi phạm Zero-Spoiler: tệp '{p}' chứa chi tiết phong ấn nhân vật, cấm đưa vào mô hình địa danh /world!"
                    ),
                });
            }
        }
    }

    // 3. Rule #34 Subtext Only (No external philosopher/author/work names in VI or EN)
    let text_corpus = format!(
        "{}\n{}\n{}\n{}",
        manifest.title, manifest.description_vi, manifest.title_en, manifest.description_en
    );
    let text_lower = text_corpus.to_lowercase();
    for forbidden_name in [
        "trang tử",
        "trang chu",
        "zhuangzi",
        "khổng tử",
        "confucius",
        "lão tử",
        "laozi",
        "nietzsche",
        "dostoevsky",
        "kant",
        "kantian",
        "john rawls",
        "rawls",
        "rawlsian",
        "schopenhauer",
        "heidegger",
        "kierkegaard",
        "evagrius",
        "ponticus",
        "steins;gate",
    ] {
        if contains_phrase_boundary(&text_lower, forbidden_name) {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "RULE_34_SUBTEXT_ONLY".into(),
                message: format!(
                    "Vi phạm Rule #34 (Subtext Only): phát hiện tên riêng ngoại lai '{forbidden_name}' trong hồ sơ dự án."
                ),
            });
        }
    }

    // 4. Rule #36 Southern Dialect Check
    let vi_lower = format!("{} {}", manifest.title, manifest.description_vi).to_lowercase();
    for northern_term in [
        "bát cháo",
        "cái bát",
        "bát nước",
        "cái thìa",
        "cái cốc",
        "cái ô",
        "quả trứng",
        "cái đĩa",
        "cái chăn",
        "cái đệm",
        "chậu rửa",
        "lúc nãy",
    ] {
        if contains_phrase_boundary(&vi_lower, northern_term) {
            findings.push(QaFinding {
                severity: "warning".into(),
                rule_code: "RULE_36_SOUTHERN_LEXICON".into(),
                message: format!(
                    "Nhắc nhở Rule #36 (Phương ngữ Nam Bộ): nên thay '{northern_term}' bằng từ chuẩn Nam Bộ (chén/tô, muỗng, ly/tách, cây dù, hột gà/cái trứng, cái dĩa, cái mền, cái nệm, bồn rửa, hồi nãy)."
                ),
            });
        }
    }

    // 5. File path existence verification
    for (idx, cp) in manifest.concept_paths.iter().enumerate() {
        let trimmed_cp = cp.trim();
        if !trimmed_cp.is_empty() && !Path::new(trimmed_cp).is_file() {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "MISSING_LOCAL_FILE".into(),
                message: format!(
                    "Tệp khai báo tại concept_paths[{idx}] không tồn tại trên ổ đĩa: {trimmed_cp}"
                ),
            });
        }
    }
    for (field_label, opt_path) in [
        ("local_image_path", manifest.local_image_path.as_deref()),
        ("bgm_audio_path", manifest.bgm_audio_path.as_deref()),
        ("clockwork.glb_path", manifest.clockwork.glb_path.as_deref()),
        (
            "clockwork.mechanism_glb_path",
            manifest.clockwork.mechanism_glb_path.as_deref(),
        ),
        (
            "clockwork.preview_render_path",
            manifest.clockwork.preview_render_path.as_deref(),
        ),
        (
            "clockwork.intro_video_path",
            manifest.clockwork.intro_video_path.as_deref(),
        ),
        (
            "clockwork.mechanism_intro_video_path",
            manifest.clockwork.mechanism_intro_video_path.as_deref(),
        ),
        (
            "chunks.pack_zip_path",
            manifest.chunks.pack_zip_path.as_deref(),
        ),
        (
            "chunks.heightmap_path",
            manifest.chunks.heightmap_path.as_deref(),
        ),
        (
            "chunks.splat_path",
            manifest.chunks.splat_path.as_deref(),
        ),
        (
            "stage_vn.episode_zip_path",
            manifest.stage_vn.episode_zip_path.as_deref(),
        ),
        ("cinema.video_path", manifest.cinema.video_path.as_deref()),
        (
            "cinema.thumbnail_path",
            manifest.cinema.thumbnail_path.as_deref(),
        ),
    ] {
        if let Some(raw_p) = opt_path.map(str::trim).filter(|s| !s.is_empty()) {
            if !Path::new(raw_p).is_file() {
                findings.push(QaFinding {
                    severity: "blocker".into(),
                    rule_code: "MISSING_LOCAL_FILE".into(),
                    message: format!("Tệp khai báo tại {field_label} không tồn tại trên ổ đĩa: {raw_p}"),
                });
            }
        }
    }

    for (idx, pl) in manifest.chunks.placements.iter().enumerate() {
        let raw_p = pl.glb_path.trim();
        if raw_p.is_empty() || !Path::new(raw_p).is_file() {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "MISSING_LOCAL_FILE".into(),
                message: format!(
                    "Tệp mô hình tại chunks.placements[{idx}].glb_path không tồn tại trên ổ đĩa: {raw_p}"
                ),
            });
        } else {
            let resolved = crate::gpu_queue::blender_source_glb(raw_p);
            findings.extend(validate_glb_for_selorson(
                Path::new(&resolved),
                &format!("chunks.placements[{idx}].glb_path"),
            ));
        }
    }
    for (idx, az) in manifest.chunks.audio_zones.iter().enumerate() {
        let raw_a = az.audio_path.trim();
        if raw_a.is_empty() || !Path::new(raw_a).is_file() {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "MISSING_LOCAL_FILE".into(),
                message: format!(
                    "Tệp âm thanh tại chunks.audio_zones[{idx}].audio_path không tồn tại trên ổ đĩa: {raw_a}"
                ),
            });
        }
    }
    for (idx, tr) in manifest.chunks.vn_triggers.iter().enumerate() {
        if let Some(raw_ep) = tr
            .get("local_episode_path")
            .and_then(Value::as_str)
            .map(str::trim)
            .filter(|s| !s.is_empty())
        {
            if !Path::new(raw_ep).is_file() {
                findings.push(QaFinding {
                    severity: "blocker".into(),
                    rule_code: "MISSING_LOCAL_FILE".into(),
                    message: format!(
                        "Tệp kịch bản VN tại chunks.vn_triggers[{idx}].local_episode_path không tồn tại trên ổ đĩa: {raw_ep}"
                    ),
                });
            }
        }
    }

    // 5a. Deep binary validation of sync-bound .glb packs (blocks corrupt/truncated files & Desktop-only BC7 KTX2)
    for (field_label, opt_glb) in [
        ("clockwork.glb_path", manifest.clockwork.glb_path.as_deref()),
        (
            "clockwork.mechanism_glb_path",
            manifest.clockwork.mechanism_glb_path.as_deref(),
        ),
    ] {
        if let Some(raw_p) = opt_glb.map(str::trim).filter(|s| !s.is_empty()) {
            if Path::new(raw_p).is_file() {
                let resolved = crate::gpu_queue::blender_source_glb(raw_p);
                findings.extend(validate_glb_for_selorson(Path::new(&resolved), field_label));
            }
        }
    }

    // 5b. Deep VN Episode & Cinema Subtitle Prose Audit (Rule #36 + Rule #34 + BUG-18 fallback)
    let resolved_ep_json: Option<std::path::PathBuf> = manifest
        .stage_vn
        .episode_json_path
        .as_deref()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(std::path::PathBuf::from)
        .or_else(|| project_folder.map(|f| f.join("stage_vn").join("episode.json")));

    if let Some(ep_json_path) = resolved_ep_json {
        if ep_json_path.is_file() {
            match std::fs::read_to_string(&ep_json_path) {
                Ok(raw_ep) => {
                    match serde_json::from_str::<crate::workbenches::VnEpisodeDocument>(&raw_ep) {
                        Ok(ep_doc) => {
                            for issue in crate::workbenches::lint_vn_episode_prose(&ep_doc) {
                                findings.push(QaFinding {
                                    severity: issue.severity,
                                    rule_code: issue.rule_code,
                                    message: format!("[VN {}] {}", issue.location, issue.message),
                                });
                            }
                            let ep_base_dir = ep_json_path.parent().unwrap_or_else(|| Path::new("."));
                            let check_vn_media = |label: String, opt_p: Option<&str>, findings: &mut Vec<QaFinding>| {
                                let Some(raw_m) = opt_p.map(str::trim).filter(|s| !s.is_empty()) else {
                                    return;
                                };
                                let direct = Path::new(raw_m);
                                let exists = direct.is_file() || ep_base_dir.join(raw_m).is_file();
                                if !exists {
                                    findings.push(QaFinding {
                                        severity: "blocker".into(),
                                        rule_code: "MISSING_LOCAL_FILE".into(),
                                        message: format!(
                                            "Tệp tài nguyên kịch bản VN tại {label} không tồn tại trên ổ đĩa: {raw_m}"
                                        ),
                                    });
                                }
                            };
                            check_vn_media(
                                "episode.bgm_path".into(),
                                ep_doc.bgm_path.as_deref(),
                                &mut findings,
                            );
                            check_vn_media(
                                "episode.default_backdrop_path".into(),
                                ep_doc.default_backdrop_path.as_deref(),
                                &mut findings,
                            );
                            for c in &ep_doc.cast {
                                check_vn_media(
                                    format!("episode.cast[{}].portrait_path", c.id),
                                    c.portrait_path.as_deref(),
                                    &mut findings,
                                );
                            }
                            for n in &ep_doc.nodes {
                                check_vn_media(
                                    format!("episode.nodes[{}].backdrop_path", n.id),
                                    n.backdrop_path.as_deref(),
                                    &mut findings,
                                );
                                check_vn_media(
                                    format!("episode.nodes[{}].bgm_override_path", n.id),
                                    n.bgm_override_path.as_deref(),
                                    &mut findings,
                                );
                                check_vn_media(
                                    format!("episode.nodes[{}].voice_vi_path", n.id),
                                    n.voice_vi_path.as_deref(),
                                    &mut findings,
                                );
                                check_vn_media(
                                    format!("episode.nodes[{}].voice_en_path", n.id),
                                    n.voice_en_path.as_deref(),
                                    &mut findings,
                                );
                            }
                        }
                        Err(e) => {
                            findings.push(QaFinding {
                                severity: "blocker".into(),
                                rule_code: "INVALID_VN_EPISODE_JSON".into(),
                                message: format!(
                                    "Tệp kịch bản VN tại {} bị lỗi cú pháp hoặc sai lược đồ VnEpisodeDocument: {e}",
                                    ep_json_path.display()
                                ),
                            });
                        }
                    }
                }
                Err(e) => {
                    findings.push(QaFinding {
                        severity: "blocker".into(),
                        rule_code: "INVALID_VN_EPISODE_JSON".into(),
                        message: format!(
                            "Không đọc được tệp kịch bản VN tại {}: {e}",
                            ep_json_path.display()
                        ),
                    });
                }
            }
        }
    }

    if manifest.kind == "vn_episode"
        && manifest
            .stage_vn
            .episode_zip_path
            .as_deref()
            .map(str::trim)
            .unwrap_or("")
            .is_empty()
    {
        findings.push(QaFinding {
            severity: "blocker".into(),
            rule_code: "VN_EPISODE_ZIP_PENDING".into(),
            message: "Dự án loại 'vn_episode' chưa đóng gói stage_vn.episode_zip_path (.zip); hãy bấm Đóng gói .zip trước khi đẩy sang Selorson.".into(),
        });
    }

    for cue in &manifest.cinema.subtitles {
        if cue.text_vi.contains('—') {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "RULE_36_NO_EM_DASH".into(),
                message: format!(
                    "Phụ đề cinema cue '{}' chứa dấu gạch ngang dài '—' bị cấm theo Rule #36.",
                    cue.id
                ),
            });
        }
        if contains_phrase_boundary(&cue.text_vi.to_lowercase(), "ạ") {
            findings.push(QaFinding {
                severity: "blocker".into(),
                rule_code: "RULE_36_NO_PARTICLE_A".into(),
                message: format!(
                    "Phụ đề cinema cue '{}' dùng trợ từ 'ạ' trái phương ngữ Nam Bộ (Rule #36).",
                    cue.id
                ),
            });
        }
    }

    // Cinema sync requires an actual video file on disk so Selorson ingests it
    if manifest.kind == "cinema"
        && manifest
            .cinema
            .video_path
            .as_deref()
            .map(str::trim)
            .unwrap_or("")
            .is_empty()
    {
        findings.push(QaFinding {
            severity: "blocker".into(),
            rule_code: "CINEMA_VIDEO_PENDING".into(),
            message: "Dự án loại 'cinema' chưa gắn cinema.video_path (.mp4); hãy kết xuất hoặc nhập video .mp4 trước khi đồng bộ sang Selorson.".into(),
        });
    }

    let has_blocker = findings.iter().any(|f| f.severity == "blocker");
    if !has_blocker {
        findings.push(QaFinding {
            severity: "pass".into(),
            rule_code: "CANON_QA_READY".into(),
            message: "Hồ sơ dự án đạt chuẩn kiểm định Canon & Hợp đồng WorldStudioSyncPayload.".into(),
        });
    }

    let payload_preview = build_sync_payload_for_project_in_folder(manifest, project_folder, force_draft);

    QaAuditReport {
        slug: manifest.slug.clone(),
        passed: !has_blocker,
        draft_first_enforced: force_draft,
        findings,
        payload_preview,
    }
}

/// Logs in via `POST /api/v1/auth/login` on Selorson and saves the returned JWT token
/// without exposing the raw JWT back across the Tauri IPC boundary.
pub async fn login_to_selorson(
    conn_db_path: &Path,
    base_url: &str,
    email: &str,
    password: &str,
) -> Result<SelorsonConnectionConfig, String> {
    let clean_url = normalize_base_url(base_url)?;
    let endpoint = format!("{clean_url}/api/v1/auth/login");
    let client = reqwest::Client::builder()
        .timeout(std::time::Duration::from_secs(10))
        .build()
        .map_err(|e| e.to_string())?;

    let resp = client
        .post(&endpoint)
        .json(&json!({
            "email": email.trim(),
            "password": password,
            "remember_me": true
        }))
        .send()
        .await
        .map_err(|e| format!("Không kết nối được tới Selorson ({endpoint}): {e}"))?;

    let status = resp.status();
    let body: Value = resp
        .json()
        .await
        .map_err(|e| format!("Phản hồi đăng nhập không hợp lệ (HTTP {status}): {e}"))?;

    if !body.get("success").and_then(Value::as_bool).unwrap_or(false) {
        let msg = body
            .get("message")
            .and_then(Value::as_str)
            .unwrap_or("Đăng nhập thất bại");
        return Err(format!("Selorson từ chối đăng nhập: {msg}"));
    }

    let token = body
        .get("data")
        .and_then(|d| d.get("token"))
        .and_then(Value::as_str)
        .ok_or_else(|| "Đăng nhập thành công nhưng không nhận được access token (có thể tài khoản bật 2FA — hãy dán Bearer Token trực tiếp).".to_string())?;

    let conn = crate::db::open_akunarch_db_at(conn_db_path)?;
    save_selorson_config(&conn, &clean_url, Some(token))
}

fn read_jwt_secret_from_env_file(env_path: &Path) -> Option<String> {
    let raw = std::fs::read_to_string(env_path).ok()?;
    for line in raw.lines() {
        let trimmed = line.trim();
        if let Some(rest) = trimmed.strip_prefix("JWT_SECRET=") {
            let val = rest.trim().trim_matches('"').trim_matches('\'');
            if !val.is_empty() {
                return Some(val.to_string());
            }
        }
    }
    None
}

/// Attempts 1-click Local Beta Admin authentication when `Selorson Beta` is running on loopback (`127.0.0.1` / `localhost` / `[::1]`).
/// Reads `JWT_SECRET` (read-only) from `%APPDATA%\com.selorson.app\backend.env` (release `Selorson Admin\app.exe`)
/// and `E:\Selorson\backend-v3\.env` (standalone `backend-v3`), testing both `::desktop-local` and standalone secrets.
pub fn mint_local_selorson_beta_candidates() -> Vec<String> {
    let mut env_paths: Vec<std::path::PathBuf> = Vec::new();
    if let Some(appdata) = std::env::var_os("APPDATA") {
        env_paths.push(
            std::path::PathBuf::from(appdata)
                .join("com.selorson.app")
                .join("backend.env"),
        );
    }
    env_paths.push(std::path::PathBuf::from(r"E:\Selorson\backend-v3\.env"));

    let mut base_secrets: Vec<String> = Vec::new();
    for p in &env_paths {
        if let Some(sec) = read_jwt_secret_from_env_file(p) {
            if !base_secrets.contains(&sec) {
                base_secrets.push(sec);
            }
        }
    }
    if base_secrets.is_empty() {
        return Vec::new();
    }

    let now = Utc::now();
    let exp = (now + Duration::hours(12)).timestamp();
    let iat = now.timestamp();

    let mut out = Vec::new();
    for secret in base_secrets {
        for candidate_secret in [format!("{secret}::desktop-local"), secret] {
            for auth_ver in 0..=15i64 {
                let claims = LocalBetaClaims {
                    sub: 1,
                    role: "admin".to_string(),
                    token_type: "access".to_string(),
                    auth_version: auth_ver,
                    remember_me: false,
                    exp,
                    iat,
                };
                if let Ok(tok) = encode(
                    &Header::default(),
                    &claims,
                    &EncodingKey::from_secret(candidate_secret.as_bytes()),
                ) {
                    out.push(tok);
                }
            }
        }
    }
    out
}

pub fn is_loopback_url(url: &str) -> bool {
    let trimmed = url.trim();
    let Some(rest) = trimmed
        .strip_prefix("http://")
        .or_else(|| trimmed.strip_prefix("https://"))
    else {
        return false;
    };
    let authority = rest.split(['/', '?', '#']).next().unwrap_or("");
    if authority.is_empty() || authority.contains('@') {
        return false;
    }
    let host = if let Some(bracketed) = authority.strip_prefix('[') {
        let Some((ipv6, after)) = bracketed.split_once(']') else {
            return false;
        };
        if !after.is_empty() && !after.starts_with(':') {
            return false;
        }
        ipv6
    } else {
        authority.split_once(':').map_or(authority, |(h, _port)| h)
    };
    host.eq_ignore_ascii_case("localhost") || host == "127.0.0.1" || host == "::1"
}

async fn resolve_initial_token(
    conn_db_path: &Path,
    clean_url: &str,
    client: &reqwest::Client,
) -> Result<String, String> {
    let saved_token = crate::db::open_akunarch_db_at(conn_db_path)
        .ok()
        .and_then(|c| get_setting(&c, "selorson_token"))
        .unwrap_or_default();

    if let Ok(clean_tok) = sanitize_bearer_token(&saved_token) {
        if !clean_tok.is_empty() {
            return Ok(clean_tok);
        }
    }

    try_mint_loopback_token(conn_db_path, clean_url, client).await
}

async fn try_mint_loopback_token(
    conn_db_path: &Path,
    clean_url: &str,
    client: &reqwest::Client,
) -> Result<String, String> {
    if is_loopback_url(clean_url) {
        let overview_url = format!("{clean_url}/api/v1/admin/world/overview");
        for candidate in mint_local_selorson_beta_candidates() {
            match client.get(&overview_url).bearer_auth(&candidate).send().await {
                Ok(resp) if resp.status().is_success() => {
                    let is_real_admin_json = resp
                        .json::<Value>()
                        .await
                        .ok()
                        .and_then(|b| b.get("success").and_then(Value::as_bool))
                        .unwrap_or(false);
                    if is_real_admin_json {
                        if let Ok(conn) = crate::db::open_akunarch_db_at(conn_db_path) {
                            let _ = set_setting(&conn, "selorson_token", &candidate);
                        }
                        return Ok(candidate);
                    }
                }
                Err(e) => {
                    return Err(format!(
                        "Selorson Beta tại {clean_url} hiện chưa bật (hãy mở Selorson Admin hoặc backend-v3): {e}"
                    ));
                }
                _ => continue,
            }
        }
    }

    Err(
        "Chưa có phiên đăng nhập Admin hợp lệ với Selorson. Hãy đăng nhập hoặc dán Bearer Token."
            .to_string(),
    )
}

/// Inbound check & world catalog overview (`GET /api/v1/admin/world/overview`).
pub async fn fetch_selorson_world_overview(
    conn_db_path: &Path,
    override_base_url: Option<&str>,
) -> Result<Value, String> {
    let has_override = override_base_url.is_some_and(|s| !s.trim().is_empty());
    let configured_url = {
        let conn = crate::db::open_akunarch_db_at(conn_db_path)?;
        if let Some(u) = override_base_url.filter(|s| !s.trim().is_empty()) {
            normalize_base_url(u)?
        } else {
            get_selorson_config(&conn).base_url
        }
    };

    let client = reqwest::Client::builder()
        .timeout(std::time::Duration::from_secs(8))
        .build()
        .map_err(|e| e.to_string())?;

    let mut token = resolve_initial_token(conn_db_path, &configured_url, &client).await?;
    let endpoint = format!("{configured_url}/api/v1/admin/world/overview");

    let mut resp = client
        .get(&endpoint)
        .bearer_auth(&token)
        .send()
        .await
        .map_err(|e| format!("Không gọi được {endpoint}: {e}"))?;

    if resp.status() == reqwest::StatusCode::UNAUTHORIZED && is_loopback_url(&configured_url) {
        if let Ok(fresh) = try_mint_loopback_token(conn_db_path, &configured_url, &client).await {
            token = fresh;
            resp = client
                .get(&endpoint)
                .bearer_auth(&token)
                .send()
                .await
                .map_err(|e| format!("Không gọi được {endpoint}: {e}"))?;
        }
    }

    let status = resp.status();
    let body: Value = resp
        .json()
        .await
        .map_err(|e| format!("Phản hồi JSON từ {endpoint} lỗi (HTTP {status}): {e}"))?;

    if !status.is_success() || !body.get("success").and_then(Value::as_bool).unwrap_or(false) {
        let msg = body
            .get("message")
            .and_then(Value::as_str)
            .unwrap_or("Không đọc được tổng quan /admin/world/overview");
        return Err(format!("Selorson trả lỗi (HTTP {status}): {msg}"));
    }

    if has_override {
        if let Ok(conn) = crate::db::open_akunarch_db_at(conn_db_path) {
            let _ = set_setting(&conn, "selorson_base_url", &configured_url);
        }
    }

    Ok(body)
}

/// Outbound push (`POST /api/v1/admin/sync/world-studio`) with mandatory QA audit & `sync_logs` persistence.
pub async fn push_project_to_selorson(
    conn_db_path: &Path,
    slug: &str,
    force_draft: Option<bool>,
    override_base_url: Option<&str>,
) -> Result<Value, String> {
    let draft_flag = force_draft.unwrap_or(true);
    let has_override = override_base_url.is_some_and(|s| !s.trim().is_empty());
    let (project_id, folder_path, manifest, base_url) = {
        let conn = crate::db::open_akunarch_db_at(conn_db_path)?;
        let proj = get_project_by_slug(&conn, slug)?
            .ok_or_else(|| format!("Không tìm thấy dự án '{slug}' trong Akunarch."))?;
        let url = if let Some(u) = override_base_url.filter(|s| !s.trim().is_empty()) {
            normalize_base_url(u)?
        } else {
            get_selorson_config(&conn).base_url
        };
        (proj.id, proj.folder_path, proj.manifest, url)
    };

    let audit = audit_project_for_sync_in_folder(&manifest, Some(Path::new(&folder_path)), draft_flag);
    if !audit.passed {
        let blockers: Vec<String> = audit
            .findings
            .iter()
            .filter(|f| f.severity == "blocker")
            .map(|f| format!("[{}] {}", f.rule_code, f.message))
            .collect();
        return Err(format!(
            "Chặn đồng bộ do vi phạm kiểm định QA:\n{}",
            blockers.join("\n")
        ));
    }

    let client = reqwest::Client::builder()
        .timeout(std::time::Duration::from_secs(300))
        .build()
        .map_err(|e| e.to_string())?;

    let mut token = resolve_initial_token(conn_db_path, &base_url, &client).await?;
    let endpoint = format!("{base_url}/api/v1/admin/sync/world-studio");

    let payload = audit.payload_preview;
    let payload_summary = json!({
        "slug": manifest.slug,
        "kind": manifest.kind,
        "force_draft": payload.force_draft,
        "locations_count": payload.locations.len(),
        "chunks_count": payload.chunks.len(),
        "videos_count": payload.videos.len(),
    });

    let send_res = client
        .post(&endpoint)
        .bearer_auth(&token)
        .json(&payload)
        .send()
        .await;

    let mut resp = match send_res {
        Ok(r) => r,
        Err(e) => {
            if let Ok(conn) = crate::db::open_akunarch_db_at(conn_db_path) {
                let now = Utc::now().to_rfc3339();
                let err_json = json!({ "success": false, "network_error": e.to_string() });
                let _ = conn.execute(
                    "INSERT INTO sync_logs (project_id, target_url, payload_summary_json, response_json, created_at)
                     VALUES (?1, ?2, ?3, ?4, ?5)",
                    params![
                        project_id,
                        endpoint,
                        serde_json::to_string(&payload_summary).unwrap_or_default(),
                        serde_json::to_string(&err_json).unwrap_or_default(),
                        now
                    ],
                );
            }
            return Err(format!("Lỗi gửi POST tới {endpoint}: {e}"));
        }
    };

    if resp.status() == reqwest::StatusCode::UNAUTHORIZED && is_loopback_url(&base_url) {
        if let Ok(fresh) = try_mint_loopback_token(conn_db_path, &base_url, &client).await {
            token = fresh;
            resp = client
                .post(&endpoint)
                .bearer_auth(&token)
                .json(&payload)
                .send()
                .await
                .map_err(|e| format!("Lỗi gửi POST tới {endpoint}: {e}"))?;
        }
    }

    let status = resp.status();
    let resp_json: Value = resp
        .json()
        .await
        .unwrap_or_else(|e| json!({ "success": false, "http_status": status.as_u16(), "parse_error": e.to_string() }));

    let verdict = judge_sync_response(status.is_success(), &status.to_string(), &resp_json);

    // Record in sync_logs regardless of outcome for full auditability
    {
        let conn = crate::db::open_akunarch_db_at(conn_db_path)?;
        let now = Utc::now().to_rfc3339();
        let _ = conn.execute(
            "INSERT INTO sync_logs (project_id, target_url, payload_summary_json, response_json, created_at)
             VALUES (?1, ?2, ?3, ?4, ?5)",
            params![
                project_id,
                endpoint,
                serde_json::to_string(&payload_summary).unwrap_or_default(),
                serde_json::to_string(&resp_json).unwrap_or_default(),
                now
            ],
        );

        if has_override && status.is_success() {
            let _ = set_setting(&conn, "selorson_base_url", &base_url);
        }

        // Kết quả một phần (có data.errors) giữ nguyên trạng thái cũ của dự án, không coi là đã đồng bộ xong.
        if matches!(verdict, SyncVerdict::Complete { .. }) {
            let _ = conn.execute(
                "UPDATE projects SET status = 'synced_draft', last_synced_at = ?2, updated_at = ?2 WHERE id = ?1",
                params![project_id, now],
            );
        }
    }

    if let SyncVerdict::Failed(msg) = verdict {
        return Err(msg);
    }

    Ok(resp_json)
}

/// Kết luận về phản hồi `/admin/sync/world-studio`: thất bại, một phần (có `data.errors`), hoặc hoàn tất.
#[derive(Debug, PartialEq)]
pub enum SyncVerdict {
    Failed(String),
    Partial { errors: Vec<String>, warnings: Vec<String> },
    Complete { warnings: Vec<String> },
}

/// `data.errors`/`data.warnings` của Selorson là object `{kind,item,asset,message}` (chuỗi trần vẫn được chấp nhận).
fn string_items(resp: &Value, key: &str) -> Vec<String> {
    let part = |o: &Value, k: &str| o.get(k).and_then(Value::as_str).map(str::trim).unwrap_or("").to_string();
    resp.pointer(&format!("/data/{key}"))
        .and_then(Value::as_array)
        .into_iter()
        .flatten()
        .filter_map(|v| match v {
            Value::Null => None,
            Value::String(s) => Some(s.clone()),
            Value::Object(_) => {
                let head = ["kind", "item", "asset"]
                    .iter()
                    .map(|k| part(v, k))
                    .filter(|p| !p.is_empty())
                    .collect::<Vec<_>>()
                    .join(" ");
                let msg = part(v, "message");
                Some(match (head.is_empty(), msg.is_empty()) {
                    (true, true) => v.to_string(),
                    (true, false) => msg,
                    (false, true) => head,
                    (false, false) => format!("{head}: {msg}"),
                })
            }
            other => Some(other.to_string()),
        })
        .collect()
}

pub fn judge_sync_response(http_ok: bool, http_status: &str, resp: &Value) -> SyncVerdict {
    let success = resp.get("success").and_then(Value::as_bool).unwrap_or(false);
    let errors = string_items(resp, "errors");
    let warnings = string_items(resp, "warnings");
    if !http_ok || !success {
        let msg = resp.get("message").and_then(Value::as_str).unwrap_or("Đồng bộ thất bại");
        let detail = if errors.is_empty() { String::new() } else { format!(" ({})", errors.join("; ")) };
        return SyncVerdict::Failed(format!("Selorson trả lỗi (HTTP {http_status}): {msg}{detail}"));
    }
    if let Some(data_obj) = resp.get("data").and_then(Value::as_object) {
        const COUNT_KEYS: [&str; 9] = [
            "created_locations",
            "updated_locations",
            "created_chunks",
            "updated_chunks",
            "synced_videos",
            "locations_upserted",
            "chunks_upserted",
            "vn_episodes_ingested",
            "videos_ingested",
        ];
        let has_any_counter = COUNT_KEYS.iter().any(|k| data_obj.contains_key(*k));
        if has_any_counter {
            let total_synced: u64 = COUNT_KEYS
                .iter()
                .filter_map(|k| data_obj.get(*k).and_then(Value::as_u64))
                .sum();
            if total_synced == 0 {
                let detail = if errors.is_empty() {
                    String::new()
                } else {
                    format!(" ({})", errors.join("; "))
                };
                return SyncVerdict::Failed(format!(
                    "Selorson phản hồi HTTP {http_status} nhưng không có mục nào được đồng bộ (tổng địa danh/chunk/video = 0){detail}."
                ));
            }
        }
    }
    if errors.is_empty() {
        SyncVerdict::Complete { warnings }
    } else {
        SyncVerdict::Partial { errors, warnings }
    }
}

pub fn list_sync_logs(conn: &Connection, limit: usize) -> Result<Vec<SyncLogRow>, String> {
    let mut stmt = conn
        .prepare(
            "SELECT id, project_id, target_url, payload_summary_json, response_json, created_at
             FROM sync_logs
             ORDER BY id DESC
             LIMIT ?1",
        )
        .map_err(|e| format!("Lỗi đọc bảng sync_logs: {e}"))?;
    let rows = stmt
        .query_map(params![limit.max(1) as i64], |r| {
            let sum_raw: String = r.get(3)?;
            let resp_raw: String = r.get(4)?;
            Ok(SyncLogRow {
                id: r.get(0)?,
                project_id: r.get(1)?,
                target_url: r.get(2)?,
                payload_summary: serde_json::from_str(&sum_raw).unwrap_or_else(|_| json!({})),
                response: serde_json::from_str(&resp_raw).unwrap_or_else(|_| json!({})),
                created_at: r.get(5)?,
            })
        })
        .map_err(|e| format!("Lỗi duyệt sync_logs: {e}"))?;
    let mut out = Vec::new();
    for r in rows {
        out.push(r.map_err(|e| e.to_string())?);
    }
    Ok(out)
}

// ---------------- Đợt 5 · GĐ4: đẩy tập VN v2 sang Selorson Beta (luôn Nháp) ----------------

/// Thân `POST /api/v1/admin/vn/episodes`: chỉ đường dẫn tệp trên máy. Selorson Beta chạy cùng máy đọc tệp
/// trong vùng Studio được phép, tự kiểm sha256 từng tệp streamed theo `manifest.json` và luôn đặt Nháp.
pub fn build_vn_push_body(pack: &crate::vn_pack::VnPackV2Result) -> Value {
    let streamed: serde_json::Map<String, Value> = pack
        .streamed
        .iter()
        .map(|s| (s.scene_id.clone(), json!(s.file_path)))
        .collect();
    json!({
        "source_app": "akunarch-vn",
        "local_package_path": pack.zip_path,
        "streamed_files": streamed,
    })
}

/// Kết luận phản hồi Selorson: lỗi HTTP/`success=false` → báo lỗi; nhận rồi mà không ở Nháp cũng coi là lỗi.
pub fn judge_vn_push_response(http_ok: bool, http_status: &str, resp: &Value) -> Result<Value, String> {
    let msg = resp.get("message").and_then(Value::as_str).unwrap_or("").trim();
    if !http_ok || resp.get("success").and_then(Value::as_bool) != Some(true) {
        return Err(if msg.is_empty() {
            format!("Selorson từ chối tập VN ({http_status}).")
        } else {
            format!("Selorson từ chối tập VN ({http_status}): {msg}")
        });
    }
    if resp.pointer("/data/is_active").and_then(Value::as_bool) != Some(false) {
        return Err("Selorson nhận tập VN nhưng không báo trạng thái Nháp (is_active=false); kiểm lại trong Selorson Admin.".into());
    }
    Ok(resp.clone())
}

pub async fn push_vn_episode_to_selorson(
    conn_db_path: &Path,
    pack: &crate::vn_pack::VnPackV2Result,
) -> Result<Value, String> {
    let base_url = {
        let conn = crate::db::open_akunarch_db_at(conn_db_path)?;
        get_selorson_config(&conn).base_url
    };
    let client = reqwest::Client::builder()
        .timeout(std::time::Duration::from_secs(300))
        .build()
        .map_err(|e| e.to_string())?;
    let mut token = resolve_initial_token(conn_db_path, &base_url, &client).await?;
    let endpoint = format!("{base_url}/api/v1/admin/vn/episodes");
    let body = build_vn_push_body(pack);
    let send = |tok: String| client.post(&endpoint).bearer_auth(tok).json(&body).send();
    let mut resp = send(token.clone())
        .await
        .map_err(|e| format!("Lỗi gửi POST tới {endpoint}: {e}"))?;
    if resp.status() == reqwest::StatusCode::UNAUTHORIZED && is_loopback_url(&base_url) {
        if let Ok(fresh) = try_mint_loopback_token(conn_db_path, &base_url, &client).await {
            token = fresh;
            resp = send(token)
                .await
                .map_err(|e| format!("Lỗi gửi POST tới {endpoint}: {e}"))?;
        }
    }
    let status = resp.status();
    let resp_json: Value = resp
        .json()
        .await
        .unwrap_or_else(|e| json!({ "success": false, "http_status": status.as_u16(), "parse_error": e.to_string() }));
    judge_vn_push_response(status.is_success(), &status.to_string(), &resp_json)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::db::open_akunarch_db_at;
    use crate::projects::{create_project_in_root, CreateProjectInput};
    use tokio::io::{AsyncReadExt, AsyncWriteExt};
    use tokio::net::TcpListener;

    #[test]
    fn selorson_sync_verdict_distinguishes_failed_partial_and_complete() {
        let ok = |v: Value| judge_sync_response(true, "200 OK", &v);
        assert_eq!(ok(json!({ "success": true, "data": { "created_locations": 1 } })), SyncVerdict::Complete { warnings: vec![] });
        // cảnh báo: vẫn hoàn tất
        assert_eq!(
            ok(json!({ "success": true, "data": { "warnings": ["ảnh gallery lỗi"] } })),
            SyncVerdict::Complete { warnings: vec!["ảnh gallery lỗi".into()] }
        );
        // success:true nhưng có errors -> một phần, không được coi là đã đồng bộ xong
        assert_eq!(
            ok(json!({ "success": true, "data": { "errors": ["place-a: thiếu glb"], "warnings": ["w"] } })),
            SyncVerdict::Partial { errors: vec!["place-a: thiếu glb".into()], warnings: vec!["w".into()] }
        );
        // backend thật trả errors/warnings là object {kind,item,asset,message}
        assert_eq!(
            ok(json!({ "success": true, "data": {
                "errors": [{ "kind": "location", "item": "eldarin", "asset": "glb", "message": "thiếu file" },
                           { "kind": "chunk", "item": "", "asset": "", "message": "lỗi lưới" }, { "foo": 1 }],
                "warnings": [{ "kind": "location", "item": "eldarin", "asset": "preview", "message": "ảnh hỏng" }]
            } })),
            SyncVerdict::Partial {
                errors: vec!["location eldarin glb: thiếu file".into(), "chunk: lỗi lưới".into(), r#"{"foo":1}"#.into()],
                warnings: vec!["location eldarin preview: ảnh hỏng".into()]
            }
        );
        // errors rỗng / sai kiểu -> không phải một phần
        assert_eq!(ok(json!({ "success": true, "data": { "errors": [] } })), SyncVerdict::Complete { warnings: vec![] });
        assert_eq!(ok(json!({ "success": true, "data": { "errors": "x" } })), SyncVerdict::Complete { warnings: vec![] });
        // success:false kèm errors -> thất bại, thông báo nêu cả lỗi từng mục
        match ok(json!({ "success": false, "message": "Không tạo được gì", "data": { "errors": ["e1", "e2"] } })) {
            SyncVerdict::Failed(m) => assert!(m.contains("Không tạo được gì") && m.contains("e1") && m.contains("e2"), "{m}"),
            other => panic!("{other:?}"),
        }
        // HTTP lỗi dù body success:true -> thất bại
        assert!(matches!(
            judge_sync_response(false, "500 Internal Server Error", &json!({ "success": true })),
            SyncVerdict::Failed(_)
        ));
    }

    #[test]
    fn sync_payload_sends_portable_master_glb_not_ktx2_runtime() {
        let conn = Connection::open_in_memory().unwrap();
        crate::db::init_schema(&conn).unwrap();
        let tmp_root = std::env::temp_dir().join(format!(
            "akunarch_sync_master_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(5)
        ));
        let proj = create_project_in_root(
            &conn,
            &tmp_root,
            CreateProjectInput {
                slug: "ktx-demo".into(),
                title: "Đền Thử".into(),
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
        let clock = tmp_root.join("ktx-demo").join("clockwork");
        std::fs::create_dir_all(clock.join("_master")).unwrap();
        std::fs::write(clock.join("ktx-demo.glb"), b"bc7").unwrap();
        std::fs::write(clock.join("_master").join("ktx-demo.glb"), b"jpeg").unwrap();
        let runtime = clock.join("ktx-demo.glb").to_string_lossy().to_string();
        let master = clock.join("_master").join("ktx-demo.glb").to_string_lossy().to_string();

        let mut m = proj.manifest.clone();
        m.clockwork.glb_path = Some(runtime.clone());
        let v = serde_json::to_value(build_sync_payload_for_project(&m, true)).unwrap();
        let loc = &v["locations"][0];
        assert_eq!(loc["local_clockwork_pack_path"], json!(master));
        assert_eq!(loc["local_desktop_pack_path"], json!(master));

        let mut c = proj.manifest.clone();
        c.kind = "open_world".into();
        c.chunks.placements = serde_json::from_value(json!([
            { "id": "p1", "label": "Đền", "glb_path": runtime, "x": 1.0 }
        ]))
        .unwrap();
        let cv = serde_json::to_value(build_sync_payload_for_project(&c, true)).unwrap();
        let pl = cv
            .pointer("/chunks/0/placements/0/glb_path")
            .unwrap_or_else(|| panic!("không thấy placements trong payload: {cv}"));
        assert_eq!(pl, &json!(master));

        // P0: có bản cơ khí → gói sa bàn (clockwork pack) là bản cơ khí _master, gói desktop vẫn là bản thật
        std::fs::write(clock.join("ktx-demo_mechanism.glb"), b"bc7").unwrap();
        std::fs::write(clock.join("_master").join("ktx-demo_mechanism.glb"), b"jpeg").unwrap();
        let mut mm = proj.manifest.clone();
        mm.clockwork.glb_path = Some(runtime.clone());
        mm.clockwork.mechanism_glb_path = Some(clock.join("ktx-demo_mechanism.glb").to_string_lossy().to_string());
        let mv = serde_json::to_value(build_sync_payload_for_project(&mm, true)).unwrap();
        let mloc = &mv["locations"][0];
        let mech_master = clock.join("_master").join("ktx-demo_mechanism.glb").to_string_lossy().to_string();
        assert_eq!(mloc["local_clockwork_pack_path"], json!(mech_master));
        assert_eq!(mloc["local_desktop_pack_path"], json!(master));

        let _ = std::fs::remove_dir_all(&tmp_root);
    }

    #[test]
    fn qa_audit_catches_spoiler_seal_and_subtext_violations_and_enforces_draft_first() {
        let conn = Connection::open_in_memory().unwrap();
        crate::db::init_schema(&conn).unwrap();
        let tmp_root = std::env::temp_dir().join(format!(
            "akunarch_qa_test_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(3)
        ));
        let proj = create_project_in_root(
            &conn,
            &tmp_root,
            CreateProjectInput {
                slug: "dun-scaith-test".into(),
                title: "Pháo Đài Dún Scáith".into(),
                title_en: "Dun Scaith Fortress".into(),
                kind: "clockwork".into(),
                planet: "earth".into(),
                region_slug: "alba".into(),
                era: "1000 TCN".into(),
                era_year: Some(-1000),
                lat: Some(57.2),
                lng: Some(-6.2),
                biome: "coastal-cliff".into(),
                chunk_x: 0,
                chunk_z: 0,
                cowriter_entity_id: None,
                cowriter_key: String::new(),
                unlock_chapter: Some(8),
                description_vi: "Lấy cảm hứng từ Nietzsche và bát cháo nóng.".into(),
                description_en: String::new(),
                local_image_path: None,
                concept_paths: vec![
                    r"E:\Tools-3D\concepts\concept_dun_scaith_black_crystal_seal_v5.jpg".into(),
                ],
                bgm_audio_path: None,
                glb_path: None,
            },
        )
        .unwrap();

        let report = audit_project_for_sync(&proj.manifest, true);
        assert!(!report.passed, "spoiler + subtext violation must block sync");
        assert!(report
            .findings
            .iter()
            .any(|f| f.rule_code == "ZERO_SPOILER_DIORAMA" && f.severity == "blocker"));
        assert!(report
            .findings
            .iter()
            .any(|f| f.rule_code == "RULE_34_SUBTEXT_ONLY" && f.severity == "blocker"));
        assert!(report
            .findings
            .iter()
            .any(|f| f.rule_code == "RULE_36_SOUTHERN_LEXICON" && f.severity == "warning"));

        assert!(contains_phrase_boundary("trời mưa cầm cái ô.", "cái ô"));
        assert!(!contains_phrase_boundary("cái ông lão bên đồi", "cái ô"));

        // Verify Rule #34 also catches English description_en violations ("Kant" / "Rawls")
        let mut en_manifest = proj.manifest.clone();
        en_manifest.description_vi = "Pháo đài cổ bên bờ đá đen.".into();
        en_manifest.concept_paths.clear();
        en_manifest.description_en = "Inspired by Kant and Rawlsian ethics.".into();
        let en_report = audit_project_for_sync(&en_manifest, true);
        assert!(!en_report.passed, "Rule #34 in description_en must block sync");

        let _ = std::fs::remove_dir_all(&tmp_root);
    }

    #[test]
    fn token_sanitization_and_loopback_host_parsing_are_utf8_and_spoof_safe() {
        let conn = Connection::open_in_memory().unwrap();
        crate::db::init_schema(&conn).unwrap();

        // Even if non-ASCII UTF-8 bytes exist in studio_settings, get_selorson_config must never panic on char boundary
        set_setting(
            &conn,
            "selorson_token",
            "Đền_Thờ_Ngũ_Giác_Chuỗi_Unicode_Dài_Hơn_16_Ký_Tự",
        )
        .unwrap();
        let cfg_unicode = get_selorson_config(&conn);
        assert!(cfg_unicode.has_token);
        assert!(cfg_unicode.token_preview.contains('…'));

        // Saving non-ASCII token via save_selorson_config returns clean Err instead of storing bad header bytes
        let err = save_selorson_config(&conn, "http://127.0.0.1:8001", Some("Đền Thờ Token"))
            .expect_err("must reject non-ASCII token");
        assert!(err.contains("Bearer Token không hợp lệ"));

        // Saving "Bearer eyJhbGci..." strips scheme cleanly
        let cfg_bearer = save_selorson_config(
            &conn,
            "http://127.0.0.1:8001/",
            Some("  Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.test.sig  "),
        )
        .unwrap();
        assert_eq!(cfg_bearer.base_url, "http://127.0.0.1:8001");
        assert_eq!(
            get_setting(&conn, "selorson_token").unwrap(),
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.test.sig"
        );

        // Clearing token with "" works
        let cfg_cleared = save_selorson_config(&conn, "http://127.0.0.1:8001", Some("   ")).unwrap();
        assert!(!cfg_cleared.has_token);

        // Loopback host parser blocks domain spoofing
        assert!(is_loopback_url("http://127.0.0.1:8001"));
        assert!(is_loopback_url("http://localhost:8001/api/v1"));
        assert!(is_loopback_url("http://[::1]:8001"));
        assert!(!is_loopback_url("http://localhost.evil.com:8001"));
        assert!(!is_loopback_url("http://127.0.0.1.nip.io:8001"));
        assert!(!is_loopback_url("http://localhost@evil.com:8001"));
    }

    #[test]
    fn local_selorson_beta_jwt_candidates_match_backend_v3_claims() {
        let env_path = Path::new(r"E:\Selorson\backend-v3\.env");
        if !env_path.is_file() {
            return;
        }
        let candidates = mint_local_selorson_beta_candidates();
        assert!(
            candidates.len() >= 12,
            "expected at least 12 JWT candidates (desktop-local + standalone across auth_versions 0..=5), got {}",
            candidates.len()
        );

        let appdata_env = std::env::var_os("APPDATA")
            .map(|p| std::path::PathBuf::from(p).join("com.selorson.app").join("backend.env"))
            .filter(|p| p.is_file());
        let primary_env = appdata_env.as_deref().unwrap_or(env_path);
        let secret = read_jwt_secret_from_env_file(primary_env).unwrap();
        let desktop_key =
            jsonwebtoken::DecodingKey::from_secret(format!("{secret}::desktop-local").as_bytes());
        let decoded = jsonwebtoken::decode::<LocalBetaClaims>(
            &candidates[0],
            &desktop_key,
            &jsonwebtoken::Validation::default(),
        )
        .expect("decode ::desktop-local admin JWT");
        assert_eq!(decoded.claims.sub, 1);
        assert_eq!(decoded.claims.role, "admin");
        assert_eq!(decoded.claims.token_type, "access");
    }

    async fn read_full_http_request(stream: &mut tokio::net::TcpStream) -> String {
        let mut buf = Vec::with_capacity(8192);
        let mut chunk = [0u8; 4096];
        let mut header_end = None;
        let mut content_length = 0usize;

        loop {
            let n = stream.read(&mut chunk).await.unwrap();
            if n == 0 {
                break;
            }
            buf.extend_from_slice(&chunk[..n]);
            if header_end.is_none() {
                if let Some(pos) = buf.windows(4).position(|w| w == b"\r\n\r\n") {
                    let h_end = pos + 4;
                    header_end = Some(h_end);
                    let headers_str = String::from_utf8_lossy(&buf[..h_end]);
                    for line in headers_str.lines() {
                        if let Some((k, v)) = line.split_once(':') {
                            if k.trim().eq_ignore_ascii_case("content-length") {
                                content_length = v.trim().parse::<usize>().unwrap_or(0);
                            }
                        }
                    }
                }
            }
            if let Some(h_end) = header_end {
                if buf.len() >= h_end + content_length {
                    break;
                }
            }
        }
        String::from_utf8_lossy(&buf).to_string()
    }

    #[tokio::test]
    async fn bidirectional_selorson_gateway_fetches_overview_and_pushes_draft_payload() {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let port = listener.local_addr().unwrap().port();
        let base_url = format!("http://127.0.0.1:{port}");

        // Spawn lightweight HTTP server verifying GET /admin/world/overview & POST /admin/sync/world-studio
        let server_handle = tokio::spawn(async move {
            for _ in 0..2 {
                let (mut stream, _) = listener.accept().await.unwrap();
                let req = read_full_http_request(&mut stream).await;

                assert!(
                    req.to_ascii_lowercase()
                        .contains("authorization: bearer test-admin-jwt"),
                    "missing Bearer header in request: {req}"
                );

                let resp_body = if req.starts_with("GET /api/v1/admin/world/overview") {
                    json!({
                        "success": true,
                        "data": {
                            "summary": {
                                "total_places": 13,
                                "published_places": 13,
                                "pending_places": 0,
                                "total_chunks": 0,
                                "published_chunks": 0,
                                "pending_chunks": 0,
                                "with_intro_video": 2,
                                "with_desktop_pack": 13,
                                "with_vn_episode": 0,
                                "total_videos": 4
                            },
                            "storage_mode": "local",
                            "items": []
                        }
                    })
                } else if req.starts_with("POST /api/v1/admin/sync/world-studio") {
                    // Verify body contains source_app="Akunarch" & force_draft=true
                    let body_part = req.split("\r\n\r\n").nth(1).unwrap_or("{}");
                    let parsed: Value = serde_json::from_str(body_part).unwrap();
                    assert_eq!(parsed["source_app"], "Akunarch");
                    assert_eq!(parsed["force_draft"], true);
                    assert_eq!(parsed["locations"][0]["slug"], "eldarin-hollow");

                    json!({
                        "success": true,
                        "message": "Đã nhận tài nguyên từ World Studio vào hàng chờ kiểm duyệt (Nháp)!",
                        "data": {
                            "source_app": "Akunarch",
                            "created_locations": 1,
                            "updated_locations": 0,
                            "created_chunks": 0,
                            "updated_chunks": 0,
                            "synced_videos": 0,
                            "synced_translations": 1
                        }
                    })
                } else {
                    json!({ "success": false, "message": "Unexpected route" })
                };

                let body_str = serde_json::to_string(&resp_body).unwrap();
                let http_resp = format!(
                    "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                    body_str.len(),
                    body_str
                );
                stream.write_all(http_resp.as_bytes()).await.unwrap();
            }
        });

        let tmp_dir = std::env::temp_dir().join(format!(
            "akunarch_sync_test_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(4)
        ));
        std::fs::create_dir_all(&tmp_dir).unwrap();
        let db_path = tmp_dir.join("akunarch.db");
        let proj_root = tmp_dir.join("projects");

        {
            let conn = open_akunarch_db_at(&db_path).unwrap();
            save_selorson_config(&conn, &base_url, Some("test-admin-jwt")).unwrap();
            create_project_in_root(
                &conn,
                &proj_root,
                CreateProjectInput {
                    slug: "eldarin-hollow".into(),
                    title: "Thung Lũng Thánh Địa Eldarin".into(),
                    title_en: "Sacred Hollow of Eldarin".into(),
                    kind: "clockwork".into(),
                    planet: "akunalia".into(),
                    region_slug: "eldarin-highlands".into(),
                    era: "Kỷ Nguyên Khởi Nguyên".into(),
                    era_year: None,
                    lat: Some(14.5),
                    lng: Some(42.8),
                    biome: "crystal-forest".into(),
                    chunk_x: 0,
                    chunk_z: 0,
                    cowriter_entity_id: None,
                    cowriter_key: "loc:eldarin-hollow".into(),
                    unlock_chapter: Some(1),
                    description_vi: "Thung lũng cổ thụ mạch thần năng đón nắng sớm.".into(),
                    description_en: "Valley of the ancient Lifestream tree.".into(),
                    local_image_path: None,
                    concept_paths: vec![],
                    bgm_audio_path: None,
                    glb_path: None,
                },
            )
            .unwrap();
        }

        let overview = fetch_selorson_world_overview(&db_path, None)
            .await
            .expect("fetch overview");
        assert_eq!(overview["data"]["summary"]["total_places"], 13);

        let sync_res = push_project_to_selorson(&db_path, "eldarin-hollow", Some(true), Some(&base_url))
            .await
            .expect("push draft project");
        assert_eq!(sync_res["data"]["created_locations"], 1);

        server_handle.await.unwrap();

        let conn = open_akunarch_db_at(&db_path).unwrap();
        let logs = list_sync_logs(&conn, 10).unwrap();
        assert_eq!(logs.len(), 1);
        let updated_proj = get_project_by_slug(&conn, "eldarin-hollow").unwrap().unwrap();
        assert_eq!(updated_proj.status, "synced_draft");
        assert!(updated_proj.last_synced_at.is_some());

        let _ = std::fs::remove_dir_all(&tmp_dir);
    }

    #[tokio::test]
    #[ignore = "Requires live Selorson Admin / backend-v3 listening on 127.0.0.1:8001"]
    async fn live_selorson_admin_roundtrip() {
        let tmp_dir = std::env::temp_dir().join(format!(
            "akunarch_live_selorson_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(9)
        ));
        std::fs::create_dir_all(&tmp_dir).unwrap();
        let db_path = tmp_dir.join("akunarch.db");
        let proj_root = tmp_dir.join("projects");

        {
            let conn = open_akunarch_db_at(&db_path).unwrap();
            // Intentionally save NO token so 1-click ::desktop-local JWT minting is exercised live!
            save_selorson_config(&conn, "http://127.0.0.1:8001", None).unwrap();
            create_project_in_root(
                &conn,
                &proj_root,
                CreateProjectInput {
                    slug: "akunarch-live-probe-temp".into(),
                    title: "Tháp Thử Nghiệm Đồng Bộ Akunarch".into(),
                    title_en: "Akunarch Live Sync Probe Spire".into(),
                    kind: "clockwork".into(),
                    planet: "akunalia".into(),
                    region_slug: "zyberon".into(),
                    era: "Kỷ Nguyên Thứ Nhất".into(),
                    era_year: None,
                    lat: Some(12.34),
                    lng: Some(56.78),
                    biome: "crystal".into(),
                    chunk_x: 0,
                    chunk_z: 0,
                    cowriter_entity_id: None,
                    cowriter_key: "akunarch:live-probe-temp".into(),
                    unlock_chapter: Some(1),
                    description_vi: "Mẫu kiểm thử đồng bộ 2 chiều thực tế ở trạng thái Nháp.".into(),
                    description_en: "Live bidirectional draft-first sync probe.".into(),
                    local_image_path: None,
                    concept_paths: vec![],
                    bgm_audio_path: None,
                    glb_path: None,
                },
            )
            .unwrap();
        }

        let overview_before =
            fetch_selorson_world_overview(&db_path, Some("http://127.0.0.1:8001"))
                .await
                .expect("live GET /api/v1/admin/world/overview via auto-minted ::desktop-local JWT");
        assert_eq!(overview_before["success"], true);

        let push_res = push_project_to_selorson(
            &db_path,
            "akunarch-live-probe-temp",
            Some(true),
            Some("http://127.0.0.1:8001"),
        )
        .await
        .expect("live POST /api/v1/admin/sync/world-studio");
        assert_eq!(push_res["success"], true);
        assert_eq!(push_res["data"]["source_app"], "Akunarch");
        assert_eq!(push_res["data"]["created_locations"], 1);
        assert_eq!(push_res["data"]["synced_translations"], 1);

        let overview_after = fetch_selorson_world_overview(&db_path, Some("http://127.0.0.1:8001"))
            .await
            .expect("live GET /api/v1/admin/world/overview after push");
        let items = overview_after["data"]["items"].as_array().unwrap();
        let found = items
            .iter()
            .find(|it| it["slug"] == "akunarch-live-probe-temp")
            .expect("pushed draft item must appear in live Selorson overview");
        assert_eq!(
            found["is_active"], false,
            "Rule #5 Draft-First: live Selorson row must have is_active = false"
        );

        let _ = std::fs::remove_dir_all(&tmp_dir);
    }

    fn build_glb_with_bin(doc: &Value, bin: &[u8]) -> Vec<u8> {
        let mut json_bytes = serde_json::to_vec(doc).unwrap();
        while json_bytes.len() % 4 != 0 {
            json_bytes.push(b' ');
        }
        let mut bin_bytes = bin.to_vec();
        while bin_bytes.len() % 4 != 0 {
            bin_bytes.push(0);
        }
        let has_bin = !bin.is_empty();
        let total_len = 20 + json_bytes.len() + if has_bin { 8 + bin_bytes.len() } else { 0 };
        let mut out = Vec::with_capacity(total_len);
        out.extend_from_slice(&0x4654_6C67u32.to_le_bytes());
        out.extend_from_slice(&2u32.to_le_bytes());
        out.extend_from_slice(&(total_len as u32).to_le_bytes());
        out.extend_from_slice(&(json_bytes.len() as u32).to_le_bytes());
        out.extend_from_slice(&0x4E4F_534Au32.to_le_bytes());
        out.extend_from_slice(&json_bytes);
        if has_bin {
            out.extend_from_slice(&(bin_bytes.len() as u32).to_le_bytes());
            out.extend_from_slice(&0x004E_4942u32.to_le_bytes());
            out.extend_from_slice(&bin_bytes);
        }
        out
    }

    #[test]
    fn bug02_and_bug18_glb_bc7_gate_extra_paths_and_vn_default_episode_audit() {
        let tmp_dir = std::env::temp_dir().join(format!(
            "akunarch_bug02_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(102)
        ));
        std::fs::create_dir_all(tmp_dir.join("stage_vn")).unwrap();

        // 1. Valid portable JPEG/non-KTX2 GLB passes
        let ok_glb = tmp_dir.join("portable.glb");
        std::fs::write(&ok_glb, build_glb_with_bin(&json!({ "asset": { "version": "2.0" } }), &[])).unwrap();
        assert!(validate_glb_for_selorson(&ok_glb, "clockwork.glb_path").is_empty());

        // 2. Truncated / corrupt GLB is blocked
        let bad_glb = tmp_dir.join("truncated.glb");
        std::fs::write(&bad_glb, b"glTF\x02\x00\x00\x00\xff\x00\x00\x00").unwrap();
        let bad_findings = validate_glb_for_selorson(&bad_glb, "clockwork.glb_path");
        assert!(bad_findings.iter().any(|f| f.rule_code == "INVALID_GLB_BINARY"));

        // 3. Desktop-only BC7 KTX2 (vkFormat = 146) inside GLB BIN chunk is blocked!
        let mut ktx2_bc7 = Vec::from([0xAB, 0x4B, 0x54, 0x58, 0x20, 0x32, 0x30, 0xBB, 0x0D, 0x0A, 0x1A, 0x0A]);
        ktx2_bc7.extend_from_slice(&146u32.to_le_bytes()); // VK_FORMAT_BC7_SRGB_BLOCK
        ktx2_bc7.extend_from_slice(&[0u8; 32]);
        let bc7_doc = json!({
            "asset": { "version": "2.0" },
            "extensionsUsed": ["KHR_texture_basisu"],
            "bufferViews": [{ "buffer": 0, "byteOffset": 0, "byteLength": ktx2_bc7.len() }],
            "images": [{ "bufferView": 0, "mimeType": "image/ktx2" }]
        });
        let bc7_glb = tmp_dir.join("desktop_bc7.glb");
        std::fs::write(&bc7_glb, build_glb_with_bin(&bc7_doc, &ktx2_bc7)).unwrap();
        let bc7_findings = validate_glb_for_selorson(&bc7_glb, "clockwork.glb_path");
        assert!(
            bc7_findings.iter().any(|f| f.rule_code == "DESKTOP_ONLY_BC7_GLB"),
            "BC7 KTX2 must be blocked before pushing to Selorson Web/Mobile: {bc7_findings:?}"
        );

        // 4. UASTC supercompressed KTX2 (vkFormat = 0) passes!
        let mut ktx2_uastc = Vec::from([0xAB, 0x4B, 0x54, 0x58, 0x20, 0x32, 0x30, 0xBB, 0x0D, 0x0A, 0x1A, 0x0A]);
        ktx2_uastc.extend_from_slice(&0u32.to_le_bytes()); // VK_FORMAT_UNDEFINED (BasisLZ/UASTC)
        ktx2_uastc.extend_from_slice(&[0u8; 32]);
        let uastc_doc = json!({
            "asset": { "version": "2.0" },
            "extensionsUsed": ["KHR_texture_basisu"],
            "bufferViews": [{ "buffer": 0, "byteOffset": 0, "byteLength": ktx2_uastc.len() }],
            "images": [{ "bufferView": 0, "mimeType": "image/ktx2" }]
        });
        let uastc_glb = tmp_dir.join("portable_uastc.glb");
        std::fs::write(&uastc_glb, build_glb_with_bin(&uastc_doc, &ktx2_uastc)).unwrap();
        assert!(validate_glb_for_selorson(&uastc_glb, "clockwork.glb_path").is_empty());

        // 5. BUG-18: vn_episode with episode_json_path == None still lints <folder>/stage_vn/episode.json
        //    and checks mechanism_glb_path + placements + audio_zones!
        let ep_json = json!({
            "slug": "vn-demo",
            "title_vi": "Tập thử nghiệm",
            "title_en": "Demo Episode",
            "entry_node_id": "n1",
            "cast": [],
            "nodes": [{
                "id": "n1",
                "speaker_id": "",
                "text_vi": "Dạ vâng ạ, trời chiều xuống nhanh.",
                "text_en": "Yes, evening falls quickly.",
                "choices": []
            }]
        });
        std::fs::write(
            tmp_dir.join("stage_vn").join("episode.json"),
            serde_json::to_vec_pretty(&ep_json).unwrap(),
        )
        .unwrap();

        let mut manifest: crate::projects::ProjectManifest = serde_json::from_value(json!({
            "slug": "vn-demo",
            "title": "Tập Thử Nghiệm",
            "kind": "vn_episode",
            "planet": "akunalia"
        }))
        .unwrap();
        manifest.clockwork.glb_path = Some(ok_glb.to_string_lossy().to_string());
        manifest.clockwork.mechanism_glb_path = Some(tmp_dir.join("missing_mech.glb").to_string_lossy().to_string());
        manifest.chunks.placements.push(crate::projects::ChunkPlacementItem {
            id: "p1".into(),
            label: "Cổng Đá".into(),
            slug_ref: "cong-da".into(),
            glb_path: tmp_dir.join("missing_prop.glb").to_string_lossy().to_string(),
            x: 0.0,
            y: 0.0,
            z: 0.0,
            rot_y_deg: 0.0,
            scale: 1.0,
        });
        manifest.chunks.audio_zones.push(crate::projects::AmbientAudioZone {
            id: "a1".into(),
            label: "Suối".into(),
            audio_path: tmp_dir.join("missing_zone.ogg").to_string_lossy().to_string(),
            x: 0.0,
            z: 0.0,
            radius: 24.0,
            volume: 0.8,
        });

        let report = audit_project_for_sync_in_folder(&manifest, Some(&tmp_dir), true);
        assert!(!report.passed);
        assert!(report.findings.iter().any(|f| f.rule_code == "RULE_36_NO_PARTICLE_A"));
        assert!(report.findings.iter().any(|f| f.rule_code == "VN_EPISODE_ZIP_PENDING"));
        assert_eq!(
            report
                .findings
                .iter()
                .filter(|f| f.rule_code == "MISSING_LOCAL_FILE")
                .count(),
            3,
            "must flag missing mechanism_glb_path, placement glb_path, and audio_zone audio_path"
        );

        let _ = std::fs::remove_dir_all(&tmp_dir);
    }

    #[test]
    fn rem78_includes_local_bgm_audio_path_in_location_sync_payload() {
        let mut manifest: crate::projects::ProjectManifest = serde_json::from_value(json!({
            "slug": "eryndor-clocktower-concept",
            "title": "Tháp Eryndor",
            "kind": "clockwork",
            "planet": "akunalia"
        }))
        .unwrap();
        let payload_without = build_sync_payload_for_project(&manifest, true);
        let serialized_without = serde_json::to_value(&payload_without).unwrap();
        assert!(serialized_without["locations"][0].get("local_bgm_audio_path").is_none());

        manifest.bgm_audio_path = Some(r"E:\Akunarch\projects\eryndor-clocktower-concept\audio\theme.wav".into());
        let payload_with = build_sync_payload_for_project(&manifest, true);
        assert_eq!(
            payload_with.locations[0].local_bgm_audio_path.as_deref(),
            Some(r"E:\Akunarch\projects\eryndor-clocktower-concept\audio\theme.wav")
        );
    }

    #[test]
    fn vertical_audit_draft_first_blocker_zero_counter_verdict_and_live_manifests() {
        let mut manifest: crate::projects::ProjectManifest = serde_json::from_value(json!({
            "slug": "eryndor-clocktower-concept",
            "title": "Tháp Eryndor",
            "kind": "clockwork",
            "planet": "akunalia"
        }))
        .unwrap();
        manifest.clockwork.preview_render_path = Some("E:/tmp/preview_1080p.png".into());

        // 1. force_draft = false MUST fail audit as a hard blocker (Law #6)
        let non_draft = audit_project_for_sync(&manifest, false);
        assert!(!non_draft.passed, "force_draft=false must fail audit");
        assert!(
            non_draft
                .findings
                .iter()
                .any(|f| f.severity == "blocker" && f.rule_code == "RULE_5_DRAFT_FIRST")
        );

        // 2. Location payload preserves Selorson kind (None) and falls back local_image_path to preview_render_path
        let payload = build_sync_payload_for_project(&manifest, true);
        assert!(payload.locations[0].kind.is_none(), "must not overwrite Selorson location kind");
        assert_eq!(
            payload.locations[0].local_image_path.as_deref(),
            Some("E:/tmp/preview_1080p.png")
        );

        // 3. judge_sync_response rejects HTTP 200 when all ingested counters are 0
        let zero_body = json!({
            "success": true,
            "data": {
                "created_locations": 0,
                "updated_locations": 0,
                "created_chunks": 0,
                "updated_chunks": 0,
                "synced_videos": 0
            }
        });
        assert!(
            matches!(
                judge_sync_response(true, "200 OK", &zero_body),
                SyncVerdict::Failed(_)
            ),
            "0-item sync response must be rejected"
        );

        // 4. Read-only audit of all git-tracked live manifests in E:\Akunarch\projects
        let live_root = Path::new(r"E:\Akunarch\projects");
        if live_root.is_dir() {
            for entry in std::fs::read_dir(live_root).unwrap().flatten() {
                let dir = entry.path();
                let manifest_file = dir.join("project.akun.json");
                if !manifest_file.is_file() {
                    continue;
                }
                let live_manifest = crate::projects::read_manifest_strict(&dir)
                    .unwrap_or_else(|e| panic!("Live manifest broken at {}: {e}", manifest_file.display()));
                let rep = audit_project_for_sync_in_folder(&live_manifest, Some(&dir), true);
                let blockers: Vec<_> = rep.findings.iter().filter(|f| f.severity == "blocker").collect();
                assert!(
                    blockers.is_empty(),
                    "Live project '{}' failed sync audit with blockers: {blockers:?}",
                    live_manifest.slug
                );
            }
        }
    }

    #[test]
    fn vn_push_body_lists_streamed_local_paths() {
        let pack = crate::vn_pack::VnPackV2Result {
            zip_path: "E:/Akunarch/projects/akunalia/dist/vn_episode_ch06.zip".into(),
            size_bytes: 151_000,
            streamed: vec![crate::vn_pack::VnStreamed {
                scene_id: "sc_clip1".into(),
                sha256: "ab".repeat(32),
                byte_size: 42,
                kind: crate::scene_library::SceneKind::Clip,
                file_path: "E:/Akunarch/library/clip/a.mp4".into(),
            }],
            warnings: vec![],
        };
        let body = build_vn_push_body(&pack);
        assert_eq!(body["source_app"], "akunarch-vn");
        assert_eq!(body["local_package_path"], pack.zip_path);
        assert_eq!(body["streamed_files"]["sc_clip1"], pack.streamed[0].file_path);
        assert!(body.get("is_active").is_none() && body.get("force_draft").is_none(), "Selorson tự đặt Nháp");
    }

    #[test]
    fn vn_push_reply_must_be_draft() {
        let draft = json!({ "success": true, "data": { "slug": "ch06", "is_active": false, "status": "draft" } });
        assert_eq!(judge_vn_push_response(true, "200 OK", &draft).unwrap(), draft);
        let live = json!({ "success": true, "data": { "slug": "ch06", "is_active": true } });
        assert!(judge_vn_push_response(true, "200 OK", &live).unwrap_err().contains("Nháp"));
        let refused = json!({ "success": false, "message": "Mục 'sc_clip1': tệp không khớp manifest" });
        assert!(judge_vn_push_response(false, "400 Bad Request", &refused).unwrap_err().contains("sc_clip1"));
        let html = json!({ "success": false, "http_status": 404 });
        assert!(judge_vn_push_response(false, "404 Not Found", &html).unwrap_err().contains("404"));
    }
}
