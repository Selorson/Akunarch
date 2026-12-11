export interface VaultSummary {
	db_path: string;
	readonly_verified: boolean;
	entities_count: number;
	arcs_count: number;
	chapters_count: number;
	sketches_count: number;
	manga_episodes_count: number;
	manga_pages_count: number;
	concepts_canon_15_count: number;
	concepts_canon_extended_count: number;
	concepts_total_count: number;
}

export interface StoryEntityItem {
	id: number;
	subject_key: string;
	kind: string;
	name: string;
	role: string;
	summary: string;
	confirmed: boolean;
	mention_count: number;
	voice_profile: string;
	visual_anchor: string;
	primary_sketch_path: string | null;
}

export interface StoryArcItem {
	id: number;
	arc_key: string;
	title: string;
	ordinal: number;
	summary: string;
	goal: string;
	stakes: string;
	turn: string;
	chapter_start: number | null;
	chapter_end: number | null;
	status: string;
}

export interface ChapterPlanItem {
	id: number;
	chapter_no: number;
	arc_id: number | null;
	title: string;
	intent: string;
	beats: unknown[];
	pov_entity_id: number | null;
	pov_name: string | null;
	setting: string;
	status: string;
	era_label: string;
	time_span: string;
	opening_lens: string;
	emotional_turn: string;
	note: string;
}

export interface SketchItem {
	id: number;
	entity_id: number | null;
	subject: string;
	kind: string;
	prompt: string;
	rel_path: string;
	full_path: string;
	exists_on_disk: boolean;
	width: number;
	height: number;
	bytes: number;
	note: string;
	created_at: string;
}

export interface MangaEpisodeItem {
	id: number;
	title: string;
	chapter_no: number | null;
	mode: string;
	style: string;
	aspect_ratio: string;
	status: string;
	page_count: number;
	done_pages: number;
	actual_pages_in_db: number;
	cover_full_path: string | null;
	note: string;
	updated_at: string;
}

export interface MangaPageItem {
	id: number;
	episode_id: number;
	page_no: number;
	title: string;
	layout_style: string;
	pacing_note: string;
	rel_path: string;
	full_path: string;
	exists_on_disk: boolean;
	width: number;
	height: number;
	byte_size: number;
	status: string;
}

export interface ConceptBlueprintItem {
	filename: string;
	stem: string;
	full_path: string;
	byte_size: number;
	location_slug: string;
	location_title_vi: string;
	planet: string;
	era: string;
	is_canon_15: boolean;
	is_canon_extended: boolean;
	spoiler_locked: boolean;
	spoiler_note: string;
	architectural_note: string;
}

export interface VaultSnapshot {
	summary: VaultSummary;
	entities: StoryEntityItem[];
	arcs: StoryArcItem[];
	chapters: ChapterPlanItem[];
	sketches: SketchItem[];
	manga_episodes: MangaEpisodeItem[];
	concepts: ConceptBlueprintItem[];
}

export interface AssetLibraryRow {
	id: number;
	slug: string;
	category: string;
	file_path: string;
	thumb_path: string;
	poly_count: number;
	byte_size: number;
	tags: string[];
	license_clean: boolean;
}

export interface ClockworkPartMeta {
	id: string;
	name_vi?: string;
	name_en?: string;
	summary_vi?: string;
	summary_en?: string;
	dir?: [number, number, number];
}

export interface MangaPlateCapture {
	id: string;
	label: string;
	beauty_path: string;
	depth_path: string;
	width: number;
	height: number;
	created_at: string;
}

export interface AiMeshEntry {
	file_name: string;
	stem: string;
	glb_path: string;
	size_bytes: number;
	concept_path: string | null;
}

export interface MangaPlateExportResult {
	plate: MangaPlateCapture;
	beauty_plate_path: string;
	depth_map_path: string;
	project: ProjectRecord;
}

export interface ChunkPlacementItem {
	id: string;
	label?: string;
	slug_ref?: string;
	slug?: string;
	title?: string;
	glb_path: string;
	x: number;
	y: number;
	z: number;
	rot_y_deg: number;
	scale: number;
}

