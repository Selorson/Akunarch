pub mod ai_cli;
pub mod child_procs;
pub mod cloud_bridge;
pub mod cowriter_bridge;
pub mod db;
pub mod flycam;
pub mod gpu_queue;
pub mod media_protocol;
pub mod projects;
pub mod scene_library;
pub mod selorson_sync;
pub mod vn_lint;
pub mod vn_pack;
pub mod vn_v2;
pub mod voice_room;
pub mod vram_win32;
pub mod win_icon;
pub mod workbenches;
pub mod world_atlas;

use cowriter_bridge::{load_manga_episode_pages, load_vault_snapshot, MangaPageItem, VaultSnapshot};
use db::{
    akunarch_db_path, akunarch_projects_root, open_akunarch_db, scan_and_index_local_assets,
    AssetLibraryRow,
};
use cloud_bridge::{
    CloudAccountStatus, CloudBridge, CloudProgress, CloudPushPreview, CloudPushRequest, CloudStopResult,
    Ktx2Candidate,
};
use gpu_queue::{
    get_comfy_cloud_config, release_comfyui_vram, CloudReviewResult, ComfyCloudConfig,
    ComfyCloudProbeResult, ComfyCloudShutdownResult, EnqueueGpuJobInput, GpuJobQueue, GpuJobRow,
    HardwareStackReport, SaveComfyCloudConfigInput, VramReleaseResult,
};
use std::sync::Arc;
use projects::{
    create_project, export_project_akunbundle, get_project_by_slug, import_external_file,
    list_ai_meshes, list_projects, patch_project_manifest, rescan_projects_from_disk,
    resolve_project_subfolder_path, save_manga_plates, update_project_manifest, upload_asset_bytes,
    AiMeshEntry, CreateProjectInput, MangaPlateExportResult, ProjectManifest, ProjectRecord,
};
use selorson_sync::{
    audit_project_for_sync_in_folder, fetch_selorson_world_overview, get_selorson_config,
    list_sync_logs, login_to_selorson, push_project_to_selorson, save_selorson_config,
    QaAuditReport, SelorsonConnectionConfig, SyncLogRow,
};
use workbenches::{
    generate_chunk_terrain, load_or_init_vn_episode, pack_chunk_zip, pack_vn_episode_zip,
    save_vn_episode, sculpt_chunk_terrain, stitch_chunk_with_neighbors_in_root, ChunkPackResult,
    ChunkStitchReport, VnEpisodeDocument, VnPackResult, VnSaveResult,
};
use serde::Serialize;
use serde_json::Value;

pub struct AppState {
    pub gpu_queue: GpuJobQueue,
    pub cloud: Arc<CloudBridge>,
}

#[derive(Debug, Serialize)]
pub struct StudioBootstrapPayload {
    pub db_path: String,
    pub projects_root: String,
    pub projects: Vec<ProjectRecord>,
    pub asset_library: Vec<AssetLibraryRow>,
    pub hardware: HardwareStackReport,
    pub comfy_cloud_config: ComfyCloudConfig,
    pub selorson_config: SelorsonConnectionConfig,
    pub sync_logs: Vec<SyncLogRow>,
}

#[tauri::command]
async fn studio_bootstrap(state: tauri::State<'_, AppState>) -> Result<StudioBootstrapPayload, String> {
    let db_path_buf = akunarch_db_path();
    let projects_root_buf = akunarch_projects_root();
    let (projects, asset_library, comfy_cloud_config, selorson_config, sync_logs) = tokio::task::spawn_blocking(|| {
        let conn = open_akunarch_db()?;
        let projs = rescan_projects_from_disk(&conn)?;
        let assets = scan_and_index_local_assets(&conn)?;
        let cloud_cfg = get_comfy_cloud_config(&conn);
        let cfg = get_selorson_config(&conn);
        let logs = list_sync_logs(&conn, 25)?;
        Ok::<_, String>((projs, assets, cloud_cfg, cfg, logs))
    })
    .await
    .map_err(|e| format!("Lỗi tác vụ khởi tạo Studio: {e}"))??;
    let hardware = state.gpu_queue.hardware_report().await;
    Ok(StudioBootstrapPayload {
        db_path: db_path_buf.to_string_lossy().to_string(),
        projects_root: projects_root_buf.to_string_lossy().to_string(),
        projects,
        asset_library,
        hardware,
        comfy_cloud_config,
        selorson_config,
        sync_logs,
    })
}

#[tauri::command]
async fn vault_get_snapshot() -> Result<VaultSnapshot, String> {
    tokio::task::spawn_blocking(load_vault_snapshot)
        .await
        .map_err(|e| format!("Lỗi tác vụ đọc Kho Thánh Tích: {e}"))?
}

#[tauri::command]
async fn vault_get_manga_pages(episode_id: i64) -> Result<Vec<MangaPageItem>, String> {
    tokio::task::spawn_blocking(move || load_manga_episode_pages(episode_id))
        .await
        .map_err(|e| format!("Lỗi tác vụ đọc trang Manga: {e}"))?
}

#[tauri::command]
async fn vault_scan_local_assets() -> Result<Vec<AssetLibraryRow>, String> {
    tokio::task::spawn_blocking(|| {
        let conn = open_akunarch_db()?;
        scan_and_index_local_assets(&conn)
    })
    .await
    .map_err(|e| format!("Lỗi quét kho vật liệu PBR: {e}"))?
}

