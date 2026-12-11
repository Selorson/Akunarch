use crate::cloud_bridge::{CloudLaneState, ALLOWED_CLOUD_GPUS, CLOUD_WATCHDOG_IDLE_MIN};
use crate::db::{akunarch_data_dir, akunarch_db_path, get_setting, open_akunarch_db_at, set_setting};
use chrono::Utc;
use rusqlite::{params, Connection};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::fmt;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::Arc;
use tokio::sync::{Mutex, Notify};

const CANCELLED_SENTINEL: &str = "__AKUNARCH_JOB_CANCELLED__";

/// VRAM trống tối thiểu (MB) để bắt đầu job GPU nặng; thấp hơn nghĩa là tiến trình ngoài đang giữ card dù `/queue` rỗng.
const MIN_FREE_VRAM_MB_FOR_HEAVY_JOB: i64 = 4096;

/// Giữ job nặng vì thiếu VRAM tối đa chừng này, hết hạn thì chạy tiếp (fail-open) để không chờ vô hạn.
const VRAM_HOLD_MAX: std::time::Duration = std::time::Duration::from_secs(10 * 60);

/// Đọc stdout CSV của `nvidia-smi --query-gpu=memory.free ...`; tiêm được để test không gọi nvidia-smi thật.
pub type FreeVramReader = Arc<
    dyn Fn() -> std::pin::Pin<Box<dyn std::future::Future<Output = Result<String, String>> + Send>>
        + Send
        + Sync,
>;

pub fn nvidia_smi_free_vram_reader() -> FreeVramReader {
    Arc::new(|| {
        Box::pin(async {
            let mut cmd = tokio::process::Command::new("nvidia-smi");
            cmd.args(["--query-gpu=memory.free", "--format=csv,noheader,nounits"]);
            cmd.kill_on_drop(true);
            #[cfg(windows)]
            {
                const CREATE_NO_WINDOW: u32 = 0x0800_0000;
                cmd.creation_flags(CREATE_NO_WINDOW);
            }
            let out = tokio::time::timeout(std::time::Duration::from_millis(2000), cmd.output())
                .await
                .map_err(|_| "nvidia-smi quá 2s".to_string())?
                .map_err(|e| format!("không chạy được nvidia-smi: {e}"))?;
            if !out.status.success() {
                return Err(format!("nvidia-smi thoát với {}", out.status));
            }
            Ok(String::from_utf8_lossy(&out.stdout).to_string())
        })
    })
}

/// Parse `memory.free` (MB, mỗi GPU một dòng); nhiều GPU lấy card trống nhất. Không đọc được số nào -> `None`.
pub fn parse_free_vram_mb(csv: &str) -> Option<i64> {
    csv.lines().filter_map(|l| l.trim().parse::<i64>().ok()).max()
}

/// `Some(lý do chờ)` khi VRAM trống < `required_mb`. Không đọc được nvidia-smi thì fail-open (ghi log, không chặn job).
async fn low_vram_hold_reason(required_mb: i64, reader: &FreeVramReader) -> Option<String> {
    let csv = match reader().await {
        Ok(c) => c,
        Err(e) => {
            eprintln!("[gpu_queue] bỏ qua kiểm VRAM trống (fail-open): {e}");
            return None;
        }
    };
    let Some(free_mb) = parse_free_vram_mb(&csv) else {
        eprintln!("[gpu_queue] bỏ qua kiểm VRAM trống (fail-open), nvidia-smi trả: {:?}", csv.trim());
        return None;
    };
    (free_mb < required_mb).then(|| {
        format!(
            "Chờ: VRAM trống chỉ còn {free_mb} MB (cần ≥ {required_mb} MB); có ứng dụng khác đang giữ card, giải phóng thì job tự chạy."
        )
    })
}

/// Gộp cảnh báo của job đã hoàn tất thành `error_log` (rỗng nếu không có).
fn format_job_warnings(warnings: &[String]) -> String {
    if warnings.is_empty() {
        String::new()
    } else {
        format!("Cảnh báo: {}", warnings.join(" | "))
    }
}

fn is_heavy_gpu_worker(worker_kind: &str) -> bool {
    matches!(worker_kind, "comfyui" | "worldgen" | "hunyuan3d" | "blender" | "tts")
}

#[derive(Clone, Default)]
struct WorkerCancelToken {
    notify: Arc<Notify>,
    cancelled: Arc<AtomicBool>,
    personal_comfyui_url: String,
    personal_lock_path: Option<PathBuf>,
    filmforge_comfyui_url: String,
    /// Cảnh báo không làm hỏng job (vd. ComfyUI không ra video, lùi về bản Blender); ghi vào `error_log` khi job xong.
    warnings: Arc<std::sync::Mutex<Vec<String>>>,
}

impl WorkerCancelToken {
    fn warn(&self, msg: String) {
        eprintln!("[gpu_queue] {msg}");
        self.warnings.lock().unwrap_or_else(|e| e.into_inner()).push(msg);
    }

    fn is_cancelled(&self) -> bool {
        self.cancelled.load(Ordering::SeqCst)
    }
}

fn open_db_with_retry(db_path: &Path) -> Result<Connection, String> {
    let mut last_err = String::new();
    for attempt in 0..3 {
        match open_akunarch_db_at(db_path) {
            Ok(conn) => return Ok(conn),
            Err(e) => {
                last_err = e;
                if attempt < 2 {
                    std::thread::sleep(std::time::Duration::from_millis(120 * (attempt + 1)));
                }
            }
        }
    }
    Err(last_err)
}

fn personal_comfyui_lock_active(lock_path: Option<&Path>) -> bool {
    let Some(lp) = lock_path else {
        return false;
    };
    if !lp.is_file() {
        return false;
    }
    let Ok(raw) = std::fs::read_to_string(lp) else {
        return false;
    };
    let Ok(val) = serde_json::from_str::<Value>(&raw) else {
        let _ = std::fs::remove_file(lp);
        return false;
    };
    let Some(pid) = val.get("pid").and_then(Value::as_u64).map(|v| v as u32) else {
        let _ = std::fs::remove_file(lp);
        return false;
    };
    if let Some(live) = crate::child_procs::process_identity(pid) {
        let rec_exe = val
            .get("exe")
            .and_then(Value::as_str)
            .map(str::trim)
            .unwrap_or("");
        if !rec_exe.is_empty() {
            if rec_exe.eq_ignore_ascii_case(live.exe.trim()) {
                return true;
            }
            let _ = std::fs::remove_file(lp);
            return false;
        }
        let exe_lower = live.exe.to_ascii_lowercase();
        if exe_lower.contains("powershell")
            || exe_lower.contains("pwsh")
            || exe_lower.contains("python")
            || exe_lower.contains("cmd")
        {
            return true;
        }
    }
    // PID trong lockfile đã thoát → dọn lockfile mồ côi
    let _ = std::fs::remove_file(lp);
    false
}

async fn personal_comfyui_busy_raw(base_url: &str, lock_path: Option<&Path>) -> bool {
    if personal_comfyui_lock_active(lock_path) {
        return true;
    }
    comfyui_queue_alive(base_url).await
}

async fn external_comfyui_busy_reason(
    personal_url: &str,
    personal_lock_path: Option<&Path>,
    filmforge_url: &str,
) -> Option<&'static str> {
    if personal_comfyui_busy_raw(personal_url, personal_lock_path).await {
        return Some(
            "Chờ: ComfyUI riêng của anh đang bật (cổng 8189); đóng cửa sổ đó thì job tự chạy.",
        );
    }
    if comfyui_queue_has_active_work(filmforge_url).await {
        return Some(
            "Chờ: ComfyUI của FilmForge (cổng 8188) đang có tác vụ trong /queue; chạy xong thì job tự chạy.",
        );
    }
    None
}

async fn wait_if_personal_comfyui_busy(cancel: &WorkerCancelToken) -> Result<(), String> {
    if cancel.personal_comfyui_url.trim().is_empty() && cancel.filmforge_comfyui_url.trim().is_empty()
    {
        return Ok(());
    }
    while external_comfyui_busy_reason(
        &cancel.personal_comfyui_url,
        cancel.personal_lock_path.as_deref(),
        &cancel.filmforge_comfyui_url,
    )
    .await
    .is_some()
    {
        if cancel.is_cancelled() {
            return Err(CANCELLED_SENTINEL.to_string());
        }
        tokio::select! {
            _ = cancel.notify.notified() => {
                if cancel.is_cancelled() {
                    return Err(CANCELLED_SENTINEL.to_string());
                }
            }
            _ = tokio::time::sleep(std::time::Duration::from_secs(3)) => {}
        }
    }
    Ok(())
}

/// ComfyUI nội bộ của Akunarch (`E:\Akunarch\repos\ComfyUI`) chạy cổng riêng 8187 (tách khỏi FilmForge :8188 và ComfyUI riêng :8189).
pub const INTERNAL_COMFYUI_URL: &str = "http://127.0.0.1:8187";
/// ComfyUI riêng của anh (`D:\ComfyUI-Rieng`, mở bằng lối tắt Desktop "ComfyUI riêng").
pub const PERSONAL_COMFYUI_URL: &str = "http://127.0.0.1:8189";
/// ComfyUI của FilmForge (`D:\ComfyUI-Rieng`, cổng 8188) — kiểm tra `/queue` trước khi chạy GPU hoặc gọi `/free`.
pub const FILMFORGE_COMFYUI_URL: &str = "http://127.0.0.1:8188";

pub const VALID_WORKER_KINDS: &[&str] = &[
    "blender",
    "comfyui",
    "worldgen",
    "hunyuan3d",
    "tts",
    "materialcraft",
    "effectcraft",
    "filmcraft",
    "toneforge",
];

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VramTelemetry {
    pub gpu_available: bool,
    pub gpu_name: String,
    pub total_mb: i64,
    pub used_mb: i64,
    pub free_mb: i64,
    pub utilization_pct: i64,
    pub temperature_c: i64,
    pub vram_budget_mb: i64,
    pub within_16gb_budget: bool,
    /// Kế hoạch VRAM v2 · B2: VRAM của riêng cây tiến trình Akunarch (PDH, LUID GPU rời).
    #[serde(default)]
    pub app_used_mb: i64,
    #[serde(default)]
    pub webview_used_mb: i64,
    #[serde(default)]
    pub worker_used_mb: i64,
    /// `used_mb - app_used_mb` (Windows + app khác), không âm.
    #[serde(default)]
    pub other_system_mb: i64,
    #[serde(default)]
    pub app_vram_available: bool,
}

/// Gắn số đo PDH của app vào số đo `nvidia-smi` toàn máy.
pub fn merge_app_vram(mut t: VramTelemetry, s: &crate::vram_win32::AppVramSample) -> VramTelemetry {
    t.app_vram_available = s.available;
    t.app_used_mb = if s.available { s.app_mb } else { 0 };
    t.webview_used_mb = if s.available { s.webview_mb } else { 0 };
    t.worker_used_mb = if s.available { s.worker_mb } else { 0 };
    t.other_system_mb = (t.used_mb - t.app_used_mb).max(0);
    t
}