export interface AmbientAudioZone {
	id: string;
	label: string;
	audio_path: string;
	x: number;
	z: number;
	radius: number;
	volume: number;
}

export interface ChunkSpawnPoint {
	id: string;
	label: string;
	x: number;
	y: number;
	z: number;
	yaw_deg?: number;
}

export interface ChunkVnTrigger {
	id: string;
	label: string;
	episode_slug: string;
	local_episode_path?: string | null;
	x: number;
	y: number;
	z: number;
	radius: number;
}

export interface CinemaCameraKeyframe {
	id: string;
	time_sec: number;
	pos: [number, number, number];
	target: [number, number, number];
	fov_deg: number;
	explode_pct: number;
}

export interface CinemaSubtitleCue {
	id: string;
	start_sec: number;
	end_sec: number;
	text_vi: string;
	text_en: string;
}

export interface ChunkStitchReport {
	slug: string;
	chunk_x: number;
	chunk_z: number;
	grid_resolution: number;
	min_height_m: number;
	max_height_m: number;
	max_seam_error_m: number;
	stitched_neighbors: string[];
	heightmap_png_path: string;
	project: ProjectRecord;
}

export interface ChunkPackResult {
	zip_path: string;
	size_bytes: number;
	max_seam_error_m: number;
	stitched_neighbors: string[];
	project: ProjectRecord;
}

export interface VnCameraRig {
	preset: string;
	fov_deg: number;
	pos: [number, number, number];
	target: [number, number, number];
	weather: string;
	exposure: number;
	source_slug: string | null;
}

export interface VnCharacterCast {
	id: string;
	name_vi: string;
	name_en: string;
	voice_vi: string;
	voice_en: string;
	portrait_path: string | null;
	accent_color: string;
}

export interface VnHotspot {
	id: string;
	x_pct: number;
	y_pct: number;
	label_vi: string;
	label_en: string;
	inspect_vi: string;
	inspect_en: string;
	unlock_tip_id: string | null;
}

export interface VnChoiceOption {
	id: string;
	label_vi: string;
	label_en: string;
	target_node_id: string;
	grant_shard_id: string | null;
}

export interface VnDialogueNode {
	id: string;
	speaker_id: string;
	expression: string;
	text_vi: string;
	text_en: string;
	backdrop_path: string | null;
	voice_vi_path: string | null;
	voice_en_path: string | null;
	bgm_override_path: string | null;
	next_node_id: string | null;
	choices: VnChoiceOption[];
	hotspots: VnHotspot[];
	unlock_tip_ids: string[];
	unlock_shard_id: string | null;
}

export interface VnTipEntry {
	id: string;
	term_vi: string;
	term_en: string;
	body_vi: string;
	body_en: string;
}

export interface VnMemoryShard {
	id: string;
	title_vi: string;
	title_en: string;
	echo_vi: string;
	echo_en: string;
	chapter_hint: number | null;
}

export interface VnEpisodeDocument {
	schema_version: string;
	slug: string;
	title_vi: string;
	title_en: string;
	synopsis_vi: string;
	synopsis_en: string;
	entry_node_id: string;
	bgm_path: string | null;
	default_backdrop_path: string | null;
	camera_rig: VnCameraRig;
	cast: VnCharacterCast[];
	nodes: VnDialogueNode[];
	tips: VnTipEntry[];
	memory_shards: VnMemoryShard[];
	archive_asset_map: Record<string, string>;
}

export interface VnLintIssue {
	severity: 'blocker' | 'warning' | string;
	rule_code: string;
	location: string;
	message: string;
}

export interface VnSaveResult {
	episode: VnEpisodeDocument;
	lint_issues: VnLintIssue[];
	project: ProjectRecord;
}

export interface VnPackResult {
	zip_path: string;
	size_bytes: number;
	bundled_files_count: number;
	lint_issues: VnLintIssue[];
	project: ProjectRecord;
}