#[tauri::command]
async fn projects_list() -> Result<Vec<ProjectRecord>, String> {
    tokio::task::spawn_blocking(|| {
        let conn = open_akunarch_db()?;
        list_projects(&conn)
    })
    .await
    .map_err(|e| format!("Lỗi đọc danh sách dự án: {e}"))?
}

// ---------------- Flycam 3D (Đợt 4) ----------------
#[tauri::command]
async fn flycam_scene(scope: String, brief: Option<bool>) -> Result<serde_json::Value, String> {
    flycam::scene(&scope, brief.unwrap_or(true)).await
}

#[tauri::command]
async fn flycam_recipes() -> Result<serde_json::Value, String> {
    flycam::recipes().await
}

#[tauri::command]
async fn flycam_solve(scope: String, payload: serde_json::Value, save: Option<bool>, id: Option<String>) -> Result<serde_json::Value, String> {
    flycam::solve(&scope, &payload, save.unwrap_or(false), id.as_deref(), None).await
}

#[tauri::command]
async fn flycam_list(scope: String) -> Result<Vec<serde_json::Value>, String> {
    let dir = flycam::flycam_dir(&scope)?;
    tokio::task::spawn_blocking(move || flycam::list_in(&dir)).await.map_err(|e| e.to_string())
}

#[tauri::command]
async fn flycam_load(scope: String, id: String) -> Result<serde_json::Value, String> {
    let dir = flycam::flycam_dir(&scope)?;
    tokio::task::spawn_blocking(move || flycam::load_in(&dir, &id)).await.map_err(|e| e.to_string())?
}

#[tauri::command]
async fn flycam_delete(scope: String, id: String) -> Result<(), String> {
    let dir = flycam::flycam_dir(&scope)?;
    tokio::task::spawn_blocking(move || flycam::delete_in(&dir, &id)).await.map_err(|e| e.to_string())?
}

#[tauri::command]
async fn flycam_ai_status(ai: tauri::State<'_, ai_cli::AiCliManager>, force: Option<bool>) -> Result<serde_json::Value, String> {
    Ok(flycam::ai_status(&ai, force.unwrap_or(false)).await)
}

#[tauri::command]
async fn flycam_ai_plan(app: tauri::AppHandle, ai: tauri::State<'_, ai_cli::AiCliManager>, req: flycam::AiPlanRequest) -> Result<serde_json::Value, String> {
    use tauri::Emitter;
    let h = app.clone();
    flycam::ai_plan(&ai, &req, move |stage, msg| {
        let _ = h.emit("akunarch://flycam-progress", serde_json::json!({"stage": stage, "msg": msg}));
    })
    .await
}

#[tauri::command]
async fn flycam_ai_cancel(ai: tauri::State<'_, ai_cli::AiCliManager>) -> Result<usize, String> {
    Ok(ai.cancel_active().await)
}

#[tauri::command]
async fn flycam_filmforge_projects() -> Result<Vec<serde_json::Value>, String> {
    tokio::task::spawn_blocking(|| flycam::filmforge_projects_in(&flycam::filmforge_root())).await.map_err(|e| e.to_string())
}

#[tauri::command]
async fn flycam_export_begin(req: flycam::ExportBegin) -> Result<String, String> {
    let dir = flycam::export_dir_for(&req.scope, &req.id)?;
    flycam::export_begin_in(req, dir)
}

/// Thân nhị phân = lô khung RGBA thô; tiêu đề `x-flycam-session`, `x-flycam-kind` (beauty | depth).
#[tauri::command]
async fn flycam_export_push(request: tauri::ipc::Request<'_>) -> Result<u32, String> {
    let hdr = |k: &str| request.headers().get(k).and_then(|v| v.to_str().ok()).map(str::to_string).ok_or(format!("thiếu tiêu đề {k}"));
    let sid = hdr("x-flycam-session")?;
    let kind = hdr("x-flycam-kind")?;
    match request.body() {
        tauri::ipc::InvokeBody::Raw(bytes) => flycam::export_push(&sid, &kind, bytes).await,
        _ => Err("Lô khung phải gửi dạng nhị phân.".into()),
    }
}

#[tauri::command]
async fn flycam_export_finish(session: String, camera: serde_json::Value, filmforge_project: Option<String>) -> Result<serde_json::Value, String> {
    flycam::export_finish(&session, camera, filmforge_project.as_deref(), &flycam::filmforge_root()).await
}

#[tauri::command]
async fn flycam_export_cancel(session: String) -> Result<(), String> {
    flycam::export_cancel(&session);
    Ok(())
}

#[tauri::command]
async fn world_atlas_load() -> Result<serde_json::Value, String> {
    tokio::task::spawn_blocking(|| world_atlas::load_world_atlas(&world_atlas::default_world_atlas_path()))
        .await
        .map_err(|e| format!("Lỗi đọc gói thế giới: {e}"))?
}

#[tauri::command]
async fn world_atlas_import() -> Result<world_atlas::WorldImportReport, String> {
    tokio::task::spawn_blocking(|| {
        let atlas = world_atlas::load_world_atlas(&world_atlas::default_world_atlas_path())?;
        let conn = open_akunarch_db()?;
        world_atlas::import_world_atlas_in_root(&conn, &akunarch_projects_root(), &atlas)
    })
    .await
    .map_err(|e| format!("Lỗi nạp ô thế giới: {e}"))?
}

#[tauri::command]
async fn projects_rescan() -> Result<Vec<ProjectRecord>, String> {
    tokio::task::spawn_blocking(|| {
        let conn = open_akunarch_db()?;
        rescan_projects_from_disk(&conn)
    })
    .await
    .map_err(|e| format!("Lỗi quét lại thư mục dự án: {e}"))?
}

