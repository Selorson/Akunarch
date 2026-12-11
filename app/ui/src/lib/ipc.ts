import { invoke } from '@tauri-apps/api/core';
import type {
	VoiceProfile,
	AiMeshEntry,
	AssetLibraryRow,
	ChunkPackResult,
	ChunkStitchReport,
	CloudAccountStatus,
	CloudProgress,
	CloudPushPreview,
	CloudPushRequest,
	CloudReviewResult,
	CloudStopResult,
	ComfyCloudConfig,
	ComfyCloudProbeResult,
	ComfyCloudShutdownResult,
	CreateProjectInput,
	GpuJobRow,
	HardwareStackReport,
	Ktx2Candidate,
	MangaPageItem,
	MangaPlateExportResult,
	ProjectManifest,
	ProjectRecord,
	QaAuditReport,
	SaveComfyCloudConfigInput,
	SelorsonConnectionConfig,
	StudioBootstrapPayload,
	SyncLogRow,
	VaultSnapshot,
	VnEpisodeDocument,
	VnPackResult,
	VnSaveResult,
	VramReleaseResult,
	WorldAtlas,
	WorldImportReport,
	FlycamScene,
	FlycamSolveResponse,
	FlycamListItem,
	FlycamResult,
	FlycamAiStatus,
	FlycamAiPlanRequest,
	FlycamAiPlanResponse,
	FlycamExportReport,
	ImportInboxReport,
	ReviewStatus,
	SceneFilter,
	SceneImportInput,
	SceneItem,
	SceneMetaPatch,
	VnEpisodeV2,
	VnLintIssueV2,
	VnNodeV2,
	VnPackV2Result,
	VnSeries
} from './types';

export function isTauriRuntime(): boolean {
	return typeof window !== 'undefined' && '__TAURI_INTERNALS__' in window;
}

/**
 * Resolves a local file path into Akunarch's allowlisted custom URI scheme (`http://akunmedia.localhost/file?path=...`)
 * inside Tauri v2 WebView2 on Windows, with optional cache-busting revision tag.
 */
export function mediaUrl(fullPath: string | null | undefined, cacheKey?: string | number | null): string {
	if (!fullPath || !fullPath.trim()) return '';
	const encoded = encodeURIComponent(fullPath.trim());
	const rev =
		cacheKey !== undefined && cacheKey !== null && String(cacheKey).trim() !== ''
			? `&v=${encodeURIComponent(String(cacheKey).trim())}`
			: '';
	return `http://akunmedia.localhost/file?path=${encoded}${rev}`;
}

export async function fileToBase64(file: File): Promise<string> {
	const buf = await file.arrayBuffer();
	const bytes = new Uint8Array(buf);
	const chunkSize = 0x8000;
	const parts: string[] = [];
	for (let i = 0; i < bytes.length; i += chunkSize) {
		parts.push(String.fromCharCode(...bytes.subarray(i, i + chunkSize)));
	}
	return btoa(parts.join(''));
}