export interface ProjectManifest {
	schema_version: string;
	slug: string;
	title: string;
	title_en: string;
	kind: 'clockwork' | 'open_world' | 'vn_episode' | 'cinema' | string;
	planet: 'akunalia' | 'earth' | string;
	region_slug: string;
	era: string;
	era_year: number | null;
	lat: number | null;
	lng: number | null;
	biome: string;
	chunk_x: number;
	chunk_z: number;
	world_size: number;
	cowriter_entity_id: number | null;
	cowriter_key: string;
	unlock_chapter: number;
	description_vi: string;
	description_en: string;
	local_image_path: string | null;
	concept_paths: string[];
	bgm_audio_path: string | null;
	audio_paths: string[];
	manga_plates: MangaPlateCapture[];
	clockwork: {
		parts: ClockworkPartMeta[];
		glb_path: string | null;
		intro_video_path: string | null;
		pack_version: string;
		/** C2: ảnh xem trước Blender 1920×1080 cho thẻ Chờ 2D. */
		preview_render_path?: string | null;
		/** P0: bản cơ khí có animation assemble/idle (glb_path vẫn là bản thật). */
		mechanism_glb_path?: string | null;
		/** P0: video intro riêng của bản cơ khí (không ghi đè intro_video_path của bản thật). */
		mechanism_intro_video_path?: string | null;
	};
	chunks: {
		pack_zip_path: string | null;
		heightmap_path: string | null;
		splat_path?: string | null;
		water_level?: number;
		foliage_density?: number;
		grid_resolution?: number;
		heightmap_values?: number[];
		placements?: ChunkPlacementItem[];
		audio_zones?: AmbientAudioZone[];
		pack_version: string;
		spawn_points: ChunkSpawnPoint[];
		vn_triggers: ChunkVnTrigger[];
	};
	stage_vn: {
		episode_zip_path: string | null;
		episode_json_path?: string | null;
		episode_title: string | null;
	};
	cinema: {
		video_path: string | null;
		thumbnail_path: string | null;
		video_type: string;
		episode_number: number | null;
		duration_sec?: number;
		fps?: number;
		mood?: string;
		vfx_preset?: string;
		vfx_overlay_path?: string | null;
		comfyui_enabled?: boolean;
		comfyui_prompt?: string;
		comfyui_workflow_path?: string | null;
		source_glb_path?: string | null;
		voice_track_path?: string | null;
		bgm_track_path?: string | null;
		mastered_audio_path?: string | null;
		mastered_lufs?: number | null;
		mastered_true_peak_dbtp?: number | null;
		keyframes?: CinemaCameraKeyframe[];
		subtitles?: CinemaSubtitleCue[];
	};
	sync_policy: {
		source_app: string;
		force_draft: boolean;
	};
}

export interface ProjectRecord {
	id: number;
	slug: string;
	title: string;
	kind: string;
	planet: string;
	region_slug: string;
	cowriter_entity_id: number | null;
	chapter_no: number | null;
	folder_path: string;
	manifest_path: string;
	status: string;
	last_synced_at: string | null;
	created_at: string;
	updated_at: string;
	manifest: ProjectManifest;
	saved_path?: string | null;
	manifest_error?: string | null;
}

export interface CreateProjectInput {
	slug: string;
	title: string;
	title_en: string;
	kind: string;
	planet: string;
	region_slug: string;
	era: string;
	era_year: number | null;
	lat: number | null;
	lng: number | null;
	biome: string;
	chunk_x: number;
	chunk_z: number;
	cowriter_entity_id: number | null;
	cowriter_key: string;
	unlock_chapter: number | null;
	description_vi: string;
	description_en: string;
	local_image_path: string | null;
	concept_paths: string[];
	bgm_audio_path?: string | null;
	glb_path?: string | null;
}

export interface VramTelemetry {
	gpu_available: boolean;
	gpu_name: string;
	total_mb: number;
	used_mb: number;
	free_mb: number;
	utilization_pct: number;
	temperature_c: number;
	vram_budget_mb: number;
	within_16gb_budget: boolean;
	/** B2: VRAM của riêng cây tiến trình Akunarch (PDH, LUID GPU rời). */
	app_used_mb?: number;
	webview_used_mb?: number;
	worker_used_mb?: number;
	/** Windows & app khác = used_mb - app_used_mb. */
	other_system_mb?: number;
	app_vram_available?: boolean;
}

export interface ToolProbeItem {
	id: string;
	label: string;
	path_or_url: string;
	available: boolean;
	stage_note: string;
}