#[tauri::command]
async fn projects_create(input: CreateProjectInput) -> Result<ProjectRecord, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        create_project(&conn, input)
    })
    .await
    .map_err(|e| format!("Lỗi tạo dự án: {e}"))?
}

#[tauri::command]
async fn projects_get(slug: String) -> Result<ProjectRecord, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        get_project_by_slug(&conn, &slug)?
            .ok_or_else(|| format!("Không tìm thấy dự án '{slug}'."))
    })
    .await
    .map_err(|e| format!("Lỗi đọc hồ sơ dự án: {e}"))?
}

#[tauri::command]
async fn projects_patch(slug: String, patch: Value) -> Result<ProjectRecord, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        patch_project_manifest(&conn, &slug, patch)
    })
    .await
    .map_err(|e| format!("Lỗi cập nhật từng phần hồ sơ dự án: {e}"))?
}

#[tauri::command]
async fn projects_update(
    manifest: ProjectManifest,
    original_slug: Option<String>,
) -> Result<ProjectRecord, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        update_project_manifest(&conn, original_slug.as_deref(), manifest)
    })
    .await
    .map_err(|e| format!("Lỗi cập nhật hồ sơ dự án: {e}"))?
}

#[tauri::command]
async fn projects_export_bundle(slug: String) -> Result<String, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        export_project_akunbundle(&conn, &slug)
    })
    .await
    .map_err(|e| format!("Lỗi đóng gói .akunbundle.zip: {e}"))?
}

#[tauri::command]
async fn projects_import_external_file(
    slug: String,
    asset_kind: String,
    source_path: String,
    set_primary: Option<bool>,
) -> Result<ProjectRecord, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        import_external_file(
            &conn,
            &slug,
            &asset_kind,
            &source_path,
            set_primary.unwrap_or(true),
        )
    })
    .await
    .map_err(|e| format!("Lỗi nhập tệp tài nguyên ngoài: {e}"))?
}

#[tauri::command]
async fn projects_upload_asset_bytes(
    slug: String,
    asset_kind: String,
    file_name: String,
    bytes_base64: String,
    set_primary: Option<bool>,
) -> Result<ProjectRecord, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        upload_asset_bytes(
            &conn,
            &slug,
            &asset_kind,
            &file_name,
            &bytes_base64,
            set_primary.unwrap_or(true),
        )
    })
    .await
    .map_err(|e| format!("Lỗi lưu tệp kéo-thả vào dự án: {e}"))?
}

#[tauri::command]
async fn projects_save_manga_plates(
    slug: String,
    label: Option<String>,
    width: u32,
    height: u32,
    beauty_png_base64: String,
    depth_png_base64: String,
) -> Result<MangaPlateExportResult, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        save_manga_plates(
            &conn,
            &slug,
            label.as_deref(),
            width,
            height,
            &beauty_png_base64,
            &depth_png_base64,
        )
    })
    .await
    .map_err(|e| format!("Lỗi xuất phông nền Manga 2K: {e}"))?
}

#[tauri::command]
async fn projects_list_ai_meshes() -> Result<Vec<AiMeshEntry>, String> {
    tokio::task::spawn_blocking(list_ai_meshes)
        .await
        .map_err(|e| format!("Lỗi đọc danh sách 47 mesh điêu khắc: {e}"))?
}

#[tauri::command]
async fn projects_open_folder(slug: String, subfolder: Option<String>) -> Result<String, String> {
    let dir_path = tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        resolve_project_subfolder_path(&conn, &slug, subfolder.as_deref())
    })
    .await
    .map_err(|e| format!("Lỗi mở thư mục dự án: {e}"))??;

    let dir_str = dir_path.to_string_lossy().to_string();
    #[cfg(windows)]
    {
        let _ = std::process::Command::new("explorer.exe")
            .arg(&dir_str)
            .spawn();
    }
    Ok(dir_str)
}

#[tauri::command]
async fn gpu_hardware_report(
    state: tauri::State<'_, AppState>,
) -> Result<HardwareStackReport, String> {
    Ok(state.gpu_queue.hardware_report().await)
}

#[tauri::command]
async fn gpu_list_jobs(
    state: tauri::State<'_, AppState>,
    limit: Option<usize>,
) -> Result<Vec<GpuJobRow>, String> {
    let queue = state.gpu_queue.clone();
    tokio::task::spawn_blocking(move || queue.list_jobs(limit.unwrap_or(40)))
        .await
        .map_err(|e| format!("Lỗi đọc hàng đợi GPU: {e}"))?
}

#[tauri::command]
async fn gpu_get_job(
    state: tauri::State<'_, AppState>,
    job_id: i64,
) -> Result<GpuJobRow, String> {
    let queue = state.gpu_queue.clone();
    tokio::task::spawn_blocking(move || queue.get_job(job_id))
        .await
        .map_err(|e| format!("Lỗi đọc trạng thái tác vụ GPU #{job_id}: {e}"))?
}

#[tauri::command]
async fn gpu_enqueue_job(
    state: tauri::State<'_, AppState>,
    input: EnqueueGpuJobInput,
) -> Result<GpuJobRow, String> {
    let queue = state.gpu_queue.clone();
    tokio::task::spawn_blocking(move || queue.enqueue(input))
        .await
        .map_err(|e| format!("Lỗi thêm tác vụ GPU: {e}"))?
}

