//! Xưởng Thế Giới Mở: đọc gói ô `world/chunks/akunalia_world.json` (sinh bởi
//! `bin/scripts/world/export_chunks.py`) cho khung xem toàn đại lục, và nạp từng ô thành
//! dự án `open_world` (đúng khuôn `OpenWorldChunkWorkbench`) để điêu khắc / đặt thêm vật thể.
//!
//! Chỉ đọc đúng 1 tệp cố định trong thư mục cài Akunarch — kênh `akunmedia://` cố ý không
//! phục vụ `.json`, nên giao diện lấy gói qua lệnh này thay vì mở đường đọc tệp tuỳ ý.

use crate::db::akunarch_install_root;
use crate::projects::{
    create_project_in_root, get_project_by_slug, patch_project_manifest_in_root, sanitize_project_slug,
    CreateProjectInput,
};
use rusqlite::Connection;
use serde::Serialize;
use serde_json::{json, Value};
use std::path::{Path, PathBuf};

pub const WORLD_ATLAS_SCHEMA: &str = "akunarch.world_chunks.v1";
const MAX_ATLAS_BYTES: u64 = 64 * 1024 * 1024;
/// Placement / điểm xuất phát do gói thế giới sinh ra; còn lại là của anh đặt tay → giữ khi nạp lại.
const WORLD_PLACEMENT_PREFIX: &str = "world_";
const WORLD_SPAWN_PREFIX: &str = "spawn_";

pub fn default_world_atlas_path() -> PathBuf {
    akunarch_install_root().join("world").join("chunks").join("akunalia_world.json")
}

fn chunk_i32(c: &Value, key: &str) -> Result<i32, String> {
    c.get(key)
        .and_then(Value::as_i64)
        .and_then(|v| i32::try_from(v).ok())
        .ok_or_else(|| format!("Ô thiếu `{key}` hợp lệ."))
}

/// Đọc + kiểm khuôn gói thế giới. Lỗi nói rõ cách sửa (chạy lại script xuất ô).
pub fn load_world_atlas(path: &Path) -> Result<Value, String> {
    let meta = std::fs::metadata(path).map_err(|_| {
        format!(
            "Chưa có gói thế giới tại {} — chạy `python bin/scripts/world/export_chunks.py` trước.",
            path.display()
        )
    })?;
    if meta.len() > MAX_ATLAS_BYTES {
        return Err(format!("Gói thế giới quá lớn ({} MB).", meta.len() / 1_000_000));
    }
    let raw = std::fs::read(path).map_err(|e| format!("Không đọc được gói thế giới: {e}"))?;
    let v: Value = serde_json::from_slice(&raw).map_err(|e| format!("Gói thế giới hỏng JSON: {e}"))?;
    if v.get("schema").and_then(Value::as_str) != Some(WORLD_ATLAS_SCHEMA) {
        return Err(format!("Gói thế giới sai khuôn (cần `{WORLD_ATLAS_SCHEMA}`) — xuất lại bằng export_chunks.py."));
    }
    let chunks = v
        .get("chunks")
        .and_then(Value::as_array)
        .ok_or_else(|| "Gói thế giới thiếu danh sách `chunks`.".to_string())?;
    for c in chunks {
        let slug = c.get("slug").and_then(Value::as_str).unwrap_or("?");
        chunk_i32(c, "chunk_x").map_err(|e| format!("{slug}: {e}"))?;
        chunk_i32(c, "chunk_z").map_err(|e| format!("{slug}: {e}"))?;
        let res = c.get("grid_resolution").and_then(Value::as_u64).unwrap_or(0) as usize;
        let n = c.get("heightmap_values").and_then(Value::as_array).map(Vec::len).unwrap_or(0);
        if !(2..=513).contains(&res) || n != res * res {
            return Err(format!("{slug}: lưới cao độ {n} điểm không khớp {res}×{res}."));
        }
    }
    Ok(v)
}

#[derive(Debug, Default, Serialize)]
pub struct WorldImportReport {
    pub chunks_total: usize,
    pub created: Vec<String>,
    pub updated: Vec<String>,
    pub skipped: Vec<String>,
}

fn keep_user_items(existing: &[Value], world: &Value, prefix: &str) -> Value {
    let mut out: Vec<Value> = existing
        .iter()
        .filter(|it| !it.get("id").and_then(Value::as_str).unwrap_or("").starts_with(prefix))
        .cloned()
        .collect();
    out.extend(world.as_array().cloned().unwrap_or_default());
    Value::Array(out)
}

/// `ChunkPlacementItem` nhận `label` là bí danh của `title`, `slug_ref` của `slug`: gửi cả hai tên
/// thì serde báo "duplicate field" và cả ô bị từ chối (gặp khi chạy thử thật 2026-12-10) → giữ tên chính.
fn dedupe_alias_keys(placements: Value) -> Value {
    let Value::Array(items) = placements else { return json!([]) };
    Value::Array(
        items
            .into_iter()
            .map(|mut it| {
                if let Some(obj) = it.as_object_mut() {
                    for (main, alias) in [("title", "label"), ("slug", "slug_ref"), ("glb_path", "model_path")] {
                        if obj.contains_key(main) {
                            obj.remove(alias);
                        }
                    }
                }
                it
            })
            .collect(),
    )
}