export interface HardwareStackReport {
	vram: VramTelemetry;
	tools: ToolProbeItem[];
	active_mutex_locked: boolean;
	queued_count: number;
	running_count: number;
	remote_mutex_locked?: boolean;
	remote_queued_count?: number;
	remote_running_count?: number;
}

export interface ComfyCloudConfig {
	target: 'local' | 'remote' | string;
	remote_url: string;
	has_token: boolean;
	token_preview: string;
	auto_shutdown: boolean;
	/** Đợt 2: 'ssh' (tự động qua colab_ssh_bridge.py) hoặc 'manual' (dán tay URL#Token dự phòng). */
	connect_mode?: 'ssh' | 'manual' | string;
	gpus?: string[];
	budget_cu?: number;
	keep_alive_min?: number;
	require_drive?: boolean;
	drive_consent_timeout_min?: number;
	python_path?: string;
}

export interface SaveComfyCloudConfigInput {
	connection_input?: string | null;
	target?: 'local' | 'remote' | null;
	remote_url?: string | null;
	token?: string | null;
	auto_shutdown?: boolean | null;
	connect_mode?: 'ssh' | 'manual' | null;
	gpus?: string[] | null;
	budget_cu?: number | null;
	keep_alive_min?: number | null;
	require_drive?: boolean | null;
	drive_consent_timeout_min?: number | null;
	python_path?: string | null;
}

export interface CloudEstimate {
	bundle_mode: string;
	bundle_label: string;
	trellis_parts: number;
	ktx2_files: number;
	gpu: string;
	rate_cu_h: number;
	load_min: number;
	run_min: number;
	total_min: number;
	cu: number;
	measured: boolean;
	note: string;
}

export interface CloudPushItem {
	kind: 'trellis' | 'ktx2' | string;
	job_id: number | null;
	path: string;
	label: string;
	size_mb: number | null;
	ok: boolean;
	issue: string | null;
}

export interface CloudPushPreview {
	items: CloudPushItem[];
	estimate: CloudEstimate;
	budget_cu: number;
	balance_cu: number | null;
	connect_mode: string;
	warm_reuse: boolean;
	lock_owner_other: string | null;
	can_push: boolean;
	block_reason: string | null;
}

export interface CloudPushRequest {
	job_ids?: number[];
	ktx2_paths?: string[];
	skip_drive_once?: boolean;
	dry_run?: boolean;
}

export interface Ktx2ItemStatus {
	path: string;
	name: string;
	status: 'queued' | 'uploading' | 'compressing' | 'done' | 'failed' | string;
	message: string;
	bytes_before: number | null;
	bytes_after: number | null;
}

export interface CloudProgress {
	active: boolean;
	step: string;
	message: string;
	connect_mode: string;
	bundle_mode: string | null;
	accelerator: string | null;
	rate_cu_h: number;
	gpu_started_unix: number | null;
	provisional_cu: number;
	budget_cu: number;
	done_gib: number | null;
	total_gib: number | null;
	backoff_wait_s: number | null;
	backoff_attempt: number | null;
	backoff_until_unix: number | null;
	tried_gpus: string[];
	drive_consent_url: string | null;
	drive_deadline_unix: number | null;
	keep_alive_until_unix: number | null;
	outbox_day_dir: string | null;
	cu_spent: number | null;
	remaining_sessions: number | null;
	lock_owner: string | null;
	action_required: 'no_gpu' | 'drive_consent_timeout' | 'budget_exceeded' | 'locked' | string | null;
	error_code: string | null;
	approved_job_ids: number[];
	last_job_ids: number[];
	last_ktx2_paths: string[];
	ktx2_items: Ktx2ItemStatus[];
}

export interface CloudSharedLock {
	owner: string;
	pid: number;
	mode: string;
	started_at: string | null;
	alive: boolean;
	held_by_other_app: boolean;
}

export interface CloudAccountStatus {
	ok: boolean;
	python_ok: boolean;
	python_path: string;
	bridge_script_ok: boolean;
	balance_cu: number | null;
	rate_cu_h: number;
	sessions_count: number;
	usage_cached: boolean;
	lock: CloudSharedLock | null;
	error: string | null;
	checked_at_unix: number;
}