#[tauri::command]
async fn gpu_cancel_job(
    state: tauri::State<'_, AppState>,
    job_id: i64,
) -> Result<GpuJobRow, String> {
    let queue = state.gpu_queue.clone();
    tokio::task::spawn_blocking(move || queue.cancel_queued(job_id))
        .await
        .map_err(|e| format!("Lỗi hủy tác vụ GPU: {e}"))?
}

/// C2 (trường hợp c): mở dự án → ảnh xem trước thiếu hoặc cũ hơn .glb thì xếp `render_preview_card` chạy nền
/// (không chặn UI, không trùng job đang chờ/chạy). Không bao giờ gọi khi rescan.
#[tauri::command]
async fn projects_ensure_preview_card(
    state: tauri::State<'_, AppState>,
    slug: String,
) -> Result<Option<GpuJobRow>, String> {
    let queue = state.gpu_queue.clone();
    tokio::task::spawn_blocking(move || -> Result<Option<GpuJobRow>, String> {
        let conn = open_akunarch_db()?;
        let Some(proj) = projects::get_project_by_slug(&conn, &slug)? else {
            return Ok(None);
        };
        let Some(glb) = proj.manifest.clockwork.glb_path.clone().filter(|g| !g.trim().is_empty()) else {
            return Ok(None);
        };
        let png = gpu_queue::preview_card_path(&glb);
        if !gpu_queue::preview_card_needed(std::path::Path::new(&glb), &png) {
            return Ok(None);
        }
        let pending = queue.list_jobs(200)?.into_iter().any(|j| {
            (j.status == "queued" || j.status == "running")
                && j.payload.get("project_slug").and_then(Value::as_str) == Some(slug.as_str())
                && matches!(
                    j.payload.get("mode").and_then(Value::as_str),
                    Some("render_preview_card" | "optimize_glb_runtime" | "assemble_glb" | "sculpt_concept")
                )
        });
        if pending {
            return Ok(None);
        }
        queue
            .enqueue(EnqueueGpuJobInput {
                project_id: Some(proj.id),
                worker_kind: "blender".to_string(),
                payload: serde_json::json!({ "mode": "render_preview_card", "project_slug": slug, "glb_path": glb }),
            })
            .map(Some)
    })
    .await
    .map_err(|e| format!("Lỗi kiểm ảnh xem trước: {e}"))?
}

#[tauri::command]
async fn gpu_release_vram(comfyui_url: Option<String>) -> Result<VramReleaseResult, String> {
    Ok(release_comfyui_vram(comfyui_url.as_deref()).await)
}

#[tauri::command]
async fn gpu_get_comfy_cloud_config(
    state: tauri::State<'_, AppState>,
) -> Result<ComfyCloudConfig, String> {
    let queue = state.gpu_queue.clone();
    tokio::task::spawn_blocking(move || queue.get_cloud_config())
        .await
        .map_err(|e| format!("Lỗi đọc cấu hình Trạm Mây Colab: {e}"))?
}

#[tauri::command]
async fn gpu_save_comfy_cloud_config(
    state: tauri::State<'_, AppState>,
    input: SaveComfyCloudConfigInput,
) -> Result<ComfyCloudConfig, String> {
    let queue = state.gpu_queue.clone();
    tokio::task::spawn_blocking(move || queue.save_cloud_config(input))
        .await
        .map_err(|e| format!("Lỗi lưu cấu hình Trạm Mây Colab: {e}"))?
}

#[tauri::command]
async fn gpu_probe_comfy_cloud(
    state: tauri::State<'_, AppState>,
) -> Result<ComfyCloudProbeResult, String> {
    state.gpu_queue.probe_cloud_endpoint().await
}

#[tauri::command]
async fn gpu_shutdown_comfy_cloud(
    state: tauri::State<'_, AppState>,
    reason: Option<String>,
    force: Option<bool>,
) -> Result<ComfyCloudShutdownResult, String> {
    state
        .gpu_queue
        .shutdown_cloud_endpoint(reason, force.unwrap_or(false))
        .await
}

#[tauri::command]
async fn cloud_get_progress(state: tauri::State<'_, AppState>) -> Result<CloudProgress, String> {
    Ok(state.cloud.progress_snapshot())
}

#[tauri::command]
async fn cloud_account_status(
    state: tauri::State<'_, AppState>,
    force: Option<bool>,
) -> Result<CloudAccountStatus, String> {
    Ok(state.cloud.account_status(force.unwrap_or(false)).await)
}

#[tauri::command]
async fn cloud_push(
    state: tauri::State<'_, AppState>,
    request: CloudPushRequest,
) -> Result<CloudPushPreview, String> {
    state.cloud.push(request).await
}

#[tauri::command]
async fn cloud_stop(state: tauri::State<'_, AppState>, reason: Option<String>) -> Result<CloudStopResult, String> {
    let reason = reason.unwrap_or_else(|| "akunarch_user_stop".to_string());
    state.cloud.stop_and_release(&reason).await
}

#[tauri::command]
async fn cloud_continue_over_budget(
    state: tauri::State<'_, AppState>,
    extra_cu: Option<f64>,
) -> Result<f64, String> {
    Ok(state.cloud.continue_over_budget(extra_cu.unwrap_or(1.0)))
}