/// `nvidia-smi` toàn máy + PDH riêng app, đọc song song.
pub async fn probe_vram_with_app() -> VramTelemetry {
    let (t, s) = tokio::join!(probe_nvidia_vram_async(), crate::vram_win32::sample_app_vram_async());
    merge_app_vram(t, &s)
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ToolProbeItem {
    pub id: String,
    pub label: String,
    pub path_or_url: String,
    pub available: bool,
    pub stage_note: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HardwareStackReport {
    pub vram: VramTelemetry,
    pub tools: Vec<ToolProbeItem>,
    pub active_mutex_locked: bool,
    pub queued_count: i64,
    pub running_count: i64,
    #[serde(default)]
    pub remote_mutex_locked: bool,
    #[serde(default)]
    pub remote_queued_count: i64,
    #[serde(default)]
    pub remote_running_count: i64,
}

pub const DEFAULT_COMFY_TARGET: &str = "local";
pub const REDACTED_COMFY_TOKEN_PLACEHOLDER: &str = "__AKUNARCH_SAVED_TOKEN__";
pub const MIN_REMOTE_TOKEN_LEN: usize = 32;
pub const MAX_REMOTE_TOKEN_LEN: usize = 512;
pub const SELORSON_USER_AGENT: &str = "Selorson-Studio/1.0";

const SETTING_COMFY_TARGET: &str = "comfy_target";
const SETTING_COMFY_REMOTE_URL: &str = "comfy_remote_url";
const SETTING_COMFY_REMOTE_TOKEN: &str = "comfy_remote_token";
const SETTING_COMFY_REMOTE_AUTO_SHUTDOWN: &str = "comfy_remote_auto_shutdown";
const SETTING_CLOUD_CONNECT_MODE: &str = "cloud_connect_mode";
const SETTING_CLOUD_GPUS: &str = "cloud_gpus";
const SETTING_CLOUD_BUDGET_CU: &str = "cloud_budget_cu";
const SETTING_CLOUD_KEEP_ALIVE_MIN: &str = "cloud_keep_alive_min";
const SETTING_CLOUD_REQUIRE_DRIVE: &str = "cloud_require_drive";
const SETTING_CLOUD_DRIVE_TIMEOUT_MIN: &str = "cloud_drive_consent_timeout_min";
const SETTING_CLOUD_PYTHON_PATH: &str = "cloud_python_path";
pub const DEFAULT_CLOUD_BUDGET_CU: f64 = 2.0;
pub const DEFAULT_DRIVE_CONSENT_TIMEOUT_MIN: u32 = 5;

fn default_comfy_target_str() -> String {
    DEFAULT_COMFY_TARGET.to_string()
}

fn default_true_bool() -> bool {
    true
}

fn default_cloud_connect_mode() -> String {
    "ssh".to_string()
}

fn default_cloud_gpus() -> Vec<String> {
    vec!["L4".to_string(), "G4".to_string()]
}

fn default_cloud_budget_cu() -> f64 {
    DEFAULT_CLOUD_BUDGET_CU
}

fn default_drive_consent_timeout_min() -> u32 {
    DEFAULT_DRIVE_CONSENT_TIMEOUT_MIN
}

/// Card mây anh cho phép theo thứ tự; không tự nâng card ngoài danh sách (bỏ T4 15 GB).
pub fn normalize_cloud_gpus(raw: &[String]) -> Result<Vec<String>, String> {
    let mut out: Vec<String> = Vec::new();
    for g in raw {
        let u = g.trim().to_ascii_uppercase();
        if u.is_empty() {
            continue;
        }
        if !ALLOWED_CLOUD_GPUS.contains(&u.as_str()) {
            return Err(format!("Card mây '{u}' không nằm trong danh sách cho phép (L4, G4, A100, H100)."));
        }
        if !out.contains(&u) {
            out.push(u);
        }
    }
    if out.is_empty() {
        return Err("Cần chọn ít nhất 1 card mây được phép.".to_string());
    }
    Ok(out)
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct ComfyCloudConfig {
    #[serde(default = "default_comfy_target_str")]
    pub target: String,
    #[serde(default)]
    pub remote_url: String,
    #[serde(default)]
    pub has_token: bool,
    #[serde(default)]
    pub token_preview: String,
    #[serde(default = "default_true_bool")]
    pub auto_shutdown: bool,
    /// Đợt 2: `ssh` (mặc định, tự gọi colab_ssh_bridge.py) hoặc `manual` (dán tay URL#Token dự phòng).
    #[serde(default = "default_cloud_connect_mode")]
    pub connect_mode: String,
    #[serde(default = "default_cloud_gpus")]
    pub gpus: Vec<String>,
    /// Trần chi mỗi lượt đẩy (CU); vượt thì dừng & hỏi anh.
    #[serde(default = "default_cloud_budget_cu")]
    pub budget_cu: f64,
    /// Giữ máy chờ duyệt (phút, 0 = trả máy ngay khi xong); phải nhỏ hơn hạn tự tắt trên mây.
    #[serde(default)]
    pub keep_alive_min: u32,
    #[serde(default = "default_true_bool")]
    pub require_drive: bool,
    #[serde(default = "default_drive_consent_timeout_min")]
    pub drive_consent_timeout_min: u32,
    /// Để trống = tự dò Python của google-colab-cli.
    #[serde(default)]
    pub python_path: String,
}

impl Default for ComfyCloudConfig {
    fn default() -> Self {
        Self {
            target: DEFAULT_COMFY_TARGET.to_string(),
            remote_url: String::new(),
            has_token: false,
            token_preview: String::new(),
            auto_shutdown: true,
            connect_mode: default_cloud_connect_mode(),
            gpus: default_cloud_gpus(),
            budget_cu: DEFAULT_CLOUD_BUDGET_CU,
            keep_alive_min: 0,
            require_drive: true,
            drive_consent_timeout_min: DEFAULT_DRIVE_CONSENT_TIMEOUT_MIN,
            python_path: String::new(),
        }
    }
}

#[derive(Clone, Serialize, Deserialize, Default)]
pub struct SaveComfyCloudConfigInput {
    #[serde(default)]
    pub connection_input: Option<String>,
    #[serde(default)]
    pub target: Option<String>,
    #[serde(default)]
    pub remote_url: Option<String>,
    #[serde(default)]
    pub token: Option<String>,
    #[serde(default)]
    pub auto_shutdown: Option<bool>,
    #[serde(default)]
    pub connect_mode: Option<String>,
    #[serde(default)]
    pub gpus: Option<Vec<String>>,
    #[serde(default)]
    pub budget_cu: Option<f64>,
    #[serde(default)]
    pub keep_alive_min: Option<u32>,
    #[serde(default)]
    pub require_drive: Option<bool>,
    #[serde(default)]
    pub drive_consent_timeout_min: Option<u32>,
    #[serde(default)]
    pub python_path: Option<String>,
}

impl fmt::Debug for SaveComfyCloudConfigInput {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("SaveComfyCloudConfigInput")
            .field("connection_input", &self.connection_input.as_ref().map(|_| "[REDACTED]"))
            .field("target", &self.target)
            .field("remote_url", &self.remote_url)
            .field("token", &self.token.as_ref().map(|_| "[REDACTED]"))
            .field("auto_shutdown", &self.auto_shutdown)
            .field("connect_mode", &self.connect_mode)
            .field("gpus", &self.gpus)
            .field("budget_cu", &self.budget_cu)
            .field("keep_alive_min", &self.keep_alive_min)
            .field("require_drive", &self.require_drive)
            .field("drive_consent_timeout_min", &self.drive_consent_timeout_min)
            .field("python_path", &self.python_path)
            .finish()
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ComfyCloudProbeResult {
    pub reachable: bool,
    pub authenticated: bool,
    pub target: String,
    pub base_url: String,
    pub mode: String,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ComfyCloudShutdownResult {
    pub ok: bool,
    pub status: String,
    pub reason: String,
    pub message: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ParsedRemoteComfyUrl {
    pub base_url: String,
    pub display_url: String,
    pub host: String,
    pub port: u16,
    pub is_local: bool,
    pub is_trycloudflare: bool,
}

#[derive(Clone, PartialEq, Eq)]
pub struct ResolvedRemoteEndpoint {
    pub parsed: ParsedRemoteComfyUrl,
    pub bearer_token: Option<String>,
    pub auto_shutdown: bool,
}

impl fmt::Debug for ResolvedRemoteEndpoint {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("ResolvedRemoteEndpoint")
            .field("parsed", &self.parsed)
            .field("bearer_token", &self.bearer_token.as_ref().map(|_| "[REDACTED]"))
            .field("auto_shutdown", &self.auto_shutdown)
            .finish()
    }
}

fn strip_matching_quotes(raw: &str) -> &str {
    let s = raw.trim();
    if s.len() >= 2 {
        let bytes = s.as_bytes();
        let (first, last) = (bytes[0], bytes[bytes.len() - 1]);
        if (first == b'"' && last == b'"')
            || (first == b'\'' && last == b'\'')
            || (first == b'`' && last == b'`')
        {
            return s[1..s.len() - 1].trim();
        }
    }
    s
}

/// Tách chuỗi kết nối 1 chạm `https://<slug>.trycloudflare.com#<64-hex-token>` thành `(clean_url, Option<token>)`.
pub fn split_comfy_connection_input(raw: &str) -> (String, Option<String>) {
    let unquoted = strip_matching_quotes(raw);
    match unquoted.split_once('#') {
        Some((lhs, rhs)) => {
            let clean_url = lhs.trim().trim_end_matches('/').to_string();
            let mut tok = strip_matching_quotes(rhs);
            if let Some(rest) = tok
                .strip_prefix("Bearer ")
                .or_else(|| tok.strip_prefix("bearer "))
            {
                tok = rest.trim();
            }
            let opt_tok = (!tok.is_empty()).then(|| tok.to_string());
            (clean_url, opt_tok)
        }
        None => (unquoted.trim().trim_end_matches('/').to_string(), None),
    }
}

pub fn is_trycloudflare_host(host: &str) -> bool {
    let h = host.trim().to_ascii_lowercase();
    h == "trycloudflare.com" || h.ends_with(".trycloudflare.com")
}

fn looks_like_bare_token(s: &str) -> bool {
    let lower = s.to_ascii_lowercase();
    if lower.starts_with("bearer ") {
        return true;
    }
    s.len() >= 24
        && !s.contains("://")
        && !s.contains('.')
        && !s.contains('/')
        && !s.contains(':')
        && !s.chars().any(char::is_whitespace)
}

pub fn validate_remote_comfy_token(token: &str) -> Result<(), String> {
    let t = token.trim();
    if t.is_empty() {
        return Ok(());
    }
    if t.len() < MIN_REMOTE_TOKEN_LEN || t.len() > MAX_REMOTE_TOKEN_LEN {
        return Err(format!(
            "Khóa bảo mật Bearer Token không hợp lệ (cần từ {MIN_REMOTE_TOKEN_LEN} đến {MAX_REMOTE_TOKEN_LEN} ký tự — hãy bấm nút Chép dòng kết nối trên Colab rồi dán lại)."
        ));
    }
    if !t.bytes().all(|b| (0x21..=0x7E).contains(&b)) || t.contains('#') {
        return Err(
            "Khóa bảo mật Bearer Token chứa khoảng trắng hoặc ký tự không hợp lệ — hãy dán lại dòng kết nối từ Colab."
                .to_string(),
        );
    }
    Ok(())
}

pub fn parse_remote_comfy_url(raw: &str) -> Result<ParsedRemoteComfyUrl, String> {
    let (without_fragment, _) = split_comfy_connection_input(raw);
    let trimmed = without_fragment.trim().trim_end_matches('/');
    if trimmed.is_empty() {
        return Err("Địa chỉ Trạm GPU đang để trống.".to_string());
    }
    if looks_like_bare_token(trimmed) {
        return Err(
            "Chuỗi vừa dán thiếu địa chỉ https://... phía trước (chỉ có mã khóa) — hãy bấm nút Chép dòng kết nối (URL#Token) trên Colab rồi dán lại."
                .to_string(),
        );
    }
    let parsed = reqwest::Url::parse(trimmed).map_err(|_| {
        "Địa chỉ Trạm GPU không hợp lệ — cần bắt đầu bằng https:// (ví dụ https://ten-tram.trycloudflare.com) hoặc http://127.0.0.1:<cổng> khi nối SSH."
            .to_string()
    })?;

    let scheme = parsed.scheme();
    if scheme != "http" && scheme != "https" {
        return Err("Địa chỉ Trạm GPU phải bắt đầu bằng https:// hoặc http://.".to_string());
    }
    if !parsed.username().is_empty() || parsed.password().is_some() {
        return Err(
            "Địa chỉ Trạm GPU không được nhúng tài khoản hoặc khóa trực tiếp trước tên máy chủ."
                .to_string(),
        );
    }
    let Some(host_raw) = parsed.host_str() else {
        return Err("Địa chỉ Trạm GPU thiếu tên máy chủ.".to_string());
    };
    if parsed.query().is_some() {
        return Err("Địa chỉ Trạm GPU không được kèm tham số truy vấn ?...".to_string());
    }
    let host = host_raw.to_ascii_lowercase();
    if host == "0.0.0.0" {
        return Err("Không điền 0.0.0.0 vào ô địa chỉ Trạm GPU.".to_string());
    }
    let path = parsed.path();
    if !path.is_empty() && path != "/" {
        return Err("Địa chỉ Trạm GPU chỉ gồm máy chủ và cổng, không kèm đường dẫn con.".to_string());
    }

    let is_local = matches!(host.as_str(), "127.0.0.1" | "localhost" | "[::1]" | "::1");
    if !is_local && scheme == "http" {
        return Err(
            "Trạm GPU từ xa ngoài máy cục bộ bắt buộc dùng https:// để bảo mật khóa Bearer Token (chỉ cho phép http:// với 127.0.0.1 / localhost khi nối cổng SSH)."
                .to_string(),
        );
    }

    // reqwest::Url::port() trả None cho cổng mặc định (:443 của https, :80 của http) -> không bao giờ nối thừa :443/:80!
    let explicit_port = parsed.port();
    let port = explicit_port
        .or_else(|| parsed.port_or_known_default())
        .unwrap_or(if scheme == "https" { 443 } else { 80 });
    let connect_host = if matches!(host.as_str(), "127.0.0.1" | "localhost") {
        "127.0.0.1"
    } else if host == "::1" {
        "[::1]"
    } else {
        host_raw
    };
    let (base_url, display_url) = match explicit_port {
        Some(p) => (
            format!("{scheme}://{connect_host}:{p}"),
            format!("{scheme}://{host_raw}:{p}"),
        ),
        None => (
            format!("{scheme}://{connect_host}"),
            format!("{scheme}://{host_raw}"),
        ),
    };
    let is_trycloudflare = is_trycloudflare_host(&host);

    Ok(ParsedRemoteComfyUrl {
        base_url,
        display_url,
        host,
        port,
        is_local,
        is_trycloudflare,
    })
}

pub fn redact_comfy_secrets(raw: &str, token: Option<&str>) -> String {
    if raw.is_empty() {
        return String::new();
    }
    let mut out = raw.to_string();
    if let Some(tok) = token.map(str::trim).filter(|t| !t.is_empty()) {
        out = out.replace(tok, "[REDACTED]");
    }
    // Che mọi chuỗi `Bearer <token>` hoặc `#<token24+>` (kể cả khóa không phải hex) còn sót trong thông báo lỗi
    let mut masked = String::with_capacity(out.len());
    let bytes = out.as_bytes();
    let mut i = 0;
    while i < bytes.len() {
        if i + 7 <= bytes.len() && bytes[i..i + 7].eq_ignore_ascii_case(b"bearer ") {
            if let Ok(prefix_ascii) = std::str::from_utf8(&bytes[i..i + 7]) {
                masked.push_str(prefix_ascii);
            }
            i += 7;
            while i < bytes.len() && bytes[i] == b' ' {
                masked.push(' ');
                i += 1;
            }
            let start = i;
            while i < bytes.len()
                && (0x21..=0x7E).contains(&bytes[i])
                && bytes[i] != b'"'
                && bytes[i] != b'\''
                && bytes[i] != b'`'
            {
                i += 1;
            }
            if i - start >= 16 {
                masked.push_str("[REDACTED]");
            } else if let Ok(short_ascii) = std::str::from_utf8(&bytes[start..i]) {
                masked.push_str(short_ascii);
            }
            continue;
        }
        if bytes[i] == b'#' {
            let start = i + 1;
            let mut j = start;
            while j < bytes.len()
                && (0x21..=0x7E).contains(&bytes[j])
                && bytes[j] != b'"'
                && bytes[j] != b'\''
                && bytes[j] != b'`'
                && bytes[j] != b'#'
            {
                j += 1;
            }
            if j - start >= 24 {
                masked.push_str("#[REDACTED]");
                i = j;
                continue;
            }
        }
        let ch = out[i..].chars().next().unwrap();
        masked.push(ch);
        i += ch.len_utf8();
    }
    masked
}

fn format_token_preview(token: &str) -> String {
    let chars: Vec<char> = token.trim().chars().collect();
    let n = chars.len();
    if n >= 12 {
        let head: String = chars[..4].iter().collect();
        let tail: String = chars[n - 4..].iter().collect();
        format!("{head}••••{tail}")
    } else if n > 0 {
        "••••".to_string()
    } else {
        String::new()
    }
}

pub fn get_comfy_cloud_config(conn: &Connection) -> ComfyCloudConfig {
    let raw_target = get_setting(conn, SETTING_COMFY_TARGET).unwrap_or_default();
    let target = if raw_target.trim().eq_ignore_ascii_case("remote") {
        "remote".to_string()
    } else {
        DEFAULT_COMFY_TARGET.to_string()
    };
    let remote_url = get_setting(conn, SETTING_COMFY_REMOTE_URL)
        .map(|s| s.trim().to_string())
        .unwrap_or_default();
    let tok = get_setting(conn, SETTING_COMFY_REMOTE_TOKEN)
        .map(|s| s.trim().to_string())
        .filter(|s| s != REDACTED_COMFY_TOKEN_PLACEHOLDER)
        .unwrap_or_default();
    let auto_shutdown = get_setting(conn, SETTING_COMFY_REMOTE_AUTO_SHUTDOWN)
        .map(|v| !matches!(v.trim().to_ascii_lowercase().as_str(), "false" | "0" | "no"))
        .unwrap_or(true);

    let connect_mode = if get_setting(conn, SETTING_CLOUD_CONNECT_MODE)
        .is_some_and(|v| v.trim().eq_ignore_ascii_case("manual"))
    {
        "manual".to_string()
    } else {
        default_cloud_connect_mode()
    };
    let gpus = get_setting(conn, SETTING_CLOUD_GPUS)
        .and_then(|v| normalize_cloud_gpus(&v.split(',').map(str::to_string).collect::<Vec<_>>()).ok())
        .unwrap_or_else(default_cloud_gpus);
    let budget_cu = get_setting(conn, SETTING_CLOUD_BUDGET_CU)
        .and_then(|v| v.trim().parse::<f64>().ok())
        .filter(|v| v.is_finite() && (0.1..=100.0).contains(v))
        .unwrap_or(DEFAULT_CLOUD_BUDGET_CU);
    let keep_alive_min = get_setting(conn, SETTING_CLOUD_KEEP_ALIVE_MIN)
        .and_then(|v| v.trim().parse::<u32>().ok())
        .filter(|v| *v < CLOUD_WATCHDOG_IDLE_MIN)
        .unwrap_or(0);
    let require_drive = get_setting(conn, SETTING_CLOUD_REQUIRE_DRIVE)
        .map(|v| !matches!(v.trim().to_ascii_lowercase().as_str(), "false" | "0" | "no"))
        .unwrap_or(true);
    let drive_consent_timeout_min = get_setting(conn, SETTING_CLOUD_DRIVE_TIMEOUT_MIN)
        .and_then(|v| v.trim().parse::<u32>().ok())
        .filter(|v| (1..=30).contains(v))
        .unwrap_or(DEFAULT_DRIVE_CONSENT_TIMEOUT_MIN);
    let python_path = get_setting(conn, SETTING_CLOUD_PYTHON_PATH)
        .map(|v| v.trim().to_string())
        .unwrap_or_default();

    ComfyCloudConfig {
        target,
        remote_url,
        has_token: !tok.is_empty(),
        token_preview: format_token_preview(&tok),
        auto_shutdown,
        connect_mode,
        gpus,
        budget_cu,
        keep_alive_min,
        require_drive,
        drive_consent_timeout_min,
        python_path,
    }
}

pub fn save_comfy_cloud_config(
    conn: &Connection,
    input: SaveComfyCloudConfigInput,
) -> Result<ComfyCloudConfig, String> {
    conn.execute_batch("SAVEPOINT sp_comfy_cloud_cfg")
        .map_err(|e| format!("Không tạo được savepoint lưu cấu hình Trạm Mây: {e}"))?;

    let outcome = (|| -> Result<ComfyCloudConfig, String> {
        let prev_cfg = get_comfy_cloud_config(conn);
        let prev_token = get_setting(conn, SETTING_COMFY_REMOTE_TOKEN)
            .map(|s| s.trim().to_string())
            .filter(|s| s != REDACTED_COMFY_TOKEN_PLACEHOLDER)
            .unwrap_or_default();

        let mut next_target = prev_cfg.target.clone();
        let mut next_url = prev_cfg.remote_url.clone();
        let mut inline_token: Option<String> = None;
        let mut pasted = false;

        if let Some(ci) = input
            .connection_input
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
        {
            let (u, t) = split_comfy_connection_input(ci);
            if ci.contains('#') && t.is_none() {
                return Err(
                    "Chuỗi kết nối có dấu '#' nhưng phần khóa bảo mật phía sau đang trống — hãy bấm nút Chép dòng kết nối (URL#Token) trên Colab rồi dán lại."
                        .to_string(),
                );
            }
            next_url = u;
            inline_token = t;
            pasted = true;
            if input.target.is_none() {
                next_target = "remote".to_string();
            }
        } else if let Some(ref ru) = input.remote_url {
            let (u, t) = split_comfy_connection_input(ru);
            if ru.contains('#') && t.is_none() {
                return Err(
                    "Địa chỉ Trạm GPU có dấu '#' nhưng phần khóa bảo mật phía sau đang trống — hãy dán đầy đủ URL#Token hoặc bỏ dấu '#'."
                        .to_string(),
                );
            }
            pasted = !u.trim().is_empty();
            next_url = u;
            if t.is_some() {
                inline_token = t;
            }
        }

        if let Some(ref raw_tgt) = input.target {
            let tl = raw_tgt.trim().to_ascii_lowercase();
            if tl != "local" && tl != "remote" {
                return Err("Chế độ chạy ComfyUI chỉ chấp nhận 'local' hoặc 'remote'.".to_string());
            }
            next_target = tl;
        }

        let normalized_url = if next_url.trim().is_empty() {
            String::new()
        } else {
            let parsed = parse_remote_comfy_url(&next_url)?;
            parsed.display_url
        };

        // Ruling #1: tự xóa sạch token cũ khi xóa URL hoặc đổi sang host khác mà không kèm #token mới!
        let next_token = if let Some(tok) = inline_token {
            tok
        } else {
            match input
                .token
                .as_deref()
                .filter(|s| s.trim() != REDACTED_COMFY_TOKEN_PLACEHOLDER)
            {
                None => {
                    let same_host = !normalized_url.is_empty()
                        && !prev_cfg.remote_url.is_empty()
                        && parse_remote_comfy_url(&normalized_url)
                            .ok()
                            .map(|u| u.base_url)
                            == parse_remote_comfy_url(&prev_cfg.remote_url)
                                .ok()
                                .map(|u| u.base_url);
                    if same_host { prev_token } else { String::new() }
                }
                Some(raw_tok) => {
                    let unq = strip_matching_quotes(raw_tok);
                    if let Some(rest) = unq
                        .strip_prefix("Bearer ")
                        .or_else(|| unq.strip_prefix("bearer "))
                    {
                        rest.trim().to_string()
                    } else {
                        unq.to_string()
                    }
                }
            }
        };

        validate_remote_comfy_token(&next_token)?;

        // Dán URL#Token nghĩa là anh chọn đường dán tay; còn lại giữ chế độ đã lưu (mặc định SSH tự động).
        let mut next_connect = if pasted { "manual".to_string() } else { prev_cfg.connect_mode.clone() };
        if let Some(cm) = input.connect_mode.as_deref() {
            let cl = cm.trim().to_ascii_lowercase();
            if cl != "ssh" && cl != "manual" {
                return Err("Cách nối mây chỉ chấp nhận 'ssh' (tự động) hoặc 'manual' (dán tay).".to_string());
            }
            next_connect = cl;
        }

        if next_target == "remote" && next_connect == "manual" && normalized_url.is_empty() {
            return Err(
                "Chưa dán địa chỉ Trạm GPU Colab — hãy bấm nút Chép dòng kết nối (URL#Token) trên Colab rồi dán vào trước khi bật chế độ Trạm mây."
                    .to_string(),
            );
        }

        let next_auto_shutdown = input.auto_shutdown.unwrap_or(prev_cfg.auto_shutdown);

        let next_gpus = match input.gpus.as_deref() {
            Some(list) => normalize_cloud_gpus(list)?,
            None => prev_cfg.gpus.clone(),
        };
        let next_budget = input.budget_cu.unwrap_or(prev_cfg.budget_cu);
        if !next_budget.is_finite() || !(0.1..=100.0).contains(&next_budget) {
            return Err("Trần chi mỗi lượt phải từ 0,1 đến 100 CU.".to_string());
        }
        let next_keep = input.keep_alive_min.unwrap_or(prev_cfg.keep_alive_min);
        if next_keep >= CLOUD_WATCHDOG_IDLE_MIN {
            return Err(format!(
                "Giữ máy chờ duyệt phải nhỏ hơn {CLOUD_WATCHDOG_IDLE_MIN} phút (hạn tự tắt của trạm mây)."
            ));
        }
        let next_timeout = input.drive_consent_timeout_min.unwrap_or(prev_cfg.drive_consent_timeout_min);
        if !(1..=30).contains(&next_timeout) {
            return Err("Thời gian chờ anh cho phép Google Drive phải từ 1 đến 30 phút.".to_string());
        }
        let next_py = input
            .python_path
            .as_deref()
            .map(|p| strip_matching_quotes(p).to_string())
            .unwrap_or_else(|| prev_cfg.python_path.clone());
        if !next_py.is_empty() && !Path::new(&next_py).is_file() {
            return Err(format!("Không thấy tệp Python tại {next_py}"));
        }
        let next_require_drive = input.require_drive.unwrap_or(prev_cfg.require_drive);

        set_setting(conn, SETTING_CLOUD_CONNECT_MODE, &next_connect)?;
        set_setting(conn, SETTING_CLOUD_GPUS, &next_gpus.join(","))?;
        set_setting(conn, SETTING_CLOUD_BUDGET_CU, &next_budget.to_string())?;
        set_setting(conn, SETTING_CLOUD_KEEP_ALIVE_MIN, &next_keep.to_string())?;
        set_setting(conn, SETTING_CLOUD_REQUIRE_DRIVE, if next_require_drive { "true" } else { "false" })?;
        set_setting(conn, SETTING_CLOUD_DRIVE_TIMEOUT_MIN, &next_timeout.to_string())?;
        set_setting(conn, SETTING_CLOUD_PYTHON_PATH, &next_py)?;
        set_setting(conn, SETTING_COMFY_TARGET, &next_target)?;
        set_setting(conn, SETTING_COMFY_REMOTE_URL, &normalized_url)?;
        set_setting(conn, SETTING_COMFY_REMOTE_TOKEN, &next_token)?;
        set_setting(
            conn,
            SETTING_COMFY_REMOTE_AUTO_SHUTDOWN,
            if next_auto_shutdown { "true" } else { "false" },
        )?;

        Ok(get_comfy_cloud_config(conn))
    })();

    match outcome {
        Ok(cfg) => {
            let _ = conn.execute_batch("RELEASE SAVEPOINT sp_comfy_cloud_cfg");
            Ok(cfg)
        }
        Err(e) => {
            let _ = conn.execute_batch("ROLLBACK TO SAVEPOINT sp_comfy_cloud_cfg; RELEASE SAVEPOINT sp_comfy_cloud_cfg");
            Err(e)
        }
    }
}

pub fn resolve_remote_comfy_endpoint(conn: &Connection) -> Result<ResolvedRemoteEndpoint, String> {
    let raw_url = get_setting(conn, SETTING_COMFY_REMOTE_URL)
        .map(|s| s.trim().to_string())
        .unwrap_or_default();
    if raw_url.is_empty() {
        return Err(
            "Chưa cấu hình địa chỉ Trạm GPU Colab — hãy dán chuỗi URL#Token vào khung Trạm Mây Colab trong tab GpuJobQueue hoặc qua akunarch-mcp."
                .to_string(),
        );
    }
    let parsed = parse_remote_comfy_url(&raw_url)?;
    let raw_tok = get_setting(conn, SETTING_COMFY_REMOTE_TOKEN)
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty() && s != REDACTED_COMFY_TOKEN_PLACEHOLDER)
        .unwrap_or_default();
    if !raw_tok.is_empty() {
        validate_remote_comfy_token(&raw_tok)?;
    }
    if parsed.is_trycloudflare && raw_tok.is_empty() {
        return Err(
            "Đường dẫn trycloudflare.com thiếu khóa bảo mật Bearer Token — hãy bấm Chép dòng kết nối (URL#Token) trên Colab rồi dán lại."
                .to_string(),
        );
    }
    let auto_shutdown = get_setting(conn, SETTING_COMFY_REMOTE_AUTO_SHUTDOWN)
        .map(|v| !matches!(v.trim().to_ascii_lowercase().as_str(), "false" | "0" | "no"))
        .unwrap_or(true);

    Ok(ResolvedRemoteEndpoint {
        parsed,
        bearer_token: (!raw_tok.is_empty()).then_some(raw_tok),
        auto_shutdown,
    })
}

/// Kiểm tra một job trong `gpu_jobs` có thuộc Làn Remote độc lập (`comfyui` + `comfy_workflow` + `target == "remote"`) hay không.
pub fn is_remote_comfy_job(worker_kind: &str, payload: &Value) -> bool {
    worker_kind.trim().eq_ignore_ascii_case("comfyui")
        && payload
            .get("mode")
            .and_then(Value::as_str)
            .is_some_and(|m| m.trim() == "comfy_workflow")
        && payload
            .get("target")
            .and_then(Value::as_str)
            .is_some_and(|t| t.trim().eq_ignore_ascii_case("remote"))
}

const FORBIDDEN_PAYLOAD_SECRET_KEYS: &[&str] = &[
    "remote_url",
    "comfy_remote_url",
    "base_url",
    "comfy_url",
    "token",
    "remote_token",
    "comfy_remote_token",
    "bearer_token",
    "authorization",
    "connection_input",
];

const REMOTE_COMFY_SQL_CLAUSE: &str = "worker_kind = 'comfyui' \
    AND COALESCE(json_extract(payload_json, '$.mode'), '') = 'comfy_workflow' \
    AND LOWER(COALESCE(json_extract(payload_json, '$.target'), '')) = 'remote'";

fn strip_forbidden_secret_keys(obj: &mut serde_json::Map<String, Value>) {
    obj.retain(|k, _| {
        !FORBIDDEN_PAYLOAD_SECRET_KEYS
            .iter()
            .any(|forbidden| k.eq_ignore_ascii_case(forbidden))
    });
}

fn populate_project_slug_from_id(db_path: &Path, project_id: Option<i64>, payload: &mut Value) {
    let Some(pid) = project_id else {
        return;
    };
    let needs_slug = payload
        .get("project_slug")
        .and_then(Value::as_str)
        .map(str::trim)
        .unwrap_or("")
        .is_empty();
    if !needs_slug {
        return;
    }
    if let Ok(conn) = open_db_with_retry(db_path) {
        if let Ok(slug) = conn.query_row(
            "SELECT slug FROM projects WHERE id = ?1",
            params![pid],
            |r| r.get::<_, String>(0),
        ) {
            if let Some(obj) = payload.as_object_mut() {
                obj.insert("project_slug".to_string(), Value::String(slug));
            }
        }
    }
}

/// Chuẩn hóa và lọc sạch mọi trường URL/Token khỏi `payload` trước khi ghi vào `gpu_jobs.payload_json` trong `akunarch.db`.
pub fn sanitize_job_payload_for_db(
    conn: &Connection,
    worker_kind: &str,
    raw_payload: &Value,
) -> Result<Value, String> {
    let mut payload = if raw_payload.is_object() {
        raw_payload.clone()
    } else if raw_payload.is_null() {
        json!({})
    } else {
        return Err("Payload của tác vụ GPU phải là đối tượng JSON.".to_string());
    };

    if let Some(obj) = payload.as_object_mut() {
        strip_forbidden_secret_keys(obj);

        let is_comfy_wf = worker_kind.eq_ignore_ascii_case("comfyui")
            && obj
                .get("mode")
                .and_then(Value::as_str)
                .is_some_and(|m| m.trim() == "comfy_workflow");
        if is_comfy_wf {
            match obj.get("target") {
                Some(v) if !v.is_null() => {
                    let Some(s) = v.as_str() else {
                        return Err(
                            "Trường 'target' của comfy_workflow phải là chuỗi 'local' hoặc 'remote'."
                                .to_string(),
                        );
                    };
                    let tl = s.trim().to_ascii_lowercase();
                    if tl != "local" && tl != "remote" {
                        return Err(
                            "Trường 'target' của comfy_workflow chỉ chấp nhận 'local' hoặc 'remote' (tuyệt đối không truyền URL hay Token vào payload)."
                                .to_string(),
                        );
                    }
                    obj.insert("target".to_string(), Value::String(tl));
                }
                _ => {
                    obj.remove("target");
                    if get_comfy_cloud_config(conn).target == "remote" {
                        obj.insert("target".to_string(), Value::String("remote".to_string()));
                    }
                }
            }
        }
    }

    Ok(payload)
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GpuJobRow {
    pub id: i64,
    pub project_id: Option<i64>,
    pub worker_kind: String,
    pub payload: Value,
    pub status: String,
    pub progress_pct: f64,
    pub vram_peak_mb: i64,
    pub output_path: String,
    pub error_log: String,
    pub created_at: String,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EnqueueGpuJobInput {
    pub project_id: Option<i64>,
    pub worker_kind: String,
    #[serde(default)]
    pub payload: Value,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VramReleaseResult {
    pub comfyui_reachable: bool,
    pub unloaded_models: bool,
    pub message: String,
    pub vram_after: VramTelemetry,
}

/// Trả `true` nếu đã báo được cho UI.
pub type JobStartNotifier = Box<dyn Fn(Value) -> bool + Send + Sync>;
pub type JobFinishNotifier = Box<dyn Fn(Value) -> bool + Send + Sync>;

/// Đỉnh VRAM trong lúc job chạy: toàn máy (`nvidia-smi`) và nhóm worker của app (PDH).
pub struct VramPeak {
    machine: std::sync::atomic::AtomicI64,
    worker: std::sync::atomic::AtomicI64,
}

impl VramPeak {
    pub fn new(machine_mb: i64, worker_mb: i64) -> Self {
        Self {
            machine: std::sync::atomic::AtomicI64::new(machine_mb),
            worker: std::sync::atomic::AtomicI64::new(worker_mb),
        }
    }
    pub fn observe(&self, t: &VramTelemetry) {
        if t.gpu_available {
            self.machine.fetch_max(t.used_mb, Ordering::SeqCst);
        }
        if t.app_vram_available {
            self.worker.fetch_max(t.worker_used_mb, Ordering::SeqCst);
        }
    }
    pub fn machine_mb(&self) -> i64 {
        self.machine.load(Ordering::SeqCst)
    }
    pub fn worker_mb(&self) -> i64 {
        self.worker.load(Ordering::SeqCst)
    }
}

/// Single-Mutex GPU Supervisor (`Zero-OOM Architecture` for `RTX 4080 16GB VRAM`).
/// Guarantees at most ONE heavy GPU job runs at any given moment across the entire Studio,
/// automatically flushing ComfyUI VRAM (`POST /free`) when switching heavy GPU workers.
#[derive(Clone)]
pub struct GpuJobQueue {
    db_path: PathBuf,
    gpu_mutex: Arc<Mutex<Option<String>>>,
    wakeup: Arc<Notify>,
    active_jobs_counter: Arc<AtomicUsize>,
    /// Làn Remote độc lập cho `comfy_workflow` có `"target": "remote"` (0% chặn chéo máy nhà).
    /// Lưu `(base_url, workflow_key)` gần nhất để giữ nóng model khi chạy nhiều chi tiết cùng họ và gọi `/free` khi đổi workflow (`Ruling #4`).
    remote_mutex: Arc<Mutex<Option<(String, String)>>>,
    remote_wakeup: Arc<Notify>,
    active_remote_jobs_counter: Arc<AtomicUsize>,
    remote_hold_retry_scheduled: Arc<AtomicBool>,
    remote_batch_had_failure: Arc<AtomicBool>,
    /// Các thư mục `out_dir` có `.remote_prompt_id.json` đang giữ `prompt_id` dở dang chờ nối lại trên Colab (chặn tự tắt máy ảo sớm).
    unsettled_remote_dirs: Arc<std::sync::Mutex<std::collections::HashSet<PathBuf>>>,
    /// B2: báo UI (lib.rs gắn `emit("akunarch://gpu-job-starting")`) nhường VRAM WebGL trước job GPU nặng.
    /// Callback thuần thay vì `tauri::AppHandle` để exe test không kéo DLL giao diện của tauri.
    job_start_notifier: Arc<std::sync::OnceLock<JobStartNotifier>>,
    /// Báo UI ngay khi job kết thúc (`completed` / `failed` / `cancelled`) để cập nhật tức thời không cần chờ vòng quét 3.5s.
    job_finish_notifier: Arc<std::sync::OnceLock<JobFinishNotifier>>,
    /// ComfyUI riêng của anh đang bật ở địa chỉ này thì hàng đợi giữ job lại (anh chốt 2026-11-14).
    personal_comfyui_url: Arc<String>,
    /// Lockfile do `comfyui_rieng.ps1` ghi trong suốt thời gian khởi động & chạy ComfyUI riêng cổng 8189.
    personal_lock_path: Option<PathBuf>,
    /// ComfyUI của FilmForge (`:8188`) — kiểm tra `/queue` rỗng trước khi chạy GPU hoặc gọi `/free`.
    filmforge_comfyui_url: Arc<String>,
    /// Cờ chống nhân bản nhiều task `sleep(5s)` khi nhiều job cùng bị hoãn bởi ComfyUI riêng hoặc lỗi DB tạm thời.
    hold_retry_scheduled: Arc<AtomicBool>,
    /// Cho phép `gpu_cancel_job` hủy độc lập cả job đang `'running'` ở Làn Local lẫn Làn Remote mà không đè nhau.
    running_cancel: Arc<std::sync::Mutex<std::collections::HashMap<i64, (Arc<Notify>, Arc<AtomicBool>)>>>,
    /// Kiểm VRAM trống (nvidia-smi) trước job GPU nặng; tiêm được cho test.
    free_vram_reader: FreeVramReader,
    /// ComfyUI nội bộ của Akunarch (:8187); tiêm được để test không gọi cổng thật.
    internal_comfyui_url: Arc<String>,
    /// Job nặng đang bị giữ vì thiếu VRAM trống, từ lúc nào (để giới hạn thời gian giữ).
    vram_hold_started: Arc<std::sync::Mutex<std::collections::HashMap<i64, std::time::Instant>>>,
    /// Đợt 2: việc anh đã tick đẩy lên mây, kết nối SSH trong RAM, đồng hồ CU/trần chi (dùng chung với `CloudBridge`).
    cloud: Arc<CloudLaneState>,
}

impl GpuJobQueue {
    pub fn new(db_path: PathBuf) -> Self {
        // Recover any orphaned 'running' jobs from a previous crash back to 'failed' cleanly
        if let Ok(conn) = open_db_with_retry(&db_path) {
            let now = Utc::now().to_rfc3339();
            let _ = conn.execute(
                "UPDATE gpu_jobs
                 SET status = 'failed',
                     error_log = 'Tiến trình trước dừng đột ngột; đã thu hồi khóa GPU an toàn.',
                     updated_at = ?1
                 WHERE status = 'running'",
                params![now],
            );
        }

        let lock_dir = db_path
            .parent()
            .map(Path::to_path_buf)
            .unwrap_or_else(akunarch_data_dir);
        let stale_tmp = lock_dir.join("tmp");
        if stale_tmp.is_dir() {
            if let Ok(entries) = std::fs::read_dir(&stale_tmp) {
                for entry in entries.flatten() {
                    let p = entry.path();
                    if p.file_name()
                        .and_then(|n| n.to_str())
                        .is_some_and(|n| n.starts_with("cmd_"))
                    {
                        let _ = std::fs::remove_dir_all(&p);
                    }
                }
            }
        }
        let queue = Self {
            db_path,
            gpu_mutex: Arc::new(Mutex::new(None)),
            wakeup: Arc::new(Notify::new()),
            active_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_mutex: Arc::new(Mutex::new(None)),
            remote_wakeup: Arc::new(Notify::new()),
            active_remote_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            remote_batch_had_failure: Arc::new(AtomicBool::new(false)),
            unsettled_remote_dirs: Default::default(),
            job_start_notifier: Arc::new(std::sync::OnceLock::new()),
            job_finish_notifier: Arc::new(std::sync::OnceLock::new()),
            personal_comfyui_url: Arc::new(PERSONAL_COMFYUI_URL.to_string()),
            personal_lock_path: Some(lock_dir.join("personal_comfyui_8189.lock")),
            filmforge_comfyui_url: Arc::new(FILMFORGE_COMFYUI_URL.to_string()),
            hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            running_cancel: Default::default(),
            free_vram_reader: nvidia_smi_free_vram_reader(),
            internal_comfyui_url: Arc::new(INTERNAL_COMFYUI_URL.to_string()),
            vram_hold_started: Default::default(),
            cloud: Default::default(),
        };
        queue.spawn_worker_loop();
        queue.spawn_remote_worker_loop();
        queue
    }

    fn schedule_delayed_wakeup(&self, delay_ms: u64) {
        if self
            .hold_retry_scheduled
            .compare_exchange(false, true, Ordering::SeqCst, Ordering::SeqCst)
            .is_ok()
        {
            let wakeup = self.wakeup.clone();
            let flag = self.hold_retry_scheduled.clone();
            tokio::spawn(async move {
                tokio::time::sleep(std::time::Duration::from_millis(delay_ms)).await;
                flag.store(false, Ordering::SeqCst);
                wakeup.notify_one();
            });
        }
    }

    fn schedule_remote_delayed_wakeup(&self, delay_ms: u64) {
        if self
            .remote_hold_retry_scheduled
            .compare_exchange(false, true, Ordering::SeqCst, Ordering::SeqCst)
            .is_ok()
        {
            let wakeup = self.remote_wakeup.clone();
            let flag = self.remote_hold_retry_scheduled.clone();
            tokio::spawn(async move {
                tokio::time::sleep(std::time::Duration::from_millis(delay_ms)).await;
                flag.store(false, Ordering::SeqCst);
                wakeup.notify_one();
            });
        }
    }

    /// Hàng đợi không chạy vòng nền, mọi cổng ComfyUI trỏ vào cổng đóng — chỉ dùng cho test tích hợp Trạm Mây.
    #[doc(hidden)]
    pub fn new_detached_for_test(db_path: PathBuf) -> Self {
        let closed = Arc::new("http://127.0.0.1:9".to_string());
        Self {
            db_path,
            gpu_mutex: Arc::new(Mutex::new(None)),
            wakeup: Arc::new(Notify::new()),
            active_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_mutex: Arc::new(Mutex::new(None)),
            remote_wakeup: Arc::new(Notify::new()),
            active_remote_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            remote_batch_had_failure: Arc::new(AtomicBool::new(false)),
            unsettled_remote_dirs: Default::default(),
            job_start_notifier: Arc::new(std::sync::OnceLock::new()),
            job_finish_notifier: Arc::new(std::sync::OnceLock::new()),
            personal_comfyui_url: closed.clone(),
            personal_lock_path: None,
            filmforge_comfyui_url: closed.clone(),
            hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            running_cancel: Default::default(),
            free_vram_reader: nvidia_smi_free_vram_reader(),
            internal_comfyui_url: closed,
            vram_hold_started: Default::default(),
            cloud: Default::default(),
        }
    }

    pub fn default_live() -> Self {
        Self::new(akunarch_db_path())
    }

    pub fn db_path(&self) -> &Path {
        &self.db_path
    }

    pub fn set_job_start_notifier(&self, notify: JobStartNotifier) {
        let _ = self.job_start_notifier.set(notify);
    }

    pub fn set_job_finish_notifier(&self, notify: JobFinishNotifier) {
        let _ = self.job_finish_notifier.set(notify);
    }

    pub fn active_concurrent_count(&self) -> usize {
        self.active_jobs_counter.load(Ordering::SeqCst)
    }

    pub fn active_remote_concurrent_count(&self) -> usize {
        self.active_remote_jobs_counter.load(Ordering::SeqCst)
    }

    fn spawn_worker_loop(&self) {
        let this = self.clone();
        tauri::async_runtime::spawn(async move {
            loop {
                let processed_one = this.try_process_next_queued_job().await;
                if !processed_one {
                    this.wakeup.notified().await;
                }
            }
        });
    }

    fn spawn_remote_worker_loop(&self) {
        let this = self.clone();
        tauri::async_runtime::spawn(async move {
            loop {
                let processed_one = this.try_process_next_remote_job().await;
                if !processed_one {
                    this.remote_wakeup.notified().await;
                }
            }
        });
    }

    pub fn get_cloud_config(&self) -> Result<ComfyCloudConfig, String> {
        let conn = open_db_with_retry(&self.db_path)?;
        Ok(get_comfy_cloud_config(&conn))
    }

    pub fn cloud(&self) -> &Arc<CloudLaneState> {
        &self.cloud
    }

    pub fn wake_remote_lane(&self) {
        self.remote_wakeup.notify_one();
    }

    /// Anh tick + bấm `☁️ Đẩy lên mây`: chỉ những việc này mới được Làn Remote nhận (không bao giờ tự đẩy tất cả).
    pub fn approve_remote_jobs(&self, ids: &[i64]) -> usize {
        if !self.cloud.has_pending_work() && self.active_remote_jobs_counter.load(Ordering::SeqCst) == 0 {
            self.remote_batch_had_failure.store(false, Ordering::SeqCst);
        }
        let n = self.cloud.approve(ids);
        self.remote_wakeup.notify_one();
        self.cloud.notify_change();
        n
    }

    fn remote_job_ids_with_status(&self, status: &str) -> Vec<i64> {
        let Ok(conn) = open_db_with_retry(&self.db_path) else {
            return Vec::new();
        };
        queued_or_running_remote_ids(&conn, status)
    }

    /// Mẻ đang mở có việc lỗi → không tự trả máy (anh đẩy lại hoặc bấm Dừng & trả máy).
    pub fn remote_batch_failed(&self) -> bool {
        self.remote_batch_had_failure.load(Ordering::SeqCst)
    }

    /// Việc Làn Colab đang chờ đẩy + kết quả `.glb` chờ duyệt (không phụ thuộc giới hạn danh sách hàng đợi chung).
    pub fn list_cloud_remote_jobs(&self) -> Result<Vec<GpuJobRow>, String> {
        let conn = open_db_with_retry(&self.db_path)?;
        let sql = format!(
            "SELECT id FROM gpu_jobs WHERE ({REMOTE_COMFY_SQL_CLAUSE})
               AND (status IN ('queued', 'running')
                    OR (status = 'completed' AND json_extract(payload_json, '$.cloud_review') = 'pending'))
             ORDER BY id DESC LIMIT 500"
        );
        let mut stmt = conn.prepare(&sql).map_err(|e| format!("Lỗi đọc việc Làn Colab: {e}"))?;
        let ids: Vec<i64> = stmt
            .query_map([], |r| r.get::<_, i64>(0))
            .map_err(|e| format!("Lỗi đọc việc Làn Colab: {e}"))?
            .flatten()
            .collect();
        ids.into_iter().map(|id| get_gpu_job_by_id(&conn, id)).collect()
    }

    pub fn running_remote_job_ids(&self) -> Vec<i64> {
        self.remote_job_ids_with_status("running")
    }

    /// Bỏ khỏi danh sách đã đẩy những việc anh đã hủy (không còn `queued`).
    fn prune_approved(&self, conn: &Connection) {
        let queued: std::collections::HashSet<i64> =
            queued_or_running_remote_ids(conn, "queued").into_iter().collect();
        self.cloud.retain_approved(&|id| queued.contains(&id));
    }

    /// SSH: kết nối chỉ nằm trong RAM (cầu nối vừa báo `ready`); dán tay: đọc URL#Token đã lưu.
    pub fn resolve_lane_endpoint(&self, conn: &Connection) -> Result<ResolvedRemoteEndpoint, String> {
        // Phiên SSH đang mở thì luôn dùng nó, kể cả khi cài đặt vừa bị đổi.
        if let Some(ep) = self.cloud.ephemeral() {
            return Ok(ep);
        }
        if get_comfy_cloud_config(conn).connect_mode == "manual" {
            return resolve_remote_comfy_endpoint(conn);
        }
        self.cloud.ephemeral().ok_or_else(|| {
            "Trạm mây (SSH tự động) chưa sẵn sàng — tick việc rồi bấm ☁️ Đẩy lên mây trong thẻ Trạm Mây.".to_string()
        })
    }

    /// Hết việc anh đã đẩy (TRELLIS.2 + KTX2): trả máy ngay, hoặc giữ máy chờ duyệt `keep_alive_min` phút (SSH).
    pub async fn release_cloud_when_idle(&self, reason: &str) {
        let decision = {
            let Ok(conn) = open_db_with_retry(&self.db_path) else {
                return;
            };
            self.prune_approved(&conn);
            if self.cloud.has_pending_work()
                || self.active_remote_jobs_counter.load(Ordering::SeqCst) > 0
                || self.remote_batch_had_failure.load(Ordering::SeqCst)
            {
                return;
            }
            let Ok(ep) = self.resolve_lane_endpoint(&conn) else {
                return;
            };
            let unsettled_empty = {
                let mut guard = self
                    .unsettled_remote_dirs
                    .lock()
                    .unwrap_or_else(|e| e.into_inner());
                guard.retain(|dir| has_live_resumable_entries(dir, &ep.parsed.base_url));
                guard.is_empty()
            };
            if !unsettled_empty {
                return;
            }
            let cfg = get_comfy_cloud_config(&conn);
            if cfg.connect_mode == "manual" {
                if !ep.auto_shutdown {
                    return;
                }
                (ep, 0)
            } else {
                (ep, cfg.keep_alive_min)
            }
        };
        let (ep, keep_min) = decision;
        if keep_min == 0 {
            if let Ok(mut g) = self.remote_mutex.try_lock() {
                *g = None;
            }
            if let Err(e) = shutdown_remote_comfy_endpoint(&ep, reason).await {
                eprintln!("[gpu_queue] Lưu ý khi tự tắt Colab sau khi xong việc: {e}");
            }
            self.cloud.reset_meter();
            self.cloud.notify_change();
            return;
        }
        let epoch = self.cloud.keepalive_epoch();
        self.cloud
            .set_keep_alive_until(Some(Utc::now().timestamp() as f64 + keep_min as f64 * 60.0));
        self.cloud.notify_change();
        let this = self.clone();
        tauri::async_runtime::spawn(async move {
            tokio::time::sleep(std::time::Duration::from_secs(keep_min as u64 * 60)).await;
            let still_idle = this.cloud.keepalive_epoch() == epoch
                && !this.cloud.has_pending_work()
                && this.active_remote_jobs_counter.load(Ordering::SeqCst) == 0;
            if !still_idle {
                return;
            }
            this.cloud.set_keep_alive_until(None);
            let ep = open_db_with_retry(&this.db_path)
                .ok()
                .and_then(|conn| this.resolve_lane_endpoint(&conn).ok());
            if let Some(ep) = ep {
                if let Ok(mut g) = this.remote_mutex.try_lock() {
                    *g = None;
                }
                let _ = shutdown_remote_comfy_endpoint(&ep, "akunarch_keepalive_expired").await;
                this.cloud.reset_meter();
            }
            this.cloud.notify_change();
        });
    }

    /// `✅ Gắn vào công trình`: chép `.glb` đã duyệt vào `projects/<slug>/parts/<tên>.glb` (nơi `import_sculpt` đọc).
    /// Chưa duyệt thì kết quả chỉ nằm ở `comfy/`, Blender không lấy được.
    pub fn approve_cloud_result(
        &self,
        job_id: i64,
        part_name: Option<String>,
        overwrite: bool,
    ) -> Result<CloudReviewResult, String> {
        let conn = open_db_with_retry(&self.db_path)?;
        let job = get_gpu_job_by_id(&conn, job_id)?;
        if !is_remote_comfy_job(&job.worker_kind, &job.payload) {
            return Err("Chỉ duyệt được kết quả đúc trên Làn Colab.".to_string());
        }
        if job.status != "completed" {
            return Err(format!("Việc #{job_id} chưa xong (đang {}).", job.status));
        }
        match job.payload.get("cloud_review").and_then(Value::as_str) {
            Some("pending") => {}
            Some("approved") => return Err(format!("Việc #{job_id} đã gắn vào công trình rồi.")),
            _ => return Err(format!("Kết quả việc #{job_id} không ở trạng thái chờ duyệt.")),
        }
        let out = PathBuf::from(&job.output_path);
        if !out.is_file() || !out.extension().and_then(|e| e.to_str()).is_some_and(|e| e.eq_ignore_ascii_case("glb")) {
            return Err(format!("Không thấy tệp .glb kết quả: {}", job.output_path));
        }
        let slug = job
            .payload
            .get("project_slug")
            .and_then(Value::as_str)
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .ok_or("Việc này chưa gắn dự án nên không biết gắn vào công trình nào.")?;
        let proj = crate::projects::get_project_by_slug(&conn, slug)?
            .ok_or_else(|| format!("Không thấy dự án '{slug}'."))?;
        let raw_name = part_name
            .map(|s| s.trim().to_string())
            .filter(|s| !s.is_empty())
            .or_else(|| {
                job.payload
                    .get("prefix")
                    .and_then(Value::as_str)
                    .map(|s| s.trim().to_string())
                    .filter(|s| !s.is_empty())
            })
            .unwrap_or_else(|| out.file_stem().and_then(|s| s.to_str()).unwrap_or("part").to_string());
        let name = sanitize_part_name(&raw_name)?;
        let parts_dir = Path::new(&proj.folder_path).join("parts");
        std::fs::create_dir_all(&parts_dir).map_err(|e| format!("Không tạo được thư mục parts/: {e}"))?;
        let dest = parts_dir.join(format!("{name}.glb"));
        let mut archived_previous = None;
        if dest.is_file() {
            if !overwrite {
                return Err(format!(
                    "Đã có parts/{name}.glb — xác nhận ghi đè (bản cũ cất vào parts/_history/) hoặc đặt tên khác."
                ));
            }
            let hist = parts_dir.join("_history");
            std::fs::create_dir_all(&hist).map_err(|e| format!("Không tạo được parts/_history/: {e}"))?;
            let ts = Utc::now().format("%Y%m%d_%H%M%S");
            let archived = hist.join(format!("{name}.{ts}.glb"));
            std::fs::rename(&dest, &archived).map_err(|e| format!("Không cất được bản cũ: {e}"))?;
            archived_previous = Some(archived.to_string_lossy().to_string());
        }
        let tmp = parts_dir.join(format!(".{name}.glb.tmp"));
        std::fs::copy(&out, &tmp).map_err(|e| format!("Không chép được .glb vào parts/: {e}"))?;
        std::fs::rename(&tmp, &dest).map_err(|e| {
            let _ = std::fs::remove_file(&tmp);
            format!("Không đặt được .glb vào parts/: {e}")
        })?;

        let mut payload = job.payload.clone();
        if let Some(obj) = payload.as_object_mut() {
            obj.insert("cloud_review".to_string(), json!("approved"));
            obj.insert("approved_part_path".to_string(), json!(dest.to_string_lossy()));
        }
        conn.execute(
            "UPDATE gpu_jobs SET payload_json = ?2, updated_at = ?3 WHERE id = ?1",
            params![job_id, payload.to_string(), Utc::now().to_rfc3339()],
        )
        .map_err(|e| format!("Không lưu được trạng thái duyệt: {e}"))?;
        Ok(CloudReviewResult {
            job: get_gpu_job_by_id(&conn, job_id)?,
            part_path: dest.to_string_lossy().to_string(),
            archived_previous,
        })
    }

    /// `↩️ Đúc lại`: xếp việc mới (chờ anh tick đẩy) với ảnh mới và/hoặc seed mới; bản cũ đánh dấu `rejected`, không xóa.
    pub fn recast_cloud_result(
        &self,
        job_id: i64,
        image: Option<String>,
        seed: Option<i64>,
    ) -> Result<GpuJobRow, String> {
        let conn = open_db_with_retry(&self.db_path)?;
        let job = get_gpu_job_by_id(&conn, job_id)?;
        if !is_remote_comfy_job(&job.worker_kind, &job.payload) {
            return Err("Chỉ đúc lại được việc trên Làn Colab.".to_string());
        }
        if !matches!(job.status.as_str(), "completed" | "failed" | "cancelled") {
            return Err(format!("Việc #{job_id} đang {} — chờ xong rồi mới đúc lại.", job.status));
        }
        let mut payload = job.payload.clone();
        let obj = payload.as_object_mut().ok_or("Payload việc cũ không hợp lệ.")?;
        for k in ["cloud_review", "approved_part_path", "worker_vram_peak_mb", "recast_of"] {
            obj.remove(k);
        }
        if let Some(img) = image.map(|s| strip_matching_quotes(&s).to_string()).filter(|s| !s.is_empty()) {
            if !Path::new(&img).is_file() {
                return Err(format!("Không thấy ảnh mới: {img}"));
            }
            obj.insert("image".to_string(), json!(img));
        }
        let wf = obj.get("workflow").and_then(Value::as_str).unwrap_or("").to_string();
        let seed_nodes = ksampler_seed_nodes(Path::new(&wf));
        if !seed_nodes.is_empty() {
            let new_seed = seed
                .filter(|v| *v >= 0)
                .unwrap_or_else(|| i64::from(Utc::now().timestamp_subsec_nanos() % 2_147_483_647));
            let mut sets: Vec<Value> = obj
                .get("set")
                .and_then(Value::as_array)
                .cloned()
                .unwrap_or_default()
                .into_iter()
                .filter(|v| {
                    v.as_str()
                        .is_none_or(|s| !seed_nodes.iter().any(|n| s.starts_with(&format!("{n}.seed="))))
                })
                .collect();
            for n in &seed_nodes {
                sets.push(json!(format!("{n}.seed={new_seed}")));
            }
            obj.insert("set".to_string(), Value::Array(sets));
            obj.insert("recast_seed".to_string(), json!(new_seed));
        }
        obj.insert("recast_of".to_string(), json!(job_id));
        obj.insert("target".to_string(), json!("remote"));

        if job.payload.get("cloud_review").and_then(Value::as_str) == Some("pending") {
            let mut old = job.payload.clone();
            if let Some(o) = old.as_object_mut() {
                o.insert("cloud_review".to_string(), json!("rejected"));
            }
            let _ = conn.execute(
                "UPDATE gpu_jobs SET payload_json = ?2, updated_at = ?3 WHERE id = ?1",
                params![job_id, old.to_string(), Utc::now().to_rfc3339()],
            );
        }
        drop(conn);
        self.enqueue(EnqueueGpuJobInput {
            project_id: job.project_id,
            worker_kind: "comfyui".to_string(),
            payload,
        })
    }

    pub fn save_cloud_config(&self, input: SaveComfyCloudConfigInput) -> Result<ComfyCloudConfig, String> {
        let conn = open_db_with_retry(&self.db_path)?;
        if self.cloud.session_live() {
            let cur = get_comfy_cloud_config(&conn).connect_mode;
            let changes_mode = input.connect_mode.as_deref().is_some_and(|m| !m.trim().eq_ignore_ascii_case(&cur))
                || input.connection_input.as_deref().is_some_and(|s| !s.trim().is_empty())
                || input.remote_url.as_deref().is_some_and(|s| !s.trim().is_empty());
            if changes_mode {
                return Err("Đang có lượt mây chạy — bấm ⏹ Dừng & trả máy trước khi đổi cách nối mây.".to_string());
            }
        }
        let prev_url = get_comfy_cloud_config(&conn).remote_url;
        let saved = save_comfy_cloud_config(&conn, input)?;
        if saved.remote_url != prev_url {
            self.remote_batch_had_failure.store(false, Ordering::SeqCst);
            self.unsettled_remote_dirs
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .clear();
        }
        Ok(saved)
    }

    pub async fn probe_cloud_endpoint(&self) -> Result<ComfyCloudProbeResult, String> {
        let this = self.clone();
        let (cfg, ep_res) = tokio::task::spawn_blocking(move || -> Result<_, String> {
            let conn = open_db_with_retry(&this.db_path)?;
            Ok((get_comfy_cloud_config(&conn), this.resolve_lane_endpoint(&conn)))
        })
        .await
        .map_err(|e| format!("Lỗi đọc cấu hình Trạm Mây: {e}"))??;

        let ep = ep_res?;
        probe_remote_comfy_endpoint(&ep, &cfg.target).await
    }

    pub async fn shutdown_cloud_endpoint(
        &self,
        reason: Option<String>,
        force: bool,
    ) -> Result<ComfyCloudShutdownResult, String> {
        let this = self.clone();
        let ep = tokio::task::spawn_blocking(move || -> Result<ResolvedRemoteEndpoint, String> {
            let conn = open_db_with_retry(&this.db_path)?;
            if !force {
                let active_remote = count_active_or_queued_remote_jobs(&conn);
                if active_remote > 0 {
                    return Err(format!(
                        "Đang có {active_remote} tác vụ trên Làn Remote đang chạy hoặc chờ — hãy bấm Dừng/Hủy tác vụ đó trước khi tắt Colab để không mất kết quả dở dang."
                    ));
                }
            }
            this.resolve_lane_endpoint(&conn)
        })
        .await
        .map_err(|e| format!("Lỗi đọc cấu hình tắt Trạm Mây: {e}"))??;

        let clean_reason = reason
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .unwrap_or("akunarch_manual");
        let out = shutdown_remote_comfy_endpoint(&ep, clean_reason).await?;
        self.remote_batch_had_failure.store(false, Ordering::SeqCst);
        self.unsettled_remote_dirs
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .clear();
        Ok(out)
    }

    pub fn enqueue(&self, input: EnqueueGpuJobInput) -> Result<GpuJobRow, String> {
        let worker_kind = input.worker_kind.trim().to_ascii_lowercase();
        if !VALID_WORKER_KINDS.contains(&worker_kind.as_str()) {
            return Err(format!(
                "Worker '{}' không hợp lệ. Chỉ chấp nhận: {}",
                input.worker_kind,
                VALID_WORKER_KINDS.join(", ")
            ));
        }
        let conn = open_db_with_retry(&self.db_path)?;
        let sanitized_payload = sanitize_job_payload_for_db(&conn, &worker_kind, &input.payload)?;
        let is_remote = is_remote_comfy_job(&worker_kind, &sanitized_payload);

        // Khi bắt đầu một mẻ mới trên Làn Remote (không còn job nào đang chạy hoặc xếp hàng),
        // đặt lại cờ lỗi mẻ trước để lần thử lại thành công vẫn tự tắt Colab khi xong hết.
        if is_remote
            && self.active_remote_jobs_counter.load(Ordering::SeqCst) == 0
            && count_queued_remote_jobs(&conn) == 0
        {
            self.remote_batch_had_failure.store(false, Ordering::SeqCst);
        }

        let resolved_project_id = match input.project_id {
            Some(pid) => Some(pid),
            None => sanitized_payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .and_then(|slug| {
                    conn.query_row(
                        "SELECT id FROM projects WHERE slug = ?1",
                        params![slug],
                        |r| r.get::<_, i64>(0),
                    )
                    .ok()
                }),
        };
        let now = Utc::now().to_rfc3339();
        let payload_str = serde_json::to_string(&sanitized_payload).unwrap_or_else(|_| "{}".to_string());

        conn.execute(
            "INSERT INTO gpu_jobs (
                project_id, worker_kind, payload_json, status, progress_pct,
                vram_peak_mb, output_path, error_log, created_at, updated_at
             )
             VALUES (?1, ?2, ?3, 'queued', 0.0, 0, '', '', ?4, ?4)",
            params![resolved_project_id, worker_kind, payload_str, now],
        )
        .map_err(|e| format!("Không thêm được tác vụ vào hàng đợi gpu_jobs: {e}"))?;

        let job_id = conn.last_insert_rowid();
        let row = get_gpu_job_by_id(&conn, job_id)?;
        if is_remote {
            self.remote_wakeup.notify_one();
        } else {
            self.wakeup.notify_one();
        }
        Ok(row)
    }

    pub fn cancel_queued(&self, job_id: i64) -> Result<GpuJobRow, String> {
        self.cancel_job(job_id)
    }

    pub fn cancel_job(&self, job_id: i64) -> Result<GpuJobRow, String> {
        let conn = open_db_with_retry(&self.db_path)?;
        let now = Utc::now().to_rfc3339();
        let changed = conn
            .execute(
                "UPDATE gpu_jobs
                 SET status = 'cancelled', updated_at = ?2
                 WHERE id = ?1 AND status = 'queued'",
                params![job_id, now],
            )
            .map_err(|e| format!("Lỗi hủy tác vụ #{job_id}: {e}"))?;
        if changed > 0 {
            self.vram_hold_started
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .remove(&job_id);
            return get_gpu_job_by_id(&conn, job_id);
        }

        let signaled_running = {
            let guard = self
                .running_cancel
                .lock()
                .unwrap_or_else(|e| e.into_inner());
            if let Some((ref notify, ref flag)) = guard.get(&job_id) {
                flag.store(true, Ordering::SeqCst);
                notify.notify_waiters();
                true
            } else {
                false
            }
        };
        if signaled_running {
            self.vram_hold_started
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .remove(&job_id);
            let _ = conn.execute(
                "UPDATE gpu_jobs
                 SET status = 'cancelled',
                     error_log = 'Đã gửi tín hiệu hủy tác vụ đang chạy và thu hồi tiến trình con.',
                     updated_at = ?2
                 WHERE id = ?1 AND status = 'running'",
                params![job_id, now],
            );
            return get_gpu_job_by_id(&conn, job_id);
        }

        Err(format!(
            "Tác vụ #{job_id} không còn ở trạng thái 'queued' hoặc 'running' nên không thể hủy."
        ))
    }

    pub fn get_job(&self, job_id: i64) -> Result<GpuJobRow, String> {
        let conn = open_db_with_retry(&self.db_path)?;
        get_gpu_job_by_id(&conn, job_id)
    }

    pub fn list_jobs(&self, limit: usize) -> Result<Vec<GpuJobRow>, String> {
        let conn = open_db_with_retry(&self.db_path)?;
        list_gpu_jobs(&conn, limit)
    }

    fn note_queued_wait(&self, job_id: i64, reason: &str) {
        if let Ok(conn) = open_db_with_retry(&self.db_path) {
            let _ = conn.execute(
                "UPDATE gpu_jobs SET error_log = ?2 WHERE id = ?1 AND status = 'queued'",
                params![job_id, reason],
            );
        }
    }

    /// `(Some(lý do), notified_ui)` nếu VRAM trống vẫn thiếu SAU khi app tự xả phần của mình (/free :8187 + nhường sân khấu WebGL).
    async fn heavy_job_vram_gate(&self, kind: &str, job_id: i64) -> (Option<String>, bool) {
        if low_vram_hold_reason(MIN_FREE_VRAM_MB_FOR_HEAVY_JOB, &self.free_vram_reader)
            .await
            .is_none()
        {
            return (None, false);
        }
        let first_hold = self.vram_hold_started.lock().unwrap_or_else(|e| e.into_inner()).is_empty();
        let _ = release_comfyui_vram_guarded(
            &self.internal_comfyui_url,
            &self.personal_comfyui_url,
            self.personal_lock_path.as_deref(),
            &self.filmforge_comfyui_url,
        )
        .await;
        let mut notified_ui = false;
        if first_hold {
            if let Some(notify) = self.job_start_notifier.get() {
                if notify(json!({ "kind": kind, "job_id": job_id })) {
                    notified_ui = true;
                    tokio::time::sleep(std::time::Duration::from_millis(500)).await;
                }
            }
        }
        (
            low_vram_hold_reason(MIN_FREE_VRAM_MB_FOR_HEAVY_JOB, &self.free_vram_reader).await,
            notified_ui,
        )
    }

    fn claim_queued_job_row(
        &self,
        job_id: i64,
    ) -> Result<Option<(Arc<Notify>, Arc<AtomicBool>)>, ()> {
        // REM-23: gán running_cancel NGAY TRƯỚC khi UPDATE status = 'running' để cancel_job không bị khe hở giữa DB và token.
        let cancel_notify = Arc::new(Notify::new());
        let cancel_flag = Arc::new(AtomicBool::new(false));
        {
            let mut rg = self
                .running_cancel
                .lock()
                .unwrap_or_else(|e| e.into_inner());
            rg.insert(job_id, (cancel_notify.clone(), cancel_flag.clone()));
        }
        // BUG-04: chỉ chuyển sang 'running' nếu dòng vẫn đang ở 'queued' (tránh chạy nhầm job vừa bị hủy)
        let claimed_rows = match open_db_with_retry(&self.db_path) {
            Ok(conn) => {
                let now = Utc::now().to_rfc3339();
                conn.execute(
                    "UPDATE gpu_jobs
                     SET status = 'running', progress_pct = 15.0, error_log = '', updated_at = ?2
                     WHERE id = ?1 AND status = 'queued'",
                    params![job_id, now],
                )
                .unwrap_or(0)
            }
            Err(_) => {
                self.running_cancel
                    .lock()
                    .unwrap_or_else(|e| e.into_inner())
                    .remove(&job_id);
                return Err(());
            }
        };
        if claimed_rows == 0 {
            self.running_cancel
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .remove(&job_id);
            return Ok(None);
        }
        Ok(Some((cancel_notify, cancel_flag)))
    }

    /// Acquires the single GPU supervisor mutex, guarantees exclusive execution,
    /// switches VRAM cleanly when changing heavy worker families, and updates `gpu_jobs`.
    pub async fn try_process_next_queued_job(&self) -> bool {
        let mut last_worker_guard = self.gpu_mutex.lock().await;

        let candidates: Vec<(i64, Option<i64>, String, Value)> = {
            let Ok(conn) = open_db_with_retry(&self.db_path) else {
                self.schedule_delayed_wakeup(2000);
                return false;
            };
            let sql = format!(
                "SELECT id, project_id, worker_kind, payload_json
                 FROM gpu_jobs
                 WHERE status = 'queued'
                   AND NOT ({REMOTE_COMFY_SQL_CLAUSE})
                 ORDER BY id ASC
                 LIMIT 32"
            );
            let Ok(mut stmt) = conn.prepare(&sql) else {
                self.schedule_delayed_wakeup(2000);
                return false;
            };
            let rows = stmt.query_map([], |r| {
                let id: i64 = r.get(0)?;
                let project_id: Option<i64> = r.get(1)?;
                let worker_kind: String = r.get(2)?;
                let payload_str: String = r.get(3)?;
                let payload: Value = serde_json::from_str(&payload_str).unwrap_or_else(|_| json!({}));
                Ok((id, project_id, worker_kind, payload))
            });
            match rows {
                Ok(it) => it.filter_map(Result::ok).collect(),
                Err(_) => Vec::new(),
            }
        };
        if candidates.is_empty() {
            self.vram_hold_started
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .clear();
            return false;
        }
        {
            let cand_ids: std::collections::HashSet<i64> =
                candidates.iter().map(|c| c.0).collect();
            self.vram_hold_started
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .retain(|id, _| cand_ids.contains(id));
        }

        // Anh đang dùng ComfyUI riêng (:8189) hoặc FilmForge (:8188) có job trong /queue → giữ MỌI job ở 'queued', 5s sau thử lại.
        if let Some(wait_reason) = external_comfyui_busy_reason(
            &self.personal_comfyui_url,
            self.personal_lock_path.as_deref(),
            &self.filmforge_comfyui_url,
        )
        .await
        {
            self.note_queued_wait(candidates[0].0, wait_reason);
            self.schedule_delayed_wakeup(5000);
            return false;
        }

        // Card còn quá ít VRAM trống (model nằm lại trong VRAM của app khác khi /queue rỗng) chỉ giữ job NẶNG;
        // job nhẹ phía sau vẫn được chọn để không bị chặn đầu hàng.
        let mut vram_gate: Option<Option<String>> = None;
        let mut already_notified_ui = false;
        let mut picked = None;
        for cand in candidates {
            if !is_heavy_gpu_worker(&cand.2) {
                picked = Some(cand);
                break;
            }
            if vram_gate.is_none() {
                let (reason_opt, notified) = self.heavy_job_vram_gate(&cand.2, cand.0).await;
                vram_gate = Some(reason_opt);
                already_notified_ui = notified;
            }
            match vram_gate.as_ref().and_then(|g| g.as_deref()) {
                None => {
                    self.vram_hold_started.lock().unwrap_or_else(|e| e.into_inner()).remove(&cand.0);
                    picked = Some(cand);
                    break;
                }
                Some(reason) => {
                    let started = *self
                        .vram_hold_started
                        .lock()
                        .unwrap_or_else(|e| e.into_inner())
                        .entry(cand.0)
                        .or_insert_with(std::time::Instant::now);
                    if started.elapsed() >= VRAM_HOLD_MAX {
                        eprintln!(
                            "[gpu_queue] job #{} chờ VRAM quá {} phút, chạy tiếp (fail-open): {reason}",
                            cand.0,
                            VRAM_HOLD_MAX.as_secs() / 60
                        );
                        self.vram_hold_started.lock().unwrap_or_else(|e| e.into_inner()).remove(&cand.0);
                        picked = Some(cand);
                        break;
                    }
                    self.note_queued_wait(cand.0, reason);
                }
            }
        }
        let Some((job_id, project_id, worker_kind, mut payload)) = picked else {
            self.schedule_delayed_wakeup(5000);
            return false;
        };

        populate_project_slug_from_id(&self.db_path, project_id, &mut payload);

        let (cancel_notify, cancel_flag) = match self.claim_queued_job_row(job_id) {
            Ok(Some(pair)) => pair,
            Ok(None) => return true,
            Err(()) => {
                self.schedule_delayed_wakeup(2000);
                return false;
            }
        };

        let cancel_token = WorkerCancelToken {
            notify: cancel_notify.clone(),
            cancelled: cancel_flag.clone(),
            personal_comfyui_url: (*self.personal_comfyui_url).clone(),
            personal_lock_path: self.personal_lock_path.clone(),
            filmforge_comfyui_url: (*self.filmforge_comfyui_url).clone(),
            warnings: Default::default(),
        };
        let job_warnings = cancel_token.warnings.clone();

        let prev_active = self.active_jobs_counter.fetch_add(1, Ordering::SeqCst);
        debug_assert_eq!(prev_active, 0, "Single-Mutex GPU Supervisor violated!");

        // Automatic VRAM flush before switching between heavy GPU models
        let is_heavy_gpu = is_heavy_gpu_worker(&worker_kind);
        let mode_str = payload
            .get("mode")
            .and_then(Value::as_str)
            .unwrap_or("probe")
            .to_string();
        if is_heavy_gpu {
            if let Some(prev) = last_worker_guard.as_deref() {
                if prev != worker_kind {
                    let _ = release_comfyui_vram_guarded(
                        &self.internal_comfyui_url,
                        &self.personal_comfyui_url,
                        self.personal_lock_path.as_deref(),
                        &self.filmforge_comfyui_url,
                    )
                    .await;
                }
            }
            *last_worker_guard = Some(worker_kind.clone());
            // B2: báo UI tháo sân khấu WebGL (nhường VRAM) rồi chờ một nhịp trước khi nạp model nặng.
            // Ngoại lệ: `render_preview_card` nền khi VRAM trống dư dả (>= 4GB, chưa kích hoạt heavy_job_vram_gate)
            // không gỡ 3D đang mở của người dùng; nếu thiếu VRAM thì heavy_job_vram_gate đã phát sự kiện rồi.
            if !already_notified_ui && mode_str != "render_preview_card" {
                if let Some(notify) = self.job_start_notifier.get() {
                    if notify(json!({ "kind": worker_kind, "job_id": job_id, "mode": mode_str })) {
                        tokio::time::sleep(std::time::Duration::from_millis(500)).await;
                    }
                }
            }
        }

        // B2 (sửa P2-2): lấy mẫu VRAM mỗi 1 s TRONG lúc job chạy → đỉnh thật của toàn máy và của nhóm worker
        let vram_before = probe_vram_with_app().await;
        let peak = VramPeak::new(vram_before.used_mb, vram_before.worker_used_mb);
        let sampler = async {
            loop {
                tokio::time::sleep(std::time::Duration::from_secs(1)).await;
                peak.observe(&probe_vram_with_app().await);
            }
        };
        let exec_result = tokio::select! {
            r = execute_worker_step(&self.db_path, &worker_kind, &payload, &cancel_token) => r,
            _ = sampler => unreachable!(),
        };

        {
            let mut rg = self
                .running_cancel
                .lock()
                .unwrap_or_else(|e| e.into_inner());
            rg.remove(&job_id);
        }
        let was_cancelled = cancel_flag.load(Ordering::SeqCst)
            || matches!(&exec_result, Err(m) if m == CANCELLED_SENTINEL);

        peak.observe(&probe_vram_with_app().await);
        let peak_mb = peak.machine_mb();
        if let Some(obj) = payload.as_object_mut() {
            obj.insert("worker_vram_peak_mb".to_string(), json!(peak.worker_mb()));
        }

        // Release VRAM after heavy step if requested or on completion/cancellation of ComfyUI step
        if worker_kind == "comfyui" && (was_cancelled || exec_result.is_err()) {
            interrupt_internal_comfyui(&self.internal_comfyui_url).await;
        }
        if worker_kind == "comfyui"
            || payload
                .get("release_vram_after")
                .and_then(Value::as_bool)
                .unwrap_or(false)
        {
            let _ = release_comfyui_vram_guarded(
                &self.internal_comfyui_url,
                &self.personal_comfyui_url,
                self.personal_lock_path.as_deref(),
                &self.filmforge_comfyui_url,
            )
            .await;
        }

        self.active_jobs_counter.fetch_sub(1, Ordering::SeqCst);

        let slug_for_notify = payload
            .get("project_slug")
            .and_then(Value::as_str)
            .unwrap_or("")
            .to_string();

        if !was_cancelled {
            if let Ok(output_path) = &exec_result {
                for (kind, next_payload) in follow_up_jobs(&mode_str, output_path, &slug_for_notify) {
                    let _ = self.enqueue(EnqueueGpuJobInput {
                        project_id,
                        worker_kind: kind,
                        payload: next_payload,
                    });
                }
            }
        }

        let final_status = if was_cancelled {
            "cancelled"
        } else if exec_result.is_ok() {
            "completed"
        } else {
            "failed"
        };

        if let Ok(conn) = open_db_with_retry(&self.db_path) {
            let now = Utc::now().to_rfc3339();
            if was_cancelled {
                let _ = conn.execute(
                    "UPDATE gpu_jobs
                     SET status = 'cancelled', vram_peak_mb = ?2,
                         error_log = 'Đã hủy tác vụ và thu hồi toàn bộ tiến trình con.',
                         updated_at = ?3, payload_json = ?4
                     WHERE id = ?1",
                    params![job_id, peak_mb, now, payload.to_string()],
                );
            } else {
                match exec_result {
                    Ok(output_path) => {
                        let _ = conn.execute(
                            "UPDATE gpu_jobs
                             SET status = 'completed', progress_pct = 100.0, vram_peak_mb = ?2,
                                 output_path = ?3, error_log = ?6, updated_at = ?4, payload_json = ?5
                             WHERE id = ?1",
                            params![
                                job_id,
                                peak_mb,
                                output_path,
                                now,
                                payload.to_string(),
                                format_job_warnings(&job_warnings.lock().unwrap_or_else(|e| e.into_inner()))
                            ],
                        );
                    }
                    Err(err_msg) => {
                        let _ = conn.execute(
                            "UPDATE gpu_jobs
                             SET status = 'failed', vram_peak_mb = ?2, error_log = ?3, updated_at = ?4,
                                 payload_json = ?5
                             WHERE id = ?1",
                            params![job_id, peak_mb, err_msg, now, payload.to_string()],
                        );
                    }
                }
            }
        }

        if let Some(notify_done) = self.job_finish_notifier.get() {
            let _ = notify_done(json!({
                "job_id": job_id,
                "kind": worker_kind,
                "mode": mode_str,
                "status": final_status,
                "project_slug": slug_for_notify,
            }));
        }

        true
    }

    /// Làn Remote độc lập (`remote_mutex`) dành riêng cho `comfy_workflow` có `"target": "remote"`:
    /// - Không khóa `gpu_mutex` (chạy song song với Blender / Hunyuan3D nội bộ).
    /// - Không bị chặn bởi `:8189`, `:8188` hay `nvidia-smi` máy nhà.
    /// - Không phát `job_start_notifier` (không tháo sân khấu WebGL 3D đang mở), không gọi `/free` hay `/interrupt` lên `:8187`.
    /// - Đọc URL & Bearer Token từ `studio_settings` tại thời điểm chạy, truyền khóa qua biến môi trường `AKUNARCH_COMFY_TOKEN`.
    /// - Giữ nóng mô hình cùng workflow trên Colab (`Ruling #4`), chỉ gọi `POST /free` khi đổi sang file workflow khác hoặc có `release_vram_after = true`.
    /// - Khi xử lý xong hết hàng đợi Remote (không có job lỗi hay `prompt_id` dở dang chờ nối lại và `auto_shutdown == true`), tự gửi `POST /selorson/shutdown` kèm `{"reason": "akunarch_done"}`.
    pub async fn try_process_next_remote_job(&self) -> bool {
        let mut last_remote_guard = self.remote_mutex.lock().await;

        // Đợt 2: chỉ nhận việc anh đã tick đẩy; SSH chưa `ready` thì chờ cầu nối đánh thức; chạm trần chi thì dừng hỏi anh.
        let candidate: Option<(i64, Option<i64>, String, Value)> = {
            let Ok(conn) = open_db_with_retry(&self.db_path) else {
                self.schedule_remote_delayed_wakeup(2000);
                return false;
            };
            self.prune_approved(&conn);
            let approved = self.cloud.approved_ids();
            if approved.is_empty() {
                return false;
            }
            if get_comfy_cloud_config(&conn).connect_mode != "manual" && self.cloud.ephemeral().is_none() {
                return false;
            }
            if self.cloud.check_budget_pause() {
                self.cloud.notify_change();
                return false;
            }
            let sql = format!(
                "SELECT id, project_id, worker_kind, payload_json
                 FROM gpu_jobs
                 WHERE status = 'queued'
                   AND ({REMOTE_COMFY_SQL_CLAUSE})
                 ORDER BY id ASC"
            );
            let Ok(mut stmt) = conn.prepare(&sql) else {
                self.schedule_remote_delayed_wakeup(2000);
                return false;
            };
            let rows = stmt.query_map([], |r| {
                let id: i64 = r.get(0)?;
                let project_id: Option<i64> = r.get(1)?;
                let worker_kind: String = r.get(2)?;
                let payload_str: String = r.get(3)?;
                let payload: Value = serde_json::from_str(&payload_str).unwrap_or_else(|_| json!({}));
                Ok((id, project_id, worker_kind, payload))
            });
            rows.ok()
                .and_then(|it| it.flatten().find(|(id, ..)| approved.contains(id)))
        };

        let Some((job_id, project_id, worker_kind, mut payload)) = candidate else {
            return false;
        };

        populate_project_slug_from_id(&self.db_path, project_id, &mut payload);

        let (cancel_notify, cancel_flag) = match self.claim_queued_job_row(job_id) {
            Ok(Some(pair)) => pair,
            Ok(None) => return true,
            Err(()) => {
                self.schedule_remote_delayed_wakeup(2000);
                return false;
            }
        };

        let cancel_token = WorkerCancelToken {
            notify: cancel_notify.clone(),
            cancelled: cancel_flag.clone(),
            personal_comfyui_url: String::new(),
            personal_lock_path: None,
            filmforge_comfyui_url: String::new(),
            warnings: Default::default(),
        };
        let job_warnings = cancel_token.warnings.clone();

        let prev_remote = self.active_remote_jobs_counter.fetch_add(1, Ordering::SeqCst);
        debug_assert_eq!(prev_remote, 0, "Remote-Mutex Supervisor violated!");
        // Bỏ khỏi danh sách đã đẩy SAU khi tăng bộ đếm, để lệnh trả máy không chen vào khe giữa.
        self.cloud.remove_approved(job_id);

        let resolved_ep = open_db_with_retry(&self.db_path)
            .and_then(|conn| self.resolve_lane_endpoint(&conn));
        let out_dir_res = resolve_comfy_out_dir(&self.db_path, &payload);
        let cur_wf_key = payload
            .get("workflow")
            .and_then(Value::as_str)
            .map(|s| s.trim().to_ascii_lowercase())
            .unwrap_or_default();
        let release_after = payload
            .get("release_vram_after")
            .and_then(Value::as_bool)
            .unwrap_or(false);

        let exec_result = match (&resolved_ep, &out_dir_res) {
            (Ok(ep), Ok(out_dir)) => {
                if let Some((ref prev_base, ref prev_wf)) = *last_remote_guard {
                    if prev_base == &ep.parsed.base_url
                        && !prev_wf.is_empty()
                        && !cur_wf_key.is_empty()
                        && prev_wf != &cur_wf_key
                    {
                        free_remote_comfyui(ep).await;
                    }
                }
                let res =
                    execute_remote_comfy_workflow(job_id, &payload, ep, out_dir, &cancel_token)
                        .await;
                *last_remote_guard = if release_after {
                    None
                } else {
                    Some((ep.parsed.base_url.clone(), cur_wf_key))
                };
                res
            }
            (Err(e), _) => Err(e.clone()),
            (_, Err(e)) => Err(e.clone()),
        };

        {
            let mut rg = self
                .running_cancel
                .lock()
                .unwrap_or_else(|e| e.into_inner());
            rg.remove(&job_id);
        }

        let was_cancelled = cancel_flag.load(Ordering::SeqCst)
            || matches!(&exec_result, Err(m) if m == CANCELLED_SENTINEL);

        if was_cancelled {
            if let Ok(ref out_dir) = out_dir_res {
                cleanup_cancelled_remote_job_files(out_dir, job_id);
            }
            if let Ok(ref ep) = resolved_ep {
                interrupt_remote_comfyui(ep).await;
            }
        } else if exec_result.is_err() {
            self.remote_batch_had_failure.store(true, Ordering::SeqCst);
            if let (Ok(ep), Ok(out_dir)) = (&resolved_ep, &out_dir_res) {
                if has_live_resumable_entries(out_dir, &ep.parsed.base_url) {
                    self.unsettled_remote_dirs
                        .lock()
                        .unwrap_or_else(|e| e.into_inner())
                        .insert(out_dir.clone());
                }
            }
        }

        self.active_remote_jobs_counter.fetch_sub(1, Ordering::SeqCst);

        // Kết quả `.glb` từ mây về ở trạng thái chờ anh duyệt (xoay coi 4 góc → Gắn / Đúc lại).
        if !was_cancelled {
            if let (Ok(out), Some(obj)) = (&exec_result, payload.as_object_mut()) {
                if out.to_ascii_lowercase().ends_with(".glb") {
                    obj.insert("cloud_review".to_string(), json!("pending"));
                }
            }
        }

        // Làn Remote chiếm 0 MB VRAM máy nhà; đảm bảo tuyệt đối không đóng băng URL/Token vào payload_json
        if let Some(obj) = payload.as_object_mut() {
            strip_forbidden_secret_keys(obj);
            obj.insert("worker_vram_peak_mb".to_string(), json!(0));
        }
        let tok_for_redact = resolved_ep
            .as_ref()
            .ok()
            .and_then(|ep| ep.bearer_token.as_deref());

        let slug_for_notify = payload
            .get("project_slug")
            .and_then(Value::as_str)
            .unwrap_or("")
            .to_string();

        let final_status = if was_cancelled {
            "cancelled"
        } else if exec_result.is_ok() {
            "completed"
        } else {
            "failed"
        };

        if let Ok(conn) = open_db_with_retry(&self.db_path) {
            let now = Utc::now().to_rfc3339();
            if was_cancelled {
                let _ = conn.execute(
                    "UPDATE gpu_jobs
                     SET status = 'cancelled', vram_peak_mb = 0,
                         error_log = 'Đã hủy tác vụ trên Làn Remote và ngắt tiến trình trên Colab.',
                         updated_at = ?2, payload_json = ?3
                     WHERE id = ?1",
                    params![job_id, now, payload.to_string()],
                );
            } else {
                match &exec_result {
                    Ok(output_path) => {
                        let raw_warn = format_job_warnings(
                            &job_warnings.lock().unwrap_or_else(|e| e.into_inner()),
                        );
                        let clean_warn = redact_comfy_secrets(&raw_warn, tok_for_redact);
                        let _ = conn.execute(
                            "UPDATE gpu_jobs
                             SET status = 'completed', progress_pct = 100.0, vram_peak_mb = 0,
                                 output_path = ?2, error_log = ?5, updated_at = ?3, payload_json = ?4
                             WHERE id = ?1",
                            params![job_id, output_path, now, payload.to_string(), clean_warn],
                        );
                    }
                    Err(err_msg) => {
                        let clean_err = redact_comfy_secrets(err_msg, tok_for_redact);
                        let _ = conn.execute(
                            "UPDATE gpu_jobs
                             SET status = 'failed', vram_peak_mb = 0, error_log = ?2, updated_at = ?3,
                                 payload_json = ?4
                             WHERE id = ?1",
                            params![job_id, clean_err, now, payload.to_string()],
                        );
                    }
                }
            }
        }

        if let Some(notify_done) = self.job_finish_notifier.get() {
            let _ = notify_done(json!({
                "job_id": job_id,
                "kind": worker_kind,
                "mode": "comfy_workflow",
                "target": "remote",
                "status": final_status,
                "project_slug": slug_for_notify,
            }));
        }

        // Job thành công và hết việc anh đã đẩy (không có job lỗi hay prompt_id dở dang chờ nối lại):
        // trả máy ngay (`POST /selorson/shutdown` `akunarch_done`) hoặc giữ máy chờ duyệt theo cài đặt.
        if !was_cancelled && exec_result.is_ok() {
            drop(last_remote_guard);
            self.release_cloud_when_idle("akunarch_done").await;
        }
        self.cloud.notify_change();

        true
    }

    pub async fn hardware_report(&self) -> HardwareStackReport {
        let vram = probe_vram_with_app().await;
        let active_mutex_locked = self.gpu_mutex.try_lock().is_err();
        let remote_mutex_locked = self.remote_mutex.try_lock().is_err();
        let db_path = self.db_path.clone();

        let ((queued_count, running_count, remote_queued_count, remote_running_count), tools) =
            tokio::task::spawn_blocking(move || {
                let counts = open_akunarch_db_at(&db_path)
                    .ok()
                    .map(|conn| {
                        let q: i64 = conn
                            .query_row(
                                "SELECT COUNT(*) FROM gpu_jobs WHERE status = 'queued'",
                                [],
                                |r| r.get(0),
                            )
                            .unwrap_or(0);
                        let r: i64 = conn
                            .query_row(
                                "SELECT COUNT(*) FROM gpu_jobs WHERE status = 'running'",
                                [],
                                |r| r.get(0),
                            )
                            .unwrap_or(0);
                        let rq = count_queued_remote_jobs(&conn);
                        let rr = count_running_remote_jobs(&conn);
                        (q, r, rq, rr)
                    })
                    .unwrap_or((0, 0, 0, 0));

                let py_cuda = resolve_python_cuda_bin();
                let blender_exe = resolve_blender_bin();
                let ffmpeg_exe = resolve_ffmpeg_bin();
                let vieneu_py = resolve_repo_venv_python("VieNeu-TTS");
                let omnivoice_py = resolve_repo_venv_python("OmniVoice");
                let mc_bin = resolve_bin_tool("materialcraft-cli.exe");
                let ec_bin = resolve_bin_tool("effectcraft-cli.exe");
                let fc_bin = resolve_bin_tool("filmcraft-cli.exe");
                let au_bin = resolve_bin_tool("akunarch-audio-cli.exe");

                let tool_list = vec![
                    probe_file_tool(
                        "python_cuda",
                        "Python 3.11 + PyTorch CUDA (.venv)",
                        &py_cuda,
                        "Sẵn sàng cho Hunyuan3D-2 fp16 & WorldGen",
                    ),
                    probe_file_tool(
                        "blender_52",
                        "Blender 5.2 Headless Cycles OptiX",
                        &blender_exe,
                        "Sẵn sàng lắp ráp & nướng AO .glb Draco",
                    ),
                    probe_file_tool(
                        "ffmpeg",
                        "FFmpeg Render Pipeline",
                        &ffmpeg_exe,
                        "Sẵn sàng mã hóa Video Intro & Phim .mp4",
                    ),
                    probe_file_tool(
                        "cowriter_ro",
                        "Kho Thánh Tích Co-Writer (SQLITE_OPEN_READ_ONLY)",
                        crate::cowriter_bridge::cowriter_db_path()
                            .to_string_lossy()
                            .as_ref(),
                        "Khóa chỉ đọc 100% — bảo vệ tuyệt đối Co-Writer",
                    ),
                    probe_file_tool(
                        "tts_vieneu",
                        "VieNeu-TTS v3 Turbo (.venv + D:\\hf-cache)",
                        &vieneu_py,
                        "Sẵn sàng lồng tiếng Việt phương ngữ Nam Bộ offline",
                    ),
                    probe_file_tool(
                        "tts_omnivoice",
                        "OmniVoice Multilingual fp16 (.venv + D:\\hf-cache)",
                        &omnivoice_py,
                        "Sẵn sàng lồng tiếng Anh & đa ngôn ngữ 24kHz offline",
                    ),
                    probe_file_tool(
                        "sidecar_materialcraft",
                        "Sidecar: materialcraft-cli.exe (Zero-OOM)",
                        &mc_bin,
                        "Sẵn sàng (CPU SIMD PBR 16-bit · materialcraft-cli)",
                    ),
                    probe_file_tool(
                        "sidecar_effectcraft",
                        "Sidecar: effectcraft-cli.exe (Zero-OOM)",
                        &ec_bin,
                        "Sẵn sàng (Cổ ngữ SVG / VFX RGBA · effectcraft-cli 0.23)",
                    ),
                    probe_file_tool(
                        "sidecar_filmcraft",
                        "Sidecar: filmcraft-cli.exe (Zero-OOM)",
                        &fc_bin,
                        "Sẵn sàng (Timeline đa lớp & Probe .mp4 · filmcraft-cli 0.17)",
                    ),
                    probe_file_tool(
                        "sidecar_audio",
                        "Sidecar: akunarch-audio-cli.exe (ToneForge DSP)",
                        &au_bin,
                        "Sẵn sàng (ToneForge DSP EQ + Limiter -14.0 LUFS)",
                    ),
                ];
                (counts, tool_list)
            })
            .await
            .unwrap_or(((0, 0, 0, 0), Vec::new()));

        HardwareStackReport {
            vram,
            tools,
            active_mutex_locked,
            queued_count,
            running_count,
            remote_mutex_locked,
            remote_queued_count,
            remote_running_count,
        }
    }
}

fn probe_file_tool(id: &str, label: &str, path: &str, note: &str) -> ToolProbeItem {
    ToolProbeItem {
        id: id.to_string(),
        label: label.to_string(),
        path_or_url: path.to_string(),
        available: Path::new(path).is_file(),
        stage_note: note.to_string(),
    }
}

fn find_exe_on_path(exe_name: &str) -> Option<PathBuf> {
    let path_var = std::env::var_os("PATH")?;
    for dir in std::env::split_paths(&path_var) {
        let cand = dir.join(exe_name);
        if cand.is_file() {
            return Some(cand);
        }
    }
    None
}

pub fn resolve_bin_tool(name: &str) -> String {
    if let Ok(env_dir) = std::env::var("AKUNARCH_BIN_DIR") {
        let p = PathBuf::from(env_dir.trim()).join(name);
        if p.is_file() {
            return p.to_string_lossy().to_string();
        }
    }
    let install_cand = crate::db::akunarch_install_root().join("bin").join(name);
    if install_cand.is_file() {
        return install_cand.to_string_lossy().to_string();
    }
    let dev_cand = Path::new(r"E:\Akunarch\bin").join(name);
    if dev_cand.is_file() {
        return dev_cand.to_string_lossy().to_string();
    }
    install_cand.to_string_lossy().to_string()
}

pub fn resolve_script_path(rel: &str) -> String {
    let install_cand = crate::db::akunarch_install_root()
        .join("bin")
        .join("scripts")
        .join(rel);
    if install_cand.is_file() {
        return install_cand.to_string_lossy().to_string();
    }
    Path::new(r"E:\Akunarch\bin\scripts")
        .join(rel)
        .to_string_lossy()
        .to_string()
}

pub fn resolve_ffmpeg_bin() -> String {
    if let Ok(v) = std::env::var("AKUNARCH_FFMPEG_BIN") {
        let t = v.trim();
        if !t.is_empty() && Path::new(t).is_file() {
            return t.to_string();
        }
    }
    let mut candidates = Vec::new();
    if let Some(up) = std::env::var_os("USERPROFILE") {
        candidates.push(PathBuf::from(up).join(".local").join("bin").join("ffmpeg.exe"));
    }
    candidates.push(crate::db::akunarch_install_root().join("bin").join("ffmpeg.exe"));
    candidates.push(PathBuf::from(r"C:\Users\Admin\.local\bin\ffmpeg.exe"));
    for c in &candidates {
        if c.is_file() {
            return c.to_string_lossy().to_string();
        }
    }
    if let Some(found) = find_exe_on_path("ffmpeg.exe") {
        return found.to_string_lossy().to_string();
    }
    candidates
        .into_iter()
        .next()
        .unwrap_or_else(|| PathBuf::from("ffmpeg.exe"))
        .to_string_lossy()
        .to_string()
}

pub fn resolve_blender_bin() -> String {
    if let Ok(v) = std::env::var("AKUNARCH_BLENDER_BIN") {
        let t = v.trim();
        if !t.is_empty() && Path::new(t).is_file() {
            return t.to_string();
        }
    }
    let default_52 = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe";
    if Path::new(default_52).is_file() {
        return default_52.to_string();
    }
    if let Some(found) = find_exe_on_path("blender.exe") {
        return found.to_string_lossy().to_string();
    }
    default_52.to_string()
}

pub fn resolve_python_cuda_bin() -> String {
    if let Ok(v) = std::env::var("AKUNARCH_PYTHON_BIN") {
        let t = v.trim();
        if !t.is_empty() && Path::new(t).is_file() {
            return t.to_string();
        }
    }
    let tools_py = r"E:\Tools-3D\.venv\Scripts\python.exe";
    if Path::new(tools_py).is_file() {
        return tools_py.to_string();
    }
    let install_py = crate::db::akunarch_install_root()
        .join("repos")
        .join("Hunyuan3D-2")
        .join(".venv")
        .join("Scripts")
        .join("python.exe");
    if install_py.is_file() {
        return install_py.to_string_lossy().to_string();
    }
    tools_py.to_string()
}

pub fn resolve_repo_venv_python(repo_name: &str) -> String {
    let install_cand = crate::db::akunarch_install_root()
        .join("repos")
        .join(repo_name)
        .join(".venv")
        .join("Scripts")
        .join("python.exe");
    if install_cand.is_file() {
        return install_cand.to_string_lossy().to_string();
    }
    Path::new(r"E:\Akunarch\repos")
        .join(repo_name)
        .join(".venv")
        .join("Scripts")
        .join("python.exe")
        .to_string_lossy()
        .to_string()
}

pub fn resolve_tts_python() -> String {
    for cand in [
        resolve_python_cuda_bin(),
        resolve_repo_venv_python("VieNeu-TTS"),
        resolve_repo_venv_python("OmniVoice"),
    ] {
        if Path::new(&cand).is_file() {
            return cand;
        }
    }
    if let Some(found) = find_exe_on_path("python.exe") {
        return found.to_string_lossy().to_string();
    }
    resolve_python_cuda_bin()
}

pub fn resolve_comfy_python() -> String {
    let cand = resolve_repo_venv_python("ComfyUI");
    if Path::new(&cand).is_file() {
        return cand;
    }
    COMFY_PYTHON.to_string()
}

/// Python cho `comfy_run_workflow.py --target remote` (chỉ cần thư viện chuẩn Python 3, không phụ thuộc PyTorch nội bộ).
pub fn resolve_remote_comfy_python() -> String {
    for cand in [
        resolve_comfy_python(),
        resolve_python_cuda_bin(),
        resolve_tts_python(),
    ] {
        if Path::new(&cand).is_file() {
            return cand;
        }
    }
    if let Some(found) = find_exe_on_path("python.exe") {
        return found.to_string_lossy().to_string();
    }
    COMFY_PYTHON.to_string()
}

struct ScopedCmdTempDir(PathBuf);

impl Drop for ScopedCmdTempDir {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

fn create_scoped_cmd_temp_dir() -> Option<ScopedCmdTempDir> {
    static CMD_SEQ: AtomicUsize = AtomicUsize::new(1);
    let seq = CMD_SEQ.fetch_add(1, Ordering::Relaxed);
    let dir = akunarch_data_dir()
        .join("tmp")
        .join(format!("cmd_{}_{seq}", std::process::id()));
    std::fs::create_dir_all(&dir).ok()?;
    Some(ScopedCmdTempDir(dir))
}

fn parse_last_json_object(stdout: &str) -> Value {
    for line in stdout.lines().rev() {
        let trimmed = line.trim();
        if trimmed.starts_with('{') && trimmed.ends_with('}') {
            if let Ok(val) = serde_json::from_str::<Value>(trimmed) {
                if val.is_object() {
                    return val;
                }
            }
        }
    }
    serde_json::from_str::<Value>(stdout.trim()).unwrap_or_else(|_| json!({}))
}

async fn run_hidden_command(
    bin: &str,
    args: &[String],
    timeout_secs: u64,
    label: &str,
    cancel: &WorkerCancelToken,
) -> Result<(String, String), String> {
    run_hidden_command_with_env(bin, args, &[], timeout_secs, label, cancel).await
}

async fn run_hidden_command_with_env(
    bin: &str,
    args: &[String],
    extra_env: &[(&str, &str)],
    timeout_secs: u64,
    label: &str,
    cancel: &WorkerCancelToken,
) -> Result<(String, String), String> {
    if cancel.is_cancelled() {
        return Err(CANCELLED_SENTINEL.to_string());
    }
    if !Path::new(bin).is_file() {
        return Err(format!("Không tìm thấy công cụ thực thi '{label}' tại '{bin}'."));
    }
    use tokio::io::AsyncReadExt;
    let scoped_tmp = create_scoped_cmd_temp_dir();
    let mut cmd = tokio::process::Command::new(bin);
    cmd.args(args);
    cmd.env("PYTHONUTF8", "1");
    cmd.env("PYTHONIOENCODING", "utf-8");
    // Chặn tuyệt đối biến môi trường khóa mây rò sang tiến trình con nội bộ trừ khi được truyền tường minh qua extra_env
    cmd.env_remove("AKUNARCH_COMFY_TOKEN");
    for &(k, v) in extra_env {
        cmd.env(k, v);
    }
    if let Some(ref tmp) = scoped_tmp {
        cmd.env("TMP", &tmp.0);
        cmd.env("TEMP", &tmp.0);
    }
    cmd.kill_on_drop(true);
    cmd.stdout(std::process::Stdio::piped());
    cmd.stderr(std::process::Stdio::piped());
    #[cfg(windows)]
    {
        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
        cmd.creation_flags(CREATE_NO_WINDOW);
    }
    let mut child = cmd.spawn().map_err(|e| format!("Lỗi khởi chạy {label}: {e}"))?;
    // Gán vào Job Object toàn app + ScopedJobObject riêng từng lệnh để timeout/cancel/crash đều diệt sạch cả cây cháu
    let _child_guard = crate::child_procs::track(&child);
    let scoped_job = crate::child_procs::ScopedJobObject::new_and_assign(&child);
    let pid = child.id();
    let mut so = child.stdout.take();
    let mut se = child.stderr.take();
    let rd_out = tokio::spawn(async move {
        let mut b = Vec::new();
        if let Some(s) = so.as_mut() {
            let _ = s.read_to_end(&mut b).await;
        }
        b
    });
    let rd_err = tokio::spawn(async move {
        let mut b = Vec::new();
        if let Some(s) = se.as_mut() {
            let _ = s.read_to_end(&mut b).await;
        }
        b
    });
    if cancel.is_cancelled() {
        if let Some(p) = pid {
            kill_process_tree(p);
        }
        drop(scoped_job);
        let _ = child.kill().await;
        rd_out.abort();
        rd_err.abort();
        drop(scoped_tmp);
        return Err(CANCELLED_SENTINEL.to_string());
    }
    let status = tokio::select! {
        s = child.wait() => s.map_err(|e| format!("Lỗi chờ {label}: {e}"))?,
        _ = cancel.notify.notified() => {
            if let Some(p) = pid {
                kill_process_tree(p);
            }
            drop(scoped_job);
            let _ = child.kill().await;
            rd_out.abort();
            rd_err.abort();
            drop(scoped_tmp);
            return Err(CANCELLED_SENTINEL.to_string());
        }
        _ = tokio::time::sleep(std::time::Duration::from_secs(timeout_secs)) => {
            // Giết CẢ CÂY trước (ktx.exe / node / ComfyUI :8187 con cháu), đóng ScopedJobObject, rồi mới tới tiến trình trực tiếp
            if let Some(p) = pid {
                kill_process_tree(p);
            }
            drop(scoped_job);
            let _ = child.kill().await;
            rd_out.abort();
            rd_err.abort();
            drop(scoped_tmp);
            return Err(format!("Quá thời gian {timeout_secs}s khi chạy {label}"));
        }
    };
    drop(scoped_job);
    drop(scoped_tmp);
    if cancel.is_cancelled() {
        return Err(CANCELLED_SENTINEL.to_string());
    }
    let stdout = String::from_utf8_lossy(&rd_out.await.unwrap_or_default()).to_string();
    let stderr = String::from_utf8_lossy(&rd_err.await.unwrap_or_default()).to_string();
    if !status.success() {
        let tail: Vec<&str> = stderr
            .lines()
            .chain(stdout.lines())
            .filter(|l| !l.trim().is_empty())
            .rev()
            .take(8)
            .collect();
        let summary = tail.into_iter().rev().collect::<Vec<_>>().join(" | ");
        return Err(format!(
            "{label} kết thúc với mã lỗi {:?}: {}",
            status.code(),
            if summary.is_empty() { "không có log chi tiết" } else { &summary }
        ));
    }
    Ok((stdout, stderr))
}

/// Giết cả cây tiến trình (con + cháu) — `kill_on_drop` của tokio chỉ giết con trực tiếp.
pub(crate) fn kill_process_tree(pid: u32) {
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
        let _ = std::process::Command::new(r"C:\Windows\System32\taskkill.exe")
            .args(["/PID", &pid.to_string(), "/T", "/F"])
            .creation_flags(CREATE_NO_WINDOW)
            .output();
    }
    #[cfg(not(windows))]
    let _ = pid;
}

/// `run_hidden_command` kiểm `Path::is_file()` nên phải là đường dẫn tuyệt đối (tên trần "powershell" luôn trượt).
pub const POWERSHELL_EXE: &str = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe";

pub const COMFY_PYTHON: &str = r"E:\Akunarch\repos\ComfyUI\.venv\Scripts\python.exe";

/// Tham số cho `comfy_run_workflow.py` từ payload job `comfy_workflow`
/// (`workflow` bắt buộc; `image`, `image_node`, `set[]`, `prefix`, `timeout_sec`, `out_dir` tuỳ chọn).
pub fn comfy_workflow_args(payload: &Value, default_out_dir: &Path) -> Result<Vec<String>, String> {
    let s = |k: &str| payload.get(k).and_then(Value::as_str).map(str::trim).filter(|v| !v.is_empty());
    let workflow = s("workflow").ok_or("Job comfy_workflow thiếu 'workflow' (file .api.json).")?;
    let out_dir = s("out_dir").map(PathBuf::from).unwrap_or_else(|| default_out_dir.to_path_buf());
    let mut args = vec![
        resolve_script_path("comfy_run_workflow.py"),
        "--workflow".to_string(),
        workflow.to_string(),
        "--out-dir".to_string(),
        out_dir.to_string_lossy().to_string(),
        "--timeout".to_string(),
        payload.get("timeout_sec").and_then(Value::as_u64).unwrap_or(1800).to_string(),
    ];
    if let Some(img) = s("image") {
        args.extend(["--image".to_string(), img.to_string()]);
        args.extend(["--image-node".to_string(), s("image_node").unwrap_or("122").to_string()]);
    }
    if let Some(prefix) = s("prefix") {
        args.extend(["--prefix".to_string(), prefix.to_string()]);
    }
    for item in payload.get("set").and_then(Value::as_array).into_iter().flatten() {
        if let Some(v) = item.as_str() {
            args.extend(["--set".to_string(), v.to_string()]);
        }
    }
    Ok(args)
}

/// Tham số `comfy_run_workflow.py` cho chế độ `remote` (chỉ truyền `base_url` sạch đã gỡ `#token`; khóa đi qua `AKUNARCH_COMFY_TOKEN`).
pub fn comfy_workflow_remote_args(
    payload: &Value,
    default_out_dir: &Path,
    remote_base_url: &str,
) -> Result<Vec<String>, String> {
    let mut args = comfy_workflow_args(payload, default_out_dir)?;
    args.extend([
        "--target".to_string(),
        "remote".to_string(),
        "--base-url".to_string(),
        remote_base_url.trim_end_matches('/').to_string(),
    ]);
    if payload
        .get("release_vram_after")
        .and_then(Value::as_bool)
        .unwrap_or(false)
    {
        args.push("--free-after".to_string());
    }
    Ok(args)
}

pub fn resolve_comfy_out_dir(db_path: &Path, payload: &Value) -> Result<PathBuf, String> {
    if let Some(explicit) = payload
        .get("out_dir")
        .and_then(Value::as_str)
        .map(str::trim)
        .filter(|v| !v.is_empty())
    {
        return Ok(PathBuf::from(explicit));
    }
    let project_slug = payload
        .get("project_slug")
        .and_then(Value::as_str)
        .map(str::trim)
        .unwrap_or("");
    if !project_slug.is_empty() {
        let conn = open_akunarch_db_at(db_path)?;
        if let Some(proj) = crate::projects::get_project_by_slug(&conn, project_slug)? {
            return Ok(Path::new(&proj.folder_path).join("comfy"));
        }
    }
    Ok(akunarch_data_dir().join("comfy_out"))
}

async fn execute_remote_comfy_workflow(
    job_id: i64,
    payload: &Value,
    endpoint: &ResolvedRemoteEndpoint,
    out_dir: &Path,
    cancel: &WorkerCancelToken,
) -> Result<String, String> {
    let args = comfy_workflow_remote_args(payload, out_dir, &endpoint.parsed.base_url)?;
    let timeout = payload.get("timeout_sec").and_then(Value::as_u64).unwrap_or(1800) + 300;
    let py_bin = resolve_remote_comfy_python();
    let tok_ref = endpoint.bearer_token.as_deref();
    let job_id_str = job_id.to_string();
    let mut extra_env: Vec<(&str, &str)> = vec![("AKUNARCH_JOB_ID", &job_id_str)];
    if let Some(t) = tok_ref.filter(|t| !t.is_empty()) {
        extra_env.push(("AKUNARCH_COMFY_TOKEN", t));
    }
    let (stdout, _) = run_hidden_command_with_env(
        &py_bin,
        &args,
        &extra_env,
        timeout,
        "ComfyUI Remote workflow",
        cancel,
    )
    .await
    .map_err(|e| {
        if e == CANCELLED_SENTINEL {
            e
        } else {
            redact_comfy_secrets(&e, tok_ref)
        }
    })?;

    parse_comfy_output_path(&stdout)
        .map(|p| p.to_string_lossy().to_string())
        .ok_or_else(|| {
            let clean_stdout = redact_comfy_secrets(&stdout, tok_ref);
            format!("ComfyUI Remote chạy xong nhưng không báo file đầu ra:\n{clean_stdout}")
        })
}

/// P0: script và đầu ra video intro theo biến thể (`mechanism` = sa bàn cơ khí, mặc định = turntable bản thật).
pub fn intro_render_plan(variant: Option<&str>, project_folder: &Path, slug: &str) -> (String, PathBuf) {
    let cinema = project_folder.join("cinema");
    match variant.map(str::trim) {
        Some("mechanism") => (
            resolve_script_path(r"clockwork\render_mechanism_intro.py"),
            cinema.join(format!("{slug}_mechanism_intro.mp4")),
        ),
        _ => (
            resolve_script_path("render_clockwork_intro.py"),
            cinema.join(format!("{slug}_intro.mp4")),
        ),
    }
}

/// Kiểm tra nhanh header nhị phân glTF 2.0 (`.glb`) để xác định file có đang dùng `KHR_texture_basisu` / `image/ktx2` hay không.
/// - `Some(true)`: `.glb` hợp lệ và có dùng texture KTX2 (runtime nén GPU).
/// - `Some(false)`: `.glb` glTF 2.0 hợp lệ nhưng dùng JPEG/PNG chuẩn (bản xuất mới từ Blender/Hunyuan3D hoặc BYOA).
/// - `None`: file không tồn tại hoặc không phải định dạng glTF 2.0 nhị phân chuẩn.
pub fn glb_uses_ktx2_basisu(path: &Path) -> Option<bool> {
    use std::io::Read;
    let mut f = std::fs::File::open(path).ok()?;
    let file_len = f.metadata().ok()?.len();
    if file_len < 20 {
        return None;
    }
    let mut hdr = [0u8; 20];
    f.read_exact(&mut hdr).ok()?;
    let magic = u32::from_le_bytes([hdr[0], hdr[1], hdr[2], hdr[3]]);
    let version = u32::from_le_bytes([hdr[4], hdr[5], hdr[6], hdr[7]]);
    let chunk0_len = u32::from_le_bytes([hdr[12], hdr[13], hdr[14], hdr[15]]) as u64;
    let chunk0_type = u32::from_le_bytes([hdr[16], hdr[17], hdr[18], hdr[19]]);
    if magic != 0x4654_6C67 || version != 2 || chunk0_type != 0x4E4F_534A {
        return None;
    }
    if chunk0_len > 64 * 1024 * 1024 || 20 + chunk0_len > file_len {
        return None;
    }
    let mut json_bytes = vec![0u8; chunk0_len as usize];
    f.read_exact(&mut json_bytes).ok()?;
    if let Ok(doc) = serde_json::from_slice::<Value>(&json_bytes) {
        let has_ext = ["extensionsUsed", "extensionsRequired"].iter().any(|k| {
            doc.get(*k)
                .and_then(Value::as_array)
                .is_some_and(|arr| arr.iter().any(|v| v.as_str() == Some("KHR_texture_basisu")))
        });
        let has_ktx2_img = doc
            .get("images")
            .and_then(Value::as_array)
            .is_some_and(|imgs| {
                imgs.iter().any(|im| {
                    im.get("mimeType")
                        .and_then(Value::as_str)
                        .is_some_and(|m| m.eq_ignore_ascii_case("image/ktx2"))
                })
            });
        return Some(has_ext || has_ktx2_img);
    }
    let raw = std::str::from_utf8(&json_bytes).ok()?;
    Some(raw.contains("KHR_texture_basisu") || raw.contains("image/ktx2"))
}

/// Lưu trữ an toàn bản `_master/<name>` cũ sang `_master/history/<stem>.<ts>.glb`
/// khi tác giả/agent vừa xuất hoặc nhập một bản `.glb` JPEG/PNG mới đè lên `clockwork/<name>`.
pub fn archive_stale_master_glb(glb_path: &Path) -> Option<PathBuf> {
    let dir = glb_path.parent()?;
    if dir
        .file_name()
        .and_then(|n| n.to_str())
        .is_some_and(|n| n.eq_ignore_ascii_case("_master"))
    {
        return None;
    }
    if glb_uses_ktx2_basisu(glb_path) != Some(false) {
        return None;
    }
    let fname = glb_path.file_name()?;
    let master = dir.join("_master").join(fname);
    if !master.is_file() {
        return None;
    }
    let history_dir = dir.join("_master").join("history");
    std::fs::create_dir_all(&history_dir).ok()?;
    let stem = glb_path
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("model");
    let ts = Utc::now().format("%Y%m%d_%H%M%S_%3f");
    let archived = history_dir.join(format!("{stem}.{ts}.glb"));
    std::fs::rename(&master, &archived).ok()?;
    Some(archived)
}

/// B3 + BUG-01: chỉ chuyển hướng sang `clockwork/_master/<slug>.glb` khi file hiện tại thực sự dùng KTX2
/// (hoặc stub kiểm thử không có header glTF), tránh lấy nhầm `_master` cũ đã lỗi thời sau khi lắp ráp lại `.glb` JPEG mới.
pub fn blender_source_glb(glb_path: &str) -> String {
    let p = Path::new(glb_path);
    if glb_uses_ktx2_basisu(p) == Some(false) {
        return glb_path.to_string();
    }
    if let (Some(dir), Some(name)) = (p.parent(), p.file_name()) {
        let master = dir.join("_master").join(name);
        if master.is_file() {
            return master.to_string_lossy().to_string();
        }
    }
    glb_path.to_string()
}

/// C2: đường dẫn ảnh xem trước cạnh bản runtime: `clockwork/<stem>_preview_1080p.png`.
pub fn preview_card_path(runtime_glb: &str) -> PathBuf {
    let p = Path::new(runtime_glb);
    let stem = p.file_stem().and_then(|s| s.to_str()).unwrap_or("model");
    p.parent()
        .unwrap_or_else(|| Path::new("."))
        .join(format!("{stem}_preview_1080p.png"))
}

/// C2 (trường hợp c): ảnh thiếu, hoặc `.glb` mới hơn ảnh → cần render lại.
pub fn preview_card_needed(runtime_glb: &Path, preview_png: &Path) -> bool {
    let Ok(glb_meta) = std::fs::metadata(runtime_glb) else {
        return false;
    };
    let Ok(png_meta) = std::fs::metadata(preview_png) else {
        return true;
    };
    match (glb_meta.modified(), png_meta.modified()) {
        (Ok(g), Ok(p)) => g > p,
        _ => false,
    }
}

/// B3/C2: job tự xếp sau khi một job thành công — `.glb` mới xuất → nén KTX2 → ảnh xem trước 2D.
/// Không bao giờ tự gọi khi `rescan_projects` (chỉ theo kết quả job).
pub fn follow_up_jobs(mode: &str, output_path: &str, project_slug: &str) -> Vec<(String, Value)> {
    let slug = project_slug.trim();
    let is_glb = output_path.to_ascii_lowercase().ends_with(".glb");
    if slug.is_empty() || !is_glb {
        return Vec::new();
    }
    let is_mechanism = output_path.to_ascii_lowercase().ends_with("_mechanism.glb");
    // Anh chốt 2026-11-13: KTX2 (~40 phút CPU, mức 4) KHÔNG tự chạy sau mỗi lần dựng — chạy tay
    // (`gpu_enqueue {mode: optimize_glb_runtime}`) khi chốt bản cuối; trong lúc chỉnh chỉ render ảnh xem trước.
    let next_mode = match mode {
        "sculpt_concept" | "assemble_glb" => "render_preview_card",
        // ảnh xem trước 2D luôn là của bản thật — bản cơ khí không thay ảnh xem trước
        "optimize_glb_runtime" if !is_mechanism => "render_preview_card",
        _ => return Vec::new(),
    };
    vec![(
        "blender".to_string(),
        json!({ "mode": next_mode, "project_slug": slug, "glb_path": output_path, "auto_follow_up": true }),
    )]
}

fn bind_output_to_project(
    db_path: &Path,
    project_slug: &str,
    asset_kind: &str,
    output_path: &Path,
) {
    let Ok(conn) = open_akunarch_db_at(db_path) else {
        return;
    };
    let _ = crate::projects::import_external_file(
        &conn,
        project_slug,
        asset_kind,
        &output_path.to_string_lossy(),
        true,
    );
}

/// `glb_path` trong payload, hoặc `clockwork.glb_path` của `project_slug`; phải là file có thật.
fn resolve_project_glb(db_path: &Path, payload: &Value) -> Result<String, String> {
    let mut glb_path = payload
        .get("glb_path")
        .and_then(Value::as_str)
        .map(str::trim)
        .unwrap_or("")
        .to_string();
    let project_slug = payload
        .get("project_slug")
        .and_then(Value::as_str)
        .map(str::trim)
        .unwrap_or("");
    if glb_path.is_empty() && !project_slug.is_empty() {
        if let Ok(conn) = open_akunarch_db_at(db_path) {
            if let Ok(Some(proj)) = crate::projects::get_project_by_slug(&conn, project_slug) {
                glb_path = proj.manifest.clockwork.glb_path.unwrap_or_default();
            }
        }
    }
    if glb_path.is_empty() || !Path::new(&glb_path).is_file() {
        return Err(format!("Không tìm thấy tệp .glb thật: '{glb_path}'."));
    }
    Ok(glb_path)
}

async fn execute_worker_step(
    db_path: &Path,
    worker_kind: &str,
    payload: &Value,
    cancel: &WorkerCancelToken,
) -> Result<String, String> {
    if cancel.is_cancelled() {
        return Err(CANCELLED_SENTINEL.to_string());
    }
    let mode = payload
        .get("mode")
        .and_then(Value::as_str)
        .unwrap_or("probe");

    if let Some(sim_ms) = payload.get("simulate_ms").and_then(Value::as_u64) {
        tokio::select! {
            _ = cancel.notify.notified() => {
                return Err(CANCELLED_SENTINEL.to_string());
            }
            _ = tokio::time::sleep(std::time::Duration::from_millis(sim_ms.min(5000))) => {}
        }
        if cancel.is_cancelled() {
            return Err(CANCELLED_SENTINEL.to_string());
        }
    }

    match mode {
        "probe" | "vram_check" => {
            let vram = probe_nvidia_vram_async().await;
            let require_gpu = payload
                .get("require_gpu")
                .and_then(Value::as_bool)
                .unwrap_or(cfg!(not(test)));
            if require_gpu && !vram.gpu_available {
                return Err(
                    "Không phát hiện GPU NVIDIA khả dụng (nvidia-smi offline hoặc máy chưa có GPU rời)."
                        .to_string(),
                );
            }
            if !vram.within_16gb_budget {
                return Err(format!(
                    "Cảnh báo VRAM đang vượt ngưỡng an toàn: {} / {} MB",
                    vram.used_mb, vram.total_mb
                ));
            }
            Ok(format!(
                "verified://{worker_kind}?gpu={}&free_mb={}",
                vram.gpu_name.replace(' ', "_"),
                vram.free_mb
            ))
        }
        "sidecar_version" => {
            let bin = match worker_kind {
                "materialcraft" => resolve_bin_tool("materialcraft-cli.exe"),
                "effectcraft" => resolve_bin_tool("effectcraft-cli.exe"),
                "filmcraft" => resolve_bin_tool("filmcraft-cli.exe"),
                "toneforge" => resolve_bin_tool("akunarch-audio-cli.exe"),
                "blender" => resolve_blender_bin(),
                "comfyui" => resolve_comfy_python(),
                "hunyuan3d" | "worldgen" => resolve_python_cuda_bin(),
                "tts" => resolve_tts_python(),
                _ => String::new(),
            };
            if bin.is_empty() || !Path::new(&bin).is_file() {
                return Err(format!(
                    "Binary cho worker '{worker_kind}' chưa có mặt tại '{bin}'."
                ));
            }
            let (stdout, _) =
                run_hidden_command(&bin, &["--version".to_string()], 10, worker_kind, cancel).await?;
            let first_line = stdout.lines().next().unwrap_or("ok").trim().to_string();
            Ok(first_line)
        }
        "sculpt_concept" => {
            let py_bin = resolve_python_cuda_bin();
            let script = resolve_script_path("sculpt_concept_to_glb.py");
            let project_slug = payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("");

            let mut concept_path = payload
                .get("concept_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();
            let mut out_glb_path = payload
                .get("out_glb_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();

            if (!project_slug.is_empty()) && (concept_path.is_empty() || out_glb_path.is_empty()) {
                if let Ok(conn) = open_akunarch_db_at(db_path) {
                    if let Ok(Some(proj)) = crate::projects::get_project_by_slug(&conn, project_slug)
                    {
                        if concept_path.is_empty() {
                            concept_path = proj
                                .manifest
                                .local_image_path
                                .clone()
                                .or_else(|| proj.manifest.concept_paths.first().cloned())
                                .unwrap_or_default();
                        }
                        if out_glb_path.is_empty() {
                            out_glb_path = Path::new(&proj.folder_path)
                                .join("clockwork")
                                .join(format!("{}_sculpt.glb", proj.slug))
                                .to_string_lossy()
                                .to_string();
                        }
                    }
                }
            }
            if concept_path.is_empty() || !Path::new(&concept_path).is_file() {
                return Err(format!(
                    "Không tìm thấy ảnh Concept đầu vào để đúc 3D: '{concept_path}'. Hãy nhập ảnh Concept trước!"
                ));
            }
            if out_glb_path.is_empty() {
                return Err("Thiếu đường dẫn xuất out_glb_path cho Hunyuan3D-2.".to_string());
            }

            let octree_res = payload
                .get("octree_res")
                .and_then(Value::as_u64)
                .unwrap_or(288)
                .to_string();
            let steps = payload
                .get("steps")
                .and_then(Value::as_u64)
                .unwrap_or(12)
                .to_string();

            let args = vec![
                script,
                "--concept".to_string(),
                concept_path.clone(),
                "--out".to_string(),
                out_glb_path.clone(),
                "--octree-res".to_string(),
                octree_res,
                "--steps".to_string(),
                steps,
            ];
            run_hidden_command(&py_bin, &args, 900, "Hunyuan3D-2 Sculpt", cancel).await?;
            if cancel.is_cancelled() {
                return Err(CANCELLED_SENTINEL.to_string());
            }
            let _ = archive_stale_master_glb(Path::new(&out_glb_path));

            if !project_slug.is_empty() {
                let auto_assemble = payload
                    .get("auto_assemble")
                    .and_then(Value::as_bool)
                    .unwrap_or(false);
                if auto_assemble {
                    wait_if_personal_comfyui_busy(cancel).await?;
                    let blender_bin = resolve_blender_bin();
                    let asm_script = resolve_script_path("assemble_clockwork_glb.py");
                    let final_glb = Path::new(&out_glb_path)
                        .parent()
                        .unwrap_or_else(|| Path::new("."))
                        .join(format!("{project_slug}.glb"))
                        .to_string_lossy()
                        .to_string();
                    let mut asm_args = vec![
                        "--background".to_string(),
                        "--python-exit-code".to_string(),
                        "1".to_string(),
                        "--python".to_string(),
                        asm_script,
                        "--".to_string(),
                        "--slug".to_string(),
                        project_slug.to_string(),
                        "--hero-glb".to_string(),
                        out_glb_path.clone(),
                        "--out".to_string(),
                        final_glb.clone(),
                    ];
                    if !concept_path.is_empty() {
                        asm_args.push("--concept".to_string());
                        asm_args.push(concept_path.clone());
                    }
                    match run_hidden_command(&blender_bin, &asm_args, 900, "Blender Auto-Assemble", cancel).await {
                        Ok(_) => {
                            if cancel.is_cancelled() {
                                return Err(CANCELLED_SENTINEL.to_string());
                            }
                            let _ = archive_stale_master_glb(Path::new(&final_glb));
                            let db_clone = db_path.to_path_buf();
                            let slug_owned = project_slug.to_string();
                            let out_buf = PathBuf::from(&final_glb);
                            let _ = tokio::task::spawn_blocking(move || {
                                bind_output_to_project(&db_clone, &slug_owned, "glb", &out_buf);
                            })
                            .await;
                            return Ok(final_glb);
                        }
                        Err(e) if e == CANCELLED_SENTINEL => return Err(e),
                        Err(e) => {
                            cancel.warn(format!(
                                "Blender Auto-Assemble thất bại, giữ bản điêu khắc thô ({out_glb_path}): {e}"
                            ));
                        }
                    }
                }

                if cancel.is_cancelled() {
                    return Err(CANCELLED_SENTINEL.to_string());
                }
                let db_clone = db_path.to_path_buf();
                let slug_owned = project_slug.to_string();
                let out_buf = PathBuf::from(&out_glb_path);
                let _ = tokio::task::spawn_blocking(move || {
                    bind_output_to_project(&db_clone, &slug_owned, "glb", &out_buf);
                })
                .await;
            }
            Ok(out_glb_path)
        }
        "sculpt_hero_parts" => {
            let py_bin = resolve_python_cuda_bin();
            let hero_script = r"E:\Tools-3D\scripts\sculpt_hero_parts_gpu.py";
            if !Path::new(hero_script).is_file() {
                return Err(format!("Không tìm thấy {hero_script}"));
            }
            let mut args = vec![hero_script.to_string()];
            if let Some(filter) = payload
                .get("filter")
                .and_then(Value::as_str)
                .map(str::trim)
                .filter(|s| !s.is_empty())
            {
                args.push(filter.to_string());
            }
            run_hidden_command(&py_bin, &args, 1800, "Hunyuan3D-2 sculpt_hero_parts_gpu.py", cancel).await?;
            Ok(r"E:\Tools-3D\ai_meshes".to_string())
        }
        "assemble_glb" => {
            let blender_bin = resolve_blender_bin();
            let script = resolve_script_path("assemble_clockwork_glb.py");
            let project_slug = payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("");
            if project_slug.is_empty() {
                return Err("Thiếu project_slug để lắp ráp & nướng AO .glb.".to_string());
            }

            let mut hero_glb = payload
                .get("hero_glb_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();
            let mut concept_path = payload
                .get("concept_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();
            let mut out_glb = payload
                .get("out_glb_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();

            let monument_rel = format!(
                r"monuments\build_{}.py",
                project_slug.replace('-', "_")
            );
            let has_monument_builder = Path::new(&resolve_script_path(&monument_rel)).is_file()
                || project_slug == "temple-of-zyberon";

            if let Ok(conn) = open_akunarch_db_at(db_path) {
                if let Ok(Some(proj)) = crate::projects::get_project_by_slug(&conn, project_slug) {
                    if concept_path.is_empty() {
                        concept_path = proj
                            .manifest
                            .local_image_path
                            .clone()
                            .or_else(|| proj.manifest.concept_paths.first().cloned())
                            .unwrap_or_default();
                    }
                    if out_glb.is_empty() {
                        out_glb = Path::new(&proj.folder_path)
                            .join("clockwork")
                            .join(format!("{}.glb", proj.slug))
                            .to_string_lossy()
                            .to_string();
                    }
                    if hero_glb.is_empty() && !has_monument_builder {
                        let existing = proj.manifest.clockwork.glb_path.unwrap_or_default();
                        let norm = |s: &str| s.replace('/', "\\").trim().to_ascii_lowercase();
                        let existing_stem = Path::new(&existing)
                            .file_stem()
                            .and_then(|s| s.to_str())
                            .unwrap_or("");
                        if !existing.is_empty()
                            && norm(&existing) != norm(&out_glb)
                            && !existing_stem.eq_ignore_ascii_case(&proj.slug)
                        {
                            hero_glb = blender_source_glb(&existing);
                        }
                    }
                }
            }
            if out_glb.is_empty() {
                return Err("Không xác định được đường dẫn xuất .glb cho dự án.".to_string());
            }

            let mut args = vec![
                "--background".to_string(),
                "--python-exit-code".to_string(),
                "1".to_string(),
                "--python".to_string(),
                script,
                "--".to_string(),
                "--slug".to_string(),
                project_slug.to_string(),
                "--out".to_string(),
                out_glb.clone(),
            ];
            if !hero_glb.is_empty() {
                args.push("--hero-glb".to_string());
                args.push(hero_glb);
            }
            if !concept_path.is_empty() {
                args.push("--concept".to_string());
                args.push(concept_path);
            }

            run_hidden_command(&blender_bin, &args, 900, "Blender 5.2 Cycles OptiX Assemble", cancel).await?;
            if cancel.is_cancelled() {
                return Err(CANCELLED_SENTINEL.to_string());
            }
            let _ = archive_stale_master_glb(Path::new(&out_glb));

            let db_clone = db_path.to_path_buf();
            let slug_owned = project_slug.to_string();
            let out_buf = PathBuf::from(&out_glb);
            let _ = tokio::task::spawn_blocking(move || {
                bind_output_to_project(&db_clone, &slug_owned, "glb", &out_buf);
            })
            .await;

            Ok(out_glb)
        }
        "assemble_mechanism_glb" => {
            // P0: bản CƠ KHÍ — Blender đọc `<slug>.mechanism.json`, dựng bánh răng/khớp và gắn clip assemble/idle.
            let blender_bin = resolve_blender_bin();
            let script = resolve_script_path(r"clockwork\assemble_mechanism_glb.py");
            let project_slug = payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("");
            if project_slug.is_empty() {
                return Err("Thiếu project_slug để dựng bản cơ khí.".to_string());
            }
            let conn = open_akunarch_db_at(db_path)?;
            let proj = crate::projects::get_project_by_slug(&conn, project_slug)?
                .ok_or_else(|| format!("Không có dự án '{project_slug}'."))?;
            drop(conn);
            let clock_dir = Path::new(&proj.folder_path).join("clockwork");
            let mech_path = payload
                .get("mech_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .map(PathBuf::from)
                .unwrap_or_else(|| clock_dir.join(format!("{}.mechanism.json", proj.slug)));
            if !mech_path.is_file() {
                return Err(format!("Không tìm thấy đặc tả cơ cấu: {}", mech_path.display()));
            }
            let out_glb = clock_dir.join(format!("{}_mechanism.glb", proj.slug));
            let args = vec![
                "--background".to_string(),
                "--python-exit-code".to_string(),
                "1".to_string(),
                "--python".to_string(),
                script,
                "--".to_string(),
                "--slug".to_string(),
                proj.slug.clone(),
                "--mech".to_string(),
                mech_path.to_string_lossy().to_string(),
                "--out".to_string(),
                out_glb.to_string_lossy().to_string(),
            ];
            run_hidden_command(&blender_bin, &args, 1200, "Blender 5.2 Clockwork Mechanism", cancel).await?;
            if cancel.is_cancelled() {
                return Err(CANCELLED_SENTINEL.to_string());
            }
            let _ = archive_stale_master_glb(&out_glb);
            let db_clone = db_path.to_path_buf();
            let slug_owned = proj.slug.clone();
            let out_buf = out_glb.clone();
            let _ = tokio::task::spawn_blocking(move || {
                bind_output_to_project(&db_clone, &slug_owned, "mechanism", &out_buf);
            })
            .await;
            Ok(out_glb.to_string_lossy().to_string())
        }
        "comfy_workflow" => {
            // Workflow ComfyUI dạng API (FLUX, TRELLIS.2, H3…): runner tự bật máy chủ, chạy, chép đầu ra, xả VRAM rồi tắt.
            let default_out = resolve_comfy_out_dir(db_path, payload)?;
            let args = comfy_workflow_args(payload, &default_out)?;
            let timeout = payload.get("timeout_sec").and_then(Value::as_u64).unwrap_or(1800) + 300;
            let comfy_py = resolve_comfy_python();
            let (stdout, _) = run_hidden_command(&comfy_py, &args, timeout, "ComfyUI workflow", cancel).await?;
            parse_comfy_output_path(&stdout)
                .map(|p| p.to_string_lossy().to_string())
                .ok_or_else(|| format!("ComfyUI chạy xong nhưng không báo file đầu ra:\n{stdout}"))
        }
        "render_intro_mp4" => {
            let blender_bin = resolve_blender_bin();
            let variant = payload.get("variant").and_then(Value::as_str);
            let is_mechanism = variant.map(str::trim) == Some("mechanism");
            let mut script = intro_render_plan(variant, Path::new("."), "x").0;
            let mut bgm_path = String::new();
            let project_slug = payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("");

            let mut glb_path = payload
                .get("glb_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();
            let mut out_mp4 = payload
                .get("out_mp4_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();

            if !project_slug.is_empty() {
                if let Ok(conn) = open_akunarch_db_at(db_path) {
                    if let Ok(Some(proj)) = crate::projects::get_project_by_slug(&conn, project_slug)
                    {
                        let (plan_script, plan_out) =
                            intro_render_plan(variant, Path::new(&proj.folder_path), &proj.slug);
                        script = plan_script;
                        bgm_path = proj.manifest.bgm_audio_path.clone().unwrap_or_default();
                        if glb_path.is_empty() {
                            glb_path = if is_mechanism {
                                proj.manifest.clockwork.mechanism_glb_path.clone().unwrap_or_default()
                            } else {
                                proj.manifest.clockwork.glb_path.clone().unwrap_or_default()
                            };
                        }
                        if out_mp4.is_empty() {
                            out_mp4 = plan_out.to_string_lossy().to_string();
                        }
                    }
                }
            }
            if glb_path.is_empty() || !Path::new(&glb_path).is_file() {
                return Err(format!(
                    "Không tìm thấy tệp mô hình .glb thật để render Video Intro: '{glb_path}'."
                ));
            }
            if out_mp4.is_empty() {
                return Err("Thiếu đường dẫn xuất out_mp4_path.".to_string());
            }

            let frames = payload
                .get("frames")
                .and_then(Value::as_u64)
                .unwrap_or(if is_mechanism { 240 } else { 36 })
                .to_string();
            let default_w = if is_mechanism { 1920 } else { 1280 };
            let default_h = if is_mechanism { 1080 } else { 720 };
            let raw_w = payload
                .get("width")
                .and_then(Value::as_u64)
                .unwrap_or(default_w)
                .max(320);
            let raw_h = payload
                .get("height")
                .and_then(Value::as_u64)
                .unwrap_or(default_h)
                .max(180);
            let width = (raw_w - (raw_w % 2)).to_string();
            let height = (raw_h - (raw_h % 2)).to_string();

            let mut args = vec![
                "--background".to_string(),
                "--python-exit-code".to_string(),
                "1".to_string(),
                "--python".to_string(),
                script,
                "--".to_string(),
                "--glb".to_string(),
                blender_source_glb(&glb_path),
                "--out".to_string(),
                out_mp4.clone(),
                "--frames".to_string(),
                frames,
                "--width".to_string(),
                width,
                "--height".to_string(),
                height,
            ];
            if is_mechanism && !project_slug.is_empty() {
                args.push("--slug".to_string());
                args.push(project_slug.to_string());
            }
            if is_mechanism && Path::new(&bgm_path).is_file() {
                args.push("--audio".to_string());
                args.push(bgm_path.clone());
            }
            let timeout = if is_mechanism { 3600 } else { 900 };
            run_hidden_command(&blender_bin, &args, timeout, "Blender + FFmpeg Intro Render", cancel).await?;
            if cancel.is_cancelled() {
                return Err(CANCELLED_SENTINEL.to_string());
            }

            if !project_slug.is_empty() {
                let db_clone = db_path.to_path_buf();
                let slug_owned = project_slug.to_string();
                let out_buf = PathBuf::from(&out_mp4);
                let bind_kind = if is_mechanism { "mechanism_intro" } else { "video" };
                let _ = tokio::task::spawn_blocking(move || {
                    bind_output_to_project(&db_clone, &slug_owned, bind_kind, &out_buf);
                })
                .await;
            }
            Ok(out_mp4)
        }
        "optimize_glb_runtime" => {
            let glb_path = resolve_project_glb(db_path, payload)?;
            let script = resolve_script_path("optimize_glb_runtime.ps1");
            let args = vec![
                "-NoProfile".to_string(),
                "-ExecutionPolicy".to_string(),
                "Bypass".to_string(),
                "-File".to_string(),
                script,
                "-Glb".to_string(),
                glb_path.clone(),
            ];
            // UASTC mức 4 với ~50 texture mất ~40 phút ở 2 job × 2 luồng (giới hạn nhiệt CPU) → hạn 90 phút
            run_hidden_command(POWERSHELL_EXE, &args, 5400, "KTX2 optimize_glb_runtime", cancel).await?;
            Ok(glb_path)
        }
        "render_preview_card" => {
            let glb_path = resolve_project_glb(db_path, payload)?;
            let project_slug = payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();
            let out_png = preview_card_path(&glb_path);
            let blender_bin = resolve_blender_bin();
            let script = resolve_script_path("render_glb_preview_card.py");
            let args = vec![
                "--background".to_string(),
                "--python-exit-code".to_string(),
                "1".to_string(),
                "--python".to_string(),
                script,
                "--".to_string(),
                "--glb".to_string(),
                blender_source_glb(&glb_path),
                "--out".to_string(),
                out_png.to_string_lossy().to_string(),
            ];
            run_hidden_command(&blender_bin, &args, 600, "Blender 5.2 Preview Card 1080p", cancel).await?;
            if cancel.is_cancelled() {
                return Err(CANCELLED_SENTINEL.to_string());
            }
            if !out_png.is_file() {
                return Err(format!("Blender không xuất được ảnh xem trước {}", out_png.display()));
            }
            if !project_slug.is_empty() {
                let db_clone = db_path.to_path_buf();
                let png = out_png.to_string_lossy().to_string();
                tokio::task::spawn_blocking(move || -> Result<(), String> {
                    let conn = open_akunarch_db_at(&db_clone)?;
                    crate::projects::mutate_project_manifest(&conn, &project_slug, |manifest| {
                        manifest.clockwork.preview_render_path = Some(png);
                        Ok(())
                    })?;
                    Ok(())
                })
                .await
                .map_err(|e| format!("Lỗi ghi preview_render_path: {e}"))??;
            }
            Ok(out_png.to_string_lossy().to_string())
        }
        "pbr_pack" => {
            let bin = resolve_bin_tool("materialcraft-cli.exe");
            let project_slug = payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("");
            let input_pkg = payload
                .get("input")
                .and_then(Value::as_str)
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .unwrap_or("sample");
            let size = payload
                .get("size")
                .and_then(Value::as_u64)
                .unwrap_or(1024)
                .to_string();
            let depth = payload
                .get("depth")
                .and_then(Value::as_u64)
                .unwrap_or(16)
                .to_string();

            let out_dir = if !project_slug.is_empty() {
                if let Ok(conn) = open_akunarch_db_at(db_path) {
                    if let Ok(Some(proj)) = crate::projects::get_project_by_slug(&conn, project_slug)
                    {
                        Path::new(&proj.folder_path).join("clockwork").join("pbr_maps")
                    } else {
                        crate::db::akunarch_projects_root()
                            .join(project_slug)
                            .join("clockwork")
                            .join("pbr_maps")
                    }
                } else {
                    std::env::temp_dir().join("akunarch_materialcraft_out")
                }
            } else {
                std::env::temp_dir().join("akunarch_materialcraft_out")
            };
            std::fs::create_dir_all(&out_dir)
                .map_err(|e| format!("Không tạo được thư mục xuất PBR: {e}"))?;

            let out_dir_str = out_dir.to_string_lossy().to_string();
            let args = vec![
                "export".to_string(),
                input_pkg.to_string(),
                out_dir_str.clone(),
                "--format".to_string(),
                "png".to_string(),
                "--depth".to_string(),
                depth,
                "--size".to_string(),
                size,
            ];
            run_hidden_command(&bin, &args, 180, "materialcraft-cli export", cancel).await?;
            Ok(out_dir_str)
        }
        "image_to_splat" => {
            let py_bin = resolve_python_cuda_bin();
            let script = resolve_script_path("convert_image_to_splat_ply.py");
            let project_slug = payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("");

            let mut input_img = payload
                .get("input_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();
            let mut out_ply = payload
                .get("out_ply_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();
            let mut depth_png = String::new();

            if !project_slug.is_empty() {
                if let Ok(conn) = open_akunarch_db_at(db_path) {
                    if let Ok(Some(proj)) = crate::projects::get_project_by_slug(&conn, project_slug)
                    {
                        if input_img.is_empty() {
                            input_img = proj
                                .manifest
                                .local_image_path
                                .clone()
                                .or_else(|| proj.manifest.concept_paths.first().cloned())
                                .unwrap_or_default();
                        }
                        let chunks_dir = Path::new(&proj.folder_path).join("chunks");
                        let _ = std::fs::create_dir_all(&chunks_dir);
                        if out_ply.is_empty() {
                            out_ply = chunks_dir
                                .join(format!("{}_splat.ply", proj.slug))
                                .to_string_lossy()
                                .to_string();
                        }
                        depth_png = chunks_dir
                            .join(format!("{}_splat_depth.png", proj.slug))
                            .to_string_lossy()
                            .to_string();
                    }
                }
            }

            if input_img.is_empty() || !Path::new(&input_img).is_file() {
                return Err(format!(
                    "Không tìm thấy ảnh phong cảnh đầu vào để dựng Gaussian Splat: '{input_img}'."
                ));
            }
            if out_ply.is_empty() {
                return Err("Thiếu đường dẫn xuất out_ply_path cho Gaussian Splat.".to_string());
            }

            let max_splats = payload
                .get("max_splats")
                .and_then(Value::as_u64)
                .unwrap_or(140_000)
                .to_string();
            let world_span = payload
                .get("world_span")
                .and_then(Value::as_f64)
                .unwrap_or(96.0)
                .to_string();
            let relief_scale = payload
                .get("relief_scale")
                .and_then(Value::as_f64)
                .unwrap_or(26.0)
                .to_string();

            let mut args = vec![
                script,
                "--input".to_string(),
                input_img,
                "--output".to_string(),
                out_ply.clone(),
                "--max-splats".to_string(),
                max_splats,
                "--world-span".to_string(),
                world_span,
                "--relief-scale".to_string(),
                relief_scale,
            ];
            if !depth_png.is_empty() {
                args.push("--depth-png".to_string());
                args.push(depth_png);
            }

            run_hidden_command(&py_bin, &args, 300, "GPU Image-to-Gaussian-Splat (.ply)", cancel).await?;
            if cancel.is_cancelled() {
                return Err(CANCELLED_SENTINEL.to_string());
            }

            if !project_slug.is_empty() {
                let db_clone = db_path.to_path_buf();
                let slug_owned = project_slug.to_string();
                let ply_owned = out_ply.clone();
                let _ = tokio::task::spawn_blocking(move || {
                    if let Ok(conn) = open_akunarch_db_at(&db_clone) {
                        let _ = crate::projects::mutate_project_manifest(
                            &conn,
                            &slug_owned,
                            |manifest| {
                                manifest.chunks.splat_path = Some(ply_owned);
                                Ok(())
                            },
                        );
                    }
                })
                .await;
            }
            Ok(out_ply)
        }
        "tts_synthesize" => {
            let py_bin = resolve_tts_python();
            let script = resolve_script_path("synthesize_local_tts.py");
            let project_slug = payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("");
            let single_text = payload
                .get("text")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("");
            let batch_episode = payload
                .get("batch_episode")
                .and_then(Value::as_bool)
                .unwrap_or(single_text.is_empty());

            if batch_episode {
                if project_slug.is_empty() {
                    return Err(
                        "Thiếu project_slug để lồng tiếng hàng loạt cho kịch bản Visual Novel."
                            .to_string(),
                    );
                }
                let db_clone = db_path.to_path_buf();
                let slug_owned = project_slug.to_string();
                let (episode, voices_dir) = tokio::task::spawn_blocking(move || {
                    let conn = open_akunarch_db_at(&db_clone)?;
                    let proj = crate::projects::get_project_by_slug(&conn, &slug_owned)?
                        .ok_or_else(|| format!("Không tìm thấy dự án '{slug_owned}'."))?;
                    let ep = crate::workbenches::load_or_init_vn_episode(&conn, &slug_owned)?;
                    let vdir = Path::new(&proj.folder_path).join("stage_vn").join("voices");
                    std::fs::create_dir_all(&vdir).map_err(|e| e.to_string())?;
                    Ok::<_, String>((ep, vdir))
                })
                .await
                .map_err(|e| e.to_string())??;

                let mut batch_items = Vec::new();
                for node in &episode.nodes {
                    let cast_entry = episode.cast.iter().find(|c| c.id == node.speaker_id);
                    let voice_vi = cast_entry
                        .map(|c| c.voice_vi.as_str())
                        .unwrap_or("Thùy Dung");
                    let voice_en = cast_entry.map(|c| c.voice_en.as_str()).unwrap_or("female");

                    if !node.text_vi.trim().is_empty() {
                        let out_vi = voices_dir.join(format!("{}_vi.wav", node.id));
                        batch_items.push(json!({
                            "id": format!("{}:vi", node.id),
                            "lang": "vi",
                            "text": node.text_vi.trim(),
                            "voice": voice_vi,
                            "out_path": out_vi.to_string_lossy().to_string(),
                        }));
                    }
                    if !node.text_en.trim().is_empty() {
                        let out_en = voices_dir.join(format!("{}_en.wav", node.id));
                        batch_items.push(json!({
                            "id": format!("{}:en", node.id),
                            "lang": "en",
                            "text": node.text_en.trim(),
                            "voice": voice_en,
                            "out_path": out_en.to_string_lossy().to_string(),
                        }));
                    }
                }

                if batch_items.is_empty() {
                    return Err("Kịch bản VN chưa có lời thoại nào để lồng tiếng.".to_string());
                }

                let started_at = std::time::SystemTime::now()
                    .checked_sub(std::time::Duration::from_secs(2))
                    .unwrap_or(std::time::UNIX_EPOCH);
                let tmp_batch = voices_dir.join("_tts_batch_job.json");
                let tmp_report = voices_dir.join("_tts_batch_report.json");
                std::fs::write(
                    &tmp_batch,
                    serde_json::to_string_pretty(&batch_items).unwrap_or_else(|_| "[]".into()),
                )
                .map_err(|e| e.to_string())?;

                let args = vec![
                    script,
                    "--batch-json".to_string(),
                    tmp_batch.to_string_lossy().to_string(),
                    "--report-json".to_string(),
                    tmp_report.to_string_lossy().to_string(),
                ];
                let res = run_hidden_command(
                    &py_bin,
                    &args,
                    900,
                    "VieNeu-TTS + OmniVoice Batch Synthesis",
                    cancel,
                )
                .await;
                let report_json: Option<Value> = std::fs::read_to_string(&tmp_report)
                    .ok()
                    .and_then(|raw| serde_json::from_str(&raw).ok());
                let _ = std::fs::remove_file(&tmp_batch);
                let _ = std::fs::remove_file(&tmp_report);

                if let Err(ref e) = res {
                    if e == CANCELLED_SENTINEL || cancel.is_cancelled() {
                        return Err(CANCELLED_SENTINEL.to_string());
                    }
                }

                let mut fresh_wavs = 0usize;
                for node in &episode.nodes {
                    for suffix in ["vi", "en"] {
                        let p = voices_dir.join(format!("{}_{suffix}.wav", node.id));
                        if let Ok(meta) = std::fs::metadata(&p) {
                            if meta.len() > 44
                                && meta.modified().map(|m| m >= started_at).unwrap_or(true)
                            {
                                fresh_wavs += 1;
                            }
                        }
                    }
                }
                if let Some(ref rep) = report_json {
                    if let Some(ok_cnt) = rep.get("succeeded_count").and_then(Value::as_u64) {
                        fresh_wavs = fresh_wavs.max(ok_cnt as usize);
                    }
                }

                if let Err(err_msg) = res {
                    if fresh_wavs == 0 {
                        return Err(err_msg);
                    }
                    cancel.warn(format!(
                        "Lồng tiếng VN hoàn tất một phần ({fresh_wavs} tệp .wav mới; đã giữ lại kết quả): {err_msg}"
                    ));
                }

                let db_save = db_path.to_path_buf();
                let slug_save = project_slug.to_string();
                let vdir_save = voices_dir.clone();
                let _ = tokio::task::spawn_blocking(move || {
                    if let Ok(conn) = open_akunarch_db_at(&db_save) {
                        if let Ok(mut ep) =
                            crate::workbenches::load_or_init_vn_episode(&conn, &slug_save)
                        {
                            for node in &mut ep.nodes {
                                let p_vi = vdir_save.join(format!("{}_vi.wav", node.id));
                                if p_vi.is_file() {
                                    node.voice_vi_path = Some(p_vi.to_string_lossy().to_string());
                                }
                                let p_en = vdir_save.join(format!("{}_en.wav", node.id));
                                if p_en.is_file() {
                                    node.voice_en_path = Some(p_en.to_string_lossy().to_string());
                                }
                            }
                            let _ = crate::workbenches::save_vn_episode(&conn, &slug_save, ep);
                        }
                    }
                })
                .await;

                Ok(voices_dir.to_string_lossy().to_string())
            } else {
                if single_text.is_empty() {
                    return Err("Thiếu nội dung lời thoại ('text') để lồng tiếng.".to_string());
                }
                let lang = payload
                    .get("lang")
                    .and_then(Value::as_str)
                    .map(str::trim)
                    .filter(|s| *s == "en" || *s == "vi")
                    .unwrap_or("vi");
                let node_id = payload
                    .get("node_id")
                    .and_then(Value::as_str)
                    .map(str::trim)
                    .filter(|s| !s.is_empty())
                    .unwrap_or("line");
                let voice = payload
                    .get("voice")
                    .and_then(Value::as_str)
                    .map(str::trim)
                    .unwrap_or("");
                let ref_audio = payload
                    .get("ref_audio")
                    .and_then(Value::as_str)
                    .map(str::trim)
                    .unwrap_or("");

                let mut out_wav = payload
                    .get("out_wav_path")
                    .and_then(Value::as_str)
                    .map(str::trim)
                    .unwrap_or("")
                    .to_string();

                if out_wav.is_empty() && !project_slug.is_empty() {
                    if let Ok(conn) = open_akunarch_db_at(db_path) {
                        if let Ok(Some(proj)) =
                            crate::projects::get_project_by_slug(&conn, project_slug)
                        {
                            let vdir = Path::new(&proj.folder_path).join("stage_vn").join("voices");
                            let _ = std::fs::create_dir_all(&vdir);
                            out_wav = vdir
                                .join(format!("{node_id}_{lang}.wav"))
                                .to_string_lossy()
                                .to_string();
                        }
                    }
                }
                if out_wav.is_empty() {
                    out_wav = std::env::temp_dir()
                        .join(format!("akunarch_tts_{node_id}_{lang}.wav"))
                        .to_string_lossy()
                        .to_string();
                }

                let mut args = vec![
                    script,
                    "--lang".to_string(),
                    lang.to_string(),
                    "--text".to_string(),
                    single_text.to_string(),
                    "--out".to_string(),
                    out_wav.clone(),
                ];
                if !voice.is_empty() {
                    args.push("--voice".to_string());
                    args.push(voice.to_string());
                }
                if !ref_audio.is_empty() {
                    args.push("--ref-audio".to_string());
                    args.push(ref_audio.to_string());
                }

                run_hidden_command(&py_bin, &args, 300, "Local TTS Single Line", cancel).await?;
                if cancel.is_cancelled() {
                    return Err(CANCELLED_SENTINEL.to_string());
                }

                if !project_slug.is_empty() {
                    let db_save = db_path.to_path_buf();
                    let slug_save = project_slug.to_string();
                    let nid_owned = node_id.to_string();
                    let lang_owned = lang.to_string();
                    let wav_owned = out_wav.clone();
                    let _ = tokio::task::spawn_blocking(move || {
                        if let Ok(conn) = open_akunarch_db_at(&db_save) {
                            if let Ok(mut ep) =
                                crate::workbenches::load_or_init_vn_episode(&conn, &slug_save)
                            {
                                if let Some(node) = ep.nodes.iter_mut().find(|n| n.id == nid_owned)
                                {
                                    if lang_owned == "en" {
                                        node.voice_en_path = Some(wav_owned);
                                    } else {
                                        node.voice_vi_path = Some(wav_owned);
                                    }
                                    let _ =
                                        crate::workbenches::save_vn_episode(&conn, &slug_save, ep);
                                }
                            }
                        }
                    })
                    .await;
                }

                Ok(out_wav)
            }
        }
        // Phòng giọng VN (GĐ3): 1 câu (hoặc 1 câu nghe thử) qua OmniVoice bằng hồ sơ giọng; luật khóa kiểm lại lúc chạy.
        crate::voice_room::VOICE_MODE => {
            let db_spec = db_path.to_path_buf();
            let payload_spec = payload.clone();
            let spec = tokio::task::spawn_blocking(move || {
                let conn = open_akunarch_db_at(&db_spec)?;
                crate::voice_room::voice_job_spec(&conn, &crate::db::akunarch_projects_root(), &payload_spec)
            })
            .await
            .map_err(|e| e.to_string())??;
            let out_dir = spec.out_wav.parent().ok_or("Đường ra .wav hỏng.")?.to_path_buf();
            std::fs::create_dir_all(&out_dir).map_err(|e| format!("Không tạo được {}: {e}", out_dir.display()))?;
            let batch = spec.out_wav.with_extension("job.json");
            std::fs::write(&batch, json!([crate::voice_room::batch_item(&spec)]).to_string())
                .map_err(|e| format!("Không ghi được {}: {e}", batch.display()))?;
            let args = vec![
                resolve_script_path("synthesize_local_tts.py"),
                "--engine".to_string(),
                "omnivoice".to_string(),
                "--batch-json".to_string(),
                batch.to_string_lossy().to_string(),
            ];
            let res = run_hidden_command(&resolve_tts_python(), &args, 600, "OmniVoice lồng tiếng VN", cancel).await;
            let _ = std::fs::remove_file(&batch);
            res?;
            if cancel.is_cancelled() {
                return Err(CANCELLED_SENTINEL.to_string());
            }
            if spec.link.is_none() {
                return Ok(spec.out_wav.to_string_lossy().to_string());
            }
            let db_apply = db_path.to_path_buf();
            tokio::task::spawn_blocking(move || {
                let conn = open_akunarch_db_at(&db_apply)?;
                crate::voice_room::apply_voice_job_result(
                    &conn,
                    &crate::scene_library::library_root(),
                    &crate::db::akunarch_projects_root(),
                    &spec,
                )
                .map(|item| item.file_path)
            })
            .await
            .map_err(|e| e.to_string())?
        }
        "effectcraft_overlay" => {
            let bin = resolve_bin_tool("effectcraft-cli.exe");
            let project_slug = payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("");
            let time_sec = payload
                .get("time_sec")
                .and_then(Value::as_f64)
                .unwrap_or(1.2)
                .to_string();

            let out_png = if !project_slug.is_empty() {
                if let Ok(conn) = open_akunarch_db_at(db_path) {
                    if let Ok(Some(proj)) = crate::projects::get_project_by_slug(&conn, project_slug)
                    {
                        let dir = Path::new(&proj.folder_path).join("cinema");
                        let _ = std::fs::create_dir_all(&dir);
                        dir.join(format!("{}_vfx_overlay.png", proj.slug))
                    } else {
                        std::env::temp_dir().join("akunarch_vfx_overlay.png")
                    }
                } else {
                    std::env::temp_dir().join("akunarch_vfx_overlay.png")
                }
            } else {
                std::env::temp_dir().join("akunarch_vfx_overlay.png")
            };
            let out_png_str = out_png.to_string_lossy().to_string();
            let args = vec![
                "--demo".to_string(),
                "render-frame".to_string(),
                "--time".to_string(),
                time_sec,
                "--transparent".to_string(),
                "--out".to_string(),
                out_png_str.clone(),
                "--json".to_string(),
            ];
            run_hidden_command(&bin, &args, 120, "effectcraft-cli render-frame", cancel).await?;
            if cancel.is_cancelled() {
                return Err(CANCELLED_SENTINEL.to_string());
            }

            if !project_slug.is_empty() {
                let db_save = db_path.to_path_buf();
                let slug_save = project_slug.to_string();
                let out_owned = out_png_str.clone();
                let _ = tokio::task::spawn_blocking(move || {
                    if let Ok(conn) = open_akunarch_db_at(&db_save) {
                        let _ = crate::projects::mutate_project_manifest(
                            &conn,
                            &slug_save,
                            |manifest| {
                                manifest.cinema.vfx_overlay_path = Some(out_owned);
                                Ok(())
                            },
                        );
                    }
                })
                .await;
            }
            Ok(out_png_str)
        }
        "toneforge_master" => {
            let bin = resolve_bin_tool("akunarch-audio-cli.exe");
            let project_slug = payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("");

            let mut in_audio = payload
                .get("in_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();
            let mut bgm_audio = payload
                .get("bgm_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();
            let mut out_wav = payload
                .get("out_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("")
                .to_string();
            let mut duration_opt = payload.get("duration_sec").and_then(Value::as_f64);

            if !project_slug.is_empty() {
                if let Ok(conn) = open_akunarch_db_at(db_path) {
                    if let Ok(Some(proj)) = crate::projects::get_project_by_slug(&conn, project_slug)
                    {
                        let cdir = Path::new(&proj.folder_path).join("cinema");
                        let _ = std::fs::create_dir_all(&cdir);
                        if in_audio.is_empty() {
                            in_audio = proj
                                .manifest
                                .cinema
                                .voice_track_path
                                .clone()
                                .or_else(|| proj.manifest.cinema.bgm_track_path.clone())
                                .or_else(|| proj.manifest.bgm_audio_path.clone())
                                .unwrap_or_default();
                        }
                        if bgm_audio.is_empty() {
                            let cand = proj
                                .manifest
                                .cinema
                                .bgm_track_path
                                .clone()
                                .or_else(|| proj.manifest.bgm_audio_path.clone())
                                .unwrap_or_default();
                            if !cand.is_empty() && !cand.eq_ignore_ascii_case(&in_audio) {
                                bgm_audio = cand;
                            }
                        }
                        if out_wav.is_empty() {
                            out_wav = cdir
                                .join(format!("{}_master_14lufs.wav", proj.slug))
                                .to_string_lossy()
                                .to_string();
                        }
                        if duration_opt.is_none() {
                            duration_opt = Some(proj.manifest.cinema.duration_sec);
                        }
                        if in_audio.is_empty() || !Path::new(&in_audio).is_file() {
                            let synth_pad = cdir.join("_harmonic_pad_seed.wav");
                            synthesize_warm_ambient_pad_wav(
                                &synth_pad,
                                duration_opt.unwrap_or(6.0).max(2.5),
                            )?;
                            in_audio = synth_pad.to_string_lossy().to_string();
                        }
                    }
                }
            }

            let mut standalone_seed_cleanup: Option<PathBuf> = None;
            if in_audio.is_empty() || !Path::new(&in_audio).is_file() {
                if project_slug.is_empty() && payload.get("in_path").is_none() {
                    let seed_dir = akunarch_data_dir().join("tmp");
                    let _ = std::fs::create_dir_all(&seed_dir);
                    let seed_wav = seed_dir.join(format!("_standalone_pad_{}.wav", std::process::id()));
                    synthesize_warm_ambient_pad_wav(&seed_wav, duration_opt.unwrap_or(6.0).max(2.5))?;
                    in_audio = seed_wav.to_string_lossy().to_string();
                    standalone_seed_cleanup = Some(seed_wav);
                } else {
                    return Err(format!(
                        "Không tìm thấy tệp âm thanh đầu vào cho ToneForge Mastering: '{in_audio}'."
                    ));
                }
            }
            if out_wav.is_empty() {
                out_wav = std::env::temp_dir()
                    .join("akunarch_master_14lufs.wav")
                    .to_string_lossy()
                    .to_string();
            }

            let mut args = vec![
                "master".to_string(),
                "--in".to_string(),
                in_audio,
                "--out".to_string(),
                out_wav.clone(),
                "--target-lufs".to_string(),
                "-14.0".to_string(),
                "--ceiling-dbtp".to_string(),
                "-1.0".to_string(),
                "--json".to_string(),
            ];
            if !bgm_audio.is_empty() && Path::new(&bgm_audio).is_file() {
                args.push("--bgm".to_string());
                args.push(bgm_audio);
            }
            if let Some(d) = duration_opt.filter(|v| *v >= 1.0) {
                args.push("--duration-sec".to_string());
                args.push(format!("{d:.2}"));
            }

            let run_res =
                run_hidden_command(&bin, &args, 180, "akunarch-audio-cli -14 LUFS Master", cancel).await;
            if let Some(seed_file) = standalone_seed_cleanup {
                let _ = std::fs::remove_file(seed_file);
            }
            let (stdout, _) = run_res?;
            if cancel.is_cancelled() {
                return Err(CANCELLED_SENTINEL.to_string());
            }
            let parsed_json = parse_last_json_object(&stdout);
            let lufs = parsed_json
                .get("output_integrated_lufs")
                .and_then(Value::as_f64)
                .unwrap_or(-14.0);
            let dbtp = parsed_json
                .get("output_true_peak_dbtp")
                .and_then(Value::as_f64)
                .unwrap_or(-1.2);

            if !project_slug.is_empty() {
                let db_save = db_path.to_path_buf();
                let slug_save = project_slug.to_string();
                let out_owned = out_wav.clone();
                let _ = tokio::task::spawn_blocking(move || {
                    if let Ok(conn) = open_akunarch_db_at(&db_save) {
                        let _ = crate::projects::mutate_project_manifest(
                            &conn,
                            &slug_save,
                            |manifest| {
                                manifest.cinema.mastered_audio_path = Some(out_owned);
                                manifest.cinema.mastered_lufs = Some(lufs as f32);
                                manifest.cinema.mastered_true_peak_dbtp = Some(dbtp as f32);
                                Ok(())
                            },
                        );
                    }
                })
                .await;
            }
            Ok(out_wav)
        }
        "cinema_render_pipeline" => {
            let blender_bin = resolve_blender_bin();
            let seq_script = resolve_script_path("render_cinema_sequence.py");
            let effect_bin = resolve_bin_tool("effectcraft-cli.exe");
            let audio_bin = resolve_bin_tool("akunarch-audio-cli.exe");
            let film_bin = resolve_bin_tool("filmcraft-cli.exe");
            let ffmpeg_bin = resolve_ffmpeg_bin();

            let project_slug = payload
                .get("project_slug")
                .and_then(Value::as_str)
                .map(str::trim)
                .unwrap_or("");
            if project_slug.is_empty() {
                return Err("Thiếu project_slug cho dây chuyền dựng phim Điện Ảnh VFX.".to_string());
            }

            let db_load = db_path.to_path_buf();
            let slug_load = project_slug.to_string();
            let proj = tokio::task::spawn_blocking(move || {
                let conn = open_akunarch_db_at(&db_load)?;
                crate::projects::get_project_by_slug(&conn, &slug_load)?
                    .ok_or_else(|| format!("Không tìm thấy dự án '{slug_load}'."))
            })
            .await
            .map_err(|e| e.to_string())??;

            let cinema_dir = Path::new(&proj.folder_path).join("cinema");
            std::fs::create_dir_all(&cinema_dir).map_err(|e| e.to_string())?;

            let duration_sec = payload
                .get("duration_sec")
                .and_then(Value::as_f64)
                .unwrap_or(proj.manifest.cinema.duration_sec)
                .clamp(2.0, 24.0);
            let fps = payload
                .get("fps")
                .and_then(Value::as_u64)
                .unwrap_or(proj.manifest.cinema.fps as u64)
                .clamp(12, 60);
            let raw_w = payload.get("width").and_then(Value::as_u64).unwrap_or(1280).max(320);
            let raw_h = payload.get("height").and_then(Value::as_u64).unwrap_or(720).max(180);
            let width = raw_w - (raw_w % 2);
            let height = raw_h - (raw_h % 2);
            let mood = payload
                .get("mood")
                .and_then(Value::as_str)
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .or_else(|| {
                    let m = proj.manifest.cinema.mood.trim();
                    (!m.is_empty()).then_some(m)
                })
                .unwrap_or("golden_hour")
                .to_string();

            let glb_source = payload
                .get("glb_path")
                .and_then(Value::as_str)
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .map(str::to_string)
                .or_else(|| proj.manifest.cinema.source_glb_path.clone())
                .or_else(|| proj.manifest.clockwork.glb_path.clone())
                .map(|p| blender_source_glb(&p))
                .unwrap_or_default();

            let plate_source = proj
                .manifest
                .manga_plates
                .first()
                .map(|p| p.beauty_path.clone())
                .or_else(|| proj.manifest.local_image_path.clone())
                .or_else(|| proj.manifest.concept_paths.first().cloned())
                .unwrap_or_default();

            let raw_mp4 = cinema_dir.join(format!("{}_raw.mp4", proj.slug));
            let thumb_jpg = cinema_dir.join(format!("{}_thumb.jpg", proj.slug));
            let depth_png = cinema_dir.join(format!("{}_depth.png", proj.slug));
            let kf_json = cinema_dir.join("keyframes.json");
            let _ = std::fs::write(
                &kf_json,
                serde_json::to_string_pretty(&proj.manifest.cinema.keyframes)
                    .unwrap_or_else(|_| "[]".into()),
            );

            // Step 1: Sequential Blender 5.2 Cycles OptiX Beauty + Depth Render (exits -> 0 MB VRAM)
            let mut b_args = vec![
                "--background".to_string(),
                "--python-exit-code".to_string(),
                "1".to_string(),
                "--python".to_string(),
                seq_script,
                "--".to_string(),
                "--out-raw-mp4".to_string(),
                raw_mp4.to_string_lossy().to_string(),
                "--out-thumb".to_string(),
                thumb_jpg.to_string_lossy().to_string(),
                "--out-depth".to_string(),
                depth_png.to_string_lossy().to_string(),
                "--keyframes-json".to_string(),
                kf_json.to_string_lossy().to_string(),
                "--duration".to_string(),
                format!("{duration_sec:.2}"),
                "--fps".to_string(),
                fps.to_string(),
                "--width".to_string(),
                width.to_string(),
                "--height".to_string(),
                height.to_string(),
                "--mood".to_string(),
                mood.clone(),
            ];
            if !glb_source.is_empty() && Path::new(&glb_source).is_file() {
                b_args.push("--glb".to_string());
                b_args.push(glb_source);
            } else if !plate_source.is_empty() && Path::new(&plate_source).is_file() {
                b_args.push("--plate".to_string());
                b_args.push(plate_source);
            } else {
                return Err(
                    "Dự án Điện ảnh cần gắn mô hình .glb hoặc ảnh Concept/Manga 2K làm bối cảnh quay."
                        .to_string(),
                );
            }
            if let Err(e) = run_hidden_command(
                &blender_bin,
                &b_args,
                900,
                "Cinema Step 1: Blender Cycles OptiX Beauty+Depth",
                cancel,
            )
            .await
            {
                let _ = std::fs::remove_file(&raw_mp4);
                return Err(e);
            }

            if let Err(e) = wait_if_personal_comfyui_busy(cancel).await {
                let _ = std::fs::remove_file(&raw_mp4);
                return Err(e);
            }

            // Step 2: Optional ComfyUI pass (chỉ chạy khi có workflow .api.json hợp lệ đã cấu hình) + mandatory POST /free VRAM release
            let mut visual_input = raw_mp4.clone();
            let mut visual_from_comfy = false;
            if proj.manifest.cinema.comfyui_enabled
                || payload
                    .get("comfyui_enabled")
                    .and_then(Value::as_bool)
                    .unwrap_or(false)
            {
                let wf_opt = payload
                    .get("comfyui_workflow")
                    .and_then(Value::as_str)
                    .map(str::trim)
                    .filter(|s| !s.is_empty())
                    .or_else(|| {
                        proj.manifest
                            .cinema
                            .comfyui_workflow_path
                            .as_deref()
                            .map(str::trim)
                            .filter(|s| !s.is_empty())
                    });
                let Some(wf_path) = wf_opt.filter(|p| Path::new(p).is_file()) else {
                    let _ = release_comfyui_vram_guarded(
                        INTERNAL_COMFYUI_URL,
                        &cancel.personal_comfyui_url,
                        cancel.personal_lock_path.as_deref(),
                        &cancel.filmforge_comfyui_url,
                    )
                    .await;
                    let _ = std::fs::remove_file(&raw_mp4);
                    return Err(
                        "Đã bật tùy chọn ComfyUI trong Điện ảnh nhưng chưa cấu hình cinema.comfyui_workflow_path trỏ tới tệp .api.json hợp lệ trên ổ đĩa. Hãy gắn file workflow đã kiểm thử hoặc tắt tùy chọn ComfyUI."
                            .to_string(),
                    );
                };
                let mut wf_payload = json!({
                    "workflow": wf_path,
                    "out_dir": cinema_dir.to_string_lossy().to_string(),
                    "prefix": format!("{}_comfy", proj.slug),
                });
                if depth_png.is_file() {
                    wf_payload["image"] = Value::String(depth_png.to_string_lossy().to_string());
                }
                if let Some(node_id) = payload.get("comfyui_image_node").and_then(Value::as_str) {
                    wf_payload["image_node"] = Value::String(node_id.to_string());
                }
                let mut set_overrides: Vec<Value> = payload
                    .get("comfyui_set")
                    .and_then(Value::as_array)
                    .cloned()
                    .unwrap_or_default();
                let prompt_txt = payload
                    .get("comfyui_prompt")
                    .and_then(Value::as_str)
                    .map(str::trim)
                    .filter(|s| !s.is_empty())
                    .unwrap_or_else(|| proj.manifest.cinema.comfyui_prompt.trim());
                if !prompt_txt.is_empty() {
                    if let Some(pnode) = payload
                        .get("comfyui_prompt_node")
                        .and_then(Value::as_str)
                        .map(str::trim)
                        .filter(|s| !s.is_empty())
                    {
                        set_overrides.push(Value::String(format!("{pnode}.text={prompt_txt}")));
                    }
                }
                if !set_overrides.is_empty() {
                    wf_payload["set"] = Value::Array(set_overrides);
                }
                let c_args = comfy_workflow_args(&wf_payload, &cinema_dir)?;
                let comfy_py = resolve_comfy_python();
                let comfy_res = run_hidden_command(
                    &comfy_py,
                    &c_args,
                    1800,
                    "Cinema Step 2: ComfyUI Workflow",
                    cancel,
                )
                .await;
                if comfy_res.is_err() || cancel.is_cancelled() {
                    interrupt_internal_comfyui(INTERNAL_COMFYUI_URL).await;
                }
                let _ = release_comfyui_vram_guarded(
                    INTERNAL_COMFYUI_URL,
                    &cancel.personal_comfyui_url,
                    cancel.personal_lock_path.as_deref(),
                    &cancel.filmforge_comfyui_url,
                )
                .await;
                let (comfy_stdout, _) = comfy_res?;
                let allow_image = payload
                    .get("comfyui_output")
                    .and_then(Value::as_str)
                    .is_some_and(|k| k.trim().eq_ignore_ascii_case("image"));
                (visual_input, visual_from_comfy) =
                    select_cinema_visual(&comfy_stdout, &raw_mp4, allow_image);
                if !visual_from_comfy {
                    cancel.warn(format!(
                        "Điện ảnh: ComfyUI không trả {} hợp lệ, đã dùng lại bản render Blender ({}). Log ComfyUI: {}",
                        if allow_image { "video/ảnh" } else { "video" },
                        raw_mp4.display(),
                        comfy_stdout.trim().chars().take(300).collect::<String>()
                    ));
                }
            }

            // Step 3: effectcraft-cli transparent VFX / Rune overlay
            let vfx_overlay = cinema_dir.join(format!("{}_vfx_overlay.png", proj.slug));
            let use_vfx = !proj
                .manifest
                .cinema
                .vfx_preset
                .trim()
                .eq_ignore_ascii_case("none");
            if use_vfx && Path::new(&effect_bin).is_file() {
                let e_args = vec![
                    "--demo".to_string(),
                    "render-frame".to_string(),
                    "--time".to_string(),
                    "1.25".to_string(),
                    "--transparent".to_string(),
                    "--out".to_string(),
                    vfx_overlay.to_string_lossy().to_string(),
                    "--json".to_string(),
                ];
                match run_hidden_command(&effect_bin, &e_args, 120, "Cinema Step 3: effectcraft-cli", cancel).await {
                    Ok(_) => {}
                    Err(e) if e == CANCELLED_SENTINEL || cancel.is_cancelled() => {
                        let _ = std::fs::remove_file(&raw_mp4);
                        return Err(CANCELLED_SENTINEL.to_string());
                    }
                    Err(e) => {
                        cancel.warn(format!("Lớp phủ VFX (effectcraft-cli) lỗi, bỏ qua lớp phủ: {e}"));
                    }
                }
            }

            // Step 4: ToneForge / akunarch-audio-cli -14.0 LUFS Mastering
            let mut primary_audio = proj
                .manifest
                .cinema
                .voice_track_path
                .clone()
                .filter(|p| Path::new(p).is_file())
                .or_else(|| {
                    proj.manifest
                        .cinema
                        .bgm_track_path
                        .clone()
                        .filter(|p| Path::new(p).is_file())
                })
                .or_else(|| {
                    proj.manifest
                        .bgm_audio_path
                        .clone()
                        .filter(|p| Path::new(p).is_file())
                })
                .unwrap_or_default();

            if primary_audio.is_empty() {
                let synth_pad = cinema_dir.join("_cinema_harmonic_bed.wav");
                synthesize_warm_ambient_pad_wav(&synth_pad, duration_sec)?;
                primary_audio = synth_pad.to_string_lossy().to_string();
            }

            let secondary_bgm = proj
                .manifest
                .cinema
                .bgm_track_path
                .clone()
                .or_else(|| proj.manifest.bgm_audio_path.clone())
                .filter(|p| Path::new(p).is_file() && !p.eq_ignore_ascii_case(&primary_audio))
                .unwrap_or_default();

            let master_wav = cinema_dir.join(format!("{}_master_14lufs.wav", proj.slug));
            let mut a_args = vec![
                "master".to_string(),
                "--in".to_string(),
                primary_audio,
                "--out".to_string(),
                master_wav.to_string_lossy().to_string(),
                "--target-lufs".to_string(),
                "-14.0".to_string(),
                "--ceiling-dbtp".to_string(),
                "-1.0".to_string(),
                "--duration-sec".to_string(),
                format!("{duration_sec:.2}"),
                "--json".to_string(),
            ];
            if !secondary_bgm.is_empty() {
                a_args.push("--bgm".to_string());
                a_args.push(secondary_bgm);
            }
            let (audio_stdout, _) = match run_hidden_command(
                &audio_bin,
                &a_args,
                180,
                "Cinema Step 4: ToneForge -14 LUFS Master",
                cancel,
            )
            .await
            {
                Ok(r) => r,
                Err(e) => {
                    let _ = std::fs::remove_file(&raw_mp4);
                    return Err(e);
                }
            };
            let audio_meta = parse_last_json_object(&audio_stdout);
            let mastered_lufs = audio_meta
                .get("output_integrated_lufs")
                .and_then(Value::as_f64)
                .unwrap_or(-14.0);
            let mastered_dbtp = audio_meta
                .get("output_true_peak_dbtp")
                .and_then(Value::as_f64)
                .unwrap_or(-1.2);

            // Step 5: Write Bilingual Subtitles (.vi.vtt, .en.vtt, .srt) + FFmpeg Composite + filmcraft probe
            write_cinema_subtitle_files(&cinema_dir, &proj.slug, &proj.manifest.cinema.subtitles)?;
            let srt_file = cinema_dir.join(format!("{}.srt", proj.slug));

            let final_mp4 = cinema_dir.join(format!("{}.mp4", proj.slug));
            let final_mp4_str = final_mp4.to_string_lossy().to_string();

            let mux_args = build_cinema_mux_args_ext(
                &visual_input,
                visual_from_comfy,
                (use_vfx && vfx_overlay.is_file()).then_some(vfx_overlay.as_path()),
                &master_wav,
                &final_mp4,
                width,
                height,
                fps,
                Some(duration_sec),
                Some(srt_file.as_path()),
            );
            let mux_res =
                run_hidden_command(&ffmpeg_bin, &mux_args, 300, "Cinema Step 5: FFmpeg H.264+AAC Mux", cancel)
                    .await;
            let _ = std::fs::remove_file(&raw_mp4);
            mux_res?;

            if Path::new(&film_bin).is_file() {
                match run_hidden_command(
                    &film_bin,
                    &["probe".to_string(), final_mp4_str.clone()],
                    30,
                    "filmcraft-cli probe",
                    cancel,
                )
                .await
                {
                    Ok(_) => {}
                    Err(e) if e == CANCELLED_SENTINEL || cancel.is_cancelled() => {
                        return Err(CANCELLED_SENTINEL.to_string());
                    }
                    Err(e) => {
                        cancel.warn(format!("filmcraft-cli probe cảnh báo trên video đầu ra: {e}"));
                    }
                }
            }

            if cancel.is_cancelled() {
                return Err(CANCELLED_SENTINEL.to_string());
            }

            let db_save = db_path.to_path_buf();
            let slug_save = project_slug.to_string();
            let mp4_save = final_mp4_str.clone();
            let thumb_save = thumb_jpg.to_string_lossy().to_string();
            let vfx_save = (use_vfx && vfx_overlay.is_file())
                .then(|| vfx_overlay.to_string_lossy().to_string());
            let wav_save = master_wav.to_string_lossy().to_string();

            let _ = tokio::task::spawn_blocking(move || {
                if let Ok(conn) = open_akunarch_db_at(&db_save) {
                    let _ = crate::projects::mutate_project_manifest(&conn, &slug_save, |manifest| {
                        manifest.cinema.video_path = Some(mp4_save);
                        if Path::new(&thumb_save).is_file() {
                            manifest.cinema.thumbnail_path = Some(thumb_save.clone());
                            if manifest.local_image_path.is_none() {
                                manifest.local_image_path = Some(thumb_save);
                            }
                        }
                        manifest.cinema.vfx_overlay_path = vfx_save;
                        manifest.cinema.mastered_audio_path = Some(wav_save);
                        manifest.cinema.mastered_lufs = Some(mastered_lufs as f32);
                        manifest.cinema.mastered_true_peak_dbtp = Some(mastered_dbtp as f32);
                        manifest.cinema.duration_sec = duration_sec;
                        manifest.cinema.fps = fps as u32;
                        manifest.cinema.mood = mood;
                        Ok(())
                    });
                }
            })
            .await;

            Ok(final_mp4_str)
        }
        other => Err(format!(
            "Chế độ thực thi '{other}' cho worker '{worker_kind}' sẽ được kích hoạt ở phân xưởng chuyên biệt tiếp theo."
        )),
    }
}

pub fn parse_comfy_output_path(stdout: &str) -> Option<PathBuf> {
    stdout
        .lines()
        .rev()
        .find_map(|l| l.trim().strip_prefix("OUTPUT="))
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(PathBuf::from)
}

/// Chọn hình ảnh đầu vào Step 5 sau ComfyUI: video thật (OUTPUT hoặc SAVED) > `raw_mp4` của Blender.
/// Ảnh đơn chỉ được nhận khi `allow_image` (payload khai workflow là workflow ảnh): workflow video chỉ để lại ảnh xem trước
/// thì không được thay bản render Blender bằng một khung hình lặp. Trả `(đường dẫn, từ_comfy)`; không bao giờ xóa `raw_mp4`.
pub fn select_cinema_visual(comfy_stdout: &str, raw_mp4: &Path, allow_image: bool) -> (PathBuf, bool) {
    let ext = |p: &Path| p.extension().and_then(|e| e.to_str()).map(str::to_ascii_lowercase).unwrap_or_default();
    let is_video = |p: &Path| matches!(ext(p).as_str(), "mp4" | "webm" | "mov");
    let is_image = |p: &Path| matches!(ext(p).as_str(), "png" | "jpg" | "jpeg" | "webp" | "bmp");
    let mut cands: Vec<PathBuf> = parse_comfy_output_path(comfy_stdout).into_iter().collect();
    cands.extend(
        comfy_stdout
            .lines()
            .filter_map(|l| l.trim().strip_prefix("SAVED="))
            .map(|s| PathBuf::from(s.trim())),
    );
    cands.retain(|p| p.is_file());
    let image = cands.iter().find(|p| allow_image && is_image(p));
    match cands.iter().find(|p| is_video(p)).or(image) {
        Some(p) => (p.clone(), true),
        None => (raw_mp4.to_path_buf(), false),
    }
}

pub fn build_cinema_mux_args(
    visual_input: &Path,
    visual_from_comfy: bool,
    vfx_overlay: Option<&Path>,
    master_wav: &Path,
    final_mp4: &Path,
    width: u64,
    height: u64,
    fps: u64,
) -> Vec<String> {
    build_cinema_mux_args_ext(
        visual_input,
        visual_from_comfy,
        vfx_overlay,
        master_wav,
        final_mp4,
        width,
        height,
        fps,
        None,
        None,
    )
}

pub fn build_cinema_mux_args_ext(
    visual_input: &Path,
    visual_from_comfy: bool,
    vfx_overlay: Option<&Path>,
    master_wav: &Path,
    final_mp4: &Path,
    width: u64,
    height: u64,
    fps: u64,
    duration_sec: Option<f64>,
    srt_path: Option<&Path>,
) -> Vec<String> {
    let visual_str = visual_input.to_string_lossy().to_string();
    let wav_str = master_wav.to_string_lossy().to_string();
    let final_str = final_mp4.to_string_lossy().to_string();
    let is_still_image = visual_input
        .extension()
        .and_then(|e| e.to_str())
        .is_some_and(|ext| {
            matches!(
                ext.to_ascii_lowercase().as_str(),
                "png" | "jpg" | "jpeg" | "webp" | "bmp"
            )
        });
    let valid_srt = srt_path.filter(|p| {
        std::fs::metadata(p)
            .map(|m| m.is_file() && m.len() > 0)
            .unwrap_or(false)
    });

    let mut args = vec!["-y".to_string()];
    if is_still_image {
        args.extend([
            "-loop".to_string(),
            "1".to_string(),
            "-framerate".to_string(),
            fps.to_string(),
        ]);
    }
    args.extend(["-i".to_string(), visual_str]);

    let sub_input_idx: usize;
    if let Some(vfx) = vfx_overlay {
        args.extend([
            "-loop".to_string(),
            "1".to_string(),
            "-i".to_string(),
            vfx.to_string_lossy().to_string(),
            "-i".to_string(),
            wav_str,
        ]);
        if let Some(srt) = valid_srt {
            args.extend(["-i".to_string(), srt.to_string_lossy().to_string()]);
        }
        sub_input_idx = 3;
        args.extend([
            "-filter_complex".to_string(),
            format!(
                "[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1[base];[1:v]scale={width}:{height},format=rgba,colorchannelmixer=aa=0.34[vfx];[base][vfx]overlay=0:0:shortest=1[vout]"
            ),
            "-map".to_string(),
            "[vout]".to_string(),
            "-map".to_string(),
            "2:a:0".to_string(),
            "-c:v".to_string(),
            "libx264".to_string(),
            "-pix_fmt".to_string(),
            "yuv420p".to_string(),
            "-crf".to_string(),
            "18".to_string(),
        ]);
    } else if is_still_image || visual_from_comfy {
        args.extend(["-i".to_string(), wav_str]);
        if let Some(srt) = valid_srt {
            args.extend(["-i".to_string(), srt.to_string_lossy().to_string()]);
        }
        sub_input_idx = 2;
        args.extend([
            "-vf".to_string(),
            format!(
                "scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1"
            ),
            "-map".to_string(),
            "0:v:0".to_string(),
            "-map".to_string(),
            "1:a:0".to_string(),
            "-c:v".to_string(),
            "libx264".to_string(),
            "-pix_fmt".to_string(),
            "yuv420p".to_string(),
            "-crf".to_string(),
            "18".to_string(),
        ]);
    } else {
        args.extend(["-i".to_string(), wav_str]);
        if let Some(srt) = valid_srt {
            args.extend(["-i".to_string(), srt.to_string_lossy().to_string()]);
        }
        sub_input_idx = 2;
        args.extend([
            "-map".to_string(),
            "0:v:0".to_string(),
            "-map".to_string(),
            "1:a:0".to_string(),
            "-c:v".to_string(),
            "copy".to_string(),
        ]);
    }

    if valid_srt.is_some() {
        args.extend([
            "-map".to_string(),
            format!("{sub_input_idx}:s:0"),
            "-c:s".to_string(),
            "mov_text".to_string(),
        ]);
    }

    args.extend([
        "-c:a".to_string(),
        "aac".to_string(),
        "-b:a".to_string(),
        "192k".to_string(),
        "-shortest".to_string(),
    ]);
    if let Some(dur) = duration_sec.filter(|d| *d >= 0.5) {
        args.extend(["-t".to_string(), format!("{dur:.2}")]);
    }
    args.extend([
        "-movflags".to_string(),
        "+faststart".to_string(),
        final_str,
    ]);
    args
}

fn format_vtt_timestamp(sec: f64) -> String {
    let total_ms = (sec.max(0.0) * 1000.0).round() as u64;
    let hours = total_ms / 3_600_000;
    let mins = (total_ms % 3_600_000) / 60_000;
    let secs = (total_ms % 60_000) / 1000;
    let ms = total_ms % 1000;
    format!("{hours:02}:{mins:02}:{secs:02}.{ms:03}")
}

fn format_srt_timestamp(sec: f64) -> String {
    format_vtt_timestamp(sec).replace('.', ",")
}

pub fn write_cinema_subtitle_files(
    cinema_dir: &Path,
    slug: &str,
    cues: &[crate::projects::CinemaSubtitleCue],
) -> Result<(), String> {
    std::fs::create_dir_all(cinema_dir).map_err(|e| e.to_string())?;
    let mut vi_vtt = String::from("WEBVTT\n\n");
    let mut en_vtt = String::from("WEBVTT\n\n");
    let mut bi_srt = String::new();

    for (idx, cue) in cues.iter().enumerate() {
        let start_vtt = format_vtt_timestamp(cue.start_sec);
        let end_vtt = format_vtt_timestamp(cue.end_sec.max(cue.start_sec + 0.4));
        let start_srt = format_srt_timestamp(cue.start_sec);
        let end_srt = format_srt_timestamp(cue.end_sec.max(cue.start_sec + 0.4));

        if !cue.text_vi.trim().is_empty() {
            vi_vtt.push_str(&format!(
                "{}\n{} --> {}\n{}\n\n",
                idx + 1,
                start_vtt,
                end_vtt,
                cue.text_vi.trim()
            ));
        }
        if !cue.text_en.trim().is_empty() {
            en_vtt.push_str(&format!(
                "{}\n{} --> {}\n{}\n\n",
                idx + 1,
                start_vtt,
                end_vtt,
                cue.text_en.trim()
            ));
        }
        let combined = match (cue.text_vi.trim().is_empty(), cue.text_en.trim().is_empty()) {
            (false, false) => format!("{}\n{}", cue.text_vi.trim(), cue.text_en.trim()),
            (false, true) => cue.text_vi.trim().to_string(),
            (true, false) => cue.text_en.trim().to_string(),
            (true, true) => continue,
        };
        bi_srt.push_str(&format!(
            "{}\n{} --> {}\n{}\n\n",
            idx + 1,
            start_srt,
            end_srt,
            combined
        ));
    }

    std::fs::write(cinema_dir.join(format!("{slug}.vi.vtt")), vi_vtt).map_err(|e| e.to_string())?;
    std::fs::write(cinema_dir.join(format!("{slug}.en.vtt")), en_vtt).map_err(|e| e.to_string())?;
    std::fs::write(cinema_dir.join(format!("{slug}.srt")), bi_srt).map_err(|e| e.to_string())?;
    Ok(())
}

/// Synthesizes a clean stereo 48kHz 16-bit warm acoustic pad (D-minor fifths + bronze bell overtones)
/// when a Cinema project has no external FL Studio BGM or TTS WAV attached yet, so ToneForge DSP
/// always has rich musical content to master to `-14.0 LUFS`.
pub fn synthesize_warm_ambient_pad_wav(out_path: &Path, duration_sec: f64) -> Result<(), String> {
    if let Some(parent) = out_path.parent() {
        std::fs::create_dir_all(parent).map_err(|e| e.to_string())?;
    }
    let sr: u32 = 48_000;
    let channels: u16 = 2;
    let frames = ((duration_sec.clamp(1.5, 60.0)) * (sr as f64)).round() as usize;
    let data_bytes = (frames * (channels as usize) * 2) as u32;

    let mut buf = Vec::with_capacity(44 + data_bytes as usize);
    buf.extend_from_slice(b"RIFF");
    buf.extend_from_slice(&(36u32 + data_bytes).to_le_bytes());
    buf.extend_from_slice(b"WAVEfmt ");
    buf.extend_from_slice(&16u32.to_le_bytes());
    buf.extend_from_slice(&1u16.to_le_bytes()); // PCM
    buf.extend_from_slice(&channels.to_le_bytes());
    buf.extend_from_slice(&sr.to_le_bytes());
    buf.extend_from_slice(&(sr * (channels as u32) * 2).to_le_bytes());
    buf.extend_from_slice(&(channels * 2).to_le_bytes());
    buf.extend_from_slice(&16u16.to_le_bytes());
    buf.extend_from_slice(b"data");
    buf.extend_from_slice(&data_bytes.to_le_bytes());

    let dur = frames as f64 / (sr as f64);
    for i in 0..frames {
        let t = (i as f64) / (sr as f64);
        let fade_in = (t / 0.45).clamp(0.0, 1.0);
        let fade_out = ((dur - t) / 0.65).clamp(0.0, 1.0);
        let env = fade_in * fade_out;

        let slow_lfo = 0.85 + 0.15 * (2.0 * std::f64::consts::PI * 0.22 * t).sin();
        // Warm D2 (73.42 Hz) + A2 (110.0 Hz) + D3 (146.83 Hz) + F3 (174.61 Hz) + A3 (220.0 Hz)
        let l = env
            * slow_lfo
            * (0.28 * (2.0 * std::f64::consts::PI * 73.42 * t).sin()
                + 0.22 * (2.0 * std::f64::consts::PI * 110.00 * t + 0.18).sin()
                + 0.17 * (2.0 * std::f64::consts::PI * 146.83 * t).sin()
                + 0.11 * (2.0 * std::f64::consts::PI * 220.05 * t + 0.4).sin()
                + 0.06 * (-t * 0.65).exp() * (2.0 * std::f64::consts::PI * 440.0 * t).sin());
        let r = env
            * slow_lfo
            * (0.28 * (2.0 * std::f64::consts::PI * 73.42 * t).sin()
                + 0.22 * (2.0 * std::f64::consts::PI * 110.08 * t - 0.18).sin()
                + 0.17 * (2.0 * std::f64::consts::PI * 174.61 * t + 0.25).sin()
                + 0.11 * (2.0 * std::f64::consts::PI * 219.95 * t - 0.3).sin()
                + 0.06 * (-t * 0.65).exp() * (2.0 * std::f64::consts::PI * 587.33 * t).sin());

        let sl = (l.clamp(-0.95, 0.95) * 32767.0).round() as i16;
        let sr_sample = (r.clamp(-0.95, 0.95) * 32767.0).round() as i16;
        buf.extend_from_slice(&sl.to_le_bytes());
        buf.extend_from_slice(&sr_sample.to_le_bytes());
    }

    std::fs::write(out_path, buf).map_err(|e| format!("Không ghi được WAV nền: {e}"))
}

fn offline_vram_telemetry() -> VramTelemetry {
    VramTelemetry {
        gpu_available: false,
        gpu_name: "GPU Offline / Không đọc được nvidia-smi".to_string(),
        total_mb: 0,
        used_mb: 0,
        free_mb: 0,
        utilization_pct: 0,
        temperature_c: 0,
        vram_budget_mb: 16384,
        within_16gb_budget: true,
        app_used_mb: 0,
        webview_used_mb: 0,
        worker_used_mb: 0,
        other_system_mb: 0,
        app_vram_available: false,
    }
}

fn parse_nvidia_smi_csv(text: &str) -> Option<VramTelemetry> {
    text.lines()
        .filter_map(|line| {
            let parts: Vec<&str> = line.split(',').map(str::trim).collect();
            if parts.len() < 6 {
                return None;
            }
            let total_mb = parts[1].parse::<i64>().ok()?;
            let used_mb = parts[2].parse::<i64>().unwrap_or(0);
            let free_mb = parts[3].parse::<i64>().unwrap_or((total_mb - used_mb).max(0));
            let utilization_pct = parts[4].parse::<i64>().unwrap_or(0);
            let temperature_c = parts[5].parse::<i64>().unwrap_or(0);
            let budget = 16384i64.min(total_mb.max(512));
            Some(VramTelemetry {
                gpu_available: true,
                gpu_name: parts[0].to_string(),
                total_mb,
                used_mb,
                free_mb,
                utilization_pct,
                temperature_c,
                vram_budget_mb: budget,
                within_16gb_budget: used_mb <= (budget - 512),
                app_used_mb: 0,
                webview_used_mb: 0,
                worker_used_mb: 0,
                other_system_mb: used_mb,
                app_vram_available: false,
            })
        })
        .max_by_key(|t| (t.total_mb, t.free_mb))
}

/// Asynchronous bounded VRAM probe (`2000ms` timeout + `kill_on_drop`) so a hung GPU display driver
/// can never stall Tauri IPC or `GpuJobQueue`.
pub async fn probe_nvidia_vram_async() -> VramTelemetry {
    // Test không được spawn nvidia-smi thật (kể cả qua probe_vram_with_app).
    #[cfg(test)]
    return offline_vram_telemetry();
    #[cfg(not(test))]
    probe_nvidia_vram_via_smi().await
}

#[cfg(not(test))]
async fn probe_nvidia_vram_via_smi() -> VramTelemetry {
    let mut cmd = tokio::process::Command::new("nvidia-smi");
    cmd.args([
        "--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu",
        "--format=csv,noheader,nounits",
    ]);
    cmd.kill_on_drop(true);
    #[cfg(windows)]
    {
        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
        cmd.creation_flags(CREATE_NO_WINDOW);
    }

    if let Ok(Ok(out)) =
        tokio::time::timeout(std::time::Duration::from_millis(2000), cmd.output()).await
    {
        if out.status.success() {
            let text = String::from_utf8_lossy(&out.stdout);
            if let Some(parsed) = parse_nvidia_smi_csv(&text) {
                return parsed;
            }
        }
    }
    offline_vram_telemetry()
}

pub async fn release_comfyui_vram(comfyui_base_url: Option<&str>) -> VramReleaseResult {
    let url = comfyui_base_url
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or(INTERNAL_COMFYUI_URL);
    let personal_lock = akunarch_data_dir().join("personal_comfyui_8189.lock");
    release_comfyui_vram_guarded(
        url,
        PERSONAL_COMFYUI_URL,
        Some(&personal_lock),
        FILMFORGE_COMFYUI_URL,
    )
    .await
}

fn is_external_comfyui_port(url: &str) -> bool {
    let trimmed = url.trim().trim_end_matches('/');
    trimmed.ends_with(":8188") || trimmed.ends_with(":8189")
}

/// Chỉ từ chối `/free` tới cổng ngoài (:8188/:8189). `/free` trên :8187 của chính Akunarch luôn gửi, kể cả khi bên khác
/// bận: xả model của mình là nhường VRAM; ba tham số cuối giữ nguyên chữ ký cho các nơi gọi.
pub async fn release_comfyui_vram_guarded(
    target_url: &str,
    _personal_url: &str,
    _personal_lock_path: Option<&Path>,
    _filmforge_url: &str,
) -> VramReleaseResult {
    if is_external_comfyui_port(target_url) {
        let vram_after = probe_vram_with_app().await;
        return VramReleaseResult {
            comfyui_reachable: false,
            unloaded_models: false,
            message: format!(
                "Từ chối gửi /free tới {target_url}: Akunarch chỉ được xả VRAM ComfyUI nội bộ (:8187)."
            ),
            vram_after,
        };
    }
    release_comfyui_vram_inner(target_url).await
}

fn http_probe_client() -> &'static reqwest::Client {
    static CLIENT: std::sync::OnceLock<reqwest::Client> = std::sync::OnceLock::new();
    CLIENT.get_or_init(|| {
        reqwest::Client::builder()
            .timeout(std::time::Duration::from_millis(1800))
            .build()
            .unwrap_or_default()
    })
}

async fn comfyui_queue_alive(base_url: &str) -> bool {
    if base_url.trim().is_empty() {
        return false;
    }
    let endpoint = format!("{}/queue", base_url.trim_end_matches('/'));
    matches!(
        http_probe_client()
            .get(&endpoint)
            .timeout(std::time::Duration::from_millis(1500))
            .send()
            .await,
        Ok(r) if r.status().is_success()
    )
}

async fn comfyui_queue_has_active_work(base_url: &str) -> bool {
    if base_url.trim().is_empty() {
        return false;
    }
    let endpoint = format!("{}/queue", base_url.trim_end_matches('/'));
    let Ok(resp) = http_probe_client()
        .get(&endpoint)
        .timeout(std::time::Duration::from_millis(1500))
        .send()
        .await
    else {
        return false;
    };
    if !resp.status().is_success() {
        return false;
    }
    let Ok(val) = resp.json::<Value>().await else {
        return false;
    };
    let running = val
        .get("queue_running")
        .and_then(Value::as_array)
        .is_some_and(|a| !a.is_empty());
    let pending = val
        .get("queue_pending")
        .and_then(Value::as_array)
        .is_some_and(|a| !a.is_empty());
    running || pending
}

async fn release_comfyui_vram_inner(base_url: &str) -> VramReleaseResult {
    let endpoint = format!("{}/free", base_url.trim_end_matches('/'));
    let resp = http_probe_client()
        .post(&endpoint)
        .json(&json!({
            "unload_models": true,
            "free_memory": true
        }))
        .send()
        .await;

    let vram_after = probe_vram_with_app().await;

    match resp {
        Ok(r) if r.status().is_success() => VramReleaseResult {
            comfyui_reachable: true,
            unloaded_models: true,
            message: format!(
                "Đã giải phóng mô hình ComfyUI thành công. VRAM trống hiện tại: {} MB.",
                vram_after.free_mb
            ),
            vram_after,
        },
        Ok(r) => VramReleaseResult {
            comfyui_reachable: true,
            unloaded_models: false,
            message: format!(
                "ComfyUI phản hồi HTTP {} khi gọi /free. VRAM trống: {} MB.",
                r.status(),
                vram_after.free_mb
            ),
            vram_after,
        },
        Err(_) => VramReleaseResult {
            comfyui_reachable: false,
            unloaded_models: false,
            message: format!(
                "ComfyUI ({base_url}) hiện đang tắt (0 MB chiếm dụng bởi ComfyUI). VRAM trống sẵn sàng: {} MB.",
                vram_after.free_mb
            ),
            vram_after,
        },
    }
}

async fn interrupt_internal_comfyui(base_url: &str) {
    if base_url.trim().is_empty() || is_external_comfyui_port(base_url) {
        return;
    }
    let endpoint = format!("{}/interrupt", base_url.trim_end_matches('/'));
    let _ = http_probe_client()
        .post(&endpoint)
        .timeout(std::time::Duration::from_millis(1200))
        .send()
        .await;
}

const REMOTE_PROMPT_STATE_FILE: &str = ".remote_prompt_id.json";
const REMOTE_RESUME_MAX_AGE_SECS: f64 = 7200.0;

fn has_live_resumable_entries(out_dir: &Path, current_base_url: &str) -> bool {
    let state_path = out_dir.join(REMOTE_PROMPT_STATE_FILE);
    let Ok(raw) = std::fs::read_to_string(&state_path) else {
        return false;
    };
    let Ok(doc) = serde_json::from_str::<Value>(&raw) else {
        return false;
    };
    let clean_base = current_base_url.trim_end_matches('/');
    let now_secs = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0);

    let entry_live = |rec: &Value| -> bool {
        let pid_ok = rec
            .get("prompt_id")
            .and_then(Value::as_str)
            .is_some_and(|s| !s.trim().is_empty());
        let base_ok = rec
            .get("base_url")
            .and_then(Value::as_str)
            .is_some_and(|b| b.trim_end_matches('/') == clean_base);
        let ts = rec.get("created_at").and_then(Value::as_f64).unwrap_or(0.0);
        let age_ok = ts <= 0.0 || now_secs <= 0.0 || (now_secs - ts) <= REMOTE_RESUME_MAX_AGE_SECS;
        pid_ok && base_ok && age_ok
    };

    if let Some(entries) = doc.get("entries").and_then(Value::as_object) {
        return entries.values().any(entry_live);
    }
    entry_live(&doc)
}

/// Khi hủy job trên Làn Remote: xóa các tệp tải dở `.part`/`.tmp` trong `out_dir` và chỉ gỡ đúng mục của `job_id`
/// khỏi `.remote_prompt_id.json` (giữ nguyên `prompt_id` chờ nối lại của các job anh em cùng thư mục).
pub fn cleanup_cancelled_remote_job_files(out_dir: &Path, job_id: i64) {
    if let Ok(entries) = std::fs::read_dir(out_dir) {
        for entry in entries.flatten() {
            let p = entry.path();
            let Some(name) = p.file_name().and_then(|n| n.to_str()) else {
                continue;
            };
            let is_part = name.starts_with('.') && name.ends_with(".part");
            let is_state_tmp =
                name.starts_with(".remote_prompt_id.json.") && name.ends_with(".tmp");
            if is_part || is_state_tmp {
                let _ = std::fs::remove_file(&p);
            }
        }
    }

    let state_path = out_dir.join(REMOTE_PROMPT_STATE_FILE);
    let Ok(raw) = std::fs::read_to_string(&state_path) else {
        return;
    };
    let Ok(mut doc) = serde_json::from_str::<Value>(&raw) else {
        let _ = std::fs::remove_file(&state_path);
        return;
    };

    if let Some(entries) = doc.get_mut("entries").and_then(Value::as_object_mut) {
        entries.retain(|_, rec| {
            let rec_jid = rec.get("job_id").and_then(Value::as_i64).unwrap_or(0);
            rec_jid != job_id
        });
        if entries.is_empty() {
            let _ = std::fs::remove_file(&state_path);
            return;
        }
        if let Some((latest_fp, latest_rec)) = entries
            .iter()
            .max_by(|a, b| {
                let ta = a.1.get("created_at").and_then(Value::as_f64).unwrap_or(0.0);
                let tb = b.1.get("created_at").and_then(Value::as_f64).unwrap_or(0.0);
                ta.partial_cmp(&tb).unwrap_or(std::cmp::Ordering::Equal)
            })
            .map(|(k, v)| (k.clone(), v.clone()))
        {
            let rebuilt = json!({
                "prompt_id": latest_rec.get("prompt_id").cloned().unwrap_or(Value::Null),
                "base_url": latest_rec.get("base_url").cloned().unwrap_or_else(|| json!("")),
                "fingerprint": latest_fp,
                "created_at": latest_rec.get("created_at").cloned().unwrap_or_else(|| json!(0.0)),
                "job_id": latest_rec.get("job_id").cloned().unwrap_or_else(|| json!(0)),
                "entries": doc["entries"].clone(),
            });
            let tmp_path = out_dir.join(".remote_prompt_id.json.cleanup.tmp");
            if let Ok(serialized) = serde_json::to_string_pretty(&rebuilt) {
                if std::fs::write(&tmp_path, serialized).is_ok() {
                    let _ = std::fs::rename(&tmp_path, &state_path);
                }
            }
        }
    } else {
        let doc_jid = doc.get("job_id").and_then(Value::as_i64).unwrap_or(job_id);
        if doc_jid == job_id {
            let _ = std::fs::remove_file(&state_path);
        }
    }
}

fn count_remote_jobs_by_status(conn: &Connection, status: &str) -> i64 {
    let sql = format!("SELECT COUNT(*) FROM gpu_jobs WHERE status = ?1 AND ({REMOTE_COMFY_SQL_CLAUSE})");
    conn.query_row(&sql, params![status], |r| r.get(0))
        .unwrap_or(0)
}

pub fn count_queued_remote_jobs(conn: &Connection) -> i64 {
    count_remote_jobs_by_status(conn, "queued")
}

pub fn count_running_remote_jobs(conn: &Connection) -> i64 {
    count_remote_jobs_by_status(conn, "running")
}

pub fn count_active_or_queued_remote_jobs(conn: &Connection) -> i64 {
    let sql = format!(
        "SELECT COUNT(*) FROM gpu_jobs WHERE status IN ('queued', 'running') AND ({REMOTE_COMFY_SQL_CLAUSE})"
    );
    conn.query_row(&sql, [], |r| r.get(0)).unwrap_or(0)
}

fn remote_http_client() -> &'static reqwest::Client {
    static REMOTE_CLIENT: std::sync::OnceLock<reqwest::Client> = std::sync::OnceLock::new();
    REMOTE_CLIENT.get_or_init(|| {
        reqwest::Client::builder()
            .redirect(reqwest::redirect::Policy::none())
            .user_agent(SELORSON_USER_AGENT)
            .connect_timeout(std::time::Duration::from_secs(10))
            .timeout(std::time::Duration::from_secs(15))
            .build()
            .unwrap_or_default()
    })
}

pub(crate) fn attach_remote_bearer(
    req: reqwest::RequestBuilder,
    token: Option<&str>,
) -> Result<reqwest::RequestBuilder, String> {
    let Some(tok) = token.map(str::trim).filter(|s| !s.is_empty()) else {
        return Ok(req);
    };
    let mut hv = reqwest::header::HeaderValue::from_str(&format!("Bearer {tok}"))
        .map_err(|_| "Khóa bảo mật Bearer Token chứa ký tự header không hợp lệ.".to_string())?;
    hv.set_sensitive(true);
    Ok(req.header(reqwest::header::AUTHORIZATION, hv))
}

async fn free_remote_comfyui(endpoint: &ResolvedRemoteEndpoint) {
    let url = format!("{}/free", endpoint.parsed.base_url.trim_end_matches('/'));
    if let Ok(req) = attach_remote_bearer(
        remote_http_client()
            .post(&url)
            .timeout(std::time::Duration::from_secs(10))
            .json(&json!({
                "unload_models": true,
                "free_memory": true
            })),
        endpoint.bearer_token.as_deref(),
    ) {
        let _ = req.send().await;
    }
}

async fn interrupt_remote_comfyui(endpoint: &ResolvedRemoteEndpoint) {
    let url = format!("{}/interrupt", endpoint.parsed.base_url.trim_end_matches('/'));
    if let Ok(req) = attach_remote_bearer(
        remote_http_client()
            .post(&url)
            .timeout(std::time::Duration::from_millis(2500)),
        endpoint.bearer_token.as_deref(),
    ) {
        let _ = req.send().await;
    }
}

pub async fn probe_remote_comfy_endpoint(
    endpoint: &ResolvedRemoteEndpoint,
    active_target: &str,
) -> Result<ComfyCloudProbeResult, String> {
    let base = endpoint.parsed.base_url.trim_end_matches('/');
    let display = endpoint.parsed.display_url.clone();
    let tok = endpoint.bearer_token.as_deref();

    let health_url = format!("{base}/selorson/health");
    let health_req = attach_remote_bearer(remote_http_client().get(&health_url), tok)?;
    match health_req.send().await {
        Ok(resp) => {
            let code = resp.status().as_u16();
            if code == 401 || code == 403 {
                return Err(format!(
                    "Trạm GPU Colab từ chối khóa bảo mật (HTTP {code}) — hãy bấm Chép dòng kết nối (URL#Token) trên Colab rồi dán lại."
                ));
            }
            if code == 530 || code == 502 || code == 503 {
                return Ok(ComfyCloudProbeResult {
                    reachable: false,
                    authenticated: false,
                    target: active_target.to_string(),
                    base_url: display,
                    mode: "offline".to_string(),
                    message: "Trạm GPU Colab hiện đang tắt hoặc đường hầm đã đóng.".to_string(),
                });
            }
            if resp.status().is_success() {
                let body = resp.json::<Value>().await.unwrap_or_else(|_| json!({}));
                if body.get("shutting_down").and_then(Value::as_bool) == Some(true) {
                    return Ok(ComfyCloudProbeResult {
                        reachable: false,
                        authenticated: true,
                        target: active_target.to_string(),
                        base_url: display,
                        mode: "shutting_down".to_string(),
                        message: "Trạm GPU Colab đang sao lưu Outbox Drive và tắt máy...".to_string(),
                    });
                }
                let mode = body
                    .get("mode")
                    .and_then(Value::as_str)
                    .unwrap_or("colab")
                    .to_string();
                let synced = body
                    .get("outbox_files_synced")
                    .and_then(Value::as_i64)
                    .unwrap_or(0);
                return Ok(ComfyCloudProbeResult {
                    reachable: true,
                    authenticated: true,
                    target: active_target.to_string(),
                    base_url: display,
                    mode: mode.clone(),
                    message: format!(
                        "Đã kết nối Trạm GPU Colab sẵn sàng (chế độ {mode}, Outbox Drive đã lưu {synced} tệp)."
                    ),
                });
            }
            if code == 404 {
                // Hỗ trợ cả kết nối SSH Port Forwarding trực tiếp tới ComfyUI gốc không qua proxy /selorson/health
                let stats_url = format!("{base}/system_stats");
                let stats_req = attach_remote_bearer(remote_http_client().get(&stats_url), tok)?;
                if let Ok(sr) = stats_req.send().await {
                    if sr.status().as_u16() == 401 || sr.status().as_u16() == 403 {
                        return Err(format!(
                            "Máy chủ ComfyUI từ xa từ chối khóa bảo mật (HTTP {}).",
                            sr.status().as_u16()
                        ));
                    }
                    if sr.status().is_success() {
                        return Ok(ComfyCloudProbeResult {
                            reachable: true,
                            authenticated: true,
                            target: active_target.to_string(),
                            base_url: display,
                            mode: "comfyui_direct".to_string(),
                            message: "Đã kết nối trực tiếp máy chủ ComfyUI từ xa sẵn sàng.".to_string(),
                        });
                    }
                }
            }
            Ok(ComfyCloudProbeResult {
                reachable: false,
                authenticated: false,
                target: active_target.to_string(),
                base_url: display,
                mode: "error".to_string(),
                message: format!("Trạm GPU phản hồi mã HTTP {code}."),
            })
        }
        Err(_) => Ok(ComfyCloudProbeResult {
            reachable: false,
            authenticated: false,
            target: active_target.to_string(),
            base_url: display,
            mode: "offline".to_string(),
            message: "Trạm GPU Colab hiện đang tắt hoặc chưa mở đường hầm kết nối.".to_string(),
        }),
    }
}

pub async fn shutdown_remote_comfy_endpoint(
    endpoint: &ResolvedRemoteEndpoint,
    reason: &str,
) -> Result<ComfyCloudShutdownResult, String> {
    let clean_reason: String = reason
        .chars()
        .filter(|c| !c.is_control())
        .collect::<String>()
        .trim()
        .chars()
        .take(120)
        .collect();
    let final_reason = if clean_reason.is_empty() {
        "akunarch_done".to_string()
    } else {
        clean_reason
    };

    let url = format!(
        "{}/selorson/shutdown",
        endpoint.parsed.base_url.trim_end_matches('/')
    );
    let tok = endpoint.bearer_token.as_deref();
    let mut last_err = String::new();

    for attempt in 0..2 {
        let req = attach_remote_bearer(
            remote_http_client()
                .post(&url)
                .timeout(std::time::Duration::from_secs(30))
                .json(&json!({ "reason": final_reason })),
            tok,
        )?;
        match req.send().await {
            Ok(resp) => {
                let code = resp.status().as_u16();
                if resp.status().is_success() {
                    return Ok(ComfyCloudShutdownResult {
                        ok: true,
                        status: "shutting_down".to_string(),
                        reason: final_reason,
                        message: "Đã gửi lệnh sao lưu Outbox Drive và tắt máy Colab ngay trong 5 giây."
                            .to_string(),
                    });
                }
                if code == 530 {
                    return Ok(ComfyCloudShutdownResult {
                        ok: true,
                        status: "already_offline".to_string(),
                        reason: final_reason,
                        message: "Đường hầm Cloudflare báo HTTP 530 — máy ảo Colab đã tắt từ trước."
                            .to_string(),
                    });
                }
                if code == 401 || code == 403 {
                    return Err(format!(
                        "Không tắt được Colab do sai khóa bảo mật (HTTP {code}) — hãy mở tab Colab bấm Ngắt kết nối và xóa thời gian chạy để tránh tốn điểm CU."
                    ));
                }
                if code == 404 {
                    return Err(
                        "Máy chủ từ xa không hỗ trợ /selorson/shutdown (HTTP 404, có thể đang nối thẳng ComfyUI gốc) — hãy tự tắt máy chủ từ xa để tránh tốn tài nguyên."
                            .to_string(),
                    );
                }
                last_err = format!(
                    "Không xác nhận được lệnh tắt Colab (HTTP {code}) — hãy kiểm tra tab Colab và bấm Ngắt kết nối và xóa thời gian chạy để tránh tốn điểm CU."
                );
                if !matches!(code, 502 | 503 | 504) || attempt >= 1 {
                    return Err(last_err);
                }
            }
            Err(e) => {
                let clean_e = redact_comfy_secrets(&e.to_string(), tok);
                last_err = format!(
                    "Không liên lạc được với Trạm GPU Colab để xác nhận tắt máy ({clean_e}) — hãy kiểm tra mạng hoặc mở tab Colab tắt thủ công để tránh tốn điểm CU."
                );
                if attempt >= 1 {
                    return Err(last_err);
                }
            }
        }
        tokio::time::sleep(std::time::Duration::from_millis(1500)).await;
    }

    Err(last_err)
}

fn queued_or_running_remote_ids(conn: &Connection, status: &str) -> Vec<i64> {
    let sql = format!("SELECT id FROM gpu_jobs WHERE status = ?1 AND ({REMOTE_COMFY_SQL_CLAUSE}) ORDER BY id ASC");
    let Ok(mut stmt) = conn.prepare(&sql) else {
        return Vec::new();
    };
    stmt.query_map(params![status], |r| r.get::<_, i64>(0))
        .map(|it| it.flatten().collect())
        .unwrap_or_default()
}

#[derive(Debug, Clone, Serialize)]
pub struct CloudReviewResult {
    pub job: GpuJobRow,
    pub part_path: String,
    pub archived_previous: Option<String>,
}

/// Tên chi tiết an toàn cho `parts/<tên>.glb` (chữ, số, `_`, `-`).
pub fn sanitize_part_name(raw: &str) -> Result<String, String> {
    let cleaned: String = raw
        .trim()
        .trim_end_matches(".glb")
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() || c == '_' || c == '-' { c } else { '_' })
        .collect();
    let cleaned = cleaned.trim_matches(|c| c == '_' || c == '-' || c == '.').chars().take(80).collect::<String>();
    if cleaned.is_empty() {
        return Err("Tên chi tiết trống hoặc không hợp lệ.".to_string());
    }
    Ok(cleaned)
}

/// Các node `KSampler` có `seed` trong workflow API (đổi seed khi Đúc lại).
pub fn ksampler_seed_nodes(workflow: &Path) -> Vec<String> {
    let Ok(raw) = std::fs::read_to_string(workflow) else {
        return Vec::new();
    };
    let Ok(Value::Object(map)) = serde_json::from_str::<Value>(&raw) else {
        return Vec::new();
    };
    let mut ids: Vec<String> = map
        .iter()
        .filter(|(_, v)| {
            v.get("class_type").and_then(Value::as_str) == Some("KSampler")
                && v.get("inputs").and_then(|i| i.get("seed")).is_some_and(Value::is_number)
        })
        .map(|(k, _)| k.clone())
        .collect();
    ids.sort_by_key(|k| k.parse::<i64>().unwrap_or(i64::MAX));
    ids
}

pub fn get_gpu_job_by_id(conn: &Connection, job_id: i64) -> Result<GpuJobRow, String> {
    conn.query_row(
        "SELECT id, project_id, worker_kind, payload_json, status, progress_pct,
                vram_peak_mb, output_path, error_log, created_at, updated_at
         FROM gpu_jobs
         WHERE id = ?1",
        params![job_id],
        map_gpu_job_row,
    )
    .map_err(|e| format!("Không tìm thấy gpu_job #{job_id}: {e}"))
}

pub fn list_gpu_jobs(conn: &Connection, limit: usize) -> Result<Vec<GpuJobRow>, String> {
    let mut stmt = conn
        .prepare(
            "SELECT id, project_id, worker_kind, payload_json, status, progress_pct,
                    vram_peak_mb, output_path, error_log, created_at, updated_at
             FROM gpu_jobs
             ORDER BY CASE status WHEN 'running' THEN 0 WHEN 'queued' THEN 1 ELSE 2 END, id DESC
             LIMIT ?1",
        )
        .map_err(|e| format!("Lỗi đọc danh sách gpu_jobs: {e}"))?;
    let rows = stmt
        .query_map(params![limit.max(1) as i64], map_gpu_job_row)
        .map_err(|e| format!("Lỗi duyệt gpu_jobs: {e}"))?;
    let mut out = Vec::new();
    for r in rows {
        out.push(r.map_err(|e| e.to_string())?);
    }
    Ok(out)
}

fn map_gpu_job_row(r: &rusqlite::Row<'_>) -> rusqlite::Result<GpuJobRow> {
    let payload_raw: String = r.get(3)?;
    let payload: Value = serde_json::from_str(&payload_raw).unwrap_or_else(|_| json!({}));
    Ok(GpuJobRow {
        id: r.get(0)?,
        project_id: r.get(1)?,
        worker_kind: r.get(2)?,
        payload,
        status: r.get(4)?,
        progress_pct: r.get(5)?,
        vram_peak_mb: r.get(6)?,
        output_path: r.get(7)?,
        error_log: r.get(8)?,
        created_at: r.get(9)?,
        updated_at: r.get(10)?,
    })
}

#[cfg(test)]
mod tests {
    #[test]
    fn preview_card_needed_when_missing_or_older_than_glb() {
        let dir = std::env::temp_dir().join(format!("akun_preview_{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let glb = dir.join("demo.glb");
        std::fs::write(&glb, b"glb").unwrap();
        let png = preview_card_path(&glb.to_string_lossy());
        assert_eq!(png, dir.join("demo_preview_1080p.png"));
        assert!(preview_card_needed(&glb, &png), "thiếu ảnh → cần render");
        std::fs::write(&png, b"png").unwrap();
        let t0 = std::time::SystemTime::now();
        let old = t0 - std::time::Duration::from_secs(3600);
        std::fs::File::options().write(true).open(&glb).unwrap().set_modified(old).unwrap();
        std::fs::File::options().write(true).open(&png).unwrap().set_modified(t0).unwrap();
        assert!(!preview_card_needed(&glb, &png), "ảnh mới hơn .glb → không render lại");
        std::fs::File::options().write(true).open(&glb).unwrap()
            .set_modified(t0 + std::time::Duration::from_secs(60)).unwrap();
        assert!(preview_card_needed(&glb, &png), ".glb mới hơn ảnh (vd. vừa nén KTX2) → render lại");
        assert!(!preview_card_needed(&dir.join("none.glb"), &png), "không có .glb → không làm gì");
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn blender_source_glb_prefers_master_copy() {
        let dir = std::env::temp_dir().join(format!("akun_master_{}", std::process::id()));
        let clock = dir.join("clockwork");
        std::fs::create_dir_all(clock.join("_master")).unwrap();
        let runtime = clock.join("demo.glb");
        std::fs::write(&runtime, b"ktx2").unwrap();
        let rt = runtime.to_string_lossy().to_string();
        assert_eq!(blender_source_glb(&rt), rt, "chưa có _master → giữ nguyên");
        std::fs::write(clock.join("_master").join("demo.glb"), b"jpeg").unwrap();
        assert_eq!(
            blender_source_glb(&rt),
            clock.join("_master").join("demo.glb").to_string_lossy().to_string()
        );
        assert_eq!(blender_source_glb(""), "");
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn follow_up_chain_assemble_then_preview_ktx2_only_when_finalized() {
        // Anh chốt 2026-11-13: KTX2 (~40 phút CPU) KHÔNG tự chạy sau mỗi lần dựng — chỉ chạy khi chốt bản cuối
        let glb = r"E:\Akunarch\projects\demo\clockwork\demo.glb";
        for mode in ["sculpt_concept", "assemble_glb"] {
            let next = follow_up_jobs(mode, glb, "demo");
            assert_eq!(next.len(), 1);
            assert_eq!(next[0].0, "blender");
            assert_eq!(next[0].1["mode"], "render_preview_card");
            assert_eq!(next[0].1["glb_path"], glb);
        }
        let next = follow_up_jobs("optimize_glb_runtime", glb, "demo");
        assert_eq!(next[0].1["mode"], "render_preview_card");
        // Không chuỗi tiếp sau ảnh xem trước, không chạy khi thiếu slug hoặc đầu ra không phải .glb
        assert!(follow_up_jobs("render_preview_card", glb, "demo").is_empty());
        assert!(follow_up_jobs("assemble_glb", glb, "").is_empty());
        assert!(follow_up_jobs("assemble_glb", r"E:\x\intro.mp4", "demo").is_empty());
        assert!(follow_up_jobs("render_intro_mp4", glb, "demo").is_empty());
    }

    #[test]
    fn follow_up_chain_mechanism_none_and_no_preview_after_its_optimize() {
        let mech = r"E:\Akunarch\projects\demo\clockwork\demo_mechanism.glb";
        assert!(follow_up_jobs("assemble_mechanism_glb", mech, "demo").is_empty(), "KTX2 chỉ khi chốt bản cuối");
        assert!(
            follow_up_jobs("optimize_glb_runtime", mech, "demo").is_empty(),
            "bản cơ khí không được thay ảnh xem trước của bản thật"
        );
    }

    #[cfg(windows)]
    #[tokio::test]
    async fn timeout_kills_whole_process_tree_not_only_direct_child() {
        // Lỗi cũ: kill_on_drop chỉ giết powershell → ktx.exe (cháu) chạy mồ côi, đốt CPU sau khi job đã "quá hạn"
        let marker = format!("127.0.0.{}", 50 + std::process::id() % 150);
        let script = format!(
            "Start-Process -NoNewWindow -FilePath ping.exe -ArgumentList '-n 40 {marker}'; Start-Sleep -Seconds 40"
        );
        let args = vec!["-NoProfile".to_string(), "-Command".to_string(), script];
        let err = run_hidden_command(
            POWERSHELL_EXE,
            &args,
            3,
            "test cây tiến trình",
            &WorkerCancelToken::default(),
        )
        .await
        .unwrap_err();
        assert!(err.contains("Quá thời gian"), "{err}");
        tokio::time::sleep(std::time::Duration::from_millis(1500)).await;
        let probe = std::process::Command::new(POWERSHELL_EXE)
            .args([
                "-NoProfile",
                "-Command",
                &format!("@(Get-CimInstance Win32_Process | Where-Object {{ $_.CommandLine -match '{marker}' -and $_.Name -eq 'PING.EXE' }}).Count"),
            ])
            .output()
            .unwrap();
        let left = String::from_utf8_lossy(&probe.stdout).trim().to_string();
        assert_eq!(left, "0", "tiến trình cháu còn sống: {left}");
    }

    #[test]
    fn powershell_is_called_by_absolute_existing_path() {
        // Lỗi cũ: run_hidden_command("powershell") kiểm Path::new("powershell").is_file() → luôn sai → KTX2 tự động luôn hỏng
        assert!(std::path::Path::new(POWERSHELL_EXE).is_absolute());
        assert!(std::path::Path::new(POWERSHELL_EXE).is_file());
    }

    #[test]
    fn comfy_workflow_args_maps_payload_to_runner_flags() {
        let p = json!({
            "workflow": r"E:\Akunarch\bin\comfy_workflows\trellis2_image_to_glb.api.json",
            "image": r"E:\a b\ảnh.png",
            "image_node": "122",
            "set": ["316.value=true", "288.value=2048"],
            "prefix": "tracery",
            "timeout_sec": 900
        });
        let args = comfy_workflow_args(&p, std::path::Path::new(r"E:\p\demo\comfy")).unwrap();
        assert!(args[0].ends_with(r"bin\scripts\comfy_run_workflow.py"), "{}", args[0]);
        let pos = |flag: &str| args.iter().position(|a| a == flag).unwrap();
        assert_eq!(args[pos("--out-dir") + 1], r"E:\p\demo\comfy");
        assert_eq!(args[pos("--image") + 1], r"E:\a b\ảnh.png");
        assert_eq!(args[pos("--prefix") + 1], "tracery");
        assert_eq!(args[pos("--timeout") + 1], "900");
        assert_eq!(args.iter().filter(|a| *a == "--set").count(), 2);
        // thiếu workflow → lỗi rõ
        assert!(comfy_workflow_args(&json!({}), std::path::Path::new("x")).unwrap_err().contains("workflow"));
    }

    #[test]
    fn intro_render_plan_picks_script_and_output_by_variant() {
        let folder = std::path::Path::new(r"E:\p\demo");
        let (script, out) = intro_render_plan(Some("mechanism"), folder, "demo");
        assert!(script.ends_with(r"clockwork\render_mechanism_intro.py"), "{script}");
        assert_eq!(out, folder.join("cinema").join("demo_mechanism_intro.mp4"));
        let (script, out) = intro_render_plan(None, folder, "demo");
        assert!(script.ends_with("render_clockwork_intro.py"), "{script}");
        assert_eq!(out, folder.join("cinema").join("demo_intro.mp4"));
    }

    #[test]
    fn merge_app_vram_splits_app_and_other_system() {
        let smi = parse_nvidia_smi_csv("NVIDIA GeForce RTX 4080, 16376, 2300, 14076, 7, 41").unwrap();
        assert_eq!(smi.other_system_mb, 2300);
        let s = crate::vram_win32::AppVramSample {
            available: true,
            app_mb: 450,
            webview_mb: 440,
            worker_mb: 0,
            host_mb: 10,
        };
        let t = merge_app_vram(smi.clone(), &s);
        assert!(t.app_vram_available);
        assert_eq!((t.app_used_mb, t.webview_used_mb, t.worker_used_mb, t.other_system_mb), (450, 440, 0, 1850));
        // PDH lỗi → app = 0, phần "khác" = toàn máy
        let off = merge_app_vram(smi.clone(), &crate::vram_win32::AppVramSample::default());
        assert!(!off.app_vram_available);
        assert_eq!((off.app_used_mb, off.other_system_mb), (0, 2300));
        // Không bao giờ âm (PDH và nvidia-smi lệch thời điểm)
        let big = crate::vram_win32::AppVramSample { app_mb: 9999, ..s };
        assert_eq!(merge_app_vram(smi, &big).other_system_mb, 0);
    }

    #[test]
    fn vram_peak_tracks_max_of_machine_and_worker_ignoring_offline_samples() {
        let p = VramPeak::new(2000, 0);
        let mut t = parse_nvidia_smi_csv("RTX 4080, 16376, 9000, 7376, 99, 70").unwrap();
        t.app_vram_available = true;
        t.worker_used_mb = 6500;
        p.observe(&t);
        let mut later = parse_nvidia_smi_csv("RTX 4080, 16376, 2100, 14276, 3, 50").unwrap();
        later.app_vram_available = true;
        later.worker_used_mb = 0;
        p.observe(&later);
        p.observe(&offline_vram_telemetry());
        assert_eq!((p.machine_mb(), p.worker_mb()), (9000, 6500));
    }

    use super::*;

    #[tokio::test]
    async fn single_mutex_gpu_queue_serializes_concurrent_heavy_jobs() {
        let tmp_db = std::env::temp_dir().join(format!(
            "akunarch_gpu_test_{}.db",
            Utc::now().timestamp_nanos_opt().unwrap_or(2)
        ));
        let _ = open_akunarch_db_at(&tmp_db).unwrap();

        let queue = GpuJobQueue {
            db_path: tmp_db.clone(),
            gpu_mutex: Arc::new(Mutex::new(None)),
            wakeup: Arc::new(Notify::new()),
            active_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_mutex: Arc::new(Mutex::new(None)),
            remote_wakeup: Arc::new(Notify::new()),
            active_remote_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            remote_batch_had_failure: Arc::new(AtomicBool::new(false)),
            unsettled_remote_dirs: Default::default(),
            job_start_notifier: Arc::new(std::sync::OnceLock::new()),
            job_finish_notifier: Arc::new(std::sync::OnceLock::new()),
            personal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            personal_lock_path: None,
            filmforge_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            running_cancel: Default::default(),
            free_vram_reader: fake_free_vram_reader(Ok("16000")),
            internal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            vram_hold_started: Default::default(),
            cloud: Default::default(),
        };

        // Enqueue 3 jobs back-to-back
        for wk in ["hunyuan3d", "blender", "tts"] {
            queue
                .enqueue(EnqueueGpuJobInput {
                    project_id: None,
                    worker_kind: wk.to_string(),
                    payload: json!({ "mode": "probe", "simulate_ms": 40 }),
                })
                .expect("enqueue job");
        }

        // Fire 3 concurrent tasks trying to process simultaneously; mutex must serialize them 1-by-1
        let q1 = queue.clone();
        let q2 = queue.clone();
        let q3 = queue.clone();
        let (r1, r2, r3) = tokio::join!(
            q1.try_process_next_queued_job(),
            q2.try_process_next_queued_job(),
            q3.try_process_next_queued_job()
        );
        assert!(r1 && r2 && r3);
        assert_eq!(queue.active_concurrent_count(), 0);

        let jobs = queue.list_jobs(10).unwrap();
        assert_eq!(jobs.len(), 3);
        assert!(jobs.iter().all(|j| j.status == "completed"));

        let _ = std::fs::remove_file(&tmp_db);
    }

    /// Đợt ComfyUI riêng: anh đang bật ComfyUI riêng thì job đứng 'queued' kèm ghi chú; anh tắt thì job chạy.
    #[tokio::test]
    async fn queue_holds_jobs_while_personal_comfyui_is_on() {
        let tmp_db = std::env::temp_dir().join(format!(
            "akunarch_gpu_hold_test_{}.db",
            Utc::now().timestamp_nanos_opt().unwrap_or(3)
        ));
        let _ = open_akunarch_db_at(&tmp_db).unwrap();

        // Máy chủ giả "ComfyUI riêng": trả 200 cho đúng 1 yêu cầu rồi tắt (đóng cổng).
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let port = listener.local_addr().unwrap().port();
        let fake = std::thread::spawn(move || {
            use std::io::{Read, Write};
            let (mut s, _) = listener.accept().unwrap();
            let mut buf = [0u8; 2048];
            let _ = s.read(&mut buf);
            let _ = s.write_all(b"HTTP/1.1 200 OK
Content-Length: 2
Connection: close

{}");
        });

        let queue = GpuJobQueue {
            db_path: tmp_db.clone(),
            gpu_mutex: Arc::new(Mutex::new(None)),
            wakeup: Arc::new(Notify::new()),
            active_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_mutex: Arc::new(Mutex::new(None)),
            remote_wakeup: Arc::new(Notify::new()),
            active_remote_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            remote_batch_had_failure: Arc::new(AtomicBool::new(false)),
            unsettled_remote_dirs: Default::default(),
            job_start_notifier: Arc::new(std::sync::OnceLock::new()),
            job_finish_notifier: Arc::new(std::sync::OnceLock::new()),
            personal_comfyui_url: Arc::new(format!("http://127.0.0.1:{port}")),
            personal_lock_path: None,
            filmforge_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            running_cancel: Default::default(),
            free_vram_reader: fake_free_vram_reader(Ok("16000")),
            internal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            vram_hold_started: Default::default(),
            cloud: Default::default(),
        };
        let job = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "blender".to_string(),
                payload: json!({ "mode": "probe" }),
            })
            .expect("enqueue job");

        assert!(!queue.try_process_next_queued_job().await, "ComfyUI riêng đang bật: không được chạy job");
        let held = queue.list_jobs(10).unwrap().into_iter().find(|j| j.id == job.id).unwrap();
        assert_eq!(held.status, "queued");
        assert!(held.error_log.contains("ComfyUI riêng"), "thiếu ghi chú chờ: {:?}", held.error_log);

        fake.join().unwrap(); // máy chủ giả đã tắt
        assert!(queue.try_process_next_queued_job().await);
        let done = queue.list_jobs(10).unwrap().into_iter().find(|j| j.id == job.id).unwrap();
        assert_eq!(done.status, "completed");
        assert_eq!(done.error_log, "");

        let _ = std::fs::remove_file(&tmp_db);
    }

    fn make_minimal_glb(doc: &Value) -> Vec<u8> {
        let mut json_bytes = serde_json::to_vec(doc).unwrap();
        while json_bytes.len() % 4 != 0 {
            json_bytes.push(b' ');
        }
        let total_len = (20 + json_bytes.len()) as u32;
        let mut out = Vec::with_capacity(total_len as usize);
        out.extend_from_slice(&0x4654_6C67u32.to_le_bytes()); // glTF
        out.extend_from_slice(&2u32.to_le_bytes());
        out.extend_from_slice(&total_len.to_le_bytes());
        out.extend_from_slice(&(json_bytes.len() as u32).to_le_bytes());
        out.extend_from_slice(&0x4E4F_534Au32.to_le_bytes()); // JSON
        out.extend_from_slice(&json_bytes);
        out
    }

    #[test]
    fn bug01_blender_source_glb_respects_non_ktx2_glb_and_archives_stale_master() {
        let dir = std::env::temp_dir().join(format!(
            "akunarch_bug01_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(101)
        ));
        let cw = dir.join("clockwork");
        let master_dir = cw.join("_master");
        std::fs::create_dir_all(&master_dir).unwrap();

        let runtime_glb = cw.join("demo.glb");
        let stale_master = master_dir.join("demo.glb");
        std::fs::write(&stale_master, make_minimal_glb(&json!({ "asset": { "version": "2.0" }, "extras": { "old": true } }))).unwrap();
        std::fs::write(&runtime_glb, make_minimal_glb(&json!({ "asset": { "version": "2.0" } }))).unwrap();

        assert_eq!(glb_uses_ktx2_basisu(&runtime_glb), Some(false));
        assert_eq!(
            blender_source_glb(&runtime_glb.to_string_lossy()),
            runtime_glb.to_string_lossy().to_string(),
            "fresh non-KTX2 runtime .glb must NOT divert to stale _master"
        );

        let archived = archive_stale_master_glb(&runtime_glb).expect("archive stale _master");
        assert!(!stale_master.exists(), "stale _master must be moved aside");
        assert!(archived.is_file(), "archived history copy must exist");

        let ktx_glb = cw.join("ktx_demo.glb");
        let ktx_master = master_dir.join("ktx_demo.glb");
        std::fs::write(&ktx_master, make_minimal_glb(&json!({ "asset": { "version": "2.0" } }))).unwrap();
        std::fs::write(
            &ktx_glb,
            make_minimal_glb(&json!({
                "asset": { "version": "2.0" },
                "extensionsUsed": ["KHR_texture_basisu"]
            })),
        )
        .unwrap();
        assert_eq!(glb_uses_ktx2_basisu(&ktx_glb), Some(true));
        assert_eq!(
            blender_source_glb(&ktx_glb.to_string_lossy()),
            ktx_master.to_string_lossy().to_string(),
            "KTX2 runtime .glb must still use _master for Blender renders"
        );

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[tokio::test]
    async fn bug04_bug06_bug15_bug23_slug_lookup_get_job_lock_hold_and_cancelled_skip() {
        let tmp_dir = std::env::temp_dir().join(format!(
            "akunarch_bug04_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(104)
        ));
        std::fs::create_dir_all(&tmp_dir).unwrap();
        let tmp_db = tmp_dir.join("akunarch.db");
        let proj_root = tmp_dir.join("projects");
        let lock_file = tmp_dir.join("personal_comfyui_8189.lock");

        let proj_id = {
            let conn = open_akunarch_db_at(&tmp_db).unwrap();
            crate::projects::create_project_in_root(
                &conn,
                &proj_root,
                crate::projects::CreateProjectInput {
                    slug: "eryndor-clocktower-concept".into(),
                    title: "Tháp Eryndor".into(),
                    title_en: "Eryndor Clocktower".into(),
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
                    description_vi: "".into(),
                    description_en: "".into(),
                    local_image_path: None,
                    concept_paths: vec![],
                    bgm_audio_path: None,
                    glb_path: None,
                },
            )
            .unwrap()
            .id
        };

        let queue = GpuJobQueue {
            db_path: tmp_db.clone(),
            gpu_mutex: Arc::new(Mutex::new(None)),
            wakeup: Arc::new(Notify::new()),
            active_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_mutex: Arc::new(Mutex::new(None)),
            remote_wakeup: Arc::new(Notify::new()),
            active_remote_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            remote_batch_had_failure: Arc::new(AtomicBool::new(false)),
            unsettled_remote_dirs: Default::default(),
            job_start_notifier: Arc::new(std::sync::OnceLock::new()),
            job_finish_notifier: Arc::new(std::sync::OnceLock::new()),
            personal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            personal_lock_path: Some(lock_file.clone()),
            filmforge_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            running_cancel: Default::default(),
            free_vram_reader: fake_free_vram_reader(Ok("16000")),
            internal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            vram_hold_started: Default::default(),
            cloud: Default::default(),
        };

        let j1 = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "blender".into(),
                payload: json!({ "mode": "probe", "project_slug": "eryndor-clocktower-concept" }),
            })
            .unwrap();
        assert_eq!(j1.project_id, Some(proj_id), "BUG-15: project_slug must resolve project_id");
        assert_eq!(queue.get_job(j1.id).unwrap().id, j1.id, "BUG-23: get_job fetches exact id");

        let j2 = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "blender".into(),
                payload: json!({ "mode": "probe" }),
            })
            .unwrap();
        let cancelled = queue.cancel_job(j2.id).unwrap();
        assert_eq!(cancelled.status, "cancelled");

        // BUG-06: personal lock file with live PID + matching exe holds the queue before launching
        let me_exe = crate::child_procs::process_identity(std::process::id())
            .map(|i| i.exe)
            .unwrap_or_default();
        std::fs::write(
            &lock_file,
            json!({ "pid": std::process::id(), "exe": me_exe }).to_string(),
        )
        .unwrap();
        assert!(!queue.try_process_next_queued_job().await);
        std::fs::remove_file(&lock_file).unwrap();

        assert!(queue.try_process_next_queued_job().await);
        assert!(!queue.try_process_next_queued_job().await);
        assert_eq!(queue.get_job(j1.id).unwrap().status, "completed");
        assert_eq!(queue.get_job(j2.id).unwrap().status, "cancelled");

        let _ = std::fs::remove_dir_all(&tmp_dir);
    }

    #[cfg(windows)]
    #[tokio::test]
    async fn bug05_cancel_running_command_kills_grandchild_process_tree() {
        let tmp_dir = std::env::temp_dir().join(format!(
            "akunarch_bug05_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(105)
        ));
        std::fs::create_dir_all(&tmp_dir).unwrap();
        let pid_file = tmp_dir.join("grandchild.pid");

        let notify = Arc::new(Notify::new());
        let flag = Arc::new(AtomicBool::new(false));
        let token = WorkerCancelToken {
            notify: notify.clone(),
            cancelled: flag.clone(),
            personal_comfyui_url: "http://127.0.0.1:9".to_string(),
            personal_lock_path: None,
            filmforge_comfyui_url: "http://127.0.0.1:9".to_string(),
            warnings: Default::default(),
        };

        let ps_script = format!(
            "$p = Start-Process -FilePath 'C:\\Windows\\System32\\PING.EXE' -ArgumentList '-n','60','127.0.0.68' -WindowStyle Hidden -PassThru; Set-Content -LiteralPath '{}' -Value $p.Id; Start-Sleep -Seconds 30",
            pid_file.to_string_lossy().replace('\'', "''")
        );
        let args = vec![
            "-NoProfile".to_string(),
            "-Command".to_string(),
            ps_script,
        ];

        let runner = tokio::spawn(async move {
            run_hidden_command(POWERSHELL_EXE, &args, 60, "test_cancel_tree", &token).await
        });

        let mut grandchild_pid: Option<u32> = None;
        for _ in 0..40 {
            if let Ok(raw) = std::fs::read_to_string(&pid_file) {
                if let Ok(pid) = raw.trim().parse::<u32>() {
                    grandchild_pid = Some(pid);
                    break;
                }
            }
            tokio::time::sleep(std::time::Duration::from_millis(100)).await;
        }
        let gpid = grandchild_pid.expect("powershell must spawn grandchild ping.exe");
        assert!(
            crate::child_procs::process_identity(gpid).is_some(),
            "grandchild ping.exe must be alive before cancel"
        );

        flag.store(true, Ordering::SeqCst);
        notify.notify_waiters();

        let res = runner.await.unwrap();
        assert_eq!(res.unwrap_err(), CANCELLED_SENTINEL);
        tokio::time::sleep(std::time::Duration::from_millis(300)).await;
        assert!(
            crate::child_procs::process_identity(gpid).is_none(),
            "BUG-05: cancelling running worker must kill entire descendant process tree"
        );

        let _ = std::fs::remove_dir_all(&tmp_dir);
    }

    #[test]
    fn rem21_parses_comfy_output_and_routes_to_cinema_mux_args() {
        let out = "SAVED=E:\\x\\a.png\nOUTPUT=E:\\x\\comfy_clip.mp4\n";
        let parsed = parse_comfy_output_path(out).unwrap();
        assert_eq!(parsed, PathBuf::from(r"E:\x\comfy_clip.mp4"));

        let wav = Path::new(r"E:\x\master.wav");
        let mp4 = Path::new(r"E:\x\final.mp4");
        let vfx = Path::new(r"E:\x\vfx.png");

        let args_img = build_cinema_mux_args(
            Path::new(r"E:\x\frame.png"),
            true,
            Some(vfx),
            wav,
            mp4,
            1280,
            720,
            24,
        );
        assert!(args_img.windows(2).any(|w| w == ["-loop", "1"]));
        assert!(args_img.windows(2).any(|w| w == ["-i", r"E:\x\frame.png"]));
        assert!(args_img.windows(2).any(|w| w == ["-c:v", "libx264"]));

        let args_vid = build_cinema_mux_args(
            Path::new(r"E:\x\comfy_clip.mp4"),
            true,
            None,
            wav,
            mp4,
            1280,
            720,
            24,
        );
        assert!(args_vid.windows(2).any(|w| w == ["-i", r"E:\x\comfy_clip.mp4"]));
        assert!(args_vid.windows(2).any(|w| w == ["-c:v", "libx264"]));

        let args_raw = build_cinema_mux_args(
            Path::new(r"E:\x\raw.mp4"),
            false,
            None,
            wav,
            mp4,
            1280,
            720,
            24,
        );
        assert!(args_raw.windows(2).any(|w| w == ["-c:v", "copy"]));
    }

    #[test]
    fn rem21_cinema_visual_falls_back_to_raw_render_when_comfy_output_is_missing_or_wrong() {
        let dir = std::env::temp_dir().join(format!("akunarch_rem21_{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let raw = dir.join("p_raw.mp4");
        let clip = dir.join("p_comfy_clip.mp4");
        let png = dir.join("p_comfy_preview.png");
        let glb = dir.join("p_comfy.glb");
        for f in [&raw, &clip, &png, &glb] {
            std::fs::write(f, b"x").unwrap();
        }
        let s = |p: &Path| p.to_string_lossy().to_string();

        // OUTPUT là video thật -> dùng bản ComfyUI
        let out = format!("SAVED={}
OUTPUT={}
", s(&clip), s(&clip));
        assert_eq!(select_cinema_visual(&out, &raw, false), (clip.clone(), true));
        // OUTPUT là ảnh xem trước nhưng SAVED có video -> vẫn lấy video
        let out = format!("SAVED={}
SAVED={}
OUTPUT={}
", s(&png), s(&clip), s(&png));
        assert_eq!(select_cinema_visual(&out, &raw, false), (clip.clone(), true));
        // workflow video chỉ để lại ảnh xem trước -> KHÔNG nhận ảnh, dùng lại raw_mp4
        let out = format!("SAVED={}
OUTPUT={}
", s(&png), s(&png));
        assert_eq!(select_cinema_visual(&out, &raw, false), (raw.clone(), false));
        // workflow ảnh (payload khai) -> chấp nhận ảnh đơn
        assert_eq!(select_cinema_visual(&out, &raw, true), (png.clone(), true));
        // không có OUTPUT / file không tồn tại / định dạng không phải hình-video -> dùng lại raw_mp4
        for bad in [
            "chỉ có log, không có OUTPUT".to_string(),
            format!("OUTPUT={}
", s(&dir.join("khong_ton_tai.mp4"))),
            format!("SAVED={}
OUTPUT={}
", s(&glb), s(&glb)),
        ] {
            assert_eq!(select_cinema_visual(&bad, &raw, true), (raw.clone(), false), "{bad}");
        }
        assert!(raw.is_file(), "bản render Blender không được bị xóa");
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn rem21_job_warnings_are_formatted_for_error_log() {
        assert_eq!(format_job_warnings(&[]), "");
        let t = WorkerCancelToken::default();
        t.warn("a".into());
        t.warn("b".into());
        assert_eq!(format_job_warnings(&t.warnings.lock().unwrap()), "Cảnh báo: a | b");
    }

    /// Đọc trọn 1 yêu cầu HTTP (đầu + thân theo Content-Length) rồi mới trả lời: đóng kết nối khi thân còn đang tới
    /// làm Windows báo `WinError 10054` cho bên gửi (bài test chập chờn khi máy bận).
    fn read_full_test_request(s: &mut std::net::TcpStream) -> Vec<u8> {
        use std::io::Read;
        let mut buf = Vec::new();
        let mut chunk = [0u8; 8192];
        loop {
            match s.read(&mut chunk) {
                Ok(0) | Err(_) => return buf,
                Ok(n) => buf.extend_from_slice(&chunk[..n]),
            }
            let text = String::from_utf8_lossy(&buf);
            if let Some(h) = text.find("\r\n\r\n") {
                let clen = text[..h]
                    .lines()
                    .find_map(|l| {
                        let (k, v) = l.split_once(':')?;
                        k.trim().eq_ignore_ascii_case("content-length").then(|| v.trim().parse::<usize>().ok())?
                    })
                    .unwrap_or(0);
                if buf.len() >= h + 4 + clen {
                    return buf;
                }
            }
        }
    }

    fn fake_free_vram_reader(result: Result<&'static str, &'static str>) -> FreeVramReader {
        Arc::new(move || {
            Box::pin(async move { result.map(str::to_string).map_err(str::to_string) })
        })
    }

    #[test]
    fn rem74_parse_free_vram_mb_from_nvidia_smi_csv() {
        assert_eq!(parse_free_vram_mb("13824
"), Some(13824));
        assert_eq!(parse_free_vram_mb("  900 
"), Some(900));
        assert_eq!(parse_free_vram_mb("2048
15000
"), Some(15000), "nhiều GPU lấy card trống nhất");
        assert_eq!(parse_free_vram_mb(""), None);
        assert_eq!(parse_free_vram_mb("[N/A]
"), None);
        assert_eq!(parse_free_vram_mb("No devices were found"), None);
    }

    #[tokio::test]
    async fn rem74_low_vram_hold_reason_holds_only_when_known_and_low_and_fails_open() {
        let need = MIN_FREE_VRAM_MB_FOR_HEAVY_JOB;
        let low = low_vram_hold_reason(need, &fake_free_vram_reader(Ok("1024
"))).await;
        assert!(low.is_some_and(|m| m.contains("1024") && m.contains(&need.to_string())));
        assert!(low_vram_hold_reason(need, &fake_free_vram_reader(Ok("14000
"))).await.is_none());
        // nvidia-smi thiếu/lỗi/rác -> fail-open, không chặn job
        assert!(low_vram_hold_reason(need, &fake_free_vram_reader(Err("không có nvidia-smi"))).await.is_none());
        assert!(low_vram_hold_reason(need, &fake_free_vram_reader(Ok("[N/A]"))).await.is_none());
    }

    #[tokio::test]
    async fn rem74_queue_holds_heavy_job_when_free_vram_is_low_but_runs_light_and_fail_open() {
        let tmp_db = std::env::temp_dir().join(format!(
            "akunarch_rem74_vram_{}.db",
            Utc::now().timestamp_nanos_opt().unwrap_or(74)
        ));
        let _ = open_akunarch_db_at(&tmp_db).unwrap();
        let mk = |reader: FreeVramReader| GpuJobQueue {
            db_path: tmp_db.clone(),
            gpu_mutex: Arc::new(Mutex::new(None)),
            wakeup: Arc::new(Notify::new()),
            active_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_mutex: Arc::new(Mutex::new(None)),
            remote_wakeup: Arc::new(Notify::new()),
            active_remote_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            remote_batch_had_failure: Arc::new(AtomicBool::new(false)),
            unsettled_remote_dirs: Default::default(),
            job_start_notifier: Arc::new(std::sync::OnceLock::new()),
            job_finish_notifier: Arc::new(std::sync::OnceLock::new()),
            personal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            personal_lock_path: None,
            filmforge_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            running_cancel: Default::default(),
            free_vram_reader: reader,
            internal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            vram_hold_started: Default::default(),
            cloud: Default::default(),
        };
        let low = mk(fake_free_vram_reader(Ok("512")));
        let job = low
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "blender".into(),
                payload: json!({ "mode": "probe" }),
            })
            .unwrap();
        assert!(!low.try_process_next_queued_job().await, "VRAM trống 512 MB phải giữ job nặng");
        let held = low.get_job(job.id).unwrap();
        assert_eq!(held.status, "queued");
        assert!(held.error_log.contains("512"), "{}", held.error_log);

        // nvidia-smi hỏng -> fail-open: job chạy tiếp
        let broken = mk(fake_free_vram_reader(Err("nvidia-smi không chạy được")));
        assert!(broken.try_process_next_queued_job().await);
        assert_eq!(broken.get_job(job.id).unwrap().status, "completed");
        let _ = std::fs::remove_file(&tmp_db);
    }

    fn fake_seq_vram_reader(
        seq: Vec<&'static str>,
        calls: Arc<AtomicUsize>,
    ) -> FreeVramReader {
        Arc::new(move || {
            let i = calls.fetch_add(1, Ordering::SeqCst).min(seq.len() - 1);
            let v = seq[i].to_string();
            Box::pin(async move { Ok(v) })
        })
    }

    fn rem74_test_queue(tag: &str, reader: FreeVramReader) -> (GpuJobQueue, PathBuf) {
        let tmp_db = std::env::temp_dir().join(format!(
            "akunarch_rem74_{tag}_{}.db",
            Utc::now().timestamp_nanos_opt().unwrap_or(74)
        ));
        let _ = open_akunarch_db_at(&tmp_db).unwrap();
        let q = GpuJobQueue {
            db_path: tmp_db.clone(),
            gpu_mutex: Arc::new(Mutex::new(None)),
            wakeup: Arc::new(Notify::new()),
            active_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_mutex: Arc::new(Mutex::new(None)),
            remote_wakeup: Arc::new(Notify::new()),
            active_remote_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            remote_batch_had_failure: Arc::new(AtomicBool::new(false)),
            unsettled_remote_dirs: Default::default(),
            job_start_notifier: Arc::new(std::sync::OnceLock::new()),
            job_finish_notifier: Arc::new(std::sync::OnceLock::new()),
            personal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            personal_lock_path: None,
            filmforge_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            running_cancel: Default::default(),
            free_vram_reader: reader,
            internal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            vram_hold_started: Default::default(),
            cloud: Default::default(),
        };
        (q, tmp_db)
    }

    fn rem74_enqueue(q: &GpuJobQueue, kind: &str) -> i64 {
        q.enqueue(EnqueueGpuJobInput {
            project_id: None,
            worker_kind: kind.into(),
            payload: json!({ "mode": "probe" }),
        })
        .unwrap()
        .id
    }

    #[tokio::test]
    async fn rem74_f1_own_release_runs_before_hold_and_hold_is_bounded() {
        // sau khi app tự xả VRAM của mình, đọc lại thấy đủ -> job chạy, không giữ
        let calls = Arc::new(AtomicUsize::new(0));
        let (q, db) = rem74_test_queue("f1a", fake_seq_vram_reader(vec!["512", "16000"], calls.clone()));
        let id = rem74_enqueue(&q, "blender");
        assert!(q.try_process_next_queued_job().await);
        assert_eq!(q.get_job(id).unwrap().status, "completed");
        assert_eq!(calls.load(Ordering::SeqCst), 2, "đọc, tự xả, đọc lại");
        let _ = std::fs::remove_file(&db);

        // VRAM bị giữ mãi: giữ job, nhưng quá hạn thì fail-open chạy tiếp
        let calls = Arc::new(AtomicUsize::new(0));
        let (q, db) = rem74_test_queue("f1b", fake_seq_vram_reader(vec!["512"], calls));
        let id = rem74_enqueue(&q, "blender");
        assert!(!q.try_process_next_queued_job().await);
        assert_eq!(q.get_job(id).unwrap().status, "queued");
        let past = std::time::Instant::now()
            .checked_sub(VRAM_HOLD_MAX + std::time::Duration::from_secs(1))
            .expect("Instant đủ lớn");
        q.vram_hold_started.lock().unwrap().insert(id, past);
        assert!(q.try_process_next_queued_job().await, "quá hạn giữ -> fail-open");
        assert_eq!(q.get_job(id).unwrap().status, "completed");
        assert!(q.vram_hold_started.lock().unwrap().is_empty());
        let _ = std::fs::remove_file(&db);
    }

    #[tokio::test]
    async fn rem74_f5_held_heavy_job_does_not_block_light_job_behind_it() {
        let (q, db) = rem74_test_queue("f5", fake_free_vram_reader(Ok("512")));
        let heavy = rem74_enqueue(&q, "blender");
        let light = rem74_enqueue(&q, "effectcraft");
        assert!(q.try_process_next_queued_job().await, "job nhẹ phía sau phải chạy được");
        assert_eq!(q.get_job(light).unwrap().status, "completed");
        let held = q.get_job(heavy).unwrap();
        assert_eq!(held.status, "queued");
        assert!(held.error_log.contains("512"), "{}", held.error_log);
        let _ = std::fs::remove_file(&db);
    }

    #[tokio::test]
    async fn rem74_port_separation_and_filmforge_queue_guard() {
        use std::io::{Read, Write};
        use std::sync::atomic::AtomicUsize;

        assert_eq!(INTERNAL_COMFYUI_URL, "http://127.0.0.1:8187");
        assert_eq!(FILMFORGE_COMFYUI_URL, "http://127.0.0.1:8188");
        assert_eq!(PERSONAL_COMFYUI_URL, "http://127.0.0.1:8189");

        // Refuses to send /free to :8188 or :8189
        let block_8188 = release_comfyui_vram_guarded(
            "http://127.0.0.1:8188",
            "http://127.0.0.1:9",
            None,
            "http://127.0.0.1:9",
        )
        .await;
        assert!(!block_8188.unloaded_models);
        assert!(block_8188.message.contains("8187"));

        // Mock FilmForge :8188 /queue busy -> holds queued job (but still frees own :8187)
        let ff_listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let ff_port = ff_listener.local_addr().unwrap().port();
        let ff_busy = Arc::new(AtomicBool::new(true));
        let ff_busy_srv = ff_busy.clone();
        let ff_stop = Arc::new(AtomicBool::new(false));
        let ff_stop_srv = ff_stop.clone();
        ff_listener.set_nonblocking(true).unwrap();
        let ff_thread = std::thread::spawn(move || {
            while !ff_stop_srv.load(Ordering::SeqCst) {
                match ff_listener.accept() {
                    Ok((mut s, _)) => {
                        let mut buf = [0u8; 1024];
                        let _ = s.read(&mut buf);
                        let body = if ff_busy_srv.load(Ordering::SeqCst) {
                            r#"{"queue_running":[["ff-1"]],"queue_pending":[]}"#
                        } else {
                            r#"{"queue_running":[],"queue_pending":[]}"#
                        };
                        let resp = format!(
                            "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                            body.len(),
                            body
                        );
                        let _ = s.write_all(resp.as_bytes());
                    }
                    Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                        std::thread::sleep(std::time::Duration::from_millis(15));
                    }
                    Err(_) => break,
                }
            }
        });

        let internal_listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let internal_port = internal_listener.local_addr().unwrap().port();
        let free_hits = Arc::new(AtomicUsize::new(0));
        let free_hits_srv = free_hits.clone();
        let int_stop = Arc::new(AtomicBool::new(false));
        let int_stop_srv = int_stop.clone();
        internal_listener.set_nonblocking(true).unwrap();
        let int_thread = std::thread::spawn(move || {
            while !int_stop_srv.load(Ordering::SeqCst) {
                match internal_listener.accept() {
                    Ok((mut s, _)) => {
                        let mut buf = [0u8; 1024];
                        let n = s.read(&mut buf).unwrap_or(0);
                        let req = String::from_utf8_lossy(&buf[..n]);
                        if req.contains("POST /free") {
                            free_hits_srv.fetch_add(1, Ordering::SeqCst);
                        }
                        let _ = s.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}");
                    }
                    Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                        std::thread::sleep(std::time::Duration::from_millis(15));
                    }
                    Err(_) => break,
                }
            }
        });

        let internal_url = format!("http://127.0.0.1:{internal_port}");
        let ff_url = format!("http://127.0.0.1:{ff_port}");

        // REM-74: /free trên :8187 của chính mình vẫn phải gửi khi FilmForge bận (xả model của mình là nhường VRAM, không phải xâm phạm)
        let freed_while_busy =
            release_comfyui_vram_guarded(&internal_url, "http://127.0.0.1:9", None, &ff_url).await;
        assert!(freed_while_busy.unloaded_models);
        assert_eq!(free_hits.load(Ordering::SeqCst), 1, "must call /free on own :8187 even while FilmForge /queue is busy");

        let tmp_db = std::env::temp_dir().join(format!(
            "akunarch_rem74_test_{}.db",
            Utc::now().timestamp_nanos_opt().unwrap_or(74)
        ));
        let _ = open_akunarch_db_at(&tmp_db).unwrap();
        let queue = GpuJobQueue {
            db_path: tmp_db.clone(),
            gpu_mutex: Arc::new(Mutex::new(None)),
            wakeup: Arc::new(Notify::new()),
            active_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_mutex: Arc::new(Mutex::new(None)),
            remote_wakeup: Arc::new(Notify::new()),
            active_remote_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            remote_batch_had_failure: Arc::new(AtomicBool::new(false)),
            unsettled_remote_dirs: Default::default(),
            job_start_notifier: Arc::new(std::sync::OnceLock::new()),
            job_finish_notifier: Arc::new(std::sync::OnceLock::new()),
            personal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            personal_lock_path: None,
            filmforge_comfyui_url: Arc::new(ff_url.clone()),
            hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            running_cancel: Default::default(),
            free_vram_reader: fake_free_vram_reader(Ok("16000")),
            internal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            vram_hold_started: Default::default(),
            cloud: Default::default(),
        };
        let job = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "blender".into(),
                payload: json!({ "mode": "probe" }),
            })
            .unwrap();
        assert!(!queue.try_process_next_queued_job().await, "FilmForge /queue busy must hold job");
        assert_eq!(queue.get_job(job.id).unwrap().status, "queued");

        ff_busy.store(false, Ordering::SeqCst);
        let allowed = release_comfyui_vram_guarded(&internal_url, "http://127.0.0.1:9", None, &ff_url).await;
        assert!(allowed.unloaded_models);
        assert_eq!(free_hits.load(Ordering::SeqCst), 2);
        assert!(queue.try_process_next_queued_job().await, "Empty FilmForge /queue allows job");
        assert_eq!(queue.get_job(job.id).unwrap().status, "completed");

        ff_stop.store(true, Ordering::SeqCst);
        int_stop.store(true, Ordering::SeqCst);
        ff_thread.join().unwrap();
        int_thread.join().unwrap();
        let _ = std::fs::remove_file(&tmp_db);
    }

    #[test]
    fn vertical_audit_multi_gpu_vram_and_cinema_srt_mux_and_list_priority() {
        // 1. Dual-GPU laptop/desktop CSV (iGPU line 1 + RTX 4080 line 2) must pick discrete GPU
        let dual_csv = "Intel(R) UHD Graphics, 512, 120, 392, 5, 42\nNVIDIA GeForce RTX 4080, 16376, 1920, 14456, 18, 54\n";
        let tel = parse_nvidia_smi_csv(dual_csv).expect("parse dual GPU CSV");
        assert!(tel.gpu_name.contains("RTX 4080"));
        assert_eq!((tel.total_mb, tel.used_mb, tel.free_mb), (16376, 1920, 14456));

        // 2. Cinema mux command includes -t duration_sec and mov_text .srt subtitle stream when .srt exists
        let tmp_srt = std::env::temp_dir().join(format!("akun_mux_test_{}.srt", std::process::id()));
        std::fs::write(&tmp_srt, "1\n00:00:00,200 --> 00:00:03,000\nThử phụ đề\n\n").unwrap();
        let mux = build_cinema_mux_args_ext(
            Path::new("raw.mp4"),
            false,
            Some(Path::new("vfx.png")),
            Path::new("master.wav"),
            Path::new("final.mp4"),
            1280,
            720,
            24,
            Some(6.5),
            Some(&tmp_srt),
        );
        let _ = std::fs::remove_file(&tmp_srt);
        assert!(mux.windows(2).any(|w| w == ["-t", "6.50"]), "missing -t cap: {mux:?}");
        assert!(mux.windows(2).any(|w| w == ["-c:s", "mov_text"]), "missing mov_text codec: {mux:?}");
        assert!(mux.windows(2).any(|w| w == ["-map", "3:s:0"] || w == ["-map", "3:0"]), "missing subtitle stream map: {mux:?}");

        // 3. list_gpu_jobs keeps active 'running' / 'queued' jobs visible even after >limit completed jobs
        let conn = rusqlite::Connection::open_in_memory().unwrap();
        crate::db::init_schema(&conn).unwrap();
        conn.execute(
            "INSERT INTO gpu_jobs (worker_kind, payload_json, status, created_at, updated_at)
             VALUES ('blender', '{\"mode\":\"assemble_glb\"}', 'running', '2026-01-01', '2026-01-01')",
            [],
        )
        .unwrap();
        for _ in 0..15 {
            conn.execute(
                "INSERT INTO gpu_jobs (worker_kind, payload_json, status, created_at, updated_at)
                 VALUES ('blender', '{\"mode\":\"probe\"}', 'completed', '2026-01-02', '2026-01-02')",
                [],
            )
            .unwrap();
        }
        let top5 = list_gpu_jobs(&conn, 5).unwrap();
        assert_eq!(top5.len(), 5);
        assert_eq!(top5[0].status, "running", "running job #1 must stay pinned at top of list_gpu_jobs");
    }

    #[test]
    fn colab_cloud_config_splits_fragment_blocks_cleartext_http_and_wipes_token_on_host_change() {
        let conn = rusqlite::Connection::open_in_memory().unwrap();
        crate::db::init_schema(&conn).unwrap();

        let def = get_comfy_cloud_config(&conn);
        assert_eq!(def.target, "local");
        assert!(def.auto_shutdown);
        assert!(!def.has_token);

        let tok_a = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
        let saved = save_comfy_cloud_config(
            &conn,
            SaveComfyCloudConfigInput {
                connection_input: Some(format!(
                    "https://alpha-node.trycloudflare.com:443/#{tok_a}"
                )),
                ..Default::default()
            },
        )
        .expect("save 1-click connection");

        assert_eq!(saved.target, "remote");
        assert_eq!(
            saved.remote_url, "https://alpha-node.trycloudflare.com",
            "must NOT append :443"
        );
        assert!(saved.has_token);
        assert_eq!(saved.token_preview, "0123••••cdef");
        assert!(!format!("{saved:?}").contains(tok_a));

        // Đổi auto_shutdown trên cùng host -> giữ nguyên token đã lưu
        let toggled = save_comfy_cloud_config(
            &conn,
            SaveComfyCloudConfigInput {
                auto_shutdown: Some(false),
                ..Default::default()
            },
        )
        .unwrap();
        assert!(!toggled.auto_shutdown);
        assert!(toggled.has_token);

        // Chặn http:// ngoài loopback
        let bad_http = save_comfy_cloud_config(
            &conn,
            SaveComfyCloudConfigInput {
                connection_input: Some(format!("http://alpha-node.trycloudflare.com#{tok_a}")),
                ..Default::default()
            },
        );
        assert!(bad_http.is_err(), "non-loopback http:// must be rejected");

        // Ruling #1: Đổi sang host khác mà không kèm #token mới -> tự xóa sạch token cũ!
        let host_changed = save_comfy_cloud_config(
            &conn,
            SaveComfyCloudConfigInput {
                remote_url: Some("https://beta-node.trycloudflare.com".to_string()),
                token: Some(REDACTED_COMFY_TOKEN_PLACEHOLDER.to_string()),
                ..Default::default()
            },
        )
        .unwrap();
        assert_eq!(host_changed.remote_url, "https://beta-node.trycloudflare.com");
        assert!(!host_changed.has_token, "old token MUST be cleared when host changes without #token");
        assert_eq!(
            get_setting(&conn, SETTING_COMFY_REMOTE_TOKEN).unwrap_or_default(),
            ""
        );
        assert!(
            resolve_remote_comfy_endpoint(&conn).is_err(),
            "trycloudflare without token must fail endpoint resolution"
        );

        // Cho phép http:// với loopback SSH Port Forwarding
        let ssh_saved = save_comfy_cloud_config(
            &conn,
            SaveComfyCloudConfigInput {
                connection_input: Some(format!("http://localhost:18188/#{tok_a}")),
                ..Default::default()
            },
        )
        .unwrap();
        assert_eq!(ssh_saved.remote_url, "http://localhost:18188");
        let resolved_ssh = resolve_remote_comfy_endpoint(&conn).unwrap();
        assert_eq!(resolved_ssh.parsed.base_url, "http://127.0.0.1:18188");
        assert_eq!(resolved_ssh.bearer_token.as_deref(), Some(tok_a));
    }

    #[test]
    fn colab_payload_sanitizer_never_freezes_url_or_token_in_db() {
        let tmp_db = std::env::temp_dir().join(format!(
            "akunarch_colab_sanitize_{}.db",
            Utc::now().timestamp_nanos_opt().unwrap_or(301)
        ));
        let conn = open_akunarch_db_at(&tmp_db).unwrap();
        let secret = "deadbeef00112233445566778899aabbccddeeff00112233445566778899aabb";
        save_comfy_cloud_config(
            &conn,
            SaveComfyCloudConfigInput {
                connection_input: Some(format!("https://vault.trycloudflare.com#{secret}")),
                auto_shutdown: Some(true),
                ..Default::default()
            },
        )
        .unwrap();
        drop(conn);

        let queue = GpuJobQueue {
            db_path: tmp_db.clone(),
            gpu_mutex: Arc::new(Mutex::new(None)),
            wakeup: Arc::new(Notify::new()),
            active_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_mutex: Arc::new(Mutex::new(None)),
            remote_wakeup: Arc::new(Notify::new()),
            active_remote_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            remote_batch_had_failure: Arc::new(AtomicBool::new(false)),
            unsettled_remote_dirs: Default::default(),
            job_start_notifier: Arc::new(std::sync::OnceLock::new()),
            job_finish_notifier: Arc::new(std::sync::OnceLock::new()),
            personal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            personal_lock_path: None,
            filmforge_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            running_cancel: Default::default(),
            free_vram_reader: fake_free_vram_reader(Ok("16000")),
            internal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            vram_hold_started: Default::default(),
            cloud: Default::default(),
        };

        // Từ chối target sai dạng URL#token mà không làm lộ secret trong câu báo lỗi
        let bad_target = queue.enqueue(EnqueueGpuJobInput {
            project_id: None,
            worker_kind: "comfyui".into(),
            payload: json!({
                "mode": "comfy_workflow",
                "target": format!("https://vault.trycloudflare.com#{secret}"),
                "workflow": "wf.api.json"
            }),
        });
        let err_msg = bad_target.unwrap_err();
        assert!(!err_msg.contains(secret), "error must never echo secret: {err_msg}");

        // Enqueue không truyền target (tự lấy target='remote' từ studio_settings) kèm các khóa nhạy cảm thừa -> DB sạch 100%
        let row = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "comfyui".into(),
                payload: json!({
                    "mode": "comfy_workflow",
                    "workflow": "wf.api.json",
                    "remote_url": "https://vault.trycloudflare.com",
                    "comfy_remote_token": secret,
                    "token": secret,
                    "bearer_token": secret,
                    "authorization": format!("Bearer {secret}")
                }),
            })
            .unwrap();

        assert_eq!(row.payload.get("target").and_then(Value::as_str), Some("remote"));
        let conn = open_akunarch_db_at(&tmp_db).unwrap();
        let raw_payload_db: String = conn
            .query_row(
                "SELECT payload_json FROM gpu_jobs WHERE id = ?1",
                params![row.id],
                |r| r.get(0),
            )
            .unwrap();
        assert!(!raw_payload_db.contains("trycloudflare.com"), "URL leaked into DB: {raw_payload_db}");
        assert!(!raw_payload_db.contains(secret), "Token leaked into DB: {raw_payload_db}");

        let _ = std::fs::remove_file(&tmp_db);
    }

    #[tokio::test]
    async fn colab_remote_lane_runs_parallel_unblocked_by_local_holds_preserves_webgl_and_auto_shuts_down() {
        use std::io::{Read, Write};

        let tmp_dir = std::env::temp_dir().join(format!(
            "akunarch_colab_e2e_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(302)
        ));
        std::fs::create_dir_all(&tmp_dir).unwrap();
        let tmp_db = tmp_dir.join("akunarch.db");
        let wf_file = tmp_dir.join("trellis2.api.json");
        let out_dir = tmp_dir.join("out");
        std::fs::write(
            &wf_file,
            r#"{"122":{"class_type":"LoadImage","inputs":{"image":"x.png"}}}"#,
        )
        .unwrap();

        // 1. Máy chủ giả :8189 luôn báo BẬN để chặn Làn Local
        let personal_listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let personal_port = personal_listener.local_addr().unwrap().port();
        let stop_srv = Arc::new(AtomicBool::new(false));
        let stop_p = stop_srv.clone();
        personal_listener.set_nonblocking(true).unwrap();
        let personal_thread = std::thread::spawn(move || {
            while !stop_p.load(Ordering::SeqCst) {
                match personal_listener.accept() {
                    Ok((mut s, _)) => {
                        let mut buf = [0u8; 1024];
                        let _ = s.read(&mut buf);
                        let _ = s.write_all(
                            b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}",
                        );
                    }
                    Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                        std::thread::sleep(std::time::Duration::from_millis(15));
                    }
                    Err(_) => break,
                }
            }
        });

        // 2. Máy chủ giả Colab Auth Reverse Proxy kiểm tra chặt Bearer Token + User-Agent + Shutdown
        let colab_listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let colab_port = colab_listener.local_addr().unwrap().port();
        let expected_token = "f0e1d2c3b4a5968778695a4b3c2d1e0ff0e1d2c3b4a5968778695a4b3c2d1e0f";
        let shutdown_reasons: Arc<std::sync::Mutex<Vec<String>>> = Default::default();
        let shutdown_reasons_srv = shutdown_reasons.clone();
        let prompt_seq = Arc::new(AtomicUsize::new(0));
        let prompt_seq_srv = prompt_seq.clone();
        let stop_c = stop_srv.clone();
        colab_listener.set_nonblocking(true).unwrap();

        let colab_thread = std::thread::spawn(move || {
            while !stop_c.load(Ordering::SeqCst) {
                match colab_listener.accept() {
                    Ok((mut s, _)) => {
                        s.set_nonblocking(false).ok();
                        s.set_read_timeout(Some(std::time::Duration::from_secs(2))).ok();
                        let mut buf = vec![0u8; 16384];
                        let mut total = 0usize;
                        loop {
                            match s.read(&mut buf[total..]) {
                                Ok(0) => break,
                                Ok(n) => {
                                    total += n;
                                    let head_str = String::from_utf8_lossy(&buf[..total]);
                                    if let Some(hdr_end) = head_str.find("\r\n\r\n") {
                                        let body_start = hdr_end + 4;
                                        let clen = head_str[..hdr_end]
                                            .lines()
                                            .find_map(|l| {
                                                let (k, v) = l.split_once(':')?;
                                                k.trim()
                                                    .eq_ignore_ascii_case("content-length")
                                                    .then(|| v.trim().parse::<usize>().ok())
                                                    .flatten()
                                            })
                                            .unwrap_or(0);
                                        if total >= body_start + clen {
                                            break;
                                        }
                                    }
                                    if total == buf.len() {
                                        break;
                                    }
                                }
                                Err(_) => break,
                            }
                        }
                        let req_text = String::from_utf8_lossy(&buf[..total]);
                        let mut lines = req_text.lines();
                        let req_line = lines.next().unwrap_or("");
                        let parts: Vec<&str> = req_line.split_whitespace().collect();
                        let (method, path) = if parts.len() >= 2 {
                            (parts[0], parts[1])
                        } else {
                            ("", "")
                        };
                        let lower_req = req_text.to_ascii_lowercase();
                        let want_auth = format!("authorization: bearer {expected_token}");
                        let want_ua = format!("user-agent: {}", SELORSON_USER_AGENT.to_ascii_lowercase());
                        if !lower_req.contains(&want_auth) || !lower_req.contains(&want_ua) {
                            let _ = s.write_all(
                                b"HTTP/1.1 401 Unauthorized\r\nContent-Length: 25\r\nConnection: close\r\n\r\n{\"error\":\"unauthorized\"}",
                            );
                            continue;
                        }
                        let body_slice = req_text
                            .split_once("\r\n\r\n")
                            .map(|(_, b)| b)
                            .unwrap_or("");

                        let write_json = |stream: &mut std::net::TcpStream, body: &str| {
                            let resp = format!(
                                "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                                body.len(),
                                body
                            );
                            let _ = stream.write_all(resp.as_bytes());
                        };

                        if method == "POST" && path == "/prompt" {
                            let seq = prompt_seq_srv.fetch_add(1, Ordering::SeqCst) + 1;
                            write_json(&mut s, &format!(r#"{{"prompt_id":"pid-{seq}"}}"#));
                        } else if method == "GET" && path.starts_with("/history/") {
                            let pid = path.trim_start_matches("/history/");
                            let hist = json!({
                                pid: {
                                    "status": { "completed": true, "status_str": "success", "messages": [] },
                                    "outputs": {
                                        "322": {
                                            "3d": [{ "filename": "cloud_part.glb", "subfolder": "3d", "type": "output" }]
                                        }
                                    }
                                }
                            });
                            write_json(&mut s, &hist.to_string());
                        } else if method == "GET" && path.starts_with("/view?") {
                            let glb_bytes = b"glTF\x02\x00\x00\x00colab_mesh";
                            let hdr = format!(
                                "HTTP/1.1 200 OK\r\nContent-Type: model/gltf-binary\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                                glb_bytes.len()
                            );
                            let _ = s.write_all(hdr.as_bytes());
                            let _ = s.write_all(glb_bytes);
                        } else if method == "POST" && path == "/free" {
                            // ComfyUI v0.45.0 trả HTTP 200 thân rỗng (b"") cho POST /free
                            let _ = s.write_all(
                                b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\nConnection: close\r\n\r\n",
                            );
                        } else if method == "POST" && path == "/selorson/shutdown" {
                            let v: Value = serde_json::from_str(body_slice).unwrap_or_else(|_| json!({}));
                            let r = v.get("reason").and_then(Value::as_str).unwrap_or("").to_string();
                            shutdown_reasons_srv.lock().unwrap().push(r);
                            write_json(&mut s, r#"{"ok":true,"status":"shutting_down"}"#);
                        } else if method == "GET" && path == "/selorson/health" {
                            write_json(&mut s, r#"{"ok":true,"mode":"trellis2","outbox_files_synced":2}"#);
                        } else {
                            let _ = s.write_all(b"HTTP/1.1 404 Not Found\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}");
                        }
                    }
                    Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                        std::thread::sleep(std::time::Duration::from_millis(15));
                    }
                    Err(_) => break,
                }
            }
        });

        {
            let conn = open_akunarch_db_at(&tmp_db).unwrap();
            save_comfy_cloud_config(
                &conn,
                SaveComfyCloudConfigInput {
                    connection_input: Some(format!("http://127.0.0.1:{colab_port}#{expected_token}")),
                    target: Some("remote".to_string()),
                    auto_shutdown: Some(true),
                    ..Default::default()
                },
            )
            .unwrap();
        }

        let webgl_teardowns = Arc::new(AtomicUsize::new(0));
        let webgl_td_cb = webgl_teardowns.clone();

        let queue = GpuJobQueue {
            db_path: tmp_db.clone(),
            gpu_mutex: Arc::new(Mutex::new(None)),
            wakeup: Arc::new(Notify::new()),
            active_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_mutex: Arc::new(Mutex::new(None)),
            remote_wakeup: Arc::new(Notify::new()),
            active_remote_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            remote_batch_had_failure: Arc::new(AtomicBool::new(false)),
            unsettled_remote_dirs: Default::default(),
            job_start_notifier: Arc::new(std::sync::OnceLock::new()),
            job_finish_notifier: Arc::new(std::sync::OnceLock::new()),
            personal_comfyui_url: Arc::new(format!("http://127.0.0.1:{personal_port}")),
            personal_lock_path: None,
            filmforge_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            running_cancel: Default::default(),
            // Máy nhà chỉ còn 256 MB VRAM trống -> Làn Local bị giữ, Làn Remote vẫn chạy 100%!
            free_vram_reader: fake_free_vram_reader(Ok("256")),
            internal_comfyui_url: Arc::new("http://127.0.0.1:9".to_string()),
            vram_hold_started: Default::default(),
            cloud: Default::default(),
        };
        queue.set_job_start_notifier(Box::new(move |_| {
            webgl_td_cb.fetch_add(1, Ordering::SeqCst);
            true
        }));

        // Probe kết nối mây trước khi chạy
        let probe = queue.probe_cloud_endpoint().await.unwrap();
        assert!(probe.reachable && probe.authenticated);
        assert_eq!(probe.mode, "trellis2");

        // Xếp 1 job Blender nội bộ + 2 job Remote TRELLIS.2 nối tiếp
        let local_job = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "blender".into(),
                payload: json!({ "mode": "probe" }),
            })
            .unwrap();
        let rem1 = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "comfyui".into(),
                payload: json!({
                    "mode": "comfy_workflow",
                    "target": "remote",
                    "workflow": wf_file.to_string_lossy(),
                    "out_dir": out_dir.to_string_lossy(),
                    "prefix": "part1"
                }),
            })
            .unwrap();
        let rem2 = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "comfyui".into(),
                payload: json!({
                    "mode": "comfy_workflow",
                    "target": "remote",
                    "workflow": wf_file.to_string_lossy(),
                    "out_dir": out_dir.to_string_lossy(),
                    "prefix": "part2"
                }),
            })
            .unwrap();
        // Đợt 2: Làn Remote chỉ nhận việc anh đã tick đẩy lên mây.
        queue.approve_remote_jobs(&[rem1.id, rem2.id]);

        // Làn Local bị giữ bởi :8189 đang bật
        assert!(!queue.try_process_next_queued_job().await);
        assert_eq!(queue.get_job(local_job.id).unwrap().status, "queued");

        // Làn Remote chạy rem1 xong ngay, KHÔNG tháo WebGL 3D, CHƯA gửi shutdown vì còn rem2 đang chờ!
        assert!(queue.try_process_next_remote_job().await);
        let r1_done = queue.get_job(rem1.id).unwrap();
        assert_eq!(r1_done.status, "completed", "rem1 err: {}", r1_done.error_log);
        assert_eq!(r1_done.vram_peak_mb, 0);
        assert!(Path::new(&r1_done.output_path).is_file());
        assert_eq!(webgl_teardowns.load(Ordering::SeqCst), 0, "Remote job MUST NOT tear down 3D WebGL stage");
        assert!(
            shutdown_reasons.lock().unwrap().is_empty(),
            "Must NOT shut down Colab while rem2 is still queued"
        );

        // Làn Remote chạy tiếp rem2 xong -> hàng đợi Remote cạn sạch -> TỰ ĐỘNG gửi POST /selorson/shutdown {"reason":"akunarch_done"}!
        assert!(queue.try_process_next_remote_job().await);
        let r2_done = queue.get_job(rem2.id).unwrap();
        assert_eq!(r2_done.status, "completed", "rem2 err: {}", r2_done.error_log);
        assert!(Path::new(&r2_done.output_path).is_file());
        assert_eq!(webgl_teardowns.load(Ordering::SeqCst), 0);
        assert_eq!(
            *shutdown_reasons.lock().unwrap(),
            vec!["akunarch_done".to_string()]
        );

        // Local job vẫn nằm nguyên ở 'queued' chờ :8189, không bị Làn Remote đụng nhầm
        assert_eq!(queue.get_job(local_job.id).unwrap().status, "queued");

        stop_srv.store(true, Ordering::SeqCst);
        personal_thread.join().unwrap();
        colab_thread.join().unwrap();
        let _ = std::fs::remove_dir_all(&tmp_dir);
    }

    #[test]
    fn colab_audit_config_edge_cases_ipv6_non_hex_redaction_and_case_insensitive_sanitize() {
        let conn = rusqlite::Connection::open_in_memory().unwrap();
        crate::db::init_schema(&conn).unwrap();

        // 1. IPv6 loopback SSH Port Forwarding
        let ipv6 = parse_remote_comfy_url("http://[::1]:18188/").expect("parse IPv6 loopback");
        assert!(ipv6.is_local);
        assert_eq!(ipv6.base_url, "http://[::1]:18188");
        assert_eq!(ipv6.port, 18188);

        // 2. connection_input: Some("") không được che khuất remote_url hợp lệ
        let saved_ssh = save_comfy_cloud_config(
            &conn,
            SaveComfyCloudConfigInput {
                connection_input: Some("   ".to_string()),
                remote_url: Some("http://[::1]:18188".to_string()),
                target: Some("remote".to_string()),
                ..Default::default()
            },
        )
        .expect("empty connection_input must fall back to remote_url");
        assert_eq!(saved_ssh.remote_url, "http://[::1]:18188");
        assert_eq!(saved_ssh.target, "remote");

        // 3. Từ chối dấu '#' rỗng phía sau thay vì lặng lẽ bỏ qua
        let empty_frag = save_comfy_cloud_config(
            &conn,
            SaveComfyCloudConfigInput {
                connection_input: Some("https://alpha.trycloudflare.com#".to_string()),
                ..Default::default()
            },
        );
        assert!(empty_frag.is_err(), "trailing empty # must error");

        // 4. Che sạch khóa không phải hex sau '#' và sau 'Bearer '
        let non_hex_tok = "Secr3t_T0k3n_Base64Url-XYZ_9876543210";
        let leaked = format!(
            "Lỗi tại https://node.trycloudflare.com#{non_hex_tok} (Authorization: Bearer {non_hex_tok})"
        );
        let masked = redact_comfy_secrets(&leaked, None);
        assert!(!masked.contains(non_hex_tok), "unredacted token: {masked}");
        assert!(masked.contains("#[REDACTED]"), "{masked}");

        // 5. Lọc không phân biệt hoa thường cho mọi khóa nhạy cảm trong payload_json
        let clean = sanitize_job_payload_for_db(
            &conn,
            "comfyui",
            &json!({
                "mode": "comfy_workflow",
                "workflow": "wf.api.json",
                "Token": non_hex_tok,
                "AUTHORIZATION": format!("Bearer {non_hex_tok}"),
                "Remote_Url": "https://node.trycloudflare.com",
                "Connection_Input": format!("https://node.trycloudflare.com#{non_hex_tok}")
            }),
        )
        .unwrap();
        let dumped = clean.to_string();
        assert!(!dumped.contains(non_hex_tok), "{dumped}");
        assert!(!dumped.contains("trycloudflare.com"), "{dumped}");
        assert_eq!(clean.get("target").and_then(Value::as_str), Some("remote"));

        // 6. comfy_workflow_remote_args chỉ gắn --free-after khi release_vram_after == true
        let args_keep_warm = comfy_workflow_remote_args(
            &json!({ "workflow": "a.api.json" }),
            Path::new(r"E:\out"),
            "https://node.trycloudflare.com",
        )
        .unwrap();
        assert!(!args_keep_warm.iter().any(|a| a == "--free-after"));
        let args_free = comfy_workflow_remote_args(
            &json!({ "workflow": "a.api.json", "release_vram_after": true }),
            Path::new(r"E:\out"),
            "https://node.trycloudflare.com",
        )
        .unwrap();
        assert!(args_free.iter().any(|a| a == "--free-after"));
    }

    #[tokio::test]
    async fn colab_audit_probe_shutting_down_and_shutdown_honesty_404_530_502_retry() {
        use std::io::{Read, Write};

        let mode_code = Arc::new(AtomicUsize::new(0));
        let mode_srv = mode_code.clone();
        let hits = Arc::new(AtomicUsize::new(0));
        let hits_srv = hits.clone();
        let stop = Arc::new(AtomicBool::new(false));
        let stop_srv = stop.clone();

        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let port = listener.local_addr().unwrap().port();
        listener.set_nonblocking(true).unwrap();

        let srv = std::thread::spawn(move || {
            while !stop_srv.load(Ordering::SeqCst) {
                match listener.accept() {
                    Ok((mut s, _)) => {
                        let mut buf = [0u8; 2048];
                        let n = s.read(&mut buf).unwrap_or(0);
                        let req = String::from_utf8_lossy(&buf[..n]);
                        let h = hits_srv.fetch_add(1, Ordering::SeqCst);
                        let m = mode_srv.load(Ordering::SeqCst);
                        if req.starts_with("GET /selorson/health") {
                            let body = r#"{"ok":true,"mode":"trellis2","shutting_down":true}"#;
                            let resp = format!(
                                "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                                body.len(),
                                body
                            );
                            let _ = s.write_all(resp.as_bytes());
                        } else if m == 404 {
                            let _ = s.write_all(
                                b"HTTP/1.1 404 Not Found\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}",
                            );
                        } else if m == 530 {
                            let _ = s.write_all(
                                b"HTTP/1.1 530 Origin DNS Error\r\nContent-Length: 0\r\nConnection: close\r\n\r\n",
                            );
                        } else if m == 502 {
                            if h == 0 {
                                let _ = s.write_all(
                                    b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n",
                                );
                            } else {
                                let body = r#"{"ok":true,"status":"shutting_down"}"#;
                                let resp = format!(
                                    "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                                    body.len(),
                                    body
                                );
                                let _ = s.write_all(resp.as_bytes());
                            }
                        }
                    }
                    Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                        std::thread::sleep(std::time::Duration::from_millis(15));
                    }
                    Err(_) => break,
                }
            }
        });

        let ep = ResolvedRemoteEndpoint {
            parsed: parse_remote_comfy_url(&format!("http://127.0.0.1:{port}")).unwrap(),
            bearer_token: Some("0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef".into()),
            auto_shutdown: true,
        };

        // 1. /selorson/health báo shutting_down: true -> reachable == false
        let pr = probe_remote_comfy_endpoint(&ep, "remote").await.unwrap();
        assert!(!pr.reachable && pr.authenticated);
        assert_eq!(pr.mode, "shutting_down");

        // 2. HTTP 404 không được báo khống already_offline
        mode_code.store(404, Ordering::SeqCst);
        let e404 = shutdown_remote_comfy_endpoint(&ep, "akunarch_manual").await;
        assert!(e404.is_err(), "HTTP 404 must return Err so user does not burn CU");

        // 3. HTTP 530 của Cloudflare -> already_offline hợp lệ
        mode_code.store(530, Ordering::SeqCst);
        let r530 = shutdown_remote_comfy_endpoint(&ep, "akunarch_manual").await.unwrap();
        assert_eq!(r530.status, "already_offline");

        // 4. HTTP 502 thoáng qua -> tự thử lại lần 2 và thành công
        hits.store(0, Ordering::SeqCst);
        mode_code.store(502, Ordering::SeqCst);
        let r_retry = shutdown_remote_comfy_endpoint(&ep, "akunarch_done").await.unwrap();
        assert_eq!(r_retry.status, "shutting_down");
        assert!(hits.load(Ordering::SeqCst) >= 2);

        stop.store(true, Ordering::SeqCst);
        srv.join().unwrap();

        // 5. Mất mạng / cổng đóng -> trả Err trung thực thay vì báo giả "0 tốn điểm CU"
        let dead_err = shutdown_remote_comfy_endpoint(&ep, "akunarch_manual").await;
        assert!(dead_err.is_err(), "connection failure must return Err");
    }

    #[tokio::test]
    async fn colab_audit_scoped_cancel_cleanup_warm_batching_and_retry_auto_shutdown() {
        use std::io::Write;

        let tmp_dir = std::env::temp_dir().join(format!(
            "akunarch_colab_audit_batch_{}",
            Utc::now().timestamp_nanos_opt().unwrap_or(309)
        ));
        let out_dir = tmp_dir.join("out");
        std::fs::create_dir_all(&out_dir).unwrap();

        // 1. Kiểm thử dọn tệp theo đúng job_id khi hủy (giữ nguyên prompt_id của job anh em)
        let part_file = out_dir.join(".part_b_3d_mesh.glb.9999.part");
        let tmp_state = out_dir.join(".remote_prompt_id.json.9999.tmp");
        let state_file = out_dir.join(".remote_prompt_id.json");
        std::fs::write(&part_file, b"partial").unwrap();
        std::fs::write(&tmp_state, b"{}").unwrap();
        std::fs::write(
            &state_file,
            json!({
                "prompt_id": "pid-b",
                "base_url": "https://node.trycloudflare.com",
                "fingerprint": "fp-b",
                "created_at": 200.0,
                "job_id": 102,
                "entries": {
                    "fp-a": {
                        "prompt_id": "pid-a",
                        "base_url": "https://node.trycloudflare.com",
                        "created_at": 100.0,
                        "job_id": 101
                    },
                    "fp-b": {
                        "prompt_id": "pid-b",
                        "base_url": "https://node.trycloudflare.com",
                        "created_at": 200.0,
                        "job_id": 102
                    }
                }
            })
            .to_string(),
        )
        .unwrap();

        cleanup_cancelled_remote_job_files(&out_dir, 102);
        assert!(!part_file.exists(), ".part file must be removed");
        assert!(!tmp_state.exists(), ".tmp state file must be removed");
        let kept: Value = serde_json::from_str(&std::fs::read_to_string(&state_file).unwrap()).unwrap();
        assert_eq!(kept["prompt_id"], "pid-a");
        assert!(kept["entries"].get("fp-a").is_some());
        assert!(kept["entries"].get("fp-b").is_none());
        cleanup_cancelled_remote_job_files(&out_dir, 101);
        assert!(!state_file.exists(), "state file unlinked when last entry removed");

        // 2. Kiểm thử:
        //    - Mẻ [Job #1 lỗi, Job #2 thành công] KHÔNG tắt Colab sớm.
        //    - Xếp tiếp Job #3 (thử lại thành công) -> TỰ ĐỘNG gửi POST /selorson/shutdown!
        //    - Cùng workflow không gọi /free thừa; đổi sang workflow khác mới gọi /free trước khi chạy.
        let tmp_db = tmp_dir.join("akunarch.db");
        let wf_a = tmp_dir.join("trellis_a.api.json");
        let wf_b = tmp_dir.join("flux_b.api.json");
        std::fs::write(&wf_a, r#"{"1":{"class_type":"LoadImage","inputs":{"image":"a.png"}}}"#).unwrap();
        std::fs::write(&wf_b, r#"{"2":{"class_type":"KSampler","inputs":{"seed":1}}}"#).unwrap();

        let fail_next_prompt = Arc::new(AtomicBool::new(true));
        let fail_srv = fail_next_prompt.clone();
        let free_calls = Arc::new(AtomicUsize::new(0));
        let free_srv = free_calls.clone();
        let shutdown_calls = Arc::new(AtomicUsize::new(0));
        let shutdown_srv = shutdown_calls.clone();
        let seq = Arc::new(AtomicUsize::new(0));
        let seq_srv = seq.clone();
        let stop = Arc::new(AtomicBool::new(false));
        let stop_srv = stop.clone();

        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let port = listener.local_addr().unwrap().port();
        listener.set_nonblocking(true).unwrap();
        let tok = "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789";

        let srv = std::thread::spawn(move || {
            while !stop_srv.load(Ordering::SeqCst) {
                match listener.accept() {
                    Ok((mut s, _)) => {
                        s.set_nonblocking(false).ok();
                        s.set_read_timeout(Some(std::time::Duration::from_secs(2))).ok();
                        let buf = read_full_test_request(&mut s);
                        let req = String::from_utf8_lossy(&buf);
                        let first = req.lines().next().unwrap_or("");
                        let parts: Vec<&str> = first.split_whitespace().collect();
                        let (m, p) = if parts.len() >= 2 { (parts[0], parts[1]) } else { ("", "") };
                        let write_json = |st: &mut std::net::TcpStream, body: &str| {
                            let r = format!(
                                "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                                body.len(),
                                body
                            );
                            let _ = st.write_all(r.as_bytes());
                        };
                        if m == "POST" && p == "/prompt" {
                            if fail_srv.swap(false, Ordering::SeqCst) {
                                write_json(&mut s, r#"{"node_errors":{"1":"simulated_err"}}"#);
                            } else {
                                let id = seq_srv.fetch_add(1, Ordering::SeqCst) + 1;
                                write_json(&mut s, &format!(r#"{{"prompt_id":"ok-{id}"}}"#));
                            }
                        } else if m == "GET" && p.starts_with("/history/") {
                            let pid = p.trim_start_matches("/history/");
                            let h = json!({
                                pid: {
                                    "status": { "completed": true, "status_str": "success", "messages": [] },
                                    "outputs": { "9": { "images": [{ "filename": "out.png", "subfolder": "", "type": "output" }] } }
                                }
                            });
                            write_json(&mut s, &h.to_string());
                        } else if m == "GET" && p.starts_with("/view?") {
                            let bytes = b"\x89PNG\r\n\x1a\n";
                            let hdr = format!(
                                "HTTP/1.1 200 OK\r\nContent-Type: image/png\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                                bytes.len()
                            );
                            let _ = s.write_all(hdr.as_bytes());
                            let _ = s.write_all(bytes);
                        } else if m == "POST" && p == "/free" {
                            free_srv.fetch_add(1, Ordering::SeqCst);
                            let _ = s.write_all(
                                b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\nConnection: close\r\n\r\n",
                            );
                        } else if m == "POST" && p == "/selorson/shutdown" {
                            shutdown_srv.fetch_add(1, Ordering::SeqCst);
                            write_json(&mut s, r#"{"ok":true,"status":"shutting_down"}"#);
                        } else {
                            write_json(&mut s, r#"{"queue_running":[],"queue_pending":[]}"#);
                        }
                    }
                    Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                        std::thread::sleep(std::time::Duration::from_millis(15));
                    }
                    Err(_) => break,
                }
            }
        });

        {
            let conn = open_akunarch_db_at(&tmp_db).unwrap();
            save_comfy_cloud_config(
                &conn,
                SaveComfyCloudConfigInput {
                    connection_input: Some(format!("http://127.0.0.1:{port}#{tok}")),
                    target: Some("remote".into()),
                    auto_shutdown: Some(true),
                    ..Default::default()
                },
            )
            .unwrap();
        }

        let queue = GpuJobQueue {
            db_path: tmp_db.clone(),
            gpu_mutex: Arc::new(Mutex::new(None)),
            wakeup: Arc::new(Notify::new()),
            active_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_mutex: Arc::new(Mutex::new(None)),
            remote_wakeup: Arc::new(Notify::new()),
            active_remote_jobs_counter: Arc::new(AtomicUsize::new(0)),
            remote_hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            remote_batch_had_failure: Arc::new(AtomicBool::new(false)),
            unsettled_remote_dirs: Default::default(),
            job_start_notifier: Arc::new(std::sync::OnceLock::new()),
            job_finish_notifier: Arc::new(std::sync::OnceLock::new()),
            personal_comfyui_url: Arc::new("http://127.0.0.1:9".into()),
            personal_lock_path: None,
            filmforge_comfyui_url: Arc::new("http://127.0.0.1:9".into()),
            hold_retry_scheduled: Arc::new(AtomicBool::new(false)),
            running_cancel: Default::default(),
            free_vram_reader: fake_free_vram_reader(Ok("16000")),
            internal_comfyui_url: Arc::new("http://127.0.0.1:9".into()),
            vram_hold_started: Default::default(),
            cloud: Default::default(),
        };

        // Xếp mẻ 2 job cùng workflow wf_a: Job #1 sẽ lỗi, Job #2 sẽ thành công
        let j1 = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "comfyui".into(),
                payload: json!({
                    "mode": "comfy_workflow",
                    "target": "remote",
                    "workflow": wf_a.to_string_lossy(),
                    "out_dir": out_dir.to_string_lossy(),
                    "prefix": "j1"
                }),
            })
            .unwrap();
        let j2 = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "comfyui".into(),
                payload: json!({
                    "mode": "comfy_workflow",
                    "target": "remote",
                    "workflow": wf_a.to_string_lossy(),
                    "out_dir": out_dir.to_string_lossy(),
                    "prefix": "j2"
                }),
            })
            .unwrap();
        queue.approve_remote_jobs(&[j1.id, j2.id]);

        assert!(queue.try_process_next_remote_job().await);
        assert_eq!(queue.get_job(j1.id).unwrap().status, "failed");
        assert!(queue.try_process_next_remote_job().await);
        let j2_row = queue.get_job(j2.id).unwrap();
        assert_eq!(j2_row.status, "completed", "j2 err: {}", j2_row.error_log);
        assert_eq!(
            free_calls.load(Ordering::SeqCst),
            0,
            "Same workflow in batch must stay warm (0 /free calls)"
        );
        assert_eq!(
            shutdown_calls.load(Ordering::SeqCst),
            0,
            "Batch with failed job j1 MUST NOT auto-shutdown Colab prematurely"
        );
        // Kể cả khi vòng lặp rỗng quét qua, cờ lỗi mẻ trước vẫn không bị xóa nhầm trước khi có mẻ mới
        assert!(!queue.try_process_next_remote_job().await);

        // Bây giờ người dùng xếp Job #3 thử lại (đổi sang wf_b để kiểm tra luôn POST /free khi đổi họ model!)
        let j3 = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "comfyui".into(),
                payload: json!({
                    "mode": "comfy_workflow",
                    "target": "remote",
                    "workflow": wf_b.to_string_lossy(),
                    "out_dir": out_dir.to_string_lossy(),
                    "prefix": "j3_retry"
                }),
            })
            .unwrap();
        queue.approve_remote_jobs(&[j3.id]);
        assert!(queue.try_process_next_remote_job().await);
        assert_eq!(queue.get_job(j3.id).unwrap().status, "completed");
        assert_eq!(
            free_calls.load(Ordering::SeqCst),
            1,
            "Switching wf_a -> wf_b MUST call POST /free once before running wf_b"
        );
        assert_eq!(
            shutdown_calls.load(Ordering::SeqCst),
            1,
            "Retry job j3 completing clean MUST trigger POST /selorson/shutdown"
        );

        stop.store(true, Ordering::SeqCst);
        srv.join().unwrap();
        let _ = std::fs::remove_dir_all(&tmp_dir);
    }
}