export interface CloudStopResult {
	ok: boolean;
	message: string;
}

export interface Ktx2Candidate {
	path: string;
	rel_path: string;
	size_mb: number;
	uses_ktx2: boolean | null;
	has_master: boolean;
}

export interface CloudReviewResult {
	job: GpuJobRow;
	part_path: string;
	archived_previous: string | null;
}

export interface ComfyCloudProbeResult {
	reachable: boolean;
	authenticated: boolean;
	target: string;
	base_url: string;
	mode: string;
	message: string;
}

export interface ComfyCloudShutdownResult {
	ok: boolean;
	status: string;
	reason: string;
	message: string;
}

export interface GpuJobRow {
	id: number;
	project_id: number | null;
	worker_kind: string;
	payload: Record<string, unknown>;
	status: string;
	progress_pct: number;
	vram_peak_mb: number;
	output_path: string;
	error_log: string;
	created_at: string;
	updated_at: string;
}

export interface VramReleaseResult {
	comfyui_reachable: boolean;
	unloaded_models: boolean;
	message: string;
	vram_after: VramTelemetry;
}

export interface QaFinding {
	severity: 'blocker' | 'warning' | 'pass' | string;
	rule_code: string;
	message: string;
}

export interface QaAuditReport {
	slug: string;
	passed: boolean;
	draft_first_enforced: boolean;
	findings: QaFinding[];
	payload_preview: Record<string, unknown>;
}

export interface SelorsonConnectionConfig {
	base_url: string;
	has_token: boolean;
	token_preview: string;
}

export interface SyncLogRow {
	id: number;
	project_id: number | null;
	target_url: string;
	payload_summary: Record<string, unknown>;
	response: Record<string, unknown>;
	created_at: string;
}

export interface StudioBootstrapPayload {
	db_path: string;
	projects_root: string;
	projects: ProjectRecord[];
	asset_library: AssetLibraryRow[];
	hardware: HardwareStackReport;
	comfy_cloud_config?: ComfyCloudConfig;
	selorson_config: SelorsonConnectionConfig;
	sync_logs: SyncLogRow[];
}

// Xưởng Thế Giới Mở: gói ô `world/chunks/akunalia_world.json` (bin/scripts/world/export_chunks.py)
export interface WorldAtlasChunk {
	slug: string;
	title: string;
	chunk_x: number;
	chunk_z: number;
	water_level: number;
	grid_resolution: number;
	heightmap_values: number[];
	placements: ChunkPlacementItem[];
	spawn_points: ChunkSpawnPoint[];
	land_ratio: number;
}

/** Khung bay: [x, y, z, nhìnX, nhìnY, nhìnZ] toạ độ Three.js thế giới (ô [0,0] ở tâm). */
export interface WorldTour {
	id: string;
	name: string;
	fps: number;
	fov_deg: number;
	frames: number[][];
}

export interface WorldAtlas {
	schema: string;
	planet: string;
	chunk_size_m: number;
	grid_resolution: number;
	chunk_range: [number, number];
	chunks: WorldAtlasChunk[];
	tours: WorldTour[];
}

export interface WorldImportReport {
	chunks_total: number;
	created: string[];
	updated: string[];
	skipped: string[];
}

// ---------------- Flycam 3D (Đợt 4) ----------------
export interface FlycamSceneItem {
	id: string;
	name: string;
	aliases: string[];
	kind: string;
	center: [number, number, number];
	box: { c: [number, number]; half: [number, number]; rot_deg: number; z0: number; z1: number };
	front: [number, number] | null;
	obstacle: boolean;
	subject: boolean;
}

export interface FlycamScene {
	schema: string;
	scope: string;
	glb?: string;
	ground: { type: 'heightmap' | 'plane'; z?: number };
	items: FlycamSceneItem[];
	clips: { name: string; duration_s: number }[];
	depth: { near: number; far: number };
	defaults: { min_agl: number; min_gap: number; scale_m: number };
	extent: { min: [number, number, number]; max: [number, number, number] };
}