/// Mở lại trang cho phép Google Drive: chỉ mở link cầu nối đã phát (đã lọc `https://`, bỏ `#fragment`).
#[tauri::command]
async fn cloud_open_drive_consent(app: tauri::AppHandle, state: tauri::State<'_, AppState>) -> Result<(), String> {
    use tauri_plugin_opener::OpenerExt;
    let url = state
        .cloud
        .progress_snapshot()
        .drive_consent_url
        .ok_or("Chưa có link cho phép Google Drive.")?;
    app.opener()
        .open_url(url, None::<&str>)
        .map_err(|e| format!("Không mở được trình duyệt: {e}"))
}

/// Anh đã bấm «Cho phép» Google Drive trên trình duyệt → báo cầu nối gửi Enter cho `colab drivemount`.
#[tauri::command]
async fn cloud_drive_consent_ack(state: tauri::State<'_, AppState>) -> Result<(), String> {
    state.cloud.ack_drive_consent()
}

#[tauri::command]
async fn cloud_dismiss(state: tauri::State<'_, AppState>) -> Result<(), String> {
    state.cloud.dismiss();
    Ok(())
}

#[tauri::command]
async fn cloud_list_remote_jobs(state: tauri::State<'_, AppState>) -> Result<Vec<GpuJobRow>, String> {
    let queue = state.gpu_queue.clone();
    tokio::task::spawn_blocking(move || queue.list_cloud_remote_jobs())
        .await
        .map_err(|e| format!("Lỗi đọc việc Làn Colab: {e}"))?
}

#[tauri::command]
async fn cloud_list_ktx2_candidates(slug: String) -> Result<Vec<Ktx2Candidate>, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        let proj = get_project_by_slug(&conn, &slug)?.ok_or_else(|| format!("Không thấy dự án '{slug}'."))?;
        Ok(cloud_bridge::list_ktx2_candidates(std::path::Path::new(&proj.folder_path)))
    })
    .await
    .map_err(|e| format!("Lỗi liệt kê .glb: {e}"))?
}

#[tauri::command]
async fn cloud_review_approve(
    state: tauri::State<'_, AppState>,
    job_id: i64,
    part_name: Option<String>,
    overwrite: Option<bool>,
) -> Result<CloudReviewResult, String> {
    let queue = state.gpu_queue.clone();
    tokio::task::spawn_blocking(move || queue.approve_cloud_result(job_id, part_name, overwrite.unwrap_or(false)))
        .await
        .map_err(|e| format!("Lỗi gắn kết quả vào công trình: {e}"))?
}

#[tauri::command]
async fn cloud_review_recast(
    state: tauri::State<'_, AppState>,
    job_id: i64,
    image: Option<String>,
    seed: Option<i64>,
) -> Result<GpuJobRow, String> {
    let queue = state.gpu_queue.clone();
    tokio::task::spawn_blocking(move || queue.recast_cloud_result(job_id, image, seed))
        .await
        .map_err(|e| format!("Lỗi xếp đúc lại: {e}"))?
}

#[tauri::command]
async fn sync_get_config() -> Result<SelorsonConnectionConfig, String> {
    tokio::task::spawn_blocking(|| {
        let conn = open_akunarch_db()?;
        Ok(get_selorson_config(&conn))
    })
    .await
    .map_err(|e| format!("Lỗi đọc cấu hình Selorson: {e}"))?
}

#[tauri::command]
async fn sync_save_config(
    base_url: String,
    token: Option<String>,
) -> Result<SelorsonConnectionConfig, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        save_selorson_config(&conn, &base_url, token.as_deref())
    })
    .await
    .map_err(|e| format!("Lỗi lưu cấu hình Selorson: {e}"))?
}

#[tauri::command]
async fn sync_login_selorson(
    base_url: String,
    email: String,
    password: String,
) -> Result<SelorsonConnectionConfig, String> {
    let db_path = akunarch_db_path();
    login_to_selorson(&db_path, &base_url, &email, &password).await
}

#[tauri::command]
async fn sync_fetch_overview(base_url: Option<String>) -> Result<Value, String> {
    let db_path = akunarch_db_path();
    fetch_selorson_world_overview(&db_path, base_url.as_deref()).await
}

#[tauri::command]
async fn sync_audit_project(
    slug: String,
    force_draft: Option<bool>,
) -> Result<QaAuditReport, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        let proj = get_project_by_slug(&conn, &slug)?
            .ok_or_else(|| format!("Không tìm thấy dự án '{slug}'."))?;
        Ok(audit_project_for_sync_in_folder(
            &proj.manifest,
            Some(std::path::Path::new(&proj.folder_path)),
            force_draft.unwrap_or(true),
        ))
    })
    .await
    .map_err(|e| format!("Lỗi kiểm định QA dự án: {e}"))?
}

#[tauri::command]
async fn sync_push_project(
    slug: String,
    force_draft: Option<bool>,
    base_url: Option<String>,
) -> Result<Value, String> {
    let db_path = akunarch_db_path();
    push_project_to_selorson(&db_path, &slug, force_draft, base_url.as_deref()).await
}

#[tauri::command]
async fn sync_list_logs(limit: Option<usize>) -> Result<Vec<SyncLogRow>, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        list_sync_logs(&conn, limit.unwrap_or(30))
    })
    .await
    .map_err(|e| format!("Lỗi đọc lịch sử đồng bộ: {e}"))?
}

#[tauri::command]
async fn media_read_data_uri(path: String) -> Result<String, String> {
    tokio::task::spawn_blocking(move || media_protocol::read_media_data_uri(&path))
        .await
        .map_err(|e| format!("Lỗi đọc dữ liệu ảnh cục bộ: {e}"))?
}