/// Nạp mọi ô của gói thành dự án `open_world`. Ô đã có (cùng slug) thì cập nhật cao độ + vật thể
/// của gói, GIỮ vật thể/điểm xuất phát anh tự đặt. Trùng slug với dự án loại khác thì bỏ qua.
pub fn import_world_atlas_in_root(
    conn: &Connection,
    projects_root: &Path,
    atlas: &Value,
) -> Result<WorldImportReport, String> {
    let planet = atlas.get("planet").and_then(Value::as_str).unwrap_or("akunalia");
    let chunks = atlas.get("chunks").and_then(Value::as_array).cloned().unwrap_or_default();
    let mut rep = WorldImportReport { chunks_total: chunks.len(), ..Default::default() };
    for c in &chunks {
        let raw_slug = c.get("slug").and_then(Value::as_str).unwrap_or_default();
        let slug = match sanitize_project_slug(raw_slug) {
            Ok(s) => s,
            Err(e) => {
                rep.skipped.push(format!("{raw_slug}: {e}"));
                continue;
            }
        };
        let (cx, cz) = (chunk_i32(c, "chunk_x")?, chunk_i32(c, "chunk_z")?);
        let world_placements = dedupe_alias_keys(c.get("placements").cloned().unwrap_or_else(|| json!([])));
        let world_spawns = c.get("spawn_points").cloned().unwrap_or_else(|| json!([]));

        let existing = get_project_by_slug(conn, &slug)?;
        let (placements, spawns, is_new) = match &existing {
            Some(p) if p.manifest.kind != "open_world" => {
                rep.skipped.push(format!("{slug}: trùng slug với dự án loại '{}'", p.manifest.kind));
                continue;
            }
            Some(p) => {
                let cur_pl: Vec<Value> = p
                    .manifest
                    .chunks
                    .placements
                    .iter()
                    .filter_map(|it| serde_json::to_value(it).ok())
                    .collect();
                (
                    keep_user_items(&cur_pl, &world_placements, WORLD_PLACEMENT_PREFIX),
                    keep_user_items(&p.manifest.chunks.spawn_points, &world_spawns, WORLD_SPAWN_PREFIX),
                    false,
                )
            }
            None => {
                let input: CreateProjectInput = serde_json::from_value(json!({
                    "slug": slug,
                    "title": c.get("title").and_then(Value::as_str).unwrap_or(&slug),
                    "kind": "open_world",
                    "planet": planet,
                    "region_slug": "akunalia-dai-luc",
                    "biome": c.get("biome").and_then(Value::as_str).unwrap_or("akunalia_world"),
                    "chunk_x": cx,
                    "chunk_z": cz,
                    "description_vi": "Ô đại lục Akunalia nạp từ Xưởng Thế Giới Mở (export_chunks.py).",
                }))
                .map_err(|e| format!("{slug}: {e}"))?;
                if let Err(e) = create_project_in_root(conn, projects_root, input) {
                    rep.skipped.push(format!("{slug}: {e}"));
                    continue;
                }
                (world_placements, world_spawns, true)
            }
        };
        let patch = json!({
            "chunk_x": cx,
            "chunk_z": cz,
            "chunks": {
                "water_level": c.get("water_level").cloned().unwrap_or(json!(0.0)),
                "grid_resolution": c.get("grid_resolution").cloned().unwrap_or(json!(65)),
                "heightmap_values": c.get("heightmap_values").cloned().unwrap_or(json!([])),
                "placements": placements,
                "spawn_points": spawns,
            }
        });
        match patch_project_manifest_in_root(conn, projects_root, &slug, patch) {
            Ok(_) if is_new => rep.created.push(slug),
            Ok(_) => rep.updated.push(slug),
            Err(e) => rep.skipped.push(format!("{slug}: {e}")),
        }
    }
    Ok(rep)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::db::init_schema;

    fn atlas(n: usize) -> Value {
        let chunks: Vec<Value> = (0..n)
            .map(|i| {
                json!({
                    "slug": format!("akunalia-xp{i}-zp0"),
                    "title": format!("Akunalia · ô [{i}, 0]"),
                    "chunk_x": i, "chunk_z": 0, "biome": "akunalia_world",
                    "water_level": 0.0, "grid_resolution": 3,
                    "heightmap_values": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0],
                    "placements": [{"id": "world_a3", "title": "Nhà", "label": "Nhà", "slug": "behadona-nilanda", "slug_ref": "behadona-nilanda",
                                    "glb_path": "E:/x/behadona-nilanda.glb", "x": 1.0, "y": 0.02, "z": 2.0,
                                    "rot_y_deg": 0.0, "scale": 1.0}],
                    "spawn_points": [{"id": "spawn_a3", "label": "Trước nhà", "x": 0.0, "y": 1.7, "z": 30.0}]
                })
            })
            .collect();
        json!({"schema": WORLD_ATLAS_SCHEMA, "planet": "akunalia", "chunks": chunks, "tours": []})
    }

    fn temp_root(tag: &str) -> PathBuf {
        std::env::temp_dir().join(format!("akunarch_world_atlas_{tag}_{}", std::process::id()))
    }

    #[test]
    fn load_rejects_wrong_schema_and_bad_grid() {
        let dir = temp_root("load");
        std::fs::create_dir_all(&dir).unwrap();
        let p = dir.join("w.json");
        std::fs::write(&p, atlas(1).to_string()).unwrap();
        assert!(load_world_atlas(&p).is_ok());
        let mut bad = atlas(1);
        bad["schema"] = json!("khac");
        std::fs::write(&p, bad.to_string()).unwrap();
        assert!(load_world_atlas(&p).unwrap_err().contains("sai khuôn"));
        let mut bad = atlas(1);
        bad["chunks"][0]["heightmap_values"] = json!([1.0, 2.0]);
        std::fs::write(&p, bad.to_string()).unwrap();
        assert!(load_world_atlas(&p).unwrap_err().contains("không khớp"));
        assert!(load_world_atlas(&dir.join("thieu.json")).unwrap_err().contains("export_chunks.py"));
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn import_creates_then_updates_and_keeps_hand_placed_items() {
        let conn = Connection::open_in_memory().unwrap();
        init_schema(&conn).unwrap();
        let root = temp_root("import");
        let rep = import_world_atlas_in_root(&conn, &root, &atlas(3)).unwrap();
        assert_eq!((rep.created.len(), rep.updated.len(), rep.skipped.len()), (3, 0, 0), "{rep:?}");

        let p = get_project_by_slug(&conn, "akunalia-xp1-zp0").unwrap().unwrap();
        assert_eq!(p.manifest.kind, "open_world");
        assert_eq!((p.manifest.chunk_x, p.manifest.chunk_z), (1, 0));
        assert_eq!(p.manifest.chunks.grid_resolution, 3);
        assert_eq!(p.manifest.chunks.heightmap_values.len(), 9);
        assert_eq!(p.manifest.chunks.water_level, 0.0);
        assert_eq!(p.manifest.chunks.placements.len(), 1);

        // anh đặt tay 1 vật thể + 1 điểm xuất phát, rồi nạp lại gói mới (cao độ đổi)
        patch_project_manifest_in_root(
            &conn,
            &root,
            "akunalia-xp1-zp0",
            json!({"chunks": {
                "placements": [
                    {"id": "world_a3", "title": "Nhà", "glb_path": "E:/x/behadona-nilanda.glb", "x": 1.0, "y": 0.02, "z": 2.0, "rot_y_deg": 0.0, "scale": 1.0},
                    {"id": "tay_1", "title": "Tượng anh đặt", "glb_path": "E:/x/tuong.glb", "x": 5.0, "y": 0.0, "z": 5.0, "rot_y_deg": 0.0, "scale": 1.0}],
                "spawn_points": [{"id": "spawn_a3", "label": "Trước nhà", "x": 0.0, "y": 1.7, "z": 30.0},
                                 {"id": "tay_spawn", "label": "Chỗ anh thích", "x": 9.0, "y": 1.7, "z": 9.0}]}}),
        )
        .unwrap();
        let mut again = atlas(3);
        again["chunks"][1]["heightmap_values"] = json!([9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0]);
        let rep = import_world_atlas_in_root(&conn, &root, &again).unwrap();
        assert_eq!((rep.created.len(), rep.updated.len()), (0, 3), "{rep:?}");
        let p = get_project_by_slug(&conn, "akunalia-xp1-zp0").unwrap().unwrap();
        assert_eq!(p.manifest.chunks.heightmap_values[0], 9.0);
        let ids: Vec<&str> = p.manifest.chunks.placements.iter().map(|it| it.id.as_str()).collect();
        assert_eq!(ids, vec!["tay_1", "world_a3"], "giữ vật thể tay, không nhân đôi vật thể gói");
        let sp: Vec<&str> = p.manifest.chunks.spawn_points.iter().filter_map(|s| s["id"].as_str()).collect();
        assert_eq!(sp, vec!["tay_spawn", "spawn_a3"]);
        let _ = std::fs::remove_dir_all(&root);
    }

    #[test]
    fn import_skips_slug_owned_by_other_project_kind() {
        let conn = Connection::open_in_memory().unwrap();
        init_schema(&conn).unwrap();
        let root = temp_root("clash");
        let input: CreateProjectInput = serde_json::from_value(json!({
            "slug": "akunalia-xp0-zp0", "title": "Nhà trùng tên", "kind": "clockwork", "planet": "akunalia"
        }))
        .unwrap();
        create_project_in_root(&conn, &root, input).unwrap();
        let rep = import_world_atlas_in_root(&conn, &root, &atlas(2)).unwrap();
        assert_eq!(rep.created, vec!["akunalia-xp1-zp0".to_string()]);
        assert_eq!(rep.skipped.len(), 1);
        assert!(rep.skipped[0].contains("clockwork"));
        let _ = std::fs::remove_dir_all(&root);
    }
}