export interface FlycamViolation {
	rule: string;
	hard: boolean;
	f0: number;
	f1: number;
	t0: number;
	t1: number;
	msg: string;
	pin: number | null;
}

export interface FlycamFrame {
	pos: number[];
	look: number[];
	fov_deg: number;
	lens_mm?: number;
	roll_deg?: number;
}

export interface FlycamWaypoint {
	pos: number[] | { tube_s: number; h?: number };
	u?: number;
	pin?: number | null;
	[k: string]: unknown;
}

export interface FlycamOrder {
	recipe: string;
	subject: string | string[];
	duration_sec: number;
	params?: Record<string, number>;
	pins?: { u: number; pos: number[] }[];
	title?: string;
	intent?: string;
	notes?: string[];
}

export interface FlycamResult {
	id?: string;
	name?: string;
	prompt?: string;
	error?: string;
	duration_sec: number;
	fps: number;
	scope?: string;
	waypoints: FlycamWaypoint[];
	frames: FlycamFrame[];
	three_frames: FlycamFrame[];
	violations: FlycamViolation[];
	report: Record<string, number | number[] | null>;
	order?: FlycamOrder;
	recipe?: { id: string; name_vi: string; feel_vi: string; candidate: number };
	subjects?: { id: string; name: string }[];
	ai?: { cli?: string; model?: string; effort?: string };
	[k: string]: unknown;
}

export interface FlycamSolveResponse {
	scope: string;
	results: FlycamResult[];
	saved: string[];
}

export interface FlycamListItem {
	id: string;
	name: string;
	duration_sec: number | null;
	recipe: string | null;
	recipe_name: string | null;
	prompt: string;
	updated_at: string | null;
	frames: number;
	hard_violations: number | null;
	has_order: boolean;
}

export interface FlycamAiStatus {
	status: {
		claude: { installed: boolean; logged_in: boolean; version?: string | null };
		agy: { installed: boolean; logged_in: boolean; models: { value: string; label: string }[]; auth_state: string };
		codex: { installed: boolean; path?: string | null };
		busy: boolean;
	};
	claude_models: { value: string; label: string }[];
	effort_levels: string[];
	default: { cli: string; model: string; effort: string };
}

export interface FlycamAiPlanRequest {
	scope: string;
	text: string;
	seconds: number;
	cli: string;
	model: string;
	effort: string;
	current?: { order: FlycamOrder; pins: { u: number; pos: number[] }[] } | null;
}

export interface FlycamAiPlanResponse {
	scope: string;
	results: FlycamResult[];
	options: FlycamOrder[];
	ai: { cli: string; provider_used: string; fallback: boolean; model: string; effort: string; seconds_total: number; seconds_first_ai: number; asked_again: boolean; first_violations: string[] };
}

export interface FlycamExportReport {
	dir: string;
	frames_expected: number;
	beauty_frames: number | null;
	depth_frames: number | null;
	seconds: number;
	filmforge_dir: string | null;
}


// ---------------- Kho cảnh (Đợt 5–6) — khớp scene_library.rs ----------------
export type SceneKind = 'clip' | 'still' | 'manga' | 'voice' | 'bgm' | 'model3d' | 'overlay';
export type ReviewStatus = 'nhap' | 'duyet' | 'khoa';

export interface SceneItem {
	id: string;
	kind: SceneKind;
	file_path: string;
	title: string;
	chapter: number | null;
	characters: string[];
	tags: string[];
	duration_sec: number | null;
	source_app: string;
	status: ReviewStatus;
	byte_size: number;
	sha256: string;
	created_at: string;
	updated_at: string;
}

export interface SceneFilter {
	kind?: SceneKind | null;
	chapter?: number | null;
	character?: string | null;
	status?: ReviewStatus | null;
}

export interface SceneImportInput {
	kind: SceneKind;
	title?: string | null;
	chapter?: number | null;
	characters?: string[];
	tags?: string[];
	duration_sec?: number | null;
	source_app?: string | null;
}

export interface SceneMetaPatch {
	title?: string | null;
	chapter?: number | null;
	/** chapter null = giữ nguyên; muốn bỏ trống chương thì bật cờ này */
	clear_chapter?: boolean;
	characters?: string[] | null;
	tags?: string[] | null;
}