#[tauri::command]
async fn chunks_generate_terrain(
    slug: String,
    biome: Option<String>,
    amplitude_scale: Option<f64>,
) -> Result<ChunkStitchReport, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        generate_chunk_terrain(&conn, &slug, biome.as_deref(), amplitude_scale)
    })
    .await
    .map_err(|e| format!("Lỗi khởi tạo địa hình Chunk: {e}"))?
}

#[tauri::command]
async fn chunks_sculpt_terrain(
    slug: String,
    local_x: f64,
    local_z: f64,
    radius_m: f64,
    strength_or_target: f32,
    brush_mode: String,
) -> Result<ChunkStitchReport, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        sculpt_chunk_terrain(
            &conn,
            &slug,
            local_x,
            local_z,
            radius_m,
            strength_or_target,
            &brush_mode,
        )
    })
    .await
    .map_err(|e| format!("Lỗi điêu khắc địa hình Chunk: {e}"))?
}

#[tauri::command]
async fn chunks_stitch_neighbors(slug: String) -> Result<ChunkStitchReport, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        stitch_chunk_with_neighbors_in_root(&conn, &akunarch_projects_root(), &slug)
    })
    .await
    .map_err(|e| format!("Lỗi khâu biên liền mạch Chunk: {e}"))?
}

#[tauri::command]
async fn chunks_pack_zip(slug: String) -> Result<ChunkPackResult, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        pack_chunk_zip(&conn, &slug)
    })
    .await
    .map_err(|e| format!("Lỗi đóng gói chunk_<planet>_<x>_<z>.zip: {e}"))?
}

#[tauri::command]
async fn vn_load_episode(slug: String) -> Result<VnEpisodeDocument, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        load_or_init_vn_episode(&conn, &slug)
    })
    .await
    .map_err(|e| format!("Lỗi đọc kịch bản Visual Novel: {e}"))?
}

#[tauri::command]
async fn vn_save_episode(
    slug: String,
    episode: VnEpisodeDocument,
) -> Result<VnSaveResult, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        save_vn_episode(&conn, &slug, episode)
    })
    .await
    .map_err(|e| format!("Lỗi lưu kịch bản Visual Novel: {e}"))?
}

#[tauri::command]
async fn vn_pack_episode(slug: String) -> Result<VnPackResult, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        pack_vn_episode_zip(&conn, &slug)
    })
    .await
    .map_err(|e| format!("Lỗi đóng gói vn_episode_<slug>.zip: {e}"))?
}

// ---------------- Kho cảnh (Đợt 5–6) — luật khóa áp trong scene_library, `actor` bỏ trống = anh trong app ----------------
#[tauri::command]
async fn scene_library_list(filter: Option<scene_library::SceneFilter>) -> Result<Vec<scene_library::SceneItem>, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        scene_library::scene_list(&conn, &filter.unwrap_or_default())
    })
    .await
    .map_err(|e| format!("Lỗi đọc Kho cảnh: {e}"))?
}

#[tauri::command]
async fn scene_library_import(
    src_path: String,
    input: scene_library::SceneImportInput,
    actor: Option<String>,
) -> Result<scene_library::SceneItem, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        let actor = scene_library::parse_actor(actor.as_deref());
        scene_library::scene_import(&conn, &scene_library::library_root(), std::path::Path::new(&src_path), input, &actor)
    })
    .await
    .map_err(|e| format!("Lỗi nhập vào Kho cảnh: {e}"))?
}

#[tauri::command]
async fn scene_library_update(
    id: String,
    patch: scene_library::SceneMetaPatch,
    actor: Option<String>,
) -> Result<scene_library::SceneItem, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        scene_library::scene_update_meta(&conn, &id, patch, &scene_library::parse_actor(actor.as_deref()))
    })
    .await
    .map_err(|e| format!("Lỗi sửa mục Kho cảnh: {e}"))?
}

#[tauri::command]
async fn scene_library_set_status(
    id: String,
    status: scene_library::ReviewStatus,
    actor: Option<String>,
) -> Result<scene_library::SceneItem, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        scene_library::scene_set_status(&conn, &id, status, &scene_library::parse_actor(actor.as_deref()))
    })
    .await
    .map_err(|e| format!("Lỗi đổi trạng thái mục Kho cảnh: {e}"))?
}

#[tauri::command]
async fn scene_library_delete(id: String, actor: Option<String>) -> Result<(), String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        let actor = scene_library::parse_actor(actor.as_deref());
        scene_library::scene_delete(&conn, &scene_library::library_root(), &id, &actor)
    })
    .await
    .map_err(|e| format!("Lỗi xóa mục Kho cảnh: {e}"))?
}

#[tauri::command]
async fn scene_library_import_inbox(actor: Option<String>) -> Result<scene_library::ImportInboxReport, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        let actor = scene_library::parse_actor(actor.as_deref());
        scene_library::import_inbox(&conn, &scene_library::library_root(), &actor)
    })
    .await
    .map_err(|e| format!("Lỗi nhập hộp thư Kho cảnh: {e}"))?
}

// ---------------- VN v2 (Đợt 5) — luật khóa theo từng câu trong vn_v2, `actor` bỏ trống = anh trong app ----------------
async fn vn2_blocking<T: Send + 'static>(
    what: &'static str,
    f: impl FnOnce(&rusqlite::Connection, &std::path::Path) -> Result<T, String> + Send + 'static,
) -> Result<T, String> {
    tokio::task::spawn_blocking(move || {
        let conn = open_akunarch_db()?;
        f(&conn, &akunarch_projects_root())
    })
    .await
    .map_err(|e| format!("Lỗi {what}: {e}"))?
}