export const api = {
	bootstrap: () => invoke<StudioBootstrapPayload>('studio_bootstrap'),
	vaultSnapshot: () => invoke<VaultSnapshot>('vault_get_snapshot'),
	vaultMangaPages: (episodeId: number) =>
		invoke<MangaPageItem[]>('vault_get_manga_pages', { episodeId }),
	vaultScanAssets: () => invoke<AssetLibraryRow[]>('vault_scan_local_assets'),

	projectsList: () => invoke<ProjectRecord[]>('projects_list'),
	projectsGet: (slug: string) => invoke<ProjectRecord>('projects_get', { slug }),
	projectsPatch: (slug: string, patch: Record<string, unknown>) =>
		invoke<ProjectRecord>('projects_patch', { slug, patch }),
	projectsRescan: () => invoke<ProjectRecord[]>('projects_rescan'),
	worldAtlasLoad: () => invoke<WorldAtlas>('world_atlas_load'),
	worldAtlasImport: () => invoke<WorldImportReport>('world_atlas_import'),
	// ---- Flycam 3D (Đợt 4) ----
	flycamScene: (scope: string, brief = false) => invoke<FlycamScene>('flycam_scene', { scope, brief }),
	flycamSolve: (scope: string, payload: Record<string, unknown>, save = false, id: string | null = null) =>
		invoke<FlycamSolveResponse>('flycam_solve', { scope, payload, save, id }),
	flycamList: (scope: string) => invoke<FlycamListItem[]>('flycam_list', { scope }),
	flycamLoad: (scope: string, id: string) => invoke<FlycamResult>('flycam_load', { scope, id }),
	flycamDelete: (scope: string, id: string) => invoke<void>('flycam_delete', { scope, id }),
	flycamAiStatus: (force = false) => invoke<FlycamAiStatus>('flycam_ai_status', { force }),
	flycamAiPlan: (req: FlycamAiPlanRequest) => invoke<FlycamAiPlanResponse>('flycam_ai_plan', { req }),
	flycamAiCancel: () => invoke<number>('flycam_ai_cancel'),
	flycamFilmforgeProjects: () => invoke<{ id: string; name: string; path: string }[]>('flycam_filmforge_projects'),
	flycamExportBegin: (req: { scope: string; id: string; width: number; height: number; fps: number; frames: number }) =>
		invoke<string>('flycam_export_begin', { req }),
	/** Lô khung RGBA thô gửi dạng nhị phân (không base64) — ledger rủi ro 3.7. */
	flycamExportPush: (session: string, kind: 'beauty' | 'depth', bytes: Uint8Array) =>
		invoke<number>('flycam_export_push', bytes, { headers: { 'x-flycam-session': session, 'x-flycam-kind': kind } }),
	flycamExportFinish: (session: string, camera: Record<string, unknown>, filmforgeProject: string | null) =>
		invoke<FlycamExportReport>('flycam_export_finish', { session, camera, filmforgeProject }),
	flycamExportCancel: (session: string) => invoke<void>('flycam_export_cancel', { session }),
	projectsCreate: (input: CreateProjectInput) =>
		invoke<ProjectRecord>('projects_create', { input }),
	projectsUpdate: (manifest: ProjectManifest, originalSlug?: string) =>
		invoke<ProjectRecord>('projects_update', {
			manifest,
			originalSlug: originalSlug ?? null
		}),
	projectsExportBundle: (slug: string) =>
		invoke<string>('projects_export_bundle', { slug }),
	projectsImportExternalFile: (
		slug: string,
		assetKind:
			| 'concept'
			| 'glb'
			| 'mechanism'
			| 'chunk_prop'
			| 'splat'
			| 'audio'
			| 'voice'
			| 'video'
			| 'mechanism_intro',
		sourcePath: string,
		setPrimary = true
	) =>
		invoke<ProjectRecord>('projects_import_external_file', {
			slug,
			assetKind,
			sourcePath,
			setPrimary
		}),
	projectsUploadAssetBytes: (
		slug: string,
		assetKind:
			| 'concept'
			| 'glb'
			| 'mechanism'
			| 'chunk_prop'
			| 'splat'
			| 'audio'
			| 'voice'
			| 'video'
			| 'mechanism_intro',
		fileName: string,
		bytesBase64: string,
		setPrimary = true
	) =>
		invoke<ProjectRecord>('projects_upload_asset_bytes', {
			slug,
			assetKind,
			fileName,
			bytesBase64,
			setPrimary
		}),
	projectsSaveMangaPlates: (
		slug: string,
		width: number,
		height: number,
		beautyPngBase64: string,
		depthPngBase64: string,
		label?: string
	) =>
		invoke<MangaPlateExportResult>('projects_save_manga_plates', {
			slug,
			label: label ?? null,
			width,
			height,
			beautyPngBase64,
			depthPngBase64
		}),
	projectsListAiMeshes: () => invoke<AiMeshEntry[]>('projects_list_ai_meshes'),
	projectsOpenFolder: async (slug: string, subfolder?: string) =>
		invoke<string>('projects_open_folder', {
			slug,
			subfolder: subfolder ?? null
		}),

	gpuHardware: () => invoke<HardwareStackReport>('gpu_hardware_report'),
	gpuListJobs: (limit = 40) => invoke<GpuJobRow[]>('gpu_list_jobs', { limit }),
	gpuGetJob: (jobId: number) => invoke<GpuJobRow>('gpu_get_job', { jobId }),
	gpuEnqueueJob: (projectId: number | null, workerKind: string, payload: Record<string, unknown>) =>
		invoke<GpuJobRow>('gpu_enqueue_job', {
			input: { project_id: projectId, worker_kind: workerKind, payload }
		}),
	gpuCancelJob: (jobId: number) => invoke<GpuJobRow>('gpu_cancel_job', { jobId }),
	/** C2: ảnh xem trước thiếu/cũ hơn .glb → xếp render_preview_card chạy nền (null nếu không cần). */
	projectsEnsurePreviewCard: (slug: string) =>
		invoke<GpuJobRow | null>('projects_ensure_preview_card', { slug }),
	gpuReleaseVram: (comfyuiUrl?: string) =>
		invoke<VramReleaseResult>('gpu_release_vram', { comfyuiUrl: comfyuiUrl ?? null }),
	gpuGetComfyCloudConfig: () => invoke<ComfyCloudConfig>('gpu_get_comfy_cloud_config'),
	gpuSaveComfyCloudConfig: (input: SaveComfyCloudConfigInput) =>
		invoke<ComfyCloudConfig>('gpu_save_comfy_cloud_config', { input }),
	gpuProbeComfyCloud: () => invoke<ComfyCloudProbeResult>('gpu_probe_comfy_cloud'),
	gpuShutdownComfyCloud: (reason?: string, force = false) =>
		invoke<ComfyCloudShutdownResult>('gpu_shutdown_comfy_cloud', {
			reason: reason ?? null,
			force
		}),
	cloudGetProgress: () => invoke<CloudProgress>('cloud_get_progress'),
	cloudAccountStatus: (force = false) => invoke<CloudAccountStatus>('cloud_account_status', { force }),
	/** dry_run = true: chỉ kiểm từng món + ước tính CU cho bảng xác nhận, chưa đẩy. */
	cloudPush: (request: CloudPushRequest) => invoke<CloudPushPreview>('cloud_push', { request }),
	cloudStop: (reason?: string) => invoke<CloudStopResult>('cloud_stop', { reason: reason ?? null }),
	cloudContinueOverBudget: (extraCu = 1) =>
		invoke<number>('cloud_continue_over_budget', { extraCu }),
	cloudDismiss: () => invoke<void>('cloud_dismiss'),
	cloudOpenDriveConsent: () => invoke<void>('cloud_open_drive_consent'),
	cloudDriveConsentAck: () => invoke<void>('cloud_drive_consent_ack'),
	cloudListRemoteJobs: () => invoke<GpuJobRow[]>('cloud_list_remote_jobs'),
	cloudListKtx2Candidates: (slug: string) =>
		invoke<Ktx2Candidate[]>('cloud_list_ktx2_candidates', { slug }),
	cloudReviewApprove: (jobId: number, partName?: string, overwrite = false) =>
		invoke<CloudReviewResult>('cloud_review_approve', {
			jobId,
			partName: partName ?? null,
			overwrite
		}),
	cloudReviewRecast: (jobId: number, image?: string, seed?: number) =>
		invoke<GpuJobRow>('cloud_review_recast', {
			jobId,
			image: image ?? null,
			seed: seed ?? null
		}),

	syncGetConfig: () => invoke<SelorsonConnectionConfig>('sync_get_config'),
	syncSaveConfig: (baseUrl: string, token?: string) =>
		invoke<SelorsonConnectionConfig>('sync_save_config', {
			baseUrl,
			token: token !== undefined ? token : null
		}),
	syncLogin: (baseUrl: string, email: string, password: string) =>
		invoke<SelorsonConnectionConfig>('sync_login_selorson', { baseUrl, email, password }),
	syncFetchOverview: (baseUrl?: string) =>
		invoke<Record<string, unknown>>('sync_fetch_overview', { baseUrl: baseUrl ?? null }),
	syncAuditProject: (slug: string, forceDraft = true) =>
		invoke<QaAuditReport>('sync_audit_project', { slug, forceDraft }),
	syncPushProject: (slug: string, forceDraft = true, baseUrl?: string) =>
		invoke<Record<string, unknown>>('sync_push_project', {
			slug,
			forceDraft,
			baseUrl: baseUrl ?? null
		}),
	syncListLogs: (limit = 30) => invoke<SyncLogRow[]>('sync_list_logs', { limit }),

	chunksGenerateTerrain: (slug: string, biome?: string, amplitudeScale?: number) =>
		invoke<ChunkStitchReport>('chunks_generate_terrain', {
			slug,
			biome: biome ?? null,
			amplitudeScale: amplitudeScale ?? null
		}),
	chunksSculptTerrain: (
		slug: string,
		localX: number,
		localZ: number,
		radiusM: number,
		strengthOrTarget: number,
		brushMode: 'raise' | 'lower' | 'flatten' | 'smooth'
	) =>
		invoke<ChunkStitchReport>('chunks_sculpt_terrain', {
			slug,
			localX,
			localZ,
			radiusM,
			strengthOrTarget,
			brushMode
		}),
	chunksStitchNeighbors: (slug: string) =>
		invoke<ChunkStitchReport>('chunks_stitch_neighbors', { slug }),
	chunksPackZip: (slug: string) => invoke<ChunkPackResult>('chunks_pack_zip', { slug }),

	vnLoadEpisode: (slug: string) => invoke<VnEpisodeDocument>('vn_load_episode', { slug }),
	vnSaveEpisode: (slug: string, episode: VnEpisodeDocument) =>
		invoke<VnSaveResult>('vn_save_episode', { slug, episode }),
	vnPackEpisode: (slug: string) => invoke<VnPackResult>('vn_pack_episode', { slug }),

	// Kho cảnh: gọi từ app nên không gửi actor (= anh); AI đi qua akunarch-mcp với actor mcp:<tên>
	sceneList: (filter: SceneFilter = {}) => invoke<SceneItem[]>('scene_library_list', { filter }),
	sceneImport: (srcPath: string, input: SceneImportInput) =>
		invoke<SceneItem>('scene_library_import', { srcPath, input }),
	sceneUpdate: (id: string, patch: SceneMetaPatch) => invoke<SceneItem>('scene_library_update', { id, patch }),
	sceneSetStatus: (id: string, status: ReviewStatus) =>
		invoke<SceneItem>('scene_library_set_status', { id, status }),
	sceneDelete: (id: string) => invoke<void>('scene_library_delete', { id }),
	sceneImportInbox: () => invoke<ImportInboxReport>('scene_library_import_inbox'),

	// VN v2: gọi từ app nên không gửi actor (= anh, đổi được trạng thái + sửa câu khóa)
	vn2SeriesGet: (slug: string) => invoke<VnSeries>('vn2_series_get', { slug }),
	vn2SeriesSave: (series: VnSeries) => invoke<VnSeries>('vn2_series_save', { series }),
	vn2EpisodeGet: (series: string, slug: string) => invoke<VnEpisodeV2>('vn2_episode_get', { series, slug }),
	vn2EpisodeSave: (series: string, episode: VnEpisodeV2) =>
		invoke<VnEpisodeV2>('vn2_episode_save', { series, episode }),
	vn2NodeUpsert: (series: string, slug: string, node: VnNodeV2) =>
		invoke<VnEpisodeV2>('vn2_node_upsert', { series, slug, node }),
	vn2NodeDelete: (series: string, slug: string, nodeId: string) =>
		invoke<VnEpisodeV2>('vn2_node_delete', { series, slug, nodeId }),
	vn2Lint: (series: string, slug: string) => invoke<VnLintIssueV2[]>('vn2_lint', { series, slug }),
	vn2Pack: (series: string, slug: string) => invoke<VnPackV2Result>('vn2_pack', { series, slug }),
	/** Đóng gói lại rồi đẩy sang Selorson Beta (Selorson luôn đặt Nháp). */
	vn2PushDraft: (series: string, slug: string) =>
		invoke<{ success: boolean; message?: string; data?: { slug: string; is_active: boolean } }>('vn2_push_draft', { series, slug }),

	// Phòng giọng: gọi từ app nên không gửi actor (= anh). Lồng tiếng chỉ xếp job vào hàng GPU, hàng đợi tự chạy lần lượt.
	voiceProfilesGet: (series: string) => invoke<VoiceProfile[]>('voice_profiles_get', { series }),
	voiceProfileSave: (series: string, profile: VoiceProfile) =>
		invoke<VoiceProfile>('voice_profile_save', { series, profile }),
	voiceEnqueueLines: (series: string, slug: string, nodeIds: string[], retake = 0) =>
		invoke<string[]>('voice_enqueue_lines', { series, slug, nodeIds, retake }),
	voicePreview: (series: string, profileId: string, text: string) =>
		invoke<string>('voice_preview', { series, profileId, text })
};