export interface ImportInboxReport {
	imported: SceneItem[];
	rejected: { dir: string; reason: string }[];
}

// ---------------- VN v2 (Đợt 5) — khớp vn_v2.rs / vn_lint.rs / vn_pack.rs ----------------
export interface VnCastMember {
	id: string;
	name_vi: string;
	name_en: string;
	color_hex: string;
	model_scene_id: string | null;
	voice_profile_id: string | null;
	/** Xoay quanh trục Y (độ) để mô hình nhìn ra khán giả; Tripo Pha = -90 */
	model_yaw_deg: number;
}

export interface VnMilestone {
	id: string;
	order: number;
	summary_vi: string;
	timeline: number;
}

export interface VnChapterCanon {
	chapter: number;
	milestones: VnMilestone[];
}

export interface VnRoute {
	id: string;
	title_vi: string;
	episode_slugs: string[];
}

export interface VnSeries {
	schema_version: string;
	slug: string;
	title_vi: string;
	title_en: string;
	cast: VnCastMember[];
	canon: VnChapterCanon[];
	routes: VnRoute[];
}

export type VnSceneKind = 'clip' | 'stage3d' | 'manga';
export type VnSlot = 'left' | 'center' | 'right';
export type VnTransition = 'none' | 'fade' | 'slide' | 'shake' | 'flash';

export interface VnStageActor {
	cast_id: string;
	slot: VnSlot;
	pose: string;
	expression: string;
	hologram: boolean;
}

export interface VnScene {
	kind: VnSceneKind;
	asset: { scene_id: string | null; legacy_path: string | null };
	stage: VnStageActor[];
	transition: VnTransition;
}

export interface VnChoiceV2 {
	id: string;
	label_vi: string;
	label_en: string;
	target_node_id: string;
	effects: { var: string; delta: number }[];
	require: { var: string; op: 'gte' | 'lte' | 'eq'; value: number } | null;
	grant_shard_id: string | null;
}

export interface VnEnding {
	kind: 'true_end' | 'bad_end';
	title_vi: string;
}

export interface VnNodeV2 {
	id: string;
	status: ReviewStatus;
	speaker_id: string;
	expression: string;
	text_vi: string;
	text_en: string;
	milestone_id: string | null;
	scene: VnScene;
	voice_scene_id: string | null;
	voice_text_hash: string | null;
	legacy_voice_path: string | null;
	next_node_id: string | null;
	choices: VnChoiceV2[];
	hotspots: VnHotspot[];
	unlock_tip_ids: string[];
	unlock_shard_id: string | null;
	ending: VnEnding | null;
}

export interface VnEpisodeV2 {
	schema_version: string;
	slug: string;
	series_slug: string;
	route_id: string;
	chapter: number;
	title_vi: string;
	title_en: string;
	synopsis_vi: string;
	synopsis_en: string;
	entry_node_id: string;
	vars: { id: string; label_vi: string; initial: number }[];
	bgm_scene_id: string | null;
	nodes: VnNodeV2[];
	tips: VnTipEntry[];
	memory_shards: VnMemoryShard[];
}

export interface VnLintIssueV2 {
	code: string;
	severity: 'error' | 'warning';
	node_id: string | null;
	message_vi: string;
}

export interface VnStreamed {
	scene_id: string;
	sha256: string;
	byte_size: number;
	kind: SceneKind;
	file_path: string;
}

export interface VnPackV2Result {
	zip_path: string;
	size_bytes: number;
	streamed: VnStreamed[];
	warnings: string[];
}

// ---------------- Phòng giọng (Đợt 5 · GĐ3) — khớp voice_room.rs ----------------
export interface VoiceParams {
	speed: number;
	seed: number;
	/** Tham số khác của OmniVoice `generate()`: num_step, guidance_scale, instruct… */
	extra: Record<string, unknown>;
}

export interface VoiceProfile {
	id: string;
	cast_id: string;
	/** Mục Kho cảnh loại `voice`: giọng mẫu */
	ref_scene_id: string;
	ref_text: string;
	params: VoiceParams;
	status: ReviewStatus;
}