#[tauri::command]
async fn vn2_series_get(slug: String) -> Result<vn_v2::VnSeries, String> {
    vn2_blocking("đọc bộ VN", move |_, root| vn_v2::series_get(root, &slug)).await
}

#[tauri::command]
async fn vn2_series_save(series: vn_v2::VnSeries, actor: Option<String>) -> Result<vn_v2::VnSeries, String> {
    vn2_blocking("lưu bộ VN", move |conn, root| {
        vn_v2::series_save(conn, root, series, &scene_library::parse_actor(actor.as_deref()))
    })
    .await
}

#[tauri::command]
async fn vn2_episode_get(series: String, slug: String) -> Result<vn_v2::VnEpisodeV2, String> {
    vn2_blocking("đọc tập VN", move |_, root| vn_v2::episode_get(root, &series, &slug)).await
}

#[tauri::command]
async fn vn2_episode_save(series: String, episode: vn_v2::VnEpisodeV2, actor: Option<String>) -> Result<vn_v2::VnEpisodeV2, String> {
    vn2_blocking("lưu tập VN", move |conn, root| {
        vn_v2::episode_save(conn, root, &series, episode, &scene_library::parse_actor(actor.as_deref()))
    })
    .await
}

#[tauri::command]
async fn vn2_node_upsert(
    series: String,
    slug: String,
    node: vn_v2::VnNodeV2,
    actor: Option<String>,
) -> Result<vn_v2::VnEpisodeV2, String> {
    vn2_blocking("lưu câu thoại", move |conn, root| {
        vn_v2::node_upsert(conn, root, &series, &slug, node, &scene_library::parse_actor(actor.as_deref()))
    })
    .await
}

#[tauri::command]
async fn vn2_node_delete(series: String, slug: String, node_id: String, actor: Option<String>) -> Result<vn_v2::VnEpisodeV2, String> {
    vn2_blocking("xóa câu thoại", move |conn, root| {
        vn_v2::node_delete(conn, root, &series, &slug, &node_id, &scene_library::parse_actor(actor.as_deref()))
    })
    .await
}

#[tauri::command]
async fn vn2_lint(series: String, slug: String) -> Result<Vec<vn_lint::VnLintIssue>, String> {
    vn2_blocking("kiểm tuyến", move |conn, root| vn_lint::lint_saved(conn, root, &series, &slug)).await
}

#[tauri::command]
async fn vn2_pack(series: String, slug: String) -> Result<vn_pack::VnPackV2Result, String> {
    vn2_blocking("đóng gói VN", move |conn, root| vn_pack::pack_episode(conn, root, &series, &slug, &vn_pack::real_tools())).await
}

/// Đóng gói lại (bị chặn khi kiểm tuyến còn lỗi) rồi đẩy sang Selorson Beta; Selorson luôn đặt Nháp.
#[tauri::command]
async fn vn2_push_draft(series: String, slug: String) -> Result<Value, String> {
    let pack = vn2_blocking("đóng gói VN", move |conn, root| vn_pack::pack_episode(conn, root, &series, &slug, &vn_pack::real_tools())).await?;
    selorson_sync::push_vn_episode_to_selorson(&akunarch_db_path(), &pack).await
}

// ---------------- Phòng giọng (Đợt 5 · GĐ3) — luật khóa trong voice_room, `actor` bỏ trống = anh trong app ----------------
#[tauri::command]
async fn voice_profiles_get(series: String) -> Result<Vec<voice_room::VoiceProfile>, String> {
    vn2_blocking("đọc hồ sơ giọng", move |_, root| voice_room::profiles_get(root, &series)).await
}

#[tauri::command]
async fn voice_profile_save(series: String, profile: voice_room::VoiceProfile, actor: Option<String>) -> Result<voice_room::VoiceProfile, String> {
    vn2_blocking("lưu hồ sơ giọng", move |conn, root| {
        voice_room::profile_save(conn, root, &series, profile, &scene_library::parse_actor(actor.as_deref()))
    })
    .await
}

/// Chỉ xếp hàng GPU (worker `tts`, mode `tts_omnivoice`), không tự chạy gì khác; hàng đợi nhường card khi ComfyUI riêng bật.
#[tauri::command]
async fn voice_enqueue_lines(
    state: tauri::State<'_, AppState>,
    series: String,
    slug: String,
    node_ids: Vec<String>,
    retake: Option<i64>,
    actor: Option<String>,
) -> Result<Vec<String>, String> {
    let queue = state.gpu_queue.clone();
    vn2_blocking("xếp hàng lồng tiếng", move |_, root| {
        let actor = scene_library::parse_actor(actor.as_deref());
        voice_room::voice_enqueue_lines(root, &series, &slug, &node_ids, retake.unwrap_or(0), &actor, &mut |payload| {
            queue
                .enqueue(EnqueueGpuJobInput { project_id: None, worker_kind: "tts".into(), payload })
                .map(|row| row.id)
        })
    })
    .await
}

/// Nút "Nghe thử" trong Phòng giọng (chỉ app, không có cổng MCP): trả mã job, tệp ra ở `vn/voice_tests/`.
#[tauri::command]
async fn voice_preview(state: tauri::State<'_, AppState>, series: String, profile_id: String, text: String) -> Result<String, String> {
    let queue = state.gpu_queue.clone();
    vn2_blocking("xếp hàng nghe thử giọng", move |_, root| {
        let payload = voice_room::plan_preview_job(root, &series, &profile_id, &text)?;
        queue
            .enqueue(EnqueueGpuJobInput { project_id: None, worker_kind: "tts".into(), payload })
            .map(|row| row.id.to_string())
    })
    .await
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    win_icon::init_process_and_shell();

    // Dọn cây tiến trình con mồ côi của phiên trước (app chết ngang khi job đang chạy)
    let reaped = child_procs::init(&db::akunarch_data_dir().join("child_procs"));
    if reaped > 0 {
        eprintln!("[child_procs] đã dọn {reaped} tiến trình mồ côi của phiên trước");
    }

    // Initialize akunarch.db and projects directory early
    if let Ok(conn) = open_akunarch_db() {
        let _ = rescan_projects_from_disk(&conn);
    }

    let gpu_queue = GpuJobQueue::default_live();
    let gpu_queue_for_setup = gpu_queue.clone();
    let cloud = CloudBridge::new(gpu_queue.clone());
    let cloud_for_setup = Arc::clone(&cloud);
    let cloud_for_exit = Arc::clone(&cloud);

    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .plugin(tauri_plugin_process::init())
        .plugin(tauri_plugin_updater::Builder::new().build())
        .register_uri_scheme_protocol("akunmedia", |_ctx, request| {
            media_protocol::handle_akunmedia_request(request)
        })
        .manage(AppState { gpu_queue, cloud })
        .manage(ai_cli::AiCliManager::new())
        .setup(move |app| {
            use tauri::Manager;
            for win in app.webview_windows().values() {
                win_icon::apply_to_window(win);
            }
            // B2: hàng đợi GPU phát `akunarch://gpu-job-starting` để UI nhường VRAM WebGL trước job nặng
            let handle_start = app.handle().clone();
            gpu_queue_for_setup.set_job_start_notifier(Box::new(move |payload| {
                use tauri::Emitter;
                handle_start.emit("akunarch://gpu-job-starting", payload).is_ok()
            }));
            let handle_finish = app.handle().clone();
            gpu_queue_for_setup.set_job_finish_notifier(Box::new(move |payload| {
                use tauri::Emitter;
                handle_finish.emit("akunarch://gpu-job-finished", payload).is_ok()
            }));
            let handle_cloud = app.handle().clone();
            cloud_for_setup.set_progress_notifier(Box::new(move |progress| {
                use tauri::Emitter;
                let _ = handle_cloud.emit("akunarch://cloud-progress", progress);
            }));
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            studio_bootstrap,
            vault_get_snapshot,
            vault_get_manga_pages,
            vault_scan_local_assets,
            projects_list,
            projects_get,
            projects_patch,
            projects_rescan,
            world_atlas_load,
            world_atlas_import,
            flycam_scene,
            flycam_recipes,
            flycam_solve,
            flycam_list,
            flycam_load,
            flycam_delete,
            flycam_ai_status,
            flycam_ai_plan,
            flycam_ai_cancel,
            flycam_filmforge_projects,
            flycam_export_begin,
            flycam_export_push,
            flycam_export_finish,
            flycam_export_cancel,
            projects_create,
            projects_update,
            projects_export_bundle,
            projects_import_external_file,
            projects_upload_asset_bytes,
            projects_save_manga_plates,
            projects_list_ai_meshes,
            projects_open_folder,
            gpu_hardware_report,
            gpu_list_jobs,
            gpu_get_job,
            gpu_enqueue_job,
            gpu_cancel_job,
            gpu_release_vram,
            gpu_get_comfy_cloud_config,
            gpu_save_comfy_cloud_config,
            gpu_probe_comfy_cloud,
            gpu_shutdown_comfy_cloud,
            cloud_get_progress,
            cloud_account_status,
            cloud_push,
            cloud_stop,
            cloud_continue_over_budget,
            cloud_dismiss,
            cloud_open_drive_consent,
            cloud_drive_consent_ack,
            cloud_list_ktx2_candidates,
            cloud_list_remote_jobs,
            cloud_review_approve,
            cloud_review_recast,
            projects_ensure_preview_card,
            sync_get_config,
            sync_save_config,
            sync_login_selorson,
            sync_fetch_overview,
            sync_audit_project,
            sync_push_project,
            sync_list_logs,
            media_read_data_uri,
            chunks_generate_terrain,
            chunks_sculpt_terrain,
            chunks_stitch_neighbors,
            chunks_pack_zip,
            vn_load_episode,
            vn_save_episode,
            vn_pack_episode,
            scene_library_list,
            scene_library_import,
            scene_library_update,
            scene_library_set_status,
            scene_library_delete,
            scene_library_import_inbox,
            vn2_series_get,
            vn2_series_save,
            vn2_episode_get,
            vn2_episode_save,
            vn2_node_upsert,
            vn2_node_delete,
            vn2_lint,
            vn2_pack,
            vn2_push_draft,
            voice_profiles_get,
            voice_profile_save,
            voice_enqueue_lines,
            voice_preview,
        ])
        .build(tauri::generate_context!())
        .expect("Lỗi khởi chạy Akunarch Studio")
        .run(move |_app, event| {
            // Thoát app khi còn máy mây do Akunarch mở → trả máy (không để trừ CU tới khi trạm tự tắt).
            if let tauri::RunEvent::Exit = event {
                let cloud = Arc::clone(&cloud_for_exit);
                tauri::async_runtime::block_on(async move {
                    let _ = tokio::time::timeout(
                        std::time::Duration::from_secs(150),
                        cloud.shutdown_on_app_exit(),
                    )
                    .await;
                });
            }
        });
}
